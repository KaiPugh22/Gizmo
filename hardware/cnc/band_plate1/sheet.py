"""
The run sheet picture: the blank, both covers, the zero, the bracket and where clamps may go, for the top side and
for the bottom side after the turn like a page. README.md beside this file.

    ~/.local/share/crown-gaze-venv/bin/python -I hardware/cnc/band_plate1/sheet.py
"""
import json
import os
import struct

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib.collections import PolyCollection     # noqa: E402
from matplotlib.patches import Rectangle             # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
JOB = os.path.join(HERE, "job")


def tris(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    return np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("x", "<u2")]))["v"].astype(float)


def main():
    lay = json.load(open(os.path.join(JOB, "layout.json")))
    W, L, T = lay["block"]
    holes = json.load(open(lay["holes_file"]))
    fig, axs = plt.subplots(1, 2, figsize=(11, 7.2))
    for ax, side in zip(axs, ("top", "bottom")):
        fx = (lambda x: x) if side == "top" else (lambda x: W - x)
        ax.add_patch(Rectangle((0, 0), W, L, fc="#e8d3a8", ec="#7a5a2a", lw=1.5))
        for n in lay["parts"]:
            V = tris(os.path.join(lay["parts_dir"], n + ".stl"))
            P = np.stack([fx(V[:, :, 0]), V[:, :, 1]], -1)
            ax.add_collection(PolyCollection(P, fc="#9c6b30", ec="none"))
            b = lay["parts"][n]["box"]
            ax.text(fx((b[0] + b[2]) / 2), (b[1] + b[3]) / 2, n.replace("plate1_", "plate1 "), ha="center", va="center",
                    rotation=90, color="white", fontsize=11, weight="bold")
        for h in holes:
            d = [f.get("d") for f in h["faces"] if f["kind"] == "cyl"][0]
            ax.add_patch(plt.Circle((fx(h["x"]), h["y"]), d / 2, fc="white", ec="k", lw=0.5))
        # L bracket on the front and left, low clamps on the right edge
        ax.add_patch(Rectangle((-6, -6), 6, L * 0.6 + 6, fc="#888", ec="k"))
        ax.add_patch(Rectangle((-6, -6), W * 0.6 + 6, 6, fc="#888", ec="k"))
        for y in (L * 0.2, L * 0.8):
            ax.add_patch(Rectangle((W, y - 6), 8, 12, fc="#c33", ec="k", alpha=0.8))
        ax.plot([0], [0], "o", ms=10, mfc="none", mec="b", mew=2)
        ax.annotate("XY zero\n(front-left)", (0, 0), (8, -16), color="b", fontsize=9)
        ax.set_title(("1 TOP side: the backs up, Z0 on the raw top" if side == "top" else
                      "2a/2b/2c BOTTOM side: turned like a page,\nthe right edge now on the left; Z0 on the top as it sits"), fontsize=10)
        ax.set_xlim(-14, W + 14); ax.set_ylim(-24, L + 8); ax.set_aspect("equal")
        ax.set_xlabel("X mm"); ax.set_ylabel("Y mm (front edge at the bottom)")
    fig.suptitle("Long band covers (plate1 R and L): oak blank %g x %g x %g, long side along Y. Grey: L bracket (front, left). "
                 "Red: clamps, LOW (under %.1f over the bed)\nthe facing runs 3.7 past the sides and 5.6 past the front and back; "
                 "no tabs, tape under the whole blank" % (W, L, T, T - 1.0), fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "sheet.png"), dpi=130)
    print("wrote", os.path.join(HERE, "sheet.png"))


if __name__ == "__main__":
    main()
