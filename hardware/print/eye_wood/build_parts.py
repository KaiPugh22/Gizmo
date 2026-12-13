"""The printed parts that go with the CNC-cut oak eye front. Why each choice: README.md beside this file.

    <python with trimesh, manifold3d, shapely, networkx> -I build_parts.py [out dir]

Writes <out>/c2/print/parts/*.stl in their print poses, for the eye project's build_plate.py
(THIRDEYE_ROOT=<out>, THIRDEYE_VER=c2), and prints a line per part plus the fit checks.

Inputs, all read-only:
- the eye repo's v63 shell (c2/shell) and world (c2/world), v3 world (c2/v2/world);
- today's v3 print parts (../eye/build_v3/c2/print/parts) for the parts that need nothing changed;
- the master's back_skirt.json and eye_pivot.json (the cover the master proposes for the wooden front);
- the oak front as cut (../../cnc/block1/front2), brought into the eye's native frame by its six screw holes.
"""
import json, os, sys, itertools
import numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(os.path.dirname(HERE))
EYE = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/c2')
V3_PARTS = os.path.join(HW, 'print/eye/build_v3/c2/print/parts')
MASTER = os.path.join(HW, 'cad/master')
FRONT = os.path.join(HW, 'cnc/block1/front2')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'build')
PARTS = os.path.join(OUT, 'c2/print/parts')

# --- the wooden front's six screws (master FRONT_SCREWS), native x, y, and the screw that goes in ----
FRONT_SCREWS = [((62.0, 32.0), 'M2.5 x 20'), ((62.0, -32.0), 'M2.5 x 20'),
                ((19.5, 28.5), 'M2.5 x 20'), ((19.5, -28.5), 'M2.5 x 20'),
                ((-19.3, 23.0), 'M2.5 x 10'), ((-19.3, -23.0), 'M2.5 x 10')]
# M2.5 brass heat-set insert, pressed in from the split face; then room for the screw's tip.
INSERT_D, INSERT_L = 3.6, 4.6
TIP_D, TIP_L = 2.3, 10.0        # takes M2.5 x 20 at the top corners and shoulders, x 10 to x 14 on the rim
# v63's own frame-to-cover pilots (dia 2.1): filled. (59, +-32) sits 3 mm from the new hole at (62, +-32).
OLD_PILOTS = [(59.0, 32.0), (59.0, -32.0), (26.0, 31.0), (26.0, -31.0)]
OLD_PILOT_FILL_R = 1.25
# the master's back plate screws into the cover from behind (fusion_master.py PLATE_SCREWS, COVER_PILOT)
PLATE_SCREWS = [(-24.82, 17.38), (-24.82, -17.38), (-12.81, 27.46), (-12.81, -27.46)]
COVER_PILOT = (2.1, 7.0)
BLOCK_SEAT_X1, BLOCK_SEAT_Y = -28.55, 4.1   # the split face made flat under the separate pivot block
KEEP_LIP = False               # the cover's 1 mm register lip: off, so the split face prints flat (README)
SKIRT_SECTION_Z = 2.0         # the master's skirt: the front's footprint is its section here
SKIRT_MIN_MM3 = 5.0
CORE_SPLIT_X = 36.4            # the core: v3 everywhere, v63 beyond this (the pitch boss and horn end)


def load(p):
    return trimesh.load(p, force='mesh')


def boolean(op, a, b):
    return getattr(trimesh.boolean, op)([a, b], engine='manifold', check_volume=False)


def box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=(x1 - x0, y1 - y0, z1 - z0))
    b.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    return b


def zcyl(x, y, z0, z1, r, sections=64):
    c = trimesh.creation.cylinder(radius=r, height=z1 - z0, sections=sections)
    c.apply_translation((x, y, (z0 + z1) / 2))
    return c


def xcyl(x0, x1, r, teardrop_cap=None, sections=64):
    """A bore along x on the axis y = z = 0. With teardrop_cap, a 45 degree teardrop pointing +z, cut flat
    at that z: the cover prints back-down, so +z is up and the bore's roof prints as two 45 degree slopes."""
    if teardrop_cap is None:
        poly = Polygon([(r * np.cos(t), r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, sections, endpoint=False)])
    else:
        # (u, v) = (y, z): the circle's lower 270 degrees, then the two 45 degree flanks meeting at the tip
        arc = [(r * np.cos(t), r * np.sin(t)) for t in np.linspace(np.radians(135), np.radians(405), sections)]
        tip = r * np.sqrt(2)
        if tip <= teardrop_cap:
            pts = arc + [(0.0, tip)]
        else:                       # cut flat at the cap: the flanks stop where they reach it
            h = tip - teardrop_cap
            pts = arc + [(h, teardrop_cap), (-h, teardrop_cap)]
        poly = Polygon(pts).buffer(0)
    # extrude in the (y, z) plane along x
    m = trimesh.creation.extrude_polygon(poly, x1 - x0)          # (u, v, w) = (y, z, x)
    m.vertices = m.vertices[:, [2, 0, 1]] + np.array([x0, 0, 0])
    if np.linalg.det(np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])) < 0:
        m.invert()
    return m


def box2d(x0, x1, y0, y1):
    return Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def outer(section):
    """Filled outline of a section: exteriors only, unioned, holes filled."""
    u = unary_union([Polygon(p.exterior) for p in section.polygons_full]).buffer(0)
    parts = [u] if u.geom_type == 'Polygon' else list(u.geoms)
    return unary_union([Polygon(q.exterior) for q in parts])


def section(mesh, z):
    s = mesh.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1))
    p2, T = s.to_2D(to_2D=np.eye(4))
    return outer(p2)


def outer_union(polys):
    u = unary_union(polys).buffer(0)
    parts = [u] if u.geom_type == 'Polygon' else list(u.geoms)
    return unary_union([Polygon(q.exterior) for q in parts])


def prisms(poly, z0, z1, min_area=0.5):
    """One closed prism per polygon piece (slivers under min_area dropped)."""
    poly = poly.buffer(0)
    parts = [poly] if poly.geom_type == 'Polygon' else list(poly.geoms)
    ms = []
    for p in parts:
        p = p.simplify(0.01)
        if p.area < min_area or p.geom_type != 'Polygon':
            continue
        m = trimesh.creation.extrude_polygon(p, z1 - z0)
        m.apply_translation((0, 0, z0))
        ms.append(m)
    return ms


# --- the oak front, in the eye's native frame ---------------------------------------------------------
def wood_front():
    holes = json.load(open(os.path.join(FRONT, 'holes.json')))
    pts = np.array([(f['x'], f['y']) for h in holes for f in h['faces'][:1] if abs(f['d'] - 3.2) < 0.01])
    nat = np.array([s[0] for s in FRONT_SCREWS])
    best = None
    for perm in itertools.permutations(range(6)):
        B = nat[list(perm)]
        A = pts * np.array([1, -1])      # the block's z runs from the front face to the back: mirror y too
        ca, cb = A.mean(0), B.mean(0)
        U, s, Vt = np.linalg.svd((A - ca).T @ (B - cb))
        R = (U @ Vt).T
        if np.linalg.det(R) < 0:
            continue
        err = np.abs((A - ca) @ R.T + cb - B).max()
        if best is None or err < best[0]:
            best = (err, R, ca, cb)
    err, R, ca, cb = best
    assert err < 0.01, err
    m = load(os.path.join(FRONT, 'parts/eye_front.stl'))
    v = m.vertices.copy()
    v[:, :2] = (v[:, :2] * np.array([1, -1]) - ca) @ R.T + cb
    v[:, 2] = 21.0 - v[:, 2]
    w = trimesh.Trimesh(v, m.faces, process=True)
    trimesh.repair.fix_normals(w)
    return w, err


# --- the back cover ------------------------------------------------------------------------------------
def skirt_ramp(prof):
    """Everything between the split face and the side wall's back edge z(x), as a solid across y."""
    xs = [p[0] for p in prof]
    poly = Polygon([(x, z) for x, z in prof] + [(xs[-1] + 20, prof[-1][1]), (xs[-1] + 20, 0.0), (xs[0], 0.0)])
    m = trimesh.creation.extrude_polygon(poly, 200)                # (u, v, w) = (x, z, y)
    m.vertices = m.vertices[:, [0, 2, 1]] + np.array([0, -100, 0])
    m.invert()
    trimesh.repair.fix_normals(m)
    return m


def pivot_nose():
    d = json.load(open(os.path.join(MASTER, 'eye_pivot.json')))
    block = None
    cuts = []
    for s in d['caps'][0]['solids']:
        if 'box' in s:
            g = box(*s['box'])
        else:
            c = s['cyl']
            p0, p1 = np.array(c['p0']), np.array(c['p1'])
            if abs(p1[0] - p0[0]) > 1e-6:          # a bore along x: done below, as teardrops
                cuts.append((min(p0[0], p1[0]), max(p0[0], p1[0]), c['r']))
                continue
            g = zcyl(p0[0], p0[1], p0[2], p1[2], c['r'])
        if s['op'] == 'add':
            block = g if block is None else boolean('union', block, g)
        else:
            block = boolean('difference', block, g)
    # trim the tip to the cover's end, r 33.7 about the native z axis
    block = boolean('intersection', block, zcyl(0, 0, -1, 6, 33.7, sections=360))
    return block, cuts


def back_cover(wood):
    cover = load(os.path.join(EYE, 'shell/back_cover.stl'))
    log = []
    # 1. the skirt, as the master builds it (fusion_master.py stage_backcover)
    prof = json.load(open(os.path.join(MASTER, 'back_skirt.json')))['profile_xz']
    # the front's footprint: its back face's outline, from sections near the split face, holes filled
    foot = outer_union([section(wood, z) for z in (0.3, 1.0, SKIRT_SECTION_Z)])
    cfoot = outer_union([section(cover, z) for z in (-0.05, -2, -5, -10, -15, -20, -25, -30)])
    ring = foot.difference(cfoot)
    ramp = skirt_ramp(prof)
    pieces = []
    for pr in prisms(ring, -40, 0.0):
        i = boolean('intersection', pr, ramp)
        pieces += [q for q in i.split(only_watertight=False) if q.volume > SKIRT_MIN_MM3]
    for q in pieces:
        cover = boolean('union', cover, q)
    log.append('skirt %.2f cm3 in %d piece(s)' % (sum(p.volume for p in pieces) / 1000, len(pieces)))
    # 2. fill v63's own four pilots
    for (x, y) in OLD_PILOTS:
        cover = boolean('union', cover, boolean('intersection', zcyl(x, y, -12, 0.0, OLD_PILOT_FILL_R),
                                                 cover.convex_hull))
    # 3. the printed pivot block over the M3 pitch axle. The master draws it as cover material, but the
    #    cover prints split face down (as every eye plate has), so a block standing 4.2 proud of that face
    #    would carry the whole cover on its 39 mm2 top. So it is its own part, glued onto the split face,
    #    which is made flat under it (the register lip there goes: the oak pocket replaces the rebate).
    block, cuts = pivot_nose()
    if KEEP_LIP:
        cover = boolean('difference', cover, box(-34.5, BLOCK_SEAT_X1, -BLOCK_SEAT_Y, BLOCK_SEAT_Y, 0.0, 1.5))
    else:
        # the register lip (z 0..1) is the cover's whole first layer when it prints split face down, which
        # leaves the skirt starting 1 mm over the bed with nothing under it. Without the lip the split face,
        # skirt and all, is the first layer. The six screws and the pivot block locate the cover; the oak's
        # 1.15 rebate for the lip stays empty, inside the joint.
        cover = boolean('difference', cover, box(-60, 90, -60, 60, 0.0, 3.0))
    for (x0, x1, r) in cuts:
        tear = xcyl(x0, x1, r, teardrop_cap=3.5)
        cover = boolean('difference', cover, tear)
        block = boolean('difference', block, tear)
    log.append('pivot block separate, %.1f mm3' % block.volume)
    # 4. the six screws through the oak: M2.5 inserts from the split face
    for (x, y), _ in FRONT_SCREWS:
        cover = boolean('difference', cover, zcyl(x, y, -INSERT_L, 1.5, INSERT_D / 2))
        cover = boolean('difference', cover, zcyl(x, y, -TIP_L, 0.0, TIP_D / 2))
    # 5. the back plate's four pilots, from the cover's rear face
    for (x, y) in PLATE_SCREWS:
        loc, _, _ = cover.ray.intersects_location([[x, y, -60.0]], [[0, 0, 1.0]])
        zb = loc[:, 2].min()
        cover = boolean('difference', cover, zcyl(x, y, zb - 1, zb + COVER_PILOT[1], COVER_PILOT[0] / 2))
    cover, dropped = drop_slivers(cover)
    log.append('%.2f cm3, one body (%d zero-volume slivers from the booleans dropped)' % (cover.volume / 1000, dropped))
    return cover, block, log


def drop_slivers(mesh, min_mm3=1.0):
    import manifold3d as mf
    m = mf.Manifold(mf.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32),
                            tri_verts=np.asarray(mesh.faces, np.uint32)))
    parts = m.decompose()
    keep = [p for p in parts if p.volume() >= min_mm3]
    out = keep[0]
    for p in keep[1:]:
        out = out + p
    g = out.to_mesh()
    return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts)), len(parts) - len(keep)


# --- the core: v3's printable core, with v63's pitch end -------------------------------------------------
def core():
    v3 = [load(os.path.join(EYE, 'v2/world', n + '.stl')) for n in ('gimbal_ring', 'yaw_member', 'fins')]
    v63_ring = load(os.path.join(EYE, 'world/gimbal_ring.stl'))
    ring3 = boolean('difference', v3[0], box(CORE_SPLIT_X, 80, -40, 40, -40, 40))
    end63 = boolean('intersection', v63_ring, box(CORE_SPLIT_X, 80, -40, 40, -40, 40))
    ring = boolean('union', ring3, end63)
    whole = boolean('union', boolean('union', ring, v3[1]), v3[2])
    return whole, ring


def pose(mesh, rots):
    m = mesh.copy()
    for ax, deg in rots:
        axis = {'x': [1, 0, 0], 'y': [0, 1, 0], 'z': [0, 0, 1]}[ax]
        m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(deg), axis))
    b = m.bounds
    m.apply_translation((-b[0][0], -b[0][1], -b[0][2]))
    return m


def clash(a, b):
    i = boolean('intersection', a, b)
    return 0.0 if i.is_empty else i.volume


def main():
    os.makedirs(PARTS, exist_ok=True)
    wood, err = wood_front()
    print('oak front in the native frame: screw holes fit to %.3f mm, %.1f cm3' % (err, wood.volume / 1000))
    cover, block, log = back_cover(wood)
    print('back_cover: ' + '; '.join(log))
    whole, ring = core()
    print('core_pip: v3 core with v63 beyond x %.1f, %.1f mm3' % (CORE_SPLIT_X, whole.volume))

    # the fit checks, at rest, against the wood and the v63 world (whose servo layout the wood was cut for)
    world = {n[:-4]: load(os.path.join(EYE, 'world', n)) for n in sorted(os.listdir(os.path.join(EYE, 'world')))}
    v3w = {n: load(os.path.join(EYE, 'v2/world', n + '.stl')) for n in ('eyeball', 'eyeball_pin', 'upper_lid', 'lower_lid')}
    mine = {'core (hybrid)': whole, 'eyeball v3': v3w['eyeball'], 'upper_lid v3': v3w['upper_lid'],
            'lower_lid v3': v3w['lower_lid']}
    print('at rest, mm3 overlapping:')
    print('  cover x wood %.2f, pivot block x wood %.2f, x cover %.2f, x core %.2f' % (
        clash(cover, wood), clash(block, wood), clash(block, cover), clash(block, whole)))
    for n, m in world.items():
        if n in ('gimbal_ring', 'yaw_member', 'fins', 'eyeball', 'upper_lid', 'lower_lid'):
            continue
        c = clash(cover, m)
        if c > 0.01:
            print('  cover x %s %.2f' % (n, c))
    for n, m in mine.items():
        print('  %-14s x wood %.2f, x cover %.2f' % (n, clash(m, wood), clash(m, cover)))
        for k in ('servo_pitch', 'horn_pitch', 'servo_yaw', 'horn_yaw', 'servo_upper', 'servo_lower'):
            c = clash(m, world[k])
            if c > 0.01:
                print('      x %s %.2f' % (k, c))

    out = {'back_cover': pose(cover, [('x', 180)]), 'core_pip': pose(whole, [('x', 180)]),
           'pivot_block': pose(block, [])}      # its glue face (the split face, z 0) on the bed
    for n, m in out.items():
        m.export(os.path.join(PARTS, n + '.stl'))
        print('wrote %-12s %s' % (n, m.extents.round(2).tolist()))
    # the v63 hatch, which fits the v63 cover, flat as the v2 plate printed it
    trimesh.load(os.path.join(HW, 'print/eye/build_v2/c2/print/parts/board_hatch.stl')).export(
        os.path.join(PARTS, 'board_hatch.stl'))
    for n in ('eyeball', 'eyeball_pin_1', 'eyeball_pin_2', 'eyeball_pin_3', 'eyeball_pin_4', 'upper_lid',
              'lower_lid', 'link_lower', 'link_upper', 'socket_lower', 'socket_upper', 'yaw_crank', 'yaw_rod'):
        trimesh.load(os.path.join(V3_PARTS, n + '.stl')).export(os.path.join(PARTS, n + '.stl'))
    wood.export(os.path.join(OUT, 'oak_front_native.stl'))
    cover.export(os.path.join(OUT, 'back_cover_native.stl'))
    block.export(os.path.join(OUT, 'pivot_block_native.stl'))
    whole.export(os.path.join(OUT, 'core_native.stl'))


if __name__ == '__main__':
    main()
