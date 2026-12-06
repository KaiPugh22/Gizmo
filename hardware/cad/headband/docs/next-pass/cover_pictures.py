"""Pictures of the covers as built on 2026-11-27, from the STLs main() wrote.

Needs matplotlib, so it runs in the gaze venv (no build123d there):
    ~/.local/share/crown-gaze-venv/bin/python -I cover_pictures.py
Writes covers_2026-11-27.png and cover_sections_2026-11-27.png next to itself.
"""
import json
import math
import os
import struct

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.normpath(os.path.join(HERE, "..", "..", "stl"))
P = json.load(open(os.path.join(STL, "v4_params.json")))
A, B = P["HEAD_A"], P["HEAD_B"]


def load(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    rec = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype(
        [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return rec["v"].astype(float)


def point(t):
    t = math.radians(t)
    return np.array([A * math.sin(t), B * math.cos(t)])


def normal(t):
    t = math.radians(t)
    n = np.array([B * math.sin(t), A * math.cos(t)])
    return n / np.linalg.norm(n)


def tangent(t):
    t = math.radians(t)
    v = np.array([A * math.cos(t), -B * math.sin(t)])
    return v / np.linalg.norm(v)


covers = {c[3]: c for c in P["bands"]["long"]["covers"]}
files = {"keystone": "wood_keystone.stl", "plate1": "wood_plate1_R.stl",
         "plate2": "wood_plate2_R.stl"}
light = np.array([0.3, -0.5, 0.8])
light /= np.linalg.norm(light)

# --- three views of each cover: from outside, from the channel side, from below
fig = plt.figure(figsize=(15, 10))
views = [("channel side", 20, -90), ("outer face", 20, 90), ("from below", -70, -90)]
for r, nm in enumerate(("keystone", "plate1", "plate2")):
    t0, t1 = covers[nm][0], covers[nm][1]
    tri = load(os.path.join(STL, files[nm]))
    tm = (t0 + t1) / 2.0
    n, tg = normal(tm), tangent(tm)
    # cover frame: x along the band, y out of the face, z up
    M = np.array([[tg[0], tg[1], 0], [n[0], n[1], 0], [0, 0, 1]])
    T = tri @ M.T
    T[:, :, :2] -= T[:, :, :2].reshape(-1, 2).mean(0)
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
    for c, (label, elev, azim) in enumerate(views):
        ax = fig.add_subplot(3, 3, 3 * r + c + 1, projection="3d")
        ax.view_init(elev=elev, azim=azim)
        e = math.radians(elev)
        a = math.radians(azim)
        eye = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
        shade = 0.35 + 0.65 * np.clip(np.abs(nrm @ ((light + eye) / 2)), 0, 1)
        col = np.stack([0.78 * shade, 0.58 * shade, 0.36 * shade], 1)
        ax.add_collection3d(Poly3DCollection(T, facecolors=col, edgecolors="none"))
        lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
        ax.set_xlim(lo[0], hi[0])
        ax.set_ylim(lo[1], hi[1])
        ax.set_zlim(lo[2], hi[2])
        ax.set_box_aspect(hi - lo, zoom=1.3)
        ax.set_axis_off()
        ax.set_title("%s - %s" % (nm, label), fontsize=10)
fig.suptitle("Wooden covers as built 2026-11-27 (R side; L is the mirror). "
             "Notch %.0f, roof %.1f, csk %.1f, lead groove, hood kerf, tuck rebates"
             % (P["WOOD_PIVOT_NOTCH"], P["WOOD_T"], P["WOOD_CSK_D"]), fontsize=12)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "covers_2026-11-27.png"), dpi=110)

# --- sections through each bolt: the plane of the bolt axis and band z --------
fig, axs = plt.subplots(1, 4, figsize=(16, 5.2))
k = 0
bh = P["BAND_H"] / 2.0
for nm in ("keystone", "plate1", "plate2"):
    tri = load(os.path.join(STL, files[nm]))
    for ta in covers[nm][2]:
        ta = min(P["arm_theta"].values(), key=lambda t: abs(t - abs(ta)))
        f0, n, tg = point(ta), normal(ta), tangent(ta)
        # signed distance of each vertex from the section plane (normal = tangent)
        dist = (tri[:, :, :2] - f0) @ tg
        segs = []
        for tv, dv in zip(tri, dist):
            pts = []
            for i in range(3):
                j = (i + 1) % 3
                if (dv[i] > 0) != (dv[j] > 0):
                    f = dv[i] / (dv[i] - dv[j])
                    pts.append(tv[i] + f * (tv[j] - tv[i]))
            if len(pts) == 2:
                segs.append([((p[:2] - f0) @ n, p[2]) for p in pts])
        ax = axs[k]
        for s in segs:
            ax.plot([s[0][0], s[1][0]], [s[0][1], s[1][1]], color="saddlebrown", lw=1.2)
        bt = P["BAND_T"]
        ax.add_patch(plt.Rectangle((0, -bh), bt, 2 * bh, color="0.75", zorder=0))
        boss = P["BAND_T"] + P["PIVOT_BOSS_T"]
        ax.add_patch(plt.Rectangle((bt, -7.0), boss - bt, 14.0, color="0.55", zorder=0))
        ax.plot([boss - 0.2, P["BAND_T"] + P["WOOD_T"]], [0, 0], "k--", lw=0.6)
        ax.set_aspect("equal")
        ax.set_xlim(-1.5, 14)
        ax.set_ylim(-10.5, 13)
        ax.grid(alpha=0.3)
        ax.set_title("%s, arm at theta %.0f" % (nm, ta), fontsize=10)
        ax.set_xlabel("out from the skin line (mm)")
        if k == 0:
            ax.set_ylabel("band z (mm)")
        k += 1
fig.suptitle("Section through each bolt axis: wood outline (brown), band (light grey), "
             "boss r7 (dark grey), bolt axis (dashed)", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "cover_sections_2026-11-27.png"), dpi=110)
print("wrote covers_2026-11-27.png and cover_sections_2026-11-27.png")
