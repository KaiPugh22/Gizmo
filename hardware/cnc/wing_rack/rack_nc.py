"""
The wings' two rack plates (hardware/cad/wings/step/rack_plate.step, step/left/rack_plate_L.step), 12 x 24 x 5 6061,
for the Z1. README.md beside this file says why each choice is what it is; this file only builds and checks.

    ~/.local/share/crown-cad/bin/python -I rack_nc.py                       # everything, then the checks
    ~/.local/share/crown-cad/bin/python -I rack_nc.py --plate 5.02          # the 5 mm plate as measured
    ~/.local/share/crown-cad/bin/python -I rack_nc.py --stock10 10.04       # the 10 mm plate as measured
    ~/.local/share/crown-cad/bin/python -I rack_nc.py --faced 5.12          # after the heavy facing: the skim
    ~/.local/share/crown-cad/bin/python -I rack_nc.py --t4-flute 5.45       # T4's flute as measured
    ~/.local/share/crown-cad/bin/python -I rack_nc.py --blank 30 100        # a bigger blank, X x Y

Order in every rack program (one setup, the stock's own bottom face on the bed, Z0 on the top):
  T1  the tip channel along each plate's tooth tips, ramped 0.2 a lap, through; its tip-side wall finished (climb)
  T4  the teeth: each gap in climb loops held to 0.08 of engagement, 12 levels of 0.44, 5.3 deep (gated at the flute)
  T1  the two 3.2 holes, plunged; the outline channel to 1.0 over the bed, its finishing lap; the freeing laps last
"""
import argparse
import hashlib
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'block1'))
import rack_geom as RG                              # noqa: E402
import rack_t4 as T4                                # noqa: E402

OUT = os.path.join(HERE, 'nc')
T_PART = 5.0
# ---- T1, Makera single flute O-flute 3.175 x 12, aluminium (as wing_blades and wing_mount)
R1, T1_FLUTE = 3.175 / 2, 12.0
S_CUT, S_FIN = 12000, 10000
F_SLOT, F_FIN, F_DOWN = 500, 1200, 200
SLOT_DZ = 0.2                       # slot preset depth: each channel loop ramps this much a lap, as wing_mount
F_ADAPT, AP_ADAPT, AE_ADAPT = 690, 1.9, 0.32        # T1 aluminium adaptive (facing)
F_SKIM, AP_SKIM, AE_SKIM = 500, 0.2, 2.0            # T1 aluminium slot preset depth, for the skim
PECK, F_PECK, F_BACK = 0.5, 100, 600
STOCK1 = 0.15                       # left on T1 walls for one finishing lap
CHANNEL = 1.2                       # the channel's second loop: 4.4 wide
A_EVERY = 2                         # the outline's outer loop takes a lap every 2 inner laps: 0.4 deep x 1.2 wide
SKIN = 1.0                          # outline roughing stops this far over the bed
FREE_DZ = 0.2
LEAD = 2.0                          # the outline's finishing lap slants onto its line over this much
UNDER = 0.3                         # through cuts go this far into the spoilboard
EXT = R1 + 0.3                      # the tip channel runs this far past the tip line's ends
# ---- T4, corn cob 0.8 x 5.5 flute, aluminium adaptive: 12000 rpm, F260, 0.48 a level, 0.08 wide
S_T4, AP_T4, F_T4_DOWN = 12000, 0.48, 100
T4_FLUTE_LISTED, STICKOUT = 5.5, 20.0
# ---- moves
Z_TRAV, Z_NEAR, Z_RAMP0, Z_TOOL = 2.0, 1.0, 0.5, 20.0
EDGE = 2.0                          # every cut edge stays this far inside the blank's edges (skill, 2026-12-06)
CLAMP_BED = 17.0                    # clamp tops no higher than this over the bed: every rack program's collet nut comes
                                    # down to 19.7 over the bed (Z-5.3 + 20 on a 5.0 plate)
RING = R1 + STOCK1 + CHANNEL + R1   # outline to the far edge of its channel: 4.525
GAP_Y = 12.0                        # outline to outline between the plates: two channels and a 2.95 web
CLAMP_BAND = 12.0                   # uncut stock at the front and back for the clamps
FACE_OVER = R1 + 0.5                # facing rows run this far past the blank's left and right edges
HEAVY_LEAVE = 0.1                   # the heavy facing leaves the plate this much over 5.0, for the skim


def f4(v):
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


class G:
    def __init__(self):
        self.lines, self.pos, self.feed = [], None, None

    def comment(self, s):
        assert '(' not in s and ')' not in s, s
        self.lines.append('(%s)' % s)

    def rapid(self, x=None, y=None, z=None):
        self.lines.append('G0' + ''.join(' %s%s' % (k, f4(v)) for k, v in (('X', x), ('Y', y), ('Z', z)) if v is not None))
        self._mv(x, y, z)

    def _mv(self, x, y, z):
        px, py, pz = self.pos or (None, None, None)
        self.pos = (px if x is None else x, py if y is None else y, pz if z is None else z)

    def _f(self, f):
        if f is not None and f != self.feed:
            self.feed = f
            return ' F%d' % f
        return ''

    def line(self, x=None, y=None, z=None, f=None):
        self.lines.append('G1' + ''.join(' %s%s' % (k, f4(v)) for k, v in (('X', x), ('Y', y), ('Z', z)) if v is not None) + self._f(f))
        self._mv(x, y, z)

    def arc(self, p1, c, ccw, z, f=None):
        p0 = self.pos
        i, j = c[0] - p0[0], c[1] - p0[1]
        self.lines.append('%s X%s Y%s Z%s I%s J%s%s' % ('G3' if ccw else 'G2', f4(p1[0]), f4(p1[1]), f4(z), f4(i), f4(j), self._f(f)))
        self._mv(p1[0], p1[1], z)

    def spindle(self, s):
        self.lines.append('S%d M3' % s)

    def tool(self, tn, s, title):
        # as hardware/cnc/block1/holes_nc.tool_block: the Carvera's manual tool change, measured on the setter
        self.lines += ['', '(%s)' % title, 'M400', 'M9', 'T%dM6 ' % tn, 'M400', 'M851 S100', 'S%d M3' % s, 'G54', 'M400', 'M7']
        self.feed = None
        self.rapid(z=Z_TOOL)

    def end_tool(self):
        self.lines += ['G0 Z%.1f' % Z_TOOL, 'M400', 'M9', 'M5', 'M400', 'M852']
        self.pos = None

    def go_to(self, x, y):
        """Over the next start at Z_TRAV (or higher, straight after a tool change), then down to Z_NEAR."""
        if self.pos is None or self.pos[2] is None or self.pos[2] < Z_TRAV - 1e-9:
            self.rapid(z=Z_TRAV)
        self.rapid(x, y)
        self.rapid(z=Z_NEAR)


# --------------------------------------------------------------------------------------------- outlines
def rdp(P, eps=0.002):
    P = np.asarray(P)
    if len(P) < 3:
        return P
    keep = np.zeros(len(P), bool)
    keep[0] = keep[-1] = True
    st = [(0, len(P) - 1)]
    while st:
        i, j = st.pop()
        if j <= i + 1:
            continue
        a, b = P[i], P[j]
        v = b - a
        L = np.linalg.norm(v)
        seg = P[i + 1:j]
        d = np.abs(v[0] * (seg[:, 1] - a[1]) - v[1] * (seg[:, 0] - a[0])) / L if L > 1e-12 else np.linalg.norm(seg - a, axis=1)
        k = int(np.argmax(d))
        if d[k] > eps:
            keep[i + 1 + k] = True
            st += [(i, i + 1 + k), (i + 1 + k, j)]
    return P[keep]


def outward_loop(prims, d):
    """The closed outline offset d outwards, as a clockwise point loop (the part on the cutter's right: climb, M3).
    The outline here is convex everywhere it is not straight, so the offset is the set of points d from it on the
    outside: built from the dense outline's normals and round joins, then trimmed of anything nearer than d."""
    from scipy.spatial import cKDTree
    P = RG.dense(prims, 0.01)                      # counter-clockwise
    out = []
    n = len(P)
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        t = b - a
        L = np.linalg.norm(t)
        if L < 1e-12:
            continue
        nrm = np.array([t[1], -t[0]]) / L          # right of travel on a CCW loop: outward
        out += [a + nrm * d, b + nrm * d]
        c = P[(k + 2) % n]
        t1 = c - b
        if np.linalg.norm(t1) > 1e-12:
            n1 = np.array([t1[1], -t1[0]]) / np.linalg.norm(t1)
            a0, a1 = math.atan2(nrm[1], nrm[0]), math.atan2(n1[1], n1[0])
            da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
            if da > 1e-9:                           # a convex (left) turn on a CCW loop: round join
                for u in np.linspace(0, 1, max(2, int(abs(da) * d / 0.01) + 2))[1:-1]:
                    out.append(b + d * np.array([math.cos(a0 + da * u), math.sin(a0 + da * u)]))
    out = np.array(out)
    dist = cKDTree(RG.dense(prims, 0.004)).query(out)[0]
    out = out[dist >= d - 0.003]
    out = rdp(np.vstack([out, out[:1]]))[:-1]
    out = despike(out)
    area = 0.5 * np.sum(out[:, 0] * np.roll(out[:, 1], -1) - np.roll(out[:, 0], -1) * out[:, 1])
    return out[::-1] if area > 0 else out


def despike(P, turn=math.radians(120)):
    """Drop points where the loop doubles back (left by trimming an offset round a concave corner)."""
    P = list(P)
    changed = True
    while changed and len(P) > 3:
        changed = False
        for k in range(len(P)):
            a, b, c = np.asarray(P[k - 1]), np.asarray(P[k]), np.asarray(P[(k + 1) % len(P)])
            u, v = b - a, c - b
            if np.linalg.norm(u) < 1e-9 or np.linalg.norm(v) < 1e-9:
                P.pop(k)
                changed = True
                break
            ang = abs(math.atan2(u[0] * v[1] - u[1] * v[0], u @ v))
            if ang > turn:
                P.pop(k)
                changed = True
                break
    return np.array(P)


def start_near(loop, q):
    k = int(np.argmin(np.hypot(loop[:, 0] - q[0], loop[:, 1] - q[1])))
    return np.vstack([loop[k:], loop[:k]])


def loop_path(g, loop, z0, z1, f):
    """Round the closed loop from its first point (the bit is there), Z from z0 to z1 in proportion to the length gone."""
    P = np.vstack([loop, loop[:1]])
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    for q, sv in zip(P[1:], s_[1:]):
        g.line(q[0], q[1], z0 + (z1 - z0) * sv / s_[-1], f=f)


# --------------------------------------------------------------------------------------------- parts and layout
class Coupon:
    """The test piece: three teeth of the right rack (its 3rd to 5th), their two full gaps cut by T4, the outer flanks
    of the end teeth run down to root depth and cut by T1 as convex corners, 3.0 of plate behind the roots."""

    def __init__(self):
        p = RG.Plate('R')
        g0, g1, g2, g3 = p.gaps[1:5]
        xr = g1['x_root']
        xb = xr + 3.0
        fl = lambda a, b, x: a + (b - a) * (x - a[0]) / (b[0] - a[0])      # point on line ab at x
        lo_end = fl(g0['flank_hi'][0], g0['flank_hi'][1], xr)               # tooth 1's outer flank at root depth
        hi_end = fl(g3['flank_lo'][0], g3['flank_lo'][1], xr)
        # the real outline between g0's upper tip corner and g3's lower tip corner, counter-clockwise (down the tip edge)
        P = p.prims
        seg = []
        n = len(P)
        k = next(k for k, q in enumerate(P) if np.linalg.norm(q[1] - g3['tip_lo']) < 1e-6)   # tip land below g3 starts here
        while True:
            seg.append(P[k % n])
            if np.linalg.norm(P[k % n][2] - g0['tip_hi']) < 1e-6:
                break
            k += 1
        prims = [['L', np.array([xb, hi_end[1]]), np.array(hi_end)], ['L', np.array(hi_end), np.array(g3['tip_lo'])]] + seg + \
                [['L', np.array(g0['tip_hi']), np.array(lo_end)], ['L', np.array(lo_end), np.array([xb, lo_end[1]])],
                 ['L', np.array([xb, lo_end[1]]), np.array([xb, hi_end[1]])]]
        mn = RG.dense(prims, 0.05).min(0)
        self.prims = [RG.shift(q, -mn) for q in prims]
        self.side, self.name, self.src = 'R', 'test coupon, 3 teeth', p.src
        self.holes = []
        Pd = RG.dense(self.prims, 0.01)
        self.x_tip = float(Pd[:, 0].min())
        self.gaps = RG.gaps_of(self.prims, self.x_tip)
        assert len(self.gaps) == 2, len(self.gaps)
        self.outline = Pd
        self.bridge = RG.bridged(self.prims, self.gaps)
        tips = Pd[np.abs(Pd[:, 0] - self.x_tip) < 1e-6]
        self.tip_y = (float(tips[:, 1].min()), float(tips[:, 1].max()))
        self.lo, self.hi = Pd.min(0), Pd.max(0)


def place(plate, dx, dy):
    plate.prims = [RG.shift(q, np.array([dx, dy])) for q in plate.prims]
    plate.bridge = [RG.shift(q, np.array([dx, dy])) for q in plate.bridge]
    plate.holes = [(x + dx, y + dy, r) for x, y, r in plate.holes]
    plate.outline = plate.outline + [dx, dy]
    plate.x_tip += dx
    plate.tip_y = (plate.tip_y[0] + dy, plate.tip_y[1] + dy)
    plate.lo, plate.hi = plate.lo + [dx, dy], plate.hi + [dx, dy]
    for g in plate.gaps:
        for k in ('tip_lo', 'tip_hi', 'cA', 'cB'):
            g[k] = g[k] + [dx, dy]
        g['flank_lo'] = tuple(v + [dx, dy] for v in g['flank_lo'])
        g['flank_hi'] = tuple(v + [dx, dy] for v in g['flank_hi'])
        g['x_root'] += dx
        g['x_tip'] += dx
        g['y_mid'] += dy
    return plate


def layout(parts, blank=None):
    """Parts end to end along Y (Y is the long side), tip lines on one X, clamp bands at the front and back."""
    w = max(p.hi[0] - p.lo[0] for p in parts)
    L = sum(p.hi[1] - p.lo[1] for p in parts) + GAP_Y * (len(parts) - 1)
    need = (math.ceil((w + 2 * (RING + EDGE)) * 10) / 10, math.ceil((L + 2 * (RING + EDGE + CLAMP_BAND)) * 10) / 10)
    W, Lb = blank if blank else need
    if W < need[0] - 1e-9 or Lb < need[1] - 1e-9:
        raise SystemExit('the blank %.1f x %.1f is smaller than the %.1f x %.1f these parts need' % (W, Lb, *need))
    x0 = (W - w) / 2
    y = (Lb - L) / 2
    for p in parts:
        place(p, x0 - p.lo[0], y - p.lo[1])
        y = p.hi[1] + GAP_Y
    cut = (x0 - RING - EDGE, (Lb - L) / 2 - RING - EDGE, x0 + w + RING + EDGE, (Lb + L) / 2 + RING + EDGE)
    return W, Lb, cut, need


# --------------------------------------------------------------------------------------------- operations
def tip_channel_op(g, p, z_thru):
    xi = p.x_tip - R1 - STOCK1
    xo = xi - CHANNEL
    ya, yb = p.tip_y[0] - EXT, p.tip_y[1] + EXT
    lv = levels(z_thru, SLOT_DZ)
    g.comment('%s - tip channel, 4.4 wide, through to Z%s: one loop ramping %.1f a lap at F%d, up the inner line and '
              'back down the outer, both climb; %.2f left on the tip line' % (p.name, f4(z_thru), SLOT_DZ, F_SLOT, STOCK1))
    loop = np.array([(xi, ya), (xi, yb), (xo, yb), (xo, ya)])
    g.go_to(xi, ya)
    g.line(z=0.0, f=F_DOWN)
    z = 0.0
    for zl in lv:
        loop_path(g, loop, z, zl, F_SLOT)
        z = zl
    loop_path(g, loop, z, z, F_SLOT)                             # the ramps' last stretch at full depth
    g.rapid(z=Z_TRAV)
    xf = p.x_tip - R1
    g.comment('%s - tip line finishing lap at Z%s, climb, +Y with the teeth on the right, F%d, %d rpm: the teeth\'s tips'
              % (p.name, f4(z_thru), F_FIN, S_FIN))
    g.spindle(S_FIN)
    g.go_to(xi, ya)
    g.line(z=z_thru, f=F_DOWN)
    g.line(xf, p.tip_y[0] - 0.05, f=F_FIN)   # a shallow lead-in onto the line
    g.line(xf, p.tip_y[1] + 0.05)
    g.line(xi, yb)
    g.rapid(z=Z_TRAV)
    g.spindle(S_CUT)


def levels(z_end, dz):
    n = int(math.ceil(-z_end / dz - 1e-9))
    return [round(z_end * (k + 1) / n, 4) for k in range(n)]


def t4_level_moves(gf_key, cache, gf, log=None):
    if gf_key not in cache:
        cache[gf_key] = T4.build_level(gf, log)
    return cache[gf_key]


def t4_op(g, p, z_thru, cache):
    lv = levels(z_thru, AP_T4)
    for gi, gap in enumerate(p.gaps):
        gf = T4.GapFrame(gap)
        seq, info = t4_level_moves(tuple(np.round(gf.key(), 3)), cache, gf)
        o = gf.o
        g.comment('%s - gap %d of %d at Y%s: T4 climb loops held to %.2f wide, %d levels of %s, F%d cutting, F%d in air, '
                  'slower where the metal taken per mm passes %.2f and into the R0.4 root corners'
                  % (p.name, gi + 1, len(p.gaps), f4(o[1]), T4.LIMIT, len(lv), f4(-lv[0]), T4.F_CUT, T4.F_AIR, T4.AE_TARGET))
        d = o + np.array(T4.D_PT)
        g.go_to(*d)
        for zl in lv:
            g.line(d[0], d[1], zl, f=F_T4_DOWN)
            for m, f, w, dep in seq:
                if m[0] == 'L':
                    q = o + m[2]
                    g.line(q[0], q[1], zl, f=f)
                else:
                    g.arc(o + m[2], o + m[3], m[4], zl, f=f)
        g.rapid(z=Z_TRAV)


def holes_op(g, p, z_thru):
    for (x, y, r) in p.holes:
        g.comment('%s - hole %.1f, T1 plunged, %.1f pecks at F%d, back down at F%d' % (p.name, 2 * r, PECK, F_PECK, F_BACK))
        g.go_to(x, y)
        g.line(z=Z_RAMP0, f=F_DOWN)
        z = 0.0
        while z > z_thru + 1e-9:
            if z < 0:
                g.line(z=z + 0.2, f=F_BACK)
            z = max(z_thru, round(z - PECK, 4))
            g.line(z=z, f=F_PECK)
            g.rapid(z=Z_NEAR)
        g.rapid(z=Z_TRAV)


def outline_op(g, parts, z_skin, z_thru):
    lv = levels(z_skin, SLOT_DZ)
    seam = {}
    for p in parts:
        here = g.pos[:2] if g.pos is not None and g.pos[0] is not None else (0.0, 0.0)
        r1 = start_near(outward_loop(p.bridge, R1 + STOCK1), here)
        r2 = start_near(outward_loop(p.bridge, R1 + STOCK1 + CHANNEL)[::-1], r1[0])   # counter-clockwise: climb
        fp = start_near(outward_loop(p.bridge, R1), r1[0])
        # enter the finishing size along the loop, taking the 0.15 over LEAD mm on a slant, not straight into the wall;
        # leave it by stepping straight back out onto r1
        from scipy.spatial import cKDTree
        sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(fp, axis=0), axis=1))]
        k = int(np.searchsorted(sl, LEAD))
        tr = cKDTree(RG.dense([['L', a_, b_] for a_, b_ in zip(r1, np.roll(r1, -1, 0))], 0.005))
        near = lambda q: tr.data[tr.query(q)[1]]
        lead = [near(fp[j]) + (fp[j] - near(fp[j])) * sl[j] / sl[k] for j in range(k + 1)]
        out_pt = near(fp[k])
        fp = np.vstack([fp[k:], fp[:k]])
        seam[p.name] = (lead, fp, out_pt)
        g.comment('%s - outline channel, 4.4 wide, to Z%s, %.1f over the bed: the inner loop ramps %.1f a lap at F%d '
                  'clockwise, the outer loop %.1f out ramps beside it every %d laps counter-clockwise, both climb; %.2f left'
                  % (p.name, f4(z_skin), SKIN, SLOT_DZ, F_SLOT, CHANNEL, A_EVERY, STOCK1))
        g.go_to(*r1[0])
        g.line(z=0.0, f=F_DOWN)
        z = r2_top = 0.0                                     # r2_top: the strip's height at r2's seam
        for i, zl in enumerate(lv):
            loop_path(g, r1, z, zl, F_SLOT)
            z = zl
            if (i + 1) % A_EVERY == 0 or i == len(lv) - 1:
                # the outer loop runs the other way round (climb), so it ramps UP from z to the level before: at every
                # point it stops on the inner loop's own ramp and takes only its 1.2 strip. README, "The outline".
                zp = lv[i - 1] if i else 0.0
                g.line(z=r2_top, f=F_DOWN)                   # up in the inner loop's cut to where the strip stands
                g.line(*r2[0], f=F_SLOT)                     # out onto the strip, in air
                loop_path(g, r2, z, zp, F_SLOT)              # its first stretch ramps down into the strip
                r2_top = zp                                  # where the last lap left the strip at its seam
                g.line(*r1[0], f=F_SLOT)
                g.line(z=z, f=F_DOWN)                        # back down in the inner loop's own cut
        loop_path(g, r1, z, z, F_SLOT)                         # the ramps' last stretch at the level
        g.line(z=r2_top, f=F_DOWN)
        g.line(*r2[0], f=F_SLOT)
        loop_path(g, r2, z, z, F_SLOT)
        g.line(*r1[0], f=F_SLOT)
        g.rapid(z=Z_TRAV)
        g.comment('%s - outline finishing lap down to Z%s, climb, F%d, %d rpm, while the skin still holds it'
                  % (p.name, f4(z_skin), F_FIN, S_FIN))
        g.spindle(S_FIN)
        g.go_to(*lead[0])
        g.line(z=z_skin, f=F_DOWN)
        for q in lead[1:]:
            g.line(*q, f=F_FIN)
        loop_path(g, fp, z_skin, z_skin, F_FIN)
        g.line(*out_pt, f=F_FIN)
        g.rapid(z=Z_TRAV)
        g.spindle(S_CUT)
    free = sorted(set(list(np.round(np.arange(z_skin - FREE_DZ, z_thru - 1e-9, -FREE_DZ), 4)) + [z_thru]), reverse=True)
    z = z_skin
    for zl in free:
        g.comment('Freeing, %s - a lap down to Z%s at the finished size, F%d' % ('all' if len(parts) > 1 else 'the part', f4(zl), F_SLOT))
        for p in parts:
            lead, fp, out_pt = seam[p.name]
            g.go_to(*fp[0])
            g.line(z=z, f=F_DOWN)                            # down the lap already cut to here
            loop_path(g, fp, z, zl, F_SLOT)
            if zl == free[-1]:
                loop_path(g, fp, zl, zl, F_SLOT)
            g.line(*out_pt, f=F_SLOT)
            g.rapid(z=Z_TRAV)
        z = zl


def face_op(g, W, Lb, cut, depth, ap, ae, f, title):
    """Rows along X across the faced band (between the clamp bands), running off the blank's left and right edges,
    stepping +Y. The first row of each level, against the front clamp band, is a full-width slot: it goes down in
    slot preset passes (0.2 a pass); every row after takes ae on its +Y side only."""
    ylo, yhi = cut[1] + R1, cut[3] - R1
    rows = list(np.arange(ylo, yhi, ae)) + [yhi]
    if rows[-1] - rows[-2] < 0.02:
        rows.pop(-2)
    xa, xb = -FACE_OVER, W + FACE_OVER
    n = int(math.ceil(depth / ap - 1e-9))
    lv = [round(-depth * (k + 1) / n, 4) for k in range(n)]
    g.comment(title)
    z_prev = 0.0
    for zl in lv:
        g.comment('Facing level to Z%s: the first row opened in %s passes, then rows %.2f over at F%d'
                  % (f4(zl), '0.2' if zl - z_prev < -AP_SKIM - 1e-9 else 'one', ae, f))
        g.go_to(xa, rows[0])
        g.line(z=z_prev + 0.2 if z_prev < 0 else Z_RAMP0, f=F_DOWN)
        k = int(math.ceil((z_prev - zl) / AP_SKIM - 1e-9))
        side = 0
        for i in range(1, k + 1):                # the opening slot, passes both ways, down off the blank's edge
            zi = round(z_prev + (zl - z_prev) * i / k, 4)
            g.line(z=zi, f=F_DOWN)
            g.line(xb if side == 0 else xa, rows[0], zi, f=F_SKIM)
            side ^= 1
        for y in rows[1:]:
            x_here = xb if side == 0 else xa
            g.line(x_here, y, zl, f=f)           # the step happens off the blank
            g.line(xa if side == 0 else xb, y, zl, f=f)
            side ^= 1
        g.rapid(z=Z_TRAV)
        z_prev = zl


# --------------------------------------------------------------------------------------------- programs
def header_lines(kind, W, Lb, T, route, parts, tools, cut, extra):
    """T is the height of this program's Z0 over the bed. README.md, "Setup"."""
    where = '; '.join('%s: tips on X%s, Y%s to %s' % (p.name, f4(p.x_tip), f4(p.lo[1]), f4(p.hi[1])) for p in parts)
    z0 = extra.get('z0', '')
    if 'touch' in extra:
        z0 += ', TOUCH Z OFF AT X%s Y%s' % (f4(extra['touch'][0]), f4(extra['touch'][1]))
    h = ['(WING RACK - %s - %s)' % (kind, route),
         '(Z0 = THE TOP OF THE PLATE%s, %s over the bed. XY0 = THE BLANK FRONT-LEFT CORNER. BLANK %s x %s x %s 6061, X x Y, '
         'LONG SIDE ALONG Y. The stock\'s own bottom face on the bed: that face is the datum)' % (z0, f4(T), f4(W), f4(Lb), f4(T))]
    if parts:
        mirror = ' The left rack is the mirror part, turned 180 deg in its plane.' if any(p.name == 'left rack' for p in parts) else ''
        h.append('(PARTS - %s. Teeth face -X on one line.%s)' % (where, mirror))
    h.append('(TOOLS IN ORDER - %s)' % tools)
    h.append('(HOLDING - X-Fasten tape under the whole blank on a flat spoilboard; clamps only on the front and back %s mm, '
             'Y0 to %s and Y%s to %s, their tops no higher than Z%s, which is %s over the bed: the collet nut comes down to '
             'Z@COLLET@ in this program%s. %s)'
             % (f4(CLAMP_BAND), f4(cut[1]), f4(cut[3]), f4(Lb), f4(CLAMP_BED - T), f4(CLAMP_BED),
                extra.get('clamp_why', ''),
                ('Every cut edge stays inside X%s..%s Y%s..%s, %s in from the blank\'s sides and the clamp bands'
                 % (f4(cut[0] + EDGE), f4(cut[2] - EDGE), f4(cut[1] + EDGE), f4(cut[3] - EDGE), f4(EDGE))) if parts else
                extra['holding']))
    for k in ('before', 'after', 'note'):
        if k in extra:
            h.append('(%s - %s)' % (k.upper(), extra[k]))
    h.append('(LUBRICANT - aluminium: %s; air on throughout, M7)' % extra.get(
        'lube', 'a drop of WD-40 or cutting fluid along the tip line before T1 starts; before T4 starts, a drop in the tip '
                'channel at every gap, and again every 3 or 4 gaps - the gap comments say where it is; a drop round each '
                'outline before the outline channel'))
    h.append('(TIME - @TIME@. README: hardware/cnc/wing_rack/README.md)')
    for t in h:
        assert t.count('(') == 1 and t.count(')') == 1, t
    return h


def rack_program(parts, W, Lb, cut, T, route, kind, cache, extra, path):
    z_thru = round(-(T + UNDER), 4)
    z_skin = round(-(T - SKIN), 4)
    g = G()
    g.lines = header_lines(kind, W, Lb, T, route, parts, 'T1 3.175 single flute, T4 0.8 corn cob, T1 again: 2 tool changes, '
                           '3 loads', cut, extra) + ['G90 G94', 'G17', 'G21']
    g.tool(1, S_CUT, 'T1 - Makera single-flute O-flute 3.175 x 12, aluminium: the tip channels')
    for p in parts:
        tip_channel_op(g, p, z_thru)
    g.end_tool()
    g.tool(4, S_T4, 'T4 - corn cob 0.8 x 5.5 flute, aluminium adaptive 12000 rpm F260, %d levels to Z%s: the teeth'
           % (len(levels(z_thru, AP_T4)), f4(z_thru)))
    for p in parts:
        t4_op(g, p, z_thru, cache)
    g.end_tool()
    g.tool(1, S_CUT, 'T1 - the holes, then the outlines, freed LAST')
    for p in parts:
        holes_op(g, p, z_thru)
    outline_op(g, parts, z_skin, z_thru)
    g.end_tool()
    g.lines += ['G28', 'M30']
    return finish(g, path)


def face_program(W, Lb, cut, T_now, T_to, route, kind, path, extra):
    depth = round(T_now - T_to, 4)
    extra = dict(extra)
    extra['holding'] = ('The facing stays between Y%s and Y%s, and its rows run %s past the blank\'s left and right edges, '
                        'down to %s over the bed: take the L bracket off once the blank is taped and zeroed, or measure its '
                        'legs lower than that' % (f4(cut[1]), f4(cut[3]), f4(FACE_OVER + R1), f4(T_to)))
    extra.setdefault('lube', 'a drop of WD-40 or cutting fluid on the band ahead of each level')
    heavy = depth > AP_SKIM + 1e-9
    ap, ae, f = (AP_ADAPT, AE_ADAPT, F_ADAPT) if heavy else (AP_SKIM, AE_SKIM, F_SKIM)
    g = G()
    g.lines = header_lines(kind, W, Lb, T_now, route, [], 'T1 3.175 single flute only', cut, extra) + ['G90 G94', 'G17', 'G21']
    g.tool(1, S_CUT, 'T1 - Makera single-flute O-flute 3.175 x 12, aluminium: facing %s off, to %s thick' % (f4(depth), f4(T_to)))
    face_op(g, W, Lb, cut, depth, ap, ae, f,
            'Facing the band between the clamp bands, X right across, %s deep in %d level%s, rows %s apart at F%d'
            % (f4(depth), int(math.ceil(depth / ap - 1e-9)), '' if depth <= ap else 's', f4(ae), f))
    g.end_tool()
    g.lines += ['G28', 'M30']
    return finish(g, path)


def finish(g, path):
    import contextlib
    import io
    import nc_time
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w').write('\n'.join(g.lines) + '\n')
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        tot = nc_time.report(path)
    mins = sum(v[1] for v in tot.values())
    loads = sum(1 for s in g.lines if 'M6' in s)
    est = '%.0f min of moves + %d tool load%s, about 1 min each; the Carvera\'s own estimate runs longer' % (mins, loads, '' if loads == 1 else 's')
    import re
    zmin = min(float(m.group(1)) for s in g.lines if s[:2] in ('G1', 'G2', 'G3') for m in [re.search(r'Z(-?[\d.]+)', s)] if m)
    g.lines = [s.replace('@TIME@', est).replace('@COLLET@', f4(zmin + STICKOUT)) for s in g.lines]
    open(path, 'w').write('\n'.join(g.lines) + '\n')
    return dict(path=path, minutes=round(mins, 1), tool_loads=loads, estimate=est, report=buf.getvalue())


# --------------------------------------------------------------------------------------------- main
def touch_point(parts, W, Lb):
    """A point on the top that every program of the route leaves standing: the web between two plates, or 1 from the
    right edge of a single plate's blank."""
    if len(parts) > 1:
        return W / 2, (parts[0].hi[1] + parts[1].lo[1]) / 2
    return W - EDGE / 2, Lb / 2


STAY = '; the clamps stay put through %s, and the rack program\'s collet nut comes down to 19.7 over the bed'


def make_parts(which):
    if which == 'pair':
        return [RG.Plate('R'), RG.Plate('L')]
    if which in ('R', 'L'):
        return [RG.Plate(which)]
    return [Coupon()]


def t4_gate(T, flute):
    depth = T + UNDER
    if depth > T4_FLUTE_LISTED + 1e-9 or depth > flute - 0.1 + 1e-9:
        raise SystemExit('REFUSED: the teeth would go %.2f deep; T4\'s flute is %.2f (listed %.1f), and the cut must stay '
                         'within 5.5 and 0.1 under the measured flute. Nothing was written.' % (depth, flute, T4_FLUTE_LISTED))
    return depth


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plate', type=float, default=5.0, help='the 5 mm plate as measured, mm')
    ap.add_argument('--stock10', type=float, default=10.0, help='the 10 mm plate as measured, mm')
    ap.add_argument('--faced', type=float, default=T_PART + HEAVY_LEAVE, help='the 10 mm plate after its heavy facing, as measured')
    ap.add_argument('--scrap', type=float, default=5.0, help='the test scrap as measured, mm')
    ap.add_argument('--t4-flute', type=float, default=T4_FLUTE_LISTED, help='T4\'s flute length as measured')
    ap.add_argument('--blank', type=float, nargs=2, default=None, help='pair blank X Y, mm (default: the smallest)')
    ap.add_argument('--no-check', action='store_true')
    a = ap.parse_args()
    if not T_PART - 0.03 <= a.plate <= 6.0 or not 9.5 <= a.stock10 <= 10.5 or not T_PART <= a.faced <= 5.4 or not 3.0 <= a.scrap <= 5.2:
        raise SystemExit('a measured thickness is out of range: --plate 4.97..6 (thinner is out of the brief 5.0 +-0.03), --stock10 9.5..10.5, --faced 5.0..5.4, --scrap 3..5.2')
    for T in (T_PART, a.scrap, min(a.plate, T_PART + 0.03)):
        t4_gate(T, a.t4_flute)
    cache, made = {}, []
    log = []

    # ---- route A: the 5 mm plate, used as it is (skimmed first only if it measures over 5.03)
    T5 = a.plate
    for which, name in (('pair', 'rack_x2'), ('R', 'rack_R_only'), ('L', 'rack_L_only')):
        parts = make_parts(which)
        W, Lb, cut, need = layout(parts, tuple(a.blank) if (a.blank and which == 'pair') else None)
        sub = os.path.join(OUT, 'plate5')
        extra = dict(before='measure the plate; it was built for %s. Measure T4\'s flute: 5.4 or more, or rebuild with --t4-flute '
                            'and the program refuses' % f4(T5),
                     after='deburr the teeth and the outline edges; check the 16T mesh')
        T_cut = T5
        if T5 > T_PART + 0.03:
            extra.update(z0=' AS SKIMMED BY A', touch=touch_point(parts, W, Lb))
            fp = os.path.join(sub, '%s_A_skim_to_5.00_T1.cnc' % name)
            made.append(dict(route='plate5', which=which, step='A skim', blank=[W, Lb, T5], cut=cut,
                             **face_program(W, Lb, cut, T5, T_PART, '5 mm plate, measured %s' % f4(T5),
                                            'PROGRAM A, SKIM THE TOP TO 5.00', fp,
                                            dict(before='the plate measured %s; this skims %s off its top' % (f4(T5), f4(T5 - T_PART)),
                                                 after='measure: 5.00 +-0.03. Re-zero Z on the skimmed top for program B, at '
                                                       'X%s Y%s' % tuple(f4(v) for v in touch_point(parts, W, Lb)),
                                                 clamp_why=STAY % 'A and B'))))
            T_cut = T_PART
        rp = os.path.join(sub, '%s_%sT1_T4_T1.cnc' % (name, 'B_' if T5 > T_PART + 0.03 else ''))
        made.append(dict(route='plate5', which=which, step='rack', blank=[W, Lb, T_cut], cut=cut, parts=parts,
                         **rack_program(parts, W, Lb, cut, T_cut, '5 mm plate as it is', 'BOTH PLATES' if which == 'pair'
                                        else ('RIGHT PLATE ONLY' if which == 'R' else 'LEFT PLATE ONLY'), cache, extra, rp)))
        print('built', rp, made[-1]['estimate'])

    # ---- route B: the 10 mm plate, faced to 5.1 from the top, measured, skimmed to 5.00, then the racks
    parts = make_parts('pair')
    W, Lb, cut, need = layout(parts, tuple(a.blank) if a.blank else None)
    sub = os.path.join(OUT, 'plate10')
    T10 = a.stock10
    tp = touch_point(parts, W, Lb)
    at = 'X%s Y%s' % (f4(tp[0]), f4(tp[1]))
    made.append(dict(route='plate10', which='pair', step='A heavy facing', blank=[W, Lb, T10], cut=cut,
                     **face_program(W, Lb, cut, T10, T_PART + HEAVY_LEAVE, '10 mm plate, measured %s' % f4(T10),
                                    'PROGRAM A of A, B, C: FACE THE TOP DOWN TO 5.1',
                                    os.path.join(sub, 'rack_x2_A_face_10_to_5.1_T1.cnc'),
                                    dict(before='measure the plate, %s here; touch Z0 off its top' % f4(T10),
                                         after='measure the faced band at the left or right edge with calipers; rebuild B with '
                                               '--faced <mm>; touch Z0 off the faced band at %s for B' % at,
                                         clamp_why=STAY % 'A, B and C'))))
    made.append(dict(route='plate10', which='pair', step='B skim', blank=[W, Lb, a.faced], cut=cut,
                     **face_program(W, Lb, cut, a.faced, T_PART, '10 mm plate, faced to %s' % f4(a.faced),
                                    'PROGRAM B of A, B, C: SKIM THE FACED BAND TO 5.00',
                                    os.path.join(sub, 'rack_x2_B_skim_%s_to_5.00_T1.cnc' % f4(a.faced)),
                                    dict(z0=' AS FACED BY A', touch=tp, before='built for the faced band measuring %s: measure it '
                                         'and rebuild with --faced <mm> if it differs' % f4(a.faced),
                                         after='measure: 5.00 +-0.03. Touch Z0 off the skimmed band at %s for C' % at,
                                         clamp_why=STAY % 'A, B and C'))))
    rp = os.path.join(sub, 'rack_x2_C_T1_T4_T1.cnc')
    made.append(dict(route='plate10', which='pair', step='C rack', blank=[W, Lb, T_PART], cut=cut, parts=parts,
                     **rack_program(parts, W, Lb, cut, T_PART, '10 mm plate faced to 5.00', 'PROGRAM C of A, B, C: BOTH PLATES',
                                    cache, dict(z0=' AS SKIMMED BY B, with the clamp bands standing 5 over it', touch=tp,
                                                before='A and B run, the band measures 5.00 +-0.03, Z0 touched off it. Measure '
                                                       'T4\'s flute: 5.4 or more, or rebuild with --t4-flute and the program refuses',
                                                after='deburr the teeth and the outline edges; check the 16T mesh'), rp)))
    print('built', rp)

    # ---- the test: three teeth in scrap
    parts = make_parts('test')
    W, Lb, cut, need = layout(parts)
    rp = os.path.join(OUT, 'test', 'rack_test_3_teeth_scrap_T1_T4_T1.cnc')
    made.append(dict(route='test', which='test', step='test', blank=[W, Lb, a.scrap], cut=cut, parts=parts,
                     **rack_program(parts, W, Lb, cut, a.scrap, '5 mm scrap', 'TEST COUPON, THREE TEETH', cache,
                                    dict(before='any 6061 scrap %s thick, at least %s x %s' % (f4(a.scrap), f4(W), f4(Lb)),
                                         after='deburr; offer the printed 16T to the three teeth: it should roll across '
                                               'with a little play and no bind. Then cut the real plates'), rp)))
    print('built', rp)
    json.dump(dict(t4_level={str(k): dict(info=v[1], moves=len(v[0])) for k, v in cache.items()}), open(os.path.join(HERE, 'build.json'), 'w'), indent=1)
    if not a.no_check:
        import rack_check
        rack_check.run_all(made, cache, a)


if __name__ == '__main__':
    main()
