"""A new gimbal (print-in-place core) and yaw crank for the v3 printed eye. Why each change: README.md.

    <python with trimesh, manifold3d, shapely, networkx> -I fix_parts.py

Reads the v3 world export (eye repo c2/v2/world, c2/v2/shell), writes build/c2/print/parts/core_pip.stl and
yaw_crank.stl in their print poses, the native-frame meshes in build/, and prints the checks.
"""
import os, sys
import numpy as np, trimesh
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
E = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/c2')
OUT = os.path.join(HERE, 'build'); PARTS = os.path.join(OUT, 'c2/print/parts')

# --- Kai, 2026-12-08 ------------------------------------------------------------------------------------
SOLID_STUB = True          # the left stub's M3 bore (dia 3.2 in a dia 4.4 stub: 0.6 mm walls) filled
STUB_BORE = (-28.55, -20.45, 1.65)   # x from the stub's tip to the ring's inner face, and the fill radius
YAW_BAND_R = 19.99         # the yaw member's outer band, a sphere r 20.15 running 0.24 inside the ring: cut to
#                            this, for 0.40 (the pivots, r 18.6 and in, are untouched)
YAW_C, CRANK_Z0 = (36.0, -12.0), None   # yaw shaft in plan; the crank's plate is filled down to its lowest point
CRANK_SECTION_Z = -11.0    # the crank plate's mid-plane (YAW_CRANK_Z): its outline there is carried down
CRANK_BOSS_FILL_R = 3.0    # under the ball boss (r 3.4 in the plate) the fill is only r 3.0: the eye session's
#                            Fusion check found r 3.4 passing 0.04 from the back cover at the 36 deg pose (0.44 at 3.0)
YAW_PSI, YAW_CRANK_R, ARM = 88.0, 9.2, (4.2, 1.6)   # the crank's arm in the source: from r 4.2 out, half-width 1.6


def load(p):
    return trimesh.load(p, force='mesh')


def boolean(op, a, b):
    return getattr(trimesh.boolean, op)([a, b], engine='manifold', check_volume=False)


def overlap(a, b):
    i = boolean('intersection', a, b)
    return 0.0 if i.is_empty else i.volume


def section(m, z):
    s = m.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1))
    p, _ = s.to_2D(to_2D=np.eye(4))
    return unary_union(list(p.polygons_full))


def gap(a, b, z):
    return section(a, z).distance(section(b, z))


def rot(axis, deg, about=(0, 0, 0)):
    return trimesh.transformations.rotation_matrix(np.radians(deg), axis, about)


def pose(m, rots):
    m = m.copy()
    for ax, deg in rots:
        m.apply_transform(rot({'x': [1, 0, 0], 'y': [0, 1, 0]}[ax], deg))
    m.apply_translation(-m.bounds[0])
    return m


def xcyl(x0, x1, r):
    c = trimesh.creation.cylinder(radius=r, height=x1 - x0, sections=96)
    c.apply_transform(rot([0, 1, 0], 90))
    c.apply_translation(((x0 + x1) / 2, 0, 0))
    return c


def main():
    os.makedirs(PARTS, exist_ok=True)
    W = lambda n: load(os.path.join(E, 'v2/world', n + '.stl'))
    ring0, yaw0, fins, crank0 = W('gimbal_ring'), W('yaw_member'), W('fins'), W('yaw_crank')

    # --- the gimbal ---------------------------------------------------------------------------------
    ring = boolean('union', ring0, xcyl(*STUB_BORE)) if SOLID_STUB else ring0
    sphere = trimesh.creation.icosphere(subdivisions=6, radius=YAW_BAND_R)
    yaw = boolean('intersection', yaw0, sphere)
    print('ring: %.1f -> %.1f mm3 (stub bore filled: %s); yaw member %.1f -> %.1f mm3 (band to r %.2f)'
          % (ring0.volume, ring.volume, SOLID_STUB, yaw0.volume, yaw.volume, YAW_BAND_R))
    for z in (4.45, 4.0, 2.0, 0.0, -2.0):
        print('  ring to yaw member at z %+.2f (%.2f over the bed): %.2f mm, was %.2f'
              % (z, 4.5 - z, gap(ring, yaw, z), gap(ring0, yaw0, z)))
    pts, _ = trimesh.sample.sample_surface_even(yaw, 40000, seed=1)
    d = -trimesh.proximity.ProximityQuery(ring).signed_distance(pts)
    piv = np.linalg.norm(pts, axis=1) < 19.0
    print('  nearest ring: at the pivots %.3f mm, anywhere %.3f mm' % (d[piv].min(), d.min()))
    # the yaw member over its range, inside the ring (it only got smaller, but check the pivots stay clear)
    worst = min(-trimesh.proximity.ProximityQuery(ring).signed_distance(
        trimesh.transformations.transform_points(pts, rot([0, 1, 0], a))).max() for a in (-30, -15, 15, 30))
    print('  yaw member at +-15, +-30 deg: nearest ring %.3f mm' % worst)
    core = boolean('union', boolean('union', ring, yaw), fins)

    # --- the yaw crank: the plate carried down to the crank's lowest point, so it prints plate down, flat ---
    z0 = crank0.bounds[0][2]
    plate = section(crank0, CRANK_SECTION_Z)
    parts = [plate] if plate.geom_type == 'Polygon' else list(plate.geoms)
    crank = crank0
    # the yaw horn, grown about 0.2 all round, is kept out of the fill (its hub reaches down to z -12.4)
    horn = W('horn_yaw')
    keep_out = horn
    for v in ((0.2, 0, 0), (-0.2, 0, 0), (0, 0.2, 0), (0, -0.2, 0), (0, 0, 0.2), (0, 0, -0.2)):
        h = horn.copy(); h.apply_translation(v); keep_out = boolean('union', keep_out, h)
    from shapely.geometry import Point, Polygon as SPoly
    u = np.array([np.cos(np.radians(YAW_PSI)), np.sin(np.radians(YAW_PSI))]); v = np.array([-u[1], u[0]])
    c = np.array(YAW_C); ball = c + YAW_CRANK_R * u
    arm = SPoly([tuple(c + a * u + b * v) for a, b in ((ARM[0], -ARM[1]), (YAW_CRANK_R, -ARM[1]),
                                                        (YAW_CRANK_R, ARM[1]), (ARM[0], ARM[1]))])
    trim = Point(*ball).buffer(3.6, 128).difference(Point(*ball).buffer(CRANK_BOSS_FILL_R, 128)).difference(arm)
    parts = [q for q in (pp.difference(trim) for pp in parts) for q in ([q] if q.geom_type == 'Polygon' else list(q.geoms))
             if q.area > 0.05]
    for p in parts:
        ext = trimesh.creation.extrude_polygon(p, CRANK_SECTION_Z - z0)
        ext.apply_translation((0, 0, z0))
        crank = boolean('union', crank, boolean('difference', ext, keep_out))
    print('yaw crank: %.1f -> %.1f mm3, plate filled from z %.2f to %.2f' % (crank0.volume, crank.volume, z0, CRANK_SECTION_Z))

    # --- checks against the v3 printed eye -----------------------------------------------------------
    fixed = {n: load(os.path.join(E, 'v2/shell', n + '.stl')) for n in ('back_cover', 'front_frame', 'board_hatch')}
    for n in ('servo_yaw', 'servo_pitch', 'servo_upper', 'servo_lower', 'yaw_rod', 'horn_pitch'):
        fixed[n] = W(n)
    print('at rest, overlap mm3 (v3 parts in brackets):')
    for n, f in fixed.items():
        print('  %-12s ring %.2f (%.2f)  yaw %.2f (%.2f)  crank %.2f (%.2f)' % (
            n, overlap(ring, f), overlap(ring0, f), overlap(yaw, f), overlap(yaw0, f), overlap(crank, f), overlap(crank0, f)))
    print('  crank x its horn %.2f (%.2f)' % (overlap(crank, horn), overlap(crank0, horn)))
    rows = []
    for a in range(-30, 35, 5):         # the crank turns +-30 (ratio 1.00 to the eye's yaw)
        T = rot([0, 0, 1], a, (YAW_C[0], YAW_C[1], 0))
        c1 = crank.copy(); c1.apply_transform(T); c0 = crank0.copy(); c0.apply_transform(T)
        rows.append((a, sum(overlap(c1, f) for n, f in fixed.items() if n != 'yaw_rod'),
                     sum(overlap(c0, f) for n, f in fixed.items() if n != 'yaw_rod')))
    bad = [r for r in rows if r[1] > r[2] + 0.01]
    print('crank turned -30..+30 deg about the shaft: worse than v3 at %s' % (bad or 'no angle'))
    if bad:
        print('  ', rows)
    # nearest the filled underside comes to the cover, over the sweep
    under = boolean('difference', crank, crank0)
    up, _ = trimesh.sample.sample_surface_even(under, 6000, seed=2)
    q = trimesh.proximity.ProximityQuery(fixed['back_cover'])
    near = min(-q.signed_distance(trimesh.transformations.transform_points(up, rot([0, 0, 1], a, (YAW_C[0], YAW_C[1], 0)))).max()
               for a in range(-30, 35, 5))
    print('  the added underside to the back cover, over the sweep: nearest %.2f mm' % near)

    core_p, crank_p = pose(core, [('x', 180)]), pose(crank, [])
    core_p.export(os.path.join(PARTS, 'core_pip.stl')); crank_p.export(os.path.join(PARTS, 'yaw_crank.stl'))
    for n, m in (('ring', ring), ('yaw_member', yaw), ('yaw_crank', crank)):
        m.export(os.path.join(OUT, n + '_native.stl'))
    print('wrote core_pip %s, yaw_crank %s (plate down)' % (core_p.extents.round(2).tolist(), crank_p.extents.round(2).tolist()))


if __name__ == '__main__':
    main()
