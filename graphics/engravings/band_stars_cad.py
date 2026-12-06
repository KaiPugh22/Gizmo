"""Cut the borderless star chart into the seven band covers' CAD. Run after
headband.py, band_stars.py and band_stars_strokes.py:

    ~/.local/share/crown-cad/bin/python -I -B graphics/engravings/band_stars_cad.py [cover ...]

Reads band_stars_strokes.json (the T2 moves), the depth maps band_stars_<cover>.png
and the blanks from headband.wood_cover_parts(). Writes, for each cover,
headband/stl/engraved/wood_<cover>.stl, headband/step/engraved/wood_<cover>.step,
band_stars_cad_<cover>.json (the checks) and band_stars_cad_check.png. The
blanks in headband/stl/ are not touched. README.md, "Band covers: stars in
CAD", has the route, the checks and what is approximated.
"""
import importlib.util
import json
import math
import os
import struct
import sys
import tempfile
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
MECH = os.path.normpath(os.path.join(HERE, "..", "..", "hardware", "cad"))
HB_DIR = os.path.join(MECH, "headband")
STL_DIR = os.path.join(HB_DIR, "stl")
OUT_STL = os.path.join(STL_DIR, "engraved")
OUT_STEP = os.path.join(HB_DIR, "step", "engraved")
STROKES = os.path.join(HERE, "band_stars_strokes.json")
sys.path.insert(0, HERE)

from build123d import (Axis, Edge, Face, Kind, Pos, Side, Solid, Vector, Wire, export_step, export_stl,  # noqa: E402
                       extrude, import_step, revolve)
from build123d.topology import Shape  # noqa: E402
from OCP.BRep import BRep_Builder, BRep_Tool  # noqa: E402
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeSolid,  # noqa: E402
                                BRepBuilderAPI_Sewing)
from OCP.BRepClass3d import BRepClass3d_SolidClassifier  # noqa: E402
from OCP.BRepLib import BRepLib  # noqa: E402
from OCP.BRepMesh import BRepMesh_IncrementalMesh  # noqa: E402
from OCP.StlAPI import StlAPI_Writer  # noqa: E402
from OCP.TopAbs import TopAbs_IN, TopAbs_ON  # noqa: E402
from OCP.collections import Array1_double, Array1_int  # noqa: E402
from OCP.gp import gp_Pnt  # noqa: E402
from OCP.LocOpe import LocOpe_DPrism  # noqa: E402
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain  # noqa: E402
from OCP.TopLoc import TopLoc_Location  # noqa: E402
from OCP.TopoDS import TopoDS  # noqa: E402

# ------------------------------------------------------------------ the tool and the build (README, "Band covers: stars in CAD")
TAN = math.tan(math.radians(15.0))
C15 = math.cos(math.radians(15.0))
TIP = 0.15                     # T2's flat, radius
H_TOP = 0.2                    # every tool runs this far up past the face
FUZZY = 1e-5                   # the booleans' fuzzy value
WRAP_H = 0.2                   # the flat build's NURBS are refined to spans this long before they are bent onto the face
WRAP_DEG = 2
HULL_N = 64                    # a V-carve's tool hull: the T2's circles as 64-gons, round the outside
HULL_GROW = 1.001              # ... grown by this (README, "Band covers: stars in CAD", "The build: B-rep")
ADD_EPS = 0.002                # a fill pocket or edge move that adds less than this anywhere is left out
VC_PATH_TOL = 0.002            # a V-carve's tool path, as the CAD cuts it, follows the JSON's depths to this
STL_TOLS = (0.004, 0.0035, 0.003, 0.0025, 0.002, 0.0015)   # the engraved STLs' absolute deflections (mm), tried in turn ...
STL_LIMIT = 0.005              # ... until every triangle lies this close to its surface (README, "Band covers: stars in CAD", "The build: B-rep")
STL_ANG = 0.5                  # rad
STL_MINSIZES = (0.02, None)    # at each deflection, the mesher's shortest triangle edge first 0.02, then its own (README, "Band covers: stars in CAD", "The build: B-rep")
EPS = 0.005                    # deeper than this is cut (the footprint)
FLAT_R = 2                     # pixels: a map pixel is surface or floor if the map is flat this far round it
FLAT_TOL = 2e-5                # ... to this (the PNG's 16 bits are 1.5e-5 mm)
SKIN_MIN = 1.2


def volume(shape):
    """A solid's volume, integrated to a relative 1e-8 (README, "Band covers: stars in CAD", check c)."""
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape.wrapped, p, 1e-8, True)
    return p.Mass()


def step_round_trip(shape, name):
    """The shape written to STEP and read back (temp file)."""
    p = os.path.join(tempfile.gettempdir(), "band_stars_cad_blank_check", name + ".step")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    export_step(shape, p, timestamp="2026-12-02T00:00:00")
    return import_step(p).solids()[0]


def prof(r):
    return np.maximum(np.asarray(r, float) - TIP, 0.0) / TAN


# =================================================================== the map and band frame
class Frame:
    """A cover's map frame from the JSON: map (x, y, height above the face)
    to band frame, and back. Built from the frame's numbers alone, the same
    way band_stars.py builds it."""

    def __init__(self, fr):
        self.s_ref, self.z0 = fr["s_ref_mm"], fr["z0_mm"]
        self.A, self.B, self.WF = fr["head_a_mm"], fr["head_b_mm"], fr["w_face_mm"]
        self.W, self.H = fr["pixels"]
        self.px, self.w, self.h = fr["px_mm"], fr["w_mm"], fr["h_mm"]
        tt = np.radians(np.linspace(-130.0, 130.0, 520001))
        pp = self.E(tt) + self.WF * self.N(tt)
        ss = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pp, axis=0), axis=1))])
        ss -= np.interp(0.0, tt, ss)
        self.tt, self.ss = tt, ss

    def E(self, t):
        return np.stack([self.A * np.sin(t), self.B * np.cos(t)], -1)

    def N(self, t):
        v = np.stack([self.B * np.sin(t), self.A * np.cos(t)], -1)
        return v / np.linalg.norm(v, axis=-1, keepdims=True)

    def T(self, t):
        v = np.stack([self.A * np.cos(t), -self.B * np.sin(t)], -1)
        return v / np.linalg.norm(v, axis=-1, keepdims=True)

    def theta(self, x):
        return np.interp(self.s_ref - np.asarray(x, float), self.ss, self.tt)

    def phi(self, P):
        """(n x 3) map x, y, height above the face -> band frame."""
        P = np.asarray(P, float).reshape(-1, 3)
        t = self.theta(P[:, 0])
        xy = self.E(t) + (self.WF + P[:, 2])[:, None] * self.N(t)
        return np.column_stack([xy, P[:, 1] + self.z0])

    def to_map(self, V):
        """(n x 3) band frame -> map x, y, depth under the face."""
        V = np.asarray(V, float).reshape(-1, 3)
        P = V[:, :2]
        t0 = np.arctan2(P[:, 0] / self.A, P[:, 1] / self.B)
        a, b = t0 - 0.3, t0 + 0.3
        g = lambda t: ((P - self.E(t)) * self.T(t)).sum(-1)
        ga = g(a)
        for _ in range(56):
            m = (a + b) / 2
            gm = g(m)
            same = (ga > 0) == (gm > 0)
            a, ga, b = np.where(same, m, a), np.where(same, gm, ga), np.where(same, b, m)
        t = (a + b) / 2
        w = ((P - self.E(t)) * self.N(t)).sum(-1)
        return np.column_stack([self.s_ref - np.interp(t, self.tt, self.ss), V[:, 2] - self.z0, self.WF - w])

    def curvature(self, x):
        """1 / radius of the outer face along the band at map x (convex: +)."""
        t = self.theta(x)
        kE = self.A * self.B / (self.A ** 2 * np.cos(t) ** 2 + self.B ** 2 * np.sin(t) ** 2) ** 1.5
        return kE / (1.0 + self.WF * kE)

    def mesh(self):
        X = (np.arange(self.W) + 0.5) * self.px
        Y = self.h - (np.arange(self.H) + 0.5) * self.px
        return np.meshgrid(X, Y)


# =================================================================== 2D helpers
def area2(p):
    p = np.asarray(p, float)
    return float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])) / 2.0


def ccw(p):
    p = np.asarray(p, float)
    return p if area2(p) > 0 else p[::-1]


def inside(pts, poly):
    pts, poly = np.atleast_2d(pts), np.asarray(poly)
    x, y = pts[:, 0][:, None], pts[:, 1][:, None]
    x0, y0 = poly[:, 0][None, :], poly[:, 1][None, :]
    x1, y1 = np.roll(poly[:, 0], -1)[None, :], np.roll(poly[:, 1], -1)[None, :]
    cond = (y0 > y) != (y1 > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
    return (np.sum(cond & (x < xi), axis=1) % 2) == 1


def seg_dist(X, Y, pts, closed=False):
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


def self_crossings(poly):
    p = np.asarray(poly, float)
    a, b = p, np.roll(p, -1, axis=0)
    n = len(p)

    def orient(p_, q_, r_):
        return (q_[..., 0] - p_[..., 0]) * (r_[..., 1] - p_[..., 1]) - (q_[..., 1] - p_[..., 1]) * (r_[..., 0] - p_[..., 0])
    A1, B1, A2, B2 = a[:, None, :], b[:, None, :], a[None, :, :], b[None, :, :]
    hit = (orient(A1, B1, A2) * orient(A1, B1, B2) <= 0) & (orient(A2, B2, A1) * orient(A2, B2, B1) <= 0)
    bb = ((np.minimum(A1[..., 0], B1[..., 0]) <= np.maximum(A2[..., 0], B2[..., 0])) &
          (np.minimum(A2[..., 0], B2[..., 0]) <= np.maximum(A1[..., 0], B1[..., 0])) &
          (np.minimum(A1[..., 1], B1[..., 1]) <= np.maximum(A2[..., 1], B2[..., 1])) &
          (np.minimum(A2[..., 1], B2[..., 1]) <= np.maximum(A1[..., 1], B1[..., 1])))
    i, j = np.triu_indices(n, 2)
    return int(((hit & bb)[i, j] & ~((i == 0) & (j == n - 1))).sum())


def tidy(p, closed=True):
    """Drop repeated and collinear points."""
    p = np.asarray(p, float)
    keep = np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 1e-9]
    p = p[keep]
    if closed and len(p) > 1 and np.hypot(*(p[0] - p[-1])) < 1e-9:
        p = p[:-1]
    if closed and len(p) > 3:
        out = []
        n = len(p)
        for i in range(n):
            a, b, c = p[i - 1], p[i], p[(i + 1) % n]
            if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-12:
                out.append(b)
        p = np.asarray(out)
    return p


def exact_loop(loop):
    """A fill pocket's loop exactly as the JSON gives it (repeated and collinear points dropped); it must not cross itself."""
    q = tidy(loop)
    if len(q) < 3 or self_crossings(q) or abs(area2(q)) <= 1e-9:
        raise RuntimeError("a fill pocket loop crosses itself or has no area, at %s" % (np.round(q[0], 3),))
    return q


# =================================================================== flat tools (x, y on the map, z up from the face)
def wire(pts, close):
    return Wire.make_polygon([Vector(float(x), float(y), 0.0) for x, y in pts], close=close)


def prism_out(w, d):
    """The face w at depth d, drafted outward 15 degrees up to H_TOP: a T2 cut over it."""
    f = Pos(0, 0, -d) * Face(w)
    pb = LocOpe_DPrism(f.wrapped, (d + H_TOP) / C15, math.radians(-15.0))
    return Solid(TopoDS.Solid(pb.Shape()))


def prism_in(w, d, height):
    f = Pos(0, 0, -d) * Face(w)
    pb = LocOpe_DPrism(f.wrapped, height / C15, math.radians(15.0))
    return Solid(TopoDS.Solid(pb.Shape()))


def frustum(x, y, d):
    return Pos(float(x), float(y), -d) * Solid.make_cone(TIP, TIP + (d + H_TOP) * TAN, d + H_TOP)


def line_tool(pts, d, closed=False):
    """The T2 along a polyline at depth d: its outline offset by the flat, drafted."""
    pts = np.asarray(pts, float)
    if len(pts) == 1 or np.hypot(*(pts[-1] - pts[0])) < 1e-9 and len(pts) == 2:
        return frustum(pts[0, 0], pts[0, 1], d)
    if closed:
        q = ccw(tidy(pts))
        w = wire(q, True)
        out = prism_out(w.offset_2d(TIP, kind=Kind.ARC), d)
        return out.cut(prism_in(w.offset_2d(-TIP, kind=Kind.ARC), d, d + H_TOP))
    w = wire(tidy(pts, closed=False), False)
    return prism_out(w.offset_2d(TIP, kind=Kind.ARC, side=Side.BOTH, closed=True), d)


def hull_tool(a, b):
    """Convex hull of the T2 at a = (x, y, depth) and at b, the T2's circles as
    HULL_N-gons round the outside (README: within 0.0007 of the true hull)."""
    k = HULL_GROW / math.cos(math.pi / HULL_N)
    ang = 2 * math.pi * (np.arange(HULL_N) + 0.5) / HULL_N
    pts = []
    for (x, y, d) in (a, b):
        for z, r in ((-d, TIP), (H_TOP, TIP + (d + H_TOP) * TAN)):
            pts.append(np.column_stack([x + k * r * np.cos(ang), y + k * r * np.sin(ang), np.full(HULL_N, z)]))
    P = np.vstack(pts)
    hull = ConvexHull(P)
    sew = BRepBuilderAPI_Sewing(1e-7)
    for s in hull.simplices:
        mp = BRepBuilderAPI_MakePolygon(*[gp_Pnt(*P[i]) for i in s], True)
        sew.Add(BRepBuilderAPI_MakeFace(mp.Wire(), True).Face())
    sew.Perform()
    sol = BRepBuilderAPI_MakeSolid(TopoDS.Shell(sew.SewedShape())).Solid()
    u = ShapeUpgrade_UnifySameDomain(sol, True, True, True)
    u.Build()
    s = Solid(u.Shape())
    if s.volume < 0:
        s = Solid(s.wrapped.Reversed())
    return s


def convex_chains(loop, outer, holes):
    """The loop split at its corners that turn away from the region, into
    stretches whose hull (closed by the chord) lies in the region."""
    n = len(loop)
    turn = np.array([(loop[i][0] - loop[i - 1][0]) * (loop[(i + 1) % n][1] - loop[i][1]) -
                     (loop[i][1] - loop[i - 1][1]) * (loop[(i + 1) % n][0] - loop[i][0]) for i in range(n)])
    reflex = [i for i in range(n) if turn[i] < -1e-12]
    if not reflex:
        return None
    others = np.vstack([outer] + list(holes))

    def in_region(q):
        m = inside(q, outer)
        for h in holes:
            m &= ~inside(q, h)
        return m

    def ok(idx):
        if len(idx) <= 2:
            return True
        P = loop[idx]
        ang = 0.0
        for m in range(1, len(idx) - 1):
            u, v = P[m] - P[m - 1], P[m + 1] - P[m]
            ang += abs(math.atan2(u[0] * v[1] - u[1] * v[0], u @ v))
        if ang > math.radians(150):
            return False
        a, b = P[0], P[-1]
        s = np.linspace(0, 1, max(3, int(np.hypot(*(b - a)) / 0.005)))[1:-1]
        if len(s) and not in_region(a[None] + (b - a)[None] * s[:, None]).all():
            return False
        mask = np.ones(len(others), bool)
        for p in P:
            mask &= np.hypot(*(others - p).T) > 1e-9
        return not (mask.any() and inside(others[mask], ccw(P)).any())
    out = []

    def split(idx):
        if ok(idx):
            out.append(idx)
        else:
            m = len(idx) // 2
            split(idx[:m + 1])
            split(idx[m:])
    for k in range(len(reflex)):
        i0, i1 = reflex[k], reflex[(k + 1) % len(reflex)]
        idx, j = [i0], i0
        while True:                                       # one reflex corner: the stretch goes all the way round
            j = (j + 1) % n
            idx.append(j)
            if j == i1:
                break
        split(idx)
    return [loop[i] for i in out]


def interior_point(outer, holes=()):
    """A point well inside a polygon region (with holes)."""
    outer = np.asarray(outer, float)
    lo, hi = outer.min(0), outer.max(0)
    g = np.stack(np.meshgrid(np.linspace(lo[0], hi[0], 41), np.linspace(lo[1], hi[1], 41)), -1).reshape(-1, 2)
    g = np.vstack([outer.mean(0)[None], g])
    m = inside(g, outer)
    for h in holes:
        m &= ~inside(g, h)
    g = g[m]
    if not len(g):
        return outer.mean(0)
    r = np.minimum.reduce([seg_dist(g[:, 0], g[:, 1], lp, closed=True) for lp in [outer] + list(holes)])
    return g[int(np.argmax(r))]


def path_dp(q, tol):
    """A tool path's points (x, y, depth), kept where dropping them would move its depth by more than tol."""
    q = np.asarray(q, float)
    if len(q) <= 2:
        return q
    u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))])
    keep, st = {0, len(q) - 1}, [(0, len(q) - 1)]
    while st:
        i, j = st.pop()
        if j <= i + 1:
            continue
        lin = q[i, 2] + (q[j, 2] - q[i, 2]) * (u[i + 1:j] - u[i]) / (u[j] - u[i])
        err = np.abs(q[i + 1:j, 2] - lin)
        k = int(np.argmax(err))
        if err[k] > tol:
            m = i + 1 + k
            keep.add(m)
            st += [(i, m), (m, j)]
    return q[sorted(keep)]


def probe(xy, d):
    return (float(xy[0]), float(xy[1]), -d / 2.0)


def seg_probe(P, d):
    P = np.asarray(P, float)
    return probe(P[0] if len(P) == 1 else (P[0] + P[1]) / 2.0, d)


def convex_tool(P, d):
    """A convex polygon's T2 cut, or the T2 along its sides if it is thin: (solid, probe) pairs."""
    P = tidy(P)
    if len(P) < 3 or abs(area2(P)) < 1e-9:
        return [(line_tool(P, d), seg_probe(P, d))] if len(P) else []
    s = prism_out(wire(ccw(P), True).offset_2d(TIP, kind=Kind.ARC), d)
    if s.is_valid and s.volume > 0:
        return [(s, probe(P.mean(0), d))]
    return [(line_tool([P[i], P[(i + 1) % len(P)]], d), seg_probe([P[i], P[(i + 1) % len(P)]], d)) for i in range(len(P))]


def region_tool(outline, holes, d):
    """A region (with holes) at depth d, cut by the T2 with its centre over all
    of it: the region's own prism and the T2 along every stretch of its
    outline. Exact: README, "Band covers: stars in CAD", "The build: B-rep"."""
    outer = ccw(tidy(outline))
    hs = [ccw(tidy(h))[::-1] for h in holes]
    if not hs and convex_chains(outer, outer, hs) is None:
        return convex_tool(outer, d)
    f = Face(wire(outer, True), [wire(h[::-1], True) for h in hs]) if hs else Face(wire(outer, True))
    parts = [(extrude(Pos(0, 0, -d) * f, amount=d + H_TOP), probe(interior_point(outer, hs), d))]
    for lp in [outer] + hs:
        ch = convex_chains(lp, outer, hs)
        for P in (ch if ch is not None else [lp]):
            parts += convex_tool(P, d) if len(P) > 2 else [(line_tool(P, d), seg_probe(P, d))]
    return parts


def poly_room(Q, P):
    Q = np.atleast_2d(Q)
    r = seg_dist(Q[:, 0], Q[:, 1], P, closed=True)
    return np.where(inside(Q, P), r, -r)


def vfloor_tools(P, core, d):
    """The region of tool centres that reach a V-carve's full depth, cut by
    the T2: its boundary is lines (the polygon's sides moved in by
    rc = tip radius + d tan 15) and arcs of radius rc round its reflex
    corners. The cut is the region's prism, the T2 along each line, the T2
    swept round each arc (a revolve) and the T2 at each joint: exact.
    README, "Band covers: stars in CAD", "The build: B-rep"."""
    P = ccw(np.asarray(P, float))
    n = len(P)
    core = np.asarray(core, float)
    rc = TIP + d * TAN
    if float(poly_room(core, P)[0]) < rc - 1e-12:
        return [], None
    if n == 3:                                            # a triangle: the inset triangle, about its incentre
        r_in = float(poly_room(core, P)[0])
        tri = core[None] + (P - core[None]) * (r_in - rc) / r_in
        return convex_tool(tri, d), tri
    ang = np.radians(np.arange(0.0, 360.0, 0.1))
    dirs = np.column_stack([np.cos(ang), np.sin(ang)])
    lo, hi = np.zeros(len(ang)), np.full(len(ang), float(np.hypot(*(P - core).T).max()))
    for _ in range(50):
        m = (lo + hi) / 2
        ok = poly_room(core[None] + dirs * m[:, None], P) >= rc
        lo, hi = np.where(ok, m, lo), np.where(ok, hi, m)
    B = core[None] + dirs * lo[:, None]
    # the nearest side or corner to each boundary sample
    feat = []
    for q in B:
        best = (np.inf, None)
        for i in range(n):
            a, b = P[i], P[(i + 1) % n]
            ab = b - a
            t = float(np.clip((q - a) @ ab / (ab @ ab), 0, 1))
            dd = float(np.hypot(*(q - a - t * ab)))
            key = ("e", i) if 1e-6 < t < 1 - 1e-6 else ("v", i if t <= 1e-6 else (i + 1) % n)
            if dd < best[0] - 1e-9:
                best = (dd, key)
        feat.append(best[1])
    runs = []
    for k, f in enumerate(feat):
        if runs and runs[-1][0] == f:
            runs[-1][2] = k
        else:
            runs.append([f, k, k])
    if len(runs) > 1 and runs[0][0] == runs[-1][0]:
        runs[0][1] = runs[-1][1] - len(feat)
        runs.pop()

    def offset_line(i):
        a, b = P[i], P[(i + 1) % n]
        u = (b - a) / np.hypot(*(b - a))
        return a + rc * np.array([-u[1], u[0]]), u

    def meet(f1, f2, near):
        c = []
        if f1[0] == "e" and f2[0] == "e":
            (p1, u1), (p2, u2) = offset_line(f1[1]), offset_line(f2[1])
            A = np.array([u1, -u2]).T
            t = np.linalg.solve(A, p2 - p1)
            c = [p1 + t[0] * u1]
        elif f1[0] == "v" and f2[0] == "v":
            c1, c2 = P[f1[1]], P[f2[1]]
            dd = float(np.hypot(*(c2 - c1)))
            a = dd / 2
            hh = math.sqrt(max(rc * rc - a * a, 0.0))
            mid = c1 + (c2 - c1) / 2
            nrm = np.array([-(c2 - c1)[1], (c2 - c1)[0]]) / dd
            c = [mid + hh * nrm, mid - hh * nrm]
        else:
            fe, fv = (f1, f2) if f1[0] == "e" else (f2, f1)
            p0, u = offset_line(fe[1])
            V = P[fv[1]]
            w = p0 - V
            bq = 2 * (u @ w)
            cq = w @ w - rc * rc
            disc = max(bq * bq - 4 * cq, 0.0)
            c = [p0 + u * (-bq + sg * math.sqrt(disc)) / 2 for sg in (1, -1)]
        return min(c, key=lambda q: float(np.hypot(*(q - near))))
    m = len(runs)
    J = []
    for k in range(m):
        f1, f2 = runs[k], runs[(k + 1) % m]
        near = (B[f1[2] % len(B)] + B[f2[1] % len(B)]) / 2
        J.append(meet(f1[0], f2[0], near))
    edges, out = [], []
    for k in range(m):
        f, k0, k1 = runs[k]
        a, b = J[k - 1], J[k]
        if f[0] == "e":
            if np.hypot(*(b - a)) > 1e-7:
                edges.append(Edge.make_line(Vector(*a, 0), Vector(*b, 0)))
                out.append((line_tool([a, b], d), seg_probe([a, b], d)))
        else:
            V = P[f[1]]
            if V is None or f[1] is None:
                raise ValueError("V-carve floor: a convex corner is nearest its boundary")
            mid = B[((k0 + k1) // 2) % len(B)]
            mid = V + rc * (mid - V) / np.hypot(*(mid - V))
            edges.append(Edge.make_three_point_arc(Vector(*a, 0), Vector(*mid, 0), Vector(*b, 0)))
            a0 = math.atan2(*(a - V)[::-1])
            am = math.atan2(*(mid - V)[::-1])
            a1 = math.atan2(*(b - V)[::-1])
            span = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
            if not (min(0, span) - 1e-9 <= ((am - a0 + math.pi) % (2 * math.pi) - math.pi) <= max(0, span) + 1e-9):
                span = span - math.copysign(2 * math.pi, span)
            out.append((arc_tool(V, rc, a0, span, d), probe(mid, d)))
    for q in J:
        out.append((frustum(q[0], q[1], d), probe(q, d)))
    face = Face(Wire(edges))
    out.insert(0, (extrude(Pos(0, 0, -d) * face, amount=d + H_TOP), probe(core, d)))
    return out, B


def arc_tool(V, rho, a0, span, d):
    """The T2 swept round an arc of radius rho about V, from angle a0 through
    span, at depth d: the T2's half-section revolved about V's axis (the part
    past the axis is above the face)."""
    z0 = (rho - TIP) / TAN - d
    pts = [(rho - TIP, -d), (rho + TIP, -d), (rho + TIP + (d + H_TOP) * TAN, H_TOP)]
    if z0 < H_TOP:
        pts += [(0.0, H_TOP), (0.0, max(z0, -d))]
    else:
        pts += [(rho - TIP - (d + H_TOP) * TAN, H_TOP)]
    ca, sa = math.cos(a0), math.sin(a0)
    P3 = [Vector(V[0] + r * ca, V[1] + r * sa, z) for r, z in pts]
    prof = Face(Wire.make_polygon(P3, close=True))
    return Solid(revolve(prof, Axis((float(V[0]), float(V[1]), 0.0), (0, 0, 1)), math.degrees(span)).solids()[0].wrapped)


# =================================================================== an independent T2 renderer on the map grid
class Render:
    """Each move's T2 cut at the map's pixel centres, written here from the T2's
    profile alone (it does not use band_stars.py)."""

    def __init__(self, fr):
        self.fr = fr
        self.X, self.Y = fr.mesh()
        self.f = np.zeros(self.X.shape)

    def window(self, pts, reach):
        P = np.asarray(pts, float).reshape(-1, 2)
        px, h = self.fr.px, self.fr.h
        c0 = max(int(math.floor((P[:, 0].min() - reach) / px)), 0)
        c1 = min(int(math.ceil((P[:, 0].max() + reach) / px)) + 1, self.fr.W)
        r0 = max(int(math.floor((h - P[:, 1].max() - reach) / px)), 0)
        r1 = min(int(math.ceil((h - P[:, 1].min() + reach) / px)) + 1, self.fr.H)
        return slice(r0, r1), slice(c0, c1)

    def patch(self, kind, pts, d, holes=(), closed=False):
        reach = TIP + d * TAN + 0.1
        sl = self.window(np.vstack([np.asarray(pts, float).reshape(-1, 2)] + [np.asarray(h) for h in holes]), reach)
        X, Y = self.X[sl], self.Y[sl]
        if kind == "poly":
            r = np.minimum.reduce([seg_dist(X, Y, lp, closed=True) for lp in [pts] + list(holes)])
            q = np.column_stack([X.ravel(), Y.ravel()])
            ins = inside(q, pts)
            for hl in holes:
                ins &= ~inside(q, hl)
            r[ins.reshape(X.shape)] = 0.0
        else:
            r = seg_dist(X, Y, pts, closed=closed)
        return sl, np.clip(d - prof(r), 0.0, None)

    def ramp(self, a, b, step=0.002):
        """The T2 along a -> b, its depth going linearly from a's to b's."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = float(np.hypot(*(b[:2] - a[:2])))
        n = max(2, int(math.ceil(L / step)) + 1)
        sl = self.window(np.vstack([a[:2], b[:2]]), TIP + max(a[2], b[2]) * TAN + 0.1)
        X, Y = self.X[sl], self.Y[sl]
        out = np.zeros(X.shape)
        for s in np.linspace(0, 1, n):
            c = a + (b - a) * s
            np.maximum(out, c[2] - prof(np.hypot(X - c[0], Y - c[1])), out=out)
        return sl, np.clip(out, 0.0, None)

    def add(self, sl, p, eps=None):
        """Add a patch; with eps, only if it deepens the field by more than eps somewhere."""
        if eps is not None and not (p - self.f[sl] > eps).any():
            return False
        np.maximum(self.f[sl], p, out=self.f[sl])
        return True


def stroke_patches(rd, e):
    d = e["depth"]
    P = e["map_xy"]
    if e["kind"] == "plunge":
        return [rd.patch("seg", P, d)]
    if e["kind"] == "line":
        return [rd.patch("seg", P, d, closed=False)]
    if e["kind"] == "pocket":
        return [rd.patch("poly", P, d)]
    out = []
    if e["t2_floor_outline"]:
        out.append(rd.patch("poly", e["t2_floor_outline"]["map_xy"], d))
    for p in e["t2_paths"]:
        q = p["map_xyd"]
        out += [rd.ramp(a, b) for a, b in zip(q[:-1], q[1:])]
    return out


# =================================================================== the cut, flat, then bent onto the face
def safe_fuse(a, b):
    """a and b fused; if the boolean fails, again with other fuzzy values."""
    for tol in (FUZZY, 1e-6, 1e-4, None):
        try:
            r = a.fuse(b, tol=tol) if tol else a.fuse(b)
            if r is not None and r.wrapped is not None and not r.wrapped.IsNull() and r.is_valid:
                return r
        except Exception:                                  # noqa: BLE001  README, "Band covers: stars in CAD", "Fusing"
            pass
    raise RuntimeError("a fuse failed with every fuzzy value")


def clusters(tools):
    """Tools in groups whose boxes touch, so only tools that can meet are fused together."""
    lo, hi = [], []
    for s_, _p in tools:
        bb = s_.bounding_box()
        lo.append((bb.min.X, bb.min.Y, bb.min.Z))
        hi.append((bb.max.X, bb.max.Y, bb.max.Z))
    lo, hi = np.asarray(lo) - 1e-3, np.asarray(hi) + 1e-3
    n = len(tools)
    parent = list(range(n))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in range(n):
        ov = np.flatnonzero((lo[i + 1:] <= hi[i]).all(1) & (hi[i + 1:] >= lo[i]).all(1)) + i + 1
        for j in ov:
            a, b = root(i), root(int(j))
            if a != b:
                parent[b] = a
    groups = {}
    for i in range(n):
        groups.setdefault(root(i), []).append(i)
    return list(groups.values())


def fuse_all(tools, fr, f_expect):
    """Fuse the flat tools: each group whose boxes touch, two at a time; the
    groups do not meet, so they are only gathered. Then read the union's depth
    at every pixel centre against the tools rendered: a tool the boolean
    dropped is found there and fused into its group again, from a copy kept
    before any boolean. Returns the union, its depth field and how many tools
    had to be fused again."""
    from build123d import Compound
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    pristine = [Shape.cast(BRepBuilderAPI_Copy(s_.wrapped, True, False).Shape()) for s_, _p in tools]
    groups = clusters(tools)
    unions, of = [], {}
    def copy(i):
        return Shape.cast(BRepBuilderAPI_Copy(pristine[i].wrapped, True, False).Shape())
    sequential = 0
    for g, idx in enumerate(groups):
        try:                                               # two at a time, then the pairs
            level = [copy(i) for i in idx]
            while len(level) > 1:
                level = [safe_fuse(level[i], level[i + 1]) if i + 1 < len(level) else level[i] for i in range(0, len(level), 2)]
            u = level[0]
        except RuntimeError:                               # one tool at a time (README, "Band covers: stars in CAD", "The build: B-rep")
            sequential += 1
            u = copy(idx[0])
            for i in idx[1:]:
                try:
                    u = safe_fuse(u, copy(i))
                except RuntimeError:                       # found and fused again below
                    pass
        unions.append(u)
        for i in idx:
            of[i] = g
    again = 0
    X, Y = fr.mesh()
    for _round in range(4):
        u = Compound(unions)
        ff = flat_field(u, fr)
        short = (f_expect - ff) > 0.005
        if not short.any():
            break
        xs, ys = X[short], Y[short]
        fixed = False
        for i, (s_, _p) in enumerate(tools):
            bb = s_.bounding_box()
            m = (xs >= bb.min.X) & (xs <= bb.max.X) & (ys >= bb.min.Y) & (ys <= bb.max.Y)
            if not m.any():
                continue
            fi = flat_field(pristine[i], fr)
            if ((fi - ff)[short] > 0.005).any():
                unions[of[i]] = safe_fuse(unions[of[i]], Shape.cast(BRepBuilderAPI_Copy(pristine[i].wrapped, True, False).Shape()))
                again += 1
                fixed = True
        if not fixed:
            break
    u = Compound(unions)
    return u, flat_field(u, fr), again, (len(groups), sequential)


def _subdiv(knots, lens, h):
    new = []
    for i in range(len(knots) - 1):
        n = int(math.ceil(lens[i] / h))
        new += [knots[i] + (knots[i + 1] - knots[i]) * j / n for j in range(1, n)]
    return new


def _insert(geom, which, ks):
    if not ks:
        return
    a, m = Array1_double(1, len(ks)), Array1_int(1, len(ks))
    for i, k in enumerate(ks):
        a.SetValue(i + 1, k)
        m.SetValue(i + 1, 1)
    getattr(geom, which)(a, m, 1e-12, True)


def _to_bspline_curve(crv, f, l):
    """An edge's 3D curve over [f, l] as a polynomial B-spline with the same parameter."""
    from OCP.Geom import Geom_TrimmedCurve, Geom_BSplineCurve, Geom_Line
    from OCP.GeomAbs import GeomAbs_C2
    from OCP.GeomConvert import GeomConvert, GeomConvert_ApproxCurve
    if isinstance(crv, Geom_BSplineCurve) and not crv.IsRational():
        c = crv.Copy()
        return c
    tc = Geom_TrimmedCurve(crv, f, l)
    if isinstance(crv, Geom_Line):
        return GeomConvert.CurveToBSplineCurve_s(tc)
    ap = GeomConvert_ApproxCurve(tc, 1e-9, GeomAbs_C2, 200, 9)
    if not ap.HasResult():
        raise RuntimeError("could not approximate an edge curve")
    return ap.Curve()


def wrap(shape, fr):
    """Bend a shape built flat (map x, y, height above the face) onto the face.
    Its faces are made B-spline (ShapeCustom), refined to spans of WRAP_H and
    every pole sent through the frame's mapping; each edge's curve is made a
    B-spline in the same parameter and bent the same way. README, "Band
    covers: stars in CAD", "The build: B-rep"."""
    from OCP.ShapeCustom import ShapeCustom
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    sh = ShapeCustom.ConvertToBSpline_s(ShapeCustom.ConvertToRevolution_s(shape.wrapped), True, True, True, True)
    s = Shape.cast(sh)
    B = BRep_Builder()

    def P3(p):
        return np.array([p.X(), p.Y(), p.Z()])
    done = []
    for f in s.faces():
        loc = TopLoc_Location()
        srf = BRep_Tool.Surface_s(f.wrapped, loc)
        while not hasattr(srf, "UDegree"):                # a trimmed B-spline: bend the B-spline under it
            srf = srf.BasisSurface()
        if any(srf is o for o in done):
            continue
        done.append(srf)
        T = loc.Transformation()
        Ti = T.Inverted()
        if srf.UDegree() < WRAP_DEG or srf.VDegree() < WRAP_DEG:
            srf.IncreaseDegree(max(WRAP_DEG, srf.UDegree()), max(WRAP_DEG, srf.VDegree()))
        u0, u1, v0, v1 = srf.Bounds()
        uk = [srf.UKnot(i) for i in range(1, srf.NbUKnots() + 1)]
        vk = [srf.VKnot(i) for i in range(1, srf.NbVKnots() + 1)]
        vs, us = np.linspace(v0, v1, 5), np.linspace(u0, u1, 5)
        V = lambda u, v: P3(srf.Value(u, v))
        ul = [max(max(np.linalg.norm(V(uk[i + 1], v) - V(uk[i], v)), 2 * np.linalg.norm(V((uk[i] + uk[i + 1]) / 2, v) - V(uk[i], v)))
                  for v in vs) for i in range(len(uk) - 1)]
        vl = [max(max(np.linalg.norm(V(u, vk[i + 1]) - V(u, vk[i])), 2 * np.linalg.norm(V(u, (vk[i] + vk[i + 1]) / 2) - V(u, vk[i])))
                  for u in us) for i in range(len(vk) - 1)]
        _insert(srf, "InsertUKnots", _subdiv(uk, ul, WRAP_H))
        _insert(srf, "InsertVKnots", _subdiv(vk, vl, WRAP_H))
        nu, nv = srf.NbUPoles(), srf.NbVPoles()
        pts = np.array([[P3(srf.Pole(i + 1, j + 1).Transformed(T)) for j in range(nv)] for i in range(nu)])
        q = fr.phi(pts.reshape(-1, 3)).reshape(nu, nv, 3)
        for i in range(nu):
            for j in range(nv):
                srf.SetPole(i + 1, j + 1, gp_Pnt(*q[i, j]).Transformed(Ti))
    for e in s.edges():
        if BRep_Tool.Degenerated_s(e.wrapped):
            continue
        loc = TopLoc_Location()
        crv0 = BRep_Tool.Curve_s(e.wrapped, loc, 0.0, 0.0)
        ad = BRepAdaptor_Curve(e.wrapped)
        crv = _to_bspline_curve(crv0, ad.FirstParameter(), ad.LastParameter())
        T = loc.Transformation()
        Ti = T.Inverted()
        if crv.Degree() < WRAP_DEG:
            crv.IncreaseDegree(WRAP_DEG)
        k = [crv.Knot(i) for i in range(1, crv.NbKnots() + 1)]
        C = lambda u: P3(crv.Value(u))
        ln = [max(np.linalg.norm(C(k[i + 1]) - C(k[i])), 2 * np.linalg.norm(C((k[i] + k[i + 1]) / 2) - C(k[i]))) for i in range(len(k) - 1)]
        _insert(crv, "InsertKnots", _subdiv(k, ln, WRAP_H))
        n = crv.NbPoles()
        q = fr.phi(np.array([P3(crv.Pole(i + 1).Transformed(T)) for i in range(n)]))
        for i in range(n):
            crv.SetPole(i + 1, gp_Pnt(*q[i]).Transformed(Ti))
        B.UpdateEdge(TopoDS.Edge(e.wrapped), crv, loc, 1e-5)
    for v in s.vertices():
        q = fr.phi(np.array([P3(BRep_Tool.Pnt_s(v.wrapped))]))[0]
        B.UpdateVertex(TopoDS.Vertex(v.wrapped), gp_Pnt(*q), 1e-5)
    BRepLib.SameParameter_s(sh, 1e-5, True)
    BRepLib.UpdateTolerances_s(sh, False)
    return Shape.cast(sh)


def max_tol(shape):
    return max([BRep_Tool.Tolerance_s(e.wrapped) for e in shape.edges()] + [BRep_Tool.Tolerance_s(v.wrapped) for v in shape.vertices()])


# =================================================================== one cover's tools
def build_tools(cv, fr):
    """Every T2 cut as a flat solid with a point inside it, and the renderer's
    field of the same cuts. Fill pockets (their outlines exactly as the JSON
    gives them) and edge moves that add nothing over what is already cut are
    left out."""
    tools, info = [], {"strokes": 0, "vcarve_hulls": 0, "vcarve_floor_parts": 0, "fill_pockets": 0, "fill_pockets_left_out": 0,
                       "fill_parts": 0, "edge_moves": 0, "edge_moves_left_out": 0}
    rd = Render(fr)
    for e in cv["strokes"]:
        d = e["depth"]
        P = np.asarray(e["map_xy"], float)
        info["strokes"] += 1
        if e["kind"] == "plunge":
            tools.append((frustum(P[0, 0], P[0, 1], d), probe(P[0], d)))
        elif e["kind"] == "line":
            tools.append((line_tool(P, d, e["closed"]), seg_probe(P, d)))
        elif e["kind"] == "pocket":
            tools += region_tool(P, [], d)
        else:
            parts, B = vfloor_tools(P, e["core"], d)
            tools += parts
            info["vcarve_floor_parts"] += len(parts)
            if B is not None:
                rd.add(*rd.patch("poly", ccw(B), d))
            for pth in e["t2_paths"]:
                q = path_dp(pth["map_xyd"], VC_PATH_TOL)
                for a, b in zip(q[:-1], q[1:]):
                    tools.append((hull_tool(a, b), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, -(a[2] + b[2]) / 4)))
                    info["vcarve_hulls"] += 1
                    rd.add(*rd.ramp(a, b))
            continue
        for sl, p in stroke_patches(rd, e):
            rd.add(sl, p)
    for pk in cv["land_fill_pockets"]:
        o = exact_loop(pk["tool_centre_outline"]["map_xy"])
        hs = [exact_loop(h["map_xy"]) for h in pk["tool_centre_holes"]]
        sl, p = rd.patch("poly", ccw(o), pk["depth"], holes=[ccw(h) for h in hs])
        if not rd.add(sl, p, ADD_EPS):
            info["fill_pockets_left_out"] += 1
            continue
        parts = region_tool(o, hs, pk["depth"])
        tools += parts
        info["fill_pockets"] += 1
        info["fill_parts"] += len(parts)
    for mv in cv["land_fill_edge_moves"]:
        P = np.asarray(mv["map_xy"], float)
        sl, p = rd.patch("seg", P, mv["depth"])
        if not rd.add(sl, p, ADD_EPS):
            info["edge_moves_left_out"] += 1
            continue
        tools.append((frustum(P[0, 0], P[0, 1], mv["depth"]) if len(P) == 1 else line_tool(P, mv["depth"]), seg_probe(P, mv["depth"])))
        info["edge_moves"] += 1
    bad = [i for i, (s_, _p) in enumerate(tools) if not s_.is_valid or s_.volume <= 0]
    if bad:
        raise RuntimeError("%d flat tools are not valid solids" % len(bad))
    out = [p for p in tools if contains(p[0], p[1])]
    if len(out) != len(tools):
        raise RuntimeError("%d flat tools do not hold their own probe point" % (len(tools) - len(out)))
    return tools, rd.f, info


def contains(shape, p):
    q = gp_Pnt(*map(float, p))
    for so in shape.solids():
        if BRepClass3d_SolidClassifier(so.wrapped, q, 1e-7).State() in (TopAbs_IN, TopAbs_ON):
            return True
    return False


def render_json(cv, fr):
    """The JSON's moves exactly as written (fills unsmoothed, every edge move)."""
    rd = Render(fr)
    own = []                                                   # each move's own points: where it must reach its depth

    def along(P):
        L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
        t = np.linspace(0, L[-1], max(2, int(L[-1] / 0.025) + 1))
        return np.column_stack([np.interp(t, L, P[:, 0]), np.interp(t, L, P[:, 1])])
    for e in cv["strokes"]:
        for sl, p in stroke_patches(rd, e):
            rd.add(sl, p)
        P = np.asarray(e["map_xy"], float)
        if e["kind"] == "line":
            own.append(("stroke", along(P), e["depth"]))
        elif e["kind"] == "vcarve":
            own.append(("stroke", np.asarray([e["core"]]), e["depth_reached"]))
        elif e["kind"] == "pocket":
            own.append(("pocket", (P, []), e["depth"]))
        else:
            own.append(("stroke", P, e["depth"]))
    for pk in cv["land_fill_pockets"]:
        o = np.asarray(pk["tool_centre_outline"]["map_xy"])
        hs = [np.asarray(h["map_xy"]) for h in pk["tool_centre_holes"]]
        rd.add(*rd.patch("poly", o, pk["depth"], holes=hs))
        own.append(("pocket", (o, hs), pk["depth"]))
    for mv in cv["land_fill_edge_moves"]:
        rd.add(*rd.patch("seg", mv["map_xy"], mv["depth"]))
        P = np.asarray(mv["map_xy"], float)
        own.append(("edge", along(P) if len(P) > 1 else P, mv["depth"]))
    return rd.f, own


# =================================================================== the STL
def mesh_shape(shape, tol, ang, minsize=None):
    """Mesh a shape to an absolute deflection (README, "Band covers: stars in CAD", "The build: B-rep")."""
    from OCP.BRepTools import BRepTools
    from OCP.IMeshTools import IMeshTools_Parameters
    BRepTools.Clean_s(shape.wrapped)
    prm = IMeshTools_Parameters()
    prm.Deflection, prm.Angle, prm.Relative, prm.InParallel = tol, ang, False, True
    prm.ControlSurfaceDeflection = True
    prm.EnableControlSurfaceDeflectionAllSurfaces = True
    prm.InternalVerticesMode = True
    if minsize:
        prm.MinSize = minsize
    BRepMesh_IncrementalMesh(shape.wrapped, prm).Perform()


def facets_off_surface(shape, limit):
    """The most any meshed triangle lies off its face's surface: each triangle's
    centroid and edge midpoints against the surface at the same point in the
    face's parameters (an upper bound), and where that is over limit, projected
    onto the surface for the true distance."""
    from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
    worst = 0.0
    pr = GeomAPI_ProjectPointOnSurf()
    for fc in shape.faces():
        loc = TopLoc_Location()
        T = BRep_Tool.Triangulation_s(fc.wrapped, loc)
        if T is None or not T.HasUVNodes():
            continue
        if not loc.IsIdentity():
            raise RuntimeError("a located face: facets_off_surface measures faces in place only")
        nn = T.NbNodes()
        V, UV = np.empty((nn, 3)), np.empty((nn, 2))
        for k in range(1, nn + 1):
            p, q = T.Node(k), T.UVNode(k)
            V[k - 1] = (p.X(), p.Y(), p.Z())
            UV[k - 1] = (q.X(), q.Y())
        F = np.array([T.Triangle(k).Get() for k in range(1, T.NbTriangles() + 1)]) - 1
        srf = BRep_Tool.Surface_s(fc.wrapped)
        P = np.vstack([V[F].mean(1)] + [(V[F[:, i]] + V[F[:, (i + 1) % 3]]) / 2 for i in range(3)])
        Q = np.vstack([UV[F].mean(1)] + [(UV[F[:, i]] + UV[F[:, (i + 1) % 3]]) / 2 for i in range(3)])
        S = np.array([(lambda p: (p.X(), p.Y(), p.Z()))(srf.Value(float(u), float(v))) for u, v in Q])
        d = np.linalg.norm(P - S, axis=1)
        for k in np.flatnonzero(d > limit):
            pr.Init(gp_Pnt(*P[k]), srf)
            if pr.NbPoints():
                d[k] = min(d[k], pr.LowerDistance())
        worst = max(worst, float(d.max()))
    return worst


def write_stl(shape, path, tols=STL_TOLS, ang=STL_ANG, clean=False, limit=None, minsizes=(None,)):
    """Binary STL, meshed to an absolute deflection. With limit, the deflections
    (and at each, the minimum sizes) are tried in turn until every triangle lies
    within limit of its surface. With clean, triangles whose corners coincide in
    the STL's own float32 are left out. Returns (how many were left out, the
    deflection, the minimum size, the most a triangle lies off its surface or
    None). README, "Band covers: stars in CAD", "The build: B-rep"."""
    for tol, ms in [(t, m) for t in tols for m in minsizes]:
        mesh_shape(shape, tol, ang, ms)
        off = facets_off_surface(shape, limit) if limit else None
        if limit is None or off <= limit:
            break
    else:
        raise RuntimeError("no deflection meshes %s within %.4f of its surfaces" % (path, limit))
    w = StlAPI_Writer()
    w.ASCIIMode = False
    if not w.Write(shape.wrapped, path):
        raise RuntimeError("could not write " + path)
    if not clean:
        return 0, tol, ms, off
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    rec = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])).copy()
    v = rec["v"]
    same = (v[:, 0] == v[:, 1]).all(1) | (v[:, 1] == v[:, 2]).all(1) | (v[:, 0] == v[:, 2]).all(1)
    if same.any():
        rec = rec[~same]
        with open(path, "wb") as fh:
            fh.write(b[:80])
            fh.write(np.uint32(len(rec)).tobytes())
            fh.write(rec.tobytes())
    return int(same.sum()), tol, ms, off


def mesh_tris(shape, tol=0.001, ang=0.2, minsize=None):
    """A shape's triangles, meshed to an absolute deflection."""
    p = os.path.join(tempfile.gettempdir(), "band_stars_cad_blank_check", "mesh.stl")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    write_stl(shape, p, (tol,), ang, minsizes=(minsize,))
    return read_stl(p)


def welded(tri):
    """An STL's triangles as shared vertices and faces (corners equal in float32 are one vertex)."""
    U, vid = np.unique(tri.reshape(-1, 3).astype(np.float32), axis=0, return_inverse=True)
    return U.astype(np.float64), vid.reshape(-1, 3)


def tri_crossings(V, F, cell=0.3):
    """The mesh's self-crossings: pairs of triangles that cross, and how many corners
    each pair shares (0, 1 or 2). See engravings/README.md, check d."""
    T = V[F]
    lo, hi = T.min(1), T.max(1)
    o = lo.min(0) - 1.0
    ilo = np.floor((lo - o) / cell).astype(np.int64)
    span = np.floor((hi - o) / cell).astype(np.int64) - ilo + 1
    cnt = span.prod(1)
    tid = np.repeat(np.arange(len(F)), cnt)
    k = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    sx, sy = np.repeat(span[:, 0], cnt), np.repeat(span[:, 1], cnt)
    cx = np.repeat(ilo[:, 0], cnt) + k % sx
    cy = np.repeat(ilo[:, 1], cnt) + (k // sx) % sy
    cz = np.repeat(ilo[:, 2], cnt) + k // (sx * sy)
    key = (cx * 73856093) ^ (cy * 19349663) ^ (cz * 83492791)
    order = np.argsort(key, kind="stable")
    key, tid = key[order], tid[order]
    br = np.flatnonzero(np.r_[True, key[1:] != key[:-1], True])
    pa, pb = [], []
    for s_, e_ in zip(br[:-1], br[1:]):
        if e_ - s_ > 1:
            i, j = np.triu_indices(e_ - s_, 1)
            pa.append(tid[s_:e_][i])
            pb.append(tid[s_:e_][j])
    if not pa:
        return np.zeros((0, 2), int), np.zeros(0, int)
    pr = np.unique(np.sort(np.column_stack([np.concatenate(pa), np.concatenate(pb)]), axis=1), axis=0)
    pa, pb = pr[:, 0], pr[:, 1]
    m = (lo[pa] <= hi[pb]).all(1) & (lo[pb] <= hi[pa]).all(1)
    pa, pb = pa[m], pb[m]
    Fa, Fb = F[pa], F[pb]
    share = (Fa[:, :, None] == Fb[:, None, :]).sum((1, 2))

    def seg_tri(P0, P1, A, B, C):
        D, e1, e2 = P1 - P0, B - A, C - A
        pv = np.cross(D, e2)
        det = (e1 * pv).sum(1)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        tv = P0 - A
        u = (tv * pv).sum(1) * inv
        qv = np.cross(tv, e1)
        v = (D * qv).sum(1) * inv
        s = (e2 * qv).sum(1) * inv
        return ok & (u > 1e-9) & (v > 1e-9) & (u + v < 1 - 1e-9) & (s > 1e-9) & (s < 1 - 1e-9)
    hit = np.zeros(len(pa), bool)
    for X, Y, FX, FY in ((pa, pb, Fa, Fb), (pb, pa, Fb, Fa)):
        for x, y in ((0, 1), (1, 2), (2, 0)):
            free = ~(FX[:, x, None] == FY).any(1) & ~(FX[:, y, None] == FY).any(1)
            hit |= (share < 2) & free & seg_tri(T[X, x], T[X, y], T[Y, 0], T[Y, 1], T[Y, 2])
    na = np.cross(T[pa, 1] - T[pa, 0], T[pa, 2] - T[pa, 0])
    nb = np.cross(T[pb, 1] - T[pb, 0], T[pb, 2] - T[pb, 0])
    cos = (na * nb).sum(1) / (np.linalg.norm(na, axis=1) * np.linalg.norm(nb, axis=1) + 1e-300)
    hit |= (share == 2) & (cos < -0.999)
    return np.column_stack([pa[hit], pb[hit]]), share[hit]


def flat_field(flat, fr):
    """The flat union's depth at every pixel centre: its lowest surface seen from above."""
    tri = mesh_tris(flat)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    tri = tri[n[:, 2] < 0]
    H, W, px, h = fr.H, fr.W, fr.px, fr.h
    out = np.zeros(H * W)
    xs, ys = tri[:, :, 0] / px - 0.5, (h - tri[:, :, 1]) / px - 0.5
    c0 = np.clip(np.floor(xs.min(1)).astype(int), 0, W - 1)
    c1 = np.clip(np.ceil(xs.max(1)).astype(int), 0, W - 1)
    r0 = np.clip(np.floor(ys.min(1)).astype(int), 0, H - 1)
    r1 = np.clip(np.ceil(ys.max(1)).astype(int), 0, H - 1)
    idx = np.arange(len(tri))
    for ch in np.array_split(idx, max(1, len(idx) // 5000)):
        nc, nr = c1[ch] - c0[ch] + 1, r1[ch] - r0[ch] + 1
        cnt = nc * nr
        tid = np.repeat(ch, cnt)
        k = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        cc = np.repeat(c0[ch], cnt) + k % np.repeat(nc, cnt)
        rr = np.repeat(r0[ch], cnt) + k // np.repeat(nc, cnt)
        (xa, xb, xc), (ya, yb, yc) = xs[tid].T, ys[tid].T
        det = (yb - yc) * (xa - xc) + (xc - xb) * (ya - yc)
        ok = np.abs(det) > 1e-14
        det = np.where(ok, det, 1.0)
        l1 = ((yb - yc) * (cc - xc) + (xc - xb) * (rr - yc)) / det
        l2 = ((yc - ya) * (cc - xc) + (xa - xc) * (rr - yc)) / det
        l3 = 1 - l1 - l2
        ins = ok & (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
        z = -(l1 * tri[tid, 0, 2] + l2 * tri[tid, 1, 2] + l3 * tri[tid, 2, 2])
        np.maximum.at(out, (rr * W + cc)[ins], z[ins])
    return out.reshape(H, W)


# =================================================================== reading the STL
def read_stl(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return a["v"].astype(np.float64)


def stl_volume(t):
    return float(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6.0)


def manifold(tri):
    """Every edge in exactly two triangles, each way once; areas."""
    v = tri.reshape(-1, 3).astype(np.float32)
    _u, vid = np.unique(v, axis=0, return_inverse=True)
    vid = vid.reshape(-1, 3)
    e = np.concatenate([vid[:, [0, 1]], vid[:, [1, 2]], vid[:, [2, 0]]])
    und = np.sort(e, axis=1)
    _k, cnt = np.unique(und, axis=0, return_counts=True)
    _k2, dcnt = np.unique(e, axis=0, return_counts=True)
    rev = {tuple(x) for x in e.tolist()}
    unpaired = sum(1 for a, b in e.tolist() if (b, a) not in rev)
    ar = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    degenerate = int((vid[:, 0] == vid[:, 1]).sum() + (vid[:, 1] == vid[:, 2]).sum() + (vid[:, 0] == vid[:, 2]).sum())
    return {"triangles": int(len(tri)), "vertices": int(len(_u)), "edges_not_in_two_triangles": int((cnt != 2).sum()),
            "directed_edges_repeated": int((dcnt > 1).sum()), "edges_without_their_reverse": int(unpaired),
            "triangles_with_repeated_corners": degenerate, "least_triangle_area_mm2": float(ar.min()),
            "zero_area_triangles": int((ar <= 1e-12).sum())}


def ray_hits(tri, fr, pix_mask, want_skin=False):
    """Cast a ray along the face normal, from 1 mm over the face, at every map
    pixel centre in pix_mask. Returns the first surface's depth under the face
    (nan where none), and with want_skin the depth of the first surface after
    it that faces the head."""
    H, W, px = fr.H, fr.W, fr.px
    M = fr.to_map(tri.reshape(-1, 3)).reshape(-1, 3, 3)
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-30
    cx = M[:, :, 0].mean(1)
    radial = (nrm[:, :2] * fr.N(fr.theta(cx))).sum(1)
    c0 = np.clip(np.floor(M[:, :, 0].min(1) / px - 0.5).astype(int), 0, W - 1)
    c1 = np.clip(np.ceil(M[:, :, 0].max(1) / px - 0.5).astype(int), 0, W - 1)
    r0 = np.clip(np.floor((fr.h - M[:, :, 1].max(1)) / px - 0.5).astype(int), 0, H - 1)
    r1 = np.clip(np.ceil((fr.h - M[:, :, 1].min(1)) / px - 0.5).astype(int), 0, H - 1)
    keep = (M[:, :, 0].max(1) >= 0) & (M[:, :, 0].min(1) <= fr.w) & (M[:, :, 1].max(1) >= 0) & (M[:, :, 1].min(1) <= fr.h)
    first = np.full((H, W), np.inf)
    hits_d, hits_p, hits_in = [], [], []
    idx = np.flatnonzero(keep)
    for ch in np.array_split(idx, max(1, len(idx) // 4000)):
        nc, nr = c1[ch] - c0[ch] + 1, r1[ch] - r0[ch] + 1
        cnt = nc * nr
        tid = np.repeat(ch, cnt)
        k = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        cc = np.repeat(c0[ch], cnt) + k % np.repeat(nc, cnt)
        rr = np.repeat(r0[ch], cnt) + k // np.repeat(nc, cnt)
        m = pix_mask[rr, cc]
        tid, cc, rr = tid[m], cc[m], rr[m]
        if not len(tid):
            continue
        x = (cc + 0.5) * px
        y = fr.h - (rr + 0.5) * px
        O = fr.phi(np.column_stack([x, y, np.full(len(x), 1.0)]))
        t = fr.theta(x)
        D = np.column_stack([-fr.N(t), np.zeros(len(x))])
        v0, v1, v2 = tri[tid, 0], tri[tid, 1], tri[tid, 2]
        e1, e2 = v1 - v0, v2 - v0
        pv = np.cross(D, e2)
        det = (e1 * pv).sum(1)
        ok = np.abs(det) > 1e-14
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        tv = O - v0
        u = (tv * pv).sum(1) * inv
        qv = np.cross(tv, e1)
        vv = (D * qv).sum(1) * inv
        tau = (e2 * qv).sum(1) * inv
        hit = ok & (u >= -1e-9) & (vv >= -1e-9) & (u + vv <= 1 + 1e-9) & (tau > 0)
        dep = tau - 1.0
        flat = rr * W + cc
        np.minimum.at(first.ravel(), flat[hit], dep[hit])
        if want_skin:
            hits_d.append(dep[hit])
            hits_p.append(flat[hit])
            hits_in.append(radial[tid[hit]] < -0.01)
    first[~np.isfinite(first)] = np.nan
    if not want_skin:
        return first, None
    hd, hp, hi = np.concatenate(hits_d), np.concatenate(hits_p), np.concatenate(hits_in)
    f1 = first.ravel()[hp]
    sel = hi & (hd > f1 + 1e-6)
    skin = np.full(H * W, np.inf)
    np.minimum.at(skin, hp[sel], hd[sel])
    skin[~np.isfinite(skin)] = np.nan
    return first, skin.reshape(H, W)


def skin_as_band_stars(tri, fr, mask):
    """band_stars.py's skin read off an STL: at each pixel the shallowest
    head-facing triangle under it, its corners' depths interpolated in map x, y."""
    H, W, px, h = fr.H, fr.W, fr.px, fr.h
    M = fr.to_map(tri.reshape(-1, 3)).reshape(-1, 3, 3)
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-30
    radial = (nrm[:, :2] * fr.N(fr.theta(M[:, :, 0].mean(1)))).sum(1)
    M = M[radial < -0.01]
    out = np.full(H * W, np.inf)
    xs, ys = M[:, :, 0] / px - 0.5, (h - M[:, :, 1]) / px - 0.5
    c0 = np.clip(np.floor(xs.min(1)).astype(int), 0, W - 1)
    c1 = np.clip(np.ceil(xs.max(1)).astype(int), 0, W - 1)
    r0 = np.clip(np.floor(ys.min(1)).astype(int), 0, H - 1)
    r1 = np.clip(np.ceil(ys.max(1)).astype(int), 0, H - 1)
    idx = np.arange(len(M))
    for ch in np.array_split(idx, max(1, len(idx) // 3000)):
        nc, nr = c1[ch] - c0[ch] + 1, r1[ch] - r0[ch] + 1
        cnt = nc * nr
        tid = np.repeat(ch, cnt)
        k = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        cc = np.repeat(c0[ch], cnt) + k % np.repeat(nc, cnt)
        rr = np.repeat(r0[ch], cnt) + k // np.repeat(nc, cnt)
        m = mask[rr, cc]
        tid, cc, rr = tid[m], cc[m], rr[m]
        (xa, xb, xc), (ya, yb, yc) = xs[tid].T, ys[tid].T
        det = (yb - yc) * (xa - xc) + (xc - xb) * (ya - yc)
        ok = np.abs(det) > 1e-14
        det = np.where(ok, det, 1.0)
        l1 = ((yb - yc) * (cc - xc) + (xc - xb) * (rr - yc)) / det
        l2 = ((yc - ya) * (cc - xc) + (xa - xc) * (rr - yc)) / det
        l3 = 1 - l1 - l2
        ins = ok & (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
        dz = l1 * M[tid, 0, 2] + l2 * M[tid, 1, 2] + l3 * M[tid, 2, 2]
        np.minimum.at(out, (rr * W + cc)[ins], dz[ins])
    out[~np.isfinite(out)] = np.nan
    return out.reshape(H, W)


def point_tri_dist(P, A, B, C):
    """Distance from points P to triangles (A, B, C), row by row (Ericson's closest point)."""
    ab, ac, ap = B - A, C - A, P - A
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = P - B
    d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = P - C
    d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4
    vb = d5 * d2 - d1 * d6
    vc = d1 * d4 - d3 * d2
    den = va + vb + vc
    den = np.where(np.abs(den) < 1e-30, 1e-30, den)
    v, w = vb / den, vc / den
    Q = A + ab * v[:, None] + ac * w[:, None]
    # region tests, each overriding the interior answer
    m = (d1 <= 0) & (d2 <= 0)
    Q[m] = A[m]
    m = (d3 >= 0) & (d4 <= d3)
    Q[m] = B[m]
    m = (d6 >= 0) & (d5 <= d6)
    Q[m] = C[m]
    m = (vc <= 0) & (d1 >= 0) & (d3 <= 0)
    t = np.clip(d1 / np.where(np.abs(d1 - d3) < 1e-30, 1e-30, d1 - d3), 0, 1)
    Q[m] = (A + ab * t[:, None])[m]
    m = (vb <= 0) & (d2 >= 0) & (d6 <= 0)
    t = np.clip(d2 / np.where(np.abs(d2 - d6) < 1e-30, 1e-30, d2 - d6), 0, 1)
    Q[m] = (A + ac * t[:, None])[m]
    m = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0)
    den2 = (d4 - d3) + (d5 - d6)
    t = np.clip((d4 - d3) / np.where(np.abs(den2) < 1e-30, 1e-30, den2), 0, 1)
    Q[m] = (B + (C - B) * t[:, None])[m]
    return np.linalg.norm(P - Q, axis=1)


def dist_to_mesh(P, tri, cell=0.5):
    """Distance from each point to a triangle mesh, by a uniform grid of the triangles' boxes."""
    lo = tri.min(1) - 1e-3
    hi = tri.max(1) + 1e-3
    o = np.minimum(lo.min(0), P.min(0)) - 1.0
    ilo = np.floor((lo - o) / cell).astype(int)
    ihi = np.floor((hi - o) / cell).astype(int)
    grid = {}
    for k in range(len(tri)):
        for i in range(ilo[k, 0], ihi[k, 0] + 1):
            for j in range(ilo[k, 1], ihi[k, 1] + 1):
                for l in range(ilo[k, 2], ihi[k, 2] + 1):
                    grid.setdefault((i, j, l), []).append(k)
    key = np.floor((P - o) / cell).astype(int)
    out = np.full(len(P), np.inf)
    order = np.lexsort((key[:, 2], key[:, 1], key[:, 0]))
    ks = key[order]
    br = np.flatnonzero(np.r_[True, (np.diff(ks, axis=0) != 0).any(1)])
    br = np.r_[br, len(order)]
    for a, b in zip(br[:-1], br[1:]):
        cand = grid.get(tuple(ks[a]), [])
        if not cand:
            continue
        pi = order[a:b]
        cand = np.asarray(cand)
        PP = np.repeat(P[pi], len(cand), axis=0)
        T = np.tile(cand, len(pi))
        d = point_tri_dist(PP, tri[T, 0], tri[T, 1], tri[T, 2]).reshape(len(pi), len(cand))
        out[pi] = d.min(1)
    return out


# =================================================================== checks
def read_map(name, fr):
    v = np.asarray(Image.open(os.path.join(HERE, "band_stars_%s.png" % name))).astype(np.float64)
    mask = np.asarray(Image.open(os.path.join(HERE, "band_stars_%s_mask.png" % name))) > 127
    return (1.0 - v / 65535.0) * 1.0, mask


def flat_mask(f, r=FLAT_R, tol=FLAT_TOL):
    k = 2 * r + 1
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    fp = np.hypot(xx, yy) <= r + 1e-9
    hi = ndi.maximum_filter(f, footprint=fp, mode="nearest")
    lo = ndi.minimum_filter(f, footprint=fp, mode="nearest")
    return (hi - lo) <= tol, k


def check_depth(fmap, mask, cad, canvas):
    flat, _k = flat_mask(fmap)
    face = mask & np.isfinite(cad)
    surf = face & flat & (fmap <= FLAT_TOL)
    floor = face & flat & (fmap > EPS)
    wall = face & ~flat & ((fmap > FLAT_TOL) | (cad > FLAT_TOL) | ndi.binary_dilation(fmap > FLAT_TOL, structure=np.ones((3, 3))))
    diff = cad - fmap
    lo = ndi.minimum_filter(fmap, size=3, mode="nearest")
    hi = ndi.maximum_filter(fmap, size=3, mode="nearest")
    unexpl = wall & ((cad < lo - 0.01) | (cad > hi + 0.01))
    mfp, cfp = face & (fmap > EPS), face & (cad > EPS)
    dis = mfp ^ cfp
    near_m = ndi.binary_dilation(mfp, structure=np.ones((3, 3)))
    near_c = ndi.binary_dilation(cfp, structure=np.ones((3, 3)))
    beyond = (cfp & ~near_m) | (mfp & ~near_c)
    w = np.abs(diff[wall])
    pct = np.percentile(w, [50, 95, 99]) if w.size else [0, 0, 0]
    jw = np.unravel_index(int(np.argmax(np.where(wall, np.abs(diff), -1))), diff.shape)
    return {
        "face_pixels": int(mask.sum()), "face_pixels_with_no_hit": int((mask & ~np.isfinite(cad)).sum()),
        "surface_pixels": int(surf.sum()), "surface_max_diff_mm": round(float(np.abs(diff[surf]).max()), 4),
        "floor_pixels": int(floor.sum()), "floor_max_diff_mm": round(float(np.abs(diff[floor]).max()), 4) if floor.any() else 0.0,
        "floor_and_surface_rule": "map flat within %d px (%.2f mm) to %.0e; |CAD - map| <= 0.01" % (FLAT_R, FLAT_R * 0.05, FLAT_TOL),
        "wall_pixels": int(wall.sum()), "wall_max_diff_mm": round(float(w.max()), 4) if w.size else 0.0,
        "wall_max_diff_at_px": [int(jw[0]), int(jw[1])],
        "wall_diff_percentiles_50_95_99_mm": [round(float(x), 4) for x in pct],
        "wall_mean_signed_diff_mm": round(float(diff[wall].mean()), 5) if w.size else 0.0,
        "wall_px_outside_the_maps_own_3x3_range_by_0.01": int(unexpl.sum()),
        "footprint_px_map": int(mfp.sum()), "footprint_px_cad": int(cfp.sum()),
        "footprint_px_disagree": int(dis.sum()), "footprint_px_more_than_one_px_off": int(beyond.sum()),
        "cad_cut_px_outside_canvas": int((cfp & ~canvas).sum()),
    }


def canvas_for(name):
    """The canvas band_stars.py lays the stars out on, for this cover's STL."""
    import band_stars as BS
    cov = BS.covers()
    base = name[:-2] if name.endswith(("_R", "_L")) else name
    mir, bolts, _t0, _t1 = cov[base]
    if name.endswith("_L"):
        bolts = [-b for b in bolts]
    face = BS.Face(name, "wood_" + name, bolts, symmetric=not mir)
    return face.canvas


def shade(d, mask):
    h = -ndi.gaussian_filter(np.where(mask, d, 0.0), 0.9)
    gy, gx = np.gradient(h, 0.05)
    n = np.dstack([-gx * 0.55, gy * 0.55, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    L = np.array([-0.55, 0.60, 0.58])
    L /= np.linalg.norm(L)
    s = np.clip((n * L).sum(2), 0, 1) / L[2]
    s = np.clip(s, 0, 1.25) * (1.0 - 0.45 * np.clip(d / 1.0, 0, 1))
    col = np.array([206, 156, 102], float)[None, None] * (0.30 + 0.70 * s[..., None])
    col[~mask] = (30, 32, 38)
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))


def diff_image(diff, mask):
    a = np.clip(diff / 0.05, -1, 1)
    img = np.zeros(diff.shape + (3,))
    img[..., 0] = np.where(a > 0, 255 * a, 0)
    img[..., 2] = np.where(a < 0, -255 * a, 0)
    img[..., 1] = 255 * (1 - np.abs(a)) * 0.15
    img[~mask] = (30, 32, 38)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


# =================================================================== one cover
def blank_parts():
    sp = importlib.util.spec_from_file_location("headband", os.path.join(HB_DIR, "headband.py"))
    HB = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(HB)
    return {nm: sol for nm, sol, _on in HB.wood_cover_parts()}


def blank_is_the_measured_one(name, solid):
    """Export the blank with headband.py's own export_stl settings and compare it
    with headband/stl/<name>.stl, byte for byte, or else as a triangle set."""
    tmp = os.path.join(tempfile.gettempdir(), "band_stars_cad_blank_check")
    os.makedirs(tmp, exist_ok=True)
    p = os.path.join(tmp, name + ".stl")
    export_stl(solid, p)
    a, b = open(p, "rb").read(), open(os.path.join(STL_DIR, name + ".stl"), "rb").read()
    if a == b:
        return {"byte_identical": True}
    ta, tb = read_stl(p), read_stl(os.path.join(STL_DIR, name + ".stl"))
    if len(ta) != len(tb):
        return {"byte_identical": False, "same_triangle_count": False}
    ka = np.sort(np.round(np.sort(ta.reshape(len(ta), 9), axis=1), 4), axis=0)
    kb = np.sort(np.round(np.sort(tb.reshape(len(tb), 9), axis=1), 4), axis=0)
    return {"byte_identical": False, "triangle_set_max_diff_mm": float(np.abs(ka - kb).max()),
            "volume_diff_mm3": abs(stl_volume(ta) - stl_volume(tb))}


def do_cover(name, cv, blank):
    t_start = time.time()
    fr = Frame(cv["frame"])
    rep = {"cover": name, "stl_out": os.path.relpath(os.path.join(OUT_STL, "wood_%s.stl" % name), MECH),
           "step_out": os.path.relpath(os.path.join(OUT_STEP, "wood_%s.step" % name), MECH)}
    # the frame read back against the JSON's own band points
    s0 = cv["strokes"][0]
    rep["frame_vs_json_band_xyz_mm"] = float(np.abs(fr.phi(np.column_stack([np.asarray(s0["map_xy"]), np.zeros(len(s0["map_xy"]))]))
                                                    - np.asarray(s0["band_xyz"])).max())
    rep["blank"] = blank_is_the_measured_one("wood_" + name, blank)
    if not (rep["blank"].get("byte_identical") or (rep["blank"].get("triangle_set_max_diff_mm", 1) <= 5e-4 and
                                                  rep["blank"].get("volume_diff_mm3", 1) < 1e-3)):
        raise SystemExit("%s: headband.py no longer reproduces headband/stl/wood_%s.stl; stopping" % (name, name))
    t = time.time()
    tools, f_cad_expect, info = build_tools(cv, fr)
    rep["tools"] = dict(info, flat_solids=len(tools), seconds=round(time.time() - t, 1))
    print("  %-16s %4d flat tools (%s)" % (name, len(tools), ", ".join("%s %s" % (k, v) for k, v in info.items()
                                                                         if isinstance(v, int) and v)), flush=True)
    t = time.time()
    flat, flat_depth, refused, ngroups = fuse_all(tools, fr, f_cad_expect)
    rep["flat_union"] = {"valid": bool(flat.is_valid), "solids": len(flat.solids()), "faces": len(flat.faces()),
                         "tools_fused_in_again": refused, "groups_fused_apart": ngroups[0], "groups_fused_one_tool_at_a_time": ngroups[1],
                         "vs_its_tools_rendered_max_mm": round(float(np.abs(flat_depth - f_cad_expect).max()), 4),
                         "seconds": round(time.time() - t, 1)}
    if rep["flat_union"]["vs_its_tools_rendered_max_mm"] > 0.01:
        raise RuntimeError("%s: the flat union differs from its tools by %.3f mm" % (name, rep["flat_union"]["vs_its_tools_rendered_max_mm"]))
    if not flat.is_valid:
        raise RuntimeError("%s: the flat union is not valid" % name)
    t = time.time()
    bent = wrap(flat, fr)
    rep["wrapped"] = {"valid": bool(bent.is_valid), "largest_tolerance_mm": round(max_tol(bent), 6),
                      "seconds": round(time.time() - t, 1)}
    if not bent.is_valid:
        raise RuntimeError("%s: the wrapped cut is not valid" % name)
    t = time.time()
    eng = blank.cut(bent)
    sols = eng.solids()
    v_blank, v_eng = volume(blank), volume(eng)
    rep["engraved"] = {"valid": bool(eng.is_valid), "solids": len(sols), "faces": len(eng.faces()),
                       "blank_volume_mm3": round(v_blank, 4), "engraved_volume_mm3": round(v_eng, 4),
                       "seconds": round(time.time() - t, 1)}
    if len(sols) != 1 or not eng.is_valid:
        raise RuntimeError("%s: the engraved cover is not one valid solid (%d solids)" % (name, len(sols)))
    eng = sols[0]
    os.makedirs(OUT_STL, exist_ok=True)
    os.makedirs(OUT_STEP, exist_ok=True)
    stl_path = os.path.join(OUT_STL, "wood_%s.stl" % name)
    step_path = os.path.join(OUT_STEP, "wood_%s.step" % name)
    export_step(eng, step_path, timestamp="2026-12-02T00:00:00")
    # ---- f: the STEP read back
    back = import_step(step_path)
    bs = back.solids()
    # the STL is meshed from the STEP as read back (README, "Band covers: stars in CAD", "The build: B-rep")
    dropped, stl_tol, stl_ms, stl_off = write_stl(bs[0] if len(bs) == 1 else eng, stl_path, clean=True, limit=STL_LIMIT, minsizes=STL_MINSIZES)
    v_back = volume(bs[0]) if len(bs) == 1 else volume(back)
    rep["f_step"] = {"solids": len(bs), "valid": bool(back.is_valid), "volume_mm3": round(v_back, 4),
                     "volume_diff_mm3": round(abs(v_back - v_eng), 6), "size_mb": round(os.path.getsize(step_path) / 1e6, 2)}
    rep["f_step"]["pass"] = bool(len(bs) == 1 and back.is_valid and abs(v_back - v_eng) <= 0.01)
    # ---- d: one valid solid; the STL closed and manifold
    tri = read_stl(stl_path)
    man = manifold(tri)
    rep["d_closed_valid"] = dict(man, brep_valid=bool(eng.is_valid), brep_solids=1, zero_area_triangles_left_out_of_the_stl=dropped,
                                 stl_deflection_mm=stl_tol, stl_min_size_mm=stl_ms or "the mesher's own", stl_facets_off_the_surface_max_mm=round(stl_off, 5),
                                 stl_facets_rule="each triangle's centroid and edge midpoints within %.3f of its face's surface" % STL_LIMIT)
    # ---- a: depth against the map, along the face normal at every map pixel centre
    fmap, mask = read_map(name, fr)
    canvas = canvas_for(name)
    cad, skin = ray_hits(tri, fr, mask, want_skin=True)
    a = check_depth(fmap, mask, cad, canvas)
    a["pass"] = bool(a["face_pixels_with_no_hit"] == 0 and a["surface_max_diff_mm"] <= 0.01 and a["floor_max_diff_mm"] <= 0.01 and
                     a["wall_px_outside_the_maps_own_3x3_range_by_0.01"] == 0 and a["footprint_px_more_than_one_px_off"] == 0 and
                     a["cad_cut_px_outside_canvas"] == 0)
    rep["a_depth"] = a
    # the expected CAD (the renderer's field of the solids as built) against the STL: what the build itself changes
    rep["a_depth"]["cad_vs_its_own_tools_rendered_max_mm"] = round(float(np.nanmax(np.abs(np.where(mask, cad - f_cad_expect, 0)))), 4)
    # ---- b: nothing else changed
    M = fr.to_map(tri.reshape(-1, 3))
    V = tri.reshape(-1, 3)
    uniq, ui = np.unique(V.astype(np.float32), axis=0, return_index=True)
    Vu, Mu = V[ui], M[ui]
    fp = ndi.binary_dilation(fmap > EPS, structure=np.ones((5, 5)))
    col = np.clip(np.floor(Mu[:, 0] / fr.px).astype(int), 0, fr.W - 1)
    row = np.clip(np.floor((fr.h - Mu[:, 1]) / fr.px).astype(int), 0, fr.H - 1)
    inmap = (Mu[:, 0] >= 0) & (Mu[:, 0] <= fr.w) & (Mu[:, 1] >= 0) & (Mu[:, 1] <= fr.h)
    engr = inmap & fp[row, col] & (Mu[:, 2] > -0.01) & (Mu[:, 2] < 0.7)
    tb = read_stl(os.path.join(STL_DIR, "wood_%s.stl" % name))
    tref = mesh_tris(step_round_trip(blank, "wood_" + name), stl_tol, STL_ANG, stl_ms)   # the blank meshed as the engraved STL is
    d_ref = dist_to_mesh(Vu, tref)
    d_exact = d_ref.copy()
    near = np.flatnonzero(~engr & (d_ref > 0.0005))           # measured to the blank's own surfaces instead
    if len(near):
        from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
        surfs = []
        for fc in blank.faces():
            bb = fc.bounding_box()
            surfs.append((np.array([bb.min.X, bb.min.Y, bb.min.Z]) - 0.01, np.array([bb.max.X, bb.max.Y, bb.max.Z]) + 0.01,
                          BRep_Tool.Surface_s(fc.wrapped)))
        for i in near:
            q = Vu[i]
            best = np.inf
            for lo_, hi_, srf in surfs:
                if (q >= lo_).all() and (q <= hi_).all():
                    pr = GeomAPI_ProjectPointOnSurf(gp_Pnt(*q), srf)
                    if pr.NbPoints():
                        best = min(best, pr.LowerDistance())
            d_exact[i] = min(best, d_ref[i])
    out_dev = d_exact[~engr]
    dc = ndi.distance_transform_edt(~canvas) * fr.px
    really = engr & (d_ref > 0.001)
    cc = np.clip(np.round(Mu[:, 0] / fr.px - 0.5).astype(int), 0, fr.W - 1)
    rr = np.clip(np.round((fr.h - Mu[:, 1]) / fr.px - 0.5).astype(int), 0, fr.H - 1)
    beyond = dc[rr, cc][really] if really.any() else np.zeros(1)
    rep["b_unchanged"] = {
        "vertices": int(len(Vu)), "vertices_outside_the_footprint": int((~engr).sum()),
        "outside_footprint_max_dev_from_blank_mm": round(float(out_dev.max()), 6),
        "outside_footprint_max_dev_from_blank_mesh_mm": round(float(d_ref[~engr].max()), 6),
        "outside_footprint_vertices_measured_to_the_blank_surfaces": int(len(near)),
        "blank_reference": ("the blank solid from headband.py meshed as the engraved STL is; a vertex off that mesh by more than "
                            "0.0005 is projected onto the blank's own surfaces instead"),
        "footprint_rule": "map footprint dilated by 2 px, from 0.01 over the face to 0.7 under it",
        "engraving_vertices_off_the_blank": int(really.sum()),
        "engraving_vertices_beyond_the_canvas_mm": round(float(beyond.max()), 4),
        "cad_cut_px_outside_canvas": a["cad_cut_px_outside_canvas"],
    }
    rep["b_unchanged"]["pass"] = bool(out_dev.max() <= 0.001 and a["cad_cut_px_outside_canvas"] == 0 and beyond.max() <= 0.036)
    # ---- d, continued: self-crossings, on this STL and on headband.py's blank STL, and whether any is in the engraving
    Vw, Fw = welded(tri)
    xp, xs = tri_crossings(Vw, Fw)
    xv = np.unique(Fw[xp.ravel()]) if len(xp) else np.zeros(0, int)
    xm = fr.to_map(Vw[xv]) if len(xv) else np.zeros((0, 3))
    xc = np.clip(np.floor(xm[:, 0] / fr.px).astype(int), 0, fr.W - 1)
    xr = np.clip(np.floor((fr.h - xm[:, 1]) / fr.px).astype(int), 0, fr.H - 1)
    x_in = (xm[:, 0] >= 0) & (xm[:, 0] <= fr.w) & (xm[:, 1] >= 0) & (xm[:, 1] <= fr.h) & fp[xr, xc] & (xm[:, 2] > -0.01) & (xm[:, 2] < 0.7)
    v_in = np.zeros(len(Vw), bool)
    v_in[xv] = x_in
    p_in = v_in[Fw[xp]].reshape(len(xp), -1).any(1) if len(xp) else np.zeros(0, bool)
    Vb, Fb = welded(tb)
    xb, xbs = tri_crossings(Vb, Fb)
    d_fp = ndi.distance_transform_edt(~(fmap > EPS)) * fr.px
    ins = (xm[:, 0] >= 0) & (xm[:, 0] <= fr.w) & (xm[:, 1] >= 0) & (xm[:, 1] <= fr.h)
    rep["d_closed_valid"].update({
        "self_crossing_triangle_pairs": int(len(xp)),
        "self_crossing_pairs_by_shared_corners_0_1_2": np.bincount(xs, minlength=3).tolist(),
        "self_crossing_pairs_in_the_engraving": int(p_in.sum()),
        "self_crossings_band_z_mm": [round(float(Vw[xv, 2].min()), 3), round(float(Vw[xv, 2].max()), 3)] if len(xv) else [],
        "self_crossings_least_distance_to_the_footprint_on_the_map_mm": (
            round(float(d_fp[xr, xc][ins].min()), 2) if ins.any() else ("all off the map" if len(xv) else None)),
        "self_crossing_triangles_largest_edge_mm": (
            round(float(np.linalg.norm(Vw[Fw[xp.ravel()]] - np.roll(Vw[Fw[xp.ravel()]], 1, axis=1), axis=2).max()), 4) if len(xp) else 0.0),
        "blank_stl_self_crossing_triangle_pairs": int(len(xb)),
        "blank_stl_self_crossing_pairs_by_shared_corners_0_1_2": np.bincount(xbs, minlength=3).tolist(),
        "self_crossing_rule": ("an edge that shares no corner with the other triangle passes through its inside (pairs sharing 0 or 1 "
                               "corner), or two triangles that share an edge are folded back onto each other (normals within 2.6 deg "
                               "of opposite); none in the engraving: no corner of a crossing pair in the map footprint grown 2 px, "
                               "from 0.01 over the face to 0.7 under it")})
    dv = rep["d_closed_valid"]
    dv["pass"] = bool(eng.is_valid and man["edges_not_in_two_triangles"] == 0 and man["directed_edges_repeated"] == 0 and
                      man["edges_without_their_reverse"] == 0 and man["zero_area_triangles"] == 0 and
                      man["triangles_with_repeated_corners"] == 0 and stl_off <= STL_LIMIT and dv["self_crossing_pairs_in_the_engraving"] == 0)
    # ---- c: volume
    kap = fr.curvature(fr.mesh()[0])
    vol_map = float((fmap * mask).sum() * fr.px ** 2)
    vol_map_c = float(((fmap - fmap ** 2 * kap / 2.0) * mask).sum() * fr.px ** 2)
    vol_cad = v_blank - v_eng
    cutpx_c = mask & np.isfinite(cad) & ((fmap > EPS) | (cad > EPS))
    vol_ray = float(np.where(cutpx_c, cad - cad ** 2 * kap / 2.0, 0.0).sum() * fr.px ** 2)
    vol_stl = stl_volume(tref) - stl_volume(tri)
    rep["c_volume"] = {"cut_volume_cad_mm3": round(vol_cad, 4), "cut_volume_stl_mm3": round(vol_stl, 4), "stl_volume_note": "the blank meshed as the engraved STL, less the engraved STL",
                       "cut_volume_map_mm3": round(vol_map, 4), "cut_volume_map_curvature_corrected_mm3": round(vol_map_c, 4),
                       "cut_volume_stl_depths_over_the_cut_pixels_curvature_corrected_mm3": round(vol_ray, 4),
                       "cad_vs_map_pct": round(100 * (vol_cad - vol_map) / vol_map, 3),
                       "cad_vs_map_corrected_pct": round(100 * (vol_cad - vol_map_c) / vol_map_c, 3)}
    rep["c_volume"]["pass"] = bool(abs(vol_cad - vol_map) <= 0.02 * vol_map)
    # ---- e: least wood left, on the engraved STL itself
    cutpx = mask & ((fmap > EPS) | (cad > EPS))
    wood = np.where(cutpx, skin - cad, np.nan)
    j = np.unravel_index(int(np.nanargmin(wood)), wood.shape)
    jm = json.load(open(os.path.join(HERE, "band_stars_%s.json" % name)))["checks"]
    X, Y = fr.mesh()
    skin_bs = skin_as_band_stars(tri, fr, mask)                # the same STL, its skin read band_stars.py's way
    wood_bs = np.where(cutpx, skin_bs - cad, np.nan)
    jb = np.unravel_index(int(np.nanargmin(wood_bs)), wood_bs.shape)
    at = jm["least_wood_left_at"]
    ja = (int((fr.h - at["y_mm"]) / fr.px), int(at["x_mm"] / fr.px))
    ja = min(((ja[0] + a, ja[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1)), key=lambda q: abs(fmap[q] - at["depth_mm"]))
    rep["e_least_wood"] = {"least_wood_left_mm": round(float(wood[j]), 4), "at_map_xy": [round(float(X[j]), 2), round(float(Y[j]), 2)],
                           "depth_there_mm": round(float(cad[j]), 4), "json_least_wood_left_mm": jm["least_wood_left_mm"],
                           "json_at_map_xy": [at["x_mm"], at["y_mm"]],
                           "along_the_normal_minus_json_mm": round(float(wood[j]) - jm["least_wood_left_mm"], 4),
                           "least_wood_band_stars_way_mm": round(float(wood_bs[jb]), 4),
                           "band_stars_way_minus_json_mm": round(float(wood_bs[jb]) - jm["least_wood_left_mm"], 4),
                           "at_the_json_point": {"map_depth_mm": round(float(fmap[ja]), 4), "cad_depth_mm": round(float(cad[ja]), 4),
                                                 "skin_along_the_normal_mm": round(float(skin[ja]), 4),
                                                 "skin_band_stars_way_mm": round(float(skin_bs[ja]), 4)},
                           "cut_px_with_no_surface_under": int((cutpx & ~np.isfinite(skin)).sum())}
    ew = rep["e_least_wood"]
    ew["pass"] = bool(wood[j] >= SKIN_MIN and wood_bs[jb] >= SKIN_MIN and abs(wood_bs[jb] - jm["least_wood_left_mm"]) <= 0.01 and
                      abs(cad[ja] - fmap[ja]) <= 0.01 and wood[j] >= jm["least_wood_left_mm"] - 0.01 and
                      ew["cut_px_with_no_surface_under"] == 0)
    ew["pass_rule"] = ("along the normal >= 1.2 and never under the JSON's by more than 0.01; read band_stars.py's way on this STL, "
                       ">= 1.2 and within 0.01 of the JSON's; the CAD's depth at the JSON's point within 0.01 of the map's")
    # ---- g: the JSON rendered back
    fj, own = render_json(cv, fr)
    dif = np.where(mask, fmap - fj, 0.0)
    worst_own, n_own, n_kind, worst_kind = 0.0, 0, {}, {}
    for kind, P, d in own:
        if kind == "pocket":
            P, hls = P
            XY = np.column_stack([X.ravel(), Y.ravel()])
            ins = inside(XY, P)
            for hl in hls:
                ins &= ~inside(XY, hl)
            ins = ins.reshape(X.shape) & mask
            vals = np.concatenate([fmap[ins], fj[ins]]) if ins.any() else np.zeros(0)
            q = P
        else:
            q = P
            vals = np.zeros(0)
        cc = np.clip((np.asarray(q)[:, 0] / fr.px).astype(int), 0, fr.W - 1)
        rr = np.clip(((fr.h - np.asarray(q)[:, 1]) / fr.px).astype(int), 0, fr.H - 1)
        vals = np.concatenate([vals, fmap[rr, cc], fj[rr, cc]])
        sh = float(d - vals.min()) if vals.size else 0.0              # short of its depth, as band_stars' own check
        worst_own = max(worst_own, sh)
        n_own += int(sh > 0.01)
        n_kind[kind] = n_kind.get(kind, 0) + 1
        worst_kind[kind] = max(worst_kind.get(kind, 0.0), sh)
    rep["g_render_back"] = {"map_deeper_than_render_max_mm": round(float(dif.max()), 4),
                            "render_deeper_than_map_max_mm": round(float(-dif.min()), 4),
                            "moves_reach_their_depth_worst_mm": round(worst_own, 4), "moves_off_their_depth_by_over_0.01": n_own,
                            "moves_checked": n_kind, "moves_reach_their_depth_worst_by_kind_mm": {k: round(v, 4) for k, v in worst_kind.items()},
                            "tolerances_mm": {"own_points": 0.01, "anywhere": 0.03}}
    rep["g_render_back"]["pass"] = bool(dif.max() <= 0.03 and -dif.min() <= 0.03 and n_own == 0)
    rep["all_pass"] = all(rep[k]["pass"] for k in ("a_depth", "b_unchanged", "c_volume", "d_closed_valid", "e_least_wood",
                                                    "f_step", "g_render_back"))
    rep["seconds"] = round(time.time() - t_start, 1)
    with open(os.path.join(HERE, "band_stars_cad_%s.json" % name), "w") as fh:
        json.dump(rep, fh, indent=1, allow_nan=False)
    print("  %-16s %s  %d tri  floors %.4f surface %.4f walls %.3f (unexplained %d)  fp off %d (>1px %d)  vol %.3f/%.3f  wood %.3f/%.3f  %.0f s" % (
        name, "PASS" if rep["all_pass"] else "FAIL", man["triangles"], a["floor_max_diff_mm"], a["surface_max_diff_mm"],
        a["wall_max_diff_mm"], a["wall_px_outside_the_maps_own_3x3_range_by_0.01"], a["footprint_px_disagree"],
        a["footprint_px_more_than_one_px_off"], vol_cad, vol_map, wood[j], jm["least_wood_left_mm"], rep["seconds"]), flush=True)
    return rep, (fmap, mask, cad)


def picture(rows, path):
    font = ImageFont.load_default(size=22) if hasattr(ImageFont, "load_default") else None
    k = 0.5                                                   # 10 px a mm
    tiles = []
    for name, (fmap, mask, cad) in rows:
        c = np.where(np.isfinite(cad), cad, 0.0)
        a = shade(c, mask)
        b = shade(fmap, mask)
        d = diff_image(np.where(mask, c - fmap, 0.0), mask)
        tiles.append((name, [im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS) for im in (a, b, d)]))
    pad = 20
    Wd = max(sum(t.width for t in ims) + 4 * pad for _n, ims in tiles)
    Hd = 70 + sum(ims[0].height + 50 for _n, ims in tiles) + pad
    img = Image.new("RGB", (Wd, Hd), (12, 13, 17))
    dr = ImageDraw.Draw(img)
    dr.text((pad, 15), "Band covers, star chart in CAD: the engraved STL hill-shaded (from its own triangles), the depth map, "
            "and STL - map (red deeper, blue shallower, full colour at 0.05 mm)", font=font, fill=(235, 220, 170))
    y = 60
    for name, ims in tiles:
        x = pad
        for lab, im in zip(("%s: engraved STL" % name, "depth map", "STL - map"), ims):
            dr.text((x, y), lab, font=font, fill=(220, 220, 225))
            img.paste(im, (x, y + 28))
            x += im.width + pad
        y += ims[0].height + 50
    img.save(path)


def main():
    t0 = time.time()
    J = json.load(open(STROKES))
    want = [a for a in sys.argv[1:] if not a.startswith("-")] or list(J["covers"].keys())
    blanks = blank_parts()
    reps, rows = {}, []
    for name in want:
        rep, fields = do_cover(name, J["covers"][name], blanks["wood_" + name])
        reps[name] = rep
        if not name.endswith("_L"):
            rows.append((name, fields))
    if rows and len(want) == len(J["covers"]):
        picture(rows, os.path.join(HERE, "band_stars_cad_check.png"))
    ok = all(r["all_pass"] for r in reps.values())
    print("%s in %.0f s" % ("ALL CHECKS PASS" if ok else "SOME CHECKS FAILED", time.time() - t0))


if __name__ == "__main__":
    main()
