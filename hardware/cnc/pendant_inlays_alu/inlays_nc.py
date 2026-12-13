"""
The Z1 program for the pendant's two aluminium inlays, design D "pierced moons and sun" (Kai, 2026-12-13), both on one
100 x 100 x 2 blank in one setup. README.md beside this file says why every choice and number is what it is.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/pendant_inlays_alu/inlays_nc.py
    ... inlays_nc.py --measured "bottom=38.72x13.61,top=38.71x13.11"   oak panels by calipers (runs inlays.py and
                                                                         engravings.py first, then builds)
    ... inlays_nc.py --sheet 2.03                                        the sheet as measured
    ... inlays_nc.py --depth "bottom=1.98,top=2.00"                      the panels' depth at the middle (sets how much
                                                                         is sanded off the face, README "Review fixes")
    ... inlays_nc.py --fin-offset 0.01                                   the finishing lap 0.01 further in (README)

Reads hardware/cad/pendant/inlays (inlays.json, engravings.design_D) through design_d.py. Writes
nc/pendant_inlays_D_ALL_IN_ONE.cnc, a restart file at the start of every section after the first in nc/restart/, and
nc/recover/finishing_again_SAME_ZERO.cnc (the --fin-offset recovery) and nc/build.json; slows any move whose bite is over the limits (only F words change); then runs inlays_check.py (which
writes check.json and fails on any problem) and inlays_sheet.py (sheet.png). Exits non-zero on any failure.
"""
import argparse
import copy
import json
import math
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'block1'))
import design_d as DD  # noqa: E402
import inlays_sim as S  # noqa: E402

PY = os.path.expanduser('~/.local/share/crown-cad/bin/python')
NC = os.path.join(HERE, 'nc')
PROG = 'pendant_inlays_D_ALL_IN_ONE.cnc'
BLANK = (100.0, 100.0)
TOUCH = (24.0, None)                # Z0 touch-off: X24, on the web between the two inlays (Y set from the layout)

R1 = 3.175 / 2                      # T1, Makera single-flute O-flute 3.175 (metal)
FIN_ALLOW = 0.15                    # left on each outline by the roughing, for one finishing lap
HOLE_SHRINK = 0.01                  # the hole's orbit this much inside the drawn 6.35: a centre core can never stand
S_ENG, S_CUT, S_FIN = 12000, 12000, 10000
F_ENG, F_ENG_IN = 500, 200          # T2: the library's aluminium engrave preset, and its plunge
F_SLOT, F_SLOT_ARC = 500, 350       # T1 channel: slot preset; corners slower so the outer wall's chip stays <= 0.042
F_HELIX, HELIX_PITCH = 250, 0.1     # T1 holes: 0.1 a turn as the blades; F250 keeps the wall's chip at 0.042
F_FIN, F_DOWN = 1200, 200           # finishing lap (Kai, "finish fast"); every Z feed down
ENG_STEP = 0.2                      # T2 levels (the preset's step)
FILL_STEP = 0.14                    # V-pocket loops this far apart at most: under the tip's 0.15 radius (README)
ROUGH_STEP, FREE_STEP = 0.5, 0.25   # outline laps
CHIP_LIFT, LIFT_BACK = 0.5, 0.1     # out of the hole every 0.5 of depth; back down the open bore to 0.1 over the cut
Z_TOOL, Z_TRAV, Z_NEAR, Z_RAMP0 = 20.0, 2.0, 1.0, 0.5
OVER_FLOOR = 0.2                    # re-entries over a floor this program cut start this far over it
AIR_RAMP, REENTRY = 10.0, 6.0       # the first lap ramps in from Z0.5 over this; re-entries run this far along
FREE_PAST = 0.6                     # the outline goes this far under the sheet: frees it with the zero 0.5 high, sheet +0.05
CLAMP_MAX = 15.0
GLUE = 0.04                         # a pressed epoxy line (the CAD README, "Flush": 0.03 to 0.05)
DEPTH_DEFAULT = 2.0                 # the panels' depth by the oak program, until Kai calipers it
PROUD_MAX = 0.2                     # more sanding than this off the face: face the plate's back or use thinner stock
PAPER = 0.1                         # Kai touches Z0 off with paper: the header says to set Z0 this much lower
RECOVER = 'finishing_again_SAME_ZERO.cnc'
LOAD_MAX = 0.066                    # mm3 a spindle turn, T1: a 0.5 slot at F500 S12000 (wing_base LOAD_MAX)
LOAD_MAX_T2 = 0.005                 # T2: a 0.2 level at 0.45-0.65 in the blades' groove at the preset
CHIP_MAX = {'T1 full': 0.042,       # chip at the edge: Makera's aluminium slot preset (F500 S12000, one flute)
            'T1 skim': 0.052,       # a cut under half the width: the finishing lap Kai runs (F1200 S10000, 0.051)
            'T2': 0.042}            # the engrave preset's feed per tooth
TOOL_BLOCK = ['M400', 'M9', 'T%dM6', 'M400', 'M851 S100', 'S%d M3', 'G54', 'M400', 'M7']
PREAMBLE = ['G90 G94', 'G17', 'G21']
POSTAMBLE = ['G0 Z20', 'M400', 'M9', 'M5', 'M400', 'M852', 'G28', 'M30']
DEC = 4


def fmt(v):
    s = ('%.' + str(DEC) + 'f') % v
    s = s.rstrip('0').rstrip('.') if '.' in s else s
    return '0' if s in ('-0', '') else s


def comment(text):
    if any(c in text for c in '();[]'):
        raise SystemExit('comment with a bracket or semicolon: ' + text)
    return '(' + text + ')'


# ------------------------------------------------------------------------------------------------ path elements
class Prim:
    """('L', p0, p1) or ('A', p0, p1, c, ccw), points (x, y)."""

    def __init__(self, kind, p0, p1, c=None, ccw=None):
        self.kind, self.p0, self.p1 = kind, tuple(map(float, p0)), tuple(map(float, p1))
        self.c, self.ccw = (tuple(map(float, c)) if c is not None else None), ccw

    def radius(self):
        return math.hypot(self.p0[0] - self.c[0], self.p0[1] - self.c[1])

    def sweep(self):
        a0 = math.atan2(self.p0[1] - self.c[1], self.p0[0] - self.c[0])
        a1 = math.atan2(self.p1[1] - self.c[1], self.p1[0] - self.c[0])
        s = (a1 - a0) % (2 * math.pi) if self.ccw else (a0 - a1) % (2 * math.pi)
        return 2 * math.pi if s < 1e-12 else s

    def length(self):
        if self.kind == 'L':
            return math.dist(self.p0, self.p1)
        return self.radius() * self.sweep()

    def at(self, t):
        if self.kind == 'L':
            return (self.p0[0] + t * (self.p1[0] - self.p0[0]), self.p0[1] + t * (self.p1[1] - self.p0[1]))
        a0 = math.atan2(self.p0[1] - self.c[1], self.p0[0] - self.c[0])
        a = a0 + (1 if self.ccw else -1) * self.sweep() * t
        return (self.c[0] + self.radius() * math.cos(a), self.c[1] + self.radius() * math.sin(a))

    def split(self, t):
        m = self.at(t)
        return Prim(self.kind, self.p0, m, self.c, self.ccw), Prim(self.kind, m, self.p1, self.c, self.ccw)

    def reversed(self):
        return Prim(self.kind, self.p1, self.p0, self.c, None if self.ccw is None else not self.ccw)


def plen(prims):
    return sum(p.length() for p in prims)


def no_slivers(prims, min_arc=0.05):
    """Arcs shorter than min_arc as lines (a G2/G3 whose ends round together is a full circle on the controller);
    anything under 0.0001 dropped (the toolpath-strategy rule, blades_nc.no_slivers)."""
    out = []
    for p in prims:
        if p.kind == 'A' and p.length() < min_arc:
            p = Prim('L', p.p0, p.p1)
        if p.length() > 1e-4:
            out.append(p)
    return out


def rotate_to(prims, pt):
    """A closed loop started at its point nearest pt (that element split there)."""
    best = None
    for i, p in enumerate(prims):
        n = max(8, int(p.length() / 0.01))
        for k in range(n + 1):
            q = p.at(k / n)
            d = math.dist(q, pt)
            if best is None or d < best[0]:
                best = (d, i, k / n)
    _, i, t = best
    if 1e-9 < t < 1 - 1e-9:
        a, b = prims[i].split(t)
        return no_slivers([b] + prims[i + 1:] + prims[:i] + [a])
    j = i + (1 if t > 0.5 else 0)
    return no_slivers(prims[j:] + prims[:j])


def tail(prims, lam):
    """The last lam mm of a path, as its own path."""
    out, left = [], lam
    for p in reversed(prims):
        L = p.length()
        if L <= left + 1e-12:
            out.insert(0, p)
            left -= L
            if left <= 1e-9:
                break
        else:
            out.insert(0, p.split(1 - left / L)[1])
            break
    return no_slivers(out)


def shape_loop(el, off):
    """design_d.boundary elements -> Prims, moved by off."""
    out = []
    for e in el:
        if e[0] == 'L':
            out.append(Prim('L', np.add(e[1], off), np.add(e[2], off)))
        else:
            _, c, r, a0, sw = e
            cc = np.add(c, off)
            p0 = (cc[0] + r * math.cos(a0), cc[1] + r * math.sin(a0))
            p1 = (cc[0] + r * math.cos(a0 + sw), cc[1] + r * math.sin(a0 + sw))
            out.append(Prim('A', p0, p1, cc, sw > 0))
    return no_slivers(out)


def rrect_cw(cx, cy, w, h, r):
    """A rounded rectangle, clockwise (climb round the outside), from the middle of its left side, going up."""
    hw, hh = w / 2, h / 2
    xl, xr, yb, yt = cx - hw, cx + hw, cy - hh, cy + hh
    return [Prim('L', (xl, cy), (xl, yt - r)),
            Prim('A', (xl, yt - r), (xl + r, yt), (xl + r, yt - r), False),
            Prim('L', (xl + r, yt), (xr - r, yt)),
            Prim('A', (xr - r, yt), (xr, yt - r), (xr - r, yt - r), False),
            Prim('L', (xr, yt - r), (xr, yb + r)),
            Prim('A', (xr, yb + r), (xr - r, yb), (xr - r, yb + r), False),
            Prim('L', (xr - r, yb), (xl + r, yb)),
            Prim('A', (xl + r, yb), (xl, yb + r), (xl + r, yb + r), False),
            Prim('L', (xl, yb + r), (xl, cy))]


def even_levels(depth):
    """Equal T2 levels of ENG_STEP or less down to depth (no thin last level when the depth is deepened)."""
    n = max(1, int(math.ceil(depth / ENG_STEP - 1e-6)))
    return [round(depth * k / n, 4) for k in range(1, n + 1)]


# ------------------------------------------------------------------------------------------------ a section's moves
class Sec:
    """One section: a tool, a speed, a title, and its moves. Every feed move carries its own intended F."""

    def __init__(self, name, tool, rpm, short):
        self.name, self.tool, self.rpm, self.short = name, tool, rpm, short
        self.items = []                 # (kind, words dict, feed) or ('raw', text)
        self.pos = [None, None, None]

    def raw(self, text):
        self.items.append(('raw', text, None))

    def note(self, text):
        self.items.append(('raw', comment(text), None))

    def g0(self, x=None, y=None, z=None):
        self.items.append(('G0', dict(X=x, Y=y, Z=z), None))
        self._at(x, y, z)

    def g1(self, x=None, y=None, z=None, f=F_SLOT):
        self.items.append(('G1', dict(X=x, Y=y, Z=z), f))
        self._at(x, y, z)

    def arc(self, p, z, f):
        i, j = p.c[0] - p.p0[0], p.c[1] - p.p0[1]
        self.items.append(('G3' if p.ccw else 'G2', dict(X=p.p1[0], Y=p.p1[1], Z=z, I=i, J=j), f))
        self._at(p.p1[0], p.p1[1], z)

    def _at(self, x, y, z):
        self.pos = [x if x is not None else self.pos[0], y if y is not None else self.pos[1],
                    z if z is not None else self.pos[2]]

    def travel(self, x, y):
        """To over (x, y) and down to Z_NEAR by rapids, never lower: the first XY rapid of a section comes at Z_TOOL when
        it follows a tool change (emit() decides), else lifts to Z_TRAV first."""
        self.items.append(('travel', dict(X=x, Y=y), None))
        self.pos = [x, y, Z_NEAR]

    def lift(self):
        self.g0(z=Z_TRAV)

    def path(self, prims, z0, z1, f, f_arc=None):
        tot = plen(prims)
        s = 0.0
        for p in prims:
            s += p.length()
            z = z0 + (z1 - z0) * s / tot
            if p.kind == 'L':
                self.g1(p.p1[0], p.p1[1], z, f)
            else:
                self.arc(p, z, f_arc or f)


def emit(header, secs, feeds=None):
    """The program's text. Returns the lines and, for every move line, (line number 1-based, section, item)."""
    out = [comment(h) for h in header] + list(PREAMBLE)
    tool, rpm, lastf = None, None, None
    idx = []
    for si, sec in enumerate(secs):
        fresh = False
        if sec.tool != tool:
            if tool is not None:
                out.append('G0 Z%s' % fmt(Z_TOOL))
            out += ['', comment('T%d' % sec.tool)]
            for t in TOOL_BLOCK:
                out.append(t % sec.tool if 'T%d' in t else (t % sec.rpm if '%d' in t else t))
            tool, rpm, lastf, fresh = sec.tool, sec.rpm, None, True
        out += ['', comment(sec.name)]
        if sec.rpm != rpm:
            out.append('S%d M3' % sec.rpm)
            rpm = sec.rpm
        z = None if fresh else Z_TRAV
        for k, (kind, w, f) in enumerate(sec.items):
            if kind == 'raw':
                out.append(w)
                if w.startswith('S'):
                    rpm = int(w.split()[0][1:])
                continue
            if kind == 'travel':
                if fresh:
                    out.append('G0 X%s Y%s Z%s' % (fmt(w['X']), fmt(w['Y']), fmt(Z_TOOL)))
                    fresh = False
                else:
                    if z is None or z < Z_TRAV - 1e-9:
                        out.append('G0 Z%s' % fmt(Z_TRAV))
                    out.append('G0 X%s Y%s' % (fmt(w['X']), fmt(w['Y'])))
                idx.append((len(out) + 1, si, k))
                out.append('G0 Z%s' % fmt(Z_NEAR))
                z = Z_NEAR
                continue
            if fresh:
                raise SystemExit('section %s moves before its first travel' % sec.name)
            if feeds is not None and (si, k) in feeds:
                f = feeds[(si, k)]
            words = ' '.join('%s%s' % (a, fmt(w[a])) for a in 'XYZIJ' if w.get(a) is not None)
            text = '%s %s' % (kind, words)
            if kind != 'G0' and f != lastf:
                text += ' F%d' % f
                lastf = f
            idx.append((len(out) + 1, si, k))
            out.append(text)
            if w.get('Z') is not None:
                z = w['Z']
    out += POSTAMBLE
    return out, idx


# ------------------------------------------------------------------------------------------------ the job
class Job:
    def __init__(self, a):
        self.T = a.sheet
        self.fin_off = a.fin_offset
        self.rec, self.parts = DD.load()
        self.panels = {p['name']: p for p in self.rec['panels_as_cut']}
        T = self.T
        # how much of the face is sanded off after glue, and the engraving cut that much deeper, so that the face left
        # is design D exactly (README, "Review fixes": the panel depth)
        self.depth, self.sanded, self.proud = {}, {}, {}
        for q in self.parts:
            n = q['name']
            self.depth[n] = a.depths.get(n, DEPTH_DEFAULT)
            self.sanded[n] = round(max(0.0, T - self.depth[n] + GLUE), 4)
            self.proud[n] = a.proud if a.proud is not None else math.ceil(self.sanded[n] * 100 - 1e-6) / 100
            if self.sanded[n] > PROUD_MAX + 1e-9:
                raise SystemExit('the %s panel is %.2f deep under a %.2f sheet: %.2f would be sanded off the face, over '
                                 '%.2f. Face the plate\'s back or use thinner stock (CAD README, "Measure before '
                                 'cutting")' % (n, self.depth[n], T, self.sanded[n], PROUD_MAX))
            q['feats'] = copy.deepcopy(q['feats'])
            for fl in q['feats']['fills']:
                fl['depth'] = round(fl['depth'] + self.proud[n], 4)
            for ln in q['feats']['lines']:
                ln['depths'] = [round(d + self.proud[n], 4) for d in ln['depths']]
        self.rough = []
        z = 0.0
        while round(-(z - ROUGH_STEP), 6) <= T - 0.5 + 1e-9:
            z = round(z - ROUGH_STEP, 4)
            self.rough.append(z)
        free, z = [], self.rough[-1]
        while z - FREE_STEP > -T + 1e-9:
            z = round(z - FREE_STEP, 4)
            free.append(z)
        free += [round(-T, 4), round(-(T + 0.15), 4), round(-(T + 0.40), 4), round(-(T + FREE_PAST), 4)]
        self.free = sorted(set(free), reverse=True)
        self.z_out = self.free[-1]
        self.z_hole = self.z_out            # the holes go as deep as the outlines: through whenever the parts come free
        self.orbit = R1 - HOLE_SHRINK
        for q in self.parts:
            q['rough_loop'] = rrect_cw(q['cx'], q['cy'], q['w'] + 2 * (R1 + FIN_ALLOW), q['h'] + 2 * (R1 + FIN_ALLOW),
                                       q['r'] + R1 + FIN_ALLOW)
            ro = R1 - self.fin_off
            q['fin_loop'] = rrect_cw(q['cx'], q['cy'], q['w'] + 2 * ro, q['h'] + 2 * ro, q['r'] + ro)
            q['seam'] = q['rough_loop'][0].p0
            q['holes_b'] = [(q['cx'] + h['c'][0], q['cy'] + h['c'][1], h['r']) for h in q['feats']['holes']]
        bot = [q for q in self.parts if q['name'] == 'bottom'][0]
        top = [q for q in self.parts if q['name'] == 'top'][0]
        self.touch = (TOUCH[0], round((bot['y0'] + bot['h'] + top['y0']) / 2, 1))
        reach = R1 + FIN_ALLOW + R1
        self.cut_x = max(q['x0'] + q['w'] for q in self.parts) + reach
        self.cut_y = max(q['y0'] + q['h'] for q in self.parts) + reach
        self.cut_lo = min(min(q['x0'], q['y0']) for q in self.parts) - reach
        self.clamp_x = math.ceil((self.cut_x + 3.0) * 10) / 10
        self.clamp_y = math.ceil((self.cut_y + 3.0) * 10) / 10

    # ---------------------------------------------------------------------------- T2
    def fill_op(self, sec, q, fl):
        off = (q['cx'], q['cy'])
        sh = fl['shape']
        dmax = DD.inradius(sh) - 0.1
        n = max(1, int(math.ceil(dmax / FILL_STEP)))
        loops = [shape_loop(DD.boundary(sh, dmax * k / n), off) for k in range(n + 1)]   # boundary first, innermost last
        levels = even_levels(fl['depth'])
        order = loops[::-1]                                     # level 1: from the inside out
        cur = order[0]
        cur = rotate_to(cur, tuple(sec.pos[:2]) if sec.pos[0] is not None else cur[0].p0)
        sec.travel(*cur[0].p0)
        z = -levels[0]
        sec.g1(z=z, f=F_ENG_IN)
        for li, L in enumerate(levels):
            z = -L
            seq = order if li % 2 == 0 else order[::-1]
            for k, lp in enumerate(seq):
                lp = rotate_to(lp, tuple(sec.pos[:2]))
                if k == 0:
                    if math.dist(lp[0].p0, sec.pos[:2]) > 1e-6:
                        sec.g1(lp[0].p0[0], lp[0].p0[1], sec.pos[2], F_ENG)
                    if abs(sec.pos[2] - z) > 1e-9:
                        sec.g1(z=z, f=F_ENG_IN)                 # the next level, in place: a 0.2 plunge at most
                else:
                    sec.g1(lp[0].p0[0], lp[0].p0[1], z, F_ENG)  # link to the next loop, inside the shape
                sec.path(lp, z, z, F_ENG)
        sec.lift()
        return n + 1, levels

    def stroke_op(self, sec, q, ln, start_end=0):
        """A groove along a polyline, its depth linear between points (a taper), cut depth first in ENG_STEP levels,
        each level exactly min(design depth, level), the bit staying in its own groove between levels."""
        P = [(q['cx'] + x, q['cy'] + y) for x, y in ln['pts']]
        D = list(ln['depths'])
        if start_end:
            P, D = P[::-1], D[::-1]
        dmax = max(D)
        levels = even_levels(dmax)
        for L in levels[:-1]:                                   # the points where the depth crosses a level
            P2, D2 = [P[0]], [D[0]]
            for a, b, da, db in zip(P[:-1], P[1:], D[:-1], D[1:]):
                if (da - L) * (db - L) < -1e-12:
                    t = (L - da) / (db - da)
                    P2.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
                    D2.append(L)
                P2.append(b)
                D2.append(db)
            P, D = P2, D2
        D = np.array(D)
        prev, at = 0.0, None
        for L in levels:
            idx = np.nonzero(D > prev + 1e-9)[0]
            a, b = max(idx[0] - 1, 0), min(idx[-1] + 1, len(D) - 1)
            if prev == 0.0:
                a, b = idx[0], idx[-1]
            if at is None:
                sec.travel(*P[a])
                sec.g1(z=-min(D[a], L), f=F_ENG_IN)
                seq = range(a, b + 1)
            else:
                fwd = abs(at - a) <= abs(at - b)
                tgt = a if fwd else b
                stp = 1 if tgt > at else -1
                for k in (range(at + stp, tgt + stp, stp) if tgt != at else []):     # along its own groove
                    sec.g1(P[k][0], P[k][1], -min(D[k], prev), F_ENG)
                if abs(sec.pos[2] + min(D[tgt], L)) > 1e-9:
                    sec.g1(z=-min(D[tgt], L), f=F_ENG_IN)
                seq = range(a, b + 1) if fwd else range(b, a - 1, -1)
            first = True
            for k in seq:
                if first:
                    first = False
                    continue
                sec.g1(P[k][0], P[k][1], -min(D[k], L), F_ENG)
            at = seq[-1]
            prev = L
        sec.lift()
        return levels

    def engrave_top(self):
        q = [p for p in self.parts if p['name'] == 'top'][0]
        P = self.proud['top']
        sec = Sec('Top inlay engraving, T2 30 deg V - the four moon shadings %.2f deep in levels of 0.2 or less, each '
                  'with its %.2f dark limb, right to left, S%d F%d plunge F%d' % (0.45 + P, 0.20 + P, S_ENG, F_ENG,
                                                                                   F_ENG_IN), 2, S_ENG, 'top_engraving')
        groups = {}
        for fl in q['feats']['fills']:
            groups.setdefault(fl['group'], {})['fill'] = fl
        for ln in q['feats']['lines']:
            groups.setdefault(ln['group'], {})['line'] = ln
        def gx(g):
            sh = groups[g]['fill']['shape']
            return (sh['c'] if sh['kind'] == 'halfdisc' else sh['c1'])[0]
        order = sorted(groups, key=lambda g: -gx(g))            # right to left: the T2 comes from the back right
        info = []
        for g in order:
            fl, ln = groups[g]['fill'], groups[g]['line']
            kind = fl['shape']['kind']
            sec.note('%s moon %s, its lit part a V-pocket %.2f deep' % ('quarter' if kind == 'halfdisc' else 'crescent',
                                                                       g, fl['depth']))
            nl, lv = self.fill_op(sec, q, fl)
            sec.note('%s moon %s, the dark limb, %.2f deep' % ('quarter' if kind == 'halfdisc' else 'crescent', g,
                                                             max(ln['depths'])))
            p0 = (q['cx'] + ln['pts'][0][0], q['cy'] + ln['pts'][0][1])
            p1 = (q['cx'] + ln['pts'][-1][0], q['cy'] + ln['pts'][-1][1])
            se = 0 if math.dist(p0, sec.pos[:2]) <= math.dist(p1, sec.pos[:2]) else 1
            self.stroke_op(sec, q, ln, se)
            info.append(dict(group=g, kind=kind, loops=nl, levels=[round(v, 3) for v in lv]))
        self.t2_end = tuple(sec.pos[:2])
        return sec, info

    def engrave_bottom(self):
        q = [p for p in self.parts if p['name'] == 'bottom'][0]
        P = self.proud['bottom']
        sec = Sec('Bottom inlay engraving, T2 30 deg V - the 16 sun rays %.2f at the sun to %.2f at the tip, in levels '
                  'of 0.2 or less, each from its root, nearest first, S%d F%d plunge F%d' % (
                      0.50 + P, 0.20 + P, S_ENG, F_ENG, F_ENG_IN), 2, S_ENG, 'bottom_engraving')
        left = list(range(len(q['feats']['lines'])))
        pos = self.t2_end
        n = 0
        while left:
            k = min(left, key=lambda j: math.dist((q['cx'] + q['feats']['lines'][j]['pts'][0][0],
                                                   q['cy'] + q['feats']['lines'][j]['pts'][0][1]), pos))
            left.remove(k)
            ln = q['feats']['lines'][k]
            root_first = 0 if ln['depths'][0] >= ln['depths'][-1] else 1
            self.stroke_op(sec, q, ln, root_first)
            pos = tuple(sec.pos[:2])
            n += 1
        return sec, n

    # ---------------------------------------------------------------------------- T1
    def holes(self):
        sec = Sec('The two holes, T1 - %.2f through, helix r %.4f, %.1f a turn from Z%s to Z%s at F%d, climb, out every '
                  '%.1f for the chips, a full turn at the bottom' % (
                      2 * (self.orbit + R1), self.orbit, HELIX_PITCH, fmt(Z_RAMP0), fmt(self.z_hole), F_HELIX,
                      CHIP_LIFT), 1, S_CUT, 'holes')
        hs = [(q['name'],) + h for q in sorted(self.parts, key=lambda p: -p['cy']) for h in q['holes_b']]
        for name, cx, cy, r in hs:
            sec.note('%s inlay hole at X%s Y%s' % (name, fmt(cx), fmt(cy)))
            rho = self.orbit
            o = (cx + rho, cy)
            sec.travel(*o)
            sec.g1(z=Z_RAMP0, f=F_DOWN)
            z, nxt = Z_RAMP0, -CHIP_LIFT
            circ = Prim('A', o, o, (cx, cy), True)
            first = True
            while z > self.z_hole + 1e-9:
                z = round(max(self.z_hole, z - HELIX_PITCH), 4)
                sec.arc(circ, z, F_HELIX)
                first = False
                if z <= nxt + 1e-9 and z > self.z_hole + 1e-9:
                    sec.g1(cx, cy, z, F_HELIX)                    # to the middle, off the wall
                    sec.g0(z=Z_NEAR)                              # straight up out of the hole: the chips with it
                    sec.g1(z=round(z + LIFT_BACK, 4), f=F_DOWN)   # back down the open bore
                    sec.g1(o[0], o[1], z, F_HELIX)
                    nxt = round(nxt - CHIP_LIFT, 4)
            sec.arc(circ, self.z_hole, F_HELIX)                  # a full turn at the bottom
            sec.g1(cx, cy, self.z_hole, F_HELIX)
            sec.lift()
        return sec

    def rough_op(self, q):
        loop = q['rough_loop']
        sec = Sec('%s inlay outline roughing, T1 - the channel ramped down %.1f a lap to Z%s, climb, F%d, corners F%d, '
                  '%.2f left for the finishing lap' % (q['name'].capitalize(), ROUGH_STEP, fmt(self.rough[-1]), F_SLOT,
                                                       F_SLOT_ARC, FIN_ALLOW), 1, S_CUT, 'rough_' + q['name'])
        air = tail(loop, AIR_RAMP)
        sec.travel(*air[0].p0)
        sec.g1(z=Z_RAMP0, f=F_DOWN)
        sec.path(air, Z_RAMP0, 0.0, F_SLOT, F_SLOT_ARC)        # in air: from 0.5 over the top down to it at the seam
        z = 0.0
        for z1 in self.rough:
            sec.path(loop, z, z1, F_SLOT, F_SLOT_ARC)
            z = z1
        q['floor'] = (0.0 if len(self.rough) < 2 else self.rough[-2], self.rough[-1])  # the last lap: from, to
        sec.lift()
        return sec

    def reenter(self, sec, q):
        """Back into a part's channel along its own ramp: over the point REENTRY before the seam, down to OVER_FLOOR over
        the floor there, then along the loop to the seam reaching the depth the last lap ended at."""
        a, b = q['floor']
        loop = q['rough_loop']
        L = plen(loop)
        tl = tail(loop, REENTRY)
        f_there = b + (a - b) * REENTRY / L
        sec.travel(*tl[0].p0)
        sec.g1(z=round(f_there + OVER_FLOOR, 4), f=F_DOWN)
        sec.path(tl, round(f_there + OVER_FLOOR, 4), b, F_SLOT, F_SLOT_ARC)

    def freeing(self, order):
        sec = Sec('Freeing both inlays, T1 - level by level from Z%s to Z%s, %.2f under the sheet, laps of %.2f or less, '
                  'the first on each inlay up to %.2f just past its seam where the roughing ramp ended, a flat lap at the '
                  'bottom, climb, F%d, corners F%d' % (
                      fmt(self.rough[-1]), fmt(self.z_out), -self.z_out - self.T, FREE_STEP, ROUGH_STEP, F_SLOT,
                      F_SLOT_ARC), 1, S_CUT, 'freeing')
        last = None
        parts = list(order)
        for li, z1 in enumerate(self.free):
            sec.note('Freeing - both inlays, a lap down to Z%s%s' % (
                fmt(z1), ', the sheet is %.2f' % self.T if abs(z1 + self.T) < 1e-9 else ''))
            for q in parts:
                if last is not q:
                    if last is not None:
                        sec.lift()
                    self.reenter(sec, q)
                a, b = q['floor']
                sec.path(q['rough_loop'], b, z1, F_SLOT, F_SLOT_ARC)
                q['floor'] = (b, z1)
                if li == len(self.free) - 1:
                    sec.path(q['rough_loop'], z1, z1, F_SLOT, F_SLOT_ARC)   # flat: the ramp's wedge out, all through
                    q['floor'] = (z1, z1)
                last = q
            parts = parts[::-1]
        sec.lift()
        return sec, last

    def finishing(self, order):
        sec = Sec('Finishing laps, T1 - one climb lap each at full depth Z%s, %.2f off the wall to size, an arc in and '
                  'out, F%d S%d' % (fmt(self.z_out), FIN_ALLOW + self.fin_off, F_FIN, S_FIN), 1, S_FIN, 'finishing')
        lr = FIN_ALLOW + self.fin_off
        for q in order:
            ps = q['seam']
            # the seam on the left side, going up: t = (0, 1), out = (-1, 0)
            sec.note('%s inlay finishing lap, to %.3f x %.3f' % (q['name'], q['w'] - 2 * self.fin_off,
                                                                 q['h'] - 2 * self.fin_off))
            sec.travel(*ps)
            sec.g1(z=self.z_out, f=F_DOWN)                       # in the channel, cut through: in air
            back = (ps[0], ps[1] - lr)
            sec.g1(back[0], back[1], self.z_out, F_FIN)
            qpt = (ps[0] + lr, ps[1])
            sec.arc(Prim('A', back, qpt, ps, True), self.z_out, F_FIN)          # quarter arc onto the wall, tangent
            fl = rotate_to(q['fin_loop'], qpt)
            sec.path(fl, self.z_out, self.z_out, F_FIN)
            sec.arc(Prim('A', qpt, (ps[0], ps[1] + lr), ps, True), self.z_out, F_FIN)   # and off it
            sec.lift()
        return sec

    def sections(self):
        s1, top_info = self.engrave_top()
        s2, nrays = self.engrave_bottom()
        s3 = self.holes()
        bot = [q for q in self.parts if q['name'] == 'bottom'][0]
        top = [q for q in self.parts if q['name'] == 'top'][0]
        # after the holes (the bottom one last) the nearest outline is the bottom one
        r1, r2 = self.rough_op(bot), self.rough_op(top)
        s6, end_part = self.freeing([top, bot])
        fin_order = [end_part] + [q for q in (bot, top) if q is not end_part]
        s7 = self.finishing(fin_order)
        self.info = dict(top_moons=top_info, rays=nrays, fin_order=[q['name'] for q in fin_order])
        return [s1, s2, s3, r1, r2, s6, s7]

    # ---------------------------------------------------------------------------- header
    def header(self, secs, minutes, restart=None, k=0, recover=False):
        T = self.T
        bot = [q for q in self.parts if q['name'] == 'bottom'][0]
        top = [q for q in self.parts if q['name'] == 'top'][0]
        tools = []
        for s in secs:
            if not tools or tools[-1] != s.tool:
                tools.append(s.tool)
        tl = ' then '.join('T%d' % t for t in tools)
        if recover:
            tag = ' - RECOVERY, THE FINISHING LAPS AGAIN ON THE SAME ZERO'
        elif restart is not None:
            tag = ' - RESTART AT SECTION %d OF %d, %s' % (k + 1, len(self.secs), restart)
        else:
            tag = ''
        hole_d = 2 * (self.orbit + R1)
        pb, pt = self.panels['bottom'], self.panels['top']
        meas = ' measured' if pb.get('measured') or pt.get('measured') else ''
        tx, ty = fmt(self.touch[0]), fmt(self.touch[1])
        dep = 'bottom %.2f and top %.2f' % (self.depth['bottom'], self.depth['top'])
        snd = 'bottom %.2f and top %.2f' % (self.sanded['bottom'], self.sanded['top'])
        prd = 'bottom %.2f and top %.2f' % (self.proud['bottom'], self.proud['top'])
        h = ['PENDANT INLAYS, DESIGN D PIERCED MOONS AND SUN, %.2f 6061%s: the top inlay %.3f x %.3f and the bottom inlay '
             '%.3f x %.3f, corners R%.1f, both on the 100 x 100 x %.2f blank, ONE SETUP, ONE PROGRAM. XY0 = the FRONT-LEFT '
             'corner of the blank. Z0 = the SHEET TOP, touched off at X%s Y%s between the two inlays. Tools %s, %d tool '
             'load%s' % (T, tag, top['w'], top['h'], bot['w'], bot['h'], top['r'], T, tx, ty, tl, len(tools),
                         's' if len(tools) > 1 else ''),
             'TIME: about %.0f min by nc_time.py, about 1 min a tool load included, the Carvera figure runs longer, '
             'take that' % minutes,
             'PARTS: bottom inlay X%.3f..%.3f Y%.3f..%.3f, top inlay X%.3f..%.3f Y%.3f..%.3f, both long along X, '
             'engraved face up, the NECK TOWARD +Y, the back of the machine. A %.2f hole through the middle of each, '
             'X%s Y%s and X%s Y%s. Cuts stop at X%.2f Y%.2f and %.2f inside the front and left edges' % (
                 bot['x0'], bot['x0'] + bot['w'], bot['y0'], bot['y0'] + bot['h'], top['x0'], top['x0'] + top['w'],
                 top['y0'], top['y0'] + top['h'], hole_d, fmt(bot['cx']), fmt(bot['cy']), fmt(top['cx']),
                 fmt(top['cy']), self.cut_x, self.cut_y, self.cut_lo),
             'MEASURE FIRST: the sheet with a micrometer or calipers, built for %.2f, more than 0.03 off: rebuild with '
             '--sheet T. The oak panels with calipers, built for%s bottom %.3f x %.3f and top %.3f x %.3f with 0.08 a '
             'side, more than 0.02 off: rebuild with --measured bottom=WxH,top=WxH. And the DEPTH of each panel at its '
             'middle, built for %s: the face sanded flush after glue loses the sheet less the depth plus 0.04 of glue, '
             'built for %s, so the engraving is cut %s deeper to leave design D. More than 0.02 off: rebuild with '
             '--depth bottom=D,top=D. Under %.2f deep: do not cut, the plate would stand too proud' % (
                 T, meas, pb['w'], pb['h'], pt['w'], pt['h'], dep, snd, prd, T + GLUE - PROUD_MAX),
             'HOLDING: X-Fasten tape under the WHOLE blank, pressed down hard, on a flat sacrificial board 3 mm or '
             'more: the outlines and holes go %.2f under the sheet so that they still free the inlays with the zero 0.5 '
             'high. CLAMPS only at X%.1f or more, or Y%.1f or more, on the spare L, no taller than %.0f over the sheet: '
             'the collet nut comes down to %.1f over it. Nothing within 10 of the front or left edge taller than %.0f '
             'over the sheet' % (-self.z_out - T, self.clamp_x, self.clamp_y, CLAMP_MAX, self.z_out + S.STICK,
                                 CLAMP_MAX),
             'ORDER: T2 engraves the top inlay, its four moon shadings, V-pockets %.2f deep in levels of 0.2 or less, '
             'each with its %.2f dark limb, right to left, then the bottom inlay, the 16 sun rays %.2f at the sun to '
             '%.2f at the tip. T1 bores the two holes %.2f, a helix 0.1 a turn to Z%s, as deep as the outlines, out '
             'every %.1f for the chips, a full turn at the bottom. Then T1 cuts the OUTLINES LAST: each channel roughed '
             'to Z%s in %.1f laps leaving %.2f, both freed level by level to Z%s, then one climb finishing lap each at '
             'full depth, F%d S%d. No tabs, the inlays stay on the tape' % (
                 0.45 + self.proud['top'], 0.20 + self.proud['top'], 0.50 + self.proud['bottom'],
                 0.20 + self.proud['bottom'], hole_d, fmt(self.z_hole), CHIP_LIFT, fmt(self.rough[-1]), ROUGH_STEP,
                 FIN_ALLOW, fmt(self.z_out), F_FIN, S_FIN),
             'AIR BLAST ON for the whole job, M7. No cutting fluid near the outlines: fluid that gets under the tape lets '
             'a freed inlay move during its finishing lap. A drop on the bit before T1, if any']
        if tools[0] == 2:
            h.append('AT THE START: T2, the 30 deg V-bit with the 0.3 tip, 20 out of the collet. Check the tip under a '
                     'loupe, a chipped tip cuts the lines wide. TOUCH OFF Z0 on the sheet top at X%s Y%s with paper, then '
                     'jog down the paper\'s thickness, about %.1f, calipers on the paper, and set Z0 there. A paper zero '
                     'left as it is engraves every line that much shallower' % (tx, ty, PAPER))
        else:
            h.append('AT THE START: T1, the 3.175 single-flute O-flute, 20 out of the collet. XY0 and Z0 as line 2 '
                     'says, the Carvera measures T1 on its setter')
        if tools == [2, 1]:
            h.append('AT THE TOOL CHANGE TO T1: blow the chips off. Look at the engraving: four moons and 16 rays, every '
                     'one cut, no skipped stretch. Press the tape down at the blank corners. T1 is the 3.175 single-flute '
                     'O-flute, 20 out. Z0 stays as it is')
        h += ['AFTER THE LAST LAP, BEFORE PEELING: press each inlay down and look that it sits where it was cut, the '
              'channel even all round. Inside jaws in each hole, cut %.2f: the cutter\'s real size is the hole less '
              '%.3f. Caliper each inlay both ways at MID-THICKNESS, below the top burr: bottom %.3f x %.3f, top %.3f x '
              '%.3f, to 0.02. Only if an inlay is more than 0.02 big AND its hole reads under %.2f by the same amount '
              'within 0.01: rebuild with --fin-offset half the excess and run recover/%s, TOUCHING NEITHER XY0 NOR Z0' % (
                  hole_d, 2 * self.orbit, bot['w'] - 2 * self.fin_off, bot['h'] - 2 * self.fin_off,
                  top['w'] - 2 * self.fin_off, top['h'] - 2 * self.fin_off, hole_d, RECOVER),
              'AFTER: lift each inlay off flat with a thin blade. Deburr the BACK edges of the outline and the hole flat '
              'with a fine file or a scraper held flat, without rounding the top edge, a burr on the back holds the '
              'plate off the floor or catches the oak wall. Leave the face, it is sanded flush after glue. Mark the back '
              'T or B and an arrow toward the neck, +Y here. Dry fit each in its own panel before glue, the bottom one '
              'is taller and does not go in the top panel',
              'README: hardware/cnc/pendant_inlays_alu/README.md']
        if recover:
            h.insert(1, 'RECOVERY, NOT A RESTART: DO NOT TOUCH XY0 OR Z0. The inlays are free on the tape where they '
                        'were cut, and this lap follows them only on the zero they were cut on. Run it only when the '
                        'check BEFORE PEELING called for it, after the rebuild with --fin-offset, built with %.3f: each '
                        'wall %.3f further in than the first lap' % (self.fin_off, self.fin_off))
        elif restart is not None:
            free_note = ''
            if k >= len(self.secs) - 2:
                free_note = (', but not once the freeing has passed Z%s: the inlays are free then, and an XY0 set again '
                             'by eye puts these laps into them, stop and caliper them instead' % fmt(-T))
            h.insert(1, 'RESTART: after a feed hold, a stop or an alarm with the zero still set, TOUCH NOTHING, XY0 and '
                        'Z0 stay as they were. Only if the zero was lost, a power cut: set XY0 again on the front-left '
                        'corner of the blank and Z0 on the sheet top at X%s Y%s, touched off with paper, then jogged '
                        'down the paper\'s thickness%s. The first move down is a feed. Anything this section had already cut is cut '
                        'again, in air' % (tx, ty, free_note))
        for x in h:
            comment(x)
        return h

    def restart_name(self, k):
        return 'from_section%d_%s.cnc' % (k + 1, self.secs[k].short)


def nc_minutes(lines):
    import nc_time
    return sum(t for _s, _k, _d, t, _z in nc_time.classify(lines))


def load_feeds(job, secs, feeds):
    """Simulate the program and slow every feed move whose bite or chip is over the limits: only F words change."""
    lines, idx = emit(['x'], secs, feeds)
    where = {ln: (si, k) for ln, si, k in idx}
    mv = S.parse(lines)
    sh = S.Sheet(BLANK[0], BLANK[1], job.T, g=0.02)
    recs = S.run(sh, mv)
    new = dict(feeds)
    worst = []
    for m, r in zip(mv, recs):
        if m['g'] == 0 or r.get('skipped') or m['line'] not in where:
            continue
        load, fz, h, ae = S.load_of(m, r)
        cmax = S.chip_cap(m['tool'], ae, CHIP_MAX)
        cap_l = LOAD_MAX if m['tool'] == 1 else LOAD_MAX_T2
        L3, Lxy = S.length(m)
        if Lxy < 1e-6:
            continue                                       # Z-only feeds: judged by the check as plunges
        k = 1.0
        peak = S.peak_load(m, r)                           # the bite where the move starts or ends, a T1 slot
        if load > cap_l:
            k = min(k, cap_l / load)
        if peak > cap_l:
            k = min(k, cap_l / peak)
        if r['vol'] > 1e-4 and h > cmax:
            k = min(k, cmax / h)
        if k < 1.0:
            f = max(50, int(m['f'] * k / 10) * 10)
            new[where[m['line']]] = min(f, int(m['f']))
            worst.append((round(max(load, peak), 4), m['line'], int(m['f']), f))
    return new, sorted(worst, reverse=True)


def build(a):
    os.makedirs(os.path.join(NC, 'restart'), exist_ok=True)
    job = Job(a)
    secs = job.sections()
    job.secs = secs
    feeds, slowed_all = {}, []
    for _ in range(3):
        feeds2, slowed = load_feeds(job, secs, feeds)
        slowed_all += slowed
        if feeds2 == feeds:
            break
        feeds = feeds2
    lines, idx = emit(job.header(secs, 0.0), secs, feeds)
    minutes = nc_minutes(lines) + len({s.tool for s in secs})
    lines, idx = emit(job.header(secs, minutes), secs, feeds)
    import holes_nc as H
    H.check_travel(lines, PROG, BLANK[0], BLANK[1])
    open(os.path.join(NC, PROG), 'w').write('\n'.join(lines) + '\n')
    sec_lines = {}
    for ln, si, k in idx:
        sec_lines.setdefault(si, [ln, ln])
        sec_lines[si][1] = ln
    rec = dict(sheet=job.T, blank=list(BLANK), fin_offset=job.fin_off, touch=list(job.touch), program=PROG,
               minutes=round(minutes, 1), r1=R1, fin_allow=FIN_ALLOW, orbit=job.orbit, hole_shrink=HOLE_SHRINK,
               z=dict(hole=job.z_hole, rough=job.rough, free=job.free, out=job.z_out),
               feeds=dict(F_ENG=F_ENG, F_ENG_IN=F_ENG_IN, F_SLOT=F_SLOT, F_SLOT_ARC=F_SLOT_ARC, F_HELIX=F_HELIX,
                          F_FIN=F_FIN, F_DOWN=F_DOWN, S_ENG=S_ENG, S_CUT=S_CUT, S_FIN=S_FIN),
               limits=dict(load_t1=LOAD_MAX, load_t2=LOAD_MAX_T2, chip=CHIP_MAX, clamp_max=CLAMP_MAX),
               clamp=[job.clamp_x, job.clamp_y], cuts_to=[round(job.cut_x, 3), round(job.cut_y, 3)],
               cut_lo=round(job.cut_lo, 3),
               parts=[dict(name=q['name'], w=q['w'], h=q['h'], r=q['r'], x0=q['x0'], y0=q['y0'], cx=q['cx'], cy=q['cy'],
                           holes=q['holes_b']) for q in job.parts],
               panels={k: dict(w=v['w'], h=v['h'], measured=bool(v.get('measured'))) for k, v in job.panels.items()},
               sections=[dict(name=s.name, short=s.short, tool=s.tool, rpm=s.rpm,
                              lines=sec_lines.get(i)) for i, s in enumerate(secs)],
               slowed_moves=len(feeds), info=job.info, restarts=[],
               slowed=[dict(section=secs[si].short, item=k, F=f) for (si, k), f in sorted(feeds.items())],
               glue=GLUE, paper=PAPER, panel_depth=job.depth, sanded=job.sanded, proud=job.proud,
               claims=dict(free_step=FREE_STEP, free_first_lap_max=ROUGH_STEP, rough_step=ROUGH_STEP))
    for k in range(1, len(secs)):
        sub = secs[k:]
        sfeeds = {(si - k, it): f for (si, it), f in feeds.items() if si >= k}
        tagname = secs[k].name.split(' - ')[0]
        hl = job.header(sub, 0.0, restart=tagname, k=k)
        ls, _ = emit(hl, sub, sfeeds)
        mins = nc_minutes(ls) + len({s.tool for s in sub})
        ls, _ = emit(job.header(sub, mins, restart=tagname, k=k), sub, sfeeds)
        H.check_travel(ls, job.restart_name(k), BLANK[0], BLANK[1])
        name = job.restart_name(k)
        open(os.path.join(NC, 'restart', name), 'w').write('\n'.join(ls) + '\n')
        rec['restarts'].append(dict(section=k + 1, file='restart/' + name, minutes=round(mins, 1)))
    # the --fin-offset recovery: the finishing laps alone, its header says to touch neither XY0 nor Z0
    os.makedirs(os.path.join(NC, 'recover'), exist_ok=True)
    kf = len(secs) - 1
    sub = secs[kf:]
    sfeeds = {(si - kf, it): f for (si, it), f in feeds.items() if si >= kf}
    ls, _ = emit(job.header(sub, 0.0, k=kf, recover=True), sub, sfeeds)
    mins = nc_minutes(ls) + 1
    ls, _ = emit(job.header(sub, mins, k=kf, recover=True), sub, sfeeds)
    H.check_travel(ls, RECOVER, BLANK[0], BLANK[1])
    open(os.path.join(NC, 'recover', RECOVER), 'w').write('\n'.join(ls) + '\n')
    rec['recover'] = dict(file='recover/' + RECOVER, section=kf + 1, minutes=round(mins, 1))
    # each section's minutes: what is left at its start less what is left at the next, tool loads apart
    left = [minutes - len({s.tool for s in secs})] + [r['minutes'] - len({s.tool for s in secs[r['section'] - 1:]})
                                                      for r in rec['restarts']] + [0.0]
    for i, s in enumerate(rec['sections']):
        s['minutes'] = round(left[i] - left[i + 1], 1)
    json.dump(rec, open(os.path.join(NC, 'build.json'), 'w'), indent=1)
    print('%s: %d lines, about %.0f min with the tool loads, %d moves slowed for load, %d restart files' % (
        PROG, len(lines), minutes, len(feeds), len(rec['restarts'])), flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--measured', default='', help='oak panels by calipers, "bottom=WxH,top=WxH": runs inlays.py and '
                    'engravings.py with it first')
    ap.add_argument('--allow', type=float, help='fit a side, passed to inlays.py (default its own 0.08)')
    ap.add_argument('--sheet', type=float, default=2.0, help='the sheet thickness as measured (default 2.00)')
    ap.add_argument('--fin-offset', type=float, default=0.0, help='the finishing lap this much further in (README)')
    ap.add_argument('--depth', default='', help='the oak panels\' depth at the middle by calipers, "bottom=D,top=D" or '
                    'one D for both (default %.2f)' % DEPTH_DEFAULT)
    ap.add_argument('--proud', type=float, help='cut the engraving this much deeper instead of the sanding worked out '
                    'from --sheet and --depth (README, "Review fixes")')
    ap.add_argument('--no-check', action='store_true')
    a = ap.parse_args()
    a.depths = {}
    for item in filter(None, a.depth.replace(' ', '').split(',')):
        if '=' in item:
            n, v = item.split('=')
            if n not in ('bottom', 'top'):
                raise SystemExit('--depth: bottom= or top=, not %s' % n)
            a.depths[n] = float(v)
        else:
            a.depths = {'bottom': float(item), 'top': float(item)}
    for n, v in a.depths.items():
        if not 1.0 <= v <= 3.0:
            raise SystemExit('--depth %s=%.2f: the panels are about 2 deep' % (n, v))
    if a.proud is not None and not 0.0 <= a.proud <= PROUD_MAX:
        raise SystemExit('--proud from 0 to %.2f' % PROUD_MAX)
    if not 1.5 <= a.sheet <= 3.0:
        raise SystemExit('--sheet %.2f: this program is for 2 mm sheet' % a.sheet)
    if abs(a.fin_offset) > 0.1:
        raise SystemExit('--fin-offset over 0.1: measure again')
    if a.measured or a.allow is not None:
        cad = DD.CAD
        cmd = [PY, '-I', os.path.join(cad, 'inlays.py')]
        if a.measured:
            cmd += ['--measured', a.measured]
        if a.allow is not None:
            cmd += ['--allow', str(a.allow)]
        for c in (cmd, [PY, '-I', os.path.join(cad, 'engravings.py')]):
            r = subprocess.run(c)
            if r.returncode:
                raise SystemExit('FAILED: %s' % ' '.join(c))
        import importlib
        importlib.reload(DD.E)
    build(a)
    if a.no_check:
        return
    for c in ([PY, '-I', os.path.join(HERE, 'inlays_check.py')], [PY, '-I', os.path.join(HERE, 'inlays_sheet.py')]):
        r = subprocess.run(c)
        if r.returncode:
            print('\nFAILED: %s exited %d, see nc/check.json. DO NOT RUN THE PROGRAM.' % (os.path.basename(c[2]),
                                                                                         r.returncode))
            sys.exit(r.returncode)
    print('all checks passed: nc/check.json, sheet.png')


if __name__ == '__main__':
    main()
