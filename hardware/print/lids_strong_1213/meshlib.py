"""Small numpy mesh helpers (no trimesh): read STL, sample surfaces densely, rotations."""
import numpy as np, struct
DT = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
def read(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[80:84])[0]
    if len(b) != 84 + 50 * n:          # ascii
        import re
        v = np.array(re.findall(rb'vertex\s+(\S+)\s+(\S+)\s+(\S+)', b), float)
        return v.reshape(-1, 3, 3)
    return np.frombuffer(b, DT, count=n, offset=84)['v'].astype(float)
def write(p, V, header=b'lids_strong_1213'):
    V = np.asarray(V, float); a = np.zeros(len(V), DT)
    N = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-30
    a['n'] = N; a['v'] = V
    with open(p, 'wb') as f:
        f.write(header.ljust(80, b' ')); f.write(struct.pack('<I', len(V))); f.write(a.tobytes())
def sample(T, step):
    """Points on every triangle at about `step` spacing, with the triangle's unit normal. Returns (P, N)."""
    T = np.asarray(T, float)
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(N, axis=1); N = N / (A[:, None] + 1e-30)
    L = np.max(np.linalg.norm(T[:, [1, 2, 0]] - T, axis=2), axis=1)
    k = np.clip(np.ceil(L / step).astype(int), 1, 200)
    P, Nn = [T.reshape(-1, 3)], [np.repeat(N, 3, 0)]
    for kk in np.unique(k):
        sel = k == kk
        u, w = np.meshgrid(np.arange(kk + 1) / kk, np.arange(kk + 1) / kk); m = (u + w) <= 1 + 1e-9
        u, w = u[m], w[m]
        S = T[sel]
        P.append((S[:, None, 0] + u[None, :, None] * (S[:, None, 1] - S[:, None, 0]) + w[None, :, None] * (S[:, None, 2] - S[:, None, 0])).reshape(-1, 3))
        Nn.append(np.repeat(N[sel], len(u), 0))
    return np.vstack(P), np.vstack(Nn)
def rx(deg, piv=(0, 0, 0)):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    R = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]); return R, np.asarray(piv, float)
def ry(deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
