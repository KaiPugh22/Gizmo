"""
Design D ("pierced moons and sun") for the pendant's two aluminium inlays, as the CNC job reads it. README.md beside
this file, "Where the geometry comes from".

Everything comes from hardware/cad/pendant/inlays: the outlines and where they sit on the blank from inlays.json, the
features from engravings.design_D(). The two kinds of moon shading are lambdas there, so each is fitted here as an exact
analytic shape (a half disc or a crescent of two circles) and checked cell by cell against the lambda's own mask
before anything uses it. Imported by inlays_nc.py and inlays_check.py; not a program of its own.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
CAD = os.path.join(GIZMO, 'hardware', 'cad', 'pendant', 'inlays')
sys.path.insert(0, CAD)
import engravings as E  # noqa: E402

TIP_R = E.T2.tip / 2                     # 0.15: T2's flat tip
TAN15 = E.T2.tan
CRESCENT_R2 = 0.98                       # engravings.design_D: the dark disc is rho * 0.98 (checked below)


def load():
    """The two inlays: size, corner radius, centre on the blank, and design D's features in analytic form."""
    rec = json.load(open(os.path.join(CAD, 'inlays.json')))
    parts = {p['name']: p for p in rec['stock']['blank']['parts']}
    out = []
    for i in rec['inlays']:
        p = parts[i['name']]
        inl = E.Inlay(i)
        feats = E.design_D(inl)
        F = dict(holes=[], fills=[], lines=[])
        for f in feats:
            if f[0] == 'through':
                cx, cy, r = f[2]
                F['holes'].append(dict(c=(cx, cy), r=r, group=f[-1]))
            elif f[0] == 'fill':
                F['fills'].append(dict(shape=fit_shape(f[2]), depth=float(f[3]), group=f[-1], fn=f[2]))
            elif f[0] == 'line':
                pts = [tuple(map(float, q)) for q in f[2]]
                d = f[3]
                ds = [float(d)] * len(pts) if np.isscalar(d) else [float(v) for v in d]
                F['lines'].append(dict(pts=pts, depths=ds, group=f[-1]))
            else:
                raise SystemExit('design D has a feature this job does not cut: %s' % f[0])
        out.append(dict(name=i['name'], w=i['w'], h=i['h'], r=i['r'], t=i['t'],
                        x0=p['x0'], y0=p['y0'], cx=p['x0'] + i['w'] / 2, cy=p['y0'] + i['h'] / 2, feats=F))
    for q in out:
        for fl in q['feats']['fills']:
            verify_shape(fl['shape'], fl['fn'])
    return rec, out


# ------------------------------------------------------------------------------------------- the moon shadings
def fit_shape(fn):
    """design_D's lit-part lambdas: (cx, s) is a half disc facing -s, (cx, s, off) a crescent. rho from the closure."""
    dflt = fn.__defaults__
    free = dict(zip(fn.__code__.co_freevars, [c.cell_contents for c in fn.__closure__]))
    rho = float(free['rho'])
    if len(dflt) == 2:
        cx, s = dflt
        return dict(kind='halfdisc', c=(float(cx), 0.0), rho=rho, u=(-float(s), 0.0))
    cx, s, off = dflt
    return dict(kind='crescent', c1=(float(cx), 0.0), r1=rho, c2=(float(cx + s * off), 0.0), r2=rho * CRESCENT_R2)


def inside(shape, X, Y):
    if shape['kind'] == 'halfdisc':
        cx, cy = shape['c']
        ux, uy = shape['u']
        return (np.hypot(X - cx, Y - cy) <= shape['rho']) & ((X - cx) * ux + (Y - cy) * uy >= 0)
    (ax, ay), (bx, by) = shape['c1'], shape['c2']
    return (np.hypot(X - ax, Y - ay) <= shape['r1']) & (np.hypot(X - bx, Y - by) > shape['r2'])


def verify_shape(shape, fn, g=0.005):
    """The analytic shape against the design's own lambda on a fine grid: every cell that differs must sit on the
    boundary (within one cell of it). Raises otherwise."""
    c = shape['c'] if shape['kind'] == 'halfdisc' else shape['c1']
    R = shape['rho'] if shape['kind'] == 'halfdisc' else shape['r1']
    xs = np.arange(c[0] - R - 0.1, c[0] + R + 0.1, g)
    ys = np.arange(c[1] - R - 0.1, c[1] + R + 0.1, g)
    X, Y = np.meshgrid(xs, ys)
    a, b = inside(shape, X, Y), fn(X, Y)
    bad = a != b
    if bad.any():
        d = dist(shape, X[bad], Y[bad], signed=True)
        if np.abs(d).max() > g * 1.5:
            raise SystemExit('the fitted %s does not match design D (%.4f off)' % (shape['kind'], np.abs(d).max()))
    return int(bad.sum())


def boundary(shape, delta=0.0):
    """The shape offset inward by delta as a closed loop, counter-clockwise: a list of ('A', c, r, a0, sweep) and
    ('L', p0, p1), or None when the offset is empty."""
    if shape['kind'] == 'halfdisc':
        c, rho, u = np.array(shape['c']), shape['rho'], np.array(shape['u'])
        r = rho - delta
        if r <= delta + 1e-9:
            return None
        th = math.acos(delta / r)
        au = math.atan2(u[1], u[0])
        a0 = au - th
        v = np.array([-u[1], u[0]])
        half = math.sqrt(r * r - delta * delta)
        p_top = c + delta * u + half * v
        p_bot = c + delta * u - half * v
        return [('A', tuple(c), r, a0, 2 * th), ('L', tuple(p_top), tuple(p_bot))]
    c1, c2 = np.array(shape['c1']), np.array(shape['c2'])
    r1, r2 = shape['r1'] - delta, shape['r2'] + delta
    d = float(np.hypot(*(c2 - c1)))
    if r1 <= 0 or d + r1 <= r2 + 1e-9 or r1 + r2 <= d:
        return None
    e = (c2 - c1) / d
    v = np.array([-e[1], e[0]])
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(r1 * r1 - a * a, 0.0))
    P, Q = c1 + a * e + h * v, c1 + a * e - h * v
    # outer arc on circle 1, CCW, through the far side (-e); then the inner arc on circle 2, clockwise, back
    aP, aQ = math.atan2(*(P - c1)[::-1]), math.atan2(*(Q - c1)[::-1])
    s1 = (aP - aQ) % (2 * math.pi)                            # CCW from Q to P
    far = math.atan2(-e[1], -e[0])
    if ((far - aQ) % (2 * math.pi)) <= s1:
        outer, start, end = ('A', tuple(c1), r1, aQ, s1), Q, P
    else:
        outer, start, end = ('A', tuple(c1), r1, aP, (aQ - aP) % (2 * math.pi)), P, Q
    b0 = math.atan2(*(end - c2)[::-1])
    b1 = math.atan2(*(start - c2)[::-1])
    sweep = -((b0 - b1) % (2 * math.pi))                     # clockwise from end back to start
    if abs(sweep) > math.pi:                                  # the short way: the arc of circle 2 inside circle 1
        sweep = (b1 - b0) % (2 * math.pi) - 2 * math.pi
    inner = ('A', tuple(c2), r2, b0, sweep)
    return [outer, inner]


def inradius(shape):
    if shape['kind'] == 'halfdisc':
        return shape['rho'] / 2
    d = math.dist(shape['c1'], shape['c2'])
    return (shape['r1'] + d - shape['r2']) / 2


def _seg_dist(X, Y, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = np.zeros_like(X) if L2 < 1e-18 else np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1)
    return np.hypot(X - (ax + t * dx), Y - (ay + t * dy))


def _arc_dist(X, Y, c, r, a0, sw):
    phi = np.arctan2(Y - c[1], X - c[0])
    if sw >= 0:
        rel = (phi - a0) % (2 * math.pi)
        on = rel <= sw
    else:
        rel = (a0 - phi) % (2 * math.pi)
        on = rel <= -sw
    rad = np.abs(np.hypot(X - c[0], Y - c[1]) - r)
    p0 = (c[0] + r * math.cos(a0), c[1] + r * math.sin(a0))
    p1 = (c[0] + r * math.cos(a0 + sw), c[1] + r * math.sin(a0 + sw))
    ends = np.minimum(np.hypot(X - p0[0], Y - p0[1]), np.hypot(X - p1[0], Y - p1[1]))
    return np.where(on, rad, ends)


def dist(shape, X, Y, signed=False):
    """Exact distance to the shape's boundary; 0 inside unless signed (then negative inside)."""
    b = boundary(shape)
    d = np.full(np.shape(X), np.inf)
    for el in b:
        if el[0] == 'A':
            d = np.minimum(d, _arc_dist(X, Y, el[1], el[2], el[3], el[4]))
        else:
            d = np.minimum(d, _seg_dist(X, Y, el[1], el[2]))
    ins = inside(shape, X, Y)
    if signed:
        return np.where(ins, -d, d)
    return np.where(ins, 0.0, d)


def prof(r):
    """T2's cone: height over the tip at r from the axis (engravings.Tool.prof)."""
    return np.maximum(r - TIP_R, 0.0) / TAN15


# ------------------------------------------------------------------------------------------- the design's depth
def rrect_inside(X, Y, w, h, r):
    hx, hy = w / 2 - r, h / 2 - r
    q = np.hypot(np.maximum(np.abs(X) - hx, 0), np.maximum(np.abs(Y) - hy, 0))
    return q <= r


def design_depth(q, X, Y):
    """Design D's depth (mm, >= 0) at points X, Y of inlay q's own frame, with exact distances (the formulas of
    engravings.render, without its 0.025 raster), and the through mask."""
    F = q['feats']
    D = np.zeros(np.shape(X))
    thru = np.zeros(np.shape(X), bool)
    for hl in F['holes']:
        thru |= np.hypot(X - hl['c'][0], Y - hl['c'][1]) <= hl['r']
    for fl in F['fills']:
        D = np.maximum(D, fl['depth'] - prof(dist(fl['shape'], X, Y)))
    for ln in F['lines']:
        pts, ds = ln['pts'], ln['depths']
        if len(pts) == 1:
            pts, ds = [pts[0], pts[0]], [ds[0], ds[0]]
        for a, b, da, db in zip(pts[:-1], pts[1:], ds[:-1], ds[1:]):
            ax, ay = a
            dx, dy = b[0] - ax, b[1] - ay
            L2 = dx * dx + dy * dy
            t = np.zeros_like(X) if L2 < 1e-18 else np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1)
            r = np.hypot(X - (ax + t * dx), Y - (ay + t * dy))
            D = np.maximum(D, da + (db - da) * t - prof(r))
    D = np.maximum(D, 0)
    ins = rrect_inside(X, Y, q['w'], q['h'], q['r'])
    return np.where(ins, D, 0.0), thru & ins, ins


def envelope(q, X, Y, ds=0.005):
    """What a 0.3-tip 30 deg V following design D's features at their design depths really cuts: the lines' depth is
    the highest of the cone over every position along the stroke (sampled every ds), not only at the closest point as
    engravings.render draws it. They differ on a taper by up to its slope x the tip radius 0.15 (README, "The short
    rays"). Fills and holes as design_depth."""
    D, thru, ins = design_depth(q, X, Y)
    E = np.zeros(np.shape(X))
    for fl in q['feats']['fills']:
        E = np.maximum(E, fl['depth'] - prof(dist(fl['shape'], X, Y)))
    for ln in q['feats']['lines']:
        pts, dd = ln['pts'], ln['depths']
        if len(pts) == 1:
            pts, dd = [pts[0], pts[0]], [dd[0], dd[0]]
        for a, b, da, db in zip(pts[:-1], pts[1:], dd[:-1], dd[1:]):
            box = ((X > min(a[0], b[0]) - 0.3) & (X < max(a[0], b[0]) + 0.3) &
                   (Y > min(a[1], b[1]) - 0.3) & (Y < max(a[1], b[1]) + 0.3))
            if not box.any():
                continue
            bx, by = X[box], Y[box]
            eb = E[box]
            n = max(1, int(math.ceil(math.dist(a, b) / ds)))
            for t in np.linspace(0, 1, n + 1):
                px, py, z = a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), da + t * (db - da)
                eb = np.maximum(eb, z - prof(np.hypot(bx - px, by - py)))
            E[box] = eb
    E = np.where(ins, np.maximum(E, 0), 0.0)
    return D, E, thru, ins
