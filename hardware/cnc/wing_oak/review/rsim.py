"""Independent review simulation of the wing_oak programs (run review_job.py, then clusters2.py, held.py, whocut.py, eng_check.py, marks.py, loads.py). Own G-code parser, own height map
(hsim.c), own placement of the STEP meshes. Never reads the builder's sim or check output."""
import ctypes, json, math, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
lib = ctypes.CDLL(os.path.join(HERE, 'hsim.dylib'))
dp = np.ctypeslib.ndpointer(dtype=np.float64, flags='C')
fp = np.ctypeslib.ndpointer(dtype=np.float32, flags='C')
lib.run.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_double, fp, fp,
                    ctypes.c_int, dp] + [ctypes.c_double] * 7 + [dp, dp, dp, dp, ctypes.c_int]
lib.raster.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_double,
                       ctypes.c_int, dp, fp, fp]
D = 0.1
# tool: R, tip radius, k = 1/tan(half angle), flute length
TOOLS = {20: (1.5875, 1.5875, 0.0, 17.0), 2: (1.5875, 0.15, 1 / math.tan(math.radians(15)), 5.3648),
         3: (1.5875, 0.05, 1.0, 1.5375), 1: (1.5875, 1.5875, 0, 12.0), 9: (1.0, 1.0, 0, 10.5),
         12: (1.5, 1.5, 0, 12.0), 4: (0.4, 0.4, 0, 5.5)}
STICK = 20.0
COLLET_R = 8.0


def parse(path):
    """-> list of dict(line, tool, g, x0..z1, F, S) with arcs split into short chords."""
    out = []
    x = y = z = None
    g = 0; F = 0.0; S = 0.0; tool = None; spin = False
    for n, raw in enumerate(open(path), 1):
        s = re.sub(r'\(.*?\)', '', raw).strip().upper()
        if not s:
            continue
        m = re.search(r'T(\d+)\s*M6', s)
        if m:
            tool = int(m.group(1)); out.append(dict(line=n, kind='M6', tool=tool, xyz=(x, y, z))); continue
        words = dict()
        for w, v in re.findall(r'([A-Z])([-+]?\d*\.?\d+)', s):
            words.setdefault(w, []).append(float(v))
        gs = [int(v) for v in words.get('G', [])]
        for gg in gs:
            if gg in (0, 1, 2, 3):
                g = gg
        if 'F' in words: F = words['F'][0]
        if 'S' in words: S = words['S'][0]
        if 'M' in words:
            for mm in words['M']:
                if mm in (3, 4): spin = True
                if mm == 5: spin = False
        if gs and any(gg in (28, 53) for gg in gs):
            out.append(dict(line=n, kind='home')); x = y = z = None; continue
        if not any(k in words for k in 'XYZ'):
            continue
        nx = words.get('X', [x])[0]; ny = words.get('Y', [y])[0]; nz = words.get('Z', [z])[0]
        if x is None or y is None or z is None:
            out.append(dict(line=n, kind='first', g=g, to=(nx, ny, nz), tool=tool))
            x, y, z = nx, ny, nz; continue
        if g in (0, 1):
            out.append(dict(line=n, kind='mv', g=g, a=(x, y, z), b=(nx, ny, nz), F=F, S=S if spin else 0, tool=tool))
        else:
            I = words.get('I', [0])[0]; J = words.get('J', [0])[0]
            cx, cy = x + I, y + J
            r0 = math.hypot(x - cx, y - cy)
            a0 = math.atan2(y - cy, x - cx); a1 = math.atan2(ny - cy, nx - cx)
            if g == 3:
                da = a1 - a0
                while da <= 1e-9: da += 2 * math.pi
            else:
                da = a1 - a0
                while da >= -1e-9: da -= 2 * math.pi
            nseg = max(4, int(abs(da) * r0 / 0.05) + 1)
            px, py, pz = x, y, z
            for i in range(1, nseg + 1):
                t = i / nseg
                qx = cx + r0 * math.cos(a0 + da * t); qy = cy + r0 * math.sin(a0 + da * t); qz = z + (nz - z) * t
                if i == nseg: qx, qy = nx, ny
                out.append(dict(line=n, kind='mv', g=g, a=(px, py, pz), b=(qx, qy, qz), F=F, S=S if spin else 0,
                                tool=tool, arc=True, r=r0))
                px, py, pz = qx, qy, qz
        x, y, z = nx, ny, nz
    return out


class Map:
    def __init__(s, W, Lg, pad=10.0):
        s.W, s.Lg = W, Lg
        s.x0, s.y0 = -pad, -pad
        s.nx = int(round((W + 2 * pad) / D)); s.ny = int(round((Lg + 2 * pad) / D))
        s.xc = s.x0 + (np.arange(s.nx) + 0.5) * D; s.yc = s.y0 + (np.arange(s.ny) + 0.5) * D
        s.inblank = (s.xc[None, :] > 0) & (s.xc[None, :] < W) & (s.yc[:, None] > 0) & (s.yc[:, None] < Lg)


def simulate(M, H, L, moves, dx=0.0, dy=0.0, dz=0.0, cut=True):
    """Runs the moves (in this frame's program coordinates) into H. Returns per-move results."""
    res = []
    i = 0
    mv = [m for m in moves if m['kind'] == 'mv']
    # group by tool to call C in chunks
    chunks = []
    cur = []
    for m in mv:
        if cur and cur[-1]['tool'] != m['tool']:
            chunks.append(cur); cur = []
        cur.append(m)
    if cur: chunks.append(cur)
    for ch in chunks:
        R, tipr, k, lcf = TOOLS[ch[0]['tool']]
        arr = np.array([[m['a'][0] + dx, m['a'][1] + dy, m['a'][2] + dz, m['b'][0] + dx, m['b'][1] + dy, m['b'][2] + dz]
                        for m in ch], dtype=np.float64)
        n = len(ch)
        vol = np.zeros(n); pen = np.zeros(n); rub = np.zeros(n); col = np.zeros(n)
        # process move by move in order (C loops in order)
        lib.run(M.nx, M.ny, M.x0, M.y0, D, H, L, n, arr.ravel().copy(), R, tipr, k, lcf, STICK, COLLET_R, 0.04,
                vol, pen, rub, col, 1 if cut else 0)
        for j, m in enumerate(ch):
            res.append((m, vol[j], pen[j], rub[j], col[j]))
    return res


def raster_mesh(M, V, T):
    tri = V[T].reshape(-1, 9).astype(np.float64)
    zmax = np.full(M.nx * M.ny, -1e9, np.float32); zmin = np.full(M.nx * M.ny, 1e9, np.float32)
    lib.raster(M.nx, M.ny, M.x0, M.y0, D, len(tri), tri.ravel().copy(), zmax, zmin)
    return zmax.reshape(M.ny, M.nx), zmin.reshape(M.ny, M.nx)


def place(V, box, zb, rot):
    """rot=+1: (x,y)->(-y,x) as a 90 deg turn; rot=-1: (x,y)->(y,-x); rot=0: none. Then bbox min to (box x, box y, zb)."""
    V = V.copy()
    if rot == 1: V[:, 0], V[:, 1] = -V[:, 1].copy(), V[:, 0].copy()
    elif rot == -1: V[:, 0], V[:, 1] = V[:, 1].copy(), -V[:, 0].copy()
    mn = V.min(0)
    V -= mn; V += np.array([box[0], box[1], zb])
    return V
