"""
The sheet picture for one wing-mount program, from the simulated height map mount_check.py saves (run by mount_nc.py
with the gaze venv's matplotlib). Shows the blank, the parts as the posted program leaves them, the zero, the clamp
bands and the flare tips.

    ~/.local/share/crown-gaze-venv/bin/python -I mount_sheet.py nc/.sheet_<name>.npz
"""
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                     # noqa: E402
import numpy as np                                  # noqa: E402
from matplotlib.patches import Rectangle            # noqa: E402


def main(fn):
    d = np.load(fn, allow_pickle=True)
    top, px = d['top'], float(d['px'])
    Wb, Lb, T = d['blank']
    clamp, gap, edge = float(d['clamp']), float(d['gap']), float(d['edge'])
    fig, ax = plt.subplots(figsize=(7.5, 7.5 * Lb / Wb * 0.9 + 1.2))
    from matplotlib.colors import ListedColormap
    depth = -top
    cls = np.full(top.shape, 4)                                # 4: some other depth
    cls[depth < 0.05] = 0                                      # full height: the block, the frame
    cls[np.abs(depth - (T - 2.0)) < 0.06] = 1                  # the 2.0 web
    cls[np.abs(depth - (T - 1.0)) < 0.06] = 2                  # the channel's floor before the freeing laps
    cls[top <= -T + 1e-3] = 3                                  # cut through
    cmap = ListedColormap([(0.35, 0.36, 0.40), (0.55, 0.68, 0.85), (0.93, 0.80, 0.60), (1, 1, 1), (0.7, 0.7, 0.7)])
    ax.imshow(cls.T, origin='lower', extent=(-px / 2, Wb + px / 2, -px / 2, Lb + px / 2), cmap=cmap, vmin=-0.5, vmax=4.5,
              interpolation='nearest')
    ax.add_patch(Rectangle((0, 0), Wb, Lb, fill=False, lw=1.5, ec='k'))
    for y0, yg in ((0, clamp), (Lb - clamp, Lb - clamp - gap)):
        ax.add_patch(Rectangle((0, y0), Wb, clamp, fc='none', ec=(0.1, 0.75, 0.2), hatch='///', lw=0.8))
        ax.text(Wb / 2, y0 + clamp / 2, 'clamp toes here, %g in at most, under 8 tall' % clamp, ha='center', va='center',
                fontsize=7, color=(0, 0.3, 0), bbox=dict(fc='white', ec='none', alpha=0.85, pad=1))
        ax.add_patch(Rectangle((0, yg), Wb, gap, fc=(1, 0.85, 0.85), ec=(0.8, 0.2, 0.2), lw=0.5, ls='--', alpha=0.6))
    ax.text(Wb + 0.5, clamp + gap / 2, '%g clear:\nno cut' % gap, va='center', fontsize=6, color=(0.7, 0.1, 0.1))
    for ol, bl, nm in zip(d['outlines'], d['blocks'], d['names']):
        o = np.vstack([ol, ol[:1]])
        ax.plot(o[:, 0], o[:, 1], color=(0.1, 0.25, 0.7), lw=0.8)
        b = np.vstack([bl, bl[:1]])
        ax.plot(b[:, 0], b[:, 1], color=(0.1, 0.25, 0.7), lw=0.5, ls='--')
        c = ol.min(0) + np.ptp(ol, 0) / 2
        ax.text(c[0], ol[:, 1].min() - 1.2, str(nm), ha='center', va='top', fontsize=8, color=(0.1, 0.25, 0.7))
    for t in d['tips']:
        c = (t[:2] + t[2:]) / 2
        ax.add_patch(plt.Circle(c, 1.5, fill=False, ec='r', lw=0.8))
    ax.annotate('flare 0.8 tip', xy=(d['tips'][0][0], d['tips'][0][1]), xytext=(4, 6), textcoords='offset points',
                fontsize=7, color='r')
    ax.plot([0], [0], 'o', color='r', ms=7)
    ax.annotate('X0 Y0 (front-left corner)\nZ0 = top of the plate', xy=(0, 0), xytext=(3, 3), textcoords='offset points',
                fontsize=8, color='r')
    ax.annotate('', xy=(8, -3), xytext=(0, -3), arrowprops=dict(arrowstyle='->'), annotation_clip=False)
    ax.text(8.5, -3, 'X', va='center', fontsize=8)
    ax.annotate('', xy=(-3, 8), xytext=(-3, 0), arrowprops=dict(arrowstyle='->'), annotation_clip=False)
    ax.text(-3, 8.8, 'Y', ha='center', fontsize=8)
    ax.set_xlim(-5, Wb + 6)
    ax.set_ylim(-5, Lb + 2)
    ax.set_aspect('equal')
    ax.set_title(str(d['title']) + '\nsimulated from the posted file: white = cut through, dark grey = full height, blue = '
                 'the 2.0 web\ntan = the channel outer band, 1.0 of waste left joined to the frame\npink = %g kept clear of the clamp toes. '
                 'Tape under the blank; cuts stay %.0f inside\nthe left and right edges' % (gap, edge), fontsize=8)
    ax.tick_params(labelsize=7)
    fig.tight_layout()
    fig.savefig(str(d['png']), dpi=130)


if __name__ == '__main__':
    main(sys.argv[1])
