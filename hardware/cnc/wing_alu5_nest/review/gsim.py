"""Review: own G-code parser and height-map simulator (independent of the builder's code).
Setup-2 frame: X -100..0 (long face at X0), Y 0..100, Z0 = top, plate bottom at -T.
Setup-1 files are mirrored X -> -X into this frame and cut the underside (bot map)."""
import re, math, numpy as np
H = 0.05
X0, Y0 = -103.0, -3.0
NX = NY = int(round(106 / H))
TAN15 = math.tan(math.radians(15))
TOOLS = {  # (R, profile(d) height above tip)
    1: (1.5875, lambda d: np.zeros_like(d)),
    4: (1.5875, lambda d: np.where(d <= 0.4, 0.0, 5.5)),        # 0.8 x 5.5 flute, 3.175 shank above
    3: (1.5875, lambda d: np.maximum(d - 0.0475, 0.0)),          # 90 deg, 1.54 cone
    2: (1.5875, lambda d: np.maximum(d - 0.15, 0.0) / TAN15),    # 30 deg, 0.3 tip
}
CUT_R = {1: 1.5875, 4: 0.4, 3: 1.5875, 2: 1.5875}
NUM = re.compile(r'([A-Z])([-+]?(?:\d+\.?\d*|\.\d+))')

def parse(path, mirror=False, dx=0.0, dy=0.0, dz=0.0):
    """Yield moves: dict(g, tool, F, p0, p1 (x,y,z), pts (N,3) linearised, line, lineno, comment)."""
    tool, F, g = None, None, None
    pos = [None, None, None]
    comment = ''
    for n, raw in enumerate(open(path), 1):
        s = raw.strip()
        if not s:
            continue
        if s.startswith('('):
            comment = s
            continue
        m = re.match(r'T(\d+)M6', s)
        if m:
            tool = int(m.group(1)); continue
        if s.startswith('G28'):
            yield dict(g='G28', tool=tool, line=s, n=n); continue
        if 'G91' in s:
            raise SystemExit('G91 in ' + path)
        w = dict(NUM.findall(s))
        if 'G' in w and w['G'] in ('0', '1', '2', '3'):
            g = int(w['G'])
        elif not any(k in w for k in 'XYZ'):
            continue
        if 'F' in w:
            F = float(w['F'])
        tgt = [float(w['X']) + dx if 'X' in w else pos[0], float(w['Y']) + dy if 'Y' in w else pos[1],
               float(w['Z']) + dz if 'Z' in w else pos[2]]
        p0 = list(pos)
        if g in (2, 3):
            cx, cy = p0[0] + float(w.get('I', 0)), p0[1] + float(w.get('J', 0))
            r0 = math.hypot(p0[0] - cx, p0[1] - cy); r1 = math.hypot(tgt[0] - cx, tgt[1] - cy)
            a0 = math.atan2(p0[1] - cy, p0[0] - cx); a1 = math.atan2(tgt[1] - cy, tgt[0] - cx)
            if g == 3:
                da = (a1 - a0) % (2 * math.pi)
                if da < 1e-9: da = 2 * math.pi
            else:
                da = -((a0 - a1) % (2 * math.pi))
                if da > -1e-9: da = -2 * math.pi
            rr = max(r0, 1e-6)
            step = 2 * math.acos(max(-1, 1 - 0.002 / rr)) if rr > 0.002 else math.pi / 8
            nseg = max(2, int(abs(da) / max(step, 1e-3)) + 1, int(abs(tgt[2] - p0[2]) / 0.02) + 1)
            t = np.linspace(0, 1, nseg + 1)
            ang = a0 + da * t; rad = r0 + (r1 - r0) * t
            pts = np.c_[cx + rad * np.cos(ang), cy + rad * np.sin(ang), p0[2] + (tgt[2] - p0[2]) * t]
            radius_err = abs(r0 - r1)
        else:
            if None in p0:
                pos = tgt; continue
            pts = np.array([p0, tgt], float); radius_err = 0.0
        if mirror:
            pts = pts * np.array([-1, 1, 1])
        yield dict(g=g, tool=tool, F=F, pts=pts, line=s, n=n, comment=comment, rerr=radius_err)
        pos = tgt

def blank(W=100, L=100, T=5.0, NXc=32, NYc=76):
    X = X0 + (np.arange(NX) + 0.5) * H
    Y = Y0 + (np.arange(NY) + 0.5) * H
    XX, YY = np.meshgrid(X, Y, indexing='ij')
    # setup-2 frame: long face X=0, plate X -W..0; notch at the front LEFT: X -W..-W+NXc, Y 0..NYc
    metal = (XX >= -W) & (XX <= 0) & (YY >= 0) & (YY <= L) & ~((XX < -W + NXc) & (YY < NYc))
    return XX, YY, metal

class Sim:
    def __init__(self, T=5.0, metal=None):
        self.T = T
        self.top = np.where(metal, 0.0, -50.0).astype(np.float64)
        self.bot = np.where(metal, -T, -50.0).astype(np.float64)
        self.metal = metal

    def surf(self, under):
        # current material surface the cutter meets, in the moving frame's z
        if under:   # setup 1: tool frame z1 = -T - z2 ; material top seen from below is bot (z2) -> z1 = -T - bot
            return np.where(self.metal, -self.T - self.bot, -50.0)
        return self.top

    def stamp(self, pts, tool, under=False, record=None):
        """Sweep the polyline pts (N,3). Returns (max interference before cutting, removed area, removed vol)."""
        R, prof = TOOLS[tool]
        inter, area, vol = -1e9, 0.0, 0.0
        for a, b in zip(pts[:-1], pts[1:]):
            dzs = abs(b[2] - a[2])
            k = max(1, int(dzs / 0.02) + 1)
            for q in range(k):
                pa = a + (b - a) * (q / k); pb = a + (b - a) * ((q + 1) / k)
                i0 = max(int((min(pa[0], pb[0]) - R - X0) / H) - 1, 0); i1 = min(int((max(pa[0], pb[0]) + R - X0) / H) + 2, NX)
                j0 = max(int((min(pa[1], pb[1]) - R - Y0) / H) - 1, 0); j1 = min(int((max(pa[1], pb[1]) + R - Y0) / H) + 2, NY)
                if i0 >= i1 or j0 >= j1:
                    continue
                xs = X0 + (np.arange(i0, i1) + 0.5) * H; ys = Y0 + (np.arange(j0, j1) + 0.5) * H
                Xg, Yg = np.meshgrid(xs, ys, indexing='ij')
                vx, vy = pb[0] - pa[0], pb[1] - pa[1]
                L2 = vx * vx + vy * vy
                t = np.clip(((Xg - pa[0]) * vx + (Yg - pa[1]) * vy) / L2, 0, 1) if L2 > 1e-12 else np.zeros_like(Xg)
                d = np.hypot(Xg - pa[0] - t * vx, Yg - pa[1] - t * vy)
                zc = np.minimum(pa[2], pb[2])
                ht = np.where(d <= R, zc + prof(d), np.inf)
                sl = (slice(i0, i1), slice(j0, j1))
                if under:
                    cur = np.where(self.metal[sl], -self.T - self.bot[sl], -50.0)
                    diff = cur - ht
                    inter = max(inter, float(diff.max()))
                    newbot = -self.T - ht
                    m = (newbot > self.bot[sl]) & self.metal[sl]
                    if m.any():
                        area += m.sum() * H * H
                        self.bot[sl] = np.where(m, np.minimum(newbot, 50), self.bot[sl])
                else:
                    cur = self.top[sl]
                    mat = cur > self.bot[sl] + 1e-6
                    diff = np.where(mat, cur - ht, -1e9)
                    inter = max(inter, float(diff.max()))
                    m = ht < cur
                    if m.any():
                        rem = np.where(m & mat, np.minimum(cur, cur) - np.maximum(ht, self.bot[sl]), 0)
                        vol += float(np.clip(rem, 0, None).sum()) * H * H
                        area += float((m & mat & (cur - ht > 0.02)).sum()) * H * H
                        self.top[sl] = np.where(m, ht, cur)
        return inter, area, vol

    def thick(self):
        return np.clip(self.top - self.bot, 0, None) * self.metal
