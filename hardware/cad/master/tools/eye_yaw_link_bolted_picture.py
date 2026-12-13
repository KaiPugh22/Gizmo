"""Draws ../docs/eye-yaw-link-bolted.png: the present rod against the bolted link with its two M2 screws and the crank
button, in place beside the aluminium crank and the yaw member's lever, seen from the front (eye +z) and from the
side (eye -y). Usage (needs matplotlib):
    ~/.local/share/crown-gaze-venv/bin/python -I eye_yaw_link_bolted_picture.py
Reads the print-pose STLs that eye_yaw_link_bolted.py writes and puts them back in the eye's frame. Why: the doc.
"""
import json
import math
import os
import struct

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                                    # noqa: E402
from matplotlib.collections import PolyCollection                 # noqa: E402
from matplotlib.patches import Rectangle, Circle                   # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.normpath(os.path.join(HERE, '..'))
OUT = os.path.join(MASTER, 'eye_links')


def read_stl(p):
    b = open(p, 'rb').read()
    n = struct.unpack('<I', b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    return a['v'].astype(float)


def mesh_json(name):
    B = json.load(open(os.path.join(MASTER, 'ref', 'eye_v63_bodies.mesh.json')))[name]
    P = np.array(B['xyz'], float).reshape(-1, 3)
    return P[np.array(B['idx'], int).reshape(-1, 3)]


def main():
    rec = json.load(open(os.path.join(OUT, 'yaw_link_bolted.json')))
    yb = rec['link']['y_bed']
    cx, cy = rec['crank_joint']['axis_xy']
    # link: the print pose is (x, -z, y - y_bed) shifted to the origin, by its eye-frame minimum x and maximum z
    T = read_stl(os.path.join(OUT, 'yaw_link_bolted.stl'))
    x0, z1 = rec['link']['eye_bbox'][0][0], rec['link']['eye_bbox'][1][2]
    link = np.stack([T[..., 0] + x0, T[..., 2] + yb, z1 - T[..., 1]], -1)
    Tb = read_stl(os.path.join(OUT, 'yaw_link_bolted_button.stl'))
    fr = rec['button']['flange_r']
    button = np.stack([Tb[..., 0] - fr + cx, Tb[..., 1] - fr + cy, Tb[..., 2] + rec['button']['bottom_z']], -1)
    old = mesh_json('Yaw link')
    lever = mesh_json('Yaw member')
    lever = lever[np.all(lever[..., 2] < -3.0, axis=1)]
    drive = read_stl(os.path.join(OUT, 'eye_drive_alu.stl'))
    crank = drive[np.all((drive[..., 2] < -10.0) & (drive[..., 1] < 1.0), axis=1)]
    sl, sc = rec['screws']['lever'], rec['screws']['crank']

    fig, axes = plt.subplots(2, 2, figsize=(15, 6.6), gridspec_kw=dict(height_ratios=[1, 1]))
    views = [((0, 1), 'from the front (eye +z): x across, y up', 2), ((0, 2), 'from the side (eye -y): x across, z up', 1)]
    for col, (title_part, parts) in enumerate((('present rod (v66, snap ball pins)', [(old, '#c9a227', 'present rod')]),
                                               ('bolted link: M2 x 6 at the lever, M2 x 5 at the crank, printed button',
                                                [(link, '#3a7bd5', 'link'), (button, '#2aa876', 'button')]))):
        for row, ((i, j), vt, depth) in enumerate(views):
            ax = axes[row][col]
            for tri, c, lab in ((lever, '#bbbbbb', 'lever'), (crank, '#8c8c8c', 'crank')):
                ax.add_collection(PolyCollection(tri[..., [i, j]], facecolor=c, edgecolor='none', alpha=0.6))
            for tri, c, lab in parts:
                ax.add_collection(PolyCollection(tri[..., [i, j]], facecolor=c, edgecolor='none', alpha=0.85))
            if col == 1:                                   # the screws, as their silhouettes
                if (i, j) == (0, 1):
                    ax.add_patch(Rectangle((-1.9, sl['head_underside_y']), 3.8, 2.0, color='#222', alpha=0.9))
                    ax.add_patch(Rectangle((-1.0, sl['tip_y']), 2.0, sl['head_underside_y'] - sl['tip_y'],
                                           color='#222', alpha=0.45))
                    ax.add_patch(Circle((cx, cy), 1.9, color='#222', alpha=0.9))
                else:
                    ax.add_patch(Circle((0, -9.2), 1.9, color='#222', alpha=0.9))
                    ax.add_patch(Rectangle((cx - 1.9, sc['head_underside_z']), 3.8, 2.0, color='#222', alpha=0.9))
                    ax.add_patch(Rectangle((cx - 1.0, sc['tip_z']), 2.0, sc['head_underside_z'] - sc['tip_z'],
                                           color='#222', alpha=0.45))
            ax.set_aspect('equal')
            ax.set_xlim(-6, 44)
            ax.set_ylim((-8, 6) if (i, j) == (0, 1) else (-16, -4))
            ax.grid(alpha=0.25)
            ax.set_title('%s, %s' % (title_part, vt), fontsize=9)
            if (i, j) == (0, 2):
                ax.axhspan(-12.4, -10.4, xmin=0, xmax=1, color='none')
    axes[1][1].annotate('M2 x 5 from the front, into the button\n(clamps link to button, not the crank)',
                        (cx - 1.9, -7.3), (14, -5.6), fontsize=8, arrowprops=dict(arrowstyle='->', lw=0.6))
    axes[1][1].annotate('button: crowned dia 3.22 in the crank\'s 3.30,\nflange under the crank', (cx, -13.5),
                        (17, -15.4), fontsize=8, arrowprops=dict(arrowstyle='->', lw=0.6))
    axes[0][1].annotate('M2 x 6 from +y through the ball,\nhead floats 0.95 off the lever', (0, 2.7), (5, 3.6),
                        fontsize=8, arrowprops=dict(arrowstyle='->', lw=0.6))
    axes[0][1].annotate('ball dia 3.14 in the lever (as now)', (0.5, 0.0), (6, 1.0), fontsize=8,
                        arrowprops=dict(arrowstyle='->', lw=0.6))
    fig.suptitle('Eye yaw link: present rod (left) and the bolted version (right), at rest. Grey: the yaw member\'s '
                 'lever (light) and the aluminium crank (dark). Black: the two M2 cap screws.', fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(MASTER, 'docs', 'eye-yaw-link-bolted.png'), dpi=110)


if __name__ == '__main__':
    main()
