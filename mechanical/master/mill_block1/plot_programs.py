"""
Pictures of block 1's two programs: every cutting move seen from above in the
machine's own frame, one colour per bit, and the star chart close up.

    ~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/plot_programs.py
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nc_sim as N   # noqa: E402

COL = {20: (150, 150, 150), 12: (30, 120, 220), 9: (0, 170, 170), 5: (0, 200, 90), 3: (230, 140, 0), 2: (200, 0, 60)}
NAME = {20: "T20 compression", 12: "T12 3.0 pilots", 9: "T9 2.0 pilots", 5: "T5 1.0 pilots", 3: "T3 countersinks", 2: "T2 star chart"}


def draw(path, title, out, S=5, box=None):
    pts, _, _ = N.moves(path)
    x0, y0, x1, y1 = box or (-5, -5, N.W + 5, N.L + 5)
    w, h = int((x1 - x0) * S), int((y1 - y0) * S)
    im = Image.new("RGB", (w, h + 60), "white"); dr = ImageDraw.Draw(im)
    T = lambda x, y: ((x - x0) * S, 60 + (y1 - y) * S)
    dr.rectangle([T(0, N.L), T(N.W, 0)], outline="black", width=2)
    prev = None; used = set()
    for (x, y, z, tool, rapid) in pts:
        if x is None:
            prev = None; continue
        if prev and not rapid and z < 0.5:
            c = COL.get(tool, (0, 0, 0)); used.add(tool)
            wdt = 1 if tool in (20,) else 2
            dr.line([T(prev[0], prev[1]), T(x, y)], fill=c, width=wdt)
        prev = (x, y)
    dr.text((8, 6), title, fill="black")
    xx = 8
    for t in sorted(used, key=lambda t: list(COL).index(t) if t in COL else 99):
        dr.rectangle([xx, 30, xx + 14, 44], fill=COL.get(t, (0, 0, 0))); dr.text((xx + 18, 31), NAME.get(t, "T%s" % t), fill="black"); xx += 150
    im.save(out)


if __name__ == "__main__":
    nc = os.path.join(HERE, "nc")
    draw(os.path.join(nc, "block1_TOP.cnc"), "TOP SIDE, seen from above as it sits on the machine (X right, Y away)", os.path.join(HERE, "program_TOP.png"))
    draw(os.path.join(nc, "block1_BOTTOM.cnc"), "BOTTOM SIDE, turned over like a page, seen from above as it sits on the machine", os.path.join(HERE, "program_BOTTOM.png"))
    draw(os.path.join(nc, "block1_BOTTOM.cnc"), "BOTTOM SIDE close up: the band covers' star chart (red, T2) and countersinks (orange, T3)",
         os.path.join(HERE, "program_BOTTOM_covers.png"), S=9, box=(2, 2, 70, 175))
