"""
Every check on the oak pendant back's programs (nc/build.json says which). README.md beside this file, "Checks", says
what each one means and what it found.

    ~/.local/share/crown-cad/bin/python -I pb_check.py [--quick]      (pb_nc.py runs it after every build)

Writes nc/check.json and nc/sim.npz (for pb_sheet.py), runs fixture_check.py on both programs, exits 1 on any problem.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys

import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
NC = os.path.join(HERE, 'nc')
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
STEP = os.path.join(GIZMO, 'hardware', 'cad', 'pendant', 'step', 'pendant_back_oak.step')
SKILL = os.path.expanduser('~/.claude/skills/opencamlib-cam/carvera-z1')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', 'block1')))
import pb_sim as S  # noqa: E402

CLEAR_MIN = 0.3             # no rapid closer than this over the wood, other than a straight lift
NUT_MIN = 1.0               # the collet nut over any wood
CAP = 0.4                   # mm3 of oak a spindle turn, pb_nc.CAP (README, "After the review")
TOL = 0.06                  # a surface within this of the design is right (the grid is 0.05)
BAND = 0.15                 # cells this close to a wall in plan are the grid, not the part
SPECK = 0.05                # mm2: smaller than this is the grid


def text_rules(lines, name):
    bad = []
    after_m6 = False
    for i, raw in enumerate(lines, 1):
        s = raw.strip()
        if '(' in s or ')' in s:
            m = re.match(r'^([^()]*)\(([^()]*)\)$', s)
            if not m:
                bad.append('%s:%d comment not one plain (...) at the line end' % (name, i))
        if ';' in s:
            bad.append('%s:%d semicolon' % (name, i))
        code = re.sub(r'\(.*?\)', '', s).upper()
        if re.match(r'T\d+\s*M6', code):
            after_m6 = True
            continue
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZFS])([-+]?\d*\.?\d+)', code))
        if 'F' in w and w['F'] > 1200:
            bad.append('%s:%d F over 1200' % (name, i))
        if 'S' in w and 'M851' not in code and w['S'] > 13000:
            bad.append('%s:%d S over 13000' % (name, i))
        if after_m6 and any(k in w for k in 'XYZ'):
            if not ('X' in w and 'Y' in w):
                bad.append('%s:%d first move after M6 is not an XY move' % (name, i))
            after_m6 = False
    return bad


def z_feeds(recs, name):
    bad = []
    for r in recs:
        if r['g'] == 0 or r['x0'] is None or r['z0'] is None or r['z1'] is None:
            continue
        dz = abs(r['z1'] - r['z0'])
        if r['g'] == 1:
            dxy = math.hypot(r['x1'] - r['x0'], r['y1'] - r['y0'])
            d = math.hypot(dxy, dz)
            if d > 0 and r['f'] * dz / d > 600 + 1e-6:
                bad.append('%s:%d Z at %.0f mm/min' % (name, r['line'] + 1, r['f'] * dz / d))
    return bad


def descents(recs, name):
    """After every tool change the first move down is a feed."""
    bad = []
    seen = set()
    tool = None
    for r in recs:
        if r['tool'] != tool:
            tool = r['tool']
            first = True
        if r['x0'] is None:
            continue
        if first and r['z1'] < r['z0'] - 1e-6:
            if r['g'] == 0:
                bad.append('%s:%d first descent after T%d is a rapid' % (name, r['line'] + 1, tool))
            first = False
    return bad


def rapid_issues(recs, name, limit=CLEAR_MIN):
    out = []
    worst = np.inf
    for r in recs:
        if r['g'] != 0 or r['x0'] is None or not np.isfinite(r['clear']):
            continue
        lift = abs(r['x1'] - r['x0']) < 1e-9 and abs(r['y1'] - r['y0']) < 1e-9 and r['z1'] > r['z0']
        if lift:
            continue
        worst = min(worst, r['clear'])
        if r['clear'] < limit:
            out.append('%s:%d rapid %.2f over the wood' % (name, r['line'] + 1, r['clear']))
    return out, worst


def raster_part(blk, rec):
    """The plate as designed, in the block frame: for every cell its top and bottom z_b (NaN outside it)."""
    from build123d import import_step
    s = import_step(STEP)
    verts, tris = s.tessellate(0.005, 0.05)
    P = np.array([[v.X, v.Y, v.Z] for v in verts])
    T1, zo = rec['faced'], rec['numbers']['z_out']
    X = rec['xc1'] - P[:, 0]
    Y = rec['y0'] + P[:, 1]
    Zb = T1 - (P[:, 2] - zo)
    top = np.full((blk.nx, blk.ny), -np.inf)
    bot = np.full((blk.nx, blk.ny), np.inf)
    px = blk.px
    for a, b, c in np.array(tris):
        xa, xb, xc = X[a], X[b], X[c]
        ya, yb, yc = Y[a], Y[b], Y[c]
        i0 = max(int(math.ceil(min(xa, xb, xc) / px - 0.5)), 0)
        i1 = min(int(math.floor(max(xa, xb, xc) / px - 0.5)), blk.nx - 1)
        j0 = max(int(math.ceil(min(ya, yb, yc) / px - 0.5)), 0)
        j1 = min(int(math.floor(max(ya, yb, yc) / px - 0.5)), blk.ny - 1)
        if i1 < i0 or j1 < j0:
            continue
        dd = (yb - yc) * (xa - xc) + (xc - xb) * (ya - yc)
        if abs(dd) < 1e-12:
            continue
        GX, GY = np.meshgrid(blk.xs[i0:i1 + 1], blk.ys[j0:j1 + 1], indexing='ij')
        w0 = ((yb - yc) * (GX - xc) + (xc - xb) * (GY - yc)) / dd
        w1 = ((yc - ya) * (GX - xc) + (xa - xc) * (GY - yc)) / dd
        m = (w0 >= -1e-9) & (w1 >= -1e-9) & (w0 + w1 <= 1 + 1e-9)
        z = w0 * Zb[a] + w1 * Zb[b] + (1 - w0 - w1) * Zb[c]
        t = top[i0:i1 + 1, j0:j1 + 1]
        u = bot[i0:i1 + 1, j0:j1 + 1]
        t[m] = np.maximum(t[m], z[m])
        u[m] = np.minimum(u[m], z[m])
    inpart = np.isfinite(top) & (top > bot + 1e-6)
    return np.where(inpart, top, np.nan), np.where(inpart, bot, np.nan)


def nut_check(blk, side, lines, section_starts):
    """The collet nut's least clearance over the wood, section by section against the wood at the section's start."""
    worst = (np.inf, None)
    recs = S.parse(lines)
    starts = sorted(section_starts)
    k = 0
    c = S.Cutter(blk, side)
    surf = None
    cg = 0.25
    f = int(round(cg / blk.px))
    disc_r = int(math.ceil(S.NUT_R / cg))
    yy, xx = np.mgrid[-disc_r:disc_r + 1, -disc_r:disc_r + 1]
    fp = (xx * xx + yy * yy) * cg * cg <= (S.NUT_R + cg * 0.71) ** 2
    for r in recs:
        while k < len(starts) and r['line'] >= starts[k]:
            s = blk.surface(side)
            s = np.where(np.isnan(s), -1e3, s)
            nx, ny = s.shape[0] // f, s.shape[1] // f
            co = s[:nx * f, :ny * f].reshape(nx, f, ny, f).max(axis=(1, 3))
            surf = ndi.grey_dilation(co, footprint=fp, mode='constant', cval=-1e3)
            k += 1
        if surf is not None and r['x0'] is not None and r['z1'] is not None and r['z1'] < 900:
            for p in S.pieces(r):
                n = max(1, int(math.ceil(math.dist(p[:2], p[3:5]) / 1.0)))
                for t in np.linspace(0, 1, n + 1):
                    x, y, z = p[0] + (p[3] - p[0]) * t, p[1] + (p[4] - p[1]) * t, p[2] + (p[5] - p[2]) * t
                    xb, yb = c.to_block(x, y)
                    i, j = int(xb / cg), int(yb / cg)
                    if 0 <= i < surf.shape[0] and 0 <= j < surf.shape[1]:
                        cl = z + S.STICK - surf[i, j]
                        if cl < worst[0]:
                            worst = (cl, r['line'] + 1)
        for p in S.pieces(r):
            if r['tool'] is not None:
                c.cut(p, r['tool'])
    return worst


def section_lines(lines):
    """Line numbers (0-based) where each section's title comment is."""
    out = []
    for i, s in enumerate(lines):
        if s.startswith('(') and i > 0 and lines[i - 1] == '':
            out.append(i)
    return out


def sim_side(blk, side, lines, shift=(0.0, 0.0, 0.0)):
    return S.run(blk, side, lines, shift=shift, measure=True, rub=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--quick', action='store_true', help='skip the zero-off audit')
    opt = ap.parse_args()
    rec = json.load(open(os.path.join(NC, 'build.json')))
    W, L, T = rec['stock']
    T1 = rec['faced']
    files = {s: os.path.join(NC, rec['files'][s]) for s in ('1', '2')}
    lines = {s: open(files[s]).read().splitlines() for s in files}
    problems = []
    out = dict(stock=rec['stock'], faced=T1)

    # --- text rules
    for s in files:
        problems += text_rules(lines[s], os.path.basename(files[s]))

    # --- nominal simulation, side 1 then side 2
    blk = S.Block(W, L, T, px=0.05)
    r1 = sim_side(blk, 1, lines['1'])
    after1 = blk.copy()
    r2 = sim_side(blk, 2, lines['2'])
    for s, rr in (('1', r1), ('2', r2)):
        name = os.path.basename(files[s])
        problems += z_feeds(rr, name) + descents(rr, name)
        iss, worst = rapid_issues(rr, name)
        problems += iss
        bites = [(S.bite(r), r['line'] + 1) for r in rr]
        bmax = max(bites)
        rubs = [(r['rub'], r['line'] + 1, r['tool']) for r in rr if np.isfinite(r['rub'])]
        rmax = max(rubs) if rubs else (-np.inf, 0, None)
        if bmax[0] > CAP + 0.02:
            problems.append('%s: bite %.2f mm3 a turn at line %d' % (name, bmax[0], bmax[1]))
        if rmax[0] > 0.0:
            problems.append('%s: T%s shank %.2f into the wood at line %d' % (name, rmax[2], rmax[0], rmax[1]))
        deep = {}
        for r in rr:
            if r['tool'] and r['z1'] is not None and r['z1'] < 900:
                deep[r['tool']] = min(deep.get(r['tool'], 0.0), r['z1'])
        out['side' + s] = dict(rapid_least_clearance=round(float(worst), 3), worst_bite=round(bmax[0], 3),
                               worst_bite_line=bmax[1], worst_shank=round(float(rmax[0]), 3) if np.isfinite(rmax[0]) else None,
                               deepest={('T%d' % k): round(v, 3) for k, v in deep.items()})

    # --- the collet nut, against the wood at the start of each section
    b2 = S.Block(W, L, T, px=0.05)
    n1 = nut_check(b2, 1, lines['1'], section_lines(lines['1']))
    n2 = nut_check(b2, 2, lines['2'], section_lines(lines['2']))
    for s, n in (('1', n1), ('2', n2)):
        out['side' + s]['collet_nut_least'] = round(float(n[0]), 2)
        out['side' + s]['collet_nut_line'] = n[1]
        if n[0] < NUT_MIN:
            problems.append('side %s: collet nut %.2f over the wood at line %s' % (s, n[0], n[1]))

    # --- the plate against the design
    ptop, pbot = raster_part(blk, rec)
    full = blk.top > blk.bot + 1e-6
    inpart = np.isfinite(ptop)
    sim_top = np.where(full, blk.top, np.nan)
    sim_bot = np.where(full, blk.bot, np.nan)
    band = ndi.binary_dilation(inpart, iterations=int(round(BAND / blk.px))) & \
        ~ndi.binary_erosion(inpart, iterations=int(round(BAND / blk.px)))
    # steep surfaces (the chamfer, hole walls): compare only off the band round each step in the design
    gx = np.abs(np.gradient(np.nan_to_num(ptop, nan=0.0), blk.px))
    steep = ndi.binary_dilation((gx[0] > 3) | (gx[1] > 3), iterations=3)
    gb = np.abs(np.gradient(np.nan_to_num(pbot, nan=0.0), blk.px))
    steep |= ndi.binary_dilation((gb[0] > 3) | (gb[1] > 3), iterations=3)
    core = inpart & ~band & ~steep
    over_top = np.where(core & full, ptop - sim_top, 0.0)          # positive: cut too deep from side 1
    over_bot = np.where(core & full, sim_bot - pbot, 0.0)          # positive: cut too deep from side 2
    left_top = np.where(core & full, sim_top - ptop, 0.0)
    left_bot = np.where(core & full, pbot - sim_bot, 0.0)
    gone = core & ~full
    a = blk.px * blk.px
    stats = dict(
        overcut_max=round(float(max(over_top.max(), over_bot.max())), 3),
        overcut_area_mm2=round(float(((over_top > TOL) | (over_bot > TOL)).sum() * a), 3),
        left_max=round(float(max(left_top.max(), left_bot.max())), 3),
        left_area_mm2=round(float(((left_top > TOL) | (left_bot > TOL)).sum() * a), 3),
        cut_through_inside_mm2=round(float(gone.sum() * a), 3),
        compared_mm2=round(float(core.sum() * a), 1))
    # the walls (standoffs, holes, the chamfer's foot): every cell that is off the design is within this of a step in
    # the design, in plan. The grid is 0.05, so 0.05 to 0.1 is a wall in the right place
    off = inpart & full & ((np.abs(sim_top - ptop) > TOL) | (np.abs(sim_bot - pbot) > TOL))
    edge = ndi.binary_dilation((gx[0] > 3) | (gx[1] > 3) | (gb[0] > 3) | (gb[1] > 3))
    dist = ndi.distance_transform_edt(~edge) * blk.px
    stats['off_cells_mm2'] = round(float(off.sum() * a), 3)
    stats['off_cells_farthest_from_a_wall'] = round(float(dist[off].max()) if off.any() else 0.0, 3)
    stats['off_cells_deepest'] = round(float(np.nanmax(np.where(off, np.maximum(ptop - sim_top, sim_bot - pbot), 0))), 3)
    out['plate'] = stats
    if stats['overcut_area_mm2'] > SPECK or stats['overcut_max'] > 0.1:
        problems.append('overcut %.3f over %.3f mm2' % (stats['overcut_max'], stats['overcut_area_mm2']))
    if stats['left_area_mm2'] > SPECK:
        problems.append('wood left %.3f over %.3f mm2' % (stats['left_max'], stats['left_area_mm2']))
    if stats['off_cells_farthest_from_a_wall'] > 0.15:
        problems.append('a surface off the design %.2f from any wall' % stats['off_cells_farthest_from_a_wall'])
    if stats['cut_through_inside_mm2'] > SPECK:
        problems.append('cut through inside the plate over %.3f mm2' % stats['cut_through_inside_mm2'])

    # --- freed: the plate is one piece, nothing joins it to the frame
    lab, n = ndi.label(full)
    ids = set(np.unique(lab[inpart & full])) - {0}
    frame = set(np.unique(lab[~ndi.binary_dilation(inpart, iterations=int(round(4.0 / blk.px)))])) - {0}
    out['freed'] = dict(pieces_in_plate=len(ids), joined_to_frame=bool(ids & frame), loose_bits=int(n - len(ids | frame)))
    if len(ids) != 1 or ids & frame:
        problems.append('the plate is not one free piece: %s' % out['freed'])

    # --- holes, measured
    N = rec['numbers']
    holes = []
    for hx, hy in N['holes']:
        X, Y = rec['xc1'] - hx, rec['y0'] + hy
        d = np.hypot(blk.xs[:, None] - X, blk.ys[None, :] - Y)
        core_c = d <= N['clear_d'] / 2 - 0.15
        through = float((~full[core_c]).mean())
        ring = (d >= N['clear_d'] / 2 + 0.15) & (d <= N['head_d'] / 2 - 0.15)
        floor = T1 - (N['z_head'] - N['z_out'])
        cb = sim_top[ring]
        holes.append(dict(at=[round(X, 2), round(Y, 2)], through=round(through, 3),
                          cb_floor_vs_design=[round(float(np.nanmin(cb) - floor), 3), round(float(np.nanmax(cb) - floor), 3)]))
        if through < 0.999:
            problems.append('clearance hole at %.1f,%.1f not through' % (X, Y))
        if abs(np.nanmax(cb) - floor) > TOL:
            problems.append('counterbore floor at %.1f,%.1f off by %.3f' % (X, Y, np.nanmax(cb) - floor))
    out['holes'] = holes

    # --- standoff tops and the parting face, as cut, against the design
    zs = T1 - (N['z_standoff'] - N['z_out'])
    zp = T1 - (N['z_part'] - N['z_out'])
    st = core & (np.abs(pbot - zs) < 1e-3)
    pf = core & (np.abs(pbot - zp) < 1e-3)
    out['faces'] = dict(standoff_tops=[round(float(np.nanmin(sim_bot[st]) - zs), 3), round(float(np.nanmax(sim_bot[st]) - zs), 3)],
                        parting_face=[round(float(np.nanmin(sim_bot[pf]) - zp), 3), round(float(np.nanmax(sim_bot[pf]) - zp), 3)],
                        outer_face=[round(float(np.nanmin(sim_top[core & (np.abs(ptop - T1) < 1e-3)]) - T1), 3),
                                    round(float(np.nanmax(sim_top[core & (np.abs(ptop - T1) < 1e-3)]) - T1), 3)])

    # --- restarts: each one, cut from the wood its original leaves at that section, ends where the original ends
    rs = []
    for r in rec.get('restarts', []):
        s = str(r['side'])
        rl = open(os.path.join(NC, r['file'])).read().splitlines()
        problems += text_rules(rl, r['file'])
        secs = section_lines(lines[s])
        k = r['section'] - 1
        start = secs[k]
        # the original up to the section: everything before its title, tool blocks and all
        b = S.Block(W, L, T, px=0.1)
        if s == '2':
            S.run(b, 1, lines['1'], measure=False, rub=False)
        S.run(b, int(s), lines[s][:start], measure=False, rub=False)
        b_orig = S.Block(W, L, T, px=0.1)
        if s == '2':
            S.run(b_orig, 1, lines['1'], measure=False, rub=False)
        S.run(b_orig, int(s), lines[s], measure=False, rub=False)
        rr = S.run(b, int(s), rl, shift=(0.0, 0.0, -r['zero_shift']), measure=False, rub=True)
        iss, worst = rapid_issues(rr, r['file'])
        problems += iss + descents(rr, r['file'])
        diff = float(max(np.abs(b.top - b_orig.top).max(), np.abs(b.bot - b_orig.bot).max()))
        rs.append(dict(file=r['file'], same_result=diff < 1e-6, max_diff=round(diff, 6),
                       rapid_least_clearance=round(float(worst), 3)))
        if diff > 1e-6:
            problems.append('%s does not end where the original does (%.4f)' % (r['file'], diff))
    out['restarts'] = rs

    # --- the zero set wrong: 0.5 off in X or Y, 0.5 low, 0.5 high; no rapid may meet wood
    audit = []
    if not opt.quick:
        for side in ('1', '2'):
            for sh in ((0.5, 0, 0), (-0.5, 0, 0), (0, 0.5, 0), (0, -0.5, 0), (0, 0, -0.5), (0, 0, 0.5)):
                b = S.Block(W, L, T, px=0.1)
                if side == '2':
                    S.run(b, 1, lines['1'], measure=False, rub=False)
                rr = S.run(b, int(side), lines[side], shift=sh, measure=False, rub=False)
                iss, worst = rapid_issues(rr, 'side %s %s' % (side, sh), limit=0.0)
                audit.append(dict(side=side, shift=list(sh), rapid_least_clearance=round(float(worst), 3),
                                  into_wood=len(iss)))
                problems += iss
        out['zero_off'] = audit
        # the zero 0.5 high (review finding 3, as the pad caps on this blank): do the screw holes still open and the
        # plate still come free? Side 2 high; side 2 high with the blank 0.1 thick; both sides high, blank 0.1 thick
        high = []
        for name, dT, sh1, sh2 in (('side 2 zero 0.5 high', 0.0, 0.0, 0.5),
                                   ('side 2 zero 0.5 high, blank 0.1 thick', 0.1, 0.0, 0.5),
                                   ('both zeros 0.5 high, blank 0.1 thick', 0.1, 0.5, 0.5)):
            b = S.Block(W, L, T + dT, px=0.05)
            S.run(b, 1, lines['1'], shift=(0, 0, sh1), measure=False, rub=False)
            S.run(b, 2, lines['2'], shift=(0, 0, sh2), measure=False, rub=False)
            fl = b.top > b.bot + 1e-6
            films = []
            for hx, hy in N['holes']:
                X, Y = rec['xc1'] - hx, rec['y0'] + hy
                d = np.hypot(b.xs[:, None] - X, b.ys[None, :] - Y)
                c = d <= N['clear_d'] / 2 - 0.15
                films.append(round(float(np.clip(b.top[c] - b.bot[c], 0, None).max()), 3))
            lab2, _n2 = ndi.label(fl)
            ids2 = set(np.unique(lab2[inpart & fl])) - {0}
            frame2 = set(np.unique(lab2[~ndi.binary_dilation(inpart, iterations=int(round(4.0 / b.px)))])) - {0}
            freed2 = len(ids2) == 1 and not (ids2 & frame2)
            high.append(dict(case=name, film_over_holes=films, plate_freed=freed2))
            if max(films) > 0.0 or not freed2:
                problems.append('%s: holes capped by %s, plate freed %s' % (name, films, freed2))
        out['zero_high'] = high

    # --- time, by section
    import nc_time
    out['time'] = {}
    for s in files:
        per = {}
        for sec, kind, d, t, zl in nc_time.classify(lines[s]):
            per.setdefault(sec, 0.0)
            per[sec] += t
        out['time'][s] = {k[:70]: round(v, 2) for k, v in per.items()}

    # --- the bed: fixture_check.py, the blank's front-left corner at bed 22,22 against two 7 mm spacer bars along
    # the L-bracket arms (review finding 6), tape 0.3. Three runs a side: as placed with the bracket at the check's
    # assumed 12, with the bracket at 22, and with the zero 0.5 low (bed, bars and clamps 0.5 higher in work Z; the
    # outline then goes 0.8 past the plate face, so that run counts the 1 mm sacrificial board the headers ask for)
    fx = {}
    bed = rec['bed']
    cx, cy = bed['corner']
    arm = 100.0                                   # each bracket arm runs from bed 0 to 100 (z1_bed_map.json)
    for s in files:
        th = T if s == '1' else T1
        bar_top = bed['bar_h'] - th               # in this side's work Z, the tape left out (the safe way)
        bars = [(-bed['spacer'], -bed['spacer'], min(W, arm - cx), 0.0),
                (-bed['spacer'], 0.0, 0.0, min(L, arm - cy))]
        runs = []
        for tag, bracket, dz, board in (('as placed', None, 0.0, 0.3), ('bracket 22', bed['bracket_max'], 0.0, 0.3),
                                        ('zero 0.5 low', None, -0.5, 1.3)):
            args = [sys.executable, '-I', os.path.join(SKILL, 'tools', 'fixture_check.py'), files[s],
                    '--stock-corner', '%g,%g' % (cx, cy), '--stock-thickness', '%g' % (th + dz), '--board', '%g' % board,
                    '--stock-size', '%g,%g' % (W, L), '--json']
            if bracket is not None:
                args += ['--bracket-height', '%g' % bracket]
            for x0, y0, x1, y1 in bars:
                args += ['--clamp=%g,%g,%g,%g,%g' % (x0, y0, x1, y1, bar_top - dz)]
            if s == '2':
                args += ['--clamp=%g,%g,%g,%g,%g' % (0.0, 0.0, rec['clamp_x2'], L, 9 - dz)]
            if tag == 'as placed':
                args += ['--svg', os.path.join(NC, 'bed_side%s.svg' % s)]
            p = subprocess.run(args, capture_output=True, text=True)
            try:
                j = json.loads(p.stdout)
                runs.append(dict(run=tag, exit=p.returncode,
                                 issues=[(i['kind'], i['line'], i['what']) for i in j.get('issues', [])][:20]))
            except Exception:
                runs.append(dict(run=tag, exit=p.returncode, out=p.stdout[-2000:], err=p.stderr[-2000:]))
            if p.returncode != 0:
                problems.append('fixture_check side %s, %s: exit %d' % (s, tag, p.returncode))
        fx[s] = dict(exit=max(r['exit'] for r in runs), runs=runs)
    out['fixture_check'] = fx

    np.savez_compressed(os.path.join(NC, 'sim.npz'), top=blk.top.astype(np.float32), bot=blk.bot.astype(np.float32),
                        top1=after1.top.astype(np.float32), ptop=ptop.astype(np.float32), pbot=pbot.astype(np.float32),
                        px=blk.px)
    out['problems'] = problems
    json.dump(out, open(os.path.join(NC, 'check.json'), 'w'), indent=1, default=str)
    print(json.dumps({k: v for k, v in out.items() if k not in ('time', 'fixture_check')}, indent=1, default=str))
    print('fixture_check:', {k: v.get('exit') for k, v in fx.items()})
    print('problems:', problems if problems else 'none')
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
