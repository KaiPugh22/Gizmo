"""The checks on the three posted cap files (cap_nc.py calls this; it writes check_cap.json and the two sheets).

Side 1 is simulated on a 0.05 height map of the plate front up: file 1, then file 2. Side 2 is the same plate turned
like a page: each column holds metal from the front cuts' depth up to the rear cuts' depth, so a skin left under a
front channel is seen. File 3 runs on that, section by section, and after each the cap is tested for being one piece
with the frame. The finished cap is compared with cap_L.step and, cell by cell, with the reviewed cap job simulated in
its own blank. README.md, "Checks".
"""
import json
import math
import os
import subprocess
import time

import numpy as np

import cap_nc as C
from cap_nc import A, R1, moves_lines, run, new_sim, joined

HERE = C.HERE
WIN = 10


def lines_of(fn):
    return open(os.path.join(HERE, 'nc', fn)).read().splitlines()


def feed_tagged(lines, step):
    """moves_lines with the modal feed of each move."""
    import re
    f, fe = None, {}
    for ln, l in enumerate(lines, 1):
        m = re.search(r'F(\d+)', C.code_of(l))
        if m:
            f = int(m.group(1))
        fe[ln] = f
    return [(t, mo, p, raw, n, fe[n]) for t, mo, p, raw, n in moves_lines(lines, step)]


def fill_region(path_pts, x0, y0, nx, ny, px):
    """Cells inside a closed path, filled column by column (even-odd crossings of each X line)."""
    P = np.asarray(path_pts, float)
    Q = np.roll(P, -1, axis=0)
    out = np.zeros((nx, ny), bool)
    Ys = y0 + np.arange(ny) * px
    for i in range(nx):
        x = x0 + i * px
        c = (P[:, 0] > x) != (Q[:, 0] > x)
        if not c.any():
            continue
        yi = np.sort(P[c, 1] + (x - P[c, 0]) * (Q[c, 1] - P[c, 1]) / (Q[c, 0] - P[c, 0]))
        for k in range(0, len(yi) - 1, 2):
            out[i] |= (Ys >= yi[k]) & (Ys <= yi[k + 1])
    return out


def facing_load(lines3, ia, i2, px=0.025):
    from scipy.ndimage import distance_transform_edt
    mv = [m for m in feed_tagged(lines3, 0.1) if ia <= m[4] < i2 and m[1] != 0]
    ring_mv = [m for m in mv if m[5] == C.A.F_SLOT]
    rows = [m for m in mv if m[5] == C.F_FACE]
    ring = np.concatenate([m[2] for m in ring_mv])
    allp = np.concatenate([m[2] for m in mv])
    x0, y0 = allp[:, 0].min() - 3, allp[:, 1].min() - 3
    nx, ny = int((allp[:, 0].max() + 3 - x0) / px) + 1, int((allp[:, 1].max() + 3 - y0) / px) + 1
    hit = np.zeros((nx, ny), bool)
    hit[np.round((ring[:, 0] - x0) / px).astype(int), np.round((ring[:, 1] - y0) / px).astype(int)] = True
    dist = distance_transform_edt(~hit, sampling=px)
    # metal before the rows: inside the ring path, and not within R1 of it (the slot)
    lap = []
    zl = min(m[2][:, 2].min() for m in ring_mv)
    for m in ring_mv:
        if abs(m[2][:, 2].max() - zl) < 1e-6 and abs(m[2][:, 2].min() - zl) < 1e-6:
            lap.append(m[2][:, :2])
    lap = np.concatenate(lap)
    metal = fill_region(lap, x0, y0, nx, ny, px) & (dist > R1 + 1e-9)
    r = int(math.ceil(R1 / px))
    di, dj = np.meshgrid(np.arange(-r, r + 1), np.arange(-r, r + 1), indexing='ij')
    disc = (di * px) ** 2 + (dj * px) ** 2 <= R1 ** 2
    di, dj = di[disc], dj[disc]
    widths, where = [], []
    for m in rows:
        p = m[2]
        for k in range(1, len(p)):
            adv = math.hypot(p[k, 0] - p[k - 1, 0], p[k, 1] - p[k - 1, 1])
            ci, cj = int(round((p[k, 0] - x0) / px)), int(round((p[k, 1] - y0) / px))
            ii, jj = ci + di, cj + dj
            got = metal[ii, jj]
            n = int(got.sum())
            if n:
                metal[ii[got], jj[got]] = False
            if adv > 0.05:
                widths.append(n * px * px / adv)
                where.append((round(p[k, 0], 2), round(p[k, 1], 2), m[4]))
    w = np.array(widths)
    sm = np.convolve(w, np.ones(WIN) / WIN, mode="valid")      # over 1.0 of travel: the grid noise averaged
    left = int(metal.sum())
    big = np.argsort(sm)[::-1][:8]
    worst = [dict(width=round(float(sm[k]), 3), at=where[k + WIN // 2][:2], line=where[k + WIN // 2][2]) for k in big]
    return dict(rows_max_width_mm_over_1mm=round(float(sm.max()), 3), rows_mean_width_mm=round(float(w[w > 0.01].mean()), 3),
                rows_p99_width_mm=round(float(np.percentile(sm, 99)), 3),
                metal_left_after_level_mm2=round(left * px * px, 3), widest_places=worst)


def ring_cut_per_lap(lines3, ia, ib, levels, step=0.05, bin_=0.1):
    """The ring's depth of cut on every lap, read from the posted file: along the ring, the metal top at each place is
    the level's start (Z0 for level 1, the floor above for the others) or the lowest earlier lap there; each lap's cut is
    that top less its own Z."""
    starts = [i for i, l in enumerate(lines3, 1) if ia <= i < ib and l.startswith('(facing level ')] + [ib]
    out = []
    for k in range(len(starts) - 1):
        mv = [m for m in feed_tagged(lines3[:starts[k + 1] - 1], step) if m[4] >= starts[k] and m[1] != 0 and m[5] == C.A.F_SLOT]
        P = np.concatenate([m[2] for m in mv])
        ds = np.r_[0.0, np.hypot(np.diff(P[:, 0]), np.diff(P[:, 1]))]
        sc = np.cumsum(ds)
        back = np.nonzero((np.hypot(P[:, 0] - P[0, 0], P[:, 1] - P[0, 1]) < 1e-6) & (sc > 1.0))[0]
        Lr = sc[back[0]]
        ztop = 0.0 if k == 0 else levels[k - 1]
        top = np.full(int(Lr / bin_) + 2, ztop)
        worst, laps = 0.0, int(round(sc[-1] / Lr))
        for u, z in zip(sc, P[:, 2]):
            b = int((u % Lr) / bin_)
            worst = max(worst, top[b] - z)
            top[b] = min(top[b], z)
        out.append(dict(level=k + 1, laps=laps, ring_length_mm=round(float(Lr), 1),
                        most_cut_in_one_lap_mm=round(float(worst), 4)))
    return out


def check(info):
    t0 = time.time()
    F, PX, PY, T = info['F'], info['PX'], info['PY'], info['T']
    px = PX / round(PX / 0.05)
    bad, rep = [], {}
    from scipy.ndimage import (binary_dilation, binary_erosion, distance_transform_edt, grey_opening, maximum_filter,
                               minimum_filter)
    # ---------------------------------------------------------------- side 1
    L1, L2, L2n, L3 = (lines_of(f) for f in (C.FILE1, C.FILE2, C.FILE2N, C.FILE3))
    sm = new_sim(PX, PY, px)
    r1 = run(sm, moves_lines(L1, 0.05))
    se = new_sim(PX, PY, px)
    r2 = run(se, moves_lines(L2, 0.025))
    sn = new_sim(PX, PY, px)
    r2n = run(sn, moves_lines(L2n, 0.025))
    nx, ny = sm.nx, sm.ny
    assert abs((nx - 1) * px - PX) < 1e-9, (nx, px, PX)
    print('  side 1 simulated, %.0f s' % (time.time() - t0))
    mount = sm.top < -1e-3
    cap1 = se.top < -1e-3
    dmount = distance_transform_edt(~mount, sampling=px)
    # the mounts' insides, lifted out after file 2: metal not joined to the plate's edge once file 1 has cut through
    from scipy.ndimage import label
    thr1 = -sm.top >= T - 1e-3
    lab1, _ = label(~thr1)
    edge_l = set(np.unique(np.r_[lab1[0, :], lab1[-1, :], lab1[:, 0], lab1[:, -1]]).tolist()) - {0}
    gone1 = (~thr1) & ~np.isin(lab1, list(edge_l))
    rep['side1'] = dict(
        how='file 1 and file 2 simulated on a 0.05 height map of the whole plate, front up, from the posted files',
        least_gap_cap_cut_to_mount_cut_mm=round(float(dmount[cap1].min()), 3),
        rapids=dict(file1=r1, file2=r2, file2_no_engraving=r2n),
        T3_shank_least_clearance_mm=round(min(s[2] for s in se.shank if s[0] == 3), 3))
    if rep['side1']['least_gap_cap_cut_to_mount_cut_mm'] < 1.5 - px:
        bad.append('side 1: the cap cut comes %.3f from a mount cut' % rep['side1']['least_gap_cap_cut_to_mount_cut_mm'])
    for k, r in rep['side1']['rapids'].items():
        if r['rapid_xy_below_2'] or r['rapid_end_below_1']:
            bad.append('side 1 %s: low rapids %s' % (k, r))
    # extents and clamps, from the moves
    ext = {}
    for name, ls in ((C.FILE1, L1), (C.FILE2, L2), (C.FILE2N, L2n), (C.FILE3, L3)):
        bx = C.cut_box(ls)
        import re as _re
        mins = [min([float(v) for l in ls for v in _re.findall(k + r'([-+]?\d*\.?\d+)', C.code_of(l))]) for k in 'XY']
        ext[name] = dict(cut_x=[round(bx[0], 2), round(bx[1], 2)], cut_y=[round(bx[2], 2), round(bx[3], 2)], deepest_z=round(bx[4], 3),
                         least_X_word=round(mins[0], 3), least_Y_word=round(mins[1], 3),
                         clear_of_front_band_mm=round(bx[2] - C.FRONT_TOES, 2),
                         clear_of_back_band_mm=round(PY - C.BACK_TOES - bx[3], 2),
                         clear_of_left_edge_mm=round(bx[0], 2), clear_of_right_edge_mm=round(PX - bx[1], 2))
        e = ext[name]
        if min(e['clear_of_front_band_mm'], e['clear_of_back_band_mm']) < C.CLAMP_GAP - 1e-6:
            bad.append('%s: a cut within %.1f of a clamp band' % (name, C.CLAMP_GAP))
        if min(mins) < 0 or bx[0] < 0 or bx[1] > PX or bx[2] < 0 or bx[3] > PY:
            bad.append('%s: a cut off the plate or a negative X or Y' % name)
    rep['extents'] = ext
    rep['clamps'] = dict(
        front_band='Y 0 to %.0f, both sides; toes no more than %.0f in' % (C.FRONT_TOES, C.FRONT_TOES),
        back_band='Y %.0f to %.0f, both sides; toes no more than %.0f in' % (PY - C.BACK_TOES, PY, C.BACK_TOES),
        nearest_cut_to_front_band_mm=min(e['clear_of_front_band_mm'] for e in ext.values()),
        nearest_cut_to_back_band_mm=min(e['clear_of_back_band_mm'] for e in ext.values()),
        side2_note='the plate is turned about Y, so the bands stay the front and back edges; on side 2 the mounts are '
                   'gone and the front band holds the frame strip in front of their holes')
    # ---------------------------------------------------------------- side 2
    df = np.clip(-np.minimum(sm.top, se.top), 0, T)[::-1, :]          # front cut depth, the plate turned about Y
    dfn = np.clip(-np.minimum(sm.top, sn.top), 0, T)[::-1, :]
    t, b, part = A.raster(F.p['solid'], F.rear, PX + px / 2, PY + px / 2, px)
    assert part.shape == (nx, ny)
    ii, jj = np.nonzero(part)
    m = int(round(6.5 / px))
    sl = (slice(max(ii.min() - m, 0), min(ii.max() + m, nx)), slice(max(jj.min() - m, 0), min(jj.max() + m, ny)))
    cx, cy = F.rear(((F.p['bbox'][0] + F.p['bbox'][2]) / 2, (F.p['bbox'][1] + F.p['bbox'][3]) / 2))
    seed = (int(round(cx / px)), int(round(cy / px)))
    marks = [i for i, l in enumerate(L3, 1) if l.startswith('(=== ') or l.startswith('(Freeing lap ')]
    ia = next(i for i, l in enumerate(L3, 1) if l.startswith('(=== a'))
    ib = next(i for i, l in enumerate(L3, 1) if l.startswith('(=== b'))
    ic = next(i for i, l in enumerate(L3, 1) if l.startswith('(=== c'))
    lapl = [i for i, l in enumerate(L3, 1) if l.startswith('(Freeing lap ')]
    stages = [('after side 1', None, None), ('after a, the facing pocket', ia, ib), ('after b, the underside features', ib, ic)]
    for k, s0 in enumerate(lapl):
        stages.append(('after freeing lap %d of %d' % (k + 1, len(lapl)), s0, lapl[k + 1] if k + 1 < len(lapl) else len(L3) + 1))
    mv3 = moves_lines(L3, 0.025)
    s3 = new_sim(PX, PY, px)
    r3 = dict(rapid_xy_below_2=0, rapid_end_below_1=0)
    joins = []
    for name, a_, b_ in stages:
        if a_ is not None:
            rr = run(s3, [mm for mm in mv3 if a_ <= mm[4] < b_])
            for k in r3:
                r3[k] += rr[k]
        hi = T + s3.top                                              # metal top, over the cap's front face
        ok, lab, mat, cid = joined(dfn, hi, sl, seed)
        joins.append(dict(stage=name, cap_joined_to_frame=bool(ok)))
    rep['side2_joined'] = joins
    if not all(j['cap_joined_to_frame'] for j in joins[:-1]) or joins[-1]['cap_joined_to_frame']:
        bad.append('side 2: the cap is not joined until the last lap and free after it: %s' % joins)
    print('  side 2 simulated, %.0f s' % (time.time() - t0))
    # the finished cap against the STEP. u = height over the cap's front face (the bed on side 2)
    hi = T + s3.top
    dep = 5.0 - hi                                                    # cut depth from the cap underside
    core = binary_erosion(part, iterations=2)
    zb = np.where(part, b, np.nan)                                    # designed depth from the underside
    zb_ok = maximum_filter(np.where(part, zb, 99), size=3)
    ovb = core & (dep > zb_ok + 0.02)
    dfd = np.where(part, 5.0 - t, np.nan)                             # designed depth from the front face
    dfd_ok = maximum_filter(np.where(part, dfd, 99), size=3)
    ovt = core & (dfn > dfd_ok + 0.02)
    dd = np.where(part, b, 0.0)
    reach = grey_opening(dd, footprint=A.disc(R1, px))
    miss = core & (dep < minimum_filter(reach, size=3) - 0.03)
    tight = core & (dd - reach > 0.03)
    flat_u = binary_erosion(core & (np.abs(dd) < 1e-6), iterations=3)
    flat_f = binary_erosion(core & (np.abs(dfd) < 1e-6), iterations=3)
    fin = dict(how='the posted files simulated, the cap read from cap_L.step and laid on the rear-up plate through the same '
                   'frames; one cell of give at walls',
               overcut_from_underside_cells=int(ovb.sum()),
               overcut_from_underside_worst_mm=round(float(np.max(np.where(ovb, dep - zb_ok, 0))), 3),
               overcut_from_front_cells=int(ovt.sum()),
               underside_left_T1_could_reach_cells=int(miss.sum()),
               underside_left_in_corners_tighter_than_T1_mm3=round(float(np.sum(np.where(tight, dd - reach, 0))) * px * px, 2),
               faced_floor_depth_from_design_mm=[round(float(dep[flat_u].min()), 4), round(float(dep[flat_u].max()), 4)],
               cap_thickness_at_the_faced_floor_mm=[round(float((hi - dfn)[flat_u & flat_f].min()), 4),
                                                    round(float((hi - dfn)[flat_u & flat_f].max()), 4)],
               faced_floor_rear_Z=round(-(T - 5.0), 3))
    if ovb.sum() or ovt.sum() or miss.sum():
        bad.append('finished cap: overcut %d / %d cells, left %d cells' % (ovb.sum(), ovt.sum(), miss.sum()))
    if abs(fin['cap_thickness_at_the_faced_floor_mm'][0] - 5.0) > 0.01 or abs(fin['cap_thickness_at_the_faced_floor_mm'][1] - 5.0) > 0.01:
        bad.append('the faced cap is not 5.00: %s' % fin['cap_thickness_at_the_faced_floor_mm'])
    # what stays on the cap outside the STEP: the lip
    ok, lab, mat, cid = joined(dfn, hi, sl, seed)
    capc = np.zeros(part.shape, bool)
    capc[sl] = (lab == cid) & mat
    dout = distance_transform_edt(~part, sampling=px)
    din = distance_transform_edt(part, sampling=px)
    lip = capc & ~part & (dout > 1.5 * px)                 # one cell round the outline is the grid's own wall
    fin['metal_on_the_cap_outside_the_STEP'] = dict(
        widest_mm=round(float(dout[lip].max()), 3) if lip.any() else 0.0,
        tallest_mm=round(float((hi - dfn)[lip].max()), 3) if lip.any() else 0.0,
        lowest_over_front_face_mm=round(float(dfn[lip].min()), 3) if lip.any() else None,
        highest_over_front_face_mm=round(float(hi[lip].max()), 3) if lip.any() else None,
        reading='a lip round the underside edge, between the front channel floor, 4.20 to 4.40 over the front face, and the '
                'underside at 5.00, as wide as the freeing laps stand off; a 0.05 grid reads it up to one cell wider')
    lp = fin['metal_on_the_cap_outside_the_STEP']
    if lp['widest_mm'] > 0.15 + 1.5 * px or lp['tallest_mm'] > C.SKIN_MAX + 0.01 or (lp['lowest_over_front_face_mm'] or 9) < 5.0 - C.SKIN_MAX - 0.01:
        bad.append('metal left on the cap is more than the lip: %s' % lp)
    # features: holes, nut pockets, lightening pocket, engraving
    X, Y = np.meshgrid(np.arange(nx) * px, np.arange(ny) * px, indexing='ij')
    feats = []
    for n in F.p['nuts']:
        c = F.rear(n['c'])
        dh = np.hypot(X - c[0], Y - c[1])
        mh = dh < n['hole_d'] / 2 - 0.1
        deep = part & (dep > 2.5)
        near = deep & (dh < 3)
        cen = (float(X[near].mean()), float(Y[near].mean()))
        pk = core & (np.abs(dd - n['depth']) < 1e-6) & (dh < 6)
        feats.append(dict(hole_at_rear=[round(c[0], 2), round(c[1], 2)], hole_found_at=[round(cen[0], 2), round(cen[1], 2)],
                          hole_centre_error_mm=round(math.dist(c, cen), 3),
                          hole_depth_from_underside=[round(float(dep[mh].min()), 3), round(float(dep[mh].max()), 3)],
                          hole_designed=n['hole_depth'],
                          nut_pocket_floor_depth=[round(float(dep[pk].min()), 3), round(float(dep[pk].max()), 3)],
                          nut_pocket_designed=n['depth']))
        if feats[-1]['hole_centre_error_mm'] > 0.05 or abs(feats[-1]['hole_depth_from_underside'][0] - n['hole_depth']) > 0.03 \
                or abs(feats[-1]['nut_pocket_floor_depth'][0] - n['depth']) > 0.01:
            bad.append('nut pocket or hole off: %s' % feats[-1])
    lt = binary_erosion(core & (np.abs(dd - 2.0) < 1e-6) & (reach > 2.0 - 1e-6), iterations=2)
    fin['nut_pockets_and_holes'] = feats
    fin['lightening_pocket_floor_depth'] = [round(float(dep[lt].min()), 3), round(float(dep[lt].max()), 3)]
    eng = (df - dfn) > 1e-3
    topf = binary_erosion(part & (np.abs(dfd) < 1e-6), iterations=1)
    light_m = part & (np.abs(dep - 2.0) < 0.05)
    try:
        rev = json.load(open(os.path.join(C.CNC, 'wing_alu5', 'check_cap_L.json')))['checks']
        rev_skin = rev['engraving_least_skin_over_lightening_pocket_mm']
    except Exception:
        rev_skin = None
    fin['engraving'] = dict(cells=int(eng.sum()), outside_the_top_face_cells=int((eng & ~topf).sum()),
                            deepest_mm=round(float((df - dfn)[eng].max()), 3),
                            least_skin_over_lightening_pocket_mm=round(float((hi - df)[eng & light_m].min()), 3),
                            reviewed_cap_job_says=rev_skin,
                            reading='the engraving is on the front face and the lightening pocket on the underside: the '
                                    'same least skin as the reviewed cap means the two sides are the right way round '
                                    'to each other')
    if (eng & ~topf).sum() or (rev_skin is not None and abs(fin['engraving']['least_skin_over_lightening_pocket_mm'] - rev_skin) > 0.02):
        bad.append('engraving off the top face or not over the same pocket: %s' % fin['engraving'])
    rep['finished_cap'] = fin
    # cell by cell against the reviewed cap job in its own blank
    rep['against_the_reviewed_cap_job'] = same_as_reviewed(F, px, part, dep, dfn, nx, ny)
    if rep['against_the_reviewed_cap_job'].get('cells_off', 0):
        bad.append('the cap differs from the reviewed cap job: %s' % rep['against_the_reviewed_cap_job'])
    print('  STEP and reviewed comparison, %.0f s' % (time.time() - t0))
    rep['side2_rapids'] = r3
    # the side 2 Z touch-off spot: uncut on both faces, on the frame, clear of cuts and of the clamp bands
    tx, ty = info['touch']
    X_, Y_ = np.meshgrid(np.arange(nx) * px, np.arange(ny) * px, indexing='ij')
    near = np.hypot(X_ - tx, Y_ - ty) <= 3.0
    gone2 = gone1[::-1, :]
    cut_any = (df > 1e-3) | (s3.top < -1e-3) | gone2 | (-sm.top[::-1, :] > 1e-3)
    dcut = distance_transform_edt(~cut_any, sampling=px)
    rep['touch_off'] = dict(at=[tx, ty], how='the tool tip touches the rear face with the clamps on; the spot must be '
                                             'uncut on both faces and on the frame within 3 of it',
                            uncut_within_3_mm=bool(not cut_any[near].any()),
                            nearest_cut_mm=round(float(dcut[int(round(tx / px)), int(round(ty / px))]), 2),
                            off_back_band_mm=round(PY - C.BACK_TOES - ty, 2), off_front_band_mm=round(ty - C.FRONT_TOES, 2),
                            off_left_edge_mm=tx)
    to = rep['touch_off']
    if not to['uncut_within_3_mm'] or min(to['off_back_band_mm'], to['off_front_band_mm'], tx) < 3.0:
        bad.append('the touch-off spot is not on clear uncut plate: %s' % to)
    rcl = ring_cut_per_lap(L3, ia, ib, info['levels'])
    rep['facing_ring_cut_per_lap'] = rcl
    if max(r['most_cut_in_one_lap_mm'] for r in rcl) > A.LEVEL + 1e-6:
        bad.append('a facing ring lap cuts more than %.1f: %s' % (A.LEVEL, rcl))
    if r3['rapid_xy_below_2'] or r3['rapid_end_below_1']:
        bad.append('file 3 low rapids %s' % r3)
    rep['side2_deepest'] = dict(facing_pocket=min(mm[2][:, 2].min() for mm in mv3 if ia <= mm[4] < ib and mm[1]),
                                underside_features=min(mm[2][:, 2].min() for mm in mv3 if ib <= mm[4] < ic and mm[1]),
                                freeing=min(mm[2][:, 2].min() for mm in mv3 if ic <= mm[4] and mm[1]))
    if rep['side2_deepest']['facing_pocket'] < -(T - 5.0) - 1e-6:
        bad.append('the facing goes deeper than the cap underside')
    # load
    i2 = next(i for i, l in enumerate(L3, 1) if l.startswith('(facing level 2')) if info['levels'][1:] else ib
    fl = facing_load(L3, ia, i2)
    rep['feed_load'] = dict(
        T1_facing_ring=dict(width_mm=round(2 * R1, 3), most_cut_in_one_lap_mm=max(r['most_cut_in_one_lap_mm'] for r in rcl),
                            feed=A.F_SLOT, reviewed='slot 3.175 wide, 0.2 a lap, F500 (cap_L_2c channel, mount web ring)'),
        T1_facing_loops=dict(level_depth_mm=round(info['dl'], 4), step_mm=info['step'], feed=C.F_FACE,
                             depth_x_step_mm2=round(info['dl'] * info['step'], 4),
                             reviewed='the mount web step: 1.66 x 0.32 = 0.531 mm2 at F690; the preset caps the depth at 1.9',
                             measured_on_level_1=fl,
                             depth_x_measured_max_width_mm2=round(info['dl'] * fl['rows_max_width_mm_over_1mm'], 4)),
        T1_freeing_laps=dict(per_lap_mm=round((-info['depth'] - info['z_free']) / len(info['laps']), 4), feed=A.F_SLOT,
                             reviewed='0.2 a lap, F500, full width'),
        T1_T2_T3_turned_moves='identical to the reviewed cap_L_1, 2a, 2b, 2c moves, proved by reading back: same feeds, '
                              'same depths of cut')
    if rep['feed_load']['T1_facing_loops']['depth_x_measured_max_width_mm2'] > 1.66 * 0.32 * 1.1 or fl['metal_left_after_level_mm2'] > 0.05:
        bad.append('facing load or coverage: %s' % fl)
    # zero offsets
    print('  zero-offset audits ...')
    a2, b2 = A.audit([os.path.join(HERE, 'nc', C.FILE2)], PX, PY, T)
    a2n, b2n = A.audit([os.path.join(HERE, 'nc', C.FILE2N)], PX, PY, T)
    a3, b3 = A.audit([os.path.join(HERE, 'nc', C.FILE3)], PX, PY, T)
    rep['zero_offset_audit'] = dict(how='alu5_lib.audit: each file replayed on an uncut %.0f x %.0f x %.2f plate with the '
                                        'zero off by each offset, 0.1 grid; an uncut plate is the most metal either side can '
                                        'have, so a rapid or a plunge that is safe there is safe on the real plate' % (PX, PY, T),
                                    file2=a2, file2_no_engraving=a2n, file3=a3, problems=b2 + b2n + b3)
    bad += b2 + b2n + b3
    print('  audits done, %.0f s' % (time.time() - t0))
    # a page turn that is off: the plate width wrong by 0.3
    pt = {}
    for dx in (0.3, -0.3):
        s = new_sim(PX, PY, px)
        run(s, mv3, dx=dx)
        hi_ = T + s.top
        dep_ = 5.0 - hi_
        ov = core & (dep_ > zb_ok + 0.02)
        ok_, lab_, mat_, cid_ = joined(dfn, hi_, sl, seed)
        capc_ = np.zeros(part.shape, bool)
        capc_[sl] = (lab_ == cid_) & mat_
        lip_ = capc_ & ~part
        edge = ov & (din <= 1.0) & (np.abs(dd) < 1e-6)
        pt['program X off by %+.1f' % dx] = dict(
            cap_freed=not ok_,
            edge_step_widest_into_the_cap_mm=round(float(din[edge].max()), 3) if edge.any() else 0.0,
            edge_step_tallest_mm=round(float(np.minimum(dep_, 5.0 - dfn)[edge].max()), 3) if edge.any() else 0.0,
            lip_on_the_other_side_widest_mm=round(float(dout[lip_ & (dout > 1.5 * px)].max()), 3) if (lip_ & (dout > 1.5 * px)).any() else 0.0,
            underside_features='the nut pockets, holes and lightening pocket all land 0.3 off in X against the outline and '
                               'the engraving; the reviewed cap leaves 2.5 or more between them and the outline')
    rep['page_turn_off_by_0_3'] = pt
    rep['page_turn_off_by_0_3']['how'] = 'file 3 simulated with every X moved 0.3, on the same side-1 result'
    rep['proofs'] = {k: dict(moves=v[0], worst_difference=v[1], **({'cutting_Z_lowered': v[2]} if len(v) > 2 else {}))
                     for k, v in info['proofs'].items()}
    rep['times'] = info['times']
    rep['comments'] = 'every line with a bracket is one plain comment at its end with no bracket inside: asserted when written'
    out = dict(job='left front cap on the 100 x 100 plate, files 2 and 3', plate=[PX, PY, T],
               files=[C.FILE1 + ' (not changed, simulated as side 1 starts)', C.FILE2, C.FILE2N, C.FILE3],
               problems=bad, checks=rep)
    json.dump(out, open(os.path.join(HERE, 'check_cap.json'), 'w'), indent=1, default=float)
    # pictures
    st = 2
    import tempfile
    npz = os.path.join(tempfile.gettempdir(), 'cap_sheet_arrays.npz')
    np.savez_compressed(npz,
                        px=px * st, PX=PX, PY=PY, T=T,
                        side1=-np.minimum(sm.top, se.top)[::st, ::st], mount=mount[::st, ::st], cap1=cap1[::st, ::st],
                        side2=-s3.top[::st, ::st], through2=(hi - dfn <= C.JOIN_EPS)[::st, ::st], part2=part[::st, ::st],
                        free=np.array([p.p0 for p in A.no_slivers(info['free_loop'])]),
                        free_pts=A.sample(info['free_loop'], 0.2),
                        ext=json.dumps(ext), front=C.FRONT_TOES, back=C.BACK_TOES, zfree=info['z_free'],
                        gone2=gone2[::st, ::st], touch=np.array(info['touch'], float))
    subprocess.run([C.GAZE_PY, '-I', os.path.join(HERE, 'sheet_cap.py'), npz, HERE], check=True)
    print('check_cap.json: %d problems, %.0f s' % (len(bad), time.time() - t0))
    for p in bad:
        print('  PROBLEM:', p)
    return out


def same_as_reviewed(F, px, part, dep, dfn, nx, ny):
    """The reviewed cap job (setup 1 turned into setup 2's blank, 2a, 2c) simulated in its own 46.7 x 83.8 blank on the
    same grid, then laid on the rear-up plate by whole cells: inside the cap, 0.4 in from its outline, the depths from
    the underside and from the front must be the reviewed ones."""
    I0, J0 = F.ox3 / px, F.oy / px
    if abs(I0 - round(I0)) > 1e-6 or abs(J0 - round(J0)) > 1e-6:
        return dict(skipped='the plate width puts the cap off the 0.05 grid; the STEP checks above still apply')
    I0, J0 = int(round(I0)), int(round(J0))
    W, Lb = F.w, F.h
    d = os.path.join(C.SRC)
    s1 = A.Sim(W, Lb, px)
    s1.run(os.path.join(d, C.S1), xform=lambda x: W - x)
    s2 = A.Sim(W, Lb, px)
    sx = lambda x: x + W
    s2.run(os.path.join(d, C.S2[0]), xform=sx)
    s2.run(os.path.join(d, C.S2[2]), xform=sx)
    na, nb = s1.top.shape
    a = np.arange(na)
    bb = np.arange(nb)
    A_, B_ = np.meshgrid(a, bb, indexing='ij')
    I, J = I0 + B_, J0 + A_
    ok = (I >= 0) & (I < nx) & (J >= 0) & (J < ny)
    from scipy.ndimage import binary_erosion, maximum_filter, minimum_filter
    inner = binary_erosion(part, iterations=8)
    look = np.zeros(A_.shape, bool)
    look[ok] = inner[I[ok], J[ok]]
    dep_rev = -s1.top
    fr_rev = -s2.top
    ours_d = np.full(A_.shape, np.nan)
    ours_f = np.full(A_.shape, np.nan)
    ours_d[ok] = dep[I[ok], J[ok]]
    ours_f[ok] = dfn[I[ok], J[ok]]
    off_d = look & ((ours_d > maximum_filter(dep_rev, 3) + 0.01) | (ours_d < minimum_filter(dep_rev, 3) - 0.01))
    off_f = look & ((ours_f > maximum_filter(fr_rev, 3) + 0.01) | (ours_f < minimum_filter(fr_rev, 3) - 0.01))
    return dict(how='the reviewed cap_L_1, 2a and 2c simulated in their own blank on the same 0.05 grid; the plate result '
                    'laid back on it by whole cells, X rear = Y blank + %.2f, Y rear = X blank + %.2f; compared 0.4 and more '
                    'inside the outline, one cell of give, 0.01 in depth' % (F.ox3, F.oy),
                cells_compared=int(look.sum()), cells_off=int(off_d.sum() + off_f.sum()),
                underside_depth_largest_difference_mm=round(float(np.nanmax(np.abs(np.where(look, ours_d - dep_rev, 0)))), 4),
                front_depth_largest_difference_mm=round(float(np.nanmax(np.abs(np.where(look, ours_f - fr_rev, 0)))), 4))
