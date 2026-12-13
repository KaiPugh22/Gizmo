"""The sheet for file 4, the left leaf, drawn from the arrays leaf_nc.py saves (its simulation of the posted files on the
plate as files 1-3 left it). Run by leaf_nc.py with the gaze venv's python (matplotlib), saved to file, no window:

    ~/.local/share/crown-gaze-venv/bin/python -I sheet_leaf.py <arrays.npz> <out dir>

Left: the whole plate rear face up after file 4, as sheet_side2.png draws it after file 3. Right: the back-left corner.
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
info = json.loads(str(d['info']))
names = json.loads(str(d['names']))
ext_ = lambda a: [0, a.shape[0] * px, 0, a.shape[1] * px]
x0, x1, y0, yf, xr = d['pocket']
rx, yB, keep = float(info['reach_x']), float(info['reach_yB']), info['keep']
bx = info['box']


def plate(ax, zoom):
    ax.add_patch(Rectangle((0, 0), PX, PY, color='#d9d9d9', zorder=0))
    depth, thr = d['after'], d['through_after']
    img = np.where(depth > 1e-3, np.minimum(depth, T), np.nan)
    im = ax.imshow(img.T, origin='lower', extent=ext_(depth), cmap='viridis_r', vmin=0, vmax=T, zorder=1,
                   interpolation='nearest')
    ax.imshow(np.where(thr, 1.0, np.nan).T, origin='lower', extent=ext_(depth), cmap='Greys', vmin=0, vmax=1.2, zorder=2,
              alpha=0.9, interpolation='nearest')
    o = d['outline']
    ax.plot(np.r_[o[:, 0], o[:1, 0]], np.r_[o[:, 1], o[:1, 1]], '-', color='white', lw=1.0, zorder=4)
    f = d['free']
    ax.plot(np.r_[f[:, 0], f[:1, 0]], np.r_[f[:, 1], f[:1, 1]], '-', color='red', lw=0.8, zorder=4)
    th = np.linspace(-np.pi / 2, 0, 40)
    r = yf - y0
    wx = np.r_[0, xr, xr + r * np.cos(th), x1, x1]
    wy = np.r_[y0, y0, yf + r * np.sin(th), yf, PY]
    ax.plot(wx, wy, '--', color='orange', lw=1.0, zorder=5)
    ax.plot([-rx, -rx, x1], [y0, yB, yB], ':', color='red', lw=1.0, zorder=5, clip_on=False)
    tx, ty = d['touch']
    ax.plot(tx, ty, 'x', color='red', ms=10, mew=2, zorder=6)
    ax.text(tx - 2 if zoom else tx + 2, ty, 'Z0 touch-off here\nX%d Y%d' % (tx, ty), fontsize=7,
            ha='right' if zoom else 'left', va='center', color='red', zorder=6, bbox=dict(facecolor='white', alpha=0.85, lw=0))
    ax_, ay_ = d['touch_alt']
    ax.plot(ax_, ay_, '+', color='red', ms=9, mew=1.5, zorder=6)
    if zoom:
        ax.text(ax_, ay_ - 2, 'or X%d Y%d if X%d Y%d\nshows a dent or burr' % (ax_, ay_, tx, ty), fontsize=6,
                ha='center', va='top', color='red', zorder=6, bbox=dict(facecolor='white', alpha=0.85, lw=0))
    ax.plot([0, PX, PX, 0, 0], [0, 0, PY, PY, 0], 'k-', lw=1, zorder=4)
    if not zoom:
        ax.plot(0, 0, 'o', color='red', ms=8, zorder=5, clip_on=False)
    ax.set_aspect('equal')
    ax.set_xlabel('X')
    ax.set_ylabel('Y  (the front edge at the bottom)')
    return im


fig, axs = plt.subplots(1, 2, figsize=(15, 8.2), gridspec_kw=dict(width_ratios=[1, 1.15]))
ax = axs[0]
im = plate(ax, False)
ax.text(1, -4, 'X0 Y0 front-left as it lies', color='red', fontsize=8)
ax.text(PX / 2, 3, 'TAPE ONLY, NO CLAMPS', fontsize=10, ha='center', va='bottom', color='red', zorder=6,
        bbox=dict(facecolor='white', alpha=0.9, lw=0))
ax.text(66, 62, 'cap hole\nfile 3, cap lifted out', fontsize=7, ha='center', color='white', zorder=5)
ax.text(17, 45, 'mount hole', fontsize=7, ha='center', color='white', zorder=5)
ax.text(70, 25, 'mount hole', fontsize=7, ha='center', color='white', zorder=5)
ax.text((bx[0] + bx[2]) / 2, y0 - 2, 'file 4: the left leaf', fontsize=8, ha='center', va='top', zorder=6,
        bbox=dict(facecolor='white', alpha=0.85, lw=0))
ax.set_xlim(-4, PX + 4)
ax.set_ylim(-7, PY + 8)
ax.text(0.5, -0.13, 'tape under the leaf when it is freed: %.0f mm2, under the frame after: %.0f mm2'
        % (info['tape']['under_the_leaf_when_freed_mm2'], info['tape']['under_the_frame_after_mm2']), fontsize=8,
        ha='center', va='top', transform=ax.transAxes)
ax.set_title('SIDE 2, REAR FACE UP, where file 3 left it, after file 4\nZ0 = the rear face. White: the leaf outline. '
             'Red line: the freeing laps, LAST', fontsize=9)

ax = axs[1]
plate(ax, True)
ax.set_xlim(-6, x1 + 28)
ax.set_ylim(y0 - 21, PY + 8)
for k, (c, nm) in enumerate(zip(info['features'], info['feature_names'])):
    ax.text(c[0], c[1] - 1.2 if nm != 'window 12.4' else c[1], nm, fontsize=6.5, ha='center', va='top' if nm != 'window 12.4' else 'center',
            color='white', zorder=7)
ax.text((bx[0] + bx[2]) / 2, bx[3] - 1.2, 'left leaf, leaf_alu_L, top at Z%.2f, 3.60 on the tape' % info['z_face'],
        fontsize=6.5, ha='center', va='top', color='white', zorder=7)
ax.text(0.01, 0.02, 'orange dashes: the pocket wall, cut as a slot\nbefore the rows, %d levels to Z%.2f\n'
        'red dots: the bit centre runs to X%.2f and Y%.2f,\npast any back edge up to Y%.1f\n'
        'THE L BRACKET: take it away if it is\nwithin %.1f of the left edge; nothing within\n%.1f of the back edge'
        % (info['levels'], info['z_face'], -rx, yB, info['y_far'], keep['keep_x'], keep['keep_y']), transform=ax.transAxes,
        fontsize=7, ha='left', va='bottom', zorder=7, bbox=dict(facecolor='white', alpha=0.9, lw=0))
ax.set_title('THE BACK-LEFT CORNER, leaf not turned, X%.0f-%.0f Y%.0f-%.0f, 1.0 in from both edges\n'
             'its pocket meets the edge of the ring round the cap hole' % (bx[0], bx[2], bx[1], bx[3]), fontsize=9)
cb = fig.colorbar(im, ax=axs, shrink=0.8, pad=0.02)
cb.set_label('cut depth from the rear face, mm (dark grey: through or gone)')
fig.suptitle('FILE 4, THE LEFT LEAF - TAPE ONLY, NO CLAMPS - the side in one program, ALL IN ONE, %.0f min: 4A face, bores, '
             'window, holes, countersinks, %.0f min, then 4B outline, LAST, %.0f min\n'
             'try the sleeve at the tool change back to T1 - 4A2, %.0f min, opens the bore only if it is tight (estimator times)'
             % (info['times']['ALL'][0], info['times']['A'][0], info['times']['B'][0], info['times']['A2'][0]), fontsize=10,
             y=0.92)
fig.savefig(os.path.join(out, 'sheet_leaf.png'), dpi=110, bbox_inches='tight')
plt.close(fig)
print('sheet_leaf.png written')
