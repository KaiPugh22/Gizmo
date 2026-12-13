"""Least clearance between a lid and everything round it, over the whole motion.
    python sweep.py <lid> <lid.stl> <other_lid.stl> <out.json> [step]
The lid is sampled every SP mm (with its outward normals) into a k-d tree in its own frame.  Every other body is
sampled every SPO mm, posed (scene.place) over every pose that matters for it (scene.poses_for: lid angles every
2.5 deg over upper -5..50 / lower -50..5, pitch -25..25 every 5 deg, yaw servo 62..118 every 8 deg, the other lid
over its own range) and taken into the lid's frame.  The distance of each of its points to the lid's surface is
signed by the nearest lid sample's normal (trusted within 0.25 mm of the surface): below zero means overlap.
Reported per body: least distance, the pose, where on the lid (x, rho, theta)."""
import sys, os, json, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, scene, meshlib as ml
from scipy.spatial import cKDTree
SP, SPO, NEAR = 0.05, 0.07, 1.2
def inside(T, Q):
    """ray parity (along a slightly skewed +x ray) of points Q against the closed triangle mesh T"""
    d = np.array([1.0, 1e-3, 2e-3]); d /= np.linalg.norm(d)
    v0, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    h = np.cross(d, e2); a = np.einsum('ij,ij->i', e1, h); ok = np.abs(a) > 1e-12
    v0, e1, e2, h, a = v0[ok], e1[ok], e2[ok], h[ok], a[ok]; f = 1.0 / a
    out = []
    for q in Q:
        s_ = q - v0; u = f * np.einsum('ij,ij->i', s_, h)
        qq = np.cross(s_, e1); v = f * (qq @ d); t = f * np.einsum('ij,ij->i', e2, qq)
        out.append(int(np.sum((u >= 0) & (u <= 1) & (v >= 0) & (u + v <= 1) & (t > 1e-9))) % 2 == 1)
    return np.array(out)
def main(lid, lid_stl, other_stl, out, kinds=None, only_added_vs=None):
    T = ml.read(lid_stl)
    P, N = ml.sample(T, SP)
    if only_added_vs:                                    # keep only the lid's surface that is not v66's: the added material
        Po, _ = ml.sample(ml.read(only_added_vs), SP)
        far = cKDTree(Po).query(P)[0] > 0.03
        P, N = P[far], N[far]
    tree = cKDTree(P); lo, hi = P.min(0) - NEAR, P.max(0) + NEAR
    k = np.unique(np.round(P / 0.3).astype(np.int64), axis=0, return_index=True)[1]
    coarse = cKDTree(P[k])                               # one lid sample per 0.3 mm voxel: a quick first cut
    B = scene.bodies()
    oth = 'lower' if lid == 'upper' else 'upper'
    items = [(n, k, Tb) for n, (k, Tb) in B.items()] + [('other lid', 'lid' + oth[0].upper(), ml.read(other_stl))]
    res = {}
    t0 = time.time()
    for n, k, Tb in items:
        if kinds and k not in kinds.split(','): continue
        Q0, _ = ml.sample(Tb, SPO)
        if 'horn' in n: Q0 = scene.horn_trim(Q0, 'upper' if n.startswith('upper') else 'lower')
        rmaxlid = np.linalg.norm(P, axis=1).max() + NEAR; rminlid = np.linalg.norm(P, axis=1).min() - NEAR
        if k == 'pitch':                                      # the stubs run in the lower lid's bores (0.35 by design,
            Q0 = Q0[~((np.abs(Q0[:, 0]) > 22.0) & (np.hypot(Q0[:, 1], Q0[:, 2]) < 2.45))]   # the bores are v66's): left out
        if k in ('pitch', 'member', 'lidU', 'lidL'):          # turn about the eye centre: |p| is kept
            rq = np.linalg.norm(Q0, axis=1); Q0 = Q0[(rq < rmaxlid) & (rq > rminlid)]
        if k == 'fixed':
            rq = np.linalg.norm(Q0, axis=1); Q0 = Q0[(rq < rmaxlid) & (np.abs(Q0[:, 0]) < hi[0] + NEAR)]
        if not len(Q0): continue
        best = (np.inf, None, None)
        for pose in scene.poses_for(k, lid):
            Q = scene.to_lid_frame(scene.place(k, Q0, **pose), lid, pose)
            m = np.all((Q > lo) & (Q < hi), 1)
            if not m.any(): continue
            Q = Q[m]
            bound = min(NEAR, best[0] + 0.03) if np.isfinite(best[0]) else NEAR
            if bound <= 0: bound = 0.6                       # an overlap was found: keep looking for deeper ones
            dc = coarse.query(Q, distance_upper_bound=bound + 0.3)[0]
            Q = Q[np.isfinite(dc)]
            if not len(Q): continue
            d, i = tree.query(Q, distance_upper_bound=bound)
            ok = np.isfinite(d)
            if not ok.any(): continue
            Qo, io, do = Q[ok], i[ok], d[ok]
            sgn = np.sign(np.einsum('ij,ij->i', Qo - P[io], N[io])); sgn[sgn == 0] = 1
            sgn[do > 0.25] = 1          # the normal test only holds near the surface (in the slot mouth it does not)
            sd = do * sgn
            neg = np.where(sd < 0)[0]
            if len(neg):                                  # confirm overlaps by ray parity (the normal test fails beside edges)
                neg = neg[np.argsort(sd[neg])][:60]
                ins = inside(T, Qo[neg])
                sd[neg[~ins]] = do[neg[~ins]]
                rest = np.where(sd < 0)[0]
                if len(rest) and len(rest) < 400:
                    ins2 = inside(T, Qo[rest]); sd[rest[~ins2]] = do[rest[~ins2]]
            j = int(np.argmin(sd))
            if sd[j] < best[0]:
                p = P[io[j]]
                best = (float(sd[j]), {kk: round(float(v), 1) for kk, v in pose.items()},
                        [round(float(p[0]), 2), round(float(np.hypot(p[1], p[2])), 2), round(float(np.degrees(np.arctan2(p[1], p[2]))), 1)])
        if best[1] is not None:
            res[n] = dict(kind=k, least=round(best[0], 3), pose=best[1], at_lid_x_rho_theta=best[2])
            print('  %-40s %-6s %7.3f  %s  at %s   (%.0f s)' % (n, k, best[0], best[1], best[2], time.time() - t0), flush=True)
    json.dump(res, open(out, 'w'), indent=1)
if __name__ == '__main__':
    a = sys.argv[1:] + [None] * 6
    main(a[0], a[1], a[2], a[3], a[4] if a[4] not in (None, 'all') else None, a[5])   # 5th: kinds (comma list or 'all'); 6th: v66 STL -> added material only
