"""
The programs for the nest (layout.json, from nest.py) on Kai's L-shaped 5 mm 6061 plate. Every toolpath is the
reviewed generators' own: wing_alu5/alu5_lib.py for the caps, leaves and clamps, wing_rack/rack_nc.py for the racks.
This file only places them, orders them across the plate and writes the headers. Why: README.md beside this file.

    ~/.local/share/crown-cad/bin/python -I nest_nc.py                 # from layout.json, then nest_check.py proves it
    ~/.local/share/crown-cad/bin/python -I nest_nc.py --t4-flute 5.45

Frames: the layout is in setup 2's view (top up), u 0..W from the left, the long straight face on the right. Setup 2
is posted with X0 on that face (X = u - W, every X negative); setup 1 sees the plate turned like a page, X = W - u,
X0 on the same face, now on the left. Y0 is the front edge both times.
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nest as NS                                    # noqa: E402
from nest import A, BP, RG, rot                      # noqa: E402
sys.path.insert(0, os.path.join(NS.GIZMO, 'hardware', 'cnc', 'wing_rack'))
import rack_nc as RN                                 # noqa: E402  the reviewed rack operations
import holes_nc as H                                 # noqa: E402  travel check (block1)

OUT = os.path.join(HERE, 'nc')
T4_SHANK_CLEAR = 0.2               # T4's shank this far over the raw top at the deepest level: README, "The racks"
CLAMP_TOP = 12.0                   # clamps no taller than this over the plate top: the racks' collet comes to 14.7
LUBE = 'LUBRICANT: brush WD-40 or cutting fluid on the cut before each tool and again halfway; before T4, a drop in each ' \
       'rack tip channel at every gap and again every 3 or 4 gaps; air blast on, M7'
README = 'README: hardware/cnc/wing_alu5_nest/README.md'
NUMW = r'([-+]?(?:\d+\.?\d*|\.\d+))'


# ---------------------------------------------------------------- placing ---------------------------------------
def place_alu(p, k, t, T):
    """An alu5 part (alu5_lib.load) turned k x 90 deg and moved t into the layout frame: the loops alu5's operations
    use (as alu5_nc.place does for its own turns)."""
    f2 = lambda q, k=k, t=t: (rot(k, q)[0] + t[0], rot(k, q)[1] + t[1])
    p['f2'] = f2
    m = lambda prims: A.mapped(prims, f2, 1)
    w = p['outline']
    p['ch1'] = m(A.offset(w, A.R1 + A.STOCK))
    p['ch2'] = m(A.offset(w, A.R1 + A.STOCK + A.CHANNEL))
    p['chf'] = m(A.offset(w, A.R1))
    p['outline_pts'] = A.sample(m(BP.wire_prims(w)), 0.05)
    c = p['outline_pts'].mean(0)
    p['centre'] = (float(c[0]), float(c[1]))
    if p['kind'] in NS.FACED_TOP:
        p['z_face'] = -(T - p['top'])
    p['turn'] = k
    return p


def xf_lines(lines, k, t):
    """G-code made in a part's own frame, turned k x 90 deg and moved t: X Y and I J turned, G2/G3 kept (a turn keeps
    the sense of every arc, so climb stays climb). Moves by arithmetic: the skill's 2026-12-04 note."""
    out, cur = [], [0.0, 0.0]
    for s in lines:
        if s.startswith('(') or not re.match(r'G[0123]\b', s):
            out.append(s)
            continue
        w = dict((a, float(v)) for a, v in re.findall(r'([XYZIJF])' + NUMW, s))
        g = s.split()[0]
        if 'X' in w or 'Y' in w:
            cur = [w.get('X', cur[0]), w.get('Y', cur[1])]
            x, y = rot(k, cur)
            xy = ' X%s Y%s' % (RN.f4(x + t[0]), RN.f4(y + t[1]))
        else:
            xy = ''
        z = ' Z%s' % RN.f4(w['Z']) if 'Z' in w else ''
        ij = ''
        if 'I' in w or 'J' in w:
            i, j = rot(k, (w.get('I', 0.0), w.get('J', 0.0)))
            ij = ' I%s J%s' % (RN.f4(i), RN.f4(j))
        f = ' F%d' % w['F'] if 'F' in w else ''
        out.append(g + xy + z + ij + f)
    return out


def explicit_feeds(lines):
    """Every G1/G2/G3 carries its feed, so a stretch can be moved between programs without losing it."""
    out, f = [], None
    for s in lines:
        m = re.search(r'\bF(\d+)', s)
        if m and re.match(r'G[123]\b', s):
            f = m.group(1)
        elif re.match(r'G[123]\b', s) and f is not None:
            s = s + ' F' + f
        out.append(s)
    return out


def swap_xy(lines):
    """Facing rows built along Y, made into rows along X: X and Y swapped (rows only: no arcs)."""
    out = []
    for s in lines:
        if s.startswith('(facing Z'):                   # the row comment names the stepping axis and the open edge
            s = s.replace(', X ', ', Y ').replace('from the right edge', 'from the back edge') \
                 .replace('from the left edge', 'from the front edge')
        if s.startswith('('):
            out.append(s)
            continue
        assert not re.match(r'G[23]\b', s), s
        out.append(re.sub(r'([XY])' + NUMW, lambda m: ('Y' if m.group(1) == 'X' else 'X') + m.group(2), s))
    return out


def raise_entries(lines):
    """The rack program enters its channels at Z0 and ramps from there. alu5's rule (its review, 2026-12-11) is every
    entry through the raw top from 0.5 over it, so a zero touched 0.5 low still plunges nothing. So each 'G1 Z0' entry
    becomes 'G1 Z0.5', then one extra lap of the same loop ramping 0.5 to 0 in air, then the rack's own path,
    unchanged. README, "The racks"."""
    out, i, n = [], 0, 0
    while i < len(lines):
        s = lines[i]
        if re.match(r'G1 Z0( |$)', s) and i >= 2 and lines[i - 1] == 'G0 Z1' and lines[i - 2].startswith('G0 X'):
            w = dict((a, float(v)) for a, v in re.findall(r'([XY])' + NUMW, lines[i - 2]))
            st = (w['X'], w['Y'])
            lap, j = [], i + 1
            while j < len(lines) and re.match(r'G1 X', lines[j]):
                q = dict((a, float(v)) for a, v in re.findall(r'([XY])' + NUMW, lines[j]))
                lap.append((q['X'], q['Y']))
                if math.dist(lap[-1], st) < 1e-3:
                    break
                j += 1
            if lap and math.dist(lap[-1], st) < 1e-3:
                pts = [st] + lap
                L = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(pts, pts[1:])])]
                out.append('G1 Z%s F%d' % (RN.f4(A.Z_RAMP0), RN.F_DOWN))
                for (x, y), l in zip(pts[1:], L[1:]):
                    out.append('G1 X%s Y%s Z%s F%d' % (RN.f4(x), RN.f4(y), RN.f4(A.Z_RAMP0 * (1 - l / L[-1])), RN.F_SLOT))
                n += 1
                i += 1
                continue
        out.append(s)
        i += 1
    return out


def rack_part(side, k, t):
    p = RG.Plate(side)
    return dict(kind='rack', side=side, name=p.name, plate=p, k=k, t=t, src=p.src)


def rack_chunk(fn, p, *args):
    """One rack operation from rack_nc, in the rack's own frame, then turned and moved onto the plate."""
    g = RN.G()
    g.pos = (None, None, RN.Z_TRAV)
    fn(g, *args)
    return raise_entries(explicit_feeds(xf_lines(g.lines, p['k'], p['t'])))


def splice(g, lines):
    g.lines += lines
    g.feed = None
    g.pos = (None, None, A.Z_TRAV)


# ---------------------------------------------------------------- headers ----------------------------------------
def facing(*a):
    """alu5's facing, plunging with the bit's edge NS.FACE_PLUNGE_CLEAR past the open face instead of alu5's 0.85: the
    plate's outer size is Kai's round figure, not measured. The library's file is not changed; its constant is set for
    the call and put back. README, "Facing"."""
    was = A.FACE_IN_CLEAR
    A.FACE_IN_CLEAR = NS.FACE_PLUNGE_CLEAR
    try:
        A.facing(*a)
    finally:
        A.FACE_IN_CLEAR = was


EDGE_NAME = {2: {'right long face': 'long face, on the right', 'foot left': 'foot end, on the left'},
             1: {'right long face': 'long face, on the left', 'foot left': 'foot end, on the right'}}


def header(lines):
    out = []
    for s in lines:
        s = '(%s)' % s.replace(' (', ', ').replace('(', '').replace(')', '')     # no parentheses inside a comment
        assert s.count('(') == 1 and s.count(')') == 1, s
        out.append(s)
    return out + ['G90 G94', 'G17', 'G21']


def finish(g, path, W, L, z_bottom, dx):
    """Travel-check in the layout frame, then post with every X moved dx."""
    g.lines += ['G28', 'M30']
    H.Z_BOTTOM = z_bottom - 0.05
    H.TRAVEL_PAST_Y = max(H.TRAVEL_PAST_Y, NS.FACE_PLUNGE_CLEAR + A.R1 + 0.5)    # the facing's plunge past the back edge
    os.makedirs(os.path.dirname(path), exist_ok=True)
    H.check_travel(g.lines, os.path.basename(path), W, L)
    open(path, 'w').write('\n'.join(H.moved_x(g.lines, dx)) + '\n')
    return path


def fix_time(path):
    mins, n = A.time_of(path)
    txt = open(path).read().replace('TIME_PLACEHOLDER', 'TIME: about %.0f min of moves plus %d tool load%s, about %.0f min '
                                    'in all by the estimator, rapids and feeds capped at 1200 and Z at 600; the Carvera\'s own '   # no bracket inside a comment
                                    'figure runs longer' % (mins, n, '' if n == 1 else 's', mins + n))
    open(path, 'w').write(txt)
    return round(mins, 1), n


# ---------------------------------------------------------------- the build --------------------------------------
def build(lay, t4_flute=RN.T4_FLUTE_LISTED, bore_d=4.1):
    PL = lay['plate']
    W, L, T = PL['W'], PL['L'], PL['T']
    NX, NY = PL['notch']
    z_thru, z_skin = -(T + A.THRU_UNDER), -(T - A.SKIN)
    zr_thru, zr_skin = round(-(T + RN.UNDER), 4), round(-(T - RN.SKIN), 4)
    alu, racks = [], []
    for q in lay['parts']:
        k, t = q['turn_deg'] // 90, tuple(q['offset'])
        if q['kind'] == 'rack':
            racks.append(rack_part(q['side'], k, t))
        else:
            alu.append(place_alu(A.load(q['kind'], q['side']), k, t, T))
    caps = [p for p in alu if p['kind'] == 'cap']
    leaves = [p for p in alu if p['kind'] == 'leaf']
    clamps = [p for p in alu if p['kind'] == 'clamp']
    if racks:
        if not 4.97 <= T <= 5.03:
            raise SystemExit('REFUSED: the racks need the plate 4.97 to 5.03 thick (brief, 5.0 +-0.03); it is %.2f. Rebuild '
                             'the layout without them: nest.py --no-racks' % T)
        RN.t4_gate(T, t4_flute)
        if t4_flute < -zr_thru + T4_SHANK_CLEAR - 1e-9:
            raise SystemExit('REFUSED: the teeth go %.2f deep and T4\'s flute is %.2f: its shank would come within %.2f of '
                             'the raw top. The flute must be %.2f or more (README, "The racks"). Nothing was written.'
                             % (-zr_thru, t4_flute, t4_flute + zr_thru, -zr_thru + T4_SHANK_CLEAR))
    zones = lay['judge']['zones']
    spots = lay['judge']['clamps']
    spots_txt = '; '.join('%s at X%.0f Y%.0f' % (EDGE_NAME[2].get(c['edge'], c['edge']), c['centre'][0] - W, c['centre'][1])
                          for c in spots)
    spots1_txt = '; '.join('%s at X%.0f Y%.0f' % (EDGE_NAME[1].get(c['edge'], c['edge']), W - c['centre'][0], c['centre'][1])
                           for c in spots)
    plate_txt = ('PLATE AS READ: %.0f x %.0f x %.2f 6061 with a %.0f x %.0f rectangle cut out of one corner, an L; the leg %.0f '
                 'wide along the long straight face, the foot %.0f deep across the back. MEASURE IT - its width, its length front '
                 'to back and the notch: the notch edges are kept %.1f clear of every cut, the outer edges %.1f; the '
                 'facing plunges %.1f past the back edge, so up to %.1f front to back is safe'
                 % (W, L, T, NX, NY, W - NX, L - NY, NS.EDGE_NOTCH, NS.EDGE_OUT, NS.FACE_PLUNGE_CLEAR,
                    L + NS.FACE_PLUNGE_CLEAR - 0.5))
    hold2 = ('HOLDING: X-Fasten tape under the whole plate on a flat board, plus clamps ONLY at the marked spots - %s - toes '
             'at most %.0f in from the edge, NO TALLER THAN %.0f OVER THE PLATE: the collet nut comes down to %.1f over it. '
             'Every cutter edge stays %.1f or more off them. The sheet picture shows them' %
             (spots_txt, NS.CLAMP_DEP, CLAMP_TOP, 20 + min(z_thru, zr_thru if racks else 0), NS.CLAMP_CLEAR))
    hold1 = hold2.replace(spots_txt, spots1_txt)
    turn = ('THE TURN: like a page about the long straight face - it goes from the left to the right, THE FRONT EDGE STAYS '
            'THE FRONT. XY0 = where that face meets the front edge, found the same way both times: front-LEFT corner in '
            'setup 1, front-RIGHT in setup 2, where every X is negative. The plate width never enters. ' + README)
    progs, info = {}, {}
    names = ', '.join(p['name'] for p in caps + racks + leaves + clamps)
    common_end = ['TIME_PLACEHOLDER', LUBE + '. ' + README]

    # ---- setup 1: the caps' undersides
    if caps:
        g = BP.G()
        p1 = os.path.join(OUT, '1_SETUP1_UNDERSIDE_UP_cap_pockets_T1.cnc')
        m1 = lambda prims: A.mapped(prims, lambda q: (W - q[0], q[1]), -1)
        g.lines = header(['WING NEST, 5 mm 6061 L PLATE - FILE 1, SETUP 1 of 2: THE CAP UNDERSIDE UP - %s: square nut pockets, '
                          'blind holes, lightening pocket - TOOL T1: 1 tool load' % ', '.join(p['name'] for p in caps).upper(),
                          'Z0 = THE PLATE FACE THAT IS UP NOW, it stays all round the parts. XY0 = THE FRONT-LEFT CORNER: the '
                          'plate\'s long straight face on the LEFT, the notch at the front RIGHT. Mark this face U and the long '
                          'face X0 with a pen before you start', plate_txt, hold1, turn,
                          'ORDER: per cap, each nut pocket then its blind 3.4 hole, then the lightening pocket, %.1f a level, F%d; '
                          'nothing goes through, nothing else is cut in this setup' % (A.LEVEL, A.F_SLOT),
                          'AFTER: blow the chips out, take the clamps off, peel the plate and turn it like a page for setup 2: '
                          'fresh tape under the whole plate'] + common_end)
        g.tool(1, A.S_CUT, 'T1 - Makera single-flute O-flute 3.175 x 12, aluminium: nut pockets, blind holes, lightening pockets')
        for p in caps:
            f1 = lambda q, p=p: (W - p['f2'](q)[0], p['f2'](q)[1])
            for n in sorted(p['nuts'], key=lambda n: f1(n['c'])[1], reverse=True):
                c = f1(n['c'])
                A.square_pocket(g, c, n['half'], n['corner_r'], 0.0, -n['depth'], '%s - nut pocket %.1f square, R%.2f, %.1f '
                                'deep at X%.2f Y%.2f' % (p['name'], 2 * n['half'], n['corner_r'], n['depth'], c[0], c[1]))
                g.comment('its blind hole, %.1f, %.2f deep from the underside: T1 helix, pecked every %.1f'
                          % (n['hole_d'], n['hole_depth'], A.PECK))
                A.helix(g, c, n['hole_d'], -n['depth'] + 0.2, -n['hole_depth'])
            lt = p['light']
            mm = lambda reg, p=p: [(m1(A.mapped(o, p['f2'], 1)), [m1(A.mapped(h, p['f2'], 1)) for h in hs]) for o, hs in reg]
            A.region_pocket(g, mm(A.region(lt['outer'], lt['islands'], A.R1 + A.STOCK)),
                            mm(A.region(lt['outer'], lt['islands'], A.R1)), 0.0, -lt['depth'],
                            '%s - lightening pocket %.1f deep, 3.0 in from the edge' % (p['name'], lt['depth']))
        g.end_tool()
        progs['1'] = finish(g, p1, W, L, -3.2, 0.0)

    # ---- setup 2
    s2 = ['Z0 = THE TOP OF THE PLATE AS IT NOW LIES, touched off on the raw top, which stays all round the parts. XY0 = THE '
          'FRONT-RIGHT CORNER: the long straight face marked X0, now on the RIGHT, and the front edge; the notch is at the '
          'front LEFT. EVERY X IS NEGATIVE. The same zero for every setup 2 file', plate_txt, hold2, turn,
          'PARTS - %s' % '; '.join('%s centre X%.1f Y%.1f' % (p['name'], p['centre'][0] - W, p['centre'][1]) for p in alu) +
          ''.join('; %s, teeth facing %s' % (r['name'], ['-X', '-Y', '+X', '+Y'][r['k']]) for r in racks)]
    tag = lambda s: 'WING NEST, 5 mm 6061 L PLATE - SETUP 2 of 2, THE TOP UP - ' + s
    # 2a: T1 - facing, rack tip channels, holes and bores (nothing freed)
    g = BP.G()
    p2a = os.path.join(OUT, '2a_SETUP2_facing_tip_channels_holes_bores_T1.cnc')
    ztxt = '; '.join('%s faced to %.1f from the %s face, rows along %s' % (z['name'], z['top'], z['side'],
                     'Y' if z['side'] in ('left', 'right') else 'X') for z in zones) or 'no facing'
    g.lines = header([tag('FILE 2a: FACING, RACK TIP CHANNELS, HOLES, BORES, WINDOWS - TOOL T1: 1 tool load')] + s2 +
                     ['ORDER: T1 faces each leaf, then each clamp - %s; each zone plunges in air %.2f past its open face and '
                      'runs %.1f past it: nothing may stand there; each rack\'s tip channel through, 4.4 wide, ramped 0.2 '
                      'a lap; the leaf sleeve bores - pecked helix and a spring pass - windows, cleared as pockets, no slug - and '
                      '3.4 holes, the clamp 3.4 holes, the rack 3.2 holes as pecked plunges. NOTHING IS FREED'
                      % (ztxt, NS.FACE_PLUNGE_CLEAR, NS.FACE_RUN),
                      'AFTER: push a 4 x 0.45 brass sleeve into each leaf bore: it must turn freely. If not, run 2a2 on the '
                      'same zero. Then 2b' if leaves else 'AFTER: 2b'] + common_end)
    g.tool(1, A.S_CUT, 'T1 - Makera single-flute O-flute 3.175 x 12, aluminium: facing, tip channels, holes')
    for z in sorted(zones, key=lambda z: -z['top']):
        u0, y0, u1, y1 = z['rect']
        zt = -(T - z['top'])
        title = ('%s - facing to %.1f thick, Z%.2f, from the %s face, rows at F%d, depth x step = the library aluminium '
                 'adaptive' % (z['name'], z['top'], zt, z['side'], A.F_FACE))
        if z['side'] in ('left', 'right'):
            zn = (z['edge'], u1, 0.0, zt, True, False) if z['side'] == 'left' else (u0, z['edge'], 0.0, zt, False, True)
            facing(g, [zn], y0, y1, W, title)
        else:
            gs = BP.G()
            zn = (z['edge'], y1, 0.0, zt, True, False) if z['side'] == 'front' else (y0, z['edge'], 0.0, zt, False, True)
            facing(gs, [zn], u0, u1, L, title)
            splice(g, swap_xy(gs.lines))
    for r in racks:
        splice(g, rack_chunk(RN.tip_channel_op, r, r['plate'], zr_thru))
    g.spindle(A.S_CUT)
    for p in leaves + clamps:
        zf, f2 = p['z_face'], p['f2']
        for b in p.get('bores', []):
            g.comment('%s - sleeve bore %.2f through: T1 helix, %.2f a turn at F%d, pecked every %.1f, a spring pass'
                      % (p['name'], bore_d, A.HELIX_PITCH, A.F_HELIX, A.PECK))
            A.helix(g, f2(b['c']), bore_d, zf + 0.2, z_thru, spring=True)
        for w in p.get('windows', []):
            A.pocket_bore(g, f2(w['c']), w['d'], zf, z_thru, '%s - window %.1f through, cleared as a pocket, no slug'
                          % (p['name'], w['d']))
        g.comment('%s - %d x 3.4 through: T1 helix, pecked every %.1f' % (p['name'], len(p['holes']), A.PECK))
        for h in sorted(p['holes'], key=lambda h: f2(h['c'])[1]):
            A.helix(g, f2(h['c']), h['d'], zf + 0.2, z_thru)
    for r in racks:
        splice(g, rack_chunk(RN.holes_op, r, r['plate'], zr_thru))
    g.end_tool()
    progs['2a'] = finish(g, p2a, W, L, min(z_thru, zr_thru), -W)
    if leaves:
        g = BP.G()
        p = os.path.join(OUT, '2a2_SETUP2_OPTIONAL_open_leaf_bores_to_%.2f_T1.cnc' % (bore_d + 0.04))
        g.lines = header([tag('FILE 2a2, OPTIONAL - ONLY IF A BRASS SLEEVE DOES NOT TURN FREELY IN ITS LEAF BORE AFTER 2a - '
                              'opens every leaf bore to %.2f - TOOL T1: 1 tool load' % (bore_d + 0.04))] + s2 +
                         ['ORDER: T1 helix round each bore at %.2f, then a spring pass' % (bore_d + 0.04),
                          'AFTER: try the sleeves again, then 2b'] + common_end)
        g.tool(1, A.S_CUT, 'T1 - opening the sleeve bores')
        for q in leaves:
            for b in q['bores']:
                g.comment('%s - sleeve bore opened to %.2f' % (q['name'], bore_d + 0.04))
                A.helix(g, q['f2'](b['c']), bore_d + 0.04, q['z_face'] + 0.2, z_thru, spring=True)
        g.end_tool()
        progs['2a2'] = finish(g, p, W, L, z_thru, -W)
    # 2b: T4 - the rack teeth
    cache = {}
    if racks:
        g = BP.G()
        p2b = os.path.join(OUT, '2b_SETUP2_rack_teeth_T4.cnc')
        lv = RN.levels(zr_thru, RN.AP_T4)
        g.lines = header([tag('FILE 2b: THE RACK TEETH - TOOL T4, the 0.8 corn cob: 1 tool load')] + s2 +
                         ['ORDER: each gap in turn, all %d levels of %.2f to Z%.2f before the next: climb loops held to %.2f '
                          'wide at F%d, the reviewed rack program\'s own path (wing_rack/rack_t4.py). MEASURE T4\'S FLUTE '
                          'FIRST: it must be %.1f or more, or rebuild with --t4-flute and the build refuses'
                          % (len(lv), -lv[0], zr_thru, RN.T4.LIMIT, RN.T4.F_CUT, -zr_thru + T4_SHANK_CLEAR),
                          'Z0 MUST BE RIGHT TO 0.1 FOR THIS FILE: at Z%.2f the shank is only %.2f over the raw top, so a Z0 '
                          'touched more than that low puts the 3.175 shank on the rack tops. Check Z0 on the raw top beside '
                          'the racks before you start, and touch off again if it is out' % (zr_thru, t4_flute + zr_thru),
                          'AFTER: 2c'] + common_end)
        g.tool(4, RN.S_T4, 'T4 - corn cob 0.8 x 5.5 flute, aluminium adaptive 12000 rpm F260: the rack teeth')
        for r in racks:
            splice(g, rack_chunk(RN.t4_op, r, r['plate'], zr_thru, cache))
        g.end_tool()
        progs['2b'] = finish(g, p2b, W, L, zr_thru, -W)
    # 2c: T3 - cap chamfers, countersinks
    csk = {}
    if caps or leaves or clamps:
        g = BP.G()
        p2c = os.path.join(OUT, '2c_SETUP2_chamfer_countersinks_T3.cnc')
        g.lines = header([tag('FILE 2c: THE CAP TOP CHAMFER AND THE COUNTERSINKS - TOOL T3, 90 deg chamfer: 1 tool load')] + s2 +
                         ['ORDER: T3 round each cap outline, the tip %.2f outside it, ramped laps %.1f a step to a %.2f tip; '
                          'then every countersink, circles stepped %.1f, on the faced tops' % (A.T3_TIP, A.T3_STEP, 1.0, A.T3_STEP),
                          'AFTER: 2d, the engraving, if wanted; else 2e'] + common_end)
        g.tool(3, A.S_CUT, 'T3 - 90 deg chamfer, 3.175: chamfer and countersinks, aluminium chamfer preset')
        for p in caps:
            tip = p['chamfer'] - A.T3_TIP + A.T3_TIP
            A.chamfer(g, A.mapped(A.offset(p['outline'], A.T3_TIP), p['f2'], 1), tip, 0.0,
                      '%s - top chamfer %.1f x 45: T3 tip %.2f deep, %.2f outside the outline' % (p['name'], p['chamfer'], tip, A.T3_TIP))
        for p in leaves + clamps:
            for h in sorted(p['holes'], key=lambda h: p['f2'](h['c'])[1]):
                csk[p['name']] = A.countersink(g, p['f2'](h['c']), h['csk_r'], h['csk_depth'], p['z_face'],
                                               '%s - countersink %.1f at the face' % (p['name'], 2 * h['csk_r']))
        g.end_tool()
        progs['2c'] = finish(g, p2c, W, L, z_thru, -W)
    # 2d: T2 - the engraving, optional
    eng = {}
    if caps:
        js = json.load(open(os.path.join(A.ENGRAVING, 'cap_front.json')))
        g = BP.G()
        p2d = os.path.join(OUT, '2d_SETUP2_OPTIONAL_cap_engraving_T2.cnc')
        g.lines = header([tag('FILE 2d, OPTIONAL, SKIP IT FREELY - THE CAP FAN ENGRAVING, borderless - TOOL T2, 30 deg V: 1 tool '
                              'load'),
                          'PICTURE: hardware/cad/wings/docs/engraving-caps.png, front cap panel; the left cap is it mirrored. '
                          'Kai\'s pick 2026-12-11: %s. The star filled, then nine rays' % js['design']] + s2 +
                         ['ORDER: per cap the star, %.1f a level, rows %.2f apart, then once round; then each ray depth first, '
                          '%.1f a level, F%d. Before the outlines, so nothing can push down - Kai, 2026-12-04'
                          % (A.ENG_STEP, A.HATCH, A.ENG_STEP, A.F_ENG), 'AFTER: 2e'] + common_end)
        g.tool(2, A.S_CUT, 'T2 - 30 deg V-bit, 0.3 tip: the fan engraving, aluminium engrave preset')
        for p in caps:
            strokes = [np.array(s, float) for s in js['strokes']]
            fills = [(np.array(P[:-1], float), float(P[-1])) for P in js.get('fills', [])]
            if p['side'] == 'L':
                strokes = [np.c_[-s[:, 0], s[:, 1], s[:, 2]] for s in strokes]
                fills = [(np.c_[-P[:, 0], P[:, 1]], D) for P, D in fills]
            S = [np.c_[np.array([p['f2'](q) for q in s[:, :2]]), s[:, 2]] for s in strokes]
            FL = [(np.array([p['f2'](q) for q in P]), D) for P, D in fills]
            A.engrave_fill(g, FL, '%s - the star on the pivot' % p['name'])
            A.engrave(g, S, g.pos[:2], '%s - the rays' % p['name'])
            eng[p['name']] = (S, FL)
        g.end_tool()
        progs['2d'] = finish(g, p2d, W, L, z_thru, -W)
    # 2e: T1 - every outline, then the freeing laps over all the parts
    g = BP.G()
    p2e = os.path.join(OUT, '2e_SETUP2_outlines_then_freeing_LAST_T1.cnc')
    g.lines = header([tag('FILE 2e: THE OUTLINES, THEN THE FREEING LAPS OVER ALL THE PARTS, LAST - TOOL T1: 1 tool load')] + s2 +
                     ['ORDER: each part\'s outline channel, 4.4 wide, down to %.1f over the bed, and its wall finished while '
                      'that skin holds it; then the freeing laps, level by level over every part, %.1f a step: the alu parts '
                      'go through at Z%.2f (the last %.1f of metal and %.2f of tape), the racks at Z%.2f, as their own '
                      'program does' % (A.SKIN, A.FREE_DZ, z_thru, A.FREE_DZ, A.THRU_UNDER, zr_thru),
                      'AFTER: lift the parts off the tape; deburr; cap nuts in with Loctite 638; offer a printed 16T to the '
                      'racks; file the end partial root of each rack; break the countersinks\' knife edges'] + common_end)
    g.tool(1, A.S_CUT, 'T1 - the outlines and the freeing laps, LAST')
    ga = BP.G()
    ga.pos = (None, None, A.Z_TRAV)
    A.outline_channels(ga, alu, 0.0, z_skin, z_thru) if alu else None
    alines = explicit_feeds(ga.lines)
    rlines = []
    if racks:
        gr = RN.G()
        gr.pos = (None, None, RN.Z_TRAV)
        # outline_op works on the rack's own frame; each rack is run alone, turned and moved, then its laps are merged
        per = []
        for r in racks:
            gr = RN.G()
            gr.pos = (None, None, RN.Z_TRAV)
            RN.outline_op(gr, [r['plate']], zr_skin, zr_thru)
            per.append(raise_entries(explicit_feeds(xf_lines(gr.lines, r['k'], r['t']))))
    chans, free = [], []

    def split(lines, key):
        i = next((n for n, s in enumerate(lines) if s.startswith(key)), len(lines))
        head, rest = lines[:i], lines[i:]
        chunks, cur = [], None
        for s in rest:
            if s.startswith(key):
                cur = [s]
                chunks.append((float(re.search(r'Z(-?[\d.]+)', s).group(1)), cur))
            else:
                cur.append(s)
        return head, chunks
    h, ch = split(alines, '(Freeing')
    chans.append(h)
    free += [(z, 0, n, c) for n, (z, c) in enumerate(ch)]
    if racks:
        for k_, rl in enumerate(per):
            h, ch = split(rl, '(Freeing')
            chans.append(h)
            free += [(z, k_ + 1, n, c) for n, (z, c) in enumerate(ch)]
    for c in chans:
        splice(g, c)
    g.spindle(A.S_CUT)
    free.sort(key=lambda r: (-r[0], r[1], r[2]))
    marks = []
    for z, src, n, c in free:
        marks.append((len(g.lines), z, src))
        splice(g, c)
    g.end_tool()
    progs['2e'] = finish(g, p2e, W, L, min(z_thru, zr_thru), -W)
    times = {k: fix_time(v) for k, v in progs.items()}
    return dict(t4_flute=t4_flute, progs=progs, times=times, alu=alu, racks=racks, caps=caps, leaves=leaves, clamps=clamps, zones=zones,
                spots=spots, csk=csk, eng=eng, W=W, L=L, T=T, NX=NX, NY=NY, z_thru=z_thru, zr_thru=zr_thru, cache=cache,
                free_marks=marks)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--layout', default=os.path.join(HERE, 'layout.json'))
    ap.add_argument('--t4-flute', type=float, default=RN.T4_FLUTE_LISTED)
    ap.add_argument('--bore', type=float, default=4.1)
    a = ap.parse_args()
    lay = json.load(open(a.layout))
    b = build(lay, a.t4_flute, a.bore)
    print(json.dumps(dict(programs={k: os.path.relpath(v, NS.GIZMO) for k, v in b['progs'].items()}, times=b['times'])))


if __name__ == '__main__':
    main()
