"""
Sweep the wing through its whole motion and check every pose. Writes check.json beside this file.

    ~/.local/share/crown-cad/bin/python -I wings_check.py [mech|crown|all]

mech   the mechanism against itself: blades, followers, cam plates, frame, hardware over the full cam travel, and
       everything that swings against the base (leaf, pinion, servo, drum, yoke, caps) over the full swing.
crown  every part, every pose, against the master's parts (meshes from master/ref, master/eye_back_split and
       headband/stl/placed_for_fusion, in the band frame) and the head model.

A clearance is the least distance between two solids (BRepExtrema); a clash is a common volume above 1e-3 mm3.
"""
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wings as Wg  # noqa: E402
sys.path.insert(0, os.path.join(HERE, 'tools'))

OUT = os.path.join(HERE, 'check.json')


def clearance(a, b, want_volume=True):
    """(distance, common volume) between two build123d shapes."""
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped)
    d.Perform()
    dist = d.Value() if d.IsDone() else float('nan')
    vol = 0.0
    if want_volume and dist < 1e-6:
        c = a & b
        vol = 0.0 if c is None else sum(s.volume for s in (c.solids() if hasattr(c, 'solids') else [c]))
    return dist, vol


def bbox_gap(a, b):
    A, B = a.bounding_box(), b.bounding_box()
    dx = max(A.min.X - B.max.X, B.min.X - A.max.X, 0)
    dy = max(A.min.Y - B.max.Y, B.min.Y - A.max.Y, 0)
    dz = max(A.min.Z - B.max.Z, B.min.Z - A.max.Z, 0)
    return math.sqrt(dx * dx + dy * dy + dz * dz)


# pairs that are meant to slide, sit or turn together
SLIDING = {('follower_leading', 'cassette'), ('follower_middle', 'cassette'), ('follower_lower', 'cassette'),
           ('cassette', 'frame'), ('pivot_screw', 'frame'), ('pivot_spacers', 'frame'),
           ('pivot_screw', 'blade_leading'), ('pivot_screw', 'blade_middle'), ('pivot_screw', 'blade_lower'),
           ('pivot_spacers', 'blade_leading'), ('pivot_spacers', 'blade_middle'), ('pivot_spacers', 'blade_lower'),
           ('pivot_nut', 'blade_lower'), ('pivot_screw', 'pivot_spacers'), ('pivot_screw', 'pivot_nut'),
           ('follower_leading', 'blade_leading'), ('follower_middle', 'blade_middle'), ('follower_lower', 'blade_lower'),
           ('cassette', 'pinion16'), ('pinion16', 'spread_servo'), ('frame', 'spread_servo'), ('frame', 'sector'),
           ('sector', 'turntable_screw'), ('sector', 'turntable_sleeve'), ('turntable_screw', 'turntable_sleeve')}
FIXED_TOGETHER = {('leaf', 'swing_servo'), ('pinion24', 'swing_servo'), ('leaf', 'mount'), ('pinion24', 'leaf'),
                  ('mount', 'swing_servo'), ('cap_servo', 'swing_servo'), ('cap_servo', 'mount')}
PRESS_FIT = {('pinion16', 'spread_servo'), ('pinion24', 'swing_servo')}   # spline 4.8 into a 4.7 printed socket
TURNS_ON = {('sector', 'pinion24'), ('sector', 'leaf'), ('turntable_sleeve', 'leaf'), ('turntable_screw', 'leaf'),
            ('turntable_screw', 'mount')}


def key(a, b):
    return (a, b) if (a, b) in SLIDING | FIXED_TOGETHER | TURNS_ON else (b, a)


def mech_internal(svals):
    """The swinging group against itself over the fold travel, in W."""
    A = Wg.Parts()
    rows = []
    for s in svals:
        sw = A.swinging(s)
        names = sorted(sw)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if bbox_gap(sw[a], sw[b]) > 3.0:
                    continue
                d, v = clearance(sw[a], sw[b])
                rows.append(dict(s=round(s, 3), a=a, b=b, dist=round(d, 4), clash=round(v, 4)))
    return rows


def mech_vs_base(ts):
    """Everything that swings against the base over the motion t (0..1 swing, 1..2 fan), in the crown frame."""
    A = Wg.Parts()
    rows = []
    Mb = Wg.loc(Wg.T_base())
    base0 = None
    for t in ts:
        beta, s = Wg.beta_of(t), Wg.travel_of(t)
        Ms = Wg.loc(Wg.swing_mat(beta))
        sw = {k: v.moved(Ms) for k, v in A.swinging(s).items()}
        bs = {k: v.moved(Mb) for k, v in A.base(beta).items()}
        for a, sa in sw.items():
            for b, sb in bs.items():
                if bbox_gap(sa, sb) > 3.0:
                    continue
                d, v = clearance(sa, sb)
                rows.append(dict(t=round(t, 3), a=a, b=b, dist=round(d, 4), clash=round(v, 4)))
        if base0 is None:
            base0 = bs
            names = sorted(bs)
            for i, a in enumerate(names):
                for b in names[i + 1:]:
                    if bbox_gap(bs[a], bs[b]) > 3.0:
                        continue
                    d, v = clearance(bs[a], bs[b])
                    rows.append(dict(t=round(t, 3), a=a, b=b, dist=round(d, 4), clash=round(v, 4)))
    return rows


def gear_mesh(ts):
    """Each pinion against its gear over the motion, with the phases in wings.MESH."""
    A = Wg.Parts()
    out = []
    for t in ts:
        beta, s = Wg.beta_of(t), Wg.travel_of(t)
        sec = A.sector.moved(Wg.loc(Wg.RY(beta)))
        p24 = A.pinion24.moved(Wg.loc(Wg.pinion24_mat(beta)))
        cas = A.cassette.moved(Wg.loc(Wg.cassette_mat(s)))
        p16 = A.pinion16.moved(Wg.loc(Wg.pinion16_mat(s)))
        d1, v1 = clearance(sec, p24)
        d2, v2 = clearance(cas, p16)
        out.append(dict(t=round(t, 3), sector_pinion24=(round(d1, 3), round(v1, 3)), rack_pinion16=(round(d2, 3), round(v2, 3))))
    return out


def follower_paths():
    """Each follower's centre, in its cam plate's frame, against the slot's own centre line (her sketches)."""
    sk = json.load(open(os.path.join(HERE, 'source', 'her_sketches.json')))['sketches']
    out = {}
    for i, nm in enumerate(('01 Leading', '02 Middle', '03 Lower')):
        cs = sk['02 Compact cam cassette - 12 mm travel / %s cam track' % nm]
        spl = [c['pts'] for c in cs if 'pts' in c]
        arcs = [c for c in cs if c['t'] == 'SketchArc']
        # follower centre in the cassette's frame (the cassette moves -s in Y)
        devs = []
        for s in np.linspace(0, Wg.TRAVEL, 61):
            x, y = Wg.PEG[i]
            a = math.radians(Wg.rib_angle(i, s))
            px, py = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
            py += s                                  # into the cassette's frame
            # distance to the slot walls (two splines): inside the slot by min wall distance
            dmin = min(min(math.hypot(px - q[0], py - q[1]) for q in sp) for sp in spl)
            devs.append(dmin)
        ends = [(round(c['c'][0], 3), round(c['c'][1], 3)) for c in arcs]
        out[nm] = dict(min_wall_distance_of_centre=round(min(devs), 3), max=round(max(devs), 3),
                       slot_half_width=1.75, follower_radius=Wg.FOLLOWER_D / 2, end_arc_centres=ends)
    return out


def run_mech():
    t0 = time.time()
    svals = list(np.linspace(0, Wg.TRAVEL, 13)) + [0.25, 11.75]
    ts = list(np.linspace(0, 1, 34)) + list(np.linspace(1, 2, 13)[1:])
    chunks = [ts[k::8] for k in range(8)]
    with Pool(8) as pool:
        ra = pool.apply_async(mech_internal, (svals,))
        rg = pool.apply_async(gear_mesh, (list(np.linspace(0, 2, 9)),))
        rb = pool.map(mech_vs_base, chunks)
        internal, gears = ra.get(), rg.get()
    vs_base = [r for c in rb for r in c]
    return dict(internal=internal, vs_base=vs_base, gears=gears, follower_paths=follower_paths(),
                seconds=round(time.time() - t0, 1))


# ---------------------------------------------------------------------------------------------------------------
# Against the crown
# ---------------------------------------------------------------------------------------------------------------
SPACING = 0.6           # surface sample spacing, mm: a reported clearance is good to about this


def surface_points(tris, spacing=SPACING, seed=0):
    """Points spread over a triangle mesh, about one per spacing^2, plus every vertex."""
    rng = np.random.default_rng(seed)
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    n = np.floor(area / spacing ** 2 + rng.random(len(area))).astype(int)
    idx = np.repeat(np.arange(len(tris)), n)
    r1, r2 = rng.random(len(idx)), rng.random(len(idx))
    sq = np.sqrt(r1)
    pts = (1 - sq)[:, None] * a[idx] + (sq * (1 - r2))[:, None] * b[idx] + (sq * r2)[:, None] * c[idx]
    return np.concatenate([pts, tris.reshape(-1, 3)])


def master_trees():
    from scipy.spatial import cKDTree
    sys.path.insert(0, os.path.join(HERE, 'tools'))
    import scene
    cache = os.path.join(HERE, 'docs', '.scene.npz')
    sc = dict(np.load(cache)) if os.path.exists(cache) else scene.build()
    trees = {}
    for k, t in sc.items():
        t = t.astype(float)
        if k == 'headband/assembly_v4':
            c = t.mean(1)                        # the keystone is hidden in the master (the saddle replaces it)
            ks = (np.abs(c[:, 0]) < 27.5) & (c[:, 1] > 94) & (c[:, 1] < 112) & (c[:, 2] > -9) & (c[:, 2] < 17.5)
            t = t[~ks]
        if k.startswith('headband/') and k != 'headband/assembly_v4' and not k.startswith('headband/arm_infraorbital'):
            continue                             # in assembly_v4 already; the under-eye arms are not
        trees[k] = (cKDTree(surface_points(t)), t)
    return trees, scene


def head_clearance(pts, scene):
    """Approximate distance outside the head model (negative inside), per point."""
    zh = pts[:, 2] + scene.BAND_Z
    g = np.array([scene.crown_scale(z) for z in zh]) / scene.crown_scale(scene.BAND_Z)
    a, b = scene.HEAD_A * g, scene.HEAD_B * g
    q = np.sqrt((pts[:, 0] / a) ** 2 + (pts[:, 1] / b) ** 2)
    r_here = np.sqrt(pts[:, 0] ** 2 + pts[:, 1] ** 2) / np.maximum(q, 1e-9)
    d = (q - 1.0) * r_here
    d[(zh < -45.0) | (zh >= scene.HEAD_C)] = 99.0
    return d


def crown_poses(thetas):
    from mesh import triangles
    A = Wg.Parts()
    trees, scene = master_trees()
    rows = []
    for th in thetas:
        parts = A.crown(th)
        for name, shp in parts.items():
            if th != thetas[0] and name in A.base(0.0) and name != 'pinion24':
                continue                         # the base does not move: once is enough
            t, _ = triangles(shp, 0.05)
            pts = surface_points(t, seed=1)
            for mk, (tree, _) in trees.items():
                d, j = tree.query(pts, k=1, distance_upper_bound=12.0)
                dm = float(np.min(d))
                if dm < 12.0:
                    rows.append(dict(t=round(th, 3), part=name, master=mk, dist=round(dm, 3)))
            hc = float(np.min(head_clearance(pts, scene)))
            rows.append(dict(t=round(th, 3), part=name, master='head model', dist=round(hc, 3)))
    return rows


def run_crown():
    t0 = time.time()
    thetas = sorted(set([round(x, 4) for x in list(np.linspace(0, 1, 84)) + list(np.linspace(1, 2, 25))]))
    chunks = [[thetas[0]] + thetas[k + 1::8] for k in range(8)]
    with Pool(8) as pool:
        rr = pool.map(crown_poses, chunks)
    rows = [r for c in rr for r in c]
    best = {}
    for r in rows:
        k = (r['part'], r['master'])
        if k not in best or r['dist'] < best[k]['dist']:
            best[k] = r
    per_master = {}
    for (p, m), r in best.items():
        if m not in per_master or r['dist'] < per_master[m]['dist']:
            per_master[m] = r
    return dict(least_by_master=dict(sorted(per_master.items(), key=lambda kv: kv[1]['dist'])),
                least_by_pair=sorted(best.values(), key=lambda r: r['dist'])[:80],
                poses=len(thetas), spacing=SPACING, seconds=round(time.time() - t0, 1))


def summarise(rows, kind):
    """Least clearance per pair, and any clash."""
    best = {}
    for r in rows:
        k = (r['a'], r['b'])
        if k not in best or r['dist'] < best[k]['dist'] or r['clash'] > best[k]['clash']:
            best[k] = r
    out = []
    for k, r in sorted(best.items(), key=lambda kv: kv[1]['dist']):
        pair = key(*k)
        tag = 'slides' if pair in SLIDING else 'fixed' if pair in FIXED_TOGETHER else 'turns on' if pair in TURNS_ON else ''
        out.append(dict(r, kind=tag))
    return out


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'mech'
    res = json.load(open(OUT)) if os.path.exists(OUT) else {}
    if what in ('mech', 'all'):
        m = run_mech()
        res['mech'] = dict(internal=summarise(m['internal'], 'internal'), vs_base=summarise(m['vs_base'], 'base'),
                           gears=m['gears'], follower_paths=m['follower_paths'], seconds=m['seconds'])
        clashes = [r for r in res['mech']['internal'] + res['mech']['vs_base'] if r['clash'] > 1e-3
                   and (r['a'], r['b']) not in PRESS_FIT and (r['b'], r['a']) not in PRESS_FIT]
        res['mech']['press_fits'] = [r for r in res['mech']['internal'] + res['mech']['vs_base']
                                     if (r['a'], r['b']) in PRESS_FIT or (r['b'], r['a']) in PRESS_FIT]
        res['mech']['clashes'] = clashes
        print('mech: %d pairs, %d clashing, %.0f s' % (len(res['mech']['internal']) + len(res['mech']['vs_base']),
                                                      len(clashes), m['seconds']))
        for r in res['mech']['internal'][:25] + res['mech']['vs_base'][:40]:
            print('  %-20s %-20s %8.3f  clash %8.3f  %s %s' % (r['a'], r['b'], r['dist'], r['clash'], r['kind'],
                                                             's=%s' % r.get('s') if 's' in r else 't=%s' % r.get('t')))
        for g in res['mech']['gears']:
            print('  gears', g)
        print(json.dumps(res['mech']['follower_paths'], indent=1))
    if what in ('crown', 'all'):
        res['crown'] = run_crown()
        print('crown: %d poses, %.0f s' % (res['crown']['poses'], res['crown']['seconds']))
        for m, r in res['crown']['least_by_master'].items():
            print('  %-62s %8.3f  (%s at t %s)' % (m, r['dist'], r['part'], r['t']))
    json.dump(res, open(OUT, 'w'), indent=1)
