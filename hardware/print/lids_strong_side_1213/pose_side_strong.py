"""Put the strong lids in plate_1212's on-their-side pose (Kai 2026-12-13: "I don't trust the lids to print cleanly
in that orientation [axis up] ... have them printed more normally"). Why: README.md.
The strong lid (eye frame) is fitted onto the v66 side STL by trying the 24 axis turns, then ICP; most of the two
meshes are the same surface, so the fit is checked by the median distance. Blockers are carried over by the shift
of the min corner.
reads  ../lids_strong_1213/{upper,lower}_lid_strong.stl, ../plate_1212/lids_side/{upper,lower}_lid_side.stl, settings.json
writes build/c2/print/parts/{upper,lower}_lid_strong_side.stl (min corner 0,0,0), pose.json"""
import os, json, itertools, numpy as np
from scipy.spatial import cKDTree
H = os.path.dirname(os.path.abspath(__file__))
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
def read(p):
    b = open(p, 'rb').read(); n = int.from_bytes(b[80:84], 'little')
    return np.frombuffer(b, dt, count=n, offset=84)['v'].astype(float)
def write(p, v):
    a = np.zeros(len(v), dt); a['v'] = v
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    a['n'] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    with open(p, 'wb') as f: f.write(b'strong lid side'.ljust(80, b' ')); f.write(len(v).to_bytes(4, 'little')); f.write(a.tobytes())
def samples(v, n=40000, seed=0):
    r = np.random.default_rng(seed); A = np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1)
    i = r.choice(len(v), n, p=A / A.sum()); u, w = r.random(n), r.random(n); m = u + w > 1; u[m], w[m] = 1 - u[m], 1 - w[m]
    return v[i, 0] + u[:, None] * (v[i, 1] - v[i, 0]) + w[:, None] * (v[i, 2] - v[i, 0])
def rots():
    for p in itertools.permutations(range(3)):
        for s in itertools.product((1, -1), repeat=3):
            R = np.zeros((3, 3)); R[range(3), p] = s
            if np.linalg.det(R) > 0: yield R
cfg = json.load(open(os.path.join(H, '..', 'plate_1212', 'lids_side', 'settings.json')))
out = {}
for lid in ('upper', 'lower'):
    vs = read(os.path.join(H, '..', 'lids_strong_1213', '%s_lid_strong.stl' % lid))
    vo = read(os.path.join(H, '..', 'plate_1212', 'lids_side', '%s_lid_side.stl' % lid))
    ps, po = samples(vs), samples(vo, seed=1); T = cKDTree(po)
    def icp(R, t, q_pts, iters):
        for _ in range(iters):                                # ICP, robust: fit only the closest 70 %
            a = q_pts @ R.T + t; d, j = T.query(a); k = d < np.quantile(d, 0.7)
            a, b = a[k], po[j[k]]; ca, cb = a.mean(0), b.mean(0)
            U, S, Vt = np.linalg.svd((a - ca).T @ (b - cb)); D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
            dR = Vt.T @ D @ U.T; R = dR @ R; t = dR @ (t - ca) + cb
        d, _ = T.query(q_pts @ R.T + t)
        return R, t, d
    coarse = ps[::8]; best = None
    for R in rots():
        t = np.median(po, 0) - np.median(ps @ R.T, 0)
        R, t, d = icp(R, t, coarse, 12)
        if best is None or np.median(d) < best[0]: best = (float(np.median(d)), R, t)
    R, t, d = icp(best[1], best[2], ps, 25)
    best = (float(np.median(d)), R, t, 0, float((d < 0.05).mean()))
    med, R, t, _, frac = best
    w = vs @ R.T + t
    mn = w.reshape(-1, 3).min(0)
    blk = [[b[0] - mn[0], b[1] - mn[0], b[2] - mn[1], b[3] - mn[1], b[4] - mn[2], b[5] - mn[2]]
           for b in cfg['BLOCKERS']['%s_lid_side' % lid]]
    write(os.path.join(H, 'build/c2/print/parts/%s_lid_strong_side.stl' % lid), (w - mn).astype(np.float32))
    out[lid] = dict(fit_median_mm=round(med, 4), share_within_0_05=round(frac, 3), R=R.round(6).tolist(), t=t.round(4).tolist(),
                    min_corner_shift=(-mn).round(3).tolist(), size=np.ptp(w.reshape(-1, 3), 0).round(2).tolist(),
                    blockers=[[round(x, 3) for x in b] for b in blk])
json.dump(out, open(os.path.join(H, 'pose.json'), 'w'), indent=1)
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ('R',)} for k, v in out.items()}, indent=1))
