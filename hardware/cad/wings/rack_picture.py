"""
The rack after T4 (README "Rack"): how T2, the 30 deg V-bit, fits her gap with the teeth up, and the metal and printed
racks in plan, into docs/rack-t2-and-stand-in.png.

    ~/.local/share/crown-cad/bin/python -I rack_picture.py
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wings as Wg  # noqa: E402
from build123d import Box, Location  # noqa: E402

try:
    FONT = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 22)
    SMALL = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 17)
except OSError:
    FONT = SMALL = ImageFont.load_default()
INK, GREY, ALU, PLA, BIT, RED = (30, 30, 34), (150, 150, 155), (205, 210, 218), (196, 140, 110), (70, 110, 190), (200, 40, 40)


def outline(face, n=16):
    """Each wire of a face as a list of (x, y) points, edges sampled."""
    out = []
    for w in [face.outer_wire()] + list(face.inner_wires()):
        pts = []
        for e in w.edges():
            k = 1 if e.geom_type == 'LINE' else n
            pts += [(p.X, p.Y) for p in (e.position_at(i / k) for i in range(k + 1))]
        out.append(pts)
    return out


def section(body):
    z = sum(Wg.RACK_PLATE_Z) / 2
    sl = body & Box(60, 60, 0.02, align=None).moved(Location((-60, -20, z - 0.01)))
    return [f for f in sl.faces() if abs(f.normal_at().Z) > 0.999 and f.center().Z > z][0]


def gap_panel(W=760, H=520):
    """One gap, teeth up (rack x -> up), T2 with its tip in the left root corner and tracing the right flank."""
    im = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(im)
    s = 105.0                                           # px per mm
    land, depth, room = Wg.rack_v_margin()
    ox, oy = W / 2, H - 70                              # root centre on the picture

    def Pd(h, u):                                       # height above the root, offset along the rack
        return (ox + u * s, oy - h * s)
    # the metal: her profile around this gap, as a band 2.25 + 0.6 deep
    t20 = math.tan(math.radians(20))
    half_root, top = land / 2, depth
    pitch = math.pi
    pts = []
    for k in (-1, 0, 1):
        c = k * pitch
        pts += [Pd(top, c - half_root - top * t20), Pd(0, c - half_root), Pd(0, c + half_root), Pd(top, c + half_root + top * t20)]
    pts = [p for p in pts if abs(p[0] - ox) <= pitch * 0.85 * s + 1]
    pts = [Pd(-0.25, -pitch * 0.85), Pd(top, -pitch * 0.85)] + pts + [Pd(top, pitch * 0.85), Pd(-0.25, pitch * 0.85)]
    d.polygon(pts, fill=ALU, outline=INK)
    t15, tip = math.tan(math.radians(15)), Wg.RACK_TOOL['tip']

    def bit(h0, u0, col, w=3):                          # T2 with the left end of its tip flat at (h0, u0)
        hh = top + 0.3 - h0
        q = [Pd(h0, u0), Pd(h0, u0 + tip), Pd(h0 + hh, u0 + tip + hh * t15), Pd(h0 + hh, u0 - hh * t15)]
        d.line(q + [q[0]], fill=col, width=w)
    bit(0, -half_root, BIT)                             # tip in the left root corner
    hR = 1.2                                            # tracing the right flank at 1.2 up (right end of the tip on it)
    bit(hR, half_root + hR * t20 - tip, (90, 160, 90))
    # the room left at the tip line, beside the bit in the corner
    for h, txt in ((0.0, '%.2f clear at the root' % room), (top, '%.2f at the tip line' % (room + top * (t20 - t15)))):
        x0, x1 = Pd(h, -half_root + tip + h * t15)[0], Pd(h, half_root + h * t20)[0]
        yl = Pd(h, 0)[1] - 10
        d.line([x0, yl, x1, yl], fill=RED, width=3)
        d.text((x1 + 10, yl - 12), txt, font=FONT, fill=RED)
    d.text((20, 16), 'A. One gap, teeth up: T2 (30 deg, 0.3 tip) inside her 20 deg flanks', font=FONT, fill=INK)
    d.text((20, 46), 'blue: tip in the left root corner; red: room left beside its far side', font=SMALL, fill=BIT)
    d.text((20, 68), 'green: tip tracing a flank (its near side leans away from the flank)', font=SMALL, fill=(60, 130, 60))
    d.text((20, H - 28), 'root land %.2f, depth %.2f; passes run across the bar (into the page)' % (land, depth), font=SMALL, fill=INK)
    return im


def plan_panel(W=760, H=520):
    im = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(im)
    s = 15.0
    d.text((20, 16), 'B. In plan, as fitted (16T to the left)', font=FONT, fill=INK)
    for k, (name, body, col) in enumerate((('metal: 10 deep, notches open at the back', Wg.rack_plate(), ALU),
                                           ('printed stand-in: 12 deep, slots', Wg.rack_print(), PLA))):
        f = section(body)
        ox, oy = 90 + k * 340, 470
        wires = outline(f)
        P = lambda p: (ox + (p[0] + 36) * s, oy - (p[1] + 7) * s)
        d.polygon([P(p) for p in wires[0]], fill=col, outline=INK)
        for w in wires[1:]:
            d.polygon([P(p) for p in w], fill='white', outline=INK)
        for x, y in Wg.CAR_BOLTS:
            c = P((x, y))
            d.ellipse([c[0] - 1.5 * s, c[1] - 1.5 * s, c[0] + 1.5 * s, c[1] + 1.5 * s], outline=GREY, width=2)
        d.text((ox - 20, 60), name, font=SMALL, fill=INK)
    d.text((20, H - 32), 'grey circles: the two stack bolts (M3), at x -26', font=SMALL, fill=GREY)
    return im


def main():
    a, b = gap_panel(), plan_panel()
    out = Image.new('RGB', (a.width + b.width, max(a.height, b.height)), 'white')
    out.paste(a, (0, 0))
    out.paste(b, (a.width, 0))
    p = os.path.join(HERE, 'docs', 'rack-t2-and-stand-in.png')
    out.save(p)
    print(p)


if __name__ == '__main__':
    main()
