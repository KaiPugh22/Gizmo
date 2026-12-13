"""Equivalence of one restart file at any line (the exact-line outputs): own sim, prefix replayed from scratch."""
import os, re, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esim, replay
job, prog, path = sys.argv[1:4]
W, L, T = replay.JOBS[job]; g = esim.Grid(W, L, T)
st = replay.start_states(job, g, None)[prog]
oL = open(os.path.join(replay.ROOT, 'nc', job, '%s_%s.cnc' % (job, prog))).read().splitlines()
segs, _, _ = esim.parse(oL)
h = replay.header_info(path)
N = h['N']
rsegs, ev, up = esim.parse(h['lines'], h['dz'])
for tag, S0 in st:
    S = S0.copy(); E = g.blank(np.inf)
    pre = [s for s in segs if s[8] < N - 1]; suf = [s for s in segs if s[8] >= N - 1]
    replay.apply(g, S, E, pre, want_clear=False)
    S_N = S.copy(); E_N = E.copy()
    flat = [float(v) for v in (S_N[((g.xs[:, None] - h['zx']) ** 2 + (g.ys[None, :] - h['zy']) ** 2) <= 1.6 ** 2].min(),
                               S_N[((g.xs[:, None] - h['zx']) ** 2 + (g.ys[None, :] - h['zy']) ** 2) <= 1.6 ** 2].max())]
    Sf = S.copy(); Ef = E.copy()
    vo, _, _ = replay.apply(g, Sf, Ef, suf, want_clear=False)
    Sr = S_N.copy(); Er = g.blank(np.inf)
    vr, cl, wh = replay.apply(g, Sr, Er, rsegs)
    real = replay.diff_report(g, Sr, Sf)
    strict = replay.diff_report(g, np.minimum(np.minimum(E_N, Er), 0), np.minimum(Ef, 0))
    print(os.path.basename(path), tag, 'N', N, 'dz', h['dz'], 'realistic', real, 'strict', strict, 'vol orig %.2f restart %.2f' % (vo.sum(), vr.sum()),
          'touch-off disc', flat, 'tools', [e[2] for e in ev if e[1] == 'M6'], 'unknown-XY plunges', up)
