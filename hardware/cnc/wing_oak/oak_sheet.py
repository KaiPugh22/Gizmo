"""
A picture of one oak job's blank for placing the stock: the first side as it lies on the bed, then the blank turned
over like a page for the bottom side. Each shows the parts (darker = deeper), XY0, where the clamps may sit, and on
the bottom the engraving's shapes. README.md.

    ~/.local/share/crown-cad/bin/python -I oak_sheet.py <job>        # writes <job>_sheet.png beside this file
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main(job):
    os.environ['BLOCK1_LAYOUT'] = os.path.join(HERE, job, 'layout.json')
    sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', 'block1')))
    import nc_sim as N
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    N.LAY['parts_dir'] = os.path.join(HERE, job, 'real')
    top, bot = N.envelopes()
    lay = N.LAY
    W, L, T = N.W, N.L, N.T
    ft, fb = lay['face_top'], lay['face_bottom']
    ops = json.load(open(os.path.join(HERE, job, 'ops.json')))['ops']
    s = 6.0
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 16)
    fs = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 12)
    pw = int(W * s) + (260 if lay.get('free_blank') else 200)
    marks = any(o['kind'] == 'pilot' or o.get('cbore') for o in ops)                  # holes drawn (2026-12-13)
    img = Image.new('RGB', (max(2 * pw + 40, 1350), int(L * s) + 250 + (int(22 * s) if lay.get('free_blank') else 0) + (40 if marks else 0)),
                    'white')
    d = ImageDraw.Draw(img)
    clamp_h = T - ft - 0.5
    clamp_h2 = T - ft - fb - 0.5        # review 2026-12-13: the second side faces fb lower, so its clamps must be lower too
    rec = os.path.join(HERE, 'nc', job, job + '.json')
    near = 12 if os.path.exists(rec) and json.load(open(rec)).get('top_reach_note') else 6   # the collet nut down to Z0

    extra = int(22 * s) if lay.get('free_blank') else 0          # room behind the blank for the clamp zones there
    touch_top = json.load(open(rec)).get('touch_top') if os.path.exists(rec) else None   # review 2026-12-12

    def vtext(x, y, txt, fill):
        """Text turned to run up the page, its bottom-left at (x, y)."""
        w = int(d.textlength(txt, font=fs)) + 4
        im = Image.new('RGBA', (w, 16), (255, 255, 255, 0))
        ImageDraw.Draw(im).text((2, 1), txt, fill=fill, font=fs)
        im = im.rotate(90, expand=True)
        img.paste(im, (int(x), int(y - im.size[1])), im)

    def panel(ox, side):
        oy = 120 + extra
        mx = (lambda x: x) if side == 'top' else (lambda x: W - x)
        px = lambda x, y: (ox + mx(x) * s, oy + (L - y) * s)
        free = lay.get('free_blank')
        mp = (lambda X, Y: (ox + X * s, oy + (L - Y) * s))             # this side's own machine X Y, as it lies
        if not free:
            # where the clamps may sit: beside the blank, low (the facing runs past every edge)
            for (x0, x1) in ((-9.0, -1.0), (W + 1.0, W + 9.0)):
                a, b = sorted((px(x0, 0)[0], px(x1, 0)[0]))
                d.rectangle([a, oy + L * s * 0.15, b, oy + L * s * 0.85], fill=(205, 225, 255), outline=(60, 90, 160))
                vtext(a + 15, oy + L * s * 0.85 - 6, 'clamps lower than %.1f above the bed' % (clamp_h if side == 'top' else clamp_h2),
                      (30, 50, 160))
        d.rectangle([px(0, L) if side == 'top' else (ox, oy), (ox + W * s, oy + L * s)], fill=(222, 196, 160), outline=(80, 60, 40), width=2)
        if free and side == 'bottom':                                   # raw wood outside the faced area, never cut on this side
            bf = lay['bottom_facing']
            fx0 = bf['x0'] if bf['x0'] is not None else 0.0
            fy1 = bf['y1'] if bf['y1'] is not None else L
            d.rectangle([mp(0, L), mp(W, 0)], fill=(196, 170, 130))
            d.rectangle([mp(fx0, fy1), mp(W, 0)], fill=(236, 214, 180), outline=(150, 90, 30), width=2)
            d.text((mp(fx0, fy1)[0] + 4, mp(fx0, fy1)[1] + 4), 'faced 0.50 (round the parts)', fill=(120, 60, 0), font=fs)
            d.text((mp(fx0, fy1)[0] + 4, mp(fx0, fy1)[1] - 50), 'raw: never cut on this side', fill=(90, 60, 20), font=fs)
        if free:
            for z in lay['clamp_zones']:
                if z['side'] != side:
                    continue
                x0, x1, y0, y1 = z['rect']
                a, b = mp(x0, y1), mp(x1, y0)
                d.rectangle([a, b], outline=(40, 70, 190), width=3, fill=(205, 225, 255) if z['below_z'] > 0 else (225, 235, 255))
                lbl = 'zone %s: below Z%+.1f' % (z['id'], z['below_z'])
                if (x1 - x0) * s < d.textlength(lbl, font=fs) + 8:
                    vtext(a[0] + 2, b[1] - 4, lbl, (30, 50, 160))
                else:
                    d.text((a[0] + 3, a[1] + 2), lbl, fill=(30, 50, 160), font=fs)
            if side == 'top' and touch_top:                          # side 1's Z0, on the raw top between the parts
                tx, ty = mp(*touch_top)
                d.ellipse([tx - 7, ty - 7, tx + 7, ty + 7], outline=(210, 0, 0), width=3)
                d.text((tx + 10, ty - 8), 'Z0 touch-off X%.1f Y%.1f' % tuple(touch_top), fill=(210, 0, 0), font=fs)
            if side == 'bottom':
                tx, ty = mp(*lay['touch_bottom'])
                d.ellipse([tx - 7, ty - 7, tx + 7, ty + 7], outline=(210, 0, 0), width=3)
                d.text((tx + 10, ty - 8), 'Z0 touch-off X%.1f Y%.1f' % tuple(lay['touch_bottom']), fill=(210, 0, 0), font=fs)
        env = top if side == 'top' else -bot
        a = np.where(np.isfinite(env), (env - np.nanmin(env)) / max(1e-6, np.nanmax(env) - np.nanmin(env)), np.nan)
        rgb = np.where(np.isnan(a)[..., None], 0, np.stack([a * 90 + 110, a * 80 + 80, a * 60 + 50], -1)).astype(np.uint8)
        alpha = np.where(np.isnan(a), 0, 255).astype(np.uint8)
        arr = np.dstack([rgb, alpha]).transpose(1, 0, 2)[::-1]
        if side == 'bottom':
            arr = arr[:, ::-1]
        im = Image.fromarray(arr, 'RGBA').resize((int(W * s), int(L * s)))
        img.paste(im, (int(ox), oy), im)
        if side == 'bottom':
            for o in ops:
                if o['kind'] == 'engrave':
                    for P in o['polys']:
                        d.polygon([px(x, y) for x, y in P], outline=(0, 0, 170), fill=(70, 70, 200))
        if marks:                                                     # every hole, by the bit that cuts it (2026-12-13)
            for o in ops:
                if o['kind'] not in ('through', 'bore', 'pilot'):
                    continue
                cx, cy = px(o['x'], o['y'])
                if o['kind'] == 'pilot' and o['side'] == side:
                    rr, col = o['d'] / 2 * s + 2, (0, 140, 0)
                elif o['kind'] != 'pilot' and side == 'top':
                    rr, col = o['d'] / 2 * s, (20, 20, 20)
                elif o.get('cbore') and o['cbore']['side'] == side:
                    rr, col = o['cbore']['d'] / 2 * s, (150, 0, 150)
                else:
                    continue
                d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=col, width=2)
                if o.get('csk') and o['csk_side'] == side:
                    rc = o['csk'] / 2 * s - 3
                    d.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], outline=(200, 100, 0), width=1)
            if touch_top and not lay.get('free_blank'):              # side 2's spot: side 1's, turned (review 2026-12-13)
                tx, ty = px(*touch_top)
                d.ellipse([tx - 7, ty - 7, tx + 7, ty + 7], outline=(210, 0, 0), width=3)
                tl = 'Z0 touch-off X%.1f Y%.1f%s' % ((touch_top[0], touch_top[1], '') if side == 'top' else
                                                     (W - touch_top[0], touch_top[1], ', raw face'))
                d.rectangle([tx + 8, ty - 9, tx + 12 + d.textlength(tl, font=fs), ty + 8], fill='white')
                d.text((tx + 10, ty - 8), tl, fill=(210, 0, 0), font=fs)
        for n, r in lay['parts'].items():
            x0, y0, x1, y1 = r['box']
            cx, cy = px((x0 + x1) / 2, (y0 + y1) / 2)
            lbl = n.replace('wing_', '').replace('_', ' ')
            w = d.textlength(lbl, font=fs)
            d.rectangle([cx - w / 2 - 3, cy - 8 - 60, cx + w / 2 + 3, cy + 8 - 60], fill='white')
            d.text((cx - w / 2, cy - 7 - 60), lbl, fill=(0, 0, 120), font=fs)
        zx, zy = ox, oy + L * s
        d.ellipse([zx - 6, zy - 6, zx + 6, zy + 6], fill=(210, 0, 0))
        d.text((zx - 10, zy + 8), 'XY0 (front-left)', fill=(210, 0, 0), font=fs)
        d.text((ox + W * s / 2 - 20, oy + L * s + 26), 'X %g' % W, fill='black', font=fs)
        if extra:
            d.text((ox - 95, oy + 2), 'Y %g (back)' % L, fill='black', font=fs)
        else:                                                          # beside the back corner, clear of the title (review 2026-12-13)
            d.text((ox + W * s + 6, oy - 4), 'Y %g (back)' % L, fill='black', font=fs)
        ttl = ('1. TOP SIDE up: Z0 on the raw top%s, faced %.2f%s' % (' at the red spot' if ((lay.get('free_blank') or marks) and touch_top) else '',
                                                                      ft, ' all over' if lay.get('free_blank') else '') if side == 'top' else
               '2. TURNED LIKE A PAGE (right edge to the left): Z0 on the raw bottom%s, faced %.2f' % (
                   ' at the red spot' if (lay.get('free_blank') or (marks and touch_top)) else '', fb))
        d.text((ox - 40, 92), ttl, fill='black', font=fs)

    panel(100, 'top')
    panel(pw + 140, 'bottom')
    d.text((10, 8), '%s: blank %g x %g x %g (X across, Y long), %s, both wings: right in front' % (job, W, L, T, lay['what']), fill='black', font=f)
    if lay.get('free_blank'):
        d.text((10, 32), 'Darker = deeper. Blue boxes: CLAMP ZONES, each side in its own X Y. Side 1 is faced all over (after the turn the blank rests on it): '
               'clamps beside it, C and E lower than %.1f above the bed,' % clamp_h, fill=(60, 60, 60), font=fs)
        d.text((10, 50), 'D and F below Z+9. Side 2 is faced only round the parts: clamps ON its raw wood, A and B, below Z+9, 12 from the faced area. '
               'Keep the Z0 touch-off spot (red) clear.', fill=(60, 60, 60), font=fs)
    else:
        d.text((10, 32), 'Darker = deeper. Blue strips: where clamps may sit - beside the blank, within %d mm of it lower than %.1f above the bed for side 1 '
               'and %.1f for side 2 (simplest: %.1f for both; the facing runs %.1f past the sides and %.1f past the ends%s);'
               % (near, clamp_h, clamp_h2, clamp_h2, 3.7, 5.6, ', and the collet nut comes down to Z0 in the deep pocket' if near > 6 else ''),
               fill=(60, 60, 60), font=fs)
        d.text((10, 50), 'further out, below Z+9 (the collet nut). Nothing may sit on top of the blank: the facing covers all of it.',
               fill=(60, 60, 60), font=fs)
    d.text((10, 68), 'X-Fasten tape under the whole blank on a flat sacrificial board. No tabs: the outline file, run last, frees the parts onto the tape.',
           fill=(60, 60, 60), font=fs)
    if lay.get('free_blank'):
        d.text((10, int(L * s) + 200 + extra), 'THE BLANK MUST BE %g ACROSS X (to 0.1): the turn mirrors X about it. %g along Y to 1. %g to %g thick: '
               'run as built. Thicker: rebuild with --stock. Thinner: it cannot be made.' % (W, L, round(T - 0.2, 2), round(T + 0.2, 2)),
               fill=(170, 0, 0), font=fs)
    else:
        d.text((10, int(L * s) + 200 + extra), 'THE BLANK MUST BE %g ACROSS X (to 0.1): the turn mirrors X about it. Any other size: rebuild with --stock first.' % W,
               fill=(170, 0, 0), font=fs)
    if marks:
        d.text((10, int(L * s) + 224 + extra), 'Holes, every one cut by the programs: black = M3 3.4 bored by T20 from the top; green = M2 pilots '
               '1.6 bored by T4 5.0 deep; purple = 6.4 counterbores', fill=(60, 60, 60), font=fs)
        d.text((10, int(L * s) + 240 + extra), 'bored by T20 from the back; orange = countersinks by T3 (the arm screws on the front, the column '
               'screws at the counterbores\' floors).', fill=(60, 60, 60), font=fs)
    if any(o['kind'] == 'engrave' for o in ops):
        d.text((pw + 100, int(L * s) + 170 + extra), 'Blue shapes: the engraving (optional file), T2, its own pass before the outline.',
               fill=(0, 0, 150), font=fs)
    fn = os.path.join(HERE, '%s_sheet.png' % job)
    img.save(fn)
    print(fn)


if __name__ == '__main__':
    main(sys.argv[1])
