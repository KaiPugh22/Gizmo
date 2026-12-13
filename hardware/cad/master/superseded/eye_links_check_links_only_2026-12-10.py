"""The aluminium lid links swept through the lids' range against everything near them. Usage:
    ~/.local/share/crown-cad/bin/python -I eye_links_check.py        (after eye_links_alu.py)
writes ../eye_links/check.json and prints it.

Each link is exact here: its outline from link_<side>_flat.step, extruded T about its mid-plane, its M2 head a
cylinder. Every other part is a triangle mesh, sampled every 0.04 mm on its faces, edges and corners, and posed:
    own lid      turns theta about native x (the crank is part of the lid)
    own socket   turns theta about its horn's shaft (y = HY, z = 0, along x), and the horn with it
    link + head  translate by the crank's swing, (0, -9 sin theta, 9 cos theta - 9): the parallelogram
    other lid, its socket, horn, link: their own theta, five steps over their range
    gimbal ring, pitch horn: pitch -25, 0, +25 about x
    the oak front as built (ref/eye_front_built.mesh.json), v63's frame, the four servos: fixed
theta over LIDS (third_eye_compact.py): upper -5..50, lower -50..5, in 2.5 degree steps. The same sweep runs for the
printed link (1.6 thick, v63) as the baseline. A distance below 0 is overlap (a mesh point inside the link).
"""
import json
import sys
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.normpath(os.path.join(HERE, '..'))
OUT = os.path.join(MASTER, 'eye_links')
SP = 0.05
LIDS = {'upper': (-5.0, 50.0), 'lower': (-50.0, 5.0)}
OTHER = {'upper': 'lower', 'lower': 'upper'}
NAME = {'upper': 'Upper', 'lower': 'Lower'}


def outline(which):
    from build123d import import_step, Plane, section
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepTools import BRepTools_WireExplorer
    from OCP.GCPnts import GCPnts_AbscissaPoint
    from OCP.TopAbs import TopAbs_REVERSED
    s = import_step(os.path.join(OUT, 'link_%s_flat.step' % which))
    f = max(section(s, Plane.XY.offset(1.0)).faces(), key=lambda q: q.area)
    out = []
    ex = BRepTools_WireExplorer(f.outer_wire().wrapped)
    while ex.More():
        e = ex.Current(); c = BRepAdaptor_Curve(e)
        ln = GCPnts_AbscissaPoint.Length_s(c)
        n = max(2, int(math.ceil(ln / 0.02)) + 1)
        us = np.array([GCPnts_AbscissaPoint(c, ln * k / (n - 1), c.FirstParameter()).Parameter() for k in range(n)])
        if e.Orientation() == TopAbs_REVERSED:
            us = us[::-1]
        seg = [(c.Value(u).X(), c.Value(u).Y()) for u in us]
        out += seg if not out else seg[1:]
        ex.Next()
    return np.array(out)


def sdf2(P, poly):
    """Signed distance of 2D points to a closed polygon (negative inside)."""
    A = poly; B = np.roll(poly, -1, axis=0)
    d = np.full(len(P), np.inf); inside = np.zeros(len(P), bool)
    for k in range(0, len(A), 256):
        a, b = A[k:k + 256], B[k:k + 256]
        ab = b - a
        ap = P[:, None, :] - a[None]
        t = np.clip((ap * ab[None]).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12)[None], 0, 1)
        q = a[None] + t[..., None] * ab[None]
        d = np.minimum(d, np.hypot(*(P[:, None, :] - q).transpose(2, 0, 1)).min(1))
        cond = ((a[None, :, 1] > P[:, None, 1]) != (b[None, :, 1] > P[:, None, 1]))
        xint = a[None, :, 0] + (P[:, None, 1] - a[None, :, 1]) * ab[None, :, 0] / np.where(ab[None, :, 1] == 0, 1e-12, ab[None, :, 1])
        inside ^= (cond & (P[:, None, 0] < xint)).sum(1) % 2 == 1
    return np.where(inside, -d, d)


class Link:
    def __init__(self, which, T, mid, top_cut=None):
        self.poly = outline(which)
        if top_cut is not None:          # the printed fork stops 0.15 lower
            self.poly[:, 1] = np.minimum(self.poly[:, 1], top_cut)
        self.T, self.mid = T, mid
        self.bb = (self.poly.min(0), self.poly.max(0))
        # the outline's signed distance on a 0.01 grid, 3 mm round it (EDT both ways, half a cell corrected), read
        # back by bilinear lookup: exact polygon distances per point made the sweep take hours
        from scipy.ndimage import distance_transform_edt
        sys.path.insert(0, os.path.join(MASTER, '..', '..', 'cnc', 'eye_links'))
        from links_nc import fill_mask
        self.h = h = 0.01
        self.g0 = self.bb[0] - 3.0
        W, H = [int(np.ceil(v / h)) + 1 for v in (self.bb[1] - self.bb[0] + 6.0)]
        ins = fill_mask(self.poly, self.g0[0], self.g0[1], h, W, H)
        self.grid = (distance_transform_edt(~ins) - distance_transform_edt(ins)) * h
        self.grid += np.where(ins, h / 2, -h / 2)       # cell centres to the boundary, not to the next cell

    def lookup(self, u):
        g = self.grid; H, W = g.shape
        fx = (u[:, 0] - self.g0[0]) / self.h - 0.5; fy = (u[:, 1] - self.g0[1]) / self.h - 0.5
        i = np.clip(np.floor(fx).astype(int), 0, W - 2); j = np.clip(np.floor(fy).astype(int), 0, H - 2)
        tx = np.clip(fx - i, 0, 1); ty = np.clip(fy - j, 0, 1)
        d = (g[j, i] * (1 - tx) * (1 - ty) + g[j, i + 1] * tx * (1 - ty) + g[j + 1, i] * (1 - tx) * ty
             + g[j + 1, i + 1] * tx * ty)
        out = (fx < 0) | (fy < 0) | (fx > W - 1) | (fy > H - 1)
        return np.where(out, 3.0, d)

    def sdf(self, p):
        """p: native points in the link's REST frame."""
        u = np.c_[p[:, 1], p[:, 2] - 9.0]
        d2 = self.lookup(u)
        dx = np.abs(p[:, 0] - self.mid) - self.T / 2
        return np.where((d2 <= 0) & (dx <= 0), np.maximum(d2, dx),
                        np.hypot(np.maximum(d2, 0), np.maximum(dx, 0)))

    def near(self, p, m):
        lo, hi = self.bb
        return ((p[:, 1] > lo[0] - m) & (p[:, 1] < hi[0] + m) & (p[:, 2] - 9 > lo[1] - m) & (p[:, 2] - 9 < hi[1] + m)
                & (np.abs(p[:, 0] - self.mid) < self.T / 2 + m))


def head_sdf(p, x0, xs):
    """The M2 head, r 1.85, from x0 outward 2.0 (xs +1), on the crank pivot (y 0, z 9) at rest."""
    r = np.hypot(p[:, 1], p[:, 2] - 9.0) - 1.85
    xc = x0 + xs * 1.0
    dx = np.abs(p[:, 0] - xc) - 1.0
    return np.where((r <= 0) & (dx <= 0), np.maximum(r, dx), np.hypot(np.maximum(r, 0), np.maximum(dx, 0)))


def sample(xyz, idx, box):
    P = np.asarray(xyz, float).reshape(-1, 3); I = np.asarray(idx, int).reshape(-1, 3)
    lo, hi = np.array(box[0]), np.array(box[1])
    tri = P[I]
    keep = np.all(tri.max(1) > lo, 1) & np.all(tri.min(1) < hi, 1)
    out = [P[np.all((P > lo) & (P < hi), 1)]]
    for a, b, c in tri[keep]:
        L = max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b))
        n = int(L / SP) + 1
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
        m = i + j <= n
        u, v = i[m] / n, j[m] / n
        q = a + u[:, None] * (b - a) + v[:, None] * (c - a)
        out.append(q[np.all((q > lo) & (q < hi), 1)])      # a big face is sampled only where it is in the box
    return np.vstack(out)


def rx(p, deg, cy=0.0, cz=0.0):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    y, z = p[:, 1] - cy, p[:, 2] - cz
    return np.c_[p[:, 0], cy + c * y - s * z, cz + s * y + c * z]


def main():
    rec = json.load(open(os.path.join(OUT, 'eye_links_alu.json')))
    B = json.load(open(os.path.join(MASTER, 'ref', 'eye_v63_bodies.mesh.json')))
    front = json.load(open(os.path.join(MASTER, 'ref', 'eye_front_built.mesh.json')))['front (proposal, wood)']
    links = {}
    for w in ('upper', 'lower'):
        links[w] = {'aluminium 2.0': (Link(w, 2.0, rec['MID'][w]), rec['MID'][w] + 1.0),
                    'printed 1.6 (v63)': (Link(w, 1.6, rec['MID'][w], top_cut=2.3), rec['MID'][w] + 0.8)}
    rep = {}
    for w in ('upper', 'lower'):
        mid, hy0 = rec['MID'][w], rec['HY'][w]
        # everything the link or its head can reach over its swing, plus 2.5: a ring round the pitch axis
        box = ((mid - 3.6, -13.0, -2.0), (mid + 5.6, hy0 + 6.5, 14.5))
        S = lambda k: sample(B[k]['xyz'], B[k]['idx'], box)
        fixed = {'oak front (as built)': sample(front['xyz'], front['idx'], box), 'v63 front frame': S('Front frame (6082)')}
        for n in ('pitch', 'upper lid', 'lower lid', 'yaw'):
            fixed['servo ' + n] = S('Servo - ' + n)
        # moving parts: sampled whole (they move into the box), then cropped to the ring they can reach
        def SM(k, cy=0.0):
            p = sample(B[k]['xyz'], B[k]['idx'], ((mid - 3.6, -40, -40), (mid + 5.6, 60, 40)))
            return p
        lid = {q: SM('%s lid' % NAME[q]) for q in ('upper', 'lower')}
        sock = {q: SM('%s lid drive :: Horn socket (printed)' % NAME[q]) for q in ('upper', 'lower')}
        horn = {q: SM('%s lid drive :: Horn (stock single-blade)' % NAME[q]) for q in ('upper', 'lower')}
        pitchy = {'gimbal ring': SM('Gimbal ring (pitch) :: Gimbal ring'), 'pitch horn': SM('Pitch drive')}
        print(w, 'samples:', {k: len(v) for k, v in fixed.items()}, flush=True)
        a0, a1 = LIDS[w]
        hy = rec['HY'][w]
        o = OTHER[w]; oa0, oa1 = LIDS[o]
        for kind, (lk, head_x0) in links[w].items():
            worst = {}

            def hit(name, pts, th):
                if not len(pts):
                    return
                m = lk.near(pts, 2.5)
                q = pts[m]
                for part, f in (('link', lk.sdf), ('M2 head', lambda p: head_sdf(p, head_x0, 1))):
                    if part == 'M2 head':
                        q2 = pts[(np.abs(pts[:, 0] - head_x0 - 1) < 3.5) & (np.hypot(pts[:, 1], pts[:, 2] - 9) < 4.5)]
                        d = f(q2) if len(q2) else np.array([np.inf])
                    else:
                        d = f(q) if len(q) else np.array([np.inf])
                    dm = float(d.min())
                    key = '%s x %s' % (part, name)
                    if dm < worst.get(key, (np.inf,))[0]:
                        worst[key] = (round(dm, 3), round(th, 1))

            for th in np.arange(a0, a1 + 1e-9, 2.5):
                dy, dz = -9 * math.sin(math.radians(th)), 9 * math.cos(math.radians(th)) - 9
                sh = np.array([0.0, dy, dz])
                back = lambda p: p - sh                      # world -> the link's rest frame
                for n, p in fixed.items():
                    hit(n, back(p), th)
                hit('own lid (crank)', back(rx(lid[w], th)), th)
                hit('own socket', back(rx(sock[w], th, hy, 0.0)), th)
                hit('own horn', back(rx(horn[w], th, hy, 0.0)), th)
                for ot in np.linspace(oa0, oa1, 5):
                    ohy = rec['HY'][o]
                    hit('other lid', back(rx(lid[o], ot)), th)
                    hit('other socket', back(rx(sock[o], ot, ohy, 0.0)), th)
                    hit('other horn', back(rx(horn[o], ot, ohy, 0.0)), th)
                for P_ in (-25.0, 0.0, 25.0):
                    for n, p in pitchy.items():
                        hit(n, back(rx(p, P_)), th)
            rep['%s link, %s' % (w, kind)] = dict(sorted(worst.items(), key=lambda t: t[1][0]))
    # the other link against this one (both translate on their own cranks; 6 x 6 poses, link outlines exact)
    json.dump(rep, open(os.path.join(OUT, 'check.json'), 'w'), indent=1)
    for k, v in rep.items():
        print(k)
        for kk, vv in v.items():
            if vv[0] < 1.5:
                print('   %-34s %7.3f  (theta %s)' % (kk, vv[0], vv[1]))


if __name__ == '__main__':
    main()
