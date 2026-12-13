"""The two sheets for the cap on the 10 mm plate, drawn from the arrays check_cap.py saves (its simulation of the posted
files). Run by check_cap.py with the gaze venv's python (matplotlib):

    ~/.local/share/crown-gaze-venv/bin/python -I sheet_cap.py <arrays.npz> <out dir>
"""
import json
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                      # noqa: E402
import numpy as np                                    # noqa: E402
from matplotlib.patches import Rectangle              # noqa: E402

d = np.load(sys.argv[1])
out = sys.argv[2]
px, PX, PY, T = float(d['px']), float(d['PX']), float(d['PY']), float(d['T'])
ext = json.loads(str(d['ext']))
front, back = float(d['front']), float(d['back'])
F1 = 'plate10_1_FRONT_UP_file1_both_mounts_T1_plate10.30.cnc'
F2 = 'plate10_2_FRONT_UP_file2_cap_front_T3_T2_T1.cnc'
F3 = 'plate10_3_REAR_UP_cap_facing_underside_freeing_T1.cnc'


def frame(ax, title):
    ax.add_patch(Rectangle((0, 0), PX, front, color='#f2c48d', alpha=0.8, zorder=3))
    ax.add_patch(Rectangle((0, PY - back), PX, back, color='#f2c48d', alpha=0.8, zorder=3))
    ax.text(PX / 2, front / 2, 'front clamps: toes no more than %.0f in' % front, ha='center', va='center', fontsize=8, zorder=4)
    ax.text(PX / 2, PY - back / 2, 'back clamps: toes no more than %.0f in, no taller than 8' % back, ha='center', va='center',
            fontsize=8, zorder=4)
    for xs in (-1.5, PX + 1.5):
        ax.text(xs, PY / 2, 'NO CLAMPS ON THIS EDGE', rotation=90, ha='center', va='center', fontsize=7, color='red',
                zorder=5)
    ax.plot([0, PX, PX, 0, 0], [0, 0, PY, PY, 0], 'k-', lw=1, zorder=4)
    ax.plot(0, 0, 'o', color='red', ms=8, zorder=5, clip_on=False)
    ax.text(1, -4, 'X0 Y0 front-left as it lies', color='red', fontsize=8)
    ax.set_xlim(-3, PX + 3)
    ax.set_ylim(-7, PY + 3)
    ax.set_aspect('equal')
    ax.set_title(title, fontsize=9)
    ax.set_xlabel('X')
    ax.set_ylabel('Y  (the front edge at the bottom)')


ext_ = lambda a: [0, a.shape[0] * px, 0, a.shape[1] * px]

# ---- side 1
s1 = d['side1']
mount, cap1 = d['mount'], d['cap1']
fig, ax = plt.subplots(figsize=(8.5, 9))
img = np.where(s1 > 1e-3, np.minimum(s1, T), np.nan)
im = ax.imshow(img.T, origin='lower', extent=ext_(s1), cmap='viridis_r', vmin=0, vmax=T, zorder=1)
ax.add_patch(Rectangle((0, 0), PX, PY, color='#d9d9d9', zorder=0))
cb = fig.colorbar(im, ax=ax, shrink=0.7)
cb.set_label('cut depth from the front face, mm (%.2f = through)' % T)
e1, e2 = ext[F1], ext[F2]
ax.text(20, 22, 'file 1\nboth mounts\nthrough, freed', fontsize=8, ha='center', color='white', zorder=4)
ax.text((e2['cut_x'][0] + e2['cut_x'][1]) / 2, (e2['cut_y'][0] + e2['cut_y'][1]) / 2,
        'file 2: cap L, front face up\nchamfer, fan, channel to Z-4.40\nstill joined: 0.60-0.80 edge + %.2f under it' % (T - 5.0) + '',
        fontsize=8, ha='center', va='center', color='black', zorder=4,
        bbox=dict(facecolor='white', alpha=0.7, lw=0))
frame(ax, 'SIDE 1, FRONT FACE UP: file 1 then file 2, one setup, one zero\n'
          'file 1 cuts X %.1f-%.1f Y %.1f-%.1f; file 2 cuts X %.1f-%.1f Y %.1f-%.1f, deepest Z%.2f'
      % (e1['cut_x'][0], e1['cut_x'][1], e1['cut_y'][0], e1['cut_y'][1], e2['cut_x'][0], e2['cut_x'][1], e2['cut_y'][0],
         e2['cut_y'][1], e2['deepest_z']))
fig.tight_layout()
fig.savefig(os.path.join(out, 'sheet_side1.png'), dpi=110)
plt.close(fig)

# ---- side 2
s2, thr, part = d['side2'], d['through2'], d['part2']
fig, ax = plt.subplots(figsize=(8.5, 9))
ax.add_patch(Rectangle((0, 0), PX, PY, color='#d9d9d9', zorder=0))
img = np.where(s2 > 1e-3, np.minimum(s2, T), np.nan)
im = ax.imshow(img.T, origin='lower', extent=ext_(s2), cmap='viridis_r', vmin=0, vmax=T, zorder=1)
holes = np.where(thr | d['gone2'], 1.0, np.nan)
ax.imshow(holes.T, origin='lower', extent=ext_(s2), cmap='Greys', vmin=0, vmax=1.2, zorder=2, alpha=0.9)
cb = fig.colorbar(im, ax=ax, shrink=0.7)
cb.set_label('cut depth from the rear face, mm')
fp = d['free_pts']
ax.plot(np.r_[fp[:, 0], fp[:1, 0]], np.r_[fp[:, 1], fp[:1, 1]], '-', color='red', lw=0.8, zorder=4)
ax.contour(np.arange(part.shape[0]) * px, np.arange(part.shape[1]) * px, part.T.astype(float), [0.5], colors='white',
           linewidths=0.6, zorder=4)
e3 = ext[F3]
ax.text(15, 55, 'mounts lifted out\nafter file 2\n(dark: gone, the frame\nis only thin strips here)', fontsize=8,
        ha='center', color='white', zorder=4)
tx, ty = d['touch']
ax.plot(tx, ty, 'x', color='red', ms=10, mew=2, zorder=6)
ax.text(tx, ty + 2, 'Z0 touch-off here,\nclamps on and tight', fontsize=7, ha='center', va='bottom', color='red', zorder=6,
        bbox=dict(facecolor='white', alpha=0.8, lw=0))
ax.text((e3['cut_x'][0] + e3['cut_x'][1]) / 2, e3['cut_y'][0] - 3,
        'file 3: facing to Z-5.30, nut pockets, holes, lightening pocket\nred: freeing laps 0.15 outside the cap, to Z%.2f, LAST' % float(d['zfree']),
        fontsize=8, ha='center', va='top', zorder=4, bbox=dict(facecolor='white', alpha=0.8, lw=0))
frame(ax, 'SIDE 2, REAR FACE UP, after the page turn: file 3\n'
          'cuts X %.1f-%.1f Y %.1f-%.1f, deepest Z%.2f; Z0 = the rear face; white line: the cap outline'
      % (e3['cut_x'][0], e3['cut_x'][1], e3['cut_y'][0], e3['cut_y'][1], e3['deepest_z']))
fig.tight_layout()
fig.savefig(os.path.join(out, 'sheet_side2.png'), dpi=110)
plt.close(fig)
print('sheets written')
