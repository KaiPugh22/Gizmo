"""Checks on the covers and pad cap as built on 2026-11-27 (next-pass.md, last section).

Read-only on the generator: imports headband.py, never calls main(). Reads the
cover STLs main() wrote to ../../stl. Writes nothing. Covers the short band's
own plate1 cover and each cover against its band (added with the fixes of
2026-11-28).
    ~/.local/share/crown-cad/bin/python -I cover_check.py

Since the band covers E (2026-11-29, next-pass.md, "Built 2026-11-29: band
covers E") it also measures the gap to the elastic anchor, the arms' least gap
at +-20 deg, the outline seen along each cover's milling axis against the
design's (master/caps_design.json, read only), the hood kerf's ends, and the
rounds as built. To check today's plain covers instead:
    ~/.local/share/crown-cad/bin/python -I cover_check.py --shape "" --stl ../../stl/before_cover_E

Since the band covers A (2026-12-01, next-pass.md, "Built 2026-12-01: band
covers A, the hub covers' style"), with WOOD_SHAPE "A" the outline is checked
against the plan's own segments instead of the E design, and the rounds and
the top's arc are read back. E as it was:
    ~/.local/share/crown-cad/bin/python -I cover_check.py --shape E --stl ../../stl/before_cover_A
"""
import argparse
import importlib.util
import json
import math
import os
import struct
import sys

sys.dont_write_bytecode = True
import numpy as np
from build123d import Axis, Cone, Cylinder, Plane, Pos, Vector, Align, mirror

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, "..", "..", "headband.py"))
STL = os.path.normpath(os.path.join(HERE, "..", "..", "stl"))
CAPS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "master", "caps_design.json"))
_ap = argparse.ArgumentParser()
_ap.add_argument("--shape", default=None, help="override headband.WOOD_SHAPE ('', 'E' or 'A')")
_ap.add_argument("--stl", default=STL, help="where the cover STLs are read from")
_ap.add_argument("--fast", action="store_true", help="skip the slow arm-turn search")
ARGS = _ap.parse_args()
STL = os.path.abspath(ARGS.stl)
sp = importlib.util.spec_from_file_location("headband", SRC)
hb = importlib.util.module_from_spec(sp)
sp.loader.exec_module(hb)
if ARGS.shape is not None:
    hb.WOOD_SHAPE = ARGS.shape
print("WOOD_SHAPE %r, STLs from %s" % (hb.WOOD_SHAPE, STL))

INNER_H = hb.BAND_H + 2 * hb.WOOD_GAP
OUTER_W = hb.BAND_T + hb.WOOD_T
BOSS_W = hb.BAND_T + hb.PIVOT_BOSS_T


def vol(a, b):
    try:
        return (a & b).volume
    except Exception:
        return 0.0


def frame(ta):
    return hb.ellipse_point(ta), hb.ellipse_normal(ta), hb.ellipse_tangent(ta)


def groove_solids(t0, t1, ta):
    """The lead groove's two parts near one arm, rebuilt the way the generator cuts them."""
    e, d = hb.cover_axes(t0, t1)
    (px, py), (nx, ny), (tx, ty) = frame(ta)
    fw = hb._floor_w(ta)
    h = hb.WOOD_PIVOT_NOTCH / 2.0
    xs = [(px + tx * v + nx * w) * e[0] + (py + ty * v + ny * w) * e[1]
          for v in (-h, h) for w in (hb.BAND_T, fw)]
    z0, z1 = INNER_H / 2.0 - hb.WIRE_GROOVE_H, INNER_H / 2.0
    over = (hb._slab(e, min(xs), max(xs), z0, z1)
            & hb._layer(ta, fw, fw + hb.WIRE_GROOVE_D, z0, z1))
    face = hb._ring(t0, t1, hb.BAND_T, hb.BAND_T + hb.WIRE_GROOVE_D, z0, z1)
    return over, face


def bolt_head(ta, q):
    """A DIN 7991 M3 head (6.0, 90 deg) on the arm's own axis, top q under the roof face."""
    (px, py), (nx, ny), _ = frame(ta)
    w = OUTER_W - q
    pl = Plane(origin=Vector(px + nx * w, py + ny * w, 0.0), z_dir=Vector(nx, ny, 0),
               x_dir=Vector(0, 0, -1))
    return pl * Pos(0, 0, -1.5) * Cone(1.5, 3.0, 1.5, align=(Align.CENTER, Align.CENTER, Align.MIN))


def shank(ta):
    (px, py), (nx, ny), _ = frame(ta)
    pl = Plane(origin=Vector(px, py, 0.0), z_dir=Vector(nx, ny, 0), x_dir=Vector(0, 0, -1))
    return pl * Cylinder(1.5, OUTER_W - 1.5, align=(Align.CENTER, Align.CENTER, Align.MIN))


covers = {nm: (t0, t1, ts) for t0, t1, ts, nm, mir in hb.wood_covers(True)}
long_names = list(covers)
for t0, t1, ts, nm, mir in hb.wood_covers(False):  # the short band's own covers, as main() exports them
    if not any(abs(t0 - a) < 1e-6 and abs(t1 - b) < 1e-6 for a, b, _ in covers.values()):
        covers[nm + "_short"] = (t0, t1, ts)
short_names = [nm for nm in covers if nm.endswith("_short")]
snapped = {nm: [hb._arm_theta(t) for t in ts] for nm, (t0, t1, ts) in covers.items()}
built = {nm: hb.build_wood_cover(t0, t1, ts, nm) for nm, (t0, t1, ts) in covers.items()}

# --- 1. one solid; 2. bolts; 3. countersink ---------------------------------
print("covers: WOOD_T %.1f, notch %.0f, csk %.1f, bolt M3 csk" % (hb.WOOD_T, hb.WOOD_PIVOT_NOTCH, hb.WOOD_CSK_D))
for nm, cv in built.items():
    print("  %-9s solids %d  valid %s  volume %.0f mm3" % (nm, len(cv.solids()), cv.is_valid, cv.volume))
print("bolt on its own axis (the nut's), M3 shank 3.0 and head 6.0:")
for nm, (t0, t1, ts) in covers.items():
    for ta in snapped[nm]:
        hit = vol(built[nm], shank(ta))
        lo, hi = -3.0, 2.0
        for _ in range(20):
            q = (lo + hi) / 2.0
            if vol(built[nm], bolt_head(ta, q)) > 1e-4:
                hi = q
            else:
                lo = q
        (px, py), (nx, ny), (tx, ty) = frame(ta)
        rim = []
        for k in range(36):
            a = 2 * math.pi * k / 36
            w = OUTER_W - lo
            p = (px + nx * w + tx * 3.0 * math.cos(a), py + ny * w + ty * 3.0 * math.cos(a))
            rim.append(hb._radial_w(p, ta) - OUTER_W)
        print("  %-9s theta %5.1f  shank in wood %.4f mm3  head centre %.2f under the face,"
              " rim %+.2f to %+.2f (+ = proud)" % (nm, ta, hit, lo, min(rim), max(rim)))
for t in (hb.PAD_CAP_T, hb.PAD_CAP_CENTRE_T):
    cap = hb.build_pad_cap(t)
    print("pad cap: %.1f thick, %d solid, %.2f mm under its countersink"
          % (t, len(cap.solids()), t - (hb.WOOD_CSK_D - hb.WOOD_BOLT_D) / 2))

# --- 3b. each cover on its own band, and on the other one ------------------
print()
print("cover in the band (mm3; the long band's covers on band_v3_long, the short band's on band_v3_short):")
bands = {tag: hb.build_band_v3(keep)[0] for keep, tag in ((True, "long"), (False, "short"))}
fits = {"long": long_names,
        "short": [n for n in long_names if n + "_short" not in covers] + short_names}
for tag, names in fits.items():
    for nm in names:
        cv = built[nm]
        both = [cv] if nm == "keystone" else [cv, mirror(cv, about=Plane.YZ)]
        print("  %-14s on band_v3_%-5s %s" % (nm, tag, " / ".join("%.3f" % vol(b, bands[tag]) for b in both)))
for nm in short_names:  # the defect this fixes: the long cover on the short band
    base = nm[:-len("_short")]
    print("  (%s on band_v3_short, not used there: %.3f)" % (base, vol(built[base], bands["short"])))
# handoff.md item 13: the last cover's end face against the elastic anchor
print("least gap from the last cover to its band's elastic anchor (the anchor boss alone, BRepExtrema):")
for keep, tag in ((True, "long"), (False, "short")):
    _pl, end_s = hb.v3_plan(keep)
    boss_t = hb.theta_at_arc(end_s - hb.END_BOSS_ARC, 0.0, 1.0)
    boss = hb.swept_bar(boss_t, hb.theta_at_arc(end_s, 0.0, 1.0), hb.END_BOSS_H,
                        hb.BAND_T - 0.4, hb.ARRIS_R)
    for nm in fits[tag]:
        if abs(covers[nm][1] - boss_t) < 1e-6:
            print("  %-14s band_v3_%-5s %.3f mm, overlap %.3f mm3"
                  % (nm, tag, built[nm].distance_to(boss), vol(built[nm], boss)))

# --- 4. arm turn ----------------------------------------------------------
print()
print("arm turn about its bolt before it touches the cover (3D booleans, _petg arm):")
jobs = []
for nm in covers:
    for ta in covers[nm][2]:
        jobs.append((nm, ta))
for nm, ta in jobs:
    name = min(hb.ARMS, key=lambda n: abs(hb.ARMS[n]["theta"] - abs(ta)))
    spec = hb.ARMS[name]
    spec["_name"] = name
    cv = Pos(0, 0, hb.BAND_Z) * built[nm]
    (px, py), (nx, ny), _ = frame(spec["theta"])
    ax = Axis((px + nx * hb.BAND_T, py + ny * hb.BAND_T, hb.BAND_Z), (nx, ny, 0))
    res = []
    lim = ["-", "-"]
    for mat in ("petg", "pla"):
        arm = hb.place_on_band(hb.build_arm(spec, mat), spec, side=+1)
        at0 = vol(cv, arm)
        at20 = [vol(cv, arm.rotate(ax, s * 20.0)) for s in (+1, -1)]
        res.append((mat, at0, at20))
        if mat == "petg" and not ARGS.fast:
            lim = []
            for s in (+1, -1):
                lo, hi = 0.0, 45.0
                if vol(cv, arm.rotate(ax, s * hi)) < 1e-3:
                    lim.append(">45")
                    continue
                for _ in range(8):
                    m = (lo + hi) / 2.0
                    if vol(cv, arm.rotate(ax, s * m)) < 1e-3:
                        lo = m
                    else:
                        hi = m
                lim.append("%.1f" % lo)
    print("  %-13s on %-12s free to +%s / -%s deg" % (name, nm, lim[0], lim[1])
          + "".join("   %s: overlap at 0 %.3f, at +-20 %.3f / %.3f mm3" % (m, a, b[0], b[1])
                    for m, a, b in res))

# --- 5. the groove -----------------------------------------------------------
print()
print("lead groove: %.1f deep x %.1f tall, z %.1f to %.1f (%d leads of %.1f, UNMEASURED)"
      % (hb.WIRE_GROOVE_D, hb.WIRE_GROOVE_H, INNER_H / 2 - hb.WIRE_GROOVE_H, INNER_H / 2,
         hb.WIRE_LEADS, hb.WIRE_LEAD_D))
for nm, ta in jobs:
    name = min(hb.ARMS, key=lambda n: abs(hb.ARMS[n]["theta"] - abs(ta)))
    spec = hb.ARMS[name]
    t0, t1, _ = covers[nm]
    ta = spec["theta"]
    fw = hb._floor_w(ta)
    over, face = groove_solids(t0, t1, ta)
    arm = hb.place_on_band(hb.build_arm(spec, "petg"), spec, side=+1)
    (px, py), (nx, ny), (tx, ty) = frame(ta)
    ax = Axis((px + nx * hb.BAND_T, py + ny * hb.BAND_T, hb.BAND_Z), (nx, ny, 0))
    g = Pos(0, 0, hb.BAND_Z) * over
    arm_hit = max(vol(g, arm.rotate(ax, a)) for a in (-20.0, 0.0, 20.0))
    head_hit = vol(over + face, bolt_head(ta, 0.2)) + vol(over + face, shank(ta))
    h = hb.WOOD_PIVOT_NOTCH / 2.0
    corner = max(hb._radial_w((px + tx * v + nx * (fw + hb.WIRE_GROOVE_D),
                               py + ty * v + ny * (fw + hb.WIRE_GROOVE_D)), ta)
                 for v in (-h, h))
    floor = max(hb._radial_w((px + tx * v + nx * fw, py + ty * v + ny * fw), ta)
                for v in (-h, h))
    print("  %-13s on %-12s floor %.1f, %.2f out at the notch walls; arm (-20/0/+20) in the groove"
          " over the notch %.3f mm3, bolt in groove %.3f mm3; at the notch walls, wood behind the"
          " groove %.2f, behind the hood kerf %.2f"
          % (name, nm, fw, floor, arm_hit, head_hit, OUTER_W - corner,
             OUTER_W - hb.WOOD_KERF_D - floor))


def crossings(cv, th, z):
    """Where a ray along the band's normal at theta, height z, enters and leaves the wood."""
    p = np.array(hb.ellipse_point(th))
    n = np.array(hb.ellipse_normal(th))
    o = p - n * 20.0
    pts = cv.find_intersection_points(Axis((o[0], o[1], z), (n[0], n[1], 0)))
    pts = [q[0] if isinstance(q, tuple) else q for q in pts]
    return sorted(set(round(float((np.array([q.X, q.Y]) - p) @ n), 4) for q in pts))


# The notch walls are not always the thinnest place: where two notches
# overlap (plate1) the ridge between them is. So sample the whole cover.
print()
print("wood behind the groove (z %.1f) and behind the hood kerf (z %.1f), along the normal every 0.05 mm of arc:"
      % (INNER_H / 2 - hb.WIRE_GROOVE_H / 2, -INNER_H / 2 + hb.WOOD_KERF_LIP + hb.WOOD_KERF_W / 2))
zg = INNER_H / 2 - hb.WIRE_GROOVE_H / 2
zk = -INNER_H / 2 + hb.WOOD_KERF_LIP + hb.WOOD_KERF_W / 2
for nm, (t0, t1, ts) in covers.items():
    s0 = math.copysign(hb.arc_length(0.0, abs(t0)), t0)
    s1 = math.copysign(hb.arc_length(0.0, abs(t1)), t1)
    g, k = [], []
    for sv in np.arange(s0 + 0.5, s1 - 0.5, 0.05):
        th = math.copysign(hb.theta_at_arc(abs(sv), 0.0, 1.0), sv)
        a, b = crossings(built[nm], th, zg), crossings(built[nm], th, zk)
        if len(a) == 2:
            g.append((a[1] - a[0], sv, a[0]))
        if len(b) == 2:
            k.append((b[1] - b[0], sv, b[0]))
    print("  %-13s behind the groove min %.2f at s %.2f (wood from %.2f out);"
          " behind the kerf min %.2f at s %.2f (from %.2f out)" % ((nm,) + min(g) + min(k)))


# The groove's top wall (z = INNER_H / 2) is level with the top flange's
# underside, so a 2.0 cutter on a 3.175 shank needs flute all the way from
# the flange's inner face to the groove's floor, along the milling axis.
print()
print("flute a 2.0 cutter needs for the groove (groove floor beyond the top flange's inner face, along -d):")
for nm, (t0, t1, ts) in covers.items():
    cv = built[nm]
    e, d = hb.cover_axes(t0, t1)
    e, d = np.array(e), np.array(d)
    bb = cv.bounding_box()
    E = np.array([[x, y] for x in (bb.min.X, bb.max.X) for y in (bb.min.Y, bb.max.Y)]) @ e

    def first(ee, z):
        o = e * ee - d * 100.0
        pts = cv.find_intersection_points(Axis((o[0], o[1], z), (d[0], d[1], 0)))
        pts = [q[0] if isinstance(q, tuple) else q for q in pts]
        return min((float(np.array([q.X, q.Y]) @ d) for q in pts), default=None)
    need = []
    for ee in np.linspace(E.min(), E.max(), 400):
        g, f = first(ee, zg), first(ee, INNER_H / 2 + hb.WOOD_FLANGE_T / 2)
        if g is not None and f is not None:
            need.append(g - f)
    print("  %-13s %.2f mm" % (nm, max(need)))


# --- 6. undercut, for a two-sided job along each cover's d -------------------
def load(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    rec = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype(
        [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return rec["v"].astype(float)


def undercut(tri, e, d, px=0.1, off=0.15, tol=0.25, seed=1):
    rng = np.random.default_rng(seed)
    M = np.array([[e[0], e[1], 0.0], [0.0, 0.0, 1.0], [d[0], d[1], 0.0]])
    T = tri @ M.T
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    nrm = np.cross(b - a, c - a)
    area = np.linalg.norm(nrm, axis=1) / 2.0
    nrm = nrm / np.maximum(2 * area, 1e-12)[:, None] * np.linalg.det(M)
    k = np.maximum(2, np.ceil(area / (px * px) * 2)).astype(int)
    idx = np.repeat(np.arange(len(T)), k)
    r1, r2 = rng.random(len(idx)), rng.random(len(idx))
    flip = r1 + r2 > 1
    r1[flip], r2[flip] = 1 - r1[flip], 1 - r2[flip]
    P = a[idx] + r1[:, None] * (b - a)[idx] + r2[:, None] * (c - a)[idx]
    lo = P[:, :2].min(0) - 1
    ij = np.floor((P[:, :2] - lo) / px).astype(int)
    shape = ij.max(0) + 2
    top = np.full(shape, -np.inf)
    bot = np.full(shape, np.inf)
    np.maximum.at(top, (ij[:, 0], ij[:, 1]), P[:, 2])
    np.minimum.at(bot, (ij[:, 0], ij[:, 1]), P[:, 2])
    Q = P + off * nrm[idx]
    qj = np.clip(np.floor((Q[:, :2] - lo) / px).astype(int), 0, shape - 1)
    hid = np.minimum(top[qj[:, 0], qj[:, 1]] - Q[:, 2], Q[:, 2] - bot[qj[:, 0], qj[:, 1]])
    hid[~np.isfinite(hid)] = -1
    cand = np.nonzero(hid > tol)[0]
    # The height map flags points near an edge or a face lying on a pixel
    # edge; each candidate is settled by casting its two rays at the mesh,
    # from 0.02 mm off the surface.
    e1, e2 = b - a, c - a

    def blocked(q, sgn):
        dirv = np.array([0.0, 0.0, sgn])
        pv = np.cross(dirv, e2)
        det = np.einsum("ij,ij->i", e1, pv)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        tv = q - a
        u = np.einsum("ij,ij->i", tv, pv) * inv
        qv = np.cross(tv, e1)
        v = (qv @ dirv) * inv
        t = np.einsum("ij,ij->i", e2, qv) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6)
        return t[hit].min() if hit.any() else None

    # A ray started on a wall that is itself parallel to Z grazes that wall;
    # so each candidate gets six starts jittered 0.03 mm sideways, and counts
    # as hidden only if every one is blocked both ways.
    jit = [np.array(j) for j in ((0, 0, 0), (0.03, 0, 0), (-0.03, 0, 0),
                                 (0, 0.03, 0), (0, -0.03, 0), (0.02, 0.02, 0))]
    hidden = []
    for i in cand:
        gaps = []
        for j in jit:
            q = P[i] + 0.02 * nrm[idx[i]] + j
            up, dn = blocked(q, +1.0), blocked(q, -1.0)
            if up is None or dn is None:
                break
            gaps.append(min(up, dn))
        else:
            hidden.append((i, max(gaps)))
    gap = max([g for _, g in hidden] or [0.0])
    return len(P), len(cand), len(hidden), gap, P[[i for i, _ in hidden]][:3]


print()
print("undercut along each cover's milling axis (sampled surface points hidden from both +Z and -Z):")
for nm, (t0, t1, ts) in covers.items():
    f = "wood_%s.stl" % nm if nm == "keystone" else "wood_%s_R.stl" % nm
    e, d = hb.cover_axes(t0, t1)
    n, ncand, nbad, gap, where = undercut(load(os.path.join(STL, f)), e, d)
    print("  %-9s %d points, %d flagged by the height map, %d hidden from both sides by ray cast,"
          " nearest blocker at most %.3f mm away%s"
          % (nm, n, ncand, nbad, gap, "" if not nbad else "  e.g. (X, Y=band z, Z) %s"
             % np.round(where, 2).tolist()))


# --- 7. the outline, seen along each cover's milling axis --------------------
# The STL's silhouette along d on a 0.05 grid (holes filled), with the same
# raster tests master/tools/cap_shapes.py runs on the design's outline, then
# against the design's outline itself (caps_design.json, read only).
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

H2 = 0.05
REF = json.load(open(CAPS))["band_covers"] if os.path.exists(CAPS) else {}
TOP = INNER_H / 2 + hb.WOOD_FLANGE_T
BOT = -INNER_H / 2


def stl_of(nm):
    return os.path.join(STL, "wood_%s.stl" % nm if nm == "keystone" else "wood_%s_R.stl" % nm)


def silhouette(tri, e, h=H2):
    U = tri[:, :, 0] * e[0] + tri[:, :, 1] * e[1]
    Z = tri[:, :, 2]
    u0, z0 = U.min() - 2.0, Z.min() - 2.0
    img = Image.new("L", (int((U.max() - u0 + 2) / h) + 1, int((Z.max() - z0 + 2) / h) + 1), 0)
    dr = ImageDraw.Draw(img)
    for uu, zz in zip((U - u0) / h, (Z - z0) / h):
        dr.polygon(list(zip(uu, zz)), fill=1)
    m = ndi.binary_fill_holes(np.asarray(img, bool).T)
    us = u0 + (np.arange(m.shape[0]) + 0.5) * h
    zs = z0 + (np.arange(m.shape[1]) + 0.5) * h
    return m, us, zs


def dist_in(m, h=H2):
    return ndi.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1] * h


def dist_out(m, h=H2):
    return ndi.distance_transform_edt(~np.pad(m, 1, constant_values=False))[1:-1, 1:-1] * h


def tips_mask(m, r):
    return m & ~((dist_out(dist_in(m) >= r) <= r) & m)


def corners_mask(m, r, h=H2):
    d = ndi.distance_transform_edt(np.pad(~m, 1, constant_values=True))[1:-1, 1:-1] * h
    d2 = ndi.distance_transform_edt(~np.pad(d >= r, 1, constant_values=True))[1:-1, 1:-1] * h
    return (m | (d2 > r)) & ~m


KZ = (BOT + hb.WOOD_KERF_LIP, BOT + hb.WOOD_KERF_LIP + hb.WOOD_KERF_W)


def split_blobs(mask, us, zs, umin, umax, h=H2):
    """Area (mm2) of the flagged pixels, then the part of it that is the hood
    kerf's mouth: blobs at an end, between the kerf's lip and 0.5 above it,
    where an open kerf leaves the end face (the band runs up to 1.0 over it,
    which is how far the 1.25 disc's shadow reaches)."""
    lbl, n = ndi.label(mask)
    tot, mouth = 0.0, 0.0
    for k in range(1, n + 1):
        a, b = np.where(lbl == k)
        area = len(a) * h * h
        tot += area
        at_end = us[a].min() > umax - 1.0 or us[a].max() < umin + 1.0
        in_band = zs[b].min() >= KZ[0] - hb.WOOD_KERF_LIP - 0.1 and zs[b].max() <= KZ[1] + 1.0
        if at_end and in_band:
            mouth += area
    return tot, mouth


def densify(P, step=0.01):
    Q = np.vstack([P, P[:1]])
    return np.vstack([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / step)),
                                                endpoint=False)[:, None] for a, b in zip(Q[:-1], Q[1:])])


def densify_seg(sg, step=0.01):
    """Points every `step` along one plan segment, (u, z)."""
    if sg[0] == "line":
        a, b = np.array(sg[1]), np.array(sg[2])
        n = max(2, int(np.linalg.norm(b - a) / step))
        return a + (b - a) * np.linspace(0, 1, n)[:, None]
    c, r = circle3(sg[1], sg[2], sg[3])
    ang = [math.atan2(p[1] - c[1], p[0] - c[0]) for p in sg[1:4]]
    a0, am, a1 = ang
    tw = 2 * math.pi
    span, mid = (a1 - a0) % tw, (am - a0) % tw
    sweep = span if mid <= span else span - tw
    n = max(2, int(abs(sweep) * r / step))
    t = a0 + sweep * np.linspace(0, 1, n)
    return np.stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t)], 1)


def circle3(a, m, b):
    """Centre and radius of the circle through three (u, z) points."""
    (ax, az), (mx, mz), (bx, bz) = a, m, b
    dd = 2 * (ax * (mz - bz) + mx * (bz - az) + bx * (az - mz))
    cx = ((ax ** 2 + az ** 2) * (mz - bz) + (mx ** 2 + mz ** 2) * (bz - az) + (bx ** 2 + bz ** 2) * (az - mz)) / dd
    cz = ((ax ** 2 + az ** 2) * (bx - mx) + (mx ** 2 + mz ** 2) * (ax - bx) + (bx ** 2 + bz ** 2) * (mx - ax)) / dd
    return (cx, cz), math.hypot(ax - cx, az - cz)


print()
print("the outline seen along each cover's milling axis (STL silhouette, 0.05 grid):")
for nm, (t0, t1, ts) in covers.items():
    e, d = hb.cover_axes(t0, t1)
    m, us, zs = silhouette(load(stl_of(nm)), e)
    iu, iz = np.where(m)
    umin, umax, zmax = us[iu.min()] - H2 / 2, us[iu.max()] + H2 / 2, zs[iz.max()] + H2 / 2
    ub0, ub1 = (hb._at(t, hb.BAND_T)[0] * e[0] + hb._at(t, hb.BAND_T)[1] * e[1] for t in (t0, t1))
    tm_ = tips_mask(m, 1.25)
    reach = float(dist_out(m & ~tm_)[tm_].max()) if tm_.any() else 0.0
    ta_, tk_ = split_blobs(tm_, us, zs, umin, umax)
    ic, ick = split_blobs(corners_mask(m, 1.6), us, zs, umin, umax)
    print("  %-13s u %.2f to %.2f, past the plate's end at the band face %.2f / %.2f, top z %.2f"
          " (%.2f over the band's top edge), area %.0f mm2; tips under 2.5 across %.3f mm2 (reach %.2f),"
          " inside corners under R1.6 %.3f mm2; of which at the kerf's mouth %.3f and %.3f"
          % (nm, umin, umax, ub0 - umin, umax - ub1, zmax, zmax - hb.BAND_H / 2,
             m.sum() * H2 * H2, ta_, reach, ic, tk_, ick))
    if hb.WOOD_SHAPE == "E" and nm in REF:
        ref = np.array(REF[nm]["outline"])
        arch = hb._cover_arch_ends(t0, t1)
        keep_u = umax - 2.5 if not arch[1] else 1e9      # the anchor end is cut by the radial face
        img = Image.new("L", m.shape, 0)
        ImageDraw.Draw(img).polygon([((u - us[0]) / H2 + 0.5, (z - zs[0]) / H2 + 0.5) for u, z in ref], fill=1)
        mr = np.asarray(img, bool).T
        zone = (us < keep_u)[:, None] & np.ones_like(m)
        xor = (m ^ mr) & zone
        edge = m & ~ndi.binary_erosion(m)
        eu, ez = us[np.where(edge)[0]], zs[np.where(edge)[1]]
        sel = eu < keep_u
        dd = cKDTree(densify(ref)).query(np.stack([eu[sel], ez[sel]], 1))[0]
        k = int(np.argmax(dd))
        print("      against the design's outline (u < %.1f): boundary off by %.3f max (at u %.2f, z %.2f),"
              " %.3f mean; %.2f mm2 differ" % (min(keep_u, umax), dd.max(), eu[sel][k], ez[sel][k],
                                              dd.mean(), xor.sum() * H2 * H2))
    if hb.WOOD_SHAPE == "A":
        plan = hb.cover_E_plan(t0, t1, ts)
        arch = plan["arch_ends"]
        keep_u = (hb._at(plan["tb"], hb.BAND_T - hb.WOOD_FLANGE_D)[0] * e[0]
                  + hb._at(plan["tb"], hb.BAND_T - hb.WOOD_FLANGE_D)[1] * e[1] - 0.5) if not arch[1] else 1e9
        ref = np.vstack([densify_seg(sg) for sg in plan["segs"]])
        edge = m & ~ndi.binary_erosion(m)
        eu, ez = us[np.where(edge)[0]], zs[np.where(edge)[1]]
        sel = eu < keep_u
        dd = cKDTree(ref).query(np.stack([eu[sel], ez[sel]], 1))[0]
        k = int(np.argmax(dd))
        print("      against its own plan (u < %.1f; the anchor end is the radial face): boundary off by %.3f max"
              " (at u %.2f, z %.2f), %.3f mean, 95th percentile %.3f"
              % (min(keep_u, umax), dd.max(), eu[sel][k], ez[sel][k], dd.mean(), np.percentile(dd, 95)))


# --- 8. the hood kerf's ends ------------------------------------------------
# Rays along -d at the kerf's mid height: the kerf is where the first wood lies
# 1.9 or more behind the nominal face. Walked out from the middle each way; an
# end is open when the kerf runs until the ray finds no wood.
def nominal_face_d(u, e, d, t0, t1):
    a, b = t0 - 20.0, t1 + 20.0
    f = lambda t: hb._at(t, OUTER_W)[0] * e[0] + hb._at(t, OUTER_W)[1] * e[1] - u
    for _ in range(70):
        mth = (a + b) / 2
        if (f(a) > 0) == (f(mth) > 0):
            a = mth
        else:
            b = mth
    p = hb._at(a, OUTER_W)
    return p[0] * d[0] + p[1] * d[1]


def first_d(cv, u, z, e, d):
    o = (u * e[0] + 400 * d[0], u * e[1] + 400 * d[1])
    pts = cv.find_intersection_points(Axis((o[0], o[1], z), (-d[0], -d[1], 0)))
    pts = [q[0] if isinstance(q, tuple) else q for q in pts]
    return max((q.X * d[0] + q.Y * d[1]) for q in pts) if pts else None


print()
zk = BOT + hb.WOOD_KERF_LIP + hb.WOOD_KERF_W / 2
print("hood kerf at z %.1f, %.1f deep (rays along -d; open = runs out through the end):" % (zk, hb.WOOD_KERF_D))
for nm, (t0, t1, ts) in covers.items():
    e, d = hb.cover_axes(t0, t1)
    cv = built[nm]

    def state(u):
        h_ = first_d(cv, u, zk, e, d)
        if h_ is None:
            return None
        return nominal_face_d(u, e, d, t0, t1) - h_ >= 1.9
    um = np.mean([hb._at(t, OUTER_W)[0] * e[0] + hb._at(t, OUTER_W)[1] * e[1] for t in (t0, t1)])
    ends = []
    for sgn in (-1, +1):
        u, step = um, 0.25
        while True:
            s = state(u + sgn * step)
            if s is not True:
                break
            u += sgn * step
        a, b = u, u + sgn * step
        for _ in range(12):
            mid = (a + b) / 2
            if state(mid) is True:
                a = mid
            else:
                b = mid
        if state(b) is None:
            ends.append(("open", a, 0.0))
            continue
        w = b
        while state(w) is not None:
            w += sgn * 0.05
        ends.append(("stopped", a, abs(w - a)))
    (k0, a0, g0), (k1, a1, g1) = ends
    print("  %-13s u %.2f to %.2f, %.2f long; lo end %s%s, hi end %s%s"
          % (nm, a0, a1, a1 - a0, k0, " %.2f short of the cover's end" % g0 if k0 == "stopped" else "",
             k1, " %.2f short of the cover's end" % g1 if k1 == "stopped" else ""))


# --- 9. the rounds as built -------------------------------------------------
# The face's drop along -n at 0.5 and 1.0 in from the outline, where the wall
# meets the face square (the top, the bottom, the crest's tip), read back as
# the radius a circular round would need.
def r_from(drop, dl):
    if drop <= 1e-3:
        return float("nan")
    lo, hi = dl, 30.0
    for _ in range(80):
        mth = (lo + hi) / 2
        if mth - math.sqrt(max(0.0, mth * mth - (mth - dl) ** 2)) < drop:
            lo = mth
        else:
            hi = mth
    return lo


def theta_of_u(u, e, t0, t1, w=OUTER_W):
    a, b = t0 - 20.0, t1 + 20.0
    f = lambda t: hb._at(t, w)[0] * e[0] + hb._at(t, w)[1] * e[1] - u
    for _ in range(70):
        mth = (a + b) / 2
        if (f(a) > 0) == (f(mth) > 0):
            a = mth
        else:
            b = mth
    return a


if hb.WOOD_SHAPE == "A":
    print()
    print("cover A's top arc, from the plan, and the rounds as built, radius read back from the drop at 0.5 / 1.0 in:")
    for nm, (t0, t1, ts) in covers.items():
        e, d = hb.cover_axes(t0, t1)
        plan = hb.cover_E_plan(t0, t1, ts)
        cv = built[nm]
        arc = next(sg for sg in plan["segs"] if sg[0] == "arc" and sg[-1] == "top")
        (cu, cz), r_arc = circle3(arc[1], arc[2], arc[3])
        hol = [sg for sg in plan["segs"] if sg[-1] == "hollow"]
        rows = []
        for label, u, z_of in (("top at the peak", cu, lambda dl: plan["z_peak"] - dl),
                               ("bottom", (plan["u_lo"] + plan["u_hi"]) / 2, lambda dl: BOT + dl)):
            th = theta_of_u(u, e, t0, t1)
            rows.append((label, [r_from(OUTER_W - max(crossings(cv, th, z_of(dl))), dl) for dl in (0.5, 1.0)]))
        th = theta_of_u(cu, e, t0, t1)
        flange_in = hb.BAND_T - hb.WOOD_FLANGE_D
        rows.append(("inside, top", [r_from(min(crossings(cv, th, plan["z_peak"] - dl)) - flange_in, dl)
                                     for dl in (0.5, 1.0)]))
        print("  %-13s arc R %.2f, peak at u %.2f, z %.3f (%.3f over the top line), from u %.2f to %.2f%s"
              % (nm, r_arc, cu, plan["z_peak"], plan["z_peak"] - TOP, min(arc[1][0], arc[3][0]),
                 max(arc[1][0], arc[3][0]),
                 "; hollow R %.2f from u %.2f to %.2f, then level at z %.2f" % (
                     circle3(*hol[0][1:4])[1], hol[0][3][0], hol[0][1][0], TOP) if hol else ""))
        print("  %-13s " % "" + ";  ".join("%s r %.2f / %.2f" % (lb, a, b) for lb, (a, b) in rows))

if hb.WOOD_SHAPE == "E":
    print()
    print("rounds as built, radius read back from the drop at 0.5 / 1.0 in (outside the face; inside the flange):")
    for nm, (t0, t1, ts) in covers.items():
        e, d = hb.cover_axes(t0, t1)
        plan = hb.cover_E_plan(t0, t1, ts)
        cv = built[nm]
        tops = [s for s in plan["segs"] if s[-1] == "top"]
        top_u = max(tops, key=lambda s: abs(s[2][0] - s[1][0]))
        top_u = (top_u[1][0] + top_u[2][0]) / 2
        rows = []
        for label, u, z_of in (("top", top_u, lambda dl: TOP - dl),
                               ("bottom", (plan["u_lo"] + plan["u_hi"]) / 2, lambda dl: BOT + dl)):
            th = theta_of_u(u, e, t0, t1)
            rows.append((label, [r_from(OUTER_W - max(crossings(cv, th, z_of(dl))), dl) for dl in (0.5, 1.0)]))
        for ub in plan["bolts"]:
            th = theta_of_u(ub, e, t0, t1)
            ztip = TOP + hb.WOOD_CREST[0] - hb.WOOD_CREST[2] / math.sin(math.atan2(
                hb.WOOD_CREST[1], hb.WOOD_CREST[0] + 2.0)) + hb.WOOD_CREST[2]
            rows.append(("crest tip", [r_from(OUTER_W - max(crossings(cv, th, ztip - dl)), dl) for dl in (0.5, 1.0)]))
        th = theta_of_u(top_u, e, t0, t1)
        flange_in = hb.BAND_T - hb.WOOD_FLANGE_D
        rows.append(("inside, top", [r_from(min(crossings(cv, th, TOP - dl)) - flange_in, dl) for dl in (0.5, 1.0)]))
        print("  %-13s " % nm + ";  ".join("%s r %.2f / %.2f" % (lb, a, b) for lb, (a, b) in rows))
