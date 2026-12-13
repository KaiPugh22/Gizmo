"""
Shared pieces for the 5 mm 6061 wing parts (alu5_nc.py): the parts read from the wing STEPs, 2D loops and offsets,
the G-code operations, and the height-map simulator the checks run on the posted files. README.md beside this file.

The G-code writer, its Prim lines and arcs and the travel check are block1's and the eye back plate's
(backplate_alu_nc.G, holes_nc.write_program), as wing_mount/mount_nc.py uses them. Nothing here talks to the machine.
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
STEP = os.path.join(GIZMO, 'hardware', 'cad', 'wings', 'step')
ENGRAVING = os.path.join(GIZMO, 'hardware', 'cad', 'wings', 'engraving')
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'eye_backplate_alu'))
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'block1'))
import backplate_alu_nc as BP                      # noqa: E402  G writer, Prim, wire_prims, signed_area, rotate_to
import holes_nc as H                               # noqa: E402  write_program (the travel check), tool_block, end_block
from build123d import Face, GeomType, Kind, import_step   # noqa: E402

# ---------------------------------------------------------------- tools and feeds (README, "Feeds") -------------
R1 = 3.175 / 2                     # T1, Makera single-flute O-flute 3.175 x 12 (metal)
T1_FLUTE = 12.0
T3_TIP, T3_CONE = 0.05, (3.175 - 0.1) / 2      # T3, 90 deg chamfer: 0.1 tip, 1.54 of cone, then the plain 3.175 shank
T2_TIP, T2_TAN, T2_CONE = 0.15, math.tan(math.radians(15)), 5.4   # T2, 30 deg V-bit, 0.3 tip
STICK_OUT = 20.0
S_CUT, S_FIN = 12000, 10000
F_SLOT, F_FIN, F_DOWN = 500, 1200, 200          # the blades' and mount's aluminium numbers (cut: the blades, 2026-12-09)
F_HELIX, HELIX_PITCH = 300, 0.1
PECK = 0.5                         # helix holes: lift clear every 0.5 of depth for the chips (README, "Holes")
F_FACE, FACE_STEP, FACE_DZ = 690, 0.32, 1.9     # library: T1 aluminium adaptive, 12000 rpm
FACE_AREA, FACE_ONE_LEVEL, FACE_STEP_MAX = 1.9 * 0.32, 2.0, 0.5   # README "Facing": the preset's chip area kept
FACE_IN_CLEAR, FACE_OUT_PAST = 0.85, 0.8     # facing: plunge with the edge this clear of the face; last row's edge this far past
LEVEL, POCKET_STEP = 0.2, 1.2                   # pockets and channels: the library's aluminium slot, 0.2 a level, F500; rows 1.2 apart
STOCK = 0.15                       # left on every wall for one finishing lap
CHANNEL = 1.2                      # the outline channel's second loop: 4.4 wide, as the mount's
SKIN = 1.0                         # the channel stops this far over the bed; the freeing laps take the rest
FREE_DZ = 0.2                      # freeing laps: the slot preset's 0.2 a step; the last takes FREE_DZ of metal + THRU_UNDER
THRU_UNDER = 0.15                  # through cuts end this far into the tape
F_T3, T3_STEP = 600, 0.2           # library: T3 aluminium chamfer
F_ENG, F_ENG_IN, F_GROOVE, ENG_STEP = 500, 200, 1000, 0.2    # library: T2 aluminium engrave
CSK_EPS = 0.10                     # README "Countersinks deeper than T3's cone"
Z_TRAV, Z_NEAR, Z_RAMP0 = BP.Z_TRAV, BP.Z_NEAR, BP.Z_RAMP0     # 2.0, 1.0, 0.5
RAMP_SLOPE = 0.17                  # ramp entries: about 10 deg


# ---------------------------------------------------------------- the G writer (README, "The review (2026-12-13)") -
class G(BP.G):
    """The eye back plate's writer, with two of Kai's rules built in (review, 2026-12-13): after an M6 nothing moves
    in Z on its own, the first move is the XY rapid and it carries Z_TOOL (G0 X.. Y.. Z20); and no comment holds a ';'.
    BP.G writes a bare G0 Z20 straight after the tool block; that file is shared, so it is left as it is."""
    def __init__(self):
        super().__init__()
        self.pending_z = None

    def comment(self, s):
        assert ';' not in s, s
        super().comment(s)

    def tool(self, tn, s, title):
        assert ';' not in title and '(' not in title and ')' not in title, title
        self.lines += H.tool_block(tn, s, title)
        self.feed, self.pos, self.pending_z = None, None, BP.Z_TOOL

    def rapid(self, x=None, y=None, z=None):
        if self.pending_z is not None:
            assert x is not None and y is not None, 'after M6 the first move must be an XY rapid'
            z, self.pending_z = (self.pending_z if z is None else max(z, self.pending_z)), None
        super().rapid(x, y, z)

    def line(self, *a, **k):
        assert self.pending_z is None, 'a feed straight after M6'
        super().line(*a, **k)

    def arc(self, *a, **k):
        assert self.pending_z is None, 'a feed straight after M6'
        super().arc(*a, **k)

    def go_to(self, x, y):
        if self.pending_z is not None:
            self.rapid(x, y)                        # G0 X Y Z20: the first move after the tool change
            self.rapid(z=Z_NEAR)
            return
        super().go_to(x, y)


def check_m6_rule(lines, name):
    """After every M6, the first line that moves must be a rapid with X, Y and Z on it. Raises otherwise."""
    for i, raw in enumerate(lines):
        if re.search(r'T\d+\s*M6', re.sub(r'\(.*?\)', '', raw).upper()):
            for j in range(i + 1, len(lines)):
                s = re.sub(r'\(.*?\)', '', lines[j]).strip().upper()
                if re.search(r'[XYZ]' + r'[-+]?[\d.]', s):
                    if not (s.startswith('G0 ') and all(re.search(k + r'[-+]?[\d.]', s) for k in 'XYZ')):
                        raise AssertionError('%s line %d: after M6 (line %d) the first move is %r, not G0 X Y Z'
                                             % (name, j + 1, i + 1, lines[j]))
                    break


def check_comments(lines, name):
    """Comments: one plain (...) at the end of a line, no bracket inside, no ';' anywhere. Raises otherwise."""
    for i, s in enumerate(lines):
        bad = ';' in s or s.count('(') > 1 or s.count(')') > 1 or s.count('(') != s.count(')') or \
            ('(' in s and (not s.rstrip().endswith(')') or s.index('(') > s.index(')')))
        if bad:
            raise AssertionError('%s line %d: comment rule: %r' % (name, i + 1, s))


# ---------------------------------------------------------------- 2D loops ----------------------------------------
def no_slivers(prims, min_arc=0.05):
    """Arcs shorter than min_arc become lines: an offset outline's tiny corner arcs can round to a FULL CIRCLE on the
    controller (toolpath-strategy.md, "Offset outlines: no sliver arcs")."""
    out = []
    for p in prims:
        if p.kind == 'A' and p.length() < min_arc:
            p = BP.Prim('L', p.p0, p.p1)
        if p.length() > 1e-4:
            out.append(p)
    return out


def offset(wire, d):
    """The wire offset |d| outwards (d > 0) or inwards (d < 0), round joins, as prims."""
    a = BP.wire_prims(wire.offset_2d(abs(d), kind=Kind.ARC))
    b = BP.wire_prims(wire.offset_2d(-abs(d), kind=Kind.ARC))
    big, small = (a, b) if abs(BP.signed_area(a)) > abs(BP.signed_area(b)) else (b, a)
    return no_slivers(big if d > 0 else small)


def region(outer_wire, islands, d):
    """The tool-centre region of a pocket: outer wire in by d, minus each island wire out by d. Faces, as
    [(outer prims, [hole prims ...]), ...] (an island that meets the outer wall merges into its outline)."""
    f = Face(outer_wire.offset_2d(-d, kind=Kind.ARC))
    if abs(f.area) > abs(Face(outer_wire).area):
        f = Face(outer_wire.offset_2d(d, kind=Kind.ARC))
    for w in islands:
        g = Face(w.offset_2d(d, kind=Kind.ARC))
        if abs(g.area) < abs(Face(w).area):
            g = Face(w.offset_2d(-d, kind=Kind.ARC))
        f = f - g
    fs = f.faces() if hasattr(f, 'faces') else [f]
    return [(no_slivers(BP.wire_prims(x.outer_wire())), [no_slivers(BP.wire_prims(w)) for w in x.inner_wires()])
            for x in fs if x.area > 0.05]


def mapped(prims, f, det):
    return [p.mapped(f, det) for p in prims]


def oriented(prims, ccw, start=None):
    if (BP.signed_area(prims) > 0) != ccw:
        prims = [p.reversed() for p in reversed(prims)]
    return BP.rotate_to(prims, start) if start is not None else prims


def sample(prims, step=0.02):
    pts = []
    for p in prims:
        n = max(1, int(math.ceil(p.length() / step)))
        pts += [p.at(k / n) for k in range(n)]
    return np.array(pts)


def circle(c, r, ccw=True):
    p = (c[0] + r, c[1])
    return [BP.Prim('A', p, p, c, ccw)]


def rounded_square(c, half, r):
    """CCW, from the middle of the +x side."""
    x, y = c
    r = min(r, half)
    a = half - r
    out = []
    corners = [((x + a, y + a), (x + half, y + a), (x + a, y + half)), ((x - a, y + a), (x - a, y + half), (x - half, y + a)),
               ((x - a, y - a), (x - half, y - a), (x - a, y - half)), ((x + a, y - a), (x + a, y - half), (x + half, y - a))]
    start = (x + half, y)
    cur = start
    for cc, p0, p1 in corners:
        if math.dist(cur, p0) > 1e-9:
            out.append(BP.Prim('L', cur, p0))
        if r > 1e-9:
            out.append(BP.Prim('A', p0, p1, cc, True))
        cur = p1
    out.append(BP.Prim('L', cur, start))
    return [p for p in out if p.length() > 1e-6]


def inside(poly_rings, pts):
    """Even-odd point in polygon over several rings (outer and holes), vectorised over points and edges."""
    pts = np.asarray(pts, float)
    res = np.zeros(len(pts), bool)
    for poly in poly_rings:
        a = poly
        b = np.roll(poly, -1, axis=0)
        for k in range(0, len(pts), 4000):
            x, y = pts[k:k + 4000, 0:1], pts[k:k + 4000, 1:2]
            cond = (a[None, :, 1] > y) != (b[None, :, 1] > y)
            with np.errstate(divide='ignore', invalid='ignore'):
                xi = a[None, :, 0] + (y - a[None, :, 1]) * (b[None, :, 0] - a[None, :, 0]) / (b[None, :, 1] - a[None, :, 1])
            res[k:k + 4000] ^= (np.sum(cond & (x < xi), axis=1) % 2).astype(bool)
    return res


# ---------------------------------------------------------------- the parts, from the STEPs ----------------------
def flat_faces(s):
    out = []
    for f in s.faces():
        if f.geom_type == GeomType.PLANE:
            n = f.normal_at()
            if abs(n.Z) > 0.99:
                out.append((round(f.center().Z, 3), 1 if n.Z > 0 else -1, f))
    return out


def circ(w):
    es = w.edges()
    if len(es) == 1 and es[0].geom_type == GeomType.CIRCLE:
        c = es[0].arc_center
        return (c.X, c.Y), es[0].radius
    return None


def load(kind, side):
    """One part, as placed in its STEP (bed face at z 0; the cap top face up), with what the programs need."""
    name = {'cap': 'cap', 'leaf': 'leaf_alu', 'clamp': 'cassette_clamp'}[kind]
    fn = os.path.join(STEP, name + '.step') if side == 'R' else os.path.join(STEP, 'left', name + '_L.step')
    s = import_step(fn)
    bb = s.bounding_box()
    ff = flat_faces(s)
    p = dict(kind=kind, side=side, name='%s %s' % ('right' if side == 'R' else 'left', kind), src=os.path.relpath(fn, GIZMO),
             solid=s, bbox=(bb.min.X, bb.min.Y, bb.max.X, bb.max.Y), top=round(bb.max.Z, 3))
    assert abs(bb.min.Z) < 1e-6
    bottoms = [f for z, n, f in ff if z == 0.0 and n < 0]
    rim = max(bottoms, key=lambda f: f.area)
    p['outline'] = rim.outer_wire()
    if kind in ('leaf', 'clamp'):
        holes = [circ(w) for w in rim.inner_wires()]
        assert all(holes), fn
        cones = [f for f in s.faces() if f.geom_type == GeomType.CONE]
        p['holes'], p['bores'], p['windows'] = [], [], []
        for c, r in holes:
            if abs(r - 1.7) < 1e-3:
                ok = [f for f in cones if f.bounding_box().min.X - 1e-3 <= c[0] <= f.bounding_box().max.X + 1e-3 and
                      f.bounding_box().min.Y - 1e-3 <= c[1] <= f.bounding_box().max.Y + 1e-3]
                assert len(ok) == 1, (fn, c)
                depth = p['top'] - ok[0].bounding_box().min.Z
                p['holes'].append(dict(c=c, d=3.4, csk_r=1.7 + depth, csk_depth=depth))
            elif abs(r - 2.05) < 1e-3:
                p['bores'].append(dict(c=c, d=4.1))
            elif abs(r - 6.2) < 1e-3:
                p['windows'].append(dict(c=c, d=12.4))
            else:
                raise SystemExit('%s: unexpected hole r %.3f' % (fn, r))
        assert len(p['holes']) == (3 if kind == 'leaf' else 2), fn
    else:
        nut = [f for z, n, f in ff if abs(z - 1.9) < 1e-3 and n < 0]
        blind = [f for z, n, f in ff if abs(z - 2.99) < 0.02 and n < 0]
        light = [f for z, n, f in ff if abs(z - 2.0) < 1e-3 and n < 0]
        assert len(nut) == 2 and len(blind) == 2 and len(light) == 1, fn
        p['nuts'] = []
        for f in nut:
            b = f.outer_wire().bounding_box()
            half = b.size.X / 2
            longest = max(e.length for e in f.outer_wire().edges())
            hc, hr = circ(f.inner_wires()[0])
            zb = min(blind, key=lambda g: math.dist((g.center().X, g.center().Y), hc)).center().Z
            p['nuts'].append(dict(c=hc, half=half, corner_r=half - longest / 2, depth=1.9, hole_d=2 * hr, hole_depth=round(zb, 3)))
        lf = light[0]
        p['light'] = dict(outer=lf.outer_wire(), islands=list(lf.inner_wires()), depth=2.0)
        topf = max([f for z, n, f in ff if n > 0], key=lambda f: f.area)
        tb = topf.outer_wire().bounding_box()
        p['chamfer'] = round(((bb.max.X - bb.min.X) - tb.size.X) / 2, 2)
        assert abs(p['chamfer'] - 1.0) < 0.01, p['chamfer']
    return p


# ---------------------------------------------------------------- G-code operations -----------------------------
def helix(g, c, hole_d, z_from, z_to, pitch=HELIX_PITCH, f=F_HELIX, r_tool=R1, spring=False, peck=PECK):
    """A climb helix (G3) at the hole's size, pitch a turn, from z_from to z_to, a full turn there, back to the centre,
    straight up. peck: every peck of depth, back to the centre, up to z_from + 0.8 for the air blast, then down at F_DOWN
    to 0.1 over the last depth and on. spring: then once more down the same helix at 1.0 a turn."""
    x, y = c
    hr = (hole_d - 2 * r_tool) / 2
    full = BP.Prim('A', (x + hr, y), (x + hr, y), (x, y), True)
    g.go_to(x + hr, y)
    g.line(z=z_from, f=F_DOWN)
    z, first, since = z_from, True, 0.0
    while z > z_to + 1e-9:
        if peck and since >= peck - 1e-9 and z > z_to + 1e-9:
            g.line(x, y, f=f)
            g.line(z=z_from + 0.8, f=F_DOWN * 3)
            g.line(x + hr, y, f=f)
            g.line(z=z + 0.1, f=F_DOWN * 3)
            g.line(z=z, f=F_DOWN)
            since, first = 0.0, True
        zn = max(z_to, z - pitch)
        since += z - zn
        z = zn
        g.arc(full, z, f if first else None)
        first = False
    g.arc(full, z_to)
    if spring:
        g.line(x, y, f=f)
        g.line(z=z_from, f=F_DOWN * 3)
        g.line(x + hr, y, f=f)
        z = z_from
        while z > z_to + 1e-9:
            z = max(z_to, z - 1.0)
            g.arc(full, z, F_FIN // 2)
        g.arc(full, z_to)
    g.line(x, y)
    g.rapid(z=Z_TRAV)


def ramp_line(g, a, b, z_from, z_to, f):
    """Down from z_from to z_to by ramping back and forth along a -> b (at most RAMP_SLOPE), ending at a."""
    L = math.dist(a, b)
    if L < 0.3:
        g.line(z=z_to, f=F_DOWN)
        return
    ln = min(L, 4.0)
    e = (a[0] + (b[0] - a[0]) * ln / L, a[1] + (b[1] - a[1]) * ln / L)
    z, at_a = z_from, True
    while z > z_to + 1e-9:
        z = max(z_to, z - RAMP_SLOPE * ln)
        tgt = e if at_a else a
        g.line(tgt[0], tgt[1], z, f)
        at_a = not at_a
    if not at_a:
        g.line(a[0], a[1], z_to, f)


def levels(z_top, z_bot, dz):
    n = max(1, int(math.ceil((z_top - z_bot) / dz - 1e-9)))
    return [round(z_top - (z_top - z_bot) * (k + 1) / n, 4) for k in range(n)]


def pocket_bore(g, c, d, z_top, z_bot, title):
    """A round opening cleared as a pocket, no slug (Kai, 2026-12-11): each level a helix down at r 0.8, then climb
    circles stepping out POCKET_STEP to the size less STOCK; then one finishing lap at full depth, F1200."""
    x, y = c
    r_fin = d / 2 - R1
    r_rough = r_fin - STOCK
    r0 = min(0.8, r_rough)
    rs = [r for r in np.arange(r0, r_rough, POCKET_STEP)[1:] if r < r_rough - 0.3] + [r_rough]
    g.comment(title)
    g.go_to(x + r0, y)
    g.line(z=z_top + Z_RAMP0, f=F_DOWN)               # 0.5 over the face: a zero 0.5 low still plunges nothing
    z = z_top + Z_RAMP0
    for zl in levels(z_top, z_bot, LEVEL):
        g.line(x + r0, y, f=F_SLOT)
        full = BP.Prim('A', (x + r0, y), (x + r0, y), (x, y), True)
        first = True
        while z > zl + 1e-9:
            z = max(zl, z - HELIX_PITCH * 2)
            g.arc(full, z, F_HELIX if first else None)
            first = False
        g.arc(full, zl, F_SLOT)
        for r in rs:
            g.line(x + r, y, f=F_SLOT)
            g.arc(BP.Prim('A', (x + r, y), (x + r, y), (x, y), True), zl)
        z = zl
    g.comment('finishing lap, full depth, climb, F%d, %d rpm' % (F_FIN, S_FIN))
    g.spindle(S_FIN)
    g.line(x + r_fin, y, f=F_FIN)
    g.arc(BP.Prim('A', (x + r_fin, y), (x + r_fin, y), (x, y), True), z_bot)
    g.line(x + r_rough, y)
    g.line(x, y)
    g.rapid(z=Z_TRAV)
    g.spindle(S_CUT)


def square_pocket(g, c, half, corner_r, z_top, z_bot, title):
    """The square nut pocket: each level a helix at r 1.0, then two rounded squares (r 0.6, then the corners), STOCK
    left; then one finishing lap at the drawn size, full depth, F1200."""
    x, y = c
    hf = half - R1                       # tool centre at the finished wall
    rf = max(corner_r - R1, 0.0)
    hr = hf - STOCK
    g.comment(title)
    r0 = min(1.0, hr - 0.3)
    g.go_to(x + r0, y)
    g.line(z=z_top + Z_RAMP0, f=F_DOWN)               # 0.5 over the face: a zero 0.5 low still plunges nothing
    z = z_top + Z_RAMP0
    loops = [rounded_square(c, hr, 0.6), rounded_square(c, hr, max(rf - STOCK, 0.0))]
    for zl in levels(z_top, z_bot, LEVEL):
        g.line(x + r0, y, f=F_SLOT)
        full = BP.Prim('A', (x + r0, y), (x + r0, y), (x, y), True)
        first = True
        while z > zl + 1e-9:
            z = max(zl, z - HELIX_PITCH * 2)
            g.arc(full, z, F_HELIX if first else None)
            first = False
        g.arc(full, zl, F_SLOT)
        for lp in loops:
            g.line(*lp[0].p0, f=F_SLOT)
            g.path(lp, zl, zl, F_SLOT)
        g.line(x + r0, y, f=F_SLOT)
        z = zl
    fin = rounded_square(c, hf, rf)
    g.comment('finishing lap at the drawn size, full depth, climb, F%d, %d rpm' % (F_FIN, S_FIN))
    g.spindle(S_FIN)
    g.line(x + hr, y, f=F_FIN)
    g.line(*fin[0].p0)
    g.path(fin, z_bot, z_bot, F_FIN)
    g.line(x + hr, y)
    g.line(x, y)
    g.rapid(z=Z_TRAV)
    g.spindle(S_CUT)


def rows_in(rings, step, axis_y=True):
    """Rows along Y, step apart in X, clipped to the region (rings: sampled outer and hole loops). [(x, y0, y1)]."""
    allp = np.vstack(rings)
    x0, x1 = allp[:, 0].min(), allp[:, 0].max()
    y0, y1 = allp[:, 1].min() - 0.1, allp[:, 1].max() + 0.1
    n = max(1, int(math.ceil((x1 - x0) / step)))
    xs = x0 + (x1 - x0) * (np.arange(n) + 0.5) / n
    ys = np.arange(y0, y1, 0.02)
    out = []
    for x in xs:
        m = inside(rings, np.c_[np.full(len(ys), x), ys])
        if not m.any():
            continue
        d = np.diff(np.r_[0, m.astype(int), 0])
        for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0] - 1):
            if ys[b] - ys[a] > 0.05:
                out.append((float(x), float(ys[a]), float(ys[b])))
    return out


def seg_inside(rings, a, b, margin=0.12):
    L = math.dist(a, b)
    if L < 1e-6:
        return True
    t = np.linspace(margin / L if L > 2 * margin else 0.5, 1 - margin / L if L > 2 * margin else 0.5, max(3, int(L / 0.05)))
    p = np.c_[a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]
    return bool(inside(rings, p).all())


def region_pocket(g, reg_rough, reg_fin, z_top, z_bot, title):
    """A free-form pocket: each level 0.5, rows along Y 1.2 apart inside the rough region (zigzag, linked at depth where
    the link stays inside, else lifted and ramped in), then a contour round the rough region at that level; after the
    last level one finishing lap at the drawn walls, full depth, F1200. Climb: walls on the cutter's right."""
    rings = [sample(o, 0.1) for o, hs in reg_rough] + [sample(h, 0.1) for o, hs in reg_rough for h in hs]
    rws = rows_in(rings, POCKET_STEP)
    xs = sorted(set(r[0] for r in rws))
    g.comment(title)
    z_prev = z_top
    for zl in levels(z_top, z_bot, LEVEL):
        g.comment('level Z%.2f: rows %.1f apart at F%d, then the walls at %.2f' % (zl, POCKET_STEP, F_SLOT, STOCK))
        cur = None
        for k, x in enumerate(xs):
            segs = sorted([r for r in rws if r[0] == x], key=lambda r: r[1], reverse=bool(k % 2))
            for (_, ya, yb) in segs:
                a, b = ((x, ya), (x, yb)) if k % 2 == 0 else ((x, yb), (x, ya))
                if cur is not None and math.dist(cur, a) < 3 * POCKET_STEP and seg_inside(rings, cur, a):
                    g.line(a[0], a[1], f=F_SLOT)
                else:
                    if cur is not None:
                        g.rapid(z=Z_TRAV)
                    g.go_to(*a)
                    g.line(z=z_prev + 0.1 if z_prev < z_top - 1e-9 else Z_RAMP0, f=F_DOWN)
                    ramp_line(g, a, b, g.pos[2], zl, F_SLOT)
                g.line(b[0], b[1], f=F_SLOT)
                cur = b
        for o, hs in reg_rough:
            for lp, ccw in [(o, True)] + [(h, False) for h in hs]:
                lp = oriented(lp, ccw, cur)
                if cur is not None and math.dist(cur, lp[0].p0) < 3 * POCKET_STEP and seg_inside(rings, cur, lp[0].p0, 0.3):
                    g.line(*lp[0].p0, f=F_SLOT)
                else:
                    g.rapid(z=Z_TRAV)
                    g.go_to(*lp[0].p0)
                    g.line(z=zl + 0.05, f=F_DOWN)
                    g.line(z=zl, f=F_DOWN)
                g.path(lp, zl, zl, F_SLOT)
                cur = lp[0].p0
        g.rapid(z=Z_TRAV)
        z_prev = zl
    g.comment('the walls: one finishing lap at the drawn size, full depth, climb, F%d, %d rpm' % (F_FIN, S_FIN))
    g.spindle(S_FIN)
    for o, hs in reg_fin:
        for lp, ccw in [(o, True)] + [(h, False) for h in hs]:
            ro = min((lp2 for o2, hs2 in reg_rough for lp2 in [o2] + hs2), key=lambda q: min(math.dist(q[0].p0, p.p0) for p in lp))
            st = sample(ro, 0.05)
            fp = sample(lp, 0.05)
            dd = np.hypot(st[:, None, 0] - fp[None, :, 0], st[:, None, 1] - fp[None, :, 1])
            i, j = np.unravel_index(np.argmin(dd), dd.shape)
            lp = oriented(lp, ccw, tuple(fp[j]))
            g.go_to(*st[i])
            g.line(z=z_bot, f=F_DOWN)
            g.line(*lp[0].p0, f=F_FIN)
            g.path(lp, z_bot, z_bot, F_FIN)
            g.line(*st[i])
            g.rapid(z=Z_TRAV)
    g.spindle(S_CUT)


def facing(g, zones, ya, yb, W, title):
    """Facing rows along Y in X steps, the library's aluminium adaptive at F690: one level up to 2.0 deep, the step set
    so depth x step stays the preset's 1.9 x 0.32 (README, "Facing"). Each zone (x0, x1, z_from, z_to, open_left,
    open_right) starts at an open side, off the blank, so no row is ever a slot: each takes one step from the one before.
    Rows zigzag; the step between them runs along the end wall."""
    g.comment(title)
    for x0, x1, z_from, z_to, op_l, op_r in zones:
        nlev = 1 if z_from - z_to <= FACE_ONE_LEVEL + 1e-9 else int(math.ceil((z_from - z_to) / FACE_DZ - 1e-9))
        for zl in levels(z_from, z_to, (z_from - z_to) / nlev):
            step = min(FACE_STEP_MAX, round(FACE_AREA / ((z_from - z_to) / nlev), 3))
            if op_l:
                xs = list(np.arange(x0 - R1 + step, x1 + R1, step))
                xs = [x for x in xs if x - step + R1 < x1 - 1e-6] if op_r else [x for x in xs if x <= x1 - R1 + 1e-6]
                if op_r:                               # on until the edge is FACE_OUT_PAST beyond the face
                    xs = list(np.arange(x0 - R1 + step, x1 + FACE_OUT_PAST - R1 + step, step))
                    xs = [x for x in xs if x - step + R1 < x1 + FACE_OUT_PAST - 1e-6]
                if not op_r and xs[-1] < x1 - R1 - 1e-6:
                    xs.append(x1 - R1)
                x_air = x0 - R1 - FACE_IN_CLEAR
            else:
                xs = list(np.arange(x1 + R1 - step, x0 - R1, -step))
                xs = [x for x in xs if x >= x0 + R1 - 1e-6]
                if xs[-1] > x0 + R1 + 1e-6:
                    xs.append(x0 + R1)
                x_air = x1 + R1 + FACE_IN_CLEAR
            g.comment('facing Z%.2f, X %.1f to %.1f, %d rows, %.3f apart, F%d, from the %s edge' %
                      (zl, x0, x1, len(xs), step, F_FACE, 'left' if op_l else 'right'))
            y_lo, y_hi = ya + R1, yb - R1
            g.go_to(x_air, y_lo)
            g.line(z=zl, f=F_DOWN)
            for k, x in enumerate(xs):
                y_s, y_e = (y_lo, y_hi) if k % 2 == 0 else (y_hi, y_lo)
                g.line(x, y_s, f=F_FACE)
                g.line(x, y_e, f=F_FACE)
            g.rapid(z=Z_TRAV)


def outline_channels(g, parts, z_start, z_skin, z_thru):
    """Each part's outline: a 4.4 wide channel roughed to SKIN over the bed, LEVEL a lap, ramped (the mount's), one
    finishing lap on the wall down to that depth while the skin holds it; then the freeing laps over all parts, FREE_DZ
    a step at the finished size, to THRU_UNDER into the tape, and a flat lap at the bottom."""
    seam = {}
    for p in parts:
        here = g.pos[:2] if g.pos is not None and g.pos[0] is not None else (0.0, 0.0)
        r1 = oriented(p['ch1'], False, here)
        r2 = oriented(p['ch2'], False, r1[0].p0)
        fp = oriented(p['chf'], False, r1[0].p0)
        seam[p['name']] = (r1, fp)
        g.comment('%s - outline channel, 4.4 wide, to Z%.2f, %.1f over the bed, %.1f a lap, F%d, %.2f left'
                  % (p['name'], z_skin, SKIN, LEVEL, F_SLOT, STOCK))
        zs = p.get('z_face', z_start)
        g.go_to(*r1[0].p0)
        g.line(z=zs + Z_RAMP0, f=F_DOWN)
        z = zs + Z_RAMP0
        for zl in levels(zs, z_skin, LEVEL):
            g.path(r1, z, zl, F_SLOT)
            g.path(r1, zl, zl, F_SLOT)
            g.line(*r2[0].p0, f=F_SLOT)
            g.path(r2, zl, zl, F_SLOT)
            g.line(*r1[0].p0, f=F_SLOT)
            z = zl
        g.rapid(z=Z_TRAV)
        g.comment('%s - outline finishing lap down to Z%.2f, climb, F%d, %d rpm, while the skin still holds it'
                  % (p['name'], z_skin, F_FIN, S_FIN))
        g.spindle(S_FIN)
        g.go_to(*r1[0].p0)
        g.line(z=z_skin, f=F_DOWN)
        g.line(*fp[0].p0, f=F_FIN)
        g.path(fp, z_skin, z_skin, F_FIN)
        g.line(*r1[0].p0, f=F_FIN)
        g.rapid(z=Z_TRAV)
        g.spindle(S_CUT)
    z_last = z_thru + THRU_UNDER + FREE_DZ                 # the last lap takes FREE_DZ of metal and THRU_UNDER of tape
    free = levels(z_skin, z_last, FREE_DZ) + [z_thru]
    z = z_skin
    for zl in free:
        g.comment('Freeing, all parts - lap down to Z%.2f at the finished size, F%d' % (zl, F_SLOT))
        for p in parts:
            r1, fp = seam[p['name']]
            g.go_to(*r1[0].p0)
            g.line(z=z, f=F_DOWN)
            g.line(*fp[0].p0, f=F_SLOT)
            g.path(fp, z, zl, F_SLOT)
            if zl == free[-1]:
                g.path(fp, zl, zl, F_SLOT)
            g.line(*r1[0].p0, f=F_SLOT)
            g.rapid(z=Z_TRAV)
        z = zl


def countersink(g, c, r_face, depth, z_face, title):
    """T3, 90 deg: circles stepped down T3_STEP, the cone's outer flank on the drawn countersink. Where the countersink
    is deeper than T3's cone, a last circle goes CSK_EPS short of the cone so the shank stays CSK_EPS clear (README)."""
    x, y = c
    ds = [round(min(depth, T3_CONE - 0.04, k * T3_STEP), 4) for k in range(1, 40)]
    ds = sorted(set(ds))
    passes = [(d, r_face - T3_TIP - d) for d in ds]
    if depth > ds[-1] + 1e-6:
        passes.append((depth, r_face - T3_TIP - depth - CSK_EPS))
    g.comment(title + ' - tip depths ' + ' '.join('%.2f' % d for d, _ in passes))
    g.go_to(x, y)
    for d, ro in passes:
        g.line(z=z_face - d, f=F_DOWN)
        g.line(x + ro, y, f=F_T3)
        g.arc(BP.Prim('A', (x + ro, y), (x + ro, y), (x, y), True), z_face - d)
        g.line(x, y)
    g.rapid(z=Z_TRAV)
    return passes


def chamfer(g, loop, d_final, z_face, title):
    """T3 round the outline before it is cut: a ramped lap per T3_STEP down to d_final, then a flat lap."""
    lp = oriented(loop, False, g.pos[:2] if g.pos and g.pos[0] is not None else (0, 0))
    g.comment(title)
    g.go_to(*lp[0].p0)
    g.line(z=z_face + Z_RAMP0, f=F_DOWN)
    z = z_face + Z_RAMP0
    ds = [min(d_final, 0.3 + T3_STEP * k) for k in range(20)]
    ds = sorted(set(round(d, 4) for d in ds))
    for d in ds:
        g.path(lp, z, z_face - d, F_T3)
        z = z_face - d
    g.path(lp, z, z, F_T3)
    g.rapid(z=Z_TRAV)


def engrave(g, strokes, start, title):
    """The feather, the blades' way (blades_nc.engrave_op): each stroke in ENG_STEP levels, depth first; between levels
    the bit stays in its own groove, so a stroke is one entry and one lift."""
    order, cur = [], tuple(start)
    left = list(range(len(strokes)))
    while left:
        k = min(left, key=lambda j: math.hypot(*(strokes[j][0, :2] - cur)))
        left.remove(k)
        order.append(strokes[k])
        cur = tuple(strokes[k][0, :2])
    g.comment('%s - %d strokes, %.1f a level, F%d' % (title, len(order), ENG_STEP, F_ENG))
    for s in order:
        P, D = s[:, :2], s[:, 2]
        dmax = D.max()
        lv = list(np.arange(ENG_STEP, dmax - 1e-6, ENG_STEP)) + [dmax]
        prev, at = 0.0, None
        for Lv in lv:
            idx = np.where(D > prev + 1e-9)[0]
            a = max(idx[0] - 1, 0)
            z_at = lambda k: -min(D[k], Lv)
            bnd = min(idx[-1] + 1, len(D) - 1)
            if at is None:
                g.go_to(*P[a])
                g.line(z=Z_RAMP0, f=F_DOWN)
                g.line(z=z_at(a), f=F_ENG_IN)
                seq = range(a, bnd + 1)
            else:
                fwd = abs(at - a) <= abs(at - bnd)
                tgt = a if fwd else bnd
                step = 1 if tgt > at else -1
                for k in range(at + step, tgt + step, step) if tgt != at else []:
                    g.line(P[k][0], P[k][1], -min(D[k], prev), F_GROOVE)
                g.line(z=z_at(tgt), f=F_ENG_IN)
                seq = range(a, bnd + 1) if fwd else range(bnd, a - 1, -1)
            for k in seq:
                g.line(P[k][0], P[k][1], z_at(k), F_ENG)
            at = seq[-1]
            prev = Lv
        g.rapid(z=Z_TRAV)


HATCH = 0.25                       # fills: rows under the 0.3 tip, a flat floor with no ridges (wing_oak's)


def sample_polyline(P, step):
    """Points (x, y, z) every step along a polyline (n, 3), z interpolated."""
    P = np.asarray(P, float)
    out = [P[:1]]
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, int(math.ceil(math.dist(a[:2], b[:2]) / step)))
        t = np.linspace(0, 1, n + 1)[1:, None]
        out.append(a + (b - a) * t)
    return np.vstack(out)


def hatch(poly, step):
    """Rows step apart along the polygon's longer side, clipped to it (even-odd), zigzagged: [(a, b)]. wing_oak's _hatch."""
    P = np.asarray(poly, float)
    along_x = np.ptp(P[:, 0]) >= np.ptp(P[:, 1])
    Q = P if along_x else P[:, ::-1]
    y0, y1 = Q[:, 1].min(), Q[:, 1].max()
    ys = np.arange(y0 + step / 2, y1, step) if y1 - y0 > step else [0.5 * (y0 + y1)]
    R = np.vstack([Q, Q[:1]])
    segs, flip = [], False
    for yv in ys:
        xs = sorted(ax + (yv - ay) * (bx - ax) / (by - ay) for (ax, ay), (bx, by) in zip(R[:-1], R[1:])
                    if (ay <= yv < by) or (by <= yv < ay))
        row = [(xs[q], xs[q + 1]) for q in range(0, len(xs) - 1, 2) if xs[q + 1] - xs[q] > 1e-3]
        if flip:
            row = [(b, a) for a, b in row[::-1]]
        flip = not flip
        for a, b in row:
            segs.append(((a, yv), (b, yv)) if along_x else ((yv, a), (yv, b)))
    return segs


def engrave_fill(g, fills, title):
    """Filled shapes (fills: [(poly (n, 2), depth)]), the tool centre over each polygon at its depth (the depth maps'
    convention, graphics/engravings/README.md): ENG_STEP levels; each level hatch rows HATCH apart, then once round the
    polygon. A link stays at depth only where it runs inside the polygon; otherwise up and in again at F_ENG_IN."""
    g.comment('%s - %d filled shape%s, %.1f a level, rows %.2f apart, F%d' % (title, len(fills), '' if len(fills) == 1 else 's',
                                                                         ENG_STEP, HATCH, F_ENG))
    for P, D in fills:
        P = np.asarray(P, float)
        ring = [np.vstack([P, P[:1]])]
        for zl in levels(0.0, -D, ENG_STEP):
            segs = hatch(P, HATCH) + [(tuple(a), tuple(b)) for a, b in zip(P, np.roll(P, -1, axis=0))]
            cur = None
            for a, b in segs:
                if cur is not None and math.dist(cur, a) < 1.0 and seg_inside(ring, cur, a, 0.02):
                    g.line(a[0], a[1], f=F_ENG)
                else:
                    if cur is not None:
                        g.rapid(z=Z_TRAV)
                    g.go_to(*a)
                    g.line(z=Z_RAMP0, f=F_DOWN)
                    g.line(z=zl, f=F_ENG_IN)
                g.line(b[0], b[1], f=F_ENG)
                cur = b
            g.rapid(z=Z_TRAV)


# ---------------------------------------------------------------- reading the posted file ------------------------
NUM = r'([-+]?(?:\d+\.?\d*|\.\d+))'


def moves(path, step=0.025):
    """(tool, mode, points (n, 3), raw line) per move, arcs swept as the controller does (an arc whose ends coincide is
    a full circle), sampled every step. Blades_nc.moves."""
    out, tool, mode, pos = [], None, 0, None
    for raw in open(path).read().splitlines():
        s = re.sub(r'\(.*?\)', '', raw).strip().upper()
        m = re.search(r'T(\d+)M6', s)
        if m:
            tool, pos = int(m.group(1)), None
            continue
        for gg in re.findall(r'\bG(\d+)', s):
            if int(gg) in (0, 1, 2, 3):
                mode = int(gg)
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZIJ])' + NUM, s))
        if not any(k in w for k in 'XYZ') or s.startswith('G28'):
            continue
        p0 = pos or (w.get('X', 0.0), w.get('Y', 0.0), w.get('Z', Z_TRAV))
        p1 = (w.get('X', p0[0]), w.get('Y', p0[1]), w.get('Z', p0[2]))
        if mode in (2, 3) and ('I' in w or 'J' in w):
            cx, cy = p0[0] + w.get('I', 0.0), p0[1] + w.get('J', 0.0)
            r = math.hypot(p0[0] - cx, p0[1] - cy)
            a0, a1 = math.atan2(p0[1] - cy, p0[0] - cx), math.atan2(p1[1] - cy, p1[0] - cx)
            sw = (a1 - a0) % (2 * math.pi) if mode == 3 else -((a0 - a1) % (2 * math.pi))
            if abs(sw) < 1e-9:
                sw = 2 * math.pi if mode == 3 else -2 * math.pi
            n = max(2, int(abs(sw) * r / step) + 1)
            t = np.linspace(0, 1, n)
            pts = np.c_[cx + r * np.cos(a0 + sw * t), cy + r * np.sin(a0 + sw * t), p0[2] + (p1[2] - p0[2]) * t]
        else:
            n = max(2, int(math.dist(p0, p1) / step) + 1)
            t = np.linspace(0, 1, n)[:, None]
            pts = np.array(p0) + (np.array(p1) - np.array(p0)) * t
        out.append((tool, mode, pts, raw))
        pos = p1
    return out


# ---------------------------------------------------------------- height-map simulation -------------------------
def kernel(tool):
    """Depth over the tip at a distance from the axis, and the radius it reaches."""
    if tool == 1:
        return (lambda d: np.zeros_like(d)), R1
    if tool == 3:
        return (lambda d: np.maximum(0.0, d - T3_TIP)), R1
    if tool == 2:
        return (lambda d: np.maximum(0.0, d - T2_TIP) / T2_TAN), R1
    raise ValueError(tool)


class Sim:
    """The cut surface over the blank (program Z of the lowest cut, 0 where nothing cut) on a px grid, X = i px."""
    def __init__(self, W, L, px=0.05):
        self.px = px
        self.nx, self.ny = int(math.floor(W / px)) + 1, int(math.floor(L / px)) + 1
        self.top = np.zeros((self.nx, self.ny))
        self.shank = []                         # (tool, z tip, clearance) per checked run

    def stamp(self, tool, pts, check_shank=False):
        """Sweep the tool over pts (n, 3), grouped by z to 0.005 and 8 mm tiles: one distance transform per group."""
        from scipy.ndimage import distance_transform_edt
        if not len(pts):
            return
        k, rad = kernel(tool)
        px = self.px
        zq = np.round(pts[:, 2] / 0.005) * 0.005
        tile = np.floor(pts[:, 0] / 8.0) * 1000 + np.floor(pts[:, 1] / 8.0)
        keys = np.c_[zq, tile]
        order = np.lexsort((keys[:, 1], keys[:, 0]))
        keys, P = keys[order], pts[order]
        brk = np.r_[0, np.where(np.any(np.diff(keys, axis=0) != 0, axis=1))[0] + 1, len(P)]
        pad = int(math.ceil((rad + 2 * px) / px)) + 1
        for a, b in zip(brk[:-1], brk[1:]):
            z = keys[a, 0]
            ci = np.round(P[a:b, 0] / px).astype(int)
            cj = np.round(P[a:b, 1] / px).astype(int)
            i0, i1 = max(ci.min() - pad, 0), min(ci.max() + pad + 1, self.nx)
            j0, j1 = max(cj.min() - pad, 0), min(cj.max() + pad + 1, self.ny)
            if i0 >= i1 or j0 >= j1:
                continue
            m = np.zeros((i1 - i0, j1 - j0), bool)
            ok = (ci >= i0) & (ci < i1) & (cj >= j0) & (cj < j1)
            m[ci[ok] - i0, cj[ok] - j0] = True
            if not m.any():
                continue
            dist = distance_transform_edt(~m, sampling=px)
            sub = self.top[i0:i1, j0:j1]
            if check_shank:
                hit = (dist <= rad + 0.6) & (sub > z + T3_CONE + 1e-6) if tool == 3 else None
                if hit is not None:
                    clr = float((dist[hit] - rad).min()) if hit.any() else 0.6
                    self.shank.append((tool, float(z), clr))
            cut = dist <= rad + 1e-9
            sub[cut] = np.minimum(sub[cut], z + k(dist[cut]))

    def run(self, path, xform=None, only=None):
        """Simulate a posted program in order; T1 swept all at once, the cone bits run by run (their shank is checked
        against what is there when they cut). xform maps the program's X (setup 1 of the cap, turned like a page)."""
        mv = moves(path)
        rep = dict(rapid_xy_below_2=0, rapid_end_below_1=0, deepest={}, cut_points={})
        blocks = []
        for tool, mode, pts, raw in mv:
            if xform is not None:
                pts = pts.copy()
                pts[:, 0] = xform(pts[:, 0])
            if mode == 0:
                if (np.ptp(pts[:, 0]) > 1e-6 or np.ptp(pts[:, 1]) > 1e-6) and pts[:, 2].min() < Z_TRAV - 1e-6:
                    rep['rapid_xy_below_2'] += 1
                if pts[-1, 2] < Z_NEAR - 1e-6:
                    rep['rapid_end_below_1'] += 1
                continue
            c = pts[pts[:, 2] < 0.05]
            if not len(c):
                continue
            if only is not None and tool not in only:
                continue
            if blocks and blocks[-1][0] == tool:
                blocks[-1][1].append(c)
            else:
                blocks.append((tool, [c]))
        for tool, cs in blocks:
            allc = np.concatenate(cs)
            rep['deepest'][tool] = round(min(rep['deepest'].get(tool, 0.0), float(allc[:, 2].min())), 3)
            rep.setdefault('pts', {}).setdefault(tool, []).append(allc)
            if tool == 1:
                self.stamp(1, allc)
            else:
                for c in cs:
                    self.stamp(tool, c, check_shank=True)
        return rep


def raster(solid, f2, W, L, px, mirror_w=None):
    """The part's top and bottom over the bed (z from the STEP) on the Sim grid, from its tessellation; nan off the part.
    f2 maps the STEP's (x, y) into the blank; mirror_w turns it like a page as well (X -> W - X)."""
    v, tris = solid.tessellate(0.005, 0.1)
    V = np.array([[p.X, p.Y, p.Z] for p in v])
    T = np.array(tris)
    XY = np.array([f2((x, y)) for x, y in V[:, :2]])
    if mirror_w is not None:
        XY[:, 0] = mirror_w - XY[:, 0]
    nx, ny = int(math.floor(W / px)) + 1, int(math.floor(L / px)) + 1
    top = np.full((nx, ny), -np.inf)
    bot = np.full((nx, ny), np.inf)
    for t in T:
        a, b, c = XY[t[0]], XY[t[1]], XY[t[2]]
        za, zb, zc = V[t[0], 2], V[t[1], 2], V[t[2], 2]
        det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(det) < 1e-12:
            continue
        i0, i1 = int(math.floor(min(a[0], b[0], c[0]) / px)), int(math.ceil(max(a[0], b[0], c[0]) / px))
        j0, j1 = int(math.floor(min(a[1], b[1], c[1]) / px)), int(math.ceil(max(a[1], b[1], c[1]) / px))
        i0, j0 = max(i0, 0), max(j0, 0)
        i1, j1 = min(i1, nx - 1), min(j1, ny - 1)
        if i0 > i1 or j0 > j1:
            continue
        I, J = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing='ij')
        X, Y = I * px, J * px
        l1 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / det
        l2 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / det
        l3 = 1 - l1 - l2
        m = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
        if not m.any():
            continue
        z = l1 * za + l2 * zb + l3 * zc
        ii, jj = I[m], J[m]
        top[ii, jj] = np.maximum(top[ii, jj], z[m])
        bot[ii, jj] = np.minimum(bot[ii, jj], z[m])
    part = np.isfinite(top)
    top[~part] = np.nan
    bot[~part] = np.nan
    return top, bot, part


def disc(r, px):
    n = int(math.ceil(r / px))
    I, J = np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1), indexing='ij')
    return (I * px) ** 2 + (J * px) ** 2 <= r ** 2 + 1e-12


def time_of(path):
    import contextlib
    import io
    import nc_time
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        nc_time.report(path)
    mins = float(buf.getvalue().split(':')[1].split('min')[0])
    n_tools = sum(1 for s in open(path) if 'M6' in s)
    return mins, n_tools


# ---------------------------------------------------------------- the zero-offset audit (skill, 2026-12-06) ------
OFFSETS = [(0.5, 0, 0), (-0.5, 0, 0), (0, 0.5, 0), (0, -0.5, 0), (0, 0, -0.5),
           (0.5, 0.5, -0.5), (-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (-0.5, 0.5, -0.5)]


def audit_offset(paths, W, L, T, off, xforms=None, px=0.1, plunge_ok=0.1):
    """Replay the posted files in order over a flat W x L x T blank with the zero off by off = (dx, dy, dz): the program
    point (x, y, z) lands at (x + dx, y + dy, z + dz) over the real blank (dz -0.5: Z0 touched 0.5 low). Reports every
    rapid that comes within 0 of metal (judged against the uncut blank, which is the most metal there ever is), every
    straight Z feed down that enters more than plunge_ok of metal (judged against what is cut by then), and the cone
    bits' shank clearance."""
    dx, dy, dz = off
    sim = Sim(W, L, px)
    res = dict(offset=list(off), rapids_into_metal=0, rapid_worst_mm=0.0, plunges=[], T3_shank_least_mm=None)
    disc_r = disc(R1, px)
    nr = disc_r.shape[0] // 2

    def metal_above(x, y, z):
        i, j = int(round(x / px)), int(round(y / px))
        i0, i1, j0, j1 = i - nr, i + nr + 1, j - nr, j + nr + 1
        if i1 <= 0 or j1 <= 0 or i0 >= sim.nx or j0 >= sim.ny:
            return 0.0
        a, b = max(i0, 0), max(j0, 0)
        sub = sim.top[a:min(i1, sim.nx), b:min(j1, sim.ny)]
        m = disc_r[a - i0:a - i0 + sub.shape[0], b - j0:b - j0 + sub.shape[1]]
        if not m.any():
            return 0.0
        h = np.where(m & (sub > -T + 1e-6), sub, -1e9).max()
        return float(max(0.0, h - max(z, -T)))

    for k, path in enumerate(paths):
        xf = xforms[k] if xforms else None
        pend = []
        tool_now = None

        def flush():
            for tl, c in pend:
                sim.stamp(tl, c, check_shank=(tl != 1))
            pend.clear()

        for tool, mode, pts, raw in moves(path):
            pts = pts.copy()
            if xf is not None:
                pts[:, 0] = xf(pts[:, 0])
            pts[:, 0] += dx
            pts[:, 1] += dy
            pts[:, 2] += dz
            if tool != tool_now:
                flush()
                tool_now = tool
            inside_blank = (pts[:, 0] > -R1) & (pts[:, 0] < W + R1) & (pts[:, 1] > -R1) & (pts[:, 1] < L + R1)
            if mode == 0:
                up = np.ptp(pts[:, 0]) < 1e-6 and np.ptp(pts[:, 1]) < 1e-6 and pts[-1, 2] >= pts[0, 2]
                if inside_blank.any() and not up:                              # a straight lift leaves its own cut
                    worst = float((0.0 - pts[inside_blank, 2]).max())          # the uncut top is 0
                    if worst > -1e-6:
                        res['rapids_into_metal'] += 1
                        res['rapid_worst_mm'] = max(res['rapid_worst_mm'], round(worst, 3))
                continue
            zonly = np.ptp(pts[:, 0]) < 1e-6 and np.ptp(pts[:, 1]) < 1e-6 and pts[-1, 2] < pts[0, 2] - 1e-6
            if zonly and pts[-1, 2] < 0.0:
                flush()
                h = metal_above(pts[-1, 0], pts[-1, 1], pts[-1, 2]) if tool == 1 else 0.0
                if tool != 1:                                                  # cone tip: the metal over the tip point
                    i, j = int(round(pts[-1, 0] / px)), int(round(pts[-1, 1] / px))
                    if 0 <= i < sim.nx and 0 <= j < sim.ny:
                        h = float(max(0.0, sim.top[i, j] - max(pts[-1, 2], -T)))
                if h > plunge_ok:
                    res['plunges'].append(dict(file=os.path.basename(path), tool=tool, at=[round(float(pts[-1, 0]), 2),
                                               round(float(pts[-1, 1]), 2), round(float(pts[-1, 2]), 2)],
                                               metal_mm=round(h, 3), line=raw.strip()))
            c = pts[pts[:, 2] < 0.05]
            if len(c):
                pend.append((tool, c))
        flush()
    sh = [s[2] for s in sim.shank if s[0] == 3]
    res['T3_shank_least_mm'] = round(min(sh), 3) if sh else None
    return res


def audit(paths, W, L, T, xforms=None, offsets=OFFSETS):
    """Every offset in OFFSETS. A file passes if no rapid reaches metal, no T1 or T3 Z feed enters more than 0.1 of metal,
    and T3's shank stays clear; T2's plunges are its normal engraving entry (0.2 a level) and are listed, not failed."""
    runs = [audit_offset(paths, W, L, T, o, xforms) for o in offsets]
    bad = []
    for r in runs:
        if r['rapids_into_metal']:
            bad.append('offset %s: %d rapids reach metal, worst %.3f' % (r['offset'], r['rapids_into_metal'], r['rapid_worst_mm']))
        pl = [p for p in r['plunges'] if p['tool'] != 2]
        if pl:
            bad.append('offset %s: %d feed plunges into metal, worst %.3f at %s (%s)'
                       % (r['offset'], len(pl), max(p['metal_mm'] for p in pl), pl[0]['at'], pl[0]['file']))
        if r['T3_shank_least_mm'] is not None and r['T3_shank_least_mm'] < 0.0:
            bad.append('offset %s: T3 shank into metal' % r['offset'])
    summary = [dict(offset=r['offset'], rapids_into_metal=r['rapids_into_metal'],
                    feed_plunges_into_metal_T1_T3=len([p for p in r['plunges'] if p['tool'] != 2]),
                    T2_entry_plunges=len([p for p in r['plunges'] if p['tool'] == 2]),
                    T3_shank_least_mm=r['T3_shank_least_mm'],
                    worst=sorted(r['plunges'], key=lambda p: -p['metal_mm'])[:3]) for r in runs]
    return summary, bad
