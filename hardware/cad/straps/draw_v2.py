"""The drawing of strap cross version 2: the plate with its webbing, the second eye and the cable path, and a side view
on the head model. Reads strap_cross_v2.json and placed/ (run strap_cross_v2.py and place_v2.py first). Usage:
    ~/.local/share/crown-gaze-venv/bin/python -I draw_v2.py          (writes strap_cross_v2.png)
"""
import json
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                     # noqa: E402
import numpy as np                                  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle   # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(os.path.join(HERE, 'strap_cross_v2.json')))
P = json.load(open(os.path.join(HERE, 'placed', 'placed.json')))
paths = np.load(os.path.join(HERE, 'placed', 'paths.npz'))

fig = plt.figure(figsize=(15, 8.6))
ax = fig.add_axes([0.03, 0.06, 0.5, 0.86])
ax.set_aspect('equal')
o = np.array(J['drawing']['outline'])
# webbing paths, under everything
ax.add_patch(Rectangle((-45, -10), 90, 20, color='#f2c9a0', alpha=0.55, zorder=0))
ax.text(-44, 11, 'elastic round the head (20 mm)', fontsize=9, color='#a0602a')
ax.add_patch(Rectangle((-10, 16), 20, 44, color='#a8c8f0', alpha=0.55, zorder=0))
ax.text(11, 54, 'overhead strap (20 mm)\nup over the crown\nto the eye cup', fontsize=9, color='#2a5aa0')
ax.fill(o[:, 0], o[:, 1], color='#c9ccd3', ec='#333', lw=1.2, zorder=1)
for s in J['drawing']['slots']:
    s = np.array(s)
    ax.fill(s[:, 0], s[:, 1], color='white', ec='#333', lw=1, zorder=2)
eh = J['eye_holes']
for c in eh['centres']:
    ax.add_patch(Circle(c, eh['csk_d'] / 2, fc='#e6e6e6', ec='#555', lw=0.8, ls='--', zorder=2))
    ax.add_patch(Circle(c, eh['d'] / 2, fc='white', ec='#333', lw=1, zorder=3))
fx, fy = J['eye_footprint']['x'], J['eye_footprint']['y']
ax.add_patch(Rectangle((fx[0], fy[0]), fx[1] - fx[0], fy[1] - fy[0], fill=False, ec='#2a8a2a', lw=1.5, ls='--', zorder=4))
ax.text(-45, -20, 'second\nfishing eye\n(green, on\nthe far face)', fontsize=8.5, color='#2a8a2a', va='center')
ax.add_patch(FancyArrowPatch((0, 58), (0, -36), arrowstyle='-|>', mutation_scale=18, color='#7a2aa0', lw=2.2, zorder=5))
ax.text(1.5, -40, 'pendant wires (about 4 mm): down the outside of the\noverhead strap, under the second eye\'s loop, on down the neck',
        fontsize=8.5, color='#7a2aa0')
# dimensions
ax.annotate('', (-27.25, -28), (27.25, -28), arrowprops=dict(arrowstyle='<->', lw=0.8))
ax.text(-12, -31.5, '54.5', ha='center', fontsize=9)
ax.annotate('', (31, -24.5), (31, 40), arrowprops=dict(arrowstyle='<->', lw=0.8))
ax.text(32, 8, '64.5', fontsize=9, rotation=90, va='center')
ax.annotate('', (-21.25, -14), (21.25, -14), arrowprops=dict(arrowstyle='<->', lw=0.8, color='#555'))
ax.text(0, -13.3, '42.5', ha='center', fontsize=8.5, color='#555')

ax.text(-44, 33, 'slots 24.6 × 4.0 (20.6 straight),\npairs 10 apart: as version 1', fontsize=8.5)
ax.text(-44, -50, 'Version 2: %.1f × %.1f × 2.0 6061, %.1f g (version 1: 42 × 55, 8.9 g). Corners R4 outside, R3 inside.\n'
        'Drawn as it sits on the mill: the HEAD SIDE faces you, the eye and the nuts are on the far face.\n'
        'Eye holes Ø3.4, 42.5 apart, countersunk 90° to Ø6.5 on the head side (1.55 deep, 0.45 land).\n'
        'Origin (+) = the middle of the elastic slots.'
        % (J['size'][0], J['size'][1], J['grams_6061']), fontsize=9)
ax.plot(0, 0, '+', color='k', ms=10, zorder=6)
ax.set_xlim(-46, 46)
ax.set_ylim(-58, 62)
ax.axis('off')
ax.set_title('Strap cross version 2, head side up', fontsize=12)

# side view: the head's centre plane, the plate, the overhead strap to the first eye
bx = fig.add_axes([0.56, 0.08, 0.42, 0.84])
bx.set_aspect('equal')
HA, HB, HC, N, BZ = 78.0, 99.0, 130.0, 3.0, 48.0
cs = lambda zh: np.maximum(0, 1 - np.minimum(1, (np.abs(zh) / HC) ** N)) ** (1 / N)
z = np.linspace(-45, 129.99, 800) - BZ
g = cs(z + BZ) / cs(BZ)
bx.fill(np.r_[HB * g, -HB * g[::-1]], np.r_[z, z[::-1]], color='#f3e3d6', ec='#b08a70', lw=1)
ov = paths['overhead']
bx.plot(ov[:, 1], ov[:, 2], color='#2a5aa0', lw=2.5, label='overhead strap (centre line), %.0f mm from the cross\'s '
        'upper slot to the first eye' % P['lengths']['overhead']['cross_upper_slot_to_eye1_loop'])
R = np.array(P['cross_pose']['R'])
O = np.array(P['cross_pose']['origin'])
for zz, c in ((0.0, '#555'), (2.0, '#555')):
    a = O + R @ np.array([0, -24.5, zz])
    b = O + R @ np.array([0, 40.0, zz])
    bx.plot([a[1], b[1]], [a[2], b[2]], color=c, lw=1.2)
a, b = O + R @ np.array([0, -24.5, 1.0]), O + R @ np.array([0, 40.0, 1.0])
bx.plot([a[1], b[1]], [a[2], b[2]], color='#8a8f99', lw=4, solid_capstyle='butt', label='strap cross v2 (2.0)')
e2 = np.array(P['fishing_eye_2']['loop_centre'])
bx.plot(e2[1], e2[2], 's', color='#2a8a2a', ms=7, label='second fishing eye (outside the cross)')
e1 = np.array(P['lengths']['overhead']['eye1_loop'])
bx.plot(e1[1], e1[2], 's', color='#a0602a', ms=7, label='first fishing eye, on the oak eye cup\'s back')
bx.axhline(0, color='#999', lw=0.6, ls=':')
bx.text(-150, 1.5, 'band centre line (z 0)', fontsize=8, color='#777')
bx.plot([-100.8 - 25, -100.8 - 5], [5.75, 5.75], color='#a0602a', lw=2)
bx.text(-150, 8, 'elastic, level at z 5.75', fontsize=8, color='#a0602a')
bx.set_xlim(-155, 130)
bx.set_ylim(-60, 100)
bx.set_xlabel('y (forward), mm, master band frame')
bx.set_ylabel('z (up), mm')
bx.legend(loc='lower center', fontsize=8.5)
pg = P['plate_on_head']
bx.set_title('Side view on the head model (centre plane). The plate leans %.0f° forward; gaps under it %.1f to %.1f'
             % (P['cross_pose']['leans_forward_from_vertical_deg'], pg['head_side_gap_min'], pg['head_side_gap_max']),
             fontsize=10)
fig.savefig(os.path.join(HERE, 'strap_cross_v2.png'), dpi=110)
print('strap_cross_v2.png')
