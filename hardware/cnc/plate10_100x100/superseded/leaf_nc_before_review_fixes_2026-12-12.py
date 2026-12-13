"""The left wing leaf (leaf_alu_L) from what is left of the 100 x 100 x 10.3 plate, in its back-left corner. The plate is
still rear face up on the tape where file 3 left it, and there are no clamps now: tape only.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/plate10_100x100/leaf_nc.py [--plate-t 10.30] [--plate-x 101.8]
                                                                                  [--plate-y 100.0] [--bore 4.1]

Three files, split as the reviewed leaves job splits them (../wing_alu5, job "leaves"): 4A faces the pocket and cuts the
sleeve bore, window, holes and countersinks; 4A2, optional, opens the bore to 4.14; 4B cuts the outline, LAST. The bore,
window, holes, countersinks, outline channel and freeing laps are alu5_lib's operations, unchanged, on the leaf placed on
the plate. The facing is new here: the leaf is 3.6 and the plate 10.3, so 6.7 comes off as a pocket open at the plate's
left and back edges. Each facing level first cuts the pocket's wall as a slot at the slot preset, then rows at the facing
preset that end in it. README.md, "File 4".

The plate's real state is rebuilt from files 1-3 as posted (files 1 and 2 from the front face, the page turn, file 3).
The new files are written to .stage_leaf/, simulated on it, checked (check_leaf.json, sheet_leaf.png) and moved into
nc/ only if every check passes. A failed check writes no program to nc/ and moves any older file 4 out of nc/ into
superseded/.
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
OFF_MAX = R1 + AIR + 1e-6     # 2.44: no tool centre further past a plate edge than this (block1's travel allows 2.5 and 4.5)
OUTLINE_OFF_MAX = 2.0         # file 4B, the outline: its outer channel loop runs 1.94 past the left and back edges
BACK_EXTRA = 0.4              # the facing rows start as if the plate were this much longer in Y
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
    (N.PAD + N.FACE_MARGIN), open to the plate's left and back edges. Levels as the reviewed facing (one level up to 2.0,
    else 1.9 at most); rows FACE_AREA / depth apart. The wall's tool-centre line runs from the left edge's air along the
    front wall, round the corner and up the right wall into the back edge's air."""
    xl, yf, xr, yt = p['box']
    depth = T - p['top']
    nlev = 1 if depth <= A.FACE_ONE_LEVEL + 1e-9 else int(math.ceil(depth / A.FACE_DZ - 1e-9))
    dl = depth / nlev
    step = min(A.FACE_STEP_MAX, round(A.FACE_AREA / dl, 3))
    levels = [round(-dl * (k + 1), 4) for k in range(nlev)]
    xL, yB = -(R1 + AIR), PY + R1 + AIR
    ys, xw = yf - RC, xr + RC
    slot = [BP.Prim('L', (xL, ys), (xr, ys)), BP.Prim('A', (xr, ys), (xw, yf), (xr, yf), True),
            BP.Prim('L', (xw, yf), (xw, yB))]
    rows, y = [], PY + BACK_EXTRA + R1 - step
    while True:
        rows.append(round(y, 4))
        if y - R1 <= ys + R1 + 1e-9:
            break
        y -= step
    xend = lambda y: xw if y >= yf else xr + math.sqrt(max(RC ** 2 - (yf - y) ** 2, 0.0))
    return dict(depth=depth, nlev=nlev, dl=dl, step=step, levels=levels, xL=xL, yB=yB, ys=ys, xw=xw, xr=xr, yf=yf,
                slot=slot, rows=rows, xend=xend, outer=(xw + R1, ys - R1))


def facing_op(g, F):
    """Each level: the wall as a slot, flat passes at most LEVEL apart at F_SLOT, stepping down only where the bit is
    off the plate (the slot's two ends); then rows along X at F_FACE from the back edge forward, each taking one step,
    turning at the left in the air and at the right in the slot. Back to the slot's left end through what the level has
    cleared, and down to the next."""
    xL, ys = F['xL'], F['ys']
    slot = F['slot']
    back = [q.reversed() for q in reversed(slot)]
    g.comment('a. FACING POCKET to Z%.2f, the leaf top: %d levels of %.4f. Each level the pocket wall as a slot, passes of '
              'at most %.1f at F%d, stepping down only off the plate, then %d rows %.3f apart along X at F%d, each one '
              'step, from the back edge forward. Open at the left and back edges'
              % (F['levels'][-1], F['nlev'], F['dl'], A.LEVEL, A.F_SLOT, len(F['rows']), F['step'], A.F_FACE))
    g.go_to(xL, ys)
    z_prev = 0.0
    for li, zl in enumerate(F['levels']):
        n = int(math.ceil((z_prev - zl) / A.LEVEL - 1e-9))
        n += n % 2                                    # an even number: every pass back at the left end, off the plate
        dz = (z_prev - zl) / n
        g.comment('facing level %d of %d, Z%.4f: the wall slot, %d passes of %.4f at F%d, then %d rows at F%d'
                  % (li + 1, F['nlev'], zl, n, dz, A.F_SLOT, len(F['rows']), A.F_FACE))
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
def holes_op(g, p, T, bore_d):
    """The leaves job's holes block (alu5_nc.build_one_sided), for the one leaf."""
    zf, z_thru, f2 = p['z_face'], -(T + A.THRU_UNDER), p['f2']
    for b in p['bores']:
        g.comment('b. %s - sleeve bore %.2f through: T1 helix r %.4f, %.2f a turn at F%d, a full turn at the bottom, '
                  'pecked every %.1f, then a spring pass' % (p['name'], bore_d, (bore_d - 2 * R1) / 2, A.HELIX_PITCH,
                                                              A.F_HELIX, A.PECK))
        A.helix(g, f2(b['c']), bore_d, zf + 0.2, z_thru, spring=True)
    for w in p['windows']:
        A.pocket_bore(g, f2(w['c']), w['d'], zf, z_thru, 'c. %s - window %.1f through, cleared as a pocket, no slug: %.1f a '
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
    lifted-out parts and the new pocket) and from the plate's edges; of those, the one nearest the leaf."""
    from scipy.ndimage import distance_transform_edt
    px = S['px']
    clear = S['full'] & ~P['pocket_mask']
    d = distance_transform_edt(clear, sampling=px)
    X, Y = np.meshgrid(np.arange(S['nx']) * px, np.arange(S['ny']) * px, indexing='ij')
    d = np.minimum(d, np.minimum(np.minimum(X, S['PX'] - X), np.minimum(Y, S['PY'] - Y)))
    best = None
    cx, cy = P['leaf'].get('centre')
    for x in range(1, int(S['PX'])):
        for y in range(1, int(S['PY'])):
            i, j = int(round(x / px)), int(round(y / px))
            if d[i, j] >= TOUCH_CLEAR - 1e-9:
                k = (math.hypot(x - cx, y - cy), -d[i, j])
                if best is None or k < best[0]:
                    best = (k, (x, y), float(d[i, j]))
    assert best, 'no uncut spot %.0f clear of every cut' % TOUCH_CLEAR
    return best[1], round(best[2], 2)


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
    zf, z_thru, z_skin = p['z_face'], -(T + A.THRU_UNDER), -(T - A.SKIN)
    bc = p['f2'](p['bores'][0]['c'])
    wc = p['f2'](p['windows'][0]['c'])
    part = ('PARTS - THE LEFT WING LEAF, leaf_alu_L.step, 41 x 16 x %.2f 6061, in the plate BACK-LEFT CORNER, %s: X%.2f to '
            'X%.2f, Y%.2f to Y%.2f, the sleeve bore at X%.2f Y%.2f, the window at X%.2f Y%.2f. Its underside is the plate '
            'front face, on the tape. Its top is the faced floor at Z%.2f, and the countersinks are on it'
            % (p['top'], 'not turned' if p['turn'] == 0 else 'turned %d quarter turns' % p['turn'], xl, xr, yf, yt,
               bc[0], bc[1], wc[0], wc[1], zf))
    zero = ('ZERO: X0 Y0 = THE PLATE FRONT-LEFT CORNER AS IT LIES, rear face up, the same corner and zero as file 3: if the '
            'plate has not moved, keep that XY zero. Z0 = THE REAR FACE, now up. TOUCH OFF Z AT X%d Y%d: uncut rear face, '
            'nothing cut under it, %.0f or more from every cut and edge, and no file 4 cuts within %.0f of it' %
            (tx, ty, TOUCH_CLEAR, TOUCH_CLEAR))
    measure = ('MEASURE FIRST: BUILT FOR A PLATE %.2f THICK, %.2f WIDE IN X AND %.2f FRONT TO BACK IN Y. The thickness sets '
               'the leaf thickness: if it is off by more than %.2f, rebuild with leaf_nc.py --plate-t T. Y sets where the '
               'back edge is for the facing: off by more than %.1f, rebuild with --plate-y Y' % (T, PX, PY, T_REBUILD,
                                                                                               Y_REBUILD))
    hold = ('HOLDING: TAPE ONLY, NO CLAMPS. The plate stays on the tape file 3 left it on, pressed down hard. Nothing may '
            'sit on the plate. Nothing may stand within %.1f of the plate left or back edge higher than the plate underside: '
            'the bit centre runs up to %.2f past those edges in the facing and %.2f in the outline, and the freeing laps cut '
            '%.2f into the board up to %.1f past them' % (2 * R1 + AIR + 0.05, R1 + AIR, R1 + A.STOCK + A.CHANNEL - EDGE_IN,
                                                       A.THRU_UNDER, 2 * R1 - EDGE_IN))
    cuts = ('THE CUTS: the facing pocket from the left edge to X%.2f and from Y%.2f to the back edge, to Z%.2f, open at '
            'the left and back edges, the bit running up to %.2f past them. Its front-right corner meets the ring file 3 '
            'left round the cap hole. Holes and outline through to Z%.2f' % (F['xw'] + R1, F['ys'] - R1, zf, R1 + AIR,
                                                                               z_thru))
    after_csk = ('the countersinks break out %.1f through the long edges and leave a knife edge there: break it with a file. '
                 'LEAF COUNTERSINKS: T3 is 0.1 short at the bottom of each, its cone being 1.54 and they 1.7 deep, so a '
                 'screw head can stand 0.1 proud: if that matters, open them by hand with a 90 deg countersink'
                 % (max(h['csk_r'] - min(abs(p['f2'](h['c'])[1] - yf), abs(yt - p['f2'](h['c'])[1]),
                                         abs(p['f2'](h['c'])[0] - xl), abs(xr - p['f2'](h['c'])[0])) for h in p['holes'])))
    if which == 'A':
        return [
            'WING LEFT LEAF from the rest of the 100 x 100 x %.2f plate - FILE 4A of 4A, 4B - THE PLATE REAR FACE UP, where '
            'file 3 left it - FACING POCKET, SLEEVE BORE, WINDOW, 3 HOLES, COUNTERSINKS - NOTHING IS FREED HERE: the '
            'outline is file 4B' % T,
            part, zero, measure, hold, cuts,
            'ORDER: T1 - a. the facing pocket, %d levels of %.4f: each level the wall as a slot, passes of %.1f at most at '
            'F%d, stepping down only off the plate, then %d rows %.3f apart along X at F%d from the back edge forward - '
            'b. the %.1f sleeve bore, pecked helix and a spring pass - c. the 12.4 window, cleared as a pocket, no slug - '
            'd. the three 3.4 holes, pecked helices. T3 - e. the three countersinks, 6.8 at the face'
            % (F['nlev'], F['dl'], A.LEVEL, A.F_SLOT, len(F['rows']), F['step'], A.F_FACE, P['bore']),
            'TOOLS: T1 Makera single-flute O-flute 3.175 x 12, then T3 90 deg chamfer 3.175: 2 tool loads. THE MACHINE '
            'STOPS AT THE TOOL CHANGE TO T3',
            'TIME: TIME_PLACEHOLDER',
            LUBE + '. Blow the chips out of the pocket between levels if they pack',
            'AFTER THIS FILE, BEFORE 4B: blow the chips out and push a 4 x 0.45 brass sleeve into the bore. It must turn '
            'freely. If it does not, run file 4A2 on the same zero, then try again. Then run 4B. README: '
            'hardware/cnc/plate10_100x100/README.md, File 4']
    if which == 'ALL':
        return [
            'WING LEFT LEAF from the rest of the 100 x 100 x %.2f plate - FILE 4, ALL IN ONE, the side as one program: 4A then '
            '4B, the same moves in the same order - THE PLATE REAR FACE UP, where file 3 left it - FACING POCKET, SLEEVE BORE, '
            'WINDOW, 3 HOLES, COUNTERSINKS, THEN THE OUTLINE LAST - TOOLS T1, T3, T1: 3 tool loads' % T,
            part, zero, measure,
            hold + '. At the end the tape is all that holds the leaf: about %.0f mm2 of its underside' % P['tape_leaf'],
            cuts,
            'ORDER: T1 - a. the facing pocket, %d levels of %.4f: each level the wall as a slot, passes of %.1f at most at '
            'F%d, stepping down only off the plate, then %d rows %.3f apart along X at F%d - b. the %.1f sleeve bore - c. the '
            '12.4 window, no slug - d. the three 3.4 holes. T3 - e. the countersinks. T1 again - f. the outline channel to %.1f '
            'over the bed, the finishing lap, then %d freeing laps: THE LEAF IS FREE AFTER THE LAST LAP'
            % (F['nlev'], F['dl'], A.LEVEL, A.F_SLOT, len(F['rows']), F['step'], A.F_FACE, P['bore'], A.SKIN, P['n_free']),
            'AT THE TOOL CHANGE BACK TO T1, before the outline: blow the chips out and push a 4 x 0.45 brass sleeve into the '
            'bore. It must turn freely. If it does, load T1 and carry on. If it does not, stop here, run file 4A2 on the same '
            'zero, try again, then run file 4B',
            'TOOLS: T1 Makera single-flute O-flute 3.175 x 12, T3 90 deg chamfer 3.175, then T1 again: THE MACHINE STOPS AT '
            'EACH TOOL CHANGE',
            'TIME: TIME_PLACEHOLDER', LUBE + '. Blow the chips out of the pocket between levels if they pack',
            'AFTER: lift the leaf off the tape. Deburr every edge and the hole mouths. ' + after_csk[0].upper() + after_csk[1:] +
            '. The frame is scrap']
    if which == 'A2':
        return [
            'WING LEFT LEAF on the 100 x 100 x %.2f plate - FILE 4A2, OPTIONAL - ONLY IF THE BRASS SLEEVE DOES NOT TURN '
            'FREELY IN ITS BORE AFTER FILE 4A - opens the sleeve bore to %.2f - THE PLATE REAR FACE UP, SAME SETUP AND '
            'ZERO AS 4A' % (T, P['bore'] + 0.04),
            part, zero, measure, hold,
            'ORDER: T1 helix round the bore at %.2f, from 0.2 over the faced floor to Z%.2f, then a spring pass. Try the '
            'sleeve again, then run 4B' % (P['bore'] + 0.04, z_thru),
            'TOOLS: T1 Makera single-flute O-flute 3.175 x 12: 1 tool load',
            'TIME: TIME_PLACEHOLDER', LUBE, 'AFTER: file 4B']
    return [
        'WING LEFT LEAF on the 100 x 100 x %.2f plate - FILE 4B of 4A, 4B - THE OUTLINE, LAST: the leaf is free when it '
        'ends - THE PLATE REAR FACE UP, SAME SETUP AND ZERO AS 4A' % T,
        part, zero, measure,
        hold + '. At the end the tape is all that holds the leaf: about %.0f mm2 of its underside' % P['tape_leaf'],
        'THE CUTS: the outline channel round the leaf from the faced floor Z%.2f to Z%.2f, %.1f over the bed, partly off the '
        'plate at the left and back, then the freeing laps to Z%.2f, %.2f into the tape' % (zf, z_skin, A.SKIN, z_thru,
                                                                                          A.THRU_UNDER),
        'ORDER: T1 cuts the outline channel %.1f wide, %.1f a lap, down to %.1f over the bed, and finishes the leaf wall '
        'while that skin holds it, then %d freeing laps at the finished size, %.1f a step, the last taking the last %.1f of '
        'metal and %.2f of tape: THE LEAF IS FREE AFTER THE LAST LAP' % (2 * R1 + A.CHANNEL, A.LEVEL, A.SKIN,
                                                                          P['n_free'], A.FREE_DZ, A.FREE_DZ, A.THRU_UNDER),
        'TOOLS: T1 Makera single-flute O-flute 3.175 x 12: 1 tool load',
        'TIME: TIME_PLACEHOLDER', LUBE,
        'AFTER: lift the leaf off the tape. Deburr every edge and the hole mouths. ' + after_csk[0].upper() + after_csk[1:] +
        '. The frame is scrap']


def fix_time(path):
    """alu5_nc.fix_time's words, without its semicolon."""
    mins, n = A.time_of(path)
    txt = open(path).read().replace('TIME_PLACEHOLDER', 'about %.0f min of cutting plus %d tool change%s, about %.0f min in '
                                    'all by the estimator, block1 nc_time.py. The Carvera own figure runs longer'
                                    % (mins, n, '' if n == 1 else 's', mins + n))
    open(path, 'w').write(txt)
    return round(mins, 1), n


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
    g.lines += ['G28', 'M30']
    H.Z_BOTTOM = z_bottom - 0.05
    H.check_travel(g.lines, os.path.basename(path), PX, PY)
    open(path, 'w').write('\n'.join(g.lines) + '\n')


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
    P['pocket_mask'] = pocket_mask(S, F)
    P['touch'], P['touch_clear'] = touch_spot(S, P)
    leaf_area = abs(BP.signed_area(p['outline_prims'])) - sum(math.pi * (q['d'] / 2) ** 2 for q in p['holes'] + p['bores'] +
                                                              p['windows'])
    P['tape_leaf'] = leaf_area
    z_thru, z_skin = -(T + A.THRU_UNDER), -(T - A.SKIN)
    P['n_free'] = len(A.levels(z_skin, z_thru + A.THRU_UNDER + A.FREE_DZ, A.FREE_DZ)) + 1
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
    A.outline_channels(g, [p], None, z_skin, z_thru)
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
def rules(lines, name, PX, PY, off_max):
    """Comment syntax, feeds, nothing down after a tool change before the first XY move, no rapid ending under Z1 (the
    first move into the work is a feed), every point of every move within off_max of the plate."""
    out = dict(bad_comment_lines=[], semicolons=0, fastest_xy_feed=0.0, fastest_z_rate=0.0, z_too_fast=[],
               down_after_M6_before_XY=[], rapid_ending_under_Z1=[], furthest_past_edge_mm=0.0, lowest_z=0.0)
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
            if qx is not None and qy is not None:
                past = max(-qx, qx - PX, -qy, qy - PY, 0.0)
                out['furthest_past_edge_mm'] = max(out['furthest_past_edge_mm'], round(past, 4))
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
    if out['bad_comment_lines'] or out['semicolons']:
        bad.append('%s: comments not plain, lines %s, %d semicolons' % (name, out['bad_comment_lines'][:5], out['semicolons']))
    if out['z_too_fast'] or out['fastest_xy_feed'] > 1200:
        bad.append('%s: a feed over 1200 or a Z rate over 600, lines %s' % (name, out['z_too_fast'][:5]))
    if out['down_after_M6_before_XY']:
        bad.append('%s: down after a tool change before an XY move, lines %s' % (name, out['down_after_M6_before_XY'][:5]))
    if out['rapid_ending_under_Z1']:
        bad.append('%s: rapids ending under Z1, lines %s' % (name, out['rapid_ending_under_Z1'][:5]))
    if out['furthest_past_edge_mm'] > off_max:
        bad.append('%s: a move %.3f past a plate edge, more than %.2f' % (name, out['furthest_past_edge_mm'], off_max))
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
    rapid is judged against what is cut at that moment: the bit's tip must clear the metal under it, and within 0.3 round
    it, by RAPID_CLEAR. A straight lift out of the bit's own cut is counted, not judged. Metal: a column whose top is over
    its underside (lo)."""
    RAPID_CLEAR = 0.3

    def __init__(self, sim):
        self.sim = sim
        self.pend, self.lifts, self.rapids = [], 0, []
        px = sim.px
        n = int(math.ceil((R1 + self.RAPID_CLEAR) / px))
        I, J = np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1), indexing='ij')
        m = (I * px) ** 2 + (J * px) ** 2 <= (R1 + self.RAPID_CLEAR) ** 2
        self.di, self.dj = I[m], J[m]

    def flush(self):
        blocks = []
        for tool, c in self.pend:
            if blocks and blocks[-1][0] == tool:
                blocks[-1][1].append(c)
            else:
                blocks.append((tool, [c]))
        for tool, cs in blocks:
            if tool == 1:
                self.sim.stamp(1, np.concatenate(cs))
            else:
                for c in cs:
                    self.sim.stamp(tool, c, check_shank=True)
        self.pend = []

    def clearance(self, pts):
        s = self.sim
        top = np.where(s.metal(), s.top, -1e9)
        zmin = float(pts[:, 2].min())
        if zmin - float(top.max()) >= self.RAPID_CLEAR + 1.0:
            return zmin - float(top.max())
        worst = 1e9
        for q in pts[::2]:
            i, j = s.ij(q[0], q[1])
            ii, jj = i + self.di, j + self.dj
            ok = (ii >= 0) & (ii < s.nx) & (jj >= 0) & (jj < s.ny)
            if ok.any():
                worst = min(worst, q[2] - float(top[ii[ok], jj[ok]].max()))
        return worst

    def run(self, mv):
        for tool, mode, pts, raw, ln in mv:
            if mode == 0:
                self.flush()
                if np.ptp(pts[:, 0]) < 1e-6 and np.ptp(pts[:, 1]) < 1e-6 and pts[-1, 2] >= pts[0, 2] - 1e-9:
                    self.lifts += 1
                    continue
                self.rapids.append((ln, self.clearance(pts)))
                continue
            c = pts[pts[:, 2] < 0.05]
            if len(c):
                self.pend.append((tool, c))
        self.flush()


def new_sim(S, top=None):
    return PSim(S['PX'], S['PY'], S['px'], S['top'] if top is None else top, S['lo'], S['T'])


def audit_offset_real(paths, S, off, px=0.1, plunge_ok=0.1):
    """alu5_lib.audit_offset, started from the plate's real state instead of a flat blank (the existing cuts stay where
    they are; the new files move by the offset). Every rapid but a straight lift is judged against the metal there at
    that moment; every straight Z feed down against the metal over its tip; T3's shank as the simulator tracks it."""
    from scipy.ndimage import maximum_filter, minimum_filter
    dx, dy, dz = off
    T = S['T']
    st = round(px / S['px'])
    met0 = (T + S['top'] - S['lo']) > EPS
    top0 = maximum_filter(np.where(met0, S['top'], -T), size=st + 1)[::st, ::st]
    lo0 = minimum_filter(np.where(met0, S['lo'], T), size=st + 1)[::st, ::st]
    sim = PSim(S['PX'], S['PY'], px, top0, lo0, T)
    rp = Replay(sim)
    res = dict(offset=list(off), rapids_into_metal=0, rapid_least_clearance_mm=None, plunges=[], T3_shank_least_mm=None)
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
                c = rp.clearance(pts)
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
                rp.pend.append((tool, c))
        rp.flush()
    sh = [s_[2] for s_ in sim.shank if s_[0] == 3]
    res['T3_shank_least_mm'] = round(min(sh), 3) if sh else None
    res['rapid_least_clearance_mm'] = round(least, 3)
    return res


def engagement(lines, ia, ib, S, F, step=0.05, gpx=0.025):
    """Level 1 of the facing, read from the posted file: the bit swept along each move over a fine map of the metal in
    that level's slab; the side cut is the metal removed over the distance moved. Rows and links (F_FACE) and the wall
    slot (F_SLOT) apart. Also the slot's passes: their depths, and where each step down is."""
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
    z1 = F['levels'][0]
    met = on & ((S['T'] + S['top'][np.ix_(I, J)] - S['lo'][np.ix_(I, J)]) > EPS) & (S['top'][np.ix_(I, J)] > z1 + EPS)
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


def slot_passes(lines, ia, ib, F, PX, PY):
    """The wall slot's passes in each level, read from the posted file: their Z, the cut each takes (the pass Z less the
    one before, the first against the floor above), and where each step down happens (it must be with the bit's edge
    off the plate)."""
    out, lev, z_prev, zf = [], None, 0.0, None
    x = y = z = None
    mode, f = 0, None
    for n, raw in enumerate(lines, 1):
        if raw.startswith('(facing level ') and ia <= n < ib:
            if lev:
                out.append(lev)
                z_prev = lev['level_z']
            lev = dict(level=len(out) + 1, level_z=float(re.search(r'Z(-[\d.]+)', raw).group(1)), passes=[], cuts=[],
                       steps_down_least_off_plate_mm=1e9)
            zf = z_prev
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
    z_prev = 0.0
    for lv in out:
        zs = [z_prev] + lv['passes']
        lv['cuts'] = [round(a - b, 4) for a, b in zip(zs[:-1], zs[1:])]
        lv['most_cut_in_one_pass_mm'] = max(lv['cuts'])
        lv['n_passes'] = len(lv['passes'])
        lv['passes'] = [round(v, 4) for v in lv['passes']]
        z_prev = lv['level_z']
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
    # ---- machine rules on each file
    rep['rules'] = {}
    for k, ls in lines.items():
        r, b = rules(ls, os.path.basename(P['files'][k]), PX, PY, OUTLINE_OFF_MAX if k == 'B' else OFF_MAX)
        if k == 'ALL':
            r['proof'] = P['proof_all']
        rep['rules'][k] = r
        bad += b
    rep['rules']['travel'] = ('block1 holes_nc.check_travel passed every file before it was written: every point of every '
                              'move over the plate plus %.1f in X and %.1f in Y, Z from +%.0f to %.2f'
                              % (H.TRAVEL_PAST, H.TRAVEL_PAST_Y, H.Z_TOP, -(T + A.THRU_UNDER) - 0.05))
    rep['rules']['off_plate_limits'] = dict(all_files_mm=round(OFF_MAX, 3), outline_file_4B_mm=OUTLINE_OFF_MAX,
                                            reading='a tool centre past a plate edge, the facing up to the reviewed 0.85 '
                                                    'clear of the face, the outline its outer channel loop')
    # ---- the nominal run, on the real state: 4A, then 4B; 4A2 apart on the state after 4A
    top0 = S['top']
    lo = S['lo']
    metal0 = (T + top0 - lo) > EPS
    sim = new_sim(S)
    rp = Replay(sim)
    mvA = C.moves_lines(lines['A'], 0.025)
    rp.run(mvA)
    after_A = sim.plate().copy()
    sA2 = new_sim(S, after_A)
    rp2 = Replay(sA2)
    rp2.run(C.moves_lines(lines['A2'], 0.025))
    LB = lines['B']
    mvB = C.moves_lines(LB, 0.025)
    marks = [i for i, l in enumerate(LB, 1) if l.startswith('(Freeing, all parts - lap down to Z')]
    stages = [('after 4A', None, None), ('after 4B channel and finishing lap', 1, marks[0])]
    for k, s0 in enumerate(marks):
        stages.append(('after freeing lap %d of %d' % (k + 1, len(marks)), s0, marks[k + 1] if k + 1 < len(marks) else len(LB) + 1))
    part_t, part_b, part = A.raster(p['solid'], p['f2'], PX + px / 2, PY + px / 2, px)
    assert part.shape == (nx, ny)
    din = distance_transform_edt(part, sampling=px)
    seed = np.unravel_index(np.argmax(din), din.shape)
    ii, jj = np.nonzero(part)
    m = int(round(7.0 / px))
    sl = (slice(max(ii.min() - m, 0), min(ii.max() + m + 1, nx)), slice(max(jj.min() - m, 0), min(jj.max() + m + 1, ny)))
    joins = []
    for name, a_, b_ in stages:
        if a_ is not None:
            rp.run([mm for mm in mvB if a_ <= mm[4] < b_])
        ok, lab, mat, cid = C.joined(lo, T + sim.plate(), sl, seed)
        joins.append(dict(stage=name, leaf_joined_to_the_frame=bool(ok)))
    rep['leaf_joined'] = joins
    if not all(j['leaf_joined_to_the_frame'] for j in joins[:-1]) or joins[-1]['leaf_joined_to_the_frame']:
        bad.append('the leaf is not joined until the last freeing lap and free after it: %s' % joins)
    st = sim.plate().copy()
    print('  simulated on the real plate, %.0f s' % (time.time() - t0))
    # rapids at the moment they run
    allr = rp.rapids
    rep['rapids'] = dict(how='each file run on the real plate in order (4A, 4B; 4A2 on the plate after 4A); before each rapid '
                             'the cuts so far are swept in, then the tip must clear the metal under the bit and within %.1f '
                             'round it by %.1f; straight lifts out of the bit own cut are counted, not judged'
                             % (Replay.RAPID_CLEAR, Replay.RAPID_CLEAR),
                         judged=len(allr) + len(rp2.rapids), straight_lifts=rp.lifts + rp2.lifts,
                         least_clearance_mm=round(min(c for _, c in allr + rp2.rapids), 3),
                         under_the_limit=[dict(line=n, clearance=round(c, 3)) for n, c in allr + rp2.rapids
                                          if c < Replay.RAPID_CLEAR])
    if rep['rapids']['under_the_limit']:
        bad.append('rapids within %.1f of metal: %s' % (Replay.RAPID_CLEAR, rep['rapids']['under_the_limit'][:5]))
    # ---- the finished leaf against the STEP
    hd = np.where(part, part_t - T, -T - A.THRU_UNDER)
    look_sl = np.zeros((nx, ny), bool)
    look_sl[sl] = True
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
                                    'as on the reviewed leaves (0.107 there). Accepted; on the 4B AFTER line',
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
    # each opening: where it is and its size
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
    # 4A2 on top of 4A
    b = p['bores'][0]
    c = p['f2'](b['c'])
    rr_ = np.hypot(X - c[0], Y - c[1])
    near = rr_ < 3.0
    thr2 = (T + sA2.plate() - lo) <= EPS
    fin['A2_optional'] = dict(bore_least_dia_after=round(2 * float(rr_[near & ~thr2 & (rr_ > 1.0)].min()), 3),
                              cuts_away_from_the_bore_cells=int(((sA2.plate() < after_A - 0.02) & ~(rr_ < 2.3)).sum()))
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
    leaf_cells = lab == leaf_lab
    rep['tape'] = dict(under_the_leaf_when_freed_mm2=round(float((leaf_cells & (lo <= 1e-3)).sum()) * px * px, 1),
                       under_the_frame_after_mm2=round(float((frame & (lo <= 1e-3)).sum()) * px * px, 1),
                       under_the_frame_before_file4_mm2=round(float((S['frame'] & (S['lo'] <= 1e-3)).sum()) * px * px, 1),
                       note='the leaf underside, its openings out, is the plate front face on the tape from file 3; no '
                            'clamps. The reviewed 5 mm leaves were freed on about 490 mm2 each')
    # ---- the touch-off spot
    tx, ty = P['touch']
    nearT = np.hypot(X - tx, Y - ty) <= TOUCH_R
    uncut_end = (np.abs(st) < 1e-6) & (lo <= 1e-3) & S['frame']
    anycut = ~(S['full']) | changed
    dcut = distance_transform_edt(~anycut, sampling=px)
    rep['touch_off'] = dict(at=[tx, ty], how='uncut rear face with nothing cut under it, within %.0f of the spot, before and '
                                             'after every file 4 cut' % TOUCH_R,
                            uncut_within_3_mm_at_the_end=bool(uncut_end[nearT].all()),
                            nearest_cut_mm=round(float(dcut[int(round(tx / px)), int(round(ty / px))]), 2),
                            off_edges_mm=[tx, round(PX - tx, 2), ty, round(PY - ty, 2)])
    if not rep['touch_off']['uncut_within_3_mm_at_the_end'] or rep['touch_off']['nearest_cut_mm'] < TOUCH_R:
        bad.append('the touch-off spot is not on clear uncut plate: %s' % rep['touch_off'])
    # ---- facing: the wall slot and the rows, read from the posted file
    LA = lines['A']
    ia = next(i for i, l in enumerate(LA, 1) if l.startswith('(=== a.'))
    ib = next(i for i, l in enumerate(LA, 1) if l.startswith('(=== b'))
    i2 = next(i for i, l in enumerate(LA, 1) if l.startswith('(facing level 2')) if F['nlev'] > 1 else ib
    sp = slot_passes(LA, ia, ib, F, PX, PY)
    eng = engagement(LA, ia, i2, S, F)
    rows_area = round(F['dl'] * eng['rows']['widest_side_cut_over_1mm'], 4)
    rep['feed_load'] = dict(
        facing_levels=dict(n=F['nlev'], depth_mm=round(F['dl'], 4), floor=F['levels'][-1], step_mm=F['step'],
                           preset='T1 aluminium adaptive F%d, one level up to 2.0, depth x step %.3f' % (A.F_FACE, A.FACE_AREA)),
        wall_slot=dict(per_level=[dict(level=l['level'], passes=l['n_passes'], most_cut_in_one_pass_mm=l['most_cut_in_one_pass_mm'],
                                       steps_down_least_off_plate_mm=l['steps_down_least_off_plate_mm']) for l in sp],
                       preset='T1 aluminium slot, 0.2 a level, F%d, full width' % A.F_SLOT,
                       measured_level_1=eng.get('slot')),
        rows_and_links=dict(measured_level_1=eng['rows'], depth_x_widest_mm2=rows_area,
                            limit_mm2=round(A.FACE_AREA * LOAD_OK, 4)),
        level_1_metal_left_inside_the_pocket_mm2=eng['metal_left_in_the_level_inside_the_pocket_mm2'],
        holes_bore_window_countersinks_outline='alu5_lib operations unchanged from the reviewed leaves job: helices 0.1 a '
                                               'turn F300 pecked every 0.5, the window 0.2 a level F500, countersinks 0.2 a '
                                               'step F600, the channel 0.2 a lap F500, freeing laps 0.2 a step F500')
    if max(l['most_cut_in_one_pass_mm'] for l in sp) > A.LEVEL + 1e-6:
        bad.append('a wall slot pass cuts more than %.1f: %s' % (A.LEVEL, sp))
    if min(l['steps_down_least_off_plate_mm'] for l in sp) < AIR - 1e-6:
        bad.append('a wall slot steps down less than %.2f off the plate: %s' % (AIR, sp))
    if rows_area > A.FACE_AREA * LOAD_OK:
        bad.append('the facing rows cut %.3f mm2, more than %.3f' % (rows_area, A.FACE_AREA * LOAD_OK))
    if eng['metal_left_in_the_level_inside_the_pocket_mm2'] > 0.05:
        bad.append('facing level 1 leaves %.3f mm2 of metal inside the pocket' % eng['metal_left_in_the_level_inside_the_pocket_mm2'])
    print('  checks on the leaf, %.0f s; zero-offset audits ...' % (time.time() - t0))
    # ---- zero off, against the real state
    runs = [audit_offset_real([P['files']['A'], P['files']['A2'], P['files']['B']], S, o) for o in A.OFFSETS]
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
    rep['zero_offset_audit'] = dict(
        how='4A, 4A2 and 4B replayed in order on the real plate (the state files 1-3 left, 0.1 grid) with the zero off by '
            'each offset (X, Y, Z; Z -0.5 = touched off 0.5 low): the existing cuts stay put, the new files move. Every '
            'rapid but a straight lift judged against the metal at that moment, every straight Z feed down against the '
            'metal over its tip (more than 0.1 fails), T3 shank tracked',
        runs=[dict(offset=r['offset'], rapids_into_metal=r['rapids_into_metal'],
                   rapid_least_clearance_mm=r['rapid_least_clearance_mm'], feed_plunges_into_metal=len(r['plunges']),
                   T3_shank_least_mm=r['T3_shank_least_mm'], worst=sorted(r['plunges'], key=lambda q: -q['metal_mm'])[:3])
              for r in runs], problems=abad)
    bad += abad
    sh = [s_[2] for s_ in sim.shank if s_[0] == 3]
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
                        touch=np.array(P['touch'], float),
                        pocket=np.array([F['xL'] - R1, F['xw'] + R1, F['ys'] - R1, F['yf'], F['xr']], float),
                        names=json.dumps([os.path.basename(v) for k, v in P['files'].items() if k != 'ALL']),
                        info=json.dumps(dict(z_face=p['z_face'], box=p['box'], tape=rep['tape'], times=P['times'],
                                             z_free=-(T + A.THRU_UNDER), reach=R1 + AIR, levels=F['nlev'],
                                             features=[list(c) for c, _ in feats], feature_names=[n for _, n in feats])))
    subprocess.run([GAZE_PY, '-I', os.path.join(HERE, 'sheet_leaf.py'), npz, HERE], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plate-t', type=float, default=10.30, help='the plate thickness as measured (default 10.30)')
    ap.add_argument('--plate-x', type=float, default=101.8, help='the plate width in X, the side turned like a page '
                                                                 '(default 101.8, as measured and as file 3 was built)')
    ap.add_argument('--plate-y', type=float, default=100.0, help='the plate front to back (default 100.0, not measured)')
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
    out = dict(job='the left wing leaf from the rest of the 100 x 100 plate, file 4 (4A, 4A2 optional, 4B)',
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
                              pocket=dict(x=[round(F['xL'] - R1, 3), round(F['xw'] + R1, 3)], y=[round(F['ys'] - R1, 3), P['PY']],
                                          levels=F['levels'], rows=len(F['rows']), step=F['step'])),
               touch_off=dict(at=list(P['touch']), clear_mm=P['touch_clear']),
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
    print('  leaf X%.2f-%.2f Y%.2f-%.2f, top Z%.2f, facing %.3f in %d levels; touch off Z at X%d Y%d'
          % (p['box'][0], p['box'][2], p['box'][1], p['box'][3], p['z_face'], F['depth'], F['nlev'], P['touch'][0],
             P['touch'][1]))
    for k, v in P['files'].items():
        print('  %s: %.1f min, %d tool loads' % (os.path.basename(v), P['times'][k][0], P['times'][k][1]))
    print('  tape under the leaf when freed %.0f mm2, under the frame after %.0f mm2'
          % (rep['tape']['under_the_leaf_when_freed_mm2'], rep['tape']['under_the_frame_after_mm2']))
    print('  rapids: %d judged, least clearance %.2f; zero-offset audit: %d problems; nothing else cut: %d cells'
          % (rep['rapids']['judged'], rep['rapids']['least_clearance_mm'], len(rep['zero_offset_audit']['problems']),
             rep['nothing_else_cut']['cells_cut_outside']))


if __name__ == '__main__':
    main()
