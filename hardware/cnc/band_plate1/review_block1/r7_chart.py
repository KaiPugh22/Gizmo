"""Review step 7: star chart moves (2b) - distance from every cutting point to the cover's outline, and depth below the face."""
import os, sys, numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsim as G
HERE = os.path.dirname(os.path.abspath(__file__))
m = np.load(os.path.join(HERE, "mesh_raster.npz")); ZB = m["ZB"]; EB = m["EB"]
part = np.isfinite(ZB)
dist = ndimage.distance_transform_edt(part) * G.STEP
pts = []
for mv in G.parse(os.path.join(os.path.dirname(HERE), "nc", "2b_BOTTOM_star_chart_T2.cnc")):
    if "a" in mv and mv["g"] == 1 and None not in mv["b"]:
        x, y, z = G.W_BLANK - mv["b"][0], mv["b"][1], -mv["b"][2]
        i, j = int((x - G.X0) / G.STEP), int((y - G.Y0) / G.STEP)
        pts.append((dist[i, j], z - ZB[i, j], x, y))
p = np.array(pts)
print("cutting points %d; nearest to the outline %.2f mm (at x %.1f y %.1f); depth below face: min %.2f median %.2f max %.2f" % (
    len(p), p[:, 0].min(), p[p[:, 0].argmin(), 2], p[p[:, 0].argmin(), 3], p[:, 1].min(), np.median(p[:, 1]), p[:, 1].max()))
print("points within 1.5 mm of the outline:", int((p[:, 0] < 1.5).sum()))
