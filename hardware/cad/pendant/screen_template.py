#!/usr/bin/env python3
"""
What of the screen you can actually see through the bezel.

The window is an octagon - a rectangle with its four corners cut at 45° - so
the framebuffer's corners are masked by the case. Anything drawn there is
simply never seen. This works out where that boundary falls IN PIXELS and
writes a 1:1 template to design card art against.

    screen-template.svg   296 x 128 at one unit per pixel

Numbers come from pendant.py, so the template follows the case: change
WIN_CHAMFER or WIN_OVER and re-run.

Run:
    ~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/screen_template.py
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pendant as P  # noqa: E402

PX_LONG = 296        # framebuffer, long axis (GxEPD2 width() at rotation 1)
PX_SHORT = 128       # framebuffer, short axis


def geometry():
    """Returns the corner cut and the safe inset, in pixels."""
    # Half sizes, mm. u is across the screen, v along it.
    p, q = P.ACTIVE_W / 2, P.ACTIVE_L / 2
    a, b = P.APER_W / 2, P.APER_L / 2

    # The 45° chamfer in the (+u, +v) quadrant is the line |u| + |v| = k.
    k = a + b - P.WIN_CHAMFER

    cut_v = q - (k - p)          # how far in from the end it bites
    cut_u = p - (k - q)          # how far in from the side

    # A centred rectangle survives if its own corner is inside that line.
    inset = max(0.0, (p + q - k) / 2)

    mm_long = P.ACTIVE_L / PX_LONG
    mm_short = P.ACTIVE_W / PX_SHORT
    return {
        "mm_long": mm_long,
        "mm_short": mm_short,
        "cut_long_px": cut_v / mm_long,
        "cut_short_px": cut_u / mm_short,
        "inset_long_px": inset / mm_long,
        "inset_short_px": inset / mm_short,
        "cut_mm": cut_v,
        "inset_mm": inset,
    }


def svg(g, path):
    cl, cs = g["cut_long_px"], g["cut_short_px"]
    W, H = PX_LONG, PX_SHORT
    octagon = [(cl, 0), (W - cl, 0), (W, cs), (W, H - cs),
               (W - cl, H), (cl, H), (0, H - cs), (0, cs)]
    pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in octagon)

    il = g["inset_long_px"]
    isx = g["inset_short_px"]

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-14 -14 {W + 28} {H + 40}"'
         f' width="{(W + 28) * 3}">',
         '<style>text{font:6px sans-serif;fill:#555}'
         '.d{font:4.5px sans-serif;fill:#b23}</style>',
         # everything the framebuffer can address
         f'<rect x="0" y="0" width="{W}" height="{H}" fill="#e9544733" stroke="#b23"'
         f' stroke-width="0.6"/>',
         # what survives the bezel
         f'<polygon points="{pts}" fill="#fff" stroke="#111" stroke-width="0.8"/>',
         # a rectangle that fits inside it
         f'<rect x="{il:.2f}" y="{isx:.2f}" width="{W - 2 * il:.2f}"'
         f' height="{H - 2 * isx:.2f}" fill="none" stroke="#2f6fdb"'
         f' stroke-width="0.6" stroke-dasharray="4 3"/>',
         f'<text x="0" y="-5">0,0</text>',
         f'<text x="{W}" y="-5" text-anchor="end">{W} x {H} px</text>',
         f'<text x="{W / 2:.0f}" y="{H + 11}" text-anchor="middle">'
         f'white = seen through the bezel &#183; red = masked by the case &#183; '
         f'dashed = largest centred rectangle</text>',
         f'<text x="{W / 2:.0f}" y="{H + 20}" text-anchor="middle" class="d">'
         f'corner cut {cl:.0f} x {cs:.0f} px &#183; safe rect '
         f'{W - 2 * il:.0f} x {H - 2 * isx:.0f} px at ({il:.0f}, {isx:.0f})</text>',
         '</svg>']
    open(path, "w").write("\n".join(o))


def main():
    g = geometry()
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "screen-template.svg")
    svg(g, out)

    il, isx = g["inset_long_px"], g["inset_short_px"]
    sx, sy = int(il + 0.999), int(isx + 0.999)
    sw, sh = PX_LONG - 2 * sx, PX_SHORT - 2 * sy

    print(f"framebuffer        {PX_LONG} x {PX_SHORT} px "
          f"({P.ACTIVE_L:.3f} x {P.ACTIVE_W:.3f} mm)")
    print(f"pixel pitch        {g['mm_long']:.5f} mm long, "
          f"{g['mm_short']:.5f} mm short")
    print(f"window             {P.APER_L:.2f} x {P.APER_W:.2f} mm, "
          f"{P.WIN_CHAMFER:.0f} mm corner cuts")
    print()
    print(f"each corner loses a right triangle of "
          f"{g['cut_long_px']:.1f} x {g['cut_short_px']:.1f} px "
          f"({g['cut_mm']:.2f} mm on both legs)")
    print(f"largest centred rectangle  {sw} x {sh} px at ({sx}, {sy})")
    print()
    print("for the firmware:")
    print(f"  constexpr int SAFE_X = {sx}, SAFE_Y = {sy};")
    print(f"  constexpr int SAFE_W = {sw}, SAFE_H = {sh};")
    print(f"  constexpr int CORNER_CUT = {int(max(g['cut_long_px'], g['cut_short_px']) + 0.999)};")
    print()
    print("wrote", os.path.relpath(out, here))


if __name__ == "__main__":
    main()
