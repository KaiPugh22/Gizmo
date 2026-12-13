"""Review: z-buffer each part STEP (top = highest surface, bot = lowest) on a 0.025 grid in the STEP's own frame.
Independent of the builder's code. Writes review/step_maps.npz."""
import numpy as np, sys, os
from build123d import import_step
ROOT = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step/'
H = 0.025
NAMES = dict(capR='cap.step', capL='left/cap_L.step', rackR='rack_plate.step', rackL='left/rack_plate_L.step',
             leafR='leaf_alu.step', leafL='left/leaf_alu_L.step', clampR='cassette_clamp.step',
             clampL='left/cassette_clamp_L.step')
out = {}
for key, fn in NAMES.items():
    s = import_step(ROOT + fn)
    v, t = s.tessellate(0.002, 0.05)
    V = np.array([(p.X, p.Y, p.Z) for p in v]); T = np.array(t)
    b = V.min(0), V.max(0)
    x0, y0 = np.floor(b[0][:2] / H) * H - 2 * H
    nx, ny = int((b[1][0] - x0) / H) + 4, int((b[1][1] - y0) / H) + 4
    top = np.full((nx, ny), -np.inf); bot = np.full((nx, ny), np.inf)
    for tri in T:
        P = V[tri]
        a, bb, c = P
        den = (bb[1] - c[1]) * (a[0] - c[0]) + (c[0] - bb[0]) * (a[1] - c[1])
        if abs(den) < 1e-12:
            continue
        i0 = max(int(np.floor((P[:, 0].min() - x0) / H)), 0); i1 = min(int(np.ceil((P[:, 0].max() - x0) / H)), nx - 1)
        j0 = max(int(np.floor((P[:, 1].min() - y0) / H)), 0); j1 = min(int(np.ceil((P[:, 1].max() - y0) / H)), ny - 1)
        X, Y = np.meshgrid(x0 + np.arange(i0, i1 + 1) * H, y0 + np.arange(j0, j1 + 1) * H, indexing='ij')
        l1 = ((bb[1] - c[1]) * (X - c[0]) + (c[0] - bb[0]) * (Y - c[1])) / den
        l2 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / den
        l3 = 1 - l1 - l2
        m = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
        if not m.any():
            continue
        z = l1 * a[2] + l2 * bb[2] + l3 * c[2]
        sl = (slice(i0, i1 + 1), slice(j0, j1 + 1))
        top[sl] = np.where(m, np.maximum(top[sl], z), top[sl])
        bot[sl] = np.where(m, np.minimum(bot[sl], z), bot[sl])
    out[key + '_top'] = top; out[key + '_bot'] = bot; out[key + '_org'] = np.array([x0, y0])
    inside = np.isfinite(top)
    print(key, fn, top.shape, 'area %.2f' % (inside.sum() * H * H), 'top range', np.nanmax(np.where(inside, top, np.nan)),
          'vol %.1f vs %.1f' % (np.where(inside, top - bot, 0).sum() * H * H, s.volume))
np.savez_compressed(os.path.join(os.path.dirname(__file__), 'step_maps.npz'), **out)
