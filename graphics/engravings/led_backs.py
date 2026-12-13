"""The suit figures on the four stone LED backs (Kai, 2026-12-10: "add engravings to the back of the caps. Add like
the suit themed ones to the 2 mil caps at the back"). Depth maps first, as always (README "Depth maps: convention").

Each LED back is the machining session's flat 2.0 6061 disc (hardware/cnc/led_backs/led_back_2mm.step): Ø24, a 6.0 x 8.5
slot along x at the centre, two Ø2.4 M2 holes at y +-6.8. Its arm's suit figure (glyph_full, design A, as on the arms)
goes on the face you see as on the arms, design A's "beads of suit figures": a full figure each side of the slot
(R 2.7, a point outward) and four of the suit's single-point marks round the rim between them and the screw holes. A
figure centred on the disc can't work: the slot breaks every chord of a pentagram smaller than 32 across. Everything
keeps 0.5 clear of the slot and the holes and 0.6 of the edge. T2 (30 degree V), 0.45 deep, as the arms.

    ~/.local/share/crown-cad/bin/python -I graphics/engravings/led_backs.py
writes led_back_<suit>.png (16-bit depth map), _mask.png, led_backs.json (the strokes, in the disc's frame: origin at
its centre, x along the slot, y through the holes) and led_backs_sheet.png.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import depthmaps as DM  # noqa: E402

D_OUT = 12.0                     # the disc's radius
SLOT = (8.5, 6.0)                # overall length along x, width
HOLES = ((0.0, 6.8), (0.0, -6.8))
HOLE_R = 1.2
DEPTH = 0.45                     # T2, as the arms
MED = (8.4, 2.7)                 # the two full figures: centre's distance out along x, radius (FULL_MIN 2.2-2.6)
BEADS = (8.6, 1.6, (40, 140, 220, 320))   # the single-point marks: radius out, size, angles from +x
CLEAR_HOLE, CLEAR_EDGE = 0.5, 0.6
STONE_SUIT = {'green': 'swords', 'yellow': 'cups', 'pink': 'wands', 'gray': 'pentacles'}
HW = DM.T2.width_at(DEPTH) / 2   # the groove's half width at the surface


def slot_dist(x, y):
    """Distance from (x, y) to the slot's boundary, negative inside."""
    half = (SLOT[0] - SLOT[1]) / 2
    cx = min(max(x, -half), half)
    return math.hypot(x - cx, y) - SLOT[1] / 2


def keepout(x, y):
    """How far the groove's edge is from anything it must clear (negative: too close)."""
    d = min(slot_dist(x, y) - CLEAR_HOLE,
            min(math.hypot(x - hx, y - hy) - HOLE_R for hx, hy in HOLES) - CLEAR_HOLE,
            D_OUT - math.hypot(x, y) - CLEAR_EDGE)
    return d - HW


def rot(p, a):
    c, s = math.cos(a), math.sin(a)
    return (c * p[0] - s * p[1], s * p[0] + c * p[1])


def clip_line(pts, step=0.05):
    """Split a polyline where it comes too close; returns the kept pieces and the length lost."""
    pieces, cur, lost = [], [], 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
        for i in range(n + (1 if b is pts[-1] else 0)):
            t = i / n
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if keepout(*p) >= 0:
                cur.append(p)
            else:
                lost += step
                if len(cur) > 1:
                    pieces.append(cur)
                cur = []
    if len(cur) > 1:
        pieces.append(cur)
    return pieces, lost


def place(lines, fills, cx, cy, a):
    return ([[(cx + rot(p, a)[0], cy + rot(p, a)[1]) for p in ln] for ln in lines],
            [[(cx + rot(p, a)[0], cy + rot(p, a)[1]) for p in fl] for fl in fills])


def figure(suit):
    lines, fills = [], []
    for side in (1, -1):                                   # a full figure each side of the slot, a point outward
        ln, fl = place(*DM.glyph_full(suit, MED[1]), side * MED[0], 0.0, 0.0 if side > 0 else math.pi)
        lines += ln
        fills += fl
    r, size, angs = BEADS
    for deg in angs:                                       # single-point marks, pointing out along their radius
        t = math.radians(deg)
        ln, fl = place(*DM.glyph_mini(suit, size), r * math.cos(t), r * math.sin(t), t)
        lines += ln
        fills += fl
    kept, lost = [], 0.0
    for ln in lines:
        pcs, l = clip_line(ln)
        kept += pcs
        lost += l
    kfills = []
    for fl in fills:
        if all(keepout(*p) >= -HW for p in fl):
            kfills.append(fl)
        else:
            lost += 1.0
    return kept, kfills, lost


def main():
    rep = dict(convention='16-bit, 0.05 mm/px, white = surface, black = 0.5 mm deep', tool='T2', depth=DEPTH,
               medallions=MED, beads=BEADS, clear_hole=CLEAR_HOLE, clear_edge=CLEAR_EDGE, frame="the disc's: origin at its centre, "
               "x along the slot, y through the M2 holes", stones={})
    sheet = []
    for stone, suit in STONE_SUIT.items():
        turn = 0
        lines, fills, lost = figure(suit)
        cv = DM.Canvas(2 * D_OUT, 2 * D_OUT)
        sh = lambda p: (p[0] + D_OUT, p[1] + D_OUT)
        cv.add_outline([sh(p) for p in DM.circ(0, 0, D_OUT, 180)])
        half = (SLOT[0] - SLOT[1]) / 2
        slot = DM.circ(half, 0, SLOT[1] / 2, 24, -math.pi / 2, math.pi / 2) + \
            DM.circ(-half, 0, SLOT[1] / 2, 24, math.pi / 2, 3 * math.pi / 2)
        cv.add_hole_poly([sh(p) for p in slot])
        for hx, hy in HOLES:
            cv.add_disc('holes', sh((hx, hy)), HOLE_R)
        for ln in lines:
            cv.line([sh(p) for p in ln], DM.T2, DEPTH)
        for fl in fills:
            cv.fill([sh(p) for p in fl], DM.T2, DEPTH)
        d, mat = cv.depth()
        v = np.where(mat, np.round(65535 * (1 - d / 0.5)), 65535).astype(np.uint16)
        Image.fromarray(v).save(os.path.join(HERE, 'led_back_%s.png' % suit))
        Image.fromarray((mat * 255).astype(np.uint8)).save(os.path.join(HERE, 'led_back_%s_mask.png' % suit))
        rep['stones'][stone] = dict(suit=suit, turn_deg=turn, lost_mm=round(lost, 2), deepest=round(float(d.max()), 3),
                                    lines=[[[round(x, 4), round(y, 4)] for x, y in ln] for ln in lines],
                                    fills=[[[round(x, 4), round(y, 4)] for x, y in fl] for fl in fills])
        img = (np.where(mat, 205 - (d / 0.5 * 175), 255)).astype(np.uint8)      # metal grey, grooves darker, holes white
        im = Image.fromarray(img).convert('RGB').resize((480, 480), Image.LANCZOS)
        ImageDraw.Draw(im).text((8, 6), '%s (%s stone)' % (suit, stone), fill=(0, 0, 0))
        sheet.append(im)
    out = Image.new('RGB', (480 * 4 + 30, 520), 'white')
    for i, im in enumerate(sheet):
        out.paste(im, (6 + i * 486, 34))
    ImageDraw.Draw(out).text((8, 8), 'Stone LED backs, Ø24 x 2.0 6061: the suit figures, T2 0.45 deep (depth maps; '
                             'darker = deeper; white = holes and outside)', fill=(0, 0, 0))
    out.save(os.path.join(HERE, 'led_backs_sheet.png'))
    json.dump(rep, open(os.path.join(HERE, 'led_backs.json'), 'w'), indent=1)
    for k, v in rep['stones'].items():
        print(k, v['suit'], 'turn', v['turn_deg'], 'lost', v['lost_mm'], 'deepest', v['deepest'])


if __name__ == '__main__':
    main()
