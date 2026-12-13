"""
The passes block1's pipeline doesn't have, for the wing oak (2026-12-11). README.md beside this file, "What is new".

- open_bore: a round hole that breaks out of the part's end through a mouth narrower than T20 (the servo cap's 8.5 at
  the turntable axis), bored as a pocket from the top: a helix down near the middle, then climb circles out to the
  wall, one finishing lap at full depth, so no slug is left (skill, 2026-12-11, "pocket bores, no slugs").
- slope_rows: the planar slopes (the servo cap's 42 deg ramp, the block's 45 deg bevel round its boss floor and the
  1.2 tab-end chamfer) finished by drop-cutter rows that run along each surface's own slope, so a flat bit leaves
  cusps of a few hundredths, not the 0.4 terraces a contour finish leaves on a 45 deg face.
- engrave: a T2 fill of each engraving polygon at its depth (hatch 0.25 apart, inside the 0.3 tip, then once round the
  polygon), the tool centre covering the polygon as the depth maps assume (graphics/engravings/depthmaps.py, fill).
- expected_engraving: that depth map again, on block1's 0.1 grid, for the check.
"""
import json
import math
import os
import subprocess
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OCL_PY = os.path.expanduser("~/Documents/Claude/opencamlib/.venv/bin/python")
OCL_SCRIPT = os.path.expanduser("~/Documents/Claude/opencamlib/ocl_paths.py")
CACHE = os.path.join(HERE, 'ocl_cache')

T20_R = 3.175 / 2
BORE_PITCH, BORE_F = 0.3, 300           # T20 helix, as the eye back's bores (skill, 2026-12-09)
BORE_LEVEL = 3.0                        # the outer circles step down this much (wood: deep levels)
F_CIRCLE = 800

ROW = 0.6                               # slope rows this far apart: 0.05 cusps on a 45 deg plane with a flat 3.175
SPACING = 0.2
SLOPE_MIN, SLOPE_MAX = 4.0, 65.0        # rows on surfaces this steep; steeper ones are walls (contours)
LINK_ROW = 1.5                          # a row starting this near the last one's end is joined at depth, no lift
STEP_Z = 0.5                            # two samples SPACING apart further apart in Z than this have a wall between them
                                        # (a 65 deg slope rises 0.43): the row goes round its corner, not through the wall
                                        # (review 2026-12-13; README, "Full-depth blocks", "The review's fixes")
S_ROWS, F_ROWS = 8000, 1200             # a light finish at the machine's top feed (skill, 2026-12-04)

T2_TIP_R, T2_HALF = 0.15, 15.0
HATCH = 0.25                            # under the 0.3 tip: a flat floor with no ridges
S_ENG, F_ENG, F_ENG_PLUNGE = 12000, 1000, 100    # Makera's hardwood engrave preset


# ---------------------------------------------------------------- the bore through an end
def open_bore(H, o, face, T, side='top'):
    """T20 already running. o: the op from oak_prep (model frame). From the top it goes through to 0.5 under the
    hole's lowest end (in the waste under the ramp); from the bottom it clears the waste column under the hole up to
    that lowest end, so the two meet 0.5 deep and nothing is left standing in the hole. Returns lines and a record."""
    x, y, _ = H.to_m(side, o['x'], o['y'], 0.0)
    z_mouth = -face                                    # the faced surface
    z_end = (o['z_bot_mouth'] - 0.5 - T) if side == 'top' else -o['z_bot_mouth']
    r_wall = o['d'] / 2 - T20_R
    r_in = 1.0                                         # inside the bit's radius: no core left
    out = ['', '(%s: T20 pocket bore %.1f from the %s to Z%.2f%s: a helix at r %.1f, then climb circles at r %.2f every %.1f, '
           'one finishing lap at full depth)' % (o['what'], o['d'], side, z_end,
                                                 ', 0.5 under the ramp, in the waste' if side == 'top' else ', the waste under the hole, up to the hole\'s lowest end',
                                                 r_in, r_wall, BORE_LEVEL),
           'G0 X%.3f Y%.3f' % (x + r_in, y), 'G0 Z%.3f' % (z_mouth + 1.0), 'G1 Z%.3f F%d' % (z_mouth, BORE_F)]
    z = z_mouth
    while z > z_end + 1e-6:
        z = max(z_end, z - BORE_PITCH)
        out.append('G3 X%.3f Y%.3f I%.3f J0 Z%.3f F%d' % (x + r_in, y, -r_in, z, BORE_F))
    out.append('G3 X%.3f Y%.3f I%.3f J0 F%d' % (x + r_in, y, -r_in, BORE_F))           # a full turn at the bottom
    out += ['G1 X%.3f Y%.3f F%d' % (x, y, BORE_F), 'G0 Z%.3f' % (z_mouth + 1.0)]
    k = max(1, math.ceil((z_mouth - z_end) / BORE_LEVEL - 1e-9))
    levels = [z_mouth - (z_mouth - z_end) * (q + 1) / k for q in range(k)]
    out += ['G0 X%.3f Y%.3f' % (x, y), 'G1 Z%.3f F%d' % (z_mouth + 0.2, BORE_F)]
    for zl in levels:                                  # the cleared core is air: down in the middle, out, round, back
        out += ['G1 Z%.3f F%d' % (zl, BORE_F), 'G1 X%.3f Y%.3f F%d' % (x + r_wall, y, F_CIRCLE),
                'G3 X%.3f Y%.3f I%.3f J0' % (x + r_wall, y, -r_wall), 'G1 X%.3f Y%.3f' % (x, y)]
    out += ['G1 X%.3f Y%.3f F1200' % (x + r_wall, y), 'G3 X%.3f Y%.3f I%.3f J0' % (x + r_wall, y, -r_wall),
            'G1 X%.3f Y%.3f' % (x, y), 'G0 Z15.0']
    return out, dict(what=o['what'], side=side, d=o['d'], from_z=round(z_mouth, 3), to_z=round(z_end, 3), deepest_below_z0=round(-z_end, 3))


# ---------------------------------------------------------------- slope rows
def _ocl_points(stl, pts, zmin):
    os.makedirs(CACHE, exist_ok=True)
    import hashlib
    key = hashlib.sha1(open(stl, 'rb').read() + np.asarray(pts, np.float32).tobytes() + str(zmin).encode()).hexdigest()[:16]
    out = os.path.join(CACHE, 'pts_%s.json' % key)
    if not os.path.exists(out):
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, dir=CACHE) as fh:
            json.dump(dict(stl=stl, dia=3.175, length=20.0, points=[[float(a), float(b)] for a, b in pts], zmin=zmin), fh)
        subprocess.run([OCL_PY, '-I', OCL_SCRIPT, fh.name, out + '.part'], check=True)
        os.replace(out + '.part', out)
        os.replace(fh.name, out.replace('.json', '.job.json'))
    return np.array(json.load(open(out))['points'])


def corners(S_):
    """A row's points with a corner put in wherever two neighbours are more than STEP_Z apart in Z: a step down goes across
    at the higher Z, then straight down; a step up goes straight up, then across. A straight move between them would cut
    a wedge into the wall between the two samples (review 2026-12-13: up to 0.17 into the block's walls)."""
    out = [S_[0]]
    for q in S_[1:]:
        p = out[-1]
        if q[2] < p[2] - STEP_Z:
            out.append(np.array([q[0], q[1], p[2]]))
        elif q[2] > p[2] + STEP_Z:
            out.append(np.array([p[0], p[1], q[2]]))
        out.append(q)
    return np.array(out)


def slope_rows(N, OF, RN, P, side, deepest, below=None, region=None):
    """Rows for one part on one side, where its surface slopes between SLOPE_MIN and SLOPE_MAX: rows along X where the
    slope runs mostly along X, along Y where it runs mostly along Y, each region grown 1.0 into the other so the seam is
    cut both ways. Returns (lines, record)."""
    from scipy.ndimage import binary_dilation, uniform_filter
    env = P.top if side == 'top' else -P.bot
    sil = np.isfinite(env)
    e = np.where(sil, env, np.nan)
    fill = np.where(sil, e, np.nanmin(e) - 50.0)
    gx, gy = np.gradient(fill, N.PX)
    sl = np.degrees(np.arctan(np.hypot(gx, gy)))
    sl = uniform_filter(np.where(sil, sl, 90.0), size=3)
    ok = sil & (sl > SLOPE_MIN) & (sl < SLOPE_MAX)
    if ok.sum() * N.PX ** 2 < 2.0:
        return [], dict(part=P.name, side=side, mm2=0.0, rows=0)
    grow = int(round(1.0 / N.PX))
    out_ = int(math.ceil((T20_R + 0.6) / N.PX))                   # past an edge as far as the caller's sil_filled allows
    sel_x, sel_y = ok & (np.abs(gx) >= np.abs(gy)), ok & (np.abs(gy) > np.abs(gx))
    along_x = (binary_dilation(sel_x, iterations=grow) | (binary_dilation(sel_x, iterations=out_) & ~P.sil)) & binary_dilation(ok, iterations=out_) & P.sil_filled
    along_y = (binary_dilation(sel_y, iterations=grow) | (binary_dilation(sel_y, iterations=out_) & ~P.sil)) & binary_dilation(ok, iterations=out_) & P.sil_filled
    if region is not None:                                        # the caller's own limit (window cells)
        along_x &= region
        along_y &= region
    data, _ = OF.machine_stl(P.name, side)
    os.makedirs(CACHE, exist_ok=True)
    stl = os.path.join(CACHE, '%s_%s.stl' % (P.name, side))
    open(stl, 'wb').write(data)
    lines = ['', '(3D finish of the slopes - %s - rows %.1f apart along each surface\'s own slope, drop-cutter (OpenCAMLib))' % (P.name, ROW),
             'G0 Z%.1f' % RN.SAFE, 'S%d M3' % S_ROWS]
    rec = dict(part=P.name, side=side, mm2=round(float(ok.sum() * N.PX ** 2), 1), rows=0, points=0)
    for mask, axis in ((along_x, 'x'), (along_y, 'y')):
        if not mask.any():
            continue
        ii, jj = np.nonzero(mask)
        x0, x1 = (ii.min() + P.i0) * N.PX - 0.2, (ii.max() + P.i0 + 1) * N.PX + 0.2
        y0, y1 = (jj.min() + P.j0) * N.PX - 0.2, (jj.max() + P.j0 + 1) * N.PX + 0.2
        rows = []
        if axis == 'x':
            for yv in np.arange(y0 + ROW / 2, y1, ROW):
                rows.append([(xv, yv) for xv in np.arange(x0, x1 + 1e-9, SPACING)])
        else:
            for xv in np.arange(x0 + ROW / 2, x1, ROW):
                rows.append([(xv, yv) for yv in np.arange(y0, y1 + 1e-9, SPACING)])
        flat = [p for r in rows for p in r]
        mach = [OF.to_model_xy(side, a, b) for a, b in flat]          # model -> machine is its own inverse
        got = _ocl_points(stl, mach, -deepest - 0.5)
        k = 0
        flip = False
        last = None
        for r in rows:
            Q = got[k:k + len(r)]
            mod = np.array(r)
            k += len(r)
            ci = np.floor(mod[:, 0] / N.PX - P.i0).astype(int)
            cj = np.floor(mod[:, 1] / N.PX - P.j0).astype(int)
            inb = (ci >= 0) & (ci < mask.shape[0]) & (cj >= 0) & (cj < mask.shape[1])
            keep = np.zeros(len(r), bool)
            keep[inb] = mask[ci[inb], cj[inb]]
            keep &= Q[:, 2] > -deepest
            if below is not None:                                 # only the part of the slopes deeper than this
                keep &= Q[:, 2] < below
            runs, start = [], None
            for q, v in enumerate(list(keep) + [False]):
                if v and start is None:
                    start = q
                elif not v and start is not None:
                    if q - start >= 2:
                        runs.append((start, q))
                    start = None
            for a, b in (runs[::-1] if flip else runs):
                S_ = corners(Q[a:b][::-1] if flip else Q[a:b])
                if last is not None and np.hypot(*(S_[0][:2] - last[:2])) < LINK_ROW:
                    # the next row starts beside this one's end: step over at depth, 0.3 over the higher of the two
                    zl = max(last[2], S_[0][2]) + 0.3
                    lines += ['G1 Z%.3f F%d' % (zl, F_ROWS), 'G1 X%.3f Y%.3f' % (S_[0][0], S_[0][1]), 'G1 Z%.3f' % S_[0][2],
                              'G1 X%.3f Y%.3f Z%.3f' % (S_[1][0], S_[1][1], S_[1][2])]
                else:
                    lines += ['G0 Z%.1f' % RN.LINK, 'G0 X%.3f Y%.3f' % (S_[0][0], S_[0][1]), 'G0 Z%.3f' % S_[0][2],
                              'G1 X%.3f Y%.3f Z%.3f F%d' % (S_[1][0], S_[1][1], S_[1][2], F_ROWS)]
                lines += ['G1 X%.3f Y%.3f Z%.3f' % tuple(q) for q in S_[2:]]
                last = np.array(S_[-1])
                rec['rows'] += 1
                rec['points'] += len(S_)
            flip = not flip
        lines.append('G0 Z%.1f' % RN.LINK)
        last = None
    lines.append('G0 Z%.1f' % RN.SAFE)
    return lines, rec


# ---------------------------------------------------------------- engraving
def _hatch(poly, step, along):
    """Segments of lines `step` apart (along X if along == 'x') clipped to the polygon (even-odd)."""
    P = np.asarray(poly, float)
    if along == 'y':
        P = P[:, ::-1]
    segs = []
    y0, y1 = P[:, 1].min(), P[:, 1].max()
    ys = np.arange(y0 + step / 2, y1, step)
    if len(ys) == 0:
        ys = [0.5 * (y0 + y1)]
    flip = False
    Q = np.vstack([P, P[:1]])
    for yv in ys:
        xs = []
        for (ax, ay), (bx, by) in zip(Q[:-1], Q[1:]):
            if (ay <= yv < by) or (by <= yv < ay):
                xs.append(ax + (yv - ay) * (bx - ax) / (by - ay))
        xs.sort()
        row = [(xs[q], xs[q + 1]) for q in range(0, len(xs) - 1, 2) if xs[q + 1] - xs[q] > 1e-3]
        if flip:
            row = [(b, a) for a, b in row[::-1]]
        flip = not flip
        for a, b in row:
            segs.append(((a, yv), (b, yv)) if along == 'x' else ((yv, a), (yv, b)))
    return segs


def engrave(H, side, items, surface):
    """T2 already loaded. items: the engrave ops (model frame). surface: the machine Z of the face (the faced bottom)."""
    out, rec = [], []
    for o in items:
        D = o['depth']
        zc = surface - D
        out += ['', '(%s: T2 filled %.2f deep, tool centre over each shape: hatch %.2f apart, then once round it; borderless. '
                'Picture: %s)' % (o['what'], D, HATCH, o['picture'])]
        n_seg = 0
        for poly in o['polys']:
            P = np.array(poly, float)
            along = 'x' if np.ptp(P[:, 0]) >= np.ptp(P[:, 1]) else 'y'
            for (a, b) in _hatch(P, HATCH, along):
                ax, ay, _ = H.to_m(side, a[0], a[1], 0.0)
                bx, by, _ = H.to_m(side, b[0], b[1], 0.0)
                out += ['G0 Z%.3f' % (surface + 0.5), 'G0 X%.3f Y%.3f' % (ax, ay), 'G1 Z%.3f F%d' % (zc, F_ENG_PLUNGE),
                        'G1 X%.3f Y%.3f F%d' % (bx, by, F_ENG)]
                n_seg += 1
            m = [H.to_m(side, x, y, 0.0)[:2] for x, y in P]
            out += ['G0 Z%.3f' % (surface + 0.5), 'G0 X%.3f Y%.3f' % m[0], 'G1 Z%.3f F%d' % (zc, F_ENG_PLUNGE)]
            out += ['G1 X%.3f Y%.3f F%d' % (mx, my, F_ENG) for mx, my in m[1:] + m[:1]]
            out.append('G0 Z%.3f' % (surface + 0.5))
        out.append('G0 Z15.0')
        rec.append(dict(what=o['what'], depth=D, shapes=len(o['polys']), hatch_segments=n_seg))
    return out, rec


def _poly_mask(poly, X, Y):
    P = np.asarray(poly, float)
    inside = np.zeros(X.shape, bool)
    Q = np.vstack([P, P[:1]])
    for (ax, ay), (bx, by) in zip(Q[:-1], Q[1:]):
        c = ((ay <= Y) & (Y < by)) | ((by <= Y) & (Y < ay))
        with np.errstate(divide='ignore', invalid='ignore'):
            xi = ax + (Y - ay) * (bx - ax) / (by - ay)
        inside ^= c & (X < xi)
    return inside


def expected_engraving(N, items, shape):
    """Depth (mm, >= 0) the engravings should leave in each model cell, as the depth maps compute it: full depth over
    each polygon, the V's flank outside it, from the exact distance to the polygon (not the grid's)."""
    X, Y = np.meshgrid((np.arange(shape[0]) + 0.5) * N.PX, (np.arange(shape[1]) + 0.5) * N.PX, indexing='ij')
    d = np.zeros(shape)
    for o in items:
        D = o['depth']
        reach = T2_TIP_R + D * math.tan(math.radians(T2_HALF)) + 0.2
        for poly in o['polys']:
            P = np.asarray(poly, float)
            i0, i1 = int((P[:, 0].min() - reach) / N.PX), int((P[:, 0].max() + reach) / N.PX) + 2
            j0, j1 = int((P[:, 1].min() - reach) / N.PX), int((P[:, 1].max() + reach) / N.PX) + 2
            x, y = X[i0:i1, j0:j1], Y[i0:i1, j0:j1]
            dist = np.full(x.shape, 1e9)
            Q = np.vstack([P, P[:1]])
            for (ax, ay), (bx, by) in zip(Q[:-1], Q[1:]):
                vx, vy = bx - ax, by - ay
                t = np.clip(((x - ax) * vx + (y - ay) * vy) / max(vx * vx + vy * vy, 1e-12), 0, 1)
                dist = np.minimum(dist, np.hypot(x - ax - t * vx, y - ay - t * vy))
            dist[_poly_mask(P, x, y)] = 0.0
            prof = np.maximum(0.0, dist - T2_TIP_R) / math.tan(math.radians(T2_HALF))
            d[i0:i1, j0:j1] = np.maximum(d[i0:i1, j0:j1], np.clip(D - prof, 0.0, D))
    return d


# ---------------------------------------------------------------- holes cut by the program (2026-12-13)
# Kai, 2026-12-13: "make sure that the holes are actually in cam. Using the corn bits for wood's fine"; 2026-12-12: "You can
# use the corn mills if you want to bore the holes. Just be very conservative with them". README, "Full-depth blocks".
T4_S, T4_F, T4_PITCH = 12000, 120, 0.08    # the 0.8 corn at its hardwood rpm, under half its slot preset (F320, 0.28 a level),
                                           # as caps72_continue's T9 (F300 not 800, 0.15 a turn not 0.5)
T4_CLEAR = 1.6                             # out of the hole to clear the chips every this much (2 bit diameters; skill
                                           # 2026-12-06: no deeper than about 4 diameters without lifting)
T4_RAMP_F = 300                            # back down the bored hole, in air, to 0.2 over where it left off


def pilot_bores(H, side, items):
    """T4 already loaded. Each pilot (an oak_prep 'pilot' op) bored as holes_nc.bore_section bores (a climb helix G3 at
    r = (d - bit) / 2 from 0.2 over the mouth, one full turn at the bottom, back to the centre, straight up), to its
    bore_depth below the mouth, and out every T4_CLEAR to clear the chips. Returns (lines, records)."""
    out, rec = [], []
    for o in sorted(items, key=lambda o: (round(o['y'] / 20), o['x'])):
        r = (o['d'] - o['bit']) / 2
        mouth = o['z_top_mouth'] if side == 'top' else o['z_bot_mouth']
        x, y, z0 = H.to_m(side, o['x'], o['y'], mouth)
        z1 = z0 - o['bore_depth']
        out += ['(%s %.1f: bored with T4 %.2f deep on a helix %g a turn at F%d, out every %.1f for the chips; the design\'s '
                'pilot is %.2f, the M2 screw cuts its own way on)' % (o['what'], o['d'], o['bore_depth'], T4_PITCH, T4_F, T4_CLEAR, o['depth']),
                'G0 X%.3f Y%.3f' % (x + r, y), 'G0 Z%.3f' % (z0 + 1.0), 'G1 Z%.3f F%d' % (z0 + 0.2, F_ENG_PLUNGE)]
        z, first, since = z0 + 0.2, True, 0.0
        while z > z1 + 1e-6:
            if since >= T4_CLEAR - 1e-9:                   # out for the chips, then back down the hole in air
                out += ['G1 Z%.3f F%d' % (z0 + 1.0, T4_RAMP_F), 'G1 Z%.3f F%d' % (z + 0.2, T4_RAMP_F),
                        'G1 Z%.3f F%d' % (z, T4_F)]
                since, first = 0.0, True
            zn = max(z1, z - T4_PITCH)
            since += z - zn
            z = zn
            out.append('G3 X%.3f Y%.3f Z%.3f I%.3f J0%s' % (x + r, y, z, -r, ' F%d' % T4_F if first else ''))
            first = False
        out += ['G3 X%.3f Y%.3f Z%.3f I%.3f J0' % (x + r, y, z1, -r), 'G1 X%.3f Y%.3f' % (x, y), 'G0 Z15.0']
        rec.append(dict(what=o['what'], x=o['x'], y=o['y'], d=o['d'], depth=o['bore_depth'], design_depth=o['depth'],
                        mouth_z=round(z0, 3), to_z=round(z1, 3)))
    return out, rec


T3_R, T3_FLUTE, T3_TIP_R = 3.175 / 2, 1.54, 0.05
CB_CLEAR = 0.10                            # T3's shank stays this far off a counterbore's wall
CB_TIPS = 3                                # the countersink in this many steps down at one orbit


def deep_countersinks(H, side, items):
    """T3 already loaded. A countersink at the floor of a counterbore (the block's column holes, 2026-12-13: the 6.3 cone at
    the top of a 6.4 bore 14 deep). eye_back's countersinks() steps its orbit in as it goes down, which would put T3's
    shank 1.1 into the bore's wall; here the orbit is the widest that keeps the shank CB_CLEAR off the wall, and the tip
    steps down at it to the depth where the 90 deg flank lies on the countersink's cone. That leaves the cone's outer
    0.05 (r 3.10 to 3.15, 0.05 tall, where the head doesn't reach) and the tip runs in the M3 hole below the cone.
    Returns (lines, records)."""
    out, rec = [], []
    for o in items:
        cb = o['cbore']
        R = o['csk'] / 2
        rho = cb['d'] / 2 - T3_R - CB_CLEAR
        d_end = R - rho - T3_TIP_R                      # tip below the floor: the flank (tip r 0.05, 45 deg) on the cone
        if d_end > o['csk_depth'] + 1e-6 and rho + T3_TIP_R > o['d'] / 2 + 1e-6:
            raise SystemExit('%s: T3\'s tip would cut the hole\'s wall under the countersink' % o['what'])
        if d_end - T3_FLUTE > 0.25:
            raise SystemExit('%s: T3 cannot reach the countersink from a %.1f counterbore' % (o['what'], cb['d']))
        x, y, zf = H.to_m(side, o['x'], o['y'], o['z_face'])
        _, _, zm = H.to_m(side, o['x'], o['y'], cb['z_mouth'])
        tips = [round(d_end * (k + 1) / CB_TIPS, 3) for k in range(CB_TIPS)]
        out += ['(%s: T3 in the %.1f counterbore, %.2f down from its mouth: one orbit r %.3f, the shank %.2f off the bore\'s wall, '
                'the tip down to %.2f below the floor in %d steps)' % (o['what'], cb['d'], zm - zf, rho, CB_CLEAR, d_end, CB_TIPS),
                'G0 X%.3f Y%.3f' % (x, y), 'G0 Z%.3f' % (zm + 1.0), 'G1 Z%.3f F%d' % (zf + 1.0, F_ENG_PLUNGE * 3)]
        for d in tips:
            out += ['G1 X%.3f Y%.3f F600' % (x + rho, y), 'G1 Z%.3f F100' % (zf - d),
                    'G3 X%.3f Y%.3f I%.3f J0 F600' % (x + rho, y, -rho), 'G1 X%.3f Y%.3f' % (x, y)]
        out.append('G0 Z15.0')
        rec.append(dict(what=o['what'], x=o['x'], y=o['y'], orbit_r=round(rho, 4), tip_below_floor=round(d_end, 4),
                        deepest_z=round(zf - d_end, 3), shank_off_wall=CB_CLEAR,
                        cone_left_r=[round(rho + T3_TIP_R + T3_FLUTE, 3), R], floor_z=round(zf, 3), mouth_z=round(zm, 3)))
    return out, rec
