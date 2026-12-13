"""The bolted yaw rod (yaw_rod_bolted.py) swept through yaw and pitch against everything near it. Usage:
    ~/.local/share/crown-cad/bin/python -I yaw_rod_bolted_check.py      (after yaw_rod_bolted.py)
writes ../eye_links/yaw_rod_bolted_check.json and prints the nearest approaches.

Pose: the yaw servo at s (the crank turns s - 90 about its shaft), the gimbal at pitch p. The yaw that follows is solved
so the rod's two joint centres (the crank ball, at the crank's mid-plane, and the lever ball) stay 'Lr' apart. The
rod's roll about its own length is free; it is set where the two pins' tilts in their holes are equal.
Distances are surface to surface between point samples (rod 0.05 mm, the rest 0.08); below 0.1 means touching. The two holes the pins
run in are checked separately, as tilt against what each pin allows (docs/yaw-rod-bolted.md, "Checks").
The original printed rod (~/Downloads/ThirdEye_v6_STL/c2/v2/world/yaw_rod.stl) runs through the same poses as a
baseline. Its pins are left out against the crank and the lever.
"""
import json
import math
import os
import sys

import numpy as np
from scipy.optimize import brentq, minimize_scalar
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
from eye_links_check import read_stl, sample as _sample_fine    # noqa: E402
import eye_links_check                                           # noqa: E402

OUT = os.path.join(MASTER, 'eye_links')
REC = json.load(open(os.path.join(OUT, 'yaw_rod_bolted.json')))
OLD_ROD = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/c2/v2/world/yaw_rod.stl')
SERVO = list(range(62, 119, 4)) + [118]
EXTRA = [54, 126]                    # the range v63's cover was cut for, reported apart
PITCH = list(range(-25, 26, 5))
LIDS = {'Upper lid': (-5.0, 50.0), 'Lower lid': (-50.0, 5.0)}
SP = 0.08                            # obstacle sampling, then thinned to one point per 0.08 voxel
NEAR = 1.0


def sample(P, I, box, sp=None):
    """eye_links_check.sample also keeps every vertex of P in the box, so give it only this part's vertices."""
    eye_links_check.SP = sp or SP
    u, inv = np.unique(I.reshape(-1), return_inverse=True)
    q = _sample_fine(P[u], inv.reshape(-1, 3), box)
    k = np.unique(np.floor(q / (sp or SP)).astype(np.int64), axis=0, return_index=True)[1]
    return q[k]


def Rx(a):
    a = math.radians(a); c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def Ry(a):
    a = math.radians(a); c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def Rz(a):
    a = math.radians(a); c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def rodrig(k, ang):
    k = k / np.linalg.norm(k)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


def align(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
    v = np.cross(a, b); s = np.linalg.norm(v)
    return np.eye(3) if s < 1e-12 else rodrig(v, math.atan2(s, a @ b))


YC = np.array(REC['YAW_C'] + [0.0])
JC0 = np.array(REC['joint_centres']['crank'], float)
JL0 = np.array(REC['joint_centres']['lever'], float)
LR = float(np.linalg.norm(JL0 - JC0))
U0 = (JL0 - JC0) / LR


def pose(servo, pitch):
    """-> yaw, R (rod rest -> world), the crank's turn, the pins' tilts (crank, lever) in degrees."""
    t = servo - 90.0
    jc = YC + Rz(t) @ (JC0 - YC)
    yaw = brentq(lambda a: np.linalg.norm(Rx(pitch) @ Ry(a) @ JL0 - jc) - LR, -70, 70)
    jl = Rx(pitch) @ Ry(yaw) @ JL0
    u = (jl - jc) / LR
    A = align(U0, u)
    ly = Rx(pitch) @ np.array([0, 1.0, 0])

    def tilts(psi):
        R = rodrig(u, psi) @ A
        tc = math.degrees(math.acos(np.clip(R @ np.array([0, 0, 1.0]) @ np.array([0, 0, 1.0]), -1, 1)))
        tl = math.degrees(math.acos(np.clip(R @ np.array([0, 1.0, 0]) @ ly, -1, 1)))
        return tc, tl
    r = minimize_scalar(lambda q: max(tilts(q)), bounds=(-0.8, 0.8), method='bounded')
    R = rodrig(u, r.x) @ A
    return yaw, R, jc, t, tilts(r.x)


def allowed():
    """The tilt each pin takes before something in its joint touches (degrees)."""
    n, rh = REC['NECK_R'], REC['CRANK_HOLE_D'] / 2
    half_c = (REC['CRANK_Z'][1] - REC['CRANK_Z'][0]) / 2
    half_l = (REC['LEVER_Y'][1] - REC['LEVER_Y'][0]) / 2
    rl = REC['LEVER_HOLE_D'] / 2

    def neck(h, rhole):
        for d10 in range(0, 900):
            a = math.radians(d10 / 10)
            if n * math.cos(a) + h * math.sin(a) > rhole:
                return d10 / 10
        return 90.0
    wr = REC['WASHER']['od'] / 2
    g = REC['TIP_GAP']
    c_face = REC['CRANK_DISC_Z'][0] - REC['CRANK_Z'][1]          # disc face to the crank's top
    l_face = REC['LEVER_Y'][0] - REC['LEVER_DISC_Y'][1]          # lever's face to the disc face
    r = REC['DISC_R']
    return {
        'crank': {'neck in the hole': neck(half_c, rh), 'washer to the crank': math.degrees(math.asin(g / wr)),
                  'disc to the crank': math.degrees(math.asin(min(1, c_face / r)))},
        'lever': {'neck in the hole': neck(half_l, rl), 'washer to the lever': math.degrees(math.asin(g / wr)),
                  'disc to the lever': math.degrees(math.asin(min(1, l_face / r)))},
    }


def tess(shape, tol=0.01):
    vs, ts = shape.tessellate(tol, 0.2)
    P = np.array([(v.X, v.Y, v.Z) for v in vs])
    return P, np.array(ts)


def rod_points():
    """The new rod and its screws, washers and nuts as surface samples, labelled. Pins are labelled apart."""
    from build123d import import_step
    shapes = import_step(os.path.join(OUT, 'yaw_rod_bolted.step')).solids()
    names = REC['bodies']
    out = {}
    for s, n in zip(shapes, names):
        P, I = tess(s)
        out[n] = sample(P, I, ((-50, -50, -50), (60, 50, 50)), 0.05)
    rod = out.pop(names[0])
    cb = np.array(REC['CB'])
    pin_c = (np.hypot(rod[:, 0] - cb[0], rod[:, 1] - cb[1]) < 2.3) & (rod[:, 2] < REC['CRANK_DISC_Z'][0] - 0.01)
    pin_l = (np.hypot(rod[:, 0], rod[:, 2] - REC['LEVER_Z']) < 2.5) & (rod[:, 1] > REC['LEVER_DISC_Y'][1] + 0.01)
    out['rod body'] = rod[~pin_c & ~pin_l]
    out['crank pin'] = rod[pin_c]
    out['lever pin'] = rod[pin_l]
    return out


def old_rod_points():
    P, I = read_stl(OLD_ROD)
    rod = sample(P, I, ((-50, -50, -50), (60, 50, 50)), 0.05)
    cb = np.array(REC['CB'])
    pin_c = (np.hypot(rod[:, 0] - cb[0], rod[:, 1] - cb[1]) < 2.3) & (rod[:, 2] < -9.4 - 0.01)
    pin_l = (np.hypot(rod[:, 0], rod[:, 2] - REC['LEVER_Z']) < 2.5) & (rod[:, 1] > -2.1 + 0.01)
    return {'rod body': rod[~pin_c & ~pin_l], 'crank pin': rod[pin_c], 'lever pin': rod[pin_l]}


def components(P, I, tol=1e-3):
    key = np.round(P / tol).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    tri = inv.reshape(-1)[I]
    parent = np.arange(tri.max() + 1)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for t in tri:
        r0 = find(t[0])
        for x in t[1:]:
            rx_ = find(x)
            if rx_ != r0:
                parent[rx_] = r0
    roots = np.array([find(t[0]) for t in tri])
    return [I[roots == r] for r in np.unique(roots)]


def obstacles():
    """Every body near the rod, as samples in its own frame, and how it moves: 'fixed', 'pitch', 'member',
    'crank', 'lid:<range>'."""
    B = json.load(open(os.path.join(MASTER, 'ref', 'eye_v63_bodies.mesh.json')))

    def bm(k):
        v = B[k]; return np.array(v['xyz'], float).reshape(-1, 3), np.array(v['idx'], int).reshape(-1, 3)
    box = ((-10, -16, -20), (50, 12, 0))          # everything the rod, its screws and the crank reach
    mbox = ((-30, -30, -26), (50, 30, 4))         # parts that turn: sampled wider, in their own frame
    obs = {}
    fr = json.load(open(os.path.join(MASTER, 'ref', 'eye_front_built.mesh.json')))['front (proposal, wood)']
    obs['oak front'] = ('fixed', sample(np.array(fr['xyz'], float).reshape(-1, 3), np.array(fr['idx'], int).reshape(-1, 3), box))
    for n in ('eye_back_wood', 'eye_back_cup', 'eye_pitch_seat', 'eye_backplate_alu'):
        obs['oak/alu back: ' + n] = ('fixed', sample(*read_stl(os.path.join(MASTER, 'eye_back_split', n + '.stl')), box))
    # the board in the oak cup and its 4.5 parts envelope (eye-back-split.md): x 29.8..64.8, y +-22.5, back at -22.26
    g = np.mgrid[29.8:64.8:0.25, -22.5:22.5:0.25].reshape(2, -1).T
    obs['BC-EYE board + 4.5 parts envelope'] = ('fixed', np.c_[g, np.full(len(g), -22.26 + 1.6 + 4.5)])
    for n in ('Servo - pitch', 'Servo - upper lid', 'Servo - lower lid', 'Servo - yaw'):
        obs[n] = ('fixed', sample(*bm(n), box))
    obs['yaw horn'] = ('crank', sample(*bm('Yaw drive :: Horn (stock single-blade)'), mbox))
    alu_P, alu_I = read_stl(os.path.join(OUT, 'eye_drive_alu.stl'))
    for c in components(alu_P, alu_I):
        if alu_P[c].reshape(-1, 3)[:, 1].min() < -20:
            obs['yaw crank (2 mm 6061)'] = ('crank', sample(alu_P, c, mbox))
    obs['pitch horn'] = ('pitch', sample(*bm('Pitch drive'), mbox))
    cP, cI = read_stl(os.path.join(MASTER, '..', '..', 'print', 'eye_fix', 'build_master', 'core_native.stl'))
    for c in components(cP, cI):
        if len(c) < 100:
            continue
        v = cP[c].reshape(-1, 3)
        if v[:, 2].min() < -11:
            obs['gimbal: yaw member + lever'] = ('member', sample(cP, c, mbox))
        else:
            obs['gimbal: ring'] = ('pitch', sample(cP, c, mbox))
    obs['eyeball'] = ('member', sample(*bm('Eyeball (glue in) :: Eye shell'), mbox))
    for n, rng in LIDS.items():
        obs[n] = ('lid:%g:%g' % rng, sample(*bm(n), mbox))
    return obs


def place(kind, P, pitch, yaw, t, lid_a=0.0):
    if kind == 'fixed':
        return P
    if kind == 'pitch':
        return P @ Rx(pitch).T
    if kind == 'member':
        return P @ (Rx(pitch) @ Ry(yaw)).T
    if kind == 'crank':
        return (P - YC) @ Rz(t).T + YC
    if kind.startswith('lid'):
        return P @ Rx(lid_a).T
    raise ValueError(kind)


MATING = {'yaw crank (2 mm 6061)': 'crank pin', 'gimbal: yaw member + lever': 'lever pin'}


def sweep(rod, obs, servos):
    trees = {k: cKDTree(v) for k, v in rod.items() if len(v)}
    allp = np.vstack(list(rod.values()))
    worst = {}
    tilt_max = {'crank': (0, None), 'lever': (0, None)}
    for s in servos:
        for p in PITCH:
            yaw, R, jc, t, (tc, tl) = pose(s, p)
            for j, v in (('crank', tc), ('lever', tl)):
                if v > tilt_max[j][0]:
                    tilt_max[j] = (round(v, 2), [s, p])
            # obstacle -> rod rest frame: rest = R^T (world - jc) + JC0
            lo, hi = allp.min(0) - NEAR - 0.1, allp.max(0) + NEAR + 0.1
            for name, (kind, P) in obs.items():
                angles = np.linspace(*map(float, kind.split(':')[1:]), 6) if kind.startswith('lid') else [0.0]
                for la in angles:
                    q = (place(kind, P, p, yaw, t, la) - jc) @ R + JC0
                    q = q[np.all((q > lo) & (q < hi), 1)]
                    if not len(q):
                        continue
                    for part, tr in trees.items():
                        if MATING.get(name) == part:
                            continue
                        d = float(tr.query(q, distance_upper_bound=NEAR)[0].min())
                        key = '%s x %s' % (part, name)
                        if d < worst.get(key, (np.inf,))[0]:
                            worst[key] = (round(d, 3), [s, p] + ([round(la, 1)] if kind.startswith('lid') else []))
    worst = dict(sorted(worst.items(), key=lambda kv: kv[1][0]))
    return worst, tilt_max


def main():
    obs = obstacles()
    print('obstacle samples:', {k: len(v[1]) for k, v in obs.items()}, flush=True)
    rep = {'allowed_tilt_deg': allowed(), 'rod_length_between_joints': round(LR, 3)}
    for label, rod in (('bolted', rod_points()), ('original v3 (baseline)', old_rod_points())):
        for rng, servos in (('62-118', SERVO), ('54 and 126', EXTRA)):
            w, tm = sweep(rod, obs, servos)
            rep['%s, servo %s' % (label, rng)] = {'nearest (mm, [servo, pitch(, lid)])': w, 'pin tilt needed (deg)': tm}
            print('\n== %s, servo %s' % (label, rng), flush=True)
            print('   pin tilt needed: %s' % tm)
            for k, v in w.items():
                if v[0] < NEAR:
                    print('   %-62s %6.3f  %s' % (k, v[0], v[1]), flush=True)
    print('\nallowed tilt:', json.dumps(rep['allowed_tilt_deg'], indent=1))
    json.dump(rep, open(os.path.join(OUT, 'yaw_rod_bolted_check.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
