#!/usr/bin/env python3
"""
Test caps for the ear-clip electrode (REF_BUS, left earlobe - netlist section 6).

Four things get written:

    ear_electrode_ref   the electrode as modelled. Not for printing - hold the
                        real one against the preview and check the outline
                        before trusting any cap.
    ear_cap_left        one cap at CLEAR, the wire notch on +x
    ear_cap_right       the same, the notch on -x (the clips mirror)
    ear_cap_ladder      four caps, 0.15 / 0.25 / 0.35 / 0.45 mm, each marked
                        with that many notches across the rim (MARK) so they
                        can be told apart after they come off the plate

The cap is a tray: closed over the sloped back and the rim, open on the flat
contact face, with a notch in the side wall where the wire leaves. The
electrode presses in through the open face, so the notch does not have to run
out to an edge.

COORDINATES
    x  across the electrode, 0 on its centre line
    y  along it, 0 at the crown of the circular head, +y toward the tail
    z  through it, 0 on the flat contact face, +z into the cap

WHERE THE NUMBERS CAME FROM - read this before changing any of them.
See README.md. Half are Kai's calipers and half are scaled off a product
photograph; TAB_W and WIRE_Y in particular are photograph-derived.

Run:
    ~/.local/share/crown-cad/bin/python -I hardware/cad/ear_cap/ear_cap.py
"""

from __future__ import annotations

import math
import os

from build123d import (
    Align,
    Axis,
    Box,
    Circle,
    Cylinder,
    Plane,
    Pos,
    Rectangle,
    Rot,
    export_stl,
    extrude,
    fillet,
)

# ===========================================================================
# THE ELECTRODE
# ===========================================================================

HEAD_D = 16.3        # calipered
TOTAL_L = 28.7       # calipered
TAB_W = 11.0         # photograph, confirmed 2026-11-24 - see README
TAB_STRAIGHT = 10.7  # calipered; the straight run of the tab, a cross-check
T_HEAD = 3.5         # calipered; the thin end (Kai, 2026-12-01 - README, "Taper reversed")
T_TAIL = 5.0         # calipered; the thick end. Either way round builds
NECK_R = 2.5         # blend where the tab meets the head

WIRE_D = 2.3         # PHOTOGRAPH
WIRE_Y = TOTAL_L - 4.0   # PHOTOGRAPH: centre of the wire where it leaves
WIRE_SIDE = +1       # +1 = leaves the +x edge, -1 = the -x edge

# ===========================================================================
# THE CAP
# ===========================================================================

WALL = 1.2
FLOOR = 0.8          # material over the electrode's back, at each end

# The back is a crowned curve, not a flat plate and not a flat ramp. The
# first print had a constant-height outside with only the cavity tapered,
# so it came off the plate as a slab and sat on the ear like one.
#
# BACK_CROWN is how far the curve stands proud of the straight line between
# its two ends. It must stay above 0: back_arc() divides by it, so 0 does
# not give the flat ramp back - README, "Known limits". Too much and the back stops
# falling the whole way, which is the slab again with a bump on it. The
# limit is not half the fall - the chord is tilted, so the circle's high
# point sits off the middle, toward the thick end. check_back() tests the
# actual high point instead of guessing at it.
BACK_CROWN = 0.35
EDGE_R = 0.8         # NOT APPLIED: nothing uses it, the top edges are sharp - README, "Known limits"
CLEAR = 0.15         # settled 2026-11-24: the ladder's smallest fits
LADDER = (0.15, 0.25, 0.35, 0.45)
LADDER_GAP = 4.0     # between caps on the ladder plate
SLOT_EXTRA = 1.4     # the wire notch, wider than the wire itself
# How each cap says which clearance it is.
#   "rim"  notches cut across the rim at the head end. Hidden against the
#          electrode in use, so the visible face stays unbroken.
#   "top"  raised dots on the closed face - legible, but they spoil the face.
#          Broken since the back was crowned: the dots float - README.
#   "none" nothing. The four are then indistinguishable off the plate, so
#          print and fit them one at a time.
MARK = "rim"
MARK_W, MARK_D, MARK_PITCH = 0.7, 0.6, 1.5
DOT_D, DOT_H, DOT_PITCH = 1.3, 0.6, 2.4

TAB_START = HEAD_D / 2          # the tab is drawn from the head's centre and
                                # the overlap is swallowed by the union
TAPER = math.degrees(math.asin((T_HEAD - T_TAIL) / TOTAL_L))

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "stl")


def outline(grow=0.0):
    """Plan shape of the electrode, optionally offset outward by `grow`."""
    head = Pos(0, HEAD_D / 2) * Circle(HEAD_D / 2 + grow)
    # A true stadium: RectangleRounded cannot do one, because it insists both
    # sides exceed twice the radius and here the radius IS half the width.
    r = TAB_W / 2 + grow
    y_tip = TOTAL_L + grow - r
    tab = Pos(0, (TAB_START + y_tip) / 2) * Rectangle(
        TAB_W + 2 * grow, y_tip - TAB_START
    )
    return head + tab + Pos(0, y_tip) * Circle(r)


def electrode(grow=0.0):
    """The electrode solid: flat face on z=0, back sloping T_HEAD -> T_TAIL.

    `grow` inflates it in plan and in thickness, which is how the cap's cavity
    is made - offsetting a finished solid is far more fragile than rebuilding
    it one clearance larger.
    """
    solid = extrude(outline(grow), max(T_HEAD, T_TAIL) + grow)

    # Shave the back to the taper. Rotating a big box about x puts its
    # underside on the ramp; everything above it goes. Centred in y so the
    # ramp also runs out past the head's crown - README, "Taper reversed".
    big = 4 * TOTAL_L
    solid -= Pos(0, 0, T_HEAD + grow) * Rot(-TAPER, 0, 0) * Box(
        big, big, big, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )

    # Blend the tab into the head. The junction sits where the tab's straight
    # side cuts the circle; solve for it rather than eyeballing, so the fillet
    # still lands if a dimension changes.
    r, half = HEAD_D / 2 + grow, TAB_W / 2 + grow
    if r > half:
        y_j = HEAD_D / 2 + math.sqrt(r * r - half * half)
        edges = [
            e for e in solid.edges().filter_by(Axis.Z)
            if abs(abs(e.center().X) - half) < 0.6 and abs(e.center().Y - y_j) < 0.9
        ]
        if edges:
            solid = fillet(edges, NECK_R)
    return solid


def back_arc(clear):
    """The circle the cap's back is cut from: centre, radius, end heights.

    Through (y=0, Ho) and (y=TOTAL_L, Ht), standing BACK_CROWN proud of the
    line between them. Derived rather than drawn, so the back still lands on
    the electrode if a thickness changes.
    """
    ho = T_HEAD + clear + FLOOR
    ht = T_TAIL + clear + FLOOR
    dy, dz = TOTAL_L, ht - ho
    chord = math.hypot(dy, dz)
    s = BACK_CROWN
    r = (chord * chord / 4.0 + s * s) / (2.0 * s)
    my, mz = dy / 2.0, (ho + ht) / 2.0
    ny, nz = -dz / chord, dy / chord          # normal, pointing +z
    cy, cz = my - (r - s) * ny, mz - (r - s) * nz
    return cy, cz, r, ho, ht


def cap(clear=CLEAR, dots=0, wire_side=WIRE_SIDE):
    """A tray over the electrode, open on the contact face.

    The back is a crowned curve running from T_HEAD to T_TAIL, not a flat
    lid. The first print had the cavity tapered and the outside constant,
    which came off the plate as a slab and sat on the ear like one.
    """
    cy, cz, r, ho, ht = back_arc(clear)
    height = max(ho, ht) + BACK_CROWN + 1.0   # tall enough to be cut back
    body = extrude(outline(clear + WALL), height)

    # Keep what is inside the arc's circle; everything above it goes.
    body &= Pos(0, cy, cz) * Rot(0, 90, 0) * Cylinder(
        r, 8 * TOTAL_L, align=(Align.CENTER, Align.CENTER, Align.CENTER))

    body -= electrode(clear)

    # The wire notch, through the side wall only.
    slot_w = WIRE_D + SLOT_EXTRA
    x0 = TAB_W / 2 - 0.5
    body -= Pos(
        wire_side * (x0 + (WALL + clear + 1.5) / 2 + 0.5), WIRE_Y, -0.5
    ) * Box(
        WALL + clear + 2.5, slot_w, height + 1,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )

    # Count the clearance, the way the headband coupon does - four caps that
    # differ by 0.1 mm are otherwise indistinguishable once they are off the
    # plate. Where the count goes is MARK; see the parameter block.
    if MARK == "top":
        for i in range(dots):
            y = HEAD_D / 2 - (dots - 1) * DOT_PITCH / 2 + i * DOT_PITCH
            body += Pos(0, y, height) * Cylinder(
                DOT_D / 2, DOT_H, align=(Align.CENTER, Align.CENTER, Align.MIN)
            )
    elif MARK == "rim":
        # Across the rim at the crown of the head, cut rather than raised:
        # a gap in a wall prints cleaner than a bump on one.
        rim_y = -clear - WALL / 2          # middle of the rim band at the crown
        rim_t = clear + WALL + 1.0
        for i in range(dots):
            x = -(dots - 1) * MARK_PITCH / 2 + i * MARK_PITCH
            body -= Pos(x, rim_y, -0.1) * Box(
                MARK_W, rim_t, MARK_D + 0.1,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
    return body


def ladder():
    """The four clearances, side by side, on one plate."""
    pitch = TAB_W + 2 * (max(LADDER) + WALL) + LADDER_GAP
    out = None
    for i, c in enumerate(LADDER):
        one = Pos((i - (len(LADDER) - 1) / 2) * pitch, 0, 0) * cap(c, dots=i + 1)
        out = one if out is None else out + one
    return out


PARTS = {
    "ear_electrode_ref": lambda: electrode(0.0),
    # One per ear. The clips mirror, so the wire leaves the other side.
    "ear_cap_left": lambda: cap(CLEAR, dots=0, wire_side=+1),
    "ear_cap_right": lambda: cap(CLEAR, dots=0, wire_side=-1),
    # The fit is settled at CLEAR, so this is reference now, not a thing to
    # print again - keep it for the next electrode, not for this one.
    "ear_cap_ladder": ladder,
}


def check_back(clear=CLEAR):
    """The curved back has to keep its floor over the electrode, end to end,
    and it has to actually be curved - a silent zero crown would put the
    slab straight back."""
    cy, cz, r, ho, ht = back_arc(clear)
    problems = []
    if abs(ho - ht) < 1.0:
        problems.append(f"back only falls {abs(ho - ht):.2f} mm end to end")
    worst = (99.0, None)
    for i in range(41):
        y = TOTAL_L * i / 40.0
        back = cz + math.sqrt(max(0.0, r * r - (y - cy) ** 2))     # the cap
        over = T_HEAD + clear - y * (T_HEAD - T_TAIL) / TOTAL_L    # electrode
        if back - over < worst[0]:
            worst = (back - over, y)
    if worst[0] < 0.6:
        problems.append(f"floor down to {worst[0]:.2f} mm at y={worst[1]:.1f}")
    # The back has to fall from the thick end all the way to the thin end.
    # The circle's high point is at y = cy. Whether that is a problem is not
    # whether it lands inside the cap but how far the back actually rises
    # before it turns over, so measure that rather than rule on the
    # position - at this radius the first version of this check failed the
    # part over a rise of two ten-thousandths of a millimetre. Measured from
    # the thick end's outer edge, whichever end that is.
    if ho >= ht:
        y0, inside = -clear - WALL, cy > -clear - WALL                 # head's crown
    else:
        y0, inside = TOTAL_L + clear + WALL, cy < TOTAL_L + clear + WALL  # tail's tip
    rise = 0.0
    if inside:
        rise = r - math.sqrt(max(0.0, r * r - (y0 - cy) ** 2))
    if rise > 0.05:
        problems.append(
            f"crown {BACK_CROWN} makes the back rise {rise:.3f} mm before it "
            f"falls, with its high point at y={cy:.2f}")
    if problems:
        raise SystemExit("ear cap back: " + "; ".join(problems))
    return ho, ht, worst, rise


def check_marks():
    """The notch row has to stay on the rim. At the crown of the head the cap
    is only a chord wide, and it is narrowest for the smallest clearance."""
    if MARK != "rim":
        return
    worst = max(LADDER)
    for clear in LADDER:
        rim_y = -clear - WALL / 2
        r_out = HEAD_D / 2 + clear + WALL
        half = math.sqrt(max(0.0, r_out ** 2 - (HEAD_D / 2 - rim_y) ** 2))
        span = MARK_PITCH * (len(LADDER) - 1) + MARK_W
        if span > 2 * half - 1.0:
            raise SystemExit(
                f"notch row is {span:.2f} mm across but the rim is only "
                f"{2 * half:.2f} at clearance {clear} - tighten MARK_PITCH")
    print(f"notch row {MARK_PITCH * (len(LADDER) - 1) + MARK_W:.2f} mm across, "
          f"narrowest rim {2 * math.sqrt((HEAD_D / 2 + min(LADDER) + WALL) ** 2 - (HEAD_D / 2 + min(LADDER) + WALL / 2) ** 2):.2f} mm")
    del worst


def main():
    check_marks()
    ho, ht, worst, rise = check_back()
    print(f"back curves {ho:.2f} at the head -> {ht:.2f} at the tail over {TOTAL_L} mm, "
          f"crown {BACK_CROWN}; thinnest floor {worst[0]:.2f} mm "
          f"at y={worst[1]:.1f}; rise before the fall {rise:.4f} mm")
    os.makedirs(OUT, exist_ok=True)
    e = electrode(0.0)
    bb = e.bounding_box()
    print(f"electrode   {bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f} mm"
          f"   {e.volume / 1000:.2f} cm3")
    print(f"  head {HEAD_D} dia, tab {TAB_W} wide, taper {abs(TAPER):.2f} deg, "
          f"thick end the {'head' if T_HEAD > T_TAIL else 'tail'}")
    # The straight flank runs from where the tab meets the head to where the
    # rounded tip begins - not to the end of the part.
    y_join = HEAD_D / 2 + math.sqrt((HEAD_D / 2) ** 2 - (TAB_W / 2) ** 2)
    straight = (TOTAL_L - TAB_W / 2) - y_join
    print(f"  straight tab run {straight:.2f} mm  (calipered {TAB_STRAIGHT}, "
          f"off by {TAB_STRAIGHT - straight:+.2f})")
    print(f"  wire leaves the {'+x' if WIRE_SIDE > 0 else '-x'} edge at y={WIRE_Y:.1f}, "
          f"{TOTAL_L - WIRE_Y:.1f} mm up from the tail")
    print()
    for name, fn in PARTS.items():
        solid = fn()
        path = os.path.join(OUT, f"{name}.stl")
        export_stl(solid, path)
        bb = solid.bounding_box()
        print(f"{name:<20} {bb.size.X:6.2f} x {bb.size.Y:6.2f} x {bb.size.Z:6.2f} mm"
              f"   {solid.volume / 1000:6.3f} cm3   -> {os.path.relpath(path, HERE)}")


if __name__ == "__main__":
    main()
