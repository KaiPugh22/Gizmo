"""The eye's flat back plate in 3.0 mm 6061 sheet on the Carvera Z1: two programs, the sheet turned like a page
between them. Why every choice is what it is: README.md beside this file.

    ~/.local/share/crown-cad/bin/python -I backplate_alu_nc.py [--sheet W L]

writes nc/backplate_alu_REAR_setup1.cnc and nc/backplate_alu_FRONT_setup2_page.cnc (through block1's
holes_nc.write_program, which runs its travel check), then backplate_alu_check.py checks them.
--sheet: the sheet's measured X width and Y depth. The page turn needs the X width exact.
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cad', 'master', 'tools'))
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'block1'))
import eye_backplate_alu as B                      # noqa: E402  the part's constants and its corner rounding
import holes_nc as H                               # noqa: E402  tool_block, end_block, write_program
from build123d import Circle, Kind, Location, Rectangle   # noqa: E402
from OCP.BRepAdaptor import BRepAdaptor_Curve      # noqa: E402
from OCP.BRepTools import BRepTools_WireExplorer   # noqa: E402
from OCP.GeomAbs import GeomAbs_Circle, GeomAbs_Line   # noqa: E402
from OCP.TopAbs import TopAbs_REVERSED             # noqa: E402

SHEET = (110.0, 50.0, B.PLATE_T)  # W along X (the part's 95 runs this way), L along Y, thickness: the design's. README
CLAMP_BAND = 5.0                  # clamps only within this of the front and back edges
OUT = os.path.join(HERE, 'nc')
P1 = os.path.join(OUT, 'backplate_alu_REAR_setup1.cnc')
P2 = os.path.join(OUT, 'backplate_alu_FRONT_setup2_page.cnc')
# Kai, 2026-12-09: "why do we need to flip the plate? ... Can you redesign it ... so it doesn't?" The wing session made
# the 2.0 plate one setup, front up (ONE_SETUP_FRONT): no countersinks, no relief strip, nothing from the rear.
ONE = getattr(B, 'ONE_SETUP_FRONT', False)
P_ONE = os.path.join(OUT, 'backplate_alu_ONE_SETUP_front_up.cnc')
P_EMPTY = os.path.join(OUT, 'backplate_alu_check_only_empty_setup1.cnc')   # for the checker; not for the machine

R = 3.175 / 2                     # T1, the Makera single-flute O-flute
STOCK = 0.15                      # left on every wall by the roughing, for one finishing pass
Z_THRU = -(B.PLATE_T + 0.15)      # through cuts end 0.15 into the tape (the plate is going to 2.0, 2026-12-09)
Z_TRAV, Z_NEAR, Z_RAMP0 = 2.0, 1.0, 0.5    # ramps start 0.5 over the top: a zero 0.5 low still plunges nothing
Z_TOOL = 20.0                     # the first move after a tool change comes from the setter at the back right, over the
                                  # back clamp band: this high, clamps and their bolts can't be in the way (crash review,
                                  # 2026-12-08; README, "Clamps")
CLAMP_MAX = 15.0                  # clamps and bolts no taller than this over the sheet: the collet nut passes 16.8 over them
S_CUT, S_FIN = 12000, 10000
F_SLOT, F_ADAPT, F_FIN, F_DOWN, F_HELIX, F_CSK = 500, 690, 1200, 300, 300, 600
WINDOW_STEPS = tuple(-0.5 * k for k in range(1, int(round(B.PLATE_T / 0.5)) + 1)) + (Z_THRU,)
OUTLINE_STEPS = (tuple(-0.5 * k for k in range(1, int(round((B.PLATE_T - 1.0) / 0.5)) + 1)) +
                 tuple(-(B.PLATE_T - 1.0) - 0.25 * k for k in range(1, 5)) + (Z_THRU,))   # small steps only for the last 1.15
HOLE_D, HELIX_PITCH = B.HOLE_D, 0.1
HELIX_R = (HOLE_D - 2 * R) / 2    # 0.1125
CSK_ORBIT, CSK_TIPS = 1.65, (0.45, 0.65, 0.85, 1.05)   # T3: 0.05 tip radius + 1.05 + 1.65 = 2.75 at the face
STRIP_D, STRIP_STEP = B.RING_RELIEF[0], 0.32
WINDOW_XCAP = -4.5                # setup 1's window loop runs past the horns into the waste, closed by a chord here
CRESCENT_CUTS = ((0.45, F_SLOT, S_CUT), (0.25, F_FIN, S_FIN))   # setup 2: radial cut, feed, rpm; last one finishes
LEAD = 1.0                        # the outline's open ends: in and out square to the window, in the open
CRESCENT_LEAD, SLUG_C = 2.5, (-15.0, 0.0)   # setup 2's window arcs start this far towards where the slug was
EAR_STEP = 1.2                    # rows down the 1.7 deg slope: 0.004 left between rows

X_MID = (-B.EYE_DISC_R + B.EYE_RAMP_XN - 0.4) / 2   # -20.75, the part's middle in native x
TOOLS = {1: ('flat', R), 3: ('cone', R)}            # for the checker


# ---------------------------------------------------------------- the part, from the builder's own constants --
def part_faces():
    """The builder's sketches (eye_backplate_alu.main), native frame: foot, window, bosses, strip, holes, and the
    two layers' faces with every inside corner at R 1.65."""
    ex0, ex1 = B.XN - B.TAB_H / 2 - 0.9, min(B.XN + B.TAB_H / 2 + 0.9, B.EYE_RAMP_XN)
    disc = Circle(B.EYE_DISC_R) & Rectangle(60, 80).moved(Location((ex1 - 30, 0)))
    ears = [Rectangle(ex1 - ex0, B.SADDLE_XL - 26.0).moved(Location(((ex0 + ex1) / 2, s * (26.0 + B.SADDLE_XL) / 2)))
            for s in (1, -1)]
    foot = disc + ears[0] + ears[1]
    window = Circle(B.EYE_WINDOW_R)
    bosses = ([Circle(B.SCREW_BOSS_R).moved(Location((x, y))) for x, y in B.PLATE_SCREWS]
              if B.SCREW_BOSS_R > 0 else [])        # the 2.0 plate has none (2026-12-09): a plain round window
    strip = Rectangle(40, 2 * B.RING_RELIEF[1]).moved(Location((B.RELIEF_X1 - 20, 0)))
    open_rear = window
    for b in bosses:
        open_rear = open_rear - b
    log = []
    rear = [B.rounded(f, 'rear', log) for f in (foot - open_rear - strip).faces()]
    front = [B.rounded(f, 'front', log) for f in (foot - window).faces()]
    orf = open_rear.faces()[0]            # the opening's 8 cusps rounded R 1.65: the same circles as the rear's corners
    opening = orf.fillet_2d(B.CORNER_R, [v for v in orf.vertices()
                                         if min(math.hypot(v.X - x, v.Y - y) for x, y in B.PLATE_SCREWS) < 4.6]) \
        if bosses else orf
    holes = [(x, y) for x, y in B.PLATE_SCREWS] + [(B.XN, s * y) for y in B.EAR_Y for s in (1, -1)]
    return dict(ex0=ex0, ex1=ex1, rear=rear, front=front, opening=opening, holes=holes)


# ---------------------------------------------------------------- 2D primitives: lines and arcs ----------------
class Prim:
    """('L', p0, p1) or ('A', p0, p1, c, ccw); points are (x, y)."""
    def __init__(self, kind, p0, p1, c=None, ccw=None):
        self.kind, self.p0, self.p1, self.c, self.ccw = kind, tuple(p0), tuple(p1), c and tuple(c), ccw

    def sweep(self):
        a0 = math.atan2(self.p0[1] - self.c[1], self.p0[0] - self.c[0])
        a1 = math.atan2(self.p1[1] - self.c[1], self.p1[0] - self.c[0])
        s = (a1 - a0) % (2 * math.pi) if self.ccw else (a0 - a1) % (2 * math.pi)
        return 2 * math.pi if s < 1e-9 else s

    def radius(self):
        return math.hypot(self.p0[0] - self.c[0], self.p0[1] - self.c[1])

    def length(self):
        if self.kind == 'L':
            return math.hypot(self.p1[0] - self.p0[0], self.p1[1] - self.p0[1])
        return self.radius() * self.sweep()

    def reversed(self):
        return Prim(self.kind, self.p1, self.p0, self.c, None if self.ccw is None else not self.ccw)

    def mapped(self, f, det):
        return Prim(self.kind, f(self.p0), f(self.p1), self.c and f(self.c),
                    None if self.ccw is None else (self.ccw if det > 0 else not self.ccw))

    def at(self, t):
        if self.kind == 'L':
            return (self.p0[0] + t * (self.p1[0] - self.p0[0]), self.p0[1] + t * (self.p1[1] - self.p0[1]))
        a0 = math.atan2(self.p0[1] - self.c[1], self.p0[0] - self.c[0])
        a = a0 + (1 if self.ccw else -1) * self.sweep() * t
        return (self.c[0] + self.radius() * math.cos(a), self.c[1] + self.radius() * math.sin(a))

    def split(self, t):
        m = self.at(t)
        return Prim(self.kind, self.p0, m, self.c, self.ccw), Prim(self.kind, m, self.p1, self.c, self.ccw)


def wire_prims(wire):
    """A wire's edges in order, each oriented along the wire."""
    out = []
    ex = BRepTools_WireExplorer(wire.wrapped)
    while ex.More():
        e = ex.Current()
        c = BRepAdaptor_Curve(e)
        a, b = c.FirstParameter(), c.LastParameter()
        rev = e.Orientation() == TopAbs_REVERSED
        pa, pb, pm = c.Value(a), c.Value(b), c.Value((a + b) / 2)
        p0, p1 = ((pb.X(), pb.Y()), (pa.X(), pa.Y())) if rev else ((pa.X(), pa.Y()), (pb.X(), pb.Y()))
        if c.GetType() == GeomAbs_Line:
            out.append(Prim('L', p0, p1))
        elif c.GetType() == GeomAbs_Circle:
            ctr = c.Circle().Location()
            cx, cy = ctr.X(), ctr.Y()
            cr = (p0[0] - cx) * (pm.Y() - cy) - (p0[1] - cy) * (pm.X() - cx)
            if math.hypot(p0[0] - p1[0], p0[1] - p1[1]) < 1e-7 and abs(cr) < 1e-12:
                raise ValueError('full circle in a wire')
            out.append(Prim('A', p0, p1, (cx, cy), cr > 0))
        else:
            raise ValueError('edge type %s in a toolpath wire' % c.GetType())
        ex.Next()
    return [p for p in out if p.length() > 1e-6]


def signed_area(prims):
    pts = []
    for p in prims:
        n = 1 if p.kind == 'L' else max(4, int(p.sweep() / 0.05))
        pts += [p.at(k / n) for k in range(n)]
    return 0.5 * sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))


def rotate_to(prims, pt):
    """A closed loop started at the point on it nearest pt (the edge there split)."""
    best = None
    for i, p in enumerate(prims):
        for k in range(41):
            q = p.at(k / 40)
            d = math.hypot(q[0] - pt[0], q[1] - pt[1])
            if best is None or d < best[0]:
                best = (d, i, k / 40)
    _, i, t = best
    if 1e-6 < t < 1 - 1e-6:
        a, b = prims[i].split(t)
        return [b] + prims[i + 1:] + prims[:i] + [a]
    j = i + (1 if t > 0.5 else 0)
    return prims[j:] + prims[:j]


# ---------------------------------------------------------------- the two setups' frames -----------------------
class Setup:
    """native (x up the module, y across) -> machine XY. Setup 1, rear face up: X = W/2 + y, Y = OY + x.
    Setup 2, turned like a page about Y: X = W/2 - y, Y = OY + x."""
    def __init__(self, n, W, L):
        self.n, self.W, self.L, self.oy = n, W, L, L / 2 - X_MID
        self.sgn = 1 if n == 1 else -1
        self.det = -1 if n == 1 else 1

    def xy(self, p):
        return (self.W / 2 + self.sgn * p[1], self.oy + p[0])

    def prims(self, prims):
        return [p.mapped(self.xy, self.det) for p in prims]


# ---------------------------------------------------------------- G-code writing --------------------------------
def f4(v):
    s = '%.4f' % v
    s = s.rstrip('0').rstrip('.') if '.' in s else s
    return '0' if s in ('-0', '') else s


class G:
    def __init__(self):
        self.lines, self.pos, self.feed = [], None, None

    def add(self, s):
        self.lines.append(s)

    def comment(self, s):
        assert '(' not in s and ')' not in s, s
        self.lines.append('(%s)' % s)

    def rapid(self, x=None, y=None, z=None):
        w = ''.join(' %s%s' % (k, f4(v)) for k, v in (('X', x), ('Y', y), ('Z', z)) if v is not None)
        self.lines.append('G0' + w)
        self._move(x, y, z)

    def _move(self, x, y, z):
        px, py, pz = self.pos or (None, None, None)
        self.pos = (px if x is None else x, py if y is None else y, pz if z is None else z)

    def _f(self, f):
        if f is not None and f != self.feed:
            self.feed = f
            return ' F%d' % f
        return ''

    def line(self, x=None, y=None, z=None, f=None):
        w = ''.join(' %s%s' % (k, f4(v)) for k, v in (('X', x), ('Y', y), ('Z', z)) if v is not None)
        self.lines.append('G1' + w + self._f(f))
        self._move(x, y, z)

    def arc(self, p, z, f=None):
        i, j = p.c[0] - p.p0[0], p.c[1] - p.p0[1]
        self.lines.append('%s X%s Y%s Z%s I%s J%s%s' % ('G3' if p.ccw else 'G2', f4(p.p1[0]), f4(p.p1[1]), f4(z),
                                                        f4(i), f4(j), self._f(f)))
        self._move(p.p1[0], p.p1[1], z)

    def path(self, prims, z0, z1, f):
        """Along prims, Z from z0 to z1 in proportion to the length gone."""
        tot = sum(p.length() for p in prims)
        s = 0.0
        for p in prims:
            s += p.length()
            z = z0 + (z1 - z0) * s / tot
            if p.kind == 'L':
                self.line(p.p1[0], p.p1[1], z, f)
            else:
                self.arc(p, z, f)
            f = None if self.feed == f else f

    def spindle(self, s):
        self.lines.append('S%d M3' % s)

    def tool(self, tn, s, title):
        self.lines += H.tool_block(tn, s, title)
        self.feed = None
        self.rapid(z=Z_TOOL)

    def end_tool(self):
        self.lines += H.end_block()
        self.pos = None

    def go_to(self, x, y):
        """Over the next start at Z_TRAV, then fast to Z_NEAR over the sheet: no rapid ever goes lower."""
        if self.pos is None or self.pos[2] is None or self.pos[2] < Z_TRAV - 1e-9:
            self.rapid(z=Z_TRAV)
        self.rapid(x, y)
        self.rapid(z=Z_NEAR)


# ---------------------------------------------------------------- operations -----------------------------------
def holes_op(g, st, holes):
    """Each dia 3.4: a climb helix (G3) with T1 at HELIX_R, HELIX_PITCH a turn, from 0.2 over the top to Z_THRU, one
    full turn there, back to the centre, straight up."""
    g.comment('Holes - 8 x %.1f bored through: T1 helix r %.4f, %.2f a turn at F%d, one full turn at the bottom'
              % (HOLE_D, HELIX_R, HELIX_PITCH, F_HELIX))
    for hx, hy in holes:
        x, y = st.xy((hx, hy))
        g.go_to(x + HELIX_R, y)
        g.line(z=Z_RAMP0, f=F_DOWN)
        z, first = Z_RAMP0, True
        while z > Z_THRU + 1e-9:
            z = max(Z_THRU, z - HELIX_PITCH)
            g.arc(Prim('A', (x + HELIX_R, y), (x + HELIX_R, y), (x, y), True), z, F_HELIX if first else None)
            first = False
        g.arc(Prim('A', (x + HELIX_R, y), (x + HELIX_R, y), (x, y), True), Z_THRU)
        g.line(x, y)
        g.rapid(z=Z_TRAV)


def strip_op(g, st):
    """The rear relief strip, STRIP_D deep (1.5 at 3.0, 0.5 at 2.0), |y| < 9.5, from inside the window out past the outline: a centre slot
    ramped down along its row (0.5 a pass, F500), then rows 0.32 apart out to each wall at full depth (F690),
    zigzag, no lifts."""
    g.comment('Rear relief strip - %.1f deep, %.1f wide, across the bottom of the ring: centre slot ramped 0.5 a pass, '
              'then zigzag rows %.2f apart at full depth' % (STRIP_D, 2 * B.RING_RELIEF[1], STRIP_STEP))
    x_in, x_out = -(B.EYE_WINDOW_R - 3.0), -(B.EYE_DISC_R + R + 0.3)
    ymax = B.RING_RELIEF[1] - R
    p = lambda xn, yn: st.xy((xn, yn))
    g.go_to(*p(x_in, 0))
    g.line(z=Z_RAMP0, f=F_DOWN)
    ends = (x_out, x_in)
    zs = [-min(0.5 * k, STRIP_D) for k in range(1, int(math.ceil(STRIP_D / 0.5 - 1e-9)) + 1)] + [-STRIP_D]
    if len(zs) % 2:                            # an even number of passes ends back at x_in (1.5: -0.5 -1.0 -1.5 -1.5, as
        zs.append(-STRIP_D)                    # before; 0.5 at 2.0: -0.5 -0.5. It was fixed at 1.0 deep, 2026-12-09)
    for k, z in enumerate(zs):
        g.line(*p(ends[k % 2], 0), z=z, f=F_SLOT)
    at = x_in                                  # after an even number of passes
    n = int(math.ceil(ymax / STRIP_STEP - 1e-9))
    for sgn in (1, -1):
        if sgn < 0:
            g.line(*p(at, -STRIP_STEP * 0.0), f=F_FIN)      # back across the cleared strip at depth
        for k in range(1, n + 1):
            yn = sgn * ymax * k / n
            g.line(*p(at, yn), f=F_ADAPT)
            at = x_out if at == x_in else x_in
            g.line(*p(at, yn))
    g.rapid(z=Z_TRAV)


def loop_op(g, st, rough, finish, steps, title, start_near, want_ccw):
    """A closed contour: a climb spiral at rough (the wall + STOCK), from 0.2 over the top down through steps,
    a flat lap at the bottom, then one finishing lap at finish, full depth, F1200."""
    def oriented(prims):
        m = st.prims(prims)
        if (signed_area(m) > 0) != want_ccw:
            m = [p.reversed() for p in reversed(m)]
        return rotate_to(m, start_near)
    rp, fp = oriented(rough), oriented(finish)
    g.comment(title)
    g.go_to(*rp[0].p0)
    g.line(z=Z_RAMP0, f=F_DOWN)
    z = Z_RAMP0
    for z1 in steps:
        g.path(rp, z, z1, F_SLOT)
        z = z1
    g.path(rp, z, z, F_SLOT)
    g.comment(title.split(' - ')[0] + ' - finishing lap, full depth, F%d' % F_FIN)
    g.spindle(S_FIN)
    g.line(*fp[0].p0, f=F_FIN)
    g.path(fp, z, z, F_FIN)
    g.rapid(z=Z_TRAV)
    g.spindle(S_CUT)


def window_op(g, st, faces):
    q = faces['opening'] & Rectangle(80, 80).moved(Location((WINDOW_XCAP - 40, 0)))
    w = q.faces()[0].outer_wire()
    rough = wire_prims(w.offset_2d(-(R + STOCK), kind=Kind.ARC))
    fin = wire_prims(w.offset_2d(-R, kind=Kind.ARC))
    start = st.xy((WINDOW_XCAP - R, 0.0))            # the seam on the chord, in the waste past the horns
    title = ('%s - contoured right through to Z%.2f, 0.5 a lap, %.2f left then one finishing lap. THE SLUG COMES FREE '
             'HERE: the tape holds it; lift it off %s' % ('Window less the four bosses' if B.SCREW_BOSS_R > 0 else
                                                          'Window, a plain circle', Z_THRU, STOCK,
                                                          'at the end' if ONE else 'before the turn'))
    loop_op(g, st, rough, fin, WINDOW_STEPS, title, start, True)


def csk_op(g, st, holes):
    g.comment('Countersinks - T3 90 deg, 4 x dia %.1f at the face: circles r %.2f at tip depths %s, F%d'
              % (2 * B.CSK_R, CSK_ORBIT, ' '.join('%.2f' % d for d in CSK_TIPS), F_CSK))
    for hx, hy in holes[:4]:
        x, y = st.xy((hx, hy))
        g.go_to(x, y)
        for d in CSK_TIPS:
            g.line(z=-d, f=F_DOWN)                                   # down the bored hole: no metal in reach
            g.line(x + CSK_ORBIT, y, f=F_CSK)
            g.arc(Prim('A', (x + CSK_ORBIT, y), (x + CSK_ORBIT, y), (x, y), True), -d)
            g.line(x, y)
        g.rapid(z=Z_TRAV)


def crescent_arcs(faces):
    """For each side, the angular span (native, about the origin) where the bosses' crescents and their fillets
    stand inside r 26.5: between the ends of the opening's window arcs."""
    spans = []
    for p in wire_prims(faces['opening'].outer_wire()):
        if p.kind == 'A' and abs(p.radius() - B.EYE_WINDOW_R) < 1e-4 and math.hypot(*p.c) < 1e-6:
            spans.append([math.degrees(math.atan2(q[1], q[0])) for q in (p.p0, p.p1)])
    ends = sorted(a for s in spans for a in s)
    up = [a for a in ends if 95 < a < 170]
    lo = [a for a in ends if -170 < a < -95]
    return [(min(up), max(up)), (min(lo), max(lo))]


def crescent_op(g, st, faces):
    """The window from the front, dia 53 1.5 deep, cut only where setup 1 left metal inside it: the bosses'
    crescents and fillets. Per side, two arcs at full depth from the open window, the last one climb, F1200."""
    margin = math.degrees((R + 0.6) / (B.EYE_WINDOW_R - R))
    g.comment('Window from the front - dia %.1f, %.1f deep, only over the bosses, the rest is open already: two arcs '
              'a side, %.2f then %.2f radial' % (2 * B.EYE_WINDOW_R, B.PLATE_RELIEF, *[c[0] for c in CRESCENT_CUTS]))
    zc = -B.PLATE_RELIEF
    for a0, a1 in crescent_arcs(faces):
        a0, a1 = math.radians(a0 - margin), math.radians(a1 + margin)
        arcs = []
        for k, (cut, f, s) in enumerate(CRESCENT_CUTS):
            rr = B.EYE_WINDOW_R - R - sum(c[0] for c in CRESCENT_CUTS[k + 1:])
            pn = Prim('A', (rr * math.cos(a0), rr * math.sin(a0)), (rr * math.cos(a1), rr * math.sin(a1)), (0, 0), True)
            m = pn.mapped(st.xy, st.det)
            if not m.ccw:                       # climb on an opening is CCW in the machine's view
                m = m.reversed()
            arcs.append((m, f, s))
        first, last = arcs[0][0].reversed(), arcs[-1][0]   # rough back the other way, finish climb
        cx, cy = st.xy(SLUG_C)
        k = CRESCENT_LEAD / math.hypot(first.p0[0] - cx, first.p0[1] - cy)
        g.go_to(first.p0[0] + (cx - first.p0[0]) * k, first.p0[1] + (cy - first.p0[1]) * k)
        g.line(z=zc, f=F_DOWN)                  # down where the slug was, clear of the window's edge and the waste
        g.line(*first.p0, f=arcs[0][1])
        g.arc(first, zc, arcs[0][1])
        g.spindle(arcs[-1][2])
        g.line(*last.p0, f=arcs[-1][1])
        g.arc(last, zc)
        g.rapid(z=Z_TRAV)
        g.spindle(S_CUT)


def ear_plane_op(g, st, faces):
    """Each ear's front from |y| 29 out: the plane z(x) = za .. zb, with the flat bit. Rows run down the slope
    (along native x), zigzag; along a row the tip follows the plane at x - R, so each row is one straight G1."""
    ex0, ex1 = faces['ex0'], faces['ex1']
    arc = lambda x: B.EYE_BACK_CZ + math.sqrt(B.EYE_BACK_R ** 2 - (x - B.EYE_BACK_CX) ** 2) - B.FACET_DROP
    za, zb = arc(ex0), arc(ex1)
    plane = lambda x: za + (zb - za) * (x - ex0) / (ex1 - ex0) - B.FRONT_Z     # machine Z in setup 2
    tip = lambda xc: min(0.3, plane(xc - R))
    xa, xb = ex0 - R - 0.2, ex1 + R + 0.2
    y0, y1 = B.FACET_Y0 + R, B.SADDLE_XL + 0.5
    n = int(math.ceil((y1 - y0) / EAR_STEP))
    g.comment('Ear planes - from |y| %.0f out: Z %.3f at native x %.1f to %.3f at x %.1f, %.2f deg, rows down the '
              'slope %.2f apart, zigzag, F%d' % (B.FACET_Y0, plane(ex0), ex0, plane(ex1), ex1,
                                                math.degrees(math.atan((za - zb) / (ex1 - ex0))), (y1 - y0) / n, F_ADAPT))
    for sgn in (1, -1):
        at = xa
        for k in range(n + 1):
            yn = sgn * (y0 + (y1 - y0) * k / n)
            if k == 0:                          # in along the row from 3 mm out, a ramp from 0.5 over the top
                g.go_to(*st.xy((at - 3.0, yn)))
                g.line(z=Z_RAMP0, f=F_DOWN)
                g.line(*st.xy((at, yn)), z=tip(at), f=F_ADAPT)
            else:
                g.line(*st.xy((at, yn)), z=tip(at), f=F_ADAPT)
            at = xb if at == xa else xa
            g.line(*st.xy((at, yn)), z=tip(at), f=F_ADAPT)
        g.rapid(z=Z_TRAV)


def outline_op(g, st, faces):
    """The outline, last: the part's outer wire offset out, less its run along the window (cut through in setup 1),
    as an open path from horn to horn that starts and ends LEAD in from the window's edge, square to it (along the
    window it would meet the bosses' rear halves). Zigzag passes stepping
    down (small steps for the last 1.15), a flat pass at the bottom, then one climb finishing pass, F1200."""
    w = faces['front'][0].outer_wire()

    def open_path(d):
        prims = wire_prims(w.offset_2d(d, kind=Kind.ARC))
        win = [i for i, p in enumerate(prims) if p.kind == 'A' and math.hypot(*p.c) < 1e-6
               and abs(p.radius() - (B.EYE_WINDOW_R - d)) < 1e-4]
        assert len(win) == 1, win
        i = win[0]
        s, e = prims[i].p1, prims[i].p0         # where the run along the window ends and starts
        inward = lambda q: (q[0] * (1 - LEAD / math.hypot(*q)), q[1] * (1 - LEAD / math.hypot(*q)))
        return [Prim('L', inward(s), s)] + prims[i + 1:] + prims[:i] + [Prim('L', e, inward(e))]

    def oriented(prims):
        m = st.prims(prims)
        mid = m[len(m) // 2]
        # climb: the part on the right. The part is inside the full loop; orient so the loop is CW
        full = st.prims(wire_prims(w.offset_2d(R, kind=Kind.ARC)))
        cw_full = signed_area(full) < 0
        # same direction as the full loop it came from, as mapped?
        if not cw_full:
            m = [p.reversed() for p in reversed(m)]
        return m
    rp, fp = oriented(open_path(R + STOCK)), oriented(open_path(R))
    g.comment('Outline, LAST - horn to horn round the ears and the bottom of the ring, through to Z%.2f: zigzag passes '
              '0.5 then 0.25 a pass for the last 1.15, %.2f left, then one climb finishing pass. The part comes '
              'free on the tape' % (Z_THRU, STOCK))
    g.go_to(*rp[0].p0)
    g.line(z=Z_RAMP0, f=F_DOWN)
    z, fwd = Z_RAMP0, True
    for z1 in list(OUTLINE_STEPS) + [Z_THRU]:
        path = rp if fwd else [p.reversed() for p in reversed(rp)]
        g.path(path, z, z1, F_SLOT)
        z, fwd = z1, not fwd
    g.comment('Outline - finishing pass, full depth, climb, F%d' % F_FIN)
    g.spindle(S_FIN)
    if not fwd:                                  # ended at the far horn: cross the open window to the start
        g.rapid(z=Z_TRAV)
        g.go_to(*fp[0].p0)
        g.line(z=z, f=F_DOWN)
    else:
        g.line(*fp[0].p0, f=F_FIN)
    g.path(fp, z, z, F_FIN)
    g.rapid(z=Z_TRAV)


# ---------------------------------------------------------------- the programs ---------------------------------
def nearest_order(pts, start):
    out, left, cur = [], list(pts), start
    while left:
        k = min(range(len(left)), key=lambda i: math.hypot(left[i][0] - cur[0], left[i][1] - cur[1]))
        cur = left.pop(k)
        out.append(cur)
    return out


def header(W, L, n, tools_line, extra):
    turn = ('THE TURN, after setup 1: lift the window slug off, then turn the sheet over LIKE A PAGE about Y: the '
            'front edge stays at the front, the right edge goes to the left. Setup 2 needs the sheet exactly %.2f '
            'across X: measure it, and rebuild with --sheet if it is not' % W)
    lines = ['(EYE BACK PLATE, 6061 sheet - SETUP %d of 2, %s - built for SHEET %.2f x %.2f x %.1f, X x Y x Z - %s)'
            % (n, 'REAR FACE UP' if n == 1 else 'FRONT FACE UP, turned like a page', W, L, SHEET[2], tools_line),
            '(Z0 = THE TOP OF THE SHEET as it lies now, %s. XY0 = the sheet\'s FRONT-LEFT corner. The part\'s 95 mm '
            'runs along X centred on X%.2f; it spans Y %.2f..%.2f)'
            % ('the rear face' if n == 1 else 'the front face', W / 2, L / 2 - 12.95, L / 2 + 12.95),
            '(%s)' % turn,
            '(CLAMP-FREE ZONE: clamps only in the front and back %.0f mm, Y 0..%.0f and Y %.0f..%.0f, outside the cut, '
            'and no taller than %.0f mm over the sheet, bolts included: the collet nut passes 16.8 over them. Every cut '
            'stays 3.5+ clear of them and 4+ inside the left and right edges. X-Fasten tape under the whole sheet, on a '
            'flat sacrificial board: through cuts go 0.15 into it.)' % (CLAMP_BAND, CLAMP_BAND, L - CLAMP_BAND, L,
                                                                       CLAMP_MAX),
            '(THE SHEET MUST MEASURE %.2f TO %.2f THICK: through cuts end at Z%.2f, so a 1/8 in sheet, 3.175, leaves a '
            'skin and the slug stays put. Measure it before setup 1.)' % (SHEET[2] - 0.05, SHEET[2] + 0.05, Z_THRU),
            '(Air blast on for the whole job: M7, as the Makera Carvera post. Rationale: '
            'hardware/cnc/eye_backplate_alu/README.md)'] + ['(%s)' % s for s in extra]
    for s in lines:
        assert s.count('(') == 1 and s.count(')') == 1, s
    return lines + ['G90 G94', 'G17', 'G21']


def build(W, L):
    faces = part_faces()
    s1, s2 = Setup(1, W, L), Setup(2, W, L)

    # setup 1, rear face up: T1 strip, holes, window (frees the slug); T3 countersinks
    g = G()
    g.lines = header(W, L, 1, 'TOOLS T1 then T3: 2 tool changes, T1 at the start and T3 once',
                     ['ORDER: T1 relief strip, 8 holes bored, window contoured through, slug freed onto the tape; '
                      'T3 4 countersinks. The outline is NOT cut here'])
    g.tool(1, S_CUT, 'T1 - Makera single-flute O-flute 3.175, aluminium: strip, holes, window')
    strip_op(g, s1)
    holes_m = nearest_order([s1.xy(h) + (h,) for h in faces['holes']], g.pos[:2])
    holes_op(g, s1, [h[2] for h in holes_m])
    window_op(g, s1, faces)
    g.end_tool()
    g.tool(3, S_CUT, 'T3 - 90 deg chamfer, 1.54 of cutting edge: countersinks')
    csk = nearest_order([s1.xy(h) + (h,) for h in faces['holes'][:4]], s1.xy((-20, 0)))
    csk_op(g, s1, [h[2] for h in csk] * 1)
    g.end_tool()
    g.lines += ['G28', 'M30']
    H.write_program(P1, g.lines, W, L)

    # setup 2, front face up (page turn): T1 window over the bosses, ear planes, outline last
    g = G()
    bossy = B.SCREW_BOSS_R > 0                       # the 2.0 plate has no bosses: setup 1's window is the whole window
    g.lines = header(W, L, 2, 'TOOL T1 only: 1 tool change, T3 out and T1 in',
                     ['ORDER: T1 %sthe two ear planes, then the outline LAST, which frees the part onto the tape'
                      % ('window over the bosses, ' if bossy else '')])
    g.tool(1, S_CUT, 'T1 - Makera single-flute O-flute 3.175, aluminium: %sear planes, outline' % ('window, ' if bossy else ''))
    if bossy:
        crescent_op(g, s2, faces)
    ear_plane_op(g, s2, faces)
    outline_op(g, s2, faces)
    g.end_tool()
    g.lines += ['G28', 'M30']
    H.write_program(P2, g.lines, W, L)
    return P1, P2


CORNER = None                     # (x margin, y margin): the part packed into the sheet's front-left corner (--corner)


def cut_extent(path):
    """(x0, x1, y0, y1) the T1 cutter's edge reaches anywhere in a program, every move counted, rapids and lead-ins
    over the sheet too: the checker's own measure for its edge and clamp margins."""
    import backplate_alu_check as C
    import numpy as np
    pts = np.concatenate([C.points(mv) for mv in C.parse(path) if mv[1] == 1])
    return pts[:, 0].min() - R, pts[:, 0].max() + R, pts[:, 1].min() - R, pts[:, 1].max() + R


def build_one(W, L):
    """The one-setup plate (ONE_SETUP_FRONT): front face up, T1 only, everything from this face: the eight holes,
    the window through (the slug onto the tape), the two ear planes, then the outline LAST. No turn, so the sheet's
    size needn't be exact. Built in setup 2's frame (front up), the same moves as the two-setup plate's setup 2 plus
    the holes and window."""
    faces = part_faces()
    st = Setup(2, W, L)
    g = G()
    corner = ('(PACKED INTO THE FRONT-LEFT CORNER of any 2.0 sheet at least %.1f x %.1f, long side along X - Kai, 2026-12-09: '
              '"anchor it more to one side so there\'s less waste". The cuts stay inside X %.1f..%.1f and Y %.1f..%.1f. TAPE '
              'ONLY: clamps only on the spare, at X %.0f or more or Y %.0f or more)' % (W, L, CORNER[0], W - CORNER[0], CORNER[1],
                                                                                      L - CORNER[1], W + 3, L + 3)
              if CORNER else None)
    lines = ['(EYE BACK PLATE, 2.0 6061 - ONE SETUP, FRONT FACE UP, NO TURN - built for SHEET %.2f x %.2f x %.1f, X x Y '
             'x Z, LONG SIDE ALONG X - TOOL T1 only: 1 tool change)' % (W, L, SHEET[2]),
             '(Z0 = THE TOP OF THE SHEET, the front face. XY0 = the sheet FRONT-LEFT corner. The part\'s 95 mm runs along '
             'X centred on X%.2f; it spans Y %.2f..%.2f. One setup: the sheet\'s size need not be exact, only at least '
             'this big)' % (W / 2, L / 2 - 12.95, L / 2 + 12.95),
             corner or ('(CLAMP-FREE ZONE: clamps only in the front and back %.0f mm, Y 0..%.0f and Y %.0f..%.0f, and no taller '
                        'than %.0f mm over the sheet, bolts included. X-Fasten tape under the whole sheet on a flat sacrificial '
                        'board: through cuts go 0.15 into it)' % (CLAMP_BAND, CLAMP_BAND, L - CLAMP_BAND, L, CLAMP_MAX)),
             '(THE SHEET MUST MEASURE %.2f TO %.2f THICK: through cuts end at Z%.2f)' % (SHEET[2] - 0.05, SHEET[2] + 0.05,
                                                                                        Z_THRU),
             '(ORDER: T1 8 holes bored through; the window contoured through, its slug onto the tape; the two ear planes; '
             'the outline LAST, which frees the part onto the tape. Nothing from the rear: no countersinks, the eye screws '
             'are M2.5 button heads)',
             '(Air blast on for the whole job: M7. README: hardware/cnc/eye_backplate_alu/README.md)']
    for t in lines:
        assert t.count('(') == 1 and t.count(')') == 1, t
    g.lines = lines + ['G90 G94', 'G17', 'G21']
    g.tool(1, S_CUT, 'T1 - Makera single-flute O-flute 3.175, aluminium: holes, window, ear planes, outline')
    holes_m = nearest_order([st.xy(h) + (h,) for h in faces['holes']], (0.0, 0.0))
    holes_op(g, st, [h[2] for h in holes_m])
    window_op(g, st, faces)
    ear_plane_op(g, st, faces)
    outline_op(g, st, faces)
    g.end_tool()
    g.lines += ['G28', 'M30']
    H.write_program(P_ONE, g.lines, W, L)
    # the checker simulates setup 1 then setup 2: an empty setup 1 and this as setup 2 (the same front-up frame)
    H.write_program(P_EMPTY, ['(CHECK ONLY - an empty setup 1 for backplate_alu_check.py; NOT for the machine)',
                              'G90 G94', 'G17', 'G21', 'G28', 'M30'], W, L)
    return P_ONE


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheet', nargs=2, type=float, metavar=('W', 'L'), default=SHEET[:2])
    ap.add_argument('--no-check', action='store_true')
    ap.add_argument('--corner', action='store_true', help='one-setup plate packed into the front-left corner, tape only')
    a = ap.parse_args()
    W, L = a.sheet
    global CORNER, CLAMP_BAND
    if a.corner:
        if not ONE:
            raise SystemExit('--corner is for the one-setup plate only (the page turn needs the sheet centred)')
        os.makedirs(OUT, exist_ok=True)
        build_one(300.0, 200.0)                          # once on a big sheet to measure where the cutter reaches
        x0, x1, y0, y1 = cut_extent(P_ONE)
        CORNER, CLAMP_BAND = (2.2, 1.0), 0.0             # the checker wants the cutter 2+ inside X, 0.5+ inside Y
        W, L = round(x1 - x0 + 2 * CORNER[0], 2), round(y1 - y0 + 2 * CORNER[1], 2)
    os.makedirs(OUT, exist_ok=True)
    global P1, P2
    if ONE:
        print('wrote', os.path.relpath(build_one(W, L), GIZMO))
        P1, P2 = P_EMPTY, P_ONE                          # the checker reads these
    else:
        for p in build(W, L):
            print('wrote', os.path.relpath(p, GIZMO))
    if not a.no_check:
        import backplate_alu_check as C
        C.NC.P1, C.NC.P2 = P1, P2
        C.NC.CLAMP_BAND, C.NC.CORNER = CLAMP_BAND, CORNER     # the checker runs in its own copy of this module
        C.main(W, L)


if __name__ == '__main__':
    sys.path.insert(0, HERE)
    main()
