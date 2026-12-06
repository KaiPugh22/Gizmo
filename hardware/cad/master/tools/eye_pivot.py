"""The eye's pivot bores at v63: who forms each one, and the change that puts them all in print.

    ~/.local/share/crown-gaze-venv/bin/python -I eye_pivot.py

reads   ../ref/eye_v63_bodies.mesh.json, ../ref/eye_front_one_piece.mesh.json,
        ../front_relief.json, ../crest_layout.json
writes  ../eye_pivot.json, ../eye-pivot.png

Frame: the eye's native one (x up the module, y across, z out of the face, split face z = 0).
Method, choices and what was not checked: ../docs/eye-pivot.md.
"""
import json
import math
import os
import sys
import time

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shell_columns as sc  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, '..'))
OUT_JSON = os.path.join(ROOT, 'eye_pivot.json')
OUT_PNG = os.path.join(ROOT, 'eye-pivot.png')
RELIEF_JSON = os.path.join(ROOT, 'front_relief.json')
CREST_JSON = os.path.join(ROOT, 'crest_layout.json')
WOOD = 'front (proposal, wood)'
COVER = 'Back cover (PC)'
FRAME = 'Front frame (6082)'
RING = 'Gimbal ring (pitch) :: Gimbal ring'
SKIP = ('Blank (from sketch)',)

# --- the eye's own numbers (third_eye_compact.py, 25 Nov), used to place the stations ------------
STUB_R, STUB_CLR = 2.2, 0.2          # left pitch stub, journal r 2.4
STUB_BRG = (-28.60, -26.80)
PIV_CORE_R, PIV_CLR_R, PIV_HEAD_R = 1.30, 1.60, 3.05     # M3 axle: thread core, clearance, head seat
PIV_THREAD, PIV_HEAD_X = (-32.5, -28.3), -32.3          # the head seat runs to -32.3, so the thread is -32.3..
BOSS_R, BOSS_BRG = 4.5, (36.30, 37.95)                   # right pitch bearing, cover only, as drawn
BOSS_LAND_X1 = 37.6                   # where the horn bore r 6.6 starts: the bearing's land ends here
DISC_R = 33.7                         # the outline round the eye (and the brow tip)
LID_CAV_R = 26.9                      # R_LID_UP[1] + LID_SHELL_CLR: the core + lids sphere in the front
MNT_R = 30.25                         # the stone-holder thread ring; one of the twelve is at (-30.25, 0)

# --- the design (docs/eye-pivot.md, "What was chosen") -------------------------------------------
CLR = 0.3                             # pocket round a printed part
BLK_HY, BLK_Z1 = 4.05, 4.2            # nose block: half-width (head seat r 3.05 + 1.0), height
BLK_X = (-math.floor(100 * math.sqrt(DISC_R ** 2 - BLK_HY ** 2)) / 100, STUB_BRG[0])   # tip (inside the outline) .. journal end
REL_R = STUB_R + 0.6                  # wood relief over the journal: 0.6 radial off the stub
BLK_STEP_X, BLK_NECK_HY = -28.8, REL_R - CLR   # shoulders stop 1.6 short of the lid-ear trough; the neck runs on to the journal
BLK_CORNER_R = 1.5                    # the block's two inboard vertical corners, rounded so T1 needs no dogbone (doc, "Corners")
TIP_OPEN = -35.0                      # the block's pocket runs out through the brow tip
CAV_OPEN = -26.5                      # the relief runs into the lid-ear trough (open there in v63)
M3_THREAD_NEW = (PIV_HEAD_X, STUB_BRG[0])      # the thread as cut: from the head seat to the journal

CUTTER = 'T1 Makera Spiral O 1F 3.175 x 12, 1/8 in flat (z1-spiral-o-3175x12)'
CUTTER_R = 3.175 / 2
CUT_FROM = 'from the back (the split face), in the back setup, 5.5 deep from z -1.0'

FRONT_SCREW_HOLE_R = 1.6              # the six clearance holes, drilled 3.2
M2_CB_D, CAP_WALL, WOOD_MIN = 4.0, 0.8, 1.5    # for the screwed-cap alternative

TOL = 0.35                            # a ray hit this far past the bore radius still forms the bore (facets)


def tris(d):
    return sc.tris(d)


def rnd(o):
    if isinstance(o, float):
        return round(o, 3)
    if isinstance(o, dict):
        return {k: rnd(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [rnd(v) for v in o]
    return o


def load():
    B = json.load(open(os.path.join(ROOT, 'ref', 'eye_v63_bodies.mesh.json')))
    F = json.load(open(os.path.join(ROOT, 'ref', 'eye_front_one_piece.mesh.json')))
    T = {k: tris(v) for k, v in B.items() if k not in SKIP}
    T[WOOD] = tris(F[WOOD])
    return T


# ---------------------------------------------------------------- sections and rays
def slice_x(t, x0):
    """Section of a mesh by the plane x = x0, as (n, 2, 2) segments in (y, z)."""
    s = t[:, :, 0] - x0
    out = []
    sg = s < 0
    m = ~(sg.all(1) | (~sg).all(1))
    tt, ss = t[m], s[m]
    for tri, sv in zip(tt, ss):
        p = []
        for i in range(3):
            a, b, sa, sb = tri[i], tri[(i + 1) % 3], sv[i], sv[(i + 1) % 3]
            if (sa < 0) != (sb < 0):
                u = sa / (sa - sb)
                p.append((a + u * (b - a))[1:])
        if len(p) == 2:
            out.append(p)
    return np.array(out).reshape(-1, 2, 2)


def ray_first(segs, c, th):
    """Nearest hit along a ray from c in the yz plane, angle th from +z toward +y."""
    if len(segs) == 0:
        return np.inf
    d = np.array([math.sin(th), math.cos(th)])
    p, e = segs[:, 0] - c, segs[:, 1] - segs[:, 0]
    den = d[0] * e[:, 1] - d[1] * e[:, 0]
    ok = np.abs(den) > 1e-12
    den = np.where(ok, den, 1.0)
    u = (p[:, 0] * e[:, 1] - p[:, 1] * e[:, 0]) / den
    v = (p[:, 0] * d[1] - p[:, 1] * d[0]) / den
    m = ok & (u > 1e-6) & (v >= 0) & (v <= 1)
    return u[m].min() if m.any() else np.inf


def arcs(T, x0, r, c=(0.0, 0.0), bodies=(WOOD, COVER), step=0.5):
    """Degrees of the bore at station x0 formed by each body: the nearest surface, within r + TOL."""
    S = {b: slice_x(T[b], x0) for b in bodies}
    deg = {b: 0.0 for b in bodies}
    deg['open'] = 0.0
    for th in np.arange(0.0, 360.0, step):
        d = {b: ray_first(S[b], np.array(c), math.radians(th)) for b in bodies}
        b = min(d, key=d.get)
        deg[b if d[b] <= r + TOL else 'open'] += step
    return deg


def bore_arcs(T, name, x0, x1, r, n=6, bodies=(WOOD, COVER)):
    xs = np.linspace(x0 + 0.15, x1 - 0.3, n)
    rows = [(round(float(x), 2), arcs(T, x, r, bodies=bodies)) for x in xs]
    mean = {b: round(float(np.mean([a[b] for _x, a in rows])), 1) for b in rows[0][1]}
    return rows, mean


# ---------------------------------------------------------------- the design as solids
def block_solids(rounded=True):
    bx0, bx1 = BLK_X
    s = [{'op': 'add', 'box': [bx0, BLK_STEP_X, -BLK_HY, BLK_HY, 0.0, BLK_Z1]},
         {'op': 'add', 'box': [BLK_STEP_X, bx1, -BLK_NECK_HY, BLK_NECK_HY, 0.0, BLK_Z1]}]
    if rounded:
        R = BLK_CORNER_R
        for sg in (1, -1):
            s.append({'op': 'cut', 'box': [BLK_STEP_X - R, BLK_STEP_X] + sorted([sg * (BLK_HY - R), sg * BLK_HY]) + [-0.1, BLK_Z1 + 0.1]})
        for sg in (1, -1):
            s.append({'op': 'add', 'cyl': {'p0': [BLK_STEP_X - R, sg * (BLK_HY - R), 0.0],
                                           'p1': [BLK_STEP_X - R, sg * (BLK_HY - R), BLK_Z1], 'r': R}})
    s += [{'op': 'cut', 'cyl': {'p0': [-34.5, 0, 0], 'p1': [bx1 + 0.01, 0, 0], 'r': PIV_CORE_R}},
          {'op': 'cut', 'cyl': {'p0': [-34.5, 0, 0], 'p1': [PIV_THREAD[0], 0, 0], 'r': PIV_CLR_R}},
          {'op': 'cut', 'cyl': {'p0': [-34.5, 0, 0], 'p1': [PIV_HEAD_X, 0, 0], 'r': PIV_HEAD_R}}]
    return s


def design():
    cap = {
        'name': 'pivot_cap_nose',
        'part_of': COVER,
        'what': 'a block of the printed cover rising through the joint round the M3 pitch axle; '
                'its two inboard vertical corners rounded R%.2f (a corner box cut, then a vertical cylinder added)' % BLK_CORNER_R,
        'solids': block_solids(True),
        'screws': [],
    }
    pockets = [
        {'box': [TIP_OPEN, BLK_STEP_X + CLR, -(BLK_HY + CLR), BLK_HY + CLR, -1.0, BLK_Z1 + CLR],
         'for': 'pivot_cap_nose',
         'cutter': CUTTER, 'cut': CUT_FROM,
         'corners': 'no dogbones: the two inside corners at (%.2f, +-%.2f) come out at R%.4f from the cutter, '
                    'and the block is rounded to fit them' % (BLK_STEP_X + CLR, BLK_HY + CLR, CUTTER_R)},
        {'box': [BLK_STEP_X + CLR, CAV_OPEN, -REL_R, REL_R, -1.0, BLK_Z1 + CLR],
         'for': 'pivot_cap_nose neck, and the pitch stub journal: wood relief, no cap',
         'cutter': CUTTER, 'cut': CUT_FROM + ', in the same operation as the block pocket',
         'corners': 'none inside: it opens into the block pocket at one end and the lid-ear trough at the other'},
    ]
    return cap, pockets


def in_box(P, b, g=0.0):
    return ((P[:, 0] >= b[0] - g) & (P[:, 0] <= b[1] + g) & (P[:, 1] >= b[2] - g) & (P[:, 1] <= b[3] + g)
            & (P[:, 2] >= b[4] - g) & (P[:, 2] <= b[5] + g))


def sd_box(P, b):
    c = np.array([(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2])
    h = np.array([(b[1] - b[0]) / 2, (b[3] - b[2]) / 2, (b[5] - b[4]) / 2])
    q = np.abs(P - c) - h
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0)


def sd_cyl(P, c):
    p0, p1, r = np.array(c['p0'], float), np.array(c['p1'], float), c['r']
    a = p1 - p0
    L = np.linalg.norm(a)
    u = a / L
    t = (P - p0) @ u
    rr = np.linalg.norm(P - p0 - t[:, None] * u, axis=1) - r
    ax = np.maximum(-t, t - L)
    q = np.stack([rr, ax], 1)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0)


def sd_part(P, solids):
    d = None
    for s in solids:
        e = sd_box(P, s['box']) if 'box' in s else sd_cyl(P, s['cyl'])
        if s['op'] == 'add':
            d = e if d is None else np.minimum(d, e)
        else:
            d = np.maximum(d, -e)
    return d


def surface_points(t, h=0.2):
    """Points over a mesh's surface, no further apart than about h."""
    out = [t.reshape(-1, 3)]
    e = np.max(np.linalg.norm(t - np.roll(t, 1, axis=1), axis=2), axis=1)
    for n in range(2, 40):
        m = (e > h * (n - 1)) & (e <= h * n) if n < 39 else e > h * (n - 1)
        if not m.any():
            continue
        tt = t[m]
        u = np.array([(i / n, j / n) for i in range(n + 1) for j in range(n + 1 - i)])
        a, b, c = tt[:, 0][:, None], tt[:, 1][:, None], tt[:, 2][:, None]
        out.append((a + u[:, :1] * (b - a) + u[:, 1:] * (c - a)).reshape(-1, 3))
    return np.concatenate(out)


def block_outline(rounded=True, n=200):
    """The block in plan, as a closed polygon (the bores along x are left out)."""
    x0, xs, xn = BLK_X[0], BLK_STEP_X, BLK_X[1]
    hy, ny, R = BLK_HY, BLK_NECK_HY, BLK_CORNER_R
    top = [(x0, hy)]
    if rounded:
        th = np.linspace(math.pi / 2, 0.0, n)
        top += [(xs - R + R * math.cos(t), hy - R + R * math.sin(t)) for t in th]
    else:
        top += [(xs, hy)]
    top += [(xs, ny), (xn, ny)]
    bot = [(x, -y) for x, y in reversed(top)]
    return np.array(top + bot)


def block_distance(P, rounded=True):
    """Signed distance from points to the block (block_outline extruded z 0..BLK_Z1), negative inside."""
    from matplotlib.path import Path
    poly = block_outline(rounded)
    seg = np.concatenate([np.linspace(a, b, max(2, int(np.linalg.norm(b - a) / 0.005)))
                          for a, b in zip(poly, np.roll(poly, -1, axis=0))])
    dp = cKDTree(seg).query(P[:, :2])[0]
    inside = Path(poly).contains_points(P[:, :2])
    dz = np.maximum(np.maximum(-P[:, 2], P[:, 2] - BLK_Z1), 0.0)
    d = np.hypot(np.where(inside, 0.0, dp), dz)
    depth = np.minimum(dp, np.minimum(P[:, 2], BLK_Z1 - P[:, 2]))
    return np.where(inside & (dz == 0), -depth, d)


def plan_gap_box(b, p, r=0.0):
    dx = max(b[0] - p[0], 0, p[0] - b[1])
    dy = max(b[2] - p[1], 0, p[1] - b[3])
    return math.hypot(dx, dy) - r


# ---------------------------------------------------------------- voxels of the wood, locally
class Vox:
    def __init__(self, T, lo=(-34.6, -17.5, -1.0), hi=(-24.0, 17.5, 8.4), h=0.1, off=(0.0113, 0.0073)):
        self.h = h
        self.xs = np.arange(lo[0], hi[0], h) + off[0]
        self.ys = np.arange(lo[1], hi[1], h) + off[1]
        self.zs = np.arange(lo[2], hi[2], h) + h / 2
        self.T = T

    def solid(self, body):
        k, z0, z1, _odd = sc.runs(self.T[body], self.xs, self.ys)
        nx, ny, nz = len(self.xs), len(self.ys), len(self.zs)
        v = np.zeros((nx * ny, nz), bool)
        for kk, a, b in zip(k, z0, z1):
            v[kk] |= (self.zs >= a) & (self.zs <= b)
        return v.reshape(nx, ny, nz), (k, z0, z1)

    def box(self, b):
        X, Y, Z = np.meshgrid(self.xs, self.ys, self.zs, indexing='ij')
        return (X >= b[0]) & (X <= b[1]) & (Y >= b[2]) & (Y <= b[3]) & (Z >= b[4]) & (Z <= b[5])

    def plan(self):
        return np.meshgrid(self.xs, self.ys, indexing='ij')

    def centres(self, m):
        i, j, k = np.nonzero(m)
        return np.stack([self.xs[i], self.ys[j], self.zs[k]], 1)


def runs_per_column(v):
    return (np.diff(v.astype(np.int8), axis=2) == 1).sum(2) + v[:, :, 0]


def flat_cutter_from_back(V, wood, D, r):
    """What a flat cutter of radius r, coming up from z below, takes out of D without touching wood outside D.

    Voxel centres are the samples: a centre is allowed where no kept-wood centre at or below that height is closer than r.
    """
    h = V.h
    K = wood & ~D
    Kc = np.logical_or.accumulate(K, axis=2)
    removed = np.zeros_like(wood)
    for k in range(wood.shape[2]):
        if not D[:, :, k].any():
            continue
        if Kc[:, :, k].any():
            allowed = ndimage.distance_transform_edt(~Kc[:, :, k], sampling=h) >= r
        else:
            allowed = np.ones(K.shape[:2], bool)
        if allowed.any():
            removed[:, :, k] = ndimage.distance_transform_edt(~allowed, sampling=h) <= r
    return removed & D


def opening_mask(X, Y, loop):
    from matplotlib.path import Path
    return Path(np.asarray(loop)).contains_points(np.stack([X.ravel(), Y.ravel()], 1)).reshape(X.shape)


def check(T, cap, pockets):
    out = {}
    solids = cap['solids']
    blk = solids[0]['box']
    P1, P2 = pockets[0]['box'], pockets[1]['box']
    # 1. the block against every v63 body except the front, at the meshes' one pose
    near = {}
    for name, t in T.items():
        if name in (WOOD, FRAME):
            continue
        P = surface_points(t)
        P = P[(P[:, 0] < blk[1] + 3) & (np.abs(P[:, 1]) < blk[3] + 3) & (P[:, 2] > -3) & (P[:, 2] < blk[5] + 3)]
        if not len(P):
            continue
        d = sd_part(P, solids)
        if name == COVER:
            inside = P[(d < -0.02) & (P[:, 2] > 0.02)]
            near[name] = {'cover points above z 0 inside the block (its register lip, which the block absorbs)':
                          int(len(inside)),
                          'their z range': [round(float(inside[:, 2].min()), 2), round(float(inside[:, 2].max()), 2)]
                          if len(inside) else None}
        else:
            near[name] = round(float(d.min()), 3)
    out['block_to_bodies_mm'] = near
    # what turns near the block turns about x (gimbal ring, lids) or stays inside r 20.2 (eyeball, yaw member)
    xmin = {n: round(float(T[n][:, :, 0].min()), 2) for n in (RING, 'Upper lid', 'Lower lid',
                                                              'Yaw member', 'Eyeball (glue in) :: Eye shell')}
    rmax = {n: round(float(np.linalg.norm(T[n].reshape(-1, 3), axis=1).max()), 2)
            for n in ('Yaw member', 'Eyeball (glue in) :: Eye shell')}
    out['moving_parts'] = {'x_min_mm': xmin, 'radius_from_centre_max_mm': rmax,
                           'block_x_max': blk[1], 'relief_x_max': P2[1]}
    gr = T[RING]
    out['stub_end_to_block_face_mm'] = round(float(gr[:, :, 0].min() - solids[1]['box'][1]), 3)

    # 2. the block's underside: cover solid directly under it, outside the bore circles only
    V = Vox(T)
    cov, _ = V.solid(COVER)
    X, Y = V.plan()
    bore_r = np.where(X < PIV_HEAD_X, PIV_HEAD_R, np.where(X < PIV_THREAD[0], PIV_CLR_R, PIV_CORE_R))
    P0 = np.stack([X.ravel(), Y.ravel(), np.full(X.size, 0.1)], 1)
    foot = (sd_part(P0, solids).reshape(X.shape) < -0.1) & (np.abs(Y) > bore_r + 0.1)
    under = cov[:, :, np.searchsorted(V.zs, -0.15)]
    out['block_footprint_on_cover'] = {'columns': int(foot.sum()), 'solid_cover_just_below_z0_pct': round(100.0 * float(under[foot].mean()), 1),
                                       'mask': 'the block at z 0.1, less |y| <= the bore radius at each x + 0.1 (r 3.05 to x -32.3, 1.6 to -32.5, then 1.3)'}

    # 3. the pockets as the cutter leaves them, on a 0.05 mm grid
    F = Vox(T, lo=(-35.6, -9.0, -1.0), hi=(-22.0, 9.0, 8.4), h=0.05, off=(0.00137, 0.00073))
    wood0, _ = F.solid(WOOD)
    FX, FY = F.plan()
    D = F.box(P1) | F.box(P2)
    removed = flat_cutter_from_back(F, wood0, D, CUTTER_R)
    left_in_D = wood0 & D & ~removed
    wood_cut = wood0 & ~removed
    rel = json.load(open(RELIEF_JSON))
    rel_mtime = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(RELIEF_JSON)))
    op = rel['opening']
    opening = opening_mask(FX, FY, op['loop'])
    zin = (F.zs >= op['z0']) & (F.zs <= op['z1'])
    wood_fin = wood_cut & ~(opening[:, :, None] & zin[None, None, :])
    hh = F.h / 2
    Pw = F.centres(wood_cut & (F.box([blk[0] - 2, blk[1] + 2, -blk[3] - 2, blk[3] + 2, -1, blk[5] + 2])))
    gaps = {}
    for nm, rounded in (('as designed, corners rounded R%.2f' % BLK_CORNER_R, True), ('square corners, for comparison', False)):
        d = block_distance(Pw, rounded) - hh
        i = int(np.argmin(d))
        gaps[nm] = {'min': round(float(d[i]), 3), 'at': [round(float(v), 2) for v in Pw[i]]}
    C = np.array([P1[1] - CUTTER_R, P1[3] - CUTTER_R])
    Cb = np.array([BLK_STEP_X - BLK_CORNER_R, BLK_HY - BLK_CORNER_R])
    th0 = math.asin((P2[3] - C[1]) / CUTTER_R)                  # below this the fillet opens into the relief
    th = np.linspace(th0, math.pi / 2, 2001)
    fillet = C + CUTTER_R * np.stack([np.cos(th), np.sin(th)], 1)  # the wood's edge the cutter leaves in the corner
    ob = block_outline(True, 2000)
    ob = ob[(ob[:, 0] > C[0] - 0.5) & (ob[:, 1] > 0)]
    corner_exact = float(cKDTree(fillet).query(ob)[0].min())
    sq_exact = CUTTER_R - float(np.linalg.norm(C - np.array([BLK_STEP_X, BLK_HY])))
    B = np.array([BLK_STEP_X, BLK_HY])                              # the square block's corner
    dc = B - (CUTTER_R - CLR) / math.sqrt(2) * np.array([1.0, 1.0])  # least-intrusive T1 dogbone: on the diagonal
    gx, gy = np.meshgrid(np.arange(dc[0] - 2, dc[0] + 2, 0.005), np.arange(dc[1] - 2, dc[1] + 2, 0.005), indexing='ij')
    in_disc = np.hypot(gx - dc[0], gy - dc[1]) <= CUTTER_R
    in_pk = ((gx <= P1[1]) & (np.abs(gy) <= P1[3])) | ((gx >= P2[0]) & (gx <= P2[1]) & (np.abs(gy) <= P2[3]))
    dogbone = {'centre': [round(float(v), 3) for v in dc], 'r': CUTTER_R,
               'past the inboard wall x %.2f' % P1[1]: round(float(dc[0] + CUTTER_R - P1[1]), 3),
               'past the side wall y %.2f' % P1[3]: round(float(dc[1] + CUTTER_R - P1[3]), 3),
               'wood removed per corner, plan mm2': round(float((in_disc & ~in_pk).sum()) * 0.005 ** 2, 2)}
    out['pockets_as_cut'] = {
        'cutter': CUTTER, 'cutter_r': CUTTER_R,
        'method': 'flat cutter from the back on 0.05 voxels: a centre is allowed where its disc misses all kept wood at and '
                  'below that height; the cut is the union of allowed discs, inside the two pocket boxes. Gaps are from wood voxel '
                  'centres to the block outline (exact, bores ignored), less half a voxel, so good to about 0.03',
        'wood_left_in_the_boxes_mm3': round(float(left_in_D.sum()) * F.h ** 3, 2),
        'gap_block_to_wood_mm': gaps,
        'gap_at_each_inside_corner_exact_mm': {'rounded block': round(corner_exact, 3),
                                               'square block (the defect)': round(sq_exact, 3),
                                               'straight faces': CLR,
                                               'note': 'rounded: plan distance from the block outline to the fillet the cutter leaves, '
                                                       'from where it leaves the relief wall y %.2f to the side wall; square: the block corner '
                                                       'against that fillet, negative = wood inside the block' % P2[3],
                                               'cutter fillet centre': [round(float(v), 4) for v in C],
                                               'block corner centre': [round(float(v), 4) for v in Cb],
                                               'least corner R for 0.3': round(CUTTER_R - CLR, 4)},
        'dogbone_alternative_not_used': dogbone,
    }
    # moving parts against the wood that is left (the relief replaces the wood's half of the journal)
    Pf = F.centres(wood_fin & F.box([-35.6, -22.0, -9, 9, -1, 8.4]))
    kd = cKDTree(Pf)
    mv = {}
    for name in (RING, 'Upper lid', 'Lower lid'):
        S = surface_points(T[name], 0.1)
        S = S[(S[:, 0] < -24.5) & (S[:, 0] > -35.5) & (np.abs(S[:, 1]) < 8.5)]
        if len(S):
            mv[name] = round(float(kd.query(S)[0].min()) - hh, 3)
    W0 = F.centres(wood0)
    kd0 = cKDTree(W0)
    S = surface_points(T[RING], 0.1)
    S = S[(S[:, 0] < -24.5) & (np.abs(S[:, 1]) < 8.5)]
    out['moving_parts_to_wood_as_cut_mm'] = {'after': mv, 'gimbal ring before (v63 copy)': round(float(kd0.query(S)[0].min()) - hh, 3),
                                             'note': 'surface points 0.1 apart against wood voxel centres, less half a voxel; one pose'}
    # one run of wood per column, with the cut pockets and the opening of front_relief.json
    fp = np.zeros(FX.shape, bool)
    for P in (P1, P2):
        fp |= (FX >= P[0]) & (FX <= P[1]) & (np.abs(FY) <= P[3])
    nr, nr0 = runs_per_column(wood_fin), runs_per_column(wood0)
    out['wood_columns_with_more_than_one_run'] = {
        'grid': '0.05, x -35.6..-22.0, |y| <= 9',
        'in the pocket footprints, after': int(((nr > 1) & fp).sum()),
        'elsewhere, after': int(((nr > 1) & ~fp).sum()), 'elsewhere, v63 copy before': int(((nr0 > 1) & ~fp).sum()),
        'columns emptied by the pockets': int((wood0.any(2) & ~wood_fin.any(2) & fp & ~opening).sum())}
    # wood over the roof, to the front face
    has = wood_fin.any(2)
    top = np.where(has, F.zs[wood_fin.shape[2] - 1 - np.argmax(wood_fin[:, :, ::-1], axis=2)] + hh, np.nan)
    inside = np.hypot(FX, FY) <= DISC_R - 0.2
    rows = []
    for P, nm in ((P1, 'block pocket'), (P2, 'journal relief')):
        m = (FX >= P[0]) & (FX <= P[1]) & (np.abs(FY) <= P[3]) & has & inside & removed.any(2)
        over = top - P[5]
        prof = []
        for xi in np.arange(math.ceil(max(P[0], -33.7)), P[1] + 0.01, 1.0):
            mm = m & (np.abs(FX - xi) < 0.5)
            if mm.any():
                prof.append([float(xi), round(float(np.nanmin(over[mm])), 2)])
        rows.append({'pocket': nm, 'roof_z': round(P[5], 2), 'wood_over_roof_min': round(float(np.nanmin(over[m])), 2),
                     'wood_over_roof_max': round(float(np.nanmax(over[m])), 2), 'by_x': prof})
    out['wood_over_pockets_mm'] = rows

    # side walls: in each horizontal slice, the shortest distance from the pocket face to air that is not the pocket
    inD_inside = D & (np.hypot(FX, FY) < DISC_R)[:, :, None]
    pocket_air = inD_inside & ~wood_fin
    air_other = ~wood_fin & ~inD_inside
    walls = {'block pocket, sides': {}, 'block pocket, inboard end (beside the relief)': {}, 'journal relief, sides': {}}
    st = ndimage.generate_binary_structure(2, 1)
    zsel = np.nonzero((F.zs >= 1.25) & (F.zs <= P1[5] - 0.05))[0]
    for k in zsel:
        pa = pocket_air[:, :, k]
        wk = wood_fin[:, :, k]
        if not wk.any() or not air_other[:, :, k].any():
            continue
        from_x = wk & np.roll(pa, 1, axis=0)                       # pocket on the -x side: the inboard end
        from_y = wk & (np.roll(pa, 1, axis=1) | np.roll(pa, -1, axis=1))
        dist = ndimage.distance_transform_edt(~air_other[:, :, k], sampling=F.h)
        for face, kind in ((from_y, 'y'), (from_x, 'x')):
            for i, j in zip(*np.nonzero(face)):
                x, y = FX[i, j], abs(FY[i, j])
                if kind == 'y' and x < P1[1]:
                    g, key = walls['block pocket, sides'], round(math.floor(x * 5) / 5, 1)
                elif kind == 'y' and x <= P2[1]:
                    g, key = walls['journal relief, sides'], round(math.floor(x * 5) / 5, 1)
                elif kind == 'x' and abs(x - P1[1]) < 0.1 and y > P2[3]:
                    g, key = walls['block pocket, inboard end (beside the relief)'], round(math.floor(y * 5) / 5, 1)
                else:
                    continue
                v = float(dist[i, j]) - hh
                g[key] = min(g.get(key, 99.0), v)
    wout = {}
    for nm, g in walls.items():
        pr = sorted(g.items())
        thin = [k for k, v in pr if v < WOOD_MIN]
        wout[nm] = {'min': round(min(v for _k, v in pr), 2) if pr else None,
                    ('under 1.5 at ' + ('|y|' if 'inboard' in nm else 'x')): [min(thin), max(thin)] if thin else None,
                    'by_' + ('abs_y' if 'inboard' in nm else 'x'): [[k, round(v, 2)] for k, v in pr][::2]}
    wout['note'] = ('horizontal distance from each pocket face voxel to the nearest air that is not the pocket (outside the outline, '
                    'the lid-ear trough, the opening), z 1.25..4.45, less half a voxel; min over z and over both sides')
    wout['corners where a wall runs out'] = {
        'brow tip: pocket side meets the outline r %.1f, wedge deg' % DISC_R: round(math.degrees(math.acos(P1[3] / DISC_R)), 1),
        'relief side meets the lid-ear trough: post between pocket, relief and trough, deg': 90.0}
    out['walls_to_outside_mm'] = wout

    # 4. the reliefs and the opening of front_relief.json, the six screws, the stones' pockets
    rr = []
    for i, r in enumerate(rel['reliefs']):
        pts = np.asarray(r['loop']) if 'loop' in r else np.array([[r['x'], r['y']]])
        rad = 0.0 if 'loop' in r else r['r']
        g = min(plan_gap_box(P, p, rad) for p in pts for P in (P1, P2))
        rr.append((g, i))
    g, i = min(rr)
    out['front_relief_json'] = {
        'read': rel_mtime, 'reliefs': len(rel['reliefs']),
        'nearest relief to a pocket, plan mm': round(g, 2), 'which': i,
        'its conflict at the journal (wood on the gimbal stub, x -28.59..-26.99)': 'removed by the journal relief; '
        'gimbal ring to the wood as cut is in moving_parts_to_wood_as_cut_mm',
        'opening': 'included in the column and wall checks (its loop, z %.1f..%.1f)' % (op['z0'], op['z1'])}
    crest = json.load(open(CREST_JSON))
    scr = [tuple(p) for p in crest['screws']]
    cbr = crest['screw_cbore_r']
    out['front_screws'] = {'from': 'crest_layout.json screws', 'counterbore_r': cbr, 'hole_r': FRONT_SCREW_HOLE_R,
                           'counterbore_to_nearest_pocket_mm': round(min(plan_gap_box(P, p, cbr) for p in scr for P in (P1, P2)), 2),
                           'hole_to_nearest_pocket_mm': round(min(plan_gap_box(P, p, FRONT_SCREW_HOLE_R) for p in scr for P in (P1, P2)), 2)}
    st_g = min((min(plan_gap_box(P, q) for q in part['pocket'] for P in (P1, P2)), part['name'])
               for part in crest['parts'] if 'pocket' in part)
    out['stone_pockets'] = {'from': 'crest_layout.json parts[].pocket', 'nearest': st_g[1], 'plan_mm': round(st_g[0], 2)}
    # 5. the screwed bearing cap, for "why not"
    pocket_band = (DISC_R - WOOD_MIN) - LID_CAV_R
    out['bearing_cap_band_mm'] = {'pocket band r %.1f..%.1f' % (LID_CAV_R, DISC_R - WOOD_MIN): round(pocket_band, 2),
                                  'a cap screw needs, with the gaps': round(M2_CB_D + 2 * CAP_WALL + 2 * CLR, 2),
                                  'cap band, inside the gaps': round(pocket_band - 2 * CLR, 2),
                                  'a cap screw needs, without the gaps': round(M2_CB_D + 2 * CAP_WALL, 2)}
    out['note'] = 'pose: the one in the meshes; the wooden front is ref/eye_front_one_piece.mesh.json, before the reliefs'
    return out, V, (F, wood_fin, removed, left_in_D, D)


# ---------------------------------------------------------------- the inventory
def inventory(T):
    rows = []
    jr, jm = bore_arcs(T, 'journal', *STUB_BRG, STUB_R + STUB_CLR)
    rows.append(dict(name='pitch stub journal (left)', axis='x', at=list(STUB_BRG), centre=[0.0, 0.0],
                     r=STUB_R + STUB_CLR, turns='gimbal ring stub r 2.2 (printed), on its M3 core',
                     in_front_deg=jm[WOOD], in_cover_deg=jm[COVER], open_deg=jm['open'], stations=jr,
                     verdict='split', fix='cover keeps its lower half; the wood half becomes a relief, 0.6 mm off the stub at the sides',
                     after={'front': 0.0, 'cover': 180.0, 'clear': 180.0}))
    tr, tm = bore_arcs(T, 'thread', *M3_THREAD_NEW, PIV_CORE_R, n=8)
    rows.append(dict(name='M3 pitch axle thread (brow nose)', axis='x', at=list(M3_THREAD_NEW), centre=[0.0, 0.0],
                     r=PIV_CORE_R, turns='nothing: the M3 is screwed in and the stub turns on its shank',
                     in_front_deg=tm[WOOD], in_cover_deg=tm[COVER], open_deg=tm['open'], stations=tr,
                     verdict='split', fix='pivot_cap_nose: the cover rises through the joint round it',
                     after={'front': 0.0, 'cover': 360.0}))
    hr, hm = bore_arcs(T, 'head', -33.6, PIV_HEAD_X, PIV_HEAD_R, n=4)
    rows.append(dict(name='M3 head seat and clearance (brow tip)', axis='x', at=[-33.7, PIV_HEAD_X], centre=[0.0, 0.0],
                     r=PIV_HEAD_R, turns='nothing: the bolt head', in_front_deg=hm[WOOD], in_cover_deg=hm[COVER],
                     open_deg=hm['open'], stations=hr, verdict='split', fix='inside pivot_cap_nose', after={'front': 0.0, 'cover': 360.0}))
    rr, rm = bore_arcs(T, 'right', BOSS_BRG[0], BOSS_LAND_X1, BOSS_R + 0.25, n=5)
    rows.append(dict(name='pitch boss bearing (right)', axis='x', at=[BOSS_BRG[0], BOSS_LAND_X1], centre=[0.0, 0.0], r=BOSS_R + 0.25,
                     turns='gimbal ring boss r 4.5 (printed); the pitch servo shaft carries this end',
                     in_front_deg=rm[WOOD], in_cover_deg=rm[COVER], open_deg=rm['open'], stations=rr,
                     verdict='printed already', fix='leave it',
                     span_note='the land, where the bearing is measured: BOSS_BRG is drawn to %.2f, but the horn bore r 6.6 starts at %.2f' % (BOSS_BRG[1], BOSS_LAND_X1)))
    sh = np.concatenate([T[WOOD].reshape(-1, 3), T[COVER].reshape(-1, 3)])
    kd = cKDTree(sh)
    inner = [
        ('yaw pivot cones (+y, -y)', 'y', [17.4, 18.6], 'yaw member on the gimbal ring cones, 45 deg', [(0, 18.0, 0), (0, -18.0, 0)]),
        ('lid ears on the stubs (+x, -x)', 'x', [22.5, 26.4], 'both lids on the gimbal stubs r 2.2 (C-clip ears, 0.35 play)',
         [(24.4, 0, 0), (-24.4, 0, 0)]),
        ('lower lid sleeve under the upper lid ears', 'x', [24.4, 26.4], 'upper lid on the lower lid sleeve r 3.2',
         [(25.4, 0, 0), (-25.4, 0, 0)]),
        ('lid link pivots (M2 x 4)', 'x', [27.25, 38.1], 'printed links on printed cranks', [(28.0, 0, 9.0), (37.3, 0, 9.0)]),
        ('lid socket pins and yaw ball links', '-', [], 'printed pins and sockets on the stock horns', []),
        ('servo output shafts', 'z/x', [], 'inside each servo', []),
    ]
    for nm, ax, at, what, pts in inner:
        d = round(float(kd.query(np.array(pts, float))[0].min()), 2) if pts else None
        rows.append(dict(name=nm, axis=ax, at=at, turns=what, in_front_deg=0.0, in_cover_deg=0.0,
                         nearest_front_or_cover_mm=d, verdict='printed already', fix='leave it'))
    return rows


# ---------------------------------------------------------------- picture
def picture(T, cap, pockets, V, fine):
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib.patches import Rectangle, Circle
    except Exception as exc:
        print('no picture (%s): run with the gaze venv' % exc)
        return
    F, wood_fin, removed, left_in_D, D = fine
    blk = cap['solids'][0]['box']
    P1, P2 = pockets[0]['box'], pockets[1]['box']
    fig, axs = plt.subplots(2, 2, figsize=(12, 9))
    cw, cc, cg = '#c8a26b', '#555555', '#3a7bd5'

    def raster_xz(ax, y0):
        xs = np.arange(-35.5, -23.5, 0.05)
        zs = np.arange(-6, 9, 0.05)
        img = np.ones((len(zs), len(xs), 3))
        for name, col in ((COVER, cc), (WOOD, cw), (RING, cg), ('Upper lid', '#9b59b6'), ('Lower lid', '#8e44ad')):
            k, z0, z1, _ = sc.runs(T[name], xs, np.array([y0]))
            rgb = np.array(matplotlib.colors.to_rgb(col))
            for kk, a, b in zip(k, z0, z1):
                img[(zs >= a) & (zs <= b), kk] = rgb
        ax.imshow(img, origin='lower', extent=[xs[0], xs[-1], zs[0], zs[-1]], aspect='equal')

    def raster_yz(ax, x0):
        ys = np.arange(-10, 10, 0.05)
        zs = np.arange(-6, 9, 0.05)
        img = np.ones((len(zs), len(ys), 3))
        for name, col in ((COVER, cc), (WOOD, cw), (RING, cg)):
            k, z0, z1, _ = sc.runs(T[name], np.array([x0]), ys)
            rgb = np.array(matplotlib.colors.to_rgb(col))
            for kk, a, b in zip(k, z0, z1):
                img[(zs >= a) & (zs <= b), kk] = rgb
        ax.imshow(img, origin='lower', extent=[ys[0], ys[-1], zs[0], zs[-1]], aspect='equal')

    ax = axs[0, 0]
    raster_xz(ax, 0.0073)
    ax.add_patch(Rectangle((blk[0], blk[4]), cap['solids'][1]['box'][1] - blk[0], blk[5] - blk[4], fill=False, ec='#e67e22', lw=2, label='pivot_cap_nose (cover)'))
    for P, ls in ((P1, '--'), (P2, ':')):
        ax.add_patch(Rectangle((max(P[0], -35.4), 0), P[1] - max(P[0], -35.4), P[5], fill=False, ec='red', ls=ls, lw=1.2))
    ax.set_title('v63 at y = 0: wood (tan), cover (grey), gimbal stub (blue)\norange = new printed block, red = wood pockets')
    ax.set_xlabel('x (mm)'); ax.set_ylabel('z (mm)'); ax.legend(loc='lower left', fontsize=8)
    for ax, x0, ttl in ((axs[0, 1], -30.5, 'section x = -30.5: the M3 thread, split in v63'),
                        (axs[1, 0], -27.7, 'section x = -27.7: the stub journal, split in v63')):
        raster_yz(ax, x0)
        if x0 < blk[1]:
            ax.add_patch(Rectangle((blk[2], 0), blk[3] - blk[2], blk[5], fill=False, ec='#e67e22', lw=2))
            ax.add_patch(Rectangle((P1[2], 0), P1[3] - P1[2], P1[5], fill=False, ec='red', ls='--'))
            ax.add_patch(Circle((0, 0), PIV_CORE_R, fill=False, ec='k', lw=1))
        else:
            ax.add_patch(Rectangle((P2[2], 0), P2[3] - P2[2], P2[5], fill=False, ec='red', ls=':'))
            ax.add_patch(Circle((0, 0), STUB_R + STUB_CLR, fill=False, ec='k', lw=1))
        ax.set_title(ttl); ax.set_xlabel('y (mm)'); ax.set_ylabel('z (mm)')
    # plan at z 3: the wood as T1 leaves it, the block's outline, what the cutter cannot reach
    ax = axs[1, 1]
    k = int(np.searchsorted(F.zs, 3.0))
    img = np.ones(wood_fin.shape[:2] + (3,))
    img[wood_fin[:, :, k]] = matplotlib.colors.to_rgb(cw)
    img[left_in_D[:, :, k]] = (0.85, 0.1, 0.1)
    ax.imshow(np.transpose(img, (1, 0, 2)), origin='lower', extent=[F.xs[0], F.xs[-1], F.ys[0], F.ys[-1]], aspect='equal')
    ob = block_outline(True)
    ax.plot(np.r_[ob[:, 0], ob[0, 0]], np.r_[ob[:, 1], ob[0, 1]], color='#e67e22', lw=2)
    for P, ls in ((P1, '--'), (P2, ':')):
        ax.add_patch(Rectangle((max(P[0], F.xs[0]), P[2]), P[1] - max(P[0], F.xs[0]), P[3] - P[2], fill=False, ec='red', ls=ls, lw=0.8))
    ax.plot([MNT_R * -1], [0], 'kx')
    ax.set_xlim(-35.0, -24.5); ax.set_ylim(-7, 7)
    ax.set_title('plan at z = 3: wood as the 1/8 in cutter leaves it (tan),\n'
                 'its R1.59 corners (red), block with R%.1f corners (orange)' % BLK_CORNER_R)
    ax.set_xlabel('x (mm)'); ax.set_ylabel('y (mm)')
    fig.tight_layout()
    fig.savefig(OUT_PNG, dpi=110)
    print('wrote', OUT_PNG)


def main():
    T = load()
    inv = inventory(T)
    cap, pockets = design()
    chk, V, fine = check(T, cap, pockets)
    fr, _ = V.solid(FRAME)
    i, j = np.searchsorted(V.xs, -MNT_R), np.searchsorted(V.ys, 0.0)
    col = fr[i, j]
    gaps = V.zs[np.nonzero(np.diff(col.astype(np.int8)) == -1)[0]]
    chk['v63_frame_stone_thread_at_180deg_bottom_z'] = round(float(gaps.min()), 2) if len(gaps) else None
    bores = []
    for r in inv:
        b = {k: r[k] for k in ('name', 'axis', 'at', 'turns', 'in_front_deg', 'in_cover_deg', 'verdict', 'fix') if k in r}
        for k in ('centre', 'r', 'open_deg', 'after', 'nearest_front_or_cover_mm', 'span_note'):
            if k in r:
                b[k] = r[k]
        if 'stations' in r:
            b['stations'] = [{'x': x, 'front': a[WOOD], 'cover': a[COVER], 'open': a['open']} for x, a in r['stations']]
        bores.append(b)
    doc = {
        'frame': "eye native: x up the module, y across (+y the wearer's right), z out of the face; split face z = 0; mm",
        'source': 'measured on ref/eye_v63_bodies.mesh.json and ref/eye_front_one_piece.mesh.json by software/utilities/eye_pivot.py; '
                  'docs/eye-pivot.md',
        'bores': bores,
        'caps': [cap],
        'front_pockets': pockets,
        'cover_changes': [
            'Add pivot_cap_nose to the back cover as cover material (a union, no seam): box x %.2f..%.2f, |y| <= %.2f, '
            'z 0..%.2f, with a neck |y| <= %.2f on to x %.2f; round its two inboard vertical corners R%.2f (centres x %.2f, y +-%.2f); '
            'trim the tip to the outline r %.1f. It swallows the register lip there.'
            % (BLK_X[0], BLK_STEP_X, BLK_HY, BLK_Z1, BLK_NECK_HY, BLK_X[1], BLK_CORNER_R, BLK_STEP_X - BLK_CORNER_R,
               BLK_HY - BLK_CORNER_R, DISC_R),
            'Re-run _pivot_bolt_cut through it: core r 1.30 to x -28.6, clearance r 1.60 to x -32.5, head seat r 3.05 to x -32.3. '
            'The M3 then threads x -32.3..-28.6 in PC all round (3.7 mm); its docstring\'s "split between the halves" stops being true.',
            'Print the block\'s hole as a teardrop pointing +z (the cover prints back-down), capped at z 3.5 so 0.7 mm of roof stays over the head seat.',
            'Front (frame/wood): cut the block\'s pocket from the split face, x -35.0..-28.5, |y| <= 4.35, to z 4.5, open through the brow tip; '
            'and replace the upper half-bore over STUB_BRG (teardrop r 2.4) with a flat relief x -28.5..-26.5, |y| <= 2.8, to z 4.5, open into the lid-ear trough. '
            'Both with the 1/8 in flat (R%.4f in the two inside corners); no dogbones.' % CUTTER_R,
            'The left stub then sits in the cover\'s 180 deg half-bore and is held toward the face only by its M3 core: the front no longer cradles it '
            'while the core is dropped into a face-down front. The core rests on the eyeball and lids until the cover goes on.',
            'Drop the stone-holder thread at 180 degrees (x -30.25, y 0) from the eye\'s own frame: it would break into the pocket. '
            'The master already fills all twelve.',
        ],
        'checks': chk,
    }
    with open(OUT_JSON, 'w') as fh:
        json.dump(rnd(doc), fh, indent=1)
    print('wrote', OUT_JSON)
    for b in bores:
        print('%-42s front %5.1f  cover %5.1f  %s' % (b['name'], b['in_front_deg'], b['in_cover_deg'], b['verdict']))
    print(json.dumps(rnd(chk), indent=1))
    picture(T, cap, pockets, V, fine)


if __name__ == '__main__':
    main()
