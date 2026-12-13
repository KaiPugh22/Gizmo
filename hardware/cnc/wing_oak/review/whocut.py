"""whocut.py job bottomfile : for each section of the bottom page file, how much of the band 0.4..3.5 mm outside
the parts it leaves thinner than 2 mm and thinner than 0.1 (top frame), and the per-section thinnest wood there."""
import json, os, re, sys, numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsim import *
job, target = sys.argv[1], sys.argv[2]
lay = json.load(open(os.path.join(PKG, job, 'layout.json'))); W, Lg, Tk = lay['block']
M = Map(W, Lg); NC = os.path.join(PKG, 'nc', job)
d = np.load(os.path.join(HERE, 'out_%s.npz' % job)); pid = d['partid']
H = np.where(M.inblank, Tk, 0.0).astype(np.float32).ravel().copy(); L = np.zeros_like(H)
top = [f for f in os.listdir(NC) if f.endswith('_TOP.cnc')][0]
simulate(M, H, L, parse(os.path.join(NC, top)), 0, 0, Tk)
T2 = H.reshape(M.ny, M.nx)
Hb = np.where(M.inblank & (T2[:, ::-1] > 1e-3), 0.0, -100.0).astype(np.float32)
Lb = np.where(Hb > -50, -T2[:, ::-1], -100.0).astype(np.float32).ravel().copy(); Hb = Hb.ravel().copy()
dist = ndimage.distance_transform_edt(pid == 0) * D
band = (dist > 0.4) & (dist < 3.5) & M.inblank
src = open(os.path.join(NC, target)).read().splitlines()
secs = [(i + 1, l) for i, l in enumerate(src) if l.startswith('(') and 'safe entry' not in l and i > 8] + [(len(src) + 1, 'END')]
mv = parse(os.path.join(NC, target))
for (a, name), (b, _) in zip(secs[:-1], secs[1:]):
    part = [m for m in mv if a <= m.get('line', 0) < b]
    simulate(M, Hb, Lb, part, 0, 0, 0)
    Bt = -Hb.reshape(M.ny, M.nx)[:, ::-1]
    th = np.where(T2 > Bt, T2 - Bt, 0)[band]
    print('%6d %-70s band<2: %5.1f%%  <0.1: %5.1f%%  min %.2f' % (a, name[:70], 100 * (th < 2).mean(), 100 * (th < 0.1).mean(), th.min()))
