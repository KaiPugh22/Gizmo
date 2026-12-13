import sys, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
a = np.load(sys.argv[1]); d = np.load(sys.argv[2]); xc, yc = d['xc'], d['yc']; pid = d['partid']
T, B = a; th = np.where(T > B + 1e-3, T - B, np.nan)
fig, ax = plt.subplots(figsize=(7, 16))
im = ax.imshow(th, origin='lower', extent=[xc[0], xc[-1], yc[0], yc[-1]], cmap='turbo', vmin=0, vmax=6)
ax.contour(xc, yc, pid > 0, [0.5], colors='w', linewidths=0.6)
plt.colorbar(im, shrink=0.5, label='wood thickness mm (capped 6)'); ax.set_title(sys.argv[3]); ax.grid(alpha=.3)
plt.savefig(sys.argv[4], dpi=70, bbox_inches='tight')
