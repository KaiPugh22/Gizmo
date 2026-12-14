"""One Lego-style page for Kai (2026-12-14): which wing jobs he can do now, and which wait for a print.
    ~/.local/share/crown-cad/bin/python -I do_now_page.py   ->  docs/assembly/lego/do_now_2026-12-14.png"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'tools'))
from render import render, cam
from PIL import Image, ImageDraw, ImageFont
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
H = '/System/Library/Fonts/Helvetica.ttc'
F, FS, FN, FT = (ImageFont.truetype(H, s) for s in (34, 28, 80, 60))
OAK, ALU, PLA, GEAR, BLUE = (0.80, 0.62, 0.40), (0.80, 0.82, 0.86), (0.30, 0.30, 0.34), (0.60, 0.32, 0.20), (0.15, 0.25, 0.60)


def stl(name, col, off=(0, 0, 0)):
    p = os.path.join(HERE, 'stl', name + '.stl')
    b = open(p, 'rb').read(); n = int.from_bytes(b[80:84], 'little')
    v = np.frombuffer(b, dt, count=n, offset=84)['v'].astype(float)
    return (v - v.reshape(-1, 3).min(0) + np.array(off), col)


def thumb(parts, w=520, h=360):
    if not parts:
        return Image.new('RGB', (w, h), (255, 255, 255))
    allv = np.concatenate([p[0].reshape(-1, 3) for p in parts]); c = (allv.min(0) + allv.max(0)) / 2
    R = cam((-0.55, -0.75, -0.55), (0, 0, 1))
    q = (allv - c) @ R.T; span = max(np.ptp(q[:, 0]) / (w * 0.85), np.ptp(q[:, 1]) / (h * 0.85))
    return render(parts, R, size=(w, h), scale=1.0 / span, centre=c, min_px=0.01)


def screw(length, d=3.0, head=6.0):          # a countersunk M3 drawn as a bar, for the grind tile
    im = Image.new('RGB', (520, 360), (255, 255, 255)); g = ImageDraw.Draw(im)
    s = 18.0; x0, y = 60, 180
    g.polygon([(x0, y - head * s / 2), (x0 + 1.7 * s, y - d * s / 2), (x0 + 1.7 * s, y + d * s / 2), (x0, y + head * s / 2)], fill=(120, 122, 128))
    g.rectangle([x0 + 1.7 * s, y - d * s / 2, x0 + length * s, y + d * s / 2], fill=(140, 142, 148))
    g.rectangle([x0 + 19 * s, y - d * s / 2 - 6, x0 + length * s, y + d * s / 2 + 6], outline=(200, 0, 0), width=5)
    g.text((x0 + 19 * s - 40, y + 50), 'grind 1.0 off', font=FS, fill=(200, 0, 0))
    return im


NOW = [
    ('File the 6 follower screw heads', 'M2 x 5: head to 3.0-3.4 across, 1.6 tall', [stl('blade_leading', ALU)]),
    ('Drill the follower holes 2.0', 'each blade, square to it; tiny deburr', [stl('blade_middle', ALU)]),
    ('3 inserts into the turntable arm', '2 in its top for the block, 1 over the axis', [stl('sector', GEAR)]),
    ('Arm onto the block', '2x M3 x 10 countersunk, from the block\'s front', [stl('block', OAK), stl('sector', GEAR, (40, 0, 0))]),
    ('Glue 2 square nuts into the front cap', 'epoxy, leave overnight', [stl('cap', ALU)]),
    ('Grind the 2 rack-stack bolts', 'M3 x 20 countersunk -> 19 long', None),
    ('Try the rack on the 16T', 'slides along it freely, no tight spot', [stl('rack_print', GEAR), stl('pinion16', GEAR, (16, 0, 0))]),
    ('Check plate 0 takes an M3', 'both 3.0 holes; if not, open to 3.2-3.3', [stl('cam_leading', ALU)]),
]
WAIT = [
    ('Fan servo into the block', 'cable notch page first'),
    ('Blades + cam plates on the posts', 'SPACERS + TUBES_NOBRIM'),
    ('Glue the followers', 'TUBES_NOBRIM (sleeves)'),
    ('Rack stack + bolts', 'CASSETTE_SPACERS'),
    ('Base plate glue, leaf, 25T, turntable', 'BASE_LOWER + turntable sleeve'),
    ('Swing servo into the oak cap', 'cable notch page first'),
]
W, Hh = 2480, 3508
page = Image.new('RGB', (W, Hh), (255, 255, 255)); d = ImageDraw.Draw(page)
d.text((80, 60), 'Wing: do now, while the prints run', font=FT, fill=(0, 0, 0))
d.rounded_rectangle([60, 170, W - 60, 230], 20, fill=(40, 150, 70)); d.text((90, 178), 'DO NOW', font=F, fill=(255, 255, 255))
tw, th = 1150, 560
for i, (t, sub, parts) in enumerate(NOW):
    x = 60 + (i % 2) * (tw + 60); y = 260 + (i // 2) * (th + 20)
    d.rounded_rectangle([x, y, x + tw, y + th], 30, outline=(40, 150, 70), width=5)
    d.text((x + 30, y + 15), str(i + 1), font=FN, fill=(40, 150, 70))
    d.text((x + 140, y + 30), t, font=F, fill=(0, 0, 0)); d.text((x + 140, y + 80), sub, font=FS, fill=(80, 80, 80))
    im = screw(20) if parts is None else thumb(parts)
    page.paste(im, (x + (tw - im.width) // 2, y + 150))
y0 = 260 + 4 * (th + 20) + 20
d.rounded_rectangle([60, y0, W - 60, y0 + 60], 20, fill=(200, 60, 40)); d.text((90, y0 + 8), 'WAIT FOR', font=F, fill=(255, 255, 255))
for i, (t, why) in enumerate(WAIT):
    x = 60 + (i % 2) * (tw + 60); y = y0 + 90 + (i // 2) * 120
    d.rounded_rectangle([x, y, x + tw, y + 100], 24, outline=(200, 60, 40), width=4)
    d.text((x + 30, y + 14), t, font=F, fill=(0, 0, 0)); d.text((x + 30, y + 58), 'needs: ' + why, font=FS, fill=(200, 60, 40))
out = os.path.join(HERE, 'docs', 'assembly', 'lego', 'do_now_2026-12-14.png'); page.save(out); print(out)
