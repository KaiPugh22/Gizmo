"""
Pictures for "spin the other way so they can face out from the head" (Kai, 2026-12-11): the right wing at turntable
angles outside today's 15..172.5, top and three-quarter views, into docs/reverse-swing.png. README "Spinning the other
way"; the numbers are whatif/reverse_swing.json.

    ~/.local/share/crown-cad/bin/python -I whatif/reverse_pictures.py
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import wings as Wg  # noqa: E402
import wings_render as R  # noqa: E402
from mesh import triangles  # noqa: E402
from render import render, cam, label  # noqa: E402

POSES = [(15.0, 'folded today (turntable 15)', R.Wg.TRAVEL if False else 12.0),
         (5.0, '10 past folded: the block meets the 24T', 12.0),
         (-45.0, '60 past folded, fan spread: through its mount', 0.0),
         (82.5, '67.5 of the way in, fan spread: cap faces straight out', 0.0)]


def crown_at(A, beta, s):
    Ms, Mb = Wg.swing_mat(beta), Wg.T_base()
    out = {k: v.moved(Wg.loc(Ms)) for k, v in A.swinging(s).items()}
    out.update({k: v.moved(Wg.loc(Mb)) for k, v in A.base(beta).items()})
    return out


def main():
    A = Wg.Parts()
    sc = R.master_scene()
    head = (R.head_tris(), (0.86, 0.80, 0.74))
    tiles = []
    for beta, title, s in POSES:
        parts = R.master_parts(sc) + [(triangles(v, 0.08)[0], R.colour(k)) for k, v in crown_at(A, beta, s).items()]
        parts.append(head)
        row = []
        for view, v, up, c, k in (('top', (0, 0, -1), (0, 1, 0), (60, 110, 0), 2.6),
                                  ('three-quarter', (-0.55, -0.75, -0.3), (0, 0, 1), (50, 115, -5), 2.9)):
            img = render(parts, cam(v, up), size=(900, 700), scale=k, centre=c, min_px=0.01)
            label(img, '%s - %s' % (title, view))
            row.append(img)
        tiles.append(row)
    w, h = tiles[0][0].size
    sheet = Image.new('RGB', (2 * w, len(tiles) * h), (255, 255, 255))
    for i, row in enumerate(tiles):
        for j, im in enumerate(row):
            sheet.paste(im, (j * w, i * h))
    fn = os.path.join(HERE, 'docs', 'reverse-swing.png')
    sheet.save(fn)
    print(fn)


if __name__ == '__main__':
    main()
