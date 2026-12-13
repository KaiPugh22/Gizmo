import numpy as np, sys
sys.path.insert(0, '.')
import gsim as G
from scipy import ndimage as ndi
s = np.load('sim_state.npz'); top, bot, metal = s['top'], s['bot'], s['metal']
XX, YY, _ = G.blank()
th = np.clip(top - bot, 0, None) * metal
lab, n = ndi.label(th > 0.05)
sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1)) * 0.0025
frame = lab == (np.argmax(sizes) + 1)
# webs thinner than w: cells removed by an opening of diameter w
for w in (1.5, 2.0, 3.0):
    r = int(round(w / 2 / 0.05))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; disk = xx ** 2 + yy ** 2 <= r * r
    op = ndi.binary_opening(frame, structure=disk)
    thin = frame & ~op
    tl, tn = ndi.label(thin)
    big = []
    for i in range(1, tn + 1):
        m = tl == i
        a = m.sum() * 0.0025
        if a > 0.5:
            big.append((round(a, 2), round(XX[m].min(), 1), round(XX[m].max(), 1), round(YY[m].min(), 1), round(YY[m].max(), 1), round(float(th[m].min()), 2), round(float(th[m].max()), 2)))
    print('waste thinner than %.1f: %d pieces over 0.5 mm2' % (w, len(big)))
    for b in sorted(big, reverse=True)[:12]:
        print('   area, X range, Y range, thickness min/max', b)
# necks: does removing everything thinner than 1.5 split the frame?
r = 15; yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; disk = xx ** 2 + yy ** 2 <= r * r
op = ndi.binary_opening(frame, structure=disk)
l2, n2 = ndi.label(op); print('frame pieces after removing webs under 1.5:', n2, sorted((ndi.sum(np.ones_like(l2), l2, range(1, n2 + 1)) * 0.0025).round(1))[-5:])
# faced (thin) frame regions
print('frame thickness histogram', np.histogram(th[frame], bins=[0, 1, 2.9, 3.1, 3.5, 3.7, 4.9, 5.1])[0] * 0.0025)
