"""
3D finishing for each part from OpenCAMLib (~/Documents/Claude/opencamlib, see
the opencamlib-cam skill), in place of Fusion's finishing passes:
contours every DZ of depth, each stretch cut only at the last depth before its
shape changes (so ramps get every level and vertical walls one pass at their
foot), then rows that follow the surface for the shallow areas. Only where the
tool centre is inside the part's outline: the outline itself is ring_nc's.
README.md, "3D finishing with OpenCAMLib".
"""
import hashlib, json, math, os, struct, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nc_sim as S          # noqa: E402
import ring_nc as RN        # noqa: E402
import link_order as LO     # noqa: E402

OCL_PY = os.path.expanduser("~/Documents/Claude/opencamlib/.venv/bin/python")
OCL_SCRIPT = os.path.expanduser("~/Documents/Claude/opencamlib/ocl_paths.py")
CACHE = os.path.join(HERE, "ocl_cache")
DZ = 0.25                   # contour levels
ROW = 0.6                   # rows that follow the surface, this far apart
SPACING = 0.2               # points along a row
SAME = 0.08                 # a contour within this of the next level's has not changed shape
EXTEND = 1.0                # each stretch runs on this far into the unchanged part
F = RN.F_FINISH
DEEPEST = RN.DEEPEST
ORDER = True                # nearest pass next, walls top-down (link_order.py); False = OpenCAMLib's own order
OVERLAP = 2 * RN.R + 0.5    # a contour waits for every higher one whose path comes this close


def machine(side, x, y, z):
    if side == "top":
        return x, y, z - S.T
    bx, by = S.bottom_xy(x, y)
    return bx, by, -z


def to_model_xy(side, x, y):
    return (x, y) if side == "top" else S.bottom_xy(x, y)


def machine_stl(name, side):
    """The part's triangles in the setup's machine frame (a proper rotation on
    the bottom side: mirror in XY and Z together), as a binary STL."""
    V = S.stl_tris(os.path.join(S.LAY.get("parts_dir") or os.path.join(HERE, "parts"), name + ".stl"))
    out = bytearray(80) + struct.pack("<I", len(V))
    for tri in V:
        P = [machine(side, *p) for p in tri]
        out += struct.pack("<3f", 0, 0, 0)
        for p in P:
            out += struct.pack("<3f", *p)
        out += b"\0\0"
    return bytes(out), np.array([machine(side, *p) for p in V.reshape(-1, 3)])


def job_for(part, side):
    data, pts = machine_stl(part.name, side)
    os.makedirs(CACHE, exist_ok=True)
    key = hashlib.sha1(data + json.dumps([DZ, ROW, SPACING, side]).encode()).hexdigest()[:16]
    stl = os.path.join(CACHE, "%s_%s_%s.stl" % (part.name, side, key))
    out = os.path.join(CACHE, "%s_%s_%s.json" % (part.name, side, key))
    if not os.path.exists(stl):
        open(stl, "wb").write(data)
    zmax, zmin = pts[:, 2].max(), max(pts[:, 2].min(), -DEEPEST)
    levels = [round(z, 3) for z in np.arange(zmax - DZ, zmin - 1e-6, -DZ)]
    x0, y0 = pts[:, :2].min(axis=0); x1, y1 = pts[:, :2].max(axis=0)
    job = dict(stl=stl, dia=3.175, length=20.0, waterline=dict(z=levels, sampling=0.4, min_sampling=0.05),
               raster=dict(x0=float(x0), x1=float(x1), y0=float(y0), y1=float(y1), step=ROW, spacing=SPACING, zmin=-DEEPEST - 0.5))
    return job, out


def run_jobs(jobs):
    """OpenCAMLib in its own Python, several at once; results cached by the part's triangles."""
    todo = [(j, o) for j, o in jobs if not os.path.exists(o)]

    def one(jo):
        j, o = jo
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, dir=CACHE) as fh:
            json.dump(j, fh)
        subprocess.run([OCL_PY, "-I", OCL_SCRIPT, fh.name, o + ".part"], check=True)
        os.replace(o + ".part", o)
        os.replace(fh.name, o.replace(".json", ".job.json"))
    with ThreadPoolExecutor(max_workers=6) as ex:
        list(ex.map(one, todo))


def resample(lp, step=0.1):
    q = np.vstack([lp, lp[:1]]); seg = np.hypot(*np.diff(q, axis=0).T)
    out = []
    for a, b, d in zip(q[:-1], q[1:], seg):
        n = max(1, int(d / step))
        out += [a + (b - a) * k / n for k in range(n)]
    return np.array(out)


def inside(part, side, xy):
    m = np.array([to_model_xy(side, x, y) for x, y in xy])
    ii = np.floor(m[:, 0] / S.PX - part.i0).astype(int); jj = np.floor(m[:, 1] / S.PX - part.j0).astype(int)
    ok = (ii >= 0) & (ii < part.d_in.shape[0]) & (jj >= 0) & (jj < part.d_in.shape[1])
    r = np.zeros(len(xy), bool)
    r[ok] = part.sil_filled[ii[ok], jj[ok]]
    return r


STEEP, SHALLOW = 25.0, 35.0  # contours where the surface under the bit is steeper than STEEP, rows where shallower than SHALLOW


def slope_map(part, side):
    """Surface slope (degrees) round each cell, the steepest within the bit's
    radius (a contour touches a wall about R from its centre); outline cells count as steep."""
    from scipy.ndimage import maximum_filter, minimum_filter
    env = part.top if side == "top" else -part.bot
    e = np.where(np.isfinite(env), env, np.nan)
    gx, gy = np.gradient(np.nan_to_num(e, nan=-50.0), S.PX)
    sl = np.degrees(np.arctan(np.hypot(gx, gy)))
    sl = np.where(np.isfinite(e), sl, 90.0)
    k = 2 * int(RN.R / S.PX) + 1
    return maximum_filter(sl, size=k), minimum_filter(sl, size=k)


def sample(part, side, arr, xy):
    m = np.array([to_model_xy(side, x, y) for x, y in xy])
    ii = np.floor(m[:, 0] / S.PX - part.i0).astype(int).clip(0, arr.shape[0] - 1)
    jj = np.floor(m[:, 1] / S.PX - part.j0).astype(int).clip(0, arr.shape[1] - 1)
    return arr[ii, jj]


def thin_row(Q, tol=0.005):
    """Douglas-Peucker in 3D: no straight move between kept points strays more
    than tol from the dropped ones (a chord across a convex face would dip into it)."""
    n = len(Q)
    if n < 3:
        return Q
    keep = np.zeros(n, bool); keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        A, B = Q[a], Q[b]; AB = B - A; L2 = AB @ AB
        P = Q[a + 1:b] - A
        t = np.clip(P @ AB / L2, 0, 1) if L2 > 1e-12 else np.zeros(len(P))
        d = np.linalg.norm(P - np.outer(t, AB), axis=1)
        m = int(np.argmax(d))
        if d[m] > tol:
            keep[a + 1 + m] = True; stack += [(a, a + 1 + m), (a + 1 + m, b)]
    return Q[keep]


def stretches(flag, closed=True):
    """Index runs where flag is set (on a closed loop the run may wrap)."""
    n = len(flag)
    if flag.all():
        return [list(range(n)) + ([0] if closed else [])]
    runs = []; cur = []
    start = int(np.argmin(flag)) if closed else 0
    for m in range(n):
        k = (start + m) % n if closed else m
        if flag[k]:
            cur.append(k)
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    return runs


def climb_xy(part, side, P, z):
    """Model-frame orientation with the part on the right, then the machine frame
    (the bottom's mirror reverses it, as ring_nc.loop_code does)."""
    m = np.array([to_model_xy(side, x, y) for x, y in P])
    zl = z + S.T if side == "top" else -z
    f = part.dist(part.forbidden(side, zl, 0.0, own=True))
    g = (m / S.PX - np.array([part.i0 + 0.5, part.j0 + 0.5]))
    votes = 0
    for k in range(0, len(g) - 1, max(1, len(g) // 24)):
        t = g[k + 1] - g[k]; n = np.hypot(*t)
        if n < 1e-9:
            continue
        r = np.array([t[1], -t[0]]) / n; c = (g[k] + g[k + 1]) / 2
        votes += 1 if RN.bilinear(f, *(c + 2.0 * r)) < RN.bilinear(f, *(c - 2.0 * r)) else -1
    if votes < 0:
        P = P[::-1]
    return P[::-1] if side != "top" else P


def section(part, side, result):
    """G-code for one part's 3D finishing on one side, from OpenCAMLib's result."""
    out = ["", "(3D finish - %s - OpenCAMLib: contours every %g, then rows %g apart)" % (part.name, DZ, ROW), "G0 Z%.1f" % RN.SAFE, "S%d M3" % RN.S_FINISH]
    levels = result["waterline"]
    steep_max, shallow_min = slope_map(part, side)
    res = [[resample(np.array(lp)) for lp in lv["loops"] if len(lp) > 3] for lv in levels]
    contours, rows = [], []
    for k, lv in enumerate(levels):
        z = lv["z"]
        nxt = np.vstack(res[k + 1]) if k + 1 < len(levels) and res[k + 1] else None
        tree = cKDTree(nxt) if nxt is not None else None
        for P in res[k]:
            ins = inside(part, side, P) & (sample(part, side, steep_max, P) > STEEP)
            if not ins.any():
                continue
            changed = np.ones(len(P), bool) if tree is None else tree.query(P)[0] > SAME
            want = ins & changed
            if not want.any():
                continue
            # run on EXTEND either side, but only through points inside the outline
            ext = want.copy(); k_ext = int(EXTEND / 0.1)
            idx = np.nonzero(want)[0]
            for d in range(1, k_ext + 1):
                ext[(idx + d) % len(P)] = True; ext[(idx - d) % len(P)] = True
            ext &= ins
            for run in stretches(ext):
                Q = climb_xy(part, side, P[run], z)
                Q = RN.simplify_open(Q, 0.01)
                if len(Q) < 2:
                    continue
                contours.append(dict(P=Q, z=z, closed=bool(len(run) > 2 and run[0] == run[-1]), rev=False, level=True))
    flip = False
    for row in result["raster"]:
        R = np.array(row)
        if not len(R):
            continue
        ins = inside(part, side, R[:, :2]) & (R[:, 2] > -DEEPEST - 0.01) & (sample(part, side, shallow_min, R[:, :2]) < SHALLOW)
        for run in stretches(ins, closed=False):
            Q = R[run]
            if flip:
                Q = Q[::-1]
            if len(Q) < 2:
                continue
            rows.append(dict(P=thin_row(Q), z=None, closed=False, rev=True, level=False))
        flip = not flip
    if ORDER:      # nearest pass next, walls top-down a stack at a time (README, "Ordering and linking the 3D finish")
        cs = LO.order(contours, (0.0, 0.0, RN.LINK), OVERLAP)
        end = cs[-1][1][-1] if cs else (0.0, 0.0)
        rs = LO.order(rows, (end[0], end[1], contours[cs[-1][0]]["z"] if cs else RN.LINK), OVERLAP)
        seq = [(contours[i], P) for i, P in cs] + [(rows[i], P) for i, P in rs]
    else:
        seq = [(s, s["P"]) for s in contours + rows]
    for s, Q in seq:
        if s["z"] is not None:
            out += ["G0 Z%.1f" % RN.LINK, "G0 X%.3f Y%.3f" % tuple(Q[0]), "G0 Z%.3f" % s["z"],
                    "G1 X%.3f Y%.3f F%d" % (Q[1][0], Q[1][1], F)]
            out += ["G1 X%.3f Y%.3f" % tuple(q) for q in Q[2:]]
        else:
            out += ["G0 Z%.1f" % RN.LINK, "G0 X%.3f Y%.3f" % (Q[0][0], Q[0][1]), "G0 Z%.3f" % Q[0][2],
                    "G1 X%.3f Y%.3f Z%.3f F%d" % (Q[1][0], Q[1][1], Q[1][2], F)]
            out += ["G1 X%.3f Y%.3f Z%.3f" % tuple(q) for q in Q[2:]]
        out.append("G0 Z%.1f" % RN.LINK)
    out.append("G0 Z%.1f" % RN.SAFE)
    return out


def sections(parts, side):
    """{part name: lines} for every part on one side, OpenCAMLib run for all at once."""
    jobs = {p.name: job_for(p, side) for p in parts}
    run_jobs(list(jobs.values()))
    return {p.name: section(p, side, json.load(open(jobs[p.name][1]))) for p in parts}


# ---------------------------------------------------------------- what the flat bit cannot reach: T3, 90 degrees

CONE_T, CONE_HALF, CONE_ROW, CONE_STEP, F_CONE, S_CONE = 3, 45.0, 0.25, 0.15, 1200, 12000   # finishing at full feed (Kai, 2026-12-04)
CONE_GAIN = 0.1             # the rest bit goes only where its tip is this far under the surface the flat bit left
REST_T = 3                  # the rest bit: 3 = the 90 deg chamfer, 14 = the tapered ball nose (aggressive())
REST = {3: dict(cutter=dict(type="cone", half_angle_deg=CONE_HALF), length=10.0, row=0.25, F=1200, S=12000),
        14: dict(cutter=dict(type="ballcone", ball_dia=1.0, half_angle_deg=4.147), length=20.0, row=0.3, F=1200, S=12000)}
REST_MIN = 0.3              # mm left over a part surface before T3 goes back over it


def left_over(part, side, surf):
    """Wood left over this part's surface, mm, in the part's window (model cells)."""
    a0, b0 = max(part.i0, 0), max(part.j0, 0)
    a1, b1 = min(part.i1, surf.shape[0]), min(part.j1, surf.shape[1])
    s = np.full(part.top.shape, np.nan)
    s[a0 - part.i0:a1 - part.i0, b0 - part.j0:b1 - part.j0] = surf[a0:a1, b0:b1]
    with np.errstate(invalid="ignore"):
        if side == "top":
            return np.where(part.sil, (S.T + s) - part.top, np.nan)
        return np.where(part.sil, s + part.bot, np.nan)


def cone_rest(parts, side, surf):
    """{part name: lines} for T3 rows 0.15 apart over the patches where more than
    REST_MIN is left after the flat finishing (V-grooves and the like)."""
    from scipy.ndimage import binary_dilation, label
    jobs = {}; masks = {}
    for p in parts:
        left = left_over(p, side, surf)
        left = np.where(p.sil_filled, np.nan_to_num(left, nan=0.0), np.nan)
        m = np.nan_to_num(left) > REST_MIN
        lab, n = label(m)
        keep = np.zeros_like(m)
        for k in range(1, n + 1):
            c = lab == k
            if c.sum() * S.PX * S.PX >= 0.5:
                keep |= c
        if not keep.any():
            continue
        mask = binary_dilation(keep, iterations=int(0.8 / S.PX)) & p.sil_filled
        I, J = np.nonzero(mask)
        x0, x1 = (I.min() + p.i0) * S.PX, (I.max() + p.i0 + 1) * S.PX
        y0, y1 = (J.min() + p.j0) * S.PX, (J.max() + p.j0 + 1) * S.PX
        rows = []
        for y in np.arange(y0, y1 + 1e-9, REST[REST_T]["row"] if REST_T != 3 else CONE_ROW):
            row = []
            for x in np.arange(x0, x1 + 1e-9, CONE_STEP):
                i, j = int(x / S.PX) - p.i0, int(y / S.PX) - p.j0
                if 0 <= i < mask.shape[0] and 0 <= j < mask.shape[1] and mask[i, j]:
                    row.append(machine(side, x, y, 0.0)[:2])
                elif row:
                    rows.append(row); row = []
            if row:
                rows.append(row)
        data, _ = machine_stl(p.name, side)
        key = hashlib.sha1(data + json.dumps([rows, side, "cone", REST_T]).encode()).hexdigest()[:16]
        stl = os.path.join(CACHE, "%s_%s_cone_%s.stl" % (p.name, side, key))
        out = os.path.join(CACHE, "%s_%s_cone_%s.json" % (p.name, side, key))
        os.makedirs(CACHE, exist_ok=True)
        if not os.path.exists(stl):
            open(stl, "wb").write(data)
        pts = [list(map(float, q)) for r in rows for q in r]
        jobs[p.name] = (dict(stl=stl, dia=3.175, length=REST[REST_T]["length"], cutter=REST[REST_T]["cutter"],
                             points=pts, zmin=-DEEPEST - 0.5), out)
        masks[p.name] = [len(r) for r in rows]
    run_jobs(list(jobs.values()))
    res = {}
    for name, (job, out) in jobs.items():
        pts = json.load(open(out))["points"]
        lines = ["", "(Rest - %s - T%d rows %g apart where the flat bit left more than %g)" % (name, REST_T, REST[REST_T]["row"] if REST_T != 3 else CONE_ROW, REST_MIN), "G0 Z%.1f" % RN.SAFE]
        F_CONE_ = REST[REST_T]["F"] if REST_T != 3 else F_CONE
        k = 0; rows = []
        for n in masks[name]:
            R_ = np.array(pts[k:k + n]); k += n
            # only where the cone actually takes something off what the flat bit left
            m = np.array([to_model_xy(side, x, y) for x, y in R_[:, :2]])
            ii = np.floor(m[:, 0] / S.PX).astype(int).clip(0, surf.shape[0] - 1)
            jj = np.floor(m[:, 1] / S.PX).astype(int).clip(0, surf.shape[1] - 1)
            gain = surf[ii, jj] - R_[:, 2]
            for run in stretches(gain > CONE_GAIN, closed=False):
                if len(run) >= 2:
                    rows.append(R_[run])
        # zigzag: each row joins the nearest unused row end within 0.6, stepping over just above the surface
        used = [False] * len(rows); pos = None
        while not all(used):
            if pos is None:
                i = next(i for i, u in enumerate(used) if not u); Q = rows[i]
            else:
                cands = [(min(np.hypot(*(r[0][:2] - pos)), np.hypot(*(r[-1][:2] - pos))), i) for i, r in enumerate(rows) if not used[i]]
                d, i = min(cands); Q = rows[i]
                if np.hypot(*(Q[-1][:2] - pos)) < np.hypot(*(Q[0][:2] - pos)):
                    Q = Q[::-1]
                if d > 0.6:
                    lines.append("G0 Z%.1f" % RN.LINK); pos = None
            used[i] = True
            if pos is None:
                # rapid to 0.3 over the wood left at the row start (relink lowers the hop), then the tip in at F200
                mq = to_model_xy(side, Q[0][0], Q[0][1]); ci, cj = int(mq[0] / S.PX), int(mq[1] / S.PX)
                wood = float(surf[max(ci - 3, 0):ci + 4, max(cj - 3, 0):cj + 4].max())    # what is left within 0.3 of the tip
                lines += ["G0 X%.3f Y%.3f" % (Q[0][0], Q[0][1]), "G0 Z%.3f" % (max(Q[0][2], wood) + 0.3), "G1 Z%.3f F%d" % (Q[0][2], 200)]
            else:
                hop = max(last_z, Q[0][2]) + 0.1
                lines += ["G1 Z%.3f F%d" % (hop, F_CONE_), "G1 X%.3f Y%.3f" % (Q[0][0], Q[0][1]), "G1 Z%.3f" % Q[0][2]]
            lines += ["G1 X%.3f Y%.3f Z%.3f F%d" % (Q[1][0], Q[1][1], Q[1][2], F_CONE_)] if len(Q) > 1 else []
            lines += ["G1 X%.3f Y%.3f Z%.3f" % tuple(q) for q in Q[2:]]
            pos = Q[-1][:2]; last_z = Q[-1][2]
        lines.append("G0 Z%.1f" % RN.LINK)
        lines.append("G0 Z%.1f" % RN.SAFE)
        res[name] = lines
    return res


def aggressive():
    """One coarser surface pass (ring_nc.aggressive(), README.md "Aggressive profile")."""
    global DZ, ROW, CONE_GAIN, REST_T
    DZ, ROW, CONE_GAIN, REST_T = 0.4, 0.8, 0.3, 14     # Kai: "use the bull nose bit" for the rest (T14)
