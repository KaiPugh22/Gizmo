"""Where the two wing mounts and the left front cap go on Kai's one 100 x 100 x 10.3 plate (2026-12-11).

    ~/.local/share/crown-gaze-venv/bin/python -I hardware/cnc/plate10_100x100/layout.py

Each part's taken area is read from its own reviewed program: every cutting move grown by its bit, holes filled, so
it is the part plus its outline channel. Quarter turns only. Bottom-left packing over every order and turn; it keeps
the layout whose cuts leave the most room for clamps. Writes layout.json. README.md, "How the parts are placed".
"""
import itertools
import json
import os
import sys

import numpy as np
from scipy import ndimage, signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ncgeom import R_BIT, cut_samples, turn_point  # noqa: E402

CNC = os.path.dirname(HERE)
PARTS = {
    "mount_R": dict(src=os.path.join(CNC, "wing_mount/nc/wing_mount_R_alone_blank42.5x76.5_10mm_T1_plate10.30.cnc"), w=42.5, h=76.5, bit=R_BIT),
    "mount_L": dict(src=os.path.join(CNC, "wing_mount/nc/wing_mount_L_alone_blank42.5x76.5_10mm_T1_plate10.30.cnc"), w=42.5, h=76.5, bit=R_BIT),
    "cap_L": dict(src=os.path.join(CNC, "wing_alu5/nc/cap_L/cap_L_2c_TOP_UP_outline_LAST_T1.cnc"), w=46.7, h=83.8, bit=R_BIT, xshift=46.7),
}
PLATE = (100.0, 100.0)
RES = 0.25
WEB = 1.5        # plate left between two parts' cuts
SIDE = 2.0       # plate left outside the cuts at the left and right faces
BAND = 8.0       # front and back: 6 of clamp toe plus 2


def disk(r):
    k = int(np.ceil(r / RES))
    yy, xx = np.ogrid[-k:k + 1, -k:k + 1]
    return (xx * xx + yy * yy) * RES * RES <= r * r + 1e-9


def taken_mask(part, k):
    """The part's taken area after k quarter turns, as a tight mask, plus where its turned blank's corner is."""
    p = PARTS[part]
    pts = np.array(cut_samples(p["src"]))[:, :2]
    pts[:, 0] += p.get("xshift", 0.0)        # the reviewed 2c file zeroes on the front-right, X negative
    q = np.array([turn_point(k, p["w"], p["h"], x, y) for x, y in pts])
    W, H = (p["w"], p["h"]) if k % 2 == 0 else (p["h"], p["w"])
    nx, ny = int(round(W / RES)) + 1, int(round(H / RES)) + 1
    m = np.zeros((ny, nx), bool)
    ij = np.clip(np.round(q / RES).astype(int), 0, [nx - 1, ny - 1])
    m[ij[:, 1], ij[:, 0]] = True
    m = ndimage.binary_fill_holes(ndimage.binary_dilation(np.pad(m, 8), disk(p["bit"])))[8:-8, 8:-8]
    ys, xs = np.where(m)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1], (xs.min() * RES, ys.min() * RES)


def main():
    N = int(round(PLATE[0] / RES)) + 1
    masks = {(n, k): taken_mask(n, k) for n in PARTS for k in range(4)}
    for n in PARTS:
        m, o = masks[(n, 0)]
        print("%s: taken area %.1f x %.1f, %.0f mm2, its corner %.2f, %.2f in from the blank's" % (n, m.shape[1] * RES, m.shape[0] * RES, m.sum() * RES * RES, o[0], o[1]))
    g = disk(WEB)
    r = g.shape[0] // 2
    e_side, e_band = int(round(SIDE / RES)), int(round(BAND / RES))
    best = []
    for order in itertools.permutations(PARTS):
        for ks in itertools.product(range(4), repeat=3):
            blocked = np.zeros((N, N), bool)
            occ = np.zeros((N, N), bool)
            place = {}
            ok = True
            for n, k in zip(order, ks):
                m, o = masks[(n, k)]
                h, w = m.shape
                if w + 2 * e_side > N or h + 2 * e_band > N:
                    ok = False
                    break
                free = signal.fftconvolve(blocked.astype(np.float32), m[::-1, ::-1].astype(np.float32), mode="valid") < 0.5
                free[:e_band, :] = False
                free[free.shape[0] - e_band:, :] = False
                free[:, :e_side] = False
                free[:, free.shape[1] - e_side:] = False
                js, is_ = np.where(free)
                if not len(js):
                    ok = False
                    break
                t = np.lexsort((is_, js))[0]
                j, i = js[t], is_[t]
                occ[j:j + h, i:i + w] |= m
                big = ndimage.binary_dilation(np.pad(m, r), g)
                j0, i0 = j - r, i - r
                sub = blocked[max(0, j0):j0 + big.shape[0], max(0, i0):i0 + big.shape[1]]
                sub |= big[max(0, -j0):max(0, -j0) + sub.shape[0], max(0, -i0):max(0, -i0) + sub.shape[1]]
                place[n] = dict(turn=int(k), ox=float(i * RES - o[0]), oy=float(j * RES - o[1]), cut_x=[float(i * RES), float((i + w - 1) * RES)], cut_y=[float(j * RES), float((j + h - 1) * RES)])
            if ok:
                ys, xs = np.where(occ)
                top, right = ys.max() * RES, xs.max() * RES
                best.append((top, right, place))
    best.sort(key=lambda b: (b[0], b[1]))
    print("%d layouts fit" % len(best))
    for top, right, place in best[:6]:
        print("cuts reach Y %.2f, X %.2f:" % (top, right), {n: (p["turn"] * 90, p["ox"], p["oy"]) for n, p in place.items()})
    if not best:
        sys.exit("nothing fits")
    top, right, place = best[0]
    json.dump(dict(plate=PLATE, web=WEB, side=SIDE, band=BAND, cuts_reach=dict(y=top, x=right), parts=place, blanks={n: [PARTS[n]["w"], PARTS[n]["h"]] for n in PARTS}), open(os.path.join(HERE, "layout_bottom_left.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
