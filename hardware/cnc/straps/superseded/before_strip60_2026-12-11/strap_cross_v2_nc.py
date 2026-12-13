"""
The strap cross, version 2, in 2.0 6061 on the Carvera Z1: one setup, head side up. T3 cuts the two countersinks,
then T1 bores the two M3 holes, cuts the four webbing slots and cuts the outline last. Tape plus clamps, no tabs.
Why every choice is what it is: README.md beside this file. Modelled on hardware/cnc/led_backs/led_backs_nc.py (the
version 1 program); its G-code writer and travel check are imported from eye_backplate_alu and block1, the small
helpers copied from wing_blades/blades_nc.py (that module imports the wings, which another session is editing).

    ~/.local/share/crown-cad/bin/python -I -B strap_cross_v2_nc.py

writes nc/strap_cross_v2_blank64x74_T3_T1.cnc, then simulates it in a height map (block1/nc_sim.py), checks it
against the part, writes check_strap_cross_v2.json and sim_strap_cross_v2.png.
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


def simulate(shift_z=0.0):
    W, L = BLANK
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


def main():
    F, holes, slots, out = build()
    rep, bad, surf, exp = check(F, holes, slots, out)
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
