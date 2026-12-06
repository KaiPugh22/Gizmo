"""Star chart engraving for the headband's wooden band covers, as depth maps
only (nothing here talks to CAD). Run:

    ~/.local/share/crown-cad/bin/python -I graphics/engravings/band_stars.py

Writes, next to this file, band_stars_<cover>.png, _mask.png and .json for the
keystone and plate1, plate2 and plate1_short, R and L, and
band_stars_preview.png. README.md, "Band covers: stars", has the design, the
rules and the checks; the numbers below are pointers to it.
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

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)              # python -I leaves this folder off the path
import contours as C                  # noqa: E402
import depthmaps as DM                # noqa: E402  (cutter numbers, glyph helpers, shading)

_sp = importlib.util.spec_from_file_location("headband", os.path.join(HERE, "..", "headband", "headband.py"))
HB = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(HB)
STL_DIR = os.path.join(HERE, "..", "headband", "stl")

# ------------------------------------------------------------------ the face
PX = DM.PX                            # 0.05 mm a pixel, as every map here
BLACK = DM.MAX_DEPTH_WOOD             # 1.0 mm is black, as the plate maps
W_FACE = HB.BAND_T + HB.WOOD_T        # the outer face, out from the skin line
BOT = HB._cover_tb()[1]
KERF_TOP = BOT + HB.WOOD_KERF_LIP + HB.WOOD_KERF_W
FACE_TOL = 0.004                      # a vertex this close to W_FACE is on the face

# ------------------------------------------------------------------ the rules (README, "Band covers: stars")
ROLL_CLEAR = 0.8                      # cut to where a roll starts
CSK_CLEAR = 1.0                       # cut to a countersink's rim
CSK_CLEAR_PROUD = 1.5                 # ... where the leaning bolt's head stands proud
PROUD = {"plate1": (48.0, 62.0), "plate1_short": (48.0, 62.0)}
KERF_CLEAR = 1.0                      # cut above the kerf's top
LAND_MIN = 0.30                       # wood between cuts, at the surface: the rule
LAND_DRAWN = 0.35                     # ... and what the maps are drawn to: one pixel over it
MAX_D, MAX_D_FRAME = 0.60, 0.80
SLACK = 0.05
EPS = 0.002                           # deeper than this counts as cut

T2 = DM.T2                            # the only cutter: 30 deg V, 0.3 flat (README, "Band covers: stars", "Why one cutter")
TAN = math.tan(DM.V_HALF)


def hw(d):
    """Half the T2's groove width at the surface, at depth d."""
    return T2.width_at(d) / 2.0


# ------------------------------------------------------------------ depths (T2)
FRAME_D = 0.50                        # the frame line
BEAD_D, BEAD_R = 0.75, 0.25           # beads on it: a pocket this radius, this deep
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


class Face:
    """One cover's outer side, unrolled and seen from outside the head.

    x (mm) runs along the outer face's own arc (w = W_FACE), from the end
    furthest round the head on the left, so the forehead end is on the right
    for an _R cover. y (mm) is band z less z0. Pixel (row, col) has its
    centre at x = (col + 0.5) PX, y = h - (row + 0.5) PX, as depthmaps.Canvas.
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
        rn = _N(th.mean(1))
        radial = nrm[:, 0] * rn[:, 0] + nrm[:, 1] * rn[:, 1]
        self.s_ref = float(s.max()) + 0.5
        self.z0 = float(z.min()) - 0.5
        self.w = float(self.s_ref - s.min()) + 0.5
        self.h = float(z.max()) + 0.5 - self.z0
        self.W, self.H = int(round(self.w / PX)), int(round(self.h / PX))
        self.w, self.h = self.W * PX, self.H * PX
        out = radial > 0.05                       # the side seen from outside
        tri = np.stack([(self.s_ref - s) / PX - 0.5, (self.h - (z - self.z0)) / PX - 0.5], -1)
        self.deficit = raster_min(tri[out], (W_FACE - w)[out], self.H, self.W)
        self.silhouette = np.isfinite(self.deficit)
        self.face = self.deficit < FACE_TOL
        X, Y = self.mesh()
        lab, n = ndi.label(~self.face)
        edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        self.holes = []                           # (theta deg, mask, centre x, y)
        for k in range(1, n + 1):
            if k in edge:
                continue
            m = lab == k
            if m.sum() * PX * PX < 1.0:
                raise ValueError("%s: a %.3f mm2 gap in the face that is not a countersink" % (cover, m.sum() * PX * PX))
            cx, cy = float(X[m].mean()), float(Y[m].mean())
            tb = min(bolt_thetas, key=lambda t: abs(abs(math.degrees(theta_of(self.s_ref - cx))) - abs(t)))
            self.holes.append((tb, m, cx, cy))
        if len(self.holes) != len(bolt_thetas):
            raise ValueError("%s: %d countersinks found, %d bolts" % (cover, len(self.holes), len(bolt_thetas)))
        keep_off = self.face.copy()
        for (_t, m, _x, _y) in self.holes:
            keep_off |= m
        self.d_roll = ndi.distance_transform_edt(keep_off) * PX - PX / 2   # to a roll, the kerf or an end
        self.d_csk, self.csk_need = [], []
        for (tb, m, _x, _y) in self.holes:
            self.d_csk.append(ndi.distance_transform_edt(~m) * PX - PX / 2)
            base = cover[:-2] if cover.endswith(("_R", "_L")) else cover
            proud = any(abs(abs(tb) - p) < 0.5 for p in PROUD.get(base, ()))
            self.csk_need.append(CSK_CLEAR_PROUD if proud else CSK_CLEAR)
        self.y_kerf = KERF_TOP - self.z0
        ok = self.face & (self.d_roll >= ROLL_CLEAR) & (Y >= self.y_kerf + KERF_CLEAR)
        for d, need in zip(self.d_csk, self.csk_need):
            ok &= d >= need
        if symmetric:                             # the keystone: only what is canvas both sides
            ok &= ok[:, ::-1]
        self.canvas = ok
        self.d_canvas = ndi.distance_transform_edt(ok) * PX - PX / 2     # inside the canvas, to its edge

    def mesh(self):
        X = (np.arange(self.W) + 0.5) * PX
        Y = self.h - (np.arange(self.H) + 0.5) * PX
        return np.meshgrid(X, Y)

    def theta_at(self, x):
        return math.degrees(float(theta_of(self.s_ref - x)))


# =================================================================== the cutter
_R_FP = 0.15 + MAX_D_FRAME * TAN + PX          # the deepest cut's footprint radius, mm
_K = int(math.ceil(_R_FP / PX))
_KY, _KX = np.mgrid[-_K:_K + 1, -_K:_K + 1] * PX
_KR = np.hypot(_KX, _KY)
_FOOT = _KR <= _R_FP
_STRUCT = np.where(_FOOT, -T2.prof(_KR), 0.0)


def t2_open(f):
    """What the T2 can actually leave of a depth field f (mm, >= 0): the
    deepest it can go at each centre without cutting past f (an erosion by
    its profile), then everything it cuts from there (a dilation). Equal to f
    wherever f is a union of T2 cuts (README, "Band covers: stars", "Checks")."""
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


class Plan:
    """What is cut on one cover, in canvas mm. Every element is a T2 move:
    line   a polyline at one depth;
    pocket a polygon the tool's centre covers at one depth (a flat floor);
    plunge one plunge;
    vcarve a polygon carved to its own width, no deeper than d.
    tag says what it is for (frame, bead, tick, waypoint, figure, mark,
    asterism, chord, star)."""

    def __init__(self, face):
        self.face = face
        self.els = []

    def add(self, kind, tag, **kw):
        self.els.append(dict(kind=kind, tag=tag, **kw))

    def line(self, pts, d, tag):
        self.add("line", tag, pts=[tuple(map(float, p)) for p in pts], d=d)

    def pocket(self, poly, d, tag):
        self.add("pocket", tag, pts=[tuple(map(float, p)) for p in poly], d=d)

    def plunge(self, c, d, tag):
        self.add("plunge", tag, pts=[tuple(map(float, c))], d=d)

    def vcarve(self, poly, d, tag):
        self.add("vcarve", tag, pts=[tuple(map(float, p)) for p in poly], d=d)


def face_grid(face):
    """contours.Grid on the map's pixel centres; its rows run up, the map's down."""
    g = C.Grid(0.5 * PX, face.w - 0.5 * PX, 0.5 * PX, face.h - 0.5 * PX, PX)
    g.nx, g.ny = face.W, face.H
    g.xs, g.ys = g.x0 + PX * np.arange(g.nx), g.y0 + PX * np.arange(g.ny)
    return g


def poly_mask(face, poly):
    """Pixels (image rows) whose centre is inside poly, by an exact
    point-in-polygon test, so a mirrored polygon gives the mirrored mask."""
    P = np.asarray(poly, float)
    m = np.zeros((face.H, face.W), bool)
    c0, c1 = max(int(P[:, 0].min() / PX) - 1, 0), min(int(P[:, 0].max() / PX) + 2, face.W)
    r0, r1 = max(int((face.h - P[:, 1].max()) / PX) - 1, 0), min(int((face.h - P[:, 1].min()) / PX) + 2, face.H)
    if c1 <= c0 or r1 <= r0:
        return m
    Xc, Yc = np.meshgrid((np.arange(c0, c1) + 0.5) * PX, face.h - (np.arange(r0, r1) + 0.5) * PX)
    m[r0:r1, c0:c1] = C.inside(np.column_stack([Xc.ravel(), Yc.ravel()]), P).reshape(Xc.shape)
    return m


def render(face, els):
    """The depth field (mm, image rows) the elements cut, before the land rule."""
    grid = face_grid(face)
    f = np.zeros((face.H, face.W))
    groups = {}
    for e in els:
        if e["kind"] in ("line", "pocket", "plunge"):
            groups.setdefault(e["d"], []).append(e)
    for d, es in groups.items():
        lines = [e["pts"] for e in es if e["kind"] == "line"]
        lines += [e["pts"] * 2 for e in es if e["kind"] == "plunge"]
        lines += [e["pts"] + e["pts"][:1] for e in es if e["kind"] == "pocket"]
        r = C.seg_field(grid, lines, [], hw(d) + 2 * PX)[::-1]
        for e in es:
            if e["kind"] == "pocket":
                r[poly_mask(face, e["pts"])] = 0.0
        f = np.maximum(f, np.clip(d - T2.prof(r), 0.0, d))
    for e in els:
        if e["kind"] == "vcarve":
            m = poly_mask(face, e["pts"])
            delta = ndi.distance_transform_edt(m) * PX - PX / 2
            f = np.maximum(f, np.where(m, np.minimum(e["d"], np.maximum(delta, 0) / TAN), 0.0))
    return f


def land_rule(face, f, rounds=4):
    """Cut away every land narrower than LAND_DRAWN inside the canvas, to the
    depth of the cuts beside it as far as the T2 reaches, until none is left
    (README, "Band covers: stars", "Lands"). Returns the field and the area it added, mm2."""
    near = disc(0.8)
    added = 0.0
    for _ in range(rounds):
        uncut = (f < EPS) | ~face.face
        thin = narrower_than(uncut, LAND_DRAWN) & face.canvas
        if not thin.any():
            break
        added += thin.sum() * PX * PX
        g = ndi.grey_dilation(f, footprint=near)
        f = t2_open(np.where(thin, g, f))
    return f, added


# =================================================================== the frame
BEAD_FP = BEAD_R + hw(BEAD_D)                  # a bead's radius at the surface
FRAME_IN = BEAD_FP + SLACK                     # frame line in from the canvas edge
BEAD_PITCH = 2.4                               # beads along the frame, about this far apart
CORNER_TURN = 40.0                             # degrees: a turn this sharp gets a bead of its own


def frame_loop(face):
    """The frame's centre line: the canvas edge offset FRAME_IN inward, as one
    closed loop, counter-clockwise, smoothed between its corners. Returns the
    points and the indices of its corners."""
    grid = face_grid(face)
    loops = C.contour((FRAME_IN - face.d_canvas)[::-1], grid, 0.0)
    loop = max(loops, key=lambda l: abs(C.area(l)))
    if C.area(loop) < 0:
        loop = loop[::-1]
    loop = C.densify(C.simplify(loop, 0.004), 0.05)
    n = len(loop)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.vstack([loop, loop[:1]]), axis=0).T))])
    per = s[-1]

    def at(arc):
        return np.column_stack([np.interp(arc % per, s, np.append(loop[:, 0], loop[0, 0])),
                                np.interp(arc % per, s, np.append(loop[:, 1], loop[0, 1]))])
    a, b = at(s[:-1] - 0.4) - loop, at(s[:-1] + 0.4) - loop
    ang = np.degrees(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], -(a[:, 0] * b[:, 0] + a[:, 1] * b[:, 1])))
    turn = np.abs(ang)
    corners = [i for i in range(n) if turn[i] > CORNER_TURN and turn[i] >= turn[i - 1] and turn[i] >= turn[(i + 1) % n]]
    keep = []                                    # one corner per sharp turn
    for i in corners:
        if not keep or s[i] - s[keep[-1]] > 0.6:
            keep.append(i)
    if len(keep) > 1 and per - s[keep[-1]] + s[keep[0]] < 0.6:
        keep.pop()
    # smooth each run between corners, its ends held
    out = loop.copy()
    cuts = keep if keep else [0]
    for k, i0 in enumerate(cuts):
        i1 = cuts[(k + 1) % len(cuts)] if len(cuts) > 1 else i0 + n
        idx = np.arange(i0, i1 + (n if i1 <= i0 else 0) + 1) % n
        seg = loop[idx]
        if len(seg) > 9:
            sm = seg.copy()
            for _ in range(3):
                sm[1:-1] = (sm[:-2] + 2 * sm[1:-1] + sm[2:]) / 4
            out[idx[1:-1]] = sm[1:-1]
    return out, keep


def beads_on(runs, close_end=False):
    """Bead centres along runs of the frame (corner to corner): one at each
    run's start and evenly along it, about BEAD_PITCH apart; with close_end,
    one at the last run's end too."""
    out = []
    for seg in runs:
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(seg, axis=0).T))])
        m = max(1, int(round(s[-1] / BEAD_PITCH)))
        for j in range(m):
            t = s[-1] * j / m
            out.append((float(np.interp(t, s, seg[:, 0])), float(np.interp(t, s, seg[:, 1]))))
    if close_end:
        out.append(tuple(map(float, runs[-1][-1])))
    return out


def loop_runs(loop, corners):
    """A closed loop cut at its corners into runs, each with both ends."""
    n = len(loop)
    cuts = corners if corners else [0]
    runs = []
    for k, i0 in enumerate(cuts):
        i1 = cuts[(k + 1) % len(cuts)] if len(cuts) > 1 else i0 + n
        runs.append(loop[np.arange(i0, i1 + (n if i1 <= i0 else 0) + 1) % n])
    return runs


def symmetric_frame(loop, corners, xc):
    """The keystone's frame made exactly symmetric: the loop's left half, from
    where it crosses x = xc at the top to where it crosses at the arch's
    crown, mirrored. Returns the loop and the bead centres."""
    n = len(loop)
    side = loop[:, 0] - xc
    cross = [i for i in range(n) if (side[i] >= 0) != (side[(i + 1) % n] >= 0)]
    if len(cross) != 2:
        raise ValueError("the keystone's frame crosses its centre line %d times, not twice" % len(cross))

    def at(i):
        a, b = loop[i], loop[(i + 1) % n]
        t = (xc - a[0]) / (b[0] - a[0])
        return np.array([xc, a[1] + t * (b[1] - a[1])])
    # walk counter-clockwise from the crossing into the left half to the other
    i0 = next(i for i in cross if side[(i + 1) % n] < 0)
    i1 = next(i for i in cross if i != i0)
    idx = np.arange(i0 + 1, i1 + (n if i1 < i0 else 0) + 1) % n
    half = np.vstack([at(i0), loop[idx], at(i1)])
    cs = [k + 1 for k, i in enumerate(idx) if i in set(corners)]
    cuts = [0] + cs + [len(half) - 1]
    runs = [half[a:b + 1] for a, b in zip(cuts[:-1], cuts[1:])]
    beads = beads_on(runs, close_end=True)
    beads += [(2 * xc - x, y) for (x, y) in beads if x < xc - 1e-6]
    mir = half[::-1].copy()
    mir[:, 0] = 2 * xc - mir[:, 0]
    return np.vstack([half, mir[1:-1]]), beads


# =================================================================== the pivots
TICK_STEP = 15.0                               # degrees between ticks
TICK_SPAN = 45.0                               # ticks run this far either side of straight up
TICK_SHORT, TICK_LONG = 0.6, 1.0               # tick lengths; long every third
TICK_D = CHORD_D


def pivot_ticks(plan, cx, cy, r_arch):
    """A graduated arc over a bolt, like a planisphere's rim round its pivot:
    radial ticks outside the frame's arch (README, "Band covers: stars", "The idea")."""
    r0 = r_arch + BEAD_FP + LAND_DRAWN + hw(TICK_D) + SLACK
    k = int(round(TICK_SPAN / TICK_STEP))
    tips = []
    for i in range(-k, k + 1):
        a = math.radians(90.0 + i * TICK_STEP)
        ln = TICK_LONG if i % 3 == 0 else TICK_SHORT
        tip = (cx + (r0 + ln) * math.cos(a), cy + (r0 + ln) * math.sin(a))
        plan.line([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), tip], TICK_D, "tick")
        if abs(i) == k:
            tips.append(tip)
    return r0 + TICK_LONG + hw(TICK_D), tips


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
            plan.vcarve([(x - uy * b, y + ux * b), (x + ux * L, y + uy * L), (x + uy * b, y - ux * b)], SPIKE_D, "mark")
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
    plan.vcarve(DM.star4(cx, cy, R, rin), d, tag)


MARK_R = {"cups": RING_C + hw(RING_D), "pentacles": SOLID_R + hw(SOLID_D), "swords": 0.45, "wands": hw(FIG_D)}


def min_R(suit, n):
    """The smallest points' radius at which a figure stays a drawing: its
    neighbouring marks LAND_DRAWN apart and more, and a stepped star (k > 1)
    big enough that its crossings do not close up (README, "Band covers: stars", "Constellations")."""
    r = (2 * MARK_R[suit] + LAND_DRAWN + 0.3) / (2 * math.sin(math.pi / n))
    return max(r, 0.35 * n if STEP[n] > 1 else 0.0, 1.2)


# =================================================================== layout
GAP_FIG = 0.9                                  # a figure's cuts to anything else's, at the surface
GAP_CHORD = LAND_DRAWN + 0.15                  # where a chord stops short of a mark: wood between, at the surface
GAP_STAR = 0.55                                # a small star's cut to anything else's
STAR_SPACING = 1.5                             # small stars at least this far apart, centre to centre
CHORD_MIN = 0.9                                # a chord shorter than this is left out
CHORD_END = 3.2                                # ... and one that stops further than this from its point
AST_STEP = (3.6, 3.3, 3.0, 2.7)                # an asterism's stars apart, tried in turn
WP_RMAX = 1.7                                  # a waypoint star's largest radius


def footprint(face, els):
    return render(face, els) > EPS


def free_dist(face, occupied, gap):
    """Distance (mm) from each canvas pixel to the nearest place a cut may not
    reach: off the canvas or within gap of something already cut."""
    d_occ = ndi.distance_transform_edt(~occupied) * PX
    free = face.canvas & (d_occ >= gap)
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


def solve_R(suit, room, rmax):
    """The largest points' radius whose figure fits in a disc of radius room."""
    R = rmax
    while R > 0.8 and R + extent(suit, R) > room:
        R -= 0.02
    return R


# =================================================================== the covers
# Per cover: the constellations (suit, points, search window in canvas mm,
# largest radius); the pivots that get a star over their ticks (wp<i> is over
# the i-th countersink, counted from the left); the chain of chords through
# figures (f<k>) and those stars; asterisms; the small stars' seed.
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
    "plate1_short": dict(chain=["f0", "wp1", "f1"],
                         figs=[("wands", 7, (20.0, 28.5, 10.0, 19.0), 4.2), ("cups", 6, (41.0, 49.0, 6.0, 18.0), 3.0)],
                         asterisms=[(1.5, 7.5, 5.5, 18.0)],
                         waypoints=[1], seed=404),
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


def design(face, spec):
    """Every element on one cover. Returns the plan and a layout record."""
    plan = Plan(face)
    lay = dict(figures=[], waypoints=[], chords=0, stars={}, pivots=[])
    xc = face.w / 2.0 if spec.get("mirror") else None
    loop, corners = frame_loop(face)
    if xc is not None:
        loop, beads = symmetric_frame(loop, corners, xc)
    else:
        beads = beads_on(loop_runs(loop, corners))
    plan.line([tuple(p) for p in loop] + [tuple(loop[0])], FRAME_D, "frame")
    for b in beads:
        plan.pocket(DM.circ(b[0], b[1], BEAD_R, 16)[:-1], BEAD_D, "bead")
    lay["beads"] = len(beads)
    piv = []
    for (tb, m, cx, cy) in face.holes:
        if xc is not None:                       # on the centre line exactly (it is within a pixel)
            cx = xc
        r_arch = float(np.hypot(loop[:, 0] - cx, loop[:, 1] - cy).min())
        r_out, tips = pivot_ticks(plan, cx, cy, r_arch)
        piv.append((cx, cy, r_out, tips))
        lay["pivots"].append(dict(theta=tb, centre=[round(cx, 3), round(cy, 3)], arch_r=round(r_arch, 3),
                                  ticks_to_r=round(r_out, 3)))
    half = Plan(face)           # the keystone's left half, mirrored at the end; on a plate, everything else

    def all_els():
        return plan.els + half.els + (mirror_els(half.els, xc) if xc is not None else [])

    # waypoint stars: over each pivot, in the room left above its ticks
    dfree = free_dist(face, footprint(face, all_els()), GAP_STAR)
    wps = {}
    for i in spec.get("waypoints", []):
        cx, cy, r_out, tips = piv[i]
        hx = PX / 2 if xc is not None else 0.6   # on the keystone, on its centre line
        x, y, room = best_centre(face, dfree, (cx - hx, cx + hx, cy + r_out, face.h), WP_RMAX)
        x = cx if xc is not None else x
        R = room - SLACK
        if R >= 0.8:                              # a star at the arc's crown
            star4(plan, x, y, R, STAR4_D, "waypoint", 0.40)
            wps["wp%d" % i] = [(x, y)]
            lay["waypoints"].append(dict(centre=[round(x, 3), round(y, 3)], star="four-point star R %.2f" % R))
        elif room >= 0.15 + hw(STAR_D[2]) + SLACK:
            plan.pocket(DM.circ(x, y, 0.15, 12)[:-1], STAR_D[2], "waypoint")
            wps["wp%d" % i] = [(x, y)]
            lay["waypoints"].append(dict(centre=[round(x, 3), round(y, 3)], star="bright dot"))
        elif tips:                                # no room over the ticks: the chain meets the end ticks
            wps["wp%d" % i] = tips
            lay["waypoints"].append(dict(pivot_x=round(cx, 3), star="none: the chords meet the arc's end ticks"))
        else:
            lay["waypoints"].append(dict(pivot_x=round(cx, 3), star="none: no room"))
    # constellations, in order, each kept GAP_FIG off everything placed
    figs = {}
    for k, (suit, n0, win, rmax) in enumerate(spec["figs"]):
        dfree = free_dist(face, footprint(face, all_els()), GAP_FIG)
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

        def room_at(px, py):
            c = np.clip((px / PX).astype(int), 0, face.W - 1)
            r = np.clip(((face.h - py) / PX).astype(int), 0, face.H - 1)
            return dfree[r, c]
        best = None
        for step in AST_STEP:                    # the column whose tightest star has the most room
            gx, gy = np.meshgrid(np.arange(x0, x1, 0.1), np.arange(y0 + step, y1 - step, 0.1))
            gx, gy = gx.ravel(), gy.ravel()
            if not len(gx):
                continue
            rm = np.minimum.reduce([room_at(gx - 0.25, gy - step), room_at(gx + 0.5, gy), room_at(gx - 0.25, gy + step)])
            j = int(np.argmax(rm))
            if rm[j] >= r_star + SLACK:
                best = (gx[j], gy[j], step)
                break
        if best is None:
            lay.setdefault("asterisms", []).append(dict(skipped="no room in %s" % (win,)))
            continue
        x, y, step = best
        pts = [(x - 0.25, y - step), (x + 0.5, y), (x - 0.25, y + step)]
        names = []
        for i, (px, py) in enumerate(pts):
            half.pocket(DM.circ(px, py, 0.15, 12)[:-1], STAR_D[2], "asterism")
            figs["a%d_%d" % (k, i)] = [(px, py)]
            names.append("a%d_%d" % (k, i))
        chains.append(names)
        lay.setdefault("asterisms", []).append(dict(stars=[[round(px, 3), round(py, 3)] for (px, py) in pts], step=step))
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
    # small stars, seeded, in what is left
    d_occ = ndi.distance_transform_edt(~footprint(face, plan.els)) * PX
    rng = Rng(spec["seed"])
    placed = []
    want = int(face.canvas.sum() * PX * PX / STAR_DENSITY / (2 if xc is not None else 1))
    counts = {}
    tries = 0

    def room_ok(x, y, rr):
        c, r_ = int(x / PX), int((face.h - y) / PX)
        return (0 <= c < face.W and 0 <= r_ < face.H and face.d_canvas[r_, c] >= rr + SLACK and
                d_occ[r_, c] >= rr + GAP_STAR)
    while len(placed) < want and tries < want * 80:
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
        placed.append((x, y, rr))
        key = "%s %.2f" % (kind, d)
        counts[key] = counts.get(key, 0) + (2 if xc is not None else 1)
        for sx in ([x, 2 * xc - x] if xc is not None else [x]):
            if kind == "star4":
                star4(plan, sx, y, rr, d, "star")
            elif kind == "pocket":
                plan.pocket(DM.circ(sx, y, 0.15, 12)[:-1], d, "star")
            else:
                plan.plunge((sx, y), d, "star")
    lay["stars"] = counts
    return plan, lay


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


def tilt_deg(face, t0, t1, cols):
    """Largest angle between the face's normal and the milling axis d
    (headband.cover_axes) over the given pixel columns."""
    e, d = HB.cover_axes(t0, t1)
    th = theta_of(face.s_ref - (cols + 0.5) * PX)
    n = _N(th)
    return float(np.degrees(np.arccos(np.clip(n[:, 0] * d[0] + n[:, 1] * d[1], -1, 1))).max())


def run_checks(face, f, f_pre, plan, lay, sym, t01):
    X, Y = face.mesh()
    cut = f > EPS
    frame = footprint(face, [e for e in plan.els if e["tag"] in ("frame", "bead")])
    uncut = ~cut | ~face.face

    def narrow(m, dd):
        thin = narrower_than(m, dd)
        lab, n = ndi.label(thin, structure=np.ones((3, 3)))
        big = int(np.bincount(lab.ravel())[1:].max()) if n else 0
        return {"area_mm2": round(float(thin.sum() * PX * PX), 4), "largest_patch_px": big}
    land = {"%.2f" % dd: narrow(uncut, dd) for dd in (LAND_MIN - PX, LAND_MIN, LAND_DRAWN)}
    tip = T2.width_at(0.0)                       # anything the 0.3 flat tip cannot fit
    narrow_cut = {"%.2f" % dd: narrow(cut, dd) for dd in (tip - PX, tip)}
    cols = np.flatnonzero(cut.any(0))
    tilt = tilt_deg(face, *t01, cols)
    widest = T2.width_at(MAX_D_FRAME)
    res = {
        "cut_outside_canvas_px": int((cut & ~face.canvas).sum()),
        "nearest_cut_to_roll_start_mm": round(float(face.d_roll[cut].min()), 3), "roll_required_mm": ROLL_CLEAR,
        "nearest_cut_to_countersink_rim_mm": [round(float(d[cut].min()), 3) for d in face.d_csk],
        "countersink_required_mm": face.csk_need,
        "nearest_cut_above_kerf_top_mm": round(float(Y[cut].min() - face.y_kerf), 3), "kerf_required_mm": KERF_CLEAR,
        "land_narrower_than_mm": land,
        "land_rule_cut_away_mm2": round(lay["land_added"], 3),
        "cut_narrower_than_mm": narrow_cut,
        "map_minus_its_T2_opening_max_mm": round(float((f - t2_open(f)).max()), 4),
        "last_opening_shaved_max_mm": round(float((f_pre - f).max()), 4),
        "deepest_mm": round(float(f.max()), 3),
        "deepest_off_frame_mm": round(float(f[~frame].max()), 3), "limit_mm": MAX_D,
        "deepest_on_frame_mm": round(float(f[frame].max()), 3), "frame_limit_mm": MAX_D_FRAME,
        "face_tilt_to_milling_axis_max_deg": round(tilt, 2),
        "widest_groove_widening_on_tilt_mm": round(widest * (1 / math.cos(math.radians(tilt)) - 1), 3),
    }
    if sym == "mirror":
        dif = np.abs(f - f[:, ::-1])
        res["mirror_about_centre_max_mm"] = round(float(dif.max()), 4)
        res["mirror_about_centre_area_over_0.01_mm2"] = round(float((dif > 0.01).sum() * PX * PX), 4)
    res["figures_symmetric_about_own_axis"] = all(same_els(els, mirror_els(els, x)) for (els, x) in lay["figure_elements"])
    ok = (res["cut_outside_canvas_px"] == 0 and res["nearest_cut_to_roll_start_mm"] >= ROLL_CLEAR - 1e-9 and
          all(a >= b - 1e-9 for a, b in zip(res["nearest_cut_to_countersink_rim_mm"], face.csk_need)) and
          res["nearest_cut_above_kerf_top_mm"] >= KERF_CLEAR - 1e-9 and
          land["%.2f" % (LAND_MIN - PX)]["area_mm2"] == 0 and land["%.2f" % LAND_MIN]["largest_patch_px"] <= PIXEL_PATCH and
          narrow_cut["%.2f" % tip]["largest_patch_px"] <= PIXEL_PATCH and
          res["map_minus_its_T2_opening_max_mm"] <= 1e-9 and
          res["deepest_off_frame_mm"] <= MAX_D + 1e-9 and res["deepest_on_frame_mm"] <= MAX_D_FRAME + 1e-9 and
          res["figures_symmetric_about_own_axis"] and (sym != "mirror" or res["mirror_about_centre_max_mm"] <= 1e-6))
    res["all_pass"] = bool(ok)
    return res


# =================================================================== machine time
def cut_time(els):
    """Minutes for the T2 to cut every element: the strokes at FEED, a plunge
    and a retract each, and rapids between them in nearest-first order
    (README, "Band covers: stars", "Cut time"). Also the groove length, mm."""
    length, moves, starts = 0.0, 0, []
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
    return length / FEED + moves + rapid / RAPID, length


# =================================================================== output
def covers():
    """{cover: (mirrored pair, bolt thetas, t0, t1)} from headband.wood_covers."""
    out = {}
    for keep in (True, False):
        for t0, t1, ts, nm, mir, _ends in HB.wood_covers(keep, with_ends=True):
            tag = nm if keep or nm == "keystone" else nm + "_short"
            out.setdefault(tag, (mir, [HB._arm_theta(t) for t in ts], t0, t1))
    return out


def save_map(stem, f, face):
    v = np.where(face.face, np.round(65535 * (1 - np.clip(f, 0, BLACK) / BLACK)), 65535).astype(np.uint16)
    Image.fromarray(v).save(os.path.join(HERE, stem + ".png"))
    Image.fromarray((face.face * 255).astype(np.uint8)).save(os.path.join(HERE, stem + "_mask.png"))


def layout_record(lay, w=None):
    """The layout for the JSON, mirrored to x -> w - x for an _L cover."""
    fx = (lambda x: round(w - x, 3)) if w is not None else (lambda x: x)
    out = {}
    for k in ("figures", "waypoints", "pivots", "asterisms"):
        rows = []
        for r in lay.get(k, []):
            r = dict(r)
            for c in ("centre",):
                if c in r:
                    r[c] = [fx(r[c][0]), r[c][1]]
            if "stars" in r:
                r["stars"] = [[fx(a), b] for a, b in r["stars"]]
            for c in ("pivot_x",):
                if c in r:
                    r[c] = fx(r[c])
            rows.append(r)
        out[k] = rows
    out["chords"], out["beads"], out["small_stars"] = lay["chords"], lay["beads"], lay["stars"]
    return out


def meta(stem, cover, face, side, lay, res, minutes, length, els):
    w = face.w if side == "L" else None
    x0_theta = face.theta_at(0.0)
    depths = sorted({round(e["d"], 3) for e in els})
    return {
        "part": "wood_" + stem.split("band_stars_")[1], "design": "stars (a star chart)", "family": "band_cover",
        "mm_per_pixel": PX, "pixels": [face.W, face.H], "size_mm": [round(face.w, 2), round(face.h, 2)],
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
        "canvas_rules_mm": {"roll": ROLL_CLEAR, "countersink": CSK_CLEAR, "countersink_proud_head": CSK_CLEAR_PROUD,
                            "kerf_top": KERF_CLEAR, "land": LAND_MIN, "land_drawn": LAND_DRAWN,
                            "max_depth": MAX_D, "max_depth_frame": MAX_D_FRAME},
        "layout": layout_record(lay, w),
        "cut_time_min": round(minutes, 1), "groove_length_mm": round(length, 0),
        "cut_time_assumes": "T2 strokes at %d mm/min, plunge %d, rapid %d, %.1f mm retract over the surface, %.1f s a stroke; "
                            "no tool change, no air cuts beyond the rapids" % (FEED, PLUNGE, RAPID, CLEAR, SETTLE),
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
    dr.text((pad, 20), "Band covers, design family 'stars': a star chart. Depth maps hill-shaded on each cover's outer side.",
            font=f1, fill=(235, 220, 170))
    dr.text((pad, 68), "One cutter, T2 (30 deg V, 0.3 flat). Frame 0.50 deep with beads to 0.75; constellations 0.35; rings and rays 0.25; "
            "chords and graduations 0.20; small stars 0.20 to 0.60. Depth maps only: nothing is cut.", font=f2, fill=(190, 194, 205))
    dr.text((pad, 100), "Kept clear: 0.8 of every roll, 1.0 of a countersink (1.5 where the head stands proud, plate1 and plate1_short), "
            "1.0 above the kerf. Lands 0.30 or more.", font=f2, fill=(190, 194, 205))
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
            dr.text((x, yy), "%s   %.1f x %.1f mm   %s" % (k.replace("band_stars_", ""), r["face"].w, r["face"].h,
                                                          "checks pass" if r["res"]["all_pass"] else "CHECKS FAIL"),
                    font=f2, fill=(230, 230, 235) if r["res"]["all_pass"] else (255, 90, 90))
            figs = ", ".join("%s %d (R %.1f)" % (fg["suit"], fg["points"], fg["R"]) for fg in r["lay"]["figures"] if "R" in fg)
            dr.text((x, yy + 30), "%s; %d beads, %d chords, %d small stars" % (
                figs, r["lay"]["beads"], r["lay"]["chords"], sum(r["lay"]["stars"].values())), font=f3, fill=(160, 166, 180))
            dr.text((x, yy + 54), "deepest %.2f (frame), %.2f elsewhere; %.0f mm of groove; about %.0f min on the Z1" % (
                r["res"]["deepest_on_frame_mm"], r["res"]["deepest_off_frame_mm"], r["length"], r["minutes"]),
                font=f3, fill=(160, 166, 180))
            x += r["img"].width + pad
        y += max(by[k]["img"].height for k in row) + 110 + pad
    img.save(path)


# =================================================================== main
def main():
    t_start = time.time()
    rows, allok = [], True
    for cover, (mir, bolts, t0, t1) in covers().items():
        spec = SPECS[cover]
        sideR = "_R" if mir else ""
        face = Face(cover + sideR, "wood_" + cover + sideR, bolts, symmetric=not mir)
        plan, lay = design(face, spec)
        f_pre, lay["land_added"] = land_rule(face, render(face, plan.els))
        f = t2_open(f_pre)
        res = run_checks(face, f, f_pre, plan, lay, "mirror" if not mir else "", (t0, t1))
        minutes, length = cut_time(plan.els)
        stem = "band_stars_" + cover + sideR
        save_map(stem, f, face)
        json.dump(meta(stem, cover, face, "R" if mir else "", lay, res, minutes, length, plan.els),
                  open(os.path.join(HERE, stem + ".json"), "w"), indent=1)
        rows.append(dict(stem=stem, face=face, f=f, lay=lay, res=res, minutes=minutes, length=length, img=shaded(face, f)))
        allok &= res["all_pass"]
        print("%-28s %5.1f x %4.1f mm  %-5s  deepest %.2f / %.2f  lands<0.30 %.4f  %4.1f min  %s" % (
            stem, face.w, face.h, "pass" if res["all_pass"] else "FAIL", res["deepest_off_frame_mm"],
            res["deepest_on_frame_mm"], res["land_narrower_than_mm"]["%.2f" % LAND_MIN]["area_mm2"], minutes,
            ", ".join("%s %d" % (g["suit"], g["points"]) for g in lay["figures"] if "R" in g)))
        if not mir:
            continue
        # the _L cover: the _R map mirrored, checked against the _L STL's own face
        faceL = Face(cover + "_L", "wood_" + cover + "_L", [-b for b in bolts])
        if (faceL.H, faceL.W) != (face.H, face.W):
            raise ValueError("%s: the _L face is %s px, the _R %s" % (cover, (faceL.H, faceL.W), (face.H, face.W)))
        fL = f[:, ::-1]
        planL = Plan(faceL)
        planL.els = mirror_els(plan.els, face.w / 2.0)
        resL = run_checks(faceL, fL, f_pre[:, ::-1], planL, dict(lay, figure_elements=[]), "", (-t1, -t0))
        resL["is_the_R_map_mirrored"] = True
        resL["face_differs_from_R_mirrored_px"] = int((faceL.face ^ face.face[:, ::-1]).sum())
        resL["canvas_differs_from_R_mirrored_px"] = int((faceL.canvas ^ face.canvas[:, ::-1]).sum())
        resL["figures_symmetric_about_own_axis"] = res["figures_symmetric_about_own_axis"]
        resL["all_pass"] = bool(resL["all_pass"] and res["all_pass"])
        stemL = "band_stars_" + cover + "_L"
        save_map(stemL, fL, faceL)
        json.dump(meta(stemL, cover, faceL, "L", lay, resL, minutes, length, plan.els),
                  open(os.path.join(HERE, stemL + ".json"), "w"), indent=1)
        rows.append(dict(stem=stemL, face=faceL, f=fL, lay=lay, res=resL, minutes=minutes, length=length,
                         img=shaded(faceL, fL)))
        allok &= resL["all_pass"]
        print("%-28s %5.1f x %4.1f mm  %-5s  the _R map mirrored; faces differ by %d px, canvases by %d px" % (
            stemL, faceL.w, faceL.h, "pass" if resL["all_pass"] else "FAIL",
            resL["face_differs_from_R_mirrored_px"], resL["canvas_differs_from_R_mirrored_px"]))
    preview(rows, os.path.join(HERE, "band_stars_preview.png"))
    print("%s in %.0f s" % ("ALL CHECKS PASS" if allok else "SOME CHECKS FAILED", time.time() - t_start))


if __name__ == "__main__":
    main()
