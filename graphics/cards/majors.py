#!/usr/bin/env python3
"""
The twenty-two Major Arcana, one drawing each.

Nothing here is generated. The minors have a rule - n points joined by
stepping round - and the majors deliberately have none: each is its own
emblem, the way the references treat them, and the only thing they share is
the hand. If one of them is wrong, edit that one function; it cannot break
any of the others.

Everything is drawn about (0, 0) inside roughly x +-32, y -44..+40, and
cards.py places it. Keeping them small and scaling up at placement means
these coordinates read at the same scale as the court drawings, so the two
sets stay in proportion with each other.
"""

from __future__ import annotations

import math
import os
import sys

from draw import (  # noqa: F401
    HAIR, HEAVY, INK, RED, YELLOW, accent, arc, burst, circle, crescent, dot,
    ellipse, leaf, lemniscate, on, path, points, polyline, scallops, spokes,
    star,
)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from crown.cards.deck import DECK  # noqa: E402


# 0 ---------------------------------------------------------------------
def fool():
    """An open ring, and a star stepping out of the gap onto nothing."""
    return [
        arc(0, 0, 22, -52, 232, HAIR),
    ] + accent([
        star(14, -22, 5.5),
    ]) + [
        dot(0, 0, 2.0),
        path("M -30,34 L 2,34", HAIR),          # the ledge
        path("M 2,34 L 9,39", 0.8),             # and where it gives out
    ]


# I ---------------------------------------------------------------------
def magician():
    """As above, so below: the lemniscate over an upright wand and a table."""
    return [
    ] + accent([
        lemniscate(0, -32, 12, 9),
    ]) + [
        path("M 0,-18 L 0,14", HAIR),
        dot(0, -20, 1.8),
        path("M -26,20 L 26,20", HAIR),
        path("M -26,20 L -26,34", 0.8),
        path("M 26,20 L 26,34", 0.8),
        dot(-13, 16, 1.6),
        dot(13, 16, 1.6),
    ]


# II --------------------------------------------------------------------
def high_priestess():
    """Two pillars and the veil between them, a crescent above."""
    out = []
    for sx in (-1, 1):
        out.append(path(f"M {sx * 22},-24 L {sx * 22},32", HAIR))
        out.append(path(f"M {sx * 16},-24 L {sx * 28},-24", HAIR))
        out.append(path(f"M {sx * 16},32 L {sx * 28},32", HAIR))
    for y in (-14, -6, 2, 10, 18, 26):
        out.append(path(f"M -17,{y} L 17,{y}", 0.6))
    out += accent(crescent(0, -40, 10, 9))
    return out


# III -------------------------------------------------------------------
def empress():
    """Three ears of wheat under an arc of stars.

    Drawn as real ears - a stalk with grain leaning off it - because a plain
    fan of lines reads as a firework, which is what the first try did.
    """
    out = [path("M -11,20 C -4,26 4,26 11,20", HAIR)]
    for deg, ln in ((-114, 30), (-90, 37), (-66, 30)):
        tx, ty = on(0, 20, ln, deg)
        out.append(path(f"M 0,20 L {tx:.2f},{ty:.2f}", 0.8))
        ux, uy = (tx - 0) / ln, (ty - 20) / ln
        for t in (0.52, 0.66, 0.80, 0.94):
            gx, gy = tx * t, 20 + (ty - 20) * t
            for side in (-1, 1):
                dx = ux * 0.55 + side * -uy * 0.85
                dy = uy * 0.55 + side * ux * 0.85
                out.append(leaf(gx, gy, dx, dy, 6.5, 0.4, 0.7))
        out.append(leaf(tx, ty, ux, uy, 5.0, 0.35, 0.7))
    for deg in (-146, -118, -90, -62, -34):
        x, y = on(0, 20, 40, deg)
        out += accent([star(x, y, 3.2)])
    return out


# IV --------------------------------------------------------------------
def emperor():
    """A throne with ram's horns, and an orb set in its back."""
    out = [
        polyline([(-24, 34), (-24, -10), (24, -10), (24, 34)], HAIR),
        path("M -24,10 L 24,10", HAIR),
        path("M -31,10 L -31,20", 0.8),
        path("M 31,10 L 31,20", 0.8),
        path("M -31,10 L -24,10", 0.8),
        path("M 31,10 L 24,10", 0.8),
    ]
    out += accent([circle(0, 0, 6.0, HAIR), dot(0, 0, 1.8)])
    for sx in (-1, 1):
        out.append(path(
            f"M {sx * 24},-10 C {sx * 35},-13 {sx * 35},-30 {sx * 21},-30"
            f" C {sx * 12},-30 {sx * 12},-19 {sx * 20},-19", HAIR))
    return out


# V ---------------------------------------------------------------------
def hierophant():
    """A triple tiara above two crossed keys."""
    out = [path("M 0,-34 L 0,-44", HAIR), path("M -4,-40 L 4,-40", HAIR)]
    for w, y in ((20, -14), (16, -22), (12, -30)):
        out.append(polyline([(-w, y), (w, y), (w, y - 5), (-w, y - 5)],
                            HAIR, close=True))
    for sx in (-1, 1):
        out += accent([circle(sx * 15, -2, 4.4, HAIR)])
        out.append(path(f"M {sx * 11},1 L {-sx * 14},28", HAIR))
        out.append(path(f"M {-sx * 10},21 L {-sx * 16},23", 0.8))
        out.append(path(f"M {-sx * 12.5},25 L {-sx * 18.5},27", 0.8))
    return out


# VI --------------------------------------------------------------------
def lovers():
    """Two circles overlapping, and a sun over the join."""
    return [
        circle(-11, 10, 18, HAIR),
        circle(11, 10, 18, HAIR),
        star(0, 10, 5.5),
    ] + accent(burst(0, -26, 8.0, 13.5, 16, 0.7))


# VII -------------------------------------------------------------------
def chariot():
    """A winged wheel under a canopy of stars."""
    out = [circle(0, 14, 15, HAIR), circle(0, 14, 4.5, HAIR)]
    out += spokes(0, 14, 4.5, 15, 8, 0.7)
    for sx in (-1, 1):
        out.append(path(f"M {sx * 15},8 C {sx * 26},0 {sx * 34},4"
                        f" {sx * 35},12", HAIR))
        out.append(path(f"M {sx * 16},14 C {sx * 25},9 {sx * 30},12"
                        f" {sx * 32},18", 0.8))
    out.append(path("M -21,-14 L 21,-14", HAIR))
    out += accent([star(0, -26, 5.0), star(-14, -21, 3.2),
                   star(14, -21, 3.2)])
    return out


# VIII ------------------------------------------------------------------
def strength():
    """A lion, and the lemniscate over it.

    The mane is scalloped, not radial. Drawn as straight rays it came out as
    a second sun, and this deck already has one at XIX.
    """
    out = scallops(0, 12, 16, 29, 13, 0.8)
    out += [
        circle(0, 12, 15, HAIR),
        dot(-5.5, 7, 1.6),
        dot(5.5, 7, 1.6),
        path("M -8,4 L -3,2", 0.7),                      # brows
        path("M 8,4 L 3,2", 0.7),
        path("M 0,11 L -3.5,15 L 0,16.5 L 3.5,15 Z", HAIR),   # muzzle
        path("M 0,16.5 L 0,19", 0.7),
        path("M -8,19 C -4,23 -1,21 0,19", 0.8),
        path("M 8,19 C 4,23 1,21 0,19", 0.8),
    ] + accent([
        lemniscate(0, -30, 11, 8),
    ]) + [
    ]
    return out


# IX --------------------------------------------------------------------
def hermit():
    """An empty hood with a star where the face should be, and a staff."""
    return [
        path("M -22,34 C -27,2 -16,-36 0,-36 C 16,-36 27,2 22,34", HAIR),
        path("M -14,34 C -18,6 -10,-27 0,-27 C 10,-27 18,6 14,34", 0.8),
        path("M -22,34 L 22,34", HAIR),
    ] + accent([
        star(0, 4, 7.0),
    ]) + [
        path("M -31,16 L -31,40", HAIR),
        dot(-31, 11, 2.4),
    ]


# X ---------------------------------------------------------------------
def wheel():
    """A rimmed wheel, and a mark at each corner of the world."""
    out = [circle(0, 0, 26, HAIR), circle(0, 0, 22, 0.7), circle(0, 0, 6, HAIR)]
    out += spokes(0, 0, 6, 22, 8, 0.8)
    for deg in (-135, -45, 45, 135):
        x, y = on(0, 0, 35, deg)
        out += accent([star(x, y, 3.6)])
    return out


# XI --------------------------------------------------------------------
def justice():
    """A sword upright, the beam of a balance across it."""
    return accent([
        polyline([(0, -38), (4, -30), (4, 8), (-4, 8), (-4, -30)], HAIR,
                 close=True),
    ]) + [
        path("M -12,8 L 12,8", HAIR),
        path("M -2,8 L -2,22 L 2,22 L 2,8", 0.8),
        dot(0, 25, 2.4),
        path("M -28,-16 L 28,-16", HAIR),
        path("M -28,-16 L -28,-8", 0.7),
        path("M 28,-16 L 28,-8", 0.7),
        path("M -36,-8 C -33,3 -23,3 -20,-8 Z", HAIR),
        path("M 20,-8 C 23,3 33,3 36,-8 Z", HAIR),
    ]


# XII -------------------------------------------------------------------
def hanged_man():
    """Hung by the heel from a beam: a triangle the wrong way up, haloed."""
    out = [
        path("M -28,-36 L 28,-36", HAIR),
        path("M -28,-36 L -28,-28", 0.8),
        path("M 28,-36 L 28,-28", 0.8),
        path("M 0,-36 L 0,-18", HAIR),
        polyline([(-18, -18), (18, -18), (0, 20)], HAIR, close=True),
        dot(0, -4, 2.2),
    ]
    out += accent(spokes(0, -6, 23, 29, 20, 0.6))
    return out


# XIII ------------------------------------------------------------------
def death():
    """A scythe, and the sun going down behind it."""
    return [
        path("M 12,-38 L 12,32", HAIR),
        # the blade closes at both ends, so it reads as a blade and not
        # as a banner on a pole, which the open version did
        path("M 12,-34 C -6,-38 -24,-28 -31,-12", HAIR),
        path("M 12,-34 C -1,-29 -17,-21 -31,-12", HAIR),
        path("M 12,-2 L 22,-5", HAIR),              # the grip
        path("M 22,-5 L 22,1", 0.8),
        path("M -34,24 L 34,24", HAIR),
    ] + accent([
        arc(0, 24, 13, 180, 360, HAIR),
    ]) + [
        dot(-24, 16, 1.4),
        dot(26, 14, 1.4),
    ]


# XIV -------------------------------------------------------------------
def temperance():
    """Two vessels, and what passes between them."""
    return [
        polyline([(-28, -30), (-10, -30), (-13, -14), (-25, -14)], HAIR,
                 close=True),
        path("M -25,-14 C -25,-9 -13,-9 -13,-14", HAIR),
        polyline([(10, 12), (28, 12), (25, 28), (13, 28)], HAIR, close=True),
        path("M 13,28 C 13,33 25,33 25,28", HAIR),
        star(0, -38, 4.2),
    ] + accent([
        path("M -17,-8 C -13,4 3,8 16,12", HAIR),
        path("M -13,-9 C -9,2 5,5 18,9", 0.7),
    ])


# XV --------------------------------------------------------------------
def devil():
    """Horns, a star turned on its head, and what it has you by."""
    out = [
        # splayed wide and short. Tall and upright they read as ears.
        path("M -9,-15 C -20,-18 -27,-26 -25,-35 C -19,-30 -14,-23 -7,-19",
             HAIR),
        path("M 9,-15 C 20,-18 27,-26 25,-35 C 19,-30 14,-23 7,-19", HAIR),
        path("M -16,-12 L 16,-12", HAIR),
    ]
    pts = points(5, 14, 0, 6, first=90.0)       # point down: inverted
    order = [0, 2, 4, 1, 3, 0]
    out += accent([polyline([pts[i] for i in order], HAIR)])
    for sx in (-1, 1):
        out.append(ellipse(sx * 24, 24, 4.0, 6.0, 0.8))
        out.append(ellipse(sx * 24, 35, 4.0, 6.0, 0.8))
    return out


# XVI -------------------------------------------------------------------
def tower():
    """Struck, and the crown coming off."""
    return [
        polyline([(-16, 34), (-12, -16), (12, -16), (16, 34)], HAIR,
                 close=True),
        path("M -16,34 L 16,34", HAIR),
        polyline([(-8, 6), (-8, 18), (8, 18), (8, 6)], 0.8),
        path("M -6,-6 L 6,-6", 0.7),
        polyline([(-15, -24), (-15, -33), (-7.5, -28), (0, -38), (7.5, -28),
                  (15, -33), (15, -24)], HAIR, close=True),
    ] + accent([
        path("M 30,-40 L 13,-20 L 23,-18 L 7,2", HAIR),
    ])


# XVII ------------------------------------------------------------------
def star_card():
    """One star over the water, with its lesser ones about it."""
    out = accent(burst(0, -20, 9.0, 26.0, 16, 0.8, alt=17.0))
    for deg in (-166, -124, -56, -14, 10, 170):
        x, y = on(0, -20, 29, deg)
        out.append(star(x, y, 3.2))
    out += [
        polyline([(-25, 12), (-11, 12), (-14, 25), (-22, 25)], HAIR,
                 close=True),
        polyline([(11, 12), (25, 12), (22, 25), (14, 25)], HAIR, close=True),
        path("M -18,27 C -18,32 -15,35 -12,38", 0.8),
        path("M 18,27 C 18,32 15,35 12,38", 0.8),
    ]
    return out


# XVIII -----------------------------------------------------------------
def moon():
    """A crescent held inside the whole disc, two towers, and the dew."""
    out = [circle(0, -12, 21, 0.6)]
    out += accent(crescent(0, -22, 12, 15))
    for sx in (-1, 1):
        out.append(polyline([(sx * 20, 36), (sx * 20, 14), (sx * 28, 14),
                             (sx * 28, 36)], HAIR))
        out.append(path(f"M {sx * 20},14 L {sx * 24},8 L {sx * 28},14", HAIR))
    for x, y in ((-9, 20), (0, 27), (9, 20)):
        out.append(path(f"M {x},{y} C {x - 3},{y + 5} {x + 3},{y + 5}"
                        f" {x},{y} Z", 0.8))
    return out


# XIX -------------------------------------------------------------------
def sun():
    """The plain sun over a wall. No face: Strength has the face."""
    out = accent(burst(0, -12, 16.0, 32.0, 24, 0.8, alt=25.0))
    out += [
        path("M -30,26 L 30,26", HAIR),
        path("M -30,26 L -30,38", HAIR),
        path("M 30,26 L 30,38", HAIR),
        path("M -30,32 L 30,32", 0.6),
        path("M -15,26 L -15,32", 0.6),
        path("M 15,26 L 15,32", 0.6),
        path("M -22,32 L -22,38", 0.6),
        path("M 0,32 L 0,38", 0.6),
        path("M 22,32 L 22,38", 0.6),
    ]
    return out


# XX --------------------------------------------------------------------
def judgement():
    """A horn sounded, and three answering it."""
    out = accent([
        polyline([(-28, -22), (10, -24), (26, -36), (26, -6), (10, -18),
                  (-28, -16)], HAIR, close=True),
    ]) + [
        dot(-30, -19, 2.2),
        path("M -8,-21 L -8,-17", 0.7),
        path("M 2,-22 L 2,-18", 0.7),
    ]
    out.append(path("M -34,30 L 34,30", HAIR))
    for x, h in ((-18, 14), (0, 20), (18, 14)):
        out.append(path(f"M {x},30 L {x},{30 - h}", HAIR))
        out.append(dot(x, 30 - h - 3.0, 2.6))
    return out


# XXI -------------------------------------------------------------------
def world():
    """A laurel wreath closed round it, and a mark at each corner."""
    out = [ellipse(0, 0, 20, 30, 0.8)]
    for i in range(16):
        a = 2.0 * math.pi * i / 16
        x, y = 20 * math.cos(a), 30 * math.sin(a)
        # outward normal of the ellipse, then leant along it so the leaves
        # lie the way laurel does rather than bristling straight out
        nx, ny = math.cos(a) / 20, math.sin(a) / 30
        tx, ty = -math.sin(a) * 20, math.cos(a) * 30
        lean = 0.55 if i % 2 == 0 else -0.55
        out.append(leaf(x, y, nx * 60 + tx * lean / 5,
                        ny * 60 + ty * lean / 5, 10.0, 0.2, 0.7))
    out.append(path("M -5,30 C -2,34 2,34 5,30", HAIR))      # the tie
    out += accent([star(0, 0, 9.0)])
    for x, y in ((-30, -36), (30, -36), (-30, 36), (30, 36)):
        out.append(star(x, y, 3.8))
    return out


MAJOR_ART = [
    fool, magician, high_priestess, empress, emperor, hierophant, lovers,
    chariot, strength, hermit, wheel, justice, hanged_man, death, temperance,
    devil, tower, star_card, moon, sun, judgement, world,
]


# Which of the panel's two spare inks each major takes. Chosen per card, not
# by a rule: the Sun is yellow because it is the sun, the Tower is red
# because it is being struck. Mostly yellow, so that the red ones land.
# Which ink each major's accent group takes. From software/crown/cards/deck.json, which also
# names what each drawing is of; graphics/cards/STYLE.md, 'One map', says why it lives there.
MAJOR_ACCENT = [{"white": INK, "red": RED, "yellow": YELLOW}[m["accent"]]
                for m in DECK["majors"]]
assert len(MAJOR_ACCENT) == len(MAJOR_ART)
