"""
Every check on the pendant inlay program, read off the posted text. README.md beside this file, "Checks", says what each
one means and why its limit is what it is.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/pendant_inlays_alu/inlays_check.py [--quick]

Reads nc/build.json, the program and every restart file, and design D from hardware/cad/pendant/inlays (design_d.py).
Writes nc/check.json and nc/sim.npz (for the sheet). Exit 1 on any problem. --quick skips the zero-off runs.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import time

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import design_d as DD  # noqa: E402
import inlays_sim as S  # noqa: E402

NC = os.path.join(HERE, 'nc')
G = 0.02                              # the height map's cell
DEPTH_TOL = 0.02                      # engraved depth against design D
SIZE_TOL = 0.01                       # the outline wall against the inlay outline
MIN_AFTER_SAND = 0.15                 # the face is sanded flush after glue: every feature at least this deep after it
ZERO_RESID = 0.05                     # ... and still, with the zero touched this much high (README, "Review fixes")
EDGE_CLR, LAND = 1.0, 0.35            # the CAD folder's rules on the finished face (engravings.py EDGE_CLR, LAND)
CAD_README = os.path.join(GIZMO, 'hardware', 'cad', 'pendant', 'inlays', 'README.md')
POST_M6_Z = 15.0
FIXTURE = os.path.expanduser('~/.claude/skills/opencamlib-cam/carvera-z1/tools/fixture_check.py')
NUM = r'([-+]?(?:\d+\.?\d*|\.\d+))'


# ------------------------------------------------------------------------------------------------ text rules
def text_rules(path):
    """The house rules off the posted text (wing_blades/cams_nc.prog_rules, with the arc and rapid-height checks
    added): one plain (...) at a line's end with no ';' or bracket inside; after M6 no Z move before the first XY move,
    which carries Z15 or more; the first move into the stock a feed; no rapid down below Z1 and no XY rapid below Z2;
    Z feed <= 600, F <= 1200, S <= 13000; arcs: the radius the same at both ends after rounding, none under 0.05 long
    unless a deliberate full circle."""
    bad, z_feed_max, f_max, s_max = [], 0.0, 0, 0
    lines = open(path).read().splitlines()
    pos, feed, after_m6, n_m6, mode, g90 = [None, None, None], None, False, 0, None, False
    first_in, full_circles, arcs, short_arc_min = None, 0, 0, 99.0
    for i, raw in enumerate(lines, 1):
        if '(' in raw or ')' in raw or set(raw) & set(';[]'):
            if not (raw.count('(') == 1 and raw.count(')') == 1 and raw.rstrip().endswith(')')) or set(raw) & set(';[]'):
                bad.append('line %d comment rule: %s' % (i, raw[:80]))
        s = re.sub(r'\(.*?\)', '', raw).strip().upper()
        if not s:
            continue
        if re.search(r'\bG90\b', s):
            g90 = True
        if re.search(r'T\d+\s*M6', s):
            after_m6, n_m6 = True, n_m6 + 1
            continue
        m = re.search(r'\bS(\d+)', s)
        if m and 'M851' not in s:
            s_max = max(s_max, int(m.group(1)))
        m = re.search(r'F(\d+)', s)
        if m:
            feed = int(m.group(1))
            f_max = max(f_max, feed)
        for gg in re.findall(r'\bG(\d+)', s):
            if int(gg) in (0, 1, 2, 3):
                mode = int(gg)
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZIJ])' + NUM, s))
        if s.startswith('G28'):
            pos = [None, None, None]
            continue
        if not any(k in w for k in 'XYZ'):
            continue
        if not g90:
            bad.append('line %d: a move before G90' % i)
        new = [w.get('X', pos[0]), w.get('Y', pos[1]), w.get('Z', pos[2])]
        if after_m6:
            if 'Z' in w and 'X' not in w and 'Y' not in w:
                bad.append('line %d: a Z move after M6 before the first XY move: %s' % (i, raw))
            if 'X' in w or 'Y' in w:
                after_m6 = False
                if mode != 0:
                    bad.append('line %d: the first XY move after M6 is not a rapid' % i)
                if new[2] is None or new[2] < POST_M6_Z - 1e-9:
                    bad.append('line %d: the first XY move after M6 is not at Z%.0f or over: %s' % (i, POST_M6_Z, raw))
        if new[2] is not None and new[2] < -1e-9 and first_in is None:
            first_in = i
            if mode not in (1, 2, 3):
                bad.append('line %d: the first move into the stock is a rapid: %s' % (i, raw))
        if mode == 0 and None not in pos:
            if new[2] < pos[2] - 1e-9 and new[2] < 1 - 1e-9:
                bad.append('line %d: a rapid down to under Z1: %s' % (i, raw))
            moved_xy = abs(new[0] - pos[0]) > 1e-9 or abs(new[1] - pos[1]) > 1e-9
            if moved_xy and min(new[2], pos[2]) < 2 - 1e-9:
                bad.append('line %d: an XY rapid under Z2: %s' % (i, raw))
        if mode in (2, 3) and None not in pos:
            arcs += 1
            cx, cy = pos[0] + w.get('I', 0.0), pos[1] + w.get('J', 0.0)
            r0, r1 = math.hypot(pos[0] - cx, pos[1] - cy), math.hypot(new[0] - cx, new[1] - cy)
            if abs(r0 - r1) > 0.002:
                bad.append('line %d: arc radius %.4f at the start, %.4f at the end' % (i, r0, r1))
            if abs(new[0] - pos[0]) < 1e-9 and abs(new[1] - pos[1]) < 1e-9:
                full_circles += 1
            else:
                mv = dict(g=mode, p0=tuple(pos), p1=tuple(new), c=(cx, cy), ccw=mode == 3, full=False, tool=1)
                L = S.length(mv)[1]
                short_arc_min = min(short_arc_min, L)
                if L < 0.05:
                    bad.append('line %d: an arc %.4f long, under 0.05: the controller may read a full circle' % (i, L))
        if mode in (1, 2, 3) and None not in pos and None not in new:
            dz = abs(new[2] - pos[2])
            if mode == 1:
                L = math.dist(new, pos)
            else:
                mv = dict(g=mode, p0=tuple(pos), p1=tuple(new), c=(pos[0] + w.get('I', 0.0), pos[1] + w.get('J', 0.0)),
                          ccw=mode == 3, full=abs(new[0] - pos[0]) < 1e-9 and abs(new[1] - pos[1]) < 1e-9, tool=1)
                L = S.length(mv)[0]
            if L > 1e-9 and feed:
                z_feed_max = max(z_feed_max, feed * dz / L)
        pos = new
    if z_feed_max > 600 + 1e-6:
        bad.append('Z feed %.0f over 600' % z_feed_max)
    if f_max > 1200 or s_max > 13000:
        bad.append('feed %d or rpm %d over the machine' % (f_max, s_max))
    if not lines or lines[-1].strip() != 'M30':
        bad.append('the program does not end with M30')
    return dict(tool_changes=n_m6, z_feed_max=round(z_feed_max), feed_max=f_max, rpm_max=s_max,
                first_move_into_stock_line=first_in, arcs=arcs, full_circles=full_circles,
                shortest_arc=round(short_arc_min, 4), problems=bad)


# ------------------------------------------------------------------------------------------------ helpers
def rrect_sdf(X, Y, w, h, r):
    qx = np.abs(X) - (w / 2 - r)
    qy = np.abs(Y) - (h / 2 - r)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def rrect_pts(cx, cy, w, h, r, step=0.01):
    pts = []
    hx, hy = w / 2 - r, h / 2 - r
    for (ox, oy, a0) in ((hx, hy, 0), (-hx, hy, 90), (-hx, -hy, 180), (hx, -hy, 270)):
        n = max(8, int(math.pi / 2 * r / step))
        for k in range(n):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + ox + r * math.cos(a), cy + oy + r * math.sin(a)))
        # the straight side after this corner
        a1 = math.radians(a0 + 90)
        p = (cx + ox + r * math.cos(a1), cy + oy + r * math.sin(a1))
        nxt = {0: (-hx, hy), 90: (-hx, -hy), 180: (hx, -hy), 270: (hx, hy)}[a0]
        q = (cx + nxt[0] + r * math.cos(a1), cy + nxt[1] + r * math.sin(a1))
        L = math.dist(p, q)
        for k in range(int(L / step)):
            t = k / max(1, int(L / step))
            pts.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return np.array(pts)


def samples(moves, tool, step=0.005):
    """Tool-centre points (x, y, z) every <= step along a tool's cutting moves."""
    out = []
    for mv in moves:
        if mv['tool'] != tool or mv['g'] == 0 or None in mv['p0']:
            continue
        if mv['g'] in (2, 3):
            cx, cy, r, a0, sw = S.arc_geom(mv)
            n = max(2, int(math.ceil(abs(sw) * r / step)))
            t = np.linspace(0, 1, n + 1)
            a = a0 + sw * t
            P = np.stack([cx + r * np.cos(a), cy + r * np.sin(a), mv['p0'][2] + (mv['p1'][2] - mv['p0'][2]) * t], 1)
        else:
            L = math.dist(mv['p0'], mv['p1'])
            n = max(1, int(math.ceil(L / step)))
            t = np.linspace(0, 1, n + 1)[:, None]
            P = np.array(mv['p0']) + t * (np.array(mv['p1']) - np.array(mv['p0']))
        out.append(P)
    return np.concatenate(out) if out else np.zeros((0, 3))


def sim(lines, T, z_top=0.0, dx=0.0, dy=0.0, g=G):
    mv = S.parse(lines)
    sh = S.Sheet(100.0, 100.0, T, g=g, z_top=z_top, dx=dx, dy=dy)
    recs = S.run(sh, mv)
    return mv, sh, recs


def rapid_report(mv, recs, nominal):
    """No rapid may take metal off. With the zero right, no rapid other than a straight lift up comes within 0.3."""
    hits, close, least = [], [], 99.0
    for m, r in zip(mv, recs):
        if m['g'] != 0 or r.get('skipped'):
            continue
        lift = abs(m['p1'][0] - m['p0'][0]) < 1e-9 and abs(m['p1'][1] - m['p0'][1]) < 1e-9 and m['p1'][2] > m['p0'][2]
        if r['vol'] > 1e-6:
            hits.append(dict(line=m['line'], mm3=round(r['vol'], 5), lift=lift))
        if not lift:
            least = min(least, r['clear'])
            if nominal and r['clear'] < 0.3 - 1e-9:
                close.append(dict(line=m['line'], clear=round(r['clear'], 3)))
    return dict(rapids_cutting=len(hits), first=hits[:5], rapids_within_0_3=len(close), close_first=close[:5],
                least_clear_not_a_lift=round(least, 3))


def freed(sh, parts, T):
    """After the program: the blank's solid cells, 8-connected. Each inlay's core one piece, apart from the frame, and
    nothing else loose."""
    thru = sh.through()
    solid = sh.blank & ~thru
    lab, n = ndimage.label(solid, structure=np.ones((3, 3)))
    X, Y = np.meshgrid(sh.xs, sh.ys)
    frame_ids = set(np.unique(lab[solid & ((X > 49.0) | (Y > 46.5))])) - {0}
    res, inlay_ids = [], set()
    for q in parts:
        sd = rrect_sdf(X - q['cx'], Y - q['cy'], q['w'], q['h'], q['r'])
        hole = np.zeros_like(sd, bool)
        for hx, hy, hr in q['holes']:
            hole |= np.hypot(X - hx, Y - hy) <= hr + 0.1
        core = solid & (sd < -0.1) & ~hole
        ids = set(np.unique(lab[core])) - {0}
        inlay_ids |= ids
        comp = lab == (list(ids)[0] if len(ids) == 1 else -1)
        jj, ii = np.nonzero(comp)
        size = [round(float((ii.max() - ii.min() + 1) * sh.g), 3), round(float((jj.max() - jj.min() + 1) * sh.g), 3)] \
            if len(ii) else None
        res.append(dict(inlay=q['name'], pieces=len(ids), touches_frame=bool(ids & frame_ids), size_on_grid=size))
    others = []
    for k in range(1, n + 1):
        if k in frame_ids or k in inlay_ids:
            continue
        others.append(round(float((lab == k).sum() * sh.g * sh.g), 4))
    ok = all(r['pieces'] == 1 and not r['touches_frame'] for r in res) and not others and len(frame_ids) == 1
    return dict(ok=ok, inlays=res, frame_pieces=len(frame_ids), loose_pieces_mm2=others[:10])


# ------------------------------------------------------------------------------------------------ the checks
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--quick', action='store_true')
    a = ap.parse_args()
    t0 = time.time()
    rec = json.load(open(os.path.join(NC, 'build.json')))
    T = rec['sheet']
    _, parts_d = DD.load()
    pd = {q['name']: q for q in parts_d}
    parts = rec['parts']
    path = os.path.join(NC, rec['program'])
    lines = open(path).read().splitlines()
    out = dict(program=rec['program'], sheet=T, grid=G, problems=[])
    P = out['problems']

    # 1. text rules, the program and every restart
    tr = text_rules(path)
    out['text_rules'] = tr
    P += ['%s: %s' % (rec['program'], x) for x in tr['problems']]
    rs = {}
    for r in rec['restarts']:
        t = text_rules(os.path.join(NC, r['file']))
        rs[r['file']] = dict(problems=t['problems'], tool_changes=t['tool_changes'])
        P += ['%s: %s' % (r['file'], x) for x in t['problems']]
    out['restart_text_rules'] = rs
    if tr['tool_changes'] != 2:
        P.append('%d tool changes, expected 2 (T2 then T1)' % tr['tool_changes'])

    # the restarts are the same moves as the original from their section on
    def body(ls):
        return [x for x in ls if not x.startswith('(') and x.strip()]
    orig = body(lines)
    rr = []
    for r in rec['restarts']:
        sub = body(open(os.path.join(NC, r['file'])).read().splitlines())
        mv_sub = [x for x in sub if re.match(r'G[0-3]\b', x)]
        tail = [x for x in orig if re.match(r'G[0-3]\b', x)]
        k = len(tail) - len(mv_sub)
        # the restart's first XY rapid carries Z20 where the original may lift to Z2 first
        same = [re.sub(r' F\d+', '', x) for x in tail[k + 2:]] == [re.sub(r' F\d+', '', x) for x in mv_sub[2:]]
        rr.append(dict(file=r['file'], moves=len(mv_sub), same_as_original_tail=same))
        if not same:
            P.append('%s is not the original from its section on' % r['file'])
    out['restarts_match'] = rr
    rv = rec.get('recover')
    if not rv or not os.path.exists(os.path.join(NC, rv['file'])):
        P.append('the --fin-offset recovery file is missing')
    else:
        t = text_rules(os.path.join(NC, rv['file']))
        P += ['%s: %s' % (rv['file'], x) for x in t['problems']]
        sub = [x for x in body(open(os.path.join(NC, rv['file'])).read().splitlines()) if re.match(r'G[0-3]\b', x)]
        lo = rec['sections'][rv['section'] - 1]['lines'][0]
        tail = [x for i, x in enumerate(lines, 1) if i >= lo and re.match(r'G[0-3]\b', x) and not x.startswith('(')]
        same = [re.sub(r' F\d+', '', x) for x in tail[1:]] == [re.sub(r' F\d+', '', x) for x in sub[2:]]
        rr.append(dict(file=rv['file'], moves=len(sub), same_as_finishing_section=same))
        if not same:
            P.append('%s is not the finishing section' % rv['file'])

    # 1c. the headers' instructions (review fixes 2026-12-13: each was a finding, README "Review fixes")
    out['headers'] = hdr = {}
    files = [rec['program']] + [r['file'] for r in rec['restarts']] + ([rv['file']] if rv else [])
    for fn in files:
        ls = open(os.path.join(NC, fn)).read().splitlines()
        hl = [x for x in ls if x.startswith('(')]
        first_tool = int(re.search(r'^T(\d+)M6', '\n'.join(ls), re.M).group(1))
        ntools = len(re.findall(r'^T\d+M6', '\n'.join(ls), re.M))
        bad = []
        def line_of(tag):
            return next((x for x in hl if x.startswith('(' + tag)), '')
        if 'DEPTH of each panel' not in line_of('MEASURE FIRST'):
            bad.append('MEASURE FIRST does not ask for the panels\' depth')
        st = line_of('AT THE START')
        if not st.startswith('(AT THE START: T%d,' % first_tool):
            bad.append('AT THE START does not name the file\'s first tool T%d' % first_tool)
        if first_tool == 2 and not ('TOUCH OFF Z0' in st and 'paper' in st and 'jog down' in st):
            bad.append('AT THE START does not say how to touch off Z0 with paper')
        if ntools == 1 and line_of('AT THE TOOL CHANGE'):
            bad.append('a one-tool file with a tool-change line')
        if ntools == 1 and 'T2, the 30 deg' in ' '.join(hl):
            bad.append('a T1 file with the T2 start line')
        bp = line_of('AFTER THE LAST LAP, BEFORE PEELING')
        if not all(k in bp for k in ('Inside jaws in each hole', 'MID-THICKNESS', 'recover/', 'TOUCHING NEITHER XY0 NOR Z0')):
            bad.append('BEFORE PEELING does not gauge the cutter by the hole, read the inlay at mid-thickness, and send '
                       'the recovery to recover/ on the same zero')
        if 'restart/' in bp or 'look into each hole' in bp:
            bad.append('BEFORE PEELING sends Kai to a restart file')
        l2 = hl[1] if len(hl) > 1 else ''
        if fn.startswith('restart/'):
            if not (l2.startswith('(RESTART:') and 'TOUCH NOTHING' in l2 and 'Only if the zero was lost' in l2):
                bad.append('line 2 does not keep the zero after a stop')
        elif fn.startswith('recover/'):
            if not (l2.startswith('(RECOVERY, NOT A RESTART: DO NOT TOUCH XY0 OR Z0')):
                bad.append('line 2 does not say to touch neither XY0 nor Z0')
        if any('set XY0 again' in x and 'Only if the zero was lost' not in x for x in hl):
            bad.append('an unconditional "set XY0 again"')
        hdr[fn] = dict(first_tool=first_tool, tools=ntools, problems=bad)
        P += ['%s header: %s' % (fn, x) for x in bad]

    # 1d. the docs: wrong statements that the review found, and the CAD README's clamp pointer
    rd = open(os.path.join(HERE, 'README.md')).read()
    wrong = ['A cutter 0.01 small leaves each inlay 0.02 big', 'laps of 0.25 or less from', 'Nothing here goes past 0.5',
             'look into each hole for tape', 'CLAMPS ONLY IN THE ORANGE']
    docs = dict(readme_wrong=[w for w in wrong if w in rd], readme_review_fixes='Review fixes, 2026-12-13' in rd)
    cad = open(CAD_README).read()
    docs['cad_readme_clamp_pointer'] = any('pendant_inlays_alu' in x and 'lamp' in x for x in cad.splitlines())
    out['docs'] = docs
    if docs['readme_wrong'] or not docs['readme_review_fixes'] or not docs['cad_readme_clamp_pointer']:
        P.append('docs: %s' % docs)

    # 2. the nominal run
    mv, sh, recs = sim(lines, T)
    out['rapids'] = rapid_report(mv, recs, True)
    if out['rapids']['rapids_cutting'] or out['rapids']['rapids_within_0_3']:
        P.append('a rapid cuts or passes within 0.3 of metal: %s' % out['rapids'])

    # loads, chip, plunges
    lim = rec['limits']
    worst = {1: [], 2: []}
    chips = {1: [], 2: []}
    plunges = []
    for m, r in zip(mv, recs):
        if m['g'] == 0 or r.get('skipped'):
            continue
        L3, Lxy = S.length(m)
        if Lxy < 1e-6:
            if r['vol'] > 1e-6:
                plunges.append(dict(line=m['line'], tool=m['tool'], bite=round(r['bite'], 4), F=m['f'],
                                    mm3=round(r['vol'], 5)))
            continue
        load, fz, h, ae = S.load_of(m, r)
        load = max(load, S.peak_load(m, r))                 # the deepest bite ahead of the cutter, not only the average
        worst[m['tool']].append((round(load, 5), m['line'], m['f'], m['s']))
        if r['vol'] > 1e-4:
            cm = S.chip_cap(m['tool'], ae, lim['chip'])
            chips[m['tool']].append((round(h / cm, 4), round(h, 4), round(fz, 4), m['line'], m['f'], m['s'], cm,
                                     round(ae, 3)))
    ld = {}
    for t in (1, 2):
        cap = lim['load_t1'] if t == 1 else lim['load_t2']
        w = sorted(worst[t], reverse=True)
        c = sorted(chips[t], reverse=True)
        caps = {k: v for k, v in lim['chip'].items() if k.startswith('T%d' % t)}
        ld['T%d' % t] = dict(load_cap_mm3_a_turn=cap, worst=[dict(mm3_a_turn=x[0], line=x[1], F=x[2], S=x[3])
                                                           for x in w[:3]],
                             over=sum(1 for x in w if x[0] > cap + 1e-9), chip_caps=caps,
                             chip_worst=[dict(of_cap=x[0], chip=x[1], fz=x[2], line=x[3], F=x[4], S=x[5], cap=x[6],
                                              ae=x[7]) for x in c[:3]],
                             chip_over=sum(1 for x in c if x[0] > 1 + 1e-6),
                             fz_max=round(max([x[2] for x in c] or [0]), 4))
        if ld['T%d' % t]['over'] or ld['T%d' % t]['chip_over']:
            P.append('T%d: %d moves over %.3f mm3 a turn, %d over their chip limit' % (
                t, ld['T%d' % t]['over'], cap, ld['T%d' % t]['chip_over']))
    t1p = [p for p in plunges if p['tool'] == 1 and p['mm3'] > 0.001]
    t2p = [p for p in plunges if p['tool'] == 2]
    ld['plunges'] = dict(T1_into_metal=t1p[:5], T2_count=len(t2p), T2_deepest_bite=max([p['bite'] for p in t2p] or [0]),
                         T2_feed_max=max([p['F'] for p in t2p] or [0]))
    if t1p:
        P.append('T1 plunges straight into metal: %s' % t1p[:3])
    if t2p and (ld['plunges']['T2_deepest_bite'] > 0.2 + 1e-3 or ld['plunges']['T2_feed_max'] > 200):
        P.append('a T2 plunge deeper than 0.2 or faster than F200')
    out['loads'] = ld

    # the freeing laps' bites against what the program says (finding: "laps of 0.25 or less" while the first took 0.5)
    sec6 = [x for x in rec['sections'] if x['short'] == 'freeing'][0]
    lo, hi = sec6['lines']
    level_at = {}
    lvl = 0
    for i, x in enumerate(lines, 1):
        if x.startswith('(Freeing - both inlays, a lap down'):
            lvl += 1
        level_at[i] = lvl
    bl = [(r.get('bite_lead', 0.0), m['line']) for m, r in zip(mv, recs) if lo <= m['line'] <= hi and m['g'] != 0]
    first = max([b for b, ln in bl if level_at[ln] <= 1] or [0])
    later = max([b for b, ln in bl if level_at[ln] > 1] or [0])
    cl = rec['claims']
    title = [x for x in lines if x.startswith('(Freeing both inlays')][0]
    said = re.search(r'laps of ([\d.]+) or less, the first on each inlay up to ([\d.]+)', title)
    out['freeing_bites'] = dict(first_level_max=round(first, 4), later_levels_max=round(later, 4), claims=cl,
                                title_says=said.groups() if said else None)
    if (first > cl['free_first_lap_max'] + 0.005 or later > cl['free_step'] + 0.005 or not said or
            abs(float(said.group(1)) - cl['free_step']) > 1e-6 or abs(float(said.group(2)) - cl['free_first_lap_max']) > 1e-6):
        P.append('the freeing laps bite %.3f (first) and %.3f (later), not what the program says: %s' % (
            first, later, out['freeing_bites']))

    # 3. engraving against design D, holes, sanding
    X, Y = np.meshgrid(sh.xs, sh.ys)
    eng = {}
    for q in parts:
        d = pd[q['name']]
        Pq = rec['proud'][q['name']]                          # cut this much deeper than design D ...
        sand = rec['sanded'][q['name']]                       # ... for this much sanded off the face after glue
        box = (X > q['x0'] - 0.5) & (X < q['x0'] + q['w'] + 0.5) & (Y > q['y0'] - 0.5) & (Y < q['y0'] + q['h'] + 0.5)
        jj, ii = np.nonzero(box)
        lx, ly = sh.xs[ii] - q['cx'], sh.ys[jj] - q['cy']
        D, Env, thru_d, ins = DD.envelope(d, lx, ly)
        top = sh.top[jj, ii]
        thru_s = top <= sh.bot[jj, ii] + 1e-9
        depth_cut = np.where(thru_s, np.inf, -top)
        depth_s = np.where(thru_s, np.inf, np.maximum(-top - Pq, 0.0))   # the face once sanded by P: design D
        sd = rrect_sdf(lx, ly, q['w'], q['h'], q['r'])
        hr_design = d['feats']['holes'][0]['r']
        hc = d['feats']['holes'][0]['c']
        rh = np.hypot(lx - hc[0], ly - hc[1])
        r_cut = rec['orbit'] + rec['r1']
        band = (rh >= r_cut - 2 * G) & (rh <= hr_design + 2 * G)
        cmp_ = (sd < -2 * G - max(rec.get('fin_offset', 0.0), 0.0)) & ~band & ~thru_d
        diff = np.where(cmp_, depth_s - Env, 0.0)                # against the tool's true envelope of design D
        k = int(np.argmax(np.abs(diff)))
        # and against the depth map as engravings.py draws it, except where its closest-point taper and the tool's
        # envelope part (the short rays' tip flat): those cells are counted and their gap reported
        tip = cmp_ & (np.abs(Env - D) > 0.005)
        dmap = np.where(cmp_ & ~tip, depth_s - D, 0.0)
        km = int(np.argmax(np.abs(dmap)))
        mapcmp = dict(max_abs_diff_elsewhere=round(float(np.abs(dmap).max()), 4),
                      at_inlay_xy=[round(float(lx[km]), 3), round(float(ly[km]), 3)],
                      tip_flat_cells=int(tip.sum()), tip_flat_mm2=round(float(tip.sum()) * G * G, 4),
                      map_vs_envelope_max=round(float(np.abs(np.where(tip, Env - D, 0)).max()), 4),
                      cut_vs_map_there_max=round(float(np.abs(np.where(tip, depth_s - D, 0)).max()), 4))
        if tip.any():
            jt = np.nonzero(tip)[0]
            mapcmp['tip_flat_where'] = sorted({(round(float(lx[i]), 1), round(float(ly[i]), 1)) for i in jt[::25]})[:12]
        hole_open = (rh <= r_cut - 2 * G)
        e = dict(cells_compared=int(cmp_.sum()), max_abs_diff=round(float(np.abs(diff).max()), 4),
                 at_inlay_xy=[round(float(lx[k]), 3), round(float(ly[k]), 3)],
                 design_there=round(float(D[k]), 4), cut_there=round(float(depth_s[k]), 4) if np.isfinite(depth_s[k])
                 else 'through', cells_off_by_more=int((np.abs(diff) > DEPTH_TOL).sum()),
                 hole=dict(design_d=round(2 * hr_design, 3), cut_d=round(2 * r_cut, 3),
                           cells_inside_r_cut_minus_2_cells=int(hole_open.sum()),
                           not_through=int((hole_open & ~thru_s).sum()),
                           band_left_out_mm=[round(r_cut - 2 * G, 3), round(hr_design + 2 * G, 3)]),
                 through_outside_hole=int((thru_s & (sd < -2 * G) & (rh > hr_design + 2 * G)).sum()),
                 against_the_map=mapcmp)
        if e['max_abs_diff'] > DEPTH_TOL:
            P.append('%s inlay: engraving off design D by %.3f at %s' % (q['name'], e['max_abs_diff'], e['at_inlay_xy']))
        tipd = np.where(tip, depth_s - D, 0.0)
        mapcmp['tip_flat_cut_minus_map'] = [round(float(tipd.min()), 4), round(float(tipd.max()), 4)]
        if tip.any() and (tipd.min() < -DEPTH_TOL or tipd.max() > 0.05):
            P.append('%s inlay: on the tapers the cut is %.3f..%.3f off the map' % (q['name'], tipd.min(), tipd.max()))
        if mapcmp['max_abs_diff_elsewhere'] > DEPTH_TOL:
            P.append('%s inlay: engraving off the depth map by %.3f at %s' % (q['name'], mapcmp['max_abs_diff_elsewhere'],
                                                                             mapcmp['at_inlay_xy']))
        if e['hole']['not_through'] or e['through_outside_hole']:
            P.append('%s inlay: hole not open (%d cells) or through outside it (%d)' % (
                q['name'], e['hole']['not_through'], e['through_outside_hole']))
        # sanding: every feature's depth along its centre
        feats = []

        def depth_at(px, py):
            i = np.clip(np.round((np.asarray(px) + q['cx'] - sh.x_lo) / sh.g - 0.5).astype(int), 0, sh.nx - 1)
            j = np.clip(np.round((np.asarray(py) + q['cy'] - sh.y_lo) / sh.g - 0.5).astype(int), 0, sh.ny - 1)
            return -sh.top[j, i]
        for ln in d['feats']['lines']:
            pts = np.array(ln['pts'])
            dd = []
            for a_, b_ in zip(pts[:-1], pts[1:]):
                n = max(2, int(math.dist(a_, b_) / 0.05) + 1)
                t = np.linspace(0, 1, n)[:, None]
                dd.append(a_ + t * (b_ - a_))
            pp = np.concatenate(dd) if dd else pts
            v = depth_at(pp[:, 0], pp[:, 1])
            feats.append(dict(kind='line', group=ln['group'], design_min=min(ln['depths']), cut_min=round(float(v.min()), 4)))
        for fl in d['feats']['fills']:
            sh_ = fl['shape']
            c = sh_['c'] if sh_['kind'] == 'halfdisc' else sh_['c1']
            gx, gy = np.meshgrid(np.arange(c[0] - 3.1, c[0] + 3.1, 0.05), np.arange(c[1] - 3.1, c[1] + 3.1, 0.05))
            m_ = DD.dist(sh_, gx, gy, signed=True) < -0.03
            v = depth_at(gx[m_], gy[m_])
            feats.append(dict(kind='fill', group=fl['group'], design_min=fl['depth'], cut_min=round(float(v.min()), 4)))
        least = min(f['cut_min'] for f in feats)
        e['features'] = len(feats)
        e['deepened_by'] = Pq
        e['sanded_off_after_glue'] = sand
        e['least_feature_depth_as_cut'] = least
        e['least_after_sanding'] = round(least - sand, 4)
        e['least_after_sanding_zero_%.2f_high' % ZERO_RESID] = round(least - sand - ZERO_RESID, 4)
        e['shallowest'] = sorted(feats, key=lambda f: f['cut_min'])[:3]
        if least - sand - ZERO_RESID < MIN_AFTER_SAND - 1e-3:
            P.append('%s inlay: a feature only %.3f deep after %.2f of sanding with the zero %.2f high' % (
                q['name'], least - sand - ZERO_RESID, sand, ZERO_RESID))
        # the CAD folder's rules, on the finished face and as cut: every cut's edge 1.0 inside the outline, 0.35 of metal
        # between separate cuts (as cut each V groove is 0.268 P wider a side)
        box2 = np.zeros(sh.top.shape, bool)
        box2[jj, ii] = True
        j0, j1, i0, i1 = jj.min(), jj.max() + 1, ii.min(), ii.max() + 1
        sdb = rrect_sdf(X[j0:j1, i0:i1] - q['cx'], Y[j0:j1, i0:i1] - q['cy'], q['w'], q['h'], q['r'])
        cutd = -sh.top[j0:j1, i0:i1]
        thb = sh.top[j0:j1, i0:i1] <= sh.bot[j0:j1, i0:i1] + 1e-9
        rules = {}
        for name, off, edge_min, land_min in (('finished face', sand, EDGE_CLR, LAND),
                                              ('as cut', 0.0, EDGE_CLR - 0.268 * Pq, LAND - 0.536 * Pq)):
            mk = (sdb < -max(rec.get('fin_offset', 0.0), 0.0) - 2 * G) & ((cutd > off + 0.005) | thb)
            edge = float((-sdb[mk]).min()) - 0.5 * G if mk.any() else 99.0
            lab, n = ndimage.label(mk, structure=np.ones((3, 3)))
            land = 99.0
            for c in range(1, n + 1):
                dt = ndimage.distance_transform_edt(lab != c) * G
                o = (lab > 0) & (lab != c)
                if o.any():
                    land = min(land, float(dt[o].min()) - G)
            rules[name] = dict(edge_to_outline=round(edge, 3), edge_rule=round(edge_min, 3), cuts=n,
                               least_land=round(land, 3), land_rule=round(land_min, 3))
            if edge < edge_min - G or land < land_min - G:
                P.append('%s inlay, %s: a cut %.3f from the outline (rule %.2f) or %.3f of metal between cuts (rule '
                         '%.2f)' % (q['name'], name, edge, edge_min, land, land_min))
        e['rules'] = rules
        eng[q['name']] = e
    out['engraving'] = eng

    # 4. the outlines: exact, from the posted T1 moves
    c1 = samples(mv, 1)
    below = c1[c1[:, 2] < -1e-6]
    thru_c = c1[c1[:, 2] <= -T - 1e-6]
    R = rec['r1']
    fo = rec.get('fin_offset', 0.0)                              # --fin-offset: the wall meant that far in
    ol = {'fin_offset': fo}
    tree_all = None
    outl_all = []
    for q in parts:
        o = rrect_pts(q['cx'], q['cy'], q['w'], q['h'], q['r'], 0.01)
        outl_all.append(o)
        dmin = cKDTree(thru_c[:, :2]).query(o)[0]
        wall = dmin - R + fo                                     # 0 where the wall sits where it is meant to
        ol[q['name']] = dict(outline_points=len(o), wall_off_outline_min=round(float(wall.min()), 4),
                             wall_off_outline_max=round(float(wall.max()), 4),
                             size_as_cut=[round(q['w'] - 2 * fo - 2 * float(np.median(wall)), 4),
                                          round(q['h'] - 2 * fo - 2 * float(np.median(wall)), 4)],
                             size_meant=[round(q['w'] - 2 * fo, 4), round(q['h'] - 2 * fo, 4)])
        if wall.max() > SIZE_TOL or wall.min() < -SIZE_TOL:
            P.append('%s inlay: the through wall is %.4f..%.4f off where it is meant' % (q['name'], wall.min(),
                                                                                         wall.max()))
    tree_all = cKDTree(np.concatenate(outl_all))
    dd, _ = tree_all.query(below[:, :2])
    ins = np.zeros(len(below), bool)
    in_hole = np.zeros(len(below), bool)
    for q in parts:
        ins |= rrect_sdf(below[:, 0] - q['cx'], below[:, 1] - q['cy'], q['w'], q['h'], q['r']) < 0
        for hx, hy, hr in q['holes']:
            in_hole |= np.hypot(below[:, 0] - hx, below[:, 1] - hy) <= rec['orbit'] + 1e-6
    gouge = float((R - dd[~ins]).max()) if (~ins).any() else -9
    stray = int((ins & ~in_hole).sum())
    ol['T1_centres_below_top'] = int(len(below))
    ol['T1_least_centre_to_outline_outside'] = round(float(dd[~ins].min()), 4)
    ol['T1_centres_inside_an_inlay_not_in_its_hole'] = stray
    if gouge > fo + 0.001 or stray:
        P.append('T1 cuts into an inlay: %.4f past the outline, %d centres inside' % (gouge, stray))
    ol['freed'] = freed(sh, parts, T)
    if not ol['freed']['ok']:
        P.append('the inlays are not freed cleanly: %s' % ol['freed'])
    # how far the cuts stay inside the blank and off the clamp zone
    allc = np.concatenate([samples(mv, 1), samples(mv, 2)])
    cutc = allc[allc[:, 2] < 0]
    ol['cut_extent_tool_edge'] = [round(float(cutc[:, 0].min() - R), 3), round(float(cutc[:, 1].min() - R), 3),
                                  round(float(cutc[:, 0].max() + R), 3), round(float(cutc[:, 1].max() + R), 3)]
    ol['least_to_blank_edge'] = round(min(ol['cut_extent_tool_edge'][0], ol['cut_extent_tool_edge'][1]), 3)
    cx_, cy_ = rec['clamp']
    ol['clamp_zone'] = 'X >= %.1f or Y >= %.1f' % (cx_, cy_)
    ol['cuts_to_clamp_zone_mm'] = round(min(cx_ - ol['cut_extent_tool_edge'][2], cy_ - ol['cut_extent_tool_edge'][3]), 3)
    if ol['least_to_blank_edge'] < 1.0 or ol['cuts_to_clamp_zone_mm'] < 2.5:
        P.append('a cut within 1.0 of the blank edge or 2.5 of the clamp zone')
    out['outlines'] = ol

    # holes: the orbit and the core it could leave
    hel = [m for m in mv if m['tool'] == 1 and m['g'] in (2, 3) and m.get('full')]
    rho = sorted({round(S.arc_geom(m)[2], 4) for m in hel})
    out['holes'] = dict(helix_turns=len(hel), orbit_r=rho, cut_d=[round(2 * (r + R), 3) for r in rho],
                        core_r_nominal_cutter=[round(max(0.0, r - R), 4) for r in rho],
                        core_r_cutter_0_02_small=[round(max(0.0, r - (R - 0.01)), 4) for r in rho],
                        deepest=round(min(m['p1'][2] for m in hel), 3), bottom_turns_flat=sum(
                            1 for m in hel if abs(m['p0'][2] - m['p1'][2]) < 1e-9))
    out['holes']['outline_depth'] = rec['z']['out']
    if any(v > 0 for v in out['holes']['core_r_cutter_0_02_small']) or out['holes']['deepest'] > rec['z']['out'] + 1e-6:
        P.append('a hole could leave a core or does not go through: %s' % out['holes'])

    # 5. reach, shank and collet nut
    reach = {}
    for t in (1, 2):
        cc = samples(mv, t)
        zmin = float(cc[:, 2].min())
        fl = S.TOOLS[t]['flute']
        reach['T%d' % t] = dict(deepest_z=round(zmin, 3), into_metal=round(min(-zmin, T), 3), flute=fl,
                                shank_over_top=round(zmin + fl, 3))
        if zmin + fl < 0.5:
            P.append('T%d: the shank comes within 0.5 of the sheet top' % t)
    zlow = min(float(samples(mv, 1)[:, 2].min()), float(samples(mv, 2)[:, 2].min()))
    reach['collet_nut_lowest_over_sheet'] = round(zlow + S.STICK, 2)
    reach['clamp_max'] = lim['clamp_max']
    reach['nut_reaches_x'] = round(float(allc[allc[:, 2] < 2.5][:, 0].max()) + S.NUT_R, 2)
    if zlow + S.STICK < lim['clamp_max'] + 2.0:
        P.append('the collet nut comes within 2 of a %.0f clamp' % lim['clamp_max'])
    out['reach'] = reach

    # 6. the zero set wrong, and the sheet off its thickness
    zo = {}
    if not a.quick:
        cases = [('X +0.5', dict(dx=0.5)), ('X -0.5', dict(dx=-0.5)), ('Y +0.5', dict(dy=0.5)), ('Y -0.5', dict(dy=-0.5)),
                 ('Z 0.5 low', dict(z_top=0.5)), ('Z 0.5 high', dict(z_top=-0.5)),
                 ('sheet 0.05 thicker', dict(T=T + 0.05)), ('sheet 0.05 thinner', dict(T=T - 0.05)),
                 ('Z 0.5 high and sheet 0.05 thicker', dict(z_top=-0.5, T=T + 0.05))]
        for name, kw in cases:
            TT = kw.pop('T', T)
            m2, sh2, r2 = sim(lines, TT, **kw)
            rp = rapid_report(m2, r2, False)
            fr = freed(sh2, parts, TT)
            hole_thru = []
            X2, Y2 = np.meshgrid(sh2.xs, sh2.ys)
            th2 = sh2.through()
            for q in parts:
                for hx, hy, hr in q['holes']:
                    m_ = np.hypot(X2 - hx, Y2 - hy) <= rec['orbit'] + R - 2 * G
                    hole_thru.append(bool(th2[m_].all()))
            zo[name] = dict(rapids_cutting=rp['rapids_cutting'], first=rp['first'][:3],
                            least_clear_not_a_lift=rp['least_clear_not_a_lift'], freed=fr['ok'],
                            loose_pieces=fr['loose_pieces_mm2'], holes_through=hole_thru)
            if rp['rapids_cutting']:
                P.append('zero %s: %d rapids cut metal' % (name, rp['rapids_cutting']))
            if not fr['ok']:
                P.append('zero %s: the inlays are not freed: %s' % (name, fr))
            if not all(hole_thru):
                P.append('zero %s: a hole is not through: %s' % (name, hole_thru))
    out['zero_off'] = zo

    # 7. the skill's fixture check: the bed, the L-bracket, two clamps in the clamp zone, the collet nut
    fx = None
    if os.path.exists(FIXTURE):
        cmd = ['python3', '-I', FIXTURE, path, '--stock-corner', '15,15', '--stock-thickness', '%.2f' % T,
               '--board', '3', '--stock-size', '100,100', '--json',
               '--clamp', '%.1f,40,125,52,12' % (88.0), '--clamp', '20,%.1f,32,125,12' % (88.0),
               '--svg', os.path.join(NC, 'bed.svg')]
        r = subprocess.run(cmd, capture_output=True, text=True)
        try:
            fj = json.loads(r.stdout)
            fx = dict(exit=r.returncode, ok=fj.get('ok'), issues=fj.get('issues', [])[:10],
                      assumptions=fj.get('assumptions', []), command=' '.join(cmd[1:]).replace(GIZMO + '/', ''))
        except Exception:
            fx = dict(exit=r.returncode, error=(r.stdout + r.stderr)[-600:])
        if not fx.get('ok'):
            P.append('fixture_check: %s' % (fx.get('issues') or fx.get('error')))
    out['fixture_check'] = fx

    out['ok'] = not P
    out['seconds'] = round(time.time() - t0, 1)
    json.dump(out, open(os.path.join(NC, 'check.json'), 'w'), indent=1, default=float)
    np.savez_compressed(os.path.join(NC, 'sim.npz'), top=sh.top.astype(np.float32), bot=sh.bot.astype(np.float32),
                        xs=sh.xs, ys=sh.ys, g=sh.g)
    print('check: %s, %d problems, %.0f s' % ('OK' if out['ok'] else 'FAILED', len(P), out['seconds']))
    for x in P[:30]:
        print('  ' + x)
    sys.exit(0 if out['ok'] else 1)


if __name__ == '__main__':
    main()
