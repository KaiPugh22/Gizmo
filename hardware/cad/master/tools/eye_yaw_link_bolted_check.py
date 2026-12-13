"""Kinematics and clearance of the bolted yaw link (eye_yaw_link_bolted.py) against the eye, with the present rod as a
baseline. Usage:
    ~/.local/share/crown-cad/bin/python -I eye_yaw_link_bolted_check.py [--quick] [--keep-present]
(--keep-present reuses the present rod's results already in the json; it takes most of the time and never changes)
adds 'check' to ../eye_links/yaw_link_bolted.json and prints the nearest approaches. Method and results:
../docs/eye-yaw-link-bolted.md.

Model. The yaw member turns the lever's joint centre B = Rx(pitch) Ry(yaw) (0, 0, -9.2); the crank turns A = C + 9.2
(cos, sin)(psi + a) at the crank's mid-plane; a closes |A - B| = L. The link's two screw axes are fixed in it; the
rod direction is A - B and the free roll about it is limited by how far each joint may tilt (the angle between the
screw axis and its hole's axis). Every pose is checked at both ends and the middle of the roll the two tilt limits
allow. Obstacles are triangle meshes sampled every SP mm and posed; the link is sampled every 0.05 with normals, and
a negative distance (overlap) is confirmed by a ray-parity test.
"""
import json
import math
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.normpath(os.path.join(HERE, '..'))
OUT = os.path.join(MASTER, 'eye_links')
sys.path.insert(0, HERE)
import eye_yaw_link_bolted as Y                                    # noqa: E402

V66 = '/private/tmp/claude-501/s/983004606397/scratchpad/lidcheck/eye_small_latest.step'   # Fusion v66, 35 solids
QUICK = '--quick' in sys.argv
SP = 0.12                                                         # obstacle sampling
YAWS = np.linspace(-30, 30, 5 if QUICK else 9)                   # YAW_RANGE 30
PITCHES = np.linspace(-25, 25, 5 if QUICK else 7)                # PITCH_RANGE 25 (compact_yawlink.py)
LIDS = {'upper': (-5.0, 22.5, 50.0), 'lower': (-50.0, -22.5, 5.0)}   # as eye_links_check.py
BOX = ((-15.0, -16.0, -18.0), (47.0, 12.0, -1.0))

PL = np.array(Y.LEVER_C)
C = np.array(Y.YAW_C)
PSI, R_CR, ZC = Y.YAW_PSI, Y.YAW_CRANK_R, Y.CRANK_MID


def Rx(d):
    a = math.radians(d); c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def Ry(d):
    a = math.radians(d); c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def Rz(d):
    a = math.radians(d); c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def axrot(k, a):
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def rotfrom(u0, u):
    v = np.cross(u0, u); s = np.linalg.norm(v)
    if s < 1e-12:
        return np.eye(3)
    return axrot(v / s, math.atan2(s, float(u0 @ u)))


def A_of(a):
    t = math.radians(PSI + a)
    return np.array([C[0] + R_CR * math.cos(t), C[1] + R_CR * math.sin(t), ZC])


def B_of(yaw, pitch):
    return Rx(pitch) @ Ry(yaw) @ PL


L = float(np.linalg.norm(A_of(0) - B_of(0, 0)))
U0 = (A_of(0) - B_of(0, 0)) / L


def crank_angle(yaw, pitch, near=0.0):
    f = lambda a: np.linalg.norm(A_of(a) - B_of(yaw, pitch)) - L
    aa = np.linspace(near - 70, near + 70, 1401)
    fv = np.array([f(a) for a in aa])
    best = None
    for i in np.where(np.sign(fv[:-1]) != np.sign(fv[1:]))[0]:
        lo, hi = aa[i], aa[i + 1]
        for _ in range(60):
            m = (lo + hi) / 2
            lo, hi = (lo, m) if f(lo) * f(m) <= 0 else (m, hi)
        a = (lo + hi) / 2
        if best is None or abs(a - near) < abs(best - near):
            best = a
    return best


def ang(a, b):
    return math.degrees(math.acos(min(1.0, abs(float(a @ b)))))


def roll_family(yaw, pitch):
    """crank angle, base rotation, and the tilts (crank, lever) over roll phi in degrees."""
    a = crank_angle(yaw, pitch)
    u = A_of(a) - B_of(yaw, pitch); u /= np.linalg.norm(u)
    R0 = rotfrom(U0, u)
    lev = Rx(pitch) @ Ry(yaw) @ np.array([0, 1.0, 0])
    ph = np.linspace(-45, 45, 1801)
    tc = np.empty(len(ph)); tl = np.empty(len(ph))
    for i, p in enumerate(ph):
        R = axrot(u, math.radians(p)) @ R0
        tc[i] = ang(R @ np.array([0, 0, 1.0]), np.array([0, 0, 1.0]))
        tl[i] = ang(R @ np.array([0, 1.0, 0]), lev)
    return a, u, R0, ph, tc, tl


def kinematics():
    rows = []
    for yw in YAWS:
        for pt in PITCHES:
            a, u, R0, ph, tc, tl = roll_family(yw, pt)
            ok = (tc <= Y.TILT_C) & (tl <= Y.TILT_L)
            j = int(np.argmin(np.maximum(tc / Y.TILT_C, tl / Y.TILT_L)))
            rows.append(dict(yaw=float(yw), pitch=float(pt), crank=float(a), u=u, R0=R0,
                             phi=[float(ph[ok].min()), float(ph[j]), float(ph[ok].max())] if ok.any() else None,
                             tc_min=float(tc.min()), tl_at_tc_min=float(tl[np.argmin(tc)]),
                             tl_min=float(tl.min()), tc_at_tl_min=float(tc[np.argmin(tl)]),
                             use=float(np.maximum(tc / Y.TILT_C, tl / Y.TILT_L)[j]), tc_mid=float(tc[j]),
                             tl_mid=float(tl[j])))
    return rows


def trade_off():
    """the lever tilt the loop needs if the crank joint may tilt only t (over the whole yaw x pitch grid)."""
    fam = [roll_family(yw, pt) for yw in YAWS for pt in PITCHES]
    out = {}
    for t in (3, 5, 8, 10, 13, 16, 20):
        need = 0.0
        for a, u, R0, ph, tc, tl in fam:
            m = tc <= t
            need = max(need, float(tl[m].min()) if m.any() else 99.0)
        out[str(t)] = round(need, 2)
    return out


# ---------------- geometry ---------------------------------------------------------------------------------------
def tess(shape, tol=0.01):
    vs, ts = shape.tessellate(tol, 0.2)
    P = np.array([(v.X, v.Y, v.Z) for v in vs], float)
    I = np.array(ts, int).reshape(-1, 3)
    vol = np.einsum('ij,ij->i', P[I[:, 0]], np.cross(P[I[:, 1]], P[I[:, 2]])).sum() / 6
    if vol < 0:
        I = I[:, ::-1]
    return P, I


def sample(P, I, sp, box=None, normals=False):
    """about one point per sp x sp of surface, plus every vertex and points every sp along every edge, each with its
    triangle's unit normal. Seeded, so a run repeats."""
    T = P[I]
    if box is not None:
        lo, hi = np.array(box[0]), np.array(box[1])
        T = T[np.all(T.max(1) > lo, 1) & np.all(T.min(1) < hi, 1)]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(n, axis=1)
    T, n, ar = T[ar > 1e-12], n[ar > 1e-12], ar[ar > 1e-12]
    n = n / ar[:, None]
    rng = np.random.default_rng(1)
    cnt = np.ceil(0.5 * ar / sp ** 2 * 1.5).astype(int)
    ti = np.repeat(np.arange(len(T)), cnt)
    r1, r2 = np.sqrt(rng.random(len(ti))), rng.random(len(ti))
    q = [(1 - r1)[:, None] * T[ti, 0] + (r1 * (1 - r2))[:, None] * T[ti, 1] + (r1 * r2)[:, None] * T[ti, 2]]
    nn = [n[ti]]
    for e0, e1 in ((0, 1), (1, 2), (2, 0)):
        ln = np.linalg.norm(T[:, e1] - T[:, e0], axis=1)
        ce = np.ceil(ln / sp).astype(int) + 1
        te = np.repeat(np.arange(len(T)), ce)
        w = np.concatenate([np.arange(c) / max(c - 1, 1) for c in ce]) if len(ce) else np.zeros(0)
        q.append(T[te, e0] + w[:, None] * (T[te, e1] - T[te, e0])); nn.append(n[te])
    Q, N = np.vstack(q), np.vstack(nn)
    if box is not None:
        k = np.all((Q > lo) & (Q < hi), 1); Q, N = Q[k], N[k]
    return (Q, N) if normals else Q


def inside(P, I, q):
    """ray parity along +x for points q against a closed mesh (each point nudged off edges by a few nm)."""
    T = P[I]
    tmin, tmax = T.min(1), T.max(1)
    res = np.zeros(len(q), bool)
    for n_, p in enumerate(q):
        py, pz = p[1] + 1.234e-6, p[2] + 2.718e-6
        k = (tmin[:, 1] <= py) & (tmax[:, 1] >= py) & (tmin[:, 2] <= pz) & (tmax[:, 2] >= pz) & (tmax[:, 0] >= p[0])
        a, b, c = T[k, 0], T[k, 1], T[k, 2]
        # 2-D point-in-triangle in (y, z), then the crossing's x
        d = (b[:, 1] - a[:, 1]) * (c[:, 2] - a[:, 2]) - (c[:, 1] - a[:, 1]) * (b[:, 2] - a[:, 2])
        ok = np.abs(d) > 1e-18
        d = np.where(ok, d, 1.0)
        w1 = ((b[:, 1] - py) * (c[:, 2] - pz) - (c[:, 1] - py) * (b[:, 2] - pz)) / d
        w2 = ((c[:, 1] - py) * (a[:, 2] - pz) - (a[:, 1] - py) * (c[:, 2] - pz)) / d
        w3 = 1 - w1 - w2
        hit = ok & (w1 >= 0) & (w2 >= 0) & (w3 >= 0)
        xs = w1 * a[:, 0] + w2 * b[:, 0] + w3 * c[:, 0]
        res[n_] = int((hit & (xs > p[0])).sum()) % 2 == 1
    return res


class Body:
    """a rigid part sampled with outward normals; signed distance to points in its own rest frame."""
    def __init__(self, name, shape, regions):
        self.name = name
        self.P, self.I = tess(shape)
        self.S, self.N = sample(self.P, self.I, 0.05, normals=True)
        self.tree = cKDTree(self.S)
        self.lo, self.hi = self.S.min(0) - 2.0, self.S.max(0) + 2.0
        self.reg = regions(self.S)                      # region label per sample

    def sdist(self, q):
        k = np.all((q > self.lo) & (q < self.hi), 1)
        if not k.any():
            return None
        q = q[k]
        if not hasattr(self, 'coarse'):
            _, first = np.unique(np.round(self.S / 0.4).astype(int), axis=0, return_index=True)
            self.coarse = cKDTree(self.S[first])
        dc, _ = self.coarse.query(q, distance_upper_bound=3.0)
        q = q[np.isfinite(dc)]
        if not len(q):
            return None
        d, i = self.tree.query(q, distance_upper_bound=2.5)
        k = np.isfinite(d)
        if not k.any():
            return None
        q, d, i = q[k], d[k], i[k]
        sg = np.einsum('ij,ij->i', q - self.S[i], self.N[i])
        neg = sg < 0
        if neg.any():                                    # confirm overlaps by parity (sign by nearest normal can lie)
            idx = np.where(neg)[0]
            if len(idx) > 60:
                idx = idx[np.argsort(d[idx])[-60:]]
            ins = inside(self.P, self.I, q[idx])
            neg[:] = False; neg[idx[ins]] = True
        return np.where(neg, -d, d), self.reg[i], q


def link_regions(S):
    r = np.full(len(S), 'link body', dtype=object)
    r[np.linalg.norm(S - PL, axis=1) < Y.BALL_R + 0.02] = 'lever ball'
    return r


def button_regions(S):
    cx, cy = Y.CRANK_XY
    r = np.full(len(S), 'button flange', dtype=object)
    rr = np.hypot(S[:, 0] - cx, S[:, 1] - cy)
    r[(S[:, 2] > Y.CRANK_Z[0] - 0.1) & (S[:, 2] < Y.CRANK_Z[1] + 0.1) & (rr > 1.3)] = 'button band'
    r[S[:, 2] > Y.CRANK_Z[1] + 0.1] = 'button neck'
    return r


def one(name):
    return lambda S: np.full(len(S), name, dtype=object)


def obstacles():
    """name -> (points, motion) with motion in {'fixed', 'yaw', 'pitch', 'crank', 'lid_upper', 'lid_lower'}"""
    from build123d import import_step
    obs = {}
    sol = import_step(V66).solids()
    v66 = {0: ('eyeball', 'yaw'), 3: ('eyeball glue pin', 'yaw'), 4: ('eyeball glue pin', 'yaw'),
           5: ('eyeball glue pin', 'yaw'), 6: ('eyeball glue pin', 'yaw'), 7: ('yaw member (lever)', 'yaw'),
           8: ('gimbal ring', 'pitch'), 11: ('upper lid', 'lid_upper'), 12: ('lower lid', 'lid_lower'),
           13: ('pitch servo', 'fixed'), 14: ('upper lid servo', 'fixed'), 15: ('lower lid servo', 'fixed'),
           16: ('yaw servo', 'fixed'), 17: ('upper lid horn', 'fixed'), 18: ('upper horn socket (v66)', 'fixed'),
           19: ('lower lid horn', 'fixed'), 20: ('lower horn socket (v66)', 'fixed'), 21: ('yaw horn', 'crank'),
           23: ('pitch horn', 'pitch'), 24: ('upper lid link', 'fixed'), 25: ('upper link M2', 'fixed'),
           26: ('lower lid link', 'fixed'), 27: ('lower link M2', 'fixed'), 29: ('v66 front frame', 'fixed'),
           30: ('v66 back cover', 'fixed'), 31: ('v66 board hatch', 'fixed'), 32: ('v66 PCB', 'fixed'),
           33: ('v66 board envelope', 'fixed')}
    for i, (nm, mo) in v66.items():
        P, I = tess(sol[i], 0.02)
        q = sample(P, I, SP, BOX)
        if nm == 'yaw horn':                              # its back stub filed flush with the hub (eye-links-alu.md)
            arm = np.array([math.cos(math.radians(PSI)), math.sin(math.radians(PSI))])
            rr = np.hypot(q[:, 0] - C[0], q[:, 1] - C[1])
            q = q[~((((q[:, :2] - C) @ arm) > 0) & (rr > 2.45))]
        if len(q):
            key = nm if nm not in obs else '%s %d' % (nm, i)
            obs[key] = (q, mo, 'v66')
    old = tess(sol[28], 0.005)
    # the master as built
    sys.path.insert(0, HERE)
    import eye_links_check as E
    fr = json.load(open(os.path.join(MASTER, 'ref', 'eye_front_built.mesh.json')))['front (proposal, wood)']
    meshes = {'oak front': (np.array(fr['xyz'], float).reshape(-1, 3), np.array(fr['idx'], int).reshape(-1, 3))}
    for n in ('eye_back_wood', 'eye_back_cup', 'eye_pitch_seat', 'eye_backplate_alu', 'eye_board_ref'):
        meshes['master ' + n[4:]] = E.read_stl(os.path.join(MASTER, 'eye_back_split', n + '.stl'))
    for n, (P, I) in meshes.items():
        q = sample(P, I, SP, BOX)
        if len(q):
            obs[n] = (q, 'fixed', 'master')
    ck = import_step(os.path.join(OUT, 'yaw_crank_flat.step')).solids()[0]
    P, I = tess(ck, 0.005)
    q = sample(P, I, SP / 2)
    a = math.radians(PSI); c, s = math.cos(a), math.sin(a)       # crank_local inverse (eye_links_check.py)
    q = np.c_[C[0] + c * q[:, 0] - s * q[:, 1], C[1] + s * q[:, 0] + c * q[:, 1], q[:, 2] + Y.CRANK_Z[0]]
    obs['aluminium yaw crank'] = (q, 'crank', 'master')
    return obs, old


def pose_obstacle(q, mo, yaw, pitch, crank, lid):
    if mo == 'yaw':
        return q @ (Rx(pitch) @ Ry(yaw)).T
    if mo == 'pitch':
        return q @ Rx(pitch).T
    if mo == 'crank':
        return (q - [C[0], C[1], 0]) @ Rz(crank).T + [C[0], C[1], 0]
    if mo.startswith('lid'):
        return q @ Rx(lid[mo[4:]]).T
    return q


def sweep(bodies, rows, obs, floats=(None,), phis=(0, 1, 2), lid_sets=None, skip=()):
    """floats: None, or (joint, s): the link slid s mm along that joint's axis, pivoting about the other joint."""
    worst = {}
    lid_sets = lid_sets or [dict(upper=u, lower=l) for u, l in zip(LIDS['upper'], LIDS['lower'])]
    for n_, r in enumerate(rows):
        if r['phi'] is None:
            continue
        print('  pose %d/%d' % (n_ + 1, len(rows)), flush=True)
        B = B_of(r['yaw'], r['pitch'])
        A = A_of(r['crank'])
        lev = Rx(r['pitch']) @ Ry(r['yaw']) @ np.array([0, 1.0, 0])
        for k in phis:
            R = axrot(r['u'], math.radians(r['phi'][k])) @ r['R0']
            for fl in floats:
                M, c0 = np.eye(3), np.zeros(3)                   # extra rigid turn p -> M (p - c0) + c0
                if fl is not None:
                    j, sft = fl
                    if j == 'lever':                             # lever end slides along the lever pin, about A
                        ax = np.cross(B - A, lev); c0 = A
                    else:                                        # crank end slides along z, about B
                        ax = np.cross(A - B, np.array([0, 0, 1.0])); c0 = B
                    ax /= np.linalg.norm(ax)
                    M = axrot(ax, sft / L)
                for lid in lid_sets:
                    for on, (q, mo, src) in obs.items():
                        if mo not in ('lid_upper', 'lid_lower') and lid is not lid_sets[0]:
                            continue
                        p = pose_obstacle(q, mo, r['yaw'], r['pitch'], r['crank'], lid)
                        p = (p - c0) @ M + c0                       # undo the float turn (M orthonormal)
                        loc = (p - B) @ R + PL                      # into the link's rest frame
                        for b in bodies:
                            if (b.name, on) in skip:
                                continue
                            res = b.sdist(loc)
                            if res is None:
                                continue
                            d, reg, qq = res
                            for rg in np.unique(reg):
                                m = reg == rg
                                jx = int(np.argmin(d[m]))
                                key = (b.name, rg, on)
                                if key not in worst or d[m][jx] < worst[key]['d']:
                                    worst[key] = dict(d=round(float(d[m][jx]), 3), yaw=r['yaw'], pitch=r['pitch'],
                                                      crank=round(r['crank'], 1), roll=round(r['phi'][k], 1),
                                                      float=None if fl is None else [fl[0], round(fl[1], 3)],
                                                      src=src, lids=[lid['upper'], lid['lower']],
                                                      where=[round(v, 2) for v in qq[m][jx]])
    return worst


def sections(shape, xs):
    from build123d import Plane, section
    out = []
    for x in xs:
        try:
            f = section(shape, Plane.YZ.offset(x)).faces()
            out.append(round(sum(q.area for q in f), 3))
        except Exception:
            out.append(None)
    return out


def main():
    rec = json.load(open(os.path.join(OUT, 'yaw_link_bolted.json')))
    print('L %.4f' % L, flush=True)
    rows = kinematics()
    feas = [r for r in rows if r['phi']]
    kin = dict(link_length=round(L, 4), yaw_range=[float(YAWS[0]), float(YAWS[-1])],
               pitch_range=[float(PITCHES[0]), float(PITCHES[-1])],
               crank_range=[round(min(r['crank'] for r in rows), 2), round(max(r['crank'] for r in rows), 2)],
               poses=len(rows), poses_within_tilt_limits=len(feas),
               worst_use_of_tilt_limits=round(max(r['use'] for r in rows), 3),
               crank_tilt_if_lever_free_max=round(max(r['tc_min'] for r in rows), 2),
               lever_tilt_then_max=round(max(r['tl_at_tc_min'] for r in rows), 2),
               lever_tilt_least_possible_max=round(max(r['tl_min'] for r in rows), 2),
               at_balanced_roll_max=dict(crank=round(max(r['tc_mid'] for r in rows), 2),
                                         lever=round(max(r['tl_mid'] for r in rows), 2)),
               lever_tilt_needed_if_crank_limited_to=trade_off())
    # servo-safe range (eye HANDOFF.md section 8): pitch +-22, yaw +-28
    sub = [r for r in rows if abs(r['pitch']) <= 22.0 + 1e-9 and abs(r['yaw']) <= 28.0 + 1e-9]
    kin['servo_safe_grid_worst_use'] = round(max(r['use'] for r in sub), 3) if sub else None
    print(json.dumps(kin, indent=1), flush=True)

    body, button, s_lever, s_crank, *_ = Y.build()
    obs, old = obstacles()
    print('obstacles', {k: len(v[0]) for k, v in obs.items()}, flush=True)
    new_bodies = [Body('link', body, link_regions), Body('button', button, button_regions),
                  Body('M2 lever screw', s_lever, one('screw')), Body('M2 crank screw', s_crank, one('screw'))]
    oldb = Body.__new__(Body)
    oldb.name = 'present rod (v66)'; oldb.P, oldb.I = old
    oldb.S, oldb.N = sample(oldb.P, oldb.I, 0.05, normals=True)
    oldb.tree = cKDTree(oldb.S); oldb.lo, oldb.hi = oldb.S.min(0) - 2, oldb.S.max(0) + 2
    rg = np.full(len(oldb.S), 'rod body', dtype=object)
    rg[np.linalg.norm(oldb.S - PL, axis=1) < 3.0] = 'lever end (ball pin)'
    cx, cy = Y.CRANK_XY
    rg[(np.hypot(oldb.S[:, 0] - cx, oldb.S[:, 1] - cy) < 1.8) & (oldb.S[:, 2] < -9.41)] = 'crank pin'
    oldb.reg = rg
    w_new = sweep(new_bodies, rows, obs)
    prev = rec.get('check', {})
    if '--keep-present' in sys.argv and prev.get('nearest_present_rod'):   # the present rod doesn't change
        w_old = {(t['part'], t['region'], t['against']): {k: v for k, v in t.items()
                                                          if k not in ('part', 'region', 'against')}
                 for t in prev['nearest_present_rod']}
    else:
        w_old = sweep([oldb], rows, obs, phis=(0, 1, 2))
    # axial float in each joint, both ways; each joint's own partner is left out (that contact is its axial stop)
    fl_l = (-(Y.LEVER_HEAD_Y - Y.LEVER_T / 2), abs(Y.lever_face(1.6)) - Y.LEVER_T / 2)   # (-y to the head, +y to the face)
    cf = Y.crank_gap(Y.CRANK_HOLE_D / 2) - (Y.CRANK_Z[1] - Y.CRANK_Z[0]) / 2
    floats = [('lever', fl_l[0]), ('lever', fl_l[1]), ('crank', -cf), ('crank', cf)]
    skip = {(b, o) for b in ('link', 'M2 lever screw') for o in ('yaw member (lever)',)} | \
           {(b, o) for b in ('link', 'button', 'M2 crank screw') for o in ('aluminium yaw crank',)}
    sub = [r for r in rows if r['yaw'] in (YAWS[0], 0.0, YAWS[-1]) and r['pitch'] in (PITCHES[0], 0.0, PITCHES[-1])]
    w_float = sweep(new_bodies, sub, obs, floats=floats, phis=(0, 2), skip=skip)
    fl = fl_l

    def table(w, n=40):
        items = sorted(w.items(), key=lambda t: t[1]['d'])
        return [dict(part=k[0], region=k[1], against=k[2], **v) for k, v in items[:n]]
    joint = {('link', 'lever ball', 'yaw member (lever)'), ('button', 'button band', 'aluminium yaw crank')}
    t_new = table(w_new, 200)
    others = [t for t in t_new if (t['part'], t['region'], t['against']) not in joint]
    print('\nNEW link, nearest (designed joint pairs included):')
    for t in t_new[:30]:
        print('  %-16s %-14s %-26s %7.3f  yaw %5.1f pitch %5.1f roll %5.1f  at %s' % (
            t['part'], t['region'], t['against'], t['d'], t['yaw'], t['pitch'], t['roll'], t['where']))
    t_old = table(w_old, 60)
    print('\nPRESENT rod, nearest:')
    for t in t_old[:20]:
        print('  %-22s %-26s %7.3f  yaw %5.1f pitch %5.1f at %s' % (t['region'], t['against'], t['d'], t['yaw'],
                                                                     t['pitch'], t['where']))
    t_fl = table(w_float, 60)
    print('\nNEW link with each joint floated to its stops:')
    for t in t_fl[:15]:
        print('  %-16s %-14s %-26s %7.3f  float %s yaw %5.1f pitch %5.1f' % (
            t['part'], t['region'], t['against'], t['d'], t['float'], t['yaw'], t['pitch']))
    xs = list(np.arange(4.0, 33.6, 0.5))
    sec_new = sections(body, xs)
    old_shape = [s for s in __import__('build123d').import_step(V66).solids()][28]
    sec_old = sections(old_shape, xs)
    rec['check'] = dict(
        method='kinematics: point-on-axis joints at (0,0,-9.2) and the crank hole at z %.1f; every pose at the two '
               'ends and the middle of the roll allowed by the tilt limits; obstacles sampled every %.2f mm '
               '(so a reported distance can be up to about %.2f high), the link every 0.05' % (ZC, SP, SP / 2),
        quick=QUICK, kinematics=kin,
        nearest_new=t_new[:40], nearest_new_excluding_joint_pairs=others[:25], nearest_present_rod=t_old[:25],
        nearest_new_joints_floated=t_fl[:20], float_mm=dict(lever_along_y=[round(v, 3) for v in fl], crank_along_z=[round(-cf, 3), round(cf, 3)],
                      note='float runs leave out each joint\'s own partner: touching it is the axial stop'),
        bar_section_mm2=dict(x=xs, new=sec_new, present=sec_old,
                             new_min=min(v for v in sec_new if v), present_min=min(v for v in sec_old if v)))
    json.dump(rec, open(os.path.join(OUT, 'yaw_link_bolted.json'), 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
