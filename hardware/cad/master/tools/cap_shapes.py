"""Shapes for the crown's wooden band caps: the hub covers and the band's covers.

    ~/.local/share/crown-cad/bin/python -I hardware/cad/master/tools/cap_shapes.py

Writes ../caps_design.json and ../caps-options.png from the dials below.
Nothing here talks to CAD: fusion_master.py and ../../headband/headband.py are
read headless (adsk and build123d stubbed, no solid is built), the hub cover's
own solid calls are replayed as point tests (../../engravings/contours.py), and
the eye comes from ../ref/*.mesh.json. Why each shape is what it is:
../docs/cap-shapes.md.
"""
import json
import math
import os
import sys
import time
import types

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.dirname(HERE)
MECH = os.path.dirname(MASTER)
sys.path.insert(0, os.path.join(MECH, "engravings"))   # python -I leaves it off the path
import contours as C                                    # noqa: E402

OUT_JSON = os.path.join(MASTER, "caps_design.json")
OUT_PNG = os.path.join(MASTER, "caps-options.png")

# ===========================================================================
# DIALS
# ===========================================================================
DIALS = dict(
    # --- hub covers, every option -----------------------------------------
    hub_roll_w=3.0,          # the face rolls over this far in from the outer edges
    hub_roll_h=3.0,          # ... and has dropped this much at the edge: equal, so a fillet R3 in CAD
    hub_roll_top=1.9,        # the top edge over the hood: the lip in front of the diagonal arm's slot keeps 2.5
    hub_eye_round=1.5,       # the eye-side edge: a round, the size of today's chamfer
    hub_eye_gap=0.6,         # to the eye's housing, where the outline passes it above today's box
    hub_jog=(-3.0, -0.5),    # the eye-side edge leans out from the nose to the flank over this span of x
    hub_arm_clear=0.6,       # outboard of the ear the cover goes back to the hood's depth, with a slot for
                             # the straight arm cut from the back: the arm's outline plus this, to this in front of it
    hub_jaw_min=3.0,         # wood left under that slot narrower than this goes with it
    hub_tip_r=1.25,          # least half-width of any tip (2.5 of oak across)
    hub_inner_r=1.6,         # least inside corner: the 1/8 in cutter
    # --- A, corona arc -------------------------------------------------------
    A_r_out=58.0, A_top_deg=8.0, A_bot_deg=-29.5, A_corner_r=4.0,
    # --- B, crescent cradle --------------------------------------------------
    B_tips=((10.0, 35.4), (-3.0, 58.6), (-25.0, 23.6)), B_tip_r=2.5,   # top horn, widest point, bottom horn
    # --- C, twin-ray flare ---------------------------------------------------
    C_body=((-21.5, 29.0), (-21.5, 49.0), (-12.0, 57.8), (6.5, 57.8), (6.5, 33.0)), C_body_r=6.0,
    C_straight=((-13.5, 53.0, 7.0), (-13.5, 69.0, 2.0)), C_diag=((1.5, 50.5, 7.0), (16.0, 60.5, 2.0)), C_valley_r=6.0,
    # --- D, soft cushion -----------------------------------------------------
    D_box=(-21.0, 6.2, 57.6), D_corner_r=6.0,
    # --- band covers, every option ------------------------------------------
    band_roll_top=3.0,       # round on the top edge, crests and ends (W = H)
    band_roll_bot=1.5,       # round on the bottom edge: today's WOOD_R, because of the kerf's lip
    band_overhang=4.0,       # least reach past the band plate's end, over the arch
    band_cross_min=45.0,     # least angle between the outline and the channel's ceiling, the groove and the kerf
    # --- E, crown points ------------------------------------------------------
    E_crest_h=5.5, E_crest_half=10.0, E_crest_tip_r=2.5, E_valley_r=5.0,
    band_end_r=(4.0, 3.0),   # the outline's corners at an arch end, top and bottom
    # --- F, rising suns -------------------------------------------------------
    F_sun_r=7.0, F_sun_h=5.0, F_valley_r=4.0,
    # --- G, moon horns --------------------------------------------------------
    G_horn_h=5.0, G_horn_in=4.5, G_dip=3.5, G_tip_r=1.5,
    # --- H, soft cushion -----------------------------------------------------
    H_corner_r=(5.0, 3.0),
    # --- the picks ------------------------------------------------------------
    pick_hub="A", pick_band="E",
)

HUB_OPTIONS = {"A": "corona arc", "B": "crescent cradle", "C": "twin-ray flare", "D": "soft cushion"}
BAND_OPTIONS = {"E": "crown points", "F": "rising suns", "G": "moon horns", "H": "soft cushion"}

H2 = 0.05      # mm per pixel of every 2D field
HV = 0.15      # mm per voxel of the hub cover's 3D model
HF = 0.08      # mm per voxel of the local checks

# ===========================================================================
# THE BUILDERS, HEADLESS
# ===========================================================================
for _n in ("adsk", "adsk.core", "adsk.fusion"):
    sys.modules.setdefault(_n, types.ModuleType(_n))
sys.modules["adsk"].core = sys.modules["adsk.core"]
sys.modules["adsk"].fusion = sys.modules["adsk.fusion"]
FM = {}
exec(open(os.path.join(MASTER, "fusion_master.py")).read(), FM)
BAND_NOTE = FM["_load_band_params"]()


class _TBM:
    @staticmethod
    def copy(s):
        return C.Solid(s.tree)


FM["_tbm"] = lambda: _TBM()

_b3 = types.ModuleType("build123d")
for _nm in ("Align", "Axis", "Box", "Circle", "Cone", "Cylinder", "Plane", "Polyline", "Pos", "Vector",
            "RectangleRounded", "Spline", "export_stl", "extrude", "fillet", "sweep", "make_face", "mirror"):
    setattr(_b3, _nm, type(_nm, (), {}))
_saved_b3 = sys.modules.get("build123d")
sys.modules["build123d"] = _b3
HB = {"__name__": "headband_headless", "__file__": os.path.join(MECH, "headband", "headband.py")}
exec(open(HB["__file__"]).read(), HB)
if _saved_b3 is not None:
    sys.modules["build123d"] = _saved_b3

E = FM["Eye"]()
EYE_C = np.array(E.c, float)
EYE_B = np.array([E.l, E.a, E.f], float)       # native x, y, z in the band frame


def nat_to_band(p):
    p = np.atleast_2d(np.asarray(p, float))
    return EYE_C + p[:, :1] * EYE_B[0] + p[:, 1:2] * EYE_B[1] + p[:, 2:3] * EYE_B[2]


def replay(fn, *args):
    """Call one of fusion_master's body builders with its solid calls recorded."""
    log, restore = C.install_recorder(FM)
    try:
        out = fn(*args)
    finally:
        restore()
    return out, log


def margin_grid(tree, xs, ys, zs, chunk=40):
    """Signed margin of a replayed solid on a native (x, y, z) grid; > 0 inside."""
    out = np.empty((len(xs), len(ys), len(zs)), np.float32)
    Y, Z = np.meshgrid(ys, zs, indexing="ij")
    for i0 in range(0, len(xs), chunk):
        xx = xs[i0:i0 + chunk]
        X = np.repeat(xx[:, None, None], len(ys), 1).repeat(len(zs), 2)
        YY = np.broadcast_to(Y, X.shape)
        ZZ = np.broadcast_to(Z, X.shape)
        P = EYE_C + np.outer(X.ravel(), EYE_B[0]) + np.outer(YY.ravel(), EYE_B[1]) + np.outer(ZZ.ravel(), EYE_B[2])
        out[i0:i0 + len(xx)] = C.margin(tree, P).reshape(X.shape)
    return out


# ===========================================================================
# 2D FIELDS: a mask on a grid, booleans, rounding, outlines
# ===========================================================================
class Grid2:
    def __init__(self, x0, x1, y0, y1, h=H2):
        self.h = h
        self.xs = np.arange(x0, x1, h) + h / 2
        self.ys = np.arange(y0, y1, h) + h / 2
        self.X, self.Y = np.meshgrid(self.xs, self.ys, indexing="ij")

    def disc(self, cx, cy, r):
        return (self.X - cx) ** 2 + (self.Y - cy) ** 2 <= r * r

    def half(self, p, n):
        """Points on the side of the line through p that n points to."""
        return (self.X - p[0]) * n[0] + (self.Y - p[1]) * n[1] >= 0

    def poly(self, pts):
        img = Image.new("L", (len(self.ys), len(self.xs)), 0)
        q = [((y - self.ys[0]) / self.h + 0.5, (x - self.xs[0]) / self.h + 0.5) for (x, y) in pts]
        ImageDraw.Draw(img).polygon(q, fill=1)
        return np.asarray(img, bool)

    def dist_in(self, m):
        """Distance (mm) from each point inside m to the nearest point outside."""
        return ndi.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1] * self.h

    def round_convex(self, m, r):
        """Opening by a disc of radius r: every convex corner and tip at least r."""
        if r <= 0:
            return m
        core = self.dist_in(m) >= r
        return (self.dist_out(core) <= r) & m

    def round_concave(self, m, r):
        """Closing by a disc of radius r: every inside corner at least r. Beyond
        the grid counts as empty."""
        if r <= 0:
            return m
        bg = ~m
        d = ndi.distance_transform_edt(np.pad(bg, 1, constant_values=True))[1:-1, 1:-1] * self.h
        core = d >= r
        d2 = ndi.distance_transform_edt(~np.pad(core, 1, constant_values=True))[1:-1, 1:-1] * self.h
        return m | (d2 > r)

    def dist_out(self, m):
        """Distance (mm) from each point outside m to the nearest point of m."""
        return ndi.distance_transform_edt(~np.pad(m, 1, constant_values=False))[1:-1, 1:-1] * self.h

    def outline(self, m, tol=0.005):
        """The mask's boundary as closed polylines (blurred one pixel, traced at
        the half level, simplified to tol), the largest first, counter-clockwise."""
        F = 0.5 - ndi.gaussian_filter(np.pad(m.astype(float), 3), 1.0)
        g = types.SimpleNamespace(x0=self.xs[0] - 3 * self.h, y0=self.ys[0] - 3 * self.h, h=self.h)
        loops = C.contour(F.T, g)
        loops = [C.simplify(l, tol) for l in loops]
        loops.sort(key=lambda l: -abs(C.area(l)))
        return [l if C.area(l) > 0 else l[::-1] for l in loops]

    def tips_thinner_than(self, m, r):
        """What no disc of radius r inside m reaches: (area mm2, how far it
        reaches past the discs, mm). A square corner reaches 0.41 r; a tip
        thinner than 2r reaches further."""
        rest = m & ~self.round_convex(m, r)
        if not rest.any():
            return 0.0, 0.0
        return float(rest.sum()) * self.h ** 2, float(self.dist_out(m & ~rest)[rest].max())

    def corners_tighter_than(self, m, r):
        """Area (mm2) a disc of radius r rolled round the outside cannot reach: inside corners under r."""
        return float((self.round_concave(m, r) & ~m).sum()) * self.h ** 2


def arc_pts(cx, cy, r, a0, a1, n=None):
    n = n or max(8, int(abs(a1 - a0) * r / 0.2))
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(a0, a1, n)]


def roll(d, w, hgt):
    """Elliptic quarter round: the drop of the face at distance d in from an edge."""
    if w <= 0 or hgt <= 0:
        return np.zeros_like(d)
    t = np.clip(1.0 - d / w, 0.0, 1.0)
    return hgt * (1.0 - np.sqrt(np.maximum(0.0, 1.0 - t * t)))


# ===========================================================================
# THE EYE, FROM ITS MESHES
# ===========================================================================
def load_mesh(path, key):
    d = json.load(open(path))[key]
    v = np.asarray(d["xyz"], float).reshape(-1, 3)
    return v, np.asarray(d["idx"], int).reshape(-1, 3)


MESH_BACK = load_mesh(os.path.join(MASTER, "ref", "eye_v63_bodies.mesh.json"), "Back cover (PC)")
MESH_FRONT = load_mesh(os.path.join(MASTER, "ref", "eye_front_built.mesh.json"), "front (proposal, wood)")


def mesh_halfwidth(mesh, xq, zlim=(-40.0, 40.0)):
    """Largest |y| of the mesh in each plane x = xq, counting only z inside zlim."""
    v, f = mesh
    out = np.full(len(xq), -np.inf)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    for (p, q) in ((a, b), (b, c), (c, a)):
        lo, hi = np.minimum(p[:, 0], q[:, 0]), np.maximum(p[:, 0], q[:, 0])
        for k, x0 in enumerate(xq):
            m = (lo <= x0) & (hi >= x0) & (hi > lo)
            if not m.any():
                continue
            t = (x0 - p[m, 0]) / (q[m, 0] - p[m, 0])
            y = p[m, 1] + t * (q[m, 1] - p[m, 1])
            z = p[m, 2] + t * (q[m, 2] - p[m, 2])
            ok = (z >= zlim[0]) & (z <= zlim[1])
            if ok.any():
                out[k] = max(out[k], np.abs(y[ok]).max())
    return out


def eye_inner_edge(dials):
    """The hub cover's eye-side edge, y_in(x), for the _R cover.

    Never inside today's cuts (the nose at EYE_DISC_R + HUB_EYE_GAP below x
    -0.5, the flank at EYE_SIDE_TOP + HUB_EYE_GAP above), never closer than
    hub_eye_gap to the housing's mesh, and today's 0.4 jog at x -0.5 leaned
    out over hub_jog so the edge is one smooth line."""
    r_nose = FM["EYE_DISC_R"] + FM["HUB_EYE_GAP"]
    flank = FM["EYE_SIDE_TOP"] + FM["HUB_EYE_GAP"]
    xq = np.arange(-40.0, 30.0001, 0.25)
    old = np.where(xq < -0.5, np.sqrt(np.maximum(r_nose ** 2 - xq ** 2, 0.0)), flank)
    house = mesh_halfwidth(MESH_BACK, xq, zlim=(-25.0, -2.0)) + dials["hub_eye_gap"]
    j0, j1 = dials["hub_jog"]
    y0 = math.sqrt(r_nose ** 2 - j0 ** 2)
    lean = np.where((xq >= j0) & (xq <= j1), y0 + (flank - y0) * (xq - j0) / (j1 - j0), -np.inf)
    y_in = np.maximum.reduce([old, house, lean])
    return xq, y_in, old, house


# ===========================================================================
# HUB COVERS
# ===========================================================================
def hub_numbers():
    """Today's hub cover, as hub_cover_body() works it out."""
    hz = FM["BAND_H"] / 2 + FM["WOOD_GAP"] + FM["WOOD_FLANGE_T"]
    xn_lo, xn_hi = -hz - FM["EYE_Z0"], hz - FM["EYE_Z0"]
    xn_split = min(FM["tab_xn"]() + FM["TAB_H"] / 2 + 0.9, FM["EYE_RAMP_XN"]) + FM["HUB_SPLIT_GAP"]
    zf = FM["EYE_RING_Z"] + FM["HUB_T"]
    r2 = math.sqrt(2.0)
    t_end = r2 * (FM["HUB_XOUT"] - FM["HUB_MIN_WALL"] - (FM["SADDLE_XL"] - FM["FACET_C"])) - FM["HUB_POCKET"]
    zn_back = E.zm + (FM["HUB_POCKET"] - t_end) / r2
    xn = FM["tab_xn"]()
    return dict(xn_lo=xn_lo, xn_hi=xn_hi, y_in0=20.0, y_out=FM["HUB_XOUT"], xn_split=xn_split, zf=zf,
                zn_back=zn_back, zm=E.zm, bolt_x=xn, bolts=[(xn, y) for y in FM["EAR_Y"]],
                hidden=[(xn, y) for y in FM["EAR_Y"] if y in FM["HUB_HIDDEN"]],
                shown=[(xn, y) for y in FM["EAR_Y"] if y not in FM["HUB_HIDDEN"]],
                cbore_r=FM["HUB_CBORE"][0] / 2, cbore_d=FM["HUB_CBORE"][1], hole_r=1.7,
                hidden_top=FM["EYE_RING_Z"] + FM["HUB_HEAD_H"], relief_x=xn + FM["RAY_W_ROOT"] / 2 + FM["RAY_AMP"] + 0.5,
                seat_y=FM["SADDLE_XL"])


def hub_tree(sgn, ext=None, new_cuts=False, dials=None):
    """hub_cover_body() line for line, with its box's extents as arguments.

    ext None rebuilds today's body exactly. new_cuts makes the two changes the
    new shapes need: the lower half's seat on the ear stops at the ear's end
    (SADDLE_XL + 0.5), and the straight arm relief runs out through the back
    (today it leaves a 0.15 sliver at y 52.5 to 55).
    Outboard of the ear the cover is then as deep as the hood, and hub_eval()
    takes the straight arm's slot out of it (arm_slot_2d)."""
    n = hub_numbers()
    ext = dict(n, **(ext or {}))
    e = E
    xn_lo, xn_hi, y_out, zn_back, zf = ext["xn_lo"], ext["xn_hi"], ext["y_out"], n["zn_back"], n["zf"]
    xn_split = n["xn_split"]
    xa, za, o = FM["facet_frame"](e, sgn)
    box_o, cyl, sub, isect = FM["box_o"], FM["cyl"], FM["sub"], FM["isect"]
    vadd = FM["vadd"]
    body = e.box(xn_lo, xn_hi, sgn * ext["y_in0"], sgn * y_out, zn_back, zf)
    behind = cyl(e.pt(FM["EYE_BACK_CX"], -300, FM["EYE_BACK_CZ"]), e.pt(FM["EYE_BACK_CX"], 300, FM["EYE_BACK_CZ"]),
                 FM["EYE_BACK_R"] + FM["PLATE_SEAT_GAP"])
    ylim = (-300, 300) if not new_cuts else ((-300, n["seat_y"] + 0.5) if sgn > 0 else (-(n["seat_y"] + 0.5), 300))
    isect(behind, e.box(xn_lo - 1, xn_split, ylim[0], ylim[1], -100, 100), "lower half only")
    sub(body, behind, "seat on the ear")
    pocket = box_o(vadd(vadd(o, xa, 99.85), za, FM["HUB_POCKET"] / 2 - 100.0), xa, e.l,
                   200.3, 100.0, 200.0 + FM["HUB_POCKET"])
    isect(pocket, e.box(xn_split, xn_hi + 1, -300, 300, -100, 100), "upper half only")
    sub(body, pocket, "pocket over the diagonal tab")
    sub(body, e.box(xn_split, xn_hi + 1, 0.0, sgn * (FM["SADDLE_XL"] - FM["FACET_C"] + 0.5), zn_back - 1, e.zm + 0.2),
        "the saddle's front")
    if new_cuts:
        sub(body, e.box(xn_split - 1, n["relief_x"], sgn * 44.0, sgn * (y_out + 1), zn_back - 1, e.zm + 0.6),
            "straight arm relief, through the back")
    else:
        sub(body, e.box(xn_split - 1, n["relief_x"], sgn * 44.0, sgn * (y_out + 1), e.zm - FM["ARM_T"] - 0.6, e.zm + 0.6),
            "straight arm relief")
    sub(body, cyl(e.pt(0, 0, -100), e.pt(0, 0, 100), FM["EYE_DISC_R"] + FM["HUB_EYE_GAP"]), "the eye's nose")
    half = FM["EYE_SIDE_TOP"] + FM["HUB_EYE_GAP"]
    sub(body, e.box(-0.5, 100, -half, half, -100, 100), "the eye's flank")
    xn = n["bolt_x"]
    for y in FM["EAR_Y"]:
        if y in FM["HUB_HIDDEN"]:
            sub(body, cyl(e.pt(xn, sgn * y, zn_back - 1), e.pt(xn, sgn * y, n["hidden_top"]), n["cbore_r"]), "hidden M3 head")
            continue
        sub(body, cyl(e.pt(xn, sgn * y, zn_back - 1), e.pt(xn, sgn * y, zf + 1), n["hole_r"]), "M3 through")
        sub(body, cyl(e.pt(xn, sgn * y, zf - n["cbore_d"]), e.pt(xn, sgn * y, zf + 1), n["cbore_r"]), "M3 head")
    return body


def hood_wall_y():
    """y + z (native) along which the hood keeps HUB_MIN_WALL across (in y) outside
    its pocket face, as hub_cover_body()'s t_end does at the back corner."""
    return (FM["SADDLE_XL"] - FM["FACET_C"]) + E.zm + FM["HUB_POCKET"] * math.sqrt(2.0) + FM["HUB_MIN_WALL"]


def hood_apex_y():
    """y of the ridge where the tab pocket's two faces meet, nearest the front."""
    xa, za, o = FM["facet_frame"](E, +1)
    r2 = math.sqrt(2.0)
    a = o[0] * 0 + (FM["SADDLE_XL"] - FM["FACET_C"])
    # za . (p - o) = HUB_POCKET and xa . (p - o) = -0.3, in native (y, z): y + z and y - z
    s_plus = a + E.zm + FM["HUB_POCKET"] * r2
    s_minus = a - E.zm - 0.3 * r2
    return (s_plus + s_minus) / 2


def arm_slot_2d(g, dials):
    """Outboard of the ear (y > SADDLE_XL + 0.5): where the cover stops hub_arm_clear in
    front of the straight arm instead of going back to the hood's depth. The arm's
    outline seen from the front, grown by hub_arm_clear, plus any wood under it
    narrower than hub_jaw_min."""
    n = hub_numbers()
    ga, m, ring = arm_local_mask("straight", 0.05)
    loop = ga.outline(m)[0]
    nat = [(FM["tab_xn"]() + v, FM["TAB_X0"] + x) for (x, v) in loop]
    arm = g.poly(nat)
    slot = g.dist_out(arm) <= dials["hub_arm_clear"]
    zone = g.Y > n["seat_y"] + 0.5
    return slot & zone, zone


def hub_grid():
    return Grid2(-36.0, 22.0, 12.0, 74.0)


def tapered_capsule(g, p0, r0, p1, r1):
    """Convex hull of two discs: a lobe from a wide root to a round tip."""
    d = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    ux, uy = (p1[0] - p0[0]) / d, (p1[1] - p0[1]) / d
    s = (r0 - r1) / d
    c = math.sqrt(max(0.0, 1 - s * s))
    pts = []
    for sign in (+1, -1):
        nx, ny = s * ux - sign * c * uy, s * uy + sign * c * ux
        pts.append(((p0[0] + r0 * nx, p0[1] + r0 * ny), (p1[0] + r1 * nx, p1[1] + r1 * ny)))
    quad = [pts[0][0], pts[0][1], pts[1][1], pts[1][0]]
    return g.poly(quad) | g.disc(p0[0], p0[1], r0) | g.disc(p1[0], p1[1], r1)


def circle3(a, b, c):
    ux, uy, r = FM["circle3"](a, b, c)
    return (ux, uy), r


def hub_outer_shape(opt, g, dials):
    """The option's outline before the eye is taken out of it (R cover)."""
    X, Y = g.X, g.Y
    if opt == "now":
        n = hub_numbers()
        return (X >= n["xn_lo"]) & (X <= n["xn_hi"]) & (Y >= n["y_in0"]) & (Y <= n["y_out"])
    if opt == "A":
        ang = np.degrees(np.arctan2(X, Y))
        m = (np.hypot(X, Y) <= dials["A_r_out"]) & (ang <= dials["A_top_deg"]) & (ang >= dials["A_bot_deg"]) & (Y > 0)
        return g.round_convex(m, dials["A_corner_r"])
    if opt == "B":
        (cx, cy), r = circle3(*dials["B_tips"])
        return g.disc(cx, cy, r)
    if opt == "C":
        m = g.round_convex(g.poly(dials["C_body"]), dials["C_body_r"])
        for (a, b) in (dials["C_straight"], dials["C_diag"]):
            m |= tapered_capsule(g, a[:2], a[2], b[:2], b[2])
        return g.round_concave(m, dials["C_valley_r"])
    if opt == "D":
        x0, x1, y1 = dials["D_box"]
        m = (X >= x0) & (X <= x1) & (Y >= 15.0) & (Y <= y1)
        return g.round_convex(m, dials["D_corner_r"])
    raise ValueError(opt)


def hub_eye_region(g, dials, today=False):
    xq, y_in, old, house = eye_inner_edge(dials)
    yy = np.interp(g.X, xq, old if today else y_in)
    return g.Y < yy


def hub_outline(opt, dials, g=None):
    """(region, outer shape, eye region) on the hub grid, rounded to the cutter."""
    g = g or hub_grid()
    eye = hub_eye_region(g, dials, today=(opt == "now"))
    S = hub_outer_shape(opt, g, dials)
    R = S & ~eye
    if opt != "now":
        R = g.round_convex(R, dials["B_tip_r"] if opt == "B" else dials["hub_tip_r"])
        R = g.round_concave(R, dials["hub_inner_r"]) & ~eye
        lab, k = ndi.label(R)
        if k > 1:
            sizes = ndi.sum(R, lab, range(1, k + 1))
            R = lab == (1 + int(np.argmax(sizes)))
    return R, S, eye


def hub_face(opt, R, eye, g, dials):
    """Native z of the front face over the region: today's plane, rolled over at the edges."""
    n = hub_numbers()
    if opt == "now":
        d = g.dist_in(R)
        cham = np.clip(FM["HUB_CHAMFER"] - d, 0.0, None)
        return n["zf"] - cham
    inside = R | eye
    d_out, idx = ndi.distance_transform_edt(np.pad(inside, 1), return_indices=True)
    d_out = d_out[1:-1, 1:-1] * g.h
    ii = np.clip(idx[0][1:-1, 1:-1] - 1, 0, R.shape[0] - 1)
    jj = np.clip(idx[1][1:-1, 1:-1] - 1, 0, R.shape[1] - 1)
    gx, gy = np.gradient(ndi.gaussian_filter(inside.astype(float), 2.0))
    nx_out = -gx / (np.hypot(gx, gy) + 1e-9)
    s_top = (np.clip((nx_out[ii, jj] - 0.5) / 0.4, 0.0, 1.0) *
             np.clip((g.X[ii, jj] - n["xn_split"]) / 2.0, 0.0, 1.0))
    rad = dials["hub_roll_h"] + (dials["hub_roll_top"] - dials["hub_roll_h"]) * s_top
    wid = dials["hub_roll_w"] + (dials["hub_roll_top"] - dials["hub_roll_w"]) * s_top
    t = np.clip(1.0 - d_out / wid, 0.0, 1.0)
    drop_out = rad * (1.0 - np.sqrt(np.maximum(0.0, 1.0 - t * t)))
    d_eye = g.dist_out(eye)
    drop = np.maximum(drop_out, roll(d_eye, dials["hub_eye_round"], dials["hub_eye_round"]))
    return n["zf"] - drop


_HUB2D = {}


def hub_2d(opt, dials):
    key = (opt, json.dumps(dials, sort_keys=True, default=str))
    if key not in _HUB2D:
        g = hub_grid()
        R, S, eye = hub_outline(opt, dials, g)
        face = hub_face(opt, R, eye, g, dials)
        xi, yi = np.where(R)
        ext = dict(xn_lo=g.xs[xi.min()] - 1.0, xn_hi=g.xs[xi.max()] + 1.0, y_in0=g.ys[yi.min()] - 1.0, y_out=g.ys[yi.max()] + 1.0)
        tree = replay(lambda: hub_tree(+1, None if opt == "now" else ext, new_cuts=(opt != "now"), dials=dials))[0]
        slot, zone = arm_slot_2d(g, dials)
        deep = R & zone & ~slot
        has = slot.any(0)
        x_bot = np.where(has, g.xs[np.argmax(slot, axis=0)], -np.inf)
        jaw = deep & (g.X < x_bot[None, :])
        shallow = (R & slot) | (jaw & ~g.round_convex(jaw, dials["hub_jaw_min"] / 2))
        n = hub_numbers()
        relief = (g.X > n["xn_split"] - 1) & (g.X < n["relief_x"]) & (g.Y >= 44.0) & R
        rows = R.any(1)
        y_end = np.where(rows, g.ys[R.shape[1] - 1 - np.argmax(R[:, ::-1], axis=1)], 0.0)
        y_end = np.interp(g.xs, g.xs[rows], y_end[rows])          # rows past the outline take the nearest one's
        apex = hood_apex_y()
        faces_pocket = y_end >= apex + FM["HUB_MIN_WALL"]
        hood_back = np.where(faces_pocket, np.maximum(n["zn_back"], hood_wall_y() - y_end), n["zn_back"])
        _HUB2D[key] = dict(g=g, R=R, S=S, eye=eye, face=face, ext=ext, tree=tree, shallow=shallow, slot=slot,
                           slot_like=shallow | relief, hood_back=hood_back)
    return _HUB2D[key]


def hub_eval(opt, dials, xs, ys, zs, engrave=False):
    """The cover (R side) as voxels on any native grid. engrave: cut design A's
    crescent and star 0.40 into the face, for the pictures only."""
    d = hub_2d(opt, dials)
    g, R, face = d["g"], d["R"], d["face"]
    if engrave:
        art = DESIGN_A["hub_covers"]["hub_cover_R"]
        cut = np.zeros_like(R)
        for pl in art["polys"]:
            cut |= g.poly(pl)
        face = np.where(cut, face - art["depth"], face)
    n = hub_numbers()
    base = margin_grid(d["tree"].tree, xs, ys, zs) > 0
    ii = np.clip(((xs - g.xs[0]) / g.h).round().astype(int), 0, len(g.xs) - 1)
    jj = np.clip(((ys - g.ys[0]) / g.h).round().astype(int), 0, len(g.ys) - 1)
    inx = (xs >= g.xs[0]) & (xs <= g.xs[-1])
    iny = (ys >= g.ys[0]) & (ys <= g.ys[-1])
    Rs = R[np.ix_(ii, jj)] & inx[:, None] & iny[None, :]
    Fs = face[np.ix_(ii, jj)]
    solid = base & Rs[:, :, None] & (zs[None, None, :] <= Fs[:, :, None])
    if opt != "now":
        Ss = d["shallow"][np.ix_(ii, jj)] & inx[:, None] & iny[None, :]
        solid &= ~(Ss[:, :, None] & (zs[None, None, :] < n["zm"] + dials["hub_arm_clear"]))
        zh = np.interp(xs, g.xs, d["hood_back"])
        solid &= ~((xs[:, None, None] > n["xn_split"]) & (zs[None, None, :] < zh[:, None, None]))
    return solid


def hub_body(opt, dials, h=HV, engrave=False):
    """(solid, xs, ys, zs, 2D data) on a grid round the whole cover."""
    d = hub_2d(opt, dials)
    e = d["ext"]
    n = hub_numbers()
    xs = np.arange(e["xn_lo"], e["xn_hi"], h) + h / 2
    ys = np.arange(e["y_in0"], e["y_out"], h) + h / 2
    zs = np.arange(n["zn_back"] - 0.6, n["zf"] + 0.6, h) + h / 2
    return hub_eval(opt, dials, xs, ys, zs, engrave), xs, ys, zs, d


def sample_mesh(mesh, step=0.1, box=None):
    """Points on a triangle mesh about step apart (seeded, so every run is the
    same); only triangles touching box. Edges are sampled at step as well."""
    v, f = mesh
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    if box is not None:
        lo, hi = np.array(box[0]), np.array(box[1])
        mn, mx = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
        keep = np.all(mx >= lo, axis=1) & np.all(mn <= hi, axis=1)
        a, b, c = a[keep], b[keep], c[keep]
    rng = np.random.default_rng(0)
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    cnt = np.ceil(area * 2.0 / step ** 2).astype(int)
    tri = np.repeat(np.arange(len(a)), cnt)
    r1, r2 = rng.random(len(tri)), rng.random(len(tri))
    flip = r1 + r2 > 1
    r1, r2 = np.where(flip, 1 - r1, r1), np.where(flip, 1 - r2, r2)
    pts = [a[tri] + r1[:, None] * (b - a)[tri] + r2[:, None] * (c - a)[tri]]
    for (p, q) in ((a, b), (b, c), (c, a)):
        ln = np.linalg.norm(q - p, axis=1)
        k = np.ceil(ln / step).astype(int) + 1
        idx = np.repeat(np.arange(len(p)), k)
        t = np.concatenate([np.linspace(0, 1, kk) for kk in k])
        pts.append(p[idx] + t[:, None] * (q - p)[idx])
    return np.vstack(pts)


def _obstacles():
    """Everything round a hub cover, as native-frame surface points."""
    if "obst" in _SCENE:
        return _SCENE["obst"]
    from scipy.spatial import cKDTree
    ob = {}
    for (name, kind, side, _c) in FM["ARMS"]:
        if side > 0:
            ob["arm_" + kind] = arm_points(kind, side, 0.1, clip=40.0)[0]
    near = ((-40.0, 15.0, -30.0), (25.0, 80.0, 5.0))
    ob["eye_housing"] = sample_mesh(MESH_BACK, 0.1, near)
    ob["eye_front"] = sample_mesh(MESH_FRONT, 0.1, near)
    inv = np.linalg.inv(EYE_B)
    for key, fn, box in (("saddle", FM["saddle_body"], (15, 50, 70, 120, -13, 13)),
                         ("back_plate", FM["backplate_bodies"], (15, 50, 104, 113, -14, 14))):
        sv, xs, ys, zs = replay_voxels(fn, (), box, 0.2)
        bnd = sv & ~ndi.binary_erosion(sv)
        idx = np.argwhere(bnd)
        P = np.stack([xs[idx[:, 0]], ys[idx[:, 1]], zs[idx[:, 2]]], 1)
        ob[key] = (P - EYE_C) @ inv
    _SCENE["obst"] = {k: (v, cKDTree(v)) for k, v in ob.items()}
    return _SCENE["obst"]


def runs_per_column(solid):
    """Columns along z holding more than one run of wood: what two setups cannot reach."""
    s = solid.astype(np.int8)
    starts = (np.diff(s, axis=2, prepend=0) == 1).sum(2)
    return starts


def hole_wall(solid, hole, h):
    """Least wood between a hole and any other outside surface, from a voxel field."""
    filled = solid | hole
    d = ndi.distance_transform_edt(np.pad(filled, 1))[1:-1, 1:-1, 1:-1] * h
    touch = solid & ndi.binary_dilation(hole)
    return float(d[touch].min()) if touch.any() else float("nan")


def hub_checks_3d(opt, dials):
    n = hub_numbers()
    out = {}
    solid, xs, ys, zs, d = hub_body(opt, dials, HV)
    out["volume_mm3"] = float(solid.sum()) * HV ** 3
    zi = np.where(solid.any((0, 1)))[0]
    out["depth_z"] = [float(zs[zi.min()] - HV / 2), float(zs[zi.max()] + HV / 2)]
    out["stock_thickness"] = out["depth_z"][1] - out["depth_z"][0]
    rc = runs_per_column(solid)
    out["columns_with_two_runs_mm2"] = float((rc > 1).sum()) * HV ** 2
    p, nrm = surface_points(solid, xs, ys, zs)
    for key, (pts, tree) in _obstacles().items():
        dist, idx = tree.query(p)
        out["clear_to_" + key] = float(dist.min())
    # the front face, one surface: biggest step between neighbouring columns inside the outline,
    # away from the counterbore, its hole and the eye-side edge
    top = np.where(solid.any(2), zs[solid.shape[2] - 1 - np.argmax(solid[:, :, ::-1], axis=2)], np.nan)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    (bx, by), = n["shown"]
    keep = np.isfinite(top) & (np.hypot(X - bx, Y - by) > n["cbore_r"] + 2 * HV)
    keep = ndi.binary_erosion(keep, iterations=2)
    jump = np.zeros_like(top)
    for ax in (0, 1):
        dd = np.abs(np.diff(top, axis=ax))
        dd = np.where(np.isnan(dd), 0, dd)
        if ax == 0:
            jump[:-1] = np.maximum(jump[:-1], dd)
        else:
            jump[:, :-1] = np.maximum(jump[:, :-1], dd)
    out["front_face_biggest_step"] = float(jump[keep].max())
    # the side view: the back edge of the outer end, row by row up the cover
    yend = np.where(solid.any(2), Y, -np.inf).max(1)
    g2 = d["g"]
    slot = d.get("slot")
    zmin = []
    for i in range(len(xs)):
        if not np.isfinite(yend[i]):
            continue
        if slot is not None and opt != "now":
            ii2 = int(np.clip(round((xs[i] - g2.xs[0]) / g2.h), 0, len(g2.xs) - 1))
            jj2 = int(np.clip(round((yend[i] - 1.5 - g2.ys[0]) / g2.h), 0, len(g2.ys) - 1))
            if d["slot_like"][ii2, jj2]:
                continue
        band = solid[i] & (ys[:, None] >= yend[i] - 3.0)
        if band.any():
            zmin.append(zs[np.argmax(band.any(0))])
    zmin = np.array(zmin)
    out["side_view_back_edge_biggest_step"] = float(np.abs(np.diff(zmin)).max())
    out["side_view_note"] = "rows through the straight arm's slot and relief left out" if opt != "now" else "every row"
    # walls round each hole: in plan, slice by slice down the hole
    h = HF
    for tag, (cx, cy), r_hole, z_lo, z_hi in (
            ("counterbore", n["shown"][0], n["cbore_r"], n["zf"] - n["cbore_d"], n["zf"]),
            ("bolt_hole", n["shown"][0], n["hole_r"], n["zn_back"], n["zf"] - n["cbore_d"]),
            ("hidden_head", n["hidden"][0], n["cbore_r"], n["zn_back"], n["hidden_top"])):
        lx = np.arange(cx - 8.0, cx + 8.0, h) + h / 2
        ly = np.arange(cy - 8.0, cy + 8.0, h) + h / 2
        lz = np.arange(z_lo + 0.2, z_hi - 0.1, 0.4)
        sol = hub_eval(opt, dials, lx, ly, lz)
        X2, Y2 = np.meshgrid(lx, ly, indexing="ij")
        rr = np.hypot(X2 - cx, Y2 - cy)
        disc, rim = rr <= r_hole, np.abs(rr - r_hole - h) < h
        best = np.inf
        for kz in range(len(lz)):
            sl = sol[:, :, kz]
            if not (sl & rim).any():
                continue
            dd = ndi.distance_transform_edt(np.pad(sl | disc, 1))[1:-1, 1:-1] * h
            best = min(best, float(dd[rim & sl].min()))
        out[tag + "_wall_least"] = best
    # the hood round the diagonal tab: its outer wall, measured across (y) as HUB_MIN_WALL is,
    # and the wood in front of the pocket
    xa, za, o = FM["facet_frame"](E, +1)
    hh = 0.1
    lx = np.arange(n["xn_split"] + 0.2, d["ext"]["xn_hi"], 0.1)
    ly = np.arange(34.0, d["ext"]["y_out"], hh) + hh / 2
    lz = np.arange(n["zn_back"], n["zf"], hh) + hh / 2
    sol = hub_eval(opt, dials, lx, ly, lz)
    X3, Y3, Z3 = np.meshgrid(lx, ly, lz, indexing="ij")
    q = nat_to_band(np.stack([X3.ravel(), Y3.ravel(), Z3.ravel()], 1)) - np.array(o)
    pk = ((q @ np.array(za) < FM["HUB_POCKET"]) & (q @ np.array(xa) > -0.3)).reshape(X3.shape)
    yo = np.where(pk, Y3, -np.inf).max(1)
    wall = []
    for i in range(len(lx)):
        for kz in range(len(lz)):
            if not np.isfinite(yo[i, kz]):
                continue
            j0 = int(np.searchsorted(ly, yo[i, kz] + 1e-9))
            if j0 >= len(ly) or not sol[i, j0, kz]:
                continue
            row = sol[i, j0:, kz]
            wall.append((np.argmin(row) if not row.all() else len(row)) * hh)
    out["hood_outer_wall_least"] = float(min(wall)) if wall else None
    ztop = np.where(pk, Z3, -np.inf).max(2)
    front = []
    for i in range(len(lx)):
        for j in range(len(ly)):
            if np.isfinite(ztop[i, j]):
                col = sol[i, j] & (lz > ztop[i, j])
                if col.any():
                    front.append(col.sum() * hh)
    out["hood_front_wall_least"] = float(min(front)) if front else None
    return out


# ===========================================================================
# BAND COVERS, in each cover's milling frame
# ===========================================================================
# Frame: headband.py's band frame (x across, y forward, z up, z 0 on the band's
# centreline). u = p . e along the chord (build_wood_cover's xof()), z as is;
# every outline wall is cut parallel to d, the milling axis (cover_axes()).
# w is the radial offset from the skin line, as build_wood_cover() uses it.

def band_consts():
    inner_h = HB["BAND_H"] + 2 * HB["WOOD_GAP"]
    return dict(top=inner_h / 2 + HB["WOOD_FLANGE_T"], bot=-inner_h / 2, ceiling=inner_h / 2,
                face_w=HB["BAND_T"] + HB["WOOD_T"], band_w=HB["BAND_T"], flange_w=HB["BAND_T"] - HB["WOOD_FLANGE_D"],
                kerf=(-inner_h / 2 + HB["WOOD_KERF_LIP"], -inner_h / 2 + HB["WOOD_KERF_LIP"] + HB["WOOD_KERF_W"]),
                kerf_d=HB["WOOD_KERF_D"], groove=(inner_h / 2 - HB["WIRE_GROOVE_H"], inner_h / 2),
                groove_d=HB["WIRE_GROOVE_D"], csk_r=HB["WOOD_CSK_D"] / 2, tuck=(HB["WOOD_TUCK_T"], HB["WOOD_TUCK_L"]),
                wood_r=HB["WOOD_R"], notch_h=HB["WOOD_PIVOT_NOTCH"] / 2)


def band_covers():
    """Every cover the generator writes, with what the outline needs from it."""
    k = band_consts()
    out = []
    long_ = HB["wood_covers"](True)
    short = [c for c in HB["wood_covers"](False) if not any(abs(c[0] - a) < 1e-6 and abs(c[1] - b) < 1e-6 for a, b, *_ in long_)]
    plates_long, end_long = HB["v3_plan"](True)
    plates_short, end_short = HB["v3_plan"](False)
    for (t0, t1, ts, nm, mir), band in [(c, "long") for c in long_] + [(c, "short") for c in short]:
        name = nm if band == "long" else nm + "_short"
        e, d = HB["cover_axes"](t0, t1)
        xof = lambda p: p[0] * e[0] + p[1] * e[1]
        dof = lambda p: p[0] * d[0] + p[1] * d[1]
        end_s = end_long if band == "long" else end_short
        anchor_t = HB["theta_at_arc"](end_s - HB["END_BOSS_ARC"], 0.0, +1.0)
        hi_anchor = abs(t1 - anchor_t) < 0.2
        bolts, notches = [], []
        for ta in (HB["_arm_theta"](t) for t in ts):
            px, py = HB["ellipse_point"](ta)
            nx, ny = HB["ellipse_normal"](ta)
            tx, ty = HB["ellipse_tangent"](ta)
            fw = HB["_floor_w"](ta)
            xs = [xof((px + tx * v + nx * w, py + ty * v + ny * w)) for v in (-k["notch_h"], k["notch_h"]) for w in (k["band_w"], fw)]
            mw = fw + (k["face_w"] - fw) / 2.0
            bolts.append(dict(theta=ta, u=xof((px + nx * mw, py + ny * mw)), floor_w=fw))
            notches.append((min(xs), max(xs), fw))
        th = np.linspace(t0 - 12.0, t1 + 12.0, 1201)
        face = np.array([HB["_at"](t, k["face_w"]) for t in th])
        bandf = np.array([HB["_at"](t, k["band_w"]) for t in th])
        out.append(dict(
            name=name, band=band, t0=t0, t1=t1, mirrored=mir, e=e, d=d,
            u_band=(xof(HB["_at"](t0, k["band_w"])), xof(HB["_at"](t1, k["band_w"]))),
            u_face=(xof(HB["_at"](t0, k["face_w"])), xof(HB["_at"](t1, k["face_w"]))),
            arch_end=(True, not hi_anchor), saddle_end=(name.startswith("plate1"), False),
            bolts=bolts, notches=notches, theta=th,
            face_u=face @ np.array(e), face_d=face @ np.array(d),
            band_u=bandf @ np.array(e), band_d=bandf @ np.array(d)))
    return out


def band_grid(cv):
    k = band_consts()
    return Grid2(cv["u_band"][0] - 16.0, cv["u_band"][1] + 16.0, k["bot"] - 3.0, k["top"] + 10.0)


def rounded_rect(g, u0, u1, z0, z1, r_top, r_bot):
    m = (g.X >= u0) & (g.X <= u1) & (g.Y >= z0) & (g.Y <= z1)
    top = g.round_convex(m, r_top) | (g.Y < (z0 + z1) / 2)
    bot = g.round_convex(m, r_bot) | (g.Y >= (z0 + z1) / 2)
    return m & top & bot


ANCHOR_GAP = 0.3   # an elastic-anchor end stops this short of the anchor's face, along the skin arc


def band_ends(cv, dials):
    """The outline's u at each end: band_overhang past an arch end. At an
    elastic anchor the outline runs on 2 mm past the cover's radial end face,
    which stays as the sweep leaves it, ANCHOR_GAP short of the anchor."""
    lo = cv["u_band"][0] - dials["band_overhang"] if cv["arch_end"][0] else cv["u_face"][0] - 2.0
    hi = cv["u_band"][1] + dials["band_overhang"] if cv["arch_end"][1] else cv["u_face"][1] + 2.0
    return lo, hi


def anchor_cap(cv, g):
    """The radial end face at an elastic anchor, ANCHOR_GAP short of it, seen on the outer face."""
    m = np.ones(g.X.shape, bool)
    for side in (0, 1):
        if cv["arch_end"][side]:
            continue
        t = cv["t0"] if side == 0 else cv["t1"]
        s_end = HB["arc_length"](0.0, abs(t)) + (ANCHOR_GAP if side == 0 else -ANCHOR_GAP)
        te = HB["theta_at_arc"](s_end, 0.0, 1.0)
        u_end = float(np.array(HB["_at"](te, band_consts()["face_w"])) @ np.array(cv["e"]))
        m &= (g.X >= u_end) if side == 0 else (g.X <= u_end)
    return m


def band_outline(opt, cv, dials, g=None, capped=True):
    """The cover's outline in (u, z), as a mask on its grid. capped: cut at an
    elastic anchor's radial end face (the true part); uncapped: the outline as
    drawn, which the face's rounds are measured from."""
    g = g or band_grid(cv)
    k = band_consts()
    if opt == "now":
        return (g.X >= cv["u_face"][0]) & (g.X <= cv["u_face"][1]) & (g.Y >= k["bot"]) & (g.Y <= k["top"])
    lo, hi = band_ends(cv, dials)
    rt, rb = dials["band_end_r"]
    lo_r = lo if cv["arch_end"][0] else lo - 10.0      # no corner at an anchor end: the cap cuts it square
    hi_r = hi if cv["arch_end"][1] else hi + 10.0
    base = rounded_rect(g, lo_r, hi_r, k["bot"], k["top"], rt, rb)
    top = k["top"]
    if opt == "E":
        add = np.zeros_like(base)
        for b in cv["bolts"]:
            u = b["u"]
            tri = g.poly([(u - dials["E_crest_half"], top - 2.0), (u, top + dials["E_crest_h"]),
                          (u + dials["E_crest_half"], top - 2.0)])
            add |= g.round_convex(tri, dials["E_crest_tip_r"])
        m = g.round_concave(base | add, dials["E_valley_r"])
    elif opt == "F":
        add = np.zeros_like(base)
        for b in cv["bolts"]:
            rs, hs = dials["F_sun_r"], dials["F_sun_h"]
            add |= g.disc(b["u"], top + hs - rs, rs)
        m = g.round_concave(base | add, dials["F_valley_r"])
    elif opt == "G":
        hh, hin, tip = dials["G_horn_h"], dials["G_horn_in"], dials["G_tip_r"]
        ends = [(lo + hin, +1)] + ([(hi - hin, -1)] if cv["arch_end"][1] else [])
        add = np.zeros_like(base)
        for (uh, inward) in ends:
            add |= tapered_capsule(g, (uh + inward * 5.0, top - 3.0), 5.5, (uh, top + hh - tip), tip)
        if len(ends) == 2:
            span = hi - lo - 2 * hin
            rr = (span / 2) ** 2 / (2 * dials["G_dip"]) + dials["G_dip"] / 2
            dip = g.disc((lo + hi) / 2, top + hh - dials["G_dip"] + rr, rr)
            add &= ~dip
        m = g.round_concave(g.round_convex(base | add, tip), 4.0)
    elif opt == "H":
        m = rounded_rect(g, lo_r, hi_r, k["bot"], k["top"], *dials["H_corner_r"])
    else:
        raise ValueError(opt)
    m &= g.Y >= k["bot"]
    return m & anchor_cap(cv, g) if capped else m


def band_drop(opt, cv, M, g, dials):
    """How far the face falls back from its swept surface: the outline's rounds."""
    k = band_consts()
    if opt == "now":
        dz_top = k["top"] - g.Y
        dz_bot = g.Y - k["bot"]
        r = k["wood_r"]
        return np.maximum(roll(dz_top, r, r), roll(dz_bot, r, r)) * M
    M = band_outline(opt, cv, dials, g, capped=False)
    bottom = M & (g.Y < k["bot"] + 3.0)
    d_all = g.dist_in(M)
    d_nb = g.dist_in(M | (g.Y < k["bot"] + 0.001) & (g.Y > k["bot"] - 5))     # ignore the straight bottom edge
    d_b = g.Y - k["bot"]
    return np.maximum(roll(d_nb, dials["band_roll_top"], dials["band_roll_top"]),
                      roll(np.where(bottom, np.minimum(d_b, d_all + 9 * (~bottom)), 99.0), dials["band_roll_bot"], dials["band_roll_bot"])) * M


DESIGN_A = json.load(open(os.path.join(MECH, "engravings", "design_A.json")))


def hub_checks_2d(opt, R, eye, face, g, dials):
    """What the outline and the face do to the bolts, the hidden head and design A."""
    n = hub_numbers()
    out = {}
    X, Y = g.X, g.Y
    (bx, by), = n["shown"]
    (hx, hy), = n["hidden"]
    cb = (X - bx) ** 2 + (Y - by) ** 2 <= n["cbore_r"] ** 2
    hd = (X - hx) ** 2 + (Y - hy) ** 2 <= n["cbore_r"] ** 2
    d_edge = g.dist_in(R)
    ring = lambda cx, cy, r: (np.abs(np.hypot(X - cx, Y - cy) - r) < g.h * 0.75)
    out["counterbore_wall_in_plan"] = float(d_edge[ring(bx, by, n["cbore_r"]) & R].min())
    out["counterbore_face_drop_max"] = float((n["zf"] - face)[cb].max())
    out["counterbore_depth_least"] = float(face[cb].min() - (n["zf"] - n["cbore_d"]))
    out["hidden_head_wall_in_plan"] = float(d_edge[ring(hx, hy, n["cbore_r"]) & R].min())
    out["wood_over_hidden_head_least"] = float(face[hd & R].min() - n["hidden_top"])
    out["hidden_pocket_inside_outline"] = bool((R | ~hd)[hd].all())
    plateau = R & (face >= n["zf"] - 1e-6)
    dpl = g.dist_in(plateau)
    pts = np.vstack([C.densify(np.asarray(pl, float), 0.05) for pl in DESIGN_A["hub_covers"]["hub_cover_R"]["polys"]])
    ii = np.clip(((pts[:, 0] - g.xs[0]) / g.h).round().astype(int), 0, len(g.xs) - 1)
    jj = np.clip(((pts[:, 1] - g.ys[0]) / g.h).round().astype(int), 0, len(g.ys) - 1)
    inside = plateau[ii, jj].all()
    out["design_A_to_flat_edge_least"] = float(dpl[ii, jj].min()) if inside else -float(g.dist_out(plateau)[ii, jj].max())
    out["design_A_fits_where_it_is"] = bool(out["design_A_to_flat_edge_least"] >= 1.5 - 1e-6)
    a, reach = g.tips_thinner_than(R, dials["hub_tip_r"])
    out["tips_under_2.5_area_mm2"], out["tips_under_2.5_reach_mm"] = a, reach
    out["inside_corners_under_R1.6_mm2"] = g.corners_tighter_than(R, dials["hub_inner_r"])
    out["area_mm2"] = float(R.sum()) * g.h ** 2
    xi, yi = np.where(R)
    out["extent_x"] = [float(g.xs[xi.min()]), float(g.xs[xi.max()])]
    out["extent_y"] = [float(g.ys[yi.min()]), float(g.ys[yi.max()])]
    return out


# ===========================================================================
# PICTURES: a z-buffer seen from the front of the crown, hill-shaded
# ===========================================================================
GROUND = (22, 24, 30)
PAPER = (10, 11, 14)
OAK = (212, 160, 104)
COL = dict(oak=OAK, front=(150, 128, 104), alu=(178, 180, 186), pla=(58, 60, 66), pc=(44, 46, 52),
           white=(226, 226, 230), iris=(42, 62, 140), pupil=(16, 16, 20), cup=(205, 205, 210),
           green=(96, 162, 104), yellow=(226, 190, 92), pink=(222, 142, 162), gray=(172, 172, 178), band=(52, 54, 60))


class View:
    """Pixels as someone facing the wearer sees the crown, swung round by az
    degrees toward the wearer's right. At az 0 the wearer's right (+x) is on
    the left of the picture. Points go in in the band frame (x, y, z)."""

    def __init__(self, u0, u1, z0, z1, px, az=0.0):
        self.u0, self.z1, self.px = u0, z1, px
        self.ca, self.sa = math.cos(math.radians(az)), math.sin(math.radians(az))
        self.W, self.H = int(round((u1 - u0) / px)), int(round((z1 - z0) / px))
        self.depth = np.full(self.H * self.W, -1e9)
        self.nrm = np.zeros((self.H * self.W, 3))
        self.mat = np.zeros((self.H * self.W, 3))

    def copy(self):
        v = View.__new__(View)
        v.__dict__.update({k: (w.copy() if isinstance(w, np.ndarray) else w) for k, w in self.__dict__.items()})
        return v

    def put(self, P, N, col, cull=False, two_sided=False):
        P, N = np.atleast_2d(np.asarray(P, float)), np.asarray(N, float)
        N = np.broadcast_to(N, P.shape) if N.ndim == 1 else N
        u = -P[:, 0] * self.ca + P[:, 1] * self.sa
        dep = P[:, 0] * self.sa + P[:, 1] * self.ca
        nu = -N[:, 0] * self.ca + N[:, 1] * self.sa
        nd = N[:, 0] * self.sa + N[:, 1] * self.ca
        nz = N[:, 2]
        if two_sided:
            f = np.where(nd < 0, -1.0, 1.0)
            nu, nd, nz = nu * f, nd * f, nz * f
        j = ((u - self.u0) / self.px).astype(int)
        i = ((self.z1 - P[:, 2]) / self.px).astype(int)
        ok = (i >= 0) & (i < self.H) & (j >= 0) & (j < self.W)
        if cull:
            ok &= nd > -0.05
        col = np.asarray(col, float)
        col = col[ok] if col.ndim == 2 else np.broadcast_to(col, (int(ok.sum()), 3))
        k = i[ok] * self.W + j[ok]
        d = dep[ok]
        nn = np.stack([nu[ok], nz[ok], nd[ok]], 1)
        o = np.lexsort((d, k))
        k, d, nn, col = k[o], d[o], nn[o], col[o]
        last = np.ones(len(k), bool)
        last[:-1] = k[1:] != k[:-1]
        k, d, nn, col = k[last], d[last], nn[last], col[last]
        win = d > self.depth[k]
        self.depth[k[win]] = d[win]
        self.nrm[k[win]] = nn[win]
        self.mat[k[win]] = col[win]

    def image(self, scale=1.0):
        L = np.array([-0.50, 0.62, 0.60])
        L /= np.linalg.norm(L)
        dep = self.depth.reshape(self.H, self.W)
        empty = dep < -1e8
        n = self.nrm.reshape(self.H, self.W, 3)
        mat = self.mat.reshape(self.H, self.W, 3)
        for _ in range(2):                    # pinholes the point spacing leaves
            den = ndi.uniform_filter((~empty).astype(float), 3)
            hole = empty & (den > 0.55)
            if not hole.any():
                break
            for arr in (n, mat):
                for ch in range(3):
                    num = ndi.uniform_filter(np.where(empty, 0.0, arr[..., ch]), 3)
                    arr[..., ch] = np.where(hole, num / np.maximum(den, 1e-6), arr[..., ch])
            dep = np.where(hole, ndi.maximum_filter(np.where(empty, -1e9, dep), size=3), dep)
            empty = dep < -1e8
        nl = n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9)
        lam = np.clip(nl @ L, 0, 1)
        col = mat * (0.30 + 0.70 * lam[..., None])
        d = np.where(empty, -1e3, dep)
        r = max(1, int(round(0.6 / self.px)))
        near = ndi.maximum_filter(d, size=2 * r + 1)
        occl = np.clip((near - d - 0.4) / 6.0, 0, 0.55)
        col = col * (1 - occl[..., None])
        col[empty] = GROUND
        im = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))
        if scale != 1.0:
            im = im.resize((int(round(im.width * scale)), int(round(im.height * scale))), Image.LANCZOS)
        return im


def put_mesh(view, mesh, col, frame="native"):
    """Rasterise a triangle mesh by sampling each triangle finer than a pixel."""
    v, f = mesh
    vb = nat_to_band(v) if frame == "native" else v
    a, b, c = vb[f[:, 0]], vb[f[:, 1]], vb[f[:, 2]]
    nrm = np.cross(b - a, c - a)
    ln = np.linalg.norm(nrm, axis=1)
    keep = ln > 1e-12
    a, b, c, nrm = a[keep], b[keep], c[keep], nrm[keep] / ln[keep][:, None]
    step = view.px * 0.6
    ext = np.maximum(np.linalg.norm(b - a, axis=1), np.maximum(np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1)))
    nseg = np.clip(np.ceil(ext / step), 1, 400).astype(int)
    for ns in np.unique(nseg):
        sel = nseg == ns
        I, J = np.meshgrid(np.arange(ns + 1), np.arange(ns + 1), indexing="ij")
        m = I + J <= ns
        uu, ww = I[m] / ns, J[m] / ns
        A, B, Cc = a[sel], b[sel], c[sel]
        P = A[:, None, :] + uu[None, :, None] * (B - A)[:, None, :] + ww[None, :, None] * (Cc - A)[:, None, :]
        Nn = np.repeat(nrm[sel][:, None, :], P.shape[1], 1)
        view.put(P.reshape(-1, 3), Nn.reshape(-1, 3), col, two_sided=True)


def arm_local_mask(kind, h):
    """An arm's outline in its own (x, v) frame, as fusion_master's build_arm() draws it."""
    tab, holes, start, ang, s_ring, ring = FM["arm_layout"](kind)
    L = s_ring - FM["RING_END"]
    c, up, lo, tan = FM["ray_points"](L, 60)
    ca, sa = math.cos(ang), math.sin(ang)
    onr = lambda s, v: (start[0] + s * ca - v * sa, start[1] + s * sa + v * ca)
    ray = [onr(*p) for p in up] + [onr(*p) for p in lo[::-1]]
    xs_ = [p[0] for p in ray] + [tab[0], tab[1], ring[0] - 15, ring[0] + 15]
    vs_ = [p[1] for p in ray] + [tab[2], tab[3], ring[1] - 15, ring[1] + 15]
    g = Grid2(min(xs_) - 1, max(xs_) + 1, min(vs_) - 1, max(vs_) + 1, h)
    m = g.poly(ray) | ((g.X >= tab[0]) & (g.X <= tab[1]) & (g.Y >= tab[2]) & (g.Y <= tab[3]))
    m |= g.disc(ring[0], ring[1], FM["RING_OD"] / 2)
    m &= ~g.disc(ring[0], ring[1], FM["RING_BORE"] / 2)
    for (hx, hv) in holes:
        m &= ~g.disc(hx, hv, 1.7)
    return g, m, ring


def arm_to_native(kind, side, x, v, zloc):
    """Local arm (x, v, z out of the engraved face) to native (x, y, z)."""
    if kind == "straight":
        return np.stack([FM["tab_xn"]() + v, side * (FM["TAB_X0"] + x), E.zm - FM["ARM_T"] + zloc], -1)
    r2 = math.sqrt(2.0)
    return np.stack([FM["FACET_Z0"] + 0.3 - FM["EYE_Z0"] + v, side * (FM["SADDLE_XL"] - FM["FACET_C"] + x / r2 + zloc / r2),
                     E.zm - x / r2 + zloc / r2], -1)


def put_arms(view, h=0.15):
    """The four arms (both faces and the rim), their cups and stones."""
    for (name, kind, side, colour) in FM["ARMS"]:
        P, N = arm_points(kind, side, h)
        view.put(nat_to_band(P), N @ EYE_B, COL["alu"], two_sided=True)
        g, m, ring = arm_local_mask(kind, 1.0)
        a0 = arm_to_native(kind, side, np.zeros(1), np.zeros(1), np.zeros(1))[0]
        axis = (arm_to_native(kind, side, np.zeros(1), np.zeros(1), np.ones(1))[0] - a0) @ EYE_B
        axis /= np.linalg.norm(axis)
        rc = nat_to_band(arm_to_native(kind, side, np.array([ring[0]]), np.array([ring[1]]), np.array([FM["ARM_T"]])))[0]
        along = (arm_to_native(kind, side, np.ones(1), np.zeros(1), np.zeros(1))[0] - a0) @ EYE_B
        along /= np.linalg.norm(along)
        across = np.cross(axis, along)
        a_, b_, t_ = FM["STONES"][colour]
        q = np.linspace(-1, 1, int(2 * FM["RING_OD"] / view.px * 0.5) + 2)
        Qa, Qb = np.meshgrid(q, q, indexing="ij")
        r2 = Qa ** 2 + Qb ** 2
        disc = r2 <= 1
        R0 = FM["RING_OD"] / 2 - 0.3
        top = FM["CUP_FLOOR"] + FM["CUP_SEAT"]
        P = rc[None, :] + (Qa[disc] * R0)[:, None] * along + (Qb[disc] * R0)[:, None] * across + top * axis
        view.put(P, axis, COL["cup"], two_sided=True)
        sa_, sb_ = a_ / 2, b_ / 2
        hgt = FM["CUP_FLOOR"] + 1.0 + t_ * np.sqrt(np.maximum(0, 1 - r2[disc]))
        P = rc[None, :] + (Qa[disc] * sb_)[:, None] * along + (Qb[disc] * sa_)[:, None] * across + hgt[:, None] * axis
        nn = (Qa[disc] / sb_)[:, None] * along * t_ + (Qb[disc] / sa_)[:, None] * across * t_ + np.sqrt(np.maximum(1e-3, 1 - r2[disc]))[:, None] * axis
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        view.put(P, nn, COL[colour])


def put_solid(view, solid, xs, ys, zs, col, mirror=False):
    """A voxel solid on a native grid, by its boundary points."""
    p, n = surface_points(solid, xs, ys, zs)
    for sy in ((+1,) + ((-1,) if mirror else ())):
        q, m = p.copy(), n.copy()
        q[:, 1] *= sy
        m[:, 1] *= sy
        view.put(nat_to_band(q), m @ EYE_B, col)


def put_band(view):
    """The long v4 band's outer face: plates full height, arches V3_NECK."""
    plates, end_s = HB["v3_plan"](True)
    tmax = HB["theta_at_arc"](end_s, 0.0, 1.0)
    ts = np.linspace(-tmax, tmax, int(2 * tmax * 12))
    s = np.array([HB["arc_length"](0.0, abs(t), 200) for t in ts])
    full = np.zeros(len(ts), bool)
    for (a, b) in plates:
        full |= (s >= a - 1e-6) & (s <= b + 1e-6)
    half = np.where(full, HB["BAND_H"] / 2, HB["V3_NECK"] / 2)
    zz = np.linspace(-1, 1, int(HB["BAND_H"] / view.px * 0.8))
    pts = np.array([HB["_at"](t, HB["BAND_T"]) for t in ts])
    nrm = np.array([HB["ellipse_normal"](t) for t in ts])
    P = np.zeros((len(ts), len(zz), 3))
    P[..., 0], P[..., 1] = pts[:, :1], pts[:, 1:]
    P[..., 2] = zz[None, :] * half[:, None]
    N = np.zeros_like(P)
    N[..., 0], N[..., 1] = nrm[:, :1], nrm[:, 1:]
    view.put(P.reshape(-1, 3), N.reshape(-1, 3), COL["band"], cull=True)


def put_band_solid(view, solid, xs, ys, zs, col):
    """A voxel solid on a band-frame grid, by its boundary points."""
    g = ndi.gaussian_filter(solid.astype(np.float32), 1.0)
    gx, gy, gz = np.gradient(g)
    b = solid & ~ndi.binary_erosion(solid)
    idx = np.argwhere(b)
    n = -np.stack([gx[b], gy[b], gz[b]], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    view.put(np.stack([xs[idx[:, 0]], ys[idx[:, 1]], zs[idx[:, 2]]], 1), n, col)


def replay_voxels(fn, args, box, h):
    """A replayed fusion_master body as voxels on a band-frame grid."""
    body = replay(fn, *args)[0]
    if isinstance(body, tuple):
        body = body[0]
    (x0, x1, y0, y1, z0, z1) = box
    xs, ys, zs = np.arange(x0, x1, h) + h / 2, np.arange(y0, y1, h) + h / 2, np.arange(z0, z1, h) + h / 2
    out = np.empty((len(xs), len(ys), len(zs)), bool)
    Y, Z = np.meshgrid(ys, zs, indexing="ij")
    for i, x in enumerate(xs):
        P = np.stack([np.full(Y.size, x), Y.ravel(), Z.ravel()], 1)
        out[i] = (C.margin(body.tree, P) > 0).reshape(Y.shape)
    return out, xs, ys, zs


# ===========================================================================
# PICTURES: three-quarter views of a voxel solid
# ===========================================================================
def surface_points(solid, xs, ys, zs):
    """Centres and outward normals of a voxel solid's boundary, native frame."""
    h = xs[1] - xs[0]
    g = ndi.gaussian_filter(solid.astype(np.float32), 1.6)
    gx, gy, gz = np.gradient(g)
    b = solid & ~ndi.binary_erosion(solid)
    idx = np.argwhere(b)
    n = -np.stack([gx[b], gy[b], gz[b]], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    p = np.stack([xs[idx[:, 0]], ys[idx[:, 1]], zs[idx[:, 2]]], 1)
    return p, n


def turn(p, az, el):
    """Native points to a camera: az swings toward +y (outboard), el looks down."""
    u, v, d = p[:, 1], p[:, 0], p[:, 2]
    a, e = math.radians(az), math.radians(el)
    u2, d2 = u * math.cos(a) - d * math.sin(a), u * math.sin(a) + d * math.cos(a)
    v3, d3 = v * math.cos(e) - d2 * math.sin(e), v * math.sin(e) + d2 * math.cos(e)
    return np.stack([u2, v3, d3], 1)


def splat3(layers, px, bounds, mirror_u=True):
    """Points with normals and colours into a shaded image; nearer wins."""
    u0, u1, v0, v1 = bounds
    W, H = int((u1 - u0) / px), int((v1 - v0) / px)
    zb = np.full(H * W, -1e9)
    cb = np.zeros((H * W, 3))
    L = np.array([0.45, 0.62, 0.64])
    L /= np.linalg.norm(L)
    for (s, n, col) in layers:
        jj = ((u1 - s[:, 0]) / px).astype(int) if mirror_u else ((s[:, 0] - u0) / px).astype(int)
        ii = ((v1 - s[:, 1]) / px).astype(int)
        ok = (ii >= 0) & (ii < H) & (jj >= 0) & (jj < W)
        k = ii[ok] * W + jj[ok]
        d = s[ok, 2]
        nn = n[ok]
        lam = np.clip(nn @ L * np.array(1.0), 0, 1) if not mirror_u else np.clip(-nn[:, 0] * L[0] + nn[:, 1] * L[1] + nn[:, 2] * L[2], 0, 1)
        c = np.asarray(col, float)[None, :] * (0.30 + 0.70 * lam[:, None])
        o = np.lexsort((d, k))
        k, d, c = k[o], d[o], c[o]
        last = np.ones(len(k), bool)
        last[:-1] = k[1:] != k[:-1]
        k, d, c = k[last], d[last], c[last]
        win = d > zb[k]
        zb[k[win]] = d[win]
        cb[k[win]] = c[win]
    zb = zb.reshape(H, W)
    cb = cb.reshape(H, W, 3)
    empty = zb < -1e8
    for _ in range(2):                       # close the pinholes the point spacing leaves
        filled = ndi.maximum_filter(np.where(empty, -1e9, zb), size=3)
        hole = empty & (filled > -1e8) & (ndi.uniform_filter((~empty).astype(float), 3) > 0.55)
        for ch in range(3):
            src = np.where(empty, 0.0, cb[..., ch])
            num = ndi.uniform_filter(src, 3)
            den = ndi.uniform_filter((~empty).astype(float), 3)
            cb[..., ch] = np.where(hole, num / np.maximum(den, 1e-6), cb[..., ch])
        zb = np.where(hole, filled, zb)
        empty = zb < -1e8
    d = np.where(empty, -1e3, zb)
    near = ndi.maximum_filter(d, size=5)
    occl = np.clip((near - d - 0.5) / 5.0, 0, 0.5)
    cb = cb * (1 - occl[..., None])
    cb[empty] = GROUND
    return Image.fromarray(np.clip(cb, 0, 255).astype(np.uint8))


def arm_points(kind, side, h=0.15, clip=None):
    """Surface points of an arm plate near the hub (both faces and the rim), native."""
    g, m, ring = arm_local_mask(kind, h)
    X, V = g.X, g.Y
    if clip is not None:
        m = m & (X <= clip)
    pts, nrm = [], []
    for zl, sgnz in ((FM["ARM_T"], 1.0), (0.0, -1.0)):
        P = arm_to_native(kind, side, X[m], V[m], np.full(m.sum(), zl))
        n0 = arm_to_native(kind, side, np.zeros(1), np.zeros(1), np.ones(1))[0] - arm_to_native(kind, side, np.zeros(1), np.zeros(1), np.zeros(1))[0]
        pts.append(P)
        nrm.append(np.broadcast_to(n0 * sgnz, P.shape))
    rim = m & ~ndi.binary_erosion(m)
    gx, gy = np.gradient(ndi.gaussian_filter(m.astype(float), 1.5))
    for zl in np.arange(0.0, FM["ARM_T"] + 1e-6, h):
        P = arm_to_native(kind, side, X[rim], V[rim], np.full(rim.sum(), zl))
        a0 = arm_to_native(kind, side, np.zeros(1), np.zeros(1), np.zeros(1))[0]
        ex = arm_to_native(kind, side, np.ones(1), np.zeros(1), np.zeros(1))[0] - a0
        ev = arm_to_native(kind, side, np.zeros(1), np.ones(1), np.zeros(1))[0] - a0
        nn = -(gx[rim][:, None] * ex + gy[rim][:, None] * ev)
        nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
        pts.append(P)
        nrm.append(nn)
    return np.vstack(pts), np.vstack(nrm)


def put_crest(view):
    """The star and the two moons in their pockets, as fusion_master's crest stage seats them."""
    lay = json.load(open(os.path.join(MASTER, FM["CREST_FILE"])))
    cols = {"star": COL["yellow"], "moon_green": COL["green"], "moon_white": COL["white"]}
    for part in lay["parts"]:
        poly = np.asarray(part["stone"], float)
        g = Grid2(poly[:, 0].min() - 1, poly[:, 0].max() + 1, poly[:, 1].min() - 1, poly[:, 1].max() + 1, view.px * 0.6)
        m = g.poly(poly)
        top = FM["CREST_FACE_Z"] - part["depth"] + part["thick"]
        rr = FM["STONE_EDGE_F"] * part["thick"]
        d = g.dist_in(m)
        z = top - roll(d, rr, rr)
        gx, gy = np.gradient(z, g.h)
        P = np.stack([g.X[m], g.Y[m], z[m]], 1)
        N = np.stack([-gx[m], -gy[m], np.ones(m.sum())], 1)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        view.put(nat_to_band(P), N @ EYE_B, cols.get(part["name"], COL["white"]))


def band_surface(opt, cv, dials, step=0.12, holes=True):
    """Points and normals on a cover's outer face, band frame, the _R side."""
    k = band_consts()
    g = band_grid(cv)
    M = band_outline(opt, cv, dials, g)
    drop = band_drop(opt, cv, M, g, dials)
    if holes:
        for b in cv["bolts"]:
            r = np.hypot(g.X - b["u"], g.Y)
            drop = np.where(M & (r < k["csk_r"]), np.maximum(drop, k["csk_r"] - r), drop)
            M &= ~(r < HB["WOOD_BOLT_D"] / 2)
        kerf = band_kerf(opt, cv, M, g, dials)
        drop = np.where(kerf, np.maximum(drop, k["kerf_d"]), drop)
    du, dz = np.gradient(drop, g.h)
    sub = max(1, int(round(step / g.h)))
    sel = np.zeros_like(M)
    sel[::sub, ::sub] = True
    sel &= M
    u, z = g.X[sel], g.Y[sel]
    th = np.interp(u, cv["face_u"], cv["theta"])
    base = np.array([HB["_at"](t, k["face_w"]) for t in th])
    nrm = np.array([HB["ellipse_normal"](t) for t in th])
    tan = np.array([HB["ellipse_tangent"](t) for t in th])
    # stay on the outline's u: the face curve is sampled, so slide along the tangent to the exact u
    e = np.array(cv["e"])
    base += tan * ((u - base @ e) / (tan @ e))[:, None]
    P = np.zeros((len(u), 3))
    P[:, :2] = base - nrm * drop[sel][:, None]
    P[:, 2] = z
    N = np.zeros((len(u), 3))
    N[:, :2] = nrm + tan * du[sel][:, None] * np.sign(tan @ e)[:, None]
    N[:, 2] = dz[sel]
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    # the outline's walls, parallel to d, so the cover reads as a solid from the side
    edge = M & ~ndi.binary_erosion(M)
    eu, ez = g.X[edge], g.Y[edge]
    gx, gz = np.gradient(ndi.gaussian_filter(M.astype(float), 1.5))
    wn = -np.stack([gx[edge], gz[edge]], 1)
    wn /= np.linalg.norm(wn, axis=1, keepdims=True) + 1e-9
    d = np.array(cv["d"])
    walls_p, walls_n = [], []
    th_e = np.interp(eu, cv["face_u"], cv["theta"])
    bf = np.array([HB["_at"](t, k["face_w"]) for t in th_e]) - np.array([HB["ellipse_normal"](t) for t in th_e]) * drop[edge][:, None]
    inner = np.array([HB["_at"](t, k["flange_w"] if True else k["band_w"]) for t in th_e])
    depth_face, depth_in = bf @ d, inner @ d
    for f in np.linspace(0.0, 1.0, 12):
        q = bf + d[None, :] * ((depth_in - depth_face) * f)[:, None]
        q += e[None, :] * (eu - q @ e)[:, None]
        pp = np.zeros((len(eu), 3))
        pp[:, :2], pp[:, 2] = q, ez
        nn = np.zeros((len(eu), 3))
        nn[:, :2] = e[None, :] * wn[:, :1]
        nn[:, 2] = wn[:, 1]
        walls_p.append(pp)
        walls_n.append(nn)
    return np.vstack([P] + walls_p), np.vstack([N] + walls_n)


def band_kerf(opt, cv, M, g, dials):
    """Where the hood kerf runs: today along the whole cover; on a new outline it
    stops where its lip, or the wood beside its end, would fall under what the
    straight bottom edge leaves (WOOD_KERF_LIP)."""
    k = band_consts()
    z0, z1 = k["kerf"]
    band = (g.Y >= z0) & (g.Y <= z1)
    if opt == "now":
        return band & M
    Mu = band_outline(opt, cv, dials, g, capped=False)
    d_nb = g.dist_in(Mu | (g.Y < k["bot"] + 0.001) & (g.Y > k["bot"] - 5))
    ok_u = np.all(np.where(band, d_nb >= dials["band_roll_top"] + 0.5, True), axis=1)
    return band & M & ok_u[:, None]


def mirror_x(P, N):
    P, N = P.copy(), N.copy()
    P[:, 0] *= -1
    N[:, 0] *= -1
    return P, N


_SCENE = {}


def scene_base(u0, u1, z0, z1, px, az):
    """Everything but the caps: eye, crest stones, arms, saddle, back plate, band."""
    key = (u0, u1, z0, z1, px, az)
    if key in _SCENE:
        return _SCENE[key].copy()
    v = View(u0, u1, z0, z1, px, az)
    put_band(v)
    if "saddle" not in _SCENE:
        _SCENE["saddle"] = replay_voxels(FM["saddle_body"], (), (-50, 50, 70, 125, -13, 13), 0.25)
        _SCENE["plate"] = replay_voxels(FM["backplate_bodies"], (), (-50, 50, 104, 113, -14, 14), 0.2)
    put_band_solid(v, *_SCENE["saddle"], COL["pla"])
    put_band_solid(v, *_SCENE["plate"], COL["pla"])
    put_mesh(v, MESH_BACK, COL["pc"])
    put_mesh(v, MESH_FRONT, COL["front"])
    eyes = json.load(open(os.path.join(MASTER, "ref", "eye_v63_bodies.mesh.json")))
    for key2, c in (("Eyeball (glue in) :: Eye shell", "white"), ("Eyeball (glue in) :: Iris paint guide", "iris"),
                    ("Eyeball (glue in) :: Pupil paint guide", "pupil")):
        vv = np.asarray(eyes[key2]["xyz"], float).reshape(-1, 3)
        ff = np.asarray(eyes[key2]["idx"], int).reshape(-1, 3)
        put_mesh(v, (vv, ff), COL[c])
    put_crest(v)
    put_arms(v, min(0.15, px * 0.7))
    _SCENE[key] = v.copy()
    return v


def put_caps(v, hub_opt, band_opt, dials, hub_cache=None):
    hub_cache = {} if hub_cache is None else hub_cache
    if hub_opt not in hub_cache:
        hub_cache[hub_opt] = hub_body(hub_opt, dials, 0.1, engrave=True)[:4]
    put_solid(v, *hub_cache[hub_opt], OAK, mirror=True)
    for cv in band_covers():
        if cv["band"] != "long" or cv["name"] == "keystone":
            continue
        P, N = band_surface(band_opt, cv, dials, step=min(0.15, v.px * 0.7))
        v.put(P, N, OAK)
        v.put(*mirror_x(P, N), OAK)


# ===========================================================================
# BAND COVER CHECKS
# ===========================================================================
def notch_floor_w(cv, b, th):
    """Radial offset, along the normal at theta th, of a notch's flat floor (the boss's plane)."""
    P0 = np.array(HB["ellipse_point"](b["theta"]))
    n0 = np.array(HB["ellipse_normal"](b["theta"]))
    P = np.array([HB["ellipse_point"](t) for t in th])
    n = np.array([HB["ellipse_normal"](t) for t in th])
    return (b["floor_w"] - (P - P0) @ n0) / (n @ n0)


def crossing_angles(loop, levels):
    """Least angle (deg) between the outline and each horizontal line z = level it crosses."""
    out = {}
    p, q = loop, np.roll(loop, -1, axis=0)
    for name, z in levels.items():
        hit = ((p[:, 1] - z) * (q[:, 1] - z)) < 0
        if not hit.any():
            out[name] = None
            continue
        dv = q[hit] - p[hit]
        ang = np.degrees(np.arctan2(np.abs(dv[:, 1]), np.abs(dv[:, 0])))
        out[name] = float(ang.min())
    return out


def band_checks(opt, cv, dials):
    k = band_consts()
    g = band_grid(cv)
    M = band_outline(opt, cv, dials, g)
    drop = band_drop(opt, cv, M, g, dials)
    out = {}
    U, Z = g.X, g.Y
    a, reach = g.tips_thinner_than(M, dials["hub_tip_r"])
    out["tips_under_2.5_area_mm2"], out["tips_under_2.5_reach_mm"] = a, reach
    out["inside_corners_under_R1.6_mm2"] = g.corners_tighter_than(M, dials["hub_inner_r"]) if opt != "now" else 0.0
    out["area_mm2"] = float(M.sum()) * g.h ** 2
    ui, zi = np.where(M)
    out["extent_u"] = [float(g.xs[ui.min()]), float(g.xs[ui.max()])]
    out["extent_z"] = [float(g.ys[zi.min()]), float(g.ys[zi.max()])]
    out["past_plate_end_at_band_face"] = [float(cv["u_band"][0] - out["extent_u"][0]), float(out["extent_u"][1] - cv["u_band"][1])]
    d_in = g.dist_in(M)
    walls, drops = [], []
    for b in cv["bolts"]:
        rr = np.hypot(U - b["u"], Z)
        rim = np.abs(rr - k["csk_r"]) < g.h * 0.75
        walls.append(float(d_in[rim & M].min()))
        drops.append(float(drop[(rr <= k["csk_r"]) & M].max()))
    out["countersink_wall_in_plan"] = walls
    out["countersink_face_drop_max"] = max(drops)
    plate = (U >= cv["u_band"][0]) & (U <= cv["u_band"][1]) & (np.abs(Z) <= HB["BAND_H"] / 2)
    out["plate_face_left_bare_mm2"] = float((plate & ~M).sum()) * g.h ** 2
    fl = (Z >= k["ceiling"]) & (Z <= k["top"])
    cover_u = np.all(np.where(fl, M, True), axis=1)
    over = (g.xs >= cv["u_band"][0]) & (g.xs <= cv["u_band"][1])
    out["top_flange_over_plate"] = [float(cover_u[over].sum() * g.h), float(over.sum() * g.h)]
    # wood over each notch, and behind the groove and the kerf where they cross it
    th_u = np.interp(g.xs, cv["face_u"], cv["theta"])
    kerf = band_kerf(opt, cv, M, g, dials)
    gz0, gz1 = k["groove"]
    roof, behind_groove, under_kerf = [], [], []
    for b, (x0, x1, fw) in zip(cv["bolts"], cv["notches"]):
        sel = (g.xs >= x0) & (g.xs <= x1)
        wf = notch_floor_w(cv, b, th_u[sel])[:, None]
        face = k["face_w"] - drop[sel]
        inside = M[sel]
        zz = Z[sel]
        body = inside & (zz >= k["bot"] + dials["band_roll_bot"]) & (zz <= k["ceiling"])
        if body.any():
            roof.append(float((face - wf)[body].min()))
        grv = inside & (zz >= gz0) & (zz <= gz1)
        if grv.any():
            behind_groove.append(float((face - wf - k["groove_d"])[grv].min()))
        kf = kerf[sel]
        if kf.any():
            under_kerf.append(float((face - k["kerf_d"] - wf)[kf].min()))
        out.setdefault("notch_open_past_outline_mm", []).append(
            float(((~inside) & (zz >= k["bot"]) & (zz <= k["ceiling"])).any(1).sum() * g.h))
    out["roof_over_notch_least"] = min(roof)
    out["wood_behind_groove_over_notch_least"] = min(behind_groove)
    out["wood_under_kerf_over_notch_least"] = min(under_kerf) if under_kerf else None
    grv = M & (Z >= gz0) & (Z <= gz1)
    out["wood_behind_groove_least"] = float((k["face_w"] - drop - (k["band_w"] + k["groove_d"]))[grv].min())
    kuu = np.where(kerf.any(1))[0]
    out["kerf_u"] = [float(g.xs[kuu.min()]), float(g.xs[kuu.max()])] if len(kuu) else None
    out["kerf_length"] = float(len(kuu) * g.h)
    out["kerf_open_ends"] = [bool(kerf[kuu.min()].any() and not M[max(kuu.min() - 3, 0)].any()),
                             bool(kerf[kuu.max()].any() and not M[min(kuu.max() + 3, M.shape[0] - 1)].any())] if len(kuu) else None
    loop = g.outline(M)[0]
    out["crossing_angle_least"] = crossing_angles(loop, {"channel_ceiling": k["ceiling"], "groove_floor": gz0,
                                                         "kerf_top": k["kerf"][1], "kerf_bottom": k["kerf"][0]})
    out["crest_top_z"] = out["extent_z"][1]
    out["height_over_band_top"] = out["extent_z"][1] - HB["BAND_H"] / 2
    if cv["saddle_end"][0]:
        # the crown's saddle: its lobes end in the plane x = SADDLE_XL and stand LOBE_GAP off the band
        w = k["band_w"] + FM["LOBE_GAP"]
        th = cv["theta"]
        cu = np.array([HB["_at"](t, w) for t in th])
        ucurve = cu @ np.array(cv["e"])
        lo_u = out["extent_u"][0] if opt != "now" else cv["u_face"][0]
        if opt == "now":
            lo_u = float(np.array(HB["_at"](cv["t0"], w)) @ np.array(cv["e"]))
        x_at = np.interp(lo_u, ucurve, cu[:, 0])
        out["clear_to_saddle_lobe_end"] = float(x_at - FM["SADDLE_XL"])
    return out, M, drop, g


def crown_clearances(band_opt, hub_opt, dials):
    """plate1 (long and short) against what is round it in the crown: the arms,
    the hub cover and the saddle. Point sets about 0.15 apart."""
    from scipy.spatial import cKDTree
    hub = hub_body(hub_opt, dials, HV)
    hp, _ = surface_points(*hub[:4])
    hubs = np.vstack([nat_to_band(hp), nat_to_band(hp * np.array([1, -1, 1]))])
    arms = []
    for (name, kind, side, _c) in FM["ARMS"]:
        arms.append(nat_to_band(arm_points(kind, side, 0.15)[0]))
    arms = np.vstack(arms)
    if "saddle_band" not in _SCENE:
        sv, xs, ys, zs = replay_voxels(FM["saddle_body"], (), (-50, 50, 70, 125, -13, 13), 0.25)
        idx = np.argwhere(sv & ~ndi.binary_erosion(sv))
        _SCENE["saddle_band"] = np.stack([xs[idx[:, 0]], ys[idx[:, 1]], zs[idx[:, 2]]], 1)
    out = {}
    for cv in band_covers():
        if not cv["name"].startswith("plate1"):
            continue
        P, _ = band_surface(band_opt, cv, dials, step=0.15, holes=False)
        row = {}
        for key, pts in (("arms", arms), ("hub_covers", hubs), ("saddle", _SCENE["saddle_band"])):
            row["clear_to_" + key] = float(cKDTree(pts).query(P)[0].min())
        out[cv["name"]] = row
    return out


# ===========================================================================
# THE SHEET
# ===========================================================================
def font(sz):
    for p in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/SFNS.ttf", "/Library/Fonts/Arial.ttf"):
        try:
            return ImageFont.truetype(p, sz)
        except Exception:
            pass
    return ImageFont.load_default()


def side_by_side(ims, gap=12, bg=PAPER, valign="center"):
    W = sum(i.width for i in ims) + gap * (len(ims) - 1)
    H = max(i.height for i in ims)
    out = Image.new("RGB", (W, H), bg)
    x = 0
    for i in ims:
        out.paste(i, (x, (H - i.height) // 2 if valign == "center" else 0))
        x += i.width + gap
    return out


def stacked(ims, gap=10, bg=PAPER):
    W = max(i.width for i in ims)
    H = sum(i.height for i in ims) + gap * (len(ims) - 1)
    out = Image.new("RGB", (W, H), bg)
    y = 0
    for i in ims:
        out.paste(i, (0, y))
        y += i.height + gap
    return out


def trim(im, pad=8):
    """Crop a picture to what is not background, plus pad."""
    a = np.asarray(im).astype(int)
    m = np.abs(a - np.array(GROUND)).sum(2) > 6
    if not m.any():
        return im
    r, c = np.where(m)
    return im.crop((max(0, c.min() - pad), max(0, r.min() - pad), min(im.width, c.max() + pad), min(im.height, r.max() + pad)))


def caption(im, text, size=15, col=(150, 156, 170)):
    f = font(size)
    out = Image.new("RGB", (im.width, im.height + size + 8), PAPER)
    out.paste(im, (0, 0))
    ImageDraw.Draw(out).text((2, im.height + 3), text, font=f, fill=col)
    return out


def hub_tile(opt, dials, hub_cache):
    v = scene_base(-70.0, 70.0, -32.0, 24.0, 0.11, 0.0)
    put_solid(v, *hub_cache[opt], OAK, mirror=True)
    for cv in band_covers():
        if cv["band"] == "long" and cv["name"] == "plate1":
            P, N = band_surface("now" if opt == "now" else dials["pick_band"], cv, dials, step=0.1)
            v.put(P, N, OAK)
            v.put(*mirror_x(P, N), OAK)
    front = trim(v.image(scale=0.64), 2)
    p, n = surface_points(*hub_cache[opt])
    sa = arm_points("straight", +1, 0.08, clip=36.0)
    da = arm_points("diagonal", +1, 0.08, clip=30.0)
    views = []
    for (az, el, w) in ((48, 16, "three-quarter, from outboard"), (92, 6, "from the side")):
        layers = [(turn(p, az, el), turn(n, az, el), OAK),
                  (turn(sa[0], az, el), turn(sa[1], az, el), COL["alu"]),
                  (turn(da[0], az, el), turn(da[1], az, el), COL["alu"])]
        q = layers[0][0]
        b = (q[:, 0].min() - 3, q[:, 0].max() + 3, q[:, 1].min() - 3, q[:, 1].max() + 3)
        im = splat3(layers, 0.11, b)
        s = front.height / im.height
        views.append(im.resize((int(im.width * s * 0.92), int(im.height * s * 0.92)), Image.LANCZOS))
    return side_by_side([front] + views)


def band_elevation(opt, cv, dials, pxmm=8.0):
    """A cover's outer face seen from outside the head, along its milling axis;
    the forehead end on the right."""
    k = band_consts()
    g = band_grid(cv)
    M = band_outline(opt, cv, dials, g)
    drop = band_drop(opt, cv, M, g, dials)
    for b in cv["bolts"]:
        r = np.hypot(g.X - b["u"], g.Y)
        drop = np.where(M & (r < k["csk_r"]), np.maximum(drop, k["csk_r"] - r), drop)
    hole = np.zeros_like(M)
    for b in cv["bolts"]:
        hole |= np.hypot(g.X - b["u"], g.Y) < HB["WOOD_BOLT_D"] / 2
    kerf = band_kerf(opt, cv, M, g, dials)
    drop = np.where(kerf, np.maximum(drop, k["kerf_d"]), drop)
    face = np.interp(g.X, cv["face_u"], cv["face_d"]) - drop
    face = np.where(M, face, face.min() - 3)
    h = ndi.gaussian_filter(face, 0.8)
    gu, gz = np.gradient(h, g.h)
    nu, nz = gu, -gz
    L = np.array([0.55, 0.60, 0.58])
    L /= np.linalg.norm(L)
    nn = np.sqrt(nu ** 2 + nz ** 2 + 1)
    lam = np.clip((nu * L[0] + nz * L[1] + L[2]) / nn, 0, 1)
    col = np.array(OAK, float)[None, None, :] * (0.30 + 0.70 * lam[..., None])
    mat = M & ~hole
    img = np.where(mat[..., None], np.clip(col, 0, 255), np.array(GROUND, float)[None, None, :])
    # the band plate's own outline and the notches, faint, for scale
    im = Image.fromarray(img.astype(np.uint8).transpose(1, 0, 2)[::-1, ::-1])
    s = pxmm * g.h
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    dr = ImageDraw.Draw(im)
    W, H = im.size
    def pix(u, z):
        return ((g.xs[-1] - u) * pxmm, (g.ys[-1] - z) * pxmm)
    for u in cv["u_band"]:
        x, _ = pix(u, 0)
        dr.line([(x, pix(0, HB["BAND_H"] / 2)[1]), (x, pix(0, -HB["BAND_H"] / 2)[1])], fill=(90, 96, 110), width=1)
    return im


def band_tile(opt, dials, hub_opt, hub_cache):
    v = scene_base(-25.0, 118.0, -24.0, 32.0, 0.13, 58.0)
    put_caps(v, hub_opt, opt, dials, hub_cache)
    crown = trim(v.image(scale=0.72), 4)
    covers = {cv["name"]: cv for cv in band_covers()}
    els = [caption(trim(band_elevation(opt, covers[nm], dials, pxmm=7.0), 6), nm + (", seen face on" if nm == "plate1" else ""))
           for nm in ("plate1", "plate2")]
    return side_by_side([crown, stacked(els)])


def label_tile(im, letter, name, note, pick):
    f1, f2 = font(26), font(16)
    head = Image.new("RGB", (im.width, 40), PAPER)
    d = ImageDraw.Draw(head)
    d.text((2, 6), "%s   %s" % (letter, name), font=f1, fill=(235, 220, 170) if pick else (230, 230, 235))
    if pick:
        d.text((d.textlength("%s   %s" % (letter, name), font=f1) + 24, 12), "RECOMMENDED", font=f2, fill=(120, 200, 140))
    foot = Image.new("RGB", (im.width, 26), PAPER)
    ImageDraw.Draw(foot).text((2, 4), note, font=f2, fill=(150, 156, 170))
    return stacked([head, im, foot], gap=2)


def sheet(rows, title, subtitle):
    pad, maxw = 28, 3000
    f0, f1, f3 = font(34), font(26), font(18)
    blocks = []
    for (heading, tiles) in rows:
        lines, cur = [], []
        for t in tiles:
            if cur and sum(i.width for i in cur) + pad * (len(cur)) + t.width > maxw - 2 * pad:
                lines.append(cur)
                cur = []
            cur.append(t)
        lines.append(cur)
        blocks.append((heading, [side_by_side(l, gap=pad, valign="top") for l in lines]))
    H = pad + 50 + 30 + sum(46 + sum(l.height + pad for l in ls) for _h, ls in blocks) + pad
    img = Image.new("RGB", (maxw, H), PAPER)
    d = ImageDraw.Draw(img)
    d.text((pad, pad), title, font=f0, fill=(235, 220, 170))
    d.text((pad, pad + 46), subtitle, font=f3, fill=(150, 156, 170))
    y = pad + 90
    for heading, ls in blocks:
        d.text((pad, y), heading, font=f1, fill=(235, 220, 170))
        y += 46
        for l in ls:
            img.paste(l, (pad, y))
            y += l.height + pad
    return img


# ===========================================================================
# OUTPUT
# ===========================================================================
def r3(x):
    if isinstance(x, dict):
        return {k: r3(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [r3(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), 3)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    if isinstance(x, np.ndarray):
        return r3(x.tolist())
    return x


def hub_geometry(opt, dials):
    d = hub_2d(opt, dials)
    n = hub_numbers()
    loop = d["g"].outline(d["R"], tol=0.02)[0]
    dd = np.linspace(0, dials["hub_roll_w"], 9)
    return {
        "frame": "the eye's native frame, as hub_cover_body() builds it through Eye().pt(): x up the module, "
                 "y across (+y the wearer's right), z out of the face; mm. This is hub_cover_R; hub_cover_L is y -> -y.",
        "outline": loop.tolist(),
        "outline_note": "closed polyline, counter-clockwise seen from the front (+z), first point not repeated, "
                        "traced on a 0.05 mm grid and simplified to 0.02. It includes the eye-side edge.",
        "eye_side_edge": {"nose_r": FM["EYE_DISC_R"] + FM["HUB_EYE_GAP"], "flank_y": FM["EYE_SIDE_TOP"] + FM["HUB_EYE_GAP"],
                          "lean_from_x": dials["hub_jog"][0], "lean_to_x": dials["hub_jog"][1],
                          "above_x_3.7": "the housing's own half width (eye_v63_bodies.mesh.json, Back cover) + %.1f" % dials["hub_eye_gap"]},
        "face": {"kind": "one surface: a flat field at today's face, rolled over at every edge",
                 "z_flat": n["zf"], "outer_roll_width": dials["hub_roll_w"], "outer_roll_drop": dials["hub_roll_h"],
                 "outer_roll_section": [[float(a), float(roll(np.array([a]), dials["hub_roll_w"], dials["hub_roll_h"])[0])] for a in dd],
                 "outer_roll_formula": "z = z_flat - H (1 - sqrt(1 - (1 - d/W)^2)) for d < W; d = distance in from the outline (eye-side edge excluded), W = outer_roll_width, H = outer_roll_drop",
                 "eye_side_round": dials["hub_eye_round"],
                 "eye_side_formula": "the same with W = H = eye_side_round, d measured from the eye-side edge"},
        "body_box": {"xn_lo": d["ext"]["xn_lo"], "xn_hi": d["ext"]["xn_hi"], "y_in": d["ext"]["y_in0"], "y_out": d["ext"]["y_out"],
                     "zn_back": n["zn_back"], "zf": n["zf"],
                     "note": "the box hub_cover_body() starts from; zn_back stays today's (it no longer follows HUB_XOUT)"},
        "hood_back": {"rule": "above x %.1f the back is at z %.2f, or at z = %.2f - y_end(x) where the outline's outer end y_end comes in "
                              "(but stays outboard of the pocket's ridge at y %.2f + HUB_MIN_WALL), so the hood keeps HUB_MIN_WALL (2.5, across) "
                              "outside the diagonal tab's pocket" % (n["xn_split"], n["zn_back"], hood_wall_y(), hood_apex_y()),
                      "z_at_x": [[float(x), float(np.interp(x, hub_2d(opt, dials)["g"].xs, hub_2d(opt, dials)["hood_back"]))]
                                 for x in np.arange(math.ceil(n["xn_split"]), hub_2d(opt, dials)["ext"]["xn_hi"], 1.0)]},
        "outboard_of_the_ear": {"where": "y > SADDLE_XL + 0.5 = %.1f" % (n["seat_y"] + 0.5),
                                "back": "the hood's depth, z %.2f, from top to bottom" % n["zn_back"],
                                "straight_arm_slot": "cut from the back up to z %.2f (the arm's front face + %.1f) over the arm's outline "
                                                     "seen from the front, grown by %.1f; wood left under it narrower than %.1f goes too" % (
                                                         n["zm"] + dials["hub_arm_clear"], dials["hub_arm_clear"], dials["hub_arm_clear"], dials["hub_jaw_min"]),
                                "slot_outline": hub_2d(opt, dials)["g"].outline(hub_2d(opt, dials)["shallow"], tol=0.02)[0].tolist() if hub_2d(opt, dials)["shallow"].any() else [],
                                "relief": "today's straight arm relief, x %.1f to %.1f from y 44 outward, now from the back face up to z %.2f" % (
                                    n["xn_split"] - 1, n["relief_x"], n["zm"] + 0.6)},
    }


def band_geometry(opt, cv, dials):
    g = band_grid(cv)
    Mu = band_outline(opt, cv, dials, g, capped=False)
    loop = g.outline(Mu, tol=0.02)[0]
    kerf = band_kerf(opt, cv, band_outline(opt, cv, dials, g), g, dials)
    ku = np.where(kerf.any(1))[0]
    ends = []
    for side in (0, 1):
        if cv["arch_end"][side]:
            ends.append("arch end: the outline reaches %.1f past the band plate's end, measured at the band face; corners R%.1f (top) and R%.1f (bottom)" % (
                dials["band_overhang"], dials["band_end_r"][0], dials["band_end_r"][1]))
        else:
            ends.append("elastic-anchor end: the cover keeps today's radial end face, moved %.1f along the skin arc away from the anchor; "
                        "the outline runs 2 mm past it and does not cut there" % ANCHOR_GAP)
    feat = []
    if opt == "E":
        feat = [{"u": b["u"], "z_base": band_consts()["top"], "height": dials["E_crest_h"], "base_half_width": dials["E_crest_half"],
                 "tip_r": dials["E_crest_tip_r"], "valley_r": dials["E_valley_r"]} for b in cv["bolts"]]
    return {
        "frame": "headband.py's band frame (x across, y forward, z up, z 0 on the band centreline), mm. u = x e0 + y e1 along "
                 "the cover's chord, the same number build_wood_cover() calls xof(); z is band z. The outline is a wall cut "
                 "parallel to d, the milling axis (cover_axes()). The _R cover; _L is mirrored about the YZ plane, as main() does.",
        "e": list(cv["e"]), "d": list(cv["d"]), "theta": [cv["t0"], cv["t1"]], "arm_theta": [b["theta"] for b in cv["bolts"]],
        "u_plate_ends_at_band_face": list(cv["u_band"]), "u_today_ends_at_face": list(cv["u_face"]),
        "bolt_u": [b["u"] for b in cv["bolts"]],
        "outline": loop.tolist(),
        "outline_note": "closed polyline in (u, z), counter-clockwise seen from outside the head along -d, first point not repeated",
        "ends": {"lo": ends[0], "hi": ends[1]},
        "crests": feat,
        "face": {"kind": "today's swept face (BAND_T + WOOD_T off the skin line), rolled over at the outline",
                 "top_crest_and_end_round": dials["band_roll_top"], "bottom_round": dials["band_roll_bot"],
                 "formula": "the face falls back H (1 - sqrt(1 - (1 - d/H)^2)) for d < H, d the distance in from the outline; H = 3.0 from the top, the crests and the ends, 1.5 from the straight bottom edge (today's WOOD_R)"},
        "kerf_u": [float(g.xs[ku.min()]), float(g.xs[ku.max()])] if len(ku) else None,
        "kerf_note": "same height and depth as today; it now stops where it would come within band_roll_top + 0.5 of the outline, "
                     "so it ends in the 1.0 cutter's own round instead of running out through the end (open at an anchor end, as today)",
        "rebate_note": "the 0.6 x 4.0 fabric tuck rebate follows each arch end's outline: everything inside the channel within "
                       "WOOD_TUCK_L of the end outline, measured along u, plus the whole channel under the overhang",
    }


def main():
    if "--sheet" in sys.argv:
        return make_sheet(json.load(open(OUT_JSON))["all_options_checks"], DIALS, time.time())
    t_start = time.time()
    D = DIALS
    print(BAND_NOTE)
    report = dict(written=time.strftime("%Y-%m-%d %H:%M"), by="hardware/cad/master/tools/cap_shapes.py", dials=D,
                  picks=dict(hub=D["pick_hub"], hub_name=HUB_OPTIONS[D["pick_hub"]],
                             band=D["pick_band"], band_name=BAND_OPTIONS[D["pick_band"]]),
                  options=dict(hub={k: v for k, v in HUB_OPTIONS.items()}, band={k: v for k, v in BAND_OPTIONS.items()}))
    hub_ck = {}
    for opt in ["now"] + list(HUB_OPTIONS):
        d = hub_2d(opt, D)
        c = hub_checks_2d(opt, d["R"], d["eye"], d["face"], d["g"], D)
        c.update(hub_checks_3d(opt, D))
        hub_ck[opt] = c
        print("hub %-4s %5.0f s  %s" % (opt, time.time() - t_start, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in c.items()}))
    band_ck = {}
    for opt in ["now"] + list(BAND_OPTIONS):
        band_ck[opt] = {cv["name"]: band_checks(opt, cv, D)[0] for cv in band_covers()}
        print("band %-4s %5.0f s" % (opt, time.time() - t_start))
    crown = {"today": crown_clearances("now", "now", D), "picks": crown_clearances(D["pick_band"], D["pick_hub"], D)}
    report["hub_cover"] = dict(hub_geometry(D["pick_hub"], D), checks=dict(today=hub_ck["now"], pick=hub_ck[D["pick_hub"]]))
    report["band_covers"] = {cv["name"]: dict(band_geometry(D["pick_band"], cv, D),
                                              checks=dict(today=band_ck["now"][cv["name"]], pick=band_ck[D["pick_band"]][cv["name"]]))
                             for cv in band_covers()}
    report["crown_clearances_plate1"] = crown
    report["all_options_checks"] = dict(hub=hub_ck, band=band_ck)
    with open(OUT_JSON, "w") as fh:
        json.dump(r3(report), fh, indent=1)
    print("wrote", OUT_JSON, "%.0f s" % (time.time() - t_start))
    make_sheet(dict(hub=hub_ck, band=band_ck), D, t_start)


def make_sheet(checks, D, t_start):
    hub_ck, band_ck = checks["hub"], checks["band"]
    hub_cache = {opt: hub_body(opt, D, 0.1, engrave=True)[:4] for opt in ["now"] + list(HUB_OPTIONS)}
    rows = []
    tiles = []
    for opt in ["now"] + list(HUB_OPTIONS):
        c = hub_ck[opt]
        note = ("today's cover: one plane, chamfer, the hood stands proud of the lower half" if opt == "now" else
                "%.0f mm2 of face, %.1f cm3, side-view step %.1f, design A %s" % (
                    c["area_mm2"], c["volume_mm3"] / 1000, c["side_view_back_edge_biggest_step"],
                    "fits as it is" if c["design_A_fits_where_it_is"] else "needs re-fitting"))
        if opt == "now":
            note = "today: %.0f mm2 of face, %.1f cm3, side-view step %.1f" % (c["area_mm2"], c["volume_mm3"] / 1000, c["side_view_back_edge_biggest_step"])
        tiles.append(label_tile(hub_tile(opt, D, hub_cache), "now" if opt == "now" else opt,
                                "as built" if opt == "now" else HUB_OPTIONS[opt], note, opt == D["pick_hub"]))
        print("tile hub", opt, "%.0f s" % (time.time() - t_start))
    rows.append(("HUB COVERS, either side of the eye: front of the crown, then the _R cover from outboard and from the side", tiles))
    tiles = []
    for opt in ["now"] + list(BAND_OPTIONS):
        c = band_ck[opt]["plate1"]
        note = "plate1: %.1f over the band's top edge, %.1f mm2 of face" % (c["height_over_band_top"], c["area_mm2"])
        tiles.append(label_tile(band_tile(opt, D, "now" if opt == "now" else D["pick_hub"], hub_cache), "now" if opt == "now" else opt,
                                "as built" if opt == "now" else BAND_OPTIONS[opt], note, opt == D["pick_band"]))
        print("tile band", opt, "%.0f s" % (time.time() - t_start))
    rows.append(("BAND COVERS, on the headband: the crown from the wearer's right (with hub cover %s), then plate1 and plate2 face on" % D["pick_hub"], tiles))
    img = sheet(rows, "Band caps: shapes to choose from (2026-11-29)",
                "Oak in tan, everything else as it is in the master. Kai: \"not just rectangles\", \"not stepped\", \"cooler shaps\". "
                "Each option keeps every bolt, clearance and pocket; numbers in caps_design.json, reasons in docs/cap-shapes.md.")
    img.save(OUT_PNG)
    print("wrote", OUT_PNG, img.size, "%.0f s" % (time.time() - t_start))


if __name__ == "__main__":
    main()
