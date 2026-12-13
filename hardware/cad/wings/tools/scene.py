"""The master's parts as triangles in the band frame (x across, + wearer's right; y forward; z up, 0 on the band
centreline). Read from hardware/cad/master/ref, master/eye_back_split and headband/stl/placed_for_fusion."""
import json, os, struct, sys
import numpy as np

CAD = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cad'
EYE_C = np.array([0.0, 121.54, 8.0])     # Eye(): c = (0, yf0 - zm, EYE_Z0) = (0, 105.65 + 15.89, 8)

def native_to_band(v):
    v = np.asarray(v, float)
    return np.stack([v[..., 1], EYE_C[1] + v[..., 2], EYE_C[2] + v[..., 0]], -1)

def load_stl(fn):
    b = open(fn, 'rb').read()
    n = struct.unpack('<I', b[80:84])[0]
    if 84 + n * 50 != len(b):
        v = [list(map(float, l.split()[1:4])) for l in b.decode(errors='ignore').splitlines() if l.strip().startswith('vertex')]
        return np.array(v, float).reshape(-1, 3, 3)
    a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    return a['v'].astype(float)

def mesh_json(d):
    x = np.array(d['xyz'], float).reshape(-1, 3); i = np.array(d['idx'], int).reshape(-1, 3)
    return x[i]

def build():
    P = {}
    bb = json.load(open(CAD + '/master/ref/built_eye_back.mesh.json'))['bodies']
    for k, v in bb.items():
        comp = k.split(' :: ')[0]
        if comp.startswith(('arm_', 'stone_', 'hub_cover', 'eye_pivot_block')):
            P['master/' + k] = ('band', mesh_json(v))
    eb = CAD + '/master/eye_back_split/'
    for f, name in [('ref_master_front.stl', 'eye_front (oak)'), ('eye_back_wood.stl', 'eye_back_wood (oak, CNC)'),
                    ('eye_back_cup_fusion.stl', 'eye_back_cup (printed)'), ('eye_backplate_alu.stl', 'eye_backplate_alu'),
                    ('eye_pitch_seat.stl', 'eye_pitch_seat'), ('ref_saddle.stl', 'eye_saddle')]:
        P['master/' + name] = ('native', load_stl(eb + f))
    ev = json.load(open(CAD + '/master/ref/eye_v63_bodies.mesh.json'))
    for k, v in ev.items():
        if k.startswith(('Front frame', 'Back cover', 'Board hatch', 'Blank', 'Board 35')):
            continue      # replaced by the oak front and the CNC back
        P['eye/' + k] = ('native', mesh_json(v))
    hb = CAD + '/headband/stl/placed_for_fusion/'
    for f in sorted(os.listdir(hb)):
        if f.endswith('.stl') and f != 'band_v4_long_display.stl':
            P['headband/' + f[:-4]] = ('band', load_stl(hb + f))
    out = {}
    for k, (fr, t) in P.items():
        out[k] = native_to_band(t) if fr == 'native' else t
    return out

def _fusion_master():
    """fusion_master loaded headless (adsk stubbed), for the arms' placement (arm_frame, Eye)."""
    import types
    for n in ('adsk', 'adsk.core', 'adsk.fusion'):
        sys.modules.setdefault(n, types.ModuleType(n))
    sys.modules['adsk'].core = sys.modules['adsk.core']; sys.modules['adsk'].fusion = sys.modules['adsk.fusion']
    sys.path.insert(0, CAD + '/master')
    import fusion_master as F
    return F


def build_current():
    """The crown as it is now (2026-12-10; ported from the wing audit's scene): the 2.0 aluminium eye back plate and the
    oak eye back and cup, the current saddle (master v20, overnight_1210 print), the hub covers, the four 2.0 arms as
    cut (their STEPs placed by fusion_master.arm_frame), the stones shifted onto them, the headband with its flat
    as-printed under-eye arms taken out and the formed ones put in, and the eye's own parts."""
    from build123d import import_step
    H = CAD[:-len('cad')]
    EB = CAD + '/master/eye_back_split/'
    F = _fusion_master()
    def tess(shape, tol=0.05):
        v, t = shape.tessellate(tol, 0.2)
        V = np.array([[q.X, q.Y, q.Z] for q in v]); return V[np.array(t)]
    P = {}
    for f, name in [('eye_backplate_alu.stl', 'eye_backplate_alu (2.0)'), ('eye_back_wood.stl', 'eye_back_wood (oak, CNC)'),
                    ('eye_back_cup.stl', 'eye_back_cup (oak)'), ('eye_pitch_seat.stl', 'eye_pitch_seat'),
                    ('ref_master_front.stl', 'eye_front (oak)')]:
        P['master/' + name] = native_to_band(load_stl(EB + f))
    P['master/eye_saddle (master v20)'] = load_stl(H + 'print/overnight_1210/build/saddle_master_world.stl')
    mm = {k: mesh_json(v) for k, v in json.load(open(CAD + '/master/ref/built_eye_back.mesh.json'))['bodies'].items()}
    for k, t in mm.items():
        if k.startswith('hub_cover'):
            P['master/' + k] = t
    arms = {}
    for kind in ('straight', 'diagonal'):
        for side, sn in ((1, 'R'), (-1, 'L')):
            T = tess(import_step(H + 'cnc/arms/step/arm_%s_%s.step' % (kind, sn)))
            xa, za, o = map(np.array, F.arm_frame(kind, side))
            ya = np.cross(za, xa)
            T = o + T[..., 0:1] * xa + T[..., 1:2] * ya + T[..., 2:3] * za
            P['master/arm_%s_%s (2.0, as cut)' % (kind, sn)] = T
            arms[(kind, sn)] = (T, za)
    for st in ('green', 'yellow', 'pink', 'gray'):
        cr = [t for k, t in mm.items() if k.startswith('stone_%s' % st)]
        if not cr:
            continue
        c = np.concatenate(cr).reshape(-1, 3).mean(0)
        best = min((np.linalg.norm(t.reshape(-1, 3) - c, axis=1).min(), k) for k, t in mm.items() if k.startswith('arm_'))
        ka = best[1].split(' ::')[0]
        kind, sn = ('straight' if 'straight' in ka else 'diagonal'), ka[-1]
        oldT = mm[[k for k in mm if k.startswith(ka + ' ::')][0]].reshape(-1, 3)
        newT, za = arms[(kind, sn)]
        sh = (newT.reshape(-1, 3) @ za).max() - (oldT @ za).max()
        for k, t in mm.items():
            if k.startswith('stone_%s' % st):
                P['master/' + k] = t + sh * za
    hb = CAD + '/headband/stl/placed_for_fusion/'
    a = load_stl(hb + 'assembly_v4.stl'); c = a.mean(1)
    ks = (np.abs(c[:, 0]) < 27.5) & (c[:, 1] > 94) & (c[:, 1] < 112) & (c[:, 2] > -9) & (c[:, 2] < 17.5)   # keystone
    # The under-eye arms were retired on 2026-12-12 (headband/docs/under-eye-arms.md, "Retired, 2026-12-12"), so
    # their files are normally not there and assembly_v4 has no such arms. The key keeps its name: results are
    # compared by it. If the files are put back, the arms are handled as before.
    ue = [hb + 'arm_infraorbital_%s.stl' % s_ for s_ in 'RL'] + [hb + 'arm_infraorbital_%s_formed.stl' % s_ for s_ in 'RL']
    if all(os.path.exists(f) for f in ue):
        from scipy.spatial import cKDTree
        flat = np.concatenate([load_stl(f).reshape(-1, 3) for f in ue[:2]])
        d, _ = cKDTree(flat).query(a.reshape(-1, 3))
        on_flat = (d.reshape(-1, 3) < 1e-3).all(1)                   # the flat under-eye arms' own triangles
        P['headband/assembly_v4 (no keystone, no flat under-eye arms)'] = a[~ks & ~on_flat]
        for s_ in 'RL':
            P['headband/arm_infraorbital_%s_formed' % s_] = load_stl(hb + 'arm_infraorbital_%s_formed.stl' % s_)
    else:
        P['headband/assembly_v4 (no keystone, no flat under-eye arms)'] = a[~ks]
    ev = json.load(open(CAD + '/master/ref/eye_v63_bodies.mesh.json'))
    for k, v in ev.items():
        if k.startswith(('Front frame', 'Back cover', 'Board hatch', 'Blank', 'Board 35')):
            continue
        P['eye/' + k] = native_to_band(mesh_json(v))
    return P


# the head model: the band's ellipse shrunk by crown_scale with height (fusion_master.stage_head)
HEAD_A, HEAD_B, HEAD_C, HEAD_N = 78.0, 99.0, 130.0, 3.0
BAND_Z = 48.0
def crown_scale(zh):
    return max(0.0, 1.0 - min(1.0, (abs(zh) / HEAD_C) ** HEAD_N)) ** (1.0 / HEAD_N)
def inside_head(p):
    p = np.atleast_2d(p); zh = p[:, 2] + BAND_Z
    g = np.array([crown_scale(z) for z in zh]) / crown_scale(BAND_Z)
    ok = (zh >= -45.0) & (zh < HEAD_C)
    return ok & ((p[:, 0] / (HEAD_A * g)) ** 2 + (p[:, 1] / (HEAD_B * g)) ** 2 < 1.0)

if __name__ == '__main__':
    sc = build_current() if '--current' in sys.argv else build()
    sys.argv = [x for x in sys.argv if x != '--current']
    np.savez_compressed(sys.argv[1] if len(sys.argv) > 1 else 'scene.npz', **{k: v.astype(np.float32) for k, v in sc.items()})
    for k, t in sc.items():
        x = t.reshape(-1, 3)
        print('%-62s %7d  %s  %s' % (k, len(t), np.round(x.min(0), 1), np.round(x.max(0), 1)))
