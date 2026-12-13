import re, numpy as np, sys
NUM = re.compile(r'([XYZFIJ])([-+]?(?:\d+\.?\d*|\.\d+))')
def moves(path, a, b):
    out, pos, F = [], [None, None, None], None
    for n, s in enumerate(open(path), 1):
        if n < a or n > b or not re.match(r'G[0123]\b', s): continue
        w = dict(NUM.findall(s))
        pos = [float(w['X']) if 'X' in w else pos[0], float(w['Y']) if 'Y' in w else pos[1], float(w['Z']) if 'Z' in w else pos[2]]
        F = float(w['F']) if 'F' in w else F
        out.append((s.split()[0], *pos, F if not s.startswith('G0') else 0, float(w.get('I',0)), float(w.get('J',0))))
    return out
def cmp(ref, a0, a1, nest, b0, b1):
    A = moves(ref, a0, a1); B = moves(nest, b0, b1)
    print(len(A), len(B))
    A = [m for m in A if None not in m[1:4]]; B = [m for m in B if None not in m[1:4]]
    A=[m for m in A if None not in m[1:4]][2:]; B=[m for m in B if None not in m[1:4]][2:]
    n=min(len(A),len(B)); A=A[:n]; B=B[:n]
    PA = np.array([m[1:4] for m in A]); PB = np.array([m[1:4] for m in B])
    for k in range(4):
        R = [np.eye(2), np.array([[0, -1], [1, 0]]), -np.eye(2), np.array([[0, 1], [-1, 0]])][k]
        Q = PA.copy(); Q[:, :2] = PA[:, :2] @ R.T
        if len(Q) == len(PB):
            d = PB - Q; t = d[0]
            err = np.abs(d - t).max()
            fe = max(abs(a[4] - b[4]) for a, b in zip(A, B))
            ge = sum(a[0] != b[0] for a, b in zip(A, B))
            IA=np.array([m[5:7] for m in A])@R.T; IB=np.array([m[5:7] for m in B]); print('IJ err', np.abs(IA-IB).max())
            print('turn', 90 * k, 'shift', np.round(t, 4), 'max pos err', round(err, 4), 'max feed diff', fe, 'G-word diffs', ge)
r = 'wing_rack/nc/plate5/'
cmp(r + 'rack_R_only_T1_T4_T1.cnc', 171, 33387, 'wing_alu5_nest/nc/2b_SETUP2_rack_teeth_T4.cnc', 27, 33233)
cmp(r + 'rack_L_only_T1_T4_T1.cnc', 170, 33387, 'wing_alu5_nest/nc/2b_SETUP2_rack_teeth_T4.cnc', 33235, 66443)
