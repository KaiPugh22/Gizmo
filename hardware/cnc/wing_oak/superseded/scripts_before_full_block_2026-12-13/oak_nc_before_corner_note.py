"""
The wings' oak parts on the Z1: one job (one blank, both wings' copies of a part) per run, on block1's pipeline the
way eye_back_nc.py builds the eye back. Tape plus clamps, the whole blank turned over like a page between the sides,
no tabs. README.md beside this file says why.

    ~/.local/share/crown-cad/bin/python -I oak_prep.py <job> [--stock W L T]     first
    ~/.local/share/crown-cad/bin/python -I oak_nc.py <job>                        then this; oak_check.py after
    ~/.local/share/crown-cad/bin/python -I patch_originals.py <job>               then this, before oak_check.py and resume_menu.py

Writes nc/<job>/:
    <job>_TOP.cnc                the first side, whole
    <job>_BOTTOM_page.cnc        turned like a page: everything but the outline
    <job>_BOTTOM_engrave.cnc     T2, the engraving (only for jobs with one): OPTIONAL, skip it if you like
    <job>_BOTTOM_outline.cnc     T20, the outline and the cut that frees the parts: always last
"""
import json
import math
import re
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B1 = os.path.normpath(os.path.join(HERE, '..', 'block1'))
EBD = os.path.normpath(os.path.join(HERE, '..', 'eye_back'))
sys.path.insert(0, HERE)

REACH = 17.0                # T20's flutes below its tip; the bit sticks out 20
REACH_SHANK = 18.9          # deepest T20 may go: past its flutes the plain 3.175 shank runs in the slot the flutes cut,
                            # and the collet nut stays 1.1 over Z0 (README, "Reach"). Only the servo cap's pocket needs it
OVERLAP = 1.0               # each side's outline runs this far past the middle (the seam in the middle, both sides past
                            # the compression bit's ~3 mm up-cut zone)
FREE_STEP = 1.0             # the last 2 mm before the two sides meet, in 1 mm steps: small steps only at cut-out
THIN = 10.0                 # a part this thin or thinner is cut right through from its second side
FIRST_MIN = 6.0             # a through outline's first level at least this deep: past the up-cut zone
T3_TIP_R = 0.05
T9_S, T9_F, HEX_STEP = 6700, 400, 0.4     # the 2.0 corn bit at half its hardwood preset (skill, 2026-12-09)
F_T3, S_T3 = 600, 10000
AIR_MIN = 0.05              # mm3: a pass cutting less is dropped as air (block1's 0.5 dropped a real floor pass)
OPEN_OUT = 3.2              # an open hollow's mouth carried this far out into the waste: inside the outline's slot band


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
    """T3 along each part's outline, its tip below the face so the 90 deg cone leaves a 45 deg chamfer of the item's
    leg on the part (the other half of the V is in the waste the outline takes later). The fallback oak cap only."""
    import numpy as np
    out = []
    for o in items:
        pts = np.array(o['outline'], float)
        sa = 0.5 * np.sum(pts[:-1, 0] * pts[1:, 1] - pts[1:, 0] * pts[:-1, 1])
        if sa > 0:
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
    """A nut pocket with T9 (2.0) round the bolt hole T20 has bored: the fallback oak cap only."""
    rb = 1.0
    a = math.radians(o['flat_deg'])
    rin = (o['af'] / 2 - rb) / math.cos(math.radians(30))
    verts = [(rin * math.cos(a + math.radians(30 + 60 * k)), rin * math.sin(a + math.radians(30 + 60 * k))) for k in range(6)]
    x, y, zt = H.to_m(side, o['x'], o['y'], o['z_bot_mouth'])
    _, _, zf = H.to_m(side, o['x'], o['y'], o['z_pocket_end'])
    out = ['(%s: hex AF %.2f, R %.1f corners, %.2f deep)' % (o['what'], o['af'], rb, zt - zf),
           'G0 X%.3f Y%.3f' % (x, y), 'G0 Z%.3f' % (zt + 1.0), 'G1 Z%.3f F200' % (zt + 0.2)]
    z = zt + 0.2
    while z > zf + 1e-6:
        z = max(zf, z - HEX_STEP)
        out.append('G1 Z%.3f F200' % z)
        out.append('G1 X%.3f Y%.3f F%d' % (x + verts[0][0], y + verts[0][1], T9_F))
        for px, py in verts[1:] + verts[:1]:
            out.append('G1 X%.3f Y%.3f' % (x + px, y + py))
        out.append('G1 X%.3f Y%.3f' % (x, y))
    out.append('G0 Z15.0')
    return out


FINE = 4                    # an open slot's walls are found on a grid this many times finer than block1's 0.1 (review
                            # 2026-12-13: on the 0.1 grid the servo pocket's clearing ran 0.06 past its +y wall)


def real_depth(sec, title, z0, on):
    """A section's heading with the depth it really goes to, the deepest Z of its moves below z0, not its planned last level
    (review 2026-12-13: 'Inside the outline, 16.50 deep' went to Z-13.30 on the block's front; the servo pocket below is
    the open slot's). Only where on (the full-depth block's build), so the other jobs' programs stay as built."""
    import re
    if not on:
        return sec
    zs = [float(v) for q in sec for v in re.findall(r'Z([-+]?\d*\.?\d+)', re.sub(r'\(.*?\)', '', q))]
    if not zs:
        return sec
    new = '%s, to Z%.2f' % (title.replace(title.split(', ')[-1], '%.2f deep' % (z0 - min(zs))), min(zs))
    return [q.replace(title, new, 1) if title in q else q for q in sec]


def fine_env(N, i0, i1, j0, j1, f=FINE):
    """N.envelopes() again, over block1's cells [i0, i1) x [j0, j1) only, on a grid f times finer (the same sampling at
    cell centres). Returns top, bottom, the box's model x, y origin and the fine cell size."""
    import numpy as np
    px = N.PX / f
    nx, ny = (i1 - i0) * f, (j1 - j0) * f
    x0, y0 = i0 * N.PX, j0 * N.PX
    xs, ys = x0 + (np.arange(nx) + 0.5) * px, y0 + (np.arange(ny) + 0.5) * px
    top, bot = np.full((nx, ny), np.nan), np.full((nx, ny), np.nan)
    for k in N.LAY['parts']:
        V = N.stl_tris(os.path.join(N.LAY.get('parts_dir') or os.path.join(B1, 'parts'), k + '.stl'))
        lo, hi = V.min(1), V.max(1)
        V = V[(hi[:, 0] >= x0) & (lo[:, 0] <= x0 + nx * px) & (hi[:, 1] >= y0) & (lo[:, 1] <= y0 + ny * px)]
        for (xa, ya, za), (xb, yb, zb), (xc, yc, zc) in V:
            det = (yb - yc) * (xa - xc) + (xc - xb) * (ya - yc)
            if abs(det) < 1e-12:
                continue
            ia, ib = int(max(0, (min(xa, xb, xc) - x0) / px - 0.5)), int(min(nx - 1, (max(xa, xb, xc) - x0) / px + 0.5))
            ja, jb = int(max(0, (min(ya, yb, yc) - y0) / px - 0.5)), int(min(ny - 1, (max(ya, yb, yc) - y0) / px + 0.5))
            if ib < ia or jb < ja:
                continue
            X_, Y_ = np.meshgrid(xs[ia:ib + 1], ys[ja:jb + 1], indexing='ij')
            a = ((yb - yc) * (X_ - xc) + (xc - xb) * (Y_ - yc)) / det
            b = ((yc - ya) * (X_ - xc) + (xa - xc) * (Y_ - yc)) / det
            c = 1 - a - b
            m = (a >= -1e-9) & (b >= -1e-9) & (c >= -1e-9)
            if not m.any():
                continue
            Z = a * za + b * zb + c * zc
            t, u = top[ia:ib + 1, ja:jb + 1], bot[ia:ib + 1, ja:jb + 1]
            t[m] = np.fmax(t[m], Z[m])
            u[m] = np.fmin(u[m], Z[m])
    return top, bot, x0, y0, px


def open_slots(RN, N, side, start, env, sil):
    """Hollows that open through the outline (the block's back under its plate, the lead slots), cleared from this
    side to their own ceiling by offsets in from their walls, 0.03 off them, the open edge carried OPEN_OUT out into
    the waste; levels no deeper than 3.2 (README, "Three things block1's passes miss"). The walls are found on a grid
    FINE times finer, round each hollow (fine_env): on block1's 0.1 grid a wall's place is known only to a cell, and the
    0.03 came out anywhere from 0.07 short to 0.06 past it (review 2026-12-13; README, "Full-depth blocks")."""
    import numpy as np
    from scipy.ndimage import label, binary_dilation, binary_erosion, distance_transform_edt, distance_transform_cdt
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
            continue
        zc = float(env[m].min() - 0.005) if side == 'bottom' else float(env[m].max() + 0.005)
        depth = zc if side == 'bottom' else N.T - zc
        ii, jj = np.nonzero(m)
        pad = int(math.ceil((OPEN_OUT + RN.R + 1.0) / N.PX))
        i0, i1 = max(0, ii.min() - pad), min(m.shape[0], ii.max() + 1 + pad)
        j0, j1 = max(0, jj.min() - pad), min(m.shape[1], jj.max() + 1 + pad)
        tf, bf, x0, y0, pf = fine_env(N, i0, i1, j0, j1)
        ef = bf if side == 'bottom' else tf
        sf = np.isfinite(ef)
        hf = sf & ((np.nan_to_num(ef, nan=-1e9) > base + 0.3) if side == 'bottom' else (np.nan_to_num(ef, nan=1e9) < base - 0.3))
        mf = np.kron(m[i0:i1, j0:j1], np.ones((FINE, FINE), bool))
        lf, _ = label(hf)
        mine = np.unique(lf[mf & hf])
        cf = np.isin(lf, mine[mine > 0])                          # this hollow, on the fine grid
        mask = cf | ((distance_transform_cdt(~cf, metric='taxicab') * pf <= OPEN_OUT + 1e-9) & ~sf)
        # the distance to the nearest cell outside, less half a cell: the wall is between the two cell centres
        g = distance_transform_edt(mask) * pf - pf / 2 - (RN.R + 0.03)
        if g.max() <= 0:
            raise SystemExit('an open slot at %s too narrow for T20' % (np.argwhere(m).mean(0) * N.PX))
        loops, e = [], g.max() - 0.05
        while e >= 0.0:
            for lp in RN.contours(g / pf, e / pf):
                lp = RN.climb(RN.simplify(lp, 0.15 * FINE), g / pf)
                loops.append(np.column_stack([x0 + (lp[:, 0] + 0.5) * pf, y0 + (lp[:, 1] + 0.5) * pf]))
            if e == 0.0:
                break
            e = max(0.0, e - 1.4)
        k = max(1, math.ceil((depth - start) / 3.2 - 1e-9))
        lv = [round(start + (depth - start) * (q + 1) / k, 3) for q in range(k)]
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


def rest_islands(N, H, RN, lines, side, env, sil, surface, surf0=None):
    """Any island still standing more than 0.1 on a flat face after this side's passes so far: T20 down at its middle
    to the floor height and one small circle, where it fits clear of every wall (README)."""
    import numpy as np
    from scipy.ndimage import label, minimum_filter, maximum_filter, distance_transform_edt
    import eye_back_check as EC
    to_model = (lambda x, y: (x, y)) if side == 'top' else N.bottom_xy
    s, _, _ = EC.simulate(flat_comments(lines), to_model, surf=None if surf0 is None else surf0.copy())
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
        size = max(np.ptp(ii), np.ptp(jj)) * N.PX / 2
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


def flat_comments(lines):
    """G-code comments don't nest: inner brackets become square ones."""
    out = []
    for ln in lines:
        s = ln.strip()
        if s.startswith('(') and s.endswith(')') and (s[1:-1].count('(') or s[1:-1].count(')')):
            ln = '(' + s[1:-1].replace('(', '[').replace(')', ']') + ')'
        out.append(ln)
    return out


def finish_program(H, EB, lines, to_model, surf, face, name, z_bottom):
    """block1's safety chain on one program, starting from the height map `surf` (what is left when it starts)."""
    import ring_nc as RN_
    lines = flat_comments(lines)
    lines, air = H.drop_air(lines, to_model, surf.copy(), min_mm3=AIR_MIN)
    H.LIFT_OVER = EB.CLEAR
    keep_r = RN_.R                                                  # links clear the wood within 0.5 of the bit too, so a
    RN_.R = keep_r + 0.5                                            # zero 0.5 off doesn't rapid into a wall (skill, 2026-12-06)
    try:
        lines, _, _ = H.relink(lines, to_model, surf.copy(), margin=EB.CLEAR)
    finally:
        RN_.R = keep_r
    lines = EB.clear_entries(lines, -face)
    pl, ot, sl = H.analyse(lines, to_model, surf=surf.copy())
    lines = H.make_safe(lines, pl, ot, sl)
    lines = EB.high_after_tool_change(lines)
    lines, _ = xy_first_after_m6(lines)                             # nothing down over the tool setter (review 2026-12-12)
    H.Z_BOTTOM = z_bottom
    H.check_travel(lines, name)
    return lines, air, len(ot)


def facing_part(W, L, z, fx0, fy1, title):
    """The second side of a blank with room to spare, faced only round the parts (README, "A blank with room to spare"):
    T20 passes along Y, as eye_back's facing_deep, from past the right face (in air) towards fx0, and from past the front
    face (in air) to fy1, fx0 and fy1 being the faced area's edges (the cutter's edge; None: past that face too). Every
    plunge is in air past the front face; each pass's other end, and the step over there, cut into the wood at fy1."""
    D = 3.175
    step = 0.75 * D
    xa = (fx0 + D / 2) if fx0 is not None else (-D / 2 - 0.5)
    x = W + D / 2 + 0.5
    ya, yb = -4.0, ((fy1 - D / 2) if fy1 is not None else L + 4.0)
    out = ["", "(%s)" % title, "G0 Z15.0", "S10000 M3", "G0 X%.3f Y%.3f" % (x, ya), "G0 Z1.0", "G1 Z%.3f F280" % z]
    up = True
    while x > xa + 1e-9:
        out.append("G1 Y%.3f F1200" % (yb if up else ya))
        up = not up
        x = max(x - step, xa)
        out.append("G1 X%.3f" % x)
    out.append("G1 Y%.3f" % (yb if up else ya))
    out.append("G0 Z15.0")
    return out


def plain_text(s):
    """A comment's inner text with no brackets of any kind and no ';': the forms the Carvera has already run (none of
    the programs in Makera Studio's GCodes folder has a '[' or a nested '(' in a comment; review 2026-12-12). Bracketed
    asides become comma-separated ones."""
    import re
    s = s.replace(';', ',').replace('(', '[').replace(')', ']')
    while True:
        t = re.sub(r'\s*\[([^\[\]]*)\]', r', \1,', s)
        if t == s:
            break
        s = t
    for pat, rep in ((r',\s*,', ','), (r',\s*,', ','), (r',\s*([.:])', r'\1'), (r',\s+-\s', ' - '), (r':\s*,\s*', ': '),
                     (r'^\s*,\s*', ''), (r'\s*,\s*$', '')):
        s = re.sub(pat, rep, s)
    return s


def plain_lines(lines):
    """Every comment one plain (...) at the end of its line, nothing bracketed inside, no ';' (plain_text)."""
    out = []
    for q in lines:
        if '(' in q:
            i, j = q.index('('), q.rindex(')') if ')' in q else len(q)
            q = q[:i] + '(' + plain_text(q[i + 1:j]) + ')' + q[j + 1:]
        out.append(q)
    return out


def no_semicolons(path):
    """Comments are one plain (...) at the end of a line, with no ';' and no brackets in them (the Z1's rule, 2026-12-12;
    the brackets: review 2026-12-12): plain_lines on the file."""
    ln = open(path).read().splitlines()
    out = plain_lines(ln)
    if out != ln:
        open(path, 'w').write('\n'.join(out) + '\n')


POST_M6_Z = 15.0            # the height a rapid crosses the bed at after a tool change (machine-setup.md)


def f_after_m6(lines):
    """The first feed move (G1, G2, G3) after each tool change carries its own F: the Carvera's tool change and probe run
    between, so a feed left modal from before the M6 is not a feed the program sets (review 2026-12-13: the page's first
    T3 move down a counterbore read F300 from T20's last bore, feed_by_load having dropped the repeated F). The feed given
    is the one in force, so nothing runs at a different speed. Returns (lines, number of F words added)."""
    import re
    out, f_mod, mode, armed, n = [], None, 0, False, 0
    for ln in lines:
        c = re.sub(r'\(.*?\)', '', ln).strip().upper()
        if re.search(r'T\d+M6', c):
            armed = True
        gs = [int(g) for g in re.findall(r'G(\d+)', c) if int(g) in (0, 1, 2, 3)]
        if gs:
            mode = gs[-1]
        fm = re.search(r'F([-+]?\d*\.?\d+)', c)
        if armed and mode in (1, 2, 3) and re.search(r'[XYZ][-+]?\d', c):
            if not fm:
                if f_mod is None:
                    raise ValueError('a feed move after a tool change with no feed set at all: %s' % ln)
                cm = re.search(r'\(.*\)', ln)
                ln = re.sub(r'\(.*\)', '', ln).rstrip() + ' F%d' % round(f_mod) + ((' ' + cm.group(0)) if cm else '')
                n += 1
            armed = False
        if fm:
            f_mod = float(fm.group(1))
        out.append(ln)
    return out, n


def xy_first_after_m6(lines):
    """After a tool change the spindle waits over the tool setter at G53 Z-20, far over work Z15: a G0 Z15 there is a
    move down before any XY move (review 2026-12-12). So the Z-only moves between the M6 and the first XY move are
    dropped, and that XY move, a rapid, carries the highest of their Z: it leaves the setter at the parked height and
    comes down to Z15 only while it crosses, never below Z15. (XY first and Z15 on a line of its own can't be read by
    block1's simulators at the start of a program, where no Z is known yet.) Every feed move keeps its mode and feed;
    raises ValueError if not. Returns (lines, number of moves merged). README, "After a tool change"."""
    import re
    out, armed, pend, drop, n = [], False, [], set(), 0
    for i, s in enumerate(lines):
        c = re.sub(r'\(.*?\)', '', s).strip()
        if re.match(r'T\d+\s*M6', c):
            armed, pend = True, []
        elif armed:
            w = dict((k, float(v)) for k, v in re.findall(r'([XYZ])([-+]?\d*\.?\d+)', c))
            if 'X' in w or 'Y' in w:
                armed = False
                if pend:
                    if not re.match(r'G0\b', c) or 'Z' in w or re.search(r'G[123]\b', c):
                        raise ValueError('line %d: the first XY move after a tool change is not a plain rapid: %s' % (i + 1, s))
                    zt = max(pend)
                    if zt < POST_M6_Z - 1e-9:
                        raise ValueError('line %d: after a tool change the bit would cross at Z%g' % (i + 1, zt))
                    k = s.find('(')
                    code_, cm = (s[:k].rstrip(), ' ' + s[k:]) if k >= 0 else (s.rstrip(), '')
                    zs = ('%.1f' % zt) if abs(zt * 10 - round(zt * 10)) < 1e-6 else ('%.3f' % zt)
                    s = '%s Z%s%s' % (code_, zs, cm)
                    n += 1
            elif 'Z' in w:
                pend.append(w['Z'])
                drop.add(i)
                continue
        out.append(s)

    def feeds(ls, skip):
        mode, f, res = 0, None, []
        for i, s in enumerate(ls):
            c = re.sub(r'\(.*?\)', '', s).strip()
            gs = [int(g) for g in re.findall(r'G(\d+)', c) if int(g) in (0, 1, 2, 3)]
            if gs:
                mode = gs[-1]
            m = re.search(r'F([-+]?\d*\.?\d+)', c)
            if m:
                f = float(m.group(1))
            if i not in skip and re.search(r'[XYZ][-+]?\d*\.?\d', c) and mode != 0:
                res.append((mode, f, re.sub(r'\s+', ' ', c)))
        return res
    if feeds(lines, drop) != feeds(out, set()):
        raise ValueError('merging the moves after a tool change changed a feed move')
    return out, n


def clamp_text(lay, side, dz=0.0):
    """The clamp zones the layout gives for one side, for its HOLDING line (README, "A blank with room to spare")."""
    zs = [z for z in lay.get('clamp_zones', []) if z['side'] == side]
    return ' - '.join('zone %s [%s] X%.1f..%.1f Y%.1f..%.1f below Z%+.1f' % (z['id'], z['name'], z['rect'][0], z['rect'][1], z['rect'][2],
                                                                            z['rect'][3], z['below_z'] + dz) for z in zs)


Z_MAX = 600                 # the Z1's Z feed limit (machine-setup.md): no G1 asks Z for more
F_DOWN = 360                # a straight move down: as block1's plunges


def zfeed(path):
    """After feed_by_load: every G1 whose Z part would run faster than Z_MAX gets its own lower F (a straight move down:
    F_DOWN), and the line after gets the program's feed back. Also words block1's entry notes plainly (README)."""
    import re
    out, mode, f_prog, f_mach, x = [], 0, None, None, [None, None, None]
    n_slow = 0
    for ln in open(path).read().splitlines():
        ln = re.sub(r'\(safe entry, rapid: ([\d.]+) into wood(, ramped)?\)',
                    lambda m: '(safe entry: rapid to just over the wood, then down %s at a feed%s)' % (m.group(1), ', ramped' if m.group(2) else ', in pecks'), ln)
        ln = re.sub(r'\(safe entry, plunge: ([\d.]+) into wood(, ramped)?\)',
                    lambda m: '(safe entry: down %s at a feed%s)' % (m.group(1), ', ramped' if m.group(2) else ', in pecks'), ln)
        s = re.sub(r'\(.*?\)', '', ln).strip().upper()
        gs = [int(g) for g in re.findall(r'G(\d+)', s) if int(g) in (0, 1, 2, 3)]
        if gs:
            mode = gs[-1]
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZF])([-+]?\d*\.?\d+)', s))
        if 'F' in w:
            f_prog = w['F']
        if not any(k in w for k in 'XYZ') or mode == 0 or f_prog is None or None in x:
            if 'F' in w:
                f_mach = w['F']
            for i, k in enumerate('XYZ'):
                x[i] = w.get(k, x[i])
            out.append(ln)
            continue
        nxt = [w.get(k, x[i]) for i, k in enumerate('XYZ')]
        want = f_prog
        if mode == 1:
            dz = nxt[2] - x[2]
            dl = math.sqrt(sum((a - b) ** 2 for a, b in zip(nxt, x)))
            dxy = math.hypot(nxt[0] - x[0], nxt[1] - x[1])
            if dz < -1e-6 and dxy < 1e-6:
                want = min(want, F_DOWN)
            elif dl > 1e-9 and abs(dz) > 1e-9 and want * abs(dz) / dl > Z_MAX:
                want = math.floor(Z_MAX * dl / abs(dz))
        if want != f_mach or ('F' in w and abs(w['F'] - want) > 1e-6):
            cm = re.search(r'\(.*\)', ln)
            body = re.sub(r'\s*F[-+]?\d*\.?\d+', '', re.sub(r'\(.*\)', '', ln)).rstrip()
            ln = body + ' F%d' % round(want) + ((' ' + cm.group(0)) if cm else '')
            if want != f_prog:
                n_slow += 1
            f_mach = want
        out.append(ln)
        x = nxt
    open(path, 'w').write('\n'.join(out) + '\n')
    return n_slow


SHIFTS = ((0.5, 0, 0), (-0.5, 0, 0), (0, 0.5, 0), (0, -0.5, 0), (0, 0, -0.5))   # the skill's zero-off audit (2026-12-06)


def deslam(files, N, EC):
    """Every rapid that would meet wood with the zero 0.5 off (in X, Y or Z) becomes a feed at F1200: a wrong zero then
    cuts slowly instead of slamming (skill, 2026-12-06). files: [(path, side, before)] in run order. Returns the count."""
    import re
    import numpy as np
    m_top, m_bot = (lambda x, y: (x, y)), N.bottom_xy
    n_fixed = 0
    for _round in range(4):
        bad = {}
        for sh in SHIFTS:
            surf = None
            for f, side, _ in files:
                ln = open(f).read().splitlines()
                if side == 'top':
                    _, rap, _ = EC.simulate(ln, m_top, sh)
                else:
                    surf, rap, _ = EC.simulate(ln, m_bot, sh, surf=surf)
                for c in rap:
                    if c[4] > 0.1:
                        bad.setdefault(f, []).append((c[0] - sh[0], c[1] - sh[1], c[2] - sh[2]))
        if not bad:
            return n_fixed
        for f, pts in bad.items():
            ln = open(f).read().splitlines()
            P = np.array(pts)
            st, hit = {}, set()
            for i, l in enumerate(ln):
                mv, _, _ = N.moves([l], st)
                for q in mv:
                    if q[0] is None or not q[4]:
                        continue
                    if np.any((np.abs(P[:, 0] - q[0]) < 0.11) & (np.abs(P[:, 1] - q[1]) < 0.11) & (np.abs(P[:, 2] - q[2]) < 0.06)):
                        hit.add(i)
                        break
            if not hit:
                raise SystemExit('deslam: could not find the rapids in %s' % f)
            out, f_mod, mode, pos, restore = [], None, 0, [None, None, None], False
            for i, l in enumerate(ln):
                body = re.sub(r'\(.*?\)', '', l).upper()
                w = dict((k, float(v)) for k, v in re.findall(r'([XYZF])([-+]?\d*\.?\d+)', body))
                gs = [int(g) for g in re.findall(r'G(\d+)', body) if int(g) in (0, 1, 2, 3)]
                new = [w.get(k, pos[j]) for j, k in enumerate('XYZ')]
                if i in hit:
                    down = None not in pos and abs(new[0] - pos[0]) < 1e-6 and abs(new[1] - pos[1]) < 1e-6 and new[2] < pos[2]
                    if down:
                        fr = F_DOWN
                    else:
                        dl = math.sqrt(sum((a_ - b_) ** 2 for a_, b_ in zip(new, pos))) if None not in pos else 0
                        dz = abs(new[2] - pos[2]) if None not in pos else 0
                        fr = 1200 if dl < 1e-9 or 1200 * dz / dl <= Z_MAX else math.floor(Z_MAX * dl / dz)
                    if out and out[-1].startswith('(safe entry: rapid to just over the wood'):
                        out[-1] = out[-1].replace('(safe entry: rapid to just over the wood', '(safe entry: down to just over the wood at a feed')
                    out.append(re.sub(r'\bG0\b', 'G1', l).rstrip() + ' F%d (was a rapid: a feed in case the zero is off)' % fr)
                    n_fixed += 1
                    restore = True
                    mode = 1
                    pos = new
                    continue
                if gs:
                    mode = gs[-1]
                if restore and re.search(r'[XYZ]', body):
                    if not gs:                                  # the program's own mode here was a rapid
                        l = 'G0 ' + l.strip()
                        mode = 0
                    elif mode in (1, 2, 3) and 'F' not in w and f_mod is not None:
                        l = l.rstrip() + ' F%g' % f_mod         # and its own feed back
                    restore = False
                if 'F' in w:
                    f_mod = w['F']
                pos = new
                out.append(l)
            open(f, 'w').write('\n'.join(out) + '\n')
    raise SystemExit('deslam: rapids into wood with the zero off are still left')


def build(job):
    env_layout(job)
    import numpy as np
    import holes_nc as H, ring_nc as RN, nc_sim as N, by_part_nc as BP, ocl_finish as OF
    import front2 as F2
    import eye_back_nc as EB
    import eye_back_check as EC
    import oak_extra as X
    import skin as SK_
    OF.CACHE = os.path.join(HERE, 'ocl_cache')                    # caches stay in this folder
    W, L, T = N.W, N.L, N.T
    lay = N.LAY
    two = lay['sides'] == 2
    assert two, 'every oak job is two-sided now'
    face_t, face_b = lay['face_top'], lay['face_bottom']
    ops = json.load(open(os.path.join(HERE, job, 'ops.json')))['ops']
    OUT = os.path.join(HERE, 'nc', job)
    os.makedirs(OUT, exist_ok=True)
    RN.aggressive()
    RN.COVER_MIN = 0.1
    OF.DZ = 0.4                                                    # one contour finish on the walls (aggressive profile)
    OF.SAME = 0.03                                                 # a leaning wall moves 0.09 a level: every level is cut
    OF.STEEP, OF.SHALLOW = X.SLOPE_MAX, -1.0                       # contours on walls only; the slopes get oak_extra's rows

    top_env, bot_env = N.envelopes()
    sil = np.isfinite(top_env)
    names = list(lay['parts'])
    PL = [RN.Part(n, top_env, bot_env) for n in names]
    z_lo = min(r['z_bottom'] for r in lay['parts'].values())
    z_hi = max(r['z_top'] for r in lay['parts'].values())
    thick = z_hi - z_lo
    zc = (z_lo + z_hi) / 2
    seams = {r.get('seam') for r in lay['parts'].values()}
    assert len(seams) == 1, seams
    if seams != {None}:                                            # the block: over its boss walls (README, "The seam")
        zc = seams.pop()
    thin = thick <= THIN + 1e-6
    top_deep = round(T - float(np.nanmin(top_env)) + 0.1, 2)       # the lowest part surface seen from above, from Z0
    if top_deep > REACH_SHANK:
        raise SystemExit('%s: the top side needs %.2f, past what T20 can reach (%.1f)' % (job, top_deep, REACH_SHANK))
    reach_top = max(REACH, top_deep)
    EB.REACH = reach_top
    shank_note = None
    if top_deep > REACH:
        # top_deep is the deepest Z the program goes to (the floor is 0.1 higher): the note gives that, checked on the file
        # after it is written (review 2026-12-12: it said the floor's 18.80 and the nut 0.1 too high)
        shank_note = ('the deepest cut from this side is %.2f below Z0, %.2f past T20\'s 17 flutes: the plain shank (the same '
                      '3.175) runs in the slot its flutes cut, and the collet nut passes %.2f over Z0 (HOLDING above says how low '
                      'clamps must be)' % (top_deep, top_deep - REACH, 20.0 - top_deep))
    # ------------------------------------------------------------------ the top side
    if not thin:
        top_floor = zc - OVERLAP
        TOP_OUT = sorted({round(T - top_floor, 3), round((face_t + T - top_floor) / 2, 3)})
    else:
        top_floor = None
        TOP_OUT = []
    TOP_IN = EB.levels(top_deep, face_t) if top_deep > face_t + 0.2 else []
    csk_t = [o for o in ops if o.get('csk') and o.get('csk_side') == 'top']
    csk_b = [o for o in ops if o.get('csk') and o.get('csk_side') == 'bottom']
    cham = [o for o in ops if o['kind'] == 'chamfer']
    nuts = [o for o in ops if o['kind'] == 'nut']
    obores = [o for o in ops if o['kind'] == 'open_bore']
    engr = [o for o in ops if o['kind'] == 'engrave']

    def bores(side):
        """T20 helix bores for the M3 holes and the nut pockets' bolt holes (eye_back's t20_bores)."""
        items = []
        for o in ops:
            if o['kind'] == 'nut':
                if side == 'bottom':
                    items.append(dict(part=o['what'], x=o['x'], y=o['y'], d=o['d'], start=o['z_bot_mouth'], stop=o['z_hole_end']))
                continue
            if o['kind'] not in ('through', 'bore') or o['d'] < EB.T20_BORE_MIN - 1e-6:
                continue
            top, bot = o['z_top_mouth'], o['z_bot_mouth']
            if o['kind'] == 'through' and bot > z_lo + 0.5 and T - (bot - 0.5) <= REACH - 0.5:
                # it opens into a pocket the bottom cuts away (the block's plate over its back): all from the top, 0.5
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
        for o in ops:                                   # counterbores, from their own side to their floor (2026-12-13)
            cb = o.get('cbore')
            if cb and cb['side'] == side:
                items.append(dict(part=o['what'].split(',')[0] + ', its %.1f counterbore' % cb['d'], x=o['x'], y=o['y'], d=cb['d'],
                                  start=cb['z_mouth'], stop=cb['z_floor'], cbore=True))
        if not items:
            return [], items
        b = H.bore_section(side, items, 20, 3.175, REACH, 12000, EB.T20_BORE_F, EB.T20_PITCH)
        return (['', '(Holes bored with T20, already in: helix %g a turn at F%d)' % (EB.T20_PITCH, EB.T20_BORE_F)] +
                b[len(H.tool_block(20, 12000, '')) + 1:-len(H.end_block())]), items
    b_top, bt = bores('top')
    b_bot, bb = bores('bottom')
    for hb in bb:
        ht = [q for q in bt if abs(q['x'] - hb['x']) < 0.05 and abs(q['y'] - hb['y']) < 0.05]
        if ht and hb.get('bored_to', hb['start']) < ht[0].get('bored_to', ht[0]['start']) + 0.5:
            raise SystemExit('hole at %.2f %.2f: the two bores do not meet' % (hb['x'], hb['y']))
    ob_lines, ob_rec = [], []
    for o in obores:
        ln, rc = X.open_bore(H, o, face_t, T, 'top')
        if rc['deepest_below_z0'] > REACH:
            raise SystemExit('%s: the bore needs %.2f, past T20\'s flutes' % (o['what'], rc['deepest_below_z0']))
        ob_lines += ln
        ob_rec.append(rc)
    sp_top, sp_bot = EB.spot_moves(H, 'top', ops), EB.spot_moves(H, 'bottom', ops)
    for sp_, side_ in ((sp_top, 'top'), (sp_bot, 'bottom')):       # each mark's depth to 0.01, as HAND WORK AFTER gives it
        so = [o for o in ops if o['kind'] == 'spot' and o['side'] == side_]
        ci = [i for i, q in enumerate(sp_) if q.startswith('(spot for ')]
        assert len(ci) == len(so), (len(ci), len(so))
        for i, o in zip(ci, so):
            sp_[i] = '(spot for %s, %.1f: drill by hand %.2f deep from this surface)' % (o['what'], o['d'], o['depth'])
    what = lay['what']
    # pilots the program bores with the 0.8 corn (2026-12-13, README "Full-depth blocks"): no hand drilling for these
    pil_top = [o for o in ops if o['kind'] == 'pilot' and o['side'] == 'top']
    pil_bot = [o for o in ops if o['kind'] == 'pilot' and o['side'] == 'bottom']
    pl_top, pil_rec = X.pilot_bores(H, 'top', pil_top) if pil_top else ([], [])
    pl_bot, pr_ = X.pilot_bores(H, 'bottom', pil_bot) if pil_bot else ([], [])
    pil_rec += pr_
    deep_rec = []
    holes_job = bool(pil_top or pil_bot or any(o.get('cbore') for o in ops))   # the full-depth block's new paths (2026-12-13)

    def csk_lines(side, items):
        """T3 already in: countersinks as eye_back's, and those at a counterbore's floor by oak_extra.deep_countersinks."""
        plain = [o for o in items if not o.get('cbore')]
        deep = [o for o in items if o.get('cbore')]
        out = EB.countersinks(H, side, plain)[len(H.tool_block(3, 12000, '')) + 1:-len(H.end_block())] if plain else []
        if deep:
            dl, dr = X.deep_countersinks(H, side, deep)
            out += dl
            deep_rec.extend(dr)
        return out

    def pilot_block(side, lines):
        n_ = len(pil_top if side == 'top' else pil_bot)
        return (H.tool_block(4, X.T4_S, 'T4, the 0.8 corn bit, conservative: the %d pilots bored on a helix %g a turn at F%d, out every %.1f '
                             'for the chips' % (n_, X.T4_PITCH, X.T4_F, X.T4_CLEAR)) + ['G0 Z15.0'] + lines + H.end_block())
    tools_top = (['T20'] + (['T3'] if (csk_t or cham) else []) + (['T4'] if pil_top else []) + (['T2'] if sp_top else []) +
                 (['T20 again'] if TOP_OUT else []))
    RN.surface_z = lambda side, _fb=[face_b]: -face_t if side == 'top' else -_fb[0]
    hand_top = [o for o in ops if o['kind'] == 'spot' and o['side'] == 'top']
    near = 12 if shank_note else 6                                 # the collet nut comes down to Z0 in the deep pocket
    # where side 1's Z0 is touched off: on the raw top over the parts, between the front one and the one behind it
    # (review 2026-12-12: the header named no spot; skill 2026-12-06, "say exactly where Z0 is")
    bxs = sorted((lay['parts'][n]['box'] for n in names), key=lambda b: b[1])
    touch_top = (round(sum((b[0] + b[2]) / 2 for b in bxs) / len(bxs), 1),
                 round((bxs[0][3] + bxs[1][1]) / 2 if len(bxs) > 1 else (bxs[0][1] + bxs[0][3]) / 2, 1))
    A = ['(WING %s x%d - TOP SIDE, the first: %s, on the %g x %g x %g blank, LONG SIDE ALONG Y; XY0 front-left corner of '
         'the blank, Z0 on its raw top, touched off at X%.1f Y%.1f, over the parts, between the front one and the one behind it; '
         'tools: %s (%d tool loads). THE BLANK MUST BE %g WIDE ACROSS X, to 0.1: the turn for '
         'the second side mirrors X about it. Any other width or thickness: rebuild with --stock W L T first)'
         % (what.upper(), len(names), lay['faces'][0], W, L, T, touch_top[0], touch_top[1], ', '.join(tools_top), len(tools_top), W),
         '(PARTS - %s; the right wing\'s in front)' % '; '.join(
             '%s at X%.0f..%.0f Y%.0f..%.0f' % ((n,) + tuple(round(v) for v in (lay['parts'][n]['box'][0], lay['parts'][n]['box'][2],
                                                                                 lay['parts'][n]['box'][1], lay['parts'][n]['box'][3])))
             for n in names),
         '(HOLDING: X-Fasten tape under the whole blank on a flat sacrificial board, plus clamps. The facing takes the cutter '
         '%.1f past the left and right faces and %.1f past the front and back at Z-%.2f%s, so clamps and anything within %d mm '
         'of the blank must stand lower than %.1f above the bed; further out, below Z+9 (the collet nut). After the turn the '
         'second side faces %.2f lower, so there they must be lower than %.1f: simplest, set them at %.1f or lower now)'
         % (EB.FACE_SIDE, EB.FACE_END, face_t, ', and the collet nut comes down to Z+%.2f in the deep pocket' % (20.0 - top_deep) if shank_note else '',
            near, T - face_t - 0.5, face_b, T - face_t - face_b - 0.5, T - face_t - face_b - 0.5),
         '(ORDER: face %.2f; the bores%s; inside every part; openings; floors exact; inner edges; %s%s%s%s)' % (
             face_t, ' and the %s pocket bore' % ', '.join('%.1f' % o['d'] for o in obores) if obores else '',
             ('T3 %s; ' % ' and '.join((['countersinks'] if csk_t else []) + (['the 1.0 top chamfer'] if cham else []))) if (csk_t or cham) else '',
             ('T4 bores the %d pilots, below; ' % len(pil_top)) if pil_top else '',
             'T2 centre marks for the pilots (drill them by hand, below); ' if sp_top else '',
             ('the outline LAST, %.2f deep%s; the bottom\'s outline overlaps it %.1f' % (TOP_OUT[-1], ' from Z0, the raw top' if holes_job else '',
                                                                                     2 * OVERLAP)) if TOP_OUT else 'no outline from this side')]
    free = lay.get('free_blank')
    if free:
        A[2] = ('(HOLDING: X-Fasten tape under the whole blank on a flat sacrificial board, plus clamps BESIDE the blank, not on it: '
                'this side is faced all over, because after the turn it is the face the blank rests on. CLAMP ZONES, away '
                'from the parts, which sit front-left: %s. The facing takes the cutter %.1f past the left and right faces '
                'and %.1f past the front and back at Z-%.2f%s, so anything within 7 mm of the blank%s must stand lower than %.1f '
                'above the bed [below Z-1.0], further out below Z+9 [the collet nut])'
                % (clamp_text(lay, 'top'), EB.FACE_SIDE, EB.FACE_END, face_t,
                   ' and the collet nut comes down to Z+%.2f in the deep pocket' % (20.0 - top_deep) if shank_note else '',
                   ', 12 mm on the left and at the front,' if shank_note else '', T - face_t - 0.5))
    if lay.get('face_min', 0.5) < 0.5 - 1e-9:
        A.append('(EXCEPTION: built with each face faced only %.2f [--face-min], under the skill\'s 0.5 at least. README, "Thickness")'
                 % lay['face_min'])
    if free:
        # review 2026-12-12: "off by more than 0.2, rebuild" sent a thin blank to a prep that refuses it, and "at least L"
        # let a long blank keep a raw strip at the back that the turned blank would rest on
        t_min = lay['parts'][names[0]]['z_top'] - lay['parts'][names[0]]['z_bottom'] + 2 * lay.get('face_min', 0.5)
        A.append('(MEASURE FIRST: the blank must be %g across X to 0.1, see the first line, and %g along Y to 1: longer or '
                 'shorter, rebuild with --stock %g L T, L as measured, since the facing must reach past the back face and the '
                 'clamp zones behind it are measured from it. Thickness: %g to %g, run it as built, the parts come out as much '
                 'thicker or thinner than %g as the blank is. Thicker than %g: rebuild with --stock %g %g T, T as measured, '
                 'before cutting either side, README Rebuild. Thinner than %g: it cannot be made with %g faced off each side, '
                 'the prep refuses it, use thicker oak. Then tape it flat)'
                 % (W, L, W, round(T - 0.2, 2), round(T + 0.2, 2), T - lay['face_top'] - lay['face_bottom'], round(T + 0.2, 2),
                    W, L, round(min(T - 0.2, t_min), 2), lay.get('face_min', 0.5)))
    else:
        A.append('(HAND WORK BEFORE: measure the blank: %g across X [to 0.1, see the first line], at least %g along Y, and %g thick '
                 '[to 0.2]; if not, rebuild with --stock W L T; tape it flat)' % (W, L, T))
    if hand_top:
        kinds = {}
        for o in hand_top:
            kinds.setdefault((o['what'].split(' ', 1)[1], o['d'], o['depth']), []).append(o)
        A.append('(HAND WORK AFTER, before turning the blank: drill at each T2 mark, square to the face: %s)' % '; '.join(
            '%d x %s %.1f x %.2f deep' % (len(v), k[0], k[1], k[2]) for k, v in kinds.items()))
    if pil_top:
        kinds = {}
        for o in pil_top:
            kinds.setdefault((o['what'].split(' ', 1)[1], o['d'], o['bore_depth'], o['depth']), []).append(o)
        A.append('(PILOTS, NO HAND DRILLING: T4, the 0.8 corn bit, bores %s on a helix, below the faced face. T4\'s flutes are '
                 '5.5, so 0.5 of them stays over the face. Use M2 x 6 in them, not x 8: through the 2.5 tab an M2 x 6 goes 3.5 '
                 'into the oak, inside the pilot, an x 8 goes 5.5, past it. WATCH the first pilot: smoke or a burnt smell means '
                 'the bit is rubbing, stop)' % '; '.join(
                     '%d x %s %.1f x %.2f deep, the design\'s %.2f' % (len(v), k[0], k[1], k[2], k[3]) for k, v in kinds.items()))
    if shank_note:
        A.append('(REACH: %s)' % shank_note)

    def holes_text(side, t20, csk, pil):
        """The HOLES line (2026-12-13, Kai: "make sure that the holes are actually in cam"): every hole this side cuts, by bit."""
        out, by = [], {}
        for h_ in t20:
            k_ = ('counterbore' if h_.get('cbore') else 'hole', h_['d'], round(abs(h_.get('bored_to', h_['stop']) - h_['start']), 2),
                  round(h_.get('bored_to', h_['stop']) - T if side == 'top' else -h_.get('bored_to', h_['stop']), 2))
            by[k_] = by.get(k_, 0) + 1
        # review 2026-12-13: say from which face, and the Z (the outline's depth on the same line is from Z0, the raw face)
        out += ['%d x %.1f %s %.2f deep below the faced face, to Z%.2f, by T20 on a helix' % (n_, k_[1], k_[0], k_[2], k_[3])
                for k_, n_ in sorted(by.items())]
        if csk:
            out.append('%d x %.1f countersinks by T3%s' % (len(csk), csk[0]['csk'], ' at the counterbores\' floors' if csk[0].get('cbore') else ''))
        if pil:
            out.append('%d x %.1f pilots %.2f deep below the faced face by T4 on a helix' % (len(pil), pil[0]['d'], pil[0]['bore_depth']))
        return '(HOLES FROM THIS SIDE, every one cut by this program: %s)' % '; '.join(out)
    if pil_top or any(o.get('cbore') for o in ops):
        A.append(holes_text('top', bt, csk_t, pil_top))
    A += BP.START + H.tool_block(20, 12000, 'T20')[1:] + EB.facing_deep(W, L, -face_t, 'Face the top %.2f, passes along Y past every edge' % face_t)
    A += b_top + ob_lines
    for P in PL:
        if TOP_IN:
            A += real_depth(RN.ring_section(P, 'top', TOP_IN, TOP_IN, 'Inside the outline, %.2f deep' % TOP_IN[-1], which='inside'),
                            'Inside the outline, %.2f deep' % TOP_IN[-1], 0.0, holes_job)
    if not thin:
        op_top, op_done = EB.openings(RN, N, 'top', zc - OVERLAP, face_t)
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
    OF.DEEPEST = reach_top
    OF.CACHE = os.path.join(HERE, 'ocl_cache', 'deepest_%.2f' % OF.DEEPEST)   # ocl_finish's cache key leaves DEEPEST out
    fin_top = OF.sections(PL, 'top')
    rows_top = []
    for P in PL:
        A += fin_top[P.name]
        ln, rc = X.slope_rows(N, OF, RN, P, 'top', reach_top)
        A += ln
        rows_top.append(rc)
    A += H.end_block()
    if csk_t or cham:
        A += H.tool_block(3, S_T3, 'T3, the 90 deg chamfer: %s' % ', '.join(
            (['countersinks'] if csk_t else []) + (['the 1.0 top chamfer'] if cham else []))) + ['G0 Z15.0']
        if csk_t:
            A += csk_lines('top', csk_t)
        A += chamfers(H, 'top', cham) + H.end_block()
    if pil_top:
        A += pilot_block('top', pl_top)
    if sp_top:
        A += H.tool_block(EB.SPOT_T, 12000, 'T%d, the 30 deg V-bit: centre marks for the pilots drilled by hand' % EB.SPOT_T) + sp_top + H.end_block()
    if TOP_OUT:
        A += H.tool_block(20, 12000, 'The outline last - T20, %.2f deep' % TOP_OUT[-1])
        for P in PL:
            A += F2.outline_sel(RN, P, 'top', TOP_OUT, [TOP_OUT[-1]], 'The outline, %.2f deep' % TOP_OUT[-1], False)
        A += H.end_block()
    A += ['G28', 'M30', '']
    m_top, m_bot = (lambda x, y: (x, y)), N.bottom_xy
    z0 = np.zeros((int(round(W / N.PX)), int(round(L / N.PX))))
    A, airA, otA = finish_program(H, EB, A, m_top, z0, face_t, job + '_TOP', -(reach_top + 0.05))
    fa = os.path.join(OUT, job + '_TOP.cnc')
    open(fa, 'w').write('\n'.join(A) + '\n')
    import oak_check as OC
    zmin_top = OC.deepest(A).get(20, 0.0)                           # T20's: the other bits' reach is in the REACH lines
    if shank_note and abs(zmin_top + top_deep) > 0.0005:            # the REACH and HOLDING notes say top_deep (2026-12-13:
        # only where they are written; checking every job stopped the fallback caps, whose T3 chamfer goes deeper than its T20)
        raise SystemExit('%s_TOP goes to Z%.3f, its header says %.2f below Z0' % (job, zmin_top, top_deep))
    rep = dict(job=job, blank=[W, L, T], faced=[face_t, face_b], parts=names, thick=thick, top_deepest=top_deep - 0.1,
               top_deepest_cut=top_deep, touch_top=list(touch_top),
               top_reach_note=shank_note, top_inside=TOP_IN, top_outline=TOP_OUT, top_floors=fl_top, open_slots_top=slots_top,
               open_bores=ob_rec, rest_islands_top=isl_top, rest_islands_skipped_top=isl_skip_top, slope_rows_top=rows_top,
               tool_loads_top=len(tools_top), rapids_into_wood_top=otA, air_dropped_top=airA)
    files = [(fa, 'top', [])]
    sA, _, _ = EC.simulate(A, m_top)                                # what the top leaves: the skin is measured from it
    z_top_cut = T + sA
    lim, _ = SK_.limits(N, z_top_cut, sil, face_b)
    # ------------------------------------------------------------------ the bottom side
    FACED = T - face_t
    bot_deep = round(float(np.nanmax(bot_env)) + 0.1, 2)            # from the raw bottom
    if bot_deep - face_b > REACH - 0.1 + 1e-6:
        raise SystemExit('%s: the bottom needs %.2f below its faced surface, past T20\'s flutes' % (job, bot_deep - face_b))
    RN.surface_z = lambda side: -face_t if side == 'top' else -face_b
    if thin:
        meet = FACED + 0.15
        BOT_OUT = [round(max(face_b + FIRST_MIN, meet / 2), 3), round(meet, 3)] if meet > face_b + FIRST_MIN + 1.0 else [round(meet, 3)]
        FREE = []
    else:
        meet = round(zc + OVERLAP, 3)
        SK = round(top_floor - SK_.SKIN, 3)                         # the skin under the top's outline (README, "The skin")
        n_out = max(2, math.ceil((SK - face_b) / 5.0 - 1e-9))     # the compression bit's hardwood slot: 5.0 a level
        BOT_OUT = [round(face_b + (SK - face_b) * (q + 1) / n_out, 3) for q in range(n_out)]
        if meet - face_b > REACH - 0.1:
            raise SystemExit('%s: the bottom outline needs %.2f below its faced surface' % (job, meet - face_b))
        FREE, d_ = [], SK                                           # 1 mm steps from the skin to the meet
        while d_ < meet - 1e-6:
            d_ = round(min(meet, d_ + FREE_STEP), 3)
            FREE.append(d_)
    bot_to = min(bot_deep, REACH + face_b - 0.2)
    BOT_IN = EB.levels(bot_to, face_b) if bot_to > face_b + 0.2 else []
    tools_bot = ['T20'] + (['T3'] if csk_b else []) + (['T4'] if pil_bot else []) + (['T2'] if sp_bot else []) + (['T9'] if nuts else [])
    cb_bot = [o for o in ops if o.get('cbore') and o['cbore']['side'] == 'bottom']
    hdr_zero = ('(Z0 ON THE TOP AS IT NOW SITS, the raw bottom face (not yet faced). XY0: X on the left edge as it now sits, Y on '
                'the front edge. This is right only if the blank is %g across X to 0.1, as the top was built for: the turn mirrors X '
                'about that width. Built for the blank %.2f thick after the top\'s facing: measure it, and say if it is off by more than 0.2)' % (W, FACED))
    side2_clamp = FACED - face_b - 0.5                              # review 2026-12-13: the page faces 1.0 lower than side 1
    touch_b = (round(W - touch_top[0], 1), touch_top[1])            # side 1's spot after the turn: between the parts, full depth
    if not free:
        hdr_zero = hdr_zero.replace('the raw bottom face (not yet faced).', 'the raw bottom face (not yet faced), touched off at '
                                    'X%.1f Y%.1f, between the parts, the full thickness under it: peel any tape off there first.'
                                    % touch_b)
        # the engraving and the outline: the raw face the page zeroed on is faced away (review 2026-12-13)
        hdr_keep = ('(Z0: KEEP THE PAGE FILE\'S ZERO, DO NOT TOUCH OFF AGAIN. It was set on the raw bottom face at X%.1f Y%.1f, '
                    'which the page has faced away: a zero on the faced face would cut this file %.2f too deep. After a restart of '
                    'the page or the engraving, run this from its FROM THE START restart, resume/INDEX.md step 8. XY0 as the page '
                    'file: X on the left edge as it now sits, Y on the front edge)' % (touch_b[0], touch_b[1], face_b))
    if free:
        tb = lay['touch_bottom']
        hdr_zero = hdr_zero.replace('the raw bottom face (not yet faced).', 'the raw bottom face, at X%.1f Y%.1f: raw wood behind the '
                                    'area this side faces, which nothing on this side ever cuts, so Z0 stays there all through the '
                                    'side, and a restart zeroes there too. Keep clamps off it.' % (tb[0], tb[1]))
    turn = ('Turned over LIKE A PAGE: the front edge stays at the front, the RIGHT edge goes to the LEFT; the first side is '
            'down on the tape')
    B = ['(WING %s x%d - BOTTOM SIDE, 1 of %d: %s; everything but the outline. %s; tools: %s (%d tool loads))'
         % (what.upper(), len(names), 3 if engr else 2, lay['faces'][1], turn, ', '.join(tools_bot), len(tools_bot)), hdr_zero,
         '(HAND WORK BEFORE: brush the chips off the tape, turn the blank like a page, peel off any tape left stuck to the face '
         'now up%s; tape and clamp it; measure its thickness)' % (
             (', at the touch-off spot X%.1f Y%.1f above all: tape left there sets Z0 high' % tuple(lay['touch_bottom']))
             if free else ': tape left on it sets Z0 high'),
         '(HOLDING: tape under the whole blank plus clamps LOW at the edges: the facing takes the cutter %.1f past the sides and '
         '%.1f past the front and back at Z-%.2f, %.2f above the bed, so clamps and anything within 6 mm of the blank must stand '
         'lower than %.1f above the bed, %.1f lower than the first side allowed: lower them after the turn. Nothing here frees '
         'a part: every cut stays %.1f clear of the top side\'s cuts round the parts, and what that holds back is cut in the '
         'outline file)' % (EB.FACE_SIDE, EB.FACE_END, face_b, FACED - face_b, side2_clamp, face_b, SK_.SKIN),
         '(ORDER: face %.2f (down to the part\'s %s); inside every part; openings; floors exact; the bores%s; inner edges; the 3D '
         'finish (walls, then the slopes in rows)%s%s%s. NEXT: %s<job>_BOTTOM_outline.cnc)' % (
             face_b, 'back' if lay['part'] == 'block' else 'underside',
             (' and the %d %.1f counterbores' % (len(cb_bot), cb_bot[0]['cbore']['d'])) if cb_bot else '',
             ('; T3 countersinks%s' % (' at the counterbores\' floors' if cb_bot else '')) if csk_b else '',
             '; T2 centre marks' if sp_bot else '', '; T9 nut pockets' if nuts else '',
             '<job>_BOTTOM_engrave.cnc (optional), then ' if engr else '')]
    B[-1] = B[-1].replace('<job>', job)
    if cb_bot:                                                      # the bores come last with T20 here (below)
        B[-1] = B[-1].replace('; the bores and the %d %.1f counterbores' % (len(cb_bot), cb_bot[0]['cbore']['d']), '').replace(
            'in rows);', 'in rows); the %d %.1f counterbores, last with T20, right before T3;' % (len(cb_bot), cb_bot[0]['cbore']['d']))
    if free:
        bf = lay['bottom_facing']
        B[3] = ('(HOLDING: tape under the whole blank, and clamps ON its free raw wood, which this side never cuts. CLAMP ZONES: '
                '%s, at least 12 from the faced area. This side is faced only round the parts: %s, the cutter %.1f past the '
                'right face and %.1f past the front at Z-%.2f, so clamps by those faces stand lower than %.1f above the bed. '
                'Keep the touch-off spot X%.1f Y%.1f clear. Nothing here frees a part: every cut stays %.1f clear of the top '
                'side\'s cuts round the parts, and what that holds back is cut in the outline file)'
                % (clamp_text(lay, 'bottom'), bf['note'].replace('the second side is faced ', '').replace(', in its own X Y', ''),
                   EB.FACE_SIDE, EB.FACE_END, face_b, FACED - face_b - 0.5, lay['touch_bottom'][0], lay['touch_bottom'][1], SK_.SKIN))
        B[4] = B[4].replace('(ORDER: face %.2f' % face_b, '(ORDER: face %.2f round the parts' % face_b)
    B += BP.START + H.tool_block(20, 12000, 'T20')[1:]
    if free:
        B += facing_part(W, L, -face_b, lay['bottom_facing']['x0'], lay['bottom_facing']['y1'],
                         'Face this side %.2f round the parts, passes along Y, from past the right and front faces' % face_b)
    else:
        B += EB.facing_deep(W, L, -face_b, 'Face this side %.2f, passes along Y past every edge' % face_b)
    for P in PL:
        if BOT_IN:
            B += real_depth(RN.ring_section(P, 'bottom', BOT_IN, BOT_IN, 'Inside the outline, %.2f deep' % BOT_IN[-1], z_start=face_b,
                                            which='inside'), 'Inside the outline, %.2f deep' % BOT_IN[-1], 0.0, holes_job)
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
    if not cb_bot:
        B += b_bot
    for o in obores:                                                # the waste column under each bore through an end
        ln, rc = X.open_bore(H, o, face_b, T, 'bottom')
        if rc['deepest_below_z0'] - face_b > REACH:
            raise SystemExit('%s: the bottom bore needs %.2f' % (o['what'], rc['deepest_below_z0']))
        B += ln
        ob_rec.append(rc)
    for P in PL:
        if BOT_IN:
            B += F2.outline_sel(RN, P, 'bottom', BOT_IN, [BOT_IN[-1]], 'The openings\' edges (early: inner contours)', True, z_start=face_b)
    rs_bot, isl_bot, isl_skip_bot = rest_islands(N, H, RN, B, 'bottom', bot_env, sil, -face_b)
    B += rs_bot
    # walls that run out to the outline (the block's boss walls lean out to the plate's edge) need the bit's centre
    # outside the outline: allowed beside the part's lower surfaces. The skin clamp below holds them 2 short of the
    # top's cuts (README, "The skin")
    from scipy.ndimage import binary_dilation
    keep_sf = {}
    for P in PL:
        keep_sf[P.name] = P.sil_filled
        low = P.sil & (np.nan_to_num(P.bot, nan=-1e9) < np.nanmax(P.bot) - 0.3)
        grow = binary_dilation(low, iterations=int(math.ceil((RN.R + 0.6) / N.PX))) & ~P.sil
        P.sil_filled = P.sil_filled | grow
    # wall contours stop 0.2 short of the top's outline: deeper, a wall is the outline itself, the outline file's work
    OF.DEEPEST = min(REACH + face_b - 0.2, (top_floor - 0.2) if top_floor is not None else 99)
    OF.CACHE = os.path.join(HERE, 'ocl_cache', 'deepest_%.2f' % OF.DEEPEST)
    fin_bot = OF.sections(PL, 'bottom')
    rows_bot = []
    for P in PL:
        B += fin_bot[P.name]
        ln, rc = X.slope_rows(N, OF, RN, P, 'bottom', REACH + face_b - 0.2)  # every slope, the tab-end chamfer too: the skin clamp
        B += ln                                                              # holds back what reaches the zone
        rows_bot.append(rc)
    for P in PL:
        P.sil_filled = keep_sf[P.name]
    if cb_bot:
        # counterbores: bored last with T20, right before T3 works down them, so every restart before this bores them
        # again with its own zero (resume_menu.cb_restart; README, "Full-depth blocks (2026-12-13)")
        B += b_bot
    B += H.end_block()
    if pil_top or any(o.get('cbore') for o in ops):
        B.insert(5, holes_text('bottom', bb, csk_b, pil_bot))
    if csk_b and any(o.get('cbore') for o in csk_b):
        B += (H.tool_block(3, 12000, 'Countersinks - T3 90 deg, at the floors of the counterbores: one orbit, the tip stepped down') +
              ['G0 Z15.0'] + csk_lines('bottom', csk_b) + H.end_block())
        d3 = [q for q in deep_rec if q['deepest_z'] < 0]
        z3 = min(q['deepest_z'] for q in d3)
        B.insert(6, '(REACH: T3 goes to Z%.2f in the %.1f counterbores, %.2f below the faced back: past its 1.54 cone the plain 3.175 '
                    'shank runs down the bore, %.2f off its wall, and the collet nut passes %.2f over Z0, %.2f over the faced back. '
                    'Touch off to 0.1: the countersinks come out as deep as the zero is low)'
                 % (z3, cb_bot[0]['cbore']['d'], -face_b - z3, X.CB_CLEAR, 20.0 + z3, 20.0 + z3 + face_b))
    elif csk_b:
        B += EB.countersinks(H, 'bottom', csk_b)
    if pil_bot:
        B += pilot_block('bottom', pl_bot)
    if sp_bot:
        B += H.tool_block(EB.SPOT_T, 12000, 'T%d, the 30 deg V-bit: centre marks' % EB.SPOT_T) + sp_bot + H.end_block()
    if nuts:
        B += H.tool_block(9, T9_S, 'T9, the 2.0 corn bit, conservative (%.1f a lap, F%d): the nut pockets only, round the bored '
                          'bolt holes' % (HEX_STEP, T9_F)) + ['G0 Z15.0']
        for o in nuts:
            B += hex_pocket(H, 'bottom', o)
        B += H.end_block()
    B += ['G28', 'M30', '']
    B, held, skin_rec = SK_.clamp(flat_comments(B), lim, N, m_bot)    # the 2 mm skin (README, "The skin")
    zb = -(REACH + face_b + 0.05)
    B, airB, otB = finish_program(H, EB, B, m_bot, z0, face_b, job + '_BOTTOM', zb)
    fb = os.path.join(OUT, job + '_BOTTOM_page.cnc')
    open(fb, 'w').write('\n'.join(B) + '\n')
    files.append((fb, 'bottom', []))
    sB, _, _ = EC.simulate(B, m_bot)                                  # what is left when the next file starts
    # ---- the engraving, its own file, optional; before the outline (skill, 2026-12-04: engrave before any outline cut)
    eng_rec, fe = [], None
    s_after = sB
    if engr:
        Eg, eng_rec = X.engrave(H, 'bottom', engr, -face_b)
        E = ['(WING %s x%d - BOTTOM SIDE, 2 of 3: THE ENGRAVING, OPTIONAL - skip this file and nothing else changes. Run it after '
             '%s_BOTTOM_page.cnc and before %s_BOTTOM_outline.cnc, with nothing moved; tools: T2 (1 tool load))' % (what.upper(), len(names), job, job),
             hdr_keep if not free else hdr_zero.replace('(Z0', '(Z0 AS FOR THE PAGE FILE:'),
             '(WHAT: %s; borderless, T2 30 deg V-bit, flat fills. PICTURES: hardware/cad/wings/docs/engraving-caps.png and %s. '
             'The left part carries the mirror image of the right\'s)' % (
                 engr[0]['design'], engr[0]['picture'].split(' and ')[-1]),
             '(HOLDING: as the page file: tape and the clamps as they are%s. Every cut is inside the parts\' faced %s; nothing is freed)'
             % ((', lower than %.1f above the bed within 6 mm' % side2_clamp) if not free else '',
                'backs' if lay['part'] == 'block' else 'undersides'),
             '(HAND WORK: none; blow the chips out of the shapes after, before the outline file)']
        E += BP.START + H.tool_block(2, X.S_ENG, 'T2, the 30 deg V-bit: the engraving') + ['G0 Z15.0'] + Eg + H.end_block() + ['G28', 'M30', '']
        E, airE, otE = finish_program(H, EB, E, m_bot, sB, face_b, job + '_BOTTOM_engrave', zb)
        fe = os.path.join(OUT, job + '_BOTTOM_engrave.cnc')
        open(fe, 'w').write('\n'.join(E) + '\n')
        files.append((fe, 'bottom', [fb]))
        rep.update(rapids_into_wood_engrave=otE, air_dropped_engrave=airE)
        s_after, _, _ = EC.simulate(E, m_bot, surf=sB.copy())
    # ---- a thin floor over a pocket the top cut (review 2026-12-12): the pocket is open on the face now down on the tape,
    # so the page's facing, and the engraving where it sits there, cut a floor with nothing under it. Said in both headers
    from scipy.ndimage import label as lab_
    watch = []
    fl_z = float(np.nanmin(top_env))
    t_faced = fl_z - z_lo
    floor = sil & (top_env <= fl_z + 0.05) & (np.nan_to_num(bot_env, nan=1e9) <= z_lo + 0.05)
    if t_faced < 2.0 and floor.any():
        lb, nl = lab_(floor)
        eng_d = (sB - s_after) if engr else np.zeros_like(sB)
        for c_ in range(1, nl + 1):
            m_ = lb == c_
            if m_.sum() * N.PX ** 2 < 4.0:
                continue
            ii, jj = np.nonzero(m_)
            xa, xb = sorted(N.bottom_xy(v * N.PX, 0)[0] for v in (ii.min(), ii.max() + 1))
            ya, yb = jj.min() * N.PX, (jj.max() + 1) * N.PX
            ed = float(eng_d[m_].max())
            watch.append(dict(x=[round(xa, 1), round(xb, 1)], y=[round(ya, 1), round(yb, 1)], w=round(xb - xa, 1), l=round(yb - ya, 1),
                              raw=round(t_faced + face_b, 2), faced=round(t_faced, 2), engraved=round(ed, 2) if ed > 0.02 else 0.0,
                              left_under_engraving=round(t_faced - ed, 2) if ed > 0.02 else None))
    if watch:
        where = ' and '.join('X%.1f..%.1f Y%.1f..%.1f' % (w_['x'][0], w_['x'][1], w_['y'][0], w_['y'][1]) for w_ in watch)
        eng_w = [w_ for w_ in watch if w_['engraved']]
        B.insert(4, '(WATCH: the floor over each part\'s %.1f deep pocket, %s, about %.0f x %.0f, is %.2f thick with the pocket '
                    'open under it, down on the tape: nothing holds it from below. The facing takes it to %.2f at F1200%s. Watch it '
                    'while the facing passes over it, and stop if it flexes or chatters)'
                    % (top_deep - 0.1 - face_t, where, watch[0]['w'], watch[0]['l'], watch[0]['raw'], watch[0]['faced'],
                       (', and the engraving file cuts %.2f into it where its star sits, leaving %.2f under the grooves'
                        % (eng_w[0]['engraved'], eng_w[0]['left_under_engraving'])) if eng_w else ''))
        open(fb, 'w').write('\n'.join(B) + '\n')
        if eng_w and fe:
            E.insert(4, '(WATCH: the star sits on the thin floor over each part\'s pocket, %s: %.2f thick, the pocket open under it '
                        'on the tape, %.2f left under the grooves. Watch it, and stop if it flexes)'
                        % (' and '.join('X%.1f..%.1f Y%.1f..%.1f' % (w_['x'][0], w_['x'][1], w_['y'][0], w_['y'][1]) for w_ in eng_w),
                           eng_w[0]['faced'], eng_w[0]['left_under_engraving']))
            open(fe, 'w').write('\n'.join(E) + '\n')
    rep['thin_floor_watch'] = watch
    # ---- the outline, always last
    # what the block's programs leave for the hands, said where Kai looks after the job (review 2026-12-13)
    after_note = ''
    for o in ops:
        if o['kind'] == 'pilot' and o.get('opens_into_hollow'):
            after_note = ('; the M2 pilot beside the lead slot stops %.1f short of it, the oak left between: it is meant to stay'
                          % o['left_over_hollow'])
            break
    if lay['part'] == 'block' and holes_job:
        after_note += ('; the arm pocket\'s inside corners are left round, R1.6 [T20], up to 14 deep, and its deep step keeps a lip '
                       'about 0.1 wide and 0.4 high along its walls at the floor: round the printed arm\'s corners about 1.6 and '
                       'break its edges 0.4, or pare the corners and the lip with a chisel, then try the arm in')
    O = ['(WING %s x%d - BOTTOM SIDE, %d of %d: THE OUTLINE AND THE FREE CUT, LAST. After %s_BOTTOM_page.cnc%s, with nothing '
         'moved; tools: T20 (1 tool load))' % (what.upper(), len(names), 3 if engr else 2, 3 if engr else 2, job,
                                               (' and %s_BOTTOM_engrave.cnc if you run it' % job) if engr else ''),
         hdr_keep if not free else hdr_zero.replace('(Z0', '(Z0 AS FOR THE PAGE FILE:'),
         ('(HOLDING: tape under the whole blank, the clamps as they are on the free raw wood [%s]. No tabs: the outline frees '
          'the parts onto the tape, %s)' % (clamp_text(lay, 'bottom'), 'in 1 mm steps at the end' if FREE else 'right through')) if free else
         ('(HOLDING: tape under the whole blank, clamps LOW at the edges, lower than %.1f above the bed within 6 mm. No tabs: the '
          'outline frees the parts onto the tape, %s)' % (side2_clamp, 'in 1 mm steps at the end' if FREE else 'right through')),
         '(The outline from this side runs from Z-%.2f to Z-%.2f, %.1f past where the top\'s cut stopped; the last %s in 1 mm steps)'
         % (face_b, meet, 2 * OVERLAP if not thin else 0.15, ('%.1f' % (meet - BOT_OUT[-1])) if FREE else 'none'),
         '(HAND WORK AFTER: lift the parts off the tape; sand the seam line round each outline and break the edges lightly%s%s)'
         % ('; the 8.5 hole breaks out of the end leaving two thin horns of oak: handle them gently' if obores else '',
            after_note)]
    O += BP.START + H.tool_block(20, 12000, 'The outline last - T20%s' % (', right through onto the tape' if thin else ''))
    rp, rp_lv = SK_.replay(held)
    rp_note = ['', '(The cuts the page file held back to keep the skin: the same moves again, %.1f mm a level through the skin, '
               'deeper below, each to the depth it was planned for. They open the outline only where the part is thinner at its '
               'edge than the skin - the rest still holds until the free cut)' % SK_.SKIN_STEP, 'S%d M3' % RN.S_ROUGH] if rp else []
    if FREE:
        for P in PL:
            O += F2.outline_sel(RN, P, 'bottom', BOT_OUT, [BOT_OUT[-1]], 'The outline, part by part, down to the skin', False, z_start=face_b)
        O += rp_note + rp
        O += RN.through_section(PL, 'bottom', FREE, FREE, BOT_OUT[-1],
                                'Free the parts - the very last cut, 1 mm steps through the skin until the two sides meet; the tape holds them')
    else:
        O += rp_note + rp
        O += RN.through_section(PL, 'bottom', BOT_OUT, BOT_OUT, face_b,
                                'The outline and the free cut, the very last, all parts level by level, right through onto the tape')
    O += H.end_block() + ['G28', 'M30', '']
    O, airO, otO = finish_program(H, EB, O, m_bot, s_after, face_b, job + '_BOTTOM_outline', zb)
    # the same file must also be safe when the engraving is skipped
    if engr:
        _, ot_skip, _ = H.analyse(O, m_bot, surf=sB.copy())
        rep['rapids_into_wood_outline_if_engraving_skipped'] = len(ot_skip)
    fo = os.path.join(OUT, job + '_BOTTOM_outline.cnc')
    open(fo, 'w').write('\n'.join(O) + '\n')
    files.append((fo, 'bottom', [fb] + ([fe] if fe else [])))
    rep.update(faced_bottom=face_b, bottom_deepest_from_raw=bot_deep - 0.1, open_slots_bottom=slots_bot, rest_islands_bottom=isl_bot,
               rest_islands_skipped_bottom=isl_skip_bot, bottom_inside=BOT_IN, bottom_outline=BOT_OUT, free=FREE,
               meet_model_z=meet, bottom_floors=fl_bot, slope_rows_bottom=rows_bot, skin=dict(skin_mm=SK_.SKIN, **skin_rec),
               skin_replay_levels=rp_lv, tool_loads_bottom=len(tools_bot),
               rapids_into_wood_bottom=otB, rapids_into_wood_outline=otO, air_dropped_bottom=airB, engraving=eng_rec)
    # every program through feed_by_load (skill, 2026-12-06): F words only, wood per spindle turn under 0.8
    for f, side, before in files:
        r = subprocess.run([sys.executable, '-I', os.path.join(B1, 'feed_by_load.py'), f, '--side', side, '--out', f] +
                           (['--before', ','.join(before)] if before else []),
                           capture_output=True, text=True, env=dict(os.environ))
        rep['feed_by_load_' + os.path.basename(f)] = (r.stdout.strip().splitlines() or [r.stderr.strip()[-300:]])[-1]
        if r.returncode:
            raise SystemExit('feed_by_load failed on %s: %s' % (f, r.stderr[-500:]))
    for f, side, before in files:
        rep['z_feed_capped_' + os.path.basename(f)] = zfeed(f)
    rep['rapids_made_feeds_for_the_zero_off_audit'] = deslam(files, N, EC)
    n_f6 = 0
    for f, side, before in files:                                   # F on the first feed move after each M6 (review 2026-12-13)
        ln, k_ = f_after_m6(open(f).read().splitlines())
        if k_:
            open(f, 'w').write('\n'.join(ln) + '\n')
        n_f6 += k_
    rep['f_added_after_m6'] = n_f6
    for f, side, before in files:                                   # the time estimate on each file's second line
        r = subprocess.run([sys.executable, '-I', os.path.join(B1, 'nc_time.py'), f], capture_output=True, text=True)
        t = r.stdout.strip().splitlines()[0].split(':')[-1].strip() if r.stdout else '?'
        ln = open(f).read().splitlines()
        n_tl = sum(1 for q in ln if 'M6' in q)
        ln.insert(1, '(TIME: about %s by nc_time.py, plus about 1 min for each of the %d tool loads; the Carvera\'s own figure '
                     'runs longer, take that as the real one)' % (t, n_tl))
        open(f, 'w').write('\n'.join(ln) + '\n')
        rep['time_' + os.path.basename(f)] = t
        no_semicolons(f)
    # after a rebuild: patch_originals.py, then oak_check.py and resume_menu.py (README, "The originals' tight moves")
    if free:
        rep.update(bottom_facing=lay['bottom_facing'], touch_bottom=lay['touch_bottom'], clamp_zones=lay['clamp_zones'])
    rep['drill_by_hand'] = [dict(what=o['what'], d=o['d'], depth=o['depth'], side=o['side']) for o in ops if o['kind'] == 'spot']
    if pil_rec or deep_rec:                                         # 2026-12-13: holes cut by the program
        rep['pilot_bores'] = pil_rec
        rep['counterbore_countersinks'] = deep_rec
        rep['t20_bores'] = dict(top=[{k: v for k, v in q.items()} for q in bt], bottom=[{k: v for k, v in q.items()} for q in bb])
    rep['files'] = [os.path.relpath(f, HERE) for f, _, _ in files]
    json.dump(rep, open(os.path.join(OUT, job + '.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in rep.items() if not k.startswith('feed_by')}, indent=1, default=str)[:6000])


if __name__ == '__main__':
    build(sys.argv[1])
