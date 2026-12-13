#!/usr/bin/env python3
"""
Parametric pendant case for the BC-EYE 2.9 inch e-ink module.

Three printed parts:

    pendant_front   front shell - bezel, window, side walls, cord exits
    pendant_back    back plate  - screws to the shell, clamps the module
    pendant_bead    cord bead   - print two

The module is located by its own four mounting holes, on the four bolts that
pass through them, so the perimeter clearance carries no fit risk: it can be
loose and the screen still sits square behind the window.

The two halves are held by four M2 socket cap screws that go right through -
head recessed in the back, shank through the standoff, the board and the
boss, into a hex nut trapped in the front shell. Nothing threads into
plastic, so it can be taken apart as often as you like.

COORDINATES
    x  across the pendant, 0 on the centre line
    y  along the pendant, 0 at the bottom edge, +y toward the neck
    z  through the pendant, 0 at the back face, +z toward the wearer's eye

The module dimensions below are PROVISIONAL - published figures for the WeAct
Studio 2.9 in module, cross-checked against a photograph of the real unit and
agreeing to about 1%. Re-measure with calipers and re-run before printing.
See README.md for how each number was arrived at and what it is worth.

Run:
    ~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/pendant.py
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
    Kind,
    Plane,
    Pos,
    Rectangle,
    RectangleRounded,
    RegularPolygon,
    Rot,
    chamfer,
    export_step,
    export_stl,
    extrude,
    fillet,
    offset,
)

# ===========================================================================
# PARAMETERS - edit these, re-run, reprint.
# ===========================================================================

# --- The module: WeAct Studio 2.9 in, 128 x 296, four colour ---------------
# PROVISIONAL. Every one of these wants a caliper before the first print.
PCB_L, PCB_W, PCB_T = 91.8, 37.5, 1.6
GLASS_L, GLASS_W, GLASS_T = 79.0, 36.7, 1.2
GLASS_FROM_TOP = 5.5          # PCB top edge -> glass top edge
ACTIVE_L, ACTIVE_W = 66.896, 29.056
ACTIVE_FROM_TOP = 8.0         # PCB top edge -> active area top edge
MHOLE_D = 2.2                 # module's own mounting holes
MHOLE_INSET = 2.6             # hole centre, in from each PCB edge

# --machinable is read here rather than in main(), because WALL depends on it
# and every case dimension derives from WALL.
# --oak-back builds only the milled oak back plate (back_plate_oak), for the
# milled shell, so it implies --machinable; it writes nothing else.
OAK_BACK = "--oak-back" in sys.argv
MACHINABLE = "--machinable" in sys.argv or OAK_BACK

# --- Case ------------------------------------------------------------------
WALL = 3.5 if MACHINABLE else 1.8   # side walls
FRONT_T = 3.5 if MACHINABLE else 1.2
                              # front face, around the window. Milled, it is
                              # thicker: room to sand, and for 2 mm panels
BACK_T = 1.5                  # back plate
CLEAR = 0.6                   # per side, module to pocket wall
BACK_RELIEF = 3.2             # air behind the PCB for the FPC fold and ICs
FRONT_CLEAR = 2.5            # over the PCB face, for its tallest component
LIP_GAP = 0.15                # the lip stops short of the glass - never clamp it
LIP_W = 2.0                   # bezel lip, width of its seat on the glass
WIRE_SPACE = 9.0              # beyond the PCB's top edge, for the pins' turn
BOTTOM_EXIT = False           # True: cord leaves both ends, not just the top
CORNER_R = 6.0                # outer corner radius
# Milled variant only. The machine is a Makera Z1 with a 1/8 in collet, so its
# biggest cutter is 3.175 mm (~/.claude/skills/opencamlib-cam/carvera-z1/docs/handoff.md). Every inside corner is this
# radius, a little over the cutter's own, so the cutter turns the corner
# instead of stopping in it. README.md, "Machining the front shell", has the
# reasoning behind everything marked "milled".
TOOL_R = 1.7
POCKET_R = TOOL_R if MACHINABLE else 1.2
                              # INNER corner radius - deliberately not derived
                              # from CORNER_R. Printed, it has to undercut the
                              # module's own corner radius or the board will
                              # not seat. Milled, it opens up to the cutter and
                              # the dog bones below guarantee the corner.
EDGE_R = 1.2                  # round on the front outer edges

# --- Window ----------------------------------------------------------------
WIN_OVER = 0.4                # aperture larger than the active area, per side
WIN_CHAMFER = 6.0             # 45 deg corner cuts on the aperture

# --- Cord ------------------------------------------------------------------
CORD_D = 3.6                  # exit hole for one wire bundle
CORD_X = 11.0                 # exit centres, either side of the centre line
CORD_FLARE = 1.2              # funnel on the outside, so the bundle cannot chafe
CORD_RISE = 1.0               # bore centre above the parting plane

# --- Fasteners -------------------------------------------------------------
# M2 through-bolts, four off: ISO 4762 / DIN 912 socket cap, M2 x 6, with
# DIN 934 M2 nuts. The size is not a preference. The module's own mounting
# holes are 2.2 mm, so nothing larger passes through the board, and there is
# no room beside the board for a bolt column that misses it - the side wall
# is 1.8 mm printed, 3.5 mm milled, and an M3 clearance hole is 3.4.
BOLT_CLEAR_D = 2.4            # clearance for an M2 shank
BOLT_HEAD_D = 4.2             # M2 socket cap head is 3.8 across
BOLT_HEAD_H = 2.2             # ... and 2.0 tall; 0.2 of sink below flush
BOLT_RELIEF = 0.5             # somewhere for a slightly long bolt to end
NUT_AF = 4.0                  # M2 hex nut, across the flats
NUT_T = 1.6                   # ... and thick
NUT_FIT = 0.25                # added across the flats so it drops in
NUT_POCKET_T = 1.8            # pocket deeper than the nut, so the boss - not
                              # the nut - is what the board seats against.
                              # A literal, not NUT_T + 0.2: that is
                              # 1.8000000000000003, and the mirror check in
                              # fusion_pendant.py compares for equality.
BOSS_D = 7.0                  # boss round the nut trap
MILL_BOSS_D = 4.6             # milled: the boss is a plain post, no nut trap
MILL_PILOT_D = 1.6            # milled: tap M2 in metal, or let the screw cut wood
MILL_BOLT_L = 6.0             # milled: the screw this is drawn for, M2 x 6
GLASS_MARGIN = 0.25           # kept clear all round the glass, in plan
OAK_BACK_T = 2.5              # oak back plate: outer face to the parting plane.
                              # Not the printed 1.5: why, README "An oak back"
OAK_MOUTH = 0.3               # oak back: 45 deg chamfer on each counterbore mouth (README "An oak back")

# --- Inset panels, above and below the window ------------------------------
INLAY_BORDER = 3.5            # border left round each panel
INLAY_D = 2.0 if MACHINABLE else 0.5
                              # how deep the panel is sunk into the face.
                              # Milled, deep enough to take a metal plate
INLAY_R = 2.0                 # its corner radius

# --- Bead ------------------------------------------------------------------
BEAD_D, BEAD_L, BEAD_BORE = 7.0, 10.0, 3.6

# ===========================================================================
# DERIVED - the stack, back face to front face.
# ===========================================================================

# The bent-over header, not the glass, sets how deep the shell has to be: the
# ceiling clears the pins, and the bezel lip reaches back down to the glass.

Z_BACK_IN = BACK_T                        # inner face of the back plate
Z_PCB_BACK = Z_BACK_IN + BACK_RELIEF
Z_PCB_FRONT = Z_PCB_BACK + PCB_T
Z_GLASS_FRONT = Z_PCB_FRONT + GLASS_T     # the lip reaches down to here
Z_LIP = Z_GLASS_FRONT + LIP_GAP           # ... and stops just short of it
Z_INNER = Z_PCB_FRONT + FRONT_CLEAR      # general inner face of the front
Z_FRONT = Z_INNER + FRONT_T               # outer face

CASE_W = PCB_W + 2 * CLEAR + 2 * WALL
Y_PCB_BOT = WALL + CLEAR
Y_PCB_TOP = Y_PCB_BOT + PCB_L
CASE_L = Y_PCB_TOP + WIRE_SPACE + WALL

POCKET_W = PCB_W + 2 * CLEAR
POCKET_Y0, POCKET_Y1 = WALL, CASE_L - WALL

Y_ACTIVE_TOP = Y_PCB_TOP - ACTIVE_FROM_TOP
Y_ACTIVE_BOT = Y_ACTIVE_TOP - ACTIVE_L
Y_GLASS_TOP = Y_PCB_TOP - GLASS_FROM_TOP
Y_GLASS_BOT = Y_GLASS_TOP - GLASS_L

APER_W = ACTIVE_W + 2 * WIN_OVER
APER_L = ACTIVE_L + 2 * WIN_OVER
Y_APER_C = (Y_ACTIVE_TOP + Y_ACTIVE_BOT) / 2
Y_APER_TOP = Y_APER_C + APER_L / 2
Y_APER_BOT = Y_APER_C - APER_L / 2

# The two inset panels fill what is left of the face above and below the
# window, less a border all round.
INLAY_X = CASE_W / 2 - INLAY_BORDER
INLAY_TOP = (Y_APER_TOP + INLAY_BORDER, CASE_L - INLAY_BORDER)
INLAY_BOT = (INLAY_BORDER, Y_APER_BOT - INLAY_BORDER)

# The nut trap, and how long a bolt it wants. All derived, never hardcoded -
# the last version of this had a 5.0 mm pilot depth typed in, which left
# 0.30 mm of front face and then broke clean through when the inset panels
# sank it another 0.5.
NUT_CIRCUM_R = (NUT_AF + NUT_FIT) / 2 / math.cos(math.radians(30))
NUT_CEIL = Z_PCB_FRONT + NUT_POCKET_T   # the nut is pulled up against this
BOLT_TIP = NUT_CEIL + BOLT_RELIEF       # and no bolt may reach past here
BOLT_LEN = NUT_CEIL - BOLT_HEAD_H       # under-head length that just fits

# The bore sits low and opens downward onto the parting plane, so the back
# plate closes its mouth. A bore in the middle of the wall would be a roof
# with nothing under it: it droops printed and it is a cross-drill milled.
CORD_Z = Z_BACK_IN + CORD_D / 2 + CORD_RISE

# Module mounting holes, in case coordinates.
MHOLES = [
    (sx * (PCB_W / 2 - MHOLE_INSET), y)
    for y in (Y_PCB_BOT + MHOLE_INSET, Y_PCB_TOP - MHOLE_INSET)
    for sx in (-1, 1)
]

# The bezel lip's reach along the pendant.
LIP_Y0 = Y_APER_BOT - LIP_W
LIP_Y1 = Y_APER_TOP + LIP_W

# Milled: where the screw's tip gets to, and the pilot hole a little past it.
MILL_BOLT_TIP = BOLT_HEAD_H + MILL_BOLT_L
MILL_PILOT_TOP = MILL_BOLT_TIP + 1.0

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "stl")
STEP_OUT = os.path.join(HERE, "step")


# ===========================================================================
# HELPERS
# ===========================================================================


def plate(width, length, radius, y_centre, z0, z1):
    """A rounded-rectangle prism, centred on x, sitting between two z levels."""
    profile = (
        RectangleRounded(width, length, radius)
        if radius > 0
        else Rectangle(width, length)
    )
    sk = Plane.XY.offset(z0) * Pos(0, y_centre) * profile
    return extrude(sk, z1 - z0)


def octagon(width, length, cut, y_centre, z0, z1):
    """A prism whose four corners are cut at 45 degrees - the window shape."""
    sk = Plane.XY.offset(z0) * Pos(0, y_centre) * Rectangle(width, length)
    solid = extrude(sk, z1 - z0)
    if cut > 0:
        solid = chamfer(solid.edges().filter_by(Axis.Z), cut)
    return solid


def ring(outer, inner):
    return outer - inner


def swept(width, y0, y1, posts, post_r, r):
    """What a cutter of radius r can clear of a rectangle with round posts
    standing in it, as a sketch. Corners come out at r, and any gap too
    narrow for the cutter - between a post and the wall, say - stays solid.

    Built the way the cutter does it: the path of its centre first, then that
    grown by its radius.
    """
    path = Pos(0, (y0 + y1) / 2) * Rectangle(width - 2 * r, (y1 - y0) - 2 * r)
    for x, y in posts:
        path -= Pos(x, y) * Circle(post_r + r)
    out = None
    for face in path.faces():
        grown = offset(face, r, kind=Kind.ARC)
        out = grown if out is None else out + grown
    return out


def cut_between(body, sketch, z0, z1):
    return body - extrude(Plane.XY.offset(z0) * sketch, z1 - z0)


# ===========================================================================
# PARTS
# ===========================================================================


def front_shell():
    """Bezel, window, walls, cord exits and the four locating spigots."""
    body = plate(CASE_W, CASE_L, CORNER_R, CASE_L / 2, Z_BACK_IN, Z_FRONT)

    # Round the front outer edges for the skin. Do this before anything is cut
    # into the face, or the fillet has to chase the window outline too.
    # A chamfer for the milled version: a corner-round on a closed outline
    # wants a form cutter or a ball-nose pass, where a 45 degree break falls
    # out of the same end mill that cut the profile.
    top_edges = body.edges().filter_by(Plane.XY).group_by(Axis.Z)[-1]
    body = (chamfer(top_edges, EDGE_R) if MACHINABLE
            else fillet(top_edges, EDGE_R))

    # The cavity: module, plus the wire turn above it.
    body -= plate(
        POCKET_W,
        POCKET_Y1 - POCKET_Y0,
        POCKET_R,
        (POCKET_Y0 + POCKET_Y1) / 2,
        Z_BACK_IN,
        Z_INNER,
    )

    # Dog bones. A cutter of radius TOOL_R cannot reach into a sharp corner,
    # so each corner is relieved with a circle of the cutter's own radius,
    # placed on the diagonal just far enough out that it passes through the
    # theoretical sharp corner. That is what lets POCKET_R open up to the
    # cutter without the module's corners fouling.
    if MACHINABLE:
        off = TOOL_R / math.sqrt(2.0)
        for sx in (-1, 1):
            for cy, sy in ((POCKET_Y0, 1), (POCKET_Y1, -1)):
                body -= Pos(
                    sx * (POCKET_W / 2 - off), cy + sy * off, Z_BACK_IN
                ) * Cylinder(
                    TOOL_R, Z_INNER - Z_BACK_IN,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                )

    # The bezel lip - a frame that stands down onto the glass border.
    lip_outer = octagon(
        APER_W + 2 * LIP_W,
        APER_L + 2 * LIP_W,
        WIN_CHAMFER + LIP_W,
        Y_APER_C,
        Z_GLASS_FRONT + LIP_GAP,
        Z_INNER,
    )
    aperture_in_lip = octagon(
        APER_W, APER_L, WIN_CHAMFER, Y_APER_C, Z_GLASS_FRONT - 1, Z_INNER + 1
    )
    body += ring(lip_outer, aperture_in_lip)

    # The window itself, straight through the front face.
    body -= octagon(APER_W, APER_L, WIN_CHAMFER, Y_APER_C, Z_INNER, Z_FRONT + 1)

    # Nut traps. Each boss is a shoulder the board seats against, with a hex
    # pocket opening DOWNWARD out of that face: the nut drops in from inside
    # before the board goes on, and the board then holds it captive. Above it
    # a short relief, so a bolt that runs a little long ends in air instead of
    # bottoming on the pocket roof and never clamping anything.
    for x, y in MHOLES:
        body += Pos(x, y, Z_PCB_FRONT) * Cylinder(
            BOSS_D / 2, Z_INNER - Z_PCB_FRONT, align=(Align.CENTER, Align.CENTER, Align.MIN)
        )
        body -= Pos(x, y, Z_PCB_FRONT) * extrude(
            Plane.XY * RegularPolygon(NUT_CIRCUM_R, 6), NUT_POCKET_T
        )
        body -= Pos(x, y, NUT_CEIL) * Cylinder(
            BOLT_CLEAR_D / 2, BOLT_RELIEF, align=(Align.CENTER, Align.CENTER, Align.MIN)
        )

    # Cord exits. The header is bent over, so the wires leave in the board's
    # own plane and the hole sits just under the ceiling, in line with them.
    # Each hole is counterbored from the OUTSIDE, so the bundle turns against a
    # seat rather than a printed corner, and a knot or ferrule behind the land
    # takes the pendant's weight instead of the solder joints.
    walls = [(CASE_L, -1.0)] + ([(0.0, 1.0)] if BOTTOM_EXIT else [])
    for wall_y, inward in walls:
        outward_turn = 90 if inward > 0 else -90
        for sx in (-1, 1):
            for radius, length, y_at, grow in (
                (CORD_D / 2, 4 * WALL, wall_y + inward * WALL / 2, False),
                (CORD_D / 2 + CORD_FLARE, CORD_FLARE + 0.5,
                 wall_y + inward * CORD_FLARE, True),
            ):
                bore = Pos(sx * CORD_X, y_at, CORD_Z) * Rot(
                    outward_turn if grow else 90, 0, 0
                ) * Cylinder(
                    radius, length,
                    align=(Align.CENTER, Align.CENTER,
                           Align.MIN if grow else Align.CENTER),
                )
                body -= bore
                # The slot below it, down to the parting plane. This is what
                # makes the passage open rather than a bore with a roof.
                bb = bore.bounding_box()
                body -= Pos(
                    sx * CORD_X,
                    (bb.min.Y + bb.max.Y) / 2,
                    (Z_BACK_IN + CORD_Z) / 2,
                ) * Box(2 * radius, bb.size.Y, CORD_Z - Z_BACK_IN)

    # Two inset panels, above and below the window, each with a border all
    # round. Bare pockets - they are there to take paint or an inlay later.
    for y0, y1 in (INLAY_TOP, INLAY_BOT):
        body -= plate(2 * INLAY_X, y1 - y0, INLAY_R, (y0 + y1) / 2,
                      Z_FRONT - INLAY_D, Z_FRONT + 1)

    return body


def front_shell_milled():
    """The front shell as a 3.175 mm cutter leaves it. Every pocket opens
    straight up or straight down, every floor is flat, and no inside corner is
    tighter than TOOL_R.

    It differs from front_shell() in more than its corners - see README.md,
    "Machining the front shell" - so it is its own function, and nothing in
    here touches the printed shell.
    """
    up = (Align.CENTER, Align.CENTER, Align.MIN)
    body = plate(CASE_W, CASE_L, CORNER_R, CASE_L / 2, Z_BACK_IN, Z_FRONT)
    top_edges = body.edges().filter_by(Plane.XY).group_by(Axis.Z)[-1]
    body = chamfer(top_edges, EDGE_R)

    # Up to the board's face: the whole pocket, and a dog bone at each corner
    # so that a square board corner seats.
    body -= plate(POCKET_W, POCKET_Y1 - POCKET_Y0, POCKET_R,
                  (POCKET_Y0 + POCKET_Y1) / 2, Z_BACK_IN, Z_PCB_FRONT)
    off = TOOL_R / math.sqrt(2.0)
    for sx in (-1, 1):
        for cy, sy in ((POCKET_Y0, 1), (POCKET_Y1, -1)):
            body -= Pos(sx * (POCKET_W / 2 - off), cy + sy * off, Z_BACK_IN
                        ) * Cylinder(TOOL_R, Z_PCB_FRONT - Z_BACK_IN, align=up)

    # Past the board's face the four posts stand in the way. Over the glass
    # the pocket stops at the lip's level right across; only the two ends,
    # where the board's taller parts are, go on to full depth. So there is no
    # thin lip, and no narrow channel beside one.
    post_r = MILL_BOSS_D / 2
    body = cut_between(
        body, swept(POCKET_W, POCKET_Y0, POCKET_Y1, MHOLES, post_r, TOOL_R),
        Z_PCB_FRONT - 0.01, Z_LIP)
    for y0, y1 in ((POCKET_Y0, LIP_Y0), (LIP_Y1, POCKET_Y1)):
        body = cut_between(
            body, swept(POCKET_W, y0, y1, MHOLES, post_r, TOOL_R),
            Z_LIP - 0.01, Z_INNER)

    # The window, with the corners the cutter will give it anyway.
    window = octagon(APER_W, APER_L, WIN_CHAMFER, Y_APER_C, Z_LIP - 1, Z_FRONT + 1)
    body -= fillet(window.edges().filter_by(Axis.Z), TOOL_R)

    # A pilot hole in each post, in place of the printed shell's nut trap.
    for x, y in MHOLES:
        body -= Pos(x, y, Z_PCB_FRONT) * Cylinder(
            MILL_PILOT_D / 2, MILL_PILOT_TOP - Z_PCB_FRONT, align=up)

    # Cord exits: a flat-bottomed slot through the wall, and a scallop on the
    # outside where the bundle turns. Both are open to the parting plane.
    walls = [(CASE_L, -1.0)] + ([(0.0, 1.0)] if BOTTOM_EXIT else [])
    flare_r = CORD_D / 2 + CORD_FLARE
    for wall_y, inward in walls:
        for sx in (-1, 1):
            body -= Pos(sx * CORD_X, wall_y + inward * WALL / 2, Z_BACK_IN) * Box(
                CORD_D, 4 * WALL, CORD_Z + CORD_D / 2 - Z_BACK_IN, align=up)
            body -= Pos(sx * CORD_X, wall_y - inward * (flare_r - CORD_FLARE),
                        Z_BACK_IN) * Cylinder(
                flare_r, CORD_Z + flare_r - Z_BACK_IN, align=up)

    for y0, y1 in (INLAY_TOP, INLAY_BOT):
        body -= plate(2 * INLAY_X, y1 - y0, INLAY_R, (y0 + y1) / 2,
                      Z_FRONT - INLAY_D, Z_FRONT + 1)

    return body


def back_plate():
    """Plain plate, four countersunk screws, standoffs that clamp the PCB."""
    body = plate(CASE_W, CASE_L, CORNER_R, CASE_L / 2, 0, Z_BACK_IN)

    # A rib that drops into the shell, so the plate cannot slide before the
    # screws are in.
    rib_o = plate(
        POCKET_W - 0.3,
        POCKET_Y1 - POCKET_Y0 - 0.3,
        POCKET_R,
        (POCKET_Y0 + POCKET_Y1) / 2,
        Z_BACK_IN,
        Z_BACK_IN + 0.6,
    )
    rib_i = plate(
        POCKET_W - 0.3 - 1.6,
        POCKET_Y1 - POCKET_Y0 - 0.3 - 1.6,
        max(0.5, POCKET_R - 0.8),
        (POCKET_Y0 + POCKET_Y1) / 2,
        Z_BACK_IN - 1,
        Z_BACK_IN + 2,
    )
    body += ring(rib_o, rib_i)

    for x, y in MHOLES:
        standoff = Pos(x, y, Z_BACK_IN) * Cylinder(
            BOSS_D / 2, BACK_RELIEF, align=(Align.CENTER, Align.CENTER, Align.MIN)
        )
        if MACHINABLE:
            # As drawn the standoffs are wider than the gap to the pocket wall
            # and stand 0.3 mm inside it. Trimmed here to the rib's outline.
            standoff &= plate(POCKET_W - 0.3, POCKET_Y1 - POCKET_Y0 - 0.3, POCKET_R,
                              (POCKET_Y0 + POCKET_Y1) / 2, Z_BACK_IN - 1, Z_PCB_BACK + 1)
        body += standoff
        body -= Pos(x, y, -1) * Cylinder(
            BOLT_CLEAR_D / 2, Z_PCB_BACK + 2, align=(Align.CENTER, Align.CENTER, Align.MIN)
        )
        # The counterbore is deeper than the plate, on purpose: it carries on
        # into the standoff behind it, which is where the material is. That is
        # what lets a 1.5 mm plate swallow a 2 mm cap head without the case
        # getting any thicker.
        body -= Pos(x, y, -0.01) * Cylinder(
            BOLT_HEAD_D / 2, BOLT_HEAD_H + 0.01,
            align=(Align.CENTER, Align.CENTER, Align.MIN)
        )

    return body


def back_plate_oak():
    """The back plate for the milled shell, milled from oak (Kai, 2026-12-13).

    The printed MACHINABLE back_plate() with three changes, each argued in
    README.md, "An oak back for the milled shell": the slab is OAK_BACK_T
    thick and grows outward, so the parting plane, the standoffs and the head
    seat stay where they were and the screw is still M2 x 6; the rib is left
    off, because the trimmed standoffs already locate the plate in the pocket;
    and the outer edge has the front's EDGE_R chamfer. Every shape opens
    straight up or straight down and the standoffs are convex, so this is
    the solid a 3.175 cutter leaves.
    """
    up = (Align.CENTER, Align.CENTER, Align.MIN)
    z_out = Z_BACK_IN - OAK_BACK_T
    body = plate(CASE_W, CASE_L, CORNER_R, CASE_L / 2, z_out, Z_BACK_IN)
    body = chamfer(body.edges().filter_by(Plane.XY).group_by(Axis.Z)[0], EDGE_R)
    keep = plate(POCKET_W - 0.3, POCKET_Y1 - POCKET_Y0 - 0.3, POCKET_R,
                 (POCKET_Y0 + POCKET_Y1) / 2, Z_BACK_IN - 1, Z_PCB_BACK + 1)
    for x, y in MHOLES:
        body += (Pos(x, y, Z_BACK_IN) * Cylinder(BOSS_D / 2, BACK_RELIEF, align=up)) & keep
        body -= Pos(x, y, z_out - 1) * Cylinder(BOLT_CLEAR_D / 2, Z_PCB_BACK - z_out + 2, align=up)
        # Head seat at BOLT_HEAD_H, as printed: the bore just starts further out.
        body -= Pos(x, y, z_out - 0.01) * Cylinder(BOLT_HEAD_D / 2, BOLT_HEAD_H - z_out + 0.01, align=up)
        body -= Pos(x, y, z_out - 0.01) * Cone(BOLT_HEAD_D / 2 + OAK_MOUTH + 0.01, BOLT_HEAD_D / 2,
                                                OAK_MOUTH + 0.01, align=up)
    return body


def write_oak_back(solid):
    """--oak-back: export back_plate_oak() and the numbers its CAM reads
    (hardware/cnc/pendant_back_oak), touching no other file."""
    import json

    z_out = Z_BACK_IN - OAK_BACK_T
    problems = []
    if OAK_BACK_T - EDGE_R < 0.5:
        problems.append(f"chamfer leaves {OAK_BACK_T - EDGE_R:.2f} of edge")
    if BOLT_HEAD_H - z_out < 2.0 + 0.2:
        problems.append("counterbore too shallow for a 2.0 cap head")
    if MILL_BOLT_TIP - Z_PCB_FRONT < 1.8:
        problems.append("screw thread in the post under 1.8")
    if problems:
        raise SystemExit("oak back: " + "; ".join(problems))
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(STEP_OUT, exist_ok=True)
    step_path = os.path.join(STEP_OUT, "pendant_back_oak.step")
    stl_path = os.path.join(OUT, "pendant_back_oak.stl")
    export_step(solid, step_path)
    export_stl(on_the_bed(solid, False), stl_path)
    numbers = dict(
        case_w=CASE_W, case_l=CASE_L, corner_r=CORNER_R, edge=EDGE_R,
        z_out=z_out, z_part=Z_BACK_IN, z_standoff=Z_PCB_BACK, slab_t=OAK_BACK_T,
        holes=MHOLES, clear_d=BOLT_CLEAR_D, head_d=BOLT_HEAD_D, z_head=BOLT_HEAD_H,
        standoff_r=BOSS_D / 2, mouth=OAK_MOUTH,
        keep=dict(w=POCKET_W - 0.3, l=POCKET_Y1 - POCKET_Y0 - 0.3, r=POCKET_R,
                  yc=(POCKET_Y0 + POCKET_Y1) / 2),
        pocket=dict(w=POCKET_W, y0=POCKET_Y0, y1=POCKET_Y1, r=POCKET_R),
        screw="M2 x 6 socket cap, ISO 4762", screw_tip=MILL_BOLT_TIP,
        thread_in_post=round(MILL_BOLT_TIP - Z_PCB_FRONT, 3), z_pilot=MILL_PILOT_TOP,
        z_front=Z_FRONT, volume_cm3=round(solid.volume / 1000, 4),
    )
    json_path = os.path.join(STEP_OUT, "pendant_back_oak.json")
    with open(json_path, "w") as fh:
        json.dump(numbers, fh, indent=1)
    bb = solid.bounding_box()
    print(f"pendant_back_oak {bb.size.X:6.2f} x {bb.size.Y:6.2f} x {bb.size.Z:6.2f} mm"
          f"   {solid.volume / 1000:7.2f} cm3   -> "
          + ", ".join(os.path.relpath(p, HERE) for p in (step_path, stl_path, json_path)))
    print(f"case with it {CASE_W:.1f} x {CASE_L:.1f} x {Z_FRONT - z_out:.1f} mm; screw M2 x 6, "
          f"head {BOLT_HEAD_H - z_out - 2.0:.1f} under the outer face, "
          f"{MILL_BOLT_TIP - Z_PCB_FRONT:.1f} of thread in each post")


def bead():
    """Cord bead. The bore takes one wire bundle; print two."""
    b = Cylinder(BEAD_D / 2, BEAD_L, align=(Align.CENTER, Align.CENTER, Align.MIN))
    b = fillet(b.edges().filter_by(Plane.XY), 1.4)
    b -= Pos(0, 0, -1) * Cylinder(
        BEAD_BORE / 2, BEAD_L + 2, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    return b


# ===========================================================================
# BUILD
# ===========================================================================

# Each part, and whether it has to be turned over to lie in its print
# orientation. The models are built in the assembled frame - that is what makes
# the previews and the Fusion components line up - but an STL is exported lying
# the way it prints, skin on the bed, same rule as the headband.
#   front  modelled face up, so it turns over: printed face down the pocket
#          opens upward and the bosses, spigots and lip all grow off the face
#          below them. Left as modelled it would print pocket down, and the
#          whole inner ceiling becomes an overhang.
#   back   modelled outer face down already.
#   bead   stands on its end either way.
PARTS = {
    "pendant_front": (front_shell_milled if MACHINABLE else front_shell, True),
    "pendant_back": (back_plate, False),
    "pendant_bead": (bead, False),
}


def on_the_bed(solid, flip):
    """Turn the part over if it needs it, then drop it onto z = 0."""
    if flip:
        solid = Rot(180, 0, 0) * solid
    bb = solid.bounding_box()
    return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * solid


def check_mirror():
    """fusion_pendant.py keeps its own copy of the parameters, because Fusion's
    interpreter has no build123d. Fail loudly if the two have drifted."""
    import ast

    # The Fusion model mirrors the PRINTED variant. --machinable deliberately
    # diverges from it (thicker walls, chamfer instead of round), so comparing
    # the two there would report drift that is the whole point.
    if MACHINABLE:
        return

    path = os.path.join(HERE, "fusion_pendant.py")
    if not os.path.exists(path):
        return
    src = open(path).read()
    try:
        after = src.split("# === PARAMS", 1)[1].split("\n", 1)[1]
        block = after.split("# === END PARAMS", 1)[0]
    except IndexError:
        raise SystemExit("fusion_pendant.py has lost its PARAMS markers")

    theirs = {}
    for node in ast.parse(block).body:
        if not isinstance(node, ast.Assign):
            continue
        value = ast.literal_eval(node.value)
        target = node.targets[0]
        names = (
            [e.id for e in target.elts] if isinstance(target, ast.Tuple) else [target.id]
        )
        values = value if isinstance(value, tuple) else (value,)
        theirs.update(dict(zip(names, values)))

    mine = globals()
    bad = [
        (k, v, mine[k]) for k, v in theirs.items() if k in mine and mine[k] != v
    ]
    missing = [k for k in theirs if k not in mine]
    if bad or missing:
        for k, v, m in bad:
            print(f"  DRIFT {k}: fusion_pendant.py {v}, pendant.py {m}")
        for k in missing:
            print(f"  DRIFT {k}: in fusion_pendant.py only")
        raise SystemExit("parameters have drifted - mirror them and re-run")


def check_geometry():
    """The handful of clearances that a parameter edit can silently break."""
    problems = []

    # Milled, the lip runs right across the pocket on purpose: it is above
    # the glass everywhere, so how far it reaches sideways no longer matters.
    lip_x = APER_W / 2 + LIP_W
    if lip_x > GLASS_W / 2 and not MACHINABLE:
        problems.append(f"bezel lip reaches x={lip_x:.2f}, past the glass edge "
                        f"at {GLASS_W / 2:.2f}")
    lip_top = Y_APER_C + APER_L / 2 + LIP_W
    lip_bot = Y_APER_C - APER_L / 2 - LIP_W
    if lip_top > Y_GLASS_TOP or lip_bot < Y_GLASS_BOT:
        problems.append(f"bezel lip spans y {lip_bot:.2f}..{lip_top:.2f}, "
                        f"past the glass at {Y_GLASS_BOT:.2f}..{Y_GLASS_TOP:.2f}")

    # The bosses stand in the same z band as the glass, so they have to miss
    # it in plan or they jam the module.
    boss_r = (MILL_BOSS_D if MACHINABLE else BOSS_D) / 2
    for x, y in MHOLES:
        if abs(x) + boss_r > GLASS_W / 2 and Y_GLASS_BOT < y < Y_GLASS_TOP:
            problems.append(f"boss at ({x:.1f}, {y:.1f}) fouls the glass")
        # The same test done properly: the boss's whole circle against the
        # glass's whole rectangle, not its centre against the glass's ends.
        dx = max(abs(x) - GLASS_W / 2, 0.0)
        dy = max(Y_GLASS_BOT - y, y - Y_GLASS_TOP, 0.0)
        gap = math.hypot(dx, dy) - boss_r
        if MACHINABLE and gap < GLASS_MARGIN:
            problems.append(f"post at ({x:.1f}, {y:.1f}) is {gap:.2f} mm from the glass")
        elif gap < 0:
            # Not fatal for the printed shell: the glass position is one of
            # the provisional numbers, and a print is cheap to try.
            print(f"  WARN boss at ({x:.1f}, {y:.1f}) overlaps the glass by {-gap:.2f} mm "
                  f"by these numbers - measure GLASS_FROM_TOP and MHOLE_INSET")
    # The back plate's standoffs are the same diameter and drop into the pocket.
    for x, y in MHOLES:
        into = max(abs(x) + BOSS_D / 2 - POCKET_W / 2,
                   POCKET_Y0 - (y - BOSS_D / 2), (y + BOSS_D / 2) - POCKET_Y1)
        if into > 0 and not MACHINABLE:
            print(f"  WARN back plate standoff at ({x:.1f}, {y:.1f}) stands {into:.2f} mm "
                  f"inside the shell's wall - see README, Known limits")
        # A boss merging into the side wall is fine - it is all one part. A
        # nut trap close to the OUTSIDE is not: that is the skin you would
        # burst when you pull the bolt up.
        skin = CASE_W / 2 - (abs(x) + NUT_CIRCUM_R)
        if skin < 1.2 and not MACHINABLE:
            problems.append(f"nut trap at ({x:.1f}, {y:.1f}) leaves {skin:.2f} mm "
                            f"of skin to the outside")

    if CORD_Z + CORD_D / 2 + CORD_FLARE > Z_INNER:
        problems.append(f"cord funnel reaches z {CORD_Z + CORD_D / 2 + CORD_FLARE:.2f}, "
                        f"through the chamber ceiling at {Z_INNER:.2f}")
    if CORD_Z - CORD_D / 2 < Z_BACK_IN:
        problems.append("cord bore dips below the parting plane - the back "
                        "plate cannot close it")
    if 2 * CORD_X + CORD_D + 2 * CORD_FLARE > POCKET_W:
        problems.append("cord exits and their funnels overlap the pocket walls")
    # What the counterbore leaves is the land a knot bears on - the only thing
    # standing between the pendant's weight and the header's solder joints.
    if WALL - CORD_FLARE < 0.5:
        problems.append(f"cord counterbore leaves {WALL - CORD_FLARE:.2f} mm of "
                        f"land for the knot to bear on")

    # A rounded pocket corner cuts material INWARD, so a board with squarer
    # corners than the pocket fouls before it seats - which is what the first
    # print did, with POCKET_R at 4.2. Check the worst case: a perfectly
    # square board corner must still fall inside the pocket's arc.
    if MACHINABLE:
        # The dog bone is centred so its own circle passes through the sharp
        # corner, so anything square or rounder clears by construction.
        cx = POCKET_W / 2 - TOOL_R / math.sqrt(2.0)
        cy = POCKET_Y0 + TOOL_R / math.sqrt(2.0)
        radius = TOOL_R
    else:
        cx = POCKET_W / 2 - POCKET_R
        cy = POCKET_Y0 + POCKET_R
        radius = POCKET_R
    reach = math.hypot(PCB_W / 2 - cx, Y_PCB_BOT - cy)
    if reach > radius:
        problems.append(
            f"pocket corner R{radius} leaves a square board corner "
            f"{reach - radius:.2f} mm proud of the arc - it will not seat")

    if FRONT_T - INLAY_D < 0.6:
        problems.append(f"front face is {FRONT_T - INLAY_D:.2f} mm under the "
                        f"inset panels - too thin")
    for name, (y0, y1) in (("top", INLAY_TOP), ("bottom", INLAY_BOT)):
        if y1 - y0 < 2 * INLAY_R + 1.0:
            problems.append(f"{name} inset panel is only {y1 - y0:.2f} mm tall")
    if MACHINABLE:
        # No nut traps, so none of the nut checks below apply. What matters
        # instead: enough thread, and the pilot not coming out through a panel.
        if MILL_BOLT_TIP - Z_PCB_FRONT < 1.8:
            problems.append(f"screw has only {MILL_BOLT_TIP - Z_PCB_FRONT:.2f} mm of thread in the post")
        if Z_FRONT - INLAY_D - MILL_PILOT_TOP < 1.0:
            problems.append(f"pilot hole stops {Z_FRONT - INLAY_D - MILL_PILOT_TOP:.2f} mm "
                            f"under the inset panel")
        if (MILL_BOSS_D - MILL_PILOT_D) / 2 < 1.2:
            problems.append("post wall round the pilot hole is under 1.2 mm")
        if problems:
            for p in problems:
                print("  CLASH", p)
            raise SystemExit("geometry checks failed")
        return

    # The bolt has to reach right through the nut, and stop before the face.
    if BOLT_TIP > Z_INNER:
        problems.append(f"bolt relief reaches z {BOLT_TIP:.2f}, past the inner "
                        f"face at {Z_INNER:.2f} - it would show on the front")
    if NUT_POCKET_T < NUT_T + 0.1:
        problems.append(f"nut pocket {NUT_POCKET_T:.2f} mm for a {NUT_T:.2f} mm "
                        f"nut - the nut, not the boss, would seat the board")
    if BOSS_D / 2 - NUT_CIRCUM_R < 1.0:
        problems.append(f"boss leaves {BOSS_D / 2 - NUT_CIRCUM_R:.2f} mm of wall "
                        f"round the nut trap")
    if BOLT_HEAD_H > BACK_T + BACK_RELIEF - 1.5:
        problems.append(f"bolt counterbore {BOLT_HEAD_H:.2f} mm deep would leave "
                        f"too little standoff above it")

    if problems:
        for p in problems:
            print("  CLASH", p)
        raise SystemExit("geometry checks failed")


def report_stack():
    """Where every millimetre of the case's thickness goes.

    Worth printing on every run, because the intuition that the screen is what
    sets the depth is wrong: the glass is only GLASS_T of FRONT_CLEAR, and what
    pins the ceiling is the tallest component standing proud of the PCB face.
    """
    rows = [
        ("back plate", BACK_T),
        ("relief behind the PCB", BACK_RELIEF),
        ("PCB", PCB_T),
        ("over the PCB face (glass is %.1f of it)" % GLASS_T, FRONT_CLEAR),
        ("front face", FRONT_T),
    ]
    print("thickness, back to front")
    for label, v in rows:
        print(f"  {v:5.2f}  {label}")
    print(f"  {Z_FRONT:5.2f}  total")
    slack = FRONT_CLEAR - (GLASS_T + LIP_GAP)
    print(f"components on the PCB face hold the ceiling {slack:.2f} mm above the "
          f"glass.\n  FRONT_CLEAR floors at {GLASS_T + LIP_GAP:.2f}, where the glass "
          f"itself would be the tallest\n  thing on that face. It is not - measured "
          f"2.0-2.5 on 2026-11-24.")
    print()


def write_mill_numbers(volume):
    """The handful of numbers a CAM script needs to find its way round the
    milled shell, written beside the STEP so the two cannot drift apart."""
    import json

    numbers = dict(
        case_w=CASE_W, case_l=CASE_L, corner_r=CORNER_R, wall=WALL,
        z_part=Z_BACK_IN, z_board=Z_PCB_FRONT, z_lip=Z_LIP, z_ceiling=Z_INNER,
        z_front=Z_FRONT, edge=EDGE_R, panel_d=INLAY_D,
        pocket_w=POCKET_W, pocket_y0=POCKET_Y0, pocket_y1=POCKET_Y1,
        cord_x=CORD_X, cord_d=CORD_D, cord_flare=CORD_FLARE,
        z_slot=CORD_Z + CORD_D / 2, z_scallop=CORD_Z + CORD_D / 2 + CORD_FLARE,
        holes=MHOLES, pilot_d=MILL_PILOT_D, z_pilot=MILL_PILOT_TOP,
        tool_r=TOOL_R, volume_cm3=round(volume / 1000, 4),
        aperture=(APER_W, APER_L, Y_APER_C),
        panels=[(-INLAY_X, y0, INLAY_X, y1) for y0, y1 in (INLAY_BOT, INLAY_TOP)],
        panel_r=INLAY_R,
    )
    path = os.path.join(STEP_OUT, "pendant_front_machinable.json")
    with open(path, "w") as fh:
        json.dump(numbers, fh, indent=1)
    return os.path.relpath(path, HERE)


def main():
    check_mirror()
    check_geometry()
    if OAK_BACK:
        write_oak_back(back_plate_oak())
        return
    os.makedirs(OUT, exist_ok=True)
    report_stack()
    print(f"case   {CASE_W:.1f} x {CASE_L:.1f} x {Z_FRONT:.1f} mm"
          + ("   [MACHINABLE variant]" if MACHINABLE else ""))
    print(f"window {APER_W:.1f} x {APER_L:.1f} mm, {WIN_CHAMFER:.0f} mm corner cuts")
    print(f"module pocket {POCKET_W:.1f} x {POCKET_Y1 - POCKET_Y0:.1f} mm, "
          f"{CLEAR:.2f} mm per side")
    print()
    os.makedirs(STEP_OUT, exist_ok=True)
    for name, (fn, flip) in PARTS.items():
        solid = fn()
        bb = solid.bounding_box()
        written = []
        if name == "pendant_front":
            front_volume = solid.volume

        # STEP in the assembled frame, which is what CAM wants: the part sits
        # where it sits in the product, and the machinist picks the setup.
        # Only the front shell differs between the two variants, so only it
        # gets a second file - two identical STEPs beside each other is an
        # invitation to machine the wrong one.
        if MACHINABLE and name == "pendant_bead":
            continue
        suffix = "_machinable" if MACHINABLE else ""
        step_path = os.path.join(STEP_OUT, f"{name}{suffix}.step")
        export_step(solid, step_path)
        written.append(os.path.relpath(step_path, HERE))

        # STL lying the way it prints. The milled variant gets them too: its
        # back plate is printed, and so is one front, to try the module in
        # before any stock is cut.
        stl_path = os.path.join(OUT, f"{name}{suffix}.stl")
        export_stl(on_the_bed(solid, flip), stl_path)
        written.append(os.path.relpath(stl_path, HERE))

        print(f"{name:<16} {bb.size.X:6.2f} x {bb.size.Y:6.2f} x {bb.size.Z:6.2f} mm"
              f"   {solid.volume / 1000:7.2f} cm3   -> {', '.join(written)}")
    if MACHINABLE:
        print("numbers for CAM  ->", write_mill_numbers(front_volume))


if __name__ == "__main__":
    main()
