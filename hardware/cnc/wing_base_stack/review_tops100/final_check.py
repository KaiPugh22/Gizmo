import json, sys, math
import numpy as np
from scipy import ndimage
d = np.load('sim_tops4.npz'); H, xs, ys = d['H'], d['xs'], d['ys']
PX = 0.05; W = L = 100.0
inb = (xs[:, None] >= 0) & (xs[:, None] <= W) & (ys[None, :] >= 0) & (ys[None, :] <= L)
mat = (H > -3.0 + 0.01) & inb
lab, n = ndimage.label(mat)
sizes = ndimage.sum(mat, lab, range(1, n + 1)) * PX * PX
out = dict(final_components=n, sizes=sorted([round(float(s), 2) for s in sizes], reverse=True))
# the frame = component touching the corner (0.5,0.5)
fi = lab[np.searchsorted(xs, 0.5), np.searchsorted(ys, 0.5)]
frame = lab == fi
out['frame_touches_all_corners'] = [bool(lab[np.searchsorted(xs, x), np.searchsorted(ys, y)] == fi) for x, y in ((0.5, 0.5), (99.5, 0.5), (0.5, 99.5), (99.5, 99.5))]
cut = (H < -1e-6) & inb
# distance from every cut cell to each blank face and to each corner spot
cx, cy = np.nonzero(cut)
X, Y = xs[cx], ys[cy]
out['cut_extent'] = [round(float(v), 3) for v in (X.min(), Y.min(), X.max(), Y.max())]
out['cut_min_to_faces'] = round(float(min(X.min(), Y.min(), W - X.max(), L - Y.max())), 3)
spots = {'FL': (0, 0, 10, 10), 'FR': (90, 0, 100, 10), 'BL': (0, 90, 10, 100), 'BR': (90, 90, 100, 100)}
sd = {}
for k, (x0, y0, x1, y1) in spots.items():
    dx = np.maximum(np.maximum(x0 - X, 0), X - x1); dy = np.maximum(np.maximum(y0 - Y, 0), Y - y1)
    sd[k] = round(float(np.hypot(dx, dy).min()), 3)
out['cut_min_to_spots'] = sd
# web between the two parts' channels: label the cut regions, the shortest distance between the two biggest
clab, cn = ndimage.label(cut)
csz = ndimage.sum(cut, clab, range(1, cn + 1))
big = np.argsort(-csz)[:2] + 1
out['cut_components'] = int(cn)
a = clab == big[0]; b = clab == big[1]
da = ndimage.distance_transform_edt(~a) * PX
out['web_between_cut_regions'] = round(float(da[b].min()) - PX, 3)
where = np.unravel_index(np.argmin(np.where(b, da, 1e9)), da.shape)
out['web_at'] = (round(float(xs[where[0]]), 2), round(float(ys[where[1]]), 2))
# how long the narrowest frame neck between spot zones is: the frame's local width (medial)
fr = frame
dt = ndimage.distance_transform_edt(fr) * PX
sk = fr & (dt >= ndimage.maximum_filter(dt, 3) - 1e-9)
out['frame_min_halfwidth_on_ridge'] = round(float(dt[sk & (dt > 0.2)].min()), 3)
# per spot: is the 2.0 ring round it full thickness?
for k, (x0, y0, x1, y1) in spots.items():
    m = (xs[:, None] >= x0 - 2) & (xs[:, None] <= x1 + 2) & (ys[None, :] >= y0 - 2) & (ys[None, :] <= y1 + 2) & inb
    out['spot_%s_min_H' % k] = float(H[m].min())
json.dump(out, open('final_check.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
