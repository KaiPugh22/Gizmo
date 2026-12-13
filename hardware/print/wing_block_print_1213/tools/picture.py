"""pose.png: both blocks as posed (front face on the bed), the support blockers (red) and the region Orca supports
(the servo pocket, blue). Run: ~/.local/share/crown-gaze-venv/bin/python -I tools/picture.py"""
import os, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
rows = json.load(open(os.path.join(HERE, 'wing_block_parts.json')))
rep = json.load(open(os.path.join(HERE, 'tools', 'prep_report.json')))


def tris(p):
    b = open(p, 'rb').read(); n = int.from_bytes(b[80:84], 'little')
    return np.frombuffer(b, dt, count=n, offset=84)['v'].astype(float)


def box_faces(b):
    x0, x1, y0, y1, z0, z1 = b
    P = np.array([[x, y, z] for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)])
    F = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]]
    return [P[f] for f in F]


fig = plt.figure(figsize=(14, 9))
for i, r in enumerate(rows):
    T = tris(os.path.join(HERE, 'parts', r['file']))
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-30
    shade = 0.45 + 0.5 * np.clip(n @ np.array([0.3, -0.5, 0.8]), 0, 1)
    ax = fig.add_subplot(2, 2, i + 1, projection='3d')
    pc = Poly3DCollection(T, facecolors=np.c_[shade * 0.85, shade * 0.72, shade * 0.55], edgecolors='none', alpha=0.55)
    ax.add_collection3d(pc)
    for b in r['blockers']:
        ax.add_collection3d(Poly3DCollection(box_faces(b), facecolors=(0.9, 0.1, 0.1, 0.25), edgecolors=(0.7, 0, 0, 0.6)))
    pk = rep[r['name']]['features_posed']['servo_pocket']
    ax.add_collection3d(Poly3DCollection(box_faces([pk[0], pk[3], pk[1], pk[4], pk[2], pk[5]]),
                                         facecolors=(0.1, 0.3, 0.9, 0.12), edgecolors=(0.1, 0.2, 0.8, 0.5)))
    ax.set_xlim(0, 60); ax.set_ylim(-13, 47); ax.set_zlim(0, 30); ax.set_box_aspect((60, 60, 30))
    ax.view_init(28, -62)
    ax.set_title('%s as printed: front face on the bed, back cap on top\n%.1f x %.1f x %.1f, red = support blockers, '
                 'blue = servo pocket (supports only here)' % (r['name'], *r['footprint_xy'], r['height']), fontsize=9)
    ax.set_xlabel('X'); ax.set_ylabel('Y'); ax.set_zlabel('Z')
    ax2 = fig.add_subplot(2, 2, i + 3)
    flat = T[..., 2].max(1) < 0.02
    for t in T[flat]:
        ax2.fill(t[:, 0], t[:, 1], color=(0.75, 0.62, 0.45), lw=0)
    for k, b in zip(r['blocker_names'], r['blockers']):
        ax2.add_patch(plt.Rectangle((b[0], b[2]), b[1] - b[0], b[3] - b[2], fill=False, ec='r', lw=1))
        ax2.text((b[0] + b[1]) / 2, b[3] + 0.4, k.replace('_', ' '), fontsize=6, ha='center', color='r')
    ax2.add_patch(plt.Rectangle((pk[0], pk[1]), pk[3] - pk[0], pk[4] - pk[1], fill=False, ec='b', lw=1))
    ax2.add_patch(plt.Rectangle((-5, -5), r['footprint_xy'][0] + 10, r['footprint_xy'][1] + 10, fill=False, ec='0.5', ls='--', lw=0.8))
    ax2.set_aspect('equal'); ax2.set_xlim(-7, 66); ax2.set_ylim(-7, 41)
    ax2.set_title('%s first layer (bed face), dashed = 5 mm brim box %.1f x %.1f' % (r['name'], *r['footprint_with_orca_brim_xy']), fontsize=9)
plt.tight_layout()
plt.savefig(os.path.join(HERE, 'pose.png'), dpi=110)
print('wrote pose.png')
