"""
The wing mounts with their hangers (2026-12-11 outline), 10 mm 6061, on the Z1: one setup, front face up, the stock's
own rear face on the bed, T1 throughout. Three programs: both mounts on one blank, and each mount alone on its own
blank (for small offcuts). Spec: hardware/cad/wings/docs/cam-brief-2026-12-11.md, section 1. Why every choice is what
it is: README.md beside this file.

    ~/.local/share/crown-cad/bin/python -I mount_nc.py                       # all three, 10.00 plate, smallest blanks
    ~/.local/share/crown-cad/bin/python -I mount_nc.py --plate 9.96          # the plate as measured
    ~/.local/share/crown-cad/bin/python -I mount_nc.py --only pair --stock 90 75    # one program on a bigger blank
    ~/.local/share/crown-cad/bin/python -I mount_nc.py --only R --clamp 4    # a tight offcut: clamp toes 4 in, not 6

Read from hardware/cad/wings/step/mount.step and step/left/mount_L.step on every build. Each program is simulated from
the posted file and checked (mount_check.py); the sheet picture is drawn by mount_sheet.py.
Order on each mount (Kai: one feature at a time; the freeing laps last over every mount on the blank):
  1 web step     rows parallel to the block's wall, 0.32 apart, 1.6 a level, the first row of each level ramped 0.2
                 a pass; then one full-depth lap on the wall
  2 ear holes    the two 3.4 through the web: a helix of r 0.11, 0.1 a turn, lifting out every 0.6 (pecks)
  3 outline      a 4.5 wide channel: the inner loop ramps 0.2 a lap, the outer loop 1.2 further out ramps beside it
                 every 2 laps (0.4 deep x 1.2 wide); to 1.0 over the bed; then one finishing lap on the wall while the
                 skin holds (the finishing laps run at S8000)
  4 T-slot neck  entered from the foot, 0.2 a level, in along one wall and back out along the other, lifting
                 clear every 2 mm; through
  5 nut windows  the two 7.0 x 4.0, from the neck, 0.2 a level, the cutter's own corners; through
  6 freeing      laps at the finished size, 0.2 a step, over every mount, to 0.3 under the plate
"""
import argparse
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'block1'))
import holes_nc as H                                # noqa: E402  tool_block, end_block, write_program (travel check)
import mount_geom as MG                             # noqa: E402
from mount_geom import R1                           # noqa: E402

STEP = os.path.join(GIZMO, 'hardware', 'cad', 'wings', 'step')
SOURCES = (('R', 'right mount', os.path.join(STEP, 'mount.step')),
           ('L', 'left mount', os.path.join(STEP, 'left', 'mount_L.step')))
OUT = os.path.join(HERE, 'nc')
GAZE_PY = os.path.expanduser('~/.local/share/crown-gaze-venv/bin/python')

# ---- the stock and the part --------------------------------------------------------------------------------------
T_DESIGN = 10.0                 # the STEP's thickness
WEB = 2.0                       # the web over the bed (the design)
T = 10.0                        # the plate as measured (--plate)
SKIN = 1.0                      # the outline channel stops this far over the bed until the freeing laps
THRU_UNDER = 0.3                # through cuts end this far under the plate (into the tape)
# ---- T1, Makera single-flute O-flute 3.175 x 12, the skill's aluminium presets -----------------------------------
FLUTE, STICK_OUT = 12.0, 20.0
S_CUT = 12000
S_FINISH = 8000                 # the two finishing laps: slower, so their thin cut still makes a chip (README)
H_FINISH = 0.010                # the finishing laps' chip, mm: thinner rubs (Kai 2026-12-04, no slivers at 12000)
F_SLOT, SLOT_DZ = 500, 0.2      # slot & profile: full width, 0.2 deep, F500
F_ADAPT, ADAPT_WIDE, ADAPT_DEEP = 690, 0.32, 1.9      # adaptive: 0.32 wide, up to 1.9 deep, F690
F_DOWN = 200                    # ramps that start in air, and descents into a cleared cut
STOCK = 0.10                    # left on the outline and the block's wall for one finishing lap
CH = 1.2                        # the channel's outer loop: 1.2 further out, so the channel is 4.5 wide
A_EVERY = 2                     # the outer loop takes a lap every 2 inner laps: 0.4 deep x 1.2 wide
OVER = 0.3                      # the web's rows run this far past the outline into the waste
EAR_D, EAR_PITCH, F_HELIX, EAR_PECK = 3.4, 0.1, 300, 0.6
BLOW_EVERY = 2.0                # the T-slot and windows lift clear every 2 mm of depth
F_BLOW, BLOW_RISE = 50, 5.0     # a 5 mm rise at F50 over the slot: 6 s for the air, and for Kai to pause
Z_TRAV, Z_NEAR, Z_RAMP0, Z_TOOL = 2.0, 1.0, 0.5, 20.0
# ---- the blank ------------------------------------------------------------------------------------------------------
EDGE = 1.0                      # every cutter edge stays this far inside the blank's left and right edges
CLAMP_BAND = 6.0                # the clamps' toes go this far in from the front and back edges (--clamp)
CLAMP_GAP = 2.0                 # and every cutter edge stays this far clear of them
WEB_GAP = 1.5                   # the waste left between two mounts' channels, so the frame stays one piece
PAD = 2 * R1 + STOCK + CH       # the channel's far edge from the outline: 4.475
CLAMP_MAX = 8.0                 # clamps no taller than this over the plate within 12 of a cut (the collet nut)


def finish_feed(ae=STOCK):
    """The finishing laps' feed at S_FINISH: the chip H_FINISH thick. Chip thickness for a radial cut ae on diameter D:
    2 fz sqrt(ae/D - (ae/D)^2). README, "Finishing laps"."""
    D = 2 * R1
    h = 2 * math.sqrt(ae / D - (ae / D) ** 2)
    return int(min(F_SLOT, math.ceil(H_FINISH / h * S_FINISH / 10) * 10))


# ---------------------------------------------------------------- G-code writer (from eye_backplate_alu) -----------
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

    def rapid(self, x=None, y=None, z=None):
        self.lines.append('G0' + ''.join(' %s%s' % (k, f4(v)) for k, v in (('X', x), ('Y', y), ('Z', z)) if v is not None))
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
        if self.pos is not None and None not in self.pos:
            nx, ny, nz = (self.pos[0] if x is None else x), (self.pos[1] if y is None else y), (self.pos[2] if z is None else z)
            if abs(nx - self.pos[0]) < 5e-5 and abs(ny - self.pos[1]) < 5e-5 and abs(nz - self.pos[2]) < 5e-5:
                return
        self.lines.append('G1' + ''.join(' %s%s' % (k, f4(v)) for k, v in (('X', x), ('Y', y), ('Z', z)) if v is not None)
                          + self._f(f))
        self._move(x, y, z)

    def helix(self, cx, cy, r, z, f=None):
        """One full counter-clockwise turn (G3) about cx, cy from the current point (on the circle) to depth z."""
        x0, y0 = self.pos[0], self.pos[1]
        self.lines.append('G3 X%s Y%s Z%s I%s J%s%s' % (f4(x0), f4(y0), f4(z), f4(cx - x0), f4(cy - y0), self._f(f)))
        self._move(x0, y0, z)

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
        """Over the next start at Z_TRAV (Z_TOOL straight after a tool change), then fast to Z_NEAR: no rapid lower."""
        if self.pos is None or self.pos[2] is None or self.pos[2] < Z_TRAV - 1e-9:
            self.rapid(z=Z_TRAV)
        self.rapid(x, y)
        self.rapid(z=Z_NEAR)

    def run(self, P, z0, z1, f, closed=False):
        """Along the points P (from the current point at P[0]), Z from z0 to z1 in proportion to the length gone."""
        Q = np.vstack([P, P[:1]]) if closed else np.asarray(P)
        keep = [0]                                           # drop points within 0.005 of the last one kept
        for i in range(1, len(Q)):
            if np.hypot(*(Q[i] - Q[keep[-1]])) > 0.005 or i == len(Q) - 1:
                keep.append(i)
        Q = Q[keep]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
        for q, sv in zip(Q[1:], s[1:]):
            self.line(q[0], q[1], z0 + (z1 - z0) * sv / s[-1] if s[-1] > 0 else z1, f=f)


# ---------------------------------------------------------------- layout ------------------------------------------
def parts_for(which):
    tags = {'pair': ('R', 'L'), 'R': ('R',), 'L': ('L',)}[which]
    return [dict(tag=t, name=n, src=fn, part=MG.load(fn, T_DESIGN)) for t, n, fn in SOURCES if t in tags]


def nest(ps):
    """Where each mount sits: one alone at 0 deg; two side by side or one above the other, the left turned 0 or 180,
    slid until GAP clear of the right, the arrangement whose blank is smallest (long side along Y). Returns the
    placements (rot, dx, dy) in a frame whose cuts start at 0, 0, and the parts' extent."""
    from scipy.spatial import cKDTree
    gap = 2 * PAD + WEB_GAP
    if len(ps) == 1:
        W_, L_ = ps[0]['part']['size']
        return [(0, 0.0, 0.0)], (W_, L_)
    pts = []
    for p in ps:
        q = MG.placed(p['part'], 0, 0, 0)
        pts.append(MG.resample(MG.loop_points(q['foot'].outer_wire(), 0.01), 0.1, closed=True))
    A = pts[0]
    tA = cKDTree(A)
    best = None
    for rot in (0, 180):
        B0 = pts[1].copy()
        if rot == 180:
            c = B0.min(0) + np.ptp(B0, 0) / 2
            B0 = 2 * c - B0
        B0 = B0 - B0.min(0)
        for axis in (0, 1):
            other = 1 - axis
            for sh in np.arange(-40, 40.01, 1.0):
                # slide along `axis` from far away towards A until gap
                lo, hi = 0.0, 120.0
                ok = lambda d: tA.query(B0 + np.where(np.arange(2) == axis, d, sh))[0].min() >= gap
                if not ok(hi):
                    continue
                for _ in range(24):
                    mid = (lo + hi) / 2
                    if ok(mid):
                        hi = mid
                    else:
                        lo = mid
                d = hi
                off = np.where(np.arange(2) == axis, d, sh)
                Bp = B0 + off
                allp = np.vstack([A, Bp])
                mn, mx = allp.min(0), allp.max(0)
                ext = mx - mn
                W_, L_ = ext[0] + 2 * (PAD + EDGE), ext[1] + 2 * (PAD + CLAMP_BAND + CLAMP_GAP)
                if W_ > L_ + 1e-9:
                    continue
                score = W_ * L_
                if best is None or score < best[0] - 1e-6:
                    best = (score, rot, off - mn, -mn, ext)
    _, rot, offB, offA, ext = best
    return [(0, float(offA[0]), float(offA[1])), (rot, float(offB[0]), float(offB[1]))], (float(ext[0]), float(ext[1]))


def blank_for(ext):
    return (math.ceil((ext[0] + 2 * (PAD + EDGE)) * 10) / 10, math.ceil((ext[1] + 2 * (PAD + CLAMP_BAND + CLAMP_GAP)) * 10) / 10)


def layout(ps, stock=None):
    """Every mount on the blank: X0 Y0 the blank's front-left corner. The parts sit at the front-left, the least margins
    in; on a bigger blank the spare is one piece at the right and back."""
    pl, ext = nest(ps)
    need = blank_for(ext)
    Wb, Lb = stock if stock else need
    assert Wb >= need[0] - 1e-6 and Lb >= need[1] - 1e-6, 'the blank %.1f x %.1f is smaller than the %.1f x %.1f it needs' % (Wb, Lb, *need)
    ox, oy = PAD + EDGE, PAD + CLAMP_BAND + CLAMP_GAP
    for p, (rot, dx, dy) in zip(ps, pl):
        q = MG.placed(p['part'], rot, dx + ox, dy + oy)
        p['q'] = q
        p['rot'] = rot
        a = MG.analyse(q)
        p.update(a)
        p['centre'] = tuple(np.r_[a['outline'].min(0) + np.ptp(a['outline'], 0) / 2])
    return (Wb, Lb), need


# ---------------------------------------------------------------- toolpaths ---------------------------------------
class XG:
    """The writer with every X Y mapped from a mount's own frame to the blank (the web step is built in the STEP's
    frame, where the block is above its wall)."""
    def __init__(self, g, xf):
        self.g, self.xf = g, xf

    def __getattr__(self, k):
        return getattr(self.g, k)

    def line(self, x=None, y=None, z=None, f=None):
        if x is not None:
            x, y = self.xf(np.array([[x, y]]))[0]
        self.g.line(x, y, z, f)

    def go_to(self, x, y):
        self.g.go_to(*self.xf(np.array([[x, y]]))[0])

    def run(self, P, z0, z1, f, closed=False):
        self.g.run(self.xf(np.asarray(P)), z0, z1, f, closed)


def make_xf(p):
    W_, L_ = p['part']['size']
    rot, q = p['rot'], p['q']
    bw, bl = (W_, L_) if rot % 180 == 0 else (L_, W_)
    c, s_ = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    Rm = np.array([[c, -s_], [s_, c]])
    off = np.array([q['dx'] + bw / 2, q['dy'] + bl / 2])
    return lambda P: (np.asarray(P, float) - [W_ / 2, L_ / 2]) @ Rm.T + off


def wall_rows(p):
    """The web step's rows: offsets of the block's wall away from the block, 0.32 apart from STOCK off the wall out to
    the outline's far edge, each kept to where it is not already on the bottom row, from the bottom up; and the ring
    round them (the row next to the wall, the pocket's two sides and the bottom row), which is cut first as a slot so
    every row starts and ends in a cleared cut. x runs OVER past the outline at both ends, the bottom row OVER under it."""
    wall = p['wall']
    wall = wall[np.argsort(wall[:, 0], kind='stable')]          # the wall is a graph over x: sorted, no back-steps
    wall = wall[np.r_[True, np.diff(wall[:, 0]) > 1e-6]]
    web = p['web_pts']
    x0, x1 = web[:, 0].min() - OVER, web[:, 0].max() + OVER
    ybot = web[:, 1].min() + R1 - OVER
    ext = np.vstack([[x0 - 5, wall[0, 1]], wall, [x1 + 5, wall[-1, 1]]])
    ext = MG.resample(ext, 0.02)
    rows, d = [], R1 + STOCK
    while True:
        r = offset_open(ext, d)
        r = r[(r[:, 0] >= x0 - 1e-9) & (r[:, 0] <= x1 + 1e-9)]
        r = r[np.argsort(r[:, 0], kind='stable')]                 # so is every offset of it
        r = np.c_[r[:, 0], np.maximum(r[:, 1], ybot)]
        rows.append(r)
        if r[:, 1].max() <= ybot + 1e-9:
            break
        d += ADAPT_WIDE
    bottom = np.array([[x0, ybot], [x1, ybot]])
    out = [bottom]
    for r in rows[::-1][1:]:
        keep = r[:, 1] > ybot + 1e-6
        if not keep.any():
            continue
        k0, k1 = np.nonzero(keep)[0][[0, -1]]
        k0, k1 = max(0, k0 - 1), min(len(r) - 1, k1 + 1)
        out.append(MG.rdp(r[k0:k1 + 1], 0.002))
    fo = offset_open(ext, R1)
    fo = fo[np.argsort(fo[:, 0], kind='stable')]
    finish = MG.rdp(fo[(fo[:, 0] >= x0 - 1e-9) & (fo[:, 0] <= x1 + 1e-9)], 0.002)
    # the ring: the row next to the wall, down the pocket's right side, along the bottom row and up its left side
    top = MG.rdp(rows[0], 0.002)
    ring = np.vstack([[[x0, ybot]], top, [[x1, ybot]]])
    return out[1:-1], finish, ybot, ring


def offset_open(P, d):
    """An open polyline running left to right (the block above it) moved d away from the block: segment offsets with
    round joins, then every point nearer the polyline than d dropped."""
    from scipy.spatial import cKDTree
    out = []
    segs = [(a, b) for a, b in zip(P, P[1:]) if np.linalg.norm(b - a) > 1e-9]
    for i, (a, b) in enumerate(segs):
        t = (b - a) / np.linalg.norm(b - a)
        nrm = np.array([t[1], -t[0]])                           # right of travel: below a left-to-right wall
        out += [a + nrm * d, b + nrm * d]
        if i + 1 < len(segs):
            t1 = (segs[i + 1][1] - segs[i + 1][0]) / np.linalg.norm(segs[i + 1][1] - segs[i + 1][0])
            n1 = np.array([t1[1], -t1[0]])
            a0, a1 = math.atan2(nrm[1], nrm[0]), math.atan2(n1[1], n1[0])
            da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
            if abs(da) > 1e-9:                                  # a round join at every turn; where it falls inside
                # the other segments' reach the filter below drops it (README, "The block's wall")
                for u in np.linspace(0, 1, max(2, int(abs(da) * d / 0.005) + 2))[1:-1]:
                    out.append(b + d * np.array([math.cos(a0 + da * u), math.sin(a0 + da * u)]))
    out = MG.resample(np.array(out), 0.02)
    dist = cKDTree(MG.resample(P, 0.005)).query(out)[0]
    return out[dist >= d - 0.004]


def slot_loops(p):
    """The T-slot's paths from SL, its finished-size inside offset (counter-clockwise: the metal on the cutter's right,
    climb): the neck loop (SL with every point pulled in to the neck's width) and one loop per nut window."""
    mid, ax, nrm = p['axis']
    SL = MG.ccw(MG.offset_loop(p['slotw'], R1, outward=False), True)
    SL = MG.resample(SL, 0.01, closed=True)
    a = (SL - mid) @ ax
    u = (SL - mid) @ nrm
    hw = p['width'] / 2 - R1                                    # 0.2125 for 3.6
    # start SL at its mouth end, on the side whose next stretch runs into the slot
    k = int(np.argmin(a))
    SL, a, u = (np.roll(v, -k, axis=0) for v in (SL, a, u))
    neck = mid + np.outer(a, ax) + np.outer(np.clip(u, -hw, hw), nrm)
    neck = MG.rdp_loop(neck, 0.002)
    # windows: runs of SL wider than the neck
    wide = np.abs(u) > hw + 0.03
    runs, i, n = [], 0, len(SL)
    while i < n:
        if wide[i]:
            j = i
            while j + 1 < n and wide[j + 1]:
                j += 1
            runs.append((i, j))
            i = j + 1
        else:
            i += 1
    lob = [dict(i=r[0], j=r[1], side=float(np.sign(u[r[0]])), lo=float(a[r[0]:r[1] + 1].min()), hi=float(a[r[0]:r[1] + 1].max()))
           for r in runs]
    wins = []
    left = [l for l in lob if l['side'] < 0]
    right = [l for l in lob if l['side'] > 0]
    for l in left:
        r = min(right, key=lambda rr: abs((rr['lo'] + rr['hi']) / 2 - (l['lo'] + l['hi']) / 2))
        i0, i1 = max(0, l['i'] - 1), min(n - 1, l['j'] + 1)
        j0, j1 = max(0, r['i'] - 1), min(n - 1, r['j'] + 1)
        A_ = SL[i0:i1 + 1]
        B_ = SL[j0:j1 + 1]
        loop = np.vstack([A_, B_])
        lo, hi = min(l['lo'], r['lo']), max(l['hi'], r['hi'])
        centre = mid + ax * (lo + hi) / 2
        wins.append(dict(loop=MG.rdp_loop(loop, 0.002), centre=centre, lo=lo, hi=hi))
    wins.sort(key=lambda w: w['lo'])
    return dict(SL=SL, neck=neck, windows=wins, a_end=float(a.max()), hw=hw)


def outline_loops(p):
    """The channel's inner (B) and outer (A) loops and the finishing loop, clockwise (the part on the cutter's right,
    climb), each started near the foot's mouth."""
    m = (p['mouth'][0] + p['mouth'][1]) / 2
    out = {}
    for k, d in (('B', R1 + STOCK), ('A', R1 + STOCK + CH), ('F', R1)):
        L_ = MG.ccw(MG.offset_loop(p['noslot'], d, outward=True), False)
        out[k] = MG.rdp_loop(L_, 0.002)
    out['B'] = MG.start_near(out['B'], m)
    out['A'] = MG.start_near(out['A'], out['B'][0])
    out['F'] = MG.start_near(out['F'], out['B'][0])
    return out


def levels(z_end, dz, z_start=0.0):
    n = int(math.ceil((z_start - z_end) / dz - 1e-9))
    return [round(max(z_end, z_start - dz * (k + 1)), 4) for k in range(n)]


# ---------------------------------------------------------------- operations --------------------------------------
def web_op(g0, p, floor):
    g = XG(g0, p['xf'])
    rows, fin, ybot = p['rows'], p['wall_fin'], p['ybot']
    nlev = int(math.ceil(-floor / ADAPT_DEEP - 1e-9))
    lv = [round(floor * (k + 1) / nlev, 4) for k in range(nlev)]
    g.comment('%s 1/6 - THE WEB STEP down to Z%s, the web %.1f over the bed: %d levels of %.2f, rows %.2f apart at F%d, '
              'first a ring round the pocket as a slot, ramped %.1f a lap at F%d; %.2f left on the wall'
              % (p['name'], f4(floor), WEB, nlev, -lv[0], ADAPT_WIDE, F_ADAPT, SLOT_DZ, F_SLOT, STOCK))
    ring = p['ring']
    g.go_to(*ring[0])
    g.line(z=Z_RAMP0, f=F_DOWN)
    g.line(z=0.0, f=F_DOWN)
    z = 0.0
    for zl in lv:
        # the ring, a slot: round and round, 0.2 deeper a lap, then once round at the level
        while z > zl + 1e-9:
            zn = max(zl, round(z - SLOT_DZ, 4))
            g.run(ring, z, zn, F_SLOT, closed=True)
            z = zn
        g.run(ring, z, z, F_SLOT, closed=True)
        cur = ring[0]
        # the rows from the bottom up, zigzag: each starts at the end nearer where the cutter is; both ends are in the
        # ring's cleared sides or on the bottom row
        for r in rows:
            pts = r if np.hypot(*(r[0] - cur)) <= np.hypot(*(r[-1] - cur)) else r[::-1]
            g.line(pts[0][0], pts[0][1], f=F_ADAPT)
            g.run(pts, zl, zl, F_ADAPT)
            cur = pts[-1]
        # back to the ring's start down the side the cutter is at, then along the bottom row (both cleared)
        g.line(cur[0], ybot, f=F_ADAPT)
        g.line(*ring[0], f=F_ADAPT)
    g.rapid(z=Z_TRAV)
    # the wall: one lap at full depth, the block on the cutter's right (climb): right to left
    w = fin if fin[0, 0] > fin[-1, 0] else fin[::-1]
    ff = finish_feed()
    g.comment('%s 1/6 - the block\'s wall, one finishing lap at full depth, climb, S%d F%d - a %.3f chip, no rubbing'
              % (p['name'], S_FINISH, ff, H_FINISH))
    g.spindle(S_FINISH)
    g.go_to(w[0][0], ybot)
    g.line(z=floor, f=F_DOWN)
    g.line(w[0][0], w[0][1], f=ff)
    g.run(w, floor, floor, ff)
    g.line(w[-1][0], ybot, f=ff)
    g.rapid(z=Z_TRAV)
    g.spindle(S_CUT)


def ears_op(g, p, floor, z_thru):
    hr = EAR_D / 2 - R1
    g.comment('%s 2/6 - THE EAR\'S TWO 3.4 through the web: helix r %.4f, %.1f a turn at F%d, out of the hole every %.1f - pecks'
              % (p['name'], hr, EAR_PITCH, F_HELIX, EAR_PECK))
    for x, y, r in p['ears']:
        g.go_to(x + hr, y)
        g.line(z=floor + 0.3, f=F_DOWN)
        z, done = floor + 0.3, 0.0
        while z > z_thru + 1e-9:
            zn = max(z_thru, round(z - EAR_PITCH, 4))
            g.helix(x, y, hr, zn, f=F_HELIX)
            done += z - zn
            z = zn
            if done >= EAR_PECK - 1e-9 and z > z_thru + 1e-9:
                g.line(z=floor + 0.5, f=F_HELIX)            # out of the hole: the chips go
                g.line(z=z + 0.05, f=F_HELIX)
                g.line(z=z, f=F_DOWN)
                done = 0.0
        g.helix(x, y, hr, z_thru, f=F_HELIX)
        g.line(x, y, f=F_HELIX)
        g.rapid(z=Z_TRAV)


def channel_op(g, p, z_skin):
    lp = p['loops']
    B_, A_, F_ = lp['B'], lp['A'], lp['F']
    g.comment('%s 3/6 - THE OUTLINE CHANNEL, 4.5 wide, to Z%s, %.1f over the bed: the inner loop ramps %.1f a lap at F%d, '
              'the outer loop %.1f out ramps beside it every %d laps; %.2f left on the wall'
              % (p['name'], f4(z_skin), SKIN, SLOT_DZ, F_SLOT, CH, A_EVERY, STOCK))
    g.go_to(*B_[0])
    g.line(z=Z_RAMP0, f=F_DOWN)
    g.line(z=0.0, f=F_DOWN)
    z, k = 0.0, 0
    lv = levels(z_skin, SLOT_DZ)
    for i, zl in enumerate(lv):
        g.run(B_, z, zl, F_SLOT, closed=True)
        z = zl
        if (i + 1) % A_EVERY == 0 or i == len(lv) - 1:
            # the outer loop ramps down beside the inner loop's last lap, so it never bites into what that lap left
            zp = lv[i - 1] if i else 0.0
            g.line(*A_[0], zp, f=F_SLOT)
            g.run(A_, zp, z, F_SLOT, closed=True)
            g.line(*B_[0], f=F_SLOT)
            k += 1
    g.run(B_, z, z, F_SLOT, closed=True)                    # the ramps' last stretch at the level
    g.line(*A_[0], f=F_SLOT)
    g.run(A_, z, z, F_SLOT, closed=True)
    g.line(*B_[0], f=F_SLOT)
    g.rapid(z=Z_TRAV)
    ff = finish_feed()
    g.comment('%s 3/6 - the outline\'s finishing lap down to Z%s, climb, S%d F%d - a %.3f chip, while the skin still '
              'holds it' % (p['name'], f4(z_skin), S_FINISH, ff, H_FINISH))
    g.spindle(S_FINISH)
    g.go_to(*B_[0])
    g.line(z=z_skin, f=F_DOWN)
    g.line(*F_[0], f=ff)
    g.run(F_, z_skin, z_skin, ff, closed=True)
    g.line(*B_[0], f=ff)
    g.rapid(z=Z_TRAV)
    g.spindle(S_CUT)


def blow(g, x, y, z_back):
    """Out of the slot, a slow 5 mm rise over it (6 s with the air on), and back down the cleared slot to z_back. Each
    lift is numbered in a comment; lift_times() fills in the count and the minute (README, "The T-slot: chips")."""
    g.line(x, y, Z_RAMP0, f=F_SLOT)
    g.lines.append(LIFT_MARK)
    g.line(z=Z_RAMP0 + BLOW_RISE, f=F_BLOW)
    g.line(z=Z_RAMP0, f=F_SLOT)
    g.line(z=z_back, f=F_DOWN)


LIFT_MARK = '(@LIFT@)'


def lift_times(lines):
    """Number the lifts and put the minute each comes at in their comments: a plain estimate, feeds as posted, X Y and
    rapids capped at 1200 and Z at 600 (no acceleration, so the Carvera runs a little later than this)."""
    import re
    pos, feed, mode, t, at = [0.0, 0.0, 20.0], 500.0, 0, 0.0, []
    for k, raw in enumerate(lines):
        if raw == LIFT_MARK:
            at.append((k, t))
            continue
        st = re.sub(r'\(.*?\)', '', raw).strip().upper()
        if not st or not st.startswith(('G0', 'G1', 'G2', 'G3')):
            continue
        mm = re.match(r'G(\d)', st)
        mode = int(mm.group(1))
        w = dict((a, float(v)) for a, v in re.findall(r'([XYZIJF])([-+]?[\d.]+)', st))
        feed = w.get('F', feed)
        q = [w.get('X', pos[0]), w.get('Y', pos[1]), w.get('Z', pos[2])]
        dxy, dz = math.hypot(q[0] - pos[0], q[1] - pos[1]), abs(q[2] - pos[2])
        if mode in (2, 3):
            dxy = 2 * math.pi * math.hypot(w.get('I', 0.0), w.get('J', 0.0))
        f = 1200.0 if mode == 0 else min(feed, 1200.0)
        t += max(dxy / f, dz / min(f, 600.0)) if (dxy or dz) else 0.0
        pos = q
    n = len(at)
    for i, (k, tm) in enumerate(at, 1):
        lines[k] = ('(LIFT %d of %d, about minute %.0f: the bit rises slowly over the slot - PAUSE NOW, blow the chips out, '
                    'a drop of lubricant, resume)' % (i, n, tm + 1.0))
    return [tm + 1.0 for _, tm in at]


def neck_op(g, p, z_thru):
    s = p['slot']
    N = s['neck']
    lv = levels(z_thru, SLOT_DZ)
    # the in-pass: from the mouth along the first wall to the slot's end (where the loop's a is largest)
    mid, ax, _ = p['axis']
    a = (N - mid) @ ax
    kend = int(np.argmax(a))
    g.comment('%s 4/6 - THE T-SLOT\'S NECK, %.1f wide, entered from the foot: %d levels of %.1f at F%d, in along one wall '
              'ramping, back out along the other at the level, sweeping the chips out to the channel; lifts clear every '
              '%.0f mm. LUBRICATE' % (p['name'], p['width'], len(lv), SLOT_DZ, F_SLOT, BLOW_EVERY))
    g.go_to(*N[0])
    g.line(z=Z_RAMP0, f=F_DOWN)
    z = 0.0
    g.line(z=z, f=F_DOWN)
    per = int(round(BLOW_EVERY / SLOT_DZ))
    for i, zl in enumerate(lv):
        g.run(N[:kend + 1], z, zl, F_SLOT)                  # in, ramping down 0.2 to the slot's end
        g.run(np.vstack([N[kend:], N[:1]]), zl, zl, F_SLOT)  # out at the level, back to the mouth
        z = zl
        if (i + 1) % per == 0 and i < len(lv) - 1:
            blow(g, N[0][0], N[0][1], z)
    g.rapid(z=Z_TRAV)


def windows_op(g, p, z_thru):
    s = p['slot']
    lv = levels(z_thru, SLOT_DZ)
    per = int(round(BLOW_EVERY / SLOT_DZ))
    g.comment('%s 5/6 - THE TWO NUT WINDOWS 7.0 x 4.0, the cutter\'s own corners, from the neck: %d levels of %.1f at '
              'F%d, round each window at its finished size, lifting clear every %.0f mm. LUBRICATE'
              % (p['name'], len(lv), SLOT_DZ, F_SLOT, BLOW_EVERY))
    for w in s['windows']:
        L_ = w['loop']
        c = w['centre']
        g.go_to(*c)
        g.line(z=Z_RAMP0, f=F_DOWN)
        g.line(z=0.0, f=F_DOWN)
        for i, zl in enumerate(lv):
            g.line(z=zl, f=F_DOWN)                           # down the neck, cut through already: air
            g.line(*L_[0], f=F_SLOT)
            g.run(L_, zl, zl, F_SLOT, closed=True)
            g.line(*c, f=F_SLOT)
            if (i + 1) % per == 0 and i < len(lv) - 1:
                blow(g, c[0], c[1], zl)
        g.rapid(z=Z_TRAV)


def freeing_op(g, ps, z_skin, z_thru):
    lv = levels(z_thru, SLOT_DZ, z_skin)
    z = z_skin
    for zl in lv:
        g.comment('6/6 - FREEING, every mount - lap down to Z%s at the finished size, F%d' % (f4(zl), F_SLOT))
        for p in ps:
            F_ = p['loops']['F']
            g.go_to(*F_[0])
            g.line(z=z, f=F_DOWN)                            # down the lap already cut to here
            g.run(F_, z, zl, F_SLOT, closed=True)
            if zl == lv[-1]:
                g.run(F_, zl, zl, F_SLOT, closed=True)
            g.rapid(z=Z_TRAV)
        z = zl


# ---------------------------------------------------------------- the program -------------------------------------
def heights():
    floor = round(-(T - WEB), 4)
    return floor, round(-(T - SKIN), 4), round(-(T + THRU_UNDER), 4)


def header(name, blank, ps, minutes, lifts=()):
    floor, z_skin, z_thru = heights()
    Wb, Lb = blank
    where = '; '.join('%s centre X%.1f Y%.1f%s' % (p['name'], p['centre'][0], p['centre'][1],
                                                   ', turned 180' if p['rot'] else '') for p in ps)
    L = [
        '(WING MOUNT%s WITH HANGER%s, 10 mm 6061 - %s - ONE SETUP, T1 ONLY, no tool change after the first)'
        % ('S x2' if len(ps) > 1 else ' x1', 'S' if len(ps) > 1 else '', name),
        '(BLANK %.1f x %.1f x %.2f, X x Y, LONG SIDE ALONG Y. FRONT FACE UP: the plate\'s own rear face on the bed, on tape)'
        % (Wb, Lb, T),
        '(X0 Y0 = THE BLANK\'S FRONT-LEFT CORNER. Z0 = THE TOP OF THE PLATE. Built for a %.2f plate: web floor Z%s, %.1f '
        'over the bed. MEASURE THE PLATE: off by more than 0.05, rebuild with mount_nc.py --plate <mm>)' % (T, f4(floor), WEB),
        '(CLAMPS: toes no more than %g mm in from the front and back edges, no taller than %.0f over the plate - the collet '
        'nut passes %.1f over it at the deepest cut. Every cut stays %g clear of the toes, %g from those edges, and %.1f '
        'inside the left and right edges)'
        % (CLAMP_BAND, CLAMP_MAX, STICK_OUT + z_thru, CLAMP_GAP, CLAMP_BAND + CLAMP_GAP, EDGE),
        '(%s)' % where,
        '(TOOL: T1 Makera single-flute O-flute 3.175 x 12, 20 out of the collet; deepest Z%s, %.1f of flute to spare)'
        % (f4(z_thru), FLUTE + z_thru),
        '(ORDER per mount: 1 web step - 2 ear holes - 3 outline channel and its finishing lap - 4 T-slot neck from the foot - '
        '5 nut windows - then 6 the freeing laps LAST over %s, to Z%s)' % ('both' if len(ps) > 1 else 'it', f4(z_thru)),
        '(LUBRICANT: aluminium - a drop of WD-40 or cutting fluid on the cut before each mount, and in the T-slot and windows '
        'at each lift; air on throughout, M7)',
        '(T-SLOT AND WINDOWS: 0.2 a level; the bit lifts clear every 2 mm with a slow 6 s rise. At each lift pause the job, '
        'blow the chips out of the slot, add a drop of lubricant, resume. Packed chips there break the bit. NOTHING STOPS '
        'BY ITSELF: there are %d lifts, each marked LIFT n of %d in the file, at about minute %s)'
        % (len(lifts), len(lifts), lift_list(lifts)),
        '(BEFORE: face nothing; check the plate is flat on the tape. AFTER: deburr the bed-side edges, the windows\' edges '
        'so the nuts slide in, and the flare\'s 0.8 tip. NOTHING IS TAPPED: square M3 nuts DIN 562 go in the windows)',
        '(TIME: about %.0f min at the program\'s feeds - the Carvera\'s own estimate is the real one. '
        'README: hardware/cnc/wing_mount/README.md)' % minutes]
    for t in L:
        assert t.count('(') == 1 and t.count(')') == 1, t
    return L


def lift_list(lifts):
    """The lifts' minutes, runs of them as 'a-b'."""
    out, run = [], []
    for m in lifts:
        if run and m - run[-1] > 3.0:
            out.append(run)
            run = []
        run.append(m)
    if run:
        out.append(run)
    return '; '.join('%.0f' % r[0] if len(r) == 1 else '%.0f-%.0f, %d of them' % (r[0], r[-1], len(r)) for r in out)


def build(ps, blank, prog, minutes=0.0):
    floor, z_skin, z_thru = heights()
    g = G()
    g.lines = ['G90 G94', 'G17', 'G21']
    g.tool(1, S_CUT, 'T1 - Makera single-flute O-flute 3.175 x 12, aluminium, the whole program')
    for p in ps:
        web_op(g, p, floor)
        ears_op(g, p, floor, z_thru)
        channel_op(g, p, z_skin)
        neck_op(g, p, z_thru)
        windows_op(g, p, z_thru)
    freeing_op(g, ps, z_skin, z_thru)
    g.end_tool()
    g.lines += ['G28', 'M30']
    lifts = lift_times(g.lines)
    lines = header(os.path.splitext(os.path.basename(prog))[0], blank, ps, minutes, lifts) + g.lines
    H.Z_BOTTOM = z_thru - 0.05
    H.write_program(prog, lines, blank[0], blank[1])
    return prog


def prepare(ps):
    for p in ps:
        loc = MG.analyse(MG.placed(p['part'], 0, 0.0, 0.0))     # the STEP's own frame: the block above its wall
        p['rows'], p['wall_fin'], p['ybot'], p['ring'] = wall_rows(loc)
        p['xf'] = make_xf(p)
        assert np.allclose(p['xf'](loc['outline'][:50]), p['outline'][:50], atol=1e-4) or \
            np.min(np.hypot(*(p['xf'](loc['outline'][:1]) - p['outline']).T)) < 1e-4
        p['slot'] = slot_loops(p)
        p['loops'] = outline_loops(p)


def time_of(prog):
    import contextlib
    import io
    import nc_time
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        tot = nc_time.report(prog, True)
    return sum(v[1] for v in tot.values()), buf.getvalue()


def make(which, stock=None):
    ps = parts_for(which)
    blank, need = layout(ps, stock)
    prepare(ps)
    tag = {'pair': 'wing_mounts_x2_R_and_L', 'R': 'wing_mount_R_alone', 'L': 'wing_mount_L_alone'}[which]
    os.makedirs(OUT, exist_ok=True)
    suffix = '' if abs(T - 10.0) < 1e-9 else '_plate%.2f' % T
    prog = os.path.join(OUT, '%s_blank%gx%g_10mm_T1%s.cnc' % (tag, blank[0], blank[1], suffix))
    build(ps, blank, prog)
    minutes, _ = time_of(prog)
    build(ps, blank, prog, minutes + 1.0)                  # + 1 min for the one tool load
    minutes, report = time_of(prog)
    return dict(which=which, tag=tag, prog=prog, ps=ps, blank=blank, need=need, minutes=minutes + 1.0, time_report=report)


def main():
    global T, CLAMP_BAND
    ap = argparse.ArgumentParser()
    ap.add_argument('--plate', type=float, default=10.0, help='the plate as measured, mm (default 10.0)')
    ap.add_argument('--stock', type=float, nargs=2, metavar=('X', 'Y'), help='the blank as measured (only with --only)')
    ap.add_argument('--only', choices=('pair', 'R', 'L'), help='build one program')
    ap.add_argument('--clamp', type=float, default=CLAMP_BAND, help='how far the clamp toes reach in from the front and '
                    'back edges, mm (default 6); the cuts stay 2 clear of them')
    a = ap.parse_args()
    T = a.plate
    CLAMP_BAND = a.clamp
    assert 3.0 <= CLAMP_BAND <= 15.0, CLAMP_BAND
    assert 9.6 <= T <= 10.4, T
    assert a.stock is None or a.only, '--stock needs --only: each program has its own blank'
    import mount_check as MC
    bad = []
    for which in ([a.only] if a.only else ['pair', 'R', 'L']):
        job = make(which, tuple(a.stock) if a.stock else None)
        rep = MC.check(job, sys.modules[__name__])
        bad += rep['problems']
        print(json.dumps({k: v for k, v in rep.items() if k not in ('height_map',)}, indent=1)[:4000])
        if os.path.exists(GAZE_PY):
            subprocess.run([GAZE_PY, '-I', os.path.join(HERE, 'mount_sheet.py'), rep['sheet_data']], check=True)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
