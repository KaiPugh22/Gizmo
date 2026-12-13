"""held.py state.npy out.npz : is each part joined to the frame by wood at least t thick, for several t;
and how much of the 0..0.5 mm band just outside each part is thinner than 0.05."""
import sys, numpy as np
from scipy import ndimage
T, B = np.load(sys.argv[1]); d = np.load(sys.argv[2]); pid = d['partid']
th = np.where(T > B, T - B, 0)
far = ~ndimage.binary_dilation(pid > 0, iterations=10)
for t in (0.005, 0.05, 0.3, 1.0, 2.0):
    sol = th >= t
    lab, n = ndimage.label(sol)
    fr = set(np.unique(lab[far & sol])) - {0}
    print('  joined by wood >= %.3f:' % t, {pi: bool((set(np.unique(lab[(pid == pi) & sol])) - {0}) & fr) for pi in (1, 2)})
dist = ndimage.distance_transform_edt(pid == 0) * 0.1
for a, b in ((0.0, 0.5), (0.5, 1.0), (1.0, 2.0)):
    band = (dist > a) & (dist <= b)
    print('  band %.1f-%.1f mm outside the parts: %.0f%% thinner than 0.05, %.0f%% thinner than 2' % (a, b, 100 * (th[band] < 0.05).mean(), 100 * (th[band] < 2).mean()))
