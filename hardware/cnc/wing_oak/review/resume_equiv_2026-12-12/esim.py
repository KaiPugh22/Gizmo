"""Independent reviewer's height-map simulator (exact swept flat end mill, exact convex min for V-bits).
Own G-code parser; machine frame of the side; 0.1 mm cells; map starts at 0 everywhere (block top = 0)."""
import math, re
import numpy as np

D = 0.1
PAD = 12.0
# tool: (radius, tip radius, k = 1/tan(half angle)); flat: k = 0
TOOLS = {20: (1.5875, 1.5875, 0.0), 1: (1.5875, 1.5875, 0.0), 12: (1.5, 1.5, 0.0), 9: (1.0, 1.0, 0.0),
         5: (0.5, 0.5, 0.0), 7: (0.75, 0.75, 0.0),
         2: (1.5875, 0.15, 1.0 / math.tan(math.radians(15))), 3: (1.5875, 0.05, 1.0 / math.tan(math.radians(45)))}
WRE = re.compile(r'([A-Z])([-+]?\d*\.?\d+)')


def code(s):
    return re.sub(r'\(.*?\)|;.*', '', s).strip().upper()


def parse(lines, dz=0.0, chord=0.05):
    """-> segs: list of (x0,y0,z0,x1,y1,z1,tool,rapid,line_idx,feed); events: list of (line_idx, kind, text).
    dz is subtracted from every Z word (a restart's shift undone). After M6 the position is unknown (XY None, Z high)."""
    segs, events = [], []
    x = y = None; z = 50.0
    mode = 0; tool = None; feed = None; unknown_plunges = []
    for i, raw in enumerate(lines):
        st = raw.strip()
        c = code(raw)
        if not c:
            if st.startswith('('):
                events.append((i, 'comment', st))
            continue
        ws = WRE.findall(c)
        gs = [int(float(v)) for k, v in ws if k == 'G']
        ms = [int(float(v)) for k, v in ws if k == 'M']
        w = {}
        for k, v in ws:
            if k not in w:
                w[k] = float(v)
        if 'T' in w and 6 in ms:
            tool = int(w['T']); events.append((i, 'M6', tool))
            x = y = None; z = 50.0
            continue
        if 28 in gs or 53 in gs:
            events.append((i, 'home', c)); x = y = None; z = 50.0
            continue
        for g in gs:
            if g in (0, 1, 2, 3):
                mode = g
            elif g in (17, 21, 54, 90, 94, 40, 49, 80):
                pass
            else:
                events.append((i, 'unknownG', g))
        if 'F' in w:
            feed = w['F']
        if not any(k in w for k in 'XYZ'):
            continue
        nx_, ny_ = w.get('X', x), w.get('Y', y)
        nz_ = (w['Z'] - dz) if 'Z' in w else z
        if x is None or y is None:
            if nz_ is not None and nz_ < 1.0 and (nx_ is None or ny_ is None or x is None):
                unknown_plunges.append(i)
            x, y, z = nx_, ny_, nz_
            continue
        if mode in (2, 3):
            cx, cy = x + w.get('I', 0.0), y + w.get('J', 0.0)
            r = math.hypot(x - cx, y - cy)
            a0 = math.atan2(y - cy, x - cx); a1 = math.atan2(ny_ - cy, nx_ - cx)
            if mode == 2:
                while a1 >= a0 - 1e-9: a1 -= 2 * math.pi
            else:
                while a1 <= a0 + 1e-9: a1 += 2 * math.pi
            if abs(nx_ - x) < 1e-6 and abs(ny_ - y) < 1e-6:
                a1 = a0 + (-2 * math.pi if mode == 2 else 2 * math.pi)
            n = max(2, int(math.ceil(abs(a1 - a0) * r / chord)))
            px, py, pz = x, y, z
            for k in range(1, n + 1):
                f = k / n
                if k == n:
                    qx, qy = nx_, ny_
                else:
                    qx, qy = cx + r * math.cos(a0 + (a1 - a0) * f), cy + r * math.sin(a0 + (a1 - a0) * f)
                qz = z + (nz_ - z) * f
                segs.append((px, py, pz, qx, qy, qz, tool, False, i, feed))
                px, py, pz = qx, qy, qz
        else:
            segs.append((x, y, z, nx_, ny_, nz_, tool, mode == 0, i, feed))
        x, y, z = nx_, ny_, nz_
    return segs, events, unknown_plunges


class Grid:
    def __init__(self, W, L, T):
        self.W, self.L, self.T = W, L, T
        self.x0, self.y0 = -PAD, -PAD
        self.nx, self.ny = int(round((W + 2 * PAD) / D)), int(round((L + 2 * PAD) / D))
        xs = self.x0 + (np.arange(self.nx) + 0.5) * D
        ys = self.y0 + (np.arange(self.ny) + 0.5) * D
        self.xs, self.ys = xs, ys
        self.inside = ((xs >= 0) & (xs <= W))[:, None] & ((ys >= 0) & (ys <= L))[None, :]

    def blank(self, v=0.0):
        return np.full((self.nx, self.ny), v)

    def sweep(self, s):
        """-> (slice tuple, swept lowest tool-tip height per cell (inf where not covered)) for one segment."""
        x0, y0, z0, x1, y1, z1, tool = s[:7]
        R, rt, k = TOOLS[tool]
        i0 = max(int(math.floor((min(x0, x1) - R - self.x0) / D)) - 1, 0)
        i1 = min(int(math.ceil((max(x0, x1) + R - self.x0) / D)) + 1, self.nx)
        j0 = max(int(math.floor((min(y0, y1) - R - self.y0) / D)) - 1, 0)
        j1 = min(int(math.ceil((max(y0, y1) + R - self.y0) / D)) + 1, self.ny)
        if i1 <= i0 or j1 <= j0:
            return None, None
        qx = self.xs[i0:i1][:, None]; qy = self.ys[j0:j1][None, :]
        dx, dy, dzz = x1 - x0, y1 - y0, z1 - z0
        px, py = x0 - qx, y0 - qy
        a = dx * dx + dy * dy
        c = px * px + py * py - R * R
        if a < 1e-14:
            cov = c <= 1e-12
            ta = np.zeros(cov.shape); tb = np.ones(cov.shape)
        else:
            b = 2 * (dx * px + dy * py)
            disc = b * b - 4 * a * c
            cov = disc >= 0
            sq = np.sqrt(np.maximum(disc, 0))
            ta_r = (-b - sq) / (2 * a); tb_r = (-b + sq) / (2 * a)
            cov &= (ta_r <= 1 + 1e-12) & (tb_r >= -1e-12)
            ta = np.clip(ta_r, 0, 1); tb = np.clip(tb_r, 0, 1)
        if k == 0.0:
            zz = np.minimum(z0 + dzz * ta, z0 + dzz * tb)
        else:
            # convex in t on [ta, tb]: golden-section search for min of z(t) + k*max(0, |q - p(t)| - rt)
            def f(t):
                ex = px + dx * t; ey = py + dy * t
                return z0 + dzz * t + k * np.maximum(0.0, np.sqrt(ex * ex + ey * ey) - rt)
            lo, hi = ta.copy(), tb.copy()
            g = (math.sqrt(5) - 1) / 2
            m1 = hi - g * (hi - lo); m2 = lo + g * (hi - lo)
            f1, f2 = f(m1), f(m2)
            for _ in range(48):
                left = f1 > f2                       # min in [m1, hi]
                lo = np.where(left, m1, lo); hi = np.where(left, hi, m2)
                nm1 = np.where(left, m2, hi - g * (hi - lo)); nm2 = np.where(left, lo + g * (hi - lo), m1)
                nf1 = np.where(left, f2, f(nm1)); nf2 = np.where(left, f(nm2), f1)
                m1, m2, f1, f2 = nm1, nm2, nf1, nf2
            zz = np.minimum(np.minimum(f(lo), f(hi)), np.minimum(f1, f2))
            zz = np.minimum(zz, np.minimum(f(ta), f(tb)))
        zz = np.where(cov, zz, np.inf)
        return (slice(i0, i1), slice(j0, j1)), zz
