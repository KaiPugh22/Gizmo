import numpy as np, sys
sys.path.insert(0, '.')
import gsim as G
s = np.load('sim_state.npz'); top, bot, metal = s['top'], s['bot'], s['metal']
XX, YY, _ = G.blank()
H = 0.05
def seg_d(px, py, a, b):
    a = np.array(a, float); b = np.array(b, float); v = b - a
    t = np.clip(((px - a[0]) * v[0] + (py - a[1]) * v[1]) / (v @ v), 0, 1)
    return np.hypot(px - a[0] - t * v[0], py - a[1] - t * v[1])
outer = [((-100, 100), (0, 100)), ((0, 0), (0, 100)), ((-68, 0), (0, 0)), ((-100, 76), (-100, 100))]
notch = [((-100, 76), (-68, 76)), ((-68, 0), (-68, 76))]
for name, m in [('any cut', metal & (top < -0.01)), ('deeper than facing', metal & (top < -2.05)), ('setup-1 underside', metal & (bot > -4.99))]:
    px, py = XX[m], YY[m]
    do = min(seg_d(px, py, a, b).min() for a, b in outer)
    dn = [seg_d(px, py, a, b).min() for a, b in notch]
    print('%-20s nearest outer edge %.3f; notch top edge (Y76) %.3f; notch side edge (X-68) %.3f  (cell centres, +-0.025)' % (name, do, dn[0], dn[1]))
# which cut is nearest the notch top edge
m = metal & (top < -0.01)
d = seg_d(XX, YY, (-100, 76), (-68, 76)); d[~m] = 99
i = np.unravel_index(np.argmin(d), d.shape); print('nearest to notch top edge at X%.2f Y%.2f depth %.2f' % (XX[i], YY[i], top[i]))
d = seg_d(XX, YY, (-68, 0), (-68, 76)); d[~m] = 99
i = np.unravel_index(np.argmin(d), d.shape); print('nearest to notch side edge at X%.2f Y%.2f depth %.2f' % (XX[i], YY[i], top[i]))
