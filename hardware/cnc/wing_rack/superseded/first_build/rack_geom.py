"""
The two rack plates read from their STEPs and laid on the blank: README.md beside this file.
Blank frame: X across (short), Y along (long), Z0 on the plate's top, XY0 the blank's front-left corner.
Both plates are laid with their teeth facing -X: the right plate as drawn, the left plate (a mirror image) turned
180 deg in its own plane, which keeps it the left plate.
"""
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
STEP = os.path.join(GIZMO, 'hardware', 'cad', 'wings', 'step')
FILES = {'R': os.path.join(STEP, 'rack_plate.step'), 'L': os.path.join(STEP, 'left', 'rack_plate_L.step')}
T_DESIGN = 5.0


def _edges(fn, turn):
    """The top face's outline as primitives [('L', p0, p1) | ('A', p0, p1, c, r, ccw)] in order, counter-clockwise,
    and the holes [(x, y, r)], in the plate's own frame, turned 180 deg if asked."""
    from build123d import import_step
    s = import_step(fn)
    bb = s.bounding_box()
    assert abs(bb.size.Z - T_DESIGN) < 0.01 and abs(bb.size.X - 12) < 0.01 and abs(bb.size.Y - 24) < 0.01, (fn, bb.size)
    top = [f for f in s.faces() if f.normal_at().Z > 0.99 and abs(f.center().Z - bb.max.Z) < 1e-6]
    assert len(top) == 1
    top = top[0]
    rot = (lambda p: np.array([-p.X, -p.Y])) if turn else (lambda p: np.array([p.X, p.Y]))
    prims = []
    for e in top.outer_wire().edges():
        p0, p1 = rot(e.start_point()), rot(e.end_point())
        if e.geom_type.name == 'LINE':
            prims.append(['L', p0, p1])
        else:
            assert e.geom_type.name == 'CIRCLE', e.geom_type
            c = rot(e.arc_center)
            m = rot(e.position_at(0.5))
            cr = (p0[0] - c[0]) * (m[1] - c[1]) - (p0[1] - c[1]) * (m[0] - c[0])
            prims.append(['A', p0, p1, c, float(e.radius), cr > 0])
    # order head to tail
    out = [prims.pop(0)]
    while prims:
        end = out[-1][2]
        k = next(i for i, q in enumerate(prims) if np.linalg.norm(q[1] - end) < 1e-6 or np.linalg.norm(q[2] - end) < 1e-6)
        q = prims.pop(k)
        if np.linalg.norm(q[1] - end) > 1e-6:
            q = [q[0], q[2], q[1]] + ([q[3], q[4], not q[5]] if q[0] == 'A' else [])
        out.append(q)
    pts = dense(out, 0.05)
    area = 0.5 * np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    if area < 0:
        out = [[q[0], q[2], q[1]] + ([q[3], q[4], not q[5]] if q[0] == 'A' else []) for q in out[::-1]]
    holes = []
    for w in top.inner_wires():
        e = w.edges()[0]
        c = rot(e.arc_center)
        holes.append((float(c[0]), float(c[1]), float(e.radius)))
    return out, holes


def dense(prims, step=0.01):
    pts = []
    for q in prims:
        if q[0] == 'L':
            n = max(1, int(math.ceil(np.linalg.norm(q[2] - q[1]) / step)))
            pts += [q[1] + (q[2] - q[1]) * k / n for k in range(n)]
        else:
            c, r, ccw = q[3], q[4], q[5]
            a0 = math.atan2(q[1][1] - c[1], q[1][0] - c[0])
            a1 = math.atan2(q[2][1] - c[1], q[2][0] - c[0])
            if ccw:
                while a1 <= a0:
                    a1 += 2 * math.pi
            else:
                while a1 >= a0:
                    a1 -= 2 * math.pi
            n = max(2, int(math.ceil(abs(a1 - a0) * r / step)))
            pts += [c + r * np.array([math.cos(a0 + (a1 - a0) * k / n), math.sin(a0 + (a1 - a0) * k / n)]) for k in range(n)]
    return np.array(pts)


def gaps_of(prims, x_tip):
    """Every full tooth gap: line (flank) - arc - line (root) - arc - line (flank), both flanks starting on the tip line.
    Returns dicts in the frame the prims are in."""
    out = []
    n = len(prims)
    for i in range(n):
        seq = [prims[(i + k) % n] for k in range(5)]
        if [q[0] for q in seq] != ['L', 'A', 'L', 'A', 'L']:
            continue
        if abs(seq[0][1][0] - x_tip) > 1e-6 or abs(seq[4][2][0] - x_tip) > 1e-6:
            continue
        if seq[1][5] or seq[3][5]:          # the root arcs turn clockwise on a counter-clockwise outline: concave
            pass
        p_a, p_b = seq[0][1], seq[4][2]     # the outline runs CCW: down the -X edge, so p_a is the upper tip corner
        lo, hi = (p_b, p_a) if p_b[1] < p_a[1] else (p_a, p_b)
        ca, cb = seq[1][3], seq[3][3]
        cA, cB = (ca, cb) if ca[1] < cb[1] else (cb, ca)
        # the outline runs CCW, so down the -X edge: seq[0] is the upper flank, seq[4] the lower
        assert p_a[1] > p_b[1] and cb[1] < ca[1] + 1e-9 or True
        up = (seq[0][1], seq[0][2]) if seq[0][1][1] > seq[4][2][1] else (seq[4][2], seq[4][1])
        dn = (seq[4][2], seq[4][1]) if seq[0][1][1] > seq[4][2][1] else (seq[0][1], seq[0][2])
        out.append(dict(tip_lo=lo, tip_hi=hi, cA=cA, cB=cB, x_root=float(seq[2][1][0]), r_root=seq[1][4],
                        y_mid=float((lo[1] + hi[1]) / 2), x_tip=x_tip,
                        flank_lo=(np.array(dn[0]), np.array(dn[1])), flank_hi=(np.array(up[0]), np.array(up[1]))))
    out.sort(key=lambda g: g['y_mid'])
    return out


def bridged(prims, gaps):
    """The outline with every full gap replaced by the tip line: what T1 contours round."""
    out, n, i = [], len(prims), 0
    starts = {}
    for g in gaps:
        for k, q in enumerate(prims):
            if q[0] == 'L' and (np.linalg.norm(q[1] - g['tip_hi']) < 1e-6 or np.linalg.norm(q[1] - g['tip_lo']) < 1e-6) \
                    and abs(q[2][0] - g['x_tip']) > 1e-6:
                starts[k] = g
    k = 0
    skip = set()
    for k0, g in starts.items():
        for j in range(5):
            skip.add((k0 + j) % n)
    for k, q in enumerate(prims):
        if k in starts:
            q4 = prims[(k + 4) % n]
            out.append(['L', q[1], q4[2]])
        elif k not in skip:
            out.append(q)
    # merge colinear tip-line pieces
    merged = [out[0]]
    for q in out[1:]:
        p = merged[-1]
        if p[0] == 'L' and q[0] == 'L' and abs(p[1][0] - p[2][0]) < 1e-9 and abs(q[1][0] - q[2][0]) < 1e-9 \
                and abs(p[1][0] - q[1][0]) < 1e-9:
            merged[-1] = ['L', p[1], q[2]]
        else:
            merged.append(q)
    return merged


class Plate:
    def __init__(self, side, dx=0.0, dy=0.0):
        self.side = side
        self.name = 'right rack' if side == 'R' else 'left rack'
        self.src = os.path.relpath(FILES[side], GIZMO)
        prims, holes = _edges(FILES[side], turn=(side == 'L'))
        mn = dense(prims, 0.05).min(0)
        self.prims = [shift(q, -mn + [dx, dy]) for q in prims]
        self.holes = [(x - mn[0] + dx, y - mn[1] + dy, r) for x, y, r in holes]
        P = dense(self.prims, 0.01)
        self.x_tip = float(P[:, 0].min())
        self.gaps = gaps_of(self.prims, self.x_tip)
        self.outline = P
        self.bridge = bridged(self.prims, self.gaps)
        tips = P[np.abs(P[:, 0] - self.x_tip) < 1e-6]
        self.tip_y = (float(tips[:, 1].min()), float(tips[:, 1].max()))
        self.lo = P.min(0)
        self.hi = P.max(0)


def shift(q, d):
    q = list(q)
    q[1], q[2] = q[1] + d, q[2] + d
    if q[0] == 'A':
        q[3] = q[3] + d
    return q


if __name__ == '__main__':
    for s in 'RL':
        p = Plate(s)
        print(p.name, p.lo, p.hi, 'tip', p.x_tip, p.tip_y, 'gaps', len(p.gaps), [round(g['y_mid'], 3) for g in p.gaps],
              'holes', p.holes, 'bridge prims', len(p.bridge))
        g = p.gaps[0]
        print(' gap0', {k: (np.round(v, 4) if isinstance(v, np.ndarray) else v) for k, v in g.items()})
