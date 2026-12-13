"""
The 2 mm skin round every part while the second side is cut (skill, 2026-12-06: "leave about 2 mm of skin round the
outline for every bottom-side operation"). README.md beside this file, "The skin".

- zone(): the waste round the parts (the outline's ring and the frame), with the holes and openings inside a part left
  out (a bore breaking out of an end through a mouth narrower than T20 counts as inside).
- limits(): for each T20 centre, how deep the bottom side may cut there: the wood the top side left in the zone, less
  SKIN, under the whole bit, and rising no steeper than SLOPE away from it so no move dives.
- clamp(): every T20 move of the bottom's page program held to that limit. What was held back is returned as stretches.
- replay(): those stretches, level by level, for the outline file: 1 mm steps through the skin, then deeper levels to
  the depth each move had. Cutting a move shallower than it was planned can never overcut, so the replay is as safe as
  the move was.
"""
import math
import re

import numpy as np

SKIN = 2.0                  # wood kept between the bottom's cuts and the top's in the zone, until the outline file
SLOPE = 1.0                 # the limit rises 1 mm per mm away from the zone (45 deg): no near-vertical dives
STEP = 0.2                  # moves are looked at every 0.2 mm
R20 = 3.175 / 2
MARGIN = 0.1                # one grid cell on the bit's radius
CLOSE = 1.6                 # a gap narrower than 2 x this into a part (the 8.5 bore's 2.9 mouth) counts as inside
SKIN_STEP = 1.0             # replay levels through the skin (skill, 2026-12-04: small steps only at cut-out)
DEEP_STEP = 2.5             # replay levels below it
F_HELD = 300                # a held move runs beside the uncut ring, a deep side cut: no faster than this (README)


def disk(r_cells):
    k = int(math.ceil(r_cells))
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    return (xx ** 2 + yy ** 2) <= r_cells ** 2 + 1e-9


def zone(N, sil):
    """The waste round the parts: outside every silhouette, holes and narrow-mouthed openings left out."""
    from scipy.ndimage import binary_closing, binary_fill_holes
    pad = int(math.ceil(CLOSE / N.PX)) + 2
    s = np.pad(sil, pad)
    closed = binary_closing(s, structure=disk(CLOSE / N.PX))[pad:-pad, pad:-pad]
    inner = binary_fill_holes(closed | sil)
    return ~inner


def limits(N, z_top, sil, face_b):
    """(z_lim, D): z_lim[cell] the deepest (from the raw bottom, blank z) a T20 centre over that cell may cut; D the
    allowed wood surface in the zone (z_top - SKIN), NaN off it."""
    from scipy.ndimage import minimum_filter
    zn = zone(N, sil)
    D = np.where(zn, z_top - SKIN, np.inf)
    D = np.maximum(D, face_b + 0.01)                     # never hold back the facing (README, "The skin")
    lim = minimum_filter(D, footprint=disk((R20 + MARGIN) / N.PX), mode='constant', cval=np.inf)
    big = 1e3
    lim = np.where(np.isfinite(lim), lim, big)
    c1, c2 = SLOPE * N.PX, SLOPE * N.PX * math.sqrt(2)
    for _ in range(4000):                                # min-plus spread: the limit climbs SLOPE per mm away
        p = np.pad(lim, 1, constant_values=big)
        new = np.minimum.reduce([lim,
                                 p[:-2, 1:-1] + c1, p[2:, 1:-1] + c1, p[1:-1, :-2] + c1, p[1:-1, 2:] + c1,
                                 p[:-2, :-2] + c2, p[2:, 2:] + c2, p[:-2, 2:] + c2, p[2:, :-2] + c2])
        if np.array_equal(new, lim):
            break
        lim = new
    return lim, np.where(zn, z_top - SKIN, np.nan)


def _words(s):
    return dict((k, float(v)) for k, v in re.findall(r"([XYZIJF])([-+]?\d*\.?\d+)", s))


def _arc_pts(x0, y0, z0, x1, y1, z1, i, j, cw):
    cx, cy = x0 + i, y0 + j
    r = math.hypot(i, j)
    a0 = math.atan2(y0 - cy, x0 - cx)
    a1 = math.atan2(y1 - cy, x1 - cx)
    if cw:
        da = a0 - a1
        while da <= 1e-9:
            da += 2 * math.pi
        da = -da
    else:
        da = a1 - a0
        while da <= 1e-9:
            da += 2 * math.pi
    n = max(2, int(math.ceil(abs(da) * r / STEP)))
    t = np.linspace(0, 1, n + 1)[1:]
    return [(cx + r * math.cos(a0 + da * q), cy + r * math.sin(a0 + da * q), z0 + (z1 - z0) * q) for q in t]


def _simplify3(pts, tol):
    """Douglas-Peucker on a 3D polyline: the indices kept."""
    P = np.asarray(pts, float)
    keep = {0, len(P) - 1}
    stack = [(0, len(P) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        d = P[b] - P[a]
        L = np.linalg.norm(d)
        seg = P[a + 1:b] - P[a]
        if L < 1e-12:
            dist = np.linalg.norm(seg, axis=1)
        else:
            dist = np.linalg.norm(np.cross(seg, d / L), axis=1)
        k = int(np.argmax(dist))
        if dist[k] > tol:
            keep.add(a + 1 + k)
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    return sorted(keep)


def clamp(lines, lim, N, to_model, tools=(20,)):
    """Hold every move of the listed tools to the limit, rapids down included. Returns (lines, stretches, record). A
    stretch is a list of (x, y, z_planned, z_held, feed) in machine coordinates, in program order."""
    nx, ny = lim.shape

    def allow(x, y):
        mx, my = to_model(x, y)
        i = min(nx - 1, max(0, int(mx / N.PX)))
        j = min(ny - 1, max(0, int(my / N.PX)))
        return -lim[i, j]                                 # the lowest Z allowed (Z0 on the raw face, down negative)

    out, stretches, cur = [], [], []
    tool, mode, feed = None, 0, 1000.0
    x = y = z = None                                      # where the program means the bit to be
    z_act = None                                          # where it really is after holding
    fix_mode = False
    restore_f = False                                     # a held block set F_HELD: the next cutting move gets its F back
    held_moves, other_tool_hits = 0, []

    def close():
        nonlocal cur
        if cur:
            stretches.append(cur)
            cur = []

    for ln in lines:
        s = re.sub(r"\(.*?\)", "", ln).strip().upper()
        m = re.match(r"T(\d+)M6", s)
        if m:
            tool = int(m.group(1))
            out.append(ln)
            continue
        gs = [int(g) for g in re.findall(r"G(\d+)", s) if int(g) in (0, 1, 2, 3)]
        w = _words(s)
        if 'F' in w:
            feed = w['F']
        new_mode = gs[-1] if gs else mode
        if not any(k in w for k in 'XYZ'):
            mode = new_mode
            out.append(ln)
            continue
        nx_, ny_, nz_ = w.get('X', x), w.get('Y', y), w.get('Z', z)
        if fix_mode and not gs and new_mode in (2, 3):
            ln = 'G%d %s' % (new_mode, ln.strip())
        fix_mode = False
        if restore_f and new_mode in (1, 2, 3):
            if 'F' not in w:
                ln = ln.rstrip() + ' F%g' % feed
            restore_f = False
        if None in (x, y, z) or tool not in tools:
            if tool not in tools and tool is not None and new_mode != 0 and None not in (x, y, z):
                # a small bit: it must not reach the zone's limit at all (it is never held, only checked)
                if nz_ < allow(nx_, ny_) - 1e-4:
                    other_tool_hits.append((tool, round(nx_, 2), round(ny_, 2), round(nz_, 2)))
            close()
            out.append(ln)
            mode, x, y, z = new_mode, nx_, ny_, nz_
            z_act = nz_
            continue
        if new_mode == 0:
            close()
            zt = nz_
            if zt is not None and zt < z_act - 1e-6:          # a rapid down: never below the limit at either end
                zt = max(zt, allow(nx_, ny_), allow(x, y))
            if abs(zt - nz_) > 1e-6 or abs(z_act - z) > 1e-6:
                out.append('G0 X%.3f Y%.3f Z%.3f' % (nx_, ny_, zt) if (abs(nx_ - x) > 1e-9 or abs(ny_ - y) > 1e-9)
                           else 'G0 Z%.3f' % zt)
            else:
                out.append(ln)
            mode, x, y, z, z_act = new_mode, nx_, ny_, nz_, zt
            continue
        if new_mode == 1:
            L = math.hypot(nx_ - x, ny_ - y)
            n = max(1, int(math.ceil(max(L, abs(nz_ - z)) / STEP)))
            pts = [(x + (nx_ - x) * q / n, y + (ny_ - y) * q / n, z + (nz_ - z) * q / n) for q in range(0, n + 1)]
        else:
            pts = [(x, y, z)] + _arc_pts(x, y, z, nx_, ny_, nz_, w.get('I', 0.0), w.get('J', 0.0), new_mode == 2)
        held = [(px, py, pz, max(pz, allow(px, py))) for px, py, pz in pts]
        if all(h[3] <= h[2] + 1e-4 for h in held) and abs(z_act - z) < 1e-6:
            close()
            out.append(ln)
            z_act = nz_
        else:
            if any(h[3] > h[2] + 1e-4 for h in held):
                held_moves += 1
            poly = [(x, y, z_act)]
            for k, (px, py, pz, hz) in enumerate(held):
                if hz > pz + 1e-4:
                    if not cur and k > 0:                     # the stretch starts at the last point that was not held
                        pp = held[k - 1]
                        cur.append((pp[0], pp[1], pp[2], pp[3], feed))
                    cur.append((px, py, pz, hz, feed))
                elif cur:
                    cur.append((px, py, pz, hz, feed))
                    close()
                if k:
                    poly.append((px, py, hz))
            # one line per straight piece, not one per 0.2 sample: within 0.005 of the held path, and never deeper than
            # it by more than that (the line between two kept points of a held profile only rises or follows it)
            keep = _simplify3(poly, 0.005)
            seg = ['G1 X%.3f Y%.3f Z%.3f' % poly[k] for k in keep[1:]]
            if seg:
                seg[0] += ' F%g' % min(feed, F_HELD)
                out += seg
                restore_f = True
            fix_mode = new_mode in (2, 3)
            z_act = held[-1][3]
        mode, x, y, z = new_mode, nx_, ny_, nz_
    close()
    if other_tool_hits:
        raise SystemExit('a small bit reaches into the skin: %s' % other_tool_hits[:5])
    rec = dict(moves_held=held_moves, stretches=len(stretches),
               held_mm=round(sum(math.hypot(a[0] - b[0], a[1] - b[1]) for st in stretches for a, b in zip(st, st[1:])), 1),
               deepest_held=round(max([p[3] - p[2] for st in stretches for p in st] or [0.0]), 3))
    return out, stretches, rec


def replay(stretches, safe=15.0, f_down=360):
    """The held stretches again, each taken all the way down before the next (skill, 2026-12-04, depth first):
    SKIN_STEP levels through the skin, DEEP_STEP below, each point never past the depth it was planned for. A stretch
    runs back and forth between its levels with no lift, its last level the way it was planned (climb). Stretches go
    nearest first. Returns (lines, levels)."""
    if not stretches:
        return [], []
    top = min(-p[3] for st in stretches for p in st)               # the shallowest held depth (positive down)
    deep = max(-p[2] for st in stretches for p in st)
    lv, d = [], top
    while d < deep - 1e-6:
        d = min(deep, d + (SKIN_STEP if d < top + SKIN + SKIN_STEP - 1e-6 else DEEP_STEP))
        lv.append(round(d, 3))
    jobs = []
    for st in stretches:
        own, prev = [], None
        for d in lv:
            zs = [min(-p[2], d) for p in st]
            base = [max(-p[3], prev if prev is not None else -1e9) for p in st]
            if any(zz > b_ + 0.02 for zz, b_ in zip(zs, base)):
                own.append(zs)
            prev = d
        if own:
            jobs.append((st, own))
    out, pos, left = [], None, list(range(len(jobs)))
    while left:
        if pos is None:
            k = left[0]
        else:
            k = min(left, key=lambda q: math.hypot(jobs[q][0][0][0] - pos[0], jobs[q][0][0][1] - pos[1]))
        left.remove(k)
        st, own = jobs[k]
        fwd = len(own) % 2 == 1                                     # so the last level runs forward
        first = True
        for zs in own:
            seq = list(zip(st, zs)) if fwd else list(zip(st, zs))[::-1]
            p0, z0 = seq[0]
            if first:
                # a rapid run down to the start: block1's relink lowers the lift to the wood's own clearance, and
                # make_safe turns the last of the way down into a ramp or pecks at F360
                out += ['G0 Z%.1f' % safe, 'G0 X%.3f Y%.3f' % (p0[0], p0[1]), 'G0 Z%.3f' % -z0]
                first = False
            else:
                out.append('G1 Z%.3f F%d' % (-z0, f_down))
            f_last = None
            poly = [(pp[0], pp[1], -zz) for pp, zz in seq]
            for k in _simplify3(poly, 0.005):
                pp = seq[k][0]
                out.append('G1 X%.3f Y%.3f Z%.3f%s' % (poly[k] + ((' F%g' % pp[4]) if pp[4] != f_last else '',)))
                f_last = pp[4]
            fwd = not fwd
        out.append('G0 Z%.1f' % safe)
        pos = (st[-1][0], st[-1][1])
    return out, lv


def thickness_band(N, z_top, z_bot, sil, band_mm=1.0):
    """The wood left in the zone within band_mm of each part (blank z): min, and the share at least SKIN - 0.1 and 1.0."""
    from scipy.ndimage import distance_transform_edt
    zn = zone(N, sil)
    dist = distance_transform_edt(~sil) * N.PX
    band = zn & (dist <= band_mm)
    t = (z_top - z_bot)[band]
    return band, t
