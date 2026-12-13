"""
Pictures of the wing out at the side, parallel to the eye (Kai, 2026-12-11: "parallel to eye", "Redesign for parallel"):
both wings at BETA_OUT with the fan folded and spread, front and top, into docs/wings-out-parallel.png. README
"Spinning the other way".

    ~/.local/share/crown-cad/bin/python -I wings_out_render.py
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tools'))
import wings as Wg  # noqa: E402
import wings_render as R  # noqa: E402
from mesh import triangles  # noqa: E402
from render import render, cam, label  # noqa: E402


def main():
    A = Wg.Parts()
    L = Wg.LeftParts(A)
    sc = R.master_scene()
    ims = []
    for s, tag in ((Wg.TRAVEL, 'fan folded'), (0.0, 'fan spread')):
        tr = R.master_parts(sc) + [(triangles(v, 0.08)[0], R.colour(k)) for k, v in A.crown_at(Wg.BETA_OUT, s).items()] + \
            [(triangles(v, 0.08)[0], R.colour(k)) for k, v in L.crown_at(Wg.BETA_OUT, s).items()]
        tr.append((R.head_tris(), (0.86, 0.80, 0.74)))
        for view, v, up, c, k in (('front', (0, -1, 0), (0, 0, 1), (0, 130, -20), 2.4),
                                  ('top', (0, 0, -1), (0, 1, 0), (0, 115, 0), 2.3)):
            im = render(tr, cam(v, up), size=(1100, 800), scale=k, centre=c, min_px=0.01)
            label(im, 'both wings out at the side, parallel to the eye (turntable %.1f), %s - %s' % (Wg.BETA_OUT, tag, view))
            ims.append(im)
    w, h = ims[0].size
    sheet = Image.new('RGB', (2 * w, 2 * h), (255, 255, 255))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i // 2) * w, (i % 2) * h))
    fn = os.path.join(HERE, 'docs', 'wings-out-parallel.png')
    sheet.save(fn)
    print(fn)


if __name__ == '__main__':
    main()
