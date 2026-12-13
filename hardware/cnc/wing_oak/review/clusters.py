import sys, numpy as np
from scipy import ndimage
d = np.load(sys.argv[1]); T, B, zx, zn, pid = d['T'], d['B'], d['pzmax'], d['pzmin'], d['partid']; xc, yc = d['xc'], d['yc']
tol = float(sys.argv[2]) if len(sys.argv) > 2 else 0.1
inp = zx > -1e8; solid = T > B + 1e-3; foot = pid > 0
def rep(mask, val, name):
    lab, n = ndimage.label(mask)
    print('==', name, n, 'clusters')
    out = []
    for k in range(1, n + 1):
        m = lab == k
        jj, ii = np.nonzero(m)
        out.append((m.sum(), xc[ii].min(), xc[ii].max(), yc[jj].min(), yc[jj].max(), val[m].max()))
    for o in sorted(out, key=lambda o: -o[0])[:25]:
        print('  cells %5d  x %.1f..%.1f  y %.1f..%.1f  worst %.3f' % o)
rep(inp & solid & (T < zx - tol), zx - T, 'overcut top (part top lower than STEP)')
rep(inp & solid & (B > zn + tol), B - zn, 'overcut bottom')
rep(inp & ~solid, zx - zn, 'part cut through (STEP has material)')
rep(inp & solid & (T > zx + 0.3), T - zx, 'wood left on top >0.3 (raw, before opening)')
rep(inp & solid & (B < zn - 0.3), zn - B, 'wood left on bottom >0.3 (raw)')
rep(foot & ~inp & solid, T - B, 'holes not through')
