"""
The nest: as many of the wings' 5 mm 6061 parts as fit on Kai's L-shaped plate, by priority (caps, racks, leaves,
clamps). Why each rule is what it is: README.md beside this file, "The nest".

    ~/.local/share/crown-cad/bin/python -I nest.py                                  # 100 x 100 x 5.00, notch 32 x 76
    ~/.local/share/crown-cad/bin/python -I nest.py --plate 100 100 5.02 --notch 32 76

The frame here is SETUP 2's, the top up, seen from above, X0 not yet moved: u from 0 (left) to W (right), Y from 0
(front) to L (back). The plate's long straight face (marked X0 in setup 1) is on the RIGHT, u = W; the notch is the
front-LEFT rectangle u 0..NX, Y 0..NY. Setup 1 sees the same plate turned like a page: X1 = W - u, notch front-right.
Writes layout.json: each part's STEP, turn (k x 90 deg) and offset, the clamp spots and the facing zones.
"""
import argparse
import json
import math
import os
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy.signal import correlate

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'wing_alu5'))
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'wing_rack'))
import alu5_lib as A                                # noqa: E402  the reviewed 5 mm parts reader and operations
import rack_geom as RG                              # noqa: E402  the reviewed rack plates
from alu5_lib import BP                             # noqa: E402

PX = 0.25                          # nesting grid
STEP_MM = 0.5                      # positions tried
EDGE_OUT = 2.0                     # every cutter edge this far inside the plate's outer edges
EDGE_NOTCH = 2.5                   # and this far from the notch's two cut edges (they may be rough saw cuts)
PAD = 2 * A.R1 + A.STOCK + A.CHANNEL + 0.05        # outline to the far edge of its 4.4 channel: 4.575 (alu5, the rack 4.525)
KEEP = A.STOCK                     # a neighbour's channel stops this short of a part's wall: its own finishing stock
WEB = 1.5                          # waste between two channels: none (one shared channel) or at least this
CUSP = 1.5                         # a thin tip of waste may reach this far from the thick waste, no further (a cusp)
CLAMP_LEN, CLAMP_DEP, CLAMP_CLEAR = 10.0, 6.0, 2.0  # clamp toe: 10 along the edge x 6 in; every cutter edge 2.0 off
CLAMP_SPREAD = 25.0                # clamp spots at least this far apart, centre to centre
FACE_MARGIN = 0.5                  # facing runs this far past a part's channel
FACE_PLUNGE_CLEAR = 3.0          # facing plunges with the bit's edge this far past the open face: the plate's size is
                                 # Kai's round figure, not measured (alu5's 0.85 is for a measured edge). README, "Facing"
FACE_RUN = 2 * A.R1 + FACE_PLUNGE_CLEAR + 0.05     # facing runs this far past the open face it starts from
FACE_ROW_RUN = 2 * A.R1 + A.FACE_IN_CLEAR + 0.05   # rows that also run off a side edge run this far past it
PRIORITY = [('cap', 'R'), ('cap', 'L'), ('rack', 'R'), ('rack', 'L'), ('leaf', 'R'), ('leaf', 'L'),
            ('clamp', 'R'), ('clamp', 'L')]
PRIORITY_MAX = (2, 2, 2, 2)
CLASS = {'cap': 0, 'rack': 1, 'leaf': 2, 'clamp': 3}
FACED_TOP = {'leaf': 3.6, 'clamp': 3.0}


def rot(k, p):
    x, y = p
    return [(x, y), (-y, x), (-x, -y), (y, -x)][k % 4]


# ---------------------------------------------------------------- the parts, outlines and cut zones -------------
def part_polys(kind, side):
    """(outline points, extra cut rectangles, info) in the part's own frame (the STEP's for alu5 parts; rack_geom's
    frame for the racks, teeth facing -X, the left plate turned 180 deg as the reviewed rack program lays it)."""
    if kind == 'rack':
        p = RG.Plate(side)
        P = RG.dense(p.prims, 0.1)
        B = RG.dense(p.bridge, 0.1)
        ext = A.R1 + 0.3                                  # rack_nc.EXT: the tip channel runs this far past the tips
        rect = (p.x_tip - PAD, p.tip_y[0] - ext - A.R1, p.x_tip, p.tip_y[1] + ext + A.R1)
        return B, [rect], dict(src=p.src, outline=P)
    q = A.load(kind, side)
    P = A.sample(BP.wire_prims(q['outline']), 0.1)
    return P, [], dict(src=q['src'], outline=P)


class Shape:
    """One part in one turn, on the nesting grid: core (the part) and cut (everything its cutters sweep) masks."""

    def __init__(self, kind, side, k):
        self.kind, self.side, self.k = kind, side, k
        self.name = '%s %s' % ('right' if side == 'R' else 'left', kind)
        P, rects, info = part_polys(kind, side)
        self.src = info['src']
        Q = np.array([rot(k, p) for p in P])
        Qo = np.array([rot(k, p) for p in info['outline']])
        R = []
        for x0, y0, x1, y1 in rects:
            c = np.array([rot(k, p) for p in ((x0, y0), (x1, y1))])
            R.append((c[:, 0].min(), c[:, 1].min(), c[:, 0].max(), c[:, 1].max()))
        lo = np.minimum(Q.min(0), np.min([r[:2] for r in R], 0) if R else Q.min(0)) - PAD - 1.0
        hi = np.maximum(Q.max(0), np.max([r[2:] for r in R], 0) if R else Q.max(0)) + PAD + 1.0
        self.x0, self.y0 = math.floor(lo[0] / PX) * PX, math.floor(lo[1] / PX) * PX
        nx, ny = int(math.ceil((hi[0] - self.x0) / PX)) + 1, int(math.ceil((hi[1] - self.y0) / PX)) + 1
        X, Y = np.meshgrid(self.x0 + np.arange(nx) * PX, self.y0 + np.arange(ny) * PX, indexing='ij')
        core_b = A.inside([Qo], np.c_[X.ravel(), Y.ravel()]).reshape(X.shape)       # the true outline (teeth)
        core = A.inside([Q], np.c_[X.ravel(), Y.ravel()]).reshape(X.shape) | core_b  # bridged for the rack
        d = ndi.distance_transform_edt(~core, sampling=PX)
        cut = (d <= PAD + PX) & ~core               # + one grid cell: the raster reads up to a cell short
        for x0, y0, x1, y1 in R:
            cut |= (X >= x0 - PX) & (X <= x1 + PX) & (Y >= y0 - PX) & (Y <= y1 + PX)
        cut &= ~core
        self.core, self.cut = core, cut
        self.cutd = ndi.binary_dilation(cut | core, iterations=int(math.ceil(KEEP / PX))) & ~core   # cut + KEEP
        self.poly = Qo
        self.bbox = (Q[:, 0].min(), Q[:, 1].min(), Q[:, 0].max(), Q[:, 1].max())

    def at(self, di, dj):
        """Offset (u, y) of the part's own origin for a placement of the local grid's (0, 0) at global (di, dj)."""
        return di * PX - self.x0, dj * PX - self.y0


# ---------------------------------------------------------------- the plate --------------------------------------
class Plate:
    def __init__(self, W, L, T, NX, NY, reserve=()):
        self.W, self.L, self.T, self.NX, self.NY = W, L, T, NX, NY
        self.reserve = list(reserve)
        self.nx, self.ny = int(round(W / PX)) + 1, int(round(L / PX)) + 1
        X, Y = np.meshgrid(np.arange(self.nx) * PX, np.arange(self.ny) * PX, indexing='ij')
        self.X, self.Y = X, Y
        self.metal = ~((X < NX) & (Y < NY))
        self.allowed = (X >= EDGE_OUT) & (X <= W - EDGE_OUT) & (Y >= EDGE_OUT) & (Y <= L - EDGE_OUT) & \
            ~((X < NX + EDGE_NOTCH) & (Y < NY + EDGE_NOTCH))
        self.held = np.zeros(X.shape, bool)            # clamp toes kept free from the start, CLAMP_CLEAR round them
        for u0, y0, u1, y1 in self.reserve:
            self.held |= (X >= u0 - CLAMP_CLEAR) & (X <= u1 + CLAMP_CLEAR) & (Y >= y0 - CLAMP_CLEAR) & (Y <= y1 + CLAMP_CLEAR)
        self.allowed &= ~self.held
        self.near_edge = ndi.binary_dilation(~self.metal, iterations=int(round(WEB / PX)) + 1) | \
            (X < WEB) | (X > W - WEB) | (Y < WEB) | (Y > L - WEB)

    def outline(self):
        """The L, counter-clockwise from the notch's inner corner, in this frame."""
        W, L, NX, NY = self.W, self.L, self.NX, self.NY
        return [(NX, 0), (W, 0), (W, L), (0, L), (0, NY), (NX, NY)]

    def edges(self):
        """The outer edges a clamp can reach: (name, a, b, inward normal)."""
        W, L, NX, NY = self.W, self.L, self.NX, self.NY
        return [('front', (NX, 0), (W, 0), (0, 1)), ('right long face', (W, 0), (W, L), (-1, 0)),
                ('back', (W, L), (0, L), (0, -1)), ('foot left', (0, L), (0, NY), (1, 0)),
                ('notch top edge', (0, NY), (NX, NY), (0, 1)), ('notch side edge', (NX, NY), (NX, 0), (1, 0))]


def corr_zero(big, small):
    """Placements (di, dj) of small's (0, 0) where small and big share no cell, for every offset where small lies
    inside big: a boolean map of shape big - small + 1."""
    if small.shape[0] > big.shape[0] or small.shape[1] > big.shape[1]:
        return np.zeros((0, 0), bool)
    c = correlate(big.astype(np.float32), small.astype(np.float32), mode='valid', method='fft')
    return c < 0.5


class Nester:
    """The shapes, and where each can go given the parts already down (FFT correlation, transforms cached)."""

    def __init__(self, plate, kinds=PRIORITY, turns=(0, 1, 2, 3)):
        from scipy import fft as F
        self.F = F
        self.plate = plate
        self.shapes = {}
        mx = [0, 0]
        for kind, side in kinds:
            for k in turns:
                s = Shape(kind, side, k)
                s.free = corr_zero(~plate.allowed, s.cut | s.core)
                self.shapes[(kind, side, k)] = s
                mx = [max(mx[0], s.core.shape[0]), max(mx[1], s.core.shape[1])]
        self.N = (F.next_fast_len(plate.nx + mx[0]), F.next_fast_len(plate.ny + mx[1]))
        self._sf, self._st = {}, {}

    def _shape_f(self, key):
        if key not in self._sf:
            s = self.shapes[key]
            self._sf[key] = (self.F.rfft2(s.core[::-1, ::-1].astype(np.float32), self.N),
                             self.F.rfft2(s.cutd[::-1, ::-1].astype(np.float32), self.N))
        return self._sf[key]

    def _state_f(self, placed):
        sig = tuple(sorted(placed))
        if sig not in self._st:
            if len(self._st) > 4000:
                self._st.clear()
            cores = np.zeros((self.plate.nx, self.plate.ny), np.float32)
            cuts = np.zeros_like(cores)
            for kk, di, dj in placed:
                t = self.shapes[kk]
                sl = (slice(di, di + t.core.shape[0]), slice(dj, dj + t.core.shape[1]))
                cores[sl] = np.maximum(cores[sl], t.core)
                cuts[sl] = np.maximum(cuts[sl], t.cutd | t.core)
            self._st[sig] = (self.F.rfft2(cores, self.N), self.F.rfft2(cuts, self.N))
        return self._st[sig]

    def feasible(self, key, placed):
        """Where shape key can go with the placed parts [(key, di, dj)] already down: its core clear of their cuts
        (+ KEEP) and cores, its cuts (+ KEEP) clear of their cores."""
        s = self.shapes[key]
        ok = s.free.copy()
        if not ok.size or not placed:
            return ok
        fc, fd = self._shape_f(key)
        Fc, Fk = self._state_f(placed)
        a, b = s.core.shape
        nx, ny = ok.shape
        c = self.F.irfft2(Fk * fc + Fc * fd, self.N)[a - 1:a - 1 + nx, b - 1:b - 1 + ny]
        return ok & (c < 0.5)


# ---------------------------------------------------------------- whole-layout checks ----------------------------
def compose(nest, placed):
    P = nest.plate
    cores = np.zeros((P.nx, P.ny), bool)
    cuts = np.zeros_like(cores)
    owner = np.full(cores.shape, -1, int)
    for n, (kk, di, dj) in enumerate(placed):
        t = nest.shapes[kk]
        sl = (slice(di, di + t.core.shape[0]), slice(dj, dj + t.core.shape[1]))
        cores[sl] |= t.core
        cuts[sl] |= t.cut
        owner[sl] = np.where(t.core, n, owner[sl])
    return cores, cuts, owner


def notch_bands(P):
    """Summed-area tables of the metal within EDGE_NOTCH of the notch: along its side edge, along its top edge, and
    round its inner corner."""
    if getattr(P, '_bands', None) is None:
        dN = np.hypot(np.clip(P.X - P.NX, 0, None), np.clip(P.Y - P.NY, 0, None))
        band = P.metal & (dN < EDGE_NOTCH - 1e-9)
        parts = dict(side=band & (P.Y < P.NY), top=band & (P.X < P.NX), corner=band & (P.X >= P.NX) & (P.Y >= P.NY))
        P._bands = {}
        for k, m in parts.items():
            S = np.zeros((P.nx + 1, P.ny + 1))
            S[1:, 1:] = m.cumsum(0).cumsum(1)
            P._bands[k] = S
    return P._bands


def facing_zones(nest, placed, cores=None, cuts=None, only=None):
    """A facing rectangle per faced part (leaves to 3.6, clamps to 3.0) over the part and its channel (+ FACE_MARGIN),
    run out through the nearest side face whose edge is straight over the zone's width, so every row starts in air
    and takes one step. 'left'/'right': rows along Y, stepping in X; 'front'/'back': rows along X, stepping in Y. It
    may cross channels, waste and a part faced as deep or deeper later; never a part that stays thicker (KEEP clear).
    Where the zone comes within 3.0 of a plate edge across the rows, it runs off that edge as well, so no thin strip of
    full-height metal is left there. Returns ([zone dict ...], problems). A zone's rect is what the cutter's edge
    sweeps."""
    P = nest.plate
    zones, bad = [], []
    for n, (kk, di, dj) in enumerate(placed):
        kind = kk[0]
        if kind not in FACED_TOP or (only is not None and n != only):
            continue
        t = nest.shapes[kk]
        ii, jj = np.where(t.core | t.cut)
        ii, jj = ii + di, jj + dj
        c = (ii.min() * PX - FACE_MARGIN, jj.min() * PX - FACE_MARGIN, ii.max() * PX + FACE_MARGIN, jj.max() * PX + FACE_MARGIN)
        thick = np.zeros((P.nx, P.ny), bool)
        for kk2, di2, dj2 in placed:
            if kk2[0] in FACED_TOP and FACED_TOP[kk2[0]] <= FACED_TOP[kind]:
                continue
            t2 = nest.shapes[kk2]
            thick[di2:di2 + t2.core.shape[0], dj2:dj2 + t2.core.shape[1]] |= t2.core
        thick = ndi.binary_dilation(thick, iterations=int(math.ceil(KEEP / PX)) + 1) | P.held
        S = np.zeros((P.nx + 1, P.ny + 1))
        S[1:, 1:] = thick.cumsum(0).cumsum(1)

        def hits(u0, y0, u1, y1, S=S):
            i0, i1 = max(int(math.ceil(u0 / PX)), 0), min(int(math.floor(u1 / PX)), P.nx - 1)
            j0, j1 = max(int(math.ceil(y0 / PX)), 0), min(int(math.floor(y1 / PX)), P.ny - 1)
            if i0 > i1 or j0 > j1:
                return False
            return S[i1 + 1, j1 + 1] - S[i0, j1 + 1] - S[i1 + 1, j0] + S[i0, j0] > 0
        SN = notch_bands(P)
        best = None
        for side in ('left', 'right', 'front', 'back'):
            along_y = side in ('left', 'right')
            a0, a1 = (c[1], c[3]) if along_y else (c[0], c[2])          # across the rows' stepping: the rows' extent
            # the open face: a straight plate edge over the rows' extent
            if side == 'left':
                edge = P.NX if a1 <= P.NY else (0.0 if a0 >= P.NY else None)
            elif side == 'right':
                edge = P.W
            elif side == 'front':
                edge = 0.0 if a0 >= P.NX else (P.NY if a1 <= P.NX else None)
            else:
                edge = P.L
            if edge is None:
                continue
            thru_a = None
            if along_y:                                  # run off the front/back too if within 3 of them
                fb = 0.0 if c[0] >= P.NX else (P.NY if c[2] <= P.NX else None)
                if fb is not None and a0 < fb + 3.0:
                    a0, thru_a = fb - FACE_ROW_RUN, fb
                if a1 > P.L - 3.0:
                    a1 = P.L + FACE_ROW_RUN
            else:                                        # run off the left/right too if within 3 of them
                lb = P.NX if c[3] <= P.NY else (0.0 if c[1] >= P.NY else None)
                if lb is not None and a0 < lb + 3.0:
                    a0, thru_a = lb - FACE_ROW_RUN, lb
                if a1 > P.W - 3.0:
                    a1 = P.W + FACE_ROW_RUN
            if side in ('left', 'front'):
                r0, r1 = edge - FACE_RUN, (c[2] if side == 'left' else c[3])
            else:
                r0, r1 = (c[0] if side == 'right' else c[1]), edge + FACE_RUN
            rect = (r0, a0, r1, a1) if along_y else (a0, r0, a1, r1)
            if hits(*rect):
                continue
            # the notch's cut edges: kept EDGE_NOTCH clear, except the one edge the facing runs out through
            thru_side = (side == 'left' and edge == P.NX) or (not along_y and thru_a == P.NX)
            thru_top = (side == 'front' and edge == P.NY) or (along_y and thru_a == P.NY)
            if hits(*rect, S=SN['corner']) or (hits(*rect, S=SN['side']) and not thru_side) or \
                    (hits(*rect, S=SN['top']) and not thru_top):
                continue
            # the open face must be air just past it over the whole extent (the plunge and the first row)
            span = r1 - r0
            if best is None or span < best['span']:
                best = dict(part=n, name=t.name, kind=kind, side=side, edge=edge, rect=[float(v) for v in rect],
                            span=float(span), top=FACED_TOP[kind])
        if best is None:
            bad.append('%s facing: no side face to run out through without crossing a thicker part or coming within %.1f of the notch' % (t.name, EDGE_NOTCH))
        else:
            zones.append(best)
    return zones, bad


def clamp_spots(nest, keep_out):
    """Clamp toes (CLAMP_LEN along an outer edge x CLAMP_DEP in) on waste at least CLAMP_CLEAR from every cutter edge
    and every part; the best spread set of three or more. keep_out: cells cut, faced or part."""
    P = nest.plate
    d = ndi.distance_transform_edt(~keep_out, sampling=PX)
    cands = []
    for name, a, b, nrm in P.edges():
        a, b, nrm = np.array(a, float), np.array(b, float), np.array(nrm, float)
        L = np.linalg.norm(b - a)
        t = (b - a) / L
        for s in np.arange(CLAMP_LEN / 2, L - CLAMP_LEN / 2 + 1e-9, 1.0):
            c = a + t * s
            corners = [c + t * CLAMP_LEN / 2 * e + nrm * CLAMP_DEP * f for e in (-1, 1) for f in (0, 1)]
            cc = np.array(corners)
            m = (P.X >= cc[:, 0].min()) & (P.X <= cc[:, 0].max()) & (P.Y >= cc[:, 1].min()) & (P.Y <= cc[:, 1].max())
            if not m.any() or not P.metal[m].all():
                continue
            clr = float(d[m].min())
            if clr >= CLAMP_CLEAR:
                cands.append(dict(edge=name, centre=[float(c[0] + nrm[0] * CLAMP_DEP / 2), float(c[1] + nrm[1] * CLAMP_DEP / 2)],
                                  rect=[float(cc[:, 0].min()), float(cc[:, 1].min()), float(cc[:, 0].max()), float(cc[:, 1].max())],
                                  clearance=round(clr, 2)))
    # greedy farthest-point choice, then keep adding while spread holds; a set must surround the plate's centroid
    if not cands:
        return []
    cx, cy = float(P.X[P.metal].mean()), float(P.Y[P.metal].mean())

    def around(pts):
        if len(pts) < 3:
            return False
        ang = sorted(math.atan2(q[1] - cy, q[0] - cx) for q in pts)
        gaps = [b - a for a, b in zip(ang, ang[1:])] + [ang[0] + 2 * math.pi - ang[-1]]
        return max(gaps) < math.pi - 1e-9
    # every triple: spread and surrounding the centroid; the best has the widest least spacing; then add any spot
    # that keeps CLAMP_SPREAD from the chosen
    C = np.array([c['centre'] for c in cands])
    keep = [0]
    for i in range(1, len(cands)):                      # thin the candidates to one every 3 mm
        if np.min(np.hypot(*(C[keep] - C[i]).T)) >= 3.0:
            keep.append(i)
    C2 = C[keep]
    n = len(keep)
    best = None
    D = np.hypot(C2[:, None, 0] - C2[None, :, 0], C2[:, None, 1] - C2[None, :, 1])
    for i in range(n):
        for j in range(i + 1, n):
            if D[i, j] < CLAMP_SPREAD:
                continue
            ks = np.where((D[i] >= CLAMP_SPREAD) & (D[j] >= CLAMP_SPREAD) & (np.arange(n) > j))[0]
            for k in ks:
                if around([C2[i], C2[j], C2[k]]):
                    sc = min(D[i, j], D[i, k], D[j, k])
                    if best is None or sc > best[0]:
                        best = (sc, [i, j, k])
    if best is None:
        return []
    pick = list(best[1])
    for q in range(n):
        if q not in pick and np.min(D[q, pick]) >= CLAMP_SPREAD:
            pick.append(q)
    best = ((True,), [keep[q] for q in pick])
    return [cands[i] for i in best[1]] if best[0][0] else []


def judge(nest, placed):
    """Every rule the search can't see one part at a time: thin waste, loose waste, facing run-outs, clamps."""
    P = nest.plate
    cores, cuts, owner = compose(nest, placed)
    bad = []
    zones, zb = facing_zones(nest, placed, cores, cuts)
    bad += zb
    faced = np.zeros_like(cores)
    for z in zones:
        u0, y0, u1, y1 = z['rect']
        faced |= (P.X >= u0) & (P.X <= u1) & (P.Y >= y0) & (P.Y <= y1)
    waste = P.metal & ~cores & ~cuts
    # thin waste: what an opening with a 1.5 disc removes; allowed only as cusp tips, CUSP at most from thick waste
    r = int(round(WEB / 2 / PX))
    disc = A.disc(WEB / 2, PX)
    opened = ndi.binary_opening(np.pad(waste, r + 2, constant_values=False), structure=disc)[r + 2:-r - 2, r + 2:-r - 2]
    # the plate's own outer edges are not slivers: judge thin waste only away from them
    near_edge = ndi.binary_dilation(~P.metal, iterations=int(round(WEB / PX)) + 1) | \
        (P.X < WEB) | (P.X > P.W - WEB) | (P.Y < WEB) | (P.Y > P.L - WEB)
    thin = waste & ~opened & ~near_edge
    reach = float(ndi.distance_transform_edt(~opened, sampling=PX)[thin].max()) if thin.any() else 0.0
    if reach > CUSP:
        bad.append('thin waste reaches %.2f from the thick (a sliver)' % reach)
    lab, n = ndi.label(waste)
    sizes = ndi.sum(waste, lab, range(1, n + 1)) * PX * PX if n else []
    if n > 1:
        bad.append('%d separate pieces of waste (%s mm2): all but one would come loose'
                   % (n, ', '.join('%.0f' % s for s in sorted(sizes, reverse=True))))
    spots = clamp_spots(nest, cores | cuts | faced)
    if len(spots) < 3:
        bad.append('no three clamp spots that surround the plate\'s middle')
    return dict(bad=bad, zones=zones, clamps=spots, thin_reach=round(reach, 2), thin_cells=int(thin.sum()),
                waste_pieces=int(n), waste_mm2=round(float(waste.sum()) * PX * PX, 0))


# ---------------------------------------------------------------- the search -------------------------------------
def candidates(ok, s, per=10):
    """A few placements of a shape: the extreme feasible positions in sixteen directions (two each), at STEP_MM."""
    if not ok.size or not ok.any():
        return []
    st = int(round(STEP_MM / PX))
    sub = np.zeros_like(ok)
    sub[::st, ::st] = ok[::st, ::st]
    ii, jj = np.where(sub)
    if not len(ii):
        return []
    out = []
    for a, b in DIRS:
        key = a * ii + b * jj
        for n in np.argsort(key, kind='stable')[:1]:
            q = (int(ii[n]), int(jj[n]))
            if q not in out:
                out.append(q)
    return out


DIRS = ((0, 1), (1, 0), (-1, 0), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1), (2, 1), (1, 2), (-2, 1), (-1, 2),
        (2, -1), (1, -2), (-2, -1), (-1, -2))


def score(placed, nest=None):
    cnt = [0, 0, 0, 0]
    for kk, di, dj in placed:
        cnt[CLASS[kk[0]]] += 1
    return tuple(cnt)


def waste_ok(nest, lay):
    """The last part of lay leaves no sliver round it (thin waste no further than CUSP from thick waste, judged in a
    window round it) and no island of waste anywhere."""
    P = nest.plate
    kk, di, dj = lay[-1]
    s = nest.shapes[kk]
    m = int(round(15.0 / PX))
    i0, i1 = max(di - m, 0), min(di + s.core.shape[0] + m, P.nx)
    j0, j1 = max(dj - m, 0), min(dj + s.core.shape[1] + m, P.ny)
    occ = np.zeros((P.nx, P.ny), bool)
    for kk2, a, b in lay:
        t = nest.shapes[kk2]
        occ[a:a + t.core.shape[0], b:b + t.core.shape[1]] |= t.core | t.cut
    waste = P.metal & ~occ
    w = waste[i0:i1, j0:j1]
    r = int(round(WEB / 2 / PX))
    opened = ndi.binary_opening(np.pad(w, r + 2, constant_values=False), structure=A.disc(WEB / 2, PX))[r + 2:-r - 2, r + 2:-r - 2]
    ne = P.near_edge[i0:i1, j0:j1]
    thin = w & ~opened & ~ne
    thin[:m // 2, :] = thin[-m // 2:, :] = False
    thin[:, :m // 2] = thin[:, -m // 2:] = False
    if thin.any() and ndi.distance_transform_edt(~opened, sampling=PX)[thin].max() > CUSP:
        return False
    lab, n = ndi.label(waste)
    return n <= 1


def faced_ok(nest, lay):
    """The last part of lay, if it is faced, has a facing run-out past every part that stays thicker."""
    if lay[-1][0][0] not in FACED_TOP:
        return True
    zones, bad = facing_zones(nest, lay, None, None, only=len(lay) - 1)
    return not bad


def options(nest, lay, kind, side):
    out = []
    for k in (0, 1, 2, 3):
        key = (kind, side, k)
        if key not in nest.shapes:
            continue
        ok = nest.feasible(key, lay)
        for di, dj in candidates(ok, nest.shapes[key]):
            l2 = lay + [(key, di, dj)]
            if faced_ok(nest, l2) and waste_ok(nest, l2):
                out.append(l2)
    return out


def greedy(nest, lay, rest, dirn):
    """Complete a layout: each part still to come, in priority order, at its extreme feasible place in direction dirn
    (over all turns), if it has one."""
    a, b = dirn
    for kind, side in rest:
        best = None
        for k in (0, 1, 2, 3):
            key = (kind, side, k)
            ok = nest.feasible(key, lay)
            if not ok.size or not ok.any():
                continue
            st = int(round(STEP_MM / PX))
            ii, jj = np.where(ok[::st, ::st])
            ii, jj = ii * st, jj * st
            order = np.argsort(a * ii + b * jj, kind='stable')
            for n in order[:40]:
                l2 = lay + [(key, int(ii[n]), int(jj[n]))]
                if faced_ok(nest, l2) and waste_ok(nest, l2):
                    v = a * ii[n] + b * jj[n]
                    if best is None or v < best[0]:
                        best = (v, l2)
                    break
        if best is not None:
            lay = best[1]
    return lay


ROLL = ((0, 1), (1, 0), (-1, 0), (1, 2))
WORKERS = 9
_NEST, _REST = None, None


def _roll(l2):
    """Greedy completions of one layout in each ROLL direction (run in a worker): (best counts, the completions)."""
    comps = [greedy(_NEST, l2, _REST, d) for d in ROLL]
    return max(score(c) for c in comps), comps


def search(nest, beam=40, log=print):
    """Beam search with greedy rollouts (a pilot method). Parts in priority order; each is either skipped or goes down
    at one of its candidate placements (any turn; a faced part only where its facing can run out). Every new layout
    is completed greedily in several directions; it is ranked by the best completion's counts per class (caps first),
    then its own. The best `beam` go on. Every completion is kept: the finished layouts are judged in full."""
    layouts = [[]]
    done = {}

    def keep(l):
        sig = tuple(sorted(l))
        done[sig] = l
    for pi, (kind, side) in enumerate(PRIORITY):
        rest = PRIORITY[pi + 1:]
        nxt = {}
        for lay in layouts:
            for l2 in [lay] + options(nest, lay, kind, side):
                nxt[tuple(sorted(l2))] = l2
        global _NEST, _REST
        _NEST, _REST = nest, rest
        import multiprocessing as mp
        items = list(nxt.values())
        with mp.get_context('fork').Pool(WORKERS) as pool:
            res = pool.map(_roll, items, chunksize=max(1, len(items) // (4 * WORKERS)))
        ranked = []
        for l2, (best, comps) in zip(items, res):
            for c in comps:
                keep(c)
            ranked.append(((best, score(l2)), l2))
        ranked.sort(key=lambda r: r[0], reverse=True)
        layouts = [r[1] for r in ranked[:beam]]
        log('after %s %s: %d layouts tried, best completion %s' % (kind, side, len(nxt), ranked[0][0][0]))
    for l in layouts:
        keep(l)
    return list(done.values())


def describe(nest, placed):
    out = []
    for kk, di, dj in placed:
        s = nest.shapes[kk]
        u, y = s.at(di, dj)
        out.append(dict(kind=kk[0], side=kk[1], name=s.name, turn_deg=90 * kk[2], offset=[round(u, 3), round(y, 3)],
                        src=s.src, grid=[di, dj]))
    return out


def best_layout(plate, beam=40, log=print):
    """Search, then judge the finished layouts best first; where the best fail, try them without their lowest-priority
    parts. Returns (nest, passing [(counts, layout, judgement)] best first)."""
    nest = Nester(plate)
    lays = search(nest, beam, log)
    lays.sort(key=lambda l: score(l), reverse=True)
    good, seen = [], set()
    top = score(lays[0])
    for lay in lays:
        if good and score(lay) < good[0][0]:
            break
        j = judge(nest, lay)
        if not j['bad']:
            good.append((score(lay), lay, j))
        if len(good) >= 12:
            break
    if not good:
        for lay in lays[:40]:
            for drop in range(len(lay) - 1, -1, -1):
                l2 = lay[:drop] + lay[drop + 1:]
                sig = tuple(sorted(l2))
                if sig in seen:
                    continue
                seen.add(sig)
                j = judge(nest, l2)
                if not j['bad']:
                    good.append((score(l2), l2, j))
        good.sort(key=lambda r: r[0], reverse=True)
    good.sort(key=lambda r: (r[0], len(r[2]['clamps']), -r[2]['thin_reach']), reverse=True)
    log('best counts found %s; passing %s' % (top, good[0][0] if good else None))
    return nest, good


def recheck(path, moves):
    """Re-judge a written layout by every rule, after moving parts by whole grid steps (moves: [(name, du, dy)]).
    Each part must be feasible against the plate and every other part, exactly as the search places it; then the
    whole-layout judge. Used for the 2026-12-11 review's nudge (README, "The layout")."""
    lay = json.load(open(path))
    pl = lay['plate']
    plate = Plate(pl['W'], pl['L'], pl['T'], pl['notch'][0], pl['notch'][1], [tuple(r) for r in lay['kept_free_for_a_clamp']])
    nest = Nester(plate, kinds=sorted({(q['kind'], q['side']) for q in lay['parts']}))
    placed = []
    for q in lay['parts']:
        di, dj = q['grid']
        for name, du, dy in moves:
            if name == q['name']:
                di, dj = di + int(round(du / PX)), dj + int(round(dy / PX))
        placed.append(((q['kind'], q['side'], q['turn_deg'] // 90), di, dj))
    bad = []
    for n, (kk, di, dj) in enumerate(placed):
        ok = nest.feasible(kk, placed[:n] + placed[n + 1:])
        if not (0 <= di < ok.shape[0] and 0 <= dj < ok.shape[1] and ok[di, dj]):
            bad.append('%s: not feasible where it is (an edge margin, the notch or a neighbour)' % nest.shapes[kk].name)
    j = judge(nest, placed)
    j['bad'] = bad + j['bad']
    return lay, nest, placed, j


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--recheck', action='store_true', help='judge layout.json again (with --move) instead of searching')
    ap.add_argument('--move', nargs=3, action='append', default=[], metavar=('PART', 'DU', 'DY'),
                    help='with --recheck: move a part, e.g. --move "right clamp" 0 0.5')
    ap.add_argument('--plate', nargs=3, type=float, default=[100, 100, 5.0], metavar=('W', 'L', 'T'))
    ap.add_argument('--notch', nargs=2, type=float, default=[32, 76], metavar=('NX', 'NY'))
    ap.add_argument('--beam', type=int, default=12)
    a = ap.parse_args()
    if a.recheck:
        mv = [(m[0], float(m[1]), float(m[2])) for m in a.move]
        lay, nest, placed, j = recheck(os.path.join(HERE, 'layout.json'), mv)
        print(json.dumps(dict(problems=j['bad'], clamps=j['clamps'], zones=j['zones'], thin_reach=j['thin_reach'],
                              waste_pieces=j['waste_pieces']), indent=None))
        if j['bad']:
            raise SystemExit('the layout fails; layout.json not changed')
        if mv:
            lay['parts'] = describe(nest, placed)
            lay['judge'] = j
            lay['moved_after_search'] = [dict(part=m[0], du=m[1], dy=m[2], why='the 2026-12-11 review: the clamp facing '
                                              'came 2.0 from the notch top edge; the search now keeps it 2.5') for m in mv]
            json.dump(lay, open(os.path.join(HERE, 'layout.json'), 'w'), indent=1)
            print('layout.json written')
        return
    W, L, T = a.plate
    NX, NY = a.notch
    tries = [()]                                       # nothing kept free, then one clamp toe kept free at the front
    for u in np.linspace(NX + 5 + EDGE_OUT, W - 5 - EDGE_OUT, 4):
        tries.append(((float(u) - CLAMP_LEN / 2, 0.0, float(u) + CLAMP_LEN / 2, CLAMP_DEP),))
    for y in (12.0, 30.0):
        tries.append(((W - CLAMP_DEP, y - CLAMP_LEN / 2, W, y + CLAMP_LEN / 2),))
    best = None
    for res in tries:
        plate = Plate(W, L, T, NX, NY, res)
        nest, good = best_layout(plate, a.beam)
        if good:
            sc = good[0][0]
            print('kept free %s: %s' % (res, sc))
            if best is None or sc > best[0]:
                best = (sc, plate, nest, good, res)
        if best and best[0] >= tuple(PRIORITY_MAX):
            break
    if best is None:
        raise SystemExit('no layout passed')
    _, plate, nest, good, res = best
    sc, lay, j = good[0]
    out = dict(plate=dict(W=plate.W, L=plate.L, T=plate.T, notch=[plate.NX, plate.NY]), kept_free_for_a_clamp=res,
               counts=dict(zip(('caps', 'racks', 'leaves', 'clamps'), sc)), parts=describe(nest, lay), judge=j,
               runners_up=[dict(counts=r[0], parts=[(p['name'], p['turn_deg'], p['offset']) for p in describe(nest, r[1])])
                           for r in good[1:6]])
    json.dump(out, open(os.path.join(HERE, 'layout.json'), 'w'), indent=1)
    print(json.dumps(dict(counts=out['counts'], parts=[(p['name'], p['turn_deg'], p['offset']) for p in out['parts']],
                          problems=j['bad'], clamps=len(j['clamps'])), indent=None))


if __name__ == '__main__':
    main()
