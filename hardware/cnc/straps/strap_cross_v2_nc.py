"""
The strap cross, version 2, in 2.0 6061 on the Carvera Z1: one setup, head side up. T3 cuts the two countersinks,
then T1 bores the two M3 holes, cuts the four webbing slots and cuts the outline last. Tape plus clamps, no tabs.
Why every choice is what it is: README.md beside this file. Modelled on hardware/cnc/led_backs/led_backs_nc.py (the
version 1 program); its G-code writer and travel check are imported from eye_backplate_alu and block1, the small
helpers copied from wing_blades/blades_nc.py (that module imports the wings, which another session is editing).

    ~/.local/share/crown-cad/bin/python -I -B strap_cross_v2_nc.py

writes nc/strap_cross_v2_blank64x74_T3_T1.cnc, then simulates it in a height map (block1/nc_sim.py), checks it
against the part, writes check_strap_cross_v2.json and sim_strap_cross_v2.png.

    ~/.local/share/crown-cad/bin/python -I -B strap_cross_v2_nc.py --stock 60 [L]

writes the version for a 60 wide strip instead (L defaults to the shortest, 87): nc/strap_cross_v2_strip60_T3_T1.cnc,
check_strap_cross_v2_strip60.json and sim_strap_cross_v2_strip60.png. Its outline channel runs out through the strip's
long edges beside the lobe on purpose: README, "On a 60 wide strip".
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'eye_backplate_alu'))
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'block1'))
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cad', 'straps'))
import backplate_alu_nc as BP                      # noqa: E402  G-code writer (G, Prim, wire_prims, rotate_to, ...)
import holes_nc as H                               # noqa: E402  tool_block, end_block, write_program (travel check)
import nc_sim as N                                 # noqa: E402  moves(), cut(), kernel(): the height-map simulator
import strap_cross_v2 as X                         # noqa: E402  the part
from build123d import Kind, Location, import_step  # noqa: E402

STEP = os.path.join(GIZMO, 'hardware', 'cad', 'straps', 'strap_cross_v2.step')
T = X.T                                            # 2.0
BLANK = (64.0, 74.0)                               # the part 54.5 x 64.5 plus 4.75 all round: README, "Blank"
MARGIN = 4.75                                      # the cuts stay 1.4 inside the blank, so the waste stays one frame
OX, OY = MARGIN - X.part().bounding_box().min.X, MARGIN - X.part().bounding_box().min.Y   # part origin on the blank
OUT = os.path.join(HERE, 'nc')
PROG = os.path.join(OUT, 'strap_cross_v2_blank64x74_T3_T1.cnc')

# --- copied from wing_blades/blades_nc.py (set_thickness(2.0) applied) -----------------------------------------
R1 = 3.175 / 2                     # T1, Makera single-flute O-flute 3.175 (metal)
Z_THRU = -(T + 0.15)               # through cuts end 0.15 into the tape
Z_TRAV, Z_NEAR, Z_RAMP0 = BP.Z_TRAV, BP.Z_NEAR, BP.Z_RAMP0     # 2.0, 1.0, 0.5
STOCK = 0.15                       # left by the roughing, for one finishing lap
S_CUT, S_FIN = 12000, 10000        # T1: the library's aluminium presets; finishing at the top feed ("finish fast")
F_SLOT, F_FIN, F_DOWN, F_HELIX, HELIX_PITCH = 500, 1200, 200, 300, 0.1
OUTLINE_ROUGH = (-0.5, -1.0, -1.5)                  # 0.5 a lap, as the slots (README, "Depth per lap")
OUTLINE_FREE = (-1.75, -2.0, Z_THRU)                # the last 0.5 in 0.25 steps, as the part comes loose onto the tape
GUIDE_LAP = 0.5                    # slot ramps: 0.5 a lap (led_backs_nc)
# --- T3, the 90 deg chamfer bit, 3.175, tip 0.1, 1.54 of flute: the aluminium chamfer preset ---------------------
S_T3, F_T3, F_T3_IN, T3_STEP = 12000, 600, 150, 0.2
T3_TIP_R = 0.05
CLAMP = (11.0, 50.0)               # clamp zones: X 0-11 and 53-64, Y 50-74 (checked against the cuts in check())
CLAMP_CLEAR = 2.0                  # the least gap from a clamp zone to the cutter's edge
# --- the 60 wide strip (--stock W L): README, "On a 60 wide strip" --------------------------------------------
STRIP = None                       # (W, L) when building the strip program
STRIP_DEFAULT = (60.0, None)       # L None: the shortest that works, strip_min_len() rounded up to the mm
STRIP_OY = 42.0                    # part origin above the strip's front end: the front clamp, the edge pass, the channel
STRIP_W = 60.0                     # the only width the tolerances below were worked out for: README, "On a 60 wide strip"
STRIP_TOP = 4.75                   # strip above the part's top, as on the 64 x 74 blank: a 1.4 web joins the frame
STRIP_CLAMP_X = 8.0                # back-corner clamps X 0-8 and W-8..W, beside the upright: 2.0 clear at 1.0 of X error
STRIP_CLAMP_Y = 20.75              # ... from part y 20.75 up, as on the 64 x 74 (its Y 50)
STRIP_FRONT_CLAMP = 11.0           # one clamp across the front end, Y 0-11
EDGE_REACH = 1.0                   # the edge pass runs where the channel's outer edge comes within this of a long edge
EDGE_TOL = 1.0                     # the X zero / strip edge error the program is promised for (each side)
THIN_WALL, THIN_RUN = 0.5, 1.0     # a wall at a long edge under 0.5 thick standing for over 1.0 along it fails
STRIP_CASES = (                    # (name, strip width, X zero error, Y zero error, promised good)
    ('as drawn: 60 strip, zero right', 60.0, 0.0, 0.0, True),
    ('59.5 strip, zeroed on its left edge', 59.5, 0.0, 0.0, True),
    ('59.0 strip, zeroed on its left edge', 59.0, 0.0, 0.0, True),
    ('60.5 strip, zeroed on its left edge', 60.5, 0.0, 0.0, True),
    ('60.7 strip, zeroed on its left edge', 60.7, 0.0, 0.0, True),
    ('61.0 strip, zeroed on its left edge', 61.0, 0.0, 0.0, True),
    ('X zero 0.5 left of the edge', 60.0, -0.5, 0.0, True),
    ('X zero 0.5 right of the edge', 60.0, 0.5, 0.0, True),
    ('X zero 0.7 left of the edge', 60.0, -0.7, 0.0, True),
    ('X zero 0.7 right of the edge', 60.0, 0.7, 0.0, True),
    ('X zero 1.0 left of the edge', 60.0, -1.0, 0.0, True),
    ('X zero 1.0 right of the edge', 60.0, 1.0, 0.0, True),
    ('Y zero 0.5 short of the end', 60.0, 0.0, 0.5, True),
    ('Y zero 0.5 past the end', 60.0, 0.0, -0.5, True),
    ('59.5 strip and X zero 0.5 right: both toward the narrow side', 59.5, 0.5, 0.0, True),
    ('60.5 strip and X zero 0.5 left: both toward the wide side', 60.5, -0.5, 0.0, True),
    ('62.0 strip: too wide, a thin wall stands along the edge', 62.0, 0.0, 0.0, False),
    ('X zero 2.5 right: too far', 60.0, 2.5, 0.0, False),
    ('56 strip: too narrow', 56.0, 0.0, 0.0, False),
)
T3_LEVELS = tuple(round(-T3_STEP * k, 3) for k in range(1, 8)) + (-X.CSK_DEPTH,)   # tip depths; the last reaches the bottom
#   the tip at depth z (negative) runs a circle of radius CSK_D/2 + z - T3_TIP_R: README, "The countersinks"


def no_slivers(prims, min_arc=0.05):
    out = []
    for p in prims:
        if p.kind == 'A' and p.length() < min_arc:
            p = BP.Prim('L', p.p0, p.p1)
        if p.length() > 1e-4:
            out.append(p)
    return out


def outward(w, d):
    a, b = (BP.wire_prims(w.offset_2d(sd, kind=Kind.ARC)) for sd in (d, -d))
    return no_slivers(a if abs(BP.signed_area(a)) > abs(BP.signed_area(b)) else b)


def inward(w, d):
    a, b = (BP.wire_prims(w.offset_2d(sd, kind=Kind.ARC)) for sd in (d, -d))
    return no_slivers(a if abs(BP.signed_area(a)) < abs(BP.signed_area(b)) else b)


def here(g):
    return (0.0, 0.0) if not g.pos or g.pos[0] is None else g.pos[:2]


def oriented(prims, ccw, start):
    if (BP.signed_area(prims) > 0) != ccw:
        prims = [p.reversed() for p in reversed(prims)]
    return BP.rotate_to(prims, start)


def circle_prims(c, r, ccw):
    cx, cy = c
    a, b = (cx + r, cy), (cx - r, cy)
    return [BP.Prim('A', a, b, c, ccw), BP.Prim('A', b, a, c, ccw)]


# --- the part on the blank ------------------------------------------------------------------------------------
def placed_face():
    from build123d import Axis
    s = import_step(STEP)
    top = s.faces().sort_by(Axis.Z)[-1]                       # the head side, up on the machine
    return top.moved(Location((OX, OY, -top.center().Z)))


def features():
    F = placed_face()
    w = F.outer_wire()
    inner = list(F.inner_wires())
    holes = [(x + OX, y + OY) for x, y in X.holes()]
    slots, hole_w = [], []
    for iw in inner:
        bb = iw.bounding_box()
        c = ((bb.min.X + bb.max.X) / 2, (bb.min.Y + bb.max.Y) / 2)
        if max(bb.size.X, bb.size.Y) > 10:                    # a webbing slot
            slots.append(dict(c=c, rough=inward(iw, R1 + STOCK), fin=inward(iw, R1),
                              pts=np.array([(v.X, v.Y) for v in (iw.position_at(k / 600) for k in range(600))])))
        else:
            hole_w.append(c)
    assert len(slots) == 4 and len(hole_w) == 2, (len(slots), len(hole_w))
    names = {}
    for sl in slots:
        x, y = sl['c'][0] - OX, sl['c'][1] - OY
        names[id(sl)] = ('elastic slot, %s' % ('left' if x < 0 else 'right')) if abs(y) < 1 else \
                        ('overhead slot, %s' % ('lower' if y < 27.5 else 'upper'))
        sl['name'] = names[id(sl)]
    out = dict(rough=outward(w, R1 + STOCK), fin=outward(w, R1),
               pts=np.array([(v.X, v.Y) for v in (w.position_at(k / 2000) for k in range(2000))]))
    return F, holes, slots, out


def build():
    os.makedirs(OUT, exist_ok=True)
    F, holes, slots, out = features()
    W, L = BLANK
    lines = ['(STRAP CROSS v2, 2.0 6061 - ONE SETUP, HEAD SIDE UP - BLANK %.0f x %.0f, X x Y, LONG SIDE ALONG Y - TOOLS T3 '
             'then T1: 2 tool changes)' % (W, L),
             '(Z0 = THE TOP OF THE PLATE = THE HEAD SIDE. XY0 = THE BLANK FRONT-LEFT CORNER. Touch Z0 carefully: every 0.1 '
             'low makes each countersink 0.2 wider and leaves 0.1 less of its 0.45 straight land)',
             '(HOLDING: tape under the whole blank, plus a clamp on each top corner, X0-%.0f and X%.0f-%.0f at Y%.0f-%.0f: '
             'the cutter edge stays %.1f or more from there. Every cut stays %.2f inside the blank, so the waste stays one '
             'frame. On a bigger plate this %.0f x %.0f rectangle is the whole footprint: XY0 at its front-left corner)'
             % (CLAMP[0], W - CLAMP[0], W, CLAMP[1], L, CLAMP_CLEAR, MARGIN - 2 * R1 - STOCK, W, L),
             '(HOLD: the strap cross v2 CAD is new and Kai has not looked at it yet - look at '
             'hardware/cad/straps/strap_cross_v2.png before cutting)',
             '(THE PART: 54.5 x 64.5, four 24.6 x 4.0 slots for 20 mm webbing, two dia %.1f holes %.1f apart at X%.2f and '
             'X%.2f Y%.2f for the second fishing eye, countersunk 90 deg to dia %.1f on THIS face - the head side - so '
             'M3 countersunk screws sit flush against the head)' % (X.HOLE_D, X.EYE_PITCH, holes[0][0], holes[1][0],
                                                                    holes[0][1], X.CSK_D),
             '(ORDER: T3 cuts each countersink in %d circles stepping down the cone; T1 bores each hole, cuts each slot - '
             'a ramp round it then one climb lap - then the outline LAST, roughed to %.1f then stepped down to free it, '
             'then one finishing lap. Measure the plate: %.2f to %.2f thick)' % (len(T3_LEVELS), OUTLINE_ROUGH[-1],
                                                                                  T - 0.05, T + 0.05),
             '(Air blast on for the whole job, M7. Deburr every edge after: it sits on the head. README: '
             'hardware/cnc/straps/README.md)']
    if STRIP:
        lines = strip_header(holes)
    for t in lines:
        assert t.count('(') == 1 and t.count(')') == 1, t
    g = BP.G()
    g.lines = lines + ['G90 G94', 'G17', 'G21']
    # ---- T3: the countersinks, a circle at each tip depth, R = CSK_D/2 + z - tip radius, climb (G3)
    g.tool(3, S_T3, 'T3 - 90 deg chamfer bit, 3.175, tip 0.1: the two countersinks, dia %.1f at the top, %.2f deep'
                    % (X.CSK_D, X.CSK_DEPTH))
    for q in BP.nearest_order(holes, (0.0, 0.0)):
        hx, hy = float(q[0]), float(q[1])
        g.comment('Countersink at X%.2f Y%.2f - in on a helix, then %d circles, tip down %.1f a circle to %.2f, F%d'
                  % (hx, hy, len(T3_LEVELS), T3_STEP, T3_LEVELS[-1], F_T3))
        r0 = X.CSK_D / 2 + T3_LEVELS[0] - T3_TIP_R
        g.go_to(hx + r0, hy)
        g.line(z=Z_RAMP0, f=F_DOWN)
        g.line(z=0.0, f=F_DOWN)
        a, b = circle_prims((hx, hy), r0, True)            # in on a helix, one turn from Z0 to the first level
        g.arc(a, T3_LEVELS[0] / 2, F_T3)
        g.arc(b, T3_LEVELS[0])
        for z in T3_LEVELS:
            r = X.CSK_D / 2 + z - T3_TIP_R
            if z != T3_LEVELS[0]:
                g.line(hx + r, hy, z, f=F_T3_IN)               # down and in along the cone, 45 deg
            for pr in circle_prims((hx, hy), r, True):
                g.arc(pr, z, F_T3)
        g.line(hx, hy, f=F_T3)
        g.rapid(z=Z_TRAV)
    g.end_tool()
    # ---- T1: holes, slots, outline last
    g.tool(1, S_CUT, 'T1 - Makera single-flute O-flute 3.175, aluminium: holes, slots, then the outline')
    hr = (X.HOLE_D - 2 * R1) / 2
    g.comment('Holes - 2 x %.1f bored through: helix r %.4f, %.2f a turn at F%d, one full turn at the bottom'
              % (X.HOLE_D, hr, HELIX_PITCH, F_HELIX))
    for x, y in holes:
        g.go_to(x + hr, y)
        g.line(z=Z_RAMP0, f=F_DOWN)
        z, first = Z_RAMP0, True
        while z > Z_THRU + 1e-9:
            z = max(Z_THRU, z - HELIX_PITCH)
            g.arc(BP.Prim('A', (x + hr, y), (x + hr, y), (x, y), True), z, F_HELIX if first else None)
            first = False
        g.arc(BP.Prim('A', (x + hr, y), (x + hr, y), (x, y), True), Z_THRU)
        g.line(x, y)
        g.rapid(z=Z_TRAV)
    z_start = 0.1
    n = int(math.ceil((z_start - Z_THRU) / GUIDE_LAP - 1e-9))
    left = list(slots)
    while left:                                                   # nearest slot next
        p = here(g)
        sl = min(left, key=lambda s: math.hypot(s['c'][0] - p[0], s['c'][1] - p[1]))
        left.remove(sl)
        rp = oriented(sl['rough'], True, here(g))
        fp = oriented(sl['fin'], True, rp[0].p0)
        g.comment('%s, 24.6 x 4.0: ramps round it, %d laps at F%d, %.2f left, then one climb lap F%d'
                  % (sl['name'], n, F_SLOT, STOCK, F_FIN))
        g.go_to(*rp[0].p0)
        g.line(z=Z_RAMP0, f=F_DOWN)
        g.line(z=z_start, f=F_DOWN)
        z = z_start
        for j in range(n):
            z1 = z_start - (z_start - Z_THRU) * (j + 1) / n
            g.path(rp, z, z1, F_SLOT)
            z = z1
        g.path(rp, z, z, F_SLOT)
        g.spindle(S_FIN)
        g.line(*fp[0].p0, f=F_FIN)
        g.path(fp, Z_THRU, Z_THRU, F_FIN)
        g.rapid(z=Z_TRAV)
        g.spindle(S_CUT)
    if STRIP:
        edge_passes(g)
    rp = oriented(out['rough'], False, here(g))                    # climb: clockwise round the outside
    fp = oriented(out['fin'], False, rp[0].p0)
    g.comment('Outline - roughing to %.1f, 0.5 a lap, F%d' % (OUTLINE_ROUGH[-1], F_SLOT))
    g.go_to(*rp[0].p0)
    g.line(z=Z_RAMP0, f=F_DOWN)
    z = Z_RAMP0
    for z1 in OUTLINE_ROUGH:
        g.path(rp, z, z1, F_SLOT)
        z = z1
    for z1 in OUTLINE_FREE:
        g.comment('Outline - freeing, lap down to %.2f' % z1)
        g.path(rp, z, z1, F_SLOT)
        z = z1
    g.path(rp, z, z, F_SLOT)
    g.comment('Outline - finishing lap, full depth, F%d, %d rpm' % (F_FIN, S_FIN))
    g.spindle(S_FIN)
    g.line(*fp[0].p0, f=F_FIN)
    g.path(fp, Z_THRU, Z_THRU, F_FIN)
    g.rapid(z=Z_TRAV)
    g.spindle(S_CUT)
    g.end_tool()
    g.lines += ['G28', 'M30']
    H.write_program(PROG, g.lines, W, L)
    return F, holes, slots, out


# --- the simulation and the checks ---------------------------------------------------------------------------
def expected_map(F, holes):
    """The part's top surface on the blank's grid: 0 on the plate, the countersink cone, -inf where cut through."""
    from build123d import Vector
    W, L = BLANK
    nx, ny = int(round(W / N.PX)), int(round(L / N.PX))
    xs, ys = (np.arange(nx) + 0.5) * N.PX, (np.arange(ny) + 0.5) * N.PX
    Xg, Yg = np.meshgrid(xs, ys, indexing='ij')
    P = np.c_[Xg.ravel(), Yg.ravel()]
    inside = inside_poly(features_pts['outline'], P).reshape(Xg.shape)
    for sp in features_pts['slots']:
        inside &= ~inside_poly(sp, P).reshape(Xg.shape)
    exp = np.where(inside, 0.0, -np.inf)
    for hx, hy in holes:
        r = np.hypot(Xg - hx, Yg - hy)
        exp = np.where(r < X.HOLE_D / 2, -np.inf, exp)
        cone = np.where(r < X.CSK_D / 2, -(X.CSK_D / 2 - r), 0.0)           # 90 deg: depth = rim radius - r
        exp = np.where(np.isfinite(exp), np.minimum(exp, cone), exp)
    return exp, xs, ys


features_pts = {}


def inside_poly(poly, pts):
    """Even-odd point in polygon, vectorised over points (blades_nc.inside)."""
    x, y = pts[:, 0], pts[:, 1]
    res = np.zeros(len(pts), bool)
    px, py = poly[:, 0], poly[:, 1]
    qx, qy = np.roll(px, -1), np.roll(py, -1)
    for a, b, c, d in zip(px, py, qx, qy):
        cond = (b > y) != (d > y)
        with np.errstate(divide='ignore', invalid='ignore'):
            xi = a + (y - b) * (c - a) / (d - b)
        res ^= cond & (x < xi)
    return res


def simulate(shift_z=0.0, dx=0.0, dy=0.0, size=None):
    """dx, dy: the program moved on the stock (a zero that is off); size: the stock, if not BLANK."""
    W, L = size or BLANK
    nx, ny = int(round(W / N.PX)), int(round(L / N.PX))
    surf = np.zeros((nx, ny))
    pts, feeds, spindle = N.moves(PROG)
    N.RAPID_CUTS.clear()
    shank = []
    r3 = int(math.ceil(R1 / N.PX))
    yy, xx = np.mgrid[-r3:r3 + 1, -r3:r3 + 1]
    disk = np.hypot(xx, yy) * N.PX <= R1
    if shift_z:
        pts = [(p[0], p[1], None if p[2] is None else p[2] + shift_z, p[3], p[4]) for p in pts]
    if dx or dy:
        pts = [(None if p[0] is None else p[0] + dx, None if p[1] is None else p[1] + dy, p[2], p[3], p[4]) for p in pts]
    prev = None
    for p in pts:
        x, y, z, t, rap = p
        if x is None or y is None or z is None:
            prev = None
            continue
        if t == 3 and prev is not None and z < 0.5:            # T3: its shank, above 1.54 of flute, must meet no metal
            i, j = int(x / N.PX), int(y / N.PX)
            a0, b0 = max(i - r3, 0), max(j - r3, 0)
            a1, b1 = min(i + r3 + 1, nx), min(j + r3 + 1, ny)
            if a1 > a0 and b1 > b0:
                sub = surf[a0:a1, b0:b1]
                dk = disk[a0 - (i - r3):a1 - (i - r3), b0 - (j - r3):b1 - (j - r3)]
                over = sub[dk] - (z + 1.54)
                if over.size and over.max() > 0.02:
                    shank.append((round(x, 2), round(y, 2), round(z, 2), round(float(over.max()), 3)))
        if prev is not None:
            N.cut(surf, [prev, p], 0, lambda a, b: (a, b))
        prev = p
    return surf, list(N.RAPID_CUTS), shank


def waste_and_clamps(surf, xs, ys):
    """After the job: which pieces of the blank are left (cut through = deeper than the plate), and how close the
    cutter's edge comes to the clamp zones."""
    from scipy.ndimage import distance_transform_edt, label
    W, L = BLANK
    solid = surf > -T + 0.05                            # metal still joined at full thickness or part of it
    lab, n = label(solid)                               # 4-connected: a diagonal touch is not a join
    pieces = sorted(((lab == k).sum() * N.PX ** 2, k) for k in range(1, n + 1))[::-1]
    frame = None
    for a, k in pieces:
        m = lab == k
        if m[0, :].any() and m[-1, :].any() and m[:, 0].any() and m[:, -1].any():
            frame = (a, k)
            break
    touched = surf < -0.005                             # anywhere the bit went into the metal
    dist = distance_transform_edt(~touched) * N.PX
    Xg, Yg = np.meshgrid(xs, ys, indexing='ij')
    zone = ((Xg <= CLAMP[0]) | (Xg >= W - CLAMP[0])) & (Yg >= CLAMP[1])
    web = None
    if frame:                                           # the narrowest web: from the blank's edge in to the cut
        fm = lab == frame[1]
        rim = np.zeros_like(fm)
        rim[0, :] = rim[-1, :] = rim[:, 0] = rim[:, -1] = True
        web = round(float(dist[rim & fm].min()), 2)
    return dict(pieces_left_on_the_tape=int(n),
                piece_areas_mm2=[round(a, 1) for a, _ in pieces],
                frame_touches_all_four_edges=frame is not None,
                frame_narrowest_web_mm_about=web,
                clamp_zones='X 0-%g and X %g-%g, Y %g-%g' % (CLAMP[0], W - CLAMP[0], W, CLAMP[1], L),
                clamp_zone_to_cutter_edge_min=round(float(dist[zone].min()), 2))


def check(F, holes, slots, out):
    from scipy.ndimage import binary_erosion
    features_pts['outline'] = out['pts']
    features_pts['slots'] = [s['pts'] for s in slots]
    exp, xs, ys = expected_map(F, holes)
    surf, rapids, shank = simulate()
    rep, bad = {}, []
    from scipy.ndimage import distance_transform_edt
    plate = np.isfinite(exp)
    outside = ~inside_poly(out['pts'], np.c_[np.meshgrid(xs, ys, indexing='ij')[0].ravel(),
                                              np.meshgrid(xs, ys, indexing='ij')[1].ravel()]).reshape(plate.shape)
    openings = ~plate & ~outside                                    # slots and holes
    ring = outside & (distance_transform_edt(outside) * N.PX <= 1.0)   # the channel that frees the part
    # stay two cells off every edge, where the grid straddles the true line
    core_plate = binary_erosion(plate, iterations=2)
    core_thru = binary_erosion(openings, iterations=2) | (ring & (distance_transform_edt(outside) * N.PX >= 0.2))
    cs0 = np.zeros_like(plate)
    Xg, Yg = np.meshgrid(xs, ys, indexing='ij')
    for hx, hy in holes:
        cs0 |= np.hypot(Xg - hx, Yg - hy) < X.CSK_D / 2 + 0.2
    over = (exp - surf)[core_plate & ~cs0]
    rep['overcut_on_the_flat_plate_max_mm'] = round(float(over.max()), 3)
    rep['through_in_every_slot_hole_and_round_the_outline'] = bool((surf[core_thru] <= -T + 1e-6).all())
    rep['metal_left_where_it_should_be_cut_max_mm'] = round(float((surf[core_thru] + T).max()), 3)
    if STRIP:
        rep.update(strip_checks(bad))
    else:
        rep.update(waste_and_clamps(surf, xs, ys))
        if rep['pieces_left_on_the_tape'] != 2 or not rep['frame_touches_all_four_edges']:
            bad.append('the waste does not stay one frame: %d pieces' % rep['pieces_left_on_the_tape'])
        if rep['clamp_zone_to_cutter_edge_min'] < CLAMP_CLEAR - 0.1:
            bad.append('a clamp zone is %.2f from the cutter edge' % rep['clamp_zone_to_cutter_edge_min'])
    # the countersink cone: compare inside it
    cs = np.zeros_like(plate)
    for hx, hy in holes:
        Xg, Yg = np.meshgrid(xs, ys, indexing='ij')
        r = np.hypot(Xg - hx, Yg - hy)
        cs |= (r > X.HOLE_D / 2 + 0.15) & (r < X.CSK_D / 2 - 0.15)
    dcs = (surf - exp)[cs]
    rep['countersink_vs_design'] = dict(max_metal_left=round(float(dcs.max()), 3), max_overcut=round(float(-dcs.min()), 3),
                                        note='on a 0.1 grid a 45 deg cone reads up to about 0.07 either way')
    # the countersink's rim diameter as cut: the widest ring the cut reaches 0.05 down
    Xg, Yg = np.meshgrid(xs, ys, indexing='ij')
    rims = []
    for hx, hy in holes:
        r = np.hypot(Xg - hx, Yg - hy)
        m = (surf < -0.05) & (r < 5)
        rims.append(round(float(2 * r[m].max()), 2))
    rep['countersink_rim_dia_as_cut'] = rims
    rep['rapids_that_cut'] = len(rapids)
    rep['t3_shank_meets_metal'] = len(shank)
    rep['deepest_cut'] = round(float(surf.min()), 3)
    if rep['overcut_on_the_flat_plate_max_mm'] > 0.03:
        bad.append('overcut %.3f into the part' % rep['overcut_on_the_flat_plate_max_mm'])
    if rep['metal_left_where_it_should_be_cut_max_mm'] > 0.05:
        bad.append('metal left in a slot, hole or round the outline')
    if dcs.max() > 0.08 or -dcs.min() > 0.08:
        bad.append('countersink off the design by more than 0.08')
    if rapids or shank:
        bad.append('%d rapids cut, T3 shank meets metal %d times' % (len(rapids), len(shank)))
    # the zero 0.5 low (skill, 2026-12-06): every rapid still clear?
    _, rapids2, _ = simulate(shift_z=-0.5)
    rep['zero_0_5_low_rapids_that_cut'] = len(rapids2)
    if rapids2:
        bad.append('with the zero 0.5 low, %d rapids cut' % len(rapids2))
    # where the cutter goes: inside the travel the check allows
    mv = N.moves(PROG)[0]
    xy = np.array([(p[0], p[1]) for p in mv if p[0] is not None and p[2] is not None and p[2] < 0])
    rep['cutting_moves_span_x'] = [round(float(xy[:, 0].min()), 2), round(float(xy[:, 0].max()), 2)]
    rep['cutting_moves_span_y'] = [round(float(xy[:, 1].min()), 2), round(float(xy[:, 1].max()), 2)]
    rep['cutter_edge_span_x'] = [round(rep['cutting_moves_span_x'][0] - R1, 2), round(rep['cutting_moves_span_x'][1] + R1, 2)]
    rep['cutter_edge_span_y'] = [round(rep['cutting_moves_span_y'][0] - R1, 2), round(rep['cutting_moves_span_y'][1] + R1, 2)]
    # the part held: after the last outline lap it is free; before the freeing laps it is joined all round
    return rep, bad, surf, exp


def picture(surf, exp, holes, slots, out, fn):
    from PIL import Image, ImageDraw, ImageFont
    W, L = BLANK
    s = 10.0
    img = Image.new('RGB', (int(W * s) * 2 + 120, int(L * s) + 110), 'white')
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15)
    # left: the height map, grey = top, dark = through
    z = np.clip(-surf / T, 0, 1)
    rgb = (np.stack([230 - 200 * z, 232 - 200 * z, 236 - 190 * z], -1)).astype(np.uint8)
    hm = Image.fromarray(np.transpose(rgb, (1, 0, 2))[::-1]).resize((int(W * s), int(L * s)), Image.NEAREST)
    img.paste(hm, (40, 70))
    px = lambda x, y, x0=40: (x0 + x * s, 70 + (L - y) * s)
    for P in [out['pts']] + [sl['pts'] for sl in slots]:
        d.line([px(*q) for q in P[::5]] + [px(*P[0])], fill=(200, 0, 0), width=1)
    for cx0, cx1 in ((0, CLAMP[0]), (W - CLAMP[0], W)):          # where the clamps go
        d.rectangle([px(cx0, L), px(cx1, CLAMP[1])], outline=(230, 120, 0), width=3)
        d.text(px(cx0 + 1.0, L - 2.0), 'clamp', fill=(200, 90, 0), font=f)
    d.text((40, 40), 'Simulated (height map, 0.1 grid): dark = cut through; red = the part; orange = clamps', fill='black', font=f)
    # right: the toolpaths
    x0 = 80 + int(W * s)
    d.rectangle([px(0, L, x0), px(W, 0, x0)], fill=(240, 240, 242), outline=(60, 60, 60))
    mv = N.moves(PROG)[0]
    col = {3: (0, 120, 0), 1: (0, 70, 200)}
    prev = None
    for p in mv:
        if p[0] is None or p[2] is None:
            prev = None
            continue
        if prev is not None and p[2] < 0 and not p[4]:
            d.line([px(prev[0], prev[1], x0), px(p[0], p[1], x0)], fill=col.get(p[3], (0, 0, 0)), width=1)
        prev = p
    for P in [out['pts']] + [sl['pts'] for sl in slots]:
        d.line([px(*q, x0) for q in P[::5]] + [px(*P[0], x0)], fill=(200, 0, 0), width=1)
    d.text((x0, 40), 'Toolpaths below Z0: green T3 countersinks, blue T1', fill='black', font=f)
    for xx in (40, x0):
        d.ellipse([xx - 5, 70 + L * s - 5, xx + 5, 70 + L * s + 5], fill=(210, 0, 0))
    d.text((40, 75 + L * s + 10), 'Blank %g x %g x 2.0, head side up, XY0 = red dot (front-left), long side along Y' % (W, L),
           fill='black', font=f)
    img.save(fn)


# --- the 60 wide strip: README, "On a 60 wide strip" ---------------------------------------------------------
def strip_min_len():
    return STRIP_OY + X.part().bounding_box().max.Y + STRIP_TOP


def use_strip(W, L=None):
    """Build for a W wide strip, the part centred across it, its lobe STRIP_OY above the front end."""
    global BLANK, OX, OY, PROG, STRIP
    if abs(W - STRIP_W) > 1e-9:
        sys.exit('--stock: only a %g wide strip is worked out (its zero and width tolerances, the clamps and the edge '
                 'pass): README, "On a 60 wide strip". For a wider plate use the 64 x 74 program.' % STRIP_W)
    bb = X.part().bounding_box()
    lmin = strip_min_len()
    L = float(math.ceil(lmin - 1e-9)) if L is None else L
    if L < lmin - 1e-9:
        sys.exit('the strip must be at least %.2f long (the part, %.1f of clamp below it, %.2f above it)'
                 % (lmin, STRIP_FRONT_CLAMP, STRIP_TOP))
    BLANK, STRIP = (W, L), (W, L)
    OX, OY = W / 2 - (bb.min.X + bb.max.X) / 2, STRIP_OY
    tag = 'strip%g' % W if L == math.ceil(lmin - 1e-9) else 'strip%gx%g' % (W, L)
    PROG = os.path.join(OUT, 'strap_cross_v2_%s_T3_T1.cnc' % tag)


def strip_clamps(W, L):
    """The clamp zones on the strip as it lies (x0, x1, y0, y1): the back corners beside the upright, the front end."""
    y0 = STRIP_OY + STRIP_CLAMP_Y
    return [('back-left corner', 0.0, STRIP_CLAMP_X, y0, L), ('back-right corner', W - STRIP_CLAMP_X, W, y0, L),
            ('front end, across', 0.0, W, 0.0, STRIP_FRONT_CLAMP)]


def channel_outer(d):
    """The outer edge of the outline channel on the strip: the outline offset d (2 R1 + STOCK on the roughing laps)."""
    w = placed_face().outer_wire()
    a, b = (w.offset_2d(sd, kind=Kind.ARC) for sd in (d, -d))
    e = a if a.bounding_box().size.X > b.bounding_box().size.X else b
    return np.array([(v.X, v.Y) for v in (e.position_at(k / 4000) for k in range(4001))])


_EDGE = {}


def edge_pass_y():
    """The edge pass's centre runs over the Y span where the roughing channel's outer edge comes within EDGE_REACH of a
    long edge, rounded out to 0.5: README, "On a 60 wide strip"."""
    if 'y' not in _EDGE:
        W = BLANK[0]
        R = channel_outer(2 * R1 + STOCK)
        near = (R[:, 0] < EDGE_REACH) | (R[:, 0] > W - EDGE_REACH)
        _EDGE['y'] = (math.floor(R[near, 1].min() * 2) / 2, math.ceil(R[near, 1].max() * 2) / 2)
    return _EDGE['y']


def edge_passes(g):
    """Before the outline: the cutter centred on each long edge beside the lobe, at the outline's depths. Each level
    is a ramp down one way and a flat climb lap back, so no plunge."""
    W = BLANK[0]
    ya, yb = edge_pass_y()
    levels = OUTLINE_ROUGH + OUTLINE_FREE
    g.comment('Long edges beside the lobe - the cutter centred on each edge, Y%.1f to Y%.1f, ramp down %d levels to '
              '%.2f as the outline, a climb lap back at each, F%d: clears all metal within %.2f of the edge, so no '
              'thin wall is left between the channel and the edge' % (ya, yb, len(levels), levels[-1], F_SLOT, R1))
    for xe, s0, s1 in ((0.0, yb, ya), (W, ya, yb)):    # left edge: climb runs +Y; right edge: climb runs -Y
        g.go_to(xe, s0)
        g.line(z=Z_RAMP0, f=F_DOWN)
        for z1 in levels:
            g.line(xe, s1, z1, f=F_SLOT)
            g.line(xe, s0, z1, f=F_SLOT)
        g.rapid(z=Z_TRAV)


def edge_geometry():
    """Where the cutter runs past the strip's long edges: the edge pass (its centre on the edge) and the outline
    channel, whose outer edge is the outline offset 2 R1 + STOCK on the roughing laps, 2 R1 on the finishing lap."""
    W, L = BLANK
    ya, yb = edge_pass_y()
    R, Fn = channel_outer(2 * R1 + STOCK), channel_outer(2 * R1)
    out = (R[:, 0] < 0) | (R[:, 0] > W)
    pts = features_pts.get('outline')
    if pts is None:
        w = placed_face().outer_wire()
        pts = np.array([(v.X, v.Y) for v in (w.position_at(k / 2000) for k in range(2000))])
    g = dict(edge_pass_centre_y=[ya, yb], overhang=round(R1, 4), outside_y=[round(ya - R1, 2), round(yb + R1, 2)],
             channel_overhang_rough=round(max(-R[:, 0].min(), R[:, 0].max() - W), 3),
             channel_overhang_finish=round(max(-Fn[:, 0].min(), Fn[:, 0].max() - W), 3),
             channel_outside_y=[round(float(R[out, 1].min()), 2), round(float(R[out, 1].max()), 2)],
             part_to_long_edges=round(float(min(pts[:, 0].min(), W - pts[:, 0].max())), 3))
    g['keep_clear_y'] = [math.floor(ya - R1 - 2.0), math.ceil(yb + R1 + 2.0)]       # 2.0 to spare
    g['part_to_edge_pass'] = round(g['part_to_long_edges'] - R1, 2)
    return g


def strip_header(holes):
    W, L = BLANK
    eg = edge_geometry()
    cl = strip_clamps(W, L)
    y_lo, y_hi = eg['keep_clear_y']
    up = lambda v: v + 0.0005                                       # 0.575 prints 0.58
    return [
        '(STRAP CROSS v2, 2.0 6061 - ONE SETUP, HEAD SIDE UP - STRIP %g x %g, X x Y, LONG SIDE ALONG Y, THE PART CENTRED '
        'ACROSS IT - TOOLS T3 then T1: 2 tool changes)' % (W, L),
        '(Z0 = THE TOP OF THE PLATE = THE HEAD SIDE. XY0 = THE STRIP FRONT-LEFT CORNER: X0 on the left long edge, Y0 on '
        'the front end. Touch Z0 carefully: every 0.1 low makes each countersink 0.2 wider and leaves 0.1 less of its '
        '0.45 straight land)',
        '(HOLDING: tape under the whole strip, plus 3 clamps: one on each back corner beside the upright, X0-%g and '
        'X%g-%g at Y%g-%g, and one across the front end, X0-%g at Y0-%g. Keep the clamp toes inside those zones: the '
        'cutter edge stays %.1f or more from all three, also with the zero %.1f out. The waste ends as 2 pieces, the '
        'frame round the upright and bar and the front end below the lobe: each is under a clamp. No tabs)'
        % (cl[0][2], cl[1][1], W, cl[0][3], L, W, cl[2][4], CLAMP_CLEAR, EDGE_TOL),
        '(KEEP BOTH LONG EDGES CLEAR FROM Y%d TO Y%d: no fence, no L bracket leg, no clamp, nothing standing against '
        'them. There the cutter runs a pass centred on each long edge, Y%.1f to Y%.1f, so it passes %.2f outside each '
        'edge over Y%.1f to Y%.1f, and the outline channel runs out through both edges, Y%.1f to Y%.1f, %.2f outside '
        'on its roughing laps)' % (y_lo, y_hi, eg['edge_pass_centre_y'][0], eg['edge_pass_centre_y'][1],
                                    up(eg['overhang']), eg['outside_y'][0], eg['outside_y'][1],
                                    eg['channel_outside_y'][0], eg['channel_outside_y'][1],
                                    up(eg['channel_overhang_rough'])),
        '(EDGE PASS: before the outline, at the outline depths. It clears all metal within %.2f of each long edge beside '
        'the lobe, so no thin wall and no long feather point is left between the channel and the edge, for a strip '
        'edge up to %.2f from where the program puts it. It stays %.2f from the part. Its round ends leave blunt '
        'corners on the waste, on the waste only, and the strip comes apart in the last freeing lap: nothing after '
        'that touches a waste piece)' % (R1, R1, eg['part_to_edge_pass']),
        '(XY ZERO: the part is %.2f in from each long edge. Checked in simulation: a strip %.1f to %.1f wide zeroed on '
        'its left edge, or the X zero up to %.1f out, or both together, as long as each long edge is within %.1f of '
        'where the program puts it, cuts a good part with every waste piece clamped. Past %.2f in, the lobe runs off '
        'the strip. A strip edge %.1f to %.1f outside leaves a thin wall standing along it. Measure the strip: %.1f to '
        '%.1f wide)' % (eg['part_to_long_edges'], W - EDGE_TOL, W + EDGE_TOL, EDGE_TOL, EDGE_TOL,
                        eg['part_to_long_edges'], R1, R1 + THIN_WALL, W - EDGE_TOL, W + EDGE_TOL),
        '(HOLD: the strap cross v2 CAD is new and Kai has not looked at it yet - look at '
        'hardware/cad/straps/strap_cross_v2.png before cutting)',
        '(THE PART: 54.5 x 64.5, four 24.6 x 4.0 slots for 20 mm webbing, two dia %.1f holes %.1f apart at X%.2f and '
        'X%.2f Y%.2f for the second fishing eye, countersunk 90 deg to dia %.1f on THIS face - the head side - so '
        'M3 countersunk screws sit flush against the head)' % (X.HOLE_D, X.EYE_PITCH, holes[0][0], holes[1][0],
                                                               holes[0][1], X.CSK_D),
        '(ORDER: T3 cuts each countersink in %d circles stepping down the cone; T1 bores each hole, cuts each slot - '
        'a ramp round it then one climb lap - then the pass on each long edge beside the lobe, then the outline LAST, '
        'roughed to %.1f then stepped down to free it, then one finishing lap. Measure the plate: %.2f to %.2f thick)'
        % (len(T3_LEVELS), OUTLINE_ROUGH[-1], T - 0.05, T + 0.05),
        '(Air blast on for the whole job, M7. Deburr every edge after: it sits on the head. README: '
        'hardware/cnc/straps/README.md, On a 60 wide strip)']


def thin_waste(surf, W, L, part_mask, y_band):
    """Waste thinner than THIN_WALL beside the long edges (a wall standing at the edge, or a feather point): the waste
    a THIN_WALL wide disk cannot reach. Returns each such bit's length, where it is and how far from the part."""
    from scipy.ndimage import binary_opening, distance_transform_edt, label
    xs, ys, (Xg, Yg) = grid(W, L)
    solid = surf > -T + 0.05
    r = int(round(THIN_WALL / 2 / N.PX))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    thin = solid & ~binary_opening(solid, structure=np.hypot(xx, yy) <= r + 0.01)
    thin &= (Yg >= y_band[0]) & (Yg <= y_band[1]) & ~part_mask
    lab, n = label(thin, structure=np.ones((3, 3)))
    dpart = distance_transform_edt(~part_mask) * N.PX
    bits = []
    for k in range(1, n + 1):
        m = lab == k
        ext = math.hypot(np.ptp(Xg[m]) + N.PX, np.ptp(Yg[m]) + N.PX)
        bits.append(dict(length=round(ext, 2), x=round(float(Xg[m].mean()), 1), y=round(float(Yg[m].mean()), 1),
                         to_the_part=round(float(dpart[m].min()), 2)))
    bits.sort(key=lambda b: -b['length'])
    return bits


def grid(W, L):
    nx, ny = int(round(W / N.PX)), int(round(L / N.PX))
    xs, ys = (np.arange(nx) + 0.5) * N.PX, (np.arange(ny) + 0.5) * N.PX
    return xs, ys, np.meshgrid(xs, ys, indexing='ij')


def pieces_and_clamps(surf, W, L, part_mask):
    """The pieces left on the tape, which is the part, which clamp zone holds each other piece, and the least gap from
    the cutter's edge to a clamp zone."""
    from scipy.ndimage import distance_transform_edt, label
    xs, ys, (Xg, Yg) = grid(W, L)
    lab, n = label(surf > -T + 0.05)
    cl = strip_clamps(W, L)
    zones = [(nm, (Xg >= x0) & (Xg <= x1) & (Yg >= y0) & (Yg <= y1)) for nm, x0, x1, y0, y1 in cl]
    ids = lab[part_mask & (lab > 0)]
    part_id = int(np.bincount(ids).argmax()) if ids.size else -1
    pieces, loose = [], []
    for k in range(1, n + 1):
        m = lab == k
        held = [nm for nm, z in zones if (m & z).any()]
        pc = dict(area_mm2=round(float(m.sum() * N.PX ** 2), 2), centre=[round(float(Xg[m].mean()), 1),
                  round(float(Yg[m].mean()), 1)], what='the part' if k == part_id else 'waste', clamped_by=held)
        pieces.append(pc)
        if k != part_id and not held:
            loose.append(pc)
    pieces.sort(key=lambda p: -p['area_mm2'])
    touched = surf < -0.005
    dist = distance_transform_edt(~touched) * N.PX
    gaps = {nm: round(float(dist[z].min()), 2) for nm, z in zones}
    return pieces, loose, gaps, part_id, lab


def overhang_of_moves(W, dx=0.0, dy=0.0):
    """From the posted file: how far the cutter's edge passes outside each long edge, and over which Y."""
    mv = N.moves(PROG)[0]
    xy = np.array([(p[0] + dx, p[1] + dy) for p in mv if p[0] is not None and p[2] is not None and p[2] < 0])
    left, right = R1 - xy[:, 0], xy[:, 0] + R1 - W
    o = (left > 0) | (right > 0)
    # the length of the edge the disk crosses: a chord of the cutter, at the edge
    gap = np.where(left > 0, xy[:, 0], W - xy[:, 0])
    half = np.sqrt(np.clip(R1 ** 2 - gap ** 2, 0, None))
    return dict(left=round(float(left.max()), 3), right=round(float(right.max()), 3),
                y=[round(float((xy[o, 1] - half[o]).min()), 2), round(float((xy[o, 1] + half[o]).max()), 2)]
                if o.any() else None)


def case_eval(name, W, dx, dy):
    """The posted program on a strip W wide, its zero off by dx, dy: is the part still good, is everything held?"""
    from scipy.ndimage import binary_dilation, binary_erosion, distance_transform_edt
    L = BLANK[1]
    surf, rapids, _ = simulate(dx=dx, dy=dy, size=(W, L))
    xs, ys, (Xg, Yg) = grid(W, L)
    Pf = np.c_[Xg.ravel(), Yg.ravel()]
    opts = features_pts['outline'] + (dx, dy)
    inside = inside_poly(opts, Pf).reshape(Xg.shape)
    part = inside.copy()
    for sp in features_pts['slots']:
        part &= ~inside_poly(sp + (dx, dy), Pf).reshape(Xg.shape)
    cs = np.zeros_like(part)
    for hx, hy in features_pts['holes']:
        r = np.hypot(Xg - hx - dx, Yg - hy - dy)
        part &= ~(r < X.HOLE_D / 2)
        cs |= r < X.CSK_D / 2 + 0.2
    core = binary_erosion(part, iterations=2)
    over = float(-surf[core & ~cs].min()) if (core & ~cs).any() else 0.0
    outside = ~inside
    d_out = distance_transform_edt(outside) * N.PX
    openings = binary_erosion(inside & ~part & ~cs, iterations=2)
    for hx, hy in features_pts['holes']:
        openings |= np.hypot(Xg - hx - dx, Yg - hy - dy) < X.HOLE_D / 2 - 0.2
    ring = outside & (d_out >= 0.2) & (d_out <= 1.0)
    thru = bool((surf[openings | ring] <= -T + 1e-6).all())
    margin = float(min(opts[:, 0].min(), W - opts[:, 0].max(), opts[:, 1].min(), L - opts[:, 1].max()))
    pieces, loose, gaps, _, _ = pieces_and_clamps(surf, W, L, core)
    oh = overhang_of_moves(W, dx, dy)
    kc = edge_geometry()['keep_clear_y']
    thin = thin_waste(surf, W, L, binary_dilation(inside, iterations=2), (kc[0] + dy, kc[1] + dy))
    why = []
    if margin <= 0:
        why.append('the part runs %.2f off the strip' % -margin)
    if over > 0.03:
        why.append('overcut %.2f into the part' % over)
    if not thru:
        why.append('not through all round')
    if min(gaps.values()) < 0.1:
        why.append('the cutter reaches the %s clamp' % min(gaps, key=gaps.get))
    elif min(gaps.values()) < CLAMP_CLEAR - 0.1:
        why.append('the cutter comes %.2f from the %s clamp zone, %.1f is the rule'
                   % (min(gaps.values()), min(gaps, key=gaps.get), CLAMP_CLEAR))
    if loose:
        why.append('%d loose piece(s) not under a clamp' % len(loose))
    if rapids:
        why.append('%d rapids cut' % len(rapids))
    if thin and thin[0]['length'] > THIN_RUN:
        why.append('waste under %.1f thick runs %.1f along the edge at Y%.1f' % (THIN_WALL, thin[0]['length'], thin[0]['y']))
    return dict(case=name, strip_width=W, zero_error_xy=[dx, dy], part_edge_to_strip_edge_min=round(margin, 2),
                overcut_max=round(over, 3), through_all_round=thru, pieces=len(pieces),
                waste_pieces=[dict(area_mm2=p['area_mm2'], centre=p['centre'], clamped_by=p['clamped_by'])
                              for p in pieces if p['what'] == 'waste'],
                loose_pieces=loose, clamp_gap_min=gaps, cutter_outside_left_edge=oh['left'],
                cutter_outside_right_edge=oh['right'], cutter_outside_y=oh['y'], rapids_that_cut=len(rapids),
                thin_waste_longest=thin[0] if thin else None, thin_waste_bits=len(thin),
                verdict='good' if not why else 'spoiled: ' + '; '.join(why)), surf


def sever_and_recut():
    """Simulate the posted file section by section (its comment lines). Find the section in which the strip is cut
    through into its final pieces, then measure what every later move takes from the waste pieces: a feather or a
    sliver the tool went back into would show here."""
    from scipy.ndimage import distance_transform_edt, label
    W, L = BLANK
    lines = open(PROG).read().splitlines()
    start = next(i for i, t in enumerate(lines) if t.startswith('G90'))
    secs, cur, title = [], [], 'start'
    for t in lines[start:]:
        if t.startswith('(') and cur:
            secs.append((title, cur))
            cur = []
        if t.startswith('('):
            title = t.strip('()')
        cur.append(t)
    secs.append((title, cur))
    nx, ny = int(round(W / N.PX)), int(round(L / N.PX))
    surf = np.zeros((nx, ny))
    state, prev, hist = {}, None, []
    for title, sec in secs:
        pts = N.moves(sec, state)[0]
        for p in pts:
            if p[0] is None or p[1] is None or p[2] is None:
                prev = None
                continue
            if prev is not None:
                N.cut(surf, [prev, p], 0, lambda a, b: (a, b))
            prev = p
        lab, n = label(surf > -T + 0.05)
        hist.append((title, n, surf.copy(), lab))
    n_end = hist[-1][1]
    k = next(i for i, h in enumerate(hist) if h[1] == n_end and all(g[1] == n_end for g in hist[i:]))
    title, _, S0, lab0 = hist[k]
    big = np.argsort(np.bincount(lab0.ravel())[1:])[::-1] + 1          # pieces by size: part and waste
    xs, ys, (Xg, Yg) = grid(W, L)
    part_id = lab0[int(round((OX) / N.PX)), int(round((OY - 20.0) / N.PX))]   # a point on the lobe
    waste = (lab0 > 0) & (lab0 != part_id)
    taken = np.where(waste, S0 - hist[-1][2], 0.0)
    cut0 = distance_transform_edt(S0 > -0.005) * N.PX                    # how far in from the cut, at the sever
    m = taken > 0.01
    return dict(cut_through_into_its_final_pieces_in=title, pieces_from_then_on=n_end,
                later_moves_take_from_the_waste=dict(cells=int(m.sum()), deepest=round(float(taken.max()), 3),
                                                     furthest_in_from_the_cut=round(float(cut0[m].max()), 2) if m.any() else 0.0),
                pieces_before_that=[(h[0][:40], h[1]) for h in hist[max(0, k - 3):k]])


def strip_checks(bad):
    """The strip's checks, replacing the 64 x 74 blank's one-frame check: README, "On a 60 wide strip"."""
    W, L = BLANK
    features_pts['holes'] = [(x + OX, y + OY) for x, y in X.holes()]
    eg = edge_geometry()
    rep = dict(edge_geometry=eg)
    cases, surfs = [], {}
    for name, w, dx, dy, promised in STRIP_CASES:
        c, s_ = case_eval(name, w, dx, dy)
        c['promised_good'] = promised
        cases.append(c)
        surfs[name] = s_
    nom = cases[0]
    rep['as_drawn'] = nom
    rep['stated_vs_simulated_overhang'] = dict(
        stated=eg['overhang'], simulated=max(nom['cutter_outside_left_edge'], nom['cutter_outside_right_edge']),
        stated_y=eg['outside_y'], simulated_y=nom['cutter_outside_y'])
    if abs(rep['stated_vs_simulated_overhang']['simulated'] - eg['overhang']) > 0.02 or \
            max(abs(a - b) for a, b in zip(eg['outside_y'], nom['cutter_outside_y'])) > 0.1:
        bad.append('the cutter overhang is not what the header states')
    if nom['verdict'] != 'good':
        bad.append('as drawn: ' + nom['verdict'])
    if len(nom['waste_pieces']) != 2 or any(not p['clamped_by'] for p in nom['waste_pieces']):
        bad.append('as drawn the waste is not 2 clamped pieces')
    for c in cases:
        if not c['promised_good']:
            continue
        if c['verdict'] != 'good':
            bad.append('%s: %s' % (c['case'], c['verdict']))
        if min(c['clamp_gap_min'].values()) < CLAMP_CLEAR - 0.1:
            bad.append('%s: a clamp zone is %.2f from the cutter edge' % (c['case'], min(c['clamp_gap_min'].values())))
        if c['thin_waste_longest'] and c['thin_waste_longest']['to_the_part'] < 1.0:
            bad.append('%s: a thin point of waste is on the part' % c['case'])
        if c['cutter_outside_y'] and not (eg['keep_clear_y'][0] <= c['cutter_outside_y'][0] and
                                          c['cutter_outside_y'][1] <= eg['keep_clear_y'][1]):
            bad.append('%s: the cutter leaves the strip outside the keep-clear Y range' % c['case'])
    rep['zero_and_width_cases'] = cases[1:]
    sr = sever_and_recut()
    rep['after_the_cut_through'] = sr
    if sr['later_moves_take_from_the_waste']['furthest_in_from_the_cut'] > 0.15:
        bad.append('a later move cuts into a waste piece after the strip is cut through')
    rep['_surf'] = surfs
    return rep


def picture_strip(surf, holes, slots, out, rep, fn):
    from PIL import Image, ImageDraw, ImageFont
    W, L = BLANK
    s, m = 10.0, 60
    img = Image.new('RGB', (int(W * s) * 2 + 3 * m, int(L * s) + 150), 'white')
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15)
    z = np.clip(-surf / T, 0, 1)
    rgb = (np.stack([230 - 200 * z, 232 - 200 * z, 236 - 190 * z], -1)).astype(np.uint8)
    hm = Image.fromarray(np.transpose(rgb, (1, 0, 2))[::-1]).resize((int(W * s), int(L * s)), Image.NEAREST)
    img.paste(hm, (m, 90))
    px = lambda x, y, x0=m: (x0 + x * s, 90 + (L - y) * s)
    for P in [out['pts']] + [sl['pts'] for sl in slots]:
        d.line([px(*q) for q in P[::5]] + [px(*P[0])], fill=(200, 0, 0), width=1)
    for nm, x0, x1, y0, y1 in strip_clamps(W, L):
        d.rectangle([px(x0, y1), px(x1, y0)], outline=(230, 120, 0), width=3)
        d.text(px(x0 + 1.0, y1 - 1.0), 'clamp', fill=(200, 90, 0), font=f)
    eg = rep['edge_geometry']
    ya, yb = eg['keep_clear_y']
    for xe, sgn in ((0.0, -1), (W, 1)):                      # keep clear: nothing against the long edge here
        xa, xb = px(xe, 0)[0], px(xe, 0)[0] + sgn * 14
        d.rectangle([min(xa, xb), px(0, yb)[1], max(xa, xb), px(0, ya)[1]], fill=(255, 200, 200), outline=(200, 0, 0))
    for fe in rep['as_drawn']['thin_waste_longest'] and [rep['as_drawn']['thin_waste_longest']] or []:
        q = px(fe['x'], fe['y'])
        d.ellipse([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], outline=(150, 0, 150), width=2)
    d.text((m, 10), 'Simulated (height map, 0.1 grid): dark = cut through; red = the part; orange = clamps;', fill='black', font=f)
    d.text((m, 30), 'pink bars = keep the long edges clear, Y %d-%d (the edge pass runs %.2f outside); purple = the '
           'thinnest waste point' % (ya, yb, eg['overhang'] + 0.0005), fill='black', font=f)
    x0 = 2 * m + int(W * s)
    d.rectangle([px(0, L, x0), px(W, 0, x0)], fill=(240, 240, 242), outline=(60, 60, 60))
    mv = N.moves(PROG)[0]
    col = {3: (0, 120, 0), 1: (0, 70, 200)}
    prev = None
    for p in mv:
        if p[0] is None or p[2] is None:
            prev = None
            continue
        if prev is not None and p[2] < 0 and not p[4]:
            d.line([px(prev[0], prev[1], x0), px(p[0], p[1], x0)], fill=col.get(p[3], (0, 0, 0)), width=1)
        prev = p
    for P in [out['pts']] + [sl['pts'] for sl in slots]:
        d.line([px(*q, x0) for q in P[::5]] + [px(*P[0], x0)], fill=(200, 0, 0), width=1)
    d.text((x0, 60), 'Toolpaths below Z0: green T3 countersinks, blue T1', fill='black', font=f)
    for xx in (m, x0):
        d.ellipse([xx - 5, 90 + L * s - 5, xx + 5, 90 + L * s + 5], fill=(210, 0, 0))
    d.text((m, 95 + L * s + 10), 'Strip %g x %g x 2.0, head side up, XY0 = red dot (front-left), long side along Y. '
           'Waste ends as 2 pieces: the frame (2 back clamps) and the front end (1 clamp)' % (W, L), fill='black', font=f)
    img.save(fn)


def main_strip(F, holes, slots, out, rep, bad, surf):
    import contextlib
    import io
    import nc_time
    surfs = rep.pop('_surf')
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        nc_time.report(PROG, True)
    tag = os.path.basename(PROG)[len('strap_cross_v2_'):-len('_T3_T1.cnc')]
    pic = os.path.join(HERE, 'sim_strap_cross_v2_%s.png' % tag)
    picture_strip(surf, holes, slots, out, rep, pic)
    summary = dict(program=os.path.relpath(PROG, GIZMO), stock_mm=[*BLANK, T], part_origin_on_strip=[round(OX, 3), round(OY, 3)],
                   holes_on_strip=[[round(a, 3), round(b, 3)] for a, b in holes],
                   clamp_zones=[dict(where=nm, x=[x0, x1], y=[y0, y1]) for nm, x0, x1, y0, y1 in strip_clamps(*BLANK)],
                   time=buf.getvalue().split('\n')[0], time_detail=buf.getvalue(), checks=rep, problems=bad,
                   picture=os.path.relpath(pic, GIZMO))
    json.dump(summary, open(os.path.join(HERE, 'check_strap_cross_v2_%s.json' % tag), 'w'), indent=1)
    print(json.dumps(summary, indent=1))
    sys.exit(1 if bad else 0)


def main():
    if '--stock' in sys.argv:
        k = sys.argv.index('--stock')
        a = [float(v) for v in sys.argv[k + 1:k + 3] if not v.startswith('-')]
        use_strip(a[0], a[1] if len(a) > 1 else None)
    F, holes, slots, out = build()
    rep, bad, surf, exp = check(F, holes, slots, out)
    if STRIP:
        return main_strip(F, holes, slots, out, rep, bad, surf)
    import contextlib
    import io
    import nc_time
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        nc_time.report(PROG, True)
    picture(surf, exp, holes, slots, out, os.path.join(HERE, 'sim_strap_cross_v2.png'))
    summary = dict(program=os.path.relpath(PROG, GIZMO), blank_mm=[*BLANK, T], part_origin_on_blank=[round(OX, 3), round(OY, 3)],
                   holes_on_blank=[[round(a, 3), round(b, 3)] for a, b in holes],
                   time=buf.getvalue().split('\n')[0], time_detail=buf.getvalue(), checks=rep, problems=bad,
                   picture='hardware/cnc/straps/sim_strap_cross_v2.png')
    json.dump(summary, open(os.path.join(HERE, 'check_strap_cross_v2.json'), 'w'), indent=1)
    print(json.dumps(summary, indent=1))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
