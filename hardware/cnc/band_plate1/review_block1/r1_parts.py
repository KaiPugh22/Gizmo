"""Review step 1: are job/parts/*.stl the headband's wood_plate1_{R,L}.stl, placed rigidly as layout.json says?"""
import json, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(HERE)
G = os.path.normpath(os.path.join(B, "..", "..", ".."))
def stl(p):
    d = open(p, "rb").read()
    n = struct.unpack("<I", d[80:84])[0]
    a = np.frombuffer(d[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("x", "<u2")]))
    return a["v"].astype(float)
def vol(T):
    return np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6
lay = json.load(open(os.path.join(B, "job", "layout.json")))
from scipy.spatial import cKDTree
for nm in ["plate1_R", "plate1_L"]:
    p = lay["parts"][nm]
    src = stl(os.path.join(G, "hardware/cad/headband/stl/wood_" + nm + ".stl"))
    job = stl(os.path.join(B, "job/parts", nm + ".stl"))
    Rm = np.array(p["frame_rows"]); c = np.array(p["centre_in_frame"])
    a = np.radians(p["rot_deg"]); Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    T = 21.5; off = np.array([p["offset_xy"][0], p["offset_xy"][1], T - 0.5 - p["thickness"] / 2])
    M = Rz @ Rm; t = Rz @ (-c) + off
    S = src.reshape(-1, 3) @ M.T + t
    J = job.reshape(-1, 3)
    d1, _ = cKDTree(J).query(S); d2, _ = cKDTree(S).query(J)
    print(nm, "src vol %.1f job vol %.1f det %.3f" % (vol(src), vol(job), np.linalg.det(M)))
    print("  src placed bbox", S.min(0).round(3), S.max(0).round(3))
    print("  job bbox       ", J.min(0).round(3), J.max(0).round(3))
    print("  vertex nn dist src->job max %.4f p99 %.4f ; job->src max %.4f p99 %.4f" % (d1.max(), np.percentile(d1, 99), d2.max(), np.percentile(d2, 99)))
    np.save(os.path.join(HERE, "placed_" + nm + ".npy"), S.reshape(-1, 3, 3))
# is L the mirror of R in the source files?
R = stl(os.path.join(G, "hardware/cad/headband/stl/wood_plate1_R.stl")).reshape(-1, 3)
L = stl(os.path.join(G, "hardware/cad/headband/stl/wood_plate1_L.stl")).reshape(-1, 3)
for ax in range(3):
    Lm = L.copy(); Lm[:, ax] *= -1
    print("mirror axis", ax, "nn max %.4f" % cKDTree(R).query(Lm)[0].max())
print("R bbox", R.min(0).round(2), R.max(0).round(2)); print("L bbox", L.min(0).round(2), L.max(0).round(2))
