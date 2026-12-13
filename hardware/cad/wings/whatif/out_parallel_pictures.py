"""
Kai, 2026-12-11, asked which way "face out" should go: "parallel to eye". The right wing out at the side with its fan
spread in the eye's plane (turntable -7.5, the across-the-eye pose turned half a turn) beside the only pose at the side
where the fan spreads clear today (folded, turntable 15, 22.5 short of parallel). Front views, into docs/out-parallel.png.
README "Spinning the other way".

    ~/.local/share/crown-cad/bin/python -I whatif/out_parallel_pictures.py
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'whatif'))
import wings as Wg  # noqa: E402
import wings_render as R  # noqa: E402
from reverse_pictures import crown_at  # noqa: E402
from mesh import triangles  # noqa: E402
from render import render, cam, label  # noqa: E402

POSES = [(15.0, 'folded, fan spread: 22.5 short of parallel, works today'),
         (-7.5, 'parallel to the eye: needs the redesign')]


def main():
    A = Wg.Parts()
    sc = R.master_scene()
    ims = []
    for beta, title in POSES:
        parts = R.master_parts(sc) + [(triangles(v, 0.08)[0], R.colour(k)) for k, v in crown_at(A, beta, 0.0).items()]
        parts.append((R.head_tris(), (0.86, 0.80, 0.74)))
        for view, v, up, c, k in (('front', (0, -1, 0), (0, 0, 1), (55, 130, -20), 3.2),
                                  ('top', (0, 0, -1), (0, 1, 0), (70, 110, -20), 3.6)):
            im = render(parts, cam(v, up), size=(1000, 760), scale=k, centre=c, min_px=0.01)
            label(im, '%s - %s' % (title, view))
            ims.append(im)
    w, h = ims[0].size
    sheet = Image.new('RGB', (2 * w, 2 * h), (255, 255, 255))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i // 2) * w, (i % 2) * h))
    fn = os.path.join(HERE, 'docs', 'out-parallel.png')
    sheet.save(fn)
    print(fn)


if __name__ == '__main__':
    main()
