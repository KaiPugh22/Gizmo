"""Bench page: where every servo plugs into BC-EYE, with the two wing fans on J18 P0.02/P0.03.

Pin positions are read from hardware/electronics/pcb/EEG 1/EEG 1.kicad_pcb (local mm, board
origin top-left, USB at the top). Pin functions: hardware/electronics/netlist.txt (J22, J18).
Writes docs/assembly/lego/servo_wiring_board.png.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / 'docs/assembly/lego/servo_wiring_board.png'

H = '/System/Library/Fonts/Helvetica.ttc'
f = lambda s, i=0: ImageFont.truetype(H, s, index=i)
FT, FH, F, FS, FXS = f(54, 1), f(34, 1), f(28), f(24), f(20)

SIG, V5, GND = (240, 140, 20), (215, 40, 40), (110, 70, 40)
GREY, INK, PCB = (175, 175, 175), (30, 30, 30), (40, 110, 70)
BLUE = (40, 110, 210)

img = Image.new('RGB', (2100, 1420), 'white')
d = ImageDraw.Draw(img)
d.text((50, 30), 'Where each servo plugs in  (BC-EYE, top view, USB at the top)', font=FT, fill=INK)
d.text((50, 100), 'J22 = servo header (right edge).  J18 = programming header (top edge): only the two fan SIGNAL wires go there.',
       font=F, fill=(80, 80, 80))

# ---------------- panel A: the board, true layout ----------------
S, BX, BY = 14, 70, 230                       # px per mm, board top-left
P = lambda x, y: (BX + x * S, BY + y * S)
d.rounded_rectangle([*P(0, 0), *P(45, 35)], 14, fill=PCB, outline=(20, 70, 40), width=4)
d.text((BX, BY - 44), 'A  the board', font=FH, fill=INK)


def part(x0, y0, x1, y1, name, col=(60, 140, 95)):
    d.rectangle([*P(x0, y0), *P(x1, y1)], fill=col, outline=(25, 80, 50), width=2)
    w = d.textlength(name, font=FXS)
    cx, cy = P((x0 + x1) / 2, (y0 + y1) / 2)
    d.text((cx - w / 2, cy - 11), name, font=FXS, fill='white')


part(20.6, 0, 29.1, 6.2, 'USB  J1', (150, 150, 150))
part(0.6, 3, 7.6, 13, 'electrodes J6')
part(35.9, 1.9, 42.9, 8.1, 'radio U11')
part(27.6, 20.3, 34.6, 27.3, 'PCA9685')
part(10.5, 30.5, 38.6, 34.4, 'stones J24')

J18 = {n: (x, y) for n, x, y in [(1, 17.68, 1.86), (2, 17.68, 4.4), (3, 15.14, 1.86), (4, 15.14, 4.4),
                                (5, 12.6, 1.86), (6, 12.59, 4.4), (7, 10.06, 1.86), (8, 10.06, 4.4),
                                (9, 7.52, 1.86), (10, 7.52, 4.4)]}
J22 = {n: (40.41 if n % 2 else 42.95, 17.52 + 2.54 * ((n - 1) // 2)) for n in range(1, 13)}
J22FN = {1: 'L swing', 2: 'R swing', 3: '+5V', 4: '+5V', 5: 'GND', 6: 'GND',
         7: 'eye 1', 8: 'eye 2', 9: '+5V', 10: 'eye 3', 11: 'GND', 12: 'eye 4'}
col22 = lambda n: V5 if J22FN[n] == '+5V' else GND if J22FN[n] == 'GND' else SIG
col18 = lambda n: (120, 120, 120) if n == 9 else (30, 150, 60) if n == 10 else GND if n in (2, 6) else (215, 215, 215)

for pins, colf in ((J18, col18), (J22, col22)):
    xs = [p[0] for p in pins.values()]; ys = [p[1] for p in pins.values()]
    d.rectangle([*P(min(xs) - 1.4, min(ys) - 1.4), *P(max(xs) + 1.4, max(ys) + 1.4)], fill=(25, 25, 25))
    for n, (x, y) in pins.items():
        cx, cy = P(x, y)
        d.rectangle([cx - 8, cy - 8, cx + 8, cy + 8], fill=colf(n))
d.text(P(9.0, 6.8), 'J18  (zoom C)', font=FS, fill='white')
d.text(P(28.0, 13.2), 'J22  (zoom B)', font=FS, fill='white')
# zoom boxes
d.rectangle([*P(5.6, 0.1), *P(19.6, 6.2)], outline=BLUE, width=4)
d.rectangle([*P(38.6, 15.7), *P(44.8, 32.0)], outline=BLUE, width=4)

# ---------------- panel B: J22 zoom ----------------
ZX, ZY, PIT = 1180, 210, 74
d.text((800, 160), 'B  J22', font=FH, fill=INK)
d.rectangle([ZX - 40, ZY - 30, ZX + PIT + 40, ZY + 5 * PIT + 30], fill=(25, 25, 25))
for n in range(1, 13):
    cx = ZX + (0 if n % 2 else PIT); cy = ZY + PIT * ((n - 1) // 2)
    d.rectangle([cx - 22, cy - 22, cx + 22, cy + 22], fill=col22(n))
    t = str(n); w = d.textlength(t, font=FS)
    d.text((cx - w / 2, cy - 13), t, font=FS, fill='white')
d.text((ZX + PIT + 60, ZY + 5 * PIT + 34), 'board edge', font=FXS, fill=(110, 110, 110))
d.line([(ZX + PIT + 50, ZY - 40), (ZX + PIT + 50, ZY + 5 * PIT + 60)], fill=(150, 150, 150), width=2)

# wing plugs: stock 3-pin plugs running down a column
for col, name, side in ((0, 'LEFT swing plug', -1), (1, 'RIGHT swing plug', 1)):
    cx = ZX + col * PIT
    d.rounded_rectangle([cx - 30, ZY - 30, cx + 30, ZY + 2 * PIT + 30], 8, outline=(0, 0, 0), width=5)
    if side < 0:
        d.text((800, ZY - 4), 'pins 1 3 5', font=F, fill=INK)
        d.text((800, ZY + 32), name, font=FS, fill=(80, 80, 80))
        d.text((800, ZY + 64), 'orange at pin 1', font=FS, fill=SIG)
        d.line([(1010, ZY + 50), (cx - 32, ZY + 50)], fill=INK, width=2)
    else:
        d.text((ZX + PIT + 70, ZY - 4), 'pins 2 4 6', font=F, fill=INK)
        d.text((ZX + PIT + 70, ZY + 32), name, font=FS, fill=(80, 80, 80))
        d.text((ZX + PIT + 70, ZY + 64), 'orange at pin 2', font=FS, fill=SIG)

# eye group
ey = ZY + 3 * PIT
d.rounded_rectangle([ZX - 34, ey - 34, ZX + PIT + 34, ey + 2 * PIT + 34], 8, outline=(120, 60, 160), width=5)
d.text((800, ey - 6), 'EYE, all four', font=F, fill=(120, 60, 160))
d.text((800, ey + 30), 'signals 7, 8, 10, 12', font=FS, fill=INK)
d.text((800, ey + 62), 'one +5V: pin 9', font=FS, fill=V5)
d.text((800, ey + 94), 'one GND: pin 11', font=FS, fill=GND)
d.text((800, ey + 130), 'splice the 4 reds to 9,', font=FXS, fill=(80, 80, 80))
d.text((800, ey + 154), 'the 4 browns to 11', font=FXS, fill=(80, 80, 80))

# ---------------- panel C: J18 zoom ----------------
CX, CY, CP = 1960, 245, 62           # pin 1 at the right, pin 9 at the left, odd row on the board edge
d.text((1500, 160), 'C  J18', font=FH, fill=INK)
d.rectangle([CX - 4 * CP - 34, CY - 34, CX + 34, CY + CP + 34], fill=(25, 25, 25))
for n in range(1, 11):
    cx = CX - CP * ((n - 1) // 2); cy = CY + (0 if n % 2 else CP)
    d.rectangle([cx - 20, cy - 20, cx + 20, cy + 20], fill=col18(n))
    t = str(n); w = d.textlength(t, font=FXS)
    d.text((cx - w / 2, cy - 11), t, font=FXS, fill='white')
    if n in (2, 6):
        d.line([cx - 26, cy - 26, cx + 26, cy + 26], fill=(220, 0, 0), width=4)
        d.line([cx - 26, cy + 26, cx + 26, cy - 26], fill=(220, 0, 0), width=4)
d.text((CX - 4 * CP - 40, CY - 80), 'board edge (top)', font=FXS, fill=(110, 110, 110))
lx = CX - 4 * CP
d.text((1500, CY + CP + 60), 'pin 9  = P0.02 -> RIGHT fan  (GREY jumper)', font=FS, fill=(110, 110, 110))
d.text((1500, CY + CP + 92), 'pin 10 = P0.03 -> LEFT fan  (GREEN jumper)', font=FS, fill=(30, 150, 60))
d.text((1500, CY + CP + 132), 'pins 2, 6 = EEG ground:', font=FS, fill=(200, 0, 0))
d.text((1500, CY + CP + 162), 'never a servo brown here', font=FS, fill=(200, 0, 0))
d.text((1500, CY + CP + 196), 'pale = SWD / I2C, leave free', font=FXS, fill=(110, 110, 110))

# ---------------- panel D: fan power splice ----------------
DY = 830
d.text((50, DY), 'D  each fan servo, wired', font=FH, fill=INK)


def servo(x, y, label):
    d.rounded_rectangle([x, y, x + 150, y + 80], 10, fill=(40, 80, 170), outline=(20, 40, 90), width=3)
    d.ellipse([x + 92, y + 18, x + 136, y + 62], fill='white', outline=(20, 40, 90), width=3)
    d.text((x + 10, y + 90), label, font=FS, fill=INK)


servo(70, DY + 80, 'fan servo')
servo(70, DY + 290, 'swing servo (same wing)')
# swing plug into J22
plug = (720, DY + 255)
d.rounded_rectangle([plug[0], plug[1], plug[0] + 70, plug[1] + 150], 8, fill=(20, 20, 20))
d.text((plug[0] + 86, plug[1] + 18), 'J22 plug', font=F, fill=INK)
d.text((plug[0] + 86, plug[1] + 56), '(R: 2 4 6,  L: 1 3 5)', font=FS, fill=(80, 80, 80))
for k, c in enumerate((SIG, V5, GND)):
    y = DY + 315 + k * 18
    d.line([(220, y), (640, y), (plug[0], plug[1] + 30 + k * 45)], fill=c, width=8)
# fan red/brown spliced into the swing red/brown
for k, c in enumerate((V5, GND)):
    sx, sy = 470 + k * 60, DY + 333 + k * 18
    d.line([(220, DY + 130 + k * 18), (sx, DY + 130 + k * 18), (sx, sy)], fill=c, width=8)
    d.ellipse([sx - 13, sy - 13, sx + 13, sy + 13], fill='white', outline=c, width=5)
d.text((440, DY + 400), 'splice + heatshrink', font=FS, fill=INK)
# fan orange to J18
d.line([(220, DY + 112), (720, DY + 112)], fill=SIG, width=8)
d.rounded_rectangle([720, DY + 92, 760, DY + 132], 6, fill=(20, 20, 20))
d.text((776, DY + 94), 'J18 pin 9 (right, grey) / pin 10 (left, green)', font=F, fill=SIG)
d.text((776, DY + 132), 'the fan\'s orange signal only, on a single-pin Dupont', font=FS, fill=(80, 80, 80))

# ---------------- rules ----------------
RX, RY = 1330, 830
d.rounded_rectangle([RX, RY, 2060, 1380], 16, outline=(200, 0, 0), width=4)
d.text((RX + 24, RY + 18), 'Rules', font=FH, fill=(200, 0, 0))
rules = [
    'Fan: only orange goes to J18.',
    '  Red + brown join the same wing\'s',
    '  swing lead, so they reach J22.',
    'No servo brown on J18 at all.',
    'Change plugs with USB out.',
    'The firmware on the board drives',
    '  the fans from J18 (P0.02, P0.03)',
    '  since the 2026-12-14 build.',
    'Eye: four on one +5V / GND is',
    '  how J22 was laid out. Fine.',
]
for i, r in enumerate(rules):
    d.text((RX + 24, RY + 80 + i * 44), r, font=FS, fill=INK)

OUT.parent.mkdir(parents=True, exist_ok=True)
img.save(OUT)
print(OUT)
