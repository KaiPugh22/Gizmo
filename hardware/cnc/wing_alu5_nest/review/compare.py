"""Review: register each freed island against every STEP (R and L, 4 turns), then compare heights."""
import sys, os, numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import gsim as G
D = os.path.dirname(__file__)
st = np.load(os.path.join(D, sys.argv[1] if len(sys.argv) > 1 else 'sim_state.npz'))
top, bot, metal = st['top'], st['bot'], st['metal']
T = 5.0
th = np.clip(top - bot, 0, None) * metal
M = np.load(os.path.join(D, 'step_maps.npz'))
SH = 0.025
XX, YY, _ = G.blank()
CLAMPS = [(-6, 26, 0, 36), (-95, 94, -85, 100), (-68, 2, -62, 12)]
cl = np.zeros_like(metal)
for x0, y0, x1, y1 in CLAMPS:
    cl |= (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)
lab, n = ndi.label(th > 0.05)
frame = set(np.unique(lab[cl])) - {0}
def rot(k, x, y):
    return [(x, y), (-y, x), (-x, -y), (y, -x)][k % 4]
def sample(key, xs, ys):
    tp, bt, org = M[key + '_top'], M[key + '_bot'], M[key + '_org']
    i = np.round((xs - org[0]) / SH).astype(int); j = np.round((ys - org[1]) / SH).astype(int)
    ok = (i >= 0) & (i < tp.shape[0]) & (j >= 0) & (j < tp.shape[1])
    t = np.full(xs.shape, -np.inf); b = np.full(xs.shape, np.inf)
    t[ok] = tp[i[ok], j[ok]]; b[ok] = bt[i[ok], j[ok]]
    return t, b
def foot_centroid(key):
    tp, org = M[key + '_top'], M[key + '_org']
    I, J = np.nonzero(np.isfinite(tp))
    return np.array([org[0] + I.mean() * SH, org[1] + J.mean() * SH]), len(I) * SH * SH
results = []
for c in range(1, n + 1):
    if c in frame:
        continue
    m = lab == c
    area = m.sum() * G.H ** 2
    if area < 20:
        print('small loose island', c, 'area %.2f' % area, 'at X%.2f Y%.2f' % (XX[m].mean(), YY[m].mean()))
        continue
    I, J = np.nonzero(m)
    i0, i1, j0, j1 = I.min() - 12, I.max() + 13, J.min() - 12, J.max() + 13
    sl = (slice(i0, i1), slice(j0, j1))
    xs, ys = XX[sl], YY[sl]
    mm = m[sl]
    cen = np.array([xs[mm].mean(), ys[mm].mean()])
    best = None
    for key in ['capR', 'capL', 'rackR', 'rackL', 'leafR', 'leafL', 'clampR', 'clampL']:
        fc, fa = foot_centroid(key)
        if abs(fa - area) / fa > 0.15:
            continue
        for k in range(4):
            rc = np.array(rot(k, *fc))
            t0 = cen - rc
            bb = None
            for ddx in np.arange(-0.3, 0.301, 0.05):
                for ddy in np.arange(-0.3, 0.301, 0.05):
                    tx, ty = t0[0] + ddx, t0[1] + ddy
                    px, py = rot(-k, xs - tx, ys - ty)
                    tp, bt = sample(key, px, py)
                    f = np.isfinite(tp)
                    err = (f ^ mm).sum()
                    if bb is None or err < bb[0]:
                        bb = (err, tx, ty)
            if best is None or bb[0] < best[0]:
                best = (bb[0], key, k, bb[1], bb[2])
    err, key, k, tx, ty = best
    px, py = rot(-k, xs - tx, ys - ty)
    tp, bt = sample(key, px, py)
    f = np.isfinite(tp)
    tgt_top = tp - T; tgt_bot = bt - T
    core = ndi.binary_erosion(f, iterations=2)
    stop, sbot = top[sl], bot[sl]
    over_top = core & (stop < tgt_top - 0.03)
    over_bot = core & (sbot > tgt_bot + 0.03)
    under_top = core & (stop > tgt_top + 0.05)
    under_bot = core & (sbot < tgt_bot - 0.05)
    outside = ~ndi.binary_dilation(f, iterations=2) & mm
    missing = ndi.binary_erosion(f, iterations=2) & ~mm
    print('island %d area %.1f -> %s turn %d deg at (%.3f, %.3f), footprint XOR %d cells' % (c, area, key, 90 * k, tx, ty, err))
    print('   overcut top %d cells (max %.3f), overcut bottom %d (max %.3f), undercut top %d (max %.3f), undercut bottom %d (max %.3f), material outside the STEP %d, STEP area missing %d'
          % (over_top.sum(), (tgt_top - stop)[over_top].max() if over_top.any() else 0, over_bot.sum(), (sbot - tgt_bot)[over_bot].max() if over_bot.any() else 0,
             under_top.sum(), (stop - tgt_top)[under_top].max() if under_top.any() else 0, under_bot.sum(), (tgt_bot - sbot)[under_bot].max() if under_bot.any() else 0,
             outside.sum(), missing.sum()))
    # interior through-features: STEP has no material but inside the hull
    holes = ~f & ndi.binary_fill_holes(f)
    print('   STEP through-openings %d cells, of them with material left in the sim %d' % (holes.sum(), (holes & (stop - sbot > 0.02)).sum()))
    results.append(dict(island=c, key=key, k=k, t=(tx, ty), over_top=int(over_top.sum()), over_bot=int(over_bot.sum())))
    np.savez_compressed(os.path.join(D, 'cmp_%s.npz' % key), over_top=over_top, over_bot=over_bot, under_top=under_top,
                        under_bot=under_bot, tgt_top=tgt_top, tgt_bot=tgt_bot, stop=stop, sbot=sbot, f=f, i0=i0, j0=j0)
print('frame components', frame, 'total components', n)
