"""Robust geometry compare: wall-straddling cells are judged against their 3x3 neighbourhood; wood left is judged
against what a 3.175 flat bit can reach (grey opening / closing)."""
import sys, numpy as np
from scipy import ndimage
d = np.load(sys.argv[1]); T, B, zx, zn, pid = d['T'], d['B'], d['pzmax'], d['pzmin'], d['partid']; xc, yc = d['xc'], d['yc']
inp = zx > -1e8; solid = T > B + 1e-3; foot = pid > 0
zxf = np.where(inp, zx, -50.0); znf = np.where(inp, zn, 50.0)
lo_top = ndimage.minimum_filter(zxf, 3); hi_bot = ndimage.maximum_filter(znf, 3)
r = int(round(1.5875 / 0.1)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; disk = (xx ** 2 + yy ** 2) * 0.01 <= 1.5875 ** 2
reach_top = ndimage.grey_opening(zxf, footprint=disk)       # lowest a flat bit from the top can leave
reach_bot = ndimage.grey_closing(znf, footprint=disk)
hi_top = ndimage.maximum_filter(np.maximum(zxf, reach_top), 3)
lo_bot = ndimage.minimum_filter(np.minimum(znf, reach_bot), 3)
def rep(mask, val, name, k=15):
    lab, n = ndimage.label(mask)
    out = []
    for q in range(1, n + 1):
        m = lab == q; jj, ii = np.nonzero(m)
        out.append((m.sum(), xc[ii].min(), xc[ii].max(), yc[jj].min(), yc[jj].max(), val[m].max()))
    print('==', name, n, 'clusters,', mask.sum(), 'cells')
    for o in sorted(out, key=lambda o: -o[0] * o[5])[:k]:
        print('  cells %5d  x %.1f..%.1f  y %.1f..%.1f  worst %.3f' % o)
tol = 0.1
m = inp & solid & (T < lo_top - tol); rep(m, lo_top - T, 'OVERCUT top')
m = inp & solid & (B > hi_bot + tol); rep(m, B - hi_bot, 'OVERCUT bottom')
m = inp & ~solid & (ndimage.minimum_filter(np.where(inp, zx - zn, 0), 3) > 0.3); rep(m, zx - zn, 'PART CUT THROUGH')
m = foot & solid & inp & (T > hi_top + 0.3); rep(m, T - hi_top, 'WOOD LEFT top (>0.3 beyond reach)')
m = foot & solid & inp & (B < lo_bot - 0.3); rep(m, lo_bot - B, 'WOOD LEFT bottom (>0.3 beyond reach)')
m = foot & ~ndimage.binary_dilation(inp, iterations=2) & solid; rep(m, T - B, 'HOLES NOT THROUGH (core)')
