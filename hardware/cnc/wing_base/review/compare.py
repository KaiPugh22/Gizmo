"""Compare the simulated height map (after A+B) with the STEP, finding the placement independently (8 orientations)."""
import sys, json, math, numpy as np
from scipy import ndimage
sys.path.insert(0, '.'); import rsim
side, W, L, T = sys.argv[1], *map(float, sys.argv[2:5])
tag = sys.argv[5] if len(sys.argv) > 5 else ''
M = rsim.Map(W, L, T)
hA = np.load('h_%s%s_after_0.npy' % (side, tag)); hB = np.load('h_%s%s_after_1.npy' % (side, tag))
mesh = np.load('mesh_%s.npz' % side); V, Tr = mesh['V'], mesh['T']
X, Y = np.meshgrid(M.xs, M.ys, indexing='ij')

def raster(Vxy, Vz, tris, up_only=True):
    tgt = np.full(X.shape, -np.inf)
    for t in tris:
        a, b, c = Vxy[t]; za, zb, zc = Vz[t]
        n = np.cross(np.r_[b - a, zb - za], np.r_[c - a, zc - za])
        nn = np.linalg.norm(n)
        if nn < 1e-12 or abs(n[2]) / nn < 0.5:
            continue
        lo = np.minimum(np.minimum(a, b), c); hi = np.maximum(np.maximum(a, b), c)
        i0 = max(0, int((lo[0] + M.m) / M.px - 1)); i1 = min(M.nx, int((hi[0] + M.m) / M.px + 2))
        j0 = max(0, int((lo[1] + M.m) / M.px - 1)); j1 = min(M.ny, int((hi[1] + M.m) / M.px + 2))
        if i1 <= i0 or j1 <= j0: continue
        px, py = X[i0:i1, j0:j1], Y[i0:i1, j0:j1]
        det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(det) < 1e-14: continue
        l1 = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) / det
        l2 = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) / det
        l3 = 1 - l1 - l2
        e = -1e-9
        ins = (l1 >= e) & (l2 >= e) & (l3 >= e)
        z = l1 * za + l2 * zb + l3 * zc
        sub = tgt[i0:i1, j0:j1]
        np.copyto(sub, np.maximum(sub, np.where(ins, z, -np.inf)))
    return tgt

# island: not-through component of the final map, inside the blank and not touching the blank edge
thru = hB <= -T + 1e-6
lab, n = ndimage.label(~thru)
edge = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
bl = M.blank
edge |= set(np.unique(lab[bl & ~ndimage.binary_erosion(bl)]))
cands = [(int((lab == k).sum()), k) for k in range(1, n + 1) if k not in edge]
cands.sort(reverse=True)
isl = lab == cands[0][1]
ix, iy = np.where(isl)
ib = (M.xs[ix].min(), M.ys[iy].min(), M.xs[ix].max(), M.ys[iy].max())
loose = [c for c in cands[1:] if c[0] > 4]
res = dict(side=side, island_bbox=[round(v, 3) for v in ib], other_islands_cells=[c[0] for c in loose])
best = None
for mirror in (False, True):
    for k in range(4):
        P = V[:, :2].copy()
        if mirror: P[:, 0] = -P[:, 0]
        a = k * math.pi / 2
        P = P @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
        P = P - P.min(0) + np.array([ib[0], ib[1]]) - M.px / 2 * 0
        ext = P.max(0) - P.min(0)
        if abs(ext[0] - (ib[2] - ib[0])) > 0.5 or abs(ext[1] - (ib[3] - ib[1])) > 0.5:
            continue
        # align bbox centres
        P = P + (np.array([(ib[0] + ib[2]) / 2, (ib[1] + ib[3]) / 2]) - (P.min(0) + P.max(0)) / 2)
        tg = raster(P, V[:, 2], Tr)
        foot = np.isfinite(tg)
        iou = (foot & isl).sum() / (foot | isl).sum()
        res.setdefault('orient', []).append(dict(mirror=mirror, rot=90 * k, iou=round(float(iou), 4), shift=[round(float(v), 3) for v in (P.min(0) - V[:, :2].min(0)) ]))
        if best is None or iou > best[0]:
            best = (iou, mirror, k, P, tg)
iou, mirror, k, P, tg = best
import os
if os.environ.get('PMIN'):
    pm = np.array([float(v) for v in os.environ['PMIN'].split()])
    res['fit_part_min'] = [round(float(v), 3) for v in P.min(0)]
    P = P - P.min(0) + pm
    tg = raster(P, V[:, 2], Tr)
res['best'] = dict(mirror=mirror, rot=90 * k, iou=round(float(iou), 4), part_min=[round(float(v), 3) for v in P.min(0)], part_max=[round(float(v), 3) for v in P.max(0)])
foot = np.isfinite(tg)
tgz = np.where(foot, tg - 10.0 - (T - 10.0) * 0, -np.inf)   # STEP z0 = plate underside = -T in program frame
tgz = np.where(foot, tg - T, -np.inf)
# the outer outline filled: footprint plus holes
filled = ndimage.binary_fill_holes(foot)
holes = filled & ~foot
tol = 0.01
over = foot & (hB < tgz - tol)
left = foot & (hB > tgz + tol)
hole_left = holes & (hB > -T + 1e-6)
# distance (cells) from part boundary for classification
dist_out = ndimage.distance_transform_edt(~filled) * M.px
ring = (~filled) & (dist_out > 0.0) & (dist_out <= 0.2) & M.blank
ring_left = ring & (hB > -T + 1e-6)
res['overcut_cells'] = int(over.sum()); res['overcut_max'] = round(float((tgz - hB)[over].max()), 3) if over.any() else 0
res['left_cells'] = int(left.sum()); res['left_max'] = round(float((hB - tgz)[left].max()), 3) if left.any() else 0
res['hole_left_cells'] = int(hole_left.sum())
res['ring_left_cells'] = int(ring_left.sum())
for nm, m in [('over', over), ('left', left), ('hole_left', hole_left), ('ring_left', ring_left)]:
    if m.any():
        lb, nn = ndimage.label(m)
        sl = ndimage.find_objects(lb)
        cl = []
        for q, s in enumerate(sl):
            cnt = int((lb[s] == q + 1).sum())
            vals = (tgz - hB) if nm == 'over' else (hB - tgz) if nm == 'left' else hB + T
            mx = float(vals[s][lb[s] == q + 1].max())
            cl.append((cnt, round(mx, 3), round(float(M.xs[s[0]].mean()), 2), round(float(M.ys[s[1]].mean()), 2)))
        cl.sort(reverse=True)
        res[nm + '_clusters'] = cl[:15]
# levels present
vals, cnts = np.unique(np.round(hB[foot], 3), return_counts=True)
res['part_levels'] = [(float(v), int(c)) for v, c in zip(vals, cnts) if c > 20]
tv, tc = np.unique(np.round(tgz[foot], 3), return_counts=True)
res['step_levels'] = [(float(v), int(c)) for v, c in zip(tv, tc)]
# feature check: holes (through regions inside the outline) as equivalent diameters
lb, nn = ndimage.label(holes)
feats = []
for q in range(1, nn + 1):
    m = lb == q
    a = m.sum() * M.px ** 2
    cut = m & (hB <= -T + 1e-6)
    feats.append(dict(area_step=round(float(a), 3), d_eq=round(2 * math.sqrt(a / math.pi), 3), cx=round(float(X[m].mean()), 3), cy=round(float(Y[m].mean()), 3),
                      through_frac=round(float(cut.sum() / m.sum()), 4)))
res['through_features'] = feats
np.save('tg_%s%s.npy' % (side, tag), tgz)
json.dump(res, open('review_compare_%s%s.json' % (side, tag), 'w'), indent=1)
print(json.dumps(res, indent=1)[:5000])
