import json, math, sys
import numpy as np
from matplotlib.path import Path
from scipy.ndimage import label, binary_erosion, binary_dilation, distance_transform_edt
sys.path.insert(0, '.')
import gsim

PROG = '../nc/strap_cross_v2_strip60_T3_T1.cnc'
W0, L0 = 60.0, 87.0
OX, OY = 30.0, 42.0          # part origin on the strip, to be verified from the holes
PP = json.load(open('part_poly.json'))
CLAMPS = lambda W, L: [('back-left', 0, 9, 62.75, L), ('back-right', W - 9, W, 62.75, L), ('front', 0, W, 0, 12)]


def part_masks(sim, dx, dy, level='1.0'):
    lv = [k for k in PP['levels'] if abs(float(k) - (-1.95)) < 0.01][0]
    Xg, Yg = np.meshgrid(sim.xs, sim.ys, indexing='ij')
    P = np.c_[Xg.ravel(), Yg.ravel()]
    outer = None; inners = []
    for p in PP['levels'][lv]:
        pts = np.array(p['pts']) + (OX + dx, OY + dy)
        m = Path(pts).contains_points(P).reshape(Xg.shape)
        if p['kind'] == 'outer': outer = m
        else: inners.append((m, pts))
    part = outer.copy()
    for m, _ in inners: part &= ~m
    return Xg, Yg, outer, inners, part


def pieces(sim, T=2.0, weak=0.0):
    metal = sim.surf > -T + 0.02
    if weak > 0:
        k = int(round(weak / 2 / sim.px))
        er = binary_erosion(metal, iterations=k)
        lab, n = label(er)
        return lab, n, metal
    lab, n = label(metal)
    return lab, n, metal


def summarize(sim, W, L, dx, dy, T=2.0, tag=''):
    Xg, Yg, outer, inners, part = part_masks(sim, dx, dy)
    core = binary_erosion(part, iterations=2)
    res = {}
    # countersink zones
    holes = [(8.75 + dx, 23.5 + dy), (51.25 + dx, 23.5 + dy)]
    cs = np.zeros_like(part)
    for hx, hy in holes:
        cs |= np.hypot(Xg - hx, Yg - hy) < 3.25 + 0.15
    res['overcut_outside_csk'] = round(float(-sim.surf[core & ~cs].min()), 3)
    # countersink profile
    errs = []
    for hx, hy in holes:
        r = np.hypot(Xg - hx, Yg - hy)
        ring = (r > 1.8) & (r < 3.1)
        exp = -(3.25 - r[ring])
        errs.append(float(np.abs(sim.surf[ring] - exp).max()))
        rim = r[(sim.surf < -0.01) & (r < 4.5)].max() * 2
        res.setdefault('csk_rim_dia', []).append(round(float(rim), 3))
        # land: depth at r 1.75 must be 1.55 from top -> straight 0.45
    res['csk_max_profile_err'] = round(max(errs), 3)
    # through: slots/holes eroded, ring outside outline
    thr = np.ones_like(part, bool) & False
    for m, _ in inners:
        thr |= binary_erosion(m, iterations=3)
    d_out = distance_transform_edt(~outer) * sim.px
    ring = (~outer) & (d_out > 0.2) & (d_out < 3.0)
    res['inner_through'] = bool((sim.surf[thr] <= -T).all())
    res['inner_through_each'] = [ (round(float(np.array(pts)[:,0].mean()),2), round(float(np.array(pts)[:,1].mean()),2), round(float(-sim.surf[binary_erosion(m, iterations=3)].max()),3)) for m, pts in inners]
    res['ring_min_depth'] = round(float(-sim.surf[ring].max()), 3)
    lab, n, metal = pieces(sim, T)
    pid = np.bincount(lab[core & (lab > 0)]).argmax()
    zones = [(nm, (Xg >= a) & (Xg <= b) & (Yg >= c) & (Yg <= d)) for nm, a, b, c, d in CLAMPS(W, L)]
    pcs = []
    for k in range(1, n + 1):
        m = lab == k
        a = float(m.sum() * sim.px ** 2)
        pcs.append(dict(area=round(a, 2), centre=[round(float(Xg[m].mean()), 1), round(float(Yg[m].mean()), 1)],
                        bbox=[round(float(Xg[m].min()), 2), round(float(Xg[m].max()), 2), round(float(Yg[m].min()), 2), round(float(Yg[m].max()), 2)],
                        part=bool(k == pid), clamps=[nm for nm, z in zones if (m & z).any()]))
    pcs.sort(key=lambda p: -p['area'])
    res['pieces'] = pcs
    res['loose'] = [p for p in pcs if not p['part'] and not p['clamps']]
    # part free: does the part label touch any clamp zone or contain cells outside outer dilated?
    res['part_free'] = bool(not (lab == pid)[~binary_dilation(outer, iterations=4)].any())
    touched = sim.surf < -0.002
    dist = distance_transform_edt(~touched) * sim.px
    res['clamp_gap'] = {nm: round(float(dist[z].min()), 2) for nm, z in zones}
    # weak links: pieces when links thinner than 0.3 are taken as broken
    labw, nw, _ = pieces(sim, T, weak=0.3)
    res['pieces_if_links_under_0.3_break'] = int(nw)
    # thinnest residual metal at the long edges, Y 10-40
    for side, col in (('left', slice(0, 40)), ('right', slice(-40, None))):
        sub = metal[col, :]
        ysel = (sim.ys > 10) & (sim.ys < 40)
        res['edge_' + side] = None
    return res


def edge_profile(sim, W, T=2.0):
    """per Y row in 10..40: metal (full-depth, not through) cells from each long edge until the first through cell."""
    metal = sim.surf > -T + 0.02
    out = {}
    for side in ('left', 'right'):
        rows = []
        for j, y in enumerate(sim.ys):
            if not (12 < y < 36): continue
            col = metal[:, j] if side == 'left' else metal[::-1, j]
            thr = np.nonzero(~col)[0]
            first = thr[0] if thr.size else len(col)
            rows.append((round(float(y), 3), round(first * sim.px, 3)))
        out[side] = rows
    return out
