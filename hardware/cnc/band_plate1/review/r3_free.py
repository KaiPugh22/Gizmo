"""Review step 3: when does each cover come free in 2c? Runs everything with plain stamping, checks connectivity at
chosen 2c lines, and the skin left between the top's slot and the bottom's outline."""
import os, sys, numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsim as G
NC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "nc")
inb = (G.XC[:, None] >= 0) & (G.XC[:, None] <= 82) & (G.YC[None, :] >= 0) & (G.YC[None, :] <= 91)
def stamp(S, path, stop=None, below=None):
    for m in G.parse(path):
        if "a" not in m: continue
        if stop and m["line"] > stop: break
        a, b = m["a"], m["b"]
        if None in b: continue
        if None in a: a = (b[0] if a[0] is None else a[0], b[1] if a[1] is None else a[1], 50.0 if a[2] is None else a[2])
        e = G.envelope(a, b, G.TOOLS[m["tool"]])
        if e is None: continue
        i0, i1, j0, j1, env = e
        np.minimum(S[i0:i1, j0:j1], env, out=S[i0:i1, j0:j1])
St = np.where(inb, 0.0, -np.inf); stamp(St, os.path.join(NC, "1_TOP.cnc"))
Hi = St + 21.5
print("top slot: lowest z the top reaches between parts (x 39..43, y 20..70):", Hi[(G.XC > 39) & (G.XC < 43)][:, (G.YC > 20) & (G.YC < 70)].min())
Sb0 = np.where(inb[::-1], 0.0, -np.inf)
stamp(Sb0, os.path.join(NC, "2a_BOTTOM_faces.cnc")); stamp(Sb0, os.path.join(NC, "2b_BOTTOM_star_chart_T2.cnc"))
lines = [int(x) for x in sys.argv[1:]] or [1000, 2000, 3058, 4500, 6118, 6200, 99999]
cent = {"plate1_R": (20.8, 45.5), "plate1_L": (61.2, 45.5)}
for ln in lines:
    Sb = Sb0.copy(); stamp(Sb, os.path.join(NC, "2c_BOTTOM_outline_free.cnc"), stop=ln)
    Lo = -Sb[::-1]                     # top-frame underside
    skin = Hi - Lo
    mat = np.isfinite(Sb[::-1]) & (skin > 0.02)
    lab, n = ndimage.label(mat)
    fr = lab[int((0.3 - G.X0) / G.STEP), int((0.3 - G.Y0) / G.STEP)]
    st = {}
    for nm, (x, y) in cent.items():
        i, j = int((x - G.X0) / G.STEP), int((y - G.Y0) / G.STEP)
        win = lab[i - 30:i + 30, j - 30:j + 30]; ids = set(np.unique(win[win > 0]).tolist())
        st[nm] = "held" if fr in ids else "FREE"
    # thinnest skin along the ring round each part (cells cut from both sides)
    both = np.isfinite(skin) & (Hi < 21.5 - 10.0) & (Lo > 10.0)
    print(ln, st, "ring cells cut from both sides:", int(both.sum()), "skin there min/median %.3f %.3f" % (
        np.nanmin(np.where(both, skin, np.nan)) if both.any() else -1, np.nanmedian(np.where(both, skin, np.nan)) if both.any() else -1))
