"""Pose the printed parts of both crown wings for the A1 and write them to build/c2/print/parts (binary STL).
Why each pose and brim: README.md.      ~/.local/share/crown-gaze-venv/bin/python -I place_parts.py [names]

Sources: ../../cad/wings/stl/<name>.stl (right wing) and stl/left/<name>_L.stl (left, mirror images; the left
base frame and pad plate are the left's own). The spacers and the assembly shims are symmetric, so the left
wing's copies are extra right ones.

Each part is turned so a chosen face lies on the bed: BED gives that face's outward normal in the source
coordinates, the mean normal of the mesh faces within 1 degree of it is taken as exact, then the part is turned
about z by SPIN degrees and moved to the origin.

HULL brims: a modelled brim, as ../eye_fix/outer_brim.py does for the gimbal, for parts whose first layer has a
gap or notch an Orca brim would fill (the carriage's comb slots, gear tooth spaces, the shims' fork slot, the pad
plate's dovetail undercuts). It is a one-layer ring (0.2 thick, the first layer) round the CONVEX HULL of the
part's first-layer outline, starting 0.1 off it, like a slicer brim's object gap. So it spans the mouth of every
slot and tooth space and never enters one. numpy + scipy only: trimesh and shapely are not installed here.
"""
import os, numpy as np
from scipy.spatial import ConvexHull

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, '..', '..', 'cad', 'wings', 'stl'))
OUT = os.path.join(HERE, 'build', 'c2', 'print', 'parts'); os.makedirs(OUT, exist_ok=True)
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
S16 = (np.sin(np.radians(16.0)), np.cos(np.radians(16.0)))      # the base frame's block is tilted 16 deg (wings TILT)

#  name           source file                 BED normal (source coords)     SPIN  brim
PARTS = {
    # 2026-12-10, Kai's wing list: the base frame is aluminium now (no print), the 16T pinion is straight again (the rack
    # is cut with T4), the cassette spacer carries two insert holes.
    # 2026-12-10 polish (merged 02:51): the cassette spacer + clamp replace the carriage, the sector prints on its
    # underside, the 16T pinion is drafted, the base frame is blended; the rail blocks are aluminium now
    'cassette_spacer':   ('cassette_spacer.stl',        (0, 0, -1),               0, 'hull5'),
    'cassette_spacer_L': ('left/cassette_spacer_L.stl', (0, 0, -1),               0, 'hull5'),
    'cassette_clamp':    ('cassette_clamp.stl',         (0, 0, -1),               0, 'hull5'),   # countersinks up
    'cassette_clamp_L':  ('left/cassette_clamp_L.stl',  (0, 0, -1),               0, 'hull5'),
    'spacers':      ('spacers.stl',              (0, 0, -1),                    0, 'orca5'),
    'spacers_2':    ('spacers.stl',              (0, 0, -1),                    0, 'orca5'),
    'sector':       ('sector.stl',               (0, -1, 0),                    0, 'hull5'),   # underside: teeth + arm on the bed
    'sector_L':     ('left/sector_L.stl',        (0, -1, 0),                    0, 'hull5'),
    'pinion24':     ('pinion24.stl',             (0, 0, 1),                     0, 'hull5'),
    'pinion24_L':   ('left/pinion24_L.stl',      (0, 0, 1),                     0, 'hull5'),
    'pinion16':     ('pinion16.stl',             (0, 0, 1),                     0, 'hull5'),
    'pinion16_L':   ('left/pinion16_L.stl',      (0, 0, 1),                     0, 'hull5'),
    'assembly_shim_1': ('assembly_shim.stl',     (0, 0, -1),                    0, 'hull3'),
    'assembly_shim_2': ('assembly_shim.stl',     (0, 0, -1),                    0, 'hull3'),
    'assembly_shim_3': ('assembly_shim.stl',     (0, 0, -1),                    0, 'hull3'),
    'assembly_shim_4': ('assembly_shim.stl',     (0, 0, -1),                    0, 'hull3'),
    'leaf':         ('leaf.stl',                 (0, -1, 0),                    0, 'hull5'),
    'leaf_L':       ('left/leaf_L.stl',          (0, -1, 0),                    0, 'hull5'),
}
GAP, T = 0.1, 0.2          # the modelled brim: 0.1 off the outline (Orca's brim_object_gap), one 0.2 first layer


def read(p):
    b = open(p, 'rb').read(); n = int.from_bytes(b[80:84], 'little')
    assert len(b) == 84 + 50 * n, 'not a binary STL: ' + p
    return np.frombuffer(b, dt, count=n, offset=84)['v'].astype(float)


def write(p, T_):
    a = np.zeros(len(T_), dt)
    e = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0])
    a['n'] = e / np.maximum(np.linalg.norm(e, axis=1), 1e-12)[:, None]; a['v'] = T_
    with open(p, 'wb') as f:
        f.write(b'wings_1209 posed part'.ljust(80, b' ')); f.write(np.uint32(len(T_)).tobytes()); f.write(a.tobytes())


def rot_to_down(n):
    n = np.asarray(n, float) / np.linalg.norm(n); t = np.array([0, 0, -1.0]); v = np.cross(n, t); c = n @ t
    if np.linalg.norm(v) < 1e-12:
        return np.eye(3) if c > 0 else np.diag([1.0, -1, -1])
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def rz(d):
    c, s = np.cos(np.radians(d)), np.sin(np.radians(d))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def exact_normal(T_, n):
    e = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]); a = np.linalg.norm(e, axis=1)
    u = e / np.maximum(a, 1e-12)[:, None]; n = np.asarray(n, float) / np.linalg.norm(n)
    k = (u @ n) > np.cos(np.radians(1.0))
    assert k.any(), 'no face near the chosen bed normal'
    m = (e[k]).sum(0); return m / np.linalg.norm(m)


def section_points(T_, z):
    """points where triangle edges cross the plane at height z (the first-layer outline, as a point set)"""
    pts = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, b = T_[:, i], T_[:, j]; s = (a[:, 2] - z) * (b[:, 2] - z) < 0
        f = (z - a[s, 2]) / (b[s, 2] - a[s, 2]); pts.append(a[s, :2] + f[:, None] * (b[s, :2] - a[s, :2]))
    return np.concatenate(pts)


def offset_convex(P, d, n=48):
    """convex polygon P (hull vertices) grown by d with round corners, as CCW hull vertices"""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False); c = np.stack([np.cos(t), np.sin(t)], 1) * d
    Q = (P[:, None, :] + c[None]).reshape(-1, 2); return Q[ConvexHull(Q).vertices]


def ray_hit(Pc, ang):
    """distance from the origin to convex polygon Pc (CCW, origin inside) along each angle"""
    d = np.stack([np.cos(ang), np.sin(ang)], 1); A = Pc; B = np.roll(Pc, -1, 0); E = B - A
    out = np.full(len(ang), np.inf)
    for a, e in zip(A, E):
        den = d[:, 0] * e[1] - d[:, 1] * e[0]
        with np.errstate(divide='ignore', invalid='ignore'):
            t = (a[0] * e[1] - a[1] * e[0]) / den          # distance along the ray
            s = (a[0] * d[:, 1] - a[1] * d[:, 0]) / den     # position along the edge
        ok = (np.abs(den) > 1e-12) & (t > 0) & (s >= -1e-9) & (s <= 1 + 1e-9)
        out[ok] = np.minimum(out[ok], t[ok])
    assert np.isfinite(out).all()
    return out


def hull_ring(T_, width):
    """one-layer ring between the first-layer hull grown by GAP and by width (closed mesh, outward normals)"""
    H = section_points(T_, 0.1); H = H[ConvexHull(H).vertices]
    inner, outer = offset_convex(H, GAP), offset_convex(H, width)
    c = H.mean(0); inner_c, outer_c = inner - c, outer - c
    ang = np.unique(np.concatenate([np.arctan2(inner_c[:, 1], inner_c[:, 0]), np.arctan2(outer_c[:, 1], outer_c[:, 0]),
                                    np.linspace(-np.pi, np.pi, 720, endpoint=False)]))
    ri, ro = ray_hit(inner_c, ang), ray_hit(outer_c, ang)
    u = np.stack([np.cos(ang), np.sin(ang)], 1)
    I, O = c + u * ri[:, None], c + u * ro[:, None]
    tri = []
    for k in range(len(ang)):
        j = (k + 1) % len(ang)
        i0, i1, o0, o1 = I[k], I[j], O[k], O[j]
        b = lambda p, z: (p[0], p[1], z)
        tri += [(b(i0, 0), b(o1, 0), b(o0, 0)), (b(i0, 0), b(i1, 0), b(o1, 0)),        # bottom, normal -z
                (b(i0, T), b(o0, T), b(o1, T)), (b(i0, T), b(o1, T), b(i1, T)),        # top, +z
                (b(o0, 0), b(o1, 0), b(o1, T)), (b(o0, 0), b(o1, T), b(o0, T)),        # outer wall
                (b(i0, 0), b(i1, T), b(i1, 0)), (b(i0, 0), b(i0, T), b(i1, T))]        # inner wall
    return np.array(tri, float), H


def pose(name):
    src, bed, spin, brim = PARTS[name]
    T_ = read(os.path.join(SRC, src))
    n = exact_normal(T_, bed)
    V = T_ @ (rz(spin) @ rot_to_down(n)).T
    V -= V.reshape(-1, 3).min(0)
    flat = V[..., 2].max(1) < 0.02
    bed_area = 0.5 * np.linalg.norm(np.cross(V[flat, 1] - V[flat, 0], V[flat, 2] - V[flat, 0]), axis=1).sum()
    note = ''
    if brim.startswith('hull'):
        ring, H = hull_ring(V, float(brim[4:]))
        Pz = section_points(V, 0.1)
        # the ring's inner edge must stay GAP off the part on layer 1: nearest outline point to the ring's inner wall
        inner_pts = ring[:, :, :2].reshape(-1, 2)
        d = np.sqrt(((Pz[:, None, :] - inner_pts[None, ::7, :]) ** 2).sum(-1)).min()
        assert d > GAP - 0.01, (name, d)
        V = np.concatenate([V, ring]); V -= np.array([*V.reshape(-1, 3).min(0)[:2], 0])
        note = 'hull brim %s mm, %d tris, %.2f mm off the outline at its closest' % (brim[4:], len(ring), d)
    write(os.path.join(OUT, name + '.stl'), V)
    e = np.ptp(V.reshape(-1, 3), 0)
    print('%-16s %6d tris  %5.1f x %5.1f x %5.2f  bed face %6.1f mm2  normal %s  %s'
          % (name, len(V), *e, bed_area, np.round(n, 4), note))
    return V


if __name__ == '__main__':
    import sys
    for k in (sys.argv[1:] or PARTS):              # optional part names, to re-pose only what changed
        pose(k)
