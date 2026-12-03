"""Offline check of the engraving pattern: every outline simple, none touching
another, all of them inside the ray. adsk is stubbed; numpy only."""
import math
import sys
import types

import numpy as np

for n in ('adsk', 'adsk.core', 'adsk.fusion'):
    sys.modules[n] = types.ModuleType(n)
sys.modules['adsk'].core = sys.modules['adsk.core']
sys.modules['adsk'].fusion = sys.modules['adsk.fusion']
g = {}
exec(open(sys.argv[1]).read(), g)


def inside(pts, poly):
    x, y = pts[:, 0][:, None], pts[:, 1][:, None]
    x0, y0 = poly[:, 0][None, :], poly[:, 1][None, :]
    x1, y1 = np.roll(poly[:, 0], -1)[None, :], np.roll(poly[:, 1], -1)[None, :]
    cond = (y0 > y) != (y1 > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
    return (np.sum(cond & (x < xi), axis=1) % 2) == 1


def seg_dist(pts, poly):
    a = poly[None, :, :]
    b = np.roll(poly, -1, axis=0)[None, :, :]
    p = pts[:, None, :]
    ab = b - a
    t = np.clip(((p - a) * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12), 0, 1)
    q = a + t[..., None] * ab
    return np.sqrt(((p - q) ** 2).sum(-1)).min()


def dense(poly, step=0.05):
    out = []
    for a, b in zip(poly, np.roll(poly, -1, axis=0)):
        k = max(1, int(np.hypot(*(b - a)) / step))
        for i in range(k):
            out.append(a + (b - a) * i / k)
    return np.array(out)


def self_cross(poly):
    n = len(poly)
    a, b = poly, np.roll(poly, -1, axis=0)

    def ccw(p, q, r):
        return (r[..., 1] - p[..., 1]) * (q[..., 0] - p[..., 0]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0])

    hits = 0
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            d1, d2 = ccw(a[i], b[i], a[j]), ccw(a[i], b[i], b[j])
            d3, d4 = ccw(a[j], b[j], a[i]), ccw(a[j], b[j], b[i])
            if d1 * d2 < 0 and d3 * d4 < 0:
                hits += 1
    return hits


for kind in ("straight", "diagonal"):
    tab, holes, start, ang, s_ring, ring = g['arm_layout'](kind)
    L = s_ring - g['RING_END']
    polys = [np.array(p, dtype=float) for p in g['engraving_polygons'](L)]
    c, up, lo, tan = g['ray_points'](L, 200)
    outline = np.array(up + lo[::-1])
    worst_edge, crossings, worst_gap = 1e9, 0, 1e9
    for p in polys:
        crossings += self_cross(p)
        d = dense(p)
        if not inside(d, outline).all():
            worst_edge = -1.0
        worst_edge = min(worst_edge, seg_dist(d, outline))
    for i in range(len(polys)):
        di = dense(polys[i], 0.1)
        for j in range(i + 1, len(polys)):
            if inside(di, polys[j]).any() or inside(dense(polys[j], 0.1), polys[i]).any():
                worst_gap = -1.0
                print("   OVERLAP between figures", i, j)
            else:
                worst_gap = min(worst_gap, seg_dist(di, polys[j]))
    area = 0.0
    for p in polys:
        x, y = p[:, 0], p[:, 1]
        area += abs((x * np.roll(y, -1) - np.roll(x, -1) * y).sum()) / 2
    w = [math.hypot(u[0] - l[0], u[1] - l[1]) for u, l in zip(up, lo)]
    print("%-9s ray %.1f long, %.1f..%.1f wide (min %.2f): %d figures, %d segments, self-crossings %d, "
          "nearest to the ray's edge %.2f mm, nearest two figures %.2f mm, engraved area %.1f mm2" % (
              kind, L, w[0], w[-1], min(w), len(polys), sum(len(p) for p in polys), crossings,
              worst_edge, worst_gap, area))
