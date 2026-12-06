"""Top view of the sliced plate as it will sit on the bed, shaded by height, with each piece named.

    ~/.local/share/crown-cad/bin/python -I hardware/print/test_plate/preview.py

Reads where the slicer put each object from print/test_plate_v2_pla_a1.3mf and draws the STLs there.
"""
import os
import re
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'master', 'tools'))
from crest_geom import zbuffer   # noqa: E402

PLATE = os.path.join(HERE, 'print', 'test_plate_v2_pla_a1.3mf')
OUT = os.path.join(HERE, 'print', 'test_plate_v2_preview.png')
SOURCES = {n: os.path.join(HERE, 'stl', n) for n in ('stone_plaque.stl', 'star_ring_107.stl', 'star_ring_113.stl',
                                                     'carriage_yellow_v2.stl')}
SOURCES.update({n: os.path.join(HERE, '..', 'ear_cap', 'stl', n) for n in ('ear_cap_left.stl', 'ear_cap_right.stl')})
LABEL = {'stone_plaque.stl': 'star 1.10 + moons', 'star_ring_107.stl': 'star 1.07 (1 notch)',
         'star_ring_113.stl': 'star 1.13 (3 notches)', 'carriage_yellow_v2.stl': 'yellow, narrower',
         'ear_cap_left.stl': 'ear cap L', 'ear_cap_right.stl': 'ear cap R'}
RES, SCALE = 0.2, 4


def load(p):
    b = open(p, 'rb').read()
    n = int.from_bytes(b[80:84], 'little')
    dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    return np.frombuffer(b, dt, count=n, offset=84)['v'].astype(float).reshape(-1, 3)


def placements():
    z = zipfile.ZipFile(PLATE)
    model = z.read('3D/3dmodel.model').decode()
    cfg = z.read('Metadata/model_settings.config').decode()
    names = dict(re.findall(r'<object id="(\d+)">\s*<metadata key="name" value="([^"]+)"', cfg))
    out = []
    for oid, t in re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', model):
        m = np.array(t.split(), float)
        out.append((names[oid], m[:9].reshape(3, 3), m[9:12]))
    return out


def main():
    world = []
    for name, M, t in placements():
        v = load(SOURCES[name]) @ M + t          # 3MF: a row vector times the matrix, then the shift
        world.append((name, v))
    allv = np.vstack([v for _, v in world])
    x0, y0 = allv[:, :2].min(0) - 6
    x1, y1 = allv[:, :2].max(0) + 6
    xs = np.arange(x0, x1 + 1e-9, RES)
    ys = np.arange(y0, y1 + 1e-9, RES)
    Z = np.full((len(ys), len(xs)), np.nan)
    for name, v in world:
        _, _, z = zbuffer(v, np.arange(len(v)).reshape(-1, 3), x0, x1, y0, y1, RES)
        Z = np.fmax(Z, z)
    gy, gx = np.gradient(np.nan_to_num(Z, nan=0.0), RES)
    shade = np.clip(0.75 + 0.35 * (-gx * 0.6 + gy * 0.8) / np.sqrt(1 + gx ** 2 + gy ** 2), 0.25, 1.15)
    base = 70 + 14 * np.nan_to_num(Z, nan=0.0)
    img = np.clip(base * shade, 0, 255)
    rgb = np.dstack([img, img, img * 1.04]).astype(np.uint8)
    rgb[np.isnan(Z)] = (30, 33, 42)
    im = Image.fromarray(rgb[::-1]).resize((int((x1 - x0) * SCALE), int((y1 - y0) * SCALE)))
    d = ImageDraw.Draw(im)
    for name, v in world:
        cx, cy = v[:, 0].mean(), v[:, 1].min()
        d.text(((cx - x0) * SCALE - 40, (y1 - cy) * SCALE + 4), LABEL[name], fill=(255, 210, 120))
    im.save(OUT)
    print('wrote', OUT, im.size)


if __name__ == '__main__':
    main()
