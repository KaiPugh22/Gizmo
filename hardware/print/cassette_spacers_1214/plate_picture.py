"""Plate picture for Kai: the four cassette spacers as laid out, inserts' holes up. ~/.local/share/crown-cad/bin/python -I plate_picture.py"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'cad', 'wings', 'tools'))
from render import render, cam
from PIL import ImageDraw, ImageFont
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
F = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 26); FB = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 36)
lay = json.load(open(os.path.join(HERE, 'layout_cassette_spacers.json')))
parts, labels = [], []
for k, (px, py) in lay['POS'].items():
    b = open(os.path.join(HERE, 'build/c2/print/parts', k + '.stl'), 'rb').read(); n = int.from_bytes(b[80:84], 'little')
    v = np.frombuffer(b, dt, count=n, offset=84)['v'].astype(float)
    v = v - v.reshape(-1, 3).min(0) + np.array([px, py, 0])
    parts.append((v, (0.30, 0.30, 0.34) if '_R' in k else (0.42, 0.42, 0.48)))
    labels.append((k.replace('cassette_spacer_', '').replace('__', ' #'), v.reshape(-1, 3).max(0)))
allv = np.concatenate([p[0].reshape(-1, 3) for p in parts]); c = (allv.min(0) + allv.max(0)) / 2
R = cam((0.0, 0.35, -1.0), (0, 1, 0)); S, size = 16.0, (1800, 1000)
img = render(parts, R, size=size, scale=S, centre=c, min_px=0.01); d = ImageDraw.Draw(img)
for t, mx in labels:
    q = (np.array([mx[0] - 4.6, mx[1] + 3, 5]) - c) @ R.T
    d.text((size[0] / 2 + q[0] * S, size[1] / 2 - q[1] * S), t.replace('R', 'right').replace('L', 'left'), font=F, fill=(0, 0, 0), anchor='mb')
d.text((30, 20), 'CASSETTE_SPACERS: 4 x 5.0 mm PLA cassette spacers (2 right, 2 left), insert holes up', font=FB, fill=(0, 0, 0))
d.text((30, 70), '23 min, 5.3 g, solid. Press the two M3 heat-set inserts into the top holes after printing.', font=F, fill=(60, 60, 60))
img.save(os.path.join(HERE, 'plate.png')); print('plate.png')
