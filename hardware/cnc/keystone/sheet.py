"""
The run sheet picture for the keystone: the blank, the part, the zero, the touch-off spot, the bracket and where the low
edge clamps go, for side 1 and for side 2 after the turn like a page; and the simulated result beside the STEP.
README.md beside this file. Run after check.py (it reads job/sim.npz).

    ~/.local/share/crown-gaze-venv/bin/python -I -B hardware/cnc/keystone/sheet.py
"""
import json
import os

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib.patches import Rectangle, Circle     # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
JOB = os.path.join(HERE, 'job')
PX = 0.1


def main():
    lay = json.load(open(os.path.join(JOB, 'layout.json')))
    build = json.load(open(os.path.join(HERE, 'nc', 'keystone_build.json')))
    chk = json.load(open(os.path.join(HERE, 'nc', 'keystone_check.json')))
    W, L, T = lay['block']
    s = np.load(os.path.join(JOB, 'sim.npz'))
    inside = np.isfinite(s['plain_top'])
    groove = np.isfinite(s['real_bot']) & (s['real_bot'] - s['plain_bot'] > 0.05)
    hole = json.load(open(lay['holes_file']))[0]
    cyl = [f for f in hole['faces'] if f['kind'] == 'cyl'][0]
    cone = [f for f in hole['faces'] if f['kind'] == 'cone'][0]
    tx, ty = build['touch_off']
    xs = (np.arange(inside.shape[0]) + 0.5) * PX
    ys = (np.arange(inside.shape[1]) + 0.5) * PX
    fig, axs = plt.subplots(1, 4, figsize=(17, 7.4), gridspec_kw=dict(width_ratios=[1, 1, 0.8, 0.8]))
    for ax, side in zip(axs[:2], ('top', 'bottom')):
        fx = (lambda x: x) if side == 'top' else (lambda x: W - x)
        ax.add_patch(Rectangle((0, 0), W, L, fc='#e8d3a8', ec='#7a5a2a', lw=1.5))
        Xg = fx(xs)
        order = np.argsort(Xg)
        z = (s['plain_top'] if side == 'top' else -s['plain_bot'])
        zz = np.where(inside, z, np.nan)[order, :]
        ax.contourf(Xg[order], ys, zz.T, levels=12, cmap='copper', alpha=0.9)
        ax.contour(Xg[order], ys, inside[order, :].T.astype(float), levels=[0.5], colors='k', linewidths=1.0)
        if side == 'bottom':
            ax.contour(Xg[order], ys, groove[order, :].T.astype(float), levels=[0.5], colors='#0a3d91', linewidths=0.5)
        ax.add_patch(Circle((fx(cyl['x']), cyl['y']), (cone['d_top'] if side == 'bottom' else cyl['d']) / 2, fc='white', ec='k', lw=0.8))
        ax.add_patch(Rectangle((-8, -8), 8, L * 0.75 + 8, fc='#888', ec='k'))
        ax.add_patch(Rectangle((-8, -8), W + 8, 8, fc='#888', ec='k'))
        ax.text(-4, L * 0.4, 'L bracket', rotation=90, ha='center', va='center', fontsize=7, color='w')
        ax.add_patch(Rectangle((W + 0.5, L / 2 - 8), 15, 16, fc='#c33', ec='k', alpha=0.85))
        ax.add_patch(Rectangle((W / 2 - 8, L + 0.5), 16, 15, fc='#c33', ec='k', alpha=0.85))
        ax.text(W + 8, L / 2, 'LOW\nclamp', ha='center', va='center', fontsize=7, color='w')
        ax.text(W / 2, L + 8, 'LOW clamp', ha='center', va='center', fontsize=7, color='w')
        ax.plot([0], [0], 'o', ms=11, mfc='none', mec='b', mew=2)
        ax.annotate('XY0\nfront-left', (0, 0), (2, -13), color='b', fontsize=8)
        ax.plot([tx], [ty], 'x', ms=10, mec='r', mew=2.5)
        ax.annotate('Z0 touch-off\nX%.1f Y%.1f' % (tx, ty), (tx, ty), (tx + 3, ty + 4), color='r', fontsize=7)
        title = ('SIDE 1 (TOP): the inside up, Z0 raw top\n%s, T20 only' % 'keystone_1_TOP_inside_up.cnc' if side == 'top' else
                 'SIDE 2 (BOTTOM): turned like a page, outer face up\nZ0 on the raw underside; blue: the star chart')
        ax.set_title(title, fontsize=9)
        ax.set_xlim(-12, W + 20)
        ax.set_ylim(-16, L + 20)
        ax.set_aspect('equal')
        ax.set_xlabel('X mm')
        ax.set_ylabel('Y mm (front edge at the bottom)')
    zt, zb = s['z_top'], s['z_bot_with']
    d1 = np.where(np.isfinite(s['real_top']), zt - s['real_top'], np.nan)
    d2 = np.where(np.isfinite(s['real_bot']), s['real_bot'] - zb, np.nan)
    for ax, d, t in ((axs[2], d1, 'side 1 cut vs STEP\n(red: wood left, blue: cut past)'),
                     (axs[3], d2, 'side 2 cut vs STEP, drawn in side 1\'s X\n(blue: the star chart, planned 0.3 deeper)')):
        im = ax.imshow(np.clip(d, -0.4, 0.4).T, origin='lower', extent=[0, W, 0, L], cmap='RdBu_r', vmin=-0.4, vmax=0.4)
        ax.set_title(t, fontsize=9)
        ax.set_aspect('equal')
        plt.colorbar(im, ax=ax, fraction=0.05, label='mm')
    t1 = build[ 'keystone_1_TOP_inside_up.cnc']['minutes']
    t2 = build['keystone_2_BOTTOM_face_up_with_star_chart.cnc']['minutes']
    t3 = build['keystone_2_BOTTOM_face_up_no_star_chart.cnc']['minutes']
    fig.suptitle('KEYSTONE COVER, oak blank %g x %g x %g (X across x Y long x thick), long side along Y. Width %g to 0.1 (the page turn mirrors X '
                 'about it), length %g to %g, thickness %g to 0.2 or rebuild.\nTape under the whole blank, LOW edge clamps only '
                 '(under %.1f over the bed within 7 mm): the facing runs 3.7 past the sides and 5.6 past the ends. No tabs. '
                 'Times: side 1 %.0f min; side 2 %.0f min with the star chart, %.0f without. Check: %s'
                 % (W, L, T, W, L, L + 5, T, T - 1.0, t1, t2, t3, 'no problems' if not chk['problems'] else '%d problems' % len(chk['problems'])),
                 fontsize=9)
    fig.tight_layout()
    out = os.path.join(HERE, 'keystone_sheet.png')
    fig.savefig(out, dpi=120)
    print('wrote', out)


if __name__ == '__main__':
    main()
