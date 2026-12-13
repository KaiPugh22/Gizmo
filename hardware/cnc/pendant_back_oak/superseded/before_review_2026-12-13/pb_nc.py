"""
The Z1 programs for the milled pendant's OAK back plate, `back_plate_oak()` in hardware/cad/pendant/pendant.py, read
from the numbers it writes beside its STEP (step/pendant_back_oak.json). README.md beside this file says why every
choice is what it is.

    ~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/pendant.py --oak-back      the part first
    ~/.local/share/crown-cad/bin/python -I pb_nc.py [--stock W L T] [--faced T1] [--at XL YF]
    ~/.local/share/crown-cad/bin/python -I pb_check.py          then the checks (pb_nc.py runs them itself)

--stock is the blank as measured, X across, Y long, thickness (default oak block "1", 86 x 124.5 x 21.5, long side along
Y). --faced is its thickness measured after side 1 (default T - 0.5): side 2 is built for it. --at is where the plate's
outline sits on side 1, its left edge X and front edge Y (default X 8.0, centred along Y).

Writes nc/: one ALL_IN_ONE program per side, a restart file at every section in nc/restart/, and build.json.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
PENDANT = os.path.join(GIZMO, 'hardware', 'cad', 'pendant')
NUMBERS = os.path.join(PENDANT, 'step', 'pendant_back_oak.json')
sys.path.insert(0, HERE)
import pb_sim as S  # noqa: E402

R = 3.175 / 2               # T20, the compression bit
FACE1 = 0.5                 # side 1, the outer face, faced this much all over: after the turn it is what the blank lies on
E_WELL = 4.0                # side 2's well reaches this far past the outline: room for the outline's slot and its chips
WALL_MIN = 2.0              # every cut stays this far inside every face of the blank it does not run off (skill, 2026-12-06)
FACE_OVER_X, FACE_OVER_Y = 2.087, 4.0   # facing rows: tool centre this far past the sides and ends (3.7 / 5.6 to the edge)
STEP_FACE = 2.381           # facing and the skim, 75% of the bit
STEP_POCKET = 1.2           # the well's loops: 1.2 x 4.3 deep x 0.1 a turn = 0.52 mm3 a turn
LEVEL_MAX = 4.3
ALLOW = 0.2                 # left on the standoffs' walls for their one finishing pass
OUT_STEP = 1.0              # the outline's laps near the cut-out (skill, 2026-12-04: about 1 mm)
THROUGH = 0.3               # the outline goes this far past the outer face, into the tape
NUT_MARGIN = 1.0            # the collet nut stays this far over any wood
CHAMFER_A = 0.25            # T3's point runs this far outside the edge (the front's was 0.3: pendant README)
T3_TIP = 0.1
RAMP = 0.08                 # ramps: 0.08 down per mm along, 4.6 deg
LINK_MAX = 2.6              # a link between loops at depth is at most this long, else lift and ramp in
CAP = 0.8                   # mm3 of oak a spindle turn (block1/feed_by_load.py)
F_CUT, F_SLOT, F_DOWN, F_Z = 1200, 600, 300, 600
S20, S9, S3 = 12000, 8000, 12000
SAFE = 15.0
T9_PITCH, T9_F, T9_LIFT = 0.25, 400, 2.0   # Kai 2026-12-09: corn bits at half feed, F400; chip lift every 2.0
CB_PITCH, CB_F = 0.3, 300                  # T20 counterbore helix, as the wing blocks' 6.4 bores
DEC = 4

TOOL_BLOCK = ['M400', 'M9', 'T%dM6', 'M400', 'M851 S100', 'S%d M3', 'G54', 'M400', 'M7']
PREAMBLE = ['G90 G94', 'G17', 'G21']
POSTAMBLE = ['G0 Z20.0', 'M400', 'M9', 'M5', 'M400', 'M852', 'G28', 'M30']


def fmt(v):
    s = ('%.' + str(DEC) + 'f') % v
    s = s.rstrip('0').rstrip('.') if '.' in s else s
    return '0' if s in ('-0', '') else s


def comment(text):
    if any(c in text for c in '();'):
        raise SystemExit('comment with a bracket or semicolon: ' + text)
    return '(' + text + ')'


class Prog:
    """A section's moves, one move a line, each feed move with its own intended F."""

    def __init__(self, name, tool, rpm):
        self.name, self.tool, self.rpm = name, tool, rpm
        self.items = []                 # (text, feed or None)
        self.x = self.y = None
        self.z = None                   # after a tool change: unknown, so the first move carries its Z

    def note(self, text):
        self.items.append((comment(text), None))

    def g0(self, x=None, y=None, z=None):
        self._move(0, x, y, z, None)

    def g1(self, x=None, y=None, z=None, f=F_CUT):
        self._move(1, x, y, z, f)

    def _move(self, g, x, y, z, f, ij=None, arc=None):
        w = []
        if x is not None and (self.x is None or abs(x - self.x) > 1e-6 or arc):
            w.append('X' + fmt(x))
        if y is not None and (self.y is None or abs(y - self.y) > 1e-6 or arc):
            w.append('Y' + fmt(y))
        if z is not None and (self.z is None or abs(z - self.z) > 1e-6):
            w.append('Z' + fmt(z))
        if not w:
            return
        if ij:
            w += ['I' + fmt(ij[0]), 'J' + fmt(ij[1])]
        if g in (1, 2, 3) and f is not None:
            dz = 0.0 if z is None or self.z is None else abs(z - self.z)
            dxy = 0.0 if x is None or self.x is None else math.hypot(x - self.x, (y if y is not None else self.y) - self.y)
            if dxy < 1e-9 and dz > 0:
                f = min(f, F_Z)                                   # a Z-only feed no faster than the Z1's 600
            elif dz > 0 and f * dz / math.hypot(dxy, dz) > F_Z:
                f = int(F_Z * math.hypot(dxy, dz) / dz)
        self.items.append(('G%d ' % g + ' '.join(w), f))
        self.x = x if x is not None else self.x
        self.y = y if y is not None else self.y
        self.z = z if z is not None else self.z

    def arc(self, cw, x, y, cx, cy, z=None, f=F_CUT):
        self._move(2 if cw else 3, x, y, z, f, ij=(cx - self.x, cy - self.y), arc=True)

    def lift(self):
        self.g0(z=SAFE)


def emit(header, sections, side_zero_shift=0.0, feeds=None):
    """The program text: header, preamble, each section with a tool change where the tool differs."""
    out = [comment(h) for h in header] + list(PREAMBLE)
    tool = None
    lastf = None
    idx = []                                    # (line number, section, item) for every item
    for si, sec in enumerate(sections):
        if sec.tool != tool:
            out.append(comment('T%d' % sec.tool))
            for t in TOOL_BLOCK:
                out.append(t % sec.tool if 'T%d' in t else (t % sec.rpm if '%d' in t else t))
            tool, lastf, rpm = sec.tool, None, sec.rpm
        out.append('')
        title = sec.name
        if side_zero_shift:
            import re
            title = re.sub(r'Z(-?\d+(?:\.\d+)?)', lambda m: 'Z' + fmt(float(m.group(1)) + side_zero_shift), title)
        out.append(comment(title))
        if sec.rpm != rpm:
            out.append('S%d M3' % sec.rpm)
            rpm = sec.rpm
        for k, (text, f) in enumerate(sec.items):
            if feeds is not None and (si, k) in feeds:
                f = feeds[(si, k)]
            if side_zero_shift and ' Z' in ' ' + text and not text.startswith('('):
                text = shift_z(text, side_zero_shift)
            if f is not None and not text.startswith('(') and text.startswith(('G1', 'G2', 'G3')):
                if f != lastf:
                    text += ' F%d' % f
                    lastf = f
            idx.append((len(out), si, k))
            out.append(text)
    out += POSTAMBLE
    return out, idx


def shift_z(text, dz):
    parts = text.split(' ')
    for i, p in enumerate(parts):
        if p.startswith('Z'):
            parts[i] = 'Z' + fmt(float(p[1:]) + dz)
    return ' '.join(parts)


# ------------------------------------------------------------------------------------------------ geometry

def rrect(cx, cy, w, l, r, cw, start='left'):
    """A rounded rectangle as path elements from the middle of its left side: ('L', x, y) or ('A', x, y, cx, cy)."""
    hw, hl = w / 2, l / 2
    ccw = [('L', cx - hw, cy - hl + r), ('A', cx - hw + r, cy - hl, cx - hw + r, cy - hl + r),
           ('L', cx + hw - r, cy - hl), ('A', cx + hw, cy - hl + r, cx + hw - r, cy - hl + r),
           ('L', cx + hw, cy + hl - r), ('A', cx + hw - r, cy + hl, cx + hw - r, cy + hl - r),
           ('L', cx - hw + r, cy + hl), ('A', cx - hw, cy + hl - r, cx - hw + r, cy + hl - r),
           ('L', cx - hw, cy)]
    p0 = (cx - hw, cy)
    if not cw:
        return p0, ccw
    pts = [p0] + [(e[1], e[2]) for e in ccw]
    els = []
    for k in range(len(ccw) - 1, -1, -1):
        e = ccw[k]
        tx, ty = pts[k]
        els.append(('A', tx, ty, e[3], e[4]) if e[0] == 'A' else ('L', tx, ty))
    return p0, els


def el_len(p, e):
    if e[0] == 'L':
        return math.hypot(e[1] - p[0], e[2] - p[1])
    r = math.hypot(p[0] - e[3], p[1] - e[4])
    return r * math.pi / 2                      # every arc here is a quarter


def lap(prog, p0, els, cw, z_from, z_to, f):
    """One lap of an element path, Z going linearly from z_from to z_to along it."""
    total = sum(el_len(q, e) for q, e in zip([p0] + [(e[1], e[2]) for e in els], els))
    run, q = 0.0, p0
    for e in els:
        run += el_len(q, e)
        z = z_from + (z_to - z_from) * run / total
        if e[0] == 'L':
            prog.g1(e[1], e[2], z, f)
        else:
            prog.arc(cw, e[1], e[2], e[3], e[4], z, f)
        q = (e[1], e[2])


def sample_wire(wire, tol):
    n = max(16, int(wire.length / 0.05))
    pts = np.array([[v.X, v.Y] for v in (wire.position_at(t) for t in np.linspace(0, 1, n + 1))])
    return dp(pts, tol)


def dp(pts, tol):
    """Douglas-Peucker, closed loop kept closed."""
    keep = np.zeros(len(pts), bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        seg = pts[b] - pts[a]
        nrm = math.hypot(*seg)
        rel = pts[a + 1:b] - pts[a]
        d = np.abs(seg[0] * rel[:, 1] - seg[1] * rel[:, 0]) / nrm if nrm > 1e-12 else np.hypot(rel[:, 0], rel[:, 1])
        k = int(np.argmax(d))
        if d[k] > tol:
            keep[a + 1 + k] = True
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    return pts[keep]


def area(poly):
    x, y = poly[:, 0], poly[:, 1]
    return 0.5 * float(np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1]))


def oriented(poly, ccw):
    return poly if (area(poly) > 0) == ccw else poly[::-1]


def inside(poly, pts):
    """Even-odd point in polygon, pts N x 2."""
    x, y = pts[:, 0][:, None], pts[:, 1][:, None]
    x0, y0 = poly[:-1, 0][None, :], poly[:-1, 1][None, :]
    x1, y1 = poly[1:, 0][None, :], poly[1:, 1][None, :]
    c = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / np.where(y1 == y0, 1e-12, y1 - y0) + x0)
    return (c.sum(axis=1) % 2) == 1


def offsets(face, d0, step, tol=0.005):
    """Tool-centre loops inside a face (with holes), at d0, d0 + step, ... until nothing is left: for each, a list of
    (outer, [inners]) polylines."""
    from build123d import Kind, offset
    out = []
    d = d0
    while True:
        try:
            o = offset(face, -d, kind=Kind.ARC)
            faces = [f for f in o.faces() if f.area > 0.02]
        except Exception:
            faces = []
        if not faces:
            break
        out.append([(sample_wire(f.outer_wire(), tol), [sample_wire(w, tol) for w in f.inner_wires()])
                    for f in faces])
        d += step
    return out


# ------------------------------------------------------------------------------------------------ the build

class Job:
    def __init__(self, a):
        self.N = json.load(open(NUMBERS))
        N = self.N
        self.W, self.L, self.T = a.stock
        self.T1 = a.faced if a.faced else self.T - FACE1
        self.cw, self.cl, self.cr = N['case_w'], N['case_l'], N['corner_r']
        xl = a.at[0] if a.at else 8.0
        yf = a.at[1] if a.at else (self.L - self.cl) / 2
        self.xl, self.yf = xl, yf
        self.xc1 = xl + self.cw / 2                     # part x = 0 on side 1 (X = xc1 - x)
        self.xc2 = self.W - self.xc1                    # and on side 2 (X' = xc2 + x)
        self.y0 = yf
        self.zo = N['z_out']
        # the levels, in each side's Z
        self.z1 = lambda z: -FACE1 - (z - self.zo)
        self.z2 = lambda z: -self.T1 + (z - self.zo)
        self.z_cb = self.z1(N['z_head'])                 # counterbore floor, side 1
        self.z_hole = self.z1(N['z_standoff']) - 0.5     # clearance holes 0.5 past the standoffs' tops
        self.z_stand = self.z2(N['z_standoff'])          # standoff tops, side 2
        self.z_part = self.z2(N['z_part'])               # the parting face
        self.z_thru = -self.T1 - THROUGH
        deep = -self.z_thru
        self.relief = round(max(0.0, deep - (S.STICK - NUT_MARGIN)) + 0.2, 1) if deep > S.STICK - NUT_MARGIN - 0.2 else 0.0
        self.relief_off = R + S.NUT_R + NUT_MARGIN
        self.chamfer_z = -FACE1 - (N['edge'] + CHAMFER_A - T3_TIP / 2)
        self.problems = []
        self.check_fit()

    def check_fit(self):
        W, L = self.W, self.L
        e = E_WELL + WALL_MIN
        if self.xl < e or self.W - (self.xl + self.cw) < e or self.yf < e or L - (self.yf + self.cl) < e:
            raise SystemExit('the plate does not fit: the well needs %.1f round the outline inside every face '
                             '(at X %.2f..%.2f of %.1f, Y %.2f..%.2f of %.1f)' % (
                                 e, self.xl, self.xl + self.cw, W, self.yf, self.yf + self.cl, L))
        if self.T1 < self.N['slab_t'] + 3.2 + 1.0:
            raise SystemExit('blank too thin')
        if W + 12 > 200 or L + 12 > 200:
            raise SystemExit('blank too big for the Z1 travel')

    # --- side 1: the outer face up ---------------------------------------------------------------------------
    def side1(self):
        N = self.N
        secs = []
        # 1 face
        p = Prog('Face the top %.2f, rows along Y past every edge - T20' % FACE1, 20, S20)
        xs = np.linspace(-FACE_OVER_X, self.W + FACE_OVER_X,
                         int(math.ceil((self.W + 2 * FACE_OVER_X) / STEP_FACE)) + 1)
        y_lo, y_hi = -FACE_OVER_Y, self.L + FACE_OVER_Y
        p.g0(xs[0], y_lo, SAFE)
        p.g1(z=1.0, f=F_Z)
        p.g1(z=-FACE1, f=F_DOWN)
        up = True
        for k, x in enumerate(xs):
            if k:
                p.g1(x=x, f=F_CUT)
            p.g1(y=y_hi if up else y_lo, f=F_CUT)
            up = not up
        p.lift()
        secs.append(p)
        holes = self.holes1()
        # 2 counterbores
        p = Prog('The 4 counterbores, %.1f x %.2f deep below the faced face, to Z%s, T20 on a helix %.1f a turn' % (
            N['head_d'], -(self.z_cb + FACE1), fmt(self.z_cb), CB_PITCH), 20, S20)
        rho = (N['head_d'] - 2 * R) / 2
        for i, (hx, hy) in enumerate(holes):
            self.helix(p, hx, hy, rho, -FACE1 + 0.2, self.z_cb, CB_PITCH, CB_F, first=(i == 0), lift_every=None,
                       top=1.0, surf=-FACE1)
        p.lift()
        secs.append(p)
        # 3 clearance holes
        p = Prog('The 4 clearance holes, %.1f, from the counterbore floors to Z%s, T9 on a helix %.2f a turn, out every %.1f' % (
            N['clear_d'], fmt(self.z_hole), T9_PITCH, T9_LIFT), 9, S9)
        rho = (N['clear_d'] - 2.0) / 2
        for i, (hx, hy) in enumerate(holes):
            self.helix(p, hx, hy, rho, self.z_cb + 0.2, self.z_hole, T9_PITCH, T9_F, first=(i == 0),
                       lift_every=T9_LIFT, top=1.0, surf=self.z_cb)
        p.lift()
        secs.append(p)
        # 4 chamfer
        p = Prog('The %.1f chamfer round the outer face, T3 point %.2f outside the edge, two laps to Z%s' % (
            N['edge'], CHAMFER_A, fmt(self.chamfer_z)), 3, S3)
        cx, cy = self.xc1, self.y0 + self.cl / 2
        p0, els = rrect(cx, cy, self.cw + 2 * CHAMFER_A, self.cl + 2 * CHAMFER_A, self.cr + CHAMFER_A, cw=True)
        p.g0(p0[0], p0[1], SAFE)
        p.g1(z=1.0, f=F_Z)
        p.g1(z=-FACE1 + 0.2, f=F_DOWN)
        z_a = -FACE1 - 1.0
        lap(p, p0, els, True, -FACE1 + 0.2, z_a, F_CUT)
        lap(p, p0, els, True, z_a, z_a, F_CUT)
        lap(p, p0, els, True, z_a, self.chamfer_z, F_CUT)
        lap(p, p0, els, True, self.chamfer_z, self.chamfer_z, F_CUT)
        p.lift()
        secs.append(p)
        return secs

    def holes1(self):
        pts = [(self.xc1 - x, self.y0 + y) for x, y in self.N['holes']]
        # snake: front pair left to right, back pair right to left
        pts.sort(key=lambda q: (round(q[1], 1), q[0]))
        return [pts[0], pts[1], pts[3], pts[2]]

    def helix(self, p, cx, cy, rho, z_start, z_end, pitch, f, first, lift_every, top, surf):
        """A helical bore: climb (G3), half turns, one flat turn at the bottom, back to the centre, straight up."""
        if first:
            p.g0(cx + rho, cy, SAFE)
            p.g1(z=top, f=F_Z)
        else:
            p.g0(z=top)
            p.g0(cx + rho, cy)
        p.g1(z=z_start, f=F_DOWN)
        z = z_start
        since = 0.0
        turns = max(1, int(math.ceil((z_start - z_end) / pitch - 1e-9)))
        dz = (z_start - z_end) / turns
        for t in range(turns):
            p.arc(False, cx - rho, cy, cx, cy, z - dz / 2, f)
            p.arc(False, cx + rho, cy, cx, cy, z - dz, f)
            z -= dz
            since += dz
            if lift_every and since >= lift_every - 1e-9 and t < turns - 1:
                p.g1(cx, cy, f=f)
                p.g0(z=surf + 0.2)
                p.g1(z=z + 0.2, f=F_DOWN)
                p.g1(cx + rho, cy, z, f=f)
                since = 0.0
        p.arc(False, cx - rho, cy, cx, cy, z, f)
        p.arc(False, cx + rho, cy, cx, cy, z, f)
        p.g1(cx, cy, f=f)
        p.g0(z=top)

    # --- side 2: the inner face up ---------------------------------------------------------------------------
    def side2(self):
        from build123d import Circle, Kind, Pos, RectangleRounded, offset
        N = self.N
        secs = []
        tx = lambda poly: np.column_stack([poly[:, 0] + self.xc2, poly[:, 1] + self.y0])  # noqa: E731
        well_w, well_l = self.cw + 2 * E_WELL, self.cl + 2 * E_WELL
        well = Pos(0, self.cl / 2) * RectangleRounded(well_w, well_l, self.cr + E_WELL)
        keep = Pos(0, N['keep']['yc']) * RectangleRounded(N['keep']['w'], N['keep']['l'], N['keep']['r'])
        islands = [(Pos(x, y) * Circle(N['standoff_r'])) & keep for x, y in N['holes']]
        # 1 the skim for the collet nut
        if self.relief > 0:
            p = Prog('Skim %.2f for the collet nut, from %.2f past the outline to past the right face and both ends, '
                     'rows along Y - T20' % (self.relief, self.relief_off), 20, S20)
            xa = self.xc2 - self.cw / 2 - self.relief_off
            self.relief_x = xa
            x_hi = self.W + FACE_OVER_X
            n = int(math.ceil((x_hi - (xa + R)) / STEP_FACE))
            xs = np.linspace(x_hi, xa + R, n + 1)
            y_lo, y_hi = -FACE_OVER_Y, self.L + FACE_OVER_Y
            p.g0(xs[0], y_lo, SAFE)
            p.g1(z=1.0, f=F_Z)
            p.g1(z=-self.relief, f=F_DOWN)
            up = True
            for k, x in enumerate(xs):
                if k:
                    p.g1(x=x, f=F_CUT)
                p.g1(y=y_hi if up else y_lo, f=F_CUT)
                up = not up
            p.lift()
            secs.append(p)
        else:
            self.relief_x = None
        # 2 the well, down to the standoffs' tops
        span = -self.relief - self.z_stand
        n = max(1, int(math.ceil(span / LEVEL_MAX - 1e-9)))
        levels = [-self.relief - span * (k + 1) / n for k in range(n)]
        p = Prog('The well, %.2f past the outline, to the standoff tops Z%s, %d levels, loops %.1f apart from the '
                 'middle out - T20' % (E_WELL, fmt(self.z_stand), n, STEP_POCKET), 20, S20)
        loops = [[(tx(o), [tx(i) for i in ins]) for o, ins in lv] for lv in offsets(well.faces()[0], R, STEP_POCKET)]
        allowed = loops[0]
        z_prev = -self.relief
        for z in levels:
            self.pocket(p, loops, allowed, z_prev, z)
            z_prev = z
        p.lift()
        secs.append(p)
        # 3 the parting face, round the standoffs
        isl = islands[0]
        for s in islands[1:]:
            isl = isl + s
        grown = offset(isl, ALLOW, kind=Kind.ARC)
        region = well - grown
        p = Prog('Inside the well down to the parting face Z%s, round the 4 standoffs, %.1f left on their walls - T20' % (
            fmt(self.z_part), ALLOW), 20, S20)
        loops = [[(tx(o), [tx(i) for i in ins]) for o, ins in lv] for lv in offsets(region.faces()[0], R, STEP_POCKET)]
        self.pocket(p, loops, loops[0], self.z_stand, self.z_part)
        p.lift()
        secs.append(p)
        # 4 the standoffs' walls, one climb pass each
        p = Prog('The 4 standoffs, one finishing pass each, full height, climb - T20', 20, S20)
        z_lift = self.z_stand + 1.0
        order = sorted(range(4), key=lambda k: (round(N['holes'][k][1], 1), N['holes'][k][0]))
        order = [order[0], order[1], order[3], order[2]]
        first = True
        for k in order:
            hx, hy = N['holes'][k]
            loop = oriented(tx(sample_wire(offset(islands[k], R, kind=Kind.ARC).faces()[0].outer_wire(), 0.003)),
                            ccw=False)
            c = np.array([hx + self.xc2, hy + self.y0])
            m = np.array([self.xc2, self.y0 + self.cl / 2])        # start on the side facing the middle
            j = int(np.argmin(np.hypot(*(loop[:-1] - (c + (m - c) / np.hypot(*(m - c)) * 10)).T)))
            loop = np.vstack([loop[j:-1], loop[:j + 1]])
            u = (loop[0] - c) / np.hypot(*(loop[0] - c))
            lead = loop[0] + 1.5 * u
            if first:
                p.g0(lead[0], lead[1], SAFE)
                p.g1(z=z_lift, f=F_Z)
                first = False
            else:
                p.g0(z=z_lift)
                p.g0(lead[0], lead[1])
            p.g1(z=self.z_part, f=F_DOWN)
            p.g1(loop[0][0], loop[0][1], f=F_CUT)
            for q in loop[1:]:
                p.g1(q[0], q[1], f=F_CUT)
            p.g1(lead[0], lead[1], f=F_CUT)
        p.lift()
        secs.append(p)
        # 5 the outline, last
        n_out = max(1, int(math.ceil((self.z_part - self.z_thru) / OUT_STEP - 1e-9)))
        p = Prog('The outline LAST, climb, %d laps down from the parting face Z%s to Z%s, %.2f past the outer face, '
                 'then one flat lap: this frees the plate' % (n_out, fmt(self.z_part), fmt(self.z_thru), THROUGH),
                 20, S20)
        cx, cy = self.xc2, self.y0 + self.cl / 2
        p0, els = rrect(cx, cy, self.cw + 2 * R, self.cl + 2 * R, self.cr + R, cw=True)
        p.g0(p0[0], p0[1], SAFE)
        p.g1(z=z_lift, f=F_Z)
        p.g1(z=self.z_part, f=F_DOWN)
        z = self.z_part
        for k in range(n_out):
            zn = self.z_part - (self.z_part - self.z_thru) * (k + 1) / n_out
            lap(p, p0, els, True, z, zn, F_CUT)
            z = zn
        lap(p, p0, els, True, z, z, F_CUT)
        p.lift()
        secs.append(p)
        return secs

    def pocket(self, p, loops, allowed, z_prev, z):
        """Clear one level, inside out: each face's loops from the middle outwards, climb (outer loops CCW, loops
        round an island CW). A face with nothing cut inside it is entered by a ramp along its own loop."""
        lift = z_prev + 1.0
        cur = np.array([p.x, p.y]) if p.x is not None else None
        a_out, a_in = allowed[0][0], allowed[0][1]

        def ok_link(a, b):
            if np.hypot(*(b - a)) > LINK_MAX:
                return False
            t = np.linspace(0, 1, 12)[:, None]
            q = a + (b - a) * t
            res = inside(a_out, q)
            for h in a_in:
                res &= ~inside(h, q)
            return bool(res.all())

        for k in range(len(loops) - 1, -1, -1):
            faces = list(loops[k])
            while faces:
                if cur is not None:
                    faces.sort(key=lambda fc: float(np.min(np.hypot(*(fc[0][:-1] - cur).T))))
                outer, inners = faces.pop(0)
                kids = loops[k + 1] if k + 1 < len(loops) else []
                new = not any(inside(outer, kd[0][:1]).all() for kd in kids)
                wires = [oriented(outer, True)] + [oriented(h, False) for h in inners]
                done_first = False
                while wires:
                    if cur is not None:
                        wires.sort(key=lambda w: float(np.min(np.hypot(*(w[:-1] - cur).T))))
                    w = wires.pop(0)
                    j = 0 if cur is None else int(np.argmin(np.hypot(*(w[:-1] - cur).T)))
                    w = np.vstack([w[j:-1], w[:j + 1]])
                    slot = new and not done_first
                    if slot or cur is None or not ok_link(cur, w[0]):
                        # lift, go over, and ramp in along this loop from the floor above
                        if p.x is None:
                            p.g0(w[0][0], w[0][1], SAFE)
                            p.g1(z=lift, f=F_Z)
                        else:
                            if p.z < lift - 1e-6:
                                p.g0(z=lift)
                            p.g0(w[0][0], w[0][1])
                            if p.z > lift + 1e-6:
                                p.g0(z=lift)
                        p.g1(z=z_prev, f=F_DOWN)
                        self.ramp_loop(p, w, z_prev, z)
                    else:
                        p.g1(w[0][0], w[0][1], z, f=F_CUT)
                    f = F_SLOT if slot else F_CUT
                    for q in w[1:]:
                        p.g1(q[0], q[1], z, f=f)
                    cur = w[0].copy()
                    done_first = True

    def ramp_loop(self, p, w, z_from, z_to):
        """Down along the loop at RAMP a mm until z_to, laps as needed, ending back at the loop's start at z_to."""
        seg = np.hypot(*np.diff(w, axis=0).T)
        per_lap = float(seg.sum())
        need = (z_from - z_to) / RAMP
        laps = max(1, int(math.ceil(need / per_lap - 1e-9)))
        total = laps * per_lap
        run = 0.0
        for _ in range(laps):
            for q, s in zip(w[1:], seg):
                run += s
                p.g1(q[0], q[1], z_from - (z_from - z_to) * run / total, f=F_SLOT)


def headers(job, side, secs, minutes, restart=None):
    """The program's header lines (one plain comment a line). A restart on side 1 has its Z0 on the faced top,
    FACE1 higher, so its heights are given from there."""
    N = job.N
    zs = FACE1 if (restart and side == 1) else 0.0
    W, L, T, T1 = job.W, job.L, job.T, job.T1
    tools = []
    for s in secs:
        if not tools or tools[-1] != s.tool:
            tools.append(s.tool)
    tl = ', '.join('T%d' % t for t in tools)
    plate = 'oak back plate %.1f x %.1f x %.1f' % (job.cw, job.cl, N['slab_t'] + (N['z_standoff'] - N['z_part']))
    if side == 1:
        zero = ('Z0 on the RAW TOP, touched off at X%.1f Y%.1f, over the middle of the plate' % (
            job.xc1, job.y0 + job.cl / 2)) if not restart else (
            'Z0 on the FACED TOP, the plate face, touched off at X%.1f Y%.1f: every Z here is from it' % (
                job.xc1, job.y0 + job.cl / 2))
        h = ['PENDANT BACK, OAK - SIDE 1 OF 2, THE OUTER FACE UP%s: %s, on the %.1f x %.1f x %.1f blank, LONG SIDE ALONG Y, '
             'XY0 the front-left corner of the blank, %s. Tools: %s, %d tool loads. THE BLANK MUST BE %.1f ACROSS X TO 0.1: '
             'the turn for side 2 mirrors X about it. Any other size: rebuild with --stock W L T first' % (
                 restart or '', plate, W, L, T, zero, tl, len(tools), W),
             'TIME: about %.1f min by nc_time.py plus about 1 min a tool load, the Carvera figure runs longer, take that' % minutes,
             'PLATE: outline X%.2f..%.2f Y%.2f..%.2f, its neck end at the back, outer face up. Stock: oak block 1, '
             'the 124.5 x 86 piece, laid long side along Y. Not if the pad caps were cut on it: they are planned on the '
             'wing blocks blank since 2026-12-13' % (
                 job.xl, job.xl + job.cw, job.yf, job.yf + job.cl),
             'HOLDING: X-Fasten tape under the whole blank on a flat sacrificial board, plus low clamps BESIDE it. Nothing on '
             'the top: this side is faced all over, past every edge, 3.7 past the sides and 5.6 past the ends at Z-%.2f, '
             'because after the turn it is the face the blank lies on. Anything within 6 mm of the blank, the L-bracket '
             'too, must stand lower than %.1f above the bed' % (FACE1, T - FACE1 - 1.5),
             'ORDER: face %.2f, the 4 head counterbores %.1f with T20 to %.2f below the faced face, the 4 clearance holes '
             '%.1f with T9 to Z%s, %.2f past the standoff tops so side 2 opens them, the %.1f chamfer with T3, two laps' % (
                 FACE1, N['head_d'], -(job.z_cb + FACE1), N['clear_d'], fmt(job.z_hole + zs), 0.5, N['edge']),
             'MEASURE FIRST: the blank %.1f across X to 0.1, %.1f along Y to 1, %.1f thick. Thicker than %.1f or thinner '
             'than %.1f: rebuild for it. After this side measure the thickness again at the four corners and the middle: '
             'side 2 is built for %.2f, more than 0.1 off and side 2 is rebuilt with --faced' % (
                 W, L, T, T + 0.3, T - 0.3, T1),
             'REACH: T20 to %.2f below Z0, T9 to %.2f with 10.5 of flute, T3 point %.2f below the faced face with 1.54 '
             'of cone, its shank stays %.2f over the faced face. Touch off to 0.1' % (
                 -(job.z_cb + zs), -(job.z_hole + zs), -(job.chamfer_z + FACE1), 1.54 + job.chamfer_z + FACE1),
             'AT THE TOOL CHANGE TO T3: nothing to check, the chamfer runs round the plate %.2f outside its edge, in wood '
             'side 2 cuts away' % CHAMFER_A,
             'NEXT: peel the blank off, turn it over LEFT TO RIGHT LIKE A PAGE, front edge still at the front, '
             'run pendant_back_oak_SIDE2_inner_face_ALL_IN_ONE.cnc']
    else:
        zero = 'Z0 on the RAW FACE now up, touched off at X%.1f Y%.1f on the strip this side never cuts' % (
            10.0, L / 2)
        h = ['PENDANT BACK, OAK - SIDE 2 OF 2, THE INNER FACE UP%s: %s, the blank turned over left to right like a page, '
             'front edge still at the front, XY0 the front-left corner as it now lies, %s. Tools: %s, %d tool load. '
             'Right only if the blank is %.1f across X to 0.1: X here is %.1f minus side 1 X' % (
                 restart or '', plate, zero, tl, len(tools), W, W),
             'TIME: about %.1f min by nc_time.py plus about 1 min a tool load, the Carvera figure runs longer, take that' % minutes,
             'PLATE: outline X%.2f..%.2f Y%.2f..%.2f, inner face up, standoffs up. Built for the blank %.2f thick after '
             'side 1, the faced outer face on the tape' % (
                 job.xc2 - job.cw / 2, job.xc2 + job.cw / 2, job.yf, job.yf + job.cl, T1),
             'HOLDING: peel any tape off the face now up, at the touch-off spot above all. Fresh X-Fasten tape under the '
             'whole blank, the plate face is on it, plus clamps ON THE RAW STRIP, zone A X0..%.1f Y0..%.1f, below Z+9, '
             'clear of the touch-off spot. Nothing else on the top. The skim runs %.1f past the right face and 5.6 past '
             'both ends at Z-%.2f: anything within 6 mm of those faces lower than %.1f above the bed' % (
                 job.clamp_x2, L, 3.7, job.relief, T1 - job.relief - 1.5),
             'ORDER: skim %.2f round the plate for the collet nut, the well to the standoff tops Z%s, inside it to the '
             'parting face Z%s round the 4 standoffs, one finishing pass round each standoff, the outline LAST from '
             'Z%s through to Z%s in %.2f laps, climb, which frees the plate: no tabs' % (
                 job.relief, fmt(job.z_stand), fmt(job.z_part), fmt(job.z_part), fmt(job.z_thru),
                 (job.z_part - job.z_thru) / max(1, int(math.ceil((job.z_part - job.z_thru) / OUT_STEP - 1e-9)))),
             'MEASURE: built for the blank %.2f thick here. The outline goes %.2f past the plate face, so a blank up to '
             '%.2f thicker still comes free, any thicker: rebuild with --faced' % (T1, THROUGH, THROUGH - 0.05),
             'REACH: T20 to Z%s, %.2f past its 17 of flute, the shank runs in the open well, and the collet nut stays %.1f '
             'over the skimmed face, the skim is for that' % (fmt(job.z_thru), -job.z_thru - 17.0,
                                                             job.z_thru + S.STICK + job.relief),
             'SCREWS: 4 x M2 x 6 socket cap, ISO 4762, from the outside into the pilot holes in the front shell posts, '
             'heads %.1f under the outer face' % (N['z_head'] - N['z_out'] - 2.0),
             'AFTER: the plate is loose on the tape, lift it off, break the inner edges by hand if wanted, nothing else']
    if restart:
        if side == 1:
            z0 = ('Z0 HERE: the faced top, the plate outer face, at X%.1f Y%.1f. Touch off there and set Z0: every Z in '
                  'this file is from it, %.2f higher than in the original, whose raw top is gone' % (
                      job.xc1, job.y0 + job.cl / 2, FACE1))
        else:
            z0 = ('Z0 HERE: the raw face at X%.1f Y%.1f on the strip side 2 never cuts, the same Z0 as the original. '
                  'Touch off there again if anything was reset' % (10.0, job.L / 2))
        h.insert(1, z0)
        for i, x in enumerate(h):
            if x.startswith('MEASURE'):
                h[i] = ('RESTART: after a stop, an alarm, a power cut or a moved blank, set XY0 again on the front-left '
                        'corner as the blank lies and Z0 as the line above says. The first move down is a feed. Anything '
                        'this section had already cut is cut again, in air')
    for x in h:
        comment(x)
    return h


def build(a):
    job = Job(a)
    nc = os.path.join(HERE, 'nc')
    os.makedirs(os.path.join(nc, 'restart'), exist_ok=True)
    s1 = job.side1()
    s2 = job.side2()
    # side 2 clamp zone: wherever the collet nut never comes lower than Z+11, here 2 mm short of the skim's edge
    # less the nut's reach past the well (pb_check.py measures it)
    job.clamp_x2 = round(job.xc2 - job.cw / 2 - E_WELL - (S.NUT_R - R) - 2.0, 1)
    if job.relief_x is not None:                      # and 2.2 short of the skim's cutter edge (fixture_check's 2 mm)
        job.clamp_x2 = min(job.clamp_x2, math.floor((job.relief_x - 2.2) * 10) / 10)
    rec = dict(stock=[job.W, job.L, job.T], faced=job.T1, face1=FACE1, at=[job.xl, job.yf], xc1=job.xc1, xc2=job.xc2,
               y0=job.y0, numbers=job.N, z=dict(cb=job.z_cb, hole=job.z_hole, stand=job.z_stand, part=job.z_part,
                                                thru=job.z_thru, chamfer=job.chamfer_z, relief=job.relief),
               relief_x=job.relief_x, relief_off=job.relief_off, e_well=E_WELL, clamp_x2=job.clamp_x2,
               touch1=[job.xc1, job.y0 + job.cl / 2], touch2=[10.0, job.L / 2], files={}, sections={})
    for side, secs in ((1, s1), (2, s2)):
        name = 'pendant_back_oak_SIDE%d_%s_ALL_IN_ONE.cnc' % (side, 'outer_face' if side == 1 else 'inner_face')
        feeds = load_feeds(job, side, secs)
        lines, idx = emit(headers(job, side, secs, 0.0), secs, feeds=feeds)
        minutes = nc_minutes(lines)
        lines, idx = emit(headers(job, side, secs, minutes), secs, feeds=feeds)
        path = os.path.join(nc, name)
        open(path, 'w').write('\n'.join(lines) + '\n')
        rec['files'][str(side)] = name
        rec['sections'][str(side)] = [dict(name=s.name, tool=s.tool, rpm=s.rpm) for s in secs]
        rec['minutes_%d' % side] = minutes
        print('%s: %d lines, %.1f min + %d tool loads, %d moves slowed for load' % (
            name, len(lines), minutes, len({s.tool for s in secs}) if side == 1 else 1, len(feeds)))
        # restarts: one at each section
        for k in range(1, len(secs)):
            shift = FACE1 if side == 1 else 0.0
            tag = ' - RESTART AT SECTION %d OF %d, %s' % (k + 1, len(secs), secs[k].name.split(' - ')[0].split(',')[0])
            sub = secs[k:]
            sfeeds = {(si - k, it): f for (si, it), f in feeds.items() if si >= k}
            hl = headers(job, side, sub, 0.0, restart=tag)
            ls, _ = emit(hl, sub, side_zero_shift=shift, feeds=sfeeds)
            mins = nc_minutes(ls)
            hl = headers(job, side, sub, mins, restart=tag)
            ls, _ = emit(hl, sub, side_zero_shift=shift, feeds=sfeeds)
            rname = 'side%d_from_section%d.cnc' % (side, k + 1)
            open(os.path.join(nc, 'restart', rname), 'w').write('\n'.join(ls) + '\n')
            rec.setdefault('restarts', []).append(dict(side=side, section=k + 1, file='restart/' + rname,
                                                       zero_shift=shift, minutes=mins))
    json.dump(rec, open(os.path.join(nc, 'build.json'), 'w'), indent=1)
    return rec


def nc_minutes(lines):
    sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', 'block1')))
    import nc_time
    return sum(t for _s, _k, _d, t, _z in nc_time.classify(lines))


def load_feeds(job, side, secs):
    """Simulate the side and slow every feed move whose bite is over CAP (only F words change, as feed_by_load.py)."""
    lines, idx = emit(['x'], secs)
    where = {ln: (si, k) for ln, si, k in idx}
    blk = S.Block(job.W, job.L, job.T, px=0.05)
    if side == 2:
        S.run(blk, 1, emit(['x'], job.side1())[0], measure=False, rub=False)
    recs = S.run(blk, side, lines, measure=True, rub=False)
    feeds = {}
    for r in recs:
        b = S.bite(r)
        if b > CAP and r['line'] in where:
            per_mm = r['removed'] / r['mm']
            f = max(200, int(CAP * r['s'] / per_mm / 10) * 10)
            feeds[where[r['line']]] = min(f, int(r['f']))
    return feeds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stock', nargs=3, type=float, default=[86.0, 124.5, 21.5], metavar=('W', 'L', 'T'))
    ap.add_argument('--faced', type=float, help='thickness measured after side 1')
    ap.add_argument('--at', nargs=2, type=float, metavar=('XL', 'YF'))
    ap.add_argument('--no-check', action='store_true')
    a = ap.parse_args()
    build(a)
    if not a.no_check:
        import subprocess
        r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'pb_check.py')])
        sys.exit(r.returncode)


if __name__ == '__main__':
    main()
