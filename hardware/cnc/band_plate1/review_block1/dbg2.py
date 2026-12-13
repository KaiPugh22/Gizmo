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
        e = G.envelope(a, b, dict(G.TOOLS[m["tool"]], r=G.TOOLS[m["tool"]]["r"] - 0.1))
        i0, i1, j0, j1, env = e; sub = S[i0:i1, j0:j1]
        hit = np.isfinite(env) & (sub > env + 0.02)
        ii, jj = np.nonzero(hit)
        xs, ys = G.XC[i0 + ii], G.YC[j0 + jj]
        print("cells hit", hit.sum(), "x %.2f..%.2f y %.2f..%.2f, wood top max %.3f, move z %.3f" % (xs.min(), xs.max(), ys.min(), ys.max(), sub[hit].max(), a[2]))
        # distance of the hit cells from the line
        break
    e = G.envelope(a, b, G.TOOLS[m["tool"]])
    if e is None: continue
    i0, i1, j0, j1, env = e
    np.minimum(S[i0:i1, j0:j1], env, out=S[i0:i1, j0:j1])
