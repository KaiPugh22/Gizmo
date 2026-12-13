"""
Proves the posted nest programs (nest_nc.py) by height-map simulation against the STEPs, in order across both setups,
and draws a sheet picture per setup. Writes check.json. README.md beside this file, "Checks".

    ~/.local/share/crown-cad/bin/python -I nest_check.py        # builds (nest_nc.build) from layout.json, then checks
"""
import json
import math
import multiprocessing as mp
import os
import re
import sys

import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nest as NS                                    # noqa: E402
import nest_nc as NC                                 # noqa: E402
from nest import A, RG, rot                          # noqa: E402
RN = NC.RN
import rack_check as RC                             # noqa: E402  the reviewed rack checks (wing_rack)
from build123d import import_step                   # noqa: E402

PX = 0.05
SCRATCH = os.environ.get('NEST_SCRATCH', os.path.join(HERE, 'review'))

_kernel = A.kernel


def kernel(tool):
    """alu5's simulator knows T1, T2, T3; T4 is a flat 0.8."""
    if tool == 4:
        return (lambda d: np.zeros_like(d)), RN.T4.R
    return _kernel(tool)


A.kernel = kernel                                    # the reviewed simulator, taught T4 (no file changed)


# ---------------------------------------------------------------- the STEPs on the grid --------------------------
def rack_solid_f2(r):
    """The rack STEP's (x, y) into the layout: rack_geom's frame (the left plate turned 180 deg, then moved to 0, 0),
    then the layout's turn and offset."""
    fn = RG.FILES[r['side']]
    prims, holes = RG._edges(fn, turn=(r['side'] == 'L'))
    mn = RG.dense(prims, 0.05).min(0)
    sgn = -1.0 if r['side'] == 'L' else 1.0
    k, t = r['k'], r['t']

    def f2(q):
        a = (sgn * q[0] - mn[0], sgn * q[1] - mn[1])
        b = rot(k, a)
        return (b[0] + t[0], b[1] + t[1])
    return import_step(fn), f2


def design(b):
    """Per part: top and bottom over the bed (nan off the part) and its mask, in the layout frame."""
    W, L = b['W'], b['L']
    out = []
    for p in b['alu']:
        t, bo, m = A.raster(p['solid'], p['f2'], W, L, PX)
        out.append(dict(name=p['name'], kind=p['kind'], top=t, bot=bo, mask=m, p=p))
    for r in b['racks']:
        s, f2 = rack_solid_f2(r)
        t, bo, m = A.raster(s, f2, W, L, PX)
        out.append(dict(name=r['name'], kind='rack', top=t, bot=bo, mask=m, p=r))
    return out


def run_file(sim, path, xf, only=None):
    return sim.run(path, xform=xf, only=only)


def sub_file(lines, path):
    open(path, 'w').write('\n'.join(['T1M6'] + lines) + '\n')
    return path


# ---------------------------------------------------------------- checks -----------------------------------------
def check(b):
    W, L, T, NX, NY = b['W'], b['L'], b['T'], b['NX'], b['NY']
    progs = b['progs']
    os.makedirs(SCRATCH, exist_ok=True)
    sx = lambda x: x + W                                 # setup 2: X0 on the long face, X negative
    s1x = lambda x: W - x                                # setup 1 turned like a page into the layout frame
    bad, rep = [], {}
    X, Y = np.meshgrid(np.arange(int(math.floor(W / PX)) + 1) * PX, np.arange(int(math.floor(L / PX)) + 1) * PX,
                       indexing='ij')
    metal = ~((X < NX) & (Y < NY))
    D = design(b)
    part_any = np.zeros(X.shape, bool)
    for d in D:
        part_any |= d['mask']
    # ---- setup 1
    s1 = A.Sim(W, L, PX)
    r1 = s1.run(progs['1'], xform=s1x) if '1' in progs else None
    lo = -s1.top                                          # cut up from the underside, mm over the bed
    # ---- setup 2, in order; the engraving apart, as the reviewed check does, and then merged
    s2 = A.Sim(W, L, PX)
    reps = {}
    before_t4 = None
    for k in ('2a', '2a2', '2b', '2c'):
        if k == '2b':
            before_t4 = s2.top.copy()
        if k in progs:
            reps[k] = s2.run(progs[k], xform=sx)
    s2e = A.Sim(W, L, PX)
    if '2d' in progs:
        reps['2d'] = s2e.run(progs['2d'], xform=sx)
    before_free = s2.top.copy()
    # 2e: up to the first freeing lap, then level by level, checking what holds
    lines = open(progs['2e']).read().splitlines()
    marks = b['free_marks']
    hdr = len(open(progs['2e']).read().splitlines()) - len(lines)
    body_start = next(i for i, s in enumerate(lines) if 'T1M6' in s)
    # the marks were taken on the unposted lines; the posted file has the same lines (X moved), so the indices hold
    first = marks[0][0] if marks else len(lines)
    reps['2e_channels'] = s2.run(sub_file(lines[body_start + 1:first], os.path.join(SCRATCH, '_2e_head.cnc')), xform=sx)
    held_log = []
    spots = b['spots']

    def holding(top):
        mat = metal & (top > -T + 0.01)
        lab, n = ndi.label(mat)
        frame = set()
        for c in spots:
            r = c['rect']
            m = (X >= r[0]) & (X <= r[2]) & (Y >= r[1]) & (Y <= r[3])
            frame |= set(np.unique(lab[m & mat]).tolist()) - {0}
        att = {}
        for d in D:
            core = ndi.binary_erosion(d['mask'], iterations=3)
            labs = set(np.unique(lab[core & mat]).tolist()) - {0}
            att[d['name']] = bool(labs & frame)
        waste = mat & ~ndi.binary_dilation(part_any, iterations=2)
        wl = set(np.unique(lab[waste]).tolist()) - {0}
        loose_waste = [int(ndi.sum(mat, lab, q)) for q in wl - frame]
        return att, len(frame), loose_waste
    groups = []
    for n, (i, z, src) in enumerate(marks):
        j = marks[n + 1][0] if n + 1 < len(marks) else next(k for k in range(len(lines) - 1, -1, -1) if lines[k].startswith('G28'))
        groups.append((z, src, lines[i:j]))
    seen_z = []
    for z, src, chunk in groups:
        s2.run(sub_file(chunk, os.path.join(SCRATCH, '_2e_lap.cnc')), xform=sx)
        att, nframe, loose = holding(s2.top)
        held_log.append(dict(lap_to_Z=z, source='alu5 parts' if src == 0 else 'rack %d' % src,
                             parts_still_held=[k for k, v in att.items() if v], freed=[k for k, v in att.items() if not v],
                             frame_pieces_with_a_clamp=nframe, loose_waste_cells=loose))
    rep['freeing_level_by_level'] = held_log
    # every part held until the lap that takes its last metal: alu parts at z_thru, racks at -T (their Z-5.0 lap)
    for h in held_log:
        early = []
        for name in h['freed']:
            kind = name.split()[-1]
            last = b['z_thru'] if kind != 'rack' else -T
            if h['lap_to_Z'] > last + 1e-6:
                early.append(name)
        if early:
            bad.append('freed before its last lap (Z%.2f): %s' % (h['lap_to_Z'], early))
        if h['loose_waste_cells']:
            bad.append('loose waste after the Z%.2f lap: %s cells' % (h['lap_to_Z'], h['loose_waste_cells']))
        if h['frame_pieces_with_a_clamp'] != 1:
            bad.append('after the Z%.2f lap the clamped frame is in %d pieces' % (h['lap_to_Z'], h['frame_pieces_with_a_clamp']))
    if held_log and held_log[-1]['parts_still_held']:
        bad.append('not freed at the end: %s' % held_log[-1]['parts_still_held'])
    hi = T + s2.top
    hi_e = T + np.minimum(s2.top, s2e.top)
    # ---- each part against its STEP
    parts = {}
    for d in D:
        m, t, bo = d['mask'], d['top'], d['bot']
        core = ndi.binary_erosion(m, iterations=2)
        r = {}
        t_ok = ndi.minimum_filter(np.where(m, t, -99), size=3)
        b_ok = ndi.maximum_filter(np.where(m, bo, 99), size=3)
        ovt = core & (hi < t_ok - 0.02)
        ovb = core & (lo > b_ok + 0.02)
        r['overcut_from_top_cells'] = int(ovt.sum())
        r['overcut_from_top_worst_mm'] = round(float(np.max(np.where(ovt, t_ok - hi, 0))), 3)
        r['overcut_from_underside_cells'] = int(ovb.sum())
        if d['kind'] == 'rack':
            # the teeth at 0.05 are the coarse view; the reviewed fine check (0.005, every gap) is below
            ovt_r = core & (hi < t_ok - 0.06)
            r['overcut_from_top_cells_over_0.06'] = int(ovt_r.sum())
            if ovt_r.sum():
                bad.append('%s: overcut %d cells' % (d['name'], ovt_r.sum()))
        elif ovt.sum() or ovb.sum():
            bad.append('%s: overcut, top %d cells (worst %.3f), underside %d' % (d['name'], ovt.sum(),
                                                                                 r['overcut_from_top_worst_mm'], ovb.sum()))
        ring = ndi.binary_dilation(m, iterations=3) & ~ndi.binary_dilation(m, iterations=2)
        nthru = ring & (hi > lo + 1e-3)
        holes = ndi.binary_fill_holes(m) & ~m
        hc = ndi.binary_erosion(holes, iterations=2)
        nthru_h = hc & (hi > lo + 1e-3)
        r['outline_not_through_cells'] = int(nthru.sum())
        r['openings_not_through_cells'] = int(nthru_h.sum())
        if nthru.sum() or nthru_h.sum():
            bad.append('%s: not through, outline %d cells, openings %d' % (d['name'], nthru.sum(), nthru_h.sum()))
        if d['kind'] in ('leaf', 'clamp'):
            p = d['p']
            csk = np.zeros(m.shape, bool)
            for h in p['holes']:
                c = p['f2'](h['c'])
                csk |= np.hypot(X - c[0], Y - c[1]) < h['csk_r'] + 0.1
            flat = core & ~csk & ~ndi.binary_dilation(holes, iterations=2)
            r['faced_top_designed'] = p['top']
            r['faced_top_simulated_range'] = [round(float(hi[flat].min()), 3), round(float(hi[flat].max()), 3)]
            if abs(hi[flat].max() - p['top']) > 0.03 or hi[flat].min() < p['top'] - 0.02:
                bad.append('%s: faced top %s, designed %.2f' % (d['name'], r['faced_top_simulated_range'], p['top']))
            cc = csk & core
            r['countersink_left_max_mm'] = round(float(np.max(np.where(cc, hi - t, -9))), 3)
            r['countersink_overcut_max_mm'] = round(float(np.max(np.where(cc, t - hi, -9))), 3)
            for bb in p.get('bores', []):
                c = p['f2'](bb['c'])
                rr = np.hypot(X - c[0], Y - c[1])
                ann = (rr > 1.0) & (rr < 3.0)
                stand = ann & (hi > lo + 1e-3)
                r.setdefault('sleeve_bore_simulated_least_dia', []).append(round(2 * float(rr[stand].min()), 3))
        if d['kind'] == 'cap':
            p = d['p']
            topc = core & (np.abs(t - T_DESIGN_CAP) < 1e-6)
            r['top_face_left_max_mm'] = round(float(np.max(np.where(topc, hi - t, -9))), 3)
            und = (lo > 0.05) & m
            dist_out = ndi.distance_transform_edt(m, sampling=PX)
            r['underside_feature_to_outline_least_mm'] = round(float(dist_out[und].min()), 2)
            r['with_the_turn_0.5_off_least_mm'] = round(float(dist_out[und].min()) - 0.5, 2)
            hl = []
            for n_ in p['nuts']:
                c = p['f2'](n_['c'])
                mm = np.hypot(X - c[0], Y - c[1]) < n_['hole_d'] / 2 - 0.1
                hl.append(dict(designed=n_['hole_depth'], reached=round(float(lo[mm].min()), 3),
                               skin_over_with_engraving=round(float((hi_e - lo)[mm].min()), 3)))
                if abs(float(lo[mm].min()) - n_['hole_depth']) > 0.03:
                    bad.append('%s: blind hole depth %s' % (d['name'], hl[-1]))
            r['blind_holes'] = hl
            light = m & (lo > 1.95) & (lo < 2.05)
            eng = s2e.top < -1e-3
            r['engraving_deepest_mm'] = round(float(-s2e.top[m].min()), 3)
            if (eng & light).any():
                r['engraving_least_skin_over_lightening_pocket_mm'] = round(float((hi_e - lo)[eng & light].min()), 3)
                if r['engraving_least_skin_over_lightening_pocket_mm'] < 2.4 - 1e-3:
                    bad.append('%s: engraving leaves under 2.4 over the pocket' % d['name'])
            r['engraving_outside_the_top_face_cells'] = int((eng & m & ~topc).sum())
            r['least_thickness_mm'] = round(float(np.where(core, hi_e - lo, 99).min()), 3)
        parts[d['name']] = r
    rep['parts'] = parts
    # ---- what may not be cut
    cutany = metal & ((s2.top < -1e-3) | (s2e.top < -1e-3) | (s1.top < -1e-3))
    deep = metal & (s2.top < -(T - 3.0) - 0.02)                 # deeper than any facing: channels, holes, teeth
    dO = ndi.distance_transform_edt(metal, sampling=PX)          # to the plate's edge (outer or notch)
    notch_edge = ((X >= NX - 0.01) & (X <= NX + NS.EDGE_NOTCH + 3) & (Y < NY + NS.EDGE_NOTCH + 3)) | \
                 ((Y >= NY - 0.01) & (Y <= NY + NS.EDGE_NOTCH + 3) & (X < NX + NS.EDGE_NOTCH + 3))
    dN = ndi.distance_transform_edt(~((X < NX) & (Y < NY)), sampling=PX)
    outer_only = np.ones(X.shape, bool)
    dOut = np.minimum.reduce([X, W - X, Y, L - Y])
    c_out = deep & (dOut < NS.EDGE_OUT - A.R1 * 0 - PX)
    c_notch = deep & (dN < NS.EDGE_NOTCH - PX)
    rep['deep_cuts_closer_than_2.0_to_an_outer_edge_cells'] = int(c_out.sum())
    rep['deep_cuts_closer_than_2.5_to_the_notch_cells'] = int(c_notch.sum())
    rep['least_deep_cut_to_outer_edge_mm'] = round(float(dOut[deep].min()), 2) if deep.any() else None
    rep['least_deep_cut_to_notch_mm'] = round(float(dN[deep].min()), 2) if deep.any() else None
    if c_out.sum() or c_notch.sum():
        bad.append('cuts too near the plate edges: outer %d cells, notch %d' % (c_out.sum(), c_notch.sum()))
    # every cut, the facing included, keeps EDGE_NOTCH from the notch (no facing here runs out through it)
    c_notch_any = cutany & (dN < NS.EDGE_NOTCH - PX)
    rep['any_cut_closer_than_2.5_to_the_notch_cells'] = int(c_notch_any.sum())
    rep['least_any_cut_to_notch_mm'] = round(float(dN[cutany].min()), 2) if cutany.any() else None
    if c_notch_any.sum():
        bad.append('a cut within %.1f of the notch: %d cells' % (NS.EDGE_NOTCH, c_notch_any.sum()))
    dcut = ndi.distance_transform_edt(~cutany, sampling=PX)
    cl = []
    for c in spots:
        r_ = c['rect']
        m = (X >= r_[0]) & (X <= r_[2]) & (Y >= r_[1]) & (Y <= r_[3])
        cl.append(dict(edge=c['edge'], centre_setup2=[round(c['centre'][0] - W, 1), round(c['centre'][1], 1)],
                       centre_setup1=[round(W - c['centre'][0], 1), round(c['centre'][1], 1)],
                       least_distance_to_any_cut_mm=round(float(dcut[m].min()), 2), cut_cells_inside=int((m & cutany).sum())))
        if dcut[m].min() < NS.CLAMP_CLEAR - PX or (m & cutany).any():
            bad.append('clamp spot %s cut or within %.1f' % (c['edge'], NS.CLAMP_CLEAR))
    rep['clamp_spots'] = cl
    # ---- rapids and reach
    allr = dict(reps)
    if r1:
        allr['1'] = r1
    rep['rapids'] = {k: dict(xy_below_Z2=v['rapid_xy_below_2'], ending_below_Z1=v['rapid_end_below_1']) for k, v in allr.items()}
    for k, v in allr.items():
        if v['rapid_xy_below_2'] or v['rapid_end_below_1']:
            bad.append('%s: rapids low' % k)
    deepest = {}
    for v in allr.values():
        for t_, z in v['deepest'].items():
            deepest[t_] = min(deepest.get(t_, 0), z)
    fl = {1: A.T1_FLUTE, 2: A.T2_CONE, 3: A.T3_CONE, 4: RN.T4_FLUTE_LISTED}
    rep['deepest_vs_flute'] = {'T%d' % t_: dict(deepest=round(-z, 3), flute=fl[t_], collet_nut_over_plate=round(20 + z, 2))
                               for t_, z in deepest.items()}
    if deepest.get(4, 0) < -RN.T4_FLUTE_LISTED or deepest.get(1, 0) < -A.T1_FLUTE:
        bad.append('a bit past its flute')
    if '2b' in progs:
        rep['T4_shank'] = t4_shank(progs['2b'], before_t4, sx, b['t4_flute'])
        if rep['T4_shank']['least_clearance_over_metal_mm'] < NC.T4_SHANK_CLEAR - 0.01:
            bad.append('T4 shank within %.2f of metal' % rep['T4_shank']['least_clearance_over_metal_mm'])
    sh = [s for s in s2.shank if s[0] == 3]
    rep['T3_shank_least_clearance_mm'] = round(min(s[2] for s in sh), 3) if sh else None
    if sh and min(s[2] for s in sh) < 0.05:
        bad.append('T3 shank within 0.05 of metal')
    return rep, bad, dict(s1=s1, s2=s2, s2e=s2e, hi=hi, lo=lo, X=X, Y=Y, metal=metal, D=D, before_free=before_free)


T_DESIGN_CAP = 5.0


def t4_shank(path, top, xf, flute):
    """T4 modelled with its 3.175 shank above the flute: for every T4 feed point deep enough for the shank to reach the
    raw top, the shank's bottom (tip + flute) against the highest metal under its disc, judged on the surface before
    2b (more metal than there ever is during it). The least clearance is how far Z0 may be touched low for 2b."""
    rs = A.R1
    nr = int(math.ceil(rs / PX))
    ii, jj = np.mgrid[-nr:nr + 1, -nr:nr + 1]
    dsk = np.hypot(ii, jj) * PX <= rs
    seen, least, at = set(), 99.0, None
    nx, ny = top.shape
    for tool, mode, pts, raw in A.moves(path):
        if tool != 4 or mode == 0:
            continue
        P = pts[pts[:, 2] < -(flute - 1.0)]
        for x, y, z in P:
            x = xf(x)
            key = (int(round(x / PX)), int(round(y / PX)), round(z, 3))
            if key in seen:
                continue
            seen.add(key)
            i, j = key[0], key[1]
            a0, a1, b0, b1 = max(i - nr, 0), min(i + nr + 1, nx), max(j - nr, 0), min(j + nr + 1, ny)
            sub = top[a0:a1, b0:b1]
            m = dsk[a0 - i + nr:a1 - i + nr, b0 - j + nr:b1 - j + nr]
            if not m.any():
                continue
            c = z + flute - float(sub[m].max())
            if c < least:
                least, at = c, [round(x - xf(0.0), 3), round(float(y), 3), round(float(z), 3)]
    return dict(flute=flute, shank_dia=2 * rs, least_clearance_over_metal_mm=round(least, 3), at_program_xyz=at,
                Z0_may_be_touched_low_by_at_most_mm=round(least, 3),
                note='the zero-offset audit below models T4 as a flat 0.8 with no shank; this check is the shank')


def t4_fine(b):
    """The reviewed rack check's fine T4 simulation (0.005, every gap), on each rack's own program in its own frame (the
    tip channel, then the teeth); and proof that the posted 2b is exactly that path, turned and moved."""
    out, bad = [], []
    T = b['T']
    zr = b['zr_thru']
    posted = open(b['progs']['2b']).read().splitlines() if '2b' in b['progs'] else []
    body = [s for s in posted if re.match(r'G[0123]\b', s)]
    for r in b['racks']:
        g = RN.G()
        g.lines = ['G90 G94', 'G17', 'G21']
        g.tool(1, RN.S_CUT, 'T1')
        RN.tip_channel_op(g, r['plate'], zr)
        g.end_tool()
        g.tool(4, RN.S_T4, 'T4')
        RN.t4_op(g, r['plate'], zr, b['cache'])
        g.end_tool()
        path = os.path.join(SCRATCH, '_rack_%s_local.cnc' % r['side'])
        open(path, 'w').write('\n'.join(g.lines) + '\n')
        res = RC.fine(path, [r['plate']], T)
        g4 = RN.G()
        g4.pos = (None, None, RN.Z_TRAV)
        RN.t4_op(g4, r['plate'], zr, b['cache'])
        mine = [s for s in NC.H.moved_x(NC.explicit_feeds(NC.xf_lines(g4.lines, r['k'], r['t'])), -b['W'])
                if re.match(r'G[0123]\b', s)]
        s = '\n'.join(body)
        same = '\n'.join(mine) in s
        agg = dict(rack=r['name'], gaps=len(res), posted_2b_is_this_path_turned_and_moved=same,
                   width_max_away_from_root_corners=max(q['width_max_away_from_root_corners'] for q in res),
                   steps_over_0p08_away_from_root_corners=sum(q['steps_over_0p08_away_from_root_corners'] for q in res),
                   width_max_in_root_corners=max(q['width_max'] for q in res),
                   load_max_width_x_feed_over_260=max(q['load_max_width_x_feed_over_260'] for q in res),
                   load_max_removal_per_mm_x_feed_over_260=max(q['load_max_removal_per_mm_x_feed_over_260'] for q in res),
                   conventional_fraction_max=max(q['conventional_fraction'] for q in res),
                   axial_depth_max=max(q['axial_depth_max'] for q in res), deepest_Z=min(q['deepest_Z'] for q in res),
                   rapid_in_material=sum(q['rapid_in_material'] for q in res),
                   overcut_max_mm=max(q['overcut_max_mm'] for q in res), left_max_mm=max(q['left_max_mm'] for q in res))
        out.append(agg)
        if not same:
            bad.append('%s: the posted 2b is not the reviewed path' % r['name'])
        if agg['steps_over_0p08_away_from_root_corners'] or agg['load_max_width_x_feed_over_260'] > RN.T4.LIMIT + 1e-9 or \
                agg['load_max_removal_per_mm_x_feed_over_260'] > RN.T4.LIMIT + 1e-9 or agg['conventional_fraction_max'] > 0.05 \
                or agg['axial_depth_max'] > RN.AP_T4 + 1e-6 or agg['rapid_in_material'] or agg['overcut_max_mm'] > 0.012 \
                or agg['left_max_mm'] > 0.012:
            bad.append('%s: T4 outside the rack program\'s limits: %s' % (r['name'], agg))
    return out, bad


def _audit(args):
    paths, W, L, T, off, xf = args
    return A.audit_offset(paths, W, L, T, off, [xf] * len(paths))


def audit(b):
    """alu5's zero-offset audit (a flat W x L blank: more metal than the L, so stricter), every offset and none,
    setup 1 alone and setup 2's files in order."""
    W, L, T = b['W'], b['L'], b['T']
    P = b['progs']
    offs = [(0, 0, 0)] + A.OFFSETS
    jobs = []
    if '1' in P:
        jobs += [(('1',), [P['1']], o, 'S1') for o in offs]
    s2 = [P[k] for k in ('2a', '2b', '2c', '2d', '2e') if k in P]
    jobs += [(('2',), s2, o, 'S2') for o in offs]
    args = [(j[1], W, L, T, j[2], ('S1' if j[3] == 'S1' else 'S2')) for j in jobs]
    with mp.get_context('fork').Pool(min(9, len(args))) as pool:
        res = pool.map(_audit_x, args)
    out, bad = [], []
    holes = []
    for rk in b['racks']:
        for x, y, rr in rk['plate'].holes:
            q = rot(rk['k'], (x, y))
            holes.append((q[0] + rk['t'][0], q[1] + rk['t'][1]))

    def rack_peck(p, off):
        return any(math.dist((p['at'][0] - off[0], p['at'][1] - off[1]), h) < 0.3 for h in holes) and p['tool'] == 1
    for j, r in zip(jobs, res):
        pk = [p for p in r['plunges'] if rack_peck(p, j[2])]
        pl = [p for p in r['plunges'] if p['tool'] not in (2,) and not rack_peck(p, j[2])]
        out.append(dict(setup=j[3], offset=list(j[2]), rapids_into_metal=r['rapids_into_metal'],
                        rapid_worst_mm=r['rapid_worst_mm'], feed_plunges_T1_T3_T4=len(pl),
                        rack_hole_pecks_by_design=len(pk), rack_hole_peck_most_metal_mm=max([p['metal_mm'] for p in pk] or [0]),
                        T2_entry_plunges=len([p for p in r['plunges'] if p['tool'] == 2]),
                        T3_shank_least_mm=r['T3_shank_least_mm'], worst=sorted(pl, key=lambda p: -p['metal_mm'])[:3]))
        if r['rapids_into_metal']:
            bad.append('%s offset %s: %d rapids reach metal' % (j[3], j[2], r['rapids_into_metal']))
        if pl:
            bad.append('%s offset %s: %d feed plunges into metal, worst %.3f %s' % (j[3], j[2], len(pl), max(p['metal_mm'] for p in pl), pl[0]))
        if r['T3_shank_least_mm'] is not None and r['T3_shank_least_mm'] < 0:
            bad.append('%s offset %s: T3 shank into metal' % (j[3], j[2]))
    return out, bad


def _audit_x(a):
    paths, W, L, T, off, which = a
    xf = (lambda x: W - x) if which == 'S1' else (lambda x: x + W)
    return A.audit_offset(paths, W, L, T, off, [xf] * len(paths))


# ---------------------------------------------------------------- pictures ----------------------------------------
def _font(n):
    from PIL import ImageFont
    return ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', n)


def sheet(b, arrays, setup, fn):
    from PIL import Image, ImageDraw
    W, L, NX, NY, T = b['W'], b['L'], b['NX'], b['NY'], b['T']
    s = 7.0
    ox, oy = 50, 90
    img = Image.new('RGB', (int(2 * W * s) + 170, int(L * s) + 190), 'white')
    d = ImageDraw.Draw(img)
    # the plate as it sits: setup 2 as laid out; setup 1 mirrored (X = W - u)
    mx = (lambda u: u) if setup == 2 else (lambda u: W - u)
    P = lambda u, y, ox=ox: (ox + mx(u) * s, oy + (L - y) * s)
    poly = [(NX, 0), (W, 0), (W, L), (0, L), (0, NY), (NX, NY)]
    d.polygon([P(*q) for q in poly], fill=(228, 230, 234), outline=(30, 30, 30))
    if setup == 2:
        for z in b['zones']:
            u0, y0, u1, y1 = z['rect']
            u0, u1 = max(u0, 0), min(u1, W)
            y0, y1 = max(y0, 0), min(y1, L)
            a, c = P(u0, y1), P(u1, y0)
            d.rectangle([min(a[0], c[0]), a[1], max(a[0], c[0]), c[1]], fill=(200, 210, 230) if z['kind'] == 'leaf' else (180, 192, 222))
        d.polygon([P(*q) for q in poly], outline=(30, 30, 30))
    for p in b['alu']:
        pts = p['outline_pts'][::3]
        cut_here = setup == 2 or p['kind'] == 'cap'
        d.polygon([P(*q) for q in pts], fill=(150, 165, 195) if cut_here else (225, 228, 235), outline=(20, 20, 60))
        c = P(*p['centre'])
        d.text((c[0] - 25, c[1] - 6), p['name'], fill=(0, 0, 110), font=_font(12))
        if setup == 1 and p['kind'] == 'cap':
            for n in p['nuts']:
                cc = p['f2'](n['c'])
                h = n['half']
                a_, b_ = P(cc[0] - h, cc[1] + h), P(cc[0] + h, cc[1] - h)
                d.rectangle([min(a_[0], b_[0]), a_[1], max(a_[0], b_[0]), b_[1]], fill=(90, 100, 130))
    for r in b['racks']:
        pl = r['plate']
        pts = np.array([rot(r['k'], q) for q in pl.outline[::4]]) + r['t']
        d.polygon([P(*q) for q in pts], fill=(150, 195, 165) if setup == 2 else (225, 230, 225), outline=(20, 70, 30))
        c = P(*pts.mean(0))
        d.text((c[0] - 22, c[1] - 6), r['name'], fill=(0, 80, 0), font=_font(12))
    for c in b['spots']:
        r_ = c['rect']
        a, cc = P(r_[0], r_[3]), P(r_[2], r_[1])
        d.rectangle([min(a[0], cc[0]), a[1], max(a[0], cc[0]), cc[1]], fill=(250, 190, 150), outline=(190, 80, 20), width=2)
    zx = P(W, 0)
    d.ellipse([zx[0] - 6, zx[1] - 6, zx[0] + 6, zx[1] + 6], fill=(210, 0, 0))
    d.text((zx[0] - 30, zx[1] + 8), 'XY0', fill=(210, 0, 0), font=_font(14))
    d.text((ox, oy - 22), 'SETUP %d: %s' % (setup, 'the cap underside up, only the cap is cut; long straight face (X0) on the LEFT' if setup == 1
                                            else 'the top up; long straight face (X0) on the RIGHT, every X negative'),
           fill=(0, 0, 0), font=_font(15))
    d.text((ox, 12), 'Plate as read: %.0f x %.0f x %.2f, notch %.0f x %.0f (%s). Grey: plate. Blue/green: parts. Pale blue: '
           'facing zones.' % (W, L, T, NX, NY, 'front right' if setup == 1 else 'front left'), fill=(0, 0, 0), font=_font(13))
    d.text((ox, 30), 'Orange: the only clamp spots (toes %.0f in, at most %.0f tall over the plate). Red: XY0, Z0 on the top as it lies.'
           % (NS.CLAMP_DEP, NC.CLAMP_TOP), fill=(0, 0, 0), font=_font(13))
    d.text((ox, 48), 'Measure the real plate against these numbers before cutting: notch edges kept %.1f clear, outer edges %.1f.'
           % (NS.EDGE_NOTCH, NS.EDGE_OUT), fill=(0, 0, 0), font=_font(13))
    # the simulation
    ox2 = int(W * s) + 110
    if setup == 2:
        a = arrays['hi'] - T
        lab = 'simulated, setup 2 done: dark = deep / through'
        lo_, hi_ = -T - 0.2, 0.0
    else:
        a = -arrays['lo']
        lab = 'simulated setup 1 (as it sits): dark = deep'
        lo_, hi_ = -3.0, 0.0
    g = np.clip((a - lo_) / (hi_ - lo_), 0, 1)
    rgb = np.stack([40 + 200 * g, 60 + 180 * g, 90 + 150 * g], -1)
    rgb[~arrays['metal']] = (255, 255, 255)
    im = np.transpose(rgb, (1, 0, 2))[::-1]
    if setup == 1:
        im = im[:, ::-1]
    im = Image.fromarray(im.astype(np.uint8)).resize((int(W * s), int(L * s)))
    img.paste(im, (ox2, oy))
    d.text((ox2, oy - 22), lab, fill=(0, 0, 0), font=_font(15))
    img.save(fn)
    return fn


def run(b):
    rep, bad, arrays = check(b)
    fine, fb = t4_fine(b) if b['racks'] else ([], [])
    aud, ab = audit(b)
    rep['T4_fine'] = fine
    rep['zero_offset_audit'] = aud
    bad += fb + ab
    pics = [sheet(b, arrays, 1, os.path.join(HERE, 'sheet_setup1.png')), sheet(b, arrays, 2, os.path.join(HERE, 'sheet_setup2.png'))]
    out = dict(programs={k: os.path.relpath(v, NS.GIZMO) for k, v in b['progs'].items()},
               time_min={k: dict(moves=t[0], tool_loads=t[1]) for k, t in b['times'].items()},
               checks=rep, problems=bad, pictures=[os.path.relpath(p, NS.GIZMO) for p in pics])
    json.dump(out, open(os.path.join(HERE, 'check.json'), 'w'), indent=1, default=float)
    return out


def main():
    lay = json.load(open(os.path.join(HERE, 'layout.json')))
    b = NC.build(lay)
    out = run(b)
    print(json.dumps(dict(times=out['time_min'], problems=out['problems']), indent=1))
    sys.exit(1 if out['problems'] else 0)


if __name__ == '__main__':
    main()
