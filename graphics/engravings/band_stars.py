"""Star chart engraving for the headband's wooden band covers, without a
border, as depth maps only (nothing here talks to CAD). Run:

    ~/.local/share/crown-cad/bin/python -I graphics/engravings/band_stars.py

Writes, next to this file, band_stars_<cover>.png, _mask.png and .json for the
keystone and plate1, plate2 and plate1_short, R and L, and
band_stars_preview.png. README.md, "Band covers: stars", has the design, the
rules and the checks; the numbers below are pointers to it. The version with
the beaded frame is superseded/band_stars_with_frame.py.
"""
import importlib.util
import json
import math
import os
import struct
import sys
import time

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)              # python -I leaves this folder off the path
import contours as C                  # noqa: E402
import depthmaps as DM                # noqa: E402  (cutter numbers, glyph helpers, shading)

_sp = importlib.util.spec_from_file_location("headband", os.path.join(HERE, "..", "headband", "headband.py"))
HB = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(HB)
STL_DIR = os.path.join(HERE, "..", "headband", "stl")

# ------------------------------------------------------------------ the face (README, "Band covers: stars", "The face and the canvas")
PX = DM.PX                            # 0.05 mm a pixel, as every map here
BLACK = DM.MAX_DEPTH_WOOD             # 1.0 mm is black, as the plate maps
W_FACE = HB.BAND_T + HB.WOOD_T        # the outer face, out from the skin line
BOT = HB._cover_tb()[1]
KERF_BOT = BOT + HB.WOOD_KERF_LIP
KERF_TOP = KERF_BOT + HB.WOOD_KERF_W
FACE_TOL = 0.00034                    # a triangle whose three corners are this close to W_FACE is face
FACE_GAP = 0.00005                    # the checks: the face's own corners lie this close to one another

# ------------------------------------------------------------------ the rules (README, "Band covers: stars")
ROLL_CLEAR = 0.8                      # cut to where a roll starts, and to a sharp end edge
CSK_CLEAR = 1.0                       # cut to a countersink's rim
CSK_CLEAR_PROUD = 1.5                 # ... where the leaning bolt's head stands proud
PROUD = {"plate1": (48.0, 62.0), "plate1_short": (48.0, 62.0)}
KERF_CLEAR = 1.0                      # cut above the kerf's top
LAND_MIN = 0.30                       # wood between cuts, at the surface: the rule
LAND_DRAWN = 0.35                     # ... and what the maps are drawn to: one pixel over it
TIP_REACH = 0.125                     # a corner's tip may be narrower than LAND_MIN for this long (scales with the width)
ISLAND_FILL = 1.5                     # mm2: an enclosed island with a longer thin tip, smaller than this, is cut out whole
FLOOR_TOL = 0.02                      # a thin land is cut to the floors beside it to this
MAX_D = 0.60
SKIN_MIN = 1.2                        # wood left under any cut, to the first inward-facing surface
SLACK = 0.05
EPS = 0.002                           # deeper than this counts as cut
LEVELS = (EPS, 0.10, 0.24)            # lands are found and measured at these depths too, widened by the walls' slope
DEPTH_TOL = 0.01                      # an element must reach its depth in the map to this

T2 = DM.T2                            # the only cutter: 30 deg V, 0.3 flat (README, "Band covers: stars", "Why one cutter")
TAN = math.tan(DM.V_HALF)
TIP_R = DM.V_TIP / 2.0


def hw(d):
    """Half the T2's groove width at the surface, at depth d."""
    return T2.width_at(d) / 2.0


# ------------------------------------------------------------------ depths (T2)
FIG_D = 0.35                          # a constellation's chords
RING_D = 0.25                         # rings: cups' open points, pentacles' two rings
SOLID_D, SOLID_R = 0.45, 0.20         # pentacles' solid points: a pocket
SPIKE_D = 0.35                        # swords' spikes start this deep and run out
CHORD_D = 0.20                        # the fine chords between constellations
STAR_D = (0.20, 0.40, 0.60)           # small stars by magnitude: plunges
STAR4_D = 0.45                        # the brightest small stars: a V-carved four-point star

# ------------------------------------------------------------------ machine time (README, "Band covers: stars", "Cut time")
FEED = 600.0                          # mm/min along a stroke: T2's 1000 less for short strokes on a curve
PLUNGE = 300.0                        # mm/min down
RAPID = 1200.0                        # mm/min, the Z1's ceiling
CLEAR = 1.0                           # retract over the surface between strokes
SETTLE = 0.3                          # s a stroke, for acceleration at its ends


# =================================================================== geometry
A_, B_ = HB.HEAD_A, HB.HEAD_B


def _E(t):
    return np.stack([A_ * np.sin(t), B_ * np.cos(t)], -1)


def _T(t):
    v = np.stack([A_ * np.cos(t), -B_ * np.sin(t)], -1)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def _N(t):
    v = np.stack([B_ * np.sin(t), A_ * np.cos(t)], -1)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def theta_w(P):
    """For plan points P (n x 2): the theta (rad) of the skin-line foot along
    the normal, and how far out along it the point is (headband._radial_w,
    vectorised)."""
    t0 = np.arctan2(P[:, 0] / A_, P[:, 1] / B_)
    a, b = t0 - 0.3, t0 + 0.3
    g = lambda t: ((P - _E(t)) * _T(t)).sum(-1)
    ga = g(a)
    for _ in range(56):
        m = (a + b) / 2
        gm = g(m)
        same = (ga > 0) == (gm > 0)
        a, ga, b = np.where(same, m, a), np.where(same, gm, ga), np.where(same, b, m)
    t = (a + b) / 2
    return t, ((P - _E(t)) * _N(t)).sum(-1)


_TT = np.radians(np.linspace(-130.0, 130.0, 520001))
_PP = _E(_TT) + W_FACE * _N(_TT)
_SS = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(_PP, axis=0), axis=1))])
_SS -= np.interp(0.0, _TT, _SS)


def s_of(t):
    """Arc length along the outer face (w = W_FACE) from the forehead centre."""
    return np.interp(t, _TT, _SS)


def theta_of(s):
    return np.interp(s, _SS, _TT)


def load_stl(name):
    b = open(os.path.join(STL_DIR, name + ".stl"), "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return a["v"].astype(np.float64)


def raster_min(tri, val, H, W):
    """Min z-buffer of triangles given in pixel coordinates (col, row), with a
    value at each corner interpolated across; np.inf where none lands."""
    img = np.full((H, W), np.inf)
    for k in range(len(tri)):
        p = tri[k]
        c0, c1 = max(int(math.floor(p[:, 0].min())), 0), min(int(math.ceil(p[:, 0].max())), W - 1)
        r0, r1 = max(int(math.floor(p[:, 1].min())), 0), min(int(math.ceil(p[:, 1].max())), H - 1)
        if c1 < c0 or r1 < r0:
            continue
        Cc, Rr = np.meshgrid(np.arange(c0, c1 + 1), np.arange(r0, r1 + 1))
        (xa, ya), (xb, yb), (xc, yc) = p
        det = (yb - yc) * (xa - xc) + (xc - xb) * (ya - yc)
        if abs(det) < 1e-12:
            continue
        l1 = ((yb - yc) * (Cc - xc) + (xc - xb) * (Rr - yc)) / det
        l2 = ((yc - ya) * (Cc - xc) + (xa - xc) * (Rr - yc)) / det
        l3 = 1 - l1 - l2
        ins = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
        if ins.any():
            v = l1 * val[k, 0] + l2 * val[k, 1] + l3 * val[k, 2]
            sub = img[r0:r1 + 1, c0:c1 + 1]
            sub[ins] = np.minimum(sub[ins], v[ins])
    return img


def dense(segs, step=0.005):
    """Points every step along segments ((x0, y0), (x1, y1)), ends included."""
    out = []
    for a, b in segs:
        n = max(1, int(math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step)))
        t = np.linspace(0.0, 1.0, n + 1)[:, None]
        out.append(np.asarray(a, float)[None] * (1 - t) + np.asarray(b, float)[None] * t)
    return np.vstack(out) if out else np.zeros((0, 2))


def edge_dist(segs, pts):
    """Distance (mm) from each point to the nearest of the segments; inf if none."""
    if not len(segs):
        return np.full(len(pts), np.inf)
    return cKDTree(dense(segs)).query(pts)[0]


def face_band(dfc):
    """The face's own corners read from the STL with no tolerance given: the
    tight cluster of corner depths (under W_FACE) that most corners share,
    each within FACE_GAP of the next. Returns (shallowest, deepest, the next
    corner depth past it: the first row of a roll) (README, "Band covers: stars", "The face and the canvas")."""
    v = dfc.ravel()
    v = v[np.abs(v) < 0.002]
    d = np.unique(np.round(v, 7))
    j = int(np.argmin(np.abs(d - np.median(v))))
    lo = hi = j
    while lo > 0 and d[lo] - d[lo - 1] < FACE_GAP:
        lo -= 1
    while hi + 1 < len(d) and d[hi + 1] - d[hi] < FACE_GAP:
        hi += 1
    return float(d[lo]), float(d[hi]), float(d[hi + 1]) if hi + 1 < len(d) else 0.002


class Face:
    """One cover's outer side, unrolled and seen from outside the head.

    x (mm) runs along the outer face's own arc (w = W_FACE), from the end
    furthest round the head on the left, so the forehead end is on the right
    for an _R cover. y (mm) is band z less z0. Pixel (row, col) has its
    centre at x = (col + 0.5) PX, y = h - (row + 0.5) PX, as depthmaps.Canvas.
    The face is the STL's own flat triangles, so its edge is where the rolls
    really start (README, "Band covers: stars", "The face and the canvas").
    """

    def __init__(self, cover, stl, bolt_thetas, symmetric=False):
        self.cover, self.stl = cover, stl
        V = load_stl(stl)
        th, w = theta_w(V.reshape(-1, 3)[:, :2])
        th, w = th.reshape(-1, 3), w.reshape(-1, 3)
        s = s_of(th)
        z = V[:, :, 2]
        nrm = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-30
        tm = th.mean(1)
        rn, tn = _N(tm), _T(tm)
        radial = nrm[:, 0] * rn[:, 0] + nrm[:, 1] * rn[:, 1]
        tang = nrm[:, 0] * tn[:, 0] + nrm[:, 1] * tn[:, 1]
        self.s_ref = float(s.max()) + 0.5
        self.z0 = float(z.min()) - 0.5
        self.w = float(self.s_ref - s.min()) + 0.5
        self.h = float(z.max()) + 0.5 - self.z0
        self.W, self.H = int(round(self.w / PX)), int(round(self.h / PX))
        self.w, self.h = self.W * PX, self.H * PX
        dfc = W_FACE - w                          # each corner's depth under the face
        xs, ys = self.s_ref - s, z - self.z0      # each corner in map mm
        tri = np.stack([xs / PX - 0.5, (self.h - ys) / PX - 0.5], -1)
        out = radial > 0.05                       # the side seen from outside
        inn = radial < -0.01                      # facing the head at all: the back, the groove's roof, steep pocket ends
        self.band = face_band(dfc)                # the face's own corners, from the STL alone (the checks)
        self.symmetric = symmetric
        self.deficit = raster_min(tri[out], dfc[out], self.H, self.W)
        self.silhouette = np.isfinite(self.deficit)
        on = out & (np.abs(dfc) < FACE_TOL).all(1)
        self.face = np.isfinite(raster_min(tri[on], np.zeros((int(on.sum()), 3)), self.H, self.W))
        h_in = -raster_min(tri[inn], -w[inn], self.H, self.W)        # the first inward-facing surface under each pixel
        self.skin = np.where(self.face & np.isfinite(h_in), W_FACE - h_in, np.inf)
        # kept for the checks, which read the STL again their own way
        self.tri_xy = np.stack([xs, ys], -1)
        self.tri_def, self.tri_z = dfc, z
        self.tri_radial, self.tri_tang = radial, tang
        X, Y = self.mesh()
        lab, n = ndi.label(~self.face)
        edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        self.holes = []                           # (theta deg, mask, centre x, y, radius)
        for k in range(1, n + 1):
            if k in edge:
                continue
            m = lab == k
            if m.sum() * PX * PX < 1.0:
                raise ValueError("%s: a %.3f mm2 gap in the face that is not a countersink" % (cover, m.sum() * PX * PX))
            cx, cy = float(X[m].mean()), float(Y[m].mean())
            rad = float(np.hypot(X[m] - cx, Y[m] - cy).max()) + PX
            tb = min(bolt_thetas, key=lambda t: abs(abs(math.degrees(theta_of(self.s_ref - cx))) - abs(t)))
            self.holes.append((tb, m, cx, cy, rad))
        if len(self.holes) != len(bolt_thetas):
            raise ValueError("%s: %d countersinks found, %d bolts" % (cover, len(self.holes), len(bolt_thetas)))
        self.holes.sort(key=lambda h: h[2])
        self.edges = self.face_edges(on, V, xs, ys, z, radial, tang)
        P = np.column_stack([X.ravel(), Y.ravel()])
        fm = self.face.ravel()

        def field(segs):
            d = np.full(P.shape[0], np.inf)
            d[fm] = edge_dist(segs, P[fm])
            return d.reshape(self.H, self.W) - PX / 2
        self.d_roll = np.minimum(field(self.edges["roll"]), field(self.edges["end"]))   # to a roll or a sharp end
        self.d_csk, self.csk_need = [], []
        base = cover[:-2] if cover.endswith(("_R", "_L")) else cover
        for i, (tb, _m, _x, _y, _r) in enumerate(self.holes):
            self.d_csk.append(field(self.edges["rim%d" % i]))
            proud = any(abs(abs(tb) - p) < 0.5 for p in PROUD.get(base, ()))
            self.csk_need.append(CSK_CLEAR_PROUD if proud else CSK_CLEAR)
        self.y_kerf = KERF_TOP - self.z0
        ok = self.face & (self.d_roll >= ROLL_CLEAR) & (Y - PX / 2 >= self.y_kerf + KERF_CLEAR)
        for d, need in zip(self.d_csk, self.csk_need):
            ok &= d >= need
        if symmetric:                             # the keystone: only what is canvas both sides
            ok &= ok[:, ::-1]
        self.canvas = ok
        dc, self.edge_rc = ndi.distance_transform_edt(ok, return_indices=True)
        self.d_canvas = dc * PX - PX / 2          # inside the canvas, to its edge; edge_rc: the nearest pixel off it
        allow = np.minimum(np.where(np.isfinite(self.skin), self.skin - SKIN_MIN, MAX_D), MAX_D)
        allow = ndi.grey_erosion(allow, size=(3, 3), mode="nearest")    # a pixel's neighbours' skin too
        if symmetric:
            allow = np.minimum(allow, allow[:, ::-1])
        self.allow = allow                        # deepest a cut may go here (README, "Band covers: stars", "Skin")
        self.patches = {}                         # element -> its cut on a window of this map

    def face_edges(self, on, V, xs, ys, z, radial, tang):
        """The face's outline as segments in map mm, sorted by what lies past
        each: 'roll', 'end' (a sharp end edge, the anchor end of plate2 and
        plate1_short), 'rim<i>' (countersink i) or 'kerf'."""
        key = np.round(V.reshape(-1, 3), 4)
        _u, vid = np.unique(key, axis=0, return_inverse=True)
        vid = vid.reshape(-1, 3)
        owners = {}
        for k in range(len(vid)):
            for a, b in ((0, 1), (1, 2), (2, 0)):
                owners.setdefault((min(vid[k, a], vid[k, b]), max(vid[k, a], vid[k, b])), []).append((k, a, b))
        out = {"roll": [], "end": [], "kerf": []}
        for i in range(len(self.holes)):
            out["rim%d" % i] = []
        for e, ks in owners.items():
            mine = [t for t in ks if on[t[0]]]
            if len(mine) != 1:
                continue
            k, a, b = mine[0]
            seg = ((xs[k, a], ys[k, a]), (xs[k, b], ys[k, b]))
            mx, my = (seg[0][0] + seg[1][0]) / 2, (seg[0][1] + seg[1][1]) / 2
            other = [t[0] for t in ks if not on[t[0]]]
            hole = [i for i, h in enumerate(self.holes) if math.hypot(mx - h[2], my - h[3]) < h[4] + 0.5]
            if hole:
                out["rim%d" % hole[0]].append(seg)
            elif max(z[k, a], z[k, b]) <= KERF_TOP + 0.01:
                out["kerf"].append(seg)
            elif other and radial[other[0]] > 0.05:
                out["roll"].append(seg)
            elif other and abs(tang[other[0]]) > 0.7:
                out["end"].append(seg)
            else:
                out["kerf"].append(seg)
        return out

    def mesh(self):
        X = (np.arange(self.W) + 0.5) * PX
        Y = self.h - (np.arange(self.H) + 0.5) * PX
        return np.meshgrid(X, Y)

    def theta_at(self, x):
        return math.degrees(float(theta_of(self.s_ref - x)))

    def pix(self, x, y):
        """The pixel (row, col) whose square holds the point (x, y)."""
        return (min(max(int((self.h - y) / PX), 0), self.H - 1), min(max(int(x / PX), 0), self.W - 1))


# =================================================================== the cutter
_R_FP = TIP_R + MAX_D * TAN + PX               # the deepest cut's footprint radius, mm
_K = int(math.ceil(_R_FP / PX))
_KY, _KX = np.mgrid[-_K:_K + 1, -_K:_K + 1] * PX
_KR = np.hypot(_KX, _KY)
_FOOT = _KR <= _R_FP
_STRUCT = np.where(_FOOT, -T2.prof(_KR), 0.0)


def t2_open(f):
    """The T2's opening of a depth field: the deepest it can go at each pixel
    centre without cutting past f, then everything it cuts from there. Always
    a union of T2 cuts and never deeper than f; used only to ADD depth, in
    the land rule (README, "Band covers: stars", "Lands")."""
    t = ndi.grey_erosion(f, footprint=_FOOT, structure=_STRUCT, mode="nearest")
    return np.maximum(ndi.grey_dilation(t, footprint=_FOOT, structure=_STRUCT, mode="nearest"), 0.0)


def disc(d_mm):
    r = d_mm / 2.0 / PX
    k = int(math.ceil(r))
    y, x = np.mgrid[-k:k + 1, -k:k + 1]
    return np.hypot(x, y) <= r + 1e-9


def narrower_than(m, d_mm):
    """The pixels of mask m that no disc of diameter d_mm inside m covers: a
    Euclidean opening on pixel centres, each pixel's edge half a pixel from
    its centre; everything off the array counts as set (README, "Band covers: stars", "Checks")."""
    k = int(math.ceil(d_mm / PX)) + 2
    p = np.pad(m, k, constant_values=True)
    r = d_mm / 2.0
    core = ndi.distance_transform_edt(p) * PX - PX / 2 >= r - 1e-9
    covered = ndi.distance_transform_edt(~core) * PX <= r + PX / 2 + 1e-9
    return (p & ~covered)[k:-k, k:-k]


# =================================================================== elements
def poly_len(pts):
    p = np.asarray(pts, float)
    return float(np.hypot(*np.diff(p, axis=0).T).sum()) if len(p) > 1 else 0.0


def seg_dist(X, Y, pts, closed=False):
    """Distance from the points (X, Y) to the polyline pts (a point if one)."""
    P = np.asarray(pts, float)
    if len(P) == 1:
        return np.hypot(X - P[0, 0], Y - P[0, 1])
    if closed:
        P = np.vstack([P, P[:1]])
    D = np.full(np.shape(X), np.inf)
    for (ax, ay), (bx, by) in zip(P[:-1], P[1:]):
        dx, dy = bx - ax, by - ay
        ll = dx * dx + dy * dy
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / ll, 0, 1) if ll > 1e-18 else 0.0
        np.minimum(D, np.hypot(X - ax - t * dx, Y - ay - t * dy), out=D)
    return D


def signed_room(pts, poly):
    """For points (n x 2): distance to the polygon's outline, + inside, - outside."""
    d = seg_dist(pts[:, 0], pts[:, 1], poly, closed=True)
    return np.where(C.inside(pts, np.asarray(poly, float)), d, -d)


V_RING = 720                                    # tool positions sampled round each pixel, V-carves


def el_patch(face, e):
    """One element's cut on a window of face's map, exactly the union of T2
    cuts along it sampled at the pixel centres: (r0, c0, depths mm). A V-carve
    is every T2 position inside its polygon whose cut stays inside it, capped
    at its depth (README, "Band covers: stars", "Rendering")."""
    key = (e["kind"], round(e["d"], 6), tuple(e["pts"]))
    if key in face.patches:
        return face.patches[key]
    d = e["d"]
    P = np.asarray(e["pts"], float)
    reach = hw(d) + 2 * PX
    c0 = max(int(math.floor((P[:, 0].min() - reach) / PX)), 0)
    c1 = min(int(math.ceil((P[:, 0].max() + reach) / PX)) + 1, face.W)
    r0 = max(int(math.floor((face.h - P[:, 1].max() - reach) / PX)), 0)
    r1 = min(int(math.ceil((face.h - P[:, 1].min() + reach) / PX)) + 1, face.H)
    X, Y = np.meshgrid((np.arange(c0, c1) + 0.5) * PX, face.h - (np.arange(r0, r1) + 0.5) * PX)
    if e["kind"] == "vcarve":
        out = np.zeros(X.shape)
        pts = np.column_stack([X.ravel(), Y.ravel()])
        ins = C.inside(pts, P)
        if ins.any():
            q = pts[ins]
            a = 2 * math.pi * np.arange(V_RING) / V_RING
            ring = (q[:, None, :] + TIP_R * np.stack([np.cos(a), np.sin(a)], -1)[None]).reshape(-1, 2)
            M = signed_room(ring, P).reshape(len(q), V_RING).max(1)
            core = np.asarray(e["core"], float)
            near = np.hypot(q[:, 0] - core[0], q[:, 1] - core[1]) <= TIP_R
            M = np.where(near, np.maximum(M, e["room"]), M)
            out.ravel()[np.flatnonzero(ins)] = np.clip(np.minimum(d, (M - TIP_R) / TAN), 0.0, d)
    else:
        r = seg_dist(X, Y, P, closed=e["kind"] == "pocket")
        if e["kind"] == "pocket":
            r[C.inside(np.column_stack([X.ravel(), Y.ravel()]), P).reshape(X.shape)] = 0.0
        out = np.clip(d - T2.prof(r), 0.0, d)
    face.patches[key] = (r0, c0, out)
    return face.patches[key]


def render(face, els):
    """The depth field (mm, image rows) the elements cut, before the land rule."""
    f = np.zeros((face.H, face.W))
    for e in els:
        r0, c0, p = el_patch(face, e)
        sub = f[r0:r0 + p.shape[0], c0:c0 + p.shape[1]]
        np.maximum(sub, p, out=sub)
    return f


def allow_under(face, e):
    """The least allowed depth (face.allow) under an element's cut, one pixel round."""
    r0, c0, p = el_patch(face, e)
    m = ndi.binary_dilation(p > EPS, structure=np.ones((3, 3)))
    if not m.any():
        return MAX_D
    return float(face.allow[r0:r0 + p.shape[0], c0:c0 + p.shape[1]][m].min())


class Plan:
    """What is cut on one cover, in canvas mm. Every element is a T2 move:
    line   a polyline at one depth;
    pocket a polygon the tool's centre covers at one depth (a flat floor);
    plunge one plunge;
    vcarve a polygon carved to its own width, no deeper than d (core: where
           it is widest, room: its inscribed radius, reach: how deep it gets).
    tag says what it is for (waypoint, figure, mark, asterism, chord, star).
    Anything whose cut would leave under SKIN_MIN of wood is made shallower
    as it is added (README, "Band covers: stars", "Skin")."""

    def __init__(self, face):
        self.face = face
        self.els = []

    def add(self, kind, tag, **kw):
        e = dict(kind=kind, tag=tag, **kw)
        if kind == "vcarve":
            e["room"] = float(signed_room(np.asarray([e["core"]], float), e["pts"])[0])
            e["reach"] = min(e["d"], max(e["room"] - TIP_R, 0.0) / TAN)
        a = allow_under(self.face, e)
        if e["d"] > a + 1e-9:
            e["capped_from"] = e["d"]
            e["d"] = math.floor(a * 100.0 + 1e-6) / 100.0
            if kind == "vcarve":
                e["reach"] = min(e["d"], e["reach"])
        self.els.append(e)
        return e

    def line(self, pts, d, tag):
        return self.add("line", tag, pts=[tuple(map(float, p)) for p in pts], d=d)

    def pocket(self, poly, d, tag):
        return self.add("pocket", tag, pts=[tuple(map(float, p)) for p in poly], d=d)

    def plunge(self, c, d, tag):
        return self.add("plunge", tag, pts=[tuple(map(float, c))], d=d)

    def vcarve(self, poly, d, tag, core):
        return self.add("vcarve", tag, pts=[tuple(map(float, p)) for p in poly], d=d, core=tuple(map(float, core)))


def allow_disc(face, x, y, r):
    """The least allowed depth over the pixels within r of (x, y)."""
    c0, c1 = max(int((x - r) / PX) - 1, 0), min(int((x + r) / PX) + 2, face.W)
    r0, r1 = max(int((face.h - y - r) / PX) - 1, 0), min(int((face.h - y + r) / PX) + 2, face.H)
    X, Y = np.meshgrid((np.arange(c0, c1) + 0.5) * PX, face.h - (np.arange(r0, r1) + 0.5) * PX)
    m = np.hypot(X - x, Y - y) <= r
    return float(face.allow[r0:r1, c0:c1][m].min()) if m.any() else MAX_D


def round_star(plan, x, y, d, r, tag, mirror_x=None):
    """A round star: a plunge (r = 0) or a pocket of radius r, d deep. Where
    the skin will not take d, the deepest of STAR_D that it will take, as a
    pocket as wide at the surface (README, "Band covers: stars", "Skin").
    With mirror_x, its mirror too, both the same. Returns (d, r) as cut, or None."""
    rr = r + hw(d)
    a = allow_disc(plan.face, x, y, rr + PX)
    if mirror_x is not None:
        a = min(a, allow_disc(plan.face, 2 * mirror_x - x, y, rr + PX))
    if d > a + 1e-9:
        ok = [s for s in STAR_D if s <= a + 1e-9]
        if not ok:
            return None
        d = ok[-1]
        r = rr - hw(d)
    for sx in ([x] if mirror_x is None else [x, 2 * mirror_x - x]):
        if r <= 1e-9:
            plan.plunge((sx, y), d, tag)
        else:
            plan.pocket(DM.circ(sx, y, r, 12)[:-1], d, tag)
    return d, r


# =================================================================== the figures
STEP = {r["rank"]: r["step"] for r in json.load(open(os.path.join(HERE, "..", "..", "crown", "cards", "deck.json")))["ranks"]
        if "step" in r and r["rank"] <= 10}     # the deck's own steps, as graphics/cards/cards.py reads them
RING_C = 0.55                                  # cups: open point, ring centre radius
PENT_GAP = SOLID_R + hw(SOLID_D) + LAND_DRAWN + hw(RING_D) + SLACK   # pentacles: inner ring to outer ring


def loops(n, k):
    """graphics/cards/cards.py loops(): the closed strokes that visit every point."""
    g = math.gcd(n, k)
    out = []
    for s0 in range(g):
        seq, i = [], s0
        for _ in range(n // g):
            seq.append(i)
            i = (i + k) % n
        seq.append(s0)
        out.append(seq)
    return out


def pts_on(n, R, cx, cy):
    """n points round a circle, the first at the top (graphics/cards/cards.py points())."""
    return [(cx + R * math.sin(2 * math.pi * i / n), cy + R * math.cos(2 * math.pi * i / n)) for i in range(n)]


def spike_len(R):
    return min(1.5, max(0.9, 0.3 * R))


def ray_len(R):
    return min(1.3, max(0.9, 0.3 * R))


RAY_DOT_D = STAR_D[1]


def extent(suit, R):
    """How far past the points' circle a figure's cuts reach."""
    if suit == "cups":
        return RING_C + hw(RING_D)
    if suit == "pentacles":
        return PENT_GAP + hw(RING_D)
    if suit == "swords":
        return spike_len(R) + 0.02
    gap = hw(RING_D) + LAND_DRAWN + hw(RAY_DOT_D) + SLACK
    return ray_len(R) + gap + hw(RAY_DOT_D)


def incentre(tri):
    (ax, ay), (bx, by), (cx, cy) = tri
    a, b, c = math.hypot(bx - cx, by - cy), math.hypot(ax - cx, ay - cy), math.hypot(ax - bx, ay - by)
    return ((a * ax + b * bx + c * cx) / (a + b + c), (a * ay + b * by + c * cy) / (a + b + c))


def figure(plan, suit, n, R, cx, cy):
    """One constellation by the deck's rule (graphics/cards/STYLE.md): n points, joined by
    stepping round k at a time; the suit says how the points are drawn."""
    P = pts_on(n, R, cx, cy)
    k = STEP[n]
    for seq in loops(n, k):
        for a, b in zip(seq[:-1], seq[1:]):
            p, q = P[a], P[b]
            if suit == "cups":                   # chords bow inward, points open
                mx, my = (p[0] + q[0]) / 2 - cx, (p[1] + q[1]) / 2 - cy
                c = (cx + mx * 0.55, cy + my * 0.55)
                cur = DM.bez(p, c, q, 40)
                d0 = np.hypot(*(np.asarray(cur) - p).T)
                d1 = np.hypot(*(np.asarray(cur) - q).T)
                cur = [pt for pt, u, v in zip(cur, d0, d1) if u >= RING_C + 0.03 and v >= RING_C + 0.03]
                plan.line(cur, FIG_D, "figure")
            else:
                plan.line([p, q], FIG_D, "figure")
    for (x, y) in P:
        ux, uy = (x - cx) / R, (y - cy) / R
        if suit == "cups":
            plan.line(DM.circ(x, y, RING_C, 32), RING_D, "mark")
        elif suit == "pentacles":
            plan.pocket(DM.circ(x, y, SOLID_R, 16)[:-1], SOLID_D, "mark")
        elif suit == "swords":
            L, b = spike_len(R), 0.45
            tri = [(x - uy * b, y + ux * b), (x + ux * L, y + uy * L), (x + uy * b, y - ux * b)]
            plan.vcarve(tri, SPIKE_D, "mark", incentre(tri))
        else:
            L = ray_len(R)
            plan.line([(x, y), (x + ux * L, y + uy * L)], RING_D, "mark")
            g = L + hw(RING_D) + LAND_DRAWN + hw(RAY_DOT_D) + SLACK
            plan.plunge((x + ux * g, y + uy * g), RAY_DOT_D, "mark")
    if suit == "pentacles":
        plan.line(DM.circ(cx, cy, R, 96), RING_D, "mark")
        plan.line(DM.circ(cx, cy, R + PENT_GAP, 96), RING_D, "mark")
    anchors = []                                 # where a chord between figures aims: each point's outermost star
    for (x, y) in P:
        ux, uy = (x - cx) / R, (y - cy) / R
        o = {"swords": spike_len(R), "wands": ray_len(R) + hw(RING_D) + LAND_DRAWN + hw(RAY_DOT_D) + SLACK}.get(suit, 0.0)
        anchors.append((x + ux * o, y + uy * o))
    return P, anchors


def star4(plan, cx, cy, R, d, tag, rin=0.30):
    return plan.vcarve(DM.star4(cx, cy, R, rin), d, tag, (cx, cy))


MARK_R = {"cups": RING_C + hw(RING_D), "pentacles": SOLID_R + hw(SOLID_D), "swords": 0.45, "wands": hw(FIG_D)}


def min_R(suit, n):
    """The smallest points' radius at which a figure stays a drawing: its
    neighbouring marks LAND_DRAWN apart and more, and a stepped star (k > 1)
    big enough that its crossings do not close up (README, "Band covers: stars", "Constellations")."""
    r = (2 * MARK_R[suit] + LAND_DRAWN + 0.3) / (2 * math.sin(math.pi / n))
    return max(r, 0.35 * n if STEP[n] > 1 else 0.0, 1.2)


# =================================================================== layout
GAP_FIG = 0.9                                  # a figure's cuts to anything else's, at the surface
FIG_EDGE = 0.5                                 # ... and to the canvas's edge (README, "Band covers: stars", "Layout")
GAP_CHORD = LAND_DRAWN + 0.15                  # where a chord stops short of a mark: wood between, at the surface
GAP_STAR = 0.55                                # a small star's cut to anything else's
STAR_SPACING = 1.5                             # small stars at least this far apart, centre to centre
CHORD_MIN = 0.9                                # a chord shorter than this is left out
CHORD_END = 3.2                                # ... and one that stops further than this from its point
AST_STEP = (3.6, 3.3, 3.0, 2.7)                # an asterism's stars apart, tried in turn
AST_LEAN = 30.0                                # degrees its column leans off upright, top toward the forehead
WP_RMAX = 1.7                                  # a waypoint star's largest radius


def footprint(face, els):
    return render(face, els) > EPS


def free_dist(face, occupied, gap, edge=0.0):
    """Distance (mm) from each canvas pixel to the nearest place a cut may not
    reach: off the canvas (or within edge of its edge), or within gap of
    something already cut."""
    d_occ = ndi.distance_transform_edt(~occupied) * PX
    free = face.canvas & (d_occ >= gap) & (face.d_canvas >= edge - 1e-9)
    return ndi.distance_transform_edt(free) * PX - PX / 2


def best_centre(face, dfree, window, rmax, xc=None):
    """The centre in window (x0, x1, y0, y1) with the most room, up to rmax;
    near the window's middle on a tie. With xc, the room is the least of the
    point's and its mirror's about x = xc."""
    X, Y = face.mesh()
    x0, x1, y0, y1 = window
    m = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
    room = dfree.copy()
    if xc is not None:
        mir = np.round((2 * xc - X) / PX - 0.5).astype(int)
        ok = (mir >= 0) & (mir < face.W)
        rm = np.full_like(room, -1.0)
        rows = np.repeat(np.arange(face.H)[:, None], face.W, 1)
        rm[ok] = dfree[rows[ok], mir[ok]]
        room = np.minimum(room, rm)
    score = np.minimum(room, rmax) - 0.02 * np.hypot(X - (x0 + x1) / 2, Y - (y0 + y1) / 2)
    score = np.where(m, score, -1e9)
    j, i = np.unravel_index(int(np.argmax(score)), score.shape)
    return float(X[j, i]), float(Y[j, i]), float(min(room[j, i], rmax))


def lowest_centre(face, dfree, cx, cy, hx, rmax):
    """Over a bolt: the lowest centre within hx of x = cx, above the bolt's
    centre, whose room is as much as the column offers, up to rmax."""
    X, Y = face.mesh()
    m = (np.abs(X - cx) <= hx + 1e-9) & (Y >= cy)
    if not m.any():
        return cx, cy, 0.0
    target = min(rmax, float(dfree[m].max()))
    cand = m & (dfree >= target - 1e-9)
    rows, cols = np.nonzero(cand)
    k = int(np.lexsort((np.abs(X[rows, cols] - cx), Y[rows, cols]))[0])
    return float(X[rows[k], cols[k]]), float(Y[rows[k], cols[k]]), target


def solve_R(suit, room, rmax):
    """The largest points' radius whose figure fits in a disc of radius room."""
    R = rmax
    while R > 0.8 and R + extent(suit, R) > room:
        R -= 0.02
    return R


# =================================================================== the covers
# Per cover: the constellations (suit, points, search window in canvas mm,
# largest radius); the bolts that get a four-point star over them (wp<i> is
# over the i-th countersink, counted from the left); the chain of chords
# through figures (f<k>) and those stars; asterisms; the small stars' seed.
# Windows are for the _R cover; _L is its mirror. The keystone is drawn on its
# left half and mirrored about its own centre line. README, "Band covers: stars", "Layout".
SPECS = {
    "keystone": dict(mirror=True, chain=["wp0", "f0", "f1"],
                     figs=[("pentacles", 5, (17.0, 23.0, 9.0, 16.0), 4.2), ("cups", 3, (6.5, 12.5, 6.0, 18.0), 2.4)],
                     waypoints=[0], seed=101),
    "plate1": dict(chain=["f1", "wp0", "f0", "wp1", "f2"],
                   figs=[("wands", 7, (29.0, 37.0, 10.0, 19.0), 4.2), ("swords", 4, (6.0, 15.0, 6.0, 18.0), 3.2),
                         ("cups", 6, (50.0, 58.0, 6.0, 18.0), 3.0)],
                   waypoints=[0, 1], seed=202),
    "plate2": dict(chain=["f1", "wp0", "f0"],
                   figs=[("swords", 5, (23.0, 33.0, 6.0, 18.0), 3.6), ("pentacles", 3, (1.5, 9.0, 6.0, 16.0), 2.6)],
                   waypoints=[0], seed=303),
    "plate1_short": dict(chain=["a0_2", "wp0", "f0", "wp1", "f1"],
                         figs=[("wands", 7, (20.0, 28.5, 10.0, 19.0), 4.2), ("cups", 6, (41.0, 49.0, 6.0, 18.0), 3.0)],
                         asterisms=[(1.5, 7.5, 5.5, 18.0)],
                         waypoints=[0, 1], seed=404),
}


class Rng:
    """xorshift32, as graphics/cards/cards.py Rng: the same eight lines, so a seed gives
    the same sky here as on the panel's cards."""

    def __init__(self, seed):
        self.s = (seed * 2654435761 + 1) & 0xFFFFFFFF or 1

    def next(self):
        s = self.s
        s ^= (s << 13) & 0xFFFFFFFF
        s ^= s >> 17
        s ^= (s << 5) & 0xFFFFFFFF
        self.s = s
        return s

    def unit(self):
        return (self.next() >> 8) / 16777216.0

    def between(self, a, b):
        return a + (b - a) * self.unit()


def chord_between(face, d_occ, p, q, gap):
    """The part of the segment p-q that stays gap clear of every cut, if it is
    one unbroken run of at least CHORD_MIN that starts and ends within
    CHORD_END of p and q: (start, end) or None."""
    n = max(8, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 0.02))
    t = np.linspace(0, 1, n + 1)
    xs, ys = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    cols = np.clip((xs / PX - 0.5).round().astype(int), 0, face.W - 1)
    rows = np.clip(((face.h - ys) / PX - 0.5).round().astype(int), 0, face.H - 1)
    ok = (d_occ[rows, cols] >= gap) & (face.d_canvas[rows, cols] >= hw(CHORD_D) + SLACK)
    if not ok.any():
        return None
    idx = np.flatnonzero(ok)
    runs = np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1)
    inner = [r for r in runs if r[0] > 0 and r[-1] < n]
    if len(inner) != 1:
        return None
    a, b = inner[0][0] + 1, inner[0][-1] - 1        # one sample inside, for the pixel
    if b <= a:
        return None
    s, e = (xs[a], ys[a]), (xs[b], ys[b])
    if (math.hypot(e[0] - s[0], e[1] - s[1]) < CHORD_MIN or math.hypot(s[0] - p[0], s[1] - p[1]) > CHORD_END or
            math.hypot(e[0] - q[0], e[1] - q[1]) > CHORD_END):
        return None
    return s, e


def mirror_els(els, xc):
    """Elements mirrored about x = xc (the keystone's own centre line)."""
    out = []
    for e in els:
        e2 = dict(e)
        e2["pts"] = [(2 * xc - x, y) for (x, y) in e["pts"]]
        if e["kind"] in ("pocket", "vcarve"):
            e2["pts"] = e2["pts"][::-1]
        if "core" in e:
            e2["core"] = (2 * xc - e["core"][0], e["core"][1])
        out.append(e2)
    return out


STAR_KINDS = (                 # small stars: (share, kind, depth, radius at the surface)
    (0.08, "star4", STAR4_D, 0.95),
    (0.14, "pocket", STAR_D[2], 0.15 + hw(STAR_D[2])),
    (0.23, "plunge", STAR_D[2], hw(STAR_D[2])),
    (0.27, "plunge", STAR_D[1], hw(STAR_D[1])),
    (0.28, "plunge", STAR_D[0], hw(STAR_D[0])),
)
STAR_DENSITY = 14.0            # mm2 of canvas a small star, aimed at
STAR_TRIES = 400               # seeded draws a star wanted, at most

# How the small stars may not line up (README, "Band covers: stars", "Small stars")
EDGE_NEAR = 1.5                # a star this close to the canvas's edge is beside it
ROW_BAND = 0.5                 # ... and no three beside edges facing one way sit within this of one offset
NORMAL_TOL = 30.0              # degrees: two stars beside the edge face the same way
RING_ZONE = 2.5                # a star this close to a countersink's clearance is round its bolt
RING_BAND = 0.5                # ... and no three round one bolt sit within this of one radius
LINE_TOL = 0.15                # no four stars this close to one straight line (placed and checked alike)
AST_AXIS_TOL = 0.4             # no small star this close to an asterism's axis or chords, out to one step past their ends


def window_count(v0, others, band):
    """The most of others that share a window band wide with v0."""
    o = np.sort(np.asarray([v for v in others if abs(v - v0) <= band + 1e-12], float))
    best = 0
    for lo in np.concatenate([[v0 - band, v0], o, o - band]):   # a best window starts or ends at a value
        if lo > v0 + 1e-12 or lo + band < v0 - 1e-12:
            continue
        best = max(best, int(((o >= lo - 1e-12) & (o <= lo + band + 1e-12)).sum()))
    return best


def line_counts(P, tol):
    """For every pair of points (n x 2): how many of the points lie within tol
    of the straight line through the pair, the pair included (n x n x n mask)."""
    P = np.asarray(P, float)
    d = P[None, :, :] - P[:, None, :]                       # d[i, j] = P[j] - P[i]
    L = np.hypot(d[..., 0], d[..., 1])
    cr = np.abs(d[:, :, None, 0] * d[:, None, :, 1] - d[:, :, None, 1] * d[:, None, :, 0])   # |(Pj-Pi) x (Pk-Pi)|
    on = cr <= tol * np.maximum(L, 1e-9)[:, :, None]
    on &= (L > 1e-9)[:, :, None]
    return on


class Sky:
    """The stars placed so far (small stars, the stars over the bolts, the
    asterisms' stars), and the rules that keep the small stars from lining
    up along an edge, round a bolt or in a straight row."""

    def __init__(self, face, bolts):
        self.face = face
        self.bolts = bolts                        # (x, y, clearance radius)
        self.pts, self.side = [], []
        self.axes = []                            # each asterism's lines: two of its stars and its step

    def edge(self, x, y):
        """Offset from the canvas's edge, and the way the edge faces (unit, mm)."""
        r, c = self.face.pix(x, y)
        er, ec = self.face.edge_rc[:, r, c]
        v = np.array([c - ec, er - r], float)
        n = np.hypot(*v)
        return float(self.face.d_canvas[r, c]), (v / n if n > 0 else np.zeros(2))

    def add(self, x, y):
        self.pts.append((x, y))
        self.side.append(self.edge(x, y))

    def breaks(self, cands, line_tol=LINE_TOL):
        """Which rule adding the points cands would break, or None."""
        pts = self.pts + list(cands)
        side = self.side + [self.edge(x, y) for x, y in cands]
        new = list(range(len(self.pts), len(pts)))
        if most_in_a_row(side) > max(2, most_in_a_row(self.side)):
            return "a row beside an edge"
        if most_in_a_ring(pts, self.bolts) > max(2, most_in_a_ring(self.pts, self.bolts)):
            return "a ring round a bolt"
        on = line_counts(pts, line_tol)
        if ((on.sum(2) >= 4) & on[:, :, new].any(2)).any():
            return "four in a line"
        if on_asterism_axis(cands, self.axes).any():
            return "on an asterism's line"
        return None


def on_asterism_axis(pts, axes):
    """For points (n x 2): whether each lies within AST_AXIS_TOL of a line
    through two of an asterism's stars (its axis, its chords; axes: the two
    stars and its step), between them or up to one step past either
    (README, "Band covers: stars", "Small stars")."""
    P = np.asarray(pts, float).reshape(-1, 2)
    out = np.zeros(len(P), bool)
    for p0, p1, step in axes:
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        L = float(np.hypot(*(p1 - p0)))
        u = (p1 - p0) / L
        q = P - p0
        t = q @ u
        off = np.abs(q[:, 0] * u[1] - q[:, 1] * u[0])
        out |= (off <= AST_AXIS_TOL) & (t >= -step) & (t <= L + step)
    return out


def most_in_a_row(side):
    """The most stars beside the canvas's edge (within EDGE_NEAR), facing one
    way (NORMAL_TOL), whose offsets from it lie within ROW_BAND: (offset, facing) each."""
    cos_tol = math.cos(math.radians(NORMAL_TOL))
    best = 0
    for i, (off, n) in enumerate(side):
        if off <= EDGE_NEAR:
            o = [side[j][0] for j in range(len(side)) if j != i and side[j][0] <= EDGE_NEAR and float(np.dot(side[j][1], n)) >= cos_tol]
            best = max(best, 1 + window_count(off, o, ROW_BAND))
    return best


def most_in_a_ring(pts, bolts):
    """The most stars round one bolt (within RING_ZONE of its clearance) whose
    radii from it lie within RING_BAND."""
    best = 0
    for bx, by, clr in bolts:
        rad = [math.hypot(x - bx, y - by) for x, y in pts]
        near = [rr for rr in rad if rr - clr <= RING_ZONE]
        for k, rr in enumerate(near):
            best = max(best, 1 + window_count(rr, near[:k] + near[k + 1:], RING_BAND))
    return best


def star_centres(els, tags=("star", "waypoint", "asterism")):
    """The centre of each star element (small stars, the bolts' stars, asterisms)."""
    out = []
    for e in els:
        if e["tag"] not in tags:
            continue
        if e["kind"] == "vcarve":
            out.append(tuple(e["core"]))
        else:
            out.append(tuple(np.asarray(e["pts"], float).mean(0)))
    return out


def arrangement(face, els, bolts, axes=()):
    """The checks on how the stars lie: the most in a row beside one edge, round
    one bolt at one radius, and within LINE_TOL of one straight line; and the
    small stars that carry on an asterism's axis or chords (axes: on_asterism_axis)."""
    sky = Sky(face, bolts)
    for x, y in star_centres(els):
        sky.add(x, y)
    pts = sky.pts
    row, ring = most_in_a_row(sky.side), most_in_a_ring(pts, bolts)
    line = int(line_counts(pts, LINE_TOL).sum(2).max()) if len(pts) > 1 else len(pts)
    small = star_centres(els, ("star",))
    on_axis = int(on_asterism_axis(small, axes).sum()) if axes and small else 0
    return {"stars": len(pts),
            "most_in_a_row_beside_one_edge": row, "row_rule": "within %.1f of the edge, offsets within %.1f" % (EDGE_NEAR, ROW_BAND),
            "most_round_one_bolt_at_one_radius": ring, "ring_rule": "within %.1f of the clearance, radii within %.1f" % (RING_ZONE, RING_BAND),
            "most_on_one_straight_line": line, "line_tol_mm": LINE_TOL,
            "small_stars_on_an_asterism_line": on_axis,
            "asterism_line_rule": "within %.1f of the line through two of its stars (its axis, its chords), out to one step past either" % AST_AXIS_TOL,
            "allowed": {"row": 2, "ring": 2, "line": 3, "on_an_asterism_line": 0}}


def bolt_rings(face, xc=None):
    """Each bolt's centre and the radius of its countersink's clearance."""
    out = []
    for i, (tb, _m, cx, cy, rad) in enumerate(face.holes):
        out.append((xc if xc is not None else cx, cy, rad - PX + face.csk_need[i]))
    return out


def design(face, spec):
    """Every element on one cover. Returns the plan and a layout record."""
    plan = Plan(face)
    lay = dict(figures=[], waypoints=[], chords=0, stars={}, bolts=[], shallower_over_thin_skin=0)
    xc = face.w / 2.0 if spec.get("mirror") else None
    bolts = []
    for (tb, _m, cx, cy, rad) in face.holes:
        if xc is not None:                       # on the centre line exactly (it is within a pixel)
            cx = xc
        bolts.append((cx, cy))
        lay["bolts"].append(dict(theta=tb, centre=[round(cx, 3), round(cy, 3)], rim_r=round(rad - PX, 3)))
    half = Plan(face)           # the keystone's left half, mirrored at the end; on a plate, everything else

    def all_els():
        return plan.els + half.els + (mirror_els(half.els, xc) if xc is not None else [])
    sky = Sky(face, bolt_rings(face, xc))

    # waypoint stars: over each bolt, as low as the room above its countersink's clearance allows
    dfree = free_dist(face, footprint(face, all_els()), GAP_STAR)
    wps = {}
    for i in spec.get("waypoints", []):
        cx, cy = bolts[i]
        hx = PX / 2 if xc is not None else 0.6   # on the keystone, on its centre line
        x, y, room = lowest_centre(face, dfree, cx, cy, hx, WP_RMAX)
        x = cx if xc is not None else x
        R = room - SLACK
        if R >= 0.8:
            e = star4(plan, x, y, R, STAR4_D, "waypoint", 0.40)
            wps["wp%d" % i] = [(x, y)]
            sky.add(x, y)
            lay["waypoints"].append(dict(centre=[round(x, 3), round(y, 3)], star="four-point star R %.2f" % R,
                                         depth=round(e["reach"], 3)))
        elif room >= 0.15 + hw(STAR_D[2]) + SLACK:
            got = round_star(plan, x, y, STAR_D[2], 0.15, "waypoint")
            if got:
                wps["wp%d" % i] = [(x, y)]
                sky.add(x, y)
                lay["waypoints"].append(dict(centre=[round(x, 3), round(y, 3)], star="bright dot", depth=got[0]))
        else:
            lay["waypoints"].append(dict(bolt_x=round(cx, 3), star="none: no room"))
    # constellations, in order, each kept GAP_FIG off everything placed and FIG_EDGE in from the canvas's edge
    figs = {}
    for k, (suit, n0, win, rmax) in enumerate(spec["figs"]):
        dfree = free_dist(face, footprint(face, all_els()), GAP_FIG, FIG_EDGE)
        x, y, room = best_centre(face, dfree, win, rmax + extent(suit, rmax), xc)
        R = solve_R(suit, room, rmax)
        n = n0
        while n > 3 and R < min_R(suit, n):     # too small for this many points: fewer
            n -= 1
        if R < min_R(suit, n):
            lay["figures"].append(dict(suit=suit, points=n0, skipped="room for R %.2f only" % R))
            continue
        first = len(half.els)
        figs["f%d" % k] = figure(half, suit, n, R, x, y)[1]
        lay["figure_elements"] = lay.get("figure_elements", []) + [(first, len(half.els), x)]
        lay["figures"].append(dict(suit=suit, points=n, step=STEP[n], R=round(R, 3), centre=[round(x, 3), round(y, 3)],
                                   reach=round(R + extent(suit, R), 3)) | ({"asked_points": n0} if n != n0 else {}))
    # asterisms: where no figure fits, three bright stars in a column, joined
    chains = [spec["chain"]]
    for k, win in enumerate(spec.get("asterisms", [])):
        dfree = free_dist(face, footprint(face, all_els()), GAP_STAR)
        r_star = 0.15 + hw(STAR_D[2])
        x0, x1, y0, y1 = win
        ca, sa = math.cos(math.radians(AST_LEAN)), math.sin(math.radians(AST_LEAN))

        def offs(step):                          # the three stars about the middle one's column, leaning
            return [(dx * ca + dy * sa, -dx * sa + dy * ca) for dx, dy in ((-0.25, -step), (0.5, 0.0), (-0.25, step))]

        def room_at(px, py):
            c = np.clip((px / PX).astype(int), 0, face.W - 1)
            r = np.clip(((face.h - py) / PX).astype(int), 0, face.H - 1)
            return dfree[r, c]
        best = None
        for step in AST_STEP:                    # the column whose tightest star has the most room
            gx, gy = np.meshgrid(np.arange(x0, x1, 0.1), np.arange(y0 + step * ca, y1 - step * ca, 0.1))
            gx, gy = gx.ravel(), gy.ravel()
            if not len(gx):
                continue
            rm = np.minimum.reduce([room_at(gx + ox, gy + oy) for ox, oy in offs(step)])
            j = int(np.argmax(rm))
            if rm[j] >= r_star + SLACK:
                best = (gx[j], gy[j], step)
                break
        if best is None:
            lay.setdefault("asterisms", []).append(dict(skipped="no room in %s" % (win,)))
            continue
        x, y, step = best
        pts = [(x + ox, y + oy) for ox, oy in offs(step)]
        names, depths = [], []
        for i, (px, py) in enumerate(pts):
            got = round_star(half, px, py, STAR_D[2], 0.15, "asterism")
            depths.append(got[0] if got else None)
            figs["a%d_%d" % (k, i)] = [(px, py)]
            names.append("a%d_%d" % (k, i))
            for sx in ([px] if xc is None else [px, 2 * xc - px]):
                sky.add(sx, py)
        for m in ([1.0] if xc is None else [1.0, -1.0]):   # its axis and chords: no small star may carry one on
            for a, b in ((0, 2), (0, 1), (1, 2)):
                ends = [((xc + m * (px - xc)) if xc is not None else px, py) for (px, py) in (pts[a], pts[b])]
                sky.axes.append((ends[0], ends[1], step))
                lay.setdefault("asterism_axes", []).append((ends[0], ends[1], step))
        chains.append(names)
        lay.setdefault("asterisms", []).append(dict(stars=[[round(px, 3), round(py, 3)] for (px, py) in pts], step=step,
                                                    depths=depths))
    # the chain: fine chords from point to point, stopping short of the marks
    d_occ = ndi.distance_transform_edt(~footprint(face, all_els())) * PX
    gap = GAP_CHORD + hw(CHORD_D)
    links = []
    for ch in chains:
        ch = [c for c in ch if c in figs or c in wps]
        while xc is None and ch and ch[0] in wps:  # a waypoint links two figures (on the keystone, a figure and its mirror)
            ch = ch[1:]
        while xc is None and ch and ch[-1] in wps:
            ch = ch[:-1]
        links += list(zip(ch[:-1], ch[1:]))
    for a, b in links:
        pa = figs[a] if a in figs else wps[a]
        pb = figs[b] if b in figs else wps[b]
        pairs = sorted(((math.hypot(p[0] - q[0], p[1] - q[1]), p, q) for p in pa for q in pb), key=lambda t: t[0])
        for (_d, p, q) in pairs[:12]:
            seg = chord_between(face, d_occ, p, q, gap)
            if seg:
                half.line(list(seg), CHORD_D, "chord")
                lay["chords"] += 1
                break
    plan.els = all_els()
    if xc is not None:
        lay["chords"] *= 2
    lay["figure_elements"] = [(half.els[a:b], x) for (a, b, x) in lay.get("figure_elements", [])]
    # small stars, seeded, in what is left, out to the canvas's edge
    d_occ = ndi.distance_transform_edt(~footprint(face, plan.els)) * PX
    rng = Rng(spec["seed"])
    placed = []
    want = int(face.canvas.sum() * PX * PX / STAR_DENSITY / (2 if xc is not None else 1))
    counts, rejected = {}, {}
    tries = 0

    def room_ok(x, y, rr):
        c, r_ = int(x / PX), int((face.h - y) / PX)
        return (0 <= c < face.W and 0 <= r_ < face.H and face.d_canvas[r_, c] >= rr + SLACK and
                d_occ[r_, c] >= rr + GAP_STAR)
    while len(placed) < want and tries < want * STAR_TRIES:
        tries += 1
        x = rng.between(0, (xc - 0.5) if xc is not None else face.w)
        y = rng.between(0, face.h)
        u, acc = rng.unit(), 0.0
        for share, kind, d, rr in STAR_KINDS:
            acc += share
            if u < acc:
                break
        if not room_ok(x, y, rr):
            continue
        if xc is not None and (x > xc - rr - GAP_STAR / 2 or not room_ok(2 * xc - x, y, rr)):
            continue
        if any(math.hypot(x - px_, y - py_) < max(STAR_SPACING, rr + pr + GAP_STAR) for (px_, py_, pr) in placed):
            continue
        cands = [(x, y)] if xc is None else [(x, y), (2 * xc - x, y)]
        why = sky.breaks(cands)                  # no rows along an edge, rings round a bolt, or four in a line
        if why:
            rejected[why] = rejected.get(why, 0) + 1
            continue
        n_each = 2 if xc is not None else 1
        if kind == "star4":
            for sx in ([x, 2 * xc - x] if xc is not None else [x]):
                e = star4(plan, sx, y, rr, d, "star")
            key = "star4 to %.2f" % e["reach"]
        else:
            got = round_star(plan, x, y, d, 0.15 if kind == "pocket" else 0.0, "star", xc)
            if got is None:
                continue
            if got[0] != d:
                lay["shallower_over_thin_skin"] += n_each
                key = "pocket %.2f R%.2f (for a %s %.2f, over thin skin)" % (got[0], got[1], kind, d)
            else:
                key = "%s %.2f" % (kind, d)
        placed.append((x, y, rr))
        for sx, sy in cands:
            sky.add(sx, sy)
        counts[key] = counts.get(key, 0) + n_each
    lay["stars"] = counts
    lay["stars_wanted"] = want * (2 if xc is not None else 1)
    lay["star_tries_refused_for_lining_up"] = rejected
    lay["capped_elements"] = sum(1 for e in plan.els if "capped_from" in e)
    return plan, lay


# =================================================================== lands (README, "Band covers: stars", "Lands")
S8 = np.ones((3, 3))
_DIRS = [(math.cos(math.pi / 16 * k), math.sin(math.pi / 16 * k)) for k in range(9)]
_DIRS += [(-dx, dy) for dx, dy in _DIRS[1:-1]]  # 16 directions over a half turn, mirror pairs exact


def floors_beside(f, rows, cols, reach=LAND_DRAWN + MAX_D * TAN + PX):
    """For the pixels (rows, cols): the depth of the cuts on both sides, the
    shallower of the deepest cut within reach one way and the other, taken
    the way across that gives the most."""
    H, W = f.shape
    steps = np.arange(1, int(round(reach / PX)) + 1)
    best = np.zeros(len(rows))
    for dx, dy in _DIRS:
        oc, orr = np.round(dx * steps).astype(int), np.round(-dy * steps).astype(int)
        a = f[np.clip(rows[:, None] + orr, 0, H - 1), np.clip(cols[:, None] + oc, 0, W - 1)].max(1)
        b = f[np.clip(rows[:, None] - orr, 0, H - 1), np.clip(cols[:, None] - oc, 0, W - 1)].max(1)
        best = np.maximum(best, np.minimum(a, b))
    return best


def tip_allowed(w, t=EPS):
    """How far a corner's tip may reach past wide wood, at width w; a pixel more
    below the surface, where a corner's reach measures up to a pixel long."""
    return TIP_REACH * w / LAND_MIN + (PX if t > EPS else 0.0)


def thin_parts(face, f, w, t=EPS):
    """Land narrower than w inside the canvas, wood being what is no deeper
    than t (below the surface w widens by the walls' slope): the labelled
    pieces, how far each reaches past wood that is wide enough, and the width."""
    ww = w + 2 * max(t - EPS, 0.0) * TAN
    uncut = (f <= t) | ~face.face
    th = narrower_than(uncut, ww)
    reach = ndi.distance_transform_edt(~(uncut & ~th)) * PX
    lab, n = ndi.label(th & face.canvas, structure=S8)
    rmax = np.zeros(n + 1)
    np.maximum.at(rmax, lab.ravel(), reach.ravel())
    rmax[0] = 0.0
    return lab, rmax, ww


def long_thin(face, f, t=EPS):
    """The land narrower than LAND_MIN - PX, LAND_MIN or LAND_DRAWN that
    reaches further than a corner's tip may (tip_allowed)."""
    out = np.zeros(f.shape, bool)
    for w in (LAND_MIN - PX, LAND_MIN, LAND_DRAWN):
        lab, rmax, ww = thin_parts(face, f, w, t)
        bad = rmax > tip_allowed(ww, t) + 1e-9
        bad[0] = False
        out |= bad[lab]
    return out


def _grow(sl, pad, shape):
    p = int(math.ceil(pad / PX))
    return (slice(max(sl[0].start - p, 0), min(sl[0].stop + p, shape[0])),
            slice(max(sl[1].start - p, 0), min(sl[1].stop + p, shape[1])))


def cut_to(face, f, wood, g, win):
    """f with the wood pixels (a mask on the window win) cut to depth g by the
    T2, the walls between them and the floors beside raised too, so the
    tool's flat reaches g across them. Only ever adds depth."""
    fw = f[win]
    zone = (ndi.binary_dilation(wood, structure=disc(2 * hw(g) + 2 * PX)) & (fw < g) & face.canvas[win]) | wood
    target = np.where(zone, np.minimum(g, face.allow[win]), fw)
    out = f.copy()
    out[win] = np.maximum(fw, t2_open(np.maximum(fw, target)))
    return out


def land_rule(face, f, figs=(), rounds=8):
    """Cut away the thin land the strokes leave. Every piece of land narrower
    than LAND_DRAWN that reaches further than a corner's tip (tip_allowed),
    at the surface or at a depth in LEVELS (a skimmed sliver, a pin where
    three chords nearly cross), is cut to the shallower of the floors it
    joins (never past face.allow): enclosed islands under ISLAND_FILL are cut
    out whole, all at once, so a star's point comes out solid; otherwise the tip is cut off square where the land is
    LAND_DRAWN wide, so the corner left is blunt, and the same at every turn
    of its figure (figs: centre x, y, points, reach). It only ever adds depth:
    nothing drawn is shaved (README, "Band covers: stars", "Lands").
    Returns the field and the fills."""
    fills = []
    X, Y = face.mesh()
    for _ in range(rounds):
        for lev in LEVELS:                        # the shallowest depth at which thin wood stands
            thin = long_thin(face, f, lev)
            if thin.any():
                break
        if not thin.any():
            break
        uncut = (f <= lev) | ~face.face
        wl, _n = ndi.label(uncut)
        isl_at = ndi.find_objects(wl)
        E = ndi.distance_transform_edt(uncut) * PX
        gr, gc = np.gradient(E)
        tl, nt = ndi.label(thin, structure=S8)
        done, islands, corners = set(), [], []
        for k, sl in enumerate(ndi.find_objects(tl), 1):
            T = tl[sl] == k
            ids = np.unique(wl[sl][T])
            ids = ids[ids > 0]
            if len(ids) != 1:
                continue
            i = int(ids[0])
            isl_sl = isl_at[i - 1]
            isl = wl[isl_sl] == i
            r, c = np.nonzero(T)
            r, c = r + sl[0].start, c + sl[1].start
            enclosed = (isl_sl[0].start > 0 and isl_sl[1].start > 0 and isl_sl[0].stop < f.shape[0] and
                        isl_sl[1].stop < f.shape[1] and bool(face.canvas[isl_sl][isl].all()))
            area = float(isl.sum() * PX * PX)
            if not (enclosed and area < ISLAND_FILL):
                corners.append((r, c))
            elif i not in done:
                done.add(i)
                ir, ic = np.nonzero(isl & thin[isl_sl])
                ir, ic = ir + isl_sl[0].start, ic + isl_sl[1].start
                g = float(np.minimum(floors_beside(f, ir, ic), face.allow[ir, ic]).min())
                islands.append((isl_sl, isl, g))
                fills.append(dict(kind="island", x=float(X[ir, ic].mean()), y=float(Y[ir, ic].mean()), area=area, d=g))
        if islands:                               # every island of the round at once (README, "Band covers: stars", "Lands")
            G = np.zeros(f.shape)
            for isl_sl, isl, g in islands:
                win = _grow(isl_sl, 2 * hw(g) + 3 * PX, f.shape)
                wood = np.zeros(f[win].shape, bool)
                wood[isl_sl[0].start - win[0].start:isl_sl[0].stop - win[0].start,
                     isl_sl[1].start - win[1].start:isl_sl[1].stop - win[1].start] = isl
                zone = (ndi.binary_dilation(wood, structure=disc(2 * hw(g) + 2 * PX)) & (f[win] < g)) | wood
                G[win] = np.where(zone, np.maximum(G[win], g), G[win])
            G = np.where(face.canvas, np.minimum(G, face.allow), 0.0)
            f = np.maximum(f, t2_open(np.maximum(f, G)))
        for r, c in corners:
            u = np.array([gr[r, c].mean(), gc[r, c].mean()])
            if np.hypot(*u) < 1e-9:
                continue
            u /= np.hypot(*u)                     # along the wedge, away from its tip (rows, cols)
            proj = r * u[0] + c * u[1]
            tip = proj <= proj.min() + 1e-6
            A = np.array([r[tip].mean(), c[tip].mean()])
            g = float(np.minimum(floors_beside(f, r, c), face.allow[r, c]).min())
            s1 = None
            for t in np.arange(0.0, 4.0, PX / 2):  # where the wedge is LAND_DRAWN wide, with a pixel to spare
                p = A + t / PX * u
                ri, ci = int(round(p[0])), int(round(p[1]))
                if 0 <= ri < f.shape[0] and 0 <= ci < f.shape[1] and uncut[ri, ci] and 2 * E[ri, ci] >= LAND_DRAWN + 2 * PX:
                    s1 = t
                    break
            if s1 is None:
                continue
            s_end = s1 + g * TAN + PX                # the square end: the floor reaches s1, its wall rises beyond
            xa, ya = (A[1] + 0.5) * PX, face.h - (A[0] + 0.5) * PX
            ua = (u[1], -u[0])                       # u in map mm
            turns = [0.0]
            for cx, cy, n, reach in figs:            # a figure's corners alike: the same cut at each of its n turns
                if math.hypot(xa - cx, ya - cy) <= reach + 0.5:
                    turns = [2 * math.pi * q / n for q in range(n)]
                    break
            for phi in turns:
                cs, sn = math.cos(phi), math.sin(phi)
                if phi:
                    x2, y2 = cx + (xa - cx) * cs - (ya - cy) * sn, cy + (xa - cx) * sn + (ya - cy) * cs
                    v2 = (ua[0] * cs - ua[1] * sn, ua[0] * sn + ua[1] * cs)
                else:
                    x2, y2, v2 = xa, ya, ua
                A2 = np.array([(face.h - y2) / PX - 0.5, x2 / PX - 0.5])
                f, got = _square_off(face, f, A2, np.array([-v2[1], v2[0]]), s_end, g, lev)
                if got:
                    fills.append(dict(kind="corner", x=float(x2), y=float(y2), area=got, d=g))
        if face.symmetric:                        # the keystone: exactly its own mirror, as its strokes are
            f = np.maximum(f, f[:, ::-1])
    return f, fills


def _square_off(face, f, A, u, s_end, g, lev=EPS):
    """Cut the tip of wood at A (row, col), pointing back along u, off square
    s_end along u from A, to depth g. Returns the field and the area of wood cut."""
    H, W = f.shape
    p = int(math.ceil((s_end + 0.5) / PX))
    a0, a1 = int(round(A[0])), int(round(A[1]))
    box = (slice(max(a0 - p, 0), min(a0 + p + 1, H)), slice(max(a1 - p, 0), min(a1 + p + 1, W)))
    lab, _n = ndi.label((f[box] <= lev) | ~face.face[box])
    tid = 0
    for t in range(6):                             # the tip's own piece of wood: the first met along u
        ri, ci = int(round(A[0] + t * u[0])) - box[0].start, int(round(A[1] + t * u[1])) - box[1].start
        if 0 <= ri < lab.shape[0] and 0 <= ci < lab.shape[1] and lab[ri, ci]:
            tid = lab[ri, ci]
            break
    if not tid:
        return f, 0.0
    RR, CC = np.mgrid[box]
    sel = ((lab == tid) & face.canvas[box] & (np.hypot(RR - A[0], CC - A[1]) * PX <= s_end + 0.4) &
           (((RR - A[0]) * u[0] + (CC - A[1]) * u[1]) * PX <= s_end))
    if not sel.any():
        return f, 0.0
    win = _grow(box, 2 * _R_FP + 0.2, f.shape)
    wood = np.zeros(f[win].shape, bool)
    wood[box[0].start - win[0].start:box[0].stop - win[0].start, box[1].start - win[1].start:box[1].stop - win[1].start] = sel
    return cut_to(face, f, wood, g, win), float(sel.sum() * PX * PX)


# =================================================================== checks
PIXEL_PATCH = 3                                # a patch this many pixels or fewer is the grid, not the design


def same_els(a, b, tol=1e-6):
    """Whether two element lists draw the same cuts, in any order and any
    direction along a stroke: each element of a has one in b of the same
    kind and depth whose points are its own, within tol."""
    left = list(b)
    for e in a:
        P = np.asarray(e["pts"], float)
        for j, g in enumerate(left):
            if (g["kind"], g["d"]) != (e["kind"], e["d"]):
                continue
            Q = np.asarray(g["pts"], float)
            if len(Q) != len(P):
                continue
            dd = np.hypot(P[:, None, 0] - Q[None, :, 0], P[:, None, 1] - Q[None, :, 1])
            if dd.min(1).max() <= tol and dd.min(0).max() <= tol:
                del left[j]
                break
        else:
            return False
    return not left


def stl_edges(face):
    """The STL read again without the face mask or FACE_TOL, as segments in
    map mm: 'roll' (every edge of each roll triangle at the face: one corner
    in the face's own band of corner depths, face_band, and one deeper),
    'end_edge' (the sharp end's edge itself: the end triangles' edges with
    both corners on the face), 'end_wall' (every edge of those triangles) and
    'rim<i>' (countersink i's triangles). The kerf groove's own triangles,
    those wholly between its two edges, are left out; nothing else is.
    Kept on the face, with a point tree for each (README, "Band covers: stars", "Checks")."""
    if getattr(face, "_stl_edges", None) is not None:
        return face._stl_edges
    xy, dfc, z = face.tri_xy, face.tri_def, face.tri_z
    _lo, hi, nxt = face.band
    thr = (hi + nxt) / 2.0
    on = dfc <= thr
    touch, below = on.any(1), (~on).any(1)
    mid = xy.mean(1)
    near_hole = np.full(len(xy), -1)
    for i, h in enumerate(face.holes):
        near_hole[(np.hypot(mid[:, 0] - h[2], mid[:, 1] - h[3]) < h[4] + 0.5) & (near_hole < 0)] = i
    kerf = (z.min(1) >= KERF_BOT - 0.01) & (z.max(1) <= KERF_TOP + 0.01)
    roll = (face.tri_radial > 0.05) & touch & below & (near_hole < 0) & ~kerf
    end = (np.abs(face.tri_tang) > 0.7) & touch & below & (near_hole < 0) & ~kerf
    E3 = ((0, 1), (1, 2), (2, 0))

    def segs(sel, both_on=False):
        return [(xy[k, a], xy[k, b]) for k in np.flatnonzero(sel) for a, b in E3 if not both_on or (on[k, a] and on[k, b])]
    out = {"roll": segs(roll), "end_edge": segs(end, True), "end_wall": segs(end)}
    for i in range(len(face.holes)):
        out["rim%d" % i] = segs((near_hole == i) & (face.tri_radial > 0.05) & below)
    trees = {k: (cKDTree(dense(s)) if s else None) for k, s in out.items()}
    tri_px = np.stack([xy[:, :, 0] / PX - 0.5, (face.h - xy[:, :, 1]) / PX - 0.5], -1)
    on_roll = np.isfinite(raster_min(tri_px[roll], np.zeros((int(roll.sum()), 3)), face.H, face.W))
    face._stl_edges = dict(trees=trees, n_roll=int(roll.sum()), n_end=int(end.sum()), on_roll=on_roll)
    return face._stl_edges


def nearest_stl(face, key, pts, less=0.0):
    """How near the points (n x 2, pixel centres) come to the STL edges key:
    the least distance less half a pixel, less `less` too; mm, or None if
    there are no such edges."""
    tree = stl_edges(face)["trees"][key]
    if tree is None or not len(pts):
        return None
    return round(float(tree.query(pts)[0].min()) - PX / 2 - less, 3)


def true_edges(face, cut):
    """Each cut pixel's distance to the STL itself (stl_edges): to the true
    roll start, to a sharp end's edge (and, more cautiously, to every edge of
    its end wall's triangles) and to each countersink's rim. Nearest cut
    pixel's edge, mm; and how many face or cut pixels lie on a roll triangle
    (README, "Band covers: stars", "Checks")."""
    X, Y = face.mesh()
    pc = np.column_stack([X[cut], Y[cut]])
    st = stl_edges(face)
    _lo, hi, nxt = face.band
    return {
        "face_corner_depths_mm": [round(_lo, 6), round(hi, 6)], "shallowest_corner_off_the_face_mm": round(nxt, 6),
        "face_tol_mm": FACE_TOL, "face_tol_falls_between_them": bool(hi < FACE_TOL < nxt),
        "roll_triangles_read": st["n_roll"], "sharp_end_triangles_read": st["n_end"],
        "nearest_cut_to_true_roll_start_mm": nearest_stl(face, "roll", pc),
        "nearest_cut_to_sharp_end_edge_mm": nearest_stl(face, "end_edge", pc),
        "nearest_cut_to_end_wall_triangles_mm": nearest_stl(face, "end_wall", pc),
        "nearest_cut_to_true_countersink_rim_mm": [nearest_stl(face, "rim%d" % i, pc) for i in range(len(face.holes))],
        "face_pixels_on_a_roll_triangle": int((face.face & st["on_roll"]).sum()),
        "cut_pixels_on_a_roll_triangle": int((cut & st["on_roll"]).sum()),
    }


# ------------------------------------------------------------------ tilt (README, "Band covers: stars", "Tilt")
TILT_DEPTHS = tuple(sorted({CHORD_D, RING_D, FIG_D, SPIKE_D, STAR_D[0], STAR_D[1], STAR4_D, SOLID_D, STAR_D[2]}))
_TD = np.round(np.arange(0.20, MAX_D + 1e-9, 0.01), 2)        # the table's depths
_TA = np.arange(0.0, 20.0 + 1e-9, 0.25)                         # ... and tilts, deg


def tilted_cut(D, alpha, conv):
    """A plunge D deep on a face whose normal is alpha (deg) off the T2's
    axis, the axis through the stroke's point on the face. conv "A": the
    tool's lowest point at depth D below the face, along its normal; "B":
    the tip's centre D along the axis below the stroke's point. Returns, mm:
    how far its edge reaches past the upright cut's on the uphill side (the
    way the axis leans along the face) and on the downhill side (minus: it
    pulls in), the width change of a groove across the tilt and along it,
    and the lowest point's depth."""
    a = math.radians(alpha)
    d = np.array([math.sin(a), 0.0, math.cos(a)])
    e1, e2 = np.array([math.cos(a), 0.0, -math.sin(a)]), np.array([0.0, 1.0, 0.0])
    L = (D - TIP_R * math.sin(a)) / math.cos(a) if conv == "A" else D
    ph = np.linspace(0.0, 2 * math.pi, 7201)
    u = np.cos(ph)[:, None] * e1 + np.sin(ph)[:, None] * e2
    g = math.cos(DM.V_HALF) * d + math.sin(DM.V_HALF) * u           # up the cone from the tip's rim
    base = -L * d + TIP_R * u
    P = base - (base[:, 2] / g[:, 2])[:, None] * g                  # where each line of the cone meets the face
    h = hw(D)
    return dict(uphill=float(P[:, 0].max() - h), downhill=float(-P[:, 0].min() - h),
                across=float(P[:, 0].max() - P[:, 0].min() - 2 * h), along=float(P[:, 1].max() - P[:, 1].min() - 2 * h),
                lowest=float(L * math.cos(a) + TIP_R * math.sin(a)))


_TILT_TAB = {}


def tilt_table(key, conv="B"):
    """tilted_cut's key over _TD x _TA, made once."""
    if (key, conv) not in _TILT_TAB:
        _TILT_TAB[(key, conv)] = np.array([[tilted_cut(D, a, conv)[key] for a in _TA] for D in _TD])
    return _TILT_TAB[(key, conv)]


def tilt_lookup(key, D, alpha, conv="B"):
    """tilt_table bilinear at depths D and tilts alpha (arrays)."""
    tab = tilt_table(key, conv)
    fi = (np.clip(D, _TD[0], _TD[-1]) - _TD[0]) / 0.01
    fj = np.clip(alpha, _TA[0], _TA[-1]) / 0.25
    i0, j0 = np.minimum(fi.astype(int), len(_TD) - 2), np.minimum(fj.astype(int), len(_TA) - 2)
    u, v = fi - i0, fj - j0
    return ((1 - u) * (1 - v) * tab[i0, j0] + u * (1 - v) * tab[i0 + 1, j0] + (1 - u) * v * tab[i0, j0 + 1] +
            u * v * tab[i0 + 1, j0 + 1])


def tilt_record(face, f, cut, t01, res):
    """The face's tilt to the milling axis d (headband.cover_axes) and what
    it does to the cuts: per depth at the cover's largest tilt, both ways CAM
    may set the depth (tilted_cut); and every clearance again with each cut
    grown uphill as CAM "B" grows it, the deepest cut within the tool's
    reach taken for each cut pixel, its downhill side left where it was
    (README, "Band covers: stars", "Tilt")."""
    e, d = HB.cover_axes(*t01)
    th = theta_of(face.s_ref - (np.arange(face.W) + 0.5) * PX)
    n, T = _N(th), _T(th)
    alpha = np.degrees(np.arccos(np.clip(n[:, 0] * d[0] + n[:, 1] * d[1], -1, 1)))
    lean = np.sign(-(T[:, 0] * d[0] + T[:, 1] * d[1]))              # the way d leans along map +x
    cols = np.flatnonzero(cut.any(0))
    jm = cols[int(np.argmax(alpha[cols]))]
    am = float(alpha[jm])
    per = {}
    for D in TILT_DEPTHS:
        per["%.2f" % D] = {c: {k: round(v, 4) for k, v in tilted_cut(D, am, c).items()} for c in "AB"}
    X, Y = face.mesh()
    Dloc = ndi.grey_dilation(f, footprint=disc(2 * (hw(MAX_D) + PX)))[cut]
    cc = np.nonzero(cut)[1]
    grow = tilt_lookup("uphill", Dloc, alpha[cc])
    side = max(0.0, float(tilt_lookup("along", np.array([MAX_D]), np.array([am]))[0]) / 2)
    moved = np.column_stack([X[cut] + lean[cc] * grow, Y[cut]])

    def both(key, plain):
        m = nearest_stl(face, key, moved, side)
        return None if plain is None else round(min(plain - side, m), 3)
    rims = [both("rim%d" % i, p) for i, p in enumerate(res["nearest_cut_to_true_countersink_rim_mm"])]
    Dc = np.clip(f[cut], _TD[0], _TD[-1])
    deeper = tilt_lookup("lowest", Dc, alpha[cc]) - Dc
    left = float((face.skin[cut] - f[cut] - deeper).min())
    w6, w35 = per["%.2f" % MAX_D]["B"], per["%.2f" % FIG_D]["B"]
    return {
        "face_tilt_to_milling_axis_max_deg": round(am, 2), "at_theta_deg": round(face.theta_at(float(X[0, jm])), 2),
        "depth_convention": "the map's depths are along the face's own normal; the Z1 cuts along d, so on a tilted face a "
                            "groove across the tilt is a V leaning by the tilt and every cut grows on its uphill side (the way "
                            "d leans along the face, toward where the face is square to d, near the middle of the cover). A: the tool's lowest point at the map's "
                            "depth, its axis through the stroke's point on the face (what the map asks for). B: the tip's centre "
                            "plunged the map's depth along d below that point.",
        "per_depth_at_max_tilt_mm": per,
        "per_depth_keys": "uphill: the edge past the upright cut's, uphill; downhill: the same downhill (minus: it pulls in); "
                          "across / along: width change of a groove across the tilt (across the band) / along it; lowest: "
                          "the lowest point's depth",
        "land_between_grooves_across_the_band_narrows_by_mm": {"two 0.60 cuts, B": round(w6["uphill"] + w6["downhill"], 4),
                                                              "two 0.35 chords, B": round(w35["uphill"] + w35["downhill"], 4)},
        "with_tilt_B_nearest_cut_to_true_roll_start_mm": both("roll", res["nearest_cut_to_true_roll_start_mm"]),
        "with_tilt_B_nearest_cut_to_sharp_end_edge_mm": both("end_edge", res["nearest_cut_to_sharp_end_edge_mm"]),
        "with_tilt_B_nearest_cut_to_true_countersink_rim_mm": rims,
        "with_tilt_B_nearest_cut_above_kerf_top_mm": round(res["nearest_cut_above_kerf_top_mm"] - side, 3),
        "with_tilt_B_least_wood_left_mm": round(left, 3),
        "with_tilt_B_deepest_mm": round(float((f[cut] + deeper).max()), 3),
    }


def depth_reached(face, f, els):
    """For each element: the map under it against its own depth. Along a line
    every 0.025 mm, at a plunge's centre, over a pocket's whole floor, at a
    V-carve's widest point: the pixel there must be within DEPTH_TOL of the
    element's depth (its reach, for a V-carve)."""
    worst, n_short, which = 0.0, 0, None
    X, Y = face.mesh()
    for e in els:
        P = np.asarray(e["pts"], float)
        want = e["reach"] if e["kind"] == "vcarve" else e["d"]
        if e["kind"] == "line":
            L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
            t = np.linspace(0, L[-1], max(2, int(L[-1] / 0.025) + 1))
            q = np.column_stack([np.interp(t, L, P[:, 0]), np.interp(t, L, P[:, 1])])
        elif e["kind"] == "vcarve":
            q = np.asarray([e["core"]], float)
        else:
            q = P
        got = [f[face.pix(x, y)] for x, y in q]
        if e["kind"] == "pocket":
            r0, c0, p = el_patch(face, e)
            sub = (slice(r0, r0 + p.shape[0]), slice(c0, c0 + p.shape[1]))
            inside = C.inside(np.column_stack([X[sub].ravel(), Y[sub].ravel()]), P).reshape(p.shape)
            got += list(f[sub][inside])
        short = want - float(min(got))
        if short > DEPTH_TOL:
            n_short += 1
        if short > worst:
            worst, which = short, "%s %s %.2f" % (e["tag"], e["kind"], want)
    return {"elements": len(els), "short_by_more_than_mm": DEPTH_TOL, "elements_short": n_short,
            "worst_shortfall_mm": round(max(worst, 0.0), 4), "worst_element": which}


REACH_SUB = 7                                  # the check's tool centres: PX / 7 = 0.007 mm apart
REACH_TOL = 0.03                               # how much shallower the check may come back (README, "Band covers: stars", "Checks")


def t2_reach(f, sub=REACH_SUB):
    """Everything the T2 can cut of the depth field f with its centre
    anywhere on a grid PX/sub apart (not only on pixel centres): at each
    such centre the deepest it can go without cutting past f at any pixel
    centre, then everything those cuts reach. A cut narrower than the tool
    at its depth comes back shallower (README, "Band covers: stars", "Checks")."""
    rows, cols = np.nonzero(f > EPS)
    out = np.zeros_like(f)
    if not len(rows):
        return out
    K = _K + 1
    r0, r1 = max(rows.min() - K, 0), min(rows.max() + K + 1, f.shape[0])
    c0, c1 = max(cols.min() - K, 0), min(cols.max() + K + 1, f.shape[1])
    F = f[r0:r1, c0:c1].astype(np.float32)
    H, W = F.shape
    Fp = np.pad(F, K, mode="edge")
    offs = (np.arange(sub) - (sub - 1) / 2.0) / sub * PX
    ks = [(ky, kx) for ky in range(-K, K + 1) for kx in range(-K, K + 1)]
    O = np.zeros((H, W), np.float32)
    Tp = np.full((H + 2 * K, W + 2 * K), -np.inf, np.float32)
    for oy in offs:
        for ox in offs:
            pr = [(ky, kx, float(T2.prof(math.hypot(ky * PX - oy, kx * PX - ox)))) for ky, kx in ks]
            pr = [p for p in pr if p[2] <= MAX_D + 0.05]
            T = np.full((H, W), np.inf, np.float32)
            for ky, kx, p in pr:
                np.minimum(T, Fp[K + ky:K + ky + H, K + kx:K + kx + W] + p, out=T)
            Tp[K:K + H, K:K + W] = T
            for ky, kx, p in pr:
                np.maximum(O, Tp[K - ky:K - ky + H, K - kx:K - kx + W] - p, out=O)
    out[r0:r1, c0:c1] = O
    return out


def tool_width(f, reach):
    """Where the map is deeper than the T2 can cut it (t2_reach), by more
    than REACH_TOL: a cut narrower than the tool at its depth, or a corner
    sharper than it can make."""
    over = f - reach
    bad = over > REACH_TOL
    lab, n = ndi.label(bad, structure=np.ones((3, 3)))
    big = int(np.bincount(lab.ravel())[1:].max()) if n else 0
    return {"tool_centres_every_mm": round(PX / REACH_SUB, 3), "tolerance_mm": REACH_TOL,
            "map_deeper_than_the_T2_can_cut_max_mm": round(float(over.max()), 4),
            "area_over_tolerance_mm2": round(float(bad.sum() * PX * PX), 4), "largest_patch_px": big}


def run_checks(face, f, plan, lay, sym, t01, reach=None):
    X, Y = face.mesh()
    if reach is None:
        reach = t2_reach(f)
    cut = f > EPS
    land, land_ok = {}, True
    for t in LEVELS:                             # wood is what is no deeper than t; below the surface lands widen by the walls' slope
        for w in (LAND_MIN - PX, LAND_MIN):
            lab, rmax, ww = thin_parts(face, f, w, t)
            land["%.2f wide, %s" % (w, "at the surface" if t <= EPS else "%.2f deep (%.3f wide there)" % (t, ww))] = {
                "area_mm2": round(float((lab > 0).sum() * PX * PX), 4), "longest_tip_mm": round(float(rmax.max()), 3),
                "tip_allowed_mm": round(tip_allowed(ww, t), 3)}
            land_ok &= bool(rmax.max() <= tip_allowed(ww, t) + 1e-9)
    f_pre = render(face, plan.els)              # the strokes alone: every thin land they leave must be cut to its floors
    th = np.zeros(f.shape, bool)
    for t in LEVELS:
        th |= long_thin(face, f_pre, t)
    tl, nt = ndi.label(th, structure=S8)
    worst, n_short = 0.0, 0
    for k, sl in enumerate(ndi.find_objects(tl), 1):
        r, c = np.nonzero(tl[sl] == k)
        r, c = r + sl[0].start, c + sl[1].start
        g = float(np.minimum(floors_beside(f_pre, r, c), face.allow[r, c]).min())
        sh = g - f[r, c]
        worst, n_short = max(worst, float(sh.max())), n_short + int((sh > FLOOR_TOL).sum())
    land_rule = {"thin_land_the_strokes_leave_mm2": round(float(th.sum() * PX * PX), 3), "pieces": int(nt),
                 "fills": len(lay.get("land_fills", [])),
                 "px_short_of_the_floors_beside": n_short, "worst_short_mm": round(worst, 4), "tolerance_mm": FLOOR_TOL,
                 "newly_cut_mm2": round(float(((f > EPS) & (f_pre <= EPS)).sum() * PX * PX), 3),
                 "deepened_mm2": round(float((f > f_pre + 0.005).sum() * PX * PX), 3)}
    stars = arrangement(face, plan.els, bolt_rings(face, face.w / 2.0 if sym == "mirror" else None),
                        lay.get("asterism_axes", ()))
    tru = true_edges(face, cut)
    left = np.where(cut, face.skin - f, np.inf)
    j, i = np.unravel_index(int(np.argmin(left)), left.shape)
    deepest_here, dmax = None, -1.0
    for e in plan.els:                          # the element that cuts deepest there
        r0, c0, p = el_patch(face, e)
        if 0 <= j - r0 < p.shape[0] and 0 <= i - c0 < p.shape[1] and p[j - r0, i - c0] > dmax:
            deepest_here, dmax = e, p[j - r0, i - c0]
    at = dict(x_mm=round(float(X[j, i]), 2), y_mm=round(float(Y[j, i]), 2),
              band_z_mm=round(float(Y[j, i] + face.z0), 2), theta_deg=round(face.theta_at(float(X[j, i])), 2),
              skin_mm=round(float(face.skin[j, i]), 3), depth_mm=round(float(f[j, i]), 3),
              cut_by=("%s %s %.2f" % (deepest_here["tag"], deepest_here["kind"], deepest_here["d"])) +
              (" (with the land rule's fill)" if dmax < f[j, i] - 0.005 else ""))
    res = {
        "cut_outside_canvas_px": int((cut & ~face.canvas).sum()),
        "nearest_cut_to_roll_start_mm": round(float(face.d_roll[cut].min()), 3), "roll_required_mm": ROLL_CLEAR,
    }
    res.update(tru)
    res.update({
        "sharp_end_required_mm": ROLL_CLEAR,
        "nearest_cut_to_countersink_rim_mm": [round(float(d[cut].min()), 3) for d in face.d_csk],
        "countersink_required_mm": face.csk_need,
        "nearest_cut_above_kerf_top_mm": round(float(Y[cut].min() - PX / 2 - face.y_kerf), 3), "kerf_required_mm": KERF_CLEAR,
        "land_narrower_than": land,
        "land_rule": land_rule,
        "star_arrangement": stars,
        "cut_narrower_than_the_tool_at_its_depth": tool_width(f, reach),
        "elements_reach_their_depth": depth_reached(face, f, plan.els),
        "deepest_mm": round(float(f.max()), 3), "limit_mm": MAX_D,
        "least_skin_under_the_face_mm": round(float(face.skin[face.canvas].min()), 3),
        "canvas_pixels_with_no_surface_found_under": int((face.canvas & ~np.isfinite(face.skin)).sum()),
        "least_wood_left_mm": round(float(left[j, i]), 3), "least_wood_required_mm": SKIN_MIN,
        "least_wood_left_at": at,
    })
    res["tilt"] = tilt_record(face, f, cut, t01, res)
    tl = res["tilt"]
    if sym == "mirror":
        dif = np.abs(f - f[:, ::-1])
        res["mirror_about_centre_max_mm"] = round(float(dif.max()), 4)
        res["mirror_about_centre_area_over_0.01_mm2"] = round(float((dif > 0.01).sum() * PX * PX), 4)
    res["figures_symmetric_about_own_axis"] = all(same_els(els, mirror_els(els, x)) for (els, x) in lay["figure_elements"])

    def ge(a, b):
        return a is None or a >= b - 1e-9
    el = res["elements_reach_their_depth"]
    ok = (res["cut_outside_canvas_px"] == 0 and res["nearest_cut_to_roll_start_mm"] >= ROLL_CLEAR - 1e-9 and
          res["face_tol_falls_between_them"] and
          ge(res["nearest_cut_to_true_roll_start_mm"], ROLL_CLEAR) and ge(res["nearest_cut_to_sharp_end_edge_mm"], ROLL_CLEAR) and
          res["face_pixels_on_a_roll_triangle"] == 0 and res["cut_pixels_on_a_roll_triangle"] == 0 and
          all(a >= b - 1e-9 for a, b in zip(res["nearest_cut_to_countersink_rim_mm"], face.csk_need)) and
          all(ge(a, b) for a, b in zip(res["nearest_cut_to_true_countersink_rim_mm"], face.csk_need)) and
          res["nearest_cut_above_kerf_top_mm"] >= KERF_CLEAR - 1e-9 and
          land_ok and land_rule["px_short_of_the_floors_beside"] == 0 and
          stars["most_in_a_row_beside_one_edge"] <= 2 and stars["most_round_one_bolt_at_one_radius"] <= 2 and
          stars["most_on_one_straight_line"] <= 3 and stars["small_stars_on_an_asterism_line"] == 0 and
          ge(tl["with_tilt_B_nearest_cut_to_true_roll_start_mm"], ROLL_CLEAR) and
          ge(tl["with_tilt_B_nearest_cut_to_sharp_end_edge_mm"], ROLL_CLEAR) and
          all(ge(a, b) for a, b in zip(tl["with_tilt_B_nearest_cut_to_true_countersink_rim_mm"], face.csk_need)) and
          tl["with_tilt_B_nearest_cut_above_kerf_top_mm"] >= KERF_CLEAR - 1e-9 and
          tl["with_tilt_B_least_wood_left_mm"] >= SKIN_MIN - 1e-9 and
          res["cut_narrower_than_the_tool_at_its_depth"]["largest_patch_px"] <= PIXEL_PATCH and
          el["elements_short"] == 0 and
          res["deepest_mm"] <= MAX_D + 1e-9 and res["least_wood_left_mm"] >= SKIN_MIN - 1e-9 and
          res["canvas_pixels_with_no_surface_found_under"] == 0 and
          res["figures_symmetric_about_own_axis"] and (sym != "mirror" or res["mirror_about_centre_max_mm"] <= 1e-6))
    res["all_pass"] = bool(ok)
    return res, reach


# =================================================================== machine time
def cut_time(els, fills=()):
    """Minutes for the T2 to cut every element, and the land rule's fills as
    small pockets: the strokes at FEED, a plunge and a retract each, and
    rapids between them in nearest-first order (README, "Band covers: stars",
    "Cut time"). Also the strokes' groove length and the fills' passes, mm."""
    length, fill_len, moves, starts = 0.0, 0.0, 0, []
    for fl in fills:                               # passes 0.1 apart over the wood it cuts
        fill_len += fl["area"] / 0.1
        moves += (fl["d"] + CLEAR) / PLUNGE + (fl["d"] + CLEAR) / RAPID + SETTLE / 60.0
        starts.append((np.array([fl["x"], fl["y"]]), np.array([fl["x"], fl["y"]])))
    for e in els:
        p = np.asarray(e["pts"], float)
        if e["kind"] == "line":
            L = poly_len(p)
        elif e["kind"] == "pocket":                # rings at 0.1 stepover out to the polygon
            r = float(np.hypot(*(p - p.mean(0)).T).max())
            L = sum(2 * math.pi * rr for rr in np.arange(r, 0.0, -0.1))
        elif e["kind"] == "vcarve":                # the medial line, about the polygon's span twice
            L = 2.0 * float(np.hypot(*(p - p.mean(0)).T).max())
        else:
            L = 0.0
        d = e["d"]
        length += L
        moves += (d + CLEAR) / PLUNGE + (d + CLEAR) / RAPID + SETTLE / 60.0
        starts.append((p[0], p[-1]))
    todo = list(range(len(starts)))
    here, rapid = np.zeros(2), 0.0
    while todo:
        k = min(todo, key=lambda i: float(np.hypot(*(starts[i][0] - here))))
        rapid += float(np.hypot(*(starts[k][0] - here)))
        here = starts[k][1]
        todo.remove(k)
    return (length + fill_len) / FEED + moves + rapid / RAPID, length, fill_len


# =================================================================== output
def covers():
    """{cover: (mirrored pair, bolt thetas, t0, t1)} from headband.wood_covers."""
    out = {}
    for keep in (True, False):
        for t0, t1, ts, nm, mir, _ends in HB.wood_covers(keep, with_ends=True):
            tag = nm if keep or nm == "keystone" else nm + "_short"
            out.setdefault(tag, (mir, [HB._arm_theta(t) for t in ts], t0, t1))
    return out


def save_map(stem, f, face, out_dir):
    v = np.where(face.face, np.round(65535 * (1 - np.clip(f, 0, BLACK) / BLACK)), 65535).astype(np.uint16)
    Image.fromarray(v).save(os.path.join(out_dir, stem + ".png"))
    Image.fromarray((face.face * 255).astype(np.uint8)).save(os.path.join(out_dir, stem + "_mask.png"))


def layout_record(lay, w=None):
    """The layout for the JSON, mirrored to x -> w - x for an _L cover, whose
    bolts' thetas are negative (headband.py's theta, + right)."""
    fx = (lambda x: round(w - x, 3)) if w is not None else (lambda x: x)
    out = {}
    for k in ("figures", "waypoints", "bolts", "asterisms"):
        rows = []
        for r in lay.get(k, []):
            r = dict(r)
            if "theta" in r and w is not None:
                r["theta"] = -r["theta"]
            if "centre" in r:
                r["centre"] = [fx(r["centre"][0]), r["centre"][1]]
            if "stars" in r:
                r["stars"] = [[fx(a), b] for a, b in r["stars"]]
            if "bolt_x" in r:
                r["bolt_x"] = fx(r["bolt_x"])
            rows.append(r)
        out[k] = rows
    out["chords"], out["small_stars"] = lay["chords"], lay["stars"]
    out["small_stars_wanted"] = lay["stars_wanted"]
    out["small_star_tries_refused_for_lining_up"] = lay["star_tries_refused_for_lining_up"]
    out["small_stars_made_shallower_over_thin_skin"] = lay["shallower_over_thin_skin"]
    out["other_elements_capped_for_skin"] = lay["capped_elements"]
    out["land_fills"] = [dict(kind=fl["kind"], centre=[fx(round(fl["x"], 3)), round(fl["y"], 3)],
                              wood_cut_mm2=round(fl["area"], 3), depth=round(fl["d"], 3)) for fl in lay.get("land_fills", [])]
    out["land_fills_note"] = ("cut by the land rule, in the map but not among the strokes: 'island' is an enclosed piece of wood "
                              "cut out whole (a solid point), 'corner' a thin tip cut off square; each is a small T2 pocket at its depth")
    return out


def meta(stem, cover, face, side, lay, res, minutes, length, els):
    w = face.w if side == "L" else None
    x0_theta = face.theta_at(0.0)
    depths = sorted({round(e["reach"] if e["kind"] == "vcarve" else e["d"], 3) for e in els})
    return {
        "part": "wood_" + stem.split("band_stars_")[1], "design": "stars (a star chart), without a border",
        "family": "band_cover", "chosen": "Kai, 2026-12-02: the stars, without any border",
        "mm_per_pixel": PX, "pixels": [face.W, face.H], "size_mm": [round(face.w, 2), round(face.h, 2)],
        "size_note": "the map: the cover's own length along its outer face and height, plus 0.5 mm on every side",
        "black_means_depth_mm": BLACK, "white_means": "untouched surface, and everything off the flat face",
        "mask_file": stem + "_mask.png (255 = the flat outer face, where this map applies; 0 = the rolls, the countersinks, the kerf and everything outside)",
        "view": "outer face unrolled along its own arc (w = %.1f mm out from the skin line), seen from outside the head; %s" % (
            W_FACE, {"R": "the forehead end on the right", "L": "the forehead end on the left"}.get(
                side, "the forehead centre (theta 0) on the map's centre line, the wearer's right on the left")),
        "x_axis": "arc length along the outer face; x = 0 at theta %.3f deg (headband.py's theta, + right)" % x0_theta,
        "y_axis": "band z + %.3f mm (y = 0 is band z %.3f)" % (-face.z0, face.z0),
        "stl": face.stl + ".stl" + ("" if side != "L" else " (the map is the _R map mirrored; checked against this STL)"),
        "tool_assumed": "%s %s, the only cutter (README, 'Band covers: stars')" % (T2.name, T2.desc),
        "depths_used_mm": depths,
        "groove_widths_at_surface_mm": {"%.2f" % d: round(T2.width_at(d), 3) for d in depths if d > 0},
        "canvas_rules_mm": {"roll": ROLL_CLEAR, "sharp_end_edge": ROLL_CLEAR, "countersink": CSK_CLEAR,
                            "countersink_proud_head": CSK_CLEAR_PROUD, "kerf_top": KERF_CLEAR, "land": LAND_MIN,
                            "land_drawn": LAND_DRAWN, "land_tip_reach_at_0.30": TIP_REACH, "island_cut_out_under_mm2": ISLAND_FILL,
                            "max_depth": MAX_D, "least_wood_under_a_cut": SKIN_MIN,
                            "small_stars": {"spacing": STAR_SPACING, "beside_an_edge_within": EDGE_NEAR, "row_band": ROW_BAND,
                                            "round_a_bolt_within": RING_ZONE, "ring_band": RING_BAND, "line_tol": LINE_TOL,
                                            "off_an_asterism_line_by": AST_AXIS_TOL}},
        "layout": layout_record(lay, w),
        "cut_time_min": round(minutes, 1), "groove_length_mm": round(length, 0),
        "land_fill_passes_mm": round(lay["fill_passes_mm"], 0),
        "cut_time_assumes": "T2 strokes at %d mm/min, plunge %d, rapid %d, %.1f mm retract over the surface, %.1f s a stroke; "
                            "the land rule's fills as pockets at 0.1 stepover; no tool change, no air cuts beyond the rapids" % (
                                FEED, PLUNGE, RAPID, CLEAR, SETTLE),
        "checks": res,
    }


# =================================================================== preview
WOOD = (206, 156, 102)
PREVIEW_DEPTH = 3.05                           # mm under the face the preview still draws: the R3 rolls


def shaded(face, f):
    """The cover's outer side hill-shaded: the rolls and countersinks from the
    STL, the engraving on the face."""
    seen = face.silhouette & (face.deficit <= PREVIEW_DEPTH)   # the rolls; past them the walls, seen edge on
    d = np.where(seen, face.deficit, 0.0) + np.where(face.face, f, 0.0)
    return DM.shade(d, seen, BLACK, WOOD)


def preview(rows, path):
    by = {r["stem"]: r for r in rows}
    f1, f2, f3 = DM.font(34), DM.font(22), DM.font(18)
    strip_k = 8.0 / (1 / PX)                    # 8 px a mm, from the maps' 20
    pad = 28
    strips = [("Long band, unrolled and seen from outside: plate2 R, plate1 R, keystone, plate1 L, plate2 L (8 px a mm)",
               ["band_stars_plate2_R", "band_stars_plate1_R", "band_stars_keystone", "band_stars_plate1_L", "band_stars_plate2_L"]),
              ("Short band: plate1_short R, keystone, plate1_short L (8 px a mm)",
               ["band_stars_plate1_short_R", "band_stars_keystone", "band_stars_plate1_short_L"])]
    details = [["band_stars_keystone", "band_stars_plate1_R"], ["band_stars_plate2_R", "band_stars_plate1_short_R"]]
    small = {k: r["img"].resize((int(r["img"].width * strip_k), int(r["img"].height * strip_k)), Image.LANCZOS)
             for k, r in by.items()}
    W = max(sum(small[k].width for k in st) + pad * (len(st) + 1) for _t, st in strips)
    W = max(W, max(sum(by[k]["img"].width for k in row) + pad * (len(row) + 1) for row in details))
    H = 150 + sum(40 + max(small[k].height for k in st) + pad for _t, st in strips)
    H += sum(max(by[k]["img"].height for k in row) + 110 + pad for row in details) + pad
    img = Image.new("RGB", (W, H), (12, 13, 17))
    dr = ImageDraw.Draw(img)
    dr.text((pad, 20), "Band covers: the star chart without a border. Depth maps hill-shaded on each cover's outer side.",
            font=f1, fill=(235, 220, 170))
    dr.text((pad, 68), "One cutter, T2 (30 deg V, 0.3 flat). Constellations 0.35; rings and rays 0.25; chords 0.20; "
            "small stars 0.20 to 0.60. No frame, no beads, no ticks. Depth maps only: nothing is cut.", font=f2, fill=(190, 194, 205))
    dr.text((pad, 100), "Kept clear: 0.8 of every roll and sharp end, 1.0 of a countersink (1.5 where the head stands proud), "
            "1.0 above the kerf. Lands 0.30 or more, so thin wood between chords is cut out and the stars' points come out solid. "
            "1.2 of wood left under every cut.", font=f2, fill=(190, 194, 205))
    y = 150
    for title, st in strips:
        dr.text((pad, y), title, font=f2, fill=(230, 230, 235))
        y += 36
        x = pad
        for k in st:
            img.paste(small[k], (x, y))
            x += small[k].width + pad
        y += max(small[k].height for k in st) + pad
    for row in details:
        x = pad
        for k in row:
            r = by[k]
            img.paste(r["img"], (x, y))
            yy = y + r["img"].height + 6
            dr.text((x, yy), "%s   map %.1f x %.1f mm   %s" % (k.replace("band_stars_", ""), r["face"].w, r["face"].h,
                                                          "checks pass" if r["res"]["all_pass"] else "CHECKS FAIL"),
                    font=f2, fill=(230, 230, 235) if r["res"]["all_pass"] else (255, 90, 90))
            figs = ", ".join("%s %d (R %.1f)" % (fg["suit"], fg["points"], fg["R"]) for fg in r["lay"]["figures"] if "R" in fg)
            dr.text((x, yy + 30), "%s; %d chords, %d small stars" % (
                figs, r["lay"]["chords"], sum(r["lay"]["stars"].values())), font=f3, fill=(160, 166, 180))
            dr.text((x, yy + 54), "deepest %.2f; least wood left %.2f; %.0f mm of groove; about %.1f min on the Z1" % (
                r["res"]["deepest_mm"], r["res"]["least_wood_left_mm"], r["length"], r["minutes"]),
                font=f3, fill=(160, 166, 180))
            x += r["img"].width + pad
        y += max(by[k]["img"].height for k in row) + 110 + pad
    img.save(path)


# =================================================================== main
def main():
    out_dir = HERE
    if "--out" in sys.argv:
        out_dir = sys.argv[sys.argv.index("--out") + 1]
        os.makedirs(out_dir, exist_ok=True)
    t_start = time.time()
    rows, allok = [], True
    for cover, (mir, bolts, t0, t1) in covers().items():
        spec = SPECS[cover]
        sideR = "_R" if mir else ""
        face = Face(cover + sideR, "wood_" + cover + sideR, bolts, symmetric=not mir)
        plan, lay = design(face, spec)
        figs = [(fg["centre"][0], fg["centre"][1], fg["points"], fg["reach"]) for fg in lay["figures"] if "R" in fg]
        if not mir:                               # the keystone's mirrored figures
            figs += [(face.w - x, y, n, rr) for (x, y, n, rr) in figs]
        f, lay["land_fills"] = land_rule(face, render(face, plan.els), figs)
        res, reach = run_checks(face, f, plan, lay, "mirror" if not mir else "", (t0, t1))
        minutes, length, lay["fill_passes_mm"] = cut_time(plan.els, lay["land_fills"])
        stem = "band_stars_" + cover + sideR
        save_map(stem, f, face, out_dir)
        json.dump(meta(stem, cover, face, "R" if mir else "", lay, res, minutes, length, plan.els),
                  open(os.path.join(out_dir, stem + ".json"), "w"), indent=1)
        rows.append(dict(stem=stem, face=face, f=f, lay=lay, res=res, minutes=minutes, length=length, img=shaded(face, f)))
        allok &= res["all_pass"]
        sa = res["star_arrangement"]
        print("%-28s %5.1f x %4.1f mm  %-5s  deepest %.2f  least wood %.3f  true roll %.3f  fills %d  stars %d/%d "
              "(row %d ring %d line %d)  %4.1f min  %s" % (
                  stem, face.w, face.h, "pass" if res["all_pass"] else "FAIL", res["deepest_mm"], res["least_wood_left_mm"],
                  res["nearest_cut_to_true_roll_start_mm"], len(lay["land_fills"]), sum(lay["stars"].values()), lay["stars_wanted"],
                  sa["most_in_a_row_beside_one_edge"], sa["most_round_one_bolt_at_one_radius"], sa["most_on_one_straight_line"],
                  minutes, ", ".join("%s %d" % (g["suit"], g["points"]) for g in lay["figures"] if "R" in g)))
        if not mir:
            continue
        # the _L cover: the _R map mirrored, checked against the _L STL's own face
        faceL = Face(cover + "_L", "wood_" + cover + "_L", [-b for b in bolts])
        if (faceL.H, faceL.W) != (face.H, face.W):
            raise ValueError("%s: the _L face is %s px, the _R %s" % (cover, (faceL.H, faceL.W), (face.H, face.W)))
        fL = f[:, ::-1]
        planL = Plan(faceL)
        planL.els = mirror_els(plan.els, face.w / 2.0)
        axesL = [((face.w - a[0], a[1]), (face.w - b[0], b[1]), s) for a, b, s in lay.get("asterism_axes", [])]
        resL, _ = run_checks(faceL, fL, planL, dict(lay, figure_elements=[], asterism_axes=axesL), "", (-t1, -t0),
                             reach[:, ::-1])
        resL["is_the_R_map_mirrored"] = True
        resL["face_differs_from_R_mirrored_px"] = int((faceL.face ^ face.face[:, ::-1]).sum())
        resL["canvas_differs_from_R_mirrored_px"] = int((faceL.canvas ^ face.canvas[:, ::-1]).sum())
        resL["figures_symmetric_about_own_axis"] = res["figures_symmetric_about_own_axis"]
        resL["all_pass"] = bool(resL["all_pass"] and res["all_pass"])
        stemL = "band_stars_" + cover + "_L"
        save_map(stemL, fL, faceL, out_dir)
        json.dump(meta(stemL, cover, faceL, "L", lay, resL, minutes, length, plan.els),
                  open(os.path.join(out_dir, stemL + ".json"), "w"), indent=1)
        rows.append(dict(stem=stemL, face=faceL, f=fL, lay=lay, res=resL, minutes=minutes, length=length,
                         img=shaded(faceL, fL)))
        allok &= resL["all_pass"]
        print("%-28s %5.1f x %4.1f mm  %-5s  the _R map mirrored; least wood %.2f; true roll %.3f; faces differ by %d px, canvases by %d px" % (
            stemL, faceL.w, faceL.h, "pass" if resL["all_pass"] else "FAIL", resL["least_wood_left_mm"],
            resL["nearest_cut_to_true_roll_start_mm"], resL["face_differs_from_R_mirrored_px"],
            resL["canvas_differs_from_R_mirrored_px"]))
    preview(rows, os.path.join(out_dir, "band_stars_preview.png"))
    print("%s in %.0f s" % ("ALL CHECKS PASS" if allok else "SOME CHECKS FAILED", time.time() - t_start))


if __name__ == "__main__":
    main()
