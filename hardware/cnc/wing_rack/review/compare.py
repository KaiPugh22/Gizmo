"""Final height map vs the STEPs (review only).
usage: compare.py NAME --place R dx dy [--place L dx dy] --bottom Z
L is turned 180 deg in its plane then shifted; R is shifted only. Reports overcut into each part, material left in a
0.03..0.5 band outside each outline (should be through), holes through and their cut diameter, part freed, loose waste."""
import argparse, json, os
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('name'); ap.add_argument('--place', nargs=3, action='append')
ap.add_argument('--bottom', type=float, default=-5.0); ap.add_argument('--top', type=float, default=0.0)
A = ap.parse_args()
d = json.load(open(os.path.join(HERE, 'out', A.name + '.json'))); g = d['grid']
h = np.load(os.path.join(HERE, 'out', A.name + '_h.npy'))
px = g['px']; xs = g['X0'] + np.arange(g['nx']) * px; ys = g['Y0'] + np.arange(g['ny']) * px
S = np.load(os.path.join(HERE, 'step_outlines.npz'))

def raster(P):
    """even-odd fill of polygon P on the grid, row by row in x."""
    m = np.zeros((len(xs), len(ys)), bool)
    Q = np.vstack([P, P[:1]])
    xa, ya, xb, yb = Q[:-1, 0], Q[:-1, 1], Q[1:, 0], Q[1:, 1]
    j0 = max(0, int((P[:, 1].min() - g['Y0']) / px) - 1); j1 = min(len(ys), int((P[:, 1].max() - g['Y0']) / px) + 2)
    for j in range(j0, j1):
        y = ys[j]
        c = ((ya <= y) & (yb > y)) | ((yb <= y) & (ya > y))
        xi = np.sort(xa[c] + (y - ya[c]) * (xb[c] - xa[c]) / (yb[c] - ya[c]))
        for a, b in zip(xi[0::2], xi[1::2]):
            i0 = int(np.ceil((a - g['X0']) / px)); i1 = int(np.floor((b - g['X0']) / px)) + 1
            m[max(i0, 0):max(i1, 0), j] = True
    return m

through = h <= A.bottom + 1e-3
standing = ~through & (h > -50)
out = {}
allparts = np.zeros_like(through)
for side, dx, dy in A.place:
    dx, dy = float(dx), float(dy)
    P = S[side + '_outline'].copy(); Hs = S[side + '_holes'].copy()
    if side == 'L':
        P = -P; Hs[:, :2] = -Hs[:, :2]
    P += [dx, dy]; Hs[:, :2] += [dx, dy]
    part = raster(P)
    XX, YY = np.meshgrid(xs, ys, indexing='ij')
    holes = np.zeros_like(part)
    for (hx, hy, hr) in Hs:
        holes |= (XX - hx) ** 2 + (YY - hy) ** 2 <= hr ** 2
    solid = part & ~holes
    allparts |= solid
    din = ndi.distance_transform_edt(solid) * px          # depth inside the part
    dout = ndi.distance_transform_edt(~solid) * px        # distance outside (incl. into holes)
    # overcut: any cell inside the part, beyond a one-cell tolerance, lower than the top
    oc = solid & (h < A.top - 0.01) & (din > 1.01 * px)
    over_mm = float(din[oc].max()) if oc.any() else 0.0
    # where on the part
    oc_where = []
    if oc.any():
        ii, jj = np.where(oc & (din >= over_mm - 1e-9))
        oc_where = [round(float(xs[ii[0]]), 3), round(float(ys[jj[0]]), 3)]
    # left: outside the part, within 0.5 of it, not through (ignore the first cell)
    near = (~solid) & (dout > 1.01 * px) & (dout <= 0.5)
    left = near & ~through
    left_mm = float(dout[left].max()) if left.any() else 0.0
    lw = []
    if left.any():
        lab, n = ndi.label(left)
        for k in range(1, n + 1):
            mk = lab == k
            ii, jj = np.where(mk)
            lw.append(dict(cells=int(mk.sum()), max_mm=round(float(dout[mk].max()), 3), x=round(float(xs[ii].mean()), 3),
                           y=round(float(ys[jj].mean()), 3), top=round(float(h[mk].max()), 3)))
        lw.sort(key=lambda r: -r['max_mm'])
    # holes: cut diameter
    hole_info = []
    for (hx, hy, hr) in Hs:
        mk = ((XX - hx) ** 2 + (YY - hy) ** 2 <= (hr + 0.3) ** 2) & through
        lab, n = ndi.label(mk)
        k = lab[int(round((hx - g['X0']) / px)), int(round((hy - g['Y0']) / px))]
        if k == 0:
            hole_info.append(dict(at=[hx, hy], through=False)); continue
        ii, jj = np.where(lab == k)
        rr = np.hypot(xs[ii] - hx, ys[jj] - hy)
        # the inscribed radius of the through region: nearest not-through cell
        nt = ((XX - hx) ** 2 + (YY - hy) ** 2 <= (hr + 0.3) ** 2) & ~through
        ii2, jj2 = np.where(nt)
        rin = float(np.hypot(xs[ii2] - hx, ys[jj2] - hy).min())
        hole_info.append(dict(at=[round(hx, 3), round(hy, 3)], through=True, inscribed_dia=round(2 * rin, 3), step_dia=2 * hr))
    out[side] = dict(place=[dx, dy], overcut_mm=round(over_mm, 4), overcut_cells=int(oc.sum()), overcut_at=oc_where,
                     left_mm=round(left_mm, 4), left_cells=int(left.sum()), left_blobs=lw[:12], holes=hole_info,
                     part_bbox=[P.min(0).round(3).tolist(), P.max(0).round(3).tolist()])
# freedom: label standing material; each part's component must contain only that part (+1 cell)
lab, n = ndi.label(standing)
comps = []
for k in range(1, n + 1):
    mk = lab == k
    inpart = (mk & allparts).sum()
    comps.append(dict(cells=int(mk.sum()), in_parts=int(inpart), outside_parts=int((mk & ~allparts).sum()),
                      touches_blank_edge=bool(mk[:, 0].any() or mk[:, -1].any() or mk[0, :].any() or mk[-1, :].any())))
# blank edge: our grid has AIR outside the blank, so 'touches edge' means touches the outer waste frame instead
out['components'] = sorted(comps, key=lambda c: -c['cells'])[:10]
out['n_components'] = n
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(HERE, 'out', A.name + '_vs_step.json'), 'w'), indent=1)
