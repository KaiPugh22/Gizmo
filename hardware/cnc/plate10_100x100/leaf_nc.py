"""The left wing leaf (leaf_alu_L) from what is left of the 100 x 100 x 10.3 plate, in its back-left corner. The plate is
still rear face up on the tape where file 3 left it, and there are no clamps now: tape only.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/plate10_100x100/leaf_nc.py [--plate-t 10.30] [--plate-x 101.8]
                                                                                  [--plate-y 100.0] [--bore 4.1]

Three files, split as the reviewed leaves job splits them (../wing_alu5, job "leaves"): 4A faces the pocket and cuts the
sleeve bore, window, holes and countersinks; 4A2, optional, opens the bore to 4.14; 4B cuts the outline, LAST. The
all-in-one, 4A then 4B, is the one Kai runs. The bore, holes and countersinks are alu5_lib's operations, unchanged; the
window and the outline channel are too, move for move (prove_ops), but for their finishing laps' entries. The facing is
new here: the leaf is 3.6 and the plate 10.3, so 6.7 comes off as a pocket open at the plate's left and back edges. Each
facing level first cuts the pocket's wall as a slot at the slot preset, then rows at the facing preset that end in it.
README.md, "File 4".

The two reviews of 2026-12-12 (README, "What the reviews changed"): the facing is right for any plate length in Y from
Y_SHORT less than built up to Y_FAR; level 1's wall slot starts in the air at Z0.5; both finishing laps enter along an arc;
the freeing ramps stop at the plate underside and one flat lap goes into the tape; the headers name the L bracket and a
second touch-off spot. The checks cover each of those, so none can come back unseen.

The recheck of 2026-12-12 (README, "What the reviews changed", "The recheck"): each freeing lap goes down on the arc
round the leaf's front-left corner and runs flat round the rest, the ramps stopping FREE_SKIN over the underside, so a Z0
a little low or a plate a little thin no longer frees the leaf early; the facing's first row starts ZERO_ERR past the
longest plate; the window's speed change is made off the wall; the headers are wrapped to LINE_MAX, name file 3's back
clamps and say to take the sleeve out; the back keep-out holds for the shortest plate. Each has a check: the freeing
replayed over a band of Z0 and thickness errors, the rows on the longest plate with the zero off both ways, every speed
change and rapid judged in 3D, T3's shank in 3D, the line length, the header's words, and Z0 touched high in the
zero-offset audit.

The plate's real state is rebuilt from files 1-3 as posted (files 1 and 2 from the front face, the page turn, file 3).
The new files are written to .stage_leaf/, simulated on it and on plates of the shortest and longest length they are for,
checked (check_leaf.json, sheet_leaf.png) and moved into nc/ only if every check passes. A failed check writes no program
to nc/ and moves any older file 4 out of nc/ into superseded/.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CNC = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(CNC, 'wing_alu5'))
import cap_nc as C                                                   # noqa: E402  files 1-3 and their simulation
import alu5_lib as A                                                 # noqa: E402  the reviewed leaf operations
import alu5_nc as N                                                  # noqa: E402
from alu5_lib import BP, H, R1, GIZMO                                # noqa: E402
from mounts_nc import PLAIN                                          # noqa: E402

NC = os.path.join(HERE, 'nc')
STAGE = os.path.join(HERE, '.stage_leaf')     # the programs are written here, checked, then moved into nc/
GAZE_PY = C.GAZE_PY
FILE_A = 'plate10_4_REAR_UP_file4A_left_leaf_face_bores_window_holes_csk_T1_T3.cnc'
FILE_A2 = 'plate10_4_REAR_UP_file4A2_OPTIONAL_open_sleeve_bore_to_%.2f_T1.cnc'
FILE_B = 'plate10_4_REAR_UP_file4B_left_leaf_outline_LAST_T1.cnc'
FILE_ALL = 'plate10_4_REAR_UP_file4_ALL_IN_ONE_left_leaf_T1_T3_then_T1_outline_LAST.cnc'

EDGE_IN = 1.0                 # plate left outside each leaf edge that faces a plate edge
AIR = A.FACE_IN_CLEAR         # 0.85: the facing's open ends and its steps down run with the bit's edge this far off the plate
OFF_MAX = R1 + AIR + 1e-6     # 2.44: no tool centre further past the plate's left edge than this (block1's travel allows
                              # 2.5); past the back edge the facing goes to Y_FAR + OFF_MAX, and the travel check is widened
OUTLINE_OFF_MAX = 2.0         # file 4B, the outline: its outer channel loop runs 1.94 past the left and back edges
Y_FAR = 102.5                 # the facing is right for a plate up to this long in Y: its rows start, and its wall slot steps
                              # down, past it. The length was never measured and the width measured 101.8 on a nominal 100;
                              # the nest job took its plates as up to 102.5 too. README "File 4", "Measure first"
Y_SHORT = 0.5                 # and down to this much shorter than built: the leaf keeps 0.5 of plate behind it
ZERO_ERR = 0.5                # the XY zero error the audits allow (alu5_lib.OFFSETS): the stated keep-outs include it
ROW_AIR = ZERO_ERR            # the facing's first row runs with its edge this far past the longest plate (Y_FAR): an air
                              # row even with the Y zero that much forward, so with Z0 also that much low no row takes more
                              # than one step (recheck 2026-12-12: it ran 0.037 past, 1.6 x the preset with both off)
OFFSETS = A.OFFSETS + [(0, 0, 0.5), (0, 0, 0.15)]   # the library's zero errors, and Z0 touched 0.5 and 0.15 high: a
                              # straight step down that is safe only because the plate ends there shows up (recheck)
LEAD_R = 1.0                  # finishing laps enter along a quarter arc of this radius from the cleared side, tangent to
                              # the lap: no straight move into a full-depth wall at F1200 (review 2026-12-12)
LEAD_F = 600                  # the lead-in arc's feed: on its tight curve the bit's outer edge runs (LEAD_R + R1) / LEAD_R,
                              # 2.6 x, faster than its centre, so at F1200 its last stretch would cut 2 to 2.4 x the lap
ENTRY_WIN, ENTRY_OK = 0.2, 1.5    # a finishing section's removal rate over any 0.2 of travel: at most this x its median
FREE_RUN_MAX = 6.0            # once the leaf is free the bit runs at most this far before it steps off
FREE_SKIN = 0.10              # the freeing ramps stop this far over the plate underside, so the leaf stays joined to the
                              # frame by that much skin until the last lap: a Z0 touched up to this much low, or a plate this
                              # much thinner, still frees it only at the end of the last lap. Each lap goes down on the arc
                              # round the leaf's front-left corner and runs flat round the rest (recheck 2026-12-12: the
                              # ramps went down to the underside, and 0.03 of error had the bit run 22 on along the free
                              # leaf, 0.1 a whole lap)
FREE_BAND = (0.09, 0.05, 0.03, -0.03, -0.05, -0.10)   # Z0 touched this much low (+) or high (-), or the plate this much
                              # thinner (+) or thicker (-): the leaf must stay joined until the last lap and come free in it,
                              # the bit running at most FREE_RUN_MAX on (the freeing laps replayed)
FREE_RECORD = (0.10, 0.20, 0.30, 0.50, -0.15, -0.50)  # beyond the band, for the record (README)
LINE_MAX = 250                # no line longer: the headers are wrapped into comment lines (recheck 2026-12-12: they ran to
                              # 750; files 1-3 ran with 369; whether the controller splits a long line is not known)
STUD_HOLES = ((10.5, 120.0), (34.0, 120.0))   # the bed's d10 holes behind the plate's back edge, where file 3's back
                              # clamps go (bed/z1_bed_map.json): an M8 stud and step block in each, for the record
STUD_HALF, STUD_TOP = 4.0, 20.0   # that stud box's half width and its top over the bed
ZLOW_LOAD_OK = 1.5            # with Z0 touched 0.5 low: level 1's rows at most this x the facing preset (README)
THIN, THIN_OK = 0.3, 0.5      # scrap narrower than THIN left standing over the leaf top: at most THIN_OK mm2 a piece
BRACKET_H = (5.0, 12.0)       # the L bracket over the bed: Kai's "about 5" (block1 README) and the skill's assumed 12
TAPE = 0.1                    # under the plate, for fixture_check (the review's figure)
FIXTURE_CHECK = os.path.expanduser('~/.claude/skills/opencamlib-cam/carvera-z1/tools/fixture_check.py')
ANCHOR = (15.0, 15.0)         # the L bracket's inside corner on the bed, Anchor 1 (skill, docs/bed-and-fixtures.md)
CLAMP_FRONT, CLAMP_BACK = 6.0, 14.0   # README "Holding": clamp toes this far in from the front and back edges, files 1-3
TOUCH_ALT = 15.0              # the second touch-off spot is at least this far from the first
RC = N.PAD + N.FACE_MARGIN - R1      # the pocket wall's tool-centre line, out from the leaf outline: 3.4875
EPS = 0.005
SPECK = 0.05                  # a loose piece smaller than this (mm2) at the end is the grid's feather where a cut ends a
                              # thin web, under its 0.05 cell: listed, not failed
FOIL = 0.15                   # metal thinner than this in the state files 1-3 left is foil: the up to 0.10 left in the bottom
                              # of file 3's freeing slot, which README "File 3" has Kai score through to lift the cap
TOUCH_R, TOUCH_CLEAR = 3.0, 7.0      # the Z touch-off spot: uncut within TOUCH_R; picked TOUCH_CLEAR off every cut and edge
PADG = 6.0                    # the simulations run over the plate and this much round it: alu5_lib.Sim drops a bit whose
                              # centre is off its grid, so without it a bit centred past the plate edge would not cut the edge
T_REBUILD, Y_REBUILD = 0.03, 0.3
LOAD_OK = 1.1                 # facing rows: depth x widest side cut over 1 mm at most this x the preset's 1.9 x 0.32
WIN = 20                      # 1 mm of travel at 0.05 a sample
LUBE = 'LUBRICANT: brush WD-40 or cutting fluid on the cut before each tool and again halfway, air blast on, M7'
ROT = {0: lambda x, y: (x, y), 1: lambda x, y: (-y, x), 2: lambda x, y: (-x, -y), 3: lambda x, y: (y, -x)}


# ---------------------------------------------------------------- the plate as files 1-3 left it -----------------
def components(lo, hi, diag=False):
    """Label the metal. A column holds metal from lo to hi over the bed; two neighbours are one piece where their spans
    overlap by more than EPS (diag: diagonal neighbours too, so a curved cut's staircase of 0.05 cells does not count as
    loose pieces). Returns (labels, metal, the labels that reach the plate's border)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    mat = (hi - lo) > EPS
    idx = np.arange(lo.size).reshape(lo.shape)
    rows, cols = [], []
    pairs = [((slice(None, -1), slice(None)), (slice(1, None), slice(None))),
             ((slice(None), slice(None, -1)), (slice(None), slice(1, None)))]
    if diag:
        pairs += [((slice(None, -1), slice(None, -1)), (slice(1, None), slice(1, None))),
                  ((slice(None, -1), slice(1, None)), (slice(1, None), slice(None, -1)))]
    for a, b in pairs:
        ov = (np.minimum(hi[a], hi[b]) - np.maximum(lo[a], lo[b]) > EPS) & mat[a] & mat[b]
        rows.append(idx[a][ov])
        cols.append(idx[b][ov])
    r, c = np.concatenate(rows), np.concatenate(cols)
    _, lab = connected_components(coo_matrix((np.ones(len(r), bool), (r, c)), shape=(lo.size, lo.size)), directed=False)
    lab = lab.reshape(lo.shape)
    border = np.zeros(lo.shape, bool)
    border[0, :] = border[-1, :] = border[:, 0] = border[:, -1] = True
    return lab, mat, set(np.unique(lab[border & mat]).tolist())


def real_state(PX, PY, T):
    """Files 1 and 2 on the plate front up, the page turn (X -> PX - X), file 3 on the rear; then the mounts and the cap
    lifted out (every piece of metal not joined to the plate's border). In the side-2 frame, Z0 the rear face:
    lo = the front cuts' depth (the metal's underside over the bed), top = the metal's top in program Z. Where no metal
    is left, lo = T and top = -T."""
    px = PX / round(PX / 0.05)
    rd = lambda f: open(os.path.join(NC, f)).read().splitlines()
    s1 = C.new_sim(PX, PY, px)
    r1 = C.run(s1, C.moves_lines(rd(C.FILE1), 0.05))
    s2 = C.new_sim(PX, PY, px)
    r2 = C.run(s2, C.moves_lines(rd(C.FILE2), 0.025))
    assert abs((s1.nx - 1) * px - PX) < 1e-9, (s1.nx, px, PX)
    lo = np.clip(-np.minimum(s1.top, s2.top), 0, T)[::-1, :]
    s3 = C.new_sim(PX, PY, px)
    r3 = C.run(s3, C.moves_lines(rd(C.FILE3), 0.025))
    hi = T + s3.top
    foil = ((hi - lo) > EPS) & ((hi - lo) < FOIL)
    fi, fj = np.nonzero(foil)
    foil_rep = dict(area_mm2=round(len(fi) * px * px, 2), thickest_mm=round(float((hi - lo)[foil].max()), 3) if len(fi) else 0.0,
                    x=[round(fi.min() * px, 1), round(fi.max() * px, 1)] if len(fi) else None,
                    y=[round(fj.min() * px, 1), round(fj.max() * px, 1)] if len(fi) else None,
                    reading='taken as gone: torn when the cap was lifted, or scored through as README File 3 says')
    hi = np.where(foil, lo, hi)
    lab, mat, edge = components(lo, hi)
    frame = mat & np.isin(lab, list(edge))
    gone = []
    for l in np.unique(lab[mat & ~frame]):
        ii, jj = np.nonzero(lab == l)
        gone.append(dict(area_mm2=round(len(ii) * px * px, 1), x=[round(ii.min() * px, 1), round(ii.max() * px, 1)],
                         y=[round(jj.min() * px, 1), round(jj.max() * px, 1)]))
    lo = np.where(frame, lo, T)
    top = np.where(frame, hi - T, -T)
    full = frame & (lo <= 1e-3) & (top >= -1e-3)
    return dict(px=px, PX=PX, PY=PY, T=T, lo=lo, top=top, frame=frame, full=full, nx=s1.nx, ny=s1.ny,
                rapids=dict(file1=r1, file2=r2, file3=r3), lifted_out=sorted(gone, key=lambda g: -g['area_mm2']),
                foil=foil_rep)


# ---------------------------------------------------------------- where the leaf goes --------------------------------
def candidates(p, S):
    """Each corner, the leaf's long side along X or along Y, EDGE_IN in from both plate edges: does its whole footprint
    sit on full-thickness metal, and how far is it from the nearest metal that is not full thickness."""
    from scipy.ndimage import distance_transform_edt
    px, PX, PY, full = S['px'], S['PX'], S['PY'], S['full']
    dfull = distance_transform_edt(full, sampling=px)
    x0, y0, x1, y1 = p['bbox']
    out = []
    for corner in ('back-left', 'back-right', 'front-left', 'front-right'):
        for along in ('X', 'Y'):
            w, h = (x1 - x0, y1 - y0) if along == 'X' else (y1 - y0, x1 - x0)
            xa = EDGE_IN if 'left' in corner else PX - EDGE_IN - w
            ya = PY - EDGE_IN - h if 'back' in corner else EDGE_IN
            i0, i1 = int(math.ceil(xa / px - 1e-9)), int(math.floor((xa + w) / px + 1e-9))
            j0, j1 = int(math.ceil(ya / px - 1e-9)), int(math.floor((ya + h) / px + 1e-9))
            sub = full[i0:i1 + 1, j0:j1 + 1]
            fits = bool(sub.all())
            out.append(dict(corner=corner, long_side_along=along, turns='0 or 2' if along == 'X' else '1 or 3',
                            leaf_x=[round(xa, 2), round(xa + w, 2)], leaf_y=[round(ya, 2), round(ya + h, 2)],
                            share_on_full_metal=round(float(sub.mean()), 3), fits=fits,
                            least_gap_to_metal_not_full_mm=round(float(dfull[i0:i1 + 1, j0:j1 + 1].min()), 2) if fits else 0.0))
    return out


def place_leaf(p, k, xl, yt, T):
    """The leaf's STEP turned k quarter turns anticlockwise, its left edge at xl and its back edge at yt; the loops the
    outline needs (alu5_nc.place's, the same offsets)."""
    x0, y0, x1, y1 = p['bbox']
    cs = [ROT[k](*c) for c in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    tx, ty = xl - min(c[0] for c in cs), yt - max(c[1] for c in cs)
    f2 = lambda q, k=k, tx=tx, ty=ty: (ROT[k](q[0], q[1])[0] + tx, ROT[k](q[0], q[1])[1] + ty)
    m = lambda prims: A.mapped(prims, f2, 1)
    w = p['outline']
    p['f2'], p['turn'] = f2, k
    p['ch1'] = m(A.offset(w, R1 + A.STOCK))
    p['ch2'] = m(A.offset(w, R1 + A.STOCK + A.CHANNEL))
    p['chf'] = m(A.offset(w, R1))
    p['outline_prims'] = m(BP.wire_prims(w))
    p['outline_pts'] = A.sample(p['outline_prims'], 0.05)
    P = p['outline_pts']
    p['box'] = (float(P[:, 0].min()), float(P[:, 1].min()), float(P[:, 0].max()), float(P[:, 1].max()))
    c = P.mean(0)
    p['centre'] = (float(c[0]), float(c[1]))
    p['z_face'] = round(-(T - p['top']), 4)
    return p


# ---------------------------------------------------------------- the facing pocket ---------------------------------
def facing_plan(p, PY, T):
    """The pocket over the leaf and its channel: the leaf outline grown by the channel and the reviewed 0.5 margin
    (N.PAD + N.FACE_MARGIN: the wall 0.55 outside the channel's outer wall), open to the plate's left and back edges.
    Levels as the reviewed facing (one level up to 2.0, else 1.9 at most); rows FACE_AREA / depth apart. The wall's
    tool-centre line runs from the left edge's air along the front wall, round the corner and up the right wall into the
    air past y_far, the longest the plate may be; the rows start past it too, so the plate's length does not matter
    between y_short and y_far (review 2026-12-12). The first row's edge runs ROW_AIR past y_far, so it cuts nothing even with
    the Y zero that much forward (recheck 2026-12-12)."""
    xl, yf, xr, yt = p['box']
    depth = T - p['top']
    nlev = 1 if depth <= A.FACE_ONE_LEVEL + 1e-9 else int(math.ceil(depth / A.FACE_DZ - 1e-9))
    dl = depth / nlev
    step = min(A.FACE_STEP_MAX, round(A.FACE_AREA / dl, 3))
    levels = [round(-dl * (k + 1), 4) for k in range(nlev)]
    y_far = max(Y_FAR, PY + Y_REBUILD)
    xL, yB = -(R1 + AIR), y_far + R1 + AIR
    ys, xw = yf - RC, xr + RC
    slot = [BP.Prim('L', (xL, ys), (xr, ys)), BP.Prim('A', (xr, ys), (xw, yf), (xr, yf), True),
            BP.Prim('L', (xw, yf), (xw, yB))]
    rows, y = [], y_far + ROW_AIR + R1
    while True:
        rows.append(round(y, 4))
        if y - R1 <= ys + R1 + 1e-9:
            break
        y -= step
    xend = lambda y: xw if y >= yf else xr + math.sqrt(max(RC ** 2 - (yf - y) ** 2, 0.0))
    return dict(depth=depth, nlev=nlev, dl=dl, step=step, levels=levels, xL=xL, yB=yB, ys=ys, xw=xw, xr=xr, yf=yf,
                slot=slot, rows=rows, xend=xend, outer=(xw + R1, ys - R1), y_far=y_far, y_short=PY - Y_SHORT)


def keep_outs(F, PY):
    """How far the bit's edge reaches past the plate's left and back edges (the facing's turn-rounds and step-downs in the
    air go furthest), and the keep-outs the headers state: that reach plus the zero error the audits allow plus 0.05,
    rounded up to 0.1. The back keep-out is given from the front edge, which does not depend on the plate's length, and
    behind the back edge of the shortest plate the files are for (recheck 2026-12-12: it was for the built length only).
    The reaches the headers state are rounded up to 0.01. The front and right edges are never reached."""
    rx = -F['xL'] + R1
    ry = F['yB'] - PY + R1
    up = lambda v: math.ceil((v + ZERO_ERR + 0.05) * 10 - 1e-9) / 10
    up2 = lambda v: math.ceil(v * 100 - 1e-6) / 100
    ky = up(F['yB'] + R1)
    ro = 2 * R1 + A.STOCK + A.CHANNEL - EDGE_IN
    return dict(reach_x_edge=round(rx, 3), reach_y_edge=round(ry, 3), keep_x=up(rx), keep_y_from_front=ky,
                keep_y=round(ky - F['y_short'], 1), keep_y_for_plate=round(F['y_short'], 2), reach_y_from_front=up2(F['yB'] + R1),
                facing_z=F['levels'][-1], reach_outline_edge=round(ro, 3), reach_x_edge_up=up2(rx), reach_outline_edge_up=up2(ro))


def facing_op(g, F):
    """Each level: the wall as a slot, flat passes at most LEVEL apart at F_SLOT, stepping down only where the bit is
    off the plate (the slot's two ends); then rows along X at F_FACE from past the back edge forward, each taking one
    step, turning at the left in the air and at the right in the slot. Back to the slot's left end through what the
    level has cleared, and down to the next. Level 1's slot starts in the air at Z_RAMP0, as file 3's ring did: with Z0
    touched 0.5 low no pass takes more than LEVEL (review 2026-12-12)."""
    xL, ys = F['xL'], F['ys']
    slot = F['slot']
    back = [q.reversed() for q in reversed(slot)]
    g.comment('a. FACING POCKET to Z%.2f, the leaf top: %d levels of %.4f. Each level the pocket wall as a slot, passes of '
              'at most %.1f at F%d, stepping down only off the plate, level 1 from Z%.1f in the air, then %d rows %.3f '
              'apart along X at F%d, each one step, from past the back edge forward. Open at the left and back edges'
              % (F['levels'][-1], F['nlev'], F['dl'], A.LEVEL, A.F_SLOT, A.Z_RAMP0, len(F['rows']), F['step'], A.F_FACE))
    g.go_to(xL, ys)
    z_prev = A.Z_RAMP0
    for li, zl in enumerate(F['levels']):
        n = int(math.ceil((z_prev - zl) / A.LEVEL - 1e-9))
        n += n % 2                                    # an even number: every pass back at the left end, off the plate
        dz = (z_prev - zl) / n
        g.comment('facing level %d of %d, Z%.4f: the wall slot from Z%.4f, %d passes of %.4f at F%d, then %d rows at F%d'
                  % (li + 1, F['nlev'], zl, z_prev, n, dz, A.F_SLOT, len(F['rows']), A.F_FACE))
        for i in range(n):
            z = round(z_prev - dz * (i + 1), 4)
            g.line(z=z, f=A.F_DOWN)
            g.path(slot if i % 2 == 0 else back, z, z, A.F_SLOT)
        g.line(xL, F['rows'][0], f=A.F_FACE)
        for k, y in enumerate(F['rows']):
            if k:
                g.line(F['xend'](y) if k % 2 else xL, y)
            g.line(xL if k % 2 else F['xend'](y), y)
        g.line(xL, ys)
        z_prev = zl
    g.rapid(z=A.Z_TRAV)


# ---------------------------------------------------------------- the programs ----------------------------------------
def lead_in(g, p0, t, spindle=None):
    """Onto a finishing lap at p0, whose direction there is t, along a quarter arc of LEAD_R from the cleared side, at
    LEAD_F. The laps climb, so the wall is on the right of t and the cleared side on its left. The arc ends tangent to
    the lap, so the bit's engagement grows from nothing to the lap's own instead of a straight move into the wall at
    F1200 (review 2026-12-12). The move to the arc's start is in cleared space, at F_FIN. spindle: the speed is changed
    there, clear of every wall, not where the roughing left the bit against one (recheck 2026-12-12). Returns the arc's
    start."""
    m = (-t[1], t[0])
    c = (p0[0] + LEAD_R * m[0], p0[1] + LEAD_R * m[1])
    s = (c[0] - LEAD_R * t[0], c[1] - LEAD_R * t[1])
    g.line(s[0], s[1], f=A.F_FIN)
    if spindle is not None:
        g.spindle(spindle)
    g.arc(BP.Prim('A', s, p0, c, True), g.pos[2], LEAD_F)
    return s


def start_tangent(q):
    """The direction of a prim at its start."""
    if q.kind == 'L':
        n = q.length()
        return ((q.p1[0] - q.p0[0]) / n, (q.p1[1] - q.p0[1]) / n)
    ux, uy = (q.p0[0] - q.c[0]) / q.radius(), (q.p0[1] - q.c[1]) / q.radius()
    return (-uy, ux) if q.ccw else (uy, -ux)


def window_pocket(g, c, d, z_top, z_bot, title):
    """alu5_lib.pocket_bore, move for move, but the finishing lap entered along lead_in() instead of straight out to the
    wall, and the finishing speed set at the lead-in's start instead of at the roughed wall. prove_ops() checks that
    nothing else differs."""
    x, y = c
    r_fin = d / 2 - R1
    r_rough = r_fin - A.STOCK
    r0 = min(0.8, r_rough)
    rs = [r for r in np.arange(r0, r_rough, A.POCKET_STEP)[1:] if r < r_rough - 0.3] + [r_rough]
    assert math.hypot(r_fin - LEAD_R, LEAD_R) < r_rough - 0.1, 'the lead-in would start outside the roughed window'
    g.comment(title)
    g.go_to(x + r0, y)
    g.line(z=z_top + A.Z_RAMP0, f=A.F_DOWN)
    z = z_top + A.Z_RAMP0
    for zl in A.levels(z_top, z_bot, A.LEVEL):
        g.line(x + r0, y, f=A.F_SLOT)
        full = BP.Prim('A', (x + r0, y), (x + r0, y), (x, y), True)
        first = True
        while z > zl + 1e-9:
            z = max(zl, z - A.HELIX_PITCH * 2)
            g.arc(full, z, A.F_HELIX if first else None)
            first = False
        g.arc(full, zl, A.F_SLOT)
        for r in rs:
            g.line(x + r, y, f=A.F_SLOT)
            g.arc(BP.Prim('A', (x + r, y), (x + r, y), (x, y), True), zl)
        z = zl
    g.comment('finishing lap, full depth, climb, F%d, %d rpm, entered along a %.1f arc at F%d' % (A.F_FIN, A.S_FIN, LEAD_R,
                                                                                                 LEAD_F))
    lead_in(g, (x + r_fin, y), (0.0, 1.0), spindle=A.S_FIN)
    g.arc(BP.Prim('A', (x + r_fin, y), (x + r_fin, y), (x, y), True), z_bot, A.F_FIN)
    g.line(x + r_rough, y)
    g.line(x, y)
    g.rapid(z=A.Z_TRAV)
    g.spindle(A.S_CUT)


def outline_op(g, p, z_skin, z_thru, T):
    """The outline: alu5_lib.outline_channels for the one leaf, its channel move for move (prove_ops), with the reviews'
    changes (2026-12-12). The finishing lap enters along lead_in(). The freeing laps run at the finished size, each from
    the lap's start at the front-left: down on the arc round the leaf's front-left corner (free_split), then flat round
    the left side, the back, the right and the front. The ramps go at most FREE_DZ a lap down to FREE_SKIN over the
    plate underside, so the leaf stays joined by that much skin all round; the last lap goes down on the arc to
    THRU_UNDER into the tape and flat round the rest, so the leaf comes free at its end, where the skin ahead of the bit
    runs out, for any error up to FREE_SKIN (recheck 2026-12-12: the ramps used to reach the underside and left the skin
    thinnest just where the last lap ended, so 0.03 of error freed the leaf 22 early). No lap steps down into metal:
    each starts where the one before ended, at its depth. Returns the number of freeing laps."""
    here = g.pos[:2] if g.pos is not None and g.pos[0] is not None else (0.0, 0.0)
    r1 = A.oriented(p['ch1'], False, here)
    r2 = A.oriented(p['ch2'], False, r1[0].p0)
    fp = A.oriented(p['chf'], False, r1[0].p0)
    g.comment('%s - outline channel, 4.4 wide, to Z%.2f, %.1f over the bed, %.1f a lap, F%d, %.2f left'
              % (p['name'], z_skin, A.SKIN, A.LEVEL, A.F_SLOT, A.STOCK))
    zs = p['z_face']
    g.go_to(*r1[0].p0)
    g.line(z=zs + A.Z_RAMP0, f=A.F_DOWN)
    z = zs + A.Z_RAMP0
    for zl in A.levels(zs, z_skin, A.LEVEL):
        g.path(r1, z, zl, A.F_SLOT)
        g.path(r1, zl, zl, A.F_SLOT)
        g.line(*r2[0].p0, f=A.F_SLOT)
        g.path(r2, zl, zl, A.F_SLOT)
        g.line(*r1[0].p0, f=A.F_SLOT)
        z = zl
    g.rapid(z=A.Z_TRAV)
    g.comment('%s - outline finishing lap down to Z%.2f, climb, F%d, %d rpm, while the skin still holds it, entered along '
              'a %.1f arc at F%d' % (p['name'], z_skin, A.F_FIN, A.S_FIN, LEAD_R, LEAD_F))
    g.spindle(A.S_FIN)
    g.go_to(*r1[0].p0)
    g.line(z=z_skin, f=A.F_DOWN)
    lead_in(g, fp[0].p0, start_tangent(fp[0]))
    g.path(fp, z_skin, z_skin, A.F_FIN)
    g.line(*r1[0].p0, f=A.F_FIN)
    g.rapid(z=A.Z_TRAV)
    g.spindle(A.S_CUT)
    down, flat = free_split(p, fp)
    zs = A.levels(z_skin, -T + FREE_SKIN, A.FREE_DZ) + [z_thru]
    n = len(zs)
    z = z_skin
    for k, zl in enumerate(zs):
        if k < n - 1:
            g.comment('Freeing lap %d of %d - at the finished size, down on the front-left corner arc from Z%.2f to Z%.2f, '
                      'then flat round the rest, %.2f of metal, F%d' % (k + 1, n, z, zl, z - zl, A.F_SLOT))
        else:
            g.comment('Freeing lap %d of %d - the last, at the finished size: down on the front-left corner arc from Z%.2f to '
                      'Z%.2f, %.2f into the tape, then flat round the rest, F%d. It takes the %.2f of skin the laps before '
                      'left. THE LEAF COMES FREE AT THE END OF THIS LAP, then the bit steps off'
                      % (k + 1, n, z, zl, A.THRU_UNDER, A.F_SLOT, FREE_SKIN))
        g.go_to(*r1[0].p0)
        g.line(z=z, f=A.F_DOWN)
        g.line(*fp[0].p0, f=A.F_SLOT)
        g.path(down, z, zl, A.F_SLOT)
        g.path(flat, zl, zl, A.F_SLOT)
        g.line(*r1[0].p0, f=A.F_SLOT)
        g.rapid(z=A.Z_TRAV)
        z = zl
    return n


def free_split(p, fp):
    """The freeing lap split: its first prim, the arc round the leaf's front-left corner, where each lap goes down, and
    the rest, flat. The arc's sweep on the plate is all within the bit's reach of the lap's end (the arc's start) or of
    the flat left side after it, so the last lap's way down leaves no skin on the leaf: it is cut through again, at the
    full depth, when the lap ends there or runs on up the left side (a longer way down, along the left side, left a flap
    of skin on the leaf's edge; the checks look for one: outline_not_through_cells)."""
    q = fp[0]
    xl, yf = p['box'][0], p['box'][1]
    pts = A.sample([q], 0.05)
    assert q.kind == 'A' and len(fp) > 1 and float(pts[:, 0].max()) <= xl + 1e-6 and float(pts[:, 1].max()) <= yf + 1e-6, \
        'the freeing laps must start on the arc round the leaf front-left corner'
    assert q.length() >= 2.0 and (A.THRU_UNDER + FREE_SKIN) / q.length() <= A.RAMP_SLOPE, 'too short a way down'
    return fp[:1], fp[1:]


def prove_ops(p, T, z_skin, z_thru):
    """The window and the outline channel against alu5_lib's own pocket_bore and outline_channels, generated with the
    same arguments and compared line for line up to the freeing laps, the spindle speed lines apart (they must be the same
    speeds in the same order; here the window's finishing speed is set off the wall). Only the finishing laps' comment and
    their entry may differ: the library's one straight move out to the wall is here the lead-in's line and arc, and the lap's first
    move, which now sets F_FIN again after the arc's LEAD_F. The freeing laps are new; the checks simulate them. Raises if
    anything else differs."""
    import difflib
    out = {}
    w = p['windows'][0]
    c = p['f2'](w['c'])
    runs = dict(window=(lambda g: A.pocket_bore(g, c, w['d'], p['z_face'], z_thru, 'window'),
                        lambda g: window_pocket(g, c, w['d'], p['z_face'], z_thru, 'window')),
                outline=(lambda g: A.outline_channels(g, [p], None, z_skin, z_thru),
                         lambda g: outline_op(g, p, z_skin, z_thru, T)))
    for name, fs in runs.items():
        ls = []
        spin = []
        for f in fs:
            g = BP.G()
            g.tool(1, A.S_CUT, 'T1')
            f(g)
            cut = next((i for i, l in enumerate(g.lines) if l.startswith('(Freeing')), len(g.lines))
            spin.append([l for l in g.lines[:cut] if re.match(r'S\d+ M3$', l)])
            ls.append([l for l in g.lines[:cut] if not re.match(r'S\d+ M3$', l)])
        assert spin[0] == spin[1], '%s: the spindle speeds differ from alu5_lib: %s' % (name, spin)
        sm = difflib.SequenceMatcher(a=ls[0], b=ls[1], autojunk=False)
        diffs = [(ls[0][i1:i2], ls[1][j1:j2]) for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag != 'equal']
        old = [l for a, b in diffs for l in a]
        new = [l for a, b in diffs for l in b]
        sfx = ' F%d' % A.F_FIN
        refed = [l for l in new if l.endswith(sfx) and l[:-len(sfx)] in old]
        old_ = [l for l in old if l + sfx not in refed]
        new_ = [l for l in new if l not in refed]
        kinds = lambda q: sorted(l.split(' ')[0] if not l.startswith('(') else '(' for l in q)
        assert len(refed) <= 1 and kinds(old_) == ['(', 'G1'] and kinds(new_) == ['(', 'G1', 'G3'], \
            '%s differs from alu5_lib beyond the finishing entry: %s' % (name, diffs)
        out[name] = dict(lines_compared=len(ls[1]), identical_but=dict(alu5_lib=old, here=new),
                         spindle_lines_compared_apart=dict(the_same=spin[1], where='here the finishing speed is set at the '
                                                           'lead-in start, off the wall; the speed-change check judges it'))
    return out


def holes_op(g, p, T, bore_d):
    """The leaves job's holes block (alu5_nc.build_one_sided), for the one leaf; the window's finishing lap entered along
    an arc (window_pocket)."""
    zf, z_thru, f2 = p['z_face'], -(T + A.THRU_UNDER), p['f2']
    for b in p['bores']:
        g.comment('b. %s - sleeve bore %.2f through: T1 helix r %.4f, %.2f a turn at F%d, a full turn at the bottom, '
                  'pecked every %.1f, then a spring pass' % (p['name'], bore_d, (bore_d - 2 * R1) / 2, A.HELIX_PITCH,
                                                              A.F_HELIX, A.PECK))
        A.helix(g, f2(b['c']), bore_d, zf + 0.2, z_thru, spring=True)
    for w in p['windows']:
        window_pocket(g, f2(w['c']), w['d'], zf, z_thru, 'c. %s - window %.1f through, cleared as a pocket, no slug: %.1f a '
                      'level, circles %.1f apart, F%d' % (p['name'], w['d'], A.LEVEL, A.POCKET_STEP, A.F_SLOT))
    hs = sorted(p['holes'], key=lambda h: f2(h['c'])[1])
    g.comment('d. %s - %d x 3.4 through: T1 helix r %.4f, %.2f a turn at F%d, pecked: out to 1.0 over the face every %.1f '
              'for the air blast, a full turn at the bottom' % (p['name'], len(hs), (3.4 - 2 * R1) / 2, A.HELIX_PITCH,
                                                                 A.F_HELIX, A.PECK))
    for h in hs:
        A.helix(g, f2(h['c']), h['d'], zf + 0.2, z_thru)


def csk_op(g, p):
    passes = []
    for h in sorted(p['holes'], key=lambda h: p['f2'](h['c'])[1]):
        passes = A.countersink(g, p['f2'](h['c']), h['csk_r'], h['csk_depth'], p['z_face'],
                               'e. %s - countersink %.1f at the face, T3 circles at F%d' % (p['name'], 2 * h['csk_r'], A.F_T3))
    return passes


def touch_spot(S, P):
    """The Z touch-off spot: an integer X Y on uncut rear face, TOUCH_CLEAR or more from every cut (on either face, the
    lifted-out parts and the new pocket) and from the plate's edges; of those, the one nearest the leaf. Then a second,
    the nearest such spot TOUCH_ALT or more from the first, for when the first shows a clamp toe's dent or a burr; and
    the nearest outside the clamp bands, for the record. Each says whether it lies where the clamps of files 1-3 pressed,
    within CLAMP_FRONT of the front edge or CLAMP_BACK of the back edge (README "Holding")."""
    from scipy.ndimage import distance_transform_edt
    px = S['px']
    clear = S['full'] & ~P['pocket_mask']
    d = distance_transform_edt(clear, sampling=px)
    X, Y = np.meshgrid(np.arange(S['nx']) * px, np.arange(S['ny']) * px, indexing='ij')
    d = np.minimum(d, np.minimum(np.minimum(X, S['PX'] - X), np.minimum(Y, S['PY'] - Y)))
    cx, cy = P['leaf'].get('centre')
    ok = []
    for x in range(1, int(S['PX'])):
        for y in range(1, int(S['PY'])):
            i, j = int(round(x / px)), int(round(y / px))
            if d[i, j] >= TOUCH_CLEAR - 1e-9:
                ok.append((math.hypot(x - cx, y - cy), -float(d[i, j]), x, y))
    assert ok, 'no uncut spot %.0f clear of every cut' % TOUCH_CLEAR
    ok.sort()
    alt = [q for q in ok if math.hypot(q[2] - ok[0][2], q[3] - ok[0][3]) >= TOUCH_ALT - 1e-9]
    assert alt, 'no second touch-off spot %.0f from the first' % TOUCH_ALT
    band = lambda y: y <= CLAMP_FRONT + 1e-9 or y >= S['PY'] - CLAMP_BACK - 1e-9
    outside = [q for q in ok if not band(q[3])]
    spot = lambda q: dict(at=[q[2], q[3]], clear_mm=round(-q[1], 2), from_the_leaf_centre_mm=round(q[0], 1),
                          where_the_clamps_of_files_1_to_3_pressed=bool(band(q[3])))
    return spot(ok[0]), spot(alt[0]), (spot(outside[0]) if outside else None)


def pocket_mask(S, F):
    """Cells inside the facing pocket's outer wall (or off it towards the open edges)."""
    px = S['px']
    X, Y = np.meshgrid(np.arange(S['nx']) * px, np.arange(S['ny']) * px, indexing='ij')
    xr, yf = F['xr'], F['yf']
    r = RC + R1
    return (X <= F['xw'] + R1) & (Y >= F['ys'] - R1) & ((X <= xr) | (Y >= yf) | (np.hypot(X - xr, Y - yf) <= r))


def headers(P, which):
    p, F, T, PX, PY = P['leaf'], P['F'], P['T'], P['PX'], P['PY']
    xl, yf, xr, yt = p['box']
    tx, ty = P['touch']
    ta = P['touch_alt']['at']
    K = P['keep']
    zf, z_thru, z_skin = p['z_face'], -(T + A.THRU_UNDER), -(T - A.SKIN)
    bc = p['f2'](p['bores'][0]['c'])
    wc = p['f2'](p['windows'][0]['c'])
    part = ('PARTS - THE LEFT WING LEAF, leaf_alu_L.step, 41 x 16 x %.2f 6061, in the plate BACK-LEFT CORNER, %s: X%.2f to '
            'X%.2f, Y%.2f to Y%.2f, the sleeve bore at X%.2f Y%.2f, the window at X%.2f Y%.2f. Its underside is the plate '
            'front face, on the tape. Its top is the faced floor at Z%.2f, and the countersinks are on it'
            % (p['top'], 'not turned' if p['turn'] == 0 else 'turned %d quarter turns' % p['turn'], xl, xr, yf, yt,
               bc[0], bc[1], wc[0], wc[1], zf))
    first = ('BEFORE RUNNING: look at the back-left corner. X0 to X%.0f, Y%.0f to the back edge must be whole and flat, '
             'with nothing standing on it, and the plate still stuck down on its tape'
             % (P['whole'][0][1], P['whole'][1][0]))
    alt = ''
    if P['touch_info']['where_the_clamps_of_files_1_to_3_pressed']:
        alt = (' File 3 back clamps pressed along this edge: wipe the spot and feel it. If a toe dent or a burr is there, '
               'touch off at X%d Y%d instead, also uncut and %.0f clear' % (ta[0], ta[1], TOUCH_CLEAR))
    zero = ('ZERO: X0 Y0 = THE PLATE FRONT-LEFT CORNER AS IT LIES, rear face up, the same corner and zero as file 3: if the '
            'plate has not moved, keep that XY zero. Z0 = THE REAR FACE, now up. TOUCH OFF Z AT X%d Y%d: uncut rear face, '
            'nothing cut under it, %.0f or more from every cut and edge.%s' % (tx, ty, TOUCH_CLEAR, alt))
    where = (', along the left edge, X0 to X%.0f, which is whole from front to back' % P['measure_strip']) \
        if P.get('measure_strip') else ''
    measure = ('MEASURE FIRST: BUILT FOR A PLATE %.2f THICK AND %.2f WIDE IN X. The thickness sets the leaf thickness: if it '
               'is off by more than %.2f, rebuild with leaf_nc.py --plate-t T. The length front to back was never measured: '
               'check with a rule that it is %.1f to %.1f%s. These files are right for any length in that range, as the '
               'checks simulate. Outside it, rebuild with --plate-y Y'
               % (T, PX, T_REBUILD, P['py_range'][0], P['py_range'][1], where))
    hold = ('HOLDING: TAPE ONLY, NO CLAMPS. The plate stays on the tape file 3 left it on, pressed down hard. Take every clamp '
            'off, FILE 3 BACK CLAMPS TOO, WITH THEIR STUDS AND STEP BLOCKS: the bit runs to Y%.2f, behind the back edge. '
            'Nothing may sit on the plate. THE L BRACKET: the bit runs up to %.2f past the plate LEFT edge down to Z%.2f in '
            'the facing, and %.2f past it down to the bed in the outline, so if the plate left edge is against the L bracket, '
            'or the bracket is within %.1f of it, UNBOLT THE BRACKET AND TAKE IT AWAY BEFORE RUNNING, without moving the '
            'plate. Nothing else may stand within %.1f of the left edge, or within Y%.1f of the front edge, that is %.1f '
            'behind the back edge of a %.1f plate, higher than the plate underside. The front and right edges are not '
            'reached. These figures allow for the XY zero being %.1f off'
            % (K['reach_y_from_front'], K['reach_x_edge_up'], K['facing_z'], K['reach_outline_edge_up'], K['keep_x'],
               K['keep_x'], K['keep_y_from_front'], K['keep_y'], K['keep_y_for_plate'], ZERO_ERR))
    cuts = ('THE CUTS: the facing pocket from the left edge to X%.2f and from Y%.2f to the back edge, to Z%.2f, open at the '
            'left and back edges: the bit centre runs to X%.2f and up to Y%.2f, past any back edge up to Y%.1f. Its '
            'front-right corner meets the ring file 3 left round the cap hole. Holes and outline through to Z%.2f'
            % (F['xw'] + R1, F['ys'] - R1, zf, F['xL'], F['yB'], F['y_far'], z_thru))
    after_csk = ('the countersinks break out %.1f through the long edges and leave a knife edge there: break it with a file. '
                 'LEAF COUNTERSINKS: T3 is 0.1 short at the bottom of each, its cone being 1.54 and they 1.7 deep, so a '
                 'screw head can stand 0.1 proud: if that matters, open them by hand with a 90 deg countersink'
                 % (max(h['csk_r'] - min(abs(p['f2'](h['c'])[1] - yf), abs(yt - p['f2'](h['c'])[1]),
                                         abs(p['f2'](h['c'])[0] - xl), abs(xr - p['f2'](h['c'])[0])) for h in p['holes'])))
    stuck = ('IF THE LEAF DOES NOT LIFT, do not lever it: a skin is left in the bottom of the freeing slot, from a plate '
             'thicker than built or Z0 touched high. Score it through along the slot with a sharp knife, then lift')
    after = ('AFTER: lift the leaf off the tape. ' + stuck + '. Deburr every edge and the hole mouths. ' + after_csk[0].upper()
             + after_csk[1:] + '. The frame is scrap')
    facing_order = ('a. the facing pocket, %d levels of %.4f: each level the wall as a slot, passes of %.1f at most at F%d, '
                    'level 1 from Z%.1f in the air, stepping down only off the plate, then %d rows %.3f apart along X at '
                    'F%d from past the back edge forward' % (F['nlev'], F['dl'], A.LEVEL, A.F_SLOT, A.Z_RAMP0,
                                                             len(F['rows']), F['step'], A.F_FACE))
    ramp_dz = -(T - A.SKIN) - A.levels(-(T - A.SKIN), -T + FREE_SKIN, A.FREE_DZ)[0]
    free_order = ('%d freeing laps at the finished size, each going down on the arc round the leaf front-left corner, then '
                  'flat round the rest: %d of %.2f down to Z%.2f, %.2f over the plate underside, so the leaf stays joined '
                  'all round, then the last down to Z%.2f, %.2f into the tape. THE LEAF COMES FREE AT THE END OF THE LAST '
                  'LAP, then the bit steps off. A plate up to %.2f thinner, or Z0 up to %.2f low, still holds it till then. '
                  'More than that and it comes free a lap early, the bit running on round it: watch the freeing laps and '
                  'feed hold if the leaf moves'
                  % (P['n_free'], P['n_free'] - 1, ramp_dz, -T + FREE_SKIN, FREE_SKIN, z_thru, A.THRU_UNDER,
                     max(FREE_BAND), max(FREE_BAND)))
    if which == 'A':
        return [
            'WING LEFT LEAF from the rest of the 100 x 100 x %.2f plate - FILE 4A of 4A, 4B - THE PLATE REAR FACE UP, where '
            'file 3 left it - FACING POCKET, SLEEVE BORE, WINDOW, 3 HOLES, COUNTERSINKS - NOTHING IS FREED HERE: the '
            'outline is file 4B' % T,
            first, part, zero, measure, hold, cuts,
            'ORDER: T1 - ' + facing_order + ' - b. the %.1f sleeve bore, pecked helix and a spring pass - c. the 12.4 '
            'window, cleared as a pocket, no slug, its finishing lap entered along an arc - d. the three 3.4 holes, pecked '
            'helices. T3 - e. the three countersinks, 6.8 at the face' % P['bore'],
            'TOOLS: T1 Makera single-flute O-flute 3.175 x 12, then T3 90 deg chamfer 3.175: 2 tool loads. THE MACHINE '
            'STOPS AT THE TOOL CHANGE TO T3',
            'TIME: TIME_PLACEHOLDER',
            LUBE + '. Blow the chips out of the pocket between levels if they pack',
            'AFTER THIS FILE, BEFORE 4B: blow the chips out and push a 4 x 0.45 brass sleeve into the bore. It must turn '
            'freely. Then TAKE THE SLEEVE OUT AGAIN. If it did not turn freely, run file 4A2 on the same zero, try the '
            'sleeve again and take it out. Then run 4B. README: hardware/cnc/plate10_100x100/README.md, File 4']
    if which == 'ALL':
        return [
            'WING LEFT LEAF from the rest of the 100 x 100 x %.2f plate - FILE 4, ALL IN ONE, the side as one program: 4A then '
            '4B, the same moves in the same order - THE PLATE REAR FACE UP, where file 3 left it - FACING POCKET, SLEEVE BORE, '
            'WINDOW, 3 HOLES, COUNTERSINKS, THEN THE OUTLINE LAST - TOOLS T1, T3, T1: 3 tool loads' % T,
            first, part, zero, measure,
            hold + '. At the end the tape is all that holds the leaf: about %.0f mm2 of its underside' % P['tape_leaf'],
            cuts,
            'ORDER: T1 - ' + facing_order + ' - b. the %.1f sleeve bore - c. the 12.4 window, no slug, its finishing lap '
            'entered along an arc - d. the three 3.4 holes. T3 - e. the countersinks. T1 again - f. the outline channel to '
            '%.1f over the bed, the finishing lap entered along an arc, then ' % (P['bore'], A.SKIN) + free_order,
            'AT THE TOOL CHANGE BACK TO T1, before the outline: blow the chips out and push a 4 x 0.45 brass sleeve into the '
            'bore. It must turn freely. Then TAKE THE SLEEVE OUT AGAIN. If it turned freely, load T1 and carry on. If not, '
            'stop here, run file 4A2 on the same zero, try the sleeve again and take it out, then run file 4B',
            'TOOLS: T1 Makera single-flute O-flute 3.175 x 12, T3 90 deg chamfer 3.175, then T1 again: THE MACHINE STOPS AT '
            'EACH TOOL CHANGE',
            'TIME: TIME_PLACEHOLDER', LUBE + '. Blow the chips out of the pocket between levels if they pack', after]
    if which == 'A2':
        return [
            'WING LEFT LEAF on the 100 x 100 x %.2f plate - FILE 4A2, OPTIONAL - ONLY IF THE BRASS SLEEVE DOES NOT TURN '
            'FREELY IN ITS BORE AFTER FILE 4A - TAKE THE SLEEVE OUT OF THE BORE BEFORE RUNNING THIS: the helix would cut '
            'it - opens the sleeve bore to %.2f - THE PLATE REAR FACE UP, SAME SETUP AND ZERO AS 4A' % (T, P['bore'] + 0.04),
            part, zero, measure, hold,
            'ORDER: T1 helix round the bore at %.2f, from 0.2 over the faced floor to Z%.2f, then a spring pass. Try the '
            'sleeve again, take it out, then run 4B' % (P['bore'] + 0.04, z_thru),
            'TOOLS: T1 Makera single-flute O-flute 3.175 x 12: 1 tool load',
            'TIME: TIME_PLACEHOLDER', LUBE, 'AFTER: file 4B']
    return [
        'WING LEFT LEAF on the 100 x 100 x %.2f plate - FILE 4B of 4A, 4B - THE OUTLINE, LAST: the leaf is free when it '
        'ends - THE PLATE REAR FACE UP, SAME SETUP AND ZERO AS 4A' % T,
        first, part, zero, measure,
        hold + '. At the end the tape is all that holds the leaf: about %.0f mm2 of its underside' % P['tape_leaf'],
        'THE CUTS: the outline channel round the leaf from the faced floor Z%.2f to Z%.2f, %.1f over the bed, partly off the '
        'plate at the left and back, then the freeing laps to Z%.2f, %.2f into the tape' % (zf, z_skin, A.SKIN, z_thru,
                                                                                          A.THRU_UNDER),
        'ORDER: T1 cuts the outline channel %.1f wide, %.1f a lap, down to %.1f over the bed, and finishes the leaf wall '
        'while that skin holds it, entering along an arc, then ' % (2 * R1 + A.CHANNEL, A.LEVEL, A.SKIN) + free_order,
        'TOOLS: T1 Makera single-flute O-flute 3.175 x 12: 1 tool load',
        'TIME: TIME_PLACEHOLDER', LUBE, after]


def fix_time(path):
    """alu5_nc.fix_time's words, without its semicolon; the lines wrapped again."""
    mins, n = A.time_of(path)
    txt = open(path).read().replace('TIME_PLACEHOLDER', 'about %.0f min of cutting plus %d tool change%s, about %.0f min in '
                                    'all by the estimator, block1 nc_time.py. The Carvera own figure runs longer'
                                    % (mins, n, '' if n == 1 else 's', mins + n))
    open(path, 'w').write('\n'.join(wrap_lines(txt.splitlines())) + '\n')
    return round(mins, 1), n


def wrap_lines(lines):
    """Every comment line longer than LINE_MAX split at spaces into plain comment lines that each fit, the later ones
    starting '... ' (recheck 2026-12-12: the headers ran to 750 characters)."""
    out = []
    for l in lines:
        if len(l) <= LINE_MAX or not (l.startswith('(') and l.endswith(')') and PLAIN.match(l)):
            out.append(l)
            continue
        cur, first = '', True
        for w in l[1:-1].split(' '):
            pre = '' if first else '... '
            if cur and len(pre) + len(cur) + len(w) + 3 > LINE_MAX:
                out.append('(%s%s)' % (pre, cur))
                cur, first = w, False
            else:
                cur = w if not cur else cur + ' ' + w
        out.append('(%s%s)' % ('' if first else '... ', cur))
    assert all(len(l) <= LINE_MAX for l in out if l.startswith('(')), 'a word too long to wrap'
    return out


def header_text(lines, key=None):
    """The header's words with its wrapped lines joined: the paragraph that starts '(KEY', or with key None every comment
    line before the code starts."""
    out, on = [], key is None
    for l in lines:
        if l == 'G90 G94':
            break
        if key is not None and l.startswith('(' + key):
            on = True
            out.append(l[1:-1])
        elif on and l.startswith('(... '):
            out.append(l[5:-1])
        elif on and key is None and l.startswith('('):
            out.append(l[1:-1])
        elif on:
            break
    return ' '.join(out)


def prove_joined(path, a, b):
    """Read the all-in-one back: its moves are 4A's then 4B's, word for word (G, X, Y, Z, I, J and the feed of every
    cutting move), and its other code lines are theirs."""
    from ncgeom import moves as nc_moves
    ls = open(path).read().splitlines()
    new = ls[ls.index('G21') + 1:]
    m0 = [m for m in nc_moves(a)] + [m for m in nc_moves(b)]
    m1 = list(nc_moves(new[:len(a)])) + list(nc_moves(new[len(a):]))
    full = list(nc_moves(new))
    assert len(m0) == len(m1) == len(full), (len(m0), len(m1), len(full))
    for u, v, w in zip(m0, m1, full):
        same = all(a_ is None or a_ == b_ for a_, b_ in zip(u[4:9], w[4:9]))   # None: 4B's first Z move, no X Y yet
        assert u[0] == w[0] and same and (u[0] == 0 or u[9] == w[9]), (u, w)
    plain = lambda q: [C.code_of(l) for l in q if C.code_of(l) and not re.search(r'[XYZIJ]', C.code_of(l))]
    assert plain(a) + plain(b) + ['G28', 'M30'] == plain(new), 'the all-in-one code lines differ'
    return dict(moves=len(full), same_as='4A then 4B, move for move, feeds included', code_lines_match=True)


def finish_file(g, path, PX, PY, z_bottom):
    g.lines = wrap_lines(g.lines) + ['G28', 'M30']
    H.Z_BOTTOM = z_bottom - 0.05
    H.check_travel(g.lines, os.path.basename(path), PX, PY)
    open(path, 'w').write('\n'.join(g.lines) + '\n')


def whole_box(S, F):
    """The back-left box that must be whole and flat before file 4 runs, for the headers and README: from the left edge
    to the pocket's right wall, and from just behind where the cap's ring reaches to the back edge. Also where the ring
    reaches into the pocket's box (that much is expected not to be whole)."""
    px = S['px']
    X, Y = np.meshgrid(np.arange(S['nx']) * px, np.arange(S['ny']) * px, indexing='ij')
    nf = (X <= F['xw'] + R1) & (Y >= F['ys'] - R1) & ~S['full']
    x1 = float(math.floor(F['xw'] + R1))
    y0 = float(math.ceil(float(Y[nf].max()) + px)) if nf.any() else float(math.floor(F['ys'] - R1))
    assert S['full'][(X <= x1) & (Y >= y0)].all()
    ring = dict(x=[round(float(X[nf].min()), 2), round(float(X[nf].max()), 2)],
                y=[round(float(Y[nf].min()), 2), round(float(Y[nf].max()), 2)], area_mm2=round(float(nf.sum()) * px * px, 1)) \
        if nf.any() else None
    return ((0.0, x1), (y0, S['PY'])), ring


def build(PX, PY, T, bore_d, stage):
    S = real_state(PX, PY, T)
    p = A.load('leaf', 'L')
    pr = BP.wire_prims(p['outline'])
    x0, y0, x1, y1 = p['bbox']
    assert len(pr) == 4 and all(q.kind == 'L' for q in pr) and abs(abs(BP.signed_area(pr)) - (x1 - x0) * (y1 - y0)) < 1e-6, \
        'the leaf outline is not a plain rectangle: the facing pocket here is written for one'
    cand = candidates(p, S)
    ok = [c for c in cand if c['fits']]
    assert ok, 'the leaf fits in no corner on full-thickness metal: %s' % cand
    best = max(ok, key=lambda c: (c['least_gap_to_metal_not_full_mm'], c['corner'] == 'back-left', c['long_side_along'] == 'X'))
    assert best['corner'] == 'back-left' and best['long_side_along'] == 'X', \
        'the best corner is %s, long side along %s: the facing pocket here is written for the back-left, along X' % (
            best['corner'], best['long_side_along'])
    p = place_leaf(p, 0, EDGE_IN, PY - EDGE_IN, T)
    F = facing_plan(p, PY, T)
    P = dict(S=S, leaf=p, F=F, PX=PX, PY=PY, T=T, bore=bore_d, candidates=cand, chosen=best)
    P['keep'] = keep_outs(F, PY)
    P['py_range'] = [round(F['y_short'], 2), round(F['y_far'], 2)]
    P['pocket_mask'] = pocket_mask(S, F)
    P['touch_info'], P['touch_alt'], P['touch_outside_bands'] = touch_spot(S, P)
    P['touch'], P['touch_clear'] = tuple(P['touch_info']['at']), P['touch_info']['clear_mm']
    P['whole'], P['ring'] = whole_box(S, F)
    leaf_area = abs(BP.signed_area(p['outline_prims'])) - sum(math.pi * (q['d'] / 2) ** 2 for q in p['holes'] + p['bores'] +
                                                              p['windows'])
    P['tape_leaf'] = leaf_area
    z_thru, z_skin = -(T + A.THRU_UNDER), -(T - A.SKIN)
    P['n_free'] = len(A.levels(z_skin, -T + FREE_SKIN, A.FREE_DZ)) + 1
    Xs = np.arange(S['nx']) * S['px']
    P['measure_strip'] = next((w for w in (4.0, 3.0, 2.0) if S['full'][Xs <= w + 1e-9, :].all()), None)
    P['proof_ops'] = prove_ops(p, T, z_skin, z_thru)
    H.TRAVEL_PAST_Y = max(H.TRAVEL_PAST_Y, round(F['yB'] - PY + 0.05, 3))    # the facing runs past y_far, not PY
    os.makedirs(stage, exist_ok=True)
    files = {}
    # ---- 4A
    g = BP.G()
    g.lines = N.header(headers(P, 'A'))
    g.tool(1, A.S_CUT, 'T1 - Makera single-flute O-flute 3.175 x 12, aluminium: the facing pocket, the bore, window and holes')
    g.add('(=== a. FACING POCKET to the leaf top, Z%.2f)' % p['z_face'])
    facing_op(g, F)
    g.add('(=== b, c, d. THE SLEEVE BORE, THE WINDOW, THE 3.4 HOLES)')
    holes_op(g, p, T, bore_d)
    g.end_tool()
    g.tool(3, A.S_CUT, 'T3 - 90 deg chamfer, 3.175: the countersinks, aluminium chamfer preset')
    g.add('(=== e. THE COUNTERSINKS)')
    P['csk_passes'] = csk_op(g, p)
    g.end_tool()
    files['A'] = os.path.join(stage, FILE_A)
    finish_file(g, files['A'], PX, PY, z_thru)
    # ---- 4A2
    g = BP.G()
    g.lines = N.header(headers(P, 'A2'))
    g.tool(1, A.S_CUT, 'T1 - opening the sleeve bore')
    for b in p['bores']:
        g.comment('%s - sleeve bore opened to %.2f' % (p['name'], bore_d + 0.04))
        A.helix(g, p['f2'](b['c']), bore_d + 0.04, p['z_face'] + 0.2, z_thru, spring=True)
    g.end_tool()
    files['A2'] = os.path.join(stage, FILE_A2 % (bore_d + 0.04))
    finish_file(g, files['A2'], PX, PY, z_thru)
    # ---- 4B
    g = BP.G()
    g.lines = N.header(headers(P, 'B'))
    g.tool(1, A.S_CUT, 'T1 - the outline, LAST')
    g.add('(=== THE OUTLINE: the channel, the finishing lap, then the freeing laps, the last frees the leaf)')
    n_free = outline_op(g, p, z_skin, z_thru, T)
    assert n_free == P['n_free'], (n_free, P['n_free'])
    g.end_tool()
    files['B'] = os.path.join(stage, FILE_B)
    finish_file(g, files['B'], PX, PY, z_thru)
    # ---- the side as one program: 4A's body, then 4B's, proved the same moves in the same order
    la, lb = open(files['A']).read().splitlines(), open(files['B']).read().splitlines()
    body = lambda ls: ls[ls.index('G21') + 1:len(ls) - 2]
    assert la[-2:] == ['G28', 'M30'] and lb[-2:] == ['G28', 'M30']
    g = BP.G()
    g.lines = N.header(headers(P, 'ALL')) + body(la) + body(lb)
    files['ALL'] = os.path.join(stage, FILE_ALL)
    finish_file(g, files['ALL'], PX, PY, z_thru)
    P['proof_all'] = prove_joined(files['ALL'], body(la), body(lb))
    times = {k: fix_time(v) for k, v in files.items()}
    P['files'], P['times'] = files, times
    return P


# ---------------------------------------------------------------- the checks ----------------------------------------
def rules(lines, name, PX, PY, off_x, off_y):
    """Comment syntax, feeds, nothing down after a tool change before the first XY move, no rapid ending under Z1 (the
    first move into the work is a feed), every point of every move within off_x of the plate's left and right edges and
    off_y of its front and back edges."""
    out = dict(bad_comment_lines=[], semicolons=0, fastest_xy_feed=0.0, fastest_z_rate=0.0, z_too_fast=[],
               down_after_M6_before_XY=[], rapid_ending_under_Z1=[], furthest_past_left_or_right_mm=0.0,
               furthest_past_front_or_back_mm=0.0, lowest_z=0.0, longest_line=max(len(l) for l in lines),
               longest_code=max(len(C.code_of(l)) for l in lines), line_limit=LINE_MAX)
    x = y = z = None
    mode, f, after_m6 = 0, None, False
    for n, raw in enumerate(lines, 1):
        if ';' in raw:
            out['semicolons'] += 1
        if ('(' in raw or ')' in raw) and not PLAIN.match(raw):
            out['bad_comment_lines'].append(n)
        s = C.code_of(raw).upper()
        if not s:
            continue
        if re.search(r'T\d+M6', s):
            after_m6, x, y = True, None, None
            continue
        if s.startswith('G28'):
            continue
        for gg in re.findall(r'\bG(\d+)', s):
            if int(gg) in (0, 1, 2, 3):
                mode = int(gg)
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZIJF])' + A.NUM, s))
        if 'F' in w:
            f = w['F']
        if not any(k in w for k in 'XYZ'):
            continue
        nx_, ny_, nz_ = w.get('X', x), w.get('Y', y), w.get('Z', z)
        if after_m6:
            if 'X' in w or 'Y' in w:
                after_m6 = False
            elif nz_ is not None and nz_ < 20.0 - 1e-9:
                out['down_after_M6_before_XY'].append(n)
        if mode == 0 and 'Z' in w and nz_ < A.Z_NEAR - 1e-9 and (z is None or nz_ < z):
            out['rapid_ending_under_Z1'].append(n)
        pts = [(nx_, ny_)]
        lxy = 0.0
        if None not in (x, y, nx_, ny_):
            if mode in (2, 3) and ('I' in w or 'J' in w):
                cx, cy = x + w.get('I', 0.0), y + w.get('J', 0.0)
                r = math.hypot(x - cx, y - cy)
                a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny_ - cy, nx_ - cx)
                sw = (a1 - a0) % (2 * math.pi) if mode == 3 else -((a0 - a1) % (2 * math.pi))
                if abs(sw) < 1e-9:
                    sw = 2 * math.pi if mode == 3 else -2 * math.pi
                lxy = abs(sw) * r
                pts = [(cx + r * math.cos(a0 + sw * t), cy + r * math.sin(a0 + sw * t)) for t in np.linspace(0, 1, 33)]
            else:
                lxy = math.hypot(nx_ - x, ny_ - y)
        for qx, qy in pts:
            if qx is not None:
                out['furthest_past_left_or_right_mm'] = max(out['furthest_past_left_or_right_mm'],
                                                             round(max(-qx, qx - PX, 0.0), 4))
            if qy is not None:
                out['furthest_past_front_or_back_mm'] = max(out['furthest_past_front_or_back_mm'],
                                                            round(max(-qy, qy - PY, 0.0), 4))
        if mode in (1, 2, 3) and f is not None and z is not None and nz_ is not None:
            dz = abs(nz_ - z)
            L = math.hypot(lxy, dz)
            out['fastest_xy_feed'] = max(out['fastest_xy_feed'], f if lxy > 1e-9 else 0.0)
            if L > 1e-9:
                zr = f * dz / L
                out['fastest_z_rate'] = max(out['fastest_z_rate'], round(zr, 2))
                if zr > 600 + 1e-6:
                    out['z_too_fast'].append(n)
            if f > 1200 + 1e-9:
                out['z_too_fast'].append(n)
        if nz_ is not None:
            out['lowest_z'] = min(out['lowest_z'], nz_)
        x, y, z = nx_, ny_, nz_
    bad = []
    if out['longest_line'] > LINE_MAX:
        bad.append('%s: a line of %d characters, more than %d' % (name, out['longest_line'], LINE_MAX))
    if out['bad_comment_lines'] or out['semicolons']:
        bad.append('%s: comments not plain, lines %s, %d semicolons' % (name, out['bad_comment_lines'][:5], out['semicolons']))
    if out['z_too_fast'] or out['fastest_xy_feed'] > 1200:
        bad.append('%s: a feed over 1200 or a Z rate over 600, lines %s' % (name, out['z_too_fast'][:5]))
    if out['down_after_M6_before_XY']:
        bad.append('%s: down after a tool change before an XY move, lines %s' % (name, out['down_after_M6_before_XY'][:5]))
    if out['rapid_ending_under_Z1']:
        bad.append('%s: rapids ending under Z1, lines %s' % (name, out['rapid_ending_under_Z1'][:5]))
    if out['furthest_past_left_or_right_mm'] > off_x or out['furthest_past_front_or_back_mm'] > off_y:
        bad.append('%s: a move %.3f past the left or right edge, %.3f past the front or back, more than %.3f, %.3f'
                   % (name, out['furthest_past_left_or_right_mm'], out['furthest_past_front_or_back_mm'], off_x, off_y))
    out['z_too_fast'] = len(out['z_too_fast'])
    return out, bad


class PSim(A.Sim):
    """alu5_lib.Sim over the plate and PADG round it, so a bit whose centre is off the plate still cuts the plate's edge
    (Sim drops centres off its grid). Points are given in plate coordinates; top and lo are the plate's state, the pad
    holds no metal."""
    def __init__(self, PX, PY, px, top, lo, T):
        self.k = k = int(round(PADG / px))
        A.Sim.__init__(self, PX + 2 * k * px + px / 2, PY + 2 * k * px + px / 2, px)
        assert self.top.shape == (top.shape[0] + 2 * k, top.shape[1] + 2 * k), (self.top.shape, top.shape)
        self.T = T
        self.top[:] = -T
        self.top[k:-k, k:-k] = top
        self.lo = np.full(self.top.shape, T)
        self.lo[k:-k, k:-k] = lo

    def stamp(self, tool, pts, check_shank=False):
        q = pts.copy()
        q[:, :2] += self.k * self.px
        A.Sim.stamp(self, tool, q, check_shank)

    def plate(self):
        k = self.k
        return self.top[k:-k, k:-k]

    def ij(self, x, y):
        return int(round(x / self.px)) + self.k, int(round(y / self.px)) + self.k

    def metal(self):
        return (self.T + self.top - self.lo) > EPS


class Replay:
    """A posted file run on the plate's state in order. Cuts are swept into the height map up to each rapid, then the
    rapid is judged against what is cut at that moment by its 3D clearance: the least distance from the bit, a flat
    3.175 cylinder up from its tip, to metal. It must be RAPID_CLEAR or more (recheck 2026-12-12: the figure the README
    gave was the height over metal within 0.3 of the bit, which leaves out the plate's edge beside a step down in the
    air). A straight lift out of the bit's own cut is counted, not judged, and so is a rapid that does not move. At each
    line in stops (the spindle speed changes) the bit is judged where it stands, the same way: a speed change is a dwell
    (recheck 2026-12-12). T3's shank is judged in 3D against the metal its move did not cut (shank3d). Metal: a column
    whose top is over its underside (lo)."""
    RAPID_CLEAR = 0.3
    REACH = 2.5                   # 3D clearances are measured up to this

    def __init__(self, sim):
        self.sim = sim
        self.pend, self.lifts, self.zero_len, self.rapids, self.rapids_t = [], 0, 0, [], []
        self.stops, self.si, self.last, self.at_stops, self.shank3d, self.tag = [], 0, None, [], [], ''

    def flush(self):
        blocks = []
        for tool, c, ln in self.pend:
            if blocks and blocks[-1][0] == tool:
                blocks[-1][1].append((c, ln))
            else:
                blocks.append((tool, [(c, ln)]))
        for tool, cs in blocks:
            if tool == 1:
                self.sim.stamp(1, np.concatenate([c for c, _ in cs]))
            else:
                for c, ln in cs:
                    self.stamp_cone(tool, c, ln)
        self.pend = []

    def window(self, x0, y0, x1, y1):
        s = self.sim
        i0, j0 = s.ij(x0, y0)
        i1, j1 = s.ij(x1, y1)
        i0, j0, i1, j1 = max(i0, 0), max(j0, 0), min(i1 + 1, s.nx), min(j1 + 1, s.ny)
        X = (np.arange(i0, i1) - s.k) * s.px
        Y = (np.arange(j0, j1) - s.k) * s.px
        return (slice(i0, i1), slice(j0, j1)), X, Y

    def stamp_cone(self, tool, c, ln):
        """A cone bit's move, its shank checked as alu5_lib.Sim does (radially, against metal over the cone's top), and
        for T3 in 3D: the shank, a plain 3.175 cylinder from the tip + T3_CONE up, against every column the move left
        uncut, beyond the cone's own radius (the cone's rim meets the shank, so what the cone cuts is no measure)."""
        s = self.sim
        rr = R1 + 1.0
        w, X, Y = self.window(c[:, 0].min() - rr, c[:, 1].min() - rr, c[:, 0].max() + rr, c[:, 1].max() + rr)
        before = s.top[w].copy()
        s.stamp(tool, c, check_shank=True)
        if tool != 3 or not before.size:
            return
        top = s.top[w]
        keep = ((s.T + top - s.lo[w]) > EPS) & (top >= before - 1e-9)
        worst = self.REACH
        for q in np.vstack([c[::4], c[-1:]]):
            ia, ib = np.searchsorted(X, q[0] - rr), np.searchsorted(X, q[0] + rr)
            ja, jb = np.searchsorted(Y, q[1] - rr), np.searchsorted(Y, q[1] + rr)
            dr = np.hypot(X[ia:ib, None] - q[0], Y[None, ja:jb] - q[1])
            m = keep[ia:ib, ja:jb] & (dr > R1) & (dr <= rr)
            if not m.any():
                continue
            v = q[2] + A.T3_CONE - top[ia:ib, ja:jb]
            g = dr - R1
            d = np.where(v > 0, np.hypot(g, v), g)
            worst = min(worst, float(d[m].min()))
        self.shank3d.append((self.tag, ln, worst))

    def clearance3d(self, pts, step=0.1):
        """The least 3D distance from the bit (a flat 3.175 cylinder up from its tip) at the points pts to the metal as it
        is now, up to REACH; negative when the bit is in metal by that much."""
        s = self.sim
        rr = R1 + self.REACH
        w, X, Y = self.window(pts[:, 0].min() - rr, pts[:, 1].min() - rr, pts[:, 0].max() + rr, pts[:, 1].max() + rr)
        top = s.top[w]
        met = (s.T + top - s.lo[w]) > EPS
        if not met.any() or float(pts[:, 2].min()) - float(top[met].max()) >= self.REACH:
            return self.REACH
        if len(pts) > 1:
            dd = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
            pick = np.unique(np.r_[np.searchsorted(dd, np.arange(0.0, dd[-1], step)), len(pts) - 1])
            pts = pts[pick]
        worst = self.REACH
        for q in pts:
            ia, ib = np.searchsorted(X, q[0] - rr), np.searchsorted(X, q[0] + rr)
            ja, jb = np.searchsorted(Y, q[1] - rr), np.searchsorted(Y, q[1] + rr)
            m = met[ia:ib, ja:jb]
            if not m.any():
                continue
            dr = np.hypot(X[ia:ib, None] - q[0], Y[None, ja:jb] - q[1])
            v = q[2] - top[ia:ib, ja:jb]
            g = dr - R1
            d = np.where(g <= 0, v, np.where(v > 0, np.hypot(np.maximum(g, 0), v), g))
            m &= dr <= rr
            if m.any():
                worst = min(worst, float(d[m].min()))
        return worst

    def run(self, mv):
        for tool, mode, pts, raw, ln in mv:
            while self.si < len(self.stops) and self.stops[self.si] < ln:
                self.flush()
                if self.last is not None:
                    self.at_stops.append((self.tag, self.stops[self.si], self.clearance3d(self.last[None, :])))
                self.si += 1
            self.last = pts[-1].copy()
            if mode == 0:
                self.flush()
                if np.ptp(pts[:, 0]) < 1e-6 and np.ptp(pts[:, 1]) < 1e-6 and pts[-1, 2] >= pts[0, 2] - 1e-9:
                    if pts[-1, 2] <= pts[0, 2] + 1e-9:
                        self.zero_len += 1
                    else:
                        self.lifts += 1
                    continue
                c3 = self.clearance3d(pts)
                self.rapids.append((ln, c3))
                self.rapids_t.append((self.tag, ln, c3))
                continue
            c = pts[pts[:, 2] < 0.05]
            if len(c):
                self.pend.append((tool, c, ln))
        self.flush()


def spindle_stops(lines):
    """The spindle speed lines given with the bit at the work: after an XY move since the last tool change."""
    out, moved = [], False
    for n, l in enumerate(lines, 1):
        s = C.code_of(l).upper()
        if re.search(r'T\d+\s*M6', s):
            moved = False
        elif re.match(r'S\d+', s) and moved:
            out.append(n)
        elif re.match(r'G[0-3]\b', s) and re.search(r'[XY]', s):
            moved = True
    return out


def new_sim(S, top=None):
    return PSim(S['PX'], S['PY'], S['px'], S['top'] if top is None else top, S['lo'], S['T'])


# ---------------------------------------------------------------- the checks' helpers (reviews, 2026-12-12) ---------
def leaf_cells(P, S):
    """The leaf rasterised on S's grid, a seed deep inside it, and a crop 7 round it for the joined test."""
    from scipy.ndimage import distance_transform_edt
    p, px = P['leaf'], S['px']
    part_t, part_b, part = A.raster(p['solid'], p['f2'], S['PX'] + px / 2, S['PY'] + px / 2, px)
    assert part.shape == (S['nx'], S['ny'])
    din = distance_transform_edt(part, sampling=px)
    seed = np.unravel_index(np.argmax(din), din.shape)
    ii, jj = np.nonzero(part)
    m = int(round(7.0 / px))
    sl = (slice(max(ii.min() - m, 0), min(ii.max() + m + 1, S['nx'])),
          slice(max(jj.min() - m, 0), min(jj.max() + m + 1, S['ny'])))
    return part_t, part, seed, sl


def simulate(S, lines):
    """4A then 4B on the plate S in order, every rapid judged as it runs (Replay); 4A2 apart on the plate after 4A.
    Snapshots: before each finishing lap, after 4A, after 4A2, after the channel and finishing lap, after every freeing
    lap."""
    sim = new_sim(S)
    rp = Replay(sim)
    LA, LB = lines['A'], lines['B']
    mvA, mvB = C.moves_lines(LA, 0.025), C.moves_lines(LB, 0.025)
    rp.tag, rp.stops, rp.si = '4A', spindle_stops(LA), 0
    wf = next(i for i, l in enumerate(LA, 1) if l.startswith('(finishing lap'))
    ofin = next(i for i, l in enumerate(LB, 1) if 'outline finishing lap' in l)
    marks = [i for i, l in enumerate(LB, 1) if l.startswith('(Freeing lap ')]
    snap = {}
    rp.run([m for m in mvA if m[4] < wf])
    snap['before_window_finish'] = sim.plate().copy()
    rp.run([m for m in mvA if m[4] >= wf])
    snap['after_A'] = sim.plate().copy()
    sA2 = new_sim(S, snap['after_A'])
    rp2 = Replay(sA2)
    rp2.tag, rp2.stops = '4A2', spindle_stops(lines['A2'])
    rp2.run(C.moves_lines(lines['A2'], 0.025))
    snap['after_A2'] = sA2.plate().copy()
    rp.tag, rp.stops, rp.si, rp.last = '4B', spindle_stops(LB), 0, None
    rp.run([m for m in mvB if m[4] < ofin])
    snap['before_outline_finish'] = sim.plate().copy()
    rp.run([m for m in mvB if ofin <= m[4] < marks[0]])
    laps = [sim.plate().copy()]
    for k, s0 in enumerate(marks):
        rp.run([m for m in mvB if s0 <= m[4] < (marks[k + 1] if k + 1 < len(marks) else len(LB) + 1)])
        laps.append(sim.plate().copy())
    snap['laps'] = laps
    return dict(rapids=rp.rapids + rp2.rapids, rapids_t=rp.rapids_t + rp2.rapids_t, lifts=rp.lifts + rp2.lifts,
                zero_len=rp.zero_len + rp2.zero_len, snap=snap, marks=marks, wf=wf, ofin=ofin,
                shank=[s_[2] for s_ in sim.shank if s_[0] == 3], shank3d=rp.shank3d, at_stops=rp.at_stops + rp2.at_stops,
                stops=dict(A=spindle_stops(LA), A2=spindle_stops(lines['A2']), B=spindle_stops(LB)))


def joins_of(R, S, seed, sl):
    """Is the leaf one piece with the frame after 4A, after the channel, and after each freeing lap."""
    T, lo, laps = S['T'], S['lo'], R['snap']['laps']
    stages = [('after 4A', R['snap']['after_A']), ('after 4B channel and finishing lap', laps[0])]
    stages += [('after freeing lap %d of %d' % (k, len(laps) - 1), laps[k]) for k in range(1, len(laps))]
    return [dict(stage=n, leaf_joined_to_the_frame=bool(C.joined(lo, T + st, sl, seed)[0])) for n, st in stages]


def pass_metal(R, S, LB):
    """Finding 4's class: the most metal each freeing lap takes in any one column, from the snapshots either side of it.
    A full-width slot pass may take FREE_DZ."""
    bot = S['lo'] - S['T']
    laps, out = R['snap']['laps'], []
    for k in range(1, len(laps)):
        rem = np.maximum(laps[k - 1], bot) - np.maximum(laps[k], bot)
        i, j = np.unravel_index(np.argmax(rem), rem.shape)
        out.append(dict(lap=k, comment=LB[R['marks'][k - 1] - 1].strip('()').split(' - ')[1][:48],
                        most_metal_in_one_column_mm=round(float(rem.max()), 3), at=[round(i * S['px'], 2), round(j * S['px'], 2)]))
    return out


def free_point(R, S, LB, seed, sl):
    """Finding 6's class: where in the last freeing lap the leaf comes free. The lap's cutting points are swept in order
    onto the plate as it was before the lap, halving down to one 0.025 sample (joined only ever goes from yes to no).
    Then how far the bit runs on before its step off, the lap's last move."""
    m0 = R['marks'][-1]
    pts, lns = [], []
    for tool, mode, q, raw, ln in C.moves_lines(LB, 0.025):
        if ln >= m0 and mode != 0:
            for r in q[1:]:
                if r[2] < 0.05:
                    pts.append(r)
                    lns.append(ln)
    pts = np.array(pts)
    base = R['snap']['laps'][-2]

    def joined(k):
        s = new_sim(S, base)
        if k:
            s.stamp(1, pts[:k])
        return C.joined(S['lo'], S['T'] + s.plate(), sl, seed)[0]
    a, b = 0, len(pts)
    if not joined(a) or joined(b):
        return dict(free_during_4B_line=None, joined_before_the_last_lap=bool(joined(a)),
                    joined_after_it=bool(joined(b)), runs_on_after_it_is_free_mm=None,
                    reading='the last freeing lap does not free the leaf')
    while b - a > 1:
        c = (a + b) // 2
        a, b = (c, b) if joined(c) else (a, c)
    run = float(sum(math.hypot(pts[k, 0] - pts[k - 1, 0], pts[k, 1] - pts[k - 1, 1]) for k in range(b, len(pts))
                    if lns[k] != lns[-1]))
    lap = float(sum(math.hypot(pts[k, 0] - pts[k - 1, 0], pts[k, 1] - pts[k - 1, 1]) for k in range(1, len(pts))))
    return dict(free_during_4B_line=lns[b - 1], line_text=LB[lns[b - 1] - 1],
                at=[round(float(v), 2) for v in pts[b - 1]], lap_length_mm=round(lap, 1),
                runs_on_after_it_is_free_mm=round(run, 1), then='steps off %.2f outward and lifts' % A.STOCK)


def free_band(R, S, LB, seed, sl):
    """Findings 1 and 8 of the recheck (2026-12-12): the freeing laps replayed from the plate as it is before them (after
    the channel and the finishing lap), with the plate's underside moved up by d wherever there is metal: a plate d
    thinner, which for these laps is the same as a Z0 touched d low (d < 0: thicker, or Z0 high). For each d: the lap
    after which the leaf is first free, the point in it where it comes free (halving down to one 0.025 sample), and how
    far the bit then runs on round it at depth: the rest of that lap but its step-off, and every later lap."""
    T, marks = S['T'], R['marks']
    met0 = (T + S['top'] - S['lo']) > EPS
    mv = C.moves_lines(LB, 0.025)
    laps = []
    for k, m0 in enumerate(marks):
        m1 = marks[k + 1] if k + 1 < len(marks) else len(LB) + 1
        pts, lns = [], []
        for tool, mode, q, raw, ln in mv:
            if m0 <= ln < m1 and mode != 0:
                for r in q[1:]:
                    if r[2] < 0.05:
                        pts.append(r)
                        lns.append(ln)
        laps.append((np.array(pts), lns))
    seg = lambda q: np.r_[0.0, np.hypot(np.diff(q[:, 0]), np.diff(q[:, 1]))]
    out = []
    for d in FREE_BAND + FREE_RECORD:
        lo = np.where(met0, S['lo'] + d, S['lo'])
        Sd = dict(S, lo=lo)
        s = new_sim(Sd, R['snap']['laps'][0])
        joined = lambda st: C.joined(lo, T + st, sl, seed)[0]
        rec = dict(error_mm=d, reading=('Z0 %.2f low, or the plate %.2f thinner' if d > 0 else
                                        'Z0 %.2f high, or the plate %.2f thicker') % (abs(d), abs(d)),
                   in_the_band=d in FREE_BAND, joined_before_the_freeing_laps=bool(joined(s.plate())))
        k_free, prev = None, None
        if rec['joined_before_the_freeing_laps']:
            for k, (pts, lns) in enumerate(laps):
                prev = s.plate().copy()
                s.stamp(1, pts)
                if not joined(s.plate()):
                    k_free = k
                    break
        if k_free is None:
            rec.update(free=False)
        else:
            pts, lns = laps[k_free]

            def j(n):
                t = new_sim(Sd, prev)
                if n:
                    t.stamp(1, pts[:n])
                return joined(t.plate())
            a, b = 0, len(pts)
            while b - a > 1:
                c = (a + b) // 2
                a, b = (c, b) if j(c) else (a, c)
            sg = seg(pts)
            run = float(sum(sg[i] for i in range(b, len(pts)) if lns[i] != lns[-1]))
            run += float(sum(seg(q).sum() for q, _ in laps[k_free + 1:]))
            rec.update(free=True, free_in_lap=k_free + 1, of_laps=len(laps), during_4B_line=lns[b - 1],
                       at=[round(float(v), 2) for v in pts[b - 1]], runs_on_round_the_free_leaf_mm=round(run, 1))
        out.append(rec)
    return out


def fine_loads(lines, ln_from, ln_to, top, S, box, gpx=0.02, step=0.01):
    """A local 2.5D sweep on a fine grid over box, from the plate state top: for every T1 cutting move between the line
    numbers, the metal it removes at each sample (mm3) and the distance moved. The coarse state is read cell by cell
    (nearest), so walls are good to half a coarse cell."""
    T, px = S['T'], S['px']
    x0, x1, y0, y1 = box
    nx, ny = int((x1 - x0) / gpx) + 1, int((y1 - y0) / gpx) + 1
    X, Y = x0 + np.arange(nx) * gpx, y0 + np.arange(ny) * gpx
    I = np.clip(np.round(X / px).astype(int), 0, top.shape[0] - 1)
    J = np.clip(np.round(Y / px).astype(int), 0, top.shape[1] - 1)
    on = ((X >= 0) & (X <= S['PX']))[:, None] & ((Y >= 0) & (Y <= S['PY']))[None, :]
    bt = np.where(on, S['lo'][np.ix_(I, J)] - T, -T)
    tp = np.maximum(np.where(on, top[np.ix_(I, J)], -T), bt)
    r = int(math.ceil(R1 / gpx))
    di, dj = np.meshgrid(np.arange(-r, r + 1), np.arange(-r, r + 1), indexing='ij')
    d = (di * gpx) ** 2 + (dj * gpx) ** 2 <= R1 ** 2
    di, dj = di[d], dj[d]
    feeds, f = {}, None
    for n, l in enumerate(lines, 1):
        mm = re.search(r'F(\d+)', C.code_of(l))
        f = int(mm.group(1)) if mm else f
        feeds[n] = f
    seq = []
    for tool, mode, pts, raw, ln in C.moves_lines(lines, step):
        if mode == 0 or tool != 1 or not (ln_from <= ln < ln_to):
            continue
        for k in range(1, len(pts)):
            q = pts[k]
            ii, jj = int(round((q[0] - x0) / gpx)) + di, int(round((q[1] - y0) / gpx)) + dj
            ok = (ii >= 0) & (ii < nx) & (jj >= 0) & (jj < ny)
            ii, jj = ii[ok], jj[ok]
            t = tp[ii, jj]
            nt = np.maximum(np.minimum(t, q[2]), bt[ii, jj])
            tp[ii, jj] = nt
            seq.append((ln, float((t - nt).sum()) * gpx * gpx, math.hypot(q[0] - pts[k - 1][0], q[1] - pts[k - 1][1]),
                        (round(float(q[0]), 3), round(float(q[1]), 3), round(float(q[2]), 3)), feeds[ln]))
    return seq


def finishing_entries(R, S, lines, p):
    """Finding 5's class: each finishing section (the window's, the outline's) swept on a 0.02 grid from the plate as it
    is just before it. The removal rate (mm3 a minute, at the programmed feed: at the one spindle speed, the load on the
    bit) over every ENTRY_WIN of travel. The lap is the section's moves at F_FIN at least 3 long; the entry is every move
    before the lap's first. The entry's worst over the lap's median must stay under ENTRY_OK: the library's straight move
    into the wall gave 4.7 (window) and 3.3 (outline), the arc at F1200 2.4 and 2.0. The lap's own worst over its median
    is listed: the 0.05 grid's staircase on the roughed wall shows there, every quarter turn of the window."""
    out, bad = {}, []
    c = p['f2'](p['windows'][0]['c'])
    xl, yf, xr, yt = p['box']
    LA, LB = lines['A'], lines['B']
    wd = next(i for i, l in enumerate(LA, 1) if l.startswith('(d.'))
    for name, ls, a, b, base, box in (
            ('window', LA, R['wf'], wd, R['snap']['before_window_finish'], (c[0] - 8, c[0] + 8, c[1] - 8, c[1] + 8)),
            ('outline', LB, R['ofin'], R['marks'][0], R['snap']['before_outline_finish'], (xl - 6, xr + 6, yf - 6, yt + 6))):
        seq = fine_loads(ls, a, b, base, S, box)
        n = int(round(ENTRY_WIN / 0.01))
        vals, where = [], []
        for k in range(len(seq)):
            w = seq[k:k + n]
            Lw = sum(s_[2] for s_ in w)
            if Lw >= ENTRY_WIN * 0.75:
                vals.append(sum(s_[1] for s_ in w) / sum(s_[2] / s_[4] for s_ in w))
                where.append(w[len(w) // 2])
        vals = np.array(vals)
        moved = {}
        for s_ in seq:
            moved[s_[0]] = moved.get(s_[0], 0.0) + s_[2]
        lap = set(ln for ln, d_ in moved.items() if d_ >= 3.0 and any(s_[4] == A.F_FIN for s_ in seq if s_[0] == ln))
        first = min(lap)
        is_lap = np.array([w_[0] in lap for w_ in where])
        is_entry = np.array([w_[0] < first for w_ in where])
        med = float(np.median(vals[is_lap & (vals > 1.0)]))
        ke = int(np.argmax(np.where(is_entry, vals, -1)))
        kl = int(np.argmax(np.where(is_lap, vals, -1)))
        out[name] = dict(entry_worst_mm3_per_min=round(float(vals[ke]), 1), entry_worst_at=list(where[ke][3]),
                         entry_worst_line=where[ke][0], entry_worst_line_text=ls[where[ke][0] - 1],
                         lap_median_mm3_per_min=round(med, 1), entry_worst_over_lap_median=round(float(vals[ke]) / med, 2),
                         lap_worst_over_lap_median=round(float(vals[kl]) / med, 2), lap_worst_at=list(where[kl][3]))
        if vals[ke] > ENTRY_OK * med:
            bad.append('the %s finishing entry takes %.2f x the lap median at line %d: %s' % (
                name, vals[ke] / med, where[ke][0], ls[where[ke][0] - 1]))
    return out, bad


def thin_scrap(S, st, P):
    """Finding 13's class: frame metal left standing over the leaf top near the pocket that is narrower than THIN (what a
    disc of THIN across cannot fit in), piece by piece: knife edges where the pocket meets the cap ring, slivers of the
    ledge. Listed; a piece over THIN_OK fails."""
    from scipy.ndimage import binary_dilation, binary_opening, label
    T, px, lo = S['T'], S['px'], S['lo']
    zf = P['leaf']['z_face']
    near = binary_dilation(P_mask(P, S), iterations=int(round(2.0 / px)))
    metal = (T + st - lo) > EPS
    r = int(round(THIN / 2 / px))
    I, J = np.meshgrid(np.arange(-r, r + 1), np.arange(-r, r + 1), indexing='ij')
    out = []
    for kind, m in (('full height', metal & (st > -1e-3) & (lo < 1e-3)), ('over the leaf top', metal & (st > zf + 0.02))):
        thin = near & m & ~binary_opening(m, structure=(I ** 2 + J ** 2 <= r * r), border_value=1)
        lab, n = label(thin, structure=np.ones((3, 3), bool))
        for k in range(1, n + 1):
            ii, jj = np.nonzero(lab == k)
            a = len(ii) * px * px
            if a >= 0.01:
                out.append(dict(kind=kind, area_mm2=round(a, 4), x=[round(ii.min() * px, 2), round(ii.max() * px, 2)],
                                y=[round(jj.min() * px, 2), round(jj.max() * px, 2)],
                                top_z=[round(float(st[ii, jj].min()), 2), round(float(st[ii, jj].max()), 2)]))
    return sorted(out, key=lambda q: -q['area_mm2'])


def P_mask(P, S):
    return P['pocket_mask'] if P['pocket_mask'].shape == (S['nx'], S['ny']) else pocket_mask(S, P['F'])


def fixture_runs(P):
    """Finding 1's class: the skill's fixture_check on the all-in-one and on 4A2, with the plate's left edge keep_x from
    the L bracket and the XY zero ZERO_ERR off towards it, for each bracket height: must be clear. And with the plate
    pushed into the bracket's corner, for the record: that is why the HOLDING line says to take the bracket away."""
    out, bad = [], []
    K = P['keep']
    for k in ('ALL', 'A2'):
        for bh in BRACKET_H:
            for corner, must in (((ANCHOR[0] + K['keep_x'] - ZERO_ERR, ANCHOR[1]), True), (ANCHOR, False)):
                r = subprocess.run([sys.executable, '-I', '-B', FIXTURE_CHECK, P['files'][k], '--stock-corner',
                                    '%.2f,%.2f' % corner, '--stock-thickness', '%.2f' % P['T'], '--bracket-height',
                                    '%g' % bh, '--board', '%g' % TAPE, '--stock-size', '%.2f,%.2f' % (P['PX'], P['PY']),
                                    '--json'], capture_output=True, text=True)
                j = json.loads(r.stdout) if r.stdout.strip().startswith('{') else dict(issues=[dict(kind='no output',
                                                                                                     what=r.stderr[-300:])])
                kinds = {}
                for i in j.get('issues', []):
                    kinds[i['kind']] = kinds.get(i['kind'], 0) + 1
                out.append(dict(file=k, bracket_height=bh, plate_corner_on_bed=[round(corner[0], 2), corner[1]],
                                setup=('the left edge %.1f from the bracket, the XY zero %.1f towards it' % (K['keep_x'], ZERO_ERR))
                                if must else 'the plate pushed into the bracket corner, for the record',
                                exit=r.returncode, issues=kinds,
                                first=[i.get('what', '')[:160] for i in j.get('issues', [])[:2]]))
                if must and r.returncode != 0:
                    bad.append('fixture_check: %s with the bracket %.1f off and %g tall: %s' % (k, K['keep_x'], bh, out[-1]['first']))
    corner = (ANCHOR[0] + K['keep_x'] - ZERO_ERR, ANCHOR[1])
    for hx, hy in STUD_HOLES:
        r = subprocess.run([sys.executable, '-I', '-B', FIXTURE_CHECK, P['files']['ALL'], '--stock-corner', '%.2f,%.2f' % corner,
                            '--stock-thickness', '%.2f' % P['T'], '--bracket-height', '%g' % BRACKET_H[0], '--board',
                            '%g' % TAPE, '--stock-size', '%.2f,%.2f' % (P['PX'], P['PY']), '--bed-clamp',
                            '%g,%g,%g,%g,%g' % (hx - STUD_HALF, hy - STUD_HALF, hx + STUD_HALF, hy + STUD_HALF, STUD_TOP),
                            '--json'], capture_output=True, text=True)
        j = json.loads(r.stdout) if r.stdout.strip().startswith('{') else dict(issues=[])
        hits = [i for i in j.get('issues', []) if i['kind'] in ('clamp', 'collet')]
        out.append(dict(file='ALL', plate_corner_on_bed=[round(corner[0], 2), corner[1]],
                        setup='an M8 stud and step block left in the bed hole at %g,%g, %.0f behind the back edge, for the '
                              'record: why the HOLDING line says to take file 3 back clamps off, studs too'
                              % (hx, hy, hy - corner[1] - P['PY']),
                        clamp_or_collet_issues=len(hits), first=[i.get('what', '')[:160] for i in hits[:2]]))
    return out, bad


def variant(P, lines, PYv):
    """Findings 2 and 10's class: the same posted files on a plate PYv long. The facing's level 1 read from the file
    (its rows' side cut, the metal it leaves), the wall slot's steps down (off the plate), the whole run (every rapid
    judged, the leaf joined until the last lap and free after it, nothing loose but the leaf, nothing cut outside the
    pocket) and every straight Z feed down against the metal."""
    from scipy.ndimage import binary_dilation
    F, T = P['F'], P['T']
    Sv = real_state(P['PX'], PYv, T)
    LA = lines['A']
    ia = next(i for i, l in enumerate(LA, 1) if l.startswith('(=== a.'))
    ib = next(i for i, l in enumerate(LA, 1) if l.startswith('(=== b'))
    i2 = next((i for i, l in enumerate(LA, 1) if l.startswith('(facing level 2')), ib)
    eng = engagement(LA, ia, i2, Sv, F, 0.0, F['levels'][0])
    sp = slot_passes(LA, ia, ib, F, P['PX'], PYv)
    R = simulate(Sv, lines)
    st = R['snap']['laps'][-1]
    part_t, part, seed, sl = leaf_cells(P, Sv)
    joins = joins_of(R, Sv, seed, sl)
    lab, mat, edge = components(Sv['lo'], T + st, diag=True)
    frame = mat & np.isin(lab, list(edge))
    loose = [l for l in np.unique(lab[mat & ~frame])]
    other = [round(float((lab == l).sum()) * Sv['px'] ** 2, 4) for l in loose if l != lab[seed]]
    metal0 = (T + Sv['top'] - Sv['lo']) > EPS
    outside = metal0 & (st < Sv['top'] - 0.01) & ~binary_dilation(pocket_mask(Sv, F), iterations=2)
    au = audit_offset_real([P['files']['A'], P['files']['A2'], P['files']['B']], Sv, (0.0, 0.0, 0.0))
    rows = round(F['dl'] * eng['rows']['widest_side_cut_over_1mm'], 4)
    rep = dict(plate_y=PYv, rows_level_1_mm2=rows, rows_over_preset=round(rows / A.FACE_AREA, 3),
               rows_widest_line=eng['rows']['line'], level_1_metal_left_mm2=eng['metal_left_in_the_level_inside_the_pocket_mm2'],
               slot_steps_down_least_off_plate_mm=min(l['steps_down_least_off_plate_mm'] for l in sp),
               rapids_judged=len(R['rapids']), rapid_least_clearance_mm=round(min(c for _, c in R['rapids']), 3),
               leaf_joined_until_the_last_lap=all(j['leaf_joined_to_the_frame'] for j in joins[:-1]),
               leaf_free_at_the_end=not joins[-1]['leaf_joined_to_the_frame'], leaf_is_loose=bool(lab[seed] in loose),
               other_loose_mm2=other, cells_cut_outside_the_pocket=int(outside.sum()),
               feed_plunges_into_metal=len(au['plunges']), audit_rapids_into_metal=au['rapids_into_metal'])
    bad = []
    if rows > A.FACE_AREA * LOAD_OK or rep['level_1_metal_left_mm2'] > 0.05:
        bad.append('plate %.1f long: the facing rows cut %.3f mm2, leave %.3f' % (PYv, rows, rep['level_1_metal_left_mm2']))
    if rep['slot_steps_down_least_off_plate_mm'] < AIR - 1e-6:
        bad.append('plate %.1f long: a slot step down %.3f off the plate' % (PYv, rep['slot_steps_down_least_off_plate_mm']))
    if rep['rapid_least_clearance_mm'] < Replay.RAPID_CLEAR or au['rapids_into_metal'] or au['plunges']:
        bad.append('plate %.1f long: rapids or plunges into metal: %s' % (PYv, rep))
    if not (rep['leaf_joined_until_the_last_lap'] and rep['leaf_free_at_the_end'] and rep['leaf_is_loose']):
        bad.append('plate %.1f long: the leaf is not joined until the last lap and free after it: %s' % (PYv, joins))
    if any(a >= SPECK for a in other) or rep['cells_cut_outside_the_pocket']:
        bad.append('plate %.1f long: loose pieces %s or %d cells cut outside the pocket' % (PYv, other, rep['cells_cut_outside_the_pocket']))
    return rep, bad


def audit_offset_real(paths, S, off, px=0.1, plunge_ok=0.1):
    """alu5_lib.audit_offset, started from the plate's real state instead of a flat blank (the existing cuts stay where
    they are; the new files move by the offset). Every rapid but a straight lift is judged in 3D against the metal there
    at that moment; every straight Z feed down against the metal over its tip; T3's shank radially as the simulator
    tracks it and in 3D (Replay)."""
    from scipy.ndimage import maximum_filter, minimum_filter
    dx, dy, dz = off
    T = S['T']
    st = round(px / S['px'])
    met0 = (T + S['top'] - S['lo']) > EPS
    top0 = maximum_filter(np.where(met0, S['top'], -T), size=st + 1)[::st, ::st]
    lo0 = minimum_filter(np.where(met0, S['lo'], T), size=st + 1)[::st, ::st]
    sim = PSim(S['PX'], S['PY'], px, top0, lo0, T)
    rp = Replay(sim)
    res = dict(offset=list(off), rapids_into_metal=0, rapid_least_clearance_mm=None, plunges=[], T3_shank_least_mm=None,
               T3_shank_3d_least_mm=None)
    disc_r = A.disc(R1, px)
    nr = disc_r.shape[0] // 2

    def metal_above(x, y, z):
        i, j = sim.ij(x, y)
        i0, i1, j0, j1 = i - nr, i + nr + 1, j - nr, j + nr + 1
        if i1 <= 0 or j1 <= 0 or i0 >= sim.nx or j0 >= sim.ny:
            return 0.0
        a, b = max(i0, 0), max(j0, 0)
        sub = sim.top[a:min(i1, sim.nx), b:min(j1, sim.ny)]
        met = sim.metal()[a:min(i1, sim.nx), b:min(j1, sim.ny)]
        m = disc_r[a - i0:a - i0 + sub.shape[0], b - j0:b - j0 + sub.shape[1]] & met
        if not m.any():
            return 0.0
        return float(max(0.0, sub[m].max() - max(z, -T)))

    least = 1e9
    for path in paths:
        tool_now = None
        for tool, mode, pts, raw in A.moves(path, 0.05):
            pts = pts.copy()
            pts[:, 0] += dx
            pts[:, 1] += dy
            pts[:, 2] += dz
            if tool != tool_now:
                rp.flush()
                tool_now = tool
            if mode == 0:
                rp.flush()
                if np.ptp(pts[:, 0]) < 1e-6 and np.ptp(pts[:, 1]) < 1e-6 and pts[-1, 2] >= pts[0, 2] - 1e-9:
                    continue
                c = rp.clearance3d(pts)
                least = min(least, c)
                if c < 0:
                    res['rapids_into_metal'] += 1
                continue
            zonly = np.ptp(pts[:, 0]) < 1e-6 and np.ptp(pts[:, 1]) < 1e-6 and pts[-1, 2] < pts[0, 2] - 1e-6
            if zonly and pts[-1, 2] < 0.0:
                rp.flush()
                if tool == 1:
                    h = metal_above(pts[-1, 0], pts[-1, 1], pts[-1, 2])
                else:
                    i, j = sim.ij(pts[-1, 0], pts[-1, 1])
                    h = 0.0
                    if 0 <= i < sim.nx and 0 <= j < sim.ny and sim.metal()[i, j]:
                        h = float(max(0.0, sim.top[i, j] - max(pts[-1, 2], -T)))
                if h > plunge_ok:
                    res['plunges'].append(dict(file=os.path.basename(path), tool=tool, at=[round(float(v), 2) for v in pts[-1]],
                                               metal_mm=round(h, 3), line=raw.strip()))
            c = pts[pts[:, 2] < 0.05]
            if len(c):
                rp.pend.append((tool, c, None))
        rp.flush()
    sh = [s_[2] for s_ in sim.shank if s_[0] == 3]
    res['T3_shank_least_mm'] = round(min(sh), 3) if sh else None
    res['T3_shank_3d_least_mm'] = round(min(s_[2] for s_ in rp.shank3d), 3) if rp.shank3d else None
    res['rapid_least_clearance_mm'] = round(least, 3)
    return res


def engagement(lines, ia, ib, S, F, z_hi, z_lo, step=0.05, gpx=0.025):
    """One facing level, read from the posted file (lines ia to ib): the bit swept along each move over a fine map of
    the metal in that level's slab, z_lo to z_hi; the side cut is the metal removed over the distance moved. Rows and
    links (F_FACE) and the wall slot (F_SLOT) apart. Also the metal left in the slab inside the pocket."""
    mv = [m for m in C.moves_lines(lines, step) if ia <= m[4] < ib and m[1] != 0]
    feeds = {}
    f = None
    for n, l in enumerate(lines, 1):
        mm = re.search(r'F(\d+)', C.code_of(l))
        if mm:
            f = int(mm.group(1))
        feeds[n] = f
    x0, x1 = F['xL'] - R1 - 1, F['xw'] + R1 + 1
    y0, y1 = F['ys'] - R1 - 1, F['yB'] + R1 + 1
    nx, ny = int((x1 - x0) / gpx) + 1, int((y1 - y0) / gpx) + 1
    X = x0 + np.arange(nx) * gpx
    Y = y0 + np.arange(ny) * gpx
    px = S['px']
    I = np.clip(np.round(X / px).astype(int), 0, S['nx'] - 1)
    J = np.clip(np.round(Y / px).astype(int), 0, S['ny'] - 1)
    on = ((X >= 0) & (X <= S['PX']))[:, None] & ((Y >= 0) & (Y <= S['PY']))[None, :]
    top, lo = S['top'][np.ix_(I, J)], S['lo'][np.ix_(I, J)]
    met = on & ((S['T'] + top - lo) > EPS) & (top > z_lo + EPS) & (lo - S['T'] < z_hi - EPS)
    r = int(math.ceil(R1 / gpx))
    di, dj = np.meshgrid(np.arange(-r, r + 1), np.arange(-r, r + 1), indexing='ij')
    d = (di * gpx) ** 2 + (dj * gpx) ** 2 <= R1 ** 2
    di, dj = di[d], dj[d]
    seq = []
    for tool, mode, pts, raw, ln in mv:
        kind = 'slot' if feeds[ln] == A.F_SLOT else 'rows' if feeds[ln] == A.F_FACE else 'other'
        for k in range(1, len(pts)):
            adv = math.hypot(pts[k, 0] - pts[k - 1, 0], pts[k, 1] - pts[k - 1, 1])
            ci, cj = int(round((pts[k, 0] - x0) / gpx)), int(round((pts[k, 1] - y0) / gpx))
            ii, jj = ci + di, cj + dj
            ok = (ii >= 0) & (ii < nx) & (jj >= 0) & (jj < ny)
            ii, jj = ii[ok], jj[ok]
            got = met[ii, jj]
            n_ = int(got.sum())
            if n_:
                met[ii[got], jj[got]] = False
            if adv > 1e-6:
                seq.append((kind, n_ * gpx * gpx, adv, (round(float(pts[k, 0]), 2), round(float(pts[k, 1]), 2)), ln))
    res = {}
    for kind in ('slot', 'rows', 'other'):
        s = [q for q in seq if q[0] == kind]
        if not s:
            continue
        a = np.array([q[1] for q in s])
        L = np.array([q[2] for q in s])
        w = np.array([a[k:k + WIN].sum() / max(L[k:k + WIN].sum(), 1e-9) for k in range(0, max(1, len(s) - WIN + 1))])
        kmax = int(np.argmax(w))
        res[kind] = dict(widest_side_cut_over_1mm=round(float(w.max()), 3), at=s[min(kmax + WIN // 2, len(s) - 1)][3],
                         line=s[min(kmax + WIN // 2, len(s) - 1)][4], metal_removed_mm2=round(float(a.sum()), 1),
                         travel_mm=round(float(L.sum()), 1))
    XX, YY = np.meshgrid(X, Y, indexing='ij')
    inside = (XX <= F['xw'] + R1 - 0.1) & (YY >= F['ys'] - R1 + 0.1) & (
        (XX <= F['xr']) | (YY >= F['yf']) | (np.hypot(XX - F['xr'], YY - F['yf']) <= RC + R1 - 0.1))
    res['metal_left_in_the_level_inside_the_pocket_mm2'] = round(float((met & inside).sum()) * gpx * gpx, 3)
    return res


def slot_passes(lines, ia, ib, F, PX, PY, dz=0.0):
    """The wall slot's passes in each level, read from the posted file: their Z, the cut each takes from the surface the
    passes before it left (the rear face, Z0, before the first: the passes over it are air), and where each step down
    happens (it must be with the bit's edge off the plate, PY the plate's length). dz: Z0 touched off that much off
    (-0.5: 0.5 low), so every pass cuts that much lower."""
    out, lev = [], None
    x = y = z = None
    mode, f = 0, None
    for n, raw in enumerate(lines, 1):
        if raw.startswith('(facing level ') and ia <= n < ib:
            if lev:
                out.append(lev)
            lev = dict(level=len(out) + 1, level_z=float(re.search(r'Z(-[\d.]+)', raw).group(1)), passes=[],
                       steps_down_least_off_plate_mm=1e9)
        s = C.code_of(raw).upper()
        for gg in re.findall(r'\bG(\d+)', s):
            if int(gg) in (0, 1, 2, 3):
                mode = int(gg)
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZF])' + A.NUM, s))
        if 'F' in w:
            f = w['F']
        if not any(k in w for k in 'XYZ'):
            continue
        nx_, ny_, nz_ = w.get('X', x), w.get('Y', y), w.get('Z', z)
        if lev and ia <= n < ib and mode == 1:
            if 'Z' in w and 'X' not in w and 'Y' not in w and nz_ < z - 1e-9 and f == A.F_DOWN:
                off = max(-nx_ - R1, ny_ - R1 - PY)
                lev['steps_down_least_off_plate_mm'] = min(lev['steps_down_least_off_plate_mm'], round(off, 3))
            elif f == A.F_SLOT and ('X' in w or 'Y' in w):
                if not lev['passes'] or abs(lev['passes'][-1] - nz_) > 1e-9:
                    lev['passes'].append(nz_)
        x, y, z = nx_, ny_, nz_
    if lev:
        out.append(lev)
    surface = 0.0
    for lv in out:
        cuts = []
        for zp in lv['passes']:
            cuts.append(round(max(0.0, surface - (zp + dz)), 4))
            surface = min(surface, zp + dz)
        surface = min(surface, lv['level_z'] + dz)             # the rows take the level to its floor
        lv['cuts'] = cuts
        lv['most_cut_in_one_pass_mm'] = max(cuts)
        lv['n_passes'] = len(lv['passes'])
        lv['passes_in_the_air'] = sum(1 for c in cuts if c <= 1e-9)
        lv['passes'] = [round(v, 4) for v in lv['passes']]
    return out


def check(P, stage):
    """Everything README.md "File 4" lists under the checks. Returns (report, problems, arrays for the sheet)."""
    from scipy.ndimage import (binary_dilation, binary_erosion, binary_fill_holes, distance_transform_edt,
                               grey_closing, maximum_filter, minimum_filter)
    t0 = time.time()
    S, p, F, T, PX, PY = P['S'], P['leaf'], P['F'], P['T'], P['PX'], P['PY']
    px, nx, ny = S['px'], S['nx'], S['ny']
    lines = {k: open(v).read().splitlines() for k, v in P['files'].items()}
    bad, rep = [], {}
    K = P['keep']
    # ---- machine rules on each file
    rep['rules'] = {}
    for k, ls in lines.items():
        lim = (OUTLINE_OFF_MAX, OUTLINE_OFF_MAX) if k == 'B' else (OFF_MAX, F['yB'] - PY + 1e-6)
        r, b = rules(ls, os.path.basename(P['files'][k]), PX, PY, *lim)
        if k == 'ALL':
            r['proof'] = P['proof_all']
        rep['rules'][k] = r
        bad += b
    rep['rules']['travel'] = ('block1 holes_nc.check_travel passed every file before it was written: every point of every '
                              'move over the plate plus %.1f in X and %.2f in Y, Z from +%.0f to %.2f'
                              % (H.TRAVEL_PAST, H.TRAVEL_PAST_Y, H.Z_TOP, -(T + A.THRU_UNDER) - 0.05))
    rep['rules']['off_plate_limits'] = dict(left_and_right_mm=round(R1 + AIR, 4), front_and_back_mm=round(F['yB'] - PY, 4),
                                            outline_file_4B_mm=OUTLINE_OFF_MAX,
                                            reading='a tool centre past a plate edge: the facing 0.85 clear of the left edge '
                                                    'and of the longest the plate may be at the back, the outline its outer '
                                                    'channel loop')
    rep['proof_ops'] = P['proof_ops']
    # ---- the nominal run, on the real state: 4A, then 4B; 4A2 apart on the state after 4A
    top0, lo = S['top'], S['lo']
    metal0 = (T + top0 - lo) > EPS
    R = simulate(S, lines)
    after_A, st = R['snap']['after_A'], R['snap']['laps'][-1]
    part_t, part, seed, sl = leaf_cells(P, S)
    joins = joins_of(R, S, seed, sl)
    rep['leaf_joined'] = joins
    if not all(j['leaf_joined_to_the_frame'] for j in joins[:-1]) or joins[-1]['leaf_joined_to_the_frame']:
        bad.append('the leaf is not joined until the last freeing lap and free after it: %s' % joins)
    print('  simulated on the real plate, %.0f s' % (time.time() - t0))
    allr = R['rapids']
    lt = min(R['rapids_t'], key=lambda q: q[2])
    rep['rapids'] = dict(how='each file run on the real plate in order (4A, 4B; 4A2 on the plate after 4A); before each rapid '
                             'the cuts so far are swept in, then the least 3D distance from the bit (a flat 3.175 cylinder up '
                             'from its tip) to metal, measured up to %.1f, must be %.1f or more; straight lifts out of the '
                             'bit own cut, and rapids that do not move, are counted, not judged (recheck 2026-12-12: the '
                             'figure given before was the height over metal within 0.3 of the bit)'
                             % (Replay.REACH, Replay.RAPID_CLEAR),
                         judged=len(allr), straight_lifts=R['lifts'], rapids_that_do_not_move=R['zero_len'],
                         least_clearance_mm=round(lt[2], 3), least_at=dict(file=lt[0], line=lt[1],
                                                                           text=lines[{'4A': 'A', '4B': 'B', '4A2': 'A2'}[lt[0]]][lt[1] - 1]),
                         under_the_limit=[dict(file=t, line=n, clearance=round(c, 3)) for t, n, c in R['rapids_t']
                                          if c < Replay.RAPID_CLEAR])
    if rep['rapids']['under_the_limit']:
        bad.append('rapids within %.1f of metal: %s' % (Replay.RAPID_CLEAR, rep['rapids']['under_the_limit'][:5]))
    # ---- the finished leaf against the STEP
    hd = np.where(part, part_t - T, -T - A.THRU_UNDER)
    core = binary_erosion(part, iterations=2)
    over = core & (st < minimum_filter(hd, size=3) - 0.02)
    holes = binary_fill_holes(part) & ~part
    look = binary_erosion(part | holes, iterations=2)
    X, Y = np.meshgrid(np.arange(nx) * px, np.arange(ny) * px, indexing='ij')
    csk_m = np.zeros((nx, ny), bool)
    for h in p['holes']:
        c = p['f2'](h['c'])
        csk_m |= np.hypot(X - c[0], Y - c[1]) < h['csk_r'] + 0.1
    sub = (slice(sl[0].start, sl[0].stop), slice(sl[1].start, sl[1].stop))
    reach = np.full((nx, ny), -T - A.THRU_UNDER)
    reach[sub] = grey_closing(hd[sub], footprint=A.disc(R1, px))
    reach_ok = maximum_filter(np.maximum(reach, hd), size=3)
    miss = look & ~csk_m & (st > reach_ok + 0.03)
    flat_tops = core & ~csk_m & ~binary_dilation(holes, iterations=2)
    thick = (T + st) - lo
    ring = binary_dilation(part, iterations=3) & ~binary_dilation(part, iterations=2)
    nthru = ring & ((T + st - lo) > EPS)
    hole_core = binary_erosion(holes, iterations=2)
    nthru_h = hole_core & ((T + st - lo) > EPS)
    csk_core = csk_m & core
    fin = dict(how='4A then 4B simulated on the real plate from the posted files, the leaf read from leaf_alu_L.step and '
                   'placed through the same frame; one cell of give at walls, 0.05 grid',
               overcut_cells=int(over.sum()),
               overcut_worst_mm=round(float(np.max(np.where(over, minimum_filter(hd, size=3) - st, 0))), 3),
               material_left_T1_could_reach_cells=int(miss.sum()),
               faced_top_left_max_mm=round(float(np.max(np.where(flat_tops, st - hd, -9))), 3),
               leaf_thickness_on_its_flat_top_mm=[round(float(thick[flat_tops].min()), 4), round(float(thick[flat_tops].max()), 4)],
               leaf_underside_cut_from_below_cells=int((part & (lo > 1e-3)).sum()),
               countersink_left_max_mm=round(float(np.max(np.where(csk_core, st - hd, -9))), 3),
               countersink_overcut_max_mm=round(float(np.max(np.where(csk_core, hd - st, -9))), 3),
               countersink_lip_note='T3 cone 1.54, countersinks 1.7 deep: the last circle runs 0.10 inside the cone so the '
                                    'shank stays clear, leaving a ring about 0.1 thick where the countersink meets the hole, '
                                    'as on the reviewed leaves (0.107 there). Accepted; on the AFTER line',
               outline_not_through_cells=int(nthru.sum()), openings_not_through_cells=int(nthru_h.sum()),
               openings='%d bore, %d window, %d holes' % (len(p['bores']), len(p['windows']), len(p['holes'])))
    if over.sum():
        bad.append('the leaf is overcut: %d cells, worst %.3f' % (over.sum(), fin['overcut_worst_mm']))
    if miss.sum():
        i, j = np.argwhere(miss)[0]
        bad.append('material left on the leaf that T1 could reach: %d cells, e.g. X%.2f Y%.2f' % (miss.sum(), i * px, j * px))
    if fin['faced_top_left_max_mm'] > 0.02:
        bad.append('the leaf top is not faced: %.3f left' % fin['faced_top_left_max_mm'])
    if abs(fin['leaf_thickness_on_its_flat_top_mm'][0] - p['top']) > 0.05 or abs(fin['leaf_thickness_on_its_flat_top_mm'][1] - p['top']) > 0.05:
        bad.append('the leaf is not %.2f +- 0.05 thick: %s' % (p['top'], fin['leaf_thickness_on_its_flat_top_mm']))
    if fin['leaf_underside_cut_from_below_cells']:
        bad.append('the leaf footprint is not on full metal: %d cells cut from below' % fin['leaf_underside_cut_from_below_cells'])
    if nthru.sum() or nthru_h.sum():
        bad.append('not through: outline %d cells, openings %d cells' % (nthru.sum(), nthru_h.sum()))
    if fin['countersink_left_max_mm'] > 0.12 or fin['countersink_overcut_max_mm'] > 0.05:
        bad.append('countersinks off: left %.3f, overcut %.3f' % (fin['countersink_left_max_mm'], fin['countersink_overcut_max_mm']))
    ops = []
    thr = (T + st - lo) <= EPS
    for kind, items in (('bore', p['bores']), ('window', p['windows']), ('hole', p['holes'])):
        for h in items:
            c = p['f2'](h['c'])
            rr_ = np.hypot(X - c[0], Y - c[1])
            cut = (rr_ < h['d'] / 2 + 0.3) & thr
            cx_, cy_ = float(X[cut].mean()), float(Y[cut].mean())
            ring_ = (rr_ < h['d'] / 2 + 0.8) & ~thr
            r_in = float(rr_[ring_].min()) if ring_.any() else 0.0
            ops.append(dict(kind=kind, designed_d=h['d'], at=[round(c[0], 3), round(c[1], 3)],
                            found_centre_error_mm=round(math.hypot(cx_ - c[0], cy_ - c[1]), 3),
                            simulated_least_dia=round(2 * r_in, 3)))
            if ops[-1]['found_centre_error_mm'] > 0.05 or ops[-1]['simulated_least_dia'] < h['d'] - 0.1:
                bad.append('%s off: %s' % (kind, ops[-1]))
    fin['openings_found'] = ops
    if P['csk_passes']:
        fin['countersink_tip_passes'] = [[round(a, 3), round(b, 3)] for a, b in P['csk_passes']]
    b = p['bores'][0]
    c = p['f2'](b['c'])
    rr_ = np.hypot(X - c[0], Y - c[1])
    near = rr_ < 3.0
    a2 = R['snap']['after_A2']
    thr2 = (T + a2 - lo) <= EPS
    fin['A2_optional'] = dict(bore_least_dia_after=round(2 * float(rr_[near & ~thr2 & (rr_ > 1.0)].min()), 3),
                              cuts_away_from_the_bore_cells=int(((a2 < after_A - 0.02) & ~(rr_ < 2.3)).sum()))
    if fin['A2_optional']['cuts_away_from_the_bore_cells']:
        bad.append('4A2 cuts away from the bore')
    rep['finished_leaf'] = fin
    # ---- nothing cut that should stay
    allowed = binary_dilation(P['pocket_mask'], iterations=2)
    changed = metal0 & (st < top0 - 0.01)
    rep['nothing_else_cut'] = dict(how='every cell whose metal top went down, against the facing pocket (the leaf outline '
                                       'grown %.3f, open to the left and back edges) with two cells of give'
                                       % (RC + R1),
                                   cells_cut_outside=int((changed & ~allowed).sum()),
                                   cut_area_mm2=round(float(changed.sum()) * px * px, 1))
    if rep['nothing_else_cut']['cells_cut_outside']:
        i, j = np.argwhere(changed & ~allowed)[0]
        bad.append('cut outside the leaf pocket: %d cells, e.g. X%.2f Y%.2f' % (rep['nothing_else_cut']['cells_cut_outside'],
                                                                              i * px, j * px))
    # ---- loose pieces and tape
    lab, mat, edge = components(lo, T + st, diag=True)
    frame = mat & np.isin(lab, list(edge))
    loose = [l for l in np.unique(lab[mat & ~frame])]
    leaf_lab = lab[seed]
    rep['pieces_at_the_end'] = dict(how='every piece of metal at the end not joined to the plate border, 0.05 cells, '
                                        'diagonal neighbours joined', loose_pieces=len(loose),
                                    the_leaf_is_one_of_them=bool(leaf_lab in loose),
                                    other_loose_mm2=[round(float((lab == l).sum()) * px * px, 4) for l in loose if l != leaf_lab])
    big = [a for a in rep['pieces_at_the_end']['other_loose_mm2'] if a >= SPECK]
    rep['pieces_at_the_end']['specks_under_%.2f_mm2_listed_not_failed' % SPECK] = len(rep['pieces_at_the_end']['other_loose_mm2']) - len(big)
    if big or leaf_lab not in loose:
        bad.append('loose pieces at the end other than the leaf: %s' % rep['pieces_at_the_end'])
    leaf_cells_ = lab == leaf_lab
    rep['tape'] = dict(under_the_leaf_when_freed_mm2=round(float((leaf_cells_ & (lo <= 1e-3)).sum()) * px * px, 1),
                       under_the_leaf_from_the_STEP_mm2=round(P['tape_leaf'], 1),
                       under_the_frame_after_mm2=round(float((frame & (lo <= 1e-3)).sum()) * px * px, 1),
                       under_the_frame_before_file4_mm2=round(float((S['frame'] & (S['lo'] <= 1e-3)).sum()) * px * px, 1),
                       note='the leaf underside, its openings out, is the plate front face on the tape from file 3; no '
                            'clamps. The reviewed 5 mm leaves were freed on about 490 mm2 each')
    # ---- thin scrap left standing (finding 13)
    thin = thin_scrap(S, st, P)
    rep['thin_scrap'] = dict(how='frame metal left standing over the leaf top within 2 of the pocket, narrower than %.1f '
                                 '(where a disc %.1f across does not fit), piece by piece over 0.01 mm2; scrap, but a knife '
                                 'edge can break off as a burr. More than %.1f mm2 in one piece fails' % (THIN, THIN, THIN_OK),
                             pieces=thin)
    if thin and thin[0]['area_mm2'] > THIN_OK:
        bad.append('a thin sliver of scrap %.3f mm2 at X%s Y%s' % (thin[0]['area_mm2'], thin[0]['x'], thin[0]['y']))
    # ---- the touch-off spots (finding 8)
    anycut = ~(S['full']) | changed
    dcut = distance_transform_edt(~anycut, sampling=px)
    uncut_end = (np.abs(st) < 1e-6) & (lo <= 1e-3) & S['frame']
    spots = []
    for name, sp_ in (('first', P['touch_info']), ('second, if the first shows a dent or burr', P['touch_alt'])):
        tx, ty = sp_['at']
        nearT = np.hypot(X - tx, Y - ty) <= TOUCH_R
        spots.append(dict(sp_, which=name, uncut_within_3_mm_at_the_end=bool(uncut_end[nearT].all()),
                          nearest_cut_at_the_end_mm=round(float(dcut[int(round(tx / px)), int(round(ty / px))]), 2)))
        if not spots[-1]['uncut_within_3_mm_at_the_end'] or spots[-1]['nearest_cut_at_the_end_mm'] < TOUCH_CLEAR - 0.06:
            bad.append('the touch-off spot is not on clear uncut plate: %s' % spots[-1])
    hdr = header_text(lines['ALL'], 'ZERO')
    warned = 'X%d Y%d' % tuple(P['touch_alt']['at']) in hdr
    if P['touch_info']['where_the_clamps_of_files_1_to_3_pressed'] and not warned:
        bad.append('the touch-off spot is where the clamps pressed and the header does not give the second spot')
    rep['touch_off'] = dict(how='uncut rear face with nothing cut under it, within %.0f of the spot at the end, and %.0f or '
                                'more from every cut; the clamp bands are %.0f in from the front and %.0f in from the back '
                                'edge, files 1-3, both faces' % (TOUCH_R, TOUCH_CLEAR, CLAMP_FRONT, CLAMP_BACK),
                            spots=spots, header_gives_the_second_spot=warned,
                            nearest_spot_outside_the_clamp_bands=P['touch_outside_bands'])
    # ---- the headers' words (recheck 2026-12-12: the sleeve out before 4A2, file 3's back clamps, the back keep-out)
    need = dict(ALL=['TAKE THE SLEEVE OUT', 'FILE 3 BACK CLAMPS', 'STUDS AND STEP BLOCKS', 'THE L BRACKET',
                     'Y%.1f of the front edge' % K['keep_y_from_front'], 'COMES FREE AT THE END OF THE LAST LAP',
                     'check with a rule'],
                A=['TAKE THE SLEEVE OUT', 'FILE 3 BACK CLAMPS', 'STUDS AND STEP BLOCKS', 'check with a rule'],
                A2=['TAKE THE SLEEVE OUT', 'FILE 3 BACK CLAMPS'],
                B=['FILE 3 BACK CLAMPS', 'STUDS AND STEP BLOCKS', 'COMES FREE AT THE END OF THE LAST LAP'])
    missing = {k: [w for w in ws if w not in header_text(lines[k])] for k, ws in need.items()}
    rep['header_words'] = dict(how='each header, its wrapped lines joined, must carry these words', need=need,
                               missing={k: v for k, v in missing.items() if v})
    if any(missing.values()):
        bad.append('a header lacks words it must carry: %s' % rep['header_words']['missing'])
    # ---- the back keep-out holds for every plate length the files are for (recheck 2026-12-12)
    reach_back = max(F['yB'] + R1 - v for v in P['py_range'])
    rep['back_keep_out'] = dict(stated_behind_the_back_edge=K['keep_y'], for_plate=K['keep_y_for_plate'],
                                stated_from_the_front_edge=K['keep_y_from_front'],
                                reach_behind_the_back_edge_shortest_plate=round(reach_back, 3), zero_error=ZERO_ERR)
    if K['keep_y'] < reach_back + ZERO_ERR - 1e-6 or K['keep_y_from_front'] < F['yB'] + R1 + ZERO_ERR - 1e-6:
        bad.append('the back keep-out %.1f (Y%.1f) does not cover the reach %.3f plus the zero error' % (
            K['keep_y'], K['keep_y_from_front'], reach_back))
    # ---- every spindle speed change made clear of metal (recheck 2026-12-12: the window's was at the roughed wall)
    st_ = R['at_stops']
    rep['speed_changes'] = dict(how='each S line given with the bit at the work (after an XY move since the tool change), '
                                    'judged as a dwell where the bit stands: the least 3D distance to metal, at least %.1f'
                                    % Replay.RAPID_CLEAR, lines=R['stops'],
                                judged=[dict(file=t, line=n, clearance_mm=round(c, 3)) for t, n, c in st_])
    if not st_ or min(c for _, _, c in st_) < Replay.RAPID_CLEAR:
        bad.append('a spindle speed change with the bit within %.1f of metal: %s' % (Replay.RAPID_CLEAR,
                                                                                    rep['speed_changes']['judged']))
    # ---- T3's shank in 3D (recheck 2026-12-12: 0.04 over the faced floor, where the README gave only 0.10 radially)
    s3 = R['shank3d']
    w3 = min(s3, key=lambda q: q[2]) if s3 else None
    rep['T3_shank_3d'] = dict(how='the plain 3.175 shank over T3 cone (tip + %.4f up) against every column its move left '
                                  'uncut beyond the cone own radius: the least 3D distance over each move' % A.T3_CONE,
                              moves=len(s3), least_mm=round(w3[2], 3) if w3 else None,
                              least_at=dict(file=w3[0], line=w3[1], text=lines['A'][w3[1] - 1]) if w3 else None)
    if not s3 or w3[2] < 0.0:
        bad.append('T3 shank into metal in 3D: %s' % rep['T3_shank_3d'])
    # ---- before running: what must be whole (finding 11)
    rep['before_running'] = dict(whole_and_flat=dict(x=list(P['whole'][0]), y=list(P['whole'][1]),
                                                     not_full_cells_in_it=int((~S['full'] & (X <= P['whole'][0][1]) &
                                                                               (Y >= P['whole'][1][0])).sum())),
                                 the_cap_ring_reaches_into_the_pocket_box=P['ring'])
    # ---- facing, every level, read from the posted file
    LA = lines['A']
    ia = next(i for i, l in enumerate(LA, 1) if l.startswith('(=== a.'))
    ib = next(i for i, l in enumerate(LA, 1) if l.startswith('(=== b'))
    lv_lines = [i for i, l in enumerate(LA, 1) if l.startswith('(facing level ')] + [ib]
    sp = slot_passes(LA, ia, ib, F, PX, PY)
    sp_low = slot_passes(LA, ia, ib, F, PX, PY, dz=-ZERO_ERR)
    per = []
    for k in range(F['nlev']):
        e = engagement(LA, lv_lines[k], lv_lines[k + 1], S, F, F['levels'][k - 1] if k else 0.0, F['levels'][k])
        rows = round(F['dl'] * e['rows']['widest_side_cut_over_1mm'], 4)
        per.append(dict(level=k + 1, slot_passes=sp[k]['n_passes'], slot_passes_in_the_air=sp[k]['passes_in_the_air'],
                        slot_most_cut_in_one_pass_mm=sp[k]['most_cut_in_one_pass_mm'],
                        slot_steps_down_least_off_plate_mm=sp[k]['steps_down_least_off_plate_mm'],
                        rows_widest_side_cut_over_1mm=e['rows']['widest_side_cut_over_1mm'], rows_mm2=rows,
                        rows_over_preset=round(rows / A.FACE_AREA, 3), rows_widest_line=e['rows']['line'],
                        slot_measured=e.get('slot'), metal_left_inside_the_pocket_mm2=e['metal_left_in_the_level_inside_the_pocket_mm2']))
        if rows > A.FACE_AREA * LOAD_OK:
            bad.append('facing level %d rows cut %.3f mm2, more than %.3f' % (k + 1, rows, A.FACE_AREA * LOAD_OK))
        if per[-1]['metal_left_inside_the_pocket_mm2'] > 0.05:
            bad.append('facing level %d leaves %.3f mm2 of metal inside the pocket' % (k + 1, per[-1]['metal_left_inside_the_pocket_mm2']))
    zlow_rows = round((F['dl'] + ZERO_ERR) * per[0]['rows_widest_side_cut_over_1mm'], 4)
    rep['feed_load'] = dict(
        facing_levels=dict(n=F['nlev'], depth_mm=round(F['dl'], 4), floor=F['levels'][-1], step_mm=F['step'],
                           preset='T1 aluminium adaptive F%d, one level up to 2.0, depth x step %.3f' % (A.F_FACE, A.FACE_AREA),
                           rows_limit_mm2=round(A.FACE_AREA * LOAD_OK, 4), slot='0.2 a pass, F%d, full width' % A.F_SLOT),
        per_level=per,
        zero_touched_off_low=dict(by_mm=ZERO_ERR, slot_most_cut_in_one_pass_mm=max(l['most_cut_in_one_pass_mm'] for l in sp_low),
                                  level_1_slot_cuts=sp_low[0]['cuts'], level_1_rows_mm2=zlow_rows,
                                  level_1_rows_over_preset=round(zlow_rows / A.FACE_AREA, 3),
                                  rows_limit_over_preset=ZLOW_LOAD_OK),
        holes_bore_window_countersinks='alu5_lib operations unchanged from the reviewed leaves job: helices 0.1 a turn F300 '
                                       'pecked every 0.5, the window 0.2 a level F500, countersinks 0.2 a step F600, the '
                                       'channel 0.2 a lap F500')
    if max(l['most_cut_in_one_pass_mm'] for l in sp + sp_low) > A.LEVEL + 1e-6:
        bad.append('a wall slot pass cuts more than %.1f, the zero right or %.1f low: %s' % (A.LEVEL, ZERO_ERR, sp_low))
    if min(l['steps_down_least_off_plate_mm'] for l in sp) < AIR - 1e-6:
        bad.append('a wall slot steps down less than %.2f off the plate: %s' % (AIR, sp))
    if zlow_rows > A.FACE_AREA * ZLOW_LOAD_OK:
        bad.append('with Z0 %.1f low the level 1 rows cut %.3f mm2' % (ZERO_ERR, zlow_rows))
    # ---- the first rows with every tolerance stacked (recheck 2026-12-12): the longest plate, the Y zero ZERO_ERR
    # forward (the plate's back edge then ZERO_ERR further back in the program), with Z0 right and ZERO_ERR low
    pys = F['y_far'] + ZERO_ERR
    Ss = real_state(PX, pys, T)
    es = engagement(LA, lv_lines[0], lv_lines[1], Ss, F, 0.0, F['levels'][0])
    ws = es['rows']['widest_side_cut_over_1mm']
    rep['feed_load']['stacked'] = dict(
        how='level 1 read from the posted file on a plate %.1f long (the longest, %.1f, with the Y zero %.1f forward): its '
            'rows with Z0 right and %.1f low' % (pys, F['y_far'], ZERO_ERR, ZERO_ERR),
        first_row_y=F['rows'][0], first_row_edge_y=round(F['rows'][0] - R1, 4), rows_widest_side_cut_over_1mm=ws,
        rows_widest_line=es['rows']['line'], rows_mm2=round(F['dl'] * ws, 4), rows_over_preset=round(F['dl'] * ws / A.FACE_AREA, 3),
        z0_low_rows_mm2=round((F['dl'] + ZERO_ERR) * ws, 4),
        z0_low_rows_over_preset=round((F['dl'] + ZERO_ERR) * ws / A.FACE_AREA, 3), limits=[LOAD_OK, ZLOW_LOAD_OK])
    if F['dl'] * ws > A.FACE_AREA * LOAD_OK or (F['dl'] + ZERO_ERR) * ws > A.FACE_AREA * ZLOW_LOAD_OK:
        bad.append('with the plate %.1f long and the zero off the level 1 rows cut %.3f mm2 (Z0 right), %.3f (Z0 low)' % (
            pys, F['dl'] * ws, (F['dl'] + ZERO_ERR) * ws))
    # ---- the freeing laps: metal per lap, where the leaf comes free (findings 4 and 6)
    LB = lines['B']
    pm = pass_metal(R, S, LB)
    fp_ = free_point(R, S, LB, seed, sl)
    rep['freeing'] = dict(laps=pm, free_point=fp_, limit_metal_per_lap_mm=A.FREE_DZ, limit_run_after_free_mm=FREE_RUN_MAX)
    if max(q['most_metal_in_one_column_mm'] for q in pm) > A.FREE_DZ + 0.01:
        bad.append('a freeing lap takes more than %.1f of metal: %s' % (A.FREE_DZ, pm))
    if fp_['runs_on_after_it_is_free_mm'] is None:
        bad.append('the last freeing lap does not free the leaf: %s' % fp_)
    elif fp_['runs_on_after_it_is_free_mm'] > FREE_RUN_MAX:
        bad.append('the bit runs %.1f along the free leaf' % fp_['runs_on_after_it_is_free_mm'])
    fb = free_band(R, S, LB, seed, sl)
    rep['freeing']['band'] = dict(how='the freeing laps replayed from the plate after the channel and the finishing lap, its '
                                      'underside moved up by the error (a plate that much thinner, the same for these laps '
                                      'as a Z0 that much low; negative: thicker, or Z0 high). In the band the leaf must stay '
                                      'joined until the last lap and come free in it, the bit running at most %.0f on. '
                                      'Beyond it, for the record' % FREE_RUN_MAX,
                                  band=list(FREE_BAND), skin_left_by_the_ramps_mm=FREE_SKIN, runs=fb)
    for r_ in fb:
        if r_['in_the_band'] and not (r_.get('free') and r_['free_in_lap'] == r_['of_laps']
                                      and r_['runs_on_round_the_free_leaf_mm'] <= FREE_RUN_MAX):
            bad.append('with %s the leaf does not come free at the end of the last lap: %s' % (r_['reading'], r_))
    # ---- the finishing laps' entries (finding 5)
    rep['finishing_entries'], b_ = finishing_entries(R, S, lines, p)
    rep['finishing_entries']['limit_worst_over_median'] = ENTRY_OK
    bad += b_
    print('  checks on the leaf, %.0f s; the L bracket, other plate lengths, zero-offset audits ...' % (time.time() - t0))
    # ---- the L bracket (finding 1)
    fx, b_ = fixture_runs(P)
    hold = header_text(lines['ALL'], 'HOLDING')
    named = 'L BRACKET' in hold and ('%.1f of it' % K['keep_x']) in hold
    rep['l_bracket'] = dict(how='the skill fixture_check.py on the posted all-in-one and 4A2, tape %.1f under the plate, the '
                                'bracket %s tall' % (TAPE, ' and '.join('%g' % h for h in BRACKET_H)),
                            keep_outs=K, header_names_the_bracket=named, runs=fx)
    bad += b_
    if not named:
        bad.append('the HOLDING line does not name the L bracket and its %.1f' % K['keep_x'])
    # ---- the plate's length in Y (findings 2 and 10)
    rep['plate_length'] = dict(how='the posted files simulated on plates of the shortest and longest length they are for, '
                                   'the plate rebuilt from files 1-3 for each', built_for=PY, right_for=P['py_range'])
    for PYv in P['py_range']:
        r_, b_ = variant(P, lines, PYv)
        rep['plate_length']['%.1f' % PYv] = r_
        bad += b_
    # ---- zero off, against the real state
    runs = [audit_offset_real([P['files']['A'], P['files']['A2'], P['files']['B']], S, o) for o in OFFSETS]
    abad = []
    for r in runs:
        if r['rapids_into_metal']:
            abad.append('offset %s: %d rapids reach metal, least clearance %.3f' % (r['offset'], r['rapids_into_metal'],
                                                                                   r['rapid_least_clearance_mm']))
        if r['plunges']:
            abad.append('offset %s: %d feed plunges into metal, worst %.3f at %s' % (
                r['offset'], len(r['plunges']), max(q['metal_mm'] for q in r['plunges']), r['plunges'][0]['at']))
        if r['T3_shank_least_mm'] is not None and r['T3_shank_least_mm'] < 0.0:
            abad.append('offset %s: T3 shank into metal' % r['offset'])
        if r['T3_shank_3d_least_mm'] is not None and r['T3_shank_3d_least_mm'] < 0.0:
            abad.append('offset %s: T3 shank into metal in 3D' % r['offset'])
    rep['zero_offset_audit'] = dict(
        how='4A, 4A2 and 4B replayed in order on the real plate (the state files 1-3 left, 0.1 grid) with the zero off by '
            'each offset (X, Y, Z; Z -0.5 = touched off 0.5 low, +0.5 and +0.15 = high): the existing cuts stay put, the new '
            'files move. Every rapid but a straight lift judged in 3D against the metal at that moment, every straight Z '
            'feed down against the metal over its tip (more than 0.1 fails), T3 shank radially and in 3D',
        runs=[dict(offset=r['offset'], rapids_into_metal=r['rapids_into_metal'],
                   rapid_least_clearance_mm=r['rapid_least_clearance_mm'], feed_plunges_into_metal=len(r['plunges']),
                   T3_shank_least_mm=r['T3_shank_least_mm'], T3_shank_3d_least_mm=r['T3_shank_3d_least_mm'],
                   worst=sorted(r['plunges'], key=lambda q: -q['metal_mm'])[:3])
              for r in runs], problems=abad)
    bad += abad
    sh = R['shank']
    rep['T3_shank_least_clearance_mm'] = round(min(sh), 3) if sh else None
    if sh and min(sh) < 0.05:
        bad.append('T3 shank within 0.05 of metal')
    rep['reach'] = dict(T1='deepest Z%.2f, flute %.0f, sticks out %.0f: the collet nut stays %.2f over the rear face, no '
                           'clamps' % (-(T + A.THRU_UNDER), A.T1_FLUTE, A.STICK_OUT, A.STICK_OUT - (T + A.THRU_UNDER)),
                        T3='deepest tip %.2f under the faced floor, cone %.2f' % (max(h['csk_depth'] for h in p['holes']),
                                                                                A.T3_CONE))
    print('  audits done, %.0f s' % (time.time() - t0))
    arrays = dict(st=st, metal_end=mat, lo=lo, part=part, frame_end=frame, changed=changed)
    return rep, bad, arrays


# ---------------------------------------------------------------- writing ---------------------------------------------
def extents(path, zmax=0.0):
    bx = C.cut_box(open(path).read().splitlines(), zmax)
    return dict(cut_x=[round(bx[0], 2), round(bx[1], 2)], cut_y=[round(bx[2], 2), round(bx[3], 2)], deepest_z=round(bx[4], 3))


def sheet(P, rep, arrays):
    """The arrays for sheet_leaf.py (matplotlib is in the gaze venv), then the picture."""
    S, p, F, T, PX, PY = P['S'], P['leaf'], P['F'], P['T'], P['PX'], P['PY']
    st = 2
    npz = os.path.join(STAGE, 'sheet_arrays.npz')
    free = A.sample(A.no_slivers(p['chf']), 0.2)
    feats = [(p['f2'](q['c']), name) for key, name in (('bores', 'bore %.1f' % P['bore']), ('windows', 'window 12.4'),
                                                         ('holes', '3.4 csk')) for q in p[key]]
    np.savez_compressed(npz, px=S['px'] * st, PX=PX, PY=PY, T=T,
                        after=np.where(arrays['metal_end'], -arrays['st'], np.nan)[::st, ::st],
                        through_after=(~arrays['metal_end'])[::st, ::st], free=free, outline=p['outline_pts'],
                        touch=np.array(P['touch'], float), touch_alt=np.array(P['touch_alt']['at'], float),
                        pocket=np.array([F['xL'] - R1, F['xw'] + R1, F['ys'] - R1, F['yf'], F['xr']], float),
                        names=json.dumps([os.path.basename(v) for k, v in P['files'].items() if k != 'ALL']),
                        info=json.dumps(dict(z_face=p['z_face'], box=p['box'], tape=rep['tape'], times=P['times'],
                                             z_free=-(T + A.THRU_UNDER), reach_x=-F['xL'], reach_yB=F['yB'],
                                             y_far=F['y_far'], keep=P['keep'], levels=F['nlev'],
                                             features=[list(c) for c, _ in feats], feature_names=[n for _, n in feats])))
    subprocess.run([GAZE_PY, '-I', os.path.join(HERE, 'sheet_leaf.py'), npz, HERE], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plate-t', type=float, default=10.30, help='the plate thickness as measured (default 10.30)')
    ap.add_argument('--plate-x', type=float, default=101.8, help='the plate width in X, the side turned like a page '
                                                                 '(default 101.8, as measured and as file 3 was built)')
    ap.add_argument('--plate-y', type=float, default=100.0, help='the plate front to back (default 100.0, not measured: '
                                                                 'the files are right from 0.5 less up to 102.5)')
    ap.add_argument('--bore', type=float, default=4.1, help='the sleeve bore (default 4.1, the design)')
    a = ap.parse_args()
    assert 9.5 <= a.plate_t <= 11.0 and 98.0 <= a.plate_x <= 102.5 and 98.0 <= a.plate_y <= 102.5, vars(a)
    t0 = time.time()
    stage = STAGE
    os.makedirs(stage, exist_ok=True)
    P = build(a.plate_x, a.plate_y, a.plate_t, a.bore, stage)
    print('built in %.0f s: %s' % (time.time() - t0, ', '.join('%s %.1f min' % (k, v[0]) for k, v in P['times'].items())))
    rep, bad, arrays = check(P, stage)
    p, F, S = P['leaf'], P['F'], P['S']
    out = dict(job='the left wing leaf from the rest of the 100 x 100 plate, file 4 (4A, 4A2 optional, 4B, and the all-in-one)',
               plate=[P['PX'], P['PY'], P['T']], part=p['src'],
               reading='Kai 2026-12-12: the flat strip with countersunk holes and a big hole is the left leaf, leaf_alu_L. '
                       'The STEP has three countersunk 3.4 holes, not four, a 4.1 sleeve bore and a 12.4 window',
               state=dict(how='files 1 and 2 simulated front up on a %.3f grid, the plate turned like a page (X -> %.2f - X), '
                              'file 3 simulated rear up; every piece of metal not joined to the plate border lifted out'
                              % (S['px'], P['PX']),
                          lifted_out=S['lifted_out'], foil_under_file3_freeing_slot=S['foil'],
                          rapids_of_files_1_to_3=S['rapids']),
               corners=P['candidates'], chosen=P['chosen'],
               placement=dict(corner='back-left', turn=p['turn'], leaf_x=[round(p['box'][0], 3), round(p['box'][2], 3)],
                              leaf_y=[round(p['box'][1], 3), round(p['box'][3], 3)], plate_left_outside_mm=EDGE_IN,
                              facing_depth_mm=round(F['depth'], 4), leaf_top_z=p['z_face'],
                              pocket=dict(x=[round(F['xL'] - R1, 3), round(F['xw'] + R1, 3)],
                                          y=[round(F['ys'] - R1, 3), 'the back edge'], levels=F['levels'],
                                          rows=len(F['rows']), step=F['step'], rows_start_y=F['rows'][0],
                                          slot_steps_down_at_y=round(F['yB'], 4)),
                              right_for_plate_y=P['py_range'], keep_outs=P['keep'],
                              whole_before_running=dict(x=list(P['whole'][0]), y=list(P['whole'][1]))),
               touch_off=dict(at=list(P['touch']), clear_mm=P['touch_clear'], second=P['touch_alt'],
                              where_the_clamps_pressed=P['touch_info']['where_the_clamps_of_files_1_to_3_pressed']),
               programs={k: os.path.join('hardware/cnc/plate10_100x100/nc', os.path.basename(v)) for k, v in P['files'].items()},
               extents={k: extents(v) for k, v in P['files'].items()},
               time_min={k: dict(cutting=v[0], tool_loads=v[1]) for k, v in P['times'].items()},
               problems=bad, checks=rep)
    if bad:
        moved = []
        old = [f for f in os.listdir(NC) if f.startswith('plate10_4_')]
        if old:
            dst = os.path.join(HERE, 'superseded', 'file4_before_a_failed_rebuild_%s' % time.strftime('%Y-%m-%d_%H%M%S'))
            os.makedirs(dst, exist_ok=True)
            for f in old:
                if not os.path.exists(os.path.join(dst, f)):
                    os.rename(os.path.join(NC, f), os.path.join(dst, f))
                    moved.append(f)
        out['programs_written'] = False
        out['older_file4_moved_out_of_nc'] = moved
        json.dump(out, open(os.path.join(HERE, 'check_leaf.json'), 'w'), indent=1, default=float)
        print('CHECKS FAILED, NOTHING WRITTEN to nc/:')
        for b in bad:
            print('  PROBLEM:', b)
        sys.exit(1)
    for k, v in P['files'].items():
        os.replace(v, os.path.join(NC, os.path.basename(v)))
    out['programs_written'] = True
    json.dump(out, open(os.path.join(HERE, 'check_leaf.json'), 'w'), indent=1, default=float)
    sheet(P, rep, arrays)
    print('check_leaf.json: no problems, %.0f s' % (time.time() - t0))
    print('  leaf X%.2f-%.2f Y%.2f-%.2f, top Z%.2f, facing %.3f in %d levels; touch off Z at X%d Y%d (second X%d Y%d)'
          % (p['box'][0], p['box'][2], p['box'][1], p['box'][3], p['z_face'], F['depth'], F['nlev'], P['touch'][0],
             P['touch'][1], P['touch_alt']['at'][0], P['touch_alt']['at'][1]))
    for k, v in P['files'].items():
        print('  %s: %.1f min, %d tool loads' % (os.path.basename(v), P['times'][k][0], P['times'][k][1]))
    print('  right for a plate %.1f to %.1f long; keep-outs: %.1f off the left edge, %.1f off the back'
          % (P['py_range'][0], P['py_range'][1], P['keep']['keep_x'], P['keep']['keep_y']))
    print('  tape under the leaf when freed %.0f mm2, under the frame after %.0f mm2'
          % (rep['tape']['under_the_leaf_when_freed_mm2'], rep['tape']['under_the_frame_after_mm2']))
    print('  rapids: %d judged, least clearance %.2f; zero-offset audit: %d problems; nothing else cut: %d cells'
          % (rep['rapids']['judged'], rep['rapids']['least_clearance_mm'], len(rep['zero_offset_audit']['problems']),
             rep['nothing_else_cut']['cells_cut_outside']))


if __name__ == '__main__':
    main()
