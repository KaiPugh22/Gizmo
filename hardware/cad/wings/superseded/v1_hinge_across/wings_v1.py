"""
The wing for the crown: her "4646 Geared Swing", finished and fitted under the eye.

    ~/.local/share/crown-cad/bin/python -I wings.py            build every part, write step/ stl/ wings.json
    ~/.local/share/crown-cad/bin/python -I wings_check.py      sweep the motion, check every pose (writes check.json)
    ~/.local/share/crown-cad/bin/python -I wings_render.py     pictures in docs/

Why each thing is the shape it is: README.md beside this file. This script keeps her solids as they came out of
her Fusion file (source/her_step/, exported unchanged from source/4646 Geared Swing.f3d) and adds to them.

FRAMES
  W, "wing frame": her own design frame. The blades pivot on +Z through the origin, her cassette slides along Y,
     her book hinge turns about a line parallel to Y. Every part is modelled here first.
  Crown, the band frame of the master (x across, + the wearer's right; y forward; z up, 0 on the band's centreline).
     With the wing up (swing 0) W X -> crown z, W Y -> crown x, W Z -> crown y, the blade pivot at PIVOT.
  Swing theta, 0 = up over the eye, THETA_REST = hanging at rest. The swinging parts turn by R_x(-theta) about the
     hinge line; the base parts stay put.
"""
import json
import math
import os

import numpy as np
from build123d import (Axis, Box, Compound, Cylinder, Face, Location, Plane, Pos, Rot, Solid, Vector, Wire,
                       export_step, export_stl, import_step, offset, Kind, extrude, Polyline, make_face)

HERE = os.path.dirname(os.path.abspath(__file__))
HER = os.path.join(HERE, 'source', 'her_step')

# ---------------------------------------------------------------------------------------------------------------
# Her mechanism, as she left it (numbers read from her file; source/her_inventory.json, her_sketches.json)
# ---------------------------------------------------------------------------------------------------------------
RIB_Z = (2.0, 8.8, 15.6)                        # each rib's plate starts this high (her occurrence offsets)
RIB_OPEN = (33.554, 3.871, -41.829)             # rib angles at cassette travel 0 = spread (her pose)
RIB_SPAN = (-47.5506, -26.8694, 8.8251)         # change over the 12 mm that closes them (her motion links 3, 5, 7)
TRAVEL = 12.0                                   # the cassette moves -Y by this to close the fan
PEG = ((-8.0907, 8.3127), (-9.2432, 3.8163), (-9.0826, -1.9990))   # follower centres, in each rib's own frame
RIB_NAMES = ('leading', 'middle', 'lower')
RIB_T = 3.0                                     # her ribs are 3.0 thick: the blades stay 3.0 (6061 plate)

# ---------------------------------------------------------------------------------------------------------------
# What this script adds
# ---------------------------------------------------------------------------------------------------------------
CORNER_R = 1.65         # inside corners for the 3.175 compression bit (Kai: R >= 1.6); same as the back plate
FOLLOWER_D = 3.0        # follower: 3 x 6 steel dowel, Loctite 648 into a bored 3.2 hole; rides her 3.5 slots
FOLLOWER_HOLE = 3.2
FOLLOWER_BELOW = 3.0    # how far it stands below the blade (her pegs stood 3.1)
PIVOT_HOLE = None       # her rib pivot hole is kept as drawn (read back in report())

HINGE = (-10.0, 8.75)   # W (X, Z) of the swing line. Mid-stack in Z, so the blades sit as far forward up as down
WALL_EXT = 30.0         # her guide wall runs on from Y 15 to here, to carry the right cheek
CHEEK_T = 3.0
BOSS_R = (6.5, 5.5)     # hinge bosses, left (carries her sector) and right
AXLE_D = 3.2            # M3 axles at both ends of the hinge

ARM_X = (-21.0, -17.0)  # the cassette's drum arm: her spine runs on along +Y at the top
ARM_Z = (19.0, 23.5)
DRUM_Y = (34.5, 54.0)   # fixed drum cam, coaxial with the hinge, right end (its arm plate runs on to 58.0)
DRUM_R = 12.5           # outer radius
GROOVE = (3.3, 2.3)     # groove width x depth for the 3.0 pin
PIN_D = 3.0             # drum follower: 3 x 8 dowel in the arm's end
RISE = 75.0             # the fan opens over the last RISE degrees of the swing, closed for the rest
BLEND = 0.15            # constant-velocity rise with this fraction blended at each end
THETA_REST = 165.0      # hanging, 15 deg forward of straight down, held by gravity on the rest stop
THETA_OVER = 4.0        # groove and stops run this far past each end

# her book hinge, in its own local frame: sector axis at the origin, local Z = the axis. Her sector, 24T pinion and
# leaf all share one frame in her file; this places that frame. The pinion sits PINION_DIR from the hinge.
HB_Y0 = -29.5           # W Y of the book hinge's local Z = 0 (leaf -34.5..-30.9, teeth -30.5..-26.5, hub to -25)
PINION_ANGLE = 270.0    # W angle (from +X toward +Z) of the pinion seen from the hinge: 270 = straight behind
PINION_PHASE = 7.5      # her pinion's tooth phase on the servo for her sector turned by sector_turn(): mid of the
                        # 6.75..8.25 window with no overlap, 0.16 mm backlash at every swing angle (wings_check.py)

# where it goes on the crown (README "Where it goes")
PIVOT = (0.0, 150.0, -18.0)     # crown position of the blade pivot with the wing up

# MG90S, as modelled (22.8 x 12.2 x 28.5 overall, 32.2 over the tabs)
SERVO = dict(L=22.8, W=12.2, H=22.5, shaft_from_end=5.9, bump_d=11.8, bump_h=2.5, spline_d=4.8, spline_h=3.5,
             tab_span=32.2, tab_t=2.5, tab_z=15.6, tab_hole=2.2, tab_hole_c=27.8)


# ---------------------------------------------------------------------------------------------------------------
# Kinematics
# ---------------------------------------------------------------------------------------------------------------
def rib_angle(i, s):
    """Rib i's angle (deg, about +Z) at closing travel s (0 = spread, TRAVEL = closed). Her slots are the exact path
    of each peg under this linear law (checked in wings_check.py)."""
    return RIB_OPEN[i] + RIB_SPAN[i] * s / TRAVEL


def open_fraction(theta):
    """0 closed .. 1 spread, against the swing angle. Constant-velocity rise with BLEND at each end."""
    u = 1.0 - min(max(theta, 0.0), RISE) / RISE          # 0 where the rise starts, 1 with the wing up
    b = BLEND
    v = 1.0 / (1.0 - b)                                  # peak slope, against the mean
    if u < b:
        return v * u * u / (2 * b)
    if u > 1 - b:
        return 1.0 - v * (1 - u) ** 2 / (2 * b)
    return v * (u - b / 2)


def travel(theta):
    """Cassette closing travel at swing theta."""
    return TRAVEL * (1.0 - open_fraction(theta))


def w_to_crown():
    """4x4: W -> crown with the wing up."""
    M = np.eye(4)
    M[:3, :3] = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)   # rows: crown x = W Y, y = W Z, z = W X
    M[:3, 3] = PIVOT
    return M


def hinge_crown():
    """Crown (y, z) of the hinge line."""
    return PIVOT[1] + HINGE[1], PIVOT[2] + HINGE[0]


def swing(theta):
    """4x4 in crown: the swinging parts at theta, applied after w_to_crown()."""
    yh, zh = hinge_crown()
    t = math.radians(-theta)
    R = np.eye(4)
    R[1, 1], R[1, 2], R[2, 1], R[2, 2] = math.cos(t), -math.sin(t), math.sin(t), math.cos(t)
    T, Ti = np.eye(4), np.eye(4)
    T[1, 3], T[2, 3] = yh, zh
    Ti[1, 3], Ti[2, 3] = -yh, -zh
    return T @ R @ Ti


def loc(M):
    """4x4 numpy -> build123d Location."""
    from OCP.gp import gp_Trsf
    t = gp_Trsf()
    t.SetValues(*[float(M[r, c]) for r in range(3) for c in range(4)])
    return Location(t)


def mat_rz(deg, tz=0.0, tx=0.0, ty=0.0):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    M = np.eye(4)
    M[:2, :2] = [[c, -s], [s, c]]
    M[:3, 3] = (tx, ty, tz)
    return M


def rib_mat(i, s):
    """W placement of rib i's own frame."""
    return mat_rz(rib_angle(i, s), tz=RIB_Z[i])


def cassette_mat(s):
    M = np.eye(4)
    M[1, 3] = -s
    return M


def hb_mat():
    """W placement of her book-hinge frame (sector, pinion, leaf): local Z -> W +Y, the pinion (local (-24, 0))
    at PINION_ANGLE from the hinge."""
    a = math.radians(PINION_ANGLE)
    lx = -np.array([math.cos(a), 0, math.sin(a)])        # local +X points away from the pinion
    lz = np.array([0, 1.0, 0])
    ly = np.cross(lz, lx)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = lx, ly, lz
    M[:3, 3] = (HINGE[0], HB_Y0, HINGE[1])
    return M


# ---------------------------------------------------------------------------------------------------------------
# Her solids
# ---------------------------------------------------------------------------------------------------------------
def her(name):
    return import_step(os.path.join(HER, name)).solids()


def her_parts():
    fr = her('01_Fixed_frame_and_common_pivot.step')
    ca = her('02_Compact_cam_cassette_12_mm_travel.step')
    return dict(
        foot=fr[0],                      # mounting foot, guide wall, shoulders, lips, bolt seat: kept
        retired_servo_envelope=fr[1], retired_servo_saddle=fr[2], retired_riser=fr[3], retired_output_axis=fr[4],
        spine=ca[0], cam=[ca[1], ca[2], ca[3]], retired_rack=ca[4],
        rib=[her('01_Leading_rib.step')[0], her('02_Middle_rib.step')[0], her('03_Lower_rib.step')[0]],
        sector=her('Book_hinge_wing_sector_gear.step')[0],
        pinion=her('Book_hinge_motor_pinion.step')[0],
        leaf=her('Book_hinge_fixed_mounting_leaf.step')[0],
        retired_pinion16=her('MF90_rack_drive_pinion.step')[0],
    )


# ---------------------------------------------------------------------------------------------------------------
# Blades: her ribs as 3 mm 6061 plate
# ---------------------------------------------------------------------------------------------------------------
def top_face(solid, z):
    fs = [f for f in solid.faces() if abs(f.center().Z - z) < 1e-4 and abs(f.normal_at().Z) > 0.999]
    fs.sort(key=lambda f: -f.area)
    return fs[0]


def blade(rib):
    """Her rib with the integral peg and its root boss taken off (they cannot come out of plate), every inside corner
    of the outline opened to CORNER_R, and a bored hole for the dowel follower at her peg's centre. Her pivot hole stays."""
    plate = rib & Box(400, 100, RIB_T, align=None).moved(Location((-100, -50, 0)))
    f = top_face(plate, RIB_T)
    outer = Face(f.outer_wire())
    closed = offset(offset(outer, CORNER_R, kind=Kind.ARC), -CORNER_R, kind=Kind.ARC)
    down = Location((0, 0, -RIB_T))                 # the top face's outline, brought down to the plate's underside
    b = extrude(closed.moved(down), RIB_T)
    for w in f.inner_wires():
        b = b - extrude(Face(w).moved(down), RIB_T)
    return b, outer, closed


def blade_part(P, i):
    b, _, _ = blade(P['rib'][i])
    return b - follower_hole(i)


def follower(i):
    x, y = PEG[i]
    return Cylinder(FOLLOWER_D / 2, RIB_T + FOLLOWER_BELOW, align=None).moved(Location((x, y, -FOLLOWER_BELOW)))


def follower_hole(i):
    x, y = PEG[i]
    return Cylinder(FOLLOWER_HOLE / 2, 20, align=None).moved(Location((x, y, -10)))


# ---------------------------------------------------------------------------------------------------------------
# Cassette: her spine and cam plates, the rack off, an arm on to the drum
# ---------------------------------------------------------------------------------------------------------------
def pin_axis():
    """The drum pin's line in W (cassette at travel 0): from the arm's centre toward the hinge."""
    c = np.array([(ARM_X[0] + ARM_X[1]) / 2, (ARM_Z[0] + ARM_Z[1]) / 2])
    h = np.array(HINGE)
    d = (h - c) / np.linalg.norm(h - c)
    return c, d, float(np.linalg.norm(h - c))


def pin_y_open():
    return DRUM_Y[1] - 2.0 - PIN_D / 2 - 0.5


def cassette(P):
    """Spine + three cam plates (hers, untouched) + the drum arm and its pin hole. Built at travel 0 (spread)."""
    body = P['spine']
    for c in P['cam']:
        body = body + c
    y_end = pin_y_open() + PIN_D / 2 + 1.8
    arm = Box(ARM_X[1] - ARM_X[0], y_end - 17.5, ARM_Z[1] - ARM_Z[0], align=None).moved(
        Location((ARM_X[0], 17.5, ARM_Z[0])))
    arm = arm - Solid.make_cylinder(DRUM_R + 0.8, 400, Plane(origin=(HINGE[0], -200, HINGE[1]), z_dir=(0, 1, 0)))
    body = body + arm
    return body - pin_solid(PIN_D / 2 + 0.05, extra=6)


def pin_solid(r=PIN_D / 2, extra=0.0):
    """The drum pin, or its hole (r bigger, extra longer outward)."""
    c, d, dist = pin_axis()
    r_tip = DRUM_R - GROOVE[1] + 0.4                       # 0.4 short of the groove's floor
    r_out = dist + (ARM_Z[1] - ARM_Z[0]) / 2 - 0.8 + extra  # most of the way through the arm
    h = np.array(HINGE)
    p0 = h - d * r_tip
    L = r_out - r_tip
    y = pin_y_open()
    cyl = Solid.make_cylinder(r, L, Plane(origin=(p0[0], y, p0[1]), z_dir=(-d[0], 0, -d[1])))
    return cyl


# ---------------------------------------------------------------------------------------------------------------
# Frame: her foot and guide wall, run on to carry two cheeks with the hinge bosses
# ---------------------------------------------------------------------------------------------------------------
def hull2d(pts):
    pts = sorted(set(map(tuple, np.round(np.asarray(pts, float), 6))))
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def xz_plate(outline, y0, y1):
    """A plate in the W XZ plane from an (X, Z) outline, Y y0..y1."""
    pts = [(x, y0, z) for x, z in outline]
    f = make_face(Polyline(*pts, close=True))
    return extrude(f, amount=y1 - y0, dir=(0, 1, 0))


def circle_pts(cx, cz, r, n=48):
    return [(cx + r * math.cos(2 * math.pi * k / n), cz + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def cheek(y0, y1, boss_r, window=None):
    wall = [(-25.1, -4.5), (-21.0, -4.5), (-21.0, 23.5), (-25.1, 23.5)]
    pts = wall + circle_pts(HINGE[0], HINGE[1], boss_r)
    if window:
        (x0, x1), (z0, z1) = window
        pts += [(x0 - 1.6, z0 - 1.6), (x1 + 1.6, z0 - 1.6), (x1 + 1.6, z1 + 1.6), (x0 - 1.6, z1 + 1.6)]
    plate = xz_plate(hull2d(pts), y0, y1)
    if window:
        (x0, x1), (z0, z1) = window
        plate = plate - Box(x1 - x0, y1 - y0 + 2, z1 - z0, align=None).moved(Location((x0, y0 - 1, z0)))
    bore = Solid.make_cylinder(AXLE_D / 2, 200, Plane(origin=(HINGE[0], -100, HINGE[1]), z_dir=(0, 1, 0)))
    return plate - bore


SLIDE_CLEAR = 0.2       # her spine sat on the wall's face with no gap: 0.2 off the wall's face along the slide
SLEEVE_BORE = 4.1       # bosses and her sector's hub turn on a 4 x 0.45 brass sleeve


def frame(P):
    body = P['foot'] - Box(SLIDE_CLEAR, 60.0, 30.0, align=None).moved(Location((-21.0 - SLIDE_CLEAR, -25.0, -4.6)))
    body = body - Solid.make_cone(3.15 + 0.6, 0.0, 3.75, Plane(origin=(0, 0, -7.6), z_dir=(0, 0, 1)))  # M3 csk, 90 deg
    body = body + Box(4.1, WALL_EXT - 15.0, 28.0, align=None).moved(Location((-25.1, 15.0, -4.5)))
    win = ((ARM_X[0] - 0.4, ARM_X[1] + 0.4), (ARM_Z[0] - 0.4, ARM_Z[1] + 0.4))
    body = body + cheek(WALL_EXT, WALL_EXT + CHEEK_T, BOSS_R[1], window=win)
    body = body + boss_y(BOSS_R[1], WALL_EXT + CHEEK_T, WALL_EXT + CHEEK_T + 1.4)   # right boss runs on to the drum
    body = body + cheek(-22.0 - CHEEK_T, -22.0, BOSS_R[0])
    return body - axle_hole(SLEEVE_BORE)


def boss_y(r, y0, y1):
    return Solid.make_cylinder(r, y1 - y0, Plane(origin=(HINGE[0], y0, HINGE[1]), z_dir=(0, 1, 0)))


# ---------------------------------------------------------------------------------------------------------------
# Drum cam: fixed, coaxial with the hinge, right end. Its groove is the path of the cassette's pin.
# ---------------------------------------------------------------------------------------------------------------
def pin_angle0():
    """W angle (from +X toward +Z) of the pin seen from the hinge, wing up."""
    c, d, _ = pin_axis()
    return math.atan2(-d[1], -d[0])


def groove_path(r, n=360):
    """Points of the groove's centre line at radius r. The frame turns +theta about the hinge (W angle grows), the
    cassette slides with travel(theta). It runs past each stop angle by the pin's radius, so that its square ends meet
    the pin's far side exactly at the stops (-THETA_OVER, THETA_REST + THETA_OVER)."""
    run = math.degrees((PIN_D / 2) / r)
    th = np.linspace(-THETA_OVER - run, THETA_REST + THETA_OVER + run, n)
    a0 = pin_angle0()
    return [(HINGE[0] + r * math.cos(a0 + math.radians(t)), pin_y_open() - travel(t),
             HINGE[1] + r * math.sin(a0 + math.radians(t))) for t in th], th


def drum():
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell
    from OCP.gp import gp_Dir
    from OCP.TopoDS import TopoDS
    from build123d import Edge
    r_tip = DRUM_R - GROOVE[1] + 0.4               # the pin's end: the helix is steepest here, so the groove is
    pts, th = groove_path(r_tip)                    # swept here and comes out a little looser further out
    spine = Wire([Edge.make_spline([Vector(*p) for p in pts])])
    p0, p1 = np.array(pts[0]), np.array(pts[1])
    T = (p1 - p0) / np.linalg.norm(p1 - p0)
    a = pin_angle0() + math.radians(th[0])
    Rd = np.array([math.cos(a), 0, math.sin(a)])
    B = np.cross(T, Rd); B /= np.linalg.norm(B)
    N = np.cross(B, T)
    w, lo, hi = GROOVE[0] / 2, -0.4, GROOVE[1] + 3.0
    corners = [p0 + N * lo - B * w, p0 + N * hi - B * w, p0 + N * hi + B * w, p0 + N * lo + B * w]
    prof = Polyline(*[tuple(q) for q in corners], close=True)
    ps = BRepOffsetAPI_MakePipeShell(spine.wrapped)
    ps.SetMode(gp_Dir(0, 1, 0))       # binormal along the axis: the profile stays radial, square to the path
    ps.Add(prof.wrapped)
    ps.Build()
    ps.MakeSolid()
    tool = Solid(TopoDS.Solid(ps.Shape()))
    body = Solid.make_cylinder(DRUM_R, DRUM_Y[1] - DRUM_Y[0],
                               Plane(origin=(HINGE[0], DRUM_Y[0], HINGE[1]), z_dir=(0, 1, 0)))
    body = body - tool
    return body - axle_hole()


def axle_hole(d=AXLE_D):
    return Solid.make_cylinder(d / 2, 260, Plane(origin=(HINGE[0], -130, HINGE[1]), z_dir=(0, 1, 0)))


# ---------------------------------------------------------------------------------------------------------------
# Her book hinge: sector on the left cheek, 24T pinion and leaf fixed, 1:1
# ---------------------------------------------------------------------------------------------------------------
def sector_turn():
    """Degrees her sector is turned about its own axis on the frame, so that its teeth (her 0..180) carry the mesh over
    the whole swing with the same margin at each end. In her local frame the pinion sits at 180 deg; as the wing swings
    by theta, the mesh point walks round the sector to 180 - turn + theta."""
    lo, hi = -THETA_OVER, THETA_REST + THETA_OVER
    margin = (180.0 - (hi - lo)) / 2
    return 180.0 + lo - margin


def sector_part(P):
    """Her sector, its M3 hub bore opened to SLEEVE_BORE for the brass sleeve; otherwise as drawn."""
    return P['sector'] - Cylinder(SLEEVE_BORE / 2, 40, align=None).moved(Location((0, 0, -20)))


def pinion_part(P):
    """Her 24T pinion with a socket for the MG90S spline (4.7, 3.6 deep, pressed on) and the horn screw (M2)."""
    pin = P['pinion'] - Cylinder(2.35, 3.6, align=None).moved(Location((0, 0, -4.8 - 0.01)))
    pin = pin - Cylinder(1.1, 20, align=None).moved(Location((0, 0, -10)))
    return pin


def sector_mat():
    """W placement of her sector at swing 0 (it rides on the frame)."""
    return hb_mat() @ mat_rz(sector_turn())


def pinion_mat(theta, phase):
    """W (= crown with the wing up) placement of her pinion at swing theta: it turns 1:1 the other way."""
    M = hb_mat() @ mat_rz(0.0, tx=-24.0) @ mat_rz(phase + theta)
    return M


def cheek_tab_slot():
    """Her sector's mounting tab, where it lands in the left cheek: cut as a key slot, 0.15 clear."""
    P = her_parts()
    sec = placed(P['sector'], sector_mat())
    tab = sec & Box(200, 22.0 + CHEEK_T + 0.01 - 0.0, 200, align=None).moved(Location((-100, -25.0, -100)))
    return tab


# ---------------------------------------------------------------------------------------------------------------
# MG90S, modelled from its datasheet: body bottom at z 0, shaft up at (shaft_from_end, W/2)
# ---------------------------------------------------------------------------------------------------------------
def servo_model():
    S = SERVO
    body = Box(S['L'], S['W'], S['H'], align=None)
    tabs = Box(S['tab_span'], S['W'], S['tab_t'], align=None).moved(
        Location((-(S['tab_span'] - S['L']) / 2, 0, S['tab_z'])))
    for sx in (-1, 1):
        cx = S['L'] / 2 + sx * S['tab_hole_c'] / 2
        tabs = tabs - Cylinder(S['tab_hole'] / 2, 10, align=None).moved(Location((cx, S['W'] / 2, S['tab_z'] - 1)))
    bump = Cylinder(S['bump_d'] / 2, S['bump_h'], align=None).moved(
        Location((S['shaft_from_end'], S['W'] / 2, S['H'])))
    spline = Cylinder(S['spline_d'] / 2, S['spline_h'], align=None).moved(
        Location((S['shaft_from_end'], S['W'] / 2, S['H'] + S['bump_h'])))
    return body + tabs + bump + spline


def servo_mat():
    """W placement of the MG90S: its spline up the pinion's axis, entering her pinion's hub from outboard (W -Y),
    lying flat with its long side running back (W -Z) from the shaft."""
    S = SERVO
    # in her book-hinge frame the pinion axis is local (-24, 0), local Z = W +Y; the hub runs local Z -4.8..-1
    tip = -1.6                                      # spline tip, 3.2 into her hub
    top = tip - S['spline_h'] - S['bump_h']         # body top face
    # servo frame: x along its length, y across, z up the shaft. Map: z -> local +Z (spline inboard, body outboard).
    # length runs local +X (= W +Z) or -X; W -Z (toward the face) is local -X.
    lx = np.array([-1.0, 0, 0]); lz = np.array([0, 0, 1.0]); ly = np.cross(lz, lx)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = lx, ly, lz
    origin_local = np.array([-24.0, 0, top]) - (lx * S['shaft_from_end'] + ly * S['W'] / 2 + lz * S['H'])
    M[:3, 3] = origin_local
    return hb_mat() @ M


# ---------------------------------------------------------------------------------------------------------------
# Hardware
# ---------------------------------------------------------------------------------------------------------------
def pivot_hardware():
    """M3 x 25 countersunk up through her foot and the three blades, spacers between, nyloc on top."""
    parts = {}
    parts['pivot_screw'] = (Cylinder(1.5, 25.6, align=None).moved(Location((0, 0, -7.0))) +
                            Solid.make_cone(3.0, 1.5, 1.5, Plane(origin=(0, 0, -7.0), z_dir=(0, 0, 1))))
    sp = []
    for z0, z1 in ((-4.5, 2.0), (5.0, 8.8), (11.8, 15.6)):
        sp.append(Cylinder(2.5, z1 - z0, align=None).moved(Location((0, 0, z0))) -
                  Cylinder(1.6, 30, align=None).moved(Location((0, 0, z0 - 5))))
    parts['pivot_spacers'] = Compound(sp)
    nut = Solid.make_cylinder(3.2, 4.0, Plane(origin=(0, 0, 18.6), z_dir=(0, 0, 1))) - \
        Cylinder(1.5, 10, align=None).moved(Location((0, 0, 15)))
    parts['pivot_nut'] = nut
    return parts


def axle_hardware():
    """Left: M3 x 20 socket head from outboard through her leaf, sector and the left cheek, on a 4 x 0.45 brass
    sleeve the sector and cheek turn on. Right: M3 x 30 through the arm and drum, sleeve through the right cheek."""
    def along_y(r, y0, y1):
        return Solid.make_cylinder(r, y1 - y0, Plane(origin=(HINGE[0], y0, HINGE[1]), z_dir=(0, 1, 0)))
    parts = {}
    parts['axle_left'] = along_y(1.5, -34.5, -18.0) + along_y(2.75, -37.5, -34.5)
    parts['axle_left_nut'] = along_y(3.2, -21.9, -19.5) - along_y(1.5, -30, 0)
    parts['axle_left_sleeve'] = along_y(2.0, -30.9, -21.9) - along_y(1.55, -40, 0)
    parts['axle_right'] = along_y(1.5, 27.0, 58.0) + along_y(2.75, 58.0, 61.0)
    parts['axle_right_nut'] = along_y(3.2, 27.5, 29.9) - along_y(1.5, 20, 40)
    parts['axle_right_sleeve'] = along_y(2.0, 29.9, 34.5) - along_y(1.55, 20, 40)
    return parts


def placed(shape, M):
    return shape.moved(loc(M))


# ---------------------------------------------------------------------------------------------------------------
# Base: everything fixed to the crown. Built in crown coordinates (wing up), handed to Parts in W.
# ---------------------------------------------------------------------------------------------------------------
MOUNT_SCREWS = ((41.0, 112.0), (50.0, 111.5))   # (|x|, y) of M3 x 10 up into each hub cover's underside: 28-34 mm of
                                                # solid oak above the bottom face there (README, "Mounting")
BRIDGE = dict(y=(106.5, 113.0), z=(-33.5, -27.5))   # behind the swing (r >= 22.5 from the hinge), under the eye front
HUB_BOTTOM_PAD = 0.3    # the mount blocks stop this short of the hub covers' undersides (a shim takes up the rest)


def crown_box(x0, x1, y0, y1, z0, z1):
    return Box(x1 - x0, y1 - y0, z1 - z0, align=None).moved(Location((x0, y0, z0)))


def hub_bottom_z(x):
    """The hub cover's underside at y 110-113 (master/ref built_eye_back.mesh.json, hub_cover_R), |x| in 36..56."""
    xs = [36, 38, 40, 42, 44, 46, 48, 50, 52, 54, 56]
    zs = [-12.4, -13.5, -14.6, -15.8, -16.9, -18.0, -18.9, -18.9, -17.5, -13.2, -7.1]
    return float(np.interp(abs(x), xs, zs))


def mount_block(side):
    """A block under one hub cover, its top following the cover's sloping underside, two M3 screw holes up."""
    sx = 1 if side > 0 else -1
    x_in, x_out = 37.0, 53.0
    xs = np.linspace(x_in, x_out, 9)
    top = [(x, hub_bottom_z(x) - HUB_BOTTOM_PAD) for x in xs]
    prof = [(x_in, BRIDGE['z'][0])] + top + [(x_out, BRIDGE['z'][0])]
    pts = [(sx * x, 104.0, z) for x, z in prof]
    f = make_face(Polyline(*pts, close=True))
    blk = extrude(f, amount=121.0 - 104.0, dir=(0, 1, 0))
    for (mx, my) in MOUNT_SCREWS:
        blk = blk - Cylinder(1.7, 60, align=None).moved(Location((sx * mx, my, -60)))                 # M3 clearance
        blk = blk - Cylinder(3.0, 60, align=None).moved(Location((sx * mx, my, BRIDGE['z'][0] - 60 + 4.0)))  # head
    return blk


def servo_bay():
    """Holds the MG90S by its tabs and carries her leaf. Crown coordinates."""
    S = SERVO
    yh, zh = hinge_crown()
    ys = yh - 24.0                                   # servo shaft (= her pinion's axis)
    body_y = (ys - (S['L'] - S['shaft_from_end']), ys + S['shaft_from_end'])
    tab_y = ((body_y[0] + body_y[1]) / 2 - S['tab_span'] / 2, (body_y[0] + body_y[1]) / 2 + S['tab_span'] / 2)
    plate = crown_box(-41.5, -38.5, tab_y[0] - 1.5, max(tab_y[1] + 1.5, 166.0), zh - 8.6, zh + 8.6)
    plate = plate - crown_box(-42, -38, body_y[0] - 0.3, body_y[1] + 0.3, zh - S['W'] / 2 - 0.3, zh + S['W'] / 2 + 0.3)
    for k in (-1, 1):
        cy = (body_y[0] + body_y[1]) / 2 + k * S['tab_hole_c'] / 2
        plate = plate - Cylinder(0.8, 20, rotation=(0, 90, 0), align=None).moved(Location((-48, cy, zh)))   # M2 pilot
    # walls from the plate to her leaf, above and below the servo and the axle's head
    walls = crown_box(-41.5, -34.5, 124.75, 166.0, zh - 8.6, zh - 5.0) + \
        crown_box(-41.5, -34.5, 124.75, 166.0, zh + 5.0, zh + 8.6)
    bay = plate + walls
    for (y, z) in ((148.0, zh - 6.8), (148.0, zh + 6.8)):
        bay = bay - Cylinder(1.25, 12, rotation=(0, 90, 0), align=None).moved(Location((-40.0, y, z)))  # M3 into PLA
    # back to the bridge and the mount block
    bay = bay + crown_box(-41.5, -38.5, BRIDGE['y'][0], tab_y[0], BRIDGE['z'][0], zh + 8.6)
    return bay


def leaf_holes():
    """Two M3 clearance holes added to her leaf, for the screws into the bay's walls (her leaf had only its bores)."""
    yh, zh = hinge_crown()
    h = None
    for (y, z) in ((148.0, zh - 6.8), (148.0, zh + 6.8)):
        c = Cylinder(1.7, 20, rotation=(0, 90, 0), align=None).moved(Location((-40.0, y, z)))
        h = c if h is None else h + c
    return h


def right_arm():
    """Plate beyond the drum's outer end, from the drum's axis back to the mount block. Crown coordinates."""
    yh, zh = hinge_crown()
    plate = crown_box(DRUM_Y[1], DRUM_Y[1] + 4.0, 104.0, yh + DRUM_R, zh - DRUM_R, hub_bottom_z(55.5) - HUB_BOTTOM_PAD)
    plate = plate - Cylinder(1.6, 30, rotation=(0, 90, 0), align=None).moved(Location((DRUM_Y[1] - 5, yh, zh)))
    for dz in (-8.5, 8.5):                            # two M3 into the drum's end, so it cannot turn
        plate = plate - Cylinder(1.7, 30, rotation=(0, 90, 0), align=None).moved(Location((DRUM_Y[1] - 5, yh - 2, zh + dz)))
    return plate


def bridge():
    return crown_box(-41.5, 37.0 + 1e-3, *BRIDGE['y'], *BRIDGE['z'])


def base_crown():
    """The printed base, one part: servo bay + bridge + mount blocks + the right arm. Crown coordinates."""
    b = servo_bay() + bridge() + mount_block(+1) + mount_block(-1) + right_arm()
    return b


def drum_holes():
    """Pilots in the drum's outer end for the two screws through the right arm."""
    yh, zh = hinge_crown()
    h = None
    for dz in (-8.5, 8.5):
        c = Cylinder(1.25, 10, rotation=(0, 90, 0), align=None).moved(Location((DRUM_Y[1] - 9.5, yh - 2, zh + dz)))
        h = c if h is None else h + c
    return h


def to_w(shape):
    return shape.moved(loc(np.linalg.inv(w_to_crown())))


# ---------------------------------------------------------------------------------------------------------------
# The parts, and where they are at a given swing
# ---------------------------------------------------------------------------------------------------------------
MATERIAL = {}


class Parts:
    """Every part once, in W at swing 0 / travel 0 (cassette and blades in their own frames)."""

    def __init__(self):
        self.P = her_parts()
        P = self.P
        self.blade = [blade_part(P, i) for i in range(3)]          # rib frames
        self.follower = [follower(i) for i in range(3)]
        self.cassette = cassette(P)                                 # W, travel 0
        self.pin = pin_solid()
        self.frame = frame(P) - cheek_tab_slot_cut()
        self.sector = placed(sector_part(P), sector_mat())
        self.leaf = placed(P['leaf'], hb_mat()) - to_w(leaf_holes())
        self.pinion = pinion_part(P)                                # her local frame
        self.servo = placed(servo_model(), servo_mat())
        self.drum = drum() - to_w(drum_holes())
        self.hw = dict(pivot_hardware(), **axle_hardware())
        self.base_extra = {'base': to_w(base_crown())}

    def swinging(self, s):
        """W solids that ride on the frame, at closing travel s."""
        out = {'frame': self.frame, 'sector': self.sector, 'cassette': self.cassette.moved(loc(cassette_mat(s))),
               'drum_pin': self.pin.moved(loc(cassette_mat(s)))}
        for i in range(3):
            M = loc(rib_mat(i, s))
            out['blade_' + RIB_NAMES[i]] = self.blade[i].moved(M)
            out['follower_' + RIB_NAMES[i]] = self.follower[i].moved(M)
        for k in ('pivot_screw', 'pivot_spacers', 'pivot_nut'):
            out[k] = self.hw[k]
        return out

    def base(self, theta):
        """W solids fixed to the crown (the pinion turned for theta)."""
        out = {'leaf': self.leaf, 'servo': self.servo, 'drum': self.drum,
               'pinion': self.pinion.moved(loc(pinion_mat(theta, PINION_PHASE)))}
        for k in ('axle_left', 'axle_left_nut', 'axle_left_sleeve', 'axle_right', 'axle_right_nut', 'axle_right_sleeve'):
            out[k] = self.hw[k]
        out.update(self.base_extra)
        return out

    def crown(self, theta):
        """Every part in the crown frame at swing theta."""
        s = travel(theta)
        Mw = w_to_crown()
        Ms = swing(theta) @ Mw
        out = {k: v.moved(loc(Ms)) for k, v in self.swinging(s).items()}
        out.update({k: v.moved(loc(Mw)) for k, v in self.base(theta).items()})
        return out


def cheek_tab_slot_cut():
    """Her sector's tab as it lands in the left cheek, grown 0.15 for the fit."""
    P = her_parts()
    sec = placed(P['sector'], sector_mat())
    tab = sec & Box(200, CHEEK_T + 0.6, 200, align=None).moved(Location((-100, -25.3, -100)))
    if tab is None:
        return Box(0.01, 0.01, 0.01, align=None).moved(Location((0, 500, 0)))
    try:
        return tab.offset_3d(None, 0.15) if hasattr(tab, 'offset_3d') else tab
    except Exception:
        return tab


def report_blade(P):
    out = []
    for i in range(3):
        b, outer, closed = blade(P['rib'][i])
        out.append(dict(name=RIB_NAMES[i], area_hers=round(outer.area, 2), area_machined=round(closed.area, 2),
                        added_mm2=round(closed.area - outer.area, 3), volume=round(b.volume, 1),
                        mass_g=round(b.volume * 2.70e-3, 2)))
    return out


if __name__ == '__main__':
    P = her_parts()
    print(json.dumps(report_blade(P), indent=1))
    A = Parts()
    for k, v in A.crown(0.0).items():
        bb = v.bounding_box()
        print('%-22s vol %9.1f  bb %s %s' % (k, v.volume, tuple(round(c, 1) for c in (bb.min.X, bb.min.Y, bb.min.Z)),
                                             tuple(round(c, 1) for c in (bb.max.X, bb.max.Y, bb.max.Z))))
