"""Bench page: the eye servo harness. Four DM-S0020 share one +5 V / GND pair to J22 pins 9 and 11.

Currents from hardware/electronics/design-decisions.md section 4 (DM-S0020: 35 mA run, ~150 mA stall,
an estimate; 4.8-6.0 V). 28 AWG copper = 0.213 ohm/m. Writes docs/assembly/lego/eye_harness_28awg.png.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / 'docs/assembly/lego/eye_harness_28awg.png'
H = '/System/Library/Fonts/Helvetica.ttc'
f = lambda s, i=0: ImageFont.truetype(H, s, index=i)
FT, FH, F, FS = f(52, 1), f(34, 1), f(28), f(24)
SIG, V5, GND, INK = (240, 140, 20), (215, 40, 40), (110, 70, 40), (30, 30, 30)
OK, WARN = (30, 140, 60), (200, 120, 0)
BLACK = (20, 20, 20)
# Kai's jumper colours, 2026-12-14 (software/firmware/bc_eye/docs/eye-orientation.md)
JUMP = [((120, 75, 35), 'brown', 7, 'look L/R'), ((40, 90, 220), 'blue', 8, 'tilt up/down'),
        ((240, 140, 20), 'orange', 10, 'right lid (lower lid servo)'), ((140, 60, 190), 'purple', 12, 'left lid (TOP lid servo)')]

img = Image.new('RGB', (1900, 1150), 'white')
d = ImageDraw.Draw(img)
d.text((50, 30), 'Eye harness: is 28 AWG enough?  Yes.', font=FT, fill=INK)
d.text((50, 98), 'Four eye servos (DM-S0020, 2 g), one shared +5V / GND pair to the board.', font=F, fill=(80, 80, 80))

# four servos
SX = 70
for i in range(4):
    y = 190 + i * 120
    d.rounded_rectangle([SX, y, SX + 120, y + 70], 10, fill=(40, 80, 170), outline=(20, 40, 90), width=3)
    d.ellipse([SX + 74, y + 14, SX + 110, y + 56], fill='white', outline=(20, 40, 90), width=3)
    d.text((SX + 8, y + 74), f'eye {i + 1}', font=FS, fill=INK)
    jc, jn, jp, jr = JUMP[i]
    # red and brown to the splice
    for k, c in enumerate((V5, GND)):
        yy = y + 30 + k * 16
        d.line([(SX + 120, yy), (430 + k * 40, yy), (430 + k * 40, 380 + k * 40)], fill=c, width=6)  # servo leads: red/brown
    # orange runs on to its own pin
    yy = y + 14
    d.line([(SX + 120, yy), (360 - i * 14, yy), (360 - i * 14, 700 + i * 34), (1180, 700 + i * 34)], fill=jc, width=6)
    d.text((1195, 684 + i * 34), f'eye {i + 1}  {jn}  -> pin {jp}   {jr}', font=FS, fill=jc)

# splices
for k, c in enumerate((V5, GND)):
    cx, cy = 430 + k * 40, 380 + k * 40
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill='white', outline=c, width=6)
d.text((500, 300), 'splice all 4 reds', font=FS, fill=V5)
d.text((500, 332), 'splice all 4 browns', font=FS, fill=GND)
d.text((500, 364), '+ heatshrink', font=FS, fill=INK)

# twisted pair to the board
x0, x1 = 470, 1180
import math
for k, c in enumerate((V5, BLACK)):
    pts = []
    for t in range(0, 201):
        x = x0 + (x1 - x0) * t / 200
        y = 470 + 14 * math.sin(t / 200 * 2 * math.pi * 9 + k * math.pi)
        pts.append((x, y))
    start = (430 + k * 40, 380 + k * 40)
    d.line([start, (start[0], 470), pts[0]], fill=c, width=7)
    d.line(pts, fill=c, width=7)
d.text((600, 510), 'red (+5V) + black (GND), 28 AWG, twisted', font=F, fill=INK)
d.text((600, 548), 'carries up to ~0.6 A (all four stalled, worst case)', font=FS, fill=(80, 80, 80))

# J22 header
HX, HY, P = 1260, 430, 64
d.rectangle([HX - 34, HY - 34, HX + P + 34, HY + 2 * P + 34], fill=(25, 25, 25))
pins = {9: (0, 0, V5), 10: (1, 0, JUMP[2][0]), 11: (0, 1, BLACK), 12: (1, 1, JUMP[3][0])}
for n, (cx, cy, c) in pins.items():
    x, y = HX + cx * P, HY + cy * P
    d.rectangle([x - 22, y - 22, x + 22, y + 22], fill=c)
    w = d.textlength(str(n), font=FS)
    d.text((x - w / 2, y - 13), str(n), font=FS, fill='white')
d.line([(x1, 470), (HX - 22, HY)], fill=V5, width=7)
d.line([(x1, 470), (HX - 22, HY + P)], fill=BLACK, width=7)
d.text((HX - 30, HY - 90), 'J22 (lower half)', font=F, fill=INK)
d.text((HX + P + 50, HY - 14), 'pin 9 = +5V (red)', font=FS, fill=V5)
d.text((HX + P + 50, HY + P - 14), 'pin 11 = GND (black)', font=FS, fill=BLACK)


# drop table
TY = 920
d.text((50, TY - 60), 'Voltage lost in the 28 AWG pair (board gives ~5.0 V, servo needs 4.8 V)', font=FH, fill=INK)
rows = [('run length', 'normal (2 moving)', 'worst (4 stalled)', ''),
        ('20 cm', '0.03 V', '0.05 V', 'fine'),
        ('50 cm', '0.06 V', '0.13 V', 'fine'),
        ('1 m', '0.13 V', '0.26 V', 'too long')]
cols = [60, 330, 700, 1080]
for r, row in enumerate(rows):
    y = TY + r * 46
    for c, txt in enumerate(row):
        col = INK if r == 0 or c < 3 else (OK if txt == 'fine' else WARN)
        d.text((cols[c], y), txt, font=F if r else f(28, 1), fill=col)
d.text((1300, TY + 46), 'Keep it under ~50 cm.', font=F, fill=OK)
d.text((1300, TY + 92), 'Heat: none worth noting.', font=F, fill=OK)

OUT.parent.mkdir(parents=True, exist_ok=True)
img.save(OUT)
print(OUT)
