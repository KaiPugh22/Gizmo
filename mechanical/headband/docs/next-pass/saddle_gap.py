"""plate1's least gap to the crown master's saddle, measured in 3D.

Read-only on everything it touches. The saddle is fusion_master.py's own
saddle_body(), replayed headless the way master/tools/cap_shapes.py replays it
(engravings/contours.py records the solid calls as a tree of point tests). The
cover is the STL headband.py wrote, in the same band frame.

Method: the saddle's inside test on a 0.25 mm grid finds its surface near the
cover's front end; every candidate within 0.6 mm of that coarse least gap is
redone on a 0.05 mm grid in a 3 mm box against the cover's triangles sampled
every 0.03 mm, and the best three of those on a 0.01 mm grid in a 0.8 mm box
against the triangles sampled every 0.01 mm. So the figure is good to about
0.01 mm. docs/next-pass.md, "Built
2026-11-29: band covers E", has the result.

Needs numpy and scipy, so the gaze venv:
    ~/.local/share/crown-gaze-venv/bin/python -I saddle_gap.py [stl ...]
"""
import os
import struct
import sys
import types

sys.dont_write_bytecode = True
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
MECH = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
STL = os.path.join(MECH, "headband", "stl")
sys.path.insert(0, os.path.join(MECH, "engravings"))
import contours as C  # noqa: E402

for _n in ("adsk", "adsk.core", "adsk.fusion"):
    sys.modules.setdefault(_n, types.ModuleType(_n))
sys.modules["adsk"].core = sys.modules["adsk.core"]
sys.modules["adsk"].fusion = sys.modules["adsk.fusion"]
FM = {}
exec(open(os.path.join(MECH, "master", "fusion_master.py")).read(), FM)
NOTE = FM["_load_band_params"]()


class _TBM:
    @staticmethod
    def copy(s):
        return C.Solid(s.tree)


FM["_tbm"] = lambda: _TBM()
_log, _restore = C.install_recorder(FM)
try:
    SADDLE = FM["saddle_body"]()
finally:
    _restore()
if isinstance(SADDLE, tuple):
    SADDLE = SADDLE[0]


def inside(P):
    return C.margin(SADDLE.tree, P) > 0


def load(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    rec = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype(
        [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return rec["v"].astype(float)


def sample_tris(T, step, seed=1):
    """Points on the triangles, about `step` apart: a number per triangle in
    proportion to its area, uniformly at random, plus every vertex. (A grid by
    the longest edge would put 80 000 points on one long sliver of a wall.)"""
    rng = np.random.default_rng(seed)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    k = np.maximum(3, np.ceil(2.0 * area / (step * step))).astype(int)
    idx = np.repeat(np.arange(len(T)), k)
    r1, r2 = rng.random(len(idx)), rng.random(len(idx))
    flip = r1 + r2 > 1
    r1[flip], r2[flip] = 1 - r1[flip], 1 - r2[flip]
    P = a[idx] + r1[:, None] * (b - a)[idx] + r2[:, None] * (c - a)[idx]
    return np.vstack([P, T.reshape(-1, 3)])


def boundary(box, h):
    (x0, x1, y0, y1, z0, z1) = box
    xs, ys, zs = (np.arange(lo, hi, h) + h / 2 for lo, hi in ((x0, x1), (y0, y1), (z0, z1)))
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    m = inside(P).reshape(X.shape)
    if not m.any():
        return np.zeros((0, 3))
    from scipy import ndimage as ndi
    b = m & ~ndi.binary_erosion(m, border_value=0)
    return np.stack([X[b], Y[b], Z[b]], 1)


def nearest(T, p, half, h, step, reach, about=None, bound=np.inf):
    """Least distance from the saddle's surface, on an h grid in a box of
    half-width `half` round p, to the cover's triangles within `reach` of
    `about` (p if not given), sampled every `step`."""
    about = p if about is None else about
    Sf = boundary((p[0] - half, p[0] + half, p[1] - half, p[1] + half, p[2] - half, p[2] + half), h)
    if not len(Sf):
        return None
    c = T.mean(1)
    rad = np.linalg.norm(T - c[:, None, :], axis=2).max(1)
    near = T[np.linalg.norm(c - about[None, :], axis=1) - rad < reach]
    if not len(near):
        return None
    fine = sample_tris(near, step)
    df, jf = cKDTree(Sf).query(fine, distance_upper_bound=bound)
    k = int(np.argmin(df))
    if not np.isfinite(df[k]):
        return None
    return float(df[k]), Sf[jf[k]], fine[k]


def gap(path, sign=+1):
    T = load(path)
    x = T[:, :, 0] * sign
    T = T[np.any(x < x.min() + 12.0, axis=1)]                 # the cover's front end, which faces the lobe
    if sign < 0:
        T = T.copy()
    coarse = sample_tris(T, 0.1)
    lo, hi = coarse.min(0) - 6, coarse.max(0) + 6
    xl = FM["SADDLE_XL"] + 1.0
    box = (max(lo[0], -xl), min(hi[0], xl), lo[1], hi[1], max(lo[2], -14), min(hi[2], 14))
    if box[0] >= box[1]:
        return None
    S = boundary(box, 0.25)
    if not len(S):
        return None
    dd = cKDTree(coarse).query(S)[0]
    best = float(dd.min())
    order = np.argsort(dd)
    done, mids = [], []
    for i in order[dd[order] <= best + 0.6]:
        p = S[i]
        if any(np.linalg.norm(p - q) < 1.0 for q in done):
            continue
        done.append(p)
        r = nearest(T, p, 1.5, 0.05, 0.03, 12.0, bound=best + 1.0)
        if r is not None:
            mids.append(r)
        if len(done) >= 10:
            break
    mids.sort(key=lambda r: r[0])
    out = []
    for g, s, c in mids[:3]:
        r = nearest(T, s, 0.4, 0.01, 0.01, 0.8, about=c, bound=g + 0.2)
        out.append(r if r is not None else (g, s, c))
    out.sort(key=lambda r: r[0])
    return best, out


if __name__ == "__main__":
    print(NOTE)
    paths = sys.argv[1:] or [os.path.join(STL, f) for f in (
        "wood_plate1_R.stl", "wood_plate1_L.stl", "wood_plate1_short_R.stl", "wood_plate1_short_L.stl")]
    for p in paths:
        sign = -1 if p.endswith("_L.stl") else +1
        r = gap(p, sign)
        if r is None:
            print("%-40s no saddle near it" % os.path.relpath(p, STL))
            continue
        best, res = r
        g, s, c = res[0]
        print("%-40s least gap %.3f mm (coarse %.2f); saddle at %s, cover at %s" % (
            os.path.relpath(p, STL), g, best, np.round(s, 2), np.round(c, 2)))
        for g2, s2, c2 in res[1:3]:
            print("%40s next     %.3f mm; saddle at %s" % ("", g2, np.round(s2, 2)))
