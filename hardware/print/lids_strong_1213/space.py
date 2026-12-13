"""Free space round each lid's ears, in the lid's own frame, over the whole motion.
For every body near the ears, posed over every pose that matters (scene.poses_for), its samples are taken into the lid's
frame and binned on (x, theta): the map keeps the least distance from the pivot axis at which anything turns up there
(only rho >= RMIN: inside that are the clip itself, its bore, the journal and the stub).  -> space_<lid>.npz"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, scene, meshlib as ml
HERE = os.path.dirname(os.path.abspath(__file__))
SP = 0.06
DX, DT = 0.05, 1.0                      # bin: x (mm), theta (deg, from +z toward +y)
RMAX = 14.0
RMIN = {'upper': 4.9, 'lower': 3.9}        # only what lies beyond the clip's own outer face matters for growing it
XR = {'upper': (23.0, 28.0), 'lower': (21.0, 37.0)}     # |x| range looked at (both sides)
def main(lid, old=None):
    B = scene.bodies()
    OLD = old or {'upper': ml.read(HERE + '/build/upper_lid_world_v66.stl'), 'lower': ml.read(HERE + '/build/lower_lid_world_v66.stl')}
    oth = 'lower' if lid == 'upper' else 'upper'
    items = [(n, k, T) for n, (k, T) in B.items()] + [('other lid', 'lid' + oth[0].upper(), OLD[oth])]
    a, b = XR[lid]
    xs = np.r_[np.arange(-b, -a + 1e-9, DX), np.arange(a, b + 1e-9, DX)]
    nx, nt = len(xs), int(360 / DT)
    maps, who = {}, {}
    t0 = time.time()
    for n, k, T in items:
        P, _ = ml.sample(T, SP)
        if 'horn' in n: P = scene.horn_trim(P, 'upper' if n.startswith('upper') else 'lower')
        if k in ('pitch', 'member', 'lidU', 'lidL'):
            P = P[np.linalg.norm(P, axis=1) > a - 1.0]
        if k in ('fixed', 'pitch', 'lidU', 'lidL'):
            ax = np.abs(P[:, 0]); r = np.hypot(P[:, 1], P[:, 2])
            P = P[(ax > a - 1) & (ax < b + 1) & (r < RMAX + 1)]
        else:
            ax = np.abs(P[:, 0]); P = P[(ax > a - 9) & (ax < b + 9)]
        if not len(P): continue
        M = np.full((nx, nt), np.inf)
        poses = scene.poses_for(k, lid)
        for pose in poses:
            Q = scene.to_lid_frame(scene.place(k, P, **pose), lid, pose)
            r = np.hypot(Q[:, 1], Q[:, 2]); ax = np.abs(Q[:, 0])
            m = (ax >= a - 1e-9) & (ax <= b + 1e-9) & (r >= RMIN[lid]) & (r <= RMAX)
            if not m.any(): continue
            Q, r = Q[m], r[m]
            ix = np.searchsorted(xs, Q[:, 0] - DX / 2)
            ok = (ix >= 0) & (ix < nx) & (np.abs(xs[np.clip(ix, 0, nx - 1)] - Q[:, 0]) <= DX / 2 + 1e-9)
            it = (np.floor(np.degrees(np.arctan2(Q[:, 1], Q[:, 2])) / DT).astype(int)) % nt
            np.minimum.at(M, (ix[ok], it[ok]), r[ok])
        if np.isfinite(M).any():
            maps[n] = M; who[n] = k
            print('  %-40s %-7s %7d samples x %4d poses  min rho %.2f  (%.0f s)' % (n, k, len(P), len(poses), M.min(), time.time() - t0), flush=True)
    np.savez_compressed(HERE + '/build/space_%s.npz' % lid, xs=xs, dt=DT, names=np.array(list(maps)), kinds=np.array([who[n] for n in maps]),
                        maps=np.stack([maps[n] for n in maps]))
if __name__ == '__main__':
    for lid in sys.argv[1:] or ('upper', 'lower'):
        main(lid)
