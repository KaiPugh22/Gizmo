"""Stand the strong lids on their pivot axis (Kai 2026-12-13, lids snapping at the clip hoops). Why: README.md.
reads  ../lids_strong_1213/{upper,lower}_lid_strong.stl   (eye frame: pivot axis along x)
writes build/c2/print/parts/{upper,lower}_lid_strong_up.stl (pivot axis along z, z min 0), pose.json"""
import os, json, numpy as np
H = os.path.dirname(os.path.abspath(__file__))
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
def read(p):
    b = open(p, 'rb').read(); n = int.from_bytes(b[80:84], 'little')
    return np.frombuffer(b, dt, count=n, offset=84)['v'].astype(float)
def write(p, v):
    a = np.zeros(len(v), dt); a['v'] = v
    e1, e2 = v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]; n = np.cross(e1, e2)
    a['n'] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    with open(p, 'wb') as f: f.write(b'axis-up lid'.ljust(80, b' ')); f.write(len(v).to_bytes(4, 'little')); f.write(a.tobytes())
def footprint(v, z0, band=0.3):
    t = v[(v[:, :, 2] < z0 + band).all(1)]
    e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; n = np.cross(e1, e2)
    return float(np.sum(np.abs(n[:, 2])) / 2 * (n[:, 2] < 0).mean() if len(t) else 0), float(np.sum(np.where(n[:, 2] < 0, -n[:, 2], 0)) / 2) if len(t) else 0.0
out = {}
for lid in ('upper', 'lower'):
    v = read(os.path.join(H, '..', 'lids_strong_1213', '%s_lid_strong.stl' % lid))
    best = None
    for sgn in (1, -1):                     # +x down or -x down; (x,y,z) -> (y, z*sgn, x*sgn) keeps it right-handed
        w = np.stack([v[..., 1], sgn * v[..., 2], sgn * v[..., 0]], -1)
        w[..., 2] -= w[..., 2].min()
        flat = footprint(w, 0.0)[1]
        cand = dict(end='-x down' if sgn == 1 else '+x down', bed_contact_mm2=round(flat, 1),
                    height=round(float(w[..., 2].max()), 2), xy=[round(float(np.ptp(w[..., i])), 2) for i in (0, 1)])
        out.setdefault(lid, {}).setdefault('candidates', []).append(cand)
        if best is None or flat > best[0]: best = (flat, w, cand)
    out[lid]['chosen'] = best[2]
    write(os.path.join(H, 'build/c2/print/parts/%s_lid_strong_up.stl' % lid), best[1].astype(np.float32))
json.dump(out, open(os.path.join(H, 'pose.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
