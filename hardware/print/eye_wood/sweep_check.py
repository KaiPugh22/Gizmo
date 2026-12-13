"""Overlap sweep for build_parts.py: core, eyeball over pitch x yaw, and the v3 lids' added ear material over a full turn,
against the oak and the new cover. Usage: <mesh python> -I sweep_check.py build"""
import trimesh, numpy as np, os, sys
E = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/c2')
B = sys.argv[1]
wood = trimesh.load(B + '/oak_front_native.stl'); cover = trimesh.load(B + '/back_cover_native.stl')
cover = max(cover.split(only_watertight=False), key=lambda c: c.volume)
core = trimesh.load(B + '/core_native.stl')
parts = core.split(only_watertight=False)
ring = [p for p in parts if p.bounds[1][0] > 30 and p.volume > 1000][0]
yawm = [p for p in parts if p.volume > 1000 and p is not ring][0]
eye = trimesh.load(E + '/v2/world/eyeball.stl')
def X(a): return trimesh.transformations.rotation_matrix(np.radians(a), [1, 0, 0])
def Y(a): return trimesh.transformations.rotation_matrix(np.radians(a), [0, 1, 0])
def hit(m, other):
    i = trimesh.boolean.intersection([m, other], engine='manifold', check_volume=False); return 0 if i.is_empty else i.volume
def gap(m, other, n=4000):
    pts, _ = trimesh.sample.sample_surface(m, n, seed=1)
    return trimesh.proximity.ProximityQuery(other).signed_distance(pts).max() * -1   # >0: clear by this much
worst = {}
for P in np.linspace(-25, 25, 9):
    for Yw in np.linspace(-30, 30, 9):
        Tp = X(P); Ty = Tp @ Y(Yw)
        for name, m, T in (('gimbal ring', ring, Tp), ('yaw member', yawm, Ty), ('eyeball', eye, Ty)):
            mm = m.copy(); mm.apply_transform(T)
            for oname, o in (('wood', wood), ('cover', cover)):
                v = hit(mm, o)
                k = (name, oname)
                if v > worst.get(k, (-1,))[0]: worst[k] = (v, P, Yw)
for k, v in sorted(worst.items()):
    print('%-12s x %-6s worst overlap %.2f mm3 at pitch %.1f yaw %.1f' % (k[0], k[1], *v))
# the lids' new ear and sleeve material, turned a full circle about the stub axis
for n in ('upper_lid', 'lower_lid'):
    a = trimesh.load(E + '/v2/world/%s.stl' % n); b = trimesh.load(E + '/world/%s.stl' % n)
    extra = trimesh.boolean.difference([a, b], engine='manifold', check_volume=False)
    w = []
    for ang in range(0, 360, 5):
        e = extra.copy(); e.apply_transform(X(ang))
        w.append((hit(e, wood), hit(e, cover), ang))
    print('%s: new ear material over a full turn: worst wood %.2f at %d deg, worst cover %.2f' % (
        n, max(w)[0], max(w)[2], max(x[1] for x in w)))
