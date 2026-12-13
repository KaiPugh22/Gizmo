"""Independent height-map simulation for the resume review (own kernel hm.c, own reader gp.py)."""
import ctypes, math, os
import numpy as np
import gp
HERE = os.path.dirname(os.path.abspath(__file__))
_lib = ctypes.CDLL(os.path.join(HERE, 'hm.dylib'))
_d = ctypes.c_double
_lib.seg.argtypes = [ctypes.POINTER(_d), ctypes.c_int, ctypes.c_int, _d] + [_d] * 6 + [_d, _d, _d, _d, _d, ctypes.c_int, ctypes.c_int, ctypes.POINTER(_d)]
_lib.seg.restype = None
PX = float(os.environ.get("REVIEW_PX", "0.1"))
# T: (R, tip radius, cot(half angle) or 0 for flat, cutting length)
TOOLS = {20: (3.175 / 2, 3.175 / 2, 0.0, 18.0),
         3: (3.175 / 2, 0.05, 1.0, (3.175 / 2 - 0.05) * 1.0),
         2: (3.175 / 2, 0.15, 1 / math.tan(math.radians(15)), (3.175 / 2 - 0.15) / math.tan(math.radians(15)))}

class Map:
    def __init__(self, W, L, h=None):
        self.W, self.L = W, L
        self.nx, self.ny = int(round(W / PX)), int(round(L / PX))
        self.h = np.zeros((self.nx, self.ny)) if h is None else h.copy()
    def copy(self):
        return Map(self.W, self.L, self.h)
    def seg(self, p0, p1, tool, apply=True, rubm=0.3, shrink=0.0, skip_start=0):
        R, tr, cot, fl = TOOLS[tool]
        R = R - shrink
        tr = min(tr, R)
        hmax = float(self.h.max()) if not hasattr(self, '_hmax') else self._hmax
        if min(p0[2], p1[2]) > 1.0 + 0.0 and cot == 0.0:
            return (min(p0[2], p1[2]) - hmax, 0, -1e9, 0.0, None, None)
        if min(p0[2], p1[2]) > 6.0:
            return (min(p0[2], p1[2]) - hmax, 0, -1e9, 0.0, None, None)
        out = (_d * 6)()
        hp = self.h.ctypes.data_as(ctypes.POINTER(_d))
        _lib.seg(hp, self.nx, self.ny, PX, p0[0], p0[1], p0[2], p1[0], p1[1], p1[2], R, tr, cot, fl, rubm, 1 if apply else 0, skip_start, out)
        return (out[0], int(out[1]), out[2], out[3], out[4], out[5])
    def move(self, mv, zshift=0.0, dx=0.0, dy=0.0, dz=0.0, apply=True, tool=None, inner=0.1):
        """mv in program coordinates; physical = (x+dx, y+dy, z - zshift + dz). Returns (min clearance, cells meeting, max rub, x, y)."""
        t = tool if tool is not None else mv['tool']
        self.last_inner = 1e9
        if mv['x0'] is None or mv['y0'] is None or mv['z0'] is None:
            return (1e9, 0, -1e9, None, None)
        p0 = (mv['x0'] + dx, mv['y0'] + dy, mv['z0'] - zshift + dz)
        if mv['mode'] in (2, 3):
            pts, r = gp.arc_points(mv)
            pts = [(x + dx, y + dy, z - zshift + dz) for (x, y, z) in pts]
        else:
            pts = [(mv['x'] + dx, mv['y'] + dy, mv['z'] - zshift + dz)]
        mc, nm, rub, wx, wy = 1e9, 0, -1e9, None, None
        ic = 1e9
        prev = p0
        for p in pts:
            if mv['mode'] == 0 and inner:
                if p[2] >= prev[2] - 1e-9 and abs(p[0] - prev[0]) < 1e-9 and abs(p[1] - prev[1]) < 1e-9:
                    c2 = 1e9                      # a straight lift: nothing to meet
                else:
                    r2 = self.seg(prev, p, t, False, shrink=inner, skip_start=1 if p[2] >= prev[2] - 1e-9 else 0)
                    c2 = r2[0]
                    if c2 < ic: self.last_inner_xy = (r2[4], r2[5])
                ic = min(ic, c2)
            c, n, rb, dep, x, y = self.seg(prev, p, t, apply)
            if c < mc: mc, wx, wy = c, x, y
            nm += n; rub = max(rub, rb)
            prev = p
        self.last_inner = ic
        return (mc, nm, rub, wx, wy)
