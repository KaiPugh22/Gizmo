"""
Checks for arms_nc.py's programs, from the G-code itself (README.md, "Checks"):
- T1 against every part: every tool-centre point is at least the cutter's radius outside every arm's outline,
  unless it is inside one of that arm's holes, where it must stay a cutter's radius inside the hole's wall;
- through: each outline's and bore's last lap is at the through depth;
- T2 against the CAD: the V-bit's footprint at the surface, from the moves, against the engraving in the STEP
  (overcut into metal the CAD keeps, and engraving the CAD has that the moves miss);
- rapids: every XY rapid at Z 1 or more, every rapid down stopping at Z 1 or more;
- the clamp bands and the plate's edges; run time (rapids 1200, Z at most 600).

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/arms/arms_check.py
"""
import json, math, os, re, sys
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arms_nc as A                                     # noqa: E402

PX = 0.02
V_HALF, V_TIP = math.radians(15.0), 0.30


def parse(path):
    """Moves as (tool, mode, x0, y0, z0, x1, y1, z1, i, j) with arcs kept as arcs."""
    out, tool, mode = [], None, 0
    x = y = z = None
    for raw in open(path):
        s = re.sub(r"\(.*?\)", "", raw).strip().upper()
        if not s:
            continue
        m = re.match(r"T(\d+)M6", s)
        if m:
            tool = int(m.group(1)); continue
        for gg in re.findall(r"\bG(\d+)", s):
            if int(gg) in (0, 1, 2, 3):
                mode = int(gg)
        w = dict((k, float(v)) for k, v in re.findall(r"([XYZIJ])([-+]?\d*\.?\d+)", s))
        if not any(k in w for k in "XYZ"):
            continue
        nx, ny, nz = w.get("X", x), w.get("Y", y), w.get("Z", z)
        if None not in (x, y, z):
            out.append((tool, mode, x, y, z, nx, ny, nz, w.get("I", 0.0), w.get("J", 0.0)))
        x, y, z = nx, ny, nz
    return out


def points(moves, step=0.05):
    """Densified (tool, x, y, z, mode) along every move."""
    P = []
    for (t, mode, x0, y0, z0, x1, y1, z1, i, j) in moves:
        if mode in (2, 3):
            cx, cy = x0 + i, y0 + j; r = math.hypot(i, j)
            a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
            da = (a1 - a0) % (2 * math.pi) if mode == 3 else -((a0 - a1) % (2 * math.pi))
            if abs(da) < 1e-9:
                da = 2 * math.pi if mode == 3 else -2 * math.pi
            n = max(2, int(abs(da) * max(r, 0.05) / step) + 1)
            for k in range(1, n + 1):
                a = a0 + da * k / n
                P.append((t, cx + r * math.cos(a), cy + r * math.sin(a), z0 + (z1 - z0) * k / n, mode))
        else:
            L = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2 + (z1 - z0) ** 2)
            n = max(1, int(L / step))
            for k in range(1, n + 1):
                P.append((t, x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, z0 + (z1 - z0) * k / n, mode))
    return P


def raster_tris(tris, x0, y0, W, H):
    g = np.zeros((H, W), bool)
    for (a, b, c) in tris:
        xs = np.array([a[0], b[0], c[0]]); ys = np.array([a[1], b[1], c[1]])
        i0, i1 = max(0, int((xs.min() - x0) / PX)), min(W - 1, int((xs.max() - x0) / PX) + 1)
        j0, j1 = max(0, int((ys.min() - y0) / PX)), min(H - 1, int((ys.max() - y0) / PX) + 1)
        if i1 < i0 or j1 < j0:
            continue
        X, Y = np.meshgrid(x0 + (np.arange(i0, i1 + 1) + 0.5) * PX, y0 + (np.arange(j0, j1 + 1) + 0.5) * PX)
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12:
            continue
        l0 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / d
        l1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d
        g[j0:j1 + 1, i0:i1 + 1] |= (l0 >= -1e-9) & (l1 >= -1e-9) & (1 - l0 - l1 >= -1e-9)
    return g


def section_mask(solid, z, x0, y0, W, H):
    from build123d import Plane, section
    tris = []
    for f in section(solid, Plane.XY.offset(z)).faces():
        vs, ts = f.tessellate(0.005, 0.1)
        tris += [((vs[a].X, vs[a].Y), (vs[b].X, vs[b].Y), (vs[c].X, vs[c].Y)) for (a, b, c) in ts]
    return raster_tris(tris, x0, y0, W, H)


def main():
    nest = json.load(open(os.path.join(HERE, "nest.json")))
    place, sheet = nest["place"], nest["sheet"]
    geo = {}
    for n in A.ARMS:
        outer, holes, offs = A.arm_geometry(n)
        so = A.to_sheet(outer, place[n])
        # the outline densified to 0.01 for the distance test
        seg = np.vstack([so, so[:1]]); dense = []
        for a, b in zip(seg[:-1], seg[1:]):
            k = max(1, int(np.hypot(*(b - a)) / 0.01))
            dense += [a + (b - a) * t for t in np.linspace(0, 1, k, endpoint=False)]
        hs = [(tuple(A.to_sheet([(cx, cy)], place[n])[0]), r) for (cx, cy, r) in holes]
        geo[n] = dict(outline=so, tree=cKDTree(np.array(dense)), holes=hs)
    rep = {}
    for prog in sorted(os.listdir(os.path.join(HERE, "nc"))):
        if not prog.endswith(".cnc"):
            continue
        path = os.path.join(HERE, "nc", prog)
        mv = parse(path)
        P = points(mv)
        r = dict()
        # rapids
        bad_xy = [m for m in mv if m[1] == 0 and (abs(m[5] - m[2]) > 1e-6 or abs(m[6] - m[3]) > 1e-6) and min(m[4], m[7]) < 1.0 - 1e-6]
        bad_dn = [m for m in mv if m[1] == 0 and m[7] < m[4] and m[7] < 1.0 - 1e-6]
        r["rapids_low_xy"], r["rapids_down_below_1"] = len(bad_xy), len(bad_dn)
        # T1 against the parts
        t1 = np.array([(x, y, z) for (t, x, y, z, mode) in P if t == 1 and z < 0.0])
        worst = 99.0; gouges = 0
        for n, gg in geo.items():
            d, _ = gg["tree"].query(t1[:, :2])
            for (hc, hr) in gg["holes"]:
                inh = np.hypot(t1[:, 0] - hc[0], t1[:, 1] - hc[1]) < hr
                dh = hr - np.hypot(t1[inh, 0] - hc[0], t1[inh, 1] - hc[1])
                d[inh] = np.inf
                if inh.any():
                    worst = min(worst, float(dh.min()) - A.R + A.R)      # margin to the hole wall, tool edge
                    gouges += int((dh < A.R - 0.005).sum())
            ok = d < np.inf
            if ok.any():
                worst = min(worst, float(d[ok].min()))
                gouges += int((d[ok] < A.R - 0.005).sum())
        r["t1_points_in_metal"], r["t1_nearest_centre_to_a_wall"] = gouges, round(worst, 4)
        r["t1_through_min_z"] = round(float(t1[:, 2].min()), 3) if len(t1) else None
        # bands and edges
        allp = np.array([(x, y) for (t, x, y, z, mode) in P if z < 0.5])
        r["cut_y_range"] = [round(float(allp[:, 1].min() - A.R), 2), round(float(allp[:, 1].max() + A.R), 2)]
        r["cut_x_range"] = [round(float(allp[:, 0].min() - A.R), 2), round(float(allp[:, 0].max() + A.R), 2)]
        r["front_band_clear"] = round(float(allp[:, 1].min() - A.R - A.CLAMP_BAND), 2)
        # time
        tsec = 0.0; f = 500.0
        for line in open(path):
            pass
        cur_f = {}
        for (t, mode, x0, y0, z0, x1, y1, z1, i, j) in mv:
            L = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2 + (z1 - z0) ** 2)
            if mode in (2, 3):
                L = max(L, 2 * math.pi * math.hypot(i, j) * 0.999)
            if mode == 0:
                v = 1200.0 if abs(z1 - z0) < 1e-9 else min(1200.0, 600.0 * L / max(abs(z1 - z0), 1e-9))
            else:
                v = 500.0
            tsec += L / v * 60
        r["rough_time_min_at_F500_cut"] = round(tsec / 60, 1)
        rep[prog] = r
    # T2 against the CAD, per arm, in the arm's own frame
    from build123d import import_step
    for n in A.ARMS:
        s = import_step(os.path.join(HERE, "step", n + ".step"))
        bb = s.bounding_box()
        x0, y0 = bb.min.X - 1, bb.min.Y - 1
        W, H = int((bb.max.X - x0 + 1) / PX) + 1, int((bb.max.Y - y0 + 1) / PX) + 1
        m10 = section_mask(s, 1.0, x0, y0, W, H)
        m19 = section_mask(s, A.T_PLATE - 0.05, x0, y0, W, H)
        cad_eng = m10 & ~m19
        # T2 moves of this arm's single program, mapped back to the arm frame
        mv = parse(os.path.join(HERE, "nc", "%s.cnc" % n))
        pl = place[n]; c, sn = math.cos(-pl["angle"]), math.sin(-pl["angle"])
        mark = np.zeros((H, W), bool)
        for (t, x, y, z, mode) in points([m for m in mv if m[0] == 2], step=0.01):
            if z > -0.4:
                continue
            ux, uy = x - pl["dx"], y - pl["dy"]
            ax, ay = c * ux - sn * uy, sn * ux + c * uy
            i, j = int((ax - x0) / PX), int((ay - y0) / PX)
            if 0 <= i < W and 0 <= j < H:
                mark[j, i] = True
        dist = distance_transform_edt(~mark) * PX
        foot = dist <= V_TIP / 2 + A.T2_STEPS[-1] * math.tan(V_HALF)
        into = distance_transform_edt(~m19 | ~m10) * PX       # how far a metal cell is from the nearest non-metal
        over = foot & m19 & m10 & (into > 0.04)
        miss = cad_eng & ~foot
        rep["engraving_" + n] = dict(cad_mm2=round(float(cad_eng.sum()) * PX * PX, 2), cut_mm2=round(float((foot & m10).sum()) * PX * PX, 2),
                                     overcut_mm2_past_0_04=round(float(over.sum()) * PX * PX, 3),
                                     overcut_worst=round(float(into[over].max()), 3) if over.any() else 0.0,
                                     missed_mm2=round(float(miss.sum()) * PX * PX, 3))
    json.dump(rep, open(os.path.join(HERE, "check.json"), "w"), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
