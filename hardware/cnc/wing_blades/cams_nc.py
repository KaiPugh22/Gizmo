"""
The crown wings' cam plates (three per wing, the left set mirrored) in 2.0 mm 6061, for the Z1. One setup, top face up,
the programs run in order on the same zero. README.md beside this file, "Cam plates".

    ~/.local/share/crown-cad/bin/python -I cams_nc.py --sheet 100 130                 # all six: build, then check
    ~/.local/share/crown-cad/bin/python -I cams_nc.py --plates "right leading,left leading" --sheet 100 60 --name lead

--sheet X Y is the stock's size along X and along Y, as it lies on the bed. The plates go in rows across its short side
and fill along its long side; --left puts them at the start of the long side (front or left end), the spare in one
piece at the far end for clamps.

The plates come straight from hardware/cad/wings/step/cam_*.step and step/left/cam_*_L.step, so the programs follow the
design: her cam slot (3.5 wide, kept exactly), two 6.4 guide slots, two bolt holes (plate 0, leading: 3.0, a close fit
on the stack bolts' shanks, nothing threaded; plates 1 and 2: 3.4 clear) and the R3 outline. Nothing here talks to the
machine.

Plate 0's 3.0 holes are smaller than T1, so T9 (2.0 corn) bores them with a very light helix first, out of the hole every
0.5 for the chips (--hole3 bore, the default since 2026-12-13), or T2 marks them for a 3.0 hand drill (--hole3 mark). No
program threads anything: Kai has no taps (2026-12-10), and the old program B (T9 pilots + T17 threads) is no longer
written. README "Cam plates". After every M6 the first move is G0 X.. Y.. Z20: nothing moves in Z over the tool setter.
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blades_nc as B                              # noqa: E402  shared T1/T2/T9 settings, the helix op, checks
from blades_nc import BP, H, W, GIZMO, R1          # noqa: E402
from build123d import Axis, Kind, Location, import_step  # noqa: E402

STEP = os.path.join(GIZMO, 'hardware', 'cad', 'wings', 'step')
OUT = os.path.join(HERE, 'nc')
REPORTS = HERE                     # where sheet_<name>.png and check_<name>.json go (--out moves both, for trials)
PROG = {}
NAMES = W.RIB_NAMES                # leading, middle, lower: cam plates 0, 1, 2
CLAMP, CLAMP_BAND, CLAMP_CLEAR, EDGE_X = 'y', 5.0, 3.5, 4.2      # as blades_nc: --clamp y|x|tape, --band, --edge
GAP = B.GAP                        # 9.2 outline to outline: two 3.175 channels and a 2.85 web, the waste stays one piece
PAD = 2 * R1 + B.STOCK + 0.05      # outline to the cutter's far edge in the roughing channel, plus a hair
ALIGN = 'centre'
Z_START = 0.1                      # inner features ramp from just over the top (the sheet may be 2.05), not from 0.5
# The cam slot is 3.5 and T1 3.175: 0.16 a side. A gentle zigzag ramp along the slot's centre line, then one climb lap.
CAM_STEP, F_CAM = 0.25, 400
GUIDE_LAP = 0.5                    # guide slots (6.4): a ramp of 0.5 a lap round the loop, like the blade outlines
PILOT_MAX = 2 * R1                 # bolt holes smaller than T1 (plate 0's 3.0): T9 bores them, or T2 marks them
HOLE3 = 'bore'                     # 'bore': T9 helix through (default, 2026-12-13); 'mark': T2 mark, drill 3.0 by hand
T9_LIFT = 0.5                      # T9 comes out of the 3.0 bore for the chips every 0.5 deep, as stack_nc's bores22
T9_BACK = 0.2                      # and feeds back down the open bore to this far over the depth it left
POST_M6_Z = 15.0                   # after M6 nothing moves in Z before the first XY move, which carries the Z (oak rule)
TILT = 0.0                         # deg each plate is turned first; 'auto': the turn with the smallest footprint (--thin)
STOCK_POLY = None                  # --stock-poly: a stock that is not a rectangle (Kai's L offcut, 2026-12-13), as its
#                                    corners from XY0; --sheet becomes its bounding box and every cut is checked inside it


def set_out(prefix, has_pilots):
    sub = os.path.join(OUT, prefix)
    PROG.clear()
    t2 = ('holes3_' if HOLE3 == 'bore' else 'marks_') if has_pilots else ''
    tools = ('T9_T1' if HOLE3 == 'bore' else 'T2_T1') if has_pilots else 'T1'
    PROG['A'] = os.path.join(sub, '%s_A_%sbores_slots_%s.cnc' % (prefix, t2, tools))
    PROG['C'] = os.path.join(sub, '%s_C_outlines_LAST_T1.cnc' % prefix)
    PROG['ALL'] = os.path.join(sub, '%s_ALL_IN_ONE_%sslots_outlines_%s.cnc' % (prefix, t2, tools))


def kind(e):
    return str(e.geom_type).split('.')[-1]


# ---------------------------------------------------------------------------------------------------------------
# The plates, their features, and where they sit
# ---------------------------------------------------------------------------------------------------------------
def min_area_angle(face):
    """The turn (deg, within +-45) that gives the plate the smallest bounding rectangle: square to one of its hull's
    edges. Kai, 2026-12-09: one thin footprint per part, for nesting by hand on a big plate."""
    from scipy.spatial import ConvexHull
    pts = np.array(W.wire_points(face.outer_wire(), 0.05))
    h = pts[ConvexHull(pts).vertices]
    m = 2 * (0.5 + PAD) + 0.5                       # what the thin footprint adds round the plate

    def area(t):
        q = B.rot2(h, t)
        return (np.ptp(q[:, 0]) + m) * (np.ptp(q[:, 1]) + m)
    best = min(((area(t), abs(t), t) for t in ((-math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + 45) % 90 - 45
                                               for a, b in zip(h, np.roll(h, -1, 0)))), default=(area(0), 0, 0))
    return float(best[2]) if best[0] < 0.97 * area(0.0) else 0.0      # square unless a turn saves 3% or more


def plate_defs(names=None):
    out = []
    for side in ('R', 'L'):
        for i, n in enumerate(NAMES):
            name = '%s %s' % ('right' if side == 'R' else 'left', n)
            if names and name not in names:
                continue
            fn = os.path.join(STEP, 'cam_%s.step' % n) if side == 'R' else os.path.join(STEP, 'left', 'cam_%s_L.step' % n)
            s = import_step(fn)
            top = s.faces().sort_by(Axis.Z)[-1]
            face = top.moved(Location((0, 0, -top.center().Z)))
            tilt = min_area_angle(face) if TILT == 'auto' else float(TILT)
            if tilt:
                face = face.rotate(Axis.Z, tilt)
            out.append(dict(name=name, idx=i, side=side, src=os.path.relpath(fn, GIZMO), tilt=tilt,
                            design_thick=round(s.bounding_box().size.Z, 3), face=face))
    if names:
        missing = set(names) - {p['name'] for p in out}
        if missing:
            raise SystemExit('no such plate: %s (names are "right leading" ... "left lower")' % ', '.join(sorted(missing)))
    return out


def features(F):
    """The placed face's inner wires: bolt holes (one circle each), the cam slot (B-spline sides, circle ends) and the
    two guide slots (straight-sided polygons)."""
    holes, guides, cams = [], [], []
    for w in F.inner_wires():
        ks = {kind(e) for e in w.edges()}
        if len(w.edges()) == 1 and ks == {'CIRCLE'}:
            e = w.edges()[0]
            holes.append(((e.arc_center.X, e.arc_center.Y), 2 * e.radius))
        elif 'BSPLINE' in ks:
            cams.append(w)
        else:
            guides.append(w)
    assert len(holes) == 2 and len(guides) == 2 and len(cams) == 1, (len(holes), len(guides), len(cams))
    return holes, guides, cams[0]


def inward(w, d):
    """An inner wire offset by d into its opening, whichever way the wire runs."""
    a, b = (BP.wire_prims(w.offset_2d(sd, kind=Kind.ARC)) for sd in (d, -d))
    return B.no_slivers(a if abs(BP.signed_area(a)) < abs(BP.signed_area(b)) else b)


def dp(pts, tol):
    """Douglas-Peucker: the polyline's points kept within tol."""
    pts = np.asarray(pts, float)
    keep = np.zeros(len(pts), bool)
    keep[[0, -1]] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        p, q = pts[a], pts[b]
        d = q - p
        L = math.hypot(*d)
        seg = pts[a + 1:b] - p
        dist = np.abs(seg[:, 0] * d[1] - seg[:, 1] * d[0]) / L if L > 1e-12 else np.hypot(seg[:, 0], seg[:, 1])
        k = int(np.argmax(dist))
        if dist[k] > tol:
            keep[a + 1 + k] = True
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    return pts[keep]


def cam_slot(w):
    """Her slot is a constant-width band (3.5) round a gentle centre curve, closed by two R1.75 ends. Returns the centre
    line (end centre to end centre) and T1's climb finishing loop (counter-clockwise, the band +-0.1625 round it),
    both exact offsets of her B-spline sides, kept to 0.0005."""
    ends = [e for e in w.edges() if kind(e) == 'CIRCLE']
    sides = [e for e in w.edges() if kind(e) == 'BSPLINE']
    assert len(ends) == 2 and len(sides) == 2
    half = ends[0].radius
    assert abs(ends[1].radius - half) < 1e-4 and half > R1 + 0.05, half
    ca, cb = [np.array([e.arc_center.X, e.arc_center.Y]) for e in ends]
    e = sides[0]
    T = np.linspace(0, 1, max(400, int(e.length / 0.02)) + 1)
    P = np.array([(p.X, p.Y) for p in (e.position_at(t) for t in T)])
    Tg = np.array([(v.X, v.Y) for v in (e.tangent_at(t) for t in T)])
    N = np.c_[-Tg[:, 1], Tg[:, 0]] / np.hypot(Tg[:, 0], Tg[:, 1])[:, None]
    m = len(P) // 2
    other = np.array([(p.X, p.Y) for p in (sides[1].position_at(t) for t in np.linspace(0, 1, 4001))])
    if np.hypot(*(other - (P[m] + 2 * half * N[m])).T).min() > np.hypot(*(other - (P[m] - 2 * half * N[m])).T).min():
        N = -N
    C = P + half * N
    if np.hypot(*(C[0] - cb)) < np.hypot(*(C[0] - ca)):
        P, N, C = P[::-1], N[::-1], C[::-1]
    for c, q in ((ca, C[0]), (cb, C[-1])):
        assert np.hypot(*(c - q)) < 0.002, 'cam slot centre line misses an end centre by %.4f' % np.hypot(*(c - q))
    C[0], C[-1] = ca, cb
    width = np.hypot(*(other[None, :, :] - (P[::25])[:, None, :]).transpose(2, 0, 1)).min(1)
    a_side = dp(P + R1 * N, 0.0005)
    b_side = dp(P + (2 * half - R1) * N, 0.0005)
    cl = dp(C, 0.0005)

    def cap(p0, p1, c, outward):
        r0 = np.asarray(p0) - c
        ccw = float(np.dot([-r0[1], r0[0]], outward)) > 0
        return BP.Prim('A', tuple(p0), tuple(p1), tuple(c), ccw)
    loop = [BP.Prim('L', a_side[k], a_side[k + 1]) for k in range(len(a_side) - 1)]
    loop.append(cap(a_side[-1], b_side[-1], cb, cb - cl[-2]))
    loop += [BP.Prim('L', b_side[k], b_side[k - 1]) for k in range(len(b_side) - 1, 0, -1)]
    loop.append(cap(b_side[0], a_side[0], ca, ca - cl[1]))
    loop = B.no_slivers(loop)
    return dict(centre=cl, loop=loop, ends=(tuple(ca), tuple(cb)), half=half,
                width_min=round(float(width.min()), 4), width_max=round(float(width.max()), 4),
                length=round(float(np.hypot(*np.diff(cl, axis=0).T).sum()), 2))


def nest(plates, U):
    """Bottom-left fill in a local frame: u across the stock's short side (U usable for outline points), v along its
    long side. Each plate tries the four quarter turns and a few u positions, slides down in v until GAP from every
    plate already placed, then left in u; the one that keeps the run along v shortest wins. Returns (rot, tu, tv) per
    plate (local = rot2(p, rot) + t), the extent and the least gap."""
    from scipy.spatial import cKDTree
    g = GAP + 0.05
    placed, trees, out = [], [], []

    def gap(q):
        return min((t.query(q)[0].min() for t in trees), default=float('inf'))

    def slide(q, ax, lo, hi):
        """The least offset along ax in [lo, hi] at which q is g clear of everything (hi assumed clear)."""
        sh = np.zeros(2)
        sh[ax] = lo
        if gap(q + sh) >= g:
            return lo
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            sh[ax] = mid
            if gap(q + sh) >= g:
                hi = mid
            else:
                lo = mid
            if hi - lo < 0.01:
                break
        return hi
    for p in plates:
        pts0 = np.array(W.wire_points(p['face'].outer_wire(), 0.25))
        best = None
        for rot in (0, 90, 180, 270):
            q0 = B.rot2(pts0, rot)
            q0 = q0 - q0.min(0)
            if q0[:, 0].max() > U + 1e-6:
                continue
            top = max((pp[:, 1].max() for pp in placed), default=0.0)
            for u in sorted({0.0} | {float(pp[:, 0].max() + g) for pp in placed}):
                if u + q0[:, 0].max() > U + 1e-6:
                    continue
                q = q0 + [u, 0]
                v = slide(q, 1, 0.0, top + g + 1.0)
                q = q + [0, v]
                du = slide(q - [u, 0], 0, 0.0, u) if u > 0 else 0.0
                q = q0 + [du, v]
                v2 = slide(q - [0, v], 1, 0.0, v) if v > 0 else 0.0
                q = q0 + [du, v2]
                score = (round(q[:, 1].max(), 2), du)                  # lowest top first, then leftmost
                if best is None or score < best[0]:
                    best = (score, rot, q)
        if best is None:
            raise SystemExit('%s is wider than the stock across (%.1f usable)' % (p['name'], U))
        _, rot, q = best
        placed.append(q)
        trees.append(cKDTree(q))
        p0 = B.rot2(pts0, rot)
        out.append((rot, float(q[:, 0].min() - p0[:, 0].min()), float(q[:, 1].min() - p0[:, 1].min())))
    ext = (max(pp[:, 0].max() for pp in placed), max(pp[:, 1].max() for pp in placed))
    return out, ext


def best_nest(plates, U):
    """nest() for a few plate orders (as given, right and left of each plate side by side, biggest first); the
    shortest run along the long side wins."""
    import itertools
    orders = [list(plates), sorted(plates, key=lambda p: (p['idx'], p['side'] != 'R')),
              sorted(plates, key=lambda p: -p['face'].area)]
    if len(plates) <= 4:                             # few enough to try every order
        orders += [list(o) for o in itertools.permutations(plates)]
    best = None
    for o in orders:
        lay, ext = nest(o, U)
        if best is None or ext[1] < best[2][1] - 1e-6:
            best = (o, lay, ext)
    return best


def margins():
    """(mx, my): how far every cutter edge stays inside the sheet's X edges and Y edges."""
    if CLAMP == 'x':
        return CLAMP_BAND + CLAMP_CLEAR, EDGE_X
    return EDGE_X, CLAMP_BAND + CLAMP_CLEAR


def place(plates, sheet):
    """Nest across the short side, fill along the long side, then turn the local frame onto the sheet (a proper
    rotation, so arc directions and the left plates' handedness are kept). Fills in each plate's sheet face, features
    and toolpath loops."""
    mx, my = margins()
    SX, SY = sheet
    long_y = SY >= SX
    U = (SX - 2 * (mx + PAD)) if long_y else (SY - 2 * (my + PAD))
    V = (SY - 2 * (my + PAD)) if long_y else (SX - 2 * (mx + PAD))
    plates[:], lay, ext = best_nest(plates, U)
    if ext[1] > V + 1e-6:
        return None, ext, (U, V), long_y
    du = (U - ext[0]) / 2
    dv = 0.0 if ALIGN in ('left', 'corner') else (V - ext[1]) / 2
    if ALIGN == 'corner':                            # front-left corner: across, the front (long X) or the left (long Y)
        du = (U - ext[0]) if not long_y else 0.0
    for p, (rot, tu, tv) in zip(plates, lay):
        tu, tv = tu + du, tv + dv
        if long_y:
            r, t = rot, (mx + PAD + tu, my + PAD + tv)
        else:                                             # (u, v) -> (v, U - u): a quarter turn clockwise
            r, t = rot - 90, (mx + PAD + tv, my + PAD + U - tu)
        p['rot'] = r % 360
        p['F'] = p['face'].rotate(Axis.Z, r).moved(Location((t[0], t[1], 0)))
        fill(p)
    return plates, ext, (U, V), long_y


def fill(p):
    F = p['F']
    w = F.outer_wire()
    p['rough'], p['fin'] = B.outward(w, R1 + B.STOCK), B.outward(w, R1)
    p['outline_pts'] = np.array(W.wire_points(w, 0.02))
    holes, guides, cw = features(F)
    p['pilots'] = [c for c, d in holes if d < PILOT_MAX]
    p['pilot_d'] = [d for c, d in holes if d < PILOT_MAX]
    p['bores'] = [(c, d) for c, d in holes if d >= PILOT_MAX]
    p['guides'] = [dict(rough=inward(gw, R1 + B.STOCK), fin=inward(gw, R1), pts=np.array(W.wire_points(gw, 0.02)))
                   for gw in guides]
    p['cam'] = cam_slot(cw)
    p['cam']['pts'] = np.array(W.wire_points(cw, 0.02))
    p['hole_pts'] = [np.array([(c[0] + d / 2 * math.cos(a), c[1] + d / 2 * math.sin(a))
                               for a in np.linspace(0, 2 * math.pi, max(64, int(math.pi * d / 0.02)), endpoint=False)])
                     for c, d in holes]
    p['hole_cut'] = [d >= PILOT_MAX for c, d in holes]
    bb = F.bounding_box()
    p['centre'] = ((bb.min.X + bb.max.X) / 2, (bb.min.Y + bb.max.Y) / 2)
    p['bbox'] = (bb.min.X, bb.min.Y, bb.max.X, bb.max.Y)


def sheet_for(plates):
    """The smallest stock for these plates, two across (one if there's only one): long side along Y."""
    mx, my = margins()
    big = max(max(p['face'].bounding_box().size.X, p['face'].bounding_box().size.Y) for p in plates)
    U = (2 * big + GAP + 0.5) if len(plates) > 1 else big + 0.5
    _, _, ext = best_nest(list(plates), U)
    return (float(math.ceil(ext[0] + 2 * (mx + PAD) + 0.5)), float(math.ceil(ext[1] + 2 * (my + PAD) + 0.5)))


# ---------------------------------------------------------------------------------------------------------------
# Operations
# ---------------------------------------------------------------------------------------------------------------
def marks_op(g, p):
    for (x, y), d in zip(p['pilots'], p['pilot_d']):
        g.comment('%s cam plate - bolt hole centre mark, %.1f deep: drill %.1f through by hand, no tap'
                  % (p['name'], B.SPOT, d))
        g.go_to(x, y)
        g.line(z=B.Z_RAMP0, f=B.F_DOWN)
        g.line(z=-B.SPOT, f=100)
        g.rapid(z=B.Z_TRAV)


def holes3_op(g, plates):
    """Plate 0's bolt holes (3.0, under T1's 3.175): T9, the 2.0 corn, bores each one through with a climb helix of
    orbit r 0.5, 0.05 a turn at F150 and 12,000 rpm (blades_nc T9 settings: very light), out of the hole every T9_LIFT
    for the chips (2026-12-13), a full turn at the bottom."""
    hs = [(c, d, p['name']) for p in plates for c, d in zip(p['pilots'], p['pilot_d'])]
    for o in BP.nearest_order([c + (k,) for k, (c, d, n) in enumerate(hs)], (0, 0)):
        c, d, n = hs[o[2]]
        helix_lifts(g, c, d, '%s cam plate - stack-bolt hole %.1f through, no tap: T9 helix r %.2f, %.2f a turn at F%d, '
                    'out every %.1f for the chips, a full turn at the bottom'
                    % (n, d, (d - 2 * B.T9_R) / 2, B.T9_PITCH, B.F_T9, T9_LIFT))


def helix_lifts(g, c, d, title):
    """blades_nc.helix_op's T9 helix with chip lifts, the way wing_base_stack/stack_nc.bores22 does them: at every
    T9_LIFT of depth (not at the bottom) in to the middle at F_T9, a G0 straight up to Z_NEAR, back down the open bore at
    F_DOWN to T9_BACK over that depth, then out onto the orbit and down to it at F_T9, and on round."""
    x, y = c
    hr = (d - 2 * B.T9_R) / 2
    z_bottom = B.Z_THRU
    g.comment(title)
    g.go_to(x + hr, y)
    g.line(z=B.Z_RAMP0, f=B.F_DOWN)
    z, z_lift = B.Z_RAMP0, -T9_LIFT
    while z > z_bottom + 1e-9:
        z = round(max(z_bottom, z - B.T9_PITCH), 4)
        g.arc(BP.Prim('A', (x + hr, y), (x + hr, y), (x, y), True), z, B.F_T9)
        if z <= z_lift + 1e-9 and z > z_bottom + 1e-9:
            g.line(x, y, f=B.F_T9)                       # to the middle, clear of the wall
            g.rapid(z=B.Z_NEAR)                          # straight up out of the hole: the chips come with it
            g.line(z=z + T9_BACK, f=B.F_DOWN)            # back down the open bore
            g.line(x + hr, y, z, f=B.F_T9)
            z_lift -= T9_LIFT
    g.arc(BP.Prim('A', (x + hr, y), (x + hr, y), (x, y), True), z_bottom, B.F_T9)
    g.line(x, y, f=B.F_T9)
    g.rapid(z=B.Z_TRAV)


def cam_op(g, p):
    """Her cam slot: T1 zigzags along the centre line, ramping CAM_STEP a pass (twice that at the ends, never more),
    one flat pass at the bottom, then one climb lap (counter-clockwise) at full depth takes the last 0.16 a side."""
    c = p['cam']
    cl = c['centre']
    if np.hypot(*(cl[-1] - here(g))) < np.hypot(*(cl[0] - here(g))):
        cl = cl[::-1]
    fwd = [BP.Prim('L', cl[k], cl[k + 1]) for k in range(len(cl) - 1)]
    back = [q.reversed() for q in reversed(fwd)]
    n = int(math.ceil((Z_START - B.Z_THRU) / CAM_STEP - 1e-9))
    g.comment('%s cam plate - cam slot %.1f wide, %.1f long: T1 zigzag ramp along its centre, %d passes of %.2f at F%d, '
              'then one climb lap, F%d' % (p['name'], 2 * c['half'], c['length'], n, (Z_START - B.Z_THRU) / n, F_CAM,
                                           B.F_FIN))
    g.go_to(*cl[0])
    g.line(z=B.Z_RAMP0, f=B.F_DOWN)
    g.line(z=Z_START, f=B.F_DOWN)
    z = Z_START
    for k in range(n):
        z1 = Z_START - (Z_START - B.Z_THRU) * (k + 1) / n
        g.path(fwd if k % 2 == 0 else back, z, z1, F_CAM)
        z = z1
    g.path(back if n % 2 == 1 else fwd, z, z, F_CAM)              # flat pass: the last pass's wedge out
    end = np.array(here(g))
    lp = B.oriented(c['loop'], True, tuple(end))
    g.spindle(B.S_FIN)
    g.line(*lp[0].p0, f=B.F_FIN)
    g.path(lp, B.Z_THRU, B.Z_THRU, B.F_FIN)
    g.line(*end)
    g.rapid(z=B.Z_TRAV)
    g.spindle(B.S_CUT)


def guide_op(g, p, gd, k):
    rp = B.oriented(gd['rough'], True, here(g))
    n = int(math.ceil((Z_START - B.Z_THRU) / GUIDE_LAP - 1e-9))
    g.comment('%s cam plate - guide slot %d, 6.4 wide: T1 ramps round it, %d laps of %.2f at F%d, %.2f left, then one '
              'climb lap, F%d' % (p['name'], k + 1, n, (Z_START - B.Z_THRU) / n, B.F_SLOT, B.STOCK, B.F_FIN))
    g.go_to(*rp[0].p0)
    g.line(z=B.Z_RAMP0, f=B.F_DOWN)
    g.line(z=Z_START, f=B.F_DOWN)
    z = Z_START
    for j in range(n):
        z1 = Z_START - (Z_START - B.Z_THRU) * (j + 1) / n
        g.path(rp, z, z1, B.F_SLOT)
        z = z1
    g.path(rp, z, z, B.F_SLOT)                                      # flat lap at the bottom
    fp = B.oriented(gd['fin'], True, rp[0].p0)
    g.spindle(B.S_FIN)
    g.line(*fp[0].p0, f=B.F_FIN)
    g.path(fp, B.Z_THRU, B.Z_THRU, B.F_FIN)
    g.rapid(z=B.Z_TRAV)
    g.spindle(B.S_CUT)


def inner_op(g, plates):
    """Each plate in turn, every inner feature roughed and finished before the next: bores, cam slot, guide slots. The
    plate is still held all round by the sheet."""
    order = [plates[o[2]] for o in BP.nearest_order([p['centre'] + (k,) for k, p in enumerate(plates)], here(g))]
    for p in order:
        if p['bores']:
            cs = [tuple(q[:2]) for q in BP.nearest_order([c for c, d in p['bores']], here(g))]
            d = p['bores'][0][1]
            B.helix_op(g, cs, d, R1, B.HELIX_PITCH, B.F_HELIX, '%s cam plate - %d bolt holes %.1f clear: T1 helix r %.4f, '
                       '%.2f a turn at F%d, a full turn at the bottom' % (p['name'], len(cs), d, (d - 2 * R1) / 2,
                                                                          B.HELIX_PITCH, B.F_HELIX))
        cam_op(g, p)
        left = list(range(len(p['guides'])))
        while left:
            k = min(left, key=lambda j: math.hypot(*(np.array(p['guides'][j]['rough'][0].p0) - here(g))))
            left.remove(k)
            guide_op(g, p, p['guides'][k], k)
    return order


def here(g):
    return B.here(g)


def outlines_op(g, plates):
    """Climb (clockwise round the outside). Plate by plate down to OUTLINE_ROUGH, ramping a lap a level; then the rest
    level by level across all of them in 0.25 steps (the cuts that free them); a flat lap at the bottom; then one
    finishing lap each at full depth, F1200."""
    order = [plates[o[2]] for o in BP.nearest_order([p['centre'] + (k,) for k, p in enumerate(plates)], here(g))]
    seam = {}
    for p in order:
        rp = B.oriented(p['rough'], False, here(g))
        seam[p['name']] = rp
        g.comment('%s cam plate - outline roughing to %.1f, %.1f a lap, F%d, %.2f left' % (
            p['name'], B.OUTLINE_ROUGH[-1], 0.5, B.F_SLOT, B.STOCK))
        g.go_to(*rp[0].p0)
        g.line(z=B.Z_RAMP0, f=B.F_DOWN)
        z = B.Z_RAMP0
        for z1 in B.OUTLINE_ROUGH:
            g.path(rp, z, z1, B.F_SLOT)
            z = z1
        g.rapid(z=B.Z_TRAV)
    z = B.OUTLINE_ROUGH[-1]
    for z1 in B.OUTLINE_FREE:
        g.comment('Freeing, all %d - lap down to %.2f' % (len(order), z1))
        for p in order:
            rp = seam[p['name']]
            g.go_to(*rp[0].p0)
            g.line(z=z, f=B.F_DOWN)
            g.path(rp, z, z1, B.F_SLOT)
            if z1 == B.OUTLINE_FREE[-1]:
                g.path(rp, z1, z1, B.F_SLOT)
            g.rapid(z=B.Z_TRAV)
        z = z1
    for p in order:
        rp = seam[p['name']]
        fp = B.oriented(p['fin'], False, rp[0].p0)
        g.comment('%s cam plate - outline finishing lap, full depth, F%d, %d rpm' % (p['name'], B.F_FIN, B.S_FIN))
        g.spindle(B.S_FIN)
        g.go_to(*rp[0].p0)
        g.line(z=B.Z_THRU, f=B.F_DOWN)
        g.line(*fp[0].p0, f=B.F_FIN)
        g.path(fp, B.Z_THRU, B.Z_THRU, B.F_FIN)
        g.rapid(z=B.Z_TRAV)
    g.spindle(B.S_CUT)


# ---------------------------------------------------------------------------------------------------------------
# Programs
# ---------------------------------------------------------------------------------------------------------------
def clamp_text(SX, SY):
    if CLAMP_BAND == 0:
        return 'TAPE ONLY: no clamp band. Any clamp goes on the spare, clear of the cuts.'
    if CLAMP == 'x':
        return ('CLAMPS only in the left and right %.0f mm, X 0..%.0f and X %.0f..%.0f, no taller than %.0f.'
                % (CLAMP_BAND, CLAMP_BAND, SX - CLAMP_BAND, SX, B.CLAMP_MAX))
    return ('CLAMPS only in the front and back %.0f mm, Y 0..%.0f and Y %.0f..%.0f, no taller than %.0f.'
            % (CLAMP_BAND, CLAMP_BAND, SY - CLAMP_BAND, SY, B.CLAMP_MAX))


def header(name, sheet, plates, tools, order, extra=()):
    SX, SY = sheet
    where = '; '.join('%s centre X%.0f Y%.0f%s' % (p['name'], p['centre'][0], p['centre'][1],
                                                   ', turned %.1f deg' % ((p['rot'] + p.get('tilt', 0) + 180) % 360 - 180)
                                                   if (p['rot'] + p.get('tilt', 0)) % 360 else '') for p in plates)
    lng = 'LONG SIDE ALONG Y' if SY > SX else ('LONG SIDE ALONG X' if SX > SY else 'SQUARE')
    progs = 'A then C'
    lines = ['(WING CAM PLATES, %.1f 6061 - %s - PROGRAM %s of %s, or ALL IN ONE - built for STOCK %.0f x %.0f x %.1f, '
             'X x Y, %s - %s)' % (B.THICK, ', '.join(p['name'] for p in plates), name, progs, SX, SY, B.THICK, lng, tools),
             '(Z0 = THE TOP OF THE STOCK. XY0 = the stock FRONT-LEFT corner. Keep the same zero for every program: the '
             'setup never changes)',
             '(PLATES - %s)' % where,
             '(%s X-Fasten tape under the whole stock on a flat sacrificial board: through cuts go 0.15 into it. '
             'Measure the stock: %.2f to %.2f thick)' % (clamp_text(SX, SY), B.THICK - 0.05, B.THICK + 0.05),
             '(ORDER: %s)' % order,
             '(Air blast on for the whole job, M7: the cam slot is only 0.33 wider than the bit. README: '
             'hardware/cnc/wing_blades/README.md, Cam plates)'] + ['(%s)' % s for s in extra]
    for s in lines:
        assert s.count('(') == 1 and s.count(')') == 1, s
    return lines + ['G90 G94', 'G17', 'G21']


def cut_stop(plates):
    reach = 2 * R1 + B.STOCK
    return (max(p['outline_pts'][:, 0].max() for p in plates) + reach,
            max(p['outline_pts'][:, 1].max() for p in plates) + reach)


def spare_text(plates):
    """Where the cuts stop, for clamps on the spare (corner layout)."""
    x1, y1 = cut_stop(plates)
    out = ['SPARE FOR CLAMPS: the cuts stop at X %.1f and Y %.1f. Clamp only at X %.0f or more, or Y %.0f or more'
           % (x1, y1, x1 + 3, y1 + 3)]
    if STOCK_POLY is not None:
        out = ['STOCK IS NOT A RECTANGLE: outline X Y from XY0 = %s. XY0 = the corner of the stock at the first point, '
               'X along its first edge' % ' to '.join('%g %g' % tuple(v) for v in STOCK_POLY)] + \
              ['SPARE FOR CLAMPS: the cuts stop at X %.1f and Y %.1f. Clamp only on the stock own metal at X %.0f or more, '
               'or Y %.0f or more - see the sheet picture' % (x1, y1, x1 + 3, y1 + 3)]
    return out


def poly_margin(poly, pts):
    """Signed distance from each point to the polygon's edges: + inside, - outside."""
    P = np.asarray(poly, float)
    A, Bq = P, np.roll(P, -1, axis=0)
    d = np.full(len(pts), np.inf)
    for a, b in zip(A, Bq):
        ab = b - a
        t = np.clip(((pts - a) @ ab) / (ab @ ab), 0, 1)
        d = np.minimum(d, np.hypot(*(pts - (a + t[:, None] * ab)).T))
    return np.where(B.inside(P, pts), d, -d)


def clip_half(poly, axis, v):
    """The part of the polygon with coordinate axis >= v (Sutherland-Hodgman against one half-plane)."""
    out, P = [], list(map(tuple, poly))
    for i, cur in enumerate(P):
        prv = P[i - 1]
        ci, pi_ = cur[axis] >= v, prv[axis] >= v
        if ci != pi_:
            t = (v - prv[axis]) / (cur[axis] - prv[axis])
            out.append(tuple(prv[k] + t * (cur[k] - prv[k]) for k in range(2)))
        if ci:
            out.append(cur)
    return out


def write(path, lines, SX, SY):
    """H.write_program, after the Carvera comment rule (2026-12-13): one plain (...) at a line's end, no ';' and no
    bracket inside it. The headers' lists used '; ', now ', '. Then xy_first_after_m6."""
    out = []
    for s in lines:
        if '(' in s:
            s = s.replace('; ', ', ').replace(';', ',')
            assert s.count('(') == 1 and s.count(')') == 1 and s.endswith(')') and not set(s) & set('[]'), s
        out.append(s)
    out, n = xy_first_after_m6(out)
    assert n == sum(1 for s in out if re.search(r'T\d+\s*M6', s)), 'a tool change kept a Z move before its XY'
    H.write_program(path, out, SX, SY)


def xy_first_after_m6(lines):
    """After a tool change the spindle waits over the tool setter (back right): nothing may move in Z there before the
    first XY move (the skill's 2026-12-12 rule, wing_oak). BP.G.tool's bare G0 Z20 after each M6 is dropped and the
    first XY move, which must be a plain G0, carries it: G0 X.. Y.. Z20. As wing_arm3/arm3_nc.py. Returns (lines, n)."""
    out, armed, pend, n = [], False, [], 0
    for s in lines:
        c = re.sub(r'\(.*?\)', '', s).strip().upper()
        if re.search(r'T\d+\s*M6', c):
            armed, pend = True, []
            out.append(s)
            continue
        if armed:
            w = dict((k, float(v)) for k, v in re.findall(r'([XYZ])([-+]?(?:\d+\.?\d*|\.\d+))', c))
            if 'X' in w or 'Y' in w:
                armed = False
                if pend:
                    if not re.match(r'G0\b', c) or 'Z' in w:
                        raise ValueError('the first XY move after a tool change is not a plain rapid: %s' % s)
                    if max(pend) < POST_M6_Z - 1e-9:
                        raise ValueError('the height carried after a tool change is under Z%.0f' % POST_M6_Z)
                    s = '%s Z%s' % (s.rstrip(), BP.f4(max(pend)))
                    n += 1
            elif 'Z' in w:
                if not re.match(r'G0\b', c):
                    raise ValueError('a feed move in Z over the tool setter: %s' % s)
                pend.append(w['Z'])
                continue
        out.append(s)
    return out, n


def prog_rules(path):
    """The house rules, read off the posted text (as wing_arm3's prog_rules): one plain (...) at a line's end with no
    ';' or bracket inside; after M6 no Z move before the first XY move, and that move's Z at POST_M6_Z or over; the
    first move into the stock (under Z0) a feed; Z feed <= 600, F <= 1200, S <= 13000."""
    bad, z_feed_max, f_max, s_max = [], 0.0, 0, 0
    lines = open(path).read().splitlines()
    pos, feed, after_m6, n_m6, mode = [None, None, None], None, False, 0, None
    first_in, first_in_feed = None, None
    for i, raw in enumerate(lines, 1):
        if '(' in raw or ')' in raw or set(raw) & set(';[]'):
            if not (raw.count('(') == 1 and raw.count(')') == 1 and raw.rstrip().endswith(')')) or set(raw) & set(';[]'):
                bad.append('line %d comment rule: %s' % (i, raw[:80]))
        s = re.sub(r'\(.*?\)', '', raw).strip().upper()
        if re.search(r'T\d+\s*M6', s):
            after_m6, n_m6 = True, n_m6 + 1
            continue
        m = re.search(r'\bS(\d+)', s)
        if m:
            s_max = max(s_max, int(m.group(1)))
        m = re.search(r'F(\d+)', s)
        if m:
            feed = int(m.group(1))
            f_max = max(f_max, feed)
        for gg in re.findall(r'\bG(\d+)', s):
            if int(gg) in (0, 1, 2, 3):
                mode = int(gg)
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZ])([-+]?(?:\d+\.?\d*|\.\d+))', s))
        if not w or s.startswith('G28'):
            continue
        new = [w.get('X', pos[0]), w.get('Y', pos[1]), w.get('Z', pos[2])]
        if after_m6:
            if 'Z' in w and 'X' not in w and 'Y' not in w:
                bad.append('line %d: a Z move after M6 before the first XY move: %s' % (i, raw))
            if 'X' in w or 'Y' in w:
                after_m6 = False
                if new[2] is None or new[2] < POST_M6_Z - 1e-9:
                    bad.append('line %d: the first XY move after M6 is not at Z%.0f or over: %s' % (i, POST_M6_Z, raw))
        if new[2] is not None and new[2] < -1e-9 and first_in is None:
            first_in, first_in_feed = i, mode in (1, 2, 3)
            if not first_in_feed:
                bad.append('line %d: the first move into the stock is a rapid: %s' % (i, raw))
        if mode == 0 and new[2] is not None and pos[2] is not None and new[2] < pos[2] - 1e-9 and new[2] < 1 - 1e-9:
            bad.append('line %d: a rapid down to under Z1: %s' % (i, raw))
        if mode == 1 and None not in pos and None not in new:
            dz = abs(new[2] - pos[2])
            L = math.dist(new, pos)
            if L > 1e-9:
                z_feed_max = max(z_feed_max, feed * dz / L)
        pos = new
    if z_feed_max > 600 + 1e-6:
        bad.append('Z feed %.0f over 600' % z_feed_max)
    if f_max > 1200 or s_max > 13000:
        bad.append('feed %d or rpm %d over the machine' % (f_max, s_max))
    return dict(tool_changes=n_m6, z_feed_max=round(z_feed_max), feed_max=f_max, rpm_max=s_max,
                first_move_into_stock_line=first_in, problems=bad)


def build(plates, sheet):
    SX, SY = sheet
    has_pilots = any(p['pilots'] for p in plates)
    extra = spare_text(plates) if ALIGN == 'corner' else []
    t1 = 'T1 - Makera single-flute O-flute 3.175, aluminium: %s'
    t2 = 'T2 - 30 deg V-bit, 0.3 tip: centre marks for the leading plates 3.0 bolt holes, drilled by hand'
    t9 = 'T9 - corn cob 2.0, aluminium, very light: the leading plates 3.0 bolt holes'
    first = (9 if HOLE3 == 'bore' else 2) if has_pilots else None
    tools_txt = ('T%d then T1' % first if has_pilots else 'T1')
    pil_txt = {9: 'T9 bores the leading plates 3.0 bolt holes, very light helix, out every %.1f for the chips, no tap; '
                  % T9_LIFT,
               2: 'T2 marks the leading plates 3.0 bolt holes for a hand drill, no tap; '}.get(first, '')

    def pilots(g):
        if first == 9:
            g.tool(9, B.S_CUT, t9)
            holes3_op(g, plates)
        else:
            g.tool(2, B.S_CUT, t2)
            for o in BP.nearest_order([p['centre'] + (k,) for k, p in enumerate(plates)], (0, 0)):
                marks_op(g, plates[o[2]])
        g.end_tool()
    inner_txt = ('T1 cuts each plate in turn: %sthe cam slot, zigzag then a climb lap, and both guide slots'
                 % ('the 3.4 bolt holes, ' if any(p['bores'] for p in plates) else ''))

    g = BP.G()
    g.lines = header('A', sheet, plates, 'TOOLS %s: %d tool change%s' % (tools_txt, 2 if has_pilots else 1,
                                                                          's' if has_pilots else ''),
                     pil_txt + inner_txt, extra)
    if has_pilots:
        pilots(g)
    g.tool(1, B.S_CUT, t1 % 'bolt holes, cam slots, guide slots')
    inner_op(g, plates)
    g.end_tool()
    g.lines += ['G28', 'M30']
    write(PROG['A'], g.lines, SX, SY)

    g = BP.G()
    g.lines = header('C', sheet, plates, 'TOOL T1: 1 tool change, none if T1 is still in from A',
                     'T1 outlines LAST: each plate roughed to %.1f in turn, then the rest in 0.25 steps level by level '
                     'across all, which frees them onto the tape, then one finishing lap each' % B.OUTLINE_ROUGH[-1], extra)
    g.tool(1, B.S_CUT, t1 % 'outlines')
    outlines_op(g, plates)
    g.end_tool()
    g.lines += ['G28', 'M30']
    write(PROG['C'], g.lines, SX, SY)

    g = BP.G()
    g.lines = header('ALL IN ONE', sheet, plates, 'TOOLS %s: %d tool change%s' % (
        tools_txt, 2 if has_pilots else 1, 's' if has_pilots else ''),
        pil_txt + inner_txt + '; then the outlines LAST. Instead of A and C', extra)
    if has_pilots:
        pilots(g)
    g.tool(1, B.S_CUT, t1 % 'bolt holes, cam slots, guide slots, then outlines')
    inner_op(g, plates)
    outlines_op(g, plates)
    g.end_tool()
    g.lines += ['G28', 'M30']
    write(PROG['ALL'], g.lines, SX, SY)


# ---------------------------------------------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------------------------------------------
def check(plates, sheet):
    from scipy.spatial import cKDTree
    SX, SY = sheet
    mx, my = margins()
    report, bad = {}, []
    # material boundaries: every outline, every inner feature
    bnd = [p['outline_pts'] for p in plates]
    for p in plates:
        bnd += [gd['pts'] for gd in p['guides']] + [p['cam']['pts']] + p['hole_pts']
    btree = cKDTree(np.concatenate(bnd))
    pil = [c for p in plates for c in p['pilots']]
    pil_d = [d for p in plates for d in p['pilot_d']]

    def in_material(c):
        res = np.zeros(len(c), bool)
        for p in plates:
            x0, y0, x1, y1 = p['bbox']
            m = (c[:, 0] > x0 - 1) & (c[:, 0] < x1 + 1) & (c[:, 1] > y0 - 1) & (c[:, 1] < y1 + 1)
            if not m.any():
                continue
            q = c[m, :2]
            ins = B.inside(p['outline_pts'], q)
            hole = np.zeros(len(q), bool)
            for poly in [gd['pts'] for gd in p['guides']] + [p['cam']['pts']] + \
                        [hp for hp, cut in zip(p['hole_pts'], p['hole_cut']) if cut]:
                hole |= B.inside(poly, q)
            res[np.where(m)[0]] |= ins & ~hole
        return res

    for key, path in PROG.items():
        r = dict(rapid_xy_below_2=0, rapid_end_below_1=0, clamp_or_edge=0)
        cut, thru, thru9 = {}, [], []
        for tool, mode, pts, raw in B.moves(path):
            if mode == 0:
                if (np.ptp(pts[:, 0]) > 1e-6 or np.ptp(pts[:, 1]) > 1e-6) and pts[:, 2].min() < 2 - 1e-6:
                    r['rapid_xy_below_2'] += 1
                    bad.append('%s rapid in XY below Z2: %s' % (key, raw))
                if pts[-1, 2] < 1 - 1e-6:
                    r['rapid_end_below_1'] += 1
                    bad.append('%s rapid ends below Z1: %s' % (key, raw))
                continue
            c = pts[pts[:, 2] < 0]
            if len(c):
                cut.setdefault(tool, []).append(c)
        for tool, cs in cut.items():
            c = np.concatenate(cs)
            rad = {1: R1, 9: B.T9_R, 17: B.T17_R}.get(tool)
            reach = rad if rad else B.TIP_R + (-c[:, 2]) * B.TAN15
            off = (c[:, 0] - reach < mx - 1e-6) | (c[:, 0] + reach > SX - mx + 1e-6) | \
                  (c[:, 1] - reach < my - 1e-6) | (c[:, 1] + reach > SY - my + 1e-6)
            r['clamp_or_edge'] += int(off.sum())
            near_pilot = (np.min(np.stack([np.hypot(c[:, 0] - x, c[:, 1] - y) for x, y in pil]), 0)
                          if pil else np.full(len(c), np.inf))
            r['T%d_deepest' % tool] = round(float(c[:, 2].min()), 3)
            if tool == 1:
                d = btree.query(c[:, :2])[0]
                mat = in_material(c)
                gouge = mat | (d < R1 - 0.005)
                r['T1_least_wall_clearance'] = round(float((d - R1).min()), 4)
                r['T1_into_a_plate'] = int(gouge.sum())
                if gouge.sum():
                    bad.append('%s T1 cuts into a plate at %d points' % (key, gouge.sum()))
                if c[:, 2].min() < B.Z_THRU - 1e-6:
                    bad.append('%s T1 deeper than %.2f' % (key, B.Z_THRU))
                thru = c[c[:, 2] <= B.Z_THRU + 1e-6][:, :2]
            elif tool == 2:
                stray = near_pilot > 1e-3
                r['T2_off_a_pilot'] = int(stray.sum())
                if stray.sum() or c[:, 2].min() < -B.SPOT - 1e-6:
                    bad.append('%s T2 strays %d points or goes deeper than %.2f' % (key, stray.sum(), B.SPOT))
            elif tool == 9:
                rr = (max(pil_d) - 2 * B.T9_R) / 2
                stray = near_pilot > rr + 2e-3
                r['T9_off_its_hole'] = int(stray.sum())
                if stray.sum() or c[:, 2].min() < B.Z_THRU - 1e-6:
                    bad.append('%s T9 strays %d points or goes too deep' % (key, stray.sum()))
                thru9 = c[c[:, 2] <= B.Z_THRU + 1e-6][:, :2]
            else:
                bad.append('%s: unexpected tool T%d' % (key, tool))
            if STOCK_POLY is not None:                   # the cutter's edge stays EDGE_X inside the stock's own outline
                m_ = poly_margin(STOCK_POLY, c[:, :2]) - (rad if rad else B.TIP_R)
                r.setdefault('stock_outline_least_margin', {})['T%d' % tool] = round(float(m_.min()), 3)
                if m_.min() < EDGE_X - 1e-6:
                    bad.append('%s T%d comes within %.2f of the stock outline (want %.1f)' % (key, tool, m_.min(), EDGE_X))
        if r['clamp_or_edge']:
            bad.append('%s: %d cutting points in a clamp band or past an edge margin' % (key, r['clamp_or_edge']))
        # everything this program should cut through, cut through all round (the cutter's edge reaches every point)
        if key in ('A', 'ALL', 'C'):
            ft = cKDTree(thru) if len(thru) else None
            worst = {}
            for p in plates:
                want = []
                if key != 'C':
                    want += [('guide slot', gd['pts']) for gd in p['guides']] + [('cam slot', p['cam']['pts'])]
                    want += [('bolt hole', hp) for hp, cut_ in zip(p['hole_pts'], p['hole_cut']) if cut_]
                if key != 'A':
                    want += [('outline', p['outline_pts'])]
                if key != 'C' and HOLE3 == 'bore':
                    want += [('3.0 hole (T9)', hp) for hp, cut_ in zip(p['hole_pts'], p['hole_cut']) if not cut_]
                for what, pts in want:
                    t9 = what.endswith('(T9)')
                    tree, rad = (cKDTree(thru9) if len(thru9) else None, B.T9_R) if t9 else (ft, R1)
                    dd = tree.query(pts[::5])[0] if tree is not None else np.array([np.inf])
                    e = float(np.abs(dd - rad).max())
                    worst[what] = max(worst.get(what, 0.0), e)
                    if e > 0.02:
                        bad.append('%s %s %s not cut through all round: worst %.3f off R' % (key, p['name'], what, e))
            r['through_all_round_worst_mm'] = {k: round(v, 4) for k, v in worst.items()}
        r['text_rules'] = prog_rules(path)
        bad += ['%s %s' % (key, t) for t in r['text_rules']['problems']]
        report[key] = r
    report['cam_slots'] = {p['name']: dict(width=p['cam']['width_max'], centre_line_length=p['cam']['length'],
                                           per_side=round(p['cam']['half'] - R1, 4)) for p in plates}
    report['offset_audit'] = ('the stock is flat and every rapid is at Z1 or higher over its top, so a zero off by '
                              '+-0.5 in X and Y and -0.5 in Z leaves every rapid 0.5+ clear of metal')
    return report, bad


def times():
    import contextlib
    import io
    import nc_time
    out = {}
    for k, path in PROG.items():
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            nc_time.report(path)
        mins = float(buf.getvalue().split(':')[1].split('min')[0])
        n = sum(1 for s in open(path) if 'M6' in s)
        out[k] = '%.0f min + %d tool change%s' % (mins, n, '' if n == 1 else 's')
    return out


def picture(plates, sheet, fn):
    from PIL import Image, ImageDraw, ImageFont
    s = 6.0
    SX, SY = sheet
    img = Image.new('RGB', (max(int(SX * s) + 40, 720), int(SY * s) + 90), (255, 255, 255))   # wide enough for the caption
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15)
    fs = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 12)
    px = lambda x, y: (20 + x * s, 60 + (SY - y) * s)
    if STOCK_POLY is not None:
        d.polygon([px(*v) for v in STOCK_POLY], fill=(232, 233, 236), outline=(40, 40, 40))
    else:
        d.rectangle([px(0, SY), px(SX, 0)], fill=(232, 233, 236), outline=(90, 90, 90))
    if ALIGN == 'corner' and not CLAMP_BAND:          # clamp zones on the spare: past where the cuts stop, + 3
        x1, y1 = cut_stop(plates)
        poly = STOCK_POLY if STOCK_POLY is not None else [(0, 0), (SX, 0), (SX, SY), (0, SY)]
        for ax, v in ((0, x1 + 3), (1, y1 + 3)):
            z_ = clip_half(poly, ax, v)
            if len(z_) >= 3:
                d.polygon([px(*q) for q in z_], fill=(250, 214, 160), outline=(200, 130, 40))
                cx_ = np.mean(np.array(z_), 0)
                d.text(px(cx_[0] - 4, cx_[1]), 'clamps', fill=(130, 70, 0), font=fs)
    if CLAMP_BAND:
        if CLAMP == 'x':
            for x0, x1 in ((0, CLAMP_BAND), (SX - CLAMP_BAND, SX)):
                d.rectangle([px(x0, SY), px(x1, 0)], fill=(250, 220, 200))
        else:
            for y0, y1 in ((0, CLAMP_BAND), (SY - CLAMP_BAND, SY)):
                d.rectangle([px(0, y1), px(SX, y0)], fill=(250, 220, 200))
    for p in plates:
        d.polygon([px(*q) for q in p['outline_pts'][::4]], fill=(185, 190, 200), outline=(60, 60, 60))
        for poly in [gd['pts'] for gd in p['guides']] + [p['cam']['pts']] + p['hole_pts']:
            d.polygon([px(*q) for q in poly[::3]], fill=(255, 255, 255), outline=(0, 0, 0))
        x0, y0, x1, y1 = p['bbox']
        cx, cy = px((x0 + x1) / 2, y0 + 3.2)
        w = d.textlength(p['name'], font=fs)
        d.rectangle([cx - w / 2 - 3, cy - 8, cx + w / 2 + 3, cy + 8], fill=(255, 255, 255))
        d.text((cx - w / 2, cy - 7), p['name'], fill=(0, 0, 120), font=fs)
    d.text((20, 10), '%g x %g x %.1f 6061 cam plates, top face up' % (SX, SY, B.THICK), fill=(0, 0, 0), font=f)
    d.text((20, 32), 'X across the page, Y up it; XY0 = red dot, front-left; Z0 = the stock top; clamp zones orange; '
           'tape under all of it', fill=(80, 80, 80), font=fs)
    d.ellipse([px(0, 0)[0] - 4, px(0, 0)[1] - 4, px(0, 0)[0] + 4, px(0, 0)[1] + 4], fill=(200, 0, 0))
    img.save(fn)
    return fn


def run(prefix, sheet, names):
    plates = plate_defs(names)
    for p in plates:
        if abs(p['design_thick'] - B.THICK) > 0.06:
            print('NOTE: %s is %.2f thick in the design, the stock %.2f' % (p['name'], p['design_thick'], B.THICK))
    need = sheet_for(plates)
    sheet = sheet or need
    placed, ext, usable, long_y = place(plates, sheet)
    if placed is None:
        raise SystemExit('%s: the plates need %.1f along the long side, the stock gives %.1f usable (%s). Smallest: %s'
                         % (prefix, ext[1], usable[1], sheet, need))
    set_out(prefix, any(p['pilots'] for p in plates))
    os.makedirs(os.path.dirname(PROG['A']), exist_ok=True)
    build(plates, sheet)
    report, bad = check(plates, sheet)
    from scipy.spatial import cKDTree
    gaps = min((cKDTree(a['outline_pts']).query(b['outline_pts'][::5])[0].min()
                for i, a in enumerate(plates) for b in plates[i + 1:]), default=float('inf'))
    if gaps < GAP - 0.01:
        bad.append('plates only %.2f apart (want %.1f)' % (gaps, GAP))
    pic = picture(plates, sheet, os.path.join(REPORTS, 'sheet_%s.png' % prefix))
    summary = dict(stock_mm=list(sheet) + [B.THICK], long_side='Y' if sheet[1] > sheet[0] else 'X',
                   smallest_stock_two_across=list(need), clamps=CLAMP if CLAMP_BAND else 'tape',
                   plates=[dict(name=p['name'], centre=[round(v, 1) for v in p['centre']],
                                turned=round((p['rot'] + p.get('tilt', 0) + 180) % 360 - 180, 2),
                                bbox=[round(v, 1) for v in p['bbox']], source=p['src']) for p in plates],
                   parts_extent=[round(e, 1) for e in ext], least_gap=round(float(gaps), 2),
                   programs={k: os.path.relpath(v, GIZMO) for k, v in PROG.items()}, time=times(), checks=report,
                   problems=bad, picture=os.path.relpath(pic, GIZMO))
    json.dump(summary, open(os.path.join(REPORTS, 'check_%s.json' % prefix), 'w'), indent=1)
    return summary


def main():
    global CLAMP, CLAMP_BAND, CLAMP_CLEAR, EDGE_X, ALIGN, OUT, REPORTS, TILT, HOLE3, STOCK_POLY
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheet', nargs=2, type=float, metavar=('X', 'Y'), help='the stock along X and along Y on the bed')
    ap.add_argument('--plates', help='just these, comma separated, e.g. "right leading,left leading" (default all six)')
    ap.add_argument('--name', default='cams', help='folder and file prefix')
    ap.add_argument('--thick', type=float, default=2.0, help='stock thickness as measured (design 2.0)')
    ap.add_argument('--clamp', choices=('y', 'x', 'tape'), help='clamp bands front/back (y, default), at the left and '
                    'right ends (x), or none (tape)')
    ap.add_argument('--band', type=float, help='clamp band width (default 5 front/back, 15 at the ends)')
    ap.add_argument('--edge', type=float, help='keep cuts this far inside the unclamped sides (default 4.2)')
    ap.add_argument('--left', action='store_true', help='plates at the start of the long side, the spare in one piece at '
                    'the far end')
    ap.add_argument('--corner', action='store_true', help='plates tight in the front-left corner: the spare is one L '
                    'along the back and the right end')
    ap.add_argument('--out', help='write everything under this folder instead (trial builds)')
    ap.add_argument('--end', type=float, help='keep cuts this far inside the ends (default 3.5 past any clamp band)')
    ap.add_argument('--tilt', help="turn each plate this many deg first, or 'auto' for its smallest footprint")
    ap.add_argument('--thin', action='store_true', help='one program per plate on its smallest rectangle, for nesting '
                    'by hand on a big plate: --tilt auto --clamp tape --edge 0.5 --end 0.5, named thin_cam_<plate>')
    ap.add_argument('--hole3', choices=('bore', 'mark'), default='bore', help="cam plate 0's 3.0 bolt holes: T9 bores "
                    "them (default), or T2 marks them for a 3.0 hand drill. Never tapped")
    ap.add_argument('--stock-poly', help='a stock that is not a rectangle, its corners from XY0 as "x,y x,y ...", e.g. '
                    'the L offcut "0,0 70,0 70,46 28,46 28,128 0,128"; --sheet defaults to its bounding box and every '
                    'cut is checked --edge inside the outline')
    a = ap.parse_args()
    HOLE3 = a.hole3
    if a.stock_poly:
        STOCK_POLY = [tuple(float(v) for v in c.split(',')) for c in a.stock_poly.split()]
        assert min(v[0] for v in STOCK_POLY) == 0 and min(v[1] for v in STOCK_POLY) == 0, 'XY0 is the outline corner'
        a.sheet = a.sheet or [max(v[0] for v in STOCK_POLY), max(v[1] for v in STOCK_POLY)]
    if a.thin:
        a.tilt = a.tilt or 'auto'
        a.clamp = 'tape'
        a.edge = 0.5 if a.edge is None else a.edge
        a.end = 0.5 if a.end is None else a.end
    if a.tilt is not None:
        TILT = 'auto' if a.tilt == 'auto' else float(a.tilt)
    if a.end is not None:
        CLAMP_CLEAR = a.end
    if a.out:
        OUT, REPORTS = os.path.join(a.out, 'nc'), a.out
        os.makedirs(OUT, exist_ok=True)
    B.set_thickness(a.thick)
    ALIGN = 'corner' if a.corner else ('left' if a.left else 'centre')
    if a.edge is not None:
        EDGE_X = a.edge
    if a.clamp == 'x':
        CLAMP, CLAMP_BAND = 'x', 15.0 if a.band is None else a.band
    elif a.clamp == 'tape':
        CLAMP, CLAMP_BAND = 'x', 0.0
    elif a.band is not None:
        CLAMP_BAND = a.band
    names = tuple(n.strip() for n in a.plates.split(',')) if a.plates else None
    if a.thin:                                       # one program set per plate, each on its own smallest footprint
        every = names or tuple('%s %s' % (sd, n) for sd in ('right', 'left') for n in NAMES)
        out = [run('thin_cam_%s' % n.replace(' ', '_'), None, (n,)) for n in every]
    else:
        out = [run(a.name, tuple(a.sheet) if a.sheet else None, names)]
    print(json.dumps(out, indent=1))
    if any(s['problems'] for s in out):
        sys.exit(1)


if __name__ == '__main__':
    main()
