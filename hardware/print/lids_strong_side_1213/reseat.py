"""Tilt each strong side-posed lid a little (within 12 deg about bed X and Y) so it sits on as much flat bed contact as
possible: the added clip material stuck out ~1 mm under the old contact and left it on points. Why: README.md.
reads/writes build/c2/print/parts/*_lid_strong_side.stl (old copy kept as *_untilted.stl), reseat.json"""
import os, json, shutil, numpy as np
H = os.path.dirname(os.path.abspath(__file__))
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
def read(p):
    b = open(p, 'rb').read(); n = int.from_bytes(b[80:84], 'little')
    return np.frombuffer(b, dt, count=n, offset=84)['v'].astype(float)
def write(p, v):
    a = np.zeros(len(v), dt); a['v'] = v
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); a['n'] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    with open(p, 'wb') as f: f.write(b'strong lid side'.ljust(80, b' ')); f.write(len(v).to_bytes(4, 'little')); f.write(a.tobytes())
def rot(ax, ay):
    a, b = np.radians(ax), np.radians(ay)
    Rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    return Ry @ Rx
def contact(v, tol=0.12):
    z0 = v[..., 2].min(); n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    k = (v[:, :, 2] < z0 + tol).all(1) & (n[:, 2] < 0)
    return float(-n[k, 2].sum() / 2)
out = {}
for lid in ('upper', 'lower'):
    p = os.path.join(H, 'build/c2/print/parts/%s_lid_strong_side.stl' % lid); keep = p.replace('.stl', '_untilted.stl')
    if not os.path.exists(keep): shutil.copy(p, keep)
    v = read(keep); c = v.reshape(-1, 3).mean(0)
    res = []
    for ax in np.arange(-12, 12.01, 0.5):
        for ay in np.arange(-12, 12.01, 0.5):
            w = (v - c) @ rot(ax, ay).T; res.append((contact(w), ax, ay))
    res.sort(reverse=True); A, ax, ay = res[0]
    w = (v - c) @ rot(ax, ay).T; mn = w.reshape(-1, 3).min(0); w -= mn
    write(p, w.astype(np.float32))
    out[lid] = dict(untilted_mm2=round(contact(v), 1), tilt_about_x=ax, tilt_about_y=ay, contact_mm2=round(A, 1),
                    R=rot(ax, ay).tolist(), centre=c.tolist(), min_after=mn.tolist(), top5=[[round(r[0], 1), r[1], r[2]] for r in res[:5]])
json.dump(out, open(os.path.join(H, 'reseat.json'), 'w'), indent=1)
for k, o in out.items(): print(k, {kk: o[kk] for kk in ('untilted_mm2', 'tilt_about_x', 'tilt_about_y', 'contact_mm2', 'top5')})
