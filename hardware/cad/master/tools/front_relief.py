"""What a cutter from the back leaves in the wooden front, the reliefs that clear it, and a
thicker edge for the eye's opening.

    ~/.local/share/crown-gaze-venv/bin/python -I front_relief.py

reads   ../ref/eye_v63_columns.npz (shell_columns.py), ../ref/*.mesh.json for the fine check,
        ../crest_layout.json, ../eye_pivot.json, FRONT_SCREWS in ../fusion_master.py
writes  ../front_relief.json, ../front-relief.png, and prints every table in
        ../docs/front-relief.md

Frame: the eye's native one - x up the module, y across (+y the wearer's right), z out of
the face; the split face is z = 0.  The method, the numbers and what was not checked are in
../docs/front-relief.md.
"""
import ast
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)   # -I leaves this folder off the path

import numpy as np
from scipy import ndimage as nd

from shell_columns import BODIES, FRONT, FRONT_KEY, dense, load, runs, tris

ROOT = os.path.join(HERE, '..')
OUT_JSON = os.path.join(ROOT, 'front_relief.json')
OUT_PNG = os.path.join(ROOT, 'front-relief.png')

R_TOOLS = {'1/8 in (T1, T13)': 1.5875, '1.8 corn (T8)': 0.9, '1.5 corn (T7)': 0.75}
R_EIGHTH = 1.5875
DZ = 0.05                         # slice step; slices sit half a step off the drawn levels
Z_TOP = 16.6                      # above the deepest back cavity (16.2)
C_FIXED, C_MOVING = 0.3, 0.4      # clearance asked of leftover wood; docs, "Clearances"
REPORT = 1.0                      # leftover nearer than this to a part is listed
NOT_PARTS = ('Front frame', 'Back cover', 'Board', 'Gimbal ring (pitch) :: Fins',
             'Eyeball (glue in) :: Iris', 'Eyeball (glue in) :: Pupil')
FIXED = ('Servo',)

# relief rules (the brief): wood left to the outside, rebate, screws, opening; under pockets
RELIEF_R = 1.7
WALL_MIN, FLOOR_MIN = 1.5, 2.0
REBATE_Z = 1.15                   # the register rebate over the cover's lip
WALL_OTHER = 0.8                  # least wood a relief leaves to a neighbouring cavity; docs, "Reliefs"
MARGIN = 0.05                     # reliefs cover leftover one grid cell past the clearance
FEATHER = 1.0                     # longest sliver thinner than WALL_OTHER a relief may make; docs, "Reliefs"
FEATHER_H = 0.75                  # ... that stays thin over this much height
BREAK = 0.5                       # a relief that enters a cavity goes this far into it
REPAIRS = 20                      # candidates with a feather that the search tries lengthening
MAX_FIN_FAILS = 200               # ... and how many with a feather it looks at before giving up
FINE_RES, FINE_DZ = 0.02, 0.025   # the check round each relief, rastered again from the meshes
FINE_MARGIN = 0.02                # reliefs grow until the fine check finds nothing under clearance + this
FINE_PAD = 3.4                    # past 2 cutter radii, so the crop does not change what the cutter reaches
CREST_FACE_Z = 19.5               # fusion_master.py: PLATE_BACK_Z + PLATE_WOOD_T, the face the pockets are cut from


def front_screws():
    """FRONT_SCREWS from fusion_master.py, so the two never drift apart."""
    src = open(os.path.join(ROOT, 'fusion_master.py')).read()
    m = re.search(r'^FRONT_SCREWS = (\(.*?\n\))', src, re.S | re.M)
    body = re.sub(r'#[^\n]*', '', m.group(1))
    cb = re.search(r'^FRONT_SCREW_CLR_R, FRONT_SCREW_CB_R = ([\d.]+), ([\d.]+)', src, re.M)
    return ast.literal_eval(body), float(cb.group(1)), float(cb.group(2))


class Model:
    """The front as one run of wood per column, lo..hi, and the eye's parts as runs."""

    def __init__(self):
        self.xs, self.ys, self.res, F, B = load()
        self.lo = np.where(F['n'] > 0, F['lo'], np.inf)
        self.hi = np.where(F['n'] > 0, F['hi'], -np.inf)
        self.n_runs = F['n']
        self.shape = self.lo.shape
        self.names = [k for k in B if not k.startswith(NOT_PARTS)]
        ks, z0s, z1s, ids = [], [], [], []
        for i, nm in enumerate(self.names):
            k, a, b = B[nm]
            keep = b > -1.0                       # only what reaches up near the split face
            ks.append(k[keep]); z0s.append(a[keep]); z1s.append(b[keep])
            ids.append(np.full(keep.sum(), i, np.int16))
        self.pk, self.pz0, self.pz1, self.pid = map(np.concatenate, (ks, z0s, z1s, ids))
        self.fixed = np.array([nm.startswith(FIXED) for nm in self.names])
        self.X, self.Y = np.meshgrid(self.xs, self.ys, indexing='ij')

    def parts_at(self, z0, z1=None):
        """Which part fills each cell somewhere in z0..z1 (-1: none). Last listed wins."""
        z1 = z0 if z1 is None else z1
        m = (self.pz0 <= z1) & (self.pz1 >= z0)
        out = np.full(self.lo.size, -1, np.int16)
        out[self.pk[m]] = self.pid[m]
        return out.reshape(self.shape)

    def ij(self, x, y):
        return int(round((x - self.xs[0]) / self.res)), int(round((y - self.ys[0]) / self.res))


class Meshes:
    """The front's and the parts' triangles, for rastering a window again at a finer step."""

    def __init__(self, names):
        self.front = tris(json.load(open(FRONT))[FRONT_KEY])
        B = json.load(open(BODIES))
        self.parts = [tris(B[nm]) for nm in names]
        self.names = list(names)


class Fine(Model):
    """A Model of one window (x0, x1, y0, y1), rastered from the meshes at res."""

    def __init__(self, meshes, box, res=FINE_RES, fixed=None):
        x0, x1, y0, y1 = box
        self.res = res
        self.xs = np.arange(x0, x1, res) + 0.00377      # off the mesh's round-number vertices
        self.ys = np.arange(y0, y1, res) + 0.00213
        self.shape = (len(self.xs), len(self.ys))
        n = self.shape[0] * self.shape[1]

        def crop(T):
            m = ((T[:, :, 0].max(1) >= x0) & (T[:, :, 0].min(1) <= x1)
                 & (T[:, :, 1].max(1) >= y0) & (T[:, :, 1].min(1) <= y1))
            return T[m]

        k, z0, z1, _odd = runs(crop(meshes.front), self.xs, self.ys)
        nr, lo, hi = dense(k, z0, z1, n)
        self.n_runs = nr.reshape(self.shape)
        self.lo = np.where(nr > 0, lo, np.inf).reshape(self.shape).astype(float)
        self.hi = np.where(nr > 0, hi, -np.inf).reshape(self.shape).astype(float)
        self.names = meshes.names
        ks, z0s, z1s, ids = [], [], [], []
        for i, T in enumerate(meshes.parts):
            k, a, b, _odd = runs(crop(T), self.xs, self.ys)
            keep = b > -1.0
            ks.append(k[keep]); z0s.append(a[keep]); z1s.append(b[keep])
            ids.append(np.full(keep.sum(), i, np.int16))
        self.pk, self.pz0, self.pz1, self.pid = map(np.concatenate, (ks, z0s, z1s, ids))
        self.fixed = fixed
        self.X, self.Y = np.meshgrid(self.xs, self.ys, indexing='ij')


def face_top(M, lay, screws, cb_r):
    """The wood's top as it will be built: the mesh's, lowered to the current pockets' floors
    and the counterbores' floors (the mesh has the pockets as they were before 2026-11-29)."""
    top = M.hi.copy()
    pockets = np.zeros(M.shape, bool)
    for p in lay['parts']:
        P = inside(M, p['pocket'])
        pockets |= P
        top[P] = np.minimum(top[P], CREST_FACE_Z - p['depth'])
    for (sx, sy), _l, floor in screws:
        C = np.hypot(M.X - sx, M.Y - sy) <= cb_r
        top[C] = np.minimum(top[C], floor)
    return top, pockets


def screw_holes(M, screws, clr_r):
    """Columns the screws' clearance holes take out, at the radius fusion_master.py drills."""
    H = np.zeros(M.shape, bool)
    for (sx, sy), _l, _f in screws:
        H |= np.hypot(M.X - sx, M.Y - sy) <= clr_r
    return H


def pivot_pockets(M, lo, hi, piv):
    """eye_pivot.json's pockets cut from the back: wood under each one's top goes."""
    lo, hi = lo.copy(), hi.copy()
    for pk in piv.get('front_pockets', []):
        if 'box' in pk:
            x0, x1, y0, y1, _z0, z1 = pk['box']
            S = (M.X >= x0) & (M.X <= x1) & (M.Y >= y0) & (M.Y <= y1)
        else:
            c = pk['cyl']
            z1 = max(c['p0'][2], c['p1'][2])
            S = np.hypot(M.X - c['p0'][0], M.Y - c['p0'][1]) <= c['r']
        cut = S & (lo < z1)
        gone = cut & (hi <= z1)
        lo[cut] = z1
        lo[gone], hi[gone] = np.inf, -np.inf
    return lo, hi


def leftover(M, lo, radii, zs):
    """Per slice and cutter radius: wood a flat cutter from the back cannot take out, near a part.

    Air reachable from the back at z is lo > z.  A cutter of radius r takes out the opening
    of that air by a disc of r; the rest of the air is left as wood.  Kept only where a part
    is within REPORT in xy within REPORT in z, to keep the list short."""
    out = {r: [] for r in radii}
    px = M.res
    for z in zs:
        A = lo > z
        if not A.any():
            continue
        near = nd.distance_transform_edt(M.parts_at(z - REPORT, z + REPORT) < 0) * px <= REPORT
        eA = nd.distance_transform_edt(A) * px
        for r in radii:
            cut = nd.distance_transform_edt(eA < r) * px <= r
            L = A & ~cut & near
            i, j = np.nonzero(L)
            out[r].append(np.c_[i, j, np.full(len(i), z)])
    return {r: (np.concatenate(v) if v else np.zeros((0, 3))) for r, v in out.items()}


def distances(M, vox, zs, cmax=REPORT):
    """3D distance from each leftover voxel (i, j, z) to the nearest part, and which part.

    Each slice's parts are distance-transformed in xy; a voxel takes the least
    sqrt(d_xy^2 + dz^2) over the slices within cmax of it."""
    d = np.full(len(vox), np.inf)
    who = np.full(len(vox), -1, int)
    if not len(vox):
        return d, who
    I, J, Z = vox[:, 0].astype(int), vox[:, 1].astype(int), vox[:, 2]
    for zl in zs:
        sel = np.nonzero(np.abs(Z - zl) <= cmax + 1e-9)[0]
        if not len(sel):
            continue
        P = M.parts_at(zl)
        if (P < 0).all():
            continue
        dist, (ii, jj) = nd.distance_transform_edt(P < 0, return_indices=True)
        dd = np.hypot(dist[I[sel], J[sel]] * M.res, Z[sel] - zl)
        better = dd < d[sel]
        d[sel[better]] = dd[better]
        who[sel[better]] = P[ii[I[sel], J[sel]], jj[I[sel], J[sel]]][better]
    return d, who


def conflicts(M, vox, d, who, margin=0.0):
    """Leftover voxels nearer a part than its clearance (+ margin): (mask, clearance per voxel)."""
    c = np.where(M.fixed[np.maximum(who, 0)], C_FIXED, C_MOVING) + margin
    return (who >= 0) & (d < c), c


def clusters(M, vox, mask, grow=0.3):
    """Group conflicting voxels that are near each other in xy. Returns a list of index arrays."""
    sel = np.nonzero(mask)[0]
    if not len(sel):
        return []
    I, J = vox[sel, 0].astype(int), vox[sel, 1].astype(int)
    G = np.zeros(M.shape, bool)
    G[I, J] = True
    lab, n = nd.label(nd.binary_dilation(G, iterations=int(round(grow / M.res))))
    L = lab[I, J]
    return [sel[L == k] for k in range(1, n + 1)]


def inside(M, poly):
    """Grid cells inside a closed polygon of (x, y)."""
    poly = np.asarray(poly, float)
    X, Y = M.X, M.Y
    c = np.zeros(M.shape, bool)
    for (a, b), (p, q) in zip(poly, np.roll(poly, -1, 0)):
        if b == q:
            continue
        m = (b > Y) != (q > Y)
        c ^= m & (X < a + (Y - b) * (p - a) / (q - b))
    return c


def stadium(M, p1, p2, r, win=None):
    """Cells within r of the segment p1-p2 (a disc when p1 == p2)."""
    X, Y = (M.X, M.Y) if win is None else (M.X[win], M.Y[win])
    p1, p2 = np.asarray(p1, float), np.asarray(p2, float)
    v = p2 - p1
    L2 = float(v @ v)
    t = np.zeros(X.shape) if L2 < 1e-12 else np.clip(((X - p1[0]) * v[0] + (Y - p1[1]) * v[1]) / L2, 0, 1)
    return np.hypot(X - p1[0] - t * v[0], Y - p1[1] - t * v[1]) <= r


def seg_dist(pts, p1, p2):
    """Distance from each point to the segment p1-p2."""
    p1, p2 = np.asarray(p1, float), np.asarray(p2, float)
    v = p2 - p1
    L2 = float(v @ v)
    t = np.zeros(len(pts)) if L2 < 1e-12 else np.clip(((pts - p1) @ v) / L2, 0, 1)
    return np.hypot(*(pts - p1 - t[:, None] * v).T)


def stadium_loop(p1, p2, r, step=0.4):
    """A slot's outline as points no more than step apart, anticlockwise."""
    p1, p2 = np.asarray(p1, float), np.asarray(p2, float)
    v = p2 - p1
    a = np.arctan2(v[1], v[0]) if v @ v > 1e-12 else 0.0
    n = max(8, int(np.ceil(np.pi * r / step)))
    pts = []
    for c, a0 in ((p2, a - np.pi / 2), (p1, a + np.pi / 2)):
        for t in np.linspace(a0, a0 + np.pi, n + 1):
            pts.append(c + r * np.array([np.cos(t), np.sin(t)]))
    pts = np.array(pts)
    seg = np.hypot(*np.diff(np.r_[pts, pts[:1]], axis=0).T)   # the straight sides may need filling
    out = []
    for p, q, s in zip(pts, np.roll(pts, -1, 0), seg):
        k = max(1, int(np.ceil(s / step)))
        out.extend(p + (q - p) * f for f in np.arange(k) / k)
    return np.round(np.array(out), 3)


def removed(M, lo, S, z1):
    """Wood (mm3) a relief S cut from the back up to z1 takes out."""
    w = S & np.isfinite(lo) & (lo < z1)
    return float((z1 - lo[w]).sum() * M.res ** 2)


def best_relief(M, lo, pts, z1, fault, r=RELIEF_R):
    """The disc of radius r - or failing that the slot - that covers every point in pts and
    removes least wood, among those fault() finds nothing wrong with; one that leaves a feather
    may be lengthened toward it.  Returns (p1, p2, volume) or None."""
    pts = np.asarray(pts, float)
    cen = pts.mean(0)
    rc = r - 0.02                                 # cover with a little to spare: the output is rounded
    i0, j0 = M.ij(*(pts.min(0) - r - 0.5))
    i1, j1 = M.ij(*(pts.max(0) + r + 0.5))
    win = (slice(max(i0, 0), i1 + 1), slice(max(j0, 0), j1 + 1))
    lw = lo[win]
    cut = np.where(np.isfinite(lw) & (lw < z1), z1 - lw, 0.0) * M.res ** 2
    cands = []
    # discs: every centre within r of all the points
    far = np.zeros(M.X[win].shape)
    for p in pts[::max(1, len(pts) // 400)]:
        far = np.maximum(far, np.hypot(M.X[win] - p[0], M.Y[win] - p[1]))
    for ii, jj in zip(*np.nonzero(far <= rc - M.res)):
        c = (M.X[win][ii, jj], M.Y[win][ii, jj])
        if np.hypot(pts[:, 0] - c[0], pts[:, 1] - c[1]).max() <= rc:
            cands.append((float(cut[stadium(M, c, c, r, win)].sum()), c, c))
    if not cands:
        span = np.ptp(pts, 0).max() + 2 * r
        for th in np.radians(np.arange(0, 180, 2)):
            u = np.array([np.cos(th), np.sin(th)])
            nrm = np.array([-u[1], u[0]])
            t = (pts - cen) @ u
            for o in np.arange(-span, span + 1e-9, 0.05):
                dp = (pts - cen) @ nrm - o
                if np.abs(dp).max() > rc:
                    continue
                s = np.sqrt(rc * rc - dp * dp)
                a, b = (t - s).max(), (t + s).min()
                p1, p2 = cen + o * nrm + b * u, cen + o * nrm + a * u
                cands.append((float(cut[stadium(M, p1, p2, r, win)].sum()), tuple(p1), tuple(p2)))
    best, repairs, fins = None, 0, 0
    for vol, p1, p2 in sorted(cands):
        if best is not None and vol >= best[2]:
            break
        if fins >= MAX_FIN_FAILS:
            break
        p1, p2 = np.array(p1), np.array(p2)
        f = fault(p1, p2)
        if f is None:
            best = (p1, p2, vol)
            break
        fins += f[0] == 'feather'
        if f[0] == 'feather' and repairs < REPAIRS:
            # a sliver: lengthen the relief toward it until it breaks through cleanly
            # (re-aimed at each step: beside a sloped wall the sliver moves as the relief grows)
            repairs += 1
            a, b = p1, p2
            for _step in range(12):
                q = np.asarray(f[1][:2])
                near_a = np.hypot(*(q - a)) <= np.hypot(*(q - b))
                e, o = (a, b) if near_a else (b, a)
                e2 = e + 0.2 * (q - e) / max(np.hypot(*(q - e)), 1e-9)
                if seg_dist(pts, e2, o).max() > rc:          # turning the slot would uncover a point:
                    ax = e - o                               # lengthen it along its axis instead
                    e2 = e + 0.2 * ax / np.hypot(*ax)
                a, b = (e2, o) if near_a else (o, e2)
                v2 = removed(M, lo, stadium(M, a, b, r), z1)
                if best is not None and v2 >= best[2]:
                    break
                f = fault(a, b)
                if f is None:
                    best = (a, b, v2)
                    break
                if f[0] != 'feather':
                    break
    if best is None:
        return None
    return np.round(best[0], 3), np.round(best[1], 3), best[2]


def relief_fault(M, ctx, p1, p2, z1, r=RELIEF_R, fin=None):
    """The brief's rules for a relief cut from the split face up to z1: wood left above it (to the
    top as it will be built), and round it to the outside, the opening, screw holes and the rebate;
    then no fin of wood longer than FEATHER (fin(p1, p2), on a finer grid, when given) and
    WALL_OTHER to other cavities.  Returns None, or (the rule broken, where)."""
    lo, top = ctx['lo'], ctx['top']
    pad = r + WALL_MIN + 1.0
    i0, j0 = M.ij(min(p1[0], p2[0]) - pad, min(p1[1], p2[1]) - pad)
    i1, j1 = M.ij(max(p1[0], p2[0]) + pad, max(p1[1], p2[1]) + pad)
    win = (slice(max(i0, 0), i1 + 1), slice(max(j0, 0), j1 + 1))
    S = stadium(M, p1, p2, r, win)
    lw, hw = lo[win], top[win]
    cutw = S & (lw < z1)
    need = np.where(ctx['pockets'][win], FLOOR_MIN, WALL_MIN)
    if (hw[cutw] - z1 < need[cutw] - 1e-6).any():
        return ('roof', None)
    rebate = nd.binary_opening(np.abs(lw - REBATE_Z) < 0.005, iterations=3)   # flat: not a slope crossing 1.15
    for z in np.arange(0.0, z1 + 1e-9, 0.25):
        E = ~np.isfinite(lw) | (hw < z) | rebate | ctx['holes'][win]
        if E.any() and (nd.distance_transform_edt(~E)[S] * M.res < WALL_MIN - 1e-6).any():
            return ('outside', z)
    Sf = stadium(M, p1, p2, r)
    lo2 = np.where(Sf & (lo < z1), z1, lo)
    if fin is not None:
        f = fin(p1, p2)
        if f[0] > FEATHER:
            return ('feather', f[1])
    w = walls(M, lo2, top, [Sf], [z1], stop=WALL_OTHER - 1e-6)[0]
    return ('wall', w) if w[0] < WALL_OTHER - 1e-6 else None


def feather(M, lo, lo2, hi, S, z1, step=0.25, stop=np.inf):
    """Longest fin of wood thinner than WALL_OTHER that the relief S makes, and where (mm).
    Thin wood is what an opening by a disc of WALL_OTHER / 2 takes away in a slice after the
    relief, where the relief brought air nearer; a fin is thin wood that stays so for FEATHER_H of height or more (beside
    a sloped wall the thin band moves at each height, and is no fin); its length is its bounding
    box's diagonal.  A fin thinner than the grid is not seen as wood, so a piece of the relief
    that enters a cavity by less than BREAK counts as one too.  walls() misses both."""
    i, j = np.nonzero(S)
    k = int(np.ceil((WALL_OTHER + 0.5) / M.res))
    win = (slice(max(i.min() - k, 0), i.max() + k + 1), slice(max(j.min() - k, 0), j.max() + k + 1))
    q = WALL_OTHER / 2 / M.res

    def thin(W):
        """W less its opening by a disc of q cells."""
        core = nd.distance_transform_edt(W) > q
        return W & ~(nd.distance_transform_edt(~core) <= q) if core.any() else W

    near = nd.distance_transform_edt(~S[win]) * M.res <= WALL_OTHER
    count = np.zeros(near.shape)
    zsum = np.zeros(near.shape)
    Sw = S[win]
    for z in np.arange(step / 2, z1, step):
        W0 = (lo[win] <= z) & (hi[win] >= z)
        W1 = (lo2[win] <= z) & (hi[win] >= z)
        closer = nd.distance_transform_edt(W1) < nd.distance_transform_edt(W0) - 0.5   # the relief brought air nearer
        new = thin(W1) & closer & near
        if (Sw & ~W0).any():
            depth = nd.distance_transform_edt(~W0) * M.res
            lab, n = nd.label(Sw & ~W0, structure=np.ones((3, 3)))
            deep = np.r_[False, nd.maximum(depth, lab, np.arange(1, n + 1)) >= BREAK]
            new |= (lab > 0) & ~deep[lab]
        count += new
        zsum += new * z
    fin = count * step >= FEATHER_H - 1e-9
    best = (0.0, None)
    if not fin.any():
        return best
    lab, n = nd.label(nd.binary_dilation(fin, iterations=int(np.ceil(0.1 / M.res))), structure=np.ones((3, 3)))
    lab[~fin] = 0                                   # pieces of one fin the raster split count as one
    for m, sl in enumerate(nd.find_objects(lab), 1):
        if sl is None:
            continue
        L = np.hypot(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) * M.res
        if L > best[0]:
            ci, cj = (sl[0].start + sl[0].stop) // 2, (sl[1].start + sl[1].stop) // 2
            c = lab[sl] == m
            best = (float(L), (float(M.xs[win[0].start + ci]), float(M.ys[win[1].start + cj]),
                               float(zsum[sl][c].sum() / count[sl][c].sum())))
    return best


def tool_profile(kind, res):
    """How far below its tip a tool's surface is, on a grid round its axis (inf outside it).
    'ball': T14, R0.5 ball on a 4.15 degree-a-side taper to the 1/8 in shank, 15 mm of flute."""
    rmax = R_EIGHTH
    k = int(np.ceil(rmax / res))
    q = np.arange(-k, k + 1) * res
    rho = np.hypot(*np.meshgrid(q, q, indexing='ij'))
    if kind == 'ball':
        R, a = 0.5, np.radians(4.15)
        r0, d0 = R * np.cos(a), R - R * np.sin(a)
        d = np.where(rho <= r0, R - np.sqrt(np.maximum(R * R - rho ** 2, 0)), d0 + (rho - r0) / np.tan(a))
    else:                                                    # a flat end mill of that radius
        d = np.zeros_like(rho)
        rmax = float(kind)
    d[rho > rmax] = np.inf
    return d


def machined(M, lo, box, kind):
    """The ceiling a vertical tool from the back leaves, on a crop: grey opening of lo by the
    tool's profile.  box = (x0, x1, y0, y1).  Returns (window, ceiling)."""
    i0, j0 = M.ij(box[0], box[2])
    i1, j1 = M.ij(box[1], box[3])
    win = (slice(i0, i1 + 1), slice(j0, j1 + 1))
    d = tool_profile(kind, M.res)
    foot = np.isfinite(d)
    s = np.where(foot, -d, 0.0)
    L = np.where(np.isfinite(lo[win]), lo[win], 50.0)
    h = nd.grey_erosion(L, footprint=foot, structure=s, mode='nearest')
    return win, np.minimum(nd.grey_dilation(h, footprint=foot, structure=s, mode='nearest'), L)


def drawn_clearance(M, lo, hi, zs, box=None):
    """Least 3D distance from the wood as drawn to each part: {part: (d, x, y, z)}."""
    vox = []
    for z in zs:
        W = (lo <= z) & (hi >= z)
        skin = W & nd.binary_dilation(~W)
        near = nd.distance_transform_edt(M.parts_at(z - REPORT, z + REPORT) < 0) * M.res <= REPORT
        m = skin & near
        if box is not None:
            m &= (M.X >= box[0]) & (M.X <= box[1]) & (M.Y >= box[2]) & (M.Y <= box[3])
        i, j = np.nonzero(m)
        vox.append(np.c_[i, j, np.full(len(i), z)])
    vox = np.concatenate(vox)
    d, who = distances(M, vox, zs)
    out = {}
    for w in np.unique(who[who >= 0]):
        m = who == w
        k = np.argmin(np.where(m, d, np.inf))
        out[M.names[w]] = (float(d[k]), float(M.xs[int(vox[k, 0])]), float(M.ys[int(vox[k, 1])]), float(vox[k, 2]))
    return out


# --- the run ---------------------------------------------------------------------------
TROUGH_PARTS = ('Gimbal ring', 'Upper lid', 'Lower lid')    # ride in half-round troughs; docs, "Troughs"
TROUGH_BOXES = {'pivots, -x end': (-33.0, -22.0, -9.0, 9.0), 'lid pivots, +x end': (22.0, 30.0, -9.0, 9.0)}
EDGE_T = 1.2                     # least wood at the opening's edge; docs, "The opening"
FLUTES = (('T1 1/8 in spiral O', 1.5875, 12.0), ('T13 corn 3.175', 1.5875, 12.0))


def survey(M, lo, radii, zs):
    """Leftover, its distance to the parts and the conflicts, per cutter radius."""
    L = leftover(M, lo, radii, zs)
    out = {}
    for r in radii:
        v = L[r]
        d, who = distances(M, v, zs)
        bad, c = conflicts(M, v, d, who)
        near, _c = conflicts(M, v, d, who, MARGIN)
        out[r] = dict(v=v, d=d, who=who, bad=bad, near=near)
    return out


def corner_table(M, s, lo, key='bad'):
    rows = []
    for idx in clusters(M, s['v'], s[key]):
        v = s['v'][idx]
        I, J, Z = v[:, 0].astype(int), v[:, 1].astype(int), v[:, 2]
        per = max(np.sum(Z == z) for z in np.unique(Z)) * M.res ** 2
        parts = sorted(set(M.names[w] for w in s['who'][idx]))
        rows.append(dict(x=(float(M.xs[I].min()), float(M.xs[I].max())), y=(float(M.ys[J].min()), float(M.ys[J].max())),
                         z=(float(Z.min() - DZ / 2), float(Z.max() + DZ / 2)), parts=parts,
                         d_min=float(s['d'][idx].min()), mm2=float(per), mm3=float(len(idx) * M.res ** 2 * DZ),
                         pts=np.unique(np.c_[M.xs[I], M.ys[J]], axis=0), roof=float(lo[I, J].max()),
                         trough=any(p.startswith(TROUGH_PARTS) for p in parts)))
    return rows


def print_corners(rows, title):
    print('\n%s' % title)
    print('| x | y | z | part | nearest | worst slice | volume |')
    print('|---|---|---|---|---|---|---|')
    for r in rows:
        print('| %.1f..%.1f | %.1f..%.1f | %.2f..%.2f | %s | %.2f | %.2f mm2 | %.2f mm3 |' % (
            r['x'] + r['y'] + r['z'] + (', '.join(p.replace(' (stock single-blade)', '') for p in r['parts']),
                                        r['d_min'], r['mm2'], r['mm3'])))


def trough_check(M, lo, zs):
    """What T14's ball and the 1/8 in flat leave in the pivot troughs, part by part."""
    rows = []
    for name, box in TROUGH_BOXES.items():
        for kind, label in (('ball', 'T14 ball R0.5'), (R_EIGHTH, 'T1 1/8 in flat')):
            win, g = machined(M, lo, box, kind)
            lw = lo[win]
            ii, jj = np.nonzero(np.isfinite(lw) & (g < lw - 1e-3))
            vox = [(i + win[0].start, j + win[1].start, z) for i, j in zip(ii, jj)
                   for z in zs[(zs > g[i, j]) & (zs < lw[i, j])]]
            vox = np.array(vox) if vox else np.zeros((0, 3))
            d, who = distances(M, vox, zs[zs < 13.0])
            for w in np.unique(who[who >= 0]):
                m = who == w
                k = np.argmin(np.where(m, d, np.inf))
                rows.append((name, label, M.names[w], float(d[k]), float(M.xs[int(vox[k, 0])]),
                             float(M.ys[int(vox[k, 1])]), float(vox[k, 2])))
    return rows


def fin_test(meshes, pts, z1, r=RELIEF_R):
    """fin(p1, p2): feather() of a relief round pts, on a FINE_RES raster of the meshes."""
    pts = np.asarray(pts, float)
    pad = r + WALL_OTHER + 3.0
    F = Fine(meshes, (pts[:, 0].min() - pad, pts[:, 0].max() + pad, pts[:, 1].min() - pad, pts[:, 1].max() + pad))

    def fin(p1, p2):
        S = stadium(F, p1, p2, r)
        return feather(F, F.lo, np.where(S & (F.lo < z1), z1, F.lo), F.hi, S, z1)
    return fin


def make_relief(M, ctx, pts, z1, parts, zr, d_min, meshes=None):
    """The least relief within the rules that covers pts, as front_relief.json has it, or None.
    With meshes, fins are looked for on a FINE_RES raster too.
    '_pts', '_parts' and '_zr' are kept for redesigning it and dropped from the file."""
    fin = fin_test(meshes, pts, z1) if meshes is not None else None
    got = best_relief(M, ctx['lo'], pts, z1, lambda a, b: relief_fault(M, ctx, a, b, z1, fin=fin))
    if got is None:
        return None
    p1, p2, vol = got
    tool = next(f'{nm} ({fl:.0f} mm flute)' for nm, rad, fl in FLUTES if fl >= z1)
    why = '%s, z %.2f..%.2f: a 1/8 in cutter leaves wood %.2f mm from it' % (' and '.join(parts), zr[0], zr[1], d_min)
    rel = dict(z0=0.0, z1=z1, why=why, depth_from_back=z1, tool=tool, removes_mm3=round(vol, 2))
    if np.allclose(p1, p2):
        rel = dict(x=float(p1[0]), y=float(p1[1]), r=RELIEF_R, **rel)
    else:
        rel = dict(loop=stadium_loop(p1, p2, RELIEF_R).tolist(),
                   slot={'from': [float(p1[0]), float(p1[1])], 'to': [float(p2[0]), float(p2[1])], 'r': RELIEF_R},
                   **rel)
    rel.update(_pts=np.asarray(pts, float), _parts=list(parts), _zr=tuple(zr), _d=d_min)
    if fin is not None:
        rel['_fin'] = fin(p1, p2)
    return rel


TROUGH_FINE = {'pivots, -x end': ((-32.0, -24.0, -6.5, 6.5), (-30.2, -25.6, -4.8, 4.8), 0.0125),
               'lid pivots, +x end': ((20.4, 31.6, -10.6, 10.6), (22.0, 30.0, -9.0, 9.0), 0.025)}


def trough_fine(M, meshes, piv=None, cmax=1.0):
    """trough_check() again on finer rasters of the meshes (raster, box checked, step), with the
    pivot pockets cut when piv is given: the coarse grid lets the ball reach too far."""
    rows = []
    for name, (raster, box, res) in TROUGH_FINE.items():
        F = Fine(meshes, raster, res=res, fixed=M.fixed)
        lo = F.lo if piv is None else pivot_pockets(F, F.lo, F.hi, piv)[0]
        zs = np.arange(res / 2, 13.0, res)
        win, g = machined(F, lo, box, 'ball')
        lw = lo[win]
        ii, jj = np.nonzero(np.isfinite(lw) & (g < lw - 1e-3))
        vox = np.array([(i + win[0].start, j + win[1].start, z) for i, j in zip(ii, jj)
                        for z in zs[(zs > g[i, j]) & (zs < lw[i, j])]])
        d, who = distances(F, vox, zs)
        for w in np.unique(who[who >= 0]):
            m = who == w
            k = np.argmin(np.where(m, d, np.inf))
            if d[k] < cmax:
                rows.append((name, 'T14 ball R0.5 at %.4g' % res, F.names[w], float(d[k]), float(F.xs[int(vox[k, 0])]),
                             float(F.ys[int(vox[k, 1])]), float(vox[k, 2])))
    return rows


def design_reliefs(M, rows, ctx):
    reliefs = []
    for r in rows:
        if r['trough']:
            continue
        rel = make_relief(M, ctx, r['pts'], round(r['roof'], 2), r['parts'], r['z'], r['d_min'])
        if rel is None:
            print('  no relief within the rules for the corner at x %.1f..%.1f y %.1f..%.1f' % (r['x'] + r['y']))
            continue
        reliefs.append(rel)
    return reliefs


def apply_cuts(M, lo, hi, reliefs, loop=None, piv=None):
    """lo, hi with the reliefs, the opening's loop and the pivot pockets cut."""
    lo, hi = lo.copy(), hi.copy()
    for rel in reliefs:
        S = relief_mask(M, rel) & (lo < rel['z1'])
        lo[S] = rel['z1']
    if loop is not None:
        H = inside(M, loop)
        lo[H], hi[H] = np.inf, -np.inf
    if piv is not None:
        lo, hi = pivot_pockets(M, lo, hi, piv)
    return lo, hi


def fine_job(args):
    """One window of the fine check: what the 1/8 in leaves, nearer a part than REPORT.
    Returns [(x, y, z, d, part)], the least distance per part, and the window's size."""
    meshes, fixed, box, zr, reliefs, loop, piv = args
    x0, x1, y0, y1 = box
    F = Fine(meshes, (x0 - FINE_PAD, x1 + FINE_PAD, y0 - FINE_PAD, y1 + FINE_PAD), fixed=fixed)
    lo, _hi = apply_cuts(F, F.lo, F.hi, reliefs, loop, piv)
    zs = np.arange(max(zr[0] - REPORT, 0.0) + FINE_DZ / 2, min(zr[1] + REPORT, Z_TOP), FINE_DZ)
    v = leftover(F, lo, [R_EIGHTH], zs)[R_EIGHTH]
    if len(v):
        X, Y = F.xs[v[:, 0].astype(int)], F.ys[v[:, 1].astype(int)]
        v = v[(X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)]
    d, who = distances(F, v, zs)
    out = [(float(F.xs[int(a)]), float(F.ys[int(b)]), float(z), float(dd), F.names[w])
           for (a, b, z), dd, w in zip(v, d, who) if w >= 0]
    return out, F.shape


def fine_check(M, meshes, reliefs, boxes, loop=None, piv=None):
    """The 1/8 in's leftover round each box (x0, x1, y0, y1, z0, z1), rastered again at FINE_RES
    from the meshes.  Returns [(x, y, z, d, part)] over all boxes."""
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(meshes, M.fixed, b[:4], b[4:], reliefs, loop, piv) for b in boxes]
    with ProcessPoolExecutor(max_workers=min(len(jobs), os.cpu_count() or 4)) as ex:
        res = list(ex.map(fine_job, jobs))
    return [p for out, _shape in res for p in out]


def relief_boxes(M, reliefs, pad=1.0):
    """A box round each relief for the fine check: its outline plus pad, over its leftover's heights."""
    out = []
    for rel in reliefs:
        S = relief_mask(M, rel)
        i, j = np.nonzero(S)
        out.append((M.xs[i.min()] - pad, M.xs[i.max()] + pad, M.ys[j.min()] - pad, M.ys[j.max()] + pad,
                    0.0, max(rel['z1'], rel['_zr'][1])))
    return out


def refine(M, ctx, reliefs, meshes, loop, piv, rounds=4):
    """Redesign each relief that leaves a fin (on the fine raster), then grow each until the fine
    check finds no 1/8 in leftover under a servo's clearance (+ FINE_MARGIN) round it.
    Returns the reliefs and the last check's points."""
    for k, rel in enumerate(reliefs):
        p1, p2 = ((rel['x'], rel['y']),) * 2 if 'r' in rel else (rel['slot']['from'], rel['slot']['to'])
        f = fin_test(meshes, rel['_pts'], rel['z1'])(np.array(p1, float), np.array(p2, float))
        if f[0] <= FEATHER:
            rel['_fin'] = f
            continue
        print('  relief %d leaves a fin %.2f long at (%.2f, %.2f, z %.2f); redesigned' % ((k, f[0]) + tuple(f[1])))
        got = make_relief(M, ctx, rel['_pts'], rel['z1'], rel['_parts'], rel['_zr'], rel['_d'], meshes)
        if got is None:
            print('    no relief within the rules; left as it was')
            rel['_fin'] = f
            continue
        reliefs[k] = got
    for it in range(rounds):
        pts = fine_check(M, meshes, reliefs, relief_boxes(M, reliefs), loop, piv)
        fixed = set(nm for nm, f in zip(M.names, M.fixed) if f)
        bad = [p for p in pts if p[4] in fixed and p[3] < C_FIXED + FINE_MARGIN]
        print('  fine check %d: %d leftover voxels at %.3f, nearest servo %.3f, %d under %.2f' % (
            it + 1, len(pts), FINE_RES, min([p[3] for p in pts if p[4] in fixed] or [np.inf]), len(bad),
            C_FIXED + FINE_MARGIN))
        if not bad:
            return reliefs, pts
        xy = np.array([(p[0], p[1]) for p in bad])
        owner = []
        for rel in reliefs:
            S = relief_mask(M, rel)
            dd = nd.distance_transform_edt(~S) * M.res
            owner.append(dd[tuple(np.array([M.ij(x, y) for x, y in xy]).T)])
        owner = np.argmin(np.array(owner), 0)
        for k in np.unique(owner):
            rel = reliefs[k]
            new = xy[owner == k]
            print('    relief %d: %d more points, from (%.2f, %.2f), nearest %.3f' % (
                k, len(new), *new[0], min(p[3] for p, o in zip(bad, owner) if o == k)))
            roof = max(float(ctx['lo'][M.ij(x, y)]) for x, y in new if np.isfinite(ctx['lo'][M.ij(x, y)]))
            got = make_relief(M, ctx, np.r_[rel['_pts'], new], max(rel['z1'], round(roof, 2)),
                              rel['_parts'], rel['_zr'], rel['_d'], meshes)
            if got is None:
                print('    relief %d: no relief within the rules covers them; left as it was' % k)
                continue
            reliefs[k] = got
    pts = fine_check(M, meshes, reliefs, relief_boxes(M, reliefs), loop, piv)
    return reliefs, pts


def relief_mask(M, rel):
    if 'r' in rel:
        return stadium(M, (rel['x'], rel['y']), (rel['x'], rel['y']), rel['r'])
    s = rel['slot']
    return stadium(M, s['from'], s['to'], s['r'])


def opening(M, edge_t=EDGE_T):
    """Offset the eye's opening outward until the wood at its edge is edge_t thick all round."""
    none = ~np.isfinite(M.lo)
    lab, _ = nd.label(none)
    H = lab == lab[M.ij(0.0, 0.0)]
    sd = (nd.distance_transform_edt(~H) - nd.distance_transform_edt(H)) * M.res
    t = M.hi - M.lo
    ang = np.floor(np.degrees(np.arctan2(M.Y, M.X))).astype(int) % 360
    prof = []
    for d in np.arange(0.0, 2.01, 0.1):
        m = (sd > d) & (sd <= d + 0.1) & np.isfinite(t)
        tb = np.full(360, np.inf)
        np.minimum.at(tb, ang[m], t[m])
        prof.append((round(d, 2), float(tb.min()), float(np.median(tb[np.isfinite(tb)])), int(np.argmin(tb))))
    for d in np.arange(0.0, 3.0, 0.05):
        Hn = sd <= d + M.res / 2
        edge = nd.binary_dilation(Hn) & ~Hn & np.isfinite(t)
        if t[edge].min() >= edge_t:
            break
    return H, sd, round(float(d), 2), Hn, prof


def loop_of(M, sd, level):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig = plt.figure()
    cs = plt.contour(M.Y, M.X, sd, levels=[level])
    segs = cs.allsegs[0]
    plt.close(fig)
    best = max(segs, key=len)[:, ::-1]                       # (x, y)
    # even spacing, at most 0.4 apart
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(best, axis=0).T))]
    n = int(np.ceil(s[-1] / 0.4))
    q = np.linspace(0, s[-1], n, endpoint=False)
    return np.round(np.c_[np.interp(q, s, best[:, 0]), np.interp(q, s, best[:, 1])], 3)


def gap_seen(M, H):
    """From the front: how much of the opening neither lid nor the eyeball covers."""
    from shell_columns import load
    _xs, _ys, _r, _F, B = load()
    C = np.zeros(M.lo.size, bool)
    for nm in ('Upper lid', 'Lower lid', 'Eyeball (glue in) :: Eye shell'):
        C[B[nm][0]] = True
    C = C.reshape(M.shape)
    R = np.hypot(M.X, M.Y)
    ang = np.floor(np.degrees(np.arctan2(M.Y, M.X))).astype(int) % 360
    redge = np.zeros(360)
    np.maximum.at(redge, ang[H], R[H])
    gap = H & ~C
    w = np.bincount(ang[gap], minlength=360) * M.res ** 2 / (np.radians(1) * redge)
    return dict(area=float(gap.sum() * M.res ** 2), band_median=float(np.median(w)), band_max=float(w.max()),
                edge_r=(float(redge.min()), float(redge.max())), hole=float(H.sum() * M.res ** 2))


def walls(M, lo, hi, rel_masks, z1s, step=0.25, reach=3.0, stop=-np.inf):
    """Thinnest wood between each relief and any air on the far side of it, at any height the
    relief spans.  Air counts as across a wall when the way round to it through air is at least
    1 mm longer than the straight line (or there is none within reach)."""
    out = []
    k = int(reach / M.res)
    st = nd.generate_binary_structure(2, 2)
    for S, z1 in zip(rel_masks, z1s):
        i, j = np.nonzero(S)
        win = (slice(max(i.min() - k, 0), i.max() + k + 1), slice(max(j.min() - k, 0), j.max() + k + 1))
        Sw = S[win]
        eu = nd.distance_transform_edt(~Sw) * M.res
        best = (np.inf, None)
        for z in np.arange(step / 2, z1, step):
            air = ~((lo[win] <= z) & (hi[win] >= z)) | Sw
            geo = np.full(Sw.shape, np.inf)
            front = Sw.copy()
            geo[front] = 0.0
            for n in range(1, k + 1):
                nxt = nd.binary_dilation(front, st) & air & ~np.isfinite(geo)
                if not nxt.any():
                    break
                geo[nxt] = n * M.res
                front = nxt
            across = air & ~Sw & (geo > eu + 1.0)
            if across.any():
                dd = float(eu[across].min())
                if dd < best[0]:
                    best = (dd, float(z))
            if best[0] < stop:
                break
        out.append(best)
    return out


def draw(M, lo_new, reliefs, rel_masks, H_old, loop, rows_before):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    depth = np.where(np.isfinite(M.lo), M.lo, np.nan)
    cmap = LinearSegmentedColormap.from_list('wood', [(0.93, 0.86, 0.74), (0.55, 0.38, 0.22)])
    P = M.parts_at(0.05, 20.0) >= 0
    fig, axs = plt.subplots(1, 2, figsize=(17, 9.5), gridspec_kw=dict(width_ratios=(1.0, 1.15)))
    for ax, (x0, x1, y0, y1) in zip(axs, ((-36, 72, -44, 44), (24, 66, -19, 30))):
        im = ax.imshow(depth, origin='lower', extent=(M.ys[0], M.ys[-1], M.xs[0], M.xs[-1]), cmap=cmap,
                       vmin=0, vmax=17, interpolation='nearest')
        ax.contour(M.Y, M.X, P.astype(float), levels=[0.5], colors='tab:blue', linewidths=0.6)
        ax.contour(M.Y, M.X, H_old.astype(float), levels=[0.5], colors='k', linewidths=0.6, linestyles='--')
        ax.plot(loop[:, 1], loop[:, 0], color='tab:green', lw=1.2)
        for rel, S in zip(reliefs, rel_masks):
            ax.contour(M.Y, M.X, S.astype(float), levels=[0.5], colors='red', linewidths=1.2)
        for r in rows_before:
            if r['trough']:
                ax.add_patch(plt.Rectangle((r['y'][0] - 0.5, r['x'][0] - 0.5), np.ptp(r['y']) + 1, np.ptp(r['x']) + 1,
                                           fill=False, color='tab:orange', lw=1.2))
        ax.set_xlim(y0, y1)                  # seen from the back: +y on the right
        ax.set_ylim(x0, x1)
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.25)
        ax.set_xlabel('native y (mm), seen from the back: +y (the wearer\'s right) to the right')
        ax.set_ylabel('native x (mm)')
    for rel in reliefs:
        cx, cy = (rel['x'], rel['y']) if 'r' in rel else np.mean([rel['slot']['from'], rel['slot']['to']], 0)
        axs[1].annotate('%.1f' % rel['z1'], (cy, cx), color='darkred', fontsize=8, ha='center', va='center',
                        xytext=(0, 14), textcoords='offset points')
    fig.colorbar(im, ax=axs, shrink=0.6, label='depth of the cavity roof from the back (mm)')
    axs[0].set_title('The back of eye_front: red reliefs, green new opening (black dashed: as drawn),\n'
                     'blue: the eye\'s parts (outline above the split face), orange: pivot troughs left to T14', fontsize=10)
    axs[1].set_title('The servo cavities; numbers: relief depth from the back (mm)', fontsize=10)
    fig.savefig(OUT_PNG, dpi=100, bbox_inches='tight')
    print('wrote', os.path.normpath(OUT_PNG))


def main():
    M = Model()
    zs = np.arange(DZ / 2, Z_TOP, DZ)
    lay = json.load(open(os.path.join(ROOT, 'crest_layout.json')))
    piv = json.load(open(os.path.join(ROOT, 'eye_pivot.json')))
    screws, clr_r, cb_r = front_screws()
    top, pockets = face_top(M, lay, screws, cb_r)
    ctx = dict(lo=M.lo, top=top, pockets=pockets, holes=screw_holes(M, screws, clr_r))
    radii = list(R_TOOLS.values())

    # B: what each cutter leaves, as drawn
    before = survey(M, M.lo, radii, zs)
    rows = {}
    for label, r in R_TOOLS.items():
        rows[r] = corner_table(M, before[r], M.lo)
        print_corners(rows[r], 'B. %s (r %.4g): leftover nearer a part than %.1f (servos) / %.1f (the rest)' % (
            label, r, C_FIXED, C_MOVING))
    drawn = drawn_clearance(M, M.lo, M.hi, zs)
    print('\nAs drawn, least distance from the wood to each part:')
    for k, v in sorted(drawn.items(), key=lambda t: t[1][0]):
        print('  %-45s %.2f at (%.2f, %.2f, %.2f)' % ((k,) + v))
    tr = trough_check(M, M.lo, zs)
    print('\nPivot troughs, least distance from what each tool leaves to each part:')
    for row in tr:
        print('  %-20s %-15s %-40s %.2f at (%.2f, %.2f, %.2f)' % row)

    # D: the opening
    H, sd, off, Hn, prof = opening(M)
    print('\nD. Wood thickness against distance from the opening\'s edge (all round):')
    print('| from the edge | thinnest | median of each degree\'s thinnest | thinnest at |')
    print('|---|---|---|---|')
    for d, tmin, tmed, a in prof:
        print('| %.1f..%.1f | %.2f | %.2f | %d deg |' % (d, d + 0.1, tmin, tmed, a))
    loop = loop_of(M, sd, off + M.res / 2)
    g0, g1 = gap_seen(M, H), gap_seen(M, Hn)
    print('offset %.2f for %.1f mm at the edge; hole %.0f -> %.0f mm2, edge r %.2f..%.2f -> %.2f..%.2f' % (
        off, EDGE_T, g0['hole'], g1['hole'], *g0['edge_r'], *g1['edge_r']))
    print('seen from the front past the lids and eyeball: %.0f -> %.0f mm2, band median %.2f -> %.2f, max %.2f -> %.2f' % (
        g0['area'], g1['area'], g0['band_median'], g1['band_median'], g0['band_max'], g1['band_max']))

    # C: reliefs for the 1/8 in cutter, then grown until the fine check round each is clean
    reliefs = design_reliefs(M, corner_table(M, before[R_EIGHTH], M.lo, 'near'), ctx)
    print('\nC. Fine check at %.3f, %.3f slices, with the opening and the pivot pockets cut:' % (FINE_RES, FINE_DZ))
    meshes = Meshes(M.names)
    reliefs, fine_pts = refine(M, ctx, reliefs, meshes, loop, piv)
    masks = [relief_mask(M, rel) for rel in reliefs]
    lo_new = M.lo.copy()
    for rel, S in zip(reliefs, masks):
        cut = S & (lo_new < rel['z1'])
        lo_new[cut] = rel['z1']

    open_cut = Hn & np.isfinite(lo_new)
    vol_open = float(np.nansum((M.hi - M.lo)[open_cut]) * M.res ** 2)
    lo_new[Hn] = np.inf
    hi_new = np.where(Hn, -np.inf, top)
    lo_rel = lo_new.copy()
    lo_new, hi_new = pivot_pockets(M, lo_new, hi_new, piv)

    # E: check the result
    after = survey(M, lo_new, [R_EIGHTH], zs)[R_EIGHTH]
    rows_after = corner_table(M, after, lo_new)
    print_corners(rows_after, 'E. After the reliefs, the opening and the pivot pockets, 1/8 in cutter alone')
    fine_near = {}
    for x, y, z, d, nm in fine_pts:
        if d < fine_near.get(nm, (np.inf,))[0]:
            fine_near[nm] = (d, x, y, z)
    print('least distance from 1/8 in leftover to each part round the reliefs, at %.3f:' % FINE_RES)
    for k, v in sorted(fine_near.items(), key=lambda t: t[1][0]):
        print('  %-45s %.3f at (%.2f, %.2f, %.2f)' % ((k,) + v))
    tr_after = trough_check(M, lo_new, zs)
    print('\nPivot troughs with the pivot pockets cut, least distance from what each tool leaves to each part:')
    for row in tr_after:
        print('  %-20s %-15s %-40s %.2f at (%.2f, %.2f, %.2f)' % row)
    tr_fine = {'as drawn': trough_fine(M, meshes), 'pivot pockets': trough_fine(M, meshes, piv)}
    print('\nPivot troughs on finer rasters, T14, parts nearer than 1.0:')
    for k, v in tr_fine.items():
        for row in v:
            print('  %-13s %-20s %-22s %-40s %.3f at (%.2f, %.2f, %.2f)' % ((k,) + row))
    near = {}
    ok = after['who'] >= 0
    for w in np.unique(after['who'][ok]):
        m = ok & (after['who'] == w)
        near[M.names[w]] = float(after['d'][m].min())
    print('least distance from 1/8 in leftover to each part, after (before):')
    near_before = {}
    s0 = before[R_EIGHTH]
    for w in np.unique(s0['who'][s0['who'] >= 0]):
        near_before[M.names[w]] = float(s0['d'][s0['who'] == w].min())
    for k in sorted(near, key=near.get):
        print('  %-45s %.2f (%.2f)' % (k, near[k], near_before.get(k, np.nan)))
    th = walls(M, lo_rel, hi_new, masks, [r['z1'] for r in reliefs])
    for rel, (w, z), S in zip(reliefs, th, masks):
        rel['thinnest_wall'] = round(w, 2)
        rel['longest_fin'] = round(rel['_fin'][0], 2)
    single = bool(((lo_new <= hi_new) | ~np.isfinite(lo_new)).all())
    emptied = int((np.isfinite(M.lo) & ~np.isfinite(lo_rel) & ~Hn).sum())
    vol_rel = float(sum(rel['removes_mm3'] for rel in reliefs))
    both = np.isfinite(lo_rel) & np.isfinite(M.lo)
    vol_rel_true = float((lo_rel[both] - M.lo[both]).sum() * M.res ** 2)
    to_screw = []
    for (sx, sy), _l, floor in screws:
        dd = np.hypot(M.X[Hn] - sx, M.Y[Hn] - sy).min()
        to_screw.append(((sx, sy), round(float(dd - cb_r), 2), round(float(dd - clr_r), 2)))
    t = M.hi - M.lo
    edge_new = nd.binary_dilation(Hn) & ~Hn & np.isfinite(t)
    checks = dict(
        cutter='1/8 in flat from the back, %.2f mm slices, %.2f mm grid' % (DZ, M.res),
        clearance={'servos': C_FIXED, 'moving parts, in the one pose in the mesh': C_MOVING},
        conflicts_left=[dict(x=r['x'], y=r['y'], z=r['z'], parts=r['parts'], nearest=round(r['d_min'], 2))
                        for r in rows_after],
        nearest_after=dict((k, round(v, 2)) for k, v in near.items()),
        nearest_before=dict((k, round(v, 2)) for k, v in near_before.items()),
        nearest_after_fine={'grid': FINE_RES, 'slices': FINE_DZ, 'round': 'each relief, 1 mm past it',
                            'parts': dict((k, [round(v[0], 3)] + [round(c, 2) for c in v[1:]])
                                          for k, v in fine_near.items())},
        drawn_clearance=dict((k, round(v[0], 2)) for k, v in drawn.items()),
        troughs=[dict(where=a, tool=b, part=c, nearest=round(d, 2), at=[round(x, 2), round(y, 2), round(z, 2)])
                 for a, b, c, d, x, y, z in tr],
        troughs_with_pivot_pockets=[dict(where=a, tool=b, part=c, nearest=round(d, 2),
                                         at=[round(x, 2), round(y, 2), round(z, 2)]) for a, b, c, d, x, y, z in tr_after],
        troughs_fine=dict((k, [dict(where=a, tool=b, part=c, nearest=round(d, 3), at=[round(x, 2), round(y, 2), round(z, 2)])
                               for a, b, c, d, x, y, z in v]) for k, v in tr_fine.items()),
        one_run_per_column=single, columns_emptied_by_reliefs=emptied,
        removed_mm3={'reliefs': round(vol_rel_true, 1), 'opening': round(vol_open, 1)},
        opening_edge_thinnest=round(float(t[edge_new].min()), 2),
        opening_to_counterbore_and_hole=[dict(at=a, counterbore=b, hole=c) for a, b, c in to_screw],
        seen_from_front={'as drawn': g0, 'new': g1},
    )
    print('one run per column: %s, columns emptied by a relief: %d' % (single, emptied))
    print('removed: reliefs %.1f mm3 (sum of the searches %.1f), opening %.1f mm3' % (vol_rel_true, vol_rel, vol_open))
    print('opening: thinnest edge %.2f; to each screw (counterbore, hole): %s' % (checks['opening_edge_thinnest'], to_screw))
    print('\nC. Reliefs')
    print('| at | shape | z0..z1 | for | removes | thinnest wall | longest fin (%.2f grid) | tool |' % FINE_RES)
    print('|---|---|---|---|---|---|---|---|')
    for rel in reliefs:
        if 'r' in rel:
            at, shape = '(%.2f, %.2f)' % (rel['x'], rel['y']), 'circle r %.1f' % rel['r']
        else:
            s = rel['slot']
            at = '(%.2f, %.2f)-(%.2f, %.2f)' % (s['from'][0], s['from'][1], s['to'][0], s['to'][1])
            shape = 'slot r %.1f' % s['r']
        print('| %s | %s | %.2f..%.2f | %s | %.1f mm3 | %.2f | %.2f | %s |' % (
            at, shape, rel['z0'], rel['z1'], rel['why'].split(',')[0], rel['removes_mm3'], rel['thinnest_wall'],
            rel['longest_fin'], rel['tool']))
    out = dict(frame='eye native: x up the module, y across (+y the wearer\'s right), z out of the face; '
                     'mm; the split face is z = 0. Each relief is a vertical cylinder (or a slot, given as '
                     'loop and as slot) removed from z0 to z1. software/utilities/front_relief.py; docs/front-relief.md.',
               reliefs=[{k: v for k, v in rel.items() if not k.startswith('_')} for rel in reliefs],
               opening=dict(offset=off, loop=loop.tolist(), z0=0.0, z1=19.5,
                            why='the opening as drawn, offset outward by %.2f through the full thickness, so the '
                                'wood at its edge is at least %.1f thick' % (off, EDGE_T)),
               checks=checks)
    json.dump(out, open(OUT_JSON, 'w'), indent=1, default=float)
    print('wrote', os.path.normpath(OUT_JSON))
    draw(M, lo_new, reliefs, masks, H, loop, rows[R_EIGHTH])


if __name__ == '__main__':
    main()
