"""
Reads block 1's two posted programs back and cuts them, in order, into a height
map of the block: a flat end mill swept along every move. Then it compares the
result with the parts. README.md, "Checking the programs", says what each
check means.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/nc_sim.py
"""
import json, math, os, re, struct, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
LAY = json.load(open(os.environ.get("BLOCK1_LAYOUT") or os.path.join(HERE, "block1_layout.json")))   # another blank: small_blank.py
W, L, T = LAY["block"]
PX = 0.1
FLIP = LAY.get("flip", "x")    # how the block is turned for the bottom side: "x" like a page (left-right), "y" end over end


def bottom_xy(x, y):
    """Model x, y -> the bottom setup's X, Y (and back: the map is its own inverse)."""
    return (W - x, y) if FLIP == "x" else (x, L - y)
MEET = 12.0
REACH = 18.0        # 20 mm stick-out less 2 mm under the collet


def stl_tris(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("x", "<u2")]))
    return a["v"].astype(float)


def envelopes(names=None):
    """For each grid cell: the parts' (or the named parts') highest and lowest z, NaN outside them."""
    nx, ny = int(round(W / PX)), int(round(L / PX))
    top = np.full((nx, ny), np.nan); bot = np.full((nx, ny), np.nan)
    xs = (np.arange(nx) + 0.5) * PX; ys = (np.arange(ny) + 0.5) * PX
    for k in (names or LAY["parts"]):
        V = stl_tris(os.path.join(LAY.get("parts_dir") or os.path.join(HERE, "parts"), k + ".stl"))
        for tri in V:
            (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = tri
            det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(det) < 1e-12:
                continue
            i0, i1 = int(max(0, min(x0, x1, x2) / PX - 0.5)), int(min(nx - 1, max(x0, x1, x2) / PX + 0.5))
            j0, j1 = int(max(0, min(y0, y1, y2) / PX - 0.5)), int(min(ny - 1, max(y0, y1, y2) / PX + 0.5))
            if i1 < i0 or j1 < j0:
                continue
            X, Y = np.meshgrid(xs[i0:i1 + 1], ys[j0:j1 + 1], indexing="ij")
            a = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / det
            b = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / det
            c = 1 - a - b
            m = (a >= -1e-9) & (b >= -1e-9) & (c >= -1e-9)
            if not m.any():
                continue
            Z = a * z0 + b * z1 + c * z2
            t = top[i0:i1 + 1, j0:j1 + 1]; u = bot[i0:i1 + 1, j0:j1 + 1]
            t[m] = np.fmax(t[m], Z[m]); u[m] = np.fmin(u[m], Z[m])
    return top, bot


def moves(path, state=None):
    """(x, y, z, tool, rapid) points along the program, arcs broken into 0.2 mm chords.
    path may also be a list of lines; state (a dict: x, y, z, tool, mode) carries
    the modal position in and out, for a program read a piece at a time."""
    st = state if state is not None else {}
    x, y, z, tool, mode = st.get("x"), st.get("y"), st.get("z"), st.get("tool"), st.get("mode", 0)
    out = []; feeds = []; spindle = []
    for raw in (path if isinstance(path, list) else open(path)):
        line = re.sub(r"\(.*?\)|;.*", "", raw).strip().upper()
        if not line:
            continue
        words = dict((w[0], float(w[1:])) for w in re.findall(r"[A-Z][-+]?\d*\.?\d+", line))
        for g in re.findall(r"G(\d+)", line):
            if int(g) in (0, 1, 2, 3):
                mode = int(g)
        if "T" in words and "M" in words and int(words["M"]) == 6:
            tool = int(words["T"])
        elif "T" in words and "G" not in words:
            tool = int(words["T"])
        if "F" in words:
            feeds.append(words["F"])
        if "S" in words:
            spindle.append(words["S"])
        if not any(k in words for k in "XYZ"):
            continue
        nx_, ny_, nz_ = words.get("X", x), words.get("Y", y), words.get("Z", z)
        if mode in (2, 3) and x is not None and ("I" in words or "J" in words):
            cx, cy = x + words.get("I", 0.0), y + words.get("J", 0.0)
            r = math.hypot(x - cx, y - cy)
            a0 = math.atan2(y - cy, x - cx); a1 = math.atan2(ny_ - cy, nx_ - cx)
            if mode == 2:
                while a1 >= a0 - 1e-9: a1 -= 2 * math.pi
            else:
                while a1 <= a0 + 1e-9: a1 += 2 * math.pi
            if abs(a1 - a0) < 1e-9 or (abs(nx_ - x) < 1e-6 and abs(ny_ - y) < 1e-6):
                a1 = a0 + (-2 * math.pi if mode == 2 else 2 * math.pi)
            n = max(2, int(abs(a1 - a0) * r / 0.2))
            for i in range(1, n + 1):
                f = i / n
                out.append((cx + r * math.cos(a0 + (a1 - a0) * f), cy + r * math.sin(a0 + (a1 - a0) * f),
                            z + (nz_ - z) * f, tool, False))
        else:
            out.append((nx_, ny_, nz_, tool, mode == 0))
        x, y, z = nx_, ny_, nz_
    st.update(x=x, y=y, z=z, tool=tool, mode=mode)
    return out, feeds, spindle


TOOLS = {   # T: (diameter, tip diameter, half angle in degrees; 90 = flat)
    1: (3.175, 3.175, 90), 20: (3.175, 3.175, 90), 12: (3.0, 3.0, 90), 9: (2.0, 2.0, 90), 5: (1.0, 1.0, 90),
    4: (0.8, 0.8, 90),     # the 0.8 corn, 5.5 of flute (2026-12-13, wing_oak blocks' pilot bores; before, T4 fell back to T1's 3.175)
    7: (1.5, 1.5, 90), 3: (3.175, 0.1, 45), 2: (3.175, 0.3, 15),
    14: (3.175, 1.0, 4.147)}   # tapered ball nose: a 1.0 ball, then 4.147 deg per side (kernel())


RAPID_CUTS = []     # (x, y, z, tool, depth of wood met) for every rapid move that would cut


def kernel(tool):
    """Height of the tool's cutting edge over its tip, per grid cell round its axis."""
    dia, tip, half = TOOLS[tool]
    r = int(math.ceil(dia / 2 / PX))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    rho = np.hypot(xx * PX, yy * PX)
    k = np.where(rho <= dia / 2, 0.0, np.inf)
    if half < 90:
        k = np.where(rho <= dia / 2, np.maximum(0.0, rho - tip / 2) / math.tan(math.radians(half)), np.inf)
    if tool == 14:                         # ball of radius tip/2, then the taper on its tangent
        rb = tip / 2; a = math.radians(half)
        rt, zt = rb * math.cos(a), rb - rb * math.sin(a)
        ball = rb - np.sqrt(np.maximum(rb * rb - rho * rho, 0.0))
        cone = zt + (rho - rt) / math.tan(a)
        k = np.where(rho <= dia / 2, np.where(rho <= rt, ball, cone), np.inf)
    return r, k


def cut(surface, pts, radius, to_model):
    """Sweep each point's tool along pts into surface (the setup's own height
    map, z measured in that setup's frame, top of the block 0). V-bits cut
    their cone; radius is unused (kept for the old callers)."""
    nx, ny = surface.shape
    kern = {}
    prev = None; deepest = 0.0; outside = 0
    for (x, y, z, tool, rapid) in pts:
        if x is None or y is None or z is None:
            prev = None; continue
        if tool not in kern:
            kern[tool] = kernel(tool if tool in TOOLS else 1)
        r, disk = kern[tool]
        if prev is not None and z < 0.5:                 # only moves that can touch wood
            px, py, pz = prev
            d = math.hypot(x - px, y - py)
            n = max(1, int(d / (PX * 0.7)))
            for i in range(1, n + 1):
                f = i / n
                sx, sy, sz = px + (x - px) * f, py + (y - py) * f, pz + (z - pz) * f
                mx, my = to_model(sx, sy)
                ci, cj = int(mx / PX), int(my / PX)
                i0, i1, j0, j1 = ci - r, ci + r + 1, cj - r, cj + r + 1
                if i0 < 0 or j0 < 0 or i1 > nx or j1 > ny:
                    outside += 1
                    a0, b0 = max(i0, 0), max(j0, 0); a1, b1 = min(i1, nx), min(j1, ny)
                    if a1 <= a0 or b1 <= b0:
                        continue
                    sub = surface[a0:a1, b0:b1]; dk = disk[a0 - i0:a1 - i0, b0 - j0:b1 - j0]
                else:
                    sub = surface[i0:i1, j0:j1]; dk = disk
                if rapid and np.any(sub > sz + dk + 0.05):
                    RAPID_CUTS.append((round(sx, 2), round(sy, 2), round(sz, 2), tool, round(float(np.max(sub - (sz + dk))), 2)))
                np.minimum(sub, sz + dk, out=sub)
                deepest = min(deepest, sz)
        prev = (x, y, z)
    return deepest, outside


def main():
    top, bot = envelopes()
    inside = ~np.isnan(top)
    nx, ny = top.shape
    # Setup 1: x, y as the model; z from the block's top down.
    s1 = np.zeros((nx, ny))
    p1, f1, sp1 = moves(os.path.join(HERE, "nc", "block1_TOP.cnc"))
    d1, o1 = cut(s1, p1, 3.175 / 2, lambda x, y: (x, y))
    # Setup 2: turned over like a page: model x = W - x, y the same, z from the bottom up.
    s2 = np.zeros((nx, ny))
    p2, f2, sp2 = moves(os.path.join(HERE, "nc", "block1_BOTTOM.cnc"))
    # The star chart (T2) is not in the part models, so the parts are judged
    # without it, and the engraving is measured on its own: what T2 takes off.
    p2_shape = [p if p[3] != 2 else (None, None, None, None, True) for p in p2]
    d2, o2 = cut(s2, p2_shape, 3.175 / 2, lambda x, y: (W - x, y))
    s2e = s2.copy()
    cut(s2e, [p if p[3] == 2 else (None, None, None, None, True) for p in p2], 0, lambda x, y: (W - x, y))
    engraved = s2e < s2 - 0.02
    eng = {}
    for k, r in LAY["parts"].items():
        x0, y0, x1, y1 = r["box"]
        m = np.zeros_like(engraved); m[int(x0 / PX):int(x1 / PX) + 1, int(y0 / PX):int(y1 / PX) + 1] = True
        mm = engraved & m
        if mm.any():
            depth = (s2 - s2e)[mm]
            eng[k] = dict(cells=int(mm.sum()), area_mm2=round(float(mm.sum() * PX * PX), 1),
                          deepest=round(float(depth.max()), 3), median=round(float(np.median(depth)), 3))
    np.save(os.path.join(HERE, "nc_sim_engraved.npy"), engraved)
    z_top = T + s1            # model z of the surface left from above
    z_bot = -s2               # model z of the surface left from below
    rep = {}
    tol = 0.05
    # A cell on a wall's edge is cut by a tool that only touches the wall, so
    # each cell is judged against the lowest (highest) part surface within
    # 0.2 mm of it: README, "Checking the programs".
    from scipy.ndimage import minimum_filter, maximum_filter
    top_ok = minimum_filter(np.where(inside, top, -1e9), size=5)
    bot_ok = maximum_filter(np.where(inside, bot, 1e9), size=5)
    gouge1 = inside & (z_top < top_ok - tol); gouge2 = inside & (z_bot > bot_ok + tol)
    from scipy.ndimage import label as _label
    for nm_, g_, err_ in (("top", gouge1, top_ok - z_top), ("below", gouge2, z_bot - bot_ok)):
        lab, n_ = _label(g_)
        spots = []
        for i in range(1, n_ + 1):
            m_ = lab == i
            if m_.sum() < 4:
                continue
            ii, jj = np.nonzero(m_)
            spots.append(dict(cells=int(m_.sum()), worst=round(float(err_[m_].max()), 3),
                              x=round(float(ii.mean() * PX), 1), y=round(float(jj.mean() * PX), 1)))
        rep["gouge_spots_from_" + nm_] = sorted(spots, key=lambda s: -s["worst"])[:15]
    rep["gouge_from_top_cells"] = int(gouge1.sum()); rep["gouge_from_top_worst"] = float(np.max(np.where(gouge1, top_ok - z_top, 0)))
    rep["gouge_from_below_cells"] = int(gouge2.sum()); rep["gouge_from_below_worst"] = float(np.max(np.where(gouge2, z_bot - bot_ok, 0)))
    left1 = np.where(inside, z_top - top, np.nan); left2 = np.where(inside, bot - z_bot, np.nan)
    rep["wood_left_on_top_p95"] = float(np.nanpercentile(left1, 95)); rep["wood_left_on_top_max"] = float(np.nanmax(left1))
    rep["wood_left_below_p95"] = float(np.nanpercentile(left2, 95)); rep["wood_left_below_max"] = float(np.nanmax(left2))
    # Where more than 0.5 mm is left: places the 3.175 bit cannot reach.
    for nm_, lf in (("top", left1), ("below", left2)):
        m_all = np.nan_to_num(lf, nan=0) > 0.5
        lab, n_ = _label(m_all)
        spots = []
        for i in range(1, n_ + 1):
            m_ = lab == i
            if m_.sum() < 20:
                continue
            ii, jj = np.nonzero(m_)
            x_, y_ = ii.mean() * PX, jj.mean() * PX
            part = next((k for k, r in LAY["parts"].items() if r["box"][0] - 1 <= x_ <= r["box"][2] + 1 and r["box"][1] - 1 <= y_ <= r["box"][3] + 1), "?")
            spots.append(dict(part=part, mm2=round(float(m_.sum() * PX * PX), 1), max_left=round(float(np.nanmax(lf[m_])), 2),
                              x=round(float(x_), 1), y=round(float(y_), 1)))
        rep["wood_left_spots_" + nm_] = sorted(spots, key=lambda s: -s["mm2"])[:25]
    waste = ~inside
    free = waste & (z_top <= z_bot + 1e-6)
    # Is every part cut free? Its silhouette's ring of waste must be open from top to bottom.
    from scipy.ndimage import binary_dilation, label
    ring_ok = {}
    for k, pinfo in LAY["parts"].items():
        V = stl_tris(os.path.join(LAY.get("parts_dir") or os.path.join(HERE, "parts"), k + ".stl"))
        x0, y0, x1, y1 = pinfo["box"]
        sel = np.zeros_like(inside)
        sel[max(0, int((x0 - 1.5) / PX)):int((x1 + 1.5) / PX) + 1, max(0, int((y0 - 1.5) / PX)):int((y1 + 1.5) / PX) + 1] = True
        from scipy.ndimage import binary_fill_holes
        bx = np.zeros_like(inside); bx[int(x0 / PX):int(x1 / PX) + 1, int(y0 / PX):int(y1 / PX) + 1] = True
        mine = binary_fill_holes(inside & bx)
        ring = binary_dilation(mine, iterations=int(1.0 / PX)) & ~binary_dilation(mine, iterations=int(0.3 / PX)) & waste & sel
        ring_ok[k] = float(free[ring].mean()) if ring.any() else None
    rep["cut_free_fraction_of_ring"] = ring_ok
    # The frame: a 3 mm strip round the block's edge, which the clamps and the
    # bracket hold and which the turned-over block lies on with the parts.
    edge = np.zeros_like(inside); e_ = int(3.0 / PX)
    edge[:e_, :] = edge[-e_:, :] = edge[:, :e_] = edge[:, -e_:] = True
    face_z = T - 0.5
    rep["frame_kept_from_top"] = float((z_top[edge] >= face_z - 0.01).mean())
    rep["frame_kept_from_below"] = float((z_bot[edge] <= 0.01).mean())
    rep["part_backs_on_the_tape"] = {k: abs(r["z_top"] - face_z) < 0.01 for k, r in LAY["parts"].items()}
    rep["star_chart_cut_by_T2"] = eng
    rep["rapid_moves_into_wood"] = dict(count=len(RAPID_CUTS), first=RAPID_CUTS[:20])
    # How far the cutter's edge goes past each edge of the block below the
    # 0.5 mm facing: where the L bracket (front, left) and the clamp (right)
    # stand, it must not. Machine frame of each side.
    past = {}
    for nm_, pts_ in (("top", p1), ("bottom", p2)):
        w_ = {}
        for (x, y, z, t, rap) in pts_:
            if x is None or z is None or z > -0.6:
                continue
            r_ = TOOLS.get(t, (3.175,))[0] / 2
            for side, d_ in (("left", r_ - x), ("right", x + r_ - W), ("front", r_ - y), ("back", y + r_ - L)):
                if d_ > 0.01:
                    a_, b_ = w_.get(side, (0.0, 0.0))
                    w_[side] = (round(max(a_, d_), 2), round(min(b_, z), 2))
        past[nm_] = w_
    rep["cutter_past_block_edges_mm_and_depth"] = past
    # And how close it comes, inside, to the edges the bracket and the clamp
    # touch, at any depth past 4 mm (where they stand). Negative: still inside.
    near = {}
    for nm_, pts_ in (("top", p1), ("bottom", p2)):
        w_ = {}
        for (x, y, z, t, rap) in pts_:
            if x is None or z is None or z > -4.0:
                continue
            r_ = TOOLS.get(t, (3.175,))[0] / 2
            for side, d_ in (("left", r_ - x), ("right", x + r_ - W), ("front", r_ - y)):
                w_[side] = round(max(w_.get(side, -99.0), d_), 2)
        near[nm_] = w_
    rep["closest_to_fixture_edges_below_4mm"] = near
    rep["deepest_from_top"] = -d1; rep["deepest_from_below"] = -d2
    rep["within_reach"] = (-d1 <= REACH) and (-d2 <= REACH)
    rep["moves_off_the_block_samples"] = [o1, o2]
    xs1 = [p[0] for p in p1 if p[0] is not None]; ys1 = [p[1] for p in p1 if p[1] is not None]
    xs2 = [p[0] for p in p2 if p[0] is not None]; ys2 = [p[1] for p in p2 if p[1] is not None]
    rep["xy_range_prog1"] = [min(xs1), max(xs1), min(ys1), max(ys1)]
    rep["xy_range_prog2"] = [min(xs2), max(xs2), min(ys2), max(ys2)]
    rep["max_feed"] = max(f1 + f2) if f1 + f2 else None
    rep["max_spindle"] = max(sp1 + sp2) if sp1 + sp2 else None
    rep["tools"] = sorted(set(p[3] for p in p1 + p2 if p[3] is not None))
    json.dump(rep, open(os.path.join(HERE, "nc_sim.json"), "w"), indent=1)
    for k, v in rep.items():
        print(k, v)
    # Picture: wood left over the parts from each side, and gouges in red.
    def shade(a, g):
        im = np.full(a.shape + (3,), 255, np.uint8)
        v = np.clip(np.nan_to_num(a, nan=0) / 1.0, 0, 1)
        im[inside] = np.stack([255 - 120 * v, 255 - 200 * v, 255 - 60 * v], -1)[inside].astype(np.uint8)
        im[~inside & free] = (230, 230, 230)
        im[~inside & ~free] = (90, 90, 90)
        im[g] = (255, 0, 0)
        return np.flipud(im.transpose(1, 0, 2))
    pic = np.concatenate([shade(left1, gouge1), np.full((ny, 20, 3), 255, np.uint8), shade(left2, gouge2)], 1)
    Image.fromarray(pic).save(os.path.join(HERE, "nc_sim.png"))


if __name__ == "__main__":
    main()
