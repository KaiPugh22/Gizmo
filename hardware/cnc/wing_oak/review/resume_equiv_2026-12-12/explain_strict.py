import json, os, sys, numpy as np
sys.path.insert(0, '.')
import esim, replay
ROOT = replay.ROOT
for job, prog, N in [('blocks', 'BOTTOM_engrave', 564), ('blocks', 'BOTTOM_outline', 8276), ('blocks', 'BOTTOM_outline', 14993), ('blocks', 'BOTTOM_outline', 16322)]:
    W, L, T = replay.JOBS[job]; g = esim.Grid(W, L, T)
    oL = open(os.path.join(ROOT, 'nc', job, '%s_%s.cnc' % (job, prog))).read().splitlines()
    segs, _, _ = esim.parse(oL)
    sd = os.path.join(replay.OUT, 'snap_%s_%s' % (job, prog))
    E_full = np.load(os.path.join(sd, 'E_full.npy')); E_N = np.load(os.path.join(sd, 'E_%d.npy' % N))
    import glob
    p = glob.glob(os.path.join(ROOT, 'nc', job, 'resume', '%s_%s_from_%d_*.cnc' % (job, prog, N)))[0]
    h = replay.header_info(p)
    rs, _, _ = esim.parse(h['lines'], h['dz'])
    Er = g.blank(np.inf)
    for s in rs:
        if s[0] is None or min(s[2], s[5]) >= 0: continue
        sl, zz = g.sweep(s)
        if sl is not None: np.minimum(Er[sl], zz, out=Er[sl])
    a = np.minimum(np.minimum(E_N, Er), 0); b = np.minimum(E_full, 0)
    bad = np.abs(a - b) > 0.05
    # which original segments (line numbers) reach the original's value at the bad cells
    lines = set(); 
    for s in segs:
        if s[8] < N - 1 or s[0] is None or min(s[2], s[5]) >= 0: continue
        sl, zz = g.sweep(s)
        if sl is None: continue
        m = bad[sl] & (np.abs(zz - b[sl]) < 1e-6)
        if m.any(): lines.add(s[8] + 1)
    # first feed line after N-1
    fl = next(i + 1 for i in range(N - 1, len(oL)) if esim.code(oL[i]).startswith(('G1', 'G2', 'G3')))
    # the page state: are those cells already at least that deep after the page (and prefix)?
    S_N = np.load(os.path.join(sd, 'S_main_%d.npy' % N))
    print(job, prog, N, 'bad cells', int(bad.sum()), 'original lines making them', sorted(lines)[:10], 'first feed line', fl,
          'realistic state already at/below original value there:', bool(np.all(S_N[bad] <= b[bad] + 1e-6)))
    for q in sorted(lines)[:4]:
        print('    ', q, oL[q - 2].strip(), '|', oL[q - 1].strip())
