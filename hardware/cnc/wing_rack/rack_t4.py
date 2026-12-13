"""
T4 (0.8 corn cob) in the tooth gaps: the toolpath for one gap at one level, built against a simulation so the bit's
engagement stays under the aluminium adaptive preset's 0.08, and the engine that measures engagement on any path.
README.md, "The teeth (T4)".

Engagement width, as measured here: at every 0.02 of travel, the material the bit's disc takes that step, projected
square to the direction of travel; the width is the spread of that projection (max - min). For a straight side cut it
is the radial step; for a plunge into a face it is the chord; for a thin sliver wrapped round a corner it is the
whole wrapped width. It is the conservative reading of "0.08 wide": the chip each tooth takes is the feed per tooth
times this width wherever the material is thicker than a feed per tooth (0.005).

Removal per mm of travel (AE_EFF): the area the disc takes per mm of the centre's travel, averaged over 0.1 of travel.
On a straight side cut it equals the step; on a concave arc (material outside it) it grows with the edge's speed-up,
(rho + R) / rho. The feed is cut so that it times the feed stays under AE_TARGET x F260. README, "Feed".
"""
import math

import numpy as np

R = 0.4                       # T4 radius
PX = 0.005                    # engagement grid
DS = 0.02                     # step along the path
TARGET = 0.07                 # roughing loops are built to measure no more than this (grid reads up to 0.005 low)
LIMIT = 0.08                  # the preset's width
STOCK = 0.03                  # left on the walls by the loops
FIN_OFFSETS = (0.015, 0.005, 0.0)
RHO = 0.5                     # loop end radius (shrinks to half the span where the gap is narrower)
A_TRY = (0.08, 0.07, 0.06, 0.05, 0.045, 0.04, 0.035, 0.03, 0.025, 0.02, 0.015, 0.012, 0.01, 0.008, 0.006, 0.005)
F_CUT, F_AIR, F_MIN = 260, 600, 30
AE_TARGET = 0.07              # removal per mm of travel x feed / F260 is held to this (the check's limit is 0.08)
AE_WIN = 5                    # steps of DS the removal is averaged over: 0.1 mm, about 9 teeth at F260
X_OUT = -(R + 0.3)            # where passes start and end in the channel (gap frame: x 0 is the tip line)
D_PT = (-(R + 0.25), 0.0)     # descent point in the channel


# ------------------------------------------------------------------ moves
def mv_line(p0, p1):
    return ('L', np.asarray(p0, float), np.asarray(p1, float))


def mv_arc(p0, p1, c, ccw):
    return ('A', np.asarray(p0, float), np.asarray(p1, float), np.asarray(c, float), bool(ccw))


def arc_angles(m):
    _, p0, p1, c, ccw = m
    a0 = math.atan2(p0[1] - c[1], p0[0] - c[0])
    a1 = math.atan2(p1[1] - c[1], p1[0] - c[0])
    if ccw:
        while a1 <= a0 + 1e-12:
            a1 += 2 * math.pi
    else:
        while a1 >= a0 - 1e-12:
            a1 -= 2 * math.pi
    return a0, a1


def mv_len(m):
    if m[0] == 'L':
        return float(np.linalg.norm(m[2] - m[1]))
    a0, a1 = arc_angles(m)
    return abs(a1 - a0) * float(np.linalg.norm(m[1] - m[3]))


def samples(m, ds=DS):
    """Points along a move (excluding its start) and the direction of travel at each."""
    L = mv_len(m)
    n = max(1, int(math.ceil(L / ds)))
    t = np.arange(1, n + 1) / n
    if m[0] == 'L':
        d = (m[2] - m[1]) / max(L, 1e-12)
        return m[1] + (m[2] - m[1]) * t[:, None], np.repeat(d[None], n, 0)
    a0, a1 = arc_angles(m)
    r = float(np.linalg.norm(m[1] - m[3]))
    a = a0 + (a1 - a0) * t
    P = m[3] + r * np.c_[np.cos(a), np.sin(a)]
    s = 1.0 if a1 > a0 else -1.0
    D = s * np.c_[-np.sin(a), np.cos(a)]
    return P, D


# ------------------------------------------------------------------ engine
class Grid:
    """A height map (top of material, program Z) on a fine grid, carved by a flat bit of radius r."""

    def __init__(self, x0, y0, x1, y1, h0, px=PX, r=R):
        self.px, self.r = px, r
        self.x0, self.y0 = x0, y0
        self.nx, self.ny = int(math.ceil((x1 - x0) / px)) + 1, int(math.ceil((y1 - y0) / px)) + 1
        self.X = x0 + np.arange(self.nx) * px
        self.Y = y0 + np.arange(self.ny) * px
        self.h = np.full((self.nx, self.ny), h0, np.float32)
        self.rr = int(r / px) + 2
        o = np.arange(-self.rr, self.rr + 1) * px
        self.ox, self.oy = np.meshgrid(o, o, indexing='ij')

    def step(self, p, m, z):
        """Carve the disc at p, tip at z; return (width, axial depth, newly cut cells) for this step."""
        i = int(round((p[0] - self.x0) / self.px))
        j = int(round((p[1] - self.y0) / self.px))
        i0, j0 = i - self.rr, j - self.rr
        a0, b0 = max(i0, 0), max(j0, 0)
        a1, b1 = min(i + self.rr + 1, self.nx), min(j + self.rr + 1, self.ny)
        if a1 <= a0 or b1 <= b0:
            return 0.0, 0.0, 0
        xs = self.X[a0:a1, None] - p[0]
        ys = self.Y[None, b0:b1] - p[1]
        disc = xs * xs + ys * ys <= self.r * self.r
        hw = self.h[a0:a1, b0:b1]
        N = disc & (hw > z + 1e-6)
        if not N.any():
            return 0.0, 0.0, 0
        XX = np.broadcast_to(xs, disc.shape)[N]
        YY = np.broadcast_to(ys, disc.shape)[N]
        nn = -XX * m[1] + YY * m[0]
        self.last_side = float(nn.mean())       # + : the metric taken was on the left of travel (conventional with M3)
        w = float(nn.max() - nn.min())
        dep = float((hw[N] - z).max())
        hw[N] = z
        return w, dep, int(N.sum())

    def run(self, moves, z, ds=DS):
        """Run moves at one height; per move: (max width, max axial depth, cells cut, [(cells, step length)])."""
        out = []
        for mvv in moves:
            P, D = samples(mvv, ds)
            sl = mv_len(mvv) / len(P)
            wm = dm = 0.0
            nc = 0
            st = []
            for p, m in zip(P, D):
                w, d, n = self.step(p, m, z)
                wm, dm, nc = max(wm, w), max(dm, d), nc + n
                st.append((n, sl))
            out.append((wm, dm, nc, st))
        return out


# ------------------------------------------------------------------ the gap, in its own frame
class GapFrame:
    """A full gap in its own frame: x 0 on the tip line, +x into the plate; y 0 midway between the tip corners."""

    def __init__(self, g):
        o = np.array([g['x_tip'], g['y_mid']])
        self.o = o
        f = lambda p: np.asarray(p, float) - o
        self.cA, self.cB = f(g['cA']), f(g['cB'])
        self.x_root = g['x_root'] - o[0]
        self.lo_tip, self.lo_tan = f(g['flank_lo'][0]), f(g['flank_lo'][1])
        self.hi_tip, self.hi_tan = f(g['flank_hi'][0]), f(g['flank_hi'][1])
        self.u_lo = (self.lo_tan - self.lo_tip) / np.linalg.norm(self.lo_tan - self.lo_tip)
        self.u_hi = (self.hi_tan - self.hi_tip) / np.linalg.norm(self.hi_tan - self.hi_tip)
        self.n_lo = (self.cA - self.lo_tan) / np.linalg.norm(self.cA - self.lo_tan)    # into the gap
        self.n_hi = (self.cB - self.hi_tan) / np.linalg.norm(self.cB - self.hi_tan)
        assert abs(np.linalg.norm(self.cA - self.lo_tan) - R) < 1e-4 and abs(np.linalg.norm(self.cB - self.hi_tan) - R) < 1e-4, \
            'the root arcs are not the bit radius'

    def key(self):
        return np.round(np.r_[self.cA, self.cB, self.lo_tip, self.hi_tip, self.x_root], 4)

    def ylo(self, x, s):
        """Tool centre y on the lower flank's offset line (R + s from the flank) at x."""
        p = self.lo_tip + self.n_lo * (R + s)
        return p[1] + (x - p[0]) * self.u_lo[1] / self.u_lo[0]

    def yhi(self, x, s):
        p = self.hi_tip + self.n_hi * (R + s)
        return p[1] + (x - p[0]) * self.u_hi[1] / self.u_hi[0]

    def inside(self, X, Y):
        """The finished gap's area (material to remove), on a grid."""
        lo = self.lo_tip[1] + X * self.u_lo[1] / self.u_lo[0]
        hi = self.hi_tip[1] + X * self.u_hi[1] / self.u_hi[0]
        g = (X >= 0) & (Y > lo) & (Y < hi) & (X <= self.x_root)
        beyond = X > min(self.lo_tan[0], self.hi_tan[0])        # past the flanks' ends: the root's stadium
        yy = np.clip(Y, self.cA[1], self.cB[1])
        return g & (~beyond | (np.hypot(X - self.cA[0], Y - yy) <= R))

    def solid(self, X, Y):
        """The teeth on either side and the plate behind (x >= 0, outside the gap)."""
        return (X >= 0) & ~self.inside(X, Y)


def stadium(gf, c, rho, s=STOCK):
    """A climb loop with its front at x = c, run counter-clockwise: in at the back's middle heading -y, under the
    bottom (G3), up the front (+y, the uncut metal at +x on the cutter's right: climb with M3), over the top (G3),
    back to the middle. Its ends are arcs tangent to the walls' stock line (the walls lean in 20 deg), of radius rho,
    or less where the gap is narrower; a circle at the narrowest. README, "The teeth (T4)"."""
    def centres(r_):
        return gf.ylo(c - r_, s + r_), gf.yhi(c - r_, s + r_)
    lo_c, hi_c = centres(rho)
    if hi_c < lo_c:
        a, b = 0.0, rho
        for _ in range(40):
            mid = (a + b) / 2
            l_, h_ = centres(mid)
            a, b = (mid, b) if h_ >= l_ else (a, mid)
        rho = a
        lo_c, hi_c = centres(rho)
        hi_c = lo_c = (lo_c + hi_c) / 2
    ym = (lo_c + hi_c) / 2
    xb = c - 2 * rho
    out = []
    if ym - lo_c > 1e-6:
        out.append(mv_line((xb, ym), (xb, lo_c)))
    out.append(mv_arc((xb, lo_c), (c, lo_c), (c - rho, lo_c), True))
    if hi_c - lo_c > 1e-6:
        out.append(mv_line((c, lo_c), (c, hi_c)))
    out.append(mv_arc((c, hi_c), (xb, hi_c), (c - rho, hi_c), True))
    if hi_c - ym > 1e-6:
        out.append(mv_line((xb, hi_c), (xb, ym)))
    return out, (xb, ym)


def contour(gf, s):
    """A finishing pass s off the walls: in along the lower flank, across the root, out along the upper flank (climb)."""
    xr = gf.x_root - R - s
    a = (X_OUT, gf.ylo(X_OUT, s))
    b = (xr, gf.ylo(xr, s))
    c = (xr, gf.yhi(xr, s))
    d = (X_OUT, gf.yhi(X_OUT, s))
    pts = [a, b, c, d]
    out = []
    for p, q in zip(pts, pts[1:]):
        out += split_near(p, q, [b, c])
    return out


def split_near(p, q, corners, near=0.5, piece=0.05):
    """A line cut into short pieces within `near` of a corner, so a slower corner feed stays local."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    L = np.linalg.norm(q - p)
    n = max(1, int(math.ceil(L / piece)))
    ts = [0.0]
    for k in range(1, n + 1):
        t = k / n
        pt = p + (q - p) * t
        if k == n or min(np.linalg.norm(pt - np.asarray(cn)) for cn in corners) < near:
            ts.append(t)
    return [mv_line(p + (q - p) * t0, p + (q - p) * t1) for t0, t1 in zip(ts, ts[1:])]


def build_level(gf, log=None):
    """The moves for one gap at one level, from the descent point back to it, each with the feed the simulation
    gives it, and the engagement it measured. Built against a 2D simulation of the level (walls are vertical and every
    level starts the same, so one level stands for all)."""
    x0, x1 = X_OUT - 2 * RHO - R - 0.3, gf.x_root + 0.2
    y0, y1 = gf.ylo(x0, 0) - R - 0.3, gf.yhi(x0, 0) + R + 0.3
    G = Grid(x0, y0, x1, y1, -10.0)
    XX, YY = np.meshgrid(G.X, G.Y, indexing='ij')
    G.h[XX >= 0] = 0.0                       # the tip line is finished by T1 before T4 comes
    solid = gf.solid(XX, YY)
    Z = -1.0
    seq = []                                  # (move, width, depth)
    cur = np.array(D_PT)
    c = -R
    c_end = gf.x_root - R - STOCK
    loops = 0
    while c < c_end - 1e-9:
        for a in A_TRY:
            cn = min(c + a, c_end)
            mvs, start = stadium(gf, cn, RHO)
            mvs = [mv_line(cur, start)] + mvs
            save = G.h.copy()
            res = G.run(mvs, Z)
            if max(r[0] for r in res) <= TARGET:
                break
            G.h = save
        else:
            raise RuntimeError('no step keeps the loop at c %.3f under %.3f' % (cn, TARGET))
        seq += [(m, r[0], r[1], r[3]) for m, r in zip(mvs, res)]
        cur = np.array(start)
        c = cn
        loops += 1
        if log:
            log('loop %d front %.3f step %.3f width %.3f' % (loops, c, a, max(r[0] for r in res)))
    # out of the gap along its middle, then the finishing passes
    out = [mv_line(cur, (X_OUT, cur[1]))]
    for s in FIN_OFFSETS:
        cs = contour(gf, s)
        out.append(mv_line(out[-1][2], cs[0][1]))
        out += cs
    out.append(mv_line(out[-1][2], D_PT))
    out = [m for m in out if mv_len(m) > 1e-6]
    res = G.run(out, Z)
    seq += [(m, r[0], r[1], r[3]) for m, r in zip(out, res)]
    ae = move_ae(seq, PX)
    left = gf.inside(XX, YY) & (G.h > Z + 1e-6)
    over = solid & (G.h < -1e-6)
    # the grid's own cell on a wall is not an overcut: erode by one cell
    from scipy.ndimage import binary_erosion
    over_core = over & binary_erosion(solid, iterations=1)
    info = dict(loops=loops, left_cells=int(left.sum()), overcut_cells=int(over_core.sum()), px=PX)
    info['ae_eff_max'] = round(float(max(ae)), 4)
    return [(m, feed_for(w, a), w, d) for (m, w, d, _), a in zip(seq, ae)], info


def rolling_ae(cells, lens, px=PX, win=AE_WIN):
    """Removal per mm of travel at each step, averaged over `win` steps centred on it."""
    a = np.asarray(cells, float) * px * px
    L = np.asarray(lens, float)
    k = np.ones(win)
    return np.convolve(a, k, 'same') / np.maximum(np.convolve(L, k, 'same'), 1e-9)


def move_ae(seq, px=PX):
    """Each move's highest averaged removal per mm of travel, over the whole level's steps in order."""
    cells, lens, owner = [], [], []
    for i, (_, _, _, st) in enumerate(seq):
        for n, sl in st:
            cells.append(n)
            lens.append(sl)
            owner.append(i)
    r = rolling_ae(cells, lens, px)
    ae = np.zeros(len(seq))
    np.maximum.at(ae, np.array(owner), r)
    return ae.tolist()


def feed_for(w, ae=0.0):
    """F260, cut where the width passes 0.075 (the root corners) or the removal per mm passes AE_TARGET (concave arcs);
    F600 in air (still capped by the removal its 0.1 window sees)."""
    f = float(F_AIR if w <= 0 else F_CUT)
    if w > LIMIT - 0.005:
        f = min(f, F_CUT * (LIMIT - 0.005) / w)
    if ae > 0:
        f = min(f, F_CUT * AE_TARGET / ae)
    return max(F_MIN, int(f))
