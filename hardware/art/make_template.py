#!/usr/bin/env python3
"""Make the true-size artist's template for the back of BC-EYE.

One command, rerun whenever the layout changes:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 \
        make_template.py BOARD.kicad_pcb

Writes back-template.svg and back-template.png next to this script, or into --out. It reads
the board file and changes nothing, so it can run with KiCad open; it sees the last save.

The canvas is the board stood on end, seen from the back. Everything is drawn in the two guide
colours in art_common.py, which import_art.py reads as blank paper.
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

import art_common as ac

PX_PER_MM = 40          # 1400 x 1800 px, 1016 dpi
HERE = os.path.dirname(os.path.abspath(__file__))
LABEL = {"pads": "bare pads", "holes": "holes", "tie": "net tie shapes", "labels": "labels", "vias": "vias"}


def hex_of(c):
    return "#%02x%02x%02x" % c


def rounded(frame, inset):
    """The outline moved in by `inset`, for the safe line. Corners keep the board's radius."""
    r = max(0.5, 3.0 - inset)
    w, h = frame.card_w, frame.card_h
    return inset, inset, w - 2 * inset, h - 2 * inset, r


def svg(frame, rings, path):
    w, h = frame.card_w, frame.card_h
    fmt = lambda ring: " ".join(f"{u:.3f},{v:.3f}" for u, v in ring)
    c, s = hex_of(ac.GUIDE_CARD), hex_of(ac.GUIDE_SAFE)
    x, y, rw, rh, r = rounded(frame, ac.SAFE_MARGIN)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}mm" height="{h:g}mm" viewBox="0 0 {w:g} {h:g}">',
           "<title>BC-EYE back: tarot card template, true size</title>",
           f'<desc>Canvas {w:g} x {h:g} mm. Solid magenta: nothing prints here. Magenta line: the edge of the card. '
           f'Blue line: keep anything that matters inside it. Top of the card is the top of this file.</desc>']
    edge = "M" + " L".join(f"{u:.3f} {v:.3f}" for u, v in ac.card_ring(frame, frame.outline)) + " Z"
    out.append(f'<g id="card-edge" fill="{c}" fill-rule="evenodd" stroke="{c}" stroke-width="0.1">')
    out.append(f'<path d="M0 0 H{w:g} V{h:g} H0 Z {edge}"/></g>')
    out.append(f'<g id="safe-margin" fill="none" stroke="{s}" stroke-width="0.1">')
    out.append(f'<rect x="{x:g}" y="{y:g}" width="{rw:g}" height="{rh:g}" rx="{r:g}"/></g>')
    for kind, group in rings.items():
        if group:
            out.append(f'<g id="no-print-{kind}" fill="{c}" stroke="none">')
            out += [f'<polygon points="{fmt(ac.card_ring(frame, g))}"/>' for g in group]
            out.append("</g>")
    out.append(f'<text x="{w / 2:g}" y="0.9" text-anchor="middle" font-family="Helvetica, Arial, sans-serif" '
               f'font-size="0.7" fill="{s}">TOP OF CARD</text>')
    out.append("</svg>\n")
    with open(path, "w") as f:
        f.write("\n".join(out))


def png(frame, rings, path):
    s = PX_PER_MM
    w, h = int(round(frame.card_w * s)), int(round(frame.card_h * s))
    im = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.fontmode = "1"            # no blended pixels, so the import can tell guide from art
    for group in rings.values():
        for g in group:
            d.polygon([(u * s, v * s) for u, v in ac.card_ring(frame, g)], fill=ac.GUIDE_CARD)
    edge = [(u * s, v * s) for u, v in ac.card_ring(frame, frame.outline)]
    d.line(edge + edge[:1], fill=ac.GUIDE_CARD, width=4)
    ImageDraw.floodfill(im, (0, 0), ac.GUIDE_CARD)          # the corners beyond the card
    for corner in ((w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        ImageDraw.floodfill(im, corner, ac.GUIDE_CARD)
    x, y, rw, rh, r = rounded(frame, ac.SAFE_MARGIN)
    d.rounded_rectangle([x * s, y * s, (x + rw) * s, (y + rh) * s], radius=r * s, outline=ac.GUIDE_SAFE, width=4)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", int(0.7 * s))
    except OSError:
        font = ImageFont.load_default()
    d.text((w / 2, 0.45 * s), "TOP OF CARD", font=font, fill=ac.GUIDE_SAFE, anchor="ma")
    dpi = s * 25.4
    im.save(path, dpi=(dpi, dpi))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("board")
    ap.add_argument("--out", default=HERE)
    ap.add_argument("--print-over-vias", action="store_true",
                    help="leave tented vias off the template: only for filled and capped vias, as import_art.py")
    args = ap.parse_args()
    board = ac.open_board(args.board)
    frame = ac.Frame(board)
    rings = ac.no_print(board, print_over_vias=args.print_over_vias)
    os.makedirs(args.out, exist_ok=True)
    svg_path, png_path = os.path.join(args.out, "back-template.svg"), os.path.join(args.out, "back-template.png")
    svg(frame, rings, svg_path)
    png(frame, rings, png_path)
    free = 1 - ac.blocked_mask(frame, rings, PX_PER_MM).mean()
    print(f"canvas {frame.card_w:g} x {frame.card_h:g} mm, {PX_PER_MM} px/mm")
    print("no-print shapes: " + ", ".join(f"{len(v)} {LABEL[k]}" for k, v in rings.items()))
    print(f"printable: {free * 100:.1f}% of the canvas ({free * frame.card_w * frame.card_h:.0f} mm2)")
    print("wrote", svg_path)
    print("wrote", png_path)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
