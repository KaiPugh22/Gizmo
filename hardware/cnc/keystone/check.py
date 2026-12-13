"""
The proof for the keystone programs, in block1's 0.1 mm height map: side 1, then the blank turned like a page and side 2
(with the star chart, and again without it), compared with the engraved STEP placed in the blank. README.md, "Checks".

    ~/.local/share/crown-cad/bin/python -I -B hardware/cnc/keystone/check.py        exits 1 on any problem

Checked:
  - matches the STEP: no overcut from either side (the star chart may go its planned 0.3 deeper than the STEP's grooves,
    and its V that much wider); what is left on the faces, the countersink and the hole; the star chart's depth;
  - no rapid into wood, and no rapid within 0.3 of the wood as cut at that moment (the grid), and none below 0.3 over the
    faced face but straight lifts (by construction);
  - the zero-off audit: X or Y 0.5 off, Z 0.5 low, and XY with Z low together: no rapid meets wood (over 0.1), no T3 rub;
  - the part is held by wood to the frame until the free cut's last level, and free after it, with nothing else loose;
  - the Z1 rules: every comment one plain (...) at the end of its line with no bracket or ';' inside; no feed over 1200,
    no Z over 600 (arcs too); nothing moves in Z after a tool change before the first XY move; in each tool block the
    first move down is a feed; no sliver arcs; travel inside the blank and its facing margin; T2 and T3 never with wood
    above their flutes; the collet nut clear of the wood; the skill's fixture_check.py against the bracket and low edge
    clamps.
Writes nc/keystone_check.json and nc/keystone_sim.png.
"""
import json
import math
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
JOB = os.path.join(HERE, 'job')
OUT = os.path.join(HERE, 'nc')
B1 = os.path.normpath(os.path.join(HERE, '..', 'block1'))
EBD = os.path.normpath(os.path.join(HERE, '..', 'eye_back'))
FIXTURE = os.path.expanduser('~/.claude/skills/opencamlib-cam/carvera-z1/tools/fixture_check.py')
os.environ['BLOCK1_LAYOUT'] = os.path.join(JOB, 'layout.json')
for p in (B1, EBD, HERE):
    sys.path.insert(0, p)

import numpy as np                                                    # noqa: E402
import nc_sim as N                                                    # noqa: E402
import eye_back_check as EC                                           # noqa: E402
import holes_nc as H                                                  # noqa: E402
import keystone_nc as K                                               # noqa: E402
from scipy.ndimage import (minimum_filter, maximum_filter, label, distance_transform_edt, binary_erosion,   # noqa: E402
                           binary_dilation, binary_fill_holes)
from scipy.sparse import coo_matrix                                   # noqa: E402
from scipy.sparse.csgraph import connected_components                 # noqa: E402

FLUTE = {20: 17.0, 2: 5.36, 3: 1.54}
STICK = 20.0
EDGE_BAND = 2.0           # the edge band check.py measures (review finding 2)
EDGE_LIMIT_MM2 = 10.0     # more than this left over 0.3 where the edge pass reaches is a problem
COMMENT_OK = re.compile(r'^[^();\[\]]*(\([^();\[\]]*\)\s*)?$')
THIN = 0.1                  # wood thinner than this does not join two cells
LOOSE_MM3 = 0.5             # a loose piece bigger than this is a problem
SHIFTS = (('X+0.5', (0.5, 0, 0)), ('X-0.5', (-0.5, 0, 0)), ('Y+0.5', (0, 0.5, 0)), ('Y-0.5', (0, -0.5, 0)), ('Z-0.5', (0, 0, -0.5)),
          ('X+0.5 Z-0.5', (0.5, 0, -0.5)), ('X-0.5 Z-0.5', (-0.5, 0, -0.5)), ('Y+0.5 Z-0.5', (0, 0.5, -0.5)), ('Y-0.5 Z-0.5', (0, -0.5, -0.5)))


def spots(mask, val, min_cells=3, n=6):
    lab, k = label(mask)
    out = []
    for c in range(1, k + 1):
        m = lab == c
        if m.sum() < min_cells:
            continue
        ii, jj = np.nonzero(m)
        out.append(dict(x=round(float(ii.mean() * N.PX), 1), y=round(float(jj.mean() * N.PX), 1), mm2=round(float(m.sum() * N.PX ** 2), 2),
                        worst=round(float(np.max(val[m])), 3)))
    return sorted(out, key=lambda d: -d['mm2'])[:n]


def stats(a, mask):
    v = a[mask]
    if not v.size:
        return {}
    return dict(p50=round(float(np.percentile(v, 50)), 3), p95=round(float(np.percentile(v, 95)), 3), max=round(float(v.max()), 3),
                min=round(float(v.min()), 3), mm2_over_0_3=round(float((v > 0.3).sum() * N.PX ** 2), 2))


def pieces(z_top, z_bot):
    """Wood as columns [z_bot, z_top] per cell; two neighbouring columns are one piece where they overlap by THIN.
    Returns (labels, count); -1 where there is no wood."""
    t, b = z_top, z_bot
    ok = (t - b) > THIN
    idx = -np.ones(t.shape, int)
    idx[ok] = np.arange(int(ok.sum()))
    rows, cols = [], []
    for dx, dy in ((1, 0), (0, 1)):
        a_ok = ok[:t.shape[0] - dx, :t.shape[1] - dy] & ok[dx:, dy:]
        ov = np.minimum(t[:t.shape[0] - dx, :t.shape[1] - dy], t[dx:, dy:]) - np.maximum(b[:t.shape[0] - dx, :t.shape[1] - dy], b[dx:, dy:])
        m = a_ok & (ov > THIN)
        rows.append(idx[:t.shape[0] - dx, :t.shape[1] - dy][m])
        cols.append(idx[dx:, dy:][m])
    r, c = np.concatenate(rows), np.concatenate(cols)
    n = int(ok.sum())
    g = coo_matrix((np.ones(len(r)), (r, c)), shape=(n, n))
    k, lab = connected_components(g, directed=False)
    out = -np.ones(t.shape, int)
    out[ok] = lab
    return out, k


def held(z_top, z_bot, inside):
    lab, _ = pieces(z_top, z_bot)
    frame = set(np.unique(np.concatenate([lab[0, :], lab[-1, :], lab[:, 0], lab[:, -1]])).tolist()) - {-1}
    part = set(np.unique(lab[inside & (lab >= 0)]).tolist())
    loose = []
    vol = (z_top - z_bot) * N.PX ** 2
    for c in set(np.unique(lab).tolist()) - {-1} - frame - part:
        m = lab == c
        v = float(vol[m].sum())
        if v > LOOSE_MM3:
            ii, jj = np.nonzero(m)
            loose.append(dict(x=round(float(ii.mean() * N.PX), 1), y=round(float(jj.mean() * N.PX), 1), mm3=round(v, 2)))
    return dict(held=bool(part & frame), part_pieces=len(part), loose_pieces=loose)


def rapid_margins(lines, side, surf):
    """Cut the program into surf as it runs and measure every rapid against the wood left at that moment, with the bit's
    own profile (resume_menu.rapid_margins). Returns (count under 0.3, least clearance, the worst few)."""
    to_model = (lambda x, y: (x, y)) if side == 'top' else N.bottom_xy
    st, kern, bad, worst, prev = {}, {}, [], 99.0, None
    for i, ln in enumerate(lines):
        pts, _, _ = N.moves([ln], st)
        for (x, y, z, tool, rapid) in pts:
            if x is None or y is None or z is None:
                prev = None
                continue
            if prev is not None:
                if rapid and min(prev[2], z) < 0.35:
                    d = math.hypot(x - prev[0], y - prev[1])
                    n = max(1, int(d / (N.PX * 0.7)))
                    c = 99.0
                    for q in range(1, n + 1):
                        px, py, pz = prev[0] + (x - prev[0]) * q / n, prev[1] + (y - prev[1]) * q / n, prev[2] + (z - prev[2]) * q / n
                        c = min(c, clearance(surf, to_model, px, py, pz, tool, kern))
                    worst = min(worst, c)
                    if c < 0.3:
                        bad.append(dict(line=i + 1, x=x, y=y, z=z, tool=tool, clearance=round(c, 3)))
                N.cut(surf, [(prev[0], prev[1], prev[2], tool, rapid), (x, y, z, tool, rapid)], 0, to_model)
            prev = (x, y, z)
    return len(bad), round(worst, 3), sorted(bad, key=lambda d: d['clearance'])[:5]


def clearance(surf, to_model, x, y, z, tool, kern):
    if tool not in kern:
        kern[tool] = N.kernel(tool if tool in N.TOOLS else 1)
    r, k = kern[tool]
    mx, my = to_model(x, y)
    ci, cj = int(mx / N.PX), int(my / N.PX)
    i0, i1, j0, j1 = ci - r, ci + r + 1, cj - r, cj + r + 1
    a0, b0, a1, b1 = max(i0, 0), max(j0, 0), min(i1, surf.shape[0]), min(j1, surf.shape[1])
    if a1 <= a0 or b1 <= b0:
        return 99.0
    dk = k[a0 - i0:a1 - i0, b0 - j0:b1 - j0]
    f = np.isfinite(dk)
    if not f.any():
        return 99.0
    return float((z + dk - surf[a0:a1, b0:b1])[f].min())


def cone_above_flutes(lines, side, surf):
    """T2 and T3 moves with wood above their flutes within the bit's circle plus 0.3 (skill, 2026-12-06), against the wood
    as cut at that moment. Returns (count, worst excess)."""
    to_model = (lambda x, y: (x, y)) if side == 'top' else N.bottom_xy
    rr = int(math.ceil((3.175 / 2 + 0.3) / N.PX))
    yy, xx = np.mgrid[-rr:rr + 1, -rr:rr + 1]
    disk = np.hypot(xx, yy) * N.PX <= 3.175 / 2 + 0.3
    st, n, worst, prev = {}, 0, 0.0, None
    for ln in lines:
        pts, _, _ = N.moves([ln], st)
        for p in pts:
            if p[0] is None:
                prev = None
                continue
            if p[3] in (2, 3) and p[2] < 0.5:
                mx, my = to_model(p[0], p[1])
                ci, cj = int(mx / N.PX), int(my / N.PX)
                if rr <= ci < surf.shape[0] - rr and rr <= cj < surf.shape[1] - rr:
                    sub = surf[ci - rr:ci + rr + 1, cj - rr:cj + rr + 1][disk]
                    ex = float(sub.max() - (p[2] + FLUTE[p[3]]))
                    if ex > 0.0:
                        n += 1
                        worst = max(worst, ex)
            if prev is not None:
                N.cut(surf, [prev, p], 0, to_model)
            prev = p
    return n, round(worst, 3)


def z1_rules(lines, face):
    """The Z1's rules on one program, read as the machine reads it."""
    bad = dict(comments=[], feed_over_1200=[], z_over_600=[], z_after_m6_before_xy=[], first_down_not_feed=[], low_rapids=[],
               sliver_arcs=[], no_g90=False, no_m30=False, tools=[])
    if not any(re.search(r'\bG90\b', K.code(q)) for q in lines[:20]):
        bad['no_g90'] = True
    if not any(K.code(q) == 'M30' for q in lines[-5:]):
        bad['no_m30'] = True
    mode, f, pos, after, armed = 0, None, [None, None, None], False, True
    lim_first, lim_low = -face + K.FIRST_OVER, -face + K.MARGIN
    for i, s in enumerate(lines, 1):
        if not COMMENT_OK.match(s):
            bad['comments'].append(i)
        c = K.code(s)
        m6 = re.match(r'T(\d+)\s*M6', c)
        if m6:
            after, armed = True, True
            bad['tools'].append(int(m6.group(1)))
            continue
        w = K.words(c)
        g = K.gmode(c)
        if g is not None:
            mode = g
        if 'F' in w:
            f = w['F']
            if f > 1200 + 1e-6:
                bad['feed_over_1200'].append(i)
        if re.match(r'G(28|53)\b', c) or not any(k in w for k in 'XYZ'):
            continue
        new = [w.get(k, pos[j]) for j, k in enumerate('XYZ')]
        if after:
            if 'X' in w or 'Y' in w:
                after = False
            elif 'Z' in w:
                bad['z_after_m6_before_xy'].append(i)
        if None not in pos and None not in new:
            dz = abs(new[2] - pos[2])
            if mode == 1:
                Lm = math.sqrt(sum((a - b) ** 2 for a, b in zip(new, pos)))
            elif mode in (2, 3):
                cx, cy = pos[0] + w.get('I', 0.0), pos[1] + w.get('J', 0.0)
                r = math.hypot(pos[0] - cx, pos[1] - cy)
                ch = math.hypot(new[0] - pos[0], new[1] - pos[1])
                if 1e-9 < ch < 0.05:
                    bad['sliver_arcs'].append(i)
                a0, a1 = math.atan2(pos[1] - cy, pos[0] - cx), math.atan2(new[1] - cy, new[0] - cx)
                sw = (a1 - a0) % (2 * math.pi) if mode == 3 else (a0 - a1) % (2 * math.pi)
                Lm = math.hypot(r * (sw if sw > 1e-9 else 2 * math.pi), dz)
            else:
                Lm = 0
            if mode in (1, 2, 3) and f and Lm > 1e-9 and f * dz / Lm > K.Z_MAX + 0.5:
                bad['z_over_600'].append(i)
            if mode == 0:
                flat = abs(new[0] - pos[0]) < 1e-6 and abs(new[1] - pos[1]) < 1e-6
                if min(pos[2], new[2]) < lim_low - 1e-9 and not (flat and new[2] >= pos[2] - 1e-9):
                    bad['low_rapids'].append(i)
            if armed and new[2] < lim_first - 1e-9 and new[2] < pos[2] - 1e-9:
                armed = False
                if mode == 0:
                    bad['first_down_not_feed'].append(i)
        pos = new
    for k_ in list(bad):
        if isinstance(bad[k_], list) and k_ != 'tools':
            bad[k_] = dict(count=len(bad[k_]), lines=bad[k_][:8])
    return bad


def fixture(path, thick):
    """The skill's fixture_check.py: the blank in the bracket's corner (bed 15, 15), on the MDF, low edge clamps on the
    right and back faces, 1.0 below the top (the HOLDING lines). Read-only."""
    W, L, T = N.LAY['block']
    args = ['python3', '-I', FIXTURE, path, '--stock-corner', '15,15', '--stock-thickness', '%g' % thick,
            '--stock-size', '%g,%g' % (W, L), '--clamp', '%g,%g,%g,%g,-1' % (W + 0.5, L / 2 - 8, W + 15.5, L / 2 + 8),
            '--clamp', '%g,%g,%g,%g,-1' % (W / 2 - 8, L + 0.5, W / 2 + 8, L + 15.5), '--json']
    r = subprocess.run(args, capture_output=True, text=True)
    try:
        j = json.loads(r.stdout)
    except Exception:
        return dict(ok=False, error=(r.stderr or r.stdout)[-400:])
    return dict(ok=j['ok'], issues=j['issues'][:6], bbox_work=j['bbox_work'], exit=r.returncode,
                clamps='right face X%.1f..%.1f Y%.1f..%.1f and back face X%.1f..%.1f Y%.1f..%.1f, top at Z-1.0' % (
                    W + 0.5, W + 15.5, L / 2 - 8, L / 2 + 8, W / 2 - 8, W / 2 + 8, L + 0.5, L + 15.5))


def free_point(lines, surf0, z_top, inside):
    """The first line of the free section after which the part is no longer joined to the frame (bisection: cutting
    only takes wood away). The section is replayed from the wood as it stands at its start (it opens with its own
    rapid to Z15). Returns (index into lines or None, the section's first line, the wood at its start)."""
    m_bot = N.bottom_xy
    k0 = next(i for i, l in enumerate(lines) if l.startswith('(Free the part'))
    s_pre, _, _ = EC.simulate(lines[:k0], m_bot, surf=surf0.copy())
    tool = None
    for q in lines[:k0]:
        m6 = re.match(r'T(\d+)\s*M6', K.code(q))
        if m6:
            tool = m6.group(1)

    def free_after(k):
        s, _, _ = EC.simulate(['T%sM6' % tool, 'G0 Z15.0'] + lines[k0:k + 1], m_bot, surf=s_pre.copy())
        return not held(z_top, -s, inside)['held']
    lo, hi = k0, len(lines) - 1
    if not free_after(hi):
        return None, k0, s_pre
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if free_after(mid):
            hi = mid
        else:
            lo = mid
    return hi, k0, s_pre


def main():
    W, L, T = N.LAY['block']
    lay = N.LAY
    r = lay['parts'][K.NAME]
    face_t, face_b = K.FACE_T, K.FACE_B
    fa, fe, fn = (os.path.join(OUT, q) for q in (K.F_TOP, K.F_BOT_E, K.F_BOT_N))
    A, BE, BN = (open(f).read().splitlines() for f in (fa, fe, fn))
    build = json.load(open(os.path.join(OUT, 'keystone_build.json')))
    prep = json.load(open(os.path.join(JOB, 'prep.json')))
    plain_top, plain_bot = N.envelopes()                                 # the carve model: plain cover, hole plugged
    N.LAY['parts_dir'] = os.path.join(JOB, 'real')
    real_top, real_bot = N.envelopes()                                   # the STEP: engraved, the hole open
    N.LAY['parts_dir'] = os.path.join(JOB, 'parts')
    inside = np.isfinite(plain_top)                                      # the outline (the hole plugged)
    real_in = np.isfinite(real_top)
    m_top, m_bot = (lambda x, y: (x, y)), N.bottom_xy
    rep = dict(job='keystone', programs=[K.F_TOP, K.F_BOT_E, K.F_BOT_N], blank=[W, L, T], step=prep['step'],
               engraving_deeper_than_step=prep['engraving']['deeper'])
    print('simulating...', flush=True)
    s1, rapA, rubA = EC.simulate(A, m_top)
    nutA = EC.simulate.nut
    sE, rapE, rubE = EC.simulate(BE, m_bot)
    nutE = EC.simulate.nut
    sN, rapN, rubN = EC.simulate(BN, m_bot)
    nutN = EC.simulate.nut
    z_top = T + s1
    zbE, zbN = -sE, -sN
    X_, Y_ = np.meshgrid((np.arange(s1.shape[0]) + 0.5) * N.PX, (np.arange(s1.shape[1]) + 0.5) * N.PX, indexing='ij')
    hole = json.load(open(lay['holes_file']))[0]
    cyl = [f for f in hole['faces'] if f['kind'] == 'cyl'][0]
    cone = [f for f in hole['faces'] if f['kind'] == 'cone'][0]
    rh = np.hypot(X_ - cyl['x'], Y_ - cyl['y'])
    csk_zone = rh <= cone['d_top'] / 2 + 0.3
    # ---------------------------------------------------------------- matches the STEP
    deeper = prep['engraving']['deeper']
    groove = real_in & (real_bot - plain_bot > 0.05) & ~csk_zone          # the STEP's grooves (bottom side)
    groove_zone = binary_dilation(groove, iterations=4)                    # a V 0.3 deeper is 0.16 wider (more up a tilt); plus the grid
    # one cell either way (review finding 3, 2026-12-12: size 5, two cells, hid a 0.18 gouge into the flange's inner wall)
    top_ok = minimum_filter(np.where(real_in, real_top, -1e9), size=3)
    bot_ok = maximum_filter(np.where(real_in, real_bot, 1e9), size=3)
    g1 = real_in & (z_top < top_ok - 0.05)
    rep['overcut_from_side1'] = dict(cells=int(g1.sum()), worst=round(float(np.max(np.where(g1, top_ok - z_top, 0))), 3),
                                     spots=spots(g1, top_ok - z_top))
    gx, gy = np.gradient(np.where(real_in, plain_bot, np.nan), N.PX)
    slope_k = np.nan_to_num(np.sqrt(1 + gx ** 2 + gy ** 2), nan=1.0).clip(1.0, 3.0)
    for nm, zb, with_e in (('with_star_chart', zbE, True), ('no_star_chart', zbN, False)):
        allow = maximum_filter(np.where(groove_zone, bot_ok + deeper * slope_k, bot_ok), size=3) if with_e else bot_ok   # the V's flank: a cell;
        # the chart is cut 'deeper' along the face's normal (engrave_block1), which is deeper * sqrt(1 + slope^2) upright
        g2 = real_in & (zb > allow + 0.05) & (~groove_zone if not with_e else True)
        rep['overcut_from_side2_' + nm] = dict(cells=int(g2.sum()), worst=round(float(np.max(np.where(g2, zb - allow, 0))), 3),
                                               spots=spots(g2, zb - allow))
    core = binary_erosion(real_in, iterations=4) & ~csk_zone & (rh > cyl['d'] / 2 + 0.5)
    def flat(z):
        zz = np.where(real_in, z, np.nan)
        return (maximum_filter(np.nan_to_num(zz, nan=-1e3), size=5) - minimum_filter(np.nan_to_num(zz, nan=1e3), size=5)) < 0.3
    core_t, core_b = core & flat(real_top), core & flat(plain_bot) & ~binary_dilation(groove, iterations=3)
    left_t = np.where(real_in, z_top - real_top, 0)
    left_b = np.where(real_in, plain_bot - zbN, 0)
    rep['left_on_inside_vs_step'] = stats(left_t, core_t)
    rep['left_on_inside_over_0_3'] = spots(core_t & (left_t > 0.3), left_t)
    rep['left_on_face_vs_step'] = stats(left_b, core_b)
    rep['left_on_face_over_0_3'] = spots(core_b & (left_b > 0.3), left_b)
    # the edges (review finding 2, 2026-12-12): the rounds on the part's edges, which core and flat() leave out. Wood
    # left over the STEP within EDGE_BAND of the silhouette, one cell in from it (the grid), the hole's zone aside
    sil_r = binary_fill_holes(real_in)
    d_in = distance_transform_edt(sil_r) * N.PX
    eb = sil_r & (d_in > N.PX + 1e-6) & (d_in <= EDGE_BAND) & ~csk_zone
    ring03 = sil_r & (d_in > 0.25) & (d_in <= 0.35) & ~csk_zone
    # what no pass may reach: past each side's slot floor (side 1's outline at T - top_outline, side 2's at bottom_outline,
    # model z) the edge pass would cut the skin; wood there stays for hand work and is counted apart
    slot1, slot2 = T - build['top_outline'][-1], build['bottom_outline'][-1]
    for nm, lft, reach in (('inside_side1', np.where(real_in, z_top - real_top, 0), np.where(real_in, z_top - np.maximum(real_top, slot1), 0)),
                           ('outer_face_side2', np.where(real_in, plain_bot - zbN, 0), np.where(real_in, np.minimum(plain_bot, slot2) - zbN, 0))):
        lp = np.clip(lft, 0, None)
        reach = np.minimum(np.clip(reach, 0, None), lp)            # where a side cut deeper than its slot (the notch), nothing is out of reach
        rep['left_on_edges_' + nm + '_reachable'] = dict(
            over_0_3_mm2=round(float((eb & (reach > 0.3)).sum() * N.PX ** 2), 1), volume_mm3=round(float(np.clip(reach, 0, None)[eb].sum() * N.PX ** 2), 1),
            worst=round(float(reach[eb].max()), 3), spots=spots(eb & (reach > 0.3), reach))
        rep['left_on_edges_' + nm + '_past_the_slot_floor_hand_work'] = dict(
            mm2=round(float((eb & (lp - reach > 0.3)).sum() * N.PX ** 2), 1), volume_mm3=round(float((lp - reach)[eb].sum() * N.PX ** 2), 1),
            worst=round(float((lp - reach)[eb].max()), 3), spots=spots(eb & (lp - reach > 0.3), lp - reach))
        rep['left_on_edges_' + nm] = dict(
            band_mm=EDGE_BAND, over_0_3_mm2=round(float((eb & (lft > 0.3)).sum() * N.PX ** 2), 1),
            over_0_1_mm2=round(float((eb & (lft > 0.1)).sum() * N.PX ** 2), 1), volume_mm3=round(float(lp[eb].sum() * N.PX ** 2), 1),
            worst=round(float(lft[eb].max()), 3), p95=round(float(np.percentile(lft[eb], 95)), 3),
            at_0_3_inside_pct_over_0_3=round(100.0 * float((ring03 & (lft > 0.3)).sum()) / max(1, ring03.sum()), 1),
            spots=spots(eb & (lft > 0.3), lft))
    # the star chart against the STEP's grooves: cut depth into the face vs the STEP's depth + deeper
    want = (real_bot - plain_bot) + deeper
    got = zbE - plain_bot
    gz = groove & binary_erosion(real_in, iterations=2)
    hi_ok, lo_ok = maximum_filter(np.where(gz, want, 0), size=3), minimum_filter(np.where(gz, want, 9), size=3)
    dev = np.where(gz, np.where(got > hi_ok, got - hi_ok, np.where(got < lo_ok, got - lo_ok, 0.0)), 0.0)
    rep['star_chart_vs_step'] = dict(
        step_groove_mm2=round(float(gz.sum() * N.PX ** 2), 1), step_depth_p50=round(float(np.percentile((real_bot - plain_bot)[gz], 50)), 3),
        step_depth_max=round(float((real_bot - plain_bot)[gz].max()), 3), planned_extra=deeper,
        cut_depth_p50=round(float(np.percentile(got[gz], 50)), 3), cut_depth_max=round(float(got[gz].max()), 3),
        cells_within_0_1_of_plan_pct=round(100.0 * float((np.abs(dev) <= 0.1)[gz].sum()) / max(1, gz.sum()), 1),
        cells_cut_at_least_step_depth_pct=round(100.0 * float((got >= (real_bot - plain_bot) - 0.05)[gz].sum()) / max(1, gz.sum()), 1),
        deeper_than_plan_worst=round(float(dev.max()), 3), shallower_than_plan_worst=round(float(-dev.min()), 3),
        cut_off_the_chart_cells=int((core & ~binary_dilation(groove, iterations=4) & (zbE - zbN > 0.05)).sum()),
        no_star_chart_file_cuts_none=bool(float(np.max(np.where(gz, zbN - plain_bot, 0))) < 0.05))
    # the hole and the countersink
    through = z_top <= np.minimum(zbE, zbN) + 1e-6
    hole_core = rh <= cyl['d'] / 2 - 0.3
    rep['bolt_hole'] = dict(d=cyl['d'], x=cyl['x'], y=cyl['y'], open_through_pct=round(100.0 * float((hole_core & through).sum()) / max(1, hole_core.sum()), 1),
                            wall_overcut_cells=int(((rh > cyl['d'] / 2 + 0.15) & (rh < cone['d_top'] / 2 - 0.3) & through &
                                                    (z_top < cone['z1'] - 0.05)).sum()))
    ann = (rh > cyl['d'] / 2 + 0.15) & (rh < cone['d_top'] / 2 - 0.15)
    cone_z = cone['z0'] + (cone['d_top'] / 2 - rh)                         # the cone's surface (model z), 45 deg
    cz = np.where(ann, zbN - cone_z, 0)
    rep['countersink'] = dict(d_at_face=cone['d_top'], depth=round(cone['z1'] - cone['z0'], 3),
                              deviation_p50=round(float(np.percentile(cz[ann], 50)), 3), deviation_min=round(float(cz[ann].min()), 3),
                              deviation_max=round(float(cz[ann].max()), 3),
                              note='cut z minus the cone (model z): + means cut past the cone, - means wood left on it; the grid '
                                   'puts 0.07 either way on a 45 deg wall')
    # through only round the outline
    sil = binary_fill_holes(inside)
    dist = distance_transform_edt(~sil) * N.PX
    band = (dist > 0.3) & (dist < 1.5)
    for nm, zb in (('with_star_chart', zbE), ('no_star_chart', zbN)):
        th = z_top <= zb + 1e-6
        lab, k = label(band & ~th)
        rep['outline_through_' + nm] = dict(pct=round(100.0 * float((band & th).sum()) / max(1, band.sum()), 2), bridges=int(k))
        rep['cut_through_inside_part_cells_' + nm] = int((binary_erosion(inside, iterations=2) & th & ~(rh <= cyl['d'] / 2 + 0.3)).sum())
    # ---------------------------------------------------------------- held until the last cut
    print('held until the free cut...', flush=True)
    for nm, B in (('with_star_chart', BE), ('no_star_chart', BN)):
        k_free, k0, s_pre = free_point(B, np.zeros_like(s1), z_top, inside)
        h_pre = held(z_top, -s_pre, inside)
        sk = (z_top - (-s_pre))[band]
        h_end = held(z_top, zbE if nm.startswith('with') else zbN, inside)
        last = None
        if k_free is not None:
            zs = [K.words(K.code(q)).get('Z') for q in B[k0:k_free + 1]]
            zs = [z for z in zs if z is not None]
            last = min(zs) if zs else None
        free_levels = build['free']
        rep['held_' + nm] = dict(
            before_free_cut=h_pre, skin_under_side1_slot_before_free_cut=dict(min=round(float(sk.min()), 3), p50=round(float(np.median(sk)), 3)),
            free_section_starts_line=k0 + 1, part_comes_free_at_line=None if k_free is None else k_free + 1,
            deepest_z_when_free=last, free_levels_model_z=free_levels,
            free_only_at_the_last_level=bool(last is not None and abs(-last - free_levels[-1]) < 0.06),
            lines_after_it=None if k_free is None else len(B) - k_free - 1, after_everything=h_end)
    # ---------------------------------------------------------------- rapids, the zero off, the cone bits, the nut
    print('rapids and the zero-off audit...', flush=True)
    rep['rapids_into_wood'] = {K.F_TOP: len(rapA), K.F_BOT_E: len(rapE), K.F_BOT_N: len(rapN)}
    rep['t3_shank_rubs_block1'] = {K.F_TOP: len(rubA), K.F_BOT_E: len(rubE), K.F_BOT_N: len(rubN)}
    rm = {}
    for nm, ln, side in ((K.F_TOP, A, 'top'), (K.F_BOT_E, BE, 'bottom'), (K.F_BOT_N, BN, 'bottom')):
        n_, w_, ex = rapid_margins(ln, side, np.zeros_like(s1))
        rm[nm] = dict(rapids_within_0_3=n_, least_clearance=w_, worst=ex)
    rep['rapid_clearance_grid'] = rm
    audit = {}
    for lbl, sh in SHIFTS:
        _, ra, ua = EC.simulate(A, m_top, sh)
        _, re_, ue = EC.simulate(BE, m_bot, sh)
        _, rn, un = EC.simulate(BN, m_bot, sh)
        allr = ra + re_ + rn
        bad = [c for c in allr if c[4] > 0.1]
        audit[lbl] = dict(rapids_over_0_1=len(bad), worst_rapid=round(max([c[4] for c in allr] or [0]), 3), t3_rubs=len(ua) + len(ue) + len(un))
    rep['zero_off_audit'] = audit
    rep['cone_bits_wood_above_flutes'] = {K.F_BOT_E: cone_above_flutes(BE, 'bottom', np.zeros_like(s1)),
                                          K.F_BOT_N: cone_above_flutes(BN, 'bottom', np.zeros_like(s1))}
    rep['collet_nut_least_clearance'] = {K.F_TOP: round(nutA[0], 2), K.F_BOT_E: round(nutE[0], 2), K.F_BOT_N: round(nutN[0], 2)}
    # ---------------------------------------------------------------- the Z1's rules
    rules, reach, travel = {}, {}, {}
    for nm, ln, face in ((K.F_TOP, A, face_t), (K.F_BOT_E, BE, face_b), (K.F_BOT_N, BN, face_b)):
        rules[nm] = z1_rules(ln, face)
        tool, dz = None, {}
        for s in ln:
            c = K.code(s)
            m6 = re.match(r'T(\d+)\s*M6', c)
            if m6:
                tool = int(m6.group(1))
            z = K.words(c).get('Z')
            if z is not None and tool is not None and not re.match(r'G(28|53)\b', c):
                dz[tool] = min(dz.get(tool, 99.0), z)
        reach[nm] = {'T%d' % t: dict(deepest_z=round(z, 3), below_faced=round(-face - z, 3), collet_nut_over_z0=round(STICK + z, 2))
                     for t, z in dz.items()}
        H.Z_BOTTOM = -(STICK - 1.0)
        try:
            H.check_travel(ln, nm)
            travel[nm] = 'inside the blank plus the facing margin (2.5 in X, 4.5 in Y)'
        except Exception as e:
            travel[nm] = 'FAIL: %s' % e
    rep['z1_rules'] = rules
    # the two side-2 files: the same code, line for line, but for the T2 block (comments aside)
    i = next(k for k, l in enumerate(BE) if l.startswith('(T2, the 30 deg V-bit: THE STAR CHART'))
    j = next(k for k, l in enumerate(BE) if k > i and l.startswith('(The outline last'))
    codes = lambda L: [K.code(l) for l in L if K.code(l)]
    rep['side2_files_same_but_the_star_chart'] = codes(BE[:i] + BE[j:]) == codes(BN)
    rep['reach'] = reach
    rep['travel'] = travel
    rep['fixture_check'] = {K.F_TOP: fixture(fa, T), K.F_BOT_E: fixture(fe, T - face_t), K.F_BOT_N: fixture(fn, T - face_t)}
    rep['times'] = {}
    for f in (fa, fe, fn):
        r_ = subprocess.run([sys.executable, '-I', '-B', os.path.join(B1, 'nc_time.py'), f], capture_output=True, text=True)
        rep['times'][os.path.basename(f)] = r_.stdout.strip().splitlines()[0] if r_.stdout else r_.stderr[-200:]
    # ---------------------------------------------------------------- problems
    pr = []
    if rep['overcut_from_side1']['cells'] and rep['overcut_from_side1']['worst'] > 0.1:
        pr.append('overcut from side 1: %s' % rep['overcut_from_side1'])
    for nm in ('with_star_chart', 'no_star_chart'):
        o = rep['overcut_from_side2_' + nm]
        if o['cells'] and o['worst'] > 0.1:
            pr.append('overcut from side 2 (%s): %s' % (nm, o))
        ot = rep['outline_through_' + nm]
        if ot['pct'] < 99.5 or ot['bridges']:
            pr.append('outline not through all round (%s): %s' % (nm, ot))
        if rep['cut_through_inside_part_cells_' + nm] > 20:
            pr.append('cut through inside the part (%s)' % nm)
        hd = rep['held_' + nm]
        if not hd['before_free_cut']['held']:
            pr.append('the part comes free before the free cut (%s)' % nm)
        if not hd['free_only_at_the_last_level']:
            pr.append('the part is not freed by the free cut\'s last level (%s): %s' % (nm, hd))
        if hd['after_everything']['held'] or hd['after_everything']['loose_pieces'] or hd['before_free_cut']['loose_pieces']:
            pr.append('held after the end, or loose wood (%s): %s' % (nm, hd['after_everything']))
        if hd['skin_under_side1_slot_before_free_cut']['min'] < K.SKIN - 0.5:
            pr.append('skin under side 1\'s slot only %s (%s)' % (hd['skin_under_side1_slot_before_free_cut'], nm))
    for k_ in ('left_on_edges_inside_side1_reachable', 'left_on_edges_outer_face_side2_reachable'):
        if rep[k_]['over_0_3_mm2'] > EDGE_LIMIT_MM2:
            pr.append('wood left on the edges where the edge pass reaches, %s: %s mm2 over 0.3' % (k_, rep[k_]['over_0_3_mm2']))
    for k_ in ('left_on_inside_over_0_3', 'left_on_face_over_0_3'):
        big = [q for q in rep[k_] if q['mm2'] > 2.0]
        if big:
            rep.setdefault('wood_left_spots_over_2mm2', {})[k_] = big
    sc = rep['star_chart_vs_step']
    if sc['cells_cut_at_least_step_depth_pct'] < 90 or sc['deeper_than_plan_worst'] > 0.15 or sc['cut_off_the_chart_cells'] > 20 or not sc['no_star_chart_file_cuts_none']:
        pr.append('star chart off the STEP: %s' % sc)
    if rep['bolt_hole']['open_through_pct'] < 99:
        pr.append('the bolt hole is not open: %s' % rep['bolt_hole'])
    if rep['countersink']['deviation_max'] > 0.15:
        pr.append('countersink cut past its cone: %s' % rep['countersink'])
    if sum(rep['rapids_into_wood'].values()):
        pr.append('rapids into wood: %s' % rep['rapids_into_wood'])
    for nm, v in rm.items():
        if v['rapids_within_0_3']:
            pr.append('%s: %d rapids within 0.3 of the wood: %s' % (nm, v['rapids_within_0_3'], v['worst'][:2]))
    for lbl, a in audit.items():
        if a['rapids_over_0_1'] or a['t3_rubs']:
            pr.append('zero %s: %d rapids into wood, %d T3 rubs' % (lbl, a['rapids_over_0_1'], a['t3_rubs']))
    for nm, v in rep['cone_bits_wood_above_flutes'].items():
        if v[0]:
            pr.append('%s: a cone bit with wood above its flutes %d times, worst %.2f' % (nm, v[0], v[1]))
    if sum(rep['t3_shank_rubs_block1'].values()):
        pr.append('T3 shank rubs: %s' % rep['t3_shank_rubs_block1'])
    if min(rep['collet_nut_least_clearance'].values()) < 1.0:
        pr.append('collet nut within 1.0 of the wood: %s' % rep['collet_nut_least_clearance'])
    for nm, b in rules.items():
        for k_, v in b.items():
            if k_ == 'tools':
                if any(t not in (2, 3, 20) for t in v):
                    pr.append('%s: a tool other than T2, T3, T20: %s' % (nm, v))
            elif isinstance(v, dict) and v['count']:
                pr.append('%s: %s at lines %s' % (nm, k_, v['lines']))
            elif v is True:
                pr.append('%s: %s' % (nm, k_))
    for nm, rr in reach.items():
        for t, v in rr.items():
            if t == 'T20' and v['below_faced'] > FLUTE[20] + 0.01:
                pr.append('%s: T20 past its flutes: %s' % (nm, v))
    for nm, v in travel.items():
        if v.startswith('FAIL'):
            pr.append('travel: %s' % v)
    for nm, v in rep['fixture_check'].items():
        if not v.get('ok'):
            pr.append('fixture_check %s: %s' % (nm, v.get('issues') or v.get('error')))
    if not rep['side2_files_same_but_the_star_chart']:
        pr.append('the two side-2 files differ outside the star chart')
    rep['problems'] = pr
    json.dump(rep, open(os.path.join(OUT, 'keystone_check.json'), 'w'), indent=1, default=str)
    np.savez_compressed(os.path.join(JOB, 'sim.npz'), z_top=z_top, z_bot_with=zbE, z_bot_without=zbN, real_top=real_top, real_bot=real_bot,
                        plain_top=plain_top, plain_bot=plain_bot)
    picture(z_top, zbE, real_top, real_bot, inside, T)
    print(json.dumps(rep, indent=1, default=str))
    return rep


def picture(z_top, z_bot, real_top, real_bot, inside, T):
    from PIL import Image
    def shade(z, lo, hi):
        a = np.clip((z - lo) / (hi - lo), 0, 1)
        return (np.stack([a * 0.8 + 0.1, a * 0.6 + 0.1, a * 0.4 + 0.1], -1) * 255).astype(np.uint8)
    def diff(d, m):
        d = np.where(m, d, 0)
        rgb = np.full(d.shape + (3,), 235, np.uint8)
        rgb[m] = 200
        rgb[m & (d > 0.1)] = (200, 60, 40)
        rgb[m & (d < -0.1)] = (40, 90, 200)
        return rgb
    im1 = shade(np.rot90(z_top), 0, T)
    im2 = shade(np.rot90(-z_bot[::-1, :]), -T, 0)
    d1 = diff(np.rot90(np.where(np.isfinite(real_top), z_top - real_top, 0)), np.rot90(inside))
    d2 = diff(np.rot90((np.where(np.isfinite(real_bot), real_bot - z_bot, 0))[::-1, :]), np.rot90(inside[::-1, :]))
    gap = np.full((im1.shape[0], 12, 3), 255, np.uint8)
    img = np.concatenate([im1, gap, im2, gap, d1, gap, d2], axis=1)
    Image.fromarray(img).resize((img.shape[1] * 3, img.shape[0] * 3), Image.NEAREST).save(os.path.join(OUT, 'keystone_sim.png'))


if __name__ == '__main__':
    sys.exit(1 if main()['problems'] else 0)
