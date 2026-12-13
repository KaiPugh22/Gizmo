import sys, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
f = sys.argv[1]; d = np.load(f); T, B, zx, zn = d['T'], d['B'], d['pzmax'], d['pzmin']; xc, yc = d['xc'], d['yc']
inp = zx > -1e8; solid = T > B + 1e-3
ext = [xc[0], xc[-1], yc[0], yc[-1]]
fig, ax = plt.subplots(1, 6, figsize=(30, 16))
def show(a, i, t, v=None, cmap='viridis'):
    im = ax[i].imshow(a, origin='lower', extent=ext, cmap=cmap, vmin=None if v is None else -v, vmax=None if v is None else v)
    ax[i].set_title(t); plt.colorbar(im, ax=ax[i], shrink=0.5); ax[i].grid(alpha=.3)
show(np.where(inp, zx, np.nan), 0, 'part top z (STEP)')
show(np.where(inp, zn, np.nan), 1, 'part bottom z (STEP)')
show(np.where(solid, T, np.nan), 2, 'sim top z')
show(np.where(solid, B, np.nan), 3, 'sim bottom z')
dt = np.where(inp & solid, T - zx, np.where(inp & ~solid, -9, np.where(solid, 9, np.nan)))
show(dt, 4, 'top: sim - part (red=wood left, blue=overcut)', 2, 'coolwarm')
db = np.where(inp & solid, zn - B, np.where(inp & ~solid, -9, np.where(solid, 9, np.nan)))
show(db, 5, 'bottom: part - sim (red=wood left, blue=overcut)', 2, 'coolwarm')
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=60)
