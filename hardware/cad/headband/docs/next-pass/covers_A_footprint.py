"""Band covers A against E's and the plain covers' footprints, and in the crown.

Read only on everything it touches; writes nothing. docs/next-pass.md, "Built
2026-12-01: band covers A, the hub covers' style", has the results.

1. Footprint. Each cover's outline seen along its milling axis d (the STL's
   silhouette on a 0.05 grid, one grid for all three shapes): where A reaches
   past E, and past the plain cover, how far, and how close to the cover's ends,
   where the band hardware is (the saddle's lobe at plate1's front end, the
   elastic anchor at plate2's and plate1_short's back end, the next arch's arm).
2. The ear dock's front finger (ear_dock.py: FRONT_FINGER_W0 = the cover's top,
   11.7, plus 0.2; FINGER_T 1.4 on the anchor's front face): the cover's highest
   point within 1.6 of the anchor's front face, along the band.
3. The crown: plate1 and plate2 (A and E) against the master's four aluminium
   arms with their rings and an envelope of each cup and stone, both hub covers
   A, and the saddle, all from master/tools/cap_shapes.py imported read only.
   Least distance from the cover's triangles sampled every 0.1 mm. About 4 min.

Needs numpy, scipy and PIL, so the gaze venv:
    ~/.local/share/crown-gaze-venv/bin/python -I covers_A_footprint.py [--a DIR] [--e DIR] [--plain DIR]
"""
import argparse
import importlib.util
import math
import os
import struct
import sys

sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.normpath(os.path.join(HERE, "..", "..", "stl"))
CAPS_PY = os.path.normpath(os.path.join(HERE, "..", "..", "..", "master", "tools", "cap_shapes.py"))
ap = argparse.ArgumentParser()
ap.add_argument("--a", default=STL)
ap.add_argument("--e", default=os.path.join(STL, "before_cover_A"))
ap.add_argument("--plain", default=os.path.join(STL, "before_cover_E"))
ap.add_argument("--zone", type=float, default=6.0, help="how far in from each end counts as near the hardware")
ARGS = ap.parse_args()

sp = importlib.util.spec_from_file_location("cap_shapes_readonly", CAPS_PY)
cs = importlib.util.module_from_spec(sp)
sp.loader.exec_module(cs)
HB = cs.HB
TOP = HB["BAND_H"] / 2 + HB["WOOD_GAP"] + HB["WOOD_FLANGE_T"]
H = 0.05


def load(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    rec = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype(
        [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return rec["v"].astype(float)


def sample(T, step, seed=1):
    rng = np.random.default_rng(seed)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    k = np.maximum(2, np.ceil(2.0 * area / (step * step))).astype(int)
    idx = np.repeat(np.arange(len(T)), k)
    r1, r2 = rng.random(len(idx)), rng.random(len(idx))
    f = r1 + r2 > 1
    r1[f], r2[f] = 1 - r1[f], 1 - r2[f]
    return np.vstack([a[idx] + r1[:, None] * (b - a)[idx] + r2[:, None] * (c - a)[idx], T.reshape(-1, 3)])


def mask(T, e, box):
    u0, z0, nu, nz = box
    U = T[:, :, 0] * e[0] + T[:, :, 1] * e[1]
    img = Image.new("L", (nu, nz), 0)
    dr = ImageDraw.Draw(img)
    for uu, zz in zip((U - u0) / H, (T[:, :, 2] - z0) / H):
        dr.polygon(list(zip(uu, zz)), fill=1)
    return ndi.binary_fill_holes(np.asarray(img, bool).T)


COVERS = []
for keep in (True, False):
    for t0, t1, ts, nm, mir, ends in HB["wood_covers"](keep, with_ends=True):
        tag = nm if keep or nm == "keystone" else nm + "_short"
        if tag in [c[0] for c in COVERS]:
            continue
        COVERS.append((tag, t0, t1, ts, ends))


def fname(tag):
    return "wood_%s.stl" % tag if tag == "keystone" else "wood_%s_R.stl" % tag


# --- 1. footprint -------------------------------------------------------------
print("1. footprint along d (A against E and the plain cover; 0.05 grid; +z up, u along the chord):")
for tag, t0, t1, ts, ends in COVERS:
    e, d = HB["cover_axes"](t0, t1)
    Ts = {k: load(os.path.join(dd_, fname(tag))) for k, dd_ in (("A", ARGS.a), ("E", ARGS.e), ("P", ARGS.plain))}
    U = np.concatenate([T[:, :, 0].ravel() * e[0] + T[:, :, 1].ravel() * e[1] for T in Ts.values()])
    Z = np.concatenate([T[:, :, 2].ravel() for T in Ts.values()])
    u0, z0 = U.min() - 1.0, Z.min() - 1.0
    box = (u0, z0, int((U.max() - u0 + 1) / H) + 1, int((Z.max() - z0 + 1) / H) + 1)
    M = {k: mask(T, e, box) for k, T in Ts.items()}
    us = u0 + (np.arange(box[2]) + 0.5) * H
    zs = z0 + (np.arange(box[3]) + 0.5) * H
    iu = np.where(M["A"].any(1))[0]
    ua, ub = us[iu.min()], us[iu.max()]
    if not ends[1]:   # an anchor end: ub is the anchor's front face, at the flange's inner face
        ta_ = HB["theta_at_arc"](HB["v3_plan"](tag != "plate1_short")[1] - HB["END_BOSS_ARC"], 0.0, 1.0)
        p = HB["_at"](ta_, HB["BAND_T"] - HB["WOOD_FLANGE_D"])
        ub = p[0] * e[0] + p[1] * e[1]

    def top_of(m):
        out = np.full(len(us), np.nan)
        rows = np.where(m.any(1))[0]
        out[rows] = [zs[np.where(m[i])[0].max()] for i in rows]
        return out
    over_E = M["A"] & ~M["E"]
    over_P = M["A"] & ~M["P"]
    reach_E = ndi.distance_transform_edt(~M["E"]) * H      # how far a pixel lies outside E's outline
    reach_P = ndi.distance_transform_edt(~M["P"]) * H
    lo_zone = (us < ua + ARGS.zone)[:, None]
    hi_zone = (us > ub - ARGS.zone)[:, None]
    below = (zs < TOP - 0.1)[None, :]

    def most(r, m):
        return float(r[m].max()) if m.any() else 0.0
    print("  %-13s u %.2f to %.2f; A outside E: %.1f mm2, reaching %.2f at most; within %.0f of the lo / hi end"
          " %.2f / %.2f mm2, reaching %.2f / %.2f; below z %.1f %.2f mm2, reaching %.2f"
          % (tag, ua, ub, over_E.sum() * H * H, most(reach_E, over_E), ARGS.zone,
             (over_E & lo_zone).sum() * H * H, (over_E & hi_zone).sum() * H * H,
             most(reach_E, over_E & lo_zone), most(reach_E, over_E & hi_zone), TOP - 0.1,
             (over_E & below).sum() * H * H, most(reach_E, over_E & below)))
    print("  %-13s A outside the plain cover: %.1f mm2 (%.1f of it below z %.1f, the 4.0 overhangs E has too);"
          " within %.0f of the hi end %.2f mm2, reaching %.2f; E outside A (its crests) %.1f mm2"
          % ("", over_P.sum() * H * H, (over_P & below).sum() * H * H, TOP - 0.1, ARGS.zone,
             (over_P & hi_zone).sum() * H * H, most(reach_P, over_P & hi_zone), (M["E"] & ~M["A"]).sum() * H * H))
    for zn, zm in (("lo", lo_zone), ("hi", hi_zone)):
        ii = np.argwhere(over_E & zm & (reach_E > 0.1))
        if len(ii):
            print("  %-13s %s end: A reaches past E by more than 0.1 only from u %.2f to %.2f (%.2f to %.2f in"
                  " from the end), z %.2f to %.2f" % (
                      "", zn, us[ii[:, 0]].min(), us[ii[:, 0]].max(),
                      min(abs(us[ii[:, 0]] - (ua if zn == "lo" else ub))),
                      max(abs(us[ii[:, 0]] - (ua if zn == "lo" else ub))), zs[ii[:, 1]].min(), zs[ii[:, 1]].max()))


# --- 2. the ear dock's front finger --------------------------------------------
print()
print("2. the cover's highest point within 1.6 of the anchor's front face, along the band (ear_dock's front"
      " finger: from z %.1f up, 1.4 thick, 0.1 off the face):" % (TOP + 0.2))
for tag, t0, t1, ts, ends in COVERS:
    if ends[1]:
        continue
    end_s = HB["v3_plan"](tag != "plate1_short")[1]
    th = HB["theta_at_arc"](end_s - HB["END_BOSS_ARC"], 0.0, 1.0)
    P0 = np.array(HB["ellipse_point"](th))
    tv = np.array(HB["ellipse_tangent"](th))
    row = []
    for k, dd_ in (("A", ARGS.a), ("E", ARGS.e)):
        Q = sample(load(os.path.join(dd_, fname(tag))), 0.05)
        dist = -((Q[:, :2] - P0) @ tv)          # in front of the face, toward the cover
        near = dist < 1.6
        row.append("%s %.3f (nearest point %.3f off the face)" % (k, Q[near, 2].max(), dist.min()))
    print("  %-13s %s" % (tag, ";  ".join(row)))

# --- 3. the crown ---------------------------------------------------------------
print()
print("3. in the crown: least distance from plate1 and plate2 (_R; _L is the mirror) to the master's parts:")
parts = {}
arms = []
for (name, kind, side, colour) in cs.FM["ARMS"]:
    arms.append(cs.nat_to_band(cs.arm_points(kind, side, 0.15)[0]))
    g, m, ring = cs.arm_local_mask(kind, 1.0)
    a0 = cs.arm_to_native(kind, side, np.zeros(1), np.zeros(1), np.zeros(1))[0]
    axis = (cs.arm_to_native(kind, side, np.zeros(1), np.zeros(1), np.ones(1))[0] - a0) @ cs.EYE_B
    axis /= np.linalg.norm(axis)
    rc = cs.nat_to_band(cs.arm_to_native(kind, side, np.array([ring[0]]), np.array([ring[1]]),
                                         np.array([cs.FM["ARM_T"]])))[0]
    hgt = cs.FM["CUP_FLOOR"] + 1.0 + cs.FM["STONES"][colour][2]
    b1 = np.cross(axis, [0.0, 0.0, 1.0]) if abs(axis[2]) < 0.9 else np.cross(axis, [1.0, 0.0, 0.0])
    b1 /= np.linalg.norm(b1)
    b2 = np.cross(axis, b1)
    r0 = cs.FM["RING_OD"] / 2
    q = []
    for hh in np.arange(0.0, hgt + 1e-6, 0.15):        # the cup and stone's envelope: a cylinder
        for a in np.linspace(0, 2 * math.pi, int(2 * math.pi * r0 / 0.15), endpoint=False):
            q.append(rc + axis * hh + r0 * (math.cos(a) * b1 + math.sin(a) * b2))
    for rr in np.arange(0.0, r0, 0.15):
        for a in np.linspace(0, 2 * math.pi, max(6, int(2 * math.pi * rr / 0.15)), endpoint=False):
            q.append(rc + axis * hgt + rr * (math.cos(a) * b1 + math.sin(a) * b2))
    arms.append(np.array(q))
parts["arms, rings, cups and stones"] = np.vstack(arms)
hub = cs.hub_body("A", cs.DIALS, 0.15)[:4]
hp, _n = cs.surface_points(*hub)
parts["hub covers A"] = np.vstack([cs.nat_to_band(hp), cs.nat_to_band(hp * np.array([1, -1, 1]))])
sv, xs, ys, zs_ = cs.replay_voxels(cs.FM["saddle_body"], (), (-50, 50, 70, 125, -13, 13), 0.25)
idx = np.argwhere(sv & ~ndi.binary_erosion(sv))
parts["saddle"] = np.stack([xs[idx[:, 0]], ys[idx[:, 1]], zs_[idx[:, 2]]], 1)
trees = {k: cKDTree(v) for k, v in parts.items()}
for tag in ("plate1", "plate2"):
    for k, dd_ in (("E", ARGS.e), ("A", ARGS.a)):
        Q = sample(load(os.path.join(dd_, fname(tag))), 0.1)
        res = []
        for pk, tr in trees.items():
            dd, j = tr.query(Q, distance_upper_bound=30.0)
            i = int(np.argmin(dd))
            res.append("%s %s" % (pk, "%.2f (cover at %s)" % (dd[i], np.round(Q[i], 1)) if np.isfinite(dd[i])
                                  else "over 30"))
        print("  %-7s %s: %s" % (tag, k, ";  ".join(res)))
