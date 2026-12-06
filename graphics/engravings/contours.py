"""2D outline tools for the engraving export: distance fields, marching squares,
simplification, polygon checks, and a recorder that replays fusion_master.py's
solid modelling calls as point-membership tests. numpy/scipy/PIL only.
See README.md, "Vector export"."""
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree


# ------------------------------------------------------------------- grid
class Grid:
    """Points (x0 + i h, y0 + j h); arrays are [j, i]."""

    def __init__(self, xmin, xmax, ymin, ymax, h):
        self.h = h
        self.x0, self.y0 = xmin, ymin
        self.nx = int(math.ceil((xmax - xmin) / h)) + 1
        self.ny = int(math.ceil((ymax - ymin) / h)) + 1
        self.xs = self.x0 + h * np.arange(self.nx)
        self.ys = self.y0 + h * np.arange(self.ny)

    def mesh(self):
        return np.meshgrid(self.xs, self.ys)

    def window(self, xmin, xmax, ymin, ymax):
        i0 = max(int(math.floor((xmin - self.x0) / self.h)), 0)
        i1 = min(int(math.ceil((xmax - self.x0) / self.h)) + 1, self.nx)
        j0 = max(int(math.floor((ymin - self.y0) / self.h)), 0)
        j1 = min(int(math.ceil((ymax - self.y0) / self.h)) + 1, self.ny)
        return j0, j1, i0, i1

    def fill_mask(self, poly):
        """Pixels whose centre is inside poly (PIL scan conversion)."""
        img = Image.new('L', (self.nx, self.ny), 0)
        pts = [((x - self.x0) / self.h, (y - self.y0) / self.h) for (x, y) in poly]
        ImageDraw.Draw(img).polygon(pts, fill=255, outline=255)
        return np.asarray(img) > 0


def seg_field(grid, polylines, fills, reach):
    """Distance from every grid point to the nearest polyline or filled polygon
    (0 inside a fill), capped at `reach`."""
    D = np.full((grid.ny, grid.nx), reach, np.float64)
    segs = []
    for pl in polylines:
        segs += [(pl[k], pl[k + 1]) for k in range(len(pl) - 1)]
    for fl in fills:
        segs += [(fl[k], fl[(k + 1) % len(fl)]) for k in range(len(fl))]
    for (p, q) in segs:
        j0, j1, i0, i1 = grid.window(min(p[0], q[0]) - reach, max(p[0], q[0]) + reach,
                                     min(p[1], q[1]) - reach, max(p[1], q[1]) + reach)
        if j0 >= j1 or i0 >= i1:
            continue
        X, Y = np.meshgrid(grid.xs[i0:i1], grid.ys[j0:j1])
        dx, dy = q[0] - p[0], q[1] - p[1]
        ll = dx * dx + dy * dy
        t = np.clip(((X - p[0]) * dx + (Y - p[1]) * dy) / ll, 0, 1) if ll > 1e-18 else 0.0
        d = np.hypot(X - p[0] - t * dx, Y - p[1] - t * dy)
        np.minimum(D[j0:j1, i0:i1], d, out=D[j0:j1, i0:i1])
    for fl in fills:
        D[grid.fill_mask(fl)] = 0.0
    return D


def curve_distance(grid, curves, step=0.005):
    """Unsigned distance from every grid point to a set of polylines, by a
    KD-tree on the densified curves."""
    pts = np.vstack([densify(np.asarray(c, float), step, closed=False) for c in curves])
    X, Y = grid.mesh()
    d, _ = cKDTree(pts).query(np.column_stack([X.ravel(), Y.ravel()]))
    return d.reshape(X.shape)


# --------------------------------------------------------- marching squares
_TABLE = {1: [(3, 0)], 2: [(0, 1)], 3: [(3, 1)], 4: [(1, 2)], 6: [(0, 2)], 7: [(3, 2)],
          8: [(2, 3)], 9: [(0, 2)], 11: [(1, 2)], 12: [(3, 1)], 13: [(0, 1)], 14: [(3, 0)]}
_SADDLE = {5: ([(0, 1), (2, 3)], [(3, 0), (1, 2)]),       # (centre inside, centre outside)
           10: ([(3, 0), (1, 2)], [(0, 1), (2, 3)])}


def contour(F, grid, level=0.0):
    """Closed loops of F == level, inside where F < level. F must be >= level
    on the grid's border."""
    ny, nx = F.shape
    ins = F < level
    assert not (ins[0].any() or ins[-1].any() or ins[:, 0].any() or ins[:, -1].any()), "cut reaches the grid border"
    a, b, c, d = ins[:-1, :-1], ins[:-1, 1:], ins[1:, 1:], ins[1:, :-1]
    case = a * 1 + b * 2 + c * 4 + d * 8
    centre = (F[:-1, :-1] + F[:-1, 1:] + F[1:, 1:] + F[1:, :-1]) / 4 < level
    J, I = np.mgrid[0:ny - 1, 0:nx - 1]
    NH = ny * nx
    eid = [J * nx + I, NH + J * nx + I + 1, (J + 1) * nx + I, NH + J * nx + I]
    us, vs = [], []

    def put(mask, pairs):
        for (ea, eb) in pairs:
            us.append(eid[ea][mask])
            vs.append(eid[eb][mask])

    for k, pairs in _TABLE.items():
        put(case == k, pairs)
    for k, (cin, cout) in _SADDLE.items():
        put((case == k) & centre, cin)
        put((case == k) & ~centre, cout)
    u, v = np.concatenate(us), np.concatenate(vs)
    if len(u) == 0:
        return []
    # crossing point on each edge
    nodes, inv = np.unique(np.concatenate([u, v]), return_inverse=True)
    isv = nodes >= NH
    k = np.where(isv, nodes - NH, nodes)
    jj, ii = k // nx, k % nx
    f0 = F[jj, ii]
    f1 = np.where(isv, F[np.minimum(jj + 1, ny - 1), ii], F[jj, np.minimum(ii + 1, nx - 1)])
    t = (level - f0) / (f1 - f0)
    px = grid.x0 + grid.h * (ii + np.where(isv, 0.0, t))
    py = grid.y0 + grid.h * (jj + np.where(isv, t, 0.0))
    m = len(u)
    a_, b_ = inv[:m], inv[m:]
    ends = np.concatenate([a_, b_])
    other = np.concatenate([b_, a_])
    order = np.argsort(ends, kind='stable')
    cnt = np.bincount(ends, minlength=len(nodes))
    assert (cnt == 2).all(), "open contour"
    nb = other[order].reshape(-1, 2)
    seen = np.zeros(len(nodes), bool)
    loops = []
    for s0 in range(len(nodes)):
        if seen[s0]:
            continue
        loop, prev, cur = [], -1, s0
        while not seen[cur]:
            seen[cur] = True
            loop.append(cur)
            n0, n1 = nb[cur]
            nxt = n0 if n0 != prev else n1
            prev, cur = cur, nxt
        loops.append(np.column_stack([px[loop], py[loop]]))
    return loops


# ---------------------------------------------------------- simplification
def _dp(pts, tol):
    keep = np.zeros(len(pts), bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        a, b = pts[i], pts[j]
        ab = b - a
        L = math.hypot(*ab)
        seg = pts[i + 1:j] - a
        if L < 1e-12:
            dist = np.hypot(seg[:, 0], seg[:, 1])
        else:
            dist = np.abs(seg[:, 0] * ab[1] - seg[:, 1] * ab[0]) / L
        k = int(np.argmax(dist))
        if dist[k] > tol:
            m = i + 1 + k
            keep[m] = True
            stack += [(i, m), (m, j)]
    return pts[keep]


def simplify(loop, tol):
    """Douglas-Peucker on a closed loop (no repeated end point)."""
    loop = np.asarray(loop, float)
    if len(loop) < 8:
        return loop
    far = int(np.argmax(np.hypot(*(loop - loop[0]).T)))
    a = _dp(loop[:far + 1], tol)
    b = _dp(np.vstack([loop[far:], loop[:1]]), tol)
    out = np.vstack([a[:-1], b[:-1]])
    # drop zero-length edges
    d = np.hypot(*(out - np.roll(out, -1, axis=0)).T)
    return out[d > 1e-9]


def sharpen(loop, short=0.06, long=1.0, turn=20.0):
    """Put back corners that the grid clipped: a run of short edges (together
    under 2 x `short`) between two long straight edges that turn by more than
    `turn` degrees becomes the point where the long edges meet."""
    pts = [tuple(p) for p in loop]
    L = lambda p, q: math.hypot(q[0] - p[0], q[1] - p[1])
    changed = True
    while changed and len(pts) > 4:
        changed = False
        n = len(pts)
        for k in range(n):
            p0, p1 = pts[k - 1], pts[k]
            if L(p0, p1) <= long:
                continue
            run, m = 0.0, k
            while L(pts[m % n], pts[(m + 1) % n]) < short and run < 2 * short and m - k < n - 3:
                run += L(pts[m % n], pts[(m + 1) % n])
                m += 1
            if m == k or run >= 2 * short:
                continue
            p2, p3 = pts[m % n], pts[(m + 1) % n]
            if L(p2, p3) <= long:
                continue
            d1 = ((p1[0] - p0[0]) / L(p0, p1), (p1[1] - p0[1]) / L(p0, p1))
            d2 = ((p3[0] - p2[0]) / L(p2, p3), (p3[1] - p2[1]) / L(p2, p3))
            cr = d1[0] * d2[1] - d1[1] * d2[0]
            if abs(math.degrees(math.asin(max(-1.0, min(1.0, cr))))) < turn and d1[0] * d2[0] + d1[1] * d2[1] > 0:
                continue
            t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / cr
            q = (p1[0] + d1[0] * t, p1[1] + d1[1] * t)
            drop = {(k + i) % n for i in range(1, m - k + 1)}
            pts[k] = q
            pts = [p for i, p in enumerate(pts) if i not in drop]
            changed = True
            break
    return np.array(pts)


# ------------------------------------------------------------ polygon tests
def area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum())


def inside(pts, poly):
    pts, poly = np.atleast_2d(pts), np.asarray(poly)
    x, y = pts[:, 0][:, None], pts[:, 1][:, None]
    x0, y0 = poly[:, 0][None, :], poly[:, 1][None, :]
    x1, y1 = np.roll(poly[:, 0], -1)[None, :], np.roll(poly[:, 1], -1)[None, :]
    cond = (y0 > y) != (y1 > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
    return (np.sum(cond & (x < xi), axis=1) % 2) == 1


def densify(poly, step, closed=True):
    poly = np.asarray(poly, float)
    b = np.roll(poly, -1, axis=0) if closed else poly[1:]
    a = poly if closed else poly[:-1]
    out = []
    for p, q in zip(a, b):
        k = max(1, int(math.ceil(math.hypot(*(q - p)) / step)))
        out.append(p + (q - p) * (np.arange(k) / k)[:, None])
    if not closed:
        out.append(poly[-1:])
    return np.vstack(out)


def self_crossings(poly):
    """Pairs of non-adjacent edges that cross or touch."""
    p = np.asarray(poly, float)
    a, b = p, np.roll(p, -1, axis=0)
    n = len(p)

    def orient(p_, q_, r_):
        return (q_[..., 0] - p_[..., 0]) * (r_[..., 1] - p_[..., 1]) - (q_[..., 1] - p_[..., 1]) * (r_[..., 0] - p_[..., 0])

    A1, B1 = a[:, None, :], b[:, None, :]
    A2, B2 = a[None, :, :], b[None, :, :]
    d1, d2 = orient(A1, B1, A2), orient(A1, B1, B2)
    d3, d4 = orient(A2, B2, A1), orient(A2, B2, B1)
    hit = (d1 * d2 <= 0) & (d3 * d4 <= 0)
    # bounding boxes must overlap (collinear case)
    bb = ((np.minimum(A1[..., 0], B1[..., 0]) <= np.maximum(A2[..., 0], B2[..., 0])) &
          (np.minimum(A2[..., 0], B2[..., 0]) <= np.maximum(A1[..., 0], B1[..., 0])) &
          (np.minimum(A1[..., 1], B1[..., 1]) <= np.maximum(A2[..., 1], B2[..., 1])) &
          (np.minimum(A2[..., 1], B2[..., 1]) <= np.maximum(A1[..., 1], B1[..., 1])))
    hit &= bb
    i, j = np.triu_indices(n, 2)
    adj = (i == 0) & (j == n - 1)
    return int((hit[i, j] & ~adj).sum())


def seg_points_dist(pts, poly, closed=True):
    """Distance from each point to a polyline; returns the array."""
    poly = np.asarray(poly, float)
    a = poly if closed else poly[:-1]
    b = np.roll(poly, -1, axis=0) if closed else poly[1:]
    best = np.full(len(pts), np.inf)
    for k0 in range(0, len(a), 256):
        A, B = a[k0:k0 + 256][None], b[k0:k0 + 256][None]
        P = pts[:, None, :]
        ab = B - A
        t = np.clip(((P - A) * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-18), 0, 1)
        q = A + t[..., None] * ab
        best = np.minimum(best, np.sqrt(((P - q) ** 2).sum(-1)).min(1))
    return best


def loop_gaps(loops, near=0.5, step=0.01):
    """Smallest distance between every pair of distinct loops closer than `near`:
    {(i, j): (gap, point)}."""
    dense = [densify(l, step) for l in loops]
    lab = np.concatenate([np.full(len(d), k) for k, d in enumerate(dense)])
    allp = np.vstack(dense)
    tree = cKDTree(allp)
    pairs = tree.query_pairs(near, output_type='ndarray')
    out = {}
    if len(pairs) == 0:
        return out
    li, lj = lab[pairs[:, 0]], lab[pairs[:, 1]]
    m = li != lj
    pairs, li, lj = pairs[m], li[m], lj[m]
    for (i, j) in set(zip(np.minimum(li, lj).tolist(), np.maximum(li, lj).tolist())):
        sel = pairs[((li == i) & (lj == j)) | ((li == j) & (lj == i))]
        cand = np.unique(np.where(lab[sel[:, 0]] == i, sel[:, 0], sel[:, 1]))
        d = seg_points_dist(allp[cand], loops[j])
        k = int(np.argmin(d))
        out[(i, j)] = (float(d[k]), allp[cand][k].tolist())
    return out


def nesting(loops):
    """Depth of each loop: how many of the others contain it."""
    depth = []
    for i, l in enumerate(loops):
        p = l[:1]
        depth.append(sum(1 for j, m in enumerate(loops) if j != i and inside(p, m)[0]))
    return depth


def parents(loops, depth):
    par = []
    for i, l in enumerate(loops):
        if depth[i] == 0:
            par.append(-1)
            continue
        cand = [j for j, m in enumerate(loops) if depth[j] == depth[i] - 1 and inside(l[:1], m)[0]]
        par.append(cand[0])
    return par


# -------------------------------------------- replaying fusion_master solids
class Solid:
    """A stand-in for a TemporaryBRep body: a CSG tree of point tests."""

    def __init__(self, tree, what=""):
        self.tree, self.what = tree, what


def install_recorder(FM):
    """Swap fusion_master's solid builders for recorders. Returns the log of
    (op, target, tool, what) and a function that puts the originals back."""
    saved = {k: FM[k] for k in ('box_o', 'cyl', 'cone', 'sub', 'add', 'isect')}
    log = []

    def box_o(centre, ldir, wdir, length, width, height):
        l, w = np.array(FM['unit'](ldir)), np.array(FM['unit'](wdir))
        return Solid(('box', np.array(centre, float), (l, w, np.cross(l, w)), (length / 2, width / 2, height / 2)))

    def cyl(p1, p2, r):
        return Solid(('cyl', np.array(p1, float), np.array(p2, float), r, r))

    def cone(p1, r1, p2, r2):
        return Solid(('cyl', np.array(p1, float), np.array(p2, float), r1, r2))

    def op(kind):
        def f(a, b, what=kind):
            log.append((kind, a, b.tree, what))
            a.tree = (kind, a.tree, b.tree)
        return f

    FM.update(box_o=box_o, cyl=cyl, cone=cone, sub=op('sub'), add=op('add'), isect=op('isect'))
    return log, lambda: FM.update(saved)


def margin(tree, P):
    """Signed margin of points P (N x 3, world mm): > 0 inside."""
    k = tree[0]
    if k == 'box':
        c, axes, half = tree[1], tree[2], tree[3]
        d = P - c
        return np.min([half[i] - np.abs(d @ axes[i]) for i in range(3)], axis=0)
    if k == 'cyl':
        p1, p2, r1, r2 = tree[1:]
        ax = p2 - p1
        L = np.linalg.norm(ax)
        u = ax / L
        d = P - p1
        t = d @ u
        rad = np.linalg.norm(d - t[:, None] * u, axis=1)
        r = r1 + (r2 - r1) * np.clip(t / L, 0, 1)
        return np.minimum(np.minimum(r - rad, t), L - t)
    a, b = margin(tree[1], P), margin(tree[2], P)
    if k == 'sub':
        return np.minimum(a, -b)
    if k == 'add':
        return np.maximum(a, b)
    if k == 'isect':
        return np.minimum(a, b)
    raise ValueError(k)


def base_primitive(tree):
    while tree[0] in ('sub', 'add', 'isect'):
        tree = tree[1]
    return tree
