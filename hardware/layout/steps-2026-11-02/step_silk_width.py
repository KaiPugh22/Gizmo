#!/usr/bin/env python3
"""BC-EYE: raise every silk line under 0.15 mm to 0.15 mm, JLC's limit. KiCad's Python.

    step_silk_width.py BOARD.kicad_pcb --out OTHER.kicad_pcb

Touches only the line width of silk graphics, on footprints and on the board. Filled shapes keep
their fill. Moves nothing and removes nothing. The source file is never written, and --out must
differ from it. Run it after the last silk step. A second run finds nothing to do.
"""
import os
import sys

import pcbnew

LIMIT = pcbnew.FromMM(0.15)
keep = []


def main():
    src, flag, dst = sys.argv[1:4]
    if flag != "--out" or os.path.abspath(src) == os.path.abspath(dst):
        sys.exit("usage: step_silk_width.py BOARD.kicad_pcb --out OTHER.kicad_pcb")
    b = pcbnew.LoadBoard(src)
    keep.append(b)
    n = 0
    items = list(b.GetDrawings())
    for f in b.GetFootprints():
        keep.append(f)
        items += list(f.GraphicalItems())
    for it in items:
        keep.append(it)
        if it.Type() == pcbnew.PCB_SHAPE_T and it.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and 0 < it.GetWidth() < LIMIT:
            it.SetWidth(LIMIT)
            n += 1
    pcbnew.SaveBoard(dst, b, True)
    print("silk lines widened:", n)
    sys.stdout.flush()
    os._exit(0)


main()
