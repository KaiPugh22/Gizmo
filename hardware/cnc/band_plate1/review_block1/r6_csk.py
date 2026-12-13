"""Review step 6: wood left on each countersink cone and the 1.0 hole marks (sim_out vs mesh_raster)."""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsim as G
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(HERE)
m = np.load(os.path.join(HERE, "mesh_raster.npz")); s = np.load(os.path.join(HERE, "sim_nominal.npz"))
ZB = m["ZB"]; Lo = -s["Sb"][::-1]; Hi = s["Hi"]
gx, gy = np.meshgrid(G.XC, G.YC, indexing="ij")
for h in json.load(open(os.path.join(B, "job/holes.json"))):
    cone = [f for f in h["faces"] if f["kind"] == "cone"]; cyl = [f for f in h["faces"] if f["kind"] == "cyl"][0]
    rr = np.hypot(gx - cyl["x"], gy - cyl["y"])
    if not cone:
        i = int((cyl["x"] - G.X0) / G.STEP); j = int((cyl["y"] - G.Y0) / G.STEP)
        print("%s 1.0 hole at %.2f %.2f: face z there %.3f, mark reaches z %.3f (%.2f deep from the face)" % (h["part"], cyl["x"], cyl["y"], cyl["z0"], Lo[i, j], Lo[i, j] - cyl["z0"]))
        continue
    c = cone[0]
    ring = (rr > cyl["d"] / 2 + 0.15) & (rr < cyl["d"] / 2 + 3.0) & np.isfinite(ZB) & (ZB < c["z1"] - 0.05)
    left = (Lo - ZB)[ring]
    # by radius band
    bands = []
    for r0 in np.arange(cyl["d"] / 2, cyl["d"] / 2 + 2.6, 0.4):
        sel = ring & (rr >= r0) & (rr < r0 + 0.4)
        if sel.any(): bands.append("%.1f-%.1f: max %.2f" % (r0, r0 + 0.4, (ZB - Lo)[sel].max()))
    print("%s csk at %.2f %.2f (cone z %.2f..%.2f): wood left on cone max %.2f, median %.2f; by radius %s" % (
        h["part"], c["x"], c["y"], c["z0"], c["z1"], (ZB - Lo)[ring].max(), np.median((ZB - Lo)[ring]), "; ".join(bands)))
