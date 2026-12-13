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
    sc = build()
    np.savez_compressed(sys.argv[1] if len(sys.argv) > 1 else 'scene.npz', **{k: v.astype(np.float32) for k, v in sc.items()})
    for k, t in sc.items():
        x = t.reshape(-1, 3)
        print('%-62s %7d  %s  %s' % (k, len(t), np.round(x.min(0), 1), np.round(x.max(0), 1)))
