"""
The wing for the crown: her "4646 Geared Swing", finished, made machinable and fitted beside and under the eye.

    ~/.local/share/crown-cad/bin/python -I wings.py            build every part, write step/ stl/ wings.json
    ~/.local/share/crown-cad/bin/python -I wings_check.py all  sweep the motion, check every pose (writes check.json)
    ~/.local/share/crown-cad/bin/python -I wings_render.py     pictures in docs/

Why each thing is the shape it is: README.md beside this file. v3 (2026-12-09, Kai's second round): the head is now
plates, spacers and M3 bolts. Her cam slots, follower positions, gears, turntable and motion law are kept exactly;
what holds them is new. v2 (her printed frame and cassette) is in superseded/v2_printed_frame/.

HOW IT MOVES (Kai, 2026-12-09: "the turntable's meant to be spinning in from the side, and then the arms go up and
fan out"). Her file is drawn with its Y axis up: her sector is a turntable, her frame stood on it 42 mm off the axis
(v3: 32, Kai 2026-12-10, "a little bit closer") and the wing reaches out sideways. The turntable spins the folded
wing 157.5 deg forward and in, until it lies across the front of the eye; then her rack slides the cam cassette and
the blades rise and fan out over the eye.

FRAMES
  W, her design frame, exactly as in her file. Blades pivot on +Z through the origin, the cassette slides along Y,
     her turntable turns about +Y through TURNTABLE (hers was (-24, -42); v3 has it 10 nearer the head).
  Crown, the master's band frame (x across, + the wearer's right; y forward; z up, 0 on the band's centreline).
  Swing beta: her turntable angle. BETA_IN (wing across the eye) maps W to the crown by T_in(); the swinging parts at
     beta are at T_base() . RY(beta), the base parts at T_base() = T_in() . RY(BETA_IN)^-1.

THE HEAD, back (her -Z, toward the face) to front (polished 2026-12-10: README "Polish"):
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
  cam plates slide on both. Behind the blades the rack stack joins the three cam plates: a printed spacer, the 5.0
  6061 rack plate (her teeth, cut with a tapered ball), a printed clamp, on two M3 bolts. Her half gear and the
  turntable arm, one flat print, carry the head on the turntable 32 behind the blades.
"""
import json
import math
import os

import numpy as np
from build123d import (Align, Axis, Box, Color, Compound, Cylinder, Face, Kind, Location, Plane, Polyline, Solid, Vertex, Wire,
                       export_step, export_stl, extrude, import_step, make_face, offset, Edge, Vector)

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
TURNTABLE = (-33.0, -35.0)                      # turntable axis, W (X, Z), parallel to +Y: hers was 42 behind the
                                                # blades; v3 had it at (-24, -32), 32 behind; since Kai's "parallel to eye"
                                                # (2026-12-11) it is 9 further out and 3 further back, so the wing turned
                                                # out at the side clears the stones and the headband (README "Spinning the
                                                # other way"). The pose across the eye does not move.
HB_T = np.array([[1, 0, 0, TURNTABLE[0]], [0, 0, 1, -10.0], [0, -1, 0, TURNTABLE[1]], [0, 0, 0, 1]])   # her sector and leaf
HB_PINION_X = -24.0                             # her 24T pinion sits 24 off the axis (its local x)
# The swing gears since "parallel to eye" (2026-12-11): the turntable now turns 180 deg, from the wing out at the side
# parallel to the eye (BETA_OUT) to across the eye, which a 180 deg MG90S can't do 1:1 with any margin. A 25T pinion
# on a 23T-equivalent half gear (module 1, so the centre distance stays her 24 and the servo doesn't move) turns the
# turntable 25/23 of the servo: 180 deg of swing is 165.6 of servo, 7.2 spare at each end (README "Spinning the other
# way", the drive). The half gear's teeth run SECTOR_TEETH (its own angle; the tooth in mesh is at 180 - beta), so the
# servo can't drive it off them at either end. The parts keep her names (sector, pinion24).
SWING_GEAR = dict(pinion=25, sector=23, module=1.0, backlash=0.15, tip_trim=0.05, face=(-1.0, 3.0))
# The swing pinion's hub round the spline (Kai, 2026-12-13: "the big gears that clip onto the servo, I just had one that
# snapped ... you can make the bit that surrounds the servo bit a lot bigger"). Hers was r 3.2 over a bore to r 2.5, 0.7
# of wall. It now fills the leaf's 12.4 window to 0.5 off its wall (r 5.3 here, 0.9 off), stops 0.5 over the servo's
# bump, and meets the gear's underside on a fillet that keeps 0.5 off the leaf's top edge. Teeth, bore, spline socket
# and horn screw hole unchanged (README "Swing pinion hub").
PINION_HUB = dict(r_in=3.0, r=5.3, z0=-4.6, fillet=0.5)
SECTOR_TEETH = (-12.0, 210.0)                   # deg, the half gear's own frame: in end 12 past, out end 24.5 past
P16_ROT = 45.0                                  # her 16T pinion's tooth phase (her P16 transform)

# ---------------------------------------------------------------------------------------------------------------
# v3: the layer stack and what holds it (README "The head")
# ---------------------------------------------------------------------------------------------------------------
PLATE_T = 2.0                                   # one sheet of 6061 for blades and cam plates: Kai's plate is 2.0
                                                # (2026-12-09); the layer pitch stays 7.0, so nothing else moves
BLADE_Z = (2.0, 9.0, 16.0)                      # her ribs were at 2.0, 8.8, 15.6: 7.0 pitch now
CAM_Z = tuple(z - 0.5 - PLATE_T for z in BLADE_Z)   # each cam plate 0.5 under its blade: -0.5, 6.5, 13.5
BLOCK_TOP, BLOCK_THIN, BLOCK_BOSS = -2.0, -8.0, -22.0
CAP_Z, CAP_T, CAP_CHAMFER = 19.55, 5.0, 1.0     # the front cap: 5 mm 6061 (Kai, 2026-12-11, README "Kai's overnight list")
CAP_OAK_T = 7.0                                 # the oak cap it replaces (kept as cap_oak, a drop-in: the same underside)
CAP_NUT_POCKET = 6.5                            # square, for a DIN 562 M3 nut (5.5): T1's R 1.6 corners clear its corners
CAP_LIGHTEN = dict(depth=2.0, wall=3.0, boss_r=5.0)   # the aluminium cap's underside pocket: 3.0 left under the top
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
FOLLOWER_D, FOLLOWER_LEN, CSK_D = 3.0, 5.0, 6.3   # the sleeve's OD (as the bearing's was); CSK_D: countersinks
# The follower since Kai picked it (2026-12-10: "Can you prepare the M2 one, please?"; he has no 681ZZ or 1 x 5
# dowels): an M2 x 5 cap screw up from under the cam plate, its head ground to FOL_HEAD[1], carrying a free sleeve
# that rolls in her 3.5 slot, its shank glued (Loctite 638) into a 2.0 hole hand-drilled at the blade's T2 pilot,
# its tip 0.1 under the visible face. Nothing threaded, nothing on the blade's face (README "How it moves", Drive).
PIN_D = 2.0                                     # the blade's follower hole: drill 2.0 by hand at the T2 pilot
FOL_SCREW = (2.0, 5.0)                          # M2 cap screw: shank diameter, length under the head
FOL_HEAD = (3.3, 1.6)                           # its head, filed down (spun in a drill against a file) from 3.8 x 2.0:
                                                # 3.3 passes the 3.5 slot at assembly; 1.6 clears the blade below by
                                                # 0.3 at the cassette's lowest float
FOL_SLEEVE = (3.0, 2.1, (-3.05, -0.1))          # brass tube 3.0 x 0.45 (or printed PETG): OD, bore, blade-frame z
                                                # span: the whole cam plate band at either end of the +-0.5 float
FOL_HEAD_TOP = -3.1                             # blade frame: the head's top, 0.1 under the plate at its lowest
BRG_W = 1.5                                     # (retired: the 681ZZ's width)
BRG_Z = FOL_SLEEVE[2]                           # old name for the rolling part's z span, still read by the CAM
TAP_M3 = 2.5                                    # M3 tap drill: no longer used for a thread anywhere (Kai has no taps, and
FOLLOWER_TAP = TAP_M3                            # T17 needs a 4 mm collet); old names, still read by hardware/cnc/wing_blades
PIN_HOLE_M3 = 3.0                               # cam plate 0's two stack-bolt holes, hand drilled 3.0 at the T2 marks: the
                                                # bolts' shanks drive it, nothing is threaded (README "The head", no taps)
STACK_INSERT = (4.0, 4.0)                       # M3 heat-set insert in the cassette spacer's top: hole diameter, depth

# The rack stack behind the blades (Kai, 2026-12-10: a rack "machined downwards" with tapered bits from his 10 mm
# aluminium; README "Rack"): a 5.0 6061 rack plate between cam plates 1 and 2, a printed spacer under plate 1 and a
# printed countersunk clamp over plate 2, on the two M3 bolts. Moved out 3 with the servo.
SHIFT_X = -3.0                                  # rack and spread servo, 3 further from the pivot than hers
CAR_X = (-32.25, -23.0)                         # the stack's plan (the old carriage's), behind the rack's teeth
CAR_Y = (-6.0, 18.0)
CAR_Z = (1.5, 18.5)                             # the spacer's foot to the clamp's top
COMB_X = -29.0                                  # cam plates 1 and 2's tabs reach this far (as cut)
CAR_BOLT_LEN = 19.0      # M3 x 20 with 1.0 ground off the tip: flush with plate 0, never down to the oak (README "The head")
STOP_D, STOP_T = 9.0, 1.0  # flange at the foot of the pivot and rear spacers: the cassette's lower stop, 0.5 under plate 0
CAR_BOLTS = ((-26.0, -3.0), (-26.0, 15.0))      # M3 x 20 countersunk down from the clamp's top into inserts in the
                                                # cassette spacer; their shanks run on through cam plate 0 and drive it
PINION_Z = (7.7, 14.7)                          # her 16T profile, 7 thick (hers was 2.5)
RACK_TOOL = dict(name='T2', kind='30 deg V-bit, 0.3 tip, single flute', tip=0.3, half_angle=15.0, cone=5.36)
                                                # 2026-12-11: T4 (0.8 corn cob) snapped twice in the gaps; the metal rack is
                                                # cut on its side, teeth up, by T2 (README "Rack": why its cone fits her 20 deg
                                                # gap, and how)
RACK_BACK_X = -25.0                             # the metal rack's back: 10 deep, the 10 mm plate's thickness, as it stands
RACK_NOTCH = (3.3, -27.9)                       # open-backed notches for the stack bolts: width (y), bottom (x); the bolt can
                                                # sit 0.4 off the bottom, so the rack is set by the mesh, not the notch
RACK_PRINT_ALLOW = 0.05                         # the printed stand-in: each flank thinned this much (README "Rack")
RACK_PRINT_SLOT = (3.4, 0.25, 0.4)              # its bolt slots: width, rack travel +x (to the rear spacer, 0.43 away) and -x
RACK_OVERCUT = 0.3                              # (the T4 rack's cut past its far face; kept for old callers)
RACK_PLATE_Z = (CAM_Z[1] + PLATE_T, CAM_Z[2])   # 8.5..13.5: the gap between cam plates 1 and 2
CAS_SPACER_Z = (CAM_Z[0] + PLATE_T, CAM_Z[1])   # 1.5..6.5: printed, between plates 0 and 1
CAS_CLAMP_Z = (CAM_Z[2] + PLATE_T, CAR_Z[1])    # 15.5..18.5: printed, countersunk, over plate 2
RACK_ROOT_X = -32.75                            # her root line, moved out SHIFT_X
RACK_HOLE_D = 3.2                               # (the T4 rack's round bolt holes; kept for old callers)
RACK_LAYERS = RACK_LAYERS_MADE = PINION_LAYERS = 1   # (kept for old callers: the rack and the 16T are straight now)

SLEEVE_BORE = 4.1       # her leaf's pivot bore: a 4 x 0.45 brass sleeve turns in it, clamped under her sector's hub
BASE_TURN = -6.0        # her leaf, the swing pinion and servo, the base plate, turned this far about the turntable from
                        # where she put them (0 until 2026-12-11): the out end then keeps 9.5 deg before the oak block
                        # meets the pinion, more than the servo's 7.8 spare (README "Spinning the other way")
SERVO_HEADING = 90.0    # the swing servo's body turned this far about its own shaft from pointing away from the axis
BETA_IN = 172.5         # turntable angle with the wing across the eye; BETA_IN - SWING is folded at the side
SWING = 157.5           # folded (the rest pose) to across the eye. Her half gear had 180 deg of teeth, 7.5 past in and
                        # 15 past folded; since 2026-12-11 the new half gear's teeth run SECTOR_TEETH (12 past in, 22.5
                        # past out), see SWING_GEAR
BETA_OUT = BETA_IN - 180.0  # the wing out at the side, its fan in the eye's plane: the across-the-eye pose turned half a
                        # turn about the turntable (Kai, 2026-12-11: "parallel to eye", then "Redesign for parallel").
                        # Folded (BETA_IN - SWING) stays the rest pose; out is 22.5 beyond it, and the fan spreads there
                        # as it does across the eye (README "Spinning the other way")
TILT = 16.0             # the turntable leans out this far, so the wing rises as it spins in (README "How it moves")
# Every wing part DESIGN_OUT outboard of where it was first fitted (Kai, 2026-12-11: "Adopt 8 mm", after the what-if
# over a range of faces; README "Both wings", the view). The mount's web and rail block stay on the ear holes and the
# hanger jogs out below them. The environment variable WINGS_OUT overrides it for a what-if (whatif/).
DESIGN_OUT = 8.0
WING_OUT = float(os.environ.get('WINGS_OUT', DESIGN_OUT))
HANGER_TRIM = float(os.environ.get('WINGS_TRIM', '0') or 0)    # what-if: the hanger's inner face and foot moved this
                                                               # far outboard alone (the cheaper edge trim)
PIVOT_IN = (52.0 + WING_OUT, 166.0, -36.0)   # crown position of the blade pivot with the wing across the eye; y = 176 - the
                                  # 10 the axis moved, so the base stays put (README "Base frame", closer)
MESH = {'pinion24': 0.0, 'pinion16': 0.0}   # tooth phases, checked in wings_check.py

# MG90S, as modelled (22.8 x 12.2 x 28.5 overall, 32.2 over the tabs)
SERVO = dict(L=22.8, W=12.2, H=22.5, shaft_from_end=5.9, bump_d=11.8, bump_h=2.5, spline_d=4.8, spline_h=3.5,
             tab_span=32.2, tab_t=2.5, tab_z=15.6, tab_hole=2.2, tab_hole_c=27.8)
# The lead leaves the case at the shaft end, low on its end face (README "Servo lead exits (2026-12-14)"): both lead
# slots are cut at that end. 'far' rebuilds the slots exactly as they were cut until 2026-12-14 (the made parts).
SERVO_LEAD_END = 'shaft'
SERVO_LEAD = dict(z=3.3, relief=(7.0, 4.0, 4.0), cable=(3.4, 1.3))  # centre above the case bottom; strain relief
                                                # (out, wide, tall: the SG90 drawing's boot, 7 out); flat lead (wide,
                                                # thick): as modelled, measure yours
LEAD_SLOT = dict(w=5.0, above=3.8, past=0.5)    # slot width; its roof above the lead's centre; its end round past the face
LEAD_HOOK = 1.5     # the lead folded back on itself at the boot's tip reaches this far past it (r 0.2 inside, 1.3 lead)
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


SWING_SERVO_SPARE = 7.2     # servo degrees left at each end of out .. in (180 - 165.6, halved)


def swing_servo_deg(beta, side='R'):
    """The swing servo's command (0..180) for turntable angle beta, as the MG90S is meshed (README "Spinning the other
    way", docs/servo-angles.md): the right rises from out to in, the left is its mirror about 90."""
    r = SWING_GEAR['sector'] / SWING_GEAR['pinion']
    v = SWING_SERVO_SPARE + (beta - BETA_OUT) * r
    return v if side == 'R' else 180.0 - v


def swing_servo_table():
    return {name: dict(beta=b, right=round(swing_servo_deg(b), 1), left=round(swing_servo_deg(b, 'L'), 1))
            for name, b in (('out', BETA_OUT), ('folded', BETA_IN - SWING), ('in', BETA_IN))}


def base_turn_mat():
    return RY(BASE_TURN)


def sector_mat():
    return base_turn_mat() @ HB_T


def leaf_mat():
    return base_turn_mat() @ HB_T


def pinion24_mat(beta, phase=None):
    """The swing pinion (25T since 2026-12-11; still called pinion24), turning the other way to the half gear: the
    turntable turns 25/23 of it."""
    phase = MESH['pinion24'] if phase is None else phase
    return base_turn_mat() @ HB_T @ mat_rz(0.0, tx=HB_PINION_X) @ mat_rz(phase - beta * SWING_GEAR['sector'] / SWING_GEAR['pinion'])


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
    """In the rib's own frame, plate face at z 0..PLATE_T. Bearing hole 4.1; the follower's 2.0 hole (drilled by hand)."""
    _, out = blade_outline(i)
    b = extrude(out, PLATE_T)
    b = b - Cylinder(BEARING_BORE / 2, 20, align=None).moved(Location((0, 0, -10)))
    x, y = PEG[i]
    return b - Cylinder(PIN_D / 2, PLATE_T + 2, align=None).moved(Location((x, y, -1)))


def follower(i):
    """The M2 follower in the blade's frame: the cap screw's head under the cam plate, its shank up through the sleeve
    into the blade's 2.0 hole (glued), tip 0.1 under the visible face; the sleeve rolls in the slot (one solid for the
    checks: the sleeve's OD is what meets the slot)."""
    x, y = PEG[i]
    (d, L), (hd, hh), (od, _, (s0, s1)) = FOL_SCREW, FOL_HEAD, FOL_SLEEVE
    head = Cylinder(hd / 2, hh, align=None).moved(Location((x, y, FOL_HEAD_TOP - hh)))
    shank = Cylinder(d / 2, L, align=None).moved(Location((x, y, FOL_HEAD_TOP)))
    sleeve = Cylinder(od / 2, s1 - s0, align=None).moved(Location((x, y, s0)))
    return head.fuse(shank, sleeve).clean()


def follower_sleeve():
    """The sleeve as made: brass tube 3.0 x 0.45 cut to length, or printed PETG (bore reamed 2.1), standing up."""
    od, bore, (s0, s1) = FOL_SLEEVE
    return tube(0, 0, 0, s1 - s0, od, bore)


def head_relief():
    """The leading blade's follower head passes 0.7 below the oak block's top: a groove along its path, 0.3 round it
    and 0.3 under it, cut from the block's top (W frame)."""
    x, y = PEG[0]
    pts = []
    for s_ in np.linspace(-0.4, TRAVEL + 0.4, 27):
        c = rib_mat(0, s_) @ np.array([x, y, 0, 1.0])
        pts.append((c[0], c[1]))
    r = FOL_HEAD[0] / 2 + 0.3
    z_bot = BLADE_Z[0] + FOL_HEAD_TOP - FOL_HEAD[1] - 0.3
    out = None
    for a, b in zip(pts, pts[1:]):
        seg = slot2d(a, b, r, z_bot, BLOCK_TOP - z_bot + 1.0)
        out = seg if out is None else out.fuse(seg)
    return out.clean()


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
    for x, y in CAR_BOLTS:                             # plate 0: 3.0 drilled, a close fit on the shank; 1 and 2 clear
        r = PIN_HOLE_M3 / 2 if i == 0 else 1.7
        body = body - Cylinder(r, 20, align=None).moved(Location((x, y, -10)))
    return body.moved(Location((0, 0, CAM_Z[i])))


# ---------------------------------------------------------------------------------------------------------------
# The rack stack: her rack teeth on a 5.0 6061 plate, cut with the tapered ball; printed spacer and clamp
# ---------------------------------------------------------------------------------------------------------------
def rack_teeth(z0=RACK_PLATE_Z[0], z1=RACK_PLATE_Z[1]):
    """Her rack's toothed edge (tips at her x -32, pitch line -31), moved out SHIFT_X, toothed along all of CAR_Y.

    Her rack has 7 teeth (her y -15.1 to 5.75), but the pitch point runs through cassette y 0 to 12, so trimming it
    to the stack left 4 and the pinion ran off past s ~ 8 (README "Checks", the 2 mm review). A copy shifted by
    exactly 4 pitches (4 pi) keeps her tooth phase and covers y -15.1 to 18.3; CAR_Y trims it."""
    r = her_parts()['rack']
    r = r.fuse(r.moved(Location((0, 4 * math.pi, 0)))).clean()
    sl = r & Box(4.0, CAR_Y[1] - CAR_Y[0], 0.4, align=None).moved(Location((-32.5, CAR_Y[0], -9.6)))
    f = [f for f in sl.faces() if abs(f.normal_at().Z) > 0.999 and f.center().Z > -9.3][0]
    face = Face(f.outer_wire()).moved(Location((SHIFT_X, 0, -f.center().Z)))
    return extrude(face, z1 - z0).moved(Location((0, 0, z0)))


def rack_setback(z):
    """The rack's flanks are straight now (T4 cuts them vertically): no set-back at any height."""
    return 0.0


def rack_nominal_face():
    """Her toothed edge along all of CAR_Y, backed to the stack's back (x -23), as a face at z 0."""
    body = rack_teeth(8.0, 15.0) + Box(CAR_X[1] - (RACK_ROOT_X + 0.01), CAR_Y[1] - CAR_Y[0], 7.0, align=None).moved(
        Location((RACK_ROOT_X + 0.01, CAR_Y[0], 8.0)))
    sl = body.clean() & Box(30, 40, 0.2, align=None).moved(Location((-40, -10, 10.9)))
    f = [f for f in sl.faces() if abs(f.normal_at().Z) > 0.999 and f.center().Z > 11.0][0]
    return Face(f.outer_wire()).moved(Location((0, 0, -f.center().Z)))


def _rack_layer(face, r0, delta):
    """What the bit leaves at one height: the ball's fillet r0 in the root corners (a closing by r0), the toothed edge
    set back delta by the wider cone. T1 cuts the back and the ends, straight, so only x < -32.4 is set back."""
    closed = offset(offset(face, r0, kind=Kind.ARC), -r0, kind=Kind.ARC)
    closed = closed if isinstance(closed, Face) else closed.faces()[0]
    f = closed if delta < 1e-6 else offset(closed, -delta, kind=Kind.ARC)
    f = f if isinstance(f, Face) else f.faces()[0]
    keep = face & Box(CAR_X[1] + 32.4 + 0.5, 40, 1, align=None).moved(Location((-32.4, -10, -0.5)))
    fs = f.fuse(keep).clean().faces()
    fs.sort(key=lambda q: -q.area)
    return fs[0]


def rack_v_margin(face=None):
    """How T2 fits her gap, from her profile (README "Rack"): (root land, depth, least room left beside the cone).

    Teeth up, T2's tip traces each flank. Its cone (15 deg a side) is steeper than her flanks (20 deg), so its near side
    never touches the flank it traces. With its tip in one root corner, its far side is closest to the other flank at the
    root (land - tip), and opens to the tip line."""
    f = rack_nominal_face() if face is None else face
    xs = [v.X for v in f.vertices()]
    x_tip = min(xs)
    x_root = max(x for x in xs if x < x_tip + 4.0)          # (a part tooth at an end adds a vertex between)
    sl = f & Box(0.002, 60, 1, align=None).moved(Location((x_root - 0.051, -30, -0.5)))
    ys = sorted((q.bounding_box().min.Y, q.bounding_box().max.Y) for q in sl.faces())
    land = min(b[0] - a[1] for a, b in zip(ys, ys[1:])) - 2 * 0.05 * math.tan(math.radians(20))
    depth = x_root - x_tip
    t15, t20 = math.tan(math.radians(RACK_TOOL['half_angle'])), math.tan(math.radians(20.0))
    room = land - RACK_TOOL['tip'] + min(0.0, depth * (t20 - t15))
    return round(land, 3), round(depth, 3), round(room, 3)


def rack_plate(n=None):
    """The metal rack in the cassette's frame (2026-12-11, after T4 snapped twice; README "Rack"): her profile exactly,
    10 deep (tips x -35, back x -25), 5.0 thick, two notches open at the back for the stack bolts.

    It is cut on its side from the 10 mm plate's offcut, teeth up: T2 traces her flanks across the 5.0 face width, then
    the bar is flipped and T1 cuts the notches and the outline. T2's tip (0.3) fits her root land (0.83) and its cone
    fits the gap at every depth (rack_v_margin), so the gaps come out exactly hers and her 16T is kept."""
    land, depth, room = rack_v_margin()
    assert land >= RACK_TOOL['tip'] and room > 0.1 and depth < RACK_TOOL['cone'], 'T2 does not fit her gap'
    z0, z1 = RACK_PLATE_Z
    face = rack_nominal_face() & Face.make_rect(RACK_BACK_X + 40, 40).moved(Location(((RACK_BACK_X - 40) / 2, 6, 0)))
    face = face if isinstance(face, Face) else face.faces()[0]
    body = extrude(face, z1 - z0).moved(Location((0, 0, z0)))
    w, xb = RACK_NOTCH
    for x, y in CAR_BOLTS:
        body = body - Box(RACK_BACK_X + 1 - xb, w, 30, align=None).moved(Location((xb, y - w / 2, -10)))
    return body


def rack_print():
    """The printed stand-in for the metal rack (2026-12-11, PLA, printed flat): the old rack plate's outline (12 deep,
    tips x -35, back x -23), each flank thinned RACK_PRINT_ALLOW, and slots so it is set against the 16T by feel
    (README "Rack")."""
    z0, z1 = RACK_PLATE_Z
    face = offset(rack_nominal_face(), -RACK_PRINT_ALLOW, kind=Kind.INTERSECTION)
    face = face if isinstance(face, Face) else face.faces()[0]
    body = extrude(face, z1 - z0).moved(Location((0, 0, z0)))
    w, plus, minus = RACK_PRINT_SLOT
    for x, y in CAR_BOLTS:                       # the rack moving +x puts the bolt at -x in the rack, and so on
        for xc in (x - plus, x + minus):
            body = body - Cylinder(w / 2, 30, align=None).moved(Location((xc, y, -10)))
        body = body - Box(plus + minus, w, 30, align=None).moved(Location((x - plus, y - w / 2, -10)))
    return body


def _stack_layer(z, csk=False):
    """A printed layer of the stack: the old carriage's plan, vertical edges R 1, the bolts clear (csk: countersunk
    from the top)."""
    x0, x1 = CAR_X
    body = Box(x1 - x0, CAR_Y[1] - CAR_Y[0], z[1] - z[0], align=None).moved(Location((x0, CAR_Y[0], z[0])))
    body = body.fillet(1.0, body.edges().filter_by(Axis.Z))
    for x, y in CAR_BOLTS:
        body = body - (csk_hole(x, y, z[1], up=False) if csk else Cylinder(1.7, 30, align=None).moved(Location((x, y, -10))))
    return body


def cassette_spacer():
    """Printed, under cam plate 1's tab, on cam plate 0's: holds plate 1 at height at the tab end, and carries the
    stack bolts' two M3 heat-set inserts, pressed in from its top. Nothing in the stack is tapped (README "The head")."""
    body = _stack_layer(CAS_SPACER_Z)
    d, h = STACK_INSERT
    for x, y in CAR_BOLTS:
        body = body - Cylinder(d / 2, h + 0.01, align=None).moved(Location((x, y, CAS_SPACER_Z[1] - h)))
    return body


def cassette_clamp():
    """Printed, over cam plate 2's tab: the bolts' countersunk heads (the old carriage's roof)."""
    return _stack_layer(CAS_CLAMP_Z, csk=True)


def cassette_hardware():
    out = []
    for x, y in CAR_BOLTS:
        out.append(csk_screw(x, y, CAR_Z[1], CAR_BOLT_LEN, up=False))   # tip flush with plate 0's underside
    return Compound(out)


# ---------------------------------------------------------------------------------------------------------------
# Pinions: her tooth profiles, thicker
# ---------------------------------------------------------------------------------------------------------------
def her_profile_face(solid, z):
    sl = solid & Box(60, 60, 0.4, align=None).moved(Location((-30, -30, z - 0.2)))
    f = [f for f in sl.faces() if abs(f.normal_at().Z) > 0.999 and f.center().Z > z][0]
    return Face(f.outer_wire()).moved(Location((0, 0, -f.center().Z)))


def her_profile(solid, z, z_new0, h):
    return extrude(her_profile_face(solid, z), h).moved(Location((0, 0, z_new0)))


def pinion16_part(n=None):
    """Her 16T module 1 pinion, 7 thick and straight (the draft that matched the tapered ball is gone with it), on the
    MG90S spline (socket from below), M2 horn screw through."""
    face = her_profile_face(her_parts()['pinion16'], -9.0)
    g = extrude(face, PINION_Z[1] - PINION_Z[0]).moved(Location((0, 0, PINION_Z[0])))
    g = g - Cylinder(2.35, 3.6, align=None).moved(Location((0, 0, PINION_Z[0] - 0.01)))
    g = g - Cylinder(1.1, 40, align=None).moved(Location((0, 0, -20)))
    return g - Cylinder(2.1, 2.0, align=None).moved(Location((0, 0, PINION_Z[1] - 2.0)))


def spur_pts(z, gap_at=0.0, m=None, backlash=None, tip_trim=None, n=10):
    """An involute spur gear's outline (pressure angle 20), centred on the origin, a tooth SPACE centred at `gap_at`
    deg. Module and backlash from SWING_GEAR; the tips trimmed tip_trim, the roots a plain arc at r - 1.25 m."""
    g = SWING_GEAR
    m = g['module'] if m is None else m
    bl = g['backlash'] if backlash is None else backlash
    tt = g['tip_trim'] if tip_trim is None else tip_trim
    r = m * z / 2
    rb = r * math.cos(math.radians(20.0))
    ra, rf = r + m - tt, r - 1.25 * m
    inv = lambda a: math.tan(a) - a
    psi = (math.pi * m / 2 - bl / 2) / (2 * r) + inv(math.radians(20.0))   # half the tooth's angle, at the base circle
    pitch = 2 * math.pi / z
    rs = np.linspace(max(rb, rf), ra, n)
    flank = [(R, psi - inv(math.acos(min(1.0, rb / R)))) for R in rs]       # (radius, half angle from the tooth's centre)
    pts = []
    for k in range(z):
        c = math.radians(gap_at) + (k + 0.5) * pitch                          # tooth centre
        side = []
        if rf < rb:
            side.append((rf, flank[0][1]))
        side += flank
        right = [(R, c - a) for R, a in side]
        left = [(R, c + a) for R, a in reversed(side)]
        tip = [(ra, c - flank[-1][1] + t * 2 * flank[-1][1]) for t in np.linspace(0, 1, 4)[1:-1]]
        root_a0 = c + side[0][1]
        root_a1 = c + pitch - side[0][1]
        root = [(rf, root_a0 + t * (root_a1 - root_a0)) for t in np.linspace(0, 1, 5)[1:-1]]
        for R, a in right + tip + left + root:
            pts.append((R * math.cos(a), R * math.sin(a)))
    return pts


def swing_pinion_part():
    """The 25T pinion: her hub and spline boss under the teeth (z -4.8 .. -1), grown to PINION_HUB since 2026-12-13, the
    new teeth over her face (z -1 .. 3), a space centred on its local +x at phase 0 (toward the axis, where the half
    gear's tooth at 180 sits at beta 0)."""
    z0, z1 = SWING_GEAR['face']
    teeth = extrude(poly_face(spur_pts(SWING_GEAR['pinion'], gap_at=0.0)), z1 - z0).moved(Location((0, 0, z0)))
    hub = her_parts()['pinion24'] & Box(60, 60, z0 + 4.8, align=None).moved(Location((-30, -30, -4.8)))
    return teeth.fuse(hub).fuse(swing_pinion_hub()).clean()


def swing_pinion_hub():
    """The pinion's hub boss (PINION_HUB, since 2026-12-13): a ring round her hub from r_in out to r, z0 up to the
    gear's underside (SWING_GEAR face[0]), with a concave fillet into it. r_in is outside her bore's spline grooves
    (r 2.5), so the socket pinion_socket cuts is the same as before."""
    h, zw = PINION_HUB, SWING_GEAR['face'][0]
    r, f, ri = h['r'], h['fillet'], h['r_in']
    c = (r + f, zw - f)                                     # the fillet's centre (x = radius, y = z)
    mid = (c[0] - f * math.sqrt(0.5), c[1] + f * math.sqrt(0.5))
    pl = Plane.XZ                                           # local (x, y) = world (x, z)
    edges = [Edge.make_line(pl.from_local_coords(a), pl.from_local_coords(b)) for a, b in
             (((ri, h['z0']), (r, h['z0'])), ((r, h['z0']), (r, zw - f)))]
    edges.append(Edge.make_three_point_arc(pl.from_local_coords((r, zw - f)), pl.from_local_coords(mid),
                                           pl.from_local_coords((r + f, zw))))
    top = zw + 0.2                                           # 0.2 into the gear's solid web, so the fuse is clean
    edges += [Edge.make_line(pl.from_local_coords(a), pl.from_local_coords(b)) for a, b in
              (((r + f, zw), (r + f, top)), ((r + f, top), (ri, top)), ((ri, top), (ri, h['z0'])))]
    return Solid.revolve(Face(Wire(edges)), 360, Axis.Z)


def swing_sector_teeth():
    """The half gear's toothed layer in its own frame (z -1 .. 3): 23T-equivalent teeth over SECTOR_TEETH, a tooth
    centred at 180 deg, and her hub disc (r 5.8) all round. Cut through tooth spaces at both ends."""
    zt = SWING_GEAR['sector']
    z0, z1 = SWING_GEAR['face']
    pitch = 360.0 / zt
    gear = poly_face(spur_pts(zt, gap_at=180.0 - pitch / 2))                 # tooth centred at 180
    a0 = 180.0 - pitch / 2 - math.ceil((180.0 - pitch / 2 - SECTOR_TEETH[0]) / pitch) * pitch   # a space at or below
    a1 = 180.0 + pitch / 2 + math.ceil((SECTOR_TEETH[1] - 180.0 - pitch / 2) / pitch) * pitch   # ... and at or above
    wedge = [(0.0, 0.0)] + [(20 * math.cos(math.radians(a)), 20 * math.sin(math.radians(a)))
                            for a in np.linspace(a0, a1, 64)]
    layer = gear & poly_face(wedge)
    layer = layer.fuse(poly_face(circle_pts((0.0, 0.0), 5.8, 64))).clean()
    layer = layer.faces()[0] if hasattr(layer, 'faces') else layer
    return extrude(layer, z1 - z0).moved(Location((0, 0, z0)))


def swing_sector_local():
    """Her half gear with its toothed layer replaced (her hub and stub above z 3 kept)."""
    her_sec = her_parts()['sector']
    upper = her_sec & Box(60, 60, 20, align=None).moved(Location((-30, -30, SWING_GEAR['face'][1])))
    return swing_sector_teeth().fuse(upper).clean()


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


def servo_lead_end_x():
    """Servo-frame x of the end face the lead leaves from (the shaft end is x 0)."""
    return 0.0 if SERVO_LEAD_END == 'shaft' else SERVO['L']


def servo_lead_point(M):
    """Where the lead leaves the case (on its end face), and the outward direction, for a servo placed by M."""
    x = servo_lead_end_x()
    p = (M @ np.array([x, SERVO['W'] / 2, SERVO_LEAD['z'], 1.0]))[:3]
    d = M[:3, 0] * (-1.0 if x == 0.0 else 1.0)
    return p, d


def servo_lead_stub(M, out):
    """A straight lead (the 'far' end only): the boot on the end face, then the flat lead straight out to `out`."""
    S, (rl, rw, rh), (lw, lt) = SERVO, SERVO_LEAD['relief'], SERVO_LEAD['cable']
    x, sg, zc = servo_lead_end_x(), (-1.0 if servo_lead_end_x() == 0.0 else 1.0), SERVO_LEAD['z']
    def box(a, b, w, h):
        x0, x1 = sorted((x + sg * a, x + sg * b))
        return Box(x1 - x0, w, h, align=None).moved(Location((x0, S['W'] / 2 - w / 2, zc - h / 2)))
    return (box(0.0, rl, rw, rh) + box(rl - 0.01, max(out, rl + 0.5), lw, lt)).moved(loc(M))


def abox(x0, x1, y0, y1, z0, z1):
    """An axis-aligned box from its corners (any order)."""
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return Box(x1 - x0, y1 - y0, z1 - z0, align=None).moved(Location((x0, y0, z0)))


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
ARM_SCREWS = ((-27.0, -3.0), (-15.0, -3.0))     # M3 x 10 countersunk down from the block's top into the arm's inserts
ARM_Y = (-11.0, 1.5)        # turntable arm, W y: flush with her hub's underside (the print bed) up past the screws
ARM_TOP_X = (-31.0, -11.0)  # W x: its top under the block, between the fan servo's boss (x -32.4) and the pivot
ARM_TOP_H = 6.0             # the top 6 is full width: the two M3 inserts, 4.0 x 6
ARM_ROOT_R = 7.0            # its root round the axis (her hub is r 5.8; her 24T's tips come within r 11.1)
ARM_INSERT = (4.0, 5.0)     # the turntable screw's M3 insert, in the arm's top face over the axis
BOSS_CHAMFER = 4.0          # 45 deg on the boss's outer back edge: the folded block passes the base frame there
BOSS_WALL = 2.0             # oak at the boss's servo (-x) end, flush with the plate and cap (README "The head", the step)
BOSS_SIDES = 3.0            # oak round the rest of the servo pocket, at the boss's floor
BOSS_BEVEL = 4.0            # 45 deg round the boss's floor, from z -18 (0.1 under the servo pocket's floor) down to -22
TAB_END_MARGIN = 0.3        # oak beyond the servo tab at the +y end (1.0 elsewhere): the green stone's cradle passes
                            # closest there as the wing swings in (2026-12-11, after the 8 mm move); the tab screw's
                            # pilot keeps 1.7 of wall
TAB_END_CHAMFER = 1.2       # and 45 deg on the block's back edge there, x -56..-28
BOSS_TAB_EDGE_Y = 21.9      # that end's y
BOSS_FLARE_X = 1.2          # the boss's +x wall leans out this far by the plate: the arm's top is 1.4 from it
# The full-depth block (Kai, 2026-12-13; README "The head", "Full-depth block"): the whole outline runs from the front
# face down to the boss's floor, BOSS_BEVEL round the back edge, with a stepped pocket the arm's top sits in.
BLOCK_FULL = True
ARM_NEST = dict(x1=-10.5, y1=2.0, x0_deep=-33.0, x0_wide=-36.6, z_step=-18.6)   # the arm's sections plus 0.5: T20's R 1.59
                                                # inside corners then clear the arm's square edges (README, full-depth block)
PINION_RELIEF = dict(x1=8.5, y1=-5.5)   # the wide step carried on out the +x end on the -y side: the swing's 24T comes
                                        # up under the back as the wing folds in (0.4 at 172.5, touching from 175)
COLUMN_CBORE_D = 6.4        # the column screws' counterbores, from the new back up to the old one: still M3 x 30


def servo_pocket_rect():
    S, (x, y) = SERVO, SPREAD_SHAFT
    g = 0.5
    return (x - S['W'] / 2 - g, y - S['shaft_from_end'] - g, x + S['W'] / 2 + g, y + S['L'] - S['shaft_from_end'] + g)


def boss_rect():
    """The block's 20-deep servo boss in plan: BOSS_WALL at the -x end, BOSS_SIDES elsewhere (not out to the tabs in y:
    that costs the green stone's clearance)."""
    px0, py0, px1, py1 = servo_pocket_rect()
    return px0 - BOSS_WALL, py0 - BOSS_SIDES, px1 + BOSS_SIDES, py1 + BOSS_SIDES


def block_back_z(x0, x1):
    """The block's back face over W x0..x1: the boss's floor or the thin plate's (the arm's top sits on it)."""
    bx0, _, bx1, _ = boss_rect()
    if x1 <= bx0 or x0 >= bx1:
        return BLOCK_THIN
    if bx0 <= x0 and x1 <= bx1:
        return BLOCK_BOSS
    raise ValueError('x %.2f..%.2f straddles the boss edge' % (x0, x1))


def head_outline(margin):
    """Plan outline shared by the block and the cap: round the columns, the servo and its tabs, the boss's -x end,
    the cassette's rack stack, the arm."""
    S, (sx, sy) = SERVO, SPREAD_SHAFT
    pts = circle_pts((0, 0), 8.0 + margin) + circle_pts(REAR_COLUMN, 6.0 + margin)
    tab = (sx - S['W'] / 2 - 1 - margin, sy - S['shaft_from_end'] - (S['tab_span'] - S['L']) / 2 - 1 - margin,
           sx + S['W'] / 2 + 1 + margin, sy + S['L'] - S['shaft_from_end'] + (S['tab_span'] - S['L']) / 2 + TAB_END_MARGIN + margin)
    pts += round_rect(*tab, 3.0)
    pts += round_rect(CAR_X[0] - 3 - margin, CAR_Y[0] - margin, CAR_X[1] + margin, CAR_Y[1] + margin, 3.0)
    pts += round_rect(ARM_TOP_X[0] - margin, ARM_Y[0] - 0.5 - margin, ARM_TOP_X[1] + margin, ARM_Y[1] + margin, 2.0)
    bx0, by0, bx1, by1 = boss_rect()                       # plate and cap flush with the boss at its -x end
    pts += round_rect(bx0 - margin, by0 - margin, bx1 + margin, by1 + margin, 3.0)
    for i in range(3):                                     # every follower's end, all the way through the fan's travel
        for s_ in np.linspace(0, TRAVEL, 13):
            c = rib_mat(i, s_) @ np.array([PEG[i][0], PEG[i][1], 0, 1.0])
            pts += circle_pts((c[0], c[1]), FOLLOWER_D / 2 + 1.2 + margin, 16)
    return poly_face(hull(pts))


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


def clip_x(pts, xmin, xmax):
    """A closed polygon clipped to xmin <= x <= xmax (Sutherland-Hodgman)."""
    def side(P, keep, cut):
        out = []
        for a, b in zip(P, P[1:] + P[:1]):
            ia, ib = keep(a), keep(b)
            if ia:
                out.append(a)
            if ia != ib:
                f = (cut - a[0]) / (b[0] - a[0])
                out.append((cut, a[1] + f * (b[1] - a[1])))
        return out
    P = side(list(pts), lambda p: p[0] >= xmin, xmin)
    return side(P, lambda p: p[0] <= xmax, xmax)


def boss_solid():
    """The 20-deep boss under the fan servo, blended into the plate (Kai's list, 2026-12-10: the block "where the
    motor goes" should follow "the rest of the mounting plate"; README "The head"). A convex hull of three rings: its
    floor, inset BOSS_BEVEL all round (a 45 deg bevel, which also does the old chamfer's job on the outer back edge);
    its own plan at the servo pocket's floor, so the walls round the pocket keep their thickness; and, at the plate's
    back face, the head's outline between the boss's -x end and BOSS_FLARE_X past its +x wall. So it rises out of the
    plate's edge and tapers to its floor instead of standing off the plate as a box."""
    bx0, by0, bx1, by1 = boss_rect()
    f = rounded(head_outline(0.0), 3.0)
    f = f.faces()[0] if hasattr(f, 'faces') else f
    top = clip_x(wire_points(f.outer_wire(), 0.5), bx0 - 1.0, bx1 + BOSS_FLARE_X)
    top = [(x, min(y, by1)) for x, y in top]                # no flare at the +y (tab) end: the green stone passes there
    zp = BLOCK_TOP - (SERVO['tab_z'] + 0.3)                  # the pocket's floor
    b = BOSS_BEVEL
    mid = round_rect(bx0, by0, bx1, by1, 3.0)
    floor = round_rect(bx0 + b, by0 + b, bx1 - b, by1 - b, 1.0)
    assert BLOCK_BOSS + b <= zp + 1e-6, 'the bevel would thin the walls round the servo pocket'
    return hull3([(x, y, BLOCK_BOSS) for x, y in floor] + [(x, y, BLOCK_BOSS + b) for x, y in mid] +
                 [(x, y, BLOCK_THIN) for x, y in top])


def arm_nest():
    """The pocket in the full-depth block's back that the arm's top sits in: open out the -y side (the arm is flush
    with the outline there), its ceiling the old back face (BLOCK_THIN), where the arm's top bears as before. Two
    flat steps, since the arm leans: wide near the back, narrower above z_step, clear of the servo pocket."""
    n = ARM_NEST
    y0 = -40.0
    deep = Box(n['x1'] - n['x0_deep'], n['y1'] - y0, BLOCK_THIN - (BLOCK_BOSS - 1.0), align=None).moved(
        Location((n['x0_deep'], y0, BLOCK_BOSS - 1.0)))
    wide = Box(n['x1'] - n['x0_wide'], n['y1'] - y0, n['z_step'] - (BLOCK_BOSS - 1.0), align=None).moved(
        Location((n['x0_wide'], y0, BLOCK_BOSS - 1.0)))
    r = PINION_RELIEF
    relief = Box(r['x1'] - n['x1'] + 0.01, r['y1'] - y0, n['z_step'] - (BLOCK_BOSS - 1.0), align=None).moved(
        Location((n['x1'] - 0.01, y0, BLOCK_BOSS - 1.0)))
    return deep + wide + relief


def block_part():
    """Oak, 20 thick all over (BLOCK_FULL; before 2026-12-13, 20 at the servo and 6 elsewhere). Two setups: front (top
    face, servo pocket, tab pilots, arm countersinks), back (the bevel, the arm's pocket, the lead slot, the column
    counterbores and countersinks)."""
    out = rounded(head_outline(0.0), 3.0)
    px0, py0, px1, py1 = servo_pocket_rect()
    if BLOCK_FULL:
        b = BOSS_BEVEL                                     # 45 deg round the back edge (a chamfer of 4 fails on the
        f = out if isinstance(out, Face) else out.faces()[0]   # R 3 corners: a tapered extrude, trimmed to the outline)
        inner = offset(f, -b, kind=Kind.ARC)
        inner = inner if isinstance(inner, Face) else inner.faces()[0]
        bevel = extrude(inner.moved(Location((0, 0, BLOCK_BOSS))), b, taper=-45) & \
            extrude(out, b).moved(Location((0, 0, BLOCK_BOSS)))
        body = extrude(out, BLOCK_TOP - BLOCK_BOSS - b).moved(Location((0, 0, BLOCK_BOSS + b))).fuse(bevel).clean()
        body = body - arm_nest()
        for x, y in COLUMNS:
            body = body - Cylinder(COLUMN_CBORE_D / 2, BLOCK_THIN - BLOCK_BOSS + 1.0, align=None).moved(
                Location((x, y, BLOCK_BOSS - 1.0)))
    else:
        body = extrude(out, BLOCK_TOP - BLOCK_THIN).moved(Location((0, 0, BLOCK_THIN)))
        body = body.fuse(boss_solid()).clean()
    pocket_depth = SERVO['tab_z'] + 0.3
    pocket = extrude(poly_face(round_rect(px0, py0, px1, py1, CORNER_R)), pocket_depth + 1).moved(
        Location((0, 0, BLOCK_TOP - pocket_depth)))
    body = body - pocket - block_lead_slot()
    for p in servo_tab_holes(spread_servo_mat()):            # 1.6 pilots, hand-drilled after a T2 spot
        body = body - Cylinder(0.8, 6.0, align=None).moved(Location((p[0], p[1], BLOCK_TOP - 6.0)))
    for x, y in COLUMNS:
        body = body - csk_hole(x, y, BLOCK_THIN, up=True)
    for x, y in ARM_SCREWS:
        body = body - csk_hole(x, y, BLOCK_TOP, up=False)
    c = TAB_END_CHAMFER                                     # the back edge at the +y (tab) end, where the swing passes
    y0 = BOSS_TAB_EDGE_Y                                   # the green stone's cradle closest (README "Checks")
    if not BLOCK_FULL:                                     # the full block's back edge has BOSS_BEVEL all round
        body = body - Solid.make_loft([Wire.make_polygon([Vector(x, y0 - c - 1, BLOCK_THIN - 1), Vector(x, y0 + 3, BLOCK_THIN - 1),
                                                          Vector(x, y0 + 3, BLOCK_THIN + c + 3)], close=True) for x in (-56.0, -28.0)])
    if BLADE_Z[0] + FOL_HEAD_TOP - FOL_HEAD[1] < BLOCK_TOP:  # the leading follower's head dips below the block's top
        body = body - head_relief()
    return body


def block_lead_face_y():
    """W y of the block's end face at the lead's end (the servo tabs' outline, 1.0 past the tab)."""
    S, sy = SERVO, SPREAD_SHAFT[1]
    e = (S['tab_span'] - S['L']) / 2 + 1.0
    return sy - S['shaft_from_end'] - e if SERVO_LEAD_END == 'shaft' else sy + S['L'] - S['shaft_from_end'] + e + TAB_END_MARGIN - 1.0


def block_lead_slot():
    """The fan servo's lead slot: from the back, under the lead's end of the servo pocket, out through that end wall
    (README "Servo lead exits (2026-12-14)")."""
    p, d = servo_lead_point(spread_servo_mat())
    _, py0, _, py1 = servo_pocket_rect()
    if SERVO_LEAD_END == 'far':                              # exactly as cut until 2026-12-14 (the made parts)
        return slot2d((SPREAD_SHAFT[0], py1 - 1.0), (SPREAD_SHAFT[0], py1 + 4.5), 2.0, BLOCK_BOSS - 1.0,
                      BLOCK_THIN - BLOCK_BOSS + 1.0)
    sg = 1.0 if d[1] > 0 else -1.0
    y_in = (py1 if sg > 0 else py0) - sg * 1.0              # 1.0 back under the servo's end
    y_out = block_lead_face_y() + sg * (LEAD_SLOT['w'] / 2 + LEAD_SLOT['past'])
    z_top = p[2] + LEAD_SLOT['above']
    return slot2d((p[0], y_in), (p[0], y_out), LEAD_SLOT['w'] / 2, BLOCK_BOSS - 1.0, z_top - (BLOCK_BOSS - 1.0))


def spread_lead_stub():
    """W. The fan servo's lead as fitted (README "Servo lead exits (2026-12-14)"): the 7 boot straight out of the slot
    (1.3 past the -y face), the lead folded up toward the front at the boot's tip (LEAD_HOOK) and taped flat on the -y
    face up to 5 under the front, then outboard along the face to 2.5 past the block's -x end, where its loose loop to
    the crown starts. Never down toward the back: at the out pose the base frame's edge is 2 under the exit and 3.45
    past the face."""
    p, _ = servo_lead_point(spread_servo_mat())
    if SERVO_LEAD_END != 'shaft':
        return servo_lead_stub(spread_servo_mat(), abs(block_lead_face_y() - p[1]) + 2.0)
    (rl, rw, rh), (lw, lt) = SERVO_LEAD['relief'], SERVO_LEAD['cable']
    x, y, zc, yf = p[0], p[1], p[2], block_lead_face_y()
    top = BLOCK_TOP - 5.0
    return (abox(x - rw / 2, x + rw / 2, y, y - rl, zc - rh / 2, zc + rh / 2)                       # the boot
            + abox(x - lw / 2, x + lw / 2, y - rl + 0.01, y - rl - LEAD_HOOK, zc - lt / 2, zc + rh / 2 + lt)  # fold
            + abox(x - lw / 2, x + lw / 2, yf - 0.01, yf - lt, zc + rh / 2 - 0.01, top)              # up the face
            + abox(-50.6 - 2.5, x + lw / 2, yf - 0.01, yf - lt, top - lw, top))                      # outboard


def cap_oak_part():
    """The oak front cap it was (7 thick, hex nut pockets): the fallback, same outline and underside height."""
    out = rounded(head_outline(0.0), 3.0)
    body = extrude(out, CAP_OAK_T).moved(Location((0, 0, CAP_Z)))
    try:
        top = [e for e in body.edges() if abs(e.center().Z - (CAP_Z + CAP_OAK_T)) < 1e-4]
        body = body.chamfer(CAP_CHAMFER, None, top)
    except Exception:
        pass
    for x, y in COLUMNS:
        body = body - Cylinder(1.7, CAP_OAK_T - 1.5, align=None).moved(Location((x, y, CAP_Z)))
        body = body - hex_pocket((x, y), CAP_Z - 1, NUT_T + 1)
    return body


def cap_part():
    """The front cap, 5 mm 6061 (Kai, 2026-12-11): the oak cap's outline, 1.0 chamfer round the top edge. Underside
    (setup 1, face down on the bed is the top): a square DIN 562 nut pocket and a blind 3.4 hole on each column, and a
    2.0 lightening pocket 3.0 in from the edge, round the columns' bosses. Top (setup 2): the chamfer, the feather
    (optional, T2) and the outline. Nothing shows on the top (README "Front cap")."""
    out = rounded(head_outline(0.0), 3.0)
    body = extrude(out, CAP_T).moved(Location((0, 0, CAP_Z)))
    top = [e for e in body.edges() if abs(e.center().Z - (CAP_Z + CAP_T)) < 1e-4]
    body = body.chamfer(CAP_CHAMFER, None, top)
    L = CAP_LIGHTEN
    inner = offset(out, -L['wall'], kind=Kind.ARC)
    inner = inner if isinstance(inner, Face) else inner.faces()[0]
    pocket = extrude(inner, L['depth'] + 0.01).moved(Location((0, 0, CAP_Z - 0.01)))
    for x, y in COLUMNS:
        pocket = pocket - Cylinder(L['boss_r'], 10, align=None).moved(Location((x, y, CAP_Z - 5)))
    body = body - pocket
    a, t = CAP_NUT_POCKET, SQ_NUT['t'] + 0.1
    for x, y in COLUMNS:
        body = body - Cylinder(1.7, 3.0, align=None).moved(Location((x, y, CAP_Z - 0.01)))
        body = body - extrude(poly_face(round_rect(x - a / 2, y - a / 2, x + a / 2, y + a / 2, CORNER_R)),
                              t + 0.01).moved(Location((0, 0, CAP_Z - 0.01)))
    return body


def column_hardware():
    """Each column: M3 x 30 countersunk up from the block's back, a nut in the cap. Pivot column: spacer, brass bearing
    tube for each blade, spacer, ..., a top spacer up to the cap. Rear column: one spacer from block to cap."""
    hw = {}
    screws, spacers, bearings, nuts = [], [], [], []
    for x, y in COLUMNS:
        screws.append(csk_screw(x, y, BLOCK_THIN, 30.0, up=True))
        nuts.append(square_nut(x, y, CAP_Z, 0.0))      # DIN 562 in the aluminium cap's pocket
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
    """Servo tab screws (M2 x 8 into the oak) and the turntable arm's M3s."""
    out = []
    for p in servo_tab_holes(spread_servo_mat()):
        out.append(Cylinder(1.0, 8.0, align=None).moved(Location((p[0], p[1], BLOCK_TOP - 5.5))) +
                   Cylinder(1.9, 2.0, align=None).moved(Location((p[0], p[1], BLOCK_TOP + SERVO['tab_t']))))
    for x, y in ARM_SCREWS:
        out.append(csk_screw(x, y, BLOCK_TOP, 10.0, up=False))
    return Compound(out)


# ---------------------------------------------------------------------------------------------------------------
# Her turntable: sector (the half gear, 23T-equivalent since 2026-12-11, with the turntable arm up to the block), leaf,
# the swing pinion (25T since 2026-12-11)
# ---------------------------------------------------------------------------------------------------------------
def arm_profile():
    """The turntable arm's outline in W (x, z): the hull of a circle round the axis and its top under the block."""
    ax, az = TURNTABLE
    x0, x1 = ARM_TOP_X
    zt1 = block_back_z(x0, x1)
    zt0 = zt1 - ARM_TOP_H
    return hull(circle_pts((ax, az), ARM_ROOT_R, 64) + [(x0, zt0), (x1, zt0), (x1, zt1), (x0, zt1)])


ARM_BOSS_GAP = 0.5          # the arm keeps this off the fan servo's boss (its flared +x wall and its floor bevel)


def arm_clip():
    """Where the arm may be, W (x, z): right of the boss's +x wall plus ARM_BOSS_GAP, down to the boss's floor; below
    that anywhere. Needed since the axis moved out (2026-12-11): the hull from the axis to the arm's top would otherwise
    run 4 into the boss's wall (README "Spinning the other way")."""
    px0, py0, px1, py1 = servo_pocket_rect()
    wall = px1 + BOSS_SIDES                                # the boss's +x wall at the pocket's floor (z -18)
    g = ARM_BOSS_GAP
    zf, zp = BLOCK_BOSS, BLOCK_BOSS + BOSS_BEVEL           # floor -22, bevel top -18
    lean = BOSS_FLARE_X / (BLOCK_THIN - zp)                # out 1.2 from z -18 to the plate's back face (-8)
    top = 5.0
    return [(-120.0, -120.0), (120.0, -120.0), (120.0, top), (wall + g + lean * (top - zp), top),
            (wall + g, zp), (wall - BOSS_BEVEL + g, zf), (wall - BOSS_BEVEL + g, zf - 0.5), (-120.0, zf - 0.5)]


def xz_prism(pts, y0, y1):
    """A prism along W +y from y0 to y1 through the outline pts (W x, z)."""
    f = make_face(Polyline(*[(x, y0, z) for x, z in pts], close=True))
    return extrude(f, amount=y1 - y0, dir=(0, 1, 0))


def sector_part():
    """Her half gear (teeth and hub as she drew them) and the turntable arm, one flat printed part: the arm runs
    straight from her hub to the oak block in the gear's own plane, 12.5 thick, widening to a 20 x 6 top with two M3
    inserts. Hub bored M3; the turntable screw's insert is in the arm's top face (README "The head")."""
    sec = swing_sector_local().moved(loc(sector_mat()))
    ax, az = TURNTABLE
    body = sec + (xz_prism(arm_profile(), ARM_Y[0], ARM_Y[1]) & xz_prism(arm_clip(), ARM_Y[0] - 1, ARM_Y[1] + 1))
    body = body - Cylinder(1.7, 40, align=None).moved(loc(sector_mat() @ mat_rz(0, tz=-20)))       # M3 clear
    body = body - Solid.make_cylinder(ARM_INSERT[0] / 2, ARM_INSERT[1] + 0.01,
                                      Plane(origin=(ax, ARM_Y[1] + 0.01, az), z_dir=(0, -1, 0)))     # M3 insert
    zt = block_back_z(*ARM_TOP_X)
    for x, y in ARM_SCREWS:
        body = body - Cylinder(2.0, 6.0, align=None).moved(Location((x, y, zt - 6.0)))           # M3 insert 4.0 x 6
    return body


def leaf_part():
    lf = her_parts()['leaf'] - Cylinder(SLEEVE_BORE / 2, 40, align=None).moved(Location((0, 0, -20)))
    return lf - Cylinder(SERVO['bump_d'] / 2 + 0.3, 40, align=None).moved(Location((HB_PINION_X, 0, -20)))


def turntable_hardware():
    def along(r, z0, z1):
        return Cylinder(r, z1 - z0, align=None).moved(Location((0, 0, z0)))
    # sector-local z (= her Y): leaf -5.0..-1.4, hub -1.0..7.0, the arm's top 11.5. The sleeve is clamped between the
    # hub and a washer under the leaf, 4.1 long, so the turntable has 0.5 of axial play (her 0.4 under the hub, plus
    # 0.1). The screw reaches the insert in the arm's top face: 3.9 into its 5.0
    hw = {'turntable_screw': along(1.5, -5.6, 10.4) + along(2.75, -8.6, -5.6),      # M3 x 16 socket head
          'turntable_sleeve': along(2.0, -5.1, -1.0) - along(1.55, -20, 20),
          'turntable_washer': along(3.5, -5.6, -5.1) - along(1.6, -20, 20)}
    return {k: v.moved(loc(sector_mat())) for k, v in hw.items()}


# ---------------------------------------------------------------------------------------------------------------
# Base frame (Kai, 2026-12-09, in Fusion: "that bracket's just not going to work ... it needs like a 3D printed
# frame, and that thin tube is not gonna hold the whole thing"). A printed block between the swing servo's tabs and
# her leaf, a fin from it straight up the one free channel to the mount under the right hub cover, oak below and on the
# fin's outer face (README "Base frame").
# ---------------------------------------------------------------------------------------------------------------
# The mount and the base (Kai, 2026-12-10: a "stronger" metal mount; then, the same day, his wing list: the base frame
# "machined out of metal" and "make sure that it mounts strongly enough to the rest of it"; README "Base frame").
# One piece of 10 mm 6061 from the eye back plate's ear down to the base: its 2.0 web is the old side plate, clamped
# by the ear's bolts; below the web it is solid, the rail block and then the hanger (the old printed fin), straight
# down to the base plate. No dovetail, no lock, nothing tapped. The base plate (the old printed block under the leaf)
# is 7.0 6061; two M3 socket heads come up through it into nuts in the hanger's T-slot windows.
SIDE_T = 2.0                                    # the web
SIDE_Y = (104.65, 106.65)                       # crown y: right behind the 2.0 eye back plate's ear (on the saddle's land)
SIDE_X = (31.2, 47.3)                           # inboard of the hub cover's deep part (from x 48 it reaches back to y 100.9)
SIDE_Z = (-24.5, -0.8)                          # under the ear, out through the saddle's bottom (-11.7); -24.5 is where
                                                # the rail block used to end and the hanger now starts
SIDE_R = 2.0                                    # its outer corners
EAR_BOLTS = ((36.5, -5.5), (43.5, -5.5))        # crown (x, z): the ear's M3 x 12 (inner, under the cover), M3 x 16 (outer)
MOUNT_STOCK = 10.0                              # the 6061 plate
MOUNT_Y = (SIDE_Y[0], SIDE_Y[0] + MOUNT_STOCK)  # 104.65..114.65: rear face (the stock's own) on the bed
LEAF_SCREWS = ((-5.5, 5.0), (-5.5, -5.0), (-12.0, 0.0))   # leaf local: M3 countersunk down through the leaf and the
                                                # base plate into 2.5 pilots in the oak servo cap's ramp
LEAF_SCREW_LEN = 20.0                           # M3 x 20 countersunk: 7 into the oak
FRAME_BLOCK = dict(x=(-37.5, 9.0), y=(-23.0, 12.0), z=(-12.0, -5.05))   # leaf local; z: the servo tabs' top to the leaf
PAD = dict(x=SIDE_X, y=(SIDE_Y[1], MOUNT_Y[1]), bottom=SIDE_Z[0])   # the rail block, in front of the web
PAD_TOP_MAX = -14.0                             # the rail block's top stops here inboard, where the cover rises toward
                                                # the eye's flat back plate and saddle (0.5 from them otherwise)
# The hanger: the mount's (x, z) profile carried on down to the base plate's top face. The plate's top is tilted 16 deg
# about crown y, so the hanger's foot is a straight line in (x, z) and it bears flat on the plate over its whole 10.
HANGER_TOP = ((SIDE_X[0], SIDE_Z[0]), (SIDE_X[1], SIDE_Z[0]))   # where it leaves the rail block (inner, outer)
HANGER_FOOT_X = (31.7 + WING_OUT + HANGER_TRIM, 50.0 + WING_OUT)   # crown x of its foot's ends on the plate's top
HANGER_INNER = tuple((x + WING_OUT + HANGER_TRIM, z) for x, z in ((36.0, -29.0), (33.9, -34.5), (31.7, -41.5)))   # its inner face, top down: out of the eye's line
                                                # wherever the nut windows leave 2.0 of wall (README "Base frame")
KNEE_R = 5.0                                    # the inner face's inside knee at HANGER_INNER[0] (1.65 before the overnight list)
BLEND = dict(outer_knee=8.0, top=3.0, flare=12.0, tip=0.8)   # Kai, 2026-12-11: "the transition looks a little bit smoother"
                                                # between the hanger and the base plate (README "Kai's overnight list"): the
                                                # outer face rounds off its jog (outer_knee, top) and flares into the plate's
                                                # top (flare: the fillet's radius; tip: the flare's end stands this thick)
FOOT_TONGUE = (31.7 + WING_OUT + HANGER_TRIM, 41.6 + WING_OUT)                      # crown x along the foot: the tongue under the hanger is the SEAT. It sits
FOOT_TONGUE_DEPTH = 0.90                        # 0.90 into a 0.90 pocket in the base plate's top and bears on its floor;
FOOT_STANDOFF = 0.05                            # the rest of the foot stands 0.05 clear. Its two pads (either side of the
                                                # neck) straddle the bolts. The tongue's y faces (the stock's own) register
                                                # the plate in y and yaw (README "Base frame", the joint)
FOOT_POCKET = dict(depth=0.90, clear=0.05, end=2.9)   # width = the hanger's 10 + 2 clear: in the CAM, cut the mount
                                                # first, measure it, pocket = measured + 0.10. The inner end runs out
                                                # through the plate's edge. The outer end runs 2.9 past the tongue, so its
                                                # R 1.65 corners clear the tongue's corner arc; on the right plate it breaks
                                                # into a corner of the servo window (no sliver left between them)
HANGER_OUTER_KNEE = (50.0 + WING_OUT, -30.0)               # its outer face: in from the mount's edge to x 50, then straight down
HANGER_BOLT_X = 38.1 + WING_OUT                            # crown x where the T-slot's axis meets the plate's top: 1.6 of metal
                                                # between the windows' inner reliefs and the hanger's inner face
HANGER_BOLT_Y = (106.65, 112.65)                # the two bolts along y in the one T-slot, 6.0 apart about the 10's middle:
                                                # the M3 socket heads (5.5) clear by 0.5, nut A clears bolt B (audit, 2026-12-10)
TSLOT = dict(neck=3.6, win_w=7.0, win_h=4.0, floors=(3.0, 9.4), corner_r=1.65)
# along the plate's normal from its top (the joint recheck, 2026-12-10; README "Base frame", the joint). Every inside
# corner is drawn as the R 1.65 fillet T1 leaves (no reliefs: T1 can't reach them). The nut is a SQUARE M3 nut (DIN 562,
# 5.5 x 1.8): in a 7.0 window it seats on the two floor fillets (SQ_NUT, seated height found in square_nut_seat), its
# 7.78 diagonal can't turn in 7.0, and it slides in under the roof fillets. Neck 3.6: room for T1's chips.
SQ_NUT = dict(a=5.5, t=1.8, chamfer=0.2)        # DIN 562 M3; the bearing face's edges taken as 0.2 x 45 deg
HANGER_SCREWS = (14.0, 20.0)                    # M3 socket heads, up from under the plate: into window A, window B

HUB_MESH = os.path.normpath(os.path.join(HERE, '..', 'master', 'ref', 'built_eye_back.mesh.json'))
PAD_GAP = 0.3                                   # the rail block's top stays this far under the hub cover; the master's
                                                # check found v2's pad 3.5 mm3 into it
_HUB = {}


def hub_underside(side='R', step=0.25):
    """(xs, zs): along |x|, the lowest point of the hub cover's underside over the mount's whole y range, from the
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
    y0, y1 = MOUNT_Y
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


def leaf_crown():
    """Leaf-local -> crown (right wing). The base plate, the servo, the oak cap and the hanger bolts are built in it."""
    return T_base() @ leaf_mat()


def plate_top_z(x):
    """Crown z of the base plate's top face at crown x. The plate is tilted only about crown y, so this holds at
    every y."""
    M = leaf_crown()
    n = M[:3, 2]
    d = float(n @ (M @ np.array([0.0, 0.0, FRAME_BLOCK['z'][1], 1.0]))[:3])
    return (d - n[0] * x) / n[2]


def plate_normal_xz():
    n = leaf_crown()[:3, 2]
    return np.array([n[0], n[2]]) / math.hypot(n[0], n[2])


def crown_to_local(p):
    return (np.linalg.inv(leaf_crown()) @ np.array([*p, 1.0]))[:3]


def hanger_bolt_points():
    """Crown points where the two bolts' axes meet the plate's top."""
    return [(HANGER_BOLT_X, y, plate_top_z(HANGER_BOLT_X)) for y in HANGER_BOLT_Y]


def hanger_outline_pts():
    """The hanger in crown (x, z), from the rail block's inner corner down the inner face, along the foot and up the
    outer face to the rail block's outer corner."""
    (xi, zi), (xo, zo) = HANGER_TOP
    fi, fo = HANGER_FOOT_X
    inner = list(HANGER_INNER)
    inner = _round_corner((xi, zi), inner[0], inner[1], KNEE_R) + inner[1:]   # the 112 deg inside knee, as T1 cuts it
    n = plate_normal_xz()
    off = lambda x, d: (x + n[0] * d, plate_top_z(x) + n[1] * d)     # on the plate-top line at x, moved d along its normal
    ta, tb = FOOT_TONGUE
    assert abs(ta - fi) < 1e-6, 'the tongue starts at the foot inner end: the inner face runs straight down into it'
    s0 = FOOT_STANDOFF
    # the tongue (its bottom on the pocket floor), then its outboard side up to the standing-off foot. The step is
    # shallower than T1's radius, so the cutter, running along the foot's underside, leaves an arc from the tongue's
    # bottom corner up to the underside: a circle of T1's radius tangent to the underside through that corner
    r, d = 1.5875, FOOT_TONGUE_DEPTH
    t = np.array([n[1], -n[0]])
    tc = math.sqrt(r * r - (r - s0 - d) ** 2)
    c0 = np.array(off(tb, 0.0))
    cen = c0 + t * tc + n * (s0 - r)
    corner = c0 - n * d
    a0 = math.atan2(*(corner - cen)[::-1])
    a1 = math.atan2(*(c0 + t * tc + n * s0 - cen)[::-1])
    da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    arc = [tuple(cen + r * np.array([math.cos(a0 + da * k / 10), math.sin(a0 + da * k / 10)])) for k in range(11)]
    foot = [off(ta, -d)] + arc
    return [(xi, zi)] + inner + foot + outer_blend()


def outer_blend():
    """The hanger's outer side, from the foot's underside up to the rail block's outer corner (crown x, z): the flare
    into the plate's top (a fillet of BLEND['flare'] between the outer face and the plate, ended where it stands
    BLEND['tip'] above the foot's underside), the outer face, its jog to the rail block rounded (BLEND['outer_knee'],
    convex) and the inside corner where it meets the rail block's side (BLEND['top'])."""
    fo = HANGER_FOOT_X[1]
    n = plate_normal_xz()
    t = np.array([n[1], -n[0]])                            # along the plate's top, outboard
    s0, R, tip = FOOT_STANDOFF, BLEND['flare'], BLEND['tip']
    base = lambda x: np.array([x, plate_top_z(x)]) + n * s0   # the foot's underside line
    # the fillet's centre: R out from the face x = fo and R up from the underside line
    p0 = base(fo)
    # solve c = (fo + R, z) with distance R from the line through p0 along t (on the n side)
    zc = p0[1] + (R - (fo + R - p0[0]) * n[0]) / n[1]
    c = np.array([fo + R, zc])
    a_face = math.pi                                       # the tangent point on the face, seen from c
    foot_pt = c - n * R                                    # the tangent point on the underside line
    a_foot = math.atan2(*(foot_pt - c)[::-1])
    if a_foot < a_face:
        a_foot += 2 * math.pi                              # round the bottom, not over the top
    # stop where the arc stands `tip` above the underside: distance (q - p0) . n = tip
    ks = np.linspace(0, 1, 200)
    arc = [c + R * np.array([math.cos(a_face + (a_foot - a_face) * k), math.sin(a_face + (a_foot - a_face) * k)]) for k in ks]
    arc = [q for q in arc if (q - p0) @ n >= tip - 1e-9]
    end = arc[-1]
    flare = [tuple(end - n * ((end - p0) @ n))] + [tuple(q) for q in arc[::-1][:-1][::8]] + [(fo, c[1])]
    (xo, zo) = HANGER_TOP[1]
    knee = HANGER_OUTER_KNEE
    up = _round_corner((fo, c[1]), knee, (xo, zo), BLEND['outer_knee'])
    top = _round_corner(up[-1], (xo, zo), (xo, zo + 10.0), BLEND['top'])
    return flare + up + top


def hanger_flare_x():
    """Crown x of the flare's outer end on the plate's top."""
    return outer_blend()[0][0]


def _round_corner(a, b, c, r, n=8):
    """The corner b of the polyline a-b-c replaced by an arc of radius r tangent to both edges."""
    a, b, c = map(np.array, (a, b, c))
    u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
    th = math.acos(float(np.clip(u @ v, -1, 1)))
    t = r / math.tan(th / 2)
    p0, p1 = b + u * t, b + v * t
    bis = (u + v) / np.linalg.norm(u + v)
    cen = b + bis * r / math.sin(th / 2)
    a0, a1 = math.atan2(*(p0 - cen)[::-1]), math.atan2(*(p1 - cen)[::-1])
    da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    return [tuple(cen + r * np.array([math.cos(a0 + da * k / n), math.sin(a0 + da * k / n)])) for k in range(n + 1)]


def tslot_faces():
    """The T-slot through the hanger's 10, as faces in (x, z): the neck from the foot up past window B, and the two
    nut windows, every inside corner the R 1.65 fillet T1 leaves (the floor's two fillets are the square nut's seat).
    Through the stock's thickness, so it is part of the one-setup outline."""
    n = plate_normal_xz()
    t = np.array([n[1], -n[0]])
    o = np.array([HANGER_BOLT_X, plate_top_z(HANGER_BOLT_X)])
    P = lambda u, v: tuple(o + u * t + v * n)             # u across the slot, v up its axis from the plate's top
    T = TSLOT
    top = T['floors'][1] + T['win_h'] + 2.0                # past window B's roof: room for the M3 x 20's tip
    w, h, r = T['win_w'] / 2, T['win_h'], T['corner_r']
    faces = [poly_face(stadium_pts(P(0.0, -2.0), P(0.0, top - T['neck'] / 2), T['neck'] / 2))]   # round end: T1 cuts it
    for f0 in T['floors']:
        pts = []
        for cx, cy, a0 in ((w - r, h - r, 0), (-w + r, h - r, 90), (-w + r, r, 180), (w - r, r, 270)):
            for k in range(25):                         # fine arcs: the floor's two are the nut's seat
                a_ = math.radians(a0 + 90 * k / 24)
                pts.append((cx + r * math.cos(a_), cy + r * math.sin(a_)))
        faces.append(poly_face([P(u, f0 + v) for u, v in pts]))
    return faces


def square_nut_seat():
    """How high a square nut (SQ_NUT) sits above a window's floor line, resting on the two floor fillets, and the angle
    of the contact from the floor (2D, in the window's own (u, v))."""
    w, r = TSLOT['win_w'] / 2, TSLOT['corner_r']
    a, c = SQ_NUT['a'] / 2, SQ_NUT['chamfer']
    cu, cv = w - r, r                                       # the fillet's centre
    # the nut's bottom outline (right half): flat to a - c, then the chamfer up to (a, c), then the side
    pts = [(u, 0.0) for u in np.linspace(0, a - c, 60)] + [(a - c + k * c / 30, k * c / 30) for k in range(31)] + \
          [(a, c + k * 0.05) for k in range(40)]
    def inside_metal(u, v):                                 # the fillet's material: in the corner square, outside the arc
        return u > cu and v < cv and math.hypot(u - cu, v - cv) > r
    lo, hi = 0.0, 2.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if any(inside_metal(u, v + mid) for u, v in pts):
            lo = mid
        else:
            hi = mid
    v0 = hi
    touch = min(pts, key=lambda p: abs(math.hypot(p[0] - cu, p[1] + v0 - cv) - r))
    ang = math.degrees(math.atan2(touch[0] - cu, cv - (touch[1] + v0)))
    return dict(height=round(v0, 3), contact=(round(touch[0], 3), round(touch[1] + v0, 3)), angle_deg=round(ang, 1))


def square_nut(x, y, z0, turn):
    """A square M3 nut (SQ_NUT), leaf-local, bottom face at z0, its flats turned square to the window's walls."""
    a, t, c = SQ_NUT['a'], SQ_NUT['t'], SQ_NUT['chamfer']
    prof = [(-a / 2 + c, 0), (a / 2 - c, 0), (a / 2, c), (a / 2, t), (-a / 2, t), (-a / 2, c)]
    body = xz_prism(prof, -a / 2, a / 2).moved(Location((0, 0, 0)))
    body = body - Cylinder(1.5, t + 2, align=None).moved(Location((0, 0, -1)))
    return body.rotate(Axis((0, 0, 0), (0, 0, 1)), turn).moved(Location((x, y, z0)))


def mount_outline_xz(top='web', side='R'):
    """The mount's (x, z) outline: the web's (top='web', up to SIDE_Z[1]) or the rail block's (top='block', PAD_GAP
    under the hub cover), both carried on down by the hanger to the base plate, with the T-slot."""
    x0, x1 = SIDE_X
    xs, zs = hub_underside(side)
    if top == 'web':
        up = [(x1, SIDE_Z[1]), (x0, SIDE_Z[1])]
    else:
        zf = lambda x: min(float(np.interp(x, xs, zs)) - PAD_GAP, PAD_TOP_MAX)
        up = [(x1, zf(x1))] + [(x, zf(x)) for x in xs if x0 + 0.05 < x < x1 - 0.05][::-1] + [(x0, zf(x0))]
    f = poly_face(hanger_outline_pts() + up)
    for g in tslot_faces():
        f = f - g
    return f.faces()[0] if hasattr(f, 'faces') else f


def _xz_to_crown(shape, y_front):
    """A sketch in (x, z) extruded along +Z -> crown: x = X, z = Y, y = y_front - Z."""
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2] = (1, 0, 0), (0, 0, 1), (0, -1, 0)
    T[1, 3] = y_front
    return shape.moved(loc(T))


_MOUNT = {}


def mount_part(side='R'):
    """The mount as (web, rail block and hanger) in crown coordinates, two solids so the checks keep the web's own
    exemptions; it is made as one piece (mount). The web: R 2 outer corners and the ear's two holes."""
    if side in _MOUNT:
        return _MOUNT[side]
    web = _xz_to_crown(extrude(mount_outline_xz('web', side), SIDE_T), MOUNT_Y[0] + SIDE_T)
    blk = _xz_to_crown(extrude(mount_outline_xz('block', side), MOUNT_STOCK - SIDE_T), MOUNT_Y[1])

    def corners(sh, pts):
        e = [e for e in sh.edges() if abs(e.tangent_at(0.5).Y) > 0.99 and
             any(abs(e.center().X - x) < 0.05 and abs(e.center().Z - z) < 0.05 for x, z in pts)]
        return sh.fillet(SIDE_R, e) if e else sh
    web = corners(web, [(SIDE_X[0], SIDE_Z[1]), (SIDE_X[1], SIDE_Z[1])])
    for x, z in EAR_BOLTS:
        web = web - Solid.make_cylinder(1.7, SIDE_T + 2, Plane(origin=(x, SIDE_Y[0] - 1, z), z_dir=(0, 1, 0)))
    if side == 'L':
        web, blk = web.mirror(Plane.YZ), blk.mirror(Plane.YZ)
    _MOUNT[side] = (web, blk)
    return web, blk


def mount(side='R'):
    """The mount as made: one solid, crown coordinates."""
    web, blk = mount_part(side)
    return web.fuse(blk).clean()


def mount_flat(side='R'):
    """The mount as cut: front face up, rear face (the stock's own) on the bed at z 0."""
    p = mount(side).rotate(Axis.X, 90)
    bb = p.bounding_box()
    return p.moved(Location((-bb.min.X, -bb.min.Y, -bb.min.Z)))


def side_plate(side='R'):
    """The mount's 2.0 web (the old side plate) and the hanger's back 2, for the checks."""
    return mount_part(side)[0]


def pad_plate(side='R'):
    """The mount's rail block and the hanger's front 8, for the checks."""
    return mount_part(side)[1]


# The base plate (Kai's list, 2026-12-10: "machined out of metal"): 6061, faced from the 10 mm stock to the old block's
# 6.95, one setup from its top. Leaf-local, z FRAME_BLOCK['z'].
LEFT_OFFSET = (0.0, 21.0, 0.0)


def hanger_footprint_local(shift=(0.0, 0.0), grow=1.2):
    """The hanger's foot on the plate's top, in leaf-local (x, y), grown by `grow` (front, back and the flare's end),
    moved by `shift` (local). At the inner end the plate's top edge is flush with the hanger's inner face, so the face
    runs on into the plate's end with no ledge (Kai, 2026-12-11, the smoother transition)."""
    pts = []
    for x in (HANGER_FOOT_X[0] + grow, hanger_flare_x()):
        for y in MOUNT_Y:
            q = crown_to_local((x, y, plate_top_z(x)))
            pts += circle_pts((q[0] + shift[0], q[1] + shift[1]), grow, 16)
    return pts


def left_shift_local():
    """Where the left wing's hanger sits in its own base plate's frame, against the right's: the left plate is the
    right's mirror moved LEFT_OFFSET forward, its hanger the right's mirror where it is, so 21 behind in the plate."""
    d = np.linalg.inv(leaf_crown())[:3, :3] @ -np.array(LEFT_OFFSET)
    return float(d[0]), float(d[1])


def base_plate_outline(left=False):
    x0, x1 = FRAME_BLOCK['x']
    y0, y1 = FRAME_BLOCK['y']
    core = round_rect(x0, y0, -15.0, y1, 3.0) + round_rect(-15.0, -10.0, x1, 10.0, 3.0)
    if not left:
        return poly_face(hull(core + hanger_footprint_local()))
    # the left: a tongue from the plate's back corner 21 back to its hanger
    corner = round_rect(x0 - 9.0, y0, x0 + 14.0, y0 + 8.0, 3.0)
    tongue = poly_face(hull(corner + hanger_footprint_local(left_shift_local())))
    f = poly_face(hull(core)).fuse(tongue).clean()
    f = f.faces()[0] if hasattr(f, 'faces') else f
    return rounded(f, CORNER_R)


def foot_pocket_face(left=False):
    """The register pocket in the base plate's top, leaf-local (x, y): the tongue's footprint, FOOT_POCKET['clear']
    wider each side in crown y (the hanger's own y faces register on its walls), FOOT_POCKET['end'] longer at each
    end, the ends' corners R 1.65 for T1."""
    s = left_shift_local() if left else (0.0, 0.0)
    ta, tb = FOOT_TONGUE
    e, c = FOOT_POCKET['end'], FOOT_POCKET['clear']
    pts = []
    for x, y in ((ta - 8.0, MOUNT_Y[0] - c), (tb + e, MOUNT_Y[0] - c), (tb + e, MOUNT_Y[1] + c), (ta - 8.0, MOUNT_Y[1] + c)):
        q = crown_to_local((x, y, plate_top_z(x)))
        pts.append((q[0] + s[0], q[1] + s[1]))
    f = poly_face(pts)
    f = f.faces()[0] if hasattr(f, 'faces') else f
    o = offset(offset(f, -CORNER_R, kind=Kind.ARC), CORNER_R, kind=Kind.ARC)
    return o if isinstance(o, Face) else o.faces()[0]


def base_plate_bolts_local(left=False):
    s = left_shift_local() if left else (0.0, 0.0)
    return [(q[0] + s[0], q[1] + s[1]) for q in (crown_to_local(p) for p in hanger_bolt_points())]


def base_plate_local(left=False):
    """The base plate in leaf-local coordinates (the left's in the right's frame; to_left places it). Every hole is
    through and every feature is cut from its top: the turntable screw's head, the servo's window (its body rises into
    the plate), the leaf's three screws, the servo tabs' two M2 with their heads' counterbores, the hanger's two
    bolts."""
    z0, z1 = FRAME_BLOCK['z']
    f = base_plate_outline(left)
    body = extrude(f, z1 - z0).moved(Location((0, 0, z0)))
    h = Cylinder(4.25, 30, align=None).moved(Location((0, 0, -20)))
    for x, y in LEAF_SCREWS:
        h = h + Cylinder(1.7, 30, align=None).moved(Location((x, y, -20)))
    for p in tab_screws_local():
        h = h + Cylinder(1.1, 20, align=None).moved(Location((p[0], p[1], z1 - 20))) + \
            Cylinder(2.1, 2.2, align=None).moved(Location((p[0], p[1], z1 - 2.2)))
    sx0, sy0, _, sx1, sy1, _ = servo_box_local()
    g = 0.75                                               # R 1.65 corners still clear the servo's square ones
    h = h + extrude(poly_face(round_rect(sx0 - g, sy0 - g, sx1 + g, sy1 + g, CORNER_R)), 30).moved(Location((0, 0, -20)))
    for x, y in base_plate_bolts_local(left):
        h = h + Cylinder(1.7, 30, align=None).moved(Location((x, y, -20)))
    d = FOOT_POCKET['depth']
    h = h + extrude(foot_pocket_face(left), d + 1.0).moved(Location((0, 0, z1 - d)))
    return body - h


def base_frame_part():
    """The right wing's base plate in crown coordinates (the part keeps the old name, base_frame)."""
    return base_plate_local().moved(loc(leaf_crown()))


def base_frame_left():
    return to_left(base_plate_local(left=True).moved(loc(leaf_crown())))


def hanger_bolts_local(left=False):
    """The two M3 socket heads up from under the plate and their nuts in the hanger's windows (leaf-local: the bolts
    run along the plate's normal, local z)."""
    z0, z1 = FRAME_BLOCK['z']
    n = plate_normal_xz()                                  # the windows run across the slope; turn the nuts square
    w = np.linalg.inv(leaf_crown())[:3, :3] @ np.array([n[1], 0.0, -n[0]])
    nut_turn = math.degrees(math.atan2(w[1], w[0]))
    out = {}
    for tag, (x, y), L, f0 in zip('ab', base_plate_bolts_local(left), HANGER_SCREWS, TSLOT['floors']):
        out['hanger_bolt_' + tag] = Cylinder(2.75, 3.0, align=None).moved(Location((x, y, z0 - 3.0))) + \
            Cylinder(1.5, L, align=None).moved(Location((x, y, z0)))
        out['hanger_nut_' + tag] = square_nut(x, y, z1 + f0 + square_nut_seat()['height'] + 0.002, nut_turn)   # 0.002: the drawn arcs' chords
    return out


HANGER_PARTS = ('hanger_bolt_a', 'hanger_nut_a', 'hanger_bolt_b', 'hanger_nut_b')


def hanger_bolts():
    """The joint's two bolts and two nuts, crown (right), as separate solids (the checks pair them)."""
    return {k: v.moved(loc(leaf_crown())) for k, v in hanger_bolts_local().items()}


def hanger_bolts_left():
    return {k: to_left(v.moved(loc(leaf_crown()))) for k, v in hanger_bolts_local(left=True).items()}


def grow_box_local(M, d):
    """The servo's body, bump and spline as boxes grown by d, placed by M."""
    S = SERVO
    b = Box(S['L'] + 2 * d, S['W'] + 2 * d, S['H'] + d + 0.01, align=None).moved(Location((-d, -d, -d)))
    b = b + Cylinder(S['bump_d'] / 2 + d, S['bump_h'] + S['spline_h'] + 5, align=None).moved(
        Location((S['shaft_from_end'], S['W'] / 2, S['H'] - 0.01)))
    return b.moved(loc(M))


def leaf_screws():
    """M3 x LEAF_SCREW_LEN countersunk, heads 0.4 down in the leaf's countersinks, through the base plate into the oak
    servo cap (W)."""
    return Compound([csk_screw(x, y, -1.8, LEAF_SCREW_LEN, up=False) for x, y in LEAF_SCREWS]).moved(loc(leaf_mat()))


def leaf_alu_flat():
    """The leaf as cut in 6061 (Kai, 2026-12-11): her leaf, the same holes and countersinks as the printed one, top
    face up, its underside on the bed at z 0."""
    h = leaf_screw_holes().moved(loc(np.linalg.inv(leaf_mat())))
    return (leaf_part() - h).moved(Location((0, 0, 5.0)))


def leaf_screw_holes():
    h = None
    for x, y in LEAF_SCREWS:
        c = Cylinder(1.7, 20, align=None).moved(Location((x, y, -10))) + \
            Solid.make_cone(1.7, 3.4, 1.7, Plane(origin=(x, y, -3.1), z_dir=(0, 0, 1)))
        h = c if h is None else h + c
    return h.moved(loc(leaf_mat()))


# Oak servo cap ("the big cap"), leaf-local. Kai's list, 2026-12-10: the block "where the motor goes" should follow
# "the rest of the mounting plate" (README "Base frame", the servo cap). Its outline is the plate's own, out to RAMP_X;
# its top meets the plate's underside all round (the servo tabs sit in recesses); inboard of the servo its underside
# rises in a straight ramp to the plate, and the leaf's three screws go down into that oak.
CAP_GAP, CAP_FLOOR, CAP_R = 0.5, 1.2, 3.0      # 0.5 so the R 1.65 pocket corners clear the servo's; the floor 1.2
CAP_GAP_Z = 0.2                                 # and 0.2 under the servo, so the cap is 19.5 from a 20 offcut (audit)
CAP_SERVO_X = (-33.3, -14.0)                    # the flat-bottomed part under the servo; its outer end wall 2.7, so
                                                # the hanger's bolt heads clear it by 0.5 (README "Base frame")
RAMP_X = 4.0                                    # the ramp's thin end, local x
RAMP_END_T = 3.0                                # oak left at the ramp's thin end
LEAF_PILOT = (2.5, 9.0)                         # pilots for the leaf's M3 screws in the ramp


def servo_box_local():
    """The swing servo's body in leaf-local coordinates: (x0, y0, z0, x1, y1, z1)."""
    S = SERVO
    M = np.linalg.inv(leaf_mat()) @ swing_servo_mat()
    c = [(M @ np.array([x, y, z, 1.0]))[:3] for x in (0, S['L']) for y in (0, S['W']) for z in (0, S['H'])]
    c = np.array(c)
    return (*c.min(0), *c.max(0))


def tab_box_local():
    """The swing servo's tabs in leaf-local coordinates: (x0, y0, z0, x1, y1, z1)."""
    S = SERVO
    M = np.linalg.inv(leaf_mat()) @ swing_servo_mat()
    e = (S['tab_span'] - S['L']) / 2
    c = [(M @ np.array([x, y, z, 1.0]))[:3] for x in (-e, S['L'] + e) for y in (0, S['W'])
         for z in (S['tab_z'], S['tab_z'] + S['tab_t'])]
    c = np.array(c)
    return (*c.min(0), *c.max(0))


def tab_screws_local():
    S = SERVO
    M = np.linalg.inv(leaf_mat()) @ swing_servo_mat()
    return [(M @ np.array([S['L'] / 2 + sx * S['tab_hole_c'] / 2, S['W'] / 2, S['tab_z'], 1.0]))[:3] for sx in (-1, 1)]


def cap_servo_outline():
    """The plate's outline from its servo end out to RAMP_X."""
    y0, y1 = FRAME_BLOCK['y']
    return poly_face(hull(round_rect(CAP_SERVO_X[0], y0, CAP_SERVO_X[1], y1, CAP_R) +
                          round_rect(CAP_SERVO_X[1], -10.0, RAMP_X, 10.0, CAP_R)))


def cap_servo_local():
    """Leaf-local. Oak, two setups: from the top, the servo pocket, the tab recesses (open through the end walls),
    the pilots; from the bottom, the flat floor, the ramp (a 3D pass), the lead slot out through the end wall and the
    turntable screw's access hole."""
    x0, y0, z0, x1, y1, z1 = servo_box_local()
    ztop = FRAME_BLOCK['z'][0]                             # meets the plate's underside
    zbot = z0 - CAP_GAP_Z - CAP_FLOOR
    body = extrude(cap_servo_outline(), ztop - zbot).moved(Location((0, 0, zbot)))
    zr = ztop - RAMP_END_T                                 # the ramp: from the floor at CAP_SERVO_X[1] up to RAMP_X
    body = body - xz_prism([(CAP_SERVO_X[1], zbot - 1.0), (CAP_SERVO_X[1], zbot),
                            (RAMP_X + 1.0, zr + (zr - zbot) / (RAMP_X - CAP_SERVO_X[1])), (RAMP_X + 1.0, zbot - 1.0)],
                           -40, 40)
    pocket = poly_face(round_rect(x0 - CAP_GAP, y0 - CAP_GAP, x1 + CAP_GAP, y1 + CAP_GAP, CORNER_R))
    body = body - extrude(pocket, ztop - zbot).moved(Location((0, 0, z0 - CAP_GAP_Z)))
    tx0, ty0, tz0, tx1, ty1, tz1 = tab_box_local()         # the tabs, pinched 0.05 between the recess floor and plate
    depth = (tz1 - tz0) - 0.05
    body = body - Box(tx1 - tx0 + 2 * CAP_GAP, 80, depth + 1, align=None).moved(
        Location((tx0 - CAP_GAP, -40, ztop - depth)))
    body = body - cap_lead_slot()
    for p in tab_screws_local():                           # 1.6 pilots for the M2 x 16, hand-drilled
        body = body - Cylinder(0.8, 9.5, align=None).moved(Location((p[0], p[1], ztop - depth - 9.5)))
    for x, y in LEAF_SCREWS:                               # the leaf's M3s
        body = body - Cylinder(LEAF_PILOT[0] / 2, LEAF_PILOT[1], align=None).moved(Location((x, y, ztop - LEAF_PILOT[1])))
    body = body - Cylinder(4.25, 40, align=None).moved(Location((0, 0, zbot - 5)))   # the turntable screw, from below
    return body


def cap_servo():
    return cap_servo_local().moved(loc(leaf_mat()))


def _swing_lead_local():
    M = np.linalg.inv(leaf_mat()) @ swing_servo_mat()
    p, d = servo_lead_point(M)
    return M, p, (1.0 if d[1] > 0 else -1.0)


def cap_lead_slot():
    """The swing servo's lead slot, leaf-local: from the cap's bottom face, under the lead's end of the servo, out
    through that end wall (README "Servo lead exits (2026-12-14)"). Its roof stays where the old one was (3.5 over the
    lead): the tab pilot over it breaks 0.65 into it, as before; the M2's tip stops 2.2 short."""
    x0, y0, z0, x1, y1, z1 = servo_box_local()
    M, p, sg = _swing_lead_local()
    zbot = z0 - CAP_GAP_Z - CAP_FLOOR
    y_in = (y1 if sg > 0 else y0) - sg * 2.0
    y_out = FRAME_BLOCK['y'][1 if sg > 0 else 0] + sg * 1.5
    return slot2d((p[0], y_in), (p[0], y_out), LEAD_SLOT['w'] / 2, zbot - 1.0, (p[2] + 3.5) - (zbot - 1.0))


def swing_lead_stub():
    """Crown-fixed W, like cap_servo(). The swing servo's lead as fitted (README "Servo lead exits (2026-12-14)"): the
    7 boot straight out of the +y end wall (0.9 past it), folded down at its tip, down the end face and back under the
    cap's bottom to its -y end (35), taped; from there up the hanger's outer face (not modelled)."""
    M, p, sg = _swing_lead_local()
    face = FRAME_BLOCK['y'][1 if sg > 0 else 0]
    if SERVO_LEAD_END != 'shaft':
        return servo_lead_stub(M, abs(face - p[1]) + 2.0).moved(loc(leaf_mat()))
    (rl, rw, rh), (lw, lt) = SERVO_LEAD['relief'], SERVO_LEAD['cable']
    x, y, zc = p[0], p[1], p[2]
    zb = servo_box_local()[2] - CAP_GAP_Z - CAP_FLOOR
    back = FRAME_BLOCK['y'][0]
    s = (abox(x - rw / 2, x + rw / 2, y, y + rl, zc - rh / 2, zc + rh / 2)                          # the boot
         + abox(x - lw / 2, x + lw / 2, y + rl - 0.01, y + rl + LEAD_HOOK, zc + lt / 2, zb - lt)    # fold, down
         + abox(x - lw / 2, x + lw / 2, face + 0.01, face + lt, zc - rh / 2 + 0.01, zb - lt)        # down the face
         + abox(x - lw / 2, x + lw / 2, face + lt, back, zb - 0.01, zb - lt))                       # under the cap
    return s.moved(loc(leaf_mat()))


# ---------------------------------------------------------------------------------------------------------------
# All parts, and where they are
# ---------------------------------------------------------------------------------------------------------------
class Parts:
    """Every part once, in W (cassette, pinions and blades in their own frames)."""
    CHECK_LEADS = False      # wings_check.py sets this: the two lead stubs ride along as 'spread_lead' and 'swing_lead'

    def __init__(self):
        P = her_parts()
        self.blade = [blade_part(i) for i in range(3)]
        self.follower = [follower(i) for i in range(3)]
        self.cam = [cam_plate(i) for i in range(3)]
        self.rack_plate = rack_plate()
        self.cas_spacer = cassette_spacer()
        self.cas_clamp = cassette_clamp()
        self.cassette_hw = cassette_hardware()
        self.block = block_part()
        self.cap = cap_part()
        self.spread_servo = servo_model().moved(loc(spread_servo_mat()))
        self.pinion16 = pinion16_part()
        self.sector = sector_part()
        self.leaf = leaf_part().moved(loc(leaf_mat())) - leaf_screw_holes()
        self.pinion24 = pinion_socket(swing_pinion_part(), -4.8)
        self.swing_servo = servo_model().moved(loc(swing_servo_mat()))
        self.hw = dict(column_hardware(), **turntable_hardware())
        self.hw['head_screws'] = head_hardware()
        Tb = loc(np.linalg.inv(T_base()))
        self.base_extra = {'base_frame': base_frame_part().moved(Tb),
                           'pad_plate': pad_plate('R').moved(Tb), 'side_plate': side_plate('R').moved(Tb),
                           'cap_servo': cap_servo(), 'leaf_screws': leaf_screws()}
        self.base_extra.update({k: v.moved(Tb) for k, v in hanger_bolts().items()})
        if self.CHECK_LEADS:
            self.spread_lead = spread_lead_stub()
            self.base_extra['swing_lead'] = swing_lead_stub()

    def swinging(self, s):
        """W solids that ride on the turntable, at fold travel s."""
        C = loc(cassette_mat(s))
        out = {'block': self.block, 'cap': self.cap, 'sector': self.sector, 'spread_servo': self.spread_servo,
               'rack_plate': self.rack_plate.moved(C), 'cassette_spacer': self.cas_spacer.moved(C),
               'cassette_clamp': self.cas_clamp.moved(C), 'carriage_bolts': self.cassette_hw.moved(C),
               'pinion16': self.pinion16.moved(loc(pinion16_mat(s)))}
        for i in range(3):
            out['cam_' + RIB_NAMES[i]] = self.cam[i].moved(C)
            M = loc(rib_mat(i, s))
            out['blade_' + RIB_NAMES[i]] = self.blade[i].moved(M)
            out['follower_' + RIB_NAMES[i]] = self.follower[i].moved(M)
        for k, v in self.hw.items():
            out[k] = v
        if self.CHECK_LEADS:
            out['spread_lead'] = self.spread_lead
        return out

    def base(self, beta):
        out = {'leaf': self.leaf, 'swing_servo': self.swing_servo,
               'pinion24': self.pinion24.moved(loc(pinion24_mat(beta)))}
        out.update(self.base_extra)
        return out

    def crown(self, t):
        return self.crown_at(beta_of(t), travel_of(t))

    def crown_at(self, beta, s):
        """Every part in the crown at turntable angle beta (any, BETA_OUT included) and fold travel s."""
        Mb, Ms = T_base(), swing_mat(beta)
        out = {k: v.moved(loc(Ms)) for k, v in self.swinging(s).items()}
        out.update({k: v.moved(loc(Mb)) for k, v in self.base(beta).items()})
        return out


# ---------------------------------------------------------------------------------------------------------------
# The left wing (Kai, 2026-12-09: "the wings are going to be symmetric on both sides, but ... their placement might
# have to just be a little bit different" so they don't collide over the eye). The mirror image of the right, 21 mm
# further forward (three layer pitches), so the two fans pass one behind the other. Its mount and hanger are the
# right's mirror where they are, so its base plate reaches 21 back to them (README "Both wings"). Rule for the
# firmware: the right (back) wing leads in, or moves with the left; the left never arrives ahead of it; folding is
# the reverse.
# ---------------------------------------------------------------------------------------------------------------
def to_left(shape):
    """Right-wing crown solid -> the left wing's (mirrored across x = 0, then moved LEFT_OFFSET)."""
    return shape.mirror(Plane.YZ).moved(Location(LEFT_OFFSET))


class LeftParts:
    """The left wing in the crown, from the right's parts."""
    OWN = ('base_frame', 'pad_plate', 'side_plate') + HANGER_PARTS

    def __init__(self, A):
        self.A = A
        self.base_frame = base_frame_left()
        self.pad_plate = pad_plate('L')               # the mount, read from the left cover's own underside
        self.side_plate = side_plate('L')
        self.hanger = hanger_bolts_left()

    def crown(self, t):
        return self.crown_at(beta_of(t), travel_of(t))

    def crown_at(self, beta, s):
        out = {}
        for k, v in self.A.crown_at(beta, s).items():
            if k in self.OWN:
                continue
            out[k] = to_left(v)
        for k in ('base_frame', 'pad_plate', 'side_plate'):
            out[k] = getattr(self, k)
        out.update(self.hanger)
        return out


MATERIALS = {
    'blade_leading': '6061 aluminium, 2.0 plate (Carvera Z1: T1 single-flute O 3.175; 1.0 follower pin hole, hand drilled at the T2 spot)',
    'blade_middle': '6061 aluminium, 2.0 plate', 'blade_lower': '6061 aluminium, 2.0 plate',
    'cam_leading': '6061 aluminium, 2.0 plate', 'cam_middle': '6061 aluminium, 2.0 plate',
    'cam_lower': '6061 aluminium, 2.0 plate',
    'block': 'oak, milled (Z1), 20 thick',
    'cap': '6061 aluminium, 5 plate, its own faces (Kai, 2026-12-11: "maybe 5mm aluminium instead"): two setups. 1, '
           'top face down: T1 the two square nut pockets 6.5 x 1.9 and their blind 3.4 holes 3.0 deep, the 2.0 '
           'lightening pocket. 2, flipped: T3 the 1.0 top chamfer, T2 the fan engraving (optional), T1 the outline, freeing '
           'cut last. Two DIN 562 M3 nuts set in the pockets with Loctite 638',
    'cap_oak': 'oak, milled (Z1), 7 thick: the old front cap, a drop-in fallback for the aluminium one', 'cap_servo': 'oak, milled (Z1), 18.4 thick (a 20 offcut)',
    'rack_plate': '6061 aluminium, from the 10 mm plate offcut, cut on its side (README "Rack"): 1, stock face down: T1 '
                  'skims the top (the tip line), T2 (30 deg V, 0.3 tip) cuts her gaps across the bar, overrunning both '
                  'sides and both ends. 2, flipped: T1 the two notches (3.3 x 2.9, open at the back), the 5.0 faces and '
                  'ends, freeing cut last, no tabs; deburr. Left: the same part, turned over',
    'rack_print': 'PLA, printed flat, the stand-in for the metal rack (2026-12-11): its outline is the old 12 deep plate, '
                  'flanks thinned 0.05, slotted bolt holes; set it against the 16T with paper (README "Rack"). Left: the '
                  'same part, turned over',
    'cassette_spacer': 'PLA, printed flat; 5.0 +-0.05, measure it; two M3 heat-set inserts pressed in from its top', 'cassette_clamp': '6061 aluminium, 5 plate faced to 3.0, one setup from the top (Kai, 2026-12-11: "as many things as '
                      'possible ... on the CNC"): T1 the two 3.4 holes (peck plunges), T3 their 90 deg countersinks, T1 '
                      'the outline, freeing cut last. The printed one is the same shape, a drop-in',
    'sector': 'PLA, printed flat on its underside (teeth and arm on the bed), no supports; its three blind holes are '
              'M3 heat-set insert seats (4.0), not tapped', 'pinion24': 'PLA, printed gear face down, 100% infill, 5 walls (the hub grown 2026-12-13 after one snapped, README "Swing pinion hub")',
    'pinion16': 'PLA, printed; straight, 7 thick',
    'leaf': 'PLA, printed (posed as her leaf): the fallback for leaf_alu, the same shape',
    'leaf_alu': '6061 aluminium, 5 plate faced to 3.6, one setup from the top (Kai, 2026-12-11): T1 the 4.1 sleeve '
                'bore (helical, the brass sleeve must turn freely in it) and the 12.4 window over the servo, the three '
                '3.4 holes and T3 their 90 deg countersinks, the 41 x 16 outline last, freeing cut last',
    'base_plate_top3': '6061 aluminium, 3.0 sheet: the base plate stack\'s top layer (README "Base plate stack"); one '
                       'setup from the top: T1 the two M2 counterbores 2.2 deep, the register pocket 0.90 deep (its width '
                       'the measured mount + 0.10), T1 peck-plunges the five 3.4 and the 8.5, T2 spots the two 2.2, the '
                       'servo window, the outline, freeing cut last',
    'base_plate_mid2': '6061 aluminium, 2.0 sheet: the base plate stack\'s middle layer; one setup, every feature '
                       'through: the five 3.4 and the 8.5, T2 spots the two 2.2, the servo window, the outline',
    'base_plate_bot2': '6061 aluminium, 2.0 sheet: the base plate stack\'s bottom layer, the same cuts as the middle',
    'base_lower_print': 'PLA, 100% infill, printed flat: the plan (Kai, 2026-12-11: printed now, metal later) in place of base_plate_mid2 + bot2 under the 3.0 '
                        'aluminium top (Kai, 2026-12-11); 3.95 thick so the stack is 6.95; holes and window 0.2 over, '
                        'outline 0.1 in; washers under the hanger bolt heads, re-tighten after a day (README "Base plate '
                        'stack"). Left: its own part, mirrored',
    'base_frame': '(the solid plate, kept as the assembly model and as a fallback if 10 mm turns up; it is made as the '
                  'three-layer stack base_plate_top3 / mid2 / bot2 since 2026-12-11) 6061-T6 aluminium, the 10 plate faced to 6.95, one setup from the top (the stock\'s own face on '
                  'the bed): T1 the two M2 counterbores, then T2 spots the two 2.2 holes and they are hand drilled with '
                  'the plate still taped and clamped, BEFORE T1 cuts the servo window; T1 peck-plunges the 3.4 holes; the '
                  'register pocket 0.90 deep, its width the measured mount + 0.10; the outline last. Nothing tapped. '
                  'Left: its own part (the tongue back to its hanger), mirrored',
    'mount': '6061-T6 aluminium, 10 plate, one setup from the front (rear face, the stock\'s own, on the bed); T1: the '
             'web step, the ear holes (peck plunges), the outline channel, then the T-slot entered from the foot at 0.2 '
             'a level with lubricant and a blow every 2, the windows, the freeing laps last. Nothing tapped',
    'spacers': 'PLA, printed',
    'follower_sleeve': 'PETG, printed and reamed 2.1 (the design, Kai 2026-12-11: "an M2 bolt with a printed thing on"; '
                       'brass tube 3.0 x 0.45 cut to 2.95 is the alternative); three per wing on M2 x 5 cap screws, heads '
                       'ground to 1.6, the crests polished, shanks glued into the blades (Loctite 638); grease them',
    'assembly_shim': 'PLA, printed flat; two, used only while assembling (README step 4), then pulled out'}


def part_colour(name):
    """Display colour by material, for the STEP (and so for Fusion)."""
    if name in ('cap', 'cap_L', 'leaf', 'cassette_clamp'):                       # 6061 since Kai's overnight list (2026-12-11)
        return (0.82, 0.84, 0.88)
    if name.startswith(('blade', 'cam_', 'side_plate', 'pad_plate', 'mount', 'rack_plate', 'base_frame', 'base_plate_')):
        return (0.82, 0.84, 0.88)
    if name.startswith(('follower', 'column', 'carriage_bolts', 'head_screws', 'turntable_screw', 'hanger_',
                         'turntable_washer', 'leaf_screws', 'pivot_washers')):
        return (0.55, 0.56, 0.60)
    if 'sleeve' in name or 'bearings' in name:
        return (0.85, 0.70, 0.35)
    if name.startswith(('cap', 'block')):
        return (0.80, 0.62, 0.40)
    if name.endswith('servo'):
        return (0.15, 0.25, 0.60)
    if name in ('sector', 'pinion24', 'pinion16', 'rack_print', 'base_lower_print'):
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
    made.update(rack_plate=rack_plate(RACK_LAYERS_MADE).moved(Location((0, 0, -RACK_PLATE_Z[0]))),
                rack_print=rack_print().moved(Location((0, 0, -RACK_PLATE_Z[0]))),
                cassette_spacer=A.cas_spacer.moved(Location((0, 0, -CAS_SPACER_Z[0]))),
                cassette_clamp=A.cas_clamp.moved(Location((0, 0, -CAS_CLAMP_Z[0]))),
                block=A.block.moved(Location((0, 0, -BLOCK_BOSS))),
                leaf_alu=leaf_alu_flat(),
                cap=A.cap.moved(Location((0, 0, -CAP_Z))), cap_oak=cap_oak_part().moved(Location((0, 0, -CAP_Z))),
                sector=A.sector, pinion24=A.pinion24,
                follower_sleeve=follower_sleeve(),
                pinion16=A.pinion16, leaf=A.leaf, base_frame=base_plate_flat(),
                **{'base_plate_' + k: v for k, v in base_plate_layers().items()}, base_lower_print=base_lower_print(),
                mount=mount_flat('R'), cap_servo=cap_servo_local(),
                spacers=Compound([q.moved(Location((12 * k - q.bounding_box().center().X, -q.bounding_box().center().Y, 0)))
                                  for k, q in enumerate(sp)]),
                assembly_shim=assembly_shim())
    return made


def base_plate_flat(left=False):
    """The base plate as cut: top face up, its underside on the bed at z 0 (the left's is its own part, mirrored)."""
    p = base_plate_local(left)
    if left:
        p = p.mirror(Plane.YZ)
    return p.moved(Location((0, 0, -FRAME_BLOCK['z'][0])))


# The base plate as a stack of thin 6061 (Kai, 2026-12-11, to the planning session: "that's the only 10mm thick plate
# ... prioritize the things that really need that thickness ... I have more 5 mil. Ideally, we wouldn't use much more.
# Then I've got 2 mil and 3 mil. But no more 10 mil."). The one 10 mm plate goes to the two mounts; each base plate is
# three layers glued and screwed: a 3.0 top carrying the register pocket and the M2 counterbores (all its blind
# features), and two 2.0 layers under it, every feature through. 7.0 against the solid plate's 6.95: the servo hangs
# 0.05 lower on its tab screws (README "Base plate stack").
BASE_STACK = (('top3', 3.0), ('mid2', 2.0), ('bot2', 2.0))   # top down, sheet thickness


def base_plate_layers(left=False):
    """The base plate's three layers as cut, each flat on the bed at z 0, top face up, in the solid plate's own (x, y)
    (the left's mirrored, as base_plate_flat). The top is the solid plate's top 3.0, the others its section extruded
    to the sheet: nothing blind reaches below 3.0 from the top (the pocket is 0.90, the counterbores 2.2)."""
    p = base_plate_flat(left)
    T = FRAME_BLOCK['z'][1] - FRAME_BLOCK['z'][0]          # 6.95
    out = {}
    z_top = T - BASE_STACK[0][1]
    out['top3'] = (p & Box(400, 400, 10, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((0, 0, z_top)))
                   ).moved(Location((0, 0, -z_top)))
    for (name, t), zc in zip(BASE_STACK[1:], (z_top - 1.0, 1.0)):   # sections through the middle of each layer's slab
        slab = p & Box(400, 400, 0.2, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((0, 0, zc - 0.1)))
        out[name] = extrude(top_face(slab, zc + 0.1), t).moved(Location((0, 0, -(zc + 0.1))))
    return out


# The printed lower layer (Kai, 2026-12-11, cutting the 3.0 tops: "Can we print part of the base layers?"): one PLA part
# in place of mid2 + bot2, under the same aluminium top. BASE_PRINT['t'] makes the stack 6.95, the solid plate's; every
# edge of the section moves BASE_PRINT['allow'], so the holes print open on the five M3s and the outline stays inside
# the aluminium's. README "Base plate stack" (the printed lower layer) says what it changes.
BASE_PRINT = dict(t=3.95, allow=0.1)


def base_lower_print(left=False):
    """The printed lower layer, flat on the bed at z 0, in base_plate_layers' frame: the plate's section (every feature
    through, as mid2 and bot2) offset BASE_PRINT['allow'] inward (holes and window 0.2 bigger, outline 0.1 in each
    side), extruded BASE_PRINT['t']."""
    p = base_plate_flat(left)
    zc = 1.0
    slab = p & Box(400, 400, 0.2, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((0, 0, zc - 0.1)))
    f = top_face(slab, zc + 0.1).moved(Location((0, 0, -(zc + 0.1))))
    f = offset(f, -BASE_PRINT['allow'], kind=Kind.ARC)
    f = f if isinstance(f, Face) else f.faces()[0]
    return extrude(f, BASE_PRINT['t'])


def assembly_shim():
    """A fork that holds cam plates 1 and 2 at height on the blade below until the stack's bolts are tight.

    At 2.0 plate each cam plate sits 2.5 over the blade below it. The stack holds only its tab end, 11 inboard of its
    centroid, so the pivot end would drop onto the blade (README "Assembly", step 4). The fork straddles the pivot
    column (6.6 slot over the 6.0 spacers and washers), 2.4 thick so it pulls out once the bolts are tight."""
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

    def one_mount(d, side):                              # the checks keep web and rail block apart; it is one part
        d = {k: v for k, v in d.items() if k not in ('side_plate', 'pad_plate')}
        d['mount'] = mount(side)
        return d
    for t, tag in ((0.0, 'folded'), (1.0, 'in'), (2.0, 'spread')):
        export_step(named(one_mount(A.crown(t), 'R'), 'wing R (%s)' % tag),
                    os.path.join(HERE, 'step', 'wing_on_crown_%s.step' % tag))
        export_step(named(one_mount(L.crown(t), 'L'), 'wing L (%s)' % tag),
                    os.path.join(HERE, 'step', 'wing_L_on_crown_%s.step' % tag))
    os.makedirs(os.path.join(HERE, 'step', 'left'), exist_ok=True)
    os.makedirs(os.path.join(HERE, 'stl', 'left'), exist_ok=True)
    for k, v in made_parts(A).items():                   # the left's parts are mirror images of the right's
        if k in ('base_frame', 'mount', 'base_lower_print') or k.startswith('base_plate_'):
            continue
        m = v.mirror(Plane.YZ)
        export_step(m, os.path.join(HERE, 'step', 'left', k + '_L.step'))
        export_stl(m, os.path.join(HERE, 'stl', 'left', k + '_L.stl'), tolerance=0.02, angular_tolerance=0.1)
    for k, v in [('base_frame', base_plate_flat(left=True)), ('mount', mount_flat('L')),
                 ('base_lower_print', base_lower_print(left=True))] + \
            [('base_plate_' + n, q) for n, q in base_plate_layers(left=True).items()]:
        export_step(v, os.path.join(HERE, 'step', 'left', k + '_L.step'))
        export_stl(v, os.path.join(HERE, 'stl', 'left', k + '_L.stl'), tolerance=0.02, angular_tolerance=0.1)
    return out


if __name__ == '__main__':
    print(json.dumps(report_blades(), indent=1))
    A = Parts()
    rep = dict(version='v3 (2026-12-09), polished 2026-12-10, Kai\'s wing list 2026-12-10 (metal base, blended servo housings, no taps), 8 mm out 2026-12-11, overnight list 2026-12-11 (5 mm alu cap, alu leaf and clamp, smoother hanger), parallel to eye 2026-12-11 (turns out to BETA_OUT: axis 9 out and 3 back, base turned 6, 25T on 23T), rack cut with T2 on its side + printed stand-in 2026-12-11, printed lower base layer option 2026-12-11, swing pinion hub grown 2026-12-13 (PINION_HUB: r 3.2 -> 5.3, fillet 0.5), full-depth oak block 2026-12-13 (BLOCK_FULL: 20 all over, arm pocket, 24T relief), servo lead slots moved to the shaft end 2026-12-14 (SERVO_LEAD_END)', blades=report_blades(), parts=export_all(A), placement=dict(
        tilt_deg=TILT, pivot_in=PIVOT_IN,
        turntable_axis_point=[round(c, 2) for c in (T_base() @ np.array([TURNTABLE[0], 0, TURNTABLE[1], 1]))[:3]],
        turntable_axis_dir=[round(c, 4) for c in T_base()[:3, 1]], beta_in=BETA_IN, swing=SWING, mesh=MESH,
        beta_out=BETA_OUT, beta_folded=BETA_IN - SWING, turntable_w=TURNTABLE, base_turn=BASE_TURN,
        swing_gear=dict(SWING_GEAR, sector_teeth_deg=SECTOR_TEETH), pinion_hub=PINION_HUB,
        swing_servo_deg=swing_servo_table(),
        servo_heading=SERVO_HEADING, mount=dict(
            y=MOUNT_Y, x=SIDE_X, z=(round(plate_top_z(HANGER_FOOT_X[1]), 2), SIDE_Z[1]), web_y=SIDE_Y,
            ear_bolts=EAR_BOLTS, hanger_foot_x=HANGER_FOOT_X,
            hanger_bolts=dict(points=[[round(c, 2) for c in p] for p in hanger_bolt_points()],
                              screws=['M3 x %g socket head' % L for L in HANGER_SCREWS], tslot=TSLOT))),
        drives=dict(swing='MG90S under her leaf, a 25T m1 pinion on a 23T-equivalent half gear (24 centre distance, as hers): the turntable turns 25/23 of the servo; out (-7.5) to in (172.5) is 180 deg of turntable = 165.6 deg of servo, 7.2 spare at each end',
                    spread='MG90S in the oak block, her 16T m1 pinion (7 thick, straight) on her m1 rack (a 5.0 6061 bar in the cam stack, cut on its side with T2, the 30 deg V-bit): 85.94 deg of servo = 12 mm = folded to spread',
                    rack_tool=RACK_TOOL, rack_v_margin=dict(zip(('root_land', 'depth', 'room_beside_cone'), rack_v_margin())),
                    rack_print=dict(flank_thinned=RACK_PRINT_ALLOW, slot=dict(zip(('width', 'plus_x', 'minus_x'), RACK_PRINT_SLOT)))))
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
