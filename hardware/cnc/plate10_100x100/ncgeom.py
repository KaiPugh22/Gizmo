"""Shared helpers for the 10 mm plate job: read a posted .cnc, sample its cutting moves, quarter-turn a blank frame.

A part's own program lives in its BLANK frame (zero at the blank's front-left). On the plate it is turned k quarter
turns anticlockwise seen from above and then moved by (ox, oy). For a blank w x h:
    k=0: (x, y) -> (x, y)          k=1: (x, y) -> (h - y, x)
    k=2: (x, y) -> (w - x, h - y)  k=3: (x, y) -> (y, w - x)
Vectors (I, J) turn the same way without the w, h terms. docs: README.md, "How the parts are placed".
"""
import math
import re

R_BIT = 1.5875
WORD = re.compile(r"([A-Z])([-+]?\d*\.?\d+)")


def code_of(line):
    return re.sub(r"\(.*$", "", line).strip()


def turn_point(k, w, h, x, y):
    k %= 4
    if k == 0:
        return x, y
    if k == 1:
        return h - y, x
    if k == 2:
        return w - x, h - y
    return y, w - x


def turn_vec(k, i, j):
    k %= 4
    if k == 0:
        return i, j
    if k == 1:
        return -j, i
    if k == 2:
        return -i, -j
    return j, -i


def moves(path_or_lines):
    """Yield (g, x0, y0, z0, x1, y1, z1, i, j, f, line_no) for every motion block, modal G and XYZ."""
    lines = open(path_or_lines).read().splitlines() if isinstance(path_or_lines, str) else path_or_lines
    x = y = z = None
    g = 0
    f = None
    for n, l in enumerate(lines, 1):
        c = code_of(l)
        if not c:
            continue
        w = {}
        for k, v in WORD.findall(c):
            if k == "G":
                if float(v) in (0, 1, 2, 3):
                    g = int(float(v))
            elif k in "XYZIJF":
                w[k] = float(v)
        if "F" in w:
            f = w["F"]
        if not any(k in w for k in "XYZ"):
            continue
        nx, ny, nz = w.get("X", x), w.get("Y", y), w.get("Z", z)
        yield g, x, y, z, nx, ny, nz, w.get("I", 0.0), w.get("J", 0.0), f, n
        x, y, z = nx, ny, nz


def cut_samples(path_or_lines, step=0.1, zmax=0.0):
    """Points (x, y, z) along every cutting move that goes below zmax."""
    pts = []
    for g, x0, y0, z0, x1, y1, z1, i, j, f, n in moves(path_or_lines):
        if g == 0 or None in (x0, y0, z0):
            continue
        if min(z0, z1) >= zmax:
            continue
        if g == 1:
            d = math.hypot(x1 - x0, y1 - y0)
            m = max(1, int(d / step))
            for t in range(m + 1):
                s = t / m
                pts.append((x0 + (x1 - x0) * s, y0 + (y1 - y0) * s, z0 + (z1 - z0) * s))
        else:
            cx, cy = x0 + i, y0 + j
            r = math.hypot(x0 - cx, y0 - cy)
            a0 = math.atan2(y0 - cy, x0 - cx)
            a1 = math.atan2(y1 - cy, x1 - cx)
            if g == 2 and a1 >= a0 - 1e-12:
                a1 -= 2 * math.pi
            if g == 3 and a1 <= a0 + 1e-12:
                a1 += 2 * math.pi
            m = max(2, int(abs(a1 - a0) * r / step))
            for t in range(m + 1):
                s = t / m
                a = a0 + (a1 - a0) * s
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z0 + (z1 - z0) * s))
    return pts
