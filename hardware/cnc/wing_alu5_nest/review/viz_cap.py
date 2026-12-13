import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d = np.load('cmp_capR.npz')
fig, ax = plt.subplots(1, 3, figsize=(18, 9))
tb, sb, f = d['tgt_bot'], d['sbot'], d['f']
ax[0].imshow(np.where(f, tb + 5, np.nan).T, origin='lower', cmap='viridis'); ax[0].set_title('STEP underside height (z from bottom)')
ax[1].imshow(np.where(f, sb + 5, np.nan).T, origin='lower', cmap='viridis'); ax[1].set_title('sim underside height')
diff = np.where(f, (sb - tb), np.nan)
ax[2].imshow(diff.T, origin='lower', cmap='RdBu', vmin=-2, vmax=2); ax[2].set_title('sim - STEP (red=material left, blue=overcut)')
for a in ax: a.set_aspect('equal')
plt.savefig('cap_bottom_diff.png', dpi=70, bbox_inches='tight')
I, J = np.nonzero(d['under_bot']); print('undercut bottom cells index range', I.min(), I.max(), J.min(), J.max())
I, J = np.nonzero(d['over_bot']); print('overcut bottom cells index range', I.min(), I.max(), J.min(), J.max())
print('i0 j0', d['i0'], d['j0'])
