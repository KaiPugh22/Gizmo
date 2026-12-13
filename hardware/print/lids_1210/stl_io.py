"""Binary STL read/write with numpy (no trimesh here)."""
import numpy as np, struct
DT = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
def read(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[80:84])[0]
    return np.frombuffer(b, DT, count=n, offset=84)['v'].astype(float)
def write(p, V, header=b'lids_1210'):
    V = np.asarray(V, float); a = np.zeros(len(V), DT)
    N = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-30
    a['n'] = N; a['v'] = V
    with open(p, 'wb') as f:
        f.write(header.ljust(80, b' ')); f.write(struct.pack('<I', len(V))); f.write(a.tobytes())
