"""The moving parts swept against the split eye back (plate, cup, seat, the flat back plate), beside the master's
whole cover and back plate.
Usage: <mesh python> -I eye_back_split_sweep.py [gap]    (after eye_back_split.py; 'gap' adds nearest approach)

The master's v63 bodies (ref/eye_v63_bodies.mesh.json): the gimbal ring turns about native x (pitch), the yaw member
and eyeball about native y inside it (yaw), over the range the eye project checked: pitch +-25, yaw +-30
(the eye's HANDOFF.md, sections 4 and 8). The lids turn about native x, swept a full turn here.
"""
import json, os, sys
import numpy as np, trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.normpath(os.path.join(HERE, '..'))
D = os.path.join(MASTER, 'eye_back_split')
B = json.load(open(os.path.join(MASTER, 'ref/eye_v63_bodies.mesh.json')))


def body(k):
    m = trimesh.Trimesh(np.array(B[k]['xyz'], float).reshape(-1, 3), np.array(B[k]['idx'], int).reshape(-1, 3), process=True)
    trimesh.repair.fix_normals(m)
    return m


def X(a): return trimesh.transformations.rotation_matrix(np.radians(a), [1, 0, 0])
def Y(a): return trimesh.transformations.rotation_matrix(np.radians(a), [0, 1, 0])


def hit(a, b):
    i = trimesh.boolean.intersection([a, b], engine='manifold', check_volume=False)
    return 0.0 if i.is_empty else i.volume


fixed = {n: trimesh.load(os.path.join(D, n + '.stl')) for n in ('eye_back_wood', 'eye_back_cup', 'eye_pitch_seat',
                                                                 'eye_backplate_alu')}
fixed['back plate (master)'] = trimesh.load(os.path.join(D, 'ref_back_plate.stl'))
import sys as _s; _s.path.insert(0, HERE); import eye_back_mesh as _em
pivot = _em.pivot_block()
fixed['master cover (baseline)'] = trimesh.boolean.union([trimesh.load(os.path.join(D, 'ref_cover_master.stl')),
                                                          pivot],
                                                         engine='manifold')
moving = {'gimbal ring': (body('Gimbal ring (pitch) :: Gimbal ring'), 'p'),
          'yaw member': (body('Yaw member'), 'py'), 'eyeball': (body('Eyeball (glue in) :: Eye shell'), 'py')}
worst = {}
for P in np.linspace(-25, 25, 9):
    for Yw in np.linspace(-30, 30, 9):
        T = {'p': X(P), 'py': X(P) @ Y(Yw)}
        for mn, (m, k) in moving.items():
            mm = m.copy(); mm.apply_transform(T[k])
            for fn, f in fixed.items():
                v = hit(mm, f)
                if v > worst.get((mn, fn), (-1,))[0]:
                    worst[(mn, fn)] = (v, P, Yw)
print('overlap over pitch +-25 x yaw +-30 (81 poses), worst:')
for k, v in sorted(worst.items(), key=lambda t: (t[0][1], t[0][0])):
    print('  %-12s x %-24s %.2f mm3 (pitch %.0f, yaw %.0f)' % (k[0], k[1], *v))
for ln in ('Upper lid', 'Lower lid'):
    lid = body(ln)
    w = {}
    for ang in range(0, 360, 5):
        e = lid.copy(); e.apply_transform(X(ang))
        for fn, f in fixed.items():
            v = hit(e, f)
            w.setdefault(fn, []).append((v, ang))
    # travel: the angles where the baseline cover is clear
    free = [a for v, a in w['master cover (baseline)'] if v < 0.01]
    print('%s, a full turn about x: clear of the master cover at %d of 72 steps; at those, worst %s' % (
        ln, len(free), ', '.join('%s %.2f' % (fn, max(v for v, a in vs if a in free)) for fn, vs in w.items()
                                 if fn != 'master cover (baseline)')))

if 'gap' in sys.argv[1:]:
    res = {}
    samp = {mn: (trimesh.sample.sample_surface_even(m, 4000, seed=2)[0], k) for mn, (m, k) in moving.items()}
    qs = {fn: trimesh.proximity.ProximityQuery(f) for fn, f in fixed.items()}
    for P in np.linspace(-25, 25, 7):
        for Yw in np.linspace(-30, 30, 7):
            T = {'p': X(P), 'py': X(P) @ Y(Yw)}
            for mn, (pts, k) in samp.items():
                p = trimesh.transformations.transform_points(pts, T[k])
                for fn, q in qs.items():
                    g = -q.signed_distance(p).max()
                    if g < res.get((mn, fn), (9e9,))[0]:
                        res[(mn, fn)] = (g, P, Yw)
    print('nearest approach over 49 poses:')
    for k, v in sorted(res.items(), key=lambda t: (t[0][1], t[0][0])):
        print('  %-12s to %-24s %.2f mm (pitch %.0f, yaw %.0f)' % (k[0], k[1], *v))
