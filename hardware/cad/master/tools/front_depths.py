"""Depth maps, cutter reach and thin places for milling eye_front (PROPOSAL) in oak on the Z1.

    ~/.local/share/crown-gaze-venv/bin/python -I software/utilities/front_depths.py [out.json]
    ~/.local/share/crown-cad/bin/python -I software/utilities/front_depths.py --step

Reads ref/eye_front_one_piece.mesh.json and the tool table in ~/.claude/skills/opencamlib-cam/carvera-z1/Carvera Z1.json, prints a
report, writes front-depth-front.png and front-depth-back.png beside ../README.md, and the
numbers as JSON (to the path given, else front_depths.json in the system temp folder),
and the maps beside it as <name>_maps.npz. Takes about 80 s.

--step measures, on step/eye_front_proposal.step instead of the mesh, the few figures the
0.1 mm raster gets wrong (volume, flat areas, hole and counterbore sizes, the ring's lowest
point, the plate's rim under the star, the 8.45 slots), into <name>_step.json. About 2 min.

Frame: the eye's native one, x up the module, y across (+y the wearer's right), z out of the
face, split face z = 0. Why the plan and the numbers are what they are: ../docs/front-milling.md.
"""
import json
import os
import sys
import tempfile

import numpy as np
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MESH = os.path.join(HERE, 'ref', 'eye_front_one_piece.mesh.json')
STEP = os.path.join(HERE, 'step', 'eye_front_proposal.step')
# The Z1 machine setup is not project data: it lives in the opencamlib-cam skill.
LIBRARY = os.path.expanduser(
    '~/.claude/skills/opencamlib-cam/carvera-z1/Carvera Z1.json')
OUT_JSON = (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != '--step'
            else os.path.join(tempfile.gettempdir(), 'front_depths.json'))
RES = 0.1
PAD = 7.0

# --- the plan's levels (docs/front-milling.md, "The plan") ---------------------------------
TOP = 19.5            # the plate's face
SPLIT = 13.5          # outside the part, the back clears up to the plate's underside ...
OVERLAP = 0.3         # ... and the front comes down this far past it, and past each knife edge
OPEN_CAP = 16.5       # the back clears the eye's opening to 1.0 over the rim's underside, never higher than this
STICK_OUT = 20.0      # every bit, fixed
COLLET_CLEAR = 2.0    # least gap under the collet, as nc_check.py has it
BACK_FACE = 19.8      # setup 1 faces the back to this height above the bed
EDGE_SKIP = 0.3       # cells this close to the outline sit on facetted walls: left out of the extremes
BLOCK_W = 89.9        # the oak Kai has, across y
WALL_MIN = 1.5        # thinner than this in oak is reported
FLOOR_MIN = 1.5


def load_mesh():
    d = json.load(open(MESH))['front (proposal, wood)']
    return np.array(d['xyz'], float).reshape(-1, 3), np.array(d['idx'], int).reshape(-1, 3)


def columns(xyz, idx):
    """Lowest and highest z in every column, and how many distinct surfaces it crosses."""
    lo, hi = xyz.min(0), xyz.max(0)
    x0, y0 = np.floor((lo[:2] - PAD) / RES) * RES
    xs = np.arange(x0, hi[0] + PAD, RES)
    ys = np.arange(y0, hi[1] + PAD, RES)
    nx = len(xs)
    cells, zs = [], []
    for a, b, c in xyz[idx]:
        tl = np.minimum(np.minimum(a, b), c)
        th = np.maximum(np.maximum(a, b), c)
        i0, i1 = int(np.ceil((tl[0] - x0) / RES)), int(np.floor((th[0] - x0) / RES))
        j0, j1 = int(np.ceil((tl[1] - y0) / RES)), int(np.floor((th[1] - y0) / RES))
        dd = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if i1 < i0 or j1 < j0 or abs(dd) < 1e-12:
            continue
        I, J = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1))
        X, Y = x0 + I * RES, y0 + J * RES
        w0 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / dd
        w1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / dd
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9)
        cells.append((J * nx + I)[m])
        zs.append((w0 * a[2] + w1 * b[2] + w2 * c[2])[m])
    cells, zs = np.concatenate(cells), np.concatenate(zs)
    o = np.lexsort((zs, cells))
    cells, zs = cells[o], zs[o]
    keep = np.ones(len(cells), bool)
    keep[1:] = (cells[1:] != cells[:-1]) | (zs[1:] - zs[:-1] > 1e-3)
    cells, zs = cells[keep], zs[keep]
    shape = (len(ys), len(xs))
    n = np.bincount(cells, minlength=shape[0] * shape[1]).reshape(shape)
    zmax = np.full(shape[0] * shape[1], -1e9)
    zmin = np.full(shape[0] * shape[1], 1e9)
    np.maximum.at(zmax, cells, zs)
    np.minimum.at(zmin, cells, zs)
    return xs, ys, n, zmax.reshape(shape), zmin.reshape(shape)


def tools():
    lib = json.load(open(LIBRARY))['data']
    out = {}
    for t in lib:
        g = t['geometry']
        out[int(t['post-process']['number'])] = dict(
            type=t['type'], d=g['DC'], flute=g['LCF'], shank=g['SFDM'], name=t['description'])
    return out


def disc(r):
    k = int(np.ceil(r / RES))
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1] * RES
    return np.hypot(xx, yy)


def reach(H, d, flute, shank):
    """Surface a flat cutter of diameter d leaves on heightfield H (material below H), with a
    plain shank of diameter `shank` from `flute` above the tip. Returns (surface, tip height)."""
    rc, rs = d / 2, max(shank, d) / 2
    tip = nd.grey_dilation(H, footprint=disc(rc) <= rc + 1e-9)
    if rs > rc + 1e-9:
        tip = np.maximum(tip, nd.grey_dilation(H, footprint=disc(rs) <= rs + 1e-9) - flute)
    return nd.grey_erosion(tip, footprint=disc(rc) <= rc + 1e-9), tip


def reach_ball(H, t):
    """As reach(), for T14: an R0.5 ball on a cone of 4.15 deg a side, shank above the flute."""
    R0, a = 0.5, np.radians(4.15)
    rs = t['shank'] / 2
    rho = disc(rs)
    rt = R0 * np.cos(a)
    h = np.where(rho <= rt, R0 - np.sqrt(np.maximum(R0 ** 2 - rho ** 2, 0)),
                 R0 * (1 - np.sin(a)) + (rho - rt) / np.tan(a))
    fp = rho <= rs + 1e-9
    tip = nd.grey_dilation(H, footprint=fp, structure=np.where(fp, -h, 0.0))
    return nd.grey_erosion(tip, footprint=fp, structure=np.where(fp, -h, 0.0))


def components(mask, value=None, min_area=0.05, extra=None):
    lab, k = nd.label(mask, structure=np.ones((3, 3)))
    out = []
    for i in range(1, k + 1):
        m = lab == i
        a = m.sum() * RES * RES
        if a < min_area:
            continue
        J, I = np.nonzero(m)
        c = dict(area=round(a, 2), x=round(float(XS[I].mean()), 1), y=round(float(YS[J].mean()), 1),
                 xr=[round(float(XS[I].min()), 1), round(float(XS[I].max()), 1)],
                 yr=[round(float(YS[J].min()), 1), round(float(YS[J].max()), 1)])
        if value is not None:
            c['max'] = round(float(value[m].max()), 2)
            c['min'] = round(float(value[m].min()), 2)
        for k_, f in (extra or {}).items():
            c[k_] = ([round(float(f[m].min()), 2), round(float(f[m].max()), 2)] if k_ == 'z' else
                     round(float(f[m].min()), 2) if k_ == 'zlo' else round(float(f[m].max()), 2))
        out.append(c)
    return sorted(out, key=lambda c: -c['area'])


def runs_along(mask, axis):
    """Length of the solid run through each cell along one axis, in mm."""
    m = mask if axis == 1 else mask.T
    out = np.zeros(m.shape)
    for j in range(m.shape[0]):
        row = m[j]
        if not row.any():
            continue
        d = np.diff(np.concatenate(([0], row.astype(int), [0])))
        st, en = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        for a, b in zip(st, en):
            out[j, a:b] = (b - a) * RES
    return out if axis == 1 else out.T


def main():
    global XS, YS
    xyz, idx = load_mesh()
    XS, YS, n, zmax, zmin = columns(xyz, idx)
    solid = n >= 2
    zmax = np.where(solid, zmax, np.nan)
    zmin = np.where(solid, zmin, np.nan)
    T = tools()
    R = {}
    R['part'] = dict(x=[float(xyz[:, 0].min()), float(xyz[:, 0].max())],
                     y=[float(xyz[:, 1].min()), float(xyz[:, 1].max())],
                     z=[float(xyz[:, 2].min()), float(xyz[:, 2].max())],
                     volume_cm3=round(float(np.nansum(zmax - zmin)) * RES * RES / 1000, 2),
                     cells_odd=int((n % 2 == 1).sum()), cells_4plus=int((n >= 4).sum()))

    # empty regions: outside, the opening, the six holes
    lab, k = nd.label(~solid)
    outside = lab == lab[0, 0]
    sizes = nd.sum(np.ones_like(lab), lab, range(1, k + 1))
    big = [i + 1 for i in np.argsort(-sizes)[:2]]
    opening = (lab == [b for b in big if b != lab[0, 0]][0])
    holes = ~solid & ~outside & ~opening
    interior = solid & (nd.distance_transform_edt(~outside) * RES > EDGE_SKIP)
    hole_list = []
    for c in components(holes):
        r = np.hypot(XS[None, :] - c['x'], YS[:, None] - c['y'])
        near = solid & (r < 4.0)
        cb = near & (zmax < TOP - 0.05) & (np.abs(zmax - np.nanmin(np.where(near, zmax, np.nan))) < 0.05)
        cb_d = 2 * np.sqrt((cb.sum() * RES * RES + c['area']) / np.pi)
        floor = float(np.nanmin(np.where(near, zmax, np.nan)))
        around = solid & (r > cb_d / 2 + 0.3) & (r < cb_d / 2 + 1.0)
        hole_list.append(dict(x=c['x'], y=c['y'], d=round(2 * np.sqrt(c['area'] / np.pi), 2),
                              cb_d=round(cb_d, 2), cb_floor=round(floor, 2),
                              face=round(float(np.nanmedian(np.where(around, zmax, np.nan))), 2)))
    R['holes'] = hole_list

    # the knife edge of the opening: thickness at its rim, and how fast it grows
    rim = solid & nd.binary_dilation(opening, iterations=1)
    thick = zmax - zmin
    R['opening'] = dict(area_mm2=round(float(opening.sum()) * RES * RES, 1),
                        x=[round(float(XS[np.nonzero(opening)[1]].min()), 2), round(float(XS[np.nonzero(opening)[1]].max()), 2)],
                        y=[round(float(YS[np.nonzero(opening)[0]].min()), 2), round(float(YS[np.nonzero(opening)[0]].max()), 2)],
                        rim_thick_median=round(float(np.median(thick[rim])), 2),
                        rim_thick_min=round(float(thick[rim].min()), 2),
                        rim_thick_max=round(float(thick[rim].max()), 2),
                        rim_zmin_range=[round(float(zmin[rim].min()), 2), round(float(zmin[rim].max()), 2)])
    dist_open = nd.distance_transform_edt(~opening) * RES
    prof = []
    for d0 in (0.1, 0.3, 0.5, 1.0, 1.5, 2.0):
        band = solid & (np.abs(dist_open - d0) < 0.06)
        prof.append(dict(at=d0, thick_min=round(float(thick[band].min()), 2), thick_median=round(float(np.median(thick[band])), 2),
                         slope_back=None))
    # back chamfer slope near the rim: dz/dr of zmin
    for p, d0 in zip(prof, (0.1, 0.3, 0.5, 1.0, 1.5, 2.0)):
        a = solid & (np.abs(dist_open - d0) < 0.06)
        b = solid & (np.abs(dist_open - (d0 + 0.2)) < 0.06)
        p['slope_back'] = round(float((np.median(zmin[a]) - np.median(zmin[b])) / 0.2), 2)
    R['opening']['profile'] = prof

    # targets: what each side must cut to (see the doc for the split)
    _, (ji, ii) = nd.distance_transform_edt(~solid, return_indices=True)
    near_zmin, near_zmax = zmin[ji, ii], zmax[ji, ii]
    back_t = np.where(solid, zmin, np.nan)
    back_t = np.where(outside, SPLIT, back_t)
    back_t = np.where(opening, np.minimum(near_zmin + 1.0, OPEN_CAP), back_t)   # over the rim, below the collet limit
    back_t = np.where(holes, 0.0, back_t)                     # holes: see hole_list
    front_t = np.where(solid, zmax, np.nan)
    front_t = np.where(outside, SPLIT - OVERLAP, front_t)
    front_t = np.where(opening, np.minimum(near_zmin + 1.0, OPEN_CAP) - OVERLAP, front_t)
    front_t = np.where(holes, near_zmax, front_t)
    zt = np.where(interior, zmax, np.nan)
    zb = np.where(interior, zmin, np.nan)
    ft = np.where(solid & ~interior, np.nan, front_t)
    R['depth'] = dict(
        front_part_max=round(float(TOP - np.nanmin(zt)), 2),
        front_part_max_at=[round(float(XS[np.nanargmin(zt) % len(XS)]), 1), round(float(YS[np.nanargmin(zt) // len(XS)]), 1)],
        front_part_max_with_edge_cells=round(float(TOP - np.nanmin(zmax)), 2),
        front_cut_max=round(float(TOP - np.nanmin(ft)), 2),
        back_part_max=round(float(np.nanmax(zb)), 2),
        back_part_max_at=[round(float(XS[np.nanargmax(zb) % len(XS)]), 1), round(float(YS[np.nanargmax(zb) // len(XS)]), 1)],
        back_cut_max=round(float(np.nanmax(back_t)), 2),
        back_cavity_max=round(float(np.nanmax(np.where(interior & (dist_open > 3.0), zmin, np.nan))), 2),
        collet_limit=STICK_OUT - COLLET_CLEAR,
    )
    # thickest stock the collet rule allows: as planned (all extra facing off the back), and with
    # the back's facing capped so the opening's clearing fits and the rest taken off the front
    lim = STICK_OUT - COLLET_CLEAR
    R['depth']['stock_max_as_planned'] = round(BACK_FACE - R['depth']['back_cut_max'] + lim, 2)
    R['depth']['back_facing_max'] = round(lim - R['depth']['back_cut_max'], 2)
    b_hi = TOP - R['depth']['front_part_max'] + lim                  # setup 2: back face height the front allows
    R['depth']['stock_max_split'] = round(b_hi + R['depth']['back_facing_max'], 2)
    for k_, v in (('back_area_z0_cm2', solid & (zmin < 0.01)), ('back_area_rebate_cm2', solid & (np.abs(zmin - 1.15) < 0.02)),
                  ('front_area_face_cm2', solid & (zmax > TOP - 0.01))):
        R['depth'][k_] = round(float(v.sum()) * RES * RES / 100, 2)

    # cutter reach from each side
    R['reach'] = {}
    left = {}
    air_front = np.where(outside | opening, -50.0, front_t)   # the back has already cleared below these
    for side, H in (('front', air_front), ('back', -back_t)):
        Hf = np.where(np.isnan(H), -50.0, H)
        need = front_t if side == 'front' else -back_t
        R['reach'][side] = {}
        for t in (1, 15, 10, 9, 8, 7, 5, 4, 14):
            if t == 14:
                surf = reach_ball(Hf, T[t])
            else:
                surf, _ = reach(Hf, T[t]['d'], T[t]['flute'], T[t]['shank'])
            res = surf - Hf
            left[(side, t)] = np.where(solid, res, 0.0)
            m = solid & (res > 0.05)
            R['reach'][side][t] = dict(volume_mm3=round(float(res[m].sum()) * RES * RES, 2),
                                       area_mm2=round(float(m.sum()) * RES * RES, 2),
                                       no_breakthrough_mm2=round(float(((outside | opening) & (surf - need > OVERLAP)
                                                                  & (nd.distance_transform_edt(~solid) * RES < 3.0)).sum()) * RES * RES, 2))
        # what T1 leaves on the part, and what each smaller cutter still leaves there
        m1 = left[(side, 1)] > 0.05
        zf = -Hf if side == 'back' else Hf
        extra = {'z': zf}
        extra.update({'T%d' % t: left[(side, t)] for t in (15, 10, 9, 8, 7, 5, 4, 14)})
        parts = components(m1, left[(side, 1)], min_area=0.3, extra=extra)
        R['reach'][side]['t1_parts'] = parts[:30]
        best = np.min([left[(side, t)] for t in (1, 15, 10, 9, 8, 7, 5, 4, 14)], axis=0)
        left[(side, 'best')] = best
        R['reach'][side]['no_tool'] = components(best > 0.1, best, min_area=0.3, extra={'z': zf})[:20]

    # floors: column thickness under 1.5
    R['floors'] = components(solid & (thick < FLOOR_MIN) & ~nd.binary_dilation(opening, iterations=int(2.5 / RES)), thick, 0.2)
    R['near_opening_thin'] = components(solid & (thick < FLOOR_MIN) & nd.binary_dilation(opening, iterations=int(2.5 / RES)), thick, 0.2)

    # pocket floors: wood under each stone pocket
    R['pocket_floors'] = []
    for name, z in (('star', 15.93), ('green moon', 16.82), ('white moon', 17.47)):
        m = solid & (np.abs(zmax - z) < 0.02)
        lab2, k2 = nd.label(m)
        big2 = np.argmax(nd.sum(m, lab2, range(1, k2 + 1))) + 1
        m = lab2 == big2
        R['pocket_floors'].append(dict(stone=name, floor_z=z, wood_min=round(float(thick[m].min()), 2),
                                       wood_median=round(float(np.median(thick[m])), 2), area_mm2=round(float(m.sum()) * RES * RES, 1)))

    # walls under 1.5 mm in horizontal slices, and short grain (grain along x)
    thin_min = np.full(solid.shape, np.inf)
    thin_zlo = np.full(solid.shape, np.inf)
    thin_zhi = np.full(solid.shape, -np.inf)
    xrun_max = np.zeros(solid.shape)
    yrun_at = np.zeros(solid.shape)
    k_open = disc(WALL_MIN / 2) <= WALL_MIN / 2 + 1e-9
    for z in np.arange(0.125, TOP, 0.25):
        sl = solid & (zmin <= z) & (zmax >= z)
        if not sl.any():
            continue
        thin = sl & ~nd.binary_opening(sl, structure=k_open)
        dt = nd.distance_transform_edt(sl) * RES
        ridge = thin & (dt >= nd.maximum_filter(dt, size=3) - 1e-9)
        w = np.where(ridge, 2 * dt, np.inf)
        wt = np.where(thin, nd.minimum_filter(w, size=9), np.inf)
        thin_min = np.minimum(thin_min, wt)
        hit = np.isfinite(wt)
        thin_zlo = np.where(hit, np.minimum(thin_zlo, z), thin_zlo)
        thin_zhi = np.where(hit, np.maximum(thin_zhi, z), thin_zhi)
        xr, yr = runs_along(sl, 1), runs_along(sl, 0)
        upd = sl & (xr > xrun_max)
        xrun_max = np.where(upd, xr, xrun_max)
        yrun_at = np.where(upd, yr, yrun_at)
    thinm = np.isfinite(thin_min)
    left[('thin', 'map')] = thinm
    R['walls'] = components(thinm, np.where(thinm, thin_min, 0), 1.0,
                            extra={'zlo': np.where(thinm, thin_zlo, 99), 'zhi': np.where(thinm, thin_zhi, -99)})
    for w_ in R['walls']:
        w_['z'] = [w_.pop('zlo'), w_.pop('zhi')]
    short = solid & (xrun_max < 8.0) & (yrun_at > 2 * xrun_max) & ~nd.binary_dilation(holes, iterations=int(2.0 / RES))
    R['short_grain'] = components(short, np.where(short, xrun_max, 0), 3.0)

    # the ring: radial width at the bottom and sides
    ring = {}
    for ang in (180, 210, 240, 270):
        a = np.radians(ang)
        rr = np.arange(20, 40, RES)
        ii_ = np.clip(np.round((rr * np.cos(a) - XS[0]) / RES).astype(int), 0, len(XS) - 1)
        jj_ = np.clip(np.round((rr * np.sin(a) - YS[0]) / RES).astype(int), 0, len(YS) - 1)
        on = solid[jj_, ii_]
        ring[ang] = round(float(on.sum()) * RES, 2)
    R['ring_width_radial'] = ring

    # the block: margins in the oak Kai has, and where the T1 slot round the plate leaves the block
    half = np.where(solid.any(0), np.max(np.where(solid, np.abs(YS[:, None]), 0), axis=0), 0)
    D1 = T[1]['d']
    def span(m):
        return [round(float(XS[m].min()), 1), round(float(XS[m].max()), 1)] if m.any() else None
    R['block'] = dict(width=BLOCK_W, part_width=round(float(2 * half.max()), 2),
                      margin_y=round(float(BLOCK_W / 2 - half.max()), 2),
                      slot_leaves_block_x=span(half > BLOCK_W / 2 - D1),
                      gap_under_5_x=span(half > BLOCK_W / 2 - 5.0))
    # the outer wall: where it rises above the split, so it is cut partly from each side
    edge = solid & nd.binary_dilation(outside, iterations=1)
    up = edge & (zmax > SPLIT)
    R['outline'] = dict(edge_above_split_x=span(up.any(0) & (XS < 23.5)),
                        edge_zmax_range=[round(float(np.nanmin(np.where(edge, zmax, np.nan))), 2), round(float(np.nanmax(np.where(edge, zmax, np.nan))), 2)])
    # the ring's face: how steep (for the 3D finish)
    ringf = interior & (XS[None, :] < 23.5) & (zmax < TOP - 0.05) & ~nd.binary_dilation(holes, iterations=int(2.0 / RES))
    gy, gx = np.gradient(np.where(solid, zmax, np.nan), RES)
    gm = np.hypot(gx, gy)
    ok = ringf & np.isfinite(gm) & (gm < 2.0)
    R['ring_face'] = dict(area_mm2=round(float(ringf.sum()) * RES * RES, 0),
                          slope_median_deg=round(float(np.degrees(np.arctan(np.median(gm[ok])))), 1),
                          slope_p95_deg=round(float(np.degrees(np.arctan(np.percentile(gm[ok], 95)))), 1),
                          z=[round(float(zmax[ringf].min()), 2), round(float(zmax[ringf].max()), 2)])
    # the register rebate: its width and the wood over it
    reb = solid & (np.abs(zmin - 1.15) < 0.02)
    dt_reb = nd.distance_transform_edt(reb) * RES
    R['rebate'] = dict(area_mm2=round(float(reb.sum()) * RES * RES, 1), depth=1.15,
                       wood_over_min=round(float((zmax - zmin)[reb].min()), 2),
                       wood_over_median=round(float(np.median((zmax - zmin)[reb])), 2),
                       width_max=round(float(2 * dt_reb.max()), 2))

    # removal volumes per side, for the time estimate (over the part's box plus PAD)
    inbox = np.ones(solid.shape, bool)
    R['removal_cm3'] = dict(
        back_to_targets=round(float(np.nansum(np.where(outside & (nd.distance_transform_edt(outside) * RES < 5.0), back_t, 0))
                                    + np.nansum(np.where(solid | opening, back_t, 0))) * RES * RES / 1000, 2),
        front_to_targets=round(float(np.nansum(np.where(outside & (nd.distance_transform_edt(outside) * RES < 5.0), TOP - front_t, 0))
                                     + np.nansum(np.where(solid | opening, TOP - front_t, 0))) * RES * RES / 1000, 2),
        ring_face_area_mm2=round(float((solid & (zmax < TOP - 0.05) & (zmax > 3.0) & (YS[:, None] ** 2 + XS[None, :] ** 2 < 36 ** 2)
                                         & (XS[None, :] < 23)).sum()) * RES * RES, 0),
        chamfer_area_mm2=round(float((solid & (dist_open < 2.0) & (zmin > 0.05)).sum()) * RES * RES, 0),
    )

    json.dump(R, open(OUT_JSON, 'w'), indent=1, default=float)
    print(json.dumps(R, indent=1, default=float))
    np.savez_compressed(os.path.splitext(OUT_JSON)[0] + '_maps.npz', xs=XS, ys=YS, zmax=zmax, zmin=zmin, solid=solid,
                        outside=outside, opening=opening, holes=holes, front_t=front_t, back_t=back_t,
                        **{'%s_%s' % k: v for k, v in left.items()})
    pictures(zmax, zmin, solid, outside, opening, holes, front_t, back_t, left, R)


def pictures(zmax, zmin, solid, outside, opening, holes, front_t, back_t, left, R):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    ext = [YS[0] - RES / 2, YS[-1] + RES / 2, XS[0] - RES / 2, XS[-1] + RES / 2]
    for side in ('front', 'back'):
        fig, ax = plt.subplots(figsize=(9.5, 10.5))
        if side == 'front':
            D = np.where(solid, TOP - zmax, np.nan)
            Dc = np.where(outside | opening, TOP - front_t, np.nan)
            title = 'eye_front from the FRONT: depth below the plate face (z 19.5), mm\nseen from the front, wearer\'s right on the left'
        else:
            D = np.where(solid, zmin, np.nan)
            Dc = np.where(outside | opening, back_t, np.nan)
            title = 'eye_front from the BACK: depth above the split face (z 0), mm\nseen from the back, wearer\'s right on the right'
        vmax = 18.0
        im = ax.imshow(D.T, origin='lower', extent=ext, cmap='viridis', vmin=0, vmax=vmax, interpolation='nearest')
        ax.imshow(np.where(np.isnan(D), Dc, np.nan).T, origin='lower', extent=ext, cmap='Greys', vmin=-4, vmax=30, alpha=0.55,
                  interpolation='nearest')
        ax.imshow(np.where(holes, 1.0, np.nan).T, origin='lower', extent=ext, cmap=ListedColormap(['white']), interpolation='nearest')
        r1 = left[(side, 1)] > 0.05
        ax.contour(YS, XS, r1.T, levels=[0.5], colors='red', linewidths=0.8)
        r8 = left[(side, 'best')] > 0.1
        ax.contour(YS, XS, r8.T, levels=[0.5], colors='magenta', linewidths=0.8)
        ax.contour(YS, XS, np.where(solid, zmax - zmin, 99).T, levels=[1.5], colors='orange', linewidths=0.8)
        ax.contour(YS, XS, left[('thin', 'map')].T.astype(float), levels=[0.5], colors='cyan', linewidths=0.9)
        cb = plt.colorbar(im, ax=ax, shrink=0.6)
        cb.set_label('depth of cut on the part, mm (grey: cut through or outside, to the split)')
        if side == 'front':
            ax.invert_xaxis()
        dmax = R['depth']['front_part_max'] if side == 'front' else R['depth']['back_part_max']
        at = R['depth']['front_part_max_at'] if side == 'front' else R['depth']['back_part_max_at']
        ax.plot(at[1], at[0], 'w+', ms=12, mew=2)
        ax.annotate('deepest on the part %.2f' % dmax, (at[1], at[0]), color='white', fontsize=8,
                    xytext=(8, 10), textcoords='offset points')
        ax.set_xlabel('native y, mm')
        ax.set_ylabel('native x (up the module), mm')
        ax.set_title(title, fontsize=10)
        ax.text(0.01, 0.01, 'red: T1 (3.175) cannot reach   magenta: no cutter in the library reaches (over 0.1)\n'
                'orange: wood under 1.5 thick, through z   cyan: walls under 1.5 across, in some slice\n'
                'collet limit %.0f below the setup\'s top (20 stick-out less 2)' % (STICK_OUT - COLLET_CLEAR),
                transform=ax.transAxes, fontsize=7.5, color='black', va='bottom',
                bbox=dict(facecolor='white', alpha=0.8, edgecolor='none'))
        ax.set_aspect('equal')
        fig.tight_layout()
        fig.savefig(os.path.join(HERE, 'front-depth-%s.png' % side), dpi=110)
        plt.close(fig)


def step_checks():
    """The STEP's own figures, by OCP; needs the crown-cad python."""
    import math
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_FACE, TopAbs_IN
    from OCP.TopoDS import TopoDS
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Plane, GeomAbs_Cylinder
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
    from OCP.gp import gp_Pnt, gp_Lin, gp_Dir

    rd = STEPControl_Reader(); rd.ReadFile(STEP); rd.TransferRoots(); shape = rd.OneShape()
    R = {}
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(shape, g); R['volume_cm3'] = round(g.Mass() / 1000, 2)
    flat0 = flat_top = 0.0
    cyl = set()
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face(ex.Current()); ex.Next()
        s = BRepAdaptor_Surface(f)
        g = GProp_GProps(); BRepGProp.SurfaceProperties_s(f, g)
        bb = Bnd_Box(); BRepBndLib.Add_s(f, bb)
        z0, z1 = bb.CornerMin().Z(), bb.CornerMax().Z()
        if s.GetType() == GeomAbs_Plane and abs(s.Plane().Axis().Direction().Z()) > 0.999:
            flat0 += g.Mass() if max(abs(z0), abs(z1)) < 1e-4 else 0
            flat_top += g.Mass() if max(abs(z0 - TOP), abs(z1 - TOP)) < 1e-4 else 0
        elif s.GetType() == GeomAbs_Cylinder and abs(s.Cylinder().Axis().Direction().Z()) > 0.999:
            c = s.Cylinder(); L = c.Axis().Location()
            if c.Radius() > 1.2 and c.Radius() < 3.5:
                cyl.add((round(2 * c.Radius(), 2), round(L.X(), 1), round(L.Y(), 1), round(z0, 2), round(z1, 2)))
    R['flat_z0_cm2'], R['flat_face_cm2'] = round(flat0 / 100, 2), round(flat_top / 100, 2)
    R['holes_and_counterbores'] = [dict(d=c[0], x=c[1], y=c[2], z=[c[3], c[4]]) for c in sorted(cyl)]

    cls = BRepClass3d_SolidClassifier(shape)
    ix = IntCurvesFace_ShapeIntersector(); ix.Load(shape, 1e-6)

    def runs(p, d, L):
        """(start, end, wood?) along a ray from p in direction d, over 0..L."""
        ix.Perform(gp_Lin(gp_Pnt(*p), gp_Dir(*d)), 0.0, L)
        ts = [0.0] + sorted(ix.WParameter(i) for i in range(1, ix.NbPnt() + 1)) + [L]
        out = []
        for a, b in zip(ts[:-1], ts[1:]):
            if b - a < 1e-4:
                continue
            m = (a + b) / 2
            cls.Perform(gp_Pnt(p[0] + m * d[0], p[1] + m * d[1], p[2] + m * d[2]), 1e-6)
            out.append((a, b, cls.State() == TopAbs_IN))
        return out

    # the ring's lowest point, from vertical rays down onto its sloping face
    low = (99, None)
    for ang in np.arange(140, 221, 2.0):
        for rr in np.arange(28.0, 33.70, 0.05):
            x, y = rr * math.cos(math.radians(ang)), rr * math.sin(math.radians(ang))
            w = [a for a, b, wood in runs((x, y, 30.0), (0, 0, -1), 31.0) if wood]
            if w and 30.0 - w[0] < low[0]:
                low = (round(30.0 - w[0], 2), [round(x, 2), round(y, 2)])
    R['ring_top_lowest'] = dict(z=low[0], at=low[1])

    # the plate's rim under the star's lower arms: wood along x, normal to the plate's edge at x 23.5
    rim = {}
    for side, ys_ in (('-y', np.arange(-15.0, -6.99, 0.25)), ('+y', np.arange(7.0, 15.01, 0.25))):
        rows = []
        for y in ys_:
            best = 99
            for a, b, wood in runs((22.5, y, 18.0), (1, 0, 0), 6.0):
                if wood and a > 0.5:
                    best = b - a
                    break
            rows.append((round(float(y), 2), round(best, 3)))
        th = np.array([t for _, t in rows])
        yy = np.array([y for y, _ in rows])
        rim[side] = dict(least=float(th.min()), at_y=float(yy[th.argmin()]),
                         under_1_0_y=[float(yy[th < 1.0].min()), float(yy[th < 1.0].max())] if (th < 1.0).any() else None,
                         under_1_5_y=[float(yy[th < 1.5].min()), float(yy[th < 1.5].max())] if (th < 1.5).any() else None)
    R['plate_rim_under_star'] = rim

    # the 8.45 slots on the back: floor, and width across them at z 6
    slots = []
    for name, x0, ys_, along in (('x 49.9', 47.0, (-4.3, -3.76, -3.1, -2.4, 2.4, 3.1, 3.76), 6.0),
                                 ('x 42.5', 40.0, (12.0, 14.5, 17.0), 5.0),
                                 ('x 51.8', 49.0, (20.0, 21.0, 23.0, 25.0, 26.0), 5.0)):
        for y in ys_:
            gaps = [round(b - a, 2) for a, b, wood in runs((x0, y, 6.0), (1, 0, 0), along) if not wood and a > 0]
            w = [a for a, b, wood in runs((x0 + along / 2, y, -1.0), (0, 0, 1), 21.0) if wood]
            slots.append(dict(slot=name, y=y, width_across_x=gaps, floor_z=round(w[0] - 1.0, 2) if w else None))
    R['slots'] = slots
    print(json.dumps(R, indent=1, default=float))
    json.dump(R, open(os.path.splitext(OUT_JSON)[0] + '_step.json', 'w'), indent=1, default=float)


if __name__ == '__main__':
    step_checks() if '--step' in sys.argv else main()
