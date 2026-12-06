#!/usr/bin/env python3
"""
Draw a sliced plate's first layer from its gcode, coloured per object.

This is the arrangement check. The slicer will refuse a plate that genuinely
does not fit, but it will happily place an object somewhere daft, and the
gcode is the only record of where things actually went.

Run:
    ~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/plate_svg.py \
        [print/plate_1.gcode] [print/plate_1.svg]
"""

from __future__ import annotations

import math
import os
import re
import sys

BED = 256.0          # A1
COLOURS = ["#2f6fdb", "#d9534f", "#2e9e5b", "#b07d2b", "#7a4fc0", "#c0497a"]


def first_layer(path):
    """[(object, x0, y0, x1, y1)] for every extruding move on layer 1."""
    obj, rel, x, y, last_e, layer = None, True, 0.0, 0.0, 0.0, 0
    segs = []
    for line in open(path, errors="ignore"):
        s = line.strip()
        if s.startswith("; printing object"):
            obj = s.split("; printing object", 1)[1].split(" id:")[0].strip()
        elif s.startswith("; stop printing object"):
            obj = None
        elif s.startswith(";LAYER_CHANGE"):
            layer += 1
            if layer > 1:
                break
        elif s.startswith("M82"):
            rel = False
        elif s.startswith("M83"):
            rel = True
        elif s.startswith("G92"):
            m = re.search(r"E(-?[\d.]+)", s)
            if m:
                last_e = float(m.group(1))
        elif s.startswith(("G0 ", "G1 ", "G2 ", "G3 ")):
            nx, ny, e, ci, cj = x, y, None, 0.0, 0.0
            for tok in s.split(";")[0].split()[1:]:
                if tok[0] == "X":
                    nx = float(tok[1:])
                elif tok[0] == "Y":
                    ny = float(tok[1:])
                elif tok[0] == "E":
                    e = float(tok[1:])
                elif tok[0] == "I":
                    ci = float(tok[1:])
                elif tok[0] == "J":
                    cj = float(tok[1:])
            extruding = e is not None and (e > 0 if rel else e > last_e + 1e-9)
            if extruding and s.startswith(("G2 ", "G3 ")):
                # arc fitting is on in the crown profiles: walk the arc as short chords
                cx, cy = x + ci, y + cj
                a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
                r = math.hypot(x - cx, y - cy)
                if s.startswith("G2 "):
                    while a1 >= a0:
                        a1 -= 2 * math.pi
                else:
                    while a1 <= a0:
                        a1 += 2 * math.pi
                k = max(2, int(abs(a1 - a0) * r / 0.3))
                px, py = x, y
                for i in range(1, k + 1):
                    t = a0 + (a1 - a0) * i / k
                    qx, qy = cx + r * math.cos(t), cy + r * math.sin(t)
                    segs.append((obj, px, py, qx, qy))
                    px, py = qx, qy
            elif extruding and (nx, ny) != (x, y):
                segs.append((obj, x, y, nx, ny))
            if e is not None and not rel:
                last_e = e
            x, y = nx, ny
    return segs


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "print", "plate_1.gcode")
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "print", "plate_1.svg")

    segs = first_layer(src)
    names = sorted({o for o, *_ in segs if o})
    colour = dict(zip(names, COLOURS))

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {BED:.0f} {BED:.0f}"'
           f' width="620">',
           f'<rect width="{BED:.0f}" height="{BED:.0f}" fill="#fbfbfc" stroke="#bbb"'
           f' stroke-width="0.8"/>']
    for o, x0, y0, x1, y1 in segs:
        out.append(f'<line x1="{x0:.2f}" y1="{BED - y0:.2f}" x2="{x1:.2f}"'
                   f' y2="{BED - y1:.2f}" stroke="{colour.get(o, "#aaa")}"'
                   f' stroke-width="0.42"/>')
    for i, n in enumerate(names):
        out.append(f'<rect x="6" y="{6 + i * 11}" width="7" height="7" fill="{colour[n]}"/>')
        out.append(f'<text x="17" y="{12.5 + i * 11}" font-family="sans-serif"'
                   f' font-size="7" fill="#333">{n}</text>')
    out.append("</svg>")
    open(dst, "w").write("\n".join(out))

    print(f"{os.path.relpath(dst, here)}  ({len(segs)} first-layer segments)")
    for n in names:
        pts = [(x, y) for o, x0, y0, x, y in segs if o == n]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        print(f"  {n:<22} X {min(xs):6.1f}..{max(xs):6.1f}   Y {min(ys):6.1f}..{max(ys):6.1f}")
    loose = [(x, y) for o, x0, y0, x, y in segs if not o]
    if loose:
        xs, ys = [p[0] for p in loose], [p[1] for p in loose]
        print(f"  {'<no object>':<22} X {min(xs):6.1f}..{max(xs):6.1f}   "
              f"Y {min(ys):6.1f}..{max(ys):6.1f}   (prime line, not a part)")


if __name__ == "__main__":
    main()
