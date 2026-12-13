"""Independent G-code parser + height-map simulator for the strip60 review. Written by the reviewer; shares no
code with strap_cross_v2_nc.py / nc_sim.py."""
import math, re
import numpy as np

R1 = 3.175 / 2
T3_TIP_R, T3_R, T3_FLUTE = 0.05, 3.175 / 2, 1.54
WORD = re.compile(r'([A-Z])\s*(-?\d*\.?\d+)')


def parse(path):
    """-> list of dict(i, line, kind G0/G1/G2/G3, p0, p1, F, S, tool, section, pts (discretised xyz))."""
    st = dict(x=None, y=None, z=None, mode=0, F=None, S=None, tool=None, sec='start')
    moves = []
    for i, raw in enumerate(open(path).read().splitlines(), 1):
        line = raw.strip()
        if line.startswith('('):
            st['sec'] = line.strip('()')[:70]
            continue
        code = re.sub(r'\(.*?\)', '', line).split(';')[0].upper()
        if not code:
            continue
        w = WORD.findall(code)
        d = {}
        gs = []
        for k, v in w:
            if k == 'G':
                gs.append(float(v))
            else:
                d[k] = float(v)
        for g in gs:
            if g in (0, 1, 2, 3):
                st['mode'] = int(g)
            if g in (28,):
                st['x'] = st['y'] = None  # home: lose track, treated as up
                st['z'] = 1e9
        if 'M' in d and d['M'] == 6 or re.search(r'T(\d+)\s*M6', code):
            m = re.search(r'T(\d+)', code)
            st['tool'] = int(m.group(1))
            continue
        if 'S' in d:
            st['S'] = d['S']
        if 'F' in d:
            st['F'] = d['F']
        if not any(k in d for k in 'XYZ'):
            continue
        if any(g in (28,) for g in gs):
            continue
        p0 = (st['x'], st['y'], st['z'])
        x = d.get('X', st['x']); y = d.get('Y', st['y']); z = d.get('Z', st['z'])
        kind = st['mode']
        mv = dict(i=i, line=line, kind=kind, p0=p0, p1=(x, y, z), F=st['F'], S=st['S'], tool=st['tool'], sec=st['sec'])
        if None not in p0 and None not in (x, y, z):
            if kind in (2, 3):
                cx, cy = p0[0] + d.get('I', 0.0), p0[1] + d.get('J', 0.0)
                r0 = math.hypot(p0[0] - cx, p0[1] - cy); r1 = math.hypot(x - cx, y - cy)
                mv['arc_r_err'] = abs(r0 - r1)
                a0 = math.atan2(p0[1] - cy, p0[0] - cx); a1 = math.atan2(y - cy, x - cx)
                if kind == 3:
                    while a1 <= a0 + 1e-12: a1 += 2 * math.pi
                else:
                    while a1 >= a0 - 1e-12: a1 -= 2 * math.pi
                L = abs(a1 - a0) * r0
                n = max(2, int(math.ceil(max(L, abs(z - p0[2])) / 0.025)) + 1)
                t = np.linspace(0, 1, n)
                a = a0 + (a1 - a0) * t
                r = r0 + (r1 - r0) * t
                mv['pts'] = np.c_[cx + r * np.cos(a), cy + r * np.sin(a), p0[2] + (z - p0[2]) * t]
                mv['len'] = L
            else:
                L = math.dist(p0, (x, y, z))
                n = max(2, int(math.ceil(L / 0.025)) + 1)
                t = np.linspace(0, 1, n)[:, None]
                mv['pts'] = np.array(p0) + (np.array((x, y, z)) - np.array(p0)) * t
                mv['len'] = L
        st['x'], st['y'], st['z'] = x, y, z
        moves.append(mv)
    return moves


class Sim:
    def __init__(self, W, L, px=0.05, T=2.0):
        self.W, self.L, self.px, self.T = W, L, px, T
        self.nx, self.ny = int(round(W / px)), int(round(L / px))
        self.surf = np.zeros((self.nx, self.ny))
        self.xs = (np.arange(self.nx) + 0.5) * px
        self.ys = (np.arange(self.ny) + 0.5) * px
        self.kern = {}

    def kernel(self, tool):
        if tool in self.kern:
            return self.kern[tool]
        R = R1 if tool == 1 else T3_R
        n = int(math.ceil(R / self.px)) + 1
        o = (np.arange(-n, n + 1)) * self.px
        X, Y = np.meshgrid(o, o, indexing='ij')
        r = np.hypot(X, Y)
        if tool == 1:
            h = np.where(r <= R, 0.0, np.inf)
        else:   # 90 deg V, tip dia 0.1, then the 3.175 shank
            h = np.where(r <= R, np.maximum(0.0, r - T3_TIP_R), np.inf)
        self.kern[tool] = (n, h)
        return n, h

    def stamp(self, x, y, z, tool):
        """cut; return removed volume (sum of depth*area) and max depth the tool sat below the existing surface."""
        n, h = self.kernel(tool)
        ix, iy = int(math.floor(x / self.px)), int(math.floor(y / self.px))
        # kernel centred at cell (ix,iy); small offset error <= half cell, fine for 0.05
        x0, x1, y0, y1 = ix - n, ix + n + 1, iy - n, iy + n + 1
        kx0, ky0 = max(0, -x0), max(0, -y0)
        kx1, ky1 = h.shape[0] - max(0, x1 - self.nx), h.shape[1] - max(0, y1 - self.ny)
        if kx1 <= kx0 or ky1 <= ky0:
            return 0.0, 0.0, None
        sx0, sy0 = max(0, x0), max(0, y0)
        S = self.surf[sx0:sx0 + kx1 - kx0, sy0:sy0 + ky1 - ky0]
        Z = z + h[kx0:kx1, ky0:ky1]
        Sc = np.maximum(S, -self.T)
        diff = Sc - np.maximum(Z, -self.T)
        m = diff > 1e-6
        if not m.any():
            return 0.0, 0.0, None
        rem = float(np.clip(diff, 0, None)[m].sum()) * self.px ** 2
        deep = float(diff[m].max())
        np.minimum(S, Z, out=S)
        return rem, deep, (sx0, sy0, m)


def run(moves, W, L, dx=0.0, dy=0.0, dz=0.0, px=0.05, T=2.0, per_move=None):
    """Program on strip W x L, program zero at strip (dx, dy); Z zero dz LOW (cuts dz deeper)."""
    sim = Sim(W, L, px, T)
    log = []
    for k, mv in enumerate(moves):
        if 'pts' not in mv or mv['tool'] is None:
            continue
        P = mv['pts'].copy()
        P[:, 0] += dx; P[:, 1] += dy; P[:, 2] -= dz
        if P[:, 2].min() > 0.01:
            continue
        rem_t, deep_t = 0.0, 0.0
        before = per_move(sim, k, mv, 'before') if per_move else None
        for x, y, z in P:
            if z > 0.01:
                continue
            r, dp, _ = sim.stamp(x, y, z, mv['tool'])
            rem_t += r; deep_t = max(deep_t, dp)
        if rem_t > 0:
            log.append(dict(k=k, i=mv['i'], kind=mv['kind'], tool=mv['tool'], F=mv['F'], removed=rem_t, deep=deep_t,
                            sec=mv['sec'], line=mv['line']))
        if per_move:
            per_move(sim, k, mv, 'after', before)
    return sim, log
