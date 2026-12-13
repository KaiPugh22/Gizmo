"""
Before / after picture for the outboard what-if, in the style of hardware/audit_2026-12-10/wing_view.png. Dumps both
wings' surface points for WINGS_OUT = 0 and the amount given, then draws, wings folded: both eyes open for a typical
face (62 mm, 48 below the band) and for the hardest face in the range (72 mm, 38 below, 3 mm further forward), and a
slice from above at eye height.

    ~/.local/share/crown-gaze-venv/bin/python -I whatif/view_picture.py 8   (matplotlib; the dumps run in crown-cad)
"""
import os
import subprocess
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse
from scipy.ndimage import binary_closing

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.expanduser('~/.local/share/crown-cad/bin/python')
AMT = float(sys.argv[1]) if len(sys.argv) > 1 else 8.0

DUMP = r'''
import os, sys, numpy as np
W = %r
sys.path.insert(0, W); sys.path.insert(0, os.path.join(W, 'tools'))
import wings as Wg, wings_check as C
from mesh import triangles
A = Wg.Parts(); L = Wg.LeftParts(A); out = {}
for side, P in (('R', A), ('L', L)):
    for k, v in P.crown(0.0).items():
        out['%%s|%%s' %% (side, k)] = C.surface_points(triangles(v, 0.12)[0], 0.4).astype(np.float32)
np.savez_compressed(sys.argv[1], **out)
''' % os.path.join(HERE, '..')


def dump(amt):
    fn = os.path.join(HERE, 'pts_out%g.npz' % amt)
    if not os.path.exists(fn):
        env = dict(os.environ, WINGS_OUT=str(amt))
        subprocess.run([PY, '-I', '-c', DUMP, fn], check=True, env=env)
    return dict(np.load(fn))


GROUPS = [('blades', '#c9ced6', lambda k: k.startswith('blade')),
          ('fan head', '#b98a56', lambda k: k in ('block', 'cap', 'sector', 'spread_servo', 'rack_plate', 'pinion16',
                                                  'carriage_bolts', 'head_screws', 'rear_spacer') or
           k.startswith(('cassette', 'cam_', 'follower', 'column', 'pivot'))),
          ('base: plate, turntable, swing servo, oak cap', '#6f7783',
           lambda k: k in ('base_frame', 'leaf', 'swing_servo', 'pinion24', 'cap_servo', 'leaf_screws') or k.startswith('turntable')),
          ('hanger (the 10 mm mount)', '#4f78c4', lambda k: k in ('side_plate', 'pad_plate') or k.startswith('hanger'))]
RES, AZ, EL = 0.5, (-70, 70), (-50, 50)
NW, NH = int((AZ[1] - AZ[0]) / RES), int((EL[1] - EL[0]) / RES)
yy, xx = np.mgrid[-5:6, -5:6]
DISK = (xx ** 2 + yy ** 2) <= 25


def mask(D, eye):
    m = np.zeros((NH, NW), bool)
    for key, P in D.items():
        v = P - eye
        f = v[:, 1] > 3
        az = np.degrees(np.arctan2(v[f, 0], v[f, 1]))
        el = np.degrees(np.arctan2(v[f, 2], np.hypot(v[f, 0], v[f, 1])))
        ix = ((az - AZ[0]) / RES).astype(int)
        iy = ((el - EL[0]) / RES).astype(int)
        ok = (ix >= 0) & (ix < NW) & (iy >= 0) & (iy < NH)
        if not ok.any():
            continue
        g = np.zeros((NH, NW), bool)
        g[iy[ok], ix[ok]] = True
        m |= binary_closing(np.pad(g, 6), DISK)[6:-6, 6:-6]
    return m


def window(m):
    x0, x1 = int((-35 - AZ[0]) / RES), int((35 - AZ[0]) / RES)
    y0, y1 = int((-15 - EL[0]) / RES), int((35 - EL[0]) / RES)
    return m[y0:y1, x0:x1]


def dress(ax, title):
    ax.add_patch(Rectangle((-35, -15), 70, 50, fill=False, ls='--', lw=1.4, ec='#c0392b'))
    ax.plot([0], [0], marker='+', ms=22, mew=2.5, color='#c0392b')
    ax.set_title(title, fontsize=12)
    ax.set_xlabel('to your left  <   degrees   >  to your right', fontsize=9)
    ax.set_ylabel('down  <  degrees  >  up', fontsize=9)
    ax.set_xticks(range(-60, 61, 20))
    ax.set_yticks(range(-40, 41, 20))


def both_eyes(ax, D, sp, below, y, title):
    L = mask(D, np.array([-sp / 2, y, -below]))
    R = mask(D, np.array([sp / 2, y, -below]))
    img = np.ones((NH, NW, 3))
    img[L ^ R] = matplotlib.colors.to_rgb('#f2cf8a')
    img[L & R] = matplotlib.colors.to_rgb('#5a2a2a')
    ax.imshow(img, origin='lower', extent=(AZ[0], AZ[1], EL[0], EL[1]), interpolation='nearest')
    n, o = window(L & R).mean(), window(L ^ R).mean()
    dress(ax, title)
    hs = [Rectangle((0, 0), 1, 1, fc=c, ec='k', lw=0.4) for c in ('#ffffff', '#f2cf8a', '#5a2a2a')]
    ax.legend(hs, ['both eyes see it (%.0f%%)' % (100 * (1 - n - o)), 'one eye only (%.0f%%)' % (100 * o),
                   'neither eye (%.0f%%)' % (100 * n)], loc='lower right', fontsize=9, framealpha=0.95)


def top_slice(ax, D, title, eyes):
    for name, col, f in GROUPS:
        P = [v for k, v in D.items() if f(k.split('|')[1])]
        if not P:
            continue
        P = np.concatenate(P)
        s = P[np.abs(P[:, 2] + 48) < 8]
        ax.scatter(s[:, 0], s[:, 1], s=0.5, color=col, lw=0, rasterized=True)
    g0 = (1 - (48 / 130) ** 3) ** (1 / 3)
    ax.add_patch(Ellipse((0, 0), 2 * 78.0 / g0, 2 * 99.0 / g0, fc='#f3e3d3', ec='#b08968', lw=1.2, zorder=0))
    for ex, c in eyes:
        ax.plot(ex, 88, 'o', ms=7, color=c)
        ax.plot([ex, ex], [88, 210], '-', color=c, lw=0.8)
    ax.set_xlim(-110, 110)
    ax.set_ylim(60, 200)
    ax.set_aspect('equal')
    ax.set_title(title, fontsize=12)
    ax.set_xlabel('your left  <   mm   >  your right', fontsize=9)


def main():
    D0, D1 = dump(0.0), dump(AMT)
    fig = plt.figure(figsize=(15.5, 17), dpi=105)
    gs = fig.add_gridspec(3, 2, hspace=0.32, wspace=0.14)
    for c, (D, tag) in enumerate(((D0, 'AS DESIGNED'), (D1, '%g MM FURTHER OUT' % AMT))):
        both_eyes(fig.add_subplot(gs[0, c]), D, 62, 48, 88, '%s, typical face (62 apart, 48 below)' % tag)
        both_eyes(fig.add_subplot(gs[1, c]), D, 72, 38, 91, '%s, hardest face (72 apart, 38 below)' % tag)
        top_slice(fig.add_subplot(gs[2, c]), D, '%s, from above at eye height' % tag,
                  [(-31, 'k'), (31, 'k'), (-36, '#c0392b'), (36, '#c0392b'), (-27, '#2c7fb8'), (27, '#2c7fb8')])
    fig.suptitle('Wings folded: what the bases hide, as designed and %g mm further out. Dashed box: the middle of your view;\n'
                 'black dots: the head model\'s eyes (62 apart), red: wide-set (72), blue: close-set (54)' % AMT, fontsize=14, y=0.94)
    fn = os.path.join(HERE, '..', 'docs', 'wing-view-out%g.png' % AMT)
    fig.savefig(fn, bbox_inches='tight', facecolor='white')
    print(fn)


if __name__ == '__main__':
    main()
