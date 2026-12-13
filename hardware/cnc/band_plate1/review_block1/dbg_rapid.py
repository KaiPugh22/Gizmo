"""Where does a flagged rapid meet wood? usage: dbg_rapid.py PROGRAM(top only) LINE"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsim as G
path = sys.argv[1]; L = int(sys.argv[2])
S = np.where((G.XC[:, None] >= 0) & (G.XC[:, None] <= G.W_BLANK) & (G.YC[None, :] >= 0) & (G.YC[None, :] <= G.L_BLANK), 0.0, -np.inf)
for m in G.parse(path):
    if "a" not in m: continue
    a, b = m["a"], m["b"]
    if None in b: continue
    if None in a: a = (b[0] if a[0] is None else a[0], b[1] if a[1] is None else a[1], 50.0)
    if m["line"] == L:
        n = 60
        for t in np.linspace(0, 1, n):
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            i, j = int((x - G.X0) / G.STEP), int((y - G.Y0) / G.STEP)
            w = S[i - 15:i + 16, j - 15:j + 16]
            print("x %.2f y %.2f  wood top under bit max %.3f centre %.3f  (move z %.3f)" % (x, y, w.max(), S[i, j], a[2]))
        break
    e = G.envelope(a, b, G.TOOLS[m["tool"]])
    if e is None: continue
    i0, i1, j0, j1, env = e
    np.minimum(S[i0:i1, j0:j1], env, out=S[i0:i1, j0:j1])
