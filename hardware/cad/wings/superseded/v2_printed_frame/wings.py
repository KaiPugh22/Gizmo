"""
The wing for the crown: her "4646 Geared Swing", finished and fitted beside and under the eye.

    ~/.local/share/crown-cad/bin/python -I wings.py            build every part, write step/ stl/ wings.json
    ~/.local/share/crown-cad/bin/python -I wings_check.py all  sweep the motion, check every pose (writes check.json)
    ~/.local/share/crown-cad/bin/python -I wings_render.py     pictures in docs/

Why each thing is the shape it is: README.md beside this file. The script keeps her solids as they came out of her
Fusion file (source/her_step/, exported unchanged from source/4646 Geared Swing.f3d) and adds to them.

HOW IT MOVES (Kai, 2026-12-09: "the turntable's meant to be spinning in from the side, and then the arms go up and
fan out"). Her file is drawn with its Y axis up: her sector is a turntable lying flat on her leaf, her frame stands on
it 42 mm off the axis, and the wing reaches out sideways. Her drawn pose is the folded wing out at the side. The
turntable spins it 165 deg forward and in, until it lies across the front of the eye; then her rack slides her cam
cassette and the blades rise and fan out over the eye.

FRAMES
  W, her design frame, exactly as in her file. Blades pivot on +Z through the origin, her cassette slides along Y,
     her turntable turns about +Y through TURNTABLE (her (-24, -42)).
  Crown, the master's band frame (x across, + the wearer's right; y forward; z up, 0 on the band's centreline).
  Swing beta: her turntable angle. BETA_IN (wing across the eye) maps W to the crown by T_in(); the swinging parts at
     beta are at T_base() . RY(beta), the base parts at T_base() = T_in() . RY(BETA_IN)^-1.
"""
import json
import math
import os

import numpy as np
from build123d import (Box, Compound, Cylinder, Edge, Face, Kind, Location, Plane, Polyline, Solid, Vector, Wire,
                       export_step, export_stl, extrude, import_step, make_face, offset)

HERE = os.path.dirname(os.path.abspath(__file__))
HER = os.path.join(HERE, 'source', 'her_step')

# ---------------------------------------------------------------------------------------------------------------
# Her mechanism, as she left it (read from her file: source/her_inventory.json, source/her_sketches.json)
# ---------------------------------------------------------------------------------------------------------------
RIB_Z = (2.0, 8.8, 15.6)                        # each rib's plate starts this high (her occurrence offsets)
RIB_OPEN = (33.554, 3.871, -41.829)             # rib angles at cassette travel 0 = fanned out (her pose)
RIB_SPAN = (-47.5506, -26.8694, 8.8251)         # change over the 12 mm that folds them (her motion links 3, 5, 7)
TRAVEL = 12.0                                   # the cassette moves -Y by this to fold the fan
RACK_DEG = 85.94367                             # her 16T pinion turns this for the 12 mm (her "Cam drive" link)
PEG = ((-8.0907, 8.3127), (-9.2432, 3.8163), (-9.0826, -1.9990))   # follower centres, each rib's own frame
RIB_NAMES = ('leading', 'middle', 'lower')
RIB_T = 3.0                                     # her ribs are 3.0 thick: the blades are 3.0 6061 plate
TURNTABLE = (-24.0, -42.0)                      # her turntable axis, W (X, Z), parallel to +Y
HB_T = np.array([[1, 0, 0, -24.0], [0, 0, 1, -10.0], [0, -1, 0, -42.0], [0, 0, 0, 1]])   # her sector and leaf
HB_PINION_X = -24.0                             # her 24T pinion sits 24 off the axis (its local x)
P16_T = np.array([[0.7071068, -0.7071068, 0, -39.0], [0.7071068, 0.7071068, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])

# ---------------------------------------------------------------------------------------------------------------
# What this script adds or changes (README "What changed from her file")
# ---------------------------------------------------------------------------------------------------------------
BLADE_GROW = dict(length=1.20, width=1.35, from_u=10.0, ramp=20.0)   # Kai: "make the blades a little bit bigger";
                                                # her tail, pivot and follower stay; beyond u = 10 the feather is
                                                # 1.2x as long and 1.35x as wide, so each keeps her shape
CORNER_R = 1.65         # inside corners for the 3.175 compression bit (Kai: R >= 1.6)
FOLLOWER_D, FOLLOWER_HOLE, FOLLOWER_BELOW = 3.0, 3.2, 3.0   # 3 x 6 steel dowel in her 3.5 slots, Loctite 648
SLEEVE_BORE = 4.1       # her sector turns in her leaf on a 4 x 0.45 brass sleeve over an M3 bolt
BASE_TURN = 0.0         # her leaf, 24T pinion and swing servo stay where she put them: every other angle round the
                        # turntable is crossed by the swinging frame (wings_check.py, 2026-12-09)
SERVO_HEADING = 90.0    # the swing servo's body turned this far about its own shaft from pointing away from the axis
BETA_IN = 172.5         # turntable angle with the wing across the eye; BETA_IN - SWING is folded at the side
SWING = 165.0           # her half gear has 180 deg of teeth: 7.5 deg (half a tooth) kept at each end
TILT = 16.0             # the turntable leans out this far, so the wing rises as it spins in (README "Where it goes")
PIVOT_IN = (52.0, 176.0, -36.0)   # crown position of the blade pivot with the wing across the eye
MESH = {'pinion24': 0.0, 'pinion16': 0.0}   # tooth phases, found by mesh_phase() and checked in wings_check.py

# MG90S, as modelled (22.8 x 12.2 x 28.5 overall, 32.2 over the tabs)
SERVO = dict(L=22.8, W=12.2, H=22.5, shaft_from_end=5.9, bump_d=11.8, bump_h=2.5, spline_d=4.8, spline_h=3.5,
             tab_span=32.2, tab_t=2.5, tab_z=15.6, tab_hole=2.2, tab_hole_c=27.8)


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


def RY(beta, about=TURNTABLE):
    """Her turntable turned by beta about +Y through `about` (W). +beta takes +X toward -Z."""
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
    """W -> crown for the swinging parts at turntable angle beta."""
    return T_base() @ RY(beta)


def beta_of(t):
    """Motion parameter t: 0..1 the swing (folded at the side -> across the eye), 1..2 the fan (folded -> spread)."""
    return BETA_IN - SWING + SWING * min(max(t, 0.0), 1.0)


def travel_of(t):
    return TRAVEL * (1.0 - min(max(t - 1.0, 0.0), 1.0))


def rib_angle(i, s):
    return RIB_OPEN[i] + RIB_SPAN[i] * s / TRAVEL


def rib_mat(i, s):
    return mat_rz(rib_angle(i, s), tz=RIB_Z[i])


def cassette_mat(s):
    M = np.eye(4)
    M[1, 3] = -s
    return M


def pinion16_mat(s, phase=None):
    """Her 16T pinion turned with the rack: 12 mm of travel is RACK_DEG."""
    phase = MESH['pinion16'] if phase is None else phase
    return P16_T @ mat_rz(phase - RACK_DEG * s / TRAVEL)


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
# Her solids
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


# ---------------------------------------------------------------------------------------------------------------
# Blades: her ribs, a little bigger, as 3 mm 6061 plate
# ---------------------------------------------------------------------------------------------------------------
def top_face(solid, z):
    fs = [f for f in solid.faces() if abs(f.center().Z - z) < 1e-4 and abs(f.normal_at().Z) > 0.999]
    fs.sort(key=lambda f: -f.area)
    return fs[0]


def grow_xy(x, y, g=BLADE_GROW):
    """Her rib outline -> the bigger blade, in the rib's own frame (blade along +X from the pivot)."""
    u0, kl, kw, ramp = g['from_u'], g['length'], g['width'], g['ramp']
    xn = x if x <= u0 else u0 + kl * (x - u0)
    w = min(max((x - u0) / ramp, 0.0), 1.0)
    return xn, y * (1 + (kw - 1) * w)


def wire_points(w, step=0.25):
    pts = []
    for e in w.order_edges():
        n = max(2, int(e.length / step))
        for k in range(n):
            p = e.position_at(k / n)
            pts.append((p.X, p.Y))
    return pts


def blade_outline(rib):
    """(her outline face, grown and machinable outline face, her inner wires) for one rib, all at z 0."""
    plate = rib & Box(400, 100, RIB_T, align=None).moved(Location((-100, -50, 0)))
    f = top_face(plate, RIB_T)
    pts = wire_points(f.outer_wire())
    grown = [grow_xy(x, y) for x, y in pts]
    keep = [grown[0]]
    for p in grown[1:]:
        if math.hypot(p[0] - keep[-1][0], p[1] - keep[-1][1]) > 0.2:
            keep.append(p)
    if math.hypot(keep[-1][0] - keep[0][0], keep[-1][1] - keep[0][1]) < 0.2:
        keep.pop()
    face = make_face(Polyline(*[(x, y, 0) for x, y in keep], close=True))
    closed = offset(offset(face, CORNER_R, kind=Kind.ARC), -CORNER_R, kind=Kind.ARC)
    down = Location((0, 0, -RIB_T))
    return Face(f.outer_wire()).moved(down), closed, [Face(w).moved(down) for w in f.inner_wires()]


def blade_part(i):
    P = her_parts()
    hers, closed, inner = blade_outline(P['rib'][i])
    b = extrude(closed, RIB_T)
    for h in inner:                                   # her pivot hole, as drawn
        b = b - extrude(h, RIB_T)
    return b - follower_hole(i)


def follower(i):
    x, y = PEG[i]
    return Cylinder(FOLLOWER_D / 2, RIB_T + FOLLOWER_BELOW, align=None).moved(Location((x, y, -FOLLOWER_BELOW)))


def follower_hole(i):
    x, y = PEG[i]
    return Cylinder(FOLLOWER_HOLE / 2, 20, align=None).moved(Location((x, y, -10)))


def report_blades():
    P = her_parts()
    out = []
    for i in range(3):
        hers, closed, _ = blade_outline(P['rib'][i])
        bh, bc = hers.bounding_box(), closed.bounding_box()
        b = blade_part(i)
        out.append(dict(name=RIB_NAMES[i], length_hers=round(bh.max.X - bh.min.X, 1), length=round(bc.max.X - bc.min.X, 1),
                        width_hers=round(bh.max.Y - bh.min.Y, 1), width=round(bc.max.Y - bc.min.Y, 1),
                        area_hers=round(hers.area, 1), area=round(closed.area, 1), mass_g=round(b.volume * 2.70e-3, 2)))
    return out


# ---------------------------------------------------------------------------------------------------------------
# Servos (MG90S) and hardware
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
    """4x4 placing servo_model(): spline axis along `up` through shaft_point, spline tip `tip` along up from it,
    the servo's length running along `length_dir` from the shaft."""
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
    """MG90S in her MF90 envelope: shaft up her +Z at (-39, 0), spline 3 mm into her 16T pinion's hub (hub's end at
    Z -13), body toward -Z, its length along +Y from the shaft (her envelope: Y -5.5..17.5)."""
    return servo_frame((-39.0, 0.0, 0.0), (0, 0, 1), (0, 1, 0), tip=-10.0)


def swing_servo_mat():
    """MG90S under her leaf: spline up into her 24T pinion's hub (hub's end at the pinion's local z -4.8), body
    hanging below the leaf, its length running on away from the turntable axis."""
    M = base_turn_mat() @ HB_T
    shaft = (M @ np.array([HB_PINION_X, 0, 0, 1.0]))[:3]
    away = M[:3, 0] * np.sign(HB_PINION_X)
    head = RY(SERVO_HEADING, about=(0.0, 0.0))[:3, :3] @ away
    return servo_frame(shaft, M[:3, 2], head, tip=-4.8 + 3.2)


def pivot_hardware():
    """M3 x 25 countersunk up through her foot and the three blades, spacers between, nyloc on top."""
    screw = Cylinder(1.5, 25.6, align=None).moved(Location((0, 0, -7.0))) + \
        Solid.make_cone(3.0, 1.5, 1.5, Plane(origin=(0, 0, -7.0), z_dir=(0, 0, 1)))
    sp = []
    for z0, z1 in ((-4.5, 2.0), (5.0, 8.8), (11.8, 15.6)):
        sp.append(Cylinder(2.5, z1 - z0, align=None).moved(Location((0, 0, z0))) -
                  Cylinder(1.6, 30, align=None).moved(Location((0, 0, z0 - 5))))
    nut = Solid.make_cylinder(3.2, 4.0, Plane(origin=(0, 0, 18.6), z_dir=(0, 0, 1))) - \
        Cylinder(1.5, 10, align=None).moved(Location((0, 0, 15)))
    return {'pivot_screw': screw, 'pivot_spacers': Compound(sp), 'pivot_nut': nut}


def turntable_hardware():
    """M3 x 12 socket head up through a 4 x 0.45 brass sleeve in her leaf into an M3 insert in her sector's hub: the
    sector, sleeve and screw turn together in the leaf. In her book-hinge frame (local z = her Y)."""
    def along(r, z0, z1):
        return Cylinder(r, z1 - z0, align=None).moved(Location((0, 0, z0)))
    hw = {'turntable_screw': along(1.5, -8.0, 3.0) + along(2.75, -11.0, -8.0),
          'turntable_sleeve': along(2.0, -8.0, -1.2) - along(1.55, -20, 20)}
    return {k: v.moved(loc(sector_mat())) for k, v in hw.items()}


# ---------------------------------------------------------------------------------------------------------------
# Small changes to her parts
# ---------------------------------------------------------------------------------------------------------------
def sector_part():
    """Her sector: hub bore opened for the brass sleeve (an M3 insert goes in from the tab side)."""
    return her_parts()['sector'] - Cylinder(SLEEVE_BORE / 2, 40, align=None).moved(Location((0, 0, -20)))


def pinion_socket(part, z_end, depth=3.6):
    """Socket for the MG90S spline (4.7, pressed on) and the M2 horn screw through the middle."""
    part = part - Cylinder(2.35, depth, align=None).moved(Location((0, 0, z_end - 0.01)))
    return part - Cylinder(1.1, 40, align=None).moved(Location((0, 0, -20)))


def leaf_part():
    """Her leaf: pivot bore opened for the sleeve, motor bore opened for the MG90S's boss (it sits in the leaf)."""
    lf = her_parts()['leaf'] - Cylinder(SLEEVE_BORE / 2, 40, align=None).moved(Location((0, 0, -20)))
    return lf - Cylinder(SERVO['bump_d'] / 2 + 0.3, 40, align=None).moved(Location((HB_PINION_X, 0, -20)))


def frame_part():
    """Her frame: foot and guide wall, servo saddle and riser, as drawn, with the 0.2 slide clearance her spine
    needs, a countersink for the pivot screw, the MG90S's outline cleared out of her saddle (her envelope was a
    plain box) and a block joining her sector's tab to her riser now the sector is turned (BASE_TURN)."""
    P = her_parts()
    body = P['foot'] - Box(0.2, 60.0, 30.0, align=None).moved(Location((-21.2, -25.0, -4.6)))
    body = body - Solid.make_cone(3.75, 0.0, 3.75, Plane(origin=(0, 0, -7.6), z_dir=(0, 0, 1)))
    sv = servo_model().moved(loc(spread_servo_mat()))
    body = body + (P['saddle'] - grow_box(sv, 0.3)) + P['riser']
    sec = sector_part().moved(loc(sector_mat()))
    tab = sec & Box(200, 2.5 + 3.0, 200, align=None).moved(Location((-100, -5.5 - 3.0, -100)))
    if tab is not None and BASE_TURN % 360:
        tb = tab.bounding_box()
        rb = P['riser'].bounding_box()
        x0, x1 = min(tb.min.X, rb.min.X), max(tb.max.X, rb.max.X)
        z0, z1 = min(tb.max.Z, rb.min.Z) - 0.01, max(tb.max.Z, rb.min.Z) + 3.0
        body = body + Box(x1 - x0, rb.max.Y - tb.min.Y, z1 - z0, align=None).moved(Location((x0, tb.min.Y, z0)))
    return body


def grow_box(shape, d):
    bb = shape.bounding_box()
    return Box(bb.max.X - bb.min.X + 2 * d, bb.max.Y - bb.min.Y + 2 * d, bb.max.Z - bb.min.Z + 2 * d, align=None).moved(
        Location((bb.min.X - d, bb.min.Y - d, bb.min.Z - d)))


def cassette_part():
    """Her spine, three cam plates and rack: one part, as drawn."""
    P = her_parts()
    body = P['spine']
    for c in P['cam'] + [P['rack']]:
        body = body + c
    return body


# ---------------------------------------------------------------------------------------------------------------
# Mount: a printed strut from under her leaf to the right hub cover's underside (README "Mounting")
# ---------------------------------------------------------------------------------------------------------------
MOUNT_SCREWS = ((44.0, 112.0), (50.0, 111.5))   # crown (x, y): M3 x 12 up into the right hub cover's underside,
                                                # 28-34 mm of solid oak above the bottom face there
STRUT_PATH = ((70.0, 128.0, -62.0), (61.0, 116.0, -53.0), (54.0, 114.0, -49.0), (48.0, 105.0, -49.0),
              (50.0, 110.0, -35.0), (50.0, 113.0, -23.0))   # free channel past the swing servo, found by a voxel
                                                # search and nudged for clearance (README "Mounting")
STRUT_R = 3.0
LEAF_SCREWS = ((-5.5, 5.0), (-5.5, -5.0))       # leaf local (x, y): M3 countersunk down through her leaf into inserts


def hub_bottom_z(x):
    """The right hub cover's underside at y 110-113 (master/ref built_eye_back.mesh.json), |x| 36..56."""
    xs = [36, 38, 40, 42, 44, 46, 48, 50, 52, 54, 56]
    zs = [-12.4, -13.5, -14.6, -15.8, -16.9, -18.0, -18.9, -18.9, -17.5, -13.2, -7.1]
    return float(np.interp(abs(x), xs, zs))


def mount_part():
    """Crown coordinates. Foot under her leaf (clear hole for the turntable screw's head), strut up the channel,
    pad under the hub cover, its top following the cover's sloping underside 0.3 short (a shim takes it up)."""
    ML = T_base() @ leaf_mat()
    foot = Box(15.0, 16.0, 9.0, align=None).moved(Location((-8.0, -8.0, -14.0)))
    foot = foot - Cylinder(3.3, 30, align=None).moved(Location((0, 0, -20)))           # turntable screw head
    for x, y in LEAF_SCREWS:
        foot = foot - Cylinder(2.0, 6.0, align=None).moved(Location((x, y, -11.0)))    # M3 insert, 4.0 x 6
    foot = foot.moved(loc(ML))
    strut = None
    pts = [np.array(p) for p in STRUT_PATH]
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        seg = Solid.make_cylinder(STRUT_R, float(np.linalg.norm(d)), Plane(origin=tuple(a), z_dir=tuple(d)))
        seg = seg + Solid.make_sphere(STRUT_R).moved(Location(tuple(b)))
        strut = seg if strut is None else strut + seg
    x0, x1, y0, y1 = 41.0, 53.0, 107.0, 116.5
    xs = np.linspace(x0, x1, 7)
    prof = [(x0, -25.0)] + [(x, hub_bottom_z(x) - 0.3) for x in xs] + [(x1, -25.0)]
    pad = extrude(make_face(Polyline(*[(x, y0, z) for x, z in prof], close=True)), amount=y1 - y0, dir=(0, 1, 0))
    for mx, my in MOUNT_SCREWS:
        pad = pad - Cylinder(1.7, 60, align=None).moved(Location((mx, my, -60)))
        pad = pad - Cylinder(3.0, 10, align=None).moved(Location((mx, my, -25.0 - 10 + 3.0)))
    return foot + strut + pad + servo_plate()


def servo_plate():
    """Crown coordinates. A plate under the swing servo's tabs (M2 x 8 up through the tabs into it), joined to the
    foot, so the servo is held on the base and its spline only turns her pinion."""
    S = SERVO
    Mv = T_base() @ swing_servo_mat()
    t0, t1 = S['tab_z'] + S['tab_t'], S['tab_z'] + S['tab_t'] + 3.0     # on top of the tabs
    x0, x1 = (S['L'] - S['tab_span']) / 2, (S['L'] + S['tab_span']) / 2
    plate = Box(x1 - x0, S['W'] + 6.0, t1 - t0, align=None).moved(Location((x0, -1.0, t0)))
    plate = plate - Box(S['L'] + 0.6, S['W'] + 0.6, 20, align=None).moved(Location((-0.3, -0.3, t0 - 5)))
    for sx in (-1, 1):
        cx = S['L'] / 2 + sx * S['tab_hole_c'] / 2
        plate = plate - Cylinder(0.8, 20, align=None).moved(Location((cx, S['W'] / 2, t0 - 5)))
    plate = plate.moved(loc(Mv))
    # tie to the foot: a bar from the plate's near end to the foot's underside
    ML = T_base() @ leaf_mat()
    a = (Mv @ np.array([x0 + 1.5, S['W'] + 2.5, t0 + 1.5, 1.0]))[:3]
    b = (ML @ np.array([3.0, 6.0, -12.0, 1.0]))[:3]
    d = b - a
    bar = Solid.make_cylinder(2.5, float(np.linalg.norm(d)), Plane(origin=tuple(a), z_dir=tuple(d)))
    return plate + bar


def leaf_screw_holes():
    h = None
    for x, y in LEAF_SCREWS:
        c = Cylinder(1.7, 20, align=None).moved(Location((x, y, -10))) + \
            Solid.make_cone(1.7, 3.4, 1.7, Plane(origin=(x, y, -3.1), z_dir=(0, 0, 1)))
        h = c if h is None else h + c
    return h.moved(loc(leaf_mat()))


# ---------------------------------------------------------------------------------------------------------------
# Oak cover over the swing servo (README "Covers")
# ---------------------------------------------------------------------------------------------------------------
CAP_WALL, CAP_GAP, CAP_R = 2.5, 0.4, 2.0


def cap_servo_local():
    """In the servo's own frame (body bottom at z 0, its top toward the leaf): an oak box over the body, open at
    the top, 2.5 walls, rounded upright edges, a slot in one end for the lead. Pocket and outline from the open side;
    flip for the bottom's chamfer (Kai's two-setup rule)."""
    S = SERVO
    H = S['tab_z'] - 0.2                                   # stops under the tabs
    x0, x1 = -CAP_GAP - CAP_WALL, S['L'] + CAP_GAP + CAP_WALL
    y0, y1 = -CAP_GAP - CAP_WALL, S['W'] + CAP_GAP + CAP_WALL
    z0 = -CAP_GAP - CAP_WALL
    outer = Box(x1 - x0, y1 - y0, H - z0, align=None).moved(Location((x0, y0, z0)))
    outer = outer.fillet(CAP_R, [e for e in outer.edges() if abs(e.tangent_at(0.5).Z) > 0.99])
    pocket = Box(S['L'] + 2 * CAP_GAP, S['W'] + 2 * CAP_GAP, H + 10, align=None).moved(
        Location((-CAP_GAP, -CAP_GAP, -CAP_GAP)))
    lead = Box(6.0, 4.0, 6.0, align=None).moved(Location((x1 - CAP_WALL - 1, S['W'] / 2 - 2, -CAP_GAP)))
    return outer - pocket - lead


def cap_servo():
    return cap_servo_local().moved(loc(swing_servo_mat()))


# ---------------------------------------------------------------------------------------------------------------
# All parts, and where they are
# ---------------------------------------------------------------------------------------------------------------
class Parts:
    """Every part once, in W (cassette, pinions and blades in their own frames)."""

    def __init__(self):
        P = her_parts()
        self.blade = [blade_part(i) for i in range(3)]
        self.follower = [follower(i) for i in range(3)]
        self.cassette = cassette_part()
        self.frame = frame_part()
        self.spread_servo = servo_model().moved(loc(spread_servo_mat()))
        self.pinion16 = pinion_socket(P['pinion16'], -13.0)
        self.sector = sector_part().moved(loc(sector_mat()))
        self.leaf = leaf_part().moved(loc(leaf_mat())) - leaf_screw_holes()
        self.pinion24 = pinion_socket(P['pinion24'], -4.8)
        self.swing_servo = servo_model().moved(loc(swing_servo_mat()))
        self.hw = dict(pivot_hardware(), **turntable_hardware())
        self.base_extra = {'mount': mount_part().moved(loc(np.linalg.inv(T_base()))), 'cap_servo': cap_servo()}

    def swinging(self, s):
        """W solids that ride on the turntable, at fold travel s."""
        out = {'frame': self.frame, 'sector': self.sector, 'spread_servo': self.spread_servo,
               'cassette': self.cassette.moved(loc(cassette_mat(s))),
               'pinion16': self.pinion16.moved(loc(pinion16_mat(s))),
               'turntable_screw': self.hw['turntable_screw'], 'turntable_sleeve': self.hw['turntable_sleeve']}
        for i in range(3):
            M = loc(rib_mat(i, s))
            out['blade_' + RIB_NAMES[i]] = self.blade[i].moved(M)
            out['follower_' + RIB_NAMES[i]] = self.follower[i].moved(M)
        for k in ('pivot_screw', 'pivot_spacers', 'pivot_nut'):
            out[k] = self.hw[k]
        return out

    def base(self, beta):
        """W solids fixed to the crown (the 24T pinion turned for beta)."""
        out = {'leaf': self.leaf, 'swing_servo': self.swing_servo,
               'pinion24': self.pinion24.moved(loc(pinion24_mat(beta)))}
        out.update(self.base_extra)
        return out

    def crown(self, t):
        """Every part in the crown frame at motion t (0..1 swing in, 1..2 fan out)."""
        beta, s = beta_of(t), travel_of(t)
        Mb, Ms = T_base(), swing_mat(beta_of(t))
        out = {k: v.moved(loc(Ms)) for k, v in self.swinging(s).items()}
        out.update({k: v.moved(loc(Mb)) for k, v in self.base(beta).items()})
        return out


MATERIALS = {
    'blade_leading': '6061 aluminium, 3.0 plate (Carvera Z1, 3.175 compression bit)',
    'blade_middle': '6061 aluminium, 3.0 plate', 'blade_lower': '6061 aluminium, 3.0 plate',
    'cassette': 'PLA, printed', 'frame': 'PLA, printed', 'sector': 'PLA, printed', 'pinion24': 'PLA, printed',
    'pinion16': 'PLA, printed', 'leaf': 'PLA, printed', 'mount': 'PLA, printed', 'cap_servo': 'oak, milled (Z1)'}


def export_all(A):
    """STEP and STL for every made part in a making frame, and the assembly on the crown at three poses."""
    os.makedirs(os.path.join(HERE, 'step'), exist_ok=True)
    os.makedirs(os.path.join(HERE, 'stl'), exist_ok=True)
    made = {'blade_' + RIB_NAMES[i]: A.blade[i] for i in range(3)}            # flat, plate face at z 0..3
    made.update(cassette=A.cassette, frame=A.frame, sector=A.sector, pinion24=A.pinion24, pinion16=A.pinion16,
                leaf=A.leaf, mount=mount_part(), cap_servo=cap_servo_local())
    out = {}
    for k, v in made.items():
        export_step(v, os.path.join(HERE, 'step', k + '.step'))
        export_stl(v, os.path.join(HERE, 'stl', k + '.stl'), tolerance=0.02, angular_tolerance=0.1)
        bb = v.bounding_box()
        out[k] = dict(material=MATERIALS[k], volume_mm3=round(v.volume, 1),
                      size=[round(bb.max.X - bb.min.X, 1), round(bb.max.Y - bb.min.Y, 1), round(bb.max.Z - bb.min.Z, 1)])
    for t, tag in ((0.0, 'folded'), (1.0, 'in'), (2.0, 'spread')):
        parts = A.crown(t)
        export_step(Compound(list(parts.values())), os.path.join(HERE, 'step', 'wing_on_crown_%s.step' % tag))
    return out


if __name__ == '__main__':
    print(json.dumps(report_blades(), indent=1))
    A = Parts()
    rep = dict(blades=report_blades(), parts=export_all(A), placement=dict(
        tilt_deg=TILT, pivot_in=PIVOT_IN, turntable_axis_point=[round(c, 2) for c in (T_base() @ np.array([TURNTABLE[0], 0, TURNTABLE[1], 1]))[:3]],
        turntable_axis_dir=[round(c, 4) for c in T_base()[:3, 1]], beta_in=BETA_IN, swing=SWING, mesh=MESH,
        servo_heading=SERVO_HEADING, mount_screws=MOUNT_SCREWS, strut=STRUT_PATH),
        drives=dict(swing='MG90S under her leaf, her 24T pinion on her 24T-equivalent half gear, 1:1: 165 deg of servo = 165 deg of swing',
                    spread='MG90S on her frame, her 16T m1 pinion on her m1 rack: 85.94 deg of servo = 12 mm = folded to spread'))
    json.dump(rep, open(os.path.join(HERE, 'wings.json'), 'w'), indent=1)
    for k, v in A.crown(2.0).items():
        bb = v.bounding_box()
        print('%-18s vol %8.1f  bb %s %s' % (k, v.volume, tuple(round(c, 1) for c in (bb.min.X, bb.min.Y, bb.min.Z)),
                                           tuple(round(c, 1) for c in (bb.max.X, bb.max.Y, bb.max.Z))))
