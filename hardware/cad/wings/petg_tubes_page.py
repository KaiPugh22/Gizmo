"""Lego-style page (2026-12-14): where each printed PETG tube goes (print/petg_nobrim_1214).
    ~/.local/share/crown-cad/bin/python -I petg_tubes_page.py  ->  docs/assembly/lego/petg_tubes_where.png"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'tools'))
import wings as Wg
from build123d import Location, GeomType
from mesh import triangles
from render import render, cam
from PIL import Image, ImageDraw, ImageFont
H = '/System/Library/Fonts/Helvetica.ttc'
F, FS, FN, FT = (ImageFont.truetype(H, s) for s in (46, 36, 110, 70))
ALU, STEEL = (0.80, 0.82, 0.86), (0.45, 0.46, 0.50)
GREEN, ORANGE, BLUE = (0.20, 0.62, 0.48), (0.92, 0.58, 0.18), (0.35, 0.47, 0.82)
T = lambda s, tol=0.03: triangles(s, tol)[0]

def arrow(d, p0, p1, col=(240, 120, 20)):
    d.line([p0, p1], fill=col, width=14)
    v = np.array(p1, float) - np.array(p0, float); v /= np.linalg.norm(v); n = np.array([-v[1], v[0]])
    tip = np.array(p1, float); d.polygon([tuple(tip + v * 30), tuple(tip - v * 6 + n * 24), tuple(tip - v * 6 - n * 24)], fill=col)

def panel(parts, R, focus, scale, size=(1500, 740)):
    return render(parts, R, size=size, scale=scale, centre=focus, min_px=0.01)

R = cam((-0.45, -0.65, -0.62), (0, 0, 1))
blade = Wg.blade_part(0)
px, py = Wg.PEG[0]
bt = Wg.tube(0, 0, 0, 2.1, 4.0, 3.1)                       # bearing tube, lifted above the blade's bore
fs = Wg.tube(px, py, 0, 2.95, 3.0, 2.1)                    # follower sleeve, below the blade on the M2
lift = 9.0
p1 = [(T(blade, 0.05), ALU), (T(bt.moved(Location((0, 0, 2.0 + lift)))), GREEN)]
p2 = [(T(blade, 0.05), ALU), (T(fs.moved(Location((0, 0, -2.95 - lift)))), ORANGE)]
leaf = Wg.leaf_alu_flat()
bore = None
for f in leaf.faces():
    if f.geom_type == GeomType.CYLINDER and abs(f.radius - 2.05) < 0.1:
        bb = f.bounding_box(); bore = ((bb.min.X + bb.max.X) / 2, (bb.min.Y + bb.max.Y) / 2); break
lb = leaf.bounding_box()
ts = Wg.tube(bore[0], bore[1], 0, 4.1, 4.0, 3.1)
p3 = [(T(leaf, 0.05), ALU), (T(ts.moved(Location((0, 0, lb.max.Z + lift)))), BLUE)]

W, Hh = 2480, 3508
page = Image.new('RGB', (W, Hh), (255, 255, 255)); d = ImageDraw.Draw(page)
d.text((80, 50), 'Where each PETG tube goes (per wing)', font=FT, fill=(0, 0, 0))
rows = [
    ('1', '3x  green: bearing tube', '4.0 wide, 2.1 tall (short)', 'into each blade\'s pivot hole, on the pivot post,\na washer above and below', p1, (0, 0, 6), GREEN, 'down'),
    ('2', '3x  orange: follower sleeve', '3.0 wide, 2.95 tall (thinnest)', 'on the M2 follower screw, UNDER each blade;\nit rolls in the cam plate slot', p2, (px, py, -5), ORANGE, 'up'),
    ('3', '1x  blue: turntable sleeve', '4.0 wide, 4.1 tall (twice the green)', 'through the leaf\'s bore; the M3 x 16 goes up\nthrough it into the turntable arm', p3, (bore[0], bore[1], lb.max.Z + 4), BLUE, 'down'),
]
y = 170
for num, title, size_t, where, parts, focus, col, dirn in rows:
    d.rounded_rectangle([60, y, W - 60, y + 1040], 36, outline=(130, 130, 140), width=5)
    d.text((100, y + 20), num, font=FN, fill=(0, 0, 0))
    c255 = tuple(int(v * 255) for v in col)
    d.text((260, y + 40), title, font=F, fill=c255); d.text((260, y + 100), size_t, font=FS, fill=(80, 80, 80))
    im = panel(parts, R, np.array(focus), 26.0)
    page.paste(im, (500, y + 165))
    d.text((260, y + 930), where, font=FS, fill=(0, 0, 0))
    ax = 1140
    if dirn == 'down':
        arrow(d, (ax, y + 300), (ax, y + 530))
    else:
        arrow(d, (ax, y + 790), (ax, y + 560))
    y += 1080
d.text((80, Hh - 100), 'Spares: 2 of each. Tell them apart by size: orange is the thin one; blue is the tall one.', font=FS, fill=(90, 90, 90))
out = os.path.join(HERE, 'docs', 'assembly', 'lego', 'petg_tubes_where.png'); page.save(out); print(out, bore)
