import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsim as G
path = sys.argv[1]; stop = int(sys.argv[2]); px, py = float(sys.argv[3]), float(sys.argv[4])
inb = (G.XC[:, None] >= 0) & (G.XC[:, None] <= 82) & (G.YC[None, :] >= 0) & (G.YC[None, :] <= 91)
S = np.where(inb, 0.0, -np.inf)
hist = []
for m in G.parse(path):
    if "a" not in m: continue
    if m["line"] >= stop: break
    a, b = m["a"], m["b"]
    if None in b: continue
    if None in a: a = (b[0] if a[0] is None else a[0], b[1] if a[1] is None else a[1], 50.0 if a[2] is None else a[2])
    e = G.envelope(a, b, G.TOOLS[m["tool"]])
    if e is None: continue
    i0, i1, j0, j1, env = e
    np.minimum(S[i0:i1, j0:j1], env, out=S[i0:i1, j0:j1])
i = int((px - G.X0) / G.STEP); j = int((py - G.Y0) / G.STEP)
np.set_printoptions(linewidth=250, precision=2, suppress=True)
print("x", G.XC[i-18:i+19:3]); print("y rows", G.YC[j-18:j+19:3])
print(S[i-18:i+19:3, j-18:j+19:3].T)
if len(sys.argv) > 5:
    xa, ya, xb, yb = map(float, sys.argv[5:9])
    e = G.envelope((xa, ya, -100), (xb, yb, -100), G.TOOLS[20])
    i0, i1, j0, j1, env = e
    sub = S[i0:i1, j0:j1]
    w = np.where(np.isfinite(env), sub, -np.inf)
    k = np.unravel_index(np.argmax(w), w.shape)
    print("max wood in footprint %.3f at x %.2f y %.2f" % (w[k], G.XC[i0 + k[0]], G.YC[j0 + k[1]]))
    hi = np.argwhere(w > -2)
    print("cells above -2:", len(hi), [(round(G.XC[i0+a],2), round(G.YC[j0+b],2), round(w[a,b],2)) for a, b in hi[:10]])
