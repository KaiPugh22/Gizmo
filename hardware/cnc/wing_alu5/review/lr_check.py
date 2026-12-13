"""Is island 2 of each one-sided job the left STEP or the right STEP turned? Diff maps."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsim as G, review as R
from scipy import ndimage as ndi
job, kind = sys.argv[1], sys.argv[2]
d = json.load(open('review_%s.json' % job)); W, L, T = d['blank']
s = G.Sim(W, L, T); s.hi = np.load('hi_%s.npy' % job)
lab, n, big, sizes = R.islands(s.hi, T, s.inside)
for i in range(1, n + 1):
    if i == big: continue
    m = lab == i
    if (m.sum() * 0.0025 > 350) != (kind == 'leaf'): continue
    res = R.fit(s, m, kind, ['R', 'L'])
    print('island', i, 'centroid', round(float(s.x[np.nonzero(m)[0]].mean()), 2), [(r[0], r[1], r[2]) for r in res[:4]])
    for r in res[:2]:
        top, _ = G.raster(R.SF[(kind, r[1])], s, r[2], r[3], r[4])
        dm = ~np.isnan(top)
        diff = dm ^ m
        dl, nn = ndi.label(ndi.binary_opening(diff))
        for k in range(1, nn + 1):
            ii = np.argwhere(dl == k)
            if len(ii) > 20:
                print('   ', r[1], r[2], 'diff blob', len(ii) * 0.0025, 'mm2 at', round(float(s.x[ii[:, 0]].mean()), 2), round(float(s.y[ii[:, 1]].mean()), 2),
                      'design has' if dm[tuple(ii[0])] else 'sim has')
