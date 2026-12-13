"""T2 marks against the STEP's small holes: each STEP hole that the sim left full of wood (a hand-drilled pilot)
should have a mark at its centre, at least 1.0 deep below the hole's mouth."""
import sys, numpy as np
from scipy import ndimage
d = np.load(sys.argv[1]); T, B, zx, zn, pid, xc, yc = d['T'], d['B'], d['pzmax'], d['pzmin'], d['partid'], d['xc'], d['yc']
inp = zx > -1e8; foot = pid > 0
holes = foot & ~inp
lab, n = ndimage.label(holes)
for k in range(1, n + 1):
    m = lab == k
    if m.sum() > 800: continue                     # big openings: not pilots
    jj, ii = np.nonzero(m)
    cx, cy = xc[ii].mean(), yc[jj].mean(); dia = 2 * np.sqrt(m.sum() * 0.01 / np.pi)
    ring = ndimage.binary_dilation(m, iterations=3) & ~m & inp
    mouth = np.median(zx[ring])
    sol = T > B + 1e-3
    if not (sol & m).any():
        print('hole at %.2f %.2f d%.2f: cut through (bored)' % (cx, cy, dia)); continue
    tt = np.where(m & sol, T, 1e9); j, i = np.unravel_index(np.argmin(tt), tt.shape)
    print('pilot d%.2f at %.2f %.2f: mark tip at %.2f %.2f (off %.2f), %.2f below the mouth; wood under it to z %.2f' %
          (dia, cx, cy, xc[i], yc[j], np.hypot(xc[i] - cx, yc[j] - cy), mouth - tt[j, i], B[j, i]))
