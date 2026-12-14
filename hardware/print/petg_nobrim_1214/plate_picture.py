"""Plate picture for Kai: the four cassette spacers as laid out, inserts' holes up. ~/.local/share/crown-cad/bin/python -I plate_picture.py"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'cad', 'wings', 'tools'))
from render import render, cam
from PIL import ImageDraw, ImageFont
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
F = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 26); FB = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 36)
lay = json.load(open(os.path.join(HERE, 'layout_petg_nobrim.json')))
parts, labels = [], []
for k, (px, py) in lay['POS'].items():
    b = open(os.path.join(HERE, 'build/c2/print/parts', k + '.stl'), 'rb').read(); n = int.from_bytes(b[80:84], 'little')
    v = np.frombuffer(b, dt, count=n, offset=84)['v'].astype(float)
    v = v - v.reshape(-1, 3).min(0) + np.array([px, py, 0])
    parts.append((v, (0.20, 0.55, 0.45) if 'bearing' in k else ((0.85, 0.55, 0.20) if 'follower' in k else (0.35, 0.45, 0.75))))
    labels.append((k.split('_')[-1], v.reshape(-1, 3).max(0)))
allv = np.concatenate([p[0].reshape(-1, 3) for p in parts]); c = (allv.min(0) + allv.max(0)) / 2
R = cam((0.0, 0.35, -1.0), (0, 1, 0)); S, size = 14.0, (1800, 1000)
img = render(parts, R, size=size, scale=S, centre=c, min_px=0.01); d = ImageDraw.Draw(img)
for t, mx in labels:
    q = (np.array([mx[0] - 2.0, mx[1] + 2.5, 5]) - c) @ R.T
    d.text((size[0] / 2 + q[0] * S, size[1] / 2 - q[1] * S), t, font=F, fill=(0, 0, 0), anchor='mb')
d.text((30, 20), 'TUBES_NOBRIM, PETG, no brims', font=FB, fill=(0, 0, 0))
d.text((30, 70), 'green: 8 blade bearing tubes   orange: 8 follower sleeves   blue: 4 turntable sleeves.   17 min, 0.3 g', font=F, fill=(60, 60, 60))
img.save(os.path.join(HERE, 'plate.png')); print('plate.png')
