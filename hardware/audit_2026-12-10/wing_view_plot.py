import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse
from scipy.ndimage import binary_closing, binary_fill_holes

D = np.load('view_pts.npz')
EYE = {'left eye': np.array([-31.0, 88.0, -48.0]), 'right eye': np.array([31.0, 88.0, -48.0])}
GROUPS = [  # far to near, so near things draw on top
    ('blades',       '#c9ced6', lambda k: k.startswith('blade')),
    ('fan head (oak block, cams, servo)', '#b98a56', lambda k: k in ('block', 'cap', 'sector', 'spread_servo', 'rack_plate', 'pinion16', 'carriage_bolts', 'head_screws', 'rear_spacer') or k.startswith(('cassette', 'cam_', 'follower', 'column', 'pivot'))),
    ('base: plate, turntable, swing servo, oak cap', '#6f7783', lambda k: k in ('base_frame', 'leaf', 'swing_servo', 'pinion24', 'cap_servo', 'leaf_screws') or k.startswith('turntable')),
    ('hanger (the 10 mm mount)', '#4f78c4', lambda k: k in ('side_plate', 'pad_plate') or k.startswith('hanger')),
]
def group_of(k):
    for i, (_, _, f) in enumerate(GROUPS):
        if f(k): return i
    raise SystemExit('ungrouped ' + k)

RES = 0.5
AZ = (-70, 70); EL = (-50, 50)
W = int((AZ[1] - AZ[0]) / RES); H = int((EL[1] - EL[0]) / RES)
yy, xx = np.mgrid[-5:6, -5:6]; DISK = (xx ** 2 + yy ** 2) <= 5 ** 2

def masks(pose, eye):
    out = [np.zeros((H, W), bool) for _ in GROUPS]
    for key in D.files:
        p, side, k = key.split('|')
        if p != pose: continue
        v = D[key] - EYE[eye]
        f = v[:, 1] > 3
        az = np.degrees(np.arctan2(v[f, 0], v[f, 1])); el = np.degrees(np.arctan2(v[f, 2], np.hypot(v[f, 0], v[f, 1])))
        ix = ((az - AZ[0]) / RES).astype(int); iy = ((el - EL[0]) / RES).astype(int)
        ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
        g = np.zeros((H, W), bool); g[iy[ok], ix[ok]] = True
        out[group_of(k)] |= binary_closing(np.pad(g, 6), DISK)[6:-6, 6:-6]
    return out

def window(m):   # the scored window: az +-35, el -15..35
    x0, x1 = int((-35 - AZ[0]) / RES), int((35 - AZ[0]) / RES); y0, y1 = int((-15 - EL[0]) / RES), int((35 - EL[0]) / RES)
    return m[y0:y1, x0:x1]


def crown_scale(zh): return max(0.0, 1.0 - min(1.0, (abs(zh) / 130.0) ** 3)) ** (1 / 3)
fig = plt.figure(figsize=(15.5, 15.5), dpi=110)
gs = fig.add_gridspec(3, 2, height_ratios=[1, 1, 1.1], hspace=0.32, wspace=0.14)
EXT = (AZ[0], AZ[1], EL[0], EL[1])
def dress(ax, title):
    ax.add_patch(Rectangle((-35, -15), 70, 50, fill=False, ls='--', lw=1.4, ec='#c0392b'))
    ax.plot([0], [0], marker='+', ms=22, mew=2.5, color='#c0392b')
    ax.annotate('straight ahead', (0, 0), (5, 6), color='#c0392b', fontsize=11, textcoords='offset points')
    ax.set_title(title, fontsize=13)
    ax.set_xlabel('to your left  <   degrees   >  to your right', fontsize=10); ax.set_ylabel('down  <  degrees  >  up', fontsize=10)
    ax.set_xticks(range(-60, 61, 20)); ax.set_yticks(range(-40, 41, 20))
allm = {}
for pose in ('folded', 'spread'):
    for eye in ('left eye', 'right eye'):
        ms = masks(pose, eye); allm[(pose, eye)] = np.any(ms, axis=0)
        print(pose, eye, 'blocked in box %.1f%%  hanger alone %.1f%%' % (100 * window(allm[(pose, eye)]).mean(), 100 * window(ms[3]).mean()))
        if pose == 'folded':
            ax = fig.add_subplot(gs[0, 0 if eye == 'left eye' else 1])
            img = np.ones((H, W, 3))
            for (name, col, _), m in zip(GROUPS, ms): img[m] = matplotlib.colors.to_rgb(col)
            ax.imshow(img, origin='lower', extent=EXT, interpolation='nearest')
            dress(ax, 'Wings folded: your %s alone  (%.0f%% of the box blocked)' % (eye.upper(), 100 * window(allm[(pose, eye)]).mean()))
            if eye == 'left eye':
                hs = [Rectangle((0, 0), 1, 1, fc=col, ec='k', lw=0.4) for _, col, _ in GROUPS[::-1]]
                ax.legend(hs, [n for n, _, _ in GROUPS[::-1]], loc='lower right', fontsize=9, framealpha=0.95)
for c, pose in enumerate(('folded', 'spread')):
    L, R = allm[(pose, 'left eye')], allm[(pose, 'right eye')]
    img = np.ones((H, W, 3)); img[L ^ R] = matplotlib.colors.to_rgb('#f2cf8a'); img[L & R] = matplotlib.colors.to_rgb('#5a2a2a')
    ax = fig.add_subplot(gs[1, c]); ax.imshow(img, origin='lower', extent=EXT, interpolation='nearest')
    n, o = window(L & R).mean(), window(L ^ R).mean()
    print(pose, 'neither eye %.1f%%  one eye only %.1f%%  both eyes %.1f%%' % (100 * n, 100 * o, 100 * (1 - n - o)))
    dress(ax, 'Wings %s, BOTH eyes open, looking at something far away' % pose)
    hs = [Rectangle((0, 0), 1, 1, fc=col, ec='k', lw=0.4) for col in ('#ffffff', '#f2cf8a', '#5a2a2a')]
    ax.legend(hs, ['both eyes see it (%.0f%% of the box)' % (100 * (1 - n - o)), 'only one eye sees it: no depth (%.0f%%)' % (100 * o), 'neither eye sees it (%.0f%%)' % (100 * n)],
              loc='lower right', fontsize=9, framealpha=0.95)
axT = fig.add_subplot(gs[2, 0]); axS = fig.add_subplot(gs[2, 1])
for (name, col, f) in GROUPS:
    P = np.concatenate([D[k] for k in D.files if k.startswith('folded|') and f(k.split('|')[2])])
    s = P[np.abs(P[:, 2] + 48) < 6]
    axT.scatter(s[:, 0], s[:, 1], s=0.5, color=col, lw=0, rasterized=True)
    s = P[(np.abs(P[:, 0] - 38) < 8)]
    axS.scatter(s[:, 1], s[:, 2], s=0.5, color=col, lw=0, rasterized=True)
g0 = crown_scale(48.0)
axT.add_patch(Ellipse((0, 0), 2 * 78.0 / g0, 2 * 99.0 / g0, fc='#f3e3d3', ec='#b08968', lw=1.2, zorder=0))
for e in EYE.values():
    axT.plot(*e[:2], 'o', ms=9, color='k')
    for a in (-35, 35):
        axT.plot([e[0], e[0] + 110 * np.sin(np.radians(a))], [e[1], e[1] + 110 * np.cos(np.radians(a))], '--', color='#c0392b', lw=1)
    axT.plot([e[0], e[0]], [e[1], e[1] + 120], '-', color='#c0392b', lw=1)
axT.set_xlim(-125, 125); axT.set_ylim(40, 215); axT.set_aspect('equal')
axT.set_title('From above, a slice at eye height (wings folded)', fontsize=13)
axT.set_xlabel('your left  <          mm          >  your right', fontsize=10); axT.set_ylabel('forward (mm)', fontsize=10)
axT.text(0, 58, 'your head\n(black dots: your eyes)', ha='center', fontsize=11, color='#7a5c44')
e = EYE['right eye']
zz = np.linspace(-92, 24, 80); axS.fill_betweenx(zz, 60, [99.0 * crown_scale(z + 48) / g0 for z in zz], color='#f3e3d3', zorder=0)
axS.plot([99.0 * crown_scale(z + 48) / g0 for z in zz], zz, color='#b08968', lw=1.2)
axS.plot(e[1], e[2], 'o', ms=9, color='k'); axS.annotate('your right eye', (e[1], e[2]), (-6, -38), textcoords='offset points', fontsize=11, ha='center', arrowprops=dict(arrowstyle='-', color='k', lw=0.8))
axS.plot([e[1], e[1] + 130], [e[2], e[2]], '-', color='#c0392b', lw=1)
for a in (-15, 35):
    axS.plot([e[1], e[1] + 130], [e[2], e[2] + 130 * np.tan(np.radians(a))], '--', color='#c0392b', lw=1)
axS.text(75, 8, 'your head', fontsize=11, color='#7a5c44')
axS.set_xlim(60, 215); axS.set_ylim(-95, 25); axS.set_aspect('equal')
axS.set_title('From your right, a slice through the right eye (wings folded)', fontsize=13)
axS.set_xlabel('forward (mm)', fontsize=10); axS.set_ylabel('up (mm); 0 is the headband', fontsize=10)
fig.suptitle('The wing bases hang 15 to 55 mm in front of your own eyes. Dashed red box: the middle of your view.', fontsize=15, y=0.925)
fig.savefig('wing_view.png', bbox_inches='tight', facecolor='white')
