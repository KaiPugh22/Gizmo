"""
Height-map simulation of the pendant inlay program on the 2 mm aluminium blank, for inlays_nc.py (feed by load) and
inlays_check.py (every check). README.md beside this file, "Checks", says what each number means.

The blank is one column of metal per grid cell, from `bot` to `top` (work Z). Every cutting move lowers `top` under
the tool's real shape: T1 a 3.175 flat end, T2 the 30 deg V with its 0.3 flat tip, the cone up to its 5.36 flute and
the 3.175 shank above. A cell is through where top <= bot. The program is read from its text by its own parser; arcs
are followed in chords of at most 0.0005 sagitta.

Not a program of its own: imported by inlays_nc.py and inlays_check.py.
"""
import math
import re

import numpy as np

R1 = 3.175 / 2
TIP_R, TAN15 = 0.15, math.tan(math.radians(15))
CONE_H = 5.36                       # T2's cone (the library's flute length): above it the 3.175 shank
TOOLS = {1: dict(kind='flat', r=R1, flute=12.0, flutes=1, d=3.175),
         2: dict(kind='v', r=R1, flute=CONE_H, flutes=1, d=3.175)}
STICK = 20.0                        # every bit sticks out 20 from the collet nut
NUT_R = 8.0                         # the collet nut, 16 across (fixture_check.py)
SAGITTA = 0.0005
DZ_FLAT = 0.01                      # a flat tool's ramp is cut in pieces this steep at most, each at its lower end
DZ_V = 0.002                        # the V's tapers too: each piece at its deeper end, so the 0.3 flat tip's real
                                    # envelope along a taper is followed, not the closest point alone
NUM = r'([-+]?(?:\d+\.?\d*|\.\d+))'


def parse(lines):
    """Moves: dicts with line (1-based), g, tool, s, f, p0, p1 (x, y, z) and for arcs c, ccw, full."""
    x = y = z = None
    mode, tool, rpm, feed = 0, None, 0.0, 0.0
    out = []
    for i, raw in enumerate(lines, 1):
        s = re.sub(r'\(.*?\)', '', raw).strip().upper()
        if not s:
            continue
        m = re.match(r'T(\d+)\s*M6', s)
        if m:
            tool = int(m.group(1))
            x = y = None
            z = 1e3                         # over the tool setter, high
            continue
        if re.match(r'G28\b', s):
            x = y = None
            z = 1e3
            continue
        m = re.search(r'\bS' + NUM, s)
        if m and 'M851' not in s and not re.search(r'\bG0?4\b', s):
            rpm = float(m.group(1))
        for g in re.findall(r'\bG(\d+)', s):
            if int(g) in (0, 1, 2, 3):
                mode = int(g)
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZIJF])' + NUM, s))
        if 'F' in w:
            feed = w['F']
        if not any(k in w for k in 'XYZ'):
            continue
        nx, ny, nz = w.get('X', x), w.get('Y', y), w.get('Z', z)
        mv = dict(line=i, g=mode, tool=tool, s=rpm, f=feed, p0=(x, y, z), p1=(nx, ny, nz))
        if mode in (2, 3):
            mv['c'] = (x + w.get('I', 0.0), y + w.get('J', 0.0))
            mv['ccw'] = mode == 3
            mv['full'] = abs(nx - x) < 1e-9 and abs(ny - y) < 1e-9
        out.append(mv)
        x, y, z = nx, ny, nz
    return out


def arc_geom(mv):
    (x0, y0, _), (x1, y1, _) = mv['p0'], mv['p1']
    cx, cy = mv['c']
    r = math.hypot(x0 - cx, y0 - cy)
    a0 = math.atan2(y0 - cy, x0 - cx)
    a1 = math.atan2(y1 - cy, x1 - cx)
    if mv['ccw']:
        sw = (a1 - a0) % (2 * math.pi)
        if mv['full'] or sw < 1e-12:
            sw = 2 * math.pi
    else:
        sw = -((a0 - a1) % (2 * math.pi))
        if mv['full'] or abs(sw) < 1e-12:
            sw = -2 * math.pi
    return cx, cy, r, a0, sw


def length(mv):
    (x0, y0, z0), (x1, y1, z1) = mv['p0'], mv['p1']
    if mv['g'] in (2, 3):
        _, _, r, _, sw = arc_geom(mv)
        return math.hypot(r * abs(sw), z1 - z0), r * abs(sw)
    xy = math.hypot(x1 - x0, y1 - y0)
    return math.hypot(xy, z1 - z0), xy


def pieces(mv):
    """The move as straight pieces (xa, ya, za, xb, yb, zb)."""
    (x0, y0, z0), (x1, y1, z1) = mv['p0'], mv['p1']
    flat = TOOLS.get(mv['tool'], TOOLS[1])['kind'] == 'flat'
    if mv['g'] in (2, 3):
        cx, cy, r, a0, sw = arc_geom(mv)
        dth = 2 * math.acos(max(-1.0, 1 - SAGITTA / max(r, 1e-6)))
        n = max(2, int(math.ceil(abs(sw) / dth)))
        n = max(n, int(math.ceil(abs(z1 - z0) / (DZ_FLAT if flat else DZ_V))))
        t = np.linspace(0, 1, n + 1)
        a = a0 + sw * t
        P = np.stack([cx + r * np.cos(a), cy + r * np.sin(a), z0 + (z1 - z0) * t], 1)
    else:
        n = max(1, int(math.ceil(abs(z1 - z0) / (DZ_FLAT if flat else DZ_V))))
        if not flat and math.hypot(x1 - x0, y1 - y0) < 1e-9:
            n = 1                                           # a plunge: one piece, at its bottom
        t = np.linspace(0, 1, n + 1)[:, None]
        P = np.array([x0, y0, z0]) + t * (np.array([x1, y1, z1]) - np.array([x0, y0, z0]))
    return np.concatenate([P[:-1], P[1:]], 1)


class Sheet:
    """The blank, W x L x T, its top at z_top in work Z (0 when the zero is right), shifted by dx, dy relative to the
    program (the zero set off). The grid covers the blank's front-left corner up to xmax, ymax."""

    def __init__(self, W, L, T, g=0.02, z_top=0.0, dx=0.0, dy=0.0, xmax=56.0, ymax=54.0):
        self.W, self.L, self.T, self.g = W, L, T, g
        self.x_lo, self.y_lo = -2.0, -2.0
        self.nx = int(round((xmax - self.x_lo) / g))
        self.ny = int(round((ymax - self.y_lo) / g))
        self.xs = self.x_lo + (np.arange(self.nx) + 0.5) * g
        self.ys = self.y_lo + (np.arange(self.ny) + 0.5) * g
        # program frame: the blank's corner sits at (-dx, -dy) when the zero is set dx, dy too far +X, +Y
        bx = (self.xs >= -dx) & (self.xs <= W - dx)
        by = (self.ys >= -dy) & (self.ys <= L - dy)
        self.blank = by[:, None] & bx[None, :]              # [iy, ix]
        self.top = np.where(self.blank, z_top, -1e3).astype(np.float64)
        self.bot = np.where(self.blank, z_top - T, -1e3).astype(np.float64)
        self.z_top = z_top

    def cells(self, xa, xb, ya, yb):
        i0 = max(int(math.floor((min(xa, xb) - self.x_lo) / self.g)), 0)
        i1 = min(int(math.ceil((max(xa, xb) - self.x_lo) / self.g)) + 1, self.nx)
        j0 = max(int(math.floor((min(ya, yb) - self.y_lo) / self.g)), 0)
        j1 = min(int(math.ceil((max(ya, yb) - self.y_lo) / self.g)) + 1, self.ny)
        return j0, j1, i0, i1

    def through(self):
        return self.blank & (self.top <= self.bot + 1e-9)


def surface(tool, r, z):
    """The tool's lower surface over a cell at r from its axis, tip at z: inf where the tool does not reach."""
    t = TOOLS[tool]
    if t['kind'] == 'flat':
        return np.where(r <= t['r'], z, np.inf)
    h = np.maximum(r - TIP_R, 0.0) / TAN15
    return np.where(r <= t['r'] + 1e-9, z + np.minimum(h, CONE_H), np.inf)


def apply(sh, tool, pc, cut=True):
    """One straight piece. Returns (volume removed mm3, deepest bite mm, least clearance mm over the metal)."""
    xa, ya, za, xb, yb, zb = pc
    t = TOOLS[tool]
    zmin = min(za, zb)
    zmat = sh.z_top
    if t['kind'] == 'flat':
        reach = t['r']
    else:
        reach = min(t['r'], TIP_R + max(zmat - zmin, 0.0) * TAN15)
    reach_c = t['r']                                       # for the clearance, the whole tool
    if zmin >= zmat + 3.0:
        return 0.0, 0.0, zmin - zmat
    m = reach_c + sh.g
    j0, j1, i0, i1 = sh.cells(min(xa, xb) - m, max(xa, xb) + m, min(ya, yb) - m, max(ya, yb) + m)
    if j1 <= j0 or i1 <= i0:
        return 0.0, 0.0, 99.0
    X = sh.xs[i0:i1][None, :]
    Y = sh.ys[j0:j1][:, None]
    dx, dy = xb - xa, yb - ya
    L2 = dx * dx + dy * dy
    if L2 < 1e-14:
        tt = np.zeros((j1 - j0, i1 - i0))
        zt = np.full(tt.shape, zmin)
    else:
        tt = np.clip(((X - xa) * dx + (Y - ya) * dy) / L2, 0, 1)
        zt = np.full(tt.shape, zmin)
    r = np.hypot(X - (xa + tt * dx), Y - (ya + tt * dy))
    s = surface(tool, r, zt)
    top = sh.top[j0:j1, i0:i1]
    bot = sh.bot[j0:j1, i0:i1]
    mat = top > bot + 1e-12
    clear = np.where(mat, s - top, np.inf)
    cl = float(clear.min()) if clear.size else 99.0
    if not cut:
        return 0.0, 0.0, cl
    new = np.minimum(top, s)
    rem = np.where(mat, np.clip(top - np.maximum(new, bot), 0, None), 0.0)
    vol = float(rem.sum()) * sh.g * sh.g
    bite = float(rem.max()) if rem.size else 0.0

    sh.top[j0:j1, i0:i1] = np.where(mat, new, top)
    return vol, bite, cl


def run(sh, moves, record=True):
    """Every move in order. Returns one record a move: removed volume, deepest bite, least clearance before it."""
    recs = []
    for mv in moves:
        if None in mv['p0'] or mv['tool'] is None:
            recs.append(dict(line=mv['line'], g=mv['g'], vol=0.0, bite=0.0, clear=99.0, skipped=True))
            continue
        vol = bite = 0.0
        cl = 99.0
        for pc in pieces(mv):
            v, b, c = apply(sh, mv['tool'], pc)
            vol += v
            bite = max(bite, b)
            cl = min(cl, c)
        if record:
            recs.append(dict(line=mv['line'], g=mv['g'], vol=vol, bite=bite, clear=cl))
    if record:
        for k, b in lead_bites(moves, sh.T, sh.z_top).items():
            recs[k]['bite_lead'] = b
    return recs


def lead_bites(moves, T, z_top=0.0, step=0.05):
    """For every T1 feed move, the deepest cut ahead of the cutter: at each point along the move (every step), the
    leading point R ahead along the path, and the column there that this pass takes: the floor every earlier T1 centre
    within R of it had left (or the sheet top), less the floor once this pass's own centres up to 2R further on have
    swept it, inside the sheet. Exact for a flat end following the same loop lap after
    lap, without the grid: a ramp lap reads its step, and the first lap past a seam where the last ramp ended reads the
    whole step (README, "Review fixes"). Returns {move index: bite}."""
    from scipy.spatial import cKDTree
    pts, zs, own, tan = [], [], [], []
    for k, mv in enumerate(moves):
        if mv['tool'] != 1 or mv['g'] == 0 or None in mv['p0'] or None in mv['p1']:
            continue
        if mv['g'] in (2, 3):
            cx, cy, r, a0, sw = arc_geom(mv)
            n = max(2, int(math.ceil(abs(sw) * r / step)))
            t = np.linspace(0, 1, n + 1)
            a = a0 + sw * t
            P = np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)
            d = np.sign(sw)
            tg = np.stack([-np.sin(a) * d, np.cos(a) * d], 1)
        else:
            L = math.hypot(mv['p1'][0] - mv['p0'][0], mv['p1'][1] - mv['p0'][1])
            n = max(1, int(math.ceil(L / step)))
            t = np.linspace(0, 1, n + 1)
            P = np.array(mv['p0'][:2]) + t[:, None] * (np.array(mv['p1'][:2]) - np.array(mv['p0'][:2]))
            u = (np.array(mv['p1'][:2]) - np.array(mv['p0'][:2])) / L if L > 1e-9 else np.zeros(2)
            tg = np.tile(u, (len(t), 1))
        z = mv['p0'][2] + t * (mv['p1'][2] - mv['p0'][2])
        pts.append(P)
        zs.append(z)
        own.append(np.full(len(t), k))
        tan.append(tg)
    if not pts:
        return {}
    P, Z, K, TG = np.concatenate(pts), np.concatenate(zs), np.concatenate(own), np.concatenate(tan)
    tree = cKDTree(P)
    lead = P + R1 * TG
    nbs = tree.query_ball_point(lead, R1 + 1e-6)
    m = int(math.ceil(2 * R1 / step)) + 2              # the pass's own centres that will still sweep the leading point
    out = {}
    for i, nb in enumerate(nbs):
        if Z[i] >= z_top or not TG[i].any():
            continue
        nb = np.asarray(nb, int)
        before = nb[nb < i]
        after = nb[nb <= i + m]
        f0 = min(z_top, float(Z[before].min())) if len(before) else z_top
        f1 = max(min(z_top, float(Z[after].min())) if len(after) else z_top, z_top - T)
        b = max(0.0, f0 - f1)
        k = int(K[i])
        out[k] = max(out.get(k, 0.0), b)
    return out


def peak_load(mv, rec):
    """mm3 a spindle turn where a T1 cut bites deepest ahead of the cutter: lead_bites' bite x the full width x the feed
    a turn (load_of averages a move's volume over its length). 0 where nothing is ahead of the cutter: a skim cuts at
    its side."""
    if mv['tool'] != 1 or mv['f'] <= 0 or mv['s'] <= 0:
        return 0.0
    return rec.get('bite_lead', 0.0) * TOOLS[1]['d'] * mv['f'] / mv['s']


def load_of(mv, rec):
    """mm3 a spindle turn, the chip per tooth as fed (F / S / flutes), and the chip at the cutting edge: on an arc
    the edge runs (r + R) / r faster than the centre (inside arcs), and a narrow cut thins the chip
    (2 sqrt(ae/D (1 - ae/D))), with ae estimated from the volume per mm and the bite."""
    L3, Lxy = length(mv)
    t = TOOLS[mv['tool']]
    if L3 < 1e-9 or mv['f'] <= 0 or mv['s'] <= 0:
        return 0.0, 0.0, 0.0, 0.0
    turns = L3 / mv['f'] * mv['s']
    load = rec['vol'] / turns
    fz = mv['f'] / mv['s'] / t['flutes']
    h, ae = fz, t['d']
    if t['kind'] == 'flat' and Lxy > 1e-6 and rec['bite'] > 1e-6:
        ae = min(t['d'], rec['vol'] / (Lxy * rec['bite']))
        k = ae / t['d']
        thin = 2 * math.sqrt(k * (1 - k)) if k < 0.5 else 1.0
        edge = 1.0
        if mv['g'] in (2, 3):
            _, _, r, _, _ = arc_geom(mv)
            edge = (r + t['r']) / max(r, 1e-6) if ae > t['r'] else 1.0
        h = fz * thin * edge
    return load, fz, h, ae


def chip_cap(tool, ae, caps):
    """The chip limit for a move: T1 cutting half its width or more against a thin skim (README, "Feeds")."""
    if tool == 2:
        return caps['T2']
    return caps['T1 full'] if ae >= TOOLS[1]['r'] else caps['T1 skim']
