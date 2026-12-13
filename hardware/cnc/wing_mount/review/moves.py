"""Review: per-move safety and load from the simulation records."""
import sys, numpy as np
S = '/private/tmp/claude-501/s/983004606397/scratchpad/'
f, sx, sy = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
r = np.load(S + f)['rec']
line, g, F, L, Lz, ax, ay, az, bx, by, bz, vol, dep = r.T
R = 3.175 / 2
print('== ', f, 'moves', len(r))
print('G0 meeting metal:', int(((g == 0) & (vol > 1e-4)).sum()), 'max vol', vol[g == 0].max())
print('G0 below Z0.5:', int(((g == 0) & (np.minimum(az, bz) < 0.5)).sum()))
# feeds
print('max F', F[g > 0].max(), 'Z-only moves max F', F[(g > 0) & (L < 1e-6) & (Lz > 0)].max())
zr = Lz / np.maximum(np.hypot(L, Lz), 1e-9)
zfeed = F * zr
print('max Z velocity component (G1)', round(zfeed[g > 0].max(), 1))
# extents
cut = g > 0
xlo = np.minimum(ax, bx) - R; xhi = np.maximum(ax, bx) + R; ylo = np.minimum(ay, by) - R; yhi = np.maximum(ay, by) + R
print('cutter X range', round(xlo.min(), 3), round(xhi.max(), 3), 'Y range', round(ylo.min(), 3), round(yhi.max(), 3), 'Z min', round(np.minimum(az, bz).min(), 3), 'Z max', np.maximum(az, bz).max())
low = np.minimum(az, bz) < 8.5     # anything at clamp height (8 tall clamps)
print('at Z<8.5: X', round(xlo[low].min(), 3), round(xhi[low].max(), 3), 'Y', round(ylo[low].min(), 3), round(yhi[low].max(), 3))
print('  clamp bands Y<6 or Y>%.1f entered by a move below Z8.5:' % (sy - 6), int(((ylo < 6) | (yhi > sy - 6))[low].sum()))
inmat = vol > 1e-5
print('cutting moves: X', round(xlo[inmat].min(), 3), round(xhi[inmat].max(), 3), 'Y', round(ylo[inmat].min(), 3), round(yhi[inmat].max(), 3))
# load: cross-section = vol / path length (3D)
P = np.hypot(L, Lz)
cs = np.where(P > 1e-6, vol / np.maximum(P, 1e-9), 0)
big = (vol > 1e-4)
print('max axial depth met by any move', round(dep.max(), 3), 'at line', int(line[np.argmax(dep)]))
for thr in [0.25, 0.4, 1.0, 1.7]:
    m = dep > thr
    print('  moves with depth >', thr, ':', int(m.sum()), 'feeds', np.unique(F[m]).tolist()[:8])
# straight plunges into metal: Z-dominant moves that remove metal
pl = (L < 0.05) & (Lz > 0) & (vol > 1e-4) & (bz < az)
print('plunge moves meeting metal:', int(pl.sum()), 'max depth', round(dep[pl].max(), 3) if pl.any() else 0, 'lines', line[pl][:10].astype(int).tolist())
# ramps steeper than 15 deg in metal
ang = np.degrees(np.arctan2(Lz, L))
st = (bz < az) & (vol > 1e-4) & (ang > 15) & (L >= 0.05)
print('descending moves steeper than 15 deg meeting metal:', int(st.sum()), 'max angle', round(ang[st].max(), 1) if st.any() else 0, 'lines', line[st][:10].astype(int).tolist())
# cross-section histogram by feed
for Fv in np.unique(F[big]):
    m = big & (F == Fv)
    print('  F%-5g moves %6d  max cross-section %.3f mm2  max depth %.3f  p99 cs %.3f' % (Fv, m.sum(), cs[m].max(), dep[m].max(), np.percentile(cs[m], 99)))
np.save(S + 'cs_' + f[:-4] + '.npy', np.c_[line, F, cs, dep, L, Lz, vol])
