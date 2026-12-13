"""Independent G-code reader for the rack programs (review only). Reads G0/G1/G2/G3 with X Y Z I J F, T M6, S, M3/M5.
An arc whose start and end round to the same 4-decimal point is read as a FULL circle, as the controller does."""
import math
import re

TOK = re.compile(r'([A-Z])([-+]?\d*\.?\d+)')


def parse(fn):
    moves = []
    x = y = None
    z = None
    mode = None
    f = None
    tool = None
    pending_tool = None
    s = None
    spin = False
    for ln, raw in enumerate(open(fn), 1):
        line = re.sub(r'\(.*?\)', '', raw).strip()
        if not line:
            continue
        words = TOK.findall(line)
        d = {}
        gs, ms = [], []
        for k, v in words:
            if k == 'G':
                gs.append(int(float(v)))
            elif k == 'M':
                ms.append(float(v))
            else:
                d[k] = float(v)
        if 'T' in d:
            pending_tool = int(d['T'])
        if 6 in ms or 6.0 in ms:
            tool = pending_tool
            moves.append(dict(kind='TC', tool=tool, line=ln))
            x = y = z = None   # position unknown after a tool change (spindle parked over the setter)
            continue
        if 'S' in d and not any(m in (851,) for m in ms):
            s = d['S']
        if 3 in ms:
            spin = True
        if 5 in ms:
            spin = False
        if 28 in gs:
            moves.append(dict(kind='G28', line=ln))
            continue
        for g in gs:
            if g in (0, 1, 2, 3):
                mode = g
        if 'F' in d:
            f = d['F']
        if not any(k in d for k in 'XYZ'):
            continue
        nx, ny, nz = d.get('X', x), d.get('Y', y), d.get('Z', z)
        mv = dict(kind='G%d' % mode, p0=(x, y, z), p1=(nx, ny, nz), f=f, tool=tool, s=s, spin=spin, line=ln)
        if mode in (2, 3):
            mv['c'] = (x + d.get('I', 0.0), y + d.get('J', 0.0))
            mv['full'] = (round(x, 4) == round(nx, 4) and round(y, 4) == round(ny, 4))
        moves.append(mv)
        x, y, z = nx, ny, nz
    return moves


def arc_points(mv, max_dang=math.radians(6)):
    (x0, y0, z0), (x1, y1, z1) = mv['p0'], mv['p1']
    cx, cy = mv['c']
    r0 = math.hypot(x0 - cx, y0 - cy)
    r1 = math.hypot(x1 - cx, y1 - cy)
    a0 = math.atan2(y0 - cy, x0 - cx)
    a1 = math.atan2(y1 - cy, x1 - cx)
    ccw = mv['kind'] == 'G3'
    if mv.get('full'):
        a1 = a0 + (2 * math.pi if ccw else -2 * math.pi)
    elif ccw:
        while a1 <= a0:
            a1 += 2 * math.pi
    else:
        while a1 >= a0:
            a1 -= 2 * math.pi
    n = max(2, int(math.ceil(abs(a1 - a0) / max_dang)))
    pts = []
    for k in range(n + 1):
        t = k / n
        a = a0 + (a1 - a0) * t
        r = r0 + (r1 - r0) * t
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z0 + (z1 - z0) * t))
    return pts, abs(r0 - r1)
