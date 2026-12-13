"""
The two big band covers on the 72.6 offcut (caps_72.py), bottom side, continued from the star chart, brought to the
2026-12-12 rules (Kai, 2026-12-12: "can we continue with the unfinished oak plates now from before? Tell me what
orientation it needs to be in as well", then "it's the headband cat ... It's a 72-ish mil by 108-ish").
README.md, "Continuing the caps on 2026-12-12".

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/caps72_continue.py

Reads nc/caps_72/caps_BOTTOM_page_T2_and_outline_only.cnc (written 2026-12-06 22:12, never sent) and writes
nc/caps_72/caps_BOTTOM_page_T2_and_outline_only_2026-12-12.cnc: the same cuts, with the smallest changes that bring
it to the Carvera Z1 rules (opencamlib-cam skill):
  - Z feeds capped at 600, as wing_oak/oak_nc.zfeed does (a straight move down at F360);
  - every rapid below 0.3 over Z0 other than a straight lift made a feed, as wing_oak/resume_menu.convert_low_rapids
    does, each following line keeping its own mode and feed;
  - the move down right after T2's tool change dropped (the spindle parks over the tool setter), its mode and feed
    passed on;
  - the first move down a feed at F300 from 0.5 over Z0;
  - the comments made one plain (...) each, and a new header: orientation, zero, touch-off, holding, time, after.
It writes the file only if every check passes, simulated in block1's height map (nc_sim, BLOCK1_LAYOUT on caps_72's
layout) after caps_TOP, the page turn and caps_BOTTOM_page up to T3's rest pass, and again with T3's rest run (as
caps_BOTTOM_page wrote it, and as the raised from_rest_no_rub file did):
  - the same wood left as the 22:12 file, from every one of those starting points;
  - the same moves below 0.5 over Z0, in the same order;
  - no rapid within 0.3 of the wood as cut at that moment;
  - Z feeds at most 600, feeds at most 1200, nothing down after a tool change before an XY move, the first move down
    at F300 from 0.5 over Z0, every comment plain;
  - the touch-off spot uncut stock top, full height, to the end;
  - both caps joined to the frame by more than their tabs until the free cut, then by their tabs only; nothing loose;
  - the zero-off audit: no rapid meets wood with the zero 0.5 off in X or Y, 0.5 low in Z, or both;
  - block1's travel check.
A report goes to $CAPS72_SCRATCH (default: the temp folder) as caps72_continue.json. An existing output that differs
is copied to superseded/ first, never overwritten there.
"""
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OAK = os.path.normpath(os.path.join(HERE, '..', 'wing_oak'))
DIR = os.path.join(HERE, 'caps_72')
NCD = os.path.join(HERE, 'nc', 'caps_72')
SRC = os.path.join(NCD, 'caps_BOTTOM_page_T2_and_outline_only.cnc')
OUT = os.path.join(NCD, 'caps_BOTTOM_page_T2_and_outline_only_2026-12-12.cnc')
TOP = os.path.join(NCD, 'caps_TOP.cnc')
PAGE = os.path.join(NCD, 'caps_BOTTOM_page.cnc')
REST_RAISED = os.path.join(NCD, 'caps_BOTTOM_page_from_rest_no_rub.cnc')
SCRATCH = os.environ.get('CAPS72_SCRATCH') or os.path.join(tempfile.gettempdir(), 'caps72_continue')

os.environ['BLOCK1_LAYOUT'] = os.path.join(DIR, 'layout.json')      # as caps_72.py: nc_sim reads it on import
sys.path.insert(0, HERE)
sys.path.append(OAK)
import numpy as np                                                    # noqa: E402
import nc_sim as N                                                    # noqa: E402
import holes_nc as H                                                  # noqa: E402
import ring_nc as RN                                                  # noqa: E402
import tabs as TB                                                     # noqa: E402
import oak_nc as ONC                                                  # noqa: E402
import resume_menu as RM                                              # noqa: E402

RM.N, RM.np, RM.ONC, RM.H, RM.RN = N, np, ONC, H, RN                  # what resume_menu.init would set, for this blank
assert N.LAY['block'] == [72.6, 105.0, 21.5] and N.FLIP == 'x'

W_BUILT = 72.6              # the width the bottom side was built for (the page turn mirrors X about it)
FACED = 21.0                # the board's thickness after the top's facing
TOUCH = (36.3, 90.0)        # the Z touch-off spot in this setup: uncut stock top at the back (the 12-06 files' spot)
TOUCH_R = 3.0               # uncut and at full height this far round it
F_FIRST = 300               # the first move down: a feed from 0.5 over Z0 (resume_at's)
MARGIN = 0.3                # no rapid this close to the wood
THIN = 0.1                  # wood thinner than this does not join two cells
LOOSE_MM2 = 0.05            # a piece of wood not joined to the frame and bigger than this is loose
CRUMB_MM3, HOLE_R = 2.0, 2.0   # ... unless it is smaller than this and inside a bolt hole: a crumb (README)
HOLES = json.load(open(os.path.join(DIR, 'holes.json')))
SHIFTS = ((0.5, 0, 0), (-0.5, 0, 0), (0, 0.5, 0), (0, -0.5, 0), (0, 0, -0.5),
          (0.5, 0, -0.5), (-0.5, 0, -0.5), (0, 0.5, -0.5), (0, -0.5, -0.5))   # the zero-off audit, one axis and XY with Z low
CLAMP_TALL_Y, CLAMP_TALL_H = 79, 15   # clamp room the skill's fixture_check.py passes (collet nut r8, 2 margin)
CLAMP_LOW_Y, CLAMP_LOW_H = 72, 4
COMMENT_OK = re.compile(r'^[^();]*(\([^()]*\)\s*)?$')
BOTTOM = N.bottom_xy
FREE_TITLE = '(Free the parts'


def md5(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


def code(s):
    return RM.code(s)


# ------------------------------------------------------------------------------------------------ the changes
def zfeed(lines):
    """oak_nc.zfeed on a scratch copy (it works on a file). Returns (lines, moves slowed, entry notes reworded)."""
    os.makedirs(SCRATCH, exist_ok=True)
    tmp = os.path.join(SCRATCH, 'zfeed_%d.cnc' % os.getpid())
    open(tmp, 'w').write('\n'.join(lines) + '\n')
    n = ONC.zfeed(tmp)
    out = open(tmp).read().splitlines()
    notes = sum(1 for a, b in zip(lines, out) if a != b and a.startswith('(safe entry'))
    return out, n, notes


def first_descent(lines):
    """The first move below 0.5 over Z0: made a rapid to Z0.5 and then a straight feed down at F_FIRST. It must be a
    straight move down (no XY): the program's is the T2 spot's descent after the first XY move."""
    for i, s in enumerate(lines):
        w = RM.words(code(s))
        if 'Z' in w and w['Z'] < 0.5 - 1e-9:
            if 'X' in w or 'Y' in w:
                raise SystemExit('the first move down is not straight: line %d %s' % (i + 1, s))
            gs = [int(g) for g in re.findall(r'G(\d+)', code(s)) if int(g) in (0, 1, 2, 3)]
            new = ['G0 Z0.500 (first move down: a rapid to 0.5 over Z0, then a feed)', 'G1 Z%.3f F%d' % (w['Z'], F_FIRST)]
            out = lines[:i] + new + lines[i + 1:]
            # the next motion line ran in this line's mode and feed: say so if it carried no G or F of its own
            for k in range(i + 2, len(out)):
                c = code(out[k])
                wk = RM.words(c)
                if not any(q in wk for q in 'XYZ'):
                    continue
                gk = [int(g) for g in re.findall(r'G(\d+)', c) if int(g) in (0, 1, 2, 3)]
                mode = gs[-1] if gs else 0
                if not gk:
                    out[k] = 'G%d %s' % (mode, out[k].strip())
                    gk = [mode]
                if gk[-1] in (1, 2, 3) and 'F' not in wk:
                    if 'F' not in w:
                        raise SystemExit('the move after the first descent has no feed to keep')
                    out[k] = RM.set_f(out[k], w['F'])
                break
            return out, s.strip()
    raise SystemExit('no move down')


def plain_comment(s):
    """One plain (...) at the end of the line: brackets inside become commas, a ';' a comma."""
    m = re.match(r'^([^(]*)\((.*)\)\s*$', s)
    if not m or COMMENT_OK.match(s):
        return s
    inner = m.group(2).replace(';', ',')
    inner = re.sub(r'\s*\(\s*', ', ', inner)
    inner = re.sub(r'\s*\)\s*', ', ', inner)
    inner = re.sub(r',\s*,', ',', inner).strip(' ,')
    return '%s(%s)' % (m.group(1), inner)


def transform(orig):
    """The 22:12 file's body (its 3 header lines go) brought to today's rules. Returns (body, counts)."""
    assert orig[0].startswith('(two big band covers - BOTTOM SIDE CONTINUED from the star chart') and orig[3] == 'G90 G94'
    body = orig[3:]
    c = {'moves_z_over_600': zrate_moves(body)}
    body, c['z_feeds_capped'], c['entry_notes_reworded'] = zfeed(body)
    RM.MARGIN = MARGIN
    before = body
    body, c['low_rapids_made_feeds'] = RM.convert_low_rapids(body)
    c['other_lines_touched_by_the_conversion'] = sum(1 for a, b in zip(before, body) if a != b and RM.LOW_NOTE not in b) \
        if len(before) == len(body) else None
    after_m6 = RM.post_m6_low(body)
    body, c['moves_down_after_m6_dropped'] = RM.drop_post_m6_low(body)
    c['dropped_after_m6'] = [s for _, s in after_m6]
    body, c['first_descent_was'] = first_descent(body)
    fixed = [s for s in body if plain_comment(s) != s]
    body = [plain_comment(s) for s in body]
    c['comments_fixed_in_body'] = fixed
    return body, c


def header(minutes, c):
    return [
        '(two big band covers plate1_L and plate1_R - BOTTOM SIDE, the faces, CONTINUED from the star chart. '
        'Rework 2026-12-12 of caps_BOTTOM_page_T2_and_outline_only.cnc of 2026-12-06 22:12, the same cuts)',
        '(ORIENTATION: the bottom side, carved faces UP, as the faces were cut on 2026-12-06. It was turned over like a '
        'page from the top side: the front edge stays at the front, the top side\'s right edge is now on the left)',
        '(XY ZERO: X0 Y0 on the front-left corner of the board as it lies now: X0 on the left edge, Y0 on the front '
        'edge, as on 2026-12-06. MEASURE X across the board: the bottom side was built for %.1f. If it is more than 0.3 '
        'off, stop and tell me: the outline then misses the back\'s slot by the difference)' % W_BUILT,
        '(XY CHECK before the start: jog the point of the bit over X50.0 Y25.96, the plate1_L countersink, and X13.81 Y48.57, the '
        'plate1_R one. The point should sit in the middle of each)',
        '(Z ZERO: touch off on the uncut stock top at X%.1f Y%.1f, the back of the board, full height %.1f over the bed. '
        'It stays uncut to the end of this file. Never on the carved faces. Every height in this file is from there)'
        % (TOUCH[0], TOUCH[1], FACED),
        '(HOLDING: tape plus clamps. Clamps on the back only: from Y%d back up to %d over the stock top, or from Y%d '
        'back if no more than %d over it - the collet nut passes over Y%d to %d while the outline runs deep. Keep a 10 mm '
        'circle round X%.1f Y%.1f clear. Nothing on the faces, the front or the sides)'
        % (CLAMP_TALL_Y, CLAMP_TALL_H, CLAMP_LOW_Y, CLAMP_LOW_H, CLAMP_LOW_Y, CLAMP_TALL_Y, TOUCH[0], TOUCH[1]),
        '(TIME: about %.1f min by nc_time.py, plus 2 tool changes. The 22:12 file was %.1f)' % (minutes[1], minutes[0]),
        '(WHAT: T2 spots the two 1.0 holes 0.8 deep and cuts the star chart. T20 cuts the outline to 10.04 with a 2 mm '
        'skin, then frees the parts last, in 1 mm steps down to 13.04, held by 6 tabs 1.0 thick. No T3 rest, no T5)',
        '(CHANGED from the 22:12 file: %d moves whose Z ran over 600 slowed to 600, %d rapids below 0.3 over Z0 made feeds, the move down '
        'after T2 is loaded dropped, the first move down a feed at F%d from 0.5, two comments made plain)'
        % (c['moves_z_over_600'], c['low_rapids_made_feeds'], F_FIRST),
        '(AFTER: cut the 6 tabs, 3 a cap, 1.0 thick and 3 wide, and sand them flush. Drill the two 1.0 holes by hand '
        'at the T2 spots, plate1_R at X7.61 Y14.12 and plate1_L at X43.80 Y60.41 in this setup, square to the face)',
    ]


# ------------------------------------------------------------------------------------------------ the simulation
def points(lines):
    """N.moves' points for the whole program, and for each the index of the line it came from."""
    st, pts, at = {}, [], []
    for i, s in enumerate(lines):
        p, _, _ = N.moves([s], st)
        pts += p
        at += [i] * len(p)
    return pts, at


def cut(surf, pts, to_model, shift=(0.0, 0.0, 0.0)):
    if shift != (0.0, 0.0, 0.0):
        pts = [(None if p[0] is None else p[0] + shift[0], None if p[1] is None else p[1] + shift[1],
                None if p[2] is None else p[2] + shift[2], p[3], p[4]) for p in pts]
    N.RAPID_CUTS.clear()
    N.cut(surf, pts, 0, to_model)
    return list(N.RAPID_CUTS)


def cached(name, key, make):
    os.makedirs(SCRATCH, exist_ok=True)
    f = os.path.join(SCRATCH, '%s_%s.npy' % (name, key[:12]))
    if os.path.exists(f):
        return np.load(f)
    a = make()
    np.save(f, a)
    return a


def zeros():
    return np.zeros((int(round(N.W / N.PX)), int(round(N.L / N.PX))))


def line_of(lines, pred, start=0):
    return next(i for i in range(start, len(lines)) if pred(lines[i]))


def pre_states():
    """The bottom side's wood before this file, in the setup's frame (block top 0, deeper negative): what is known
    to be cut and the worst cases for what is not known."""
    page = open(PAGE).read().splitlines()
    rest0 = line_of(page, lambda s: s.startswith('(Rest - plate1_L'))
    t5a = line_of(page, lambda s: s.startswith('(Pilot holes - T5'))
    t5b = line_of(page, lambda s: s.startswith('(Countersinks - T3'))
    star = line_of(page, lambda s: s.startswith('(Star chart - T2'))
    raised = open(REST_RAISED).read().splitlines()
    r0 = line_of(raised, lambda s: s.startswith('(Rest - T3'))
    r1 = line_of(raised, lambda s: s.startswith('(Star chart - T2'))
    key = md5(PAGE) + md5(REST_RAISED)

    def run(lines_list):
        def make():
            s = zeros()
            for ln in lines_list:
                cut(s, points(ln)[0], BOTTOM)
            return s
        return make
    no_t5 = page[:t5a] + page[t5b:rest0]
    st = {
        'no_T5_no_rest': cached('pre_noT5', key, run([no_t5])),
        'T5_holes_no_rest': cached('pre_T5', key, run([page[:rest0]])),
        'rest_as_page': cached('pre_restpage', key, run([page[:star]])),
        'rest_raised_file': cached('pre_restraised', key, run([page[:rest0], raised[r0:r1]])),
    }
    st['both_rests'] = cached('pre_bothrests', key, run([page[:star], raised[r0:r1]]))
    return st, dict(page_rest_line=rest0 + 1, page_t5=[t5a + 1, t5b], page_star_line=star + 1,
                    raised_rest=[r0 + 1, r1])


def top_state():
    return cached('top', md5(TOP), lambda: (lambda s: (cut(s, points(open(TOP).read().splitlines())[0], lambda x, y: (x, y)), s)[1])(zeros()))


# ------------------------------------------------------------------------------------------------ joined / loose
def tab_mask():
    tl = json.load(open(os.path.join(NCD, 'tabs.json')))
    zs = TB.zones([(t[0], np.array(t[1]), np.array(t[2]), t[3]) for t in tl])
    nx, ny = zeros().shape
    X, Y = np.meshgrid((np.arange(nx) + 0.5) * N.PX, (np.arange(ny) + 0.5) * N.PX, indexing='ij')
    m = np.zeros((nx, ny), bool)
    for _, a, b, hw, _ in zs:
        ab = b - a
        t = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        m |= np.hypot(X - (a[0] + t * ab[0]), Y - (a[1] + t * ab[1])) <= hw
    return m, len(tl)


PART_CELLS = None


def part_cells():
    global PART_CELLS
    if PART_CELLS is None:
        from scipy.ndimage import binary_erosion
        PART_CELLS = {}
        for n in N.LAY['parts']:
            top, _ = N.envelopes([n])
            PART_CELLS[n] = binary_erosion(~np.isnan(top), iterations=5)     # 0.5 inside the outline
    return PART_CELLS


def pieces(s1, s2, drop=None):
    """Label the wood: cells joined where their columns of wood overlap by more than THIN (model z: the top side's
    surface T + s1, the bottom side's -s2)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    zt, zb = N.T + s1, -s2
    ok = (zt - zb) > THIN
    if drop is not None:
        ok &= ~drop
    nx, ny = ok.shape
    idx = np.arange(nx * ny).reshape(nx, ny)
    h = ok[:-1, :] & ok[1:, :] & (np.minimum(zt[:-1, :], zt[1:, :]) - np.maximum(zb[:-1, :], zb[1:, :]) > THIN)
    v = ok[:, :-1] & ok[:, 1:] & (np.minimum(zt[:, :-1], zt[:, 1:]) - np.maximum(zb[:, :-1], zb[:, 1:]) > THIN)
    r = np.concatenate([idx[:-1, :][h], idx[:, :-1][v]])
    c = np.concatenate([idx[1:, :][h], idx[:, 1:][v]])
    g = coo_matrix((np.ones(len(r)), (r, c)), shape=(nx * ny, nx * ny))
    _, lab = connected_components(g, directed=False)
    lab = lab.reshape(nx, ny)
    lab[~ok] = -1
    return lab, zt - zb


def joined(s1, s2, tabs):
    """Each part joined to the frame (the touch-off spot's wood) with and without its tab zones, and the loose pieces."""
    tx, ty = BOTTOM(*TOUCH)
    fi, fj = int(tx / N.PX), int(ty / N.PX)
    out = {}
    for name, drop in (('with_tabs', None), ('without_tabs', tabs)):
        lab, th = pieces(s1, s2, drop)
        frame = lab[fi, fj]
        assert frame >= 0
        parts = {}
        for n, m in part_cells().items():
            ls = lab[m & (lab >= 0)]
            parts[n] = bool(ls.size) and bool((ls == frame).mean() > 0.5)
        out[name] = parts
        if drop is None:
            loose, crumbs = [], []
            ids, cnt = np.unique(lab[lab >= 0], return_counts=True)
            for k, n_ in zip(ids, cnt):
                if k == frame or n_ * N.PX ** 2 < LOOSE_MM2:
                    continue
                m = lab == k
                ii, jj = np.nonzero(m)
                x, y = BOTTOM(ii.mean() * N.PX, jj.mean() * N.PX)
                vol = float(th[m].sum() * N.PX ** 2)
                d = dict(mm2=round(float(n_ * N.PX ** 2), 2), mm3=round(vol, 2), x=round(float(x), 1), y=round(float(y), 1),
                         thick=round(float(th[m].max()), 2))
                # a crumb: inside a bolt hole and under CRUMB_MM3 (the core the top side's T5 helix left in each 3.6 hole,
                # cut loose from below by the hole's loop at the skin depth and milled away by the next level)
                mx, my = ii.mean() * N.PX, jj.mean() * N.PX
                crumb = vol < CRUMB_MM3 and any(math.hypot(mx - h['x'], my - h['y']) < HOLE_R for h in HOLES)
                (crumbs if crumb else loose).append(d)
            out['loose'] = sorted(loose, key=lambda d: -d['mm2'])[:10]
            out['crumbs'] = sorted(crumbs, key=lambda d: -d['mm2'])[:10]
    return out


# ------------------------------------------------------------------------------------------------ the checks
def checks(old_body, new, pre, s1, tabs):
    rep, bad = {}, []
    # rules on the text
    zmax, fmax, where = RM.feed_limits(new)
    rep['z_feed_max'] = round(zmax, 1)
    rep['feed_max'] = fmax
    rep['z_feed_max_22_12_file'] = round(RM.feed_limits(old_body)[0], 1)
    if zmax > ONC.Z_MAX + 0.5:
        bad.append('Z at %.0f on line %s' % (zmax, where))
    if fmax > 1200:
        bad.append('feed %s' % fmax)
    rep['z_over_600_moves'] = dict(old=zrate_moves(old_body), new=zrate_moves(new))
    rep['low_rapids_left'] = RM.low_rapids(new, 0.0)
    rep['low_rapids_in_22_12_file'] = len(RM.low_rapids(old_body, 0.0))
    if rep['low_rapids_left']:
        bad.append('rapids below 0.3 over Z0: %s' % rep['low_rapids_left'][:3])
    rep['down_after_m6'] = RM.post_m6_low(new)
    rep['down_after_m6_in_22_12_file'] = RM.post_m6_low(old_body)
    if rep['down_after_m6']:
        bad.append('down after a tool change: %s' % rep['down_after_m6'])
    badc = [(i + 1, s) for i, s in enumerate(new) if not COMMENT_OK.match(s)]
    rep['comment_lines_not_plain'] = badc
    if badc:
        bad.append('comments: %s' % badc[:3])
    mode, f, z = 0, None, None
    for i, s in enumerate(new):                   # the first move below 0.5: a straight feed at F_FIRST or slower from 0.5
        c = code(s)
        gs = [int(g) for g in re.findall(r'G(\d+)', c) if int(g) in (0, 1, 2, 3)]
        mode = gs[-1] if gs else mode
        w = RM.words(c)
        f = w.get('F', f)
        if 'Z' in w and w['Z'] < 0.5 - 1e-9:
            ok = mode == 1 and 'X' not in w and 'Y' not in w and (f or 1e9) <= F_FIRST and z is not None and z >= 0.5 - 1e-9
            rep['first_move_down'] = dict(line=i + 1, text=s, ok=ok)
            if not ok:
                bad.append('first move down: %s' % s)
            break
        z = w.get('Z', z)
    try:
        H.check_travel(new, 'caps_BOTTOM_continue')
        rep['travel'] = 'ok'
    except Exception as e:                        # noqa: BLE001
        rep['travel'] = str(e)
        bad.append(str(e))
    # the same moves below 0.5 over Z0, in order
    po, _ = points(old_body)
    pn, at = points(new)
    lo = [(round(p[0], 4), round(p[1], 4), round(p[2], 4), p[3]) for p in po if p[2] is not None and p[2] < 0.5 and p[0] is not None]
    ln = [(round(p[0], 4), round(p[1], 4), round(p[2], 4), p[3]) for p in pn if p[2] is not None and p[2] < 0.5 and p[0] is not None]
    rep['same_moves_below_0_5'] = lo == ln
    if lo != ln:
        bad.append('the moves below 0.5 differ')
    # wood, rapids, touch-off, joined, zero off: from every starting point
    tx, ty = BOTTOM(*TOUCH)
    ti, tj = int(tx / N.PX), int(ty / N.PX)
    rr = int(TOUCH_R / N.PX)
    yy, xx = np.mgrid[-rr:rr + 1, -rr:rr + 1]
    disc = np.hypot(xx, yy) * N.PX <= TOUCH_R
    top_ok = bool(np.all(np.abs(s1[ti - rr:ti + rr + 1, tj - rr:tj + rr + 1][disc] + 0.5) < 0.01))
    rep['touch_spot_top_side_only_faced'] = top_ok
    if not top_ok:
        bad.append('the touch-off spot was cut from the top side beyond the facing')
    free_line = line_of(new, lambda s: s.startswith(FREE_TITLE))
    t20 = line_of(new, lambda s: re.match(r'T20M6', code(s)) is not None)
    sections = [i for i, s in enumerate(new) if s.startswith('(') and i > 0 and not s.startswith('(safe') and not s.startswith('(was')
                and not s.startswith('(first')]
    snaps = sorted(set(sections + [t20, free_line] + list(range(free_line, len(new), 150)) + [len(new)]))
    rep['states'] = {}
    for name, s2 in pre.items():
        r = {}
        a = s2.copy()
        cut(a, po, BOTTOM)
        b = s2.copy()
        cut(b, pn, BOTTOM)
        r['same_wood_max_diff'] = float(np.abs(a - b).max())
        if r['same_wood_max_diff'] > 1e-9:
            bad.append('%s: the wood differs by %.4f' % (name, r['same_wood_max_diff']))
        r['touch_spot_uncut_at_start'] = bool(np.all(np.abs(s2[ti - rr:ti + rr + 1, tj - rr:tj + rr + 1][disc]) < 1e-9))
        r['touch_spot_uncut_at_end'] = bool(np.all(np.abs(b[ti - rr:ti + rr + 1, tj - rr:tj + rr + 1][disc]) < 1e-9))
        if not (r['touch_spot_uncut_at_start'] and r['touch_spot_uncut_at_end']):
            bad.append('%s: the touch-off spot is cut' % name)
        badr, worst = RM.rapid_margins(new, 'bottom', s2.copy(), 0.0, MARGIN)
        r['rapids_within_0_3'] = [(q[0] + 1,) + tuple(q[1:]) for q in badr[:10]]
        r['rapid_least_clearance'] = round(worst, 3)
        if badr:
            bad.append('%s: %d rapids within %.1f of the wood' % (name, len(badr), MARGIN))
        bo, wo = RM.rapid_margins(old_body, 'bottom', s2.copy(), 0.0, MARGIN)
        r['22_12_file_rapids_within_0_3'] = len(bo)
        r['22_12_file_rapid_least_clearance'] = round(wo, 3)
        off = {}
        for sh in SHIFTS:
            rc = cut(s2.copy(), pn, BOTTOM, sh)
            off[str(sh)] = len(rc)
            if rc:
                bad.append('%s: zero off %s: %d rapid points meet wood, first %s' % (name, sh, len(rc), rc[:2]))
        r['zero_off_rapid_points_into_wood'] = off
        off_old = {}
        for sh in SHIFTS:
            off_old[str(sh)] = len(cut(s2.copy(), po, BOTTOM, sh))
        r['22_12_file_zero_off_rapid_points_into_wood'] = off_old
        # joined / loose through the run
        c = s2.copy()
        prev = 0
        j_log = []
        for k in snaps:
            seg = [q for q, li in zip(pn, at) if prev <= li < k]
            if prev > 0:
                before = [q for q, li in zip(pn, at) if li < prev]
                seg = before[-1:] + seg
            cut(c, seg, BOTTOM)
            prev = k
            j = joined(s1, c, tabs)
            in_free = k > free_line
            need_skin = not in_free
            ok = all(j['with_tabs'].values()) and not j['loose'] and (all(j['without_tabs'].values()) if need_skin else True)
            j_log.append(dict(line=k, ok=ok, **j))
            if not ok:
                bad.append('%s line %d: joined %s, without tabs %s, loose %s' % (name, k, j['with_tabs'], j['without_tabs'], j['loose'][:2]))
        end = j_log[-1]
        r['at_end_joined_by_tabs'] = end['with_tabs']
        r['at_end_joined_without_tabs'] = end['without_tabs']
        if any(end['without_tabs'].values()):
            bad.append('%s: at the end a part is still joined by more than its tabs: %s' % (name, end['without_tabs']))
        r['joined_checks'] = len(j_log)
        r['joined_by_skin_until_line'] = max((q['line'] for q in j_log if all(q['without_tabs'].values())), default=None)
        r['loose_anywhere'] = [q['loose'] for q in j_log if q['loose']][:3]
        r['crumbs_at_end'] = end['crumbs']
        r['crumbs_first_at_line'] = next((q['line'] for q in j_log if q['crumbs']), None)
        r['crumbs_last_at_line'] = max((q['line'] for q in j_log if q['crumbs']), default=None)
        r['crumbs_most'] = max((q['crumbs'] for q in j_log), key=len)
        r['22_12_file_crumbs_at_end'] = joined(s1, a, tabs)['crumbs']
        rep['states'][name] = r
        print(name, {k: v for k, v in r.items() if k not in ('zero_off_rapid_points_into_wood', '22_12_file_zero_off_rapid_points_into_wood')}, flush=True)
    return rep, bad


FIXTURE = os.path.expanduser('~/.claude/skills/opencamlib-cam/carvera-z1/tools/fixture_check.py')


def fixture(path):
    """The skill's fixture_check.py with the header's two clamp rooms, each as a clamp the whole width of the board."""
    out = {}
    for name, y, h in (('tall', CLAMP_TALL_Y, CLAMP_TALL_H), ('low', CLAMP_LOW_Y, CLAMP_LOW_H)):
        r = subprocess.run(['python3', '-I', FIXTURE, path, '--stock-corner', '15,15', '--stock-thickness', '%.1f' % FACED,
                            '--stock-size', '%.1f,%.1f' % (W_BUILT, N.L), '--board', '0.2',
                            '--clamp', '0,%g,%.1f,%.1f,%g' % (y, W_BUILT, N.L, h)], capture_output=True, text=True)
        out[name] = dict(exit=r.returncode, last=r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-300:])
    return out


def zrate_moves(lines):
    """Feed moves (straight G1) whose Z part runs faster than Z_MAX."""
    mode, f, p, n = 0, None, [None, None, None], 0
    for s in lines:
        c = code(s)
        if re.match(r'G(28|53)\b', c):
            continue
        gs = [int(g) for g in re.findall(r'G(\d+)', c) if int(g) in (0, 1, 2, 3)]
        mode = gs[-1] if gs else mode
        w = RM.words(c)
        f = w.get('F', f)
        if not any(k in w for k in 'XYZ'):
            continue
        q = [w.get(k, p[j]) for j, k in enumerate('XYZ')]
        if mode == 1 and None not in p and None not in q and f:
            dl = math.sqrt(sum((a - b) ** 2 for a, b in zip(p, q)))
            if dl > 1e-9 and f * abs(q[2] - p[2]) / dl > ONC.Z_MAX + 0.5:
                n += 1
        p = q
    return n


def nc_time(path):
    r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'nc_time.py'), path], capture_output=True, text=True)
    m = re.search(r':\s*([\d.]+) min', r.stdout.splitlines()[0] if r.stdout else '')
    return float(m.group(1))


def clamp_room(new):
    """The lowest tool tip anywhere over the back strip, Y over 70 with the bit's edge: what a clamp there must stay under."""
    pts, _ = points(new)
    lo = None
    for (x, y, z, t, _) in pts:
        if x is None or y is None or z is None:
            continue
        r = N.TOOLS.get(t, (3.175,))[0] / 2
        if y + r > 70.0:
            lo = z if lo is None else min(lo, z)
    return lo


def main():
    orig = open(SRC).read().splitlines()
    body, c = transform(orig)
    os.makedirs(SCRATCH, exist_ok=True)
    tmp = os.path.join(SCRATCH, os.path.basename(OUT))
    open(tmp, 'w').write('\n'.join(['(header)'] + body) + '\n')
    t_new = nc_time(tmp)
    t_old = nc_time(SRC)
    new = header((t_old, t_new), c) + body
    open(tmp, 'w').write('\n'.join(new) + '\n')
    assert abs(nc_time(tmp) - t_new) < 0.05
    print('changes:', json.dumps({k: v for k, v in c.items()}, indent=1), flush=True)
    s1 = top_state()
    pre, where = pre_states()
    tabs, n_tabs = tab_mask()
    rep, bad = checks(orig[3:], new, pre, s1, tabs)
    rep['fixture_check'] = fixture(tmp)
    for k, v in rep['fixture_check'].items():
        if v['exit'] != 0:
            bad.append('fixture_check, %s clamps: %s' % (k, v['last']))
    rep.update(changes=c, minutes=dict(old=t_old, new=t_new), pre_state_lines=where, tabs=n_tabs,
               clamp_back_strip_lowest_tip=clamp_room(new), lines=dict(old=len(orig), new=len(new)))
    rep['header'] = new[:len(header((t_old, t_new), c))]
    rep['fails'] = bad
    if bad:
        rep['status'] = 'NOT WRITTEN'
    else:
        if os.path.exists(OUT) and open(OUT).read() != '\n'.join(new) + '\n':
            sup = os.path.join(HERE, 'superseded')
            os.makedirs(sup, exist_ok=True)
            bk = os.path.join(sup, '%s_%s.cnc' % (os.path.basename(OUT)[:-4], md5(OUT)[:8]))
            if not os.path.exists(bk):
                shutil.copy2(OUT, bk)
            rep['backup'] = bk
        open(OUT, 'w').write('\n'.join(new) + '\n')
        rep['status'] = 'written'
        rep['md5'] = md5(OUT)
        rep['file'] = OUT
    json.dump(rep, open(os.path.join(SCRATCH, 'caps72_continue.json'), 'w'), indent=1, default=str)
    print('status:', rep['status'], rep.get('md5'), 'fails:', bad[:10])
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
