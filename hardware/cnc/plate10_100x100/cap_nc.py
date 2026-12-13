"""The left front cap from the back half of the 100 x 100 x 10.3 plate: the front side after the mounts (file 2), then
the plate turned like a page and the cap faced to 5.00 from its underside, its underside features cut and the cap freed
(file 3).

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/plate10_100x100/cap_nc.py [--plate-t 10.30] [--plate-x 100.0]
                                                                                 [--no-check]

File 2 is the reviewed cap_L_2a, 2b and 2c (../wing_alu5/nc/cap_L/) up to and including 2c's lap to Z-4.40, every X
moved by the blank width (as ../wing_alu5/cap_one_file_per_side.py does) and then turned and placed as layout.json says.
File 3 is a facing pocket and freeing laps made here, round the reviewed cap_L_1 turned into the rear-up plate with every
cutting Z lowered by plate-t - 5.00. The turned moves are proved by reading the posted files back; everything is then
simulated from the posted files (check_cap.json) and drawn (sheet_cap.py). Why it is built this way: README.md.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
from decimal import Decimal

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CNC = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(CNC, 'wing_alu5'))
from ncgeom import code_of, moves as nc_moves, turn_point, turn_vec   # noqa: E402
from mounts_nc import PLAIN, num, turn_line                          # noqa: E402
import alu5_lib as A                                                  # noqa: E402
import alu5_nc as N                                                   # noqa: E402
from alu5_lib import BP, H, R1, GIZMO                                 # noqa: E402

SRC = os.path.join(CNC, 'wing_alu5', 'nc', 'cap_L')
S1 = 'cap_L_1_UNDERSIDE_UP_nut_pockets_holes_lightening_T1.cnc'
S2 = ['cap_L_2a_TOP_UP_chamfer_T3.cnc', 'cap_L_2b_TOP_UP_engraving_fan_T2_OPTIONAL.cnc', 'cap_L_2c_TOP_UP_outline_LAST_T1.cnc']
FILE1 = 'plate10_1_FRONT_UP_file1_both_mounts_T1_plate10.30.cnc'
FILE2 = 'plate10_2_FRONT_UP_file2_cap_front_T3_T2_T1.cnc'
FILE2N = 'plate10_2_FRONT_UP_file2_cap_front_no_engraving_T3_T1.cnc'
FILE3 = 'plate10_3_REAR_UP_cap_facing_underside_freeing_T1.cnc'
GAZE_PY = os.path.expanduser('~/.local/share/crown-gaze-venv/bin/python')

CAP_T = Decimal('5.00')            # the cap, as reviewed
LAST_FRONT = '-4.40'               # 2c is kept up to and including its freeing lap to this Z
SKIN = 5.00 - 4.40                 # the cap's edge left joined by side 1 under the front channel, at its thinnest
SKIN_MAX = 5.00 - 4.20             # and at its thickest: 2c's lap to Z-4.40 is a ramp from Z-4.20, README
PAST = 0.10                        # the freeing laps go this far past the skin
FREE_OFF = A.STOCK                 # the freeing laps run 0.15 outside the finished size: the channel's inner loop
RING_OFF = R1 + A.STOCK + A.CHANNEL   # the facing pocket's ring: the channel's outer loop, so its wall is the channel's
LEVEL_MAX = 1.9                    # facing levels no deeper than the adaptive preset's 1.9
REVIEWED_ROW = (1.66, 0.32)        # the mount's web step, as cut: 1.66 a level, rows 0.32 apart, F690
F_FACE = 690
PEAK = 1.2                         # the loops' widest side cut over 1 mm, measured by check_cap: 1.19 x the step
LEAD = 4.0                         # each facing loop is stepped into over 4 mm, blended from the one before
FRONT_TOES, BACK_TOES, CLAMP_GAP = 6.0, 14.0, 2.0
Z_KEEP = 1.0                       # in the turned cap_L_1, Z at or over this stays; every lower Z is lowered
JOIN_EPS = 0.005
T_REBUILD, X_REBUILD = 0.03, 0.10   # measured plate off by more than these: rebuild before file 3, README


def dec(v):
    return Decimal(str(v))


# ---------------------------------------------------------------- reading the reviewed files --------------------
def read(name):
    return open(os.path.join(SRC, name)).read().splitlines()


def body_from_g90(ls):
    a = next(i for i, l in enumerate(ls) if l.startswith('G90'))
    return ls[a:]


def x_shift(line, W):
    """Every X word on the line's code moved by W (Decimal)."""
    k = line.find('(')
    c, com = (line, '') if k < 0 else (line[:k], line[k:])
    return re.sub(r'X([-+]?\d*\.?\d+)', lambda m: 'X' + num(Decimal(m.group(1)) + W), c) + com


def lowered(line, dz):
    """Z words under Z_KEEP lowered by dz on the code; Z values in the comment the same, so it still reads true."""
    k = line.find('(')
    c, com = (line, '') if k < 0 else (line[:k], line[k:])
    f = lambda m: 'Z' + (num(Decimal(m.group(1)) - dz) if Decimal(m.group(1)) < Decimal(str(Z_KEEP)) else m.group(1))
    c = re.sub(r'Z([-+]?\d*\.?\d+)', f, c)
    com = re.sub(r'Z(-\d+\.\d+)', lambda m: 'Z%.2f' % (float(m.group(1)) - float(dz)), com)
    return c + com


# ---------------------------------------------------------------- the frames ---------------------------------------
class Frames:
    """STEP -> the reviewed top-up blank (alu5_nc.place, as job_cap) -> the plate front up (layout.json) -> the plate
    rear up (turned like a page about Y: X -> PX - X)."""
    def __init__(self, PX, PY, T):
        self.L = json.load(open(os.path.join(HERE, 'layout.json')))
        self.PX, self.PY, self.T = PX, PY, T
        self.w, self.h = self.L['blanks']['cap_L']
        pl = self.L['parts']['cap_L']
        self.k, self.ox, self.oy = pl['turn'], pl['ox'], pl['oy']
        assert self.k == 1, 'the cap is laid out turned once; this script is written for that'
        self.p = A.load('cap', 'L')
        x0, y0, x1, y1 = self.p['bbox']
        N.place(self.p, (self.w - (y1 - y0)) / 2, self.h / 2, True)
        # cap_L_1's own frame is the top-up blank turned like a page: x1 = w - x. On the rear-up plate that is a
        # quarter turn the other way: (x1, y1) -> (y1 + ox3, w - x1 + oy3)
        self.ox3 = float(dec(PX) - dec(self.h) - dec(self.ox))     # in Decimal, so the words carry no float noise
        self.oy3 = self.oy

    def blank_to_front(self, q):
        x, y = turn_point(self.k, self.w, self.h, q[0], q[1])
        return (x + self.ox, y + self.oy)

    def front(self, q):
        return self.blank_to_front(self.p['f2'](q))

    def rear(self, q):
        x, y = self.front(q)
        return (self.PX - x, y)

    def s1_to_rear(self, q):
        x, y = turn_point(3, self.w, self.h, q[0], q[1])
        return (x + self.ox3, y + self.oy3)


# ---------------------------------------------------------------- file 2: the front side ---------------------------
def front_comment(l):
    l = l.replace('1.0 over the bed', '1.0 over the cap underside, 6.3 over the bed')
    m = re.match(r'^\(Freeing, all parts - lap down to Z(-[\d.]+) at the finished size, F(\d+)\)$', l)
    if m:
        l = ('(Channel deepened at the finished size - lap down to Z%s, F%s - NOT THROUGH: the cap edge stays joined till '
             'file 3)' % (m.group(1), m.group(2)))
    return l


def build_front(F, engraving):
    W = dec(F.w)
    names = [S2[0]] + ([S2[1]] if engraving else []) + [S2[2]]
    src_code, out = [], []
    for n_, name in enumerate(names):
        ls = read(name)
        part = body_from_g90(ls)
        if name == S2[2]:
            cut = next(i for i, l in enumerate(part) if l.startswith('(Freeing, all parts - lap down to Z') and
                       float(re.search(r'Z(-[\d.]+)', l).group(1)) < float(LAST_FRONT) - 1e-9)
            assert part[cut - 1] == 'G0 Z2', part[cut - 1]
            c = max(i for i, l in enumerate(part) if l.strip() == 'G0 Z20.0')
            assert part[c:] == ['G0 Z20.0', 'M400', 'M9', 'M5', 'M400', 'M852', 'G28', 'M30'], part[c:]
            part = part[:cut] + part[c:]
        else:
            assert part[-2:] == ['G28', 'M30'], part[-3:]
            part = part[:-2]
        src_code += part
        out.append('(=== %d of %d: %s%s)' % (n_ + 1, len(names), name.replace('.cnc', ''),
                                           ', up to and including its lap to Z%s' % LAST_FRONT if name == S2[2] else ''))
        for l in part:
            l2 = turn_line(x_shift(l, W), F.k, W, dec(F.h), dec(F.ox), dec(F.oy))
            out.append(front_comment(l2) if l2.startswith('(') else l2)
    return src_code, out


def prove_front(F, src, new):
    """Read both back: every move of the new file is the reviewed one with X + w, turned once and placed."""
    a = list(nc_moves(src))
    b = list(nc_moves([l for l in new if not l.startswith('(=== ')]))
    assert len(a) == len(b), (len(a), len(b))
    worst = 0.0
    for m0, m1 in zip(a, b):
        g0, _, _, _, x1, y1, z1, i, j, f, n = m0
        G0, _, _, _, X1, Y1, Z1, I, J, Fe, _ = m1
        assert g0 == G0 and z1 == Z1 and f == Fe, (n, m0, m1)
        if x1 is not None:
            ex, ey = F.blank_to_front((x1 + F.w, y1))
            ei, ej = turn_vec(F.k, i, j)
            d = max(abs(ex - X1), abs(ey - Y1), abs(ei - I), abs(ej - J))
            worst = max(worst, d)
            assert d < 1e-9, (n, m0, m1)
    plain = lambda ls: [code_of(l) for l in ls if code_of(l) and not re.search(r'[XYIJ]', code_of(l))]
    assert plain(src) == plain(new)
    return len(a), worst


# ---------------------------------------------------------------- file 3: the rear side ----------------------------
def point_along(prims, s):
    for p in prims:
        L_ = p.length()
        if s <= L_:
            return p.at(s / L_ if L_ > 0 else 0.0)
        s -= L_
    return prims[-1].p1


def loop_from(prims, pt):
    return A.no_slivers(BP.rotate_to(prims, pt))


def facing_geometry(F, depth):
    """The ring (the channel's outer loop) and the loops inside it, each STEP outline offset, mapped to the rear,
    clockwise there (the island inside on the cutter's right: climb). Rows: depth x step no more than the mount's."""
    nlev = int(math.ceil(depth / LEVEL_MAX - 1e-9))
    dl = depth / nlev
    step = min(REVIEWED_ROW[1], math.floor(REVIEWED_ROW[0] * REVIEWED_ROW[1] / dl / PEAK * 100 + 1e-9) / 100)
    m = lambda prims: A.oriented(A.mapped(prims, F.rear, -1), False)
    ring = m(A.offset(F.p['outline'], RING_OFF))
    loops, s = [], RING_OFF - step
    while True:
        try:
            o = A.offset(F.p['outline'], s)
        except Exception:
            break
        if not o or abs(BP.signed_area(o)) < 0.02:
            break
        loops.append(m(o))
        s -= step
    return ring, loops, nlev, dl, step, s + step


def facing_op(g, ring, loops, levels_z, step, dl):
    """README, "The facing pocket". The ring and loops come clockwise; the loops alternate, clockwise then
    anticlockwise, as the mount's web rows zigzag, so each loop starts beside the last on the ring's longest side."""
    longest = max(range(len(ring)), key=lambda i: ring[i].length() if ring[i].kind == 'L' else 0)
    ring = loop_from(ring, ring[longest].at(0.5))
    start = ring[0].p0
    g.comment('a. FACING POCKET to Z%.2f, the cap underside: the cap outline grown to the channel outer wall, %d levels of %.2f;'
              ' each level a ring round the pocket as a slot, ramped %.1f a lap at F%d, then %d loops %.2f apart inward at '
              'F%d, each stepped into along the long side' % (levels_z[-1], len(levels_z), dl, A.LEVEL, A.F_SLOT, len(loops),
                                                             step, F_FACE))
    g.go_to(*start)
    g.line(z=A.Z_RAMP0, f=A.F_DOWN)
    z, ztop = A.Z_RAMP0, 0.0
    rev = lambda q: [p.reversed() for p in reversed(q)]
    for li, zl in enumerate(levels_z):
        g.comment('facing level %d of %d, Z%.2f: the ring, %.1f a lap, then the loops' % (li + 1, len(levels_z), zl, A.LEVEL))
        for zn in A.levels(z, zl, A.LEVEL):            # level 1 from Z0.5, air included: never more than 0.2 a lap
            g.path(ring, z, zn, A.F_SLOT)
            z = zn
        g.path(ring, zl, zl, A.F_SLOT)
        prev, cw_prev = ring, True
        for k, lp in enumerate(loops, 1):
            cw = k % 2 == 0
            # the step in: along the last loop and the next at once, blended from one to the other over up to LEAD of
            # straight side, so the cutter's inner edge moves in by the step gradually
            pd = loop_from(prev if cw == cw_prev else rev(prev), prev[0].p0)
            r = loop_from(lp if cw else rev(lp), prev[0].p0)
            st = min(p.length() if p.kind == 'L' else 0.0 for p in (pd[0], r[0]))
            ln = min(LEAD, st) if st >= 1.0 else min(LEAD, sum(p.length() for p in r) / 3, sum(p.length() for p in pd) / 3)
            n = max(4, int(math.ceil(ln / 0.25)))
            for i in range(1, n + 1):
                t = i / n
                a, b = point_along(pd, ln * t), point_along(r, ln * t)
                g.line(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, f=F_FACE)
            r = loop_from(r, point_along(r, ln))
            g.path(r, zl, zl, F_FACE)
            prev, cw_prev = r, cw
        g.line(*start, f=F_FACE)
        ztop = zl
    g.rapid(z=A.Z_TRAV)


def freeing_op(g, loop, z_from, z_to):
    laps = A.levels(z_from, z_to, A.FREE_DZ)
    loop = A.no_slivers(loop)
    start = loop[0].p0
    z = z_from
    for n_, zl in enumerate(laps):
        last = n_ == len(laps) - 1
        g.comment('Freeing lap %d of %d - down to Z%.2f, %.2f outside the finished size, F%d%s'
                  % (n_ + 1, len(laps), zl, FREE_OFF, A.F_SLOT,
                     ', then once round flat: THE CAP IS FREE AFTER THIS LAP' if last else ''))
        g.go_to(*start)
        g.line(z=z, f=A.F_DOWN)
        g.path(loop, z, zl, A.F_SLOT)
        if last:
            g.path(loop, zl, zl, A.F_SLOT)
        g.rapid(z=A.Z_TRAV)
        z = zl
    return laps


def turned_s1(F, dz):
    """cap_L_1's body turned into the rear-up plate, cutting Z lowered by dz. Returns (source body, new body)."""
    ls = read(S1)
    a = next(i for i, l in enumerate(ls) if l.startswith('G90'))
    b = next(i for i, l in enumerate(ls) if i > a and l.strip() == 'G0 Z20')
    c = max(i for i, l in enumerate(ls) if l.strip() == 'G0 Z20.0')
    pre, body, end = ls[a:b + 1], ls[b + 1:c], ls[c:]
    assert end == ['G0 Z20.0', 'M400', 'M9', 'M5', 'M400', 'M852', 'G28', 'M30'], end
    new = []
    for l in body:
        l2 = lowered(turn_line(l, 3, dec(F.w), dec(F.h), dec(F.ox3), dec(F.oy3)), dz)
        m = re.search(r'at X([\d.]+) Y([\d.]+)', l2) if l2.startswith('(') else None
        if m:
            x, y = F.s1_to_rear((float(m.group(1)), float(m.group(2))))
            l2 = l2.replace(m.group(0), 'at X%.2f Y%.2f' % (x, y))
        new.append(l2)
    return pre, body, new


def prove_s1(F, src, new, dz):
    a = list(nc_moves(src))
    b = list(nc_moves(new))
    assert len(a) == len(b), (len(a), len(b))
    worst, low = 0.0, 0
    for m0, m1 in zip(a, b):
        g0, _, _, _, x1, y1, z1, i, j, f, n = m0
        G0, _, _, _, X1, Y1, Z1, I, J, Fe, _ = m1
        assert g0 == G0 and f == Fe, (n, m0, m1)
        ez = z1 if z1 is None or z1 >= Z_KEEP else z1 - float(dz)
        low += z1 is not None and z1 < Z_KEEP
        assert (ez is None and Z1 is None) or abs(ez - Z1) < 1e-9, (n, m0, m1)
        if x1 is not None:
            ex, ey = F.s1_to_rear((x1, y1))
            ei, ej = turn_vec(3, i, j)
            d = max(abs(ex - X1), abs(ey - Y1), abs(ei - I), abs(ej - J))
            worst = max(worst, d)
            assert d < 1e-9, (n, m0, m1)
    plain = lambda ls: [code_of(l) for l in ls if code_of(l) and not re.search(r'[XYIJZ]', code_of(l))]
    assert plain(src) == plain(new)
    return len(a), worst, low


# ---------------------------------------------------------------- headers -----------------------------------------
def hdr(lines):
    out = ['(%s)' % s for s in lines]
    for s in out:
        assert PLAIN.match(s), s
    return out


def cut_box(lines, zmax=0.0):
    """Tool-centre extents of every move below zmax, plus R1: what the cutter can touch."""
    xs, ys, zs = [], [], []
    for tool, mode, pts, raw, n in moves_lines(lines, 0.2):
        if mode == 0:
            continue
        c = pts[pts[:, 2] < zmax]
        if len(c):
            xs += [c[:, 0].min(), c[:, 0].max()]
            ys += [c[:, 1].min(), c[:, 1].max()]
            zs.append(c[:, 2].min())
    return (min(xs) - R1, max(xs) + R1, min(ys) - R1, max(ys) + R1, min(zs))


# ---------------------------------------------------------------- simulation helpers -------------------------------
def moves_lines(lines, step=0.05, tool=None):
    """alu5_lib.moves over a list of lines, with the line number: (tool, mode, points, raw, line number)."""
    out, mode, pos = [], 0, None
    for ln, raw in enumerate(lines, 1):
        s = re.sub(r'\(.*?\)', '', raw).strip().upper()
        m = re.search(r'T(\d+)M6', s)
        if m:
            tool, pos = int(m.group(1)), None
            continue
        for gg in re.findall(r'\bG(\d+)', s):
            if int(gg) in (0, 1, 2, 3):
                mode = int(gg)
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZIJ])' + A.NUM, s))
        if not any(k in w for k in 'XYZ') or s.startswith('G28'):
            continue
        p0 = pos or (w.get('X', 0.0), w.get('Y', 0.0), w.get('Z', A.Z_TRAV))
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
        out.append((tool, mode, pts, raw, ln))
        pos = p1
    return out


def run(sim, mv, dx=0.0):
    """Sim.run over already-read moves: T1 runs swept together, the cone bits run by run with their shank checked."""
    rep = dict(rapid_xy_below_2=0, rapid_end_below_1=0)
    blocks = []
    for tool, mode, pts, raw, n in mv:
        if dx:
            pts = pts.copy()
            pts[:, 0] += dx
        if mode == 0:
            if (np.ptp(pts[:, 0]) > 1e-6 or np.ptp(pts[:, 1]) > 1e-6) and pts[:, 2].min() < A.Z_TRAV - 1e-6:
                rep['rapid_xy_below_2'] += 1
            if pts[-1, 2] < A.Z_NEAR - 1e-6:
                rep['rapid_end_below_1'] += 1
            continue
        c = pts[pts[:, 2] < 0.05]
        if not len(c):
            continue
        if blocks and blocks[-1][0] == tool:
            blocks[-1][1].append(c)
        else:
            blocks.append((tool, [c]))
    for tool, cs in blocks:
        if tool == 1:
            sim.stamp(1, np.concatenate(cs))
        else:
            for c in cs:
                sim.stamp(tool, c, check_shank=True)
    return rep


def new_sim(PX, PY, px):
    s = A.Sim(PX + px / 2, PY + px / 2, px)
    return s


def joined(lo, hi, sl, seed):
    """Is the cap joined to the frame? Columns hold metal from lo to hi; two neighbours are one piece where their
    spans overlap by more than JOIN_EPS. Crop sl round the cap; the frame is whatever reaches the crop's border."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    l, h = lo[sl], hi[sl]
    mat = (h - l) > JOIN_EPS
    idx = np.arange(l.size).reshape(l.shape)
    rows, cols = [], []
    for a, b in (((slice(None, -1), slice(None)), (slice(1, None), slice(None))),
                 ((slice(None), slice(None, -1)), (slice(None), slice(1, None)))):
        ov = (np.minimum(h[a], h[b]) - np.maximum(l[a], l[b]) > JOIN_EPS) & mat[a] & mat[b]
        rows.append(idx[a][ov])
        cols.append(idx[b][ov])
    r, c = np.concatenate(rows), np.concatenate(cols)
    G = coo_matrix((np.ones(len(r), bool), (r, c)), shape=(l.size, l.size))
    nc, lab = connected_components(G, directed=False)
    lab = lab.reshape(l.shape)
    border = np.zeros(l.shape, bool)
    border[0, :] = border[-1, :] = border[:, 0] = border[:, -1] = True
    frame = set(np.unique(lab[border & mat]).tolist())
    si, sj = seed[0] - sl[0].start, seed[1] - sl[1].start
    assert mat[si, sj], 'the seed is not in metal'
    return lab[si, sj] in frame, lab, mat, lab[si, sj]


# ---------------------------------------------------------------- build ---------------------------------------------
def build(PX, T, check=True):
    t0 = time.time()
    L = json.load(open(os.path.join(HERE, 'layout.json')))
    PY = L['plate']['y']
    if abs(L['plate']['t'] - T) > 1e-9:
        print('NOTE: layout.json and file 1 are for a %.2f plate; file 3 is built for %.2f' % (L['plate']['t'], T))
    F = Frames(PX, PY, T)
    dz = dec(T) - CAP_T
    depth = float(dz)
    z_skin_rear = -(T - 5.00 + SKIN_MAX)            # the front channel's floor where it is shallowest, seen from the rear
    z_free = round(z_skin_rear - PAST, 4)
    assert depth > 0 and z_free < -depth
    os.makedirs(os.path.join(HERE, 'nc'), exist_ok=True)
    lube = 'LUBRICANT: brush WD-40 or cutting fluid on the cut before each tool and again halfway; air blast on, M7'
    out = {}
    # ---- file 2, both forms
    proofs = {}
    for eng, fname in ((True, FILE2), (False, FILE2N)):
        src, body = build_front(F, eng)
        proofs[fname] = prove_front(F, src, body)
        bx = cut_box(body)
        tools = 'T3, T2, T1' if eng else 'T3, T1'
        h = hdr([
            'WING LEFT FRONT CAP on the 100 x 100 x %.2f plate - FILE 2, THE PLATE FRONT FACE UP, run straight after file 1 '
            'WITHOUT MOVING THE PLATE - %schamfer T3, %soutline channel T1 - THE CAP STAYS JOINED TO THE PLATE: file 3 faces '
            'it to 5.00 from the rear and frees it' % (T, '' if eng else 'WITHOUT THE ENGRAVING - ',
                                                          'fan engraving T2, ' if eng else ''),
            'X0 Y0 = THE PLATE FRONT-LEFT CORNER, the same zero as file 1: do not re-zero XY. Z0 = THE TOP OF THE PLATE = '
            'the cap front face, as file 1. The machine measures each tool at its tool change',
            'MEASURE FIRST: nothing new for this file. Before file 3, measure the plate thickness and width: README',
            'THE CUTS: the cap lies across the back of the plate, X%.2f to X%.2f, Y%.2f to Y%.2f, deepest Z%.2f. That leaves '
            '%.2f to %.2f of the cap edge joined all round under the channel, and %.2f of plate under the cap'
            % (bx[0], bx[1], bx[2], bx[3], bx[4], SKIN, SKIN_MAX, T - 5.0),
            'HOLDING: as file 1 - tape under the whole plate, front clamps toes no more than %.0f in, back clamps toes no '
            'more than %.0f in, no taller than 8 over the plate. These cuts stay %.1f off the front band and %.1f off the '
            'back band' % (FRONT_TOES, BACK_TOES, bx[2] - FRONT_TOES, PY - BACK_TOES - bx[3]),
            'ORDER: T3 the 1.0 top chamfer round the outline - %sT1 the outline channel 4.4 wide to Z-4.00, its finishing '
            'lap, then laps at the finished size to Z-4.20 and Z-4.40. The same moves as the reviewed cap_L_2a, %s2c, '
            'turned and placed; 2c stops before its laps to Z-4.60, -4.80 and -5.15' % (
                'T2 the fan engraving - ' if eng else '', '2b, ' if eng else ''),
            'THE MACHINE STOPS AT EACH TOOL CHANGE: %s' % tools,
            lube,
            'AFTER: lift the two freed mounts out, take the clamps off, peel the plate off the tape. DEBURR THE FRONT FACE '
            'EDGES of the channel and the mount holes FLAT - they sit on the tape for file 3 and a burr tilts the plate - '
            'and clean both faces. Then turn the plate like a page, left and right swap and the front edge stays the '
            'front, for file 3 on fresh tape',
            'TIME_PLACEHOLDER'])
        lines = h + body
        H.Z_BOTTOM = -4.45
        H.check_travel(lines, fname, PX, PY)
        path = os.path.join(HERE, 'nc', fname)
        open(path, 'w').write('\n'.join(lines) + '\n')
        out[fname] = dict(path=path, box=bx)
    # ---- file 3
    ring, loops, nlev, dl, step, s_last = facing_geometry(F, depth)
    levels_z = [round(-depth * (k + 1) / nlev, 4) for k in range(nlev)]
    pre, s1_src, s1_new = turned_s1(F, dz)
    proofs[FILE3] = prove_s1(F, s1_src, s1_new, dz)
    free_loop = A.oriented(A.mapped(A.offset(F.p['outline'], R1 + FREE_OFF), F.rear, -1), False)
    g = BP.G()
    g.lines = list(pre[:3])
    g.tool(1, A.S_CUT, 'T1 - Makera single-flute O-flute 3.175 x 12, aluminium: the facing pocket, the underside features, '
                       'the freeing laps')
    g.add('(=== a of c: FACING POCKET, the cap underside to Z%.2f)' % levels_z[-1])
    facing_op(g, ring, loops, levels_z, step, dl)
    g.add('(=== b of c: UNDERSIDE FEATURES - the reviewed cap_L_1, turned onto the rear-up plate, every cutting Z %s lower)'
          % num(dz))
    g.lines += s1_new
    last_move = [l for l in s1_new if re.search(r'[XYZ]', code_of(l))][-1]
    assert last_move == 'G0 Z2' and s1_new[-1] == 'S%d M3' % A.S_CUT, s1_new[-3:]
    g.pos, g.feed = (None, None, A.Z_TRAV), None
    g.add('(=== c of c: FREEING LAPS, LAST - from Z%.2f to Z%.2f, through the %.2f to %.2f skin into the channel cut from the front)'
          % (-depth, z_free, SKIN, SKIN_MAX))
    laps = freeing_op(g, free_loop, -depth, z_free)
    g.end_tool()
    g.lines += ['G28', 'M30']
    body3 = g.lines
    bx3 = cut_box(body3)
    bx1 = cut_box(open(os.path.join(HERE, 'nc', FILE1)).read().splitlines())
    touch = (round(bx3[0] / 2), round((bx1[3] + PY - BACK_TOES) / 2))   # uncut both faces, clear of cuts and bands
    fa = cut_box([l for l in body3[:body3.index(next(l for l in body3 if l.startswith('(=== b of c'))) + 1]])
    h3 = hdr([
        'WING LEFT FRONT CAP on the 100 x 100 x %.2f plate - FILE 3, THE PLATE REAR FACE UP, turned like a page after file '
        '2 - FACING POCKET to 5.00, UNDERSIDE NUT POCKETS, BLIND HOLES AND LIGHTENING POCKET, FREEING LAPS - T1 ONLY' % T,
        'X0 Y0 = THE PLATE FRONT-LEFT CORNER AS IT NOW LIES, the corner that was front-right in files 1 and 2. Z0 = THE '
        'REAR FACE, NOW UP: touch off WITH THE CLAMPS ON AND TIGHT, on the uncut rear face left of the cap, near X%d Y%d'
        % touch,
        'MEASURE FIRST: BUILT FOR A PLATE %.2f THICK AND %.2f WIDE IN X. Thickness off by more than %.2f or width off by '
        'more than %.2f: rebuild with cap_nc.py --plate-t T --plate-x X. The width sets where the cap is found after '
        'the turn, the thickness sets the cap thickness and the freeing depth' % (T, PX, T_REBUILD, X_REBUILD),
        'THE CUTS: X%.2f to X%.2f, Y%.2f to Y%.2f. The facing pocket goes to Z%.2f, the cap underside, never deeper; the '
        'blind holes reach Z%.2f; the freeing laps go to Z%.2f, %.2f past the shallowest floor of the channel cut from the front'
        % (bx3[0], bx3[1], bx3[2], bx3[3], -depth, bx3[4], z_free, PAST),
        'HOLDING: FRESH TAPE under the whole plate, including under the cap, pressed down hard: at the end the tape is '
        'all that holds the cap. Front clamps toes no more than %.0f in, back clamps toes no more than %.0f in, no taller '
        'than 8 over the plate. These cuts stay %.1f off the front band and %.1f off the back band'
        % (FRONT_TOES, BACK_TOES, bx3[2] - FRONT_TOES, PY - BACK_TOES - bx3[3]),
        'ORDER: a. facing pocket, %d levels of %.2f, a ramped ring then loops %.2f apart - b. the reviewed cap_L_1: each '
        'nut pocket and its blind hole, then the lightening pocket - c. %d freeing laps 0.15 outside the outline, the '
        'last one frees the cap. ONE TOOL, no tool change after the first' % (nlev, dl, step, len(laps)),
        lube + '; blow the chips out of the facing pocket between levels if they pack',
        'AFTER: lift the cap off the tape. IF IT DOES NOT LIFT, do not lever it: a sliver of 0.10 or less is left in the '
        'bottom of the freeing slot - score it through with a sharp knife along the slot, then lift. File the small lip off '
        'its underside edge, 0.15 wide and 0.60 to 0.80 tall, deburr the pocket rims, set the two square nuts in with '
        'Loctite 638. The frame is scrap',
        'TIME_PLACEHOLDER'])
    lines3 = h3 + body3
    H.Z_BOTTOM = bx3[4] - 0.05
    H.check_travel(lines3, FILE3, PX, PY)
    path3 = os.path.join(HERE, 'nc', FILE3)
    open(path3, 'w').write('\n'.join(lines3) + '\n')
    out[FILE3] = dict(path=path3, box=bx3, facing_box=fa)
    # ---- times into the headers, comments checked
    times = {}
    for fn in (FILE2, FILE2N, FILE3):
        p = os.path.join(HERE, 'nc', fn)
        mins, nt = A.time_of(p)
        txt = open(p).read().replace('(TIME_PLACEHOLDER)', '(TIME: about %.0f min of cutting plus %d tool change%s, by '
                                     'the estimator; the Carvera own figure runs longer. README: hardware/cnc/plate10_100x100/'
                                     'README.md)' % (mins, nt, '' if nt == 1 else 's'))
        open(p, 'w').write(txt)
        bad = [i + 1 for i, l in enumerate(txt.splitlines()) if ('(' in l or ')' in l) and not PLAIN.match(l)]
        assert not bad, (fn, bad[:5])
        times[fn] = dict(cutting_min=round(mins, 1), tool_loads=nt)
    print('built in %.0f s' % (time.time() - t0))
    for fn, pr in proofs.items():
        print('  %s: %d moves match the reviewed file, worst %.1e%s' % (fn, pr[0], pr[1], ', %d Z lowered' % pr[2] if len(pr) > 2 else ''))
    for fn, t in times.items():
        print('  %s: %.1f min, %d tool loads' % (fn, t['cutting_min'], t['tool_loads']))
    info = dict(F=F, PX=PX, PY=PY, T=T, depth=depth, z_free=z_free, z_skin_rear=z_skin_rear, laps=laps, levels=levels_z,
                step=step, dl=dl, n_loops=len(loops), s_last=s_last, ring=ring, loops=loops, free_loop=free_loop,
                proofs=proofs, times=times, out=out, touch=touch)
    if check:
        import check_cap
        check_cap.check(info)
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plate-t', type=float, default=10.30)
    ap.add_argument('--plate-x', type=float, default=100.0)
    ap.add_argument('--no-check', action='store_true')
    a = ap.parse_args()
    assert 9.5 <= a.plate_t <= 11.0 and 98.0 <= a.plate_x <= 102.0, (a.plate_t, a.plate_x)
    build(a.plate_x, a.plate_t, not a.no_check)


if __name__ == '__main__':
    main()
