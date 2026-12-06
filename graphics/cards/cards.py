#!/usr/bin/env python3
"""
Tarot card art for the BC-EYE screen, generated.

Wordless. No titles, no numerals, no cup-and-sword pictures. A card is one
abstract figure, and the figure is built by a rule:

    the rank sets HOW MANY points the figure has
    the suit sets HOW those points are treated

So the count is there to be found rather than read - closer to a sigil than
to a playing card - and all 56 come out different without any of them being
drawn by hand. The look and the reasoning are in STYLE.md; key.py draws the
chart that teaches the rule. The deck itself comes from software/crown/cards/deck.py
so the two cannot drift.

    out/<suit>-<nn>.svg   one card
    out/sheet-<suit>.svg  a contact sheet, for judging them side by side

Run:
    uv run python graphics/cards/cards.py            # all 56 and 4 sheets
    uv run python graphics/cards/cards.py --suit cups
    uv run python graphics/cards/cards.py --numerals # put the numeral back, to check one
"""

from __future__ import annotations

import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from crown.cards.deck import DECK, MAJORS, RANKS, SUITS  # noqa: E402

from draw import (  # noqa: E402
    GROUND, H, INK, RED, ROMAN, W, YELLOW, accent, circle, dot, on, path,
    numeral, points, polyline, recolour, star,
)
from majors import MAJOR_ACCENT, MAJOR_ART  # noqa: E402

OUT = os.path.join(HERE, "out")
OUT_COLOUR = os.path.join(OUT, "colour")

# ===========================================================================
# CANVAS
# ===========================================================================

FRAME_INSET = 7.0
FRAME_CHAMFER = 12.0        # matches the window's masked corners, 3 px inside

FAN_FOCUS = (W / 2, 46.0)   # the ray fan rises from here
FAN_R0, FAN_R1, FAN_R1_ALT = 13.0, 29.0, 24.0
FAN_RAYS = 25
FAN_SPAN = (-166.0, -14.0)  # degrees, 0 = +x, negative = up

RING_C = (W / 2, 160.0)     # the ring that holds the figure
RING_R = 48.0
FIG_R = 33.0                # the figure's points sit on this radius
FIG_CLEAR = RING_R - 3.0    # and nothing may reach past this

TALLY_C = (W / 2, 250.0)    # the same count again, small, at the foot
TALLY_R = 11.0

# A major has no ring. That is the whole tell: a minor is a figure held
# inside a circle, a major is a picture standing on its own, bigger. The
# drawings in majors.py are laid out at the same scale as the court ones so
# the two sets look like one hand; MAJOR_SCALE is what makes them fill the
# card instead of the ring.
MAJOR_C = (W / 2, 165.0)
MAJOR_SCALE = 1.35
MAJOR_NUM_Y = 273.0
MAJOR_BOX = (37.0, 49.0, 52.0)   # max |x|, max -y, max +y before scaling

HAIR = 1.0
HEAVY = 1.4                 # frame and ring

NUMERALS = "--numerals" in sys.argv

# Which ink each suit's accent takes. Slot a is the point mark, slot b is
# whatever else that suit draws - so the four come out with four different
# colour signatures from only the two inks the panel has spare.
# Which ink each accent slot takes, per suit. From software/crown/cards/deck.json, so the
# panel's palette and the firmware's crown_suit_ink come from one declaration.
NAMED_INK = {"white": INK, "red": RED, "yellow": YELLOW}
SUIT_PALETTE = {
    s["name"]: {slot: NAMED_INK[ink] for slot, ink in s["accent"].items()}
    for s in DECK["suits"]
}

# How far to step round the points to draw the star. gcd(n, k) == 1 keeps it
# one unbroken stroke, which is what makes these look drawn rather than
# plotted; six is the only rank that cannot have one, and falls back to two
# triangles. Chosen by eye for the most open figure, not by formula.
STEP = {r["rank"]: r["step"] for r in DECK["ranks"] if "step" in r}


# ===========================================================================
# DRAWING HELPERS
# ===========================================================================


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
    out.append(circle(fx, fy, 3.6, HAIR))
    out.append(dot(fx, fy, 1.4))
    return out


# ===========================================================================
# THE FIGURE
#
# n points on a circle, the first at the top, joined by stepping round k at a
# time. Drawn about (0, 0); placed afterwards.
# ===========================================================================


def loops(n, k):
    """The closed strokes that visit every point. Usually one; two at n = 6."""
    g = math.gcd(n, k)
    out = []
    for s in range(g):
        seq, i = [], s
        for _ in range(n // g):
            seq.append(i)
            i = (i + k) % n
        seq.append(s)
        out.append(seq)
    return out


def chords(n):
    """Every (from, to) the stroke makes. Ranks below three have none."""
    if n < 3:
        return []
    return [(seq[i], seq[i + 1])
            for seq in loops(n, STEP[n]) for i in range(len(seq) - 1)]


# --- two families ----------------------------------------------------------
# The pips are built by a rule: n points round a circle, joined by stepping
# round. The courts are NOT. Each of the four is its own drawing - a lantern,
# a helm, a diadem, a crown - because a court should read as a picture, not
# as a busier Ten. What holds them to the deck is the style, not the system:
# same line weights, same ring, same frame, same suit marks flanking them.

COURT_ANCHOR_X = 30.0       # where the suit's two marks sit, either side


def is_court(n):
    return n > 10


def court_page():
    """A lantern. The page carries the light rather than wearing anything."""
    return [
        circle(0, -39, 3.0, HAIR),                        # hanging ring
        path("M 0,-36 L 0,-34.5", HAIR),
        path("M -11,-30 L 0,-35 L 11,-30", HAIR),         # little roof
        path("M -18,-30 L 18,-30", HAIR),                 # cap
        path("M -15,-30 L -19,14", HAIR),                 # the glass, flaring
        path("M 15,-30 L 19,14", HAIR),
        path("M -10.5,-28 L -12.5,12", 0.7),              # mullions
        path("M 10.5,-28 L 12.5,12", 0.7),
        path("M -22,14 L 22,14", HAIR),
        path("M -18,14 L -18,20 L 18,20 L 18,14", HAIR),  # foot
        path("M -22,20 L 22,20", HAIR),
    ] + accent([                                       # the flame
        path("M 0,-18 C -7,-9 -7,1 0,6 C 7,1 7,-9 0,-18 Z", HAIR),
        path("M 0,-10 C -3,-5.5 -3,-0.5 0,2 C 3,-0.5 3,-5.5 0,-10 Z", 0.8),
    ])


def court_knight():
    """A great helm. Visored, flat-topped, crested - no face anywhere."""
    return [
        path("M -17,-27 L 17,-27 C 19.5,-27 20,-17 18,-7"
             " C 15.5,7 9.5,21 0,21 C -9.5,21 -15.5,7 -18,-7"
             " C -20,-17 -19.5,-27 -17,-27 Z", HAIR),
        path("M -15,-14 L 15,-14 L 15,-8.5 L -15,-8.5 Z", HAIR),  # visor
        path("M 0,-27 L 0,-15", 0.8),                             # rib
        path("M 0,-7.5 L 0,17", 0.8),
        dot(-12.5, -20.5, 1.1),                                   # rivets
        dot(12.5, -20.5, 1.1),
        path("M -10,-1 L -4,-1", 0.8),                            # breaths
        path("M 4,-1 L 10,-1", 0.8),
        path("M -8.5,4.5 L -4,4.5", 0.8),
        path("M 4,4.5 L 8.5,4.5", 0.8),
    ] + accent([                                              # the crest
        path("M -8,-27 C -4.5,-37 4.5,-37 8,-27", HAIR),
        path("M 0,-33 L 0,-39", HAIR),
        dot(0, -40.3, 1.2),
    ])


def court_queen():
    """A diadem. Open points, tipped, a stone at the brow. The light one."""
    return [
        path("M -22,16 L -22,-14 L -11,-2 L 0,-26 L 11,-2 L 22,-14 L 22,16",
             HAIR),
        path("M -22,16 L 22,16 L 22,24 L -22,24 L -22,16 Z", HAIR),   # band
        dot(0, -28.5, 1.8),                                   # tipped points
        dot(-22, -15.9, 1.5),
        dot(22, -15.9, 1.5),
    ] + accent([                                          # the brow stone
        path("M 0,17 L 3.2,20 L 0,23 L -3.2,20 Z", HAIR),
        dot(-11, 20, 1.2),
        dot(11, 20, 1.2),
    ])


def court_king():
    """A crown, arched shut over an orb. Closed where the queen's is open."""
    return [
        path("M -23,18 L -23,-6 L -11.5,4 L 0,-12 L 11.5,4 L 23,-6 L 23,18",
             HAIR),
        path("M -23,18 L 23,18 L 23,26 L -23,26 L -23,18 Z", HAIR),   # band
        path("M -23,-6 C -18,-32 18,-32 23,-6", HAIR),        # the arch
    ] + accent([                                   # the orb, and its cross
        circle(0, -31, 3.2, HAIR),
        path("M 0,-34.2 L 0,-38.5", HAIR),
        path("M -2.4,-36.4 L 2.4,-36.4", HAIR),
        path("M 0,19 L 3.4,22 L 0,25 L -3.4,22 Z", HAIR),
        dot(-12, 22, 1.2),
        dot(12, 22, 1.2),
    ])


COURTS = {11: court_page, 12: court_knight, 13: court_queen, 14: court_king}


def nodes(n, r=FIG_R):
    """The points a card's suit marks sit on.

    For a pip that is the figure's own vertices. A court has no vertices to
    speak of, so its two marks flank the picture instead - enough to tell the
    suits apart without pinning spikes to a lantern.
    """
    if is_court(n):
        s = r / FIG_R
        return [(-COURT_ANCHOR_X * s, 0.0), (COURT_ANCHOR_X * s, 0.0)]
    if n == 1:
        return [(0.0, -r)]
    return points(n, r)


def strands(suit, n, r=FIG_R):
    """What fills the ring. Chords for a pip, a drawing for a court."""
    if is_court(n):
        out = COURTS[n]()
        s = r / FIG_R
        if abs(s - 1.0) > 1e-9:
            return [f'<g transform="scale({s:.4f})">'] + out + ["</g>"]
        return out
    if n == 1:
        return [path(f"M 0,0 L 0,{-r + 3:.2f}", 0.8), dot(0, 0, 2.4)]
    if n == 2:
        return [path(f"M 0,{-r:.2f} L 0,{r:.2f}", HAIR)]

    pts = points(n, r)
    out = []
    for i, j in chords(n):
        (x0, y0), (x1, y1) = pts[i], pts[j]
        if suit == "cups":
            # calm: the chord bows in towards the middle, nothing sharp
            cx, cy = (x0 + x1) * 0.5 * 0.55, (y0 + y1) * 0.5 * 0.55
            out.append(path(f"M {x0:.2f},{y0:.2f} Q {cx:.2f},{cy:.2f}"
                            f" {x1:.2f},{y1:.2f}", HAIR))
        else:
            out.append(path(f"M {x0:.2f},{y0:.2f} L {x1:.2f},{y1:.2f}", HAIR))
    return out


# --- the four treatments ---------------------------------------------------
# The suit never gets a picture of its own. It decides how the points are
# marked - and, for cups, how the chords are drawn - which is enough to tell
# the four apart without saying cup or sword. The lit stone is doing that job
# anyway, in its own colour.


def marks(suit, pts):
    out = []
    for x, y in pts:
        m = math.hypot(x, y) or 1.0
        ux, uy = x / m, y / m
        if suit == "cups":                      # calm: open, nothing sharp
            out += accent([circle(x, y, 2.3, 0.8)])
        elif suit == "swords":                  # busy: every point spiked
            out += accent([path(f"M {x:.2f},{y:.2f}"
                                f" L {x + ux * 5.0:.2f},{y + uy * 5.0:.2f}",
                                HAIR)])
        elif suit == "pentacles":               # grounded: solid, shut in
            out += accent([dot(x, y, 2.0)])
        else:                                   # wands: a ray getting away
            out += accent([path(f"M {x + ux * 3.0:.2f},{y + uy * 3.0:.2f}"
                                f" L {x + ux * 8.4:.2f},{y + uy * 8.4:.2f}",
                                0.8)], "b")
            out += accent([dot(x + ux * 10.0, y + uy * 10.0, 1.2)])
    return out


def surround(suit, r):
    """Pentacles alone are closed in - two rings round whatever is inside."""
    if suit != "pentacles":
        return []
    return accent([circle(0, 0, r, 0.8), circle(0, 0, r + 4.5, 0.6)], "b")


def figure(suit, n, r=FIG_R):
    """One card's figure, about (0, 0)."""
    return surround(suit, r) + strands(suit, n, r) + marks(suit, nodes(n, r))


def tally(n):
    """The count again at the foot: small, unjoined, and in the card's own
    family - dots for a pip, little rings for a court."""
    cx, cy = TALLY_C
    if is_court(n):
        m = n - 10
        if m == 1:
            return accent([circle(cx, cy, 1.7, 0.7)])
        return accent([circle(cx + x, cy + y, 1.7, 0.7)
                       for x, y in points(m, TALLY_R * 0.8)])
    pts = points(n, TALLY_R) if n > 1 else [(0.0, 0.0)]
    return accent([dot(cx + x, cy + y, 1.2) for x, y in pts])


# ===========================================================================
# THE CARD
# ===========================================================================


def card_id(suit=None, rank=None, major_index=None):
    """One number per card, 0..77. The renderer's seed, so it has to be
    something both sides can agree on without sharing a string."""
    if major_index is not None:
        return 56 + major_index
    return SUITS.index(suit) * len(RANKS) + (rank - 1)


class Rng:
    """xorshift32, written out rather than imported.

    random.Random is a Mersenne Twister and the firmware is not going to
    carry one, so the scattered stars would land somewhere else on the
    panel than they do in the preview. Eight lines of xorshift is a thing
    both sides can run, and the two skies match exactly.
    See software/firmware/bc_eye/lib/crown_cards for the other half.
    """

    def __init__(self, seed):
        self.s = (seed * 2654435761 + 1) & 0xFFFFFFFF or 1

    def next(self):
        s = self.s
        s ^= (s << 13) & 0xFFFFFFFF
        s ^= s >> 17
        s ^= (s << 5) & 0xFFFFFFFF
        self.s = s
        return s

    def unit(self):
        # 24 bits, so the division is exact in a float on either side
        return (self.next() >> 8) / 16777216.0

    def between(self, a, b):
        return a + (b - a) * self.unit()

    def below(self, n):
        return self.next() % n


def scatter(seed, n=9, bands=None):
    """Small stars in the empty ground. Seeded, so a card never changes."""
    rng = Rng(seed)
    out, placed = [], []
    bands = bands or [(66, 98), (214, 236)]
    for _ in range(n * 6):
        if len(placed) >= n:
            break
        y = rng.between(*bands[rng.below(len(bands))])
        x = rng.between(20, W - 20)
        if any((x - px) ** 2 + (y - py) ** 2 < 17 ** 2 for px, py in placed):
            continue
        cx, cy = RING_C
        if (x - cx) ** 2 + (y - cy) ** 2 < (RING_R + 8) ** 2:
            continue
        placed.append((x, y))
        out.append(star(x, y, rng.between(1.8, 3.1)))
    return out


def card(suit, rank_index, colour=False):
    body = [f'<rect width="{W}" height="{H}" fill="{GROUND}"/>']
    body.append(path(octagon(FRAME_INSET, FRAME_CHAMFER), HEAVY, "butt"))
    body += ray_fan()
    body += scatter(card_id(suit, rank_index))

    cx, cy = RING_C
    body.append(circle(cx, cy, RING_R, HEAVY))
    body.append(f'<g transform="translate({cx},{cy})">')
    body += figure(suit, rank_index)
    body.append("</g>")

    body += tally(rank_index)

    if NUMERALS:
        body += numeral(ROMAN[rank_index], W / 2, 285, 9.0)

    body = recolour(body, SUIT_PALETTE[suit] if colour else None)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"'
            f' width="{W * 3}" height="{H * 3}">\n' + "\n".join(body) + "\n</svg>")


# ===========================================================================
# CHECKS
# ===========================================================================


NUM = re.compile(r"-?\d+(?:\.\d+)?")


def check_fit():
    """Nothing in a figure may reach the ring.

    Conservative: it measures the literal coordinates, and a Bezier control
    point sits further out than the curve it steers. So a pass is a real
    pass, and a failure wants a look before the number is moved.
    """
    worst = (0.0, None)
    for suit in SUITS:
        for n in range(1, len(RANKS) + 1):
            for el in figure(suit, n):
                if el.startswith("<g") or el.startswith("</g"):
                    continue
                if el.startswith("<circle"):
                    cx, cy, r = (float(v) for v in NUM.findall(el)[:3])
                    ds = [math.hypot(cx, cy) + r]
                else:
                    vals = [float(v) for v in NUM.findall(el.split("stroke")[0])]
                    ds = [math.hypot(vals[i], vals[i + 1])
                          for i in range(0, len(vals) - 1, 2)]
                for d in ds:
                    if d > worst[0]:
                        worst = (d, f"{suit} {RANKS[n - 1]}")
    d, who = worst
    assert d <= FIG_CLEAR, (
        f"figure reaches r={d:.1f} ({who}), past the {FIG_CLEAR:.0f} clear "
        f"inside the r={RING_R:.0f} ring")
    return d, who


def check_majors():
    """Every major has to fit the card once it is scaled up.

    Measured as a box, not a radius: these are pictures, not figures on a
    circle, and the wide ones (Justice's balance) and the tall ones (the
    Hierophant's tiara) run out of room in different directions.
    """
    mx, my0, my1 = MAJOR_BOX
    cx, cy = MAJOR_C
    worst = []
    for i, draw_one in enumerate(MAJOR_ART):
        xs, ys = [], []
        for el in draw_one():
            if el.startswith("<circle") or el.startswith("<ellipse"):
                v = [float(t) for t in NUM.findall(el)[:4]]
                rx = v[2]
                ry = v[3] if el.startswith("<ellipse") else v[2]
                xs += [v[0] - rx, v[0] + rx]
                ys += [v[1] - ry, v[1] + ry]
                continue
            v = [float(t) for t in NUM.findall(el.split("stroke")[0])]
            xs += v[0::2]
            ys += v[1::2]
        bad = []
        if max(abs(min(xs)), abs(max(xs))) > mx:
            bad.append(f"|x| {max(abs(min(xs)), abs(max(xs))):.1f} > {mx}")
        if -min(ys) > my0:
            bad.append(f"top {-min(ys):.1f} > {my0}")
        if max(ys) > my1:
            bad.append(f"foot {max(ys):.1f} > {my1}")
        if bad:
            worst.append(f"{MAJORS[i]}: " + ", ".join(bad))
    assert not worst, "majors run off the card:\n  " + "\n  ".join(worst)
    # and the scaled box really does sit inside the frame
    left = cx - mx * MAJOR_SCALE
    assert left > FRAME_INSET + 2, (
        f"majors reach x={left:.1f}, too near the frame at {FRAME_INSET}")
    return mx * MAJOR_SCALE, cy - my0 * MAJOR_SCALE, cy + my1 * MAJOR_SCALE


def check_strokes():
    """Every rank's figure has to visit all of its own points."""
    for n in range(3, len(RANKS) + 1):
        seen = {i for seq in loops(n, STEP[n]) for i in seq}
        assert seen == set(range(n)), \
            f"rank {n} misses points {sorted(set(range(n)) - seen)}"
        g = math.gcd(n, STEP[n])
        assert g == 1 or n == 6, f"rank {n} breaks into {g} strokes"


def check_distinct():
    """No two cards may draw the same thing."""
    seen = {}
    for suit in SUITS:
        for n in range(1, len(RANKS) + 1):
            k = "".join(figure(suit, n))
            assert k not in seen, f"{suit} {RANKS[n-1]} is identical to {seen[k]}"
            seen[k] = f"{suit} {RANKS[n-1]}"
    return len(seen)


# ===========================================================================
# SHEETS
# ===========================================================================


def major(index, colour=False):
    """One of the twenty-two. No ring, a bigger picture, and its numeral.

    The numeral stays because a major has always had one and because
    twenty-two unrelated pictures are a lot to learn cold - it is the one
    place a number earns its keep.
    """
    cx, cy = MAJOR_C
    body = [f'<rect width="{W}" height="{H}" fill="{GROUND}"/>']
    body.append(path(octagon(FRAME_INSET, FRAME_CHAMFER), HEAVY, "butt"))
    body += ray_fan()
    body += scatter(card_id(major_index=index), bands=[(76, 96), (228, 248)])
    body.append(f'<g transform="translate({cx},{cy}) scale({MAJOR_SCALE})">')
    body += MAJOR_ART[index]()
    body.append("</g>")
    ink = MAJOR_ACCENT[index]
    body += accent(numeral(ROMAN[index], W / 2, MAJOR_NUM_Y, 9.0))
    body = recolour(body, {"a": ink} if colour else None)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"'
            f' width="{W * 3}" height="{H * 3}">\n' + "\n".join(body)
            + "\n</svg>")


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

    check_strokes()
    half, top, foot = check_majors()
    print(f"{check_distinct()} distinct minor figures")
    print(f"majors fit: +-{half:.1f} px across, y {top:.0f}..{foot:.0f} "
          f"inside a frame at {FRAME_INSET:.0f}..{H - FRAME_INSET:.0f}")
    d, who = check_fit()
    print(f"figures clear the ring: furthest point r={d:.1f} "
          f"of {FIG_CLEAR:.0f} ({who})")
    print()

    # Both sets, every run. The mono one is the deck; the colour one is the
    # same drawings with the panel's other two inks switched on, and neither
    # can drift from the other because they come out of one pass.
    n = 0
    for colour, root in ((False, OUT), (True, OUT_COLOUR)):
        os.makedirs(root, exist_ok=True)
        tag = "colour" if colour else "mono  "
        for suit in SUITS:
            if only and suit != only:
                continue
            cards = []
            for r in range(1, len(RANKS) + 1):
                svg = card(suit, r, colour)
                open(os.path.join(root, f"{suit}-{r:02d}.svg"), "w").write(svg)
                cards.append(svg)
                n += 1
            open(os.path.join(root, f"sheet-{suit}.svg"), "w").write(
                sheet(cards, 7))
            print(f"{tag}  {suit:<10} {len(cards)} cards + sheet-{suit}.svg")

        if only:
            continue
        majors = []
        for i in range(len(MAJORS)):
            svg = major(i, colour)
            open(os.path.join(root, f"major-{i:02d}.svg"), "w").write(svg)
            majors.append(svg)
            n += 1
        open(os.path.join(root, "sheet-majors.svg"), "w").write(
            sheet(majors, 6))
        print(f"{tag}  {'majors':<10} {len(majors)} cards + sheet-majors.svg")
        print()

    print(f"{n} files: the 78-card deck twice over, {W} x {H} px")
    print(f"  as bitmaps: {W * H // 8} B a card at 1 bpp, "
          f"{78 * W * H // 8 / 1024:.0f} KiB for the deck; "
          f"{W * H // 4} B at 2 bpp for colour, "
          f"{78 * W * H // 4 / 1024:.0f} KiB - which does NOT fit the "
          f"548 KiB free (netlist section 7).")
    print("  run export.py: the deck does not have to ship as bitmaps.")


if __name__ == "__main__":
    main()
