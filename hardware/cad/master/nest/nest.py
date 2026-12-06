#!/usr/bin/env python3
"""
How much oak the Tarot Crown's wooden parts take, and whether they nest on one block.

    ~/.local/share/crown-cad/bin/python -I -B hardware/cad/master/nest/nest.py

Reads every wooden part from its own source file (the master's bodies from the
Fusion export copied into src/, the pendant's STEP, the headband's STLs and its
cover_axes()), measures it along its milling axis, nests the silhouettes on each
block option and writes, beside this file:

    nest.json         every number, placement and polygon
    nest_layout.png   one panel per layout, to scale
    nest_parts.png    every part's silhouette on a 10 mm grid

What it answers, the assumptions (gap, margins, bracket, grain, travel) and the
run order are in README.md beside this file. Writes nothing anywhere else.
"""
import hashlib
import json
import math
import os
import struct
import sys
import time

sys.dont_write_bytecode = True      # importing headband.py must not drop a .pyc in its folder

import numpy as np
from scipy import ndimage
from scipy import fft as sfft
from scipy.spatial import ConvexHull

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MECH = os.path.join(GIZMO, "mechanical")
FUSION_PARTS = os.path.join(HERE, "src")    # the master's wooden bodies as exported from Fusion; README, "Sources"
PENDANT_STEP = os.path.join(MECH, "pendant", "step", "pendant_front_machinable.step")
PENDANT_JSON = os.path.join(MECH, "pendant", "step", "pendant_front_machinable.json")
HB_DIR = os.path.join(MECH, "headband")
HB_STL = os.path.join(HB_DIR, "stl")
TOOLS_JSON = os.path.join(GIZMO, "cnc", "Carvera Z1.json")

# ---------------------------------------------------------------------------
# numbers (README.md, "Assumptions", says where each comes from)
# ---------------------------------------------------------------------------
PX = 0.1                 # measuring raster, mm per pixel
SEARCH = 0.5             # nesting search raster, mm per cell (placements are re-checked at PX)
GAP = 6.5                # least wood between two parts' silhouettes
MARGIN = 6.5             # least wood between a silhouette and the block's edge
EDGE_SKIP = 0.3          # cells this close to an outline are left out of the deepest-cut figures
BLOCK_T = 20.2           # Kai's oak, average of 20.0 to 20.3
STICK_OUT = 20.0         # every 1/8 in bit, held by its collar (pendant README)
COLLET_CLEAR = 2.0       # least gap under the collet (pendant nc_check.py)
BAND = 5.0               # the band cleared round a part (pendant and front plans)
DRILLED = 6.0            # through holes up to this size are opened from one side; bigger ones are pocketed from both
TAPE_PAST = 0.3          # through cuts go this far into the tape
TRAVEL = 200.0           # Z1 X and Y travel
TRAVEL_SLACK = 25.0      # travel kept back for where the block sits (pendant nc_check.py)
FACE_OVER_X = 2.78       # facing: cutter centre past each long edge (pendant_1_front.cnc: X -2.78 .. 92.68)
FACE_Y_LESS = 2.33       # facing: Y travel = block length less this (Y 0.80 .. L-1.53)
KAI_W, KAI_L = 89.9, 198.0
PENDANT_LEN, SAW_KERF = 142.0, 3.0
FRONT_END_ROOM = 8.0     # front-milling.md: 104.3 plus about 8 a side -> at least 120
GRAIN_STEPS = (-10, -5, 0, 5, 10)   # grain-bound parts: these, and the same about 180
FREE_STEP = 15           # free parts: every 15 deg
SEED = 7
N_ORDERS = 16            # greedy orders tried per layout


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------------------
# loading
# ---------------------------------------------------------------------------
def load_stl(path):
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:5] == b"solid" and b"facet" in data[:400]:
        vs = [[float(t) for t in ln.split()[1:4]] for ln in data.decode("ascii", "ignore").splitlines()
              if ln.strip().startswith("vertex")]
        return np.array(vs, float).reshape(-1, 3, 3)
    n = struct.unpack("<I", data[80:84])[0]
    rec = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    return np.frombuffer(data[84:84 + 50 * n], dtype=rec)["v"].astype(float)


def load_step(path):
    from build123d import import_step
    shape = import_step(path)
    verts, faces = shape.tessellate(0.01, 0.1)
    v = np.array([[p.X, p.Y, p.Z] for p in verts])
    return v[np.array(faces)], float(shape.volume)


def signed_volume(t):
    return float(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6.0)


def band_cover_axes():
    """(e, d) per band cover from headband.cover_axes(); main() there is guarded."""
    sys.path.insert(0, HB_DIR)
    import headband as hb
    out = {}
    for keep, suffix in ((True, ""), (False, "_short")):
        for t0, t1, _ts, nm, _mir, _ends in hb.wood_covers(keep, with_ends=True):
            if suffix and nm == "keystone":
                continue
            e, d = hb.cover_axes(t0, t1)
            out[nm + suffix] = dict(t0=t0, t1=t1, e=e, d=d)
    out["_lift"] = hb.WOOD_ARC_LIFT
    return out


def frame(y_axis, z_axis):
    """Rows x', y', z' of a right-handed frame: z' the milling axis (setup 1 up),
    y' the direction that lies along the block's length (the grain) at 0 deg."""
    z = np.asarray(z_axis, float)
    z /= np.linalg.norm(z)
    y = np.asarray(y_axis, float)
    y = y - z * y.dot(z)
    y /= np.linalg.norm(y)
    return np.array([np.cross(y, z), y, z])


# ---------------------------------------------------------------------------
# the parts
# ---------------------------------------------------------------------------
def part_list():
    """Every wooden part: where it comes from, its milling frame and how it may turn."""
    ax = band_cover_axes()
    P = []

    def add(key, label, group, src, R, grain, setup1, note, count=1, provisional=False):
        P.append(dict(key=key, label=label, group=group, src=src, R=np.asarray(R, float), grain=grain,
                      setup1=setup1, note=note, count=count, provisional=provisional,
                      round=key.startswith(("led_cover", "pad_cap"))))

    add("pendant", "pendant front shell", "current", ("step", PENDANT_STEP),
        frame((0, 1, 0), (0, 0, 1)), "along",
        "front up", "pendant README: program 1 cuts the front, program 2 the back and frees it")
    add("eye_front", "eye's wooden front", "current",
        ("stl", os.path.join(FUSION_PARTS, "eye_front__PROPOSAL__1__front__proposal__wood_.stl")),
        frame((1, 0, 0), (0, 0, -1)), "along",
        "back up", "front-milling.md section 3: back first, front last; grain up the module (native x)")
    for s in ("L", "R"):
        add("hub_cover_" + s, "hub cover " + s, "current",
            ("stl", os.path.join(FUSION_PARTS, "hub_cover_%s_1__hub_cover_%s__wood_.stl" % (s, s))),
            frame((1, 0, 0), (0, -1, 0)), "along",
            "back up", "milled along the eye's native z (band y, EYE_TILT 0); seat, hood pocket and slot on the back")
    for c in ("gray", "green", "pink", "yellow"):
        add("led_cover_" + c, "LED cover " + c, "current",
            ("stl", os.path.join(FUSION_PARTS, "stone_%s_1__led_cover__wood__provisional_.stl" % c)),
            frame((0, 1, 0), (0, 0, -1)), "free",
            "back up", "provisional stand-in (master handoff); its own z is the axis", provisional=True)
    for nm in ("plate1", "plate2"):
        for s in ("R", "L"):
            e, d = ax[nm]["e"], ax[nm]["d"]
            if s == "L":
                e, d = (-e[0], e[1]), (-d[0], d[1])
            add("%s_%s" % (nm, s), "band cover %s %s" % (nm, s), "current",
                ("stl", os.path.join(HB_STL, "wood_%s_%s.stl" % (nm, s))),
                frame((e[0], e[1], 0), (-d[0], -d[1], 0)), "along",
                "inside up", "headband.py cover_axes(%.2f, %.2f): d (%.4f, %.4f)" % (ax[nm]["t0"], ax[nm]["t1"], d[0], d[1]))
    e, d = ax["keystone"]["e"], ax["keystone"]["d"]
    add("keystone", "band cover keystone", "optional", ("stl", os.path.join(HB_STL, "wood_keystone.stl")),
        frame((e[0], e[1], 0), (-d[0], -d[1], 0)), "along", "inside up",
        "hidden in the master, replaced by the printed eye_saddle")
    for s in ("R", "L"):
        e, d = ax["plate1_short"]["e"], ax["plate1_short"]["d"]
        if s == "L":
            e, d = (-e[0], e[1]), (-d[0], d[1])
        add("plate1_short_" + s, "band cover plate1_short " + s, "optional",
            ("stl", os.path.join(HB_STL, "wood_plate1_short_%s.stl" % s)),
            frame((e[0], e[1], 0), (-d[0], -d[1], 0)), "along", "inside up", "only for the short band")
    add("pad_cap", "pad cap 4.3", "optional", ("stl", os.path.join(HB_STL, "pad_cap.stl")),
        frame((0, 1, 0), (0, 0, 1)), "free", "outer up",
        "alternative to the band covers on the same bosses, never with them; six of these", count=6)
    add("pad_cap_centre", "pad cap 5.3 (centre)", "optional", ("stl", os.path.join(HB_STL, "pad_cap_centre.stl")),
        frame((0, 1, 0), (0, 0, 1)), "free", "outer up", "alternative to the keystone at the fixed centre station")
    return P, ax


# ---------------------------------------------------------------------------
# raster: silhouette, top and bottom surfaces, hidden faces, along z'
# ---------------------------------------------------------------------------
def rasterise(tris, px=PX, steep=math.sin(math.radians(2.0)), pad=4):
    """tris (N,3,3) in the milling frame. Returns a dict of maps on a grid whose
    pixel (i, j) has its centre at (x0 + (j + .5) px, y0 + (i + .5) px)."""
    lo = tris.reshape(-1, 3).min(0)
    hi = tris.reshape(-1, 3).max(0)
    x0, y0 = lo[0] - pad * px, lo[1] - pad * px
    W = int(math.ceil((hi[0] - x0) / px)) + pad
    H = int(math.ceil((hi[1] - y0) / px)) + pad
    top = np.full(H * W, -np.inf)
    bot = np.full(H * W, np.inf)
    up_min = np.full(H * W, np.inf)      # lowest strictly-covering, non-steep, up-facing sample
    dn_max = np.full(H * W, -np.inf)     # highest strictly-covering, non-steep, down-facing sample
    p = tris[:, :, :2]
    z = tris[:, :, 2]
    cr = (p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0])
    n3 = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    nz = n3[:, 2] / np.maximum(np.linalg.norm(n3, axis=1), 1e-30)
    keep = np.abs(cr) > 1e-12
    p, z, cr, nz = p[keep], z[keep], cr[keep], nz[keep]
    j0 = np.ceil((p[:, :, 0].min(1) - x0) / px - 0.5).astype(int)
    j1 = np.floor((p[:, :, 0].max(1) - x0) / px - 0.5).astype(int)
    i0 = np.ceil((p[:, :, 1].min(1) - y0) / px - 0.5).astype(int)
    i1 = np.floor((p[:, :, 1].max(1) - y0) / px - 0.5).astype(int)
    span = np.maximum(j1 - j0 + 1, i1 - i0 + 1)
    has = (j1 >= j0) & (i1 >= i0)
    for s_lo, s_hi in ((1, 4), (5, 8), (9, 16), (17, 32), (33, 64), (65, 10 ** 9)):
        sel = np.nonzero(has & (span >= s_lo) & (span <= s_hi))[0]
        if not len(sel):
            continue
        chunks = [sel] if s_hi <= 64 else [[k] for k in sel]
        if s_hi <= 64:
            per = max(1, int(4e6 // (s_hi * s_hi)))
            chunks = [sel[a:a + per] for a in range(0, len(sel), per)]
        for ch in chunks:
            ch = np.asarray(ch)
            s = s_hi if s_hi <= 64 else int(span[ch[0]])
            jj = j0[ch][:, None, None] + np.arange(s)[None, None, :]
            ii = i0[ch][:, None, None] + np.arange(s)[None, :, None]
            cx = x0 + (jj + 0.5) * px
            cy = y0 + (ii + 0.5) * px
            a, b, c = p[ch, 0][:, :, None, None], p[ch, 1][:, :, None, None], p[ch, 2][:, :, None, None]
            area = cr[ch][:, None, None]
            w0 = ((b[:, 0] - cx) * (c[:, 1] - cy) - (c[:, 0] - cx) * (b[:, 1] - cy)) / area
            w1 = ((c[:, 0] - cx) * (a[:, 1] - cy) - (a[:, 0] - cx) * (c[:, 1] - cy)) / area
            w2 = 1.0 - w0 - w1
            inbox = (jj <= j1[ch][:, None, None]) & (ii <= i1[ch][:, None, None]) & (jj < W) & (ii < H)
            eps = 1e-9
            inc = inbox & (w0 >= -eps) & (w1 >= -eps) & (w2 >= -eps)
            strict = inbox & (w0 > 1e-6) & (w1 > 1e-6) & (w2 > 1e-6)
            zz = w0 * z[ch, 0][:, None, None] + w1 * z[ch, 1][:, None, None] + w2 * z[ch, 2][:, None, None]
            flat = (ii * W + jj)
            m = inc
            np.maximum.at(top, flat[m], zz[m])
            np.minimum.at(bot, flat[m], zz[m])
            upm = strict & ((cr[ch] > 0) & (np.abs(nz[ch]) > steep))[:, None, None]
            np.minimum.at(up_min, flat[upm], zz[upm])
            dnm = strict & ((cr[ch] < 0) & (np.abs(nz[ch]) > steep))[:, None, None]
            np.maximum.at(dn_max, flat[dnm], zz[dnm])
    top, bot = top.reshape(H, W), bot.reshape(H, W)
    up_min, dn_max = up_min.reshape(H, W), dn_max.reshape(H, W)
    cover = np.isfinite(top)
    return dict(x0=x0, y0=y0, px=px, H=H, W=W, cover=cover, top=top, bot=bot, up_min=up_min, dn_max=dn_max,
                zmin=float(lo[2]), zmax=float(hi[2]))


def hidden_area(r, tol=0.05):
    """Area seen from neither +z' nor -z' (an undercut for a two-sided job), mm^2,
    leaving out cells within EDGE_SKIP of an outline and lone cells."""
    cov = r["cover"]
    inner = ndimage.distance_transform_edt(cov) * r["px"] > EDGE_SKIP
    hid = inner & ((np.isfinite(r["up_min"]) & (r["up_min"] < r["top"] - tol)) |
                   (np.isfinite(r["dn_max"]) & (r["dn_max"] > r["bot"] + tol)))
    hid = ndimage.binary_opening(hid, structure=np.ones((2, 2)))
    return float(hid.sum() * r["px"] ** 2), hid


# ---------------------------------------------------------------------------
# outlines
# ---------------------------------------------------------------------------
_MS = {1: (("L", "B"),), 2: (("B", "R"),), 3: (("L", "R"),), 4: (("T", "R"),), 5: (("L", "T"), ("R", "B")),
       6: (("T", "B"),), 7: (("L", "T"),), 8: (("L", "T"),), 9: (("T", "B"),), 10: (("T", "R"), ("L", "B")),
       11: (("T", "R"),), 12: (("L", "R"),), 13: (("R", "B"),), 14: (("L", "B"),)}


def trace(mask, x0, y0, px):
    """Marching squares at 0.5 on a binary mask: closed loops in mm, largest first."""
    m = np.pad(mask.astype(np.uint8), 1)
    a, b, c, d = m[:-1, :-1], m[:-1, 1:], m[1:, 1:], m[1:, :-1]
    case = 8 * a + 4 * b + 2 * c + d
    adj = {}
    for i, j in zip(*np.nonzero((case > 0) & (case < 15))):
        pts = dict(T=(2 * i, 2 * j + 1), R=(2 * i + 1, 2 * j + 2), B=(2 * i + 2, 2 * j + 1), L=(2 * i + 1, 2 * j))
        for u, v in _MS[int(case[i, j])]:
            adj.setdefault(pts[u], []).append(pts[v])
            adj.setdefault(pts[v], []).append(pts[u])
    loops, seen = [], set()
    for start in adj:
        if start in seen:
            continue
        loop, prev, cur = [start], None, start
        seen.add(start)
        while True:
            nxt = [q for q in adj[cur] if q != prev]
            nxt = nxt[0] if nxt else adj[cur][0]
            if nxt == start:
                break
            if nxt in seen:
                break
            loop.append(nxt)
            seen.add(nxt)
            prev, cur = cur, nxt
        arr = np.array(loop, float)
        # padded index -> mask index -> mm (pixel centre of mask (i, j) is index 2i+2 in doubled padded units)
        xy = np.c_[x0 + ((arr[:, 1] - 2) / 2.0 + 0.5) * px, y0 + ((arr[:, 0] - 2) / 2.0 + 0.5) * px]
        loops.append(xy)
    loops.sort(key=lambda q: -abs(poly_area(q)))
    return loops


def poly_area(q):
    x, y = q[:, 0], q[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def rdp(q, tol):
    """Douglas-Peucker on a closed loop."""
    if len(q) < 8:
        return q
    i0 = 0
    i1 = int(np.argmax(((q - q[0]) ** 2).sum(1)))

    def simp(pts):
        keep = np.zeros(len(pts), bool)
        keep[0] = keep[-1] = True
        stack = [(0, len(pts) - 1)]
        while stack:
            s, e = stack.pop()
            if e <= s + 1:
                continue
            a, b = pts[s], pts[e]
            ab = b - a
            L = math.hypot(*ab)
            seg = pts[s + 1:e]
            if L < 1e-12:
                dist = np.hypot(*(seg - a).T)
            else:
                dist = np.abs(ab[0] * (seg[:, 1] - a[1]) - ab[1] * (seg[:, 0] - a[0])) / L
            k = int(np.argmax(dist))
            if dist[k] > tol:
                keep[s + 1 + k] = True
                stack += [(s, s + 1 + k), (s + 1 + k, e)]
        return pts[keep]

    first = simp(q[i0:i1 + 1])
    second = simp(np.vstack([q[i1:], q[:1]]))
    return np.vstack([first[:-1], second[:-1]])


def min_area_rect(pts):
    hull = pts[ConvexHull(pts).vertices]
    best = None
    for k in range(len(hull)):
        e = hull[(k + 1) % len(hull)] - hull[k]
        ang = math.atan2(e[1], e[0])
        c, s = math.cos(-ang), math.sin(-ang)
        rx = hull[:, 0] * c - hull[:, 1] * s
        ry = hull[:, 0] * s + hull[:, 1] * c
        w, h = rx.max() - rx.min(), ry.max() - ry.min()
        if best is None or w * h < best[0] - 1e-9:
            best = (w * h, w, h, math.degrees(ang))
    area, w, h, ang = best
    return dict(w=round(min(w, h), 2), l=round(max(w, h), 2), area=round(area, 1),
                angle_deg=round(((ang if w >= h else ang + 90.0) + 90) % 180 - 90, 2))


# ---------------------------------------------------------------------------
# measuring one part
# ---------------------------------------------------------------------------
def measure(part):
    kind, path = part["src"]
    if kind == "step":
        tris, cad_vol = load_step(path)
    else:
        tris, cad_vol = load_stl(path), None
    src_vol = signed_volume(tris)
    if src_vol < 0:
        tris = tris[:, ::-1]
    t = tris @ part["R"].T
    # the part's own 2D origin: the middle of its silhouette's box at 0 deg
    lo, hi = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
    t = t - np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
    r = rasterise(t)
    cov = r["cover"]
    filled = ndimage.binary_fill_holes(cov)
    holes = filled & ~cov
    lab, nh = ndimage.label(holes)
    px2 = r["px"] ** 2
    dist_in = ndimage.distance_transform_edt(cov) * r["px"]
    inner = cov & (dist_in > EDGE_SKIP)
    T = r["zmax"] - r["zmin"]
    d1 = float((r["zmax"] - r["top"][inner]).max())       # deepest from the setup-1 face (z' up)
    d2 = float((r["bot"][inner] - r["zmin"]).max())       # deepest from the setup-2 face
    # through holes: length of wood each one passes, from the column round its rim
    hole_list = []
    for k in range(1, nh + 1):
        hk = lab == k
        a = float(hk.sum() * px2)
        if a < 0.5:
            continue
        rim = ndimage.binary_dilation(hk, iterations=3) & cov
        if not rim.any():
            continue
        ln = float((r["top"][rim] - r["bot"][rim]).max())
        cy, cx = ndimage.center_of_mass(hk)
        # how far a cutter goes to open it from each side: from that face to the far end of its wall
        hole_list.append(dict(area_mm2=round(a, 2), dia_equiv=round(2 * math.sqrt(a / math.pi), 2),
                              length=round(ln, 2), reach1=round(r["zmax"] - float(r["bot"][rim].min()), 2),
                              reach2=round(float(r["top"][rim].max()) - r["zmin"], 2),
                              at=(round(r["x0"] + (cx + .5) * PX, 2), round(r["y0"] + (cy + .5) * PX, 2))))
    hid_a, _hid = hidden_area(r)
    loops = trace(filled, r["x0"], r["y0"], r["px"])
    outer = rdp(loops[0], 0.03)
    hole_polys = [rdp(q, 0.03) for q in trace(holes, r["x0"], r["y0"], r["px"])] if nh else []
    hole_polys = [q for q in hole_polys if abs(poly_area(q)) >= 0.5]
    rect = min_area_rect(t[:, :, :2].reshape(-1, 2))
    # area grown by half the gap (what a part costs on a block) and by the cleared band
    grow = ndimage.distance_transform_edt(~np.pad(filled, 80)) * r["px"]
    a_half = float((grow <= GAP / 2).sum() * px2)
    a_band = float((grow <= BAND).sum() * px2)
    vol = signed_volume(t)
    res = dict(
        tris=t, raster=r, filled=filled, outer=outer, holes=hole_polys,
        area_outer=float(filled.sum() * px2), area_net=float(cov.sum() * px2),
        area_poly=abs(poly_area(outer)), rect=rect, thickness=T, deep1=d1, deep2=d2,
        hole_list=hole_list, hidden=hid_a, area_half_gap=a_half, area_band=a_band,
        volume=vol, cad_volume=cad_vol, n_tris=len(t),
        size=(float(hi[0] - lo[0]), float(hi[1] - lo[1])))
    return res


def depth_plan(m, a=None):
    """Where the part can sit in a BLOCK_T block so no side cuts deeper than the
    collet allows: a = wood over it in setup 1 (facing plus any local thinning),
    b = under it. Through holes are opened from whichever side is shallower."""
    reach = STICK_OUT - COLLET_CLEAR
    spare = BLOCK_T - m["thickness"]
    lo = max(0.0, spare - (reach - m["deep2"]))
    hi = min(spare, reach - m["deep1"])
    ok = lo <= hi + 1e-9
    if a is None and ok:
        a = min(max(spare / 2.0, lo), hi)
    out = dict(collet_reach=reach, spare=round(spare, 2), a_range=(round(lo, 2), round(hi, 2)), ok=bool(ok))
    if a is not None:
        b = spare - a
        holes = []
        for h in m["hole_list"]:
            if h["dia_equiv"] > DRILLED:
                continue
            c1, c2 = a + h["reach1"] + TAPE_PAST, b + h["reach2"] + TAPE_PAST
            holes.append((min(c1, c2), 1 if c1 <= c2 else 2))
        worst = max(holes) if holes else None
        out.update(a=round(a, 2), b=round(b, 2), cut1=round(a + m["deep1"], 2), cut2=round(b + m["deep2"], 2),
                   hole_cut=None if worst is None else round(worst[0], 2),
                   hole_side=None if worst is None else worst[1],
                   all_within_reach=bool(a + m["deep1"] <= reach + 1e-9 and b + m["deep2"] <= reach + 1e-9
                                         and (worst is None or worst[0] <= reach + 1e-9)))
    return out


# ---------------------------------------------------------------------------
# nesting
# ---------------------------------------------------------------------------
def rot(q, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.c_[q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c]


def angles_for(part, grain_axis, tilt=True):
    if part["round"]:
        return [0.0]
    base = 0.0 if grain_axis == "Y" else 90.0
    if part["grain"] == "along":
        steps = GRAIN_STEPS if tilt else (0,)
        return sorted({(base + b + a) % 360.0 for b in (0.0, 180.0) for a in steps})
    return [float(a) for a in range(0, 360, FREE_STEP)]


def draw_poly(q, x0, y0, w, h, px):
    """Fill polygon q (mm) on a w x h grid with pixel centres at x0 + (j + .5) px."""
    from PIL import Image, ImageDraw
    im = Image.new("1", (w, h), 0)
    pts = [((x - x0) / px - 0.5, (y - y0) / px - 0.5) for x, y in q]
    ImageDraw.Draw(im).polygon(pts, fill=1, outline=1)
    return np.array(im, bool)


def grown_mask(q, grow, s, px=PX):
    """Polygon q grown by `grow`, on the search grid, conservatively: any fine
    pixel of the grown shape in a search cell marks the cell. Returns the mask
    and its origin (a multiple of s) in the polygon's own coordinates."""
    k = int(round(s / px))
    lo = q.min(0) - grow - 2 * px
    hi = q.max(0) + grow + 2 * px
    ox, oy = math.floor(lo[0] / s) * s, math.floor(lo[1] / s) * s
    W = int(math.ceil((hi[0] - ox) / s)) * k
    H = int(math.ceil((hi[1] - oy) / s)) * k
    fine = draw_poly(q, ox, oy, W, H, px)
    if grow > 0:
        fine = ndimage.distance_transform_edt(~fine) * px <= grow + 1.5 * px
    coarse = fine.reshape(H // k, k, W // k, k).any(axis=(1, 3))
    return coarse, ox, oy


class Block:
    def __init__(self, name, W, L, grain="Y", margin=MARGIN, gap=GAP):
        self.name, self.W, self.L, self.grain = name, float(W), float(L), grain
        self.margin, self.gap = margin, gap
        self.inset = margin - gap / 2.0
        self.nx, self.ny = int(math.floor(self.W / SEARCH)), int(math.floor(self.L / SEARCH))
        occ = np.ones((self.ny, self.nx), np.float32)
        j = np.arange(self.nx)
        i = np.arange(self.ny)
        okx = (j * SEARCH >= self.inset - 1e-9) & ((j + 1) * SEARCH <= self.W - self.inset + 1e-9)
        oky = (i * SEARCH >= self.inset - 1e-9) & ((i + 1) * SEARCH <= self.L - self.inset + 1e-9)
        occ[np.ix_(oky, okx)] = 0.0
        self.occ0 = occ


class Nester:
    """Greedy bottom-left fill with FFT overlap tests on the search grid."""

    def __init__(self, parts, meas, gap=GAP):
        self.parts, self.meas, self.gap = parts, meas, gap
        self.cache = {}

    def masks(self, key, grain, tilt=True):
        ck = (key, grain, tilt)
        if ck not in self.cache:
            part = next(p for p in self.parts if p["key"] == key)
            out = []
            for a in angles_for(part, grain, tilt):
                q = rot(self.meas[key]["outer"], a)
                m, ox, oy = grown_mask(q, self.gap / 2.0, SEARCH)
                out.append(dict(angle=a, mask=m, ox=ox, oy=oy))
            self.cache[ck] = out
        return self.cache[ck]

    def run(self, block, items, fixed=(), order=None, crit="top", tilt=True):
        """items: part keys (repeats allowed). fixed: [(key, x, y, angle)] already
        on the block, which need not respect the margin. crit: which free spot a
        part takes - "top" the lowest top edge, "left" the leftmost column, then
        the lowest. Returns placements and the keys left over."""
        occ = block.occ0.copy()
        placed = []
        for key, x, y, a in fixed:
            occ = np.maximum(occ, self._stamp(block, key, x, y, a))
            placed.append(dict(key=key, x=x, y=y, angle=a, fixed=True))
        order = list(items) if order is None else [items[i] for i in order]
        spec = {}
        left = []
        for key in order:
            O = sfft.rfft2(occ)
            best = None
            for mm in self.masks(key, block.grain, tilt):
                mh, mw = mm["mask"].shape
                if mh > block.ny or mw > block.nx:
                    continue
                sk = (key, mm["angle"], tilt, block.ny, block.nx)
                if sk not in spec:
                    spec[sk] = np.conj(sfft.rfft2(mm["mask"].astype(np.float32), s=(block.ny, block.nx)))
                corr = sfft.irfft2(O * spec[sk], s=(block.ny, block.nx))[:block.ny - mh + 1, :block.nx - mw + 1]
                ok = corr < 0.5
                if not ok.any():
                    continue
                ii, jj = np.nonzero(ok)
                if crit == "left":
                    score = jj.astype(np.int64) * (block.ny + 1) + ii
                else:
                    score = (ii + mh).astype(np.int64) * (block.nx + 1) + jj
                k = int(np.argmin(score))
                cand = (int(score[k]), int(ii[k]), int(jj[k]), mm)
                if best is None or cand[0] < best[0]:
                    best = cand
            if best is None:
                left.append(key)
                continue
            _s, i0, j0, mm = best
            mh, mw = mm["mask"].shape
            occ[i0:i0 + mh, j0:j0 + mw] = np.maximum(occ[i0:i0 + mh, j0:j0 + mw], mm["mask"])
            placed.append(dict(key=key, x=j0 * SEARCH - mm["ox"], y=i0 * SEARCH - mm["oy"], angle=mm["angle"], fixed=False))
        return placed, left

    def _stamp(self, block, key, x, y, a):
        q = rot(self.meas[key]["outer"], a) + [x, y]
        k = int(round(SEARCH / PX))
        fine = draw_poly(q, 0.0, 0.0, block.nx * k, block.ny * k, PX)
        fine = ndimage.distance_transform_edt(~fine) * PX <= self.gap / 2.0 + 1.5 * PX
        return fine.reshape(block.ny, k, block.nx, k).any(axis=(1, 3)).astype(np.float32)


def placed_polys(placed, meas):
    out = []
    for p in placed:
        m = meas[p["key"]]
        tr = lambda q: rot(q, p["angle"]) + [p["x"], p["y"]]
        out.append(dict(outer=tr(m["outer"]), holes=[tr(h) for h in m["holes"]]))
    return out


def seg_dist(P, Q):
    """Least distance between two closed polylines (vertices to segments, both ways)."""
    def one(A, B):
        a, b = B, np.roll(B, -1, axis=0)
        ab = b - a
        L2 = np.maximum((ab ** 2).sum(1), 1e-18)
        t = np.clip(((A[:, None, :] - a[None]) * ab[None]).sum(2) / L2[None], 0, 1)
        d = A[:, None, :] - (a[None] + t[..., None] * ab[None])
        return float(np.sqrt((d ** 2).sum(2)).min())
    return min(one(P, Q), one(Q, P))


def verify(block, placed, meas):
    polys = placed_polys(placed, meas)
    gaps, edges = [], []
    for i in range(len(polys)):
        q = polys[i]["outer"]
        edges.append(float(min(q[:, 0].min(), block.W - q[:, 0].max(), q[:, 1].min(), block.L - q[:, 1].max())))
        for j in range(i + 1, len(polys)):
            r = polys[j]["outer"]
            far = max(GAP, block.gap) + 5
            if (q[:, 0].min() - r[:, 0].max() > far or r[:, 0].min() - q[:, 0].max() > far or
                    q[:, 1].min() - r[:, 1].max() > far or r[:, 1].min() - q[:, 1].max() > far):
                continue
            gaps.append(seg_dist(q, r))
    return (min(gaps) if gaps else None), (min(e for e, p in zip(edges, placed) if not p["fixed"]) if any(not p["fixed"] for p in placed) else None), polys


def best_of(nester, block, items, fixed=(), tries=N_ORDERS, objective="area"):
    """Several greedy orders; keep the one that places most area, then uses least length."""
    meas = nester.meas
    rng = np.random.default_rng(SEED)
    n = len(items)
    area = np.array([meas[k]["area_outer"] for k in items])
    longest = np.array([max(meas[k]["rect"]["l"], meas[k]["rect"]["w"]) for k in items])
    orders = [list(np.argsort(-area, kind="stable")), list(np.argsort(-longest, kind="stable")),
              list(np.lexsort((-area, -longest)))]
    while len(orders) < tries:
        o = list(np.argsort(-area, kind="stable"))
        # shuffle within a random window so big parts still tend to go first
        for k in range(n):
            j = min(n - 1, k + int(rng.integers(0, 4)))
            o[k], o[j] = o[j], o[k]
        orders.append(o)
    best = None
    for o in orders:
        for crit, tilt in (("top", False), ("left", False), ("top", True), ("left", True)):
            placed, left = nester.run(block, items, fixed, o, crit, tilt)
            got = sum(meas[p["key"]]["area_outer"] for p in placed if not p["fixed"])
            used = max((float((rot(meas[p["key"]]["outer"], p["angle"])[:, 1] + p["y"]).max()) for p in placed),
                       default=0.0)
            key = (-got, used) if objective == "area" else (len(left), used)
            if best is None or key < best[0]:
                best = (key, placed, left)
    return best[1], best[2]


# ---------------------------------------------------------------------------
# block options and layouts
# ---------------------------------------------------------------------------
def z1_max_block():
    """Largest block whose facing fits the Z1's travel with TRAVEL_SLACK kept back."""
    reach = TRAVEL - TRAVEL_SLACK
    return round(reach - 2 * FACE_OVER_X, 1), round(reach + FACE_Y_LESS, 1)


def front_fixed(block, meas):
    """On a block too narrow for the front with the usual margin, it goes where
    front-milling.md puts it: centred across, FRONT_END_ROOM in from the front end."""
    m = meas["eye_front"]
    w, l = m["size"]
    if block.W >= w + 2 * MARGIN or block.L < l + 2 * FRONT_END_ROOM or block.W < w:
        return None
    return ("eye_front", block.W / 2.0, FRONT_END_ROOM + l / 2.0, 0.0)


def fill_bins(nester, W, L, grain, items, tries, name, margin=MARGIN):
    """As few W x L blocks as possible, each filled greedily from what is left,
    then the last block's parts are offered to the earlier ones again."""
    rest, blocks = list(items), []
    mk = lambda k: Block("%s %d" % (name, k), W, L, grain, margin, nester.gap)
    while rest:
        b = mk(len(blocks) + 1)
        fixed = []
        if "eye_front" in rest:
            ff = front_fixed(b, nester.meas)
            if ff:
                fixed = [ff]
                rest.remove("eye_front")
        placed, left = best_of(nester, b, rest, fixed, tries)
        if not any(not p["fixed"] for p in placed) and not fixed:
            return blocks, rest
        blocks.append((b, placed))
        rest = left
    # repack: can the last block's parts go into an earlier block, or the last two into one?
    changed = True
    while changed and len(blocks) > 1:
        changed = False
        last_b, last_p = blocks[-1]
        movers = [p["key"] for p in last_p if not p["fixed"]]
        if any(p["fixed"] for p in last_p):
            break
        for i in range(len(blocks) - 2, -1, -1):
            b, pl = blocks[i]
            fixed = [(p["key"], p["x"], p["y"], p["angle"]) for p in pl if p["fixed"]]
            its = [p["key"] for p in pl if not p["fixed"]] + movers
            placed, left = best_of(nester, b, its, fixed, 2 * tries, objective="count")
            if not left:
                blocks[i] = (b, placed)
                blocks.pop()
                changed = True
                break
    return blocks, []


def strip(nester, W, items, tries, L=None):
    """Pack everything at width W along an open length; returns the length used."""
    meas = nester.meas
    if L is None:
        need = sum(meas[k]["area_half_gap"] for k in items)
        L = min(900.0, 2.2 * need / max(W - 2 * MARGIN, 10.0) + 140.0)
    b = Block("strip %.1f" % W, W, L, "Y", MARGIN, nester.gap)
    fixed = []
    its = list(items)
    if "eye_front" in its:
        ff = front_fixed(b, meas)
        if ff:
            fixed = [ff]
            its.remove("eye_front")
    placed, left = best_of(nester, b, its, fixed, tries, objective="count")
    if left:
        return None
    top = max(float((rot(meas[p["key"]]["outer"], p["angle"])[:, 1] + p["y"]).max()) for p in placed)
    used = math.ceil((top + MARGIN) * 2) / 2.0
    return dict(W=W, L=used, placed=placed)


# ---------------------------------------------------------------------------
# pictures
# ---------------------------------------------------------------------------
SHORT = {"pendant": "pendant", "eye_front": "eye front", "hub_cover_L": "hub L", "hub_cover_R": "hub R",
         "led_cover_gray": "LED gray", "led_cover_green": "LED green", "led_cover_pink": "LED pink",
         "led_cover_yellow": "LED yellow", "plate1_R": "p1 R", "plate1_L": "p1 L", "plate2_R": "p2 R",
         "plate2_L": "p2 L", "keystone": "keystone", "plate1_short_R": "p1s R", "plate1_short_L": "p1s L",
         "pad_cap": "cap", "pad_cap_centre": "cap C"}
COL = {"current": (205, 150, 88), "optional": (132, 172, 214), "fixed": (170, 110, 60)}


def font(size, bold=False):
    from PIL import ImageFont
    for path in (("/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else
                  "/System/Library/Fonts/Supplemental/Arial.ttf"), "/Library/Fonts/Arial Unicode.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def wrap(d, text, fnt, width):
    out, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if cur and d.textlength(trial, font=fnt) > width:
            out.append(cur)
            cur = word
        else:
            cur = trial
    return out + ([cur] if cur else [])


def dashed_rect(d, x0, y0, x1, y1, fill, width=2, dash=10):
    for (ax, ay, bx, by) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
        n = max(1, int(math.hypot(bx - ax, by - ay) // dash))
        for k in range(0, n, 2):
            t0, t1 = k / n, min(1.0, (k + 1) / n)
            d.line([(ax + (bx - ax) * t0, ay + (by - ay) * t0), (ax + (bx - ax) * t1, ay + (by - ay) * t1)],
                   fill=fill, width=width)


def keep_off_span(block, placed, meas):
    """Where a front placed by its own plan comes within BAND of a long edge: the
    bracket and the clamp must touch the block outside this span (front-milling.md)."""
    for p in placed:
        if p["key"] == "eye_front" and p.get("fixed"):
            q = rot(meas["eye_front"]["outer"], p["angle"]) + [p["x"], p["y"]]
            near = (q[:, 0] < BAND) | (q[:, 0] > block.W - BAND)
            if near.any():
                return float(q[near, 1].min()), float(q[near, 1].max())
    return None


def draw_block(d, bx, by, S, block, placed, meas, parts_by_key):
    """Block's front-left corner at image (bx, by); X right, Y up."""
    W, L = block.W, block.L
    X = lambda x: bx + x * S
    Y = lambda y: by - y * S
    f_small, f_mid = font(12), font(14)
    span = keep_off_span(block, placed, meas)
    # the L bracket on the front and left edges, the side clamp on the right (all 4 mm below the top)
    t = 5 * S
    leg = min(L, 70.0) if span is None else min(L, 70.0, span[0] - 3.0)
    d.rectangle([X(-6) - t, Y(-6) - 0, X(min(W, 70)), Y(-6) + t / 2], fill=(90, 90, 90))
    d.rectangle([X(-6) - t, Y(leg), X(-6), Y(-6) + t / 2], fill=(90, 90, 90))
    cy = L / 2.0
    if span is not None:
        cy = (span[1] + L) / 2.0 if L - span[1] >= 30 else span[0] / 2.0
        for ex in (X(-2), X(W + 1)):
            d.line([(ex, Y(span[0])), (ex, Y(span[1]))], fill=(200, 40, 40), width=3)
    block.clamp_y = cy
    d.rectangle([X(W + 1.5), Y(cy + 12), X(W + 1.5) + t, Y(cy - 12)], fill=(120, 120, 120))
    # block, then the margin band (keep-out for parts) along all four edges
    d.rectangle([X(0), Y(L), X(W), Y(0)], fill=(246, 234, 210), outline=(40, 30, 20), width=2)
    d.rectangle([X(MARGIN), Y(L - MARGIN), X(W - MARGIN), Y(MARGIN)], fill=(252, 246, 234))
    # bracket and clamp contact strips, shaded on the block
    d.rectangle([X(0), Y(MARGIN), X(W), Y(0)], fill=(222, 214, 200))
    d.rectangle([X(0), Y(L), X(MARGIN), Y(0)], fill=(222, 214, 200))
    d.rectangle([X(W - MARGIN), Y(cy + 12), X(W), Y(cy - 12)], fill=(222, 214, 200))
    d.rectangle([X(0), Y(L), X(W), Y(0)], outline=(40, 30, 20), width=2)
    # Z1 one-setup limit, from the same zero: a box on a wider block, a line on a narrow one
    zw, zl = z1_max_block()
    if W > zw + 0.5:
        dashed_rect(d, X(0), Y(zl), X(zw), Y(0), (200, 40, 40), 2, 8)
    elif L > zl - 0.5 and not (abs(W - zw) < 0.5 and abs(L - zl) < 0.5):
        dashed_rect(d, X(-4), Y(zl), X(W + 4), Y(zl), (200, 40, 40), 2, 8)
        d.text((X(W) + 4, Y(zl) - 16), "Z1 limit", fill=(200, 40, 40), font=f_small)
    # parts
    from PIL import ImageDraw
    for p in placed:
        m = meas[p["key"]]
        grp = "fixed" if p.get("fixed") else parts_by_key[p["key"]]["group"]
        q = rot(m["outer"], p["angle"]) + [p["x"], p["y"]]
        d.polygon([(X(x), Y(y)) for x, y in q], fill=COL[grp], outline=(60, 35, 15))
        for h in m["holes"]:
            hq = rot(h, p["angle"]) + [p["x"], p["y"]]
            d.polygon([(X(x), Y(y)) for x, y in hq], fill=(252, 246, 234), outline=(60, 35, 15))
        lab = SHORT[p["key"]]
        cx, cy2 = q[:, 0].mean(), q[:, 1].mean()
        if p["key"] in ("eye_front", "pendant"):
            cy2 = q[:, 1].min() + 0.22 * (q[:, 1].max() - q[:, 1].min())
        tw = d.textlength(lab, font=f_small)
        d.rectangle([X(cx) - tw / 2 - 2, Y(cy2) - 8, X(cx) + tw / 2 + 2, Y(cy2) + 7], fill=(255, 255, 255))
        d.text((X(cx) - tw / 2, Y(cy2) - 7), lab, fill=(0, 0, 0), font=f_small)
    # dimensions and grain
    d.text((X(W / 2) - 20, Y(-6) + t / 2 + 4), "%.1f" % W, fill=(0, 0, 0), font=f_mid)
    lt = "%.1f" % L
    d.text((X(-6) - t - 8 - d.textlength(lt, font=f_mid), Y(L / 2) - 8), lt, fill=(0, 0, 0), font=f_mid)
    gx = X(W) + t + 14
    if block.grain == "Y":
        d.line([(gx, Y(L * 0.25)), (gx, Y(L * 0.75))], fill=(120, 80, 30), width=3)
        d.polygon([(gx - 6, Y(L * 0.75) + 10), (gx + 6, Y(L * 0.75) + 10), (gx, Y(L * 0.75) - 2)], fill=(120, 80, 30))
        d.text((gx - 14, Y(L * 0.25) + 4), "grain", fill=(120, 80, 30), font=f_small)
    else:
        d.line([(X(W * 0.25), Y(L) - 14), (X(W * 0.75), Y(L) - 14)], fill=(120, 80, 30), width=3)
        d.polygon([(X(W * 0.75) - 10, Y(L) - 20), (X(W * 0.75) - 10, Y(L) - 8), (X(W * 0.75) + 2, Y(L) - 14)],
                  fill=(120, 80, 30))
        d.text((X(W * 0.25) - 40, Y(L) - 21), "grain", fill=(120, 80, 30), font=f_small)


def hub_axis_sweep(part, meas_tris):
    """Undercut area of a hub cover along band y and along tilted and other axes."""
    t = meas_tris @ part["R"]          # back to the band frame (R is orthonormal)
    dirs = [("band y (eye native z)", (0.0, 1.0, 0.0))]
    for tilt in (5, 10, 20, 30, 45, 60):
        for az in range(0, 360, 45):
            a, b = math.radians(tilt), math.radians(az)
            dirs.append(("y tilted %d deg toward %d" % (tilt, az),
                         (math.sin(a) * math.cos(b), math.cos(a), math.sin(a) * math.sin(b))))
    dirs += [("band x", (1.0, 0.0, 0.0)), ("band z", (0.0, 0.0, 1.0))]
    out = []
    for name, v in dirs:
        v = np.array(v)
        helper = (0, 0, 1) if abs(v[2]) < 0.9 else (1, 0, 0)
        R = frame(helper, v)
        r = rasterise(t @ R.T)
        out.append((name, round(hidden_area(r)[0], 2)))
    return out


def layout_record(lid, title, group, blocks, left, meas, note=""):
    recs, total_area, total_block = [], 0.0, 0.0
    for b, placed in blocks:
        mg, me, polys = verify(b, placed, meas)
        a = sum(meas[p["key"]]["area_outer"] for p in placed)
        total_area += a
        total_block += b.W * b.L
        recs.append(dict(name=b.name, W=b.W, L=b.L, thickness=BLOCK_T, grain_along=b.grain,
                         area_mm2=round(b.W * b.L, 1), parts_area_mm2=round(a, 1),
                         utilisation=round(a / (b.W * b.L), 3), min_gap=None if mg is None else round(mg, 2),
                         min_edge=None if me is None else round(me, 2),
                         placements=[dict(part=p["key"], x=round(p["x"], 3), y=round(p["y"], 3),
                                          rotation_deg=round(p["angle"], 1), per_own_plan=bool(p["fixed"]),
                                          outline=np.round(pp["outer"], 3).tolist(),
                                          holes=[np.round(h, 3).tolist() for h in pp["holes"]])
                                     for p, pp in zip(placed, polys)],
                         _block=b, _placed=placed))
    return dict(id=lid, title=title, set=group, fits=not left, left_over=list(left), blocks=recs,
                utilisation=round(total_area / total_block, 3) if total_block else None, note=note)


def main():
    t_start = time.time()
    parts, axes = part_list()
    by_key = {p["key"]: p for p in parts}
    log("measuring %d parts" % len(parts))
    meas = {}
    for p in parts:
        meas[p["key"]] = measure(p)
        meas[p["key"]]["depth"] = depth_plan(meas[p["key"]], 3.1 if p["key"] == "pendant" else None)
    sweep = hub_axis_sweep(by_key["hub_cover_R"], meas["hub_cover_R"]["tris"])
    sweep_L = hub_axis_sweep(by_key["hub_cover_L"], meas["hub_cover_L"]["tris"])
    with open(PENDANT_JSON) as fh:
        pj = json.load(fh)

    cur = [p["key"] for p in parts if p["group"] == "current" for _ in range(p["count"])]
    every = [p["key"] for p in parts for _ in range(p["count"])]
    nopend = lambda items: [k for k in items if k != "pendant"]
    nester = Nester(parts, meas)
    ZW, ZL = z1_max_block()
    rest_L = KAI_L - PENDANT_LEN - SAW_KERF
    L = []

    log("layouts")
    tl = time.time()
    # (a) Kai's block, whole
    for grp, items in (("current", cur), ("everything", every)):
        b = Block("Kai's block", KAI_W, KAI_L, "Y")
        ff = front_fixed(b, meas)
        its = [k for k in items if k != "eye_front"]
        placed, left = best_of(nester, b, its, [ff], N_ORDERS)
        L.append(layout_record("a_whole_" + grp, "(a) Kai's block whole, %.1f x %.0f" % (KAI_W, KAI_L), grp,
                               [(b, placed)], left, meas,
                               "too long for one setup: facing needs %.1f mm of Y, the Z1 allows %.1f" % (
                                   KAI_L - FACE_Y_LESS, TRAVEL - TRAVEL_SLACK)))
    log("   (a) whole: %.0f s" % (time.time() - tl))
    # (a) the pendant's own piece, the pendant where its programs put it
    b = Block("pendant's piece", KAI_W, PENDANT_LEN, "Y")
    pf = ("pendant", KAI_W / 2.0, 16.8 + pj["case_l"] / 2.0, 0.0)
    placed, left = best_of(nester, b, nopend(cur), [pf], 6)
    L.append(layout_record("a_pendant_piece", "(a) the pendant's piece, %.1f x %.0f, as programmed" % (KAI_W, PENDANT_LEN),
                           "current", [(b, placed)], left, meas, "pendant at its posted position: 16.8 to 125.2, centred"))
    # (a) what is left after the pendant
    for grp, items in (("current", cur), ("everything", every)):
        b = Block("rest of Kai's block", KAI_W, rest_L, "Y")
        placed, left = best_of(nester, b, nopend(items), (), N_ORDERS)
        L.append(layout_record("a_rest_" + grp, "(a) what is left after the pendant, %.1f x %.0f" % (KAI_W, rest_L),
                               grp, [(b, placed)], left, meas,
                               "%.0f less the pendant's %.0f and a %.0f mm saw kerf; the pendant itself is on its own piece"
                               % (KAI_L, PENDANT_LEN, SAW_KERF)))
    log("   (a) pieces: %.0f s" % (time.time() - tl))
    # (b) the biggest block the Z1 can face and cut in one setup, grain either way
    for grp, items in (("current", cur), ("everything", every)):
        best = None
        for g in ("Y", "X"):
            b = Block("Z1 largest", ZW, ZL, g)
            placed, left = best_of(nester, b, items, (), N_ORDERS)
            got = sum(meas[p["key"]]["area_outer"] for p in placed)
            if best is None or got > best[0]:
                best = (got, b, placed, left)
        _g, b, placed, left = best
        L.append(layout_record("b_z1_" + grp, "(b) largest Z1 block, %.1f x %.1f" % (ZW, ZL), grp,
                               [(b, placed)], left, meas, "grain tried both ways; the better is shown"))
    log("   (b): %.0f s" % (time.time() - tl))
    # (c) as few Z1 blocks as possible
    for grp, items in (("current", cur), ("everything", every)):
        best = None
        for g in ("Y", "X"):
            blocks, rest = fill_bins(nester, ZW, ZL, g, items, N_ORDERS, "Z1 block")
            k = (len(rest), len(blocks))
            if best is None or k < best[0]:
                best = (k, blocks, rest)
        last = [p["key"] for p in best[1][-1][1]] if best[1] else []
        r89 = strip(nester, KAI_W, last, 6) if len(best[1]) > 1 else None
        note = ("block %d holds only %s; those also fit an %.1f x %.1f piece" % (
            len(best[1]), ", ".join(SHORT[k] for k in last), KAI_W, r89["L"])) if r89 else ""
        L.append(layout_record("c_z1_blocks_" + grp, "(c) as few largest Z1 blocks as possible: %d" % len(best[1]),
                               grp, best[1], best[2], meas, note))
    log("   (c) blocks: %.0f s" % (time.time() - tl))
    # (c) the smallest single block, if the machine were bigger
    for grp, items in (("current", cur), ("everything", every)):
        cands = []
        for W in (89.9, 100, 120, 140, 160, 180, 200, 220, 240):
            r = strip(nester, W, items, 6)
            if r:
                cands.append(r)
                log("   strip %-10s W %5.1f -> L %6.1f  area %7.0f" % (grp, W, r["L"], W * r["L"]))
        least = min(c["W"] * c["L"] for c in cands)
        # within 2 % of the least area the greedy cannot tell them apart: take the squarest
        r = min((c for c in cands if c["W"] * c["L"] <= 1.02 * least), key=lambda c: max(c["W"], c["L"]) / min(c["W"], c["L"]))
        b = Block("smallest single", r["W"], r["L"], "Y")
        L.append(layout_record("c_single_" + grp, "(c) smallest single block, %.1f x %.1f (needs a bigger machine)"
                               % (r["W"], r["L"]), grp, [(b, r["placed"])], [], meas,
                               "widths tried: " + ", ".join("%.0f->%.0f" % (c["W"], c["L"]) for c in cands)))
    log("   (c) single: %.0f s" % (time.time() - tl))
    # Kai's block as planned (the pendant's 142, the rest holding what it can), then new pieces of
    # the same 89.9 x 20.2 oak, none longer than one Z1 setup allows
    byid = {rec["id"]: rec for rec in L}
    pend = byid["a_pendant_piece"]["blocks"][0]
    for grp in ("current", "everything"):
        restrec = byid["a_rest_" + grp]
        blocks, rest = fill_bins(nester, KAI_W, ZL, "Y", list(restrec["left_over"]), N_ORDERS, "new piece")
        trimmed = []
        for b, placed in blocks:
            tops = [float((rot(meas[p["key"]]["outer"], p["angle"])[:, 1] + p["y"]).max())
                    + (FRONT_END_ROOM if p["fixed"] else MARGIN) for p in placed]
            nb = Block(b.name, KAI_W, min(ZL, math.ceil(max(tops) * 2) / 2), "Y")
            trimmed.append((nb, placed))
        allb = [(pend["_block"], pend["_placed"]), (restrec["blocks"][0]["_block"], restrec["blocks"][0]["_placed"])] + trimmed
        L.append(layout_record("d_kai_width_" + grp, "(d) Kai's block as planned (pendant %.0f, rest %.0f), then %d new "
                               "%.1f x %.1f piece%s" % (PENDANT_LEN, rest_L, len(trimmed), KAI_W, BLOCK_T,
                                                        "s" if len(trimmed) > 1 else ""), grp, allb, rest, meas,
                               "new pieces: " + ", ".join("%.1f long" % nb.L for nb, _p in trimmed) +
                               "; each cut to the length it uses, none over the Z1's %.1f" % ZL))
    # how the answer moves with the gap between parts (margin to the edges stays MARGIN)
    sens = []
    byid = {rec["id"]: rec for rec in L}
    for g in (4.0, GAP, 10.0):
        row = dict(gap=g)
        for grp, items in (("current", cur), ("everything", every)):
            if g == GAP:
                row[grp] = dict(z1_one_block_left_over=byid["b_z1_" + grp]["left_over"],
                                z1_blocks=len(byid["c_z1_blocks_" + grp]["blocks"]),
                                kai_width_pieces=len(byid["d_kai_width_" + grp]["blocks"]) - 2)
                continue
            ng = Nester(parts, meas, gap=g)
            best = None
            for gr in ("Y", "X"):
                b = Block("Z1 largest", ZW, ZL, gr, MARGIN, g)
                placed, left = best_of(ng, b, items, (), 8)
                if best is None or len(left) < len(best):
                    best = left
            blocks, rest = fill_bins(ng, ZW, ZL, "Y", items, 8, "Z1 block")
            rb = Block("rest", KAI_W, rest_L, "Y", MARGIN, g)
            _rp, rleft = best_of(ng, rb, nopend(items), (), 8)
            kb, krest = fill_bins(ng, KAI_W, ZL, "Y", rleft, 8, "89.9 piece")
            row[grp] = dict(z1_one_block_left_over=best, z1_blocks=len(blocks), kai_width_pieces=len(kb))
        sens.append(row)
        log("   gap %.1f: %s" % (g, row))
    for rec in L:
        log("  %-26s %-10s fits %-5s left %s  util %s  gaps %s" % (
            rec["id"], rec["set"], rec["fits"], rec["left_over"], rec["utilisation"],
            [(b["min_gap"], b["min_edge"]) for b in rec["blocks"]]))

    write_pictures(parts, meas, L)
    write_json(parts, meas, axes, L, sweep, sweep_L, cur, every, sens)
    log("done in %.0f s" % (time.time() - t_start))


def write_pictures(parts, meas, layouts):
    from PIL import Image, ImageDraw
    by_key = {p["key"]: p for p in parts}
    S = 2.3
    f_t, f_s = font(17, True), font(13)
    panels = []
    for rec in layouts:
        ws = [b["W"] for b in rec["blocks"]] or [100]
        w = int(sum(max(w_, 60) * S + 130 for w_ in ws) + 10)
        ZW, ZL = z1_max_block()
        h = int(max([b["L"] for b in rec["blocks"]] + [ZL]) * S + 165)
        w = max(w, 440)
        verdict = ("everything in the set fits" if rec["fits"] else
                   "left over: " + ", ".join(SHORT[k] for k in rec["left_over"]))
        probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        lines = [(t_, f_t, (0, 0, 0)) for t_ in wrap(probe, rec["title"], f_t, w - 28)]
        lines += [(t_, f_s, (0, 0, 0)) for t_ in wrap(probe, "%s set. %s. Parts cover %.0f%% of the wood." % (
            rec["set"].capitalize(), verdict, 100 * (rec["utilisation"] or 0)), f_s, w - 28)]
        if rec["note"]:
            lines += [(t_, f_s, (90, 90, 90)) for t_ in wrap(probe, rec["note"], f_s, w - 28)]
        head = 14 + sum(22 if f_ is f_t else 17 for _t, f_, _c in lines)
        h += head - 60
        im = Image.new("RGB", (w, h), (255, 255, 255))
        d = ImageDraw.Draw(im)
        yy = 8
        for t_, f_, c_ in lines:
            d.text((14, yy), t_, fill=c_, font=f_)
            yy += 22 if f_ is f_t else 17
        x = 70
        for b in rec["blocks"]:
            draw_block(d, x, h - 40, S, b["_block"], b["_placed"], meas, by_key)
            x += max(b["W"], 60) * S + 130
        panels.append(im)
    # legend panel
    lg = Image.new("RGB", (640, 300), (255, 255, 255))
    d = ImageDraw.Draw(lg)
    d.text((14, 10), "Key", fill=(0, 0, 0), font=f_t)
    rows = [(COL["current"], "part in the current build"), (COL["optional"], "optional part (not in the current build)"),
            (COL["fixed"], "part placed by its own plan (front-milling.md, pendant programs)"),
            ((222, 214, 200), "bracket (front, left) and clamp (right) contact strip, %.1f wide" % MARGIN),
            ((252, 246, 234), "where parts may go: %.1f in from every edge" % MARGIN),
            ((90, 90, 90), "L bracket and side clamp, 4 mm below the top (drawn outside)")]
    for k, (c, t) in enumerate(rows):
        d.rectangle([16, 44 + 28 * k, 40, 62 + 28 * k], fill=c, outline=(60, 60, 60))
        d.text((50, 44 + 28 * k), t, fill=(0, 0, 0), font=f_s)
    dashed_rect(d, 16, 44 + 28 * 6, 40, 62 + 28 * 6, (200, 40, 40), 2, 5)
    d.text((50, 44 + 28 * 6), "largest block the Z1 can face and cut in one setup, %.1f x %.1f" % z1_max_block(),
           fill=(0, 0, 0), font=f_s)
    d.line([(28, 44 + 28 * 7), (28, 62 + 28 * 7)], fill=(200, 40, 40), width=3)
    d.text((50, 44 + 28 * 7), "bracket and clamp keep off: the front's cleared band runs off the block here",
           fill=(0, 0, 0), font=f_s)
    panels.append(lg)
    # pack panels into rows
    maxw = 2300
    rows, row, rw = [], [], 0
    for im in panels:
        if row and rw + im.width > maxw:
            rows.append(row)
            row, rw = [], 0
        row.append(im)
        rw += im.width
    rows.append(row)
    W = max(sum(i.width for i in r) for r in rows)
    H = sum(max(i.height for i in r) for r in rows) + 60
    out = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(out)
    d.text((14, 12), "Tarot Crown wooden parts nested on each block option, seen from above in setup 1, to scale "
           "(%.1f px/mm). Gap between parts %.1f mm, margin to the edges %.1f mm. Grain along the arrow."
           % (S, GAP, MARGIN), fill=(0, 0, 0), font=f_t)
    y = 50
    for r in rows:
        x = 0
        for im in r:
            out.paste(im, (x, y))
            x += im.width
        y += max(i.height for i in r)
    out.save(os.path.join(HERE, "nest_layout.png"))

    # every part on a 10 mm grid
    S2 = 4.0
    uniq = []
    for p in parts:
        uniq.append(p)
    cells = []
    for p in uniq:
        m = meas[p["key"]]
        q = m["outer"]
        w = (q[:, 0].max() - q[:, 0].min()) * S2
        h = (q[:, 1].max() - q[:, 1].min()) * S2
        cw, ch = int(max(w, 240) + 40), int(h + 130)
        im = Image.new("RGB", (cw, ch), (255, 255, 255))
        d = ImageDraw.Draw(im)
        x0, y0 = q[:, 0].min(), q[:, 1].min()
        X = lambda x: 20 + (x - x0) * S2 + (cw - 40 - w) / 2
        Y = lambda y: 20 + h - (y - y0) * S2
        gx0 = math.floor(x0 / 10) * 10
        gy0 = math.floor(y0 / 10) * 10
        for gx in np.arange(gx0, q[:, 0].max() + 10, 10):
            d.line([(X(gx), Y(gy0)), (X(gx), Y(q[:, 1].max() + 10))], fill=(225, 225, 225))
        for gy in np.arange(gy0, q[:, 1].max() + 10, 10):
            d.line([(X(gx0), Y(gy)), (X(q[:, 0].max() + 10), Y(gy))], fill=(225, 225, 225))
        d.polygon([(X(x), Y(y)) for x, y in q], fill=COL[p["group"]], outline=(60, 35, 15))
        for hq in m["holes"]:
            d.polygon([(X(x), Y(y)) for x, y in hq], fill=(255, 255, 255), outline=(60, 35, 15))
        tx = 10
        ty = int(h + 34)
        cnt = (" x%d" % p["count"]) if p["count"] > 1 else ""
        d.text((tx, ty), p["label"] + cnt + (" (provisional)" if p["provisional"] else ""), fill=(0, 0, 0), font=font(14, True))
        d.text((tx, ty + 19), "%.0f mm2 = %.2f cm2" % (m["area_outer"], m["area_outer"] / 100), fill=(0, 0, 0), font=f_s)
        d.text((tx, ty + 36), "rect %.1f x %.1f, %.2f thick" % (m["rect"]["w"], m["rect"]["l"], m["thickness"]),
               fill=(0, 0, 0), font=f_s)
        d.text((tx, ty + 53), "deepest cut %.1f in setup 1 (%s), %.1f in setup 2" % (
            m["deep1"], p["setup1"], m["deep2"]), fill=(80, 80, 80), font=f_s)
        d.text((tx, ty + 70), "grain: " + ("up the page, within 10 deg" if p["grain"] == "along" else "any way"),
               fill=(80, 80, 80), font=f_s)
        cells.append(im)
    maxw = 1900
    rows, row, rw = [], [], 0
    for im in cells:
        if row and rw + im.width > maxw:
            rows.append(row)
            row, rw = [], 0
        row.append(im)
        rw += im.width
    rows.append(row)
    W = max(sum(i.width for i in r) for r in rows)
    H = sum(max(i.height for i in r) for r in rows) + 50
    out = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(out)
    d.text((14, 12), "Every wooden part seen along its milling axis from the setup-1 side, %.0f px/mm, 10 mm grid. "
           "Brown: current build. Blue: optional. White: through holes." % S2, fill=(0, 0, 0), font=font(17, True))
    y = 44
    for r in rows:
        x = 0
        for im in r:
            out.paste(im, (x, y))
            x += im.width
        y += max(i.height for i in r)
    out.save(os.path.join(HERE, "nest_parts.png"))


def write_json(parts, meas, axes, layouts, sweep, sweep_L, cur, every, sens):
    ZW, ZL = z1_max_block()
    tools = {}
    try:
        with open(TOOLS_JSON) as fh:
            for t in json.load(fh)["data"]:
                n = int(t["post-process"]["number"])
                if n in (1, 3, 7, 15):
                    tools[n] = dict(desc=t["description"], dia=t["geometry"]["DC"], flute=t["geometry"]["LCF"])
    except (OSError, KeyError, ValueError):
        pass
    P = []
    for p in parts:
        m = meas[p["key"]]
        P.append(dict(
            key=p["key"], label=p["label"], set=p["group"], count=p["count"], provisional=p["provisional"],
            source=os.path.relpath(p["src"][1], GIZMO),
            source_md5=hashlib.md5(open(p["src"][1], "rb").read()).hexdigest(),
            frame_rows_xyz=np.round(p["R"], 6).tolist(),
            milling_axis_in_source=np.round(p["R"][2], 6).tolist(), setup1_side_up=p["setup1"],
            grain=p["grain"], note=p["note"],
            silhouette_area_mm2=round(m["area_outer"], 1), silhouette_area_cm2=round(m["area_outer"] / 100, 2),
            net_area_mm2=round(m["area_net"], 1), polygon_area_mm2=round(m["area_poly"], 1),
            area_grown_half_gap_mm2=round(m["area_half_gap"], 1), area_grown_band_mm2=round(m["area_band"], 1),
            min_rect=m["rect"], box_at_0deg=[round(m["size"][0], 2), round(m["size"][1], 2)],
            thickness_mm=round(m["thickness"], 3), deepest_cut_setup1=round(m["deep1"], 2),
            deepest_cut_setup2=round(m["deep2"], 2), through_holes=m["hole_list"],
            undercut_mm2=round(m["hidden"], 2), volume_mm3=round(m["volume"], 1),
            in_block=m["depth"],
            thinning_cm3=round(max(0.0, BLOCK_T - m["thickness"]) * m["area_band"] / 1000.0, 1),
            outline=np.round(m["outer"], 3).tolist(), holes=[np.round(h, 3).tolist() for h in m["holes"]]))

    def tot(items):
        return dict(n=len(items),
                    silhouettes_mm2=round(sum(meas[k]["area_outer"] for k in items), 0),
                    rectangles_mm2=round(sum(meas[k]["rect"]["area"] for k in items), 0),
                    grown_half_gap_mm2=round(sum(meas[k]["area_half_gap"] for k in items), 0),
                    volume_cm3=round(sum(meas[k]["volume"] for k in items) / 1000, 1))
    out = dict(
        question="how much area do the wooden parts take up, and can they all fit on one block",
        generated=time.strftime("%Y-%m-%d %H:%M"),
        units="mm",
        placement=("x, y: where the part's own origin (the middle of its silhouette's box at 0 deg) sits on the "
                   "block, from the block's front-left corner; rotation_deg: counter-clockwise about that origin, "
                   "seen from above in setup 1; outline and holes: the silhouette in block mm"),
        assumptions=dict(
            gap=GAP, margin=MARGIN, raster_mm=PX, search_mm=SEARCH, block_thickness=BLOCK_T,
            stick_out=STICK_OUT, collet_clear=COLLET_CLEAR, band=BAND, edge_skip=EDGE_SKIP,
            travel=TRAVEL, travel_slack=TRAVEL_SLACK, facing_over_x=FACE_OVER_X, facing_y_less=FACE_Y_LESS,
            z1_largest_block=[ZW, ZL], kai_block=[KAI_W, KAI_L], pendant_piece=PENDANT_LEN, saw_kerf=SAW_KERF,
            grain_steps_deg=list(GRAIN_STEPS), free_step_deg=FREE_STEP, mirror="never: each part's setup-1 side is fixed",
            front_on_narrow_block="centred, %.1f from the front end, margins %.2f (front-milling.md)" % (
                FRONT_END_ROOM, (KAI_W - meas["eye_front"]["size"][0]) / 2),
            bracket="L bracket on the front and left edges, side clamp on the right; all 4 mm below the top; "
                    "block zero is the bracket's corner; the program must fit 200 mm of travel with 25 kept back",
            tools=tools),
        band_cover_axes={k: v for k, v in axes.items() if not k.startswith("_")},
        band_cover_arc_lift=axes["_lift"],
        hub_cover_axis_test=dict(R=sweep, L=sweep_L),
        parts=P,
        totals=dict(current=tot(cur), everything=tot(every)),
        gap_sensitivity=sens,
        layouts=[{k: (v if k != "blocks" else [{kk: vv for kk, vv in b.items() if not kk.startswith("_")} for b in v])
                  for k, v in rec.items()} for rec in layouts])
    with open(os.path.join(HERE, "nest.json"), "w") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
