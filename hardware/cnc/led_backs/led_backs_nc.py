"""
Flat 2.0 6061 backs for the four stone LEDs, replacing the printed LED caps (Kai, 2026-12-09: "Can you prepare
aluminium plates for the back of the LEDs ... make the slit a little bit bigger for where the wires go ... get rid of
some of the features as long as it's like a flat thing. Also, the slot kind of needs to be bigger anyway to put the
LEDs in"). README.md beside this file.

    ~/.local/share/crown-cad/bin/python -I led_backs_nc.py        # part STEP, program, checks, picture

The part keeps the printed cap's interface (hardware/cad/master/tools/stone_cups_print.py, led_cap): a dia 24 disc,
the two M3 clearance holes at y +-6.8 on the stone's long axis (into the cradle's heat-set inserts). It drops the rim
seat (a flat plate can't trap the rim; the cradle's press-fit dia 5.0 bore holds the LED, Kai 2026-12-06) and turns the
4 x 1.6 leg slot into a 6.0 x 8.5 obround along x: the LED (5.3 rim) passes through it, and so do its legs and wires.
Four on one footprint, long side along Y, one file: T1 bores, the slots, then the outlines last.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'wing_blades'))
import blades_nc as B                               # noqa: E402
from blades_nc import BP, H, GIZMO, R1              # noqa: E402

D, T = 24.0, 2.0                                    # the printed cap's dia; Kai's plate
HOLE_D, HOLE_Y = 2.4, 6.8                           # M2 clearance (Kai, 2026-12-10: "change the bolt holes for the plates to be
                                                    # M2 ones, since those are the heat inserts that seem to be actually fitting"),
                                                    # on the stone's long axis (the cap's SCREW_Y). T1 can't bore 2.4 and corn bits
                                                    # are out for small holes: a T2 mark, drilled 2.4 by hand
SPOT = 0.8                                          # T2 (30 deg V, 0.3 tip): 0.8 deep, about 0.7 wide, to start the drill
SLOT_W, SLOT_L = 6.0, 8.5                           # the LED and its wires pass through: was a 4 x 1.6 leg slot
N = 4
RING_OD, RING_ID = 24.0, 20.0                       # 2.0 spacer behind each arm's stone ring (Kai, 2026-12-10: "Add spacer rings"):
                                                    # the printed cradles' spigot stands 1.8 behind a 2 mm arm
GAP = B.GAP
PAD = 2 * R1 + B.STOCK + 0.05
EDGE = 1.0
OFFCUT = None                                       # set by --offcuts: the offcut's name, for the header
# Kai approved the suit engravings for the LED backs ("can you update the stone backs", via the wing session, 2026-12-10):
# graphics/engravings/led_backs.json, one suit per stone, in the disc's own frame (x along the slot, y through the holes)
ENG_JSON = os.path.join(GIZMO, 'graphics', 'engravings', 'led_backs.json')
STONES = ('green', 'yellow', 'pink', 'gray')         # swords (straight R), cups (straight L), wands (diagonal R), pentacles (diag L)
T2_S, T2_F, T2_PLUNGE = 12000, 300, 150            # as the arms' design A (arms_nc.py): small bits gently
T2_STEPS = (0.15, 0.30, 0.45)
FILL_STEP = 0.15                                    # fill rows: half the 0.3 tip, as the arms
# the ring bore pocketed (Kai, 2026-12-11: "for the next set of rings can you pocket the middle"), as arms_nc's stone bore
POCKET_STEP, POCKET_R0, F_POCKET, HELIX_STEP_POCKET = 1.0, 0.8, 600, 0.2
POCKET_LEVELS = (-0.5, -1.0, -1.5, -1.9)            # then Z_THRU, into the tape
OUT = os.path.join(HERE, 'nc')
PROG = os.path.join(OUT, 'led_backs_x4_rings_x4_strap_cross_x1_ONE_FILE_T2_T1.cnc')
CROSS_STEP = os.path.join(GIZMO, 'hardware', 'cad', 'straps', 'strap_cross.step')   # Kai, 2026-12-10: "a cross bracket for
N_CROSS = 1                                         # the elastic ... add it to that plate"; "I only need 1" (Kai, 2026-12-10)
GUIDE_LAP = 0.5


def part_step(fn):
    from build123d import Circle, SlotOverall, extrude, export_step, Pos
    f = Circle(D / 2) - Pos(0, HOLE_Y) * Circle(HOLE_D / 2) - Pos(0, -HOLE_Y) * Circle(HOLE_D / 2) - SlotOverall(SLOT_L, SLOT_W)
    s = extrude(f, T)
    export_step(s, fn)
    export_step(extrude(Circle(RING_OD / 2) - Circle(RING_ID / 2), T), fn.replace('led_back_2mm', 'led_spacer_ring_2mm'))
    return s


def circle_prims(c, r, ccw):
    """A full circle as two half arcs (a single full-circle arc reads as nothing to some code and everything to others)."""
    cx, cy = c
    a, b = (cx + r, cy), (cx - r, cy)
    return [BP.Prim('A', a, b, c, ccw), BP.Prim('A', b, a, c, ccw)]


def stadium_prims(c, length, half_w, ccw):
    """A stadium's centre-line length `length` (end centre to end centre), half width half_w, along x, as prims."""
    cx, cy = c
    e = length / 2
    p = [(cx - e, cy - half_w), (cx + e, cy - half_w), (cx + e, cy + half_w), (cx - e, cy + half_w)]
    prims = [BP.Prim('L', p[0], p[1]), BP.Prim('A', p[1], p[2], (cx + e, cy), True),
             BP.Prim('L', p[2], p[3]), BP.Prim('A', p[3], p[0], (cx - e, cy), True)]
    if not ccw:
        prims = [q.reversed() for q in reversed(prims)]
    return prims


def inward(w, d):
    """An inner wire offset by d into its opening, whichever way the wire runs (as cams_nc)."""
    from build123d import Kind
    a, b = (BP.wire_prims(w.offset_2d(sd, kind=Kind.ARC)) for sd in (d, -d))
    return B.no_slivers(a if abs(BP.signed_area(a)) < abs(BP.signed_area(b)) else b)


def cross_face():
    from build123d import Axis, Location, import_step
    s = import_step(CROSS_STEP)
    bb = s.bounding_box()
    assert abs(bb.size.Z - T) < 0.02 and abs(bb.size.X - 42.0) < 0.05 and abs(bb.size.Y - 55.0) < 0.05, bb
    top = s.faces().sort_by(Axis.Z)[-1]
    return top.moved(Location((-bb.min.X, -bb.min.Y, -top.center().Z)))


def crosses_from(faces):
    """Each placed cross face with its outline and slot toolpath loops."""
    out = []
    for k, F in enumerate(faces):
        w = F.outer_wire()
        slots = [dict(rough=inward(iw, R1 + B.STOCK), fin=inward(iw, R1), pts=np.array(B.W.wire_points(iw, 0.02)))
                 for iw in F.inner_wires()]
        assert len(slots) == 4
        bb = F.bounding_box()
        out.append(dict(name='strap cross %d' % (k + 1), F=F, rough=B.outward(w, R1 + B.STOCK), fin=B.outward(w, R1),
                        outline_pts=np.array(B.W.wire_points(w, 0.02)), slots=slots, box=(bb.min.X, bb.min.Y, bb.max.X, bb.max.Y)))
    return out


def nested():
    """Kai, 2026-12-10: "nest them more closely together". cams_nc's bottom-left nest (each part's four quarter turns, GAP
    between outlines) over a few widths across X; the smallest footprint that stays long along Y and inside the travel
    wins. The circles are round, so their turn changes nothing and is dropped (the discs keep their slot along X)."""
    sys.path.insert(0, os.path.join(HERE, '..', 'wing_blades'))
    import cams_nc as C
    from build123d import Axis, Circle, Location
    cf = cross_face()
    circ = Circle(D / 2).faces()[0]
    parts = [dict(name='cross', face=cf)] + [dict(name='c%d' % k, face=circ) for k in range(N + 4)]
    pad = 2 * (PAD + EDGE)
    best = None
    for U in range(56, 112, 4):
        lay, ext = C.nest(parts, float(U))
        Wf, Lf = math.ceil((ext[0] + pad) * 10) / 10, math.ceil((ext[1] + pad) * 10) / 10
        if Lf >= Wf and Lf <= 175.0 and (best is None or Wf * Lf < best[0]):
            best = (Wf * Lf, Wf, Lf, lay)
    if best is None:
        raise SystemExit('no nest fits 175 along Y')
    _, W, L, lay = best
    m = PAD + EDGE
    rot, tu, tv = lay[0]
    F = cf.rotate(Axis.Z, rot).moved(Location((m + tu, m + tv, 0)))
    circles = [(m + tu_, m + tv_) for _, tu_, tv_ in lay[1:]]
    return W, L, circles[:N], circles[N:], crosses_from([F])


def crosses_at(origins):
    """The strap cross bracket (42 x 55, four 24.6 x 4.0 webbing slots, R 4 and R 3 corners) from its STEP, one per origin
    (its bounding box's front-left corner), with its outline and slot toolpath loops."""
    from build123d import Axis, Location, import_step
    s = import_step(CROSS_STEP)
    bb = s.bounding_box()
    assert abs(bb.size.Z - T) < 0.02 and abs(bb.size.X - 42.0) < 0.05 and abs(bb.size.Y - 55.0) < 0.05, bb
    top = s.faces().sort_by(Axis.Z)[-1]
    top = top.moved(Location((-bb.min.X, -bb.min.Y, -top.center().Z)))
    out = []
    for k, (ox, oy) in enumerate(origins):
        F = top.moved(Location((ox, oy, 0)))
        w = F.outer_wire()
        slots = [dict(rough=inward(iw, R1 + B.STOCK), fin=inward(iw, R1), pts=np.array(B.W.wire_points(iw, 0.02)))
                 for iw in F.inner_wires()]
        assert len(slots) == 4
        out.append(dict(name='strap cross %d' % (k + 1), F=F, rough=B.outward(w, R1 + B.STOCK), fin=B.outward(w, R1),
                        outline_pts=np.array(B.W.wire_points(w, 0.02)), slots=slots,
                        box=(ox, oy, ox + 42.0, oy + 55.0)))
    return out


def eng_paths(stone, c):
    """A stone's suit as T2 paths moved to its disc's centre: each line, then each fill as its outline and zigzag rows
    (arms_nc.t2_engrave)."""
    e = json.load(open(ENG_JSON))['stones'][stone]
    assert abs(e.get('turn_deg', 0)) < 1e-9
    paths = [np.array(ln, float) + c for ln in e['lines']]
    for fl in e['fills']:
        P = np.array(fl, float) + c
        if BP.signed_area([BP.Prim('L', P[i - 1], P[i]) for i in range(len(P))]) < 0:
            P = P[::-1]
        path = [p for p in P] + [P[0]]
        y0, y1 = P[:, 1].min() + FILL_STEP / 2, P[:, 1].max() - FILL_STEP / 2
        flip = False
        for yy in np.arange(y0, y1 + 1e-9, FILL_STEP):
            xs = sorted(a[0] + (yy - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
                        for a, b in zip(P, np.roll(P, -1, axis=0)) if (a[1] - yy) * (b[1] - yy) < 0)
            if len(xs) >= 2 and xs[-1] - xs[0] > 1e-3:
                row = [np.array([xs[0], yy]), np.array([xs[-1], yy])]
                path += row[::-1] if flip else row
                flip = not flip
        paths.append(np.array(path))
    return e['suit'], paths


def build(W, L, centres, rings, crosses):
    os.makedirs(OUT, exist_ok=True)
    lines = ['(STONE LED BACKS x%d, SPACER RINGS x%d, STRAP CROSS x%d, 2.0 6061 - ONE FILE, ONE SETUP - %s %.1f x %.1f, X x Y, '
             'LONG SIDE ALONG %s - %s)' % (len(centres), len(rings), len(crosses), 'OFFCUT' if OFFCUT else 'FOOTPRINT', W, L,
                                         'X' if W > L else 'Y',
                                         'TOOLS T2 then T1: 2 tool changes' if centres else 'TOOL T1 only: 1 tool change'),
             ('(Z0 = THE TOP OF THE PLATE. XY0 = THE FOOTPRINT FRONT-LEFT CORNER: place it on any clean part of a 2.0 plate. '
              'Every cut stays %.1f inside the footprint. Tape only: clamps outside it)' % EDGE) if not OFFCUT else
             ('(Z0 = THE TOP OF THE OFFCUT. XY0 = ITS FRONT-LEFT CORNER. OFFCUT %s: the parts stay inside it, and near its '
              'edges the cutter runs off into the tape - tape only, and keep clamps and the bracket 6 mm or more from its '
              'edges)' % OFFCUT),
             '(EACH: dia %.0f, two %.1f holes at y +-%.1f for the M2 screws into the cradle inserts - T2 MARKS THEM, DRILL '
             '%.1f BY HAND - and a %.1f x %.1f slot for the LED and its wires. Backs, each engraved with its stone\'s suit on '
             'this face - it faces out, away from the stone: %s)'
             % (D, HOLE_D, HOLE_Y, HOLE_D, SLOT_W, SLOT_L, '; '.join('%s %s at X%.0f Y%.0f' % (STONES[k],
                                                                       json.load(open(ENG_JSON))['stones'][STONES[k]]['suit'], *c)
                                                                       for k, c in enumerate(centres))),
             '(RINGS: dia %.0f, bore %.0f, at %s; the bore slugs come free on the tape. STRAP CROSS BRACKET x%d, 42 x 55 '
             'with four slots for 20 mm webbing, nested with them - see sheet_led_backs.png)'
             % (RING_OD, RING_ID, ' '.join('X%.0f Y%.0f' % c for c in rings), len(crosses)),
             '(ORDER: T2 engraves each back\'s suit %.2f deep, then marks the %d M2 holes %.1f deep; T1 cuts each slot, then pockets each ring bore, then the crosses\' webbing '
             'slots, then the outlines LAST, which free every part onto the tape. Measure the plate: %.2f to %.2f thick)' % (T2_STEPS[-1], 2 * N, SPOT, T - 0.05,
                                                                                                        T + 0.05),
             '(Air blast on for the whole job, M7. README: hardware/cnc/led_backs/README.md)']
    for t in lines:
        assert t.count('(') == 1 and t.count(')') == 1, t
    g = BP.G()
    g.lines = lines + ['G90 G94', 'G17', 'G21']
    holes = [(cx, cy + s * HOLE_Y) for cx, cy in centres for s in (1, -1)]
    if holes:
        g.tool(2, T2_S, 'T2 - 30 deg V-bit, 0.3 tip: the suits engraved, then centre marks for the M2 holes, drilled %.1f by '
                        'hand' % HOLE_D)
        for k, c in enumerate(centres):                 # engraving first: each disc's suit, level by level, 0.15 a pass
            suit, paths = eng_paths(STONES[k], np.array(c))
            g.comment('%s stone back at X%.1f Y%.1f - %s engraved, %.2f deep in %d passes, F%d' % (STONES[k], c[0], c[1], suit,
                                                                                               T2_STEPS[-1], len(T2_STEPS), T2_F))
            for d in T2_STEPS:
                for P in paths:
                    g.go_to(*P[0])
                    g.line(z=B.Z_RAMP0, f=B.F_DOWN)
                    g.line(z=-d, f=T2_PLUNGE)
                    for q in P[1:]:
                        g.line(q[0], q[1], f=T2_F)
                    g.rapid(z=B.Z_TRAV)
        for x, y in [tuple(q[:2]) for q in BP.nearest_order(holes, (0.0, 0.0))]:
            g.comment('M2 hole centre mark, %.1f deep: drill %.1f by hand' % (SPOT, HOLE_D))
            g.go_to(x, y)
            g.line(z=B.Z_RAMP0, f=B.F_DOWN)
            g.line(z=-SPOT, f=100)
            g.rapid(z=B.Z_TRAV)
        g.end_tool()
    g.tool(1, B.S_CUT, 'T1 - Makera single-flute O-flute 3.175, aluminium: slots, then outlines')
    z_start = 0.1
    n = int(math.ceil((z_start - B.Z_THRU) / GUIDE_LAP - 1e-9))
    for c in centres:                                   # each slot: a ramp round its loop, a flat lap, one climb lap
        rp = BP.rotate_to(stadium_prims(c, SLOT_L - SLOT_W, SLOT_W / 2 - R1 - B.STOCK, True), B.here(g))
        fp = BP.rotate_to(stadium_prims(c, SLOT_L - SLOT_W, SLOT_W / 2 - R1, True), rp[0].p0)
        g.comment('LED slot at X%.1f Y%.1f - %.1f x %.1f: ramps round it, %d laps at F%d, %.2f left, then one climb lap F%d'
                  % (c[0], c[1], SLOT_W, SLOT_L, n, B.F_SLOT, B.STOCK, B.F_FIN))
        g.go_to(*rp[0].p0)
        g.line(z=B.Z_RAMP0, f=B.F_DOWN)
        g.line(z=z_start, f=B.F_DOWN)
        z = z_start
        for j in range(n):
            z1 = z_start - (z_start - B.Z_THRU) * (j + 1) / n
            g.path(rp, z, z1, B.F_SLOT)
            z = z1
        g.path(rp, z, z, B.F_SLOT)
        g.spindle(B.S_FIN)
        g.line(*fp[0].p0, f=B.F_FIN)
        g.path(fp, B.Z_THRU, B.Z_THRU, B.F_FIN)
        g.rapid(z=B.Z_TRAV)
        g.spindle(B.S_CUT)
    for c in rings:                                     # each ring's bore pocketed: no slug (Kai, 2026-12-11)
        cx, cy = c
        r_rough, r_fin = RING_ID / 2 - R1 - B.STOCK, RING_ID / 2 - R1
        radii = list(np.arange(POCKET_R0, r_rough, POCKET_STEP)) + [r_rough]
        lv = [z for z in POCKET_LEVELS if z > B.Z_THRU + 1e-9] + [B.Z_THRU]
        g.comment('Ring bore at X%.1f Y%.1f - dia %.0f pocketed, no slug: each level a helix down in the middle, %.1f a turn, '
                  'then climb circles out %.1f at a time at F%d to %.2f from the wall; then one climb lap at the size F%d'
                  % (cx, cy, RING_ID, HELIX_STEP_POCKET, POCKET_STEP, F_POCKET, B.STOCK, B.F_FIN))
        g.go_to(cx + POCKET_R0, cy)
        g.line(z=B.Z_RAMP0, f=B.F_DOWN)
        z = B.Z_RAMP0
        for zl in lv:
            g.line(cx + POCKET_R0, cy, f=B.F_HELIX)
            while z > zl + 1e-9:                            # helix down at the middle
                z = max(zl, z - HELIX_STEP_POCKET)
                for pr in circle_prims(c, POCKET_R0, True):
                    g.arc(pr, z, B.F_HELIX)
            for pr in circle_prims(c, POCKET_R0, True):
                g.arc(pr, zl, F_POCKET)
            for r in radii[1:]:                             # out, a full climb circle at each radius
                g.line(cx + r, cy, f=F_POCKET)
                for pr in circle_prims(c, r, True):
                    g.arc(pr, zl, F_POCKET)
            g.line(cx + POCKET_R0, cy, f=F_POCKET)
            z = zl
        g.spindle(B.S_FIN)
        g.line(cx + r_fin, cy, f=B.F_FIN)
        for pr in circle_prims(c, r_fin, True):
            g.arc(pr, B.Z_THRU, B.F_FIN)
        g.line(cx, cy, f=B.F_FIN)
        g.rapid(z=B.Z_TRAV)
        g.spindle(B.S_CUT)
    if ISLANDS and rings:                               # the waste in the middle of a tight cluster: bored away before it
        B.helix_op(g, ISLANDS, 2 * (R1 + 0.6), R1, 0.2, B.F_HELIX,   # is cut loose (Kai: "clump the parts more together")
                   'The waste island in the middle of the ring cluster: bored through, helix r 0.6, so nothing comes loose')
    for cr in crosses:                                  # the webbing slots, 4.0 wide: T1 has 0.41 a side, a gentle ramp
        for k, sl in enumerate(cr['slots']):
            rp = B.oriented(sl['rough'], True, B.here(g))
            fp = B.oriented(sl['fin'], True, rp[0].p0)
            g.comment('%s - webbing slot %d, 24.6 x 4.0: ramps round it, %d laps at F%d, %.2f left, then one climb lap F%d'
                      % (cr['name'], k + 1, n, B.F_SLOT, B.STOCK, B.F_FIN))
            g.go_to(*rp[0].p0)
            g.line(z=B.Z_RAMP0, f=B.F_DOWN)
            g.line(z=z_start, f=B.F_DOWN)
            z = z_start
            for j in range(n):
                z1 = z_start - (z_start - B.Z_THRU) * (j + 1) / n
                g.path(rp, z, z1, B.F_SLOT)
                z = z1
            g.path(rp, z, z, B.F_SLOT)
            g.spindle(B.S_FIN)
            g.line(*fp[0].p0, f=B.F_FIN)
            g.path(fp, B.Z_THRU, B.Z_THRU, B.F_FIN)
            g.rapid(z=B.Z_TRAV)
            g.spindle(B.S_CUT)
    # outlines last: climb, clockwise round the outside; discs and rings share the 24 OD, then the crosses
    outer = [('Disc' if c in centres else 'Ring', c, circle_prims(c, D / 2 + R1 + B.STOCK, False), circle_prims(c, D / 2 + R1, False))
             for c in centres + rings]
    for cr in crosses:
        rp = B.oriented(cr['rough'], False, (cr['box'][0], cr['box'][1]))
        outer.append((cr['name'], (cr['box'][0], cr['box'][1]), rp, B.oriented(cr['fin'], False, rp[0].p0)))
    for lbl, c, rp, fp in outer:
        g.comment('%s at X%.1f Y%.1f - outline roughing to %.1f, 0.5 a lap, F%d' % (lbl, c[0], c[1], B.OUTLINE_ROUGH[-1], B.F_SLOT))
        g.go_to(*rp[0].p0)
        g.line(z=B.Z_RAMP0, f=B.F_DOWN)
        z = B.Z_RAMP0
        for z1 in B.OUTLINE_ROUGH:
            g.path(rp, z, z1, B.F_SLOT)
            z = z1
        g.rapid(z=B.Z_TRAV)
    z = B.OUTLINE_ROUGH[-1]
    for z1 in B.OUTLINE_FREE:
        g.comment('Freeing, all %d - lap down to %.2f' % (len(outer), z1))
        for lbl, c, rp, fp in outer:
            g.go_to(*rp[0].p0)
            g.line(z=z, f=B.F_DOWN)
            g.path(rp, z, z1, B.F_SLOT)
            if z1 == B.OUTLINE_FREE[-1]:
                g.path(rp, z1, z1, B.F_SLOT)
            g.rapid(z=B.Z_TRAV)
        z = z1
    for lbl, c, rp, fp in outer:
        g.comment(lbl + ' at X%.1f Y%.1f - outline finishing lap, full depth, F%d, %d rpm' % (c[0], c[1], B.F_FIN, B.S_FIN))
        g.spindle(B.S_FIN)
        g.go_to(*rp[0].p0)
        g.line(z=B.Z_THRU, f=B.F_DOWN)
        g.line(*fp[0].p0, f=B.F_FIN)
        g.path(fp, B.Z_THRU, B.Z_THRU, B.F_FIN)
        g.rapid(z=B.Z_TRAV)
    g.spindle(B.S_CUT)
    g.end_tool()
    g.lines += ['G28', 'M30']
    H.write_program(PROG, g.lines, W, L)


def check(W, L, centres, rings, crosses):
    from scipy.spatial import cKDTree
    bad, rep = [], dict(rapid_xy_below_2=0, rapid_end_below_1=0)
    th = np.linspace(0, 2 * np.pi, 2400, endpoint=False)
    outl = [np.c_[cx + D / 2 * np.cos(th), cy + D / 2 * np.sin(th)] for cx, cy in centres]
    hole_pts, slot_pts = [], []
    for cx, cy in centres:
        for s in (1, -1):
            hole_pts.append(np.c_[cx + HOLE_D / 2 * np.cos(th), cy + s * HOLE_Y + HOLE_D / 2 * np.sin(th)])
        e, r = (SLOT_L - SLOT_W) / 2, SLOT_W / 2
        t = np.linspace(-1, 1, 600)
        half = np.linspace(-np.pi / 2, np.pi / 2, 600)
        slot_pts.append(np.vstack([np.c_[cx + e * t, np.full_like(t, cy - r)], np.c_[cx + e + r * np.cos(half), cy + r * np.sin(half)],
                                   np.c_[cx - e * t, np.full_like(t, cy + r)], np.c_[cx - e - r * np.cos(half), cy - r * np.sin(half)]]))
    ring_out = [np.c_[cx + RING_OD / 2 * np.cos(th), cy + RING_OD / 2 * np.sin(th)] for cx, cy in rings]
    ring_in = [np.c_[cx + RING_ID / 2 * np.cos(th), cy + RING_ID / 2 * np.sin(th)] for cx, cy in rings]
    cross_out = [cr['outline_pts'] for cr in crosses]
    cross_slots = [sl['pts'] for cr in crosses for sl in cr['slots']]
    tree = cKDTree(np.concatenate(outl + slot_pts + ring_out + ring_in + cross_out + cross_slots))   # M2 holes: metal to T1
    cut, cut2 = [], []
    for tool, mode, pts, raw in B.moves(PROG):
        if mode == 0:
            if (np.ptp(pts[:, 0]) > 1e-6 or np.ptp(pts[:, 1]) > 1e-6) and pts[:, 2].min() < 2 - 1e-6:
                rep['rapid_xy_below_2'] += 1
                bad.append('rapid in XY below Z2: ' + raw)
            if pts[-1, 2] < 1 - 1e-6:
                rep['rapid_end_below_1'] += 1
                bad.append('rapid ends below Z1: ' + raw)
            continue
        c = pts[pts[:, 2] < 0]
        if len(c):
            (cut2 if tool == 2 else cut).append(c)
    c1 = np.concatenate(cut)
    c2 = np.concatenate(cut2) if cut2 else np.zeros((0, 3))
    marks = np.array([(cx, cy + s * HOLE_Y) for cx, cy in centres for s in (1, -1)]).reshape(-1, 2)
    deep = c2[:, 2] < -T2_STEPS[-1] - 1e-6 if len(c2) else np.zeros(0, bool)
    at_mark = cKDTree(marks).query(c2[:, :2])[0] <= 1e-3 if len(c2) else np.zeros(0, bool)
    off2 = ~at_mark & deep
    eng = c2[~deep & ~at_mark] if len(c2) else np.zeros((0, 3))      # a mark's plunge passes the engraving depths too
    if len(eng):                                     # each groove's edge against its disc's edges: outline, slot, holes
        e_, r_ = (SLOT_L - SLOT_W) / 2, SLOT_W / 2
        cc = np.array(centres)
        k_ = np.argmin(np.hypot(eng[:, :1] - cc[:, 0], eng[:, 1:2] - cc[:, 1]), axis=1)
        lx, ly = eng[:, 0] - cc[k_, 0], eng[:, 1] - cc[k_, 1]
        d_out = D / 2 - np.hypot(lx, ly)
        d_slot = np.hypot(np.clip(np.abs(lx) - e_, 0, None), ly) - r_
        d_hole = np.minimum(np.hypot(lx, ly - HOLE_Y), np.hypot(lx, ly + HOLE_Y)) - HOLE_D / 2
        groove = 0.15 + (-eng[:, 2]) * math.tan(math.radians(15))
        clear = np.minimum(np.minimum(d_out, d_slot), d_hole) - groove
        rep['engraving_least_clearance'] = round(float(clear.min()), 3)
        rep['engraving_deepest'] = round(float(eng[:, 2].min()), 3)
        if clear.min() < 0.15:
            bad.append('engraving within %.3f of a disc edge, hole or slot' % clear.min())
    rep.update(T2_off_a_mark=int(off2.sum()), T2_deepest=round(float(c2[:, 2].min()), 3) if len(c2) else None, T2_marks=len(marks))
    if len(c2) and (off2.sum() or c2[:, 2].min() < -SPOT - 1e-6):
        bad.append('T2 off its marks at %d points, or deeper than %.2f' % (off2.sum(), SPOT))
    off = (c1[:, 0] - R1 < EDGE - 1e-6) | (c1[:, 0] + R1 > W - EDGE + 1e-6) | (c1[:, 1] - R1 < EDGE - 1e-6) | (c1[:, 1] + R1 > L - EDGE + 1e-6)
    rep['outside_edge'] = int(off.sum())
    d = tree.query(c1[:, :2])[0]
    inmat = np.zeros(len(c1), bool)
    for cx, cy in centres:
        r = np.hypot(c1[:, 0] - cx, c1[:, 1] - cy) < D / 2
        e, rr = (SLOT_L - SLOT_W) / 2, SLOT_W / 2
        dx = np.clip(np.abs(c1[:, 0] - cx) - e, 0, None)
        r &= np.hypot(dx, c1[:, 1] - cy) > rr
        inmat |= r
    for cx, cy in rings:
        rr_ = np.hypot(c1[:, 0] - cx, c1[:, 1] - cy)
        inmat |= (rr_ < RING_OD / 2) & (rr_ > RING_ID / 2)
    for cr in crosses:
        x0, y0, x1, y1 = cr['box']
        m = (c1[:, 0] > x0 - 1) & (c1[:, 0] < x1 + 1) & (c1[:, 1] > y0 - 1) & (c1[:, 1] < y1 + 1)
        if m.any():
            ins = B.inside(cr['outline_pts'], c1[m, :2])
            for sl in cr['slots']:
                ins &= ~B.inside(sl['pts'], c1[m, :2])
            inmat[np.where(m)[0]] |= ins
    gouge = inmat | (d < R1 - 0.005)
    rep.update(T1_into_a_disc=int(gouge.sum()), T1_least_wall_clearance=round(float((d - R1).min()), 4),
               T1_deepest=round(float(c1[:, 2].min()), 3))
    if off.sum() or gouge.sum() or c1[:, 2].min() < B.Z_THRU - 1e-6:
        bad.append('T1: %d past the edge margin, %d into a disc, deepest %.3f' % (off.sum(), gouge.sum(), c1[:, 2].min()))
    thru = cKDTree(c1[c1[:, 2] <= B.Z_THRU + 1e-6][:, :2])
    worst = {}
    for nm, pts in ([('outline', p) for p in outl] + [('slot', p) for p in slot_pts] + [('ring outline', p) for p in ring_out]
                    + [('ring bore', p) for p in ring_in] + [('cross outline', p) for p in cross_out]
                    + [('cross slot', p) for p in cross_slots]):
        e = float(np.abs(thru.query(pts[::4])[0] - R1).max())
        worst[nm] = max(worst.get(nm, 0.0), e)
        if e > 0.02:
            bad.append('%s not cut through all round: %.3f off R' % (nm, e))
    rep['through_all_round_worst_mm'] = {k: round(v, 4) for k, v in worst.items()}
    # the M2 holes against the rings they sit behind: inside the bore (the spigot and its inserts), clear of the wall
    rep['m2_hole_span_from_centre'] = [round(HOLE_Y - HOLE_D / 2, 2), round(HOLE_Y + HOLE_D / 2, 2)]
    rep['m2_hole_clear_of_ring_wall'] = round(RING_ID / 2 - (HOLE_Y + HOLE_D / 2), 2)
    if rep['m2_hole_clear_of_ring_wall'] < 0.5:
        bad.append('an M2 hole reaches the spacer ring wall')
    rep['offset_audit'] = 'the plate is flat and every rapid is at Z1 or higher over it: a zero off by +-0.5 keeps every rapid clear'
    return rep, bad


def picture(W, L, centres, rings, crosses, fn):
    from PIL import Image, ImageDraw, ImageFont
    s = 6.0
    img = Image.new('RGB', (int(W * s) + 300, int(L * s) + 80), 'white')
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 14)
    px = lambda x, y: (40 + x * s, 50 + (L - y) * s)
    d.rectangle([px(0, L), px(W, 0)], fill=(232, 233, 236), outline=(40, 40, 40), width=2)
    for cx, cy in centres:
        d.ellipse([px(cx - D / 2, cy + D / 2), px(cx + D / 2, cy - D / 2)], fill=(185, 190, 200), outline=(60, 60, 60))
        for sy in (1, -1):
            d.ellipse([px(cx - HOLE_D / 2, cy + sy * HOLE_Y + HOLE_D / 2), px(cx + HOLE_D / 2, cy + sy * HOLE_Y - HOLE_D / 2)], fill='white', outline='black')
        e, r = (SLOT_L - SLOT_W) / 2, SLOT_W / 2
        d.rounded_rectangle([px(cx - e - r, cy + r), px(cx + e + r, cy - r)], radius=r * s, fill='white', outline='black')
    for k, (cx, cy) in enumerate(centres):
        suit, paths = eng_paths(STONES[k], np.array((cx, cy)))
        for P in paths:
            d.line([px(*q) for q in P], fill=(70, 50, 30), width=2)
        lbl = '%s %s' % (STONES[k].upper(), suit)
        d.text((px(cx, cy - D / 2)[0] - 30, px(cx, cy - D / 2)[1] + 2), lbl, fill=(150, 0, 0), font=f)
    for cx, cy in rings:
        d.ellipse([px(cx - RING_OD / 2, cy + RING_OD / 2), px(cx + RING_OD / 2, cy - RING_OD / 2)], fill=(185, 190, 200), outline=(60, 60, 60))
        d.ellipse([px(cx - RING_ID / 2, cy + RING_ID / 2), px(cx + RING_ID / 2, cy - RING_ID / 2)], fill=(232, 233, 236), outline='black')
    for cr in crosses:
        d.polygon([px(*q) for q in cr['outline_pts'][::3]], fill=(185, 190, 200), outline=(60, 60, 60))
        for sl in cr['slots']:
            d.polygon([px(*q) for q in sl['pts'][::3]], fill=(232, 233, 236), outline='black')
    x0, y0 = px(0, 0)
    d.ellipse([x0 - 5, y0 - 5, x0 + 5, y0 + 5], fill=(210, 0, 0))
    d.text((10, 10), 'LED backs x%d, spacer rings x%d, strap cross x%d: %s %g x %g x 2.0, long side along %s; XY0 red dot'
           % (len(centres), len(rings), len(crosses), 'offcut' if OFFCUT else 'footprint', W, L, 'X' if W > L else 'Y'), fill='black', font=f)
    img.save(fn)
    return fn


G_C = D + GAP + 0.05                                # circle centre to centre
TIGHT_GAP = 2 * R1 + B.STOCK + 0.2                  # outline to outline when two rings share one channel (3.53)
ISLANDS = []                                        # waste islands a tight cluster leaves between its channels: bored out first
OFFCUTS = {                                         # Kai, 2026-12-10: "I've got 85 by 24 ... around 45 by 70, but try and get them
    # as low down as possible because there's a corner taking it out ... 55 by 105 ... 50 by 88". All long along Y.
    # Toolpaths may run off an offcut's edges ("it doesn't matter if the toolpaths go outside ... it's in the center of
    # something"), so a part needs only its own outline inside: the 24 strip takes 24 circles touching both edges.
    '55x105': dict(W=55.0, L=105.0, discs=4, rings=1),
    '24x85': dict(W=24.0, L=85.0, rings=2),
    '45x70': dict(W=45.0, L=70.0, rings=1),
    '50x88': dict(W=50.0, L=88.0, cross=1),
    '90x50': dict(W=90.0, L=50.0, rings=3, tight=True),             # Kai, 2026-12-11: "3 more rings ... 50 by 90", then "flip the axis": 90 across X
    '25x25': dict(W=25.0, L=25.0, rings=1),                         # Kai, 2026-12-11: "a file with just one spacer ring ... on an offcut ... as small as possible"
}
M_OFF = 0.5                                         # part outline to an offcut's edge (0 where the circle is the strip's width)


def offcut_layout(spec):
    """Circles zigzag in two columns, as low as they go: centres at the two sides, the step up the smallest that keeps
    G_C to the circle beside and the one above in its own column. A cross sits at the front, centred across."""
    W, L = spec['W'], spec['L']
    if spec.get('tight'):                            # Kai, 2026-12-11: "clump the parts more together, to the left"
        n = spec.get('rings', 0)
        assert n == 3 and not spec.get('discs') and not spec.get('cross'), spec
        side = D + TIGHT_GAP                         # neighbours share one outline channel: an equilateral triangle
        m = M_OFF
        pts = [(m + D / 2, m + D / 2), (m + D / 2 + side, m + D / 2), (m + D / 2 + side / 2, m + D / 2 + side * math.sqrt(3) / 2)]
        assert max(p[0] for p in pts) + D / 2 <= W - m + 1e-6 and max(p[1] for p in pts) + D / 2 <= L - m + 1e-6, (spec, pts)
        ISLANDS[:] = [(sum(p[0] for p in pts) / 3, sum(p[1] for p in pts) / 3)]
        return [], pts, []
    if W > L and not spec.get('cross'):              # long across X: lay out along Y in the turned frame, then swap x and y
        d_, r_, c_ = offcut_layout(dict(spec, W=L, L=W))
        return [(y, x) for x, y in d_], [(y, x) for x, y in r_], c_
    n = spec.get('discs', 0) + spec.get('rings', 0)
    m = M_OFF if W >= D + 2 * M_OFF else (W - D) / 2
    x1, x2 = m + D / 2, W - m - D / 2
    dx = x2 - x1
    step = max(math.sqrt(max(G_C ** 2 - dx ** 2, 0.0)), G_C / 2) if dx > 1e-6 else G_C
    if n == 1:
        pts = [(W / 2, m + D / 2)]
    else:
        pts = [((x1 if k % 2 == 0 else x2) if dx > 1e-6 else W / 2, m + D / 2 + k * step) for k in range(n)]
    if pts and pts[-1][1] + D / 2 > L - m + 1e-6:
        raise SystemExit('%s: %d circles need %.1f along Y' % (spec, n, pts[-1][1] + D / 2 + m))
    discs, rings = pts[:spec.get('discs', 0)], pts[spec.get('discs', 0):]
    crosses = []
    if spec.get('cross'):
        from build123d import Location
        cf = cross_face()
        ox = (W - 42.0) / 2
        assert ox >= 0 and 55.0 + 2 * M_OFF <= L, spec
        crosses = crosses_from([cf.moved(Location((ox, M_OFF, 0)))])
    return discs, rings, crosses


def offcuts():
    global PROG, OFFCUT, EDGE
    EDGE = -(2 * R1 + B.STOCK + 0.1)                # the cutter may run up to 3.4 past an offcut's edge, into the tape
    out = []
    for name, spec in OFFCUTS.items():
        ISLANDS[:] = []
        OFFCUT = '%s, %g across X x %g along Y' % (name, spec['W'], spec['L'])
        what = '_'.join(x for x in (('backs%d' % spec['discs']) if spec.get('discs') else '',
                                     ('rings%d' % spec['rings']) if spec.get('rings') else '',
                                     'cross' if spec.get('cross') else '') if x)
        PROG = os.path.join(OUT, 'offcuts', 'offcut_%s_%s.cnc' % (name, what))
        os.makedirs(os.path.dirname(PROG), exist_ok=True)
        discs, rings, crosses = offcut_layout(spec)
        build(spec['W'], spec['L'], discs, rings, crosses)
        rep, bad = check(spec['W'], spec['L'], discs, rings, crosses)
        import contextlib
        import io
        import nc_time
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            nc_time.report(PROG)
        pic = picture(spec['W'], spec['L'], discs, rings, crosses, os.path.join(HERE, 'offcut_%s.png' % name))
        top = max([y + D / 2 for _, y in discs + rings] + [c['box'][3] for c in crosses])
        out.append(dict(offcut=name, program=os.path.relpath(PROG, GIZMO), backs=discs, rings=rings,
                        cross=[c['box'] for c in crosses], parts_reach_y=round(top, 2), time=buf.getvalue().split('\n')[0],
                        checks=rep, problems=bad, picture=os.path.relpath(pic, GIZMO)))
    json.dump(out, open(os.path.join(HERE, 'check_offcuts.json'), 'w'), indent=1, default=float)
    print(json.dumps(out, indent=1, default=float))
    sys.exit(1 if any(o['problems'] for o in out) else 0)


def main():
    B.set_thickness(T)
    part_step(os.path.join(HERE, 'led_back_2mm.step'))
    if '--offcuts' in sys.argv:
        offcuts()
    W, L, centres, rings, crosses = nested()
    build(W, L, centres, rings, crosses)
    rep, bad = check(W, L, centres, rings, crosses)
    import contextlib
    import io
    import nc_time
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        nc_time.report(PROG)
    pic = picture(W, L, centres, rings, crosses, os.path.join(HERE, 'sheet_led_backs.png'))
    summary = dict(footprint_mm=[W, L, T], centres=[[round(a, 2), round(b, 2)] for a, b in centres],
                   rings=[[round(a, 2), round(b, 2)] for a, b in rings],
                   program=os.path.relpath(PROG, GIZMO), time=buf.getvalue().split('\n')[0], checks=rep, problems=bad,
                   part_step=os.path.relpath(os.path.join(HERE, 'led_back_2mm.step'), GIZMO), picture=os.path.relpath(pic, GIZMO))
    json.dump(summary, open(os.path.join(HERE, 'check_led_backs.json'), 'w'), indent=1)
    print(json.dumps(summary, indent=1))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
