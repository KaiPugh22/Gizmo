"""Keep the cutter above a low fixture along the block's left face (README.md,
"The front's bottom: 2 mm skin, free cut last", bracket note).

clear(lines, z_floor, x_band): every G0/G1 point whose tool centre is within
x_band of X0 is held at Z >= z_floor. Moves below z_floor are cut into pieces of
at most STEP so the hold starts and ends where the move crosses the band. Arcs
below z_floor inside the band are refused (raise), not guessed at.
"""
import math, re

STEP = 0.25
NUM = r"([-+]?(?:\d+\.?\d*|\.\d+))"


def clear(lines, z_floor=-15.0, x_band=2.6):
    out = []; x = y = z = None; mode = 0; held = 0
    for raw in lines:
        s = re.sub(r"\(.*?\)", "", raw).strip().upper()
        g = [int(v) for v in re.findall(r"\bG(\d+)", s)]
        if any(v in (28, 53) for v in g) or re.search(r"\b[MT]\d", s):
            out.append(raw); continue                       # no motion we track
        for v in g:
            if v in (0, 1, 2, 3):
                mode = v
        w = dict((k, float(v)) for k, v in re.findall(r"([XYZ])" + NUM, s))
        if not w:
            out.append(raw); continue
        nx, ny, nz = w.get("X", x), w.get("Y", y), w.get("Z", z)
        if None in (x, y, z, nx, ny, nz):
            out.append(raw); x, y, z = nx, ny, nz; continue
        deep = min(z, nz) < z_floor
        if mode in (2, 3):
            ij = dict((k, float(v)) for k, v in re.findall(r"([IJ])" + NUM, s))
            reach = (x + ij.get("I", 0.0)) - math.hypot(ij.get("I", 0.0), ij.get("J", 0.0)) if ij else min(x, nx) - 10
            if deep and reach < x_band:                      # the arc's full circle could reach the band: refuse
                raise ValueError("deep arc near the left face: %s" % raw)
            out.append(raw); x, y, z = nx, ny, nz; continue
        if not (deep and min(x, nx) < x_band):
            out.append(raw); x, y, z = nx, ny, nz; continue
        fm = re.search(r"F" + NUM, s); f = " F%s" % fm.group(1) if fm else ""
        n = max(1, int(math.ceil(math.hypot(nx - x, ny - y, nz - z) / STEP)))
        for k in range(1, n + 1):
            t = k / n
            px, py, pz = x + (nx - x) * t, y + (ny - y) * t, z + (nz - z) * t
            if px < x_band and pz < z_floor:
                pz = z_floor; held += 1
            out.append("G%d X%.3f Y%.3f Z%.3f%s" % (mode, px, py, pz, f if k == 1 else ""))
        x, y, z = nx, ny, nz
    return out, held
