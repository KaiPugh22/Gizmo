"""
A picture of one oak job's blank as it lies on the bed for its first side: the parts, XY0, the long side along Y and
the size, for placing the stock. README.md.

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
    W, L, T = N.W, N.L, N.T
    s = 6.0
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15)
    fs = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 12)
    img = Image.new('RGB', (max(int(W * s) + 120, 640), int(L * s) + 130), 'white')
    d = ImageDraw.Draw(img)
    ox, oy = 60, 80
    px = lambda x, y: (ox + x * s, oy + (L - y) * s)
    d.rectangle([px(0, L), px(W, 0)], fill=(222, 196, 160), outline=(80, 60, 40), width=2)
    a = np.where(np.isfinite(top), (top - np.nanmin(top)) / max(1e-6, np.nanmax(top) - np.nanmin(top)), np.nan)
    rgb = np.where(np.isnan(a)[..., None], 0, np.stack([a * 90 + 110, a * 80 + 80, a * 60 + 50], -1)).astype(np.uint8)
    alpha = np.where(np.isnan(a), 0, 255).astype(np.uint8)
    im = Image.fromarray(np.dstack([rgb, alpha]).transpose(1, 0, 2)[::-1], 'RGBA').resize((int(W * s), int(L * s)))
    img.paste(im, (ox, oy), im)
    for n, r in N.LAY['parts'].items():
        x0, y0, x1, y1 = r['box']
        cx, cy = px((x0 + x1) / 2, (y0 + y1) / 2)
        lbl = n.replace('wing_', '').replace('_', ' ')
        w = d.textlength(lbl, font=fs)
        d.rectangle([cx - w / 2 - 3, cy - 8, cx + w / 2 + 3, cy + 8], fill='white')
        d.text((cx - w / 2, cy - 7), lbl, fill=(0, 0, 120), font=fs)
    x0, y0 = px(0, 0)
    d.ellipse([x0 - 5, y0 - 5, x0 + 5, y0 + 5], fill=(210, 0, 0))
    d.text((x0 - 30, y0 + 6), 'XY0', fill=(210, 0, 0), font=fs)
    d.text((10, 8), '%s: blank %g x %g x %g, LONG SIDE ALONG Y' % (job, W, L, T), fill='black', font=f)
    d.text((10, 30), 'First side up, darker = deeper. X across the page, Y up it.', fill=(60, 60, 60), font=fs)
    d.text((10, 48), 'Then turned over like a page for the bottom side (right edge to the left).' if N.LAY['sides'] == 2
           else 'One setup, cut right through onto the tape.', fill=(60, 60, 60), font=fs)
    d.text((ox + W * s / 2 - 20, oy + L * s + 8), 'X %g' % W, fill='black', font=fs)
    d.text((10, oy + L * s / 2), 'Y %g' % L, fill='black', font=fs)
    fn = os.path.join(HERE, '%s_sheet.png' % job)
    img.save(fn)
    print(fn)


if __name__ == '__main__':
    main(sys.argv[1])
