"""Fit each STEP onto the simulated plate (every quarter turn, with and without a mirror), then compare cell by cell.
Usage: compare.py sim.npz steps.json out.json"""
import sys, json, math
import numpy as np
from scipy import ndimage
from matplotlib.path import Path

d = np.load(sys.argv[1]); H, xs, ys = d['H'], d['xs'], d['ys']
S = json.load(open(sys.argv[2]))
PX = xs[1] - xs[0]
T = 3.0

def rotm(k, mirror):
    c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]
    Rm = np.array([[c, -s], [s, c]], float)
    M = np.diag([-1.0, 1.0]) if mirror else np.eye(2)
    return Rm @ M                      # part -> plate: p' = A p + t

def polys(lvl):
    out = []
    for f in lvl:
        out.append((Path(np.array(f['outer'])), [Path(np.array(w)) for w in f['inner']]))
    return out

def mat(lv, P):
    m = np.zeros(len(P), bool)
    for o, ins in lv:
        mm = o.contains_points(P)
        for w in ins:
            mm &= ~w.contains_points(P)
        m |= mm
    return m

def inner_centroids(lvl):
    cs = []
    for f in lvl:
        for w in f['inner']:
            a = np.array(w); x, y = a[:, 0], a[:, 1]
            A = 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)
            cx = np.sum((x + np.roll(x, -1)) * (x * np.roll(y, -1) - np.roll(x, -1) * y)) / (6 * A)
            cy = np.sum((y + np.roll(y, -1)) * (x * np.roll(y, -1) - np.roll(x, -1) * y)) / (6 * A)
            cs.append((abs(A), cx, cy))
    return cs

# simulated through regions
inb = (xs[:, None] >= 0) & (xs[:, None] <= 100) & (ys[None, :] >= 0) & (ys[None, :] <= 100)
thr = (H <= -T + 1e-6) & inb
lab, n = ndimage.label(thr)
comps = []
for i in range(1, n + 1):
    ii, jj = np.nonzero(lab == i)
    comps.append((len(ii) * PX * PX, xs[ii].mean(), ys[jj].mean()))
comps.sort(key=lambda c: -c[0])
res = dict(through_components=[tuple(round(float(v), 3) for v in c) for c in comps])
b85 = [c for c in comps if 50 < c[0] < 62]
res['sim_85'] = b85

levels = ['2.95', '2.5', '2.0', '1.5', '0.5', '0.05']
GX, GY = np.meshgrid(xs, ys, indexing='ij')
P_all = np.c_[GX.ravel(), GY.ravel()]
out = {}
for side in ('L', 'R'):
    st = S[side]
    lvs = {z: polys(st['levels'][z]) for z in levels}
    cents = inner_centroids(st['levels']['0.05'])
    c85 = [c for c in cents if 50 < c[0] < 62][0]
    c34 = [c for c in cents if 8 < c[0] < 10]
    c22 = [c for c in cents if 3 < c[0] < 4.5]
    win = [c for c in cents if c[0] > 200]
    trial = []
    for mirror in (False, True):
        for k in range(4):
            A = rotm(k, mirror)
            for s85 in b85:
                t = np.array(s85[1:]) - A @ np.array(c85[1:])
                # score: every 3.4 centre and the window centre must land on a simulated through component of that size
                err = 0
                for c in c34 + win:
                    p = A @ np.array(c[1:]) + t
                    err += min(math.hypot(p[0] - q[1], p[1] - q[2]) + 10 * (abs(q[0] - c[0]) > 0.15 * c[0]) for q in comps)
                trial.append((err, mirror, k, tuple(t)))
    trial.sort(key=lambda v: v[0])
    best = trial[0]
    _, mirror, k, t = best
    A = rotm(k, mirror); t = np.array(t)
    # inverse map plate -> part over the part's bbox
    corners = np.array([[st['bbmin'][0], st['bbmin'][1]], [st['bbmax'][0], st['bbmin'][1]], [st['bbmin'][0], st['bbmax'][1]], [st['bbmax'][0], st['bbmax'][1]]])
    pc = corners @ A.T + t
    lo, hi = pc.min(0) - 8, pc.max(0) + 8
    ii = np.nonzero((xs >= lo[0]) & (xs <= hi[0]))[0]; jj = np.nonzero((ys >= lo[1]) & (ys <= hi[1]))[0]
    gx, gy = np.meshgrid(xs[ii], ys[jj], indexing='ij')
    P = np.c_[gx.ravel(), gy.ravel()]
    Q = (P - t) @ np.linalg.inv(A).T
    M = {z: mat(lvs[z], Q).reshape(gx.shape) for z in levels}
    outl = np.zeros(gx.shape, bool)
    for o, _ in lvs['0.05']:
        outl |= o.contains_points(Q).reshape(gx.shape)
    E = np.full(gx.shape, np.nan)
    E[outl] = -3.3
    E[M['0.5']] = -2.2
    E[M['2.0']] = -0.9
    E[M['2.95']] = 0.0
    # consistency: 2.5 must equal 2.95 (no other floor), 1.5 equal 2.0
    lvl_ok = bool((M['2.5'] == M['2.95']).all() and (M['1.5'] == M['2.0']).all())
    h = H[np.ix_(ii, jj)]
    # cells near any boundary of any level excluded (0.1)
    edge = np.zeros(gx.shape, bool)
    for z in levels + ['outline']:
        mm = outl if z == 'outline' else M[z]
        dt_in = ndimage.distance_transform_edt(mm) * PX
        dt_out = ndimage.distance_transform_edt(~mm) * PX
        edge |= (mm & (dt_in < 0.1)) | (~mm & (dt_out < 0.1))
    core = outl & ~edge
    mat_core = core & (E > -3.0)
    over = mat_core & (h < E - 0.02)
    floor = core & ((E == -0.9) | (E == -2.2))
    left_floor = floor & (h > E + 0.02)
    thr_core = core & (E < -3.0)
    not_thr = thr_core & (h > -3.0 + 1e-6)
    # ring outside the outline, 0.1 .. 0.6 out: must be through all round
    dout = ndimage.distance_transform_edt(~outl) * PX
    ring = (dout > 0.12) & (dout < 0.6)
    ring_not_thr = ring & (h > -3.0 + 1e-6)
    # handedness proofs from the STEP itself: where the pocket and the counterbores sit, in the plate
    pk = M['2.0'] & ~M['2.95']; cb = M['0.5'] & ~M['2.0']
    def cen(m):
        a, b = np.nonzero(m); return (round(float(xs[ii][a].mean()), 3), round(float(ys[jj][b].mean()), 3)) if len(a) else None
    simpk = outl & (h < -0.85) & (h > -0.95); simcb = outl & (h < -2.15) & (h > -2.25)
    out[side] = dict(fit=dict(mirror=mirror, quarter_turns_ccw=k, deg=90 * k, t=[round(float(v), 4) for v in t], err=round(best[0], 4)),
                     next_best=[(round(e, 2), m_, kk) for e, m_, kk, _ in trial[1:6]],
                     levels_consistent=lvl_ok,
                     outline_bbox_on_plate=[round(float(v), 3) for v in (*(np.array(st['levels']['0.05'][0]['outer']) @ A.T + t).min(0), *(np.array(st['levels']['0.05'][0]['outer']) @ A.T + t).max(0))],
                     cells=dict(material_core=int(mat_core.sum()), overcut=int(over.sum()), overcut_max=float((E - h)[over].max()) if over.any() else 0,
                                floor_cells=int(floor.sum()), floor_metal_left=int(left_floor.sum()),
                                through_cells=int(thr_core.sum()), not_through=int(not_thr.sum()),
                                ring_cells=int(ring.sum()), ring_not_through=int(ring_not_thr.sum())),
                     step_pocket_centroid=cen(pk), sim_pocket_centroid=cen(simpk), step_cb_centroid=cen(cb), sim_cb_centroid=cen(simcb),
                     step_22=[tuple(np.round(A @ np.array(c[1:]) + t, 4)) for c in c22])
    if over.any():
        a, b = np.nonzero(over); out[side]['overcut_where'] = [(round(float(xs[ii][a[q]]), 2), round(float(ys[jj][b[q]]), 2), round(float(h[a[q], b[q]]), 3), float(E[a[q], b[q]])) for q in range(0, len(a), max(1, len(a) // 10))]
    if not_thr.any() or ring_not_thr.any() or left_floor.any():
        for nm, m_ in (('not_thr', not_thr), ('ring', ring_not_thr), ('floor', left_floor)):
            a, b = np.nonzero(m_)
            out[side][nm + '_where'] = [(round(float(xs[ii][a[q]]), 2), round(float(ys[jj][b[q]]), 2), round(float(h[a[q], b[q]]), 3)) for q in range(0, len(a), max(1, len(a) // 8))]
    np.save(sys.argv[3].replace('.json', '_E_%s.npy' % side), np.array([ii[0], jj[0], *E.shape]))
    np.save(sys.argv[3].replace('.json', '_Emap_%s.npy' % side), E)
res['parts'] = out
json.dump(res, open(sys.argv[3], 'w'), indent=1, default=str)
print(json.dumps(res, indent=1, default=str)[:6000])
