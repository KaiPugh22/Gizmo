#!/usr/bin/env python3
"""
What actually has to ship: the drawings, not the pictures.

A card is 4,736 B as a 1 bpp bitmap and 9,472 B at 2 bpp for colour, so the
deck is 361 KiB mono and 722 KiB in colour - and 722 does not fit the 548
free. But the deck is not a pile of pictures. Most of it is a rule, and the
rest is a few hundred line segments. This walks every card, turns it into
primitives, packs them, and says what that costs.

    out/deck.bin                                     the packed drawings
    software/firmware/bc_eye/lib/crown_cards/src/crown_deck.h the same as a C array,
                                                     plus the ink tables

What is NOT in there, because it is code and not data:

    the forty pip figures   n points round a circle, joined by stepping
    the frame, the eye and its fan, the ring, the foot tally
    the scattered stars     a seeded LCG, same seed, same sky

Run:
    uv run python graphics/cards/export.py
"""

from __future__ import annotations

import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import cards as C  # noqa: E402
from crown.cards.deck import MAJORS, SUITS  # noqa: E402
from draw import RED, YELLOW, ellipse  # noqa: E402
from majors import MAJOR_ACCENT, MAJOR_ART  # noqa: E402

# --- the format ------------------------------------------------------------
# One byte of kind and ink, then points. A point is three bytes at HALF
# pixel resolution: x 0..255 for 0..127.5, y 0..591 for 0..295.5.
#
# Whole pixels were the first try, on the reasoning that a one-bit panel has
# no sub-pixel so there is nothing to lose. That is wrong: the endpoint of a
# line is not where the line is drawn, and rounding both ends of a thin
# stroke moves the whole stroke by a pixel. Half-pixel costs a third more
# and the deck is still three kilobytes.

LINE, POLY, CUBIC, QUAD, RING, DISC, OVAL, ARC, STAR = range(9)
KIND_NAME = ["line", "poly", "cubic", "quad", "ring", "disc", "oval",
             "arc", "star"]

INK_SLOT = {None: 0, "a": 1, "b": 2}
NUM = re.compile(r"-?\d+(?:\.\d+)?")
CMD = re.compile(r"([MLCQAZmlcqaz])|(-?\d+(?:\.\d+)?)")


def pt(x, y):
    xi = max(0, min(255, int(round(x * 2))))
    yi = max(0, min(591, int(round(y * 2))))
    return bytes([xi, yi & 0xFF, yi >> 8])


def radius(r):
    """Radii in half pixels too, so a 2.3 mark is not a 2."""
    return bytes([max(1, min(255, int(round(r * 2))))])


def slot_of(el):
    m = re.search(r'data-ink="([ab])"', el)
    return m.group(1) if m else None


def head(kind, ink, heavy):
    return bytes([kind | (INK_SLOT[ink] << 4) | (heavy << 6)])


def parse_d(d):
    """My own path strings, nothing more. Returns (command, points) pairs."""
    toks, nums = [], []
    for m in CMD.finditer(d):
        if m.group(1):
            toks.append((m.group(1).upper(), nums := []))
        else:
            nums.append(float(m.group(2)))
    return toks


def pack_path(el, tf):
    d = el.split('d="', 1)[1].split('"', 1)[0]
    w = float(el.split('stroke-width="', 1)[1].split('"', 1)[0])
    heavy = 1 if w >= 1.3 else 0
    ink = slot_of(el)
    toks = parse_d(d)
    out = b""
    cur = None
    start = None
    for cmd, nums in toks:
        ps = [tf(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
        if cmd == "M":
            cur = ps[0]
            start = ps[0]
            if len(ps) > 1:            # an implicit lineto run
                out += head(POLY, ink, heavy) + bytes([len(ps)])
                out += b"".join(pt(*p) for p in ps)
                cur = ps[-1]
        elif cmd == "L":
            out += head(POLY, ink, heavy) + bytes([len(ps) + 1])
            out += pt(*cur) + b"".join(pt(*p) for p in ps)
            cur = ps[-1]
        elif cmd == "C":
            for i in range(0, len(ps), 3):
                out += head(CUBIC, ink, heavy)
                out += pt(*cur) + b"".join(pt(*p) for p in ps[i:i + 3])
                cur = ps[i + 2]
        elif cmd == "Q":
            for i in range(0, len(ps), 2):
                out += head(QUAD, ink, heavy)
                out += pt(*cur) + b"".join(pt(*p) for p in ps[i:i + 2])
                cur = ps[i + 1]
        elif cmd == "A":
            # rx ry rot large sweep x y. The two flags have to be kept: drop
            # them and the Fool's 284-degree ring comes back as the 76-degree
            # one, which is a different card.
            r = abs(nums[0] * tf.scale)
            ex, ey = tf(nums[5], nums[6])
            flags = (int(nums[3]) & 1) | ((int(nums[4]) & 1) << 1)
            out += head(ARC, ink, heavy) + pt(*cur) + pt(ex, ey)
            out += radius(r) + bytes([flags])
            cur = (ex, ey)
        elif cmd == "Z" and cur != start:
            out += head(POLY, ink, heavy) + bytes([2]) + pt(*cur) + pt(*start)
            cur = start
    return out


def pack_el(el, tf):
    ink = slot_of(el)
    if el.startswith("<path"):
        if 'fill="none"' not in el:
            # the only filled path in the deck is star(): recover its centre
            # and radius rather than storing eight Bezier control points for
            # a shape the firmware can draw from two numbers
            v = [float(t) for t in NUM.findall(el.split("fill=")[0])]
            cx, cy, r = v[0], v[5], v[5] - v[1]
            x, y = tf(cx, cy)
            return (head(STAR, ink, 0) + pt(x, y) + radius(r * tf.scale))
        return pack_path(el, tf)
    v = [float(t) for t in NUM.findall(el.split("fill=")[0])]
    if el.startswith("<circle"):
        cx, cy, r = v[0], v[1], v[2]
        filled = f'fill="{C.INK}"' in el or 'fill="#' in el.split("fill=", 1)[1][:9]
        filled = "fill=\"none\"" not in el
        kind = DISC if filled else RING
        w = 0.0 if filled else float(el.split('stroke-width="', 1)[1].split('"', 1)[0])
        x, y = tf(cx, cy)
        return (head(kind, ink, 1 if w >= 1.3 else 0) + pt(x, y)
                + radius(r * tf.scale))
    if el.startswith("<ellipse"):
        cx, cy, rx, ry = v[0], v[1], v[2], v[3]
        w = float(el.split('stroke-width="', 1)[1].split('"', 1)[0])
        x, y = tf(cx, cy)
        return (head(OVAL, ink, 1 if w >= 1.3 else 0) + pt(x, y)
                + radius(rx * tf.scale) + radius(ry * tf.scale))
    if el.startswith("<text") or el.startswith("<g") or el.startswith("</g"):
        return b""                 # the numeral is a font, not geometry
    raise SystemExit(f"export does not know {el[:40]!r}")


class Place:
    """Translate and scale a drawing into framebuffer pixels."""

    def __init__(self, cx, cy, scale=1.0):
        self.cx, self.cy, self.scale = cx, cy, scale

    def __call__(self, x, y):
        return self.cx + x * self.scale, self.cy + y * self.scale


# --- reading it back -------------------------------------------------------
# Not decoration: the whole claim is that the packed form is the deck. The
# only way to know is to draw it again from the bytes and compare.

INK_SVG = {0: C.INK, 1: "#ff00ff", 2: "#00ffff"}


def unpack(blob):
    """Turn packed bytes back into SVG, in framebuffer coordinates."""
    out, i = [], 0

    def point():
        nonlocal i
        x = blob[i] / 2.0
        y = (blob[i + 1] | (blob[i + 2] << 8)) / 2.0
        i += 3
        return x, y

    def rad():
        nonlocal i
        i += 1
        return blob[i - 1] / 2.0

    while i < len(blob):
        b = blob[i]
        i += 1
        kind, heavy = b & 0x0F, (b >> 6) & 1
        w = 1.4 if heavy else 1.0
        if kind == POLY:
            k = blob[i]
            i += 1
            pts = [point() for _ in range(k)]
            out.append(C.polyline(pts, w))
        elif kind == CUBIC:
            p = [point() for _ in range(4)]
            out.append(C.path(f"M {p[0][0]},{p[0][1]} C {p[1][0]},{p[1][1]}"
                              f" {p[2][0]},{p[2][1]} {p[3][0]},{p[3][1]}", w))
        elif kind == QUAD:
            p = [point() for _ in range(3)]
            out.append(C.path(f"M {p[0][0]},{p[0][1]} Q {p[1][0]},{p[1][1]}"
                              f" {p[2][0]},{p[2][1]}", w))
        elif kind in (RING, DISC):
            cx, cy = point()
            r = rad()
            out.append(C.dot(cx, cy, r) if kind == DISC
                       else C.circle(cx, cy, r, w))
        elif kind == OVAL:
            cx, cy = point()
            rx, ry = rad(), rad()
            out.append(ellipse(cx, cy, rx, ry, w))
        elif kind == ARC:
            (x0, y0), (x1, y1) = point(), point()
            r, flags = rad(), blob[i]
            i += 1
            out.append(C.path(f"M {x0},{y0} A {r},{r} 0 {flags & 1}"
                              f" {(flags >> 1) & 1} {x1},{y1}", w))
        elif kind == STAR:
            cx, cy = point()
            r = rad()
            out.append(C.star(cx, cy, r))
        else:
            raise SystemExit(f"unknown kind {kind} at {i}")
    return out


def main():
    os.makedirs(C.OUT, exist_ok=True)
    blobs, index, report = [], [], []

    court_at = Place(*C.RING_C, 1.0)
    for rank in (11, 12, 13, 14):
        els = C.COURTS[rank]()
        blob = b"".join(pack_el(e, court_at) for e in els)
        blobs.append(blob)
        index.append((f"court_{rank}", len(blob), len(els)))

    major_at = Place(*C.MAJOR_C, C.MAJOR_SCALE)
    for i, drawing in enumerate(MAJOR_ART):
        els = drawing()
        blob = b"".join(pack_el(e, major_at) for e in els)
        blobs.append(blob)
        index.append((f"major_{i:02d}", len(blob), len(els)))

    data = b"".join(blobs)
    off, offsets = 0, []
    for b in blobs:
        offsets.append(off)
        off += len(b)

    open(os.path.join(C.OUT, "deck.bin"), "wb").write(data)
    lib = os.path.join(os.path.dirname(HERE), "firmware", "bc_eye", "lib",
                       "crown_cards", "src")

    inks = {None: "W", "a": "A", "b": "B"}
    h = ["// Generated by graphics/cards/export.py. Do not edit.",
         "// The drawings that cannot be computed: 4 courts and 22 majors.",
         "// Everything else - the pips, the frame, the fan, the ring, the",
         "// tally, the stars - is code, and costs nothing here.",
         "#pragma once", "#include <stdint.h>", "",
         f"#define CROWN_DRAWINGS {len(blobs)}",
         f"#define CROWN_DECK_BYTES {len(data)}", "",
         "static const uint16_t crown_offset[CROWN_DRAWINGS] = {",
         "    " + ", ".join(str(o) for o in offsets), "};", "",
         "static const uint8_t crown_deck[CROWN_DECK_BYTES] = {"]
    for i in range(0, len(data), 16):
        h.append("    " + ", ".join(f"0x{b:02x}" for b in data[i:i + 16]) + ",")
    h += ["};", "",
          "// Slot a / slot b, per suit and per major. 0 = white, 1 = red,",
          "// 2 = yellow.", ""]
    code = {C.INK: 0, RED: 1, YELLOW: 2}
    rows = [f"    {{{code.get(C.SUIT_PALETTE[s].get('a', C.INK), 0)}, "
            f"{code.get(C.SUIT_PALETTE[s].get('b', C.INK), 0)}}},  // {s}"
            for s in SUITS]
    h += ["static const uint8_t crown_suit_ink[4][2] = {"] + rows + ["};", ""]
    h += ["static const uint8_t crown_major_ink[22] = {",
          "    " + ", ".join(str(code[c]) for c in MAJOR_ACCENT), "};", ""]
    text = "\n".join(h) + "\n"
    wrote = []
    for d in (C.OUT, lib):
        if os.path.isdir(d):
            open(os.path.join(d, "crown_deck.h"), "w").write(text)
            wrote.append(os.path.relpath(os.path.join(d, "crown_deck.h"),
                                         os.path.dirname(HERE)))
    print("wrote " + ", ".join(wrote))
    print()

    # --- what it costs -----------------------------------------------------
    bitmap_mono = 78 * C.W * C.H // 8
    bitmap_col = 78 * C.W * C.H // 4
    print(f"{len(index)} stored drawings, {sum(e[2] for e in index)} elements")
    print(f"  4 courts  {sum(b for n, b, e in index if n.startswith('court')):5d} B")
    print(f"  22 majors {sum(b for n, b, e in index if n.startswith('major')):5d} B")
    print(f"  biggest   {max(index, key=lambda e: e[1])[0]} at "
          f"{max(e[1] for e in index)} B")
    print()
    print(f"deck.bin           {len(data):7,d} B")
    print(f"bitmaps, 1 bpp     {bitmap_mono:7,d} B  ({bitmap_mono / len(data):.0f}x)")
    print(f"bitmaps, 2 bpp     {bitmap_col:7,d} B  "
          f"({bitmap_col / len(data):.0f}x, and over the 561,340 B free)")
    print()
    print("the other 52 cards - every pip - are a rule, and add nothing.")

    if "--verify" in sys.argv:
        verify(blobs, index)


def verify(blobs, index):
    """Rasterise original against unpacked, at 1 bpp, and count the pixels
    that differ.

    The whole claim is that the packed form IS the deck. The only way to
    know is to draw it again out of the bytes and compare, so this does.
    Pillow lives in the system python and the deck needs the project env,
    so the compare is shelled out.
    """
    import subprocess
    import tempfile

    # cairosvg finds an x86_64 libcairo first on this machine and gives up.
    # Homebrew has the arm64 one; point the loader at it if it is there.
    env = os.environ.copy()
    brew = "/opt/homebrew/lib"
    if os.path.isdir(brew):
        env["DYLD_FALLBACK_LIBRARY_PATH"] = (
            brew + ":" + env.get("DYLD_FALLBACK_LIBRARY_PATH", ""))

    court_at = Place(*C.RING_C, 1.0)
    major_at = Place(*C.MAJOR_C, C.MAJOR_SCALE)
    pairs = []
    for rank in (11, 12, 13, 14):
        pairs.append((C.COURTS[rank](), court_at))
    for drawing in MAJOR_ART:
        pairs.append((drawing(), major_at))

    def page(els, wrap=None):
        inner = "".join(els)
        if wrap:
            inner = (f'<g transform="translate({wrap.cx},{wrap.cy})'
                     f' scale({wrap.scale})">{inner}</g>')
        # width AND height: with only one of them cairosvg keeps the
        # viewBox height and squashes the picture, which looks exactly like
        # a packing bug and is not one.
        return (f'<svg xmlns="http://www.w3.org/2000/svg"'
                f' viewBox="0 0 {C.W} {C.H}" width="{C.W * 8}"'
                f' height="{C.H * 8}">'
                f'<rect width="{C.W}" height="{C.H}" fill="#000"/>'
                f'{inner}</svg>')

    with tempfile.TemporaryDirectory() as td:
        names = []
        for (name, _, _), (els, tf), blob in zip(index, pairs, blobs):
            # The panel has no sub-pixel. A 0.7-wide stroke is a grey hint in
            # an SVG and a solid pixel on the hardware, so the fair
            # comparison clamps the original's hairlines to 1.0 first -
            # otherwise the format gets blamed for the preview's fiction.
            fair = [re.sub(r'stroke-width="0\.[0-9]+"',
                           'stroke-width="1.0"', e) for e in els]
            for tag, svg in (("a", page(fair, tf)), ("b", page(unpack(blob)))):
                p = os.path.join(td, f"{name}_{tag}")
                open(p + ".svg", "w").write(svg)
                subprocess.run(["cairosvg", p + ".svg", "-o", p + ".png",
                                "--output-width", str(C.W * 8)],
                               check=True, env=env)
            names.append(name)
        script = """
import sys
from PIL import Image
td, W, Hh = sys.argv[1], 128, 296
worst = 0
print()
print("round trip, 1 bpp, pixels that differ:")
for name in sys.argv[2:]:
    ims = []
    for tag in ("a", "b"):
        im = Image.open(f"{td}/{name}_{tag}.png").convert("L")
        im = im.resize((W, Hh), Image.BOX)
        ims.append(im.point(lambda v: 255 if v >= 128 else 0))
    # A stroke that moved by one pixel is not a stroke that was lost, and
    # on thin line art a one-pixel shift makes every pixel on it differ.
    # So: dilate each by one pixel and count what the OTHER has outside it.
    from PIL import ImageChops, ImageFilter
    a, b = ims
    ad = a.filter(ImageFilter.MaxFilter(3))
    bd = b.filter(ImageFilter.MaxFilter(3))
    extra = sum(1 for p in ImageChops.subtract(b, ad).get_flattened_data() if p)
    gone = sum(1 for p in ImageChops.subtract(a, bd).get_flattened_data() if p)
    lit = sum(1 for p in a.get_flattened_data() if p)
    d = max(extra, gone)
    worst = max(worst, d)
    flag = "" if d <= max(3, lit * 0.01) else "   <-- look at this one"
    print(f"  {name:<10} {d:4d} off by >1px of {lit:5d} lit"
          f" ({d/max(lit,1)*100:4.1f}%){flag}")
print(f"worst {worst} px")
"""
        # uv's python has no Pillow and the system one has no yaml, so
        # the compare runs wherever Pillow actually is.
        for exe in ("/Library/Frameworks/Python.framework/Versions/"
                    "3.14/bin/python3", "/usr/bin/python3", "python3"):
            probe = subprocess.run([exe, "-c", "import PIL"],
                                   capture_output=True)
            if probe.returncode == 0:
                subprocess.run([exe, "-c", script, td] + names, check=True)
                return
        print("\nverify needs Pillow somewhere on this machine")


if __name__ == "__main__":
    main()
