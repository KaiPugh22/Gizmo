"""Free radius round the pivot axis in a lid's frame, from space_<lid>.npz, with a clearance per kind of neighbour.
R_free(x, theta): the largest rho such that a point at (x, rho, theta) keeps the clearance from everything seen."""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
CLR = {'fixed': 0.5, 'moving': 0.4, 'lid': 0.3}
def kind_cat(k): return 'fixed' if k == 'fixed' else ('lid' if k.startswith('lid') else 'moving')
def load(lid):
    d = np.load(HERE + '/build/space_%s.npz' % lid, allow_pickle=True)
    return d['xs'], float(d['dt']), list(d['names']), list(d['kinds']), d['maps']
def rfree(lid, exclude=(), clr=CLR, only=None):
    xs, dt, names, kinds, maps = load(lid)
    nx, nt = maps.shape[1:]
    out = np.full((nx, nt), np.inf); src = np.full((nx, nt), -1)
    dx = xs[1] - xs[0]
    for i, (n, k) in enumerate(zip(names, kinds)):
        if n in exclude or (only and n not in only): continue
        c = clr[kind_cat(k)]
        M = maps[i]
        R = np.full_like(M, np.inf)
        kx = int(np.ceil(c / dx))
        for sx in range(-kx, kx + 1):
            ddx = abs(sx * dx)
            if ddx > c: continue
            Ms = np.roll(M, sx, axis=0)
            if sx > 0: Ms[:sx] = np.inf
            if sx < 0: Ms[sx:] = np.inf
            # angular reach at the obstacle radius
            for st in range(-12, 13):
                Mt = np.roll(Ms, st, axis=1)
                arc = np.radians(abs(st) * dt) * Mt
                rem = c * c - ddx * ddx - arc * arc
                cand = np.where(rem >= 0, Mt * np.cos(np.radians(st * dt)) - np.sqrt(np.maximum(rem, 0)), np.inf)
                R = np.minimum(R, cand)
        better = R < out
        src[better] = i; out = np.minimum(out, R)
    return xs, dt, names, out, src
if __name__ == '__main__':
    lid = sys.argv[1]
    xs, dt, names, R, src = rfree(lid)
    th = np.arange(R.shape[1]) * dt + dt / 2
    sel = [i for i in range(len(xs)) if abs((xs[i] * 4) - round(xs[i] * 4)) < 1e-6]
    print('min over theta of R_free (and what sets it), %s lid frame' % lid)
    for i in sel:
        j = int(np.argmin(R[i])); 
        prof = ' '.join('%5.2f' % R[i, int(t / dt)] for t in range(0, 360, 30))
        print('x %7.2f  min %5.2f at th %4.0f by %-34s | th 0..330/30: %s' % (xs[i], R[i, j], th[j] if th[j] < 180 else th[j] - 360, names[src[i, j]][:34] if src[i, j] >= 0 else '-', prof))
