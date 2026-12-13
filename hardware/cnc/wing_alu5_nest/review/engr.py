import numpy as np, json, sys, math
sys.path.insert(0, '.')
import gsim as G
from matplotlib.path import Path
a = np.load('sim_state.npz'); b = np.load('sim_state_no2d.npz')
XX, YY, _ = G.blank()
eng = (b['top'] - a['top']) > 0.005
depth = np.where(eng, -a['top'], 0)
J = json.load(open('/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/engraving/cap_front.json'))
k, t = 3, (-49.251, 20.243)     # from compare.py's registration of the cut cap against cap.step
def xf(p):
    x, y = p[0], p[1]
    r = [(x, y), (-y, x), (-x, -y), (y, -x)][k]
    return (r[0] + t[0], r[1] + t[1])
print('engraved area %.1f mm2 (json says %.1f), deepest %.3f' % (eng.sum() * 0.0025, J['checks']['cut_area_mm2'], depth.max()))
star = np.array([xf(p) for p in J['fills'][0][:-1]])
inside = Path(star).contains_points(np.c_[XX.ravel(), YY.ravel()]).reshape(XX.shape)
print('star: mean depth inside %.3f (json fill 0.45), min %.3f' % (depth[inside].mean(), depth[inside].min()))
reach = np.zeros_like(eng)
from scipy import ndimage as ndi
d_star = ndi.distance_transform_edt(~inside) * 0.05
reach |= d_star <= 0.45 * math.tan(math.radians(15)) + 0.15 + 0.05
errs = []
for s in J['strokes']:
    P = np.array([xf(p) for p in s]); Dp = np.array([p[2] for p in s])
    for (p, q), dd in zip(zip(P[:-1], P[1:]), Dp[:-1]):
        v = q - p; L2 = v @ v
        tt = np.clip(((XX - p[0]) * v[0] + (YY - p[1]) * v[1]) / L2, 0, 1)
        dist = np.hypot(XX - p[0] - tt * v[0], YY - p[1] - tt * v[1])
        reach |= dist <= dd * math.tan(math.radians(15)) + 0.15 + 0.05
    for p, dd in zip(P, Dp):
        i = int((p[0] - G.X0) / 0.05); j = int((p[1] - G.Y0) / 0.05)
        errs.append(depth[i - 1:i + 2, j - 1:j + 2].max() - dd)
print('engraved cells outside the json shapes (with the V width):', (eng & ~reach).sum())
print('stroke points: sim depth - json depth: min %.3f max %.3f' % (min(errs), max(errs)))
