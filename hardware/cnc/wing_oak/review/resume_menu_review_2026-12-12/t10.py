import sys, math
sys.path.insert(0, '.')
import gp
P = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_oak/nc/'
def segd(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0; a = dx * dx + dy * dy
    t = 0 if a < 1e-14 else max(0, min(1, ((px - x0) * dx + (py - y0) * dy) / a))
    return math.hypot(x0 + dx * t - px, y0 + dy * t - py), t
for job, prog, tx, ty, a, b in (('blocks', 'TOP', 16.9, 16.9, 314, 898), ('blocks', 'TOP', 16.9, 121.0, 899, 1479), ('servo_caps', 'TOP', 28.3, 18.6, 209, 1393), ('blocks', 'BOTTOM_page', 22.6, 88.1, 7737, 14340), ('servo_caps', 'TOP', 34.2, 60.7, 11557, 12088), ('blocks', 'TOP', 13.5, 87.1, 2702, 3093)):
    lines, moves, ev = gp.parse(P + '%s/%s_%s.cnc' % (job, job, prog))
    hits = []
    for mv in moves:
        if not (a <= mv['line'] <= b) or mv['x0'] is None or mv['mode'] not in (1, 0): continue
        d, t = segd(tx, ty, mv['x0'], mv['y0'], mv['x'], mv['y'])
        z = mv['z0'] + (mv['z'] - mv['z0']) * t
        if d < 1.55 and z < -0.6:
            hits.append((mv['line'], mv['raw'].strip(), round(d, 2), round(z, 3)))
    hits.sort(key=lambda h: h[3])
    print('%s %s touch X%.1f Y%.1f: %d moves in lines %d-%d pass within 1.55 mm of it (the bit covers it) below the faced face; first at line %s; deepest: %s' % (job, prog, tx, ty, len(hits), a, b, min(h[0] for h in hits) if hits else None, hits[0] if hits else None))
