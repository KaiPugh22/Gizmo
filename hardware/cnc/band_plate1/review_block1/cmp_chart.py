"""Compare the star-chart program (2b) with the reviewed 82 x 91 build: every feed-move endpoint, shifted by the
parts' move (+5.65 X, +16.75 Y in the bottom frame), should match."""
import re, sys, numpy as np
from scipy.spatial import cKDTree
W = re.compile(r'([GXYZF])(-?\d*\.?\d+)')
def pts(p):
    st = dict(g=0, x=None, y=None, z=None); out = []
    for l in open(p):
        b = re.sub(r'\(.*?\)', '', l).upper()
        for k, v in W.findall(b):
            if k == 'G' and int(float(v)) in (0, 1, 2, 3): st['g'] = int(float(v))
        w = {k: float(v) for k, v in W.findall(b) if k in 'XYZ'}
        if not w: continue
        st.update({k.lower(): v for k, v in w.items()})
        out.append((st['g'], st['x'], st['y'], st['z']))
    return out
a = sys.argv[1]; b = sys.argv[2]; sx, sy = float(sys.argv[3]), float(sys.argv[4])
A = [p for p in pts(a) if None not in p]; B = [p for p in pts(b) if None not in p]
for g in (1, 0):
    PA = np.array([p[1:] for p in A if p[0] == g]) + [sx, sy, 0]; PB = np.array([p[1:] for p in B if p[0] == g])
    d1 = cKDTree(PB).query(PA)[0]; d2 = cKDTree(PA).query(PB)[0]
    print('G%d: old %d new %d; old->new max %.4f p99 %.4f (n>0.01: %d); new->old max %.4f (n>0.01: %d)' % (
        g, len(PA), len(PB), d1.max(), np.percentile(d1, 99), (d1 > 0.01).sum(), d2.max(), (d2 > 0.01).sum()))
    if g == 1:
        lo = PB[d2 > 0.01]
        if len(lo): print('  new points not in old, first:', lo[:5].round(3))
