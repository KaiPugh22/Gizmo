"""Remove zero-area triangles from a closed STL by edge flips, so Fusion's mesh import takes it.

    ~/.local/share/crown-cad/bin/python -I stl_clean.py IN.stl OUT.stl [AREA_MIN mm2, default 1e-6]

Why: docs/eye-back-split.md, "Where it stands". Vertices are matched exactly, never welded: welding near-coincident
float32 vertices joins surfaces that only touch and makes edges used four times. No vertex is moved or added, so
the shape and volume stay the same. It refuses a mesh whose edges aren't each used exactly twice.
"""
import struct
import sys
from collections import defaultdict

import numpy as np

AREA_MIN = 1e-6       # mm2: thinner is a sliver (a 1 mm edge with the far vertex 2 nm off it); argv[3] overrides
ZERO = 1e-9           # mm2: any triangle left under this fails the run (thin ones over it are only reported)
COLLAPSE_MAX = 1e-3   # mm: a sliver's shortest edge under this is float32 noise, collapsed rather than flipped


def load(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[80:84])[0]
    if len(b) != 84 + 50 * n:
        raise SystemExit('%s is not a binary STL of %d triangles' % (path, n))
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    verts, inv = np.unique(a['v'].reshape(-1, 3), axis=0, return_inverse=True)
    return verts, inv.reshape(-1, 3).tolist()


def save(path, verts, tris):
    t = np.asarray([x for x in tris if x is not None])
    v = verts[t].astype('<f4')
    nrm = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]).astype(float)
    ln = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.where(ln > 0, nrm / np.where(ln > 0, ln, 1), 0).astype('<f4')
    rec = np.zeros(len(t), dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    rec['n'], rec['v'] = nrm, v
    with open(path, 'wb') as fh:
        fh.write(b'stl_clean.py: zero-area triangles flipped away'.ljust(80, b' '))
        fh.write(struct.pack('<I', len(t)))
        fh.write(rec.tobytes())


def area(verts, t):
    a, b, c = verts[t[0]].astype(float), verts[t[1]].astype(float), verts[t[2]].astype(float)
    return np.linalg.norm(np.cross(b - a, c - a)) / 2


def edge_map(tris):
    em = defaultdict(list)                  # directed edge (i, j) -> triangle indices
    for k, t in enumerate(tris):
        if t is None:
            continue
        for e in range(3):
            em[(t[e], t[(e + 1) % 3])].append(k)
    return em


def check(tris, label):
    em = edge_map(tris)
    bad = [e for e, ks in em.items() if len(ks) != 1 or len(em.get((e[1], e[0]), [])) != 1]
    if bad:
        raise SystemExit('%s: %d directed edges not paired exactly once (first %s): not a closed manifold mesh'
                         % (label, len(bad), bad[0]))


def normal(verts, t):
    a, b, c = (verts[i].astype(float) for i in t)
    return np.cross(b - a, c - a)


def collapse(verts, tris, em, k):
    """A sliver whose shortest edge pq is float32 noise (two vertices a few nm apart): merge q into p and drop the
    two triangles on pq, if p and q share no neighbours beyond those two triangles' tips and no triangle round q
    turns over. p doesn't move, so the surface moves by at most |pq|."""
    t = tris[k]
    p_ = [verts[i].astype(float) for i in t]
    e = int(np.argmin([np.linalg.norm(p_[(i + 1) % 3] - p_[i]) for i in range(3)]))
    p, q, r = t[e], t[(e + 1) % 3], t[(e + 2) % 3]
    across = em.get((q, p), [])
    if len(across) != 1:
        return False
    m = across[0]
    s = [i for i in tris[m] if i not in (p, q)][0]

    def ring(v):
        out = set()
        for (i, j), ks in em.items():
            if ks and (i == v or j == v):
                out.add(j if i == v else i)
        return out

    if ring(p) & ring(q) != {r, s}:
        return False
    round_q = {kk for (i, j), ks in em.items() if i == q or j == q for kk in ks} - {k, m}
    moved = {}
    for kk in round_q:
        new = [p if i == q else i for i in tris[kk]]
        if (len(set(new)) < 3 or np.dot(normal(verts, tris[kk]), normal(verts, new)) <= 0
                or area(verts, new) < min(ZERO, area(verts, tris[kk]))):
            return False
        moved[kk] = new
    for kk in {k, m} | round_q:
        tt = tris[kk]
        for i in range(3):
            em[(tt[i], tt[(i + 1) % 3])].remove(kk)
    tris[k] = tris[m] = None
    for kk, new in moved.items():
        tris[kk] = new
        for i in range(3):
            em[(new[i], new[(i + 1) % 3])].append(kk)
    return True


def clean(verts, tris):
    """For a sliver (a, b, c) whose middle vertex c lies on its longest edge ab, the triangle across ab is (b, a, d).
    Both become (b, c, d) and (c, a, d): same region, same edges outside, no sliver. A sliver that is thin because
    two of its vertices nearly coincide is collapsed instead (`collapse`)."""
    em = edge_map(tris)
    flips, passes = 0, 0
    while True:
        passes += 1
        slivers = [k for k, t in enumerate(tris) if t is not None and area(verts, t) < AREA_MIN]
        if not slivers or passes > 50:
            return flips, len(slivers)
        done = 0
        for k in slivers:
            t = tris[k]
            if t is None or area(verts, t) >= AREA_MIN:
                continue
            p = [verts[i].astype(float) for i in t]
            if min(np.linalg.norm(p[(e + 1) % 3] - p[e]) for e in range(3)) < COLLAPSE_MAX and collapse(verts, tris, em, k):
                flips += 1
                done += 1
        for k in slivers:
            t = tris[k]
            if t is None or area(verts, t) >= AREA_MIN:
                continue
            p = [verts[i].astype(float) for i in t]
            ln = [np.linalg.norm(p[(e + 1) % 3] - p[e]) for e in range(3)]
            e = int(np.argmax(ln))                       # longest edge t[e] -> t[e+1]
            a, b, c = t[e], t[(e + 1) % 3], t[(e + 2) % 3]
            across = em.get((b, a), [])
            if len(across) != 1:
                continue
            m = across[0]
            u = tris[m]
            d = [i for i in u if i not in (a, b)][0]
            if d == c or em.get((c, d)) or em.get((d, c)):    # c-d already an edge: the flip would make it 4-way
                continue
            new1, new2 = [b, c, d], [c, a, d]
            if area(verts, new1) < AREA_MIN or area(verts, new2) < AREA_MIN:
                continue
            for kk, tt in ((k, t), (m, u)):
                for i in range(3):
                    em[(tt[i], tt[(i + 1) % 3])].remove(kk)
            tris[k], tris[m] = new1, new2
            for kk, tt in ((k, new1), (m, new2)):
                for i in range(3):
                    em[(tt[i], tt[(i + 1) % 3])].append(kk)
            flips += 1
            done += 1
        if not done:
            return flips, len(slivers)


def volume(verts, tris):
    v = verts[np.asarray([x for x in tris if x is not None])].astype(float)
    return np.einsum('ij,ij->i', v[:, 0], np.cross(v[:, 1], v[:, 2])).sum() / 6


def main():
    global AREA_MIN
    src, dst = sys.argv[1], sys.argv[2]
    if len(sys.argv) > 3:
        AREA_MIN = float(sys.argv[3])
    verts, tris = load(src)
    check(tris, src)
    v0 = volume(verts, tris)
    n0 = sum(area(verts, t) < AREA_MIN for t in tris)
    flips, left = clean(verts, tris)
    check(tris, 'after the flips')
    save(dst, verts, tris)
    verts2, tris2 = load(dst)
    check(tris2, dst)
    n2 = sum(area(verts2, t) < AREA_MIN for t in tris2)
    flat = sum(area(verts2, t) < ZERO for t in tris2)
    print('%s: %d triangles, %d under %.0e mm2 -> %d flips or collapses -> %s: %d triangles, %d under, %d flat;'
          ' volume %.3f -> %.3f mm3' % (src, len(tris), n0, AREA_MIN, flips, dst, len(tris2), n2, flat, v0,
                                        volume(verts2, tris2)))
    if flat:
        raise SystemExit('%d triangles under %.0e mm2 left: not written cleanly' % (flat, ZERO))


if __name__ == '__main__':
    main()
