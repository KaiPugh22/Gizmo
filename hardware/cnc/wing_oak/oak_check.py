"""
Checks one oak job's POSTED programs in order (top; then, turned like a page, the page file, the engraving file if the
job has one, and the outline file) in block1's 0.1 mm height map against the parts as designed (real/, holes and all),
as eye_back_check.py does for the eye back. README.md, "Checks".

    ~/.local/share/crown-cad/bin/python -I oak_check.py <job>        exits 1 on any problem

Overcut, wood left (flat faces and slopes), every outline cut right through all round, no hole through a part that
isn't designed, openings and the bore through an end through, the engraving's depth against its depth map, rapids into
wood, T3's shank, the collet nut, the deepest each bit goes against its flutes, travel, the same run with the zero off
by 0.5 in X, Y and Z, and the engraving file skipped. Writes nc/<job>/<job>_check.json and <job>_sim.png.
"""
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B1 = os.path.normpath(os.path.join(HERE, '..', 'block1'))
EBD = os.path.normpath(os.path.join(HERE, '..', 'eye_back'))
sys.path.insert(0, HERE)

FLUTE = {20: 17.0, 2: 5.4, 3: 1.54, 9: 10.5, 1: 12.0, 4: 5.5}     # cutting length below the tip (the library)
CB_RUB = 0.05               # T3 in a counterbore (2026-12-13): its shank is checked to this, not EC's 0.3 (README, "Full-depth blocks")


def t3_in_counterbores(N, lines, ops, face):
    """Whether every T3 move of a second-side program that goes below its faced surface is down a counterbore cut by the same
    program (so in the same frame: a zero off moves the bore and the bit together), and the exact clearances there: for each
    counterbore, the bore's radius from T20's widest orbit, the shank's edge from T3's widest, the gap between."""
    import numpy as np
    cbs = [o for o in ops if o.get('cbore') and o['cbore']['side'] == 'bottom']
    pts, _, _ = N.moves(lines)
    t3 = [(x, y, z) for (x, y, z, t, r) in pts if t == 3 and x is not None and z is not None and z < -face + 0.5]
    if not t3 or not cbs:
        return None
    out = []
    C = np.array([N.bottom_xy(o['x'], o['y']) for o in cbs])          # model -> the second side's X Y (a page turn)
    P = np.array(t3)
    dd = np.hypot(P[:, 0:1] - C[:, 0][None], P[:, 1:2] - C[:, 1][None])
    near = dd.min(1)
    outside = int((near > cbs[0]['cbore']['d'] / 2 - 3.175 / 2).sum())
    t20 = np.array([(x, y, z) for (x, y, z, t, r) in pts if t == 20 and x is not None and z is not None and z < -face - 0.5])
    for k, o in enumerate(cbs):
        mine = P[np.argmin(dd, 1) == k]
        d20 = np.hypot(t20[:, 0] - C[k, 0], t20[:, 1] - C[k, 1]) if len(t20) else np.array([])
        orb20 = float(d20[d20 < o['cbore']['d'] / 2].max()) if (d20 < o['cbore']['d'] / 2).any() else None
        orb3 = float(np.hypot(mine[:, 0] - C[k, 0], mine[:, 1] - C[k, 1]).max()) if len(mine) else None
        bore_r = orb20 + 3.175 / 2 if orb20 is not None else None
        out.append(dict(what=o['what'], bore_r=round(bore_r, 4) if bore_r else None, t3_orbit=round(orb3, 4) if orb3 is not None else None,
                        shank_edge_r=round(orb3 + 3.175 / 2, 4) if orb3 is not None else None,
                        shank_clearance=round(bore_r - orb3 - 3.175 / 2, 4) if (bore_r and orb3 is not None) else None,
                        deepest_t3_z=round(float(mine[:, 2].min()), 3) if len(mine) else None))
    return dict(t3_moves_below_face=len(t3), outside_a_counterbore=outside, bores=out)
STICK = 20.0
STEEP_DZ, STEEP_RATIO, STEEP_XY = 1.0, 0.5, 0.1   # a feed move below the faced face dropping or climbing over 1.0 with an XY
                                                  # part over 0.1 but under half its Z: steeper than any slope the parts have


def steep_diagonals(lines, z_face):
    """Feed moves below z_face that go steeply down or up while moving sideways (review 2026-12-13): the slope rows joined two
    drop-cutter samples a wall apart by one straight move, a wedge into the wall that the 0.1 grid's overcut test (5 cells
    wide) cannot see. oak_extra.corners puts the corner in. Returns [(line, tool, xy, dz)]."""
    out, pos, mode, tool = [], [None, None, None], 0, None
    for i, l in enumerate(lines):
        c = re.sub(r'\(.*?\)', '', l).strip().upper()
        m = re.search(r'T(\d+)M6', c)
        if m:
            tool = int(m.group(1))
            continue
        gs = [int(g) for g in re.findall(r'G(\d+)', c) if int(g) in (0, 1, 2, 3)]
        if gs:
            mode = gs[-1]
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZ])([-+]?\d*\.?\d+)', c))
        if not w:
            continue
        new = [w.get(k, pos[j]) for j, k in enumerate('XYZ')]
        if mode == 1 and None not in pos and None not in new and min(new[2], pos[2]) < z_face - 0.05:
            dz, dxy = abs(new[2] - pos[2]), math.hypot(new[0] - pos[0], new[1] - pos[1])
            if dz > STEEP_DZ and STEEP_XY < dxy < STEEP_RATIO * dz:
                out.append((i + 1, tool, round(dxy, 3), round(dz, 3)))
        pos = new
    return out


def feed_after_m6_without_f(lines):
    """The first feed move after each tool change, where it has no F of its own (review 2026-12-13; oak_nc.f_after_m6)."""
    out, armed, mode = [], False, 0
    for i, l in enumerate(lines):
        c = re.sub(r'\(.*?\)', '', l).strip().upper()
        if re.search(r'T\d+M6', c):
            armed = True
        gs = [int(g) for g in re.findall(r'G(\d+)', c) if int(g) in (0, 1, 2, 3)]
        if gs:
            mode = gs[-1]
        if armed and mode in (1, 2, 3) and re.search(r'[XYZ][-+]?\d', c):
            if not re.search(r'F[-+]?\d', c):
                out.append((i + 1, l.strip()))
            armed = False
    return out


def deepest(lines):
    """{tool: deepest Z} over a program's moves."""
    tool, out = None, {}
    for raw in lines:
        s = re.sub(r'\(.*?\)', '', raw).strip().upper()
        m = re.match(r'T(\d+)M6', s)
        if m:
            tool = int(m.group(1))
            continue
        z = re.search(r'\bZ([-+]?\d*\.?\d+)', s)
        if z and tool is not None:
            out[tool] = min(out.get(tool, 99.0), float(z.group(1)))
    return out


def low_rapids(lines, z_wood, margin=0.3):
    """Rapids whose path goes below margin over z_wood, the highest wood of that side once its facing is done (the faced
    face, or Z0 on a second side faced only round the parts), other than a straight lift: (line, text). The patched
    originals have none, so no rapid comes within 0.3 of the wood by construction (README, "The originals' tight moves")."""
    mode, pos, bad = 0, [None, None, None], []
    for i, s in enumerate(lines):
        c = re.sub(r'\(.*?\)', '', s).strip().upper()
        if re.match(r'G(28|53)\b', c):
            continue
        gs = [int(g) for g in re.findall(r'G(\d+)', c) if int(g) in (0, 1, 2, 3)]
        if gs:
            mode = gs[-1]
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZ])([-+]?\d*\.?\d+)', c))
        if not w:
            continue
        new = [w.get(k, pos[j]) for j, k in enumerate('XYZ')]
        if mode == 0 and new[2] is not None:
            zlo = min(new[2], pos[2]) if pos[2] is not None else new[2]
            flat = None not in pos and None not in new and abs(new[0] - pos[0]) < 1e-6 and abs(new[1] - pos[1]) < 1e-6
            if zlo < z_wood + margin - 1e-9 and not (flat and new[2] >= pos[2] - 1e-9):
                bad.append((i + 1, s.strip()))
        pos = new
    return bad


def clamp_room(N, progs, zones, R=3.175 / 2, nut_r=10.0, stick=20.0, step=0.5):
    """How high a clamp may stand in each zone (README, "A blank with room to spare"): over every move of the side's files,
    the bit's tip where its axis comes within R + 0.5 of the zone, the collet nut's underside (tip + stick) where it comes
    within nut_r + 0.5. Returns {zone id: (least allowed Z, where)}; 99 = nothing comes near."""
    import numpy as np
    P = []
    for ln in progs:
        pts, _, _ = N.moves(ln)
        prev = None
        for (x, y, z, tool, rapid) in pts:
            if x is None or y is None or z is None:
                prev = None
                continue
            if prev is not None:
                n = max(1, int(math.ceil(max(abs(x - prev[0]), abs(y - prev[1])) / step)))
                f = np.arange(1, n + 1) / n
                P.append(np.column_stack([prev[0] + (x - prev[0]) * f, prev[1] + (y - prev[1]) * f, prev[2] + (z - prev[2]) * f]))
            else:
                P.append(np.array([[x, y, z]]))
            prev = (x, y, z)
    P = np.concatenate(P)
    out = {}
    for zn in zones:
        x0, x1, y0, y1 = zn['rect']
        d = np.hypot(np.maximum.reduce([x0 - P[:, 0], P[:, 0] - x1, np.zeros(len(P))]),
                     np.maximum.reduce([y0 - P[:, 1], P[:, 1] - y1, np.zeros(len(P))]))
        lim = np.full(len(P), 99.0)
        lim = np.where(d <= nut_r + 0.5, P[:, 2] + stick, lim)
        lim = np.where(d <= R + 0.5, P[:, 2], lim)
        k = int(np.argmin(lim))
        out[zn['id']] = (round(float(lim[k]), 2), [round(float(v), 1) for v in P[k]])
    return out


def main(job):
    os.environ['BLOCK1_LAYOUT'] = os.path.join(HERE, job, 'layout.json')
    for p in (B1, EBD):
        sys.path.insert(0, p)
    import nc_sim as N
    import numpy as np
    import eye_back_check as EC
    import holes_nc as H
    import oak_extra as X
    import skin as SK_
    from scipy.ndimage import minimum_filter, maximum_filter, label, distance_transform_edt, binary_fill_holes, binary_erosion, uniform_filter
    d = os.path.join(HERE, 'nc', job)
    lay = N.LAY
    face_t, face_b = lay['face_top'], lay['face_bottom']
    ops = json.load(open(os.path.join(HERE, job, 'ops.json')))['ops']
    engr = [o for o in ops if o['kind'] == 'engrave']
    files = dict(top=os.path.join(d, job + '_TOP.cnc'), page=os.path.join(d, job + '_BOTTOM_page.cnc'),
                 engrave=os.path.join(d, job + '_BOTTOM_engrave.cnc') if engr else None,
                 outline=os.path.join(d, job + '_BOTTOM_outline.cnc'))
    progs = {k: open(f).read().splitlines() for k, f in files.items() if f}
    N.LAY['parts_dir'] = os.path.join(HERE, job, 'real')
    top, bot = N.envelopes()
    inside = np.isfinite(top)
    m_top, m_bot = (lambda x, y: (x, y)), N.bottom_xy
    rep = {'job': job, 'programs': [os.path.basename(f) for f in files.values() if f], 'blank': lay['block'],
           'faced': [face_t, face_b]}
    s1, rapA, rubA = EC.simulate(progs['top'], m_top)
    nut = {'top': EC.simulate.nut}
    cbt3 = t3_in_counterbores(N, progs['page'], ops, face_b)
    rep['t3_in_counterbores'] = cbt3
    t3_keep = EC.T3_R

    def page_sim(*a, **k):
        """The page simulated with T3's rub ring at CB_RUB, not 0.3, when all its T3 work is down counterbores it cut itself."""
        if cbt3 and not cbt3['outside_a_counterbore']:
            EC.T3_R = t3_keep - 0.3 + CB_RUB
        try:
            return EC.simulate(*a, **k)
        finally:
            EC.T3_R = t3_keep
    sp, rapP, rubP = page_sim(progs['page'], m_bot)
    nut['page'] = EC.simulate.nut
    s2 = sp.copy()
    rapE = rubE = []
    if engr:
        s2, rapE, rubE = EC.simulate(progs['engrave'], m_bot, surf=s2)
        nut['engrave'] = EC.simulate.nut
    s_before_outline = s2.copy()
    s2, rapO, rubO = EC.simulate(progs['outline'], m_bot, surf=s2)
    nut['outline'] = EC.simulate.nut
    _, rapO_skip, _ = EC.simulate(progs['outline'], m_bot, surf=sp.copy())     # the engraving file skipped
    z_top, z_bot = N.T + s1, -s2
    # the skin: the wood left round each part after the page file and after the engraving (README, "The skin")
    sk = {}
    for nm, sb_ in (('after_page', sp), ('after_engrave', s_before_outline if engr else None)):
        if sb_ is None:
            continue
        band, t = SK_.thickness_band(N, z_top, -sb_, inside, 1.0)
        sk[nm] = dict(band_mm2=round(float(band.sum() * N.PX ** 2), 1), least=round(float(t.min()), 3),
                      pct_at_least_1_9=round(100.0 * float((t >= SK_.SKIN - 0.1).sum()) / max(1, t.size), 2),
                      pct_at_least_1_0=round(100.0 * float((t >= 1.0).sum()) / max(1, t.size), 2),
                      through_cells=int((t <= 0.02).sum()),
                      least_if_blank_0_2_thinner=round(float(t.min()) - 0.2, 3),
                      thin_spots=EC.spots(band & ((z_top - (-sb_)) < SK_.SKIN - 0.1), SK_.SKIN - (z_top - (-sb_))))
    rep['skin_round_parts'] = sk
    X_, Y_ = np.meshgrid((np.arange(s1.shape[0]) + 0.5) * N.PX, (np.arange(s1.shape[1]) + 0.5) * N.PX, indexing='ij')
    # the engraving: expected depth in each cell, measured on the part's bottom face
    eng = X.expected_engraving(N, engr, s1.shape) if engr else np.zeros(s1.shape)
    eng_zone = binary_fill_holes(eng > 0) | (maximum_filter(eng, size=5) > 0)
    top_ok = minimum_filter(np.where(inside, top, -1e9), size=5)
    bot_ok = maximum_filter(np.where(inside, bot, 1e9), size=5)
    g1 = inside & (z_top < top_ok - 0.05)
    g2 = inside & (z_bot > bot_ok + 0.05) & ~eng_zone
    for nm, g, err in (('from_top', g1, top_ok - z_top), ('from_bottom', g2, z_bot - bot_ok)):
        rep['overcut_' + nm] = dict(cells=int(g.sum()), worst=round(float(np.max(np.where(g, err, 0))), 3), spots=EC.spots(g, err))
    if engr:
        cut = np.where(inside, z_bot - bot, 0.0)                    # how far up into the part from its bottom face
        on_face = inside & (np.abs(bot - min(o['z_face'] for o in engr)) < 0.01)
        zone = eng_zone & on_face
        face_core = binary_erosion(on_face, iterations=2)          # a wall's own edge cell is the grid, not a cut
        # the V's flank is steep (a 0.1 cell is 0.37 of depth on it): the map's own value one cell either way is allowed
        hi_ok, lo_ok = maximum_filter(eng, size=3), minimum_filter(eng, size=3)
        dev = np.where(zone, np.where(cut > hi_ok, cut - hi_ok, np.where(cut < lo_ok, cut - lo_ok, 0.0)), 0.0)
        full = (eng >= max(o['depth'] for o in engr) - 1e-6) & on_face
        rep['engraving'] = dict(
            depth=[o['depth'] for o in engr], cells=int(zone.sum()),
            deeper_than_map_worst=round(float(dev.max()), 3), shallower_than_map_worst=round(float(-dev.min()), 3),
            full_depth_cells_reached_pct=round(100.0 * float(((cut >= eng - 0.06) & full).sum()) / max(1, full.sum()), 1),
            cut_outside_its_zone_cells=int((face_core & ~eng_zone & (cut > 0.05)).sum()),
            cut_outside_its_zone_spots=EC.spots(face_core & ~eng_zone & (cut > 0.05), cut, min_cells=1),
            pictures='hardware/cad/wings/docs/engraving-caps.png; ' + ', '.join(sorted({o['picture'].split(' and ')[-1] for o in engr})))
    pil = np.zeros_like(inside)
    for o in ops:                                    # the pilots: spotted and drilled by hand, or bored short by T4 (checked below)
        if o['kind'] in ('spot', 'pilot'):
            pil |= np.hypot(X_ - o['x'], Y_ - o['y']) <= o['d'] / 2 + 0.5
    tz = np.where(inside, top, np.nan)
    bz = np.where(inside, bot, np.nan)
    flat_t = inside & ~pil & ((maximum_filter(np.nan_to_num(tz, nan=-1e3), size=5) - minimum_filter(np.nan_to_num(tz, nan=1e3), size=5)) < 0.3)
    flat_b = inside & ~pil & ~eng_zone & ((maximum_filter(np.nan_to_num(bz, nan=-1e3), size=5) - minimum_filter(np.nan_to_num(bz, nan=1e3), size=5)) < 0.3)
    lt = np.where(inside, z_top - top, 0)
    lb = np.where(inside & ~eng_zone, bot - z_bot, 0)
    rep['left_on_top_p95'] = round(float(np.percentile(lt[inside], 95)), 3)
    rep['left_on_top_over_0.3'] = EC.spots(flat_t & (lt > 0.3), lt)
    rep['left_below_p95'] = round(float(np.percentile(lb[inside], 95)), 3)
    rep['left_below_over_0.3'] = EC.spots(flat_b & (lb > 0.3), lb)
    # the slopes (rows) and the walls next to nothing flat: how much is left on them
    for nm, env, left in (('top', tz, lt), ('bottom', -bz, lb)):
        fill = np.where(inside, env, np.nanmin(env) - 50)
        gx, gy = np.gradient(fill, N.PX)
        sl = uniform_filter(np.where(inside, np.degrees(np.arctan(np.hypot(gx, gy))), 90.0), size=3)
        slope = binary_erosion(inside & (sl > X.SLOPE_MIN) & (sl < X.SLOPE_MAX), iterations=3) & ~pil & ~eng_zone
        if slope.sum():
            rep['slopes_%s' % nm] = dict(mm2=round(float(slope.sum() * N.PX ** 2), 1), left_p95=round(float(np.percentile(left[slope], 95)), 3),
                                         left_max=round(float(left[slope].max()), 3), over_0_3=EC.spots(slope & (left > 0.3), left))
    sil = inside
    dist = distance_transform_edt(~sil) * N.PX
    band = (dist > 0.3) & (dist < 1.5) & ~pil
    # a bore breaking out of an end leaves its mouth outside the outline: not an outline band
    obs = [o for o in ops if o['kind'] == 'open_bore']
    for o in obs:
        band &= np.hypot(X_ - o['x'], Y_ - o['y']) > o['d'] / 2 + 1.6
    through = z_top <= z_bot + 1e-6
    rep['outline_band_cut_through_pct'] = round(100.0 * float((band & through).sum()) / max(1, band.sum()), 2)
    lab, k = label(band & ~through)
    rep['outline_band_bridges'] = int(k)
    core = binary_erosion(sil, iterations=2)
    rep['cut_through_inside_part_cells'] = int((core & through).sum())
    opening = binary_erosion(binary_fill_holes(sil) & ~sil, iterations=3)
    for o in ops:
        if o['kind'] in ('spot', 'pilot'):
            opening &= np.hypot(X_ - o['x'], Y_ - o['y']) > o['d'] / 2 + 0.3
    stuck = opening & (z_top > z_bot + 0.05)
    rep['openings_not_through_mm2'] = round(float(stuck.sum() * N.PX ** 2), 2)
    rep['open_bores'] = []
    for o in obs:
        hole = (np.hypot(X_ - o['x'], Y_ - o['y']) <= o['d'] / 2 - 0.15)
        bbx = lay['parts'][o['part']]['box']
        hole &= (X_ >= bbx[0]) & (X_ <= bbx[2]) & (Y_ >= bbx[1]) & (Y_ <= bbx[3])
        rep['open_bores'].append(dict(what=o['what'], cells=int(hole.sum()), through_pct=round(100.0 * float((hole & through).sum()) / max(1, hole.sum()), 2)))
    spots = []
    for o in ops:
        if o['kind'] != 'spot':
            continue
        i, j = int(o['x'] / N.PX), int(o['y'] / N.PX)
        mouth = o['z_top_mouth'] if o['side'] == 'top' else o['z_bot_mouth']
        got = (mouth - z_top[i, j]) if o['side'] == 'top' else (z_bot[i, j] - mouth)
        spots.append(dict(what=o['what'], d=o['d'], mark_depth=round(float(got), 2), drill_by_hand_depth=o['depth']))
    rep['t2_marks'] = spots
    pilots = []                                      # 2026-12-13: pilots bored by T4, to their bore_depth, at their diameter
    for o in ops:
        if o['kind'] != 'pilot':
            continue
        mouth = o['z_top_mouth'] if o['side'] == 'top' else o['z_bot_mouth']
        rr = np.hypot(X_ - o['x'], Y_ - o['y'])
        core_ = rr <= o['d'] / 2 - 0.15
        cut_ = (mouth - z_top) if o['side'] == 'top' else (z_bot - mouth)
        pilots.append(dict(what=o['what'], d=o['d'], planned=o['bore_depth'], design=o['depth'],
                           least_in_core=round(float(cut_[core_].min()), 3), deepest=round(float(cut_[rr <= o['d'] / 2 + 0.2].max()), 3),
                           wood_left_over_hollow=o.get('left_over_hollow')))
    rep['pilot_bores'] = pilots
    rep['rapids_into_wood'] = dict(top=len(rapA), page=len(rapP), engrave=len(rapE), outline=len(rapO), outline_if_engraving_skipped=len(rapO_skip))
    rep['t3_shank_rubs'] = dict(top=len(rubA), page=len(rubP), engrave=len(rubE), outline=len(rubO))
    rep['collet_nut_least_clearance'] = {k: round(v[0], 2) for k, v in nut.items()}
    rep['collet_nut_moves_under_1mm'] = {k: int(v[1]) for k, v in nut.items()}
    reach = {}
    for k, ln in progs.items():
        surface = -face_t if k == 'top' else -face_b
        for tool, z in deepest(ln).items():
            reach.setdefault(k, {})['T%d' % tool] = dict(deepest_z=round(z, 3), below_faced_surface=round(surface - z, 3),
                                                       flute=FLUTE.get(tool), past_flute=round(max(0.0, surface - z - FLUTE.get(tool, 99)), 3),
                                                       collet_nut_over_z0=round(STICK + z, 3))
    rep['reach'] = reach
    travel = {}
    for k, ln in progs.items():
        H.Z_BOTTOM = -(STICK - 1.0)
        try:
            H.check_travel(ln, k)
            travel[k] = 'inside the blank plus the facing margin (2.5 in X, 4.5 in Y)'
        except Exception as e:
            travel[k] = 'FAIL: %s' % e
    rep['travel'] = travel
    W, L, T = lay['block']
    rep['machine'] = 'blank %g x %g x %g inside the Z1\'s 200 x 200 x 100: %s' % (W, L, T, W + 5 <= 200 and L + 9 <= 200)
    audit = {}
    for lbl, sh in (('X+0.5', (0.5, 0, 0)), ('X-0.5', (-0.5, 0, 0)), ('Y+0.5', (0, 0.5, 0)), ('Y-0.5', (0, -0.5, 0)), ('Z-0.5', (0, 0, -0.5))):
        _, ra, ua = EC.simulate(progs['top'], m_top, sh)
        sb, rb, ub = page_sim(progs['page'], m_bot, sh)
        re_, ue = [], []
        if engr:
            sb, re_, ue = EC.simulate(progs['engrave'], m_bot, sh, surf=sb)
        _, ro, uo = EC.simulate(progs['outline'], m_bot, sh, surf=sb)
        allr = ra + rb + re_ + ro
        bad = [c for c in allr if c[4] > 0.1]
        audit[lbl] = dict(rapids_over_0_1=len(bad), worst_rapid=round(max([c[4] for c in allr] or [0]), 3),
                          t3_rubs=len(ua) + len(ub) + len(ue) + len(uo), worst=sorted(bad, key=lambda c: -c[4])[:3])
    rep['zero_off_audit'] = audit
    # by construction: no rapid below 0.3 over the side's highest wood, other than straight up (after patch_originals.py)
    free = lay.get('free_blank')
    zw = {'top': -face_t, 'page': 0.0 if free else -face_b, 'engrave': 0.0 if free else -face_b, 'outline': 0.0 if free else -face_b}
    lr = {k: low_rapids(ln, zw[k]) for k, ln in progs.items()}
    rep['rapids_below_0_3_over_the_wood'] = {k: dict(count=len(v), over_z=zw[k], first=v[:3]) for k, v in lr.items()}
    sd = {k: steep_diagonals(ln, -face_t if k == 'top' else -face_b) for k, ln in progs.items()}
    rep['steep_diagonal_feeds'] = {k: dict(count=len(v), first=v[:3]) for k, v in sd.items()}
    fm = {k: feed_after_m6_without_f(ln) for k, ln in progs.items()}
    rep['feed_moves_after_m6_without_f'] = {k: dict(count=len(v), first=v[:3]) for k, v in fm.items()}
    if free:
        # the second side faced only round the parts (README, "A blank with room to spare")
        bf = lay['bottom_facing']
        Xm, Ym = N.bottom_xy(X_, Y_)                                  # each cell's X Y as the blank lies turned
        faced_area = np.ones_like(inside)
        if bf['x0'] is not None:
            faced_area &= Xm >= bf['x0'] - 0.15
        if bf['y1'] is not None:
            faced_area &= Ym <= bf['y1'] + 0.15
        raw = ~faced_area
        cut_raw = np.where(raw, -s2, 0.0)                           # z_bot over the raw area: 0 where nothing cut it
        rep['raw_area'] = dict(mm2=round(float(raw.sum() * N.PX ** 2), 1), deepest_cut=round(float(cut_raw.max()), 3),
                               note='the second side\'s raw wood outside the faced area, after the page, engraving and outline files')
        # the facing itself: every cell of the faced area within the blank faced, the raw area not
        pg_ = progs['page']
        i0 = next(i for i, q in enumerate(pg_) if q.startswith('(Face this side'))
        i1 = next(i for i in range(i0 + 3, len(pg_)) if pg_[i].strip() == 'G0 Z15.0')
        sF, _, _ = EC.simulate(pg_[:i1 + 1], m_bot)                 # the facing alone
        fa_core = faced_area & ~((Xm < (bf['x0'] or -99) + 0.3) | (Ym > (bf['y1'] or 1e9) - 0.3))
        rep['facing_round_parts'] = dict(faced_cells_pct=round(100.0 * float((fa_core & (sF <= -face_b + 0.01)).sum()) / max(1, fa_core.sum()), 2),
                                         raw_cells_cut=int((raw & (sF < -0.01)).sum()))
        tb = lay['touch_bottom']
        disc = np.hypot(Xm - tb[0], Ym - tb[1]) <= 3.2
        rep['touch_off_spot'] = dict(x=tb[0], y=tb[1], raw_to_the_end=bool((np.abs(s2[disc]) < 0.005).all()),
                                     full_thickness_under=bool((s1[disc] >= -face_t - 0.005).all()))
        # the zero off: no cut in the clamp zones or round the touch-off spot
        zoff = {}
        for lbl, sh in (('X+0.5', (0.5, 0, 0)), ('X-0.5', (-0.5, 0, 0)), ('Y+0.5', (0, 0.5, 0)), ('Y-0.5', (0, -0.5, 0)), ('Z-0.5', (0, 0, -0.5))):
            sb, _, _ = EC.simulate(progs['page'], m_bot, sh)
            if engr:
                sb, _, _ = EC.simulate(progs['engrave'], m_bot, sh, surf=sb)
            sb, _, _ = EC.simulate(progs['outline'], m_bot, sh, surf=sb)
            zc_ = np.zeros_like(inside)
            for zn in lay['clamp_zones']:
                if zn['side'] == 'bottom':
                    a0, a1, b0, b1 = zn['rect']
                    zc_ |= (Xm >= a0) & (Xm <= a1) & (Ym >= b0) & (Ym <= b1)
            zoff[lbl] = dict(clamp_zone_cells_cut=int((zc_ & (sb < -0.005)).sum()), touch_spot_cells_cut=int((disc & (sb < -0.005)).sum()))
        rep['clamp_zones_and_touch_spot_with_the_zero_off'] = zoff
        rooms = {}
        for side_, ks in (('top', ['top']), ('bottom', ['page', 'engrave', 'outline'])):
            zs = [zn for zn in lay['clamp_zones'] if zn['side'] == side_]
            got = clamp_room(N, [progs[k] for k in ks if k in progs], zs)
            for zn in zs:
                a, where = got[zn['id']]
                rooms[zn['id']] = dict(side=side_, name=zn['name'], rect=zn['rect'], said_below_z=zn['below_z'], room_below_z=a,
                                       margin=round(a - zn['below_z'], 2), tightest_move=where)
        rep['clamp_zones'] = rooms
    for k, f in files.items():
        if not f:
            continue
        r = subprocess.run([sys.executable, '-I', os.path.join(B1, 'nc_time.py'), f], capture_output=True, text=True)
        rep['time_' + os.path.basename(f)] = r.stdout.strip().splitlines()[0] if r.stdout else r.stderr[-300:]
    problems = []
    for k_ in ('left_on_top_over_0.3', 'left_below_over_0.3'):
        big = [sp_ for sp_ in rep.get(k_, []) if sp_['mm2'] > 0.5]
        if big:
            problems.append('wood left (%s): %s' % (k_, big[:3]))
    for nm in ('top', 'bottom'):
        s_ = rep.get('slopes_%s' % nm)
        if s_ and [q for q in s_['over_0_3'] if q['mm2'] > 0.5]:
            problems.append('wood left on the slopes (%s): %s' % (nm, s_['over_0_3'][:3]))
    for nm in ('from_top', 'from_bottom'):
        if rep['overcut_' + nm]['cells'] and rep['overcut_' + nm]['worst'] > 0.1:
            problems.append('overcut %s: %d cells, worst %.2f' % (nm, rep['overcut_' + nm]['cells'], rep['overcut_' + nm]['worst']))
    if engr:
        e = rep['engraving']
        if e['deeper_than_map_worst'] > 0.15 or e['full_depth_cells_reached_pct'] < 90 or e['cut_outside_its_zone_cells'] > 5:
            problems.append('engraving off its depth map: %s' % e)
    for nm, v in rep['skin_round_parts'].items():
        if v['least'] < SK_.SKIN - 0.1 or v['least_if_blank_0_2_thinner'] < 1.0:
            problems.append('skin %s: only %.2f of wood round a part (%s)' % (nm, v['least'], v['thin_spots'][:3]))
    if rep['outline_band_cut_through_pct'] < 99.5 or rep['outline_band_bridges']:
        problems.append('outline not through all round: %.1f%%, %d bridges' % (rep['outline_band_cut_through_pct'], rep['outline_band_bridges']))
    if rep['cut_through_inside_part_cells'] > 20:
        problems.append('%d cells cut right through inside a part' % rep['cut_through_inside_part_cells'])
    if rep['openings_not_through_mm2'] > 0.5:
        problems.append('openings not through: %.1f mm2' % rep['openings_not_through_mm2'])
    for b in rep['open_bores']:
        if b['through_pct'] < 99.0:
            problems.append('bore not through: %s' % b)
    for s_ in spots:
        if s_['mark_depth'] < 1.0:
            problems.append('T2 mark too shallow: %s' % s_)
    for p_ in pilots:
        if p_['least_in_core'] < p_['planned'] - 0.15 or p_['deepest'] > p_['planned'] + 0.1:
            problems.append('pilot bore off its depth: %s' % p_)
    if cbt3:
        if cbt3['outside_a_counterbore']:
            problems.append('T3 below the faced back outside a counterbore: %d moves' % cbt3['outside_a_counterbore'])
        for b_ in cbt3['bores']:
            if b_['shank_clearance'] is None or b_['shank_clearance'] < CB_RUB:
                problems.append('T3 shank too near a counterbore wall: %s' % b_)
    if sum(rep['rapids_into_wood'].values()):
        problems.append('rapids into wood: %s' % rep['rapids_into_wood'])
    if sum(rep['t3_shank_rubs'].values()):
        problems.append('T3 shank rubs: %s' % rep['t3_shank_rubs'])
    if min(rep['collet_nut_least_clearance'].values()) < 1.0:
        problems.append('collet nut within %.2f of the wood' % min(rep['collet_nut_least_clearance'].values()))
    for k, tl in reach.items():
        for t_, r_ in tl.items():
            if t_ != 'T20' and r_['past_flute'] > 0 and t_ != 'T3':
                problems.append('%s in %s goes %.2f past its flutes' % (t_, k, r_['past_flute']))
    for k, v in travel.items():
        if v.startswith('FAIL'):
            problems.append('travel: %s' % v)
    for lbl, a in audit.items():
        if a['rapids_over_0_1'] or a['t3_rubs']:
            problems.append('zero %s: %d rapids into wood, %d T3 rubs' % (lbl, a['rapids_over_0_1'], a['t3_rubs']))
    for k, v in rep['steep_diagonal_feeds'].items():
        if v['count']:
            problems.append('%s: %d steep sideways feed moves below the face, a wall between two samples: %s' % (k, v['count'], v['first']))
    for k, v in rep['feed_moves_after_m6_without_f'].items():
        if v['count']:
            problems.append('%s: %d first feed moves after a tool change without their own F: %s' % (k, v['count'], v['first']))
    for k, v in rep['rapids_below_0_3_over_the_wood'].items():
        if v['count']:
            problems.append('%s: %d rapids below 0.3 over the wood, not straight up: %s' % (k, v['count'], v['first']))
    if free:
        if rep['raw_area']['deepest_cut'] > 0.005:
            problems.append('the second side cut its raw area %.2f deep' % rep['raw_area']['deepest_cut'])
        if rep['facing_round_parts']['faced_cells_pct'] < 99.5 or rep['facing_round_parts']['raw_cells_cut']:
            problems.append('the facing round the parts: %s' % rep['facing_round_parts'])
        if not (rep['touch_off_spot']['raw_to_the_end'] and rep['touch_off_spot']['full_thickness_under']):
            problems.append('touch-off spot: %s' % rep['touch_off_spot'])
        for lbl, v in rep['clamp_zones_and_touch_spot_with_the_zero_off'].items():
            if v['clamp_zone_cells_cut'] or v['touch_spot_cells_cut']:
                problems.append('zero %s: cuts in a clamp zone or at the touch-off spot: %s' % (lbl, v))
        for zid, v in rep['clamp_zones'].items():
            if v['margin'] < 0.5 - 1e-6:
                problems.append('clamp zone %s: room only below Z%+.2f, said Z%+.1f' % (zid, v['room_below_z'], v['said_below_z']))
    rep['problems'] = problems
    np.savez_compressed(os.path.join(d, job + '_sim.npz'), z_top=z_top, z_bot=z_bot, top=top, bot=bot)
    json.dump(rep, open(os.path.join(d, job + '_check.json'), 'w'), indent=1)
    try:
        from PIL import Image
        def shade(z, lo, hi):
            a = np.clip((z - lo) / (hi - lo), 0, 1)
            return (np.stack([a * 0.8 + 0.1, a * 0.6 + 0.1, a * 0.4 + 0.1], -1) * 255).astype(np.uint8)
        im1 = shade(np.rot90(z_top), 0, N.T)
        im2 = shade(np.rot90(-z_bot[::-1, :]), -N.T, 0)
        img = np.concatenate([im1, np.full((im1.shape[0], 20, 3), 255, np.uint8), im2], axis=1)
        Image.fromarray(img).resize((img.shape[1] * 3, img.shape[0] * 3), Image.NEAREST).save(os.path.join(d, job + '_sim.png'))
    except Exception as e:
        print('picture skipped:', e)
    print(json.dumps(rep, indent=1, default=str))
    return rep


if __name__ == '__main__':
    r = main(sys.argv[1])
    sys.exit(1 if r['problems'] else 0)
