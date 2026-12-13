"""
Fusion 360 build script for the Tarot Crown MASTER assembly.

One document, "Tarot Crown Master", that shows the whole piece in one place.

    linked - external references, so they follow their own documents
        EEG Headband v1          the band, the spring arms, the wooden covers
        Eye Mechanism Small      the third eye
        BC-EYE Pendant           the e-ink pendant
    built here - native solids, owned and rebuilt by this script
        head (reference)         the head model the band is drawn on. Not a part.
        eye_saddle               replaces wood_keystone: band -> eye, and the arm hub
        eye_backplate            screws to the eye's back cover; its ears bolt to the saddle
        eye_cover_pilots         PROPOSAL markers: four pilots the eye's cover needs
                                 for the back plate, and six more for the front's screws
        eye_front                PROPOSAL: one wooden piece - a copy of the eye's front
                                 frame, pads off, plate grown on, pockets cut, its six
                                 screws moved. The linked one is hidden.
        star_and_moons           the three carved stones, seated in those pockets
        eye_shown                copies of the eyeball, so that it can be shown white
        arm_straight_L / _R      4 mm aluminium sun rays, engraved one side
        arm_diagonal_L / _R
        stone_<colour>           provisional cradle + LED cap + reference LED and stone
        ear_cap_L / _R           STEP import of the ear electrode caps

Why any of it is the shape it is lives in README.md beside this file; what is
open and what bit already is in docs/handoff.md.

FRAME - the band frame, the same one "EEG Headband v1" is drawn in, so the band
is inserted at identity and nothing has to be moved to meet it:

    x   across the head, + is the wearer's right (the _R parts)
    y   forward, out of the forehead
    z   up, 0 on the band's centreline (48 mm above the canthus line)

RUN IT through the Fusion MCP, one stage per call - a call times out at ~80 s:

    import adsk.core
    def run(_context):
        g = {}
        exec(open('/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/master/fusion_master.py').read(), g)
        g['stage']('saddle')

Stages, in order:

    new  links  head  saddle  backplate  arms  stones  hubcovers
    frontplate              eight calls: g['stage']('frontplate', 'copy'), then
                            'pads', 'crest', 'pockets', 'screws', 'relief', 'through', 'smooth'
    pivot                   the printed block for the pitch axle
    crest  eyeshown  looks  views  finish
    framemesh               writes the eye's front frame as triangles for
                            software/utilities/crest_layout.py; changes nothing
    eyemesh  frontmesh      write every body of the eye, and the one-piece front,
                            as triangles for the offline tools; change nothing
    frontstep               writes the one-piece front as STEP; changes nothing
    ears L, then ears R     g['stage']('ears', 'L') - one cap per call, and
                            nothing else in that call
    eyelinks 0, then 1      the eye's aluminium drive parts (STEP), then the PETG
                            click pins (mesh) and the hide; docs/eye-links-alu.md
    yawrod                  the yaw rod with M2 screws instead of snap heads (STEP),
                            and the hide of v63's yaw link; docs/yaw-rod-bolted.md
    check  meshcheck        read-only; check takes an optional tuple of
                            component names when everything at once is too slow
    place                   re-seats the eye and the pendant after EYE_Z0,
                            EYE_TILT or PENDANT_* change

Every stage finds the master by attribute, deletes only the components it owns
and rebuilds them, so any stage can be re-run on its own after a parameter
changes. A stage that raises takes the WHOLE call's work with it - Fusion rolls
the script's transaction back - so do not chain a doubtful stage after good
ones. Nothing here saves the document.
"""

import json
import math
import os

import adsk.core
import adsk.fusion

MM = 0.1  # Fusion's internal unit is cm; everything below is mm
LOG_PATH = "/tmp/crown_master_build.log"
HERE = "/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/master"

DOC_NAME = "Tarot Crown Master"
MARK_GROUP, MARK_NAME = "TarotCrown", "master"
# The adopted eye parts lost "(PROPOSAL)" in the 2026-12-10 clean-up (docs/handoff.md, "Clean-up, 2026-12-10").
# A document saved before it still carries the old names, and older notes call stages with them, so drop(),
# FOLLOW_EYE and stage_backsplit's `only` accept either.
RENAMED_2026_12_10 = {  # new: old
    "eye_front (oak)": "eye_front (PROPOSAL)",
    "eye_back_wood (oak)": "eye_back_wood (PROPOSAL)",
    "eye_back_cup (oak)": "eye_back_cup (PROPOSAL)",
    "eye_pitch_seat (PLA)": "eye_pitch_seat (PROPOSAL)",
    "eye_backplate_alu (2.0)": "eye_backplate_alu (PROPOSAL)",
    "eye_gimbal_print (PLA)": "eye_gimbal_print (PROPOSAL)",
    "eye_drive_alu (2.0)": "eye_drive_alu (PROPOSAL)",
    "eye_click_pins (PETG)": "eye_click_pins (PROPOSAL)",
}
_OLD_TO_NEW = {v: k for k, v in RENAMED_2026_12_10.items()}

SRC_HEADBAND = "EEG Headband v1"
SRC_EYE = "Eye Mechanism Small"
SRC_PENDANT = "BC-EYE Pendant"

# ===========================================================================
# PARAMETERS - edit, re-run the stages that use them.
# ===========================================================================

# --- Head and band. Owned by headband.py; overwritten from v4_params.json ---
HEAD_A, HEAD_B, HEAD_C, HEAD_N = 78.0, 99.0, 130.0, 3.0
BAND_Z = 48.0          # band centreline above the canthus line
BAND_T, BAND_H = 4.0, 17.0
PIVOT_BOSS_T = 4.0     # an arm's boss stands this far off the band (not pod_bias's since 2026-11-28)
CENTRE_PAD_T = 3.0     # pod_bias's pad, clamped flat under the saddle: docs/eye-back.md
CENTRE_NOTCH_W = 17.4  # the saddle's notch over it: the pad + 0.2 a side, keyed
WOOD_GAP = 0.2         # slip fit over the band's height, per side
WOOD_FLANGE_T = 3.0    # flange above and below the band
WOOD_FLANGE_D = 3.0    # how far the flanges reach back past the band's face
WOOD_NOTCH = 20.0      # arc cleared for one arm pad
RAIL_HALF = 18.25      # the keystone plate's M3 rail runs +-this, on the skin arc

# --- The eye module, read off "Eye Mechanism Small" v63 --------------------
# Native axes: x up the module (eye -> motors), y across, z out of the face.
EYE_DISC_R = 33.7      # the round nose the eye sits in  (its disc_r)
# The cover's rear face round the eye is not flat: it is the eye document's
# "forehead arc", a 400 mm radius about (back_cx, back_cz). 0.4 mm of sag over
# the ring, which is a 35 mm3 clash if a flat plate is bolted to it.
EYE_BACK_R, EYE_BACK_CX, EYE_BACK_CZ = 400.0, -25.2, -412.89
EYE_RING_Z = EYE_BACK_CZ + EYE_BACK_R   # -12.89, the arc's crest
EYE_RAMP_XN = -7.4     # above this the cover's back falls away at 1 in 3
EYE_RAMP_RUN = 3.0
EYE_WINDOW_R = 26.5    # the cover is open behind the eye inside this

# --- Where the eye goes ----------------------------------------------------
EYE_Z0 = 8.0           # eye centre above the band's centreline
EYE_TILT = 0.0         # degrees, top leaning back. See README before changing.
SADDLE_ROOF = 2.0      # saddle over pod_bias's pad; no bolt through it. docs/eye-back.md
PLATE_T = 3.0          # back plate
EYE_SINK = 2.35        # Kai, 2026-11-29: "yes 5mm is fine feel free to move stuff back". The eye sits this
                       # far behind the roof, round the saddle's centre (the pocket): docs/eye-back-2.md, lever 4;
                       # README, "The pocket". 0 puts the mount plane back on the roof
POCKET_KEY_WALL = 1.5  # the pocket's block: the notch plus this each side, the saddle's full height
SCREW_BOSS_R = 4.5     # with the window open, the membrane kept round each M2.5 countersink (r 2.75)
RING_RELIEF = (1.5, 9.5)   # the back plate ring's rear face, below the saddle, where pod_bias's rib passes:
                           # depth, half width

# --- Saddle ----------------------------------------------------------------
SADDLE_XL = 47.5       # half width, out to the ends of the lobes
SADDLE_XC = 22.5       # half width of the part that grips the band's plate
SEAT_GAP = 0.10        # saddle to the band's outer face, in the grip
LOBE_GAP = 0.50        # ... and outboard of it, where only clearance matters
BOLT_S = 16.0          # band bolts, arc either side of the midline
BOLT_UNDER = 4.0       # a band bolt's countersunk head, its top face this far off the band -> M3 x 8,
                       # flush at the skin: the nut sits inside the band's own 4.0. docs/eye-back.md
RAMP_CLEAR = 0.5       # saddle to the eye cover's falling back

# --- The joint between the arms, the saddle and the back plate -------------
ARM_T = 2.0            # the aluminium. Kai, 2026-12-09: "The plate that I'm using is 2 millimeters, not 4 millimeters".
                       # (2.0 until 2026-11-26, then 4.0 when he asked for fairly thick arms.) docs/handoff.md, "Pick up here"
ARM_T_AS_CUT = 4.0     # the arm the oak hub covers were milled round (2026-12-04): their hood pocket and relief keep it
# 2026-12-09: the eye back plate is 2.0 aluminium (tools/eye_backplate_alu.py) with the eye left where it was, so the
# saddle grows a LAND_T land under the plate; and each wing hangs from a 2.0 side plate between the ear and the
# straight arm's tab, clamped by the ear's bolts (hardware/cad/wings, side_plate; docs/eye-back-split.md and
# docs/metal-options.md). The straight arms sit (SIDE_T - LAND_T) further back to make room. PLATE_T above stays 3.0:
# it places the eye's frame, which doesn't move.
LAND_T = 1.0           # the saddle's land under the 2.0 plate's ring and ears
SIDE_T = 2.0           # the wings' side plates
SIDE_X = (31.2, 47.3)  # band x of the side plate (right side; mirrored left), as hardware/cad/wings SIDE_X
SIDE_Z = (-24.5, -0.8) # band z, as SIDE_Z there (only the top, SIDE_Z[1], shapes the saddle)
SIDE_CLEAR = 0.2       # round the side plate in the saddle's recess
HEAD_POCKET = (2.75, 2.2)  # radius, depth from the land: the 2.0 plate's M2.5 button heads on ISO 7089 5.0 washers
                           # (r 2.75 keeps a 0.79 web to the side plate's recess)
TAB_RECESS = SIDE_T - LAND_T + ARM_T   # from the old mount plane: behind the side plate (4.0 from the land)
TAB_X0 = 31.0          # straight arm: where its tab starts, from the midline
TAB_L = 16.5           # ... and its length, out to the end of the lobe
TAB_H = 9.6            # ... and its height
TAB_ZC = -5.5          # ... centred this far from the band's centreline
EAR_Y = (36.5, 43.5)   # the two M3 through ear + side plate + tab, from the midline
FACET_C = 10.5         # 45 degree facet for a diagonal arm: leg length
FACET_Z0 = 0.1         # ... and where it starts, above the tab recess
DTAB = (0.5, 15.5, 0.0, 11.0)        # diagonal tab on the facet: x0 x1 v0 v1
DTAB_HOLES = ((4.0, 5.5), (11.5, 5.5))
PILOT_D = 2.5          # M3 into PLA

# --- Back plate to the eye's cover: four M2.5 countersunk, from behind -----
# (native x, y) on the r 30.3 ring, 35 and 65 degrees either side of straight
# down. The cover is solid PC from -12.9 to 0.0 at all four.
PLATE_SCREWS = ((-24.82, 17.38), (-24.82, -17.38), (-12.81, 27.46), (-12.81, -27.46))
PLATE_RELIEF = 1.5     # pocket over the window, so the yaw link runs clear
PLATE_SEAT_GAP = 0.05  # plate to the cover's arc: coincident faces read as a 2 mm3 clash
COVER_PILOT = (2.1, 7.0)   # what the eye's cover has to gain: dia x depth

# --- The rays --------------------------------------------------------------
RAY_W_ROOT, RAY_W_TIP = 9.6, 8.0   # width where it leaves the tab, and at the ring
RAY_WAIST = 2.8        # how much the middle pulls in - 6.0 mm at the narrowest
RAY_AMP = 3.0          # flame: how far the centreline swings
RAY_WAVES = 1.5
RING_OD, RING_BORE = 28.0, 20.0
RING_END = 11.5        # the ray stops this far short of the ring's centre
STRAIGHT_RING_X = 100.0   # straight arm: stone centre, from the midline
DIAG_START = (12.0, 7.0)  # diagonal arm: where its ray leaves the tab
DIAG_LEN = 76.0           # ... and how far along it the stone is
ENGRAVE_W, ENGRAVE_D = 0.35, 0.3   # the old generated pattern: the line a 30 degree V-bit leaves at this depth
ENGRAVING = "A"        # Kai, 2026-11-27: "Bold (A)". "" falls back to engraving_polygons()
DESIGN_FILE = os.path.join("..", "..", "..", "graphics", "engravings", "design_A.json")   # written by graphics/engravings/vectors.py (moved 2026-12-06)
ENGRAVE_S0 = 9.5       # the pattern starts here: the first of the ray is under the hub cover
ENGRAVE_BORDER = 0.9   # the two border lines, in from each edge
ENGRAVE_END = 4.0      # ... and it stops this short of the ray's end, clear of the cradle

# --- Wooden hub covers: one each side of the eye, over the arms' roots -----
HUB_T = 7.0            # wood in front of the back plate's ear: the band covers' own roof
HUB_XOUT = 55.0        # outer face, from the midline
HUB_EYE_GAP = 0.6      # to the eye's housing
EYE_SIDE_TOP = 34.1    # the housing's half width at the saddle's top edge (v63, measured)
HUB_SPLIT_GAP = 0.3    # where the flat lower half ends, above the ear's top edge
HUB_POCKET = ARM_T_AS_CUT + 3.6   # hood's inner face off the facet: the tab, 3 of cap head, 0.6 (as cut; a 2 mm arm has 2 to spare)
HUB_MIN_WALL = 2.5     # the hood stops where it would feather out thinner than this
HUB_CBORE = (6.5, 3.2)  # an M3 cap head let into the wood: dia x depth -> M3 x 16
HUB_HIDDEN = (36.5,)   # which of EAR_Y's bolts stop under the wood, to leave its face clear
HUB_HEAD_H = 3.4       # room for an M3 cap head (3.0) in the pocket on the cover's back
HUB_CHAMFER = 1.5      # all round the front face; the size of the band covers' own round (HUB_SHAPE "")
HUB_SHAPE = "A"        # Kai, 2026-11-29: "the caps need to have cooler shaps": A, the corona arc of
                       # caps-options.png (docs/cap-shapes.md). "" builds the box with a chamfer, as before
HUB_CAPS_FILE = "caps_design.json"     # software/utilities/cap_shapes.py: the box the shaped cover starts from
HUB_OUTLINE_FILE = "hub_outline.json"  # software/utilities/hub_outline.py: its outline as lines and arcs, and the arm's slot
HUB_FILLET = (1.5, 1.9, 3.0)   # rounds on the front face: eye side, top edge over the hood, the rest
HUB_EDGE = "chamfer"   # Kai, 2026-12-01: "Chamfer the hubs instead of filleting". "round" is HUB_FILLET
HUB_CHAMFER_A = (1.5, 1.5, 1.5)   # shape A's chamfers: eye side, top edge, the rest; README, "Chamfered hubs"

# --- Stones. The cup is the carriage Kai printed and tried, from stone_seats.json
# (tools/stone_seats.py, docs/stone-seats.md), as the printable cups of 2026-12-06 have it
# (hardware/print/stones/, docs/stone-seats.md "Printable cups"). Here: seat a x b, kept for the
# record, and the stone's thickness. The LED cap is the printed one; the wooden cover is still a
# stand-in. Which stone goes on which arm is a guess.
SEATS_FILE = "stone_seats.json"
STONE_TAPER = 7.0      # degrees: the reference stone narrows upward, as a tumbled stone does, under the prongs
STONE_STEP = 0.88      # ... or, where no taper will go on, its upper half is this much of the outline
STONES = {
    "green": (21.0, 27.8, 11.0),
    "gray": (18.8, 23.0, 14.0),
    "yellow": (21.6, 26.5, 11.0),   # 0.6 narrower: the second test plate's holder fit (2026-11-27)
    "pink": (20.2, 26.8, 13.6),
}
CUP_WALL, CUP_FLOOR, CUP_SEAT = 1.6, 2.5, 3.5
LED_BORE_D = 5.0       # the LED presses into the cradle through spigot and floor (the dia 12 tube before 2026-12-06)
LED_TIP_BELOW = 0.3    # the LED's tip this far under the seat floor, off the stone
CRADLE_SCREW_R = 6.8   # two M3 on the stone's long axis, into heat-set inserts in the spigot (M2 pilots at 8 before
                       # 2026-12-06: an insert there breaks out of the spigot). docs/stone-seats.md, "Printable cups"
INSERT_HOLE = (4.0, 5.5)   # M3 heat-set insert: dia x depth from the spigot's back
M3_CLR_R = 1.7         # through the cap and the wooden cover
M3_CSK = (3.0, 1.3)    # the cover's countersink: radius at its back face, depth (90 degrees, as the band bolts')
LEG_SLOT = (4.0, 1.6)  # the LED's legs leave the cap's back through this, x by y
LED_COVER_BACK = -9.0  # rear face of the wooden cover over the LED and its legs (-13 before 2026-12-01:
                       # Kai, "the wooden stone caps are like too thick"; README, "The LED covers")
LED_COVER_POCKET = (11.0, -7.5)   # dia, and how far back: 4.5 behind the cap to fold the legs over
LED_COVER_WRAP = 0.2   # the cover runs forward round the printed cap: this much clear of its flange,
                       # and 0.05 off the arm's rear face (None: the old puck behind the cap)
WIRE_SLOT = (4.0, 3.0)  # the LED's pair leaves toward the hub: width x depth
# The stones' backs (Kai, 2026-12-09/10): a flat 2.0 6061 LED back in place of the printed led_cap and the oak cover,
# and a 2.0 6061 spacer ring behind each 2 mm arm's ring, so arm + ring is the 4.0 the printed cradles were made for
# ("Add spacer rings"). Made by the machining session: hardware/cnc/led_backs (led_back_2mm.step,
# led_spacer_ring_2mm.step, README there); docs/metal-options.md, "Stone backs".
STONE_RING_T = 2.0
STONE_Z = -STONE_RING_T     # the rear face of arm + ring: the back bears here; the cradle's spigot ends 0.2 inside it
LED_BACK = dict(d=24.0, t=2.0, hole_d=2.4, slot=(8.5, 6.0))   # M2 x 6 into the cradle's inserts; the slot along x
CAP_FLANGE_D, CAP_FLANGE_T = 24.0, 3.0   # 26 before 2026-12-01: 24 leaves 1.8 of wood round it
LED_D, LED_RIM_D, LED_LEN = 5.0, 5.3, 8.6   # standard 5 mm through-hole
LED_BASE_Z = ARM_T + CUP_FLOOR - LED_TIP_BELOW - LED_LEN   # -2.4: the rim sits inside the cap's flange
                                                           # (ARM_T - 8.0, dome 1.9 off the stone, before 2026-12-06)

ARMS = (
    ("arm_straight_R", "straight", +1, "green"),
    ("arm_straight_L", "straight", -1, "yellow"),
    ("arm_diagonal_R", "diagonal", +1, "pink"),
    ("arm_diagonal_L", "diagonal", -1, "gray"),
)

# --- Star and moons, on the eye's motor block. No LED behind these. --------
CREST_FILE = "crest_layout.json"   # written by software/utilities/crest_layout.py; see README
EYE_BLOCK_Z = 17.0     # native z of the frame's flat face over the block, as v63 has it
CREST_GAP = 0.05       # a stone off its pocket floor: touching faces read as a clash
FRONT_NAME = "eye_front (oak)"    # one wooden piece: the ring the eye pivots in, the block, the plate
FRONT_CHAMFER = 1.5    # Kai, 2026-12-01: "chamfer the front plate of the eye"; as the hubs. README, "Chamfered front"
FRONT_CHAMFER_LOW = 1.0   # the shoulders and the ring's outer edge: the most Fusion takes chained to the plate's
FRONT_CHAMFER_LAND = 0.3  # flat face kept between a chamfer and a counterbore's rim (the ring's lower pair sit 1.08 in)
FRONT_CHAMFER_R_OPEN = 30.0   # edges nearer the eye's axis are the opening (r 22-26.5), not the outline (r >= 33.7)
FRONT_OLD = ("eye_front_plate (PROPOSAL)", "eye_front_frame (PROPOSAL)", "eye_faceplate (PROPOSAL)")  # earlier passes
PLATE_BACK_Z = 13.5    # native z of the plate's underside where it stands out past the frame
THROUGH_Z0 = 1.15      # 'through': the overhang goes down to the frame's own rebate over the cover's lip
THROUGH_MIN_MM3 = 0.5  # 'through': a piece smaller than this is a sliver where two outlines graze
PLATE_WOOD_T = 6.0     # the plate over the block
CREST_FACE_Z = PLATE_BACK_Z + PLATE_WOOD_T   # the plate's face, which the pockets are cut from
FILL_Z0 = 10.0         # under the plate the front is filled down onto the frame from here: below every
                       # frame top it covers (11.6 at the least, on the top edge). README, "One piece".
FRONT_SRC = "Front frame"   # the linked body it starts as a copy of
PAD_RING = 30.25       # the eye's twelve M2 stone-holder pads: this radius, every 30 degrees
PADS_KEPT = ()         # all twelve filled: the rim has two real screws now (FRONT_SCREWS)
SHELL_SCREWS_V63 = ((26.0, 31.0), (26.0, -31.0), (59.0, 32.0), (59.0, -32.0))   # plugged, then moved
# each is plugged in two: the r 1.45 clearance from the split face, the r 2.6 counterbore (floor 11.0
# or 12.0) from z 10.5, both to 0.5 past the plate's seat. One wide plug reached the cover's lip.
V63_PLUG = (1.6, 2.75, 10.5, 0.5)
# The six M2.5 cap screws that hold the front to the back cover, from the front:
# (native x, y), length, native z of the counterbore's floor. Positions are crest_layout.py's SCREWS.
# Lengths are stock, with 4 mm or more of thread in the cover. README, "The screws".
FRONT_SCREWS = (
    ((62.0, 32.0), 20, 16.0), ((62.0, -32.0), 20, 16.0),      # top corners, through the plate
    ((19.5, 28.5), 20, 13.8), ((19.5, -28.5), 20, 13.8),      # shoulders, just under the plate
    ((-19.3, 23.0), 10, 5.8), ((-19.3, -23.0), 10, 5.8),      # the rim, 130 degrees from the block
)
FRONT_SCREW_CLR_R, FRONT_SCREW_CB_R = 1.6, 2.6    # M2.5 clearance at 3.2, so that the 1/8 in cutter
                                                  # drills it from one side (docs/front-milling.md); a cap head's counterbore
RELIEF_FILE = "front_relief.json"   # corner reliefs and the opening: software/utilities/front_relief.py, docs/front-relief.md
OPENING_RELIEF = True  # cut the opening's offset too: its knife edge becomes 1.2 mm of wood
PIVOT_FILE = "eye_pivot.json"       # the pitch pivot wholly printed: software/utilities/eye_pivot.py, docs/eye-pivot.md
SMOOTH_FILE = "front_smooth.json"   # the plate blended into the ring: software/utilities/front_smooth.py, README "Smooth"
SMOOTH_FACE_X = (12.0, 23.6)        # 'smooth': the ring's upper face lies within these x (v63's face, x 14.1..23.5)
SMOOTH_FACE_ZMIN = 14.5             # ... and reaches above this (the counterbore floors at 13.8 do not)
PIVOT_NAME = "eye_pivot_block (PROPOSAL)"
FRONT_PILOT_D = 2.1    # what the eye's cover needs under each, as a marker
SHOWN_NAME = "eye_shown (copies)"
SHOWN_SRC = ("Eyeball",)    # linked bodies copied here so that they can carry a look
STONE_EDGE_F = 0.15    # a stone's top edge is rounded by this much of its thickness, for the picture

# --- Things that are only shown --------------------------------------------
PENDANT_Y, PENDANT_Z = 75.0, -330.0     # roughly on the chest. Not a fitted place.
EAR_POS = (78.0, -6.0, -72.0)           # roughly the earlobe. Not a fitted place.


def _load_band_params():
    """The headband owns these numbers; take its copy if it can be read."""
    p = os.path.join(os.path.dirname(HERE), "headband", "stl", "v4_params.json")
    try:
        with open(p) as fh:
            d = json.load(fh)
    except Exception as exc:  # the file lives under iCloud; never hang the build on it
        return "v4_params.json not read (%s) - using the copies in this file" % exc
    g = globals()
    moved = []
    for k in ("HEAD_A", "HEAD_B", "BAND_T", "BAND_H", "PIVOT_BOSS_T", "CENTRE_PAD_T", "CENTRE_NOTCH_W", "WOOD_GAP",
              "WOOD_FLANGE_T", "WOOD_FLANGE_D", "WOOD_NOTCH"):
        if k in d and abs(float(d[k]) - g[k]) > 1e-9:
            moved.append("%s %s -> %s" % (k, g[k], d[k]))
            g[k] = float(d[k])
    return "band constants from v4_params.json" + (": " + ", ".join(moved) if moved else ", all as expected")


# ===========================================================================
# LOG, DOCUMENTS
# ===========================================================================

def log(msg):
    print(msg)
    try:
        with open(LOG_PATH, "a") as fh:
            fh.write("%s\n" % msg)
    except Exception:
        pass


def _app():
    return adsk.core.Application.get()


def _design(doc):
    return adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))


def find_open(name):
    docs = _app().documents
    for i in range(docs.count):
        if docs.item(i).name == name:
            return docs.item(i)
    return None


def _master_copy(doc):
    """(design, version, latest) if doc carries the master marker, else None. version and latest are None
    for a document never saved."""
    try:
        des = _design(doc)
    except RuntimeError:            # no design product (a drawing, say): itemByProductType raises
        return None
    if not des or not des.attributes.itemByName(MARK_GROUP, MARK_NAME):
        return None
    df = doc.dataFile
    if not df:
        return des, None, None
    try:
        latest = df.latestVersionNumber
    except RuntimeError:
        latest = None
    return des, df.versionNumber, latest


def find_master():
    """The one open master to build into, or (None, None) if none is open. Raises rather than guess.
    A document that links the master puts a second copy of it in app.documents, at the linked version,
    carrying the same marker (v13 beside the v14 tab, 2026-12-09). docs/handoff.md, "Which master a
    stage builds into"."""
    app = _app()
    act = app.activeDocument
    hit = act and _master_copy(act)
    if hit and hit[1] is not None and hit[2] is not None and hit[1] >= hit[2]:
        return act, hit[0]          # the usual case, without walking every document's products
    found = []
    docs = app.documents
    for i in range(docs.count):
        doc = docs.item(i)
        hit = _master_copy(doc)
        if hit:
            found.append((doc,) + hit)
    if not found:
        return None, None
    newest = max([v for (_d, _des, v, _l) in found if v is not None] or [0])
    live = [f for f in found
            if f[2] is None or (f[2] >= newest and (f[3] is None or f[2] >= f[3]))]
    if len(live) == 1 and "~recovered" not in live[0][0].name:
        return live[0][0], live[0][1]
    seen = "; ".join("'%s' v%s%s%s%s" % (d.name, v, "" if l is None else " of %s" % l,
                                         " modified" if d.isModified else "",
                                         " active" if act and d == act else "")
                     for (d, _des, v, l) in found)
    if not live:
        raise RuntimeError("only older versions of %s are open (%s): open the latest" % (DOC_NAME, seen))
    raise RuntimeError("can't tell which %s to build into (%s): activate it and run the stage again"
                       % (DOC_NAME, seen))


def need_master():
    doc, des = find_master()
    if not doc:
        raise RuntimeError("no open document carries %s/%s - run stage 'new'" % (MARK_GROUP, MARK_NAME))
    if _app().activeDocument.name != doc.name:
        doc.activate()
        adsk.doEvents()
    return doc, des


# ===========================================================================
# GEOMETRY HELPERS - temporary B-reps, in mm, in the band frame
# ===========================================================================

def _tbm():
    return adsk.fusion.TemporaryBRepManager.get()


def P(p):
    return adsk.core.Point3D.create(p[0] * MM, p[1] * MM, p[2] * MM)


def V(v):
    return adsk.core.Vector3D.create(v[0], v[1], v[2])


def vadd(a, b, k=1.0):
    return (a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2])


def vscale(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(a):
    n = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)
    return (a[0] / n, a[1] / n, a[2] / n)


def box_o(centre, ldir, wdir, length, width, height):
    """A box by its centre; its height runs along ldir x wdir."""
    obb = adsk.core.OrientedBoundingBox3D.create(
        P(centre), V(ldir), V(wdir), length * MM, width * MM, height * MM)
    return _tbm().createBox(obb)


def box_axis(x0, x1, y0, y1, z0, z1):
    return box_o(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (1, 0, 0), (0, 1, 0),
                 abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def cyl(p1, p2, r):
    return _tbm().createCylinderOrCone(P(p1), r * MM, P(p2), r * MM)


def cone(p1, r1, p2, r2):
    return _tbm().createCylinderOrCone(P(p1), r1 * MM, P(p2), r2 * MM)


def cylz(cx, cy, r, z0, z1):
    return cyl((cx, cy, z0), (cx, cy, z1), r)


def _bool(a, b, kind, what):
    if not _tbm().booleanOperation(a, b, kind):
        raise RuntimeError("boolean failed: %s" % what)


def sub(a, b, what="cut"):
    _bool(a, b, adsk.fusion.BooleanTypes.DifferenceBooleanType, what)


def add(a, b, what="join"):
    _bool(a, b, adsk.fusion.BooleanTypes.UnionBooleanType, what)


def isect(a, b, what="intersect"):
    _bool(a, b, adsk.fusion.BooleanTypes.IntersectionBooleanType, what)


def frame_matrix(origin, xa, za):
    """Local x and z given; y completes a right-handed set."""
    xa, za = unit(xa), unit(za)
    ya = cross(za, xa)
    m = adsk.core.Matrix3D.create()
    m.setWithCoordinateSystem(P(origin), V(xa), V(ya), V(za))
    return m


# ---------------------------------------------------------------------------
# The band's front, and the eye's frame
# ---------------------------------------------------------------------------

def band_circle():
    """The band's outer face at the forehead, as the ellipse's osculating circle.

    Returns (centre y, radius). Within the keystone plate it is the true face
    to 0.05 mm, which is what lets the grip be two coaxial cylinders.
    """
    r0 = HEAD_A * HEAD_A / HEAD_B
    return HEAD_B - r0, r0 + BAND_T


def band_outer(theta_deg, d):
    """A point d outside the head ellipse, on its true normal."""
    t = math.radians(theta_deg)
    px, py = HEAD_A * math.sin(t), HEAD_B * math.cos(t)
    nx, ny = HEAD_B * math.sin(t), HEAD_A * math.cos(t)
    n = math.hypot(nx, ny)
    return px + nx / n * d, py + ny / n * d


def theta_for_x(x, d):
    lo, hi = 0.0, 80.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if band_outer(mid, d)[0] < x:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def circle3(p1, p2, p3):
    ax, ay = p1
    bx, by = p2
    cx, cy = p3
    dd = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / dd
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / dd
    return ux, uy, math.hypot(ax - ux, ay - uy)


class Eye:
    """Where the eye module sits, and its native axes in the band frame."""

    def __init__(self):
        t = math.radians(EYE_TILT)
        c, s = math.cos(t), math.sin(t)
        self.l = (0.0, -s, c)    # native +x: up the module
        self.a = (1.0, 0.0, 0.0)  # native +y: across
        self.f = (0.0, c, s)     # native +z: out of the face
        self.y_roof = HEAD_B + BAND_T + CENTRE_PAD_T + SADDLE_ROOF   # the saddle's roof over pod_bias
        self.yf0 = self.y_roof - EYE_SINK                            # the mount plane
        if EYE_SINK and EYE_TILT:
            raise RuntimeError("the pocket (EYE_SINK) is drawn for EYE_TILT 0 only")
        self.zm = EYE_RING_Z - PLATE_T          # the mount plane, native z
        k = (EYE_Z0 + self.zm * s) / c
        pm = (0.0, self.yf0, 0.0)               # a point on the mount plane
        self.c = vadd(vadd(pm, self.f, -self.zm), self.l, k)

    def pt(self, xn, yn, zn):
        return vadd(vadd(vadd(self.c, self.l, xn), self.a, yn), self.f, zn)

    def box(self, xn0, xn1, yn0, yn1, zn0, zn1):
        return box_o(self.pt((xn0 + xn1) / 2, (yn0 + yn1) / 2, (zn0 + zn1) / 2),
                     self.l, self.a, abs(xn1 - xn0), abs(yn1 - yn0), abs(zn1 - zn0))

    def matrix(self):
        m = adsk.core.Matrix3D.create()
        m.setWithCoordinateSystem(P(self.c), V(self.l), V(self.a), V(self.f))
        return m


def eye_back_z(xn):
    """Native z of the eye cover's rear face on the forehead arc."""
    return EYE_BACK_CZ + math.sqrt(EYE_BACK_R ** 2 - (xn - EYE_BACK_CX) ** 2)


def tab_xn():
    """The straight arms' tab centre, as a native x of the eye."""
    return TAB_ZC - EYE_Z0


# ===========================================================================
# COMPONENTS
# ===========================================================================

def drop(root, name):
    names = (name, RENAMED_2026_12_10.get(name))       # and its name from before the 2026-12-10 clean-up
    for i in reversed(range(root.occurrences.count)):
        o = root.occurrences.item(i)
        if o.component.name in names:
            o.deleteMe()


def new_part(root, name, bodies, names, matrix=None):
    """A component holding temporary bodies, in a base feature."""
    drop(root, name)
    occ = root.occurrences.addNewComponent(matrix if matrix else adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = name
    bf = comp.features.baseFeatures.add()
    bf.startEdit()
    for b in bodies:
        comp.bRepBodies.add(b, bf)
    bf.finishEdit()
    for i, n in enumerate(names):
        comp.bRepBodies.item(i).name = n
    return occ


def report(occ):
    comp = occ.component
    for i in range(comp.bRepBodies.count):
        b = comp.bRepBodies.item(i)
        bb = b.boundingBox
        log("   %-22s %-26s %7.3f cm3  lumps %d  %5.1f x %5.1f x %5.1f mm" % (
            comp.name, b.name, b.volume, b.lumps.count,
            (bb.maxPoint.x - bb.minPoint.x) * 10, (bb.maxPoint.y - bb.minPoint.y) * 10,
            (bb.maxPoint.z - bb.minPoint.z) * 10))


# ===========================================================================
# STAGE: new - the document itself
# ===========================================================================

def stage_new():
    doc, des = find_master()
    if doc:
        log("master already exists: %s (saved %s)" % (doc.name, doc.isSaved))
        return
    src = find_open(SRC_HEADBAND)
    if not src:
        raise RuntimeError("open '%s' first - the master is saved beside it" % SRC_HEADBAND)
    folder = src.dataFile.parentFolder
    doc = _app().documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    des = _design(doc)
    des.designType = adsk.fusion.DesignTypes.ParametricDesignType
    des.attributes.add(MARK_GROUP, MARK_NAME, "1")
    adsk.doEvents()
    try:
        ok = doc.saveAs(DOC_NAME, folder,
                        "Master assembly: headband, eye and pendant linked; saddle, arms and stones built by hardware/cad/master/fusion_master.py",
                        "")
    except RuntimeError as exc:
        # Fusion raises "3 : failed to find product" out of a scripted save even
        # when the save goes through. isSaved is the truth; the exception is not.
        adsk.doEvents()
        ok = doc.isSaved
        if not ok:
            raise
        log("saveAs raised (%s) but the document is saved" % str(exc).strip())
    log("created '%s' in %s / %s: saveAs %s" % (DOC_NAME, folder.parentProject.name, folder.name, ok))


# ===========================================================================
# STAGE: links - the three documents that already exist
# ===========================================================================

def _linked(root):
    out = {}
    for i in range(root.occurrences.count):
        o = root.occurrences.item(i)
        if o.isReferencedComponent:
            out[o.documentReference.dataFile.name] = o
    return out


def pendant_matrix():
    # pendant native: x across, y up its length, z out of its face.
    m = adsk.core.Matrix3D.create()
    m.setWithCoordinateSystem(P((0.0, PENDANT_Y, PENDANT_Z)), V((-1, 0, 0)), V((0, 0, 1)), V((0, 1, 0)))
    return m


def stage_links():
    doc, des = need_master()
    if not doc.isSaved:
        raise RuntimeError("the master has never been saved; a reference cannot be inserted into it")
    root = des.rootComponent
    have = _linked(root)
    plan = ((SRC_HEADBAND, adsk.core.Matrix3D.create()),
            (SRC_EYE, Eye().matrix()),
            (SRC_PENDANT, pendant_matrix()))
    for name, m in plan:
        if name in have:
            log("link %-22s already present (version %s)" % (name, have[name].documentReference.version))
            continue
        src = find_open(name)
        if not src:
            raise RuntimeError("'%s' must be open to be inserted" % name)
        occ = root.occurrences.addByInsert(src.dataFile, m, True)
        if not occ:
            raise RuntimeError("insert of '%s' failed" % name)
        log("link %-22s inserted, version %s%s" % (
            name, occ.documentReference.version,
            "  (it has UNSAVED edits that are not in this version)" if src.isModified else ""))
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()


FOLLOW_EYE = (FRONT_NAME, "eye_shown (copies)", "star_and_moons", "eye_cover_pilots front (PROPOSAL)",
              "eye_pivot_block (PROPOSAL)", "eye_back (PROPOSAL)",
              "eye_back_wood (oak)", "eye_back_cup (oak)", "eye_pitch_seat (PLA)",
              "eye_backplate_alu (2.0)", "eye_gimbal_print (PLA)",
              "eye_drive_alu (2.0)", "eye_click_pins (PETG)", "eye_yaw_rod_bolted (PLA + M2)") + tuple(RENAMED_2026_12_10.values())   # fixed in the eye's frame and slow to rebuild: place carries them


def stage_place():
    """Re-seat the eye and the pendant after EYE_Z0 / EYE_TILT / EYE_SINK / PENDANT_* move.

    When the eye only slides (no turn), the parts in FOLLOW_EYE slide with it,
    so the eight frontplate steps need not run again. Anything that turns the
    eye raises instead: then they have to be rebuilt."""
    doc, des = need_master()
    root = des.rootComponent
    have = _linked(root)
    if SRC_EYE in have:
        old, new = have[SRC_EYE].transform2, Eye().matrix()
        o0, x0, y0, z0 = old.getAsCoordinateSystem()
        o1, x1, y1, z1 = new.getAsCoordinateSystem()
        if not (x0.isEqualTo(x1) and y0.isEqualTo(y1) and z0.isEqualTo(z1)):
            raise RuntimeError("the eye turns, not only slides: rebuild the FOLLOW_EYE parts instead")
        d = o0.vectorTo(o1)
        if d.length > 1e-7:
            for i in range(root.occurrences.count):
                o = root.occurrences.item(i)
                if o.component.name in FOLLOW_EYE:
                    m = o.transform2
                    t = m.translation
                    t.add(d)
                    m.translation = t
                    o.transform2 = m
                    log("   %s slid %.3f mm with the eye" % (o.component.name, d.length * 10))
        log("   eye centre moves by (%.3f, %.3f, %.3f) mm" % (d.x * 10, d.y * 10, d.z * 10))
    for name, m in ((SRC_EYE, Eye().matrix()), (SRC_PENDANT, pendant_matrix())):
        if name in have:
            have[name].transform2 = m
            log("placed %s" % name)
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()


# ===========================================================================
# STAGE: head - a reference solid, so the thing can be seen on a head
# ===========================================================================

def crown_scale(z_head):
    return max(0.0, 1.0 - min(1.0, (abs(z_head) / HEAD_C) ** HEAD_N)) ** (1.0 / HEAD_N)


def stage_head():
    doc, des = need_master()
    root = des.rootComponent
    g0 = crown_scale(BAND_Z)
    levels = [-45.0 + 6.0 * i for i in range(29)] + [HEAD_C - 2.0, HEAD_C - 0.6]
    levels = sorted(z for z in levels if z < HEAD_C)
    head = None
    for z1, z2 in zip(levels[:-1], levels[1:]):
        g1, g2 = crown_scale(z1) / g0, crown_scale(z2) / g0
        seg = _tbm().createEllipticalCylinderOrCone(
            P((0, 0, z1 - BAND_Z)), HEAD_B * g1 * MM, HEAD_A * g1 * MM,
            P((0, 0, z2 - BAND_Z)), HEAD_B * g2 * MM, V((0, 1, 0)))
        if head is None:
            head = seg
        else:
            add(head, seg, "head slice at %.0f" % z1)
    occ = new_part(root, "head (reference)", [head], ["head model - not a part"])
    occ.component.bRepBodies.item(0).opacity = 0.35
    report(occ)


# ===========================================================================
# STAGE: saddle
# ===========================================================================

def saddle_body():
    e = Eye()
    cy, r_out = band_circle()
    hz = BAND_H / 2 + WOOD_GAP + WOOD_FLANGE_T
    grip = BAND_H / 2 + WOOD_GAP

    body = box_axis(-SADDLE_XL, SADDLE_XL, 55.0, e.y_roof + 40.0, -hz, hz)

    def block(y0=None):
        """The pocket's block over pod_bias's notch: it keeps the roof while the eye sinks round it.
        y0 is where it starts at the back: for the ramp relief it runs right through the saddle, or the
        relief cuts a wedge behind the block's top edge (2026-12-01 review)."""
        w = CENTRE_NOTCH_W / 2 + POCKET_KEY_WALL
        return box_axis(-w, w, e.yf0 - 1.0 if y0 is None else y0, e.y_roof, -hz - 1.0, hz + 1.0)

    # the front: everything forward of the mount plane goes, except the block, which stands to the roof
    front = e.box(-300, 300, -300, 300, e.zm, e.zm + 200)
    if EYE_SINK:
        sub(front, block(), "the pocket's block stays")
    sub(body, front, "front face")

    # --- the land under the 2.0 eye back plate: its ring and ears, within the saddle ----------------------
    xr = EYE_RAMP_XN - 0.4                       # the 2.0 plate's top edge, -7.8 (tools/eye_backplate_alu.py)
    land = cyl(e.pt(0, 0, e.zm - 0.01), e.pt(0, 0, e.zm + LAND_T), EYE_DISC_R)
    isect(land, e.box(-80, xr, -80, 80, e.zm - 1, e.zm + LAND_T + 1), "the land: below the plate's top edge")
    sub(land, cyl(e.pt(0, 0, e.zm - 1), e.pt(0, 0, e.zm + LAND_T + 1), EYE_WINDOW_R), "the land: the window")
    for sgn in (+1, -1):
        add(land, e.box(tab_xn() - TAB_H / 2 - 0.9, xr, sgn * 26.0, sgn * SADDLE_XL, e.zm - 0.01, e.zm + LAND_T),
            "the land: under the ear")
    isect(land, box_axis(-SADDLE_XL, SADDLE_XL, 55.0, e.y_roof + 40.0, -hz, hz), "the land: within the saddle")
    add(body, land, "the land")
    for (px, py) in PLATE_SCREWS:                # the button heads behind the plate (the lower two miss the saddle)
        sub(body, cyl(e.pt(px, py, e.zm + LAND_T + 1.0), e.pt(px, py, e.zm + LAND_T - HEAD_POCKET[1]),
                      HEAD_POCKET[0]), "button head pocket")

    # --- the grip: a channel over the band's keystone plate -------------
    zone = box_axis(-SADDLE_XC, SADDLE_XC, 0, 250, -60, 60)
    t = cylz(0, cy, r_out - WOOD_FLANGE_D, -60, 60)
    isect(t, zone)
    sub(body, t, "behind the flanges")
    t = cylz(0, cy, r_out + SEAT_GAP, -grip, grip)
    isect(t, _tbm().copy(zone))
    sub(body, t, "band channel")

    # --- the lobes: only clearance to the band's arches -----------------
    d = BAND_T + LOBE_GAP
    xs = (SADDLE_XC, (SADDLE_XC + SADDLE_XL) / 2, SADDLE_XL + 1.0)
    cx1, cy1, r1 = circle3(*[band_outer(theta_for_x(x, d), d) for x in xs])
    worst = 1e9
    for i in range(101):
        x = SADDLE_XC + (SADDLE_XL + 1.0 - SADDLE_XC) * i / 100.0
        px, py = band_outer(theta_for_x(x, BAND_T), BAND_T)
        worst = min(worst, r1 - math.hypot(px - cx1, py - cy1))
    if worst < 0.25:
        raise RuntimeError("lobe relief only clears the band by %.2f mm" % worst)
    for sgn in (+1, -1):
        zone = box_axis(sgn * SADDLE_XC, sgn * (SADDLE_XL + 2), 0, 250, -60, 60)
        t = cylz(sgn * cx1, cy1, r1, -60, 60)
        isect(t, zone)
        sub(body, t, "lobe relief")

    # --- pod_bias: a flat, keyed notch on its pad, closed at the top ------
    # The centre electrode is fixed: no boss, no bolt. The saddle's roof clamps
    # the pad, and the two band bolts do the clamping. docs/eye-back.md
    floor = HEAD_B + BAND_T + CENTRE_PAD_T
    sub(body, box_axis(-CENTRE_NOTCH_W / 2, CENTRE_NOTCH_W / 2, 0, floor, -60, grip), "pod_bias notch")
    sub(body, box_axis(-1.5, 1.5, 0, floor + 1.0, -60, -grip), "pod_bias lead")

    # --- two M3 x 8 countersunk into square nuts in the band's own nut lane
    phi = BOLT_S / r_out
    for sgn in (+1, -1):
        dx, dy = sgn * math.sin(phi), math.cos(phi)

        def on_axis(r, dx=dx, dy=dy):
            return (dx * r, cy + dy * r, 0.0)

        sub(body, cyl(on_axis(r_out - 12), on_axis(r_out + 60), 1.7), "band bolt")
        sub(body, cone(on_axis(r_out + BOLT_UNDER - 1.56), 1.7, on_axis(r_out + BOLT_UNDER), 3.0),
            "band bolt countersink")
        sub(body, cyl(on_axis(r_out + BOLT_UNDER), on_axis(r_out + 60), 3.2), "band bolt head room")

    # --- the eye cover's back falls away above the ring: stay behind it --
    k = 1.0 / math.sqrt(EYE_RAMP_RUN ** 2 + 1.0)
    along = vadd(vscale(e.l, EYE_RAMP_RUN * k), e.f, -k)       # down the ramp
    normal = vadd(vscale(e.l, k), e.f, EYE_RAMP_RUN * k)       # out of it, forward
    p0 = e.pt(EYE_RAMP_XN, 0.0, eye_back_z(EYE_RAMP_XN) - RAMP_CLEAR)
    ramp = box_o(vadd(p0, normal, 50.0), along, e.a, 400.0, 400.0, 100.0)
    if EYE_SINK:    # the block is inside the cover's window, where there is no cover to stay behind
        sub(ramp, block(y0=50.0), "the ramp relief stays off the block, front to back")
    sub(body, ramp, "eye ramp relief")

    # --- lower half of each lobe: the straight arm's tab, under the ear --
    xn = tab_xn()
    for sgn in (+1, -1):
        # the wing's side plate, between the ear and the tab, out through the saddle's bottom
        sub(body, e.box(-hz - 2.0 - EYE_Z0, SIDE_Z[1] + SIDE_CLEAR - EYE_Z0,
                        sgn * (SIDE_X[0] - SIDE_CLEAR), sgn * (SADDLE_XL + 2),
                        e.zm - (SIDE_T - LAND_T), e.zm + LAND_T + 1.0), "side plate recess")
        sub(body, e.box(xn - TAB_H / 2 - 0.1, xn + TAB_H / 2 + 0.1,
                        sgn * TAB_X0, sgn * (SADDLE_XL + 2),
                        e.zm - TAB_RECESS, e.zm + LAND_T + 1.0), "tab recess")
        # The ray starts to swing 0.5 mm before the tab ends and stands 0.1 mm
        # above the recess there. At 2 mm thick that was under the check's
        # threshold; at 4 mm it is not. The last millimetre of the recess is
        # opened by 0.3 each way.
        sub(body, e.box(xn - TAB_H / 2 - 0.4, xn + TAB_H / 2 + 0.4,
                        sgn * (SADDLE_XL - 1.0), sgn * (SADDLE_XL + 2),
                        e.zm - TAB_RECESS, e.zm + LAND_T + 1.0), "where the ray starts to swing")
        for y in EAR_Y:
            sub(body, cyl(e.pt(xn, sgn * y, e.zm - 11.0), e.pt(xn, sgn * y, e.zm + LAND_T + 1.0),
                          PILOT_D / 2), "ear pilot")

    # --- upper half of each lobe: a 45 degree facet for the diagonal arm -
    for sgn in (+1, -1):
        xa, za, o = facet_frame(e, sgn)
        mid = vadd(o, xa, FACET_C * math.sqrt(2) / 2)
        top = hz + 1.0
        h = top - FACET_Z0
        centre = vadd(vadd(mid, e.l, -0.3 + h / 2), za, 30.0)
        sub(body, box_o(centre, xa, e.l, 80.0, h, 60.0), "facet")
        for (hx, hv) in DTAB_HOLES:
            p = vadd(vadd(o, xa, hx), e.l, hv)
            sub(body, cyl(vadd(p, za, 1.0), vadd(p, za, -9.0), PILOT_D / 2), "facet pilot")
    return body


def facet_frame(e, sgn):
    """Diagonal arm's local x (along the facet, outward and back), its normal,
    and its origin: the facet's front end, at the foot of the tab."""
    xa = unit(vadd(vscale(e.a, sgn), e.f, -1.0))
    za = unit(vadd(vscale(e.a, sgn), e.f, 1.0))
    o = e.pt(FACET_Z0 + 0.3 - EYE_Z0, sgn * (SADDLE_XL - FACET_C), e.zm)
    return xa, za, o


def stage_saddle():
    doc, des = need_master()
    occ = new_part(des.rootComponent, "eye_saddle", [saddle_body()], ["eye_saddle (PLA)"])
    report(occ)


# ===========================================================================
# STAGE: backplate
# ===========================================================================

def backplate_bodies():
    e = Eye()
    z0, z1 = e.zm, EYE_RING_Z + 1.0     # built over-thick, then seated on the arc
    xn = tab_xn()
    plate = cyl(e.pt(0, 0, z0), e.pt(0, 0, z1), EYE_DISC_R)
    isect(plate, e.box(-80, EYE_RAMP_XN, -80, 80, z0 - 1, z1 + 1), "below the ramp only")
    for sgn in (+1, -1):
        add(plate, e.box(xn - TAB_H / 2 - 0.9, min(xn + TAB_H / 2 + 0.9, EYE_RAMP_XN),
                         sgn * 26.0, sgn * SADDLE_XL, z0, z1), "ear")
    # The seat: whatever is inside the cover's own forehead arc, and no more.
    isect(plate, cyl(e.pt(EYE_BACK_CX, -300, EYE_BACK_CZ), e.pt(EYE_BACK_CX, 300, EYE_BACK_CZ),
                      EYE_BACK_R - PLATE_SEAT_GAP), "seat on the forehead arc")
    if EYE_SINK:
        # the pocket: the membrane over the window goes, so the plate is a ring with ears; the saddle's
        # block stands into the window, and the ring's rear face is let back where pod_bias's rib passes
        window = cyl(e.pt(0, 0, z0 - 1), e.pt(0, 0, z1 + 1), EYE_WINDOW_R)
        # ... but each M2.5 countersink keeps the rear PLATE_RELIEF of membrane round it, as it had before,
        # or its wall to the window is 1.05 (2026-12-01 review). Only that depth: the gimbal works above it.
        for (px, py) in PLATE_SCREWS:
            sub(window, cyl(e.pt(px, py, z0 - 2), e.pt(px, py, z0 + PLATE_RELIEF), SCREW_BOSS_R),
                "membrane kept round an M2.5")
        sub(plate, window, "window open")
        hz = BAND_H / 2 + WOOD_GAP + WOOD_FLANGE_T
        sub(plate, e.box(-80, -hz - EYE_Z0, -RING_RELIEF[1], RING_RELIEF[1], z0 - 1, z0 + RING_RELIEF[0]),
            "ring relief over pod_bias's rib")
    else:
        sub(plate, cyl(e.pt(0, 0, EYE_RING_Z - PLATE_RELIEF), e.pt(0, 0, z1 + 1), EYE_WINDOW_R), "window relief")
    pilots = []
    for (px, py) in PLATE_SCREWS:
        zb = eye_back_z(px)
        sub(plate, cyl(e.pt(px, py, z0 - 1), e.pt(px, py, z1 + 1), 1.4), "M2.5 clearance")
        sub(plate, cone(e.pt(px, py, z0 - 0.01), 2.75, e.pt(px, py, z0 + 1.35), 1.4), "M2.5 countersink")
        pilots.append(cyl(e.pt(px, py, zb), e.pt(px, py, zb + COVER_PILOT[1]), COVER_PILOT[0] / 2))
    for sgn in (+1, -1):
        for y in EAR_Y:
            sub(plate, cyl(e.pt(xn, sgn * y, z0 - 1), e.pt(xn, sgn * y, z1 + 1), 1.7), "ear hole")
    return plate, pilots


def stage_backplate():
    doc, des = need_master()
    root = des.rootComponent
    plate, pilots = backplate_bodies()
    occ = new_part(root, "eye_backplate", [plate], ["eye_backplate (PLA)"])
    report(occ)
    occ = new_part(root, "eye_cover_pilots (PROPOSAL)", pilots,
                   ["pilot %d: %.1f x %.1f deep" % (i + 1, COVER_PILOT[0], COVER_PILOT[1]) for i in range(4)])
    report(occ)


# ===========================================================================
# STAGE: arms
# ===========================================================================

def arm_layout(kind):
    """Canonical outline numbers, x outward along the tab and v up."""
    if kind == "straight":
        tab = (0.0, TAB_L, -TAB_H / 2, TAB_H / 2)
        holes = tuple((y - TAB_X0, 0.0) for y in EAR_Y)
        start, ang = (TAB_L - 1.5, 0.0), 0.0
        s_ring = STRAIGHT_RING_X - TAB_X0 - start[0]
    else:
        tab = DTAB
        holes = DTAB_HOLES
        start, ang = DIAG_START, math.radians(45.0)
        s_ring = DIAG_LEN
    ring = (start[0] + s_ring * math.cos(ang), start[1] + s_ring * math.sin(ang))
    return tab, holes, start, ang, s_ring, ring


def arm_frame(kind, side):
    """Local x, local z (the engraved face's normal) and origin of one arm."""
    e = Eye()
    if kind == "straight":
        xa, za = vscale(e.a, side), e.f
        o = e.pt(tab_xn(), side * TAB_X0, e.zm - (SIDE_T - LAND_T) - ARM_T)   # behind the wing's side plate
    else:
        xa, za, o = facet_frame(e, side)
    return xa, za, o


def ray_width(u):
    return RAY_W_ROOT * (1 - u) + RAY_W_TIP * u - RAY_WAIST * math.sin(math.pi * u) ** 2


def ray_centre(length, u):
    env = math.sin(math.pi * u) ** 0.8 if 0.0 < u < 1.0 else 0.0
    return (length * u, RAY_AMP * math.sin(RAY_WAVES * 2 * math.pi * u) * env)


def ray_points(length, n=30):
    """Centreline and both edges of one ray, s along it and v across."""
    c = [ray_centre(length, i / float(n)) for i in range(n + 1)]
    up, lo, tan = [], [], []
    for i in range(n + 1):
        a, b = c[max(i - 1, 0)], c[min(i + 1, n)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        h = math.hypot(tx, ty)
        tx, ty = tx / h, ty / h
        u = i / float(n)
        w = ray_width(u)
        up.append((c[i][0] - ty * w / 2, c[i][1] + tx * w / 2))
        lo.append((c[i][0] + ty * w / 2, c[i][1] - tx * w / 2))
        tan.append((tx, ty))
    return c, up, lo, tan


def _thin(pts, hw):
    """A line drawn as the closed outline of a groove 2*hw wide."""
    n = len(pts)
    left, right = [], []
    for i in range(n):
        a, b, c = pts[max(i - 1, 0)], pts[i], pts[min(i + 1, n - 1)]
        d1 = (b[0] - a[0], b[1] - a[1]) if i > 0 else (c[0] - b[0], c[1] - b[1])
        d2 = (c[0] - b[0], c[1] - b[1]) if i < n - 1 else d1
        h1, h2 = math.hypot(*d1), math.hypot(*d2)
        n1 = (-d1[1] / h1, d1[0] / h1)
        n2 = (-d2[1] / h2, d2[0] / h2)
        m = (n1[0] + n2[0], n1[1] + n2[1])
        ml = math.hypot(*m)
        m = (m[0] / ml, m[1] / ml) if ml > 1e-9 else n1
        k = hw / max(0.3, m[0] * n1[0] + m[1] * n1[1])   # mitre at a corner
        left.append((b[0] + m[0] * k, b[1] + m[1] * k))
        right.append((b[0] - m[0] * k, b[1] - m[1] * k))
    return left + right[::-1]


def engraving_polygons(length):
    """The pattern on one ray, as closed outlines in the ray's own (s, v).

    Two border lines, chevrons at the root, stars and crescents down the
    middle joined by a vine with a dot in each bend, and a small sunburst at
    the stone. Nothing overlaps anything else, so every outline is one sketch
    profile and one shallow cut. A V-bit traces the lines in one pass and
    clears the filled figures in two or three.
    """
    hw = ENGRAVE_W / 2
    s_end = length - ENGRAVE_END

    def frame(s):
        u = s / length
        p = ray_centre(length, u)
        a, b = ray_centre(length, max(u - 1e-3, 0.0)), ray_centre(length, min(u + 1e-3, 1.0))
        tx, ty = b[0] - a[0], b[1] - a[1]
        h = math.hypot(tx, ty)
        return p, (tx / h, ty / h), ray_width(u) / 2 - ENGRAVE_BORDER - 0.7

    def put(s, pts):
        p, (tx, ty), _h = frame(s)
        return [(p[0] + tx * a - ty * b, p[1] + ty * a + tx * b) for (a, b) in pts]

    def across(s, d):
        p, (tx, ty), _h = frame(s)
        return (p[0] - ty * d, p[1] + tx * d)

    out = []

    # borders
    n = 48
    for side in (+1, -1):
        path = []
        for i in range(n + 1):
            s = ENGRAVE_S0 + (length - 2.0 - ENGRAVE_S0) * i / n
            path.append(across(s, side * (ray_width(s / length) / 2 - ENGRAVE_BORDER)))
        out.append(_thin(path, hw))

    # chevrons, pointing out along the ray
    s = ENGRAVE_S0 + 1.2
    for _ in range(3):
        h = frame(s)[2]
        out.append(_thin(put(s, [(0.0, h), (1.6, 0.0), (0.0, -h)]), hw))
        s += 1.4
    s_free = s + 1.0          # where the middle of the ray is free again

    # the sunburst at the stone: a dot and five rays back toward the hub
    h = frame(s_end)[2]
    out.append(put(s_end, [(0.6 * math.cos(t), 0.6 * math.sin(t))
                           for t in [2 * math.pi * k / 12 for k in range(12)]]))
    fan_reach = 0.0
    for deg, nominal in ((0, 6.5), (20, 5.0), (-20, 5.0), (40, 3.5), (-40, 3.5)):
        t = math.radians(deg)
        ln = nominal if deg == 0 else min(nominal, (h - 0.2) / abs(math.sin(t)) - 1.4)
        if ln < 1.0:
            continue
        fan_reach = max(fan_reach, (1.4 + ln) * math.cos(t))
        # laid out along the ray's own curve, so a long one cannot wander into a border
        out.append(_thin([across(s_end - r * math.cos(t), r * math.sin(t))
                          for r in [1.4 + ln * k / 6.0 for k in range(7)]], hw))
    s_fan = s_end - fan_reach - 1.0

    # stars and crescents down the middle
    spots = []
    s = s_free + 4.0
    kind = 0
    while s + 3.4 <= s_fan - 3.0:
        spots.append((s, kind % 2))
        s += 10.0
        kind += 1
    stops = [(s_free, 0.0)]
    for (s, kind) in spots:
        h = frame(s)[2]
        if kind == 0:
            rl, rc = 2.6, min(h, 2.0)
            ri = 0.38 * min(rl, rc)
            pts = []
            for k in range(8):
                t = math.pi * k / 4
                r = (rl if k % 4 == 0 else rc) if k % 2 == 0 else ri
                pts.append((r * math.cos(t), r * math.sin(t)))
            half = rl
        else:
            r1 = min(0.9 * h, 1.7)
            r2, dx = 0.8 * r1, 0.5 * r1
            xi = (dx * dx + r1 * r1 - r2 * r2) / (2 * dx)
            yi = math.sqrt(r1 * r1 - xi * xi)
            t1, t2 = math.atan2(yi, xi), math.atan2(yi, xi - dx)
            pts = [(r1 * math.cos(t1 + (2 * math.pi - 2 * t1) * k / 14),
                    r1 * math.sin(t1 + (2 * math.pi - 2 * t1) * k / 14)) for k in range(15)]
            pts += [(dx + r2 * math.cos(2 * math.pi - t2 - (2 * math.pi - 2 * t2) * k / 10),
                     r2 * math.sin(2 * math.pi - t2 - (2 * math.pi - 2 * t2) * k / 10)) for k in range(1, 10)]
            half = r1
        out.append(put(s, pts))
        stops.append((s, half))
    stops.append((s_fan, 0.0))

    # the vine between them, with a dot in each bend
    for (sa, ha), (sb, hb) in zip(stops[:-1], stops[1:]):
        s0, s1 = sa + ha + 0.6, sb - hb - 0.6
        if s1 - s0 < 3.0:
            continue
        waves = max(1, int(round((s1 - s0) / 6.0)))
        m = 16 * waves
        path = []
        for i in range(m + 1):
            tau = i / float(m)
            s = s0 + (s1 - s0) * tau
            amp = 0.5 * frame(s)[2]
            path.append(across(s, amp * math.sin(2 * math.pi * waves * tau) * math.sin(math.pi * tau) ** 0.5))
        out.append(_thin(path, hw))
        for k in range(2 * waves):
            tau = (k + 0.5) / (2.0 * waves)
            s = s0 + (s1 - s0) * tau
            h = frame(s)[2]
            if h < 1.2:
                continue
            side = -1.0 if k % 2 == 0 else 1.0
            c = across(s, side * 0.62 * h)
            out.append([(c[0] + 0.42 * math.cos(t), c[1] + 0.42 * math.sin(t))
                        for t in [2 * math.pi * j / 10 for j in range(10)]])
    return out


def _extrude(comp, prof, dist, op, start=0.0, bodies=None):
    ext = comp.features.extrudeFeatures
    inp = ext.createInput(prof, op)
    if start:
        inp.startExtent = adsk.fusion.OffsetStartDefinition.create(
            adsk.core.ValueInput.createByReal(start * MM))
    inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal(dist * MM))
    if bodies:
        inp.participantBodies = bodies
    return ext.add(inp)


def _all_profiles(sketch):
    coll = adsk.core.ObjectCollection.create()
    for i in range(sketch.profiles.count):
        coll.add(sketch.profiles.item(i))
    return coll


def _decimate(pts, tol=0.02):
    """A closed loop with fewer points: none dropped that the outline needs to stay within tol."""
    n = len(pts)
    keep, i = [0], 0
    while i < n - 1:
        j = i + 1
        while j + 1 < n:
            ax, ay = pts[i][0], pts[i][1]
            dx, dy = pts[j + 1][0] - ax, pts[j + 1][1] - ay
            length = math.hypot(dx, dy) or 1e-9
            if max(abs((p[0] - ax) * dy - (p[1] - ay) * dx) / length for p in pts[i + 1:j + 1]) > tol:
                break
            j += 1
        keep.append(j)
        i = j
    return [pts[k] for k in keep]


def _polyline(sk, pts3d):
    """A closed run of straight sketch lines through the points, sharing end points."""
    lines = sk.sketchCurves.sketchLines
    first = prev = None
    for k in range(1, len(pts3d)):
        ln = lines.addByTwoPoints(pts3d[k - 1] if prev is None else prev.endSketchPoint, pts3d[k])
        first = first or ln
        prev = ln
    lines.addByTwoPoints(prev.endSketchPoint, first.startSketchPoint)


def _artwork():
    with open(os.path.join(HERE, DESIGN_FILE)) as fh:
        return json.load(fh)


def _even_profiles(sk, owner, nesting):
    """The profiles to cut: those whose outer loop is an outline with an even nesting count.
    An odd one is an island of uncut material inside a ring. owner maps a drawn point to its
    outline. Returns (profiles, how many outlines Fusion found)."""
    coll = adsk.core.ObjectCollection.create()
    for i in range(sk.profiles.count):
        pr = sk.profiles.item(i)
        outer = [lp for lp in pr.profileLoops if lp.isOuter][0]
        g = outer.profileCurves.item(0).sketchEntity.startSketchPoint.geometry
        k = owner.get((round(g.x, 5), round(g.y, 5)))
        if k is None:
            raise RuntimeError("%s: a profile's outline could not be matched to what was drawn" % sk.name)
        if nesting[k] % 2 == 0:
            coll.add(pr)
    return coll, sk.profiles.count


def build_arm(root, name, kind, side):
    tab, holes, start, ang, s_ring, ring = arm_layout(kind)
    xa, za, o = arm_frame(kind, side)
    drop(root, name)
    occ = root.occurrences.addNewComponent(frame_matrix(o, xa, za))
    comp = occ.component
    comp.name = name
    sgn = -side  # local y is down on a _R arm and up on an _L one: mirror images
    ca, sa = math.cos(ang), math.sin(ang)
    new_body = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    cut = adsk.fusion.FeatureOperations.CutFeatureOperation

    def sp(x, v):
        return adsk.core.Point3D.create(x * MM, sgn * v * MM, 0.0)

    def on_ray(s, v):
        return sp(start[0] + s * ca - v * sa, start[1] + s * sa + v * ca)

    xy = comp.xYConstructionPlane

    sk = comp.sketches.add(xy)
    sk.name = "tab"
    sk.sketchCurves.sketchLines.addTwoPointRectangle(sp(tab[0], tab[2]), sp(tab[1], tab[3]))
    body = _extrude(comp, sk.profiles.item(0), ARM_T, new_body).bodies.item(0)

    c, up, lo, tan = ray_points(s_ring - RING_END)
    sk = comp.sketches.add(xy)
    sk.name = "ray outline"
    cu, cl = adsk.core.ObjectCollection.create(), adsk.core.ObjectCollection.create()
    for (s, v) in up:
        cu.add(on_ray(s, v))
    for (s, v) in lo:
        cl.add(on_ray(s, v))
    su = sk.sketchCurves.sketchFittedSplines.add(cu)
    sl = sk.sketchCurves.sketchFittedSplines.add(cl)
    sk.sketchCurves.sketchLines.addByTwoPoints(su.startSketchPoint, sl.startSketchPoint)
    sk.sketchCurves.sketchLines.addByTwoPoints(su.endSketchPoint, sl.endSketchPoint)
    if sk.profiles.count != 1:
        raise RuntimeError("%s: ray outline gave %d profiles, wanted 1" % (name, sk.profiles.count))
    ray = _extrude(comp, sk.profiles.item(0), ARM_T, new_body).bodies.item(0)

    sk = comp.sketches.add(xy)
    sk.name = "ring"
    sk.sketchCurves.sketchCircles.addByCenterRadius(sp(ring[0], ring[1]), RING_OD / 2 * MM)
    rng = _extrude(comp, sk.profiles.item(0), ARM_T, new_body).bodies.item(0)

    tools = adsk.core.ObjectCollection.create()
    tools.add(ray)
    tools.add(rng)
    ci = comp.features.combineFeatures.createInput(body, tools)
    ci.operation = adsk.fusion.FeatureOperations.JoinFeatureOperation
    ci.isKeepToolBodies = False
    comp.features.combineFeatures.add(ci)
    body = comp.bRepBodies.item(0)

    sk = comp.sketches.add(xy)
    sk.name = "bore and screw holes"
    sk.sketchCurves.sketchCircles.addByCenterRadius(sp(ring[0], ring[1]), RING_BORE / 2 * MM)
    for (hx, hv) in holes:
        sk.sketchCurves.sketchCircles.addByCenterRadius(sp(hx, hv), 1.7 * MM)
    _extrude(comp, _all_profiles(sk), ARM_T, cut, bodies=[body])

    # Engraving, on the +z face only. Design A: the suit figures, engravings/README.md.
    art = _artwork()["arms"].get(name) if ENGRAVING else None
    if art:
        if abs(art["length"] - (s_ring - RING_END)) > 1e-6:
            raise RuntimeError("%s: the engraving was drawn for a ray of %.3f, this one is %.3f" % (
                name, art["length"], s_ring - RING_END))
        polys, nesting, depth = art["polys"], art["nesting"], art["depth"]
    else:
        polys = engraving_polygons(s_ring - RING_END)
        nesting, depth = [0] * len(polys), ENGRAVE_D
    sk = comp.sketches.add(xy)
    sk.name = "engraving - front face only"
    sk.isComputeDeferred = True
    owner = {}
    for k, poly in enumerate(polys):
        pts = [on_ray(*p) for p in poly]
        _polyline(sk, pts)
        for p in pts:
            owner[(round(p.x, 5), round(p.y, 5))] = k
    sk.isComputeDeferred = False
    coll, found = _even_profiles(sk, owner, nesting)
    if found != len(polys):
        log("   %s: engraving drew %d outlines and Fusion found %d profiles" % (name, len(polys), found))
    v0 = body.volume
    _extrude(comp, coll, depth, cut, start=ARM_T - depth, bodies=[body])
    body = comp.bRepBodies.item(0)
    log("   %s: %s, %d outlines (%d are islands), %.2f deep on the front face, %.1f mm3 cut" % (
        name, ("design A, " + art["suit"]) if art else "the generated pattern", len(polys),
        sum(1 for q in nesting if q % 2), depth, (v0 - body.volume) * 1000))

    comp.bRepBodies.item(0).name = "%s (%g mm aluminium)" % (name, ARM_T)
    return occ


def stage_arms(only=None):
    doc, des = need_master()
    root = des.rootComponent
    for (name, kind, side, _stone) in ARMS:
        if only and name not in only:
            continue
        occ = build_arm(root, name, kind, side)
        report(occ)
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()


# ===========================================================================
# STAGE: stones - the printed cradle and LED cap, a stand-in wooden cover, reference LED and stone
# ===========================================================================

def stone_bodies(colour, wire):
    """In the ring's own frame: origin on the arm's REAR face at the ring's
    centre, +z out of the engraved face. The arm fills z 0..ARM_T.
    wire is the direction, in this frame, back along the ray to the hub."""
    sa, sb, thick = STONES[colour]
    major = (0, 1, 0)
    top = ARM_T + CUP_FLOOR + CUP_SEAT
    t = _tbm()
    screws = ((0.0, CRADLE_SCREW_R), (0.0, -CRADLE_SCREW_R))   # on the stone's long axis

    # the spigot only: the cup is built on it from stone_seats.json, in _cup_features()
    cradle = cyl((0, 0, STONE_Z + 0.2), (0, 0, ARM_T + 0.5), RING_BORE / 2 - 0.2)

    # the spacer ring (2.0 6061) behind the arm's ring
    ring = cyl((0, 0, STONE_Z), (0, 0, 0), LED_BACK["d"] / 2)
    sub(ring, cyl((0, 0, STONE_Z - 1), (0, 0, 1), RING_BORE / 2), "spacer ring's bore")

    # the flat LED back (2.0 6061): the LED and its legs pass through the slot; two M2 into the cradle's inserts
    zb = STONE_Z - LED_BACK["t"]
    back = cyl((0, 0, zb), (0, 0, STONE_Z), LED_BACK["d"] / 2)
    sl, sw = LED_BACK["slot"]
    half = (sl - sw) / 2
    sub(back, box_axis(-half, half, -sw / 2, sw / 2, zb - 1, STONE_Z + 1), "LED slot")
    for sx in (-half, half):
        sub(back, cyl((sx, 0, zb - 1), (sx, 0, STONE_Z + 1), sw / 2), "LED slot end")
    for (sx, sy) in screws:
        sub(back, cyl((sx, sy, zb - 1), (sx, sy, STONE_Z + 1), LED_BACK["hole_d"] / 2), "M2 clearance")

    dome_z = LED_BASE_Z + LED_LEN - LED_D / 2
    led = cyl((0, 0, LED_BASE_Z + 1.0), (0, 0, dome_z), LED_D / 2)
    add(led, t.createSphere(P((0, 0, dome_z)), LED_D / 2 * MM), "LED dome")
    add(led, cyl((0, 0, LED_BASE_Z), (0, 0, LED_BASE_Z + 1.0), LED_RIM_D / 2), "LED rim")

    return [cradle, ring, back, led]


def _seats():
    with open(os.path.join(HERE, SEATS_FILE)) as fh:
        return json.load(fh)["stones"]


def _loops_sketch(comp, name, loops, tol=0.02):
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = name
    sk.isComputeDeferred = True
    for loop in loops:
        _polyline(sk, [adsk.core.Point3D.create(x * MM, y * MM, 0.0) for (x, y) in _decimate(loop, tol)])
    sk.isComputeDeferred = False
    if sk.profiles.count != len(loops):
        raise RuntimeError("%s: drew %d loops and Fusion found %d profiles" % (name, len(loops), sk.profiles.count))
    sk.isVisible = False
    return sk


def _cup_features(comp, seat, colour):
    """The traced cup, on the spigot (body 0): wall and collar, seat, prongs as 0.25 slabs, then
    the LED's press bore and the two M3 insert holes; and the reference stone. docs/stone-seats.md.
    The slabs stack face to face and join one by one: Fusion fuses them where OCCT left jaw tops
    floating (hardware/print/stones/README.md), and the one-lump check below would catch it."""
    ops = adsk.fusion.FeatureOperations
    z_floor = ARM_T + CUP_FLOOR
    depth = seat["seat_depth"]
    cradle = comp.bRepBodies.item(0)
    _extrude(comp, _all_profiles(_loops_sketch(comp, "cup outer", [seat["outer"]])), CUP_FLOOR + depth,
             ops.JoinFeatureOperation, start=ARM_T, bodies=[cradle])
    _extrude(comp, _all_profiles(_loops_sketch(comp, "cup seat", [seat["seat"]])), depth + 1.0,
             ops.CutFeatureOperation, start=z_floor, bodies=[comp.bRepBodies.item(0)])
    levels = {}
    for pr in seat["prongs"]:
        levels.setdefault((round(pr["z0"], 4), round(pr["z1"], 4)), []).append(pr["loop"])
    for (z0, z1) in sorted(levels):
        sk = _loops_sketch(comp, "prongs %.2f..%.2f" % (z0, z1), levels[(z0, z1)])
        _extrude(comp, _all_profiles(sk), z1 - z0, ops.JoinFeatureOperation, start=z_floor + z0,
                 bodies=[comp.bRepBodies.item(0)])
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = "LED bore"
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), LED_BORE_D / 2 * MM)
    sk.isVisible = False
    _extrude(comp, sk.profiles.item(0), z_floor + 2.0 - STONE_Z, ops.CutFeatureOperation, start=STONE_Z - 1.0,
             bodies=[comp.bRepBodies.item(0)])
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = "M3 insert holes"
    for sy in (CRADLE_SCREW_R, -CRADLE_SCREW_R):
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, sy * MM, 0),
                                                        INSERT_HOLE[0] / 2 * MM)
    sk.isVisible = False
    # from below the spigot's back (STONE_Z + 0.2) to INSERT_HOLE[1] deep, 0.8 under the seat floor
    _extrude(comp, _all_profiles(sk), 1.0 + 0.2 + INSERT_HOLE[1], ops.CutFeatureOperation, start=STONE_Z - 1.0,
             bodies=[comp.bRepBodies.item(0)])
    cradle = comp.bRepBodies.item(0)
    if cradle.lumps.count != 1:
        raise RuntimeError("stone_%s: the cup came out in %d pieces" % (colour, cradle.lumps.count))
    # The reference stone: the traced outline, narrowing upward so that it clears the prongs'
    # lean. A taper fails outright on some outlines, so it is eased until one goes on.
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = "stone"
    sk.isComputeDeferred = True
    _spline(sk, [tuple(q) for q in seat["stone"][::4]], True)
    sk.isComputeDeferred = False
    if sk.profiles.count != 1:
        raise RuntimeError("stone_%s: the stone's outline gave %d profiles" % (colour, sk.profiles.count))
    sk.isVisible = False
    ext = comp.features.extrudeFeatures

    def prism(prof, z0, height, taper, op, onto=None):
        inp = ext.createInput(prof, op)
        inp.startExtent = adsk.fusion.OffsetStartDefinition.create(adsk.core.ValueInput.createByReal(z0 * MM))
        inp.setOneSideExtent(
            adsk.fusion.DistanceExtentDefinition.create(adsk.core.ValueInput.createByReal(height * MM)),
            adsk.fusion.ExtentDirections.PositiveExtentDirection,
            adsk.core.ValueInput.createByReal(-math.radians(taper)))
        if onto:
            inp.participantBodies = [onto]
        return ext.add(inp)

    stone, how = None, ""
    for taper in (STONE_TAPER, STONE_TAPER / 2):
        try:
            stone = prism(sk.profiles.item(0), z_floor + CREST_GAP, seat["thick"], taper, ops.NewBodyFeatureOperation).bodies.item(0)
            how = "narrows %.1f degrees upward" % taper
            break
        except RuntimeError:
            continue
    if stone is None:
        # no taper would go on: two straight steps, the upper one STONE_STEP of the outline
        h1 = 0.5 * seat["prong_top"]
        stone = prism(sk.profiles.item(0), z_floor + CREST_GAP, h1, 0.0, ops.NewBodyFeatureOperation).bodies.item(0)
        sk2 = comp.sketches.add(comp.xYConstructionPlane)
        sk2.name = "stone, upper step"
        sk2.isComputeDeferred = True
        _spline(sk2, [(q[0] * STONE_STEP, q[1] * STONE_STEP) for q in seat["stone"][::4]], True)
        sk2.isComputeDeferred = False
        sk2.isVisible = False
        prism(sk2.profiles.item(0), z_floor + CREST_GAP + h1, seat["thick"] - h1, 0.0, ops.JoinFeatureOperation, onto=stone)
        stone = [comp.bRepBodies.item(i) for i in range(comp.bRepBodies.count)
                 if comp.bRepBodies.item(i).name not in ("led_cap (PLA)", "led_cover (wood, provisional)",
                                                         "spacer ring (2.0 6061)", "LED back (2.0 6061)",
                                                         "LED 5 mm (reference)")][-1]
        how = "steps in to %.2f of its outline above %.1f" % (STONE_STEP, h1)
    log("   stone_%s: reference stone %s" % (colour, how))
    return cradle, stone


def stage_stones(only=None):
    """only=('stone_green',) rebuilds one: a cup is about a hundred features (one per 0.25 jaw slab)."""
    doc, des = need_master()
    root = des.rootComponent
    seats = _seats()
    for (arm, kind, side, colour) in ARMS:
        if only and "stone_%s" % colour not in only:
            continue
        tab, holes, start, ang, s_ring, ring = arm_layout(kind)
        xa, za, o = arm_frame(kind, side)
        xa, za = unit(xa), unit(za)
        ya = cross(za, xa)
        centre = vadd(vadd(o, xa, ring[0]), ya, -side * ring[1])
        wire = (-math.cos(ang), side * math.sin(ang))
        occ = new_part(root, "stone_%s" % colour, stone_bodies(colour, wire),
                       ["cradle (PLA, traced seat)", "spacer ring (2.0 6061)", "LED back (2.0 6061)",
                        "LED 5 mm (reference)"],
                       frame_matrix(centre, xa, za))
        seat = seats[colour]
        cradle, stone = _cup_features(occ.component, seat, colour)
        cradle.name = "cradle (PLA, traced seat)"
        stone.name = "stone %s (reference)" % colour
        stone.opacity = 0.55
        report(occ)
        tip = LED_BASE_Z + LED_LEN
        log("   %s on %s: seat %s, prongs to %.2f over the floor in %d slabs; LED tip %.1f mm under the seat floor" % (
            colour, arm, seat["trace"], seat["prong_top"], len(seat["prongs"]), ARM_T + CUP_FLOOR - tip))
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()


# ===========================================================================
# STAGE: hubcovers - a wooden cover each side of the eye, over the arms' roots
# ===========================================================================

def hub_cover_body(sgn):
    """One wooden cover. Its lower half is a flat plate on the back plate's
    ear, held by the ear's own two M3; its upper half is a hood over the
    diagonal arm's tab and that tab's screws. Both arms leave from behind it.

    Like the saddle's facets it is built for EYE_TILT = 0.

    With HUB_SHAPE set this is the block the shaped cover is cut from: a
    bigger box, the seat on the ear stopped at the ear's end, so the cover is
    as deep as the hood outboard of it, and the straight arm relief through
    the back. stage_hubcovers then cuts the outline (which also makes the eye
    side) and the straight arm's slot. README, "Hub covers: shape A".
    """
    e = Eye()
    shaped = bool(HUB_SHAPE)
    hz = BAND_H / 2 + WOOD_GAP + WOOD_FLANGE_T
    xn_lo, xn_hi = -hz - EYE_Z0, hz - EYE_Z0            # the saddle's own height
    y_in, y_out = 20.0, HUB_XOUT
    xn_split = min(tab_xn() + TAB_H / 2 + 0.9, EYE_RAMP_XN) + HUB_SPLIT_GAP
    zf = EYE_RING_Z + HUB_T                              # the front face
    xa, za, o = facet_frame(e, sgn)
    root2 = math.sqrt(2.0)
    # the hood's inner face runs back along the facet until the wall left
    # outside it is down to HUB_MIN_WALL
    t_end = root2 * (HUB_XOUT - HUB_MIN_WALL - (SADDLE_XL - FACET_C)) - HUB_POCKET
    zn_back = e.zm + (HUB_POCKET - t_end) / root2
    if shaped:
        bb = _hub_caps()["hub_cover"]["body_box"]
        if abs(bb["zn_back"] - zn_back) > 0.01 or abs(bb["zf"] - zf) > 0.01:
            raise RuntimeError("%s was drawn for a cover from z %.3f to %.3f; this one runs %.3f to %.3f" % (
                HUB_CAPS_FILE, bb["zn_back"], bb["zf"], zn_back, zf))
        xn_lo, xn_hi, y_in, y_out = bb["xn_lo"], bb["xn_hi"], bb["y_in"], bb["y_out"]
    body = e.box(xn_lo, xn_hi, sgn * y_in, sgn * y_out, zn_back, zf)

    # lower half: whatever is behind the eye cover's own arc goes, so it seats
    # on the ear exactly as the ear seats on the cover
    behind = cyl(e.pt(EYE_BACK_CX, -300, EYE_BACK_CZ), e.pt(EYE_BACK_CX, 300, EYE_BACK_CZ),
                 EYE_BACK_R + PLATE_SEAT_GAP)
    ylim = (-300, 300)
    if shaped:      # ... only as far as the ear goes
        ylim = (-300, SADDLE_XL + 0.5) if sgn > 0 else (-(SADDLE_XL + 0.5), 300)
    isect(behind, e.box(xn_lo - 1, xn_split, ylim[0], ylim[1], -100, 100), "lower half only")
    sub(body, behind, "seat on the ear")

    # upper half: the pocket over the diagonal tab. In the facet's own frame,
    # everything outboard of the tab's foot and nearer the facet than HUB_POCKET.
    pocket = box_o(vadd(vadd(o, xa, 99.85), za, HUB_POCKET / 2 - 100.0), xa, e.l,
                   200.3, 100.0, 200.0 + HUB_POCKET)
    isect(pocket, e.box(xn_split, xn_hi + 1, -300, 300, -100, 100), "upper half only")
    sub(body, pocket, "pocket over the diagonal tab")
    sub(body, e.box(xn_split, xn_hi + 1, 0.0, sgn * (SADDLE_XL - FACET_C + 0.5), zn_back - 1, e.zm + 0.2),
        "the saddle's front")
    # ... and the straight arm's ray swings up under the hood's outer end
    sub(body, e.box(xn_split - 1, tab_xn() + RAY_W_ROOT / 2 + RAY_AMP + 0.5,
                    sgn * 44.0, sgn * (y_out + 1), (zn_back - 1) if shaped else (e.zm - ARM_T_AS_CUT - 0.6), e.zm + 0.6),
        "straight arm relief")

    # the eye's housing (a shaped cover's outline makes this side itself)
    if not shaped:
        sub(body, cyl(e.pt(0, 0, -100), e.pt(0, 0, 100), EYE_DISC_R + HUB_EYE_GAP), "the eye's nose")
        half = EYE_SIDE_TOP + HUB_EYE_GAP
        sub(body, e.box(-0.5, 100, -half, half, -100, 100), "the eye's flank")

    # the ear's two M3, now through the wood as well, heads let in flush
    xn = tab_xn()
    for y in EAR_Y:
        if y in HUB_HIDDEN:
            # this one clamps the ear and the arm on its own; the wood only makes room for its head
            sub(body, cyl(e.pt(xn, sgn * y, zn_back - 1), e.pt(xn, sgn * y, EYE_RING_Z + HUB_HEAD_H),
                          HUB_CBORE[0] / 2), "hidden M3 head")
            continue
        sub(body, cyl(e.pt(xn, sgn * y, zn_back - 1), e.pt(xn, sgn * y, zf + 1), 1.7), "M3 through")
        sub(body, cyl(e.pt(xn, sgn * y, zf - HUB_CBORE[1]), e.pt(xn, sgn * y, zf + 1), HUB_CBORE[0] / 2),
            "M3 head")
    return body


def _hub_caps():
    with open(os.path.join(HERE, HUB_CAPS_FILE)) as fh:
        return json.load(fh)


def _hub_outline():
    with open(os.path.join(HERE, HUB_OUTLINE_FILE)) as fh:
        return json.load(fh)


def _hub_seg_pts(s, n=40):
    """Points along one segment of hub_outline.json, native (x, y) of the _R cover."""
    if s["kind"] == "line":
        (x0, y0), (x1, y1) = s["pts"]
        return [(x0 + (x1 - x0) * k / (n - 1), y0 + (y1 - y0) * k / (n - 1)) for k in range(n)]
    if s["kind"] == "arc":
        cx, cy = s["centre"]
        return [(cx + s["r"] * math.sin(a), cy + s["r"] * math.cos(a))
                for a in (s["a0"] + (s["a1"] - s["a0"]) * k / (n - 1) for k in range(n))]
    return [tuple(p) for p in s["pts"]]


def _hub_sketch(comp, e, sgn, name):
    """A sketch on the component's xz plane (normal to the eye's z when EYE_TILT is 0), and a
    function from native (x, y of the _R cover) to points on it."""
    sk = comp.sketches.add(comp.xZConstructionPlane)
    sk.name = name

    def pt(x, y):
        q = sk.modelToSketchSpace(P(e.pt(x, sgn * y, 0.0)))
        return adsk.core.Point3D.create(q.x, q.y, 0.0)
    return sk, pt


def _merge_ends(curves):
    """Join each curve's end to the next one's start, whichever ends of the two are nearest:
    an arc drawn through three points may come out the other way round."""
    for a, b in zip(curves, curves[1:] + curves[:1]):
        pa = min((a.startSketchPoint, a.endSketchPoint), key=lambda p: min(
            p.geometry.distanceTo(b.startSketchPoint.geometry), p.geometry.distanceTo(b.endSketchPoint.geometry)))
        pb = min((b.startSketchPoint, b.endSketchPoint), key=lambda p: p.geometry.distanceTo(pa.geometry))
        if pa.geometry.distanceTo(pb.geometry) > 0.001:
            raise RuntimeError("the hub outline has a gap of %.3f mm" % (pa.geometry.distanceTo(pb.geometry) * 10))
        if pa != pb:
            pa.merge(pb)


def _hub_shape(comp, e, sgn, suffix):
    """Cut the shaped cover from the block hub_cover_body() made: its outline, through
    everything (this also makes the eye side), then the straight arm's slot from the back."""
    data = _hub_outline()
    body = comp.bRepBodies.item(0)
    v0 = body.volume
    sk, pt = _hub_sketch(comp, e, sgn, "outline %s" % HUB_SHAPE)
    sk.isComputeDeferred = True
    curves = []
    for s in data["segments"]:
        if s["kind"] == "line":
            curves.append(sk.sketchCurves.sketchLines.addByTwoPoints(pt(*s["pts"][0]), pt(*s["pts"][1])))
        elif s["kind"] == "arc":
            p0, pm, p1 = s["three"]
            curves.append(sk.sketchCurves.sketchArcs.addByThreePoints(pt(*p0), pt(*pm), pt(*p1)))
        else:
            coll = adsk.core.ObjectCollection.create()
            for p in s["pts"]:
                coll.add(pt(*p))
            curves.append(sk.sketchCurves.sketchFittedSplines.add(coll))
    _merge_ends(curves)
    sk.isComputeDeferred = False
    if sk.profiles.count != 1:
        raise RuntimeError("hub_cover_%s: the outline gave %d profiles, wanted 1" % (suffix, sk.profiles.count))
    prof = sk.profiles.item(0)
    area = prof.areaProperties().area * 100
    if abs(area - data["checks"]["area_mm2"]) > 1.0:
        raise RuntimeError("hub_cover_%s: the outline's area is %.1f mm2, %s says %.1f" % (
            suffix, area, HUB_OUTLINE_FILE, data["checks"]["area_mm2"]))
    ext = comp.features.extrudeFeatures
    inp = ext.createInput(prof, adsk.fusion.FeatureOperations.IntersectFeatureOperation)
    inp.setSymmetricExtent(adsk.core.ValueInput.createByReal(400 * MM), True)
    inp.participantBodies = [body]
    f = ext.add(inp)
    f.name = "outline %s" % HUB_SHAPE
    sk.isVisible = False
    if comp.bRepBodies.count != 1:
        raise RuntimeError("hub_cover_%s: the outline left %d bodies" % (suffix, comp.bRepBodies.count))
    body = comp.bRepBodies.item(0)
    v1 = body.volume
    # the straight arm's own slot, from the back up to its roof
    sl = data["arm_slot"]
    sk2, pt = _hub_sketch(comp, e, sgn, "straight arm slot")
    sk2.isComputeDeferred = True
    _polyline(sk2, [pt(x, y) for (x, y) in sl["outline"]])
    sk2.isComputeDeferred = False
    if sk2.profiles.count != 1:
        raise RuntimeError("hub_cover_%s: the arm slot gave %d profiles, wanted 1" % (suffix, sk2.profiles.count))
    m = sk2.transform
    org = m.translation
    nrm = adsk.core.Vector3D.create(m.getCell(0, 2), m.getCell(1, 2), m.getCell(2, 2))
    roof = P(e.pt(0, 0, sl["roof_z"]))
    off = (roof.x - org.x) * nrm.x + (roof.y - org.y) * nrm.y + (roof.z - org.z) * nrm.z
    back = -(nrm.x * e.f[0] + nrm.y * e.f[1] + nrm.z * e.f[2])
    inp = ext.createInput(sk2.profiles.item(0), adsk.fusion.FeatureOperations.CutFeatureOperation)
    inp.startExtent = adsk.fusion.OffsetStartDefinition.create(adsk.core.ValueInput.createByReal(off))
    inp.setOneSideExtent(
        adsk.fusion.DistanceExtentDefinition.create(adsk.core.ValueInput.createByReal(30 * MM)),
        adsk.fusion.ExtentDirections.PositiveExtentDirection if back > 0 else adsk.fusion.ExtentDirections.NegativeExtentDirection)
    inp.participantBodies = [body]
    f = ext.add(inp)
    f.name = "straight arm slot"
    sk2.isVisible = False
    body = comp.bRepBodies.item(0)
    v2 = body.volume
    # the slot is open behind its roof and the wood stands in front of it
    probe = lambda z: body.pointContainment(P(e.pt(-12.0, sgn * 52.0, z)))
    inside = adsk.fusion.PointContainment.PointInsidePointContainment
    if probe(sl["roof_z"] - 1.0) == inside or probe(sl["roof_z"] + 0.5) != inside:
        raise RuntimeError("hub_cover_%s: the arm slot went the wrong way" % suffix)
    log("   hub_cover_%s: block %.3f cm3 -> outline %s %.3f cm3 (%.1f mm2 of outline) -> arm slot %.3f cm3" % (
        suffix, v0, HUB_SHAPE, v1, area, v2))


def _hub_fillet(comp, e, sgn):
    """Round the front face's outer edges: HUB_FILLET's eye side, top edge and the rest, each
    edge sorted by the outline segment it lies on. If Fusion cannot make them, the top and
    the rest come down to the next radius, then all to the eye side's, then half that.
    Returns the radii that went on and how many edges took each."""
    data = _hub_outline()
    body = comp.bRepBodies.item(0)
    plane = adsk.core.SurfaceTypes.PlaneSurfaceType
    dot = lambda v, w: v.x * w[0] + v.y * w[1] + v.z * w[2]
    fronts = [f for f in body.faces if f.geometry.surfaceType == plane and abs(dot(f.geometry.normal, e.f)) > 0.999]
    front = max(fronts, key=lambda f: (dot(f.pointOnFace, e.f), f.area))
    outer = [lp for lp in front.loops if lp.isOuter][0]
    groups = ("eye", "top", "outer")
    samples = [(s["group"], s["name"], _hub_seg_pts(s)) for s in data["segments"]]
    sets = {g: [] for g in groups}
    corner = []         # the top corner: where the round grows from the top edge's to the rest's
    nat = lambda q: (lambda d: (d[0] * e.l[0] + d[1] * e.l[1] + d[2] * e.l[2],
                                sgn * (d[0] * e.a[0] + d[1] * e.a[1] + d[2] * e.a[2])))(
        (q.x / MM - e.c[0], q.y / MM - e.c[1], q.z / MM - e.c[2]))
    for ed in outer.edges:
        x, y = nat(ed.pointOnEdge)
        g, name, _ = min(samples, key=lambda gs: min((x - px) ** 2 + (y - py) ** 2 for (px, py) in gs[2]))
        (corner if name == "top corner" else sets[g]).append(ed)
    top_end = [s for s in data["segments"] if s["name"] == "top edge"][0]["pts"][1]
    r_eye, r_top, r_out = HUB_FILLET
    ladder = [(r_eye, r_top, r_out), (r_eye, r_top, r_top), (r_eye, r_eye, r_eye), (r_eye / 2,) * 3]
    vr = lambda r: adsk.core.ValueInput.createByReal(r * MM)
    for radii in ladder:
        try:
            inp = comp.features.filletFeatures.createInput()
            for g, r in zip(groups, radii):
                if sets[g]:
                    coll = adsk.core.ObjectCollection.create()
                    for ed in sets[g]:
                        coll.add(ed)
                    inp.addConstantRadiusEdgeSet(coll, vr(r), False)
            for ed in corner:   # from the top edge's radius at the end that meets it, to the rest's
                x, y = nat(ed.startVertex.geometry)
                at_top = math.hypot(x - top_end[0], y - top_end[1]) < 0.05
                coll = adsk.core.ObjectCollection.create()
                coll.add(ed)
                if radii[1] == radii[2]:
                    inp.addConstantRadiusEdgeSet(coll, vr(radii[2]), False)
                else:
                    a, b = (radii[1], radii[2]) if at_top else (radii[2], radii[1])
                    inp.addVariableRadiusEdgeSet(coll, vr(a), vr(b), [], [])
            inp.isRollingBallCorner = True
            comp.features.filletFeatures.add(inp).name = "rounds %s" % "/".join("%.2f" % r for r in radii)
            return radii, (len(sets["eye"]), len(sets["top"]), len(sets["outer"]) + len(corner))
        except RuntimeError:
            continue
    return (0.0, 0.0, 0.0), (len(sets["eye"]), len(sets["top"]), len(sets["outer"]) + len(corner))


def _hub_chamfer_groups(comp, e, sgn):
    """Shape A's chamfers on the front face's outline, by group as _hub_fillet sorts the edges:
    HUB_CHAMFER_A's eye side, top edge and the rest (the top corner goes with the rest). If
    Fusion refuses, the top and the rest step down 0.25 at a time to the eye side's, then all
    together. Returns the sizes that went on and how many edges took each."""
    data = _hub_outline()
    body = comp.bRepBodies.item(0)
    plane = adsk.core.SurfaceTypes.PlaneSurfaceType
    dot = lambda v, w: v.x * w[0] + v.y * w[1] + v.z * w[2]
    fronts = [f for f in body.faces if f.geometry.surfaceType == plane and abs(dot(f.geometry.normal, e.f)) > 0.999]
    front = max(fronts, key=lambda f: (dot(f.pointOnFace, e.f), f.area))
    outer = [lp for lp in front.loops if lp.isOuter][0]
    groups = ("eye", "top", "outer")
    samples = [(s["group"], _hub_seg_pts(s)) for s in data["segments"]]
    sets = {g: [] for g in groups}
    nat = lambda q: (lambda d: (d[0] * e.l[0] + d[1] * e.l[1] + d[2] * e.l[2],
                                sgn * (d[0] * e.a[0] + d[1] * e.a[1] + d[2] * e.a[2])))(
        (q.x / MM - e.c[0], q.y / MM - e.c[1], q.z / MM - e.c[2]))
    for ed in outer.edges:
        x, y = nat(ed.pointOnEdge)
        g, _ = min(samples, key=lambda gs: min((x - px) ** 2 + (y - py) ** 2 for (px, py) in gs[1]))
        sets[g].append(ed)
    c_eye, c_top, c_out = HUB_CHAMFER_A
    ladder = []
    t, o = c_top, c_out
    while t > c_eye or o > c_eye:
        ladder.append((c_eye, t, o))
        t, o = max(c_eye, t - 0.25), max(c_eye, o - 0.25)
    s = c_eye
    while s >= 0.5:
        ladder.append((s, s, s))
        s -= 0.25
    for sizes in ladder:
        try:
            inp = comp.features.chamferFeatures.createInput2()
            for g, c in zip(groups, sizes):
                if sets[g]:
                    coll = adsk.core.ObjectCollection.create()
                    for ed in sets[g]:
                        coll.add(ed)
                    inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(
                        coll, adsk.core.ValueInput.createByReal(c * MM), False)
            comp.features.chamferFeatures.add(inp).name = "chamfers %s" % "/".join("%.2f" % c for c in sizes)
            return sizes, tuple(len(sets[g]) for g in groups)
        except RuntimeError:
            continue
    return (0.0, 0.0, 0.0), tuple(len(sets[g]) for g in groups)


def _hub_chamfer(comp, e, size=None):
    """Break every edge of the front face's outline, at `size` (HUB_CHAMFER if None), halving
    until Fusion takes it. Returns the size that went on (0.0 if none would) and how many
    edges took it."""
    body = comp.bRepBodies.item(0)
    plane = adsk.core.SurfaceTypes.PlaneSurfaceType
    dot = lambda v, w: v.x * w[0] + v.y * w[1] + v.z * w[2]
    fronts = [f for f in body.faces if f.geometry.surfaceType == plane and abs(dot(f.geometry.normal, e.f)) > 0.999]
    front = max(fronts, key=lambda f: (dot(f.pointOnFace, e.f), f.area))
    outer = [lp for lp in front.loops if lp.isOuter][0]
    keep = [ed for ed in outer.edges]
    size = HUB_CHAMFER if size is None else size
    while size >= 0.4:
        edges = adsk.core.ObjectCollection.create()
        for ed in keep:
            edges.add(ed)
        try:
            inp = comp.features.chamferFeatures.createInput2()
            inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(
                edges, adsk.core.ValueInput.createByReal(size * MM), False)
            comp.features.chamferFeatures.add(inp)
            return size, len(keep)
        except RuntimeError:
            size /= 2
    return 0.0, len(keep)


def _hub_engrave(comp, e, art, suffix):
    """Design A on the front face: outlines in the eye's native (x, y), cut into the wood."""
    body = comp.bRepBodies.item(0)
    plane = adsk.core.SurfaceTypes.PlaneSurfaceType
    dot = lambda v, w: v.x * w[0] + v.y * w[1] + v.z * w[2]
    fronts = [f for f in body.faces if f.geometry.surfaceType == plane and abs(dot(f.geometry.normal, e.f)) > 0.999]
    front = max(fronts, key=lambda f: (dot(f.pointOnFace, e.f), f.area))
    face_y = dot(front.pointOnFace, e.f) * 10
    want = dot(P(e.pt(0, 0, art["face_z"])), e.f) * 10
    if abs(face_y - want) > 0.02:
        raise RuntimeError("hub_cover_%s: its face is %.3f along the eye's axis and the engraving was drawn for %.3f" % (
            suffix, face_y, want))
    sk = comp.sketches.add(front)
    sk.name = "engraving - design A"
    sk.isComputeDeferred = True
    before = sk.sketchCurves.sketchLines.count
    owner = {}
    for k, poly in enumerate(art["polys"]):
        pts = [sk.modelToSketchSpace(P(e.pt(x, y, art["face_z"]))) for (x, y) in poly]
        _polyline(sk, pts)
        for p in pts:
            owner[(round(p.x, 5), round(p.y, 5))] = k
    sk.isComputeDeferred = False
    coll = adsk.core.ObjectCollection.create()
    for i in range(sk.profiles.count):
        pr = sk.profiles.item(i)
        outer = [lp for lp in pr.profileLoops if lp.isOuter][0]
        g = outer.profileCurves.item(0).sketchEntity
        if not hasattr(g, "startSketchPoint"):
            continue                      # the face's own projected edges
        q = g.startSketchPoint.geometry
        k = owner.get((round(q.x, 5), round(q.y, 5)))
        if k is not None and art["nesting"][k] % 2 == 0:
            coll.add(pr)
    if coll.count != len(art["polys"]):
        raise RuntimeError("hub_cover_%s: %d outlines drawn (%d lines were on the sketch already), %d profiles to cut" % (
            suffix, len(art["polys"]), before, coll.count))
    v0 = body.volume
    ext = comp.features.extrudeFeatures
    inp = ext.createInput(coll, adsk.fusion.FeatureOperations.CutFeatureOperation)
    inp.setOneSideExtent(
        adsk.fusion.DistanceExtentDefinition.create(adsk.core.ValueInput.createByReal(art["depth"] * MM)),
        adsk.fusion.ExtentDirections.NegativeExtentDirection)
    inp.participantBodies = [body]
    ext.add(inp)
    body = comp.bRepBodies.item(0)
    if body.volume >= v0:
        raise RuntimeError("hub_cover_%s: the engraving cut nothing" % suffix)
    sk.isVisible = False
    log("   hub_cover_%s: design A, %d figures, %.2f deep, %.1f mm3 cut" % (
        suffix, len(art["polys"]), art["depth"], (v0 - body.volume) * 1000))


def stage_hubcovers():
    doc, des = need_master()
    root = des.rootComponent
    e = Eye()
    for (suffix, sgn) in (("R", +1), ("L", -1)):
        occ = new_part(root, "hub_cover_%s" % suffix, [hub_cover_body(sgn)], ["hub_cover_%s (wood)" % suffix])
        if HUB_SHAPE and HUB_EDGE == "chamfer":
            _hub_shape(occ.component, e, sgn, suffix)
            sizes, n = _hub_chamfer_groups(occ.component, e, sgn)
            log("   hub_cover_%s: chamfers on the front face: eye side %.2f on %d edges, top %.2f on %d, the rest %.2f on %d%s" % (
                suffix, sizes[0], n[0], sizes[1], n[1], sizes[2], n[2],
                "" if tuple(sizes) == tuple(HUB_CHAMFER_A) else " (asked %s)" % (HUB_CHAMFER_A,)))
        elif HUB_SHAPE:
            _hub_shape(occ.component, e, sgn, suffix)
            radii, n = _hub_fillet(occ.component, e, sgn)
            log("   hub_cover_%s: rounds on the front face: eye side %.2f on %d edges, top %.2f on %d, the rest %.2f on %d" % (
                suffix, radii[0], n[0], radii[1], n[1], radii[2], n[2]))
            if radii != tuple(HUB_FILLET):
                log("   hub_cover_%s: NOTE the rounds asked for were %s" % (suffix, HUB_FILLET))
        else:
            size, n = _hub_chamfer(occ.component, e)
            log("   hub_cover_%s: chamfer %.2f on %d edges of the front face" % (suffix, size, n))
        if ENGRAVING:
            _hub_engrave(occ.component, e, _artwork()["hub_covers"]["hub_cover_%s" % suffix], suffix)
        report(occ)
    ear = PLATE_T - LAND_T                     # the 2.0 aluminium back plate's ear (tools/eye_backplate_alu.py)
    mid = ear + SIDE_T + ARM_T                 # ear, the wing's side plate, the straight arm's tab
    stack = HUB_T - HUB_CBORE[1] + mid
    log("   outer bolt, through the wood: %.1f of wood, %.1f of ear, %.1f of side plate, %.1f of arm -> M3 x 16 has %.1f "
        "in the saddle" % (HUB_T - HUB_CBORE[1], ear, SIDE_T, ARM_T, 16.0 - stack))
    log("   inner bolt, under the wood: %.1f of ear, %.1f of side plate, %.1f of arm -> M3 x 12 has %.1f in the saddle; "
        "%.1f of wood over its head" % (ear, SIDE_T, ARM_T, 12.0 - mid, HUB_T - HUB_HEAD_H))


# ===========================================================================
# STAGE: frontplate, crest, eyeshown - the eye's front plate, as a proposal
# ===========================================================================
#
# The eye stays a link. Its front frame is the one part of it that has to
# change shape, so that body is copied here, changed here, and the linked
# original is hidden in this document (a visibility override, which lives in
# the master - the eye's own document is not touched). README, "The eye's
# front plate", says what the change is and why it is done this way round.

def _eye_bodies(root, prefixes):
    """The linked eye, and [(its body, that body's proxy in this document)]."""
    eye = _linked(root).get(SRC_EYE)
    if not eye:
        raise RuntimeError("the eye is not linked in")
    out = []
    for j in range(eye.component.bRepBodies.count):
        b = eye.component.bRepBodies.item(j)
        if b.name.startswith(tuple(prefixes)):
            out.append((b, b.createForAssemblyContext(eye)))
    if not out:
        raise RuntimeError("the eye has no body called %s..." % (prefixes,))
    return eye, out


def stage_backcover():
    """The eye's printed back cover, copied here as a proposal (the eye project is not edited; the
    linked one is hidden here) and given a skirt wherever the wooden front overhangs it, so its sides
    carry the front's walls down to the cover's own side-wall edge. README, "The back cover matches
    the front"."""
    doc, des = need_master()
    root = des.rootComponent
    ValueInput = adsk.core.ValueInput
    ops = adsk.fusion.FeatureOperations
    with open(os.path.join(HERE, BACK_SKIRT_FILE)) as fh:
        prof = json.load(fh)["profile_xz"]
    eye, found = _eye_bodies(root, (BACK_SRC,))
    src, proxy = found[0]
    occ = new_part(root, BACK_NAME, [_tbm().copy(src)], [BACK_BODY], eye.transform2)
    proxy.isLightBulbOn = False
    comp = occ.component
    cover = comp.bRepBodies.item(0)
    v0 = cover.volume
    fo, fcomp, fbody = _front(root)
    if not fo.transform2.isEqualTo(occ.transform2):
        raise RuntimeError("the front and the eye are not in the same place; run place first")

    def plane_at(z):
        inp = comp.constructionPlanes.createInput()
        inp.setByOffset(comp.xYConstructionPlane, ValueInput.createByReal(z * MM))
        pl = comp.constructionPlanes.add(inp)
        pl.isLightBulbOn = False
        return pl

    # the front's footprint, from the split face back past the cover's deepest edge
    z_f = BACK_SECTION_Z[0]
    sk = comp.sketches.add(plane_at(z_f))
    sk.name = "front footprint"
    sk.intersectWithSketchPlane([fbody.createForAssemblyContext(fo)])
    sk.isVisible = False
    deep = min(z for _x, z in prof) - 5.0
    f = _extrude(comp, _all_profiles(sk), -deep, ops.NewBodyFeatureOperation, start=deep - z_f)
    f.name = "skirt: the front's footprint"
    skirt = [comp.bRepBodies.item(i) for i in range(comp.bRepBodies.count) if comp.bRepBodies.item(i) != cover]
    # only what is in front of the cover's side-wall edge
    sk = comp.sketches.add(comp.xZConstructionPlane)
    sk.name = "skirt: the side wall's back edge"
    sk.isComputeDeferred = True

    def xz(x, z):
        q = sk.modelToSketchSpace(adsk.core.Point3D.create(x * MM, 0.0, z * MM))
        return adsk.core.Point3D.create(q.x, q.y, 0.0)
    pts = [xz(x, z) for x, z in prof] + [xz(prof[-1][0], 3.0), xz(prof[0][0], 3.0)]
    _polyline(sk, pts)
    sk.isComputeDeferred = False
    if sk.profiles.count != 1:
        raise RuntimeError("the skirt's edge sketch gave %d profiles" % sk.profiles.count)
    sk.isVisible = False
    ext = comp.features.extrudeFeatures
    inp = ext.createInput(sk.profiles.item(0), ops.IntersectFeatureOperation)
    inp.setSymmetricExtent(ValueInput.createByReal(140 * MM), True)
    inp.participantBodies = skirt
    ext.add(inp).name = "skirt: back to the side wall's edge"
    # less the cover's own footprint
    z_c = BACK_SECTION_Z[1]
    sk = comp.sketches.add(plane_at(z_c))
    sk.name = "cover footprint"
    sk.intersectWithSketchPlane([cover])
    sk.isVisible = False
    others = [comp.bRepBodies.item(i) for i in range(comp.bRepBodies.count) if comp.bRepBodies.item(i) != cover]
    f = _extrude(comp, _all_profiles(sk), 2.0 - deep + 2.0, ops.CutFeatureOperation, start=deep - 2.0 - z_c,
                 bodies=others)
    f.name = "skirt: less the cover's footprint"
    pieces = [comp.bRepBodies.item(i) for i in range(comp.bRepBodies.count) if comp.bRepBodies.item(i) != cover]
    # A piece is the skirt only if it reaches out past the cover's own outline. The cover's section has
    # open curves round some inner cavities, so the footprint cut leaves pieces inside the cover too:
    # those would fill its insides, and are dropped.
    cb = cover.boundingBox
    y_out, x_top = max(-cb.minPoint.y, cb.maxPoint.y) * 10 - BACK_INSIDE_MARGIN, cb.maxPoint.x * 10
    keep, drop_, inside = [], [], []
    for b in pieces:
        bb = b.boundingBox
        reach_y = max(-bb.minPoint.y, bb.maxPoint.y) * 10
        if b.volume * 1000 < BACK_SKIRT_MIN_MM3:
            drop_.append(b)
        elif reach_y < y_out and bb.maxPoint.x * 10 < x_top + 0.5:
            inside.append(b)
        else:
            keep.append(b)
    for b in inside:
        drop_.append(b)
    for b in drop_:
        comp.features.removeFeatures.add(b)
    sizes = sorted(round(b.volume * 1000, 1) for b in keep)
    if not keep:
        raise RuntimeError("the skirt came out empty")
    tools = adsk.core.ObjectCollection.create()
    for b in keep:
        tools.add(b)
    cinp = comp.features.combineFeatures.createInput(cover, tools)
    cinp.operation = ops.JoinFeatureOperation
    comp.features.combineFeatures.add(cinp).name = "skirt joined"
    if comp.bRepBodies.count != 1 or comp.bRepBodies.item(0).lumps.count != 1:
        raise RuntimeError("the back cover came out as %d bodies, %d lumps" % (
            comp.bRepBodies.count, sum(comp.bRepBodies.item(i).lumps.count for i in range(comp.bRepBodies.count))))
    cover = comp.bRepBodies.item(0)
    cover.name = BACK_BODY
    log("   back cover copied from the eye at version %s (the linked one hidden here): %.3f cm3" % (
        eye.documentReference.version, v0))
    log("   skirt: %d piece(s) kept %s mm3; %d inside the cover and %d slivers dropped; back cover now %.3f cm3, "
        "one body, one lump" % (len(keep), sizes, len(inside), len(drop_) - len(inside), cover.volume))
    report(occ)
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()


def stage_framemesh():
    """The eye's front frame as triangles, for software/utilities/crest_layout.py. Writes a
    file and changes nothing."""
    doc, des = need_master()
    eye, found = _eye_bodies(des.rootComponent, (FRONT_SRC,))
    calc = found[0][0].meshManager.createMeshCalculator()
    calc.setQuality(adsk.fusion.TriangleMeshQualityOptions.HighQualityTriangleMesh)
    m = calc.calculate()
    path = os.path.join(HERE, "ref", "eye_front_frame_v%s.mesh.json" % eye.documentReference.version)
    with open(path, "w") as fh:
        json.dump({"xyz": [round(v * 10, 4) for v in m.nodeCoordinatesAsDouble], "idx": list(m.nodeIndices)}, fh)
    log("   %d triangles -> %s" % (len(m.nodeIndices) // 3, path))


def _mesh_of(body, quality):
    calc = body.meshManager.createMeshCalculator()
    calc.setQuality(quality)
    m = calc.calculate()
    return {"xyz": [round(v * 10, 4) for v in m.nodeCoordinatesAsDouble], "idx": list(m.nodeIndices)}


def stage_eyemesh():
    """Every body of the linked eye as triangles, in the eye's native frame, for the offline
    tools (software/utilities/shell_columns.py and what reads its output). Writes a file and changes nothing."""
    doc, des = need_master()
    eye = _linked(des.rootComponent).get(SRC_EYE)
    if not eye:
        raise RuntimeError("the eye is not linked in")
    out = {}

    def walk(comp, path):
        for j in range(comp.bRepBodies.count):
            b = comp.bRepBodies.item(j)
            out[path + b.name] = _mesh_of(b, adsk.fusion.TriangleMeshQualityOptions.NormalQualityTriangleMesh)
        for k in range(comp.occurrences.count):
            o = comp.occurrences.item(k)
            if not o.transform2.isEqualTo(adsk.core.Matrix3D.create()):
                raise RuntimeError("%s is moved inside the eye; its mesh would be in the wrong place" % o.name)
            walk(o.component, path + o.component.name + " :: ")

    walk(eye.component, "")
    path = os.path.join(HERE, "ref", "eye_v%s_bodies.mesh.json" % eye.documentReference.version)
    with open(path, "w") as fh:
        json.dump(out, fh)
    log("   %d bodies -> %s" % (len(out), path))


FRONT_MESH = {"design": "eye_front_one_piece.mesh.json",   # the front before the relief step: what the
               "built": "eye_front_built.mesh.json"}        # design tools read; and the front as built


def _write_front_mesh(body, which):
    path = os.path.join(HERE, "ref", FRONT_MESH[which])
    with open(path, "w") as fh:
        json.dump({FRONT_BODY: _mesh_of(body, adsk.fusion.TriangleMeshQualityOptions.HighQualityTriangleMesh)}, fh)
    p = body.physicalProperties
    log("   front, %s: %.3f cm3, %.1f g -> %s" % (which, p.volume, p.mass * 1000, path))


def stage_frontmesh():
    """The one-piece front as built, as triangles, in the eye's native frame. Writes a file and
    changes nothing. The mesh the design tools read (software/utilities/front_relief.py, software/utilities/eye_pivot.py)
    is the front BEFORE the relief step, and the 'screws' step writes that one itself."""
    doc, des = need_master()
    occ, comp, body = _front(des.rootComponent)
    _write_front_mesh(body, "built")


def stage_frontstep():
    """The one-piece front as STEP, in the eye's native frame, for CAM and for the eye project.
    Writes a file and changes nothing."""
    doc, des = need_master()
    occ, comp, body = _front(des.rootComponent)
    path = os.path.join(HERE, "step", "eye_front_proposal.step")
    ok = des.exportManager.execute(des.exportManager.createSTEPExportOptions(path, comp))
    log("   STEP %s -> %s (%d bytes)" % ("written" if ok else "FAILED", path, os.path.getsize(path) if os.path.exists(path) else 0))


def _front_perimeter(body, r_open=None):
    """The front face's outer edge, in the front's own (eye native) frame, +z out of the face.
    Floods from the plate's face across forward-facing faces through their OUTER loops only, then
    takes each outer-loop edge whose other face is a side wall. Edges nearer the eye's axis than
    r_open (the opening and the lids' chamfer) are left out. Returns (edges, top faces)."""
    def nz(f):
        ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
        return n.z if ok else 0.0
    plane = adsk.core.SurfaceTypes.PlaneSurfaceType
    cands = [f for f in body.faces if f.geometry.surfaceType == plane and nz(f) > 0.999]
    seed = max(cands, key=lambda f: (round(f.pointOnFace.z, 3), f.area))
    top, todo = {seed.tempId: seed}, [seed]
    while todo:
        f = todo.pop()
        for lp in f.loops:
            if not lp.isOuter:
                continue
            for ed in lp.edges:
                for g in ed.faces:
                    if g.tempId not in top and nz(g) > 0.3:
                        top[g.tempId] = g
                        todo.append(g)
    edges, seen = [], set()
    for f in top.values():
        for lp in f.loops:
            if not lp.isOuter:
                continue
            for ed in lp.edges:
                if ed.tempId in seen:
                    continue
                others = [g for g in ed.faces if g.tempId not in top]
                if not others or abs(nz(others[0])) >= 0.5:
                    continue
                p = ed.pointOnEdge
                if r_open is not None and math.hypot(p.x, p.y) / MM < r_open:
                    continue
                seen.add(ed.tempId)
                edges.append(ed)
    return edges, list(top.values())


def _front_smooth_walls(comp, r_open, max_ctrl=60, spacing=3.8, reach=0.2):
    """Replace each traced, rippled side wall along the face's outline with a smooth one, so a
    chamfer can follow it. A wall qualifies when it is a vertical spline surface whose top edge is a
    spline of more than max_ctrl control points (the plate's was 657, turning 104 times along the
    edge). The new wall is a fitted spline through points spaced about `spacing` mm along the
    wall's longest edge, run on `reach` cm past each end, extruded the wall's full height; Replace
    Face swaps it in. README, "Chamfered front". Returns [(length mm, fit points, largest gap mm)]."""
    nurbs = adsk.core.SurfaceTypes.NurbsSurfaceType
    out = []
    for _ in range(16):
        body = comp.bRepBodies.itemByName(FRONT_BODY)
        edges, tops = _front_perimeter(body, r_open)
        ids = set(f.tempId for f in tops)
        pick = None
        for ed in edges:
            side = [f for f in ed.faces if f.tempId not in ids][0]
            if side.geometry.surfaceType != nurbs or \
                    ed.geometry.curveType != adsk.core.Curve3DTypes.NurbsCurve3DCurveType:
                continue
            ok, ctrl = ed.geometry.getData()[0:2]
            if len(ctrl) <= max_ctrl:
                continue
            ok, n = side.evaluator.getNormalAtPoint(side.pointOnFace)
            if abs(n.z) > 0.02:
                continue
            pick = side
            break
        if pick is None:
            return out
        def plan_len(e):
            ok, a, b = e.evaluator.getParameterExtents()
            q = [e.evaluator.getPointAtParameter(a + (b - a) * k / 20.0)[1] for k in range(21)]
            return sum(math.hypot(q[i + 1].x - q[i].x, q[i + 1].y - q[i].y) for i in range(20))
        guide = max(pick.edges, key=plan_len)
        g_len = plan_len(guide)              # before the edge goes stale with the replace
        ev = guide.evaluator
        ok, a, b = ev.getParameterExtents()
        n_fit = max(6, int(round(g_len / MM / spacing)))
        pts = [ev.getPointAtParameter(a + (b - a) * k / n_fit)[1] for k in range(n_fit + 1)]
        P = [(p.x, p.y) for p in pts]
        ext = lambda p0, p1: (p0[0] + (p0[0] - p1[0]) / math.dist(p0, p1) * reach,
                              p0[1] + (p0[1] - p1[1]) / math.dist(p0, p1) * reach)
        P = [ext(P[0], P[1])] + P + [ext(P[-1], P[-2])]
        sk = comp.sketches.add(comp.xYConstructionPlane)
        sk.name = "front wall, smoothed"
        coll = adsk.core.ObjectCollection.create()
        for (x, y) in P:
            coll.add(adsk.core.Point3D.create(x, y, 0))
        spl = sk.sketchCurves.sketchFittedSplines.add(coll)
        sev = spl.worldGeometry.evaluator
        gap = 0.0
        for k in range(1, 200):
            p = ev.getPointAtParameter(a + (b - a) * k / 200.0)[1]
            s = sev.getPointAtParameter(sev.getParameterAtPoint(adsk.core.Point3D.create(p.x, p.y, 0))[1])[1]
            gap = max(gap, math.hypot(s.x - p.x, s.y - p.y))
        bb = pick.boundingBox
        ei = comp.features.extrudeFeatures.createInput(comp.createOpenProfile(spl, False),
                                                       adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        ei.isSolid = False
        ei.startExtent = adsk.fusion.OffsetStartDefinition.create(adsk.core.ValueInput.createByReal(bb.minPoint.z - 0.1))
        ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(bb.maxPoint.z - bb.minPoint.z + 0.2))
        surf = comp.features.extrudeFeatures.add(ei).bodies.item(0)
        src = adsk.core.ObjectCollection.create()
        src.add(pick)
        comp.features.replaceFaceFeatures.add(comp.features.replaceFaceFeatures.createInput(src, False, surf))
        comp.features.removeFeatures.add(surf)
        sk.isVisible = False
        out.append((g_len / MM, len(P), gap / MM))
    raise RuntimeError("smoothing the front's walls did not settle in 16 rounds")


def _front(root, name=None):
    name = name or FRONT_NAME
    for i in range(root.occurrences.count):
        o = root.occurrences.item(i)
        if o.component.name == name:
            return o, o.component, o.component.bRepBodies.item(0)
    raise RuntimeError("no %s - run the earlier steps of stage('frontplate') first" % name)


def _crest():
    with open(os.path.join(HERE, CREST_FILE)) as fh:
        return json.load(fh)


def _spline(sk, pts, closed):
    coll = adsk.core.ObjectCollection.create()
    for (x, y) in pts:
        coll.add(adsk.core.Point3D.create(x * MM, y * MM, 0.0))
    sp = sk.sketchCurves.sketchFittedSplines.add(coll)
    if closed:
        sp.isClosed = True
    return sp


def _from_face(comp, prof, depth, op, body=None, taper=0.0, face_z=None):
    """Extrude something drawn on the component's xy plane from the plate's
    face back toward the forehead."""
    ext = comp.features.extrudeFeatures
    inp = ext.createInput(prof, op)
    inp.startExtent = adsk.fusion.OffsetStartDefinition.create(
        adsk.core.ValueInput.createByReal((CREST_FACE_Z if face_z is None else face_z) * MM))
    inp.setOneSideExtent(
        adsk.fusion.DistanceExtentDefinition.create(adsk.core.ValueInput.createByReal(depth * MM)),
        adsk.fusion.ExtentDirections.NegativeExtentDirection,
        adsk.core.ValueInput.createByReal(-math.radians(taper)))
    if body:
        inp.participantBodies = [body]
    return ext.add(inp)


def _pad_faces(body, px, py):
    """Everything a stone-holder pad cut into the frame: the M2 pilot, its
    floor, and where the face was not flat, the spot-face and its wall."""
    out = []
    plane, cylinder = adsk.core.SurfaceTypes.PlaneSurfaceType, adsk.core.SurfaceTypes.CylinderSurfaceType
    for f in body.faces:
        geo = f.geometry
        if geo.surfaceType == cylinder:
            if (abs(geo.axis.z) > 0.999 and geo.radius * 10 < 2.6
                    and math.hypot(geo.origin.x * 10 - px, geo.origin.y * 10 - py) < 0.05):
                out.append(f)
        elif geo.surfaceType == plane and abs(geo.normal.z) > 0.999:
            bb = f.boundingBox
            cx, cy = (bb.minPoint.x + bb.maxPoint.x) * 5, (bb.minPoint.y + bb.maxPoint.y) * 5
            w = max(bb.maxPoint.x - bb.minPoint.x, bb.maxPoint.y - bb.minPoint.y) * 10
            if w < 5.3 and math.hypot(cx - px, cy - py) < 0.3:
                out.append(f)
    return out


def _outline_profile(comp, lay, name):
    """The plate's outline as one closed profile on the component's xy plane: the cushion above
    flat_from_x, closed by a straight line across the frame there."""
    pts = [tuple(p) for p in lay["outline"]]
    x0 = lay["flat_from_x"]
    n = len(pts)
    low = [p[0] < x0 + 0.6 for p in pts]
    k = next(i for i in range(n) if low[i - 1] and not low[i])
    run = []
    while not low[k % n]:
        run.append(pts[k % n])
        k += 1
    ends = ((x0, run[0][1]), (x0, run[-1][1]))
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = name
    sk.isComputeDeferred = True
    sp = _spline(sk, [ends[0]] + run[1:-1:2] + [ends[1]], False)
    sk.sketchCurves.sketchLines.addByTwoPoints(sp.endSketchPoint, sp.startSketchPoint)
    sk.isComputeDeferred = False
    if sk.profiles.count != 1:
        raise RuntimeError("%s gave %d profiles, wanted 1" % (name, sk.profiles.count))
    return sk.profiles.item(0)


def _circles(comp, name, centres, r):
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = name
    for (x, y) in centres:
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(x * MM, y * MM, 0.0), r * MM)
    return _all_profiles(sk)


FRONT_BODY = "front (proposal, wood)"
BACK_NAME = "eye_back (PROPOSAL)"      # the eye's printed back cover, copied and given a skirt to match the front
BACK_SRC = "Back cover"
BACK_BODY = "back cover (proposal, PC)"
BACK_SKIRT_FILE = "back_skirt.json"    # software/utilities/back_skirt.py: the cover's side-wall back edge, z by x
BACK_SECTION_Z = (2.0, -0.5)           # the front's footprint is read at native z 2.0, the cover's at -0.5
BACK_SKIRT_MIN_MM3 = 0.5               # a skirt piece smaller than this is a sliver where outlines graze
BACK_INSIDE_MARGIN = 4.0               # a piece that never comes within this of the cover's widest |y| is inside it
SECTION_Z = 5.0        # native z where the frame's outer walls are square, for its silhouette


def stage_frontplate(step):
    """One step per call: 'copy', 'pads', 'crest', 'pockets', 'screws', 'relief', 'through', 'smooth',
    'chamfer'.

    The front is one wooden piece (Kai, 2026-11-26): v63's front frame, copied; its pads filled;
    its four shell screws plugged; the plate over the block joined on and filled down onto the
    frame where its top rolls away; the three pockets; six screws where they now go. README,
    "The eye's front: one wooden piece".
    """
    doc, des = need_master()
    root = des.rootComponent
    ops = adsk.fusion.FeatureOperations
    join, cut, new_body = ops.JoinFeatureOperation, ops.CutFeatureOperation, ops.NewBodyFeatureOperation
    intersect = ops.IntersectFeatureOperation

    if step == "copy":
        eye, found = _eye_bodies(root, (FRONT_SRC,))
        src, proxy = found[0]
        for n in FRONT_OLD:
            drop(root, n)
        occ = new_part(root, FRONT_NAME, [_tbm().copy(src)], [FRONT_BODY], eye.transform2)
        proxy.isLightBulbOn = False
        log("   copied '%s' from the eye at version %s; the linked one is hidden here, not changed" % (
            src.name, eye.documentReference.version))
        report(occ)

    elif step == "pads":
        occ, comp, body = _front(root)
        v0, healed, failed = body.volume, [], []
        for deg in range(0, 360, 30):
            if deg in PADS_KEPT:
                continue
            px, py = PAD_RING * math.cos(math.radians(deg)), PAD_RING * math.sin(math.radians(deg))
            faces = _pad_faces(body, px, py)
            if not faces:
                log("   pad at %3d: nothing there" % deg)
                continue
            coll = adsk.core.ObjectCollection.create()
            for f in faces:
                coll.add(f)
            try:
                comp.features.deleteFaceFeatures.add(coll)
                healed.append(deg)
            except RuntimeError:
                failed.append(deg)
            body = comp.bRepBodies.item(0)
        log("   pads healed flush: %s" % healed)
        left = [d for d in range(0, 360, 30)
                if _pad_faces(body, PAD_RING * math.cos(math.radians(d)), PAD_RING * math.sin(math.radians(d)))]
        log("   pads still in the front: %s; volume %.3f -> %.3f cm3, lumps %d" % (
            left, v0, body.volume, body.lumps.count))
        if failed or [d for d in left if d not in PADS_KEPT]:
            raise RuntimeError("pads that would not heal: %s" % (failed or left))

    elif step == "crest":
        occ, comp, body = _front(root)
        lay = _crest()
        v0 = body.volume
        # 1. v63's four shell screws move: plug each hole, clearance and counterbore, to past the
        #    plate's seat. The wide plug starts under the counterbore's floor, clear of the cover's lip.
        r_clr, r_cb, z_cb, over = V63_PLUG
        _extrude(comp, _circles(comp, "v63 shell screws, clearance plugged", SHELL_SCREWS_V63, r_clr),
                 PLATE_BACK_Z + over, join, bodies=[body])
        body = comp.bRepBodies.item(0)
        _extrude(comp, _circles(comp, "v63 shell screws, counterbore plugged", SHELL_SCREWS_V63, r_cb),
                 PLATE_BACK_Z + over - z_cb, join, start=z_cb, bodies=[body])
        body = comp.bRepBodies.item(0)
        v1 = body.volume
        log("   v63's four shell screw holes plugged: %.3f -> %.3f cm3" % (v0, v1))
        # 2. the plate over the block, square-edged, joined on
        _extrude(comp, _outline_profile(comp, lay, "front plate outline"), PLATE_WOOD_T, join,
                 start=PLATE_BACK_Z, bodies=[body])
        body = comp.bRepBodies.item(0)
        v2 = body.volume
        log("   plate z %.1f..%.1f joined on: %.3f -> %.3f cm3, lumps %d" % (
            PLATE_BACK_Z, CREST_FACE_Z, v1, v2, body.lumps.count))
        # 3. Under the plate the frame's top rolls away, to 11.6 at the top edge: those pockets of
        #    air would be shut in under the plate and could not be cut from either side. Fill them:
        #    a block from FILL_Z0 to the seat, inside the frame's own silhouette and the plate's
        #    outline, less the frame; of what is left keep only what reaches the seat. The cavities
        #    under the block have roofs below the seat (13.05 at the most), so they fall away.
        pl = comp.constructionPlanes.createInput()
        pl.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(SECTION_Z * MM))
        plane = comp.constructionPlanes.add(pl)
        plane.name = "frame section, z %.1f" % SECTION_Z
        sk = comp.sketches.add(plane)
        sk.name = "frame silhouette, z %.1f" % SECTION_Z
        sk.intersectWithSketchPlane([body])
        fill = _extrude(comp, _all_profiles(sk), PLATE_BACK_Z - FILL_Z0, new_body,
                        start=FILL_Z0 - SECTION_Z).bodies.item(0)
        fill.name = "fill"
        _extrude(comp, _outline_profile(comp, lay, "fill outline"), PLATE_BACK_Z - FILL_Z0, intersect,
                 start=FILL_Z0, bodies=[fill])
        tools = adsk.core.ObjectCollection.create()
        tools.add(body)
        ci = comp.features.combineFeatures.createInput(comp.bRepBodies.itemByName("fill"), tools)
        ci.operation = cut
        ci.isKeepToolBodies = True
        comp.features.combineFeatures.add(ci)
        pieces = [comp.bRepBodies.item(i) for i in range(comp.bRepBodies.count)
                  if comp.bRepBodies.item(i).name != FRONT_BODY]
        keep, gone = [], []
        for b in pieces:
            if b.lumps.count != 1:
                raise RuntimeError("fill: a piece of %d lumps; it cannot be sorted" % b.lumps.count)
            bb = b.boundingBox
            top = bb.maxPoint.z * 10
            (keep if top > PLATE_BACK_Z - 0.05 else gone).append(b)
            log("   fill piece x %5.1f..%5.1f  y %+5.1f..%+5.1f  z %5.2f..%5.2f  %.4f cm3 -> %s" % (
                bb.minPoint.x * 10, bb.maxPoint.x * 10, bb.minPoint.y * 10, bb.maxPoint.y * 10,
                bb.minPoint.z * 10, top, b.volume, "kept" if top > PLATE_BACK_Z - 0.05 else "dropped (a cavity)"))
        for b in gone:
            comp.features.removeFeatures.add(b)
        if keep:
            tools = adsk.core.ObjectCollection.create()
            for b in keep:
                tools.add(b)
            ci = comp.features.combineFeatures.createInput(comp.bRepBodies.itemByName(FRONT_BODY), tools)
            ci.operation = join
            ci.isKeepToolBodies = False
            comp.features.combineFeatures.add(ci)
        sk.isVisible = False
        plane.isLightBulbOn = False
        body = comp.bRepBodies.itemByName(FRONT_BODY)
        bb = body.boundingBox
        log("   front: %.3f -> %.3f cm3 with the fill, bodies %d, lumps %d; x %.1f..%.1f, half width %.2f, z %.2f..%.2f" % (
            v2, body.volume, comp.bRepBodies.count, body.lumps.count, bb.minPoint.x * 10, bb.maxPoint.x * 10,
            bb.maxPoint.y * 10, bb.minPoint.z * 10, bb.maxPoint.z * 10))
        if comp.bRepBodies.count != 1 or body.lumps.count != 1:
            raise RuntimeError("the front should be one body of one lump")

    elif step == "pockets":
        occ, comp, body = _front(root)
        lay = _crest()
        v0 = body.volume
        for part in lay["parts"]:
            sk = comp.sketches.add(comp.xYConstructionPlane)
            sk.name = "pocket - %s" % part["name"]
            sk.isComputeDeferred = True
            _spline(sk, [tuple(p) for p in part["pocket"][::2]], True)
            sk.isComputeDeferred = False
            if sk.profiles.count != 1:
                raise RuntimeError("%s: pocket gave %d profiles, wanted 1" % (part["name"], sk.profiles.count))
            _from_face(comp, sk.profiles.item(0), part["depth"], cut, body)
            body = comp.bRepBodies.item(0)
            log("   pocket %-10s %.2f deep, floor at z %.2f" % (part["name"], part["depth"], CREST_FACE_Z - part["depth"]))
        log("   front: %.3f -> %.3f cm3, lumps %d, bodies %d" % (v0, body.volume, body.lumps.count, comp.bRepBodies.count))
        report(occ)

    elif step == "screws":
        occ, comp, body = _front(root)
        lay = _crest()
        want = sorted((round(x, 2), round(y, 2)) for (x, y), _l, _f in FRONT_SCREWS)
        have = sorted((round(x, 2), round(y, 2)) for (x, y) in lay["screws"])
        if want != have:
            raise RuntimeError("FRONT_SCREWS %s and crest_layout.json's screws %s differ" % (want, have))
        v0 = body.volume
        top = CREST_FACE_Z + 1.0
        _from_face(comp, _circles(comp, "screws - clearance", [p for p, _l, _f in FRONT_SCREWS], FRONT_SCREW_CLR_R),
                   top + 1.0, cut, body, face_z=top)
        body = comp.bRepBodies.item(0)
        for floor in sorted(set(f for _p, _l, f in FRONT_SCREWS)):
            at = [p for p, _l, f in FRONT_SCREWS if f == floor]
            _from_face(comp, _circles(comp, "screws - counterbore to z %.1f" % floor, at, FRONT_SCREW_CB_R),
                       top - floor, cut, body, face_z=top)
            body = comp.bRepBodies.item(0)
        for (x, y), length, floor in FRONT_SCREWS:
            log("   M2.5 x %d at (%5.1f, %+5.1f): head on z %.1f, tip at z %.1f, so %.1f of thread in the cover" % (
                length, x, y, floor, floor - length, length - floor))
        log("   front: %.3f -> %.3f cm3, lumps %d" % (v0, body.volume, body.lumps.count))
        _write_front_mesh(body, "design")
        # what the eye's cover would need under each: a marker, like the back plate's four
        e = Eye()
        pilots = [cyl(e.pt(x, y, 0.0), e.pt(x, y, floor - length - 0.4), FRONT_PILOT_D / 2)
                  for (x, y), length, floor in FRONT_SCREWS]
        pocc = new_part(root, "eye_cover_pilots front (PROPOSAL)", pilots,
                        ["pilot for M2.5 x %d at (%.1f, %+.1f)" % (length, x, y) for (x, y), length, _f in FRONT_SCREWS])
        report(occ)
        report(pocc)
    elif step == "relief":
        occ, comp, body = _front(root)
        v0 = body.volume
        with open(os.path.join(HERE, RELIEF_FILE)) as fh:
            rel = json.load(fh)
        # 1. corner reliefs in the back cavities, so the 1/8 in cutter alone clears every servo
        groups = {}
        for r in rel.get("reliefs", []):
            groups.setdefault((round(r["z0"], 3), round(r["z1"], 3)), []).append(r)
        for (z0, z1), items in sorted(groups.items()):
            sk = comp.sketches.add(comp.xYConstructionPlane)
            sk.name = "relief z %.2f..%.2f" % (z0, z1)
            sk.isComputeDeferred = True
            for r in items:
                if "loop" in r:
                    _polyline(sk, [adsk.core.Point3D.create(x * MM, y * MM, 0.0) for (x, y) in r["loop"]])
                else:
                    sk.sketchCurves.sketchCircles.addByCenterRadius(
                        adsk.core.Point3D.create(r["x"] * MM, r["y"] * MM, 0.0), r["r"] * MM)
            sk.isComputeDeferred = False
            _extrude(comp, _all_profiles(sk), z1 - z0 + 0.5, cut, start=z0 - 0.5, bodies=[comp.bRepBodies.item(0)])
            log("   %d relief(s) from the back to z %.2f" % (len(items), z1))
        body = comp.bRepBodies.item(0)
        v1 = body.volume
        log("   reliefs: %.1f mm3 of wood off" % ((v0 - v1) * 1000))
        # 2. the eye's opening, offset outward so its edge is not a knife
        op = rel.get("opening")
        if OPENING_RELIEF and op and op.get("loop"):
            sk = comp.sketches.add(comp.xYConstructionPlane)
            sk.name = "eye opening, offset %.2f" % op.get("offset", 0.0)
            sk.isComputeDeferred = True
            _polyline(sk, [adsk.core.Point3D.create(x * MM, y * MM, 0.0) for (x, y) in _decimate(op["loop"], 0.01)])
            sk.isComputeDeferred = False
            if sk.profiles.count != 1:
                raise RuntimeError("the opening gave %d profiles, wanted 1" % sk.profiles.count)
            _extrude(comp, sk.profiles.item(0), op["z1"] - op["z0"] + 2.0, cut, start=op["z0"] - 1.0,
                     bodies=[comp.bRepBodies.item(0)])
            body = comp.bRepBodies.item(0)
            log("   opening offset %.2f: %.1f mm3 of wood off" % (op.get("offset", 0.0), (v1 - body.volume) * 1000))
        v2 = body.volume
        # 3. the pockets for the printed pivot block, from the split face
        with open(os.path.join(HERE, PIVOT_FILE)) as fh:
            piv = json.load(fh)
        for k, pk in enumerate(piv.get("front_pockets", [])):
            sk = comp.sketches.add(comp.xYConstructionPlane)
            sk.name = "pivot pocket %d" % (k + 1)
            if "box" in pk:
                x0, x1, y0, y1, z0, z1 = pk["box"]
                sk.sketchCurves.sketchLines.addTwoPointRectangle(
                    adsk.core.Point3D.create(x0 * MM, y0 * MM, 0.0), adsk.core.Point3D.create(x1 * MM, y1 * MM, 0.0))
            else:
                c = pk["cyl"]
                if abs(c["p0"][0] - c["p1"][0]) > 1e-6 or abs(c["p0"][1] - c["p1"][1]) > 1e-6:
                    raise RuntimeError("pivot pocket %d is a cylinder that is not vertical" % (k + 1))
                z0, z1 = sorted((c["p0"][2], c["p1"][2]))
                sk.sketchCurves.sketchCircles.addByCenterRadius(
                    adsk.core.Point3D.create(c["p0"][0] * MM, c["p0"][1] * MM, 0.0), c["r"] * MM)
            _extrude(comp, _all_profiles(sk), z1 - z0, cut, start=z0, bodies=[comp.bRepBodies.item(0)])
        body = comp.bRepBodies.item(0)
        log("   pivot pockets: %d, %.1f mm3 of wood off" % (len(piv.get("front_pockets", [])), (v2 - body.volume) * 1000))
        log("   front: %.3f -> %.3f cm3, lumps %d, bodies %d" % (v0, body.volume, body.lumps.count, comp.bRepBodies.count))
        if comp.bRepBodies.count != 1 or body.lumps.count != 1:
            raise RuntimeError("the reliefs cut the front in pieces")
        report(occ)
    elif step == "through":
        # The plate's overhang runs down through the whole piece (Kai, 2026-11-29). README,
        # "The eye's front: one wooden piece", "Through".
        occ, comp, body = _front(root)
        lay = _crest()
        v0 = body.volume
        # the frame's outer wall sits on the cover's register lip; its underside there is the rebate
        downs = sorted(round(f.boundingBox.minPoint.z * 10, 3) for f in body.faces
                       if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType
                       and f.evaluator.getNormalAtPoint(f.pointOnFace)[1].z < -0.999
                       and 0.5 < f.boundingBox.minPoint.z * 10 < 2.0)
        if not downs:
            raise RuntimeError("through: no rebate face found between z 0.5 and 2.0")
        z_reb = min(downs, key=lambda z: abs(z - THROUGH_Z0))
        if abs(z_reb - THROUGH_Z0) > 0.02:
            raise RuntimeError("through: the rebate is at z %.3f, THROUGH_Z0 says %.3f" % (z_reb, THROUGH_Z0))
        pl = comp.constructionPlanes.createInput()
        pl.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(SECTION_Z * MM))
        plane = comp.constructionPlanes.add(pl)
        plane.name = "through: frame section, z %.1f" % SECTION_Z
        sil = comp.sketches.add(plane)
        sil.name = "through: frame silhouette, z %.1f" % SECTION_Z
        sil.intersectWithSketchPlane([body])
        ears = _extrude(comp, _outline_profile(comp, lay, "through: plate outline"), PLATE_BACK_Z - THROUGH_Z0,
                        new_body, start=THROUGH_Z0).bodies.item(0)
        ears.name = "through"
        _extrude(comp, _all_profiles(sil), PLATE_BACK_Z - THROUGH_Z0 + 2.0, cut,
                 start=THROUGH_Z0 - 1.0 - SECTION_Z, bodies=[ears])
        pieces = [comp.bRepBodies.item(i) for i in range(comp.bRepBodies.count)
                  if comp.bRepBodies.item(i).name != FRONT_BODY]
        keep, gone = [], []
        for b in pieces:
            bb = b.boundingBox
            small = b.volume * 1000 < THROUGH_MIN_MM3
            (gone if small else keep).append(b)
            log("   through piece x %5.1f..%5.1f  y %+5.1f..%+5.1f  z %5.2f..%5.2f  %7.1f mm3, %d lump(s) -> %s" % (
                bb.minPoint.x * 10, bb.maxPoint.x * 10, bb.minPoint.y * 10, bb.maxPoint.y * 10,
                bb.minPoint.z * 10, bb.maxPoint.z * 10, b.volume * 1000, b.lumps.count,
                "dropped (a sliver)" if small else "kept"))
        for b in gone:
            comp.features.removeFeatures.add(b)
        if not keep:
            raise RuntimeError("through: nothing outside the frame under the plate")
        tools = adsk.core.ObjectCollection.create()
        for b in keep:
            tools.add(b)
        ci = comp.features.combineFeatures.createInput(comp.bRepBodies.itemByName(FRONT_BODY), tools)
        ci.operation = join
        ci.isKeepToolBodies = False
        comp.features.combineFeatures.add(ci)
        body = comp.bRepBodies.itemByName(FRONT_BODY)
        log("   overhang through to z %.2f: %.3f -> %.3f cm3 (+%.1f mm3), lumps %d, bodies %d" % (
            THROUGH_Z0, v0, body.volume, (body.volume - v0) * 1000, body.lumps.count, comp.bRepBodies.count))
        if comp.bRepBodies.count != 1 or body.lumps.count != 1:
            raise RuntimeError("through: the front is not one piece")
        report(occ)
    elif step == "smooth":
        # The plate's face and outline blended into the ring, no step (Kai, 2026-11-29). README,
        # "The eye's front: one wooden piece", "Smooth".
        occ, comp, body = _front(root)
        with open(os.path.join(HERE, SMOOTH_FILE)) as fh:
            sm = json.load(fh)
        v0 = body.volume
        prof, base, z_lo = sm["ramp"]["profile_xz"], sm["ramp"]["base_z"], sm["through_z0"]

        def ramp_body(name, z_bottom):
            sk = comp.sketches.add(comp.xZConstructionPlane)
            sk.name = name
            inv = sk.transform.copy()
            inv.invert()

            def sp(x, z):
                q = adsk.core.Point3D.create(x * MM, 0.0, z * MM)
                q.transformBy(inv)
                return adsk.core.Point3D.create(q.x, q.y, 0.0)
            sk.isComputeDeferred = True
            pts = adsk.core.ObjectCollection.create()
            for (x, z) in prof[:-1]:
                pts.add(sp(x, z))
            spl = sk.sketchCurves.sketchFittedSplines.add(pts)
            lines = sk.sketchCurves.sketchLines
            a = lines.addByTwoPoints(spl.endSketchPoint, sp(*prof[-1]))
            b = lines.addByTwoPoints(a.endSketchPoint, sp(prof[-1][0], z_bottom))
            c = lines.addByTwoPoints(b.endSketchPoint, sp(prof[0][0], z_bottom))
            lines.addByTwoPoints(c.endSketchPoint, spl.startSketchPoint)
            sk.isComputeDeferred = False
            if sk.profiles.count != 1:
                raise RuntimeError("%s gave %d profiles, wanted 1" % (name, sk.profiles.count))
            ext = comp.features.extrudeFeatures
            inp = ext.createInput(sk.profiles.item(0), new_body)
            inp.setSymmetricExtent(adsk.core.ValueInput.createByReal(100.0 * MM), True)
            bd = ext.add(inp).bodies.item(0)
            bd.name = name
            return bd

        def combine(target, tools_, op, keep):
            coll = adsk.core.ObjectCollection.create()
            for t in tools_:
                coll.add(t)
            ci = comp.features.combineFeatures.createInput(target, coll)
            ci.operation = op
            ci.isKeepToolBodies = keep
            return comp.features.combineFeatures.add(ci)

        def others():
            return [comp.bRepBodies.item(i) for i in range(comp.bRepBodies.count)
                    if comp.bRepBodies.item(i).name != FRONT_BODY]

        # A. the shoulders: each curve, from the rebate up to the ramp, outside the ring and the plate
        sk = comp.sketches.add(comp.xYConstructionPlane)
        sk.name = "smooth: shoulder curves"
        sk.isComputeDeferred = True
        for cnr in sm["corners"]:
            loop = cnr["loop"]
            n_curve = len(loop) - 3
            coll = adsk.core.ObjectCollection.create()
            for (x, y) in loop[:n_curve]:
                coll.add(adsk.core.Point3D.create(x * MM, y * MM, 0.0))
            spl = sk.sketchCurves.sketchFittedSplines.add(coll)
            prev = spl.endSketchPoint
            for (x, y) in loop[n_curve:]:
                prev = sk.sketchCurves.sketchLines.addByTwoPoints(
                    prev, adsk.core.Point3D.create(x * MM, y * MM, 0.0)).endSketchPoint
            sk.sketchCurves.sketchLines.addByTwoPoints(prev, spl.startSketchPoint)
        sk.isComputeDeferred = False
        if sk.profiles.count != len(sm["corners"]):
            raise RuntimeError("the shoulder curves gave %d profiles, wanted %d" % (sk.profiles.count, len(sm["corners"])))
        feat = _extrude(comp, _all_profiles(sk), CREST_FACE_Z + 1.0 - z_lo, new_body, start=z_lo)
        shoulders = [feat.bodies.item(i) for i in range(feat.bodies.count)]
        for i, bd in enumerate(shoulders):
            bd.name = "smooth: shoulder %d" % (i + 1)
        ramp_a = ramp_body("smooth: ramp from the rebate", z_lo)
        for bd in shoulders:
            combine(bd, [ramp_a], ops.IntersectFeatureOperation, True)
        comp.features.removeFeatures.add(ramp_a)
        pieces = others()
        for b in pieces:
            bb = b.boundingBox
            log("   shoulder piece x %5.1f..%5.1f  y %+5.1f..%+5.1f  z %5.2f..%5.2f  %6.1f mm3" % (
                bb.minPoint.x * 10, bb.maxPoint.x * 10, bb.minPoint.y * 10, bb.maxPoint.y * 10,
                bb.minPoint.z * 10, bb.maxPoint.z * 10, b.volume * 1000))
        combine(comp.bRepBodies.itemByName(FRONT_BODY), pieces, join, False)
        body = comp.bRepBodies.itemByName(FRONT_BODY)
        v1 = body.volume
        log("   shoulders: %.1f mm3 joined, lumps %d" % ((v1 - v0) * 1000, body.lumps.count))

        # B. the ramp over the ring: only over the ring's upper face (its footprint, projected),
        #    never in the opening or a counterbore, and only what stands above that face (what
        #    is left under it touches the ramp's base and is the lid chamfer: dropped)
        ramp_b = ramp_body("smooth: ramp over the ring", base)
        faces = []
        for f in body.faces:
            bb = f.boundingBox
            if bb.minPoint.x * 10 < SMOOTH_FACE_X[0] or bb.maxPoint.x * 10 > SMOOTH_FACE_X[1]:
                continue
            if bb.maxPoint.z * 10 < SMOOTH_FACE_ZMIN or f.area * 100 < 0.5:
                continue
            if f.evaluator.getNormalAtPoint(f.pointOnFace)[1].z < 0.2:
                continue
            faces.append(f)
        log("   the ring's upper face: %d face(s), %.1f mm2" % (len(faces), sum(f.area for f in faces) * 100))
        if not faces:
            raise RuntimeError("smooth: the ring's upper face was not found")
        sec = comp.sketches.add(comp.xYConstructionPlane)
        sec.name = "smooth: the ring's upper face, projected"
        for f in faces:
            sec.project(f)
        _extrude(comp, _all_profiles(sec), CREST_FACE_Z + 2.0 - base, intersect, start=base, bodies=[ramp_b])
        with open(os.path.join(HERE, RELIEF_FILE)) as fh:
            op = json.load(fh)["opening"]
        sko = comp.sketches.add(comp.xYConstructionPlane)
        sko.name = "smooth: the opening"
        sko.isComputeDeferred = True
        _polyline(sko, [adsk.core.Point3D.create(x * MM, y * MM, 0.0) for (x, y) in _decimate(op["loop"], 0.01)])
        sko.isComputeDeferred = False
        _extrude(comp, sko.profiles.item(0), CREST_FACE_Z + 3.0, cut, start=-1.0, bodies=[ramp_b])
        _extrude(comp, _circles(comp, "smooth: counterbores kept open", [xy for (xy, _, _) in FRONT_SCREWS],
                                FRONT_SCREW_CB_R), CREST_FACE_Z + 3.0, cut, start=-1.0, bodies=[ramp_b])
        combine(ramp_b, [body], cut, True)
        keep, gone = [], []
        for b in others():
            bb = b.boundingBox
            above = bb.minPoint.z * 10 > base + 0.05
            big = b.volume * 1000 >= THROUGH_MIN_MM3
            (keep if above and big else gone).append(b)
            log("   ramp piece x %5.1f..%5.1f  y %+5.1f..%+5.1f  z %5.2f..%5.2f  %7.2f mm3 -> %s" % (
                bb.minPoint.x * 10, bb.maxPoint.x * 10, bb.minPoint.y * 10, bb.maxPoint.y * 10,
                bb.minPoint.z * 10, bb.maxPoint.z * 10, b.volume * 1000,
                "kept" if (above and big) else ("dropped (under the face)" if not above else "dropped (a sliver)")))
        for b in gone:
            comp.features.removeFeatures.add(b)
        if not keep:
            raise RuntimeError("smooth: the ramp added nothing over the ring")
        combine(comp.bRepBodies.itemByName(FRONT_BODY), keep, join, False)
        body = comp.bRepBodies.itemByName(FRONT_BODY)
        log("   ramp: %.1f mm3 joined. Front %.3f -> %.3f cm3, lumps %d, bodies %d" % (
            (body.volume - v1) * 1000, v0, body.volume, body.lumps.count, comp.bRepBodies.count))
        if comp.bRepBodies.count != 1 or body.lumps.count != 1:
            raise RuntimeError("smooth: the front is not one piece")
        report(occ)
    elif step in ("chamfer", "chamfertest"):
        occ, comp, body = _front(root)
        cf = comp.features.chamferFeatures
        if any(cf.item(i).name == "front chamfer" for i in range(cf.count)):
            raise RuntimeError("chamfer: the front is chamfered already; rebuild it from 'copy' to change it")
        v_raw = body.volume
        walls = _front_smooth_walls(comp, FRONT_CHAMFER_R_OPEN)
        body = comp.bRepBodies.itemByName(FRONT_BODY)
        for (L, n, gp) in walls:
            log("   smoothed a traced wall: %.1f mm long, %d fit points, largest gap to the old wall %.3f" % (L, n, gp))
        log("   walls smoothed: %d; front %.4f -> %.4f cm3, lumps %d" % (len(walls), v_raw, body.volume, body.lumps.count))
        edges, tops = _front_perimeter(body, FRONT_CHAMFER_R_OPEN)
        inner = [ed for f in tops for lp in f.loops if not lp.isOuter for ed in lp.edges]
        mm = _app().measureManager       # it measures in the assembly's context, so proxies
        pi = [ed.createForAssemblyContext(occ) for ed in inner]
        def gap_of(es):                  # least distance from these outline edges to a pocket or counterbore
            pe = [ed.createForAssemblyContext(occ) for ed in es]
            return min(mm.measureMinimumDistance(a, b).value for a in pe for b in pi) / MM if pi and pe else 99.0
        v0 = body.volume
        face_z = max(ed.pointOnEdge.z for ed in edges)
        # Two features, the only split Fusion takes (README, "Chamfered front"): the plate's own outline
        # at the face's height, then everything lower (the shoulder curves and the ring), chained. The
        # pieces at the face's height shorter than 2 mm (the plate's lower corners, where the shoulders
        # begin, and slivers there) break every set that holds them, so they stay square.
        groups = (("front chamfer", lambda e: e.pointOnEdge.z > face_z - 0.005 and e.length / MM >= 2.0,
                   FRONT_CHAMFER, False),
                  ("front chamfer, shoulders and ring", lambda e: e.pointOnEdge.z < face_z - 0.1,
                   FRONT_CHAMFER_LOW, True))
        sizes, counts, gaps = [], [], []
        for (fname, sel, want, chain) in groups:
            gap = gap_of([e for e in _front_perimeter(comp.bRepBodies.itemByName(FRONT_BODY), FRONT_CHAMFER_R_OPEN)[0] if sel(e)])
            gaps.append(gap)
            size, done, n = min(want, gap - FRONT_CHAMFER_LAND), 0.0, 0
            while size >= 0.5 and not done:
                es = [e for e in _front_perimeter(comp.bRepBodies.itemByName(FRONT_BODY), FRONT_CHAMFER_R_OPEN)[0] if sel(e)]
                coll = adsk.core.ObjectCollection.create()
                for ed in es:
                    coll.add(ed)
                try:
                    inp = cf.createInput2()
                    inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(
                        coll, adsk.core.ValueInput.createByReal(size * MM), chain)
                    cf.add(inp).name = fname
                    done, n = size, len(es)
                except RuntimeError:
                    size -= 0.25
            if not done:
                raise RuntimeError("chamfer: Fusion took no '%s'" % fname)
            sizes.append(done)
            counts.append(n)
        body = comp.bRepBodies.itemByName(FRONT_BODY)
        log("   chamfer %.2f on the plate's outline (%d edges, asked %.2f), %.2f on the shoulders and ring (%d edges, asked %.2f); %d short corner pieces left square" % (
            sizes[0], counts[0], FRONT_CHAMFER, sizes[1], counts[1], FRONT_CHAMFER_LOW, len(edges) - counts[0] - counts[1]))
        log("   least gap to a pocket or counterbore: %.2f from the plate's outline, %.2f from the shoulders and ring; front %.3f -> %.3f cm3, lumps %d" % (
            gaps[0], gaps[1], v0, body.volume, body.lumps.count))
        if comp.bRepBodies.count != 1 or body.lumps.count != 1:
            raise RuntimeError("chamfer: the front is not one piece")
        report(occ)
        if step == "chamfertest":
            raise RuntimeError("chamfertest: rolled back, as asked")
    else:
        raise RuntimeError("frontplate: no step called %r" % step)
    for i in range(root.occurrences.count):            # the build sketches only clutter the views
        if root.occurrences.item(i).component.name == FRONT_NAME:
            sks = root.occurrences.item(i).component.sketches
            for j in range(sks.count):
                sks.item(j).isVisible = False
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()


def stage_pivot():
    """The printed block that carries the pitch axle, as what the eye's back cover has to gain:
    the block of eye_pivot.json less the cover as it is. docs/eye-pivot.md."""
    doc, des = need_master()
    root = des.rootComponent
    e = Eye()
    with open(os.path.join(HERE, PIVOT_FILE)) as fh:
        piv = json.load(fh)
    eye, found = _eye_bodies(root, ("Back cover",))
    out, names = [], []
    for cap in piv.get("caps", []):
        body = None
        for sol in cap["solids"]:
            if "box" in sol:
                t = e.box(*sol["box"])
            else:
                c = sol["cyl"]
                t = cyl(e.pt(*c["p0"]), e.pt(*c["p1"]), c["r"])
            if body is None:
                if sol["op"] != "add":
                    raise RuntimeError("%s: its first solid has to be an add" % cap["name"])
                body = t
            elif sol["op"] == "add":
                add(body, t, cap["name"])
            else:
                sub(body, t, cap["name"])
        v0 = body.volume
        sub(body, _tbm().copy(found[0][1]), "the cover as it is")
        log("   %s: %.1f mm3 as designed, %.1f mm3 of it new to the cover, lumps %d" % (
            cap["name"], v0 * 1000, body.volume * 1000, body.lumps.count))
        out.append(body)
        names.append("%s (printed: what the cover gains)" % cap["name"])
    occ = new_part(root, PIVOT_NAME, out, names)
    report(occ)
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()


def stage_crest():
    """The star and the two moons, seated in the plate's pockets. Their own
    traced outlines, standing as proud as the real ones will. Not lit."""
    doc, des = need_master()
    root = des.rootComponent
    lay = _crest()
    e = Eye()
    name = "star_and_moons"
    drop(root, name)
    drop(root, name + " (PROPOSAL)")
    occ = root.occurrences.addNewComponent(e.matrix())
    comp = occ.component
    comp.name = name
    new_body = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    for part in lay["parts"]:
        sk = comp.sketches.add(comp.xYConstructionPlane)
        sk.name = part["name"]
        sk.isComputeDeferred = True
        _spline(sk, [tuple(p) for p in part["stone"][::2]], True)
        sk.isComputeDeferred = False
        if sk.profiles.count != 1:
            raise RuntimeError("%s: outline gave %d profiles, wanted 1" % (part["name"], sk.profiles.count))
        floor = CREST_FACE_Z - part["depth"]
        body = _extrude(comp, sk.profiles.item(0), part["thick"], new_body,
                        start=floor + CREST_GAP).bodies.item(0)
        body.name = "%s (stone, not lit)" % part["name"]
        top = max(body.faces, key=lambda f: f.boundingBox.minPoint.z)
        edges = adsk.core.ObjectCollection.create()
        for ed in top.edges:
            edges.add(ed)
        # A crescent's horns are narrower than the round its body could take, and a
        # fillet that does not fit fails outright - so halve it until it goes on.
        r, done = STONE_EDGE_F * part["thick"], 0.0
        while r > 0.2 and not done:
            fi = comp.features.filletFeatures.createInput()
            fi.addConstantRadiusEdgeSet(edges, adsk.core.ValueInput.createByReal(r * MM), True)
            try:
                comp.features.filletFeatures.add(fi)
                done = r
            except RuntimeError:
                r /= 2
        log("   %-10s seated at z %.2f, %.2f proud of the plate, top edge rounded %.2f" % (
            part["name"], floor, part["thick"] - part["depth"], done))
    report(occ)
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()


def stage_eyeshown():
    """Copies of the linked bodies that need a look of their own. A linked
    body cannot be given one from here - setting it through the link edits the
    eye's own document - so the copy carries it and the original is hidden."""
    doc, des = need_master()
    root = des.rootComponent
    eye, found = _eye_bodies(root, SHOWN_SRC)
    occ = new_part(root, SHOWN_NAME, [_tbm().copy(b) for (b, _px) in found], [b.name for (b, _px) in found],
                   eye.transform2)
    for (_b, px) in found:
        px.isLightBulbOn = False
    report(occ)
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()


# ===========================================================================
# STAGE: ears - the ear electrode caps, as STEP
# ===========================================================================

EAR_FILES = {"L": ("ear_cap_L", "ear_cap_left", -1), "R": ("ear_cap_R", "ear_cap_right", +1)}
EAR_MIRROR = {"R": "ear_cap_left"}   # R built as L mirrored in x, since its own STEP will not import (README, "Ear caps")


def stage_ears(which):
    """One cap per call: stage('ears', 'L'), then stage('ears', 'R').

    Two things about ImportManager cost a round each, and both show up as the
    same "3 : failed to find product":
      * walking every open document's products first - which is how
        need_master() finds the master - so this stage only ever looks at the
        ACTIVE document and insists that it is the master;
      * a second import in the same script, after the first one's occurrence
        has been renamed and moved. Hence one per call.
    A third, 2026-12-01: adsk.doEvents() before the import. And some files will
    not import at all, hence EAR_MIRROR (README, "Ear caps").
    """
    name, stem, side = EAR_FILES[which]
    src = EAR_MIRROR.get(which, stem)
    des = adsk.fusion.Design.cast(_app().activeProduct)
    if not des or not des.attributes.itemByName(MARK_GROUP, MARK_NAME):
        raise RuntimeError("'%s' has to be the active document for this stage" % DOC_NAME)
    root = des.rootComponent
    # import first, then delete the old cap: deleting first makes the import raise (README, "Ear caps")
    old = [root.occurrences.item(i) for i in range(root.occurrences.count)
           if root.occurrences.item(i).component.name in (name, stem)]
    look = None
    if old and old[0].component.bRepBodies.count:
        look = old[0].component.bRepBodies.item(0).appearance
    before = root.occurrences.count
    opts = _app().importManager.createSTEPImportOptions(os.path.join(HERE, "step", src + ".step"))
    _app().importManager.importToTarget2(opts, root)
    adsk.doEvents()
    if root.occurrences.count != before + 1:
        raise RuntimeError("STEP import of %s made %d occurrences" % (src, root.occurrences.count - before))
    occ = root.occurrences.item(root.occurrences.count - 1)
    if src != stem:
        comp = occ.component
        if comp.bRepBodies.count != 1:
            raise RuntimeError("%s came in as %d bodies" % (src, comp.bRepBodies.count))
        body = comp.bRepBodies.item(0)
        ents = adsk.core.ObjectCollection.create()
        ents.add(body)
        comp.features.mirrorFeatures.add(comp.features.mirrorFeatures.createInput(ents, comp.yZConstructionPlane))
        comp.features.removeFeatures.add(body)
        if comp.bRepBodies.count != 1:
            raise RuntimeError("mirroring %s left %d bodies" % (src, comp.bRepBodies.count))
    for o in old:
        o.deleteMe()
    occ.component.name = name
    if look is not None:
        for i in range(occ.component.bRepBodies.count):
            occ.component.bRepBodies.item(i).appearance = look
    # cap native: x across, y along it, z through it with the open contact face at 0.
    # Contact face toward the head, tab hanging down.
    m = adsk.core.Matrix3D.create()
    m.setWithCoordinateSystem(P((side * EAR_POS[0], EAR_POS[1], EAR_POS[2])),
                              V((0, side, 0)), V((0, 0, -1)), V((-side, 0, 0)))
    occ.transform2 = m
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()
    vol = sum(occ.component.bRepBodies.item(i).volume for i in range(occ.component.bRepBodies.count))
    log("   %s imported%s and parked at the %s earlobe, %.3f cm3, replaced %d old" % (
        name, "" if src == stem else " (from %s, mirrored in x)" % src,
        "right" if side > 0 else "left", vol, len(old)))


# ===========================================================================
# STAGE: finish, check
# ===========================================================================

def stage_finish():
    doc, des = need_master()
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()
    root = des.rootComponent
    log("%s: %d top-level components, timeline %d, modified %s" % (
        doc.name, root.occurrences.count, des.timeline.count, doc.isModified))
    for i in range(root.occurrences.count):
        o = root.occurrences.item(i)
        bb = o.boundingBox
        log("   %-34s %s  x %7.1f..%6.1f  y %7.1f..%6.1f  z %7.1f..%6.1f" % (
            o.component.name, "link" if o.isReferencedComponent else "    ",
            bb.minPoint.x * 10, bb.maxPoint.x * 10, bb.minPoint.y * 10, bb.maxPoint.y * 10,
            bb.minPoint.z * 10, bb.maxPoint.z * 10))
    # A timeline GROUP (each STEP import makes one) reports "unknown", which is
    # not a fault. Only warnings and errors count.
    hs = adsk.fusion.FeatureHealthStates
    unhealthy = 0
    for i in range(des.timeline.count):
        it = des.timeline.item(i)
        if not it.isGroup and it.healthState in (hs.WarningFeatureHealthState, hs.ErrorFeatureHealthState):
            unhealthy += 1
            log("   UNHEALTHY timeline %d %s: %s" % (i, it.name, it.errorOrWarningMessage))
    log("   timeline warnings and errors: %d" % unhealthy)
    _app().activeViewport.fit()


OWN = ("eye_saddle", "eye_backplate", "arm_straight_R", "arm_straight_L", "arm_diagonal_R",
       "arm_diagonal_L", "stone_green", "stone_yellow", "stone_pink", "stone_gray",
       "hub_cover_R", "hub_cover_L", FRONT_NAME, PIVOT_NAME, "star_and_moons", BACK_NAME)


def _overlap(a, b):
    amin, amax, bmin, bmax = a.minPoint, a.maxPoint, b.minPoint, b.maxPoint
    return not (amax.x < bmin.x or bmax.x < amin.x or amax.y < bmin.y or bmax.y < amin.y
                or amax.z < bmin.z or bmax.z < amin.z)


def _solids(occ, path=""):
    """Every visible solid under an occurrence, as assembly-context proxies."""
    out = []
    here = path + occ.component.name
    for i in range(occ.bRepBodies.count):
        b = occ.bRepBodies.item(i)
        if b.isSolid and b.isLightBulbOn:
            out.append((here + " :: " + b.name, b))
    for i in range(occ.childOccurrences.count):
        ch = occ.childOccurrences.item(i)
        if ch.isLightBulbOn:
            out.extend(_solids(ch, here + " / "))
    return out


def stage_check(groups=None):
    """Interference of everything this script builds against everything solid.

    Meshes cannot be tested here - the spring arms and the wooden covers are
    meshes in the headband document - so those are checked offline, from the
    STLs. See README.md.
    """
    doc, des = need_master()
    root = des.rootComponent
    mine, rest = [], []
    for i in range(root.occurrences.count):
        o = root.occurrences.item(i)
        n = o.component.name
        if n in OWN:
            if groups is None or n in groups:
                mine.extend(_solids(o))
            rest.extend(_solids(o))
        elif n.startswith(("head", "eye_cover_pilots", "ear_cap")) or SRC_PENDANT in n:
            continue
        else:
            rest.extend(_solids(o))
    log("check: %d of this script's solids against %d solids" % (len(mine), len(rest)))
    hits = 0
    for (na, a) in mine:
        for (nb, b) in rest:
            if na >= nb and nb.split(" :: ")[0] in OWN:
                continue  # each pair of our own once, and never a body against itself
            if "(reference)" in na and "(reference)" in nb:
                continue
            if not _overlap(a.boundingBox, b.boundingBox):
                continue
            ta, tb = _tbm().copy(a), _tbm().copy(b)
            try:
                ok = _tbm().booleanOperation(ta, tb, adsk.fusion.BooleanTypes.IntersectionBooleanType)
                vol = ta.volume * 1000.0 if ok else 0.0
            except Exception:
                vol = 0.0
            if vol > 0.05:
                hits += 1
                log("   CLASH %8.2f mm3   %s   x   %s" % (vol, na, nb))
    log("check: %d interfering pair(s) over 0.05 mm3" % hits)


# What everything is shown as, and what this script's own bodies are made of.
#
# A linked part can only be given a look from here through its OCCURRENCE: that
# is an override kept in this document. Setting one on a linked BODY writes into
# the other document's data instead - see docs/handoff.md, Traps - so the eye,
# whose bodies all sit in one component, gets one look for the lot, and the two
# parts of it that need their own (the front plate, the eyeball) are copies.
APPEARANCE_LIB = "Fusion Appearance Library"
MATERIAL_LIBS = ("Fusion Material Library", "Fusion Additive Material Library")
WOOD_LOOK = "Oak"   # a light wood, so it reads apart from the black PLA; no stock is chosen
LOOKS = (
    ("arm_", "", "Aluminum - Satin"),
    ("eye_front", "", WOOD_LOOK),
    ("eye_pivot_block", "", "Plastic - Matte (Black)"),
    ("eye_back", "", "Plastic - Matte (Black)"),
    ("eye_shown", "Eyeball (glue in) :: Eye shell", "Plastic - Glossy (White)"),
    ("eye_shown", "Eyeball (glue in) :: Iris", "Paint - Enamel Glossy (Blue)"),
    ("eye_shown", "Eyeball (glue in) :: Pupil", "Paint - Enamel Glossy (Black)"),
    ("eye_saddle", "", "Plastic - Matte (Black)"),
    ("eye_backplate", "", "Plastic - Matte (Black)"),
    ("eye_cover_pilots", "", "Plastic - Matte (Red)"),
    ("ear_cap", "", "Plastic - Matte (Black)"),
    ("stone_", "cradle", "Plastic - Matte (White)"),
    ("stone_", "led_cap", "Plastic - Matte (White)"),
    ("stone_", "led_cover", WOOD_LOOK),
    ("stone_", "spacer ring", "Aluminum - Satin"),
    ("stone_", "LED back", "Aluminum - Satin"),
    ("hub_cover", "", WOOD_LOOK),
    ("star_and_moons", "star", "Plastic - Translucent Glossy (Yellow)"),
    ("star_and_moons", "moon_green", "Plastic - Translucent Glossy (Green)"),
    ("star_and_moons", "moon_white", "Plastic - Translucent Glossy (White)"),
    ("stone_", "LED", "Plastic - Translucent Glossy (White)"),
    ("stone_green", "stone", "Plastic - Translucent Glossy (Green)"),
    ("stone_yellow", "stone", "Plastic - Translucent Glossy (Yellow)"),
    ("stone_pink", "stone", "Plastic - Translucent Glossy (Red)"),
    ("stone_gray", "stone", "Plastic - Translucent Glossy (Gray)"),
)
# (linked document, prefix of the part's name inside it or None for the whole link, look).
# The first line that fits a part is the one it gets.
LINK_LOOKS = (
    (SRC_EYE, None, "Plastic - Matte (Black)"),
    (SRC_HEADBAND, "wood_", WOOD_LOOK),
    (SRC_HEADBAND, "", "Plastic - Matte (Black)"),
    (SRC_PENDANT, "", "Plastic - Matte (Black)"),
)
# Physical materials, for weight. 6082 is not in Fusion's library; 6061 is the
# same density. The first line that fits a body is the one it gets.
# Two that Fusion's libraries do not have: name -> (copied from, density in kg/m3).
CUSTOM_MATERIALS = {"PLA": ("ABS Plastic", 1240.0), "Quartz": ("Glass", 2650.0)}
MATERIALS = (
    ("arm_", "", "Aluminum 6061"),
    ("eye_front", "", "Oak, White"),
    ("eye_pivot_block", "", "PLA"),
    ("eye_back", "", "PLA"),
    ("hub_cover", "", "Oak, White"),
    ("stone_", "led_cover", "Oak, White"),
    ("stone_", "stone", "Quartz"),
    ("star_and_moons", "", "Quartz"),
    ("eye_shown", "", "PLA"),
    ("eye_saddle", "", "PLA"),
    ("eye_backplate", "", "PLA"),
    ("ear_cap", "", "PLA"),
    ("stone_", "cradle", "PLA"),
    ("stone_", "led_cap", "PLA"),
    ("stone_", "spacer ring", "Aluminum 6061"),
    ("stone_", "LED back", "Aluminum 6061"),
)


def stage_looks():
    doc, des = need_master()
    root = des.rootComponent
    lib = _app().materialLibraries.itemByName(APPEARANCE_LIB)
    in_lib = set(lib.appearances.item(i).name for i in range(lib.appearances.count))
    cache, mcache = {}, {}

    def look(name):
        if name not in cache:
            mine = [des.appearances.item(i) for i in range(des.appearances.count)
                    if des.appearances.item(i).name == name]
            if mine:
                cache[name] = mine[0]
            elif name in in_lib:
                cache[name] = des.appearances.addByCopy(lib.appearances.itemByName(name), name)
            else:
                cache[name] = None
                log("   no appearance called '%s' - skipped" % name)
        return cache[name]

    def in_libs(name):
        for ln in MATERIAL_LIBS:
            ml = _app().materialLibraries.itemByName(ln)
            for i in range(ml.materials.count if ml else 0):
                if ml.materials.item(i).name == name:
                    return ml.materials.item(i)
        return None

    def material(name):
        if name not in mcache:
            found = None
            for i in range(des.materials.count):
                if des.materials.item(i).name == name:
                    found = des.materials.item(i)
            if not found and name in CUSTOM_MATERIALS:
                base, density = CUSTOM_MATERIALS[name]
                found = des.materials.addByCopy(in_libs(base), name)
                found.materialProperties.itemById("structural_Density").value = density
                log("   made material '%s' from '%s' at %.0f kg/m3" % (name, base, density))
            found = found or in_libs(name)
            if not found:
                log("   no material called '%s' - those bodies keep the default" % name)
            mcache[name] = found
        return mcache[name]

    n = nm = 0
    for i in range(root.occurrences.count):
        o = root.occurrences.item(i)
        o.isLightBulbOn = True
        if o.isReferencedComponent:
            continue
        comp = o.component
        for j in range(comp.bRepBodies.count):
            b = comp.bRepBodies.item(j)
            for (cprefix, bprefix, name) in MATERIALS:      # before the look: a material brings its own
                if comp.name.startswith(cprefix) and b.name.startswith(bprefix):
                    m = material(name)
                    if m:
                        b.material = m
                        nm += 1
                    break
            for (cprefix, bprefix, name) in LOOKS:
                if comp.name.startswith(cprefix) and b.name.startswith(bprefix):
                    a = look(name)
                    if a:
                        b.appearance = a
                        n += 1
            if comp.name.startswith("head"):
                b.opacity = 0.35
    log("   %d bodies given a material, %d an appearance" % (nm, n))

    links, nl = _linked(root), 0
    for src, occ in links.items():
        whole = [name for (s, prefix, name) in LINK_LOOKS if s == src and prefix is None]
        if whole and look(whole[0]):
            occ.appearance = look(whole[0])
            nl += 1
            continue
        for k in range(occ.childOccurrences.count):
            ch = occ.childOccurrences.item(k)
            for (s, prefix, name) in LINK_LOOKS:
                if s == src and prefix is not None and ch.component.name.startswith(prefix):
                    if look(name):
                        ch.appearance = look(name)
                        nl += 1
                    break
    log("   %d linked parts given a look, as overrides kept in this document" % nl)
    for i in range(_app().documents.count):
        d = _app().documents.item(i)
        if d.name in (SRC_HEADBAND, SRC_EYE, SRC_PENDANT):
            log("      %-22s version %s%s" % (d.name, d.dataFile.versionNumber, "  (flagged modified)" if d.isModified else ""))


def _meshes(occ, path=""):
    out = []
    here = path + occ.component.name
    for i in range(occ.component.meshBodies.count):
        mb = occ.component.meshBodies.item(i)
        if mb.isLightBulbOn:
            out.append((here + " :: " + mb.name, mb))
    for i in range(occ.childOccurrences.count):
        ch = occ.childOccurrences.item(i)
        if ch.isLightBulbOn:
            out.extend(_meshes(ch, here + " / "))
    return out


def stage_meshcheck():
    """The spring arms and wooden covers are MESHES in the headband document,
    so stage_check cannot see them. This asks instead whether any of their
    vertices lies inside one of this script's solids.

    Only valid while the headband is inserted at identity, which it is: the
    mesh nodes are read in the headband's own frame. It is a vertex test, so a
    thin part passing clean through a triangle would be missed - the meshes
    here are fine enough (0.3-1 mm facets) that nothing built so far could.
    """
    doc, des = need_master()
    root = des.rootComponent
    band = _linked(root).get(SRC_HEADBAND)
    if not band:
        raise RuntimeError("the headband is not linked in")
    mine = []
    for i in range(root.occurrences.count):
        o = root.occurrences.item(i)
        if o.component.name in OWN:
            mine.extend((n, b) for (n, b) in _solids(o) if "(reference)" not in n)
    inside = adsk.fusion.PointContainment.PointInsidePointContainment
    total = 0
    for (mname, mb) in _meshes(band):
        xyz = mb.displayMesh.nodeCoordinatesAsDouble
        n = len(xyz) // 3
        for (bname, b) in mine:
            bb = b.boundingBox
            lo, hi = bb.minPoint, bb.maxPoint
            hit = near = 0
            for k in range(n):
                x, y, z = xyz[3 * k], xyz[3 * k + 1], xyz[3 * k + 2]
                if x < lo.x or x > hi.x or y < lo.y or y > hi.y or z < lo.z or z > hi.z:
                    continue
                near += 1
                if b.pointContainment(adsk.core.Point3D.create(x, y, z)) == inside:
                    hit += 1
            if near:
                log("   %-44s %6d nodes in the box of %-34s %d inside it" % (mname, near, bname, hit))
            total += hit
    log("meshcheck: %d mesh vertices inside this script's solids" % total)


# Named views. The document is y-up like every other one here, and the band
# frame is z-up, so the view cube's "front" looks down on the head. These are
# the views that show it as worn.   name: (camera direction from the target,
# up, width of the view in mm, target)
VIEWS = {
    "WORN front": ((0, 1, 0), (0, 0, 1), 300.0, (0, 60, 20)),
    "WORN side": ((1, 0, 0), (0, 0, 1), 300.0, (0, 60, 20)),
    "WORN three-quarter": ((0.55, 0.75, 0.30), (0, 0, 1), 320.0, (0, 60, 20)),
    "WORN top": ((0, 0, 1), (0, 1, 0), 300.0, (0, 40, 0)),
    "WORN back of eye": ((0.5, -0.75, 0.35), (0, 0, 1), 200.0, (0, 105, 15)),
    "EYE hub close-up": ((0.65, 0.65, 0.35), (0, 0, 1), 150.0, (30, 105, 5)),
    "EYE front close-up": ((0.0, 1.0, 0.12), (0, 0, 1), 170.0, (0, 110, 28)),
    "ARM engraving": ((0.25, 0.95, 0.2), (0, 0, 1), 90.0, (72, 108, -4)),
    "EYE plate": ((0.0, 1.0, 0.22), (0, 0, 1), 125.0, (0, 140, 44)),
    "EYE plate three-quarter": ((0.5, 0.8, 0.3), (0, 0, 1), 140.0, (0, 135, 40)),
    "ALL with pendant": ((0.45, 0.85, 0.15), (0, 0, 1), 520.0, (0, 60, -130)),
}


def set_view(name):
    d, up, width, target = VIEWS[name]
    d = unit(d)
    vp = _app().activeViewport
    cam = vp.camera
    cam.isSmoothTransition = False
    cam.cameraType = adsk.core.CameraTypes.OrthographicCameraType
    cam.target = P(target)
    cam.eye = P(vadd(target, d, 2000.0))
    cam.upVector = V(up)
    cam.viewExtents = width * MM
    vp.camera = cam
    adsk.doEvents()
    vp.refresh()
    return cam


def stage_views():
    doc, des = need_master()
    nv = des.namedViews
    for i in reversed(range(nv.count)):
        if nv.item(i).name in VIEWS:
            nv.item(i).deleteMe()
    for name in VIEWS:
        nv.add(set_view(name), name)
        log("   named view '%s'" % name)
    set_view("WORN three-quarter")


SPLIT_DIR = "eye_back_split"           # tools/eye_back_split.py writes it; docs/eye-back-split.md
SPLIT_PARTS = (                        # component, file, kind, body name
    ("eye_back_wood (oak)", "eye_back_wood.step", "step", "plate (proposal, oak)"),
    # the cup's mesh with its slivers flipped and collapsed away (tools/stl_clean.py): the raw one crashed Fusion
    ("eye_back_cup (oak)", "eye_back_cup_fusion.stl", "mesh", "cup (proposal, oak)"),
    ("eye_pitch_seat (PLA)", "eye_pitch_seat.stl", "mesh", "pitch seat (proposal, PLA)"),
    # the back plate flat, for 3 mm 6061 or printed (Kai, 2026-12-07): tools/eye_backplate_alu.py
    ("eye_backplate_alu (2.0)", "eye_backplate_alu.step", "step", "back plate (proposal, flat, 6061 or PLA)"),
)
SPLIT_REPLACES = (BACK_NAME, PIVOT_NAME, "eye_backplate")


ALT_NAME = "Tarot Crown Eye Back Split"   # Kai, 2026-12-08: the split in its own document, not in the master
ALT_MARK = "eye_back_split"


def stage_altdoc(step):
    """The split eye back in a document of its own, with the master linked in at identity (Kai, 2026-12-08:
    "do this in [an] alternative rather than in the master"). Steps, one per call:
      'new'   a new design, marked, saved beside the master as ALT_NAME (a reference can't go into an unsaved doc);
      'link'  the master inserted as a reference at identity, so the eye's frame is the same;
    then stage('backsplit', only=(...,), alt=True) once per part, and stage('backsplit', only=(), alt=True) to hide
    the parts it replaces (body proxies only: the master itself is never edited). docs/eye-back-split.md."""
    app = _app()
    if step == "new":
        master = find_open(DOC_NAME)
        if not master:
            raise RuntimeError("open '%s' first: the split is saved beside it" % DOC_NAME)
        if find_open(ALT_NAME):
            log("'%s' is already open" % ALT_NAME)
            return
        folder = master.dataFile.parentFolder
        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        des = _design(doc)
        des.designType = adsk.fusion.DesignTypes.ParametricDesignType
        des.attributes.add(MARK_GROUP, ALT_MARK, "1")
        try:
            ok = doc.saveAs(ALT_NAME, folder, "The eye back split in two (oak plate, oak cup, flat back plate, pitch "
                            "seat), with the master linked in. hardware/cad/master/docs/eye-back-split.md", "")
        except RuntimeError as exc:          # raises "failed to find product" and saves anyway (fusion-mcp-traps)
            ok = doc.isSaved
            if not ok:
                raise
            log("saveAs raised (%s) but the document is saved" % str(exc).strip())
        log("created '%s' in %s: saveAs %s" % (ALT_NAME, folder.name, ok))
    elif step == "link":
        des = adsk.fusion.Design.cast(app.activeProduct)
        if not des or not des.attributes.itemByName(MARK_GROUP, ALT_MARK):
            raise RuntimeError("'%s' has to be the active document for this step" % ALT_NAME)
        if not app.activeDocument.isSaved:
            raise RuntimeError("save '%s' first: a reference can't go into an unsaved document" % ALT_NAME)
        root = des.rootComponent
        if DOC_NAME in _linked(root):
            log("the master is already linked in (version %s)" % _linked(root)[DOC_NAME].documentReference.version)
            return
        master = find_open(DOC_NAME)
        if not master:
            raise RuntimeError("'%s' must be open to be inserted" % DOC_NAME)
        occ = root.occurrences.addByInsert(master.dataFile, adsk.core.Matrix3D.create(), True)
        if not occ:
            raise RuntimeError("insert of the master failed")
        log("master linked in at identity, version %s%s" % (occ.documentReference.version,
            "  (it has UNSAVED edits that are not in this version)" if master.isModified else ""))
        if des.snapshots.hasPendingSnapshot:
            des.snapshots.add()
    else:
        raise RuntimeError("altdoc step is 'new' or 'link'")


def stage_backsplit(only=None, hide=True, alt=False):
    """The eye's back in two (Kai, 2026-12-06): the oak motor plate as a B-rep STEP, the printed cup and the pitch
    seat as mesh bodies, all in the eye's frame; and the flat back plate (2026-12-07) as a STEP. The two proposals
    and the arc-seated eye_backplate they replace are hidden, not deleted. Untested
    in Fusion when written: run it, then `looks`, `check` and `meshcheck`. docs/eye-back-split.md.
    Only the active document is looked at, as in stage_ears: need_master() walks every open document's products,
    and the STEP import then raises "failed to find product" (2026-12-08).
    alt=True: into ALT_NAME (stage_altdoc) instead, hiding the replaced parts' bodies through proxies of the linked
    master."""
    des = adsk.fusion.Design.cast(_app().activeProduct)
    want = ALT_MARK if alt else MARK_NAME
    if not des or not des.attributes.itemByName(MARK_GROUP, want):
        raise RuntimeError("'%s' has to be the active document for this stage" % (ALT_NAME if alt else DOC_NAME))
    root = des.rootComponent
    e = Eye()
    folder = os.path.join(HERE, SPLIT_DIR)
    if only is not None:
        only = tuple(_OLD_TO_NEW.get(n, n) for n in only)     # the names from before the 2026-12-10 clean-up still work
    for name, fname, kind, body in SPLIT_PARTS:
        if only is not None and name not in only:      # one STEP per call: a second import raises (fusion-mcp-traps)
            continue
        path = os.path.join(folder, fname)
        if not os.path.exists(path):
            raise RuntimeError("%s is missing: run tools/eye_back_split.py and eye_back_split_step.py" % path)
        old = [root.occurrences.item(i) for i in range(root.occurrences.count)
               if root.occurrences.item(i).component.name == name]
        if kind == "step":
            # import first, then delete the old one (the ear caps' trap: deleting first makes the import raise)
            # no doEvents before the import: with it every import raised "failed to find product" (fusion-mcp-traps)
            before = root.occurrences.count
            opts = _app().importManager.createSTEPImportOptions(path)
            try:
                _app().importManager.importToTarget2(opts, root)
            except RuntimeError as exc:
                stl = os.path.splitext(path)[0] + ".stl"
                if root.occurrences.count == before + 1:
                    # in a document holding a linked reference it raises "failed to find product" and imports
                    # anyway, as saveAs does (2026-12-08, fusion-mcp-traps); the body checks below still apply
                    log("   STEP import of %s raised (%s) but brought the part in" % (fname, str(exc).strip()))
                elif root.occurrences.count != before or not os.path.exists(stl):
                    raise
                else:
                    # the 26 MB oak plate STEP refused once on its own (2026-12-08): its STL as a mesh body instead
                    log("   STEP import of %s raised (%s): %s as a mesh instead"
                        % (fname, str(exc).strip(), os.path.basename(stl)))
                    kind, path, fname = "mesh", stl, os.path.basename(stl)
        if kind == "step":
            adsk.doEvents()
            if root.occurrences.count != before + 1:
                raise RuntimeError("STEP import of %s made %d occurrences" % (fname, root.occurrences.count - before))
            occ = root.occurrences.item(root.occurrences.count - 1)
            for o in old:
                o.deleteMe()
            occ.component.name = name
            if occ.component.bRepBodies.count != 1:
                raise RuntimeError("%s came in as %d bodies" % (fname, occ.component.bRepBodies.count))
            occ.component.bRepBodies.item(0).name = body
        else:
            for o in old:
                o.deleteMe()
            occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
            comp = occ.component
            comp.name = name
            bf = comp.features.baseFeatures.add()
            bf.startEdit()
            meshes = comp.meshBodies.add(path, adsk.fusion.MeshUnits.MillimeterMeshUnit, bf)
            bf.finishEdit()
            if meshes.count != 1:
                raise RuntimeError("%s came in as %d mesh bodies" % (fname, meshes.count))
            meshes.item(0).name = body
        occ.transform2 = e.matrix()
        log("   %s from %s (%s)" % (name, fname, kind))
    if hide and alt:
        # inside the linked master: hide each replaced part's bodies through their proxies, a true override kept
        # in this document; an occurrence's own light bulb inside a reference would edit the master (fusion-mcp-traps)
        hidden = []
        for o in root.allOccurrences:
            if o.component.name in SPLIT_REPLACES:
                # Occurrence.meshBodies is a plain list (MeshBodyVector, no .count), unlike bRepBodies
                bodies = [o.bRepBodies.item(k) for k in range(o.bRepBodies.count)] + list(o.meshBodies)
                for b in bodies:
                    b.isLightBulbOn = False
                hidden.append(o.component.name)
                log("   hid %d bodies of %s (in the linked master; kept)" % (len(bodies), o.component.name))
        # light bulbs alone leave the document unmodified and unsaveable: record them (docs/eye-back-split.md)
        des.attributes.add(MARK_GROUP, ALT_MARK + "_hidden",
                           "; ".join(hidden) + ": bodies hidden through proxies of the linked master")
    for i in range(root.occurrences.count if hide and not alt else 0):
        o = root.occurrences.item(i)
        if o.component.name in SPLIT_REPLACES:
            o.isLightBulbOn = False
            log("   hid %s (kept)" % o.component.name)
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()


GIMBAL_PRINT = ("eye_gimbal_print (PLA)", "../../print/eye_fix/build_master/core_native.stl",
                "gimbal ring + yaw member, print in place (2026-12-08)")
GIMBAL_HIDES = ("Gimbal ring (pitch) :: Gimbal ring", "Gimbal ring (pitch) :: Fins (snap off)", "Yaw member")
PENDANT_MILLED = (("pendant_front_milled (oak)", "../pendant/step/pendant_front_machinable.step", "front shell, milled oak"),
                  ("pendant_back_milled_fit (PLA)", "../pendant/step/pendant_back_machinable.step",
                   "back plate, printed, fits the milled shell"))


def _active_master():
    des = adsk.fusion.Design.cast(_app().activeProduct)
    if not des or not des.attributes.itemByName(MARK_GROUP, MARK_NAME):
        raise RuntimeError("'%s' has to be the active document for this stage" % DOC_NAME)
    return des


def _place(des, occ, m):
    # a new occurrence's transform2 only holds after a snapshot (2026-12-09: without it the parts sat at the origin)
    occ.transform2 = m
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()


def stage_gimbalprint():
    """The print gimbal for the CNC eye (Kai, 2026-12-08, print/eye_fix/README.md) shown in place of v63's gimbal ring,
    fins and yaw member, which are hidden through proxies of the linked eye. Kai, 2026-12-09: "the cnc eye version
    needs to be master". docs/handoff.md, "Pick up here"."""
    des = _active_master()
    root = des.rootComponent
    name, rel, body = GIMBAL_PRINT
    for o in [root.occurrences.item(i) for i in range(root.occurrences.count)]:
        if o.component.name == name:
            o.deleteMe()
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = name
    bf = comp.features.baseFeatures.add()
    bf.startEdit()
    meshes = comp.meshBodies.add(os.path.normpath(os.path.join(HERE, rel)), adsk.fusion.MeshUnits.MillimeterMeshUnit, bf)
    bf.finishEdit()
    if meshes.count != 1:
        raise RuntimeError("the gimbal came in as %d mesh bodies" % meshes.count)
    meshes.item(0).name = body
    _place(des, occ, Eye().matrix())
    eye = _linked(root)[SRC_EYE]
    hid = [b.name for b in eye.bRepBodies if b.name in GIMBAL_HIDES]
    for b in eye.bRepBodies:
        if b.name in GIMBAL_HIDES:
            b.isLightBulbOn = False
    if len(hid) != len(GIMBAL_HIDES):
        raise RuntimeError("found only %s of v63's gimbal bodies" % hid)
    des.attributes.add(MARK_GROUP, "eye_gimbal_print_hidden", "; ".join(hid) + ": hidden through proxies")
    log("   %s in; hid %s in the linked eye" % (name, ", ".join(hid)))


def stage_pendantmilled(which):
    """The pendant as cut (Kai, 2026-12-09: "make pendant is cnced version"): the milled oak front and the printed
    back plate that fits it, from pendant.py --machinable, on the linked pendant's placement; the linked printed
    shell's bodies are hidden through proxies. One STEP per call: which = 0 (front) or 1 (back, then the hide)."""
    des = _active_master()
    root = des.rootComponent
    name, rel, body = PENDANT_MILLED[which]
    old = [root.occurrences.item(i) for i in range(root.occurrences.count) if root.occurrences.item(i).component.name == name]
    before = root.occurrences.count
    opts = _app().importManager.createSTEPImportOptions(os.path.normpath(os.path.join(HERE, rel)))
    try:
        _app().importManager.importToTarget2(opts, root)
    except RuntimeError as exc:
        if root.occurrences.count != before + 1:        # "failed to find product" with the part in (fusion-mcp-traps)
            raise
        log("   STEP import raised (%s) but brought the part in" % str(exc).strip())
    adsk.doEvents()
    if root.occurrences.count != before + 1:
        raise RuntimeError("STEP import made %d occurrences" % (root.occurrences.count - before))
    occ = root.occurrences.item(root.occurrences.count - 1)
    for o in old:
        o.deleteMe()
    occ.component.name = name
    if occ.component.bRepBodies.count != 1:
        raise RuntimeError("%s came in as %d bodies" % (rel, occ.component.bRepBodies.count))
    occ.component.bRepBodies.item(0).name = body
    _place(des, occ, pendant_matrix())
    log("   %s from %s" % (name, rel))
    if which == 1:
        pend = _linked(root)[SRC_PENDANT]
        hid = []
        for c in pend.childOccurrences:
            if c.component.name in ("pendant_front", "pendant_back"):
                for k in range(c.bRepBodies.count):
                    c.bRepBodies.item(k).isLightBulbOn = False
                hid.append(c.component.name)
        des.attributes.add(MARK_GROUP, "pendant_milled_hidden", ", ".join(hid) + ": hidden through proxies")
        log("   hid %s in the linked pendant" % ", ".join(hid))


WINGS = (("wing (spread)", "../wings/step/wing_on_crown_spread.step", True),
         ("wing (folded, hidden)", "../wings/step/wing_on_crown_folded.step", False),
         ("wing L (spread)", "../wings/step/wing_L_on_crown_spread.step", True),
         ("wing L (folded, hidden)", "../wings/step/wing_L_on_crown_folded.step", False))


def stage_wings(which):
    """The right wing (friend's 4646 Geared Swing, finished in ../wings/; README there), as a whole-wing STEP already in
    crown frame, so it goes in at identity. Kai, 2026-12-09: "add the wings into the master as well. Everything should
    just be in the master." which = 0 (spread, shown) or 1 (folded, hidden); 2 and 3 the same for the left wing (its
    mirror, 21 mm forward: ../wings/README.md "Both wings"). One STEP per call. An earlier import of the same name is
    replaced. Rebuild ../wings/ first, then re-run all four."""
    des = _active_master()
    root = des.rootComponent
    name, rel, shown = WINGS[which]
    path = os.path.normpath(os.path.join(HERE, rel))
    if not os.path.exists(path):
        raise RuntimeError("%s is missing: run ../wings/wings.py" % path)
    old = [root.occurrences.item(i) for i in range(root.occurrences.count) if root.occurrences.item(i).component.name == name]
    before = root.occurrences.count
    opts = _app().importManager.createSTEPImportOptions(path)
    try:
        _app().importManager.importToTarget2(opts, root)
    except RuntimeError as exc:
        if root.occurrences.count != before + 1:        # "failed to find product" with the part in (fusion-mcp-traps)
            raise
        log("   STEP import raised (%s) but brought the wing in" % str(exc).strip())
    adsk.doEvents()
    if root.occurrences.count != before + 1:
        raise RuntimeError("STEP import made %d occurrences" % (root.occurrences.count - before))
    occ = root.occurrences.item(root.occurrences.count - 1)
    for o in old:
        o.deleteMe()
    occ.component.name = name
    _place(des, occ, adsk.core.Matrix3D.create())
    occ.isLightBulbOn = shown
    comp = occ.component
    nb = comp.bRepBodies.count + comp.meshBodies.count + sum(
        o.component.bRepBodies.count + o.component.meshBodies.count for o in comp.allOccurrences)
    log("   %s from %s: %d bodies%s" % (name, rel, nb, "" if shown else ", hidden"))


EYE_LINKS = (("eye_drive_alu (2.0)", "eye_links/eye_drive_alu.step", "step",
              "2 mm 6061: lid links + M2x4 crank screws, horn sockets, yaw crank (2026-12-10)"),
             ("eye_click_pins (PETG)", "eye_links/eye_click_pins.stl", "mesh",
              "PETG click pins, glued into the aluminium sockets (2026-12-10)"))
EYE_LINKS_BODIES = ("upper lid link (2 mm 6061)", "upper M2x4 crank screw", "lower lid link (2 mm 6061)",
                    "lower M2x4 crank screw", "upper horn socket (2 mm 6061, horn epoxied)",
                    "lower horn socket (2 mm 6061, horn epoxied)", "yaw crank (2 mm 6061, horn epoxied)")
EYE_LINKS_OLD = ("eye_lid_links_alu (PROPOSAL)", "eye_lid_sockets_click (PROPOSAL)")   # the first pass, replaced
EYE_LINKS_HIDES = ("Upper lid link :: Link (printed)", "Upper lid link :: M2x4 cap screw (stock)",
                   "Lower lid link :: Link (printed)", "Lower lid link :: M2x4 cap screw (stock)",
                   "Upper lid drive :: Horn socket (printed)", "Lower lid drive :: Horn socket (printed)",
                   "Yaw drive :: Yaw crank (printed)")


def stage_eyelinks(which):
    """The eye's drive in 2 mm aluminium (Kai, 2026-12-04: "an aluminium version of the linkages"; 2026-12-10: "I don't
    mind epoxying the horns into a cap"): both lid links with their M2x4 crank screws, both horn sockets and the yaw
    crank (STEP), and the PETG click pins glued into the sockets (mesh), from tools/eye_links_alu.py, on the eye's
    frame. Replaces the first pass's components. v63's printed links, screws, sockets and yaw crank are hidden through
    proxies of the linked eye. One file per call: which = 0 (the metal, STEP) or 1 (the pins, mesh, then the hide).
    docs/eye-links-alu.md."""
    des = _active_master()
    root = des.rootComponent
    name, rel, kind, body = EYE_LINKS[which]
    path = os.path.normpath(os.path.join(HERE, rel))
    if not os.path.exists(path):
        raise RuntimeError("%s is missing: run tools/eye_links_alu.py" % path)
    old = [root.occurrences.item(i) for i in range(root.occurrences.count)
           if root.occurrences.item(i).component.name in (name,) + EYE_LINKS_OLD]
    if kind == "step":
        before = root.occurrences.count
        opts = _app().importManager.createSTEPImportOptions(path)
        try:
            _app().importManager.importToTarget2(opts, root)
        except RuntimeError as exc:
            if root.occurrences.count != before + 1:    # "failed to find product" with the part in (fusion-mcp-traps)
                raise
            log("   STEP import raised (%s) but brought the part in" % str(exc).strip())
        adsk.doEvents()
        if root.occurrences.count != before + 1:
            raise RuntimeError("STEP import made %d occurrences" % (root.occurrences.count - before))
        occ = root.occurrences.item(root.occurrences.count - 1)
        for o in old:
            o.deleteMe()
        occ.component.name = name
        comp = occ.component
        bodies = [comp.bRepBodies.item(k) for k in range(comp.bRepBodies.count)]
        for o in comp.allOccurrences:
            bodies += [o.component.bRepBodies.item(k) for k in range(o.component.bRepBodies.count)]
        lumps = sum(b.lumps.count for b in bodies)
        if lumps != len(EYE_LINKS_BODIES):
            raise RuntimeError("%s came in as %d solids, not %d" % (rel, lumps, len(EYE_LINKS_BODIES)))
        if len(bodies) == len(EYE_LINKS_BODIES):        # eye_links_alu.py writes them in this order
            for b, nm in zip(bodies, EYE_LINKS_BODIES):
                b.name = nm
    else:
        for o in old:
            o.deleteMe()
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        comp = occ.component
        comp.name = name
        bf = comp.features.baseFeatures.add()
        bf.startEdit()
        meshes = comp.meshBodies.add(path, adsk.fusion.MeshUnits.MillimeterMeshUnit, bf)
        bf.finishEdit()
        if meshes.count != 1:
            raise RuntimeError("the click pins came in as %d mesh bodies" % meshes.count)
        meshes.item(0).name = body
    _place(des, occ, Eye().matrix())
    log("   %s from %s (%s)" % (name, rel, kind))
    if which == 1:
        eye = _linked(root)[SRC_EYE]
        hid = [b.name for b in eye.bRepBodies if b.name in EYE_LINKS_HIDES]
        for b in eye.bRepBodies:
            if b.name in EYE_LINKS_HIDES:
                b.isLightBulbOn = False
        if len(hid) != len(EYE_LINKS_HIDES):
            raise RuntimeError("found only %s of v63's link, socket and crank bodies" % hid)
        des.attributes.add(MARK_GROUP, "eye_links_alu_hidden", "; ".join(hid) + ": hidden through proxies")
        log("   hid %s in the linked eye" % ", ".join(hid))


YAW_ROD_BOLTED = ("eye_yaw_rod_bolted (PLA + M2)", "eye_links/yaw_rod_bolted.step")
YAW_ROD_BOLTED_BODIES = ("yaw rod (PLA, bolted)", "lever M2 washer", "lever M2x8 screw", "lever M2 nut",
                         "crank M2 washer", "crank M2x6 screw", "crank M2 nut")
YAW_ROD_HIDES = ("Yaw link",)


def stage_yawrod():
    """The yaw rod with an M2 screw, washer and pressed-in nut at each end instead of the snap heads (Kai, 2026-12-12:
    "a version of ... the long link, which makes it look across ... that uses bolts instead of snap pins"), from
    tools/yaw_rod_bolted.py, on the eye's frame. v63's printed "Yaw link" is hidden through a proxy of the linked eye.
    Replaces an earlier import of the same name. docs/yaw-rod-bolted.md."""
    des = _active_master()
    root = des.rootComponent
    name, rel = YAW_ROD_BOLTED
    path = os.path.normpath(os.path.join(HERE, rel))
    if not os.path.exists(path):
        raise RuntimeError("%s is missing: run tools/yaw_rod_bolted.py" % path)
    old = [root.occurrences.item(i) for i in range(root.occurrences.count) if root.occurrences.item(i).component.name == name]
    before = root.occurrences.count
    opts = _app().importManager.createSTEPImportOptions(path)
    try:
        _app().importManager.importToTarget2(opts, root)
    except RuntimeError as exc:
        if root.occurrences.count != before + 1:        # "failed to find product" with the part in (fusion-mcp-traps)
            raise
        log("   STEP import raised (%s) but brought the part in" % str(exc).strip())
    adsk.doEvents()
    if root.occurrences.count != before + 1:
        raise RuntimeError("STEP import made %d occurrences" % (root.occurrences.count - before))
    occ = root.occurrences.item(root.occurrences.count - 1)
    for o in old:
        o.deleteMe()
    occ.component.name = name
    comp = occ.component
    bodies = [comp.bRepBodies.item(k) for k in range(comp.bRepBodies.count)]
    for o in comp.allOccurrences:
        bodies += [o.component.bRepBodies.item(k) for k in range(o.component.bRepBodies.count)]
    lumps = sum(b.lumps.count for b in bodies)
    if lumps != len(YAW_ROD_BOLTED_BODIES):
        raise RuntimeError("%s came in as %d solids, not %d" % (rel, lumps, len(YAW_ROD_BOLTED_BODIES)))
    if len(bodies) == len(YAW_ROD_BOLTED_BODIES):       # yaw_rod_bolted.py writes them in this order
        for b, nm in zip(bodies, YAW_ROD_BOLTED_BODIES):
            b.name = nm
    _place(des, occ, Eye().matrix())
    eye = _linked(root)[SRC_EYE]
    hid = [b.name for b in eye.bRepBodies if b.name in YAW_ROD_HIDES]
    for b in eye.bRepBodies:
        if b.name in YAW_ROD_HIDES:
            b.isLightBulbOn = False
    if len(hid) != len(YAW_ROD_HIDES):
        raise RuntimeError("found only %s of v63's yaw link" % hid)
    des.attributes.add(MARK_GROUP, "eye_yaw_rod_bolted_hidden", "; ".join(hid) + ": hidden through proxies")
    log("   %s from %s; hid %s in the linked eye" % (name, rel, ", ".join(hid)))


STRAPS = (("strap_cross (2.0)", "../straps/placed/strap_cross_v2_placed.step", "step", True,
           "strap cross v2, 2 mm 6061 (2026-12-11)"),
          ("strap_eye_2 (fishing eye)", "../straps/placed/fishing_eye_2_placed.stl", "mesh", True,
           "second fishing eye on the cross, for the pendant's wires"),
          ("strap_overhead (reference)", "../straps/placed/strap_overhead_ref.stl", "mesh", True,
           "overhead strap, cross to the eye cup's fishing eye (reference ribbon)"),
          ("strap_round (reference)", "../straps/placed/strap_round_ref.stl", "mesh", True,
           "elastic round the head, band ends to the cross (reference ribbon)"))


def stage_straps(which):
    """The strap cross at the back of the head, its second fishing eye, and both straps as reference ribbons (Kai,
    2026-12-11: "add it to master and make sure that it's all good"; docs/kai-dictated-2026-12-11.md, lines 6 and 7).
    Every file is written by ../straps/ already in master frame, so each goes in at identity. One file per call:
    which = 0 (the cross, STEP), 1 (the eye, mesh), 2 (overhead ribbon, mesh), 3 (round ribbon, mesh). An earlier
    import of the same name is replaced."""
    des = _active_master()
    root = des.rootComponent
    name, rel, kind, shown, body = STRAPS[which]
    path = os.path.normpath(os.path.join(HERE, rel))
    if not os.path.exists(path):
        raise RuntimeError("%s is missing: see ../straps/README.md" % path)
    old = [root.occurrences.item(i) for i in range(root.occurrences.count) if root.occurrences.item(i).component.name == name]
    if kind == "step":
        before = root.occurrences.count
        opts = _app().importManager.createSTEPImportOptions(path)
        try:
            _app().importManager.importToTarget2(opts, root)
        except RuntimeError as exc:
            if root.occurrences.count != before + 1:    # "failed to find product" with the part in (fusion-mcp-traps)
                raise
            log("   STEP import raised (%s) but brought the part in" % str(exc).strip())
        adsk.doEvents()
        if root.occurrences.count != before + 1:
            raise RuntimeError("STEP import made %d occurrences" % (root.occurrences.count - before))
        occ = root.occurrences.item(root.occurrences.count - 1)
        for o in old:
            o.deleteMe()
        occ.component.name = name
        comp = occ.component
        bodies = [comp.bRepBodies.item(k) for k in range(comp.bRepBodies.count)]
        for o in comp.allOccurrences:
            bodies += [o.component.bRepBodies.item(k) for k in range(o.component.bRepBodies.count)]
        if len(bodies) != 1:
            raise RuntimeError("%s came in as %d bodies" % (rel, len(bodies)))
        bodies[0].name = body
    else:
        for o in old:
            o.deleteMe()
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        comp = occ.component
        comp.name = name
        bf = comp.features.baseFeatures.add()
        bf.startEdit()
        meshes = comp.meshBodies.add(path, adsk.fusion.MeshUnits.MillimeterMeshUnit, bf)
        bf.finishEdit()
        if meshes.count != 1:
            raise RuntimeError("%s came in as %d mesh bodies" % (rel, meshes.count))
        meshes.item(0).name = body
    _place(des, occ, adsk.core.Matrix3D.create())
    occ.isLightBulbOn = shown
    log("   %s from %s (%s)" % (name, rel, kind))


STAGES = {
    "eyelinks": stage_eyelinks,
    "new": stage_new, "links": stage_links, "place": stage_place, "head": stage_head,
    "saddle": stage_saddle, "backplate": stage_backplate, "arms": stage_arms,
    "stones": stage_stones, "ears": stage_ears, "finish": stage_finish, "check": stage_check,
    "views": stage_views, "meshcheck": stage_meshcheck,
    "looks": stage_looks, "hubcovers": stage_hubcovers, "crest": stage_crest,
    "framemesh": stage_framemesh, "frontplate": stage_frontplate, "eyeshown": stage_eyeshown,
    "eyemesh": stage_eyemesh, "frontmesh": stage_frontmesh, "pivot": stage_pivot, "frontstep": stage_frontstep,
    "backcover": stage_backcover, "backsplit": stage_backsplit, "altdoc": stage_altdoc,
    "gimbalprint": stage_gimbalprint, "pendantmilled": stage_pendantmilled, "wings": stage_wings,
    "straps": stage_straps, "yawrod": stage_yawrod,
}


def stage(name, *args, **kwargs):
    log("=== stage %s ===" % name)
    if name not in ("new", "ears"):
        log(_load_band_params())
    return STAGES[name](*args, **kwargs)
