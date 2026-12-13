"""Nearest approach of the new and v63 moving parts to the oak and the cover over pitch x yaw (about 12 min).
Usage: <mesh python> -I gap_check.py build"""
import trimesh, numpy as np, os, sys
E = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/c2'); B = sys.argv[1]
wood = trimesh.load(B + '/oak_front_native.stl'); cover = trimesh.load(B + '/back_cover_native.stl')
core = trimesh.load(B + '/core_native.stl'); parts = core.split(only_watertight=False)
ring = [p for p in parts if p.bounds[1][0] > 30 and p.volume > 1000][0]
yawm = [p for p in parts if p.volume > 1000 and p is not ring][0]
sets = {'new': {'ring': ring, 'yaw': yawm, 'eye': trimesh.load(E + '/v2/world/eyeball.stl')},
        'v63': {k: trimesh.load(E + '/world/%s.stl' % n) for k, n in (('ring', 'gimbal_ring'), ('yaw', 'yaw_member'), ('eye', 'eyeball'))}}
def X(a): return trimesh.transformations.rotation_matrix(np.radians(a), [1, 0, 0])
def Y(a): return trimesh.transformations.rotation_matrix(np.radians(a), [0, 1, 0])
qw, qc = trimesh.proximity.ProximityQuery(wood), trimesh.proximity.ProximityQuery(cover)
samp = {s: {k: trimesh.sample.sample_surface_even(m, 6000, seed=2)[0] for k, m in d.items()} for s, d in sets.items()}
res = {}
for P in np.linspace(-25, 25, 7):
    for Yw in np.linspace(-30, 30, 7):
        T = {'ring': X(P), 'yaw': X(P) @ Y(Yw), 'eye': X(P) @ Y(Yw)}
        for s in sets:
            for k, pts in samp[s].items():
                p = trimesh.transformations.transform_points(pts, T[k])
                for on, q in (('wood', qw), ('cover', qc)):
                    g = -q.signed_distance(p).max()
                    key = (s, k, on)
                    if g < res.get(key, (9e9,))[0]: res[key] = (g, P, Yw)
for k in sorted(res): print('%-4s %-5s to %-5s nearest %.2f mm (pitch %.0f, yaw %.0f)' % (k[0], k[1], k[2], *res[k]))
