import re, sys, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
D = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/block1/nc/caps_72/'
H = np.load('/private/tmp/claude-501/s/983004606397/scratchpad/caps72/redo/top_pre_27469.npy')
W, L = 72.6, 105.0
def segs(path, zmax):
    out = {}; mode = 0; pos = [0, 0, 50]; tool = None
    for s in open(path):
        c = re.sub(r'\(.*?\)', '', s).upper()
        m = re.match(r'\s*T(\d+)M6', c)
        if m: tool = int(m.group(1)); continue
        for g in re.findall(r'G(\d+)', c):
            if int(g) in (0, 1, 2, 3): mode = int(g)
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZ])([-+]?\d*\.?\d+)', c))
        if not w: continue
        new = [w.get(k, pos[j]) for j, k in enumerate('XYZ')]
        if mode in (1, 2, 3) and new[2] < zmax and pos[2] < zmax + 5:
            out.setdefault(tool, []).append([(pos[0], pos[1]), (new[0], new[1])])
        pos = new
    return out
s1 = segs(D + 'caps_1_TOP_backs_up_holes_and_outline_2026-12-12.cnc', -0.6)
s2 = segs(D + 'caps_2_BOTTOM_raw_side_up_faces_to_free_2026-12-12.cnc', -0.6)
fig, ax = plt.subplots(1, 2, figsize=(16, 11.5))
# panel 1
a = ax[0]
im = a.imshow(-H.T, origin='lower', extent=[0, W, 0, L], cmap='viridis_r', vmin=0, vmax=14)
a.add_collection(LineCollection(s1.get(20, []), colors='red', linewidths=0.6))
a.plot(0, 0, 'o', color='red', ms=10, clip_on=False); a.text(1, -4, 'X0 Y0 front-left', color='red', fontsize=10)
a.plot(36.3, 90, 'x', color='red', ms=14, mew=3); a.text(39, 90.5, 'Z0 touch-off\nX36.3 Y90', color='red', fontsize=10)
for (x, y) in [(22.6, 25.96), (22.6, 50.77), (58.79, 23.76), (58.79, 48.57)]:
    a.add_patch(plt.Circle((x, y), 2.6, fill=False, ec='white', lw=1.5, ls='--'))
[a.plot(x, y, 's', mfc='none', mec='black', ms=9, mew=1.5) for (x, y) in [(12.0, 23.7), (12.0, 48.5), (48.2, 25.9), (48.2, 50.7)]]
a.text(1, 72, 'black squares: where the 12-06 crashes\nmay have left pits, look first', fontsize=9)
a.axhspan(79, L, color='orange', alpha=0.18); a.text(3, 98, 'clamps only here, back of Y79', fontsize=9)
a.set_title('NOW: CAPS 1 (about 5 min) - carved BACKS UP, raw side on the tape\nred: still to cut - 4 bolt holes (white rings: look for a broken bit)\nand the outline round each cover, 3 tabs left', fontsize=11)
a.set_xlim(-3, W + 3); a.set_ylim(-6, L + 3); a.set_aspect('equal'); a.set_xlabel('X'); a.set_ylabel('Y (front edge at the bottom)')
plt.colorbar(im, ax=a, fraction=0.035, label='depth cut so far, mm')
# panel 2
b = ax[1]
b.add_patch(plt.Rectangle((0, 0), W, L, fc='#e8d9b5', ec='k'))
cols = {20: 'black', 3: 'blue', 2: 'magenta'}
for t, sg in s2.items():
    b.add_collection(LineCollection(sg, colors=cols.get(t, 'gray'), linewidths=0.4 if t == 2 else 0.6))
b.plot(0, 0, 'o', color='red', ms=10, clip_on=False); b.text(1, -4, 'X0 Y0 front-left as it lies', color='red', fontsize=10)
b.plot(36.3, 90, 'x', color='red', ms=14, mew=3); b.text(39, 90.5, 'Z0 touch-off\nX36.3 Y90', color='red', fontsize=10)
b.axhspan(79, L, color='orange', alpha=0.18); b.text(3, 98, 'clamps only here, back of Y79', fontsize=9)
b.set_title('THEN: CAPS 2 (about 40 min) - turned like a page, RAW SIDE UP\nfront edge stays at the front, right edge goes to the left; X must be 72.6\nblack T20 faces and outline, blue T3 countersinks, magenta T2 star chart', fontsize=11)
b.set_xlim(-3, W + 3); b.set_ylim(-6, L + 3); b.set_aspect('equal'); b.set_xlabel('X')
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=110)
print({k: len(v) for k, v in s1.items()}, {k: len(v) for k, v in s2.items()})
