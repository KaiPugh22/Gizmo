"""
The setup sheet for the oak pendant back: side 1 as it lies on the bed, then the blank turned over like a page for
side 2. Each shows the simulated wood (darker = deeper, blue = cut through), XY0, the touch-off spot, where clamps
may sit, and how far the facing runs past the blank. Reads nc/build.json and nc/sim.npz (pb_check.py writes it).

    ~/.local/share/crown-gaze-venv/bin/python -I pb_sheet.py          writes sheet.png beside this file
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
NC = os.path.join(HERE, 'nc')
S = 6.0                     # px a mm
M = 70                      # margin round each panel, px


def main():
    rec = json.load(open(os.path.join(NC, 'build.json')))
    chk = json.load(open(os.path.join(NC, 'check.json')))
    d = np.load(os.path.join(NC, 'sim.npz'))
    W, L, T = rec['stock']
    T1 = rec['faced']
    px = float(d['px'])
    top, bot, top1 = d['top'], d['bot'], d['top1']
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15)
    fb = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 19)
    fs = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 12)
    pw, ph = int(W * S) + 2 * M, int(L * S) + 2 * M
    img = Image.new('RGB', (2 * pw + 40, ph + 380), 'white')
    dr = ImageDraw.Draw(img)

    def panel(ox, side):
        # the wood, as that side sees it at the end of it
        if side == 1:
            depth = T - top1                                  # below the raw top
            full = top1 > 1e-6
            mx = 7.0
        else:
            depth = bot[::-1, :]                              # side 2 X' = W - X
            full = (top > bot + 1e-6)[::-1, :]
            mx = T1 + 0.5
        g = np.clip(1 - depth / mx, 0, 1)
        rgb = np.stack([200 * g + 40, 170 * g + 40, 120 * g + 35], -1)
        rgb[~full] = (150, 200, 235)
        im = Image.fromarray(rgb.transpose(1, 0, 2)[::-1].astype(np.uint8))
        im = im.resize((int(W * S), int(L * S)), Image.NEAREST)
        img.paste(im, (ox + M, M + 40))

        def P(x, y):
            return ox + M + x * S, M + 40 + (L - y) * S

        dr.rectangle([P(0, L), P(W, 0)], outline='black', width=2)
        # the spacer bars along the L-bracket arms, the same on both sides (review finding 6)
        bed = rec['bed']
        sp, arm = bed['spacer'], 100.0
        brown = (130, 80, 30)
        dr.rectangle([P(-sp, 0), P(min(W, arm - bed['corner'][0]), -sp)], fill=(225, 200, 170), outline=brown, width=2)
        dr.rectangle([P(-sp, min(L, arm - bed['corner'][1])), P(0, 0)], fill=(225, 200, 170), outline=brown, width=2)
        dr.text(P(-sp + 0.5, 40), 'S', font=fb, fill=brown)
        dr.text(P(30, -2.0), 'S  spacer bar %g wide, under %.1f over the bed' % (sp, bed['bar_h']), font=fs, fill=brown)
        # the facing's reach past the faces
        if side == 1:
            dr.rectangle([P(-3.7, L + 5.6), P(W + 3.7, -5.6)], outline=(200, 120, 0), width=1)
            dr.text(P(-3.7, L + 9.5), 'facing reaches 3.7 past the sides, 5.6 past the ends, Z-0.50', font=fs, fill=(200, 120, 0))
            tx, ty = rec['touch1']
        else:
            xa = rec['relief_x']
            dr.rectangle([P(xa, L + 5.6), P(W + 3.7, -5.6)], outline=(200, 120, 0), width=1)
            dr.text(P(xa, L + 9.5), 'skim %.1f: X%.1f to 3.7 past the right face, 5.6 past the ends' % (
                rec['z']['relief'], xa), font=fs, fill=(200, 120, 0))
            cx = rec['clamp_x2']
            dr.rectangle([P(0, L), P(cx, 0)], outline=(0, 140, 0), width=3)
            dr.text(P(1.0, L / 2 + 30), 'ZONE A', font=fb, fill=(0, 120, 0))
            dr.text(P(1.0, L / 2 + 25), 'clamps here', font=f, fill=(0, 120, 0))
            dr.text(P(1.0, L / 2 + 21.5), 'X0..%.1f' % cx, font=f, fill=(0, 120, 0))
            dr.text(P(1.0, L / 2 + 18), 'below Z+9', font=f, fill=(0, 120, 0))
            tx, ty = rec['touch2']
        # XY0 and the touch-off
        x0, y0 = P(0, 0)
        dr.ellipse([x0 - 9, y0 - 9, x0 + 9, y0 + 9], outline='red', width=3)
        dr.text((x0 - 60, y0 + 10), 'XY0', font=fb, fill='red')
        a, b = P(tx, ty)
        dr.ellipse([a - 12, b - 12, a + 12, b + 12], outline=(220, 0, 0), width=3)
        dr.rectangle([a + 13, b - 32, a + 205, b - 12], fill='white')
        dr.text((a + 14, b - 32), 'Z0 touch-off X%.1f Y%.1f' % (tx, ty), font=f, fill=(220, 0, 0))
        # the plate's outline
        if side == 1:
            xl = rec['at'][0]
        else:
            xl = rec['xc2'] - rec['numbers']['case_w'] / 2
        yf = rec['at'][1]
        cw, cl = rec['numbers']['case_w'], rec['numbers']['case_l']
        dr.rounded_rectangle([P(xl, yf + cl), P(xl + cw, yf)], radius=int(6 * S), outline=(120, 0, 120), width=2)
        # grain, assumed along the long side
        gx, gy = P(W - 6, 20)
        dr.line([gx, gy, gx, gy - 90], fill=(90, 60, 20), width=2)
        dr.polygon([(gx - 6, gy - 80), (gx + 6, gy - 80), (gx, gy - 92)], fill=(90, 60, 20))
        dr.text((gx - 40, gy + 4), 'grain', font=fs, fill=(90, 60, 20))
        dr.text(P(0, -9.5), 'front edge, Y0', font=f, fill='black')
        dr.text(P(xl + 2, yf + cl + 5.5), 'neck end of the plate, Y %.1f' % (yf + cl), font=fs, fill=(120, 0, 120))

    titles = ['SIDE 1, the outer face up', 'SIDE 2, turned over left to right like a page, the inner face up']
    for k, side in enumerate((1, 2)):
        ox = k * (pw + 40)
        dr.text((ox + 10, 6), titles[k], font=fb, fill='black')
        dr.text((ox + 10, 30), rec['files'][str(side)], font=fs, fill='black')
        panel(ox, side)
    s1, s2 = chk['side1'], chk['side2']
    y = ph + 50
    lines = [
        'Oak block 1, %.1f across X (to 0.1: the page turn mirrors X about it) x %.1f along Y x %.1f thick. Side 2 is built '
        'for %.2f after side 1\'s %.2f facing.' % (W, L, T, T1, rec['face1']),
        'Both sides: NOT in the L-bracket corner. A %g mm spacer bar (S) along each arm, under %.1f over the bed, the '
        'blank pushed hard against both: its corner at bed X%g Y%g.' % (
            rec['bed']['spacer'], rec['bed']['bar_h'], rec['bed']['corner'][0], rec['bed']['corner'][1]),
        'Side 1 (T20, T9, T3; %.1f min + 3 loads): nothing on the top. Tape on a sacrificial board; low clamps beside it, '
        'lower than %.1f above the bed within 6 mm.' % (rec['minutes_1'], T - rec['face1'] - 1.5),
        'Between: measure the thickness at side-1 X%.1f Y%.1f (side 2\'s touch-off), knife the facing fuzz off the four '
        'faced edges, turn like a page.' % (W - rec['touch2'][0], rec['touch2'][1]),
        'Side 2 (T20; %.1f min + 1 load, every bite under %.1f mm3 a turn): fresh tape, clamps on zone A only, below Z+9. '
        'Within 6 mm of the right face and both ends,' % (rec['minutes_2'], rec['cap']),
        '    lower than %.1f above the bed.' % (T1 - rec['z']['relief'] - 1.5),
        'Checked (pb_check.py): no rapid nearer the wood than %.1f / %.1f; worst bite %.2f / %.2f mm3 a turn; collet nut '
        '%.1f over the wood at the least; plate overcut %.3f, left %.3f.' % (
            s1['rapid_least_clearance'], s2['rapid_least_clearance'], s1['worst_bite'], s2['worst_bite'],
            min(s1['collet_nut_least'], s2['collet_nut_least']), chk['plate']['overcut_max'], chk['plate']['left_max']),
        'Blue: cut through. Purple: the plate outline. Orange: how far the facing or skim reaches. Red: XY0 and the '
        'Z0 touch-off. Green: side 2 clamp zone. Brown S: the spacer bars.',
    ]
    for t in lines:
        dr.text((20, y), t, font=f, fill='black')
        y += 26
    out = os.path.join(HERE, 'sheet.png')
    img.save(out)
    print('wrote', out)


if __name__ == '__main__':
    main()
