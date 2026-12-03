"""Raster geometry for the crest layout: round offsets and closings of outlines
as signed distance fields, an outward-only notch smoother, a top-down z-buffer of a triangle mesh, and a small
canvas that draws the eye as it is seen from the front.

numpy, scipy and PIL - the CAD venv has no shapely and no matplotlib.
"""
import json
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

RES = 0.05

def area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum())


def ccw(p):
    p = np.asarray(p, float)
    return p if area(p) > 0 else p[::-1].copy()


def resample(p, n):
    p = np.asarray(p, float)
    q = np.vstack([p, p[:1]])
    seg = np.linalg.norm(np.diff(q, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    t = np.linspace(0.0, s[-1], n, endpoint=False)
    return np.column_stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])])


def rot(p, deg):
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    return np.asarray(p, float) @ np.array([[c, s], [-s, c]])


class Field:
    """A signed distance field over a box: negative inside."""

    def __init__(self, lo, hi, res=RES):
        self.res = res
        self.lo = np.asarray(lo, float)
        self.nx = int(math.ceil((hi[0] - lo[0]) / res)) + 1
        self.ny = int(math.ceil((hi[1] - lo[1]) / res)) + 1
        self.sd = None

    def mask_of(self, polys):
        im = Image.new('1', (self.nx, self.ny), 0)
        dr = ImageDraw.Draw(im)
        for p in polys:
            q = (np.asarray(p, float) - self.lo) / self.res
            dr.polygon([tuple(v) for v in q], fill=1)
        return np.array(im, bool)

    def from_mask(self, m):
        self.sd = (ndimage.distance_transform_edt(~m) - ndimage.distance_transform_edt(m)) * self.res
        # the two transforms each measure to the nearest pixel CENTRE of the other set
        self.sd += np.where(m, 0.5, -0.5) * self.res
        return self

    def from_polys(self, polys):
        return self.from_mask(self.mask_of(polys))

    def closed(self, r):
        """Morphological closing by a disc of radius r."""
        grown = self.sd <= r
        f = Field.__new__(Field)
        f.res, f.lo, f.nx, f.ny = self.res, self.lo, self.nx, self.ny
        f.from_mask(grown)
        f.from_mask(f.sd <= -r)
        return f

    def at(self, pts):
        q = (np.asarray(pts, float) - self.lo) / self.res
        return ndimage.map_coordinates(self.sd, [q[:, 1], q[:, 0]], order=1, mode='nearest')

    def contour(self, level=0.0, n=None):
        """Closed contours of sd == level, longest first, CCW, in mm."""
        F = self.sd - level
        ins = F < 0
        pts = {}
        # horizontal edges (j, i)-(j, i+1), key ('h', j, i); vertical (j, i)-(j+1, i), key ('v', j, i)
        hj, hi_ = np.nonzero(ins[:, :-1] != ins[:, 1:])
        for j, i in zip(hj, hi_):
            a, b = F[j, i], F[j, i + 1]
            pts[('h', j, i)] = (i + a / (a - b), float(j))
        vj, vi = np.nonzero(ins[:-1, :] != ins[1:, :])
        for j, i in zip(vj, vi):
            a, b = F[j, i], F[j + 1, i]
            pts[('v', j, i)] = (float(i), j + a / (a - b))
        # each cell (j, i) links the crossings on its four edges
        link = {}
        cells = set()
        for (k, j, i) in pts:
            if k == 'h':
                cells.add((j, i)); cells.add((j - 1, i))
            else:
                cells.add((j, i)); cells.add((j, i - 1))
        for (j, i) in cells:
            if j < 0 or i < 0 or j >= self.ny - 1 or i >= self.nx - 1:
                continue
            e = [k for k in (('h', j, i), ('v', j, i + 1), ('h', j + 1, i), ('v', j, i)) if k in pts]
            if len(e) == 2:
                pairs = [(e[0], e[1])]
            elif len(e) == 4:
                pairs = [(e[0], e[1]), (e[2], e[3])]
            else:
                continue
            for a, b in pairs:
                link.setdefault(a, []).append(b)
                link.setdefault(b, []).append(a)
        loops, seen = [], set()
        for start in link:
            if start in seen or len(link[start]) != 2:
                continue
            loop, prev, cur = [], None, start
            while cur is not None and cur not in seen:
                seen.add(cur)
                loop.append(pts[cur])
                nxt = [k for k in link[cur] if k != prev]
                prev, cur = cur, (nxt[0] if nxt else None)
                if cur == start:
                    break
            if len(loop) > 8:
                p = np.array(loop) * self.res + self.lo
                loops.append(ccw(p))
        loops.sort(key=lambda p: -abs(area(p)))
        if n:
            loops = [resample(p, n) for p in loops]
        return loops


def field_of(polys, pad=6.0, res=RES):
    allp = np.vstack([np.asarray(p, float) for p in polys])
    f = Field(allp.min(0) - pad, allp.max(0) + pad, res)
    return f.from_polys(polys)


def grow(poly, d, n=240, res=RES, close=0.0):
    f = field_of([poly], pad=abs(d) + close + 3.0, res=res)
    if close > 0:
        f = f.closed(close)
    return f.contour(d, n)[0]


def _blur(q, perim, lam0):
    """Low-pass a closed, evenly sampled loop along its length with gain exp(-(lam0*k)^4)
    (k in cycles/mm): 0.37 at wavelength lam0, 0.94 at twice that.  A Gaussian would do
    the same job but also shrinks every curve (by sigma^2/2R); the fourth power leaves
    the large curves where they are."""
    n = len(q)
    k = np.fft.fftfreq(n, d=perim / n)
    z = np.fft.ifft(np.fft.fft(q[:, 0] + 1j * q[:, 1]) * np.exp(-(lam0 * k) ** 4))
    return np.column_stack([z.real, z.imag])


def smooth_outward(poly, width, hull_near=0.6, hull_far=1.0, slack=0.15, step=0.1, iters=400):
    """Fill the notches in the convex stretches of a closed outline, never moving any
    of it inward.  `width` (mm) is the notch width the fill is sized for; see
    docs/crest-smoothing.md for why 4.

    The outline is sampled evenly and each sample may move only straight out along its
    own normal, by h >= 0.  Each pass low-passes the curve along its length (_blur, scale
    2*width) and sets every h to how far out the blurred curve stands on that
    sample's normal, or 0 if it has gone inside.  A blur alone shaves every convex
    part, tips included; the h >= 0 floor puts those back, so the fixed point is a
    smooth curve that touches the outline's crests and bridges its notches, and the
    samples cannot slide off a tip.  Bridging would also fill the genuine hollows (the
    mouth of a crescent, the valleys of a star), so h is applied in full only within
    `hull_near` mm of the outline's convex hull and faded to nothing by `hull_far`: a
    notch in an edge that is meant to be convex is shallow against the hull, a mouth or
    a valley is not.  Returns the outline as even samples, CCW.
    """
    from scipy.spatial import ConvexHull
    p0 = ccw(np.asarray(poly, float))
    q0 = resample(p0, max(int(round(perimeter(p0) / step)), 64))
    per = perimeter(q0)
    m = _blur(q0, per, 1.0)                               # a quiet tangent to take normals from
    t = np.roll(m, -1, 0) - np.roll(m, 1, 0)
    t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-12)[:, None]
    nrm = np.column_stack([t[:, 1], -t[:, 0]])            # outward, the loop being CCW
    hull = ccw(q0[ConvexHull(q0).vertices])
    fh = field_of([hull], pad=3.0)
    gh = np.column_stack([(fh.at(q0 + [1e-3, 0]) - fh.at(q0 - [1e-3, 0])), (fh.at(q0 + [0, 1e-3]) - fh.at(q0 - [0, 1e-3]))]) / 2e-3
    ngh = np.maximum((gh * nrm).sum(1), 0.3)               # how fast the hull's distance grows along the normal
    hh = np.zeros(len(q0))
    for _ in range(iters):
        g = _blur(q0 + hh[:, None] * nrm, per, 2.0 * width)
        hh = np.maximum(((g - q0) * nrm).sum(1), 0.0)
        hh -= np.maximum(fh.at(q0 + hh[:, None] * nrm) - slack, 0.0) / ngh   # and never out past the hull
        hh = np.maximum(hh, 0.0)
    depth = -field_of([hull], pad=3.0).at(q0)             # how far inside the hull each sample is
    u = np.clip((depth - hull_near) / (hull_far - hull_near), 0.0, 1.0)
    w = 1.0 - u * u * (3.0 - 2.0 * u)
    w = _blur(np.column_stack([w, w]), per, 2.0 * width)[:, 0].clip(0.0, 1.0)
    return ccw(q0 + (w * hh)[:, None] * nrm)


def mouth_ends(p):
    """Indices into p of the two ends of the hull edge that the outline sags furthest behind."""
    n = len(p)
    order = sorted(range(n), key=lambda i: (p[i, 0], p[i, 1]))

    def turn(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def half(idx):
        h = []
        for i in idx:
            while len(h) >= 2 and turn(p[h[-2]], p[h[-1]], p[i]) <= 0:
                h.pop()
            h.append(i)
        return h[:-1]

    hull = half(order) + half(order[::-1])
    best = (-1.0, None)
    for a, b in zip(hull, hull[1:] + hull[:1]):
        e = p[b] - p[a]
        if np.linalg.norm(e) < 1e-9:
            continue
        fwd = [(a + k) % n for k in range(1, (b - a) % n)]
        bwd = [(b + k) % n for k in range(1, (a - b) % n)]
        idx = fwd if len(fwd) <= len(bwd) else bwd       # the outline between the two, the short way
        if not idx:
            continue
        r = p[idx] - p[a]
        depth = float(np.abs(r[:, 0] * e[1] - r[:, 1] * e[0]).max() / np.linalg.norm(e))
        if depth > best[0]:
            best = (depth, (a, b))
    return best[1]


def extend_horns(poly, reach, span=4.0, back=3.0):
    """A crescent with both horn tips drawn out `reach` further along each horn, tapering
    to nothing `span` of outline either side of the tip.  The tips are the two ends of the
    convex hull's edge across the crescent's mouth (the edge the outline falls furthest
    behind).  It only adds: why, in ../docs/crest-smoothing.md, "Horns"."""
    p = np.asarray(poly, float)
    if reach <= 0:
        return p
    n = len(p)
    tips = mouth_ends(p)
    q = np.vstack([p, p[:1]])
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])[:n]
    per = perimeter(p)
    out = p.copy()
    for t in tips:
        a = np.abs(s - s[t])
        a = np.minimum(a, per - a)                       # outline distance from the tip
        # the horn's axis: from the middle of the outline `back` either side, out to the tip
        i0 = int(np.argmin(np.abs(((s - s[t]) % per) - (per - back))))
        i1 = int(np.argmin(np.abs(((s - s[t]) % per) - back)))
        ax = p[t] - 0.5 * (p[i0] + p[i1])
        ax = ax / np.linalg.norm(ax)
        w = np.clip(1.0 - a / span, 0.0, 1.0) ** 2
        out = out + (reach * w)[:, None] * ax
    return out


def perimeter(p):
    q = np.vstack([p, p[:1]])
    return float(np.linalg.norm(np.diff(q, axis=0), axis=1).sum())


def dims(p):
    return float(np.ptp(p[:, 0])), float(np.ptp(p[:, 1]))


# --- a triangle mesh seen from in front --------------------------------------


def load(path):
    d = json.load(open(path))
    xyz = np.array(d['xyz'], float).reshape(-1, 3)
    idx = np.array(d['idx'], int).reshape(-1, 3)
    return xyz, idx


def zbuffer(xyz, idx, x0, x1, y0, y1, res):
    """Highest z over a grid.  Returns (xs, ys, Z) with Z[iy, ix], nan where empty."""
    xs = np.arange(x0, x1 + 1e-9, res)
    ys = np.arange(y0, y1 + 1e-9, res)
    Z = np.full((len(ys), len(xs)), -np.inf)
    tri = xyz[idx]
    for a, b, c in tri:
        lo = np.minimum(np.minimum(a, b), c)
        hi = np.maximum(np.maximum(a, b), c)
        i0 = max(int(np.ceil((lo[0] - x0) / res)), 0)
        i1 = min(int(np.floor((hi[0] - x0) / res)), len(xs) - 1)
        j0 = max(int(np.ceil((lo[1] - y0) / res)), 0)
        j1 = min(int(np.floor((hi[1] - y0) / res)), len(ys) - 1)
        if i1 < i0 or j1 < j0:
            continue
        X, Y = np.meshgrid(xs[i0:i1 + 1], ys[j0:j1 + 1])
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12:
            continue
        w0 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / d
        w1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9)
        z = w0 * a[2] + w1 * b[2] + w2 * c[2]
        sub = Z[j0:j1 + 1, i0:i1 + 1]
        sub[m] = np.maximum(sub[m], z[m])
    Z[~np.isfinite(Z)] = np.nan
    return xs, ys, Z


# --- pictures ----------------------------------------------------------------
class Canvas:
    def __init__(self, x0, x1, y0, y1, scale=8, bg=(30, 34, 48)):
        self.x0, self.x1, self.y0, self.y1, self.s = x0, x1, y0, y1, scale
        self.im = Image.new('RGB', (int((y1 - y0) * scale), int((x1 - x0) * scale)), bg)
        self.d = ImageDraw.Draw(self.im, 'RGBA')

    def px(self, p):
        p = np.asarray(p, float)
        return [((self.y1 - y) * self.s, (self.x1 - x) * self.s) for x, y in p]

    def poly(self, p, fill=None, outline=None, width=2):
        q = self.px(p)
        if fill:
            self.d.polygon(q, fill=fill)
        if outline:
            self.d.line(q + q[:1], fill=outline, width=width)

    def circle(self, c, r, fill=None, outline=None, width=2):
        (u, v), = self.px([c])
        k = r * self.s
        self.d.ellipse([u - k, v - k, u + k, v + k], fill=fill, outline=outline, width=width)

    def text(self, c, s, fill=(255, 255, 255)):
        (u, v), = self.px([c])
        self.d.text((u, v), s, fill=fill)

    def background(self, Z, x0, y0, res, lo=-2.0, hi=17.0):
        """Z[iy, ix] height map on the native grid -> shaded picture underlay."""
        zz = np.nan_to_num(Z, nan=-50.0)
        gy, gx = np.gradient(zz, res)
        shade = np.clip(0.8 - 0.30 * gx + 0.20 * gy, 0.25, 1.0)
        base = np.clip((zz - lo) / (hi - lo), 0, 1)
        img = np.zeros(Z.shape + (3,), np.uint8)
        for c, k in enumerate((168, 172, 180)):
            img[..., c] = np.clip(k * shade * (0.5 + 0.5 * base), 0, 255)
        img[np.isnan(Z)] = (30, 34, 48)
        pic = np.transpose(img, (1, 0, 2))[::-1, ::-1]      # rows: x descending, cols: y descending
        xs_hi = x0 + (Z.shape[1] - 1) * res
        ys_hi = y0 + (Z.shape[0] - 1) * res
        im = Image.fromarray(pic).resize((int(pic.shape[1] * res * self.s), int(pic.shape[0] * res * self.s)), Image.BILINEAR)
        self.im.paste(im, (int((self.y1 - ys_hi) * self.s), int((self.x1 - xs_hi) * self.s)))
        self.d = ImageDraw.Draw(self.im, 'RGBA')

    def save(self, path):
        self.im.save(path)
