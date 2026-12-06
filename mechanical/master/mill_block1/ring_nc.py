"""
The cut round each part, as plain contours instead of Fusion's adaptive and 3D
wall passes, and the reordering of Fusion's own inside passes part by part.
holes_nc.py joins it all. README.md, "Part by part, contours round the parts",
says why and what each pass is.
"""
import math, os, re, sys
import numpy as np
from scipy.ndimage import distance_transform_edt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nc_sim as S          # noqa: E402

W, L, T, PX = S.W, S.L, S.T, S.PX
R = 3.175 / 2
RING = S.LAY.get("ring", 5.69)   # tool centre up to this far out from a part's outline: the 7.28 band Fusion's ring cut cleared,
                                 # which its inside passes count on; a tight blank may ask for one bit's width (front_offcut.py)
LEAVE, VLEAVE = 0.2, 0.15   # roughing leaves this on walls and over surfaces: one small finishing pass
STEP = 2.4                  # between concentric loops (Kai, 2026-12-03: more aggressive step-overs); cover() fills what this leaves
COVER_MIN = 0.5             # mm2: uncut spots smaller than this get no loop of their own (bigger ones would meet the next level standing taller)
RAMP_DEG = 3.0
# Chip load: the feed is capped at 1200, so light cuts run at a lower RPM (README, "Chip load")
S_ROUGH, S_FINISH = 10000, 8000
F_SLOT, F_FINISH, F_PLUNGE = 1000, 1200, 280
F_ROUGH = 1200              # loops beside a cut one take up to STEP of the bit's side, 4.5 deep at most: under the adaptive preset's load (1.21 x 10)
LINK = 1.0                  # rapids between loops this far over the block's top
SAFE = 15.0
MARGIN = RING + R + 5.0
SPIRAL_LAP = None            # mm per lap for a full-width first loop (aggressive(): spiral down instead of slotting a whole level)
ONE_FINISH = False          # aggressive(): one finishing loop at the deepest level, no stepped runs
STEP_SIDE = {}              # per-side step-over, if set
FINE_STEP = {"top": 1.0, "bottom": 0.5}   # finishing follows chamfers and slopes in steps this deep: finer on the faces
MOVED = 0.05                # an outline that moved more than this since the level above gets a pass
EXTEND = 2.0                # each such pass runs on this far either side
EDGE_IN = 1.0               # only along the outline: tool centre at most this far inside it (the rest is Fusion's inside passes)

# depths from the top of the side being cut
MEET, SKIN, DEEPEST = 12.0, 0.5, 17.0
TOP_ROUGH, TOP_FINISH = [4.0, 8.0, 12.0], [6.0, 12.0]
BOT_DEPTH = T - MEET - SKIN                              # stops SKIN short of the top side's ring: 9.0 on 21.5, 7.5 on 20
BOT_ROUGH, BOT_FINISH = [BOT_DEPTH / 2, BOT_DEPTH], ([5.0, BOT_DEPTH] if BOT_DEPTH > 5.5 else [BOT_DEPTH])
THRU_ROUGH = THRU_FINISH = [round((BOT_DEPTH + DEEPEST) / 2, 2), DEEPEST]


# ---------------------------------------------------------------- contours

def contours(f, level=0.0):
    """Closed loops where f crosses level (grid index units), by marching squares."""
    g = np.pad(f - level, 1, constant_values=-1e9)
    nx, ny = g.shape
    a = g[:-1, :-1]; b = g[1:, :-1]; c = g[1:, 1:]; d = g[:-1, 1:]
    code = (a > 0).astype(np.int8) | ((b > 0) << 1).astype(np.int8) | ((c > 0) << 2).astype(np.int8) | ((d > 0) << 3).astype(np.int8)
    ii, jj = np.nonzero((code != 0) & (code != 15))

    def pt(e):
        k, i, j = e
        if k == 0:      # (i,j)-(i+1,j)
            v0, v1 = g[i, j], g[i + 1, j]; t = v0 / (v0 - v1); return (i + t - 1, j - 1)
        v0, v1 = g[i, j], g[i, j + 1]; t = v0 / (v0 - v1); return (i - 1, j + t - 1)
    nb = {}

    def link(e1, e2):
        nb.setdefault(e1, []).append(e2); nb.setdefault(e2, []).append(e1)
    for i, j in zip(ii, jj):
        cd = code[i, j]
        eb, er, et, el = (0, i, j), (1, i + 1, j), (0, i, j + 1), (1, i, j)   # bottom, right, top, left
        segs = {1: [(el, eb)], 2: [(eb, er)], 3: [(el, er)], 4: [(er, et)], 6: [(eb, et)], 7: [(el, et)],
                8: [(et, el)], 9: [(et, eb)], 11: [(et, er)], 12: [(er, el)], 13: [(er, eb)], 14: [(eb, el)]}
        if cd in (5, 10):
            centre = (g[i, j] + g[i + 1, j] + g[i + 1, j + 1] + g[i, j + 1]) / 4
            if (cd == 5) == (centre > 0):
                s = [(el, et), (eb, er)]
            else:
                s = [(el, eb), (er, et)]
        else:
            s = segs[cd]
        for e1, e2 in s:
            link(e1, e2)
    loops = []; seen = set()
    for e0 in nb:
        if e0 in seen:
            continue
        loop = [e0]; seen.add(e0); prev = None; cur = e0
        while True:
            nxt = [e for e in nb[cur] if e != prev and e not in seen]
            if not nxt:
                break
            prev, cur = cur, nxt[0]; seen.add(cur); loop.append(cur)
        if len(loop) >= 8:
            loops.append(np.array([pt(e) for e in loop], float))
    return loops


def simplify(p, tol):
    """Douglas-Peucker on a closed loop (no repeated end point)."""
    n = len(p)
    if n < 4:
        return p
    keep = np.zeros(n + 1, bool); keep[0] = keep[n] = True
    q = np.vstack([p, p[:1]])
    k = int(np.argmax(np.hypot(*(p - p[0]).T)))
    keep[k] = True
    stack = [(0, k), (k, n)]
    while stack:
        s, e = stack.pop()
        if e - s < 2:
            continue
        a, b = q[s], q[e]; ab = b - a; L2 = ab @ ab
        seg = q[s + 1:e] - a
        if L2 < 1e-12:
            dist = np.hypot(*seg.T)
        else:
            dist = np.abs(seg[:, 0] * ab[1] - seg[:, 1] * ab[0]) / math.sqrt(L2)
        m = int(np.argmax(dist))
        if dist[m] > tol:
            keep[s + 1 + m] = True; stack += [(s, s + 1 + m), (s + 1 + m, e)]
    return q[keep][:-1]


def bilinear(f, x, y):
    i, j = int(x), int(y); fx, fy = x - i, y - j
    i = min(max(i, 0), f.shape[0] - 2); j = min(max(j, 0), f.shape[1] - 2)
    return (f[i, j] * (1 - fx) * (1 - fy) + f[i + 1, j] * fx * (1 - fy) + f[i, j + 1] * (1 - fx) * fy + f[i + 1, j + 1] * fx * fy)


def climb(loop, f):
    """Orient a loop so the side where f is lower (the wood still to cut, or
    the part) is on the right of the bit: climb milling with the spindle CW."""
    votes = 0
    for k in range(0, len(loop), max(1, len(loop) // 24)):
        a, b = loop[k], loop[(k + 1) % len(loop)]
        t = b - a; n = np.hypot(*t)
        if n < 1e-9:
            continue
        r = np.array([t[1], -t[0]]) / n
        m = (a + b) / 2
        votes += 1 if bilinear(f, *(m + 2.0 * r)) < bilinear(f, *(m - 2.0 * r)) else -1
    return loop if votes >= 0 else loop[::-1]


def runs(loop, flag, extend):
    """The stretches of a closed loop where flag is set, each lengthened by
    extend mm at both ends, as open polylines in the loop's direction."""
    n = len(loop)
    if flag.all():
        return [np.vstack([loop, loop[:1]])]
    if not flag.any():
        return []
    seg = np.hypot(*(np.roll(loop, -1, axis=0) - loop).T)
    k0 = int(np.argmin(flag))                 # start the walk on an unflagged point
    idx = [(k0 + m) % n for m in range(n)]
    out = []; cur = None
    for k in idx:
        if flag[k]:
            cur = [k] if cur is None else cur + [k]
        elif cur is not None:
            out.append(cur); cur = None
    if cur is not None:
        out.append(cur)
    paths = []
    for r in out:
        a, b = r[0], r[-1]
        back = 0.0
        while back < extend and len(r) < n:
            a = (a - 1) % n; back += seg[a]; r = [a] + r
        fwd = 0.0
        while fwd < extend and len(r) < n:
            fwd += seg[b]; b = (b + 1) % n; r = r + [b]
        paths.append(loop[r])
    return paths


def simplify_open(p, tol):
    if len(p) < 3:
        return p
    keep = np.zeros(len(p), bool); keep[0] = keep[-1] = True
    stack = [(0, len(p) - 1)]
    while stack:
        s, e = stack.pop()
        if e - s < 2:
            continue
        a, b = p[s], p[e]; ab = b - a; L2 = ab @ ab
        seg = p[s + 1:e] - a
        dist = np.hypot(*seg.T) if L2 < 1e-12 else np.abs(seg[:, 0] * ab[1] - seg[:, 1] * ab[0]) / math.sqrt(L2)
        m = int(np.argmax(dist))
        if dist[m] > tol:
            keep[s + 1 + m] = True; stack += [(s, s + 1 + m), (s + 1 + m, e)]
    return p[keep]


# ---------------------------------------------------------------- geometry per part

class Part:
    def __init__(self, name, top_all, bot_all):
        t, b = S.envelopes([name])
        sil = np.isfinite(t)
        I, J = np.nonzero(sil)
        m = int(MARGIN / PX)
        # The window may reach past the block's edges (padded with "no part"),
        # so a ring that runs off a free edge is worked out in the air there,
        # not closed off along the grid's edge (front_offcut.py's tight blank).
        self.i0, self.j0 = I.min() - m, J.min() - m
        self.i1, self.j1 = I.max() + m + 1, J.max() + m + 1

        def cut_out(a):
            w = np.full((self.i1 - self.i0, self.j1 - self.j0), np.nan)
            a0, b0 = max(self.i0, 0), max(self.j0, 0)
            a1, b1 = min(self.i1, a.shape[0]), min(self.j1, a.shape[1])
            w[a0 - self.i0:a1 - self.i0, b0 - self.j0:b1 - self.j0] = a[a0:a1, b0:b1]
            return w
        self.name = name
        self.top, self.bot = cut_out(t), cut_out(b)
        self.top_all, self.bot_all = cut_out(top_all), cut_out(bot_all)
        self.sil = np.isfinite(self.top)
        self.d_sil = np.maximum(distance_transform_edt(~self.sil) * PX - PX / 2, 0.0)
        self.d_in = distance_transform_edt(self.sil) * PX          # how far inside the outline
        # the outline with its small holes filled (bolt holes, counterbores), for the 3D
        # finishing; the eye's 48 mm bore stays open (ocl_finish.py)
        from scipy.ndimage import binary_fill_holes, label as _label
        holes = binary_fill_holes(self.sil) & ~self.sil
        hl, hn = _label(holes)
        self.sil_filled = self.sil.copy()
        for k in range(1, hn + 1):
            if (hl == k).sum() * PX * PX < 100.0:
                self.sil_filled |= hl == k
        self.centre = ((I.mean() + 0.5) * PX, (J.mean() + 0.5) * PX)

    def forbidden(self, side, zl, vleave, own=False):
        t, b = (self.top, self.bot) if own else (self.top_all, self.bot_all)
        with np.errstate(invalid="ignore"):
            if side == "top":
                return np.isfinite(t) & (t > zl - vleave)
            return np.isfinite(b) & (b < zl + vleave)

    def dist(self, mask):
        return distance_transform_edt(~mask) * PX - PX / 2

    def to_model(self, loop):
        return np.column_stack([(loop[:, 0] + self.i0 + 0.5) * PX, (loop[:, 1] + self.j0 + 0.5) * PX])

    def rough_loops(self, side, zl):
        """Concentric loops over the ring at one level, innermost-of-the-wood first."""
        d_all = self.dist(self.forbidden(side, zl, VLEAVE))
        g = np.minimum(d_all - (R + LEAVE), RING - self.d_sil + self.d_in)   # a distance inside the outline too, so the loops keep going into hollows
        out = []
        tight = RING < R + LEAVE + 0.6
        if tight:
            # A ring about one bit wide is narrower than the grid can hold as a band:
            # one exact slot follows the part's full outline (the same at every level,
            # so a deeper slot never steps out into wood nothing above it cut) at
            # R + LEAVE, and the concentric loops are kept for hollows inside the outline.
            f = np.minimum(d_all, self.d_sil) - (R + LEAVE)
            for lp in contours(f / PX, 0.0):
                m = self.to_model(climb(simplify(lp, 0.15), f))
                ii = (m[:, 0] / PX - self.i0).astype(int).clip(0, self.sil.shape[0] - 1)
                jj = (m[:, 1] / PX - self.j0).astype(int).clip(0, self.sil.shape[1] - 1)
                if np.median(self.d_sil[ii, jj]) <= RING + 0.5:
                    out.append((m, True))
            g = np.where(self.d_in > 0, g, -1.0)
            if g.max() <= 0:
                return out
        e = min(0.02, max(g.max(), 0.0) / 2)      # a ring only a bit wide peaks under 0.02
        levels = []
        step = STEP_SIDE.get(side, STEP)
        while e < g.max():
            levels.append(e); e += step
        grid_loops = []
        for e in reversed(levels):
            for lp in contours(g / PX, e / PX):
                lp = climb(simplify(lp, 0.15), g)
                grid_loops.append(lp)
                out.append((self.to_model(lp), self.is_slot(lp, g, e)))
        return out + [(self.to_model(lp), False) for lp in self.cover(g, grid_loops)]

    def cover(self, g, loops):
        """Loops STEP apart can leave a strip uncut in the middle of a patch
        (where g peaks between two levels). Each such strip gets one more loop
        of g just under its peak, so it stays clear of the part, added until the
        strip is within the bit's radius of a path."""
        from scipy.ndimage import label, binary_dilation
        allowed = g >= 0.02
        if not allowed.any():
            return []
        need = (distance_transform_edt(~allowed) * PX) <= R - 0.1

        def covered(ls):
            m = np.zeros(g.shape, bool)
            for lp in ls:
                q = np.vstack([lp, lp[:1]])
                for a, b in zip(q[:-1], q[1:]):
                    n = max(1, int(np.hypot(*(b - a)) / 0.5))
                    t = np.linspace(0, 1, n + 1)[:, None]
                    pts = (a + (b - a) * t).round().astype(int)
                    ok = (pts[:, 0] >= 0) & (pts[:, 0] < g.shape[0]) & (pts[:, 1] >= 0) & (pts[:, 1] < g.shape[1])
                    m[pts[ok, 0], pts[ok, 1]] = True
            return (distance_transform_edt(~m) * PX) <= R - 0.05
        extra = []
        for _ in range(4):
            lab, n = label(need & ~covered(loops + extra))
            comps = [lab == k for k in range(1, n + 1)]
            comps = [c for c in comps if c.sum() * PX * PX >= COVER_MIN]
            if not comps:
                break
            for comp in comps:
                # the level from the strip itself (its lowest stretch), so the loop runs along it
                level = max(0.02, float(np.percentile(g[comp], 10)) - 0.3)
                near = binary_dilation(comp, iterations=int(1.5 / PX))
                g_loc = np.where(near, g, -1e9)
                for lp in sorted(contours(g_loc / PX, level / PX), key=len, reverse=True):
                    extra.append(climb(simplify(lp, 0.15), g))
                    if (comp & ~covered(loops + extra)).sum() * PX * PX < COVER_MIN:
                        break
        return extra

    def rough_area(self, side, zl):
        """Where the first level's roughing reaches (tool centres plus the bit's radius), for grouping regions."""
        from scipy.ndimage import binary_dilation
        d_all = self.dist(self.forbidden(side, zl, VLEAVE))
        g = np.minimum(d_all - (R + LEAVE), RING - self.d_sil + self.d_in)
        area = g >= -0.05
        if RING < R + LEAVE + 0.6:
            area |= np.abs(d_all - (R + LEAVE)) < 0.1
        return binary_dilation(area, iterations=int(R / PX))

    def region_of(self, lp, regions):
        """The region (label) most of a model-frame loop lies in; 0 if none."""
        ii = (lp[:, 0] / PX - self.i0).astype(int).clip(0, regions.shape[0] - 1)
        jj = (lp[:, 1] / PX - self.j0).astype(int).clip(0, regions.shape[1] - 1)
        v = regions[ii, jj]; v = v[v > 0]
        return int(np.bincount(v).argmax()) if len(v) else 0

    def is_slot(self, lp, g, e):
        """A loop with no loop of the next level beside it (on its left, where g
        rises) cuts a full-width slot: the first one in each patch of wood."""
        t = np.roll(lp, -1, axis=0) - lp; n = np.hypot(*t.T); ok = n > 1e-9
        left = np.column_stack([-t[ok, 1], t[ok, 0]]) / n[ok, None]
        q = lp[ok] + left * (STEP / PX)
        vals = np.array([bilinear(g, *pt) for pt in q[::max(1, len(q) // 40)]])
        return bool(np.median(vals) < e + STEP - 0.1)

    def slot_loops(self, side, zl):
        """One loop LEAVE off the part: the last cut is only a slot round each
        part, so the 0.5 web between the two sides' rings keeps the waste in one
        piece with the frame (README, "Part by part")."""
        mask = self.forbidden(side, zl, VLEAVE, own=True)
        if not mask.any():
            return []
        f = self.dist(mask) - R - LEAVE
        out = []
        for lp in contours(f / PX, 0.0):
            m = self.to_model(climb(simplify(lp, 0.15), f))
            ii = (m[:, 0] / PX - self.i0).astype(int).clip(0, self.sil.shape[0] - 1)
            jj = (m[:, 1] / PX - self.j0).astype(int).clip(0, self.sil.shape[1] - 1)
            if np.median(self.d_sil[ii, jj]) <= RING:
                out.append(m)
        return out

    def finish_paths(self, side, d_from, d_to, full):
        """Finishing from depth d_from to d_to: full loops at the depths in
        full, and between them, every FINE_STEP, only the stretches of the
        loop where the part's outline has moved since the level above (its
        chamfers, rounds and slopes)."""
        out = []
        if ONE_FINISH:
            last = [d for d in full if d_from < d <= d_to + 1e-6]
            if not last or max(last) < max(full) - 1e-6:
                return []
            mask = self.forbidden(side, model_z(side, max(last)), 0.0, own=True)
            return [("loop", lp, max(last)) for lp in self.finish_loops(side, model_z(side, max(last)), mask)]
        levels = sorted(set([round(d, 3) for d in np.arange(d_from + FINE_STEP[side], d_to + 1e-6, FINE_STEP[side])] +
                            [d for d in full if d_from < d <= d_to + 1e-6]))
        prev = self.forbidden(side, model_z(side, d_from), 0.0, own=True) if d_from > 0 else None
        for d in levels:
            mask = self.forbidden(side, model_z(side, d), 0.0, own=True)
            if d in full:
                out += [("loop", lp, d) for lp in self.finish_loops(side, model_z(side, d), mask)]
            elif prev is not None and mask.sum() > prev.sum():
                d_prev = self.dist(prev) if prev.any() else np.full(mask.shape, 1e9)
                for lp in self.finish_loops(side, model_z(side, d), mask, simplify_it=False):
                    g = lp / PX - np.array([self.i0 + 0.5, self.j0 + 0.5])
                    moved = np.array([bilinear(d_prev, gx, gy) > R + 0.03 + MOVED and bilinear(self.d_in, gx, gy) < EDGE_IN
                                      for gx, gy in g])
                    for run in runs(lp, moved, EXTEND):
                        out.append(("run", simplify_open(run, 0.015), d))
            elif prev is None and mask.any():
                out += [("loop", lp, d) for lp in self.finish_loops(side, model_z(side, d), mask)]
            prev = mask
        return out

    def finish_loops(self, side, zl, mask=None, simplify_it=True):
        if mask is None:
            mask = self.forbidden(side, zl, 0.0, own=True)
        if not mask.any():
            return []
        f = self.dist(mask) - R - 0.03
        out = []
        for lp in contours(f / PX, 0.0):
            lp = climb(simplify(lp, 0.15) if simplify_it else lp, f)   # the part, where f is low, on the right
            m = self.to_model(lp)
            ii = ((m[:, 0] / PX - self.i0)).astype(int).clip(0, self.sil.shape[0] - 1)
            jj = ((m[:, 1] / PX - self.j0)).astype(int).clip(0, self.sil.shape[1] - 1)
            if np.median(self.d_sil[ii, jj]) <= RING:     # round this part, not a far stray
                out.append(m)
        return out


# ---------------------------------------------------------------- G-code

def frame(side, x, y):
    return (x, y) if side == "top" else S.bottom_xy(x, y)


def loop_code(side, loop, z_from, z_to, feed, pos, per_lap=None):
    """One closed loop: start nearest pos, rapid to just over z_from, ramp down
    along the loop to z_to, one full lap. Returns lines and the end point."""
    P = np.array([frame(side, x, y) for x, y in loop])
    if side != "top":
        P = P[::-1]          # mirrored frame: reverse to keep climb milling
    if pos is not None:
        k = int(np.argmin(np.hypot(*(P - np.array(pos)).T)))
        P = np.roll(P, -k, axis=0)
    out = ["G0 Z%.1f" % LINK, "G0 X%.3f Y%.3f" % tuple(P[0]), "G0 Z%.3f" % (z_from + 0.3)]
    seg = np.hypot(*(np.roll(P, -1, axis=0) - P).T)
    drop_per_mm = math.tan(math.radians(RAMP_DEG))
    if per_lap:                                     # spiral: per_lap down each time round, never a full-depth slot
        drop_per_mm = min(drop_per_mm, per_lap / max(seg.sum(), 1e-6))
    z = z_from + 0.3; k = 0; first = True; n = len(P)
    while z > z_to + 1e-6:
        z = max(z_to, z - seg[k % n] * drop_per_mm)
        q = P[(k + 1) % n]
        out.append("G1 X%.3f Y%.3f Z%.3f%s" % (q[0], q[1], z, " F%d" % feed if first else ""))
        first = False; k += 1
    start = k % n
    for m in range(1, n + 1):
        q = P[(start + m) % n]
        out.append("G1 X%.3f Y%.3f%s" % (q[0], q[1], " F%d" % feed if first else ""))
        first = False
    out.append("G0 Z%.1f" % LINK)
    return out, tuple(P[start])


def run_code(side, run, z_to, feed):
    """An open stretch at one depth: rapid over its start, straight down (holes_nc.py
    turns that into pecks if there is wood), along, up."""
    P = np.array([frame(side, x, y) for x, y in run])
    out = ["G0 Z%.1f" % LINK, "G0 X%.3f Y%.3f" % tuple(P[0]), "G0 Z%.3f" % z_to]
    out.append("G1 X%.3f Y%.3f F%d" % (P[1][0], P[1][1], feed))
    out += ["G1 X%.3f Y%.3f" % tuple(q) for q in P[2:]]
    out.append("G0 Z%.1f" % LINK)
    return out, tuple(P[-1])


def finish_code(side, items, prev, pos):
    out = []
    for kind, pts, d in items:
        if kind == "loop":
            lines, pos = loop_code(side, pts, prev, -d, F_FINISH, pos)
            prev = -d
        else:
            if side != "top":
                pts = pts[::-1]
            lines, pos = run_code(side, pts, -d, F_FINISH)
        out += lines
    return out, pos


def surface_z(side):
    return -0.5 if side == "top" else 0.0       # the top side is faced 0.5 first


def model_z(side, depth):
    return T - depth if side == "top" else depth


def ring_section(part, side, rough, finish, title, z_start=None, which="both"):
    """Rough then finish round one part, level by level. which: "inside" (only
    loops whose tool centre lies inside the part's outline: faces and hollows,
    no finishing), "outline" (the ring round it and its wall finish) or "both".
    Kai, 2026-12-04: carve inside first, cut the outline near the end (README, "Outline last")."""
    out = ["", "(%s - %s)" % (title, part.name), "G0 Z%.1f" % SAFE, "S%d M3" % S_ROUGH]
    pos = None
    top = surface_z(side) if z_start is None else -z_start
    # Depth first (Kai, 2026-12-04): each region of wood (the ring, each hollow) is taken
    # all the way down before the next. Regions are the patches of the first level's
    # cut; deeper patches sit inside them. README, "Chip load".
    from scipy.ndimage import label
    first = part.rough_area(side, model_z(side, rough[0]))
    regions, _ = label(first)
    items = []
    for k, d in enumerate(rough):
        z_from = top if k == 0 else -rough[k - 1]
        for lp, slot in part.rough_loops(side, model_z(side, d)):
            if which != "both":
                ii = (lp[:, 0] / PX - part.i0).astype(int).clip(0, part.d_sil.shape[0] - 1)
                jj = (lp[:, 1] / PX - part.j0).astype(int).clip(0, part.d_sil.shape[1] - 1)
                outside = np.median(part.d_sil[ii, jj]) > 0.3
                if outside != (which == "outline"):
                    continue
            items.append((part.region_of(lp, regions), k, z_from, d, lp, slot))
    seen = []
    for it in items:
        if it[0] not in seen:
            seen.append(it[0])
    for reg in seen:
        for _, k, z_from, d, lp, slot in sorted((it for it in items if it[0] == reg), key=lambda it: it[1]):
            lines, pos = loop_code(side, lp, z_from, -d, F_SLOT if slot else F_ROUGH, pos, SPIRAL_LAP if slot else None)
            out += lines
    if which != "inside":
        lines, pos = finish_code(side, part.finish_paths(side, 0.0, finish[-1], finish), surface_z(side), pos)
        out += ["S%d M3" % S_FINISH] + lines
    out.append("G0 Z%.1f" % SAFE)
    return out


def through_section(parts, side, rough, finish, z_start, title):
    """The last cut: level by level over every part, so nothing comes free
    until the deepest level."""
    out = ["", "(%s)" % title, "G0 Z%.1f" % SAFE]
    pos = None; prev = -z_start
    for d, df in zip(rough, finish):
        for p in parts:
            out.append("S%d M3" % S_ROUGH)
            for lp in p.slot_loops(side, model_z(side, d)):
                lines, pos = loop_code(side, lp, prev, -d, F_SLOT, pos); out += lines
            lines, pos = finish_code(side, p.finish_paths(side, -prev, df, finish), prev, pos)
            out += ["S%d M3" % S_FINISH] + lines
        prev = -d
    out.append("G0 Z%.1f" % SAFE)
    return out


# ---------------------------------------------------------------- Fusion's passes, split and sorted by part

def chunks(lines, to_model, boxes):
    """Split a posted op at its retracts. Each piece is made self-contained
    (rapid up, over, down to where it started) and given to the part whose
    box holds most of its cutting points."""
    x = y = z = None; mode = 0; feed = None
    out = []; cur = None
    for raw in lines:
        s = re.sub(r"\(.*?\)", "", raw).strip().upper()
        w = dict((k, float(v)) for k, v in re.findall(r"([XYZF])([-+]?(?:\d+\.?\d*|\.\d+))", s))
        for g in re.findall(r"G(\d+)", s):
            if int(g) in (0, 1, 2, 3):
                mode = int(g)
        if cur is None:
            if x is None or z is None:
                pass
            cur = dict(start=(x, y, z), feed=feed, lines=[], pts=[])
        if "F" in w:
            feed = w["F"]
        cur["lines"].append(raw)
        x, y, z = w.get("X", x), w.get("Y", y), w.get("Z", z)
        if z is not None and z < 0 and x is not None:
            cur["pts"].append(to_model(x, y))
        if mode == 0 and "Z" in w and len(w) == 1 and z >= 4.99:
            out.append(cur); cur = None
    if cur is not None and cur["lines"]:
        out.append(cur)
    names = list(boxes)
    for c in out:
        if not c["pts"]:
            c["part"] = None; continue
        P = np.array(c["pts"])
        votes = [np.sum((P[:, 0] >= b[0] - 6) & (P[:, 0] <= b[2] + 6) & (P[:, 1] >= b[1] - 6) & (P[:, 1] <= b[3] + 6)) for b in boxes.values()]
        c["part"] = names[int(np.argmax(votes))]
        c["spans"] = int(sum(v > 0 for v in votes))
    return out


def entry_xy(c):
    """Where the piece first heads down towards the wood: always over its own
    part. The piece's start (where the previous piece ended in Fusion's order)
    may be over another part, or off a smaller blank once the part is moved."""
    x, y, z = c["start"]
    for raw in c["lines"]:
        s = re.sub(r"\(.*?\)", "", raw).strip().upper()
        w = dict((k, float(v)) for k, v in re.findall(r"([XYZ])([-+]?(?:\d+\.?\d*|\.\d+))", s))
        x, y, z = w.get("X", x), w.get("Y", y), w.get("Z", z)
        if z is not None and z < 4.99 and x is not None:
            return x, y
    return x, y


def chunk_code(c):
    x, y, z = c["start"]
    head = ["G0 Z%.1f" % SAFE]
    if x is not None:
        ex, ey = entry_xy(c)
        head += ["G0 X%.3f Y%.3f" % (ex, ey), "G0 Z%.3f" % max(z, LINK)]
    body = list(c["lines"])
    # the first feed move gets the feed that was in force
    mode = 0
    for k, raw in enumerate(body):
        s = re.sub(r"\(.*?\)", "", raw).upper()
        g = re.findall(r"G([0-3])\b", s)
        if g:
            mode = int(g[-1])
        if "F" in s:
            break
        if mode in (1, 2, 3) and re.search(r"[XYZ]", s) and c["feed"]:
            body[k] = raw.rstrip() + " F%g" % c["feed"]
            break
    return head + body


def op_lines(body, title):
    """The lines of one Fusion op inside a posted body, from its title to the next title or the end."""
    k = body.index("(%s)" % title)
    e = next((i for i in range(k + 1, len(body)) if re.match(r"^\(\d+ [A-Z]", body[i])), None)
    seg = body[k + 1:e]
    # drop the post's tool-change block if it is there (the program already runs T20)
    return [s for s in seg if not re.match(r"^(T\d+M6|M400|M851|S\d+ M3|G54|M7|M9|M5|M852|\(\d+\))\s*$", s.strip())]


def order(names, start=(0.0, 0.0)):
    """Parts in nearest-neighbour order from the front-left corner."""
    cs = {n: c for n, c in names.items()}
    out = []; p = np.array(start)
    while cs:
        n = min(cs, key=lambda k: np.hypot(*(np.array(cs[k]) - p)))
        out.append(n); p = np.array(cs.pop(n))
    return out


def aggressive():
    """Kai, 2026-12-04: "I want one finishing pass, not loads. And then everything else should be
    aggressive step downs and roughing." Deeper levels, about the deep-adaptive preset's load per
    pass, a spiral first loop, one finishing loop. README.md, "Aggressive profile"."""
    global TOP_ROUGH, TOP_FINISH, BOT_FINISH, THRU_FINISH, SPIRAL_LAP, ONE_FINISH, STEP_SIDE
    TOP_ROUGH, TOP_FINISH = [6.0, 12.0], [12.0]
    BOT_FINISH = [BOT_DEPTH]
    SPIRAL_LAP = 3.0
    ONE_FINISH = True
    STEP_SIDE = {"top": 2.0, "bottom": 2.4}
