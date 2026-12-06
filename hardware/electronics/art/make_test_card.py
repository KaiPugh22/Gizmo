#!/usr/bin/env python3
"""Draw a test card for the art pipeline: test-card.png, 1400 x 1800, black on white.

It has what a real card has: lines at the 0.15 and 0.2 mm limits, large filled shapes with
holes in them, hatching, and words that show at once if anything is mirrored. Needs only PIL.
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

S = 40          # px per mm
W, H = 35 * S, 45 * S
FONT = "/System/Library/Fonts/Supplemental/Georgia.ttf"


def mmw(x):
    return max(1, int(round(x * S)))


def draw(path):
    im = Image.new("1", (W, H), 1)
    d = ImageDraw.Draw(im)
    # two border lines, one thick, one at the limit; both run through the headers
    d.rounded_rectangle([1.2 * S, 1.2 * S, W - 1.2 * S, H - 1.2 * S], radius=2 * S, outline=0, width=mmw(0.4))
    d.rounded_rectangle([1.9 * S, 1.9 * S, W - 1.9 * S, H - 1.9 * S], radius=1.5 * S, outline=0, width=mmw(0.15))
    cx, cy = 17.5 * S, 18 * S
    # sun rays: alternating 0.15 and 0.25 mm lines
    for i in range(72):
        a = 2 * math.pi * i / 72
        r0, r1 = 9.2 * S, (11.8 if i % 2 else 10.6) * S
        d.line([cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + r1 * math.cos(a), cy + r1 * math.sin(a)],
               fill=0, width=mmw(0.15 if i % 2 else 0.25))
    # a big solid disc with a crescent and stars taken out: the large filled area, with holes
    d.ellipse([cx - 9 * S, cy - 9 * S, cx + 9 * S, cy + 9 * S], fill=0)
    d.ellipse([cx - 8.2 * S, cy - 8.2 * S, cx + 8.2 * S, cy + 8.2 * S], fill=1)
    d.ellipse([cx - 7.6 * S, cy - 7.6 * S, cx + 7.6 * S, cy + 7.6 * S], fill=0)
    d.ellipse([cx - 4.2 * S, cy - 7.4 * S, cx + 8.2 * S, cy + 5.8 * S], fill=1)
    for sx, sy, r in ((-5.4, -3, 0.8), (-5.8, 3.6, 0.6), (-1.8, 5.8, 0.5), (2.2, 6.3, 0.7), (5, 5.3, 0.45)):
        pts = []
        for k in range(10):
            a = math.pi * k / 5 - math.pi / 2
            q = r if k % 2 == 0 else r * 0.42
            pts.append((cx + (sx + q * math.cos(a)) * S, cy + (sy + q * math.sin(a)) * S))
        d.polygon(pts, fill=1)
    # hatching at 0.2 mm line, 0.3 mm gap, in the strip under the test pad labels
    x0, x1, y0, y1 = 9 * S, 26 * S, 36.5 * S, 37.8 * S
    y = y0
    while y < y1:
        d.line([x0, y, x1, y], fill=0, width=mmw(0.2))
        y += 0.5 * S
    # words: asymmetric on purpose
    f1 = ImageFont.truetype(FONT, int(2.2 * S))
    f2 = ImageFont.truetype(FONT, int(1.3 * S))
    d.text((22.4 * S, 3.6 * S), "BC-EYE", font=f2, fill=0, anchor="mm")
    d.text((cx, 30.4 * S), "THE EYE", font=f1, fill=0, anchor="mm")
    # a top-right arrow: if the art is rotated or mirrored it points somewhere else
    ax, ay = 31.6 * S, 9.5 * S
    d.polygon([(ax, ay - 1.5 * S), (ax - 1 * S, ay), (ax + 1 * S, ay)], fill=0)
    d.line([ax, ay, ax, ay + 2 * S], fill=0, width=mmw(0.4))
    im.save(path, dpi=(1016, 1016))


if __name__ == "__main__":
    draw(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "test-card.png"))
