import numpy as np
from scipy.ndimage import binary_closing
D = np.load('view_pts.npz')
EYE = {'L': np.array([-31.0, 88.0, -48.0]), 'R': np.array([31.0, 88.0, -48.0])}
RES = 0.5; AZ = (-70, 70); EL = (-50, 50); W = 280; H = 200
yy, xx = np.mgrid[-5:6, -5:6]; DISK = (xx ** 2 + yy ** 2) <= 25
def mask(pose, eye, dx, dz, deye=(0, 0, 0)):
    out = np.zeros((H, W), bool)
    for key in D.files:
        p, side, k = key.split('|')
        if p != pose: continue
        sh = np.array([dx if side == 'R' else -dx, 0, dz])
        v = D[key] + sh - (EYE[eye] + np.array([deye[0] * (1 if eye == 'R' else -1), deye[1], deye[2]]))
        f = v[:, 1] > 3
        az = np.degrees(np.arctan2(v[f, 0], v[f, 1])); el = np.degrees(np.arctan2(v[f, 2], np.hypot(v[f, 0], v[f, 1])))
        ix = ((az - AZ[0]) / RES).astype(int); iy = ((el - EL[0]) / RES).astype(int)
        ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
        g = np.zeros((H, W), bool); g[iy[ok], ix[ok]] = True
        out |= binary_closing(np.pad(g, 6), DISK)[6:-6, 6:-6]
    return out
def win(m): return m[70:170, 70:210]
def centre(m): return m[90:110, 120:160]          # +-10 az, +-5 el about straight ahead
print('pose   dx  dz  eyeshift | one eye alone L/R | neither | one only | both | straight-ahead patch hidden from both')
for pose in ('folded', 'spread'):
    for dx, dz, de in ((0, 0, (0, 0, 0)), (4, 0, (0, 0, 0)), (8, 0, (0, 0, 0)), (12, 0, (0, 0, 0)), (0, -8, (0, 0, 0)), (0, -15, (0, 0, 0)), (8, -8, (0, 0, 0)),
                       (0, 0, (2, 0, 0)), (0, 0, (0, 0, -10)), (0, 0, (0, 0, 10)), (0, 0, (0, -5, 0))):
        L, R = mask(pose, 'L', dx, dz, de), mask(pose, 'R', dx, dz, de)
        n, o = win(L & R).mean(), win(L ^ R).mean()
        print(f'{pose:6s} {dx:3d} {dz:3d} {str(de):12s}| {win(L).mean()*100:4.0f} {win(R).mean()*100:4.0f}       | {n*100:5.1f}  | {o*100:5.1f}   | {(1-n-o)*100:5.1f}| {centre(L & R).mean()*100:5.0f}%')
