"""Export the band covers' star chart as T2 moves, for the CAD and for CAM.
Run after band_stars.py (it does not change band_stars.py or its files):

    ~/.local/share/crown-cad/bin/python -I -B mechanical/engravings/band_stars_strokes.py

Writes band_stars_strokes.json next to this file. It runs band_stars.design()
and land_rule() again, checks that the map comes out byte for byte as the
band_stars_<cover>.png on disk, and lists for every cover every stroke, every
land fill and the map-to-band mapping, in map x/y and in band frame 3D.
README.md, "Band covers: stars in CAD", says what each record means and how
the V-carves and the land fills are turned into T2 moves.
"""
import json
import math
import os
import sys
import time

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import band_stars as BS        # noqa: E402
import contours as C           # noqa: E402

PX, TAN, TIP_R = BS.PX, BS.TAN, BS.TIP_R
OUT = os.path.join(HERE, "band_stars_strokes.json")
FILL_TAU = 0.01                # the fills' edge tools are added until the map is this close (README, "Band covers: stars in CAD")
VC_TOL = 0.0005                # a V-carve's tool path follows its depth to this
VC_STEP = 0.0005               # ... sampled this finely along the medial line
ROUND = 6


# =================================================================== map to band frame
def frame(face):
    return {"s_ref_mm": face.s_ref, "z0_mm": face.z0, "w_mm": face.w, "h_mm": face.h, "pixels": [face.W, face.H],
            "px_mm": PX, "x0_theta_deg": face.theta_at(0.0), "head_a_mm": BS.A_, "head_b_mm": BS.B_, "w_face_mm": BS.W_FACE}


def to_band(face, xy, depth=0.0):
    """Map points (n x 2, mm) to band frame: the point on the outer face (or
    depth under it, along its normal) and the outward unit normal there."""
    xy = np.asarray(xy, float).reshape(-1, 2)
    t = BS.theta_of(face.s_ref - xy[:, 0])
    E, N = BS._E(t), BS._N(t)
    d = np.broadcast_to(np.asarray(depth, float), (len(xy),))
    p = E + (BS.W_FACE - d)[:, None] * N
    xyz = np.column_stack([p, xy[:, 1] + face.z0])
    nrm = np.column_stack([N, np.zeros(len(xy))])
    return xyz, nrm


def rnd(a):
    return np.round(np.asarray(a, float), ROUND).tolist()


def pts_record(face, xy, depth=None):
    """Points in map x/y, on the face in band frame, and the face normal there.
    With depth (one per point), map_xyd and the floor points too."""
    xy = np.asarray(xy, float).reshape(-1, 2)
    xyz, nrm = to_band(face, xy)
    rec = {"map_xy": rnd(xy), "band_xyz": rnd(xyz), "normal": rnd(nrm)}
    if depth is not None:
        dd = np.broadcast_to(np.asarray(depth, float), (len(xy),))
        rec["map_xyd"] = rnd(np.column_stack([xy, dd]))
        rec["band_xyz_floor"] = rnd(to_band(face, xy, dd)[0])
    return rec


# =================================================================== V-carves as T2 moves
def poly_room(Q, P):
    """Distance from points Q (n x 2) to polygon P's outline, + inside."""
    return BS.signed_room(np.asarray(Q, float).reshape(-1, 2), P)


def vertical_dp(u, D, tol):
    """Breakpoints of a piecewise-linear D(u) that stays within tol of D."""
    keep = {0, len(u) - 1}
    stack = [(0, len(u) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        lin = D[i] + (D[j] - D[i]) * (u[i + 1:j] - u[i]) / (u[j] - u[i])
        err = np.abs(D[i + 1:j] - lin)
        k = int(np.argmax(err))
        if err[k] > tol:
            m = i + 1 + k
            keep.add(m)
            stack += [(i, m), (m, j)]
    return sorted(keep)


def vcarve_t2(e):
    """A V-carve as T2 moves: from each convex corner, a path down its medial
    line to the polygon's widest point (core), each point at the depth the T2
    reaches there, min(d, (room - tip radius) / tan 15); and, where the room
    reaches tip radius + d tan 15, the region of tool centres that go the full
    depth. README, "Band covers: stars in CAD", "The strokes file"."""
    P = np.asarray(e["pts"], float)
    d = float(e["d"])
    core = np.asarray(e["core"], float)
    rc = TIP_R + d * TAN
    n = len(P)
    area2 = float(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]))
    paths = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if cr * area2 <= 0:
            continue                               # a reflex corner: no medial line starts there
        L = float(np.hypot(*(core - b)))
        u = np.arange(0.0, L + VC_STEP / 2, VC_STEP)
        u[-1] = L
        Q = b[None] + (core - b)[None] * (u / L)[:, None]
        room = poly_room(Q, P)
        if room.max() < TIP_R:
            continue
        D = np.clip((room - TIP_R) / TAN, 0.0, d)
        i0 = int(np.argmax(room >= TIP_R))
        if i0 > 0:                                 # where the tool's flat first fits: depth 0, interpolated
            r0, r1 = room[i0 - 1], room[i0]
            u0 = u[i0 - 1] + (TIP_R - r0) / (r1 - r0) * (u[i0] - u[i0 - 1])
            u, D, room = np.concatenate([[u0], u[i0:]]), np.concatenate([[0.0], D[i0:]]), np.concatenate([[TIP_R], room[i0:]])
        full = np.flatnonzero(room >= rc - 1e-12)
        if len(full):                              # stop where the full depth is reached: the floor region takes over
            j = int(full[0])
            if j > 0:
                r0, r1 = room[j - 1], room[j]
                u1 = u[j - 1] + (rc - r0) / (r1 - r0) * (u[j] - u[j - 1])
                u, D = np.concatenate([u[:j], [u1]]), np.concatenate([D[:j], [d]])
            else:
                u, D = u[:1], D[:1]
        if len(u) < 2:
            continue
        k = vertical_dp(u, D, VC_TOL)
        uu, DD = u[k], D[k]
        xy = b[None] + (core - b)[None] * (uu / L)[:, None]
        paths.append(np.column_stack([xy, DD]))
    floor = None
    if float(poly_room([core], P)[0]) >= rc - 1e-12:
        if n == 3:                                 # a triangle: the inset triangle about its incentre, exactly
            r_in = float(poly_room([core], P)[0])
            floor = core[None] + (P - core[None]) * (r_in - rc) / r_in
        else:                                      # star-shaped about the core: walk each ray out to the room rc
            ang = np.radians(np.arange(0.0, 360.0, 0.25))
            dirs = np.column_stack([np.cos(ang), np.sin(ang)])
            lo, hi = np.zeros(len(ang)), np.full(len(ang), float(np.hypot(*(P - core).T).max()))
            for _ in range(48):
                m = (lo + hi) / 2
                ok = poly_room(core[None] + dirs * m[:, None], P) >= rc
                lo, hi = np.where(ok, m, lo), np.where(ok, hi, m)
            prof = poly_room(core[None, None] + dirs[:, None] * np.linspace(0, 1, 40)[None, :, None] * lo[:, None, None],
                             P).reshape(len(ang), 40)
            if (np.diff(prof, axis=1) > 1e-9).any():
                raise ValueError("V-carve room is not falling along every ray from its core")
            floor = C.simplify(core[None] + dirs * lo[:, None], 2e-5)
        if C.area(floor) < 0:
            floor = floor[::-1]
    return paths, floor


# =================================================================== land fills as T2 moves
def T2_field(X, Y, pts, d):
    """The T2 along pts (one point: a plunge) at depth d, on the pixel centres X, Y."""
    pts = np.asarray(pts, float).reshape(-1, 2)
    r = BS.seg_dist(X, Y, pts) if len(pts) > 1 else np.hypot(X - pts[0, 0], Y - pts[0, 1])
    return np.clip(d - BS.T2.prof(r), 0.0, None)


def square_corners(loop, g, f, X, Y, S, taken, tau):
    """A pocket loop with each diagonal step whose T2 run cuts past the map by
    more than tau sent round its inner corner instead. README, "Band covers:
    stars in CAD", "The strokes file"."""
    K = BS._K + 2
    H, W = f.shape

    def rc(p):
        return int(round(Y[0, 0] / PX - p[1] / PX)), int(round(p[0] / PX - 0.5))
    out, n = [], 0
    m = len(loop)
    for i in range(m):
        A, B = loop[i], loop[(i + 1) % m]
        out.append(A)
        d = B - A
        k = int(round(abs(d[0]) / PX))
        if k == 0 or abs(abs(d[0]) - k * PX) > 1e-9 or abs(abs(d[1]) - k * PX) > 1e-9:
            continue                                   # not a diagonal
        s = d / k
        steps = []
        for j in range(k):
            P, Q = A + j * s, A + (j + 1) * s
            (r0, c0), (r1, c1) = rc(P), rc(Q)
            sl = slice(max(min(r0, r1) - K, 0), min(max(r0, r1) + K + 1, H)), slice(max(min(c0, c1) - K, 0), min(max(c0, c1) + K + 1, W))
            C = None
            if (T2_field(X[sl], Y[sl], [P, Q], g) - f[sl]).max() > tau:
                C = np.array([P[0], Q[1]])
                if s[0] * (C[1] - P[1]) - s[1] * (C[0] - P[0]) < 0:
                    C = np.array([Q[0], P[1]])
                key = (round(C[0], 6), round(C[1], 6))
                if S[rc(C)] and key not in taken:
                    taken.add(key)
                else:
                    C = None
            steps.append((P, C))
        if all(C is None for _P, C in steps):
            continue
        for j, (P, C) in enumerate(steps):
            if j:
                out.append(P)
            if C is not None:
                out.append(C)
                n += 1
    return np.asarray(out), n


def fill_moves(face, f, f0, fills, tau=FILL_TAU):
    """The land rule's fills as T2 moves. Every tool centre the map's fills
    came from is a pixel centre c with the T2 at depth t(c), the deepest it
    goes there without cutting past the map. At each fill's floor depth the
    centres make pockets (an outline through the outermost centres); the
    centres at other depths, round the pockets' edges, are added as short
    lines and plunges, most useful first, until the map is within tau.
    No move cuts past the map by more than tau either.
    README, "Band covers: stars in CAD", "The strokes file"."""
    K = BS._K
    prof = np.where(BS._FOOT, -BS._STRUCT, np.inf)
    t = ndi.grey_erosion(f, footprint=BS._FOOT, structure=BS._STRUCT, mode="nearest")
    H, W = f.shape
    f0p = np.pad(f0, K, mode="edge")
    gain = np.full(f.shape, -np.inf)
    for ky in range(-K, K + 1):
        for kx in range(-K, K + 1):
            p = prof[ky + K, kx + K]
            if not np.isfinite(p):
                continue
            cut = t - p
            g = np.where(cut > 0, cut - f0p[K + ky:K + ky + H, K + kx:K + kx + W], -np.inf)
            np.maximum(gain, g, out=gain)
    useful = (t > BS.EPS) & (gain > BS.EPS)
    X, Y = face.mesh()
    levels = sorted({round(fl["d"], 9) for fl in fills})
    pockets, core_all = [], np.zeros(f.shape, bool)
    cur = f0.copy()
    for g in levels:
        S = useful & (np.abs(t - g) < 1e-7)
        Sc = ndi.binary_opening(S, structure=np.ones((2, 2), bool))
        core_all |= Sc
        if not Sc.any():
            continue
        F = np.pad(np.where(Sc, 0.0, 1.0)[::-1], 1, constant_values=1.0)
        grid = type("G", (), {"x0": -0.5 * PX, "y0": -0.5 * PX, "h": PX})()
        loops = C.contour(F, grid, level=1e-9)
        for lp in loops:
            q = np.round(lp / (PX / 2)) * (PX / 2)           # onto the pixel centres exactly
            keep = np.r_[True, np.hypot(*np.diff(q, axis=0).T) > 1e-9]
            q = q[keep]
            if len(q) > 1 and np.hypot(*(q[0] - q[-1])) < 1e-9:
                q = q[:-1]
            q = C.simplify(q, 1e-7) if len(q) >= 8 else q
            if len(q) < 3:
                continue
            if C.area(q) < 0:
                q = q[::-1]
            pockets.append({"depth": g, "outline": q, "S": Sc})
    outer = []                                                # a loop inside another at its depth is a hole in it
    for pk in pockets:
        hosts = [o for o in pockets if o is not pk and o["depth"] == pk["depth"] and C.inside(pk["outline"][:1], o["outline"])[0]]
        if len(hosts) > 1:
            raise ValueError("fill pocket loops nested more than one deep at %s" % (pk["outline"][0],))
        if hosts:
            hosts[0].setdefault("holes", []).append(pk["outline"][::-1])
        else:
            outer.append(pk)
    pockets = outer
    squared = 0
    for pk in pockets:
        taken = {(round(p[0], 6), round(p[1], 6)) for lp in [pk["outline"]] + pk.get("holes", []) for p in lp}
        pk["outline"], n = square_corners(pk["outline"], pk["depth"], f, X, Y, pk["S"], taken, tau)
        squared += n
        hs = []
        for hl in pk.get("holes", []):
            h2, n = square_corners(hl, pk["depth"], f, X, Y, pk["S"], taken, tau)
            hs.append(h2)
            squared += n
        if hs:
            pk["holes"] = hs
    P_all = np.column_stack([X.ravel(), Y.ravel()])
    for pk in pockets:
        loops = [pk["outline"]] + pk.get("holes", [])
        r = np.minimum.reduce([BS.seg_dist(X, Y, lp, closed=True) for lp in loops])
        ins = C.inside(P_all, pk["outline"])
        for hl in pk.get("holes", []):
            ins &= ~C.inside(P_all, hl)
        r[ins.reshape(X.shape)] = 0.0
        np.maximum(cur, np.clip(pk["depth"] - BS.T2.prof(r), 0.0, None), out=cur)
    # the edge tools: lazy greedy over the remaining centres, most residual removed first
    cand = useful & ~core_all
    rows, cols = np.nonzero(cand)
    tool = np.where(BS._FOOT, 0.0, -np.inf)

    def cut_at(r, c):
        return t[r, c] - np.where(BS._FOOT, -BS._STRUCT, np.inf)

    def win(r, c):
        return slice(max(r - K, 0), min(r + K + 1, H)), slice(max(c - K, 0), min(c + K + 1, W))

    def crop(r, c, a):
        r0, c0 = r - K, c - K
        sl = win(r, c)
        return a[sl[0].start - r0:sl[0].stop - r0, sl[1].start - c0:sl[1].stop - c0]

    def score(r, c):
        sl = win(r, c)
        add = np.clip(np.minimum(crop(r, c, cut_at(r, c)), f[sl]) - cur[sl], 0.0, None)
        return float((add * ((f[sl] - cur[sl]) > tau)).sum())
    import heapq
    heap = [(-score(r, c), r, c) for r, c in zip(rows, cols)]
    heapq.heapify(heap)
    chosen = []
    while heap and (f - cur).max() > tau:
        s, r, c = heapq.heappop(heap)
        s2 = score(r, c)
        if s2 <= 0:
            continue
        if heap and -s2 > heap[0][0] + 1e-12:
            heapq.heappush(heap, (-s2, r, c))
            continue
        sl = win(r, c)
        cur[sl] = np.maximum(cur[sl], np.clip(crop(r, c, cut_at(r, c)), 0.0, None))
        chosen.append((r, c, float(t[r, c])))
    # each chosen centre runs on, straight, through centres that take its depth too: a line, or a plunge
    taken = set()
    moves, split = [], 0
    for r, c, lev in sorted(chosen, key=lambda q: -q[2]):
        if (r, c) in taken:
            continue
        best = [(r, c)]
        for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            run = [(r, c)]
            for sgn in (1, -1):
                k = 1
                while True:
                    rr, cc = r + sgn * k * dr, c + sgn * k * dc
                    if not (0 <= rr < H and 0 <= cc < W) or not useful[rr, cc] or t[rr, cc] < lev - 1e-9:
                        break
                    run.append((rr, cc))
                    k += 1
            run.sort()
            if len(run) > len(best):
                best = run
        ends = [best[0], best[-1]]
        for rr, cc, l2 in chosen:
            if (rr, cc) in best and l2 <= lev + 1e-9:
                taken.add((rr, cc))
        xy = [(float(X[a, b]), float(Y[a, b])) for a, b in ends]
        if ends[0] == ends[1]:
            xy = xy[:1]
        mv = {"kind": "line" if len(xy) == 2 else "plunge", "depth": lev, "pts": np.asarray(xy)}
        if mv["kind"] == "line" and (T2_field(X, Y, mv["pts"], lev) - f).max() > tau:
            split += 1                                 # between the centres the line would cut past the map: a plunge at each
            moves += [{"kind": "plunge", "depth": lev, "pts": np.asarray([(float(X[a, b]), float(Y[a, b]))])} for a, b in best]
            continue
        moves.append(mv)
    for mv in moves:
        np.maximum(cur, T2_field(X, Y, mv["pts"], mv["depth"]), out=cur)
    # which pocket each fill belongs to: the one at its depth whose outline is nearest its centre
    owner = []
    for fl in fills:
        best, bk = np.inf, None
        for k, pk in enumerate(pockets):
            if abs(pk["depth"] - fl["d"]) > 1e-7:
                continue
            q = np.asarray([[fl["x"], fl["y"]]])
            dd = 0.0 if C.inside(q, pk["outline"])[0] else float(BS.seg_dist(q[:, 0], q[:, 1], pk["outline"], closed=True)[0])
            if dd < best:
                best, bk = dd, k
        owner.append((bk, best))
    stats = {"tool_centres_in_the_fills": int(useful.sum()),
             "of_them_at_a_fill_floor_depth_in_pockets": int(core_all.sum()),
             "pocket_diagonals_sent_round_their_inner_corner": squared,
             "edge_tools_chosen": len(chosen), "edge_moves": len(moves), "edge_lines_split_into_plunges": split,
             "map_deeper_than_moves_max_mm": round(float((f - cur).max()), 4),
             "moves_deeper_than_map_max_mm": round(float((cur - f).max()), 4),
             "tolerance_mm": tau}
    if (f - cur).max() > tau or (cur - f).max() > tau:
        raise SystemExit("%s: the fill moves miss the map by more than %.3f mm: %s" % (face.cover, tau, stats))
    return pockets, moves, owner, stats


# =================================================================== one cover
def stroke_record(face, e):
    rec = {"kind": e["kind"], "tag": e["tag"], "tool": "T2", "depth": round(float(e["d"]), ROUND)}
    if "capped_from" in e:
        rec["capped_from_depth"] = e["capped_from"]
    rec.update(pts_record(face, e["pts"]))
    if e["kind"] == "line":
        rec["closed"] = bool(np.hypot(*(np.asarray(e["pts"][0]) - e["pts"][-1])) < 1e-9)
    if e["kind"] == "vcarve":
        rec["core"] = rnd(e["core"])
        rec["room_at_core"] = round(float(e["room"]), ROUND)
        rec["depth_reached"] = round(float(e["reach"]), ROUND)
        paths, floor = vcarve_t2(e)
        rec["t2_paths"] = [pts_record(face, p[:, :2], p[:, 2]) for p in paths]
        rec["t2_floor_outline"] = pts_record(face, floor, np.full(len(floor), e["d"])) if floor is not None else None
    return rec


def mirror_el(e, w):
    e2 = dict(e)
    e2["pts"] = [(w - x, y) for (x, y) in e["pts"]]
    if e["kind"] in ("pocket", "vcarve"):
        e2["pts"] = e2["pts"][::-1]
    if "core" in e:
        e2["core"] = (w - e["core"][0], e["core"][1])
    return e2


def cover_record(face, els, fills, pockets, moves, owner, stats, png, mirrored_from=None):
    w = face.w
    mx = (lambda a: np.column_stack([w - a[:, 0], a[:, 1]])[::-1]) if mirrored_from else (lambda a: a)
    mp = (lambda a: np.column_stack([w - a[:, 0], a[:, 1]])) if mirrored_from else (lambda a: a)
    rec = {"stl": face.stl + ".stl", "map_png": png, "frame": frame(face)}
    if mirrored_from:
        rec["mirrored_from"] = mirrored_from
    rec["strokes"] = [stroke_record(face, e) for e in els]
    pk_rec = []
    for k, pk in enumerate(pockets):
        q = mx(pk["outline"])
        pk_rec.append({"depth": round(pk["depth"], ROUND), "tool": "T2",
                       "tool_centre_outline": pts_record(face, q, np.full(len(q), pk["depth"])),
                       "tool_centre_holes": [pts_record(face, mx(h), np.full(len(h), pk["depth"])) for h in pk.get("holes", [])],
                       "fills": [i for i, (o, _d) in enumerate(owner) if o == k]})
    fl_rec = []
    for i, fl in enumerate(fills):
        x = w - fl["x"] if mirrored_from else fl["x"]
        fl_rec.append({"kind": fl["kind"], "centre": [round(x, ROUND), round(fl["y"], ROUND)],
                       "floor_depth": round(fl["d"], ROUND), "wood_cut_mm2": round(fl["area"], ROUND),
                       "pocket": owner[i][0], "centre_to_pocket_outline_mm": round(owner[i][1], ROUND)})
    rec["land_fills"] = fl_rec
    rec["land_fill_pockets"] = pk_rec
    rec["land_fill_edge_moves"] = [dict({"kind": mv["kind"], "tool": "T2", "depth": round(mv["depth"], ROUND)},
                                        **pts_record(face, mp(mv["pts"]))) for mv in moves]
    rec["land_fill_stats"] = stats
    return rec


def main():
    t_start = time.time()
    out = {
        "about": ("The band covers' star chart (stars without a border, chosen 2026-12-02) as T2 moves, for the CAD "
                  "(band_stars_cad.py) and for CAM. Written by band_stars_strokes.py from band_stars.design() and land_rule(). "
                  "README.md, 'Band covers: stars in CAD', explains every record."),
        "tool": {"name": "T2", "desc": BS.T2.desc, "tip_flat_mm": 2 * TIP_R, "half_angle_deg": 15.0,
                 "width_at_surface": "0.3 + 0.536 x depth", "profile": "depth under the point = d - max(r - 0.15, 0) / tan 15"},
        "mapping": ("map x, y in mm on the outer face unrolled (x along the face's own arc, y up). For a cover: "
                    "s = s_ref_mm - x is arc length along the outer face (w_face_mm out from the skin line) from the forehead "
                    "centre; t is the ellipse parameter with that arc length, the skin line being E(t) = (head_a sin t, head_b cos t); "
                    "N(t) = (head_b sin t, head_a cos t) normalised is the outward normal. A point at depth d under the face is "
                    "E(t) + (w_face_mm - d) N(t), at band z = y + z0_mm. band_xyz are on the face, band_xyz_floor at the move's depth, "
                    "normal is N(t). Depth is along that normal, as headband._radial_w measures it."),
        "kinds": {"line": "the T2 along the polyline at one depth (closed: the first point repeats)",
                  "plunge": "one plunge at depth",
                  "pocket": "the T2's centre covers the polygon at depth (flat floor)",
                  "vcarve": ("the polygon carved to its own width, no deeper than depth: t2_paths are the T2's tip along each "
                             "corner's medial line (map_xyd gives the depth at each point, linear between), t2_floor_outline the "
                             "region of tool centres that go the full depth (null if none)")},
        "land_fills_note": ("The land rule's fills (band_stars land_rule) are in the map, not among the strokes. Each fill belongs "
                            "to a pocket: the T2's centre covers tool_centre_outline at the pocket's depth. land_fill_edge_moves "
                            "are the short lines and plunges round the pockets' edges that the map's own pixel-centre cuts need."),
        "covers": {},
    }
    for cover, (mir, bolts, t0, t1) in BS.covers().items():
        spec = BS.SPECS[cover]
        sideR = "_R" if mir else ""
        face = BS.Face(cover + sideR, "wood_" + cover + sideR, bolts, symmetric=not mir)
        plan, lay = BS.design(face, spec)
        figs = [(fg["centre"][0], fg["centre"][1], fg["points"], fg["reach"]) for fg in lay["figures"] if "R" in fg]
        if not mir:
            figs += [(face.w - x, y, n, rr) for (x, y, n, rr) in figs]
        f0 = BS.render(face, plan.els)
        f, fills = BS.land_rule(face, f0, figs)
        stem = "band_stars_" + cover + sideR
        png = np.asarray(Image.open(os.path.join(HERE, stem + ".png"))).astype(np.int64)
        v = np.where(face.face, np.round(65535 * (1 - np.clip(f, 0, BS.BLACK) / BS.BLACK)), 65535).astype(np.int64)
        if not (png.shape == v.shape and (png == v).all()):
            raise SystemExit("%s: the map does not come out as %s.png; rerun band_stars.py first" % (cover, stem))
        pockets, moves, owner, stats = fill_moves(face, f, f0, fills)
        out["covers"][cover + sideR] = cover_record(face, plan.els, fills, pockets, moves, owner, stats, stem + ".png")
        print("%-20s %3d strokes  %2d fills  %2d pockets  %3d edge moves  map deeper by %.4f, moves deeper by %.4f" % (
            cover + sideR, len(plan.els), len(fills), len(pockets), len(moves),
            stats["map_deeper_than_moves_max_mm"], stats["moves_deeper_than_map_max_mm"]), flush=True)
        if not mir:
            continue
        faceL = BS.Face(cover + "_L", "wood_" + cover + "_L", [-b for b in bolts])
        elsL = [mirror_el(e, face.w) for e in plan.els]
        out["covers"][cover + "_L"] = cover_record(faceL, elsL, fills, pockets, moves, owner, stats,
                                                   "band_stars_" + cover + "_L.png", mirrored_from=cover + "_R")
        print("%-20s the _R strokes mirrored, x -> %.2f - x" % (cover + "_L", face.w), flush=True)
    with open(OUT, "w") as fh:
        json.dump(out, fh, indent=1)
    print("wrote %s in %.0f s" % (OUT, time.time() - t_start))


if __name__ == "__main__":
    main()
