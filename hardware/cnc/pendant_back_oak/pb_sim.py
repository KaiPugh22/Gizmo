"""
Height-map simulation of the oak pendant back's two programs, for pb_nc.py (feeds by load) and pb_check.py (every
check). README.md beside this file, "Checks", says what each number means.

The blank is one column of wood per grid cell, from `bot` to `top` in the block frame: z_b = 0 is the face that is up
for side 2 (it lies on the bed for side 1), z_b = T the raw top of side 1. Side 1's cuts lower `top`; side 2's cuts,
turned over like a page (X -> W - X), raise `bot`. A cell is empty, cut through, where bot >= top.

Not a program of its own: imported by pb_nc.py and pb_check.py.
"""
import math
import re

import numpy as np

# T: cutter diameter, tip diameter, half angle (90 = flat), flute length, shank diameter. The Z1 library
# (~/.claude/skills/opencamlib-cam/carvera-z1/docs/handoff.md): T20 compression, T9 2.0 corn, T3 90 deg chamfer.
TOOLS = {20: (3.175, 3.175, 90.0, 17.0, 3.175),
         9: (2.0, 2.0, 90.0, 10.5, 3.175),
         3: (3.175, 0.1, 45.0, 1.54, 3.175)}
STICK = 20.0                # every bit sticks out 20 from the collet nut
NUT_R = 8.0                 # the collet nut, 16 across (fixture_check.py)


class Block:
    def __init__(self, W, L, T, px=0.05):
        self.W, self.L, self.T, self.px = W, L, T, px
        self.nx, self.ny = int(round(W / px)), int(round(L / px))
        self.xs = (np.arange(self.nx) + 0.5) * px
        self.ys = (np.arange(self.ny) + 0.5) * px
        self.top = np.full((self.nx, self.ny), T, np.float64)
        self.bot = np.zeros((self.nx, self.ny), np.float64)

    def copy(self):
        b = Block.__new__(Block)
        b.__dict__.update(self.__dict__)
        b.top, b.bot = self.top.copy(), self.bot.copy()
        return b

    def surface(self, side):
        """The wood's surface as that side sees it, in its own Z (Z0 = its raw face); NaN where cut through."""
        full = self.top > self.bot + 1e-6
        s = (self.top - self.T) if side == 1 else -self.bot
        return np.where(full, s, np.nan)


def parse(lines):
    """Moves of a program: dicts with line (0-based), g (0-3), tool, s (rpm), f, x0..z1, and for arcs the centre."""
    x = y = z = None
    mode, tool, rpm, feed = 0, None, 0.0, 0.0
    out = []
    for i, raw in enumerate(lines):
        s = re.sub(r"\(.*?\)", "", raw).strip().upper()
        if not s:
            continue
        m = re.match(r"T(\d+)\s*M6", s)
        if m:
            tool = int(m.group(1))
            x = y = None                    # after a tool change the spindle is over the setter: position unknown
            z = 1e3
            continue
        m = re.search(r"\bS(\d+)", s)
        if m and "M851" not in s and not re.search(r"\bG0?4\b", s):      # G4 S60 is a dwell, not a speed
            rpm = float(m.group(1))
        for g in re.findall(r"\bG(\d+)", s):
            if int(g) in (0, 1, 2, 3):
                mode = int(g)
        w = dict((k, float(v)) for k, v in re.findall(r"([XYZIJF])([-+]?\d*\.?\d+)", s))
        if "F" in w:
            feed = w["F"]
        if not any(k in w for k in "XYZ"):
            continue
        nx_, ny_, nz_ = w.get("X", x), w.get("Y", y), w.get("Z", z)
        mv = dict(line=i, g=mode, tool=tool, s=rpm, f=feed, x0=x, y0=y, z0=z, x1=nx_, y1=ny_, z1=nz_)
        if mode in (2, 3):
            mv["cx"], mv["cy"] = x + w.get("I", 0.0), y + w.get("J", 0.0)
        out.append(mv)
        x, y, z = nx_, ny_, nz_
    return out


def pieces(mv, step=0.25, ang=math.radians(8)):
    """A move as straight pieces (x0, y0, z0, x1, y1, z1); arcs broken into chords."""
    if mv["x0"] is None:
        return []
    if mv["g"] in (2, 3):
        cx, cy = mv["cx"], mv["cy"]
        r = math.hypot(mv["x0"] - cx, mv["y0"] - cy)
        a0 = math.atan2(mv["y0"] - cy, mv["x0"] - cx)
        a1 = math.atan2(mv["y1"] - cy, mv["x1"] - cx)
        if mv["g"] == 2:
            while a1 >= a0 - 1e-9:
                a1 -= 2 * math.pi
        else:
            while a1 <= a0 + 1e-9:
                a1 += 2 * math.pi
        n = max(2, int(math.ceil(max(abs(a1 - a0) * r / step, abs(a1 - a0) / ang))))
        pts = [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n),
                mv["z0"] + (mv["z1"] - mv["z0"]) * k / n) for k in range(n + 1)]
        return [pts[k] + pts[k + 1] for k in range(n)]
    return [(mv["x0"], mv["y0"], mv["z0"], mv["x1"], mv["y1"], mv["z1"])]


def length(mv):
    return sum(math.dist(p[:3], p[3:]) for p in pieces(mv))


class Cutter:
    """Cuts moves into a Block from one side."""

    def __init__(self, block, side, shift=(0.0, 0.0, 0.0)):
        self.b, self.side, self.shift = block, side, shift

    def to_block(self, x, y):
        x, y = x + self.shift[0], y + self.shift[1]
        return (x if self.side == 1 else self.b.W - x), y

    def window(self, xa, ya, xb, yb, r):
        b = self.b
        i0 = max(0, int(math.floor((min(xa, xb) - r) / b.px)))
        i1 = min(b.nx, int(math.ceil((max(xa, xb) + r) / b.px)) + 1)
        j0 = max(0, int(math.floor((min(ya, yb) - r) / b.px)))
        j1 = min(b.ny, int(math.ceil((max(ya, yb) + r) / b.px)) + 1)
        return i0, i1, j0, j1

    def envelope(self, piece, tool):
        """The lowest the tool's cutting surface gets over each cell of a window, in this side's Z; or None."""
        dia, tip, half, _fl, _sh = TOOLS[tool]
        r = dia / 2
        xa, ya = self.to_block(piece[0], piece[1])
        xb, yb = self.to_block(piece[3], piece[4])
        za, zb = piece[2] + self.shift[2], piece[5] + self.shift[2]
        i0, i1, j0, j1 = self.window(xa, ya, xb, yb, r)
        if i1 <= i0 or j1 <= j0:
            return None
        X = self.b.xs[i0:i1][:, None]
        Y = self.b.ys[j0:j1][None, :]
        dx, dy = xb - xa, yb - ya
        a = dx * dx + dy * dy
        if half >= 89.9:
            # flat end: over each cell, the part of the move with the cell inside the circle, and its lowest Z
            px, py = xa - X, ya - Y
            if a < 1e-12:
                inside = px * px + py * py <= r * r
                env = np.where(inside, min(za, zb), np.inf)
            else:
                bq = 2 * (px * dx + py * dy)
                cq = px * px + py * py - r * r
                disc = bq * bq - 4 * a * cq
                ok = disc >= 0
                sq = np.sqrt(np.where(ok, disc, 0.0))
                ta = np.clip((-bq - sq) / (2 * a), 0, 1)
                tb = np.clip((-bq + sq) / (2 * a), 0, 1)
                ok &= ((-bq + sq) / (2 * a) >= 0) & ((-bq - sq) / (2 * a) <= 1)
                env = np.where(ok, np.minimum(za + (zb - za) * ta, za + (zb - za) * tb), np.inf)
        else:
            # cone: sampled along the move
            n = max(1, int(math.ceil(math.hypot(dx, dy) / 0.04)), int(math.ceil(abs(zb - za) / 0.02)))
            env = np.full((i1 - i0, j1 - j0), np.inf)
            k = 1.0 / math.tan(math.radians(half))
            for s in range(n + 1):
                t = s / n
                cx, cy, cz = xa + dx * t, ya + dy * t, za + (zb - za) * t
                d = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2)
                h = np.where(d <= r, cz + np.maximum(0.0, d - tip / 2) * k, np.inf)
                env = np.minimum(env, h)
        return (i0, i1, j0, j1), env

    def cut(self, piece, tool, measure=False):
        """Cut one piece; return the wood removed (mm3) if measure, and the least clearance of the tool's cutting
        surface over the wood before the cut (negative: into the wood)."""
        e = self.envelope(piece, tool)
        if e is None:
            return 0.0, np.inf
        (i0, i1, j0, j1), env = e
        b = self.b
        top, bot = b.top[i0:i1, j0:j1], b.bot[i0:i1, j0:j1]
        full = top > bot + 1e-6
        if self.side == 1:
            surf = top - b.T
            clear = np.where(full & np.isfinite(env), env - surf, np.inf).min(initial=np.inf)
            new = np.minimum(top, np.where(np.isfinite(env), env + b.T, np.inf))
            removed = float(np.where(full, np.clip(top - np.maximum(new, bot), 0, None), 0).sum()) if measure else 0.0
            b.top[i0:i1, j0:j1] = new
        else:
            surf = -bot
            clear = np.where(full & np.isfinite(env), env - surf, np.inf).min(initial=np.inf)
            new = np.maximum(bot, np.where(np.isfinite(env), -env, -np.inf))
            if measure:
                removed = float(np.where(full, np.clip(np.minimum(new, top) - bot, 0, None), 0).sum())
            else:
                removed = 0.0
            b.bot[i0:i1, j0:j1] = new
        return removed * b.px * b.px, float(clear)

    def wood_max_near(self, x, y, r):
        """The highest wood (this side's Z) within r of a point, or -inf."""
        b = self.b
        xb, yb = self.to_block(x, y)
        i0, i1, j0, j1 = self.window(xb, yb, xb, yb, r)
        if i1 <= i0 or j1 <= j0:
            return -np.inf
        X = b.xs[i0:i1][:, None]
        Y = b.ys[j0:j1][None, :]
        m = (X - xb) ** 2 + (Y - yb) ** 2 <= r * r
        top, bot = b.top[i0:i1, j0:j1], b.bot[i0:i1, j0:j1]
        full = (top > bot + 1e-6) & m
        if not full.any():
            return -np.inf
        s = (top - b.T) if self.side == 1 else -bot
        return float(s[full].max())


def run(block, side, lines, shift=(0.0, 0.0, 0.0), measure=True, rub=True, on_move=None):
    """Cut a whole program into block. Returns per-move records: line, g, tool, f, s, mm, removed, clear, and the
    worst shank rub (wood over the shank's bottom within the shank, for every feed move below the wood)."""
    c = Cutter(block, side, shift)
    recs = []
    for mv in parse(lines):
        if mv["tool"] is None or mv["x0"] is None or mv["x1"] is None:
            recs.append(dict(mv, mm=0.0, removed=0.0, clear=np.inf, rub=-np.inf))
            continue
        tool = mv["tool"]
        removed, clear, mm, rubv = 0.0, np.inf, 0.0, -np.inf
        for p in pieces(mv):
            seg = math.dist(p[:3], p[3:])
            mm += seg
            if rub and mv["g"] != 0 and min(p[2], p[5]) < 0.5:
                fl, sh = TOOLS[tool][3], TOOLS[tool][4] / 2
                # the shank: the same 3.175 on T20 runs in its own cut, so only a wider shank or a short cone counts
                if TOOLS[tool][4] > TOOLS[tool][0] + 1e-6 or TOOLS[tool][2] < 89:
                    n = max(1, int(math.ceil(seg / 0.5)))
                    for k in range(n + 1):
                        t = k / n
                        px_, py_ = p[0] + (p[3] - p[0]) * t, p[1] + (p[4] - p[1]) * t
                        pz = p[2] + (p[5] - p[2]) * t + shift[2]
                        w = c.wood_max_near(px_, py_, sh)
                        rubv = max(rubv, w - (pz + fl))
            rm, cl = c.cut(p, tool, measure)
            removed += rm
            clear = min(clear, cl)
        rec = dict(mv, mm=mm, removed=removed, clear=clear, rub=rubv)
        recs.append(rec)
        if on_move:
            on_move(rec)
    return recs


def bite(rec):
    """mm3 of wood a spindle turn: the wood per mm of travel times the mm a turn."""
    if rec["g"] == 0 or rec["mm"] < 1e-9 or rec["s"] <= 0:
        return 0.0
    return rec["removed"] / rec["mm"] * min(rec["f"], 1200.0) / rec["s"]
