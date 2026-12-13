"""
The base plates as three-layer stacks of thin 6061 (README "Base plate stack"), pulled apart, both sides, into
docs/base-plate-stack.png.

    ~/.local/share/crown-cad/bin/python -I base_stack_picture.py
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tools'))
import wings as Wg  # noqa: E402
from build123d import Location  # noqa: E402
from mesh import triangles  # noqa: E402
from render import render, cam, label  # noqa: E402

COL = {'top3': (0.84, 0.86, 0.90), 'mid2': (0.70, 0.73, 0.78), 'bot2': (0.58, 0.61, 0.66)}


def main():
    ims = []
    for left in (False, True):
        lay = Wg.base_plate_layers(left)
        parts, z = [], 0.0
        for name in ('bot2', 'mid2', 'top3'):
            parts.append((triangles(lay[name].moved(Location((0, 0, z))), 0.05)[0], COL[name]))
            z += lay[name].bounding_box().size.Z + 9.0
        bb = lay['top3'].bounding_box()
        c = ((bb.min.X + bb.max.X) / 2, (bb.min.Y + bb.max.Y) / 2, z / 2 - 4)
        im = render(parts, cam((-0.55, -0.75, -0.55), (0, 0, 1)), size=(1000, 800), scale=8.5, centre=c, min_px=0.01)
        label(im, '%s base plate: 3.0 top (pocket, counterbores), 2.0 middle, 2.0 bottom, pulled apart 9'
              % ('left' if left else 'right'))
        ims.append(im)
    w, h = ims[0].size
    sheet = Image.new('RGB', (2 * w, h), (255, 255, 255))
    for i, im in enumerate(ims):
        sheet.paste(im, (i * w, 0))
    fn = os.path.join(HERE, 'docs', 'base-plate-stack.png')
    sheet.save(fn)
    print(fn)


if __name__ == '__main__':
    main()
