"""Independent review simulator for hardware/cnc/wing_base (does not import base_nc.py).
Parses the posted .cnc (G0/G1/G2/G3, full circle when start==end as the controller reads it), sweeps T1 (flat 3.175)
and T2 (30 deg cone, 0.3 tip) over a 0.05 point-sampled height map, and records per-move removal, rapids in metal,
plunges, Z speeds and extents."""
import re, math, numpy as np

TOOLS = {1: dict(kind='flat', r=3.175 / 2, flute=12.0), 2: dict(kind='cone', r=1.6, tip=0.15, half=15.0, flute=5.4)}
NUM = re.compile(r'([A-Z])\s*([-+]?(?:\d+\.?\d*|\.\d+))')


def parse(path):
    moves, pos, mode, F, S, tool, sect = [], [None, None, None], None, None, 0, None, ''
    for ln, raw in enumerate(open(path), 1):
        s = raw.strip()
        if s.startswith('('):
            sect = s.strip('()')[:90]
            continue
        s = re.sub(r'\(.*?\)', '', s).upper()
        if not s:
            continue
        w = NUM.findall(s)
        d = {}
        gs = []
        for k, v in w:
            if k == 'G':
                gs.append(float(v))
            else:
                d.setdefault(k, float(v))
        if 'M' in d and int(d['M']) == 6 or re.search(r'T\d+\s*M6', s):
            tool = int(re.search(r'T(\d+)', s).group(1))
            pos = [None, None, None]          # after M6 the spindle is at the setter: unknown XY, Z unknown
            moves.append(dict(kind='TC', tool=tool, line=ln, sect=sect))
            continue
        if 'M' in d:
            if int(d['M']) == 3 and 'S' in d:
                S = d['S']
            continue
        if 'S' in d and not gs:
            S = d['S']
        for g in gs:
            if g in (0, 1, 2, 3):
                mode = int(g)
            if g == 28:
                moves.append(dict(kind='G28', line=ln)); mode = None
        if 'F' in d:
            F = d['F']
        if mode is None or not any(k in d for k in 'XYZ'):
            continue
        new = [d.get('X', pos[0]), d.get('Y', pos[1]), d.get('Z', pos[2])]
        mv = dict(kind='G%d' % mode, p0=list(pos), p1=new, F=F, S=S, tool=tool, line=ln, sect=sect)
        if mode in (2, 3):
            mv['I'], mv['J'] = d.get('I', 0.0), d.get('J', 0.0)
        moves.append(mv)
        pos = new
    return moves


def pieces(mv, ds=0.03, dz=0.01):
    """Linearize a move into (p0, p1) pieces in 3D."""
    p0, p1 = np.array(mv['p0'], float), np.array(mv['p1'], float)
    if mv['kind'] in ('G2', 'G3'):
        c = p0[:2] + [mv['I'], mv['J']]
        r = np.hypot(*(p0[:2] - c))
        a0 = math.atan2(p0[1] - c[1], p0[0] - c[0]); a1 = math.atan2(p1[1] - c[1], p1[0] - c[0])
        ccw = mv['kind'] == 'G3'
        same = abs(round(p0[0], 4) - round(p1[0], 4)) < 1e-9 and abs(round(p0[1], 4) - round(p1[1], 4)) < 1e-9
        if ccw:
            da = (a1 - a0) % (2 * math.pi)
        else:
            da = -((a0 - a1) % (2 * math.pi))
        if same:
            da = 2 * math.pi if ccw else -2 * math.pi
        L = abs(da) * r
        n = max(8, int(math.ceil(max(L / ds, abs(p1[2] - p0[2]) / dz))))
        t = np.linspace(0, 1, n + 1)
        ang = a0 + da * t
        P = np.c_[c[0] + r * np.cos(ang), c[1] + r * np.sin(ang), p0[2] + (p1[2] - p0[2]) * t]
        P[-1] = p1
        return P, L, r, da
    L = float(np.linalg.norm(p1 - p0))
    n = 1 if abs(p1[2] - p0[2]) < 1e-9 else max(1, int(math.ceil(abs(p1[2] - p0[2]) / dz)))
    if mv['kind'] == 'G0' and n == 1:
        n = max(1, int(L / 0.5))
    t = np.linspace(0, 1, n + 1)[:, None]
    return p0 + (p1 - p0) * t, L, None, None


class Map:
    def __init__(self, W, L, T, px=0.05, margin=8.0, jit=0.0137):
        self.W, self.L, self.T, self.px, self.m = W, L, T, px, margin
        self.nx, self.ny = int(round((W + 2 * margin) / px)), int(round((L + 2 * margin) / px))
        self.xs = -margin + jit + (np.arange(self.nx) + 0.5) * px
        self.ys = -margin + jit + (np.arange(self.ny) + 0.5) * px
        X, Y = np.meshgrid(self.xs, self.ys, indexing='ij')
        inside = (X >= 0) & (X <= W) & (Y >= 0) & (Y <= L)
        self.h = np.where(inside, 0.0, -1e9)
        self.blank = inside

    def window(self, a, b, r):
        lo = np.minimum(a, b) - r; hi = np.maximum(a, b) + r
        i0 = max(0, int(math.floor((lo[0] + self.m) / self.px - 1.5))); i1 = min(self.nx, int(math.ceil((hi[0] + self.m) / self.px + 0.5)) + 1)
        j0 = max(0, int(math.floor((lo[1] + self.m) / self.px - 1.5))); j1 = min(self.ny, int(math.ceil((hi[1] + self.m) / self.px + 0.5)) + 1)
        return i0, i1, j0, j1

    def dist(self, a, b, sl):
        i0, i1, j0, j1 = sl
        X = self.xs[i0:i1][:, None]; Y = self.ys[j0:j1][None, :]
        d = b - a; L2 = d @ d
        if L2 < 1e-12:
            return np.hypot(X - a[0], Y - a[1])
        t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / L2, 0, 1)
        return np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1])

    def sweep(self, a, b, z, tool, apply=True):
        """Tool bottom at z along a->b (XY). Returns removed volume (above -T), max depth of metal over z, cells hit."""
        r = tool['r']
        sl = self.window(a, b, r)
        i0, i1, j0, j1 = sl
        if i1 <= i0 or j1 <= j0:
            return 0.0, -1e9, 0
        D = self.dist(a, b, sl)
        if tool['kind'] == 'flat':
            surf = np.where(D <= r + 1e-9, z, np.inf)
        else:
            surf = np.where(D <= r, z + np.maximum(0, D - tool['tip']) / math.tan(math.radians(tool['half'])), np.inf)
        H = self.h[i0:i1, j0:j1]
        over = H - surf
        dep = float(over.max()) if np.isfinite(over).any() else -1e9
        newH = np.minimum(H, surf)
        rem = (np.maximum(H, -self.T) - np.maximum(newH, -self.T)).clip(0).sum() * self.px ** 2
        if apply:
            self.h[i0:i1, j0:j1] = newH
        return float(rem), dep, int((H > surf).sum())
