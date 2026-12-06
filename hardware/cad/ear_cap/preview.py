#!/usr/bin/env python3
"""
Line-drawing previews of the ear cap, written beside ear_cap.py as SVG.

    preview-electrode.svg   the modelled electrode, face on - hold the real
                            one against this before printing a cap
    preview-cap.svg         one cap, face on, with the wire notch
    preview-ladder.svg      the four-clearance plate, iso

Run:
    ~/.local/share/crown-cad/bin/python -I hardware/cad/ear_cap/preview.py
"""

from __future__ import annotations

import os
import sys

# -I keeps the script's own directory off sys.path; every CAD script here runs
# with -I. See the pendant README.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build123d import Color, ExportSVG, LineType  # noqa: E402

import ear_cap as E  # noqa: E402


def view(shape, origin, up, look_at, path, scale=7.0, hidden=True):
    visible, hidden_edges = shape.project_to_viewport(
        viewport_origin=origin, viewport_up=up, look_at=look_at
    )
    ex = ExportSVG(scale=scale, margin=6)
    if hidden:
        ex.add_layer("hidden", line_color=Color(0.65, 0.65, 0.70),
                     line_type=LineType.ISO_DASH, line_weight=0.16)
        ex.add_shape(hidden_edges, layer="hidden")
    ex.add_layer("solid", line_color=Color(0.10, 0.10, 0.12), line_weight=0.30)
    ex.add_shape(visible, layer="solid")
    ex.write(path)
    print("wrote", os.path.relpath(path, E.HERE))


def main():
    cy = E.TOTAL_L / 2
    view(E.electrode(0.0), (0, cy, 400), (0, 1, 0), (0, cy, 0),
         os.path.join(E.HERE, "preview-electrode.svg"), scale=9, hidden=False)
    view(E.cap(E.CLEAR), (0, cy, 400), (0, 1, 0), (0, cy, 0),
         os.path.join(E.HERE, "preview-cap.svg"), scale=9, hidden=True)
    view(E.ladder(), (150, cy - 220, 260), (0, 0, 1), (0, cy, 3),
         os.path.join(E.HERE, "preview-ladder.svg"), scale=5, hidden=False)


if __name__ == "__main__":
    main()
