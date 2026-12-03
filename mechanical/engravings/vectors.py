"""Design A as outlines the CAD can cut: writes design_A.json and
design_A_check.png next to this file. Run:

    ~/.local/share/crown-cad/bin/python -I mechanical/engravings/vectors.py

The figures are depthmaps.py's own (same placement, same glyphs); this turns
what the cutter sweeps into closed outlines and checks them. README.md,
"Vector export (design A)", says how and what the checks found.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)          # python -I leaves this folder off the path
import contours as C              # noqa: E402
import depthmaps as DM            # noqa: E402

FM = DM.FM
H = 0.02            # grid for the outlines (mm)
SIMPLIFY = 0.004    # Douglas-Peucker tolerance (mm)
GAP_MIN = 0.12      # metal or wood left between two outlines
JOIN_OVERLAP = 0.10  # how far a centre line runs into the figure it joins
TINY = 0.003        # mm2: loops smaller than this are grid noise
SEG_MAX = 2500
ARMS = ("arm_straight_L", "arm_straight_R", "arm_diagonal_L", "arm_diagonal_R")
ARM_KIND = {n: ("straight" if "straight" in n else "diagonal") for n in ARMS}


# ------------------------------------------------------------------ shared
def to_loops(F, grid, tol=SIMPLIFY):
    raw = C.contour(F, grid)
    loops, dropped = [], []
    for l in raw:
        s = C.simplify(l, tol)
        if len(s) < 3 or abs(C.area(s)) < TINY:
            dropped.append(dict(area_mm2=round(abs(C.area(l)), 5), at=[round(c, 2) for c in l.mean(0)]))
            continue
        loops.append(s)
    depth = C.nesting(loops)
    par = C.parents(loops, depth)
    # outlines anticlockwise, holes clockwise
    loops = [l if (C.area(l) > 0) == (d % 2 == 0) else l[::-1] for l, d in zip(loops, depth)]
    return loops, depth, par, dropped


def loop_checks(loops, near=0.6):
    crossings = sum(C.self_crossings(l) for l in loops)
    repeats = sum(1 for l in loops if np.allclose(l[0], l[-1]))
    gaps = C.loop_gaps(loops, near=near)
    worst = min(gaps.items(), key=lambda kv: kv[1][0]) if gaps else None
    return dict(crossings=crossings, repeated_first_point=repeats,
                nearest_two_outlines=(round(worst[1][0], 3) if worst else None),
                nearest_two_at=([round(c, 2) for c in worst[1][1]] if worst else None),
                pairs_under_gap_min=sum(1 for v in gaps.values() if v[0] < GAP_MIN),
                segments=int(sum(len(l) for l in loops)), outlines=len(loops))


def poly_dist(pts, lines, fills):
    pts = np.atleast_2d(pts)
    d = np.full(len(pts), np.inf)
    for ln in lines:
        d = np.minimum(d, C.seg_points_dist(pts, np.asarray(ln, float), closed=False))
    for fl in fills:
        fl = np.asarray(fl, float)
        d = np.minimum(d, np.where(C.inside(pts, fl), 0.0, C.seg_points_dist(pts, fl)))
    return d


# -------------------------------------------------------------------- arms
def ray_edges(L, n=4000):
    _c, up, lo, _t = FM['ray_points'](L, n)
    return np.array(up), np.array(lo)


def spline_deviation(L):
    """How far the CAD's ray edge (a fitted spline through ray_points(L, 30))
    can sit from the analytic edge. Chord-length cubic, as an estimate."""
    _c, up, lo, _t = FM['ray_points'](L)
    upd, lod = ray_edges(L)
    worst = 0.0
    for pts, dense in ((np.array(up), upd), (np.array(lo), lod)):
        t = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        cs = CubicSpline(t, pts, bc_type='not-a-knot')
        samp = cs(np.linspace(0, t[-1], 6000))
        samp = samp[(samp[:, 0] > DM.ENGRAVE_S0 - 1.0) & (samp[:, 0] < L - DM.ENGRAVE_END + 1.0)]
        d, _ = cKDTree(dense).query(samp)
        worst = max(worst, float(d.max()))
    return worst


def arm_vectors(name):
    cv, info = DM.build_arm(name, "A")
    L, hw, D = info['L'], info['hw'], info['depth']
    centre = DM.ray_frame_fns(L)[0]
    figs = [p for p in info['prims'] if p['tag'] == "figure"]
    joins = [p for p in info['prims'] if p['tag'] == "join"]
    lines = [ln for f in figs for ln in f['lines']]
    fills = [fl for f in figs for fl in f['fills']]
    joined = []
    for j in joins:
        a = max((f for f in figs if f['sc'] < j['s0']), key=lambda f: f['sc'])
        b = min((f for f in figs if f['sc'] > j['s1']), key=lambda f: f['sc'])
        s0, s1, ends = j['s0'], j['s1'], []
        for (fig, sgn) in ((a, -1), (b, +1)):
            s = s0 if sgn < 0 else s1
            gap = poly_dist(centre(s), fig['lines'], fig['fills'])[0] - 2 * hw
            if gap < GAP_MIN:            # the design joins them: run the line into the figure
                while poly_dist(centre(s), fig['lines'], fig['fills'])[0] > 2 * hw - JOIN_OVERLAP:
                    s += 0.01 * sgn
            ends.append((round(gap, 3), round(abs(s - (s0 if sgn < 0 else s1)), 3)))
            if sgn < 0:
                s0 = s
            else:
                s1 = s
        n = max(2, int((s1 - s0) / 0.4))
        lines.append([centre(s0 + (s1 - s0) * i / n) for i in range(n + 1)])
        joined.append(dict(between=(round(a['sc'], 2), round(b['sc'], 2)), gap_and_extension=ends))
    allp = np.vstack([np.asarray(p, float) for p in lines + fills])
    reach = hw + 0.4
    grid = C.Grid(allp[:, 0].min() - reach, allp[:, 0].max() + reach,
                  allp[:, 1].min() - reach, allp[:, 1].max() + reach, H)
    Dist = C.seg_field(grid, lines, fills, reach)
    F0 = Dist - hw
    # keep-outs: the ray's edge, the hub cover, the cradle
    up, lo = ray_edges(L)
    E = C.curve_distance(grid, [up, lo])
    E = np.where(grid.fill_mask(np.vstack([up, lo[::-1]])), E, -E)
    S, _V = grid.mesh()
    s_lo, s_hi = DM.ENGRAVE_S0, L - DM.ENGRAVE_END
    eps = 0.005
    F = np.maximum.reduce([F0, (DM.ARM_EDGE_CLEAR + eps) - E, (s_lo + eps) - S, S - (s_hi - eps)])
    clipped = float(((F0 < 0) & (F >= 0)).sum() * H * H)
    clip_at = None
    if clipped > 0:
        m = (F0 < 0) & (F >= 0)
        jj, ii = np.nonzero(m)
        clip_at = dict(s=[round(float(grid.xs[ii].min()), 2), round(float(grid.xs[ii].max()), 2)],
                       why=sorted({"edge" if (DM.ARM_EDGE_CLEAR + eps) - E[j, i] >= F0[j, i] else "s limit"
                                   for j, i in zip(jj[:200], ii[:200])}))
    loops, depth, par, dropped = to_loops(F, grid)
    chk = loop_checks(loops)
    dense = np.vstack([C.densify(l, 0.01) for l in loops])
    de, _ = cKDTree(np.vstack([up, lo])).query(dense)
    outline = np.vstack([up, lo[::-1]])
    chk.update(nearest_to_ray_edge=round(float(de.min()), 3),
               all_inside_ray=bool(C.inside(dense, outline).all()),
               s_min=round(float(dense[:, 0].min()), 3), s_max=round(float(dense[:, 0].max()), 3),
               s_allowed=[s_lo, round(s_hi, 3)], area_clipped_mm2=round(clipped, 4), clipped=clip_at,
               tiny_loops_dropped=len(dropped), dropped=dropped, holes=int(sum(1 for d in depth if d % 2)),
               cad_spline_vs_analytic_edge=round(spline_deviation(L), 4))
    # the same test engrave_check.py runs, on its own 200-point outline
    _c, u2, l2, _t = FM['ray_points'](L, 200)
    o2 = np.array(u2 + l2[::-1])
    chk['engrave_check_edge'] = round(float(C.seg_points_dist(dense, o2).min()), 3)
    chk['engrave_check_inside'] = bool(C.inside(dense, o2).all())
    out = dict(suit=info['suit'], tool="T2", depth=D, length=round(L, 6), groove_width=round(2 * hw, 3),
               polys=[np.round(l, 4).tolist() for l in loops], nesting=depth, parent=par)
    return out, chk, joined, cv, info, loops, (lines, fills)


# --------------------------------------------------------------- hub covers
def hub_vectors(side):
    cv, info = DM.build_hub(side, "A")
    face, hw = info['face'], info['hw']
    lines, fills = info['prims'][0]['lines'], info['prims'][0]['fills']
    allp = np.vstack([np.asarray(p, float) for p in lines + fills])
    reach = hw + 0.4
    grid = C.Grid(allp[:, 0].min() - reach, allp[:, 0].max() + reach,
                  allp[:, 1].min() - reach, allp[:, 1].max() + reach, H)
    F = C.seg_field(grid, lines, fills, reach) - hw
    loops, depth, par, dropped = to_loops(F, grid)
    chk = loop_checks(loops, near=5.0)
    dense = np.vstack([C.densify(l, 0.01) for l in loops])
    d_edge, d_cb = DM.hub_clearance(face, dense)
    # what the brief asks: 1.5 to every edge, the chamfer's inner edge as one (eye side square)
    d_ch = DM._edges_dist(dense, face['chamfer_edges']) - face['chamfer']
    d_pl = DM._edges_dist(dense, face['plain_edges'])
    chk.update(nearest_to_edge_chamfer_inner_edge_counted=round(float(min(d_ch.min(), d_pl.min())), 3),
               nearest_to_eye_side_edge=round(float(d_pl.min()), 3),
               nearest_to_chamfered_edge_itself=round(float(d_ch.min() + face['chamfer']), 3),
               nearest_to_counterbore=round(float(d_cb.min()), 3),
               all_on_face=bool(C.inside(dense, face['face']).all()), tiny_loops_dropped=len(dropped))
    # the R0.5 ball: every point of each outline lies in a disc of r 0.5 inside it
    chk.update(ball_check(loops))
    cb = face['cbores'][0]
    out = dict(tool="T14", depth=info['depth'], frame="eye native x, y on the cover's front face",
               face_z=round(face['zf'], 4),
               face=np.round(face['face'], 4).tolist(),
               counterbore=dict(centre=[round(cb[0], 3), round(cb[1], 3)], d=round(2 * cb[2], 3)),
               chamfer=dict(size=face['chamfer'], edges=[[np.round(p, 4).tolist(), np.round(q, 4).tolist()]
                                                        for (p, q) in face['chamfer_edges']]),
               polys=[np.round(l, 4).tolist() for l in loops], nesting=depth, parent=par,
               layout={k: (np.round(v, 3).tolist() if not isinstance(v, float) else round(v, 3))
                       for k, v in info['layout'].items()})
    return out, chk, cv, info, loops


def ball_check(loops, r=None, h=0.0025):
    """How far any point of an outline lies beyond the reach of a disc of
    radius r that stays inside it (a morphological opening), on an h grid:
    0 means no inside corner tighter than r and no slot under 2r."""
    r = DM.T14.width_at(DM.WOOD_BALL_DEPTH) / 2 if r is None else r     # what the ball sweeps at the surface
    worst = 0.0
    for l in loops:
        g = C.Grid(l[:, 0].min() - 1, l[:, 0].max() + 1, l[:, 1].min() - 1, l[:, 1].max() + 1, h)
        m = g.fill_mask(l)
        centres = ndi.distance_transform_edt(m) * h - h / 2 >= r - 1e-9
        beyond = ndi.distance_transform_edt(~centres) * h - r
        worst = max(worst, float(beyond[m].max()))
    return dict(ball_unreachable_mm=round(worst, 4), ball_check_grid=h, ball_check_r=round(r, 3))


# ------------------------------------------------- raster comparison (step 4)
def raster_compare(cv, info, loops, tool, frame_name, to_frame, lines, fills):
    """Rasterise the outlines with the cutter's profile on the depth map's own
    pixels and compare with the map's engraving (no chamfer). `lines` and
    `fills` are the strokes the outlines were made from, to tell ridges apart."""
    to_c = info['to_canvas']
    cl = [np.array([to_c(p) for p in l]) for l in loops]
    X, Y = cv.pix_mm()
    pts = np.column_stack([X.ravel(), Y.ravel()])
    ins = np.zeros(len(pts), bool)
    for l in cl:
        m = np.nonzero((pts[:, 0] >= l[:, 0].min()) & (pts[:, 0] <= l[:, 0].max()) &
                       (pts[:, 1] >= l[:, 1].min()) & (pts[:, 1] <= l[:, 1].max()))[0]
        for k0 in range(0, len(m), 4000):
            ins[m[k0:k0 + 4000]] ^= C.inside(pts[m[k0:k0 + 4000]], l)
    d, _ = cKDTree(np.vstack([C.densify(l, 0.004) for l in cl])).query(pts)
    hw, D = info['hw'], info['depth']
    r = np.maximum(hw - np.where(ins, d, 0.0), 0.0)
    z = np.where(ins, np.clip(D - tool.prof(r), 0.0, D), 0.0).reshape(X.shape)
    if not hasattr(cv, 'eng'):
        cv.depth()
    ref = cv.eng
    # ridges: where two strokes overlap, the cutter leaves a crest the outline cannot show
    sp = [C.densify(np.array([to_c(p) for p in ln]), 0.004, closed=False) for ln in lines]
    sp += [C.densify(np.array([to_c(p) for p in fl]), 0.004) for fl in fills]
    dp, _ = cKDTree(np.vstack(sp)).query(pts)
    for fl in fills:
        fc = np.array([to_c(p) for p in fl])
        m = np.nonzero((pts[:, 0] >= fc[:, 0].min()) & (pts[:, 0] <= fc[:, 0].max()) &
                       (pts[:, 1] >= fc[:, 1].min()) & (pts[:, 1] <= fc[:, 1].max()))[0]
        dp[m[C.inside(pts[m], fc)]] = 0.0
    ridge = (ins & (dp > 0) & (d > hw - dp + 0.02)).reshape(X.shape)
    diff = z - ref
    k = int(np.argmax(np.abs(diff)))
    j, i = np.unravel_index(k, diff.shape)
    wall = (ref > 0.01) & (ref < D - 0.01)
    flat = ~ndi.binary_dilation(wall, iterations=2)
    # lateral: how far apart the two footprints' edges are
    a, b = z > 1e-3, ref > 1e-3
    xor = a ^ b
    lat = 0.0
    if xor.any():
        lat = float(max((ndi.distance_transform_edt(~b) * DM.PX)[a & ~b].max(initial=0),
                        (ndi.distance_transform_edt(~a) * DM.PX)[b & ~a].max(initial=0)))
    where = to_frame((float(X[j, i]), float(Y[j, i])))
    return dict(max_abs_diff_mm=round(float(abs(diff[j, i])), 3),
                at=dict(frame=frame_name, point=[round(c, 2) for c in where],
                        depth_map=round(float(ref[j, i]), 3), outlines=round(float(z[j, i]), 3)),
                p99_abs_diff_mm=round(float(np.percentile(np.abs(diff[a | b]), 99)), 3) if (a | b).any() else 0.0,
                max_abs_diff_off_the_walls_mm=round(float(np.abs(diff[flat]).max()), 3),
                ridge_area_mm2=round(float(ridge.sum() * DM.PX * DM.PX), 3),
                max_abs_diff_off_ridges_mm=round(float(np.abs(diff[~ridge]).max()), 3),
                off_ridges_at=[round(c, 2) for c in to_frame(
                    (float(X[~ridge].ravel()[np.argmax(np.abs(diff[~ridge]))]),
                     float(Y[~ridge].ravel()[np.argmax(np.abs(diff[~ridge]))])))],
                footprint_xor_mm2=round(float(xor.sum() * DM.PX * DM.PX), 3),
                footprint_area_mm2=round(float(b.sum() * DM.PX * DM.PX), 2),
                widest_footprint_mismatch_mm=round(lat, 3)), z


def inverse_affine(f):
    """Invert an affine 2D map given as a function."""
    p0, px, py = np.array(f((0, 0))), np.array(f((1, 0))), np.array(f((0, 1)))
    A = np.column_stack([px - p0, py - p0])
    Ai = np.linalg.inv(A)
    return lambda q: tuple(Ai @ (np.array(q) - p0))


# ------------------------------------------------------------ L/R mirroring
def mirror_check(h=0.01):
    """build_arm draws (s, v) as (x, sgn * v): the L and R arms are mirror
    images. A figure comes out the same on either side only if it is
    symmetric about its own s axis; test every glyph at the sizes used."""
    out = {}
    hw = DM.T2.width_at(DM.ARM_A_DEPTH) / 2
    for suit in ("cups", "swords", "pentacles", "wands"):
        for kind, fn, R in (("full", DM.glyph_full, DM.ARM_A_RCAP), ("mini", DM.glyph_mini, 1.7)):
            ln, fl = fn(suit, R)
            mln = [[(a, -b) for (a, b) in l] for l in ln]
            mfl = [[(a, -b) for (a, b) in f] for f in fl]
            g = C.Grid(-R - 1, R + 1, -R - 1, R + 1, h)
            f1 = C.seg_field(g, ln, fl, 1.0) < hw
            f2 = C.seg_field(g, mln, mfl, 1.0) < hw
            tip = max((p for l in ln + fl for p in l), key=lambda p: p[0])
            out["%s_%s" % (suit, kind)] = dict(mirror_xor_mm2=round(float((f1 ^ f2).sum() * h * h), 4),
                                              outermost_point_toward_stone=[round(tip[0], 2), round(tip[1], 2)])
    return out


# --------------------------------------------------------------------- main
def tile(cv, info, loops, z, dmax, scale=8):
    g = np.clip(255 * (1 - cv.eng / dmax), 0, 255).astype(np.uint8)
    mat = cv.masks()[0] & ~cv.masks()[1]
    rgb = np.where(mat[..., None], np.repeat(g[..., None], 3, 2), np.array([22, 24, 30], np.uint8))
    im = Image.fromarray(rgb.astype(np.uint8)).resize((int(cv.W * scale / 4), int(cv.H * scale / 4)), Image.LANCZOS)
    k = scale / 4 / DM.PX
    dr = ImageDraw.Draw(im)
    for l in loops:
        c = [info['to_canvas'](p) for p in l]
        c = [(x * k, (cv.h - y) * k) for (x, y) in c]
        dr.line(c + c[:1], fill=(230, 40, 40), width=1)
    return im


def main():
    res = {"chosen": "A", "chosen_by": "Kai, 2026-11-27: \"Bold (A)\"",
           "units": "mm", "arms": {}, "hub_covers": {}, "checks": {}}
    tiles = []
    ok = True
    for name in ARMS:
        out, chk, joined, cv, info, loops, strokes = arm_vectors(name)
        inv = inverse_affine(info['to_canvas'])
        cmpd, z = raster_compare(cv, info, loops, DM.T2, "ray (s, v)", inv, *strokes)
        chk['raster_vs_depth_map'] = cmpd
        chk['centre_line_joins'] = joined
        res['arms'][name] = out
        res['checks'][name] = chk
        good = (chk['crossings'] == 0 and chk['repeated_first_point'] == 0 and chk['pairs_under_gap_min'] == 0 and
                chk['nearest_to_ray_edge'] >= DM.ARM_EDGE_CLEAR and chk['all_inside_ray'] and
                chk['s_min'] >= DM.ENGRAVE_S0 and chk['s_max'] <= chk['s_allowed'][1] and chk['segments'] <= SEG_MAX)
        ok &= good
        print("%-16s %-9s L %.2f  %2d outlines (%d holes)  %4d segments  gap %.3f  edge %.3f  s %.2f..%.2f  "
              "clipped %.4f mm2  raster max %.3f (off ridges %.3f)  %s" % (
                  name, out['suit'], out['length'], chk['outlines'], chk['holes'], chk['segments'],
                  chk['nearest_two_outlines'] or 99, chk['nearest_to_ray_edge'], chk['s_min'], chk['s_max'],
                  chk['area_clipped_mm2'], cmpd['max_abs_diff_mm'], cmpd['max_abs_diff_off_ridges_mm'],
                  "OK" if good else "**FAIL**"))
        tiles.append((name, tile(cv, info, loops, z, DM.MAX_DEPTH_AL)))
    for side in ("R", "L"):
        out, chk, cv, info, loops = hub_vectors(side)
        cmpd, z = raster_compare(cv, info, loops, DM.T14, "eye native (x, y)",
                                 lambda q, info=info: _hub_back(info, q),
                                 info['prims'][0]['lines'], info['prims'][0]['fills'])
        chk['raster_vs_depth_map'] = cmpd
        res['hub_covers']['hub_cover_' + side] = out
        res['checks']['hub_cover_' + side] = chk
        good = (chk['crossings'] == 0 and chk['pairs_under_gap_min'] == 0 and chk['all_on_face'] and
                chk['nearest_to_edge_chamfer_inner_edge_counted'] >= DM.HUB_CLEAR and
                chk['nearest_to_counterbore'] >= DM.HUB_CBORE_CLEAR and chk['ball_unreachable_mm'] <= 3 * chk['ball_check_grid'])
        ok &= good
        print("%-16s %d outlines  %4d segments  gap %.3f  edge %.3f (eye side %.3f)  cbore %.3f  ball %.4f  "
              "raster max %.3f (off ridges %.3f)  %s" % (
                  'hub_cover_' + side, chk['outlines'], chk['segments'], chk['nearest_two_outlines'] or 99,
                  chk['nearest_to_edge_chamfer_inner_edge_counted'], chk['nearest_to_eye_side_edge'],
                  chk['nearest_to_counterbore'], chk['ball_unreachable_mm'], cmpd['max_abs_diff_mm'],
                  cmpd['max_abs_diff_off_ridges_mm'], "OK" if good else "**FAIL**"))
        tiles.append(('hub_cover_' + side, tile(cv, info, loops, z, DM.MAX_DEPTH_WOOD, scale=16)))
    res['checks']['mirror_symmetry_of_figures'] = mirror_check()
    worst_mirror = max(c['mirror_xor_mm2'] for c in res['checks']['mirror_symmetry_of_figures'].values())
    print("figures against their own mirror image (v -> -v): worst %.4f mm2 differ" % worst_mirror)
    ok &= worst_mirror < 0.01
    res['checks']['all_ok'] = bool(ok)
    with open(os.path.join(HERE, 'design_A.json'), 'w') as fh:
        json.dump(res, fh, separators=(',', ':'))
    # contact sheet: depth map (grey) with the exported outlines in red
    W = max(t.width for _n, t in tiles) + 40
    Ht = sum(t.height + 40 for _n, t in tiles) + 20
    sheet = Image.new('RGB', (W, Ht), (10, 11, 14))
    dr = ImageDraw.Draw(sheet)
    y = 10
    f = DM.font(16)
    for n, t in tiles:
        dr.text((20, y), n + ": depth map (grey) and design_A.json outlines (red)", font=f, fill=(230, 230, 235))
        sheet.paste(t, (20, y + 24))
        y += t.height + 40
    sheet.save(os.path.join(HERE, 'design_A_check.png'))
    print("ALL OK" if ok else "SOME CHECKS FAILED")


def _hub_back(info, q):
    """Canvas (X, Y) back to native (x, y)."""
    F = info['face']['face']
    xo, yo = (-F[:, 1]).min(), F[:, 0].min()
    return (q[1] + yo, -(q[0] + xo))


if __name__ == "__main__":
    main()
