"""Independent reviewer's G-code parser and height-map simulator for wing_alu5 (written 2026-12-11 by the review,
not by the builder). Reads the posted .cnc only."""
import math, re
import numpy as np

TOOLS = {  # r: shank/max radius, rtip, tan_half (None = flat), flute: cutting length
    1: dict(r=1.5875, rtip=1.5875, tanh=None, flute=12.0, name='T1 3.175 flat'),
    3: dict(r=1.5875, rtip=1.5875 - 1.54, tanh=1.0, flute=1.54, name='T3 90deg chamfer'),
    2: dict(r=1.5875, rtip=0.15, tanh=math.tan(math.radians(15)), flute=(1.5875 - 0.15) / math.tan(math.radians(15)),
            name='T2 30deg V'),
}

WORD = re.compile(r'([A-Z])\s*(-?\d*\.?\d+)')


def parse(path):
    """Return list of moves: dict(kind G0/G1, p0, p1, f, tool, s, line, src). Arcs linearised (<=0.02 chord len)."""
    moves = []
    pos = [0.0, 0.0, 50.0]   # unknown start: treat as high
    known = [False, False, False]
    mode = None; f = None; tool = None; s = None
    events = []
    for ln, raw in enumerate(open(path), 1):
        line = re.sub(r'\(.*?\)', '', raw).strip().upper()
        if not line:
            continue
        words = WORD.findall(line)
        d = {}
        gs = []
        for k, v in words:
            if k == 'G':
                gs.append(float(v))
            elif k == 'M':
                if float(v) == 6:
                    events.append(('M6', ln, tool))
                    tool_change_pending = True
                d.setdefault('M', []).append(float(v))
            else:
                d[k] = float(v)
        if 'T' in d:
            tool = int(d['T'])
        if 'S' in d:
            s = d['S']
        if 'F' in d:
            f = d['F']
        for g in gs:
            if g in (0, 1, 2, 3):
                mode = int(g)
            elif g == 28:
                events.append(('G28', ln, tool)); mode = None
            elif g == 91:
                raise SystemExit('G91 at %s:%d' % (path, ln))
        if 'M' in d and 6 in d['M']:
            events[-1] = ('M6', ln, tool)
            moves.append(dict(kind='M6', line=ln, tool=tool))
            known = [True, True, False]
            continue
        if any(g == 28 for g in gs):
            continue
        if not any(k in d for k in 'XYZ'):
            continue
        tgt = [d.get('X', pos[0]), d.get('Y', pos[1]), d.get('Z', pos[2])]
        if mode in (0, 1):
            moves.append(dict(kind='G%d' % mode, p0=tuple(pos), p1=tuple(tgt), f=f, tool=tool, s=s, line=ln,
                              known=list(known)))
        elif mode in (2, 3):
            cx, cy = pos[0] + d.get('I', 0.0), pos[1] + d.get('J', 0.0)
            r0 = math.hypot(pos[0] - cx, pos[1] - cy)
            r1 = math.hypot(tgt[0] - cx, tgt[1] - cy)
            a0 = math.atan2(pos[1] - cy, pos[0] - cx)
            a1 = math.atan2(tgt[1] - cy, tgt[0] - cx)
            full = round(pos[0], 4) == round(tgt[0], 4) and round(pos[1], 4) == round(tgt[1], 4)
            if mode == 3:
                da = (a1 - a0) % (2 * math.pi)
                if full: da = 2 * math.pi
            else:
                da = -((a0 - a1) % (2 * math.pi))
                if full: da = -2 * math.pi
            n = max(4, int(abs(da) * max(r0, 1e-3) / 0.02) + 1)
            prev = tuple(pos)
            for i in range(1, n + 1):
                t = i / n
                a = a0 + da * t
                rr = r0 + (r1 - r0) * t
                q = (cx + rr * math.cos(a), cy + rr * math.sin(a), pos[2] + (tgt[2] - pos[2]) * t)
                moves.append(dict(kind='G1', p0=prev, p1=q, f=f, tool=tool, s=s, line=ln, arc=True,
                                  rerr=abs(r1 - r0), full=full, known=list(known)))
                prev = q
            tgt = list(prev)
        else:
            raise SystemExit('motion without mode %s:%d' % (path, ln))
        pos = tgt
        for i, k in enumerate('XYZ'):
            if k in d: known[i] = True
    return moves


class Sim:
    """Height map hi[x,y] of the material top, Z0 = stock top, floor at -T (tape below)."""
    def __init__(self, W, L, T, px=0.05, pad=4.0):
        self.px, self.pad = px, pad
        self.nx = int(round((W + 2 * pad) / px)); self.ny = int(round((L + 2 * pad) / px))
        self.x = -pad + (np.arange(self.nx) + 0.5) * px
        self.y = -pad + (np.arange(self.ny) + 0.5) * px
        X, Y = np.meshgrid(self.x, self.y, indexing='ij')
        self.inside = (X >= 0) & (X <= W) & (Y >= 0) & (Y <= L)
        self.hi = np.where(self.inside, 0.0, -1e9)
        self.T = T; self.W = W; self.L = L
        self.events = []

    def idx(self, x0, x1, y0, y1):
        i0 = max(0, int(math.floor((x0 + self.pad) / self.px))); i1 = min(self.nx, int(math.ceil((x1 + self.pad) / self.px)) + 1)
        j0 = max(0, int(math.floor((y0 + self.pad) / self.px))); j1 = min(self.ny, int(math.ceil((y1 + self.pad) / self.px)) + 1)
        return i0, i1, j0, j1

    def seg(self, p0, p1, tool, kind='G1', record=None):
        tl = TOOLS[tool]
        R = tl['r']
        L3 = math.dist(p0, p1)
        n = max(1, int(abs(p1[2] - p0[2]) / 0.02) + 1, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 2.0) + 1)
        out = dict(maxdepth=0.0, vol=0.0, rapid_in=0.0, shank=0.0, length=math.hypot(p1[0]-p0[0], p1[1]-p0[1]))
        for k in range(n):
            a = [p0[i] + (p1[i] - p0[i]) * k / n for i in range(3)]
            b = [p0[i] + (p1[i] - p0[i]) * (k + 1) / n for i in range(3)]
            i0, i1, j0, j1 = self.idx(min(a[0], b[0]) - R, max(a[0], b[0]) + R, min(a[1], b[1]) - R, max(a[1], b[1]) + R)
            if i0 >= i1 or j0 >= j1:
                continue
            X = self.x[i0:i1, None]; Y = self.y[None, j0:j1]
            dx, dy = b[0] - a[0], b[1] - a[1]
            dd = dx * dx + dy * dy
            if dd > 1e-12:
                t = np.clip(((X - a[0]) * dx + (Y - a[1]) * dy) / dd, 0, 1)
            else:
                t = np.zeros(np.broadcast(X, Y).shape)
            dist = np.hypot(X - (a[0] + t * dx), Y - (a[1] + t * dy))
            z = a[2] + t * (b[2] - a[2])
            if tl['tanh'] is None:
                surf = np.where(dist <= R, z, np.inf)
            else:
                surf = np.where(dist <= R, z + np.maximum(0, dist - tl['rtip']) / tl['tanh'], np.inf)
            # shank/flute top: everything within R above z+flute is shank
            h = self.hi[i0:i1, j0:j1]
            within = dist <= R
            if within.any():
                dep = (h - z)[within]
                out['maxdepth'] = max(out['maxdepth'], float(dep.max()))
                sh = (h - (z + tl['flute']))[within]
                out['shank'] = max(out['shank'], float(sh.max()))
                if kind == 'G0':
                    out['rapid_in'] = max(out['rapid_in'], float((h - surf)[within].max()))
            new = np.minimum(h, surf)
            out['vol'] += float((h - new)[np.isfinite(new) & (h > -1e8)].sum()) * self.px ** 2
            self.hi[i0:i1, j0:j1] = new
        return out


# ------------------------------------------------------------------ design raster ---------------------------------
_MESH = {}


def mesh(step):
    if step not in _MESH:
        from build123d import import_step
        s = import_step(step)
        v, t = s.tessellate(0.003, 0.05)
        V = np.array([(p.X, p.Y, p.Z) for p in v]); Tr = np.array(t)
        _MESH[step] = (V, Tr)
    return _MESH[step]


def raster(step, sim, rotk, tx, ty, mirror=False):
    """Top (max z) and bottom (min z) of the STEP over sim's grid. Part (x,y) -> rotate rotk*90 deg CCW -> + (tx,ty).
    NaN where no material."""
    V, Tr = mesh(step)
    P = V[:, :2].copy()
    if mirror:
        P[:, 0] = -P[:, 0]
    for _ in range(rotk % 4):
        P = np.c_[-P[:, 1], P[:, 0]]
    P = P + [tx, ty]
    top = np.full((sim.nx, sim.ny), -np.inf); bot = np.full((sim.nx, sim.ny), np.inf)
    for tri in Tr:
        a, b, c = P[tri]; za, zb, zc = V[tri, 2]
        det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-10:
            continue
        i0, i1, j0, j1 = sim.idx(min(a[0], b[0], c[0]), max(a[0], b[0], c[0]), min(a[1], b[1], c[1]), max(a[1], b[1], c[1]))
        if i0 >= i1 or j0 >= j1:
            continue
        X = sim.x[i0:i1, None]; Y = sim.y[None, j0:j1]
        l1 = ((b[0] - X) * (c[1] - Y) - (c[0] - X) * (b[1] - Y)) / det
        l2 = ((c[0] - X) * (a[1] - Y) - (a[0] - X) * (c[1] - Y)) / det
        l3 = 1 - l1 - l2
        m = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
        if not m.any():
            continue
        z = l1 * za + l2 * zb + l3 * zc
        tt = top[i0:i1, j0:j1]; bb = bot[i0:i1, j0:j1]
        top[i0:i1, j0:j1] = np.where(m, np.maximum(tt, z), tt)
        bot[i0:i1, j0:j1] = np.where(m, np.minimum(bb, z), bb)
    top[~np.isfinite(top)] = np.nan; bot[~np.isfinite(bot)] = np.nan
    return top, bot


def run(sim, moves, frame=None, log=None):
    """Simulate moves; returns per-move records."""
    recs = []
    for m in moves:
        if m['kind'] == 'M6':
            recs.append(dict(kind='M6', line=m['line'], tool=m['tool'])); continue
        p0, p1 = m['p0'], m['p1']
        r = sim.seg(p0, p1, m['tool'], m['kind'])
        r.update(kind=m['kind'], line=m['line'], tool=m['tool'], f=m['f'], s=m['s'], p0=p0, p1=p1, known=m.get('known'))
        recs.append(r)
    return recs
