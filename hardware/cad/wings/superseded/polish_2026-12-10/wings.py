"""
The wing for the crown: her "4646 Geared Swing", finished, made machinable and fitted beside and under the eye.

    ~/.local/share/crown-cad/bin/python -I wings.py            build every part, write step/ stl/ wings.json
    ~/.local/share/crown-cad/bin/python -I wings_check.py all  sweep the motion, check every pose (writes check.json)
    ~/.local/share/crown-cad/bin/python -I wings_render.py     pictures in docs/

Why each thing is the shape it is: README.md beside this file. v3 (2026-12-09, Kai's second round): the head is now
plates, spacers and M3 bolts. Her cam slots, follower positions, gears, turntable and motion law are kept exactly;
what holds them is new. v2 (her printed frame and cassette) is in superseded/v2_printed_frame/.

HOW IT MOVES (Kai, 2026-12-09: "the turntable's meant to be spinning in from the side, and then the arms go up and
fan out"). Her file is drawn with its Y axis up: her sector is a turntable, her frame stands on it 42 mm off the axis
and the wing reaches out sideways. The turntable spins the folded wing 157.5 deg forward and in, until it lies across
the front of the eye; then her rack slides the cam cassette and the blades rise and fan out over the eye.

FRAMES
  W, her design frame, exactly as in her file. Blades pivot on +Z through the origin, the cassette slides along Y,
     her turntable turns about +Y through TURNTABLE (her (-24, -42)).
  Crown, the master's band frame (x across, + the wearer's right; y forward; z up, 0 on the band's centreline).
  Swing beta: her turntable angle. BETA_IN (wing across the eye) maps W to the crown by T_in(); the swinging parts at
     beta are at T_base() . RY(beta), the base parts at T_base() = T_in() . RY(BETA_IN)^-1.

THE HEAD, back (her -Z, toward the face) to front:
  oak block (housing)  z -22/-8 .. -2   spread servo in a pocket, columns' countersunk heads underneath
  cam plate 0          z -0.5 .. 1.5    6061, 2.0 (Kai's plate)
  blade 0 (leading)    z  2 .. 4        6061, 2.0, on a brass bearing tube
  cam plate 1          z  6.5 .. 8.5
  blade 1 (middle)     z  9 .. 11
  cam plate 2          z 13.5 .. 15.5
  blade 2 (lower)      z 16 .. 18
  top spacer           z 18.05 .. 19.55
  oak front cap        z 19.55 .. 26.55 nuts in pockets underneath
  Two columns, each one M3 bolt all the way through: the blade pivot at (0, 0) and the rear guide at REAR_COLUMN. The
  cam plates slide on both. The printed carriage (rack and comb) joins the three cam plates behind the blades.
"""
import json
import math
import os

import numpy as np
from build123d import (Align, Axis, Box, Color, Compound, Cylinder, Face, Kind, Location, Plane, Polyline, Solid, Wire, export_step,
                       export_stl, extrude, import_step, make_face, offset, Edge, Vector)

HERE = os.path.dirname(os.path.abspath(__file__))
HER = os.path.join(HERE, 'source', 'her_step')

# ---------------------------------------------------------------------------------------------------------------
# Her mechanism, as she left it (read from her file: source/her_inventory.json, source/her_sketches.json)
# ---------------------------------------------------------------------------------------------------------------
RIB_OPEN = (33.554, 3.871, -41.829)             # rib angles at cassette travel 0 = fanned out (her pose)
RIB_SPAN = (-47.5506, -26.8694, 8.8251)         # change over the 12 mm that folds them (her motion links 3, 5, 7)
TRAVEL = 12.0                                   # the cassette moves -Y by this to fold the fan
RACK_DEG = 85.94367                             # her 16T pinion turns this for the 12 mm (her "Cam drive" link)
PEG = ((-8.0907, 8.3127), (-9.2432, 3.8163), (-9.0826, -1.9990))   # follower centres, each rib's own frame
RIB_NAMES = ('leading', 'middle', 'lower')
HER_CAM_TOP = (1.3, 8.1, 14.9)                  # her cam plates' top faces (where her slots are read from)
TURNTABLE = (-24.0, -42.0)                      # her turntable axis, W (X, Z), parallel to +Y
HB_T = np.array([[1, 0, 0, -24.0], [0, 0, 1, -10.0], [0, -1, 0, -42.0], [0, 0, 0, 1]])   # her sector and leaf
HB_PINION_X = -24.0                             # her 24T pinion sits 24 off the axis (its local x)
P16_ROT = 45.0                                  # her 16T pinion's tooth phase (her P16 transform)

# ---------------------------------------------------------------------------------------------------------------
# v3: the layer stack and what holds it (README "The head")
# ---------------------------------------------------------------------------------------------------------------
PLATE_T = 2.0                                   # one sheet of 6061 for blades and cam plates: Kai's plate is 2.0
                                                # (2026-12-09); the layer pitch stays 7.0, so nothing else moves
BLADE_Z = (2.0, 9.0, 16.0)                      # her ribs were at 2.0, 8.8, 15.6: 7.0 pitch now
CAM_Z = tuple(z - 0.5 - PLATE_T for z in BLADE_Z)   # each cam plate 0.5 under its blade: -0.5, 6.5, 13.5
BLOCK_TOP, BLOCK_THIN, BLOCK_BOSS = -2.0, -8.0, -22.0
CAP_Z, CAP_T, CAP_CHAMFER = 19.55, 7.0, 1.0
REAR_COLUMN = (-19.5, 8.0)                      # W (x, y): the cam plates' rear guide, clear of the blade tails (r 14.7)
SPACER_D, SLIDE = 6.0, 0.2                      # the cam plates' guide slots are SPACER_D + 2 SLIDE = 6.4 wide (as cut)
SPACER_OD = 6.15                                # the printed spacers: about 6.3 as printed, a close slide in the 6.4
                                                # guide slots, so the cassette can't yaw (README "The head", item 5)
WASHER_T = 0.5                                  # DIN 433 M3 washers at each bearing tube's ends
BEARING_D, BEARING_BORE = 4.0, 4.1              # 4 x 0.45 brass tube: each blade turns on one, PLATE_T + 0.1 long
CAM_WALL = 4.5                                  # Kai: "the slots need way more wall"; hers had 0.4 behind the slot
GUIDE_WALL = 4.0
CORNER_R = 1.65                                 # inside corners for the 3.175 compression bit (Kai: R >= 1.6)
PIVOT_BOSS_R = 5.5                              # blade root round the 4.1 bearing hole
BLADE_LENGTH = 100.0                            # Kai: "make the blades ... around 100 millimetres long"
BLADE_WIDTH = (1.20, 1.35, 1.45)                # width beyond the root, x hers (keeps each one's feather shape)
BLADE_FROM_U, BLADE_RAMP = 10.0, 20.0           # her root, pivot and follower stay; the change starts 10 from the pivot

# Followers: the hole is through, so each blade is one setup with the engraving (README "Plates"); it sits on the tail,
# under the oak cap.
# The followers ROLL (2026-12-09): a 681ZZ bearing (1 x 3 x 1.5) on a 1 x 5 hardened dowel pressed into the blade.
# A sliding M3 grub self-locks near full spread, where her slots drive the leading and middle followers at only 7-13
# deg (README "How it moves", Drive). Same 3.0 in her 3.5 slot, so the kinematics and clearances are unchanged.
FOLLOWER_D, FOLLOWER_LEN, CSK_D = 3.0, 5.0, 6.3   # the bearing's OD; the pin: 2 in the blade, 3.0 below it
PIN_D, BRG_W = 1.0, 1.5                         # pin hole in the blade (press, Loctite 638); bearing width
BRG_Z = (-2.25, -0.75)                          # bearing, in the blade's frame: centred on its cam plate (-2.5..-0.5)
TAP_M3 = 2.5                                    # M3 tap drill: cam plate 0's two carriage-bolt holes, thread milled
FOLLOWER_TAP = TAP_M3                            # old name, still read by hardware/cnc/wing_blades; NOT the blades' hole now

# Carriage (printed): her rack, now 7 thick, and a comb that clamps the cam plates; moved out 3 with the servo
SHIFT_X = -3.0                                  # rack and spread servo, 3 further from the pivot than hers
CAR_X = (-32.25, -23.0)
CAR_Y = (-6.0, 18.0)
CAR_Z = (1.5, 18.5)
COMB_X = -29.0                                  # the cam plates' tabs reach this far into the comb
CAR_BOLT_LEN = 19.0      # M3 x 20 with 1.0 ground off the tip: flush with plate 0, never down to the oak (README "The head")
STOP_D, STOP_T = 9.0, 1.0  # flange at the foot of the pivot and rear spacers: the cassette's lower stop, 0.5 under plate 0
CAR_BOLTS = ((-26.0, -3.0), (-26.0, 15.0))      # M3 x 20 countersunk down from the carriage's top, threaded into
                                                # cam plate 0 (thread-milled through, like the followers)
PINION_Z = (7.7, 14.7)                          # her 16T profile, 7 thick (hers was 2.5)
RACK_Z = (7.4, 15.0)

SLEEVE_BORE = 4.1       # her leaf's pivot bore: a 4 x 0.45 brass sleeve turns in it, clamped under her sector's hub
BASE_TURN = 0.0         # her leaf, 24T pinion and swing servo stay where she put them
SERVO_HEADING = 90.0    # the swing servo's body turned this far about its own shaft from pointing away from the axis
BETA_IN = 172.5         # turntable angle with the wing across the eye; BETA_IN - SWING is folded at the side
SWING = 157.5           # her half gear has 180 deg of teeth: 7.5 kept at the in end, 15 at the folded end (v3: the
                        # longer head would otherwise reach the band folded; README "Checks")
TILT = 16.0             # the turntable leans out this far, so the wing rises as it spins in (README "How it moves")
PIVOT_IN = (52.0, 176.0, -36.0)   # crown position of the blade pivot with the wing across the eye
MESH = {'pinion24': 0.0, 'pinion16': 0.0}   # tooth phases, checked in wings_check.py

# MG90S, as modelled (22.8 x 12.2 x 28.5 overall, 32.2 over the tabs)
SERVO = dict(L=22.8, W=12.2, H=22.5, shaft_from_end=5.9, bump_d=11.8, bump_h=2.5, spline_d=4.8, spline_h=3.5,
             tab_span=32.2, tab_t=2.5, tab_z=15.6, tab_hole=2.2, tab_hole_c=27.8)
SPREAD_SHAFT = (-39.0 + SHIFT_X, 0.0)
SPLINE_TOP = BLOCK_TOP + SERVO['H'] - SERVO['tab_z'] + SERVO['bump_h'] + SERVO['spline_h']   # tabs on the block

# M3 nut pockets as the 2.0 corn bit (T9) cuts them: 5.9 across flats so the R 1.0 corners clear the nut's
NUT_AF, NUT_T, NUT_R = 5.9, 2.4, 1.0


# ---------------------------------------------------------------------------------------------------------------
# Matrices
# ---------------------------------------------------------------------------------------------------------------
def loc(M):
    from OCP.gp import gp_Trsf
    t = gp_Trsf()
    t.SetValues(*[float(M[r, c]) for r in range(3) for c in range(4)])
    return Location(t)


def mat_rz(deg, tx=0.0, ty=0.0, tz=0.0):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    M = np.eye(4)
    M[:2, :2] = [[c, -s], [s, c]]
    M[:3, 3] = (tx, ty, tz)
    return M


def RY(beta, about=None):
    """Her turntable turned by beta about +Y through `about` (W, default TURNTABLE). +beta takes +X toward -Z."""
    about = TURNTABLE if about is None else about
    c, s = math.cos(math.radians(beta)), math.sin(math.radians(beta))
    M = np.eye(4)
    M[0, 0], M[0, 2], M[2, 0], M[2, 2] = c, s, -s, c
    T, Ti = np.eye(4), np.eye(4)
    T[0, 3], T[2, 3] = about
    Ti[0, 3], Ti[2, 3] = -about[0], -about[1]
    return T @ M @ Ti


def T_in():
    """W -> crown for the swinging parts with the wing across the eye: her X along the wing -> across and up by TILT,
    her Y (the turntable axis) -> up, leaning out by TILT; her Z -> forward."""
    t = math.radians(TILT)
    M = np.eye(4)
    M[:3, 0] = (-math.cos(t), 0, math.sin(t))
    M[:3, 1] = (math.sin(t), 0, math.cos(t))
    M[:3, 2] = (0, 1.0, 0)
    M[:3, 3] = PIVOT_IN
    return M


def T_base():
    """W -> crown for everything fixed to the crown."""
    return T_in() @ np.linalg.inv(RY(BETA_IN))


def swing_mat(beta):
    return T_base() @ RY(beta)


def beta_of(t):
    """Motion parameter t: 0..1 the swing (folded at the side -> across the eye), 1..2 the fan (folded -> spread)."""
    return BETA_IN - SWING + SWING * min(max(t, 0.0), 1.0)


def travel_of(t):
    return TRAVEL * (1.0 - min(max(t - 1.0, 0.0), 1.0))


def rib_angle(i, s):
    return RIB_OPEN[i] + RIB_SPAN[i] * s / TRAVEL


def rib_mat(i, s):
    return mat_rz(rib_angle(i, s), tz=BLADE_Z[i])


def cassette_mat(s):
    M = np.eye(4)
    M[1, 3] = -s
    return M


def pinion16_mat(s, phase=None):
    """The 16T pinion on the spread servo: 12 mm of travel is RACK_DEG."""
    phase = MESH['pinion16'] if phase is None else phase
    return mat_rz(P16_ROT, tx=SPREAD_SHAFT[0], ty=SPREAD_SHAFT[1]) @ mat_rz(phase - RACK_DEG * s / TRAVEL)


def base_turn_mat():
    return RY(BASE_TURN)


def sector_mat():
    return base_turn_mat() @ HB_T


def leaf_mat():
    return base_turn_mat() @ HB_T


def pinion24_mat(beta, phase=None):
    """Her 24T pinion, 1:1 the other way round to her sector."""
    phase = MESH['pinion24'] if phase is None else phase
    return base_turn_mat() @ HB_T @ mat_rz(0.0, tx=HB_PINION_X) @ mat_rz(phase - beta)


# ---------------------------------------------------------------------------------------------------------------
# 2D helpers (all in a plane z = 0)
# ---------------------------------------------------------------------------------------------------------------
def her(name):
    return import_step(os.path.join(HER, name)).solids()


_HER = None


def her_parts():
    global _HER
    if _HER is None:
        fr = her('01_Fixed_frame_and_common_pivot.step')
        ca = her('02_Compact_cam_cassette_12_mm_travel.step')
        _HER = dict(
            foot=fr[0], servo_envelope=fr[1], saddle=fr[2], riser=fr[3], output_axis=fr[4],
            spine=ca[0], cam=[ca[1], ca[2], ca[3]], rack=ca[4],
            rib=[her('01_Leading_rib.step')[0], her('02_Middle_rib.step')[0], her('03_Lower_rib.step')[0]],
            sector=her('Book_hinge_wing_sector_gear.step')[0],
            pinion24=her('Book_hinge_motor_pinion.step')[0],
            leaf=her('Book_hinge_fixed_mounting_leaf.step')[0],
            pinion16=her('MF90_rack_drive_pinion.step')[0])
    return _HER


def top_face(solid, z):
    fs = [f for f in solid.faces() if abs(f.center().Z - z) < 1e-4 and abs(f.normal_at().Z) > 0.999]
    fs.sort(key=lambda f: -f.area)
    return fs[0]


def wire_points(w, step=0.25):
    pts = []
    for e in w.order_edges():
        n = max(2, int(e.length / step))
        for k in range(n):
            p = e.position_at(k / n)
            pts.append((p.X, p.Y))
    return pts


def poly_face(pts):
    keep = [tuple(pts[0])]
    for p in pts[1:]:
        if math.hypot(p[0] - keep[-1][0], p[1] - keep[-1][1]) > 0.2:
            keep.append(tuple(p))
    if math.hypot(keep[-1][0] - keep[0][0], keep[-1][1] - keep[0][1]) < 0.2:
        keep.pop()
    return make_face(Polyline(*[(x, y, 0) for x, y in keep], close=True))


def circle_pts(c, r, n=48):
    return [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def stadium_pts(a, b, r, n=24):
    """Points round a slot of radius r from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    ang = math.atan2(d[1], d[0])
    pts = []
    for k in range(n + 1):
        t = ang - math.pi / 2 - math.pi * k / n          # round the a end
        pts.append(tuple(a + r * np.array([math.cos(t), math.sin(t)])))
    for k in range(n + 1):
        t = ang + math.pi / 2 - math.pi * k / n          # round the b end
        pts.append(tuple(b + r * np.array([math.cos(t), math.sin(t)])))
    return pts


def hull(pts):
    """Convex hull, counter-clockwise (monotone chain)."""
    P = sorted(set((round(x, 4), round(y, 4)) for x, y in pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def slot2d(a, b, r, z0, h):
    """A slot as a solid from z0 up h."""
    return extrude(poly_face(stadium_pts(a, b, r)), h).moved(Location((0, 0, z0)))


def round_rect(x0, y0, x1, y1, r):
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for k in range(7):
            a = math.radians(a0 + 15 * k)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def hex_pocket(c, z0, h, af=NUT_AF, r=NUT_R):
    """Hex pocket with R corners, as T9 cuts it, from z0 up h."""
    R = af / math.sqrt(3)                     # circumradius of the hex
    pts = []
    for k in range(6):
        a0 = math.radians(30 + 60 * k)
        cc = (c[0] + (R - 2 * r / math.sqrt(3)) * math.cos(a0), c[1] + (R - 2 * r / math.sqrt(3)) * math.sin(a0))
        for j in range(5):
            a = a0 - math.radians(30) + math.radians(15 * j)
            pts.append((cc[0] + r * math.cos(a), cc[1] + r * math.sin(a)))
    return extrude(poly_face(pts), h).moved(Location((0, 0, z0)))


def csk_hole(x, y, z_face, up=True, d=3.4, head_d=CSK_D, length=40.0):
    """Clearance hole and a 90 deg countersink opening at z_face; the head goes in from below (up=True) or above."""
    hole = Cylinder(d / 2, length, align=None).moved(Location((x, y, z_face - length / 2)))
    depth = (head_d - d) / 2
    if up:
        cone = Solid.make_cone(head_d / 2, d / 2, depth, Plane(origin=(x, y, z_face), z_dir=(0, 0, 1)))
        cone = cone + Cylinder(head_d / 2, 5, align=None).moved(Location((x, y, z_face - 5)))
    else:
        cone = Solid.make_cone(head_d / 2, d / 2, depth, Plane(origin=(x, y, z_face), z_dir=(0, 0, -1)))
        cone = cone + Cylinder(head_d / 2, 5, align=None).moved(Location((x, y, z_face)))
    return hole + cone


def csk_screw(x, y, z_head, length, up=True, d=3.0, head_d=6.0):
    """An M3 countersunk screw (length measured over the head): head face at z_head, pointing up or down."""
    h = (head_d - d) / 2
    sgn = 1 if up else -1
    head = Solid.make_cone(head_d / 2, d / 2, h, Plane(origin=(x, y, z_head), z_dir=(0, 0, sgn)))
    z0 = z_head if up else z_head - length
    shank = Cylinder(d / 2, length, align=None).moved(Location((x, y, z0)))
    return head + shank


def tube(x, y, z0, z1, od, idia=3.3):
    return Cylinder(od / 2, z1 - z0, align=None).moved(Location((x, y, z0))) - \
        Cylinder(idia / 2, z1 - z0 + 2, align=None).moved(Location((x, y, z0 - 1)))


def nut(x, y, z0, t=2.4, af=5.5):
    R = af / math.sqrt(3)
    pts = [(x + R * math.cos(math.radians(30 + 60 * k)), y + R * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
    return extrude(make_face(Polyline(*[(a, b, 0) for a, b in pts], close=True)), t).moved(Location((0, 0, z0))) - \
        Cylinder(1.5, t + 2, align=None).moved(Location((x, y, z0 - 1)))


def rounded(face, r=CORNER_R):
    """Close every inside corner to radius r (and round the outside ones)."""
    return offset(offset(face, r, kind=Kind.ARC), -r, kind=Kind.ARC)


# ---------------------------------------------------------------------------------------------------------------
# Blades: her ribs, about 100 long, as PLATE_T (2.0) 6061 plate
# ---------------------------------------------------------------------------------------------------------------
def her_outline(i):
    rib = her_parts()['rib'][i]
    plate = rib & Box(400, 100, PLATE_T, align=None).moved(Location((-100, -50, 0)))
    f = top_face(plate, PLATE_T)
    return f, np.array(wire_points(f.outer_wire()))


def blade_scale(i):
    """(length factor beyond BLADE_FROM_U, width factor) that make blade i BLADE_LENGTH long."""
    _, pts = her_outline(i)
    x0, x1 = pts[:, 0].min(), pts[:, 0].max()
    kl = (BLADE_LENGTH - (BLADE_FROM_U - x0)) / (x1 - BLADE_FROM_U)
    return kl, BLADE_WIDTH[i]


def grow_xy(x, y, kl, kw):
    u0, ramp = BLADE_FROM_U, BLADE_RAMP
    xn = x if x <= u0 else u0 + kl * (x - u0)
    w = min(max((x - u0) / ramp, 0.0), 1.0)
    return xn, y * (1 + (kw - 1) * w)


def blade_outline(i):
    """(her outline face, the blade's outline face) at z 0, in the rib's own frame."""
    f, pts = her_outline(i)
    kl, kw = blade_scale(i)
    grown = poly_face([grow_xy(x, y, kl, kw) for x, y in pts])
    grown = grown.fuse(poly_face(circle_pts((0, 0), PIVOT_BOSS_R))).clean()
    grown = grown.faces()[0] if hasattr(grown, 'faces') else grown
    return Face(f.outer_wire()).moved(Location((0, 0, -PLATE_T))), rounded(grown)


def blade_part(i):
    """In the rib's own frame, plate face at z 0..PLATE_T. Bearing hole 4.1; the follower's 1.0 pin hole."""
    _, out = blade_outline(i)
    b = extrude(out, PLATE_T)
    b = b - Cylinder(BEARING_BORE / 2, 20, align=None).moved(Location((0, 0, -10)))
    x, y = PEG[i]
    return b - Cylinder(PIN_D / 2, PLATE_T + 2, align=None).moved(Location((x, y, -1)))


def follower(i):
    """The rolling follower: a 1 x 5 pin flush with the blade's visible face, 3.0 below it, and a 681ZZ (3.0 x 1.5)
    on it, centred in its cam plate's 2.0 so it stays at least 1.25 into the plate at both ends of the float."""
    x, y = PEG[i]
    pin = Cylinder(PIN_D / 2, FOLLOWER_LEN, align=None).moved(Location((x, y, PLATE_T - FOLLOWER_LEN)))
    brg = Cylinder(FOLLOWER_D / 2, BRG_Z[1] - BRG_Z[0], align=None).moved(Location((x, y, BRG_Z[0])))
    return pin.fuse(brg).clean()


def report_blades():
    out = []
    for i in range(3):
        hers, mine = blade_outline(i)
        bh, bc = hers.bounding_box(), mine.bounding_box()
        kl, kw = blade_scale(i)
        b = blade_part(i)
        out.append(dict(name=RIB_NAMES[i], length_hers=round(bh.max.X - bh.min.X, 1), length=round(bc.max.X - bc.min.X, 1),
                        width_hers=round(bh.max.Y - bh.min.Y, 1), width=round(bc.max.Y - bc.min.Y, 1),
                        length_factor=round(kl, 3), width_factor=kw,
                        area_hers=round(hers.area, 1), area=round(mine.area, 1), mass_g=round(b.volume * 2.70e-3, 2)))
    return out


# ---------------------------------------------------------------------------------------------------------------
# Cam plates: her slots, kept exactly, in PLATE_T (2.0) 6061 with real walls
# ---------------------------------------------------------------------------------------------------------------
def her_slot_face(i):
    f = top_face(her_parts()['cam'][i], HER_CAM_TOP[i])
    return Face(f.inner_wires()[0]).moved(Location((0, 0, -HER_CAM_TOP[i])))


def guide_tracks():
    """The two fixed columns seen from the cassette: each runs from its W position to +TRAVEL in y."""
    return [((0.0, 0.0), (0.0, TRAVEL)), (REAR_COLUMN, (REAR_COLUMN[0], REAR_COLUMN[1] + TRAVEL))]


def cam_outline(i):
    slot = np.array(wire_points(her_slot_face(i).outer_wire(), 0.3))
    pts = []
    for p in slot:
        pts += circle_pts(p, CAM_WALL, 12)
    for a, b in guide_tracks():
        pts += stadium_pts(a, b, SPACER_D / 2 + SLIDE + GUIDE_WALL, 12)
    pts += round_rect(COMB_X, CAR_Y[0], CAR_X[1] + 0.01, CAR_Y[1], 1.0) if i else round_rect(CAR_X[0], CAR_Y[0], CAR_X[1], CAR_Y[1], 1.0)
    return poly_face(hull(pts))


def cam_plate(i):
    """In the cassette's frame (travel 0), at its layer."""
    body = extrude(rounded(cam_outline(i), 3.0), PLATE_T)
    body = body - extrude(her_slot_face(i), PLATE_T + 2, dir=(0, 0, 1)).moved(Location((0, 0, -1)))   # an inner wire: say which way
    for a, b in guide_tracks():
        body = body - slot2d(a, b, SPACER_D / 2 + SLIDE, -1, PLATE_T + 2)
    for x, y in CAR_BOLTS:                             # plate 0 tapped M3 (2.5 pilot), plates 1 and 2 clear
        r = TAP_M3 / 2 if i == 0 else 1.7
        body = body - Cylinder(r, 20, align=None).moved(Location((x, y, -10)))
    return body.moved(Location((0, 0, CAM_Z[i])))


# ---------------------------------------------------------------------------------------------------------------
# Carriage (printed): her rack teeth, 7 thick, and the comb that clamps the three plates
# ---------------------------------------------------------------------------------------------------------------
def rack_teeth():
    """Her rack's toothed edge (tips at her x -32, pitch line -31), moved out SHIFT_X, toothed along all of CAR_Y.

    Her rack has 7 teeth (her y -15.1 to 5.75), but the pitch point runs through cassette y 0 to 12, so trimming it
    to the carriage left 4 and the pinion ran off past s ~ 8 (README "Checks", the 2 mm review). A copy shifted by
    exactly 4 pitches (4 pi) keeps her tooth phase and covers y -15.1 to 18.3; the carriage trims it to CAR_Y."""
    r = her_parts()['rack']
    r = r.fuse(r.moved(Location((0, 4 * math.pi, 0)))).clean()
    sl = r & Box(4.0, CAR_Y[1] - CAR_Y[0], 0.4, align=None).moved(Location((-32.5, CAR_Y[0], -9.6)))
    f = [f for f in sl.faces() if abs(f.normal_at().Z) > 0.999 and f.center().Z > -9.3][0]
    face = Face(f.outer_wire()).moved(Location((SHIFT_X, 0, -f.center().Z)))
    return extrude(face, RACK_Z[1] - RACK_Z[0]).moved(Location((0, 0, RACK_Z[0])))


def carriage():
    """In the cassette's frame. Sits on cam plate 0's tab; cam plates 1 and 2 slide into the comb from the front."""
    x0, x1 = CAR_X
    body = Box(x1 - x0, CAR_Y[1] - CAR_Y[0], CAR_Z[1] - CAR_Z[0], align=None).moved(Location((x0, CAR_Y[0], CAR_Z[0])))
    body = body + rack_teeth()
    for i in (1, 2):
        z0 = CAM_Z[i] - 0.05
        body = body - Box(x1 - COMB_X + 1, CAR_Y[1] - CAR_Y[0] + 2, PLATE_T + 0.1, align=None).moved(
            Location((COMB_X - 0.05, CAR_Y[0] - 1, z0)))
    # A 0.5 lead-in on each comb slot's floor and roof at both ends: in assembly the shims hold plates 1 and 2 up to
    # 0.1 under their slot (README "Assembly", step 4), so the mouths must take them in.
    a = 0.5 * math.sqrt(2)
    for i in (1, 2):
        z0 = CAM_Z[i] - 0.05
        for yy in CAR_Y:
            for zz in (z0, z0 + PLATE_T + 0.1):
                body = body - Box(x1 - COMB_X + 1, a, a).rotate(Axis.X, 45).moved(
                    Location(((COMB_X + x1) / 2 + 0.5, yy, zz)))
    for x, y in CAR_BOLTS:                             # countersunk from the top: the roof over plate 2 is only 2.95
        body = body - csk_hole(x, y, CAR_Z[1], up=False)
    return body


def cassette_hardware():
    out = []
    for x, y in CAR_BOLTS:
        out.append(csk_screw(x, y, CAR_Z[1], CAR_BOLT_LEN, up=False))   # tip flush with plate 0's underside
    return Compound(out)


# ---------------------------------------------------------------------------------------------------------------
# Pinions: her tooth profiles, thicker
# ---------------------------------------------------------------------------------------------------------------
def her_profile(solid, z, z_new0, h):
    sl = solid & Box(60, 60, 0.4, align=None).moved(Location((-30, -30, z - 0.2)))
    f = [f for f in sl.faces() if abs(f.normal_at().Z) > 0.999 and f.center().Z > z][0]
    face = Face(f.outer_wire()).moved(Location((0, 0, -f.center().Z)))
    return extrude(face, h).moved(Location((0, 0, z_new0)))


def pinion16_part():
    """Her 16T module 1 pinion, 7 thick, on the MG90S spline (socket from below), M2 horn screw through."""
    g = her_profile(her_parts()['pinion16'], -9.0, PINION_Z[0], PINION_Z[1] - PINION_Z[0])
    g = g - Cylinder(2.35, 3.6, align=None).moved(Location((0, 0, PINION_Z[0] - 0.01)))
    g = g - Cylinder(1.1, 40, align=None).moved(Location((0, 0, -20)))
    return g - Cylinder(2.1, 2.0, align=None).moved(Location((0, 0, PINION_Z[1] - 2.0)))


def pinion_socket(part, z_end, depth=3.6):
    part = part - Cylinder(2.35, depth, align=None).moved(Location((0, 0, z_end - 0.01)))
    return part - Cylinder(1.1, 40, align=None).moved(Location((0, 0, -20)))


# ---------------------------------------------------------------------------------------------------------------
# Servos (MG90S)
# ---------------------------------------------------------------------------------------------------------------
def servo_model():
    S = SERVO
    body = Box(S['L'], S['W'], S['H'], align=None)
    tabs = Box(S['tab_span'], S['W'], S['tab_t'], align=None).moved(
        Location((-(S['tab_span'] - S['L']) / 2, 0, S['tab_z'])))
    for sx in (-1, 1):
        cx = S['L'] / 2 + sx * S['tab_hole_c'] / 2
        tabs = tabs - Cylinder(S['tab_hole'] / 2, 10, align=None).moved(Location((cx, S['W'] / 2, S['tab_z'] - 1)))
    bump = Cylinder(S['bump_d'] / 2, S['bump_h'], align=None).moved(Location((S['shaft_from_end'], S['W'] / 2, S['H'])))
    spline = Cylinder(S['spline_d'] / 2, S['spline_h'], align=None).moved(
        Location((S['shaft_from_end'], S['W'] / 2, S['H'] + S['bump_h'])))
    return body + tabs + bump + spline


def servo_frame(shaft_point, up, length_dir, tip):
    S = SERVO
    z = np.array(up, float); z /= np.linalg.norm(z)
    x = np.array(length_dir, float); x -= z * (x @ z); x /= np.linalg.norm(x)
    y = np.cross(z, x)
    bottom = tip - S['spline_h'] - S['bump_h'] - S['H']
    o = np.array(shaft_point, float) + z * bottom - x * S['shaft_from_end'] - y * S['W'] / 2
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, o
    return M


def spread_servo_mat():
    """MG90S dropped into the oak block from the front, tabs on the block's top face, length along +Y."""
    return servo_frame((SPREAD_SHAFT[0], SPREAD_SHAFT[1], 0.0), (0, 0, 1), (0, 1, 0), tip=SPLINE_TOP)


def servo_tab_holes(M):
    """World positions of a servo's two tab holes (on the tabs' underside) and the axis (servo z)."""
    S = SERVO
    out = []
    for sx in (-1, 1):
        cx = S['L'] / 2 + sx * S['tab_hole_c'] / 2
        out.append((M @ np.array([cx, S['W'] / 2, S['tab_z'], 1.0]))[:3])
    return out


def swing_servo_mat():
    """MG90S under her leaf: spline up into her 24T pinion's hub, body hanging below the leaf."""
    M = base_turn_mat() @ HB_T
    shaft = (M @ np.array([HB_PINION_X, 0, 0, 1.0]))[:3]
    away = M[:3, 0] * np.sign(HB_PINION_X)
    head = RY(SERVO_HEADING, about=(0.0, 0.0))[:3, :3] @ away
    return servo_frame(shaft, M[:3, 2], head, tip=-4.8 + 3.2)


# ---------------------------------------------------------------------------------------------------------------
# The head: oak block, columns, oak front cap
# ---------------------------------------------------------------------------------------------------------------
COLUMNS = ((0.0, 0.0), REAR_COLUMN)
RISER_SCREWS = ((-27.0, -3.0), (-15.0, -3.0))   # M3 x 10 countersunk down from the block's top into the riser's inserts
RISER = dict(x=(-31.0, -11.0), y=(-6.5, 1.5), flange_z=(-14.0, BLOCK_THIN))


def servo_pocket_rect():
    S, (x, y) = SERVO, SPREAD_SHAFT
    g = 0.5
    return (x - S['W'] / 2 - g, y - S['shaft_from_end'] - g, x + S['W'] / 2 + g, y + S['L'] - S['shaft_from_end'] + g)


def head_outline(margin):
    """Plan outline shared by the block and the cap: round the columns, the servo and its tabs, the carriage."""
    S, (sx, sy) = SERVO, SPREAD_SHAFT
    pts = circle_pts((0, 0), 8.0 + margin) + circle_pts(REAR_COLUMN, 6.0 + margin)
    tab = (sx - S['W'] / 2 - 1 - margin, sy - S['shaft_from_end'] - (S['tab_span'] - S['L']) / 2 - 1 - margin,
           sx + S['W'] / 2 + 1 + margin, sy + S['L'] - S['shaft_from_end'] + (S['tab_span'] - S['L']) / 2 + 1 + margin)
    pts += round_rect(*tab, 3.0)
    pts += round_rect(CAR_X[0] - 3 - margin, CAR_Y[0] - margin, CAR_X[1] + margin, CAR_Y[1] + margin, 3.0)
    pts += round_rect(RISER['x'][0] - margin, RISER['y'][0] - 1 - margin, RISER['x'][1] + margin, RISER['y'][1] + margin, 2.0)
    for i in range(3):                                     # every follower's end, all the way through the fan's travel
        for s_ in np.linspace(0, TRAVEL, 13):
            c = rib_mat(i, s_) @ np.array([PEG[i][0], PEG[i][1], 0, 1.0])
            pts += circle_pts((c[0], c[1]), FOLLOWER_D / 2 + 1.2 + margin, 16)
    return poly_face(hull(pts))


def block_part():
    """Oak, 20 thick at the servo, 6 elsewhere (milled from the back). Two setups: front (top face, servo pocket,
    lead slot, tab pilots, riser countersinks), back (the thin region, column countersinks)."""
    out = rounded(head_outline(0.0), 3.0)
    body = extrude(out, BLOCK_TOP - BLOCK_THIN).moved(Location((0, 0, BLOCK_THIN)))
    px0, py0, px1, py1 = servo_pocket_rect()
    boss = poly_face(round_rect(px0 - 3.0, py0 - 3.0, px1 + 3.0, py1 + 3.0, 3.0))
    body = body + extrude(boss, BLOCK_THIN - BLOCK_BOSS).moved(Location((0, 0, BLOCK_BOSS)))
    pocket_depth = SERVO['tab_z'] + 0.3
    pocket = extrude(poly_face(round_rect(px0, py0, px1, py1, CORNER_R)), pocket_depth + 1).moved(
        Location((0, 0, BLOCK_TOP - pocket_depth)))
    lead = slot2d((SPREAD_SHAFT[0], py1 - 1.0), (SPREAD_SHAFT[0], py1 + 4.5), 2.0, BLOCK_BOSS - 1.0,
                  BLOCK_THIN - BLOCK_BOSS + 1.0)            # from the back, in the boss only: out through its end wall
    body = body - pocket - lead
    for p in servo_tab_holes(spread_servo_mat()):            # 1.6 pilots, hand-drilled after a T2 spot
        body = body - Cylinder(0.8, 6.0, align=None).moved(Location((p[0], p[1], BLOCK_TOP - 6.0)))
    for x, y in COLUMNS:
        body = body - csk_hole(x, y, BLOCK_THIN, up=True)
    for x, y in RISER_SCREWS:
        body = body - csk_hole(x, y, BLOCK_TOP, up=False)
    return body


def cap_part():
    """Oak front cap over the head. Underside: nut pockets on the two columns. Top: 1.0 chamfer round the edge."""
    out = rounded(head_outline(0.0), 3.0)
    body = extrude(out, CAP_T).moved(Location((0, 0, CAP_Z)))
    try:
        top = [e for e in body.edges() if abs(e.center().Z - (CAP_Z + CAP_T)) < 1e-4]
        body = body.chamfer(CAP_CHAMFER, None, top)
    except Exception:
        pass
    for x, y in COLUMNS:
        body = body - Cylinder(1.7, CAP_T - 1.5, align=None).moved(Location((x, y, CAP_Z)))
        body = body - hex_pocket((x, y), CAP_Z - 1, NUT_T + 1)
    return body


def column_hardware():
    """Each column: M3 x 30 countersunk up from the block's back, a nut in the cap. Pivot column: spacer, brass bearing
    tube for each blade, spacer, ..., a top spacer up to the cap. Rear column: one spacer from block to cap."""
    hw = {}
    screws, spacers, bearings, nuts = [], [], [], []
    for x, y in COLUMNS:
        screws.append(csk_screw(x, y, BLOCK_THIN, 30.0, up=True))
        nuts.append(nut(x, y, CAP_Z))
    # Each tube runs between two steel M3 washers (DIN 433, 6.0 x 3.2 x 0.5: they fit the cam plates' 6.4 guide
    # slots), so the clamp load lands on steel, not on the printed spacers, and the blades keep their 0.1 float
    # (README "The head"; the 2 mm review found the tube ends would sink into PLA and clamp the blades).
    z = BLOCK_TOP
    washers = []
    # The first pivot spacer and the rear spacer each have a flange at the foot, STOP_D x STOP_T, wider than the
    # 6.4 guide slots: it is the cassette's lower stop, 0.5 under cam plate 0, so the followers stay 2.0 into their
    # plates at both ends of the cassette's float and the carriage bolts' tips never reach the oak.
    stop = lambda x, y: tube(x, y, BLOCK_TOP, BLOCK_TOP + STOP_T, STOP_D)
    for i in range(3):
        b0 = BLADE_Z[i] - 0.05
        sp = tube(0, 0, z, b0 - WASHER_T, SPACER_OD)
        spacers.append(sp.fuse(stop(0, 0)).clean() if i == 0 else sp)
        washers.append(tube(0, 0, b0 - WASHER_T, b0, SPACER_D, 3.2))
        bearings.append(tube(0, 0, b0, b0 + PLATE_T + 0.1, BEARING_D, 3.1))   # each blade has 0.1 end float
        z = b0 + PLATE_T + 0.1
        washers.append(tube(0, 0, z, z + WASHER_T, SPACER_D, 3.2))
        z += WASHER_T
    washer = tube(0, 0, z, CAP_Z, SPACER_OD)        # top spacer, up to the cap
    spacers.append(tube(REAR_COLUMN[0], REAR_COLUMN[1], BLOCK_TOP, CAP_Z, SPACER_OD).fuse(stop(*REAR_COLUMN)).clean())
    hw['column_screws'] = Compound(screws)
    hw['column_nuts'] = Compound(nuts)
    hw['pivot_spacers'] = Compound(spacers[:3])
    hw['rear_spacer'] = spacers[3]
    hw['pivot_bearings'] = Compound(bearings)
    hw['pivot_top_spacer'] = washer
    hw['pivot_washers'] = Compound(washers)
    return hw


def head_hardware():
    """Servo tab screws (M2 x 8 into the oak) and the riser's M3s."""
    out = []
    for p in servo_tab_holes(spread_servo_mat()):
        out.append(Cylinder(1.0, 8.0, align=None).moved(Location((p[0], p[1], BLOCK_TOP - 5.5))) +
                   Cylinder(1.9, 2.0, align=None).moved(Location((p[0], p[1], BLOCK_TOP + SERVO['tab_t']))))
    for x, y in RISER_SCREWS:
        out.append(csk_screw(x, y, BLOCK_TOP, 10.0, up=False))
    return Compound(out)


# ---------------------------------------------------------------------------------------------------------------
# Her turntable: sector (with a printed riser up to the block), leaf, 24T pinion
# ---------------------------------------------------------------------------------------------------------------
def sector_part():
    """Her sector, hub bore opened for the brass sleeve, and a printed riser from her tab up to the oak block: a
    flange under the block with two M3 inserts (README "The head")."""
    sec = her_parts()['sector'] - Cylinder(1.7, 40, align=None).moved(Location((0, 0, -20)))    # M3 clear
    sec = sec - Cylinder(2.0, 5.0, align=None).moved(Location((0, 0, 7.0 - 5.0)))   # M3 insert from the hub's top
    sec = sec.moved(loc(sector_mat()))
    sb = sec.bounding_box()
    x0, x1 = RISER['x']
    y0, y1 = RISER['y']
    zr0 = sb.max.Z - 3.0                                 # down into her tab
    riser = Box(14.0, y1 - y0, BLOCK_THIN - zr0, align=None).moved(Location((-31.0, y0, zr0)))
    flange = Box(x1 - x0, y1 - y0, RISER['flange_z'][1] - RISER['flange_z'][0], align=None).moved(
        Location((x0, y0, RISER['flange_z'][0])))
    body = sec + riser + flange
    for x, y in RISER_SCREWS:
        body = body - Cylinder(2.0, 6.0, align=None).moved(Location((x, y, BLOCK_THIN - 6.0)))   # M3 insert 4.0 x 6
    return body


def leaf_part():
    lf = her_parts()['leaf'] - Cylinder(SLEEVE_BORE / 2, 40, align=None).moved(Location((0, 0, -20)))
    return lf - Cylinder(SERVO['bump_d'] / 2 + 0.3, 40, align=None).moved(Location((HB_PINION_X, 0, -20)))


def turntable_hardware():
    def along(r, z0, z1):
        return Cylinder(r, z1 - z0, align=None).moved(Location((0, 0, z0)))
    # sector-local z (= her Y): leaf -5.0..-1.4, hub -1.0..7.0. The sleeve is clamped between the hub and a washer
    # under the leaf, 4.1 long, so the turntable has 0.5 of axial play (her 0.4 under the hub, plus 0.1)
    hw = {'turntable_screw': along(1.5, -5.6, 6.4) + along(2.75, -8.6, -5.6),       # M3 x 12 socket head
          'turntable_sleeve': along(2.0, -5.1, -1.0) - along(1.55, -20, 20),
          'turntable_washer': along(3.5, -5.6, -5.1) - along(1.6, -20, 20)}
    return {k: v.moved(loc(sector_mat())) for k, v in hw.items()}


# ---------------------------------------------------------------------------------------------------------------
# Base frame (Kai, 2026-12-09, in Fusion: "that bracket's just not going to work ... it needs like a 3D printed
# frame, and that thin tube is not gonna hold the whole thing"). A printed block between the swing servo's tabs and
# her leaf, a fin from it straight up the one free channel to a pad under the right hub cover, oak below and on the
# fin's outer face (README "Base frame").
# ---------------------------------------------------------------------------------------------------------------
# The side plate (2026-12-09; Kai: where the wings mount "doesn't make sense ... another plate which goes under the
# hubcaps"; README "Base frame"): 2.0 6061 between the eye back plate's ear and the straight arm's tab, clamped by the
# ear's own two bolts in place of the washers. The rail block (the old pad plate) bolts to its lower half, so nothing
# screws into the oak hub cover any more.
SIDE_T = 2.0
SIDE_Y = (104.65, 106.65)                       # crown y: right behind the 2.0 eye back plate's ear (on the saddle's land)
SIDE_X = (31.2, 47.3)                           # inboard of the hub cover's deep part (from x 48 it reaches back to y 100.9)
SIDE_Z = (-25.0, -0.8)                          # under the ear, out through the saddle's bottom (-11.7), down the block
SIDE_R = 2.0                                    # its outer corners
EAR_BOLTS = ((36.5, -5.5), (43.5, -5.5))        # crown (x, z): the ear's M3 x 12 (inner, under the cover), M3 x 16 (outer)
BLOCK_BOLTS = ((35.5, -20.3), (42.5, -20.3))    # crown (x, z): M3 x 8 countersunk from behind into the block's inserts;
                                                # 7.0 apart so the two 6.3 countersinks keep a 0.7 web (2026-12-09 review)
INSERT = (4.0, 7.0)                             # M3 heat-set insert hole in the block: diameter, depth (the screw can't
                                                # bottom before its head seats)
CSK_SIDE = 6.3                                  # the side plate's countersinks at its rear face, 90 degrees
LEAF_SCREWS = ((-5.5, 5.0), (-5.5, -5.0), (-12.0, 0.0))   # leaf local: M3 x 8 countersunk down into inserts, all
                                                # inboard of the swing servo (its body runs from x -17.9 out)
FRAME_BLOCK = dict(x=(-37.5, 9.0), y=(-23.0, 12.0), z=(-12.0, -5.05))   # leaf local; z: the servo tabs' top to the leaf
FIN = (((33.5, 107.0, -52.0), (50.0, 117.0)),   # crown: (x0, y0, z) and (x1, y1) of each section, bottom to top;
       ((34.0, 105.5, -38.0), (50.0, 115.5)),   # deeper above her 24T pinion (its top is at z -39); the outer face
       ((35.0, 106.0, -30.0), (50.0, 126.0)),   # is flat at x 50, so the oak panel is a plate
       ((37.0, 107.5, -24.6), (50.0, 118.0)))   # top: 0.1 under the pad plate
PAD = dict(x=(31.5, 55.0), y=(SIDE_Y[1], 115.5), bottom=-24.5)   # the rail block (was the pad plate): its back flat on
                                                # the side plate, two M3 into inserts; the frame slides onto its dovetail;
                                                # inboard to 31.5 so the inner insert has 2.0 of wall (was 0.5 at 34)
PAD_TOP_MAX = -14.0                             # the pad's top stops here inboard, where the cover rises toward the eye's
                                                # flat back plate and saddle (0.5 from them otherwise)
RAIL = ((41.0, -24.5), (47.0, -24.5), (48.0, -31.0), (39.7, -31.0))   # dovetail under the pad plate, (x, z), along y
RAIL_CLEAR = 0.2
LOCK = (111.5, -27.5)                           # (y, z): M3 x 8 countersunk in from the fin's outer face into an insert
                                                # in the rail: stops the frame sliding off
FIN_PANEL_T = 4.0                               # oak on the fin's outer face
PANEL_Z = (-46.5, -31.5)                        # clear of the tilted block below and the dovetail above


HUB_MESH = os.path.normpath(os.path.join(HERE, '..', 'master', 'ref', 'built_eye_back.mesh.json'))
PAD_GAP = 0.3                                   # the pad's top stays at least this far under the hub cover (a shim
                                                # takes it up); the master's check found v2's pad 3.5 mm3 into it
_HUB = {}


def hub_underside(side='R', step=0.25):
    """(xs, zs): along |x|, the lowest point of the hub cover's underside over the pad's whole y range, from the
    master's own mesh by vertical rays. Each zs[i] is the lowest over [x_i - step, x_i + step], so a straight profile
    between neighbouring points never rises above the cover (README "Base frame")."""
    if side in _HUB:
        return _HUB[side]
    d = json.load(open(HUB_MESH))['bodies']
    key = [k for k in d if k.startswith('hub_cover_%s ::' % side)][0]
    xyz = np.array(d[key]['xyz'], float).reshape(-1, 3)
    T = xyz[np.array(d[key]['idx'], int).reshape(-1, 3)]
    if side == 'L':
        T = T * np.array([-1.0, 1, 1])
    x0, x1 = PAD['x']
    y0, y1 = PAD['y']
    gx = np.arange(x0 - step, x1 + 2 * step, step / 2)
    gy = np.arange(y0, y1 + 1e-6, step / 2)
    X, Y = np.meshgrid(gx, gy)
    P = np.c_[X.ravel(), Y.ravel()]
    low = np.full(len(P), np.inf)
    keep = (T[:, :, 0].max(1) > x0 - 1) & (T[:, :, 0].min(1) < x1 + 1) & (T[:, :, 1].max(1) > y0 - 1) & \
        (T[:, :, 1].min(1) < y1 + 1) & (T[:, :, 2].min(1) < 0)
    for a_, b_, c_ in T[keep]:
        m = (P[:, 0] >= min(a_[0], b_[0], c_[0])) & (P[:, 0] <= max(a_[0], b_[0], c_[0])) & \
            (P[:, 1] >= min(a_[1], b_[1], c_[1])) & (P[:, 1] <= max(a_[1], b_[1], c_[1]))
        if not m.any():
            continue
        q = P[m]
        v0, v1 = b_[:2] - a_[:2], c_[:2] - a_[:2]
        den = v0[0] * v1[1] - v1[0] * v0[1]
        if abs(den) < 1e-12:
            continue
        w = q - a_[:2]
        u = (w[:, 0] * v1[1] - v1[0] * w[:, 1]) / den
        v = (v0[0] * w[:, 1] - w[:, 0] * v0[1]) / den
        ins = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
        z = a_[2] + u * (b_[2] - a_[2]) + v * (c_[2] - a_[2])
        idx = np.where(m)[0][ins]
        low[idx] = np.minimum(low[idx], z[ins])
    L = low.reshape(X.shape).min(0)                 # lowest over y, per x
    xs = np.arange(x0, x1 + 1e-6, step)
    zs = np.array([L[(gx >= x - step - 1e-9) & (gx <= x + step + 1e-9)].min() for x in xs])
    _HUB[side] = (xs, zs)
    return xs, zs


def hub_bottom_z(x, side='R'):
    xs, zs = hub_underside(side)
    return float(np.interp(abs(x), xs, zs))


def prism(sections):
    """Solid through rectangles at heights (crown), lofted straight from each to the next."""
    out = None
    for a, b in zip(sections[:-1], sections[1:]):
        pts = []
        for (x0, y0, z), (x1, y1) in (a, b):
            pts += [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        h = hull3(pts)
        out = h if out is None else out.fuse(h).clean()
    return out


def hull3(pts):
    """Convex hull of points as a solid (OCP)."""
    from scipy.spatial import ConvexHull
    from build123d import Shell
    P = np.array(pts, float)
    h = ConvexHull(P)
    faces = []
    for simp, eq in zip(h.simplices, h.equations):
        a, b, c = P[simp]
        if np.dot(np.cross(b - a, c - a), eq[:3]) < 0:
            b, c = c, b
        faces.append(Face(Wire.make_polygon([Vector(*a), Vector(*b), Vector(*c)], close=True)))
    return Solid(Shell(faces)).clean()


def frame_block_local():
    """The block under her leaf, in leaf-local coordinates."""
    x0, x1 = FRAME_BLOCK['x']
    y0, y1 = FRAME_BLOCK['y']
    z0, z1 = FRAME_BLOCK['z']
    outline = poly_face(hull(round_rect(x0, y0, -15.0, y1, 3.0) + round_rect(-15.0, -10.0, x1, 10.0, 3.0)))
    body = extrude(outline, z1 - z0).moved(Location((0, 0, z0)))
    body = body - Cylinder(4.25, 30, align=None).moved(Location((0, 0, -20)))          # turntable screw head and washer
    for x, y in LEAF_SCREWS:
        body = body - Cylinder(2.0, 6.0, align=None).moved(Location((x, y, z1 - 6.0)))   # M3 insert 4.0 x 6
    return body


def frame_block_crown():
    """The block under her leaf in the crown, with the servo cut out and its screw holes (right wing)."""
    ML = T_base() @ leaf_mat()
    body = frame_block_local()
    for p in tab_screws_local():                          # servo tab screws: M2 x 16 down through the block
        z1 = FRAME_BLOCK['z'][1]
        body = body - (Cylinder(1.1, 20, align=None).moved(Location((p[0], p[1], z1 - 20))) +
                       Cylinder(2.1, 2.2, align=None).moved(Location((p[0], p[1], z1 - 2.2))))
    return body.moved(loc(ML)) - grow_box_local(T_base() @ swing_servo_mat(), 0.4)


def pad_plate_local(side='R'):
    """The rail block (was the pad plate) in crown coordinates for the right side (side 'L' reads the left cover's
    underside; mirror the result). Top 0.3 under the cover, back flat on the side plate, flat bottom with the dovetail
    rail, two M3 inserts in its back for the side plate's countersunk screws, the lock insert."""
    x0, x1 = PAD['x']
    y0, y1 = PAD['y']
    xs, zs = hub_underside(side)
    prof = [(x0, PAD['bottom'])] + [(x, min(z - PAD_GAP, PAD_TOP_MAX)) for x, z in zip(xs, zs)] + [(x1, PAD['bottom'])]
    pad = extrude(make_face(Polyline(*[(x, y0, z) for x, z in prof], close=True)), amount=y1 - y0, dir=(0, 1, 0))
    rail = extrude(make_face(Polyline(*[(x, y0, z) for x, z in RAIL], close=True)), amount=y1 - y0, dir=(0, 1, 0))
    pad = pad + rail
    for bx, bz in BLOCK_BOLTS:                 # heat-set inserts, from the back face
        pad = pad - Solid.make_cylinder(INSERT[0] / 2, INSERT[1] + 0.5, Plane(origin=(bx, y0 - 0.5, bz), z_dir=(0, 1, 0)))
    ly, lz = LOCK
    xr = rail_x_at(lz)[1]
    pad = pad - Solid.make_cylinder(2.0, 5.5, Plane(origin=(xr + 0.01, ly, lz), z_dir=(-1, 0, 0)))   # M3 insert 4.0 x 5.5
    return pad


def pad_plate(side='R'):
    p = pad_plate_local(side)
    return p.mirror(Plane.YZ) if side == 'L' else p


def rail_x_at(z):
    """The rail's (inner x, outer x) at height z."""
    (a0, za), (a1, _), (b1, zb), (b0, _) = RAIL
    f = (z - za) / (zb - za)
    return a0 + (b0 - a0) * f, a1 + (b1 - a1) * f


def rail_groove():
    """The fin's dovetail groove: the rail grown by RAIL_CLEAR, through the fin's top along y."""
    c = RAIL_CLEAR
    (a0, za), (a1, _), (b1, zb), (b0, _) = RAIL
    prof = [(a0 - c, za + 1.0), (a1 + c, za + 1.0), (b1 + c, zb - c), (b0 - c, zb - c)]
    return extrude(make_face(Polyline(*[(x, 95.0, z) for x, z in prof], close=True)), amount=40.0, dir=(0, 1, 0))


def lock_hole(sgn=1):
    """The lock screw through the fin's outer wall: countersunk at the outer face (x 50), clear to the rail."""
    ly, lz = LOCK
    x = FIN[0][1][0]
    h = Solid.make_cylinder(1.7, x - rail_x_at(lz)[1] + 1.0, Plane(origin=(x + 0.01, ly, lz), z_dir=(-1, 0, 0)))
    h = h + Solid.make_cone(3.2, 1.7, 1.5, Plane(origin=(x + 0.01, ly, lz), z_dir=(-1, 0, 0)))
    return h if sgn > 0 else h.mirror(Plane.YZ)


def side_plate(side='R'):
    """The side plate in crown coordinates: 2.0 6061, the ear's two bolt holes and the block's two countersunk M3s
    (countersunk at the rear face, so it is cut rear face up in one setup)."""
    x0, x1 = SIDE_X
    z0, z1 = SIDE_Z
    pts = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    f = make_face(Polyline(*[(x, SIDE_Y[0], z) for x, z in pts], close=True))
    p = extrude(f, amount=SIDE_T, dir=(0, 1, 0))
    p = p.fillet(SIDE_R, [e for e in p.edges() if abs(e.tangent_at(0.5).Y) > 0.99])
    for x, z in EAR_BOLTS + BLOCK_BOLTS:
        p = p - Solid.make_cylinder(1.7, SIDE_T + 2, Plane(origin=(x, SIDE_Y[0] - 1, z), z_dir=(0, 1, 0)))
    for x, z in BLOCK_BOLTS:                   # 90 degrees, CSK_SIDE at the rear face
        p = p - Solid.make_cone(CSK_SIDE / 2 + 0.3, 1.7, CSK_SIDE / 2 + 0.3 - 1.7,
                                Plane(origin=(x, SIDE_Y[0] - 0.3, z), z_dir=(0, 1, 0)))
    return p.mirror(Plane.YZ) if side == 'L' else p


def side_plate_flat():
    """The side plate as cut: flat, rear face (the countersinks) up, z 0..SIDE_T."""
    p = side_plate('R').rotate(Axis.X, -90)
    bb = p.bounding_box()
    return p.moved(Location((-bb.min.X, -bb.min.Y, -bb.min.Z)))


def block_bolt_lengths():
    """The rail block's two screws: M3 x 8 countersunk, flush at the side plate's rear, 6.0 into the inserts."""
    return [dict(x=x, z=z, screw='M3 x 8 countersunk', in_block=round(8.0 - SIDE_T, 1), insert_depth=INSERT[1])
            for x, z in BLOCK_BOLTS]


def fin_inserts(sections, outer_x, sgn):
    """M3 inserts for the oak panel, in from the fin's set-back outer face (sgn +1: outer face at +x)."""
    out = None
    for x, y, z in fin_panel_screws(sections, outer_x):
        xf = outer_x - sgn * FIN_PANEL_T
        c = Solid.make_cylinder(2.0, 6.0, Plane(origin=(xf + sgn * 0.01, y, z), z_dir=(-sgn, 0, 0)))
        out = c if out is None else out + c
    return out


def base_frame_part():
    """Crown coordinates, right wing. Printed: the block under the leaf and the fin, one piece; the pad plate is
    separate (pad_plate)."""
    fin = prism(FIN) - fin_panel_cut(FIN[0][1][0], +1) - rail_groove() - lock_hole(+1)
    body = frame_block_crown() + fin - fin_inserts(FIN, FIN[0][1][0], +1)
    return body - grow_box_local(T_base() @ swing_servo_mat(), 0.4)


def grow_box_local(M, d):
    """The servo's body, bump and spline as boxes grown by d, placed by M."""
    S = SERVO
    b = Box(S['L'] + 2 * d, S['W'] + 2 * d, S['H'] + d + 0.01, align=None).moved(Location((-d, -d, -d)))
    b = b + Cylinder(S['bump_d'] / 2 + d, S['bump_h'] + S['spline_h'] + 5, align=None).moved(
        Location((S['shaft_from_end'], S['W'] / 2, S['H'] - 0.01)))
    return b.moved(loc(M))


def fin_panel_screws(sections=FIN, outer_x=None):
    outer_x = sections[0][1][0] if outer_x is None else outer_x
    return [(outer_x, 0.5 * (fin_y_at(sections, -42.5)[0] + fin_y_at(sections, -42.5)[1]), -42.5),
            (outer_x, 0.5 * (fin_y_at(sections, -35.0)[0] + fin_y_at(sections, -35.0)[1]), -35.0)]


def fin_y_at(sections, z):
    """The fin's (y0, y1) at height z, between its sections."""
    for a, b in zip(sections[:-1], sections[1:]):
        (_, ya0, za), (_, ya1) = a
        (_, yb0, zb), (_, yb1) = b
        if za <= z <= zb:
            f = (z - za) / (zb - za)
            return ya0 + (yb0 - ya0) * f, ya1 + (yb1 - ya1) * f
    raise ValueError(z)


def panel_outline_yz(sections):
    """The panel's outline in (y, z), following the fin's outer face between PANEL_Z."""
    z0, z1 = PANEL_Z
    zs = [z0] + [sec[0][2] for sec in sections if z0 < sec[0][2] < z1] + [z1]
    lo = [(fin_y_at(sections, z)[0], z) for z in zs]
    hi = [(fin_y_at(sections, z)[1], z) for z in zs]
    return lo[::-1] + hi                                   # down the back edge, up the front edge


def fin_panel_cut(outer_x, sgn):
    """Everything beyond the fin's set-back outer face (sgn +1: the outer face is at +x), between PANEL_Z."""
    x0 = outer_x - FIN_PANEL_T if sgn > 0 else outer_x - 5.0
    return Box(FIN_PANEL_T + 5, 80, PANEL_Z[1] - PANEL_Z[0], align=None).moved(Location((x0, 90.0, PANEL_Z[0])))


def fin_panel_from(sections, outer_x, sgn, block=None):
    """Oak, a flat plate on the fin's outer face: its outline is the fin's, every inside corner R 1.65; two
    countersunk M3 x 8 into inserts. Cut from the outer face in one setup."""
    pts = panel_outline_yz(sections)
    f = rounded(poly_face(pts), CORNER_R)               # in a plane (u = y, v = z)
    f = f.faces()[0] if hasattr(f, 'faces') else f
    plate = extrude(f, FIN_PANEL_T)                     # w 0..T
    T = np.eye(4)                                       # (u, v, w) -> crown: u -> y, v -> z, w -> +x
    T[:3, 0], T[:3, 1], T[:3, 2] = (0, 1, 0), (0, 0, 1), (1, 0, 0)
    T[:3, 3] = (outer_x - FIN_PANEL_T if sgn > 0 else outer_x, 0, 0)
    plate = plate.moved(loc(T))
    for x, y, z in fin_panel_screws(sections, outer_x):
        plate = plate - Solid.make_cone(3.2, 1.7, 1.5, Plane(origin=(x + sgn * 0.01, y, z), z_dir=(-sgn, 0, 0))) - \
            Solid.make_cylinder(1.7, 20, Plane(origin=(x + sgn * 1.0, y, z), z_dir=(-sgn, 0, 0)))
    return plate


def fin_panel():
    return fin_panel_from(FIN, FIN[0][1][0], +1)


def leaf_screws():
    """M3 x 8 countersunk, heads 0.4 down in the leaf's Ø6.8 countersinks, into inserts in the frame block (W)."""
    return Compound([csk_screw(x, y, -1.8, 8.0, up=False) for x, y in LEAF_SCREWS]).moved(loc(leaf_mat()))


def leaf_screw_holes():
    h = None
    for x, y in LEAF_SCREWS:
        c = Cylinder(1.7, 20, align=None).moved(Location((x, y, -10))) + \
            Solid.make_cone(1.7, 3.4, 1.7, Plane(origin=(x, y, -3.1), z_dir=(0, 0, 1)))
        h = c if h is None else h + c
    return h.moved(loc(leaf_mat()))


# Oak cover under the swing servo ("the big cap"): the same plan as the printed block's servo end, so the base reads as
# oak with the printed block a band above it. In leaf-local coordinates (the servo's axis is the leaf's z).
CAP_GAP, CAP_FLOOR, CAP_R = 0.5, 2.5, 3.0      # 0.5 so the R 1.65 pocket corners clear the servo's
CAP_SERVO_X = (-37.5, -14.0)


def servo_box_local():
    """The swing servo's body in leaf-local coordinates: (x0, y0, z0, x1, y1, z1)."""
    S = SERVO
    M = np.linalg.inv(leaf_mat()) @ swing_servo_mat()
    c = [(M @ np.array([x, y, z, 1.0]))[:3] for x in (0, S['L']) for y in (0, S['W']) for z in (0, S['H'])]
    c = np.array(c)
    return (*c.min(0), *c.max(0))


def tab_screws_local():
    S = SERVO
    M = np.linalg.inv(leaf_mat()) @ swing_servo_mat()
    return [(M @ np.array([S['L'] / 2 + sx * S['tab_hole_c'] / 2, S['W'] / 2, S['tab_z'], 1.0]))[:3] for sx in (-1, 1)]


def cap_servo_local():
    """Leaf-local. Oak, pocket from the top (the servo drops in), outline round, lead slot at the far end. The tabs
    sit 0.2 above its rim; M2 x 16 come down through the printed block and the tabs into 1.6 pilots in the rim."""
    x0, y0, z0, x1, y1, z1 = servo_box_local()
    ztop = FRAME_BLOCK['z'][0] - SERVO['tab_t'] - 0.2
    zbot = z0 - CAP_GAP - CAP_FLOOR
    out = poly_face(round_rect(CAP_SERVO_X[0], FRAME_BLOCK['y'][0], CAP_SERVO_X[1], FRAME_BLOCK['y'][1], CAP_R))
    body = extrude(out, ztop - zbot).moved(Location((0, 0, zbot)))
    pocket = poly_face(round_rect(x0 - CAP_GAP, y0 - CAP_GAP, x1 + CAP_GAP, y1 + CAP_GAP, CORNER_R))
    body = body - extrude(pocket, ztop - zbot).moved(Location((0, 0, z0 - CAP_GAP)))
    cx = 0.5 * (x0 + x1)                                   # lead slot: from the bottom face, out through the end wall
    body = body - slot2d((cx, y0 + 2.0), (cx, FRAME_BLOCK['y'][0] - 1.5), 2.5, zbot - 1.0, (z0 - CAP_GAP + 7.0) - zbot + 1.0)
    for p in tab_screws_local():                           # 1.6 pilots for the M2 x 16, hand-drilled
        body = body - Cylinder(0.8, 9.5, align=None).moved(Location((p[0], p[1], ztop - 9.5)))
    return body


def cap_servo():
    return cap_servo_local().moved(loc(leaf_mat()))


# ---------------------------------------------------------------------------------------------------------------
# All parts, and where they are
# ---------------------------------------------------------------------------------------------------------------
class Parts:
    """Every part once, in W (cassette, pinions and blades in their own frames)."""

    def __init__(self):
        P = her_parts()
        self.blade = [blade_part(i) for i in range(3)]
        self.follower = [follower(i) for i in range(3)]
        self.cam = [cam_plate(i) for i in range(3)]
        self.carriage = carriage()
        self.cassette_hw = cassette_hardware()
        self.block = block_part()
        self.cap = cap_part()
        self.spread_servo = servo_model().moved(loc(spread_servo_mat()))
        self.pinion16 = pinion16_part()
        self.sector = sector_part()
        self.leaf = leaf_part().moved(loc(leaf_mat())) - leaf_screw_holes()
        self.pinion24 = pinion_socket(P['pinion24'], -4.8)
        self.swing_servo = servo_model().moved(loc(swing_servo_mat()))
        self.hw = dict(column_hardware(), **turntable_hardware())
        self.hw['head_screws'] = head_hardware()
        Tb = loc(np.linalg.inv(T_base()))
        self.base_extra = {'base_frame': base_frame_part().moved(Tb), 'fin_panel': fin_panel().moved(Tb),
                           'pad_plate': pad_plate('R').moved(Tb), 'side_plate': side_plate('R').moved(Tb),
                           'cap_servo': cap_servo(),
                           'leaf_screws': leaf_screws()}

    def swinging(self, s):
        """W solids that ride on the turntable, at fold travel s."""
        C = loc(cassette_mat(s))
        out = {'block': self.block, 'cap': self.cap, 'sector': self.sector, 'spread_servo': self.spread_servo,
               'carriage': self.carriage.moved(C), 'carriage_bolts': self.cassette_hw.moved(C),
               'pinion16': self.pinion16.moved(loc(pinion16_mat(s)))}
        for i in range(3):
            out['cam_' + RIB_NAMES[i]] = self.cam[i].moved(C)
            M = loc(rib_mat(i, s))
            out['blade_' + RIB_NAMES[i]] = self.blade[i].moved(M)
            out['follower_' + RIB_NAMES[i]] = self.follower[i].moved(M)
        for k, v in self.hw.items():
            out[k] = v
        return out

    def base(self, beta):
        out = {'leaf': self.leaf, 'swing_servo': self.swing_servo,
               'pinion24': self.pinion24.moved(loc(pinion24_mat(beta)))}
        out.update(self.base_extra)
        return out

    def crown(self, t):
        beta, s = beta_of(t), travel_of(t)
        Mb, Ms = T_base(), swing_mat(beta_of(t))
        out = {k: v.moved(loc(Ms)) for k, v in self.swinging(s).items()}
        out.update({k: v.moved(loc(Mb)) for k, v in self.base(beta).items()})
        return out


# ---------------------------------------------------------------------------------------------------------------
# The left wing (Kai, 2026-12-09: "the wings are going to be symmetric on both sides, but ... their placement might
# have to just be a little bit different" so they don't collide over the eye). The mirror image of the right, 21 mm
# further forward (three layer pitches), so the two fans pass one behind the other. Its base moves forward with it,
# so it has its own fin back to the left hub cover. Rule for the firmware: the right (back) wing leads in, or moves
# with the left; the left never arrives ahead of it; folding is the reverse (README "Both wings").
# ---------------------------------------------------------------------------------------------------------------
LEFT_OFFSET = (0.0, 21.0, 0.0)
FIN_L = (((-50.0, 128.0, -52.0), (-33.5, 138.0)),     # crown, left: the base 21 forward, the pad where the right's is
         ((-50.0, 118.0, -38.0), (-34.0, 134.0)),
         ((-50.0, 110.0, -30.0), (-35.0, 128.0)),
         ((-50.0, 107.5, -24.6), (-37.0, 118.0)))


def to_left(shape):
    """Right-wing crown solid -> the left wing's (mirrored across x = 0, then moved LEFT_OFFSET)."""
    return shape.mirror(Plane.YZ).moved(Location(LEFT_OFFSET))


def base_frame_left():
    block = to_left(frame_block_crown())
    fin = prism(FIN_L) - fin_panel_cut(FIN_L[0][0][0], -1) - rail_groove().mirror(Plane.YZ) - lock_hole(-1)
    body = block + fin - fin_inserts(FIN_L, FIN_L[0][0][0], -1)
    return body - to_left(grow_box_local(T_base() @ swing_servo_mat(), 0.4))


def fin_panel_left():
    return fin_panel_from(FIN_L, FIN_L[0][0][0], -1)


class LeftParts:
    """The left wing in the crown, from the right's parts."""

    def __init__(self, A):
        self.A = A
        self.base_frame = base_frame_left()
        self.fin_panel = fin_panel_left()
        self.pad_plate = pad_plate('L')               # the left cover's own underside
        self.side_plate = side_plate('L')

    def crown(self, t):
        out = {}
        for k, v in self.A.crown(t).items():
            if k in ('base_frame', 'fin_panel', 'pad_plate', 'side_plate'):
                continue
            out[k] = to_left(v)
        out['base_frame'] = self.base_frame
        out['fin_panel'] = self.fin_panel
        out['pad_plate'] = self.pad_plate
        out['side_plate'] = self.side_plate
        return out


MATERIALS = {
    'blade_leading': '6061 aluminium, 2.0 plate (Carvera Z1: T1 single-flute O 3.175; 1.0 follower pin hole, hand drilled at the T2 spot)',
    'blade_middle': '6061 aluminium, 2.0 plate', 'blade_lower': '6061 aluminium, 2.0 plate',
    'cam_leading': '6061 aluminium, 2.0 plate', 'cam_middle': '6061 aluminium, 2.0 plate',
    'cam_lower': '6061 aluminium, 2.0 plate',
    'block': 'oak, milled (Z1), 20 thick', 'cap': 'oak, milled (Z1), 7 thick', 'cap_servo': 'oak, milled (Z1), 18.4 thick (a 20 offcut)',
    'carriage': 'PLA, printed', 'sector': 'PLA, printed', 'pinion24': 'PLA, printed', 'pinion16': 'PLA, printed',
    'leaf': 'PLA, printed', 'base_frame': 'PLA, printed', 'fin_panel': 'oak, milled (Z1), 4 thick',
    'pad_plate': 'PLA, printed standing on its end (no supports); the rail block: two M3 heat-set inserts in its back',
    'side_plate': '6061 aluminium, 2.0 plate: cut rear face up (the two countersinks), one setup; T1, T3',
    'spacers': 'PLA, printed',
    'assembly_shim': 'PLA, printed flat; two, used only while assembling (README step 4), then pulled out'}


def part_colour(name):
    """Display colour by material, for the STEP (and so for Fusion)."""
    if name.startswith(('blade', 'cam_', 'side_plate')):
        return (0.82, 0.84, 0.88)
    if name.startswith(('follower', 'column', 'carriage_bolts', 'head_screws', 'turntable_screw',
                         'turntable_washer', 'leaf_screws', 'pivot_washers')):
        return (0.55, 0.56, 0.60)
    if 'sleeve' in name or 'bearings' in name:
        return (0.85, 0.70, 0.35)
    if name.startswith(('cap', 'block', 'fin_panel')):
        return (0.80, 0.62, 0.40)
    if name.endswith('servo'):
        return (0.15, 0.25, 0.60)
    if name in ('sector', 'pinion24', 'pinion16'):
        return (0.55, 0.30, 0.20)
    return (0.25, 0.25, 0.28)


def named(parts, label):
    """An assembly whose children carry the part names and colours, so the STEP keeps them (the master's import
    showed Body1-24 before)."""
    kids = []
    for k, v in parts.items():
        v = v.moved(Location((0, 0, 0)))
        col = Color(*part_colour(k))
        sols = v.solids() if len(v.solids()) > 1 else []
        if sols:                                         # a compound of several solids loses its colour on export
            for q in sols:
                q.color = col
            v = Compound(children=list(sols), label=k)
        v.label, v.color = k, col
        kids.append(v)
    return Compound(children=kids, label=label)


def made_parts(A):
    """Every made part in its making frame (plates flat at z 0..PLATE_T, face up as cut)."""
    made = {'blade_' + RIB_NAMES[i]: A.blade[i] for i in range(3)}
    for i in range(3):
        c = A.cam[i].moved(Location((0, 0, -CAM_Z[i])))
        made['cam_' + RIB_NAMES[i]] = c
    hw = column_hardware()                                 # the spacers at the lengths the column uses
    sp = [s_.moved(Location((0, 0, -s_.bounding_box().min.Z)))
          for s_ in list(hw['pivot_spacers']) + [hw['pivot_top_spacer'], hw['rear_spacer']]]
    made.update(carriage=A.carriage, block=A.block.moved(Location((0, 0, -BLOCK_BOSS))),
                cap=A.cap.moved(Location((0, 0, -CAP_Z))), sector=A.sector, pinion24=A.pinion24,
                pinion16=A.pinion16, leaf=A.leaf, base_frame=base_frame_part(), fin_panel=fin_panel(),
                pad_plate=pad_plate('R'), side_plate=side_plate_flat(), cap_servo=cap_servo_local(),
                spacers=Compound([q.moved(Location((12 * k - q.bounding_box().center().X, -q.bounding_box().center().Y, 0)))
                                  for k, q in enumerate(sp)]),
                assembly_shim=assembly_shim())
    return made


def assembly_shim():
    """A fork that holds cam plates 1 and 2 at height on the blade below until the carriage is on.

    At 2.0 plate each cam plate sits 2.5 over the blade below it and only the carriage comb holds it there
    (README "Assembly", step 4). The fork straddles the pivot column (6.6 slot over the 6.0 spacers and washers),
    2.4 thick so it pulls out once the carriage bolts are tight."""
    t, w, l, slot, deep = 2.4, 14.0, 20.0, 6.6, 10.0
    body = Box(l, w, t, align=(Align.MIN, Align.CENTER, Align.MIN))
    cut = Box(deep + 1, slot, t + 2, align=(Align.MIN, Align.CENTER, Align.MIN)).moved(Location((-1, 0, -1)))
    end = Cylinder(slot / 2, t + 2, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((deep, 0, -1)))
    return body - cut - end


def export_all(A):
    os.makedirs(os.path.join(HERE, 'step'), exist_ok=True)
    os.makedirs(os.path.join(HERE, 'stl'), exist_ok=True)
    out = {}
    for k, v in made_parts(A).items():
        v = v.moved(Location((0, 0, 0)))
        v.label, v.color = k, Color(*part_colour(k))
        export_step(v, os.path.join(HERE, 'step', k + '.step'))
        export_stl(v, os.path.join(HERE, 'stl', k + '.stl'), tolerance=0.02, angular_tolerance=0.1)
        bb = v.bounding_box()
        out[k] = dict(material=MATERIALS[k], volume_mm3=round(v.volume, 1),
                      size=[round(bb.max.X - bb.min.X, 1), round(bb.max.Y - bb.min.Y, 1), round(bb.max.Z - bb.min.Z, 1)])
    L = LeftParts(A)
    for t, tag in ((0.0, 'folded'), (1.0, 'in'), (2.0, 'spread')):
        export_step(named(A.crown(t), 'wing R (%s)' % tag), os.path.join(HERE, 'step', 'wing_on_crown_%s.step' % tag))
        export_step(named(L.crown(t), 'wing L (%s)' % tag), os.path.join(HERE, 'step', 'wing_L_on_crown_%s.step' % tag))
    os.makedirs(os.path.join(HERE, 'step', 'left'), exist_ok=True)
    os.makedirs(os.path.join(HERE, 'stl', 'left'), exist_ok=True)
    for k, v in made_parts(A).items():                   # the left's parts are mirror images of the right's
        if k in ('base_frame', 'fin_panel', 'pad_plate'):
            continue
        m = v.mirror(Plane.YZ)
        export_step(m, os.path.join(HERE, 'step', 'left', k + '_L.step'))
        export_stl(m, os.path.join(HERE, 'stl', 'left', k + '_L.stl'), tolerance=0.02, angular_tolerance=0.1)
    for k, v in (('base_frame', L.base_frame), ('fin_panel', L.fin_panel), ('pad_plate', L.pad_plate)):
        export_step(v, os.path.join(HERE, 'step', 'left', k + '_L.step'))
        export_stl(v, os.path.join(HERE, 'stl', 'left', k + '_L.stl'), tolerance=0.02, angular_tolerance=0.1)
    return out


if __name__ == '__main__':
    print(json.dumps(report_blades(), indent=1))
    A = Parts()
    rep = dict(version='v3 (2026-12-09)', blades=report_blades(), parts=export_all(A), placement=dict(
        tilt_deg=TILT, pivot_in=PIVOT_IN,
        turntable_axis_point=[round(c, 2) for c in (T_base() @ np.array([TURNTABLE[0], 0, TURNTABLE[1], 1]))[:3]],
        turntable_axis_dir=[round(c, 4) for c in T_base()[:3, 1]], beta_in=BETA_IN, swing=SWING, mesh=MESH,
        servo_heading=SERVO_HEADING, block_bolts=block_bolt_lengths(), side_plate=dict(
            y=SIDE_Y, x=SIDE_X, z=SIDE_Z, ear_bolts=EAR_BOLTS, block_bolts=BLOCK_BOLTS), fin=FIN),
        drives=dict(swing='MG90S under her leaf, her 24T pinion on her 24T-equivalent half gear, 1:1: 157.5 deg of servo = 157.5 deg of swing',
                    spread='MG90S in the oak block, her 16T m1 pinion (7 thick) on her m1 rack (7 thick, on the carriage): 85.94 deg of servo = 12 mm = folded to spread'))
    path = os.path.join(HERE, 'wings.json')
    if os.path.exists(path):                               # plates.py's nest lives in the same file
        old = json.load(open(path))
        if 'plates' in old:
            rep['plates'] = old['plates']
    json.dump(rep, open(path, 'w'), indent=1)
    for k, v in A.crown(2.0).items():
        bb = v.bounding_box()
        print('%-18s vol %8.1f  bb %s %s' % (k, v.volume, tuple(round(c, 1) for c in (bb.min.X, bb.min.Y, bb.min.Z)),
                                           tuple(round(c, 1) for c in (bb.max.X, bb.max.Y, bb.max.Z))))
