#!/usr/bin/env python3
"""
Does the board draw the same deck as the generator?

Renders all 78 cards with ./card_check - which is lib/crown_cards built for
this Mac, unchanged - rasterises graphics/cards/cards.py's SVGs the way the panel will
see them, and compares.

The metric is not "how many pixels differ". On line art a stroke that moved
by one pixel makes every pixel on it differ, and that is not a lost stroke.
So each image is dilated by one pixel and what the other has outside that is
counted; a stroke has to be missing, or somewhere else entirely, to show up.

Two things are deliberately not compared, and both are the panel being
honest rather than the renderer being wrong:

  * sub-pixel stroke widths. The deck draws some lines at 0.6 to 0.8, which
    is a grey hint in an SVG and a whole lit pixel on the hardware. The
    reference raster clamps them to 1.0 first.
  * anti-aliasing. The SVG is supersampled and cut at 50% coverage; the
    renderer plots whole pixels. They agree to about a pixel, which is what
    the dilation allows for.

Run:
    make cards            (from software/firmware/bc_eye/test/host)
"""

from __future__ import annotations

import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
SVG = os.path.join(ROOT, "graphics", "cards", "out")
PGM = os.path.join(HERE, "pgm")
W, H, SS = 128, 296, 8
TOLERANCE = 0.01          # of lit pixels, before a card is called a failure

SUITS = ("cups", "swords", "pentacles", "wands")


def env():
    e = os.environ.copy()
    brew = "/opt/homebrew/lib"
    if os.path.isdir(brew):
        e["DYLD_FALLBACK_LIBRARY_PATH"] = (
            brew + ":" + e.get("DYLD_FALLBACK_LIBRARY_PATH", ""))
    return e


def names():
    out = [f"{s}-{r:02d}" for s in SUITS for r in range(1, 15)]
    return out + [f"major-{i:02d}" for i in range(22)]


def reference(name, tmp):
    """The SVG as the panel would see it: hairlines at one pixel, 50% cut."""
    from PIL import Image
    src = open(os.path.join(SVG, name + ".svg")).read()
    src = re.sub(r'stroke-width="0\.[0-9]+"', 'stroke-width="1.0"', src)
    svg = os.path.join(tmp, name + ".svg")
    png = os.path.join(tmp, name + ".png")
    open(svg, "w").write(src)
    subprocess.run(["cairosvg", svg, "-o", png, "--output-width", str(W * SS),
                    "--output-height", str(H * SS)], check=True, env=env())
    im = Image.open(png).convert("L").resize((W, H), Image.BOX)
    return im.point(lambda v: 255 if v >= 128 else 0)


def rendered(name):
    from PIL import Image
    return Image.open(os.path.join(PGM, name + ".pgm")).convert("L").point(
        lambda v: 255 if v >= 128 else 0)


def main():
    try:
        from PIL import ImageChops, ImageFilter  # noqa: F401
    except ImportError:
        sys.exit("needs Pillow: python3 -m pip install pillow")
    from PIL import ImageChops, ImageFilter

    os.makedirs(PGM, exist_ok=True)
    subprocess.run([os.path.join(HERE, "card_check"), PGM], check=True)

    import tempfile
    worst = (0.0, None)
    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        for name in names():
            a = reference(name, tmp)
            b = rendered(name)
            ad = a.filter(ImageFilter.MaxFilter(3))
            bd = b.filter(ImageFilter.MaxFilter(3))
            extra = sum(1 for p in ImageChops.subtract(b, ad)
                        .get_flattened_data() if p)
            gone = sum(1 for p in ImageChops.subtract(a, bd)
                       .get_flattened_data() if p)
            lit = sum(1 for p in a.get_flattened_data() if p)
            d = max(extra, gone)
            share = d / max(lit, 1)
            if share > worst[0]:
                worst = (share, name)
            if share > TOLERANCE:
                failures.append((name, d, lit, extra, gone))

    print(f"78 cards compared, worst {worst[0] * 100:.2f}% on {worst[1]}")
    if not failures:
        print("the board draws the deck.")
        return 0
    print(f"{len(failures)} over the {TOLERANCE * 100:.0f}% tolerance:")
    for name, d, lit, extra, gone in failures:
        print(f"  {name:<14} {d:5d} of {lit:5d} lit "
              f"({d / max(lit, 1) * 100:5.1f}%)  "
              f"extra {extra}, missing {gone}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
