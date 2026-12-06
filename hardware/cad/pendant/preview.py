#!/usr/bin/env python3
"""
Line-drawing previews of the pendant, written beside pendant.py as SVG.

    preview-front.svg   the face, to hold against the sketch
    preview-back.svg    the back plate, screws and standoffs
    preview-iso.svg     the two shells and the module, apart

Run:
    ~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/preview.py
"""

from __future__ import annotations

import os
import sys

# -I keeps the script's own directory off sys.path, and every CAD script here
# runs with -I. See README.md.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build123d import (  # noqa: E402
    Align,
    Box,
    Color,
    Compound,
    ExportSVG,
    LineType,
    Pos,
)

import pendant as P  # noqa: E402


def module_stand_in():
    """The module as two blocks - only ever drawn, never exported."""
    pcb = Pos(0, (P.Y_PCB_BOT + P.Y_PCB_TOP) / 2, P.Z_PCB_BACK) * Box(
        P.PCB_W, P.PCB_L, P.PCB_T, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    glass = Pos(0, (P.Y_GLASS_BOT + P.Y_GLASS_TOP) / 2, P.Z_PCB_FRONT) * Box(
        P.GLASS_W, P.GLASS_L, P.GLASS_T, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    return pcb + glass


def view(shape, origin, up, look_at, path, scale=3.0, hidden=True):
    visible, hidden_edges = shape.project_to_viewport(
        viewport_origin=origin, viewport_up=up, look_at=look_at
    )
    ex = ExportSVG(scale=scale, margin=6)
    if hidden:
        ex.add_layer(
            "hidden", line_color=Color(0.65, 0.65, 0.70), line_type=LineType.ISO_DASH,
            line_weight=0.18,
        )
        ex.add_shape(hidden_edges, layer="hidden")
    ex.add_layer("solid", line_color=Color(0.10, 0.10, 0.12), line_weight=0.34)
    ex.add_shape(visible, layer="solid")
    ex.write(path)
    print("wrote", os.path.relpath(path, P.HERE))


def main():
    front = P.front_shell()
    back = P.back_plate()
    cx, cy, cz = 0.0, P.CASE_L / 2, P.Z_FRONT / 2

    assembly = Compound(children=[front, back, module_stand_in()])
    view(
        assembly, (0, cy, 400), (0, 1, 0), (0, cy, 0),
        os.path.join(P.HERE, "preview-front.svg"), scale=3.4, hidden=False,
    )
    view(
        back, (0, cy, -400), (0, 1, 0), (0, cy, 0),
        os.path.join(P.HERE, "preview-back.svg"), scale=3.4, hidden=False,
    )

    # Apart along z, so the stack reads: plate, module, shell.
    exploded = Compound(
        children=[
            Pos(0, 0, 34) * front,
            Pos(0, 0, 17) * module_stand_in(),
            back,
        ]
    )
    view(
        exploded, (260, cy - 320, 300), (0, 0, 1), (0, cy, cz),
        os.path.join(P.HERE, "preview-iso.svg"), scale=2.6,
    )


if __name__ == "__main__":
    main()
