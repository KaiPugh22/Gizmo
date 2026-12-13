#!/usr/bin/env python3
"""
Parametric EEG headband for the Tarot Crown - prototype 1.

Carries the eight BC-EYE electrode positions (hardware/electronics/netlist.txt section 6):

    E_AF7  / E_AF8    left / right forehead          -> pod_forehead
    E_LOR_L/ E_LOR_R  lateral orbital rim (gaze)     -> arm_rim
    E_TP10            right mastoid, behind the ear  -> arm_mastoid_R
    REF_BUS           left mastoid (since 2026-12-11; E_TP9 has no electrode) -> arm_mastoid_L
    BIAS_ELECTRODE    centre forehead, Fpz           -> pod_bias

Seven dry snap electrodes in the printed parts and no ear clip: README.md, "REF and BIAS".

COORDINATES (head frame, used for the assembly preview only):
    x  lateral, +right          y  anterior, +forward        z  up
    z = 0 is the lateral canthus / interpupillary line.

PRINTING
    Every part is exported lying flat on Z=0 in its own print orientation.
    No part needs support. See README.md.

Run:
    ~/.local/share/crown-cad/bin/python -I hardware/cad/headband/headband.py
"""

from __future__ import annotations

import math
import os
import sys

from build123d import (
    Align,
    Axis,
    Box,
    Circle,
    Cone,
    Cylinder,
    Plane,
    Polyline,
    Pos,
    Vector,
    RectangleRounded,
    Spline,
    export_stl,
    extrude,
    fillet,
    sweep,
    make_face,
    mirror,
)

# ===========================================================================
# PARAMETERS - edit these, re-run, reprint.
# ===========================================================================

# --- Head ------------------------------------------------------------------
# The head is modelled as an ellipse in plan view at band height.
# HEAD_A / HEAD_B are the INNER semi-axes, i.e. the band's skin-side surface.
# Defaults are an adult ~56 cm circumference. To fit your own head:
#   measure circumference C, head width W and head length L, then set
#   HEAD_A = W/2, HEAD_B = L/2 and check the printed circumference below.
HEAD_A = 78.0  # half head WIDTH, ear to ear          (mm)
HEAD_B = 99.0  # half head LENGTH, forehead to back   (mm)

# The yoke needs a head with a TOP, which the plan ellipse alone does not
# have. At height z above the canthus line the plan shape is that same
# ellipse scaled by s(z) = (1 - (z/HEAD_C)^HEAD_N)^(1/HEAD_N), so z = 0
# reproduces HEAD_A x HEAD_B exactly and z = HEAD_C is the vertex.
# HEAD_N = 3 is a flat-topped dome. A true ellipsoid (2) is too pointy and
# under-reads every arc over the crown. Calibration: this model's bitragion
# coronal arc against a measured 359 +- 14 mm - see README.md, "v3".
HEAD_C = 130.0  # canthus line up to the vertex          (mm)
HEAD_N = 3.0  # 2 = ellipsoid, 3 = flat-topped dome    (-)

# --- Band ------------------------------------------------------------------
BAND_T = 4.0  # wall thickness, radial                 (mm)
BAND_H = 17.0  # band height: 15 mm flat inside, see README (mm)
BAND_SWEEP = 120.0  # half sweep from forehead centre, each way (deg)
BAND_Z = 48.0  # band centreline above the canthus line (mm)

HOLE_D = 3.2  # M3 close fit - this is a PIVOT, not a clearance (mm)
HOLE_PITCH = 10.0  # arc spacing between hole stations       (mm)

# --- The pivot: ONE bolt per part, not a pair -----------------------------
# v4. A single bolt is a PIVOT: slacken it and the arm swivels AND slides,
# nip it and it locks. Two bolts fixed the angle, which turned out to be the
# one thing worth adjusting - and the second row is what made the band
# 26 mm tall. See README.md, "One row of holes".
#
# The stack, skin side outward, flush at BOTH ends:
#
#   square nut   1.8   flush in a lane cut into the band's INNER face
#   band         4.0   pierced by the 3.2 mm rail slot
#   arm boss     4.0   countersink 1.8 deep leaves 2.2 under the head
#   ------------------
#   8.0 mm  ->  M3 x 8. Countersunk or pan head, both land flush.
#
# NOT an M3 x 10: it stands 2 mm proud on the SKIN side, which is the
# forehead. The nut being the skin-side part is deliberate - it puts the
# driver on the OUTSIDE, so an arm can be re-aimed with the silicone strip
# still glued on.
NUT_A = 5.4  # square M3 nut across the flats, measured     (mm)
NUT_LANE = 5.8  # lane width: nut + 0.4, slides without rattle (mm)
NUT_T = 1.8  # square nut thickness                         (mm)
CSK_D = 6.0  # M3 countersunk head diameter                  (mm)
CSK_T = 1.8  # ... and its height, so the countersink depth  (mm)
BOLT_L = 8.0  # the one bolt length this whole band uses      (mm)
PIVOT_R = BAND_H / 2.0  # round pad: rotating sweeps nothing new  (mm)
PIVOT_BOSS_T = 4.0  # pad at the pivot, so the csk leaves 2.2     (mm)
PIVOT_FILLET = 1.2  # the boss's top edge, so it is not harsh     (mm)
# A cap over the bolt, in wood or brass. Six the same, plus a thicker one
# for the fixed centre station (PAD_CAP_CENTRE_T, below CENTRE_FIXED).
# README.md, "Dressing the band", has why it goes on the boss and not on
# the band's face, and what it costs (nothing). Since 2026-11-27 it is
# clamped by its own countersunk bolt, not glued: docs/next-pass.md,
# "Built 2026-11-27".
PAD_CAP_D = 16.0  # 0.5 mm inside the pad's edge, and a 5/8 in plug  (mm)
PAD_CAP_T = 4.3  # cap thickness: 2.8 left under the countersink    (mm)
PAD_CAP_R = 0.6  # rim radius: this one sits in hair all day         (mm)

# --- Wooden cover plates ---------------------------------------------------
# Machined, curved, one per plate of the band, bolted down on the arm bolts
# that are already there. They have to be: a plate leaves 4.0 mm past the end
# of its rail slot and an M3 with WALL_MIN needs 11.2, so there is nowhere for
# a fixing of their own, and the only other anchorage is an arch - which is
# the one place stiffening the band actually costs something.
#
# An L SECTION since 2026-11-27: roof plus a top flange that runs unbroken
# over every arm, nothing below the band, so an arm can pivot under it.
# Every number below that changed, and why: docs/next-pass.md, "Built
# 2026-11-27". README.md, "Dressing the band", has the stiffness arithmetic.
WOOD_T = 8.3  # wood over the band's outer face: 4.3 over a boss  (mm)
WOOD_FLANGE_D = 3.0  # how far the top flange reaches down the side (mm)
WOOD_FLANGE_T = 3.0  # flange thickness, above the band           (mm)
WOOD_GAP = 0.2  # slip fit over the band's height                 (mm)
WOOD_NOTCH = 2 * PIVOT_R + 3.0  # the master's saddle notch; not the covers' (mm)
WOOD_PIVOT_NOTCH = 26.0  # the covers' notch: +-20 deg of arm turn      (mm)
WOOD_RUN_MIN = 3.0  # roof under the band shorter than this is cut off  (mm)
WOOD_BOLT_D = 3.4  # clearance, not a pivot - the band locates it (mm)
WOOD_BOLT_LEAN_D = 3.6  # ... where the bolt leans off the milling axis  (mm)
WOOD_BOLT_LEAN_MAX = 2.0  # lean past which a hole gets WOOD_BOLT_LEAN_D (deg)
WOOD_CSK_D = CSK_D + 0.4  # 90 deg countersink at the surface: head sits 0.2 under (mm)
WOOD_R = 1.5  # machined edge radius                              (mm)
WOOD_TUCK_T = 0.6  # fabric rebate in the channel, at both ends: depth  (mm)
WOOD_TUCK_L = 4.0  # ... and length along the band                   (mm)
WOOD_KERF_W = 1.0  # spline kerf for a fabric hood: tool T5's width  (mm)
WOOD_KERF_D = 2.0  # ... depth into the outer face                   (mm)
WOOD_KERF_LIP = 2.0  # ... wood left below it, to the cover's bottom  (mm)
# Lead groove, top route, cut from the channel side. The lead has NOT been
# measured: WIRE_LEAD_D is a guess, and the leads lie side by side up the
# groove's height so that its depth stays one lead.
WIRE_LEAD_D = 1.5  # electrode lead diameter - UNMEASURED              (mm)
WIRE_LEADS = 3  # leads side by side: plate1 carries three               (-)
WIRE_CLEAR = 0.3  # slack around the leads                              (mm)
WIRE_GROOVE_D = WIRE_LEAD_D + WIRE_CLEAR  # depth into the wood         (mm)
WIRE_GROOVE_H = WIRE_LEADS * WIRE_LEAD_D + WIRE_CLEAR  # height, down from the band's top edge (mm)
# No longer cuts anything: the top flange is continuous now. Kept so the
# parameter file does not lose a key.
WOOD_FLANGE_MIN = 6.0  # shortest flange run worth leaving on        (mm)

# The covers' outline, seen from outside the head. "A" is the hub covers'
# style (docs/next-pass.md, "Built 2026-12-01: band covers A, the hub covers'
# style"); "E" is "crown points" (master/docs/cap-shapes.md, "Band covers, E";
# docs/next-pass.md, "Built 2026-11-29: band covers E"); "" builds the plain
# covers of 2026-11-27/28 exactly.
WOOD_SHAPE = "A"
WOOD_ARC_R = 90.0  # cover A: the radius of the top's one arc, on every cover, before the lift (mm)
WOOD_ARC_LIFT = 2.0  # cover A: each arc stands this much taller than R WOOD_ARC_R makes it; 0 is A as first built (mm)
WOOD_ARC_SHOULDER = 4.0  # cover A: the top runs level this far before an elastic-anchor end (mm)
WOOD_ARC_HOLLOW = 6.0  # cover A: the hollow where the arc comes down onto that shoulder (mm)
WOOD_OVERHANG = 4.0  # outline past the band plate's end at an arch end, at the band face (mm)
WOOD_END_R = (4.0, 3.0)  # the outline's corners at an arch end: top, bottom          (mm)
WOOD_ROLL = 3.0  # the face's round from the top, the crests and the ends          (mm)
WOOD_CREST = (5.5, 10.0, 2.5, 5.0)  # over each bolt: height, base half width, tip r, valley r (mm)
WOOD_ANCHOR_GAP = 0.3  # an elastic-anchor end stops this far short of the anchor, on the skin arc (mm)
WOOD_CREST_ROLL = WOOD_CREST[2] - 0.1  # the most a round takes over an R2.5 tip     (mm)
WOOD_KERF_OPEN = "hi"  # the hood kerf runs out through this end of every cover; the other is stopped
WOOD_KERF_STOP = WOOD_ROLL + 0.5  # a stopped kerf keeps this clear of the outline    (mm)
WOOD_OPEN_END_R = WOOD_R + 0.1  # bottom corner of an arch end the kerf runs out of  (mm)
WOOD_ANCHOR_R = WOOD_R  # the anchor end's top and bottom corners                     (mm)
WOOD_FRONT_OVERHANG = WOOD_OVERHANG  # plate1's front end, toward the crown's saddle (mm)

# --- Silicone comfort strip ------------------------------------------------
# 14.7 mm measured across, so 15 nominal, 3 mm thick, in hand. It glues to
# the band's inner face and bridges the nut lane unglued, so a nut still
# slides underneath it. That is why the lane is a closed-section channel and
# not just a counterbore at each station.
SIL_W = 15.0  # strip width, 14.7 measured                    (mm)
SIL_T = 3.0  # strip thickness                               (mm)
SIL_LIP = 0.6  # locating lip, proud of the inner face        (mm)
SIL_LIP_H = 0.8  # ... and how much of the band's edge it takes (mm)
SIL_LUG = 6.0  # one lip segment                               (mm)
SIL_LUG_GAP = 4.0  # and the gap to the next                   (mm)
SIL_LUG_END = 2.0  # clear of a plate's end, to miss the arch fillet (mm)

# --- The thinnest wall anywhere -------------------------------------------
# 4.0 mm, and it is a floor rather than a target. The v3 part that broke
# was a 2.75 mm wall beside a webbing slot under permanent elastic load,
# and every wall of that kind is now sized from this. 4.0 is 10 perimeters
# at 0.4, so it is solid rather than two shells around sparse infill.
WALL_MIN = 4.0  # material beside any slot that carries load  (mm)
WALL_COMP = 2.0  # ... in COMPRESSION under a fastener head   (mm)
#   A lower floor on purpose. The wall that broke was 2.75 mm in
#   TENSION beside a slot with elastic pulling on it all day. Material
#   under a bolt head is squeezed, which is the direction a printed
#   part is strongest in, and these bolts are nipped to hold a pivot -
#   about 0.1 Nm - not torqued down. The one real risk is a countersunk
#   head WEDGING a thin boss apart, so every csk here keeps at least
#   3.5 mm of wall around the cone to take that hoop load.
SOFTEN_R = 1.2  # radius at a step - see soften()              (mm)
ARRIS_R = 1.0  # radius along the band's visible long edges    (mm)
HOLE_MARGIN = 24.0  # no holes within this arc length of an end

# --- v3 band ---------------------------------------------------------------
# The band must be BAND_H tall wherever an arm clamps, because PAD_HALF_U is
# half of it. Everywhere else it can be V3_NECK. Those full-height stretches
# are worked out from the arms themselves rather than typed: each arm's clamp
# pad across the fitted head range, merged where two of them nearly touch.
#
# What comes out is a keystone across the brow, an arch, a temple plate, and
# - if TP9/TP10 stay on the band - a second arch and a mastoid plate. The top
# edge stays straight and the arches cut up from below, which is the shape a
# circlet wants and also the direction the band should stay soft in.
V3_HEADS = (52.8, 59.3)  # circumference range the slot must cover    (cm)
V3_NECK = 10.0  # band height in an arch                      (mm)
# v4 takes the arch out of BOTH edges, 3.5 mm each, not 8 mm off one. Two
# reasons and the second is the real one:
#   * an 18 mm neck does not fit in a 17 mm band at all.
#   * hung from one edge, an arch's centroid sat 3 mm off the plates', so
#     every plate-to-arch step fed a bending moment into the band's own
#     load path. Centred, the neck and the plates share a neutral axis.
# It also frees the TOP edge for the crown lug, which is why the band is no
# longer exported upside down.
V3_MIN_ARCH = 12.0  # shorter than this, merge the two plates     (mm)
V3_EDGE = 4.0  # material past the last clamp pad            (mm)
V3_SLOT_W = 3.2  # continuous slot - M3 in metal, no droop     (mm)
V3_SLOT_INSET = 4.0  # slot stops this far inside a plate's end    (mm)
# 2.5 was the v3 number and it is what broke: see README.md, "The wall that
# broke". Both plate spans have 5 mm of margin either end, so this is free.

# --- Crown strap, built into the band -------------------------------------
# v4 moves the crown anchor off a bolted bracket and INTO the keystone, as a
# lug rising above the band at theta = 0. The bracket had no home on a v3
# band - its only clear window landed in an arch - and an integral lug has
# no window to find. The back elastic now carries a sliding Y connector, so
# the crown strap tees off the elastic instead of needing its own anchor.
LUG_SLOT = 20.5  # webbing slot, along the band - 20 mm strap    (mm)
LUG_SLOT_H = 4.0  # webbing slot, vertical                        (mm)
LUG_BAR = 4.0  # material above the slot - it takes the pull    (mm)
LUG_RISE = 7.0  # slot centre above the band's top edge         (mm)
LUG_ARC = LUG_SLOT + 2 * WALL_MIN  # lug length along the band   (mm)
# Off as of 2026-11-24, the owner's call: the elastic round the back holds
# the band on its own, so the over-the-top crown strap is parked rather than
# designed out. Turning it back on restores the lug, its slot, and the
# relief in the keystone cover's top flange - nothing else changes.
#
# The keystone stays sized for the lug either way. v3_plan pulls it out to
# LUG_ARC/2 + V3_EDGE + V3_SLOT_INSET, and without that pod_bias's own
# window is only +-PIVOT_R: the keystone collapses to an 8 mm tab between
# two 49 mm arches, which is a worse band whether or not a strap is fitted.
CROWN_LUG = False
#   DERIVED, not chosen. 26 was chosen and it left 2.75 mm of wall beside
#   the webbing slot - the same figure as the v3 wall that actually broke,
#   in the one part that takes the crown strap's whole pull.

# The end fitting. v3 has no strap slots, so this is what the elastic pulls
# on, and on the short band it is the yoke's anchor too - there being no
# station clear of the arms on a 221 mm half-arc.
#
# It bolts into the far end of the rail slot and CANTILEVERS past the band,
# which is the whole trick: the length a ladder-lock needs lives in a printed
# part instead of in the band. Adding it to the band would have pushed the
# long one out to 391 mm, longer than v1 - so the shrink would have been
# imaginary.
#
# Bolt-to-band-end is V3_EDGE + V3_SLOT_INSET either way, so ONE part fits
# both bands. At 59.3 cm the last arm's pad reaches over that bolt pair and
# the two have to share it; at 55.8 cm there is 7.3 mm (long) or 3.3 mm
# (short) of clearance. README.md, "v3".
V3_END_T = 4.0  # plate thickness - matches PIVOT_BOSS_T so the
#                 SAME M3 x 8 lands flush here too         (mm)
V3_END_TAIL = 28.0  # free tail past the band's end              (mm)
V3_END_FWD = 14.0  # plate reaches this far forward of the bolts (mm)
V3_END_RISE = 8.0  # yoke slot centre above the band's top edge  (mm)
V3_END_SLOT = 20.5  # webbing slot long dimension - 20 mm strap   (mm)
V3_END_SLOT_H = 4.0  # webbing slot short dimension               (mm)

# The elastic anchors on the BAND now, not on that fitting: one slot per end,
# in a local rise. 20 mm webbing needs a 20.5 mm slot and the band is 17 mm
# tall, so the band grows to END_BOSS_H over the last END_BOSS_ARC of each
# end. Lying the slot along the arc instead would fit the height, but the
# strap would then leave the band edge-on. README.md, "The elastic lands on
# the band", has what it cost.
END_BOSS_H = V3_END_SLOT + 2 * WALL_MIN  # 28.5: the slot plus its walls (mm)
END_BOSS_ARC = V3_END_SLOT_H + 2 * WALL_MIN  # 12.0, along the band      (mm)
END_BOSS_Z = (END_BOSS_H - BAND_H) / 2.0  # 5.75: the anchor stands flush with the band's bottom
# edge, the edge on the bed, and rises 11.5 above its top. Centred (0), it stood 5.75 past both edges
# and the band printed in the air. README.md, "The elastic lands on the band" (2026-12-01).

STRAP_W = 20.0  # elastic webbing width                   (mm)
STRAP_SLOT_W = 4.0  # slot width, along the band              (mm)
STRAP_SLOT_1 = 8.0  # arc distance from the end to slot 1     (mm)
STRAP_SLOT_2 = 18.0  # arc distance from the end to slot 2     (mm)

# --- Yoke (the over-the-top strap) -----------------------------------------
# A VR-headset crown strap. It does not carry much load - the whole assembly
# weighs well under 100 g - but it fixes the band's HEIGHT positively instead
# of by friction, which is what circumference tension is doing today. See
# README.md, "v3", for the geometry and what it buys.
#
# One bracket, bolted to an existing hole pair, so the idea can be tested on
# the band already printed. The bracket is YOKE_W wide, so what has to clear
# an arm is +-YOKE_W/2 = 14 mm, NOT the arm's own PAD_HALF_V of 8.5.
#
# On that basis no single station is clear across the whole head range: the
# centre would have to sit between 120.6 and 125.3 mm of arc, and the rail is
# on a 10 mm pitch. Station 12 is clear to about a 57.5 cm head and station 13
# from about 55.8 cm up, so every head has one - it just is not the same one.
# 12 is right for the 55.8 cm default. v2's continuous slot removes the choice.
# The part is symmetric about its own centreline - print two.
YOKE_STATION = 12  # hole station the bracket bolts to, each side
YOKE_W = 20.5 + 2 * WALL_MIN  # bracket width = slot + wall  (mm)
#                 28.0 left 3.75 beside the slot, just under the floor
YOKE_T = 4.0  # plate thickness - see V3_END_T              (mm)
YOKE_SLOT_W = 20.5  # webbing slot, along the band - 20 mm strap (mm)
YOKE_SLOT_H = 4.0  # webbing slot, vertical                     (mm)
YOKE_RISE = 8.0  # slot centre above the band's top edge      (mm)
YOKE_BAR = 4.0  # material above the slot - it takes the pull (mm)

# --- Electrode cup ---------------------------------------------------------
# Standard gold-plated EEG cup: 10 mm rim, ~4 mm dome, wire off the top.
# Silver-cloth DRY electrodes on a standard ECG snap, not wet gold cups.
#
# The stack, skin outward:
#
#     skin | squidgy silver-cloth dome | arm tip land | snap socket + lead
#                                       ^^^^^^^^^^^^^
#                       0.8 mm, pierced by SNAP_HOLE_D
#
# The electrode's male stud passes through the land and the lead's female
# snap clips on behind it, so the SNAP clamps the arm - the plastic grips
# nothing. That is why the land is PLATE_T and not a thick boss: the stud
# only stands 3.0-4.0 mm proud, and the snap needs ~2.5 mm of it to latch.
# Every millimetre of plastic in the hole is a millimetre the snap loses.
#
# Nominal 4.0 mm adult ECG snap: 4.0 mm tip, 3.0-3.2 mm neck, 3.0-4.0 mm
# tall. Holter kit is sometimes 3.5 mm instead - test_fit settles it.
SNAP_TIP_D = 4.0  # stud tip, the widest part it must pass (mm)
SNAP_HOLE_D = 4.5  # hole in the land - CLEARANCE, not a grip  (mm)
SNAP_POST_H = 3.5  # how far the stud stands off the backing   (mm)
LAND_T = 0.8  # land thickness at the snap - keep thin    (mm)

# ONE land fits every electrode, because they all share the 4.0 mm stud:
# 12 mm cloth, 18 mm cloth and disposable adhesive ECG pads alike. So the
# arms do not care which has arrived - print once, swap electrodes freely.
#
# The land is sized off the SMALLEST dome in hand, minus a margin so the
# plastic edge always sits inside the dome's. Going smaller still would be
# fine for skin but the snap housing needs something to bear on.
ELECTRODE_SIZES = (16.7, 18.0)  # the white domed pair, measured       (mm)
# The 12 mm cups are out: the coloured ones are INSET in their housing, so
# the cloth sits proud of the plastic and makes contact first. Dropping
# them lets the land grow to the TIP_R cap of 7.0 mm, which is more
# bearing under the snap and a better-looking tip. User's call, 2026-11-22.
DOME_MARGIN = 1.0  # plastic stops this far inside the dome    (mm)
TIP_R = 7.0  # land radius cap                            (mm)
SNAP_BEAR_R = 5.0  # land the snap housing must bear on        (mm)

# The snap sits in a SLOT, not a hole, so the electrode slides along the arm
# and the snap's own clamp locks it wherever you set it. This is the only
# per-wearer adjustment the arms had none of - the band rail positions the
# arm, the bend sets the standoff, and this sets the reach.
#
# It is not free: sliding toward the band shortens the working spring, and
# k goes as 1/L^3. A flat 12 mm slot swung the forehead pod from 0.32 N to
# 2.60 N, because its spring is only 17.7 mm long - unusable at the back
# end, where no achievable fold angle gets the force back down.
#
# So the travel is a FRACTION of each arm's own spring instead of a fixed
# length. At 25% the force spans about 2.1x end to end on every arm, short
# spring or long, which a fold adjustment can actually absorb.
SNAP_SLOT_FRAC = 0.25  # electrode travel, as a fraction of the spring

# The clamp pad gets slots too, and these are the better adjustment: the
# arm slides vertically against the band without changing the spring at
# all, so the electrode moves with NO force penalty. The bolts still land
# in the band's fixed hole pairs; it is the arm that slides.
CLAMP_SLOT = 8.0  # vertical travel at the clamp pad          (mm)
STRAIN_D = 3.2  # cable-tie hole for lead strain relief     (mm)
# Lead-through for a 0.5 mm electrode wire. It lands in the rigid plate at
# s = 10.8 on every arm, NOT at the spring - the springs root at 25 to 49.
# Why 2.0 and not 2.5: README, "The arms".
WIRE_LOOP_D = 2.0  # wire lead-through, in the plate past the pivot pad (mm)
# Sewing holes for a fabric sleeve, in rigid plastic only: a pair on the clamp plate beside the
# lash hole, pairs along the 3 mm rib. False rebuilds the arms of 2026-12-01 exactly.
# docs/next-pass.md, "Built 2026-12-01: sewing holes in the arms".
ARM_SEW_HOLES = True
ARM_SEW_D = 2.0  # drawn, about 1.8 printed; 1.4 until 2026-12-10, docs/next-pass.md, "Built 2026-12-10: bigger sewing holes" (mm)
ARM_SEW_EDGE = 1.0  # full-thickness plastic kept round every hole, to any edge or step; 1.2 until 2026-12-10 (mm)
ARM_SEW_PAD_V = 4.0  # the clamp plate's pair, either side of the lash hole (mm)
ARM_SEW_PITCH = 8.0  # rib stations, centred on the rib (mm)

# --- Cable clip ------------------------------------------------------------
# The tunnel size was right first time; the walls around it were not. The
# shell was 8.0 mm across a 7.0 mm bore, which left 0.5 mm of PLA either
# side - one perimeter - and it snapped on the first handling. The bore is
# unchanged and the shell is now sized FROM it.
CLIP_BORE_W = 7.0  # tunnel width - confirmed good on print 1   (mm)
CLIP_BORE_H = 4.0  # tunnel height                              (mm)
CLIP_WALL = 2.0  # wall around the tunnel - was 0.5            (mm)
CLIP_GAP = 1.25  # clearance from the shell to the lower M3 hole  (mm)
# Tunnel centre is DERIVED, not chosen. At a hard-coded -10 the shell sat
# over the lower bolt hole - 1.25 mm in the original, 2.25 mm once the
# walls were thickened - which roofed the hole at z=5 and left a blind
# pocket a bolt could not pass through. Deriving it keeps the shell clear
# whatever the bore width or wall thickness become.
CLIP_Y = -(HOLE_D / 2.0 + CLIP_GAP + CLIP_BORE_W / 2.0 + CLIP_WALL)
# A rectangular tunnel roof is a flat CLIP_BORE_W bridge - 7 mm of
# unsupported PLA, which printed badly. The bore now peaks at 45 deg, so
# the roof needs no support and the flat span drops to
# CLIP_BORE_W - 2*CLIP_ROOF_TAPER = 3 mm, which bridges cleanly.
CLIP_ROOF_TAPER = 2.0  # 45 deg peak above the straight section     (mm)

# --- Plate thicknesses -----------------------------------------------------
PLATE_T = 0.8  # the spring - 2 perimeters at 0.4 mm     (mm)
SPRING_T = 1.0  # the ARMS' base plate and springs since 2026-12-06 (Kai: "make the spring ... a little bit
#                 thicker to apply a bit more pressure"); five 0.2 layers. k goes as t^3 (x1.95) and stress
#                 as t, so every preload was eased to 0.8 of itself: force x1.56, stress unchanged. The snap land
#                 stays LAND_T. PLATE_T is still the test coupons'. docs/arm-preload.md, "Thicker springs".
# The spring is as wide as the band and forked down the middle. Stiffness
# follows TOTAL MATERIAL width, not how it is spread, so two rails of the
# old half-width press exactly as the old solid blade did - no arm got
# longer and no electrode moved. README.md, "The springs are forked".
SPRING_W = BAND_H  # overall spring width: the band, the pivot disc   (mm)
SPRING_FORK_RAMP = 1.5  # the slot opens over this much from the root    (mm)
SPRING_FORK_CLOSE = 1.2  # and shuts again over this much before the land (mm)
# The outer edge comes in to meet the land over a MUCH longer run than the
# slot takes to shut. Tied together they stepped 17 mm down to the 14 mm
# land in 1.2 mm, which is a square shoulder right where the load crosses
# into the electrode. Apart, the rails converge into the land and the slot
# narrows with them.
SPRING_FORK_SHOULDER = 5.0  # outer edge converges into the land over this (mm)
SPRING_FORK_MIN = 2.0  # below this much fully-open slot, stay solid     (mm)
WING_TUCK = 0.5  # the widened run starts this far inside the plate   (mm)
SLOT_END_R = 1.0  # the slot's ends are round, this radius. A tapered end
# is a knife-edge face OCC cannot triangulate, and a round end is the
# better crack-stopper anyway                                         (mm)
BEND_T = 1.6  # the bend zones - warm and form by hand  (mm)
PAD_T = 3.0  # clamp pad and rigid sections, total     (mm)
# The centre station: pod_bias is held flat, not pivoted, so the eye can sit
# 1.0 closer. docs/next-pass.md, "Built 2026-11-27", "Fixed centre mount".
CENTRE_FIXED = True  # pod_bias has no boss and no countersink         (-)
CENTRE_PAD_T = PAD_T  # what stands off the band there: the bare pad  (mm)
CENTRE_NOTCH_W = 2 * PIVOT_R + 2 * 0.2  # 17.4, the master saddle's keyed notch (mm)
# the centre's pad cap makes up the missing boss, so its face and its M3 x 12
# match every other station's: docs/next-pass.md, "Built 2026-11-27", b
PAD_CAP_CENTRE_T = round(PAD_CAP_T + PIVOT_BOSS_T - CENTRE_PAD_T, 3)  # 5.3 (mm)
RIB_INSET = 1.2  # rigid ribs are inset from the edge      (mm)
# No TIP_T any more. The old 2.5 mm boss existed to give a wet gold cup
# something to grip; a snap needs the opposite, so the tip is LAND_T.

# The pad is a DISC of PIVOT_R centred on the bolt, so rotating the arm
# sweeps nothing new past the band's edges. These two are what the plate
# planner needs: both are just the disc's radius.
PAD_HALF_U = PIVOT_R  # pad half height = BAND_H / 2            (mm)
PAD_HALF_V = PIVOT_R  # pad half width, along the band          (mm)

# --- Material --------------------------------------------------------------
# The spring is a cantilever: k = 3EI/L^3. Only E changes with filament, and
# I is fixed by PLATE_T and the ribbon width, so a STIFFER filament needs a
# LONGER spring for the same contact force - not a thinner one (0.8 mm is
# already two perimeters) and not a narrower one (the cup would rock).
#
#   petg      2.0 GPa   the real one: tough, forms at ~80 C, does not creep
#   pla       3.5 GPa   prototype only: forms at ~70 C, creeps under load
#   petg_dry  1.14 GPa  NOT a spool. A lever on spring_plan(): E_ref/1.75
#                       shortens the spring 17 %, so an arm printed in REAL
#                       PETG presses with 1.75x the reference force - which
#                       is what dry contacts want. README.md, "Printing",
#                       has the why and the numbers.
#
# Every arm below is dimensioned for REF_MATERIAL. spring_plan() scales it.
# All three sets are exported on every run - print the ones that match your
# spool, and petg_dry only if you want dry force out of PETG.
MATERIALS = {"petg": 2000.0, "pla": 3500.0, "petg_dry": 2000.0 / 1.75}  # E, MPa
REF_MATERIAL = "petg"
PREVIEW_MATERIAL = "pla"

# Which spool each entry is actually printed in. Only petg_dry differs from
# its own key, because its modulus is a lever and not a material.
PRINTED_IN = {"petg": "petg", "pla": "pla", "petg_dry": "petg"}

RIB_MIN = 3.0  # rigid rib floor. Was 6 to carry the tie hole,
#              which v4 deletes, so the spring gets those 3 mm back.
STRAIN_BACK = 6.0  # tie hole this far back from the spring root  (mm)
STRAIN_MARGIN = 1.2  # rigid material left around the tie hole      (mm)

# --- Arms ------------------------------------------------------------------
# Every arm is a FLAT planar part that hangs DOWNWARD from the band, so the
# M3 pair always lines up with the band's vertical hole pairs.
#
# Local frame, looking at the printed part lying on the bed:
#   +u  down the arm. u = 0 is the band centreline, so the clamp pad
#       spans u = -13 .. +13 and the band's bottom edge is at u = +13.
#   +v  horizontal, along the band. For a right-hand part +v is FORWARD
#       (toward the face) at the temple, and toward the MIDLINE at the
#       forehead - see place_on_band().
#
# `halfw` tapers monotonically to the tip and the LAST value is special:
# spring_force() takes the spring's second moment from halfw[-1] alone.
# Widening the tip to blend it into the land - which v4 tried - doubles
# the contact force without changing a single sched number. The tip's
# appearance is the LAND's job, and that grew from r5.0 to r7.0 when the
# 12 mm cups were dropped.
#
# `sched` is the thickness schedule along the centreline's arc length s:
#   (s0, s1, thickness, inset). Everything is PLATE_T to start with and each
#   entry adds material on the outward (away from skin) face only, so the
#   skin side stays flat and the whole part prints with no support.
#
#   Read it as: clamp pad, bend zone, rigid rib - in that order. The LAST
#   entry is the rib, and where it ENDS is the spring root: everything past
#   it is bare PLATE_T and is the spring. So the spring's length is
#   sum(segments) - sched[-1][1], which is what spring_plan() works on.
#
# A BEND ZONE is a BEND_T stretch. A planar arm cannot follow the head -
# the skull falls away about 16 mm between the temple and the orbital rim -
# so warm each bend zone with a hairdryer (~80 C for PETG) and form it to
# the wearer once. It then holds. `bend_hint` is the angle at which the
# electrode just TOUCHES - zero force.
#
# `preload` is the tip deflection the fold adds on top of that, which is what
# presses: F = k * preload. `former` is the outer diameter of the cylinder the
# bend zone is wrapped round, and the bend zone's length is solved so that
# zone / (former/2 + BEND_T/2) = bend_hint + preload / lever. Raised
# 2026-12-04, mastoid most: docs/arm-preload.md has the why and the numbers.
PRELOAD = 3.0  # the old design deflection, still the default    (mm)

ARMS = {
    "pod_forehead": dict(
        # down past the band's edge, then an L turn so the spring can run
        # sideways along the brow: there is no room for a 20 mm cantilever
        # in the 20 mm between the band and AF7/AF8.
        pts=[(0, 0), (13, 0), (18, 5), (21, 12), (22, 20), (22, 30)],
        # rails 4.5 like the rim's since 2026-12-06 (Kai: "a lot of the smaller arms have really thin necks");
        # they were 3.4 -> 2.75, preload eased to hold the force: docs/arm-preload.md, "Wider necks"
        halfw=[PIVOT_R, PIVOT_R, 6.5, 4.5, 4.5, 4.5],
        sched=[(0, 13, PAD_T, 0.0), (13, 20.95, BEND_T, 1.2), (20.95, 28, PAD_T, RIB_INSET)],
        theta=48.0,  # band station, deg from forehead centre
        bend_hint=16,
        # eased 0.85x 2026-12-06 (Kai: "slightly too much pressure"): docs/arm-preload.md, "Eased"
        preload=1.50,  # 1.76 before that, 2.88 on the thin rails, 3.6 on the 0.8 springs, 3.0 before 2026-12-04
        # one former for every arm since 2026-12-06: docs/arm-preload.md, "One former"
        former=45.0,
    ),
    "arm_rim": dict(
        # the gaze pair. Down in front of the ear and forward along the
        # orbital rim, to where a spectacle hinge sits.
        #
        # The bend zone is solved, not round, so that a 45 mm former lands
        # exactly on this arm's target fold - in ALL THREE sets at once,
        # because the zone no longer changes with material. 8.7 mm until
        # 2026-12-04, 9.1 for the raised preload.
        pts=[(0, 0), (13, 0), (22, 4), (32, 10), (40, 16), (48, 25)],
        halfw=[PIVOT_R, PIVOT_R, 7, 5.5, 4.8, 4.5],
        sched=[(0, 13, PAD_T, 0.0), (13, 21.42, BEND_T, 1.2), (21.42, 33, PAD_T, RIB_INSET)],
        theta=62.0,
        bend_hint=17,
        # eased 0.85x 2026-12-06: docs/arm-preload.md, "Eased"
        preload=2.45,  # 2.88 before that, 3.6 until the 1.0 springs (2026-12-06), 3.0 before
        former=45.0,
    ),
    "pod_bias": dict(
        # BIAS / driven-right-leg return. ONE of these, not a pair.
        #
        # v4: STRAIGHT, at theta = 0. A straight arm's LENGTH IS ITS DROP, so
        # 40 mm is the SHORTEST it can be and still have a spring - it lands
        # above the brow ridge at the midline and presses 1.25 N, which only
        # a DRL return can afford. README.md, "v4", has why.
        #
        # 2026-12-06, Kai: shortened to "really quite small", 40 -> 28 mm. It is a STUB now, not a
        # spring: fold it to just touching and the band presses it. docs/arm-preload.md, "Eased".
        # 2026-12-08, Kai: "shorter still", 28 -> 24 mm: the land at its floor (r 5, SNAP_BEAR_R), a 1 mm rib and no
        # slot travel, so the land starts just past the rib. docs/arm-preload.md, "Shorter bias".
        pts=[(0, 0), (13, 0), (24, 0)],
        halfw=[PIVOT_R, PIVOT_R, 4.5],
        sched=[(0, 13, PAD_T, 0.0), (13, 17.59, BEND_T, 1.2), (17.59, 18.59, PAD_T, RIB_INSET)],
        rib_min=1.0,
        land_r=5.0,
        slot=0.0,
        theta=0.0,
        bend_hint=16,
        preload=0.1,  # 1.76 on the 40 mm arm; 1 deg of fold is ~0.2 mm here: docs/arm-preload.md, "Eased"
        former=30.0,  # the 30 mm tube: the 45 mm can's zone would eat the spring. docs/arm-preload.md, "Eased"
        single=True,  # BIAS needs one contact, not a left/right pair
        fixed=CENTRE_FIXED,  # clamped flat, no boss: see CENTRE_PAD_T
    ),
    "arm_mastoid": dict(
        # TP9 / TP10, onto the MASTOID PROCESS - the bony lump behind the
        # earlobe, below the ear canal.
        #
        # v4 hooks the tip 13 mm FORWARD and takes bend_hint from 14 to 24:
        # a straight drop from theta = 100 lands on the occipital hairline,
        # not the mastoid. README.md, "v4", has the anatomy.
        pts=[(0, 0), (13, 0), (28, 2), (46, 5), (60, 9), (72, 13)],
        halfw=[PIVOT_R, PIVOT_R, 7, 5.5, 4.8, 4.5],
        sched=[(0, 13, PAD_T, 0.0), (13, 24.82, BEND_T, 1.2), (24.82, 49, PAD_T, RIB_INSET)],
        theta=100.0,
        bend_hint=24,
        # Kai, 2026-12-04: the mastoids "are not given enough pressure".
        preload=4.8,  # 6.0 until the 1.0 springs (2026-12-06), 3.0 before 2026-12-04: docs/arm-preload.md
        former=45.0,  # 40 mm tube until 2026-12-06: docs/arm-preload.md, "One former"
    ),
}

# Arms that are drawn but not worn. They are NOT in ARMS, so the band has no station for them, no cover has a
# bolt for them and main() writes no STL. Moving an entry back into ARMS brings its station, the longer plate1
# and the longer covers back. under_eye_arms.py still builds the pair from here.
# Retired 2026-12-12 (Kai: "can we drop them and go back to using the old band that's smaller"):
# docs/under-eye-arms.md, "Retired, 2026-12-12".
RETIRED_ARMS = {
    "arm_infraorbital": dict(
        # the under-eye pair, for vertical gaze. From 2026-12-09 to 2026-12-12 it was a THIRD set, worn with the
        # rims (Kai: "also the 3rd set of under eye arm"), at its own station 20 mm of arc behind arm_rim's.
        # 2026-12-09, Kai: "I don't think they're going to reach under the eye". They didn't: folded at the band, the
        # hook hit the cheekbone at ~10 deg and stopped 11 mm off the face beside the eye. Now it hangs straight
        # (no fold at the band), runs forward along the cheekbone, and its ONE bend zone is in that run: folded
        # round the 45 mm can about the arm's own vertical, it wraps the last 50 mm round the cheek to under the
        # pupil. Spring 13 mm: on this arm the force comes from the wrap. docs/under-eye-arms.md, "The wrap".
        # The pad ends at 12 and there is a corner-free vertex at (70, 30): without them the pad and the first rib,
        # both PAD_T, leave a few non-manifold edges where they meet (under-eye-arms.md, "The wrap").
        pts=[(0, 0), (13, 0), (58, 0), (64, 1.6), (68.4, 6), (70, 12), (70, 30), (70, 84.3)],
        halfw=[PIVOT_R, PIVOT_R, 7.0, 6.8, 6.5, 6.2, 5.78, 4.5],
        sched=[(0, 12, PAD_T, 0.0), (12, 100.8, PAD_T, RIB_INSET), (100.8, 127.5, BEND_T, 1.2),
               (127.5, 136.0, PAD_T, RIB_INSET)],
        theta=74.0,
        bend_hint=56.3,  # the wrap, electrode just touching the face model (docs/next-pass/formed_arm.py)
        preload=5.67,  # fold_plan's in-plane mm for 9.3 deg more: 5.4 mm into the cheek, 0.8 N on the formed model
        former=45.0,
    ),
}


OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stl")
SOFTENED = []  # what soften() actually managed, reported at the end


# ===========================================================================
# Head-frame helpers
# ===========================================================================


def ellipse_point(theta_deg: float, a: float = HEAD_A, b: float = HEAD_B):
    """Plan-view point on the head ellipse. theta=0 is forehead centre, +right."""
    t = math.radians(theta_deg)
    return (a * math.sin(t), b * math.cos(t))


def ellipse_tangent(theta_deg: float, a: float = HEAD_A, b: float = HEAD_B):
    t = math.radians(theta_deg)
    tx, ty = a * math.cos(t), -b * math.sin(t)
    n = math.hypot(tx, ty)
    return (tx / n, ty / n)


def ellipse_normal(theta_deg: float, a: float = HEAD_A, b: float = HEAD_B):
    """Outward unit normal in plan view."""
    t = math.radians(theta_deg)
    nx, ny = b * math.sin(t), a * math.cos(t)
    n = math.hypot(nx, ny)
    return (nx / n, ny / n)


def arc_length(t0: float, t1: float, steps: int = 2000) -> float:
    """Arc length of the inner ellipse between two angles, in mm."""
    total = 0.0
    px, py = ellipse_point(t0)
    for i in range(1, steps + 1):
        t = t0 + (t1 - t0) * i / steps
        x, y = ellipse_point(t)
        total += math.hypot(x - px, y - py)
        px, py = x, y
    return total


def crown_scale(z: float, c: float = None) -> float:
    """How much the plan ellipse shrinks at height z above the canthus line."""
    c = HEAD_C if c is None else c
    return max(0.0, 1.0 - min(1.0, (abs(z) / c) ** HEAD_N)) ** (1.0 / HEAD_N)


def coronal_arc(a: float = None, c: float = None, steps: int = 20000) -> float:
    """Bitragion coronal arc: ear to ear straight over the crown, in mm."""
    a = HEAD_A if a is None else a
    c = HEAD_C if c is None else c
    total, px, pz = 0.0, a, 0.0
    for i in range(1, steps + 1):
        z = c * i / steps
        x = a * crown_scale(z, c)
        total += math.hypot(x - px, z - pz)
        px, pz = x, z
    return 2 * total


def yoke_strap(theta_deg: float, a=None, b=None, c=None, steps: int = 20000):
    """Strap arc from one anchor over the crown to the other, plus its rise.

    The anchor sits on the band's TOP edge, at BAND_Z + BAND_H/2. The path is
    the plane section through both anchors and the vertex; for a symmetric
    pair that plane contains the x direction, so it is fixed by the straight
    (y, z) line from anchor to vertex, and x follows from the plan ellipse at
    that height. Returns (length mm, rise deg at the anchor, anchor xyz).
    """
    a = HEAD_A if a is None else a
    b = HEAD_B if b is None else b
    c = HEAD_C if c is None else c
    z0 = BAND_Z + BAND_H / 2.0
    s0 = crown_scale(z0, c)
    t = math.radians(theta_deg)
    ax, ay = a * s0 * math.sin(t), b * s0 * math.cos(t)
    half, px, py, pz, rise = 0.0, ax, ay, z0, None
    for i in range(1, steps + 1):
        z = z0 + (c - z0) * i / steps
        y = ay * (c - z) / (c - z0)
        s = crown_scale(z, c)
        x = 0.0 if s < 1e-9 else a * s * math.sqrt(max(0.0, 1.0 - (y / (b * s)) ** 2))
        half += math.sqrt((x - px) ** 2 + (y - py) ** 2 + (z - pz) ** 2)
        if rise is None:
            rise = math.degrees(math.atan2(z - pz, math.hypot(x - px, y - py)))
        px, py, pz = x, y, z
    return 2 * half, rise, (ax, ay, z0)


def theta_at_arc(target_s: float, t_start: float, direction: float) -> float:
    """Walk round the ellipse from t_start until target_s mm of arc is covered."""
    step = 0.05 * direction
    t = t_start
    s = 0.0
    px, py = ellipse_point(t)
    while s < target_s and abs(t) <= 179.0:
        t += step
        x, y = ellipse_point(t)
        s += math.hypot(x - px, y - py)
        px, py = x, y
    return t


# ===========================================================================
# Profile helpers
# ===========================================================================


def v3_windows():
    """Each arm's clamp-pad span in arc mm, across the fitted head range."""
    out = {}
    for name, spec in ARMS.items():
        a0 = arc_length(0.0, spec["theta"])
        arcs = [a0 * (c / (arc_length(-180.0, 180.0) / 10.0)) for c in V3_HEADS]
        out[name] = (min(arcs) - PAD_HALF_V, max(arcs) + PAD_HALF_V)
    return out


def v3_plan(keep_mastoid=True):
    """Full-height plates and the band's end, both in arc mm.

    Windows closer together than V3_MIN_ARCH are merged, because an arch too
    short to see is just a stress riser. The first plate is pulled out to the
    midline so the brow is one keystone rather than a sliver either side of
    centre - pod_bias only uses one side, but an asymmetric band looks broken.
    """
    w = v3_windows()
    spans = sorted(w[n] for n in w if keep_mastoid or n != "arm_mastoid")
    merged = []
    for lo, hi in spans:
        if merged and lo <= merged[-1][1] + V3_MIN_ARCH:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    merged[0][0] = 0.0
    # pod_bias moved to theta = 0 in v4, so its own window is only +-PIVOT_R
    # and the keystone came out an 8 mm tab between two 49 mm arches. The
    # keystone also carries the crown lug, whose pull is the largest single
    # load on the band, so it is sized for the lug and not for the bias pad.
    merged[0][1] = max(merged[0][1], LUG_ARC / 2.0 + V3_EDGE + V3_SLOT_INSET)
    # The band has to reach past the elastic slot as well. The slot sits
    # WALL_MIN clear of the rail slot's end and keeps WALL_MIN of its own
    # past it, which is END_BOSS_ARC from where the rail slot stops - 4 mm
    # more than V3_EDGE alone gives, on both bands.
    anchor = (merged[-1][1] - V3_SLOT_INSET) + END_BOSS_ARC
    return [tuple(m) for m in merged], max(merged[-1][1] + V3_EDGE, anchor)


def soften(shape, pick, radius):
    """Fillet whichever edges `pick` selects. Advisory: never fails the build.

    A fillet on a boolean solid is the one operation here that OCC can refuse
    for reasons that have nothing to do with the model being wrong, and a
    part with a sharp edge still prints. So this never raises.

    OCC fillets a SET at once and fails the whole set if any member fails,
    and it gives two different ways for that to happen: a genuinely
    impossible edge, like the lug's base corners where three faces meet
    tighter than the radius the rest of the band takes happily, and a set
    that fails although every member succeeds alone - all sixteen arch steps
    did exactly that. So: try the whole set at descending radii first, and
    only then drop the edges that take no radius at all and retry.

    Doing it one edge at a time instead does NOT work, and the reason is
    worth keeping: a fillet creates new edges in the same place, which match
    the predicate again, so re-selecting hands back a fillet of a fillet and
    the loop walks off the part. Select once, apply once.

    Returns (shape, n_filleted, radius_used); n = 0 nothing matched,
    -1 nothing took.
    """
    try:
        es = [e for e in shape.edges() if pick(e)]
    except Exception:
        return shape, -1, 0.0
    if not es:
        return shape, 0, 0.0

    ladder = (radius, radius * 0.66, radius * 0.4, radius * 0.25)
    try:
        return fillet(es, radius=radius), len(es), radius
    except Exception:
        pass

    # MOST edges at the FULL radius beats ALL of them at a token one. The
    # point of a radius at a step is the stress riser, and 0.3 mm on a 4 mm
    # step is decoration - so drop the edges that cannot take the real
    # radius before reaching for a smaller one.
    good = []
    for e in es:
        try:
            fillet([e], radius=radius)
            good.append(e)
        except Exception:
            pass
    if good and len(good) < len(es):
        try:
            return fillet(good, radius=radius), len(good), radius
        except Exception:
            pass
    for r in ladder[1:]:
        try:
            return fillet(es, radius=r), len(es), r
        except Exception:
            continue
    for r in ladder:
        try:
            return fillet(good, radius=r), len(good), r
        except Exception:
            continue
    return shape, -1, 0.0


def _radial_edge_at(z, tol=0.08, signed=False, length=None):
    """An edge that runs across the band's thickness at this height.

    These are the step corners: where the lug meets the band's top edge, and
    where a plate drops into an arch. Both are stress risers that a radius
    fixes, and both are a line of a known length at a known z.

    `length` defaults to BAND_T. The lug and the elastic anchor are both
    BAND_T - 0.4 thick, so their steps need their own pass - at the default
    they miss by 0.4, which is outside the 0.35 window and silently leaves
    the sharpest corners on the band unrounded.
    """
    want = BAND_T if length is None else length

    def pick(e):
        try:
            c = e.center()
            hit = (abs(c.Z - z) < tol) if signed else (abs(abs(c.Z) - abs(z)) < tol)
            return hit and abs(e.length - want) < 0.35
        except Exception:
            return False
    return pick


def band_path(t0, t1, n=60, offset=None):
    """A SPLINE through the band's centreline between two angles.

    It has to be a spline, not a Polyline. A polyline path makes sweep()
    mitre a prism at every vertex, and on a 180-segment path those mitres
    self-intersect: the result still looks right and reports the right
    bounding box, but its volume comes out at -2.85 cm3 against a true
    23.0 and it is not a usable solid. A spline through the same points
    gives 23.02 and is valid.
    """
    off = BAND_T / 2.0 if offset is None else offset
    pts = []
    for i in range(n + 1):
        th = t0 + (t1 - t0) * i / n
        px, py = ellipse_point(th)
        nx, ny = ellipse_normal(th)
        pts.append((px + nx * off, py + ny * off, 0.0))
    return Spline(*pts), pts


def swept_bar(t0, t1, height, thick, radius, z_centre=0.0, n=60,
               r_shift=0.0):
    """A length of band with ROUNDED long edges, swept along its own arc.

    This is what replaces extrude(ring_face(...)) for anything that shows.
    A prism's four long arrises are square, and on this band they are not
    even single edges to fillet afterwards - ring_face samples the ellipse
    into a polygon, so the top arris alone is some hundreds of 0.7 mm
    segments. Rounding the PROFILE instead gets all four in one operation,
    and leaves a smooth surface rather than a faceted one.
    """
    path, pts = band_path(t0, t1, n)
    p0 = Vector(*pts[0])
    tan = (Vector(*pts[1]) - p0).normalized()
    pl = Plane(origin=p0, z_dir=tan, x_dir=Vector(0, 0, 1))
    # In that plane +x is global +z and +y is INWARD, toward the head: the
    # frame is tan x zhat, which comes out as minus the outward normal all
    # the way round. r_shift therefore moves the profile toward the skin.
    prof = Pos(0, r_shift, 0) * RectangleRounded(height, thick, radius)
    bar = sweep(pl * prof, path, is_frenet=True)
    return Pos(0, 0, z_centre) * bar


def _arris_at(sign):
    """A long edge lying in a horizontal plane: the band's visible corners.

    These are the arrises you see and feel - the top and bottom edges of the
    band, the edges of each arch, and the lug's outline - as opposed to the
    short radial edges at a step, which _radial_edge_at picks.

    The |z| test is not cosmetic. The rail slot's edges sit at +-1.6 and the
    nut lane's at +-2.9, and the nut bears on only 1.3 mm of ledge between
    them: a 1 mm round there would eat most of it. So everything within
    4.5 mm of the centreline is left square on purpose.
    """
    def pick(e):
        try:
            bb = e.bounding_box()
            z = bb.center().Z
            return (bb.size.Z < 0.1 and e.length > 8.0
                    and abs(z) > 4.5 and (z > 0) == (sign > 0))
        except Exception:
            return False
    return pick


def ring_face(t0, t1, din=0.0, dout=0.0):
    """Plan-view annulus segment: skin side to outer face, between two angles."""
    n = max(8, int(abs(t1 - t0) * 2))
    inner, outer = [], []
    for i in range(n + 1):
        th = t0 + (t1 - t0) * i / n
        px, py = ellipse_point(th)
        nx, ny = ellipse_normal(th)
        inner.append((px - nx * din, py - ny * din))
        outer.append((px + nx * (BAND_T + dout), py + ny * (BAND_T + dout)))
    return face_from(outer + inner[::-1])


def ribbon(pts, halfw):
    """Outline polygon of a variable-width ribbon along a centreline."""
    n = len(pts)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        if i == 0:
            tx, ty = pts[1][0] - x, pts[1][1] - y
        elif i == n - 1:
            tx, ty = x - pts[-2][0], y - pts[-2][1]
        else:
            tx, ty = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        m = math.hypot(tx, ty)
        tx, ty = tx / m, ty / m
        nx, ny = -ty, tx
        w = halfw[i]
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    return left + right[::-1]


def face_from(poly):
    pts3 = [(p[0], p[1], 0.0) for p in poly]
    return make_face(Polyline(*pts3, close=True))


def cumulative_s(pts):
    s = [0.0]
    for i in range(1, len(pts)):
        s.append(s[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    return s


def sample_at(pts, halfw, s, target):
    """Interpolate centreline point and half-width at arc length `target`."""
    target = max(s[0], min(s[-1], target))
    for i in range(len(s) - 1):
        if s[i] <= target <= s[i + 1]:
            span = s[i + 1] - s[i]
            f = 0.0 if span < 1e-9 else (target - s[i]) / span
            x = pts[i][0] + f * (pts[i + 1][0] - pts[i][0])
            y = pts[i][1] + f * (pts[i + 1][1] - pts[i][1])
            w = halfw[i] + f * (halfw[i + 1] - halfw[i])
            return (x, y), w
    return pts[-1], halfw[-1]


def spring_plan(spec, material=REF_MATERIAL):
    """Scale an arm's spring to a filament, and re-place its tie hole.

    k = 3EI/L^3, so matching REF_MATERIAL's contact force in a stiffer
    filament needs a spring (E/E_ref)^(1/3) longer. That length is taken out
    of the rigid rib, which sits between the bend zone and the spring. The
    bend zone only gives ground once the rib would drop below RIB_MIN, since
    a shorter bend zone means a tighter fold.

    The tie hole then goes as close to the spring root as the rib allows,
    with STRAIN_MARGIN of rigid material all round. It must never land in a
    bend zone: a 3.2 mm hole through 1.6 mm of plate, at the exact line you
    fold, is a crack waiting to happen - in PLA especially.

    Returns (sched, spring_s, strain_s) in arc length along the centreline.
    """
    scale = (MATERIALS[material] / MATERIALS[REF_MATERIAL]) ** (1.0 / 3.0)
    total = cumulative_s(spec["pts"])[-1]
    sched = [list(e) for e in spec["sched"]]

    # stretch the spring, and let the rib absorb it
    rib = sched[-1]
    rib[1] = total - (total - rib[1]) * scale
    rib[0] = min(rib[0], rib[1] - spec.get("rib_min", RIB_MIN))   # rib_min: pod_bias's stub, docs/arm-preload.md "Shorter bias"
    for e in sched[:-1]:
        e[1] = min(e[1], rib[0])
        e[0] = min(e[0], e[1])

    lo = rib[0] + STRAIN_D / 2.0 + STRAIN_MARGIN
    hi = rib[1] - STRAIN_D / 2.0 - STRAIN_MARGIN
    strain_s = max(lo, min(hi, rib[1] - STRAIN_BACK))
    return [tuple(e) for e in sched], rib[1], strain_s


def fork_profile(pts, halfw, rib_s, spring_s, land_s):
    """Stations along the forked spring: (point, outer half-width, slot half-width).

    Rail width is the ORIGINAL halfw at every station, so spring_force needs
    no change - see README.md, "The springs are forked", for why that holds.

    The stations are SPARSE on purpose: the centreline's own vertices plus
    the few points where the profile changes slope. Resampling this every
    0.4 mm looks tidier and breaks the mesh - `ribbon` takes its normal from
    pts[i-1]..pts[i+1], so on a dense run through a corner the normal turns
    inside 1 mm, and an 8.5 mm offset then folds back through itself. That
    cost 948 non-manifold edges on pod_forehead before it was caught.
    """
    span = land_s - spring_s
    ramp, shut = SPRING_FORK_RAMP, SPRING_FORK_CLOSE
    shoulder = SPRING_FORK_SHOULDER
    if span < ramp + shoulder + SPRING_FORK_MIN:
        room = span - SPRING_FORK_MIN
        if room <= 0.2:
            return []  # nothing worth forking
        k = room / (ramp + shoulder)
        ramp, shoulder = ramp * k, shoulder * k
        shut = min(shut, shoulder)

    cs = cumulative_s(pts)
    hw = SPRING_W / 2.0
    land_r = land_radius()
    marks = [rib_s, spring_s, spring_s + ramp,
             land_s - shoulder, land_s - shut, land_s]
    marks += [v for v in cs if rib_s < v < land_s]
    stations = []
    for t in sorted(marks):
        if rib_s - 1e-9 <= t <= land_s + 1e-9 and (
                not stations or t - stations[-1] > 1e-6):
            stations.append(min(max(t, rib_s), land_s))

    flare = max(spring_s - rib_s, 1e-6)
    rows = []
    for t in stations:
        (x, y), w = sample_at(pts, halfw, cs, t)
        a_out = min(1.0, max(0.0, (t - rib_s) / flare))
        b_sh = min(1.0, (land_s - t) / shoulder) if shoulder > 0 else 1.0
        b_sl = min(1.0, (land_s - t) / shut) if shut > 0 else 1.0
        outer = w + (hw - w) * a_out
        if b_sh < 1.0:
            outer = land_r + (outer - land_r) * b_sh   # converge into the land
        outer = max(outer, w)
        a_slot = min(1.0, max(0.0, (t - spring_s) / ramp)) if ramp > 0 else 1.0
        rows.append(((x, y), outer, max(0.0, (outer - w) * a_slot * b_sl)))

    # Tuck the widened run's first station INSIDE the plate it grows out of.
    # Left flush, its edge is coincident with the base ribbon's and the union
    # pinches: one vertical edge ends up shared by four faces instead of two.
    (x0, y0), o0, s0 = rows[0]
    rows[0] = ((x0, y0), max(0.4, o0 - WING_TUCK), s0)
    return rows


def spring_force(spec, material, deflection=None, slot_offset=0.0, printed_in=None):
    """Contact force at the electrode, from cantilever theory. Newtons.

    `deflection` defaults to the arm's own `preload` (PRELOAD if it has none).

    `slot_offset` is where the electrode sits in its slot, negative toward
    the band. It shortens the working spring, and k goes as 1/L^3, so this
    is not a small effect - it is reported at both ends for that reason.

    `material` picks the spring LENGTH, `printed_in` the E that length is
    loaded with. They differ only for petg_dry, whose modulus is a lever and
    not a spool: pass PRINTED_IN[material] and you get the force the arm in
    your hand will press with, not the one its scaling pretended to.
    """
    if deflection is None:
        deflection = spec.get("preload", PRELOAD)
    _, spring_s, _ = spring_plan(spec, material)
    length = cumulative_s(spec["pts"])[-1] - spring_s + slot_offset
    inertia = 2 * spec["halfw"][-1] * SPRING_T**3 / 12.0
    modulus = MATERIALS[printed_in or material]
    return 3 * modulus * inertia / length**3 * deflection


def fold_plan(spec, material=REF_MATERIAL):
    """(zone length, lever, target fold, fold the former gives, preload it gives).

    The lever is the in-plane distance from the bend zone's middle to the
    electrode, measured along the waist: a fold of a radians moves the
    electrode a * lever out of the plane. Angles in degrees, lengths in mm.
    """
    sched, _, _ = spring_plan(spec, material)
    b0, b1 = sched[-2][0], sched[-2][1]
    pts, hw = spec["pts"], spec["halfw"]
    cs = cumulative_s(pts)
    (x0, y0), _ = sample_at(pts, hw, cs, b0)
    (x1, y1), _ = sample_at(pts, hw, cs, b1)
    d = math.hypot(x1 - x0, y1 - y0)
    tx, ty = pts[-1]
    lever = ((tx - (x0 + x1) / 2) * (x1 - x0) + (ty - (y0 + y1) / 2) * (y1 - y0)) / d
    target = spec["bend_hint"] + math.degrees(spec.get("preload", PRELOAD) / lever)
    od = former_od(spec, material)
    gives = math.degrees((b1 - b0) / (od / 2 + BEND_T / 2)) if od else float("nan")
    return b1 - b0, lever, target, gives, math.radians(gives - spec["bend_hint"]) * lever


def former_od(spec, material=REF_MATERIAL):
    """The arm's former OD for this set: `former` is a number or a per-set dict."""
    f = spec.get("former")
    return f.get(material) if isinstance(f, dict) else f


def head_position(spec, side=+1):
    """Where an arm's electrode lands in head coordinates, as printed.

    Mirrors place_on_band: local +u runs straight down, local +v runs along
    n_hat x (-z_hat), which on the forehead points toward the midline. The
    bend is NOT applied, so this is the flat-part position - good enough to
    check that two electrodes are not fighting for the same patch of skin.
    """
    import math as _m
    th = spec["theta"] * side
    px, py = ellipse_point(th)
    nx, ny = ellipse_normal(th)
    u, v = spec["pts"][-1]
    ox, oy = px + nx * BAND_T, py + ny * BAND_T
    return (ox + v * -ny, oy + v * nx, BAND_Z - u)


def tip_direction(spec):
    """Unit vector along the arm's last segment - the way the slot runs."""
    (x0, y0), (x1, y1) = spec["pts"][-2], spec["pts"][-1]
    d = math.hypot(x1 - x0, y1 - y0)
    return (x1 - x0) / d, (y1 - y0) / d


def slot_travel(spec, material=REF_MATERIAL):
    """Electrode travel for this arm: a fraction of its own spring."""
    _, spring_s, _ = spring_plan(spec, material)
    spring = cumulative_s(spec["pts"])[-1] - spring_s
    return spec.get("slot", spring * SNAP_SLOT_FRAC)


def slot_ends(spec, material=REF_MATERIAL):
    """The two slot centres, nominal tip +- half the travel."""
    tip = spec["pts"][-1]
    dx, dy = tip_direction(spec)
    half = slot_travel(spec, material) / 2.0
    return ((tip[0] - dx * half, tip[1] - dy * half),
            (tip[0] + dx * half, tip[1] + dy * half))


def stadium(spec, radius, material=REF_MATERIAL):
    """Faces making a stadium of the given radius along the slot axis.

    Returned as a list because build123d unions the extruded solids more
    reliably than it unions a mixed bag of sketches and faces.
    """
    a, b = slot_ends(spec, material)
    faces = [Pos(a[0], a[1], 0) * Circle(radius)]
    if math.hypot(b[0] - a[0], b[1] - a[1]) > 1e-9:
        faces.append(Pos(b[0], b[1], 0) * Circle(radius))
        faces.append(face_from(ribbon([a, b], [radius, radius])))
    return faces


def land_radius(spec=None):
    """Radius of the snap land. One value for every arm and every electrode.

    Bounded below by what the lead's snap housing has to bear on, and above
    by the smallest dome in hand less DOME_MARGIN, so the printed edge
    always sits inside the cloth. That makes a single set of arms work with
    12 mm domes, 18 mm domes and disposable pads - they share the stud, and
    the stud is the only thing the plastic actually touches.
    """
    if spec is not None and "land_r" in spec:     # pod_bias's stub: docs/arm-preload.md, "Shorter bias"
        return max(SNAP_BEAR_R, spec["land_r"])
    smallest = min(ELECTRODE_SIZES)
    return max(SNAP_BEAR_R, min(TIP_R, smallest / 2.0 - DOME_MARGIN))


def slice_centreline(pts, halfw, s0, s1, inset):
    """Centreline/width lists between two arc lengths, narrowed by `inset`."""
    s = cumulative_s(pts)
    s0 = max(0.0, s0)
    s1 = min(s[-1], s1)
    p0, w0 = sample_at(pts, halfw, s, s0)
    cp, cw = [p0], [max(w0 - inset, 1.2)]
    # EPS: a vertex sitting a hair from a clip boundary makes a degenerate
    # segment, which OCC meshes as a null triangulation and leaves the solid
    # non-manifold. Swallow any vertex within EPS of either end.
    EPS = 0.3
    for i, si in enumerate(s):
        if s0 + EPS < si < s1 - EPS:
            cp.append(pts[i])
            cw.append(max(halfw[i] - inset, 1.2))
    p1, w1 = sample_at(pts, halfw, s, s1)
    cp.append(p1)
    cw.append(max(w1 - inset, 1.2))
    return cp, cw


# ===========================================================================
# Parts
# ===========================================================================


def build_band():
    """The elliptical C. Printed lying flat: Z is the band height."""
    t0, t1 = -BAND_SWEEP, BAND_SWEEP
    steps = 240
    inner, outer = [], []
    for i in range(steps + 1):
        th = t0 + (t1 - t0) * i / steps
        px, py = ellipse_point(th)
        nx, ny = ellipse_normal(th)
        inner.append((px, py))
        outer.append((px + nx * BAND_T, py + ny * BAND_T))
    poly = outer + inner[::-1]
    band = extrude(face_from(poly), amount=BAND_H)
    band = Pos(0, 0, -BAND_H / 2) * band

    # --- M3 hole stations, walking out from the forehead centre both ways ---
    stations = []
    for direction in (+1.0, -1.0):
        s = 0.0
        if direction < 0:
            s = HOLE_PITCH  # don't double up on theta = 0
        limit = arc_length(0.0, BAND_SWEEP) - HOLE_MARGIN
        while s <= limit:
            stations.append(theta_at_arc(s, 0.0, direction))
            s += HOLE_PITCH
    stations = sorted(set(round(t, 4) for t in stations))

    for th in stations:
        px, py = ellipse_point(th)
        nx, ny = ellipse_normal(th)
        tx, ty = ellipse_tangent(th)
        pl = Plane(
            origin=Vector(px + nx * BAND_T / 2, py + ny * BAND_T / 2, 0),
            z_dir=Vector(nx, ny, 0),
            x_dir=Vector(tx, ty, 0),
        )
        band -= pl * Cylinder(HOLE_D / 2, BAND_T * 4)

    # --- strap slots, two per end, ladder-lock style ------------------------
    for direction in (+1.0, -1.0):
        end_t = BAND_SWEEP * direction
        for s in (STRAP_SLOT_1, STRAP_SLOT_2):
            th = theta_at_arc(arc_length(0.0, BAND_SWEEP) - s, 0.0, direction)
            px, py = ellipse_point(th)
            nx, ny = ellipse_normal(th)
            tx, ty = ellipse_tangent(th)
            pl = Plane(
                origin=Vector(px + nx * BAND_T / 2, py + ny * BAND_T / 2, 0),
                z_dir=Vector(nx, ny, 0),
                x_dir=Vector(tx, ty, 0),
            )
            band -= pl * Box(STRAP_SLOT_W, STRAP_W, BAND_T * 4)

    return band, stations


def build_band_v3(keep_mastoid=True):
    """The v3 band: tapered, with a continuous slot instead of a hole rail.

    Built the same way it would be cut: a full-length spine at V3_NECK hung
    from the straight top edge, plus full-height plates wherever an arm
    clamps. The arches are what is left between them.

    The slot runs within each plate, not the whole band - an arm only ever
    clamps on a plate, and a slot crossing an arch would break out of an
    18 mm neck, since the lower slot edge sits at -6.6 and the neck stops at
    -5. That is the taper and the rail agreeing with each other rather than a
    compromise.
    """
    plates, end_s = v3_plan(keep_mastoid)
    end_t = theta_at_arc(end_s, 0.0, +1.0)
    top = BAND_H / 2.0

    # Cut the arches out of a full-height blank rather than joining plates to
    # a spine. Plate and spine would share their inner and outer faces exactly
    # - tangent along the whole length - and a union across coincident faces
    # is what the solid kernel objects to. A cut has no such problem, and it
    # is also how the part gets made: one blank, material removed.
    band = swept_bar(-end_t, end_t, BAND_H, BAND_T, ARRIS_R)
    for i in range(len(plates) - 1):
        t0 = theta_at_arc(plates[i][1], 0.0, +1.0)
        t1 = theta_at_arc(plates[i + 1][0], 0.0, +1.0)
        for sgn in (+1, -1):
            a, b = sorted((sgn * t0, sgn * t1))
            h = (BAND_H - V3_NECK) / 2.0
            cutter = extrude(ring_face(a, b, din=1.0, dout=1.0), amount=h)
            band -= Pos(0, 0, -top) * cutter
            band -= Pos(0, 0, top - h) * cutter

    for lo, hi in plates:
        # The keystone's run crosses the MIDLINE: pod_bias bolts at
        # theta = 0 in v4, and the old inset left 5 mm of solid band
        # exactly there. lo == 0 only ever means the keystone.
        s0 = lo + V3_SLOT_INSET if lo > 0 else 0.0
        s1 = hi - V3_SLOT_INSET
        if s1 - s0 < V3_SLOT_W:
            continue
        t1 = theta_at_arc(s1, 0.0, +1.0)
        t0 = theta_at_arc(s0, 0.0, +1.0) if s0 > 0 else 0.0
        for sgn in (+1, -1):
            a, b = sorted((sgn * t0, sgn * t1))
            if abs(b - a) < 1e-6:
                continue
            # ONE rail on the centreline, and the nut lane over it. The
            # lane is a channel, not a counterbore per station: the square
            # nut has to be able to SLIDE along it, because that - not a
            # slot in the arm - is where the fore-and-aft adjustment lives
            # now. It opens on the skin face and the silicone strip bridges
            # it, so a nut still travels with the strip glued on.
            band -= Pos(0, 0, -V3_SLOT_W / 2.0) * extrude(
                ring_face(a, b, din=1.0, dout=1.0), amount=V3_SLOT_W)
            band -= Pos(0, 0, -NUT_LANE / 2.0) * extrude(
                ring_face(a, b, din=1.0, dout=-(BAND_T - NUT_T)), amount=NUT_LANE)

    # NO strap slots on this band, unlike v1. Two reasons, and the second one
    # is why the first is not worth working around:
    #
    #   * They collide. The rail slot has to reach the last pad position, and
    #     a ladder-lock pair needs ~26 mm of tail beyond it. On a band that
    #     stops 4 mm past the last pad there is nowhere for them, and putting
    #     them there anyway cuts the strip BETWEEN the two rail slots free -
    #     two loose 0.12 cm3 offcuts, which is how this was found.
    #   * v3 does not want them. The elastic and the yoke leg share one END
    #     FITTING on one bolt pair, which is both tidier and shorter than a
    #     strap-slot tail. That fitting is NOT modelled yet - it is the one
    #     piece of v3 still missing, and on the long band it has to share
    #     space with arm_mastoid, which is not yet resolved.
    # --- crown strap lug, integral to the keystone -------------------------
    # The v3 yoke_bracket had no home: its only window clear of both arm_rim
    # and arm_mastoid across the head range landed in an ARCH, where there is
    # neither slot nor full height. A lug grown out of the keystone has no
    # window to find, and theta = 0 is also the best place for it - the crown
    # strap's pull lands straight down the band's own centreline, and right
    # on top of pod_bias, so the strap presses the bias contact in.
    if CROWN_LUG:
        lug_t = theta_at_arc(LUG_ARC / 2.0, 0.0, +1.0)
        lug_h = LUG_RISE + LUG_SLOT_H / 2.0 + LUG_BAR
        # Swept too, and 0.4 mm thinner than the band on purpose. Same thickness
        # would make the lug's side faces exactly coincident with the band's over
        # the 3 mm they overlap, and a union across tangent faces is the one
        # thing the solid kernel objects to here - the arches are cut rather than
        # joined for the same reason. Inset, the union is clean and the 0.2 mm
        # step either side reads as a deliberate shoulder.
        lug_drop = 3.0
        band += swept_bar(-lug_t, lug_t, lug_h + lug_drop, BAND_T - 0.4, ARRIS_R,
                          z_centre=top + lug_h / 2.0 - lug_drop / 2.0)
        # Curved slot, not a straight box. The radius of curvature at theta = 0
        # is a^2/b = 61 mm, so a 20.5 mm chord sags 0.9 mm - most of a 4 mm wall.
        slot_t = theta_at_arc(LUG_SLOT / 2.0, 0.0, +1.0)
        band -= Pos(0, 0, top + LUG_RISE - LUG_SLOT_H / 2.0) * extrude(
            ring_face(-slot_t, slot_t, din=1.0, dout=1.0), amount=LUG_SLOT_H)

    # --- the elastic anchor, one at each end -------------------------------
    # The band rises to END_BOSS_H over the last END_BOSS_ARC of each end,
    # because 20 mm webbing needs a 20.5 mm slot and the band is 17 mm tall.
    #
    # Unioned, and 0.4 mm thinner, for exactly the lug's reason: at the full
    # BAND_T the boss's side faces would be coincident with the band's over
    # the whole overlap. It is NOT cut from a taller blank either, which was
    # the other way to avoid that union - cutting the blank back to BAND_H
    # leaves the band's long arrises as sharp cut edges, and a 1.0 round-over
    # will not then take beside the 1.2 step fillets: the arris pass dropped
    # from every edge to 4 of 36 on one side and none on the other.
    boss_t = theta_at_arc(end_s - END_BOSS_ARC, 0.0, +1.0)
    for sgn in (+1, -1):
        a, b = sorted((sgn * boss_t, sgn * end_t))
        band += swept_bar(a, b, END_BOSS_H, BAND_T - 0.4, ARRIS_R, z_centre=END_BOSS_Z)

    # --- the elastic, one slot through each end anchor ---------------------
    # Centred in the boss, so WALL_MIN of material either side along the arc
    # and WALL_MIN above and below. The strap runs rearward off the band's
    # end, so the slot's long axis is vertical, across the webbing's width.
    smid = end_s - END_BOSS_ARC / 2.0
    e0 = theta_at_arc(smid - V3_END_SLOT_H / 2.0, 0.0, +1.0)
    e1 = theta_at_arc(smid + V3_END_SLOT_H / 2.0, 0.0, +1.0)
    for sgn in (+1, -1):
        a, b = sorted((sgn * e0, sgn * e1))
        band -= Pos(0, 0, END_BOSS_Z - V3_END_SLOT / 2.0) * extrude(
            ring_face(a, b, din=1.0, dout=1.0), amount=V3_END_SLOT)

    # Radius every step in the band. Two kinds, both square internal corners
    # in a part loaded in bending, which is where a crack starts:
    #   * the lug meeting the band's top edge, which takes the crown strap's
    #     entire pull;
    #   * each plate dropping into an arch, which has been a noted loose end
    #     since v3 and is now two steps per end rather than one, because the
    #     arch is centred.
    band, n_top, r_top = soften(band, _radial_edge_at(top), SOFTEN_R)
    # The lug and the two anchors are BAND_T - 0.4 thick, so their steps are
    # 3.6 mm edges and the pass above misses them.
    band, n_in, r_in = soften(
        band, _radial_edge_at(top, length=BAND_T - 0.4), SOFTEN_R)
    nk = V3_NECK / 2.0
    band, n_up, r_up = soften(band, _radial_edge_at(+nk, signed=True), SOFTEN_R)
    band, n_dn, r_dn = soften(band, _radial_edge_at(-nk, signed=True), SOFTEN_R)
    n_arch = (n_up if n_up > 0 else 0) + (n_dn if n_dn > 0 else 0)
    r_arch = max(r_up, r_dn)
    if n_arch == 0:
        n_arch = -1

    # ... and only now the long arrises. This pass has to come LAST: it
    # shortens the radial edges at every step, so _radial_edge_at would stop
    # recognising them by length if the order were reversed.
    # Split by sign for the same reason the arch steps are: the two halves
    # modify the same faces and OCC refuses the pair although each is fine.
    band, n_au, r_au = soften(band, _arris_at(+1), ARRIS_R)
    band, n_ad, r_ad = soften(band, _arris_at(-1), ARRIS_R)
    SOFTENED.append(("  arrises", (n_au, r_au), (n_ad, r_ad)))

    # Locating lips for the silicone strip, a channel exactly SIL_W wide.
    #
    # LAST, after every fillet pass, and that is not tidiness: _arris_at
    # picks any long edge with |z| > 4.5, so a lip added earlier would have
    # its own edges rounded at r1.0 and an 0.8 mm lip would simply vanish.
    #
    # INTERRUPTED, and that is not tidiness either. Hoop stiffness goes as
    # h.t^3 and these sit at the full band thickness, so a continuous pair
    # of rails costs 7 % - as much as the 16 -> 17 change did. At 6 on,
    # 4 off it is 4 %, the strip is just as located, and you can see its
    # edge between the segments while the glue goes off. See README.md,
    # "Guiding the strip".
    #
    # Plates only. An arch is 10 mm tall and a 14.7 strip does not fit it.
    lip_t = SIL_LIP + BAND_T / 2.0          # out to the band's centreline
    for lo, hi in plates:
        s = lo + SIL_LUG_END
        while s + SIL_LUG <= hi - SIL_LUG_END:
            u0 = theta_at_arc(s, 0.0, +1.0)
            u1 = theta_at_arc(s + SIL_LUG, 0.0, +1.0)
            for sgn in (+1, -1):
                a, b = sorted((sgn * u0, sgn * u1))
                if abs(b - a) < 1e-6:
                    continue
                for zs in (+1, -1):
                    band += swept_bar(
                        a, b, SIL_LIP_H, lip_t, 0.2,
                        z_centre=zs * (SIL_W / 2.0 + SIL_LIP_H / 2.0),
                        r_shift=(BAND_T - lip_t) / 2.0 + SIL_LIP)
            s += SIL_LUG + SIL_LUG_GAP

    return band, plates, end_s


def build_end_fitting():
    """The band's end: the elastic on a tail, one bolt. That is all it is now.

    OPTIONAL as of the integral anchor - the band carries its own elastic
    slot at each end and does not need this part. Kept because it is still
    the only way to move the anchor rearward of the band, which a head at
    the top of the range may want. Nothing in the build requires it.

    Local frame is the cable clip's: +x along the band, +y up with the band's
    centreline at 0, extruded in +z which is OUTWARD. The tail runs toward
    -x, which is REARWARD on the right-hand side - mirror it for the left,
    where the same band transform makes +x the rear.

    v4 deleted its yoke riser. v3 carried one as the fallback anchor for the
    crown strap, because the yoke_bracket had no window to bolt to; the
    keystone lug plus the sliding Y connector replace both, and the crown
    strap no longer touches this part.

    It is TALLER than the band, 28.5 against 17, and that is not a mistake:
    20 mm webbing needs a 20.5 mm slot, which no longer fits inside a 17 mm
    band. It overhangs 5.75 mm either way at the band's end, where there is
    nothing to foul.

    Flat, and printed flat. The 20.5 mm of band it covers would gap 0.4 mm at
    a 110 mm radius if the band were rigid, but flattening that chord is
    in-plane bending, the direction the band is deliberately limp in.
    """
    to_end = V3_EDGE + V3_SLOT_INSET          # bolt to the band's end
    tail_hw = V3_END_SLOT / 2.0 + 4.0         # 4 mm of material past the slot
    tail_x = -(to_end + V3_END_TAIL)

    part = extrude(face_from([
        (V3_END_FWD, -tail_hw),
        (V3_END_FWD, tail_hw),
        (tail_x, tail_hw),
        (tail_x, -tail_hw),
    ]), amount=V3_END_T)

    # elastic: webbing runs rearward, so its slot stands ACROSS the tail
    part -= Pos(tail_x + V3_END_TAIL / 2.5, 0, -1) * Box(
        V3_END_SLOT_H, V3_END_SLOT, V3_END_T + 4,
        align=(Align.CENTER, Align.CENTER, Align.MIN))

    part -= Pos(0, 0, -1) * Cylinder(
        HOLE_D / 2, V3_END_T + 4, align=(Align.CENTER, Align.CENTER, Align.MIN))
    part -= Pos(0, 0, V3_END_T - CSK_T) * Cone(
        HOLE_D / 2, CSK_D / 2, CSK_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return part


def build_arm(spec, material=REF_MATERIAL):
    """A flat planar arm, built in the XY plane, extruded up in +Z.

    +Z is the OUTWARD face. The skin side stays flat at Z=0, so the part
    prints straight onto the bed with no support.

    `material` only moves the spring root and the tie hole - the outline,
    the snap position and the clamp holes are identical in every filament.
    """
    pts, halfw = spec["pts"], spec["halfw"]
    tip = pts[-1]
    sched, _spring_s, strain_s = spring_plan(spec, material)
    land_r = land_radius(spec)

    # base plate: the whole ribbon at SPRING_T, plus the slotted snap land
    arm = extrude(face_from(ribbon(pts, halfw)), amount=SPRING_T)
    for f in stadium(spec, land_r, material):
        arm += extrude(f, amount=SPRING_T)

    # Widen the spring to SPRING_W and split it into two rails. The outer
    # edge ramps out from the rib so the slot opens from nothing instead of
    # starting as a notch, and shoulders down to the land radius so the
    # electrode still bears on solid plastic.
    spring_s = sched[-1][1]
    land_s = (cumulative_s(pts)[-1] - slot_travel(spec, material) / 2.0
              - land_r)
    rows = fork_profile(pts, halfw, sched[-1][0], spring_s, land_s)
    if rows:
        fpts = [r[0] for r in rows]
        arm += extrude(face_from(ribbon(fpts, [r[1] for r in rows])),
                       amount=SPRING_T)
        # Round ends, not tapered ones: a taper to zero is two coincident
        # points at the ribbon's end, and even floored to a sliver it is a
        # face too thin for OCC to triangulate - which silently drops it
        # and leaves a hole in the exported mesh.
        slot_hw = [r[2] for r in rows]
        live = [i for i, v in enumerate(slot_hw) if v >= SLOT_END_R]
        if len(live) >= 2:
            i0, i1 = live[0], live[-1]
            spts = [rows[i][0] for i in range(i0, i1 + 1)]
            shw = [max(slot_hw[i], SLOT_END_R) for i in range(i0, i1 + 1)]
            cut = extrude(face_from(ribbon(spts, shw)), amount=PAD_T + 4)
            for end in (spts[0], spts[-1]):
                cut += extrude(Pos(end[0], end[1], 0) * Circle(SLOT_END_R),
                               amount=PAD_T + 4)
            arm -= Pos(0, 0, -1) * cut
    else:
        print("  %s/%s: spring too short to fork, left solid"
              % (spec.get("_name", "arm"), material))

    # The pivot pad is a DISC, centred on the single bolt. With one bolt the
    # arm rotates, and a rectangular pad's top corner at (-8, 8) swings 2 mm
    # ABOVE the band's edge at only 20 deg of rotation, which is exactly the
    # catching the user hit. A disc of BAND_H/2 sweeps nothing new at any
    # angle, and it is the reason the ribbon now starts AT the bolt rather
    # than 13 mm above it.
    arm += Cylinder(PIVOT_R, PAD_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
    if not spec.get("fixed"):  # a fixed station is clamped on the bare pad
        boss = Cylinder(PIVOT_R - 1.5, PIVOT_BOSS_T,
                        align=(Align.CENTER, Align.CENTER, Align.MIN))
        try:
            boss = fillet(boss.edges().sort_by(Axis.Z)[-1], radius=PIVOT_FILLET)
        except Exception:
            pass  # a chamfered boss is nice, not load-bearing
        arm += boss

    # thickness schedule: pads, bend zones and rigid ribs
    for s0, s1, thick, inset in sched:
        if thick <= SPRING_T:
            continue
        cp, cw = slice_centreline(pts, halfw, s0 - 0.2, s1 + 0.2, inset)
        if len(cp) >= 2:
            arm += extrude(face_from(ribbon(cp, cw)), amount=thick)

    # No boss at the tip. The land stays at LAND_T so the stud keeps as much
    # of its 3.5 mm as possible for the snap to latch onto.
    if LAND_T > SPRING_T:
        for f in stadium(spec, land_r, material):
            arm += extrude(f, amount=LAND_T)
    elif LAND_T < SPRING_T:  # the springs are thicker than the land: take the land back to its tested LAND_T
        for f in stadium(spec, land_r, material):
            arm -= Pos(0, 0, LAND_T) * extrude(f, amount=SPRING_T)

    # snap stud clearance: a slot, so the electrode slides and the snap locks
    for f in stadium(spec, SNAP_HOLE_D / 2.0, material):
        arm -= Pos(0, 0, -1) * extrude(f, amount=LAND_T + 4)

    # ONE pivot hole, countersunk from the OUTWARD face. No slot: the
    # fore-and-aft travel moved to the band's nut lane, which gives the whole
    # plate run instead of CLAMP_SLOT's 8 mm, and the angle is now free
    # rather than fixed by a second bolt.
    arm -= Pos(0, 0, -1) * Cylinder(
        HOLE_D / 2, PIVOT_BOSS_T + 4, align=(Align.CENTER, Align.CENTER, Align.MIN))
    if not spec.get("fixed"):
        arm -= Pos(0, 0, PIVOT_BOSS_T - CSK_T) * Cone(
            HOLE_D / 2, CSK_D / 2, CSK_T, align=(Align.CENTER, Align.CENTER, Align.MIN))

    # --- lead-through, at the spring root ---------------------------------
    # The old cable-tie hole was on the OUTBOARD rib and went because it
    # landed in the wrong place for either lead set; RIB_MIN dropped 6 -> 3
    # with it, so that rib is now 3 mm long and a hole with STRAIN_MARGIN
    # all round needs WIRE_LOOP_D + 2.4 = 4.9. It will never fit there again.
    #
    # This one is on the INBOARD rigid plate instead, as close to the bend
    # zone as the margin allows. That is rigid material either way, so the
    # spring pays nothing for it - which is the whole point: anything on the
    # 0.8 mm spring itself stiffens it hard, and a lead left free to flex
    # generates microvolts. See README.md and design-decisions.md section 8.
    cs = cumulative_s(pts)
    loop_s = sched[0][1] - WIRE_LOOP_D / 2.0 - STRAIN_MARGIN
    loop_s = max(loop_s, PIVOT_R + WIRE_LOOP_D / 2.0 + STRAIN_MARGIN)
    if loop_s < cs[-1]:
        (lx, ly), lw = sample_at(pts, halfw, cs, loop_s)
        if lw >= WIRE_LOOP_D / 2.0 + STRAIN_MARGIN:
            arm -= Pos(lx, ly, -1) * Cylinder(
                WIRE_LOOP_D / 2.0, PAD_T + 4,
                align=(Align.CENTER, Align.CENTER, Align.MIN))
        else:
            print("  WARN %s: no room for the lead-through at s=%.1f"
                  " (half width %.1f, needs %.1f)"
                  % (spec.get("_name", "arm"), loop_s, lw,
                     WIRE_LOOP_D / 2.0 + STRAIN_MARGIN))


    # Soften the plan outline. The arm is free to rotate now, so every corner
    # in plan is an edge that can catch on the band or on hair. Cylinder and
    # cone seams are also vertical, so the pivot's own radius is excluded -
    # the boss there is filleted on its top edge instead.
    def _plan_corner(e):
        try:
            bb = e.bounding_box()
            if bb.size.X > 0.02 or bb.size.Y > 0.02:
                return False
            c = bb.center()
            if math.hypot(c.X, c.Y) < PIVOT_R + 1.0:
                return False
            return 0.4 < e.length < PAD_T + 0.3
        except Exception:
            return False

    # Two passes, by edge length, because edge length here IS the local
    # plate thickness. A 0.5 mm radius on a 0.8 mm spring edge is a full
    # round-over from both sides at once and OCC refuses the whole set for
    # it - which is how pod_forehead and arm_rim came out with no fillets at
    # all while the other two were partly softened.
    arm, n_a, r_a = soften(arm, lambda e: _plan_corner(e) and e.length > 2.0, 0.8)
    arm, n_b, r_b = soften(arm, lambda e: _plan_corner(e) and e.length <= 2.0, 0.3)
    SOFTENED.append((spec.get("_name", "arm"), (n_a, r_a), (n_b, r_b)))
    if ARM_SEW_HOLES:
        arm = sew_holes(arm, spec, material)  # after soften, so the fillets are untouched
    return arm


def _centre_normal(pts, cs, s):
    """Unit normal (left of travel) of the centreline segment that holds arc length s."""
    i = max(0, min(len(cs) - 2, next((k for k in range(len(cs) - 1) if s <= cs[k + 1]),
                                     len(cs) - 2)))
    tx, ty = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
    m = math.hypot(tx, ty)
    return -ty / m, tx / m


def sew_hole_plan(spec, material=REF_MATERIAL):
    """Candidate sewing-hole centres (x, y, where) on an arm, in its flat build frame.

    The clamp plate's pair sits on the lash hole's own line (s = 10.8); the rib gets a pair per
    station, ARM_SEW_PITCH apart and centred, only where the rib is long enough to keep
    ARM_SEW_EDGE to the bend zone and to the spring root. docs/next-pass.md, 2026-12-01.
    """
    pts, halfw = spec["pts"], spec["halfw"]
    cs = cumulative_s(pts)
    sched, _spring_s, _strain_s = spring_plan(spec, material)
    keep = ARM_SEW_D / 2.0 + ARM_SEW_EDGE
    out = []
    loop_s = sched[0][1] - WIRE_LOOP_D / 2.0 - STRAIN_MARGIN  # the lash hole, as build_arm puts it
    loop_s = max(loop_s, PIVOT_R + WIRE_LOOP_D / 2.0 + STRAIN_MARGIN)
    (x, y), _w = sample_at(pts, halfw, cs, loop_s)
    nx, ny = _centre_normal(pts, cs, loop_s)
    out += [(x + nx * v, y + ny * v, "plate") for v in (ARM_SEW_PAD_V, -ARM_SEW_PAD_V)]
    # every rigid rib, not only the last: arm_infraorbital's wrap has two, and the first carries its lead for 90 mm
    # (docs/under-eye-arms.md, "The wrap"). Every other arm has one rib, so nothing else changes.
    for r0, r1, _t, _i in [e for e in sched[1:] if abs(e[2] - PAD_T) < 1e-9]:
        out += _rib_sew(pts, halfw, cs, r0, r1, keep)
    return out


def _rib_sew(pts, halfw, cs, r0, r1, keep):
    """sew_hole_plan's pairs along one rib, r0..r1 in arc length."""
    out = []
    span = (r1 - keep) - (r0 + keep)
    if span >= 0.0:
        n = 1 + int(span // ARM_SEW_PITCH)
        for i in range(n):
            s = (r0 + r1) / 2.0 + (i - (n - 1) / 2.0) * ARM_SEW_PITCH
            (x, y), w = sample_at(pts, halfw, cs, s)
            nx, ny = _centre_normal(pts, cs, s)
            d = w - RIB_INSET - keep - 0.3  # the rib's outline is straight between vertices
            if d >= ARM_SEW_D / 2.0 + ARM_SEW_EDGE / 2.0:
                out += [(x + nx * d, y + ny * d, "rib"), (x - nx * d, y - ny * d, "rib")]
            else:
                out.append((x, y, "rib"))
    return out


SEW_REPORT = []  # per arm and material: (name, material, kept [(x, y, where)], skipped)


def sew_holes(arm, spec, material=REF_MATERIAL):
    """Cut the sewing holes into a finished arm.

    A candidate is cut only where a disc of ARM_SEW_D / 2 + ARM_SEW_EDGE is solid plastic through
    the full PAD_T, which keeps every hole out of the springs, the bend zones and the land.
    """
    if not arm.is_valid:
        arm = arm.fix()  # arm_rim _petg: main() repairs it the same way when the holes are off
    keep_r = ARM_SEW_D / 2.0 + ARM_SEW_EDGE
    kept, skipped, cut = [], [], None
    for x, y, where in sew_hole_plan(spec, material):
        ring = Pos(x, y, 0.05) * Cylinder(keep_r, PAD_T - 0.1,
                                          align=(Align.CENTER, Align.CENTER, Align.MIN))
        if abs((arm & ring).volume - ring.volume) > 1e-4 * ring.volume:
            skipped.append((x, y, where))
            continue
        hole = Pos(x, y, -1.0) * Cylinder(ARM_SEW_D / 2.0, PAD_T + 2.0,
                                          align=(Align.CENTER, Align.CENTER, Align.MIN))
        cut = hole if cut is None else cut + hole
        kept.append((x, y, where))
    if cut is not None:
        arm = arm - cut
    SEW_REPORT.append((spec.get("_name", "arm"), material, kept, skipped))
    return arm


def place_on_band(arm, spec, side=+1):
    """Put a flat arm onto the band's outer face, for the assembly preview.

    The arm hangs straight down. +u is down, +v is the horizontal direction
    n_hat x (-z_hat), which on the right of the head points forward at the
    temple and toward the midline at the forehead - which is what the two
    arm families need. The bend zones are NOT applied here: the preview
    shows the parts as printed, standing off the face by `bend_hint`.
    """
    th = spec["theta"] * side
    px, py = ellipse_point(th)
    nx, ny = ellipse_normal(th)
    n3 = Vector(nx, ny, 0)
    pl = Plane(
        origin=Vector(px + nx * BAND_T, py + ny * BAND_T, BAND_Z),
        z_dir=n3,
        x_dir=Vector(0, 0, -1),
    )
    return pl * arm


def build_pad_cap(thick=PAD_CAP_T):
    """A cap over one station's bolt. Wood or brass: six at PAD_CAP_T, and
    one at PAD_CAP_CENTRE_T for the fixed centre station, which has no boss.

    It bonds to the boss's FLAT TOP and overhangs it, rather than seating on
    the 1.5 mm ledge around the pad - a 1.5 mm rim is short grain and would
    chip off. README.md, "Dressing the band", has the rest.

    A disc for the same reason the pad under it is one: the arm rotates to
    aim its pod, and a concentric disc sweeps nothing new at any angle.

    Clamped, not glued: an M3 countersunk goes through it, so the arm can
    be re-aimed from outside and the cap still turns with it.
    """
    cap = Cylinder(PAD_CAP_D / 2.0, thick,
                   align=(Align.CENTER, Align.CENTER, Align.MIN))
    try:
        cap = fillet(cap.edges().sort_by(Axis.Z)[-1], radius=PAD_CAP_R)
    except Exception:
        pass  # a sharp rim is worse, not fatal
    cap -= Pos(0, 0, -1.0) * Cylinder(
        WOOD_BOLT_D / 2.0, thick + 2.0,
        align=(Align.CENTER, Align.CENTER, Align.MIN))
    cap -= Pos(0, 0, thick) * csk_cutter(WOOD_BOLT_D / 2.0)
    return cap


def csk_cutter(r_hole):
    """A 90 deg countersink, WOOD_CSK_D wide at local z = 0, apex down -Z."""
    r_top = WOOD_CSK_D / 2.0
    depth = r_top - r_hole
    return Pos(0, 0, -depth) * Cone(
        r_hole, r_top + 1.0, depth + 1.0,
        align=(Align.CENTER, Align.CENTER, Align.MIN))


def wood_covers(keep_mastoid=True, with_ends=False):
    """One entry per wooden cover: (t0, t1, [arm thetas], name, mirrored).

    The keystone cover crosses the midline and is a single symmetric part;
    every other plate is a mirrored pair, so only the +theta one is built.

    with_ends adds a sixth item, (lo, hi): True where that end is an arch
    end, False where it is the elastic anchor (hi == anchor_lo). Off by
    default, because the master's software/utilities/cap_shapes.py and the checks in
    docs/next-pass/ unpack five.
    """
    plates, end_s = v3_plan(keep_mastoid)
    # The elastic anchor stands 28.5 mm tall and the last plate runs under
    # it, so the cover has to stop where the anchor starts or its channel
    # fouls. Costs the mastoid cover 4 mm.
    anchor_lo = end_s - END_BOSS_ARC
    arm_s = sorted(arc_length(0.0, spec["theta"]) for spec in ARMS.values())
    out = []
    for i, (lo, hi) in enumerate(plates):
        at_anchor = hi >= anchor_lo
        hi = min(hi, anchor_lo)
        here = [s for s in arm_s if lo - 0.01 <= s <= hi + 0.01]
        t_hi = theta_at_arc(hi, 0.0, +1.0)
        ts = [theta_at_arc(s, 0.0, +1.0) for s in here]
        ends = ((True, not at_anchor),) if with_ends else ()
        if i == 0:
            # lo is 0: the keystone is pulled out to the midline, so its
            # cover is one piece spanning both halves. An arm at theta 0
            # appears once, not twice.
            out.append((-t_hi, t_hi, ts, "keystone", False) + ends)
        else:
            out.append((theta_at_arc(lo, 0.0, +1.0), t_hi, ts,
                        "plate%d" % i, True) + ends)
    return out


def _cover_arch_ends(t0, t1):
    """(lo, hi) arch ends of a cover given only its thetas: hi is the elastic
    anchor if t1 is where either band's anchor starts."""
    anchors = []
    for keep in (True, False):
        _p, end_s = v3_plan(keep)
        anchors.append(theta_at_arc(end_s - END_BOSS_ARC, 0.0, +1.0))
    return (True, not any(abs(t1 - a) < 1e-6 for a in anchors))


def cover_axes(t0, t1):
    """A cover's milling frame in plan, as two unit vectors (e, d).

    d is machine Z for the outer setup: the outward normal of the chord
    across the roof's face, ends t0 to t1. e runs along that chord. Every
    hole, notch wall and rebate wall is cut parallel to d, so that the
    cover is a two-sided job with nothing undercut.
    """
    off = BAND_T + WOOD_T
    (x0, y0), (x1, y1) = (_at(t, off) for t in (t0, t1))
    ln = math.hypot(x1 - x0, y1 - y0)
    e = ((x1 - x0) / ln, (y1 - y0) / ln)
    d = (e[1], -e[0])
    m = ellipse_normal((t0 + t1) / 2.0)
    if d[0] * m[0] + d[1] * m[1] < 0:
        d = (-d[0], -d[1])
    return e, d


def _at(theta, w):
    """Plan point w out from the skin line, along the normal at theta."""
    px, py = ellipse_point(theta)
    nx, ny = ellipse_normal(theta)
    return (px + nx * w, py + ny * w)


def _radial_w(p, t_guess):
    """How far a plan point lies out from the skin line, along the normal."""
    def g(t):
        ex, ey = ellipse_point(t)
        tx, ty = ellipse_tangent(t)
        return (p[0] - ex) * tx + (p[1] - ey) * ty
    a, b = t_guess - 15.0, t_guess + 15.0
    for _ in range(60):
        m = (a + b) / 2.0
        if (g(a) > 0) == (g(m) > 0):
            a = m
        else:
            b = m
    ex, ey = ellipse_point(a)
    nx, ny = ellipse_normal(a)
    return (p[0] - ex) * nx + (p[1] - ey) * ny


def _slab(e, x0, x1, z0, z1):
    """Everything between two walls parallel to the milling axis."""
    xm = (x0 + x1) / 2.0
    pl = Plane(origin=Vector(e[0] * xm, e[1] * xm, (z0 + z1) / 2.0),
               x_dir=Vector(e[0], e[1], 0), z_dir=Vector(0, 0, 1))
    return pl * Box(x1 - x0, 600.0, z1 - z0)


def _layer(theta, w0, w1, z0, z1):
    """Everything between two planes parallel to the band's tangent at theta."""
    px, py = ellipse_point(theta)
    nx, ny = ellipse_normal(theta)
    tx, ty = ellipse_tangent(theta)
    wm = (w0 + w1) / 2.0
    pl = Plane(origin=Vector(px + nx * wm, py + ny * wm, (z0 + z1) / 2.0),
               x_dir=Vector(tx, ty, 0), z_dir=Vector(0, 0, 1))
    return pl * Box(600.0, w1 - w0, z1 - z0)


def _ring(t0, t1, w0, w1, z0, z1):
    """Everything between two offsets of the skin line, w0 to w1 out."""
    return Pos(0, 0, z0) * extrude(
        ring_face(t0, t1, din=-w0, dout=w1 - BAND_T), amount=z1 - z0)


def _arm_theta(ta):
    """The ARMS theta an arc-derived cover theta stands for: the round trip
    through theta_at_arc is 0.05 deg off, enough to graze a flat boss."""
    th = min((sp["theta"] for sp in ARMS.values()), key=lambda t: abs(t - abs(ta)))
    return math.copysign(th, ta) if abs(th - abs(ta)) < 0.5 else ta


def _floor_w(ta):
    """Skin line to a cover notch's floor at arm theta ta: the boss top, or
    the bare pad at a fixed station (CENTRE_FIXED)."""
    fixed = any(sp.get("fixed") and abs(sp["theta"] - abs(ta)) < 1e-6
                for sp in ARMS.values())
    return BAND_T + (CENTRE_PAD_T if fixed else PIVOT_BOSS_T)


COVER_REPORT = []  # per bolt: (cover, theta, lean deg, hole d, wood under the cone)


def build_wood_cover(t0, t1, arm_ts, name="", arch_ends=None):
    """One cover, in the shape WOOD_SHAPE names.

    arch_ends is (lo, hi), True at an arch end and False at the elastic
    anchor; wood_covers(..., with_ends=True) gives it. Left out, it is
    worked out from t1 (_cover_arch_ends), so older callers still work.
    """
    if WOOD_SHAPE == "":
        return _wood_cover_plain(t0, t1, arm_ts, name)
    if WOOD_SHAPE in ("E", "A"):
        ends = arch_ends if arch_ends is not None else _cover_arch_ends(t0, t1)
        return _wood_cover_E(t0, t1, arm_ts, name, ends)
    raise ValueError("WOOD_SHAPE %r: only '', 'E' and 'A' are built" % WOOD_SHAPE)


# ---------------------------------------------------------------------------
# Cover E, "crown points". Every number, and why each choice was made:
# docs/next-pass.md, "Built 2026-11-29: band covers E".
# ---------------------------------------------------------------------------
_CREST_BASE_DROP = 2.0  # the crest's triangle stands on a base this far under the top


def _cover_tb():
    """The cover's top and bottom, band z."""
    inner_h = BAND_H + 2 * WOOD_GAP
    return inner_h / 2.0 + WOOD_FLANGE_T, -inner_h / 2.0


def _arc_mid(c, r, a0, a1):
    am = (a0 + a1) / 2.0
    return (c[0] + r * math.cos(am), c[1] + r * math.sin(am))


def _crest_left(ub, top):
    """The left half of the crest over a bolt at u = ub, from the top line up
    to the tip: (segments, tip centre, tip tangent point). The crest is the
    design's: a triangle (apex WOOD_CREST[0] over the top, half width
    WOOD_CREST[1] on a base _CREST_BASE_DROP under it) rounded by the tip
    radius at all three corners, joined to the top, then rounded by the
    valley radius where it meets it."""
    H, B, RT, RV = WOOD_CREST
    k = _CREST_BASE_DROP
    L = math.hypot(B, H + k)
    fu, fz = B / L, (H + k) / L
    phi = math.atan2(H + k, B)
    q = (ub - B, top - k)
    cb = (q[0] + math.cos(phi / 2) * RT / math.sin(phi / 2),
          q[1] + math.sin(phi / 2) * RT / math.sin(phi / 2))
    tb = (q[0] + fu * RT / math.tan(phi / 2), q[1] + fz * RT / math.tan(phi / 2))
    alpha = math.atan2(B, H + k)
    ct = (ub, top + H - RT / math.sin(alpha))
    tt = (ub - fu * RT / math.tan(alpha), top + H - fz * RT / math.tan(alpha))
    cv = (cb[0] - math.sqrt((RV + RT) ** 2 - (top + RV - cb[1]) ** 2), top + RV)
    f = RT / (RV + RT)
    kk = (cb[0] + (cv[0] - cb[0]) * f, cb[1] + (cv[1] - cb[1]) * f)
    a_k = math.atan2(kk[1] - cb[1], kk[0] - cb[0])
    a_t = math.atan2(tb[1] - cb[1], tb[0] - cb[0])
    if a_k < a_t:
        raise ValueError("WOOD_CREST: the valley would meet the flank, not the base round")
    segs = [("arc", (cv[0], top),
             _arc_mid(cv, RV, -math.pi / 2, math.atan2(kk[1] - cv[1], kk[0] - cv[0])),
             kk, "valley"),
            ("arc", kk, _arc_mid(cb, RT, a_k, a_t), tb, "crest"),
            ("line", tb, tt, "crest")]
    return segs, ct, tt


def _cover_outline(u_lo, u_hi, bolts_u, arch_ends, r_bot, open_end):
    """Outline E in (u, z), counter-clockwise seen from outside the head:
    ("line", p0, p1, kind) or ("arc", p0, mid, p1, kind). Along the bottom,
    up the hi end, along the top with a crest per bolt, down the lo end. An
    end that is not an arch end is a square "cap" that the sweep's radial end
    face cuts off. r_bot is the bottom corner radius at (lo, hi); open_end
    (0 lo, 1 hi or None) is the arch end the kerf runs out of."""
    top, bot = _cover_tb()
    rt = WOOD_END_R[0]
    c45 = math.cos(math.pi / 4)
    corner = ("corner_open", "corner_bot")
    endk = ("end_open", "end")
    u0 = u_lo + (r_bot[0] if arch_ends[0] else 0.0)
    u1 = u_hi - (r_bot[1] if arch_ends[1] else 0.0)
    segs = [("line", (u0, bot), (u1, bot), "bottom")]
    if arch_ends[1]:
        rb = r_bot[1]
        c = (u_hi - rb, bot + rb)
        segs.append(("arc", (u1, bot), (c[0] + rb * c45, c[1] - rb * c45), (u_hi, bot + rb),
                     corner[open_end != 1]))
        segs.append(("line", (u_hi, bot + rb), (u_hi, top - rt), endk[open_end != 1]))
        c = (u_hi - rt, top - rt)
        segs.append(("arc", (u_hi, top - rt), (c[0] + rt * c45, c[1] + rt * c45), (u_hi - rt, top),
                     "corner_top"))
        cur = u_hi - rt
    else:
        segs.append(("line", (u_hi, bot), (u_hi, top), "cap"))
        cur = u_hi
    for ub in sorted(bolts_u, reverse=True):
        left, ct, tt = _crest_left(ub, top)
        mir = lambda p, ub=ub: (2 * ub - p[0], p[1])
        right = [(s[0],) + tuple(mir(p) for p in s[1:-1]) + (s[-1],) for s in left]
        segs.append(("line", (cur, top), right[0][1], "top"))
        segs += right
        segs.append(("arc", mir(tt), (ub, ct[1] + WOOD_CREST[2]), tt, "crest"))
        for s in reversed(left):
            segs.append(("line", s[2], s[1], s[3]) if s[0] == "line"
                        else ("arc", s[3], s[2], s[1], s[4]))
        cur = left[0][1][0]
    if arch_ends[0]:
        rb = r_bot[0]
        segs.append(("line", (cur, top), (u_lo + rt, top), "top"))
        c = (u_lo + rt, top - rt)
        segs.append(("arc", (u_lo + rt, top), (c[0] - rt * c45, c[1] + rt * c45), (u_lo, top - rt),
                     "corner_top"))
        segs.append(("line", (u_lo, top - rt), (u_lo, bot + rb), endk[open_end != 0]))
        c = (u_lo + rb, bot + rb)
        segs.append(("arc", (u_lo, bot + rb), (c[0] - rb * c45, c[1] - rb * c45), (u0, bot),
                     corner[open_end != 0]))
    else:
        segs.append(("line", (cur, top), (u_lo, top), "top"))
        segs.append(("line", (u_lo, top), (u_lo, bot), "cap"))
    for a, b in zip(segs, segs[1:] + segs[:1]):
        if math.hypot(a[-2][0] - b[1][0], a[-2][1] - b[1][1]) > 1e-6:
            raise ValueError("cover outline does not close: %s / %s" % (a[-1], b[-1]))
    return segs


# ---------------------------------------------------------------------------
# Cover A, the hub covers' style: E's ends and corners, and a top that is one
# convex arc instead of crests. docs/next-pass.md, "Built 2026-12-01: band
# covers A, the hub covers' style"; the lift: "Built 2026-12-01: taller band
# covers".
# ---------------------------------------------------------------------------
def _arc_rise(a):
    """Cover A: how far the top's arc (R WOOD_ARC_R) stands over the top line
    when it is tangent to a top corner circle (R WOOD_END_R[0], on the top
    line less its radius) whose centre is a along u from the arc's peak."""
    k = WOOD_ARC_R - WOOD_END_R[0]
    if a >= k:
        raise ValueError("WOOD_ARC_R %.1f is too small for a cover this long" % WOOD_ARC_R)
    return k - math.sqrt(k * k - a * a)


def _arc_lifted(a, h, L=None):
    """Cover A with WOOD_ARC_LIFT: the arc that rises h over the top line,
    tangent to a top corner circle (R WOOD_END_R[0]) whose centre is a along u
    from the peak. At an elastic-anchor end L is instead the run from that
    centre to where the hollow (R WOOD_ARC_HOLLOW) lands on the top line; the
    landing stays put and the peak moves so the arc touches both. Returns
    (a, the arc's radius)."""
    rt, rh = WOOD_END_R[0], WOOD_ARC_HOLLOW
    if L is not None:
        a = (L - 2.0 * h * (rt + rh) / L) / 2.0
    if a <= h:
        raise ValueError("WOOD_ARC_LIFT: a %.1f rise is too tall for a cover this short" % h)
    return a, rt + (a * a + h * h) / (2.0 * h)


def _cover_outline_A(u_lo, u_hi, arch_ends, r_bot, open_end, u_anchor):
    """Outline A in (u, z), in _cover_outline's order and kinds. The top is one
    arc of R WOOD_ARC_R, raised by WOOD_ARC_LIFT (_arc_lifted), tangent to E's
    own top corner circles (R WOOD_END_R[0]). Between two arch ends it peaks
    midway. At an elastic-anchor end the arc comes down, through a hollow of
    R WOOD_ARC_HOLLOW, onto the top line, which runs level for
    WOOD_ARC_SHOULDER before u_anchor (the anchor
    face's u at the flange's inner face) and on into E's cap; the arc is laid
    out as if a corner stood mirrored at the shoulder's start. Returns
    (segments, the arc's peak z)."""
    top, bot = _cover_tb()
    rt, R, rh = WOOD_END_R[0], WOOD_ARC_R, WOOD_ARC_HOLLOW
    c45 = math.cos(math.pi / 4)
    corner = ("corner_open", "corner_bot")
    endk = ("end_open", "end")
    if not arch_ends[0]:
        raise ValueError("cover A: only the hi end may be the elastic anchor")
    cc = {0: (u_lo + rt, top - rt), 1: (u_hi - rt, top - rt)}
    if arch_ends[1]:
        up = (u_lo + u_hi) / 2.0
    else:
        up = (cc[0][0] + u_anchor - WOOD_ARC_SHOULDER) / 2.0
    zp = top + _arc_rise(up - cc[0][0])
    if WOOD_ARC_LIFT:
        L = None
        if not arch_ends[1]:  # where R WOOD_ARC_R's hollow lands, kept
            dz = top + rh - (zp - R)
            L = up + math.sqrt((R + rh) ** 2 - dz * dz) - cc[0][0]
        a, R = _arc_lifted(up - cc[0][0], zp - top + WOOD_ARC_LIFT, L)
        up, zp = cc[0][0] + a, zp + WOOD_ARC_LIFT
    cbig = (up, zp - R)

    def touch(i):
        """Where the top arc meets corner circle i, and the corner arc's mid."""
        c = cc[i]
        vx, vz = c[0] - cbig[0], c[1] - cbig[1]
        ln = math.hypot(vx, vz)
        vx, vz = vx / ln, vz / ln
        t = (c[0] + rt * vx, c[1] + rt * vz)
        a_end = 0.0 if i == 1 else math.pi
        return t, _arc_mid(c, rt, a_end, math.atan2(vz, vx))

    def big_mid(p, q):
        a0 = math.atan2(p[1] - cbig[1], p[0] - cbig[0])
        a1 = math.atan2(q[1] - cbig[1], q[0] - cbig[0])
        return _arc_mid(cbig, R, a0, a1)

    u0 = u_lo + r_bot[0]
    u1 = u_hi - (r_bot[1] if arch_ends[1] else 0.0)
    segs = [("line", (u0, bot), (u1, bot), "bottom")]
    if arch_ends[1]:
        rb = r_bot[1]
        c = (u_hi - rb, bot + rb)
        segs.append(("arc", (u1, bot), (c[0] + rb * c45, c[1] - rb * c45), (u_hi, bot + rb),
                     corner[open_end != 1]))
        segs.append(("line", (u_hi, bot + rb), (u_hi, top - rt), endk[open_end != 1]))
        t_hi, m = touch(1)
        segs.append(("arc", (u_hi, top - rt), m, t_hi, "corner_top"))
    else:
        # the hollow: centre on the top line plus rh, rolling on the arc
        dz = top + rh - cbig[1]
        uh = up + math.sqrt((R + rh) ** 2 - dz * dz)
        if uh > u_anchor - 1.0:
            raise ValueError("cover A: the hollow runs into the anchor end")
        ch = (uh, top + rh)
        vx, vz = ch[0] - cbig[0], ch[1] - cbig[1]
        ln = math.hypot(vx, vz)
        t_hi = (cbig[0] + R * vx / ln, cbig[1] + R * vz / ln)
        segs.append(("line", (u_hi, bot), (u_hi, top), "cap"))
        segs.append(("line", (u_hi, top), (uh, top), "top"))
        segs.append(("arc", (uh, top), _arc_mid(ch, rh, -math.pi / 2, math.atan2(t_hi[1] - ch[1], t_hi[0] - ch[0])),
                     t_hi, "hollow"))
    t_lo, m = touch(0)
    segs.append(("arc", t_hi, big_mid(t_hi, t_lo), t_lo, "top"))
    segs.append(("arc", t_lo, m, (u_lo, top - rt), "corner_top"))
    rb = r_bot[0]
    segs.append(("line", (u_lo, top - rt), (u_lo, bot + rb), endk[open_end != 0]))
    c = (u_lo + rb, bot + rb)
    segs.append(("arc", (u_lo, bot + rb), (c[0] - rb * c45, c[1] - rb * c45), (u0, bot),
                 corner[open_end != 0]))
    for p, q in zip(segs, segs[1:] + segs[:1]):
        if math.hypot(p[-2][0] - q[1][0], p[-2][1] - q[1][1]) > 1e-6:
            raise ValueError("cover outline does not close: %s / %s" % (p[-1], q[-1]))
    return segs, zp


def _seg_dist(p, s):
    """Distance from a (u, z) point to one outline segment."""
    if s[0] == "line":
        (ax, az), (bx, bz) = s[1], s[2]
        vx, vz = bx - ax, bz - az
        t = max(0.0, min(1.0, ((p[0] - ax) * vx + (p[1] - az) * vz) / (vx * vx + vz * vz)))
        return math.hypot(p[0] - ax - t * vx, p[1] - az - t * vz)
    (ax, az), (mx, mz), (bx, bz) = s[1], s[2], s[3]
    dd = 2 * (ax * (mz - bz) + mx * (bz - az) + bx * (az - mz))
    cx = ((ax ** 2 + az ** 2) * (mz - bz) + (mx ** 2 + mz ** 2) * (bz - az) + (bx ** 2 + bz ** 2) * (az - mz)) / dd
    cz = ((ax ** 2 + az ** 2) * (bx - mx) + (mx ** 2 + mz ** 2) * (ax - bx) + (bx ** 2 + bz ** 2) * (mx - ax)) / dd
    r = math.hypot(ax - cx, az - cz)
    ang = lambda x, z: math.atan2(z - cz, x - cx)
    a0, am, a1, ap = ang(ax, az), ang(mx, mz), ang(bx, bz), ang(*p)
    tw = 2 * math.pi
    span, mid, at = (a1 - a0) % tw, (am - a0) % tw, (ap - a0) % tw
    inside = at <= span if mid <= span else at >= span
    if inside:
        return abs(math.hypot(p[0] - cx, p[1] - cz) - r)
    return min(math.hypot(p[0] - ax, p[1] - az), math.hypot(p[0] - bx, p[1] - bz))


def _kerf_stop(segs, u_end, inward, zc, rk):
    """u of a stopped kerf's far point at one end: its round end (the T5's own
    radius rk, centre at height zc) keeps WOOD_KERF_STOP clear of the outline.
    The straight bottom edge is not counted; the kerf's lip is measured from it."""
    others = [s for s in segs if s[-1] != "bottom"]

    def clear(u):
        c = (u + inward * rk, zc)
        return min(_seg_dist(c, s) for s in others) - rk
    a, b = u_end, u_end + inward * 20.0
    for _ in range(60):
        m = (a + b) / 2.0
        if clear(m) < WOOD_KERF_STOP:
            a = m
        else:
            b = m
    return b


def _uz_prism(segs, e, d, reach=200.0):
    """A closed (u, z) outline as a prism along the milling axis d."""
    from build123d import Edge, Face, Wire
    P = lambda p: Vector(p[0] * e[0], p[0] * e[1], p[1])
    edges = [Edge.make_line(P(s[1]), P(s[2])) if s[0] == "line"
             else Edge.make_three_point_arc(P(s[1]), P(s[2]), P(s[3])) for s in segs]
    return extrude(Face(Wire(edges)), amount=reach, dir=Vector(d[0], d[1], 0), both=True)


def _roll(shape, segs, e, face_w, facing, law, t_mid):
    """Round the edges where the face facing (+1 outward, -1 inward) at
    face_w out from the skin line meets the outline's walls. law gives the
    radius by segment kind; a kind mapped to None runs linearly between its
    neighbours'. OCC takes a tangent-continuous chain as one contour, so the
    radius is set edge by edge on it. Returns (shape, n edges, largest r);
    n is -1 if OCC refused, and the shape is then unchanged."""
    from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
    from build123d import Shape
    picked = []
    nx, ny = ellipse_normal(t_mid)
    for f in shape.faces():
        p, nrm = f.position_at(0.5, 0.5), f.normal_at(0.5, 0.5)
        if abs(_radial_w((p.X, p.Y), t_mid) - face_w) > 0.02:
            continue
        if (nrm.X * nx + nrm.Y * ny) * facing < 0.5:
            continue
        for ed in f.edges():
            m = ed.position_at(0.5)
            q = (m.X * e[0] + m.Y * e[1], m.Z)
            s = min(segs, key=lambda s: _seg_dist(q, s))
            if _seg_dist(q, s) < 0.2 and s[-1] != "cap":
                picked.append((ed, s[-1]))
    if not picked:
        return shape, 0, 0.0
    try:
        mk = BRepFilletAPI_MakeFillet(shape.wrapped)
        for ed, _k in picked:
            if mk.Contour(ed.wrapped) == 0:
                mk.Add(1.0, ed.wrapped)
        n_set, r_max = 0, 0.0
        for ic in range(1, mk.NbContours() + 1):
            n = mk.NbEdges(ic)
            kinds = []
            for j in range(1, n + 1):
                ej = mk.Edge(ic, j)
                kinds.append(next((k for ed, k in picked if ed.wrapped.IsSame(ej)), None))
            if None in kinds:
                raise RuntimeError("the round ran onto an edge that is not on the outline")
            closed = mk.Closed(ic)
            for j, k in enumerate(kinds):
                r = law[k]
                if r is not None:
                    mk.SetRadius(r, ic, j + 1)
                else:
                    prv = kinds[j - 1] if (j > 0 or closed) else None
                    nxt = kinds[(j + 1) % n] if (j < n - 1 or closed) else None
                    r1 = law.get(prv) or WOOD_ROLL
                    r2 = law.get(nxt) or WOOD_ROLL
                    mk.SetRadius(r1, r2, ic, j + 1)
                    r = max(r1, r2)
                r_max = max(r_max, r)
                n_set += 1
        mk.Build()
        if not mk.IsDone():
            return shape, -1, 0.0
        out = Shape.cast(mk.Shape())
        if not out.is_valid:
            return shape, -1, 0.0
        return out, n_set, r_max
    except Exception:
        return shape, -1, 0.0


def _anchor_corners(t_end, side, r):
    """What rounds an elastic-anchor end's top and bottom corners, r, in the
    plane of its radial end face: a cutter along the band's normal there."""
    top, bot = _cover_tb()
    px, py = ellipse_point(t_end)
    nx, ny = ellipse_normal(t_end)
    tx, ty = ellipse_tangent(t_end)
    tx, ty = tx * side, ty * side
    out = None
    for zc, up in ((top, -1.0), (bot, +1.0)):
        pl = Plane(origin=Vector(px + nx * 7.5, py + ny * 7.5, zc),
                   x_dir=Vector(tx, ty, 0), z_dir=Vector(nx, ny, 0))
        sz = 1.0 if pl.y_dir.Z > 0 else -1.0
        cut = pl * Box(2 * r, 2 * r, 35.0)
        cut -= pl * Pos(-r, up * r * sz, 0) * Cylinder(r, 40.0)
        out = cut if out is None else out + cut
    return out


def _front_theta():
    """theta of plate1's front end, the end the crown's saddle lobe faces."""
    return theta_at_arc(v3_plan(True)[0][1][0], 0.0, +1.0)


def _signed_theta(sv):
    """theta at signed arc length sv from the forehead centre."""
    t = theta_at_arc(abs(sv), 0.0, +1.0)
    return -t if sv < 0 else t


def cover_E_plan(t0, t1, arm_ts, arch_ends=None):
    """Where cover E's (or A's, by WOOD_SHAPE) ends and outline go, without
    building it: a dict of e, d, the sweep's ends ta and tb, the outline's ends
    u_lo and u_hi (along e, at the band face), the bolts' u, the outline
    segments, which end the kerf runs out of (open_side 0 lo / 1 hi), the
    front overhang used and z_peak, the outline's highest z (E: the crests'
    nominal height).
    The checks in docs/next-pass/ read it too."""
    ends = arch_ends if arch_ends is not None else _cover_arch_ends(t0, t1)
    lo_arch, hi_arch = ends
    outer_w = BAND_T + WOOD_T
    e, d = cover_axes(t0, t1)

    def xof(p):
        return p[0] * e[0] + p[1] * e[1]

    s0 = arc_length(0.0, abs(t0)) * (-1.0 if t0 < 0 else 1.0)
    s1 = arc_length(0.0, abs(t1)) * (-1.0 if t1 < 0 else 1.0)
    oh_lo = WOOD_FRONT_OVERHANG if abs(t0 - _front_theta()) < 1e-6 else WOOD_OVERHANG
    oh_hi = WOOD_OVERHANG
    ta = _signed_theta(s0 - oh_lo - 2.0) if lo_arch else _signed_theta(s0 + WOOD_ANCHOR_GAP)
    tb = _signed_theta(s1 + oh_hi + 2.0) if hi_arch else _signed_theta(s1 - WOOD_ANCHOR_GAP)
    u_lo = xof(_at(t0, BAND_T)) - oh_lo if lo_arch else xof(_at(ta, outer_w)) - 2.0
    u_hi = xof(_at(t1, BAND_T)) + oh_hi if hi_arch else xof(_at(tb, outer_w)) + 2.0
    open_side = 1 if WOOD_KERF_OPEN == "hi" else 0
    open_end = open_side if ends[open_side] else None
    r_bot = tuple(WOOD_OPEN_END_R if open_end == i else WOOD_END_R[1] for i in (0, 1))
    bolts = []
    for ta_ in (_arm_theta(t) for t in arm_ts):
        px, py = ellipse_point(ta_)
        nx, ny = ellipse_normal(ta_)
        mw = _floor_w(ta_) + (outer_w - _floor_w(ta_)) / 2.0
        bolts.append(xof((px + nx * mw, py + ny * mw)))
    if WOOD_SHAPE == "A":
        u_anchor = xof(_at(tb, BAND_T - WOOD_FLANGE_D))
        segs, z_peak = _cover_outline_A(u_lo, u_hi, ends, r_bot, open_end, u_anchor)
    else:
        segs = _cover_outline(u_lo, u_hi, bolts, ends, r_bot, open_end)
        z_peak = _cover_tb()[0] + WOOD_CREST[0]
    return dict(e=e, d=d, s0=s0, s1=s1, ta=ta, tb=tb, u_lo=u_lo, u_hi=u_hi, bolts=bolts,
                segs=segs, arch_ends=ends, open_side=open_side, oh_lo=oh_lo, oh_hi=oh_hi,
                z_peak=z_peak)


def _wood_cover_E(t0, t1, arm_ts, name, arch_ends):
    """Cover E (or A, by WOOD_SHAPE): today's L section, cut to the outline
    along the milling axis, rolled over at the outline, and lengthened past
    each arch end. The channel, notches, lead groove and bolts are today's.
    A differs from E only in its outline's top (cover_E_plan)."""
    inner_h = BAND_H + 2 * WOOD_GAP
    total_t = WOOD_FLANGE_D + WOOD_T
    outer_w = BAND_T + WOOD_T
    boss_w = BAND_T + PIVOT_BOSS_T
    top, bot = _cover_tb()
    plan = cover_E_plan(t0, t1, arm_ts, arch_ends)
    e, d = plan["e"], plan["d"]
    lo_arch, hi_arch = plan["arch_ends"]
    s0, s1, ta, tb = plan["s0"], plan["s1"], plan["ta"], plan["tb"]
    u_lo, u_hi, segs, open_side = plan["u_lo"], plan["u_hi"], plan["segs"], plan["open_side"]
    _theta = _signed_theta

    def shift(centre):
        return BAND_T / 2.0 - centre

    def xof(p):
        return p[0] * e[0] + p[1] * e[1]

    # bar, crests' (or the arc's) worth taller, and the bottom below the outline's
    z0, z1 = bot - 3.0, top + WOOD_CREST[0] + 1.0
    if WOOD_SHAPE == "A":
        z1 = max(z1, plan["z_peak"] + WOOD_R + 1.0)
    cover = swept_bar(ta, tb, z1 - z0, total_t, WOOD_R, z_centre=(z0 + z1) / 2.0,
                      r_shift=shift(BAND_T - WOOD_FLANGE_D + total_t / 2.0))
    cover = cover & _uz_prism(segs, e, d)

    # the rounds: outside by kind, inside WOOD_R all round (today's profile)
    law = {"bottom": WOOD_R, "corner_open": WOOD_R, "end": WOOD_ROLL,
           "corner_top": WOOD_ROLL, "top": WOOD_ROLL, "crest": WOOD_CREST_ROLL,
           "corner_bot": None, "end_open": None, "valley": None, "hollow": WOOD_ROLL}
    tm = (t0 + t1) / 2.0
    cover, n_o, r_o = _roll(cover, segs, e, outer_w, +1, law, tm)
    cover, n_i, r_i = _roll(cover, segs, e, BAND_T - WOOD_FLANGE_D, -1,
                            {k: WOOD_R for k in law}, tm)
    SOFTENED.append(("wood " + (name or "cover"), (n_o, r_o), (n_i, r_i)))
    for side, arch, t_end in ((-1, lo_arch, ta), (+1, hi_arch, tb)):
        if not arch:
            cover -= _anchor_corners(t_end, side, WOOD_ANCHOR_R)

    # the channel the band sits in - past both new ends, and open at the bottom
    ch_t = WOOD_FLANGE_D + 1.0
    cover -= swept_bar(ta - 2.0, tb + 2.0, inner_h + 2.0, ch_t, 0.8,
                       z_centre=-1.0, r_shift=shift(BAND_T - ch_t / 2.0))
    lug_t = theta_at_arc(LUG_ARC / 2.0 + 0.4, 0.0, +1.0)
    if CROWN_LUG and t0 < lug_t and t1 > -lug_t:
        relief_h = WOOD_FLANGE_T + 1.0
        cover -= swept_bar(max(t0 - 1.0, -lug_t), min(t1 + 1.0, lug_t),
                           relief_h, ch_t, 0.8,
                           z_centre=inner_h / 2.0 + relief_h / 2.0,
                           r_shift=shift(BAND_T - ch_t / 2.0))
    cover -= swept_bar(ta - 2.0, tb + 2.0, WIRE_GROOVE_H, WIRE_GROOVE_D + 1.0,
                       0.3, z_centre=inner_h / 2.0 - WIRE_GROOVE_H / 2.0,
                       r_shift=shift(BAND_T + WIRE_GROOVE_D
                                     - (WIRE_GROOVE_D + 1.0) / 2.0))

    # hood kerf: its depth from the swept face, its ends from a stadium along
    # d - the T5's own round where it stops, out past the end where it is open
    kz0 = bot + WOOD_KERF_LIP
    kz1, kzm, rk = kz0 + WOOD_KERF_W, kz0 + WOOD_KERF_W / 2.0, WOOD_KERF_W / 2.0
    far = (xof(_at(ta, outer_w)) - 10.0, xof(_at(tb, outer_w)) + 10.0)
    ka = far[0] if open_side == 0 else _kerf_stop(segs, u_lo, +1.0, kzm, rk)
    kb = far[1] if open_side == 1 else _kerf_stop(segs, u_hi, -1.0, kzm, rk)
    stad = []
    if open_side == 0:
        stad.append(("line", (ka, kz1), (ka, kz0), "k"))
    else:
        stad.append(("arc", (ka + rk, kz1), (ka, kzm), (ka + rk, kz0), "k"))
    a_ = ka if open_side == 0 else ka + rk
    b_ = kb if open_side == 1 else kb - rk
    stad.append(("line", (a_, kz0), (b_, kz0), "k"))
    if open_side == 1:
        stad.append(("line", (kb, kz0), (kb, kz1), "k"))
    else:
        stad.append(("arc", (kb - rk, kz0), (kb, kzm), (kb - rk, kz1), "k"))
    stad.append(("line", (b_, kz1), (a_, kz1), "k"))
    cover -= (swept_bar(ta - 2.0, tb + 2.0, WOOD_KERF_W + 2.0, WOOD_KERF_D + 1.0, 0.1,
                        z_centre=kzm,
                        r_shift=shift(outer_w - WOOD_KERF_D + (WOOD_KERF_D + 1.0) / 2.0))
              & _uz_prism(stad, e, d))

    notches = []
    h = WOOD_PIVOT_NOTCH / 2.0
    for ta_ in (_arm_theta(t) for t in arm_ts):
        px, py = ellipse_point(ta_)
        nx, ny = ellipse_normal(ta_)
        tx, ty = ellipse_tangent(ta_)
        fw = _floor_w(ta_)
        xs = [xof((px + tx * v + nx * w, py + ty * v + ny * w))
              for v in (-h, h) for w in (BAND_T, fw)]
        x0, x1 = min(xs), max(xs)
        notches.append((x0, x1))
        cover -= (_slab(e, x0, x1, bot - 2.0, inner_h / 2.0)
                  & _layer(ta_, -30.0, fw, bot - 2.0, inner_h / 2.0))
        cover -= (_slab(e, x0, x1, inner_h / 2.0 - WIRE_GROOVE_H, inner_h / 2.0)
                  & _layer(ta_, fw - 0.5, fw + WIRE_GROOVE_D,
                           inner_h / 2.0 - WIRE_GROOVE_H, inner_h / 2.0))
        lean = math.degrees(math.acos(max(-1.0, min(1.0, d[0] * nx + d[1] * ny))))
        hole_d = WOOD_BOLT_LEAN_D if lean > WOOD_BOLT_LEAN_MAX else WOOD_BOLT_D
        mw = fw + (BAND_T + WOOD_T - fw) / 2.0
        m = (px + nx * mw, py + ny * mw)
        lo, hi = 0.0, 2.0 * WOOD_T
        for _ in range(50):
            lam = (lo + hi) / 2.0
            if _radial_w((m[0] + d[0] * lam, m[1] + d[1] * lam), ta_) < outer_w:
                lo = lam
            else:
                hi = lam
        s = (m[0] + d[0] * lo, m[1] + d[1] * lo)
        axis = Plane(origin=Vector(m[0], m[1], 0.0), z_dir=Vector(d[0], d[1], 0),
                     x_dir=Vector(0, 0, -1))
        cover -= axis * Cylinder(hole_d / 2.0, 2.0 * WOOD_T,
                                 align=(Align.CENTER, Align.CENTER, Align.CENTER))
        seat = Plane(origin=Vector(s[0], s[1], 0.0), z_dir=Vector(d[0], d[1], 0),
                     x_dir=Vector(0, 0, -1))
        cover -= seat * csk_cutter(hole_d / 2.0)
        cone = WOOD_CSK_D / 2.0 - hole_d / 2.0
        cb = (s[0] - d[0] * cone, s[1] - d[1] * cone)
        dn = d[0] * nx + d[1] * ny
        under = (((cb[0] - px) * nx + (cb[1] - py) * ny) - fw) / dn
        COVER_REPORT.append((name, ta_, lean, hole_d, under))

    # end runs, measured to the new ends: the outline's wall at an arch end,
    # the radial end face at an anchor. Where a notch already runs past the
    # plate's end, the overhang adds no roof under the band: the notch runs
    # out through the new end, as it did through the old one.
    xs0 = [u_lo, u_lo] if lo_arch else [xof(_at(ta, w)) for w in (BAND_T, boss_w)]
    xs1 = [u_hi, u_hi] if hi_arch else [xof(_at(tb, w)) for w in (BAND_T, boss_w)]
    ub0, ub1 = xof(_at(t0, BAND_T)), xof(_at(t1, BAND_T))
    past_lo = lo_arch and any(x0 < ub0 for x0, _x1 in notches)
    past_hi = hi_arch and any(x1 > ub1 for _x0, x1 in notches)
    here, runs = max(xs0), []
    for x0, x1 in sorted(notches):
        if x0 > here:
            runs.append((here, x0))
        here = max(here, x1)
    if min(xs1) > here:
        runs.append((here, min(xs1)))
    for r0, r1 in runs:
        at_lo, at_hi = r0 <= max(xs0) + 1e-6, r1 >= min(xs1) - 1e-6
        if r1 - r0 >= WOOD_RUN_MIN and not (at_lo and past_lo) and not (at_hi and past_hi):
            continue
        a = min(xs0) - 1.0 if r0 <= max(xs0) + 1e-6 else r0 - 0.01
        b = max(xs1) + 1.0 if r1 >= min(xs1) - 1e-6 else r1 + 0.01
        cover -= (_slab(e, a, b, bot - 2.0, inner_h / 2.0)
                  & _ring(ta - 3.0, tb + 3.0, -1.0, boss_w, bot - 2.0, inner_h / 2.0))

    # fabric tuck rebate: inner wall where it was, out to the new end
    for wall, beyond in ((xof(_at(_theta(s0 + WOOD_TUCK_L), BAND_T)), min(xs0) - 2.0),
                         (xof(_at(_theta(s1 - WOOD_TUCK_L), BAND_T)), max(xs1) + 2.0)):
        cover -= (_slab(e, min(wall, beyond), max(wall, beyond),
                        bot - 2.0, inner_h / 2.0 + WOOD_TUCK_T)
                  & _ring(ta - 3.0, tb + 3.0, 0.5, BAND_T + WOOD_TUCK_T,
                          bot - 2.0, inner_h / 2.0 + WOOD_TUCK_T))
    return cover


def wood_cover_parts():
    """Every cover main() writes, as (file name, solid, on the long band):
    the long band's covers, each _R with its YZ mirror _L, then each short-band
    cover that differs from the long band's. The keystone is shared. This is
    the cover part of main(), so the covers can be rebuilt on their own."""
    out = []
    _long = wood_covers(True, with_ends=True)
    for t0, t1, ts, nm, mir, ends in _long:
        cv = build_wood_cover(t0, t1, ts, nm, ends)
        if mir:
            out += [(f"wood_{nm}_R", cv, True),
                    (f"wood_{nm}_L", mirror(cv, about=Plane.YZ), True)]
        else:
            out.append((f"wood_{nm}", cv, True))
    for t0, t1, ts, nm, mir, ends in wood_covers(False, with_ends=True):
        if any(abs(t0 - a) < 1e-6 and abs(t1 - b) < 1e-6 for a, b, *_ in _long):
            continue
        cv = build_wood_cover(t0, t1, ts, nm + "_short", ends)
        if mir:
            out += [(f"wood_{nm}_short_R", cv, False),
                    (f"wood_{nm}_short_L", mirror(cv, about=Plane.YZ), False)]
        else:
            out.append((f"wood_{nm}_short", cv, False))
    return out


def _wood_cover_plain(t0, t1, arm_ts, name=""):
    """One cover: an L section - roof plus top flange - over the band.

    Radially, with 0 at the skin line: the band is 0 to BAND_T, the top
    flange reaches in to BAND_T - WOOD_FLANGE_D, the roof runs out to
    BAND_T + WOOD_T, and nothing goes below the band's bottom edge.

    At each arm a notch, WOOD_PIVOT_NOTCH wide, takes the roof out to the
    boss's flat top, from the bottom up to the band's top edge only; the
    top flange and the roof above run on unbroken. The bolt clamps wood
    onto boss onto band onto nut with nothing bending.

    Everything is cut parallel to cover_axes()'s d, so a hole leans off
    its bolt where d leans off the arm's normal. docs/next-pass.md, "Built
    2026-11-27", has every number.
    """
    inner_h = BAND_H + 2 * WOOD_GAP
    outer_h = inner_h + 2 * WOOD_FLANGE_T
    total_t = WOOD_FLANGE_D + WOOD_T
    outer_w = BAND_T + WOOD_T
    boss_w = BAND_T + PIVOT_BOSS_T
    top, bot = outer_h / 2.0, -inner_h / 2.0
    e, d = cover_axes(t0, t1)

    def shift(centre):
        """swept_bar's profile sits on the band path; move it to `centre`."""
        return BAND_T / 2.0 - centre

    def xof(p):
        return p[0] * e[0] + p[1] * e[1]

    def _theta(sv):
        t = theta_at_arc(abs(sv), 0.0, +1.0)
        return -t if sv < 0 else t

    cover = swept_bar(t0, t1, top - bot, total_t, WOOD_R,
                      z_centre=(top + bot) / 2.0,
                      r_shift=shift(BAND_T - WOOD_FLANGE_D + total_t / 2.0))

    # the channel the band sits in - past both ends, and open at the bottom
    ch_t = WOOD_FLANGE_D + 1.0
    cover -= swept_bar(t0 - 2.0, t1 + 2.0, inner_h + 2.0, ch_t, 0.8,
                       z_centre=-1.0, r_shift=shift(BAND_T - ch_t / 2.0))

    # The crown lug rises 13 mm above the band's top edge, straight through
    # where the top flange would be. Take the flange off over the lug's arc
    # and let the roof bridge it.
    lug_t = theta_at_arc(LUG_ARC / 2.0 + 0.4, 0.0, +1.0)
    if CROWN_LUG and t0 < lug_t and t1 > -lug_t:
        relief_h = WOOD_FLANGE_T + 1.0
        cover -= swept_bar(max(t0 - 1.0, -lug_t), min(t1 + 1.0, lug_t),
                           relief_h, ch_t, 0.8,
                           z_centre=inner_h / 2.0 + relief_h / 2.0,
                           r_shift=shift(BAND_T - ch_t / 2.0))

    # lead groove on the band's face, under the top flange
    cover -= swept_bar(t0 - 2.0, t1 + 2.0, WIRE_GROOVE_H, WIRE_GROOVE_D + 1.0,
                       0.3, z_centre=inner_h / 2.0 - WIRE_GROOVE_H / 2.0,
                       r_shift=shift(BAND_T + WIRE_GROOVE_D
                                     - (WIRE_GROOVE_D + 1.0) / 2.0))

    # spline kerf for a fabric hood, along the lower outer face
    cover -= swept_bar(t0 - 2.0, t1 + 2.0, WOOD_KERF_W, WOOD_KERF_D + 1.0, 0.1,
                       z_centre=bot + WOOD_KERF_LIP + WOOD_KERF_W / 2.0,
                       r_shift=shift(outer_w - WOOD_KERF_D
                                     + (WOOD_KERF_D + 1.0) / 2.0))

    notches = []
    h = WOOD_PIVOT_NOTCH / 2.0
    for ta in (_arm_theta(t) for t in arm_ts):
        px, py = ellipse_point(ta)
        nx, ny = ellipse_normal(ta)
        tx, ty = ellipse_tangent(ta)
        fw = _floor_w(ta)
        xs = [xof((px + tx * v + nx * w, py + ty * v + ny * w))
              for v in (-h, h) for w in (BAND_T, fw)]
        x0, x1 = min(xs), max(xs)
        notches.append((x0, x1))
        # The floor is the boss's own plane, so the roof bears on all of it.
        cover -= (_slab(e, x0, x1, bot - 2.0, inner_h / 2.0)
                  & _layer(ta, -30.0, fw, bot - 2.0, inner_h / 2.0))
        # over the boss, the lead groove steps out into the roof
        cover -= (_slab(e, x0, x1, inner_h / 2.0 - WIRE_GROOVE_H, inner_h / 2.0)
                  & _layer(ta, fw - 0.5, fw + WIRE_GROOVE_D,
                           inner_h / 2.0 - WIRE_GROOVE_H, inner_h / 2.0))

        # the bolt hole, along d through the bolt's axis at mid-wood
        lean = math.degrees(math.acos(max(-1.0, min(1.0, d[0] * nx + d[1] * ny))))
        hole_d = WOOD_BOLT_LEAN_D if lean > WOOD_BOLT_LEAN_MAX else WOOD_BOLT_D
        mw = fw + (BAND_T + WOOD_T - fw) / 2.0
        m = (px + nx * mw, py + ny * mw)
        lo, hi = 0.0, 2.0 * WOOD_T
        for _ in range(50):
            lam = (lo + hi) / 2.0
            if _radial_w((m[0] + d[0] * lam, m[1] + d[1] * lam), ta) < outer_w:
                lo = lam
            else:
                hi = lam
        s = (m[0] + d[0] * lo, m[1] + d[1] * lo)
        axis = Plane(origin=Vector(m[0], m[1], 0.0), z_dir=Vector(d[0], d[1], 0),
                     x_dir=Vector(0, 0, -1))
        cover -= axis * Cylinder(hole_d / 2.0, 2.0 * WOOD_T,
                                 align=(Align.CENTER, Align.CENTER, Align.CENTER))
        seat = Plane(origin=Vector(s[0], s[1], 0.0), z_dir=Vector(d[0], d[1], 0),
                     x_dir=Vector(0, 0, -1))
        cover -= seat * csk_cutter(hole_d / 2.0)
        cone = WOOD_CSK_D / 2.0 - hole_d / 2.0
        cb = (s[0] - d[0] * cone, s[1] - d[1] * cone)
        dn = d[0] * nx + d[1] * ny
        under = (((cb[0] - px) * nx + (cb[1] - py) * ny) - fw) / dn
        COVER_REPORT.append((name, ta, lean, hole_d, under))

    # Roof left under the band in a run shorter than WOOD_RUN_MIN is a
    # cross-grain sliver: take it off, out to the boss's height.
    xs0 = [xof(_at(t0, w)) for w in (BAND_T, boss_w)]
    xs1 = [xof(_at(t1, w)) for w in (BAND_T, boss_w)]
    here, runs = max(xs0), []
    for x0, x1 in sorted(notches):
        if x0 > here:
            runs.append((here, x0))
        here = max(here, x1)
    if min(xs1) > here:
        runs.append((here, min(xs1)))
    for r0, r1 in runs:
        if r1 - r0 >= WOOD_RUN_MIN:
            continue
        a = min(xs0) - 1.0 if r0 <= max(xs0) + 1e-6 else r0 - 0.01
        b = max(xs1) + 1.0 if r1 >= min(xs1) - 1e-6 else r1 + 0.01
        cover -= (_slab(e, a, b, bot - 2.0, inner_h / 2.0)
                  & _ring(t0 - 3.0, t1 + 3.0, -1.0, boss_w,
                          bot - 2.0, inner_h / 2.0))

    # Fabric tuck rebate, inside the channel at both ends: the roof's
    # underside and the flange's underside, WOOD_TUCK_T deep.
    s0 = arc_length(0.0, abs(t0)) * (-1.0 if t0 < 0 else 1.0)
    s1 = arc_length(0.0, abs(t1)) * (-1.0 if t1 < 0 else 1.0)
    for wall, beyond in ((xof(_at(_theta(s0 + WOOD_TUCK_L), BAND_T)),
                          min(xs0) - 2.0),
                         (xof(_at(_theta(s1 - WOOD_TUCK_L), BAND_T)),
                          max(xs1) + 2.0)):
        cover -= (_slab(e, min(wall, beyond), max(wall, beyond),
                        bot - 2.0, inner_h / 2.0 + WOOD_TUCK_T)
                  & _ring(t0 - 3.0, t1 + 3.0, 0.5, BAND_T + WOOD_TUCK_T,
                          bot - 2.0, inner_h / 2.0 + WOOD_TUCK_T))

    return cover


def build_cable_clip():
    """Bonds an electrode lead down to the band.

    design-decisions.md section 8: a flexing lead generates microvolts of
    triboelectric charge on a 100k source, which is at the measured noise
    floor. The fix is mechanical - bond the run down, strain-relieve both
    ends, no loose flying wire. This is that part. Bolts through any hole
    pair on the band; the tunnel hangs below the band's lower edge.
    """
    half = CLIP_BORE_W / 2.0 + CLIP_WALL
    floor_t = PIVOT_BOSS_T  # so the one M3 x 8 lands flush here too
    roof_z = floor_t + CLIP_BORE_H + CLIP_ROOF_TAPER
    # plate: covers both bolt holes with margin at the top, and reaches far
    # enough down to overlap the shell by 3 mm so the joint is not a sliver
    p_top = BAND_H / 2.0
    p_bot = CLIP_Y + half - 3.0
    plate = extrude(
        Pos(0, 0, 0) * face_from([(-7, p_bot), (7, p_bot), (7, p_top), (-7, p_top)]),
        amount=floor_t,
    )
    shell = extrude(
        Pos(0, 0, 0)
        * face_from(
            [
                (-7, CLIP_Y - half),
                (7, CLIP_Y - half),
                (7, CLIP_Y + half),
                (-7, CLIP_Y + half),
            ]
        ),
        amount=roof_z + CLIP_WALL,
    )
    # bore cross-section in the YZ plane: straight sides to CLIP_BORE_H,
    # then 45 deg in to a short flat top. Extruded along X, through the
    # shell, so the tunnel is open at both ends.
    w = CLIP_BORE_W / 2.0
    t = CLIP_ROOF_TAPER
    bore = Pos(-8, 0, 0) * (
        Plane.YZ
        * extrude(
            face_from(
                [
                    (CLIP_Y - w, floor_t),
                    (CLIP_Y + w, floor_t),
                    (CLIP_Y + w, floor_t + CLIP_BORE_H),
                    (CLIP_Y + w - t, roof_z),
                    (CLIP_Y - w + t, roof_z),
                    (CLIP_Y - w, floor_t + CLIP_BORE_H),
                ]
            ),
            amount=16,
        )
    )
    clip = plate + shell - bore
    clip -= Pos(0, 0, -1) * Cylinder(
        HOLE_D / 2, 6.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    clip -= Pos(0, 0, floor_t - CSK_T) * Cone(
        HOLE_D / 2, CSK_D / 2, CSK_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return clip


def build_yoke_bracket():
    """Anchors the crown strap to the band. Bolts to any hole pair.

    Same frame as the cable clip: +x along the band, +y up (the band's top
    edge is at +BAND_H/2), extruded in +z, which is OUTWARD. So the plate's
    skin side is flat at z=0 and it prints straight onto the bed.

    Flat, not curved to the band. At station 12 the band's radius of
    curvature is 123 mm, so a 28 mm bracket would gap 0.8 mm at its ends -
    except that flattening that chord is in-plane bending, which is the
    direction the band is deliberately limp in (see README.md, "Fitting it to
    different heads"). The band conforms to the bracket, not the reverse, and
    locally stiffening the band at the anchor is wanted rather than tolerated.

    The strap pulls UP on the bar above the slot, which is in the plate's
    plane and therefore along its layers - the strong direction for a part
    printed flat.
    """
    top = BAND_H / 2.0 + YOKE_RISE + YOKE_SLOT_H / 2.0 + YOKE_BAR
    bot = -BAND_H / 2.0
    half = YOKE_W / 2.0
    plate = extrude(
        face_from([(-half, bot), (half, bot), (half, top), (-half, top)]),
        amount=YOKE_T,
    )
    # webbing slot, above the band's top edge so the strap clears the band
    slot_y = BAND_H / 2.0 + YOKE_RISE
    plate -= Pos(0, slot_y, -1) * Box(
        YOKE_SLOT_W, YOKE_SLOT_H, YOKE_T + 4, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    plate -= Pos(0, 0, -1) * Cylinder(
        HOLE_D / 2, YOKE_T + 4, align=(Align.CENTER, Align.CENTER, Align.MIN))
    plate -= Pos(0, 0, YOKE_T - CSK_T) * Cone(
        HOLE_D / 2, CSK_D / 2, CSK_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return plate


def build_y_connector():
    """Tees the crown strap off the back elastic. Not bolted to anything.

    A triglide: the back elastic weaves through the two TALL slots, which
    lets the piece slide along the elastic and then stay where it is put,
    and the crown strap goes through the WIDE slot above.

    This part is what let the crown anchor move into the keystone as a lug.
    The rear end of the crown strap no longer needs a bolted bracket on the
    band - it hangs off the elastic already running round the back of the
    head, which is the Quest arrangement, and is also why there is nothing
    left for the old yoke_bracket to do.

    Printed flat, so both slots are in-plane and the pull runs along the
    layers rather than across them.
    """
    # Width is set by whichever slot is wider PLUS 4 mm of wall each side.
    # The elastic pair wants 24; the crown slot alone wants 28.5, and the
    # first version took the pair's figure and left 1.75 mm beside the
    # crown slot. README.md, 'Wall thicknesses, audited'.
    w = max(2 * STRAP_SLOT_W + 8.0, LUG_SLOT) + 2 * WALL_MIN
    h_low = STRAP_W + 0.5 + 2 * 4.0                 # elastic slots run TALL
    h = h_low + 4.0 + LUG_SLOT_H + LUG_BAR          # crown slot above them
    part = extrude(face_from([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]),
                   amount=3.0)
    for dx in (-(4.0 + STRAP_SLOT_W / 2.0), +(4.0 + STRAP_SLOT_W / 2.0)):
        part -= Pos(dx, h_low / 2.0, -1) * Box(
            STRAP_SLOT_W, STRAP_W + 0.5, 5.0,
            align=(Align.CENTER, Align.CENTER, Align.MIN))
    part -= Pos(0, h - LUG_BAR - LUG_SLOT_H / 2.0, -1) * Box(
        LUG_SLOT, LUG_SLOT_H, 5.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return part


TEST_HOLES = (4.2, 4.5, 4.8)  # stud clearance: does it pass at all?
TEST_LANDS = (0.6, 0.8, 1.2)  # land thickness: does the snap still latch?


def build_test_fit():
    """A 6-up coupon for the snap, two rows of three. Print this first.

    Row A varies the HOLE at the nominal land: too small and the 4.0 mm
    stud will not pass, too large and nothing bears on the snap housing.
    Row B varies the LAND at the nominal hole, which is the dimension that
    actually decides it - the stud stands only 3.0-4.0 mm proud, and every
    millimetre of plastic is a millimetre the snap cannot latch onto.

    Each pad is counted in raised dots along the bar, 1-2-3, so you can
    tell them apart afterwards. The old cup coupon could not be read: three
    identical discs, symmetric end to end, 0.1 mm apart.
    """
    PITCH, ROW = 20.0, 22.0
    coupon = None

    def add(shape):
        nonlocal coupon
        coupon = shape if coupon is None else coupon + shape

    for row, (vals, is_hole) in enumerate(((TEST_HOLES, True), (TEST_LANDS, False))):
        y = -row * ROW
        # the bar carrying this row
        add(
            Pos(PITCH, y, 0)
            * Box(2 * PITCH + 10, 5, PLATE_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
        )
        for i, v in enumerate(vals):
            t = LAND_T if is_hole else v
            add(Pos(i * PITCH, y, 0) * extrude(Circle(TIP_R), amount=t))
            # a tag hanging off each pad, carrying its dot count 1-2-3.
            # It overlaps the pad by 2 mm so the dots have something to
            # stand on - a floating dot is a separate body, not a marker.
            add(
                Pos(i * PITCH, y - 9.0, 0)
                * Box(10, 8, PLATE_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
            )
            for k in range(i + 1):
                add(
                    Pos(i * PITCH - (i * 2.0) / 2.0 + k * 2.0, y - 9.5, 0)
                    * Cylinder(
                        0.7, PLATE_T + 0.6, align=(Align.CENTER, Align.CENTER, Align.MIN)
                    )
                )

    # Spine joining the two rows. Without it the coupon is two separate
    # solids in one STL: it still prints, but you get two loose pieces and
    # no way to tell afterwards which row was which.
    add(
        Pos(PITCH, -ROW / 2.0 - 1.0, 0)
        * Box(6, ROW, PLATE_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
    )

    # Holes LAST, after every pad and bar is joined - otherwise the bar
    # floors the bottom 0.8 mm of each hole and the stud cannot pass.
    for row, (vals, is_hole) in enumerate(((TEST_HOLES, True), (TEST_LANDS, False))):
        y = -row * ROW
        for i, v in enumerate(vals):
            d = v if is_hole else SNAP_HOLE_D
            coupon -= Pos(i * PITCH, y, -1) * Cylinder(
                d / 2, 8.0, align=(Align.CENTER, Align.CENTER, Align.MIN)
            )
    return coupon


# ===========================================================================
# Main
# ===========================================================================


def wall_report():
    """Every wall in the family, computed rather than remembered.

    The v3 part that broke was a 2.75 mm wall beside a webbing slot, and
    nobody had a list to check it against. This is that list. `by design`
    marks the ones that are deliberately under WALL_MIN because thin IS the
    function - the spring, the bend zone, the snap land - and everything
    else has to clear it.
    """
    lr = land_radius()
    yc_w = max(2 * STRAP_SLOT_W + 8.0, LUG_SLOT) + 2 * WALL_MIN
    rows = [
        ("band", "web under the nut lane", BAND_T - NUT_T, "csk"),
        ("band", "ledge each side of the rail", (NUT_LANE - V3_SLOT_W) / 2,
         "bearing"),
        ("band", "flange above / below the lane", (BAND_H - NUT_LANE) / 2, ""),
        ("band", "silicone lip, proud of the face", SIL_LIP, "design"),
        ("band", "arch neck", V3_NECK, ""),
        ("band", "plate end to slot end", V3_SLOT_INSET, ""),
        ("lug", "beside the webbing slot", (LUG_ARC - LUG_SLOT) / 2, ""),
        ("lug", "bar above the slot", LUG_BAR, ""),
        ("lug", "slot down to the band's edge", LUG_RISE - LUG_SLOT_H / 2, ""),
        ("arm", "spring plate", SPRING_T, "by design"),
        ("arm", "bend zone", BEND_T, "by design"),
        ("arm", "land around the snap slot", lr - SNAP_HOLE_D / 2, ""),
        ("arm", "land thickness", LAND_T, "by design"),
        ("arm", "boss floor under the csk", PIVOT_BOSS_T - CSK_T, "csk"),
        ("arm", "pad around the pivot hole", PIVOT_R - HOLE_D / 2, ""),
        ("arm", "boss wall around the csk", (PIVOT_R - 1.5) - CSK_D / 2, "csk"),
        ("end_fitting", "beside the elastic slot", V3_END_SLOT / 2 + 4.0
         - V3_END_SLOT / 2, ""),
        ("end_fitting", "slot to the tail's end",
         V3_END_TAIL - V3_END_TAIL / 2.5 - V3_END_SLOT_H / 2, ""),
        ("end_fitting", "plate under the csk", V3_END_T - CSK_T, "csk"),
        ("y_connector", "beside the crown slot", (yc_w - LUG_SLOT) / 2, ""),
        ("y_connector", "bar between the elastic slots", 8.0, ""),
        ("pad_cap", "under the countersink",
         PAD_CAP_T - (WOOD_CSK_D - WOOD_BOLT_D) / 2, "csk"),
        ("wood_cover", "roof over the boss", WOOD_T - PIVOT_BOSS_T, ""),
        ("wood_cover", "under the countersink", min(
            [r[4] for r in COVER_REPORT] or [WOOD_T]), "csk"),
        ("wood_cover", "lip below the hood kerf", WOOD_KERF_LIP, "not loaded"),
        ("cable_clip", "tunnel wall", CLIP_WALL, "not slot, not loaded"),
        ("cable_clip", "floor under the csk", PIVOT_BOSS_T - CSK_T, "csk"),
        ("yoke_bracket", "beside the webbing slot",
         (YOKE_W - YOKE_SLOT_W) / 2, "v1 only"),
    ]
    bear = 2 * ((NUT_LANE - V3_SLOT_W) / 2) * NUT_A
    print(f"  walls: {WALL_MIN:.1f} mm beside a loaded slot,"
          f" {WALL_COMP:.1f} mm in compression, 'design' = thin on purpose")
    print(f"      the nut bears on {bear:.0f} mm2 - hand tight is ~25 MPa"
          f" against PLA's ~60. Nip it, do not crank it.")
    worry = []
    for part, what, mm, note in rows:
        floor, kind = WALL_MIN, "tension"
        if note == "csk":
            floor, kind = WALL_COMP, "compression"
        elif note == "bearing":
            floor, kind = 1.2, "bearing"
        elif note:
            floor, kind = 0.0, note
        flag = ""
        if mm < floor - 1e-6:
            flag = "  <-- UNDER THE FLOOR"
            worry.append(f"{part}: {what} ({mm:.2f} < {floor:.1f})")
        print(f"      {part:<13}{what:<31}{mm:5.2f}  {kind:<12}{flag}")
    if worry:
        print(f"      {len(worry)} UNDER: " + "; ".join(worry))
    else:
        print("      nothing under its floor")
    print()


def main():
    os.makedirs(OUT, exist_ok=True)
    written = []

    def save(shape, name):
        path = os.path.join(OUT, name + ".stl")
        export_stl(shape, path)
        written.append((name, path))
        return path

    band, stations = build_band()
    save(band, "band")
    v3_report = []
    for keep, tag in ((True, "long"), (False, "short")):
        v3, plates, end_s = build_band_v3(keep)
        # v4 prints the RIGHT WAY UP, unlike v3. v3 was flipped because its
        # arch hung off one edge, so standing it up started each arch 8 mm
        # above the bed on nothing. v4's arch is centred, so each one starts
        # only 3 mm up and bridges between two plates that are both anchored
        # - and the top edge now carries the crown lug, which must not be the
        # face on the bed.
        save(v3, f"band_v3_{tag}")
        v3_report.append((tag, plates, end_s, v3.volume / 1000.0))

    preview = Pos(0, 0, BAND_Z) * band

    for name, spec in ARMS.items():
        spec["_name"] = name
        for material in MATERIALS:
            arm_r = build_arm(spec, material)
            if not arm_r.is_valid:
                # arm_rim _petg comes out with one bad face, which export_stl drops: its whole
                # top face was missing from the STL. ShapeFix closes it. docs/handoff.md, 2026-12-01.
                arm_r = arm_r.fix()
            if spec.get("single"):
                # one part, no mirror: BIAS is a single return contact
                save(arm_r, f"{name}_{material}")
                if material == PREVIEW_MATERIAL:
                    preview += place_on_band(arm_r, spec, side=+1)
                continue
            arm_l = mirror(arm_r, about=Plane.XZ)
            save(arm_r, f"{name}_R_{material}")
            save(arm_l, f"{name}_L_{material}")

            if material == PREVIEW_MATERIAL:
                preview += place_on_band(arm_r, spec, side=+1)
                preview += place_on_band(arm_l, spec, side=-1)

    # The little round cap still exports: it is what covers a bolt if you do
    # NOT fit the wooden covers, which land on the same boss. The two are
    # alternatives, so only the covers go in the preview.
    save(build_pad_cap(), "pad_cap")
    if CENTRE_FIXED:
        save(build_pad_cap(PAD_CAP_CENTRE_T), "pad_cap_centre")

    for _name, _cover, _on_long in wood_cover_parts():
        save(_cover, _name)
        if _on_long:
            preview += Pos(0, 0, BAND_Z) * _cover

    save(build_cable_clip(), "cable_clip")
    save(build_yoke_bracket(), "yoke_bracket")  # v1 bands only; v4 has the lug
    save(build_y_connector(), "y_connector")
    end_r = build_end_fitting()
    save(end_r, "end_fitting_R")
    save(mirror(end_r, about=Plane.YZ), "end_fitting_L")
    save(build_test_fit(), "test_fit")
    save(preview, "assembly_preview")

    # ---- parameters, for the Fusion port ----------------------------------
    # fusion_headband.py rebuilds the band as native solids and needs these
    # numbers. Writing them out beats copying them across: the geometry is
    # derived twice either way, but the PARAMETERS cannot then drift, and
    # drifting silently is how a second derivation goes wrong.
    import json as _json
    params = {k: globals()[k] for k in (
        "HEAD_A", "HEAD_B", "BAND_T", "BAND_H", "BAND_SWEEP", "ARRIS_R",
        "SOFTEN_R", "V3_NECK", "V3_SLOT_W", "V3_SLOT_INSET", "NUT_LANE",
        "NUT_T", "END_BOSS_H", "END_BOSS_ARC", "END_BOSS_Z", "V3_END_SLOT", "V3_END_SLOT_H",
        "SIL_W", "SIL_LIP", "SIL_LIP_H", "SIL_LUG", "SIL_LUG_GAP",
        "SIL_LUG_END", "CROWN_LUG", "LUG_ARC", "LUG_SLOT", "LUG_SLOT_H",
        "LUG_RISE", "LUG_BAR", "PIVOT_BOSS_T", "PIVOT_R", "PAD_T",
        "CENTRE_FIXED", "CENTRE_PAD_T", "CENTRE_NOTCH_W", "WALL_MIN",
        "WOOD_T", "WOOD_FLANGE_D", "WOOD_FLANGE_T", "WOOD_GAP", "WOOD_NOTCH",
        "WOOD_BOLT_D", "WOOD_R", "WOOD_FLANGE_MIN", "WOOD_PIVOT_NOTCH",
        "WOOD_RUN_MIN", "WOOD_BOLT_LEAN_D", "WOOD_BOLT_LEAN_MAX", "WOOD_CSK_D",
        "WOOD_TUCK_T", "WOOD_TUCK_L", "WOOD_KERF_W", "WOOD_KERF_D",
        "WOOD_KERF_LIP", "WIRE_LEAD_D", "WIRE_LEADS", "WIRE_CLEAR",
        "WIRE_GROOVE_D", "WIRE_GROOVE_H", "PAD_CAP_D", "PAD_CAP_T",
        "PAD_CAP_R", "PAD_CAP_CENTRE_T", "WOOD_SHAPE", "WOOD_OVERHANG",
        "WOOD_END_R", "WOOD_ROLL", "WOOD_CREST", "WOOD_ANCHOR_GAP",
        "WOOD_CREST_ROLL", "WOOD_KERF_OPEN", "WOOD_KERF_STOP", "WOOD_OPEN_END_R",
        "WOOD_ANCHOR_R", "WOOD_FRONT_OVERHANG", "WOOD_ARC_R", "WOOD_ARC_SHOULDER",
        "WOOD_ARC_HOLLOW", "WOOD_ARC_LIFT")}
    params["bands"] = {}
    for keep, tag in ((True, "long"), (False, "short")):
        pl, es = v3_plan(keep)
        params["bands"][tag] = {
            "plates": [list(p) for p in pl],
            "end_s": es,
            "covers": [[a, b, list(c), nm, mir]
                       for a, b, c, nm, mir in wood_covers(keep)],
        }
    params["arm_theta"] = {n: sp["theta"] for n, sp in ARMS.items()}
    with open(os.path.join(OUT, "v4_params.json"), "w") as fh:
        _json.dump(params, fh, indent=2, sort_keys=True)
    print(f"  wrote v4_params.json ({len(params)} keys)")

    # ---- report -----------------------------------------------------------
    circ_inner = arc_length(-BAND_SWEEP, BAND_SWEEP)
    full = arc_length(-180.0, 180.0)
    gap = full - circ_inner

    print("Tarot Crown headband - generated")
    print(f"  head model            {2*HEAD_A:.0f} x {2*HEAD_B:.0f} mm")
    print(f"  full head circumf.    {full:.0f} mm  ({full/10:.1f} cm)")
    print(f"  printed band arc      {circ_inner:.0f} mm  (+-{BAND_SWEEP:.0f} deg)")
    print(f"  elastic must span     {gap:.0f} mm at rest")
    print(f"  band section          {BAND_H:.0f} x {BAND_T:.1f} mm")
    print(f"  M3 hole stations      {len(stations)} single at {HOLE_PITCH:.0f} mm"
          f"   bolt M3 x {BOLT_L:.0f} csk, flush both ends")
    recess = (WOOD_CSK_D - CSK_D) / 2.0
    rows = [("wood cover", WOOD_T - PIVOT_BOSS_T, PIVOT_BOSS_T),
            ("pad cap", PAD_CAP_T, PIVOT_BOSS_T)]
    if CENTRE_FIXED:
        rows += [("cover, ctr", WOOD_T - CENTRE_PAD_T, CENTRE_PAD_T),
                 ("ctr cap", PAD_CAP_CENTRE_T, CENTRE_PAD_T)]
    for what, wood, under in rows:
        reach = wood + under + BAND_T - recess
        blen = max(n for n in (8, 10, 12, 14, 16, 20) if n <= reach + 1e-6)
        print(f"  bolt under a {what:<10} M3 x {blen} csk: {wood:.1f} mm of wood,"
              f" head {recess:.1f} under, tip {reach - blen:.1f} short of the skin")
    for nm, ta, lean, hd, under in COVER_REPORT:
        print(f"      {nm:<9} bolt at theta {ta:5.1f}: leans {lean:3.1f} deg off"
              f" the milling axis, hole {hd:.1f}, {under:.2f} mm under the cone")
    for tag, plates, end_s, vol in v3_report:
        arches = [(plates[i][1], plates[i + 1][0]) for i in range(len(plates) - 1)]
        print(f"  v3 band, {tag:<5}        {2*end_s:5.1f} mm of arc"
              f"   elastic {full-2*end_s:5.1f}   {vol:5.2f} cm3")
        print(f"      plates at         "
              + "  ".join(f"{a:.0f}-{b:.0f}" for a, b in plates)
              + "   arches "
              + "  ".join(f"{b-a:.0f} mm" for a, b in arches))
    yth = theta_at_arc(YOKE_STATION * HOLE_PITCH, 0.0, +1.0)
    ylen, yrise, (yax, yay, yaz) = yoke_strap(yth)
    span = [
        yoke_strap(yth, HEAD_A * k, HEAD_B * k, HEAD_C * k)[0]
        for k in (52.8 / (full / 10.0), 59.3 / (full / 10.0))
    ]
    print(f"  head height           {HEAD_C:.0f} mm canthus to vertex,"
          f" coronal arc {coronal_arc():.0f} mm")
    print(f"  yoke anchor           station {YOKE_STATION}"
          f" = {YOKE_STATION*HOLE_PITCH:.0f} mm arc, theta {yth:.1f} deg")
    print(f"  yoke strap            {ylen:.0f} mm over the crown,"
          f" rising {yrise:.0f} deg off the band")
    print(f"                        {span[0]:.0f} - {span[1]:.0f} mm across"
          f" 52.8-59.3 cm, so {span[1]-span[0]:.0f} mm of adjuster")
    print()
    wall_report()
    for name, spec in ARMS.items():
        tip = spec["pts"][-1]
        total = cumulative_s(spec["pts"])[-1]
        hx, _hy, hz = head_position(spec, side=+1)
        print(
            f"  {name:<14}{'  (single)' if spec.get('single') else '':<10}"
            f" lands at x={hx:6.1f} z={hz:5.1f}"
            f"   land r{land_radius():.1f}   touches at {spec['bend_hint']} deg,"
            f" preload {spec.get('preload', PRELOAD):.1f} mm"
        )
        for material in MATERIALS:
            sched, spring_s, strain_s = spring_plan(spec, material)
            zone, lever, target, gives, got = fold_plan(spec, material)
            half = slot_travel(spec, material) / 2.0
            spool = PRINTED_IN[material]
            print(
                f"      {material:<8} spring {total-spring_s:5.1f} mm"
                f"  {spring_force(spec, material, slot_offset=-half, printed_in=spool):.2f}"
                f" / {spring_force(spec, material, printed_in=spool):.2f}"
                f" / {spring_force(spec, material, slot_offset=+half, printed_in=spool):.2f} N"
                f"   fold over {zone:4.1f} mm: target {target:4.1f},"
                f" {former_od(spec, material) or 0:.0f} mm former gives"
                f" {gives:4.1f} = {got:.2f} mm preload"
            )
    print()
    print(
        f"  springs are sized for {REF_MATERIAL}; pla is scaled by"
        f" (E/E_{REF_MATERIAL})^1/3 so its force matches.\n  petg_dry is"
        f" scaled the same way but printed in petg, so it deliberately"
        f" does NOT."
    )
    print(
        f"  three forces are slot-back / nominal / slot-forward:"
        f" sliding the electrode\n  toward the band shortens the spring, and"
        f" k goes as 1/L^3. Travel is {SNAP_SLOT_FRAC:.0%} of each spring."
        f"\n  The nut lane gives the WHOLE plate run more, with no force"
        f" change at all - use that first, then the pivot, then the slot."
    )
    print(
        f"  dry silver-cloth wants ~1-1.5 N, NOT the 0.5-0.8 N a wet gold cup"
        f" wanted.\n  Two routes to the same 1.75x: the _{REF_MATERIAL} arms"
        f" printed in PLA, which borrows\n  the stiffness from the filament,"
        f" or the _petg_dry arms printed in PETG,\n  which takes it from a"
        f" 17 % shorter spring - and does not creep."
        f"\n  assembly_preview uses {PREVIEW_MATERIAL}"
    )
    print(
        f"\n  snap: {SNAP_TIP_D:.1f} mm stud through a {SNAP_HOLE_D:.1f} mm hole,"
        f" {LAND_T:.1f} mm land\n  leaves {SNAP_POST_H-LAND_T:.1f} mm of post"
        f" for the socket to latch (it wants ~2.5)"
    )
    print()
    ok = [s for s in SOFTENED if s[1][0] > 0 or s[2][0] > 0]
    bad = sorted(set(s[0] for s in SOFTENED if s[1][0] == -1 or s[2][0] == -1))
    print(f"  fillets              {len(ok)} of {len(SOFTENED)} parts softened"
          + (f"   REFUSED on: {', '.join(bad)}" if bad else "   none refused"))
    for nm, a, b in SOFTENED:
        f = lambda v: "  -  " if v[0] == 0 else (
            "REFUSED" if v[0] == -1 else f"{v[0]:>3} @ r{v[1]:.2f}")
        print(f"      {nm:<14} {f(a):>12}   {f(b):>12}")
    if ARM_SEW_HOLES:
        print(f"  sewing holes         Ø{ARM_SEW_D:.1f} drawn, {ARM_SEW_EDGE:.1f} of full-thickness"
              f" plastic round each: clamp plate / rib, per arm")
        for nm, mat, kept, skipped in SEW_REPORT:
            n_p = sum(1 for k in kept if k[2] == "plate")
            print(f"      {nm:<14}{mat:<9} {n_p} / {len(kept) - n_p}"
                  + (f"   {len(skipped)} left out (no room)" if skipped else ""))
    print(f"  wrote {len(written)} STLs to {OUT}")
    for name, path in written:
        print(f"    {name}")


if __name__ == "__main__":
    sys.exit(main())
