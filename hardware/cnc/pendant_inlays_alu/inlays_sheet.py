"""
The setup sheet for the pendant inlays (design D) on the 100 x 100 x 2 aluminium blank: the blank as it lies on the
bed (front of the machine at the bottom), the simulated cut (darker = deeper, blue = through to the tape), both inlays
and their holes, where clamps may go, XY0, the Z0 touch-off, the tools in order with their times, and close-ups of
the two engraved faces. Reads nc/build.json, nc/check.json and nc/sim.npz (inlays_check.py writes the last two).

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/pendant_inlays_alu/inlays_sheet.py     writes sheet.png
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
NC = os.path.join(HERE, 'nc')
S = 7.0                     # px a mm on the blank
Z = 16.0                    # px a mm on the close-ups
M = 60


def font(sz):
    for f in ('/System/Library/Fonts/Helvetica.ttc', '/System/Library/Fonts/Supplemental/Arial.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


def shade(top, thru, deep=0.6):
    d = np.clip(-top, 0, None)
    g = np.clip(1 - d / deep, 0, 1)
    rgb = np.stack([150 * g + 70, 155 * g + 72, 165 * g + 75], -1)
    rgb[thru] = (120, 175, 230)
    return rgb.astype(np.uint8)


def main():
    rec = json.load(open(os.path.join(NC, 'build.json')))
    chk = json.load(open(os.path.join(NC, 'check.json')))
    d = np.load(os.path.join(NC, 'sim.npz'))
    top, bot, xs, ys, g = d['top'], d['bot'], d['xs'], d['ys'], float(d['g'])
    thru = top <= bot + 1e-6
    W, L = rec['blank']
    T = rec['sheet']
    f, fb, fs, ft = font(15), font(19), font(12), font(24)
    pw, ph = int(W * S) + 2 * M, int(L * S) + 2 * M
    img = Image.new('RGB', (pw + 980, 1600), 'white')
    dr = ImageDraw.Draw(img)
    oy = 50

    def P(x, y):
        return M + x * S, oy + M + (L - y) * S

    # the blank: untouched metal, then the simulated corner pasted over it
    dr.rectangle([P(0, L), P(W, 0)], fill=(220, 227, 240), outline='black', width=2)
    inb = (xs >= 0) & (xs <= W)
    jnb = (ys >= 0) & (ys <= L)
    sub = shade(top[np.ix_(jnb, inb)], thru[np.ix_(jnb, inb)])
    im = Image.fromarray(sub[::-1])
    x0, y1 = xs[inb][0] - g / 2, ys[jnb][-1] + g / 2
    w_, h_ = inb.sum() * g, jnb.sum() * g
    im = im.resize((int(round(w_ * S)), int(round(h_ * S))), Image.LANCZOS)
    img.paste(im, (int(round(P(x0, y1)[0])), int(round(P(x0, y1)[1]))))
    dr.rectangle([P(0, L), P(W, 0)], outline='black', width=2)
    # the clamp zone, solid orange; the parts' box outlined in grey (review 2026-12-13: a faint tint inside strong
    # orange lines round the parts read as "clamp in the box")
    cx_, cy_ = rec['clamp']
    CLAMP = (245, 150, 40)
    dr.polygon([P(cx_, 0), P(W, 0), P(W, L), P(0, L), P(0, cy_), P(cx_, cy_)], fill=CLAMP, outline='black')
    dr.rectangle([P(0, cy_), P(cx_, 0)], outline=(110, 110, 110), width=3)
    dr.text(P(cx_ + 4, 86), 'CLAMPS ONLY ON', fill='black', font=fb)
    dr.text(P(cx_ + 4, 82.5), 'THE SOLID ORANGE', fill='black', font=fb)
    dr.text(P(cx_ + 4, 77.5), 'X %.1f or more, or Y %.1f or more,' % (cx_, cy_), fill='black', font=f)
    dr.text(P(cx_ + 4, 74), 'no taller than %.0f over the sheet' % rec['limits']['clamp_max'], fill='black', font=f)
    dr.text((P(1, cy_)[0], P(1, cy_)[1] - 22), 'NO CLAMP inside the grey box: the parts', fill=(70, 70, 70), font=f)
    # the parts
    for q in rec['parts']:
        x0_, y0_ = q['x0'], q['y0']
        dr.rounded_rectangle([P(x0_, y0_ + q['h']), P(x0_ + q['w'], y0_)], radius=q['r'] * S, outline=(200, 30, 30),
                             width=1)
        lab = 'TOP inlay, mark T' if q['name'] == 'top' else 'BOTTOM inlay, mark B'
        dr.text((P(x0_, y0_ + q['h'])[0], P(x0_, y0_ + q['h'])[1] - 18), '%s, %.3f x %.3f' % (lab, q['w'], q['h']),
                fill=(160, 20, 20), font=f)
        for hx, hy, hr in q['holes']:
            r = (rec['orbit'] + rec['r1'])
            dr.ellipse([P(hx - r, hy + r), P(hx + r, hy - r)], outline=(30, 80, 160), width=1)
    # XY0, Z0, neck, front
    ox, oyy = P(0, 0)
    dr.ellipse([ox - 7, oyy - 7, ox + 7, oyy + 7], fill='black')
    dr.line([ox, oyy, ox + 60, oyy], fill='black', width=3)
    dr.line([ox, oyy, ox, oyy - 60], fill='black', width=3)
    dr.text((ox + 62, oyy - 9), 'X', fill='black', font=fb)
    dr.text((ox - 6, oyy - 84), 'Y', fill='black', font=fb)
    dr.text((ox - 40, oyy + 14), 'XY0: the front-left corner of the blank', fill='black', font=f)
    tx, ty = rec['touch']
    px_, py_ = P(tx, ty)
    dr.ellipse([px_ - 8, py_ - 8, px_ + 8, py_ + 8], outline=(0, 140, 0), width=3)
    dr.line([px_ - 13, py_, px_ + 13, py_], fill=(0, 140, 0), width=2)
    dr.line([px_, py_ - 13, px_, py_ + 13], fill=(0, 140, 0), width=2)
    dr.text((P(52, ty)[0], py_ - 8), '<- Z0: touch off the sheet top at X%g Y%g' % (tx, ty), fill=(0, 110, 0), font=f)
    nx_, ny_ = P(25, 70)
    dr.line([nx_, ny_ + 40, nx_, ny_ - 30], fill=(60, 60, 60), width=3)
    dr.polygon([(nx_ - 8, ny_ - 22), (nx_ + 8, ny_ - 22), (nx_, ny_ - 38)], fill=(60, 60, 60))
    dr.text((nx_ - 70, ny_ - 62), 'the NECK end of both inlays: +Y', fill=(60, 60, 60), font=f)
    dr.text((P(W, 0)[0] - 200, oy + M + L * S + 14), 'FRONT OF THE MACHINE', fill=(90, 90, 90), font=f)
    dr.text((M, 12), 'Pendant inlays, design D, pierced moons and sun: %.2f 6061 blank %g x %g, one setup, one program'
            % (T, W, L), fill='black', font=ft)

    # the right: close-ups, then the order and the numbers
    rx = pw + 10
    yy = 60
    for name in ('top', 'bottom'):
        q = [p for p in rec['parts'] if p['name'] == name][0]
        ib = (xs >= q['x0'] - 1) & (xs <= q['x0'] + q['w'] + 1)
        jb = (ys >= q['y0'] - 1) & (ys <= q['y0'] + q['h'] + 1)
        sub = shade(top[np.ix_(jb, ib)], thru[np.ix_(jb, ib)], deep=0.55)
        im = Image.fromarray(sub[::-1]).resize((int(ib.sum() * g * Z), int(jb.sum() * g * Z)), Image.LANCZOS)
        e = chk['engraving'][name]
        dr.text((rx, yy), '%s inlay as simulated, %g px/mm: after %.2f sanded off, within %.3f of design D as the V '
                'cuts it, shallowest %.2f' % (name.upper(), Z, e['sanded_off_after_glue'], e['max_abs_diff'],
                                              e['least_after_sanding']), fill='black', font=f)
        img.paste(im, (rx, yy + 22))
        yy += im.height + 44
    secs = rec['sections']
    lines = ['TOOLS AND ORDER, about %.0f min with the 2 tool loads (the Carvera figure runs longer):' % rec['minutes']]
    tool = None
    for k, s in enumerate(secs):
        if s['tool'] != tool:
            tool = s['tool']
            lines.append('  T%d  %s' % (tool, 'the 30 deg V-bit, 0.3 tip, 20 out' if tool == 2 else
                                         'the 3.175 single-flute O-flute, 20 out'))
        lines.append('     %d. %s, %.1f min%s' % (k + 1, s['name'].split(' - ')[0], s['minutes'],
                                                 '' if k == 0 else ', restart file from_section%d' % (k + 1)))
    z = rec['z']
    pr = rec['proud']
    lines += ['',
              'MEASURE FIRST: the sheet (built %.2f); each oak panel W x H and DEPTH at the middle (built %.2f / %.2f).' % (
                  T, rec['panel_depth']['bottom'], rec['panel_depth']['top']),
              '  Sanded off the face after glue = sheet - depth + %.2f: built %.2f / %.2f, engraving cut that much deeper.' % (
                  rec['glue'], rec['sanded']['bottom'], rec['sanded']['top']),
              'HOLD: X-Fasten tape under the whole blank on a flat board 3 mm or more.',
              'Z0: touch off with paper at the green mark, jog down the paper (about %.1f), set Z0. XY0 front-left.' % (
                  rec['paper']),
              'Depths: engraving to Z-%.2f, holes and outlines to Z%g (%.2f into the tape).' % (
                  0.50 + max(pr.values()), z['out'], -z['out'] - T),
              'Holes %.2f, one helix at r %.4f. Outlines roughed %s, freed %s.' % (
                  2 * (rec['orbit'] + rec['r1']), rec['orbit'], ' '.join('%g' % v for v in z['rough']),
                  ' '.join('%g' % v for v in z['free'])),
              'AT T1: blow chips off, every moon and ray cut, press the tape at the corners.',
              'BEFORE PEELING: press each inlay down. Hole on inside jaws: the cutter is the hole less %.3f.' % (
                  2 * rec['orbit']),
              '  Each inlay at mid-thickness to 0.02. Big AND the hole small by as much: --fin-offset, then',
              '  %s on the SAME zero, touch nothing.' % rec['recover']['file'],
              'AFTER: deburr the BACK edges flat, mark T or B and an arrow to the neck, dry fit.',
              '',
              'CHECKS (check.json): %s' % ('ALL PASS' if chk['ok'] else 'FAILED, %d problems' % len(chk['problems'])),
              '  outlines to size: the through wall within %.4f of the outline%s, both freed, nothing loose' % (
                  max(max(abs(chk['outlines'][n]['wall_off_outline_min']), abs(chk['outlines'][n]['wall_off_outline_max']))
                      for n in ('top', 'bottom')),
                  '' if not rec.get('fin_offset') else ' less the fin-offset %.3f' % rec['fin_offset']),
              '  zero off 0.5 in X, Y, Z low and high, sheet 0.05 thick or thin: no rapid into metal, freed, holes through',
              '  heaviest bite: T1 %.4f mm3 a turn, T2 %.4f; collet nut %.1f over the sheet at the deepest' % (
                  chk['loads']['T1']['worst'][0]['mm3_a_turn'], chk['loads']['T2']['worst'][0]['mm3_a_turn'],
                  chk['reach']['collet_nut_lowest_over_sheet'])]
    for t in lines:
        dr.text((rx, yy), t, fill='black' if not t.startswith('  ') else (40, 40, 40), font=f if t else fs)
        yy += 21
    img = img.crop((0, 0, img.width, max(yy + 20, ph + 60)))
    # the clamp zone must read as solid orange, and the parts' box must not
    px = img.getpixel(tuple(int(v) for v in P(cx_ + 25, cy_ + 25)))
    pb = img.getpixel(tuple(int(v) for v in P(cx_ - 1.5, cy_ - 1.5)))
    if px[:3] != CLAMP or pb[:3] == CLAMP:
        sys.exit('sheet.png: the clamp zone is not solid orange (%s) or the parts box is (%s)' % (px, pb))
    img.save(os.path.join(HERE, 'sheet.png'))
    print('sheet.png', img.size)


if __name__ == '__main__':
    main()
