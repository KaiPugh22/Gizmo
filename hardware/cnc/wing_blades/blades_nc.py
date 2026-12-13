"""
The crown wings' six blades (three per wing, the left set mirrored) on one sheet of 3.0 mm 6061, for the Z1.
One setup, visible face up, three programs run in order on the same zero. README.md beside this file.

    ~/.local/share/crown-cad/bin/python -I blades_nc.py                  # build, then check everything
    ~/.local/share/crown-cad/bin/python -I blades_nc.py --sheet 125 185  # rebuild for the sheet as measured

The parts come from hardware/cad/wings (wings.blade_outline, PEG, BEARING_BORE; engraving/feather_*.json), so the
programs follow the design. Nothing here talks to the machine.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'eye_backplate_alu'))
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'block1'))
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cad', 'wings'))
import backplate_alu_nc as BP                      # noqa: E402  G-code writer, Prim, wire_prims, rotate_to
import holes_nc as H                               # noqa: E402  tool_block, end_block, write_program (travel check)
import wings as W                                  # noqa: E402  the blades themselves
from build123d import Axis, Kind, Location, Plane  # noqa: E402

OUT = os.path.join(HERE, 'nc')
PROG = {}
CLAMP = 'y'                        # 'y': clamps on the front and back edges; 'x': on the left and right ends
PLATES = {                         # Kai, 2026-12-09: "can you fit 2 of them into 70 x 160 plate": a left and right pair
    'pair_leading': ('right leading', 'left leading'), 'pair_middle': ('right middle', 'left middle'),
    'pair_lower': ('right lower', 'left lower')}


ALONG_Y = False                    # Kai: "make the y axis the long one": built along X, then turned 90 deg
ALIGN = 'centre'                   # or 'left': the parts against the sheet's left end, the spare in one piece on the right
ENG_SCALE = 1.0                    # engraving depths x this (2.0 plate: 0.65, so the 1.0 shaft is 0.65)
TILT = 0.0                         # deg each blade is turned in its own frame first; 'auto': its thinnest angle (--thin)


def set_thickness(t):
    """Kai's plate is 2.0 (2026-12-09), the design 3.0: through depths, outline levels, marks and engraving follow t."""
    global THICK, Z_THRU, OUTLINE_ROUGH, OUTLINE_FREE, SPOT, ENG_SCALE
    THICK, Z_THRU = t, -(t + 0.15)
    OUTLINE_ROUGH = tuple(z for z in (-0.5, -1.0, -1.5, -2.0) if z >= -(t - 1.0) - 1e-9)
    OUTLINE_FREE = tuple(np.round(np.arange(OUTLINE_ROUGH[-1] - 0.25, -t - 1e-9, -0.25), 3)) + (Z_THRU,)
    SPOT = min(0.8, 0.3 * t)
    ENG_SCALE = min(1.0, t / 3.0 * 0.975)


def set_out(prefix):
    sub = os.path.join(OUT, prefix) if prefix != 'blades' else OUT
    PROG.clear()
    PROG.update(A=os.path.join(sub, '%s_A_engrave_spots_bores_T2_T1.cnc' % prefix),
                C=os.path.join(sub, '%s_C_outlines_LAST_T1.cnc' % prefix),
                F=os.path.join(sub, '%s_FINISH_after_A_bore_and_outline_T1.cnc' % prefix),
                ALL=os.path.join(sub, '%s_ALL_IN_ONE_engrave_bore_outline_T2_T1.cnc' % prefix))
    if not PIN:                                       # the old M3 grub followers: pilots and threads, program B
        PROG['B'] = os.path.join(sub, '%s_B_OPTIONAL_pilots_threads_T9_T17.cnc' % prefix)


# 2026-12-09: the followers roll on a 1.0 pin (a 681ZZ), drilled by hand at the T2 mark; no pilots or threads, no B
PIN = hasattr(W, 'PIN_D')
set_out('blades')

THICK = 3.0
R1 = 3.175 / 2                     # T1, Makera single-flute O-flute 3.175 (metal), as on the eye's 6061 back plate
Z_THRU = -3.15                     # through cuts end 0.15 into the tape
Z_TRAV, Z_NEAR, Z_RAMP0 = BP.Z_TRAV, BP.Z_NEAR, BP.Z_RAMP0     # 2.0, 1.0, 0.5: no XY rapid below 2, none ends below 1
CLAMP_BAND, CLAMP_CLEAR, CLAMP_MAX = 5.0, 3.5, 15.0      # CLAMP_BAND becomes 15 with clamps at the ends (CLAMP 'x')
EDGE_X = 4.2                       # every cut's edge stays this far inside the sheet's left and right edges
GAP = 9.2                          # outline to outline: two 3.175 channels and a 2.85 web, so the waste stays joined
STOCK = 0.15                       # left on the outline by the roughing, for one finishing lap
# T1: the library's aluminium presets; finishing at the machine's top feed (Kai: "finish fast")
S_CUT, S_FIN = 12000, 10000
F_SLOT, F_FIN, F_DOWN, F_HELIX, HELIX_PITCH = 500, 1200, 200, 300, 0.1
OUTLINE_ROUGH = (-0.5, -1.0, -1.5, -2.0)            # part by part
OUTLINE_FREE = (-2.25, -2.5, -2.75, -3.0, Z_THRU)   # then level by level across all six: small steps only to free them
# T2, the 30 deg V-bit, 0.3 tip: aluminium engrave preset
F_ENG, F_ENG_IN, F_GROOVE, ENG_STEP = 500, 200, 1000, 0.2
TIP_R, TAN15 = 0.15, math.tan(math.radians(15))
SPOT = 0.8                         # follower centre marks: the 1.0 pin hole is drilled by hand there (rolling follower)
# T9 (program B): a corn bit in aluminium, so very light (Kai: "really, really low passes")
T9_R, T9_PITCH, F_T9 = 1.0, 0.05, 150
# T17 (program B): M3 x 0.5 full-form thread mill, d2.4 x 9, 4 mm shank: NEEDS THE 4 mm COLLET
T17_R, TM_MAJOR, TM_PITCH, S_TM, F_TM, F_TM_IN = 1.2, 3.0, 0.5, 8000, 240, 70


# ---------------------------------------------------------------------------------------------------------------
# The blades and where they sit on the sheet
# ---------------------------------------------------------------------------------------------------------------
def thinnest_angle(face):
    """The turn (deg, within +-45) that makes the blade's extent across X least: Kai, 2026-12-09, "the thinnest strip
    you can possibly make" for manual nesting on a big plate."""
    from scipy.spatial import ConvexHull
    pts = np.array(W.wire_points(face.outer_wire(), 0.05))
    h = pts[ConvexHull(pts).vertices]
    width = lambda a: np.ptp(rot2(h, a)[:, 1])
    a0 = min(np.arange(-45, 45.001, 0.1), key=width)
    return float(min(np.arange(a0 - 0.1, a0 + 0.1001, 0.005), key=width))


def blade_defs():
    out = []
    for side in ('R', 'L'):
        for i, n in enumerate(W.RIB_NAMES):
            f = W.blade_outline(i)[1]
            f = f.faces()[0] if hasattr(f, 'faces') else f
            px, py = W.PEG[i]
            suf = '' if side == 'R' else '_L'
            strokes = json.load(open(os.path.join(GIZMO, 'hardware', 'cad', 'wings', 'engraving',
                                                  'feather_%s%s.json' % (n, suf))))['strokes']
            strokes = [[[x, y, d * ENG_SCALE] for x, y, d in st] for st in strokes]
            if side == 'L':
                f, px = f.mirror(Plane.YZ), -px
            strokes = [np.array(s, float) for s in strokes]
            tilt = thinnest_angle(f) if TILT == 'auto' else float(TILT)
            if tilt:                                  # about the pivot (0, 0): the bore stays put
                f = f.rotate(Axis.Z, tilt)
                px, py = rot2((px, py), tilt)
                strokes = [np.c_[rot2(s[:, :2], tilt), s[:, 2]] for s in strokes]
            out.append(dict(name='%s %s' % ('right' if side == 'R' else 'left', n), side=side, face=f, tilt=tilt,
                            peg=(float(px), float(py)), bore=(0.0, 0.0), strokes=strokes))
    return out


def rot2(p, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    p = np.asarray(p, float)
    return p @ np.array([[c, s], [-s, c]])


def nest(blades):
    """Rows along Y, each blade slid down onto the ones below until GAP from all of them (turned 0 or 180, whichever
    sits lower). Returns (rot, dx, dy) per blade in a parts frame starting at 0, 0, and the parts' extent."""
    from scipy.spatial import cKDTree
    placed, out, top = [], [], 0.0
    for b in blades:
        pts0 = np.array(W.wire_points(b['face'].outer_wire(), 0.1))
        best = None
        for rot in (0, 180):
            q = rot2(pts0, rot)
            q = q - [q[:, 0].min(), q[:, 1].min()]
            if not placed:
                best = (q[:, 1].max(), rot, 0.0, 0.0, q)
                break
            hi, lo = top + 40.0, 0.0

            def gap(dy):
                return min(cKDTree(p).query(q + [0, dy])[0].min() for p in placed)
            if gap(lo) < GAP:
                for _ in range(40):
                    mid = 0.5 * (hi + lo)
                    if gap(mid) >= GAP:
                        hi = mid
                    else:
                        lo = mid
                dy = hi
            else:
                dy = lo
            if best is None or (q[:, 1] + dy).max() < best[0]:
                best = ((q[:, 1] + dy).max(), rot, 0.0, dy, q + [0, dy])
        placed.append(best[4])
        top = max(top, best[0])
        p0 = rot2(pts0, best[1])
        out.append((best[1], -p0[:, 0].min(), best[3] - p0[:, 1].min()))
    ext = (max(p[:, 0].max() for p in placed), max(p[:, 1].max() for p in placed))
    gaps = min((cKDTree(placed[i]).query(placed[j])[0].min() for i in range(len(placed)) for j in range(i + 1, len(placed))),
               default=float('inf'))
    return out, ext, gaps


def sheet_for(ext):
    """The sheet that leaves EDGE_X at the sides and the clamp bands front and back, whole mm, plus 1 of slack (the
    extent is measured from points, which cuts the curves a hair short)."""
    side, ends = 2 * (2 * R1 + EDGE_X) + 1.0, 2 * (2 * R1 + CLAMP_CLEAR + CLAMP_BAND) + 1.0
    if CLAMP == 'x':
        return (math.ceil(ext[0] + ends), math.ceil(ext[1] + side))
    return (math.ceil(ext[0] + side), math.ceil(ext[1] + ends))


def outward(w, d):
    """The wire offset by d to the outside, whichever way the wire runs (turning or mirroring a blade flips it)."""
    a, b = (BP.wire_prims(w.offset_2d(sd, kind=Kind.ARC)) for sd in (d, -d))
    return no_slivers(a if abs(BP.signed_area(a)) > abs(BP.signed_area(b)) else b)


def no_slivers(prims, min_arc=0.05):
    """Arcs shorter than min_arc become straight lines. An offset outline has hundreds of tiny corner arcs, and one
    whose ends round to the same 4-decimal point reads as a FULL CIRCLE on the controller (and in the checker)."""
    out = []
    for p in prims:
        if p.kind == 'A' and p.length() < min_arc:
            p = BP.Prim('L', p.p0, p.p1)
        if p.length() > 1e-4:
            out.append(p)
    return out


def place(blades, layout, ext, sheet):
    """Every blade in sheet coordinates (X0 Y0 the sheet's front-left corner), the parts centred on the sheet."""
    ox, oy = (sheet[0] - ext[0]) / 2, (sheet[1] - ext[1]) / 2
    if ALIGN == 'left':
        ox = 2 * R1 + (CLAMP_BAND + CLAMP_CLEAR if CLAMP == 'x' else EDGE_X) + 0.5
    for b, (rot, dx, dy) in zip(blades, layout):
        t = np.array([dx + ox, dy + oy])
        b['rot'], b['t'] = rot, t
        b['F'] = b['face'].rotate(Axis.Z, rot).moved(Location((float(t[0]), float(t[1]), 0)))
        b['peg_s'] = tuple(rot2(b['peg'], rot) + t)
        b['bore_s'] = tuple(rot2(b['bore'], rot) + t)
        b['strokes_s'] = [np.c_[rot2(s[:, :2], rot) + t, s[:, 2]] for s in b['strokes']]
        w = b['F'].outer_wire()
        b['rough'] = outward(w, R1 + STOCK)
        b['fin'] = outward(w, R1)
        b['outline_pts'] = np.array(W.wire_points(w, 0.02))
    return blades


# ---------------------------------------------------------------------------------------------------------------
# Operations
# ---------------------------------------------------------------------------------------------------------------
def engrave_op(g, b):
    """The feather: each stroke in ENG_STEP levels, depth first. Between levels the bit stays in its own groove and
    runs to the nearer end of the next level's deeper stretch, so a stroke is cut with one entry and one lift."""
    strokes = sorted(b['strokes_s'], key=lambda s: -s[:, 2].max())
    order, cur = [], tuple(b['bore_s'])
    left = list(range(len(strokes)))
    while left:
        k = min(left, key=lambda j: math.hypot(*(strokes[j][0, :2] - cur)))
        left.remove(k)
        order.append(strokes[k])
        cur = tuple(strokes[k][0, :2])
    g.comment('%s blade - feather, %d strokes, %.1f a level, F%d' % (b['name'], len(order), ENG_STEP, F_ENG))
    for s in order:
        P, D = s[:, :2], s[:, 2]
        dmax = D.max()
        levels = list(np.arange(ENG_STEP, dmax - 1e-6, ENG_STEP)) + [dmax]
        prev, at = 0.0, None
        for L in levels:
            idx = np.where(D > prev + 1e-9)[0]
            a, z_at = max(idx[0] - 1, 0), lambda k: -min(D[k], L)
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
                for k in range(at + step, tgt + step, step) if tgt != at else []:   # along its own groove
                    g.line(P[k][0], P[k][1], -min(D[k], prev), F_GROOVE)
                g.line(z=z_at(tgt), f=F_ENG_IN)
                seq = range(a, bnd + 1) if fwd else range(bnd, a - 1, -1)
            for k in seq:
                g.line(P[k][0], P[k][1], z_at(k), F_ENG)
            at = seq[-1]
            prev = L
        g.rapid(z=Z_TRAV)
    x, y = b['peg_s']
    g.comment('%s blade - follower hole centre mark, %.1f deep: drill 1.0 by hand here for the pin' % (b['name'], SPOT))
    g.go_to(x, y)
    g.line(z=Z_RAMP0, f=F_DOWN)
    g.line(z=-SPOT, f=100)
    g.rapid(z=Z_TRAV)


def helix_op(g, centres, hole_d, tool_r, pitch, f, title, z_bottom=None):
    z_bottom = Z_THRU if z_bottom is None else z_bottom
    hr = (hole_d - 2 * tool_r) / 2
    g.comment(title)
    for x, y in centres:
        g.go_to(x + hr, y)
        g.line(z=Z_RAMP0, f=F_DOWN)
        z, first = Z_RAMP0, True
        while z > z_bottom + 1e-9:
            z = max(z_bottom, z - pitch)
            g.arc(BP.Prim('A', (x + hr, y), (x + hr, y), (x, y), True), z, f if first else None)
            first = False
        g.arc(BP.Prim('A', (x + hr, y), (x + hr, y), (x, y), True), z_bottom)
        g.line(x, y)
        g.rapid(z=Z_TRAV)


def thread_op(g, centres):
    """M3 x 0.5, right-hand, full-form cutter: down the 2.5 pilot to the bottom, a half-circle in, one climb helix (G3)
    rising one pitch, a half-circle out, straight up; then the same again as a spring pass."""
    rt = (TM_MAJOR - 2 * T17_R) / 2                 # 0.3: the cutter's centre orbit for the thread's major diameter
    g.comment('Threads - M3 x 0.5 through, T17 full-form, orbit r %.2f, one helix of one pitch, climb, plus a spring '
              'pass, F%d' % (rt, F_TM))
    for x, y in centres:
        for p in range(2):
            g.go_to(x, y)
            g.line(z=Z_RAMP0, f=F_DOWN)
            zb = Z_THRU
            g.line(z=zb, f=F_TM_IN)
            g.arc(BP.Prim('A', (x, y), (x + rt, y), (x + rt / 2, y), True), zb + TM_PITCH / 4, F_TM)
            g.arc(BP.Prim('A', (x + rt, y), (x + rt, y), (x, y), True), zb + TM_PITCH * 1.25)
            g.arc(BP.Prim('A', (x + rt, y), (x, y), (x + rt / 2, y), True), zb + TM_PITCH * 1.5)
            g.rapid(z=Z_TRAV)


def here(g):
    """Where the bit is in XY, or the sheet's corner just after a tool change."""
    return (0.0, 0.0) if not g.pos or g.pos[0] is None else g.pos[:2]


def oriented(prims, ccw, start):
    if (BP.signed_area(prims) > 0) != ccw:
        prims = [p.reversed() for p in reversed(prims)]
    return BP.rotate_to(prims, start)


def outlines_op(g, blades):
    """Climb (clockwise round the outside). Part by part down to -2.0, ramping a lap a level; then the last 1.15
    level by level across all six (the cuts that free them); a flat lap at the bottom; then one finishing lap each,
    full depth, F1200."""
    start = here(g)
    order = BP.nearest_order([tuple(b['bore_s']) + (k,) for k, b in enumerate(blades)], start)
    order = [blades[o[2]] for o in order]
    seam = {}
    for b in order:
        rp = oriented(b['rough'], False, b['bore_s'])          # seam nearest the bore: the root end, inside the frame
        seam[b['name']] = rp
        g.comment('%s blade - outline roughing to %.1f, %.1f a lap, F%d, %.2f left' % (b['name'], OUTLINE_ROUGH[-1],
                                                                                    0.5, F_SLOT, STOCK))
        g.go_to(*rp[0].p0)
        g.line(z=Z_RAMP0, f=F_DOWN)
        z = Z_RAMP0
        for z1 in OUTLINE_ROUGH:
            g.path(rp, z, z1, F_SLOT)
            z = z1
        g.rapid(z=Z_TRAV)
    z = OUTLINE_ROUGH[-1]
    for z1 in OUTLINE_FREE:
        g.comment('Freeing, all six - lap down to %.2f' % z1)
        for b in order:
            rp = seam[b['name']]
            g.go_to(*rp[0].p0)
            g.line(z=z, f=F_DOWN)
            g.path(rp, z, z1, F_SLOT)
            if z1 == OUTLINE_FREE[-1]:
                g.path(rp, z1, z1, F_SLOT)                     # flat lap at the bottom: the ramp's wedge out
            g.rapid(z=Z_TRAV)
        z = z1
    for b in order:
        rp = seam[b['name']]
        fp = oriented(b['fin'], False, rp[0].p0)
        g.comment('%s blade - finishing lap, full depth, F%d, %d rpm' % (b['name'], F_FIN, S_FIN))
        g.spindle(S_FIN)
        g.go_to(*rp[0].p0)
        g.line(z=Z_THRU, f=F_DOWN)
        g.line(*fp[0].p0, f=F_FIN)
        g.path(fp, Z_THRU, Z_THRU, F_FIN)
        g.rapid(z=Z_TRAV)
    g.spindle(S_CUT)


# ---------------------------------------------------------------------------------------------------------------
# Programs
# ---------------------------------------------------------------------------------------------------------------
def clamp_text(W_, L_):
    if CLAMP_BAND == 0:
        return 'TAPE ONLY: no clamp band. Any clamp goes on the spare end, clear of the cuts.'
    if CLAMP == 'x':
        return ('CLAMPS only in the left and right %.0f mm, X 0..%.0f and X %.0f..%.0f, no taller than %.0f.'
                % (CLAMP_BAND, CLAMP_BAND, W_ - CLAMP_BAND, W_, CLAMP_MAX))
    return ('CLAMPS only in the front and back %.0f mm, Y 0..%.0f and Y %.0f..%.0f, no taller than %.0f.'
            % (CLAMP_BAND, CLAMP_BAND, L_ - CLAMP_BAND, L_, CLAMP_MAX))


def header(name, sheet, blades, tools, order, extra=()):
    W_, L_ = sheet
    where = '; '.join('%s at X%.0f Y%.0f%s%s' % (b['name'], b['bore_s'][0], b['bore_s'][1],
                                                  ', turned %d deg' % b['rot'] if b['rot'] else '',
                                                  ', tilted %.1f deg to make the strip thinnest' % b['tilt']
                                                  if b.get('tilt') else '') for b in blades)
    lines = ['(WING BLADES, %.1f 6061 - %s - PROGRAM %s of A, B optional, C - built for SHEET %.0f x %.0f x %.1f, X x Y - '
             '%s)' % (THICK, ', '.join(b['name'] for b in blades), name, W_, L_, THICK, tools),
             '(Z0 = THE TOP OF THE SHEET, the blades visible face. XY0 = the sheet FRONT-LEFT corner. Keep the same zero '
             'for A, B and C: the setup never changes)',
             '(BLADES, by pivot centre - %s)' % where,
             '(%s X-Fasten tape under the whole sheet on a flat sacrificial board: through cuts go 0.15 into it. '
             'Measure the sheet: %.2f to %.2f thick)' % (clamp_text(W_, L_), THICK - 0.05, THICK + 0.05),
             '(ORDER: %s)' % order,
             '(Air blast on for the whole job, M7. README: hardware/cnc/wing_blades/README.md)'] + \
            ['(%s)' % s for s in extra]
    for s in lines:
        assert s.count('(') == 1 and s.count(')') == 1, s
    return lines + ['G90 G94', 'G17', 'G21']


def turn90(blades, L_old):
    """Turn every placed blade 90 deg: (x, y) -> (L_old - y, x), so the sheet's long side runs along Y. A proper
    rotation, so arc directions are kept."""
    f = lambda p: np.c_[L_old - np.asarray(p)[..., 1], np.asarray(p)[..., 0]]
    for b in blades:
        b['F'] = b['F'].rotate(Axis.Z, 90).moved(Location((L_old, 0, 0)))
        b['peg_s'] = tuple(f(np.array([b['peg_s']]))[0])
        b['bore_s'] = tuple(f(np.array([b['bore_s']]))[0])
        b['strokes_s'] = [np.c_[f(st[:, :2]), st[:, 2]] for st in b['strokes_s']]
        w = b['F'].outer_wire()
        b['rough'], b['fin'] = outward(w, R1 + STOCK), outward(w, R1)
        b['outline_pts'] = np.array(W.wire_points(w, 0.02))
        b['rot'] = (b['rot'] + 90) % 360
    return blades


def build(sheet=None, names=None):
    global CLAMP
    blades = blade_defs()
    if names:                                        # in the order given: the nest stacks them in that order
        blades = [b for n in names for b in blades if b['name'] == n]
    layout, ext, gaps = nest(blades)
    sheet = sheet or sheet_for(ext)
    if ALONG_Y:
        flat = (sheet[1], sheet[0])                   # build along X on the turned sheet, then turn it
        blades = turn90(place(blades, layout, ext, flat), flat[1])
        CLAMP = 'y' if CLAMP == 'x' else 'x'
    else:
        blades = place(blades, layout, ext, sheet)
    os.makedirs(OUT, exist_ok=True)
    W_, L_ = sheet

    g = BP.G()
    g.lines = header('A', sheet, blades, 'TOOLS T2 then T1: 2 tool changes',
                     'T2 engraves each blade feather and marks its follower hole, to drill 1.0 by hand for the pin; T1 '
                     'bores the 4.1 pivots')
    g.tool(2, S_CUT, 'T2 - 30 deg V-bit, 0.3 tip: feathers and follower marks, aluminium engrave preset')
    for b in BP.nearest_order([tuple(b['bore_s']) + (k,) for k, b in enumerate(blades)], (0, 0)):
        engrave_op(g, blades[b[2]])
    g.end_tool()
    g.tool(1, S_CUT, 'T1 - Makera single-flute O-flute 3.175, aluminium: pivot bores')
    bores = [b['bore_s'] for b in blades]
    helix_op(g, [tuple(p[:2]) for p in BP.nearest_order(bores, here(g))], W.BEARING_BORE, R1,
             HELIX_PITCH, F_HELIX, 'Pivot bores - 6 x %.1f through: T1 helix r %.4f, %.2f a turn at F%d, a full turn at '
             'the bottom' % (W.BEARING_BORE, (W.BEARING_BORE - 2 * R1) / 2, HELIX_PITCH, F_HELIX))
    g.end_tool()
    g.lines += ['G28', 'M30']
    H.write_program(PROG['A'], g.lines, W_, L_)

    if 'B' in PROG:                                  # only for the old M3 grub followers (PIN is False)
        g = BP.G()
        g.lines = header('B', sheet, blades, 'OPTIONAL - TOOLS T9 then T17: 2 tool changes - T17 NEEDS THE 4 mm COLLET',
                         'T9 bores the six 2.5 follower pilots very lightly; T17 thread-mills them M3 x 0.5. Skip this file '
                         'without the 4 mm collet: drill 2.5 at the marks and tap M3 by hand after C',
                         ['Count the thread mill crests first: it is set up as full-form, 18 teeth. A single-point cutter '
                          'needs this file rebuilt'])
        g.tool(9, S_CUT, 'T9 - corn cob 2.0, aluminium, very light: follower pilots')
        pegs = [tuple(p[:2]) for p in BP.nearest_order([b['peg_s'] for b in blades], (0, 0))]
        helix_op(g, pegs, W.FOLLOWER_TAP, T9_R, T9_PITCH, F_T9, 'Follower pilots - 6 x %.1f through: T9 helix r %.2f, %.2f a '
                 'turn at F%d' % (W.FOLLOWER_TAP, (W.FOLLOWER_TAP - 2 * T9_R) / 2, T9_PITCH, F_T9))
        g.end_tool()
        g.tool(17, S_TM, 'T17 - M3 x 0.5 thread mill, d2.4 x 9, 4 mm shank: follower threads')
        thread_op(g, pegs)
        g.end_tool()
        g.lines += ['G28', 'M30']
        H.write_program(PROG['B'], g.lines, W_, L_)

    g = BP.G()
    g.lines = header('C', sheet, blades, 'TOOL T1: 1 tool change, none if T1 is still in from A',
                     'T1 outlines LAST: each blade roughed to -2.0 in turn, then the last 1.15 level by level across all '
                     'six, which frees them onto the tape, then one finishing lap each')
    g.tool(1, S_CUT, 'T1 - Makera single-flute O-flute 3.175, aluminium: outlines')
    outlines_op(g, blades)
    g.end_tool()
    g.lines += ['G28', 'M30']
    H.write_program(PROG['C'], g.lines, W_, L_)

    g = BP.G()                                       # Kai, 2026-12-09: one file to finish after A, in one tool load
    g.lines = header('FINISH', sheet, blades, 'TOOL T1: 1 tool change',
                     'After A, on the same zero: T1 bores the pivots, harmless if A already bored them, then cuts the '
                     'outlines LAST. Use instead of C. Skip B, or run it first')
    g.tool(1, S_CUT, 'T1 - Makera single-flute O-flute 3.175, aluminium: pivot bores, then outlines')
    helix_op(g, [tuple(p[:2]) for p in BP.nearest_order([b['bore_s'] for b in blades], (0, 0))], W.BEARING_BORE, R1,
             HELIX_PITCH, F_HELIX, 'Pivot bores - %d x %.1f through: T1 helix r %.4f, %.2f a turn at F%d'
             % (len(blades), W.BEARING_BORE, (W.BEARING_BORE - 2 * R1) / 2, HELIX_PITCH, F_HELIX))
    outlines_op(g, blades)
    g.end_tool()
    g.lines += ['G28', 'M30']
    H.write_program(PROG['F'], g.lines, W_, L_)

    g = BP.G()                                       # Kai, 2026-12-09: the whole blade in one file
    g.lines = header('ALL IN ONE', sheet, blades, 'TOOLS T2 then T1: 2 tool changes',
                     'T2 engraves the feather and marks the follower hole; T1 bores the pivot, then cuts the outline LAST. '
                     'Instead of A and C')
    g.tool(2, S_CUT, 'T2 - 30 deg V-bit, 0.3 tip: feathers and follower marks, aluminium engrave preset')
    for b in BP.nearest_order([tuple(b['bore_s']) + (k,) for k, b in enumerate(blades)], (0, 0)):
        engrave_op(g, blades[b[2]])
    g.end_tool()
    g.tool(1, S_CUT, 'T1 - Makera single-flute O-flute 3.175, aluminium: pivot bores, then outlines')
    helix_op(g, [tuple(p[:2]) for p in BP.nearest_order([b['bore_s'] for b in blades], (0, 0))], W.BEARING_BORE, R1,
             HELIX_PITCH, F_HELIX, 'Pivot bores - %d x %.1f through: T1 helix r %.4f, %.2f a turn at F%d'
             % (len(blades), W.BEARING_BORE, (W.BEARING_BORE - 2 * R1) / 2, HELIX_PITCH, F_HELIX))
    outlines_op(g, blades)
    g.end_tool()
    g.lines += ['G28', 'M30']
    H.write_program(PROG['ALL'], g.lines, W_, L_)
    return blades, sheet, ext, gaps


# ---------------------------------------------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------------------------------------------
NUM = r'([-+]?(?:\d+\.?\d*|\.\d+))'


def moves(path, step=0.05):
    """(tool, kind, points (n, 3)) per move, arcs swept, sampled every step."""
    import re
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


def inside(poly, pts):
    """Even-odd point in polygon, vectorised over points."""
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


def check(blades, sheet):
    from scipy.spatial import cKDTree
    W_, L_ = sheet
    trees = [cKDTree(b['outline_pts']) for b in blades]
    report, bad = {}, []
    for key, path in PROG.items():
        mv = moves(path)
        r = dict(rapid_xy_below_2=0, rapid_end_below_1=0, clamp_or_edge=0)
        cut = {}
        for tool, mode, pts, raw in mv:
            if mode == 0:
                if (np.ptp(pts[:, 0]) > 1e-6 or np.ptp(pts[:, 1]) > 1e-6) and pts[:, 2].min() < 2 - 1e-6:
                    r['rapid_xy_below_2'] += 1
                    bad.append('%s rapid in XY below Z2: %s' % (key, raw))
                if pts[-1, 2] < 1 - 1e-6:
                    r['rapid_end_below_1'] += 1
                    bad.append('%s rapid ends below Z1: %s' % (key, raw))
                continue
            c = pts[pts[:, 2] < 0]
            if len(c):
                cut.setdefault(tool, []).append(c)
        for tool, cs in cut.items():
            c = np.concatenate(cs)
            rad = {1: R1, 9: T9_R, 17: T17_R}.get(tool, None)
            reach = rad if rad else TIP_R + (-c[:, 2]) * TAN15
            mx, my = (CLAMP_BAND + CLAMP_CLEAR, EDGE_X) if CLAMP == 'x' else (EDGE_X, CLAMP_BAND + CLAMP_CLEAR)
            off = (c[:, 0] - reach < mx - 1e-6) | (c[:, 0] + reach > W_ - mx + 1e-6) | \
                  (c[:, 1] - reach < my - 1e-6) | (c[:, 1] + reach > L_ - my + 1e-6)
            r['clamp_or_edge'] += int(off.sum())
            dist = np.min(np.stack([t.query(c[:, :2])[0] for t in trees]), 0)
            ins = np.zeros(len(c), bool)
            for b in blades:
                bb = b['F'].bounding_box()
                m = (c[:, 0] > bb.min.X - 1) & (c[:, 0] < bb.max.X + 1) & (c[:, 1] > bb.min.Y - 1) & (c[:, 1] < bb.max.Y + 1)
                if m.any():
                    ins[m] |= inside(b['outline_pts'], c[m, :2])
            near = lambda p_key, rr: np.min(np.stack([np.hypot(c[:, 0] - b[p_key][0], c[:, 1] - b[p_key][1])
                                                      for b in blades]), 0) <= rr + 2e-3
            if tool == 1:
                hr = (W.BEARING_BORE - 2 * R1) / 2
                over_out = (~ins) & (dist < R1 - 0.005)
                over_in = ins & ~near('bore_s', hr)
                r['T1_deepest'] = round(float(c[:, 2].min()), 3)
                if (~ins).any():
                    r['T1_least_wall_clearance'] = round(float((dist[~ins] - R1).min()), 4)
                r['T1_into_a_blade'] = int(over_out.sum() + over_in.sum())
                if over_out.sum() + over_in.sum():
                    bad.append('%s T1 cuts into a blade at %d points' % (key, over_out.sum() + over_in.sum()))
                if c[:, 2].min() < Z_THRU - 1e-6:
                    bad.append('%s T1 deeper than %.2f' % (key, Z_THRU))
            elif tool == 2:
                spot = near('peg_s', 1e-3)
                eng = c[~spot]
                e_in = ins[~spot]
                clear = dist[~spot] - (TIP_R + (-eng[:, 2]) * TAN15)
                r['T2_deepest'] = round(float(c[:, 2].min()), 3)
                r['T2_least_edge_clearance'] = round(float(clear.min()), 3)
                r['T2_outside_a_blade'] = int((~e_in).sum())
                if (~e_in).sum() or clear.min() < 0.3 or c[:, 2].min() < -max(ENG_SCALE, SPOT) - 1e-6:
                    bad.append('%s T2: outside %d, least clearance %.3f, deepest %.3f' % (key, (~e_in).sum(), clear.min(),
                                                                                         c[:, 2].min()))
            elif tool in (9, 17):
                rr = (W.FOLLOWER_TAP - 2 * T9_R) / 2 if tool == 9 else (TM_MAJOR - 2 * T17_R) / 2
                stray = ~near('peg_s', rr)
                r['T%d_off_its_hole' % tool] = int(stray.sum())
                r['T%d_deepest' % tool] = round(float(c[:, 2].min()), 3)
                if stray.sum() or c[:, 2].min() < Z_THRU - 1e-6:
                    bad.append('%s T%d strays %d points or goes too deep' % (key, tool, stray.sum()))
        if r['clamp_or_edge']:
            bad.append('%s: %d cutting points in a clamp band or past an edge margin' % (key, r['clamp_or_edge']))
        report[key] = r
    # every outline is cut through all round by the finishing lap (program C)
    fin = np.concatenate([p for t, m, p, raw in moves(PROG['C']) if t == 1 and m != 0 and p[:, 2].min() <= Z_THRU + 1e-6])
    ft = cKDTree(fin[fin[:, 2] <= Z_THRU + 1e-6][:, :2])
    for b in blades:
        d, _ = ft.query(b['outline_pts'][::10])
        if np.abs(d - R1).max() > 0.02:
            bad.append('%s outline not fully cut through: worst %.3f from R' % (b['name'], np.abs(d - R1).max()))
    report['outline_through_all_round'] = 'yes' if not any('not fully cut' in s for s in bad) else 'NO'
    report['offset_audit'] = ('the sheet is flat and every rapid is at Z1 or higher over its top, so a zero off by '
                              '+-0.5 in X and Y and -0.5 in Z leaves every rapid 0.5+ clear of metal')
    return report, bad


def times():
    import contextlib
    import io
    import nc_time
    out = {}
    for k, p in PROG.items():
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            nc_time.report(p)
        mins = float(buf.getvalue().split(':')[1].split('min')[0])
        n_tools = sum(1 for s in open(p) if 'M6' in s)
        out[k] = '%.0f min + %d tool change%s' % (mins, n_tools, '' if n_tools == 1 else 's')
    return out


def picture(blades, sheet, fn):
    from PIL import Image, ImageDraw, ImageFont
    s = 5.0
    W_, L_ = sheet
    img = Image.new('RGB', (int(W_ * s) + 40, int(L_ * s) + 80), (255, 255, 255))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 16)
    fs = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 12)
    px = lambda x, y: (20 + x * s, 50 + (L_ - y) * s)
    d.rectangle([px(0, L_), px(W_, 0)], fill=(232, 233, 236), outline=(90, 90, 90))
    if CLAMP == 'x':
        for x0, x1 in ((0, CLAMP_BAND), (W_ - CLAMP_BAND, W_)):
            d.rectangle([px(x0, L_), px(x1, 0)], fill=(250, 220, 200))
    else:
        for y0, y1 in ((0, CLAMP_BAND), (L_ - CLAMP_BAND, L_)):
            d.rectangle([px(0, y1), px(W_, y0)], fill=(250, 220, 200))
    for b in blades:
        d.polygon([px(*p) for p in b['outline_pts'][::5]], fill=(185, 190, 200), outline=(60, 60, 60))
        for st in b['strokes_s']:
            for a, c in zip(st[:-1], st[1:]):
                d.line([px(*a[:2]), px(*c[:2])], fill=(40, 40, 40), width=max(1, int(s * (0.3 + 2 * c[2] * TAN15))))
        for key, rr in (('bore_s', W.BEARING_BORE / 2), ('peg_s', (W.PIN_D if PIN else W.FOLLOWER_TAP) / 2)):
            x, y = b[key]
            d.ellipse([px(x - rr, y + rr), px(x + rr, y - rr)], fill=(255, 255, 255), outline=(0, 0, 0))
        cx, cy = px(*b['outline_pts'].mean(0))
        w = d.textlength(b['name'], font=fs)
        d.rectangle([cx - w / 2 - 3, cy - 8, cx + w / 2 + 3, cy + 8], fill=(255, 255, 255))
        d.text((cx - w / 2, cy - 7), b['name'], fill=(0, 0, 120), font=fs)
    d.text((20, 12), '%g x %g x %.1f 6061 - one setup, visible face up; clamp bands shaded' % (sheet + (THICK,)),
           fill=(0, 0, 0), font=f)
    img.save(fn)
    return fn


def run(prefix, sheet, names):
    set_out(prefix)
    os.makedirs(os.path.dirname(PROG['A']), exist_ok=True)
    blades, sheet, ext, gaps = build(sheet, names)
    global CLAMP
    if ALONG_Y:                                       # measured on the turned sheet, with its own clamp axis
        c = CLAMP
        CLAMP = 'x' if c == 'y' else 'y'
        need = sheet_for(ext)[::-1]
        CLAMP = c
    else:
        need = sheet_for(ext)
    if need[0] > sheet[0] + 1e-6 or need[1] > sheet[1] + 1e-6:
        raise SystemExit('%s does not fit on %s: needs %s' % (prefix, sheet, need))
    report, bad = check(blades, sheet)
    t = times()
    tag = '' if prefix == 'blades' else '_' + prefix
    pic = picture(blades, sheet, os.path.join(HERE, 'sheet%s.png' % tag))
    summary = dict(sheet_mm=list(sheet) + [THICK], needs_at_least=list(need), clamps=CLAMP,
                   blades=[b['name'] for b in blades], parts_extent=[round(e, 1) for e in ext], least_gap=round(gaps, 2),
                   programs={k: os.path.relpath(p, GIZMO) for k, p in PROG.items()}, time=t, checks=report,
                   problems=bad, picture=os.path.relpath(pic, GIZMO))
    json.dump(summary, open(os.path.join(HERE, 'check%s.json' % tag), 'w'), indent=1)
    return summary


def main():
    global CLAMP, CLAMP_BAND, CLAMP_CLEAR, EDGE_X, ALIGN, ALONG_Y, TILT
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheet', nargs=2, type=float, metavar=('W', 'L'))
    ap.add_argument('--pairs', action='store_true', help='three plates, a left and right pair each, on 160 x 70 '
                    '(the blades along the 160), clamped at the ends')
    ap.add_argument('--blades', help='just these, comma separated, e.g. "right lower" or "right lower,left lower"')
    ap.add_argument('--clamp', choices=('y', 'x', 'tape'), help="clamp bands front/back (y), at the ends (x), or none: "
                    "tape only, 3.5 + 4.2 kept clear of the ends")
    ap.add_argument('--name', default='custom', help='folder and file prefix for --blades')
    ap.add_argument('--thick', type=float, default=2.0, help='plate thickness as measured (Kai has 2.0; the design was 3.0)')
    ap.add_argument('--left', action='store_true', help='parts against the left end, the spare on the right')
    ap.add_argument('--along-y', action='store_true', help='the sheet\'s long side along Y (--sheet then W short, L long)')
    ap.add_argument('--band', type=float, help='clamp band width at the ends (default 15) with --clamp x')
    ap.add_argument('--edge', type=float, help='keep cuts this far inside the sides (default 4.2); a taped strip can '
                    'take less')
    ap.add_argument('--end', type=float, help='keep cuts this far inside the ends (default 3.5 past any clamp band)')
    ap.add_argument('--tilt', help="turn each blade this many deg first, or 'auto' for its thinnest angle")
    ap.add_argument('--thin', action='store_true', help="the thinnest strip for manual nesting on a big plate: --tilt "
                    "auto --clamp tape --edge 0.5 --end 0.5")
    a = ap.parse_args()
    if a.thin:
        a.tilt = a.tilt or 'auto'
        a.clamp = 'tape'
        a.edge = 0.5 if a.edge is None else a.edge
        a.end = 0.5 if a.end is None else a.end
    if a.tilt is not None:
        TILT = 'auto' if a.tilt == 'auto' else float(a.tilt)
    if a.end is not None:
        CLAMP_CLEAR = a.end
    set_thickness(a.thick)
    ALIGN = 'left' if a.left else 'centre'
    ALONG_Y = a.along_y
    if a.edge is not None:
        EDGE_X = a.edge
    out = []
    if a.clamp == 'x':
        CLAMP, CLAMP_BAND = 'x', 15.0 if a.band is None else a.band
    elif a.clamp == 'tape':
        CLAMP, CLAMP_BAND = 'x', 0.0
    if a.blades:
        names = tuple(n.strip() for n in a.blades.split(','))
        out.append(run(a.name, tuple(a.sheet) if a.sheet else None, names))
    elif a.pairs:
        CLAMP, CLAMP_BAND = 'x', 15.0
        sheet = tuple(a.sheet) if a.sheet else (160.0, 70.0)
        for prefix, names in PLATES.items():
            out.append(run(prefix, sheet, names))
    else:
        out.append(run('blades', tuple(a.sheet) if a.sheet else None, None))
    print(json.dumps(out, indent=1))
    if any(s['problems'] for s in out):
        sys.exit(1)


if __name__ == '__main__':
    main()
