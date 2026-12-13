"""Checks the back plate's two programs before they go near the machine. README.md beside this file, "Checks".

    ~/.local/share/crown-cad/bin/python -I backplate_alu_check.py [--sheet W L] [--px 0.05] [--no-audit]

- static: every rapid that moves in XY is at Z >= 2, no rapid ends below Z 1, no T3 move below its 1.54 of edge;
- travel: every point (arcs swept) stays over the sheet, 2+ mm inside its X edges, clear of the clamp bands;
- simulation: both setups cut in order into a two-sided height map (each cell keeps the metal's lowest and highest
  level, which is exact for this plate: no vertical line meets it twice), compared with the part's STL;
- walls: every T1 tool centre against the exact wall curves (lines and arcs from the builder), so the overcut is
  not limited by the grid;
- offset audit: each setup again with its zero off by +-0.5 in X and Y and -0.5 in Z: no rapid may meet metal;
- time per setup (block1's nc_time, rapids at 1200) plus 1 min a tool change;
- sim.png: the simulated faces beside the part's.
"""
import argparse
import contextlib
import io
import math
import os
import re
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import backplate_alu_nc as NC                       # noqa: E402
import nc_time                                       # noqa: E402  (block1, on the path through NC)

STL = os.path.join(NC.GIZMO, 'hardware', 'cad', 'master', 'eye_back_split', 'eye_backplate_alu.stl')
T = NC.B.PLATE_T                                     # 3.0, then 2.0 from 2026-12-09
REAR_Z = NC.B.FRONT_Z - T                            # the front stays on the eye at -12.89
R = NC.R
T3_EDGE, T3_TIP_R = 1.54, 0.05
NUM = r'([-+]?(?:\d+\.?\d*|\.\d+))'


# ---------------------------------------------------------------- reading the programs -------------------------
def parse(path):
    """Moves: (line no, tool, G 0..3, (x0, y0, z0), (x1, y1, z1), centre or None, feed)."""
    moves = []
    x = y = z = None
    tool, mode, feed = None, 0, None
    for no, raw in enumerate(open(path).read().splitlines(), 1):
        s = re.sub(r'\(.*?\)', '', raw).strip().upper()
        if not s:
            continue
        m = re.search(r'T(\d+)\s*M6', s)
        if m:
            tool = int(m.group(1))
        if re.match(r'G28\b', s):
            x = y = z = None
            continue
        for g in re.findall(r'\bG(\d+)', s):
            if int(g) in (0, 1, 2, 3):
                mode = int(g)
        fm = re.search(r'F' + NUM, s)
        if fm:
            feed = float(fm.group(1))
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZIJ])' + NUM, s))
        if not any(k in w for k in 'XYZ'):
            continue
        nx, ny, nz = w.get('X', x), w.get('Y', y), w.get('Z', z)
        if None in (x, y, z):
            if None in (nx, ny, nz):
                x, y, z = nx, ny, nz          # the first Z alone after a tool change: no XY yet
                continue
            x, y, z = nx, ny, nz
            continue
        c = (x + w.get('I', 0.0), y + w.get('J', 0.0)) if mode in (2, 3) else None
        moves.append((no, tool, mode, (x, y, z), (nx, ny, nz), c, feed))
        x, y, z = nx, ny, nz
    return moves


def points(mv, tol=0.0005, step=None):
    """The move as points (N, 3), chords within tol of an arc, and no further apart than step if given."""
    _, _, mode, p0, p1, c, _ = mv
    p0, p1 = np.array(p0), np.array(p1)
    if mode in (2, 3):
        r = math.hypot(p0[0] - c[0], p0[1] - c[1])
        a0 = math.atan2(p0[1] - c[1], p0[0] - c[0])
        a1 = math.atan2(p1[1] - c[1], p1[0] - c[0])
        sw = (a1 - a0) % (2 * math.pi) if mode == 3 else (a0 - a1) % (2 * math.pi)
        if sw < 1e-9:
            sw = 2 * math.pi
        dth = 2 * math.acos(max(-1.0, 1 - tol / max(r, 1e-9))) if r > tol else math.pi / 2
        n = max(2, int(math.ceil(sw / dth)))
        if step:
            n = max(n, int(math.ceil(r * sw / step)))
        t = np.linspace(0, 1, n + 1)
        a = a0 + (1 if mode == 3 else -1) * sw * t
        return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a), p0[2] + (p1[2] - p0[2]) * t], 1)
    n = 1
    if step:
        n = max(1, int(math.ceil(np.linalg.norm(p1[:2] - p0[:2]) / step)))
    t = np.linspace(0, 1, n + 1)[:, None]
    return p0 + (p1 - p0) * t


# ---------------------------------------------------------------- the height map --------------------------------
class Stock:
    """The sheet in setup 1's frame (X, Y over the sheet), each cell the metal's span in u, the depth from the
    rear face (0 rear .. 3 front). Setup 1 cuts from u = 0 up, setup 2 from u = 3 down."""
    def __init__(self, W, L, px):
        self.W, self.L, self.px = W, L, px
        self.nx, self.ny = int(round(W / px)), int(round(L / px))
        self.lo = np.zeros((self.nx, self.ny), np.float64)
        self.hi = np.full((self.nx, self.ny), T, np.float64)
        self.xs = (np.arange(self.nx) + 0.5) * px
        self.ys = (np.arange(self.ny) + 0.5) * px

    def copy(self):
        s = Stock.__new__(Stock)
        s.__dict__.update(self.__dict__)
        s.lo, s.hi = self.lo.copy(), self.hi.copy()
        return s

    def window(self, x0, x1, y0, y1):
        i0 = max(0, int(math.floor(x0 / self.px - 0.5))); i1 = min(self.nx - 1, int(math.ceil(x1 / self.px - 0.5)))
        j0 = max(0, int(math.floor(y0 / self.px - 0.5))); j1 = min(self.ny - 1, int(math.ceil(y1 / self.px - 0.5)))
        return i0, i1, j0, j1


def to_grid(setup, p, off=(0, 0, 0)):
    """Program point (X, Y, Z) of setup 1 or 2, its zero off by off -> (gx, gy, u of the tip)."""
    x, y, z = p[..., 0] + off[0], p[..., 1] + off[1], p[..., 2] + off[2]
    return (x, y, -z) if setup == 1 else (NC_W[0] - x, y, T + z)


NC_W = [None]


def seg_extreme(st, a, b, rad):
    """Cells within rad of the segment a -> b (gx, gy, u), and for each the tip u at the two ends of the stretch
    of the segment that covers it: returns (slice, valid mask, u_a, u_b) or None."""
    x0, x1 = min(a[0], b[0]) - rad, max(a[0], b[0]) + rad
    y0, y1 = min(a[1], b[1]) - rad, max(a[1], b[1]) + rad
    i0, i1, j0, j1 = st.window(x0, x1, y0, y1)
    if i1 < i0 or j1 < j0:
        return None
    X = st.xs[i0:i1 + 1, None]; Y = st.ys[None, j0:j1 + 1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    A = dx * dx + dy * dy
    ex, ey = X - a[0], Y - a[1]
    if A < 1e-14:
        valid = ex * ex + ey * ey <= rad * rad
        ta = np.zeros_like(valid, float); tb = np.ones_like(valid, float)
    else:
        tp = (ex * dx + ey * dy) / A
        d2 = ex * ex + ey * ey - tp * tp * A
        valid = d2 <= rad * rad
        h = np.sqrt(np.clip(rad * rad - d2, 0, None) / A)
        lo_t, hi_t = tp - h, tp + h
        valid &= (hi_t >= 0) & (lo_t <= 1)
        ta, tb = np.clip(lo_t, 0, 1), np.clip(hi_t, 0, 1)
    ua = a[2] + (b[2] - a[2]) * ta
    ub = a[2] + (b[2] - a[2]) * tb
    return (slice(i0, i1 + 1), slice(j0, j1 + 1)), valid, ua, ub


def cut_flat(st, setup, a, b):
    r = seg_extreme(st, a, b, R)
    if r is None:
        return
    sl, valid, ua, ub = r
    if setup == 1:
        u = np.maximum(ua, ub)
        st.lo[sl] = np.where(valid, np.maximum(st.lo[sl], u), st.lo[sl])
    else:
        u = np.minimum(ua, ub)
        st.hi[sl] = np.where(valid, np.minimum(st.hi[sl], u), st.hi[sl])


def collide(st, setup, a, b, rad=R):
    """How far a move's cylinder (tip and up) would go into metal, and where: (mm, gx, gy)."""
    r = seg_extreme(st, a, b, rad)
    if r is None:
        return 0.0, None
    sl, valid, ua, ub = r
    lo, hi = st.lo[sl], st.hi[sl]
    metal = valid & (lo < hi - 1e-9)
    if setup == 1:
        pen = np.where(metal, np.minimum(np.maximum(ua, ub), hi) - lo, 0.0)
    else:
        pen = np.where(metal, hi - np.maximum(np.minimum(ua, ub), lo), 0.0)
    k = np.unravel_index(np.argmax(pen), pen.shape)
    return float(pen[k]), (st.xs[sl[0]][k[0]], st.ys[sl[1]][k[1]])


def cut_cone(st, a, b, step=0.02):
    """T3, setup 1 only: 90 deg, 0.05 tip radius, edge to 1.54 up; the metal it is buried in, before cutting."""
    n = max(1, int(math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step)))
    worst = 0.0
    for t in np.linspace(0, 1, n + 1):
        p = a + (b - a) * t
        i0, i1, j0, j1 = st.window(p[0] - R, p[0] + R, p[1] - R, p[1] + R)
        X = st.xs[i0:i1 + 1, None]; Y = st.ys[None, j0:j1 + 1]
        rr = np.hypot(X - p[0], Y - p[1])
        inside = rr <= R
        sl = (slice(i0, i1 + 1), slice(j0, j1 + 1))
        lo, hi = st.lo[sl], st.hi[sl]
        metal = inside & (lo < hi - 1e-9) & (lo < p[2])
        if metal.any():
            worst = max(worst, float((p[2] - lo[metal]).max()))
        u = p[2] - np.clip(rr - T3_TIP_R, 0, None)
        st.lo[sl] = np.where(inside, np.maximum(lo, u), lo)
    return worst


def lift_slug(st, s1):
    """Kai lifts the window's slug off the tape before the turn: drop the metal around native (-15, 0) if the
    window contour has cut it free of the sheet."""
    metal = st.lo < st.hi - 1e-6
    lab, _ = ndimage.label(metal)
    gx, gy = s1.xy((-15.0, 0.0))
    k = lab[int(gx / st.px), int(gy / st.px)]
    if k == 0 or k == lab[0, 0]:
        raise RuntimeError('the window slug is not free after setup 1')
    m = lab == k
    st.lo[m], st.hi[m] = T, T
    return m.sum() * st.px ** 2


def run(st, setup, moves, off=(0, 0, 0), audit=None):
    """Cut the moves into st. audit (a dict) collects rapids into metal, T3 burial and the sweep's extent."""
    for mv in moves:
        no, tool, mode = mv[0], mv[1], mv[2]
        pts = points(mv)
        g = np.stack(to_grid(setup, pts, off), 1)
        if audit is not None:
            ex = audit.setdefault('extent', [1e9, -1e9, 1e9, -1e9])
            ex[0] = min(ex[0], g[:, 0].min()); ex[1] = max(ex[1], g[:, 0].max())
            ex[2] = min(ex[2], g[:, 1].min()); ex[3] = max(ex[3], g[:, 1].max())
        for a, b in zip(g[:-1], g[1:]):
            if setup == 1 and max(a[2], b[2]) <= 0 or setup == 2 and min(a[2], b[2]) >= T:
                continue                      # wholly over the metal's face: cuts nothing, meets nothing
            if mode == 0 and audit is not None:
                pen, where = collide(st, setup, a, b)
                if pen > audit.get('rapid', (0,))[0]:
                    audit['rapid'] = (pen, no, where)
            elif audit is not None and abs(a[0] - b[0]) + abs(a[1] - b[1]) < 1e-9 and \
                    (b[2] > a[2] if setup == 1 else b[2] < a[2]):
                pen, where = collide(st, setup, a, b)          # a straight plunge at a feed: how far into metal
                if pen > audit.get('plunge', (0,))[0]:
                    audit['plunge'] = (pen, no, where)
            if tool == 3:
                w = cut_cone(st, a, b)
                if audit is not None and w > audit.get('t3', (0,))[0]:
                    audit['t3'] = (w, no)
            else:
                cut_flat(st, setup, a, b)
    return st


# ---------------------------------------------------------------- the part --------------------------------------
def stl_tris(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('x', '<u2')]))
    return a['v'].astype(float)


def part_envelope(st, s1):
    """The STL rasterised into the grid: the part's lowest and highest u per cell, NaN off the part."""
    lo = np.full((st.nx, st.ny), np.nan); hi = np.full((st.nx, st.ny), np.nan)
    for tri in stl_tris(STL):
        g = np.array([[*s1.xy((v[0], v[1])), v[2] - REAR_Z] for v in tri])
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = g
        det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(det) < 1e-12:
            continue
        i0, i1, j0, j1 = st.window(g[:, 0].min(), g[:, 0].max(), g[:, 1].min(), g[:, 1].max())
        if i1 < i0 or j1 < j0:
            continue
        X = st.xs[i0:i1 + 1, None]; Y = st.ys[None, j0:j1 + 1]
        a = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / det
        b = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / det
        c = 1 - a - b
        m = (a >= -1e-9) & (b >= -1e-9) & (c >= -1e-9)
        if not m.any():
            continue
        Z = a * z0 + b * z1 + c * z2
        t = hi[i0:i1 + 1, j0:j1 + 1]; u = lo[i0:i1 + 1, j0:j1 + 1]
        t[m] = np.fmax(t[m], Z[m]); u[m] = np.fmin(u[m], Z[m])
    return lo, hi


def layer_prims(faces, s1):
    """The walls of each layer, in setup 1's frame, as primitives (holes kept apart as circles)."""
    out = {}
    for name in ('rear', 'front'):
        prims = []
        for f in faces[name]:
            for w in [f.outer_wire()] + list(f.inner_wires()):
                prims += NC.wire_prims(w)
        out[name] = [p.mapped(s1.xy, s1.det) for p in prims]
    holes = [s1.xy(h) for h in faces['holes']]
    return out, holes


def dist_to_prims(P, prims, holes, hole_r):
    d = np.full(len(P), np.inf)
    for p in prims:
        if p.kind == 'L':
            a, b = np.array(p.p0), np.array(p.p1)
            ab = b - a
            t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
            d = np.minimum(d, np.linalg.norm(P - (a + t[:, None] * ab), axis=1))
        else:
            c = np.array(p.c); r = p.radius()
            a0 = math.atan2(p.p0[1] - c[1], p.p0[0] - c[0]); sw = p.sweep()
            phi = np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0])
            par = ((phi - a0) * (1 if p.ccw else -1)) % (2 * math.pi)
            on = par <= sw
            dd = np.where(on, np.abs(np.linalg.norm(P - c, axis=1) - r),
                          np.minimum(np.linalg.norm(P - np.array(p.p0), axis=1),
                                     np.linalg.norm(P - np.array(p.p1), axis=1)))
            d = np.minimum(d, dd)
    for h in holes:
        d = np.minimum(d, np.abs(np.linalg.norm(P - np.array(h), axis=1) - hole_r))
    return d


def wall_check(st, plo, phi, moves_by_setup, faces, s1):
    """Every T1 feed move's tool centre against the walls of each layer it reaches below: R - distance."""
    prims, holes = layer_prims(faces, s1)
    present = ~np.isnan(plo)
    RL = NC.B.PLATE_RELIEF                           # the rear layer's thickness: 1.5 at 3.0, 0.5 at 2.0
    in_rear = present & (plo < RL - 0.01)
    in_front = present & (phi > RL + 0.01)
    res = {}
    for setup, moves in moves_by_setup:
        for name, sel in (('rear', (lambda u: u > 1e-3) if setup == 1 else (lambda u: u < RL - 1e-3)),
                          ('front', (lambda u: u > RL + 1e-3) if setup == 1 else (lambda u: u < T - 0.4))):   # the top 0.4: ear planes
            P = []
            for mv in moves:
                if mv[1] != 1 or mv[2] == 0:
                    continue
                p = points(mv, step=0.01)
                g = np.stack(to_grid(setup, p), 1)
                g = g[sel(g[:, 2])]
                if len(g):
                    P.append(g)
            if not P:
                continue
            P = np.concatenate(P)
            ii = np.clip((P[:, 0] / st.px - 0.5).round().astype(int), 0, st.nx - 1)
            jj = np.clip((P[:, 1] / st.px - 0.5).round().astype(int), 0, st.ny - 1)
            inside = (in_rear if name == 'rear' else in_front)[ii, jj]
            d = dist_to_prims(P[:, :2], prims[name], holes, NC.HOLE_D / 2)
            oc = np.where(inside, R + d, R - d)
            k = int(np.argmax(oc))
            res[(setup, name)] = (float(oc[k]), int(inside.sum()), len(P), tuple(P[k, :2]))
    return res


# ---------------------------------------------------------------- reports ---------------------------------------
def native(s1, gx, gy):
    return (gy - s1.oy, gx - s1.W / 2)          # (x up the module, y across)


def compare(st, plo, phi, s1):
    """Overcut (metal removed that the part has) and stock left on the part, away from the walls (2 cells), with
    where; walls are the wall check's job."""
    present = ~np.isnan(plo)
    metal = st.lo < st.hi - 1e-6
    lo = np.where(metal, st.lo, np.nan); hi = np.where(metal, st.hi, np.nan)
    jump = np.zeros_like(present)
    for arr in (plo, phi):
        a = np.nan_to_num(arr, nan=-9.0)
        for ax in (0, 1):
            d = np.abs(np.diff(a, axis=ax)) > 0.06
            if ax == 0:
                jump[1:, :] |= d; jump[:-1, :] |= d
            else:
                jump[:, 1:] |= d; jump[:, :-1] |= d
    edge = present ^ ndimage.binary_erosion(present)
    band = ndimage.binary_dilation(edge | jump, iterations=2)
    X, Y = np.meshgrid(st.xs, st.ys, indexing='ij')
    xn, yn = native(s1, X, Y)
    foot = (xn <= -7.8) & ((xn ** 2 + yn ** 2 <= 33.7 ** 2) | ((xn >= -19.2) & (np.abs(yn) >= 26) & (np.abs(yn) <= 47.5)))
    on_part = (foot | present) & ~band
    over = np.where(present & metal, np.fmax(lo - plo, phi - hi), np.where(present, phi - plo, np.nan))
    left = np.where(present & metal, np.fmax(plo - lo, hi - phi), np.where(metal, hi - lo, 0.0))
    over_i = np.where(on_part & present, over, np.nan)
    left_i = np.where(on_part, left, np.nan)
    rep = {}
    for key, arr in (('overcut', over_i), ('left', left_i)):
        k = np.unravel_index(np.nanargmax(arr), arr.shape)
        rep[key] = (float(arr[k]), native(s1, X[k], Y[k]), float(plo[k]) if present[k] else None)
        rep[key + '_cells_over_0.02'] = int(np.nansum(arr > 0.02))
    # where stock over 0.005 is left, in clusters
    lab, n = ndimage.label(np.nan_to_num(left_i) > 0.005)
    cl = []
    for i in range(1, n + 1):
        m = lab == i
        k = np.unravel_index(np.argmax(np.where(m, left_i, -1)), m.shape)
        cl.append((float(left_i[k]), int(m.sum()), native(s1, X[k], Y[k])))
    rep['left_clusters'] = sorted(cl, reverse=True)[:8]
    band_over = np.where(band & present, over, np.nan)
    rep['band_overcut'] = float(np.nanmax(band_over))
    return rep


def static_checks(path, setup, W, L):
    out = []
    worst = {'sheet': 1e9, 'clamp': 1e9}
    for mv in parse(path):
        no, tool, mode, p0, p1, c, f = mv
        if mode == 0:
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 1e-6 and min(p0[2], p1[2]) < NC.Z_TRAV - 1e-9:
                out.append('line %d: rapid in XY below Z%.1f' % (no, NC.Z_TRAV))
            if p1[2] < p0[2] and p1[2] < NC.Z_NEAR - 1e-9:
                out.append('line %d: rapid down below Z%.1f' % (no, NC.Z_NEAR))
        if tool == 3 and min(p0[2], p1[2]) < -T3_EDGE:
            out.append('line %d: T3 below Z-%.2f' % (no, T3_EDGE))
        pts = points(mv)
        gx = pts[:, 0] if setup == 1 else W - pts[:, 0]
        worst['sheet'] = min(worst['sheet'], (gx - R).min(), (W - gx - R).min())
        worst['clamp'] = min(worst['clamp'], (pts[:, 1] - R - NC.CLAMP_BAND).min(),
                             (L - NC.CLAMP_BAND - pts[:, 1] - R).min())
    return out, worst


def render(st, plo, phi, s1, path):
    """Rear and front, each as seen from that face: simulated (left) beside the part (right); depth from that face
    shaded, light at the face, dark at 3 mm, background where there is no metal."""
    i0, i1, j0, j1 = st.window(s1.W / 2 - 52, s1.W / 2 + 52, s1.oy - 37, s1.oy - 3)
    sl = (slice(i0, i1 + 1), slice(j0, j1 + 1))
    metal = st.lo < st.hi - 1e-6
    present = ~np.isnan(plo)

    def shade(depth, mask, mirror):
        d = np.clip(np.nan_to_num(depth), 0, T) / T
        rgb = np.stack([235 - 175 * d, 225 - 150 * d, 200 - 90 * d], -1)
        rgb[~mask] = (40, 44, 52)
        img = rgb[sl].transpose(1, 0, 2)[::-1]            # rows: Y up
        if mirror:
            img = img[:, ::-1]
        return img.astype(np.uint8)
    panels = [[shade(st.lo, metal, False), shade(plo, present, False)],
              [shade(T - st.hi, metal, True), shade(T - phi, present, True)]]
    h, w = panels[0][0].shape[:2]
    pad, top = 16, 26
    im = Image.new('RGB', (2 * w + 3 * pad, 2 * (h + top) + 2 * pad), (255, 255, 255))
    dr = ImageDraw.Draw(im)
    titles = [['REAR face, setup 1 view: simulated', 'REAR face: part (STL)'],
              ['FRONT face, setup 2 view: simulated', 'FRONT face: part (STL)']]
    for r in range(2):
        for c in range(2):
            x0, y0 = pad + c * (w + pad), pad + r * (h + top) + top
            im.paste(Image.fromarray(panels[r][c]), (x0, y0))
            dr.text((x0, y0 - 18), titles[r][c] + '   depth from this face: light 0 .. dark %.1f mm' % T, fill=(0, 0, 0))
    im.save(path)


def times(path, changes):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        tot = nc_time.report(path, per_section=True)
    m = sum(v[1] for v in tot.values())
    return m, m + changes, buf.getvalue()


def main(W=None, L=None, px=0.05, audit=True):
    W = NC.SHEET[0] if W is None else W
    L = NC.SHEET[1] if L is None else L
    NC_W[0] = W
    faces = NC.part_faces()
    s1 = NC.Setup(1, W, L)
    m1, m2 = parse(NC.P1), parse(NC.P2)
    ok = True

    print('== static and travel')
    for path, setup in ((NC.P1, 1), (NC.P2, 2)):
        bad, worst = static_checks(path, setup, W, L)
        ok &= not bad and worst['sheet'] >= 2 and worst['clamp'] >= 0.5
        print('  %s: %s; tool edge >= %.2f inside the X edges, >= %.2f clear of the clamp bands'
              % (os.path.basename(path), '; '.join(bad[:5]) or 'rapids in XY at Z>=2, rapids down to Z>=1, '
                 'T3 within its edge', worst['sheet'], worst['clamp']))

    print('== simulation, grid %.3f' % px)
    st = Stock(W, L, px)
    a1, a2 = {}, {}
    run(st, 1, m1, audit=a1)
    if getattr(NC, 'ONE', False):                    # one setup (2026-12-09): no turn; the slug stays on the tape
        print('  one setup: an empty setup 1, the window slug lifted off at the end')
    else:
        print('  slug lifted off before the turn: %.0f mm2' % lift_slug(st, s1))
    after1 = st.copy()
    run(st, 2, m2, audit=a2)
    if getattr(NC, 'ONE', False):
        print('  window slug lifted off after the program: %.0f mm2' % lift_slug(st, s1))
    for n, a in ((1, a1), (2, a2)):
        print('  setup %d: rapid into metal %.3f%s; straight plunges at a feed into metal %.3f%s%s' % (
            n, a.get('rapid', (0,))[0], ' at line %d' % a['rapid'][1] if 'rapid' in a else '',
            a.get('plunge', (0,))[0], ' at line %d' % a['plunge'][1] if 'plunge' in a else '',
            '; T3 buried at most %.3f (edge %.2f) at line %d' % (a['t3'][0], T3_EDGE, a['t3'][1]) if 't3' in a else ''))
        ok &= a.get('rapid', (0,))[0] <= 1e-6 and a.get('t3', (0,))[0] <= T3_EDGE
    plo, phi = part_envelope(st, s1)
    rep = compare(st, plo, phi, s1)
    print('  overcut off the walls: max %.4f at native x %.2f y %.2f; cells over 0.02: %d' % (
        rep['overcut'][0], *rep['overcut'][1], rep['overcut_cells_over_0.02']))
    print('  stock left on the part off the walls: max %.4f at native x %.2f y %.2f; cells over 0.02: %d' % (
        rep['left'][0], *rep['left'][1], rep['left_cells_over_0.02']))
    for v, n, (x, y) in rep['left_clusters']:
        print('    left %.4f over %d cells near native x %.2f y %.2f' % (v, n, x, y))
    print('  (within 2 cells of a wall the grid decides; the wall check below is exact there: grid max %.3f)'
          % rep['band_overcut'])
    ok &= rep['overcut'][0] <= 0.02

    print('== walls: T1 tool centres against the exact wall curves (R - distance; > 0 is overcut)')
    wc = wall_check(st, plo, phi, ((1, m1), (2, m2)), faces, s1)
    for (setup, name), (oc, n_in, n, p) in sorted(wc.items()):
        x, y = native(s1, *p)
        print('  setup %d vs the %s layer: max %.4f at native x %.2f y %.2f (%d points, %d inside the metal)'
              % (setup, name, oc, x, y, n, n_in))
        ok &= oc <= 0.02 and n_in == 0

    if audit:
        print('== offset audit: zero off by +-0.5 X, +-0.5 Y, -0.5 Z')
        offs = [(dx, dy, dz) for dz in (0.0, -0.5) for dx in (-0.5, 0.0, 0.5) for dy in (-0.5, 0.0, 0.5)]
        for setup, moves, base in ((1, m1, None), (2, m2, after1)):
            if getattr(NC, 'ONE', False) and setup == 1:
                continue                             # the empty setup 1 of a one-setup plate
            worst = (0, None, None)
            ext = [1e9, -1e9, 1e9, -1e9]
            t3w = 0
            plunge = (0, None, None)
            for off in offs:
                s = Stock(W, L, px) if base is None else base.copy()
                a = {}
                run(s, setup, moves, off, audit=a)
                r = a.get('rapid', (0, None, None))
                if r[0] > worst[0]:
                    worst = (r[0], r[1], off)
                e = a['extent']
                ext = [min(ext[0], e[0]), max(ext[1], e[1]), min(ext[2], e[2]), max(ext[3], e[3])]
                t3w = max(t3w, a.get('t3', (0,))[0])
                pl = a.get('plunge', (0, None))
                if pl[0] > plunge[0]:
                    plunge = (pl[0], pl[1], off)
            sheet = min(ext[0] - R, W - ext[1] - R)
            clamp = min(ext[2] - R - NC.CLAMP_BAND, L - NC.CLAMP_BAND - ext[3] - R)
            print('  setup %d, %d offsets: worst rapid into metal %.3f%s; tool edge >= %.2f inside the X edges, '
                  '>= %.2f clear of the clamp bands%s; straight feed plunges into metal %.3f%s' % (
                      setup, len(offs), worst[0], ' (line %s, off %s)' % (worst[1], worst[2]) if worst[1] else '',
                      sheet, clamp, '; T3 buried at most %.3f' % t3w if setup == 1 else '',
                      plunge[0], ' (line %s, off %s)' % (plunge[1], plunge[2]) if plunge[1] else ''))
            ok &= worst[0] <= 0.1 and clamp > 0 and sheet > 0

    print('== time, rapids at 1200, 1 min a tool change')
    for path, ch in (((NC.P2, 1),) if getattr(NC, 'ONE', False) else ((NC.P1, 2), (NC.P2, 1))):
        m, tot, txt = times(path, ch)
        print('  %s: %.1f min moving + %d tool change(s) = %.1f min' % (os.path.basename(path), m, ch, tot))
        print('    ' + '\n    '.join(txt.strip().splitlines()[1:]))

    png = os.path.join(HERE, 'sim.png')
    render(st, plo, phi, s1, png)
    print('wrote', os.path.relpath(png, NC.GIZMO))
    print('ALL CHECKS PASS' if ok else 'SOME CHECKS FAIL')
    return ok


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheet', nargs=2, type=float, metavar=('W', 'L'), default=NC.SHEET[:2])
    ap.add_argument('--px', type=float, default=0.05)
    ap.add_argument('--no-audit', action='store_true')
    a = ap.parse_args()
    main(a.sheet[0], a.sheet[1], a.px, not a.no_audit)
