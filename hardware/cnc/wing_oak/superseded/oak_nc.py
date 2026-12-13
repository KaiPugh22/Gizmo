"""
The wings' oak parts on the Z1: one job (one blank, both wings' copies of a part) per run, built on block1's pipeline
the way eye_back_nc.py builds the eye back, with Kai's current holding: X-Fasten tape plus clamps, the whole blank
turned over like a page between the sides, no tabs (memory, 2026-12-09). README.md beside this file.

    ~/.local/share/crown-cad/bin/python -I oak_prep.py <job> [--stock W L T]     first
    ~/.local/share/crown-cad/bin/python -I oak_nc.py <job>                        then this; oak_check.py after

Writes nc/<job>/<job>_TOP.cnc, and for two-sided parts nc/<job>/<job>_BOTTOM_page.cnc.
"""
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B1 = os.path.normpath(os.path.join(HERE, '..', 'block1'))
EBD = os.path.normpath(os.path.join(HERE, '..', 'eye_back'))

REACH = 17.0                # T20's flutes below its tip; the bit sticks out 20
OVERLAP = 1.0               # each side's outline runs this far past the middle (Kai's compression-bit rule: the seam in the
                            # middle, both sides well past the ~3 mm up-cut zone)
FREE_STEP = 1.0             # the last 2 mm before the two sides meet, in 1 mm steps: small steps only at cut-out
THIN = 10.0                 # a part this thin or thinner is cut right through from its second side (one compression cut)
FIRST_MIN = 6.0             # a through outline's first level at least this deep: past the up-cut zone (wings README:
                            # "passes of 6 or more")
T3_TIP_R = 0.05             # T3, the 90 deg chamfer: 0.1 tip (nc_sim.TOOLS)
T9_S, T9_F, HEX_STEP = 6700, 400, 0.4     # the 2.0 corn bit at half its hardwood preset (skill, 2026-12-09)
F_T3, S_T3 = 600, 10000


def env_layout(job):
    os.environ['BLOCK1_LAYOUT'] = os.path.join(HERE, job, 'layout.json')
    for p in (B1, EBD):
        if p not in sys.path:
            sys.path.insert(0, p)


def simplify(pts, tol):
    import numpy as np
    pts = np.asarray(pts, float)
    keep = np.zeros(len(pts), bool)
    keep[[0, -1]] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        p, q = pts[a], pts[b]
        d = q - p
        L = math.hypot(*d)
        seg = pts[a + 1:b] - p
        dist = np.abs(seg[:, 0] * d[1] - seg[:, 1] * d[0]) / L if L > 1e-12 else np.hypot(seg[:, 0], seg[:, 1])
        k = int(np.argmax(dist))
        if dist[k] > tol:
            keep[a + 1 + k] = True
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    return pts[keep]


def chamfers(H, side, items):
    """T3 along each part's outline, its tip CHAMFER_TIP below the face, so the 90 deg cone leaves a 45 deg chamfer of
    the item's leg on the part (the other half of the V is in the waste the outline takes later)."""
    import numpy as np
    out = []
    for o in items:
        pts = np.array(o['outline'], float)
        sa = 0.5 * np.sum(pts[:-1, 0] * pts[1:, 1] - pts[1:, 0] * pts[:-1, 1])
        if sa > 0:                                   # clockwise round the outside: climb
            pts = pts[::-1]
        pts = simplify(np.vstack([pts, pts[:1]]), 0.003)
        tip = o['leg'] - T3_TIP_R
        x0, y0, zf = H.to_m(side, pts[0][0], pts[0][1], o['z_face'])
        out += ['(%s: T3 tip %.2f below the face, the outline once round)' % (o['what'], tip),
                'G0 X%.3f Y%.3f' % (x0, y0), 'G0 Z%.3f' % (zf + 1.0), 'G1 Z%.3f F100' % (zf - tip)]
        for x, y in pts[1:]:
            mx, my, _ = H.to_m(side, x, y, o['z_face'])
            out.append('G1 X%.3f Y%.3f F%d' % (mx, my, F_T3))
        out.append('G0 Z15.0')
    return out


def hex_pocket(H, side, o):
    """A nut pocket with T9 (2.0): T20 has already bored the 3.4 bolt hole through it, so the bit goes down in that
    hole and then follows the hex's tool-centre path (the flats less the bit's radius) at each lap's depth; the bit's
    radius is the pocket's R 1.0 corners. Kai epoxies the nuts in."""
    rb = 1.0
    a = math.radians(o['flat_deg'])                  # the flats' normals are at flat_deg + 60 k
    rin = (o['af'] / 2 - rb) / math.cos(math.radians(30))      # the inset hex's corner radius
    verts = [(rin * math.cos(a + math.radians(30 + 60 * k)), rin * math.sin(a + math.radians(30 + 60 * k))) for k in range(6)]
    x, y, zt = H.to_m(side, o['x'], o['y'], o['z_bot_mouth'])
    _, _, zf = H.to_m(side, o['x'], o['y'], o['z_pocket_end'])
    out = ['(%s: hex AF %.2f, R %.1f corners, %.2f deep)' % (o['what'], o['af'], rb, zt - zf),
           'G0 X%.3f Y%.3f' % (x, y), 'G0 Z%.3f' % (zt + 1.0), 'G1 Z%.3f F200' % (zt + 0.2)]
    z = zt + 0.2
    while z > zf + 1e-6:
        z = max(zf, z - HEX_STEP)
        out.append('G1 Z%.3f F200' % z)               # in the bored hole: air
        out.append('G1 X%.3f Y%.3f F%d' % (x + verts[0][0], y + verts[0][1], T9_F))
        for px, py in verts[1:] + verts[:1]:
            out.append('G1 X%.3f Y%.3f' % (x + px, y + py))
        out.append('G1 X%.3f Y%.3f' % (x, y))
    out.append('G0 Z15.0')
    return out


AIR_MIN = 0.05              # mm3: a pass cutting less is dropped as air. block1's default dropped the floor pass that took
                            # a 0.3 mm3 island off the servo cap's bottom (2026-12-09)
OPEN_OUT = 3.2              # an open hollow's mouth carried this far out into the waste: inside the outline's own slot band


def open_slots(RN, N, side, start, env, sil):
    """Hollows that open through the outline: the servo cap's lead slot through its end wall, the block's back under its
    plate. block1's inside pass counts a loop that runs out past the outline as outside the part and drops it, and its
    outline pass works only 1 mm in, so a slot was never cut and the block kept a 0.7 strip along its edge and its foot
    walls unfinished (2026-12-09). Each is cleared here from this side to its own ceiling by offsets in from its walls
    (eye_back's openings), the last 0.03 off them, its open edge carried OPEN_OUT out into the waste (inside the
    outline's own slot band) so the bit runs in from there; levels no deeper than 3.2. The part stays held where the
    hollow doesn't reach the outline (the block's foot) until the outline last."""
    import numpy as np
    from scipy.ndimage import label, binary_dilation, binary_erosion, distance_transform_edt
    if side == 'bottom':
        base = float(np.nanmin(env[sil]))
        hol = sil & (env > base + 0.3)
    else:
        base = float(np.nanmax(env[sil]))
        hol = sil & (env < base - 0.3)
    edge = binary_dilation(sil & ~binary_erosion(sil, iterations=1), iterations=2)
    lab, n = label(hol)
    out, pos, done = [], None, []
    for c in range(1, n + 1):
        m = lab == c
        if m.sum() * N.PX ** 2 < 4.0 or not (m & edge).any():
            continue                                   # enclosed: block1's inside pass and the exact floor take it
        zc = float(env[m].min() - 0.005) if side == 'bottom' else float(env[m].max() + 0.005)
        depth = zc if side == 'bottom' else N.T - zc
        mask = m | (binary_dilation(m, iterations=int(OPEN_OUT / N.PX)) & ~sil)
        g = distance_transform_edt(mask) * N.PX - (RN.R + 0.03)
        if g.max() <= 0:
            raise SystemExit('an open slot at %s too narrow for T20' % (np.argwhere(m).mean(0) * N.PX))
        loops, e = [], g.max() - 0.05
        while e >= 0.0:
            for lp in RN.contours(g / N.PX, e / N.PX):
                lp = RN.climb(RN.simplify(lp, 0.15), g / N.PX)          # block1's own: 0.015 mm, walls on the right (climb)
                loops.append(np.column_stack([(lp[:, 0] + 0.5) * N.PX, (lp[:, 1] + 0.5) * N.PX]))
            if e == 0.0:
                break
            e = max(0.0, e - 1.4)
        k = max(1, math.ceil((depth - start) / 3.2 - 1e-9))
        lv = [round(start + (depth - start) * (q + 1) / k, 3) for q in range(k)]
        ii, jj = np.nonzero(m)
        done.append(dict(x=round(float(ii.mean() * N.PX), 1), y=round(float(jj.mean() * N.PX), 1), depth=round(depth, 3),
                         mm2=round(float(m.sum() * N.PX ** 2), 1)))
        out += ['', '(Open slot at %.1f %.1f, %.0f mm2: cleared from this side to %.2f deep, its exact ceiling, from its mouth in)'
                % (done[-1]['x'], done[-1]['y'], done[-1]['mm2'], depth), 'G0 Z%.1f' % RN.SAFE, 'S%d M3' % RN.S_ROUGH]
        z_from = -start
        for d in lv:
            for lp in loops:
                lines, pos = RN.loop_code(side, lp, z_from, -d, RN.F_SLOT, pos, RN.SPIRAL_LAP)
                out += lines
            z_from = -d
        out.append('G0 Z%.1f' % RN.SAFE)
    return out, done


def rest_islands(N, H, RN, lines, side, env, sil, surface):
    """The exact floor passes leave the odd island in the middle of a flat face (0.5 mm2, 0.5-0.6 tall on the servo
    cap's and the block's bottoms, where block1's loops close; 2026-12-09). Simulate this side so far; every island
    still standing more than 0.1 on a flat face gets T20 down at its middle to the floor height (0.005 into the waste
    side, as the floor pass) and one small circle, where the bit fits clear of every wall at that height."""
    import numpy as np
    from scipy.ndimage import label, minimum_filter, maximum_filter, distance_transform_edt
    sys.path.insert(0, EBD)
    import eye_back_check as EC
    to_model = (lambda x, y: (x, y)) if side == 'top' else N.bottom_xy
    s, _, _ = EC.simulate(lines, to_model)
    z_cut = (N.T + s) if side == 'top' else -s
    e = np.where(sil, env, np.nan)
    rng = maximum_filter(np.nan_to_num(e, nan=-1e3), size=7) - minimum_filter(np.nan_to_num(e, nan=1e3), size=7)
    flat = sil & (rng < 0.05)
    left = (z_cut - e) if side == 'top' else (e - z_cut)
    isl = flat & (np.nan_to_num(left) > 0.1)
    lab, n = label(isl)
    out, done, skipped = [], [], []
    for c in range(1, n + 1):
        m = lab == c
        if m.sum() * N.PX ** 2 < 0.03:
            continue
        ii, jj = np.nonzero(m)
        i, j = int(round(ii.mean())), int(round(jj.mean()))
        x, y = (i + 0.5) * N.PX, (j + 0.5) * N.PX
        a = float(e[i, j])
        zm = a + 0.005 if side == 'top' else a - 0.005
        forb = np.isfinite(env) & ((env > zm + 1e-3) if side == 'top' else (env < zm - 1e-3))
        room = distance_transform_edt(~forb)[i, j] * N.PX - RN.R - 0.02
        size = max(ii.ptp(), jj.ptp()) * N.PX / 2
        if room < 0:
            skipped.append(dict(x=round(x, 1), y=round(y, 1), mm2=round(float(m.sum() * N.PX ** 2), 2)))
            continue
        r = min(room, max(0.3, size))
        mx, my, mz = H.to_m(side, x, y, zm)
        out += ['(rest: an island %.2f mm2, %.2f tall, left by the floor loops at %.1f %.1f: down to the floor, one circle r %.2f)'
                % (m.sum() * N.PX ** 2, float(left[m].max()), x, y, r),
                'G0 Z%.1f' % RN.SAFE, 'G0 X%.3f Y%.3f' % (mx, my), 'G0 Z%.3f' % (surface + 1.0), 'G1 Z%.3f F280' % mz,
                'G1 X%.3f Y%.3f F600' % (mx + r, my), 'G3 X%.3f Y%.3f I%.3f J0' % (mx + r, my, -r), 'G1 X%.3f Y%.3f' % (mx, my),
                'G0 Z%.1f' % RN.SAFE]
        done.append(dict(x=round(x, 1), y=round(y, 1), mm2=round(float(m.sum() * N.PX ** 2), 2), tall=round(float(left[m].max()), 2)))
    return out, done, skipped


def build(job):
    env_layout(job)
    import numpy as np
    import holes_nc as H, ring_nc as RN, nc_sim as N, by_part_nc as BP
    import front2 as F2
    import eye_back_nc as EB
    W, L, T = N.W, N.L, N.T
    lay = N.LAY
    two = lay['sides'] == 2
    ops = json.load(open(os.path.join(HERE, job, 'ops.json')))['ops']
    OUT = os.path.join(HERE, 'nc', job)
    os.makedirs(OUT, exist_ok=True)
    RN.aggressive()
    RN.COVER_MIN = 0.1                                             # a floor's little uncut islands get their own loop too

    top_env, bot_env = N.envelopes()
    sil = np.isfinite(top_env)
    names = list(lay['parts'])
    PL = [RN.Part(n, top_env, bot_env) for n in names]
    z_lo = min(r['z_bottom'] for r in lay['parts'].values())
    z_hi = max(r['z_top'] for r in lay['parts'].values())
    thick = z_hi - z_lo
    zc = (z_lo + z_hi) / 2
    thin = thick <= THIN + 1e-6
    top_deep = round(T - float(np.nanmin(top_env)) + 0.1, 2)       # the lowest part surface seen from above, from Z0
    if top_deep > REACH:
        raise SystemExit('%s: the top side needs %.2f, past the bit\'s %.1f' % (job, top_deep, REACH))
    EB.REACH = REACH
    # ------------------------------------------------------------------ the top side
    face_t = 0.5
    if two and not thin:
        top_floor = zc - OVERLAP                                   # the top's outline: past the middle
        TOP_OUT = sorted({round(T - top_floor, 3), round((face_t + T - top_floor) / 2, 3)})
    elif two:
        top_floor = None                                           # thin: the second side cuts it right through
        TOP_OUT = []
    else:
        top_floor = z_lo - 0.15                                    # one setup: right through, 0.15 into the tape
        d_thru = round(T - top_floor, 3)
        TOP_OUT = [d_thru] if d_thru <= FIRST_MIN + 1.5 else [round(max(FIRST_MIN, d_thru / 2), 3), d_thru]
    inside_top = top_deep                                          # inside the outline only, so deeper than its slot is fine
    TOP_IN = EB.levels(inside_top, face_t) if inside_top > face_t + 0.2 else []
    csk_t = [o for o in ops if o.get('csk') and o.get('csk_side') == 'top']
    csk_b = [o for o in ops if o.get('csk') and o.get('csk_side') == 'bottom']
    cham = [o for o in ops if o['kind'] == 'chamfer']
    nuts = [o for o in ops if o['kind'] == 'nut']

    def bores(side):
        """T20 helix bores for the M3 holes and the nut pockets' bolt holes: a through hole half from each side,
        meeting 1 mm past the middle (eye_back's t20_bores); one setup, all from the top, 0.15 into the tape."""
        items = []
        for o in ops:
            if o['kind'] == 'nut':
                if side == 'bottom':
                    items.append(dict(part=o['what'], x=o['x'], y=o['y'], d=o['d'], start=o['z_bot_mouth'], stop=o['z_hole_end']))
                continue
            if o['kind'] not in ('through', 'bore') or o['d'] < EB.T20_BORE_MIN - 1e-6:
                continue
            top, bot = o['z_top_mouth'], o['z_bot_mouth']
            if not two:
                if side == 'top':
                    items.append(dict(part=o['what'], x=o['x'], y=o['y'], d=o['d'], start=top, stop=bot - 0.15))
            elif o['kind'] == 'through' and bot > z_lo + 0.5 and T - (bot - 0.5) <= REACH - 0.5:
                # it opens into a pocket the bottom cuts away (the block's plate over its foot): all from the top, 0.5
                # into that waste; the bottom only clears round it
                if side == 'top':
                    items.append(dict(part=o['what'], x=o['x'], y=o['y'], d=o['d'], start=top, stop=bot - 0.5))
            elif o['kind'] == 'through':
                mid = (top + bot) / 2
                items.append(dict(part=o['what'], x=o['x'], y=o['y'], d=o['d'],
                                  start=top if side == 'top' else bot, stop=(mid - 0.5) if side == 'top' else (mid + 0.5)))
            elif o['side'] == side:
                items.append(dict(part=o['what'], x=o['x'], y=o['y'], d=o['d'],
                                  start=top if side == 'top' else bot, stop=bot if side == 'top' else top))
        if not items:
            return [], items
        b = H.bore_section(side, items, 20, 3.175, REACH, 12000, EB.T20_BORE_F, EB.T20_PITCH)
        return (['', '(Holes bored with T20, already in: helix %g a turn at F%d)' % (EB.T20_PITCH, EB.T20_BORE_F)] +
                b[len(H.tool_block(20, 12000, '')) + 1:-len(H.end_block())]), items
    b_top, bt = bores('top')
    b_bot, bb = bores('bottom') if two else ([], [])
    for hb in bb:
        ht = [q for q in bt if abs(q['x'] - hb['x']) < 0.05 and abs(q['y'] - hb['y']) < 0.05]
        if ht and hb.get('bored_to', hb['start']) < ht[0].get('bored_to', ht[0]['start']) + 0.5:
            raise SystemExit('hole at %.2f %.2f: the two bores do not meet' % (hb['x'], hb['y']))
    sp_top, sp_bot = EB.spot_moves(H, 'top', ops), (EB.spot_moves(H, 'bottom', ops) if two else [])
    what = lay['what']
    tools_top = ['T20'] + (['T3'] if (csk_t or cham) else []) + (['T2'] if sp_top else []) + (['T20 again'] if TOP_OUT else [])
    RN.surface_z = lambda side, _fb=[0.5]: -face_t if side == 'top' else -_fb[0]
    A = ['(WING %s x%d - TOP SIDE, first side up, on the %g x %g x %g blank, LONG SIDE ALONG Y; XY zero front-left corner, '
         'Z0 on the raw top; tools: %s (%d tool loads))' % (what.upper(), len(names), W, L, T, ', '.join(tools_top), len(tools_top)),
         '(PARTS - %s)' % '; '.join('%s at X%.0f..%.0f Y%.0f..%.0f' % ((n,) + tuple(round(v) for v in (lay['parts'][n]['box'][0], lay['parts'][n]['box'][2],
                                                                                                      lay['parts'][n]['box'][1], lay['parts'][n]['box'][3])))
                                      for n in names),
         '(HOLDING: X-Fasten tape under the whole blank on a flat sacrificial board, plus clamps. The facing takes the cutter '
         '%.1f past the left and right faces and %.1f past the front and back at Z-0.5, so clamps and anything within 6 mm '
         'of the blank must stand lower than %.1f above the bed; further out, below Z+9 (the collet nut))' % (EB.FACE_SIDE, EB.FACE_END, T - 1.0),
         '(ORDER: face 0.5; the bores; inside every part; openings; floors exact; inner edges; %s%s%s)' % (
             ('T3 %s; ' % ' and '.join((['countersinks'] if csk_t else []) + (['the 1.0 top chamfer'] if cham else []))) if (csk_t or cham) else '', 'T2 centre marks for the M2 pilots (drill them by hand); ' if sp_top else '',
             ('the outline LAST, %.2f deep%s' % (TOP_OUT[-1], ', through onto the tape' if not two else ', past the middle')) if TOP_OUT else
             'no outline from this side: the second side cuts it right through')]
    A += BP.START + H.tool_block(20, 12000, 'T20')[1:] + EB.facing_deep(W, L, -face_t, 'Face the top 0.5, passes along Y past every edge')
    A += b_top
    for P in PL:
        if TOP_IN:
            A += RN.ring_section(P, 'top', TOP_IN, TOP_IN, 'Inside the outline, %.2f deep' % TOP_IN[-1], which='inside')
    if two and not thin:
        op_top, op_done = EB.openings(RN, N, 'top', zc - OVERLAP, face_t)
        A += op_top
    elif not two:
        op_top, op_done = EB.openings(RN, N, 'top', z_lo - 0.15, face_t)
        A += op_top
    sl_top, slots_top = open_slots(RN, N, 'top', face_t, top_env, sil)
    A += sl_top
    fl_top = []
    for P in PL:
        if TOP_IN:
            fl, f_ = EB.floors(RN, P, 'top', top_env, sil, face_t, 'Top', T - top_floor if top_floor is not None else top_deep)
            A += fl
            fl_top += f_
            A += F2.outline_sel(RN, P, 'top', TOP_IN, [TOP_IN[-1]], 'The openings\' edges (early: inner contours)', True)
    rs_top, isl_top, isl_skip_top = rest_islands(N, H, RN, A, 'top', top_env, sil, -face_t)
    A += rs_top
    A += H.end_block()
    if csk_t or cham:
        A += H.tool_block(3, S_T3, 'T3, the 90 deg chamfer: %s' % ', '.join(
            (['countersinks'] if csk_t else []) + (['the 1.0 top chamfer'] if cham else []))) + ['G0 Z15.0']
        if csk_t:
            A += EB.countersinks(H, 'top', csk_t)[len(H.tool_block(3, 12000, '')) + 1:-len(H.end_block())]
        A += chamfers(H, 'top', cham) + H.end_block()
    if sp_top:
        A += H.tool_block(EB.SPOT_T, 12000, 'T%d, the 30 deg V-bit: centre marks for the M2 pilots drilled by hand' % EB.SPOT_T) + sp_top + H.end_block()
    if TOP_OUT:
        A += H.tool_block(20, 12000, 'The outline last - T20, %.2f deep%s' % (TOP_OUT[-1], ': through onto the tape, the parts free last' if not two else ''))
        if two:                                                   # part by part, past the middle; the bottom meets it
            for P in PL:
                A += F2.outline_sel(RN, P, 'top', TOP_OUT, [TOP_OUT[-1]], 'The outline, %.2f deep' % TOP_OUT[-1], False)
        else:                                                     # one setup: the outline is the freeing cut, level by level
            A += RN.through_section(PL, 'top', TOP_OUT, TOP_OUT, face_t,
                                    'The outline and the free cut, the very last, all parts level by level, through onto the tape')
        A += H.end_block()
    A += ['G28', 'M30', '']
    m_top, m_bot = (lambda x, y: (x, y)), N.bottom_xy
    z0 = np.zeros((int(round(W / N.PX)), int(round(L / N.PX))))
    A, airA = H.drop_air(A, m_top, z0.copy(), min_mm3=AIR_MIN)
    H.LIFT_OVER = EB.CLEAR
    A, la, sa = H.relink(A, m_top, z0.copy(), margin=EB.CLEAR)
    A = EB.clear_entries(A, -face_t)
    plA, otA, slA = H.analyse(A, m_top, surf=z0)
    A = H.make_safe(A, plA, otA, slA)
    A = EB.high_after_tool_change(A)
    H.check_travel(A, job + '_TOP')
    fa = os.path.join(OUT, job + '_TOP.cnc')
    open(fa, 'w').write('\n'.join(A) + '\n')
    rep = dict(job=job, blank=[W, L, T], parts=names, thick=thick, top_inside=TOP_IN, top_outline=TOP_OUT, top_floors=fl_top,
               open_slots_top=slots_top, rest_islands_top=isl_top, rest_islands_skipped_top=isl_skip_top,
               tool_loads_top=len(tools_top), rapids_into_wood_top=len(otA), air_dropped_top=airA)
    files = [fa]
    # ------------------------------------------------------------------ the bottom side
    if two:
        FACED = T - face_t
        bot_deep = round(float(np.nanmax(bot_env)) + 0.1, 2)
        face_b = round(max(0.5, bot_deep - (REACH - 0.2)), 2)
        RN.surface_z = lambda side: -face_t if side == 'top' else -face_b
        if thin:
            meet = FACED + 0.15                                   # right through, 0.15 into the tape under the first side
            BOT_OUT = [round(max(face_b + FIRST_MIN, meet / 2), 3), round(meet, 3)] if meet > face_b + FIRST_MIN + 1.0 else [round(meet, 3)]
            FREE = []
        else:
            meet = round(zc + OVERLAP, 3)                         # model z the bottom's outline reaches: past the middle
            SK = round(meet - 2.0, 3)
            BOT_OUT = [round((face_b + SK) / 2, 3), SK]
            FREE = [round(SK + FREE_STEP, 3), round(meet, 3)]
        bot_to = min(bot_deep, REACH + face_b - 0.2)              # inside the outline only: deeper than its slot is fine
        BOT_IN = EB.levels(bot_to, face_b) if bot_to > face_b + 0.2 else []
        tools_bot = ['T20'] + (['T3'] if csk_b else []) + (['T2'] if sp_bot else []) + (['T9'] if nuts else []) + \
                    (['T20 again'] if (csk_b or sp_bot or nuts) else [])
        B = ['(WING %s x%d - BOTTOM SIDE. Turned over LIKE A PAGE: the front edge stays at the front, the RIGHT edge goes to the '
             'LEFT; tools: %s (%d tool loads))' % (what.upper(), len(names), ', '.join(tools_bot), len(tools_bot)),
             '(Z0 ON THE TOP AS IT NOW SITS. XY zero: X on the left edge as it now sits, Y on the front edge. Built for the blank '
             '%.2f thick after the top\'s facing: measure it, and say if it is off by more than 0.2)' % FACED,
             '(HOLDING: tape under the whole blank, the first side down on it, plus clamps LOW at the edges: the facing takes the '
             'cutter %.1f past the sides and %.1f past the front and back at Z-%.2f. No tabs: the outline LAST frees the parts '
             'onto the tape%s)' % (EB.FACE_SIDE, EB.FACE_END, face_b, ', in 1 mm steps at the end' if FREE else ', right through'),
             '(ORDER: face %.2f; inside every part; openings; floors exact; the bores%s; inner edges; %s%s%sthe outline LAST)' % (
                 face_b, ' and the nut pockets\' bolt holes' if nuts else '', 'T3 countersinks; ' if csk_b else '',
                 'T2 centre marks; ' if sp_bot else '', 'T9 nut pockets; ' if nuts else '')]
        B += BP.START + H.tool_block(20, 12000, 'T20')[1:]
        B += EB.facing_deep(W, L, -face_b, 'Face this side %.2f, passes along Y past every edge' % face_b)
        for P in PL:
            if BOT_IN:
                B += RN.ring_section(P, 'bottom', BOT_IN, BOT_IN, 'Inside the outline, %.2f deep' % BOT_IN[-1], z_start=face_b, which='inside')
        if not thin:
            op_bot, _ = EB.openings(RN, N, 'bottom', zc + OVERLAP, face_b)
        else:
            op_bot, _ = EB.openings(RN, N, 'bottom', z_hi + 0.15, face_b)
        B += op_bot
        sl_bot, slots_bot = open_slots(RN, N, 'bottom', face_b, bot_env, sil)
        B += sl_bot
        fl_bot = []
        for P in PL:
            if BOT_IN:
                fl, f_ = EB.floors(RN, P, 'bottom', bot_env, sil, face_b, 'Bottom', BOT_OUT[-1])
                B += fl
                fl_bot += f_
        B += b_bot
        for P in PL:
            if BOT_IN:
                B += F2.outline_sel(RN, P, 'bottom', BOT_IN, [BOT_IN[-1]], 'The openings\' edges (early: inner contours)', True, z_start=face_b)
        rs_bot, isl_bot, isl_skip_bot = rest_islands(N, H, RN, B, 'bottom', bot_env, sil, -face_b)
        B += rs_bot
        B += H.end_block()
        if csk_b:
            B += EB.countersinks(H, 'bottom', csk_b)
        if sp_bot:
            B += H.tool_block(EB.SPOT_T, 12000, 'T%d, the 30 deg V-bit: centre marks' % EB.SPOT_T) + sp_bot + H.end_block()
        if nuts:
            B += H.tool_block(9, T9_S, 'T9, the 2.0 corn bit, conservative (%.1f a lap, F%d): the nut pockets only, round the bored '
                              'bolt holes' % (HEX_STEP, T9_F)) + ['G0 Z15.0']
            for o in nuts:
                B += hex_pocket(H, 'bottom', o)
            B += H.end_block()
        B += H.tool_block(20, 12000, 'The outline last - T20%s' % (', right through onto the tape' if thin else ''))
        if FREE:                                                  # part by part to 2 mm short, then 1 mm steps over all
            for P in PL:
                B += F2.outline_sel(RN, P, 'bottom', BOT_OUT, [BOT_OUT[-1]], 'The outline, part by part', False, z_start=face_b)
            B += RN.through_section(PL, 'bottom', FREE, FREE, BOT_OUT[-1],
                                    'Free the parts - the very last cut, 1 mm steps until the two sides meet; the tape holds them')
        else:                                                     # thin: one compression cut right through, level by level
            B += RN.through_section(PL, 'bottom', BOT_OUT, BOT_OUT, face_b,
                                    'The outline and the free cut, the very last, all parts level by level, right through onto the tape')
        B += H.end_block() + ['G28', 'M30', '']
        B, airB = H.drop_air(B, m_bot, z0.copy(), min_mm3=AIR_MIN)
        B, lb, sb = H.relink(B, m_bot, z0.copy(), margin=EB.CLEAR)
        B = EB.clear_entries(B, -face_b)
        plB, otB, slB = H.analyse(B, m_bot, surf=z0)
        B = H.make_safe(B, plB, otB, slB)
        B = EB.high_after_tool_change(B)
        H.Z_BOTTOM = -(REACH + face_b + 0.05)
        H.check_travel(B, job + '_BOTTOM')
        fb = os.path.join(OUT, job + '_BOTTOM_page.cnc')
        open(fb, 'w').write('\n'.join(B) + '\n')
        files.append(fb)
        rep.update(faced_bottom=face_b, open_slots_bottom=slots_bot, rest_islands_bottom=isl_bot, rest_islands_skipped_bottom=isl_skip_bot, bottom_inside=BOT_IN, bottom_outline=BOT_OUT, free=FREE, meet_model_z=meet,
                   bottom_floors=fl_bot, tool_loads_bottom=len(tools_bot), rapids_into_wood_bottom=len(otB), air_dropped_bottom=airB)
    # every program through feed_by_load (skill, 2026-12-06): F words only, wood per spindle turn under 0.8
    for f, side in zip(files, ('top', 'bottom')):
        r = subprocess.run([sys.executable, '-I', os.path.join(B1, 'feed_by_load.py'), f, '--side', side, '--out', f],
                           capture_output=True, text=True, env=dict(os.environ))
        rep['feed_by_load_' + side] = (r.stdout.strip().splitlines() or [r.stderr.strip()[-300:]])[-1]
        if r.returncode:
            raise SystemExit('feed_by_load failed on %s: %s' % (f, r.stderr[-500:]))
    rep['drill_by_hand'] = [dict(what=o['what'], d=o['d'], depth=o['depth'], side=o['side']) for o in ops if o['kind'] == 'spot']
    rep['files'] = [os.path.relpath(f, HERE) for f in files]
    json.dump(rep, open(os.path.join(OUT, job + '.json'), 'w'), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    build(sys.argv[1])
