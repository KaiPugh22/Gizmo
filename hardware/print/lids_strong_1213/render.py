"""Quick shaded renders of meshes (numpy z-buffer rasteriser, no GUI).  render(meshes, view, box, out)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, meshlib as ml
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
def look(az, el):
    a, e = np.radians(az), np.radians(el)
    f = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])      # toward the viewer
    up = np.array([0, 0, 1.0]) if abs(e) < np.radians(80) else np.array([0, 1.0, 0])
    r = np.cross(up, f); r /= np.linalg.norm(r); u = np.cross(f, r)
    return np.array([r, u, f])
def raster(items, M, box, px=900):
    """items: list of (triangles, rgb).  box: (u0, u1, v0, v1) in view coords."""
    u0, u1, v0, v1 = box
    W = px; H = int(px * (v1 - v0) / (u1 - u0))
    Z = np.full((H, W), -np.inf); C = np.ones((H, W, 3))
    L = np.array([0.4, 0.5, 0.75]); L /= np.linalg.norm(L)
    for T, col in items:
        P = T @ M.T
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
        sh = 0.35 + 0.65 * np.abs(n @ L)
        X = (P[..., 0] - u0) / (u1 - u0) * W; Y = (v1 - P[..., 1]) / (v1 - v0) * H
        for k in range(len(P)):
            xs, ys, zs = X[k], Y[k], P[k, :, 2]
            x0, x1 = int(max(np.floor(xs.min()), 0)), int(min(np.ceil(xs.max()), W - 1))
            y0, y1 = int(max(np.floor(ys.min()), 0)), int(min(np.ceil(ys.max()), H - 1))
            if x0 > x1 or y0 > y1: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(d) < 1e-12: continue
            a = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
            b = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
            c = 1 - a - b
            m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
            if not m.any(): continue
            z = a * zs[0] + b * zs[1] + c * zs[2]
            sub = Z[y0:y1 + 1, x0:x1 + 1]
            upd = m & (z > sub)
            sub[upd] = z[upd]
            C[y0:y1 + 1, x0:x1 + 1][upd] = np.array(col) * sh[k]
    return C
