"""Column maps of the eye at v63 and of the wooden front, on one xy grid.

    python -I shell_columns.py [res]        (default 0.05 mm; run from anywhere)

reads   ../ref/eye_v63_bodies.mesh.json, ../ref/eye_front_one_piece.mesh.json
writes  ../ref/eye_v63_columns.npz

Frame: the eye's native one - x up the module, y across (+y the wearer's right),
z out of the face; the split face is z = 0.  For each grid point (x, y) every
body's solid runs along z are found by casting a vertical line through its
triangles.  Saved per body as flat arrays: the grid cell (delta-coded), the run's
bottom and top (int16, steps of ZQ); load() undoes that.  The wooden front is also kept as dense maps (runs, lowest bottom,
highest top), since it is one run per column but where a line lands on a vertical wall.  Used by screw_map.py and
front_relief.py; the method is in ../docs/front-relief.md.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, '..', 'ref')
BODIES = os.path.join(REF, 'eye_v63_bodies.mesh.json')
FRONT = os.path.join(REF, 'eye_front_one_piece.mesh.json')
OUT = os.path.join(REF, 'eye_v63_columns.npz')
FRONT_KEY = 'front (proposal, wood)'
SKIP = ('Blank (from sketch)',)            # not a part
ZQ = 0.002                                  # z is stored in steps of this, as int16
OFF = (0.01137, 0.00731)                    # keep grid lines off the mesh's round-number vertices


def grid(res, lo=(-36.0, -44.0), hi=(73.0, 44.0)):
    xs = np.arange(lo[0] + OFF[0], hi[0], res)
    ys = np.arange(lo[1] + OFF[1], hi[1], res)
    return xs, ys


def tris(d):
    v = np.asarray(d['xyz'], float).reshape(-1, 3)
    return v[np.asarray(d['idx'], int).reshape(-1, 3)]


def runs(T, xs, ys):
    """Solid runs of a closed mesh along z: (flat cell index, z bottom, z top), sorted by cell."""
    ny = len(ys)
    cells, zs = [], []
    for a, b, c in T:
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12:
            continue                                     # a vertical triangle: no crossing
        x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
        y0, y1 = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
        i0, i1 = np.searchsorted(xs, x0), np.searchsorted(xs, x1)
        j0, j1 = np.searchsorted(ys, y0), np.searchsorted(ys, y1)
        if i0 >= i1 or j0 >= j1:
            continue
        X, Y = np.meshgrid(xs[i0:i1], ys[j0:j1], indexing='ij')
        l1 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / d
        l2 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d
        l3 = 1 - l1 - l2
        m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        if not m.any():
            continue
        ii, jj = np.nonzero(m)
        cells.append((i0 + ii) * ny + (j0 + jj))
        zs.append((l1 * a[2] + l2 * b[2] + l3 * c[2])[m])
    if not cells:
        return np.zeros(0, np.int64), np.zeros(0), np.zeros(0), 0
    k, z = np.concatenate(cells), np.concatenate(zs)
    o = np.lexsort((z, k))
    k, z = k[o], z[o]
    dup = np.r_[False, (k[1:] == k[:-1]) & (np.diff(z) < 1e-5)]    # a line through a shared edge
    k, z = k[~dup], z[~dup]
    start = np.r_[True, k[1:] != k[:-1]]
    first = np.maximum.accumulate(np.where(start, np.arange(len(k)), 0))
    rank = np.arange(len(k)) - first
    cnt = np.bincount(k)[k]
    odd = cnt % 2 == 1
    keep = ~(odd & (rank == cnt - 1))            # a grazing hit leaves one over; drop the top one
    k, z, rank = k[keep], z[keep], rank[keep]
    e = rank % 2 == 0
    return k[e], z[e], z[np.r_[False, e[:-1]]], int(odd[start].sum())


def dense(k, z0, z1, n):
    """One body's runs as maps: run count, lowest bottom, highest top."""
    nr = np.bincount(k, minlength=n).astype(np.int16)
    lo = np.full(n, np.nan, np.float32)
    hi = np.full(n, np.nan, np.float32)
    lo[k[::-1]] = z0[::-1]          # cells are sorted and runs go up the column: the first is the lowest
    hi[k] = z1
    return nr, lo, hi


def load(path=OUT):
    """The npz back as: grid, the front's maps, and {body: (cell, z bottom, z top)}."""
    d = np.load(path)
    q = float(d['zq'])
    bodies = {}
    for i, name in enumerate(d['names']):
        bodies[str(name)] = (np.cumsum(d['b%d_dk' % i]).astype(np.int64),
                             d['b%d_z0' % i] * q, d['b%d_z1' % i] * q)
    front = dict(n=d['front_n'], lo=d['front_lo'].astype(float), hi=d['front_hi'].astype(float))
    return d['xs'], d['ys'], float(d['res']), front, bodies


def main(res=0.05):
    xs, ys = grid(res)
    n = len(xs) * len(ys)
    B = json.load(open(BODIES))
    F = json.load(open(FRONT))
    out = dict(xs=xs, ys=ys, res=res, zq=ZQ)
    k, z0, z1, odd = runs(tris(F[FRONT_KEY]), xs, ys)
    nr, lo, hi = dense(k, z0, z1, n)
    shape = (len(xs), len(ys))
    out.update(front_n=nr.reshape(shape), front_lo=lo.reshape(shape), front_hi=hi.reshape(shape))
    print('%-52s %8d runs, %5d odd columns, %d columns with 2+ runs' % (FRONT_KEY, len(k), odd, (nr > 1).sum()))
    names = []
    for name, d in B.items():
        if name in SKIP:
            continue
        k, z0, z1, odd = runs(tris(d), xs, ys)
        i = len(names)
        names.append(name)
        out['b%d_dk' % i] = np.diff(k, prepend=0).astype(np.int32)     # delta-coded: it packs far smaller
        out['b%d_z0' % i] = np.round(z0 / ZQ).astype(np.int16)
        out['b%d_z1' % i] = np.round(z1 / ZQ).astype(np.int16)
        print('%-52s %8d runs, %5d odd columns' % (name, len(k), odd))
    out['names'] = np.array(names)
    np.savez_compressed(OUT, **out)
    print('wrote %s, grid %d x %d at %.3f mm' % (os.path.normpath(OUT), len(xs), len(ys), res))


if __name__ == '__main__':
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 0.05)
