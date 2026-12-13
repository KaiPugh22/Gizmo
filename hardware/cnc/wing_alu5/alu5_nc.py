"""
The wings' 5 mm 6061 parts on the Z1: both front caps (two setups each), both leaves and both cassette clamps. The
wing CAM brief (hardware/cad/wings/docs/cam-brief-2026-12-11.md, sections 4, 5, 6 and the tool note) is the spec;
why each choice is what it is: README.md beside this file.

    ~/.local/share/crown-cad/bin/python -I alu5_nc.py                      # every job, default (smallest) blanks
    ~/.local/share/crown-cad/bin/python -I alu5_nc.py cap_R --stock 47.1 85 4.97
    ~/.local/share/crown-cad/bin/python -I alu5_nc.py leaves --stock 60 70 5.02

Jobs: cap_R, cap_L (one cap a blank, two setups), leaves (both leaves, faced to 3.6), clamps (both clamps, faced to
3.0), leaves_clamps (all four on one blank, two facing zones), clamps_3mm and clamp_3mm_one (both clamps, or one, from
3 mm sheet as it comes, not faced). --stock W L T is the blank as measured: X across, Y
long, thickness. Every program is simulated from the posted file and checked against the STEP before it is reported;
each job writes nc/<job>/*.cnc, check_<job>.json and sheet_<job>.png. Read from hardware/cad/wings/step on every build.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import alu5_lib as A                                 # noqa: E402
from alu5_lib import BP, H, R1, GIZMO               # noqa: E402

OUT = os.path.join(HERE, 'nc')
BAND, CLEAR = 5.0, 3.0             # clamps only in the front and back BAND; every cut stays CLEAR off it
EDGE_SIDE = 2.0                    # every channel at least this far inside the blank's left and right faces
PAD = 2 * R1 + A.STOCK + A.CHANNEL + 0.05          # outline to the channel's far edge: 4.575
WEB = 2.85                         # waste left standing between two parts' channels, so it stays one with the frame
GAP = 2 * PAD + WEB                # outline to outline: 12.0
FACE_MARGIN = 0.5                  # the facing runs this far past every channel
CLAMP_MAX = 14.0                   # clamps and their bolts no taller than this over the stock: the collet nut passes over
T_DESIGN = 5.0
SKIN_OVER_POCKET = 2.4            # the brief: the fan leaves at least 2.4 over the lightening pocket
LUBE = 'LUBRICANT: brush WD-40 or cutting fluid on the cut before each tool and again halfway, air blast on, M7'


def rot90(p, tx, ty):
    return (-p[1] + tx, p[0] + ty)


# ---------------------------------------------------------------- placing the parts ------------------------------
def place(p, x_left, y_mid, turn):
    """The part's STEP (x, y) into the blank: turned +90 deg if turn (its long side then runs along Y), its left edge at
    x_left, centred on y_mid. Sets p['f2'] and every loop the programs use."""
    x0, y0, x1, y1 = p['bbox']
    if turn:
        tx, ty = x_left + y1, y_mid - (x0 + x1) / 2
        f2 = lambda q, tx=tx, ty=ty: (-q[1] + tx, q[0] + ty)
        size = (y1 - y0, x1 - x0)
    else:
        tx, ty = x_left - x0, y_mid - (y0 + y1) / 2
        f2 = lambda q, tx=tx, ty=ty: (q[0] + tx, q[1] + ty)
        size = (x1 - x0, y1 - y0)
    p['f2'], p['size'], p['turn'] = f2, size, turn
    m = lambda prims: A.mapped(prims, f2, 1)
    w = p['outline']
    p['ch1'] = m(A.offset(w, R1 + A.STOCK))
    p['ch2'] = m(A.offset(w, R1 + A.STOCK + A.CHANNEL))
    p['chf'] = m(A.offset(w, R1))
    p['outline_pts'] = A.sample(m(BP.wire_prims(w)), 0.05)
    c = p['outline_pts'].mean(0)
    p['centre'] = (float(c[0]), float(c[1]))
    return p


def one_sided_layout(parts, stock, depths):
    """Parts side by side along X, each centred in Y, long side along Y. depths: facing depth (from the raw top) per
    part. Returns (W, L, T, zones)."""
    widths = []
    for p in parts:
        x0, y0, x1, y1 = p['bbox']
        turn = (x1 - x0) > (y1 - y0)
        widths.append(((y1 - y0) if turn else (x1 - x0), (x1 - x0) if turn else (y1 - y0), turn))
    W_need = sum(w for w, _, _ in widths) + GAP * (len(parts) - 1) + 2 * (PAD + EDGE_SIDE)
    L_need = max(l for _, l, _ in widths) + 2 * (PAD + FACE_MARGIN + CLEAR + BAND)
    W_need, L_need = math.ceil(W_need * 10) / 10, math.ceil(L_need * 10) / 10
    W, L, T = stock if stock else (W_need, L_need, T_DESIGN)
    if W < W_need - 1e-6 or L < L_need - 1e-6:
        raise SystemExit('the blank %.1f x %.1f is too small: these parts need %.1f x %.1f' % (W, L, W_need, L_need))
    x = (W - W_need) / 2 + PAD + EDGE_SIDE
    for p, (w, l, turn) in zip(parts, widths):
        place(p, x, L / 2, turn)
        p['x_span'] = (x, x + w)
        x += w + GAP
    # facing zones: everything to the shallowest depth, open both sides; a deeper group from its own edge to a wall
    # in the middle of the web next to it
    zones = [(0.0, W, 0.0, -(T - max(p['top'] for p in parts)), True, True)]
    for p in parts:
        p['z_face'] = -(T - p['top'])
    for p_top in sorted(set(p['top'] for p in parts), reverse=True)[1:]:
        grp = [p for p in parts if p['top'] == p_top]
        others = [p for p in parts if p['top'] > p_top]
        if max(q['x_span'][1] for q in others) < min(q['x_span'][0] for q in grp):
            xb = (max(q['x_span'][1] for q in others) + min(q['x_span'][0] for q in grp)) / 2
            zones.append((xb, W, -(T - max(p['top'] for p in parts)), -(T - p_top), False, True))
        else:
            xb = (max(q['x_span'][1] for q in grp) + min(q['x_span'][0] for q in others)) / 2
            zones.append((0.0, xb, -(T - max(p['top'] for p in parts)), -(T - p_top), True, False))
    return W, L, T, zones


# ---------------------------------------------------------------- headers ----------------------------------------
def header(lines):
    out = []
    for s in lines:
        s = '(%s)' % s
        assert s.count('(') == 1 and s.count(')') == 1 and ';' not in s, s
        out.append(s)
    return out + ['G90 G94', 'G17', 'G21']


def finish(g, path, W, L, z_bottom, dx=0.0):
    """Travel-check the program in the blank's frame (0..W), then write it with every X moved dx: the cap's setup 2 is
    posted with X0 on the right face (dx = -W), README "The turn"."""
    g.lines += ['G28', 'M30']
    A.check_m6_rule(g.lines, os.path.basename(path))      # after M6: the first move is G0 X Y Z, no Z on its own
    A.check_comments(g.lines, os.path.basename(path))     # one plain (...) at a line end, no ';'
    H.Z_BOTTOM = z_bottom - 0.05
    os.makedirs(os.path.dirname(path), exist_ok=True)
    H.check_travel(g.lines, os.path.basename(path), W, L)
    open(path, 'w').write('\n'.join(H.moved_x(g.lines, dx)))


def fix_time(path, title_idx=6):
    """Write the estimator's time into the header line that holds the TIME placeholder."""
    mins, n = A.time_of(path)
    txt = open(path).read().replace('TIME_PLACEHOLDER', 'about %.0f min of cutting plus %d tool change%s, about %.0f min '
                                    'in all by the estimator, the Carvera\'s own figure runs longer'
                                    % (mins, n, '' if n == 1 else 's', mins + n))
    open(path, 'w').write(txt)
    return round(mins, 1), n


# ---------------------------------------------------------------- one-sided jobs: leaves, clamps ---------------
def build_one_sided(job, parts, W, L, T, zones, bore_d, sheet=False, note=''):
    """sheet: the parts are the plate's own thickness (3 mm sheet for the clamps, 2026-12-13): no facing, the raw top
    is the part's top (README \"Clamps from 3 mm sheet\")."""
    d = os.path.join(OUT, job)
    z_thru = -(T + A.THRU_UNDER)
    z_skin = -(T - A.SKIN)
    names = ', '.join(p['name'] for p in parts)
    has_leaf = any(p['kind'] == 'leaf' for p in parts)
    where = ' / '.join('%s centre X%.1f Y%.1f%s' % (p['name'], p['centre'][0], p['centre'][1],
                                                   ', turned 90 deg' if p['turn'] else '') for p in parts)
    faced = ' / '.join('%s faced to %.1f, floor Z%.2f' % (k, t, -(T - t)) for k, t in
                      sorted(set((p['kind'], p['top']) for p in parts), key=lambda kt: -kt[1]))
    zone_txt = ' / '.join('X %.1f to %.1f from Z%.2f to Z%.2f, open %s' % (z[0], z[1], z[2], z[3],
                         'both sides' if z[4] and z[5] else ('left' if z[4] else 'right')) for z in zones)
    common = ['Z0 = THE RAW TOP OF THE PLATE, touched off on it - it stays in the clamp bands, so it can be found again. '
              'XY0 = THE BLANK FRONT-LEFT CORNER. The same zero for every file of this job',
              ('HOLDING: X-Fasten tape under the whole blank on a flat sacrificial board. CLAMPS ONLY in the front and back '
               '%.0f mm, Y 0..%.0f and Y %.1f..%.1f, no taller than %.0f over the plate. Every cut stays %.1f off them and %.1f '
               'inside the left and right faces' % (BAND, BAND, L - BAND, L, CLAMP_MAX, CLEAR, EDGE_SIDE)) if sheet else
              ('HOLDING: X-Fasten tape under the whole blank on a flat sacrificial board. CLAMPS ONLY in the front and back '
              '%.0f mm, Y 0..%.0f and Y %.1f..%.1f, no taller than %.0f over the plate. Nothing may stand at the left or '
              'right face higher than the faced floor: the facing bit reaches %.1f past them at the faced depth, and plunges with '
              'its edge %.2f clear of the face' % (BAND, BAND, L - BAND, L, CLAMP_MAX, 2 * R1 + A.FACE_IN_CLEAR + 0.05,
                                                   A.FACE_IN_CLEAR)),
              ('BUILT FOR A BLANK %.1f x %.1f x %.2f. MEASURE THE SHEET THICKNESS FIRST: the through depth is set from it. '
               'Anything from 2.85 to 3.25 makes a good clamp. If it is off by more than 0.03, rebuild: alu5_nc.py %s --stock '
               'W L T' % (W, L, T, job)) if sheet else
              ('BUILT FOR A BLANK %.1f x %.1f x %.2f. MEASURE THE PLATE THICKNESS FIRST: the faced tops are set from it. If '
              'it is off by more than 0.03, rebuild: alu5_nc.py %s --stock W L T' % (W, L, T, job)),
              'PARTS - %s. %s%s' % (where, 'NOT FACED: the sheet as it comes is the clamp, %.2f thick' % T if sheet else faced,
                                    note),
              'TIME_PLACEHOLDER',
              LUBE + '. README: hardware/cnc/wing_alu5/README.md']
    progs = {}
    face_title = ('Facing: rows along Y at F%d, %d rpm, one level per zone, depth x step = the library aluminium adaptive '
                  '%.1f x %.2f: %s. Each zone from an open side: the plunge %.2f clear of the face, the last row %.1f past the '
                  'far face' % (A.F_FACE, A.S_CUT, A.FACE_DZ, A.FACE_STEP,
                                ' / '.join('Z%.2f to Z%.2f at %.3f apart' % (z[2], z[3], min(A.FACE_STEP_MAX, round(
                                    A.FACE_AREA / (z[2] - z[3]), 3))) for z in zones), A.FACE_IN_CLEAR, A.FACE_OUT_PAST))

    def holes_block(g):
        for p in parts:
            zf = -(T - p['top'])
            f2 = p['f2']
            for b in p.get('bores', []):
                c = f2(b['c'])
                g.comment('%s - sleeve bore %.2f through: T1 helix r %.4f, %.2f a turn at F%d, a full turn at the bottom, '
                          'pecked every %.1f, then a spring pass' % (p['name'], bore_d, (bore_d - 2 * R1) / 2, A.HELIX_PITCH, A.F_HELIX, A.PECK))
                A.helix(g, c, bore_d, zf + 0.2, z_thru, spring=True)
            for w in p.get('windows', []):
                A.pocket_bore(g, f2(w['c']), w['d'], zf, z_thru, '%s - window %.1f through, cleared as a pocket, no slug: '
                              '%.1f a level, circles %.1f apart, F%d' % (p['name'], w['d'], A.LEVEL, A.POCKET_STEP, A.F_SLOT))
            hs = sorted(p['holes'], key=lambda h: f2(h['c'])[1])
            z0 = zf + (0.7 if sheet else 0.2)    # unfaced sheet: start 0.7 over the raw top, so a Z0 touched off 0.5
            g.comment('%s - %d x 3.4 through: T1 helix r %.4f, %.2f a turn at F%d, pecked: out to %.1f over the face every '
                      '%.1f for the air blast, a full turn at the bottom' % (p['name'], len(hs), (3.4 - 2 * R1) / 2,
                                                                             A.HELIX_PITCH, A.F_HELIX, z0 + 0.8 - zf, A.PECK))
            for h in hs:                         # low still enters in air. The peck lift is z0 + 0.8 (alu5_lib.helix)
                A.helix(g, f2(h['c']), h['d'], z0, z_thru)

    def csk_block(g):
        passes = {}
        for p in parts:
            zf = -(T - p['top'])
            for h in sorted(p['holes'], key=lambda h: p['f2'](h['c'])[1]):
                passes[p['name']] = A.countersink(g, p['f2'](h['c']), h['csk_r'], h['csk_depth'], zf,
                                                  '%s - countersink %.1f at the face, T3 circles at F%d'
                                                  % (p['name'], 2 * h['csk_r'], A.F_T3))
        return passes

    hand_after = ('AFTER: deburr every edge and the hole mouths. The countersinks that break out through an edge leave a '
                  'knife edge there: break it with a file' + ('. FITTING: the holes sit 3.0 from one long edge and 6.25 from '
                  'the other: mark the wide side, and fit it countersinks up, WIDE SIDE OUTBOARD, square over the cassette '
                  'spacer, away from the rear post' if sheet else '') + ('. LEAF COUNTERSINKS: T3 is 0.1 short at the bottom of each, '
                  'its cone being 1.54 and they 1.7 deep, so a screw head can stand 0.1 proud: if that matters, open them '
                  'by hand with a 90 deg countersink' if has_leaf else ''))
    if has_leaf:
        pa = os.path.join(d, '%s_A_face_bores_window_holes_csk_T1_T3.cnc' % job)
        pa2 = os.path.join(d, '%s_A2_OPTIONAL_open_bores_to_%.2f_T1.cnc' % (job, bore_d + 0.04))
        pb = os.path.join(d, '%s_B_outlines_LAST_T1.cnc' % job)
        g = A.G()
        g.lines = header(['WING %s, 5 mm 6061 - FILE A of A, then B - FACING, SLEEVE BORES, WINDOWS, HOLES, COUNTERSINKS - '
                          'BLANK %.1f x %.1f x %.2f, X x Y, LONG SIDE ALONG Y - ONE SETUP, THE PLATE AS IT COMES, either face '
                          'up - TOOLS T1 then T3: 2 tool loads' % (names.upper(), W, L, T)] + common[:4] +
                         ['ORDER: T1 faces each zone - %s - then per part the 4.1 sleeve bore, the 12.4 window and the three '
                          '3.4, T3 countersinks them. NOTHING IS FREED HERE: the outlines are file B' % zone_txt,
                          'AFTER THIS FILE, BEFORE B: push a 4 x 0.45 brass sleeve into each 4.1 bore. It must turn freely. '
                          'If it does not, run file A2 on the same zero, then try again. Then run B'] + common[4:])
        g.tool(1, A.S_CUT, 'T1 - Makera single-flute O-flute 3.175 x 12, aluminium: facing, bores, windows, holes')
        A.facing(g, zones, BAND + CLEAR, L - BAND - CLEAR, W, face_title)
        holes_block(g)
        g.end_tool()
        g.tool(3, A.S_CUT, 'T3 - 90 deg chamfer, 3.175: countersinks, aluminium chamfer preset')
        csk = csk_block(g)
        g.end_tool()
        finish(g, pa, W, L, z_thru)
        progs['A'] = pa
        g = A.G()
        g.lines = header(['WING %s - FILE A2, OPTIONAL - ONLY IF A BRASS SLEEVE DOES NOT TURN FREELY IN ITS 4.1 BORE AFTER '
                          'FILE A - opens every sleeve bore to %.2f - BLANK %.1f x %.1f x %.2f - SAME SETUP AND ZERO AS A - '
                          'TOOL T1: 1 tool load' % (names.upper(), bore_d + 0.04, W, L, T)] + common[:4] +
                         ['ORDER: T1 helix round each bore at %.2f, then a spring pass. Try the sleeves again, then B'
                          % (bore_d + 0.04), 'AFTER: file B'] + common[4:])
        g.tool(1, A.S_CUT, 'T1 - opening the sleeve bores')
        for p in parts:
            for b in p.get('bores', []):
                g.comment('%s - sleeve bore opened to %.2f' % (p['name'], bore_d + 0.04))
                A.helix(g, p['f2'](b['c']), bore_d + 0.04, -(T - p['top']) + 0.2, z_thru, spring=True)
        g.end_tool()
        finish(g, pa2, W, L, z_thru)
        progs['A2'] = pa2
        g = A.G()
        g.lines = header(['WING %s - FILE B of A, B - THE OUTLINES, LAST - BLANK %.1f x %.1f x %.2f - SAME SETUP AND ZERO AS A '
                          '- TOOL T1: 1 tool load' % (names.upper(), W, L, T)] + common[:4] +
                         ['ORDER: T1 cuts each outline channel 4.4 wide down to %.1f over the bed and finishes the wall while '
                          'that skin holds the part, then the freeing laps go round all the parts at the finished size, %.1f a '
                          'step, the last taking the last %.1f of metal and %.2f of tape' % (A.SKIN, A.FREE_DZ, A.FREE_DZ,
                                                                                          A.THRU_UNDER),
                          hand_after] + common[4:])
        g.tool(1, A.S_CUT, 'T1 - the outlines, LAST')
        A.outline_channels(g, parts, None, z_skin, z_thru)
        g.end_tool()
        finish(g, pb, W, L, z_thru)
        progs['B'] = pb
    else:
        pa = os.path.join(d, ('%s_ONE_FILE_holes_csk_outlines_T1_T3_T1.cnc' if sheet else
                              '%s_ONE_FILE_face_holes_csk_outlines_T1_T3_T1.cnc') % job)
        g = A.G()
        what = ('3 mm 6061 SHEET - ONE FILE - NO FACING - HOLES, COUNTERSINKS, THE OUTLINES LAST' if sheet else
                '5 mm 6061 - ONE FILE - FACING, HOLES, COUNTERSINKS, THE OUTLINES LAST')
        first = ('T1 bores the 3.4 holes' if sheet else 'T1 faces each zone - %s - and bores the 3.4 holes' % zone_txt)
        g.lines = header(['WING %s, %s - BLANK %.1f x %.1f '
                          'x %.2f, X x Y, LONG SIDE ALONG Y - ONE SETUP, THE PLATE AS IT COMES, either face up - TOOLS T1, '
                          'T3, T1 again: 3 tool loads' % (names.upper(), what, W, L, T)] + common[:4] +
                         ['ORDER: %s, then T3 countersinks them, then T1 cuts each '
                          'outline channel down to %.1f over the bed, finishes the wall while that skin holds, then the '
                          'freeing laps round all the parts, %.1f a step, the last taking the last %.1f of metal and %.2f of tape'
                          % (first, A.SKIN, A.FREE_DZ, A.FREE_DZ, A.THRU_UNDER), hand_after] + common[4:])
        g.tool(1, A.S_CUT, 'T1 - Makera single-flute O-flute 3.175 x 12, aluminium: %s' % ('holes' if sheet else 'facing, holes'))
        if not sheet:
            A.facing(g, zones, BAND + CLEAR, L - BAND - CLEAR, W, face_title)
        holes_block(g)
        g.end_tool()
        g.tool(3, A.S_CUT, 'T3 - 90 deg chamfer, 3.175: countersinks, aluminium chamfer preset')
        csk = csk_block(g)
        g.end_tool()
        g.tool(1, A.S_CUT, 'T1 - the outlines, LAST')
        A.outline_channels(g, parts, None, z_skin, z_thru)
        g.end_tool()
        finish(g, pa, W, L, z_thru)
        progs['ONE'] = pa
    times = {k: fix_time(v) for k, v in progs.items()}
    return progs, times, csk


# ---------------------------------------------------------------- the cap: two setups -----------------------------
def build_cap(job, p, W, L, T, strokes, fills, design):
    """Setup 1, underside up (the top face on the tape); setup 2, the blank turned like a page about its long (Y) side:
    X -> W - X, the front edge stays at the front."""
    d = os.path.join(OUT, job)
    f2 = p['f2']
    f1 = lambda q: (W - f2(q)[0], f2(q)[1])
    m1 = lambda prims: A.mapped(A.mapped(prims, f2, 1), lambda q: (W - q[0], q[1]), -1)
    z_thru, z_skin = -(T + A.THRU_UNDER), -(T - A.SKIN)
    side = 'RIGHT' if p['side'] == 'R' else 'LEFT'
    cen1 = f1(((p['bbox'][0] + p['bbox'][2]) / 2, (p['bbox'][1] + p['bbox'][3]) / 2))
    clamps = ('HOLDING: X-Fasten tape under the whole blank on a flat sacrificial board. CLAMPS ONLY in the front and back '
              '%.0f mm, Y 0..%.0f and Y %.1f..%.1f, no taller than %.0f over the plate. Every cut stays %.1f off them and %.1f '
              'inside the left and right faces' % (BAND, BAND, L - BAND, L, CLAMP_MAX, CLEAR, EDGE_SIDE))
    flip = ('THE TURN: like a page about the long side - the left and right faces swap, THE FRONT EDGE STAYS THE FRONT. '
            'X0 IS ON THE FACE MARKED X0 IN SETUP 1, NOW ON THE RIGHT: XY0 = THE FRONT-RIGHT CORNER AS THE BLANK NOW LIES, '
            'found the same way as in setup 1. Every X in setup 2 is negative. The same physical corner is the zero both '
            'times, so the blank width does not enter. The outline lands on the pockets to the two zero-findings. '
            'README, "The turn"')
    common_end = ['TIME_PLACEHOLDER', LUBE + '. README: hardware/cnc/wing_alu5/README.md']
    progs = {}
    # -- setup 1
    p1 = os.path.join(d, '%s_1_UNDERSIDE_UP_nut_pockets_holes_lightening_T1.cnc' % job)
    g = A.G()
    g.lines = header(['WING %s FRONT CAP, 5 mm 6061 - SETUP 1 of 2: THE UNDERSIDE UP, the top face on the tape - NUT POCKETS, '
                      'BLIND HOLES, LIGHTENING POCKET - BLANK %.1f x %.1f x %.2f, X x Y, LONG SIDE ALONG Y - TOOL T1: 1 tool '
                      'load' % (side, W, L, T),
                      'Z0 = THE PLATE FACE THAT IS UP NOW, the cap underside. It stays in the clamp bands. XY0 = THE BLANK '
                      'FRONT-LEFT CORNER. Mark this face U and the left side face X0 with a pen before you start: setup 2 '
                      'zeroes on that same side face',
                      clamps,
                      'BUILT FOR A BLANK %.2f x %.2f x %.2f: MEASURE IT. Any width of %.1f or more works as built, as both '
                      'setups zero on the X0 face. Rebuild with --stock only for a longer blank or another thickness. README, '
                      '"The turn"' % (W, L, T, W - EDGE_SIDE + 0.5),
                      'CAP - centre X%.1f Y%.1f in this setup, the column end at the back. Two square nut pockets 6.5 x 1.9 '
                      'deep, a blind 3.4 hole 3.0 deep from this face in each, then the lightening pocket 2.0 deep'
                      % cen1,
                      'ORDER: per nut pocket: the pocket, then its hole, then the lightening pocket, levels of %.1f, rows %.1f '
                      'apart, F%d, one finishing lap. Nothing goes through: the cap stays solid with the blank' %
                      (A.LEVEL, A.POCKET_STEP, A.F_SLOT),
                      'AFTER: blow the chips out. Leave the nuts out until the cap is off the tape. Then turn the blank '
                      'like a page for setup 2'] + common_end)
    g.tool(1, A.S_CUT, 'T1 - Makera single-flute O-flute 3.175 x 12, aluminium: nut pockets, blind holes, lightening pocket')
    nuts = sorted(p['nuts'], key=lambda n: f1(n['c'])[1], reverse=True)
    for n in nuts:
        c = f1(n['c'])
        A.square_pocket(g, c, n['half'], n['corner_r'], 0.0, -n['depth'], 'Nut pocket %.1f square, R%.2f corners, %.1f deep, '
                        'at X%.2f Y%.2f: %.1f a level, F%d' % (2 * n['half'], n['corner_r'], n['depth'], c[0], c[1], A.LEVEL,
                                                             A.F_SLOT))
        g.comment('its blind hole, %.1f, %.2f deep from the underside: T1 helix r %.4f, %.2f a turn at F%d, pecked every '
                  '%.1f, a full turn at the bottom' % (n['hole_d'], n['hole_depth'], (n['hole_d'] - 2 * R1) / 2, A.HELIX_PITCH,
                                                      A.F_HELIX, A.PECK))
        A.helix(g, c, n['hole_d'], -n['depth'] + 0.2, -n['hole_depth'])
    lt = p['light']
    reg_r = A.region(lt['outer'], lt['islands'], R1 + A.STOCK)
    reg_f = A.region(lt['outer'], lt['islands'], R1)
    m1r = lambda reg: [(m1(o), [m1(h) for h in hs]) for o, hs in reg]
    A.region_pocket(g, m1r(reg_r), m1r(reg_f), 0.0, -lt['depth'], 'Lightening pocket %.1f deep, %.1f in from the edge, round '
                    'the two R5 bosses' % (lt['depth'], 3.0))
    g.end_tool()
    finish(g, p1, W, L, -3.2)
    progs['1'] = p1
    # -- setup 2
    common2 = ['Z0 = THE TOP OF THE PLATE AS IT NOW LIES, the cap top face. It stays in the clamp bands. XY0 = THE BLANK '
               'FRONT-RIGHT CORNER AS IT NOW LIES: the face marked X0 in setup 1, and the front edge', clamps, flip,
               'CAP - centre X%.1f Y%.1f in this setup, the column end at the back. The same zero for 2a, 2b and 2c'
               % (p['centre'][0] - W, p['centre'][1])]
    m2 = lambda prims: A.mapped(prims, f2, 1)
    CH_OUT = A.T3_TIP                                  # the tip just outside the outline, so that a zero 0.5 low keeps
    CH_TIP = p['chamfer'] - A.T3_TIP + CH_OUT          # T3's shank clear: tip 1.0 + 0.5 < its 1.54 cone (README)
    p2a = os.path.join(d, '%s_2a_TOP_UP_chamfer_T3.cnc' % job)
    g = A.G()
    g.lines = header(['WING %s FRONT CAP - SETUP 2 of 2, FILE 2a: THE TOP UP, setup 1 underneath on the tape - THE 1.0 x 45 '
                      'TOP CHAMFER - BLANK %.1f x %.1f x %.2f - TOOL T3: 1 tool load' % (side, W, L, T)] + common2 +
                     ['ORDER: T3 round the outline, %.2f outside it, ramped laps %.1f a step down to a %.2f tip, then a flat '
                      'lap: the other half of the V is in the waste the outline takes in 2c' % (CH_OUT, A.T3_STEP, CH_TIP),
                      'AFTER: 2b, the engraving, if wanted, else straight to 2c'] + common_end)
    g.tool(3, A.S_CUT, 'T3 - 90 deg chamfer, 3.175: the top chamfer, aluminium chamfer preset')
    A.chamfer(g, m2(A.offset(p['outline'], CH_OUT)), CH_TIP, 0.0,
              'Top chamfer %.1f x 45: T3 tip %.2f deep, %.2f outside the outline, F%d' % (p['chamfer'], CH_TIP, CH_OUT, A.F_T3))
    g.end_tool()
    finish(g, p2a, W, L, z_thru, dx=-W)
    progs['2a'] = p2a
    p2b = os.path.join(d, '%s_2b_TOP_UP_engraving_fan_T2_OPTIONAL.cnc' % job)
    g = A.G()
    S = [np.c_[np.array([f2(q) for q in s[:, :2]]), s[:, 2]] for s in strokes]
    FL = [(np.array([f2(q) for q in P]), D) for P, D in fills]
    g.lines = header(['WING %s FRONT CAP - SETUP 2, FILE 2b, OPTIONAL, SKIP IT FREELY - THE FAN ENGRAVING, borderless - '
                      'BLANK %.1f x %.1f x %.2f - TOOL T2: 1 tool load' % (side, W, L, T),
                      'PICTURE: hardware/cad/wings/docs/engraving-caps.png, front cap panel, and engraving/cap_front.png%s. '
                      'Kai picked it 2026-12-11, option B: %s. %d filled star%s %s deep, %d rays %.2f deep at the star '
                      'running out to %.2f'
                      % (' - this is the LEFT cap: the picture mirrored left to right' if p['side'] == 'L' else '', design,
                         len(FL), '' if len(FL) == 1 else 's', '/'.join('%.2f' % D for _, D in FL), len(S),
                         max(s[:, 2].max() for s in S), min(s[:, 2].min() for s in S))] + common2 +
                     ['ORDER: T2 the star first, filled %.1f a level, rows %.2f apart then once round, then each ray depth '
                      'first, %.1f a level, F%d. It is the last carving: after the chamfer, before the outline, because an '
                      'engraving after the outline is cut lets the part push down - Kai, 2026-12-04'
                      % (A.ENG_STEP, A.HATCH, A.ENG_STEP, A.F_ENG), 'AFTER: 2c'] + common_end)
    g.tool(2, A.S_CUT, 'T2 - 30 deg V-bit, 0.3 tip: the fan engraving, aluminium engrave preset')
    A.engrave_fill(g, FL, 'The star on the pivot')
    A.engrave(g, S, g.pos[:2], 'The rays')
    g.end_tool()
    finish(g, p2b, W, L, z_thru, dx=-W)
    progs['2b'] = p2b
    p2c = os.path.join(d, '%s_2c_TOP_UP_outline_LAST_T1.cnc' % job)
    g = A.G()
    g.lines = header(['WING %s FRONT CAP - SETUP 2, FILE 2c: THE OUTLINE, LAST - BLANK %.1f x %.1f x %.2f - TOOL T1: 1 tool '
                      'load' % (side, W, L, T)] + common2 +
                     ['ORDER: T1 cuts the channel 4.4 wide down to %.1f over the bed, finishes the wall while that skin '
                      'holds, then frees the cap, %.1f a step, the last taking the last %.1f of metal and %.2f of tape'
                      % (A.SKIN, A.FREE_DZ, A.FREE_DZ, A.THRU_UNDER),
                      'AFTER: lift the cap off the tape, deburr the underside edge and the pocket rims, set the two square '
                      'nuts in with Loctite 638'] + common_end)
    g.tool(1, A.S_CUT, 'T1 - the outline, LAST')
    A.outline_channels(g, [p], 0.0, z_skin, z_thru)
    g.end_tool()
    finish(g, p2c, W, L, z_thru, dx=-W)
    progs['2c'] = p2c
    times = {k: fix_time(v) for k, v in progs.items()}
    return progs, times, S, FL, f1


# ---------------------------------------------------------------- checks ------------------------------------------
def through_ring(part, px, inner=2, outer=3):
    from scipy.ndimage import binary_dilation
    return binary_dilation(part, iterations=outer) & ~binary_dilation(part, iterations=inner)


def holes_mask(top_design, part, px):
    """Cells inside the outline where the design has no material: the openings."""
    from scipy.ndimage import binary_fill_holes
    filled = binary_fill_holes(part)
    return filled & ~part


def check_one_sided(job, parts, W, L, T, progs, csk):
    from scipy.ndimage import binary_erosion, minimum_filter, maximum_filter, grey_closing, binary_dilation
    px = 0.05
    sim = A.Sim(W, L, px)
    reps = {}
    seq = ['A', 'B'] if 'A' in progs else ['ONE']
    for k in seq:
        reps[k] = sim.run(progs[k])
    st = sim.top
    zt = np.full(st.shape, np.nan)
    part = np.zeros(st.shape, bool)
    for p in parts:
        t, b, m = A.raster(p['solid'], p['f2'], W, L, px)
        zt = np.where(m, t, zt)
        part |= m
    hd = np.where(part, zt - T, -T - A.THRU_UNDER)          # the design surface in program Z (no part: through)
    bad, rep = [], {}
    core = binary_erosion(part, iterations=2)
    hp_ok = minimum_filter(hd, size=3)
    over = core & (st < hp_ok - 0.02)
    rep['overcut_cells'] = int(over.sum())
    rep['overcut_worst_mm'] = round(float(np.max(np.where(over, hp_ok - st, 0))), 3)
    if over.sum():
        i, j = np.argwhere(over)[0]
        bad.append('overcut: %d cells, worst %.3f, e.g. X%.2f Y%.2f' % (over.sum(), rep['overcut_worst_mm'], i * px, j * px))
    # material left: against what a flat 3.175 can reach (grey closing of the design), and against the design itself
    reach = grey_closing(hd, footprint=A.disc(R1, px))
    holes = holes_mask(zt, part, px)
    look = binary_erosion(part | holes, iterations=2)
    csk_m = np.zeros(st.shape, bool)
    X, Y = np.meshgrid(np.arange(st.shape[0]) * px, np.arange(st.shape[1]) * px, indexing='ij')
    for p in parts:
        for h in p['holes']:
            c = p['f2'](h['c'])
            csk_m |= np.hypot(X - c[0], Y - c[1]) < h['csk_r'] + 0.1
    reach_ok = maximum_filter(np.maximum(reach, hd), size=3)   # a wall's own edge cell (0.05) is not material left
    miss = look & ~csk_m & (st > reach_ok + 0.03)
    rep['flat_left_cells'] = int(miss.sum())
    rep['flat_left_worst_mm'] = round(float(np.max(np.where(miss, st - reach_ok, 0))), 3)
    if miss.sum():
        i, j = np.argwhere(miss)[0]
        bad.append('material left that T1 could reach: %d cells, worst %.3f, e.g. X%.2f Y%.2f'
                   % (miss.sum(), rep['flat_left_worst_mm'], i * px, j * px))
    flat_tops = core & ~csk_m & ~binary_dilation(holes, iterations=2)
    rep['faced_top_left_max_mm'] = round(float(np.max(np.where(flat_tops, st - hd, -9))), 3)
    rep['faced_top_left_p99_mm'] = round(float(np.percentile((st - hd)[flat_tops], 99)), 3)
    csk_core = csk_m & core
    rep['countersink_left_max_mm'] = round(float(np.max(np.where(csk_core, st - hd, -9))), 3)
    rep['countersink_overcut_max_mm'] = round(float(np.max(np.where(csk_core, hd - st, -9))), 3)
    # through: a ring 0.1-0.15 outside every outline, and every opening
    ring = through_ring(part, px)
    nthru = ring & (st > -T + 1e-3)
    hole_core = binary_erosion(holes, iterations=2)
    nthru_h = hole_core & (st > -T + 1e-3)
    rep['outline_not_through_cells'] = int(nthru.sum())
    rep['openings_not_through_cells'] = int(nthru_h.sum())
    rep['openings_checked'] = '%d bores, %d windows, %d holes' % (sum(len(p.get('bores', [])) for p in parts),
                                                                  sum(len(p.get('windows', [])) for p in parts),
                                                                  sum(len(p['holes']) for p in parts))
    if nthru.sum() or nthru_h.sum():
        bad.append('not through: outline %d cells, openings %d cells' % (nthru.sum(), nthru_h.sum()))
    # fit: each bore's simulated diameter
    fits = []
    for p in parts:
        for b in p.get('bores', []):
            c = p['f2'](b['c'])
            rr = np.hypot(X - c[0], Y - c[1])
            ann = (rr > 1.0) & (rr < 3.0)
            cut = ann & (st <= -T + 1e-3)
            r_in = float(rr[ann & ~cut].min()) if (ann & ~cut).any() else 0
            fits.append(dict(part=p['name'], designed=b['d'], simulated_least_dia=round(2 * r_in, 3)))
    rep['sleeve_bores'] = fits
    if 'A2' in progs:                                     # the optional bore opening, on top of A and B
        s2 = A.Sim(W, L, px)
        s2.top = st.copy()
        r2 = s2.run(progs['A2'])
        if r2['rapid_xy_below_2'] or r2['rapid_end_below_1']:
            bad.append('A2 rapids low')
        after = []
        for p in parts:
            for b in p.get('bores', []):
                c = p['f2'](b['c'])
                rr = np.hypot(X - c[0], Y - c[1])
                ann = (rr > 1.0) & (rr < 3.0)
                after.append(round(2 * float(rr[ann & (s2.top > -T + 1e-3)].min()), 3))
        oth = (s2.top < st - 0.02) & ~np.any([np.hypot(X - p['f2'](b['c'])[0], Y - p['f2'](b['c'])[1]) < 2.2
                                               for p in parts for b in p.get('bores', [])], axis=0)
        rep['A2_optional_bores_after'] = dict(simulated_least_dia=after, cuts_anywhere_else_cells=int(oth.sum()))
        if oth.sum():
            bad.append('A2 cuts away from the bores')
    for f in fits:
        if f['simulated_least_dia'] < f['designed'] - 0.1:
            bad.append('sleeve bore small: %s' % f)
    # rapids, tools, reach
    rep['rapids'] = {k: dict(xy_below_Z2=r['rapid_xy_below_2'], ending_below_Z1=r['rapid_end_below_1']) for k, r in reps.items()}
    for k, r in reps.items():
        if r['rapid_xy_below_2'] or r['rapid_end_below_1']:
            bad.append('%s: rapids low' % k)
    deep = {}
    for r in reps.values():
        for t, z in r['deepest'].items():
            deep[t] = min(deep.get(t, 0), z)
    rep['deepest'] = {'T%d' % t: z for t, z in deep.items()}
    rep['T1_deepest_vs_flute'] = '%.2f under the plate top, flute %.0f, stick-out %.0f: the collet nut stays %.1f over the plate' \
                                 % (-deep[1], A.T1_FLUTE, A.STICK_OUT, A.STICK_OUT + deep[1])
    shank = [s for s in sim.shank if s[0] == 3]
    rep['T3_deepest_tip'] = deep.get(3)
    rep['T3_shank_least_clearance_mm'] = round(min(s[2] for s in shank), 3) if shank else None
    rep['reach'] = dict(T1='deepest %.2f under the raw top; flute %.0f, sticks out %.0f' % (-deep[1], A.T1_FLUTE, A.STICK_OUT),
                        T3='deepest tip %.2f under its own face (the faced top); cone %.2f long, then the plain 3.175 shank, '
                           'which the simulation keeps %.2f clear of metal (0.6 = nothing within 0.6)'
                           % (max(h['csk_depth'] for p in parts for h in p['holes']), A.T3_CONE,
                              rep['T3_shank_least_clearance_mm'] or 0.6))
    if shank and min(s[2] for s in shank) < 0.05:
        bad.append('T3 shank within 0.05 of metal')
    # every cut inside the blank, off the clamps; the facing alone runs past the left and right faces
    pts = {t: np.concatenate(v) for t, v in reps[seq[0]]['pts'].items()}
    for k in seq[1:]:
        for t, v in reps[k]['pts'].items():
            pts[t] = np.concatenate([pts.get(t, np.zeros((0, 3)))] + v)
    edge = []
    for t, c in pts.items():
        r_ = R1
        ylo = (c[:, 1] - r_ < BAND + CLEAR - 1e-6) | (c[:, 1] + r_ > L - BAND - CLEAR + 1e-6)
        edge.append(int(ylo.sum()))
    rep['cuts_in_clamp_bands'] = int(sum(edge))
    if sum(edge):
        bad.append('%d cutting points within %.1f of a clamp band' % (sum(edge), CLEAR))
    rep['travel'] = ('every move inside the blank plus 2.5 at the sides and 4.5 at the ends, Z +20 to %.2f (holes_nc.'
                     'check_travel refused nothing); the blank %.1f x %.1f fits the 200 x 200 bed' % (-(T + A.THRU_UNDER), W, L))
    order = [progs[k] for k in ('A', 'A2', 'B', 'ONE') if k in progs]
    summ, abad = A.audit(order, W, L, T)
    rep['zero_offset_audit'] = dict(how='the posted files replayed in order (A, A2, B) on a flat blank with the zero off by '
                                        'each offset below (X, Y, Z; Z -0.5 = touched off 0.5 low), 0.1 grid',
                                    runs=summ, problems=abad)
    bad += abad
    return rep, bad, sim, hd, part


def check_cap(job, p, W, L, T, progs, S, FL):
    from scipy.ndimage import binary_erosion, minimum_filter, maximum_filter, grey_closing, grey_opening, binary_dilation
    px = 0.05
    s1 = A.Sim(W, L, px)
    r1 = s1.run(progs['1'], xform=lambda x: W - x)          # setup 1 turned into setup 2's frame
    s2 = A.Sim(W, L, px)
    sx = lambda x: x + W                                   # setup 2 is posted with X0 on the right face
    r2a = s2.run(progs['2a'], xform=sx)
    s2e = A.Sim(W, L, px)                                   # the engraving alone
    r2b = s2e.run(progs['2b'], xform=sx)
    r2c = s2.run(progs['2c'], xform=sx)
    lo = -s1.top                                           # cut up from the underside, mm over the bed
    hi = T + s2.top                                        # cut down from the top, without the engraving
    hi_e = T + np.minimum(s2.top, s2e.top)
    t, b, part = A.raster(p['solid'], p['f2'], W, L, px)
    zt_rel = np.where(part, t - T_DESIGN, np.nan)          # top-referenced
    zb = np.where(part, b, np.nan)
    bad, rep = [], {}
    core = binary_erosion(part, iterations=2)
    # overcut from below and from above
    zb_ok = maximum_filter(np.where(part, zb, 99), size=3)
    ovb = core & (lo > zb_ok + 0.02)
    zt_ok = minimum_filter(np.where(part, zt_rel, -99), size=3)
    ovt = core & ((hi - T) < zt_ok - 0.02)
    rep['overcut_from_underside_cells'] = int(ovb.sum())
    rep['overcut_from_underside_worst_mm'] = round(float(np.max(np.where(ovb, lo - zb_ok, 0))), 3)
    rep['overcut_from_top_cells'] = int(ovt.sum())
    rep['overcut_from_top_worst_mm'] = round(float(np.max(np.where(ovt, zt_ok - (hi - T), 0))), 3)
    if ovb.sum() or ovt.sum():
        bad.append('overcut: underside %d cells, top %d cells' % (ovb.sum(), ovt.sum()))
    # material left underneath: what a flat 3.175 can reach from below (grey opening of the designed depth)
    dd = np.where(part, zb, 0.0)
    reach = grey_opening(dd, footprint=A.disc(R1, px))
    look = core
    reach_ok = minimum_filter(reach, size=3)                # a wall's own edge cell (0.05) is not material left
    miss = look & (lo < reach_ok - 0.03)
    rep['underside_left_T1_could_reach_cells'] = int(miss.sum())
    rep['underside_left_T1_could_reach_worst_mm'] = round(float(np.max(np.where(miss, reach_ok - lo, 0))), 3)
    if miss.sum():
        i, j = np.argwhere(miss)[0]
        bad.append('underside: material T1 could reach left, %d cells, worst %.3f, e.g. X%.2f Y%.2f'
                   % (miss.sum(), rep['underside_left_T1_could_reach_worst_mm'], i * px, j * px))
    tight = look & (dd - reach > 0.03)
    rep['underside_left_in_corners_tighter_than_T1'] = dict(cells=int(tight.sum()), area_mm2=round(float(tight.sum()) * px * px, 2),
                                                           volume_mm3=round(float(np.sum(np.where(tight, dd - reach, 0))) * px * px, 2),
                                                           grams=round(float(np.sum(np.where(tight, dd - reach, 0))) * px * px * 2.7e-3, 2))
    # the top: the chamfer and the flat
    topc = core & (np.abs(zt_rel) < 1e-6)
    rep['top_face_left_max_mm'] = round(float(np.max(np.where(topc, (hi - T) - zt_rel, -9))), 3)
    cham = core & (zt_rel < -1e-6)
    rep['chamfer_left_max_mm'] = round(float(np.max(np.where(cham & (lo < hi), (hi - T) - zt_rel, -9))), 3)
    rep['chamfer_overcut_max_mm'] = round(float(np.max(np.where(cham, zt_rel - (hi - T), -9))), 3)
    # blind holes: depth reached, and the skin over them
    X, Y = np.meshgrid(np.arange(lo.shape[0]) * px, np.arange(lo.shape[1]) * px, indexing='ij')
    hl = []
    for n in p['nuts']:
        c = p['f2'](n['c'])
        m = np.hypot(X - c[0], Y - c[1]) < n['hole_d'] / 2 - 0.1
        hl.append(dict(at=[round(c[0], 2), round(c[1], 2)], reached_mm_from_underside=round(float(lo[m].min()), 3),
                       designed=n['hole_depth'], skin_over_mm=round(float((hi_e - lo)[m].min()), 3)))
        if abs(float(lo[m].min()) - n['hole_depth']) > 0.03:
            bad.append('blind hole depth off: %s' % hl[-1])
    rep['blind_holes'] = hl
    # through all round
    ring = through_ring(part, px)
    nthru = ring & (lo < hi - 1e-3)
    rep['outline_not_through_cells'] = int(nthru.sum())
    if nthru.sum():
        bad.append('outline not through at %d cells' % nthru.sum())
    # the engraving: depth, against the design, the skin it leaves, where it sits
    eng = (s2e.top < -1e-3)
    rep['engraving_deepest_mm'] = round(float(-s2e.top.min()), 3)
    ideal = A.Sim(W, L, px)                                 # what an exact T2 makes of the json: rays and filled star
    for st_ in S:
        q = A.sample_polyline(st_, 0.02)
        ideal.stamp(2, np.c_[q[:, :2], -q[:, 2]])
    for P, D in FL:
        m_ = A.inside([np.vstack([P, P[:1]])], np.c_[X.ravel(), Y.ravel()]).reshape(X.shape)
        ideal.stamp(2, np.c_[X[m_], Y[m_], np.full(int(m_.sum()), -D)])
        ideal.stamp(2, np.c_[A.sample_polyline(np.c_[np.vstack([P, P[:1]]), np.full(len(P) + 1, D)], 0.02)[:, :2],
                             np.full(len(A.sample_polyline(np.c_[np.vstack([P, P[:1]]), np.full(len(P) + 1, D)], 0.02)), -D)])
    look_e = core & ~binary_dilation(~(np.abs(zt_rel) < 1e-6) & part, iterations=1)
    deeper = minimum_filter(ideal.top, size=3) - s2e.top          # past anything the design has within one cell
    shallower = minimum_filter(s2e.top, size=3) - ideal.top       # short of the design with one cell's give
    both = look_e & ((s2e.top < -1e-3) | (ideal.top < -1e-3))
    rep['engraving_vs_design'] = dict(deeper_than_design_max_mm=round(float(np.max(np.where(look_e, deeper, 0))), 3),
                                      shallower_than_design_max_mm=round(float(np.max(np.where(look_e, shallower, 0))), 3),
                                      cells_off_by_more_than_0_03=int((look_e & ((deeper > 0.03) | (shallower > 0.03))).sum()),
                                      mean_depth_error_mm=round(float(np.mean((s2e.top - ideal.top)[both])), 4),
                                      how='the posted 2b against the json swept by an exact T2 (rays sampled 0.02, the '
                                          'star centre over its polygon), same 0.05 grid, one cell of give: a V flank '
                                          'falls 0.19 a cell, so a bare cell-by-cell difference is grid noise')
    holes_m = np.zeros(part.shape, bool)
    for n in p['nuts']:
        c = p['f2'](n['c'])
        holes_m |= np.hypot(X - c[0], Y - c[1]) < n['half'] * 1.42 + 0.1
    light_m = part & ~holes_m & (lo > 1.95) & (lo < 2.05)
    th = np.where(part & eng & light_m, hi_e - lo, 99)
    rep['engraving_least_skin_over_lightening_pocket_mm'] = round(float(th.min()), 3)
    th_h = np.where(part & eng & holes_m, hi_e - lo, 99)
    rep['engraving_least_skin_over_nut_pockets_and_blind_holes_mm'] = round(float(th_h.min()), 3) if (part & eng & holes_m).any() else None
    rep['least_thickness_anywhere_mm'] = round(float(np.where(core, hi_e - lo, 99).min()), 3)
    from scipy.ndimage import distance_transform_edt
    dist_out = distance_transform_edt(part, sampling=px)
    rep['engraving_nearest_to_outline_mm'] = round(float(dist_out[eng].min()), 2)
    rep['engraving_nearest_to_chamfer_edge_mm'] = round(float(dist_out[eng].min()) - p['chamfer'], 2)
    rep['engraving_outside_the_top_face'] = int((eng & ~topc).sum())
    near = []
    for n in p['nuts']:
        c = p['f2'](n['c'])
        dd_ = np.hypot(X - c[0], Y - c[1])
        over = eng & (dd_ < n['hole_d'] / 2)
        near.append(dict(hole_at=[round(c[0], 2), round(c[1], 2)], nearest_cut_to_hole_axis_mm=round(float(dd_[eng].min()), 2),
                         deepest_cut_over_the_hole_mm=round(float(-s2e.top[over].min()), 3) if over.any() else 0.0,
                         skin_left_over_the_hole_mm=round(float((hi_e - lo)[dd_ < n['hole_d'] / 2 - 0.1].min()), 3)))
    rep['engraving_over_the_blind_holes'] = near
    if th.min() < SKIN_OVER_POCKET - 1e-3 or rep['least_thickness_anywhere_mm'] < 1.5 or (eng & ~topc).sum() \
            or rep['engraving_vs_design']['cells_off_by_more_than_0_03']:
        bad.append('engraving: skin over the pocket %.3f (brief: %.1f), least anywhere %.3f, %d cells off the top face, %d '
                   'cells off the design' % (th.min(), SKIN_OVER_POCKET, rep['least_thickness_anywhere_mm'],
                                             (eng & ~topc).sum(), rep['engraving_vs_design']['cells_off_by_more_than_0_03']))
    # rapids, reach, shank
    rr = dict(setup1=r1, s2a=r2a, s2b=r2b, s2c=r2c)
    rep['rapids'] = {k: dict(xy_below_Z2=r['rapid_xy_below_2'], ending_below_Z1=r['rapid_end_below_1']) for k, r in rr.items()}
    for k, r in rr.items():
        if r['rapid_xy_below_2'] or r['rapid_end_below_1']:
            bad.append('%s rapids low' % k)
    rep['deepest'] = {k: {'T%d' % t: z for t, z in r['deepest'].items()} for k, r in rr.items()}
    sh = [s for s in s2.shank if s[0] == 3]
    rep['T3_shank_least_clearance_mm'] = round(min(s[2] for s in sh), 3) if sh else None
    rep['reach'] = dict(T1='deepest 5.15 under the top in 2c (2.99 in setup 1); flute 12, sticks out 20: the collet nut stays '
                           '14.8 over the plate',
                        T3='the chamfer tip %.2f deep (%.2f with a zero 0.5 low); cone %.2f: the shank stays over the plate'
                           % (p['chamfer'], p['chamfer'] + 0.5, A.T3_CONE),
                        T2='deepest %.2f; cone 5.4' % rep['engraving_deepest_mm'])
    allpts = []
    for r in rr.values():
        for t, v in r['pts'].items():
            allpts += v
    c = np.concatenate(allpts)
    xs = W - c[:, 0]
    rep['cuts_in_clamp_bands'] = int(((c[:, 1] - R1 < BAND + CLEAR - 1e-6) | (c[:, 1] + R1 > L - BAND - CLEAR + 1e-6)).sum())
    rep['cuts_closer_than_2_to_the_side_faces'] = int(((c[:, 0] - R1 < EDGE_SIDE - 1e-6) | (c[:, 0] + R1 > W - EDGE_SIDE + 1e-6)).sum())
    if rep['cuts_in_clamp_bands'] or rep['cuts_closer_than_2_to_the_side_faces']:
        bad.append('cuts near the clamps or the side faces')
    # what the turn tolerates: the least distance from an underside feature to the outline
    und = (lo > 0.05) & part
    rep['turn_least_underside_feature_to_outline_mm'] = round(float(dist_out[und].min()), 2)
    rep['travel'] = ('every move inside the blank plus 2.5 at the sides and 4.5 at the ends, Z +20 to %.2f (holes_nc.'
                     'check_travel refused nothing)' % (-(T + A.THRU_UNDER)))
    s1a, b1 = A.audit([progs['1']], W, L, T)
    s2a, b2 = A.audit([progs['2a'], progs['2b'], progs['2c']], W, L, T, xforms=[sx, sx, sx])
    rep['zero_offset_audit'] = dict(how='each setup replayed on a flat blank with the zero off by each offset below (X, Y, Z; '
                                        'Z -0.5 = touched off 0.5 low), 0.1 grid; setup 2 as 2a, 2b, 2c in order',
                                    setup1=s1a, setup2=s2a, problems=b1 + b2)
    bad += b1 + b2
    return rep, bad, (lo, hi, hi_e, part)


# ---------------------------------------------------------------- pictures ----------------------------------------
def _font(n):
    from PIL import ImageFont
    return ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', n)


def panel(d, ox, oy, W, L, s, parts_pts, title, zones=None, extra=None, height=None, zero_x=0.0):
    px = lambda x, y: (ox + x * s, oy + (L - y) * s)
    d.rectangle([px(0, L), px(W, 0)], fill=(226, 228, 232), outline=(40, 40, 40), width=2)
    if zones:
        for z in zones:
            col = (205, 212, 225) if z[3] > -1.5 else (185, 195, 215)
            d.rectangle([px(z[0], L - BAND - CLEAR), px(z[1], BAND + CLEAR)], fill=col)
    for y0, y1 in ((0, BAND), (L - BAND, L)):
        d.rectangle([px(0, y1), px(W, y0)], fill=(250, 214, 190))
    if height is not None:
        pass
    for pts, name, col in parts_pts:
        d.polygon([px(*q) for q in pts[::2]], fill=col, outline=(40, 40, 40))
    if extra:
        extra(d, px)
    x0, y0 = px(zero_x, 0)
    d.ellipse([x0 - 5, y0 - 5, x0 + 5, y0 + 5], fill=(210, 0, 0))
    d.text((x0 - 10, y0 + 6), 'XY0', fill=(210, 0, 0), font=_font(12))
    d.text((ox, oy - 22), title, fill=(0, 0, 0), font=_font(13))
    d.text((px(0, L)[0] + 3, px(0, L)[1] + 2), 'clamps', fill=(150, 70, 20), font=_font(10))
    d.text((px(0, BAND)[0] + 3, px(0, BAND)[1] + 2), 'clamps', fill=(150, 70, 20), font=_font(10))


def heat(arr, mask, lo, hi):
    from PIL import Image
    a = np.clip((arr - lo) / (hi - lo), 0, 1)
    rgb = np.stack([40 + 200 * a, 60 + 180 * a, 90 + 150 * a], -1)
    rgb[~mask] = (250, 250, 250)
    return Image.fromarray(np.transpose(rgb, (1, 0, 2))[::-1].astype(np.uint8))


def picture_one_sided(job, parts, W, L, T, zones, sim, part, fn):
    from PIL import Image, ImageDraw
    s = 7.0
    img = Image.new('RGB', (int(2 * W * s) + 140, int(L * s) + 150), 'white')
    d = ImageDraw.Draw(img)

    def holes(dr, px):
        for p in parts:
            for key in ('holes', 'bores', 'windows'):
                for h in p.get(key, []):
                    c = p['f2'](h['c'])
                    r = h['d'] / 2
                    dr.ellipse([px(c[0] - r, c[1] + r), px(c[0] + r, c[1] - r)], fill='white', outline='black')
                    if key == 'holes':
                        r2 = h['csk_r']
                        dr.ellipse([px(c[0] - r2, c[1] + r2), px(c[0] + r2, c[1] - r2)], outline=(90, 90, 90))
            cx, cy = px(*p['centre'])
            dr.text((cx - 20, cy - 6), p['name'], fill=(0, 0, 120), font=_font(11))
    panel(d, 30, 60, W, L, s, [(p['outline_pts'], p['name'], (160, 172, 195)) for p in parts],
          '%s: blank %.1f x %.1f x %.2f, X x Y, either face up' % (job, W, L, T), zones, holes)
    st = sim.top
    im = heat(st, np.ones_like(part), -T - 0.2, 0.0).resize((int(W * s), int(L * s)))
    img.paste(im, (int(W * s) + 90, 60))
    d.text((int(W * s) + 90, 38), 'simulated cut, dark = deep (through)', fill=(0, 0, 0), font=_font(13))
    d.text((30, 10), 'Shaded: faced zones (darker = deeper). Orange: clamp bands, %.0f mm, cuts stay %.0f off them. Long side '
           'along Y.' % (BAND, CLEAR), fill=(0, 0, 0), font=_font(13))
    img.save(fn)
    return fn


def picture_cap(job, p, W, L, T, f1, S, FL, arrays, fn):
    from PIL import Image, ImageDraw
    lo, hi, hi_e, part = arrays
    s = 6.0
    img = Image.new('RGB', (int(4 * W * s) + 220, int(L * s) + 140), 'white')
    d = ImageDraw.Draw(img)
    mirror = lambda pts: np.c_[W - pts[:, 0], pts[:, 1]]

    def under(dr, px):
        for n in p['nuts']:
            c = f1(n['c'])
            h = n['half']
            dr.rectangle([px(c[0] - h, c[1] + h), px(c[0] + h, c[1] - h)], fill=(120, 130, 150), outline='black')
            r = n['hole_d'] / 2
            dr.ellipse([px(c[0] - r, c[1] + r), px(c[0] + r, c[1] - r)], fill=(60, 60, 60))
        dr.text((px(W / 2, L / 2)[0] - 40, px(W / 2, L / 2)[1]), 'UNDERSIDE UP', fill=(0, 0, 120), font=_font(12))

    def top(dr, px):
        for P, D in FL:
            dr.polygon([px(*q) for q in P], fill=(30, 30, 30))
        for st in S:
            for a, c in zip(st[:-1], st[1:]):
                dr.line([px(*a[:2]), px(*c[:2])], fill=(30, 30, 30), width=max(1, int(s * (0.3 + 2 * c[2] * A.T2_TAN))))
        dr.text((px(W / 2, L / 2)[0] - 25, px(W / 2, 8)[1]), 'TOP UP', fill=(0, 0, 120), font=_font(12))
    panel(d, 30, 60, W, L, s, [(mirror(p['outline_pts']), p['name'], (175, 185, 205))], 'setup 1: underside up, X0 face on the left',
          None, under)
    panel(d, 60 + W * s, 60, W, L, s, [(p['outline_pts'], p['name'], (175, 185, 205))],
          'setup 2: turned, XY0 front-RIGHT (the X0 face)', None, top, zero_x=W)
    ox = int(90 + 2 * W * s)
    img.paste(heat(-lo[::-1], part[::-1], -2.6, 0).resize((int(W * s), int(L * s))), (ox, 60))
    d.text((ox, 38), 'sim: underside, setup 1 view', fill=(0, 0, 0), font=_font(13))
    img.paste(heat(hi_e - T, np.ones_like(part) & (hi_e > lo), -1.0, 0).resize((int(W * s), int(L * s))), (ox + int(W * s) + 30, 60))
    d.text((ox + int(W * s) + 30, 38), 'sim: top, freed', fill=(0, 0, 0), font=_font(13))
    d.text((30, 10), '%s: blank %.1f x %.1f x %.2f. Setup 1 first, then turn about the long side: the front edge stays at '
           'the front, and XY0 stays on the same side face (left, then right). Orange: clamp bands.' % (job, W, L, T), fill=(0, 0, 0), font=_font(13))
    img.save(fn)
    return fn


# ---------------------------------------------------------------- jobs --------------------------------------------
def job_cap(side, stock):
    import json as _j
    p = A.load('cap', side)
    x0, y0, x1, y1 = p['bbox']
    w, l = y1 - y0, x1 - x0                          # turned: the 58.6 runs along Y
    W_need = math.ceil((w + 2 * (PAD + EDGE_SIDE)) * 10) / 10
    L_need = math.ceil((l + 2 * (PAD + CLEAR + BAND)) * 10) / 10
    W, L, T = stock if stock else (W_need, L_need, T_DESIGN)
    if W < W_need - 1e-6 or L < L_need - 1e-6:
        raise SystemExit('cap: the blank %.1f x %.1f is too small: it needs %.1f x %.1f' % (W, L, W_need, L_need))
    assert 4.7 <= T <= 5.3, T
    place(p, (W - w) / 2, L / 2, True)
    js = _j.load(open(os.path.join(A.ENGRAVING, 'cap_front.json')))
    strokes = [np.array(s, float) for s in js['strokes']]
    fills = [(np.array(P[:-1], float), float(P[-1])) for P in js.get('fills', [])]     # points, then the depth
    if side == 'L':                                   # the left cap is the mirror image: so is its engraving
        strokes = [np.c_[-s[:, 0], s[:, 1], s[:, 2]] for s in strokes]
        fills = [(np.c_[-P[:, 0], P[:, 1]], D) for P, D in fills]
    job = 'cap_%s' % side
    progs, times, S, FL, f1 = build_cap(job, p, W, L, T, strokes, fills, js['design'])
    rep, bad, arrays = check_cap(job, p, W, L, T, progs, S, FL)
    pic = picture_cap(job, p, W, L, T, f1, S, FL, arrays, os.path.join(HERE, 'sheet_%s.png' % job))
    out = dict(job=job, blank_mm=[W, L, T], needs_at_least=[W_need, L_need], part=p['src'],
               programs={k: os.path.relpath(v, GIZMO) for k, v in progs.items()},
               time_min={k: dict(cutting=t[0], tool_loads=t[1]) for k, t in times.items()},
               checks=rep, problems=bad, picture=os.path.relpath(pic, GIZMO),
               engraving_json=os.path.relpath(os.path.join(A.ENGRAVING, 'cap_front.json'), GIZMO),
               engraving_design=js['design'], engraving_chosen=js.get('chosen'),
               engraving_json_says_deepest=js['checks']['deepest_mm'])
    json.dump(out, open(os.path.join(HERE, 'check_%s.json' % job), 'w'), indent=1)
    return out


def job_small(job, kinds, stock, bore_d):
    parts = [A.load(k, s) for k in kinds for s in ('R', 'L')]
    W, L, T, zones = one_sided_layout(parts, stock, [p['top'] for p in parts])
    assert 4.7 <= T <= 5.3, T
    progs, times, csk = build_one_sided(job, parts, W, L, T, zones, bore_d)
    rep, bad, sim, hd, part = check_one_sided(job, parts, W, L, T, progs, csk)
    pic = picture_one_sided(job, parts, W, L, T, zones, sim, part, os.path.join(HERE, 'sheet_%s.png' % job))
    need = one_sided_layout([A.load(k, s) for k in kinds for s in ('R', 'L')], None, [])[:2]
    out = dict(job=job, blank_mm=[W, L, T], needs_at_least=list(need), parts=[p['src'] for p in parts],
               facing_zones=[dict(x=[round(z[0], 2), round(z[1], 2)], z_from=round(z[2], 3), z_to=round(z[3], 3),
                                  open=('both' if z[4] and z[5] else 'left' if z[4] else 'right')) for z in zones],
               programs={k: os.path.relpath(v, GIZMO) for k, v in progs.items()},
               time_min={k: dict(cutting=t[0], tool_loads=t[1]) for k, t in times.items()},
               countersink_passes={k: [[round(a, 3), round(b, 3)] for a, b in v] for k, v in csk.items()},
               checks=rep, problems=bad, picture=os.path.relpath(pic, GIZMO))
    json.dump(out, open(os.path.join(HERE, 'check_%s.json' % job), 'w'), indent=1)
    return out


def same_part_turned(pa, pb, W, L, px=0.05):
    """pb against pa turned 180 deg flat about its bounding-box centre, both rastered (top and bottom over the bed) into
    pa's place in the blank. pa must be placed. Equal to the grid when nothing differs by more than a cell's edge."""
    xa, ya = (pa['bbox'][0] + pa['bbox'][2]) / 2, (pa['bbox'][1] + pa['bbox'][3]) / 2
    xb, yb = (pb['bbox'][0] + pb['bbox'][2]) / 2, (pb['bbox'][1] + pb['bbox'][3]) / 2
    ta, ba, ma = A.raster(pa['solid'], pa['f2'], W, L, px)
    tb, bb, mb = A.raster(pb['solid'], lambda q: pa['f2']((xa + xb - q[0], ya + yb - q[1])), W, L, px)
    both = ma & mb
    from scipy.ndimage import binary_erosion
    core = binary_erosion(ma | mb, iterations=1)
    out = dict(how='the %s STEP turned 180 deg flat about its box centre, against the %s STEP, both rastered at %.2f'
                   % (pb['src'], pa['src'], px),
               cells_in_one_only=int((core & (ma != mb)).sum()),
               top_differs_max_mm=round(float(np.nanmax(np.abs(ta - tb)[both])), 4),
               bottom_differs_max_mm=round(float(np.nanmax(np.abs(ba - bb)[both])), 4),
               bbox_size=[round(pa['bbox'][2] - pa['bbox'][0], 3), round(pa['bbox'][3] - pa['bbox'][1], 3)],
               bbox_size_other=[round(pb['bbox'][2] - pb['bbox'][0], 3), round(pb['bbox'][3] - pb['bbox'][1], 3)])
    pr = []
    if out['cells_in_one_only'] or out['top_differs_max_mm'] > 0.02 or out['bottom_differs_max_mm'] > 0.02 or \
            max(abs(u - v) for u, v in zip(out['bbox_size'], out['bbox_size_other'])) > 1e-3 or pa['top'] != pb['top']:
        pr.append('differs: %s' % out)
    out['problems'] = pr
    return out


SHEET_T = (2.85, 3.25)            # 3 mm sheet the clamps accept as it comes (README "Clamps from 3 mm sheet")


def job_sheet(job, kinds, sides, stock):
    """Clamps from 3 mm sheet, not faced (Kai, 2026-12-13: "cut out from 3mm aluminium ... I've got some offcuts"). The
    sheet's raw top is the clamp's top: each STEP solid is lifted so its top sits at the sheet's top, whatever T is."""
    parts = [A.load(k, s) for k in kinds for s in sides]
    W_need, L_need = one_sided_layout([A.load(k, s) for k in kinds for s in sides], None, [])[:2]
    W, L, T, _ = one_sided_layout(parts, stock if stock else (W_need, L_need, 3.0), [])
    if not SHEET_T[0] <= T <= SHEET_T[1]:
        raise SystemExit('%s is for 3 mm sheet, %.2f to %.2f thick: %.2f given' % (job, SHEET_T[0], SHEET_T[1], T))
    from build123d import Location
    note, same = '', None
    if len(parts) == 1:                     # one clamp: it serves for either side, the left being the right turned 180
        same = same_part_turned(parts[0], A.load(kinds[0], 'L' if sides[0] == 'R' else 'R'), W, L)
        if same['problems']:
            raise SystemExit('%s: the left and right %s are not one part turned 180 deg: %s'
                             % (job, kinds[0], same['problems']))
        parts[0]['name'] = 'clamp L or R'
        note = ('. ONE CASSETTE CLAMP, FOR EITHER SIDE: the left and right are the same part, the left is the right '
                'turned 180 deg flat, checked against both STEPs on this build. Cut it for the LEFT: it fits as is')
    for p in parts:
        dz = T - p['top']
        p['solid'] = p['solid'].moved(Location((0, 0, dz)))
        p['top'] = T
        p['z_face'] = 0.0                       # the outline channels start at the raw top
    progs, times, csk = build_one_sided(job, parts, W, L, T, [], 4.1, sheet=True, note=note)
    rep, bad, sim, hd, part = check_one_sided(job, parts, W, L, T, progs, csk)
    # Unfaced sheet: the countersinks are cut from the raw top, so a Z0 touched off 0.5 low cuts them 0.5 deeper and T3's
    # shank meets the rim. Accepted only while that contact stays under 0.05 (README "Clamps from 3 mm sheet").
    runs = rep.get('zero_offset_audit', {}).get('runs', [])
    worst = min([r['T3_shank_least_mm'] for r in runs if r['T3_shank_least_mm'] is not None] or [0.0])
    if worst > -0.05:
        acc = [b for b in bad if b.endswith('T3 shank into metal')]
        bad = [b for b in bad if b not in acc]
        rep['accepted'] = dict(items=acc, why='Z0 touched off 0.5 low: the countersinks go 0.5 deeper (unfaced sheet) and '
                               'T3\'s shank touches the rim by %.3f at worst. Touch Z0 off on the sheet with paper' % -worst)
    pic = picture_one_sided(job, parts, W, L, T, [], sim, part, os.path.join(HERE, 'sheet_%s.png' % job))
    out = dict(job=job, blank_mm=[W, L, T], needs_at_least=[W_need, L_need], sheet_thickness_accepted=list(SHEET_T),
               parts=[p['src'] for p in parts], facing_zones=[], left_is_right_turned_180=same,
               programs={k: os.path.relpath(v, GIZMO) for k, v in progs.items()},
               time_min={k: dict(cutting=t[0], tool_loads=t[1]) for k, t in times.items()},
               countersink_passes={k: [[round(a, 3), round(b, 3)] for a, b in v] for k, v in csk.items()},
               checks=rep, problems=bad, picture=os.path.relpath(pic, GIZMO))
    json.dump(out, open(os.path.join(HERE, 'check_%s.json' % job), 'w'), indent=1)
    return out


JOBS = {'cap_R': lambda st, b: job_cap('R', st), 'cap_L': lambda st, b: job_cap('L', st),
        'leaves': lambda st, b: job_small('leaves', ['leaf'], st, b),
        'clamps': lambda st, b: job_small('clamps', ['clamp'], st, b),
        'leaves_clamps': lambda st, b: job_small('leaves_clamps', ['leaf', 'clamp'], st, b),
        'clamps_3mm': lambda st, b: job_sheet('clamps_3mm', ['clamp'], ('R', 'L'), st),
        'clamp_3mm_one': lambda st, b: job_sheet('clamp_3mm_one', ['clamp'], ('R',), st)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('jobs', nargs='*', default=list(JOBS), help='cap_R cap_L leaves clamps leaves_clamps clamps_3mm clamp_3mm_one (default: all)')
    ap.add_argument('--stock', nargs=3, type=float, metavar=('W', 'L', 'T'), help='the blank as measured: X, Y, thickness')
    ap.add_argument('--bore', type=float, default=4.1, help='the leaf sleeve bore (default 4.1, the design)')
    ap.add_argument('--band', type=float, default=None, help='clamp band at the front and back, mm (default 5.0); smaller for a short offcut held mainly by tape (Kai, 2026-12-13: a 29 x 46 offcut)')
    a = ap.parse_args()
    if a.band is not None:
        global BAND
        BAND = a.band
    if a.stock and len(a.jobs) != 1:
        raise SystemExit('--stock is one blank: name one job')
    res = []
    for j in a.jobs:
        r = JOBS[j](tuple(a.stock) if a.stock else None, a.bore)
        res.append(r)
        print(json.dumps(dict(job=r['job'], blank=r['blank_mm'], time=r['time_min'], problems=r['problems']), indent=None))
    sys.exit(1 if any(r['problems'] for r in res) else 0)


if __name__ == '__main__':
    main()
