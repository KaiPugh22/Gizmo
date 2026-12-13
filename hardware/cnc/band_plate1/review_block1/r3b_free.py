"""Held until the free cut? Reads sim_nominal.npz (snapshots of the bottom surface at chosen 2c lines) and
mesh_raster.npz (the covers' footprints). For each snapshot: is each cover joined to the frame by wood thicker
than THR, and how thin is the wood in the ring just outside each cover's footprint."""
import json, os, sys, numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsim as G
HERE = os.path.dirname(os.path.abspath(__file__))
s = np.load(os.path.join(HERE, "sim_nominal.npz")); m = np.load(os.path.join(HERE, "mesh_raster.npz"))
Hi = s["Hi"]; part = np.isfinite(m["ZT"])
lay = json.load(open(os.path.join(os.path.dirname(HERE), "job", "layout.json")))
ring = ndimage.binary_dilation(part, iterations=40) & ~part          # 4 mm round the covers
keys = sorted(int(k[5:]) for k in s.files if k.startswith("snap_"))
def ij(x, y): return int((x - G.X0) / G.STEP), int((y - G.Y0) / G.STEP)
for k in keys + ["end"]:
    Sb = s["Sb"] if k == "end" else s["snap_%d" % k]
    Lo = -Sb[::-1]
    skin = np.where(np.isfinite(Lo) & np.isfinite(Hi), Hi - Lo, -1)
    out = []
    for thr in (0.02, 1.0):
        mat = skin > thr
        lab, n = ndimage.label(mat)
        fr = lab[ij(1.0, 1.0)]
        st = {}
        for nm, p in lay["parts"].items():
            x, y = p["offset_xy"]; i, j = ij(x, y)
            ids = set(np.unique(lab[i - 30:i + 30, j - 30:j + 30]).tolist()) - {0}
            st[nm] = "held" if fr in ids else "FREE"
        out.append("thr %.2f: %s" % (thr, st))
    # thinnest wood in the ring round each cover that still joins (cells with wood)
    r = ring & (skin > 0)
    thin = np.where(r, skin, np.inf)
    # skin under the top's slot: ring cells where the top went past 10 deep (Hi < 11.5)
    slot = ring & (Hi < 11.5) & (skin > 0)
    print("2c line" if k != 0 else "after 2b", k, "|", " | ".join(out), "| ring min wood %.2f" % thin.min(),
          "| under the top's slot: min %.2f median %.2f p5 %.2f (cells %d)" % ((skin[slot].min(), np.median(skin[slot]), np.percentile(skin[slot], 5), slot.sum()) if slot.any() else (-1, -1, -1, 0)))
