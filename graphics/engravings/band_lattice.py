"""Guilloche "lattice" engraving for the headband's wooden band covers, as
depth maps only (nothing here talks to CAD). Run:

    ~/.local/share/crown-cad/bin/python -I graphics/engravings/band_lattice.py

Writes, next to this file, band_lattice_<cover>.png, _mask.png and .json for
the keystone and plate1, plate2 and plate1_short, R and L (L is R mirrored),
and band_lattice_preview.png. README.md, "Band covers: lattice", has the
design, the rules and the checks; the numbers below point to it.
"""
import json
import math
import os
import re
import struct
import sys
import time
import types

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)              # python -I leaves this folder off the path
import contours as C                  # noqa: E402
import depthmaps as DM                # noqa: E402  (cutter, shading, font)

HB_PY = os.path.normpath(os.path.join(HERE, "..", "..", "hardware", "cad", "headband", "headband.py"))
STL_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "hardware", "cad", "headband", "stl"))


def _headband():
    """headband.py run headless, build123d stubbed, as master/tools/cap_shapes.py does."""
    stub = types.ModuleType("build123d")
    for nm in ("Align", "Axis", "Box", "Circle", "Cone", "Cylinder", "Plane", "Polyline", "Pos", "Vector",
               "RectangleRounded", "Spline", "export_stl", "extrude", "fillet", "sweep", "make_face", "mirror"):
        setattr(stub, nm, type(nm, (), {}))
    saved = sys.modules.get("build123d")
    sys.modules["build123d"] = stub
    try:
        ns = {"__name__": "headband_headless", "__file__": HB_PY}
        exec(open(HB_PY).read(), ns)
    finally:
        if saved is None:
            del sys.modules["build123d"]
        else:
            sys.modules["build123d"] = saved
    return ns


HB = _headband()

# ------------------------------------------------------------------ the face
PX = DM.PX                            # 0.05 mm a pixel, as every map here
BLACK = DM.MAX_DEPTH_WOOD             # 1.0 mm is black, as the plate maps
W_FACE = HB["BAND_T"] + HB["WOOD_T"]  # the outer face, out from the skin line
TOP, BOT = HB["_cover_tb"]()
KERF = (BOT + HB["WOOD_KERF_LIP"], BOT + HB["WOOD_KERF_LIP"] + HB["WOOD_KERF_W"])
ROLL_R = HB["WOOD_ROLL"]              # the face's round from the top, the ends, the hollow
BOTTOM_R = HB["WOOD_R"]               # ... and along the bottom
ROLLED = ("top", "corner_top", "end", "end_open", "hollow", "corner_bot", "corner_open")
FACE_TOL = 0.0025                     # an STL vertex this close under W_FACE is on the face

# ------------------------------------------------------------------ the rules (README, "Band covers: lattice")
ROLL_CLEAR = 0.8                      # cut to where a roll starts
CSK_CLEAR = 1.0                       # cut to a countersink's rim
CSK_CLEAR_PROUD = 1.5                 # ... where the leaning bolt's head stands proud
PROUD = ("plate1", "plate1_short")    # their bolts at theta 48 and 62
KERF_CLEAR = 1.0                      # cut above the kerf's top
ANCHOR_CLEAR = 1.5                    # cut to the square anchor end
LAND_MIN = 0.30                       # wood between cuts at the surface: the rule
LAND = 0.35                           # ... what the design keeps
TIP_MAX = 0.45                        # a land under LAND_MIN only as a wedge tip where two grooves cross: 36 degrees or more
MAX_D, MAX_D_FRAME = 0.60, 0.80

# ------------------------------------------------------------------ the design (README, "Band covers: lattice")
TAN = math.tan(DM.V_HALF)
T2 = DM.T2                            # the only cutter


def hw(d):
    """Half the T2's groove width at the surface, at depth d."""
    return T2.width_at(d) / 2.0


D_FRAME = 0.60                        # the ruled border
D_RIM = 0.60                          # a medallion's rim
D_LAT = 0.40                          # the wave lines, in the ribbon and the medallions
D_STAR = 0.60                         # V-carved stars, floor
N_STRANDS = 4                         # wave lines in the ribbon, a quarter wave apart
LAMBDA = 12.0                         # the ribbon's wavelength, tuned per cover so a bolt sits on a symmetry line
H_RIB = 6.0                           # the ribbon's height (strand crest to trough), where there is room
H_MED = 4.5                           # ... kept over a medallion
MERGE_ANGLE = 35.0                    # a wave line meeting the border this steeply runs into it
R_TRI = 1.2                           # ... unless another wave line passes this close to where it meets it
H_PASS = 3.5                          # the least room over a bolt for the ribbon to pass; else a divider
DIV_LAND = 0.5                        # wood between a divider's two rules
RHO_RIB = 3.0                         # the ribbon's lower edge is rounded at least this much where it rises
MED_R_MAX, MED_R_MIN = 5.0, 3.2       # a medallion's outer edge radius
MED_STRANDS = 2                       # wave lines round a medallion: two, in counterphase
MED_SLOPE = 2.0                       # their slope where they cross, so they cross at about 53 degrees
MED_STAR_F, MED_STAR_MAX, MED_STAR_FROM = 0.28, 1.4, 4.2   # the star inside a medallion, and from what size
MED_HUB = 0.8                         # a medallion too small for a star: the waves stop this far out
STAR_R_MAX, STAR_R_MIN = 2.6, 1.1     # a pocket star's point radius
STAR_RIN = 0.36                       # inner radius of a four-point star, as depthmaps.star4
MIN_PIECE = 1.0                       # a clipped wave line shorter than this is dropped

# ------------------------------------------------------------------ cut time (~/.claude/skills/opencamlib-cam/carvera-z1/docs/feeds-and-speeds.md)
F_CUT = 1000.0                        # T2 hardwood engrave, Makera, mm/min
F_DERATE = 0.6                        # short curved moves and the 3D follow of the face
T_START = 0.3 / 60                    # the machine slowing and starting at each groove, min
F_PLUNGE = 300.0
F_RAPID = 1200.0                      # the Z1's travel ceiling
Z_CLEAR = 1.0                         # retract over the face

COVERS = [("keystone", "wood_keystone.stl", None),
          ("plate1", "wood_plate1_R.stl", "wood_plate1_L.stl"),
          ("plate2", "wood_plate2_R.stl", "wood_plate2_L.stl"),
          ("plate1_short", "wood_plate1_short_R.stl", "wood_plate1_short_L.stl")]

# ------------------------------------------------------------------ the outer face, unrolled
A_, B_ = HB["HEAD_A"], HB["HEAD_B"]
TH = np.arange(-40.0, 130.0, 0.0005)
_t = np.radians(TH)
_nx, _ny = B_ * np.sin(_t), A_ * np.cos(_t)
_nn = np.hypot(_nx, _ny)
FX = A_ * np.sin(_t) + W_FACE * _nx / _nn
FY = B_ * np.cos(_t) + W_FACE * _ny / _nn
S_TAB = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(FX), np.diff(FY)))])
S_TAB -= np.interp(0.0, TH, S_TAB)    # s = arc length along the outer face from the forehead centre


def s_of_theta(t):
    return np.interp(t, TH, S_TAB)


def theta_of_s(s):
    return np.interp(s, S_TAB, TH)


def face_xy(s):
    t = theta_of_s(s)
    return np.interp(t, TH, FX), np.interp(t, TH, FY)


def theta_w(P):
    """theta (deg) whose skin normal passes through plan points P (N x 2), and how far out."""
    x, y = P[:, 0], P[:, 1]
    t = np.arctan2(x / A_, y / B_)
    for _ in range(30):
        ex, ey = A_ * np.sin(t), B_ * np.cos(t)
        tx, ty = A_ * np.cos(t), -B_ * np.sin(t)
        g = (x - ex) * tx + (y - ey) * ty
        dg = -(tx * tx + ty * ty) + (x - ex) * (-A_ * np.sin(t)) + (y - ey) * (-B_ * np.cos(t))
        t = t - g / dg
    nx, ny = B_ * np.sin(t), A_ * np.cos(t)
    nn = np.hypot(nx, ny)
    w = (x - A_ * np.sin(t)) * nx / nn + (y - B_ * np.cos(t)) * ny / nn
    return np.degrees(t), w


def seg_points(seg, step=0.01):
    """An outline segment of headband.py's (u, z) outline, densified."""
    if seg[0] == "line":
        p, q = np.array(seg[1]), np.array(seg[2])
        n = max(2, int(math.ceil(np.hypot(*(q - p)) / step)) + 1)
        return p + (q - p) * np.linspace(0, 1, n)[:, None]
    (ax, az), (mx, mz), (bx, bz) = seg[1], seg[2], seg[3]
    dd = 2 * (ax * (mz - bz) + mx * (bz - az) + bx * (az - mz))
    cx = ((ax ** 2 + az ** 2) * (mz - bz) + (mx ** 2 + mz ** 2) * (bz - az) + (bx ** 2 + bz ** 2) * (az - mz)) / dd
    cz = ((ax ** 2 + az ** 2) * (bx - mx) + (mx ** 2 + mz ** 2) * (ax - bx) + (bx ** 2 + bz ** 2) * (mx - ax)) / dd
    r = math.hypot(ax - cx, az - cz)
    a0, am, a1 = (math.atan2(z - cz, x - cx) for x, z in ((ax, az), (mx, mz), (bx, bz)))
    tw = 2 * math.pi
    span, mid = (a1 - a0) % tw, (am - a0) % tw
    if mid > span:
        span -= tw
    n = max(3, int(math.ceil(abs(span) * r / step)) + 1)
    a = a0 + span * np.linspace(0, 1, n)
    return np.column_stack([cx + r * np.cos(a), cz + r * np.sin(a)])


def cover_plans():
    out = {}
    for keep in (True, False):
        for t0, t1, ts, nm, mir, ends in HB["wood_covers"](keep, with_ends=True):
            tag = nm if keep or nm == "keystone" else nm + "_short"
            if tag not in out:
                out[tag] = dict(t0=t0, t1=t1, ts=ts, ends=ends, plan=HB["cover_E_plan"](t0, t1, ts, ends))
    return out


def bolts_of(c):
    """Each bolt's countersink, as _wood_cover_E() cuts it: axis along the milling axis d."""
    d = c["plan"]["d"]
    out = []
    for ta in (HB["_arm_theta"](t) for t in c["ts"]):
        px, py = HB["ellipse_point"](ta)
        nx, ny = HB["ellipse_normal"](ta)
        fw = HB["_floor_w"](ta)
        lean = math.degrees(math.acos(max(-1.0, min(1.0, d[0] * nx + d[1] * ny))))
        hole_d = HB["WOOD_BOLT_LEAN_D"] if lean > HB["WOOD_BOLT_LEAN_MAX"] else HB["WOOD_BOLT_D"]
        mw = fw + (W_FACE - fw) / 2.0
        m = (px + nx * mw, py + ny * mw)
        lo, hi = 0.0, 2.0 * HB["WOOD_T"]
        for _ in range(60):
            lam = (lo + hi) / 2.0
            if HB["_radial_w"]((m[0] + d[0] * lam, m[1] + d[1] * lam), ta) < W_FACE:
                lo = lam
            else:
                hi = lam
        out.append(dict(theta=ta, lean=lean, hole_d=hole_d, seat=(m[0] + d[0] * lo, m[1] + d[1] * lo), d=d))
    return out


def csk_f(b, X, Y, Z):
    """< 0 inside a countersink or its hole, for plan points (X, Y) at band height Z."""
    d = b["d"]
    rx, ry = X - b["seat"][0], Y - b["seat"][1]
    t = rx * d[0] + ry * d[1]
    px, py = rx - t * d[0], ry - t * d[1]
    rad = np.sqrt(px * px + py * py + Z * Z)
    return rad - np.maximum(HB["WOOD_CSK_D"] / 2.0 + t, b["hole_d"] / 2.0)


# ------------------------------------------------------------------ one cover's face and canvas
class Face:
    """The outer face of an _R cover (or the keystone) unrolled along the band:
    canvas x = s_hi - s (forehead end on the right), y = band z. Pixel (i, j)
    has its centre at x = (j + 0.5) PX, z = z_hi - (i + 0.5) PX."""

    def __init__(self, tag, c):
        self.tag, self.c = tag, c
        p = c["plan"]
        self.plan = p
        e = np.array(p["e"])
        U = FX * e[0] + FY * e[1]
        sel = (TH > p["ta"] - 5) & (TH < p["tb"] + 5)
        assert np.all(np.diff(U[sel]) > 0)
        self.u2s = lambda u, U=U[sel], S=S_TAB[sel]: np.interp(u, U, S)
        self.anchor_s = None if p["arch_ends"][1] else float(s_of_theta(p["tb"]))
        self.edges = []
        for sg in p["segs"]:
            q = seg_points(sg)
            q = np.column_stack([self.u2s(q[:, 0]), q[:, 1]])
            if self.anchor_s is not None:
                q[:, 0] = np.minimum(q[:, 0], self.anchor_s)
            self.edges.append((sg[-1], q))
        poly = np.vstack([q[:-1] for _k, q in self.edges])
        self.s_lo, self.s_hi = float(poly[:, 0].min()), float(poly[:, 0].max())
        self.z_lo, self.z_hi = BOT, float(poly[:, 1].max())
        self.W = int(math.ceil((self.s_hi - self.s_lo) / PX))
        self.H = int(math.ceil((self.z_hi - self.z_lo) / PX))
        self.w, self.h = self.W * PX, self.H * PX
        self.outline = self.sz_to_xz(poly)
        xs = (np.arange(self.W) + 0.5) * PX
        zs = self.z_hi - (np.arange(self.H) + 0.5) * PX
        self.X, self.Z = np.meshgrid(xs, zs)
        self.xs, self.zs = xs, zs
        self.S = self.s_hi - self.X
        self.bolts = bolts_of(c)
        self.rim_keep = CSK_CLEAR_PROUD if tag in PROUD else CSK_CLEAR
        self._fields()

    def sz_to_xz(self, q):
        q = np.asarray(q, float)
        return np.column_stack([self.s_hi - q[:, 0], q[:, 1]])

    def to_px(self, q):
        """canvas (x, z) mm -> PIL pixel coordinates (col, row), continuous."""
        q = np.asarray(q, float)
        return np.column_stack([q[:, 0] / PX, (self.z_hi - q[:, 1]) / PX])

    def grid(self):
        """A contours.Grid on the pixel centres, y = z up: arrays flipped with [::-1]."""
        y0 = self.z_hi - (self.H - 0.5) * PX
        g = C.Grid(0.5 * PX, 0.5 * PX + (self.W - 1) * PX - 1e-7, y0, y0 + (self.H - 1) * PX - 1e-7, PX)
        assert (g.nx, g.ny) == (self.W, self.H)
        return g

    def _fields(self):
        k = 4
        img = Image.new("L", (self.W * k, self.H * k), 0)
        ImageDraw.Draw(img).polygon([tuple(p) for p in self.to_px(self.outline) * k], fill=255)
        self.inside = np.asarray(img.resize((self.W, self.H), Image.BOX)) > 127
        pts = np.column_stack([self.X.ravel(), self.Z.ravel()])
        rolled = np.vstack([self.sz_to_xz(q) for kd, q in self.edges if kd in ROLLED])
        self.rolled = rolled
        self.d_roll = cKDTree(rolled).query(pts)[0].reshape(self.X.shape)
        bottom = np.vstack([self.sz_to_xz(q) for kd, q in self.edges if kd == "bottom"])
        self.d_bottom = cKDTree(bottom).query(pts)[0].reshape(self.X.shape)
        self.d_anchor = (self.anchor_s - self.S) if self.anchor_s is not None else np.full(self.X.shape, 99.0)
        FXg, FYg = face_xy(self.S)
        self.hole = np.zeros(self.X.shape, bool)
        self.d_rim = np.full(self.X.shape, 99.0)
        for b in self.bolts:
            inside = csk_f(b, FXg, FYg, self.Z) < 0
            s_b = float(s_of_theta(b["theta"]))
            g = C.Grid(s_b - 7, s_b + 7, -7, 7, 0.01)
            GS, GZ = g.mesh()
            gx, gy = face_xy(GS)
            rim = self.sz_to_xz(np.vstack(C.contour(csk_f(b, gx, gy, GZ), g)))
            b["rim"] = rim
            b["x"], b["z"] = float(rim[:, 0].mean()), float(rim[:, 1].mean())
            b["rim_r"] = (float(np.hypot(*(rim - [b["x"], b["z"]]).T).min()),
                          float(np.hypot(*(rim - [b["x"], b["z"]]).T).max()))
            dd = cKDTree(rim).query(pts)[0].reshape(self.X.shape)
            self.d_rim = np.minimum(self.d_rim, np.where(inside, -dd, dd))
            self.hole |= inside
        self.kerf = (self.Z > KERF[0]) & (self.Z < KERF[1]) & self.inside
        # the flat face, as the plan says it: the rolls start at most a roll's radius in
        self.flat = (self.inside & ~self.hole & ~self.kerf & (self.d_roll >= ROLL_R) &
                     (self.d_bottom >= BOTTOM_R) & (self.d_anchor > 0))
        # the canvas: every cut lies in it. Its signed distance (inside > 0) is the
        # least margin to the rules, each of which is a true distance.
        sdf = np.minimum.reduce([self.d_roll - ROLL_R - ROLL_CLEAR, self.Z - (KERF[1] + KERF_CLEAR),
                                 self.d_anchor - ANCHOR_CLEAR, self.d_rim - self.rim_keep])
        self.sdf = np.where(self.inside, sdf, -1.0)
        self.canvas = self.sdf >= 0
        cols = np.where(self.canvas.any(0))[0]
        dd = self.plan["d"]
        self.lean_max = 0.0
        for j in (cols[0], cols[-1]):
            nx, ny = HB["ellipse_normal"](float(theta_of_s(self.s_hi - self.xs[j])))
            self.lean_max = max(self.lean_max, math.degrees(math.acos(max(-1.0, min(1.0, nx * dd[0] + ny * dd[1])))))

    def hwl(self, d):
        """Half a groove's width at the surface where this face leans most off the
        cutter's axis: every clearance is kept at that width."""
        return width_on_lean(d, self.lean_max) / 2.0

    def margins(self, q):
        """Per point (canvas x, z): margin to each rule, mm (>= 0 is clear)."""
        q = np.asarray(q, float)
        s = self.s_hi - q[:, 0]
        out = dict(roll=cKDTree(self.rolled).query(q)[0] - ROLL_R - ROLL_CLEAR,
                   kerf=q[:, 1] - (KERF[1] + KERF_CLEAR))
        if self.anchor_s is not None:
            out["anchor_end"] = self.anchor_s - s - ANCHOR_CLEAR
        rims = []
        for b in self.bolts:
            fx, fy = face_xy(s)
            dd = cKDTree(b["rim"]).query(q)[0]
            rims.append(np.where(csk_f(b, fx, fy, q[:, 1]) < 0, -dd, dd) - self.rim_keep)
        if rims:
            out["countersink"] = np.min(rims, axis=0)
        return out


# ------------------------------------------------------------------ primitives
class Design:
    """What is cut on one cover: grooves of one depth along polylines, and
    V-carved stars (filled four-point polygons)."""

    def __init__(self):
        self.lines = []        # (tag, depth, Nx2 canvas mm, closed)
        self.stars = []        # (tag, centre, R)

    def line(self, tag, depth, pts, closed=False):
        pts = np.asarray(pts, float)
        if len(pts) >= 2:
            self.lines.append((tag, depth, pts, closed))

    def star(self, tag, c, R):
        self.stars.append((tag, (float(c[0]), float(c[1])), float(R)))


def star_poly(c, R, rin=STAR_RIN):
    return np.array([(c[0] + (R if k % 2 == 0 else R * rin) * math.cos(math.pi / 2 + k * math.pi / 4),
                      c[1] + (R if k % 2 == 0 else R * rin) * math.sin(math.pi / 2 + k * math.pi / 4))
                     for k in range(8)])


def dense(pts, closed=False, step=0.01):
    return C.densify(np.asarray(pts, float), step, closed=closed)


def runs(mask):
    """(start, stop) of each run of True in a 1D mask."""
    m = np.concatenate([[False], mask, [False]])
    d = np.diff(m.astype(int))
    return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))


def poly_len(p):
    return float(np.hypot(*np.diff(p, axis=0).T).sum())


def close_1d(f, xs, rho):
    """Morphological closing of the region under f(x) by a disc of radius rho:
    fills dips narrower than the disc, never lowers f. NaN = no constraint."""
    n = int(round(rho / PX))
    t = np.arange(-n, n + 1) * PX
    bump = np.sqrt(np.maximum(rho * rho - t * t, 0.0))
    g = np.where(np.isnan(f), -1e9, f)
    pad = np.pad(g, n, constant_values=-1e9)
    dil = np.max([pad[n + k:len(pad) - n + k] + bump[k + n] for k in range(-n, n + 1)], axis=0)
    padd = np.pad(dil, n, constant_values=1e9)
    ero = np.min([padd[n + k:len(padd) - n + k] - bump[k + n] for k in range(-n, n + 1)], axis=0)
    return np.where(np.isnan(f), np.nan, np.maximum(ero, f))


def column_top_run(allowed, zs):
    """Per column, the top-most run of allowed pixels: (z_top, z_bottom) or NaN."""
    H, W = allowed.shape
    top = np.full(W, np.nan)
    bot = np.full(W, np.nan)
    for j in range(W):
        col = allowed[:, j]
        if not col.any():
            continue
        i0 = int(np.argmax(col))
        i1 = i0 + int(np.argmin(col[i0:])) if not col[i0:].all() else H
        top[j], bot[j] = zs[i0], zs[i1 - 1]
    return top, bot


# ------------------------------------------------------------------ the design on one cover
def axis_of(f):
    """The design's mirror line: the bolt between, or the bolt on, or the cover's middle."""
    if len(f.bolts) == 2:
        return 0.5 * (f.bolts[0]["x"] + f.bolts[1]["x"])
    if len(f.bolts) == 1:
        return f.bolts[0]["x"]
    return 0.5 * f.w


def wavelength(f, x0):
    """LAMBDA, adjusted so each bolt lies on one of the ribbon's mirror lines (every lambda/8)."""
    offs = [abs(b["x"] - x0) for b in f.bolts if abs(b["x"] - x0) > 1.0]
    if not offs:
        return LAMBDA
    o = offs[0]
    m = max(1, round(8 * o / LAMBDA))
    return 8 * o / m


def build(f):
    """Frame, ribbon, medallions and stars on one face. Returns (Design, layout notes)."""
    D = Design()
    notes = {}
    x0 = axis_of(f)
    notes["axis_x"] = round(x0, 3)
    g = f.grid()
    pts_all = np.column_stack([f.X.ravel(), f.Z.ravel()])

    # 1. the ruled border: the canvas's own edge, one half groove in. Where the
    # ribbon cannot pass over a bolt at H_PASS, a double rule over the bolt
    # closes it off and the corner beyond becomes a panel of its own.
    hf, hl = f.hwl(D_FRAME), f.hwl(D_LAT)
    clear_l = hf + LAND + hl
    dividers = []
    for attempt in (0, 1):
        sdf = f.sdf.copy()
        for (xd, zd) in dividers:
            sdf = np.where(f.Z >= zd, np.minimum(sdf, np.abs(f.X - xd) - DIV_LAND / 2), sdf)
        loops = C.contour(-sdf[::-1], g, level=-(hf + 0.01))
        loops = [C.simplify(l, 0.004) for l in loops if abs(C.area(l)) > 1.0]
        frame_pts = np.vstack([dense(l, True) for l in loops])
        d_frame = cKDTree(frame_pts).query(pts_all)[0].reshape(f.X.shape)
        in_frame = sdf > hf
        allowed = in_frame & (d_frame >= clear_l + 0.02)
        t_top, z_bot = column_top_run(allowed, f.zs)
        if attempt == 1:
            break
        for b in f.bolts:
            j = int(round(b["x"] / PX - 0.5))
            if t_top[j] - z_bot[j] < H_PASS:
                dividers.append((b["x"], b["z"]))
        if not dividers:
            break
    notes["dividers"] = [dict(x=round(x, 3), from_z=round(z, 3)) for x, z in dividers]
    for l in loops:
        D.line("frame", D_FRAME, l, closed=True)
    lab, n_pan = ndi.label(in_frame)
    main = lab == (1 + int(np.argmax(ndi.sum(in_frame, lab, index=np.arange(1, n_pan + 1)))))
    main_loop = max(loops, key=lambda l: abs(C.area(l)))
    allowed &= main
    t_top, _ = column_top_run(allowed, f.zs)

    # 2. the ribbon's top: the top arc, as high as the border allows over it
    sym = f.anchor_s is None                    # keystone and plate1: the ribbon mirrors exactly
    T, fit = top_guide(f, t_top, x0, sym)
    notes["ribbon_top"] = fit

    # 3. medallions where a bolt is not: on the axis between two bolts, else a mirrored pair
    bolt_keep = np.zeros(f.X.shape, bool)
    for b in f.bolts:
        bolt_keep |= np.hypot(f.X - b["x"], f.Z - b["z"]) < b["rim_r"][1] + f.rim_keep + 2 * hf
    room = main & (d_frame >= hf + LAND) & ~bolt_keep
    room &= f.Z <= (np.fmin(T, t_top) - H_MED - hl - LAND)[None, :]
    if sym:
        room &= mirror_mask(room, f, x0)
    edt = ndi.distance_transform_edt(room) * PX
    if len(f.bolts) == 2:
        j = int(round(x0 / PX - 0.5))
        i = int(np.argmax(edt[:, j]))
        meds = [(x0, f.zs[i], min(MED_R_MAX, edt[i, j]))]
    else:
        both = np.where(f.X < x0 - 2.0, np.minimum(edt, mirror_mask(edt, f, x0)), 0.0)
        i, j = np.unravel_index(np.argmax(both), both.shape)
        r = min(MED_R_MAX, both[i, j])
        meds = [(f.xs[j], f.zs[i], r), (2 * x0 - f.xs[j], f.zs[i], r)]
        if r < MED_R_MIN and not sym:
            # an anchor cover too short for a pair: one, in the wider span
            i, j = np.unravel_index(np.argmax(edt), edt.shape)
            meds = [(f.xs[j], f.zs[i], min(MED_R_MAX, edt[i, j]))]
    meds = [(float(a), float(b_), float(c)) for (a, b_, c) in meds if c >= MED_R_MIN]
    notes["medallions"] = [dict(x=round(m[0], 3), z=round(m[1], 3), r_outer=round(m[2], 3)) for m in meds]

    # 4. the ribbon's lower edge: H_RIB under its top, rising over every bolt's arch and medallion
    keep_round = np.zeros(f.X.shape, bool)
    for (mx, mz, mr) in meds:
        keep_round |= np.hypot(f.X - mx, f.Z - mz) < mr + LAND + hl
    allowed2 = allowed & ~keep_round
    _, z_low = column_top_run(allowed2, f.zs)
    good = ~np.isnan(z_low)
    z_low = np.interp(f.xs, f.xs[good], z_low[good])      # no room in a column: hold its neighbours'
    lo = np.fmax(T - H_RIB, z_low)
    if sym:
        lo_m = np.interp(2 * x0 - f.xs, f.xs, lo, left=np.nan, right=np.nan)
        lo = np.where(np.isnan(lo_m), lo, np.fmax(lo, lo_m))
    lo = close_1d(lo, f.xs, RHO_RIB)
    whole = ~np.isnan(t_top) & (T <= t_top + 0.05) & ~np.isnan(lo)     # where the border does not crop it
    notes["ribbon_height"] = H_RIB
    notes["ribbon_height_least_where_whole"] = round(float(np.min((T - lo)[whole])), 3)
    lam = wavelength(f, x0)
    notes["wavelength"] = round(lam, 4)
    kk = 2 * math.pi / lam
    ok_cols = ~np.isnan(T) & ~np.isnan(lo) & (T > lo)
    frame_tree = cKDTree(frame_pts)
    pieces = []
    for i in range(N_STRANDS):
        ph = 2 * math.pi * i / N_STRANDS
        y = lo + (T - lo) * (0.5 + 0.5 * np.sin(kk * (f.xs - x0) + ph))
        for (a, b) in runs(ok_cols):
            qq = dense(np.column_stack([f.xs[a:b], y[a:b]]), False, 0.02)
            ii = np.clip(np.round((f.z_hi - qq[:, 1]) / PX - 0.5).astype(int), 0, f.H - 1)
            jj = np.clip(np.round(qq[:, 0] / PX - 0.5).astype(int), 0, f.W - 1)
            ok = ~keep_round[ii, jj]
            pieces += strand_pieces(qq, [main_loop], frame_pts, frame_tree, clear_l, ok)
    # two lines running into the border within R_TRI of each other would leave a
    # speck of wood between them and the border: the one meeting it is cut back
    lab_p = np.concatenate([np.full(len(p[0]), k) for k, p in enumerate(pieces)])
    tree_p = cKDTree(np.vstack([p[0] for p in pieces]))
    merged, trimmed, dropped = 0, 0, 0.0
    for k, (pc, m0, m1) in enumerate(pieces):
        for side, m in ((0, m0), (1, m1)):
            if not m:
                trimmed += m is False
                continue
            end = pc[0] if side == 0 else pc[-1]
            if any(lab_p[j] != k for j in tree_p.query_ball_point(end, R_TRI)):
                d = frame_tree.query(pc)[0]
                keep = np.ones(len(pc), bool)
                rng = range(len(pc)) if side == 0 else range(len(pc) - 1, -1, -1)
                for j in rng:
                    if d[j] >= clear_l:
                        break
                    keep[j] = False
                pc = pc[keep]
                trimmed += 1
            else:
                merged += 1
        if len(pc) >= 2 and poly_len(pc) >= MIN_PIECE:
            D.line("ribbon", D_LAT, C._dp(pc, 0.002) if len(pc) > 8 else pc)
        elif len(pc) >= 2:
            dropped += poly_len(pc)
    notes["ribbon_ends"] = dict(run_into_the_border=merged, cut_back=trimmed, dropped_pieces_mm=round(dropped, 2))

    # 5. each medallion: rim, the ribbon's wave as a ring, a star in the middle
    for (mx, mz, mr) in meds:
        notes.setdefault("medallion_parts", []).append(medallion(D, f, mx, mz, mr))

    # 6. stars in what is left under the ribbon
    occ = np.zeros(f.X.shape, bool)
    lines_now = [l for l in D.lines if l[0] != "frame"]
    if lines_now:
        pts_l = np.vstack([dense(l[2], l[3], 0.02) for l in lines_now])
        d_l = cKDTree(pts_l).query(pts_all, distance_upper_bound=2 * STAR_R_MAX + 2)[0].reshape(f.X.shape)
        occ |= d_l < hl + LAND
    for (mx, mz, mr) in meds:
        occ |= np.hypot(f.X - mx, f.Z - mz) < mr + LAND
    below = np.where(main, f.Z < (lo - hl - LAND)[None, :], True)
    room_s = in_frame & (d_frame >= hf + LAND) & ~bolt_keep & ~occ & below
    stars = place_stars(f, room_s, x0)
    for (sx, sz, sr) in stars:
        D.star("star", (sx, sz), sr)
    notes["stars"] = [dict(x=round(s[0], 3), z=round(s[1], 3), R=round(s[2], 3)) for s in stars]
    return D, notes


def top_guide(f, t_top, x0, sym):
    """The ribbon's top: a circle fitted to t_top over the top arc's own stretch
    (centred on the axis where the ribbon mirrors), lowered until it is under
    t_top there. Past that stretch the border crops the ribbon."""
    q = max((q for kd, q in f.edges if kd == "top"), key=lambda q: np.ptp(q[:, 0]))
    xa, xb = sorted(f.s_hi - q[[0, -1], 0])
    sel = (f.xs > xa + 4.0) & (f.xs < xb - 4.0) & ~np.isnan(t_top)
    X, Y = f.xs[sel], t_top[sel]
    if sym:
        A = np.column_stack([2 * Y, np.ones_like(Y)])
        zc, c = np.linalg.lstsq(A, (X - x0) ** 2 + Y ** 2, rcond=None)[0]
        xc = x0
    else:
        A = np.column_stack([2 * X, 2 * Y, np.ones_like(X)])
        xc, zc, c = np.linalg.lstsq(A, X ** 2 + Y ** 2, rcond=None)[0]
    R = math.sqrt(c + zc * zc + (0.0 if sym else xc * xc))
    T = zc + np.sqrt(np.maximum(R * R - (f.xs - xc) ** 2, 0.0))
    drop = max(0.0, float(np.max(T[sel] - t_top[sel])))
    T = T - drop
    return T, dict(circle_x=round(float(xc), 3), circle_z=round(float(zc), 3), R=round(R, 3),
                   lowered_by=round(drop, 3), fitted_over_x=[round(float(X[0]), 2), round(float(X[-1]), 2)])


def strand_pieces(q, loops, frame_pts, tree, clear, ok):
    """Pieces of one wave line inside the border, as (points, start, end): an
    end is True where it runs into the border (it meets it at MERGE_ANGLE or
    steeper), False where it is cut back to `clear` from the border's centre
    line (flatter, or passing close by), None where a keep-out stopped it."""
    ins = np.zeros(len(q), bool)
    for l in loops:
        ins ^= C.inside(q, l)
    d, k = tree.query(q)
    near = d < clear
    out = []
    zone_max = 1.3 * clear / math.sin(math.radians(MERGE_ANGLE))

    def angle(v, t):
        return math.degrees(math.acos(min(1.0, abs(float(v @ t)) / (np.linalg.norm(v) * np.linalg.norm(t) + 1e-12))))

    for (a, b) in runs(ins & ok):
        n = b - a
        keep = ~near[a:b]
        flag, ext = [None, None], [None, None]
        for side in (0, 1):
            j_out = a - 1 if side == 0 else b
            if not (0 <= j_out < len(q)) or ins[j_out]:
                continue
            idx = 0 if side == 0 else n - 1
            step = 1 if side == 0 else -1
            zone, i = [], idx
            while 0 <= i < n and near[a + i]:
                zone.append(i)
                i += step
            p = q[a + idx]
            nb = frame_pts[tree.query_ball_point(frame_pts[k[a + idx]], 0.15)]
            t = np.linalg.svd(nb - nb.mean(0))[2][0] if len(nb) >= 3 else np.array([1.0, 0.0])
            v_local = q[a + min(max(idx + 6 * step, 0), n - 1)] - p
            v_chord = (q[a + zone[-1]] - p) if len(zone) > 1 else v_local
            ang = min(angle(v_local, t), angle(v_chord, t))
            if ang >= MERGE_ANGLE and len(zone) * 0.02 <= zone_max:
                keep[zone] = True
                ext[side] = frame_pts[k[a + idx]]
                flag[side] = True
            else:
                flag[side] = False
        for (r0, r1) in runs(keep):
            piece = q[a + r0:a + r1]
            f0 = flag[0] if r0 == 0 else False
            f1 = flag[1] if r1 == n else False
            if r0 == 0 and ext[0] is not None:
                piece = np.vstack([ext[0], piece])
            if r1 == n and ext[1] is not None:
                piece = np.vstack([piece, ext[1]])
            if len(piece) >= 2:
                out.append((piece, f0, f1))
    return out


def mirror_mask(a, f, x0):
    """a(x, z) -> a(2 x0 - x, z), nearest column; off the map: False / 0."""
    j = np.round((2 * x0 - f.xs) / PX - 0.5).astype(int)
    ok = (j >= 0) & (j < f.W)
    out = np.zeros_like(a)
    out[:, ok] = a[:, j[ok]]
    return out


def medallion(D, f, cx, cz, R):
    """The ribbon wrapped into a ring: a rim, two wave lines in counterphase, a star inside."""
    hr, hl = f.hwl(D_RIM), f.hwl(D_LAT)
    r_rim = R - hr
    D.line("medallion_rim", D_RIM, [(cx + r_rim * math.cos(a), cz + r_rim * math.sin(a))
                                     for a in np.linspace(0, 2 * math.pi, 1441)[:-1]], closed=True)
    rs = min(MED_STAR_MAX, MED_STAR_F * R) if R >= MED_STAR_FROM else 0.0
    r_out = r_rim - hr - LAND - hl
    r_in = (rs + DM.V_TIP / 2 + LAND + hl) if rs else MED_HUB
    rm, am = 0.5 * (r_out + r_in), 0.5 * (r_out - r_in)
    n = max(3, int(round(MED_SLOPE * rm / am)))
    a = np.linspace(0, 2 * math.pi, 4321)[:-1]
    for i in range(MED_STRANDS):
        r = rm + am * np.sin(n * a + 2 * math.pi * i / MED_STRANDS)
        # a from straight up, so the ring mirrors about the vertical
        D.line("medallion_wave", D_LAT, np.column_stack([cx + r * np.sin(a), cz + r * np.cos(a)]), closed=True)
    if rs:
        D.star("medallion_star", (cx, cz), rs)
    return dict(rim_r=round(r_rim, 3), wave_r=[round(r_in, 3), round(r_out, 3)], lobes=n, star_R=round(rs, 3))


def place_stars(f, room, x0):
    """Stars in the pockets of room: the biggest that fits, as a pair mirrored
    about the axis where both sides allow, else one in the pocket's middle."""
    edt = ndi.distance_transform_edt(room) * PX
    edt_m = mirror_mask(edt, f, x0)
    lab, n = ndi.label(room)
    out = []
    taken = np.zeros(room.shape, bool)
    for k in range(1, n + 1):
        comp = lab == k
        if taken[comp].any():
            continue
        taken |= comp
        both = np.where(comp, np.minimum(edt, edt_m), 0.0)
        i, j = np.unravel_index(np.argmax(both), both.shape)
        r = min(STAR_R_MAX, both[i, j] - 0.15)
        cx, cz = f.xs[j], f.zs[i]
        if r >= STAR_R_MIN and abs(cx - x0) > r + LAND:
            out += [(cx, cz, r), (2 * x0 - cx, cz, r)]
            jm = int(round((2 * x0 - cx) / PX - 0.5))
            if 0 <= jm < f.W and lab[i, jm] > 0:
                taken |= lab == lab[i, jm]
            continue
        e = np.where(comp, edt, 0.0)
        i, j = np.unravel_index(np.argmax(e), e.shape)
        r = min(STAR_R_MAX, e[i, j] - 0.15)
        if r >= STAR_R_MIN:
            out.append((f.xs[j], f.zs[i], r))
    return out


# ------------------------------------------------------------------ the depth map
def prof(r):
    return np.maximum(r - DM.V_TIP / 2, 0.0) / TAN


def render(f, D, lean=0.0):
    """Depth below the face (mm, + down) on the face's pixels, and per tag the
    depth layer. lean (deg): every groove widened as on a face leaning that far
    off the cutter's axis, for the land check at the steepest lean."""
    pts = np.column_stack([f.X.ravel(), f.Z.ravel()])
    depth = np.zeros(f.X.shape)
    by = {}
    groups = {}
    for (tag, d, p, closed) in D.lines:
        groups.setdefault((tag, d), []).append(dense(p, closed, 0.01))
    for (tag, d), ps in groups.items():
        q = np.vstack(ps)
        kw = width_on_lean(d, lean) / T2.width_at(d)
        reach = kw * hw(d) + PX
        r = cKDTree(q).query(pts, distance_upper_bound=reach)[0].reshape(f.X.shape)
        z = np.where(np.isfinite(r), np.clip(d - prof(np.where(np.isfinite(r), r, 9.0) / kw), 0.0, d), 0.0)
        by[tag] = np.maximum(by.get(tag, 0.0), z)
        depth = np.maximum(depth, z)
    for (tag, c, R) in D.stars:
        z = vcarve_star(f, c, R)
        by[tag] = np.maximum(by.get(tag, 0.0), z)
        depth = np.maximum(depth, z)
    return depth, by


def width_on_lean(d, lean):
    """T2's groove width at the surface, depth d along its axis, across a face
    leaning `lean` degrees off that axis (README, "Band covers: lattice")."""
    tb = math.tan(math.radians(lean))
    a = d + DM.V_TIP / 2 / TAN
    return (a / (1 / TAN - tb) + a / (1 / TAN + tb)) / math.cos(math.radians(lean))


def vcarve_star(f, c, R):
    """A filled four-point star V-carved with T2 to D_STAR at most: every tool
    position whose cut stays inside the star, at the deepest it may go."""
    poly = star_poly(c, R)
    pad = hw(D_STAR) + 0.2
    j0, j1 = int((c[0] - R - pad) / PX), int(math.ceil((c[0] + R + pad) / PX))
    i0, i1 = int((f.z_hi - c[1] - R - pad) / PX), int(math.ceil((f.z_hi - c[1] + R + pad) / PX))
    j0, i0 = max(j0, 0), max(i0, 0)
    j1, i1 = min(j1, f.W), min(i1, f.H)
    X, Z = f.X[i0:i1, j0:j1], f.Z[i0:i1, j0:j1]
    q = np.column_stack([X.ravel(), Z.ravel()])
    ins = C.inside(q, poly)
    dist = C.seg_points_dist(q, poly)
    tool = np.where(ins & (dist >= DM.V_TIP / 2), np.minimum(D_STAR, (dist - DM.V_TIP / 2) / TAN), -9.0).reshape(X.shape)
    n = int(math.ceil((DM.V_TIP / 2 + D_STAR * TAN) / PX)) + 1
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    st = -prof(np.hypot(xx, yy) * PX)
    z = ndi.grey_dilation(tool, structure=st, mode="constant", cval=-9.0)
    out = np.zeros(f.X.shape)
    out[i0:i1, j0:j1] = np.clip(z, 0.0, D_STAR)
    return out


# ------------------------------------------------------------------ checks
def land_check(f, depth):
    """Land (uncut face) narrower than LAND_MIN: wedge tips where two grooves
    cross are allowed up to TIP_MAX long; anything else fails."""
    cut = depth > 0.002
    land = f.canvas & ~cut
    region = f.canvas
    dist = ndi.distance_transform_edt(land | ~region) * PX - PX / 2   # outside the canvas is uncut wood too
    r = LAND_MIN / 2
    core = (dist >= r) | (~region & ~cut)
    reach = ndi.distance_transform_edt(~core) * PX
    thin = land & (reach > r + PX / 2)
    lab, n = ndi.label(thin)
    worst, n_tip, bad = 0.0, 0, []
    if n:
        d_core = ndi.distance_transform_edt(~core) * PX
        mx = ndi.maximum(d_core, lab, index=np.arange(1, n + 1))
        for k, m in enumerate(mx, start=1):
            m = m - r                                  # beyond wood that is LAND_MIN wide
            worst = max(worst, m)
            if m <= TIP_MAX:
                n_tip += 1
            else:
                ii, jj = np.where(lab == k)
                bad.append(dict(x=round(float(f.xs[jj].mean()), 2), z=round(float(f.zs[ii].mean()), 2),
                                length=round(float(m), 2)))
    return dict(pieces_under_0_30_wide=int(n), of_them_wedge_tips=n_tip,
                longest_tip_beyond_0_30_wide_wood_mm=round(float(worst), 3), allowed_tip_mm=TIP_MAX,
                slivers_or_specks=bad[:20], n_slivers_or_specks=len(bad), ok=len(bad) == 0)


def groove_check(f, D, by):
    """Each groove's width at the surface, read off the map across it every
    0.5 mm (bilinear, to where its own layer comes up to 0.002), against the
    T2's width at its depth. Where it crosses another groove it is not read."""
    out = {}
    for (tag, d) in sorted({(l[0], l[1]) for l in D.lines}):
        layer = by[tag]
        other = np.maximum.reduce([v for k, v in by.items() if k != tag] or [np.zeros(layer.shape)])
        widths = []
        for (t_, d_, p, c) in D.lines:
            if t_ != tag or d_ != d:
                continue
            q = dense(p, c, 0.5)
            tg = np.gradient(dense(p, c, 0.5), axis=0)
            for pt, tv in zip(q[1:-1], tg[1:-1]):
                nv = np.array([-tv[1], tv[0]]) / (np.linalg.norm(tv) + 1e-12)
                r = np.linspace(-0.6, 0.6, 241)
                xy = pt[None, :] + r[:, None] * nv[None, :]
                rows = (f.z_hi - xy[:, 1]) / PX - 0.5
                cols = xy[:, 0] / PX - 0.5
                z = ndi.map_coordinates(layer, [rows, cols], order=1)
                zo = ndi.map_coordinates(other, [rows, cols], order=1)
                if zo.max() > 0.002 or z[120] < d - 0.02:
                    continue
                inn = z > 0.002
                i0 = 120 - int(np.argmin(inn[120::-1])) if not inn[:121].all() else 0
                i1 = 120 + int(np.argmin(inn[120:])) if not inn[120:].all() else 240
                widths.append(r[i1] - r[i0] - 0.005)
        w = np.array(widths)
        out[tag] = dict(depth=d, width_needed=round(2 * hw(d), 3), read_at=int(len(w)),
                        width_least=round(float(w.min()), 3) if len(w) else None,
                        width_median=round(float(np.median(w)), 3) if len(w) else None,
                        deepest=round(float(layer.max()), 3))
    return out


def feasibility(depth):
    h = -depth
    n = int(math.ceil((DM.V_TIP / 2 + MAX_D_FRAME * TAN) / PX)) + 1
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    st = -prof(np.hypot(xx, yy) * PX)
    closed = ndi.grey_closing(h, structure=st)
    diff = closed - h
    return dict(max_mm=round(float(diff.max()), 4), p999_mm=round(float(np.percentile(diff[depth > 0.002], 99.9)), 4)
                if (depth > 0.002).any() else 0.0, area_over_005_mm2=round(float((diff > 0.05).sum() * PX * PX), 3))


def symmetry(f, depth, by, x0):
    """The map against itself mirrored about the axis, where both are canvas."""
    xm = 2 * x0 - f.xs
    ok = (xm >= f.xs[0]) & (xm <= f.xs[-1])

    def mir(a):
        out = np.full(a.shape, np.nan)
        for i in range(a.shape[0]):
            out[i, ok] = np.interp(xm[ok], f.xs, a[i])
        return out

    both = f.canvas & (mir(f.canvas.astype(float)) > 0.5)
    cols = np.where(f.canvas.any(0))[0]
    half = min(x0 - f.xs[cols[0]], f.xs[cols[-1]] - x0) - 4.0
    middle = both & (np.abs(f.X - x0) <= half)
    res = {}
    for name, a in (("whole map", depth), ("without the border", np.maximum.reduce(
            [v for k, v in by.items() if k != "frame"] or [np.zeros(depth.shape)]))):
        dd = np.abs(a - mir(a))
        d = dd[both & np.isfinite(dd)]
        dm = dd[middle & np.isfinite(dd)]
        res[name] = dict(max_mm=round(float(d.max()), 3), mean_mm=round(float(d.mean()), 4),
                         area_over_005_mm2=round(float((d > 0.05).sum() * PX * PX), 2),
                         away_from_the_ends=dict(max_mm=round(float(dm.max()), 3),
                                                 area_over_005_mm2=round(float((dm > 0.05).sum() * PX * PX), 2)))
    res["compared_mm2"] = round(float(both.sum() * PX * PX), 1)
    res["away_from_the_ends_means"] = "within %.1f of the axis: 4 mm short of the nearer end of the canvas" % half
    return res


def containment(f, D, depth):
    """Every cut inside the canvas: by pixels, and exactly per groove centre and star."""
    cut = depth > 0.002
    res = dict(cut_pixels_outside_canvas=int((cut & ~f.canvas).sum()))
    worst = {}
    for (tag, d, p, closed) in D.lines:
        m = f.margins(dense(p, closed, 0.02))
        for k, v in m.items():
            worst[k] = min(worst.get(k, 99.0), float(v.min()) - f.hwl(d))
    for (tag, c, R) in D.stars:
        poly = dense(star_poly(c, R), True, 0.02)
        m = f.margins(poly)
        for k, v in m.items():
            worst[k] = min(worst.get(k, 99.0), float(v.min()))
    res["least_margin_mm"] = {k: round(v, 3) for k, v in worst.items()}
    res["ok"] = res["cut_pixels_outside_canvas"] == 0 and all(v >= -1e-3 for v in worst.values())
    return res


# ------------------------------------------------------------------ the STL, read back
def load_stl(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    rec = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return rec["v"].astype(float)


def stl_read(f, path, mirrored):
    """The STL's flat outer face on this map's pixels, the clearance from the
    canvas to everything that is not the face, and the wood behind the face."""
    T = load_stl(path)
    V = T.reshape(-1, 3).copy()
    if mirrored:
        V[:, 0] = -V[:, 0]                     # an _L cover read back as its _R
        V = V.reshape(-1, 3, 3)[:, [0, 2, 1]].reshape(-1, 3)   # ... and its triangles turned back outward
    th, w = theta_w(V[:, :2])
    th, w = th.reshape(-1, 3), w.reshape(-1, 3)
    Tm = V.reshape(-1, 3, 3)
    nrm = np.cross(Tm[:, 1] - Tm[:, 0], Tm[:, 2] - Tm[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-30
    tc = np.radians(th.mean(1))
    en = np.column_stack([B_ * np.sin(tc), A_ * np.cos(tc)])
    en /= np.linalg.norm(en, axis=1)[:, None]
    on_face = (w.min(1) > W_FACE - FACE_TOL) & ((nrm[:, :2] * en).sum(1) > 0.995)
    s = s_of_theta(th)
    xz = np.stack([f.s_hi - s, Tm[:, :, 2]], axis=-1)
    k = 4
    img = Image.new("L", (f.W * k, f.H * k), 0)
    dr = ImageDraw.Draw(img)
    for tri in xz[on_face]:
        dr.polygon([(x / PX * k, (f.z_hi - z) / PX * k) for x, z in tri], fill=255)
    face = np.asarray(img.resize((f.W, f.H), Image.BOX)) > 127
    # what is not face, by kind
    notf = ~face
    kerf = notf & (f.Z > KERF[0] - 0.05) & (f.Z < KERF[1] + 0.05) & f.inside
    near_b = np.zeros(f.X.shape, bool)
    for b in f.bolts:
        near_b |= np.hypot(f.X - b["x"], f.Z - b["z"]) < b["rim_r"][1] + 0.3
    csk = notf & near_b
    anc = notf & (f.d_anchor < 0.1) if f.anchor_s is not None else np.zeros(f.X.shape, bool)
    roll = notf & ~kerf & ~csk & ~anc
    kinds = dict(roll=roll, countersink=csk, kerf=kerf, anchor_end=anc)
    # behind the face: every other triangle, sampled, binned at 0.25 mm
    other = ~on_face
    P = []
    tri = Tm[other]
    L = np.max(np.linalg.norm(tri - np.roll(tri, 1, axis=1), axis=2), axis=1)
    for nsub in np.unique(np.clip(np.ceil(L / 0.1), 1, 60).astype(int)):
        sel = tri[np.clip(np.ceil(L / 0.1), 1, 60).astype(int) == nsub]
        uu, vv = np.meshgrid(np.arange(nsub + 1), np.arange(nsub + 1))
        m = uu + vv <= nsub
        bu, bv = uu[m] / nsub, vv[m] / nsub
        pts = (sel[:, None, 0] * (1 - bu - bv)[None, :, None] + sel[:, None, 1] * bu[None, :, None]
               + sel[:, None, 2] * bv[None, :, None]).reshape(-1, 3)
        P.append(pts)
    P = np.vstack(P)
    tp, wp = theta_w(P[:, :2])
    keep = wp < W_FACE - 0.02
    xp, zp, wp = f.s_hi - s_of_theta(tp[keep]), P[keep, 2], wp[keep]
    bn = 5
    bi = np.clip(((f.z_hi - zp) / PX / bn).astype(int), 0, (f.H - 1) // bn)
    bj = np.clip((xp / PX / bn).astype(int), 0, (f.W - 1) // bn)
    wmax = np.full(((f.H - 1) // bn + 1, (f.W - 1) // bn + 1), -1e9)
    np.maximum.at(wmax, (bi, bj), wp)
    behind = W_FACE - np.repeat(np.repeat(wmax, bn, 0), bn, 1)[:f.H, :f.W]
    return dict(face=face, kinds=kinds, behind=behind, n_face_tris=int(on_face.sum()))


def stl_checks(f, st, depth):
    cut = depth > 0.002
    res = dict(canvas_not_on_stl_face_px=int((f.canvas & ~st["face"]).sum()),
               flat_face_differs_px=int((f.flat ^ st["face"]).sum()),
               stl_face_mm2=round(float(st["face"].sum() * PX * PX), 1))
    need = dict(roll=ROLL_CLEAR, countersink=f.rim_keep, kerf=KERF_CLEAR, anchor_end=ANCHOR_CLEAR)
    clear = {}
    for k, m in st["kinds"].items():
        if not m.any() or not cut.any():
            continue
        d = ndi.distance_transform_edt(~m) * PX - PX / 2
        v = float(d[cut].min())
        clear[k] = dict(least_mm=round(v, 3), needed_mm=need[k], ok=bool(v >= need[k] - PX))
    res["clearance_from_cuts"] = clear
    if cut.any():
        left = st["behind"] - depth
        sel = cut & np.isfinite(left)
        i = np.argmin(np.where(sel, left, 99.0))
        ii, jj = np.unravel_index(i, left.shape)
        res["wood_under_the_cut_least_mm"] = round(float(left[ii, jj]), 3)
        res["wood_under_the_cut_where"] = dict(x=round(float(f.xs[jj]), 2), z=round(float(f.zs[ii]), 2),
                                               depth=round(float(depth[ii, jj]), 3))
    return res


# ------------------------------------------------------------------ cut time
def cut_time(D):
    """Minutes: every groove once at its full depth, a star as a V-carve, nearest-next ordering."""
    paths = [(l[1], dense(l[2], l[3], 0.05)) for l in D.lines]
    for (tag, c, R) in D.stars:
        poly = star_poly(c, R)
        # a V-carve follows the star's medial axis: centre to each point, then back
        paths.append((D_STAR, np.vstack([np.vstack([c, p]) for p in poly[::2]])))
    length = sum(poly_len(p) for _d, p in paths)
    t_cut = sum(poly_len(p) for _d, p in paths) / (F_CUT * F_DERATE)
    # travel: greedy nearest start or end
    left = list(range(len(paths)))
    cur = np.array([0.0, 0.0])
    travel = 0.0
    while left:
        best, bk, rev = 1e9, None, False
        for k in left:
            p = paths[k][1]
            for r, end in ((False, p[0]), (True, p[-1])):
                dd = float(np.hypot(*(end - cur)))
                if dd < best:
                    best, bk, rev = dd, k, r
        travel += best
        p = paths[bk][1]
        cur = p[0] if rev else p[-1]
        left.remove(bk)
    n = len(paths)
    t_move = (travel / F_RAPID + n * (2 * Z_CLEAR / F_RAPID + T_START)
              + sum(Z_CLEAR + d for d, _p in paths) / F_PLUNGE)
    return dict(groove_length_mm=round(length, 1), paths=n, travel_mm=round(travel, 1),
                cutting_min=round(t_cut, 2), moves_min=round(t_move, 2), total_min=round(t_cut + t_move, 1),
                assumed=dict(feed_mm_min=F_CUT, derate=F_DERATE, plunge_mm_min=F_PLUNGE, rapid_mm_min=F_RAPID,
                             retract_mm=Z_CLEAR, start_s=round(T_START * 60, 2),
                             passes="one, full depth (T2 hardwood preset: 1.0 a pass)",
                             note="acceleration on the wave lines is only in the derate: take it as a lower bound"))


# ------------------------------------------------------------------ output
def crossings(D):
    """Where two grooves cross or meet, the angle between them (degrees, 0 to 90)."""
    ls = [(k, dense(l[2], l[3], 0.01)) for k, l in enumerate(D.lines)]
    lab = np.concatenate([np.full(len(p), k) for k, p in ls])
    P = np.vstack([p for _k, p in ls])
    tang = np.vstack([np.gradient(p, axis=0) for _k, p in ls])
    tang /= np.linalg.norm(tang, axis=1)[:, None] + 1e-12
    pairs = cKDTree(P).query_pairs(0.008, output_type="ndarray")
    pairs = pairs[lab[pairs[:, 0]] != lab[pairs[:, 1]]]
    if not len(pairs):
        return dict(n=0)
    ang = np.degrees(np.arccos(np.clip(np.abs((tang[pairs[:, 0]] * tang[pairs[:, 1]]).sum(1)), 0, 1)))
    mid = 0.5 * (P[pairs[:, 0]] + P[pairs[:, 1]])
    key = np.round(mid / 0.25).astype(int)
    kinds = np.array([D.lines[k][0] for k in range(len(D.lines))])
    out, seen = {}, {}
    for (kx, kz), a, i0, i1 in zip(map(tuple, key), ang, pairs[:, 0], pairs[:, 1]):
        kk = (kx, kz, min(lab[i0], lab[i1]), max(lab[i0], lab[i1]))
        if kk not in seen or a > seen[kk][0]:
            seen[kk] = (a, tuple(sorted((kinds[lab[i0]], kinds[lab[i1]]))), mid[0] if False else None)
    for kk, (a, kd, _m) in seen.items():
        name = " / ".join(kd)
        cur = out.get(name)
        if cur is None or a < cur["least_deg"]:
            out[name] = dict(least_deg=round(float(a), 1), at=[round(kk[0] * 0.25, 2), round(kk[1] * 0.25, 2)],
                             n=(cur["n"] if cur else 0) + 1)
        else:
            cur["n"] += 1
    return out


# ------------------------------------------------------------------ output
def save_map(stem, depth, mask):
    v = np.where(mask, np.round(65535 * (1 - np.clip(depth, 0, BLACK) / BLACK)), 65535).astype(np.uint16)
    Image.fromarray(v).save(os.path.join(HERE, stem + ".png"))
    Image.fromarray((mask * 255).astype(np.uint8)).save(os.path.join(HERE, stem + "_mask.png"))
    return v


def r3(a):
    return [[round(float(x), 3), round(float(z), 3)] for x, z in a]


def face_table(f, mirrored):
    """Per mm of canvas x: theta, the milling frame's u (along the chord) and
    machine Z (along d) of the face, and how far the face leans off d."""
    p = f.plan
    e, d = np.array(p["e"]), np.array(p["d"])
    rows = []
    for x in np.arange(0.0, f.w + 1e-9, 1.0):
        s = f.s_hi - x
        t = float(theta_of_s(s))
        fx, fy = float(np.interp(t, TH, FX)), float(np.interp(t, TH, FY))
        nx, ny = HB["ellipse_normal"](t)
        lean = math.degrees(math.acos(max(-1.0, min(1.0, nx * d[0] + ny * d[1]))))
        u = fx * e[0] + fy * e[1]
        xx = (f.w - x) if mirrored else x
        rows.append([round(xx, 2), round(-t if mirrored else t, 4), round(u, 3),
                     round(fx * d[0] + fy * d[1], 3), round(lean, 2)])
    return sorted(rows)


def mirror_notes(v, W):
    """Layout notes for an _L map: every x is w - x."""
    if isinstance(v, dict):
        out = {}
        for k, x in v.items():
            if k in ("x", "axis_x", "circle_x") and isinstance(x, (int, float)):
                out[k] = round(W - x, 3)
            elif k == "fitted_over_x":
                out[k] = [round(W - x[1], 2), round(W - x[0], 2)]
            else:
                out[k] = mirror_notes(x, W)
        return out
    if isinstance(v, list):
        return [mirror_notes(x, W) for x in v]
    return v


def write_json(stem, f, D, notes, checks, mirrored, depth, extra):
    W = f.w
    if mirrored:
        notes = mirror_notes(notes, W)

    def mx(a):
        a = np.asarray(a, float)
        return np.column_stack([W - a[:, 0], a[:, 1]]) if mirrored else a

    strokes = [dict(tag=t, depth_mm=d, closed=bool(c),
                    points=r3(mx(p if len(p) <= 8 else (C.simplify(p, 0.002) if c else C._dp(p, 0.002)))))
               for (t, d, p, c) in D.lines]
    stars = [dict(tag=t, centre=r3(mx([c]))[0], R=round(R, 3), inner_R=round(R * STAR_RIN, 3), points="up, down, left, right",
                  carved_to_mm=D_STAR) for (t, c, R) in D.stars]
    side = "_L" if mirrored else ("_R" if f.tag != "keystone" else "")
    view = ("outer face unrolled along the band (x is arc length on the face, z is band height), seen from outside "
            "the head; " + ("forehead end on the left" if mirrored else
                            ("seen from the front, the wearer's right on the left" if f.tag == "keystone"
                             else "forehead end on the right")))
    meta = {
        "part": stem, "cover": "wood_%s%s" % (f.tag, side), "family": "band cover", "design": "lattice",
        "status": "proposal, depth map only: nothing is cut",
        "mm_per_pixel": PX, "pixels": [f.W, f.H], "size_mm": [round(f.w, 2), round(f.h, 2)],
        "black_means_depth_mm": BLACK, "white_means": "untouched surface, and everything off the flat face",
        "mask_file": stem + "_mask.png: 255 = the flat outer face; 0 = the rolls, the countersinks, the kerf and off the part",
        "view": view,
        "frame": {"x": "canvas x = s_hi - s on an _R cover (s: arc length on the outer face from the forehead centre); "
                       "an _L map is its _R mirrored left to right",
                  "z": "band z, mm: row 0 is z_top", "s_hi_mm": round(f.s_hi, 3), "z_top_mm": round(f.z_hi, 3),
                  "z_bottom_mm": round(f.z_lo, 3),
                  "per_mm_of_x": "[x, theta deg, u along the cover's chord e, machine Z along the milling axis d, "
                                 "lean of the face off d in deg]; an _L cover's e and d are its _R's mirrored, so u "
                                 "and Z read the same",
                  "table": face_table(f, mirrored)},
        "tool": "T2 %s, the only cutter; groove width at the surface = 0.3 + 0.536 x depth" % DM.T2.desc,
        "depths_mm": {"border": D_FRAME, "medallion rim": D_RIM, "wave lines (ribbon and medallions)": D_LAT,
                      "stars, V-carved floor": D_STAR},
        "groove_width_mm": {"border": round(2 * hw(D_FRAME), 3), "medallion rim": round(2 * hw(D_RIM), 3),
                            "wave lines": round(2 * hw(D_LAT), 3)},
        "layout": notes,
        "rules": {"cut_to_roll_start_mm": ROLL_CLEAR, "cut_to_countersink_rim_mm": f.rim_keep,
                  "cut_over_kerf_top_mm": KERF_CLEAR, "cut_to_square_anchor_end_mm": ANCHOR_CLEAR if f.anchor_s else None,
                  "land_mm": LAND_MIN, "land_drawn_mm": LAND, "max_depth_mm": MAX_D, "max_depth_border_mm": MAX_D_FRAME},
        "checks": checks,
        "cut_time": extra["cut_time"],
        "strokes": strokes, "stars": stars,
        "canvas_outline": [r3(mx(l)) for l in extra["canvas_loops"]],
        "face_outline": r3(mx(f.outline)),
    }
    if mirrored:
        meta["mirror_of"] = stem.replace("_L", "_R")
        meta["checks_note"] = ("the cut is the _R's mirrored, so its checks are the _R's and any position in them is "
                               "on the _R map; stl_read_back and mirror_of_R are this cover's own")
    txt = json.dumps(meta, indent=1)
    txt = re.sub(r"\[\s+(-?[\d.e+-]+(?:,\s+-?[\d.e+-]+){1,4})\s+\]",
                 lambda m_: "[" + re.sub(r"\s+", " ", m_.group(1)) + "]", txt)
    open(os.path.join(HERE, stem + ".json"), "w").write(txt)


# ------------------------------------------------------------------ preview
OAK = (212, 160, 104)
INK = (40, 30, 22)


def relief(f, depth):
    """Height for the picture only: the face, its rolls, countersinks and kerf, and the cut."""
    t = np.clip(f.d_roll, 0, ROLL_R)
    drop = ROLL_R - np.sqrt(np.maximum(ROLL_R ** 2 - (ROLL_R - t) ** 2, 0))
    tb = np.clip(f.d_bottom, 0, BOTTOM_R)
    drop = np.maximum(drop, BOTTOM_R - np.sqrt(np.maximum(BOTTOM_R ** 2 - (BOTTOM_R - tb) ** 2, 0)))
    drop = np.where(f.kerf, 2.0, drop)
    drop = np.where(f.hole, np.minimum(3.0, np.maximum(-f.d_rim, 0) + 0.2), drop)
    return np.maximum(drop, depth)


def tile(f, depth, k, mirrored=False, outline=True):
    h = relief(f, depth)
    img = DM.shade(h, f.inside, 3.0, OAK)
    if mirrored:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    img = img.resize((int(round(f.w * k)), int(round(f.h * k))), Image.LANCZOS)
    if outline:
        dr = ImageDraw.Draw(img)
        o = f.outline.copy()
        if mirrored:
            o[:, 0] = f.w - o[:, 0]
        pts = [(x * k, (f.z_hi - z) * k) for x, z in o]
        dr.line(pts + pts[:1], fill=INK, width=max(1, int(k / 8)))
    return img


def preview(rows):
    k = 12.0
    f1, f2, f3 = DM.font(26), DM.font(19), DM.font(16)
    tiles = [(r, tile(r["face"], r["depth"], k)) for r in rows]
    pad, lab = 30, 64
    colw = max(t.width for _r, t in tiles)
    W = 2 * colw + 3 * pad
    rowh = [max(tiles[0][1].height, tiles[1][1].height), max(tiles[2][1].height, tiles[3][1].height)]
    strip_k = 3.6
    long_ = [r for r in rows if r["face"].tag in ("keystone", "plate1", "plate2")]
    short = [r for r in rows if r["face"].tag in ("keystone", "plate1_short")]

    def strip(rs):
        x0 = min(-r["face"].s_hi for r in rs if r["face"].tag != "keystone")
        x1 = -x0
        ims = []
        for r in rs:
            f = r["face"]
            for mir in ((False, True) if f.tag != "keystone" else (False,)):
                t = tile(f, r["depth"], strip_k, mir, outline=False)
                left = (-f.s_hi) if not mir else f.s_lo
                ims.append((left, t))
        wpx = int(round((x1 - x0) * strip_k)) + 2
        hpx = max(t.height for _l, t in ims)
        img = Image.new("RGB", (wpx, hpx + 18), (24, 26, 32))
        dr = ImageDraw.Draw(img)
        dr.rectangle([0, hpx - int((TOP - BOT) * strip_k) - 2, wpx, hpx], fill=(70, 72, 80))   # the band behind
        for left, t in ims:
            img.paste(t, (int(round((left - x0) * strip_k)), hpx - t.height))
        return img

    s_long, s_short = strip(long_), strip(short)
    H = pad + 50 + rowh[0] + lab + pad + rowh[1] + lab + pad + 40 + s_long.height + 50 + s_short.height + pad + 40
    W = max(W, s_long.width + 2 * pad)
    img = Image.new("RGB", (int(W), int(H)), (12, 13, 16))
    dr = ImageDraw.Draw(img)
    dr.text((pad, pad), "BAND COVERS, LATTICE (proposal, depth maps only)  -  the _R covers at 12 px/mm; each _L is its "
            "mirror", font=f1, fill=(235, 220, 170))
    y = pad + 50
    for ri in range(2):
        for ci in range(2):
            r, t = tiles[2 * ri + ci]
            x = pad + ci * (colw + pad)
            img.paste(t, (x, y))
            f = r["face"]
            ok = all(v.get("ok", True) for v in r["checks"].values() if isinstance(v, dict))
            dr.text((x, y + t.height + 6), "%s   %.1f x %.1f mm   checks %s" % (
                r["stem"], f.w, f.h, "all pass" if ok else "SOME FAIL"), font=f2, fill=(230, 230, 235))
            dr.text((x, y + t.height + 32), "border %.2f, ribbon and medallion waves %.2f, rims %.2f, stars to %.2f deep, T2"
                    "   about %.0f min" % (D_FRAME, D_LAT, D_RIM, D_STAR, r["cut_time"]["total_min"]),
                    font=f3, fill=(150, 156, 170))
        y += rowh[ri] + lab + pad
    dr.text((pad, y), "The long band from outside, back right to back left, at 3.6 px/mm (about how it reads at arm's "
            "length); the crown's saddle replaces the keystone", font=f2, fill=(235, 220, 170))
    y += 32
    img.paste(s_long, (pad, y))
    y += s_long.height + 18
    dr.text((pad, y), "The short band: keystone and plate1_short", font=f2, fill=(235, 220, 170))
    y += 32
    img.paste(s_short, (pad + int((s_long.width - s_short.width) / 2), y))
    img.save(os.path.join(HERE, "band_lattice_preview.png"))


# ------------------------------------------------------------------ run
def main():
    t0 = time.time()
    plans = cover_plans()
    rows, all_ok = [], True
    for tag, rfile, lfile in COVERS:
        f = Face(tag, plans[tag])
        D, notes = build(f)
        depth, by = render(f, D)
        x0 = notes["axis_x"]
        lc = land_check(f, depth)
        con = containment(f, D, depth)
        grv = groove_check(f, D, by)
        fea = feasibility(depth)
        sym = symmetry(f, depth, by, x0)
        crs = crossings(D)
        deep = dict(border_mm=round(float(by.get("frame", np.zeros(1)).max()), 3),
                    everything_else_mm=round(float(np.max([v.max() for k_, v in by.items() if k_ != "frame"])), 3))
        deep["ok"] = deep["border_mm"] <= MAX_D_FRAME + 1e-9 and deep["everything_else_mm"] <= MAX_D + 1e-9
        grv_ok = all(v["width_least"] is None or v["width_least"] >= v["width_needed"] - 0.02 for v in grv.values())
        st_r = stl_read(f, os.path.join(STL_DIR, rfile), False)
        stl_r = stl_checks(f, st_r, depth)
        stl_r["ok"] = stl_r["canvas_not_on_stl_face_px"] == 0 and all(v["ok"] for v in stl_r["clearance_from_cuts"].values())
        g = f.grid()
        canvas_loops = [C.simplify(l, 0.004) for l in C.contour(-f.sdf[::-1], g, level=0.0) if abs(C.area(l)) > 1.0]
        checks = {
            "canvas_containment": con,
            "lands": lc,
            "grooves": dict(per_line=grv, ok=grv_ok),
            "tool_feasibility": dict(fea, note="the map closed with the T2's own shape, against itself: what the cutter "
                                               "cannot reach would show as a difference. One pixel's step on the "
                                               "cutter's 15 degree wall is %.2f, so differences up to that are the "
                                               "raster" % (PX / TAN), ok=fea["max_mm"] <= PX / TAN),
            "max_depth": deep,
            "crossing_angles_deg": crs,
            "symmetry_about_the_axis": dict(sym, axis_x=x0, expected=(
                "mirror image about the axis, but for the border and the ribbon's cut ends where the cover's own two "
                "ends differ" if f.anchor_s is None else
                "not mirrored: the back end is the elastic anchor's low shoulder, so the ribbon is cropped there and "
                "the medallions, stars and any divider are placed for this cover's own spans")),
            "stl_read_back": stl_r,
        }
        lean = f.lean_max
        depth_w, _by_w = render(f, D, lean)
        lc_w = land_check(f, depth_w)
        checks["lean_off_the_milling_axis"] = dict(
            steepest_under_the_canvas_deg=round(lean, 2),
            groove_widths_there_mm={"%.2f deep" % d_: [round(T2.width_at(d_), 3), round(width_on_lean(d_, lean), 3)]
                                    for d_ in sorted({D_FRAME, D_RIM, D_LAT})},
            lands_with_every_groove_that_wide=dict((k_, v) for k_, v in lc_w.items() if k_ != "slivers_or_specks"),
            note="the cutter's axis is the milling axis d; where the face leans off it the V cuts a wider, lopsided "
                 "groove. Every clearance in the layout (and in canvas_containment) is kept at that wider groove, and "
                 "the land check is run again with every groove that wide",
            ok=lc_w["ok"])
        cut = cut_time(D)
        stem = "band_lattice_%s" % (tag if lfile is None else tag + "_R")
        only_stl = st_r["face"] & ~f.flat
        stl_r["stl_face_past_the_plan_flat_face_mm"] = round(float(
            (ndi.distance_transform_edt(~f.flat) * PX)[only_stl].max()), 3) if only_stl.any() else 0.0
        stl_r["note"] = ("the plan's flat face (used for the canvas) takes every roll but the bottom's as R3 starting its "
                         "full radius in. The STL's face is larger: the rolls run down to R1.5 round the bottom corners "
                         "and up the open end, and start nearer the edge where the face meets the outline wall at more "
                         "than 90 degrees. The mask is the STL's face")
        save_map(stem, depth, st_r["face"])
        write_json(stem, f, D, notes, checks, False, depth, dict(cut_time=cut, canvas_loops=canvas_loops))
        ok = con["ok"] and lc["ok"] and grv_ok and deep["ok"] and stl_r["ok"] and lc_w["ok"]
        all_ok &= ok
        print("%-26s %5.1f x %4.1f  margin %s  land %s  stl %s  sym %s  %.1f min  %s" % (
            stem, f.w, f.h, con["least_margin_mm"], lc["longest_tip_beyond_0_30_wide_wood_mm"],
            {k_: v["least_mm"] for k_, v in stl_r["clearance_from_cuts"].items()},
            sym["without the border"]["max_mm"], cut["total_min"], "OK" if ok else "**FAIL**"))
        rows.append(dict(stem=stem, face=f, depth=depth, checks=checks, cut_time=cut))
        if lfile is not None:
            st_l = stl_read(f, os.path.join(STL_DIR, lfile), True)
            stl_l = stl_checks(f, st_l, depth)
            stl_l["ok"] = stl_l["canvas_not_on_stl_face_px"] == 0 and all(v["ok"] for v in stl_l["clearance_from_cuts"].values())
            stl_l["l_face_against_r_face_px"] = int((st_l["face"] ^ st_r["face"]).sum())
            stem_l = "band_lattice_%s_L" % tag
            v_r = save_map(stem_l, np.fliplr(depth), np.fliplr(st_l["face"]))
            back = np.asarray(Image.open(os.path.join(HERE, stem + ".png")))
            checks_l = dict(checks)
            checks_l["stl_read_back"] = dict(stl_l, note="the _L STL read with x mirrored, on the _R map's pixels")
            same_cut = bool(np.array_equal(np.where(np.fliplr(depth) > 0, v_r, 0), np.where(np.fliplr(depth) > 0, np.fliplr(back), 0)))
            checks_l["mirror_of_R"] = dict(cut_is_R_mirrored=same_cut,
                                           png_pixels_differing=int((v_r != np.fliplr(back)).sum()),
                                           note="the cut is R's, mirrored; the mask is the _L STL's own face",
                                           ok=same_cut)
            write_json(stem_l, f, D, notes, checks_l, True, depth, dict(cut_time=cut, canvas_loops=canvas_loops))
            ok_l = ok and stl_l["ok"] and checks_l["mirror_of_R"]["ok"]
            all_ok &= ok_l
            print("%-26s mirror of R: %s; L STL face against R's: %d px differ; stl %s  %s" % (
                stem_l, checks_l["mirror_of_R"]["ok"], stl_l["l_face_against_r_face_px"],
                {k_: v["least_mm"] for k_, v in stl_l["clearance_from_cuts"].items()}, "OK" if ok_l else "**FAIL**"))
    preview(rows)
    print("%s  (%.0f s)" % ("ALL OK" if all_ok else "SOME CHECKS FAILED", time.time() - t0))


if __name__ == "__main__":
    main()
