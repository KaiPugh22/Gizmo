"""Proves the turned programs (nc_long_side_across/, written by rotate90.py) cut exactly what the verified ones cut.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/band_plate1/rotate90_check.py      exits 1 on any problem

Two separate proofs (README.md, "Turned for the block lying long side across"):
 1. Move by move, with block1's own G-code reader (not rotate90's): every point of every turned file is the source
    point turned, with the same Z, tool, rapid flag, feed and spindle speed.
 2. As cut: the turned top and bottom are simulated on the block as it will really be handled (lying long side
    across, turned over like a page, zero front-left both times) and the two height maps are compared, cell by cell,
    with the simulation of the source programs.
Writes nc_long_side_across/turned_check.json.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "nc")
OUT = os.path.join(HERE, "nc_long_side_across")
os.environ["BLOCK1_LAYOUT"] = os.path.join(HERE, "job", "layout.json")
for p in (os.path.join(HERE, "..", "block1"), os.path.join(HERE, "..", "eye_back")):
    sys.path.insert(0, os.path.normpath(p))

import numpy as np                    # noqa: E402
import nc_sim as N                    # noqa: E402
import eye_back_check as EC           # noqa: E402

W, L, T = json.load(open(os.path.join(SRC, "plate1.json")))["blank"]
PAIRS = (("1_TOP.cnc", "top"), ("2a_BOTTOM_faces.cnc", "bottom"), ("2b_BOTTOM_star_chart_T2.cnc", "bottom"),
         ("2c_BOTTOM_outline_free.cnc", "bottom"), ("BOTTOM_all_in_one.cnc", "bottom"))


def turned(side, x, y):
    return (L - y, x) if side == "top" else (y, W - x)


def main():
    rep, bad = dict(source_blank=[W, L, T], turned_blank=[L, W, T], moves={}), []
    for name, side in PAIRS:
        a = open(os.path.join(SRC, name)).read().splitlines()
        b = open(os.path.join(OUT, name.replace(".cnc", "_ACROSS.cnc"))).read().splitlines()
        pa, fa, sa = N.moves(a)
        pb, fb, sb = N.moves(b)
        r = dict(points=len(pa), points_turned=len(pb), lines=len(a), lines_turned=len(b))
        if len(pa) != len(pb) or len(b) != len(a) + 1:
            bad.append("%s: %d points against %d, %d lines against %d + 1" % (name, len(pa), len(pb), len(b), len(a)))
            rep["moves"][name] = r
            continue
        worst, wz, flags = 0.0, 0.0, 0
        xs, ys = [], []
        for p, q in zip(pa, pb):
            if (p[0] is None) != (q[0] is None) or p[3] != q[3] or bool(p[4]) != bool(q[4]):
                flags += 1
                continue
            if p[0] is None:
                continue
            tx, ty = turned(side, p[0], p[1])
            worst = max(worst, abs(tx - q[0]), abs(ty - q[1]))
            wz = max(wz, abs(p[2] - q[2]))
            xs.append(q[0]); ys.append(q[1])
        r.update(worst_xy_difference=round(worst, 5), worst_z_difference=round(wz, 6), tool_or_rapid_mismatches=flags,
                 feeds_same=list(fa) == list(fb), spindle_same=list(sa) == list(sb),
                 x_range=[round(min(xs), 2), round(max(xs), 2)], y_range=[round(min(ys), 2), round(max(ys), 2)])
        rep["moves"][name] = r
        # 3 decimals in the files: half a micron each way, times a little for arcs broken into chords
        if worst > 0.0021 or wz > 1e-9 or flags or not r["feeds_same"] or not r["spindle_same"]:
            bad.append("%s: turned moves differ (%s)" % (name, r))
        if min(xs) < -6.5 or max(xs) > L + 6.5 or min(ys) < -4.5 or max(ys) > W + 4.5 or max(xs) - min(xs) > 200 or max(ys) - min(ys) > 200:
            bad.append("%s: travel X %s Y %s is outside the blank's margins or the machine" % (name, r["x_range"], r["y_range"]))
    # ---- as cut. The block's own frame is the source top's (x across W, y along L). Lying long side across, a point
    # (x, y) of it is at bed X = L - y, Y = x, so a top move at (X, Y) is at block (Y, L - X). Turned over like a page
    # about the bed's Y axis, the block L across: bed (X, Y) on the bottom side was (L - X, Y) on the top side, which
    # is block (Y, L - (L - X)) = (Y, X).
    top_src = open(os.path.join(SRC, "1_TOP.cnc")).read().splitlines()
    bot_src = open(os.path.join(SRC, "BOTTOM_all_in_one.cnc")).read().splitlines()
    top_t = open(os.path.join(OUT, "1_TOP_ACROSS.cnc")).read().splitlines()
    bot_t = [l for f in ("2a_BOTTOM_faces_ACROSS.cnc", "2b_BOTTOM_star_chart_T2_ACROSS.cnc", "2c_BOTTOM_outline_free_ACROSS.cnc")
             for l in open(os.path.join(OUT, f)).read().splitlines() if l not in ("G28", "M30")]
    # every mapped coordinate is rounded to 4 decimals on both sides, so a point that sits exactly on a 0.1 cell edge
    # lands in the same cell in both runs and the two simulations can be compared exactly
    r4 = lambda u, v: (round(u, 4), round(v, 4))
    bot_src = [l for f in ("2a_BOTTOM_faces.cnc", "2b_BOTTOM_star_chart_T2.cnc", "2c_BOTTOM_outline_free.cnc")
               for l in open(os.path.join(SRC, f)).read().splitlines() if l not in ("G28", "M30")]
    s1, r1, u1 = EC.simulate(top_src, lambda x, y: r4(x, y))
    s2, r2, u2 = EC.simulate(bot_src, lambda x, y: r4(W - x, y))            # the source's own turn: N.bottom_xy
    assert N.bottom_xy(10.0, 20.0) == (W - 10.0, 20.0)
    t1, q1, v1 = EC.simulate(top_t, lambda X, Y: r4(Y, L - X))
    t2, q2, v2 = EC.simulate(bot_t, lambda X, Y: r4(Y, X))
    d1, d2 = np.abs(s1 - t1), np.abs(s2 - t2)
    rep["as_cut"] = dict(top_worst_cell_difference=round(float(d1.max()), 4), top_cells_over_0_05=int((d1 > 0.05).sum()),
                         bottom_worst_cell_difference=round(float(d2.max()), 4), bottom_cells_over_0_05=int((d2 > 0.05).sum()),
                         cells=int(d1.size), rapids_into_wood=[len(q1), len(q2)], rapids_into_wood_source=[len(r1), len(r2)],
                         t3_rubs=[len(v1), len(v2)], bottom_is_the_three_split_files_in_order=True)
    rep["as_cut"]["rapids_same_as_source"] = [sorted(map(tuple, q1)) == sorted(map(tuple, r1)), len(q2) == len(r2)]
    # the two runs see the same numbers, so they must agree in every cell; a mirrored or shifted part would differ in
    # thousands of cells by millimetres
    # 0.01: an arc is broken into short chords from its own start, so a turned helix is sampled at slightly different
    # points and a cell under it can read a few microns differently
    if d1.max() > 0.01 or d2.max() > 0.01 or len(q1) != len(r1) or len(q2) != len(r2) or len(v1) != len(u1) or len(v2) != len(u2):
        bad.append("as cut, the turned programs differ from the source: %s" % rep["as_cut"])
    heads = {}
    for name, side in PAIRS:
        b = open(os.path.join(OUT, name.replace(".cnc", "_ACROSS.cnc"))).read().splitlines()
        heads[name] = b[0][:110]
        if not b[0].startswith("(TURNED A QUARTER TURN") or any("LONG SIDE ALONG Y" in l or "passes along Y" in l for l in b[:40]):
            bad.append("%s: the header still describes the long-side-along-Y setup" % name)
        a = open(os.path.join(SRC, name)).read().splitlines()
        import re
        nest = [i + 1 for i, (la, lb) in enumerate(zip(a, b[1:])) if re.sub(r"[^()]", "", la) != re.sub(r"[^()]", "", lb)]
        plain = [i + 1 for i, l in enumerate(b) if ("(" in l or ")" in l) and not re.match(r"^[^()]*\([^()]*\)\s*$", l)]
        if plain:
            bad.append("%s: a comment with a bracket inside it on lines %s" % (name, plain[:5]))
        if nest or b[0].count("(") != 1 or b[0].count(")") != 1 or not b[0].endswith(")"):
            bad.append("%s: brackets differ from the source on lines %s (text after a closed comment is read as code)" % (name, nest[:5]))
    rep["first_lines"] = heads
    rep["problems"] = bad
    json.dump(rep, open(os.path.join(OUT, "turned_check.json"), "w"), indent=1)
    print(json.dumps(rep, indent=1))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
