"""
One picture of every thin blade footprint (blades_nc.py --thin): each rectangle to scale with its size, XY0,
where the part sits in it and which file cuts it, so Kai can place them by hand on a big plate (2026-12-09).

    ~/.local/share/crown-cad/bin/python -I footprints.py        # writes footprints.png

The geometry is recomputed with the same settings as the builds, and every rectangle is checked against the size in its
check_thin_*.json, so the picture can't drift from the programs.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blades_nc as B        # noqa: E402
import cams_nc as C          # noqa: E402

BLADES = ('right leading', 'left leading', 'right middle', 'left middle')
CAMS = ()                          # Kai, 2026-12-09: blades only ("don't do the cam parts in the same way"); cam_geom kept


def blade_geom(name, along_y=False):
    B.set_thickness(2.0)
    B.TILT, B.CLAMP, B.CLAMP_BAND, B.CLAMP_CLEAR, B.EDGE_X, B.ALONG_Y, B.ALIGN = 'auto', 'x', 0.0, 0.5, 0.5, False, 'centre'
    bl = [b for b in B.blade_defs() if b['name'] == name]
    layout, ext, _ = B.nest(bl)
    sheet = B.sheet_for(ext)
    b = B.place(bl, layout, ext, sheet)[0]
    tag = 'thin_' + name.replace(' ', '_')
    if along_y:                                      # as blades_nc --along-y: built along X, then turned 90 deg
        b = B.turn90([b], sheet[1])[0]
        sheet, tag = (sheet[1], sheet[0]), tag + '_Ylong'
    chk = json.load(open(os.path.join(HERE, 'check_%s.json' % tag)))
    assert list(chk['sheet_mm'][:2]) == list(sheet), (name, chk['sheet_mm'], sheet)
    assert not chk['problems'], chk['problems']
    holes = [(b['bore_s'], B.W.BEARING_BORE), (b['peg_s'], B.W.FOLLOWER_TAP)]
    pv = b['bore_s']
    return dict(title='%s blade' % name, sheet=sheet, outline=b['outline_pts'], holes=holes, slots=[],
                strokes=b['strokes_s'], file=os.path.basename(chk['programs']['ALL']), time=chk['time']['ALL'],
                note='pivot X%.0f Y%.0f, %s end; tilted %.1f deg' % (
                    pv[0], pv[1], ('front' if pv[1] < sheet[1] / 2 else 'back') if along_y else
                    ('left' if pv[0] < sheet[0] / 2 else 'right'), b['tilt']))


def cam_geom(name):
    B.set_thickness(2.0)
    C.TILT, C.CLAMP, C.CLAMP_BAND, C.CLAMP_CLEAR, C.EDGE_X, C.ALIGN = 'auto', 'x', 0.0, 0.5, 0.5, 'centre'
    pl = C.plate_defs((name,))
    sheet = C.sheet_for(pl)
    p = C.place(pl, sheet)[0][0]
    tag = 'thin_cam_' + name.replace(' ', '_')
    chk = json.load(open(os.path.join(HERE, 'check_%s.json' % tag)))
    assert list(chk['stock_mm'][:2]) == list(sheet), (name, chk['stock_mm'], sheet)
    assert not chk['problems'], chk['problems']
    holes = [(c, d) for c, d in [(pp, 2.5) for pp in p['pilots']] + p['bores']]
    slots = [gd['pts'] for gd in p['guides']] + [p['cam']['pts']]
    kind = '2.5 tap pilots, T2 marked' if p['pilots'] else '3.4 bolt holes'
    return dict(title='%s cam plate' % name, sheet=sheet, outline=p['outline_pts'], holes=holes, slots=slots,
                strokes=[], file=os.path.basename(chk['programs']['ALL']), time=chk['time']['ALL'],
                note='centre X%.1f Y%.1f; %s' % (p['centre'][0], p['centre'][1], kind))


def draw(cards_l, cards_r, fn, row=False):
    from PIL import Image, ImageDraw, ImageFont
    s = 5.0
    font = lambda n: ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', n)
    fb = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15, index=1)
    f13, f12, f11 = font(13), font(12), font(11)
    TOP, LM, DIMS, TITLE = 92, 50, 34, 56

    def card_size(c):
        return max(int(c['sheet'][0] * s) + LM + 30, 375 if row else 410), TITLE + int(c['sheet'][1] * s) + DIMS + 18
    wl = max(card_size(c)[0] for c in cards_l)
    wr = max((card_size(c)[0] for c in cards_r), default=0)
    hl = sum(card_size(c)[1] for c in cards_l)
    if row:                                          # tall strips side by side
        wl, hl = sum(card_size(c)[0] for c in cards_l), max(card_size(c)[1] for c in cards_l)
    hr = sum(max(card_size(a)[1], card_size(b)[1]) for a, b in zip(cards_r[::2], cards_r[1::2]))
    img = Image.new('RGB', (max(20 + wl + 2 * wr + 20, 860), TOP + max(hl, hr) + 10), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.text((20, 12), 'Wing blades: thin footprints, 2.0 6061, one program each (ALL_IN_ONE)', fill=(0, 0, 0), font=fb)
    d.text((20, 36), 'Each rectangle is the program\'s whole footprint, long side along %s. XY0 = its front-left corner '
           '(red dot), Z0 = the top of the plate. Tape only.' % ('Y' if row else 'X'), fill=(40, 40, 40), font=f13)
    d.text((20, 56), 'Every cut stays 0.5 inside its rectangle, so rectangles laid edge to edge leave 1.0 between cuts. '
           'Clamp the big plate outside every rectangle.', fill=(40, 40, 40), font=f13)

    def card(c, x0, y0):
        SX, SY = c['sheet']
        ox, oy = x0 + LM, y0 + TITLE
        px = lambda x, y: (ox + x * s, oy + (SY - y) * s)
        d.text((x0 + 4, y0 + 2), '%s   %g x %g' % (c['title'], SX, SY), fill=(0, 0, 110), font=fb)
        d.text((x0 + 4, y0 + 21), c['file'], fill=(70, 70, 70), font=f11)
        d.text((x0 + 4, y0 + 36), '%s  -  %s' % (c['time'], c['note']), fill=(70, 70, 70), font=f11)
        d.rectangle([px(0, SY), px(SX, 0)], fill=(234, 235, 238), outline=(40, 40, 40), width=2)
        d.polygon([px(*q) for q in c['outline'][::4]], fill=(178, 184, 196), outline=(50, 50, 50))
        for st in c['strokes']:
            d.line([px(*q[:2]) for q in st], fill=(60, 60, 70), width=1)
        for poly in c['slots']:
            d.polygon([px(*q) for q in poly[::3]], fill=(255, 255, 255), outline=(0, 0, 0))
        for (x, y), dia in c['holes']:
            r = dia / 2
            d.ellipse([px(x - r, y + r), px(x + r, y - r)], fill=(255, 255, 255), outline=(0, 0, 0))
        # XY0
        cx, cy = px(0, 0)
        d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(210, 0, 0))
        d.text((cx - 26, cy + 4), 'XY0', fill=(210, 0, 0), font=f12)
        # X dimension under, Y dimension left
        yb = oy + SY * s + 16
        d.line([px(0, 0)[0], yb, px(SX, 0)[0], yb], fill=(0, 0, 0), width=1)
        for xe, sg in ((px(0, 0)[0], 1), (px(SX, 0)[0], -1)):
            d.polygon([(xe, yb), (xe + 7 * sg, yb - 4), (xe + 7 * sg, yb + 4)], fill=(0, 0, 0))
            d.line([xe, yb - 8, xe, yb + 4], fill=(0, 0, 0))
        t = 'X %g' % SX
        tw = d.textlength(t, font=f13)
        mx = (px(0, 0)[0] + px(SX, 0)[0]) / 2
        d.rectangle([mx - tw / 2 - 3, yb - 8, mx + tw / 2 + 3, yb + 8], fill=(255, 255, 255))
        d.text((mx - tw / 2, yb - 8), t, fill=(0, 0, 0), font=f13)
        xl = ox - 16
        d.line([xl, px(0, SY)[1], xl, px(0, 0)[1]], fill=(0, 0, 0), width=1)
        for ye, sg in ((px(0, SY)[1], 1), (px(0, 0)[1], -1)):
            d.polygon([(xl, ye), (xl - 4, ye + 7 * sg), (xl + 4, ye + 7 * sg)], fill=(0, 0, 0))
            d.line([xl - 4, ye, xl + 8, ye], fill=(0, 0, 0))
        t = 'Y %g' % SY
        tw = d.textlength(t, font=f13)
        my = (px(0, SY)[1] + px(0, 0)[1]) / 2
        d.rectangle([xl - tw - 6, my - 8, xl - 2, my + 8], fill=(255, 255, 255))
        d.text((xl - tw - 4, my - 8), t, fill=(0, 0, 0), font=f13)

    y, x = TOP, 20
    for c in cards_l:
        card(c, x, y)
        if row:
            x += card_size(c)[0]
        else:
            y += card_size(c)[1]
    y = TOP
    for a, b in zip(cards_r[::2], cards_r[1::2]):
        card(a, 20 + wl, y)
        card(b, 20 + wl + wr, y)
        y += max(card_size(a)[1], card_size(b)[1])
    img.save(fn)
    return fn


def main():
    along_y = '--along-y' in sys.argv                # the _Ylong builds: footprints_Ylong.png
    cards_l = [blade_geom(n, along_y) for n in BLADES]
    cards_r = [cam_geom(n) for n in CAMS]
    fn = draw(cards_l, cards_r, os.path.join(HERE, 'footprints%s.png' % ('_Ylong' if along_y else '')), row=along_y)
    for c in cards_l + cards_r:
        print('%-26s %g x %g  %s  %s' % (c['title'], c['sheet'][0], c['sheet'][1], c['note'], c['file']))
    print(fn)


if __name__ == '__main__':
    main()
