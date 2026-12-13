"""The eye's back in two: a wooden motor plate to machine, and a printed cup that carries the board on its lid.

    <python with trimesh, manifold3d, shapely, networkx, rtree> -I eye_back_split.py

reads   ../ref/eye_v63_bodies.mesh.json (v63's cover, hatch, servos, board, ...), ../ref/eye_front_built.mesh.json,
        ../ref/built_eye_back.mesh.json (back plate, saddle), ../back_skirt.json, ../eye_pivot.json,
        ../../../cnc/block1/front2 (the oak front as cut, which this never changes)
writes  ../eye_back_split/: eye_back_cup.stl, eye_pitch_seat.stl, eye_board_ref.stl (native frame),
        print/*.stl (print poses), eye_back_split.json (everything eye_back_split_step.py and stage('backsplit') read).
        eye_back_wood.stl only with --write-plate: the plate is cut (2026-12-10), so it is read back and checked instead.
        --printed builds the PLA cup instead of the oak one (both write eye_back_cup.stl)

Frame: the eye's native one (x up the module, y across, z out of the face, split face z = 0), mm.
Why each choice: ../docs/eye-back-split.md.
"""
import json
import math
import os
import sys

import numpy as np
import trimesh
from shapely.geometry import MultiPolygon, Point, Polygon, mapping as _mapping
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import eye_back_mesh as em      # noqa: E402

OUT = os.path.join(em.MASTER, 'eye_back_split')

# --- from fusion_master.py -----------------------------------------------------------------------------------
EYE_BACK_R, EYE_BACK_CX, EYE_BACK_CZ = 400.0, -25.2, -412.89
EYE_RING_Z = EYE_BACK_CZ + EYE_BACK_R          # -12.89
EYE_RAMP_XN = -7.4
FRONT_SCREWS = (((62.0, 32.0), 20, 16.0), ((62.0, -32.0), 20, 16.0),
                ((19.5, 28.5), 20, 13.8), ((19.5, -28.5), 20, 13.8),
                ((-19.3, 23.0), 10, 5.8), ((-19.3, -23.0), 10, 5.8))
SHELL_SCREWS_V63 = ((26.0, 31.0), (26.0, -31.0), (59.0, 32.0), (59.0, -32.0))
PLATE_SCREWS = ((-24.82, 17.38), (-24.82, -17.38), (-12.81, 27.46), (-12.81, -27.46))
COVER_PILOT = (2.1, 6.8)          # the master asks 7.0; the corn bit's flute is 7, so 6.8 (an M2.5 x 8 needs 5)
FRONT_PILOT_D = 2.1
PILOT_MAX = 6.8                # every pilot the corn bit bores (1.0, flute 7) stops 6.8 deep
EYE_HOLE_R = 27.0              # v63's window behind the eye, through cover and plate
# the back plate is flat now (eye_backplate_alu.py, for 3 mm aluminium or printed): the oak under the ring is faced
# flat to match instead of following the 400 mm arc. docs/eye-back-split.md, "The back plate in aluminium"
PLATE_SEAT_Z = EYE_RING_Z + 0.05     # -12.84: the plate's front (-12.89, the full 3.0 sheet) plus the master's seat gap
PLATE_SEAT_X1 = EYE_RAMP_XN + 0.15   # the flat runs this far, past the plate's edge, into the ramp's start

# --- the plate --------------------------------------------------------------------------------------------
Z_WOOD = -15.0                 # the plate's flat back: 2.5 of oak under the motors (their pockets floor at -12.5)
SHALLOW_Z = -6.0               # clearance pockets open at the face (horn and link sweeps) are cut to this
DEEP_Z = -12.5                 # anything v63 left open past SHALLOW_Z (the motor pockets) is cut to this, v63's floor
THROUGH_FROM = -13.2           # anything v63 left open past this goes right through (eye hole, yaw window, v63's
                               # two wire holes): its floor would be under 2 mm
TOP_Z = -0.35
SEAM_W = 0.6                   # openings narrower than this are the mesh's seams, not openings
CLEAR = 0.10
CORNER_R = 1.65                # the 3.175 bit plus a little: the 1.0 corn bit snapped (2026-12-06), so the plate's inside
                               # corners are the bit's (docs/eye-back-split.md, "Corners for the 3.175 bit"); was 0.55
MIN_WALL = 1.5
LIP_H = 1.0                    # v63's register lip, kept: the oak's 1.15 rebate takes it
CUP_MIN = 1.5                  # where the cup would be thinner than this under the plate, the plate takes it

# wires (Kai, 2026-12-06: "they don't need a lot of room ... just a small slot"; "machine channels so that it
# can go up through the thick sides"): a slot through the floor at each motor's far end, and channels down
# through the plate's thick sides into the room beside the board
FLOOR_SLOT = 3.4               # wide (x), at each motor pocket's far end; the motor's case end sits over it
SIDE_CH_W, SIDE_CH_L = 3.4, 9.0
SIDE_CH_N = 2                  # per side
GROOVE_D = 2.5                 # the rim groove from each channel in to the room beside the board

# the pitch seat: the master's pivot block grown down into a slot across the ring
SEAT_Y, SEAT_DEPTH, SEAT_CLEAR, SEAT_X = 4.05, 5.0, 0.10, (-36.0, -24.0)

# plate to cup: M3 countersunk from the split face, into M3 heat-set inserts in bosses inside the cup
M3_CLEAR_D, M3_HEAD_D, M3_HEAD_SINK = 3.4, 6.4, 0.2
# how the Z1 cuts the head's seat (2026-12-07, docs/eye-back-split.md "M3 heads in the lip"): T3, the 90 deg chamfer bit,
# has 1.54 of flute, so its shank needs the lip cleared round the hole and a shallow counterbore at the face; the cone
# starts from the counterbore's floor. The head (ISO 10642, dk 6.72 at most) then sits about 0.3 under the face
M3_LIP_CLEAR_R = 4.7           # the lip is cut away inside this, down to the face
M3_CB_R, M3_CB_DEPTH = 3.8, 0.35
M3_CSK_R = 3.3                 # the 90 deg cone's radius at the counterbore's floor
M3_INSERT_D, M3_INSERT_L, M3_TIP_D, M3_TIP_L = 4.0, 5.8, 3.2, 6.0   # M3 x 20 countersunk: 5.2 into the cup
M3_BOSS_WALL = 1.4

# --- the cup -------------------------------------------------------------------------------------------------
# Kai, 2026-12-07: "can you make the printed cup machinable". 'oak' (the default) machines it from two sides with no
# undercut; '--printed' gives the printed cup of 2026-12-06 back.
CUP_MODE = 'print' if '--printed' in sys.argv else 'oak'
CUP_WALL, CUP_LID = (2.0, 2.0) if CUP_MODE == 'print' else (2.5, 2.5)   # oak 2.5: at 3.0 the board no longer fits
PLATE_ROOM = (2.5, 2.5)        # the walls and lid of the room the plate was cut round (the oak cup's, 2026-12-08): the
                               # board, the M3s and the side channels are placed in it whichever cup is built
# in oak, screws thread the wood: Ø2.5 pilots for M3 in the pillars, Ø1.6 for M2 in the board's posts (corn bit)
OAK_M3_PILOT, OAK_M3_PILOT_L, OAK_M3_PILLAR_R = 2.5, 6.8, 3.75   # corn bit flute is 7: pilots stop at 6.8
OAK_M2_PILOT, OAK_M2_PILOT_L = 1.6, 5.0
WEB_GAP = 3.4                  # a pillar or post nearer a wall than this is joined to it (the 3.175 bit cannot pass)
EYE_PAD = (10.0, 54.0)         # oak: the fishing eye's footprint (x by y), on the back's level land (EYE_LAND below)
EYE_GRIP = 3.0                 # oak: pad + lid under each nut
T20_R = 3.175 / 2              # the bit that clears the cup's room
FILL_STEP = 0.5                # its slabs, for what it cannot reach
WING_Z = -21.0                 # the cup's own walls, below the skirt's wings
WIDE_X0 = 6.0                  # the cup goes the plate's full width from here up; None keeps v63's narrower hatch body
BAIL_X = 50.0                  # v63's printed strap bail stands off the hatch beyond this: gone, the fishing eye
                               # takes its place
# Kai, 2026-12-10: "it's still got like a weird step on the like back of it ... On like the back face. With the blocks
# that cover the motor, can you make it stretch like the rest of the plate?", then "also the oak cup". The cup's
# outside is now one face: its own back line z(x), the same right across, and the plate's full outline down to the
# cup's foot (docs/eye-back-split.md, "One face on the back"). exterior_below() and WIDE_X0 stay as they were: the
# plate is built from them, and the plate is cut.
BACK_X = (1.0, 71.0)           # the cup's back line runs over this x: from below its foot to past the outline's top end
ROOM_X1 = 68.0                 # the room is built from the back line only up to here (v63's top end beyond), so its far
                               # wall, and the board's USB edge 1.0 off it, stay where they were; past it the line only
                               # fills v63's shallow top shelf (x 68.2 to 70.6, its back at -23.6 to -25.2: a ledge 8 deep)
FOOT_BLEND = 3.0               # the legs' 1-in-3 ramp rounds into the hatch plane over this either side of where they
                               # cross (at v63's hatch foot, x 25.5 to 26, the surface dropped 0.2 more than the ramp)
TOP_BLEND = 1.5                # the hatch plane rounds onto v63's flat top end (z -32.4) over this either side (the hatch
                               # stood 0.2 proud of it at x 66)
EYE_LAND, LAND_RUN = (41.0, 51.0), 10.0   # oak: the fishing eye's level land, across the whole back at the hatch plane's
                               # height at EYE_X, blended into the plane over LAND_RUN each side (it was a raised pad)
# The oak plate went on the Z1 on 2026-12-10, cut from eye_back_wood.stl as written on 2026-12-08. It is still built
# here (the cup's checks need it, and the build must agree with what was cut) but no longer written: --write-plate
WRITE_PLATE = '--write-plate' in sys.argv

# the board: BC-EYE 45 x 35, flat (Kai, 2026-12-06: "untilt the board ... mounted flat"), on posts from the lid,
# parts up. Its three M2 holes and USB-C from hardware/electronics/pcb/EEG 1/EEG 1.kicad_pcb (board 170..215 x
# 20..55; USB-C J1 on the 20 edge). The board's 35 runs along x with the USB edge at the far (+x) end.
PCB = {'x0': 170.0, 'x1': 215.0, 'y0': 20.0, 'y1': 55.0, 't': 1.6, 'env': 4.5,
       'holes': {'H1': (173.0, 23.0), 'H2': (193.85, 47.525), 'H3': (212.0, 32.7)}, 'usb': (194.85, 22.85)}
BOARD_END_GAP = 1.0            # board's USB edge to the cup's inside wall
POST_MIN = 1.0                 # the shortest post, at the board's eye end
POST_R = 3.0
M2_INSERT_D, M2_INSERT_L, M2_TIP_D, M2_TIP_L = 3.2, 4.0, 1.8, 6.0
ENV_CLEAR = 0.5                # parts envelope to the plate's back
USB_WIN = (13.0, 7.5)          # the plug's overmould, 12.4 x 6.5, with room

# the fishing eye (Kai, 2026-12-06): about 52.5 long, holes 42.5 apart, bolted with tapered (ISO 10642) M3
# countersunk screws and nuts. The elastic runs along x under it, as it did under v63's bail.
EYE_HOLE_PITCH = 42.5
EYE_X = 46.0                   # where its holes sit on the lid, clear of the board's posts (checked below)
EYE_BOLT_D = 3.4
NUT_AF, NUT_T = 5.5, 2.4       # M3 nut
NUT_POCKET_AF, NUT_POCKET_R = 5.9, 1.0     # oak: its hex pocket, cut with the 2.0 corn bit (T9)
NUT_BOSS_R, NUT_BOSS_H = 4.4, 2.8         # the nut sits on the lid's inside face, in a hex pocket


# ==================================================================================================================
def master_cover(front):
    B = em.master_bodies()
    cover = em.mesh_of(B['Back cover (PC)'])
    prof = json.load(open(os.path.join(em.MASTER, 'back_skirt.json')))['profile_xz']
    foot = em.outer_union([em.section_outer(front, z) for z in (0.3, 1.0, 2.0)])
    cfoot = em.outer_union([em.section_outer(cover, z) for z in (-0.05, -2, -5, -10, -15, -20, -25, -30)])
    ramp = em.skirt_ramp(prof)
    pieces = []
    for p in em.poly_parts(foot.difference(cfoot)):
        if p.area < 0.5:
            continue
        i = em.boolean('intersection', em.prism(p, -40, 0.0), ramp)
        pieces += [q for q in i.split(only_watertight=False) if q.volume > 5.0]
    cover = em.union_all([cover] + pieces)
    for (x, y) in SHELL_SCREWS_V63:
        cover = em.boolean('union', cover, em.boolean('intersection', em.zcyl(x, y, -12, 0.0, 1.25), cover.convex_hull))
    cover, _ = em.drop_slivers(cover)
    return cover, sum(p.volume for p in pieces), B


def exterior_below(cover, hatch, outline):
    """The outside of v63's cover and hatch below the slab, every cavity filled: the solid swept up 31.5 mm (doubling)."""
    # v63's hatch sits in its rebate with 0.1 of fit all round: vertical slits a sweep cannot fill. The hatch is
    # fattened 0.35 sideways first, which closes them.
    H = em.to_mf(hatch)
    for a in range(8):
        t = math.radians(45 * a)
        H = H + em.to_mf(hatch).translate((0.35 * math.cos(t), 0.35 * math.sin(t), 0))
    A = em.to_mf(cover) + H
    A = A ^ em.to_mf(em.box(-60, 90, -60, 60, -60, -11.0))
    step = 0.5
    for _ in range(6):
        A = A + A.translate((0, 0, step))
        step *= 2
    A = A ^ em.to_mf(em.prism(outline, -60, -11.0))
    A = A - em.to_mf(em.zcyl(0, 0, -80, 10, EYE_HOLE_R, sections=256))
    ex = em.from_mf(A)
    # the hatch's outer face: a plane, fitted where the bail is not
    xs = np.arange(30.0, 66.1, 2.0)
    o = np.c_[xs, np.full(len(xs), 22.5), np.full(len(xs), -80.0)]
    loc, idx, _ = ex.ray.intersects_location(o, np.tile([0, 0, 1.0], (len(o), 1)), multiple_hits=False)
    zz = np.full(len(xs), np.nan); zz[idx] = loc[:, 2]
    k, c = np.polyfit(xs[~np.isnan(zz)], zz[~np.isnan(zz)], 1)
    plane = lambda x: k * x + c
    # the bail goes: below the hatch plane beyond BAIL_X
    n = np.array([-k, 0.0, 1.0]); n /= np.linalg.norm(n)
    keep = em.box(-60, 90, -60, 60, -0.0, 200)          # above the plane through (0, 0, c), normal n
    keep.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], n))
    keep.apply_translation((0, 0, c - 0.02))
    bail = em.boolean('difference', em.boolean('intersection', ex, em.box(BAIL_X, 90, -60, 60, -60, -11)), keep)
    ex = em.boolean('difference', ex, bail)
    # Kai, 2026-12-06: "make the back cup the same width as the rest of the back". From WIDE_X0 up (the saddle ends
    # at x 3.7) the sides drop straight from the plate's outline to the back's own line, the deepest of the middle
    # strip at each x, so the cup is as wide as the plate all the way down
    if WIDE_X0 is not None:
        xs = np.arange(WIDE_X0, 72.01, 0.5)
        zb = []
        for x in xs:
            o = np.array([[x, y, -80.0] for y in np.arange(-25, 25.1, 1.0)])
            loc, idx, _ = ex.ray.intersects_location(o, np.tile([0, 0, 1.0], (len(o), 1)), multiple_hits=False)
            zb.append(loc[:, 2].min() if len(loc) else None)
        pts = [(x, z) for x, z in zip(xs, zb) if z is not None]
        line = Polygon(pts + [(pts[-1][0], -11.0), (pts[0][0], -11.0)]).buffer(0)
        sweep = trimesh.creation.extrude_polygon(line, 200)            # (u, v, w) = (x, z, y)
        sweep.vertices = sweep.vertices[:, [0, 2, 1]] + np.array([0, -100, 0])
        trimesh.repair.fix_normals(sweep)
        wide = em.boolean('intersection', sweep, em.prism(outline.intersection(em.box2d(WIDE_X0, 90, -90, 90)), -60, -11.0))
        wide = em.boolean('difference', wide, em.zcyl(0, 0, -80, 10, EYE_HOLE_R, sections=256))
        ex = em.union_all([ex, wide])
    return ex, (k, c), (0.0 if bail.is_empty else bail.volume)


def back_line(ex, hk, hc, z_top_end, land):
    """The cup's back as z(x) over BACK_X, the same right across (2026-12-10; docs/eye-back-split.md, "One face on the
    back"). Returns xs, zs and the land's z (None without it).
    - the legs, from the cup's foot: v63's 1-in-3 ramp, read off its back beside the eye's window. The saddle stands
      RAMP_CLEAR behind that ramp up to x 3.7, so the legs keep it;
    - the hatch: v63's hatch plane, z = hk x + hc;
    - where the two cross, a parabola tangent to both over FOOT_BLEND each side. It is shallower than either, so it only
      takes oak away (v63's hatch foot stood 0.3 proud of the ramp: the seam across the back);
    - the top end: the plane rounded onto v63's flat bottom there (z_top_end) the same way (the hatch stood 0.2 proud);
    - land (oak): the fishing eye's level land, EYE_LAND, at the plane's height at EYE_X, joined to the plane by cubics
      tangent to both over LAND_RUN each side. The land replaces the raised pad: it is the step Kai saw."""
    xr = np.arange(3.0, 23.01, 1.0)
    o = np.array([[x, s * 29.5, -80.0] for x in xr for s in (1, -1)])
    loc, idx, _ = ex.ray.intersects_location(o, np.tile([0, 0, 1.0], (len(o), 1)), multiple_hits=False)
    zz = np.full(len(o), np.nan); zz[idx] = loc[:, 2]
    kr, cr = np.polyfit(np.repeat(xr, 2), zz, 1)
    assert abs(kr + 1 / 3.0) < 0.005 and np.nanmax(abs(kr * np.repeat(xr, 2) + cr - zz)) < 0.05, ('legs not on the ramp', kr)
    ramp = lambda x: kr * x + cr
    plane = lambda x: hk * x + hc

    def round_crease(x, z, xc, b, f1, f2):
        """A quadratic Bezier from f1 at xc - b to f2 at xc + b, its control point on the crease at xc."""
        m = abs(x - xc) < b
        t = (x[m] - xc + b) / (2 * b)
        z = z.copy()
        z[m] = (1 - t) ** 2 * f1(xc - b) + 2 * t * (1 - t) * f1(xc) + t ** 2 * f2(xc + b)
        return z

    xs = np.arange(BACK_X[0], BACK_X[1] + 1e-9, 0.25)
    flat = lambda x: np.full(np.shape(x), z_top_end)
    xc = (hc - cr) / (kr - hk)
    xt = (z_top_end - hc) / hk
    zs = np.maximum(np.maximum(ramp(xs), plane(xs)), z_top_end)
    zs = round_crease(xs, zs, xc, FOOT_BLEND, ramp, plane)
    zs = round_crease(xs, zs, xt, TOP_BLEND, plane, flat)
    z_land = None
    if land:
        (l0, l1), h = EYE_LAND, LAND_RUN
        assert xc + FOOT_BLEND <= l0 - h and l1 + h <= xt - TOP_BLEND, 'the blends overlap'
        z_land = plane(EYE_X)

        def hermite(x, x0, p0, m0, p1, m1):
            t = (x - x0) / h
            return ((2 * t ** 3 - 3 * t ** 2 + 1) * p0 + (t ** 3 - 2 * t ** 2 + t) * h * m0 +
                    (-2 * t ** 3 + 3 * t ** 2) * p1 + (t ** 3 - t ** 2) * h * m1)
        a = (xs >= l0 - h) & (xs < l0)
        zs[a] = hermite(xs[a], l0 - h, plane(l0 - h), hk, z_land, 0.0)
        zs[(xs >= l0) & (xs <= l1)] = z_land
        b = (xs > l1) & (xs <= l1 + h)
        zs[b] = hermite(xs[b], l1, z_land, 0.0, plane(l1 + h), hk)
    return xs, zs, z_land


def x_sweep(pts):
    """A polygon in (x, z) swept right across y."""
    m = trimesh.creation.extrude_polygon(Polygon(pts).buffer(0), 200)        # (u, v, w) = (x, z, y)
    m.vertices = m.vertices[:, [0, 2, 1]] + np.array([0, -100, 0])
    trimesh.repair.fix_normals(m)
    return m


def cup_exterior(ex, outline, xs, zs):
    """v63's outside below the slab (exterior_below) with the cup's back line laid over it: below the line it goes, and
    above it, out to the plate's outline, it is filled. So the back is one face, and the sides drop straight from the
    outline to it all the way down to the cup's foot (the legs beside the eye's window were v63's +-32 up to x 10.5:
    exterior_below's rays fell in the window below that)."""
    # Over xs, ex lies inside the outline, under z -11 and outside the window, so there the new outside is the fill
    # alone; v63's own surface is kept only beyond. (Cutting v63 at the line and filling back up to it left float32
    # slivers where the two surfaces nearly coincide, on the legs' ramp.)
    pts = [(float(x), float(z)) for x, z in zip(xs, zs)]
    x0, x1 = pts[0][0], pts[-1][0]
    fill = x_sweep(pts + [(x1, -11.0), (x0, -11.0)])
    fill = em.boolean('intersection', fill, em.prism(outline.intersection(em.box2d(x0, x1, -90, 90)), -60, -11.0))
    fill = em.boolean('difference', fill, em.zcyl(0, 0, -80, 10, EYE_HOLE_R, sections=256))
    keep = [em.boolean('intersection', ex, em.box(-90, x0, -90, 90, -90, 0)),
            em.boolean('intersection', ex, em.box(x1, 120, -90, 90, -90, 0))]
    return em.union_all([k for k in keep if not k.is_empty] + [fill])


def cup_room(ex, cupx, cup_foot, wall, lid):
    """The cup's cavity: its outside eroded by `wall` sideways (the meet of eight shifted copies, so walls are at
    least `wall` however the outside steps) and by `lid` upward, run out through the rim. The skirt's side wings
    are only 3 to 5 deep: kept solid, the cavity stays inside the cup's own walls below WING_Z."""
    ext = em.to_mf(em.union_all([cupx, em.prism(cup_foot, Z_WOOD - 0.5, Z_WOOD + 3.0)]))
    w = wall / math.cos(math.radians(22.5))
    cav = ext.translate((0, 0, lid))
    for a in range(8):
        t = math.radians(45 * a)
        cav = cav ^ ext.translate((w * math.cos(t), w * math.sin(t), 0))
    main = em.section_outer(ex, WING_Z).buffer(-w, join_style=2)
    cav = cav ^ em.to_mf(em.prism(main, -60, Z_WOOD + 3.0))
    cavity, _ = em.drop_slivers(em.from_mf(cav), 30.0)
    return cavity


def lid_at(cavity):
    return lambda x, y: (lambda l: l[:, 2].min() if len(l) else None)(
        cavity.ray.intersects_location([[x, y, -80]], [[0, 0, 1.0]])[0])


def sec_union(mesh, z0, z1, step=0.25):
    return unary_union([em.full_section(mesh, z) for z in np.arange(z1, z0 - 1e-9, -step)]).buffer(0)


def close_seams(g):
    return g.buffer(-SEAM_W / 2, join_style=2).buffer(SEAM_W / 2, join_style=2).intersection(g)


def seat_slot(clear=0.0):
    return em.box2d(SEAT_X[0], SEAT_X[1], -SEAT_Y - clear, SEAT_Y + clear)


def servo_dogbones(servos):
    """A dog-bone at each corner of each motor case that sits in a pocket (pitch, upper lid, lower lid): a disc just
    bigger than the bit, centred one bit-radius in from the corner along its bisector, so the 3.175 bit reaches the
    corner and the case seats (2026-12-07: with the bit's own R 1.65 corners the cases met the pocket corners).
    docs/eye-back-split.md, "Corners for the 3.175 bit"."""
    r_t = T20_R - 0.02
    out = []
    for n in ('Servo - pitch', 'Servo - upper lid', 'Servo - lower lid'):
        m = servos[n]
        foot = em.outer_union([em.section_outer(m, z) for z in np.linspace(m.bounds[0][2] + 0.3, min(m.bounds[1][2], -0.5), 5)])
        for poly in em.poly_parts(foot.buffer(CLEAR, join_style=2)):
            q = poly.simplify(0.15)
            pts = list(q.exterior.coords)[:-1]
            for k, v in enumerate(pts):
                a, b = np.array(pts[k - 1]), np.array(pts[(k + 1) % len(pts)])
                v = np.array(v)
                u1, u2 = (a - v) / np.linalg.norm(a - v), (b - v) / np.linalg.norm(b - v)
                if np.dot(u1, u2) < -0.5:          # straighter than 120 degrees: not a corner
                    continue
                bis = (u1 + u2) / np.linalg.norm(u1 + u2)
                if not q.contains(Point(*(v + bis * 0.2))):
                    continue                        # a reflex vertex of the case outline
                out.append(Point(*(v + bis * r_t)).buffer(r_t + 0.06, 32))
    return unary_union(out) if out else Polygon()


def cut_levels(cover, outline, extra_through, dogbones=None):
    """The plate's three cuts from the face, nested: to SHALLOW_Z, to DEEP_Z, and through."""
    slot_ring = seat_slot(SEAT_CLEAR + 0.5).difference(Point(0, 0).buffer(EYE_HOLE_R + 0.2, 256))
    raw = [outline.difference(sec_union(cover, TOP_Z, TOP_Z)),
           outline.difference(sec_union(cover, SHALLOW_Z, TOP_Z)),
           outline.difference(sec_union(cover, THROUGH_FROM, TOP_Z))]
    raw = [close_seams(r).difference(slot_ring) for r in raw]
    raw[2] = raw[2].union(extra_through)
    raw[1] = raw[1].union(raw[2])
    raw[0] = raw[0].union(raw[1])
    cuts, log = [], []
    for r in raw:
        wood = outline.difference(r)
        thin = em.open_round(wood, MIN_WALL / 2).intersection(wood)
        log.append('%.1f mm2' % (wood.area - thin.area))
        c = em.open_round(outline.difference(thin).buffer(CLEAR, join_style=1), CORNER_R).intersection(outline)
        cuts.append(c)
    if dogbones is not None and not dogbones.is_empty:
        cuts[1] = cuts[1].union(dogbones)
    cuts[1] = cuts[1].union(cuts[2]).intersection(outline)
    cuts[0] = cuts[0].union(cuts[1]).intersection(outline)
    return cuts, raw, log


def mapping(g):
    """GeoJSON of the polygons only (booleans can leave stray lines and points)."""
    return _mapping(MultiPolygon([q for q in em.poly_parts(g.buffer(0)) if q.area > 0.05]))


def board_xy(px, py, x_far):
    """BC-EYE coordinates (KiCad, parts side up) to the eye's native x, y."""
    return x_far - (py - PCB['y0']), -(px - (PCB['x0'] + PCB['x1']) / 2)


def hexagon(af):
    r = af / math.sqrt(3)
    return Polygon([(r * math.cos(math.radians(30 + 60 * i)), r * math.sin(math.radians(30 + 60 * i))) for i in range(6)])


def main():
    os.makedirs(os.path.join(OUT, 'print'), exist_ok=True)
    rep = {}
    front = em.master_front()
    oak, err = em.oak_as_cut(FRONT_SCREWS)
    print('oak as cut, placed by its six holes: %.3f mm' % err)
    cover, skirt_v, B = master_cover(front)
    hatch = em.mesh_of(B['Board hatch (placeholder)'])
    block = em.pivot_block()
    outline = em.outer_union([em.section_outer(cover, z) for z in (-3.0, -6.0, -9.0, -12.5)])
    ex, (hk, hc), bail_v = exterior_below(cover, hatch, outline)
    print('master cover %.2f cm3 (skirt %.2f); outside below the slab %.2f cm3, bail removed %.2f cm3; hatch plane'
          ' z = %.4f x %+.2f' % (cover.volume / 1000, skirt_v / 1000, ex.volume / 1000, bail_v / 1000, hk, hc))

    # ---- the cup's footprint and room, as the plate was built round them (2026-12-08) --------------------------
    # The plate, the board, the M3s and the side channels are placed from these, as cut. The cup itself is built from
    # its own outside further down (cup_exterior), which only differs below the plate's back.
    cup_foot = em.section_outer(ex, Z_WOOD - CUP_MIN)
    cupx = em.boolean('intersection', ex, em.prism(cup_foot, -60, Z_WOOD))
    cavity = cup_room(ex, cupx, cup_foot, *PLATE_ROOM)
    lid_in = lid_at(cavity)

    # ---- the board: flat, its USB edge BOARD_END_GAP off the far inside wall ----------------------------------
    zt = Z_WOOD - ENV_CLEAR - PCB['env'] - PCB['t']                 # the highest its back can sit
    far = []
    for zz in np.arange(zt - 2.0, zt + PCB['t'] + PCB['env'] + 0.01, 0.5):
        sec = em.full_section(cavity, zz)
        for yy in np.linspace(-22.5, 22.5, 19):            # the wall's nearest point across the board's width
            s = sec.intersection(em.box2d(0, 90, yy - 0.05, yy + 0.05))
            far.append(max([p.bounds[2] for p in em.poly_parts(s)] or [0.0]))
    x_far = min(far) - BOARD_END_GAP
    x_near = x_far - (PCB['y1'] - PCB['y0'])
    under = [(x, y, lid_in(x, y)) for x in np.linspace(x_near, x_far, 15) for y in np.linspace(-22.5, 22.5, 11)]
    miss = [(round(x, 1), round(y, 1)) for x, y, z in under if z is None]
    assert not miss, ('no cup under the board at', x_near, x_far, miss)
    floor = max(z for _, _, z in under)
    z_back = floor + POST_MIN
    assert z_back <= zt + 1e-6, ('board does not fit', z_back, zt)
    board = em.box(x_near, x_far, -22.5, 22.5, z_back, z_back + PCB['t'])
    env = em.box(x_near, x_far, -22.5, 22.5, z_back + PCB['t'], z_back + PCB['t'] + PCB['env'])
    posts = {h: board_xy(px, py, x_far) for h, (px, py) in PCB['holes'].items()}
    ux, uy = board_xy(*PCB['usb'], x_far)
    rep['board'] = {'x': [round(x_near, 2), round(x_far, 2)], 'y': [-22.5, 22.5], 'z_back': round(z_back, 2),
                    'parts_room': round(Z_WOOD - z_back - PCB['t'], 2),
                    'posts': {h: [round(a, 2) for a in p] for h, p in posts.items()}, 'usb_y': round(uy, 2)}
    print('board: x %.1f..%.1f, back at z %.2f, room over the board for parts %.2f (envelope %.1f)' % (
        x_near, x_far, z_back, Z_WOOD - z_back - PCB['t'], PCB['env']))

    # ---- wires: slots at each motor's far end, side channels beside the board ---------------------------------
    servos = {n: em.mesh_of(B[n]) for n in ('Servo - pitch', 'Servo - upper lid', 'Servo - lower lid', 'Servo - yaw')}
    floor_slots = []
    for n, m in servos.items():
        s = em.section_outer(m, m.bounds[0][2] + 0.3)               # the case's bottom
        x0, y0, x1, y1 = s.bounds
        floor_slots.append(em.box2d(x1 - FLOOR_SLOT, x1 + 0.3, y0 + 1.2, y1 - 1.2))
    floor_slots_u = unary_union(floor_slots)
    # first pass of the cuts, to find where the side channels and screws can go
    dogs = servo_dogbones(servos)
    cuts0, _, _ = cut_levels(cover, outline, floor_slots_u, dogs)
    wood_top0 = outline.difference(cuts0[0])
    keep_off_m3 = em.box2d(x_near - 1, x_far + 1, -23.5, 23.5).union(
        unary_union([Point(EYE_X, s * EYE_HOLE_PITCH / 2).buffer(NUT_BOSS_R + 1.0) for s in (1, -1)])).union(
        unary_union([Point(*p).buffer(POST_R + 1.0) for p in posts.values()]))
    # the oak front's six screws thread the plate: nothing new comes within MIN_WALL of their pilots (found by the CAM
    # prep, 2026-12-07: an M3 head and a side channel had landed on two of them)
    front_pilots = unary_union([Point(x, y).buffer(FRONT_PILOT_D / 2) for (x, y), _, _ in FRONT_SCREWS])
    # ---- plate to cup screws: full-height wood round the countersink, a boss's worth of cup under it ----------
    def m3_ok(x, y):
        if not wood_top0.buffer(-(M3_HEAD_D / 2 + MIN_WALL)).contains(Point(x, y)):
            return False
        if Point(x, y).buffer(max(M3_HEAD_D / 2, M3_CB_R) + MIN_WALL).intersects(front_pilots):
            return False
        if Point(x, y).buffer(M3_INSERT_D / 2 + M3_BOSS_WALL + 0.5).intersects(keep_off_m3):
            return False
        r = M3_INSERT_D / 2 + M3_BOSS_WALL
        pts = [(x, y)] + [(x + r * math.cos(t), y + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
        o = np.array([[px, py, Z_WOOD - 0.01] for px, py in pts])
        loc, idx, _ = cupx.ray.intersects_location(o, np.tile([0, 0, -1.0], (len(o), 1)), multiple_hits=True)
        for i in range(len(o)):
            zs = loc[idx == i][:, 2]
            if not len(zs) or zs.max() > Z_WOOD - M3_TIP_L - 1.0:
                return False
        return True
    m3 = []
    for sgn in (1, -1):                  # per side: the two that fit furthest apart
        ok = [(x, sgn * y) for x in np.arange(-5, 70, 1.0) for y in np.arange(14, 42, 1.0) if m3_ok(x, sgn * y)]
        if ok:
            pairs = [(math.dist(p, q), p, q) for i, p in enumerate(ok) for q in ok[i + 1:]]
            m3 += list(max(pairs)[1:]) if pairs else ok[:1]
    rep['m3'] = m3
    print('plate to cup M3 at', m3)

    # a channel goes straight down through the plate's thick side, lands on the cup's solid rim (not over the room
    # inside), and a groove in the rim's top carries the wires in to the room beside the board
    cav_top = em.full_section(cavity, Z_WOOD - 0.5)
    rim_top = em.section_outer(cupx, Z_WOOD - 0.5).buffer(-0.3).difference(cav_top.buffer(0.5))
    keep_off = em.box2d(x_near - 1, x_far + 1, -23.5, 23.5)        # beside the board, not over it
    eye_bosses = unary_union([Point(EYE_X, s * EYE_HOLE_PITCH / 2).buffer(NUT_BOSS_R + 1.0) for s in (1, -1)])
    post_keep = unary_union([Point(*p).buffer(POST_R + 1.0) for p in posts.values()])
    chans, grooves = [], []
    room_top = cav_top.buffer(-0.5)
    m3_keep_c = unary_union([Point(*p).buffer(M3_INSERT_D / 2 + M3_BOSS_WALL + 1.0) for p in m3]) if m3 else Polygon()
    for sgn in (1, -1):
        cands = []
        for x in np.arange(-5.0, 70.0, 0.5):
            for y in np.arange(23.0, 42.0, 0.5):
                c = em.stadium(x - (SIDE_CH_L - SIDE_CH_W) / 2, x + (SIDE_CH_L - SIDE_CH_W) / 2, sgn * y, SIDE_CH_W)
                # 0.5 over MIN_WALL: the final cuts round off and can come nearer than the first pass's
                if not wood_top0.buffer(-(MIN_WALL + 0.5)).contains(c) or c.buffer(MIN_WALL).intersects(front_pilots):
                    continue
                if room_top.contains(c) and not c.intersects(keep_off):   # straight down into the room by the board
                    if not (c.intersects(eye_bosses) or c.intersects(post_keep) or c.intersects(m3_keep_c)):
                        cands.append((x, sgn * y, c, c, 0.0))
                        break
                if not rim_top.contains(c):
                    continue
                # the groove: from the channel straight in to the room inside
                g = em.box2d(x - SIDE_CH_L / 2, x + SIDE_CH_L / 2, min(0, sgn * y), max(0, sgn * y)).intersection(
                    em.box2d(-90, 90, -45, 45))
                inner = g.intersection(cav_top)
                if inner.is_empty:
                    continue
                yi = max(q.bounds[3] for q in em.poly_parts(inner)) if sgn > 0 else min(q.bounds[1] for q in em.poly_parts(inner))
                if abs(yi) < 23.5:
                    continue                                       # it would come in over the board
                groove = em.box2d(x - SIDE_CH_W / 2, x + SIDE_CH_W / 2, min(yi, sgn * y) - 1.0 * (sgn < 0),
                                  max(yi, sgn * y) + 1.0 * (sgn > 0) * 0).union(c)
                m3_keep = unary_union([Point(*p).buffer(M3_HEAD_D / 2 + MIN_WALL) for p in m3]) if m3 else Polygon()
                if groove.intersects(eye_bosses) or groove.intersects(post_keep) or groove.intersects(m3_keep):
                    continue
                cands.append((x, sgn * y, c, groove, abs(sgn * y - yi)))
                break                                              # the one nearest the room at this x
        cands.sort(key=lambda t: t[0])
        for i in (np.linspace(0, len(cands) - 1, SIDE_CH_N).round().astype(int) if cands else []):
            chans.append(cands[i][:3])
            if cands[i][4] > 0 or not room_top.contains(cands[i][2]):
                grooves.append(cands[i][3])
    chan_u = unary_union([c for _, _, c in chans])
    groove_u = unary_union(grooves) if grooves else Polygon()
    rep['side_channels'] = [[round(x, 1), round(y, 1)] for x, y, _ in chans]
    print('side channels at', rep['side_channels'])

    # ---- the plate's cuts, final ----------------------------------------------------------------------------
    cuts, raw, log = cut_levels(cover, outline, floor_slots_u.union(chan_u), dogs)
    wood_top = outline.difference(cuts[0])
    print('plate: slivers under %.1f cut away per level: %s' % (MIN_WALL, ', '.join(log)))

    # ---- the plate ---------------------------------------------------------------------------------------------
    base = em.boolean('intersection', em.prism(outline, Z_WOOD, 0.0),
                      em.union_all([ex, em.box(-60, 90, -60, 60, -11.5, 5.0)]))   # overlapped: no inner face
    under = em.boolean('intersection', ex, em.prism(outline.difference(cup_foot), Z_WOOD - CUP_MIN - 0.01, Z_WOOD))
    lip_prof = em.full_section(em.mesh_of(B['Back cover (PC)']), LIP_H / 2).intersection(wood_top).buffer(0)
    wood = em.union_all([base, under, em.prism(lip_prof, -0.5, LIP_H)])
    for c, z in ((cuts[0], SHALLOW_Z), (cuts[1], DEEP_Z), (cuts[2], -60.0)):
        c = c.union(c.buffer(0.6).difference(outline.buffer(-0.01)))      # run out past the outline: no skins
        wood = em.boolean('difference', wood, em.prism(c, z, 5.0))
    wood = em.boolean('difference', wood, em.prism(seat_slot(SEAT_CLEAR), -SEAT_DEPTH, 5.0))
    for (x, y), length, fl in FRONT_SCREWS:
        wood = em.boolean('difference', wood, em.zcyl(x, y, max(fl - length - 1.5, -PILOT_MAX), 5.0, FRONT_PILOT_D / 2))
    wood = em.boolean('difference', wood, em.box(-60, PLATE_SEAT_X1, -60, 60, -60, PLATE_SEAT_Z))   # the flat seat
    for (x, y) in PLATE_SCREWS:
        zb = PLATE_SEAT_Z
        wood = em.boolean('difference', wood, em.zcyl(x, y, zb - 2.0, zb + COVER_PILOT[1], COVER_PILOT[0] / 2))
    for (x, y) in m3:
        rc = M3_CLEAR_D / 2                  # one revolved solid: the lip cleared, counterbore, 90 deg sink, shank
        prof = [(0, 5.0), (M3_LIP_CLEAR_R, 5.0), (M3_LIP_CLEAR_R, 0.0), (M3_CB_R, 0.0), (M3_CB_R, -M3_CB_DEPTH),
                (M3_CSK_R, -M3_CB_DEPTH), (rc, -M3_CB_DEPTH - (M3_CSK_R - rc)), (rc, Z_WOOD - 2.0),
                (0, Z_WOOD - 2.0)]
        hole = trimesh.creation.revolve(np.array(prof), sections=64)
        trimesh.repair.fix_normals(hole)
        hole.apply_translation((x, y, 0))
        wood = em.boolean('difference', wood, hole)
    wood = em.boolean('difference', wood, em.boolean('difference', cupx, em.box(-60, 90, -60, 60, Z_WOOD, 10)))
    wood, _ = em.drop_slivers(wood)

    # ---- the cup's own outside (2026-12-10): one face on the back, the plate's outline down to its foot ---------------
    xs_b, zs_b, z_land = back_line(ex, hk, hc, cover.bounds[0][2], CUP_MODE == 'oak')
    ex_cup = cup_exterior(ex, outline, xs_b, zs_b)
    cup_foot_c = em.section_outer(ex_cup, Z_WOOD - CUP_MIN)
    cupx_c = em.boolean('intersection', ex_cup, em.prism(cup_foot_c, -60, Z_WOOD))
    r = xs_b <= ROOM_X1 + 1e-9
    ex_room = cup_exterior(ex, outline, xs_b[r], zs_b[r])           # the room's own outside: v63's top end kept
    foot_room = em.section_outer(ex_room, Z_WOOD - CUP_MIN)
    cavity_c = cup_room(ex_room, em.boolean('intersection', ex_room, em.prism(foot_room, -60, Z_WOOD)), foot_room,
                        CUP_WALL, CUP_LID)
    lid_c = lid_at(cavity_c)
    dev = zs_b - (hk * xs_b + hc)                 # < 0: proud of the hatch plane, toward the head
    print('cup back line: x %.1f..%.1f; the land %s; most off the hatch plane over x 30..64: %.2f proud, %.2f under' % (
        xs_b[0], xs_b[-1], 'none' if z_land is None else 'z %.2f over x %g..%g' % (z_land, *EYE_LAND),
        -dev[(xs_b > 30) & (xs_b < 64)].min(), dev[(xs_b > 30) & (xs_b < 64)].max()))
    # the board and its posts were placed in the room as the plate was built: they must still fit the new room
    under_c = [lid_c(x, y) for x in np.linspace(x_near, x_far, 15) for y in np.linspace(-22.5, 22.5, 11)]
    assert None not in under_c and max(under_c) + POST_MIN <= z_back + 1e-6, ('board does not fit the new room', max(under_c))
    far_c = []
    for zz in np.arange(zt - 2.0, zt + PCB['t'] + PCB['env'] + 0.01, 0.5):
        sec = em.full_section(cavity_c, zz)
        for yy in np.linspace(-22.5, 22.5, 19):
            s = sec.intersection(em.box2d(0, 90, yy - 0.05, yy + 0.05))
            far_c.append(max([p.bounds[2] for p in em.poly_parts(s)] or [0.0]))
    assert min(far_c) - BOARD_END_GAP >= x_far - 0.05, ('the far wall moved', min(far_c), x_far)
    rep['cup_back'] = {'x': [float(xs_b[0]), float(xs_b[-1])], 'land_z': None if z_land is None else round(float(z_land), 3),
                       'land_x': list(EYE_LAND) if z_land is not None else None,
                       'board_floor': round(float(max(under_c)), 2)}

    # ---- the cup -------------------------------------------------------------------------------------------------
    cup = em.boolean('difference', cupx_c, cavity_c)
    adds = []
    pillar_r = M3_INSERT_D / 2 + M3_BOSS_WALL if CUP_MODE == 'print' else OAK_M3_PILLAR_R
    for (x, y) in m3:
        adds.append(em.boolean('intersection', em.zcyl(x, y, -60, Z_WOOD, pillar_r), cupx_c))   # a pillar from the lid
    for h, (x, y) in posts.items():
        adds.append(em.boolean('intersection', em.zcyl(x, y, -60, z_back, POST_R), cupx_c))
    if CUP_MODE == 'oak':
        # a pillar or post the 3.175 bit cannot get round is joined to the nearest wall by a web of its own width
        walls = em.full_section(cavity_c, Z_WOOD - 4.0)
        for (x, y), r, ztop in [(p, pillar_r, Z_WOOD) for p in m3] + [(p, POST_R, z_back) for p in posts.values()]:
            ring = walls.boundary
            d = ring.distance(Point(x, y)) - r
            if d < WEB_GAP:
                q = ring.interpolate(ring.project(Point(x, y)))
                ux, uy_ = q.x - x, q.y - y
                n = math.hypot(ux, uy_) or 1.0
                from shapely.geometry import LineString
                web = LineString([(x, y), (q.x + ux / n * 1.0, q.y + uy_ / n * 1.0)]).buffer(r, cap_style=2)
                adds.append(em.boolean('intersection', em.prism(web, -60, ztop), cupx_c))
    nrm = np.array([-hk, 0.0, 1.0]); nrm /= np.linalg.norm(nrm)     # the lid's inward normal
    eye_pts = []
    for s_ in (1, -1):
        y = s_ * EYE_HOLE_PITCH / 2
        eye_pts.append(np.array([EYE_X, y, hk * EYE_X + hc]))
    if CUP_MODE == 'print':
        for p_out in eye_pts:
            boss = em.axis_cyl(p_out - nrm * 1.0, p_out + nrm * (CUP_LID + NUT_BOSS_H), NUT_BOSS_R)
            boss = em.boolean('intersection', boss, em.box(-60, 90, -60, 60, -60, z_back - 0.4))   # flat under the board
            adds.append(em.boolean('intersection', boss, cupx_c))
        cup = em.union_all([cup] + [a for a in adds if not a.is_empty])
        for (x, y) in m3:
            cup = em.boolean('difference', cup, em.zcyl(x, y, Z_WOOD - M3_INSERT_L, Z_WOOD + 1, M3_INSERT_D / 2))
            cup = em.boolean('difference', cup, em.zcyl(x, y, Z_WOOD - M3_TIP_L, Z_WOOD + 1, M3_TIP_D / 2))
        for h, (x, y) in posts.items():
            cup = em.boolean('difference', cup, em.zcyl(x, y, z_back - M2_INSERT_L, z_back + 1, M2_INSERT_D / 2))
            cup = em.boolean('difference', cup, em.zcyl(x, y, z_back - M2_TIP_L, z_back + 1, M2_TIP_D / 2))
        for p_out in eye_pts:
            cup = em.boolean('difference', cup, em.axis_cyl(p_out - nrm * 2, p_out + nrm * (CUP_LID + NUT_BOSS_H + 2), EYE_BOLT_D / 2))
            cup = em.boolean('difference', cup, em.axis_prism(hexagon(NUT_AF + 0.2), p_out + nrm * CUP_LID, nrm, 0.0, 8.0))
        eye_info = {'grip': CUP_LID, 'nut_top': max((p + nrm * (CUP_LID + NUT_T))[2] + NUT_AF / math.sqrt(3) * abs(hk)
                                                   for p in eye_pts)}
    else:
        # the fishing eye sits on the back's level land (back_line; until 2026-12-10 a raised EYE_PAD pad on the tilted
        # lid, the step on the back): straight holes, nuts in flat-floored hex pockets inside
        assert EYE_LAND[0] <= EYE_X - EYE_PAD[0] / 2 and EYE_X + EYE_PAD[0] / 2 <= EYE_LAND[1], 'the eye is off its land'
        z_pad = z_land
        z_nut = z_pad + EYE_GRIP
        for p_out in eye_pts:
            x, y = p_out[0], p_out[1]
            adds.append(em.boolean('intersection', em.zcyl(x, y, -60, z_nut + NUT_T + 0.4, NUT_BOSS_R), cupx_c))
        cup = em.union_all([cup] + [a for a in adds if not a.is_empty])
        for (x, y) in m3:
            cup = em.boolean('difference', cup, em.zcyl(x, y, Z_WOOD - OAK_M3_PILOT_L, Z_WOOD + 1, OAK_M3_PILOT / 2))
        for h, (x, y) in posts.items():
            cup = em.boolean('difference', cup, em.zcyl(x, y, z_back - OAK_M2_PILOT_L, z_back + 1, OAK_M2_PILOT / 2))
        # what the Z1 cuts (hardware/cnc/eye_back/README.md): AF 5.9 with the 2.0 corn bit's R 1.0 corners; a 5.5 nut's
        # corners (r 3.175) clear the rounded ones (3.252) and it cannot turn (inradius 2.95)
        dog = hexagon(NUT_POCKET_AF).buffer(-NUT_POCKET_R, join_style=2).buffer(NUT_POCKET_R, 32)
        for p_out in eye_pts:
            x, y = p_out[0], p_out[1]
            cup = em.boolean('difference', cup, em.zcyl(x, y, z_pad - 2, z_nut + 10, EYE_BOLT_D / 2))
            pocket = em.prism(dog, z_nut, z_nut + 12.0)
            pocket.apply_translation((x, y, 0))
            cup = em.boolean('difference', cup, pocket)
        eye_info = {'grip': EYE_GRIP, 'nut_top': z_nut + NUT_T, 'z_pad': z_pad}
    if not groove_u.is_empty:                                     # the wire grooves in the rim's top
        cup = em.boolean('difference', cup, em.prism(groove_u, Z_WOOD - GROOVE_D, Z_WOOD + 1.0))
    uz = z_back + PCB['t'] + 1.63
    z_win_top = min(uz + USB_WIN[1] / 2, Z_WOOD + 1) if CUP_MODE == 'print' else Z_WOOD + 1   # oak: open from the rim
    cup = em.boolean('difference', cup, em.box(x_far - 1.0, 95, uy - USB_WIN[0] / 2, uy + USB_WIN[0] / 2,
                                               uz - USB_WIN[1] / 2, z_win_top))
    if CUP_MODE == 'oak':
        # what the 3.175 bit cannot reach from the rim (inside corners, gaps round the pillars and posts) is left as
        # oak: slab by slab, the room less its opening by the bit's radius. The room's sections nest (it is open to the
        # rim in every column), so each slab's opening is exactly what the cutter reaches there.
        notch = em.box2d(x_far - 1.5, 95, uy - USB_WIN[0] / 2 - 2, uy + USB_WIN[0] / 2 + 2)
        fills = []
        zs = np.arange(Z_WOOD - 0.25, cup.bounds[0][2], -FILL_STEP)
        for zz in zs:
            cz = em.full_section(cup, zz)
            room = em.section_outer(cupx_c, zz).difference(cz)
            parts = sorted(em.poly_parts(room), key=lambda q: -q.area)
            if not parts:
                continue
            main_room = parts[0]                                   # the cavity; pilots and pockets are their own bits
            miss = main_room.difference(em.open_round(main_room, T20_R)).difference(notch)
            miss = unary_union([q for q in em.poly_parts(miss) if q.area > 0.02])
            if not miss.is_empty:
                # down to the floor: below a point the bit cannot reach there is only oak or more of the same
                fills.append(em.prism(miss.buffer(0.02), -60.0, zz + FILL_STEP / 2 + 0.01))
        if fills:
            fill = em.boolean('intersection', em.union_all(fills), cupx_c)
            cup = em.union_all([cup, fill])
            print('cup: oak left where the 3.175 bit cannot reach: %.2f cm3' % (fill.volume / 1000))
    cup, _ = em.drop_slivers(cup, 20.0)
    wood_built, _ = em.drop_slivers(em.boolean('difference', wood, cup))      # the plate stops where the cup starts
    if WRITE_PLATE:
        wood = wood_built
    else:
        # the plate as cut (WRITE_PLATE above): read back, and the build, against this cup, must agree with it
        wood = trimesh.load(os.path.join(OUT, 'eye_back_wood.stl'))
        common = em.clash(wood_built, wood)
        print('plate: as cut (eye_back_wood.stl, not rewritten) %.3f cm3; built against this cup %.3f; %.3f mm3 of one'
              ' not in the other' % (wood.volume / 1000, wood_built.volume / 1000,
                                     wood.volume + wood_built.volume - 2 * common))
        assert wood.volume + wood_built.volume - 2 * common < 1.0, 'the plate as built no longer matches the plate as cut'

    # ---- the pitch seat --------------------------------------------------------------------------------------------
    seat = em.boolean('intersection', cover, em.prism(seat_slot(0.0), -SEAT_DEPTH, 0.0))
    seat, _ = em.drop_slivers(em.boolean('union', seat, block), 0.5)

    # ==================================================================================================================
    # checks
    plate = em.master_built('eye_backplate :: eye_backplate (PLA)')
    plate_flat = trimesh.load(os.path.join(OUT, 'eye_backplate_alu.stl'))     # eye_backplate_alu.py writes it
    saddle = em.master_built('eye_saddle :: eye_saddle (PLA)')
    board_all = em.union_all([board, env])
    pieces = {'plate': wood, 'cup': cup, 'seat': seat}
    fixed = {'master front': front, 'oak as cut': oak, 'back plate (master)': plate,
             'back plate (flat)': plate_flat, 'saddle': saddle, 'board+envelope': board_all}
    built = json.load(open(os.path.join(em.MASTER, 'ref', 'built_eye_back.mesh.json')))['bodies']
    rest = [em.master_built(k) for k in built if k.split(' :: ')[0] not in (
        'eye_front (PROPOSAL)', 'eye_front (oak)', 'eye_pivot_block (PROPOSAL)', 'eye_saddle', 'eye_backplate')]
    fixed['arms, stones, hub covers'] = em.union_all(rest)
    print('at rest, mm3 overlapping:')
    names = list(pieces)
    for i, a in enumerate(names):
        row = ['%s %.2f' % (n, em.clash(pieces[a], m)) for n, m in fixed.items()]
        row += ['%s %.2f' % (b, em.clash(pieces[a], pieces[b])) for b in names[i + 1:]]
        hits = ['%s %.2f' % (n, em.clash(pieces[a], em.mesh_of(d))) for n, d in B.items()
                if n not in ('Back cover (PC)', 'Blank (from sketch)', 'Board hatch (placeholder)')
                and not n.startswith('Front frame') and not n.startswith('Board 35')]
        hits = [h for h in hits if float(h.split()[-1]) > 0.01]
        print('  %-5s x %s; v63 bodies: %s' % (a, ', '.join(row), ', '.join(hits) or 'none'))
    # every screw that threads the plate has wood all round its pilot, over the pilot's whole depth
    def wall_round(x, y, r_pilot, z0, z1):
        for w in (MIN_WALL, 1.0, 0.5):
            ok = True
            for t in np.linspace(0, 2 * math.pi, 24, endpoint=False):
                px, py = x + (r_pilot + w) * math.cos(t), y + (r_pilot + w) * math.sin(t)
                loc, _, _ = wood.ray.intersects_location([[px, py, 10.0]], [[0, 0, -1.0]], multiple_hits=True)
                zs = np.sort(loc[:, 2])[::-1] if len(loc) else []
                runs = [(zs[i + 1], zs[i]) for i in range(0, len(zs) - 1, 2)]
                if not any(a_ <= z0 + 0.05 and b_ >= z1 - 0.05 for a_, b_ in runs):
                    ok = False; break
            if ok:
                return w
        return 0.0
    walls = []
    for (x, y), length, fl in FRONT_SCREWS:
        zb = max(fl - length - 1.5, -PILOT_MAX)
        walls.append(('front M2.5 (%g, %g)' % (x, y), wall_round(x, y, FRONT_PILOT_D / 2, zb, -0.2)))
    for (x, y) in PLATE_SCREWS:
        walls.append(('back plate M2.5 (%g, %g)' % (x, y), wall_round(x, y, COVER_PILOT[0] / 2, PLATE_SEAT_Z + 0.2,
                                                                         PLATE_SEAT_Z + COVER_PILOT[1])))
    print('  wood round each pilot in the plate (at least): ' + ', '.join('%s %.1f' % w for w in walls))
    assert all(w >= 1.0 for _, w in walls), ('a pilot without wood round it', walls)
    rep['pilot_walls'] = {k: v for k, v in walls}
    # motors on the oak: each case bottom to the pocket floor
    for n, m in servos.items():
        x, y = m.bounds[:, :2].mean(0)
        loc, _, _ = wood.ray.intersects_location([[x, y, m.bounds[0][2] - 0.01]], [[0, 0, -1.0]])
        print('  %-18s case bottom %.2f, oak under it at %s' % (n, m.bounds[0][2],
              'z %.2f' % loc[:, 2].max() if len(loc) else 'none (over an opening)'))
    # posts, nut bosses against the board
    print('  fishing eye: nut top to the board %.2f mm; screw length = the eye\'s base + %.1f (the tip flush with the'
          ' nut)' % (z_back - eye_info['nut_top'], eye_info['grip'] + NUT_T))
    # head gap: v63's cover + hatch against the cup
    pts, _ = trimesh.sample.sample_surface_even(cup, 20000, seed=1)
    pts = pts[pts[:, 2] < Z_WOOD - 0.5]
    g_cup = em.head_gap(pts)
    ref = em.union_all([cover, hatch])
    p2, _ = trimesh.sample.sample_surface_even(ref, 20000, seed=1)
    p2 = p2[p2[:, 2] < Z_WOOD - 0.5]
    g_ref = em.head_gap(p2)
    print('gap to the head (stage head model, horizontal): v63 cover + hatch %.2f, the cup %.2f; at the fishing eye'
          ' %.2f' % (g_ref.min(), g_cup.min(), em.head_gap(np.array(eye_pts)).min()))
    rep['head_gap'] = {'v63': round(float(g_ref.min()), 2), 'cup': round(float(g_cup.min()), 2),
                       'at_eye_base': round(float(em.head_gap(np.array(eye_pts)).min()), 2)}
    # machining: one solid run per vertical line
    P = np.array([(x, y) for x in np.arange(-33.5, 70.5, 0.4) for y in np.arange(-42.3, 42.4, 0.4)])
    loc, idx, _ = wood.ray.intersects_location(np.c_[P, np.full(len(P), 5.0)], np.tile([0, 0, -1.0], (len(P), 1)),
                                               multiple_hits=True)
    nr = np.bincount(idx, minlength=len(P))
    print('plate: vertical lines meeting it in more than one run: %d of %d; %.2f..%.2f, %.2f thick' % (
        int((nr > 2).sum()), int((nr > 0).sum()), wood.bounds[0][2], wood.bounds[1][2], wood.extents[2]))
    if CUP_MODE == 'oak':
        loc, idx, _ = cup.ray.intersects_location(np.c_[P, np.full(len(P), 5.0)], np.tile([0, 0, -1.0], (len(P), 1)),
                                                  multiple_hits=True)
        nr = np.bincount(idx, minlength=len(P))
        print('cup: vertical lines meeting it in more than one run: %d of %d; %.2f..%.2f, %.2f tall' % (
            int((nr > 2).sum()), int((nr > 0).sum()), cup.bounds[0][2], cup.bounds[1][2], cup.extents[2]))
        floor_z = min(z for z in [lid_c(x, y) for x in np.arange(0, 70, 2) for y in np.arange(-36, 37, 2)] if z is not None)
        print('cup: deepest cut from the rim %.2f (to the cavity floor at %.2f); 17 is the reach' % (Z_WOOD - floor_z, floor_z))
        notch_c = em.box2d(x_far - 1.5, 95, uy - USB_WIN[0] / 2 - 2, uy + USB_WIN[0] / 2 + 2)
        worst = 0.0
        for zz in np.arange(Z_WOOD - 0.25, floor_z, -FILL_STEP):      # the fill's own levels: between them the
            room = em.section_outer(cupx_c, zz).difference(em.full_section(cup, zz))   # sloped floor steps, as any raster
            parts = sorted(em.poly_parts(room), key=lambda q: -q.area)
            if parts:
                miss = parts[0].difference(em.open_round(parts[0], T20_R - 0.02).buffer(0.01)).difference(notch_c)
                if miss.area > worst:
                    worst, wz, wb = miss.area, zz, [round(v, 1) for v in miss.bounds]
        print('cup: the room the 3.175 bit cannot reach from the rim, worst level: %.2f mm2 (pilots and nut pockets'
              ' are bored and pocketed on their own)' % worst)
        if worst > 0:
            print('     at z %.1f, %s' % (wz, wb))
    for w in (1.5, 3.0):
        print('plate top profile under %.1f wide: %.2f mm2 (sharp outside corners)' % (
            w, wood_top.difference(wood_top.buffer(-w / 2).buffer(w / 2)).area))
    print('volumes: plate %.2f, cup %.2f, seat %.3f cm3' % (wood.volume / 1000, cup.volume / 1000, seat.volume / 1000))

    # ---- write ---------------------------------------------------------------------------------------------------
    for n, m in (('eye_back_wood', wood), ('eye_back_cup', cup), ('eye_pitch_seat', seat), ('eye_board_ref', board_all)):
        if n == 'eye_back_wood' and not WRITE_PLATE:
            continue                                       # the plate as cut stays as it is
        m.export(os.path.join(OUT, n + '.stl'))
        print('wrote %-15s %s, watertight %s' % (n, np.round(m.extents, 2).tolist(), m.is_watertight))
    if CUP_MODE == 'print':
        em.pose(cup, [('x', 180)]).export(os.path.join(OUT, 'print', 'eye_back_cup.stl'))  # rim down: flat, largest face
    em.pose(seat, []).export(os.path.join(OUT, 'print', 'eye_pitch_seat.stl'))        # on its bottom, teardrop up
    for n, m in (('master_front', front), ('back_plate', plate), ('saddle', saddle), ('cover_master', cover)):
        m.export(os.path.join(OUT, 'ref_' + n + '.stl'))
    spec = {'frame': 'eye native, mm; z 0 is the split face', 'z_wood': Z_WOOD, 'cup_min': CUP_MIN,
            'arc': {'r': EYE_BACK_R, 'cx': EYE_BACK_CX, 'cz': EYE_BACK_CZ}, 'ramp': {'x0': EYE_RAMP_XN, 'slope': 1 / 3.0},
            'plate_seat': {'z': PLATE_SEAT_Z, 'x1': PLATE_SEAT_X1},
            'outline': mapping(outline), 'outline_near': mapping(outline.intersection(em.box2d(-90, 5, -90, 90))),
            'outline_far': mapping(outline.intersection(em.box2d(5, 90, -90, 90))), 'under_profile': mapping(em.outer(outline).difference(cup_foot).intersection(outline)),
            'lip': {'z': LIP_H, 'profile': mapping(lip_prof)},
            'cuts': [{'to_z': z, 'profile': mapping(c.union(c.buffer(0.6).difference(outline.buffer(-0.01))))}
                     for c, z in ((cuts[0], SHALLOW_Z), (cuts[1], DEEP_Z), (cuts[2], 'through'))],
            'slot': {'x': SEAT_X, 'half_width': SEAT_Y + SEAT_CLEAR, 'floor_z': -SEAT_DEPTH},
            'holes': [{'x': x, 'y': y, 'd': FRONT_PILOT_D, 'from': 'top', 'z_bottom': max(fl - length - 1.5, -PILOT_MAX),
                       'what': 'front M2.5 x %d' % length} for (x, y), length, fl in FRONT_SCREWS] +
                     [{'x': x, 'y': y, 'd': COVER_PILOT[0], 'from': 'back', 'z_face': PLATE_SEAT_Z, 'depth': COVER_PILOT[1],
                       'what': 'back plate M2.5 x 8 countersunk'} for (x, y) in PLATE_SCREWS] +
                     [{'x': x, 'y': y, 'd': M3_CLEAR_D, 'from': 'top', 'through': True, 'csk_d': 2 * M3_CSK_R,
                       'csk_sink': M3_CB_DEPTH, 'cb_r': M3_CB_R, 'lip_clear_r': M3_LIP_CLEAR_R,
                       'what': 'M3 countersunk, plate to cup'} for (x, y) in m3],
            'report': rep}
    json.dump(spec, open(os.path.join(OUT, 'eye_back_split.json'), 'w'))


if __name__ == '__main__':
    main()
