"""Draw a layout json: each part's cuts as its reviewed program makes them, turned and placed on the plate.

    ~/.local/share/crown-gaze-venv/bin/python -I hardware/cnc/plate10_100x100/layout_png.py layout_bottom_left.json layout.png
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from layout import PARTS, RES, disk  # noqa: E402
from ncgeom import cut_samples, turn_point  # noqa: E402


def placed_cut(name, k, ox, oy, N):
    p = PARTS[name]
    pts = np.array(cut_samples(p["src"]))[:, :2]
    pts[:, 0] += p.get("xshift", 0.0)
    q = np.array([turn_point(k, p["w"], p["h"], x, y) for x, y in pts]) + (ox, oy)
    m = np.zeros((N, N), bool)
    ij = np.round(q / RES).astype(int)
    ok = (ij[:, 0] >= 0) & (ij[:, 0] < N) & (ij[:, 1] >= 0) & (ij[:, 1] < N)
    assert ok.all(), "%s: a cutting move leaves the plate" % name
    m[ij[:, 1], ij[:, 0]] = True
    return ndimage.binary_dilation(m, disk(p["bit"]))


def main():
    L = json.load(open(os.path.join(HERE, sys.argv[1])))
    N = int(round(L["plate"][0] / RES)) + 1
    fig, ax = plt.subplots(figsize=(7.2, 7.6), dpi=110)
    img = np.ones((N, N, 3)) * 0.86
    cols = dict(mount_R=(0.35, 0.50, 0.75), mount_L=(0.30, 0.62, 0.55), cap_L=(0.80, 0.55, 0.25))
    allcut = np.zeros((N, N), bool)
    for n, p in L["parts"].items():
        c = placed_cut(n, p["turn"], p["ox"], p["oy"], N)
        body = ndimage.binary_fill_holes(c) & ~c
        img[body] = cols[n]
        img[c] = (0.25, 0.25, 0.25)
        assert not (allcut & ndimage.binary_dilation(c, disk(L["web"] - RES))).any(), "%s: closer than the web to another part" % n
        allcut |= c
        ys, xs = np.where(body)
        ax.text(xs.mean() * RES, ys.mean() * RES, "%s\nturned %d" % (n.replace("_", " "), p["turn"] * 90), ha="center", va="center", fontsize=8, color="white")
    ax.imshow(img, origin="lower", extent=(0, L["plate"][0], 0, L["plate"][1]))
    ys, xs = np.where(allcut)
    b = L["band"] - 2.0
    bb = float(L.get("back_toes", b))
    ax.add_patch(plt.Rectangle((0, 0), L["plate"][0], b, fc=(1.0, 0.75, 0.35, 0.55), ec="none"))
    ax.add_patch(plt.Rectangle((0, L["plate"][1] - bb), L["plate"][0], bb, fc=(1.0, 0.75, 0.35, 0.55), ec="none"))
    ax.text(50, b / 2, "front clamps: toes no more than %.0f in" % b, ha="center", va="center", fontsize=8)
    ax.text(50, 100 - bb / 2, "back clamps: toes no more than %.0f in (the cuts stop at Y %.1f)" % (bb, ys.max() * RES + 0.0), ha="center", va="center", fontsize=8)
    ax.plot([0], [0], "o", color="red")
    ax.text(1, -3.2, "XY0 front-left", color="red", fontsize=8)
    ax.set_xlim(-2, 102)
    ax.set_ylim(-5, 102)
    ax.set_title(L.get("title", "%s: cuts X %.2f to %.2f, Y %.2f to %.2f on %g x %g" % (sys.argv[1], xs.min() * RES, xs.max() * RES, ys.min() * RES, ys.max() * RES, L["plate"][0], L["plate"][1])), fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, sys.argv[2]))
    print("cuts X %.2f..%.2f Y %.2f..%.2f" % (xs.min() * RES, xs.max() * RES, ys.min() * RES, ys.max() * RES))


if __name__ == "__main__":
    main()
