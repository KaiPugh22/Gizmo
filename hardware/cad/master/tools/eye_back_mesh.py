"""Mesh helpers for eye_back_split.py: booleans (manifold), prisms from shapely outlines, sections, the master's
v63 bodies and the oak front as cut. Frame: the eye's native one (x up the module, y across, z out of the face,
split face z = 0), mm. Needs trimesh, manifold3d, shapely, networkx, rtree."""
import itertools
import json
import math
import os

import numpy as np
import trimesh
import manifold3d as mf
from shapely.geometry import Polygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.normpath(os.path.join(HERE, '..'))
HW = os.path.normpath(os.path.join(MASTER, '..', '..'))
FRONT2 = os.path.join(HW, 'cnc', 'block1', 'front2')     # the oak front as cut (2026-12): never changed here


# --- solids ------------------------------------------------------------------------------------------------
def to_mf(m):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, np.float32),
                               tri_verts=np.asarray(m.faces, np.uint32)))


def from_mf(x):
    g = x.to_mesh()
    return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)


def boolean(op, a, b):
    return getattr(trimesh.boolean, op)([a, b], engine='manifold', check_volume=False)


def union_all(ms):
    out = to_mf(ms[0])
    for m in ms[1:]:
        out = out + to_mf(m)
    return from_mf(out)


def clash(a, b):
    i = boolean('intersection', a, b)
    return 0.0 if i.is_empty else i.volume


def box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=(x1 - x0, y1 - y0, z1 - z0))
    b.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    return b


def zcyl(x, y, z0, z1, r, sections=64):
    c = trimesh.creation.cylinder(radius=r, height=z1 - z0, sections=sections)
    c.apply_translation((x, y, (z0 + z1) / 2))
    return c


def axis_cyl(p0, p1, r, sections=64):
    """A cylinder from point p0 to p1."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    return trimesh.creation.cylinder(radius=r, segment=np.array([p0, p1]), sections=sections)


def axis_prism(poly2d, origin, axis, z0, z1):
    """A prism of a 2D outline (in a plane normal to `axis`, x of the plane along native x projected) from z0 to z1
    along the axis, starting at `origin`."""
    a = np.asarray(axis, float); a /= np.linalg.norm(a)
    u = np.array([1.0, 0, 0]) - a * a[0]; u /= np.linalg.norm(u)
    v = np.cross(a, u)
    m = trimesh.creation.extrude_polygon(poly2d, z1 - z0)
    m.apply_translation((0, 0, z0))
    R = np.eye(4); R[:3, 0], R[:3, 1], R[:3, 2] = u, v, a; R[:3, 3] = origin
    m.apply_transform(R)
    return m


def drop_slivers(mesh, min_mm3=1.0):
    parts = to_mf(mesh).decompose()
    keep = [p for p in parts if p.volume() >= min_mm3]
    out = keep[0]
    for p in keep[1:]:
        out = out + p
    return from_mf(out), len(parts) - len(keep)


def mesh_of(d):
    m = trimesh.Trimesh(np.array(d['xyz'], float).reshape(-1, 3), np.array(d['idx'], int).reshape(-1, 3), process=True)
    trimesh.repair.fix_normals(m)
    return m


def pose(mesh, rots):
    m = mesh.copy()
    for ax, deg in rots:
        axis = {'x': [1, 0, 0], 'y': [0, 1, 0], 'z': [0, 0, 1]}[ax]
        m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(deg), axis))
    b = m.bounds
    m.apply_translation((-b[0][0], -b[0][1], -b[0][2]))
    return m


# --- 2D -----------------------------------------------------------------------------------------------------
def poly_parts(g):
    if g is None or g.is_empty:
        return []
    return [g] if g.geom_type == 'Polygon' else [q for q in getattr(g, 'geoms', []) if q.geom_type == 'Polygon']


def box2d(x0, x1, y0, y1):
    return Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def stadium(x0, x1, y, w):
    """A slot from x0 to x1 (centres of its round ends) at y, w wide."""
    from shapely.geometry import LineString
    return LineString([(x0, y), (x1, y)]).buffer(w / 2, 32)


def full_section(mesh, z):
    s = mesh.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1))
    if s is None:
        return Polygon()
    p, _ = s.to_2D(to_2D=np.eye(4))
    return unary_union(list(p.polygons_full)).buffer(0)


def outer(g):
    return unary_union([Polygon(q.exterior) for q in poly_parts(g.buffer(0))])


def section_outer(mesh, z):
    return outer(full_section(mesh, z))


def outer_union(polys):
    return outer(unary_union(polys))


def prism(poly, z0, z1):
    ms = []
    for p in poly_parts(poly.buffer(0)):
        p = p.simplify(0.005)
        if p.area < 0.01:
            continue
        m = trimesh.creation.extrude_polygon(p, z1 - z0)
        m.apply_translation((0, 0, z0))
        ms.append(m)
    return union_all(ms) if len(ms) > 1 else ms[0]


def open_round(region, r):
    """What a round tool of radius r can cut inside `region`."""
    return region.buffer(-r, join_style=1).buffer(r, join_style=1)


# --- the master's eye ---------------------------------------------------------------------------------------
def master_bodies():
    return json.load(open(os.path.join(MASTER, 'ref', 'eye_v63_bodies.mesh.json')))


def master_front():
    d = json.load(open(os.path.join(MASTER, 'ref', 'eye_front_built.mesh.json')))
    return mesh_of(d['front (proposal, wood)'])


def band_to_native(v):
    """The master's Eye() at EYE_TILT 0, EYE_Z0 8, EYE_SINK 2.35: band (X, Y, Z) -> native (Z - 8, X, Y - 121.54).
    Checked: the front in both reference files agrees to 0.005 mm."""
    return np.c_[v[:, 2] - 8.0, v[:, 0], v[:, 1] - 121.54]


def master_built(key):
    d = json.load(open(os.path.join(MASTER, 'ref', 'built_eye_back.mesh.json')))['bodies'][key]
    m = mesh_of(d)
    m.vertices = band_to_native(m.vertices)
    trimesh.repair.fix_normals(m)
    return m


def skirt_ramp(prof):
    """Everything between the split face and the cover's side-wall back edge z(x) (back_skirt.json), across y."""
    xs = [p[0] for p in prof]
    poly = Polygon([(x, z) for x, z in prof] + [(xs[-1] + 20, prof[-1][1]), (xs[-1] + 20, 0.0), (xs[0], 0.0)])
    m = trimesh.creation.extrude_polygon(poly, 200)
    m.vertices = m.vertices[:, [0, 2, 1]] + np.array([0, -100, 0])
    m.invert()
    trimesh.repair.fix_normals(m)
    return m


def xcyl_teardrop(x0, x1, r, cap, sections=64):
    """A bore along x on y = z = 0, as a 45 degree teardrop pointing +z cut flat at z = cap (the master's
    eye_pivot.json asks for it so; the seat prints with +z up)."""
    arc = [(r * np.cos(t), r * np.sin(t)) for t in np.linspace(np.radians(135), np.radians(405), sections)]
    tip = r * np.sqrt(2)
    pts = arc + ([(0.0, tip)] if tip <= cap else [(tip - cap, cap), (-(tip - cap), cap)])
    m = trimesh.creation.extrude_polygon(Polygon(pts).buffer(0), x1 - x0)          # (u, v, w) = (y, z, x)
    m.vertices = m.vertices[:, [2, 0, 1]] + np.array([x0, 0, 0])
    trimesh.repair.fix_normals(m)
    return m


def pivot_block():
    """The master's printed pivot block (eye_pivot.json, cap pivot_cap_nose), tip trimmed to the nose r 33.7."""
    d = json.load(open(os.path.join(MASTER, 'eye_pivot.json')))
    block, cuts = None, []
    for s in d['caps'][0]['solids']:
        if 'box' in s:
            g = box(*s['box'])
        else:
            c = s['cyl']
            p0, p1 = np.array(c['p0']), np.array(c['p1'])
            if abs(p1[0] - p0[0]) > 1e-6:
                cuts.append((min(p0[0], p1[0]), max(p0[0], p1[0]), c['r']))
                continue
            g = zcyl(p0[0], p0[1], p0[2], p1[2], c['r'])
        if s['op'] == 'add':
            block = g if block is None else boolean('union', block, g)
        else:
            block = boolean('difference', block, g)
    block = boolean('intersection', block, zcyl(0, 0, -1, 6, 33.7, sections=360))
    for (x0, x1, r) in cuts:
        block = boolean('difference', block, xcyl_teardrop(x0, x1, r, 3.5))
    return block


def oak_as_cut(front_screws):
    """The oak front as cut (cnc/block1/front2), placed in the eye's frame by its six Ø3.2 screw holes."""
    holes = json.load(open(os.path.join(FRONT2, 'holes.json')))
    pts = np.array([(f['x'], f['y']) for h in holes for f in h['faces'][:1] if abs(f['d'] - 3.2) < 0.01])
    nat = np.array([p for p, _l, _f in front_screws])
    best = None
    for perm in itertools.permutations(range(6)):
        Bm = nat[list(perm)]
        A = pts * np.array([1, -1])
        ca, cb = A.mean(0), Bm.mean(0)
        U, s, Vt = np.linalg.svd((A - ca).T @ (Bm - cb))
        R = (U @ Vt).T
        if np.linalg.det(R) < 0:
            continue
        err = np.abs((A - ca) @ R.T + cb - Bm).max()
        if best is None or err < best[0]:
            best = (err, R, ca, cb)
    err, R, ca, cb = best
    m = trimesh.load(os.path.join(FRONT2, 'parts', 'eye_front.stl'), force='mesh')
    v = m.vertices.copy()
    v[:, :2] = (v[:, :2] * np.array([1, -1]) - ca) @ R.T + cb
    v[:, 2] = 21.0 - v[:, 2]
    w = trimesh.Trimesh(v, m.faces, process=True)
    trimesh.repair.fix_normals(w)
    return w, err


# --- the head (stage('head')), for the gap behind the eye ----------------------------------------------------
HEAD_A, HEAD_B, HEAD_C, HEAD_N, BAND_Z = 78.0, 99.0, 130.0, 3.0, 48.0


def head_gap(pts_native):
    """Distance in the band's horizontal plane from each point to the head's section at that height."""
    cs = lambda z: max(0.0, 1 - min(1.0, (abs(z) / HEAD_C) ** HEAD_N)) ** (1 / HEAD_N)
    th = np.linspace(-math.pi / 2, math.pi / 2, 3001)
    out = []
    for xn, yn, zn in pts_native:
        X, Y, Z = yn, zn + 121.54, xn + 8.0
        g = cs(Z + BAND_Z) / cs(BAND_Z)
        out.append(np.min(np.hypot(HEAD_A * g * np.sin(th) - X, HEAD_B * g * np.cos(th) - Y)))
    return np.array(out)
