import json, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsim import *
job = sys.argv[1]
lay = json.load(open(os.path.join(PKG, job, 'layout.json'))); W, Lg, Tk = lay['block']
M = Map(W, Lg); NC = os.path.join(PKG, 'nc', job)
files = sorted(f for f in os.listdir(NC) if f.endswith('.cnc'))
order = [f for f in files if '_TOP' in f] + [f for f in files if 'BOTTOM_page' in f] + [f for f in files if 'engrave' in f] + [f for f in files if 'outline' in f]
H = np.where(M.inblank, Tk, 0.0).astype(np.float32).ravel().copy(); L = np.zeros_like(H); Hb = None
for fn in order:
    mv = parse(os.path.join(NC, fn))
    if '_TOP' in fn: res = simulate(M, H, L, mv, 0, 0, Tk)
    else:
        if Hb is None:
            T2 = H.reshape(M.ny, M.nx)
            Hb = np.where(M.inblank & (T2[:, ::-1] > 1e-3), 0.0, -100.0).astype(np.float32)
            Lb = np.where(Hb > -50, -T2[:, ::-1], -100.0).astype(np.float32).ravel().copy(); Hb = Hb.ravel().copy()
        res = simulate(M, Hb, Lb, mv, 0, 0, 0)
    # merge arc chords back to their line; load per line = total vol * F / (S * total length)
    per = {}
    for m, v, p, rb, c in res:
        if m['g'] == 0: continue
        a, b = np.array(m['a']), np.array(m['b']); ln = np.linalg.norm(b - a)
        e = per.setdefault(m['line'], [0, 0, m['F'], m['S'], m['tool'], 0])
        e[0] += v; e[1] += ln; e[5] = max(e[5], p)
    loads = [(ln_, v * F / (S * l) if l > 1e-6 and S > 0 else 0, v, l, F, S, t, dp) for ln_, (v, l, F, S, t, dp) in per.items() if v > 0.01]
    arr = np.array([x[1] for x in loads])
    big = [x for x in loads if x[1] > 1.2]
    print('%-32s moves cutting %5d  load>0.8: %4d  >1.2: %3d  >2: %2d  max %.2f' % (fn, len(arr), (arr > 0.8).sum(), (arr > 1.2).sum(), (arr > 2).sum(), arr.max()))
    for x in sorted(big, key=lambda x: -x[1])[:4]:
        print('     line %d load %.2f mm3/turn: %.2f mm3 over %.2f mm at F%g S%g T%d, %.1f deep' % x)
