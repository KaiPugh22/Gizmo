"""Section through one follower, to scale, from wings.py's numbers (2026-12-14).
    ~/.local/share/crown-cad/bin/python -I follower_stack_section.py -> docs/assembly/lego/follower_stack.png"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wings as Wg
from PIL import Image, ImageDraw, ImageFont
H = '/System/Library/Fonts/Helvetica.ttc'
F, FS, FT = (ImageFont.truetype(H, s) for s in (40, 32, 64))
(d, L), (hd, hh), (od, bore, (s0, s1)) = Wg.FOL_SCREW, Wg.FOL_HEAD, Wg.FOL_SLEEVE
top_h = Wg.FOL_HEAD_TOP; T = Wg.PLATE_T
cam0, cam1 = -0.5 - T, -0.5                                  # the cam plate under this blade, blade frame
S = 115.0; cx, z0 = 1250, 560                                 # px per mm; x centre; y of blade-frame z 0
Y = lambda z: z0 - z * S; X = lambda x: cx + x * S
img = Image.new('RGB', (2480, 1800), (255, 255, 255)); g = ImageDraw.Draw(img)
g.text((80, 50), 'Follower stack, cut through the middle (to scale)', font=FT, fill=(0, 0, 0))
ALU, PETG, STEEL, PAPER = (200, 204, 212), (235, 150, 50), (110, 112, 120), (245, 240, 215)
# blade (with its 2.0 hole) and the cam plate (its 3.5 slot)
for (za, zb, half, col, name) in ((0, T, d / 2, ALU, 'blade (2.0 aluminium)'), (cam0, cam1, 3.5 / 2, ALU, 'cam plate (2.0): its 3.5 slot')):
    g.rectangle([X(-5.5), Y(zb), X(-half), Y(za)], fill=col, outline=(90, 90, 100), width=3)
    g.rectangle([X(half), Y(zb), X(5.5), Y(za)], fill=col, outline=(90, 90, 100), width=3)
    g.text((X(5.8), (Y(za) + Y(zb)) / 2 - 22), name, font=F, fill=(0, 0, 0))
# paper shim (only while gluing)
g.rectangle([X(-2.6), Y(0), X(-bore / 2), Y(-0.1)], fill=PAPER, outline=(160, 150, 110)); g.rectangle([X(bore / 2), Y(0), X(2.6), Y(-0.1)], fill=PAPER, outline=(160, 150, 110))
# sleeve
g.rectangle([X(-od / 2), Y(s1), X(-bore / 2), Y(s0)], fill=PETG, outline=(150, 90, 20), width=3)
g.rectangle([X(bore / 2), Y(s1), X(od / 2), Y(s0)], fill=PETG, outline=(150, 90, 20), width=3)
# screw: shank and head
g.rectangle([X(-d / 2), Y(top_h + L), X(d / 2), Y(top_h)], fill=STEEL)
g.rectangle([X(-hd / 2), Y(top_h), X(hd / 2), Y(top_h - hh)], fill=STEEL)
def dim(za, zb, x, txt, side=-1):
    xa = X(x); g.line([(xa, Y(za)), (xa, Y(zb))], fill=(200, 30, 30), width=4)
    for z in (za, zb): g.line([(xa - 18, Y(z)), (xa + 18, Y(z))], fill=(200, 30, 30), width=4)
    g.text((xa - 20 - (len(txt) * 19 if side < 0 else -40), (Y(za) + Y(zb)) / 2 - 20), txt, font=F, fill=(200, 30, 30))
dim(0, T, -6.5, 'blade 2.0')
dim(-0.1, 0, 3.4, '0.1 paper', 1)
dim(s0, s1, -6.5, 'sleeve %.2f' % (s1 - s0))
dim(top_h - hh, top_h, -6.5, 'head %.1f' % hh)
g.text((X(-5.5), Y(T) - 80), 'screw tip: 0.1 under the blade\'s top face (file flush if proud)', font=FS, fill=(60, 60, 60))
rows = [
    ('1', 'M2 x 5 cap screw, 12.9 steel, head filed to %.1f across x %.1f tall' % (hd, hh)),
    ('2', 'PETG follower sleeve, %.1f wide x %.2f tall, bore reamed %.1f, greased: it must SPIN' % (od, s1 - s0, bore)),
    ('3', '0.1 paper between sleeve and blade while the glue cures, then pulled out'),
    ('4', 'up into the blade\'s 2.0 hole from underneath; Loctite 638 on the screw only'),
    ('5', 'the sleeve rolls in the cam plate\'s slot; the head hangs under the cam plate'),
    ('', 'Leading blade only: its head dips 0.7 below the oak block\'s top, into the groove cut for it'),
]
y = 1330
for n, t in rows:
    if n: g.ellipse([80, y - 2, 130, y + 48], outline=(0, 0, 0), width=4); g.text((95, y + 2), n, font=FS, fill=(0, 0, 0))
    g.text((160, y), t, font=FS, fill=(0, 0, 0) if n else (150, 60, 20)); y += 70
out = os.path.join(HERE, 'docs', 'assembly', 'lego', 'follower_stack.png'); img.save(out); print(out, s0, s1, top_h)
