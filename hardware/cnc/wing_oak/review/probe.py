"""probe.py job file line : wood around the tool just before that line (bottom frame for bottom files)."""
import json, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsim import *
job, target, line = sys.argv[1], sys.argv[2], int(sys.argv[3])
lay = json.load(open(os.path.join(PKG, job, 'layout.json'))); W, Lg, Tk = lay['block']
M = Map(W, Lg); NC = os.path.join(PKG, 'nc', job)
files = sorted(f for f in os.listdir(NC) if f.endswith('.cnc'))
order = [f for f in files if '_TOP' in f] + [f for f in files if 'BOTTOM_page' in f] + [f for f in files if 'engrave' in f] + [f for f in files if 'outline' in f]
H = np.where(M.inblank, Tk, 0.0).astype(np.float32).ravel().copy(); L = np.zeros_like(H)
Hb = Lb = None
for fn in order:
    mv = parse(os.path.join(NC, fn))
    stop = fn == target
    if stop: mv = [m for m in mv if m['line'] < line]
    if '_TOP' in fn: simulate(M, H, L, mv, 0, 0, Tk)
    else:
        if Hb is None:
            T2 = H.reshape(M.ny, M.nx)
            Hb = np.where(M.inblank & (T2[:, ::-1] > 1e-3), 0.0, -100.0).astype(np.float32).ravel().copy()
            Lb = np.where(Hb.reshape(M.ny, M.nx) > -50, -T2[:, ::-1], -100.0).astype(np.float32).ravel().copy()
        simulate(M, Hb, Lb, mv, 0, 0, 0)
    if stop: break
last = [m for m in mv if m['kind'] == 'mv'][-1]
x, y, z = last['b']
print('tool at', last['b'], 'line', last['line'])
src = open(os.path.join(NC, target)).read().splitlines()
print('\n'.join('%6d %s' % (k, src[k - 1]) for k in range(max(1, line - 4), line + 4)))
G = (H if '_TOP' in target else Hb).reshape(M.ny, M.nx); Lm = (L if '_TOP' in target else Lb).reshape(M.ny, M.nx)
ii = np.nonzero(abs(M.xc - x) < 2.6)[0][::3]; jj = np.nonzero(abs(M.yc - y) < 2.6)[0][::3]
print('wood top (blank: -- = no wood) rows y, cols x', ' '.join('%6.1f' % M.xc[i] for i in ii))
for j in jj[::-1]:
    print('%6.2f ' % M.yc[j] + ' '.join('%6.2f' % G[j, i] if G[j, i] > Lm[j, i] + 1e-3 else '    --' for i in ii))
nx_ = [m for m in parse(os.path.join(NC, target)) if m['kind'] == 'mv' and m['line'] == line]
if nx_:
    bx, by, bz = nx_[-1]['b']
    print('next move to', nx_[-1]['b'], 'g', nx_[-1]['g'])
    for (px, py, pz) in [(x, y, z), (bx, by, bz)]:
        dd = np.hypot(M.xc[None, :] - px, M.yc[:, None] - py)
        w = (dd <= 1.5875) & (G > Lm + 1e-3) & (G > pz + 0.02)
        jj, ii = np.nonzero(w)
        print(' at', (px, py, pz), 'cells with wood above tip:', len(jj), [(round(M.xc[i], 2), round(M.yc[j], 2), round(float(G[j, i]), 2)) for j, i in list(zip(jj, ii))[:8]])
