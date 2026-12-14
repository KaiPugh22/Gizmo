"""Plate picture for Kai: the bolted yaw links and crank buttons as laid out. ~/.local/share/crown-cad/bin/python -I plate_picture.py"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'cad', 'wings', 'tools'))
from render import render, cam
from PIL import ImageDraw, ImageFont
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
F = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 26); FB = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 36)
lay = json.load(open(os.path.join(HERE, 'layout_yaw_link.json')))
parts, labels = [], []
for k, (px, py) in lay['POS'].items():
    b = open(os.path.join(HERE, 'build/c2/print/parts', k + '.stl'), 'rb').read(); n = int.from_bytes(b[80:84], 'little')
    v = np.frombuffer(b, dt, count=n, offset=84)['v'].astype(float)
    v = v - v.reshape(-1, 3).min(0) + np.array([px, py, 0])
    parts.append((v, (0.20, 0.55, 0.45) if 'link' in k else ((0.85, 0.55, 0.20) if 'std' in k else (0.35, 0.45, 0.75))))
    labels.append(((k.replace('yaw_link_', 'link ').replace('button_std_', 'std ').replace('button_tight_', 'tight ')), v.reshape(-1, 3).max(0)))
allv = np.concatenate([p[0].reshape(-1, 3) for p in parts]); c = (allv.min(0) + allv.max(0)) / 2
R = cam((0.0, 0.35, -1.0), (0, 1, 0)); S, size = 14.0, (1800, 1000)
img = render(parts, R, size=size, scale=S, centre=c, min_px=0.01); d = ImageDraw.Draw(img)
for t, mx in labels:
    q = (np.array([mx[0] - 2.0, mx[1] + 2.5, 5]) - c) @ R.T
    d.text((size[0] / 2 + q[0] * S, size[1] / 2 - q[1] * S), t, font=F, fill=(0, 0, 0), anchor='mb')
d.text((30, 20), 'YAW_LINK, PLA, no supports', font=FB, fill=(0, 0, 0))
d.text((30, 950), 'green: 3 bolted yaw links   orange: 3 standard crank buttons   blue: 2 tight buttons.   21 min, 0.12 layers', font=F, fill=(60, 60, 60))
img.save(os.path.join(HERE, 'plate.png')); print('plate.png')
