"""The eye around the lids: every body near the lid ears, as surface samples in its rest pose, and how it moves.
Frames: the eye's native frame (pivot axis = x, z toward the front).  Lid angle t: the lid turns t about +x
(upper -5..50, lower -50..5; 0 = open, rest).  Sources are read-only."""
import os, sys, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshlib as ml
from scipy.optimize import brentq, minimize_scalar

W = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/c2/v2/')
G = '/Users/kai/Documents/SideProjects/Gizmo/hardware/'
MA = G + 'cad/master/'
LIDS = {'upper': (-5.0, 50.0), 'lower': (-50.0, 5.0)}
HY = {'upper': 14.5, 'lower': 23.0}
CRANK_R = 9.0
REC = json.load(open(MA + 'eye_links/yaw_rod_bolted.json'))

def Rx(a):
    a = math.radians(a); c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Ry(a):
    a = math.radians(a); c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rz(a):
    a = math.radians(a); c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def rodrig(k, ang):
    k = k / np.linalg.norm(k); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
def align(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); s = np.linalg.norm(v)
    return np.eye(3) if s < 1e-12 else rodrig(v, math.atan2(s, a @ b))

# ---- yaw: the RSSR rod (copied from cad/master/tools/yaw_rod_bolted_check.py, pose())
YC = np.array(REC['YAW_C'] + [0.0]); JC0 = np.array(REC['joint_centres']['crank'], float)
JL0 = np.array(REC['joint_centres']['lever'], float); LR = float(np.linalg.norm(JL0 - JC0)); U0 = (JL0 - JC0) / LR
_pose_cache = {}
def gaze_pose(servo, pitch):
    """-> yaw (deg), R (rod rest -> world), jc, crank turn t"""
    k = (servo, pitch)
    if k in _pose_cache: return _pose_cache[k]
    t = servo - 90.0
    jc = YC + Rz(t) @ (JC0 - YC)
    yaw = brentq(lambda a: np.linalg.norm(Rx(pitch) @ Ry(a) @ JL0 - jc) - LR, -70, 70)
    jl = Rx(pitch) @ Ry(yaw) @ JL0; u = (jl - jc) / LR; A = align(U0, u); ly = Rx(pitch) @ np.array([0, 1.0, 0])
    def tilts(psi):
        R = rodrig(u, psi) @ A
        tc = math.degrees(math.acos(np.clip((R @ np.array([0, 0, 1.0]))[2], -1, 1)))
        tl = math.degrees(math.acos(np.clip(R @ np.array([0, 1.0, 0]) @ ly, -1, 1)))
        return tc, tl
    r = minimize_scalar(lambda q: max(tilts(q)), bounds=(-0.8, 0.8), method='bounded')
    out = (yaw, rodrig(u, r.x) @ A, jc, t); _pose_cache[k] = out; return out

def _mjson(path, key):
    d = json.load(open(path))[key]
    v = np.array(d['xyz'], float).reshape(-1, 3); i = np.array(d['idx'], int).reshape(-1, 3); return v[i]
def _step_solids(path):
    from build123d import import_step
    out = []
    for s in import_step(path).solids():
        vs, ts = s.tessellate(0.01, 0.2); V = np.array([(v.X, v.Y, v.Z) for v in vs]); out.append(V[np.array(ts)])
    return out

def bodies():
    """name -> (kind, triangles).  kind: fixed | pitch | member | rod | crank | linkU | linkL | sockU | sockL"""
    B = {}
    v63 = MA + 'ref/eye_v63_bodies.mesh.json'
    for k, n in (('Front frame (6082)', 'v63 front frame'), ('Back cover (PC)', 'v63 back cover')):
        B[n] = ('fixed', _mjson(v63, k))
    B['oak front, as built (master ref)'] = ('fixed', _mjson(MA + 'ref/eye_front_built.mesh.json', 'front (proposal, wood)'))
    B['oak front (eye_wood native)'] = ('fixed', ml.read(G + 'print/eye_wood/build/oak_front_native.stl'))
    for n in ('eye_back_wood', 'eye_back_cup', 'eye_pitch_seat', 'eye_backplate_alu'):
        B['milled back: ' + n] = ('fixed', ml.read(MA + 'eye_back_split/%s.stl' % n))
    B['c2 front frame'] = ('fixed', ml.read(W + 'shell/front_frame.stl'))
    B['c2 back cover'] = ('fixed', ml.read(W + 'shell/back_cover.stl'))
    for n in ('pitch', 'upper', 'lower', 'yaw'):
        B['servo ' + n] = ('fixed', ml.read(W + 'world/servo_%s.stl' % n))
    B['gimbal ring'] = ('pitch', ml.read(W + 'world/gimbal_ring.stl'))
    B['gimbal ring (v63 pitch end)'] = ('pitch', _mjson(v63, 'Gimbal ring (pitch) :: Gimbal ring'))
    B['pitch horn'] = ('pitch', ml.read(W + 'world/horn_pitch.stl'))
    B['yaw member'] = ('member', ml.read(W + 'world/yaw_member.stl'))
    B['eyeball'] = ('member', ml.read(W + 'world/eyeball.stl'))
    B['yaw rod (printed v3)'] = ('rod', ml.read(W + 'world/yaw_rod.stl'))
    rod = _step_solids(MA + 'eye_links/yaw_rod_bolted.step')
    B['yaw rod (bolted, with screws/nuts)'] = ('rod', np.vstack(rod))
    alu = _step_solids(MA + 'eye_links/eye_drive_alu.step')
    B['upper link (alu)'] = ('linkU', alu[0]); B['upper M2 screw (alu set)'] = ('linkU', alu[1])
    B['lower link (alu)'] = ('linkL', alu[2]); B['lower M2 screw (alu set)'] = ('linkL', alu[3])
    B['upper socket (alu)'] = ('sockU', alu[4]); B['lower socket (alu)'] = ('sockL', alu[5])
    B['yaw crank (alu)'] = ('crank', alu[6])
    B['upper link (printed)'] = ('linkU', ml.read(W + 'world/link_upper.stl')); B['upper M2 screw'] = ('linkU', ml.read(W + 'world/bolt_upper.stl'))
    B['lower link (printed)'] = ('linkL', ml.read(W + 'world/link_lower.stl')); B['lower M2 screw'] = ('linkL', ml.read(W + 'world/bolt_lower.stl'))
    B['upper socket (printed)'] = ('sockU', ml.read(W + 'world/socket_upper.stl')); B['lower socket (printed)'] = ('sockL', ml.read(W + 'world/socket_lower.stl'))
    B['yaw crank (printed)'] = ('crank', ml.read(W + 'world/yaw_crank.stl'))
    for q, h in (('upper', 'horn_upper'), ('lower', 'horn_lower')):
        T = ml.read(W + 'world/%s.stl' % h)
        B['%s horn (cut back)' % q] = ('sock' + q[0].upper(), T)
    return B

def horn_trim(P, q):
    r = np.hypot(P[:, 1] - HY[q], P[:, 2])
    return P[(r <= 6.0) & ~((P[:, 2] < 0) & (r > 2.45))]

GAZE = [(s, p) for s in range(62, 119, 8) for p in range(-25, 26, 5)]     # servo 62..118 (yaw about +-30), pitch +-25
PITCH = list(range(-25, 26, 5))

def lid_angles(q, step=2.5):
    a0, a1 = LIDS[q]; return list(np.arange(a0, a1 + 1e-9, step))

def place(kind, P, *, pitch=0.0, servo=90, tu=0.0, tl=0.0):
    """Rest samples P -> world, for one pose."""
    if kind == 'fixed': return P
    if kind == 'pitch': return P @ Rx(pitch).T
    if kind == 'member':
        yaw = gaze_pose(servo, pitch)[0]; return P @ (Rx(pitch) @ Ry(yaw)).T
    if kind == 'rod':
        _, R, jc, _ = gaze_pose(servo, pitch); return (P - JC0) @ R.T + jc
    if kind == 'crank':
        t = gaze_pose(servo, pitch)[3]; return (P - YC) @ Rz(t).T + YC
    if kind in ('linkU', 'linkL'):
        t = tu if kind == 'linkU' else tl; a = math.radians(t)
        return P + np.array([0.0, -CRANK_R * math.sin(a), CRANK_R * math.cos(a) - CRANK_R])
    if kind in ('sockU', 'sockL'):
        q = 'upper' if kind == 'sockU' else 'lower'; t = tu if q == 'upper' else tl
        c = np.array([0.0, HY[q], 0.0]); return (P - c) @ Rx(t).T + c
    if kind == 'lidU': return P @ Rx(tu).T
    if kind == 'lidL': return P @ Rx(tl).T
    raise ValueError(kind)

def poses_for(kind, lid):
    """Every pose (as place() kwargs) that matters for `kind` against `lid` ('upper'|'lower') over the full motion."""
    own = lid_angles(lid); oth = lid_angles('lower' if lid == 'upper' else 'upper')
    key_own = 'tu' if lid == 'upper' else 'tl'; key_oth = 'tl' if lid == 'upper' else 'tu'
    out = []
    if kind == 'fixed':
        out = [{key_own: t} for t in own]
    elif kind == 'pitch':
        out = [{key_own: t, 'pitch': p} for t in own for p in PITCH]
    elif kind in ('member', 'rod', 'crank'):
        out = [{key_own: t, 'servo': s, 'pitch': p} for t in own[::2] + [own[-1]] for s, p in GAZE]
    else:
        mine = (kind in ('linkU', 'sockU', 'lidU')) == (lid == 'upper')
        if mine:
            out = [{key_own: t} for t in own]
        else:
            out = [{key_own: t, key_oth: o} for t in own for o in oth]
    return out

def to_lid_frame(Pw, lid, pose):
    t = pose.get('tu' if lid == 'upper' else 'tl', 0.0)
    return Pw @ Rx(t)        # = Rx(-t) applied to row vectors
