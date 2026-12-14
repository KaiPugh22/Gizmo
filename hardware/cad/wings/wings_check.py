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
Wg.Parts.CHECK_LEADS = True   # the two servo lead stubs ride along (wings.py, README "Servo lead exits (2026-12-14)")
sys.path.insert(0, os.path.join(HERE, 'tools'))

OUT = os.path.join(HERE, 'check.json') if (Wg.WING_OUT == Wg.DESIGN_OUT and not Wg.HANGER_TRIM) else \
    os.path.join(HERE, 'whatif', 'check_out%g_trim%g.json' % (Wg.WING_OUT, Wg.HANGER_TRIM))   # what-ifs never touch check.json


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


# pairs that are meant to slide, sit or turn together (v3 names)
_B = ('blade_leading', 'blade_middle', 'blade_lower')
_C = ('cam_leading', 'cam_middle', 'cam_lower')
_K = ('rack_plate', 'cassette_spacer', 'cassette_clamp')       # the rack stack, bolted to the cam plates
SLIDING = {('follower_leading', 'cam_leading'), ('follower_middle', 'cam_middle'), ('follower_lower', 'cam_lower'),
           ('rack_plate', 'pinion16'), ('pinion16', 'spread_servo'), ('sector', 'turntable_screw'),
           ('sector', 'turntable_sleeve'), ('turntable_screw', 'turntable_sleeve')}
SLIDING |= {(b, 'pivot_bearings') for b in _B} | {(b, 'pivot_washers') for b in _B} | {(c, 'pivot_washers') for c in _C} | {(b, 'pivot_spacers') for b in _B} | {(b, 'pivot_top_spacer') for b in _B}
SLIDING |= {(c, 'pivot_spacers') for c in _C} | {(c, 'rear_spacer') for c in _C} | {(k, 'rear_spacer') for k in _K}
SLIDING |= {(c, 'block') for c in _C} | {(c, 'cap') for c in _C} | {(k, 'cap') for k in _K} | {(k, 'block') for k in _K}
SLIDING |= {('blade_lower', 'cap')}
# The mount's web (side_plate; the rail block is pad_plate, one piece with it) sits in the saddle's recess under the eye
# back plate's ear and on the straight arm's tab: the scene's saddle, straight arms and 3.0 back plate predate it, so
# those pairs are checked in Fusion (the master's check)
STALE_FOR = {}            # the scene is current since 2026-12-10 (tools/scene.py --current): the web's clamp shows as 0
CLAMPED = {'side_plate': ('eye_saddle', 'arm_straight', 'eye_backplate_alu')}   # the web in the saddle's recess, on the
                          # arm's tab, under the ear: touching by design


def stale(part, master_key):
    return any(m in master_key for m in STALE_FOR.get(part, ()))


FIXED_TOGETHER = {('pad_plate', 'side_plate'), ('side_plate', 'base_frame'), ('leaf', 'swing_servo'), ('pinion24', 'swing_servo'), ('leaf', 'base_frame'), ('pinion24', 'leaf'),
                  ('pad_plate', 'base_frame'), ('leaf_screws', 'leaf'), ('leaf_screws', 'base_frame'),
                  ('turntable_screw', 'turntable_washer'), ('turntable_sleeve', 'turntable_washer'),
                  ('base_frame', 'swing_servo'), ('cap_servo', 'swing_servo'), ('cap_servo', 'base_frame'),
                  ('hanger_bolt_a', 'base_frame'), ('hanger_bolt_b', 'base_frame'),        # heads on the plate
                  ('hanger_nut_a', 'pad_plate'), ('hanger_nut_b', 'pad_plate'),             # nuts on the window floors
                  ('hanger_nut_a', 'side_plate'), ('hanger_nut_b', 'side_plate'),
                  ('hanger_bolt_a', 'hanger_nut_a'), ('hanger_bolt_b', 'hanger_nut_b'),
                  ('cap_servo', 'leaf_screws'),
                  ('blade_leading', 'follower_leading'), ('block', 'spread_servo'), ('block', 'sector'), ('block', 'head_screws'),
                  ('sector', 'head_screws'), ('spread_servo', 'head_screws'), ('block', 'column_screws'),
                  ('cap', 'column_nuts'), ('cap', 'column_screws'), ('column_screws', 'column_nuts'),
                  ('pivot_spacers', 'pivot_bearings'), ('pivot_washers', 'pivot_bearings'), ('pivot_washers', 'pivot_spacers'),
                  ('pivot_washers', 'pivot_top_spacer'), ('column_screws', 'pivot_washers'), ('block', 'pivot_washers'), ('pivot_top_spacer', 'pivot_bearings'), ('pivot_top_spacer', 'cap'),
                  ('block', 'pivot_spacers'), ('block', 'rear_spacer'), ('cap', 'rear_spacer'),
                  ('column_screws', 'pivot_spacers'), ('column_screws', 'rear_spacer'),
                  ('column_screws', 'pivot_bearings'), ('column_screws', 'pivot_top_spacer'), ('column_nuts', 'pivot_top_spacer')}
FIXED_TOGETHER |= {('spread_lead', 'spread_servo'), ('spread_lead', 'block'), ('swing_lead', 'swing_servo'),
                   ('swing_lead', 'cap_servo')}      # the leads leave their servos' end faces through the slots
FIXED_TOGETHER |= {(c, 'carriage_bolts') for c in _C} | {(k, 'carriage_bolts') for k in _K}
FIXED_TOGETHER |= {(k, c) for k in _K for c in _C} | {(a, b) for i, a in enumerate(_K) for b in _K[i + 1:]}
PRESS_FIT = {('pinion16', 'spread_servo'), ('pinion24', 'swing_servo'),     # spline 4.8 into a 4.7 printed socket
             ('follower_leading', 'blade_leading'), ('follower_middle', 'blade_middle'),  # pins pressed
             ('follower_lower', 'blade_lower'),                              # into the 1.0 holes
             ('block', 'head_screws'),                                       # M2 servo screws into 1.6 pilots
             ('cap_servo', 'leaf_screws'),                                   # the leaf's M3s into 2.5 pilots in oak
             ('cap_servo', 'swing_servo'),                                   # the tabs pinched 0.05 in the oak recesses
             ('hanger_bolt_a', 'hanger_nut_a'), ('hanger_bolt_b', 'hanger_nut_b'),   # threads (modelled plain)
             ('cam_leading', 'carriage_bolts')}                              # M3 shank through plate 0's 3.0 (drive)
TURNS_ON = {('sector', 'pinion24'), ('sector', 'leaf'), ('turntable_sleeve', 'leaf'), ('turntable_screw', 'leaf'),
            ('turntable_washer', 'leaf'), ('turntable_washer', 'base_frame'),
            ('turntable_screw', 'base_frame')}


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


RACK_HEIGHTS = (8.55, 11.5, 13.45)       # W z: the rack plate's far face, middle and near face (README "Checks", Gears)


def slice_at(solid, z, x0=-60.0, x1=15.0):
    """A solid's section at W z, as a face (or faces), in its own frame."""
    from build123d import Box, Compound, Location
    sl = solid & Box(x1 - x0, 60, 0.02, align=None).moved(Location((x0, -30, z - 0.01)))
    fs = [f for f in sl.faces() if abs(f.normal_at().Z) > 0.999 and f.center().Z > z]
    return Compound(fs) if len(fs) > 1 else fs[0]


def rack_in_mesh(rack_sl, pin_sl, s, phases=(-2.0, 2.0)):
    """At travel s, the 16T's section turned off phase each way hits the rack's at every height given (2D: the sliced
    rack and drafted pinion are too slow for B-rep distance in 3D)."""
    r = {z: f.moved(Wg.loc(Wg.cassette_mat(s))) for z, f in rack_sl.items()}
    return all(clearance(r[z], pin_sl[z].moved(Wg.loc(Wg.pinion16_mat(s, phase=Wg.MESH['pinion16'] + d))), False)[0] < 1e-6
               for z in rack_sl for d in phases)


def gear_mesh(ts):
    """Each pinion against its gear over the motion, with the phases in wings.MESH."""
    A = Wg.Parts()
    rack_sl = {z: slice_at(A.rack_plate, z) for z in RACK_HEIGHTS}
    pin_sl = {z: slice_at(A.pinion16, z, -15.0, 15.0) for z in RACK_HEIGHTS}
    out = []
    for t in ts:
        beta, s = Wg.beta_of(t), Wg.travel_of(t)
        sec = A.sector.moved(Wg.loc(Wg.RY(beta)))
        p24 = A.pinion24.moved(Wg.loc(Wg.pinion24_mat(beta)))
        cas = A.rack_plate.moved(Wg.loc(Wg.cassette_mat(s)))
        p16 = A.pinion16.moved(Wg.loc(Wg.pinion16_mat(s)))
        d1, v1 = clearance(sec, p24)
        d2, v2 = clearance(cas, p16)
        # Truly in mesh, not just clear: turned off phase either way, each pinion must hit a tooth. An overlap check
        # alone passed the 16T with no tooth in reach (README "Checks", Gears).
        held24 = all(clearance(sec, A.pinion24.moved(Wg.loc(Wg.pinion24_mat(beta, phase=Wg.MESH['pinion24'] + d))), False)[0] < 1e-6
                     for d in (-3, 3))
        held16 = rack_in_mesh(rack_sl, pin_sl, s)
        out.append(dict(t=round(t, 3), sector_pinion24=(round(d1, 3), round(v1, 3)), rack_pinion16=(round(d2, 3), round(v2, 3)),
                        in_mesh_24=held24, in_mesh_16=held16))
    return out


def rack_mesh_2d(svals, heights=(8.55, 9.5, 10.5, 11.5, 12.5, 13.45)):
    """The rack plate and the drafted 16T over the whole travel, in 2D sections: least clearance at each height, the
    +-2 deg in-mesh test at RACK_HEIGHTS, and the least with the rack 0.14 toward the pinion (a 3.2 hole's slop)."""
    from build123d import Location
    A = Wg.Parts()
    rack_sl = {z: slice_at(A.rack_plate, z) for z in heights}
    pin_sl = {z: slice_at(A.pinion16, z, -15.0, 15.0) for z in heights}
    least = {z: (9.0, None) for z in heights}
    slop = 9.0
    held = []
    for s in svals:
        for z in heights:
            r = rack_sl[z].moved(Wg.loc(Wg.cassette_mat(s)))
            p = pin_sl[z].moved(Wg.loc(Wg.pinion16_mat(s)))
            d = clearance(r, p, False)[0]
            if d < least[z][0]:
                least[z] = (round(d, 4), round(s, 2))
            slop = min(slop, clearance(r.moved(Location((-0.14, 0, 0))), p, False)[0])
        held.append((round(s, 2), rack_in_mesh({z: rack_sl[z] for z in RACK_HEIGHTS},
                                                {z: pin_sl[z] for z in RACK_HEIGHTS}, s)))
    return dict(poses=len(svals), s_range=[min(svals), max(svals)], least_by_height=least,
                least_rack_0p14_toward_pinion=round(slop, 4), in_mesh_heights=RACK_HEIGHTS,
                not_in_mesh=[s for s, h in held if not h])


def drive():
    """Can the plate drive each follower, or does friction lock it? (README "How it moves", Drive.)

    At each travel s: the follower moves along its circle about the pivot (v), and slides along the slot relative to
    the plate (u, the plate moving -Y). The slot wall pushes along its normal; friction acts against u. When u and v
    point the same way, friction opposes the drive and it locks once mu >= tan(gamma), gamma the angle between them.
    When they oppose, friction helps and it never locks. A sliding steel crest on 6061 is mu ~0.15 greased, ~0.5 dry;
    a rolling 681ZZ is ~0.01; the M2 follower's sleeve (Kai's pick, 2026-12-10) turns on the screw, so its drag at the
    slot is the bore's mu x 1.0 / 1.5, about 0.08-0.10 for greased brass and 0.13-0.17 for greased PETG."""
    out = {}
    for i, nm in enumerate(Wg.RIB_NAMES):
        rows = []
        for s in [k * 0.25 for k in range(49)]:
            p = lambda q: np.array(Wg.mat_rz(Wg.rib_angle(i, q))[:2, :2] @ np.array(Wg.PEG[i]))
            h = 1e-4
            v = (p(s + h) - p(s - h)) / (2 * h)
            u = v - np.array([0.0, -1.0])
            vh, uh = v / np.linalg.norm(v), u / np.linalg.norm(u)
            c = float(np.clip(vh @ uh, -1, 1))
            g = math.degrees(math.acos(abs(c)))
            rows.append(dict(s=s, gamma_deg=round(g, 2), friction='opposes' if c > 0 else 'helps',
                             mu_lock=round(math.tan(math.radians(g)), 3) if c > 0 else None))
        locks = [r['mu_lock'] for r in rows if r['mu_lock'] is not None]
        out[nm] = dict(least_mu_lock=min(locks) if locks else None, rows=rows)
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
                       slot_half_width=1.75, follower_radius=Wg.FOLLOWER_D / 2, note='681ZZ (3.0) rolling in her 3.5 slot', end_arc_centres=ends)
    return out


def run_mech():
    t0 = time.time()
    svals = list(np.linspace(0, Wg.TRAVEL, 13)) + [0.25, 11.75]
    ts = list(np.linspace(0, 1, 34)) + list(np.linspace(1, 2, 13)[1:])
    chunks = [ts[k::8] for k in range(8)]
    rack_s = [round(-0.25 + 0.25 * k, 2) for k in range(51)]          # s -0.25..12.25, the range the README claims
    with Pool(8) as pool:
        ra = pool.apply_async(mech_internal, (svals,))
        rg = pool.apply_async(gear_mesh, (list(np.linspace(0, 2, 9)),))
        rr = [pool.apply_async(rack_mesh_2d, (rack_s[k::2],)) for k in range(2)]
        rb = pool.map(mech_vs_base, chunks)
        internal, gears = ra.get(), rg.get()
        rk = [r.get() for r in rr]
    vs_base = [r for c in rb for r in c]
    rack = dict(poses=sum(r['poses'] for r in rk), s_range=[rack_s[0], rack_s[-1]],
                least_by_height={z: min((r['least_by_height'][z] for r in rk), key=lambda v: v[0])
                                 for z in rk[0]['least_by_height']},
                least_rack_0p14_toward_pinion=min(r['least_rack_0p14_toward_pinion'] for r in rk),
                in_mesh_heights=RACK_HEIGHTS, not_in_mesh=sorted(s for r in rk for s in r['not_in_mesh']))
    return dict(internal=internal, vs_base=vs_base, gears=gears, rack_2d=rack, follower_paths=follower_paths(),
                drive=drive(), seconds=round(time.time() - t0, 1))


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
    cache = os.path.join(HERE, 'docs', '.scene_current.npz')    # the crown as it is now (tools/scene.py --current)
    sc = dict(np.load(cache)) if os.path.exists(cache) else scene.build_current()
    trees = {}
    for k, t in sc.items():
        t = t.astype(float)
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
                if stale(name, mk):
                    continue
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


def coverage_and_view():
    """Spread: share of the eye opening (disc r 26.5 about crown x 0, z 8, seen along y) the blades cover. And per pose,
    the share of each of the wearer's eyes' forward window (az +-35, el -15..35 deg, eyes at (+-31, 88, -48)) the wing
    blocks, everything counted (README "Checks")."""
    from mesh import triangles
    from scipy.ndimage import binary_dilation
    A = Wg.Parts()
    out = {}
    parts = A.crown(2.0)
    pts = np.concatenate([surface_points(triangles(v, 0.1)[0], 0.4) for k, v in parts.items() if k.startswith('blade')])
    img = np.zeros((120, 120), bool)
    ix, iz = np.round(pts[:, 0] * 2 + 60).astype(int), np.round((pts[:, 2] - 8) * 2 + 60).astype(int)
    ok = (ix >= 0) & (ix < 120) & (iz >= 0) & (iz < 120)
    img[iz[ok], ix[ok]] = True
    img = binary_dilation(img, iterations=1)
    yy, xx = np.mgrid[0:120, 0:120]
    disc = (xx - 60) ** 2 + (yy - 60) ** 2 <= (26.5 * 2) ** 2
    out['eye_opening_covered_spread'] = round(float((img & disc).sum() / disc.sum()), 3)
    L = Wg.LeftParts(A)
    view = {}
    for t, tag in ((0.0, 'folded'), (1.0, 'in'), (2.0, 'spread')):
        PR = np.concatenate([surface_points(triangles(v, 0.15)[0], 0.8) for v in A.crown(t).values()])
        PL = np.concatenate([surface_points(triangles(v, 0.15)[0], 0.8) for v in L.crown(t).values()])
        view[tag] = {'right wing': blocked(PR), 'left wing': blocked(PL), 'both wings': blocked(np.concatenate([PR, PL]))}
    out['view_blocked'] = view
    return out


def blocked(P):
    """Share of each eye's forward window (az +-35, el -15..35 deg) the points cover."""
    from scipy.ndimage import binary_dilation
    row = {}
    for side, ex in (('right eye', 31.0), ('left eye', -31.0)):
        v = P - np.array([ex, 88.0, -48.0])
        f = v[:, 1] > 5
        az = np.degrees(np.arctan2(v[f, 0], v[f, 1]))
        el = np.degrees(np.arctan2(v[f, 2], v[f, 1]))
        m = (np.abs(az) < 35) & (el > -15) & (el < 35)
        g = np.zeros((50, 70), bool)
        g[(el[m] + 15).astype(int).clip(0, 49), (az[m] + 35).astype(int).clip(0, 69)] = True
        row[side] = round(float(binary_dilation(g, iterations=1).mean()), 3)
    return row


def mesh_solid(T):
    """A B-rep solid sewn from a closed triangle mesh (as Fusion's check sees the master's mesh bodies)."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing, \
        BRepBuilderAPI_MakeSolid
    from OCP.gp import gp_Pnt
    from OCP.TopoDS import TopoDS
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.TopExp import TopExp_Explorer
    from build123d import Solid
    sew = BRepBuilderAPI_Sewing(1e-4)
    for tri in T:
        if np.linalg.norm(np.cross(tri[1] - tri[0], tri[2] - tri[0])) < 1e-10:
            continue
        poly = BRepBuilderAPI_MakePolygon(*[gp_Pnt(*map(float, v)) for v in tri], True)
        sew.Add(BRepBuilderAPI_MakeFace(poly.Wire(), True).Face())
    sew.Perform()
    ex = TopExp_Explorer(sew.SewedShape(), TopAbs_SHELL)
    mk = BRepBuilderAPI_MakeSolid()
    while ex.More():
        mk.Add(TopoDS.Shell(ex.Current()))
        ex.Next()
    return Solid(mk.Solid())


def pad_seat():
    """Each wing's mount (its rail block) against its hub cover, exactly: B-rep distance and common volume to a solid
    sewn from the master's own mesh (master/ref/built_eye_back.mesh.json), and the cover's underside over the mount."""
    d = json.load(open(Wg.HUB_MESH))['bodies']
    A = Wg.Parts()
    frames = {'R': Wg.pad_plate('R'), 'L': Wg.pad_plate('L')}
    out = {}
    for side, fr in frames.items():
        key = [k for k in d if k.startswith('hub_cover_%s ::' % side)][0]
        xyz = np.array(d[key]['xyz'], float).reshape(-1, 3)
        hub = mesh_solid(xyz[np.array(d[key]['idx'], int).reshape(-1, 3)])
        dist, vol = clearance(fr, hub)
        xs, zs = Wg.hub_underside(side)
        out[side] = dict(hub_solid_valid=bool(hub.is_valid), hub_volume_mm3=round(hub.volume, 1),
                         least_distance=round(dist, 3), common_volume_mm3=round(vol, 4),
                         designed_gap=Wg.PAD_GAP, underside_z=[round(float(z), 2) for z in zs[::4]])
    return out


def run_left():
    """The left wing: its own fin against its sweep, every part against the master, and the pair (README "Both
    wings"): BRep at the poses that matter, point clouds over every order of moving them."""
    from scipy.spatial import cKDTree
    from mesh import triangles
    t0 = time.time()
    A = Wg.Parts()
    L = Wg.LeftParts(A)
    base_names = set(A.base(0.0))
    frame = {}
    for t in list(np.linspace(0, 1, 23)) + list(np.linspace(1, 2, 5)):
        P = L.crown(t)
        for a in ('base_frame', 'pad_plate', 'side_plate'):
            for b, sb in P.items():
                if b in base_names or bbox_gap(P[a], sb) > 4:
                    continue
                d, v = clearance(P[a], sb)
                if (a, b) not in frame or d < frame[(a, b)]['dist']:
                    frame[(a, b)] = dict(a=a, b=b, t=round(t, 3), dist=round(d, 3), clash=round(v, 4))
    trees, scene = master_trees()
    best = {}
    for t in sorted(set(list(np.linspace(0, 1, 40)) + list(np.linspace(1, 2, 13)))):
        for name, shp in L.crown(t).items():
            if t > 0 and name in base_names and name != 'pinion24':
                continue
            pts = surface_points(triangles(shp, 0.05)[0], seed=1)
            for mk, (tree, _) in trees.items():
                if stale(name, mk):
                    continue
                d, _ = tree.query(pts, k=1, distance_upper_bound=12.0)
                if d.min() < 12 and (mk not in best or d.min() < best[mk]['dist']):
                    best[mk] = dict(part=name, t=round(t, 3), dist=round(float(d.min()), 3))
            h = float(head_clearance(pts, scene).min())
            if 'head model' not in best or h < best['head model']['dist']:
                best['head model'] = dict(part=name, t=round(t, 3), dist=round(h, 3))
    pair = []
    for tr, tl in ((1.0, 1.0), (1.5, 1.5), (2.0, 2.0), (2.0, 1.0), (2.0, 0.6), (0.8, 0.8)):
        PR, PL = A.crown(tr), L.crown(tl)
        w = dict(right_t=tr, left_t=tl, dist=99.0)
        for ka, sa in PR.items():
            for kb, sb in PL.items():
                if bbox_gap(sa, sb) > 8:
                    continue
                d, v = clearance(sa, sb)
                if d < w['dist']:
                    w = dict(right_t=tr, left_t=tl, dist=round(d, 3), clash=round(v, 4), right=ka, left=kb)
        pair.append(w)
    grid = [round(x, 3) for x in np.linspace(0, 2, 21)]
    clouds = {}
    for t in grid:
        clouds[t] = np.concatenate([surface_points(triangles(v, 0.15)[0], 1.0) for v in A.crown(t).values()])
    trees_r = {t: cKDTree(c) for t, c in clouds.items()}
    off = np.array(Wg.LEFT_OFFSET)

    def dmin(tr, tl):
        d, _ = trees_r[tr].query(clouds[tl] * np.array([-1.0, 1, 1]) + off, k=1, distance_upper_bound=10)
        return float(d.min())
    seqs = {'together': [(t, t) for t in grid],
            'left 0.1 behind the right': [(t, max(0, round(t - 0.1, 3))) for t in grid],
            'right first, then left': [(t, 0.0) for t in grid] + [(2.0, t) for t in grid],
            'left 0.1 ahead of the right (not allowed)': [(t, min(2, round(t + 0.1, 3))) for t in grid],
            'left first, then right (not allowed)': [(0.0, t) for t in grid] + [(t, 2.0) for t in grid]}
    orders = {}
    for k, pr in seqs.items():
        d, a, b = min((dmin(a, b), a, b) for a, b in pr)
        orders[k] = dict(least=round(d, 2), right_t=a, left_t=b)
    return dict(frame=sorted(frame.values(), key=lambda r: r['dist'])[:20],
                least_by_master=dict(sorted(best.items(), key=lambda kv: kv[1]['dist'])),
                pair_brep=pair, orders_point_cloud=orders, offset=Wg.LEFT_OFFSET, seconds=round(time.time() - t0, 1))


def overshoot(degs=(0, 1, 2, 3, 4, 5, 6, 7, 8, 10)):
    """The swing driven past its out end (BETA_OUT, the wing out at the side parallel to the eye; until 2026-12-11 the
    folded end was the stop): each swinging part's least distance to the crown as it is now (point clouds, 0.6), fan
    folded and spread, and the least B-rep distance from any swinging part to the base, per degree past (README
    "Checks", out overshoot)."""
    from mesh import triangles
    A = Wg.Parts()
    trees, scene = master_trees()
    pts = {s: {k: surface_points(triangles(v, 0.05)[0], seed=1) for k, v in A.swinging(s).items()} for s in (Wg.TRAVEL, 0.0)}
    rows = []
    for d in degs:
        beta = Wg.BETA_OUT - d
        M = Wg.swing_mat(beta)
        best = (99.0, None, None)
        for s in (Wg.TRAVEL, 0.0):
            for k, P in pts[s].items():
                Q = P @ M[:3, :3].T + M[:3, 3]
                for mk, (tree, _) in trees.items():
                    dd = float(tree.query(Q, k=1, distance_upper_bound=12.0)[0].min())
                    if dd < best[0]:
                        best = (dd, k, mk)
        R = Wg.loc(Wg.RY(beta))
        base = A.base(beta)
        bb = (99.0, None, None)
        for k, v in A.swinging(Wg.TRAVEL).items():
            sv = v.moved(R)
            for bk, bv in base.items():
                if (k, bk) in EXEMPT_OUT or bbox_gap(sv, bv) > 3.0:
                    continue
                dd = clearance(sv, bv, False)[0]
                if dd < bb[0]:
                    bb = (dd, k, bk)
        rows.append(dict(past_deg=d, least_to_crown=round(best[0], 2), part=best[1], crown_part=best[2],
                         least_to_base=round(bb[0], 2), base_pair=[bb[1], bb[2]]))
    return rows


# pairs that touch on purpose (the turntable's own bearing stack on the leaf and plate; the gear mesh is checked apart)
EXEMPT_OUT = {('sector', 'pinion24'), ('sector', 'leaf'), ('sector', 'leaf_screws'), ('turntable_screw', 'leaf'),
              ('turntable_sleeve', 'leaf'), ('turntable_washer', 'leaf'), ('turntable_screw', 'base_frame'),
              ('turntable_washer', 'base_frame'), ('turntable_sleeve', 'base_frame')}


def out_poses():
    """From folded out to BETA_OUT with the fan folded, then the fan spread there."""
    fold = Wg.BETA_IN - Wg.SWING
    return [(round(float(b), 3), Wg.TRAVEL) for b in np.linspace(fold, Wg.BETA_OUT, 10)] + \
           [(Wg.BETA_OUT, round(float(s), 3)) for s in np.linspace(Wg.TRAVEL, 0.0, 7)[1:]]


def out_chunk(poses):
    """Both wings at the given (beta, s): every swinging part against its own base (B-rep) and the crown (points)."""
    from mesh import triangles
    A = Wg.Parts()
    L = Wg.LeftParts(A)
    trees, scene = master_trees()
    base_names = set(A.base(0.0))
    own = set(L.OWN)
    rows, crown = [], []
    for beta, s in poses:
        for side, P in (('R', A.crown_at(beta, s)), ('L', L.crown_at(beta, s))):
            bases = {k: v for k, v in P.items() if k in base_names or k in own}
            for k, v in P.items():
                if k in bases:
                    continue
                for bk, bv in bases.items():
                    if (k, bk) in EXEMPT_OUT or bbox_gap(v, bv) > 3.0:
                        continue
                    d, vol = clearance(v, bv)
                    rows.append(dict(side=side, beta=beta, s=s, a=k, b=bk, dist=round(d, 4), clash=round(vol, 4)))
                pts = surface_points(triangles(v, 0.05)[0], seed=1)
                for mk, (tree, _) in trees.items():
                    if stale(k, mk):
                        continue
                    d = float(tree.query(pts, k=1, distance_upper_bound=12.0)[0].min())
                    if d < 12.0:
                        crown.append(dict(side=side, beta=beta, s=s, part=k, master=mk, dist=round(d, 3)))
                h = float(head_clearance(pts, scene).min())
                crown.append(dict(side=side, beta=beta, s=s, part=k, master='head model', dist=round(h, 3)))
    return rows, crown


def run_out():
    """The wing out at the side (Kai, 2026-12-11: "parallel to eye"): both wings over out_poses(), the gears in mesh
    out there, and the right wing against the left (they are at opposite sides, so only a sanity check)."""
    t0 = time.time()
    poses = out_poses()
    with Pool(8) as pool:
        res = pool.map(out_chunk, [poses[k::8] for k in range(8)])
    rows = [r for a, _ in res for r in a]
    crown = [r for _, c in res for r in c]
    best = {}
    for r in rows:
        k = (r['side'], r['a'], r['b'])
        if k not in best or r['dist'] < best[k]['dist'] or r['clash'] > best[k]['clash']:
            best[k] = r
    cb = {}
    for r in crown:
        k = (r['side'], r['master'])
        if k not in cb or r['dist'] < cb[k]['dist']:
            cb[k] = r
    A = Wg.Parts()
    gears = []
    for beta in (Wg.BETA_IN - Wg.SWING, Wg.BETA_OUT, Wg.BETA_OUT - 7.8):
        sec = A.sector.moved(Wg.loc(Wg.RY(beta)))
        d, v = clearance(sec, A.pinion24.moved(Wg.loc(Wg.pinion24_mat(beta))))
        held = all(clearance(sec, A.pinion24.moved(Wg.loc(Wg.pinion24_mat(beta, phase=Wg.MESH['pinion24'] + e))), False)[0] < 1e-6
                   for e in (-3, 3))
        gears.append(dict(beta=beta, dist=round(d, 3), clash=round(v, 3), in_mesh=held))
    vs_base = sorted(best.values(), key=lambda r: r['dist'])
    return dict(poses=poses, vs_base=vs_base[:30], clashes=[r for r in vs_base if r['clash'] > 1e-3],
                least_by_master=sorted(cb.values(), key=lambda r: r['dist'])[:30], gears=gears,
                seconds=round(time.time() - t0, 1))


def joint():
    """The hanger-to-plate joint, both wings (README "Base frame", the joint; the 2026-12-10 audit and recheck): the two
    bolts and two square nuts against each other and the parts round them; each nut seated on both of its window's
    floor fillets (as T1 leaves them: pushed 0.03 further down the bolt it meets both) and unable to turn (turned 20 deg
    either way it hits the walls); the tongue seated in the plate's pocket (touching, no overlap)."""
    from build123d import Axis, Location
    out = {}
    for side in ('R', 'L'):
        hb = Wg.hanger_bolts() if side == 'R' else Wg.hanger_bolts_left()
        mount = Wg.mount(side)
        plate = Wg.base_frame_part() if side == 'R' else Wg.base_frame_left()
        n = Wg.leaf_crown()[:3, 2] * (np.array([-1.0, 1, 1]) if side == 'L' else 1.0)
        pairs = {}
        names = sorted(hb)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                pairs[a + ' / ' + b] = [round(v, 3) for v in clearance(hb[a], hb[b])]
            for k, other in (('mount', mount), ('base plate', plate)):
                pairs[a + ' / ' + k] = [round(v, 3) for v in clearance(hb[a], other)]
        seat, turn = {}, {}
        sq = Wg.square_nut_seat()
        for tag in 'ab':
            nut = hb['hanger_nut_' + tag]
            c = nut.center()
            down = nut.moved(Location(tuple(-0.03 * n)))
            v = (down & mount)
            sols = [q for q in v.solids() if q.volume > 1e-6] if v is not None else []
            seat[tag] = dict(height_above_floor=sq['height'], contact_angle_deg=sq['angle_deg'],
                             sides_touching_when_pushed_0p03=len(sols), seated_on_both_fillets=len(sols) >= 2)
            hits = []
            for d in (-20.0, 20.0):                       # a free nut would pass 30 deg: it spins
                r = nut.rotate(Axis((c.X, c.Y, c.Z), tuple(n)), d)
                hits.append(clearance(r, mount)[1] > 1e-4)
            turn[tag] = all(hits)
        out[side] = dict(pairs=pairs, nut_seat=seat, nut_cannot_turn=turn, nut='square M3, DIN 562, 5.5 x 1.8',
                         window_w=Wg.TSLOT['win_w'], nut_diagonal=round(Wg.SQ_NUT['a'] * math.sqrt(2), 2),
                         tongue_seat=[round(v, 4) for v in clearance(mount, plate)])
    return out


def head_through_slot():
    """At assembly each blade drops onto its cam plate with the follower's head leading through her slot: the head's
    disc must fit inside the slot's outline at the follower's place (README "Assembly", step 4)."""
    from build123d import Location
    out = {}
    for i, nm in enumerate(Wg.RIB_NAMES):
        slot = Wg.her_slot_face(i)
        best = None
        for s in np.linspace(0, Wg.TRAVEL, 25):
            c = (np.linalg.inv(Wg.cassette_mat(s)) @ Wg.rib_mat(i, s) @ np.array([*Wg.PEG[i], 0, 1.0]))[:2]
            disc = Wg.poly_face(Wg.circle_pts(tuple(c), Wg.FOL_HEAD[0] / 2, 64))
            disc = disc.faces()[0] if hasattr(disc, 'faces') else disc
            left = disc - slot
            area = sum(f.area for f in left.faces()) if left is not None else 0.0
            if best is None or area < best[0]:
                best = (area, s)
        out[nm] = dict(head_d=Wg.FOL_HEAD[0], slot_width=3.5, area_outside_slot_mm2=round(best[0], 4), at_s=best[1],
                       passes=best[0] < 1e-3)
    return out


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
                           gears=m['gears'], rack_2d=m['rack_2d'], follower_paths=m['follower_paths'], drive=m['drive'],
                           seconds=m['seconds'])
        print('drive: least mu to lock', {k: v['least_mu_lock'] for k, v in m['drive'].items()})
        clashes = [r for r in res['mech']['internal'] + res['mech']['vs_base'] if r['clash'] > 1e-3
                   and (r['a'], r['b']) not in PRESS_FIT and (r['b'], r['a']) not in PRESS_FIT]
        res['mech']['press_fits'] = [r for r in res['mech']['internal'] + res['mech']['vs_base']
                                     if (r['a'], r['b']) in PRESS_FIT or (r['b'], r['a']) in PRESS_FIT]
        res['mech']['clashes'] = clashes
        res['mech']['gears_not_in_mesh'] = [g for g in m['gears'] if not (g['in_mesh_24'] and g['in_mesh_16'])]
        print('gears not truly in mesh at %d poses' % len(res['mech']['gears_not_in_mesh']))
        print('rack, 2D over s %s: %s' % (m['rack_2d']['s_range'], json.dumps({k: v for k, v in m['rack_2d'].items()
                                                                               if k != 's_range'})))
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
    if what in ('joint', 'mech', 'all'):
        res['joint'] = joint()
        res['head_through_slot'] = head_through_slot()
        print(json.dumps({'joint': res['joint'], 'head_through_slot': res['head_through_slot']}, indent=1))
    if what in ('over', 'all'):
        res['overshoot'] = overshoot()
        for r in res['overshoot']:
            print('  past out %(past_deg)2d deg: %(least_to_crown)5.2f to the crown (%(part)s / %(crown_part)s), %(least_to_base)5.2f to the base %(base_pair)s' % r)
    if what in ('out', 'all'):
        res['out'] = run_out()
        print('out: %d poses, %d clashes, %.0f s' % (len(res['out']['poses']), len(res['out']['clashes']), res['out']['seconds']))
        for r in res['out']['vs_base'][:12]:
            print('  base  %(side)s beta %(beta)6.1f s %(s)5.1f  %(a)-20s %(b)-16s %(dist)7.3f  clash %(clash)7.3f' % r)
        for r in res['out']['least_by_master'][:12]:
            print('  crown %(side)s beta %(beta)6.1f s %(s)5.1f  %(part)-20s %(master)-50.50s %(dist)7.3f' % r)
        print('  gears', res['out']['gears'])
    if what in ('pad', 'all'):
        res['pad_seat'] = pad_seat()
        print(json.dumps(res['pad_seat'], indent=1))
    if what in ('left', 'all'):
        res['left'] = run_left()
        print(json.dumps({k: v for k, v in res['left'].items() if k != 'frame'}, indent=1))
    if what in ('view', 'all'):
        res['coverage'] = coverage_and_view()
        print(json.dumps(res['coverage'], indent=1))
    json.dump(res, open(OUT, 'w'), indent=1)
