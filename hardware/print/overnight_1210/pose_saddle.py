"""Pose the master v20 saddle (exported from Fusion 2026-12-10) like the crown_bits_1209 saddle: top face down.
Finds the axis rotation that best matches the old posed saddle, checks the fit, writes build/parts/saddle.stl."""
import itertools, os, numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__))
new = trimesh.load(os.path.join(HERE, 'build/saddle_master_world.stl'), process=True)
old = trimesh.load(os.path.join(HERE, '../crown_bits_1209/build/c2/print/parts/saddle.stl'), process=True)
print('new', new.extents.round(2), len(new.faces), new.is_watertight, round(new.volume / 1000, 3), 'cm3')
print('old', old.extents.round(2), len(old.faces), old.is_watertight, round(old.volume / 1000, 3), 'cm3')
best = None
ps = old.sample(4000, seed=1) if 'seed' in trimesh.sample.sample_surface.__code__.co_varnames else old.sample(4000)
for perm in itertools.permutations(range(3)):
    for sg in itertools.product((1, -1), repeat=3):
        R = np.zeros((3, 3))
        for i, (p, s) in enumerate(zip(perm, sg)): R[i, p] = s
        if np.linalg.det(R) < 0: continue
        v = new.vertices @ R.T; v -= v.min(0)
        if np.abs((v.max(0)) - old.extents).max() > 3: continue
        m = trimesh.Trimesh(v, new.faces, process=False)
        d = np.abs(trimesh.proximity.signed_distance(m, ps))
        score = np.median(d)
        if best is None or score < best[0]: best = (score, R, m, np.percentile(d, 95))
score, R, m, p95 = best
print('best rotation\n', R, '\nmedian %.3f p95 %.3f mm from the old saddle surface' % (score, p95))
m.export(os.path.join(HERE, 'build/parts/saddle.stl'))
print('posed extents', m.extents.round(2))
