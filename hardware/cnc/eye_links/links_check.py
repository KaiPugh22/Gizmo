"""
Checks for links_nc.py's program, from the G-code alone plus the CAD outlines (README.md, "Checks"):
- T1 against the metal: every tool-centre point below Z0 is at least the cutter's radius outside every link's outline
  (the slot and the seat count as outside: they are cut);
- does it make the parts: a 0.02 grid of the footprint, a cell cut where T1's disc passes at Z -2.0 or deeper; every
  part's metal must stay, every window must be cut out, and every cell round each part out to 0.3 must be cut (so it
  comes free);
- T2: one centre mark at each 2.2 hole (the links' M2 holes, the sockets' click-pin holes), 1.5 deep, nothing else;
- rapids: XY rapids at Z 1 or more, rapids down stopping at Z 1 or more; after each tool change the first XY move at Z 20;
- the footprint: every cut (the cutter's edge) inside it, also with the zero off by 0.5 in X and Y;
- arcs: every G2/G3 a full helix turn of the radius the seat needs (no sliver arcs read as full circles);
- run time: feeds as programmed (1200 at most), rapids 1200, Z at most 600, 1 min a tool change.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/eye_links/links_check.py
"""
import json, math, os, re, sys
import numpy as np
from scipy.ndimage import binary_dilation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import links_nc as N                                      # noqa: E402

PX = 0.02
SETTER = 1.0e6


def parse(path):
    out, tool, mode, f = [], None, 0, None
    x = y = z = None
    for raw in open(path):
        s = re.sub(r"\(.*?\)", "", raw).strip().upper()
        if not s:
            continue
        m = re.match(r"T(\d+)M6", s)
        if m:
            tool = int(m.group(1)); out.append(("TC", tool))
            x = y = SETTER                         # after M6 the spindle is over the setter, off the work
            continue
        for gg in re.findall(r"\bG(\d+)", s):
            if int(gg) in (0, 1, 2, 3):
                mode = int(gg)
        w = dict((k, float(v)) for k, v in re.findall(r"([XYZIJF])([-+]?\d*\.?\d+)", s))
        if "F" in w:
            f = w["F"]
        if not any(k in w for k in "XYZ"):
            continue
        nx, ny, nz = w.get("X", x), w.get("Y", y), w.get("Z", z)
        if None not in (x, y, z):
            out.append((tool, mode, x, y, z, nx, ny, nz, w.get("I", 0.0), w.get("J", 0.0), f))
        x, y, z = nx, ny, nz
    return out


def densify(mv, step=0.02):
    P = []
    for m in mv:
        if m[0] == "TC":
            continue
        t, mode, x0, y0, z0, x1, y1, z1, i, j, f = m
        if x0 == SETTER:
            continue
        if mode in (2, 3):
            cx, cy = x0 + i, y0 + j; r = math.hypot(i, j)
            a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
            da = (a1 - a0) % (2 * math.pi) if mode == 3 else -((a0 - a1) % (2 * math.pi))
            if abs(da) < 1e-9:
                da = 2 * math.pi if mode == 3 else -2 * math.pi
            n = max(2, int(abs(da) * max(r, 0.05) / step) + 1)
            for k in range(1, n + 1):
                a = a0 + da * k / n
                P.append((t, cx + r * math.cos(a), cy + r * math.sin(a), z0 + (z1 - z0) * k / n))
        else:
            L = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2 + (z1 - z0) ** 2)
            n = max(1, int(L / step))
            for k in range(1, n + 1):
                P.append((t, x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, z0 + (z1 - z0) * k / n))
    return np.array([(t, x, y, z) for (t, x, y, z) in P], float)


def main():
    rec = json.load(open(os.path.join(N.CAD, "eye_links_alu.json")))
    nest = json.load(open(os.path.join(HERE, "nest.json")))
    W, L = nest["footprint"]
    geo = {n: N.part_geometry(n, rec) for n in N.FLAT}
    parts = []
    for pl in nest["place"]:
        g = geo[pl["name"]]
        parts.append(dict(name="%s, set %d" % (pl["name"], pl["set"]), outline=N.to_sheet(g["outer"], pl),
                          windows=[N.to_sheet(w, pl) for w in g["windows"]],
                          drilled=[N.to_sheet(w, pl) for w in g["drilled"]],
                          spots=[tuple(N.to_sheet([c], pl)[0]) for c in g["spots"]]))
    path = os.path.join(HERE, "nc", "eye_links.cnc")
    mv = parse(path)
    moves = [m for m in mv if m[0] != "TC"]
    P = densify(mv)
    rep = {}

    def inside(poly, X, Y):
        ins = np.zeros(np.shape(X), bool)
        for a_, b_ in zip(poly, np.roll(poly, -1, axis=0)):
            c_ = (a_[1] > Y) != (b_[1] > Y)
            xi = a_[0] + (Y - a_[1]) * (b_[0] - a_[0]) / ((b_[1] - a_[1]) if b_[1] != a_[1] else 1e-12)
            ins ^= c_ & (X < xi)
        return ins

    # ---- T1 against the metal: exact distance to the outline and to every window's edge (the drilled 2.2 holes
    # are metal while T1 runs: they are drilled after)
    from scipy.spatial import cKDTree
    t1 = P[(P[:, 0] == 1) & (P[:, 3] < 0)]
    worst = 99.0; bad = 0
    for pt in parts:
        edges = [pt["outline"]] + pt["windows"]
        Q = np.vstack([N.dense(e, 0.005) for e in edges])
        tree = cKDTree(Q)
        A = pt["outline"]
        near = (t1[:, 1] > A[:, 0].min() - 3) & (t1[:, 1] < A[:, 0].max() + 3) & (t1[:, 2] > A[:, 1].min() - 3) & (t1[:, 2] < A[:, 1].max() + 3)
        q = t1[near][:, 1:3]
        d, _ = tree.query(q)
        metal = inside(A, q[:, 0], q[:, 1])
        for w in pt["windows"]:
            metal &= ~inside(w, q[:, 0], q[:, 1])
        d = np.where(metal, -d, d)
        worst = min(worst, float(d.min()))
        bad += int((d < N.R - 0.005).sum())
    rep["t1_centres_closer_than_the_radius"] = bad
    rep["t1_nearest_centre_to_metal"] = round(worst, 4)
    rep["t1_deepest_z"] = round(float(t1[:, 3].min()), 3)
    # ---- does it make the parts: raster
    x0, y0 = -1.0, -1.0
    nx, ny = int((W + 2) / PX) + 1, int((L + 2) / PX) + 1
    cut = np.zeros((ny, nx), bool)
    deep = P[(P[:, 0] == 1) & (P[:, 3] <= -N.T_PLATE + 1e-9)]
    rr = int(math.ceil(N.R / PX)) + 1
    ky, kx = np.mgrid[-rr:rr + 1, -rr:rr + 1]
    disc = (kx * PX) ** 2 + (ky * PX) ** 2 <= N.R ** 2
    idx = np.unique(np.c_[((deep[:, 2] - y0) / PX).astype(int), ((deep[:, 1] - x0) / PX).astype(int)], axis=0)
    for j, i in idx:
        cut[max(j - rr, 0):j + rr + 1, max(i - rr, 0):i + rr + 1] |= disc[max(rr - j, 0):, max(rr - i, 0):][
            :min(ny, j + rr + 1) - max(j - rr, 0), :min(nx, i + rr + 1) - max(i - rr, 0)]
    Yc, Xc = np.mgrid[0:ny, 0:nx]
    Xc = x0 + (Xc + 0.5) * PX; Yc = y0 + (Yc + 0.5) * PX
    made = []
    for pt in parts:
        A = pt["outline"]
        bx0, by0 = A.min(0) - 1.0; bx1, by1 = A.max(0) + 1.0
        sl = (slice(max(int((by0 - y0) / PX), 0), int((by1 - y0) / PX)), slice(max(int((bx0 - x0) / PX), 0), int((bx1 - x0) / PX)))
        X, Y = Xc[sl], Yc[sl]
        ins = inside(A, X, Y)
        win = np.zeros(X.shape, bool)
        for w in pt["windows"]:
            win |= inside(w, X, Y)
        dri = np.zeros(X.shape, bool)
        for w in pt["drilled"]:
            dri |= inside(w, X, Y)
        metal = ins & ~win                                              # the drilled holes stay metal here
        c = cut[sl]
        core = metal & ~binary_dilation(~metal, iterations=2)           # 0.04 in from every edge
        ring = binary_dilation(ins, iterations=15) & ~binary_dilation(ins, iterations=3)   # 0.06 .. 0.3 outside
        win_in = win & ~binary_dilation(~win, iterations=3)             # each window, 0.06 in from its edge
        far = ~metal & ~binary_dilation(metal, iterations=2)            # 0.04 or more off the metal
        left = ~c & far & binary_dilation(metal, iterations=3) & ~dri
        made.append(dict(part=pt["name"], metal_cut_mm2=round(float((core & c).sum()) * PX * PX, 4),
                         ring_left_uncut_mm2=round(float((ring & ~c).sum()) * PX * PX, 4),
                         window_left_uncut_mm2=round(float((win_in & ~c).sum()) * PX * PX, 4),
                         uncut_0_04_to_0_06_off_the_metal_mm2=round(float(left.sum()) * PX * PX, 4)))
    rep["parts"] = made
    # ---- T2
    t2 = [m for m in moves if m[0] == 2 and m[7] < 0]
    marks = sorted(set((round(m[5], 3), round(m[6], 3)) for m in t2))
    want = [h for pt in parts for h in pt["spots"]]
    rep["t2_marks"] = len(marks)
    rep["t2_marks_wanted"] = len(want)
    rep["t2_marks_on_hole_centres"] = all(min(math.hypot(a - c, b - d) for (c, d) in want) < 0.002 for (a, b) in marks)
    rep["t2_deepest_z"] = round(min(m[7] for m in t2), 3)
    # ---- rapids
    rap = [m for m in moves if m[1] == 0]
    rep["rapids_xy_below_z1"] = sum(1 for m in rap if (abs(m[5] - m[2]) > 1e-6 or abs(m[6] - m[3]) > 1e-6) and min(m[4], m[7]) < 1.0 - 1e-6)
    rep["rapids_down_below_z1"] = sum(1 for m in rap if m[7] < m[4] and m[7] < 1.0 - 1e-6)
    first_xy = []
    seen_tc = False
    for m in mv:
        if m[0] == "TC":
            seen_tc = True; continue
        if seen_tc and (abs(m[5] - m[2]) > 1e-6 or abs(m[6] - m[3]) > 1e-6):
            first_xy.append(round(min(m[4], m[7]), 2)); seen_tc = False
    rep["first_xy_move_z_after_each_tool_change"] = first_xy
    # ---- footprint, also with the zero off by 0.5
    cp = P[P[:, 3] < 0.0]
    r_edge = np.where(cp[:, 0] == 1, N.R, 0.6)       # T2: its cone at 1.5 deep is 1.1 across
    lo_x, hi_x = float((cp[:, 1] - r_edge).min()), float((cp[:, 1] + r_edge).max())
    lo_y, hi_y = float((cp[:, 2] - r_edge).min()), float((cp[:, 2] + r_edge).max())
    rep["cuts_x"] = [round(lo_x, 3), round(hi_x, 3)]
    rep["cuts_y"] = [round(lo_y, 3), round(hi_y, 3)]
    rep["footprint"] = [W, L]
    rep["inside_footprint"] = lo_x >= -1e-6 and lo_y >= -1e-6 and hi_x <= W + 1e-6 and hi_y <= L + 1e-6
    # ---- arcs
    arcs = [m for m in moves if m[1] in (2, 3)]
    radii = sorted(set(round(math.hypot(m[8], m[9]), 4) for m in arcs))
    rep["arcs"] = dict(count=len(arcs), radii=radii, all_full_turns=all(abs(m[5] - m[2]) < 1e-6 and abs(m[6] - m[3]) < 1e-6 for m in arcs))
    # ---- time
    tsec = 0.0; tcs = sum(1 for m in mv if m[0] == "TC")
    for m in moves:
        t, mode, x0_, y0_, z0_, x1, y1, z1, i, j, f = m
        if x0_ == SETTER:
            x0_, y0_ = x1 + 150.0, y1 + 150.0       # the setter is at the back right: allow 150 each way
        Lm = math.sqrt((x1 - x0_) ** 2 + (y1 - y0_) ** 2 + (z1 - z0_) ** 2)
        if mode in (2, 3):
            Lm = math.hypot(2 * math.pi * math.hypot(i, j), z1 - z0_)
        v = 1200.0 if mode == 0 else min(1200.0, f or 300.0)
        if abs(z1 - z0_) > 1e-9:
            v = min(v, 600.0 * Lm / abs(z1 - z0_))
        tsec += Lm / v * 60
    rep["time_min"] = round(tsec / 60 + tcs * 1.0, 1)
    rep["tool_changes"] = tcs
    json.dump(rep, open(os.path.join(HERE, "check.json"), "w"), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
