"""Picture of each lid as it prints, coloured by face, with every support contact (from the G-code) in red.
    ~/.local/share/crown-gaze-venv/bin/python -I make_picture.py      (after check_gcode.py) -> Lids_supports.png"""
import os, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
HERE = os.path.dirname(os.path.abspath(__file__)); d = np.load(os.path.join(HERE, 'build', 'contacts.npz'), allow_pickle=True)
COL = {'outer': '#7fb3e6', 'lead': '#f28e2b', 'trail': '#edc948', 'inner': '#bab0ac', 'ear': '#79706e', 'foot': '#59a14f'}
NAME = {'outer': 'outer face (shows)', 'lead': 'leading edge (shows)', 'trail': 'trailing edge', 'inner': 'inner face (hidden)',
        'ear': 'ears, clips, crank (hidden)', 'foot': 'print-only pad (cut off)'}
fig = plt.figure(figsize=(16, 12))
k = 1
for n in ['upper_lid', 'lower_lid']:
    T = d[n + '_tris']; cls = d[n + '_cls']; U = d[n + '_under']; uc = d[n + '_under_class']
    lo = T.reshape(-1, 3).min(0); T = T - lo; U = U - lo
    L = np.array([0.3, -0.5, 0.8]); L /= np.linalg.norm(L)
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-30
    sh = 0.55 + 0.45 * np.abs(N @ L)
    base = np.array([matplotlib.colors.to_rgb(COL[c]) for c in cls]) * sh[:, None]
    vis = sum(int((uc == c).sum()) for c in ('outer', 'lead'))
    for el, az, title in [(35, -65, 'from above and in front: the faces that show'), (-35, -65, 'from below: where support touches')]:
        ax = fig.add_subplot(2, 2, k, projection='3d'); k += 1
        ax.add_collection3d(Poly3DCollection(T, facecolors=np.clip(base, 0, 1), edgecolor='none', alpha=1.0 if el > 0 else 0.55))
        if el < 0 and len(U): ax.scatter(U[:, 0], U[:, 1], U[:, 2], s=1.5, c='red', depthshade=False)
        ext = T.reshape(-1, 3).max(0); m = ext.max()
        ax.set_xlim(0, m); ax.set_ylim(-(m - ext[1]) / 2, ext[1] + (m - ext[1]) / 2); ax.set_zlim(0, m * 0.6); ax.set_box_aspect((1, 1, 0.6), zoom=1.45)
        ax.view_init(el, az); ax.set_axis_off()
        cnt = ', '.join('%s %d' % (c, int((uc == c).sum())) for c in ('inner', 'ear') if (uc == c).any())
        ax.set_title('%s  -  %s\n%s' % (n.replace('_', ' '), title, ('support contact points: %s; on faces that show: %d' % (cnt, vis)) if el < 0 else
                     'bed is z = 0, +Y (back) is the trailing edge'), fontsize=10)
handles = [matplotlib.patches.Patch(color=COL[c], label=NAME[c]) for c in COL] + \
          [matplotlib.lines.Line2D([], [], marker='o', ls='', color='red', label='support contact (from the G-code)')]
fig.legend(handles=handles, loc='lower center', ncol=4, fontsize=10, frameon=False)
fig.suptitle('Eyelids, clean reprint (lids_1210): pose and support contact, 0.08 mm, normal snug support, build plate only', fontsize=12)
plt.tight_layout(rect=(0, 0.05, 1, 0.96)); plt.savefig(os.path.join(HERE, 'Lids_supports.png'), dpi=90)
print('wrote Lids_supports.png')
