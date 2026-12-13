"""Independent G-code reader for the review: modal G0/G1/G2/G3, XYZ IJ F, comments; arcs split into short chords."""
import re, math
import numpy as np

def parse(fn, arc_step=0.05):
    moves, x, y, z, f, mode, tool, sec = [], 0.0, 0.0, 20.0, None, 0, None, ''
    issues = []
    for ln, raw in enumerate(open(fn), 1):
        s = raw.rstrip('\n')
        if '(' in s:
            i = s.index('(')
            com = s[i:]
            if not (com.endswith(')') and com.count('(') == 1 and com.count(')') == 1):
                issues.append((ln, 'comment not one plain bracket pair at line end', s))
            if com.startswith('(') and i == 0:
                sec = com[1:-1]
            s = s[:i]
        s = s.strip()
        if not s:
            continue
        w = dict((m.group(1), m.group(2)) for m in re.finditer(r'([A-Z])\s*(-?[0-9.]+)', s))
        if 'T' in w and 'M' in w and w['M'] == '6':
            tool = int(w['T'])
            moves.append(dict(kind='tool', tool=tool, ln=ln))
            continue
        if 'G' in w and w['G'] in ('0', '1', '2', '3'):
            mode = int(w['G'])
        elif 'G' in w and not any(k in w for k in 'XYZ'):
            continue
        if 'F' in w:
            f = float(w['F'])
        if not any(k in w for k in 'XYZ'):
            continue
        nx = float(w.get('X', x)); ny = float(w.get('Y', y)); nz = float(w.get('Z', z))
        if mode in (0, 1):
            moves.append(dict(kind='G%d' % mode, a=(x, y, z), b=(nx, ny, nz), f=f, tool=tool, ln=ln, sec=sec))
        else:
            cx, cy = x + float(w.get('I', 0)), y + float(w.get('J', 0))
            r0 = math.hypot(x - cx, y - cy); r1 = math.hypot(nx - cx, ny - cy)
            if abs(r0 - r1) > 2e-3:
                issues.append((ln, 'arc radius mismatch %.4f %.4f' % (r0, r1), raw.strip()))
            a0 = math.atan2(y - cy, x - cx); a1 = math.atan2(ny - cy, nx - cx)
            if mode == 3:
                sw = (a1 - a0) % (2 * math.pi)
                if sw < 1e-9: sw = 2 * math.pi
            else:
                sw = -((a0 - a1) % (2 * math.pi))
                if abs(sw) < 1e-9: sw = -2 * math.pi
            n = max(4, int(abs(sw) * r0 / arc_step) + 1)
            px, py, pz = x, y, z
            for k in range(1, n + 1):
                t = k / n
                qx, qy, qz = cx + r0 * math.cos(a0 + sw * t), cy + r0 * math.sin(a0 + sw * t), z + (nz - z) * t
                moves.append(dict(kind='G%d' % mode, a=(px, py, pz), b=(qx, qy, qz), f=f, tool=tool, ln=ln, sec=sec, arc=True))
                px, py, pz = qx, qy, qz
        x, y, z = nx, ny, nz
    return moves, issues
