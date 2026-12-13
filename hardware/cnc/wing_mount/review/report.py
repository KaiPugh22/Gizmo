"""Review: compare the simulated height map with the STEP. Placement found independently (orientation by IoU
of the freed piece, translation by integer-cell search), then overcut / uncut / through / web depth."""
import sys, json, numpy as np
sys.path.insert(0, '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_mount/review')
from analyse import SEC, ORI, S, poly_mask
from scipy import ndimage
f, plate, names = sys.argv[1], float(sys.argv[2]), sys.argv[3].split(',')
d = np.load(S + f); h, xs, ys = d['h'], d['xs'], d['ys']; g = xs[1] - xs[0]
bottom = -plate; web = -(plate - 2.0)
mat = h > bottom + 0.01
lab, n = ndimage.label(mat)
sizes = ndimage.sum(np.ones_like(h), lab, range(1, n + 1)) * g * g
parts = [k + 1 for k in range(n) if sizes[k] < 1000]
parts.sort(key=lambda k: np.nonzero(lab == k)[0].mean())
print(f, 'pieces at the bed', n, 'areas', np.round(sizes, 2).tolist())
res = {}
for name, k in zip(names, parts):
    comp = lab == k
    jj, ii = np.nonzero(comp)
    j0, j1, i0, i1 = jj.min() - 200, jj.max() + 200, ii.min() - 200, ii.max() + 200
    j0, i0 = max(j0, 0), max(i0, 0)
    W = (slice(j0, j1), slice(i0, i1))
    X, Y = np.meshgrid(xs[i0:i1], ys[j0:j1]); C = comp[W]; H = h[W]
    cb = np.array([xs[ii].min(), ys[jj].min(), xs[ii].max(), ys[jj].max()])
    best = None
    for o, fn in ORI.items():
        allp = fn(np.vstack([np.array(l['outer']) for l in SEC[name]['1.0']]))
        off = (cb[:2] + cb[2:]) / 2 - (allp.min(0) + allp.max(0)) / 2
        off = np.round(off / g) * g
        lo = poly_mask(SEC[name]['1.0'], X, Y, lambda P: fn(P) + off)
        iou = (lo & C).sum() / (lo | C).sum()
        if best is None or iou > best[0]: best = (iou, o, off, lo)
    iou, o, off, lo = best
    bm = None
    for dj in range(-6, 7):
        for di in range(-6, 7):
            mis = (np.roll(np.roll(lo, dj, 0), di, 1) ^ C).sum()
            if bm is None or mis < bm[0]: bm = (mis, dj, di)
    off = off + [bm[2] * g, bm[1] * g]
    fn = ORI[o]; T = lambda P: fn(P) + off
    lo = poly_mask(SEC[name]['1.0'], X, Y, T); hi = poly_mask(SEC[name]['6.0'], X, Y, T)
    st = np.ones((5, 5), bool)            # 2 cells = 0.05 off every wall
    hi_in = ndimage.binary_erosion(hi, st)
    lo_only_in = ndimage.binary_erosion(lo & ~hi, st) & ~ndimage.binary_dilation(hi, st)
    out_in = ndimage.binary_erosion(~lo, st)
    near = ndimage.binary_dilation(lo, np.ones((81, 81), bool)) & out_in   # within 1.0 of the part, outside it
    r = dict(orientation=o, iou=round(float(iou), 4), offset_step_to_blank=[round(float(v), 3) for v in off], misfit_cells=int(bm[0]))
    r['overcut_block_max'] = round(float(np.max(0 - H[hi_in])), 4)
    r['overcut_web_max'] = round(float(np.max(web - H[lo_only_in])), 4)
    r['web_left_max'] = round(float(np.max(H[lo_only_in] - web)), 4)
    r['web_left_cells_over_0.02'] = int((H[lo_only_in] > web + 0.02).sum())
    r['metal_left_outside_within_1mm_cells'] = int((H[near] > bottom + 0.005).sum())
    r['metal_left_outside_max_height_over_bed'] = round(float(np.max(H[near] - bottom)), 4)
    allp = T(np.vstack([np.array(l['outer']) for l in SEC[name]['1.0']]))
    r['step_bbox_in_blank'] = [round(float(v), 3) for v in (*allp.min(0), *allp.max(0))]
    # overcut near walls with no erosion, to catch gouges right at the wall (> 0.03 deep into the part's footprint)
    edge_hi = hi & ~hi_in
    r['block_wall_cells_below_top_by_0.5'] = int((H[hi_in] < -0.5).sum())
    res[name] = r
    np.savez_compressed(S + 'cmp_%s_%s.npz' % (f[:-4], name), lo=lo, hi=hi, H=H, xs=xs[i0:i1], ys=ys[j0:j1])
    json.dump(dict(ori=o, off=list(map(float, off))), open(S + 'T_%s_%s.json' % (f[:-4], name), 'w'))
print(json.dumps(res, indent=1))
