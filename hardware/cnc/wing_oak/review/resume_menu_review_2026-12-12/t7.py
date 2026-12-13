"""Exact check of the servo page line-42051 rapid: is any wood (above the plunge's end) inside the tool circle?"""
import sys, math, numpy as np
sys.path.insert(0, '.')
import gp
lines, moves, ev = gp.parse('/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_oak/nc/servo_caps/servo_caps_BOTTOM_page.cnc')
R = 3.175 / 2
ax, ay, zend = 28.6, 52.2, -6.138
# fine grid inside the plunge circle
g = np.arange(-R, R + 1e-9, 0.005)
GX, GY = np.meshgrid(ax + g, ay + g, indexing='ij')
inside = np.hypot(GX - ax, GY - ay) <= R
top = np.zeros_like(GX)            # wood top, 0 = raw bottom face
for mv in moves:
    if mv['line'] >= 42051: break
    if mv['x0'] is None or mv['tool'] is None: continue
    pts = [(mv['x0'], mv['y0'], mv['z0'])]
    if mv['mode'] in (2, 3):
        p, r = gp.arc_points(mv, 0.02); pts += p
    else:
        pts.append((mv['x'], mv['y'], mv['z']))
    for (x0, y0, z0), (x1, y1, z1) in zip(pts[:-1], pts[1:]):
        if min(z0, z1) > -0.4: continue
        if max(x0, x1) < ax - 2 * R or min(x0, x1) > ax + 2 * R or max(y0, y1) < ay - 2 * R or min(y0, y1) > ay + 2 * R: continue
        dx, dy = x1 - x0, y1 - y0; a = dx * dx + dy * dy
        fx, fy = x0 - GX, y0 - GY; c = fx * fx + fy * fy - R * R
        if a < 1e-14:
            m = c <= 0; zz = np.full_like(GX, min(z0, z1))
        else:
            b = fx * dx + fy * dy; disc = b * b - a * c; m = disc >= 0
            s = np.sqrt(np.where(m, disc, 0)); ta = np.maximum((-b - s) / a, 0); tb = np.minimum((-b + s) / a, 1)
            m &= ta <= tb
            zz = np.minimum(z0 + (z1 - z0) * ta, z0 + (z1 - z0) * tb)
        top = np.where(m, np.minimum(top, zz), top)
w = inside & (top > zend + 1e-6)
d = np.hypot(GX - ax, GY - ay)
print('points inside the tool circle with wood above the plunge end:', int(w.sum()), 'of', int(inside.sum()))
if w.any():
    print('highest wood there: %.3f; radial bite (R - nearest such point to the axis): %.3f mm' % (top[w].max(), R - d[w].min()))
    k = np.argmin(np.where(w, d, 9)); print('nearest at X%.3f Y%.3f' % (GX.flat[k], GY.flat[k]))
i = int(round((28.45 - (ax - R)) / 0.005)); j = int(round((50.75 - (ay - R)) / 0.005))
print('grid point', GX[i, j], GY[i, j], 'inside', inside[i, j], 'top', top[i, j])
