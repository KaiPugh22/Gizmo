#!/usr/bin/env python3
"""Turn the artist's PNG into back silkscreen on BC-EYE.

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 \
        import_art.py card.png --board BOARD.kicad_pcb

What it does, in order:
  1. reads the PNG: any size with the canvas's 7:9 shape; transparent and template-coloured
     pixels count as blank paper
  2. thresholds it to one bit on a 0.025 mm grid. Dark prints (--invert for white on black)
  3. brings it up to JLC's limits: a line under 0.15 mm is thickened to about 0.175 mm, in any
     direction, and a gap under 0.15 mm closes. A gap of 0.15 mm stays
  4. cuts away everything no-print, read fresh from the board: bare pads, holes, the net tie,
     labels, vias and the edge. So the artist may draw straight over the marked shapes
  5. traces what is left into filled polygons, stood on end and mirrored for the back, and
     writes them as B.SilkS graphics in the footprint BACK_ART, attribute board_only, into
     ../Crown.pretty (--lib to change that)
  6. writes a preview PNG beside the art (--preview to change that)

The board is only read, unless you ask for a placed copy with --place-on OUT.kicad_pcb.
The preview is drawn a pixel fat, so measure line widths on a real plot, not on it.
On the real board, with KiCad open: Place Footprint, pick Crown:BACK_ART, then in its
properties set X and Y to the position this script prints, rotation 0, front side, unflipped.
A netlist import keeps it: it has no connected pads and is board_only.

If the layout changes, rerun this on the same PNG, then update the footprint on the board.
"""
import argparse
import os
import shutil
import sys
import tempfile
import uuid

import numpy as np
import pcbnew
from PIL import Image, ImageDraw

import art_common as ac

HERE = os.path.dirname(os.path.abspath(__file__))
PIXEL = 0.025           # mm per pixel of the trace grid. At 0.05 a 3 pixel line along a diagonal
                        # is 0.106 across, measured on a test card, so the grid has to be finer
MIN_LINE = 0.15         # JLC capabilities page: minimum silk line
MIN_GAP = 0.15          # no published figure; taken equal to the line
MIN_ISLAND = 0.03       # mm2: a speck smaller than this would not print as a shape
TOLERANCE = 0.5         # pixels a traced outline may stray, 0.0125 mm
WARN_VERTICES = 60000
RING = {"pads": (214, 170, 80), "holes": (20, 20, 20), "tie": (214, 170, 80), "labels": (150, 190, 170),
        "vias": (214, 170, 80)}
MASK = (24, 66, 48)
INK = (250, 250, 245)


def load_art(path, frame, threshold, invert):
    """The PNG as a bool array on the trace grid, plus a list of things worth saying."""
    notes = []
    im = Image.open(path)
    want = frame.card_w / frame.card_h
    if abs(im.width / im.height - want) > 0.01:
        raise SystemExit(f"{path} is {im.width} x {im.height}, which is not the canvas shape "
                         f"{frame.card_w:g}:{frame.card_h:g}. Nothing was written.")
    paper = (0, 0, 0) if invert else (255, 255, 255)
    rgba = im.convert("RGBA")
    flat = Image.new("RGBA", rgba.size, paper + (255,))
    flat.alpha_composite(rgba)
    a = np.array(flat.convert("RGB")).astype(np.int16)
    guide = np.zeros(a.shape[:2], bool)
    for c in (ac.GUIDE_CARD, ac.GUIDE_SAFE):
        guide |= np.abs(a - np.array(c)).max(axis=2) <= 40
    if guide.mean() > 0.002:
        notes.append(f"template colours found on {guide.mean() * 100:.1f}% of the image and ignored")
    a[guide] = paper
    grey = Image.fromarray((a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114).astype(np.uint8))
    size = (int(round(frame.card_w / PIXEL)), int(round(frame.card_h / PIXEL)))
    if max(im.width / size[0], size[0] / im.width) > 1 and im.width < size[0]:
        notes.append(f"the image is only {im.width / frame.card_w:.0f} px/mm; 20 px/mm or more keeps fine lines sharp")
    g = np.asarray(grey.resize(size, Image.LANCZOS))
    mid = ((g > 40) & (g < 215)).mean()
    if mid > 0.05:
        notes.append(f"{mid * 100:.0f}% of the image is grey and will snap to print or no print at {threshold}")
    ink = g >= threshold if invert else g < threshold
    if ink.mean() > 0.7:
        notes.append("over 70% of the card prints. If it came out reversed, use --invert")
    return ink, notes


def disc(diameter_mm):
    """A round pen at least this wide in every direction, diagonals included."""
    r = int(np.ceil(diameter_mm / PIXEL / 2))
    return [(i, j) for i in range(-r, r + 1) for j in range(-r, r + 1) if i * i + j * j <= r * r]


def moved(a, di, dj):
    h, w = a.shape
    out = np.zeros_like(a)
    src = a[max(0, -di):h - max(0, di), max(0, -dj):w - max(0, dj)]
    out[max(0, di):h - max(0, -di), max(0, dj):w - max(0, -dj)] = src
    return out


def dilate(a, se):
    out = np.zeros_like(a)
    for i, j in se:
        out |= moved(a, i, j)
    return out


def erode(a, se):
    out = np.ones_like(a)
    for i, j in se:
        out &= moved(a, i, j)
    return out


def gap_pen(diameter_mm):
    """A round pen exactly this wide along x and y: an even number of pixels, so its centre is
    a pixel corner. Closing with it fills gaps under the limit and leaves a gap at the limit."""
    r = diameter_mm / PIXEL / 2
    n = int(np.ceil(r))
    return [(i, j) for i in range(-n, n) for j in range(-n, n) if (i + 0.5) ** 2 + (j + 0.5) ** 2 <= r * r]


def skeleton(a):
    """The centre lines of a bitmap, one pixel wide.

    Peels one side at a time, and only pixels that can go without breaking anything. A pixel
    with fewer than three neighbours is kept, because it may be the tip of a line: with only
    single-neighbour tips kept, a line at exactly 45 degrees thins to a two-pixel band with no
    such tip, then unzips from both ends and vanishes. Measured here on a test card, which is
    also why this is not Zhang and Suen's method, which erases that band in one pass. A centre
    line can stay two pixels wide in places, which the pen does not notice.
    """
    a = a.copy()
    while True:
        changed = False
        for side in range(4):
            p = np.pad(a, 1)
            n, ne, e, se = p[:-2, 1:-1], p[:-2, 2:], p[1:-1, 2:], p[2:, 2:]
            s, sw, w, nw = p[2:, 1:-1], p[2:, :-2], p[1:-1, :-2], p[:-2, :-2]
            ring = [n, ne, e, se, s, sw, w, nw]
            count = sum(x.astype(np.uint8) for x in ring)
            turns = sum((~ring[i] & ring[(i + 1) % 8]).astype(np.uint8) for i in range(8))
            kill = a & ~(n, s, e, w)[side] & (count >= 3) & (turns == 1)
            if kill.any():
                a[kill] = False
                changed = True
        if not changed:
            return a


def clean(ink, blocked):
    """Bring the bitmap inside the limits. Returns the bitmap and what changed, in mm2."""
    px2 = PIXEL * PIXEL
    line, gap = disc(MIN_LINE), gap_pen(MIN_GAP)
    start = ink.sum()
    # A thin stroke is redrawn once along its centre line with the round pen, so it ends up one
    # even width, however thin it was and however it runs. "Solid" means well over the pen wide:
    # a line about as wide as the pen would pass in spots, and its centre line would break into
    # dashes. Sharp corners of solid shapes sit against the solid ink, so they are left out.
    wide = disc(2 * MIN_LINE)
    solid = dilate(erode(ink, wide), wide)
    corner = [(i, j) for i in range(-3, 4) for j in range(-3, 4) if i * i + j * j <= 10]
    strokes = ink & ~solid & ~dilate(solid, corner)
    a = ink | dilate(skeleton(strokes), line)
    thickened = (a & ~ink).sum()
    b = erode(dilate(a, gap), [(-i, -j) for i, j in gap])
    closed = (b & ~a).sum()
    c = b & ~blocked
    cut = (b & blocked).sum()
    d = dilate(erode(c, line), line) & c      # slivers the cut left behind
    sliver = (c & ~d).sum()
    # A saddle (two pixels touching only at a corner) has no clean outline. Drop one of the
    # two pixels; that always ends, and it can never add ink to a no-print shape.
    while True:
        tl, tr, bl, br = d[:-1, :-1], d[:-1, 1:], d[1:, :-1], d[1:, 1:]
        s1 = tl & br & ~tr & ~bl
        s2 = tr & bl & ~tl & ~br
        if not (s1.any() or s2.any()):
            break
        d[:-1, :-1] &= ~s1
        d[:-1, 1:] &= ~s2
    return d, {"ink at start": start * px2, "thickened": thickened * px2, "gaps closed": closed * px2,
               "cut by no-print": cut * px2, "slivers dropped": sliver * px2, "ink at end": d.sum() * px2}


def crack_edges(ink):
    """Directed pixel-edge steps, ink on the right. Returns {start vertex: end vertex}."""
    h, w = ink.shape
    pad = np.pad(ink, 1)
    core = pad[1:-1, 1:-1]
    stride = w + 1
    r, c = np.nonzero(core & ~pad[:-2, 1:-1])       # top edge, going east
    starts = [r * stride + c]
    ends = [r * stride + c + 1]
    r, c = np.nonzero(core & ~pad[1:-1, 2:])        # right edge, going south
    starts.append(r * stride + c + 1)
    ends.append((r + 1) * stride + c + 1)
    r, c = np.nonzero(core & ~pad[2:, 1:-1])        # bottom edge, going west
    starts.append((r + 1) * stride + c + 1)
    ends.append((r + 1) * stride + c)
    r, c = np.nonzero(core & ~pad[1:-1, :-2])       # left edge, going north
    starts.append((r + 1) * stride + c)
    ends.append(r * stride + c)
    return dict(zip(np.concatenate(starts).tolist(), np.concatenate(ends).tolist())), stride


def trace(ink):
    """Closed outlines of the bitmap as rings of (col, row), holes joined to their outer ring.

    A hole is joined by a zero-width bridge along a pixel row, running left through ink from
    the hole's top-left corner to the next outline. KiCad's own footprint polygons store holes
    the same way, because a polygon on a silk layer has a single outline.
    """
    nxt, stride = crack_edges(ink)
    seen = set()
    loops = []
    for v0 in nxt:
        if v0 in seen:
            continue
        loop, v = [], v0
        while v not in seen:
            seen.add(v)
            loop.append(v)
            v = nxt[v]
        loops.append(loop)
    pts = lambda loop: [(v % stride, v // stride) for v in loop]
    outers, holes = [], []
    for loop in loops:
        p = np.array(pts(loop), float)
        area = (p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum() / 2
        px2 = PIXEL * PIXEL
        if area > 0:
            if area * px2 >= MIN_ISLAND:
                outers.append(loop)
        elif -area * px2 >= MIN_ISLAND:
            holes.append(loop)

    # Node lists: each vertex is one node, a bridge adds two.
    node_v, node_next = [], []
    where = {}
    head = []
    for loop in outers + holes:
        first = len(node_v)
        for k, v in enumerate(loop):
            where[v] = first + k
            node_v.append(v)
            node_next.append(first + k + 1)
        node_next[-1] = first
        head.append(first)
    pinned = set()
    joined = 0
    holes_left_first = sorted(holes, key=lambda lp: -min(v % stride for v in lp))
    for loop in holes_left_first:
        a_v = min(loop, key=lambda v: (v % stride, v // stride))
        c, r = a_v % stride, a_v // stride
        k = c - 1
        while k >= 0 and ink[r - 1, k] and ink[r, k]:
            k -= 1
        b_v = r * stride + k + 1
        a, b = where.get(a_v), where.get(b_v)
        if a is None or b is None:
            continue        # the bridge target was a dropped speck; the hole stays filled
        a2, b2 = len(node_v), len(node_v) + 1
        node_v += [a_v, b_v]
        node_next += [node_next[a], node_next[b]]
        node_next[b] = a2
        node_next[a] = b2
        pinned.update((a, b, a2, b2))
        joined += 1

    rings = []
    for first in head[:len(outers)]:
        ring, flags, n = [], [], first
        while True:
            v = node_v[n]
            ring.append((v % stride, v // stride))
            flags.append(n in pinned)
            n = node_next[n]
            if n == first:
                break
        rings.append((ring, flags))
    return rings, joined


def thin_section(p, eps):
    """Douglas-Peucker on an open run of points. Returns the kept indices."""
    keep = {0, len(p) - 1}
    stack = [(0, len(p) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        d = p[b] - p[a]
        length = np.hypot(*d)
        mid = p[a + 1:b] - p[a]
        dist = np.hypot(mid[:, 0], mid[:, 1]) if length == 0 else np.abs(d[0] * mid[:, 1] - d[1] * mid[:, 0]) / length
        i = int(np.argmax(dist))
        if dist[i] > eps:
            k = a + 1 + i
            keep.add(k)
            stack += [(a, k), (k, b)]
    return sorted(keep)


def simplify(ring, flags, eps=TOLERANCE):
    """Straighten pixel stairs. A bridge's two ends are pinned, so it stays exact."""
    n = len(ring)
    p = np.array(ring, float)
    pins = [i for i, f in enumerate(flags) if f]
    if not pins:
        far = int(np.argmax(np.hypot(*(p - p[0]).T)))
        pins = [0, far]
    if len(pins) == 1:
        pins.append((pins[0] + n // 2) % n)
        pins.sort()
    out = []
    for s, e in zip(pins, pins[1:] + [pins[0] + n]):
        idx = [i % n for i in range(s, e + 1)]
        run = p[idx]
        out += [idx[k] for k in thin_section(run, eps)[:-1]]
    return [ring[i] for i in out]


def to_footprint_rings(frame, rings):
    """Pixel rings to footprint-local mm, centred on the board, stood on end and mirrored."""
    out = []
    for ring in rings:
        pts = [frame.to_board(c * PIXEL, r * PIXEL) for c, r in ring]
        out.append([(round(x - frame.cx, 4), round(y - frame.cy, 4)) for x, y in pts])
    return out


def write_footprint(path, name, rings, frame, source):
    ids = uuid.uuid5(uuid.NAMESPACE_URL, "bc-eye-back-art")
    lines = [f'(footprint "{name}"',
             "\t(version 20241229)",
             '\t(generator "crown_art_import")',
             '\t(layer "F.Cu")',
             f'\t(descr "Back silkscreen art from {os.path.basename(source)}. Place at board X {frame.cx:g} Y {frame.cy:g}, '
             'rotation 0, front side, unflipped. Made by hardware/electronics/art/import_art.py: do not edit by hand.")',
             '\t(tags "art silkscreen board_only")']
    for prop, val in (("Reference", "ART1"), ("Value", name)):
        u = uuid.uuid5(ids, prop)
        lines.append(f'\t(property "{prop}" "{val}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{u}") '
                     '(effects (font (size 1 1) (thickness 0.15))))')
    lines.append("\t(attr board_only exclude_from_pos_files exclude_from_bom)")
    for i, ring in enumerate(rings):
        body, row = [], []
        for x, y in ring:
            row.append(f"(xy {x:g} {y:g})")
            if len(row) == 6:
                body.append(" ".join(row))
                row = []
        if row:
            body.append(" ".join(row))
        pts = "\n\t\t\t".join(body)
        lines.append(f'\t(fp_poly\n\t\t(pts\n\t\t\t{pts}\n\t\t)\n\t\t(stroke (width 0) (type solid))\n\t\t(fill yes)'
                     f'\n\t\t(layer "B.SilkS")\n\t\t(uuid "{uuid.uuid5(ids, str(i))}")\n\t)')
    lines.append(")\n")
    with open(path, "w") as f:
        f.write("\n".join(lines))


def rasterise(frame, rings, scale, shape):
    """Fill footprint rings back onto the card grid, for the preview and the self-check."""
    im = Image.new("1", shape, 0)
    d = ImageDraw.Draw(im)
    for ring in rings:
        pts = [frame.to_card(x + frame.cx, y + frame.cy) for x, y in ring]
        d.polygon([(u * scale, v * scale) for u, v in pts], fill=1)
    return im


def preview(frame, rings, board, path):
    """What the back should look like, card upright, drawn from the footprint's own polygons."""
    s = 40
    w, h = int(round(frame.card_w * s)), int(round(frame.card_h * s))
    im = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.polygon([(u * s, v * s) for u, v in ac.card_ring(frame, frame.outline)], fill=MASK)
    im.paste(INK, (0, 0), rasterise(frame, rings, s, (w, h)))
    d = ImageDraw.Draw(im)
    shapes = ac.no_print(board, grown=False)
    for kind in ("pads", "holes", "tie", "vias", "labels"):
        for ring in shapes[kind]:
            pts = [(u * s, v * s) for u, v in ac.card_ring(frame, ring)]
            if kind == "labels":
                d.polygon(pts, outline=RING[kind])
            else:
                d.polygon(pts, fill=RING[kind])
    dpi = s * 25.4
    im.save(path, dpi=(dpi, dpi))


def place_on(board, frame, lib, name, out):
    """Write a copy of the board with the art placed. Never over the board it was read from."""
    for fp in list(board.GetFootprints()):
        if ac.is_art(fp):
            board.Remove(fp)
            KEEP.append(fp)
    fp = pcbnew.FootprintLoad(lib, name)
    fp.SetFPID(pcbnew.LIB_ID("Crown", name))
    fp.SetReference("ART1")
    fp.SetPosition(pcbnew.VECTOR2I(ac.nm(frame.cx), ac.nm(frame.cy)))
    board.Add(fp)
    KEEP.append(fp)
    work = os.path.join(tempfile.mkdtemp(prefix="bc_eye_art_out_"), os.path.basename(out))
    if not pcbnew.SaveBoard(work, board, True):
        raise SystemExit("pcbnew could not save the placed copy.")
    shutil.copyfile(work, out)


KEEP = []       # removed pcbnew items stay referenced until exit (KiCad 10 SWIG type table)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("art", help="the artist's PNG")
    ap.add_argument("--board", required=True, help="the board file, only read")
    ap.add_argument("--lib", default=os.path.join(HERE, "..", "Crown.pretty"), help="footprint library folder")
    ap.add_argument("--name", default=ac.ART_PREFIX, help="footprint name; must start with BACK_ART")
    ap.add_argument("--threshold", type=int, default=128, help="0-255, darker than this prints")
    ap.add_argument("--invert", action="store_true", help="the art is white on black")
    ap.add_argument("--print-over-vias", action="store_true", help="print over tented vias: only for filled and capped vias")
    ap.add_argument("--preview", help="preview PNG; default is beside the art")
    ap.add_argument("--place-on", help="write a copy of the board with the art placed here")
    args = ap.parse_args()
    if not args.name.startswith(ac.ART_PREFIX):
        raise SystemExit("The footprint name must start with BACK_ART, or a rerun would treat it as an obstacle.")

    board = ac.open_board(args.board)
    frame = ac.Frame(board)
    shapes = ac.no_print(board, print_over_vias=args.print_over_vias)
    blocked = ac.blocked_mask(frame, shapes, 1 / PIXEL)
    ink, notes = load_art(args.art, frame, args.threshold, args.invert)
    final, areas = clean(ink, blocked)
    traced, bridges = trace(final)
    rings = [simplify(r, f) for r, f in traced]
    fp_rings = to_footprint_rings(frame, rings)

    os.makedirs(args.lib, exist_ok=True)
    fp_path = os.path.join(args.lib, args.name + ".kicad_mod")
    write_footprint(fp_path, args.name, fp_rings, frame, args.art)
    prev = args.preview or os.path.splitext(args.art)[0] + "-preview.png"
    preview(frame, fp_rings, board, prev)

    h, w = final.shape
    fine = rasterise(frame, fp_rings, 4 / PIXEL, (w * 4, h * 4)).convert("L").reduce(4)
    back = np.asarray(fine) > 127
    print(f"grid {PIXEL} mm per pixel, {w} x {h} px")
    for k, v in areas.items():
        print(f"  {k:18s}{v:8.1f} mm2")
    print(f"primitives: {len(rings)} filled polygons, {sum(map(len, rings))} vertices, {bridges} holes bridged, "
          f"{os.path.getsize(fp_path) / 1024:.0f} KB")
    print(f"self-check: polygons differ from the bitmap on {(back ^ final).mean() * 100:.2f}% of pixels, "
          f"{(back & blocked).sum()} polygon pixels on no-print")
    for n in notes:
        print("NOTE", n)
    if sum(map(len, rings)) > WARN_VERTICES:
        print(f"NOTE over {WARN_VERTICES} vertices: KiCad will feel slow. Simplify fine stippling or hatching.")
    print("wrote", fp_path)
    print("wrote", prev)
    print(f"place at X {frame.cx:g} Y {frame.cy:g}, rotation 0, front side, unflipped")
    if args.place_on:
        place_on(board, frame, args.lib, args.name, os.path.abspath(args.place_on))
        print("wrote", args.place_on)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
