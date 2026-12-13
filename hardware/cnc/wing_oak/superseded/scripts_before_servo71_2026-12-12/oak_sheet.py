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
    pw = int(W * s) + 200
    img = Image.new('RGB', (max(2 * pw + 40, 1350), int(L * s) + 250), 'white')
    d = ImageDraw.Draw(img)
    clamp_h = T - ft - 0.5
    rec = os.path.join(HERE, 'nc', job, job + '.json')
    near = 12 if os.path.exists(rec) and json.load(open(rec)).get('top_reach_note') else 6   # the collet nut down to Z0

    def panel(ox, side):
        oy = 120
        mx = (lambda x: x) if side == 'top' else (lambda x: W - x)
        px = lambda x, y: (ox + mx(x) * s, oy + (L - y) * s)
        # where the clamps may sit: beside the blank, low (the facing runs past every edge)
        for (x0, x1) in ((-9.0, -1.0), (W + 1.0, W + 9.0)):
            a, b = sorted((px(x0, 0)[0], px(x1, 0)[0]))
            d.rectangle([a, oy + L * s * 0.15, b, oy + L * s * 0.85], fill=(205, 225, 255), outline=(60, 90, 160))
        d.rectangle([px(0, L) if side == 'top' else (ox, oy), (ox + W * s, oy + L * s)], fill=(222, 196, 160), outline=(80, 60, 40), width=2)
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
        d.text((ox - 60 + (0 if side == 'top' else 0), oy - 22), 'Y %g (back)' % L, fill='black', font=fs)
        ttl = ('1. TOP SIDE up: Z0 on the raw top, faced %.2f' % ft if side == 'top' else
               '2. TURNED LIKE A PAGE (right edge to the left): Z0 on the raw bottom, faced %.2f' % fb)
        d.text((ox - 40, 92), ttl, fill='black', font=fs)

    panel(100, 'top')
    panel(pw + 140, 'bottom')
    d.text((10, 8), '%s: blank %g x %g x %g (X across, Y long), %s, both wings: right in front' % (job, W, L, T, lay['what']), fill='black', font=f)
    d.text((10, 32), 'Darker = deeper. Blue strips: where clamps may sit - beside the blank, no higher than %.1f above the bed within %d mm of it '
           '(the facing runs %.1f past the sides and %.1f past the ends%s);' % (clamp_h, near, 3.7, 5.6,
                                                                          ', and the collet nut comes down to Z0 in the deep pocket' if near > 6 else ''),
           fill=(60, 60, 60), font=fs)
    d.text((10, 50), 'further out, below Z+9 (the collet nut). Nothing may sit on top of the blank: the facing covers all of it.',
           fill=(60, 60, 60), font=fs)
    d.text((10, 68), 'X-Fasten tape under the whole blank on a flat sacrificial board. No tabs: the outline file, run last, frees the parts onto the tape.',
           fill=(60, 60, 60), font=fs)
    d.text((10, int(L * s) + 200), 'THE BLANK MUST BE %g ACROSS X (to 0.1): the turn mirrors X about it. Any other size: rebuild with --stock first.' % W,
           fill=(170, 0, 0), font=fs)
    if any(o['kind'] == 'engrave' for o in ops):
        d.text((pw + 100, int(L * s) + 170), 'Blue shapes: the engraving (optional file), T2, its own pass before the outline.',
               fill=(0, 0, 150), font=fs)
    fn = os.path.join(HERE, '%s_sheet.png' % job)
    img.save(fn)
    print(fn)


if __name__ == '__main__':
    main(sys.argv[1])
