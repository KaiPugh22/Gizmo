"""Draws arm_sew_holes_2026-12-01.png: one arm of each type, top view as printed, sewing holes marked.

Reads the arm STLs from ../../stl and arm_sew_holes_2026-12-01.json (written by sew_holes_check.py).
The arms shown are the PETG plate's: the _petg_dry arms and pod_bias_petg (R parts; L is the mirror).
    ~/.local/share/crown-gaze-venv/bin/python -I arm_sew_holes_picture.py
"""
import json
import os
import sys

sys.dont_write_bytecode = True
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PolyCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Patch

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.normpath(os.path.join(HERE, "..", "..", "stl"))
DATA = json.load(open(os.path.join(HERE, "arm_sew_holes_2026-12-01.json")))
OUT = os.path.join(HERE, "arm_sew_holes_2026-12-01.png")

INK, INK2, MUTED = "#0b0b0b", "#52514e", "#8a8984"
ACCENT = "#eb6834"  # the holes
TIERS = [(0.8, "#86b6ef", "0.8 spring and land"), (1.6, "#3987e5", "1.6 bend zone"),
         (3.0, "#1c5cab", "3.0 rigid: clamp plate, rib"), (4.0, "#0d366b", "4.0 boss")]

PANELS = [  # (STL, JSON key, title)
    ("pod_forehead_R_petg_dry", "pod_forehead_petg_dry", "pod_forehead_R_petg_dry"),
    ("arm_rim_R_petg_dry", "arm_rim_petg_dry", "arm_rim_R_petg_dry"),
    ("arm_mastoid_R_petg_dry", "arm_mastoid_petg_dry", "arm_mastoid_R_petg_dry"),
    ("pod_bias_petg", "pod_bias_petg", "pod_bias_petg"),
]


def top_faces(path):
    with open(path, "rb") as fh:
        data = fh.read()
    n = int.from_bytes(data[80:84], "little")
    rec = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]),
                        count=n, offset=84)
    v = rec["v"].astype(float)
    e1, e2 = v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]
    nz = np.cross(e1, e2)
    nz = nz[:, 2] / np.maximum(np.linalg.norm(np.cross(e1, e2), axis=1), 1e-12)
    keep = nz > 0.5
    v = v[keep]
    z = v[:, :, 2].mean(axis=1)
    order = np.argsort(z)
    return v[order], z[order]


def tier_colour(z):
    for t, c, _ in TIERS:
        if z <= t + 0.05:
            return c
    return TIERS[-1][1]


boxes = []
for stl, key, title in PANELS:
    tris, z = top_faces(os.path.join(STL, stl + ".stl"))
    a = DATA["arms"][key]
    dome = DATA["dome_r"]
    xs = list(tris[:, :, 0].ravel()) + [p[0] + s * dome for p in a["slot"] for s in (-1, 1)]
    ys = list(tris[:, :, 1].ravel()) + [p[1] + s * dome for p in a["slot"] for s in (-1, 1)]
    boxes.append((min(xs) - 2, max(xs) + 2, min(ys) - 2, max(ys) + 6, tris, z, a, title))

S = 0.085  # inch per mm, the same in every panel
gap, top, left = 0.55, 1.05, 0.35
rows = [boxes[:2], boxes[2:]]
row_h = [max(b[3] - b[2] for b in r) for r in rows]
row_w = [sum(b[1] - b[0] for b in r) for r in rows]
W = left * 2 + max(rw * S + gap for rw in row_w)
H = top + sum(rh * S + gap for rh in row_h) + 1.75
fig = plt.figure(figsize=(W, H), dpi=150, facecolor="white")
fig.text(left / W, 1 - 0.28 / H, "Sewing holes in the arms, 2026-12-01", fontsize=15, color=INK,
         weight="bold", va="top")
fig.text(left / W, 1 - 0.56 / H, "Top view as printed (skin face on the bed), the PETG plate's arms. "
         "Ø%.1f drawn, prints about 1.2. Every hole has at least %.1f mm of 3.0 mm plastic round it."
         % (DATA["ARM_SEW_D"], DATA["ARM_SEW_EDGE"]), fontsize=9.5, color=INK2, va="top")

y_cursor = H - top
for r, rh in zip(rows, row_h):
    y_cursor -= rh * S + gap * 0.45
    x_cursor = left
    for x0, x1, y0, y1, tris, z, a, title in r:
        ax = fig.add_axes([x_cursor / W, y_cursor / H, (x1 - x0) * S / W, (y1 - y0) * S / H])
        x_cursor += (x1 - x0) * S + gap
        ax.add_collection(PolyCollection(tris[:, :, :2], facecolors=[tier_colour(t) for t in z],
                                         edgecolors="none", antialiased=False))
        for p in a["slot"]:
            ax.add_patch(Circle(p, DATA["dome_r"], fill=False, ls=(0, (4, 3)), lw=0.9, ec=MUTED))
        (sx0, sy0), (sx1, sy1) = a["slot"]
        ax.plot([sx0, sx1], [sy0, sy1], color=MUTED, lw=0.8)
        lx, ly = a["lash"]
        ax.add_patch(Circle((lx, ly), DATA["WIRE_LOOP_D"] / 2.0 + 0.25, fill=False, lw=1.0, ec=INK))
        n_p = n_r = 0
        for q in a["holes"]:
            ax.add_patch(Circle((q["x"], q["y"]), DATA["ARM_SEW_D"] / 2.0 + DATA["ARM_SEW_EDGE"],
                                fill=False, lw=0.6, ls=(0, (1, 1.5)), ec=ACCENT))
            ax.add_patch(Circle((q["x"], q["y"]), DATA["ARM_SEW_D"] / 2.0 + 0.2, fill=False, lw=1.6,
                                ec=ACCENT))
            if q["where"] == "plate":
                n_p += 1
            else:
                n_r += 1
        plate = [q for q in a["holes"] if q["where"] == "plate"]
        rib = [q for q in a["holes"] if q["where"] == "rib"]
        ax.annotate("clamp-plate pair", xy=(plate[0]["x"], plate[0]["y"] + 0.9),
                    xytext=(plate[0]["x"] - 1.0, y1 - 2.5), fontsize=8, color=INK, ha="center",
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
        ax.annotate("lash hole Ø2.0", xy=(lx + 1.3, ly), xytext=(lx + 1.0, y0 + 0.8), fontsize=7.5,
                    color=INK2, ha="left", arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
        if rib:
            q = max(rib, key=lambda h: h["y"])
            ax.annotate("rib holes" if len(rib) > 2 else "rib pair", xy=(q["x"] - 0.5, q["y"] + 0.9),
                        xytext=(q["x"] - 6.0, q["y"] + 6.5), fontsize=8, color=INK, ha="center",
                        arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect("equal")
        ax.axis("off")
        sched = a["sched"]
        ax.set_title("%s\n%d on the clamp plate, %d on the rib (rib %.1f long)"
                     % (title, n_p, n_r, sched[-1][1] - sched[-1][0]),
                     fontsize=9, color=INK, loc="left", pad=3)
    y_cursor -= gap * 0.55

handles = [Patch(fc=c, ec="none", label=l) for _t, c, l in TIERS]
handles += [Line2D([], [], marker="o", ls="none", mfc="white", mec=ACCENT, mew=1.6, ms=7,
                   label="sewing hole (dotted: the 1.2 mm kept round it)"),
            Line2D([], [], marker="o", ls="none", mfc="white", mec=INK, mew=1.0, ms=8,
                   label="lash hole, unchanged"),
            Line2D([], [], color=MUTED, ls=(0, (4, 3)), lw=0.9,
                   label="16.7 dome at each end of its slot")]
fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(left / W, 1.05 / H), ncol=4,
           frameon=False, fontsize=8.5, labelcolor=INK2, handlelength=1.6, columnspacing=1.4)

counts = {}
for k, a in DATA["arms"].items():
    p = sum(1 for q in a["holes"] if q["where"] == "plate")
    counts[(a["name"], a["material"])] = (p, len(a["holes"]) - p)
mats = ["petg", "pla", "petg_dry"]
lines = ["Every set, clamp plate + rib:   " + "   ".join(
    "%s %s" % (n, " / ".join("%s %d+%d" % (m, *counts[(n, m)]) for m in mats))
    for n in ("pod_forehead", "arm_rim", "arm_mastoid", "pod_bias"))]
lines.append("None in the 0.8 springs, the 1.6 bend zones or the land. No hole at the tip: the 16.7 dome "
             "covers all of the r7.0 land at the slot's far end, so there is no plastic there it never sits on.")
lines.append("A rib under 3.8 mm long gets none (pod_forehead pla, pod_bias petg and pla: 3.0).")
for i, t in enumerate(lines):
    fig.text(left / W, (0.72 - i * 0.22) / H, t, fontsize=8, color=INK2 if i else INK, va="top")
fig.savefig(OUT, dpi=150, facecolor="white")
print("wrote", OUT)
