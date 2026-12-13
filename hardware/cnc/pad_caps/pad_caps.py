"""
The headband's wooden pad caps on the Z1: six 4.3 caps and the 5.3 centre cap, plus a one-cap test job.
README.md beside this file says why it is built this way, what stock it needs and how to run it.

    ~/.local/share/crown-cad/bin/python -I pad_caps.py                       every default job, then the check
    ~/.local/share/crown-cad/bin/python -I pad_caps.py --job set --stock 28 151 8.0
    ~/.local/share/crown-cad/bin/python -I pad_caps.py --job set --stock 28 151 8.0 --faced 7.42   the bottom rebuilt for
                                                                                  the thickness measured after the top
    ~/.local/share/crown-cad/bin/python -I pad_caps.py --job set --stock 124.5 86 21.5   Kai's square piece, 2026-12-12

Jobs:  set    the seven caps on one strip, one behind the other along Y, the centre cap at the back; or, on a blank
              too short for that or FREE_MIN wider than it needs, in a hex in its front-left corner (README.md, "On a
              wide blank"): side 1 faced all over, side 2 cut only round the caps, clamps on the free wood
       test   one 4.3 cap on its own small blank, to see the countersink in the oak first
Writes nc/<job>_T<T>/ (nc/<job>_<W>x<L>_T<T>/ for the corner hex) pad_caps_<job>_1_TOP.cnc and
pad_caps_<job>_2_BOTTOM.cnc (one file per side), <job>.json (what the build did), then runs pad_caps_check.py on them,
which writes <job>_check.json, the sheet png and fails on any problem, then fixture_check.py with the clamp zones and the
spacer bars as clamps: as placed, with the bracket at BRACKET_MAX, and with each zero 0.5 low. The caps' geometry comes from hardware/cad/headband/headband.py (build_pad_cap), exported to step/ here.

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
import itertools
import json
import math
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
HB = os.path.normpath(os.path.join(HERE, '..', '..', 'cad', 'headband'))
STEP_DIR = os.path.join(HERE, 'step')
PY = os.path.expanduser('~/.local/share/crown-cad/bin/python')
FIXTURE_CHECK = os.path.expanduser('~/.claude/skills/opencamlib-cam/carvera-z1/tools/fixture_check.py')
CORNER = (22.0, 22.0)       # where the blank's front-left corner goes on the bed: 7 clear of both L-bracket arms
BRACKET_CORNER = (15.0, 15.0)   # Anchor 1, the bracket's inside corner: the house default, and NOT usable here
BOARD = 0.2                 # X-Fasten tape under the blank, for fixture_check
BRACKET_MAX = 22.0          # the bracket's height over the bed under which the collet nut clears it from CORNER
BRACKET_ARM = 100.0         # each bracket arm runs from bed 0 to this (z1_bed_map.json, l_anchor_x / l_anchor_y)
SPACER = CORNER[0] - BRACKET_CORNER[0]  # 7: a spacer bar this wide between each bracket arm and the blank sets the
                            # corner at CORNER every time and backs the edge clamps (review_124x86 finding 2)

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
OVERLAP = 0.7               # the bottom's free cut runs this far past the top ring's floor: 0.7, was 0.5, so a side 2
                            # zero 0.5 high with the blank 0.1 thick still frees the caps (review_124x86 finding 4)
FREE_STEP = 0.4             # the ring's and free cut's levels, the most a turn: 0.4, was 1.0 (Kai, 2026-12-12, late: "I want to run it a little
#                             bit quieter ... Can you give a less aggressive depth of cut")
FREE_SHY = 0.8              # the free cut's last level but one stops this far short of the side 1 ring's floor:
                            # a side 2 zero 0.5 low plus a blank 0.1 thin (the most the header lets through) is 0.6
THICK_TOL = 0.1             # the side 2 header's rebuild threshold on the thickness measured after side 1
POCKET_PAST = 0.4           # the bottom's 4.3 pocket reaches this far past the last 4.3 cap's free ring
GAP_CENTRE = 23.5           # the last 4.3 cap to the centre cap: the pocket stays off the centre cap's ring

# --- a blank with room to spare: the caps in a hex in its front-left corner (Kai, 2026-12-12: "put them all on a square
# piece", 124.5 x 86 x 21.5). README.md, "On a wide blank", says why each of these is what it is. ------------------------
FREE_MIN = 20.0             # a set blank this much wider than the column needs, or too short for it, gets the corner hex
HEX_ROW = PITCH * math.sqrt(3) / 2      # 17.32: hex rows, every cap PITCH from each neighbour
R_FREE = CAP_D / 2 + 2 * R20            # 11.175: the free ring's outer edge from a cap centre
R_POCKET = R_FREE + 0.5                 # 11.675: each cap's side 2 pocket, the cutter edge
CORNER_EDGE = 6.0           # every ring and pocket of the corner hex this far inside every face: side 2's pockets go
                            # 16 deep there, and EDGE's 2.0 would leave a 2 mm wall that tall along the front and left
POCKET_R0 = 1.2             # the pocket's first lap and the helix in, under R20 so the middle is cut too
SKIM = 0.6                  # side 2 is skimmed this much round the caps first, one light level: room for the collet nut
SKIM_R = 19.0               # out to this far from every cap centre, the cutter edge
PICK_R = 0.3                # a helix this wide clears each skin island the free rings leave between three caps
CLAMP_OFF = 12.0            # side 2's clamps sit on its raw face at least this far from the skimmed area
CLAMP_TOP = 9.0             # every clamp's top under Z+9
CLAMP_LOW = 2.0             # side 1, beside the blank within reach of its facing: under Z-2.0, the faced top less 1.5:
                            # a zero 0.5 low still leaves 1.0 (was 1.0, review_124x86 finding 1)
LOW_GAP = 1.5               # anything beside the blank stands this far under the lowest cut
                            # that passes over it: a zero 0.5 low, and 1.0 more
CLAMP_STRIP = 8.0           # a clamp strip narrower than this is not offered
CLAMP_OUT = 20.0            # side 1's zones reach this far out from the blank
TOUCH_IN = 5.5              # side 2's touch-off spot this far behind the skimmed area, on raw wood it never cuts
FIX_MARGIN = 2.0            # fixture_check.py's margin round a clamp

# --- the cuts ----------------------------------------------------------------------------------------------------
FACE_TOP = 0.5              # the first side faced this much (skill 2026-12-09: both faces, 0.5 at least)
FACE_BOT_MIN = 0.5          # the second side at least this much over the thickest cap
FACE_X = R20 + 0.5          # the facing's tool centre this far past the left and right faces (cutter edge 3.7 out)
FACE_Y = 4.0                # and this far past the front and back
FACE_STEP_LIGHT, FACE_STEP_DEEP = 0.75 * 3.175, 1.2     # stepover: a light facing, or levels of up to LEVEL_MAX
LEVEL_MAX = 1.0             # deep facing levels (oak): 1.0 at most, was 5.0 (quieter, Kai 2026-12-12)
LIGHT_MAX = 0.6             # a facing this deep or less in one level at the light stepover: 0.6, was 2.4 (quieter)
BORE_PITCH, BORE_F, BORE_S = 0.2, 300, 12000            # T20 on a helix (skill 2026-12-09); 0.2 a turn, was 0.3 (quieter)
BORE_PAST = 0.7             # a bore runs this far past the cap's underside into the waste the bottom faces off: 0.7,
                            # was 0.5, with OVERLAP, so a side 2 zero 0.5 high with the blank 0.1 thick still opens the
                            # hole (review_124x86 finding 4)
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
    if job == 'set' and (W < Wmin - 1e-6 or L < Lmin - 1e-6 or W - Wmin >= FREE_MIN - 1e-6):
        return corner_layout(W, L, ts)
    if W < Wmin - 1e-6 or L < Lmin - 1e-6:
        raise SystemExit('the blank %.2f x %.2f is too small: it needs %.2f x %.2f' % (W, L, Wmin, Lmin))
    dy = (L - Lmin) / 2
    caps = [dict(n=k + 1, x=W / 2, y=round(yy + dy, 4), t=t, name='centre cap 5.3' if t == CAP_T_CENTRE else 'cap 4.3')
            for k, (yy, t) in enumerate(zip(ys, ts))]
    return caps, Wmin, Lmin, None


def side2_area(W, L, pts):
    """Side 2 on a wide blank, in its own X Y (turned like a page, X to W - X): the skimmed area round the caps, from past
    the front and right faces to x0 and y1 (the cutter edge; past the left or back face when the caps reach that far),
    the clamp strips on the raw face it leaves, and the touch-off spot on raw wood it never cuts."""
    x0 = min(W - p[0] for p in pts) - SKIM_R
    y1 = max(p[1] for p in pts) + SKIM_R
    wall_x, wall_y = x0 > 2 * R20, y1 < L - 2 * R20
    zones = []
    if wall_x and x0 - CLAMP_OFF >= CLAMP_STRIP - 1e-6:
        zones.append(dict(side='2_BOTTOM', id='A', name='the left strip, on the raw face',
                          rect=[0.0, round(x0 - CLAMP_OFF, 2), 0.0, L], top=CLAMP_TOP))
    if wall_y and L - y1 - CLAMP_OFF >= CLAMP_STRIP - 1e-6:
        zones.append(dict(side='2_BOTTOM', id='B', name='the back strip, on the raw face',
                          rect=[0.0, W, round(y1 + CLAMP_OFF, 2), L], top=CLAMP_TOP))
    xa = max(x0, 0.0) if wall_x else 0.0
    if wall_y and y1 + TOUCH_IN <= L - 3.0:
        touch = [round((xa + W) / 2, 1), round(y1 + TOUCH_IN, 1)]
    elif wall_x and x0 - TOUCH_IN >= 3.0:
        touch = [round(x0 - TOUCH_IN, 1), round(min(y1, L) / 2, 1)]
    else:
        touch = None
    for z in zones:
        if touch:
            a, b, c, d = z['rect']
            assert not (a - 4 <= touch[0] <= b + 4 and c - 4 <= touch[1] <= d + 4), 'the touch-off spot is in a clamp zone'
    return dict(x0=round(x0, 3), y1=round(y1, 3), wall_x=wall_x, wall_y=wall_y,
                x_lo=round(x0 + R20, 4) if wall_x else -FACE_X, y_hi=round(y1 - R20, 4) if wall_y else L + FACE_Y,
                area=(W - xa) * (min(y1, L) if wall_y else L), zones=zones, touch=touch)


def islands(pts):
    """The middle of every three caps whose free rings meet pairwise: the free rings leave a small island of skin there
    (the hex's 11.547 against 11.175), so a pick clears it before the free cut. A layout whose pockets or side 1 rings
    would not cover it (a pillar) is refused."""
    out = []
    for tri in itertools.combinations(range(len(pts)), 3):
        P3 = [pts[i] for i in tri]
        if any(math.dist(p, q) >= 2 * R_FREE - 1e-9 for p, q in itertools.combinations(P3, 2)):
            continue
        (ax, ay), (bx, by), (cx, cy) = P3
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
        uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
        rc = math.dist((ux, uy), P3[0])
        if rc <= R_FREE:
            continue
        if rc > min(R_POCKET, SLOT_OUT) - 0.05:
            return None                                   # a pillar the pockets leave standing: not this layout
        if rc - PICK_R - R20 < CAP_D / 2 + 0.5:
            return None
        reach = 0.0                                       # the island's farthest point from the pick, sampled
        for i in range(-60, 61):
            for j in range(-60, 61):
                qx, qy = ux + i * 0.05, uy + j * 0.05
                if all(math.dist((qx, qy), p) > R_FREE for p in P3) and math.dist((qx, qy), (ux, uy)) < 3.0:
                    reach = max(reach, math.dist((qx, qy), (ux, uy)))
        if reach > PICK_R + R20 - 0.2:
            return None
        out.append(dict(x=round(ux, 4), y=round(uy, 4), caps=list(tri), island_reach=round(reach, 3)))
    return out


def corner_layout(W, L, ts):
    """The caps in a hex in the blank's front-left corner, side 1 up: every cap PITCH from each neighbour, rows along X or
    along Y, each row from where the last one ended, the centre cap last. Of the layouts that fit, the one that leaves
    side 2 the most clamp strips, then the smallest area to skim, then the nearest the front-left corner."""
    n, e = len(ts), CORNER_EDGE + max(SLOT_OUT, R_POCKET)
    best = None
    for k in range(1, n + 1):
        lo, hi = n // k, -(-n // k)
        for counts in sorted(set(itertools.product(sorted({lo, hi}), repeat=k))):
            if sum(counts) != n:
                continue
            for parity in (0, 1):
                offs = [PITCH / 2 if i % 2 == parity else 0.0 for i in range(k)]
                rows = [[(offs[i] + PITCH * j, HEX_ROW * i) for j in range(c)] for i, c in enumerate(counts)]
                m = min(p[0] for r in rows for p in r)
                for along in ('X', 'Y'):
                    pts = []
                    for i, r in enumerate(rows):
                        r = [(a - m, b) for a, b in r]
                        pts += r if i % 2 == 0 else r[::-1]
                    if along == 'Y':
                        pts = [(b, a) for a, b in pts]
                    pts = [(round(e + a, 4), round(e + b, 4)) for a, b in pts]
                    if max(p[0] for p in pts) > W - e + 1e-6 or max(p[1] for p in pts) > L - e + 1e-6:
                        continue
                    picks = islands(pts)
                    if picks is None:
                        continue
                    s2 = side2_area(W, L, pts)
                    score = (-len(s2['zones']), round(s2['area'], 1), round(sum(p[1] for p in pts), 1),
                             round(sum(p[0] for p in pts), 1))
                    if best is None or score < best[0]:
                        best = (score, pts, counts, along, picks, s2)
    if best is None:
        raise SystemExit('the blank %.2f x %.2f is too small for the seven caps in a hex, and too short for the column' % (W, L))
    _, pts, counts, along, picks, s2 = best
    caps = [dict(n=k + 1, x=p[0], y=p[1], t=t, name='centre cap 5.3' if t == CAP_T_CENTRE else 'cap 4.3', order=k)
            for k, (p, t) in enumerate(zip(pts, ts))]
    lay = dict(kind='corner hex', rows=list(counts), rows_along=along, picks=picks, skim=s2, zones_top=side1_zones(W, L),
               touch_top=[caps[0]['x'], caps[0]['y']],
               note='caps, picks, zones_top and touch_top in side 1 X Y; skim with its zones and touch in side 2 X Y')
    Wmin = max(p[0] for p in pts) + e
    Lmin = max(p[1] for p in pts) + e
    return caps, Wmin, Lmin, lay


def side1_zones(W, L):
    """Side 1 is faced all over, past every edge, so its clamps stand beside the blank on the bed: low edge clamps
    against its right and back faces, under Z-1.0, and anything taller further out, under Z+9, clear of the facing's
    cutter (FACE_X / FACE_Y + R20 past the faces) by fixture_check's margin and 1 more."""
    nx = math.ceil(FACE_X + R20 + FIX_MARGIN + 1.0)
    ny = math.ceil(FACE_Y + R20 + FIX_MARGIN + 1.0)
    return [dict(side='1_TOP', id='C', name='right of the blank, against its right face', rect=[W, W + nx, 0.0, L], top=-CLAMP_LOW),
            dict(side='1_TOP', id='D', name='right of the blank, further out', rect=[W + nx, W + CLAMP_OUT, 0.0, L], top=CLAMP_TOP),
            dict(side='1_TOP', id='E', name='behind the blank, against its back face', rect=[0.0, W, L, L + ny], top=-CLAMP_LOW),
            dict(side='1_TOP', id='F', name='behind the blank, further out', rect=[0.0, W + CLAMP_OUT, L + ny, L + CLAMP_OUT], top=CLAMP_TOP)]


def spacers(W, L, T, T1, low1, low2):
    """The two spacer bars, SPACER wide, between the bracket arms and the blank's front and left faces: they put its
    front-left corner at CORNER on both sides and back the edge clamps (review_124x86 finding 2). low1, low2: the
    lowest each side's cuts come over the bed past those faces; the bars stand LOW_GAP under both, to 0.5 down. The same
    bars on both sides, so the same rects in each side's work X Y; tops in each side's work Z, the tape left out (the
    safe way, as every 'over the bed' figure here)."""
    h = math.floor((min(low1, low2) - LOW_GAP) * 2 + 1e-9) / 2
    rects = [[-SPACER, round(min(W, BRACKET_ARM - CORNER[0]), 3), -SPACER, 0.0],
             [-SPACER, 0.0, 0.0, round(min(L, BRACKET_ARM - CORNER[1]), 3)]]
    names = ('spacer bar along the front arm', 'spacer bar along the left arm')
    zones = [dict(side=side, id='S', name=nm, rect=r, top=round(h - th, 3))
             for side, th in (('1_TOP', T), ('2_BOTTOM', T1)) for nm, r in zip(names, rects)]
    return dict(height=h, rects=rects, zones=zones, low=[round(low1, 3), round(low2, 3)])


def bracket_text(sp, backs=''):
    """The headers' L-bracket line, the spacer bars in it."""
    return ('NOT IN THE L-BRACKET CORNER: a %g mm SPACER BAR along each bracket arm, lower than %.1f over the bed, the '
            'blank pushed against both, puts its front-left corner at bed X%g Y%g as checked%s. With the bars in, the '
            'bracket lower than %g over the bed. Without them the bracket lower than %.1f, or off after zeroing' % (
                SPACER, sp['height'], CORNER[0], CORNER[1], backs, BRACKET_MAX, sp['height']))


def rim_levels():
    """(depth below the face, radius of the cap's rim) at each waterline lap of the 0.6 round."""
    out = []
    for k in range(1, RIM_LEVELS + 1):
        a = math.radians(90.0 * k / RIM_LEVELS)
        out.append((CAP_FILLET * (1 - math.cos(a)), CAP_D / 2 - CAP_FILLET + CAP_FILLET * math.sin(a)))
    return out


class Prog:
    """A program for one side, in that side's machine coordinates, with its position tracked."""

    def __init__(self, W, nd=3):
        self.L, self.W = [], W
        self.n = '%%.%df' % nd           # 3 decimals, 4 for the corner hex: its centres and radii end in a 5 there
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
            self.L.append(('G0 X' + self.n + ' Y' + self.n) % (x, y))
            self.x, self.y = x, y
            self.L.append(('G1 Z' + self.n + '%s') % (Z_TC, self._f(F_DOWN_AIR)))
            self.z = Z_TC
            if safe < Z_TC:
                self.L.append(('G1 Z' + self.n) % safe)
                self.z = safe
            return
        if self.z < safe - 1e-9:
            self.L.append(('G0 Z' + self.n) % safe)
            self.z = safe
        if abs(x - self.x) > 1e-9 or abs(y - self.y) > 1e-9:
            self.L.append(('G0 X' + self.n + ' Y' + self.n) % (x, y))
            self.x, self.y = x, y
        if self.z > safe + 1e-9:
            self.L.append(('G1 Z' + self.n + '%s') % (safe, self._f(F_DOWN_AIR)))
            self.z = safe

    def down(self, z, f):
        assert z <= self.z + 1e-9
        if z < self.z - 1e-9:
            self.L.append(('G1 Z' + self.n + '%s') % (z, self._f(f)))
            self.z = z

    def lift(self, z):
        if z > self.z + 1e-9:
            self.L.append(('G0 Z' + self.n) % z)
            self.z = z

    def line(self, x=None, y=None, z=None, f=None):
        w = ''
        if x is not None and abs(x - self.x) > 1e-9:
            w += ' X' + self.n % x
            self.x = x
        if y is not None and abs(y - self.y) > 1e-9:
            w += ' Y' + self.n % y
            self.y = y
        if z is not None and abs(z - self.z) > 1e-9:
            w += ' Z' + self.n % z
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
            zw = ' Z' + self.n % ze if abs(ze - self.z) > 1e-9 else ''
            self.L.append(('%s X' + self.n + ' Y' + self.n + '%s I' + self.n + ' J' + self.n + '%s') % (g, xe, yc, zw, i, 0.0, self._f(f)))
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
    """The cutting order: along the column, or the corner hex's own order (row by row, each from where the last ended)."""
    return sorted(caps, key=lambda c: c.get('order', c['y']))


def top_program(job, W, L, T, caps, geo, nd=3, face_w=None):
    """Side 1, the caps' show face up: face, bores, countersinks, then each cap's ring with its rim round."""
    P = Prog(W, nd)
    zf = -FACE_TOP
    T1 = T - FACE_TOP
    tmax = max(c['t'] for c in caps)
    P.tool(20, S_T20, 'compression 3.175: the facing and the bores')
    if face_w is None:
        face_levels(P, W, L, FACE_TOP, 'Face the top %.2f all over, passes along Y past every edge' % FACE_TOP)
    else:                                   # a region job: from past the left face to face_w + FACE_X, tool centre
        face_levels(P, face_w, L, FACE_TOP, 'Face the top %.2f from past the left face to X%.2f, the cutter edge, '
                    'down to the other job facing, passes along Y past the front and back' % (FACE_TOP, face_w + FACE_X + R20))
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


def free_cut(P, W, T1, caps, levels, safe):
    """The free cut, last: every cap ring from its underside up, level by level over every cap. Each level ramps down
    from the last level's floor at FREE_STEP a turn at most, evenly, then one flat lap (review_124x86 finding 3)."""
    r_f = CAP_D / 2 + R20
    order = nearest(caps)
    for k, d in enumerate(levels):
        last = k == len(levels) - 1
        prev = levels[k - 1] if k else 0.0
        nt = max(1, int(math.ceil((d - prev) / FREE_STEP - 1e-9)))
        P.c('free level %d of %d, %.2f up from each cap underside, %d turns of %.2f then a flat lap%s' % (
            k + 1, len(levels), d, nt, (d - prev) / nt, ', the caps come free' if last else ''))
        for c in order:
            xb = W - c['x']
            zc = -(T1 - c['t'])
            z_from = zc - prev
            P.go(xb + r_f, c['y'], safe)
            if P.z > z_from + 0.3:
                P.down(z_from + 0.3, F_DOWN_AIR)
            P.down(z_from, F_DOWN)
            for i in range(nt):
                P.lap(xb, c['y'], r_f, round(z_from - (d - prev) * (i + 1) / nt, 4), F_SLOT, cw=True)
            P.lap(xb, c['y'], r_f, zc - d, F_SLOT, cw=True)
            P.lift(safe)
        order = order[::-1]


def free_levels():
    """The last level frees: the one before it stays FREE_SHY short of the side 1 ring's floor, so a side 2 zero 0.5 low
    with the blank THICK_TOL thin still leaves 0.2 of wood there and the caps come free on the last level only."""
    return [round((SKIN - FREE_SHY) / 2, 3), round(SKIN - FREE_SHY, 3), round(SKIN + OVERLAP, 3)]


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
    levels = free_levels()
    P.c('THE FREE CUT, LAST: every cap ring from its underside up through the %.1f skin and %.1f past, to %s mm, '
        'level by level over all the caps, %.1f a turn at most. The caps come free on the last level and stay on the '
        'tape' % (SKIN, OVERLAP, '/'.join('%g' % v for v in levels), FREE_STEP))
    P.spindle(S_T20)
    safe = -f1 + SAFE
    free_cut(P, W, T1, caps, levels, safe)
    P.lift(SAFE)
    footer(P)
    return P, dict(face=round(f1, 3), face_levels=lv, face_step=step, pocket=pocket, free_levels=levels,
                   safe=round(safe, 3))


def face_region(P, x_air, x_wall, y_lo, y_hi, z_from, z_to, title, safe):
    """Passes along Y from y_lo (past the front face) to y_hi, the first at x_air (past the right face), stepping across
    to x_wall: raw wood stands to the left of x_wall and behind y_hi unless they lie past a face. Every level starts in
    air at x_air, y_lo, so none starts as a slot: one light level, or levels of up to LEVEL_MAX at the deep stepover."""
    total = z_from - z_to
    if total <= LIGHT_MAX + 1e-9:
        lv, step, s = [z_to], FACE_STEP_LIGHT, S_T20
    else:
        n = int(math.ceil(total / LEVEL_MAX - 1e-9))
        lv = [round(z_from - total * (k + 1) / n, 4) for k in range(n)]
        step, s = FACE_STEP_DEEP, S_DEEP
    nx = max(1, int(math.ceil((x_air - x_wall) / step - 1e-9)))
    xs = [round(x_air - (x_air - x_wall) * k / nx, 4) for k in range(nx + 1)]
    P.spindle(s)
    P.c('%s: %d level%s, %s, stepover %.2f, passes along Y from X%.2f to X%.2f, Y%.2f to Y%.2f, tool centre' % (
        title, len(lv), '' if len(lv) == 1 else 's', ', '.join('Z%.2f' % z for z in lv), xs[0] - xs[1], x_air, x_wall,
        y_lo, y_hi))
    for z in lv:
        P.go(xs[0], y_lo, safe)
        P.down(z + 0.3, F_DOWN_AIR)
        P.down(z, F_DOWN)
        at_lo = True
        for i, x in enumerate(xs):
            if i:
                P.line(x=x, f=F_FACE)
            P.line(y=y_hi if at_lo else y_lo, f=F_FACE)
            at_lo = not at_lo
        P.lift(safe)
    return lv, step, s


def pocket(P, xc, yc, z_top, z_floor, safe, title):
    """One cap's pocket from z_top down to z_floor, R_POCKET across to the cutter edge, level by level (LEVEL_MAX at
    most): a helix in at POCKET_R0, FREE_STEP a turn at F_SLOT, one flat lap, then climb laps stepping out at most
    FACE_STEP_DEEP; back across the cleared floor to the helix for the next level."""
    rmax = R_POCKET - R20
    nr = max(1, int(math.ceil((rmax - POCKET_R0) / FACE_STEP_DEEP - 1e-9)))
    radii = [round(POCKET_R0 + (rmax - POCKET_R0) * k / nr, 4) for k in range(nr + 1)]
    total = z_top - z_floor
    nl = max(1, int(math.ceil(total / LEVEL_MAX - 1e-9)))
    lv = [round(z_top - total * (k + 1) / nl, 4) for k in range(nl)]
    P.c('%s: %d levels of %.2f to Z%.2f, each a helix in on r%.1f at %.1f a turn, then laps stepping out %.2f to r%.2f, '
        'the pocket %.2f across' % (title, nl, total / nl, z_floor, POCKET_R0, FREE_STEP, radii[1] - radii[0], rmax,
                                    2 * R_POCKET))
    P.spindle(S_DEEP)
    P.go(xc + POCKET_R0, yc, safe)
    P.down(z_top + 0.3, F_DOWN_AIR)
    P.down(z_top, F_DOWN)
    for zl in lv:
        P.line(x=xc + POCKET_R0, f=F_FACE)
        z = P.z
        while z > zl + 1e-9:
            z = max(zl, z - FREE_STEP)
            P.lap(xc, yc, POCKET_R0, z, F_SLOT, cw=False)
        P.lap(xc, yc, POCKET_R0, zl, F_SLOT, cw=False)
        for r in radii[1:]:
            P.line(x=xc + r, f=F_FACE)
            P.lap(xc, yc, r, zl, F_FACE, cw=False)
    P.lift(safe)
    return lv


def bottom_program_corner(job, W, L, T1, caps, lay, mode='pockets'):
    """Side 2 on a wide blank, turned like a page (X to W - X): the caps now in its front-right corner. Only the wood
    round them is cut: a SKIM round them for the collet nut, each cap pocketed down to its underside one at a time, a
    pick at each skin island between three caps, then the free cut, level by level over every cap, last.
    mode 'face' faces the whole area round the caps to the centre cap's underside instead, for its time only."""
    P = Prog(W, 4)
    tmax = max(c['t'] for c in caps)
    f1 = T1 - tmax
    if f1 < SKIM + FACE_BOT_MIN - 1e-9:
        raise SystemExit('the blank is too thin: %.2f after the top facing leaves %.2f under the centre cap, under %.2f'
                         % (T1, f1, SKIM + FACE_BOT_MIN))
    sk = lay['skim']
    safe = SAFE
    P.tool(20, S_T20, 'compression 3.175: the skim round the caps, each cap pocket, the picks, the free cut')
    if mode == 'face':
        face_region(P, W + FACE_X, sk['x_lo'], -FACE_Y, sk['y_hi'], 0.0, -f1, 'Face round the caps to the centre cap '
                    'underside', safe)
        z_top = -f1
    else:
        face_region(P, W + FACE_X, sk['x_lo'], -FACE_Y, sk['y_hi'], 0.0, -SKIM, 'Skim %.1f round the caps, from past the '
                    'front and right faces to Y%.2f and X%.2f, the cutter edge: room for the collet nut over the free cut'
                    % (SKIM, sk['y1'], sk['x0']), safe)
        z_top = -SKIM
    pockets = []
    for c in nearest(caps):
        zc = -(T1 - c['t'])
        if zc < z_top - 1e-9:
            P.L.append('')
            lv = pocket(P, W - c['x'], c['y'], z_top, zc, safe, 'cap %d, %s: its pocket down to its underside' % (c['n'], c['name']))
            pockets.append(dict(cap=c['n'], floor=round(zc, 3), levels=len(lv)))
    picks = []
    if lay['picks']:
        P.L.append('')
        P.c('The picks: %d skin islands between three caps, each cleared by a helix r%.1f, %.1f a turn, before the free '
            'cut, so nothing but the caps comes loose' % (len(lay['picks']), PICK_R, BORE_PITCH))
        P.spindle(BORE_S)
    for k, isl in enumerate(lay['picks']):
        xb, yb = W - isl['x'], isl['y']
        z0 = max(-(T1 - caps[i]['t']) for i in isl['caps'])
        z1 = min(-(T1 - caps[i]['t']) - (SKIN + OVERLAP) for i in isl['caps'])
        P.c('pick %d, between caps %s, Z%.2f to Z%.2f' % (k + 1, ' '.join(str(caps[i]['n']) for i in isl['caps']), z0, z1))
        P.go(xb + PICK_R, yb, safe)
        P.down(z0 + 0.2, F_DOWN_AIR)
        z = z0 + 0.2
        first = True
        while z > z1 + 1e-9:
            z = max(z1, z - BORE_PITCH)
            P.lap(xb, yb, PICK_R, z, BORE_F if first else None, cw=False)
            first = False
        P.lap(xb, yb, PICK_R, z1, None, cw=False)
        P.line(x=xb, f=BORE_F)
        P.lift(safe)
        picks.append(dict(x=round(xb, 3), y=round(yb, 3), z_from=round(z0, 3), z_to=round(z1, 3)))
    P.L.append('')
    levels = free_levels()
    P.c('THE FREE CUT, LAST: every cap ring from its underside up through the %.1f skin and %.1f past, to %s mm, '
        'level by level over all the caps, %.1f a turn at most. The caps come free on the last level and stay on the '
        'tape' % (SKIN, OVERLAP, '/'.join('%g' % v for v in levels), FREE_STEP))
    P.spindle(S_T20)
    free_cut(P, W, T1, caps, levels, safe)
    footer(P)
    return P, dict(face=round(f1, 3), skim=SKIM if mode != 'face' else None, pockets=pockets, picks=picks,
                   free_levels=levels, safe=safe, mode=mode, face_levels=[], face_step=None, pocket=None)


def minutes_of(lines):
    """nc_time.py's minutes for a program held in memory."""
    sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', 'block1')))
    import nc_time
    return round(sum(t for _, _, _, t, _ in nc_time.classify(lines)), 2)


def times(path):
    sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', 'block1')))
    import nc_time
    import io
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        tot = nc_time.report(path)
    return round(sum(v[1] for v in tot.values()), 2), round(tot['cut'][1], 2)


def fixture(d, job, W, L, T, T1, corner=CORNER, board=BOARD, bracket=None, svg=True, zones=None, dz=0.0):
    """Run the skill's carvera-z1/tools/fixture_check.py on both sides: the bed, the L-bracket, the tool setter, the
    collet nut and the travel, with the blank's front-left corner at bed `corner` (side 2 lies in the same spot after
    the page turn). zones: clamp zones (the corner hex), each passed as a --clamp box from the bed up to its top, in
    its side's work X Y. dz: each side's Z0 set this much off (-0.5: touched off 0.5 under the face), so the bed and
    every clamp top sit -dz higher in work Z (review_124x86 findings 1 and 4). Returns one dict per side; issues make
    the build fail."""
    out = []
    for side, th in (('1_TOP', T), ('2_BOTTOM', T1)):
        prog = os.path.join(d, 'pad_caps_%s_%s.cnc' % (job, side))
        cmd = [PY, '-I', FIXTURE_CHECK, prog, '--stock-corner', '%g,%g' % corner, '--stock-thickness', '%g' % (th + dz),
               '--board', '%g' % board, '--stock-size', '%g,%g' % (W, L), '--json']
        if bracket is not None:
            cmd += ['--bracket-height', '%g' % bracket]
        zs = [z for z in (zones or []) if z['side'] == side]
        for z in zs:
            x0, x1, y0, y1 = z['rect']
            cmd += ['--clamp=%g,%g,%g,%g,%g' % (x0, y0, x1, y1, z['top'] - dz)]     # '=': a box can start at X-7
        if svg:
            cmd += ['--svg', os.path.join(d, '%s_%s_bed.svg' % (job, side))]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 2 or not r.stdout.strip():
            raise SystemExit('fixture_check.py failed on %s: %s' % (prog, r.stderr.strip()[-400:]))
        j = json.loads(r.stdout)
        out.append(dict(side=side, corner=list(corner), thickness=th, board=board, zero_off_z=dz,
                        **({'clamp_zones': [z['id'] for z in zs]} if zs else {}),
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


def max_pocket_step():
    rmax = R_POCKET - R20
    return (rmax - POCKET_R0) / max(1, int(math.ceil((rmax - POCKET_R0) / FACE_STEP_DEEP - 1e-9)))


def zone_text(z, T=None):
    x0, x1, y0, y1 = z['rect']
    bed = ', %.1f over the bed' % (T + z['top']) if T is not None and z['top'] < 0 else ''
    return '%s X%g to %g Y%g to %g, %s, its top under Z%+g%s' % (z['id'], x0, x1, y0, y1, z['name'], z['top'], bed)


def corner_headers(what, W, L, T, T1, caps, lay, top_info, bot_info, parts, deepest_top, free_deep, sp):
    """The two headers for the corner hex on a wide blank (README.md, "On a wide blank")."""
    sk = lay['skim']
    n = len(caps)
    what = 'PAD CAPS x7, six 4.3 and the 5.3 centre cap, cap %d' % [c['n'] for c in caps if c['t'] == CAP_T_CENTRE][0]
    rows = ' and '.join(str(r) for r in lay['rows'])
    tt, tb = lay['touch_top'], sk['touch']
    nut = 20.0 - free_deep + SKIM                   # the collet nut's bottom over the skimmed face, at the free cut
    pk = bot_info['pockets']
    floors = sorted(set((p['floor'], p['levels']) for p in pk))
    top_hdr = [
        'HEADBAND %s - SIDE 1 OF 2, TOP: the caps show face up, the countersunk side, on the %g x %g x %g blank, %g ACROSS X, '
        '%g FRONT TO BACK ALONG Y, the caps in a hex of %s rows along %s in its FRONT-LEFT CORNER, XY0 front-left corner '
        'of the blank, Z0 on its raw top, touch off at X%.1f Y%.1f, tools T20, T3, T20 again, 3 tool loads. THE BLANK MUST '
        'BE %g WIDE ACROSS X to 0.1: the turn for side 2 mirrors X about it. Any other size: rebuild with pad_caps.py %s, '
        'W L T as measured' % (what, W, L, T, W, L, rows, lay['rows_along'], tt[0], tt[1], W, '--job set --stock W L T'),
        'TIME: about %.1f min by nc_time.py, plus about 1 min for each of the 3 tool loads, the Carvera figure runs longer, take that as the real one' % 0.0,
        'PARTS, cap centres: %s, the hole 3.4, the countersink 6.4 at the face, 90 deg' % parts,
        'HOLDING: TAPE PLUS CLAMPS. X-Fasten tape under the whole blank on a flat sacrificial board. This side is faced %.2f '
        'all over, the cutter 3.7 past the left and right faces and 5.6 past the front and back, and becomes the face the '
        'blank rests on: NOTHING ON THE TOP, clamps BESIDE the blank only, in these zones, X Y as this side lies: %s. '
        'Nothing in front of the blank or left of it within 6 mm higher than %.1f over the bed. %s. No tabs' % (
            FACE_TOP, ' / '.join(zone_text(z, T) for z in lay['zones_top']), T - CLAMP_LOW,
            bracket_text(sp, ', and the bars back clamps C and E')),
        'ORDER: face %.2f all over, T20 bores the %d holes through the cap into the waste under it, T3 the countersinks, '
        'T20 each cap ring with its 0.6 rim round, %s deep, %.1f skin left under it. The rest of the blank is only faced' % (
            FACE_TOP, n, ' and '.join(sorted(set('%.2f' % r['deep'] for r in top_info['rings']))), SKIN),
        'MEASURE FIRST: width %g to 0.1 across X, length %g to 1 along Y, thickness %g to 0.2, else rebuild. '
        'AFTER THIS SIDE: measure the thickness again, it should be %.2f, and if it is off by more than %g rebuild side 2 '
        'with pad_caps.py --job set --stock %g %g %g --faced THICKNESS' % (W, L, T, T1, THICK_TOL, W, L, T),
        'REACH: the deepest cut is %.2f below Z0, the bores' % deepest_top,
    ]
    bot_hdr = [
        'HEADBAND %s - SIDE 2 OF 2, BOTTOM: TURNED OVER LIKE A PAGE, left and right swapped, the front stays at the front, '
        'the raw underside up, the caps now in its FRONT-RIGHT CORNER, XY0 its front-left corner as it now lies, Z0 on the '
        'raw face now up, touch off at X%.1f Y%.1f, on raw wood this side never cuts: re-zero there if you must. Tool T20 '
        'only, 1 tool load. BUILT FOR %.2f THICK after side 1, and %g WIDE ACROSS X to 0.1: the turn mirrors X about it, '
        'each 0.1 off leaves a 0.1 step round the caps lower edge' % (what, tb[0], tb[1], T1, W),
        'TIME: about %.1f min by nc_time.py, plus about 1 min for the tool load' % 0.0,
        'PARTS, cap centres as the blank now lies: %s' % ', '.join('%d X%.1f Y%.2f' % (c['n'], W - c['x'], c['y']) for c in caps),
        'HOLDING: TAPE PLUS CLAMPS. Peel off any tape left on the face now up. Fresh X-Fasten tape under the whole blank, '
        'pressed down hard, the faced side 1 down: the caps faces sit on it and stay on it when they come free. Only the '
        'corner round the caps is cut, so the clamps go ON THE RAW FACE, X Y as this side lies: %s. Each at least %g from the '
        'skimmed area, nothing else on the blank. The skim runs past the front face from X%.1f and past the right face at '
        'Z-%.2f: within 6 mm of those, anything lower than %.1f over the bed. %s. No '
        'tabs' % (
            ' / '.join(zone_text(z) for z in sk['zones']) or 'NO STRIP WIDE ENOUGH, tape only', CLAMP_OFF,
            max(sk['x0'], 0.0), SKIM, T1 - SKIM - LOW_GAP, bracket_text(sp, ', the same bars as on side 1')),
        'ORDER: skim %.2f round the caps, from past the front and right faces to X%.2f and Y%.2f, then each cap pocketed %.2f '
        'across to its underside, one at a time, %s, every level under %.1f, then %d picks at the skin islands between three '
        'caps, then THE FREE CUT LAST, each cap ring up through the %.1f skin to %s mm, level by level over every cap, %.1f '
        'past the side 1 ring' % (SKIM, sk['x0'], sk['y1'], 2 * R_POCKET,
                                  ', '.join('the %.1f %s to Z%.2f in %d levels' % (T1 + z, 'cap' if sum(
                                      1 for c in caps if abs(c['t'] - (T1 + z)) < 1e-6) == 1 else 'caps', z, k)
                                            for z, k in floors), LEVEL_MAX,
                                  len(bot_info['picks']), SKIN, ' then '.join('%g' % v for v in bot_info['free_levels']),
                                  OVERLAP),
        'MEASURE FIRST: the thickness, %.2f to %g. Otherwise rebuild this file with pad_caps.py --job set --stock %g %g %g '
        '--faced THICKNESS, the caps come out as much thinner or thicker as the blank is, and a thin cap leaves the M3 x 12 '
        'proud at the skin' % (T1, THICK_TOL, W, L, T),
        'REACH: the deepest cut is %.2f below Z0, the free cut, %.2f above the tape, %.1f past the T20 17 of flute: the '
        'pockets leave the shank room and the skim keeps the collet nut %.1f over the wood' % (
            free_deep, T1 - free_deep, max(0.0, free_deep - 17.0), nut),
    ]
    return top_hdr, bot_hdr


# --- a region of a blank another job has already cut (2026-12-13) ----------------------------------------------------
# Kai, 2026-12-13, running the full-depth oak wing blocks: "Are there any other plates that could be added after the
# fact to the piece of stock that I'm running now? Because only half of it's actually being used." README.md, "On the
# oak blocks' blank", says why each of these is what it is.
WING_OAK = os.path.normpath(os.path.join(HERE, '..', 'wing_oak'))
REGIONS = {
    'oak_blocks': dict(
        what='the free right half of the wing oak blocks blank, 151.3 x 86 x 21.5, after blocks_BOTTOM_outline.cnc, '
             'lying as that job left it, its side 2 (the blocks backs) up',
        job_json=os.path.join(WING_OAK, 'nc', 'blocks', 'blocks.json'),
        sim=os.path.join(WING_OAK, 'nc', 'blocks', 'blocks_sim.npz')),
}
REGION_FACE_EDGE = 5.0      # a cap's ring and pocket at least this far inside the blank's real faces (CORNER_EDGE's 6
                            # where it fits; the 86 of this blank leaves 5.3 front and back for all seven)
REGION_HOLE_EDGE = 6.0      # and at least this far from the holes the other job left (CORNER_EDGE)
REGION_FACE_PAST = 1.0      # side 1's facing reaches this far past the edge of the other job's facing, cutter edge
REGION_STRIP_IN = 0.5       # a clamp strip stays this far inside the wood round a hole


def region_base(name, d):
    """The blank as the other job leaves it, turned into this job's side 1 frame: U, D (top and underside of the wood
    over the tape, 0 where there is none) on a 0.1 grid, saved to d/base.npz. For 'oak_blocks': the blocks job's own
    simulation (oak_check.py), the blocks lifted out (every piece but the frame), turned as it lies for its side 2
    (X -> W - X, z -> T - z)."""
    R = REGIONS[name]
    bj = json.load(open(R['job_json']))
    W, L, Traw = bj['blank']
    f1, f2 = bj['faced']
    T = Traw - f1                                   # the thickness after the blocks' side 1 facing
    s = np.load(R['sim'])
    zt, zb = s['z_top'], s['z_bot']
    from scipy import ndimage
    wood = (zt - zb) > 0.02
    lab, n = ndimage.label(wood)
    sizes = ndimage.sum(wood, lab, range(1, n + 1))
    frame = lab == (int(np.argmax(sizes)) + 1)
    U = np.where(frame, T - zb, 0.0)[::-1, :]
    D = np.where(frame, T - zt, 0.0)[::-1, :]
    path = os.path.join(d, 'base.npz')
    np.savez_compressed(path, U=U, D=D, px=0.1)
    x_faced = bj['bottom_facing']['x0']             # the blocks' side 2 facing, cutter edge, from here to the right
    return dict(name=name, what=R['what'], W=W, L=L, T=T, face=f2, x_faced=x_faced, U=U, D=D, px=0.1,
                touch_top=list(bj['touch_bottom']), base=os.path.relpath(path, HERE),
                blocks_faced=[f1, f2], blocks_clamps_side2=[z for z in bj['clamp_zones'] if z['side'] == 'bottom'])


def region_layout(ts_all, R):
    """The caps in a hex in the region, side 1 up: as corner_layout, but each ring and pocket REGION_FACE_EDGE inside the
    blank's real faces and REGION_HOLE_EDGE from the other job's holes, the hex slid over a 0.25 grid. As many caps as
    fit, the 4.3 ones dropped first. Of the layouts that fit, the one with the widest least margin, then corner_layout's
    order. Clamp zones and touch-off spots come from the wood as it is, not from the blank's outline."""
    from scipy import ndimage
    W, L, px = R['W'], R['L'], R['px']
    hole = (R['U'] - R['D']) <= 0.02
    dist = ndimage.distance_transform_edt(~hole) * px
    rp = max(SLOT_OUT, R_POCKET)

    def dh(x, y):
        return dist[min(int(x / px), dist.shape[0] - 1), min(int(y / px), dist.shape[1] - 1)] - px / 2

    for drop in range(len(ts_all)):
        ts = ts_all[:]
        for _ in range(drop):
            ts.remove(CAP_T)
        n, best = len(ts), None
        for k in range(1, n + 1):
            lo, hi = n // k, -(-n // k)
            for counts in sorted(set(itertools.product(sorted({lo, hi}), repeat=k))):
                if sum(counts) != n:
                    continue
                for parity in (0, 1):
                    offs = [PITCH / 2 if i % 2 == parity else 0.0 for i in range(k)]
                    rows = [[(offs[i] + PITCH * j, HEX_ROW * i) for j in range(c)] for i, c in enumerate(counts)]
                    m = min(p[0] for r in rows for p in r)
                    for along in ('X', 'Y'):
                        p0 = []
                        for i, r in enumerate(rows):
                            r = [(a - m, b) for a, b in r]
                            p0 += r if i % 2 == 0 else r[::-1]
                        if along == 'Y':
                            p0 = [(b, a) for a, b in p0]
                        for ox in np.arange(rp + REGION_FACE_EDGE, W, 0.25):
                            for oy in np.arange(rp + REGION_FACE_EDGE, L, 0.25):
                                pts = [(round(float(ox) + a, 4), round(float(oy) + b, 4)) for a, b in p0]
                                face = min(min(x, y, W - x, L - y) for x, y in pts) - rp
                                if face < REGION_FACE_EDGE - 1e-9:
                                    if max(p[0] for p in pts) > W or max(p[1] for p in pts) > L:
                                        break
                                    continue
                                hm = min(dh(x, y) for x, y in pts) - rp
                                if hm < REGION_HOLE_EDGE - 1e-9:
                                    continue
                                face, hm = float(face), float(hm)
                                score = (-round(min(face, hm), 2), round(sum(p[1] for p in pts), 1),
                                         round(sum(p[0] for p in pts), 1))
                                if best is None or score < best[0]:
                                    best = (score, pts, counts, along, round(face, 3), round(hm, 3))
        if best is None:
            continue
        _, pts, counts, along, face, hm = best
        picks = islands(pts)
        if picks is None:
            continue
        caps = [dict(n=k + 1, x=p[0], y=p[1], t=t, name='centre cap 5.3' if t == CAP_T_CENTRE else 'cap 4.3', order=k)
                for k, (p, t) in enumerate(zip(pts, ts))]
        s2 = side2_area(W, L, pts)
        lay = dict(kind='hex on the region', region=R['name'], rows=list(counts), rows_along=along, picks=picks,
                   skim=s2, margin_to_faces=face, margin_to_holes=hm, left_out=len(ts_all) - n,
                   note='caps, picks, zones_top and touch_top in side 1 X Y; skim with its zones and touch in side 2 X Y')
        return caps, lay
    raise SystemExit('no cap fits the region %s' % R['name'])


def region_zones(R, caps, lay, face_w):
    """Clamp zones on wood that stays, and the touch-off spots, for both sides of a region job. Side 1: the blank lies
    as the other job left it, so its clamps go on that job's wood past this side's facing (front and back strips round
    the holes), CLAMP_OFF from the facing's cutter edge. Side 2 (turned like a page): the same strips, CLAMP_OFF from
    the skim. Side 2's touch-off spot: on the front strip between the zones and the skim, full thickness under it."""
    W, L, px, U, D = R['W'], R['L'], R['px'], R['U'], R['D']
    ok = ((U - D) > 0.02) & (D <= 1e-6)             # wood down to the tape
    full = ok & (U >= R['T'] - R['face'] - 1e-6)    # and its top not cut below the other job's facing

    def strip(xa, xb, back):
        """The widest strip from the front (or back) face over X xa..xb, every cell full."""
        i0, i1 = int(math.ceil(xa / px)), int(math.floor(xb / px))
        cols = full[i0:i1, :]
        good = cols.all(axis=0)
        if back:
            good = good[::-1]
        k = int(np.argmin(good)) if not good.all() else len(good)
        w = k * px - REGION_STRIP_IN
        return [round(xa, 2), round(xb, 2)] + ([round(L - w, 2), L] if back else [0.0, round(w, 2)])

    x_cut1 = face_w + FACE_X + R20                  # side 1: the facing's cutter edge
    z1 = []
    for back, zid in ((False, 'G'), (True, 'H')):
        r = strip(x_cut1 + CLAMP_OFF, W, back)
        if r[3] - r[2] >= CLAMP_STRIP - 1e-6:
            z1.append(dict(side='1_TOP', id=zid, name='the %s strip by the old block holes, on the blocks faced backs'
                           % ('back' if back else 'front'), rect=r, top=CLAMP_TOP))
    sk = lay['skim']
    x_cut2 = sk['x0']                                # side 2: the skim's cutter edge, in side 2 X
    z2, touch = [], None
    Uf = U[::-1, :]                                  # side 2 X Y: X -> W - X (only the mask matters)
    full2 = full[::-1, :]
    for back, zid in ((False, 'J'), (True, 'K')):
        xa, xb = 0.0, x_cut2 - CLAMP_OFF
        i0, i1 = 0, int(math.floor(xb / px))
        good = full2[i0:i1, :].all(axis=0)
        if back:
            good = good[::-1]
        k = int(np.argmin(good)) if not good.all() else len(good)
        w = k * px - REGION_STRIP_IN
        r = [0.0, round(xb, 2)] + ([round(L - w, 2), L] if back else [0.0, round(w, 2)])
        if r[3] - r[2] >= CLAMP_STRIP - 1e-6:
            z2.append(dict(side='2_BOTTOM', id=zid, name='the %s strip by the old block holes, on the blocks faced fronts'
                           % ('back' if back else 'front'), rect=r, top=CLAMP_TOP))
    tx = x_cut2 - CLAMP_OFF / 2
    for zz in z2:
        if zz['id'] == 'J':
            touch = [round(tx, 1), round((zz['rect'][2] + zz['rect'][3]) / 2, 1)]
    if touch:
        i, j = int(touch[0] / px), int(touch[1] / px)
        n3 = int(3.0 / px)
        assert full2[i - n3:i + n3, max(0, j - n3):j + n3].all(), 'side 2 touch-off spot not on full wood'
    t1 = R['touch_top']
    i, j = int(t1[0] / px), int(t1[1] / px)
    assert abs(U[i, j] - R['T']) < 1e-6 and D[i, j] <= 1e-6, 'side 1 touch-off spot not on the raw face'
    lay['zones_top'] = z1
    lay['touch_top'] = t1
    sk['zones'] = z2
    sk['touch'] = touch
    return lay


def region_headers(what, W, L, T, T1, caps, lay, top_info, bot_info, parts, deepest_top, free_deep, sp, R, face_w):
    """The two headers for a region job (README.md, "On the oak blocks' blank")."""
    top_hdr, bot_hdr = corner_headers(what, W, L, T, T1, caps, lay, top_info, bot_info, parts, deepest_top, free_deep, sp)
    sk = lay['skim']
    xe = face_w + FACE_X + R20
    nlo = len(caps)
    left = lay['left_out']
    what = 'PAD CAPS x%d, %d 4.3%s, ON THE OAK BLOCKS BLANK AFTER THE BLOCKS' % (
        nlo, sum(1 for c in caps if c['t'] == CAP_T), ' and the 5.3 centre cap, cap %d' % [c['n'] for c in caps if c['t'] == CAP_T_CENTRE][0]
        if any(c['t'] == CAP_T_CENTRE for c in caps) else '')
    tt, tb = lay['touch_top'], sk['touch']
    top_hdr[0] = ('HEADBAND %s - SIDE 1 OF 2, TOP: RUN IT RIGHT AFTER blocks_BOTTOM_outline.cnc, the blank NOT MOVED, still '
                  'taped, the blocks lifted out, the blocks backs up as that job left it. The caps show face up, in a hex '
                  'of %s rows along %s in the FREE LEFT PART, the raw wood that job never cut. XY0 front-left corner of the '
                  'blank as it lies, the same as the blocks side 2. Z0 the SAME as the blocks side 2: on the raw face at '
                  'X%.1f Y%.1f, if nothing was re-zeroed keep it, else touch off there again. Tools T20, T3, T20 again, 3 '
                  'tool loads' % (what, ' and '.join(str(r) for r in lay['rows']), lay['rows_along'], tt[0], tt[1]))
    top_hdr[3] = ('HOLDING: TAPE PLUS CLAMPS. The blank stays on the blocks job tape. TAKE THE CLAMPS OFF ZONE A, the left '
                  'strip, the caps are there now. Clamps ON THE BLANK, on the blocks faced backs by the old block holes, '
                  'X Y as this side lies: %s. This side faces %.2f off from past the left face to X%.2f, the cutter edge, '
                  'down to the blocks own facing, so the whole face is one flat at Z-%.2f for side 2 to rest on. The '
                  'facing runs 5.6 past the front and back faces there and 3.7 past the left face at Z-%.2f: within 6 mm '
                  'of those faces anything lower than %.1f over the bed. %s. No tabs' % (
                      ' / '.join(zone_text(z) for z in lay['zones_top']) or 'NONE', FACE_TOP, xe, FACE_TOP, FACE_TOP,
                      T - FACE_TOP - LOW_GAP, bracket_text(sp)))
    top_hdr[4] = top_hdr[4].replace('face %.2f all over' % FACE_TOP, 'face %.2f from past the left face to X%.2f' % (FACE_TOP, xe))
    top_hdr[5] = ('MEASURE FIRST: nothing, the blank is as the blocks job left it, %g across X, %g along Y, %g thick here. '
                  'AFTER THIS SIDE: measure the thickness at the caps, it should be %.2f, and if it is off by more than %g '
                  'rebuild side 2 with pad_caps.py --region %s --faced THICKNESS' % (W, L, T, T1, THICK_TOL, R['name']))
    if left:
        top_hdr.append('LEFT OUT: %d of the six 4.3 caps does not fit here with its margins, make it with the test job, '
                       'nc/test_T20.5, on any oak offcut 28 x 28 or more' % left)
    bot_hdr[0] = ('HEADBAND %s - SIDE 2 OF 2, BOTTOM: TURNED OVER LIKE A PAGE again, left and right swapped, the front '
                  'stays at the front, so the blocks fronts are up again, faced flat by the blocks side 1. The caps now '
                  'at the RIGHT end. XY0 its front-left corner as it now lies, Z0 on the face now up, touch off at '
                  'X%.1f Y%.1f, on the front strip by the old holes, full thickness under it, never cut: re-zero there if '
                  'you must. Tool T20 only, 1 tool load. BUILT FOR %.2f THICK after side 1, and %g WIDE ACROSS X to 0.1: the '
                  'turn mirrors X about it, each 0.1 off leaves a 0.1 step round the caps lower edge' % (what, tb[0], tb[1], T1, W))
    bot_hdr[3] = ('HOLDING: TAPE PLUS CLAMPS. Peel off the old tape from the face now up, at the touch-off spot above all. '
                  'Fresh X-Fasten tape under the cap end at least, pressed down hard, the faced side 1 down: the caps faces '
                  'sit on it and stay on it when they come free. Clamps ON THE BLANK, on the front and back strips by the '
                  'old block holes, X Y as this side lies: %s. Each at least %g from the skimmed area. The skim runs past '
                  'the front, back and right faces from X%.1f at Z-%.2f: within 6 mm of those, anything lower than %.1f '
                  'over the bed. %s. No tabs' % (
                      ' / '.join(zone_text(z) for z in sk['zones']) or 'NONE', CLAMP_OFF, max(sk['x0'], 0.0), SKIM,
                      T1 - SKIM - LOW_GAP, bracket_text(sp, ', the same bars as on side 1')))
    bot_hdr[5] = bot_hdr[5].replace('pad_caps.py --job set --stock %g %g %g' % (W, L, T), 'pad_caps.py --region %s' % R['name'])
    return top_hdr, bot_hdr


def build(job, W, L, T, faced, geo, out_root, region=None):
    global FACE_TOP
    R = face_w = None
    if region:
        d = os.path.join(out_root, '%s_on_%s' % (job, region))
        os.makedirs(d, exist_ok=True)
        R = region_base(region, d)
        W, L, T = R['W'], R['L'], R['T']
        FACE_TOP = R['face']                # down to the other job's facing, so side 2 rests on one flat
        face_w = R['x_faced'] + REGION_FACE_PAST - FACE_X - R20
        caps, lay = region_layout([CAP_T] * 6 + [CAP_T_CENTRE], R)
        Wmin, Lmin = W, L
    else:
        caps, Wmin, Lmin, lay = layout(job, W, L)
    T1 = faced if faced else T - FACE_TOP
    if R is None:
        tag = '%s_T%g' % (job, T) if lay is None else '%s_%gx%g_T%g' % (job, W, L, T)
        d = os.path.join(out_root, tag)
        os.makedirs(d, exist_ok=True)
    else:
        lay = region_zones(R, caps, lay, face_w)
    top, top_info = top_program(job, W, L, T, caps, geo, 3 if lay is None else 4, face_w=face_w)
    if lay is None:
        bot, bot_info = bottom_program(job, W, L, T1, caps)
    else:
        bot, bot_info = bottom_program_corner(job, W, L, T1, caps, lay)
    n = len(caps)
    what = 'THE TEST CAP, one 4.3 cap' if job == 'test' else 'PAD CAPS x7, six 4.3 and the 5.3 centre cap at the back'
    parts = ', '.join('%d %s X%.1f Y%.2f' % (c['n'], 't%.1f' % c['t'], c['x'], c['y']) for c in caps)
    deepest_top = max(b['deep'] for b in top_info['bores']) + FACE_TOP
    free_deep = (T1 - min(c['t'] for c in caps)) + SKIN + OVERLAP
    h_bot = min(c['t'] for c in caps) - LOW_GAP
    if lay is None:
        sp = spacers(W, L, T, T1, T - FACE_TOP, min(c['t'] for c in caps))
    else:
        sp = spacers(W, L, T, T1, T - FACE_TOP, T1 - SKIM)
    rebuild = '--job %s --stock %g %g %g' % (job, W, L, T)
    top_hdr = [
        'HEADBAND %s - SIDE 1 OF 2, TOP: the caps show face up, the countersunk side, on the %g x %g x %g blank, LONG SIDE '
        'ALONG Y, XY0 front-left corner of the blank, Z0 on its raw top, touch off at X%.1f Y%.1f, tools T20, T3, T20 again, '
        '3 tool loads. THE BLANK MUST BE %g WIDE ACROSS X to 0.1: the turn for side 2 mirrors X about it. Any other size: '
        'rebuild with pad_caps.py %s, W L T as measured' % (what, W, L, T, W / 2, caps[0]['y'],
                                                           W, '--job %s --stock W L T' % job),
        'TIME: about %.1f min by nc_time.py, plus about 1 min for each of the 3 tool loads, the Carvera figure runs longer, take that as the real one' % 0.0,
        'PARTS, cap centres: %s, the hole 3.4, the countersink 6.4 at the face, 90 deg' % parts,
        'HOLDING: the facing runs out past the front and left faces toward the bracket arms. %s. X-Fasten tape under '
        'the whole blank on a flat sacrificial board, clamps BESIDE the blank, never on it. This side is faced all over '
        'and becomes the face the blank rests on. The facing takes the cutter 3.7 past the left and right faces and 5.6 '
        'past the front and back at Z-0.50: anything within 6 mm of the blank must stand lower than %.1f above the bed. '
        'No tabs' % (bracket_text(sp), T - CLAMP_LOW),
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
        'HOLDING: TAPE ONLY ON THIS SIDE, NO CLAMP FITS. %s. Peel off any tape left '
        'on the face now up, at the touch-off spot above all. Fresh X-Fasten tape under the whole blank, pressed down '
        'hard, the faced side 1 down: the caps faces sit on it and stay on it when they come free. Nothing on the blank: '
        'the facing runs past every face at Z-%.2f%s, so anything within 6 mm of the blank must stand lower than %.1f '
        'above the bed, which leaves only low end stops against the front and back faces. No tabs%s' % (
            (bracket_text(sp, ', the same bars as on side 1, the front one also a low end stop'), bot_info['face'],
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
    if R is not None:
        top_hdr, bot_hdr = region_headers(what, W, L, T, T1, caps, lay, top_info, bot_info, parts, deepest_top, free_deep,
                                          sp, R, face_w)
    elif lay is not None:
        top_hdr, bot_hdr = corner_headers(what, W, L, T, T1, caps, lay, top_info, bot_info, parts, deepest_top, free_deep, sp)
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
                tool_loads=dict(top=top.tools, bottom=bot.tools), geometry=geo, spacers=sp, face_top=FACE_TOP,
                **({'region': dict(name=R['name'], what=R['what'], base=R['base'], face_w_tool_centre=round(face_w, 3),
                                   face_cutter_edge=round(face_w + FACE_X + R20, 3), x_faced_by_the_other_job=R['x_faced'],
                                   blocks_faced=R['blocks_faced'], touch_top_is_the_blocks_side2_zero=R['touch_top'])}
                   if R is not None else {}),
                facing_load_worked_out=facing_loads(T1, bot_info) if lay is None else dict(
                    side1=round(FACE_STEP_LIGHT * FACE_TOP * F_FACE / S_T20, 3),
                    side2_skim=round(FACE_STEP_LIGHT * SKIM * F_FACE / S_T20, 3),
                    side2_pocket_laps=round(max_pocket_step() * LEVEL_MAX * F_FACE / S_DEEP, 3)))
    if lay is not None:
        alt, _ = bottom_program_corner(job, W, L, T1, caps, lay, mode='face')
        info['layout'] = lay
        info['minutes']['bottom_if_faced_round_the_caps'] = minutes_of(alt.L)
        info['minutes']['note'] = ('side 2 pockets each cap; facing the whole area round the caps to the centre cap '
                                   'underside instead (same skim area, same free cut) would take bottom_if_faced_round_the_caps')
    json.dump(info, open(os.path.join(d, '%s.json' % job), 'w'), indent=1)
    return d, info


DEFAULTS = [('test', 28.0, 28.0, 8.0), ('set', 28.0, 151.0, 8.0), ('test', 28.0, 28.0, 20.5), ('set', 28.0, 151.0, 20.5),
            ('set', 124.5, 86.0, 21.5)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--job', choices=('set', 'test'))
    ap.add_argument('--stock', nargs=3, type=float, metavar=('W', 'L', 'T'))
    ap.add_argument('--faced', type=float, help='the thickness measured after side 1: side 2 is built for it')
    ap.add_argument('--no-check', action='store_true')
    ap.add_argument('--corner', default='%g,%g' % CORNER, help='BX,BY: the blank front-left corner on the bed, for '
                    'fixture_check.py (default %g,%g, clear of the L-bracket)' % CORNER)
    ap.add_argument('--bracket-height', type=float, help='the L-bracket height over the bed, once measured')
    ap.add_argument('--region', choices=sorted(REGIONS), help='the caps on the free part of a blank another job has '
                    'cut, lying as it left it (README.md, "On the oak blocks blank")')
    a = ap.parse_args()
    assert abs(CLAMP_LOW - FACE_TOP - LOW_GAP) < 1e-9
    geo = caps_geometry()
    for k, v in (('t', CAP_T), ):
        assert abs(geo['pad_cap']['t'] - CAP_T) < 1e-6 and abs(geo['pad_cap_centre']['t'] - CAP_T_CENTRE) < 1e-6, geo
        assert abs(geo['pad_cap']['d'] - CAP_D) < 1e-6 and abs(geo['fillet'] - CAP_FILLET) < 1e-9
        assert abs(geo['hole_d'] - HOLE_D) < 1e-9 and abs(geo['csk_d'] - CSK_D) < 1e-9
    runs = [('set', 0, 0, 0)] if a.region else [(a.job, *a.stock)] if a.job and a.stock else [r for r in DEFAULTS if not a.job or r[0] == a.job]
    out_root = os.path.join(HERE, 'nc')
    built = []
    for job, W, L, T in runs:
        d, info = build(job, W, L, T, a.faced, geo, out_root, region=a.region)
        print('%s: %g x %g x %g, side 1 %.1f min, side 2 %.1f min, %s' % (job, *info['stock'], info['minutes']['top'],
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
            lay = info.get('layout')
            zones = ((lay['zones_top'] + lay['skim']['zones']) if lay else []) + info['spacers']['zones']
            T1 = info['faced_after_top']
            fx = dict(placement=fixture(d, info['job'], W, L, T, T1, corner, BOARD, a.bracket_height, zones=zones),
                      bracket_at_its_most=fixture(d, info['job'], W, L, T, T1, corner, BOARD,
                                                  a.bracket_height if a.bracket_height is not None else BRACKET_MAX,
                                                  svg=False, zones=zones),
                      zero_half_low=fixture(d, info['job'], W, L, T, T1, corner, BOARD, a.bracket_height, svg=False,
                                            zones=zones, dz=-0.5),
                      in_the_bracket_corner=fixture(d, info['job'], W, L, T, T1, BRACKET_CORNER,
                                                    BOARD, a.bracket_height, svg=False),
                      note='placement: the clamp zones and the spacer bars as clamps, the bracket as measured or '
                           'assumed; bracket_at_its_most: the same with the bracket at BRACKET_MAX (the headers allow '
                           'it with the bars in); zero_half_low: the same with each side touched off 0.5 under its face; '
                           'in_the_bracket_corner is for the record: it is why the headers say not to use that corner')
            json.dump(fx, open(os.path.join(d, '%s_fixture.json' % info['job']), 'w'), indent=1)
            nb = sum(len(s_['issues']) for s_ in fx['in_the_bracket_corner'])
            for run in ('placement', 'bracket_at_its_most', 'zero_half_low'):
                n = sum(len(s_['issues']) for s_ in fx[run])
                print('  fixture_check %s, corner bed %s: %s' % (run, a.corner, 'clear' if not n else '%d ISSUES' % n))
                if n:
                    for s_ in fx[run]:
                        for i in s_['issues'][:5]:
                            print('    %s line %d: %s' % (s_['side'], i['line'], i['what']))
                    bad |= 1
            print('  in the bracket corner it would be %d issues' % nb)
        sys.exit(bad)


if __name__ == '__main__':
    main()
