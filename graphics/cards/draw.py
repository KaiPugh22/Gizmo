#!/usr/bin/env python3
"""
The primitives every card is drawn with.

Kept apart from cards.py so that majors.py - twenty-two drawings that share
nothing but a style - can use them without the two importing each other.

Everything is plain SVG strings. There is no scene graph and no state: a
drawing is a list of elements, and a card is those lists concatenated.
"""

from __future__ import annotations

import math

# --- canvas ----------------------------------------------------------------

W, H = 128, 296            # the framebuffer, portrait
INK = "#ffffff"
GROUND = "#000000"

# The panel has four inks and we have only ever used two of them. These are
# preview approximations of the other two - the real pigments are muted and
# nothing on screen will match them exactly, so judge colour on the panel.
RED = "#cf3030"
YELLOW = "#d8b02a"
INKS = {"w": INK, "r": RED, "y": YELLOW}

HAIR = 1.0                 # the ordinary line
HEAVY = 1.4                # the frame and the ring

SERIF = "Georgia, Times New Roman, serif"

ROMAN = ["0", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
         "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX",
         "XX", "XXI"]


# --- accents ---------------------------------------------------------------
# A drawing says which part of itself is its accent; it does not say what
# colour that is. The card decides, so the same lantern comes out yellow in
# one suit and red in another, and the black-and-white set simply drops the
# tag. The same tag is what the vector export writes as an ink byte.

SLOTS = ("a", "b")


def accent(elements, slot="a"):
    """Mark elements as this drawing's accent. Colourless until a card says."""
    assert slot in SLOTS, slot
    out = []
    for e in elements:
        assert e.endswith("/>"), f"cannot tag {e[:40]!r}"
        out.append(e[:-2] + f' data-ink="{slot}"/>')
    return out


def recolour(elements, palette=None):
    """Apply a card's palette, or strip the tags for the mono set."""
    out = []
    for e in elements:
        for slot in SLOTS:
            tag = f' data-ink="{slot}"'
            if tag in e:
                e = e.replace(tag, "")
                if palette and slot in palette:
                    e = (e.replace(f'stroke="{INK}"', f'stroke="{palette[slot]}"')
                          .replace(f'fill="{INK}"', f'fill="{palette[slot]}"'))
                break
        out.append(e)
    return out


# --- primitives ------------------------------------------------------------


def path(d, width=HAIR, cap="round"):
    return (f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{width}"'
            f' stroke-linecap="{cap}" stroke-linejoin="round"/>')


def circle(cx, cy, r, width=HAIR):
    return (f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="none"'
            f' stroke="{INK}" stroke-width="{width}"/>')


def ellipse(cx, cy, rx, ry, width=HAIR):
    return (f'<ellipse cx="{cx:.2f}" cy="{cy:.2f}" rx="{rx:.2f}" ry="{ry:.2f}"'
            f' fill="none" stroke="{INK}" stroke-width="{width}"/>')


def dot(cx, cy, r):
    return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{INK}"/>'


def text(s, x, y, size, spacing, anchor="middle", fill=INK):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}"'
            f' font-family="{SERIF}" letter-spacing="{spacing}"'
            f' text-anchor="{anchor}">{s}</text>')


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


def on(cx, cy, r, deg):
    """A point at `deg` round a circle. Zero is +x, negative is up."""
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def points(n, r, cx=0.0, cy=0.0, first=-90.0):
    """n points evenly round a circle, the first one at the top."""
    return [on(cx, cy, r, first + 360.0 * i / n) for i in range(n)]


def arc(cx, cy, r, a0, a1, width=HAIR):
    """Part of a circle, a0 to a1 in degrees, going clockwise on screen."""
    x0, y0 = on(cx, cy, r, a0)
    x1, y1 = on(cx, cy, r, a1)
    large = 1 if abs(a1 - a0) > 180 else 0
    sweep = 1 if a1 > a0 else 0
    return path(f"M {x0:.2f},{y0:.2f} A {r:.2f},{r:.2f} 0 {large} {sweep}"
                f" {x1:.2f},{y1:.2f}", width)


def spokes(cx, cy, r0, r1, n, width=HAIR, first=-90.0, alt=None):
    """n lines radiating from a centre. `alt` shortens every other one."""
    out = []
    for i in range(n):
        deg = first + 360.0 * i / n
        end = r1 if alt is None or i % 2 == 0 else alt
        x0, y0 = on(cx, cy, r0, deg)
        x1, y1 = on(cx, cy, end, deg)
        out.append(path(f"M {x0:.2f},{y0:.2f} L {x1:.2f},{y1:.2f}", width))
    return out


def burst(cx, cy, r0, r1, n, width=0.8, alt=None):
    """A radiant sun: a disc with rays off it."""
    return [circle(cx, cy, r0 - 1.5, HAIR)] + spokes(
        cx, cy, r0, r1, n, width, alt=alt)


def lemniscate(cx, cy, w=11.0, h=8.0, width=HAIR):
    """The figure of eight, lying down."""
    return path(
        f"M {cx - w:.2f},{cy:.2f}"
        f" C {cx - w:.2f},{cy - h:.2f} {cx - 2:.2f},{cy - h:.2f} {cx:.2f},{cy:.2f}"
        f" C {cx + 2:.2f},{cy + h:.2f} {cx + w:.2f},{cy + h:.2f} {cx + w:.2f},{cy:.2f}"
        f" C {cx + w:.2f},{cy - h:.2f} {cx + 2:.2f},{cy - h:.2f} {cx:.2f},{cy:.2f}"
        f" C {cx - 2:.2f},{cy + h:.2f} {cx - w:.2f},{cy + h:.2f}"
        f" {cx - w:.2f},{cy:.2f} Z", width)


def crescent(cx, cy, w, depth, thin=0.55, width=HAIR):
    """Horns up: tips at (cx +- w, cy), bellying down towards cy + depth.

    Two cubics rather than a compound path with a hole. A compound path only
    reads as a crescent when it is filled, and nothing here is filled.
    """
    k = depth / 0.75
    return [
        path(f"M {cx - w:.2f},{cy:.2f} C {cx - w:.2f},{cy + k:.2f}"
             f" {cx + w:.2f},{cy + k:.2f} {cx + w:.2f},{cy:.2f}", width),
        path(f"M {cx - w:.2f},{cy:.2f} C {cx - w * 0.78:.2f},{cy + k * thin:.2f}"
             f" {cx + w * 0.78:.2f},{cy + k * thin:.2f} {cx + w:.2f},{cy:.2f}",
             width),
    ]


def leaf(x, y, nx, ny, length=6.0, fat=0.34, width=0.7):
    """A pointed almond from (x, y) towards (nx, ny). Laurel, wheat, feathers."""
    m = math.hypot(nx, ny) or 1.0
    nx, ny = nx / m, ny / m
    px, py = -ny * length * fat, nx * length * fat
    hx, hy = x + nx * length / 2, y + ny * length / 2
    tx, ty = x + nx * length, y + ny * length
    return path(f"M {x:.2f},{y:.2f} Q {hx + px:.2f},{hy + py:.2f}"
                f" {tx:.2f},{ty:.2f} Q {hx - px:.2f},{hy - py:.2f}"
                f" {x:.2f},{y:.2f} Z", width)


def scallops(cx, cy, r, out_r, n, width=0.8, first=-90.0):
    """A ring of outward bumps - a mane, not a starburst."""
    res = []
    for i in range(n):
        a0 = first + 360.0 * i / n
        a1 = first + 360.0 * (i + 1) / n
        x0, y0 = on(cx, cy, r, a0)
        x1, y1 = on(cx, cy, r, a1)
        mx, my = on(cx, cy, out_r, (a0 + a1) / 2)
        res.append(path(f"M {x0:.2f},{y0:.2f} Q {mx:.2f},{my:.2f}"
                        f" {x1:.2f},{y1:.2f}", width))
    return res


# --- numerals --------------------------------------------------------------
# Roman numerals need three glyphs, so they are drawn rather than set. That
# keeps a font out of the deck entirely and, more to the point, lets the
# firmware draw exactly what the preview draws - a serif face is the one
# thing a renderer on the board could not have matched.

# The Fool is 0, so the set is four glyphs, not three.
GLYPH_W = {"0": 6.0, "I": 2.6, "V": 7.0, "X": 7.0}
GLYPH_GAP = 2.6


def glyph(ch, x, y, h, width=HAIR):
    """One numeral glyph, sitting on the baseline y, centred on x."""
    half, top = GLYPH_W[ch] / 2.0, y - h
    if ch == "0":
        return [ellipse(x, y - h / 2.0, half, h / 2.0, width)]
    if ch == "I":
        return [path(f"M {x:.2f},{top:.2f} L {x:.2f},{y:.2f}", width),
                path(f"M {x - half:.2f},{top:.2f} L {x + half:.2f},{top:.2f}",
                     width),
                path(f"M {x - half:.2f},{y:.2f} L {x + half:.2f},{y:.2f}",
                     width)]
    if ch == "V":
        return [path(f"M {x - half:.2f},{top:.2f} L {x:.2f},{y:.2f}"
                     f" L {x + half:.2f},{top:.2f}", width)]
    return [path(f"M {x - half:.2f},{top:.2f} L {x + half:.2f},{y:.2f}", width),
            path(f"M {x + half:.2f},{top:.2f} L {x - half:.2f},{y:.2f}", width)]


def numeral(s, cx, baseline, h=9.0, width=HAIR):
    """A Roman numeral, centred on cx and sitting on the baseline."""
    total = sum(GLYPH_W[c] for c in s) + GLYPH_GAP * (len(s) - 1)
    x = cx - total / 2.0
    out = []
    for c in s:
        out += glyph(c, x + GLYPH_W[c] / 2.0, baseline, h, width)
        x += GLYPH_W[c] + GLYPH_GAP
    return out


def polyline(pts, width=HAIR, close=False):
    d = "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
    return path(d + (" Z" if close else ""), width)
