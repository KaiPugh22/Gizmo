"""Independent machine-safety review of the wing_oak restart files. Own reader (gp.py), own kernel (hm.c).
usage: python -I review.py <job> [restart-file-glob-substring]"""
import sys, os, re, json, math, glob, hashlib, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gp, sim

ROOT = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_oak'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.environ.get('REVIEW_OUT', 'out'))
os.makedirs(OUT, exist_ok=True)
JOBS = {'blocks': dict(W=45.0, L=138.0, T=21.5, ftop=0.5, fbot=1.0),
        'servo_caps': dict(W=47.0, L=95.0, T=20.5, ftop=0.5, fbot=0.5)}
PROGS = ['TOP', 'BOTTOM_page', 'BOTTOM_engrave', 'BOTTOM_outline']
EPS = 0.0015
OFFS = [(0.5, 0, 0), (-0.5, 0, 0), (0, 0.5, 0), (0, -0.5, 0), (0, 0, -0.5), (0.5, 0, -0.5), (-0.5, 0, -0.5), (0, 0.5, -0.5), (0, -0.5, -0.5)]

def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()

def run_orig(job, prog, start_map, snap_lines):
    """Run the original; snapshots of the map before each line in snap_lines; per-move rapid clearance and rub."""
    J = JOBS[job]
    lines, moves, ev = gp.parse(os.path.join(ROOT, 'nc', job, '%s_%s.cnc' % (job, prog)))
    m = start_map.copy()
    snaps = {}
    want = sorted(set(snap_lines))
    wi = 0
    rec = []
    for k, mv in enumerate(moves):
        while wi < len(want) and want[wi] <= mv['line']:
            snaps[want[wi]] = m.h.copy(); wi += 1
        if mv['tool'] is None:
            rec.append((1e9, 0, -1e9, 1e9)); continue
        c, n, rub, wx, wy = m.move(mv)
        rec.append((c, n, rub, m.last_inner if mv['mode'] == 0 else 1e9))
    while wi < len(want):
        snaps[want[wi]] = m.h.copy(); wi += 1
    return dict(lines=lines, moves=moves, ev=ev, final=m.h.copy(), snaps=snaps, rec=rec)

def modal_before(moves, line):
    """Original's modal state just before `line`."""
    last = None
    for mv in moves:
        if mv['line'] >= line: break
        last = mv
    return last

def _eq(u, v, sh=0.0):
    if u is None or v is None: return u is None and v is None
    return abs((u - sh) - v) < EPS

def same_pos(a, b, shift):
    if not (_eq(a['x'], b['x']) and _eq(a['y'], b['y']) and _eq(a['z'], b['z'], shift)): return False
    return ((a['mode'] not in (2, 3) or (b['mode'] == a['mode'] and abs(a['i'] - b['i']) < EPS and abs(a['j'] - b['j']) < EPS)))

def _unused(a, b, shift):
    return (abs(a['x'] - b['x']) < EPS and abs(a['y'] - b['y']) < EPS and abs((a['z'] - shift) - b['z']) < EPS
            and (a['mode'] not in (2, 3) or (b['mode'] == a['mode'] and abs(a['i'] - b['i']) < EPS and abs(a['j'] - b['j']) < EPS)))

def align(rmoves, omoves, k0, shift):
    """Greedy: each restart move either matches the next original move (from k0) or is inserted.
    Returns list of (ri, oi or None), and the original indices dropped."""
    pairs = []; dropped = []; k = k0
    for ri, rm in enumerate(rmoves):
        if k < len(omoves) and same_pos(rm, omoves[k], shift):
            pairs.append((ri, k)); k += 1; continue
        hit = None
        for d in range(1, 6):
            if k + d < len(omoves) and same_pos(rm, omoves[k + d], shift):
                hit = d; break
        if hit is not None and ri > 0:
            # only count as a drop if the restart move is not simply an inserted copy
            dropped += list(range(k, k + hit)); k += hit
            pairs.append((ri, k)); k += 1
        else:
            pairs.append((ri, None))
    dropped += list(range(k, len(omoves)))
    return pairs, dropped

def touch_ok(h, x, y, level, rad=1.5875 + 0.3, tol=0.02):
    nx, ny = h.shape
    i0, i1 = int(math.floor((x - rad) / sim.PX)), int(math.ceil((x + rad) / sim.PX))
    j0, j1 = int(math.floor((y - rad) / sim.PX)), int(math.ceil((y + rad) / sim.PX))
    if i0 < 0 or j0 < 0 or i1 >= nx or j1 >= ny:
        return False, 'off the blank'
    ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing='ij')
    cx, cy = (ii + 0.5) * sim.PX, (jj + 0.5) * sim.PX
    msk = np.hypot(cx - x, cy - y) <= rad
    v = h[i0:i1 + 1, j0:j1 + 1][msk]
    lo, hi = float(v.min()), float(v.max())
    return (abs(lo - level) <= tol and abs(hi - level) <= tol), 'min %.3f max %.3f want %.3f' % (lo, hi, level)

def header_info(lines):
    hdr = []
    for s in lines:
        if s.startswith('G') or s.startswith('M') or s.startswith('T') or s.startswith('S'):
            break
        hdr.append(s)
    return hdr

def check_restart(job, path, origs, top_final):
    J = JOBS[job]
    name = os.path.basename(path)
    mm = re.match(r'(%s_(TOP|BOTTOM_page|BOTTOM_engrave|BOTTOM_outline))_from_(\d+)_' % job, name)
    prog = mm.group(2); R = int(mm.group(3))
    O = origs[prog]
    side = 'top' if prog == 'TOP' else 'bottom'
    lines, rmoves, rev = gp.parse(path)
    res = dict(file=name, prog=prog, R=R, issues=[], notes=[])
    def bad(kind, msg): res['issues'].append((kind, msg))
    def note(msg): res['notes'].append(msg)
    # ---- header
    l1, l2 = lines[0], lines[1]
    if ('RESTART from line %d ' % R) not in l1: bad('header', 'line 1 does not name the restart line %d' % R)
    m6 = [e for e in rev if e[1] == 'M6']
    tl = re.search(r'\[(\d+) tool loads?\]', l1)
    if not tl or int(tl.group(1)) != len(m6): bad('header', 'line 1 tool loads %s vs %d M6 in file' % (tl.group(1) if tl else None, len(m6)))
    tools_l1 = re.search(r'Tools: ([^\[]+)\[', l1)
    seq = [e[2] for e in m6]
    if tools_l1:
        named = [int(t) for t in re.findall(r'T(\d+)', tools_l1.group(1))]
        if named != seq: bad('header', 'line 1 tools %s vs M6 sequence %s' % (named, seq))
    mz = re.search(r'([\d.]+) under the raw face', l2)
    shift_txt = float(mz.group(1)) if mz else None
    mt = re.search(r'Touch off at X([-\d.]+) Y([-\d.]+)', l2)
    if not mt: bad('header', 'line 2 has no touch-off X Y'); tx = ty = None
    else: tx, ty = float(mt.group(1)), float(mt.group(2))
    shift = J['ftop'] if side == 'top' else J['fbot']
    if shift_txt is None or abs(shift_txt - shift) > 1e-6: bad('zshift', 'line 2 says %s under, expected %.2f' % (shift_txt, shift))
    hdr = header_info(lines)
    ohdr = header_info(O['lines'])
    for key in ('HOLDING', 'HAND WORK AFTER', 'PARTS', 'ORDER', 'WHAT'):
        if any(('(' + key) in s for s in ohdr) and not any(('(' + key) in s for s in hdr):
            bad('header', 'original has a %s line, restart does not' % key)
    if not any('(NEXT' in s for s in hdr) and prog != 'BOTTOM_outline': bad('header', 'no NEXT line')
    res['hdr_has'] = {k: any(('(' + k) in s for s in hdr) for k in ('HOLDING', 'HAND WORK AFTER', 'HAND WORK BEFORE', 'PARTS', 'ORDER', 'NEXT', 'WHAT', 'T3 COUNTERSINKS')}
    # ---- comments
    nbadc = 0
    for i, s in enumerate(lines, 1):
        ok, why = gp.comments_ok(s)
        if not ok:
            nbadc += 1
            if nbadc <= 3: bad('comment', 'line %d: %s: %s' % (i, why, s[:120]))
    res['bad_comments'] = nbadc
    # ---- events
    for e in rev:
        if e[1] in ('G91', 'G20', 'PLANE', 'UNPARSED', 'M4') or (e[1].startswith('G') and e[1] not in ('G28',)) :
            bad('code', 'line %d %s %s' % e)
        if e[1].startswith('M') and e[1] not in ('M6', 'M3', 'M5', 'M400', 'M851', 'M852', 'M30'):
            bad('code', 'line %d %s' % (e[0], e[1]))
    # ---- alignment with the original
    k0 = next(k for k, mv in enumerate(O['moves']) if mv['line'] >= R)
    pairs, dropped = align(rmoves, O['moves'], k0, shift)
    ins = [ri for ri, oi in pairs if oi is None]
    res['inserted'] = len(ins); res['dropped'] = len(dropped)
    # dropped moves that are not pure Z lifts at/above the original's own clear heights are suspicious
    dz = [O['moves'][k] for k in dropped]
    if dropped:
        res['dropped_list'] = [(d['line'], d['mode'], d['x'], d['y'], d['z']) for d in dz[:20]]
        nonlift = [d for k, d in zip(dropped, dz) if not (d['mode'] == 0 and d['z'] >= 0.999 and abs(d['x'] - d['x0']) < EPS and abs(d['y'] - d['y0']) < EPS)
                   and not (d['mode'] == 0 and k < k0 + 3)]
        if nonlift: bad('align', '%d original moves from line %d on are not in the restart (first: line %d %s)' % (len(nonlift), R, nonlift[0]['line'], nonlift[0]['raw'].strip()))
    conv = 0; mode_bad = 0
    for ri, oi in pairs:
        if oi is None: continue
        a, b = rmoves[ri], O['moves'][oi]
        if a['mode'] != b['mode']:
            if a['mode'] == 1 and b['mode'] == 0: conv += 1
            else:
                mode_bad += 1
                if mode_bad <= 3: bad('align', 'restart line %d mode G%d where original line %d is G%d' % (a['line'], a['mode'], b['line'], b['mode']))
    res['rapid_to_feed'] = conv
    # ---- per-move state checks
    first_m6_line = m6[0][0] if m6 else None
    fz = None  # first descent
    zfast = []; xyfast = []; noF = []; fup = []; spin_bad = []; tool_bad = []; S_bad = []; wcs_bad = []; abs_bad = []; cool_bad = []
    g0_below_before_first = []
    for idx, (ri, oi) in enumerate(pairs):
        a = rmoves[ri]
        if a['absmode'] is not True or a['units'] != 'mm': abs_bad.append(a['line'])
        if a['mode'] in (1, 2, 3):
            if a['f'] is None: noF.append(a['line']); continue
            # Z rate
            if a['mode'] == 1 and a['x0'] is not None:
                d3 = math.dist((a['x0'], a['y0'], a['z0']), (a['x'], a['y'], a['z']))
                if d3 > 1e-9:
                    vz = a['f'] * abs(a['z'] - a['z0']) / d3
                    if vz > 600.5: zfast.append((a['line'], round(vz)))
            elif a['mode'] in (2, 3):
                pts, r = gp.arc_points(a)
                ang = abs(2 * math.pi) if True else 0
                # helical: z rate = F*dz/sqrt(arc^2+dz^2) <= F; arcs only matter if dz large
                arcl = sum(math.dist(p, q) for p, q in zip([(a['x0'], a['y0'], a['z0'])] + pts[:-1], pts))
                if arcl > 1e-9:
                    vz = a['f'] * abs(a['z'] - a['z0']) / arcl
                    if vz > 600.5: zfast.append((a['line'], round(vz)))
            if a['f'] > 1200.5: xyfast.append((a['line'], a['f']))
            if oi is not None:
                b = O['moves'][oi]
                if b['mode'] in (1, 2, 3) and b['f'] is not None and a['f'] > b['f'] + 1e-6:
                    fup.append((a['line'], a['f'], b['line'], b['f']))
        if a['z'] is not None and a['z'] - shift < 1.0:   # near or in the wood (original frame)
            if not a['spin']: spin_bad.append(a['line'])
            if a['wcs'] != 54: wcs_bad.append(a['line'])
            if not a['cool']: cool_bad.append(a['line'])
            if oi is not None:
                b = O['moves'][oi]
                if a['tool'] != b['tool']: tool_bad.append((a['line'], a['tool'], b['tool']))
                if a['s'] != b['s']: S_bad.append((a['line'], a['s'], b['s']))
            elif a['tool'] is None:
                tool_bad.append((a['line'], None, None))
        # first descent below +0.5 over Z0 (restart frame)
        if fz is None and a['z'] is not None and a['z'] < 0.5 - 1e-6:
            fz = dict(line=a['line'], mode=a['mode'], f=a['f'], z0=a['z0'], z=a['z'], raw=a['raw'].strip())
    for lst, kind, msg in ((zfast, 'feed', 'Z feed over 600'), (xyfast, 'feed', 'feed over 1200'), (noF, 'feed', 'feed move with no F set'),
                           (fup, 'feed', 'feed faster than the original at the same move'), (spin_bad, 'spindle', 'move near wood with the spindle off'),
                           (tool_bad, 'tool', 'tool differs from the original at the same move'), (S_bad, 'spindle', 'spindle speed differs from the original'),
                           (wcs_bad, 'wcs', 'not in G54'), (abs_bad, 'code', 'not G90/G21'), (cool_bad, 'air', 'air (M7) off near wood')):
        if lst: bad(kind, '%s: %d moves, first %s' % (msg, len(lst), lst[:3]))
    if fz is None: bad('entry', 'no descent found')
    else:
        res['first_descent'] = fz
        if fz['mode'] != 1 or fz['f'] is None or fz['f'] > 300 + 1e-6 or (fz['z0'] is not None and fz['z0'] > 0.5 + 1e-6):
            bad('entry', 'first descent below Z+0.5 is not a G1 at F<=300 from <=0.5: line %d %s (from Z%.3f, F%s)' % (fz['line'], fz['raw'], fz['z0'], fz['f']))
    # ---- travel
    def bbox(moves, zs):
        xs = [m['x'] for m in moves if m['x'] is not None]; ys = [m['y'] for m in moves if m['y'] is not None]
        zz = [m['z'] - zs for m in moves if m['z'] is not None]
        return min(xs), max(xs), min(ys), max(ys), min(zz), max(zz)
    ob = bbox(O['moves'], 0.0); rb = bbox(rmoves, shift)
    res['bbox'] = (rb, ob)
    if rb[0] < ob[0] - EPS or rb[1] > ob[1] + EPS or rb[2] < ob[2] - EPS or rb[3] > ob[3] + EPS or rb[4] < ob[4] - EPS or rb[5] > ob[5] + EPS:
        bad('travel', 'restart travel %s outside original %s (original frame)' % (tuple(round(v, 3) for v in rb), tuple(round(v, 3) for v in ob)))
    # min Z of the restart vs the original's min Z from R on
    omin_from_R = min(m['z'] for m in O['moves'][k0:] if m['z'] is not None)
    if rb[4] < omin_from_R - EPS: bad('travel', 'restart goes to Z%.3f (orig frame), original from line %d only to %.3f' % (rb[4], R, omin_from_R))
    # ---- simulation, nominal zero
    h0 = O['snaps'][R]
    M = sim.Map(J['W'], J['L'], h0)
    g0c = []; contact = None; rubs = []; tspot_cut = None
    level = -shift
    for idx, (ri, oi) in enumerate(pairs):
        a = rmoves[ri]
        if a['tool'] is None:
            if a['z'] is not None and a['z'] - shift < 1.0: bad('tool', 'move below Z+1 before any M6 at line %d' % a['line'])
            continue
        c, n, rub, wx, wy = M.move(a, zshift=shift)
        if a['mode'] == 0:
            oc = O['rec'][oi][3] if oi is not None else None
            g0c.append((M.last_inner, a['line'], oi is None, oc, a['z'] - shift, a['raw'].strip(), getattr(M, 'last_inner_xy', None), c))
        if contact is None and n > 0:
            # wood met: what kind of move, and from how high over the wood under it
            contact = dict(line=a['line'], mode=a['mode'], f=a['f'], raw=a['raw'].strip(), inserted=oi is None,
                           from_z=a['z0'], to_z=a['z'], orig_line=(O['moves'][oi]['line'] if oi is not None else None))
        if a['tool'] in (2, 3) and a['mode'] != 0:
            orub = O['rec'][oi][2] if oi is not None else None
            rubs.append((rub, a['line'], orub))
        if tx is not None and tspot_cut is None and a['z'] - shift < level + 1e-3:
            ok, why = touch_ok(M.h, tx, ty, level)
            if not ok:
                tspot_cut = (a['line'], O['moves'][oi]['line'] if oi is not None else None, why)
    g0min = min(g0c) if g0c else None
    res['g0_min'] = g0min[:5] if g0min else None
    hits = [g for g in g0c if g[0] < -0.005]
    if hits:
        bad('rapid', '%d rapids meet wood, worst %.3f at restart line %d (inserted=%s, original clearance %s)' % (len(hits), min(hits)[0], min(hits)[1], min(hits)[2], min(hits)[3]))
    low = [g for g in g0c if -0.005 <= g[0] < 0.3 - 0.005]
    res['g0_under_0.3'] = len(low)
    res['g0_low_list'] = [(round(g[0], 3), g[1], g[2], None if g[3] is None else round(g[3], 3), g[5]) for g in sorted(low)[:8]]
    if low:
        w = min(low)
        note('%d rapids within 0.3 of the wood (least %.3f at line %d, inserted=%s, same move in the original: %s)' % (len(low), w[0], w[1], w[2], None if w[3] is None else round(w[3], 3)))
    res['contact'] = contact
    if contact and (contact['mode'] == 0):
        bad('entry', 'first wood contact is a RAPID at line %d' % contact['line'])
    if contact and contact['mode'] != 0 and contact['f'] is not None and contact['f'] > 300 + 1e-6:
        note('first wood contact at F%g (line %d, %s, inserted=%s, original line %s)' % (contact['f'], contact['line'], contact['raw'], contact['inserted'], contact['orig_line']))
    if rubs:
        wr = max(rubs)
        res['rub_max'] = (round(wr[0], 3), wr[1], None if wr[2] is None else round(wr[2], 3))
        if wr[0] > 0.0 + 1e-3 and (wr[2] is None or wr[0] > wr[2] + 1e-3):
            bad('rub', 'cone shank rub %.3f at line %d (original %s)' % wr)
    # same result
    diff = float(np.abs(M.h - O['final']).max())
    res['final_diff'] = round(diff, 4)
    if diff > 0.05: bad('result', 'restart leaves different wood from the whole original: %.3f mm' % diff)
    # touch-off at the restart and beyond
    if tx is not None:
        ok, why = touch_ok(h0, tx, ty, level)
        res['touch_at_R'] = (ok, why)
        if not ok: bad('touchoff', 'touch-off X%.1f Y%.1f not on the faced face at line %d: %s' % (tx, ty, R, why))
        res['touch_cut_by'] = tspot_cut
        if side == 'bottom':
            # top side's cuts, mirrored: is there wood under the faced level at the spot?
            nx = top_final.shape[0]
            floor = -(J['T'] + top_final[::-1, :])   # bottom-frame height of the wood's lower face
            ok2, why2 = touch_ok(floor, tx, ty, -J['T'], tol=J['T'] - J['ftop'] - J['fbot'] - 0.5)
            fl = floor[int(tx / sim.PX), int(ty / sim.PX)]
            res['touch_floor'] = round(float(fl), 3)
            if fl > level - 0.5: bad('touchoff', 'top-side cuts reach within 0.5 of the faced face under the touch-off: floor %.3f' % fl)
    return res, M, pairs, rmoves

def offzero(job, path, origs, pairs_rm):
    J = JOBS[job]
    name = os.path.basename(path)
    mm = re.match(r'(%s_(TOP|BOTTOM_page|BOTTOM_engrave|BOTTOM_outline))_from_(\d+)_' % job, name)
    prog = mm.group(2); R = int(mm.group(3))
    O = origs[prog]; shift = J['ftop'] if prog == 'TOP' else J['fbot']
    pairs, rmoves = pairs_rm
    out = {}
    for (dx, dy, dz) in OFFS:
        M = sim.Map(J['W'], J['L'], O['snaps'][R])
        worst = 0.0; wl = None; rub = -1e9; rl = None; n = 0; hl = []
        for ri, oi in pairs:
            a = rmoves[ri]
            if a['tool'] is None: continue
            c, nn, rb, wx, wy = M.move(a, zshift=shift, dx=dx, dy=dy, dz=dz)
            if a['mode'] == 0 and M.last_inner < -0.1:
                n += 1
                hl.append((a['line'], round(-M.last_inner, 3), oi is None, a['raw'].strip()))
                if -M.last_inner > worst: worst, wl = -M.last_inner, a['line']
            if a['tool'] in (2, 3) and a['mode'] != 0 and rb > rub: rub, rl = rb, a['line']
        out['%+g,%+g,%+g' % (dx, dy, dz)] = dict(rapids_over_0p1=n, worst=round(worst, 3), worst_line=wl, rub=round(rub, 3) if rub > -1e8 else None, rub_line=rl, hits=hl[:6])
    return out

def main():
    job = sys.argv[1]
    filt = sys.argv[2] if len(sys.argv) > 2 else ''
    do_off = '--nooff' not in sys.argv
    J = JOBS[job]
    rdir = os.path.join(ROOT, 'nc', job, 'resume')
    files = sorted(glob.glob(os.path.join(rdir, '*.cnc')))
    extra = [a for a in sys.argv[3:] if a.endswith('.cnc')]
    if extra: files = extra
    files = [f for f in files if filt in os.path.basename(f)]
    Rs = {p: [] for p in PROGS}
    for f in files:
        mm = re.match(r'%s_(TOP|BOTTOM_page|BOTTOM_engrave|BOTTOM_outline)_from_(\d+)_' % job, os.path.basename(f))
        Rs[mm.group(1)].append(int(mm.group(2)))
    t0 = time.time()
    origs = {}
    blank = sim.Map(J['W'], J['L'])
    origs['TOP'] = run_orig(job, 'TOP', blank, Rs['TOP'])
    origs['BOTTOM_page'] = run_orig(job, 'BOTTOM_page', blank, Rs['BOTTOM_page'])
    pg = sim.Map(J['W'], J['L'], origs['BOTTOM_page']['final'])
    origs['BOTTOM_engrave'] = run_orig(job, 'BOTTOM_engrave', pg, Rs['BOTTOM_engrave'])
    origs['BOTTOM_outline'] = run_orig(job, 'BOTTOM_outline', pg, Rs['BOTTOM_outline'])   # without the optional engraving: more wood for rapids
    eng = sim.Map(J['W'], J['L'], origs['BOTTOM_engrave']['final'])
    origs['BOTTOM_outline_eng'] = run_orig(job, 'BOTTOM_outline', eng, Rs['BOTTOM_outline'])
    print('originals simulated in %.0f s' % (time.time() - t0), flush=True)
    # originals' own rapid clearances
    osum = {}
    for p in PROGS + ['BOTTOM_outline_eng']:
        O = origs[p]
        g0 = [(O['rec'][k][3], mv['line']) for k, mv in enumerate(O['moves']) if mv['mode'] == 0 and mv['tool'] is not None]
        osum[p + '_fullR_hits'] = len([1 for k, mv in enumerate(O['moves']) if mv['mode'] == 0 and mv['tool'] is not None and O['rec'][k][0] < -0.005])
        hits = [g for g in g0 if g[0] < -0.005]
        osum[p] = dict(g0_min=min(g0), hits=len(hits), under_0p3=len([g for g in g0 if g[0] < 0.295]))
    print(json.dumps(osum), flush=True)
    np.save(os.path.join(OUT, '%s_top_final.npy' % job), origs['TOP']['final'])
    results = []
    for f in files:
        t1 = time.time()
        res, M, pairs, rmoves = check_restart(job, f, origs, origs['TOP']['final'])
        if res['prog'] == 'BOTTOM_outline':
            # the same file after the optional engraving: touch-off and same-result
            O2 = dict(origs['BOTTOM_outline_eng']); O2['lines'] = origs['BOTTOM_outline']['lines']
            o2 = dict(origs); o2['BOTTOM_outline'] = O2
            res2, _, _, _ = check_restart(job, f, o2, origs['TOP']['final'])
            res['with_engraving'] = dict(issues=res2['issues'], final_diff=res2['final_diff'], touch_at_R=res2.get('touch_at_R'), touch_cut_by=res2.get('touch_cut_by'), g0_min=res2['g0_min'])
        if do_off:
            res['offzero'] = offzero(job, f, origs, (pairs, rmoves))
        res['secs'] = round(time.time() - t1, 1)
        results.append(res)
        print(json.dumps(res, default=str), flush=True)
    json.dump(dict(originals=osum, results=results), open(os.path.join(OUT, 'review_%s%s.json' % (job, ('_' + filt) if filt else '')), 'w'), default=str, indent=1)

if __name__ == '__main__':
    main()
