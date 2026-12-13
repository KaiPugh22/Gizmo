"""Review: simulate one posted program. usage: run_sim.py file.cnc SX SY PLATE out.npz"""
import sys, math, time, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__file__))
from gsim import parse, Stock
path, sx, sy, plate, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
mv = parse(path)
st = Stock(sx, sy, 0.0, -plate, g=float(sys.argv[6]) if len(sys.argv) > 6 else 0.025)
rec = []
t = time.time()
for m in mv:
    if m['kind'] not in ('G0', 'G1', 'G2', 'G3'):
        continue
    a, b = m['a'], m['b']
    v, d = st.sweep(a, b)
    L = math.dist(a[:2], b[:2]); Lz = abs(b[2] - a[2])
    rec.append((m['line'], int(m['kind'][1]), m['F'] or 0, L, Lz, a[0], a[1], a[2], b[0], b[1], b[2], v, d, st.dmin))
print('moves', len(rec), 'sec', round(time.time() - t, 1))
np.savez_compressed(out, h=st.h, xs=st.xs, ys=st.ys, rec=np.array(rec))
