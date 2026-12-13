"""
Engraving proposals for the pendant's two aluminium inlays: DEPTH MAPS ONLY, borderless, nothing in CAD or CAM until Kai
picks one. Why each proposal is drawn the way it is, and the rules it is checked against: README.md in this folder,
"Engraving proposals".

    ~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/inlays/engravings.py      # run inlays.py first

Reads inlays.json (the inlay outlines). Writes, in proposals/:
  <P>_top.png, <P>_bottom.png   16-bit depth map, 0.05 mm a pixel, white = untouched, black = BLACK mm deep or more
                                (a through hole is black); the inlay's own frame seen from the front, y toward the neck
  <P>_top_mask.png, ...         255 = metal, 0 = outside the inlay or through
  <P>.json                      every feature (tool, depth, points in the inlay frame) and the checks
  proposal_<P>.png              the set: the pendant face with both inlays shaded in place, and the two depth maps
and the overview proposals.png (A, B, C, D) beside this file.

The convention is graphics/engravings/README.md's ("Depth maps: convention"): T2 is the 30 deg V, 0.3 tip, width at the
surface 0.3 + 0.536 d; T3 the 90 deg chamfer, 0.1 tip, width 0.1 + 2 d; T1 the 3.175 flat, square walls.
"""
import ast
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'proposals')
ENG = os.path.join(HERE, '..', '..', '..', '..', 'graphics', 'engravings', 'depthmaps.py')

G = 0.025                  # working grid, mm
PX = 0.05                  # depth-map pixel, mm (the house convention)
BLACK = 1.0                # black = 1.0 deep, as on the wing caps' sheets
EDGE_CLR = 1.0             # every cut's surface edge this far inside the inlay's outline
LAND = 0.35                # metal between two separate cuts at the surface (as the aluminium wing cap)
DEPTH_MIN, DEPTH_MAX = 0.2, 0.6
R_T1 = 3.175 / 2
TAN15 = math.tan(math.radians(15))
FILL_D = 0.45              # T2 filled shapes (the wing caps' stars)
LINE_D = 0.40              # T2 figure lines (design A's arms are 0.45; 0.40 here: the strokes sit closer)
CHORD_D = 0.25             # T2 fine chords
PENT_RING_GAP = 1.15       # design A has 0.95; wider here so the pentacles' dots keep LAND to the outer ring


class Tool:
    def __init__(self, name, tip, half_angle):
        self.name, self.tip, self.tan = name, tip, math.tan(math.radians(half_angle))

    def prof(self, r):                       # depth lost at distance r from the tool's axis
        return np.maximum(r - self.tip / 2, 0.0) / self.tan

    def half_width(self, d):
        return self.tip / 2 + d * self.tan


T2 = Tool('T2', 0.30, 15.0)
T3 = Tool('T3', 0.10, 45.0)


# --------------------------------------------------------------------------------------- design A's glyphs, reused
def _load_glyphs():
    """star_pts, circ, bez and glyph_full lifted from graphics/engravings/depthmaps.py as source (importing it would
    run the Fusion master), so the suit figures are design A's own."""
    src = open(ENG).read()
    tree = ast.parse(src)
    want = {'star_pts', 'circ', 'bez', 'glyph_full', 'star4'}
    code = '\n\n'.join(ast.get_source_segment(src, n) for n in tree.body
                       if isinstance(n, ast.FunctionDef) and n.name in want)
    ns = dict(math=math, PENT_RING_GAP=PENT_RING_GAP,
              PENT_DOT_R=PENT_RING_GAP - (T2.tip + 2 * LINE_D * T2.tan) - LAND)
    exec(code, ns)
    return ns


GL = _load_glyphs()


def rot(pts, a, c=(0.0, 0.0)):
    ca, sa = math.cos(a), math.sin(a)
    return [(c[0] + x * ca - y * sa, c[1] + x * sa + y * ca) for x, y in pts]


def star4(cx, cy, R, rin=0.30, a=math.pi / 2):
    return GL['star4'](cx, cy, R, rin, a)


def circle(cx, cy, r, n=96):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


# --------------------------------------------------------------------------------------- features
# ('line', tool, pts, depths, group)      a groove along pts; depths: one number or one per point (a taper)
# ('fill', tool, shape, depth, group)     a V-walled pocket; shape: a polygon or a function (X, Y) -> bool
# ('pocket', 'T1', shape, depth, group)   flat floor, square walls, every inside corner >= T1's radius
# ('through', 'T1', (cx, cy, r), group)   a hole through the sheet, T1 helix
def line(pts, d, tool=T2, g=None):
    return ('line', tool, pts, d, g)


def fill(shape, d=FILL_D, tool=T2, g=None):
    return ('fill', tool, shape, d, g)


class Inlay:
    def __init__(self, rec):
        self.name, self.w, self.h, self.r = rec['name'], rec['w'], rec['h'], rec['r']
        self.outline = rec['outline_local']
        self.nx, self.ny = int(math.ceil(self.w / G)) + 2, int(math.ceil(self.h / G)) + 2
        self.x0, self.y1 = -self.nx * G / 2, self.ny * G / 2
        xs = self.x0 + (np.arange(self.nx) + 0.5) * G
        ys = self.y1 - (np.arange(self.ny) + 0.5) * G
        self.X, self.Y = np.meshgrid(xs, ys)
        hx, hy = self.w / 2 - self.r, self.h / 2 - self.r
        q = np.hypot(np.maximum(np.abs(self.X) - hx, 0), np.maximum(np.abs(self.Y) - hy, 0))
        self.inside = q <= self.r
        self.edge = ndi.distance_transform_edt(self.inside) * G       # distance to the outline, inside
        self.clear = (self.w / 2 - EDGE_CLR, self.h / 2 - EDGE_CLR)  # the clear box (corners checked separately)

    def ij(self, x, y):
        return (self.y1 - y) / G, (x - self.x0) / G

    def poly_mask(self, pts):
        img = Image.new('L', (self.nx, self.ny), 0)
        ImageDraw.Draw(img).polygon([(self.ij(x, y)[1], self.ij(x, y)[0]) for x, y in pts], fill=255)
        return np.asarray(img) > 0

    def shape_mask(self, shape):
        return shape(self.X, self.Y) if callable(shape) else self.poly_mask(shape)

    def ray_end(self, c, ang, d_end, tool=T2):
        """Where a ray from c at ang meets the clear box, shrunk by the groove's half width there."""
        hw = tool.half_width(d_end)
        bx, by = self.clear[0] - hw, self.clear[1] - hw
        ux, uy = math.cos(ang), math.sin(ang)
        ts = []
        if abs(ux) > 1e-9:
            ts.append(((bx if ux > 0 else -bx) - c[0]) / ux)
        if abs(uy) > 1e-9:
            ts.append(((by if uy > 0 else -by) - c[1]) / uy)
        t = min(t for t in ts if t > 0)
        return t


def render(inl, feats):
    """Depth (mm, >= 0) on inl's grid, the through mask, per-group surface footprints and per-feature max depth."""
    D = np.zeros(inl.X.shape, np.float32)
    thru = np.zeros(inl.X.shape, bool)
    groups, fmax = {}, []
    for k, f in enumerate(feats):
        kind, tool = f[0], f[1]
        z = np.zeros(inl.X.shape, np.float32)
        if kind == 'line':
            pts, d = f[2], f[3]
            ds = [d] * len(pts) if np.isscalar(d) else list(d)
            fmax.append((k, kind, tool.name, float(max(ds)), float(min(ds))))
            if len(pts) == 1:
                pts, ds = [pts[0], pts[0]], [ds[0], ds[0]]
            for (a, b, da, db) in zip(pts[:-1], pts[1:], ds[:-1], ds[1:]):
                m = max(da, db) / tool.tan + tool.tip / 2 + 2 * G
                i0, j0 = inl.ij(min(a[0], b[0]) - m, max(a[1], b[1]) + m)
                i1, j1 = inl.ij(max(a[0], b[0]) + m, min(a[1], b[1]) - m)
                i0, j0 = max(int(i0), 0), max(int(j0), 0)
                i1, j1 = min(int(i1) + 2, inl.ny), min(int(j1) + 2, inl.nx)
                if i1 <= i0 or j1 <= j0:
                    continue
                X, Y = inl.X[i0:i1, j0:j1], inl.Y[i0:i1, j0:j1]
                ab = np.array(b) - np.array(a)
                L2 = float(ab @ ab)
                t = np.zeros_like(X) if L2 < 1e-12 else np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1]) / L2, 0, 1)
                r = np.hypot(X - (a[0] + t * ab[0]), Y - (a[1] + t * ab[1]))
                zz = da + (db - da) * t - tool.prof(r)
                z[i0:i1, j0:j1] = np.maximum(z[i0:i1, j0:j1], zz)
        elif kind == 'fill':
            m = inl.shape_mask(f[2])
            d = f[3]
            fmax.append((k, kind, tool.name, float(d), float(d)))
            r = ndi.distance_transform_edt(~m) * G
            z = np.maximum(d - tool.prof(r), 0).astype(np.float32)
        elif kind == 'pocket':
            m = inl.shape_mask(f[2])
            fmax.append((k, kind, 'T1', float(f[3]), float(f[3])))
            z = np.where(m, f[3], 0).astype(np.float32)
        elif kind == 'through':
            cx, cy, r = f[2]
            m = np.hypot(inl.X - cx, inl.Y - cy) <= r
            fmax.append((k, kind, 'T1', 2.0, 2.0))
            thru |= m
            z = np.where(m, 2.0, 0).astype(np.float32)
        z = np.maximum(z, 0)
        g = f[-1] if f[-1] is not None else 'f%d' % k
        groups[g] = groups.get(g, np.zeros(inl.X.shape, bool)) | (z > 1e-4)
        D = np.maximum(D, z)
    D = np.where(inl.inside, D, 0)
    return D, thru & inl.inside, groups, fmax


def checks(inl, feats, D, thru, groups, fmax):
    cut = (D > 1e-4) & inl.inside
    c = {}
    c['edge_least'] = round(float(inl.edge[cut].min()) if cut.any() else 99.0, 3)
    c['edge_ok'] = c['edge_least'] >= EDGE_CLR - G
    # metal between separate cuts: the least gap between any two groups' footprints
    names = list(groups)
    least, pair = 99.0, None
    for a in range(len(names)):
        if not groups[names[a]].any():
            continue
        da = ndi.distance_transform_edt(~groups[names[a]]) * G
        for b in range(a + 1, len(names)):
            mb = groups[names[b]]
            if mb.any():
                v = float(da[mb].min()) - G
                if v < least:
                    least, pair = v, (names[a], names[b])
    c['land_least'] = round(least, 3)
    c['land_pair'] = pair
    c['land_ok'] = least >= LAND - G
    # thin metal anywhere (inside a figure too): material an R(LAND/2) disc cannot reach
    metal = inl.inside & ~cut
    dc = ndi.distance_transform_edt(~cut) * G
    core = dc >= LAND / 2
    reach = ndi.distance_transform_edt(~core) * G <= LAND / 2 + G
    thin = metal & ~reach & (inl.edge > EDGE_CLR / 2)
    lab, n = ndi.label(thin)
    sizes = ndi.sum(thin, lab, range(1, n + 1)) * G * G if n else np.array([0.0])
    c['thin_metal_mm2'] = round(float(thin.sum() * G * G), 4)
    c['thin_metal_largest_mm2'] = round(float(np.max(sizes)), 4)
    # reported, not a rule: where strokes of one figure converge (a pentagram's points) the metal between two V grooves
    # narrows to nothing, as in every V-cut line drawing (design A's arms leave 0.15 there). The rule is land_ok.
    c['thin_metal_only_wedge_tips'] = c['thin_metal_largest_mm2'] <= 0.03
    if n:
        big = int(np.argmax(sizes)) + 1
        jj, ii = np.nonzero(lab == big)
        c['thin_metal_largest_at'] = [round(float(inl.X[jj, ii].mean()), 2), round(float(inl.Y[jj, ii].mean()), 2)]
    # depths
    bad = [f for f in fmax if f[1] != 'through' and not (DEPTH_MIN - 1e-6 <= f[4] and f[3] <= DEPTH_MAX + 1e-6)]
    c['depths'] = sorted(set(round(f[3], 2) for f in fmax if f[1] != 'through') |
                         set(round(f[4], 2) for f in fmax if f[1] != 'through'))
    c['depth_ok'] = not bad
    # T1: a pocket or hole must be all reachable by the 3.175 cutter, and a hole leave no slug
    t1 = np.zeros(inl.X.shape, bool)
    holes = []
    for f in feats:
        if f[0] == 'pocket':
            t1 |= inl.shape_mask(f[2])
        if f[0] == 'through':
            t1 |= np.hypot(inl.X - f[2][0], inl.Y - f[2][1]) <= f[2][2]
            holes.append(f[2][2])
    if t1.any():
        core = ndi.distance_transform_edt(t1) * G >= R_T1
        opened = ndi.distance_transform_edt(~core) * G <= R_T1 + G
        c['t1_unreachable_mm2'] = round(float((t1 & ~opened).sum() * G * G), 4)
        c['t1_ok'] = c['t1_unreachable_mm2'] <= 0.02
    if holes:
        c['holes_d'] = [round(2 * r, 3) for r in holes]
        c['holes_ok'] = all(3.4 <= 2 * r <= 4 * R_T1 + 1e-6 for r in holes)   # helix room, and no slug
    c['cut_area_mm2'] = round(float(cut.sum() * G * G), 1)
    c['cut_volume_mm3'] = round(float(np.minimum(D, 2.0)[inl.inside].sum() * G * G), 2)
    c['all_ok'] = all(v for k, v in c.items() if k.endswith('_ok'))
    return c


# --------------------------------------------------------------------------------------- the proposals
def design_A(inl):
    """Star chart: the band covers' asterism and four-point stars on top, the hub covers' crescent and star below."""
    F = []
    if inl.name == 'top':
        ast_ = [(-14.2, -1.4, 2.0, 0.10), (-7.4, 2.0, 1.5, -0.12), (0.0, 0.6, 2.7, 0.0), (7.6, 2.4, 1.6, 0.15),
                (14.0, -1.0, 2.1, -0.08)]
        for i, (x, y, R, a) in enumerate(ast_):
            F.append(fill(star4(x, y, R, 0.30, math.pi / 2 + a), g='s%d' % i))
        for (a, b) in zip(ast_, ast_[1:]):
            u = np.array(b[:2]) - np.array(a[:2])
            L = np.linalg.norm(u)
            u /= L
            p0 = np.array(a[:2]) + u * (a[2] + 1.0)
            p1 = np.array(b[:2]) - u * (b[2] + 1.0)
            F.append(line([tuple(p0), tuple(p1)], CHORD_D))
        for (x, y, R) in [(-17.0, 3.6, 0.9), (-11.0, -3.6, 0.8), (-3.8, -3.9, 1.0), (3.6, -3.4, 0.8), (-2.6, 4.3, 0.75),
                          (11.0, -3.8, 0.9), (17.0, 3.7, 0.85), (4.4, 4.6, 0.6)]:
            F.append(fill(star4(x, y, R, 0.34), 0.35))
        for (x, y) in [(-17.3, -4.6), (-9.9, 4.5), (-6.2, -1.9), (5.9, -1.3), (10.6, 4.9), (16.8, 1.9), (13.2, 3.9),
                       (-12.4, 1.4)]:
            F.append(line([(x, y)], 0.30))
    else:
        R1, R2, off, sR, sOff = 4.6, 3.9, 1.1, 2.4, 8.2          # the hub covers' proportions (HUB_A_SHAPE)
        cx = -sOff / 2
        c2 = (cx + off, 0.0)
        F.append(fill(lambda X, Y, cx=cx: (np.hypot(X - cx, Y) <= R1) & (np.hypot(X - c2[0], Y - c2[1]) > R2), g='moon'))
        F.append(fill(star4(cx + sOff, 0.0, sR, 0.30), g='star'))
        for (x, y, R) in [(-10.6, 2.8, 1.1), (-13.4, -2.3, 0.95), (-15.9, 1.7, 0.8), (-17.3, -3.6, 0.6),
                          (9.0, -2.7, 1.1), (11.8, 2.5, 0.95), (14.6, -1.5, 0.8), (16.9, 3.4, 0.6)]:
            F.append(fill(star4(x, y, R, 0.34), 0.40 if R > 0.9 else 0.35))
        for (x, y) in [(-12.8, 4.8), (-16.0, -0.3), (15.8, 4.9), (9.3, -4.8), (1.2, 5.0), (0.6, -5.0)]:
            F.append(line([(x, y)], 0.30))
    return F


def fan(inl, c, a0, a1, n, star_R, r0, d0=0.50, d1=0.20, short=0.6):
    """Design B: n tapered T2 rays from a four-point star at c, a0..a1 (radians), long and short in turn."""
    F = [fill(star4(c[0], c[1], star_R, 0.30), 0.45, g='star')]
    for k in range(n):
        a = a0 + (a1 - a0) * k / (n - 1)
        L = inl.ray_end(c, a, d1)
        r = r0
        if k % 2:                                           # a short ray: starts further out as well
            r = r0 + 0.9
            L = r + (L - r) * short
        p0 = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
        p1 = (c[0] + L * math.cos(a), c[1] + L * math.sin(a))
        F.append(line([p0, p1], [d0, d1]))
    return F


def design_B(inl):
    """The card shines: a fan of rays from a star at the window's edge, up over the top inlay and down over the bottom."""
    if inl.name == 'top':
        c = (0.0, -inl.h / 2 + EDGE_CLR + 2.2 + T2.half_width(0.45) + 0.05)
        return fan(inl, c, math.radians(6), math.radians(174), 13, 2.2, 3.5)
    c = (0.0, inl.h / 2 - EDGE_CLR - 2.2 - T2.half_width(0.45) - 0.05)
    return fan(inl, c, math.radians(-6), math.radians(-174), 13, 2.2, 3.5)


def design_C(inl):
    """The eye over the window, and the four suits under it in design A's figures."""
    F = []
    if inl.name == 'top':
        xc, ya = 11.5, 4.7                                      # eye corners at +-xc, lids' apex at +-ya
        Rl = (xc * xc + ya * ya) / (2 * ya)
        th = math.asin(xc / Rl)
        ext = 1.0 / Rl                                          # the lids run on 1.0 past the corners and cross
        for s in (1, -1):
            cy = -s * (Rl - ya)
            pts = [(Rl * math.sin(t), cy + s * Rl * math.cos(t)) for t in np.linspace(-th - ext, th + ext, 160)]
            F.append(line(pts, LINE_D, g='lids'))
        ri, rp = 4.0, 0.75                                      # iris: a T1 ring 0.4 deep round a standing pupil
        F.append(('pocket', 'T1', lambda X, Y: (np.hypot(X, Y) <= ri) & (np.hypot(X, Y) >= rp), 0.40, 'iris'))
        for s in (-1, 1):
            F.append(fill(star4(s * 16.0, 0.0, 1.9, 0.30), g='side%d' % s))
    else:
        order = ['wands', 'swords', 'cups', 'pentacles']        # as the crown's arms read from in front (README)
        R = 4.0
        for k, suit in enumerate(order):
            cx = -13.5 + 9.0 * k
            lines_, fills_ = suit_figure(suit, R)
            for L in lines_:
                F.append(line(rot(L, math.pi / 2, (cx, 0.0)), LINE_D, g=suit))
            for P in fills_:
                F.append(fill(rot(P, math.pi / 2, (cx, 0.0)), LINE_D, g=suit))
    return F


def suit_figure(suit, R):
    """design A's figure (glyph_full), with two changes so that no metal between strokes is under LAND: the cups'
    chords stop at each point's ring, leaving a disc standing inside it, and the wands' rays start 0.86 R out (0.80 in
    design A) and run to 1.06 R."""
    lines_, fills_ = GL['glyph_full'](suit, R)
    if suit == 'cups':
        ro = max(0.5, 0.17 * R)
        out = []
        for L in lines_:
            a, b = np.array(L[0]), np.array(L[-1])
            if np.allclose(a, b):                              # a ring
                out.append(L)
                continue
            out.append([p for p in L if np.hypot(*(np.array(p) - a)) >= ro and np.hypot(*(np.array(p) - b)) >= ro])
        lines_ = out
    if suit == 'wands':
        out = []
        for L in lines_:
            if len(L) == 2:
                (x, y) = L[1]
                u = math.hypot(x, y)
                out.append([(x / u * 0.86 * R, y / u * 0.86 * R), (x / u * 1.06 * R, y / u * 1.06 * R)])
            else:
                out.append(L)
        lines_ = out
    return lines_, fills_


def design_D(inl):
    """Pierced: the High Priestess's moons on top, the full moon cut through so the oak shows; the sun below, pierced."""
    F = []
    rh = 2 * R_T1                                            # hole r 3.175: one T1 lap at r 1.5875 clears it, no slug
    if inl.name == 'top':
        F.append(('through', 'T1', (0.0, 0.0, rh), 'full'))
        rho = 3.0
        for s in (-1, 1):
            # in time order, left to right: waxing crescent, first quarter, full, last quarter, waning crescent; the lit
            # part is cut, so each moon's lit side faces the full moon; the dark limb is a fine 0.20 line
            for cx, off, a_in in ((s * 7.6, None, 0.12), (s * 14.6, 1.25, 0.55)):
                if off is None:
                    lit = (lambda X, Y, cx=cx, s=s: (np.hypot(X - cx, Y) <= rho) & ((X - cx) * -s >= 0))
                else:
                    lit = (lambda X, Y, cx=cx, s=s, off=off: (np.hypot(X - cx, Y) <= rho) &
                           (np.hypot(X - (cx + s * off), Y) > rho * 0.98))
                g = 'm%+.0f' % cx
                F.append(fill(lit, 0.45, g=g))
                limb = [(cx + rho * math.cos(t), rho * math.sin(t)) for t in
                        np.linspace(math.pi / 2 + a_in, 3 * math.pi / 2 - a_in, 60)]
                if s > 0:
                    limb = [(2 * cx - x, y) for x, y in limb]
                F.append(line(limb, 0.20, g=g))
    else:
        F.append(('through', 'T1', (0.0, 0.0, rh), 'sun'))
        n = 16
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n
            r0 = rh + 0.85
            L = inl.ray_end((0.0, 0.0), a, 0.2)
            if k % 2:
                L = r0 + (L - r0) * 0.62
            F.append(line([(r0 * math.cos(a), r0 * math.sin(a)), (L * math.cos(a), L * math.sin(a))], [0.50, 0.20]))
    return F


PROPOSALS = [
    ('A', 'star chart', design_A,
     'top: an asterism of five four-point stars on fine chords, small stars and dots (band covers); '
     'bottom: the hub covers\' crescent and star, stars trailing off both ways. All T2: stars filled 0.45, chords 0.25'),
    ('B', 'the card shines', design_B,
     'a four-point star at the window\'s edge on each inlay and thirteen tapered rays fanning away from the card, '
     'long and short in turn (the wing caps\' fan B). T2, rays 0.50 at the star to 0.20'),
    ('C', 'the eye and the four suits', design_C,
     'top: an eye, its lids crossing at the corners, the iris a flat T1 ring 0.40 deep round a standing pupil, a star '
     'each side; bottom: wands, swords, cups, pentacles in design A\'s figures, T2 0.40'),
    ('D', 'pierced moons and sun', design_D,
     'the inlay itself carries the design: top, the triple moon (crescent, quarter, FULL cut through so the oak '
     'shows, quarter, crescent); bottom, the sun cut through with sixteen tapered rays. T1 holes 6.35, T2 0.45 / 0.20'),
]


# --------------------------------------------------------------------------------------- output
def font(sz):
    for f in ('/System/Library/Fonts/Supplemental/Arial.ttf', '/System/Library/Fonts/Helvetica.ttc'):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


def down(a, k, how='mean'):
    h, w = (a.shape[0] // k) * k, (a.shape[1] // k) * k
    b = a[:h, :w].reshape(h // k, k, w // k, k)
    return b.mean(axis=(1, 3)) if how == 'mean' else b.max(axis=(1, 3))


def save_map(stem, inl, D, thru):
    k = int(round(PX / G))
    d = down(np.where(thru, BLACK, np.minimum(D, BLACK)), k)
    ins = down(inl.inside.astype(float), k) > 0.5
    th = down(thru.astype(float), k) > 0.5
    img = (65535 * (1 - np.clip(d / BLACK, 0, 1))).astype(np.uint16)
    img = np.where(ins, img, 65535).astype(np.uint16)
    Image.fromarray(img).save(os.path.join(OUT, stem + '.png'))
    Image.fromarray(((ins & ~th) * 255).astype(np.uint8)).save(os.path.join(OUT, stem + '_mask.png'))


def depth_view(inl, D, thru, S):
    """8-bit view of a depth map at S px/mm, the inlay's outline only, white around."""
    k = max(1, int(round(1 / (S * G))))
    d = down(np.where(thru, BLACK, np.minimum(D, BLACK)), k)
    ins = down(inl.inside.astype(float), k) > 0.5
    v = (255 * (1 - d / BLACK)).astype(np.uint8)
    rgb = np.stack([v, v, v], -1)
    rgb[~ins] = (236, 236, 232)
    im = Image.fromarray(rgb)
    return im.resize((int(round(inl.w * S)), int(round(inl.h * S))), Image.LANCZOS)


def shade(inl, D, thru, S, base=(198, 202, 210)):
    """Hill-shaded inlay at S px/mm, as an RGBA tile (transparent outside the inlay)."""
    k = max(1, int(round(1 / (S * G))))
    zz = -down(np.minimum(D, 0.8), k)
    gy, gx = np.gradient(zz, k * G)
    n = np.dstack([-gx, gy, np.ones_like(zz)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    L = np.array([-0.55, 0.55, 0.63])
    L /= np.linalg.norm(L)
    lam = np.clip(n @ L, 0, 1)
    lam = 0.35 + 0.75 * lam - 0.25 * np.clip(-zz / 0.6, 0, 1)
    rgb = np.clip(np.array(base)[None, None, :] * lam[..., None], 0, 255)
    th = down(thru.astype(float), k) > 0.5
    rgb[th] = (118, 84, 50)                                   # the oak floor, 2 mm down, in shadow
    ins = down(inl.inside.astype(float), k) > 0.5
    a = np.where(ins, 255, 0).astype(np.uint8)
    im = Image.fromarray(np.dstack([rgb.astype(np.uint8), a]), 'RGBA')
    return im.resize((int(round(inl.w * S)), int(round(inl.h * S))), Image.LANCZOS)


def face_view(rec, res, S=10):
    """The oak front at S px/mm with the window and both inlays shaded in place (pendant frame, y up)."""
    drawn = rec['drawn']
    W, L, Rc = drawn['case_w'], drawn['case_l'], drawn['corner_r']
    pad = 8
    im = Image.new('RGBA', (int(W * S) + 2 * pad, int(L * S) + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def px(x, y):
        return (pad + (x + W / 2) * S, pad + (L - y) * S)
    d.rounded_rectangle([px(-W / 2, L), px(W / 2, 0)], radius=Rc * S, fill=(150, 104, 58))
    e = 1.2
    d.rounded_rectangle([px(-W / 2 + e, L - e), px(W / 2 - e, e)], radius=(Rc - e) * S, fill=(196, 146, 92))
    aw, al, ayc = drawn['aperture']
    c = 6.0
    oct_ = [(-aw / 2 + c, ayc + al / 2), (aw / 2 - c, ayc + al / 2), (aw / 2, ayc + al / 2 - c), (aw / 2, ayc - al / 2 + c),
            (aw / 2 - c, ayc - al / 2), (-aw / 2 + c, ayc - al / 2), (-aw / 2, ayc - al / 2 + c), (-aw / 2, ayc + al / 2 - c)]
    d.polygon([px(*p) for p in oct_], fill=(72, 70, 66))
    inner = [(x * 0.93, ayc + (y - ayc) * 0.97) for x, y in oct_]
    d.polygon([px(*p) for p in inner], fill=(214, 212, 204))
    for p in rec['panels']:
        d.rounded_rectangle([px(p['pendant']['x0'], p['pendant']['y1']), px(p['pendant']['x1'], p['pendant']['y0'])],
                            radius=p['corner_r'] * S, fill=(70, 50, 30))
    for name, (inl, D, thru) in res.items():
        i = [q for q in rec['inlays'] if q['name'] == name][0]
        tile = shade(inl, D, thru, S)
        x0, y1 = px(i['centre'][0] - i['w'] / 2, i['centre'][1] + i['h'] / 2)
        im.alpha_composite(tile, (int(round(x0)), int(round(y1))))
    return im


def proposal_png(letter, title, desc, rec, res, path):
    face = face_view(rec, res, 10)
    S = 14
    maps = [(n, depth_view(*res[n], S)) for n in ('top', 'bottom')]
    Wd = face.width + 60 + max(m.width for _, m in maps) + 40
    Hd = max(face.height, 2 * (maps[0][1].height + 60)) + 140
    sheet = Image.new('RGB', (Wd, Hd), (250, 250, 248))
    d = ImageDraw.Draw(sheet)
    d.text((20, 14), '%s  %s' % (letter, title), fill=(0, 0, 0), font=font(30))
    wrap, line_, y = [], '', 56
    for w in desc.split():
        if len(line_) + len(w) > 120:
            wrap.append(line_)
            line_ = ''
        line_ += w + ' '
    wrap.append(line_)
    for t in wrap:
        d.text((20, y), t, fill=(70, 70, 70), font=font(15))
        y += 20
    y0 = y + 10
    sheet.paste(face, (20, y0), face)
    x = face.width + 60
    yy = y0
    for n, m in maps:
        info = res[n]
        d.text((x, yy), '%s inlay %.2f x %.2f, depth map, %d px/mm' % (n, info[0].w, info[0].h, S),
               fill=(0, 0, 0), font=font(14))
        sheet.paste(m, (x, yy + 22))
        yy += m.height + 70
    d.text((x, yy), 'white untouched, black %.1f deep or through' % BLACK, fill=(90, 90, 90), font=font(13))
    d.text((x, yy + 20), 'left: the oak front as worn, seen from in front,', fill=(90, 90, 90), font=font(13))
    d.text((x, yy + 38), '10 px/mm, shaded, both inlays in place', fill=(90, 90, 90), font=font(13))
    sheet.save(path)
    return sheet


def main():
    os.makedirs(OUT, exist_ok=True)
    rec = json.load(open(os.path.join(HERE, 'inlays.json')))
    rec['drawn'] = json.load(open(os.path.join(HERE, '..', 'step', 'pendant_front_machinable.json')))
    rec['panels'] = rec['panels_as_cut']
    tiles = []
    summary = {}
    for letter, title, fn, desc in PROPOSALS:
        res, info = {}, dict(proposal=letter, title=title, description=desc, black_means_depth_mm=BLACK, px_mm=PX,
                             frame='inlay centre, x right as seen from the front, y toward the neck', rules=dict(
                                 edge_clear=EDGE_CLR, land=LAND, depth=[DEPTH_MIN, DEPTH_MAX]), inlays={})
        for i in rec['inlays']:
            inl = Inlay(i)
            feats = fn(inl)
            D, thru, groups, fmax = render(inl, feats)
            c = checks(inl, feats, D, thru, groups, fmax)
            res[i['name']] = (inl, D, thru)
            save_map('%s_%s' % (letter, i['name']), inl, D, thru)
            info['inlays'][i['name']] = dict(
                size=[i['w'], i['h']], checks=c,
                features=[dict(kind=f[0], tool=f[1] if isinstance(f[1], str) else f[1].name,
                               depth=(f[3] if f[0] in ('line', 'fill', 'pocket') else 'through'),
                               pts=([[round(x, 3), round(y, 3)] for x, y in f[2]] if f[0] == 'line' or
                                    (f[0] == 'fill' and not callable(f[2])) else
                                    (list(f[2]) if f[0] == 'through' else 'analytic shape, see engravings.py')))
                          for f in feats])
            summary['%s_%s' % (letter, i['name'])] = c
            print(letter, i['name'], {k: v for k, v in c.items() if k not in ('depths',)})
        json.dump(info, open(os.path.join(OUT, '%s.json' % letter), 'w'), indent=1, default=float)
        tiles.append(proposal_png(letter, title, desc, rec, res, os.path.join(OUT, 'proposal_%s.png' % letter)))
    # the overview: the four sets two by two
    cw, ch = max(t.width for t in tiles), max(t.height for t in tiles)
    ov = Image.new('RGB', (2 * cw + 60, 2 * ch + 130), (250, 250, 248))
    d = ImageDraw.Draw(ov)
    d.text((20, 14), 'Pendant inlays, 2 mm aluminium in the oak front\'s two panels: engraving proposals A-D, depth maps '
           'only, nothing cut', fill=(0, 0, 0), font=font(28))
    d.text((20, 52), 'Borderless. Every cut 1.0 inside the inlay, 0.35 of metal between separate cuts, 0.2-0.6 deep '
           '(D\'s two holes go through). Tools: T2 30 deg V, T1 3.175 flat. Each set: the face as worn, and its two depth maps.',
           fill=(70, 70, 70), font=font(16))
    for k, t in enumerate(tiles):
        ov.paste(t, (20 + (k % 2) * (cw + 20), 100 + (k // 2) * (ch + 10)))
    ov.save(os.path.join(HERE, 'proposals.png'))
    json.dump(summary, open(os.path.join(OUT, 'checks.json'), 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
