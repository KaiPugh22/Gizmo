"""
Checks one pad cap job's POSTED programs (side 1, then side 2 turned like a page) in a height-map simulation of the
blank, against the caps exported from headband.py (step/pad_cap*.stl, from the STEPs beside them).

    ~/.local/share/crown-cad/bin/python -I pad_caps_check.py nc/<job>_T<T>        exits 1 on any problem

The blank is held as two maps over a 0.05 grid: the top of the wood U and its underside D, in the blank's own frame
(z from the raw underside). Side 1 cuts U from above, side 2 cuts D from below. A flat bit's sweep along a straight
move is worked out exactly at every cell centre; arcs are broken into chords of 0.25 mm or less; T3 is a 90 deg cone
with a 0.1 tip, exact along its flat moves. Then:
  - the caps against the STEP: overcut anywhere on a cap, wood left on its face, its rim round, its countersink and
    its underside, the 3.4 hole open right through, its thickness;
  - every cap joined to the frame until the free cut's last level, every cap free after it, nothing else loose;
  - no rapid other than straight up within 0.3 of the wood as it is at that moment, no rapid that cuts;
  - no wood above T3's 1.54 of cone within its circle plus 0.3, none above T20's 17 of flute, none near the collet nut;
  - wood per spindle turn at most 0.8 mm3 on every move (block1's feed_by_load cap);
  - the Z1's rules on the text: comments one plain (...) at the end of a line, no bracket inside, no ';', F at most
    1200, Z at most 600, no rapid down anywhere, nothing but an XY rapid first after M6, travel over the blank;
  - the zero-off audit: each side again with its zero 0.5 off in +X, -X, +Y, -Y, 0.5 low and 0.5 high in Z (0.1
    grid): no rapid meets wood, the worst cut into a cap, the caps still free only at the last level, every hole open
    through, no cut into the tape. Side 2 also with the blank as far off as its header lets through without a rebuild (pad_caps.THICK_TOL):
    thin with the zero 0.5 low, and thick with the zero as set and 0.5 high (a paper touch-off sets it high).
The bed, the L-bracket and the clamps are not in here: pad_caps.py runs the skill's fixture_check.py after this, with
the zero as set and 0.5 low.
Writes <dir>/<job>_check.json and <dir>/<job>_sheet.png.
"""
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pad_caps as PC                       # noqa: E402

R20 = 3.175 / 2
FLUTE = {20: 17.0, 3: 1.54}
STICK, NUT_R = 20.0, 8.0
LOAD_CAP = 0.8
CHORD = 0.25
OVER_TOL = 0.02             # overcut past this is a problem
LEFT_FLAT, LEFT_RIM, LEFT_CSK = 0.02, 0.03, 0.03
PARK = 60.0                 # where Z is after a tool change, for the simulation: over the tool setter, high

NUM = r'([-+]?(?:\d+\.?\d*|\.\d+))'


# ------------------------------------------------------------------------------------------------ parsing
def parse(path, park_xy):
    """[(line_no, kind 'G0'|'G1', tool, F, S, [(x0,y0,z0,x1,y1,z1), ...]), ...] in machine coordinates, and text faults."""
    faults = []
    out = []
    x = y = None
    z = PARK
    mode, tool, F, S = 0, None, None, None
    after_m6 = False
    for n, raw in enumerate(open(path).read().splitlines(), 1):
        if ';' in raw:
            faults.append('line %d: a ";"' % n)
        if not re.match(r'^[^()\[\];]*(\([^()\[\];]*\)\s*)?$', raw):
            faults.append('line %d: a comment not one plain (...) at the end of the line: %s' % (n, raw[:80]))
        s = re.sub(r'\(.*?\)', '', raw).strip().upper()
        if not s:
            continue
        if re.match(r'T\d+\s*M6', s):
            tool = int(re.match(r'T(\d+)', s).group(1))
            after_m6 = True
            x, y, z = park_xy[0], park_xy[1], PARK
            continue
        if re.search(r'\bG(28|53)\b', s):
            continue
        m = re.search(r'\bS' + NUM, s)
        if m:
            S = float(m.group(1))
            if S > 13000:
                faults.append('line %d: S over 13000' % n)
        m = re.search(r'\bF' + NUM, s)
        if m:
            F = float(m.group(1))
            if F > 1200 + 1e-9:
                faults.append('line %d: F%g over 1200' % (n, F))
        for g in re.findall(r'\bG(\d+)', s):
            if int(g) in (0, 1, 2, 3):
                mode = int(g)
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZIJ])' + NUM, s))
        if not any(k in w for k in 'XYZ'):
            continue
        nx, ny, nz = w.get('X', x), w.get('Y', y), w.get('Z', z)
        if after_m6:
            if 'Z' in w and not ('X' in w or 'Y' in w):
                faults.append('line %d: a Z move after M6 before any XY move' % n)
            elif 'X' in w or 'Y' in w:
                if mode != 0 or 'Z' in w:
                    faults.append('line %d: the first move after M6 is not a plain XY rapid' % n)
                after_m6 = False
        if mode == 0 and nz < z - 1e-9:
            faults.append('line %d: a rapid going down' % n)
        segs = []
        if mode in (0, 1):
            segs.append((x, y, z, nx, ny, nz))
            L3 = math.dist((x, y, z), (nx, ny, nz))
            if mode == 1 and L3 > 1e-9 and F is not None and F * abs(nz - z) / L3 > 600 + 1e-6:
                faults.append('line %d: Z at %.0f mm/min, over 600' % (n, F * abs(nz - z) / L3))
        else:
            cx, cy = x + w.get('I', 0.0), y + w.get('J', 0.0)
            r0 = math.hypot(x - cx, y - cy)
            r1 = math.hypot(nx - cx, ny - cy)
            if abs(r0 - r1) > 0.002:
                faults.append('line %d: arc radius %.4f to %.4f' % (n, r0, r1))
            a0 = math.atan2(y - cy, x - cx)
            a1 = math.atan2(ny - cy, nx - cx)
            if mode == 2:
                sweep = (a0 - a1) % (2 * math.pi) or 2 * math.pi
                sweep = -sweep
            else:
                sweep = (a1 - a0) % (2 * math.pi) or 2 * math.pi
            alen = abs(sweep) * r0
            L3 = math.hypot(alen, nz - z)
            if F is not None and L3 > 1e-9 and F * abs(nz - z) / L3 > 600 + 1e-6:
                faults.append('line %d: Z at %.0f mm/min on an arc, over 600' % (n, F * abs(nz - z) / L3))
            k = max(8, int(math.ceil(alen / CHORD)))
            px, py, pz = x, y, z
            for i in range(1, k + 1):
                a = a0 + sweep * i / k
                qx, qy, qz = cx + r0 * math.cos(a), cy + r0 * math.sin(a), z + (nz - z) * i / k
                if i == k:
                    qx, qy = nx, ny
                segs.append((px, py, pz, qx, qy, qz))
                px, py, pz = qx, qy, qz
        out.append((n, 'G0' if mode == 0 else 'G1', tool, F, S, segs, raw.strip()))
        x, y, z = nx, ny, nz
    return out, faults


# ------------------------------------------------------------------------------------------------ the blank
class Blank:
    def __init__(self, W, L, T, px):
        self.W, self.L, self.T, self.px = W, L, T, px
        self.nx, self.ny = int(round(W / px)), int(round(L / px))
        self.xs = (np.arange(self.nx) + 0.5) * px
        self.ys = (np.arange(self.ny) + 0.5) * px
        self.U = np.full((self.nx, self.ny), T, float)
        self.D = np.zeros((self.nx, self.ny), float)

    def box(self, x0, y0, x1, y1, r):
        p = self.px
        i0 = max(0, int(math.floor((min(x0, x1) - r) / p - 0.5)))
        i1 = min(self.nx - 1, int(math.ceil((max(x0, x1) + r) / p - 0.5)))
        j0 = max(0, int(math.floor((min(y0, y1) - r) / p - 0.5)))
        j1 = min(self.ny - 1, int(math.ceil((max(y0, y1) + r) / p - 0.5)))
        if i1 < i0 or j1 < j0:
            return None
        return i0, i1, j0, j1

    def sweep(self, seg, r, lowest):
        """For the cells within r of a straight move (model x, y, z): the lowest (or highest) z the bit's tip has over
        them. Returns (sl, values) or None."""
        x0, y0, z0, x1, y1, z1 = seg
        b = self.box(x0, y0, x1, y1, r)
        if b is None:
            return None
        i0, i1, j0, j1 = b
        X = self.xs[i0:i1 + 1][:, None]
        Y = self.ys[j0:j1 + 1][None, :]
        dx, dy = x1 - x0, y1 - y0
        a2 = dx * dx + dy * dy
        px, py = X - x0, Y - y0
        if a2 < 1e-14:
            inside = px * px + py * py <= r * r
            ta = np.zeros_like(px); tb = np.ones_like(px)
        else:
            bq = -2 * (px * dx + py * dy)
            cq = px * px + py * py - r * r
            disc = bq * bq - 4 * a2 * cq
            inside = disc >= 0
            sq = np.sqrt(np.where(inside, disc, 0.0))
            ta = np.clip((-bq - sq) / (2 * a2), 0, 1)
            tb = np.clip((-bq + sq) / (2 * a2), 0, 1)
            inside &= (-bq + sq) / (2 * a2) >= 0
            inside &= (-bq - sq) / (2 * a2) <= 1
        za, zb = z0 + (z1 - z0) * ta, z0 + (z1 - z0) * tb
        v = np.minimum(za, zb) if lowest else np.maximum(za, zb)
        v = np.where(inside, v, np.nan)
        return (slice(i0, i1 + 1), slice(j0, j1 + 1)), v

    def cone(self, seg, lowest):
        """T3 (90 deg, tip 0.1) along a flat move, or at the lower end of a plunge: the cone's surface over each cell."""
        x0, y0, z0, x1, y1, z1 = seg
        if abs(z1 - z0) > 1e-9:
            if (z1 < z0) == lowest:
                x0, y0, z0 = x1, y1, z1
            x1, y1, z1 = x0, y0, z0
        b = self.box(x0, y0, x1, y1, R20)
        if b is None:
            return None
        i0, i1, j0, j1 = b
        X = self.xs[i0:i1 + 1][:, None]
        Y = self.ys[j0:j1 + 1][None, :]
        dx, dy = x1 - x0, y1 - y0
        a2 = dx * dx + dy * dy
        t = np.zeros_like(X + Y) if a2 < 1e-14 else np.clip(((X - x0) * dx + (Y - y0) * dy) / a2, 0, 1)
        d = np.hypot(X - (x0 + t * dx), Y - (y0 + t * dy))
        h = np.maximum(0.0, d - PC.T3_TIP_R)
        v = z0 + h if lowest else z0 - h
        v = np.where(d <= R20, v, np.nan)
        return (slice(i0, i1 + 1), slice(j0, j1 + 1)), v


def model_seg(seg, side, off, W, T):
    """Machine move on one side, with the zero off by off = (dx, dy, dz), to the blank's frame. Side 1: x, y as they
    are, z = T + Z. Side 2 lies turned like a page: x = W - X, z = -Z (z counted up from the raw underside)."""
    dx, dy, dz = off
    x0, y0, z0, x1, y1, z1 = seg
    if side == 'top':
        return (x0 + dx, y0 + dy, T + z0 + dz, x1 + dx, y1 + dy, T + z1 + dz)
    return (W - (x0 + dx), y0 + dy, -(z0 + dz), W - (x1 + dx), y1 + dy, -(z1 + dz))


def run_side(B, prog, side, off, stats, snap=None, marks=None):
    """Cut one side's parsed program into the blank. side 'top' cuts U from above, 'bottom' cuts D from below."""
    lowest = side == 'top'
    if stats['deepest'] is None:
        stats['deepest'] = np.inf if lowest else -np.inf
    for (n, kind, tool, F, S, segs, txt) in prog['moves']:
        if marks is not None and n in marks:
            snap(marks[n])
        for seg in segs:
            if seg[0] is None:
                continue
            m = model_seg(seg, side, off, B.W, B.T)
            pure_lift = abs(seg[0] - seg[3]) < 1e-9 and abs(seg[1] - seg[4]) < 1e-9 and seg[5] > seg[2]
            if kind == 'G0' and not pure_lift:
                # clearance: the bit's tip against the wood within its radius + 0.3
                r = B.sweep(m, R20 + 0.3, lowest)
                if r is not None:
                    sl, v = r
                    wood = (B.U[sl] - B.D[sl]) > 1e-6
                    if lowest:
                        c = np.where(wood & ~np.isnan(v), v - B.U[sl], np.inf)
                    else:
                        c = np.where(wood & ~np.isnan(v), B.D[sl] - v, np.inf)
                    cm = float(c.min()) if c.size else np.inf
                    if cm < stats['rapid_min'][0]:
                        stats['rapid_min'] = (cm, n, txt)
                    if cm < 0.3 - 1e-9:
                        stats['rapids_near'].append((n, round(cm, 3), txt))
            # the cut
            if tool == 3:
                r = B.cone(m, lowest)
            else:
                r = B.sweep(m, R20, lowest)
            if r is None:
                continue
            sl, v = r
            ok = ~np.isnan(v)
            if not ok.any():
                continue
            tipz = min(m[2], m[5]) if lowest else max(m[2], m[5])
            wood = (B.U[sl] - B.D[sl]) > 1e-6
            # shank and nut: wood standing above the flutes within the circle (+0.3 for T3), or under the nut
            if tool == 3:
                rs = B.sweep(m, R20 + 0.3, lowest)
            else:
                rs = (sl, v)
            if rs is not None:
                sl2, v2 = rs
                w2 = ((B.U[sl2] - B.D[sl2]) > 1e-6) & ~np.isnan(v2)
                if w2.any():
                    if lowest:
                        over = float(np.max(np.where(w2, B.U[sl2] - (v2 + FLUTE[tool]), -np.inf)))
                    else:
                        over = float(np.max(np.where(w2, (v2 - FLUTE[tool]) - B.D[sl2], -np.inf)))
                    if over > 1e-6:
                        stats['shank'].append((n, tool, round(over, 3)))
            near_nut = (tipz + STICK < B.T + 2.0) if lowest else (tipz - STICK > -2.0)
            if tool == 20 and near_nut:
                x, y = m[3], m[4]
                b = B.box(x, y, x, y, NUT_R + 0.5)
                if b is not None:
                    i0, i1, j0, j1 = b
                    sub = (slice(i0, i1 + 1, 4), slice(j0, j1 + 1, 4))
                    Xs = B.xs[sub[0]][:, None]; Ys = B.ys[sub[1]][None, :]
                    inn = np.hypot(Xs - x, Ys - y) <= NUT_R + 0.5
                    w3 = ((B.U[sub] - B.D[sub]) > 1e-6) & inn
                    if w3.any():
                        if lowest:
                            gap = float(np.min(np.where(w3, (tipz + STICK) - B.U[sub], np.inf)))
                        else:
                            gap = float(np.min(np.where(w3, B.D[sub] - (tipz - STICK), np.inf)))
                        stats['nut_gap'] = min(stats['nut_gap'], gap)
            if lowest:
                old = B.U[sl]
                new = np.where(ok, np.minimum(old, np.where(ok, v, np.inf)), old)
                removed = np.where(wood, np.clip(old - np.maximum(new, B.D[sl]), 0, None), 0.0)
                B.U[sl] = new
                stats['deepest'] = min(stats['deepest'], tipz)
            else:
                old = B.D[sl]
                new = np.where(ok, np.maximum(old, np.where(ok, v, -np.inf)), old)
                removed = np.where(wood, np.clip(np.minimum(new, B.U[sl]) - old, 0, None), 0.0)
                B.D[sl] = new
                stats['deepest'] = max(stats['deepest'], tipz)
            vol = float(removed.sum()) * B.px * B.px
            if vol > 1e-6:
                if kind == 'G0':
                    stats['rapid_cuts'].append((n, round(vol, 4), txt))
                L3 = math.dist(m[:3], m[3:])
                if L3 > 1e-6 and F and S:
                    load = vol / L3 * F / S
                    if load > stats['load'][0]:
                        stats['load'] = (load, n, txt)
                    if load > LOAD_CAP:
                        stats['overload'].append((n, round(load, 3)))
    return stats


def new_stats():
    return dict(rapid_min=(np.inf, None, ''), rapids_near=[], rapid_cuts=[], shank=[], nut_gap=np.inf,
                nut_seen=set(), load=(0.0, None, ''), overload=[], deepest=None)


# ------------------------------------------------------------------------------------------------ the parts
def stl_tris(path):
    import struct
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('x', '<u2')]))
    return a['v'].astype(float)


def targets(B, caps, T1):
    """The STEP's top and underside over each cell (NaN off the caps), each cap placed with its face at T1."""
    top = np.full(B.U.shape, np.nan)
    bot = np.full(B.U.shape, np.nan)
    tris = {PC.CAP_T: stl_tris(os.path.join(PC.STEP_DIR, 'pad_cap.stl')),
            PC.CAP_T_CENTRE: stl_tris(os.path.join(PC.STEP_DIR, 'pad_cap_centre.stl'))}
    for c in caps:
        V = tris[c['t']].copy()
        V[:, :, 0] += c['x']
        V[:, :, 1] += c['y']
        V[:, :, 2] += T1 - c['t']
        for tri in V:
            (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = tri
            det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(det) < 1e-12:
                continue
            b = B.box(min(x0, x1, x2), min(y0, y1, y2), max(x0, x1, x2), max(y0, y1, y2), 0.0)
            if b is None:
                continue
            i0, i1, j0, j1 = b
            X, Y = np.meshgrid(B.xs[i0:i1 + 1], B.ys[j0:j1 + 1], indexing='ij')
            a = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / det
            bb = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / det
            cc = 1 - a - bb
            m = (a >= -1e-9) & (bb >= -1e-9) & (cc >= -1e-9)
            if not m.any():
                continue
            Z = a * z0 + bb * z1 + cc * z2
            t = top[i0:i1 + 1, j0:j1 + 1]
            u = bot[i0:i1 + 1, j0:j1 + 1]
            t[m] = np.fmax(t[m], Z[m])
            u[m] = np.fmin(u[m], Z[m])
    return top, bot


def analytic_top(r, T1):
    """The cap's face as designed (headband.py): flat, the 0.6 rim round from r 7.4, the countersink to 6.4."""
    z = np.full(r.shape, T1)
    rim = r > PC.CAP_D / 2 - PC.CAP_FILLET
    q = np.clip(r - (PC.CAP_D / 2 - PC.CAP_FILLET), 0, PC.CAP_FILLET)
    z = np.where(rim, T1 - PC.CAP_FILLET + np.sqrt(np.maximum(PC.CAP_FILLET ** 2 - q * q, 0)), z)
    csk = r < PC.CSK_D / 2
    z = np.where(csk, T1 - (PC.CSK_D / 2 - r), z)
    return z


def components(B, thick=0.02):
    """Label the wood: neighbouring columns are joined where their wood overlaps by more than thick."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    U, D = B.U, B.D
    has = (U - D) > thick
    idx = np.arange(U.size).reshape(U.shape)
    rows, cols = [], []
    ov = np.minimum(U[1:, :], U[:-1, :]) - np.maximum(D[1:, :], D[:-1, :])
    m = has[1:, :] & has[:-1, :] & (ov > thick)
    rows.append(idx[1:, :][m]); cols.append(idx[:-1, :][m])
    ov = np.minimum(U[:, 1:], U[:, :-1]) - np.maximum(D[:, 1:], D[:, :-1])
    m = has[:, 1:] & has[:, :-1] & (ov > thick)
    rows.append(idx[:, 1:][m]); cols.append(idx[:, :-1][m])
    r = np.concatenate(rows); c = np.concatenate(cols)
    g = coo_matrix((np.ones(len(r), np.int8), (r, c)), shape=(U.size, U.size))
    n, lab = connected_components(g, directed=False)
    lab = lab.reshape(U.shape)
    lab[~has] = -1
    return lab


def freedom(B, caps):
    """{'caps_free': [...], 'frame_joined': [...], 'loose': n}: which caps are their own piece of wood."""
    lab = components(B)
    frame = None
    for (i, j) in ((0, 0), (B.nx - 1, 0), (0, B.ny - 1), (B.nx - 1, B.ny - 1), (2, B.ny // 2), (B.nx - 3, B.ny // 2)):
        if lab[i, j] >= 0:
            frame = lab[i, j]
            break
    out = dict(free=[], joined=[], loose_mm2=0.0)
    seen = set([frame])
    for c in caps:
        i = int((c['x'] + 5.0) / B.px)
        j = int(c['y'] / B.px)
        k = lab[i, j]
        seen.add(k)
        if k == frame or k < 0:
            out['joined' if k == frame else 'free'].append(c['n'])
        else:
            out['free'].append(c['n'])
    other = (lab >= 0) & ~np.isin(lab, list(seen))
    out['loose_mm2'] = round(float(other.sum()) * B.px * B.px, 3)
    return out


# ------------------------------------------------------------------------------------------------ one whole run
def simulate(info, d, px, off_top=(0, 0, 0), off_bot=(0, 0, 0), want_snaps=True, dT=0.0):
    """dT: the blank this much thicker than built for (negative: thinner), the thickness off after side 1."""
    W, L, T = info['stock']
    caps = info['caps']
    B = Blank(W, L, T + dT, px)
    if info.get('region'):                  # the blank as another job left it (pad_caps.region_base), on this grid
        z = np.load(os.path.join(PC.HERE, info['region']['base']))
        k = int(round(float(z['px']) / px))
        U = np.repeat(np.repeat(z['U'], k, 0), k, 1)[:B.nx, :B.ny]
        D = np.repeat(np.repeat(z['D'], k, 0), k, 1)[:B.nx, :B.ny]
        assert U.shape == B.U.shape, (U.shape, B.U.shape)
        wood = (U - D) > 0.02
        B.U = np.where(wood, U + dT, 0.0)
        B.D = np.where(wood, D, 0.0)
    P1 = os.path.join(PC.HERE, info['programs'][0])
    P2 = os.path.join(PC.HERE, info['programs'][1])
    park1 = (W + 10, L + 10)
    m1, f1 = parse(P1, park1)
    m2, f2 = parse(P2, park1)
    st1 = run_side(B, dict(moves=m1, raw=None), 'top', off_top, new_stats())
    after_top = B.U.copy()
    lines2 = open(P2).read().splitlines()
    marks = {}
    for n, s in enumerate(lines2, 1):
        if s.startswith('(free level ') or s.startswith('(THE FREE CUT'):
            marks[n] = s
    marks_moves = {}
    move_lines = [mv[0] for mv in m2]
    for n, s in marks.items():
        nxt = next((k for k in move_lines if k > n), None)
        if nxt is not None:
            marks_moves[nxt] = s
    snaps = []

    def snap(label):
        if want_snaps or label.startswith('(free level %d of %d' % (len(info['bottom']['free_levels']), len(info['bottom']['free_levels']))):
            snaps.append((label[1:60], freedom(B, caps)))
    st2 = run_side(B, dict(moves=m2, raw=None), 'bottom', off_bot, new_stats(), snap, marks_moves)
    snaps.append(('end', freedom(B, caps)))
    return B, after_top, (st1, st2), (f1, f2), snaps


def travel(info, moves_list):
    W, L, T = info['stock']
    bad = []
    for moves in moves_list:
        for (n, kind, tool, F, S, segs, txt) in moves:
            for s in segs:
                for (x, y) in ((s[0], s[1]), (s[3], s[4])):
                    if x is None or not (-PC.FACE_X - 0.01 <= x <= W + PC.FACE_X + 0.01 and -PC.FACE_Y - 0.01 <= y <= L + PC.FACE_Y + 0.01):
                        if not (x == W + 10 and y == L + 10):
                            bad.append(n)
    return sorted(set(bad))[:10]


def compare(B, info):
    """The caps after both sides against the STEP and against the design's own formula."""
    caps = info['caps']
    T = info['stock'][2]
    T1 = T - PC.FACE_TOP
    top_t, bot_t = targets(B, caps, T1)
    X, Y = np.meshgrid(B.xs, B.ys, indexing='ij')
    res = dict(caps=[])
    worst = dict(over_top=0.0, over_bot=0.0, left_flat=0.0, left_rim=0.0, left_csk=0.0, left_bot=0.0, step_vs_formula=0.0)
    for c in caps:
        r = np.hypot(X - c['x'], Y - c['y'])
        part = (r >= PC.HOLE_D / 2 + 0.1) & (r <= PC.CAP_D / 2 - 0.1) & ~np.isnan(top_t)
        hole = r <= PC.HOLE_D / 2 - 0.1
        ring = (r >= PC.CAP_D / 2 + 0.1) & (r <= PC.CAP_D / 2 + 2.9)
        U, D = B.U[part], B.D[part]
        tU, tD = top_t[part], bot_t[part]
        rr = r[part]
        fU = analytic_top(rr, T1)
        over_t = float(np.max(tU - U))
        over_b = float(np.max(D - tD))
        left = U - tU
        flat = (rr > PC.CSK_D / 2 + 0.1) & (rr < PC.CAP_D / 2 - PC.CAP_FILLET - 0.1)
        rim = rr >= PC.CAP_D / 2 - PC.CAP_FILLET
        csk = rr <= PC.CSK_D / 2
        q_r, q_z = rr - (PC.CAP_D / 2 - PC.CAP_FILLET), U - (T1 - PC.CAP_FILLET)
        normal = np.where(q_z >= 0, np.hypot(q_r, q_z) - PC.CAP_FILLET, rr - PC.CAP_D / 2)
        e = dict(cap=c['n'], t=c['t'],
                 overcut_face=round(over_t, 4), overcut_underside=round(over_b, 4),
                 left_on_face=round(float(left[flat].max()), 4), left_on_rim=round(float(normal[rim].max()), 4), left_on_rim_vertical=round(float(left[rim].max()), 4),
                 left_in_csk=round(float(left[csk].max()), 4), left_underside=round(float(np.max(tD - D)), 4),
                 thickness=round(float(np.median((U - D)[flat])), 4),
                 csk_mouth_d=round(2 * float(rr[csk & (np.abs(U - T1) < 0.01)].min()) if np.any(csk & (np.abs(U - T1) < 0.01)) else 0, 3),
                 hole_through=bool(np.all((B.U[hole] - B.D[hole]) <= 1e-6)),
                 ring_through=bool(np.all((B.U[ring] - B.D[ring]) <= 1e-6)),
                 step_vs_formula=round(float(np.max(np.abs(tU - fU))), 4))
        res['caps'].append(e)
        worst['over_top'] = max(worst['over_top'], e['overcut_face'])
        worst['over_bot'] = max(worst['over_bot'], e['overcut_underside'])
        worst['left_flat'] = max(worst['left_flat'], e['left_on_face'])
        worst['left_rim'] = max(worst['left_rim'], e['left_on_rim'])
        worst['left_csk'] = max(worst['left_csk'], e['left_in_csk'])
        worst['left_bot'] = max(worst['left_bot'], e['left_underside'])
        worst['step_vs_formula'] = max(worst['step_vs_formula'], e['step_vs_formula'])
    res['worst'] = {k: round(v, 4) for k, v in worst.items()}
    return res, top_t


def audit(info, d):
    """Each side with its zero 0.5 off: X+, X-, Y+, Y-, Z 0.5 low (the Z0 touched off 0.5 under the face) and Z 0.5
    high (over it: a paper touch-off), and side 2 with the blank THICK_TOL off as well (review_124x86 finding 4)."""
    out = []
    T = info['stock'][2]
    T1 = T - PC.FACE_TOP
    cases = [('X+0.5', (0.5, 0, 0), 0.0), ('X-0.5', (-0.5, 0, 0), 0.0), ('Y+0.5', (0, 0.5, 0), 0.0),
             ('Y-0.5', (0, -0.5, 0), 0.0), ('Z 0.5 low', (0, 0, -0.5), 0.0), ('Z 0.5 high', (0, 0, 0.5), 0.0)]
    tol = PC.THICK_TOL
    extra = [('Z 0.5 low, blank %g thin' % tol, (0, 0, -0.5), -tol), ('blank %g thick' % tol, (0, 0, 0), tol),
             ('Z 0.5 high, blank %g thick' % tol, (0, 0, 0.5), tol)]
    for side in ('top', 'bottom'):
        for name, off, dT in cases + (extra if side == 'bottom' else []):
            B, _, (s1, s2), _, snaps = simulate(info, d, 0.1, off if side == 'top' else (0, 0, 0),
                                                 off if side == 'bottom' else (0, 0, 0), want_snaps=False, dT=dT)
            X, Y = np.meshgrid(B.xs, B.ys, indexing='ij')
            step, thin = 0.0, 0.0
            o = off if side == 'top' else (0, 0, 0)
            for c in info['caps']:
                r = np.hypot(X - (c['x'] + o[0]), Y - (c['y'] + o[1]))      # the cap where side 1 put it
                part = (r <= PC.CAP_D / 2 - 0.1) & (r >= PC.HOLE_D / 2 + 0.15)
                fU = analytic_top(r[part], T1 + dT + (o[2] if side == 'top' else 0))
                Uc, Dc = B.U[part], B.D[part]
                flat = (r[part] > PC.CSK_D / 2 + 0.1) & (r[part] < PC.CAP_D / 2 - PC.CAP_FILLET - 0.1)
                th = (Uc - Dc)[flat]
                thin = max(thin, c['t'] - float(np.median(th)))
                tlocal = float(np.median(Dc[flat]))
                bad = ((fU - Uc) > 0.05) | ((Dc - tlocal) > 0.05)
                if bad.any():
                    step = max(step, PC.CAP_D / 2 - float(r[part][bad].min()))
            last = [s for s in snaps if s[0] != 'end']
            end = snaps[-1][1]
            before_last = last[0][1] if last else None
            tape = max(0.0, -s1['deepest']) if side == 'top' else max(0.0, s2['deepest'] - (T1 + dT))
            rmin = min(s1['rapid_min'][0], s2['rapid_min'][0])
            shut = []                                   # a hole not open through at the end
            for c in info['caps']:
                h = np.hypot(X - (c['x'] + o[0]), Y - (c['y'] + o[1])) <= PC.HOLE_D / 2 - 0.15
                if np.any((B.U[h] - B.D[h]) > 1e-6):
                    shut.append(c['n'])
            e = dict(side=side, zero=name, blank_off=dT, rapid_least_clearance=round(rmin, 3), holes_shut=shut,
                     rapid_meets_wood=bool(rmin <= 0 or s1['rapid_cuts'] or s2['rapid_cuts']),
                     wall_step_round_a_cap=round(step, 3), caps_thinner_by=round(thin, 3),
                     caps_free_at_end=len(end['free']) == len(info['caps']), loose_mm2=end['loose_mm2'],
                     joined_before_last_level=(before_last is not None and len(before_last['joined']) == len(info['caps'])),
                     into_the_tape=round(tape, 3))
            out.append(e)
    return out


# ------------------------------------------------------------------------------------------------ the sheet
def corner_text(info, lay):
    """The sheet's text for the corner hex on a wide blank."""
    W, L, T = info['stock']
    bi, sk, mi = info['bottom'], lay['skim'], info['minutes']
    centre = [c['n'] for c in info['caps'] if c['t'] == PC.CAP_T_CENTRE][0]
    floors = sorted(set((p['floor'], p['levels']) for p in bi['pockets']))
    txt = [
        'HEADBAND PAD CAPS, six 4.3 + the 5.3 centre cap (%d)' % centre,
        'Blank %g x %g x %g: %g across X, %g along Y' % (W, L, T, W, L),
        'width %g to 0.1 (the page turn), length to 1,' % W,
        'thickness: side 2 is built for %.2f after side 1' % info['faced_after_top'],
        'Caps in a hex of %s rows along %s, front-left corner,' % (' + '.join(str(r) for r in lay['rows']), lay['rows_along']),
        'every cap 20 from its neighbours',
        '',
        'Side 1: %.1f min + 3 tool loads (T20, T3, T20)' % mi['top'],
        'Side 2: %.1f min + 1 tool load (T20)' % mi['bottom'],
        '  (facing all round the caps instead: %.1f min)' % mi['bottom_if_faced_round_the_caps'],
        '',
        'XY0: front-left corner of the blank as it lies',
        'Z0: the raw face that is up, touch off at the red ring:',
        '  side 1 X%.1f Y%.1f, side 2 X%.1f Y%.1f (raw, never cut)' % (tuple(lay['touch_top']) + tuple(sk['touch'])),
        'Turn for side 2 like a page: left and right swap,',
        'the front stays at the front: the caps go front-right',
        '',
        'CLAMP ZONES (green: top under Z+9, blue: under Z%+g):' % -PC.CLAMP_LOW,
    ]
    for z in lay['zones_top'] + sk['zones']:
        x0, x1, y0, y1 = z['rect']
        txt.append('  side %s %s: X%g-%g Y%g-%g, under Z%+g' % (z['side'][0], z['id'], x0, x1, y0, y1, z['top']))
    txt += [
        'Side 1 is faced all over: clamps beside the blank only.',
        'Side 2: clamps on the raw face, A and B.',
        'Tape under the whole blank both sides, no tabs.',
        'Orange band: within 6 mm of what is faced: side 1',
        'lower than %.1f over the bed, side 2 lower than %.1f.' % (T - PC.CLAMP_LOW, info['faced_after_top'] - PC.SKIM - PC.LOW_GAP),
    ] + bracket_lines(info) + [
        '',
        'red circle: the cap, 16; blue: its ring, 23.35;',
        'blue dots: the picks; grey: the wood after each side',
        '',
        'Side 2: skim %.1f round the caps to X%.1f Y%.1f,' % (PC.SKIM, sk['x0'], sk['y1']),
        'pocket each cap %.2f across: %s,' % (2 * PC.R_POCKET, ', '.join('Z%.2f in %d levels' % f for f in floors)),
        '%d picks, then frees every cap, %s up, last.' % (len(bi['picks']), ' / '.join('%g' % v for v in bi['free_levels'])),
    ]
    return txt


def bracket_lines(info):
    """The sheet's L-bracket lines: the spacer bars (brown, S) that set the corner (review_124x86 finding 2)."""
    sp = info['spacers']
    return ['NOT in the L-bracket corner: a %g mm spacer bar (S)' % PC.SPACER,
            'along each arm, under %.1f over the bed, the blank' % sp['height'],
            'pushed against both: its corner at bed X%g Y%g.' % PC.CORNER,
            'Bracket under %g with the bars, under %.1f or off' % (PC.BRACKET_MAX, sp['height']),
            'without them.']


def sheet(info, d, B, after_top, path):
    W, L, T = info['stock']
    caps = info['caps']
    lay = info.get('layout')                # the corner hex on a wide blank, else None
    S = 5.0
    M = 15.0 if lay is None else 26.0       # room round the blank in each panel: the clamp zones reach 20 out
    pad = 50
    pw, ph = int((W + 2 * M) * S), int((L + 2 * M) * S)
    img = Image.new('RGB', (pad + 2 * pw + 40 + 560, max(ph + 2 * pad, 900)), 'white')
    dr = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15)
        big = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 19)
    except Exception:
        font = big = ImageFont.load_default()

    bars = info['spacers']['rects']

    def panel(ox, title, hmap, lo, hi, mirror, touch=None, zones=(), skim=None, picks=()):
        oy = pad + ph - M * S

        def P(x, y):
            return (ox + M * S + x * S, oy - y * S)
        dr.text((ox, pad - 40), title, fill='black', font=big)
        # keep-out band 6 mm round the blank, or round the part a corner side 2 faces
        if skim is None:
            bx0, bx1, by0, by1 = -6, W + 6, -6, L + 6
            fx0, fx1, fy0, fy1 = -PC.FACE_X - R20, W + PC.FACE_X + R20, -PC.FACE_Y - R20, L + PC.FACE_Y + R20
        else:
            bx0 = skim['x0'] if skim['wall_x'] else -6
            by1 = skim['y1'] if skim['wall_y'] else L + 6
            bx1, by0 = W + 6, -6
            fx0 = skim['x0'] if skim['wall_x'] else -PC.FACE_X - R20
            fy1 = skim['y1'] if skim['wall_y'] else L + PC.FACE_Y + R20
            fx1, fy0 = W + PC.FACE_X + R20, -PC.FACE_Y - R20
        dr.rectangle([P(bx0, by1), P(bx1, by0)], fill=(255, 236, 214))
        for z in zones:
            x0, x1, y0, y1 = z['rect']
            on = z['side'] == '2_BOTTOM'
            dr.rectangle([P(x0, y1), P(x1, y0)], fill=(214, 240, 214) if z['top'] > 0 else (190, 225, 245),
                         outline=(40, 130, 40), width=2)
        for x0, x1, y0, y1 in bars:                   # the spacer bars, on the bed by the bracket: the same both sides
            dr.rectangle([P(x0, y1), P(x1, y0)], fill=(205, 170, 125), outline=(120, 80, 40), width=2)
            dr.text(P((x0 + x1) / 2 - 2, (y0 + y1) / 2 + 2), 'S', fill=(90, 50, 20), font=font)
        dr.rectangle([P(fx0, fy1), P(fx1, fy0)], outline=(230, 140, 60))
        a = np.clip((hmap - lo) / max(hi - lo, 1e-6), 0, 1)
        g = (60 + 180 * a).astype(np.uint8)
        im = Image.fromarray(np.flipud(g.T), 'L').convert('RGB')
        if mirror:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        im = im.resize((int(W * S), int(L * S)), Image.NEAREST)
        img.paste(im, (int(P(0, L)[0]), int(P(0, L)[1])))
        dr.rectangle([P(0, L), P(W, 0)], outline='black', width=2)
        for z in zones:
            x0, x1, y0, y1 = z['rect']
            if z['side'] == '2_BOTTOM':                 # on the blank: over the wood map, hatched
                k = 0.0
                while k < (x1 - x0) + (y1 - y0):
                    a = (x0 + min(k, x1 - x0), y0 + max(0.0, k - (x1 - x0)))
                    b = (x0 + max(0.0, k - (y1 - y0)), y0 + min(k, y1 - y0))
                    dr.line([P(*a), P(*b)], fill=(60, 160, 60), width=1)
                    k += 4.0
                dr.rectangle([P(x0, y1), P(x1, y0)], outline=(40, 130, 40), width=3)
            dr.text(P((x0 + x1) / 2 - 2, (y0 + y1) / 2 + 2), z['id'], fill=(20, 100, 20), font=big)
        for c in caps:
            x = W - c['x'] if mirror else c['x']
            rings = ((PC.CAP_D / 2, (200, 30, 30)), (PC.SLOT_OUT, (60, 60, 200)))
            for rad, col in rings:
                dr.ellipse([P(x - rad, c['y'] + rad), P(x + rad, c['y'] - rad)], outline=col, width=2)
            dr.text(P(x + 9, c['y'] + 3), '%d' % c['n'], fill=(200, 30, 30), font=font)
        for k, p in enumerate(picks):
            dr.ellipse([P(p['x'] - 1.0, p['y'] + 1.0), P(p['x'] + 1.0, p['y'] - 1.0)], fill=(60, 60, 200))
        # zero and touch-off
        dr.ellipse([P(-1.5, 1.5), P(1.5, -1.5)], fill='red')
        dr.text(P(-14, -3), 'XY0', fill='red', font=font)
        tx, ty = touch if touch else (W / 2, caps[0]['y'])
        dr.ellipse([P(tx - 2, ty + 2), P(tx + 2, ty - 2)], outline='red', width=3)
        dr.text(P(0, -9), 'X ->   W %g' % W, fill='black', font=font)
        dr.text(P(W + (3 if lay is None else 21.5), L / 2), 'Y\n^\n\nL %g' % L, fill='black', font=font)
    if lay is None:
        panel(pad, 'SIDE 1, TOP: show face up', after_top, T - 6.5, T, False)
    else:
        panel(pad, 'SIDE 1, TOP: show face up', after_top, T - 6.5, T, False, touch=lay['touch_top'],
              zones=lay['zones_top'])
    vis = np.where(B.U - B.D > 1e-6, -B.D, np.nan)
    vis = np.nan_to_num(vis, nan=-T)
    if lay is None:
        panel(pad + pw + 40, 'SIDE 2, BOTTOM: turned like a page', vis, -T, 0, True)
    else:
        panel(pad + pw + 40, 'SIDE 2, BOTTOM: turned like a page', vis, -T, 0, True, touch=lay['skim']['touch'],
              zones=lay['skim']['zones'], skim=lay['skim'], picks=info['bottom']['picks'])
    x0 = pad + 2 * pw + 70
    bi = info['bottom']
    if lay is not None:
        txt = corner_text(info, lay)
    else:
        txt = [
            'HEADBAND PAD CAPS, %s' % ('the test cap' if info['job'] == 'test' else 'six 4.3 + the 5.3 centre cap'),
            'Blank %g x %g x %g, long side along Y' % (W, L, T),
            'width %g to 0.1 (the page turn), length to 1,' % W,
            'thickness: side 2 is built for %.2f after side 1' % info['faced_after_top'],
            '',
            'Side 1: %.1f min + 3 tool loads (T20, T3, T20)' % info['minutes']['top'],
            'Side 2: %.1f min + 1 tool load (T20)' % info['minutes']['bottom'],
            '',
            'XY0: front-left corner of the blank as it lies',
            'Z0: the raw face that is up, touch off at the red ring',
            'Turn for side 2 like a page: left and right swap,',
            'the front stays at the front',
            '',
            'Orange band: within 6 mm of the blank.',
            'Side 1: anything there lower than %.1f above the bed.' % (T - PC.CLAMP_LOW),
            'Side 2: lower than %.1f above the bed: the facing' % (min(c['t'] for c in caps) - PC.LOW_GAP),
            'runs past every face. Tape under the whole blank.',
            'Nothing on top of the blank, no tabs.',
            'Side 2 is tape only: no clamp fits.',
        ] + bracket_lines(info) + [
            '',
            'red circle: the cap, 16; blue: its ring, 23.35',
            'grey: the wood after each side, darker is deeper',
            '',
            'Side 2 faces %.2f%s,' % (bi['face'], ' in %d levels' % len(bi['face_levels']) if len(bi['face_levels']) > 1 else ''),
        ]
        if bi['pocket']:
            txt.append('the 4.3 caps 1.0 deeper to Y%.2f,' % bi['pocket']['y_edge'])
        txt += ['then frees every cap, %s up, last.' % ' / '.join('%g' % v for v in bi['free_levels'])]
    need = pad + 21 * len(txt) + 20
    if need > img.height:                       # the text runs past the panels: a taller sheet
        big_img = Image.new('RGB', (img.width, need), 'white')
        big_img.paste(img, (0, 0))
        img = big_img
        dr = ImageDraw.Draw(img)
    y = pad
    for s in txt:
        dr.text((x0, y), s, fill='black', font=font)
        y += 21
    img.save(path)


def main(d):
    d = os.path.abspath(d)
    js = [f for f in os.listdir(d) if f == os.path.basename(d).split('_')[0] + '.json']     # <job>.json, the build's own
    info = json.load(open(os.path.join(d, js[0])))
    PC.FACE_TOP = info.get('face_top', PC.FACE_TOP)     # a region job faces down to the other job's facing
    job = info['job']
    problems = []
    B, after_top, (s1, s2), (f1, f2), snaps = simulate(info, d, 0.05)
    cmp_, top_t = compare(B, info)
    W, L, T = info['stock']
    T1 = info['faced_after_top']
    for f in f1 + f2:
        problems.append(f)
    # Z1 rules beyond the text: travel
    m1, _ = parse(os.path.join(PC.HERE, info['programs'][0]), (W + 10, L + 10))
    m2, _ = parse(os.path.join(PC.HERE, info['programs'][1]), (W + 10, L + 10))
    tv = travel(info, [m1, m2])
    if tv:
        problems.append('travel: moves off the blank and its facing margin at lines %s' % tv)
    for k, s in (('side 1', s1), ('side 2', s2)):
        if s['rapids_near']:
            problems.append('%s: %d rapids within 0.3 of the wood, first %s' % (k, len(s['rapids_near']), s['rapids_near'][:3]))
        if s['rapid_cuts']:
            problems.append('%s: rapids that cut, %s' % (k, s['rapid_cuts'][:3]))
        if s['shank']:
            problems.append('%s: wood above a bit flutes, %s' % (k, s['shank'][:3]))
        if s['overload']:
            problems.append('%s: %d moves over %.1f mm3 a turn, first %s' % (k, len(s['overload']), LOAD_CAP, s['overload'][:3]))
        if s['nut_gap'] < 1.0:
            problems.append('%s: the collet nut within %.2f of the wood' % (k, s['nut_gap']))
    if s1['deepest'] < 0.3:
        problems.append('side 1 cuts within 0.3 of the tape, %.2f' % s1['deepest'])
    if s2['deepest'] > T1 - 0.3:
        problems.append('side 2 cuts within 0.3 of the tape')
    w = cmp_['worst']
    if w['over_top'] > OVER_TOL or w['over_bot'] > OVER_TOL:
        problems.append('overcut on a cap: face %.3f, underside %.3f' % (w['over_top'], w['over_bot']))
    if w['left_flat'] > LEFT_FLAT or w['left_rim'] > LEFT_RIM or w['left_csk'] > LEFT_CSK or w['left_bot'] > LEFT_FLAT:
        problems.append('wood left on a cap: face %.3f, rim %.3f, countersink %.3f, underside %.3f' % (
            w['left_flat'], w['left_rim'], w['left_csk'], w['left_bot']))
    for e in cmp_['caps']:
        if not e['hole_through']:
            problems.append('cap %d: the hole is not open through' % e['cap'])
        if not e['ring_through']:
            problems.append('cap %d: wood left round its edge' % e['cap'])
        if abs(e['thickness'] - e['t']) > 0.01:
            problems.append('cap %d: %.3f thick, designed %.2f' % (e['cap'], e['thickness'], e['t']))
    # free only at the last cut
    n_lv = len(info['bottom']['free_levels'])
    fr = []
    for label, f in snaps:
        fr.append(dict(at=label, joined=f['joined'], free=f['free'], loose_mm2=f['loose_mm2']))
        if label != 'end' and len(f['joined']) != len(info['caps']):
            problems.append('caps %s free before the last level, at %s' % (f['free'], label))
    endf = snaps[-1][1]
    if len(endf['free']) != len(info['caps']):
        problems.append('caps %s still joined at the end' % endf['joined'])
    if endf['loose_mm2'] > 0.5:
        problems.append('loose waste at the end, %.1f mm2' % endf['loose_mm2'])
    au = audit(info, d)
    for e in au:
        if e['rapid_meets_wood']:
            problems.append('zero-off audit, %s side zero %s: a rapid meets wood' % (e['side'], e['zero']))
        if not e['caps_free_at_end'] or not e['joined_before_last_level'] or e['loose_mm2'] > 0.5:
            problems.append('zero-off audit, %s side zero %s: the caps do not free only at the last level' % (e['side'], e['zero']))
        if e['holes_shut']:
            problems.append('zero-off audit, %s side zero %s: holes not open through on caps %s' % (e['side'], e['zero'], e['holes_shut']))
    rep = dict(job=job, stock=info['stock'], faced_after_top=T1, grid=0.05, programs=info['programs'],
               minutes=info['minutes'], tool_loads=info['tool_loads'],
               caps_vs_step=cmp_,
               rapids=dict(side1_least_clearance=round(s1['rapid_min'][0], 3), side1_at_line=s1['rapid_min'][1],
                           side2_least_clearance=round(s2['rapid_min'][0], 3), side2_at_line=s2['rapid_min'][1],
                           within_0_3=len(s1['rapids_near']) + len(s2['rapids_near']),
                           that_cut=len(s1['rapid_cuts']) + len(s2['rapid_cuts']),
                           note='straight lifts are not counted; every other rapid is measured against the wood as it is'),
               load=dict(side1_max_mm3_a_turn=round(s1['load'][0], 3), side1_at=s1['load'][1],
                         side2_max_mm3_a_turn=round(s2['load'][0], 3), side2_at=s2['load'][1], cap=LOAD_CAP),
               shank=dict(side1=s1['shank'][:5], side2=s2['shank'][:5]),
               collet_nut_least_gap=dict(side1=round(s1['nut_gap'], 2), side2=round(s2['nut_gap'], 2)),
               deepest=dict(side1_from_the_raw_underside=round(s1['deepest'], 3),
                            side2_above_the_tape=round(T1 - s2['deepest'], 3)),
               freeing=fr, zero_off_audit=au,
               z1_text_rules=dict(faults=f1 + f2, travel_off=tv),
               problems=problems, ok=not problems)
    json.dump(rep, open(os.path.join(d, '%s_check.json' % job), 'w'), indent=1, default=str)
    sheet(info, d, B, after_top, os.path.join(d, '%s_sheet.png' % job))
    print('%s: %s' % (os.path.basename(d), 'OK' if not problems else '%d PROBLEMS' % len(problems)))
    for p in problems[:20]:
        print('  ' + p)
    print('  worst: %s' % cmp_['worst'])
    print('  rapids least clearance %.2f / %.2f, load max %.2f / %.2f' % (s1['rapid_min'][0], s2['rapid_min'][0], s1['load'][0], s2['load'][0]))
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
