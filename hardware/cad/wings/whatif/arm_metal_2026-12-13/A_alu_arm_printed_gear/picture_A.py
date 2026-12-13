"""The picture for what-if A: run arm_A.py build first (it writes picture_tris.npz), then
    ~/.local/share/crown-gaze-venv/bin/python -I picture_A.py
"""
import json
import os

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = os.path.dirname(os.path.abspath(__file__))
T = dict(np.load(os.path.join(HERE, 'picture_tris.npz')))
info = json.load(open(os.path.join(HERE, 'parts.json')))
COL = dict(arm_alu=(0.72, 0.75, 0.80), gear_print=(0.95, 0.62, 0.20), packer_print=(0.98, 0.85, 0.45),
           arm_nuts=(0.30, 0.30, 0.33), turntable_nut=(0.30, 0.30, 0.33), gear_screws=(0.20, 0.20, 0.22),
           ctx_block=(0.55, 0.38, 0.22), ctx_turntable_screw=(0.25, 0.25, 0.27), ctx_turntable_sleeve=(0.80, 0.65, 0.25),
           ctx_turntable_washer=(0.5, 0.5, 0.5), ctx_head_screws=(0.20, 0.20, 0.22), ctx_pinion24=(0.45, 0.65, 0.95),
           ctx_leaf=(0.80, 0.80, 0.80), old_sector=(0.95, 0.62, 0.20))
LIGHT = np.array([0.4, 0.8, 0.45]); LIGHT /= np.linalg.norm(LIGHT)


def view(tris):
    """W (x, y, z) -> plot (x, -y... ) : plot X = W x, plot Y = W y (depth), plot Z = W z (up in the picture)."""
    return tris


def draw(ax, names, shift=None, alpha=None):
    shift = shift or {}
    alpha = alpha or {}
    for k in names:
        t = T[k].astype(float) + np.array(shift.get(k, (0, 0, 0)))
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        sh = 0.45 + 0.55 * np.abs(n @ LIGHT)
        c = np.clip(np.array(COL[k])[None, :] * sh[:, None], 0, 1)
        pc = Poly3DCollection(t, facecolors=np.c_[c, np.full(len(c), alpha.get(k, 1.0))], edgecolors='none')
        ax.add_collection3d(pc)


def frame(ax, lo, hi, elev, azim):
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect([hi[i] - lo[i] for i in range(3)])
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()


fig = plt.figure(figsize=(16, 11))
fig.suptitle('Turntable arm, what-if A: aluminium arm (5 mm 6061, cut flat) + the half gear printed in PLA and screwed on',
             fontsize=14, weight='bold')

# 1. exploded, along the turntable axis
ax = fig.add_subplot(2, 2, 1, projection='3d')
sh = dict(gear_print=(0, -16, 0), gear_screws=(0, 14, 0), arm_nuts=(0, 0, 9), turntable_nut=(0, 9, 0),
          packer_print=(0, 9, 0), ctx_turntable_screw=(0, -30, 0), ctx_turntable_sleeve=(0, -24, 0),
          ctx_turntable_washer=(0, -27, 0), ctx_head_screws=(0, 0, 12))
names = ['gear_print', 'arm_alu', 'packer_print', 'arm_nuts', 'turntable_nut', 'gear_screws', 'ctx_turntable_screw',
         'ctx_turntable_sleeve', 'ctx_turntable_washer']
draw(ax, names, sh)
frame(ax, (-48, -46, -50), (-8, 26, 14), 18, -62)
ax.set_title('Exploded (pulled apart along the turntable axis)', fontsize=11)
for txt, p in (('printed gear (PLA)', (-40, -27, -50)), ('aluminium arm', (-10, -2, -36)),
               ('packer strip (PLA)', (-8, 12, -12)), ('2 square nuts (the block\'s\n2 M3x10 come down into them)', (-8, 0, 2)), ('hex nut', (-36, 9, -27)),
               ('2 x M3x10 countersunk\ngear to arm', (-6, 16, -30)), ('turntable screw,\nsleeve, washer', (-33, -38, -28))):
    ax.text(*p, txt, fontsize=8.5)

# 2. assembled, with the oak block and the swing pinion
ax = fig.add_subplot(2, 2, 2, projection='3d')
draw(ax, ['ctx_block', 'arm_alu', 'gear_print', 'packer_print', 'arm_nuts', 'turntable_nut', 'gear_screws',
          'ctx_turntable_screw', 'ctx_turntable_sleeve', 'ctx_turntable_washer', 'ctx_pinion24'],
     alpha=dict(ctx_block=0.25, ctx_pinion24=0.7))
frame(ax, (-72, -30, -52), (-2, 25, 0), 16, -60)
ax.set_title('Assembled: the arm\'s top sits in the oak block\'s pocket (block see-through),\n'
             'the gear meshes the swing servo\'s 25T (blue) exactly as now', fontsize=11)

# 3. flat views of the two made parts with sizes
ax = fig.add_subplot(2, 2, 3, projection='3d')
draw(ax, ['arm_alu', 'gear_screws', 'turntable_nut', 'arm_nuts'])
draw(ax, ['gear_print'], dict(gear_print=(-38, 0, 0)))
frame(ax, (-86, -12, -50), (-8, 3, -6), 0, -90)
a = info['arm_alu']['making_size']; g = info['gear_print']['making_size']
ax.set_title('Seen up the turntable axis from the leaf side: left the printed gear, right the arm\n'
             '(the arm\'s top: two nut windows with their screw slots; the gear screws\' ends; the axis hole)', fontsize=11)
ax.text(-40, 0, -48, 'arm %.1f x %.1f x 5' % (a[0], a[1]), fontsize=9)
ax.text(-82, 0, -52, 'gear %.1f x %.1f x %.1f' % (g[0], g[1], g[2]), fontsize=9)

# 4. words
ax = fig.add_subplot(2, 2, 4)
ax.axis('off')
old = info['sector_printed_now']['volume_mm3'] * 1.24e-3
m_arm = info['arm_alu']['volume_mm3'] * 2.70e-3
m_gear = info['gear_print']['volume_mm3'] * 1.24e-3
m_pack = info['packer_print']['volume_mm3'] * 1.24e-3
lines = [
    'How it works',
    '- The arm is one flat piece of 5 mm aluminium. Everything on it is cut straight',
    '  down from one face: outline, holes, two nut windows, one nut pocket, countersinks.',
    '- Its top sits in the oak block\'s pocket. The block\'s two M3 screws come down',
    '  through a slot into square nuts in the windows (no threads in the metal).',
    '- The gear is printed in PLA. The arm sits 2 mm deep in a pocket in its top,',
    '  so the arm\'s sides drive the gear (a shape lock, not friction).',
    '  Two M3x10 countersunk screws into heat-set inserts hold them together,',
    '  and the turntable screw now goes through both into a nut.',
    '- A thin printed packer on the arm\'s face sets the block\'s height on it.',
    '',
    'Weight (100 % infill PLA 1.24, 6061 2.70 g/cm3)',
    '  printed sector now: %.1f g + 3 inserts 0.8 g = %.1f g' % (old, old + 0.8),
    '  new: arm %.1f g + gear %.1f g + packer %.1f g' % (m_arm, m_gear, m_pack),
    '       + 3 nuts, 2 screws, 2 inserts 2.5 g = %.1f g (about %.0f g more)'
    % (m_arm + m_gear + m_pack + 2.5, m_arm + m_gear + m_pack + 2.5 - old - 0.8),
    '',
    'The block is unchanged. The teeth are the same teeth (same mesh).',
]
ax.text(0.0, 1.0, '\n'.join(lines), va='top', family='DejaVu Sans', fontsize=11)
plt.tight_layout(rect=(0, 0, 1, 0.96))
out = os.path.join(HERE, 'arm_A.png')
plt.savefig(out, dpi=110)
print(out)
