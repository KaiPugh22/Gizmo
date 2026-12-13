"""
The headband's wooden pad caps on the Z1: six 4.3 caps and the 5.3 centre cap, plus a one-cap test job.
README.md beside this file says why it is built this way, what stock it needs and how to run it.

    ~/.local/share/crown-cad/bin/python -I pad_caps.py                       every default job, then the check
    ~/.local/share/crown-cad/bin/python -I pad_caps.py --job set --stock 28 151 8.0
    ~/.local/share/crown-cad/bin/python -I pad_caps.py --job set --stock 28 151 8.0 --faced 7.42   the bottom rebuilt for
                                                                                  the thickness measured after the top

Jobs:  set    the seven caps on one strip, one behind the other along Y, the centre cap at the back
       test   one 4.3 cap on its own small blank, to see the countersink in the oak first
Writes nc/<job>_T<T>/pad_caps_<job>_1_TOP.cnc and pad_caps_<job>_2_BOTTOM.cnc (one file per side), <job>.json (what
the build did), then runs pad_caps_check.py on them, which writes <job>_check.json, the sheet png and fails on any
problem. The caps' geometry comes from hardware/cad/headband/headband.py (build_pad_cap), exported to step/ here.

The rules (opencamlib-cam skill, carvera-z1/docs, Kai's notes to 2026-12-12):
  two setups, the whole blank turned like a page, tape plus clamps, no tabs, one file per side;
  one feature at a time, inner work before the ring round the outside, the freeing cut last, level by level;
  XY0 front-left of the blank as it lies, Z0 on the stock top (the raw face that is up);
  T20 3.175 compression for the facings, the 3.4 bores (a helix, 0.3 a turn, F300) and the rings; T3 90 deg for the
  countersinks; no corn bit; every comment one plain (...) at the end of its line, no bracket inside, no ';';
  Z at most 600, XY at most 1200; nothing down after M6 before an XY move; every move down a feed; rapids only at
  the safe height or straight up.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HB = os.path.normpath(os.path.join(HERE, '..', '..', 'cad', 'headband'))
STEP_DIR = os.path.join(HERE, 'step')
PY = os.path.expanduser('~/.local/share/crown-cad/bin/python')
FIXTURE_CHECK = os.path.expanduser('~/.claude/skills/opencamlib-cam/carvera-z1/tools/fixture_check.py')
CORNER = (22.0, 22.0)       # where the blank's front-left corner goes on the bed: 7 clear of both L-bracket arms
BRACKET_CORNER = (15.0, 15.0)   # Anchor 1, the bracket's inside corner: the house default, and NOT usable here
BOARD = 0.2                 # X-Fasten tape under the blank, for fixture_check
BRACKET_MAX = 22.0          # the bracket's height over the bed under which the collet nut clears it from CORNER

# --- the cap (headband.py; read fresh on every build, these are only the fallback for the README) ---------------
CAP_D, CAP_T, CAP_T_CENTRE, CAP_FILLET, HOLE_D, CSK_D = 16.0, 4.3, 5.3, 0.6, 3.4, 6.4

# --- the tools ---------------------------------------------------------------------------------------------------
R20 = 3.175 / 2             # T20, compression 3.175, 17 of flute, sticks out 20
T3_TIP_R = 0.05             # T3, 90 deg chamfer, 0.1 tip, 1.54 of cone
T3_FLUTE = 1.54

# --- the layout --------------------------------------------------------------------------------------------------
ROUGH_OUT = 0.5             # the top ring's first lap runs this far out from the finished wall: a slot 3.675 wide
SLOT_OUT = CAP_D / 2 + ROUGH_OUT + 2 * R20      # 11.675: the outer edge of the top ring round a cap
EDGE = 2.0                  # every slot at least this far inside every face of the blank (block1's rule)
PITCH = 20.0                # cap to cap along Y: a ring never reaches the next cap (8 + 11.675 + 0.3)
SKIN = 2.0                  # the top ring stops this far above the cap's underside: the wood that holds it
OVERLAP = 0.5               # the bottom's free cut runs this far past the top ring's floor
FREE_STEP = 0.4             # the ring's and free cut's levels: 0.4, was 1.0 (Kai, 2026-12-12, late: "I want to run it a little
#                             bit quieter ... Can you give a less aggressive depth of cut")
FREE_SHY = 0.8              # the free cut's last level but one stops this far short of the side 1 ring's floor:
                            # a side 2 zero 0.5 low plus a blank 0.1 thin (the most the header lets through) is 0.6
THICK_TOL = 0.1             # the side 2 header's rebuild threshold on the thickness measured after side 1
POCKET_PAST = 0.4           # the bottom's 4.3 pocket reaches this far past the last 4.3 cap's free ring
GAP_CENTRE = 23.5           # the last 4.3 cap to the centre cap: the pocket stays off the centre cap's ring

# --- the cuts ----------------------------------------------------------------------------------------------------
FACE_TOP = 0.5              # the first side faced this much (skill 2026-12-09: both faces, 0.5 at least)
FACE_BOT_MIN = 0.5          # the second side at least this much over the thickest cap
FACE_X = R20 + 0.5          # the facing's tool centre this far past the left and right faces (cutter edge 3.7 out)
FACE_Y = 4.0                # and this far past the front and back
FACE_STEP_LIGHT, FACE_STEP_DEEP = 0.75 * 3.175, 1.2     # stepover: a light facing, or levels of up to LEVEL_MAX
LEVEL_MAX = 1.0             # deep facing levels (oak): 1.0 at most, was 5.0 (quieter, Kai 2026-12-12)
LIGHT_MAX = 0.6             # a facing this deep or less in one level at the light stepover: 0.6, was 2.4 (quieter)
BORE_PITCH, BORE_F, BORE_S = 0.2, 300, 12000            # T20 on a helix (skill 2026-12-09); 0.2 a turn, was 0.3 (quieter)
BORE_PAST = 0.5             # a bore runs this far past the cap's underside into the waste the bottom faces off
BORE_TAPE = 0.8             # and stops at least this far above the tape (0.3, plus 0.5 for a zero set 0.5 low)
CSK_STEPS = (0.6, 1.1, 1.5)  # T3 tip depths below the cap's face; the last cuts the whole 90 deg cone, 6.4 at the face
F_CSK, S_CSK, F_CSK_IN = 600, 10000, 200
F_SLOT, F_FINISH, F_FACE, S_T20 = 600, 1200, 1200, 10000   # slot F600, was 900 (quieter)
S_DEEP = 12000
F_DOWN_AIR, F_DOWN = 600, 360   # moves down: in air, and the last bit onto wood
RIM_LEVELS = 18             # the 0.6 rim round, waterline laps every 5 deg of its arc: steps of 0.025 at most
SAFE = 2.0                  # rapids over the blank at Z+2 over the highest wood (the side's top)
Z_TC = 15.0                 # after a tool change: XY at the parked height, then down to this as a feed
NOTES = []


def plain(s):
    """A comment's text: no brackets, no ';' (Kai's rule: some readers end the comment at the first ')')."""
    return re.sub(r'[()\[\];]', ' ', s).replace('  ', ' ').strip()


def caps_geometry():
    """The caps as headband.py builds them: STEP and STL (for the check) in step/, and the numbers read off the model."""
    sys.path.insert(0, HB)
    import headband as H
    from build123d import export_step, export_stl
    os.makedirs(STEP_DIR, exist_ok=True)
    out = {}
    for name, t in (('pad_cap', H.PAD_CAP_T), ('pad_cap_centre', H.PAD_CAP_CENTRE_T)):
        c = H.build_pad_cap(t)
        bb = c.bounding_box()
        export_step(c, os.path.join(STEP_DIR, name + '.step'))
        export_stl(c, os.path.join(STEP_DIR, name + '.stl'), tolerance=0.002, angular_tolerance=0.05)
        out[name] = dict(t=round(bb.max.Z - bb.min.Z, 4), d=round(bb.max.X - bb.min.X, 4), volume=round(c.volume, 3))
    out['fillet'] = H.PAD_CAP_R
    out['hole_d'] = H.WOOD_BOLT_D
    out['csk_d'] = H.WOOD_CSK_D
    sys.path.remove(HB)
    return out


def layout(job, W, L):
    """Cap centres in the blank (model x, y, the first side up), their thicknesses, and the blank's least size."""
    ts = [CAP_T] if job == 'test' else [CAP_T] * 6 + [CAP_T_CENTRE]
    ys, y = [], EDGE + SLOT_OUT
    for k, t in enumerate(ts):
        if k:
            y += GAP_CENTRE if (t != ts[k - 1]) else PITCH
        ys.append(y)
    Lmin = ys[-1] + SLOT_OUT + EDGE
    Wmin = 2 * (SLOT_OUT + EDGE)
    if W < Wmin - 1e-6 or L < Lmin - 1e-6:
        raise SystemExit('the blank %.2f x %.2f is too small: it needs %.2f x %.2f' % (W, L, Wmin, Lmin))
    dy = (L - Lmin) / 2
    caps = [dict(n=k + 1, x=W / 2, y=round(yy + dy, 4), t=t, name='centre cap 5.3' if t == CAP_T_CENTRE else 'cap 4.3')
            for k, (yy, t) in enumerate(zip(ys, ts))]
    return caps, Wmin, Lmin


def rim_levels():
    """(depth below the face, radius of the cap's rim) at each waterline lap of the 0.6 round."""
    out = []
    for k in range(1, RIM_LEVELS + 1):
        a = math.radians(90.0 * k / RIM_LEVELS)
        out.append((CAP_FILLET * (1 - math.cos(a)), CAP_D / 2 - CAP_FILLET + CAP_FILLET * math.sin(a)))
    return out


class Prog:
    """A program for one side, in that side's machine coordinates, with its position tracked."""

    def __init__(self, W):
        self.L, self.W = [], W
        self.x = self.y = self.z = None
        self.tools = []
        self.f = None

    def c(self, s):
        self.L.append('(%s)' % plain(s))

    def raw(self, s):
        self.L.append(s)

    def tool(self, tn, s, what):
        self.tools.append(tn)
        self.L += ['', '(T%d, %s)' % (tn, plain(what)), 'M400', 'M9', 'T%dM6' % tn, 'M400', 'M851 S100',
                   'S%d M3' % s, 'G54', 'M400', 'M7']
        self.x = self.y = None
        self.z = None                       # parked over the tool setter, high
        self.f = None

    def spindle(self, s):
        self.L.append('S%d M3' % s)

    def _f(self, f):
        if f is None or f == self.f:
            return ''
        self.f = f
        return ' F%d' % f

    def go(self, x, y, safe):
        """To x, y at the safe height: straight up first (a rapid), across (a rapid), never down as a rapid."""
        if self.x is None:                  # just after a tool change: XY first at the parked height, then down, a feed
            self.L.append('G0 X%.3f Y%.3f' % (x, y))
            self.x, self.y = x, y
            self.L.append('G1 Z%.3f%s' % (Z_TC, self._f(F_DOWN_AIR)))
            self.z = Z_TC
            if safe < Z_TC:
                self.L.append('G1 Z%.3f' % safe)
                self.z = safe
            return
        if self.z < safe - 1e-9:
            self.L.append('G0 Z%.3f' % safe)
            self.z = safe
        if abs(x - self.x) > 1e-9 or abs(y - self.y) > 1e-9:
            self.L.append('G0 X%.3f Y%.3f' % (x, y))
            self.x, self.y = x, y
        if self.z > safe + 1e-9:
            self.L.append('G1 Z%.3f%s' % (safe, self._f(F_DOWN_AIR)))
            self.z = safe

    def down(self, z, f):
        assert z <= self.z + 1e-9
        if z < self.z - 1e-9:
            self.L.append('G1 Z%.3f%s' % (z, self._f(f)))
            self.z = z

    def lift(self, z):
        if z > self.z + 1e-9:
            self.L.append('G0 Z%.3f' % z)
            self.z = z

    def line(self, x=None, y=None, z=None, f=None):
        w = ''
        if x is not None and abs(x - self.x) > 1e-9:
            w += ' X%.3f' % x
            self.x = x
        if y is not None and abs(y - self.y) > 1e-9:
            w += ' Y%.3f' % y
            self.y = y
        if z is not None and abs(z - self.z) > 1e-9:
            w += ' Z%.3f' % z
            self.z = z
        if w:
            self.L.append('G1' + w + self._f(f))

    def lap(self, xc, yc, r, z_end, f, cw, flat_after=False):
        """One full circle round (xc, yc) of radius r from (xc + r, yc), as two half arcs, going down to z_end over it."""
        assert abs(self.x - (xc + r)) < 1e-6 and abs(self.y - yc) < 1e-6
        g = 'G2' if cw else 'G3'
        z0 = self.z
        zm = (z0 + z_end) / 2
        for (xe, i, ze) in ((xc - r, -r, zm), (xc + r, r, z_end)):
            zw = ' Z%.3f' % ze if abs(ze - self.z) > 1e-9 else ''
            self.L.append('%s X%.3f Y%.3f%s I%.3f J0.000%s' % (g, xe, yc, zw, i, self._f(f)))
            self.x, self.z = xe, ze
        if flat_after:
            self.lap(xc, yc, r, z_end, f, cw)


def header(P, lines):
    P.L = ['(%s)' % plain(s) for s in lines] + ['G90 G94', 'G17', 'G21'] + P.L


def footer(P):
    P.L += ['', 'M400', 'M9', 'M5', 'M400', 'M852', 'G28', 'M30']


def facing(P, W, L, z, step, f, s, title, y_hi=None, up_first=True, start=None):
    """Passes along Y past the front face (and the back, or to y_hi: a wall), stepping across X past both sides, at z.
    Snakes; returns the X it ended at."""
    y_lo, y_top = -FACE_Y, (L + FACE_Y if y_hi is None else y_hi)
    xs, x = [], -FACE_X
    while x < W + FACE_X - 1e-9:
        xs.append(x)
        x += step
    xs.append(W + FACE_X)
    P.spindle(s)
    return xs, y_lo, y_top


def face_levels(P, W, L, depth, title, s_light=S_T20, y_hi=None, z_from=0.0):
    """Face down to Z -depth (from z_from): one level at the light stepover, or levels of up to LEVEL_MAX at the deep
    one. Every level starts in air past a face; the levels snake into each other without lifting."""
    total = depth - (-z_from)
    if total <= LIGHT_MAX + 1e-9:
        lv, step, s = [-depth], FACE_STEP_LIGHT, s_light
    else:
        n = int(math.ceil(total / LEVEL_MAX - 1e-9))
        lv = [round(z_from - total * (k + 1) / n, 4) for k in range(n)]
        step, s = FACE_STEP_DEEP, S_DEEP
    xs, y_lo, y_top = facing(P, W, L, None, step, F_FACE, s, title, y_hi)
    P.c('%s: %d level%s, %s, stepover %.2f, passes along Y' % (
        title, len(lv), '' if len(lv) == 1 else 's', ', '.join('Z%.2f' % z for z in lv), step))
    order = xs
    for k, z in enumerate(lv):
        if k == 0:
            P.go(order[0], y_lo, z_from + SAFE)
        if P.z > z + 0.3:
            P.down(z + 0.3, F_DOWN_AIR)
        P.down(z, F_DOWN)
        at_lo = abs(P.y - y_lo) < 1e-9
        for i, x in enumerate(order):
            if i:
                P.line(x=x, f=F_FACE)
            P.line(y=y_top if at_lo else y_lo, f=F_FACE)
            at_lo = not at_lo
        order = order[::-1]
    P.lift(z_from + SAFE)
    return lv, step, s


def nearest(caps):
    return sorted(caps, key=lambda c: c['y'])


def top_program(job, W, L, T, caps, geo):
    """Side 1, the caps' show face up: face, bores, countersinks, then each cap's ring with its rim round."""
    P = Prog(W)
    zf = -FACE_TOP
    T1 = T - FACE_TOP
    tmax = max(c['t'] for c in caps)
    P.tool(20, S_T20, 'compression 3.175: the facing and the bores')
    face_levels(P, W, L, FACE_TOP, 'Face the top %.2f all over, passes along Y past every edge' % FACE_TOP)
    P.L.append('')
    P.c('Holes bored with T20, already in: helix %.1f a turn at F%d, through the cap into the waste under it' % (BORE_PITCH, BORE_F))
    P.spindle(BORE_S)
    r = (HOLE_D - 3.175) / 2
    bores = []
    for c in nearest(caps):
        past = min(BORE_PAST, (T1 - c['t']) - BORE_TAPE)
        if past < 0.2 - 1e-9:
            raise SystemExit('the blank is too thin: the %s bore would end %.2f under its underside, less than 0.2' % (c['name'], past))
        zb = zf - c['t'] - past
        bores.append(dict(cap=c['n'], deep=round(c['t'] + past, 3), past=round(past, 3)))
        P.c('cap %d, %s: the 3.4 hole, %.2f deep from the faced top' % (c['n'], c['name'], c['t'] + past))
        P.go(c['x'] + r, c['y'], SAFE)
        P.down(zf + 0.2, F_DOWN_AIR)
        z = zf + 0.2
        first = True
        while z > zb + 1e-9:
            z = max(zb, z - BORE_PITCH)
            P.lap(c['x'], c['y'], r, z, BORE_F if first else None, cw=False)
            first = False
        P.lap(c['x'], c['y'], r, zb, None, cw=False)
        P.line(x=c['x'], f=BORE_F)
        P.lift(SAFE)
    # T3: the countersinks
    P.tool(3, S_CSK, '90 deg chamfer: the countersinks, 6.4 at the face')
    for c in nearest(caps):
        P.c('cap %d: countersink, T3 tip to %.2f below the face in %d laps, the last cuts the whole cone' % (c['n'], CSK_STEPS[-1], len(CSK_STEPS)))
        P.go(c['x'], c['y'], SAFE)
        for d in CSK_STEPS:
            rc = CSK_D / 2 - T3_TIP_R - d
            if P.z > zf + 0.3:
                P.down(zf + 0.3, F_DOWN_AIR)
            P.down(zf - d, F_DOWN)              # in the bored hole: the cone at the face is 0.1 + 2d across, under 3.4
            P.line(x=c['x'] + rc, f=F_CSK_IN)
            P.lap(c['x'], c['y'], rc, zf - d, F_CSK, cw=False)
            P.line(x=c['x'], f=F_CSK)
        P.lift(SAFE)
    # T20 again: the rings
    P.tool(20, S_T20, 'compression 3.175 again: each cap ring and its rim round, last on this side')
    rim = rim_levels()
    r_o = CAP_D / 2 + ROUGH_OUT + R20
    r_f = CAP_D / 2 + R20
    rings = []
    for c in nearest(caps):
        depth = c['t'] - SKIN
        zr = zf - depth
        rings.append(dict(cap=c['n'], deep=round(depth, 3)))
        P.c('cap %d, %s: the ring, %.2f deep from the faced top, %.2f of skin left under it' % (c['n'], c['name'], depth, SKIN))
        P.spindle(S_T20)
        P.go(c['x'] + r_o, c['y'], SAFE)
        P.down(zf + 0.3, F_DOWN_AIR)
        z = zf + 0.3
        first = True
        while z > zr + 1e-9:
            z = max(zr, z - FREE_STEP)
            P.lap(c['x'], c['y'], r_o, z, F_SLOT if first else None, cw=True)
            first = False
        P.lap(c['x'], c['y'], r_o, zr, None, cw=True)
        P.c('cap %d: the rim round, %d waterline laps, then the wall' % (c['n'], len(rim)))
        P.lift(zf + 0.3)
        P.line(x=c['x'] + rim[0][1] + R20, f=F_FINISH)
        for k, (s_, rr) in enumerate(rim):
            P.line(x=c['x'] + rr + R20, f=F_FINISH)
            P.down(zf - s_, F_DOWN)
            P.lap(c['x'], c['y'], rr + R20, zf - s_, F_FINISH, cw=True)
        z = P.z
        while z > zr + 1e-9:
            z = max(zr, z - FREE_STEP)
            P.lap(c['x'], c['y'], r_f, z, F_FINISH, cw=True)
        P.lap(c['x'], c['y'], r_f, zr, F_FINISH, cw=True)
        P.lift(SAFE)
    footer(P)
    return P, dict(bores=bores, rings=rings, face=FACE_TOP)


def bottom_program(job, W, L, T1, caps):
    """Side 2, turned like a page (X to W - X), Z0 on the raw face now up: face to the thickest cap's underside,
    pocket the thinner caps 1.0 deeper, then the free cut, level by level over every cap, last."""
    P = Prog(W)
    tmax = max(c['t'] for c in caps)
    tmin = min(c['t'] for c in caps)
    f1 = T1 - tmax
    if f1 < FACE_BOT_MIN - 1e-9:
        raise SystemExit('the blank is too thin: %.2f after the top facing leaves %.2f to face on the second side, under %.2f'
                         % (T1, f1, FACE_BOT_MIN))
    P.tool(20, S_T20, 'compression 3.175: the facing, the pocket, the free cut')
    lv, step, s = face_levels(P, W, L, f1, 'Face this side %.2f down, to the centre cap underside' % f1 if tmax != tmin
                              else 'Face this side %.2f down, to the cap underside' % f1)
    pocket = None
    if tmax != tmin:
        thin = [c for c in caps if c['t'] == tmin]
        y_hi = max(c['y'] for c in thin) + CAP_D / 2 + 2 * R20 + POCKET_PAST - R20     # tool centre: the cutter edge
        P.L.append('')                                                                  # POCKET_PAST past the free ring
        lv2, _, _ = face_levels(P, W, L, T1 - tmin, 'The 4.3 caps pocket, %.2f deeper, from the front face to Y%.2f'
                                % (tmax - tmin, y_hi + R20), y_hi=y_hi, z_from=-f1)
        pocket = dict(y_edge=round(y_hi + R20, 3), depth=round(T1 - tmin, 3))
    P.L.append('')
    r_f = CAP_D / 2 + R20
    # the last level frees: the one before it stays FREE_SHY short of the side 1 ring's floor, so a side 2 zero 0.5
    # low with the blank THICK_TOL thin still leaves 0.2 of wood there and the caps come free on the last level only
    levels = [round((SKIN - FREE_SHY) / 2, 3), round(SKIN - FREE_SHY, 3), round(SKIN + OVERLAP, 3)]
    P.c('THE FREE CUT, LAST: every cap ring from its underside up through the %.1f skin and %.1f past, to %s mm, '
        'level by level over all the caps. The caps come free on the last level and stay on the tape' % (SKIN, OVERLAP, '/'.join('%g' % v for v in levels)))
    P.spindle(S_T20)
    safe = -f1 + SAFE
    order = nearest(caps)
    for k, d in enumerate(levels):
        last = k == len(levels) - 1
        P.c('free level %d of %d, %.2f up from each cap underside%s' % (k + 1, len(levels), d, ', the caps come free' if last else ''))
        for c in order:
            xb = W - c['x']
            zc = -(T1 - c['t'])
            z_from = zc - (levels[k - 1] if k else 0.0)
            P.go(xb + r_f, c['y'], safe)
            if P.z > z_from + 0.3:
                P.down(z_from + 0.3, F_DOWN_AIR)
            P.down(z_from, F_DOWN)
            P.lap(xb, c['y'], r_f, zc - d, F_SLOT, cw=True, flat_after=True)
            P.lift(safe)
        order = order[::-1]
    P.lift(SAFE)
    footer(P)
    return P, dict(face=round(f1, 3), face_levels=lv, face_step=step, pocket=pocket, free_levels=levels,
                   safe=round(safe, 3))


def times(path):
    sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', 'block1')))
    import nc_time
    import io
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        tot = nc_time.report(path)
    return round(sum(v[1] for v in tot.values()), 2), round(tot['cut'][1], 2)


def fixture(d, job, W, L, T, T1, corner=CORNER, board=BOARD, bracket=None, svg=True):
    """Run the skill's carvera-z1/tools/fixture_check.py on both sides: the bed, the L-bracket, the tool setter, the
    collet nut and the travel, with the blank's front-left corner at bed `corner` (side 2 lies in the same spot after
    the page turn). Returns one dict per side; issues make the build fail."""
    out = []
    for side, th in (('1_TOP', T), ('2_BOTTOM', T1)):
        prog = os.path.join(d, 'pad_caps_%s_%s.cnc' % (job, side))
        cmd = [PY, '-I', FIXTURE_CHECK, prog, '--stock-corner', '%g,%g' % corner, '--stock-thickness', '%g' % th,
               '--board', '%g' % board, '--stock-size', '%g,%g' % (W, L), '--json']
        if bracket is not None:
            cmd += ['--bracket-height', '%g' % bracket]
        if svg:
            cmd += ['--svg', os.path.join(d, '%s_%s_bed.svg' % (job, side))]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 2 or not r.stdout.strip():
            raise SystemExit('fixture_check.py failed on %s: %s' % (prog, r.stderr.strip()[-400:]))
        j = json.loads(r.stdout)
        out.append(dict(side=side, corner=list(corner), thickness=th, board=board,
                        bracket_height=bracket if bracket is not None else 'assumed by fixture_check',
                        ok=j['ok'], issues=[dict(kind=i['kind'], line=i['line'], what=i['what']) for i in j['issues']],
                        bbox_bed=j['bbox_bed'], svg=os.path.relpath(j['svg'], HERE) if j.get('svg') else ''))
    return out


def facing_loads(T1, bot_info):
    """Wood a spindle turn on the facings' full-stepover passes, worked out: stepover x level depth x F / S. The
    simulation on its 0.05 grid reads a little under these (the bores and the first, part-width pass)."""
    lv = bot_info['face_levels']
    step = bot_info['face_step']
    s2 = S_T20 if abs(step - FACE_STEP_LIGHT) < 1e-9 else S_DEEP       # as face_levels picks them
    d2 = bot_info['face'] / len(lv)
    out = dict(side1=round(FACE_STEP_LIGHT * FACE_TOP * F_FACE / S_T20, 3),
               side2=round(step * d2 * F_FACE / s2, 3))
    if bot_info['pocket']:
        out['side2_pocket'] = round(FACE_STEP_LIGHT * (bot_info['pocket']['depth'] - bot_info['face']) * F_FACE / S_T20, 3)
    return out


def build(job, W, L, T, faced, geo, out_root):
    caps, Wmin, Lmin = layout(job, W, L)
    T1 = faced if faced else T - FACE_TOP
    tag = '%s_T%g' % (job, T)
    d = os.path.join(out_root, tag)
    os.makedirs(d, exist_ok=True)
    top, top_info = top_program(job, W, L, T, caps, geo)
    bot, bot_info = bottom_program(job, W, L, T1, caps)
    n = len(caps)
    what = 'THE TEST CAP, one 4.3 cap' if job == 'test' else 'PAD CAPS x7, six 4.3 and the 5.3 centre cap at the back'
    parts = ', '.join('%d %s X%.1f Y%.2f' % (c['n'], 't%.1f' % c['t'], c['x'], c['y']) for c in caps)
    deepest_top = max(b['deep'] for b in top_info['bores']) + FACE_TOP
    free_deep = (T1 - min(c['t'] for c in caps)) + SKIN + OVERLAP
    h_bot = min(c['t'] for c in caps) - 0.5
    rebuild = '--job %s --stock %g %g %g' % (job, W, L, T)
    top_hdr = [
        'HEADBAND %s - SIDE 1 OF 2, TOP: the caps show face up, the countersunk side, on the %g x %g x %g blank, LONG SIDE '
        'ALONG Y, XY0 front-left corner of the blank, Z0 on its raw top, touch off at X%.1f Y%.1f, tools T20, T3, T20 again, '
        '3 tool loads. THE BLANK MUST BE %g WIDE ACROSS X to 0.1: the turn for side 2 mirrors X about it. Any other size: '
        'rebuild with pad_caps.py %s, W L T as measured' % (what, W, L, T, W / 2, caps[0]['y'],
                                                           W, '--job %s --stock W L T' % job),
        'TIME: about %.1f min by nc_time.py, plus about 1 min for each of the 3 tool loads, the Carvera figure runs longer, take that as the real one' % 0.0,
        'PARTS, cap centres: %s, the hole 3.4, the countersink 6.4 at the face, 90 deg' % parts,
        'HOLDING: NOT IN THE L-BRACKET CORNER, the facing runs out past the front and left faces into the bracket arms. '
        'Put the blank at least 7 mm clear of both arms, its front-left corner at bed X%g Y%g as checked, or take the '
        'bracket off after zeroing. X-Fasten tape under the whole blank on a flat sacrificial board, clamps BESIDE the '
        'blank, never on it. This side is faced all over and becomes the face the blank rests on. The facing takes the '
        'cutter 3.7 past the left and right faces and 5.6 past the front and back at Z-0.50: anything within 6 mm of the '
        'blank must stand lower than %.1f above the bed, the bracket lower than %g. No tabs' % (CORNER + (T - 1.0, BRACKET_MAX)),
        'ORDER: face 0.50 all over, T20 bores the %d holes through the cap into the waste under it, T3 the countersinks, '
        'T20 each cap ring with its 0.6 rim round, %s deep, %.1f skin left under it' % (
            n, ' and '.join(sorted(set('%.2f' % r['deep'] for r in top_info['rings']))), SKIN),
        'MEASURE FIRST: width %g to 0.1 across X, length %g to 1 along Y, thickness %g to 0.2, else rebuild. '
        'AFTER THIS SIDE: measure the thickness again, it should be %.2f, and '
        'if it is off by more than %g rebuild side 2 with pad_caps.py %s --faced THICKNESS' % (W, L, T, T1, THICK_TOL, rebuild),
        'REACH: the deepest cut is %.2f below Z0, the bores' % deepest_top,
    ]
    bot_hdr = [
        'HEADBAND %s - SIDE 2 OF 2, BOTTOM: TURNED OVER LIKE A PAGE, left and right swapped, the front stays at the front, '
        'the raw underside up, on the same blank, XY0 its front-left corner as it now lies, Z0 on the raw face now up, '
        'touch off at X%.1f Y%.1f, tool T20 only, 1 tool load. BUILT FOR %.2f THICK after side 1, and %g WIDE ACROSS X to '
        '0.1: the turn mirrors X about it, each 0.1 off leaves a 0.1 step round the caps lower edge' % (
            what, W / 2, caps[0]['y'], T1, W),
        'TIME: about %.1f min by nc_time.py, plus about 1 min for the tool load' % 0.0,
        'PARTS, cap centres as the blank now lies: %s' % ', '.join('%d X%.1f Y%.2f' % (c['n'], W - c['x'], c['y']) for c in caps),
        'HOLDING: TAPE ONLY ON THIS SIDE, NO CLAMP FITS. NOT IN THE L-BRACKET CORNER: the blank at least 7 mm clear of both '
        'arms, its front-left corner at bed X%g Y%g as checked, the bracket lower than %g over the bed, or the bracket off '
        'after zeroing. Peel off any tape left '
        'on the face now up, at the touch-off spot above all. Fresh X-Fasten tape under the whole blank, pressed down '
        'hard, the faced side 1 down: the caps faces sit on it and stay on it when they come free. Nothing on the blank: '
        'the facing runs past every face at Z-%.2f%s, so anything within 6 mm of the blank must stand lower than %.1f '
        'above the bed, which leaves only low end stops against the front and back faces. No tabs%s' % (
            CORNER + (BRACKET_MAX, bot_info['face'],
                      ' and the 4.3 pocket past the front, left and right faces at Z-%.2f' % bot_info['pocket']['depth'] if bot_info['pocket'] else '',
                      h_bot,
                      '. On this blank the facing takes %.2f in %d levels of %.2f on tape alone: fresh tape over the whole '
                      'face, and low end stops if you have them' % (bot_info['face'], len(bot_info['face_levels']),
                                                                   bot_info['face'] / len(bot_info['face_levels']))
                      if len(bot_info['face_levels']) > 1 else '')),
        'ORDER: face %.2f all over to the %s underside%s, then THE FREE CUT LAST, each cap ring up through the %.1f skin to '
        '%s mm, level by level over every cap, %.1f past the side 1 ring' % (
            bot_info['face'], 'centre cap' if bot_info['pocket'] else 'cap',
            ', the 4.3 caps pocketed 1.0 deeper from the front face to Y%.2f' % bot_info['pocket']['y_edge'] if bot_info['pocket'] else '',
            SKIN, ' then '.join('%g' % v for v in bot_info['free_levels']), OVERLAP),
        'MEASURE FIRST: the thickness, %.2f to %g. Otherwise rebuild this file with pad_caps.py %s --faced THICKNESS, '
        'the caps come out as much thinner or thicker as the blank is, and a thin cap leaves the M3 x 12 proud at the skin' % (T1, THICK_TOL, rebuild),
        'REACH: the deepest cut is %.2f below Z0, the free cut, %.2f above the tape' % (free_deep, T1 - free_deep),
    ]
    header(top, top_hdr)
    header(bot, bot_hdr)
    base = 'pad_caps_%s' % job
    p1 = os.path.join(d, '%s_1_TOP.cnc' % base)
    p2 = os.path.join(d, '%s_2_BOTTOM.cnc' % base)
    for p, P in ((p1, top), (p2, bot)):
        open(p, 'w').write('\n'.join(P.L) + '\n')
    t1, c1 = times(p1)
    t2, c2 = times(p2)
    for p, P, t in ((p1, top, t1), (p2, bot, t2)):
        P.L[1] = P.L[1].replace('about 0.0 min', 'about %.1f min' % t)
        open(p, 'w').write('\n'.join(P.L) + '\n')
    info = dict(job=job, stock=[W, L, T], faced_after_top=T1, least_blank=[round(Wmin, 3), round(Lmin, 3)], caps=caps,
                top=top_info, bottom=bot_info, programs=[os.path.relpath(p1, HERE), os.path.relpath(p2, HERE)],
                minutes=dict(top=t1, bottom=t2, top_cutting=c1, bottom_cutting=c2,
                             with_tool_loads=round(t1 + t2 + 3 + 1, 1)),
                tool_loads=dict(top=top.tools, bottom=bot.tools), geometry=geo,
                facing_load_worked_out=facing_loads(T1, bot_info))
    json.dump(info, open(os.path.join(d, '%s.json' % job), 'w'), indent=1)
    return d, info


DEFAULTS = [('test', 28.0, 28.0, 8.0), ('set', 28.0, 151.0, 8.0), ('test', 28.0, 28.0, 20.5), ('set', 28.0, 151.0, 20.5)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--job', choices=('set', 'test'))
    ap.add_argument('--stock', nargs=3, type=float, metavar=('W', 'L', 'T'))
    ap.add_argument('--faced', type=float, help='the thickness measured after side 1: side 2 is built for it')
    ap.add_argument('--no-check', action='store_true')
    ap.add_argument('--corner', default='%g,%g' % CORNER, help='BX,BY: the blank front-left corner on the bed, for '
                    'fixture_check.py (default %g,%g, clear of the L-bracket)' % CORNER)
    ap.add_argument('--bracket-height', type=float, help='the L-bracket height over the bed, once measured')
    a = ap.parse_args()
    geo = caps_geometry()
    for k, v in (('t', CAP_T), ):
        assert abs(geo['pad_cap']['t'] - CAP_T) < 1e-6 and abs(geo['pad_cap_centre']['t'] - CAP_T_CENTRE) < 1e-6, geo
        assert abs(geo['pad_cap']['d'] - CAP_D) < 1e-6 and abs(geo['fillet'] - CAP_FILLET) < 1e-9
        assert abs(geo['hole_d'] - HOLE_D) < 1e-9 and abs(geo['csk_d'] - CSK_D) < 1e-9
    runs = [(a.job, *a.stock)] if a.job and a.stock else [r for r in DEFAULTS if not a.job or r[0] == a.job]
    out_root = os.path.join(HERE, 'nc')
    built = []
    for job, W, L, T in runs:
        d, info = build(job, W, L, T, a.faced, geo, out_root)
        print('%s: %g x %g x %g, side 1 %.1f min, side 2 %.1f min, %s' % (job, W, L, T, info['minutes']['top'],
                                                                        info['minutes']['bottom'], d))
        built.append(d)
    if not a.no_check:
        bad = 0
        corner = tuple(float(v) for v in a.corner.split(','))
        for d in built:
            r = subprocess.run([PY, '-I', os.path.join(HERE, 'pad_caps_check.py'), d])
            bad |= r.returncode
            info = json.load(open(os.path.join(d, '%s.json' % os.path.basename(d).split('_')[0])))
            W, L, T = info['stock']
            fx = dict(placement=fixture(d, info['job'], W, L, T, info['faced_after_top'], corner, BOARD, a.bracket_height),
                      in_the_bracket_corner=fixture(d, info['job'], W, L, T, info['faced_after_top'], BRACKET_CORNER,
                                                    BOARD, a.bracket_height, svg=False),
                      note='in_the_bracket_corner is for the record: it is why the headers say not to use that corner')
            json.dump(fx, open(os.path.join(d, '%s_fixture.json' % info['job']), 'w'), indent=1)
            n = sum(len(s_['issues']) for s_ in fx['placement'])
            nb = sum(len(s_['issues']) for s_ in fx['in_the_bracket_corner'])
            print('  fixture_check, corner bed %s: %s; in the bracket corner it would be %d issues' % (
                a.corner, 'clear' if not n else '%d ISSUES' % n, nb))
            if n:
                for s_ in fx['placement']:
                    for i in s_['issues'][:5]:
                        print('    %s line %d: %s' % (s_['side'], i['line'], i['what']))
                bad |= 1
        sys.exit(bad)


if __name__ == '__main__':
    main()
