"""Before/after pictures of the clips (gaze venv: matplotlib).  -> hoops_upper.png, hoops_lower.png, sections.png"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, meshlib as ml, render as R
from scipy.spatial import cKDTree
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
NEW = {q: os.path.join(OUT, '%s_lid_strong.stl' % q) for q in ('upper', 'lower')}
OLD = {q: os.path.join(OUT, 'build', '%s_lid_world_v66.stl' % q) for q in ('upper', 'lower')}
GREY, ORANGE = (0.72, 0.74, 0.78), (0.96, 0.55, 0.2)
def coloured(new, old):
    Po, _ = ml.sample(old, 0.05); t = cKDTree(Po)
    C = new.mean(1); d = t.query(C)[0]
    return [(new[d <= 0.03], GREY), (new[d > 0.03], ORANGE)]
VIEWS = {  # lid: [(title, side, az, el)]
 'upper': [('-x clip, from outboard and above', -1, 200, 30), ('-x clip, from below', -1, 160, -35),
           ('+x clip and crank, from outboard and above', 1, -20, 30), ('+x clip, from below', 1, 20, -35)],
 'lower': [('-x clip, from outboard and above', -1, 200, 30), ('-x clip, from below', -1, 160, -35),
           ('+x clip and sleeve, from outboard and above', 1, -20, 30), ('+x clip and sleeve, from below', 1, 20, -35)],
}
for q in ('upper', 'lower'):
    old, new = ml.read(OLD[q]), ml.read(NEW[q])
    newc = coloured(new, old)
    fig, axs = plt.subplots(2, 4, figsize=(22, 11))
    for c, (title, side, az, el) in enumerate(VIEWS[q]):
        M = R.look(az, el)
        def near(T): return T[(side * T[:, :, 0].mean(1) > 19.5) & (np.linalg.norm(T.mean(1)[:, 1:], axis=1) < 14)]
        Pn = near(new).reshape(-1, 3) @ M.T
        box = (Pn[:, 0].min() - 0.8, Pn[:, 0].max() + 0.8, Pn[:, 1].min() - 0.8, Pn[:, 1].max() + 0.8)
        for r, items in enumerate(([(near(old), GREY)], [(near(T), col) for T, col in newc])):
            img = R.raster(items, M, box, px=520)
            ax = axs[r, c]; ax.imshow(img); ax.axis('off')
            ax.set_title(('v66 (now)  ' if r == 0 else 'strong (new, orange = added)  ') + title, fontsize=10)
    fig.suptitle('%s lid: the clips on the gimbal, before (top) and after (bottom)' % q.capitalize(), fontsize=14)
    plt.tight_layout(); plt.savefig(os.path.join(OUT, 'hoops_%s.png' % q), dpi=80); plt.close(fig)
    print('hoops', q, flush=True)
# sections
S = np.load(os.path.join(OUT, 'build', 'secpics.npz'))
keys = sorted(set(k.rsplit('|', 1)[0] for k in S.files if not k.endswith('|A')))
clips = ['upper -x ear', 'upper +x ear', 'lower -x clip', 'lower +x clip']
fig, axs = plt.subplots(4, 6, figsize=(24, 15))
for r, c in enumerate(clips):
    psis = sorted(set(int(k.split('|')[1]) for k in keys if k.startswith(c + '|')), key=lambda p: (abs(p), p))
    for j, psi in enumerate(psis[:6]):
        ax = axs[r, j]
        for tag, col, z in (('new', ORANGE, 1), ('v66', (0.35, 0.45, 0.65), 2)):
            T = S['%s|%d|%s' % (c, psi, tag)]
            for tri in T:
                ax.fill(tri[:, 0], tri[:, 1], color=col, lw=0, zorder=z)
        a0, a1 = float(S['%s|%d|v66|A' % (c, psi)][0]), float(S['%s|%d|new|A' % (c, psi)][0])
        ax.set_title('%s, %d deg from the slot\n%.1f -> %.1f mm2 (x%.1f)' % (c, psi, a0, a1, a1 / a0 if a0 else 0), fontsize=9)
        ax.set_aspect('equal'); ax.set_xlabel('x (mm, along the pivot)', fontsize=8); ax.set_ylabel('distance from the pivot axis (mm)', fontsize=8)
        ax.tick_params(labelsize=7); ax.grid(alpha=0.3)
    for j in range(len(psis), 6): axs[r, j].axis('off')
fig.suptitle('Cuts through each clip in a plane through the pivot axis, at angles round the hoop from the slot. Blue: v66 (now); orange: material added. +-180 is the back of the clip (the band side).', fontsize=12)
plt.tight_layout(); plt.savefig(os.path.join(OUT, 'sections.png'), dpi=75); plt.close(fig)
print('sections done')
