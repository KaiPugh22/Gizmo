"""
The wings' two base plates in 10 mm 6061, faced to 6.95, for the Z1: one setup each, from the top, two files each (A, then
Kai hand-drills the two 2.2 holes, then B). Right and left are different shapes, so separate blanks and programs.
Spec: hardware/cad/wings/docs/cam-brief-2026-12-11.md, section 2. Why each choice: README.md beside this file.

    ~/.local/share/crown-cad/bin/python -I base_nc.py                         # both plates, smallest blanks, check
    ~/.local/share/crown-cad/bin/python -I base_nc.py --side R --stock 60 85 10.04 --mount 10.03

--stock W L T: the blank as measured (X width, Y depth, thickness). --mount: the cut mount's thickness at its foot; the
register pocket is cut that + 0.10 wide.

Read from hardware/cad/wings/step/base_frame.step and step/left/base_frame_L.step on every build (never written).
Program A, T1 then T2:  face 0.1 heavy (adaptive rows), skim to 6.95; the two 4.2 x 2.2 counterbores; T2 spots the 2.2.
  -- STOP: Kai drills the two 2.2 by hand, the plate still taped and clamped (they sit 0.65 from the servo window) --
Program B, T1:          the five 3.4 (helix, pecked) and the 8.5 (pocketed); the register pocket; the servo window
                        (pocketed); the outline channel and its finishing lap; the freeing laps last.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'block1'))
import holes_nc as H                               # noqa: E402  tool_block, end_block, write_program (travel check)
import nc_time                                     # noqa: E402

STEP = os.path.join(GIZMO, 'hardware', 'cad', 'wings', 'step')
SRC = {'R': os.path.join(STEP, 'base_frame.step'), 'L': os.path.join(STEP, 'left', 'base_frame_L.step')}
ROT = {'R': 90.0, 'L': 0.0}                        # deg: the long side along Y (Kai, 2026-12-09)
OUT = os.path.join(HERE, 'nc')
REPORT = HERE                                      # check json and sheet picture; --out moves both (for trying variants)

# ---- the design (asserted against the STEP on every build)
PLATE = 6.95                                       # the plate's thickness: faced from the top, the underside is the stock's
POCKET_D = 0.90                                    # register pocket depth from the plate's top
CB_D, CB_DIA = 2.2, 4.2                            # counterbores for the M2 heads
POCKET_R = WINDOW_R = 1.65                         # their corners: T1 leaves 1.59
MOUNT_CLEAR = 0.10                                 # pocket width = the measured mount + this

# ---- the cutter and the blank
R = 3.175 / 2                                      # T1, Makera single-flute O-flute 3.175 x 12 (aluminium)
T1_FLUTE, T2_FLUTE, STICK = 12.0, 5.4, 20.0
TIP_R, TAN15 = 0.15, math.tan(math.radians(15))    # T2, 30 deg V-bit
STOCK = 0.15                                       # left on walls by the roughing, for one finishing lap
CHANNEL = 1.2                                      # outline channel's second loop: 4.4 wide, chips get out (as the mount)
PAD = 2 * R + STOCK + CHANNEL + 0.05               # outline to the channel's far edge
EDGE = 2.0                                         # every slot this far inside the blank's left and right faces
CLAMP_BAND, CLAMP_CLEAR = 5.0, 3.5                 # clamps within 5 of the front and back edges, cuts 3.5 clear of them
RIM = CLAMP_BAND + CLAMP_CLEAR                     # the unfaced rim at the front and back: the clamps sit on it
THRU_UNDER = 0.5                                   # through cuts end this far under the plate (tape, sacrificial board)
SKIN = 1.0                                         # the outline channel stops this far over the bed
CLAMP_MAX = 8.0                                    # clamps no taller than this over the top: the collet nut passes 9.5 over

# ---- feeds (skill: carvera-z1/docs/feeds-and-speeds.md, T1 aluminium; README "Feeds")
S_CUT, S_FIN = 12000, 12000                        # finishing at F1200 too: rpm up, not down (README)
F_ADAPT, ADAPT_AE, ADAPT_AP = 690, 0.32, 1.9       # T1 aluminium adaptive preset: the facing rows
F_STEPOVER = 200                                   # the facing's 0.32 step at a row end runs into the rim corner
F_SLOT, SLOT_DZ = 500, 0.5                         # slots and pockets, 0.5 a level (as the blades and cam plates were cut)
POCKET_AE = 1.2                                    # pocket rows: 38% of the bit beside a cut row
F_FIN = 1200                                       # finishing laps on walls up to 3 deep, 12000 rpm (Kai: "finish fast")
F_FIN_DEEP = 500                                   # full-depth laps on deeper walls, 12000 rpm: no more load than a 0.5 slot
SKIM_AE, SKIM_DZ = 2.0, 0.1                        # the facing's last 0.1, F1200 at 12000 rpm
F_HELIX, HELIX_PITCH, PECK = 300, 0.1, 1.0         # 3.4 holes and counterbores: house helix, out to clear chips every 1.0
BORE_PITCH = 0.2                                   # 8.5 bore: the helix in its middle, 0.2 a turn
F_DOWN, F_AIR = 200, 600                           # feed down near metal / through air (Z is capped at 600)
FREE_DZ = 0.25                                     # freeing laps: small steps near the cut-out (Kai)
SPOT_DEPTH, F_SPOT = 1.5, 100                      # T2 mark for the 2.2 drill: 1.1 wide
Z_TOOL, Z_TRAV, Z_NEAR = 20.0, 2.0, 1.0            # over the setter after M6 / XY rapids / rapids down to
LOAD_MAX, F_MIN, LOAD_PX = 0.066, 20, 0.025        # per-move feed limit: mm3 a spindle turn (a 0.5 slot), README "Feeds"
LAP_SEG = 0.5                                      # finishing laps posted in pieces no longer than this, so the limit is local
SPREAD = 0.3                                       # a slowed move slows the path this far either side too (corners)
F_CORNER_DEEP, F_CORNER_SHALLOW = 40, 300          # pocket laps round their R 1.65 corners, and SPREAD either side
LEAD_R = 1.0                                       # the outline laps' arc lead-in, from the channel


# =====================================================================================================================
# The parts, read from the STEP
# =====================================================================================================================
def wire_points(w, step=0.02):
    pts = []
    for e in w.order_edges():
        n = max(2, int(e.length / step))
        for k in range(n):
            p = e.position_at(k / n)
            pts.append((p.X, p.Y))
    return np.array(pts)


def rot(p, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    p = np.asarray(p, float)
    return p @ np.array([[c, s], [-s, c]])


def part(side):
    """Everything the programs need from one plate's STEP, in its own frame (z 0 the underside)."""
    from build123d import import_step
    s = import_step(SRC[side])
    bb = s.bounding_box()
    assert abs(bb.min.Z) < 1e-6 and abs(bb.max.Z - PLATE) < 1e-6, bb
    lv = {}
    for f in s.faces():
        n = f.normal_at()
        if abs(n.Z) > 0.99:
            lv.setdefault((round(f.center().Z, 2), n.Z > 0), []).append(f)
    zs = sorted(k[0] for k in lv if k[1])
    assert zs == [4.75, 6.05, 6.95] and len(lv[(4.75, True)]) == 2, sorted(lv)
    assert abs(PLATE - 6.05 - POCKET_D) < 1e-6 and abs(PLATE - 4.75 - CB_D) < 1e-6
    bot = lv[(0.0, False)][0] if (0.0, False) in lv else lv[(-0.0, False)][0]
    outline = wire_points(bot.outer_wire())
    holes, window = dict(h34=[], h85=[], h22=[]), None
    for w in bot.inner_wires():
        es = w.edges()
        if len(es) == 1 and es[0].geom_type.name == 'CIRCLE':
            c, r = es[0].arc_center, es[0].radius
            key = {1.7: 'h34', 4.25: 'h85', 1.1: 'h22'}[round(r, 2)]
            holes[key].append((c.X, c.Y, r))
        else:
            assert window is None
            window = wire_points(w)
    assert (len(holes['h34']), len(holes['h85']), len(holes['h22'])) == (5, 1, 2), holes
    # the servo window: a rounded rectangle, axis-aligned in the STEP
    lo, hi = window.min(0), window.max(0)
    c = (lo + hi) / 2
    a, b = (hi - lo) / 2
    u = np.array([1.0, 0.0]) if a >= b else np.array([0.0, 1.0])
    win = dict(c=c, u=u, a=max(a, b), b=min(a, b), r=WINDOW_R)
    dev = np.abs(rr_sdf(win, window))
    assert dev.max() < 0.02, ('window is not a rounded rectangle', dev.max())
    # counterbores (z 4.75): their arcs
    cbs = []
    for f in lv[(4.75, True)]:
        arc = [e for e in f.outer_wire().edges() if e.geom_type.name == 'CIRCLE'][0]
        assert abs(arc.radius - CB_DIA / 2) < 1e-6
        cbs.append((arc.arc_center.X, arc.arc_center.Y))
    for (x, y) in cbs:
        assert min(math.hypot(x - h[0], y - h[1]) for h in holes['h22']) < 1e-6
    # register pocket (z 6.05): two R 1.65 corners at its closed end, open through the plate's edge
    pf = lv[(6.05, True)][0]
    corners = [(e.arc_center.X, e.arc_center.Y) for e in pf.outer_wire().edges()
               if e.geom_type.name == 'CIRCLE' and abs(e.radius - POCKET_R) < 1e-6]
    assert len(corners) == 2, corners
    c1, c2 = np.array(corners[0]), np.array(corners[1])
    v = (c2 - c1) / np.linalg.norm(c2 - c1)
    un = np.array([v[1], -v[0]])
    mid = (c1 + c2) / 2
    pp = wire_points(pf.outer_wire())
    if ((pp - mid) @ un).mean() < 0:
        un = -un
    width = np.linalg.norm(c2 - c1) + 2 * POCKET_R
    assert abs(width - (10.0 + MOUNT_CLEAR)) < 0.005, width
    u_open = float(((pp - mid) @ un).max())           # the pocket's far end, where it runs out through the edge
    pocket = dict(mid=mid, u=un, v=np.array([-un[1], un[0]]), u_end=-POCKET_R, u_open=u_open, width=width,
                  pts=pp, holes_in=[h for h in holes['h34'] if abs((np.array(h[:2]) - mid) @ un) < u_open + 1])
    ups = []                                          # (z, [wires]) for the simulation's target
    for (z, up), fs in lv.items():
        if up:
            for f in fs:
                ups.append((z, [wire_points(w, 0.05) for w in [f.outer_wire()] + list(f.inner_wires())]))
    from build123d import Face, offset, Kind          # the outline's offsets, exact (round joins, one arc per corner)
    offs = {}
    for k, d in (('fin', R), ('r1', R + STOCK), ('r2', R + STOCK + CHANNEL)):
        fo = offset(Face(bot.outer_wire()), amount=d, kind=Kind.ARC).faces()[0]
        q = wire_points(fo.outer_wire(), 0.01)
        offs[k] = rdp(np.vstack([q, q[:1]]), 0.001)[:-1]
    return dict(side=side, name='right' if side == 'R' else 'left', size=(bb.size.X, bb.size.Y), outline=outline,
                holes=holes, cbs=cbs, win=win, pocket=pocket, ups=ups, vol=s.volume, offs=offs)


def rr_sdf(rr, P):
    """Signed distance to a rounded rectangle (negative inside)."""
    P = np.atleast_2d(P) - rr['c']
    u = rr['u']; v = np.array([-u[1], u[0]])
    q = np.c_[np.abs(P @ u) - (rr['a'] - rr['r']), np.abs(P @ v) - (rr['b'] - rr['r'])]
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - rr['r']


def place(p, stock):
    """Into the blank's frame: turned so the long side is along Y, against the front-left; returns the blank."""
    deg = ROT[p['side']]
    o = rot(p['outline'], deg)
    lo = o.min(0)
    w, l = np.ptp(o, axis=0)
    W0 = math.ceil((w + 2 * (PAD + EDGE)) * 10) / 10
    L0 = math.ceil((l + 2 * (PAD + RIM)) * 10) / 10
    W, L, T = stock if stock else (W0, L0, 10.0)
    assert W >= W0 - 1e-9 and L >= L0 - 1e-9, ('blank too small: needs %.1f x %.1f' % (W0, L0), W, L)
    assert 7.5 <= T <= 10.6, T
    off = np.array([EDGE + PAD, RIM + PAD]) - lo
    f = lambda q: rot(q, deg) + off
    fv = lambda q: rot(q, deg)
    q = dict(p)
    q['outline'] = f(p['outline'])
    q['holes'] = {k: [tuple(f([h[0], h[1]])) + (h[2],) for h in hs] for k, hs in p['holes'].items()}
    q['cbs'] = [tuple(f(c)) for c in p['cbs']]
    q['win'] = dict(p['win'], c=f(p['win']['c']), u=fv(p['win']['u']))
    pk = p['pocket']
    q['pocket'] = dict(pk, mid=f(pk['mid']), u=fv(pk['u']), v=fv(pk['v']), pts=f(pk['pts']))
    q['ups'] = [(z, [f(w) for w in ws]) for z, ws in p['ups']]
    q['offs'] = {k: f(v) for k, v in p['offs'].items()}
    q['blank'] = (W, L, T)
    q['min_blank'] = (W0, L0)
    q['ext'] = (q['outline'].min(0), q['outline'].max(0))
    return q


# =====================================================================================================================
# Offsets (from wing_mount/mount_nc.py)
# =====================================================================================================================
def rdp(P, eps=0.002):
    P = np.asarray(P)
    if len(P) < 3:
        return P
    keep = np.zeros(len(P), bool); keep[0] = keep[-1] = True
    st = [(0, len(P) - 1)]
    while st:
        i, j = st.pop()
        if j <= i + 1:
            continue
        a, b = P[i], P[j]; v = b - a; L = np.linalg.norm(v)
        seg = P[i + 1:j]
        d = np.abs(v[0] * (seg[:, 1] - a[1]) - v[1] * (seg[:, 0] - a[0])) / L if L > 1e-12 else np.linalg.norm(seg - a, axis=1)
        k = int(np.argmax(d))
        if d[k] > eps:
            keep[i + 1 + k] = True
            st += [(i, i + 1 + k), (i + 1 + k, j)]
    return P[keep]


def offset_poly(P, d, side):
    """Closed P offset by d to the right of travel (side=1) or left (-1): segment offsets, round joins, folded points
    dropped (mount_nc.offset_poly, closed only)."""
    from scipy.spatial import cKDTree
    P = np.asarray(P, float)
    Q = np.vstack([P, P[:1]])
    segs = [(a, b) for a, b in zip(Q, Q[1:]) if np.linalg.norm(b - a) > 1e-9]
    nrm = []
    for a, b in segs:
        t = (b - a) / np.linalg.norm(b - a)
        nrm.append(side * np.array([t[1], -t[0]]))
    out = []
    for i, (a, b) in enumerate(segs):
        out += [a + nrm[i] * d, b + nrm[i] * d]
        j = (i + 1) % len(segs)
        t0 = (b - a) / np.linalg.norm(b - a)
        t1 = (segs[j][1] - segs[j][0]) / np.linalg.norm(segs[j][1] - segs[j][0])
        turn = side * (t0[0] * t1[1] - t0[1] * t1[0])
        if turn > 1e-12:
            a0, a1 = math.atan2(nrm[i][1], nrm[i][0]), math.atan2(nrm[j][1], nrm[j][0])
            da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
            for uu in np.linspace(0, 1, max(2, int(abs(da) * d / 0.02) + 2))[1:-1]:
                out.append(b + d * np.array([math.cos(a0 + da * uu), math.sin(a0 + da * uu)]))
    out = np.array(out)
    dense = [out[0]]
    for a, b in zip(out, out[1:]):
        n = max(1, int(np.linalg.norm(b - a) / 0.02))
        dense += list(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    dense = np.array(dense)
    ref = [Q[0]]
    for a, b in zip(Q, Q[1:]):
        n = max(1, int(np.linalg.norm(b - a) / 0.005))
        ref += list(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    dist = cKDTree(np.array(ref)).query(dense)[0]
    dense = dense[dist >= d - 0.004]
    return rdp(np.vstack([dense, dense[:1]]))[:-1]


def area(P):
    return 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])


def outward(P, d):
    """The outline offset d outwards, clockwise: the part on the cutter's right (climb with M3)."""
    P = P[:-1] if np.linalg.norm(P[0] - P[-1]) < 1e-6 else P
    o = offset_poly(P, d, 1 if area(P) > 0 else -1)
    assert abs(area(o)) > abs(area(P))
    return o if area(o) < 0 else o[::-1]


def dense(P, step=0.05):
    Q = np.vstack([P, P[:1]])
    out = [Q[0]]
    for a, b in zip(Q, Q[1:]):
        n = max(1, int(np.linalg.norm(b - a) / step))
        out += list(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    return np.array(out)


def orient_cw(P):
    """Clockwise: the part on the cutter's right (climb with M3)."""
    return P if area(P) < 0 else P[::-1]


def subdiv(P, step=LAP_SEG):
    """The open path P with no piece longer than step."""
    out = [P[0]]
    for a, b in zip(P, P[1:]):
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / step - 1e-9)))
        out += list(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    return np.array(out)


def start_near(loop, q):
    k = int(np.argmin(np.hypot(loop[:, 0] - q[0], loop[:, 1] - q[1])))
    return np.vstack([loop[k:], loop[:k]])


# =====================================================================================================================
# G-code writer (as eye_backplate_alu's G, with the house heights)
# =====================================================================================================================
def f4(v):
    s = '%.4f' % v
    s = s.rstrip('0').rstrip('.') if '.' in s else s
    return '0' if s in ('-0', '') else s


class G:
    def __init__(self):
        self.lines, self.pos, self.feed = [], None, None

    def comment(self, s):
        assert '(' not in s and ')' not in s, s
        self.lines.append('(%s)' % s)

    def _w(self, x, y, z):
        return ''.join(' %s%s' % (k, f4(v)) for k, v in (('X', x), ('Y', y), ('Z', z)) if v is not None)

    def _move(self, x, y, z):
        px, py, pz = self.pos or (None, None, None)
        self.pos = (px if x is None else x, py if y is None else y, pz if z is None else z)

    def _f(self, f):
        if f is not None and f != self.feed:
            self.feed = f
            return ' F%d' % f
        return ''

    def rapid(self, x=None, y=None, z=None):
        self.lines.append('G0' + self._w(x, y, z))
        self._move(x, y, z)

    def line(self, x=None, y=None, z=None, f=None):
        self.lines.append('G1' + self._w(x, y, z) + self._f(f))
        self._move(x, y, z)

    def circle(self, cx, cy, z, f=None):
        """A full turn (CCW: climb inside a hole) from where it stands, ending at z."""
        x, y, _ = self.pos
        self.lines.append('G3 X%s Y%s Z%s I%s J%s%s' % (f4(x), f4(y), f4(z), f4(cx - x), f4(cy - y), self._f(f)))
        self._move(x, y, z)

    def spindle(self, s):
        self.lines.append('S%d M3' % s)

    def tool(self, tn, s, title):
        self.lines += H.tool_block(tn, s, title)
        self.feed = None
        self.rapid(z=Z_TOOL)                          # the spindle comes from the setter at the back right: cross high

    def end_tool(self):
        self.lines += H.end_block()
        self.pos = None

    def go_to(self, x, y):
        if self.pos is None or self.pos[2] is None or self.pos[2] < Z_TRAV - 1e-9:
            self.rapid(z=Z_TRAV)
        self.rapid(x, y)
        self.rapid(z=Z_NEAR)

    def up(self):
        self.rapid(z=Z_TRAV)

    def poly(self, P, z0, z1, f):
        """Along the points P (from the current position), z from z0 to z1 in proportion to the length gone."""
        P = np.asarray(P)
        s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        tot = s_[-1] if s_[-1] > 0 else 1.0
        for q, sv in zip(P[1:], s_[1:]):
            self.line(q[0], q[1], z0 + (z1 - z0) * sv / tot, f=f)


def loop(g, L, z0, z1, f):
    """Once round the closed loop L from its first point, z0 to z1 along it."""
    g.poly(np.vstack([L, L[:1]]), z0, z1, f)


# =====================================================================================================================
# Operations
# =====================================================================================================================
def levels(z_from, z_to, dz):
    n = max(1, int(math.ceil((z_from - z_to) / dz - 1e-9)))
    return [round(z_from - (z_from - z_to) * k / n, 4) for k in range(1, n + 1)]


def facing_op(g, p, zt):
    """Rows along Y, stepping +X from the open left face: every row takes ADAPT_AE beside the last (never a slot),
    between the front and back rims; then the skim. README "Facing"."""
    W, L, T = p['blank']
    lo, hi = p['ext']
    y0, y1 = RIM + R, max(RIM, min(L - RIM, hi[1] + PAD)) - R
    open_right = W - (hi[0] + PAD + EDGE) < 1.0       # a smallest blank: run off the right face, leave no fin there
    x_end = W + 0.2 if open_right else hi[0] + PAD + EDGE
    heavy = levels(0.0, zt + SKIM_DZ, ADAPT_AP)

    def rows(step):
        xs, x = [], -R + step
        while True:
            xs.append(min(x, x_end - R) if not open_right else x)
            if xs[-1] >= x_end - R - 1e-9:
                break
            x += step
        return xs

    for k, (zl, step, f, s, what) in enumerate([(z, ADAPT_AE, F_ADAPT, S_CUT, 'heavy level %d of %d to Z%.3f'
                                                 % (i + 1, len(heavy), z)) for i, z in enumerate(heavy)] +
                                                [(zt, SKIM_AE, F_FIN, S_FIN, 'skim to the plate top, Z%.3f' % zt)]):
        xs = rows(step)
        g.comment('Facing - %s: %d rows along Y, %.2f apart, F%d, %d rpm%s'
                  % (what, len(xs), step, f, s, ' - lubricant on the top first' if k == 0 else ''))
        if s != S_CUT:
            g.spindle(s)
        g.go_to(-R - 0.5, y0)                        # beside the blank's left face, in air
        g.line(z=zl, f=F_AIR)
        up = True
        for i, x in enumerate(xs):
            g.line(x, y0 if up else y1, f=F_STEPOVER if (i and step == ADAPT_AE) else f)   # the step into the rim corner
            g.line(x, y1 if up else y0, f=f)
            up = not up
        g.up()
    g.spindle(S_CUT)
    return dict(levels=heavy + [zt], x_end=x_end, y=(y0 - R, y1 + R), open_right=open_right)


def helix_hole(g, x, y, d, z_start, z_bot, peck=None, title=''):
    """T1 helix (CCW, climb) on the hole's own size, HELIX_PITCH a turn at F_HELIX, a full turn at the bottom. With peck,
    back to the middle and out of the hole every peck mm to clear the chips, then back down at a feed."""
    hr = d / 2 - R
    assert hr > 0.05
    g.comment('%s - %.1f, helix r %.4f, %.2f a turn at F%d, Z%.3f to Z%.3f%s'
              % (title, d, hr, HELIX_PITCH, F_HELIX, z_start, z_bot, ', out every %.1f' % peck if peck else ''))
    g.go_to(x + hr, y)
    g.line(z=z_start + 0.5, f=F_AIR)
    z, z_peck = z_start + 0.5, z_start - (peck or 1e9)
    while z > z_bot + 1e-9:
        z = max(z_bot, z - HELIX_PITCH)
        g.circle(x, y, z, F_HELIX)
        if peck and z <= z_peck + 1e-9 and z > z_bot + 1e-9:
            g.line(x, y, f=F_HELIX)
            g.rapid(z=z_start + 1.0)                 # straight up the middle of the cut hole
            g.line(z=z + 0.2, f=F_AIR)
            g.line(x + hr, y, z, f=F_HELIX)
            z_peck -= peck
    g.circle(x, y, z_bot, F_HELIX)
    g.line(x, y, f=F_HELIX)
    g.up()


def bore_op(g, x, y, d, zt, z_thru):
    """The 8.5 pocketed (Kai, 2026-12-11: no slugs): each level a helix in the middle, then climb circles out, 0.15 left;
    then one finishing lap at full depth."""
    rf = d / 2 - R
    rings = [0.6]
    while rings[-1] < rf - STOCK - 1e-9:
        rings.append(min(rf - STOCK, rings[-1] + POCKET_AE))
    lv = levels(zt, z_thru, SLOT_DZ)
    g.comment('8.5 bore, pocketed - %d levels of %.2f, a %.1f helix then circles at r %s, F%d; %.2f left, then one lap at '
              'r %.4f, F%d, %d rpm' % (len(lv), SLOT_DZ, rings[0], '/'.join('%.2f' % r for r in rings[1:]), F_SLOT,
                                      STOCK, rf, F_FIN_DEEP, S_CUT))
    g.go_to(x + rings[0], y)
    z = zt + 0.5
    g.line(z=z, f=F_AIR)
    for zl in lv:
        g.line(x + rings[0], y, f=F_SLOT)
        while z > zl + 1e-9:
            z = max(zl, z - BORE_PITCH)
            g.circle(x, y, z, F_SLOT)
        g.circle(x, y, zl)
        for r in rings[1:]:
            g.line(x + r, y, f=F_HELIX)                 # the step out is a short slot: half feed
            g.circle(x, y, zl, F_SLOT)
        g.line(x + rings[0], y, f=F_SLOT)
    g.line(x + rf, y, z_thru, f=F_FIN_DEEP)
    g.circle(x, y, z_thru, F_FIN_DEEP)
    g.line(x, y, f=F_FIN_DEEP)
    g.up()


def rr_pocket(g, rr, u_lo, u_hi, z_top, z_bot, title, deep_fin):
    """A rounded-rectangle pocket from local u_lo (closed end wall) to u_hi (tool-centre end, open past the part; None:
    closed at +a), across +-b: rows along u, POCKET_AE apart, zigzag, each level ramped in along the first row; then one
    finishing lap on its walls at full depth, climb (CCW: the wall on the cutter's right). README "Pockets"."""
    c, u = rr['c'], rr['u']
    v = np.array([-u[1], u[0]])
    b, r = rr['b'], rr['r']
    assert r <= R + STOCK + 1e-9                     # the rough's inset is a sharp rectangle
    vm = b - R - STOCK
    n = max(2, int(math.ceil(2 * vm / POCKET_AE - 1e-9)) + 1)
    vs = np.linspace(-vm, vm, n)
    ua = u_lo + R + STOCK
    closed_hi = u_hi is None
    ub = (rr['a'] - R - STOCK) if closed_hi else u_hi
    P = lambda uu, vv: c + uu * u + vv * v
    lv = levels(z_top, z_bot, SLOT_DZ)
    g.comment('%s - %d levels of %.2f to Z%.3f, %d rows %.2f apart along it, F%d, %.2f left on the walls'
              % (title, len(lv), SLOT_DZ, z_bot, n, vs[1] - vs[0], F_SLOT, STOCK))
    g.go_to(*P(ub, vs[0]))
    z = z_top + 0.5
    g.line(z=z, f=F_AIR)
    for zl in lv:
        g.poly([P(ub, vs[0]), P(ua, vs[0])], z, zl, F_SLOT)     # ramp in along the first row
        g.line(*P(ub, vs[0]), f=F_SLOT)                         # and back along it at the level
        at_hi = True
        for vv in vs[1:]:
            g.line(*P(ub if at_hi else ua, vv), f=F_SLOT)
            g.line(*P(ua if at_hi else ub, vv), f=F_SLOT)
            at_hi = not at_hi
        if not at_hi:
            g.line(*P(ub, vs[-1]), f=F_SLOT)
        g.line(*P(ub, vs[0]), f=F_SLOT)                         # back along the cleared end to the first row
        z = zl
    g.up()
    # finishing lap: tool centre R in from every wall, corner arcs of r - R round the corner centres, CCW
    rc, vf, cu_lo = r - R, b - R, u_lo + r
    corner = lambda cu, cv, a0, a1: [P(cu + rc * math.cos(t), cv + rc * math.sin(t)) for t in np.linspace(a0, a1, 6)]
    if closed_hi:
        cu_hi = rr['a'] - r
        path = ([P(0.0, -vf)] + corner(cu_hi, -(b - r), -math.pi / 2, 0.0) + corner(cu_hi, b - r, 0.0, math.pi / 2) +
                corner(cu_lo, b - r, math.pi / 2, math.pi) + corner(cu_lo, -(b - r), math.pi, 1.5 * math.pi) + [P(0.0, -vf)])
        lead_in, lead_out = P(0.0, -vf + STOCK + 0.3), P(0.0, -vf + STOCK + 0.3)
    else:
        path = ([P(u_hi, vf)] + corner(cu_lo, b - r, math.pi / 2, math.pi) +
                corner(cu_lo, -(b - r), math.pi, 1.5 * math.pi) + [P(u_hi, -vf)])
        lead_in, lead_out = P(u_hi, vf - STOCK - 0.3), P(u_hi, -vf + STOCK + 0.3)
    path = np.array(path)
    deep = (z_top - z_bot) > 3.0
    ff, sf = (F_FIN_DEEP, S_CUT) if deep else (F_FIN, S_FIN)
    fc = F_CORNER_DEEP if deep else F_CORNER_SHALLOW
    from scipy.spatial import cKDTree
    arcs = np.array([P(cu_, cv_) for cu_ in ([cu_lo] + ([rr['a'] - r] if closed_hi else []))
                     for cv_ in (b - r, -(b - r))])                 # the corner centres
    g.comment('%s - one finishing lap on its walls at Z%.3f, climb, F%d, %d rpm, F%d round the corners'
              % (title, z_bot, ff, sf, fc))
    if sf != S_CUT:
        g.spindle(sf)
    g.go_to(*lead_in)
    g.line(z=z_top + 0.5, f=F_AIR)
    g.line(z=z_bot, f=F_DOWN)                         # straight down inside the cleared pocket, 0.3 off the rough wall
    g.line(*path[0], f=ff)
    Q = subdiv(path, 0.1)
    slow = cKDTree(arcs).query(Q)[0] < rc + SPREAD + 1e-6          # on a corner arc or within SPREAD of one
    for k in range(1, len(Q)):
        g.line(Q[k][0], Q[k][1], z_bot, f=fc if (slow[k] or slow[k - 1]) else ff)
    g.line(*lead_out, f=ff)
    g.up()
    if sf != S_CUT:
        g.spindle(S_CUT)


def outline_op(g, p, zt, z_skin, z_thru):
    """mount_nc's outline: a 4.4 channel, 0.5 a level, F500; one finishing lap to the skin; then the freeing laps, 0.25
    a step at the finished size, to THRU_UNDER under the plate. The offsets are exact (build123d, round joins); both laps
    start halfway along the longest straight, on an arc from the channel. README "Outline"."""
    o = p['outline']
    fp, r1, r2 = (orient_cw(p['offs'][k]) for k in ('fin', 'r1', 'r2'))
    seg = np.linalg.norm(np.roll(fp, -1, axis=0) - fp, axis=1)
    k = int(np.argmax(seg))
    assert seg[k] > 4 * LEAD_R, seg[k]
    a_, b_ = fp[k], fp[(k + 1) % len(fp)]
    S0 = (a_ + b_) / 2
    t = (b_ - a_) / np.linalg.norm(b_ - a_)
    n = np.array([-t[1], t[0]])                       # away from the part (it is on the cutter's right)
    assert not inside(o, (S0 + 0.5 * n)[None])[0] and inside(o, (S0 - (R + 0.5) * n)[None])[0]
    fp = np.vstack([S0, fp[k + 1:], fp[:k + 1]])
    C = S0 + LEAD_R * n
    th = np.linspace(0, math.pi / 2, 9)
    lead_in = np.array([C + LEAD_R * (-math.cos(x) * t - math.sin(x) * n) for x in th])     # channel -> S0, tangent
    lead_out = np.array([C + LEAD_R * (-math.cos(x) * n + math.sin(x) * t) for x in th])    # S0 -> channel
    r1 = start_near(r1, S0 + STOCK * n)
    r2 = start_near(r2, r1[0])
    lv = levels(zt, z_skin, SLOT_DZ)
    g.comment('Outline channel, 4.4 wide, %d levels of %.2f to Z%.3f, %.1f over the bed, F%d, %.2f left'
              % (len(lv), SLOT_DZ, z_skin, SKIN, F_SLOT, STOCK))
    g.go_to(*r1[0])
    z = zt + 0.5
    g.line(z=z, f=F_AIR)
    for zl in lv:
        loop(g, r1, z, zl, F_SLOT)                      # ramp down once round the inner loop
        loop(g, r1, zl, zl, F_SLOT)
        g.line(*r2[0], f=F_SLOT)
        loop(g, r2, zl, zl, F_SLOT)
        g.line(*r1[0], f=F_SLOT)
        z = zl
    g.up()
    g.comment('Outline finishing lap at Z%.3f, climb, F%d, %d rpm, slower where a corner takes more, while the skin still '
              'holds it; in and out on an arc from the channel' % (z_skin, F_FIN_DEEP, S_CUT))
    g.go_to(*lead_in[0])
    g.line(z=zt + 0.5, f=F_AIR)
    g.line(z=z_skin, f=F_DOWN)                        # down in the cleared channel, 1.0 off the finished wall
    g.poly(lead_in, z_skin, z_skin, F_FIN_DEEP)
    g.poly(subdiv(np.vstack([fp, fp[:1]])), z_skin, z_skin, F_FIN_DEEP)
    g.poly(lead_out, z_skin, z_skin, F_FIN_DEEP)
    g.up()
    free = levels(z_skin, z_thru, FREE_DZ)
    g.comment('Freeing LAST - %d laps of %.2f at the finished size to Z%.3f, F%d' % (len(free), FREE_DZ, z_thru, F_SLOT))
    g.go_to(*lead_in[0])
    g.line(z=zt + 0.5, f=F_AIR)
    g.line(z=z_skin, f=F_DOWN)
    g.poly(lead_in, z_skin, z_skin, F_SLOT)
    z = z_skin
    for zl in free:
        loop(g, fp, z, zl, F_SLOT)
        z = zl
    loop(g, fp, z_thru, z_thru, F_SLOT)
    g.up()                                            # straight up in its own kerf: the skin outside is still there
    return dict(fin=fp, r1=r1, r2=r2)


def pocket_rr(p, mount):
    """The register pocket as a rounded rectangle in the blank's frame, its width the measured mount + 0.10, centred on
    the STEP's pocket; its open end's tool centre 0.6 past where the STEP's pocket meets the plate's edge."""
    pk = p['pocket']
    b = (mount + MOUNT_CLEAR) / 2
    return dict(c=pk['mid'], u=pk['u'], a=1e3, b=b, r=POCKET_R), pk['u_end'], pk['u_open'] + 0.6


def heights(p):
    W, L, T = p['blank']
    return dict(zt=round(-(T - PLATE), 4), z_cb=round(-(T - PLATE) - CB_D, 4), z_pk=round(-(T - PLATE) - POCKET_D, 4),
                z_skin=round(-T + SKIN, 4), z_thru=round(-T - THRU_UNDER, 4))


def header(p, which, tools, order, after, mount, minutes, extra=(), open_right=True):
    W, L, T = p['blank']
    h = heights(p)
    lines = [
        '(WING BASE PLATE %s - PROGRAM %s of 2 - %s - 10 mm 6061 blank %.1f x %.1f x %.2f, X x Y, long side along Y - '
        'ONE SETUP, TOP UP: the underside is the stock\'s own face - %s)' % (p['name'].upper(), which, order[0], W, L, T, tools),
        '(Z0 = THE TOP OF THE BLANK AS IT COMES - it stays on the clamp rims at the front and back. XY0 = THE BLANK\'S '
        'FRONT-LEFT CORNER. %s)' % ('Zero both here' if which == 'A' else 'Same zero as program A: do not move the plate. '
                                    'After a power cut re-zero Z on a rim and XY on the corner'),
        '(BLANK %.1f x %.1f x %.2f: faced to the plate\'s 6.95, its top at Z%.3f; through cuts end at Z%.3f. MEASURE THE '
        'THICKNESS FIRST: if it is not %.2f within 0.02, rebuild with base_nc.py --side %s --stock W L T)'
        % (W, L, T, h['zt'], h['z_thru'], T, p['side']),
        '(HOLD: tape under the whole blank, on a flat sacrificial board, pressed down; clamps only on the front and back '
        'rims, within %.0f of the edge, no taller than %.0f over the top - the collet nut passes %.1f over it at the deepest '
        'cut. Nothing against the %s: the facing runs off %s)'
        % (CLAMP_BAND, CLAMP_MAX, STICK + h['z_thru'], 'left and right faces' if open_right else 'left face',
           'them' if open_right else 'it'),
        '(ORDER: %s)' % order[1],
    ] + ['(%s)' % e for e in extra] + [
        '(%s)' % after,
        '(LUBRICANT: cutting fluid or WD-40 brushed on before each feature%s; air blast on, M7)'
        % (', more on the facing' if which == 'A' else ''),
        '(TIME: about %.0f min with the tool changes. Picture: hardware/cnc/wing_base/sheet_base_%s.png. %s '
        'README: hardware/cnc/wing_base/README.md)'
        % (minutes, p['side'], 'First file: then STOP, hand-drill the two 2.2, then program B.' if which == 'A' else
           'Last file: runs after program A and the hand-drilled 2.2.'),
    ]
    for t in lines:
        assert t.count('(') == 1 and t.count(')') == 1, t
    return lines


def build(p, mount):
    W, L, T = p['blank']
    h = heights(p)
    zt = h['zt']
    tag = '' if (abs(T - 10.0) < 1e-9 and (W, L) == p['min_blank'] and abs(mount - 10.0) < 1e-9) else \
        '_stock%gx%gx%.2f_mount%.2f' % (W, L, T, mount)
    progA = os.path.join(OUT, 'base_%s_A_face_counterbores_spots_T1_T2%s.cnc' % (p['side'], tag))
    progB = os.path.join(OUT, 'base_%s_B_holes_pocket_window_outline_T1%s.cnc' % (p['side'], tag))
    info = {}
    # ---------------------------------------------------------------- A
    g = G()
    g.tool(1, S_CUT, 'T1 - Makera single-flute O-flute 3.175 x 12, aluminium: facing, counterbores')
    info['facing'] = facing_op(g, p, zt)
    cbs = sorted(p['cbs'], key=lambda c: c[1])
    for i, (x, y) in enumerate(cbs):
        helix_hole(g, x, y, CB_DIA, zt, h['z_cb'], title='Counterbore %d of 2 for an M2 head, %.1f deep' % (i + 1, CB_D))
    g.end_tool()
    g.tool(2, S_CUT, 'T2 - 30 deg V-bit, 0.3 tip: the two 2.2 marks at the counterbore floors, %.1f deep' % SPOT_DEPTH)
    for x, y in cbs:
        g.comment('Mark for the 2.2, drilled by hand after this file')
        g.go_to(x, y)
        g.line(z=h['z_cb'] + 0.5, f=F_AIR)
        g.line(z=h['z_cb'] - SPOT_DEPTH, f=F_SPOT)
        g.rapid(z=Z_TRAV)
    g.end_tool()
    bodyA = ['G90 G94', 'G17', 'G21'] + g.lines + ['G28', 'M30']
    # ---------------------------------------------------------------- B
    g = G()
    g.tool(1, S_CUT, 'T1 - Makera single-flute O-flute 3.175 x 12, aluminium: holes, pocket, window, outline LAST')
    hs = [(x, y, 3.4) for x, y, r in p['holes']['h34']]
    order, here = [], np.array([0.0, 0.0])
    while hs:
        k = int(np.argmin([math.hypot(x - here[0], y - here[1]) for x, y, _ in hs]))
        order.append(hs.pop(k)); here = np.array(order[-1][:2])
    for i, (x, y, d) in enumerate(order):
        helix_hole(g, x, y, d, zt, h['z_thru'], peck=PECK, title='3.4 hole %d of 5' % (i + 1))
    bx, by, br = p['holes']['h85'][0]
    bore_op(g, bx, by, 2 * br, zt, h['z_thru'])
    rr, u_lo, u_hi = pocket_rr(p, mount)
    rr_pocket(g, rr, u_lo, u_hi, zt, h['z_pk'], 'Register pocket, %.2f wide = mount %.2f + %.2f, %.2f deep, open through the '
              'plate\'s inboard edge' % (mount + MOUNT_CLEAR, mount, MOUNT_CLEAR, POCKET_D), deep_fin=False)
    wn = p['win']
    rr_pocket(g, dict(wn), -wn['a'], None, zt, h['z_thru'], 'Servo window %.1f x %.1f, R %.2f corners, pocketed through'
              % (2 * wn['a'], 2 * wn['b'], wn['r']), deep_fin=True)
    info['outline'] = outline_op(g, p, zt, h['z_skin'], h['z_thru'])
    g.end_tool()
    bodyB = ['G90 G94', 'G17', 'G21'] + g.lines + ['G28', 'M30']
    (bodyA, bodyB), info['slowed'] = limit_feeds([bodyA, bodyB], W, L, T)
    H.Z_BOTTOM = h['z_thru'] - 0.05
    os.makedirs(OUT, exist_ok=True)
    mins = {}
    import tempfile
    with tempfile.TemporaryDirectory() as td:                       # the times go in the headers
        for k, body, n in (('A', bodyA, 2), ('B', bodyB, 1)):
            tmp = os.path.join(td, '%s.cnc' % k)
            open(tmp, 'w').write('\n'.join(body))
            mins[k] = times(tmp, n)
    info['times'] = mins
    mins = {k: v[1] for k, v in mins.items()}
    fo = info['facing']['open_right']
    hA = header(p, 'A', 'TOOLS T1, T2: 2 tool loads', (
        'FACE, COUNTERBORES, SPOTS',
        'T1 faces 0.1 heavy in %d adaptive levels, rows along Y off the left face, then skims to Z%.3f; T1 the two %.1f x %.1f '
        'counterbores; T2 marks the two 2.2 at their floors' % (len(info['facing']['levels']) - 1, zt, CB_DIA, CB_D)),
        'STOP AFTER THIS FILE - BEFORE: nothing. AFTER: hand-drill both 2.2 through at the T2 marks, about 4.8 deep, with the '
        'plate still taped and clamped; blow the chips out; do not move the plate. They sit 0.65 from the servo window, so '
        'they are drilled now, while metal still backs that wall: program B cuts the window', mount, mins['A'], open_right=fo)
    hB = header(p, 'B', 'TOOL T1: 1 tool load', (
        'HOLES, POCKET, WINDOW, OUTLINE',
        'RUN ONLY AFTER PROGRAM A AND THE TWO HAND-DRILLED 2.2. T1: the five 3.4 on a helix, out every 1.0 to clear chips; '
        'the 8.5 pocketed; the register pocket; the servo window pocketed through; the outline channel and its finishing '
        'lap; the freeing laps LAST, 0.25 a step to Z%.3f' % h['z_thru']),
        'AFTER: before lifting, check the window, the 8.5 and the outline are through all round - Z0 must be good to 0.3, '
        'through cuts end %.1f under the plate; lift the plate off the tape; deburr every edge, the window\'s and the 0.65 '
        'walls by the 2.2 holes gently' % THRU_UNDER,
        mount, mins['B'], open_right=fo,
        extra=['REGISTER POCKET %.2f WIDE for a mount measured %.2f at its foot - cut the mount first and measure it: if it is '
               'not %.2f, rebuild with --mount <mm>' % (mount + MOUNT_CLEAR, mount, mount),
               'DEPTH: the window, outline and holes go %.1f a level, %.2f deep at most. The blade and cam plates proved %.1f '
               'levels in 2 mm plate, not this depth: listen to the first window levels, and turn the feed override down if '
               'it chatters. Corners and the facing ends are slowed automatically: a low F on short moves is meant'
               % (SLOT_DZ, -(h['z_thru'] - h['zt']), SLOT_DZ)])
    H.write_program(progA, hA + bodyA, W, L)
    H.write_program(progB, hB + bodyB, W, L)
    return progA, progB, info


# =====================================================================================================================
# Simulation of the posted files and the checks
# =====================================================================================================================
NUM = r'([-+]?(?:\d+\.?\d*|\.\d+))'


def segments(path, off=(0.0, 0.0, 0.0), with_line=False):
    """(tool, mode, p0, p1, feed, rpm, section) per straight piece of the posted program; arcs split into chords of at
    most 0.1 (sagitta under 0.002 on these radii), full circles where start and end coincide, as the controller does."""
    import re
    out, tool, mode, pos, feed, rpm, sec = [], None, 0, None, None, None, ''
    dx, dy, dz = off
    src = open(path).read().splitlines() if isinstance(path, str) else path
    for li, raw in enumerate(src):
        st = raw.strip()
        if st.startswith('(') and st.endswith(')'):
            sec = st[1:-1][:70]
        s = re.sub(r'\(.*?\)', '', raw).strip().upper()
        m = re.search(r'T(\d+)M6', s)
        if m:
            tool, pos = int(m.group(1)), None
            continue
        m = re.search(r'\bS(\d+)', s)
        if m:
            rpm = int(m.group(1))
        m = re.search(r'F' + NUM, s)
        if m:
            feed = float(m.group(1))
        for gg in re.findall(r'\bG(\d+)', s):
            if int(gg) in (0, 1, 2, 3):
                mode = int(gg)
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZIJ])' + NUM, s))
        if not any(k in w for k in 'XYZ') or s.startswith('G28'):
            continue
        p0 = pos if pos is not None else (w.get('X', 0.0) + dx, w.get('Y', 0.0) + dy, w.get('Z', Z_TOOL) + dz)
        p1 = (w['X'] + dx if 'X' in w else p0[0], w['Y'] + dy if 'Y' in w else p0[1], w['Z'] + dz if 'Z' in w else p0[2])
        if mode in (2, 3) and ('I' in w or 'J' in w):
            cx, cy = p0[0] + w.get('I', 0.0), p0[1] + w.get('J', 0.0)
            r = math.hypot(p0[0] - cx, p0[1] - cy)
            a0, a1 = math.atan2(p0[1] - cy, p0[0] - cx), math.atan2(p1[1] - cy, p1[0] - cx)
            sw = (a1 - a0) % (2 * math.pi) if mode == 3 else -((a0 - a1) % (2 * math.pi))
            if abs(sw) < 1e-9:
                sw = 2 * math.pi if mode == 3 else -2 * math.pi
            n = max(4, int(abs(sw) * r / 0.1) + 1)
            t = np.linspace(0, 1, n + 1)
            pts = np.c_[cx + r * np.cos(a0 + sw * t), cy + r * np.sin(a0 + sw * t), p0[2] + (p1[2] - p0[2]) * t]
            for a, b in zip(pts, pts[1:]):
                out.append((tool, 1, a, b, feed, rpm, sec) + ((li,) if with_line else ()))
        else:
            out.append((tool, mode, np.array(p0), np.array(p1), feed, rpm, sec) + ((li,) if with_line else ()))
        pos = p1
    return out


def move_loads(S, lines, sink=None):
    """Sweep one program's T1 and T2 moves over the height map S; per posted line (index): [metal mm3, 3D length, F, S,
    section] for T1 feed moves that cut. No averaging between moves."""
    acc = {}
    for tool, mode, a, b, f, s_, sec, li in segments(lines, with_line=True):
        if mode == 0 or (a[2] > 0.5 and b[2] > 0.5):
            continue
        if tool == 2:
            si, sj, m, z = S.cone(a, b)
            S.top[si, sj] = np.minimum(S.top[si, sj], z)
            continue
        si, sj, m, z = S.flat(a, b, R)
        if not m.any():
            continue
        old = S.top[si, sj]
        new = np.minimum(old, z)
        vol = float((np.maximum(old, -S.T) - np.maximum(new, -S.T)).clip(0).sum()) * S.px ** 2
        S.top[si, sj] = new
        A = acc.setdefault(li, [0.0, 0.0, f, s_, sec])
        A[0] += vol
        A[1] += float(np.linalg.norm(b - a))
    return acc


def per_turn(A):
    vol, ln, f, s_ = A[:4]
    return vol / (ln / f * s_) if ln > 1e-9 and vol > 0 else 0.0


def limit_feeds(bodies, W, L, T):
    """README "Feeds": every T1 move is slowed until it takes no more than LOAD_MAX mm3 a spindle turn, from a LOAD_PX
    height map of the programs in order (the metal a move takes does not depend on its feed). Returns the bodies and
    the lines changed."""
    import re
    S = Sim(W, L, T, px=LOAD_PX)
    out, changed = [], []
    for bi, lines in enumerate(bodies):
        newf, segs = {}, {}
        loads = move_loads(S, lines)
        for li, A in loads.items():
            lt = per_turn(A)
            if lt > LOAD_MAX:
                nf = max(F_MIN, int(A[2] * LOAD_MAX / lt / 10) * 10)
                if nf < A[2]:
                    newf[li] = nf
                    changed.append(dict(program='AB'[bi], line=li, section=A[4][:60], F=int(A[2]), to=nf, was=round(lt, 3)))
        # SPREAD: along the path (feed moves in a row, no rapid between), each slowed move slows its neighbours within
        # SPREAD too, so a corner is entered and left slowly and the map's grain doesn't decide it
        runs, cur, sdist = [], [], 0.0
        for tool, mode, a, b, f, s_, sec, li in segments(lines, with_line=True):
            if mode == 0 or tool != 1:
                if cur:
                    runs.append(cur)
                cur = []
                continue
            sdist += float(np.linalg.norm(b - a))
            if cur and cur[-1][0] == li:
                cur[-1][2] = sdist
            else:
                cur.append([li, sdist - float(np.linalg.norm(b - a)), sdist, f])
        if cur:
            runs.append(cur)
        spread = {}
        for run_ in runs:
            slow = [(s0, s1, newf[li]) for li, s0, s1, f in run_ if li in newf]
            if not slow:
                continue
            for li, s0, s1, f in run_:
                near = [nf for a0, a1, nf in slow if a0 - SPREAD <= s1 and a1 + SPREAD >= s0]
                if near and min(near) < newf.get(li, f):
                    spread[li] = min(near)
        newf.update(spread)
        res, mode, fmod, femit = [], None, None, None
        for i, ln in enumerate(lines):
            st = ln.strip()
            if not st or st.startswith('('):
                res.append(ln)
                continue
            if re.search(r'T\d+M6', st):
                femit = None
            m = re.search(r'F' + NUM, st)
            if m:
                fmod = float(m.group(1))
            for gg in re.findall(r'\bG(\d+)', st):
                if int(gg) in (0, 1, 2, 3):
                    mode = int(gg)
            if mode in (1, 2, 3) and re.search(r'[XYZ]' + NUM, st) and not st.startswith('G28'):
                eff = newf.get(i, fmod)
                body = re.sub(r'\s*F' + NUM, '', ln)
                if eff != femit:
                    body += ' F%d' % eff
                    femit = eff
                res.append(body)
            else:
                res.append(ln)
        out.append(res)
    return out, changed


class Sim:
    def __init__(self, W, L, T, px=0.05, margin=4.0):
        self.px, self.T, self.x0, self.y0 = px, T, -margin, -margin
        self.nx, self.ny = int((W + 2 * margin) / px) + 1, int((L + 2 * margin) / px) + 1
        X = self.x0 + np.arange(self.nx) * px
        Y = self.y0 + np.arange(self.ny) * px
        self.X, self.Y = np.meshgrid(X, Y, indexing='ij')
        inb = (self.X >= 0) & (self.X <= W) & (self.Y >= 0) & (self.Y <= L)
        self.top = np.where(inb, 0.0, -T - 5.0)
        self.inb = inb

    def window(self, a, b, r):
        i0 = max(0, int((min(a[0], b[0]) - r - self.x0) / self.px) - 1)
        i1 = min(self.nx, int((max(a[0], b[0]) + r - self.x0) / self.px) + 2)
        j0 = max(0, int((min(a[1], b[1]) - r - self.y0) / self.px) - 1)
        j1 = min(self.ny, int((max(a[1], b[1]) + r - self.y0) / self.px) + 2)
        return slice(i0, i1), slice(j0, j1)

    def flat(self, a, b, r):
        """Lowest tool-tip z over each cell for a flat cutter of radius r moving a -> b (z linear): exact."""
        si, sj = self.window(a, b, r)
        X, Y = self.X[si, sj], self.Y[si, sj]
        d = b[:2] - a[:2]
        L2 = float(d @ d)
        if L2 < 1e-12:
            m = (X - a[0]) ** 2 + (Y - a[1]) ** 2 <= r * r
            return si, sj, m, np.where(m, min(a[2], b[2]), np.inf)
        t0 = ((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / L2
        px_ = X - a[0] - t0 * d[0]; py_ = Y - a[1] - t0 * d[1]
        p2 = px_ * px_ + py_ * py_
        hh = np.sqrt(np.maximum(r * r - p2, 0)) / math.sqrt(L2)
        ta, tb = np.clip(t0 - hh, 0, 1), np.clip(t0 + hh, 0, 1)
        m = (p2 <= r * r) & (t0 - hh <= 1) & (t0 + hh >= 0)
        za, zb = a[2] + (b[2] - a[2]) * ta, a[2] + (b[2] - a[2]) * tb
        return si, sj, m, np.where(m, np.minimum(za, zb), np.inf)

    def cone(self, a, b):
        """T2: only straight down or up at one XY (asserted by the caller): the cone at the lowest point."""
        z = min(a[2], b[2])
        si, sj = self.window(a, a, R)
        X, Y = self.X[si, sj], self.Y[si, sj]
        rr_ = np.hypot(X - a[0], Y - a[1])
        m = rr_ <= R
        return si, sj, m, np.where(m, z + np.maximum(rr_ - TIP_R, 0) / TAN15, np.inf)


def target(p, mount):
    """The finished plate's top in program Z on the grid (-inf where there is no metal), from the STEP's up faces, the
    register pocket taken as cut for this mount; and the masks of each through feature."""
    W, L, T = p['blank']
    S = Sim(W, L, T)
    P = np.c_[S.X.ravel(), S.Y.ravel()]
    tz = np.full(S.X.shape, -np.inf)
    for z, ws in p['ups']:
        m = np.zeros(len(P), bool)
        for w in ws:
            m ^= inside(w, P)
        tz = np.where(m.reshape(S.X.shape), np.maximum(tz, z - T), tz)
    part = inside(p['outline'], P).reshape(S.X.shape)
    feats = {}
    for i, (x, y, r) in enumerate(p['holes']['h34']):
        feats['3.4 hole %d' % (i + 1)] = np.hypot(S.X - x, S.Y - y) < r
    x, y, r = p['holes']['h85'][0]
    feats['8.5 bore'] = np.hypot(S.X - x, S.Y - y) < r
    feats['servo window'] = (rr_sdf(p['win'], P) < 0).reshape(S.X.shape)
    hand = np.zeros(S.X.shape, bool)
    for x, y, r in p['holes']['h22']:
        hand |= np.hypot(S.X - x, S.Y - y) < r
    # the pocket as cut for the measured mount (identical to the STEP's at 10.00)
    rr, u_lo, u_hi = pocket_rr(p, mount)
    rel = P - rr['c']
    uu, vv = rel @ rr['u'], rel @ np.array([-rr['u'][1], rr['u'][0]])
    inpk = (uu >= u_lo) & (np.abs(vv) <= rr['b'])
    cu, cv = u_lo + POCKET_R, rr['b'] - POCKET_R
    inpk &= ~((uu < cu) & (np.abs(vv) > cv) & (np.hypot(uu - cu, np.abs(vv) - cv) > POCKET_R))
    inpk = inpk.reshape(S.X.shape) & part
    solid = np.isfinite(tz)
    step_pk = solid & (np.abs(tz - (6.05 - T)) < 1e-6)
    cam_pk = inpk & solid
    xor = int((step_pk ^ cam_pk).sum())
    tz = np.where(cam_pk & (tz > 6.05 - T), 6.05 - T, tz)          # a wider pocket takes the top there
    tz = np.where(step_pk & ~cam_pk, PLATE - T, tz)                # a narrower one leaves it
    return S, tz, part, feats, hand, dict(step_pocket_cells=int(step_pk.sum()), cam_pocket_cells=int(cam_pk.sum()),
                                          xor_cells=xor)


def inside(poly, pts):
    """Even-odd point in polygon (blades_nc.inside)."""
    x, y = pts[:, 0], pts[:, 1]
    res = np.zeros(len(pts), bool)
    px, py = poly[:, 0], poly[:, 1]
    qx, qy = np.roll(px, -1), np.roll(py, -1)
    for a, b, c, d in zip(px, py, qx, qy):
        cond = (b > y) != (d > y)
        with np.errstate(divide='ignore', invalid='ignore'):
            xi = a + (y - b) * (c - a) / (d - b)
        res ^= cond & (x < xi)
    return res


def run_sim(p, progs, off=(0.0, 0.0, 0.0), detail=True):
    """Both files in order on one height map. Returns the map and what was found."""
    W, L, T = p['blank']
    S = Sim(W, L, T)
    rep = dict(rapid_near_metal=0, rapid_xy_below_2=0, rapid_down_below_1=0, plunges_into_metal=0,
               engaged_T1_max=0.0, engaged_T2_max=0.0, deepest={}, load_max={}, t2_points=[])
    bad = []
    for pi_, prog in enumerate(progs):
        segs = segments(prog, off, with_line=True)
        acc = {}
        for tool, mode, a, b, f, s, sec, li in segs:
            if a[2] > 0.5 + off[2] and b[2] > 0.5 + off[2] and mode != 0:
                continue
            if mode == 0:
                horiz = np.hypot(*(b[:2] - a[:2])) > 1e-6
                if horiz and min(a[2], b[2]) < Z_TRAV - 1e-6 + off[2]:
                    rep['rapid_xy_below_2'] += 1
                    bad.append('XY rapid below Z2: %s %s' % (a, b))
                if not horiz and b[2] < a[2] and b[2] < Z_NEAR - 1e-6 + off[2]:
                    rep['rapid_down_below_1'] += 1
                    bad.append('rapid down below Z1: %s' % b)
                if min(a[2], b[2]) >= 1.5:
                    continue
                up_only = (not horiz) and b[2] > a[2]
                if up_only and tool == 2:              # out of its own mark: nothing may stand over the cone it cut
                    si, sj, m, zc = S.cone(a, a)
                    if m.any() and (S.top[si, sj][m] > zc[m] + 1e-6).any():
                        rep['rapid_near_metal'] += 1
                        bad.append('T2 rapid out of its mark through metal: %s' % a)
                    continue
                si, sj, m, _ = S.flat(a, b, R)
                if m.any():
                    hmax = S.top[si, sj][m].max()
                    lim = a[2] + 1e-6 if up_only else min(a[2], b[2]) - (0.0 if any(off) else 0.5)
                    if hmax > lim:
                        rep['rapid_near_metal'] += 1
                        bad.append('rapid within reach of metal (%.3f over %.3f): %s -> %s' % (hmax, lim, a, b))
                continue
            if tool == 2:
                assert np.hypot(*(b[:2] - a[:2])) < 1e-9, 'T2 only moves straight up and down here'
                si, sj, m, z = S.cone(a, b)
                if b[2] < a[2] and f == F_SPOT:
                    rep['t2_points'].append([round(b[0] - off[0], 4), round(b[1] - off[1], 4), round(b[2] - off[2], 4)])
                old = S.top[si, sj]
                eng = float((old[m] - min(a[2], b[2])).max()) if m.any() else 0.0
                rep['engaged_T2_max'] = max(rep['engaged_T2_max'], eng)
                S.top[si, sj] = np.minimum(old, z)
            else:
                si, sj, m, z = S.flat(a, b, R)
                old = S.top[si, sj]
                if m.any():
                    hmax = float(old[m].max())
                    eng = hmax - min(a[2], b[2])
                    rep['engaged_T1_max'] = max(rep['engaged_T1_max'], eng)
                    vertical = np.hypot(*(b[:2] - a[:2])) < 1e-6 and b[2] < a[2] - 1e-6
                    if vertical and hmax > b[2] + 0.01:
                        rep['plunges_into_metal'] += 1
                        bad.append('T1 plunges %.3f into metal at %s' % (hmax - b[2], b))
                    new = np.minimum(old, z)
                    if detail and f and s:                    # per posted move, no averaging between moves
                        vol = float((np.maximum(old, -T) - np.maximum(new, -T)).clip(0).sum()) * S.px ** 2
                        A = acc.setdefault(li, [0.0, 0.0, f, s, sec])
                        A[0] += vol
                        A[1] += float(np.linalg.norm(b - a))
                    S.top[si, sj] = new
            rep['deepest']['T%d' % tool] = round(min(rep['deepest'].get('T%d' % tool, 9.0), min(a[2], b[2]) - off[2]), 3)
        for li, A in acc.items():
            lt = per_turn(A)
            key = '%s: %s' % ('AB'[pi_], A[4][:60])
            if lt > rep['load_max'].get(key, (0.0,))[0]:
                rep['load_max'][key] = (round(lt, 4), li + 1, int(A[2]), round(A[1], 3))
            rep.setdefault('load_hist', [0, 0, 0])
            rep['load_hist'][0] += 1
            rep['load_hist'][1] += lt > LOAD_MAX
            rep['load_hist'][2] += lt > 0.08
    rep['engaged_T1_max'] = round(rep['engaged_T1_max'], 3)
    rep['engaged_T2_max'] = round(rep['engaged_T2_max'], 3)
    return S, rep, bad


def check(p, progs, mount, info):
    W, L, T = p['blank']
    h = heights(p)
    S, rep, bad = run_sim(p, progs)
    _, tz, part, feats, hand, pk_cmp = target(p, mount)
    from scipy.ndimage import binary_erosion, binary_dilation, minimum_filter, maximum_filter
    top = S.top
    solid = np.isfinite(tz)
    core = binary_erosion(solid, iterations=1)
    tz_lo = minimum_filter(np.where(solid, tz, -1e3), size=5)          # a wall's own edge cells (0.1) are not overcut
    over = core & ~hand & (top < tz_lo - 0.02)
    rep['overcut_cells'] = int(over.sum())
    rep['overcut_worst'] = round(float(np.max(np.where(over, tz_lo - top, 0))), 3)
    if over.sum():
        i, j = np.argwhere(over)[0]
        bad.append('overcut: %d cells, worst %.3f, e.g. X%.2f Y%.2f' % (over.sum(), rep['overcut_worst'], S.X[i, j], S.Y[i, j]))
    core2 = binary_erosion(solid, iterations=2) & ~binary_dilation(hand, iterations=2)
    tz_hi = maximum_filter(np.where(solid, tz, -1e3), size=5)
    left = np.where(core2, top - tz_hi, 0)
    rep['uncut_cells'] = int((left > 0.02).sum())
    rep['uncut_worst'] = round(float(left.max()), 3)
    if left.max() > 0.02:
        i, j = np.unravel_index(np.argmax(left), left.shape)
        bad.append('metal left: %.3f at X%.2f Y%.2f' % (left.max(), S.X[i, j], S.Y[i, j]))
    # per surface: top, pocket floor, counterbore floors
    for name, z in (('plate top', PLATE), ('register pocket floor', 6.05), ('counterbore floors', 4.75)):
        m = binary_erosion(np.abs(tz - (z - T)) < 1e-6, iterations=3)     # each surface, 0.15 in from its walls
        if m.any():
            d = top[m] - (z - T)
            rep['%s_error' % name] = [round(float(d.min()), 3), round(float(d.max()), 3)]
    # through: each feature (in by 0.1), and a ring 0.1-0.2 outside the outline all round
    thr = {}
    zlim = -T - 0.05
    for k, m in feats.items():
        mm = binary_erosion(m, iterations=2)
        nt = mm & (top > zlim)
        thr[k] = dict(cells=int(mm.sum()), not_through=int(nt.sum()))
        if nt.sum():
            bad.append('%s not through: %d cells' % (k, nt.sum()))
    ring = binary_dilation(part, iterations=4) & ~binary_dilation(part, iterations=2)
    nt = ring & (top > zlim)
    thr['outline, all round'] = dict(cells=int(ring.sum()), not_through=int(nt.sum()))
    if nt.sum():
        i, j = np.argwhere(nt)[0]
        bad.append('outline not through: %d cells, e.g. X%.2f Y%.2f' % (nt.sum(), S.X[i, j], S.Y[i, j]))
    rep['through'] = thr
    # loose waste: anything cut free inside the part other than the designed openings (none expected)
    # T2 marks on the 2.2 centres
    cen = np.array([h_[:2] for h_ in p['holes']['h22']])
    t2 = np.array(rep['t2_points']) if rep['t2_points'] else np.zeros((0, 3))
    rep['T2_marks'] = [dict(at=list(q), off_centre=round(float(np.min(np.hypot(*(cen - q[:2]).T))), 4)) for q in t2]
    if len(t2) != 2 or any(m['off_centre'] > 1e-3 for m in rep['T2_marks']):
        bad.append('T2 marks are not on the two 2.2 centres')
    rep['hand_drilled_2.2'] = 'not simulated: Kai drills them by hand between A and B; T2 marks %.1f deep at the floors' % SPOT_DEPTH
    rep['pocket_vs_step'] = pk_cmp
    # reach
    rep['T1_reach'] = dict(deepest=rep['deepest'].get('T1'), flute=T1_FLUTE, stick_out=STICK,
                           engaged_max=rep['engaged_T1_max'], collet_nut_over_top_at_deepest=round(STICK + rep['deepest'].get('T1', 0), 2))
    if rep['engaged_T1_max'] > T1_FLUTE - 0.5:
        bad.append('T1 buried deeper than its flute')
    rep['T2_reach'] = dict(deepest=rep['deepest'].get('T2'), flute=T2_FLUTE, engaged_max=rep['engaged_T2_max'])
    if rep['engaged_T2_max'] > T2_FLUTE - 0.3:
        bad.append('T2 buried deeper than its cone')
    lm = sorted(rep.pop('load_max').items(), key=lambda kv: -kv[1][0])
    rep['loads_mm3_per_turn'] = {k: dict(worst=v[0], file_line=v[1], F=v[2], move_mm=v[3]) for k, v in lm}
    nm, n_over, n_08 = rep.pop('load_hist', [0, 0, 0])
    rep['load_moves'] = dict(cutting_moves=nm, over_limit=n_over, over_0_08=n_08, limit=LOAD_MAX)
    rep['load_reference'] = ('mm3 of metal per spindle turn, worst single posted move per section on this 0.05 map (the '
                             'feeds were limited to %.3f on a %.3f map). House references: a 0.5 slot at F500 12000 rpm '
                             '0.066; the adaptive preset 1.9 x 0.32 at F690 0.035' % (LOAD_MAX, LOAD_PX))
    if n_08:
        bad.append('%d moves over 0.08 mm3 a turn: %s' % (n_08, lm[:3]))
    # travel
    rep['travel'] = dict(blank=[W, L, T], machine='200 x 200 x 100: the blank and every move fit; holes_nc.write_program '
                         'checked every move is within the blank +2.5 in X, +4.5 in Y, Z %.2f..%.1f' % (H.Z_BOTTOM, H.Z_TOP))
    # the zero off by 0.5 (skill, 2026-12-06)
    za = {}
    for dx in (-0.5, 0.5):
        for dy in (-0.5, 0.5):
            _, r2, b2 = run_sim(p, progs, off=(dx, dy, -0.5), detail=False)
            za['X%+.1f Y%+.1f Z-0.5' % (dx, dy)] = dict(rapid_into_metal=r2['rapid_near_metal'], plunges=r2['plunges_into_metal'],
                                                         T1_engaged=r2['engaged_T1_max'], T2_engaged=r2['engaged_T2_max'])
            if r2['rapid_near_metal'] or r2['engaged_T2_max'] > T2_FLUTE - 0.3 or r2['engaged_T1_max'] > T1_FLUTE - 0.5:
                bad.append('zero off %s: %s' % ((dx, dy), b2[:2]))
    rep['zero_off_audit'] = za
    for k in ('t2_points', 'deepest', 'engaged_T1_max', 'engaged_T2_max'):
        rep.pop(k)
    return rep, bad, S, tz, part


def picture(p, info, S, tz, part, mount, fn):
    from PIL import Image, ImageDraw, ImageFont
    W, L, T = p['blank']
    s = 9.0
    pw, ph = int((W + 8) * s), int((L + 8) * s)
    img = Image.new('RGB', (2 * pw + 60, ph + 150), 'white')
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15)
    fs = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 12)
    ox, oy = 40, 90
    px = lambda x, y, k=0: (ox + k * (pw + 20) + (x + 4) * s, oy + (L + 4 - y) * s)
    h = heights(p)
    # left: the setup
    d.rectangle([px(0, L), px(W, 0)], fill=(205, 208, 214), outline=(30, 30, 30), width=2)
    fz = info['facing']
    d.rectangle([px(0, fz["y"][1]), px(min(W, fz["x_end"]), fz["y"][0])], fill=(228, 230, 234))
    for y0, y1 in ((0, CLAMP_BAND), (L - CLAMP_BAND, L)):
        d.rectangle([px(0, y1), px(W, y0)], fill=(250, 214, 160), outline=(200, 130, 40))
        d.text((px(1, (y0 + y1) / 2)[0], px(1, (y0 + y1) / 2)[1] - 7), 'clamps here (rim, not faced), <= %.0f tall' % CLAMP_MAX,
               fill=(130, 70, 0), font=fs)
    d.line([px(*q) for q in np.vstack([info['outline']['r2'], info['outline']['r2'][:1]])], fill=(150, 150, 160), width=1)
    d.polygon([px(*q) for q in p['outline'][::4]], fill=(150, 170, 205), outline=(40, 40, 60))
    rr, u_lo, u_hi = pocket_rr(p, mount)
    v = np.array([-rr['u'][1], rr['u'][0]])
    pk = [rr['c'] + uu * rr['u'] + vv * v for uu, vv in ((u_lo, -rr['b']), (u_hi, -rr['b']), (u_hi, rr['b']), (u_lo, rr['b']))]
    d.polygon([px(*q) for q in pk], fill=(120, 140, 185), outline=(40, 40, 90))
    wn = p['win']
    wv = np.array([-wn['u'][1], wn['u'][0]])
    wp = [wn['c'] + a * wn['a'] * wn['u'] + b * wn['b'] * wv for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    d.polygon([px(*q) for q in wp], fill='white', outline='black')
    for x, y, r in p['holes']['h34'] + p['holes']['h85']:
        d.ellipse([px(x - r, y + r), px(x + r, y - r)], fill='white', outline='black')
    for x, y in p['cbs']:
        d.ellipse([px(x - 2.1, y + 2.1), px(x + 2.1, y - 2.1)], fill=(90, 105, 150), outline='black')
        d.ellipse([px(x - 0.55, y + 0.55), px(x + 0.55, y - 0.55)], fill=(220, 30, 30))
    x0, y0 = px(0, 0)
    d.ellipse([x0 - 6, y0 - 6, x0 + 6, y0 + 6], fill=(210, 0, 0))
    d.text((x0 - 34, y0 + 8), 'XY0', fill=(210, 0, 0), font=fs)
    d.text((px(W, 0)[0] - 120, y0 + 8), 'X ->   Y up', fill=(60, 60, 60), font=fs)
    d.text((10, 8), 'Wing base plate, %s: blank %g x %g x %.2f (X x Y), 6061, top up; faced to 6.95 (Z%.2f). Z0 = blank top, '
           'XY0 = front-left corner' % (p['name'], W, L, T, h['zt']), fill='black', font=f)
    d.text((10, 30), 'light grey: faced (rows run off the left%s face); orange: clamp rims; blue: plate; dark: register pocket '
           '%.2f wide (mount %.2f + 0.10); red dots: T2 marks, hand-drill 2.2 between A and B'
           % (' and right' if fz['open_right'] else '', mount + MOUNT_CLEAR, mount), fill=(60, 60, 60), font=fs)
    d.text((10, 48), 'grey line: the outline channel\'s outer edge.  Right: the simulated result of A then B (darker = deeper; '
           'red = overcut, blue = metal left, none expected)', fill=(60, 60, 60), font=fs)
    # right: the simulation
    top = S.top
    zz = np.clip((top + T + 0.3) / (T + 0.3), 0, 1)
    rgb = np.stack([60 + 180 * zz] * 3, -1)
    solid = np.isfinite(tz)
    from scipy.ndimage import binary_erosion, minimum_filter, maximum_filter
    core = binary_erosion(solid, iterations=1)
    over = core & (top < minimum_filter(np.where(solid, tz, -1e3), size=5) - 0.02)
    lft = binary_erosion(solid, iterations=2) & (top > maximum_filter(np.where(solid, tz, -1e3), size=5) + 0.02)
    rgb[over] = (230, 20, 20)
    rgb[lft] = (20, 60, 230)
    im = Image.fromarray(np.transpose(rgb.astype(np.uint8), (1, 0, 2))[::-1])
    im = im.resize((int(S.nx * S.px * s), int(S.ny * S.px * s)))
    img.paste(im, (int(px(S.x0, S.y0 + S.ny * S.px, 1)[0]), int(px(S.x0, S.y0 + S.ny * S.px, 1)[1])))
    d.rectangle([px(0, L, 1), px(W, 0, 1)], outline=(30, 30, 30), width=1)
    img.save(fn)
    return fn


def times(prog, n_tools):
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        nc_time.report(prog)
    first = buf.getvalue().split('\n')[0]
    m = float(first.split(':')[-1].replace('min', ''))
    return m, m + n_tools * 1.0, buf.getvalue()


def run(side, stock, mount):
    p = place(part(side), stock)
    progA, progB, info = build(p, mount)
    (tA, tA_all, _), (tB, tB_all, _) = info['times']['A'], info['times']['B']
    rep, bad, S, tz, part_m = check(p, [progA, progB], mount, info)
    pic = picture(p, info, S, tz, part_m, mount, os.path.join(REPORT, 'sheet_base_%s.png' % side))
    W, L, T = p['blank']
    h = heights(p)
    summary = dict(
        plate=p['name'], source=os.path.relpath(SRC[side], GIZMO), turned_deg=ROT[side],
        blank_mm=[W, L, T], smallest_blank_mm=list(p['min_blank']), mount_measured=mount,
        register_pocket_width=round(mount + MOUNT_CLEAR, 3),
        z=dict(top_faced=h['zt'], counterbore_floor=h['z_cb'], pocket_floor=h['z_pk'], skin=h['z_skin'], through=h['z_thru']),
        part_extent_in_blank=[[round(v, 2) for v in p['ext'][0]], [round(v, 2) for v in p['ext'][1]]],
        clamps='front and back rims only, Y 0-%.0f and %.1f-%.1f, no taller than %.0f' % (CLAMP_BAND, L - CLAMP_BAND, L, CLAMP_MAX),
        programs=[os.path.relpath(q, GIZMO) if q.startswith(GIZMO) else q for q in (progA, progB)],
        time_min=dict(A=round(tA_all, 1), B=round(tB_all, 1), A_moves=round(tA, 1), B_moves=round(tB, 1),
                      note='nc_time.py at the Z1 caps, plus 1 min a tool change; the Carvera\'s own figure runs longer'),
        method='0.05 height map of the posted A then B (flat T1 swept exactly per move, T2 cone), compared with the STEP\'s '
               'up faces; the register pocket as cut for this mount',
        checks=rep, problems=bad, picture=os.path.relpath(pic, GIZMO) if pic.startswith(GIZMO) else pic)
    json.dump(summary, open(os.path.join(REPORT, 'check_base_%s.json' % side), 'w'), indent=1)
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--side', choices=['R', 'L', 'both'], default='both')
    ap.add_argument('--stock', type=float, nargs=3, metavar=('W', 'L', 'T'), help='the blank as measured (one side only)')
    ap.add_argument('--mount', type=float, default=10.0, help='the cut mount\'s thickness at its foot (default 10.00)')
    ap.add_argument('--out', help='write programs, checks and pictures here instead (to try a variant)')
    a = ap.parse_args()
    global OUT, REPORT
    if a.out:
        OUT = REPORT = os.path.abspath(a.out)
        os.makedirs(OUT, exist_ok=True)
    assert not (a.stock and a.side == 'both'), '--stock needs --side R or --side L'
    assert 9.7 <= a.mount <= 10.4, a.mount
    sides = ['R', 'L'] if a.side == 'both' else [a.side]
    ok = True
    for sd in sides:
        sm = run(sd, tuple(a.stock) if a.stock else None, a.mount)
        print(json.dumps({k: sm[k] for k in ('plate', 'blank_mm', 'programs', 'time_min', 'problems')}, indent=1))
        ok &= not sm['problems']
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
