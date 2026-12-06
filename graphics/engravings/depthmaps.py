"""Depth maps for the crown's engraved parts. Run:

    ~/.local/share/crown-cad/bin/python -I graphics/engravings/depthmaps.py

Writes, next to this file: one 16-bit depth map + .json + _mask.png per part,
sheet.png and sheet_shaded.png. See README.md for the conventions.

Nothing here talks to CAD. Arm and hub cover geometry is read from
../master/fusion_master.py (adsk stubbed; the hub cover's solid calls are
replayed, see contours.py); the plates still use the numbers quoted next to
their parameters. vectors.py turns design A into outlines for the CAD.
"""
import json
import math
import os
import sys
import types

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)          # python -I leaves this folder off the path
import contours as C              # noqa: E402

# ---------------------------------------------------------------- parameters
PX = 0.05                 # mm per pixel of every depth map
SHEET_PXMM = 7.0          # pixels per mm on the contact sheets

# --- which arm carries which suit: as on the sheet Kai chose design A from (README).
ARM_SUIT = {
    "arm_straight_L": "cups",
    "arm_straight_R": "swords",
    "arm_diagonal_L": "pentacles",
    "arm_diagonal_R": "wands",
}

# --- machine limits (~/.claude/skills/opencamlib-cam/carvera-z1/docs/handoff.md)
V_HALF = math.radians(15.0)      # T2: 30 degree included
V_TIP = 0.30                     # T2: flat at the tip
BALL_R = 0.5                     # T14: tapered ball nose R0.5
CHAMFER_TIP = 0.1                # T3: 90 degree included, 45 degrees a side
MAX_DEPTH_AL, MAX_DEPTH_WOOD, MAX_CHAMFER = 0.5, 1.0, 1.5

# --- arms (aluminium, ARM_T thick in fusion_master.py)
ARM_EDGE_CLEAR = 0.7      # engraved edge to the ray's edge: what engrave_check.py tests
ARM_A_DEPTH, ARM_B_DEPTH = 0.45, 0.30    # bold / fine V-bit depths
ARM_A_RCAP = 3.1          # biggest medallion radius (groove centre), bold
PENT_RING_GAP = 0.95      # pentacles: the two rings' groove centres apart
# pentacles' solid points sit on the inner ring; this leaves 0.15 of metal to the outer ring at A's depth (was 0.32: 0.09)
PENT_DOT_R = PENT_RING_GAP - (V_TIP + 2 * ARM_A_DEPTH * math.tan(V_HALF)) - 0.15
ARM_B_BORDER = 0.97       # fine: border lines in from the ray edge (as the old pattern)
ENGRAVE_S0, ENGRAVE_END = 9.5, 4.0       # same as fusion_master.py
HOLE_D = 3.4

# --- wood
WOOD_EDGE_CLEAR = 1.5
WOOD_BALL_DEPTH = 0.40    # bold, T14
WOOD_V_DEPTH = 0.50       # fine, T2

# --- hub covers: face, counterbore and chamfer are read off fusion_master.py's
# hub_cover_body() at run time (hub_face()). Only the layout rules live here.
HUB_CLEAR = 1.5           # cut to any edge of the face, the chamfer's inner edge counting as one
HUB_EYE_CHAMFERED = True  # keep the chamfer's width off the eye-side edges too (README, "Hub covers")
HUB_CBORE_CLEAR = 1.5     # cut to the counterbore
HUB_A_WALL = 0.6          # wood left between the crescent and the star at the surface
HUB_A_SHAPE = (4.6, 3.9, 1.1, 2.4, 8.2)   # crescent R1, R2, offset, star R, star offset: the proposal's proportions
HUB_A_HW = 0.50           # T14 at 0.40 leaves 0.49 a side; 0.50 so that no slot is under 1.0 (README)
HUB_SLACK = 0.05          # layout margin over every clearance above, so the checks never sit on the limit

# --- headband wooden cover plates (headband.py, v4_params.json)
HEAD_A, HEAD_B = 78.0, 99.0
PLATE_OFFSET = 4.0 + 7.0                  # BAND_T + WOOD_T: outer face off the skin ellipse
PLATE_H = 17.0 + 2 * (0.2 + 3.0)          # 23.4
PLATES = {                                # theta0, theta1, bolt thetas (degrees)
    "plate1": (40.15, 70.55, (48.05, 62.05)),
    "plate2": (90.20, 108.40, (100.05,)),
}
PLATE_KEEP = 4.5          # radius kept clear round each bolt: head ~3.0 + 1.5

# -------------------------------------------------------------------- arms io
for _n in ('adsk', 'adsk.core', 'adsk.fusion'):
    sys.modules[_n] = types.ModuleType(_n)
sys.modules['adsk'].core = sys.modules['adsk.core']
sys.modules['adsk'].fusion = sys.modules['adsk.fusion']
FM = {}
exec(open(os.path.join(HERE, '..', '..', 'hardware', 'cad', 'master', 'fusion_master.py')).read(), FM)
assert (ENGRAVE_S0, ENGRAVE_END) == (FM['ENGRAVE_S0'], FM['ENGRAVE_END']), "fusion_master.py moved the engraving limits"


# --------------------------------------------------------------------- cutters
class Cutter:
    def __init__(self, name, desc, prof, width_at):
        self.name, self.desc, self.prof, self.width_at = name, desc, prof, width_at


def _v_prof(r):
    return np.maximum(r - V_TIP / 2, 0.0) / math.tan(V_HALF)


def _ball_prof(r):
    r = np.minimum(r, BALL_R)
    return BALL_R - np.sqrt(BALL_R ** 2 - r ** 2) + np.where(r >= BALL_R, 9.0, 0.0)


T2 = Cutter("T2", "30 degree V-bit, 0.3 mm tip", _v_prof,
            lambda d: V_TIP + 2 * d * math.tan(V_HALF))
T14 = Cutter("T14", "tapered ball nose R0.5", _ball_prof,
             lambda d: 2 * math.sqrt(max(BALL_R ** 2 - (BALL_R - d) ** 2, 0)))


# ---------------------------------------------------------------------- canvas
class Canvas:
    """A part's face. Millimetres, x right, y up, origin at the bounding box's
    lower left; the pixel grid is PX mm, row 0 at the top."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.W, self.H = int(round(w / PX)), int(round(h / PX))
        self.layers = {}
        self.outline = Image.new('L', (self.W * 4, self.H * 4), 0)
        self.holes = Image.new('L', (self.W * 4, self.H * 4), 0)
        self.keep = Image.new('L', (self.W * 4, self.H * 4), 0)
        self.chamfer = None
        self.chamfer_e = None     # distance (mm) per pixel to the chamfered edges only; None = every edge

    def pix_mm(self):
        """Pixel centres in canvas mm, (X, Y) arrays."""
        X = (np.arange(self.W) + 0.5) * PX
        Y = self.h - (np.arange(self.H) + 0.5) * PX
        return np.meshgrid(X, Y)

    def px(self, p, k=1):
        return ((p[0]) / PX * k, (self.h - p[1]) / PX * k)

    def _dr(self, img):
        return ImageDraw.Draw(img)

    def add_outline(self, poly):
        self._dr(self.outline).polygon([self.px(p, 4) for p in poly], fill=255)

    def add_disc(self, which, c, r):
        img = {'outline': self.outline, 'holes': self.holes, 'keep': self.keep}[which]
        (x, y), rr = self.px(c, 4), r / PX * 4
        self._dr(img).ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)

    def add_hole_poly(self, poly):
        self._dr(self.holes).polygon([self.px(p, 4) for p in poly], fill=255)

    def layer(self, kind, cutter, depth):
        key = (kind, cutter.name, depth)
        if key not in self.layers:
            self.layers[key] = (Image.new('L', (self.W, self.H), 0), cutter, depth, kind)
        return self.layers[key][0]

    def line(self, pts, cutter, depth):
        self._dr(self.layer('line', cutter, depth)).line([self.px(p) for p in pts], fill=255, width=1)

    def fill(self, pts, cutter, depth):
        self._dr(self.layer('fill', cutter, depth)).polygon([self.px(p) for p in pts], fill=255)

    def masks(self):
        def down(img):
            return np.asarray(img.resize((self.W, self.H), Image.BOX)) > 127
        out, hol, keep = down(self.outline), down(self.holes), down(self.keep)
        return out, hol, keep

    def depth(self):
        out, hol, keep = self.masks()
        d = np.zeros((self.H, self.W), np.float32)
        for (img, cutter, D, kind) in self.layers.values():
            m = np.asarray(img) > 0
            r = ndi.distance_transform_edt(~m) * PX
            z = np.clip(D - cutter.prof(r), 0.0, D)
            d = np.maximum(d, z.astype(np.float32))
        self.eng = np.where(out & ~hol, d, 0.0)       # the engraving alone, no chamfer
        if self.chamfer:
            if self.chamfer_e is not None:
                e = self.chamfer_e
            else:
                e = ndi.distance_transform_edt(np.pad(out, 1))[1:-1, 1:-1] * PX   # to the outline, holes ignored
            c = self.chamfer
            d = np.maximum(d, np.clip(c - e, 0, c).astype(np.float32))
        mat = out & ~hol
        return np.where(mat, d, 0.0), mat


# ---------------------------------------------------------------- glyph pieces
def circ(cx, cy, r, n=40, a0=0.0, a1=2 * math.pi):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n))
            for i in range(n + 1)]


def star_pts(n, R, k, rot=0.0):
    return [(R * math.cos(rot + 2 * math.pi * i / n), R * math.sin(rot + 2 * math.pi * i / n))
            for i in range(n)]


def star4(cx, cy, R, rin_f=0.36, rot=math.pi / 2):
    pts = []
    for k in range(8):
        r = R if k % 2 == 0 else R * rin_f
        pts.append((cx + r * math.cos(rot + k * math.pi / 4), cy + r * math.sin(rot + k * math.pi / 4)))
    return pts


def bez(p0, c, p1, n=18):
    return [((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * c[0] + t * t * p1[0],
             (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * c[1] + t * t * p1[1]) for t in [i / n for i in range(n + 1)]]


def glyph_full(suit, R):
    """The suit's pentagram figure after graphics/cards/STYLE.md ('how the points are
    drawn'), in a frame where +a points toward the stone. R is the outermost
    groove centre. Returns (lines, fills)."""
    lines, fills = [], []
    if suit == "wands":                    # straight chords, a ray leaving each point
        Rf = 0.66 * R
        v = star_pts(5, Rf, 2)
        lines.append([v[i] for i in (0, 2, 4, 1, 3, 0)])
        for (x, y) in v:
            u = math.hypot(x, y)
            lines.append([(x / u * 0.80 * R, y / u * 0.80 * R), (x / u * R, y / u * R)])
    elif suit == "swords":                 # straight chords, every point spiked
        Rf = 0.66 * R
        v = star_pts(5, Rf, 2)
        lines.append([v[i] for i in (0, 2, 4, 1, 3, 0)])
        for (x, y) in v:
            u = math.hypot(x, y)
            ux, uy = x / u, y / u
            hb = 0.30
            fills.append([(ux * Rf * 0.92 - uy * hb, uy * Rf * 0.92 + ux * hb), (ux * R, uy * R),
                          (ux * Rf * 0.92 + uy * hb, uy * Rf * 0.92 - ux * hb)])
    elif suit == "cups":                   # chords bow inward, points open
        Rf = 0.80 * R
        v = star_pts(5, Rf, 2)
        ro = max(0.5, 0.17 * R)
        for i in range(5):
            a, b = v[i], v[(i + 2) % 5]
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            lines.append(bez(a, (mid[0] * 0.35, mid[1] * 0.35), b))
        for (x, y) in v:
            lines.append(circ(x, y, ro, 20))
    elif suit == "pentacles":              # points solid, shut inside two rings
        ring_in = R - PENT_RING_GAP
        lines.append(circ(0, 0, R, 72))
        lines.append(circ(0, 0, ring_in, 72))
        v = star_pts(5, ring_in, 2)
        lines.append([v[i] for i in (0, 2, 4, 1, 3, 0)])
        for (x, y) in v:
            fills.append(circ(x, y, PENT_DOT_R, 12))
    return lines, fills


FULL_MIN = {"wands": 2.2, "swords": 2.2, "cups": 2.2, "pentacles": 2.6}


def glyph_mini(suit, R):
    """The suit's single-point mark, for where the ray is too narrow for the figure."""
    lines, fills = [], []
    if suit == "wands":                    # a dot and a fan of rays
        fills.append(circ(0, 0, 0.30, 12))
        for deg in (180, 150, 210, 125, 235):
            t = math.radians(deg)
            ln = R if abs(deg - 180) < 40 else 0.8 * R
            lines.append([(0.75 * math.cos(t), 0.75 * math.sin(t)), (ln * math.cos(t), ln * math.sin(t))])
    elif suit == "swords":                 # a spike
        fills.append([(R, 0), (0, 0.36), (-R * 0.8, 0), (0, -0.36)])
    elif suit == "cups":                   # an open point
        lines.append(circ(0, 0, 0.62 * R, 32))
    elif suit == "pentacles":              # a solid point in a ring
        lines.append(circ(0, 0, 0.80 * R, 36))
        fills.append(circ(0, 0, 0.30, 12))
    return lines, fills


# ------------------------------------------------------------------------ arms
def ray_frame_fns(L):
    def centre(s):
        return FM['ray_centre'](L, min(max(s / L, 0.0), 1.0))

    def width(s):
        return FM['ray_width'](min(max(s / L, 0.0), 1.0))

    def frame(s):
        a, b = centre(s - 0.02), centre(s + 0.02)
        tx, ty = b[0] - a[0], b[1] - a[1]
        h = math.hypot(tx, ty)
        return centre(s), (tx / h, ty / h)

    def put(s, pts):
        (px_, py_), (tx, ty) = frame(s)
        return [(px_ + tx * a - ty * b, py_ + ty * a + tx * b) for (a, b) in pts]

    def across(s, d):
        (px_, py_), (tx, ty) = frame(s)
        return (px_ - ty * d, py_ + tx * d)

    return centre, width, frame, put, across


def build_arm(name, variant):
    kind = "straight" if "straight" in name else "diagonal"
    side = +1 if name.endswith("_R") else -1
    suit = ARM_SUIT[name]
    tab, holes, start, ang, s_ring, ring = FM['arm_layout'](kind)
    L = s_ring - FM['RING_END']
    sgn = -side
    ca, sa = math.cos(ang), math.sin(ang)

    def to_part(s, v):
        return (start[0] + s * ca - v * sa, sgn * (start[1] + s * sa + v * ca))

    def tp(p):
        return to_part(p[0], p[1])

    c_, up, lo, _t = FM['ray_points'](L, 240)
    ray = [tp(p) for p in up + lo[::-1]]
    ringc = (ring[0], sgn * ring[1])
    rr = FM['RING_OD'] / 2
    tabpoly = [(tab[0], sgn * tab[2]), (tab[1], sgn * tab[2]), (tab[1], sgn * tab[3]), (tab[0], sgn * tab[3])]
    allx = [p[0] for p in ray + tabpoly] + [ringc[0] - rr, ringc[0] + rr]
    ally = [p[1] for p in ray + tabpoly] + [ringc[1] - rr, ringc[1] + rr]
    x0, y0 = min(allx), min(ally)
    cv = Canvas(max(allx) - x0, max(ally) - y0)
    sh = lambda p: (p[0] - x0, p[1] - y0)
    cv.add_outline([sh(p) for p in ray])
    cv.add_outline([sh(p) for p in tabpoly])
    cv.add_disc('outline', sh(ringc), rr)
    cv.add_disc('holes', sh(ringc), FM['RING_BORE'] / 2)
    for (hx, hv) in holes:
        cv.add_disc('holes', sh((hx, sgn * hv)), HOLE_D / 2)

    centre, width, frame, put, across = ray_frame_fns(L)
    D = ARM_A_DEPTH if variant == "A" else ARM_B_DEPTH
    hw = T2.width_at(D) / 2
    s_end = L - ENGRAVE_END

    prims = []          # what was drawn, in the ray's own (s, v): vectors.py works from these

    def emit(lines, fills, tag="figure"):
        for ln in lines:
            cv.line([sh(tp(p)) for p in ln], T2, D)
        for fl in fills:
            cv.fill([sh(tp(p)) for p in fl], T2, D)
        prims.append(dict(tag=tag, lines=lines, fills=fills))

    def glyph_at(sc, R, suit, full):
        ln, fl = (glyph_full if full else glyph_mini)(suit, R)
        return [put(sc, l) for l in ln], [put(sc, f) for f in fl]

    def centreline(s0, s1):
        n = max(2, int((s1 - s0) / 0.4))
        return [centre(s0 + (s1 - s0) * i / n) for i in range(n + 1)]

    if variant == "A":                     # bold: beads of suit figures down the ray
        margin = ARM_EDGE_CLEAR + hw + 0.05
        placed, s = [], ENGRAVE_S0 + 0.3
        while True:
            R = ARM_A_RCAP
            for _ in range(8):
                R = min(ARM_A_RCAP, width(s + R) / 2 - margin)
            full = R >= FULL_MIN[suit]
            if not full:
                R = min(R, 1.7)
            if R < 0.9:
                s += 0.4
                continue
            sc = s + R
            if sc + R > s_end:
                break
            placed.append((sc, R, full))
            s = sc + R + (0.9 if full else 0.6) + (0.45 if full else 0.0)
        for (sc, R, full) in placed:
            emit(*glyph_at(sc, R, suit, full))
            prims[-1].update(sc=sc, R=R, full=full)
        for (a, b) in zip(placed[:-1], placed[1:]):
            s0, s1 = a[0] + a[1] + 0.55, b[0] - b[1] - 0.55
            if s1 - s0 > 0.8:
                emit([centreline(s0, s1)], [], tag="join")
                prims[-1].update(s0=s0, s1=s1)
        nj = sum(1 for p in prims if p['tag'] == "join")
        desc = "%d figures (%d full, %d single-point marks), %s" % (
            len(placed), sum(1 for p in placed if p[2]), sum(1 for p in placed if not p[2]),
            "%d centre-line pieces between them" % nj if nj else "no room for a centre line between them")
    else:                                  # fine: ruled border and a row of single-point marks
        n = 60
        for sd in (+1, -1):
            path = []
            for i in range(n + 1):
                s = ENGRAVE_S0 + (L - 2.0 - ENGRAVE_S0) * i / n
                path.append(across(s, sd * (width(s) / 2 - ARM_B_BORDER)))
            cv.line([sh(tp(p)) for p in path], T2, D)
        placed, s = [], ENGRAVE_S0 + 1.2
        while True:
            R = 1.3
            for _ in range(6):
                R = min(1.3, width(s + R) / 2 - (ARM_B_BORDER + hw + 0.3 + hw))
            sc = s + max(R, 0.9)
            if sc + R > s_end:
                break
            placed.append((sc, R))
            s = sc + max(R, 0.9) + 1.9
        for (sc, R) in placed:
            emit(*glyph_at(sc, max(R, 0.9), suit, False))
        desc = "ruled border and %d single-point marks" % len(placed)
    info = dict(tool=T2, depth=D, edge=ARM_EDGE_CLEAR, desc=desc,
                outline_note="tab + ray + R%.0f ring - bore - 2 screw holes" % rr,
                prims=prims, L=L, hw=hw, to_canvas=lambda p: sh(tp(p)), suit=suit)
    return cv, info


# ------------------------------------------------------------------- hub cover
_HUB_FACES = {}


def hub_face(sgn):
    """The hub cover's front face as fusion_master.py's hub_cover_body() builds
    it, in the eye's native (x, y): its solid calls are replayed as point tests
    on a plane 0.3 under the front face (contours.install_recorder), deeper
    than the grid so that the face's own margin does not flatten the field."""
    if sgn in _HUB_FACES:
        return _HUB_FACES[sgn]
    log, restore = C.install_recorder(FM)
    try:
        body = FM['hub_cover_body'](sgn)
    finally:
        restore()
    e = FM['Eye']()
    c0 = np.array(e.c, float)
    basis = np.array([e.l, e.a, e.f], float)
    base = C.base_primitive(body.tree)
    bc, axes, half = base[1], base[2], base[3]
    corners = np.array([bc + i * half[0] * axes[0] + j * half[1] * axes[1] + k * half[2] * axes[2]
                        for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)])
    nat = (corners - c0) @ basis.T
    (x0, y0, _z0), (x1, y1, zf) = nat.min(0), nat.max(0)
    grid = C.Grid(x0 - 1.0037, x1 + 1, y0 - 1.0061, y1 + 1, 0.02)   # off the face's own lines, so no sample sits on an edge
    X, Y = grid.mesh()
    pts = c0 + np.outer(X.ravel(), basis[0]) + np.outer(Y.ravel(), basis[1]) + (zf - 0.3) * basis[2]
    M = C.margin(body.tree, pts).reshape(X.shape)
    loops = [C.sharpen(C.simplify(l, 0.002)) for l in C.contour(-M, grid)]
    loops.sort(key=lambda l: -abs(C.area(l)))
    face = loops[0] if C.area(loops[0]) > 0 else loops[0][::-1]
    cbores = []
    for h in loops[1:]:
        cc = h.mean(0)
        cbores.append((float(cc[0]), float(cc[1]), float(np.hypot(*(h - cc).T).mean()), h))
    in_box = (np.abs(X.ravel() - (x0 + x1) / 2) < (x1 - x0) / 2) & (np.abs(Y.ravel() - (y0 + y1) / 2) < (y1 - y0) / 2)
    reach = [w for (k, tgt, tool, w) in log if tgt is body and k == 'sub' and (C.margin(tool, pts[in_box]) > 0).any()]
    yout = y1 if sgn > 0 else y0
    tol = 1e-3
    face = face.copy()
    for col, v in ((0, x0), (0, x1), (1, yout)):          # snap onto the box's own lines
        face[np.abs(face[:, col] - v) < 0.005, col] = v
    cham, other = [], []
    for p, q in zip(face, np.roll(face, -1, axis=0)):
        on = ((abs(p[0] - x0) < tol and abs(q[0] - x0) < tol) or (abs(p[0] - x1) < tol and abs(q[0] - x1) < tol) or
              (abs(p[1] - yout) < tol and abs(q[1] - yout) < tol))
        (cham if on else other).append((p, q))
    out = dict(face=face, cbores=cbores, zf=float(zf), x0=float(x0), x1=float(x1), yout=float(yout), sgn=sgn,
               chamfer=FM['HUB_CHAMFER'], chamfer_edges=cham, plain_edges=other, cuts_reaching_face=reach)
    _HUB_FACES[sgn] = out
    return out


def _edges_dist(pts, segs):
    if not segs:
        return np.full(len(pts), np.inf)
    return np.min([C.seg_points_dist(pts, np.array([p, q]), closed=False) for (p, q) in segs], axis=0)


def hub_clearance(face, pts):
    """For points on the face (native x, y): distance to the nearest edge, the
    chamfer's inner edge counting as one; and to the visible counterbore's rim."""
    pts = np.asarray(pts, float)
    c = face['chamfer']
    d_ch = _edges_dist(pts, face['chamfer_edges']) - c
    d_pl = _edges_dist(pts, face['plain_edges']) - (c if HUB_EYE_CHAMFERED else 0.0)
    d_edge = np.minimum(d_ch, d_pl)
    d_edge = np.where(C.inside(pts, face['face']), d_edge, -d_edge)
    d_cb = np.min([np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r for (cx, cy, r, _h) in face['cbores']], axis=0)
    return d_edge, d_cb


def crescent(cx, cu, R1, R2, d, n=120):
    """Filled crescent in (x, u): u away from the eye; horns toward -u."""
    xi = (d * d + R1 * R1 - R2 * R2) / (2 * d)
    yi = math.sqrt(R1 * R1 - xi * xi)
    th = math.atan2(yi, -xi)
    outer = [(cx + R1 * math.sin(th - 2 * th * i / n), cu + R1 * math.cos(th - 2 * th * i / n)) for i in range(n + 1)]
    ph = math.atan2(yi, -xi + d)
    inner = [(cx + R2 * math.sin(-ph + 2 * ph * i / n), cu - d + R2 * math.cos(-ph + 2 * ph * i / n))
             for i in range(1, n)]
    return outer + inner


def _poly_gap(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return min(C.seg_points_dist(C.densify(a, 0.02), b).min(), C.seg_points_dist(C.densify(b, 0.02), a).min())


def hub_design(face, variant):
    """The design on one cover, in native (x, y). Returns (lines, fills, cutter,
    depth, hw, desc, layout numbers)."""
    sgn = face['sgn']
    nat = lambda pts: [(x, sgn * u) for (x, u) in pts]       # (x, u) -> native (x, y)
    cbx, cby, cbr, _h = face['cbores'][0]
    if variant == "A":
        hw = HUB_A_HW
        r1n, r2n, dn, rsn, offn = HUB_A_SHAPE
        top = face['x1'] - HUB_CLEAR - face['chamfer'] - hw - HUB_SLACK
        uout = abs(face['yout']) - HUB_CLEAR - face['chamfer'] - hw - HUB_SLACK
        wall = HUB_A_WALL + 2 * hw
        R1 = r1n
        while R1 > 2.0:
            k = R1 / r1n
            R2, d, Rs = r2n * k, dn * k, rsn * k
            cx, cu = top - R1, uout - R1
            cres = crescent(cx, cu, R1, R2, d)
            us = cu - offn * k
            while _poly_gap(cres, star4(cx, us, Rs, 0.38)) < wall:
                us -= 0.02
            star = star4(cx, us, Rs, 0.38)
            fills = [nat(cres), nat(star)]
            pts = np.vstack([C.densify(f, 0.05) for f in fills])
            de, dc = hub_clearance(face, pts)
            if de.min() >= HUB_CLEAR + hw + HUB_SLACK - 1e-6 and dc.min() >= HUB_CBORE_CLEAR + hw + HUB_SLACK - 1e-6:
                break
            R1 -= 0.01
        lay = dict(R1=R1, R2=R2, offset=d, star_R=Rs, crescent_centre=(cx, sgn * cu), star_centre=(cx, sgn * us),
                   star_to_crescent_offset=cu - us)
        return [], fills, T14, WOOD_BALL_DEPTH, hw, "crescent and star, filled, horns toward the eye", lay
    hw = T2.width_at(WOOD_V_DEPTH) / 2
    x_c = cbx + cbr + HUB_CBORE_CLEAR + hw + 0.9 + 1.2
    u_c = sgn * cby + 1.0
    k = 1.0
    while k > 0.3:
        lines = []
        for deg, ln in ((30, 5.6), (60, 6.8), (90, 8.2), (120, 6.8), (150, 5.6)):
            t = math.radians(deg)          # 90 = straight up the face (+x); 0 = away from the eye
            lines.append(nat([(x_c + 2.4 * k * math.sin(t), u_c + 2.4 * k * math.cos(t)),
                              (x_c + ln * k * math.sin(t), u_c + ln * k * math.cos(t))]))
        fills = [nat(circ(x_c, u_c, 0.9, 16)[:-1])]
        pts = np.vstack([C.densify(l, 0.05, closed=False) for l in lines] + [C.densify(fills[0], 0.05)])
        de, dc = hub_clearance(face, pts)
        if de.min() >= HUB_CLEAR + hw + HUB_SLACK - 1e-6 and dc.min() >= HUB_CBORE_CLEAR + hw + HUB_SLACK - 1e-6:
            break
        k -= 0.01
    return lines, fills, T2, WOOD_V_DEPTH, hw, "fan of five rays from a dot", dict(scale=k, centre=(x_c, sgn * u_c))


def build_hub(side, variant):
    """Front face of a wooden hub cover, seen from the front of the crown:
    canvas x = -native y (the _R cover's outer edge on the left), canvas y =
    native x (up). The face, its counterbore and chamfer come from hub_face()."""
    sgn = +1 if side == "R" else -1
    face = hub_face(sgn)
    F = face['face']
    xo, yo = (-F[:, 1]).min(), F[:, 0].min()
    to_c = lambda p: (-p[1] - xo, p[0] - yo)
    cv = Canvas((-F[:, 1]).max() - xo, F[:, 0].max() - yo)
    cv.add_outline([to_c(p) for p in F])
    for (_x, _y, _r, h) in face['cbores']:
        cv.add_hole_poly([to_c(p) for p in h])
    cv.chamfer = face['chamfer']
    Xc, Yc = cv.pix_mm()
    natpts = np.column_stack([(Yc + yo).ravel(), (-(Xc + xo)).ravel()])
    cv.chamfer_e = _edges_dist(natpts, face['chamfer_edges']).reshape(Xc.shape)
    lines, fills, T, D, hw, desc, lay = hub_design(face, variant)
    for ln in lines:
        cv.line([to_c(p) for p in ln], T, D)
    for fl in fills:
        cv.fill([to_c(p) for p in fl], T, D)
    info = dict(tool=T, depth=D, edge=HUB_CLEAR, desc=desc, chamfer=cv.chamfer, layout=lay,
                prims=[dict(tag="figure", lines=lines, fills=fills)], hw=hw, face=face, to_canvas=to_c,
                outline_note="front face as hub_cover_body() builds it: %.1f x %.1f, one M3 counterbore D%.1f at (%.1f, %.1f) native, "
                             "%.1f mm chamfer on the top, bottom and outer edges" % (
                                 cv.w, cv.h, 2 * face['cbores'][0][2], face['cbores'][0][0], face['cbores'][0][1], cv.chamfer))
    return cv, info


# ---------------------------------------------------------------- cover plates
def offset_pt(t, off):
    t = math.radians(t)
    x, y = HEAD_A * math.sin(t), HEAD_B * math.cos(t)
    nx, ny = HEAD_B * math.sin(t), HEAD_A * math.cos(t)
    n = math.hypot(nx, ny)
    return (x + off * nx / n, y + off * ny / n)


def arc_off(t0, t1, off=PLATE_OFFSET, steps=4000):
    tot, p = 0.0, offset_pt(t0, off)
    for i in range(1, steps + 1):
        q = offset_pt(t0 + (t1 - t0) * i / steps, off)
        tot += math.hypot(q[0] - p[0], q[1] - p[1])
        p = q
    return tot


def build_plate(pname, side, variant):
    """Unrolled outer face of a wooden cover plate. x runs along the band, h is
    the height (23.4). Seen from outside the head the forehead end is on the
    right for _R and on the left for _L."""
    t0, t1, bolts = PLATES[pname]
    S = arc_off(t0, t1)
    bs = [arc_off(t0, tb) for tb in bolts]            # bolt positions, from the forehead end
    cv = Canvas(S, PLATE_H)
    cv.add_outline([(0, 0), (S, 0), (S, PLATE_H), (0, PLATE_H)])
    X = (lambda s: S - s) if side == "R" else (lambda s: s)
    P = lambda s, h: (X(s), h)
    hm = PLATE_H / 2
    for sb in bs:
        cv.add_disc('holes', P(sb, hm), 3.4 / 2)
        cv.add_disc('keep', P(sb, hm), PLATE_KEEP)
    # free slots between bolts and the ends
    edges = [4.3] + sum([[sb - PLATE_KEEP, sb + PLATE_KEEP] for sb in bs], []) + [S - 4.3]
    slots = [(edges[i], edges[i + 1]) for i in range(0, len(edges), 2) if edges[i + 1] - edges[i] >= 3.6]
    if variant == "A":
        T, D = T14, WOOD_BALL_DEPTH
        i0, c = 2.7, 2.2
        fr = [(i0, i0 + c), (i0 + c, i0), (S - i0 - c, i0), (S - i0, i0 + c), (S - i0, PLATE_H - i0 - c),
              (S - i0 - c, PLATE_H - i0), (i0 + c, PLATE_H - i0), (i0, PLATE_H - i0 - c), (i0, i0 + c)]
        cv.line([P(*p) for p in fr], T, D)
        for (a, b) in slots:
            R = min(3.4, (b - a) / 2 - 0.8)
            sc = (a + b) / 2
            cv.fill([P(*p) for p in star4(sc, hm, R, 0.36)], T, D)
            if R > 2.2:
                for dy in (-1, 1):
                    cv.fill([P(*p) for p in circ(sc, hm + dy * (R + 2.4), 0.5, 12)], T, D)
        desc = "ruled chamfered frame, a filled four-point star in each gap between bolts, dots above and below"
    else:
        T, D = T2, WOOD_V_DEPTH
        for h in (2.8, PLATE_H - 2.8):
            cv.line([P(3.0, h), P(S - 3.0, h)], T, D)
        for (a, b) in slots:
            sc = (a + b) / 2
            ax = (b - a) / 2 - 0.9
            ay = min(12.0, ax * 1.8)
            base = 5.2
            for deg, f in ((25, 0.7), (57.5, 0.85), (90, 1.0), (122.5, 0.85), (155, 0.7)):
                t = math.radians(deg)
                cv.line([P(sc + 1.9 * math.cos(t), base + 1.9 * math.sin(t)),
                         P(sc + ax * f * math.cos(t), base + ay * f * math.sin(t))], T, D)
            cv.line([P(*p) for p in circ(sc, base, 1.1, 24)], T, D)
        desc = "two ruled lines and a fan of five rays in each gap between bolts"
    info = dict(tool=T, depth=D, edge=WOOD_EDGE_CLEAR, desc=desc,
                outline_note="unrolled outer face %.1f x %.1f; bolt keep-out R%.1f at %s mm from the forehead end" % (
                    S, PLATE_H, PLATE_KEEP, ", ".join("%.1f" % b for b in bs)))
    return cv, info


# ------------------------------------------------------------------- output
def check(cv, info, dmap, mat):
    eng = cv.eng > 0.004
    out, hol, keep = cv.masks()
    res = {}
    e_edge = ndi.distance_transform_edt(np.pad(out, 1))[1:-1, 1:-1] * PX
    if cv.chamfer_e is not None:          # the chamfer's inner edge counts as an edge
        e_edge = np.minimum(e_edge, cv.chamfer_e - cv.chamfer)
    res['edge'] = float(e_edge[eng].min()) if eng.any() else None
    # distance to holes and keep-outs
    res['hole'] = float((ndi.distance_transform_edt(~hol) * PX)[eng].min()) if (eng.any() and hol.any()) else None
    res['keep'] = float((ndi.distance_transform_edt(~keep) * PX)[eng].min()) if (eng.any() and keep.any()) else None
    res['inside'] = bool((eng & ~mat).sum() == 0)
    res['area'] = float(eng.sum() * PX * PX)
    res['deepest'] = float(dmap.max())
    res['deepest_eng'] = float(cv.eng.max())
    return res


def black_depth(family):
    """Depth that is black in a map: the hub's chamfer is deeper than any engraving."""
    return {"arm": MAX_DEPTH_AL, "hub": MAX_CHAMFER}.get(family, MAX_DEPTH_WOOD)


def write_part(stem, cv, info, family, variant, notes, rows):
    dmap, mat = cv.depth()
    res = check(cv, info, dmap, mat)
    dmax = black_depth(family)
    assert res['deepest'] <= dmax + 1e-6, (stem, res)
    assert res['deepest_eng'] <= (MAX_DEPTH_AL if family == "arm" else MAX_DEPTH_WOOD) + 1e-6, (stem, res)
    if family == "hub":
        assert info['chamfer'] <= MAX_CHAMFER
    v = np.where(mat, np.round(65535 * (1 - dmap / dmax)), 65535).astype(np.uint16)
    Image.fromarray(v).save(os.path.join(HERE, stem + '.png'))
    Image.fromarray((mat * 255).astype(np.uint8)).save(os.path.join(HERE, stem + '_mask.png'))
    meta = {
        "part": stem, "family": family, "variant": variant,
        "mm_per_pixel": PX, "pixels": [cv.W, cv.H], "size_mm": [round(cv.w, 2), round(cv.h, 2)],
        "black_means_depth_mm": dmax, "white_means": "untouched surface (and everything outside the part)",
        "tool_assumed": "%s %s" % (info['tool'].name, info['tool'].desc),
        "design_depth_mm": info['depth'],
        "groove_width_at_surface_mm": round(info['tool'].width_at(info['depth']), 2),
        "chamfer_mm": info.get('chamfer'),
        "design": info['desc'], "outline": info['outline_note'], "view": notes,
        "mask_file": stem + "_mask.png (255 = material, 0 = outside or a hole)",
        "checks": {"nearest_cut_to_part_edge_mm": res['edge'], "required_mm": info['edge'],
                   "nearest_cut_to_hole_or_keepout_mm": res['hole'], "required_hole_mm": 1.5 if family == "hub" else None,
                   "nearest_cut_to_bolt_keepout_mm": res['keep'], "bolt_keepout_radius_mm": PLATE_KEEP if family == "plate" else None,
                   "cut_area_mm2": round(res['area'], 1)},
    }
    json.dump(meta, open(os.path.join(HERE, stem + '.json'), 'w'), indent=1)
    rows.append((stem, family, variant, info, res, dmap, mat, cv))
    ok = res['inside'] and (res['edge'] is None or res['edge'] >= info['edge'] - 0.03)
    if family == "hub" and res['hole'] is not None:
        ok = ok and res['hole'] >= 1.5 - 0.03
    if res['keep'] is not None:
        ok = ok and res['keep'] >= 0.0
    print("%-34s %5.1f x %5.1f  edge %5s  hole %5s  deepest %.2f  %s  %s" % (
        stem, cv.w, cv.h, "%.2f" % res['edge'] if res['edge'] is not None else '-',
        "%.2f" % res['hole'] if res['hole'] is not None else '-', res['deepest'],
        "OK" if ok else "**FAIL**", info['desc']))
    return ok


# --------------------------------------------------------------------- sheets
def font(sz):
    for p in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/SFNS.ttf",
              "/Library/Fonts/Arial.ttf"):
        try:
            return ImageFont.truetype(p, sz)
        except Exception:
            pass
    return ImageFont.load_default()


GROUND = (22, 24, 30)


def shade(dmap, mat, dmax, base):
    h = -ndi.gaussian_filter(dmap.astype(np.float64), 0.9)
    gy, gx = np.gradient(h, PX)
    gx, gy = gx * 0.55, gy * 0.55
    nx, ny, nz = -gx, gy, np.ones_like(gx)        # rows run down, so +gy is a slope up the page
    n = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    L = np.array([-0.55, 0.60, 0.58])
    L = L / np.linalg.norm(L)
    s = (nx * L[0] + ny * L[1] + nz * L[2]) / n / L[2] * L[2] / (L[2])
    s = np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / n, 0, 1) / L[2]
    s = np.clip(s, 0, 1.25)
    occl = 1.0 - 0.45 * np.clip(dmap / dmax, 0, 1)
    col = np.array(base, float)[None, None, :] * (0.30 + 0.70 * s[..., None]) * occl[..., None]
    img = np.where(mat[..., None], np.clip(col, 0, 255), np.array(GROUND, float)[None, None, :])
    return Image.fromarray(img.astype(np.uint8))


def grey(dmap, mat, dmax):
    g = np.clip(255 * (1 - dmap / dmax), 0, 255)
    img = np.where(mat[..., None], g[..., None] * np.ones(3), np.array(GROUND, float)[None, None, :])
    return Image.fromarray(img.astype(np.uint8))


def sheet(rows, shaded):
    pad, lab_h = 26, 50
    groups = [
        ("ARMS, bold (A): CHOSEN 2026-11-27", [r for r in rows if r[1] == "arm" and r[2] == "A"]),
        ("ARMS, fine (B)", [r for r in rows if r[1] == "arm" and r[2] == "B"]),
        ("HUB COVERS, on the cover as built now: A (chosen) and B (_fine)", [r for r in rows if r[1] == "hub"]),
        ("COVER PLATES, bold (A): chosen, STILL ON THE OLD PLATES, to be redrawn", [r for r in rows if r[1] == "plate" and r[2] == "A"]),
        ("COVER PLATES, fine (B), old plates", [r for r in rows if r[1] == "plate" and r[2] == "B"]),
    ]
    tiles = {}
    for (stem, fam, var, info, res, dmap, mat, cv) in rows:
        dmax = black_depth(fam)
        if shaded:
            base = (178, 180, 186) if fam == "arm" else (212, 160, 104)
            im = shade(dmap, mat, dmax, base)
        else:
            im = grey(dmap, mat, dmax)
        w, h = int(round(cv.w * SHEET_PXMM)), int(round(cv.h * SHEET_PXMM))
        tiles[stem] = im.resize((w, h), Image.LANCZOS)
    maxw = 3000
    f1, f2, f3 = font(24), font(17), font(15)
    y, placed = pad, []
    for (title, grp) in groups:
        y += 38
        placed.append(("T", title, pad, y - 34))
        x, rowh = pad, 0
        for r in grp:
            t = tiles[r[0]]
            if x + t.width + pad > maxw:
                x, y, rowh = pad, y + rowh + lab_h + pad, 0
            placed.append(("I", r, x, y))
            x += max(t.width, 260) + pad
            rowh = max(rowh, t.height)
        y += rowh + lab_h + pad
    W = maxw
    img = Image.new('RGB', (W, y + pad), (10, 11, 14))
    dr = ImageDraw.Draw(img)
    for p in placed:
        if p[0] == "T":
            dr.text((p[2], p[3]), p[1], font=f1, fill=(235, 220, 170))
        else:
            r, x, yy = p[1], p[2], p[3]
            t = tiles[r[0]]
            img.paste(t, (x, yy))
            dr.text((x, yy + t.height + 4), r[0], font=f2, fill=(230, 230, 235))
            info = r[3]
            dr.text((x, yy + t.height + 25), "%s  %.2f mm deep  %.1f x %.1f mm" % (
                info['tool'].name, info['depth'], r[7].w, r[7].h), font=f3, fill=(150, 156, 170))
    img.save(os.path.join(HERE, 'sheet_shaded.png' if shaded else 'sheet.png'))


def main():
    rows, allok = [], True
    for arm in ("arm_straight_L", "arm_straight_R", "arm_diagonal_L", "arm_diagonal_R"):
        for var in ("A", "B"):
            cv, info = build_arm(arm, var)
            stem = "%s_%s%s" % (arm, ARM_SUIT[arm], "" if var == "A" else "_fine")
            allok &= write_part(stem, cv, info, "arm", var,
                                "engraved face seen from +z in the arm's own sketch frame (x right, y up), as fusion_master.py draws it", rows)
    for side in ("R", "L"):
        for var in ("A", "B"):
            cv, info = build_hub(side, var)
            stem = "hub_cover_%s%s" % (side, "" if var == "A" else "_fine")
            allok &= write_part(stem, cv, info, "hub", var,
                                "front face seen from the front of the crown; the _R cover (wearer's right) has its outer edge on the left", rows)
    for pn in ("plate1", "plate2"):
        for side in ("R", "L"):
            for var in ("A", "B"):
                cv, info = build_plate(pn, side, var)
                stem = "wood_%s_%s%s" % (pn, side, "" if var == "A" else "_fine")
                allok &= write_part(stem, cv, info, "plate", var,
                                    "outer face unrolled, seen from outside the head; forehead end on the right for _R, on the left for _L", rows)
    sheet(rows, False)
    sheet(rows, True)
    print("ALL OK" if allok else "SOME CHECKS FAILED")


if __name__ == "__main__":
    main()
