"""Review simulator (independent of the builder's mount_check.py): parse a posted .cnc and sweep a flat
3.175 end mill through a height map, recording per-move what metal each move meets."""
import math, re, sys, numpy as np

R = 3.175 / 2

def parse(path):
    """Moves as dicts: kind G0/G1/arc pieces, from, to, feed, line no. Arcs (G2/G3, I J incremental) are split
    into straight pieces with chord error < 0.0005; an arc whose end equals its start is a FULL circle."""
    pos = dict(X=0.0, Y=0.0, Z=None); mode = None; F = None
    moves = []; tool = None; spindle = 0; started = False
    for ln, raw in enumerate(open(path), 1):
        s = re.sub(r'\(.*?\)', '', raw).strip()
        if not s:
            continue
        words = dict((m[0], float(m[1:])) for m in re.findall(r'[A-Z]-?[0-9.]+', s))
        gs = [int(float(g)) for g in re.findall(r'G(\d+(?:\.\d+)?)', s)]
        for g in gs:
            if g in (0, 1, 2, 3): mode = g
            if g == 28: moves.append(dict(kind='G28', line=ln))
        if 'T' in words and 'M6' in s.replace(' ', ''):
            tool = int(words['T']); moves.append(dict(kind='TC', tool=tool, line=ln))
        if re.search(r'\bM3\b', s): spindle = words.get('S', spindle)
        if 'F' in words: F = words['F']
        if not any(k in words for k in 'XYZ'):
            continue
        new = dict(pos)
        for k in 'XYZ':
            if k in words: new[k] = words[k]
        if pos['Z'] is None:
            pos = new; moves.append(dict(kind='first', to=(new['X'], new['Y'], new['Z']), line=ln, tool=tool)); continue
        a = (pos['X'], pos['Y'], pos['Z']); b = (new['X'], new['Y'], new['Z'])
        if mode in (0, 1):
            moves.append(dict(kind='G%d' % mode, a=a, b=b, F=F, line=ln, tool=tool, S=spindle))
        else:
            cx, cy = a[0] + words.get('I', 0.0), a[1] + words.get('J', 0.0)
            r0 = math.hypot(a[0] - cx, a[1] - cy); r1 = math.hypot(b[0] - cx, b[1] - cy)
            a0 = math.atan2(a[1] - cy, a[0] - cx); a1 = math.atan2(b[1] - cy, b[0] - cx)
            ccw = mode == 3
            sw = (a1 - a0) % (2 * math.pi) if ccw else -((a0 - a1) % (2 * math.pi))
            if abs(b[0] - a[0]) < 1e-4 and abs(b[1] - a[1]) < 1e-4:
                sw = 2 * math.pi if ccw else -2 * math.pi
            n = max(4, int(math.ceil(abs(sw) / (2 * math.acos(max(-1, 1 - 0.0005 / max(r0, 1e-6)))))))
            prev = a
            for k in range(1, n + 1):
                t = k / n; ang = a0 + sw * t; rr = r0 + (r1 - r0) * t
                p = (cx + rr * math.cos(ang), cy + rr * math.sin(ang), a[2] + (b[2] - a[2]) * t)
                moves.append(dict(kind='G%d' % mode, a=prev, b=p, F=F, line=ln, tool=tool, S=spindle, arc_r=r0, arc_err=abs(r1 - r0)))
                prev = p
        pos = new
    return moves


class Stock:
    def __init__(self, sx, sy, top=0.0, bottom=-10.0, g=0.025, margin=3.0):
        self.g = g; self.x0 = -margin; self.y0 = -margin
        self.nx = int(round((sx + 2 * margin) / g)) + 1; self.ny = int(round((sy + 2 * margin) / g)) + 1
        self.xs = self.x0 + g * np.arange(self.nx); self.ys = self.y0 + g * np.arange(self.ny)
        X, Y = np.meshgrid(self.xs, self.ys)
        inside = (X >= 0) & (X <= sx) & (Y >= 0) & (Y <= sy)
        self.h = np.where(inside, top, bottom - 50).astype(np.float64)   # outside the blank: nothing
        self.sx, self.sy, self.top, self.bottom = sx, sy, top, bottom

    def sweep(self, a, b, r=R):
        """Cut a flat cutter of radius r moving straight a->b. Returns (removed volume, max axial depth met,
        bbox of cut). Exact for linear Z: the lowest point of the move over a cell is at one end of the
        interval of the move during which the cell is under the cutter."""
        g = self.g
        x_lo, x_hi = min(a[0], b[0]) - r, max(a[0], b[0]) + r
        y_lo, y_hi = min(a[1], b[1]) - r, max(a[1], b[1]) + r
        i0 = max(0, int(math.floor((x_lo - self.x0) / g))); i1 = min(self.nx, int(math.ceil((x_hi - self.x0) / g)) + 1)
        j0 = max(0, int(math.floor((y_lo - self.y0) / g))); j1 = min(self.ny, int(math.ceil((y_hi - self.y0) / g)) + 1)
        if i0 >= i1 or j0 >= j1:
            self.dmin = 9.0
            return 0.0, 0.0
        X = self.xs[i0:i1][None, :]; Y = self.ys[j0:j1][:, None]
        dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
        if L2 < 1e-12:
            d2 = (X - a[0]) ** 2 + (Y - a[1]) ** 2
            zc = np.where(d2 <= r * r, min(a[2], b[2]), np.inf)
        else:
            t = ((X - a[0]) * dx + (Y - a[1]) * dy) / L2
            px = a[0] + t * dx; py = a[1] + t * dy
            dp2 = (X - px) ** 2 + (Y - py) ** 2
            ok = dp2 <= r * r
            half = np.sqrt(np.maximum(r * r - dp2, 0) / L2)
            t0 = np.clip(t - half, 0, 1); t1 = np.clip(t + half, 0, 1)
            ok &= (t + half >= 0) & (t - half <= 1)
            z0 = a[2] + (b[2] - a[2]) * t0; z1 = a[2] + (b[2] - a[2]) * t1
            zc = np.where(ok, np.minimum(z0, z1), np.inf)
        H = self.h[j0:j1, i0:i1]
        cut = zc < H
        if not cut.any():
            self.dmin = 9.0
            return 0.0, 0.0
        dep = np.where(cut, H - zc, 0.0)
        vol = float(dep.sum() * g * g)
        mx = float(dep.max())
        self.h[j0:j1, i0:i1] = np.where(cut, zc, H)
        # nearest metal to the cutter's centreline (only cells cut more than 0.02 deep): radial engagement = r - dmin
        deep = dep > 0.02
        if deep.any():
            if L2 < 1e-12:
                dd = np.sqrt((X - a[0]) ** 2 + (Y - a[1]) ** 2)
            else:
                tc = np.clip(((X - a[0]) * dx + (Y - a[1]) * dy) / L2, 0, 1)
                dd = np.sqrt((X - a[0] - tc * dx) ** 2 + (Y - a[1] - tc * dy) ** 2)
            self.dmin = float(dd[deep].min())
        else:
            self.dmin = 9.0
        return vol, mx
