"""Independent G-code parser and height-map simulator for the plate1 review (not block1's nc_sim); copied from review/ on 2026-12-11 and pointed at the 93.3 x 124.5 blank."""
import math, re
import numpy as np

STEP = 0.1
import os as _os
W_BLANK, L_BLANK = (float(v) for v in _os.environ.get("GSIM_BLANK", "93.3,124.5").split(","))   # the old build: GSIM_BLANK=82,91
X0, X1, Y0, Y1 = -8.0, W_BLANK + 8.0, -8.0, L_BLANK + 8.0
NX, NY = int(round((X1 - X0) / STEP)), int(round((Y1 - Y0) / STEP))
XC = X0 + STEP * (np.arange(NX) + 0.5); YC = Y0 + STEP * (np.arange(NY) + 0.5)

# tool: (radius, profile(d)->height above tip, flute length, kind)
def prof_flat(d): return np.zeros_like(d)
def prof_v30(d): return np.where(d <= 0.15, 0.0, (d - 0.15) / math.tan(math.radians(15)))
def prof_c90(d): return d.copy()
TOOLS = {20: dict(r=3.175 / 2, prof=prof_flat, flute=17.0, flat=True),
         1: dict(r=3.175 / 2, prof=prof_flat, flute=12.0, flat=True),
         2: dict(r=3.175 / 2, prof=prof_v30, flute=5.36, flat=False),
         3: dict(r=3.175 / 2, prof=prof_c90, flute=1.54, flat=False)}

WORD = re.compile(r"([A-Z])(-?\d*\.?\d+)")

def parse(path):
    """Yield moves: dict(line, g, tool, s, f, a(start xyz), b(end xyz)); arcs flattened; sliver arcs read as full circles."""
    st = dict(g=0, f=None, s=0, tool=None, x=None, y=None, z=None, absmode=True)
    out = []
    for ln, raw in enumerate(open(path), 1):
        line = re.sub(r"\(.*?\)", "", raw).strip().upper()
        if not line: continue
        w = WORD.findall(line)
        d = {}
        gs = []
        for k, v in w:
            if k == "G": gs.append(float(v))
            else: d.setdefault(k, float(v))
        for g in gs:
            if g in (0, 1, 2, 3): st["g"] = int(g)
            if g == 91: st["absmode"] = False
            if g == 90: st["absmode"] = True
            if g == 28: out.append(dict(line=ln, home=True)); 
        if "M" in d and int(d["M"]) == 6 and "T" in d: st["tool"] = int(d["T"]); out.append(dict(line=ln, toolchange=int(d["T"])))
        if "T" in d and "M" not in d: pass
        if "S" in d: st["s"] = d["S"]
        if "F" in d: st["f"] = d["F"]
        if 28 in gs: continue
        if not any(k in d for k in "XYZ"): continue
        assert st["absmode"], ln
        a = (st["x"], st["y"], st["z"])
        b = (d.get("X", st["x"]), d.get("Y", st["y"]), d.get("Z", st["z"]))
        st["x"], st["y"], st["z"] = b
        if st["g"] in (2, 3):
            I, J = d.get("I", 0.0), d.get("J", 0.0)
            cx, cy = a[0] + I, a[1] + J
            r = math.hypot(I, J)
            a0 = math.atan2(a[1] - cy, a[0] - cx); a1 = math.atan2(b[1] - cy, b[0] - cx)
            if st["g"] == 2:
                sweep = a0 - a1
                sweep = sweep % (2 * math.pi)
                if abs(round(a[0], 4) - round(b[0], 4)) < 1e-9 and abs(round(a[1], 4) - round(b[1], 4)) < 1e-9: sweep = 2 * math.pi
                sgn = -1
            else:
                sweep = (a1 - a0) % (2 * math.pi)
                if abs(round(a[0], 4) - round(b[0], 4)) < 1e-9 and abs(round(a[1], 4) - round(b[1], 4)) < 1e-9: sweep = 2 * math.pi
                sgn = 1
            n = max(2, int(math.ceil(r * sweep / 0.1)))
            prev = a
            for i in range(1, n + 1):
                t = i / n
                ang = a0 + sgn * sweep * t
                p = (cx + r * math.cos(ang), cy + r * math.sin(ang), a[2] + (b[2] - a[2]) * t)
                out.append(dict(line=ln, g=st["g"], tool=st["tool"], s=st["s"], f=st["f"], a=prev, b=p, arc_r=r, sweep=sweep))
                prev = p
        else:
            out.append(dict(line=ln, g=st["g"], tool=st["tool"], s=st["s"], f=st["f"], a=a, b=b))
    return out

def window(xa, ya, xb, yb, R):
    i0 = max(0, int((min(xa, xb) - R - X0) / STEP) - 1); i1 = min(NX, int((max(xa, xb) + R - X0) / STEP) + 2)
    j0 = max(0, int((min(ya, yb) - R - Y0) / STEP) - 1); j1 = min(NY, int((max(ya, yb) + R - Y0) / STEP) + 2)
    return i0, i1, j0, j1

def envelope(a, b, tool, R=None):
    """Lowest tool surface over cells for a straight move a->b (tip heights). Returns (i0,i1,j0,j1, env) env=inf outside."""
    r = tool["r"] if R is None else R
    i0, i1, j0, j1 = window(a[0], a[1], b[0], b[1], r)
    if i1 <= i0 or j1 <= j0: return None
    gx, gy = np.meshgrid(XC[i0:i1], YC[j0:j1], indexing="ij")
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    if tool["flat"] or R is not None:
        if L2 < 1e-12:
            dd = (gx - a[0]) ** 2 + (gy - a[1]) ** 2
            env = np.where(dd <= r * r, min(a[2], b[2]), np.inf)
        else:
            L = math.sqrt(L2)
            tp = ((gx - a[0]) * dx + (gy - a[1]) * dy) / L2
            px, py = a[0] + tp * dx, a[1] + tp * dy
            d2 = (gx - px) ** 2 + (gy - py) ** 2
            ok = d2 <= r * r
            h = np.sqrt(np.maximum(r * r - d2, 0)) / L
            t1 = np.clip(tp - h, 0, 1); t2 = np.clip(tp + h, 0, 1)
            ok &= t2 >= t1 - 1e-12
            ok &= (tp + h >= 0) & (tp - h <= 1)
            z1 = a[2] + (b[2] - a[2]) * t1; z2 = a[2] + (b[2] - a[2]) * t2
            env = np.where(ok, np.minimum(z1, z2), np.inf)
        return i0, i1, j0, j1, env
    L = math.sqrt(L2 + (b[2] - a[2]) ** 2)
    n = max(1, int(math.ceil(math.sqrt(L2) / 0.04)))
    env = np.full(gx.shape, np.inf)
    for k in range(n + 1):
        t = k / n
        px, py, pz = a[0] + dx * t, a[1] + dy * t, a[2] + (b[2] - a[2]) * t
        d = np.sqrt((gx - px) ** 2 + (gy - py) ** 2)
        e = np.where(d <= r, pz + tool["prof"](d), np.inf)
        np.minimum(env, e, out=env)
    return i0, i1, j0, j1, env
