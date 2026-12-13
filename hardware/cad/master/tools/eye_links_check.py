"""The eye's aluminium drive parts swept through their range against everything near them. Usage:
    ~/.local/share/crown-cad/bin/python -I eye_links_check.py        (after eye_links_alu.py)
writes ../eye_links/check.json and prints the nearest approaches under 1.5 mm.

Each aluminium part is exact here: its flat outline (with its windows) from ../eye_links/*_flat.step, as a signed
distance grid (0.01), extruded 2.0. Everything else is a triangle mesh sampled every 0.05 mm, clipped to the part's
reach, and posed:
    lid link      translates with its crank, (0, -9 sin t, 9 cos t - 9)   t over LIDS: upper -5..50, lower -50..5
    lid socket    turns t about its horn's shaft (native x, through (HY, 0)); its horn turns with it, the blade cut
                  back to r 6.6 and every horn's short back stub filed flush with its hub (r 2.45), as Kai cuts them
    own lid       turns t about native x;  the other lid and horn: five steps over their own range
    yaw crank     turns -36..36 about the yaw shaft (native z through YAW_C), the range the cover was cut for (YAW_CV)
    gimbal ring, pitch horn: pitch -25, +25
    fixed: the oak front as built, v63's frame and back cover, the master's milled back (eye_back_split/*.stl), servos
The printed v63 link (1.6) runs through the same sweep as a baseline. Below 0 is overlap.
"""
import json
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.normpath(os.path.join(HERE, '..'))
OUT = os.path.join(MASTER, 'eye_links')
sys.path.insert(0, os.path.join(MASTER, '..', '..', 'cnc', 'eye_links'))
from links_nc import fill_mask, pts as wire_pts           # noqa: E402

SP = 0.05
LIDS = {'upper': (-5.0, 50.0), 'lower': (-50.0, 5.0)}
YAW_SWEEP = (-36.0, 36.0)
OTHER = {'upper': 'lower', 'lower': 'upper'}
NAME = {'upper': 'Upper', 'lower': 'Lower'}
BIG = ((0, -40, -40), (70, 60, 40))


def flat_regions(fname):
    from build123d import import_step, Plane, section
    s = import_step(os.path.join(OUT, fname))
    f = max(section(s, Plane.XY.offset(1.0)).faces(), key=lambda q: q.area)
    return wire_pts(f.outer_wire()), [wire_pts(w) for w in f.inner_wires()]


class Part:
    """A plate: flat outline (and holes) as a signed-distance grid; to_local maps native points to flat XYZ."""
    def __init__(self, fname, to_local, T=2.0, top_cut=None, h=0.01):
        from scipy.ndimage import distance_transform_edt
        outer, inner = flat_regions(fname)
        if top_cut is not None:
            outer[:, 1] = np.minimum(outer[:, 1], top_cut)
        self.T, self.to_local, self.h = T, to_local, h
        lo, hi = outer.min(0), outer.max(0)
        self.g0 = lo - 3.0
        W, H = [int(np.ceil(v / h)) + 1 for v in (hi - lo + 6.0)]
        ins = fill_mask(outer, self.g0[0], self.g0[1], h, W, H)
        for q in inner:
            ins &= ~fill_mask(q, self.g0[0], self.g0[1], h, W, H)
        self.grid = (distance_transform_edt(~ins) - distance_transform_edt(ins)) * h + np.where(ins, h / 2, -h / 2)
        self.lo, self.hi = lo, hi

    def sdf(self, p):
        q = self.to_local(p)
        keep = ((q[:, 0] > self.lo[0] - 2.5) & (q[:, 0] < self.hi[0] + 2.5) & (q[:, 1] > self.lo[1] - 2.5)
                & (q[:, 1] < self.hi[1] + 2.5) & (q[:, 2] > -2.5) & (q[:, 2] < self.T + 2.5))
        q = q[keep]
        if not len(q):
            return np.array([np.inf])
        g = self.grid; H, W = g.shape
        fx = (q[:, 0] - self.g0[0]) / self.h - 0.5; fy = (q[:, 1] - self.g0[1]) / self.h - 0.5
        i = np.clip(np.floor(fx).astype(int), 0, W - 2); j = np.clip(np.floor(fy).astype(int), 0, H - 2)
        tx = np.clip(fx - i, 0, 1); ty = np.clip(fy - j, 0, 1)
        d2 = (g[j, i] * (1 - tx) * (1 - ty) + g[j, i + 1] * tx * (1 - ty) + g[j + 1, i] * (1 - tx) * ty
              + g[j + 1, i + 1] * tx * ty)
        dz = np.abs(q[:, 2] - self.T / 2) - self.T / 2
        return np.where((d2 <= 0) & (dz <= 0), np.maximum(d2, dz), np.hypot(np.maximum(d2, 0), np.maximum(dz, 0)))


def head_sdf(p, x0):
    """The M2 crank screw's head, r 1.85, x0 .. x0 + 2 outboard, on (y 0, z 9) at rest."""
    r = np.hypot(p[:, 1], p[:, 2] - 9.0) - 1.85
    dx = np.abs(p[:, 0] - x0 - 1.0) - 1.0
    return np.where((r <= 0) & (dx <= 0), np.maximum(r, dx), np.hypot(np.maximum(r, 0), np.maximum(dx, 0)))


def sample(P, I, box):
    lo, hi = np.array(box[0]), np.array(box[1])
    tri = P[I]
    keep = np.all(tri.max(1) > lo, 1) & np.all(tri.min(1) < hi, 1)
    out = [P[np.all((P > lo) & (P < hi), 1)]]
    for a, b, c in tri[keep]:
        L = max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b))
        n = int(L / SP) + 1
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
        m = i + j <= n
        q = a + (i[m] / n)[:, None] * (b - a) + (j[m] / n)[:, None] * (c - a)
        out.append(q[np.all((q > lo) & (q < hi), 1)])
    return np.vstack(out)


def read_stl(path):
    data = open(path, 'rb').read()
    if data[:5] == b'solid' and b'facet' in data[:300]:
        P = np.array([list(map(float, ln.split()[1:4])) for ln in data.decode().splitlines()
                      if ln.strip().startswith('vertex')])
    else:
        n = struct.unpack('<I', data[80:84])[0]
        a = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]))
        P = a['v'].reshape(-1, 3).astype(float)
    return P, np.arange(len(P)).reshape(-1, 3)


def rx(p, deg, cy=0.0, cz=0.0):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    y, z = p[:, 1] - cy, p[:, 2] - cz
    return np.c_[p[:, 0], cy + c * y - s * z, cz + s * y + c * z]


def rz(p, deg, cx, cy):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    x, y = p[:, 0] - cx, p[:, 1] - cy
    return np.c_[cx + c * x - s * y, cy + s * x + c * y, p[:, 2]]


def main():
    rec = json.load(open(os.path.join(OUT, 'eye_links_alu.json')))
    B = json.load(open(os.path.join(MASTER, 'ref', 'eye_v63_bodies.mesh.json')))
    BM = {k: (np.array(v['xyz'], float).reshape(-1, 3), np.array(v['idx'], int).reshape(-1, 3))
          for k, v in B.items() if isinstance(v, dict) and 'xyz' in v}
    fr = json.load(open(os.path.join(MASTER, 'ref', 'eye_front_built.mesh.json')))['front (proposal, wood)']
    BM['oak front (as built)'] = (np.array(fr['xyz'], float).reshape(-1, 3), np.array(fr['idx'], int).reshape(-1, 3))
    for n in ('eye_back_wood', 'eye_back_cup', 'eye_pitch_seat', 'eye_backplate_alu'):
        BM['milled back: ' + n] = read_stl(os.path.join(MASTER, 'eye_back_split', n + '.stl'))
    FIXED = ['oak front (as built)', 'Front frame (6082)', 'Back cover (PC)', 'milled back: eye_back_wood',
             'milled back: eye_back_cup', 'milled back: eye_pitch_seat', 'milled back: eye_backplate_alu',
             'Servo - pitch', 'Servo - upper lid', 'Servo - lower lid', 'Servo - yaw']
    MID, HY, SX = rec['MID'], rec['HY'], rec['SOCK_PLATE_X']
    trim = rec['WIN']['blade_trim']
    rep = {}

    def run(label, part, box, poses, extras=()):
        """poses: (angle, back(points) -> the part's rest frame, {name: moving obstacle points})."""
        worst = {}
        fixed = {n: sample(*BM[n], box) for n in FIXED}
        fixed = {n: p for n, p in fixed.items() if len(p)}
        for ang, back, moving in poses:
            for n, p in list(fixed.items()) + list(moving.items()):
                if not len(p):
                    continue
                q = back(p)
                for pn, f in (('plate', part.sdf),) + tuple(extras):
                    dm = float(np.min(f(q)))
                    key = '%s x %s' % (pn, n.split(' @')[0])
                    if dm < worst.get(key, (np.inf,))[0]:
                        worst[key] = (round(dm, 3), round(ang, 1))
        rep[label] = dict(sorted(worst.items(), key=lambda t: t[1][0]))
        print(label, flush=True)
        for k, v in rep[label].items():
            if v[0] < 1.5:
                print('   %-44s %7.3f  (at %s)' % (k, v[0], v[1]), flush=True)

    lid = {q: sample(*BM['%s lid' % NAME[q]], BIG) for q in ('upper', 'lower')}
    horn = {}
    for q in ('upper', 'lower'):
        hp = sample(*BM['%s lid drive :: Horn (stock single-blade)' % NAME[q]], BIG)
        r = np.hypot(hp[:, 1] - HY[q], hp[:, 2])
        horn[q] = hp[(r <= trim) & ~((hp[:, 2] < 0) & (r > 2.45))]   # blade cut back, back stub filed to the hub
    sock = {}
    for q in ('upper', 'lower'):
        sock[q] = Part('socket_flat.step', lambda p, x0=SX[q][0], hyq=HY[q]: np.c_[p[:, 2], hyq - p[:, 1], p[:, 0] - x0])
    for w in ('upper', 'lower'):
        o = OTHER[w]; a0, a1 = LIDS[w]; oa0, oa1 = LIDS[o]
        # --- the link (and its head), aluminium and printed
        for kind, T, top, hx in (('aluminium 2.0', 2.0, None, MID[w] + 1.0),
                                 ('printed 1.6 (v63)', 1.6, 2.3, MID[w] + 0.8)):
            lk = Part('link_%s_flat.step' % w,
                      lambda p, m=MID[w], T=T: np.c_[p[:, 1], p[:, 2] - 9.0, p[:, 0] - (m - T / 2)], T=T, top_cut=top)
            box = ((MID[w] - 3.6, -13.0, -2.0), (MID[w] + 5.6, HY[w] + 6.5, 14.5))
            pg = {nm: sample(*BM[nm], box) for nm in ('Gimbal ring (pitch) :: Gimbal ring', 'Pitch drive')}
            poses = []
            for t in np.arange(a0, a1 + 1e-9, 2.5):
                sh = np.array([0.0, -9 * math.sin(math.radians(t)), 9 * math.cos(math.radians(t)) - 9])
                mv = {'own lid (crank)': rx(lid[w], t), 'own horn (cut back)': rx(horn[w], t, HY[w], 0.0)}
                for ot in np.linspace(oa0, oa1, 5):
                    mv['other lid @%.0f' % ot] = rx(lid[o], ot)
                for P_ in (-25.0, 25.0):
                    for nm, p in pg.items():
                        mv['%s @%.0f' % (nm.split(' ::')[0], P_)] = rx(p, P_)
                poses.append((t, lambda p, sh=sh: p - sh, mv))
            run('%s link, %s' % (w, kind), lk, box, poses, extras=(('M2 head', lambda q, hx=hx: head_sdf(q, hx)),))
        # --- the socket plate, turning with its horn (the link's side of that pair is checked above)
        box = ((SX[w][0] - 3.0, HY[w] - 14.0, -14.0), (SX[w][1] + 3.0, HY[w] + 14.0, 14.0))
        poses = []
        for t in np.arange(a0, a1 + 1e-9, 2.5):
            mv = {'own horn (cut back)': rx(horn[w], t, HY[w], 0.0), 'own lid': rx(lid[w], t)}
            for ot in np.linspace(oa0, oa1, 5):
                mv['other lid @%.0f' % ot] = rx(lid[o], ot)
                mv['other horn @%.0f' % ot] = rx(horn[o], ot, HY[o], 0.0)
            poses.append((t, lambda p, t=t, w=w: rx(p, -t, HY[w], 0.0), mv))
        run('%s socket (2 mm plate)' % w, sock[w], box, poses)
    # --- the two socket plates against each other, 6 x 6 pose pairs (upper as points, lower as its grid)
    from build123d import import_step
    up = import_step(os.path.join(OUT, 'eye_drive_alu.step')).solids()[4]
    vs, ts = up.tessellate(0.01, 0.2)
    up_pts = sample(np.array([(v.X, v.Y, v.Z) for v in vs]), np.array(ts), BIG)
    w2 = (np.inf, None)
    for tu in np.linspace(*LIDS['upper'], 6):
        for tl in np.linspace(*LIDS['lower'], 6):
            d = float(np.min(sock['lower'].sdf(rx(rx(up_pts, tu, HY['upper'], 0.0), -tl, HY['lower'], 0.0))))
            if d < w2[0]:
                w2 = (round(d, 3), [round(tu, 1), round(tl, 1)])
    rep['upper socket x lower socket (36 pose pairs)'] = w2
    print('upper socket x lower socket', w2, flush=True)
    # --- the yaw crank, turning about its shaft
    C, psi, z0 = rec['YAW_C'], rec['YAW_PSI'], rec['CRANK_Z'][0]

    def crank_local(p):
        a = math.radians(psi); c, s = math.cos(a), math.sin(a)
        x, y = p[:, 0] - C[0], p[:, 1] - C[1]
        return np.c_[c * x + s * y, -s * x + c * y, p[:, 2] - z0]
    ck = Part('yaw_crank_flat.step', crank_local)
    box = ((C[0] - 16, C[1] - 16, -16.0), (C[0] + 16, C[1] + 16, -6.0))
    yh = sample(*BM['Yaw drive :: Horn (stock single-blade)'], BIG)
    arm = np.array([math.cos(math.radians(psi)), math.sin(math.radians(psi))])
    ry = np.hypot(yh[:, 0] - C[0], yh[:, 1] - C[1])
    yh = yh[~((((yh[:, :2] - C) @ arm) > 0) & (ry > 2.45))]          # back stub filed flush with the hub
    poses = [(a, lambda p, a=a: rz(p, -a, C[0], C[1]), {'own horn': rz(yh, a, C[0], C[1])})
             for a in np.arange(YAW_SWEEP[0], YAW_SWEEP[1] + 1e-9, 4.0)]
    run('yaw crank (2 mm plate)', ck, box, poses)
    json.dump(rep, open(os.path.join(OUT, 'check.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
