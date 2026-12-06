#!/usr/bin/env python3
"""
The key: one chart that teaches how to read a wordless card.

The cards carry no titles and no numerals, so the deck has to be learnable
from something. This draws that something - every rank's figure in a row,
and the four suit treatments side by side - from the same code the cards
use, so the chart cannot describe a deck that is no longer being built.

    out/key.svg

Run:
    uv run python graphics/cards/key.py
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import cards as C  # noqa: E402
from crown.cards.deck import DECK, MAJORS, RANKS, SUITS, SUIT_TITLES  # noqa: E402
from draw import ROMAN  # noqa: E402
from majors import MAJOR_ART  # noqa: E402

PAGE_W, PAGE_H = 1000, 782
PAPER = "#0b0b0d"
MUTED = "#8a8a93"

# What the suit actually keys to on this device. From software/crown/cards/deck.json via
# software/crown/cards/deck.py - "reads" is the human label, which is MOVEMENT for Wands
# because it is the one suit that comes from no band at all.
BANDS = {s["name"]: (s["reads"], s["short"]) for s in DECK["suits"]}

# The rank row is drawn in one treatment so the skeleton is what you see.
NEUTRAL = "swords"


def label(s, x, y, size, fill=MUTED, spacing=1.6, anchor="middle"):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}"'
            f' font-family="Georgia, Times New Roman, serif"'
            f' letter-spacing="{spacing}" text-anchor="{anchor}">{s}</text>')


def cell(suit, n, cx, cy, r, ring):
    out = [f'<g transform="translate({cx},{cy})">',
           C.circle(0, 0, ring, 1.0)]
    out += C.figure(suit, n, r)
    out.append("</g>")
    return out


def build():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {PAGE_W} {PAGE_H}"'
         f' width="{PAGE_W}">',
         f'<rect width="{PAGE_W}" height="{PAGE_H}" fill="{PAPER}"/>',
         label("READING THE CARDS", 40, 52, 19, C.INK, 4.0, "start"),
         label("ten pips, each a star built by the same rule &#183; four "
               "courts, each its own picture &#183; the suit is only how "
               "they are drawn, and the lit stone says it anyway",
               40, 76, 12.5, MUTED, 0.6, "start")]

    # --- the fourteen ranks, two rows of seven --------------------------
    o.append(label("THE RANK", 40, 124, 13, C.INK, 3.2, "start"))
    o.append(f'<line x1="40" y1="134" x2="{PAGE_W - 40}" y2="134"'
             f' stroke="{MUTED}" stroke-width="0.6"/>')

    cw, ch = 131, 168
    x0 = (PAGE_W - 7 * cw) / 2 + cw / 2
    for i, rank in enumerate(RANKS):
        n = i + 1
        cx = x0 + (i % 7) * cw
        cy = 212 + (i // 7) * ch
        o += cell(NEUTRAL, n, cx, cy, 30.0, 44.0)
        o.append(label(rank.upper(), cx, cy + 64, 11, C.INK, 2.4))
        o.append(label(str(n), cx, cy + 80, 10, MUTED, 1.0))

    o.append(label("Ace to Ten are one rule: n points round a circle, joined "
                   "by stepping round &#183; the four courts are not a rule at "
                   "all - a lantern, a helm, a diadem, a crown",
                   PAGE_W / 2, 212 + ch + 100, 11, MUTED, 0.6))

    # --- the four treatments --------------------------------------------
    top = 212 + ch + 146
    o.append(label("HOW THEY ARE DRAWN", 40, top, 13, C.INK, 3.2, "start"))
    o.append(f'<line x1="40" y1="{top + 10}" x2="{PAGE_W - 40}" y2="{top + 10}"'
             f' stroke="{MUTED}" stroke-width="0.6"/>')

    sw = 200
    sx = (PAGE_W - 4 * sw) / 2 + sw / 2
    for i, suit in enumerate(SUITS):
        cx = sx + i * sw
        cy = top + 92
        o += cell(suit, 7, cx, cy, 30.0, 44.0)
        band, mood = BANDS[suit]
        o.append(label(SUIT_TITLES[suit].upper(), cx, cy + 68, 13, C.INK, 3.0))
        o.append(label(f"{band} &#183; {mood}", cx, cy + 85, 10.5, MUTED, 0.8))

    o.append(label("the same Seven, four ways: bowed and open &#183; "
                   "straight and spiked &#183; shut inside rings &#183; "
                   "rays leaving",
                   PAGE_W / 2, top + 196, 11, MUTED, 0.6))
    o.append("</svg>")
    return "\n".join(o)


MAJ_COLS = 6
MAJ_CW, MAJ_CH = 158, 196


def build_majors():
    """The second chart. The minors have a rule to learn; the majors have
    twenty-two pictures, so the chart simply is the key."""
    w = MAJ_COLS * MAJ_CW + 80
    rows = (len(MAJORS) + MAJ_COLS - 1) // MAJ_COLS
    h = 128 + rows * MAJ_CH
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}"'
         f' width="{w}">',
         f'<rect width="{w}" height="{h}" fill="{PAPER}"/>',
         label("THE TWENTY-TWO", 40, 52, 19, C.INK, 4.0, "start"),
         label("no rule here - each one is its own picture, and the numeral "
               "is on the card because twenty-two of them is a lot to learn "
               "cold",
               40, 76, 12.5, MUTED, 0.6, "start"),
         f'<line x1="40" y1="100" x2="{w - 40}" y2="100"'
         f' stroke="{MUTED}" stroke-width="0.6"/>']
    x0 = (w - MAJ_COLS * MAJ_CW) / 2 + MAJ_CW / 2
    for i, name in enumerate(MAJORS):
        cx = x0 + (i % MAJ_COLS) * MAJ_CW
        cy = 100 + 86 + (i // MAJ_COLS) * MAJ_CH
        o.append(f'<g transform="translate({cx},{cy})">')
        o += MAJOR_ART[i]()
        o.append("</g>")
        o.append(label(ROMAN[i], cx, cy + 74, 12, C.INK, 2.4))
        o.append(label(name.upper(), cx, cy + 90, 10.5, MUTED, 1.4))
    o.append("</svg>")
    return "\n".join(o)


def main():
    os.makedirs(C.OUT, exist_ok=True)
    for name, svg in (("key.svg", build()), ("key-majors.svg", build_majors())):
        out = os.path.join(C.OUT, name)
        open(out, "w").write(svg)
        print("wrote", os.path.relpath(out, os.path.dirname(HERE)))


if __name__ == "__main__":
    main()
