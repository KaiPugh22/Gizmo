"""The picture for README (arm_B.png): exploded, assembled, and the plate as cut. Run after `arm_B.py build` with
ARM_B_CTX set (the context meshes); reads STLs only.

    ARM_B_CTX=<dir> ~/.local/share/crown-gaze-venv/bin/python -I arm_B_picture.py
"""
import json
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CTX = os.environ['ARM_B_CTX']


def stl(name):
    p = os.path.join(CTX, name + '.stl')
    with open(p, 'rb') as f:
        data = f.read()
    if data[:5] == b'solid' and b'facet' in data[:300]:
        v = [list(map(float, l.split()[1:4])) for l in data.decode().splitlines() if l.strip().startswith('vertex')]
        return np.array(v).reshape(-1, 3, 3)
    n = np.frombuffer(data[80:84], np.uint32)[0]
    rec = np.frombuffer(data[84:84 + n * 50], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    return rec['v'].astype(float)


LIGHT = np.array([0.4, -0.5, 0.8]) / np.linalg.norm([0.4, -0.5, 0.8])


def draw(ax, tris, color, alpha=1.0, shift=(0, 0, 0), edge=False):
    t = tris + np.array(shift)
    P = t[:, :, [0, 1, 2]]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    k = 0.45 + 0.55 * np.abs(n @ LIGHT)
    c = np.clip(np.array(matplotlib.colors.to_rgb(color))[None, :] * k[:, None], 0, 1)
    pc = Poly3DCollection(P, facecolors=np.c_[c, np.full(len(c), alpha)], edgecolors='none', linewidths=0)
    ax.add_collection3d(pc)
    return P.reshape(-1, 3)


def setup(ax, pts, elev, azim, title):
    lo, hi = pts.min(0), pts.max(0)
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(tuple(hi - lo), zoom=1.25)
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_title(title, fontsize=12, fontweight='bold', loc='left')


ALUC, PLAC, STEEL, OAK, BASEC = '#b8c4cc', '#3fa46a', '#404040', '#c8a06a', '#8a7fd0'
fig = plt.figure(figsize=(20, 10), dpi=110)
gs = fig.add_gridspec(2, 3, width_ratios=(1.15, 1.15, 1.0))
fig.suptitle('What-if B: the turntable arm cut from one 5 mm aluminium sheet, the half gear printed and bolted under it',
             fontsize=15, fontweight='bold', x=0.02, ha='left')

# 1 exploded (y is the turntable axis: pulled apart along it), seen from the plate's countersunk side
ax = fig.add_subplot(gs[:, 0], projection='3d', computed_zorder=False)
pts = []
pts.append(draw(ax, stl('axis_nut'), STEEL, shift=(0, -26, 0)))
pts.append(draw(ax, stl('gear_pla'), PLAC, shift=(0, -12, 0)))
pts.append(draw(ax, stl('block_nuts'), STEEL, shift=(0, -2, 0)))
pts.append(draw(ax, stl('arm_alu'), ALUC))
pts.append(draw(ax, stl('gear_bolts'), STEEL, shift=(0, 12, 0)))
pts.append(draw(ax, stl('axis_screw'), STEEL, shift=(0, 12, 0)))
pts = np.vstack(pts)
setup(ax, pts, 18, 32, '1  Pulled apart along the turntable axis')
T = lambda x, y, t, c: ax.text2D(x, y, t, transform=ax.transAxes, fontsize=10, color=c)
T(0.02, 0.86, 'top: 3 x M3 countersunk screws\n(2 x M3x10 into the gear, 1 x M3x18 down the axis)', STEEL)
T(0.78, 0.74, 'arm: 5 mm aluminium,\none flat cut piece', '#506070')
T(0.50, 0.06, '2 x M3 square nuts in slots:\nthe block\'s two screws\ngo down into these', STEEL)
T(0.02, 0.20, 'printed gear (PLA):\nher 23 teeth, as now,\n2 heat-set inserts', PLAC)
T(0.02, 0.06, 'bottom: M3 nut under the\nturntable washer (thread-locked)', STEEL)

# 2 assembled, in its place under the oak block, with the leaf and the swing pinion
ax = fig.add_subplot(gs[:, 1], projection='3d', computed_zorder=False)
pts = []
pts.append(draw(ax, stl('leaf'), BASEC, alpha=0.7))
pts.append(draw(ax, stl('pinion24'), BASEC, alpha=0.7))
pts.append(draw(ax, stl('gear_pla'), PLAC))
pts.append(draw(ax, stl('arm_alu'), ALUC))
for k in ('gear_bolts', 'axis_screw', 'axis_nut', 'block_nuts', 'head_screws', 'turntable_sleeve', 'turntable_washer'):
    pts.append(draw(ax, stl(k), STEEL))
pts.append(draw(ax, stl('block'), OAK, alpha=0.22))
pts = np.vstack(pts)
setup(ax, pts, 20, 60, '2  Assembled, in its place under the oak block')
ax.text2D(0.02, 0.88, 'oak block (unchanged, see-through):\nthe arm\'s top sits in its pocket', transform=ax.transAxes, fontsize=10, color='#8a6a3a')
ax.text2D(0.02, 0.10, 'purple: the leaf and the swing servo\'s 25T pinion\n(unchanged; the pinion drives the green teeth)', transform=ax.transAxes, fontsize=10, color=BASEC)

# 3 the plate as cut, flat, countersunk face up, and the stack seen edge-on
ax = fig.add_subplot(gs[0, 2])
P = json.load(open(os.path.join(HERE, 'parts.json')))
o = np.array(P['outline_W_xz'])
ax.fill(o[:, 0], o[:, 1], color=ALUC, ec='#506070', lw=1.5)
import arm_B_geom as G  # noqa: E402  (the numbers, shared with arm_B.py without build123d)
for (x, z) in [G.AXIS] + [tuple(b) for b in P['gear_bolts_W_xz']]:
    ax.add_patch(plt.Circle((x, z), 3.15, color='white', ec='#506070', lw=1))
    ax.add_patch(plt.Circle((x, z), 1.7, color='#ffffff', ec='#506070', lw=1))
for x in P['t_slots_W_x']:
    for poly in G.t_slot_polys(x):
        p = np.array(poly)
        ax.fill(p[:, 0], p[:, 1], color='white', ec='none')
        ax.plot(p[:, 0], p[:, 1], color='#506070', lw=1) if len(p) > 4 else ax.plot(p[:2, 0], p[:2, 1], p[2:, 0], p[2:, 1], color='#506070', lw=1)
ax.annotate('countersunk M3 holes\n(turntable axis + 2 gear bolts)', xy=G.AXIS, xytext=(-62, -44), fontsize=9,
            arrowprops=dict(arrowstyle='->', color='0.3'))
ax.annotate('nut slots for the block\'s two\nM3 x 10 screws (no threads\nin the metal)', xy=(-15, -11.7), xytext=(-8, -30),
            fontsize=9, arrowprops=dict(arrowstyle='->', color='0.3'))
b = (o[:, 0].min(), o[:, 0].max(), o[:, 1].min(), o[:, 1].max())
ax.text(b[0], b[3] + 2.5, 'The plate as cut: %.0f x %.0f, 5 thick, one setup, T1 + T3' % (b[1] - b[0], b[3] - b[2]),
        fontsize=10, fontweight='bold')
ax.set_aspect('equal'); ax.set_xlim(-66, 4); ax.set_ylim(-50, -4); ax.axis('off')
ax.set_title('3  Cut from 5 mm 6061 sheet', fontsize=12, fontweight='bold', loc='left')

ax = fig.add_subplot(gs[1, 2])
ax.set_title('4  Edge-on: what is stacked on what', fontsize=12, fontweight='bold', loc='left')
# a simple section through the axis, y across, z up (schematic, to scale)
def rect(x0, x1, y0, y1, c, t=None, a=1.0):
    ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, color=c, alpha=a, ec='0.25', lw=0.8))
    if t:
        ax.text(x1 + 0.6, (y0 + y1) / 2, t, va='center', fontsize=9)
rect(-5, 0, -42, -8, ALUC, 'arm plate, 5 mm aluminium (y -5..0)')
rect(-11, -5, -42.0, -14, PLAC, None)
rect(-11, -7, -47.4, -42.0, PLAC, None)
ax.text(-11.5, -16, 'printed gear\n6 thick at the hub and\nweb, 4 at the teeth', ha='right', va='top', fontsize=9, color=PLAC)
rect(-15.1, -11.0, -37, -33, '#d4a017', None)
rect(-15.6, -15.1, -38.5, -31.5, STEEL, None)
rect(-18.0, -15.6, -38.2, -31.8, STEEL, None)
ax.text(-19, -40.5, 'brass sleeve, washer, nut\n(the leaf turns round the sleeve)', ha='right', va='top', fontsize=9)
ax.plot([-18, 0], [-35, -35], color='0.2', lw=1.2, ls='--')
ax.text(0.6, -35, 'turntable axis: M3 x 18 countersunk, head flush in the plate', va='center', fontsize=9)
rect(-5.75, -0.25, -11.8, -10, STEEL, 'square nut in its slot; the block screw comes down into it')
rect(-12, 4, -8, -6, OAK, 'oak block (its pocket), unchanged', a=0.5)
ax.set_xlim(-34, 40); ax.set_ylim(-50, -3); ax.set_aspect('equal'); ax.axis('off')
ax.text(-34, -49.5, 'y across (along the turntable axis), z up; to scale', fontsize=8, color='0.4')

plt.tight_layout(rect=(0, 0, 1, 0.95))
out = os.path.join(HERE, 'arm_B.png')
plt.savefig(out)
print(out)
