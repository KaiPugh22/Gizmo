"""The band covers before and after E, from the STLs: covers_E_2026-11-29.png.

Before is stl/before_cover_E/, after is stl/. Each row is one cover (the _R
side; _L is its mirror): seen from outside along its milling axis, before and
after, then E from three-quarters above. The thin line on the after view is
the design's reference outline from master/caps_design.json, read only. The
last column is E from the channel side: the channel, notches, lead groove and
tuck rebate running on under each overhang.

Needs matplotlib, so the gaze venv:
    ~/.local/share/crown-gaze-venv/bin/python -I covers_E_pictures.py
"""
import json
import math
import os
import struct
import sys

sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PolyCollection

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.normpath(os.path.join(HERE, "..", "..", "stl"))
BEFORE = os.path.join(STL, "before_cover_E")
CAPS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "master", "caps_design.json"))
REF = json.load(open(CAPS))["band_covers"]
OUT = os.path.join(HERE, "covers_E_2026-11-29.png")

ROWS = [("keystone", "wood_keystone.stl"), ("plate1", "wood_plate1_R.stl"),
        ("plate2", "wood_plate2_R.stl"), ("plate1_short", "wood_plate1_short_R.stl")]
OAK = np.array([0.80, 0.60, 0.38])


def load(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    rec = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype(
        [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return rec["v"].astype(float)


def render(ax, T, R, light=(0.35, 0.55, 0.75)):
    """Painter's-algorithm render; R's rows are screen x, screen y, toward the viewer."""
    V = T @ R.T
    nrm = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
    front = nrm[:, 2] > 0
    V, nrm = V[front], nrm[front]
    Lv = np.array(light) / np.linalg.norm(light)
    shade = 0.30 + 0.70 * np.clip(nrm @ Lv, 0, 1)
    order = np.argsort(V[:, :, 2].mean(1))
    col = np.clip(OAK[None, :] * shade[order, None] + 0.06, 0, 1)
    ax.add_collection(PolyCollection(V[order][:, :, :2], facecolors=col, edgecolors=col, linewidths=0.15))
    lo, hi = V[:, :, :2].reshape(-1, 2).min(0), V[:, :, :2].reshape(-1, 2).max(0)
    return lo, hi


def outside_view(e, d, sgn=+1):
    """Looking along -sgn*d with band z up, as a proper rotation: screen x is
    z x (sgn d), which is +e or -e depending on the cover. Returns (R, x . e)."""
    v = np.array([d[0], d[1], 0.0]) * sgn
    sx = np.cross([0.0, 0.0, 1.0], v)
    return np.array([sx, [0.0, 0.0, 1.0], v]), float(sx[0] * e[0] + sx[1] * e[1])


def three_quarter(e, d, az=-35.0, el=28.0):
    x, y, v = np.array([e[0], e[1], 0.0]), np.array([0.0, 0.0, 1.0]), np.array([d[0], d[1], 0.0])
    a, b = math.radians(az), math.radians(el)
    view = math.cos(b) * (math.cos(a) * v + math.sin(a) * x) + math.sin(b) * y
    sx = np.cross(y, view)
    sx /= np.linalg.norm(sx)
    sy = np.cross(view, sx)
    return np.array([sx, sy, view])


fig, axs = plt.subplots(len(ROWS), 4, figsize=(22, 4.0 * len(ROWS)),
                        gridspec_kw=dict(width_ratios=[1, 1, 1.05, 1]))
for r, (nm, fn) in enumerate(ROWS):
    ref = REF[nm]
    e, d = ref["e"], ref["d"]
    spans = []
    R_out, sgn = outside_view(e, d)
    R_in, _s = outside_view(e, d, -1)
    for c, (label, path, Rm) in enumerate((
            ("before (2026-11-27/28), outside", os.path.join(BEFORE, fn), R_out),
            ("E, crown points, outside", os.path.join(STL, fn), R_out),
            ("E, three-quarter", os.path.join(STL, fn), three_quarter(e, d)),
            ("E, channel side", os.path.join(STL, fn), R_in))):
        ax = axs[r, c]
        lo, hi = render(ax, load(path), Rm)
        if c == 1:
            P = np.array(ref["outline"] + ref["outline"][:1])
            ax.plot(sgn * P[:, 0], P[:, 1], color="#1f4e79", lw=0.7, label="design outline (caps_design.json)")
            for u in ref["bolt_u"]:
                ax.plot([sgn * u, sgn * u], [-9.5, 17.5], color="0.35", lw=0.5, ls=":")
            if r == 0:
                ax.legend(loc="lower center", fontsize=8, frameon=False, bbox_to_anchor=(0.5, -0.02))
        spans.append((lo, hi))
        ax.set_aspect("equal")
        ax.set_title("%s - %s" % (nm, label), fontsize=10)
        ax.set_axis_off()
    # the two outside views on one scale, so before and after compare
    lo = np.minimum(spans[0][0], spans[1][0]) - 1.5
    hi = np.maximum(spans[0][1], spans[1][1]) + 1.5
    for c in (0, 1):
        axs[r, c].set_xlim(lo[0], hi[0])
        axs[r, c].set_ylim(lo[1], hi[1])
    for c in (2, 3):
        axs[r, c].set_xlim(spans[c][0][0] - 1, spans[c][1][0] + 1)
        axs[r, c].set_ylim(spans[c][0][1] - 1, spans[c][1][1] + 1)
fig.suptitle("Band covers before and after E (_R side; _L is the mirror). Seen from outside the head along each "
             "cover's milling axis; u along the chord, band z up. Dotted: the bolts.", fontsize=11)
fig.tight_layout(rect=(0, 0, 1, 0.97))
fig.savefig(OUT, dpi=110)
print("wrote", OUT)
