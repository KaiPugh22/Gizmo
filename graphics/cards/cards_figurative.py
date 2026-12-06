#!/usr/bin/env python3
"""
SUPERSEDED - kept because this folder is not under version control.

This was the first pass: a literal device per suit (a cup, a sword, a
pentacle, a wand), a Roman numeral, and a foot that named the card. Kai
asked for something wordless and less literal, so cards.py now builds the
same deck out of abstract geometry. Nothing imports this; it is here to
look at.

Tarot card art for the BC-EYE screen, generated.

White line on black ground, 128 x 296 portrait, one bit per pixel. The look
and the reasoning are in STYLE.md; the deck itself comes from
software/crown/cards/deck.py so the two cannot drift.

    out/<suit>-<nn>.svg   one card
    out/sheet-<suit>.svg  a contact sheet, for judging them side by side

Run:
    uv run python graphics/cards/cards.py            # the 40 pip cards and 4 sheets
    uv run python graphics/cards/cards.py --suit cups
"""

from __future__ import annotations

import math
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from crown.cards.deck import RANKS, SUITS, SUIT_TITLES  # noqa: E402

OUT = os.path.join(HERE, "out")

# ===========================================================================
# CANVAS
# ===========================================================================

W, H = 128, 296
INK = "#ffffff"
GROUND = "#000000"

FRAME_INSET = 7.0
FRAME_CHAMFER = 12.0        # matches the window's masked corners, 3 px inside
BEAD_INSET = 11.5

FAN_FOCUS = (W / 2, 46.0)   # the ray fan rises from here
FAN_R0, FAN_R1, FAN_R1_ALT = 18.0, 38.0, 32.0
FAN_RAYS = 29
FAN_SPAN = (-168.0, -12.0)  # degrees, 0 = +x, negative = up

NUMERAL_Y = 68.0
CIRCLE_C = (W / 2, 150.0)
CIRCLE_R = 46.0
FOOT_RULE_Y = 226.0
RANK_Y, SUIT_Y, TAG_Y = 243.0, 262.0, 277.0

HAIR = 1.0                  # ordinary line
HEAVY = 1.6                 # frame and circle

# What each suit stands for on this device - software/crown/cards/deck.py keys the
# suits to bands, and the foot line says so rather than inventing mysticism.
SUIT_TAG = {
    "cups": "A CALM MIND",
    "swords": "A BUSY MIND",
    "pentacles": "GROUNDED",
    "wands": "RESTLESS",
}

ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
         "XI", "XII", "XIII", "XIV"]


# ===========================================================================
# DRAWING HELPERS
# ===========================================================================


def path(d, width=HAIR, cap="round"):
    return (f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{width}"'
            f' stroke-linecap="{cap}" stroke-linejoin="round"/>')


def circle(cx, cy, r, width=HAIR):
    return (f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="none"'
            f' stroke="{INK}" stroke-width="{width}"/>')


def dot(cx, cy, r):
    return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{INK}"/>'


def text(s, y, size, spacing, weight="400"):
    return (f'<text x="{W / 2}" y="{y}" fill="{INK}" font-size="{size}"'
            f' font-family="Georgia, \'Times New Roman\', serif"'
            f' font-weight="{weight}" letter-spacing="{spacing}"'
            f' text-anchor="middle">{s}</text>')


def star(cx, cy, r):
    """A four-pointed star - the texture mark the references scatter about."""
    w = r * 0.26
    # The last Q needs its endpoint as well as its control point. Without it
    # the command is incomplete, and renderers disagree about what to do -
    # browsers drop it, cairo fills something else entirely.
    return (f'<path d="M {cx:.2f},{cy - r:.2f} Q {cx + w:.2f},{cy - w:.2f}'
            f' {cx + r:.2f},{cy:.2f} Q {cx + w:.2f},{cy + w:.2f}'
            f' {cx:.2f},{cy + r:.2f} Q {cx - w:.2f},{cy + w:.2f}'
            f' {cx - r:.2f},{cy:.2f} Q {cx - w:.2f},{cy - w:.2f}'
            f' {cx:.2f},{cy - r:.2f} Z" fill="{INK}"/>')


def octagon(inset, chamfer):
    """The frame. An octagon because the window is one."""
    x0, y0, x1, y1 = inset, inset, W - inset, H - inset
    c = chamfer
    pts = [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c),
           (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
    return "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z"


def ray_fan():
    out = []
    fx, fy = FAN_FOCUS
    a0, a1 = FAN_SPAN
    for i in range(FAN_RAYS):
        t = i / (FAN_RAYS - 1)
        a = math.radians(a0 + (a1 - a0) * t)
        r1 = FAN_R1 if i % 2 == 0 else FAN_R1_ALT
        ca, sa = math.cos(a), math.sin(a)
        out.append(path(f"M {fx + ca * FAN_R0:.2f},{fy + sa * FAN_R0:.2f}"
                        f" L {fx + ca * r1:.2f},{fy + sa * r1:.2f}", 0.8, "butt"))
    out.append(circle(fx, fy, 4.2, HAIR))
    out.append(dot(fx, fy, 1.5))
    return out


# ===========================================================================
# THE FOUR SUIT DEVICES
# drawn about (0, 0) in a box roughly 64 wide by 76 tall, then placed
# ===========================================================================


def device_cups():
    return [
        # bowl
        path("M -25,-16 C -25,6 -13,16 0,16 C 13,16 25,6 25,-16 Z", HAIR),
        path("M -25,-16 L 25,-16", HAIR),
        # a waterline inside it
        path("M -20,-9 C -12,-5 12,-5 20,-9", 0.8),
        # stem, knop and foot
        path("M 0,16 L 0,24", HAIR),
        circle(0, 26.5, 2.6, HAIR),
        path("M 0,29 L 0,32", HAIR),
        path("M -15,37 C -15,32 -6,33 0,33 C 6,33 15,32 15,37", HAIR),
        path("M -15,37 L 15,37", HAIR),
        # a drop rising from the bowl
        star(0, -27, 4.0),
    ]


def device_swords():
    return [
        # blade
        path("M 0,-38 L 5.5,-26 L 5.5,10 L -5.5,10 L -5.5,-26 Z", HAIR),
        path("M 0,-34 L 0,10", 0.8),
        # crossguard
        path("M -19,12 C -13,8 13,8 19,12", HAIR),
        path("M -19,12 C -13,16 13,16 19,12", HAIR),
        # grip and pommel
        path("M -2.6,16 L -2.6,29 L 2.6,29 L 2.6,16", HAIR),
        circle(0, 32.5, 3.6, HAIR),
        # the two small marks the references like either side of a blade
        star(-15, -22, 3.0),
        star(15, -22, 3.0),
    ]


def device_pentacles():
    r = 27.0
    pts = [(math.cos(math.radians(-90 + 72 * i)) * r,
            math.sin(math.radians(-90 + 72 * i)) * r) for i in range(5)]
    order = [0, 2, 4, 1, 3, 0]
    star_d = "M " + " L ".join(f"{pts[i][0]:.2f},{pts[i][1]:.2f}" for i in order)
    return [
        circle(0, 0, r + 6, HAIR),

        path(star_d, HAIR),
    ]


def _leaf(side, a):
    """One leaf springing from the staff at height `a`. `side` is +1 or -1.

    Mirrored by multiplying every x, not by rewriting the path string - the
    first version of this did the latter, missed two control points, and drew
    a right-hand leaf that folded back through the staff.
    """
    s = side
    return path(
        f"M 0,{a} C {s * 4},{a - 10} {s * 12},{a - 16} {s * 10},{a - 22}"
        f" C {s * 4},{a - 20} {s * 2},{a - 10} 0,{a}", HAIR)


def device_wands():
    out = [
        path("M 0,36 L 0,-30", HAIR),          # the staff
        path("M -4,22 L 4,20", 0.8),           # bound grip
        path("M -4,27 L 4,25", 0.8),
    ]
    for a in (-4, 10):
        out.append(_leaf(-1, a))
        out.append(_leaf(+1, a))
    out.append(path("M 0,-30 C -5,-34 -5,-41 0,-45 C 5,-41 5,-34 0,-30 Z", HAIR))
    return out


DEVICES = {
    "cups": device_cups,
    "swords": device_swords,
    "pentacles": device_pentacles,
    "wands": device_wands,
}


# ===========================================================================
# THE COURTS
#
# The pips say rank with a numeral and suit with one big device. The courts
# keep the numeral - XI to XIV, so the head slot means something on all
# fourteen ranks - and put a figure in the circle instead: a mask, a
# headpiece that carries the rank, and the suit's emblem small below it.
#
# Everything is drawn about (0, 0), unscaled, and has to stay clear of the
# circle. check_courts() asserts that; see the note there about why it is
# deliberately conservative.
# ===========================================================================

COURT_RANKS = (11, 12, 13, 14)
COURT_CLEAR = 44.0          # the figure must stay inside this radius

# Shared by three of the four. A tapered oval, rounded at the crown and
# narrowing to a chin - the first version was too close to a rectangle and
# the four of them read as owls rather than as ranks.
MASK = ("M 0,-29 C -9,-29 -14,-23 -14,-14 C -14,-3 -8,9 0,9"
        " C 8,9 14,-3 14,-14 C 14,-23 9,-29 0,-29 Z")

COLLAR = "M -15,12 C -8,16 8,16 15,12"
NECK = ["M -5,8.5 L -5.5,13", "M 5,8.5 L 5.5,13"]


def _eye(side):
    """One eye. `side` is +1 or -1, and mirrors by multiplying x.

    Written this way on purpose: the first wand mirrored by rewriting the
    path string, missed two control points, and drew a leaf folded back
    through the staff.
    """
    s = side
    return [
        path(f"M {s * 2.5:.2f},-13 C {s * 4.2:.2f},-16.1 {s * 7.8:.2f},-16.1"
             f" {s * 9.5:.2f},-13 C {s * 7.8:.2f},-9.9 {s * 4.2:.2f},-9.9"
             f" {s * 2.5:.2f},-13 Z", 0.8),
        dot(s * 6.0, -13, 0.9),
    ]


def face():
    """Eyes, a nose line and a mouth. Two eyes on their own read as a bird."""
    out = [path(MASK, HAIR)]
    out += _eye(-1)
    out += _eye(+1)
    out.append(path("M 0,-8.5 L 0,-3", 0.8))
    out.append(path("M -3.5,1 C -1.5,2.8 1.5,2.8 3.5,1", 0.8))
    return out


def head_page():
    """A cowl: closed, round, hugging the face. The youngest silhouette."""
    return face() + [
        path("M -20,10 C -23,-13 -16,-39 0,-39 C 16,-39 23,-13 20,10", HAIR),
        path("M -14.5,9 C -17,-10 -11,-33 0,-33 C 11,-33 17,-10 14.5,9", 0.8),
        path(COLLAR, 0.8),
    ]


def head_knight():
    """A great helm. Flat-topped and visored, so there is no face - the one
    rank that hides it. The first try reused the oval mask and read as a
    capsule; a helm needs its own silhouette.
    """
    return [
        path("M -13,-30 L 13,-30 C 15,-30 15.5,-21 14,-12"
             " C 12.5,-2 8,9 0,9 C -8,9 -12.5,-2 -14,-12"
             " C -15.5,-21 -15,-30 -13,-30 Z", HAIR),
        path("M -12,-16 L 12,-16 L 12,-11.5 L -12,-11.5 Z", HAIR),   # visor
        path("M 0,-30 L 0,-16.5", 0.8),                              # rib
        path("M 0,-11 L 0,7", 0.8),
        dot(-9.5, -23, 0.9),                                         # rivets
        dot(9.5, -23, 0.9),
        path("M -6,-30 C -4,-39 4,-39 6,-30", HAIR),                 # crest
        path("M 0,-35.5 L 0,-40", HAIR),
        dot(0, -41.2, 1.1),
        path(COLLAR, 0.8),
    ]


def head_queen():
    """A crescent on a diadem, and a mantle that frames rather than encloses."""
    return face() + [
        path("M -13,-21 C -6,-25 6,-25 13,-21", HAIR),      # diadem band
        dot(-9.5, -23.1, 0.9),
        dot(9.5, -23.1, 0.9),
        path("M -7,-35 C -7,-28 7,-28 7,-35", HAIR),        # crescent, horns up
        path("M -7,-35 C -5.5,-31 5.5,-31 7,-35", 0.8),
        path("M -14,-18 C -19,-10 -19,2 -14,12", HAIR),     # mantle
        path("M 14,-18 C 19,-10 19,2 14,12", HAIR),
        path(COLLAR, 0.8),
    ]


def head_king():
    """A crown: band, three points, tipped. Plus temple locks."""
    return face() + [
        path("M -15,-24 L -15,-34 L -7.5,-27.5 L 0,-40 L 7.5,-27.5 L 15,-34"
             " L 15,-24 Z", HAIR),
        dot(0, -41.4, 1.2),
        dot(-15, -35.2, 1.1),
        dot(15, -35.2, 1.1),
        path("M -14,-10 C -18,-2 -18,6 -15,12", 0.8),
        path("M 14,-10 C 18,-2 18,6 15,12", 0.8),
        path(COLLAR, 0.8),
    ] + [path(p, 0.8) for p in NECK]


HEADS = {11: head_page, 12: head_knight, 13: head_queen, 14: head_king}


# --- the suit emblem worn on the chest -------------------------------------
# Small enough to live between the collar and the circle: +-11 across and
# +-10 up and down, drawn about (0, 0) and placed at EMBLEM_Y. Drawn fresh
# rather than scaling the big devices down - at a third of the size their
# stems and waterlines close up into blobs.

EMBLEM_Y = 28.0


def emblem_cups():
    return [
        path("M -8,-6 C -8,2 -4,6 0,6 C 4,6 8,2 8,-6 Z", HAIR),
        path("M -8,-6 L 8,-6", 0.8),
        path("M 0,6 L 0,8", 0.8),
        path("M -5,10 C -5,8 -2,8.6 0,8.6 C 2,8.6 5,8 5,10", 0.8),
    ]


def emblem_swords():
    return [
        path("M 0,-10 L 2.2,-6 L 2.2,2 L -2.2,2 L -2.2,-6 Z", HAIR),
        path("M -7,3 C -4,1.6 4,1.6 7,3", 0.8),
        path("M -7,3 C -4,4.6 4,4.6 7,3", 0.8),
        path("M 0,4 L 0,8", 0.8),
        dot(0, 9.2, 1.2),
    ]


def emblem_pentacles():
    r = 7.5
    pts = [(math.cos(math.radians(-90 + 72 * i)) * r,
            math.sin(math.radians(-90 + 72 * i)) * r) for i in range(5)]
    order = [0, 2, 4, 1, 3, 0]
    return [
        circle(0, 0, 9.0, HAIR),
        path("M " + " L ".join(f"{pts[i][0]:.2f},{pts[i][1]:.2f}" for i in order),
             0.8),
    ]


def emblem_wands():
    out = [path("M 0,9 L 0,-7", HAIR)]
    for s in (-1, +1):
        out.append(path(f"M 0,4 C {s * 2.2:.2f},0 {s * 6.5:.2f},-2"
                        f" {s * 5.5:.2f},-5 C {s * 2.2:.2f},-4.2"
                        f" {s * 1.2:.2f},-0.6 0,4", 0.8))
    out.append(path("M 0,-7 C -3,-9 -3,-13 0,-15 C 3,-13 3,-9 0,-7 Z", HAIR))
    return out


EMBLEMS = {
    "cups": emblem_cups,
    "swords": emblem_swords,
    "pentacles": emblem_pentacles,
    "wands": emblem_wands,
}


def court(suit, rank_index):
    out = HEADS[rank_index]()
    out.append(f'<g transform="translate(0,{EMBLEM_Y})">')
    out += EMBLEMS[suit]()
    out.append("</g>")
    return out


def check_courts():
    """No part of a court figure may reach the circle.

    Conservative on purpose: it reads every literal coordinate out of the
    generated elements, and a Bezier control point sits further out than the
    curve it steers. So a pass is a real pass; a failure wants a look before
    the number is moved.
    """
    num = re.compile(r"-?\d+(?:\.\d+)?")
    worst = (0.0, None)
    for suit in SUITS:
        for rank_index in COURT_RANKS:
            dy = 0.0
            for el in court(suit, rank_index):
                if el.startswith("<g "):
                    dy = float(num.findall(el)[-1])
                    continue
                if el == "</g>":
                    dy = 0.0
                    continue
                if el.startswith("<circle"):
                    cx, cy, r = (float(v) for v in num.findall(el)[:3])
                    d = math.hypot(cx, cy + dy) + r
                    if d > worst[0]:
                        worst = (d, f"{suit} {RANKS[rank_index - 1]} circle")
                    continue
                vals = [float(v) for v in num.findall(el.split('stroke')[0])]
                for i in range(0, len(vals) - 1, 2):
                    d = math.hypot(vals[i], vals[i + 1] + dy)
                    if d > worst[0]:
                        worst = (d, f"{suit} {RANKS[rank_index - 1]}")
    d, who = worst
    assert d <= COURT_CLEAR, (
        f"court figure reaches r={d:.1f} ({who}), past the {COURT_CLEAR:.0f} "
        f"clear inside the r={CIRCLE_R:.0f} circle")
    return d, who


# ===========================================================================
# THE CARD
# ===========================================================================


def scatter(seed, n=9):
    """Small stars in the empty ground. Seeded, so a card never changes."""
    rng = random.Random(seed)
    out, placed = [], []
    bands = [(78, 100), (200, 222)]
    for _ in range(n * 6):
        if len(placed) >= n:
            break
        y = rng.uniform(*bands[rng.randrange(len(bands))])
        x = rng.uniform(20, W - 20)
        if any((x - px) ** 2 + (y - py) ** 2 < 17 ** 2 for px, py in placed):
            continue
        cx, cy = CIRCLE_C
        if (x - cx) ** 2 + (y - cy) ** 2 < (CIRCLE_R + 8) ** 2:
            continue
        placed.append((x, y))
        out.append(star(x, y, rng.uniform(1.8, 3.1)))
    return out


def card(suit, rank_index):
    rank = RANKS[rank_index - 1]
    body = [f'<rect width="{W}" height="{H}" fill="{GROUND}"/>']

    # frame: an octagon, and a beaded line inside it
    body.append(path(octagon(FRAME_INSET, FRAME_CHAMFER), HEAVY, "butt"))
    n_bead = 54
    for i in range(n_bead):
        t = i / n_bead
        per = 2 * (W - 2 * BEAD_INSET) + 2 * (H - 2 * BEAD_INSET)
        d = t * per
        x0, y0 = BEAD_INSET, BEAD_INSET
        x1, y1 = W - BEAD_INSET, H - BEAD_INSET
        wx, hy = x1 - x0, y1 - y0
        if d < wx:
            p = (x0 + d, y0)
        elif d < wx + hy:
            p = (x1, y0 + d - wx)
        elif d < 2 * wx + hy:
            p = (x1 - (d - wx - hy), y1)
        else:
            p = (x0, y1 - (d - 2 * wx - hy))
        if min(p[0] - x0, x1 - p[0]) + min(p[1] - y0, y1 - p[1]) < FRAME_CHAMFER:
            continue        # skip the beads the chamfer would have eaten
        body.append(dot(p[0], p[1], 0.55))

    body += ray_fan()
    body += scatter(f"{suit}{rank_index}")

    body.append(text(ROMAN[rank_index], NUMERAL_Y, 11.5, 2.2))

    # the circle, and what it holds: the suit's device on a pip card, the
    # court figure on a court. The courts are drawn at 1:1 because they are
    # laid out against COURT_CLEAR, not scaled to fit.
    cx, cy = CIRCLE_C
    body.append(circle(cx, cy, CIRCLE_R, HEAVY))
    body.append(circle(cx, cy, CIRCLE_R + 3.5, 0.7))
    if rank_index <= 10:
        body.append(f'<g transform="translate({cx},{cy}) scale(0.92)">')
        body += DEVICES[suit]()
    else:
        body.append(f'<g transform="translate({cx},{cy})">')
        body += court(suit, rank_index)
    body.append("</g>")

    # foot
    body.append(path(f"M 30,{FOOT_RULE_Y} L {W - 30},{FOOT_RULE_Y}", 0.8, "butt"))
    body.append(dot(W / 2, FOOT_RULE_Y, 1.6))
    body.append(text(f"{rank.upper()} OF", RANK_Y, 7.0, 2.6))
    body.append(text(SUIT_TITLES[suit].upper(), SUIT_Y, 15.0, 3.0))
    body.append(text(SUIT_TAG[suit], TAG_Y, 5.0, 1.8))

    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"'
            f' width="{W * 3}" height="{H * 3}">\n' + "\n".join(body) + "\n</svg>")


def sheet(cards, cols):
    """A grid at true relative size, for judging a set side by side."""
    gap = 10
    rows = (len(cards) + cols - 1) // cols
    sw = cols * W + (cols + 1) * gap
    sh = rows * H + (rows + 1) * gap
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {sw} {sh}"'
             f' width="{sw * 2}">',
             f'<rect width="{sw}" height="{sh}" fill="#202024"/>']
    for i, svg in enumerate(cards):
        inner = svg.split(">", 1)[1].rsplit("</svg>", 1)[0]
        x = gap + (i % cols) * (W + gap)
        y = gap + (i // cols) * (H + gap)
        parts.append(f'<g transform="translate({x},{y})">{inner}</g>')
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    os.makedirs(OUT, exist_ok=True)
    only = None
    if "--suit" in sys.argv:
        only = sys.argv[sys.argv.index("--suit") + 1]

    d, who = check_courts()
    print(f"courts clear the circle: furthest point r={d:.1f} "
          f"of {COURT_CLEAR:.0f} ({who})")
    print()

    n = 0
    courts = []
    for suit in SUITS:
        if only and suit != only:
            continue
        cards = []
        for r in range(1, len(RANKS) + 1):
            svg = card(suit, r)
            open(os.path.join(OUT, f"{suit}-{r:02d}.svg"), "w").write(svg)
            cards.append(svg)
            n += 1
        courts += cards[10:]
        open(os.path.join(OUT, f"sheet-{suit}.svg"), "w").write(sheet(cards, 7))
        print(f"{suit:<10} {len(cards)} cards + sheet-{suit}.svg")

    if len(courts) > 4:
        open(os.path.join(OUT, "sheet-courts.svg"), "w").write(sheet(courts, 4))
        print(f"{'':<10} {len(courts)} courts   + sheet-courts.svg")

    print()
    print(f"{n} cards, {W} x {H} px, 1 bpp")
    print(f"  {W * H // 8} bytes a card uncompressed, "
          f"{n * W * H // 8 / 1024:.0f} KiB for these")
    print(f"  all 78 would be {78 * W * H // 8 / 1024:.0f} KiB "
          f"against 548 KiB free (netlist section 7)")


if __name__ == "__main__":
    main()
