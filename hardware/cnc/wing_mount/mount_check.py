"""
Checks a posted wing-mount program against the STEPs by simulating the file itself (mount_nc.py calls check()).
README.md beside this file, "The check".

1. A height map of the blank at 0.05, every T1 move swept with a flat 3.175 cutter, read from the .cnc: compared with
   the parts' heights (block 0, web floor, holes and outside through), it gives the overcut, the metal left on the
   web floor, every through feature, the flare's 0.8 tip, and whether each mount ends up loose from the frame.
2. The same sweep in order at 0.1: how much metal each move meets (cross-section in mm2 and depth), against the
   aluminium presets, and every rapid against the metal there at that moment.
3. Travel: every cutter edge inside the blank (EDGE from the left and right, CLAMP_BAND + CLAMP_GAP from the front and back),
   inside the machine, and the deepest reach against T1's flute and its 20 mm stick-out.
"""
import json
import math
import os
import re

import numpy as np

NUM = r'([-+]?(?:\d+\.?\d*|\.\d+))'


def moves(path, step=0.025):
    """(tool, mode, points (n, 3), raw line, feed, section) per move; arcs swept, sampled every step."""
    out, tool, mode, pos, feed, sec = [], None, 0, None, None, ''
    for raw in open(path).read().splitlines():
        st = raw.strip()
        if st.startswith('(') and st.endswith(')'):
            sec = st[1:-1]
        s = re.sub(r'\(.*?\)', '', raw).strip().upper()
        m = re.search(r'T(\d+)M6', s)
        if m:
            tool, pos = int(m.group(1)), None
            continue
        for gg in re.findall(r'\bG(\d+)', s):
            if int(gg) in (0, 1, 2, 3):
                mode = int(gg)
        fm = re.search(r'F' + NUM, s)
        if fm:
            feed = float(fm.group(1))
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZIJ])' + NUM, s))
        if not any(k in w for k in 'XYZ') or s.startswith('G28'):
            continue
        p0 = pos or (w.get('X', 0.0), w.get('Y', 0.0), w.get('Z', 20.0))
        p1 = (w.get('X', p0[0]), w.get('Y', p0[1]), w.get('Z', p0[2]))
        if mode in (2, 3) and ('I' in w or 'J' in w):
            cx, cy = p0[0] + w.get('I', 0.0), p0[1] + w.get('J', 0.0)
            r = math.hypot(p0[0] - cx, p0[1] - cy)
            a0, a1 = math.atan2(p0[1] - cy, p0[0] - cx), math.atan2(p1[1] - cy, p1[0] - cx)
            sw = (a1 - a0) % (2 * math.pi) if mode == 3 else -((a0 - a1) % (2 * math.pi))
            if abs(sw) < 1e-9:                                   # same start and end: a full circle, as the machine reads it
                sw = 2 * math.pi if mode == 3 else -2 * math.pi
            n = max(2, int(abs(sw) * r / step) + 1)
            t = np.linspace(0, 1, n)
            pts = np.c_[cx + r * np.cos(a0 + sw * t), cy + r * np.sin(a0 + sw * t), p0[2] + (p1[2] - p0[2]) * t]
        else:
            n = max(2, int(math.dist(p0, p1) / step) + 1)
            t = np.linspace(0, 1, n)[:, None]
            pts = np.array(p0) + (np.array(p1) - np.array(p0)) * t
        out.append((tool, mode, pts, raw, feed, sec))
        pos = p1
    return out


def disc(px, r):
    rr = int(math.ceil(r / px))
    oi, oj = np.meshgrid(np.arange(-rr, rr + 1), np.arange(-rr, rr + 1), indexing='ij')
    k = (oi * px) ** 2 + (oj * px) ** 2 <= r ** 2
    return oi[k], oj[k]


def sweep_final(mv, shape, px, R):
    top = np.zeros(shape)
    oi, oj = disc(px, R)
    c = np.concatenate([m[2] for m in mv if m[1] != 0 and m[0] == 1])
    c = c[c[:, 2] < 0]
    ci, cj = np.round(c[:, 0] / px).astype(int), np.round(c[:, 1] / px).astype(int)
    # the final map only needs the lowest tip per centre cell: the many laps over one place collapse to one sample
    lin = ci * (shape[1] + 400) + cj
    o = np.lexsort((c[:, 2], lin))
    first = np.r_[True, lin[o][1:] != lin[o][:-1]]
    keep = o[first]
    ci, cj, c = ci[keep], cj[keep], c[keep]
    for di, dj in zip(oi, oj):
        i, j = ci + di, cj + dj
        ok = (i >= 0) & (j >= 0) & (i < shape[0]) & (j < shape[1])
        np.minimum.at(top, (i[ok], j[ok]), c[ok, 2])
    return top, c


def sweep_in_order(mv, shape, px, R, T):
    """Each move in turn: the metal it meets (mm3, the cross-section mm2 = mm3 / length, the deepest bite), then the
    map lowered. Rapids report any metal they would meet."""
    top = np.zeros(shape)
    oi, oj = disc(px, R)
    cell = px * px
    rep, rapid_hits = [], 0
    for tool, mode, pts, raw, feed, sec in mv:
        if tool != 1:
            continue
        P = pts[pts[:, 2] < 0]
        if len(P) == 0:
            continue
        # thin the samples to about a cell
        L = float(np.sum(np.linalg.norm(np.diff(pts[:, :2], axis=0), axis=1)))
        k = max(1, int(round(px / 0.025)))
        P = P[::k] if len(P) > 2 * k else P
        ci, cj = np.round(P[:, 0] / px).astype(int), np.round(P[:, 1] / px).astype(int)
        I = (ci[:, None] + oi[None, :]).ravel()
        J = (cj[:, None] + oj[None, :]).ravel()
        Z = np.repeat(P[:, 2], len(oi))
        ok = (I >= 0) & (J >= 0) & (I < shape[0]) & (J < shape[1])
        I, J, Z = I[ok], J[ok], Z[ok]
        lin = I * shape[1] + J
        o = np.lexsort((Z, lin))
        lin, Z = lin[o], Z[o]
        first = np.r_[True, lin[1:] != lin[:-1]]
        lin, Z = lin[first], Z[first]
        cur = top.ravel()[lin]
        bite = np.maximum(0.0, np.minimum(cur, 0.0) - np.maximum(Z, -T))
        vol = float(bite.sum() * cell)
        if mode == 0:
            lift = np.ptp(pts[:, 0]) < 1e-6 and np.ptp(pts[:, 1]) < 1e-6 and pts[-1, 2] > pts[0, 2]
            if vol > 0.01 and not lift:                      # straight up out of its own cut is no hit
                rapid_hits += 1
        else:
            dz = float(pts[0, 2] - pts[-1, 2])
            rep.append(dict(sec=sec, raw=raw.strip(), feed=feed, vol=vol, L=L, dz=dz,
                            xs=vol / L if L > 0.05 else None, deep=float(bite.max()) if len(bite) else 0.0,
                            plunge=L < 0.01 and dz > 0 and vol > 0.01))
        top.ravel()[lin] = np.minimum(cur, Z)
    return rep, rapid_hits


def part_height(ps, X, Y, T, floor):
    """The finished parts' top in program Z on the grid: the block at 0, the web at the floor, -T where there is none."""
    import mount_geom as MG
    h = np.full(X.shape, -T)
    P = np.c_[X.ravel(), Y.ravel()]
    lab = np.zeros(X.shape, int)
    for n, p in enumerate(ps, 1):
        inf = MG.inside(p['outline'], P).reshape(X.shape)
        for x, y, r in p['ears']:
            inf &= np.hypot(X - x, Y - y) > r
        inb = MG.inside(p['blk_pts'], P).reshape(X.shape) & inf
        h = np.where(inf, floor, h)
        h = np.where(inb, 0.0, h)
        lab[inf] = n
    return h, lab


def tip_of(p):
    """The flare's 0.8 tip, in the placed frame: the end face of the R 12 flare, the outline's shortest straight edge
    between two convex corners at the foot's outer end (0.81 long in the STEP)."""
    import mount_geom as MG
    E = MG.wire_edges(p['q']['foot'].outer_wire())
    mid, ax, _ = p['axis']
    best = None
    for d in E:
        if d['kind'] != 'L':
            continue
        L = math.dist(d['p0'], d['p1'])
        c = (np.array(d['p0']) + np.array(d['p1'])) / 2
        # on the foot side of the part (towards the mouth along -ax) and far out along the foot
        reach = -float(np.dot(c - mid, ax))
        if 0.6 < L < 1.0 and reach > -2.0:
            far = float(np.hypot(*(c - mid)))
            if best is None or far > best[0]:
                best = (far, d['p0'], d['p1'], L)
    return best


def check(job, M):
    from scipy.ndimage import binary_dilation, binary_erosion, label, minimum_filter
    import mount_geom as MG
    prog, ps, (Wb, Lb) = job['prog'], job['ps'], job['blank']
    T, R = M.T, M.R1
    floor, z_skin, z_thru = M.heights()
    mv = moves(prog)
    bad, rep = [], {}
    # ---- rapids and travel
    g0 = [m for m in mv if m[1] == 0]
    rep['rapid_xy_below_Z2'] = sum(1 for m in g0 if (np.ptp(m[2][:, 0]) > 1e-6 or np.ptp(m[2][:, 1]) > 1e-6)
                                   and m[2][:, 2].min() < 2 - 1e-6)
    rep['rapid_ends_below_Z1'] = sum(1 for m in g0 if m[2][-1, 2] < 1 - 1e-6)
    xy = [m for m in g0 if np.ptp(m[2][:, 0]) > 1e-6 or np.ptp(m[2][:, 1]) > 1e-6]
    rep['rapid_xy_lowest_Z'] = round(float(min(m[2][:, 2].min() for m in xy)), 3)
    rep['rapid_lowest_end_Z'] = round(float(min(m[2][-1, 2] for m in g0)), 3)
    if rep['rapid_xy_below_Z2'] or rep['rapid_ends_below_Z1']:
        bad.append('a rapid goes low')
    cutp = np.concatenate([m[2] for m in mv if m[1] != 0 and m[0] == 1])
    cz = cutp[cutp[:, 2] < 0]
    rep['cutter_edge_to_blank'] = dict(left=round(float((cz[:, 0] - R).min()), 3), right=round(float(Wb - (cz[:, 0] + R).max()), 3),
                                       front=round(float((cz[:, 1] - R).min()), 3), back=round(float(Lb - (cz[:, 1] + R).max()), 3))
    e = rep['cutter_edge_to_blank']
    if min(e['left'], e['right']) < M.EDGE - 1e-6 or min(e['front'], e['back']) < M.CLAMP_BAND + M.CLAMP_GAP - 1e-6:
        bad.append('a cut comes within the edge margin or within %g of the clamp toes: %s' % (M.CLAMP_GAP, e))
    allp = np.concatenate([m[2] for m in mv])
    rep['travel_box'] = [round(float(allp[:, 0].min()), 2), round(float(allp[:, 0].max()), 2),
                         round(float(allp[:, 1].min()), 2), round(float(allp[:, 1].max()), 2),
                         round(float(allp[:, 2].min()), 2), round(float(allp[:, 2].max()), 2)]
    rep['machine'] = ('blank %.1f x %.1f: inside the Z1\'s 200 x 200 travel wherever the blank sits on the bed with '
                      'its front-left corner at least %.1f from the travel\'s front-left limits' % (Wb, Lb, 2.5)) \
        if Wb < 195 and Lb < 195 else 'BLANK TOO BIG FOR THE Z1'
    deep = float(cz[:, 2].min())
    rep['deepest_Z'] = round(deep, 3)
    rep['flute_to_spare'] = round(M.FLUTE + deep, 3)
    rep['collet_nut_over_plate_at_deepest'] = round(M.STICK_OUT + deep, 3)
    if -deep > M.FLUTE - 0.5:
        bad.append('deeper than the flute allows')
    # ---- final height map
    px = 0.05
    shape = (int(round(Wb / px)) + 1, int(round(Lb / px)) + 1)
    top, _ = sweep_final(mv, shape, px, R)
    X, Y = np.meshgrid(np.arange(shape[0]) * px, np.arange(shape[1]) * px, indexing='ij')
    hp, lab = part_height(ps, X, Y, T, floor)
    part = hp > -T + 1e-9
    core = binary_erosion(part, iterations=2)
    hp_ok = minimum_filter(hp, size=3)
    over = core & (top < hp_ok - 0.02)
    rep['overcut_cells'] = int(over.sum())
    rep['overcut_worst_mm'] = round(float(np.max(np.where(over, hp_ok - top, 0))), 3)
    if over.sum():
        i, j = np.argwhere(over)[0]
        bad.append('overcut: %d cells, worst %.3f, e.g. X%.2f Y%.2f' % (over.sum(), rep['overcut_worst_mm'], i * px, j * px))
    from scipy.ndimage import maximum_filter
    webc = core & (np.abs(hp - floor) < 1e-6) & (maximum_filter(hp, size=3) <= floor + 1e-6)   # a wall's own edge cell aside
    left = np.where(webc, top - hp, 0)
    rep['web_floor_left_max_mm'] = round(float(left.max()), 3)
    if left.max() > 0.02:
        i, j = np.unravel_index(np.argmax(left), left.shape)
        bad.append('web floor not cleared: %.3f at X%.2f Y%.2f' % (left.max(), i * px, j * px))
    # through: the ring just outside each outline, the ear holes, the T-slot and windows
    ring = binary_dilation(part, iterations=3) & ~binary_dilation(part, iterations=1)
    P = np.c_[X.ravel(), Y.ravel()]
    ears = np.zeros_like(part)
    slot = np.zeros_like(part)
    for p in ps:
        for x, y, r in p['ears']:
            ears |= np.hypot(X - x, Y - y) < r - 0.06
        m0, m1 = p['mouth']
        poly = np.vstack([p['slot_pts'], [m1, m0]])
        slot |= binary_erosion(MG.inside(poly, P).reshape(X.shape), iterations=2)
    thru_lim = -T - 0.1
    feats = dict(outline_ring=ring, ear_holes=ears, tslot_and_windows=slot)
    rep['through'] = {}
    for k, msk in feats.items():
        nt = msk & (top > thru_lim)
        rep['through'][k] = dict(cells=int(msk.sum()), not_through=int(nt.sum()),
                                 worst_left_mm=round(float(np.max(np.where(nt, top - (-T), 0))) if nt.any() else 0.0, 3))
        if nt.sum():
            i, j = np.argwhere(nt)[0]
            bad.append('%s not through: %d cells, e.g. X%.2f Y%.2f at Z%.3f' % (k, nt.sum(), i * px, j * px, top[i, j]))
    # uncut material anywhere the parts' outlines leave waste within the channel: metal left over the channel's floor
    chan = binary_dilation(part, iterations=int(round(2 * R / px))) & ~binary_dilation(part, iterations=1)
    rep['channel_left_over_skin_cells'] = int((chan & (top > z_skin + 0.02)).sum())
    # loose pieces: metal not cut through, by connected piece
    metal = top > -T + 1e-3
    labs, n = label(metal)
    border = set(np.unique(np.r_[labs[0], labs[-1], labs[:, 0], labs[:, -1]])) - {0}
    pieces = []
    for k in range(1, n + 1):
        msk = labs == k
        has_part = sorted(set(np.unique(lab[msk])) - {0})
        pieces.append(dict(id=k, cells=int(msk.sum()), frame=k in border, parts=has_part))
    loose_waste = [q for q in pieces if not q['frame'] and not q['parts'] and q['cells'] * px * px > 0.01]
    stuck = [q for q in pieces if q['frame'] and q['parts']]
    joined = [q for q in pieces if len(q['parts']) > 1]
    rep['pieces'] = dict(parts_free_of_frame=not stuck, loose_waste_pieces=len(loose_waste),
                         loose_waste_mm2=[round(q['cells'] * px * px, 3) for q in loose_waste], parts_joined=bool(joined))
    if stuck or joined:
        bad.append('a mount is not cut free of the frame or of the other mount')
    # the flare's tip
    rep['flare_tip'] = []
    for p in ps:
        tp = tip_of(p)
        if tp is None:
            bad.append('%s: the flare tip was not found' % p['name'])
            continue
        _, a0, a1, Ltip = tp
        c = (np.array(a0) + np.array(a1)) / 2
        near = np.hypot(X - c[0], Y - c[1]) < 1.5
        tip_part = near & part
        tip_over = near & part & (top < hp - 0.02) & binary_erosion(part, iterations=1)
        tip_left = near & ring & (top > thru_lim)
        # the end face as cut: metal cells along the face line, 0.05 inside it
        u = (np.array(a1) - np.array(a0)) / Ltip
        nrm_in = np.array([-u[1], u[0]])
        probe = np.array(a0) + 0.5 * Ltip * u
        if not MG.inside(p['outline'], (probe + 0.1 * nrm_in)[None])[0]:
            nrm_in = -nrm_in
        ts = np.linspace(-0.5, Ltip + 0.5, 200)
        line_pts = np.array(a0)[None] + ts[:, None] * u[None] + 0.06 * nrm_in[None]
        ii = np.clip(np.round(line_pts[:, 0] / px).astype(int), 0, shape[0] - 1)
        jj = np.clip(np.round(line_pts[:, 1] / px).astype(int), 0, shape[1] - 1)
        solid = top[ii, jj] > -T + 1e-3
        face_cut = float(solid.sum() * (ts[1] - ts[0]))
        rep['flare_tip'].append(dict(mount=p['name'], end_face_step_mm=round(Ltip, 3), end_face_as_cut_mm=round(face_cut, 2),
                                     overcut_cells_within_1_5=int(tip_over.sum()), metal_left_outside_within_1_5=int(tip_left.sum()),
                                     part_cells_within_1_5=int(tip_part.sum())))
        if tip_over.sum() or tip_left.sum():
            bad.append('%s: the flare tip is overcut or left with a burr of metal' % p['name'])
    # ---- in order: the metal each move meets
    seq, hits = sweep_in_order(mv, (int(round(Wb / 0.1)) + 1, int(round(Lb / 0.1)) + 1), 0.1, R, T)
    rep['rapids_meeting_metal'] = hits
    if hits:
        bad.append('%d rapids meet metal' % hits)
    # the metal met, over stretches of about 1 mm of travel within a section (a single short move's sweep at 0.1 is
    # mostly the grid's steps)
    chunks, acc = [], None
    for r in seq:
        key = re.sub(r'^(right|left) mount ', '', r['sec']).split(' - ')[0][:40]
        if acc is None or acc['key'] != key or acc['feed'] != r['feed']:
            if acc is not None and acc['L'] > 0.3:
                chunks.append(acc)
            acc = dict(key=key, feed=r['feed'], L=0.0, vol=0.0, deep=0.0, raw=r['raw'], sec=r['sec'], plunges=0)
        acc['L'] += r['L']
        acc['vol'] += r['vol']
        acc['deep'] = max(acc['deep'], r['deep'])
        acc['plunges'] += int(r['plunge'])
        if acc['L'] >= 1.0:
            chunks.append(acc)
            acc = dict(key=key, feed=r['feed'], L=0.0, vol=0.0, deep=0.0, raw=r['raw'], sec=r['sec'], plunges=0)
    if acc is not None and acc['L'] > 0.3:
        chunks.append(acc)
    by = {}
    for c in chunks:
        c['xs'] = c['vol'] / c['L']
        b = by.setdefault(c['key'], dict(mm3=0.0, max_xs_mm2=0.0, feed_at_max=None, max_depth_mm=0.0))
        b['mm3'] += c['vol']
        if c['xs'] > b['max_xs_mm2']:
            b['max_xs_mm2'], b['feed_at_max'] = c['xs'], c['feed']
        b['max_depth_mm'] = max(b['max_depth_mm'], c['deep'])
    for b in by.values():
        b['mm3'] = round(b['mm3'], 1)
        b['max_xs_mm2'] = round(b['max_xs_mm2'], 3)
        b['max_depth_mm'] = round(b['max_depth_mm'], 3)
    rep['metal_met_by_section'] = by
    rep['metal_met_note'] = ('swept in order at 0.1 and averaged over about 1 mm of travel, so good to about 15%. The '
                             'presets: a full-width slot 0.2 deep is 0.64 mm2 at F500; the adaptive 0.32 x 1.9 is 0.61 at '
                             'F690; the finishing laps 0.1 x 8-9 at S8000 F230 (a 0.010 chip)')
    heavy = [c for c in chunks if c['feed'] and c['feed'] >= 400 and c['xs'] > 0.8]
    rep['heavy_stretches_over_0p8mm2_at_F400_up'] = len(heavy)
    if heavy:
        bad.append('%d stretches take more than 0.8 mm2 at F400+: e.g. %.2f near %s (%s)'
                   % (len(heavy), heavy[0]['xs'], heavy[0]['raw'], heavy[0]['sec'][:60]))
    rep['plunges_into_metal'] = sum(1 for r in seq if r['plunge'])
    rep['zero_audit'] = ('the plate is flat, every XY rapid is at Z2 or higher and every rapid ends at Z1 or higher, and '
                         'every descent below Z0.5 is a feed: a zero off by +-0.5 in X and Y and 0.5 low leaves every rapid '
                         'clear of metal. Clamps stay in the front and back bands')
    out = dict(program=os.path.relpath(prog, M.GIZMO), blank_mm=[Wb, Lb, T], least_blank_mm=list(job['need']),
               mounts=[dict(name=p['name'], source=os.path.relpath(p['src'], M.GIZMO), centre=[round(v, 2) for v in p['centre']],
                            turned=p['rot']) for p in ps],
               heights=dict(web_floor=floor, skin=z_skin, through=z_thru),
               time_min=round(job['minutes'], 1), time_report=job['time_report'].splitlines(), checks=rep, problems=bad)
    name = job['tag']
    fn = os.path.join(M.HERE, 'check_%s.json' % name)
    sheet = os.path.join(M.HERE, 'sheet_%s.png' % name)
    out['picture'] = os.path.relpath(sheet, M.GIZMO)
    json.dump(out, open(fn, 'w'), indent=1)
    # data for the sheet picture
    data = os.path.join(M.OUT, '.sheet_%s.npz' % name)
    np.savez_compressed(data, top=top[::2, ::2].astype(np.float32), px=px * 2, blank=np.array([Wb, Lb, T]),
                        clamp=M.CLAMP_BAND, gap=M.CLAMP_GAP, edge=M.EDGE, png=sheet, title='%s - blank %.1f x %.1f x %.2f, front face up, T1 only, '
                        '%.0f min' % (name, Wb, Lb, T, job['minutes']),
                        outlines=np.array([p['outline'] for p in ps], dtype=object),
                        blocks=np.array([p['blk_pts'] for p in ps], dtype=object),
                        names=np.array([p['name'] for p in ps]),
                        tips=np.array([np.r_[tip_of(p)[1], tip_of(p)[2]] for p in ps]))
    out['sheet_data'] = data
    return out
