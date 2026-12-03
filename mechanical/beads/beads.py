"""Keyed aluminium necklace beads for the BC-EYE pendant.

Run:  ~/.local/share/crown-cad/bin/python -I beads.py
Writes step/, stl/, preview-test-pair.png and prints the check.
Why the geometry is the way it is: README.md in this folder.
"""
import math
import os
import sys

import numpy as np
from build123d import (Box, Cylinder, Sphere, Pos, Rot, Plane, Location,
                       RegularPolygon, extrude, export_step, export_stl,
                       Compound)

HERE = os.path.dirname(os.path.abspath(__file__))

# --- Stock ---------------------------------------------------------------
TUBE_OD = 10.0
TUBE_ID = 4.0

# --- Key (stepped parting cut) -------------------------------------------
CUTTER_D = 1.0          # parting cutter diameter = kerf width
KEY_STEP = 1.5          # axial step between the two half-round cuts
KEY_ANGLE = 90.0        # deg about +X from the face (+Z) to the axial slots
NECK_D = 6.5            # every bead end is a neck of this OD; the key lives in it
NECK_MIN = 1.5          # shortest neck run on a spacer, notch face to shoulder

# --- Moon ----------------------------------------------------------------
MOON_LEN = 13.0         # mated pitch (bead-to-bead) along the strand
BALL_D = 10.0
SHADOW_DEPTH = 1.0      # shadow side sits this much below the lit ball
MOON_PHASES = {         # name: (phase angle deg, lit side as the viewer sees it)
    "full": (0.0, None),
    "gibbous": (45.0, None),
    "quarter": (90.0, None),
    "crescent": (135.0, None),
}

# --- Facet spacer --------------------------------------------------------
SPACER_LEN = 9.0
FACET_CIRCUM_D = 9.8    # corner-to-corner; under the OD so no corner is raw tube
FACET_SIDES = (6, 5, 4)

# --- End cap -------------------------------------------------------------
ENDCAP_LEN = 6.0

# --- Test pair -----------------------------------------------------------
TEST_PAIR = ("moon_quarter_right", "facet_6")
CHECK_CUTTERS = (0.8, 1.0, 2.0)   # extra cutter sizes the check reports
CHUCK_GRIP = 15.0                  # assumed grip + clearance, both ends, for tube use
TAIL_CLEAR = 10.0

BIG = 40.0


# --- helpers -------------------------------------------------------------
def xcyl(r, x0, x1):
    return Pos((x0 + x1) / 2, 0, 0) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)


def halfspace(origin, normal):
    """Solid filling the side of the plane that `normal` points to."""
    pl = Plane(origin=origin, z_dir=normal)
    return Location(pl) * Pos(0, 0, BIG / 2) * Box(BIG, BIG, BIG)


def kerf(x0, w):
    """Swept volume of a round cutter (axis radial) along the stepped path.

    Front half (z >= 0 before KEY_ANGLE rotation) cut at x0, back half at
    x0 + KEY_STEP, joined by two axial slots on the +Y and -Y sides.
    """
    r = w / 2
    s = KEY_STEP
    reach = TUBE_OD / 2 + 1
    ring1 = xcyl(reach, x0 - r, x0 + r) & (Pos(x0, 0, reach / 2) * Box(2 * w, 2 * reach, reach))
    ring2 = xcyl(reach, x0 + s - r, x0 + s + r) & (Pos(x0 + s, 0, -reach / 2) * Box(2 * w, 2 * reach, reach))
    k = ring1 + ring2
    for sign in (1, -1):
        yc = sign * reach / 2
        k += Pos(x0 + s / 2, yc, 0) * Box(s, reach, w)
        for xc in (x0, x0 + s):
            k += Pos(xc, yc, 0) * Rot(90, 0, 0) * Cylinder(r, reach)
    return Rot(KEY_ANGLE - 90, 0, 0) * k


def bore(x0, x1):
    return xcyl(TUBE_ID / 2, x0 - 1, x1 + 1)


def finish(blank, length, w, keyed_right=True):
    """Cut both kerfs (or just the left one) and keep the bead between them."""
    r = w / 2
    cut = blank - kerf(-r, w)
    if keyed_right:
        cut = cut - kerf(length + r, w)
    mid = (length + KEY_STEP) / 2
    solids = sorted(cut.solids(), key=lambda s: abs(s.center().X - mid))
    return solids[0]


def neck_blank(length, w):
    """Neck cylinder running past both kerfs, bored."""
    return xcyl(NECK_D / 2, -w - 2, length + KEY_STEP + w + 2) - bore(-w - 2, length + KEY_STEP + w + 2)


# --- beads ---------------------------------------------------------------
def sun_vector(phase_deg, lit):
    """Sun direction in bead frame. Face is +Z; viewer's right is -Y
    (X runs up the strand, away from the pendant)."""
    ph = math.radians(phase_deg)
    side = -1.0 if lit == "right" else 1.0
    return (0.0, side * math.sin(ph), math.cos(ph))


def moon(phase_deg, lit, w=CUTTER_D):
    c = (MOON_LEN + KEY_STEP) / 2
    centre = (c, 0, 0)
    sv = sun_vector(phase_deg, lit)
    lit_part = (Pos(c, 0, 0) * Sphere(BALL_D / 2)) & halfspace(centre, sv)
    dark = (Pos(c, 0, 0) * Sphere(BALL_D / 2 - SHADOW_DEPTH)) & halfspace(centre, tuple(-v for v in sv))
    body = xcyl(NECK_D / 2, -w - 2, MOON_LEN + KEY_STEP + w + 2) + lit_part + dark
    body -= bore(-w - 2, MOON_LEN + KEY_STEP + w + 2)
    return finish(body, MOON_LEN, w)


def facet(n, w=CUTTER_D):
    c = (SPACER_LEN + KEY_STEP) / 2
    half = (SPACER_LEN - KEY_STEP) / 2 - NECK_MIN
    rot = 90 - 180 / n          # puts a flat square-on to the face (+Z)
    poly = RegularPolygon(FACET_CIRCUM_D / 2, n, rotation=rot, align=None)
    prism = extrude(Plane.YZ.offset(c - half) * poly, 2 * half)
    body = neck_blank(SPACER_LEN, w) + (prism - bore(0, SPACER_LEN + KEY_STEP))
    return finish(body, SPACER_LEN, w)


def endcap(w=CUTTER_D):
    """Keyed at the bottom (-X) end, plain at the top."""
    r = w / 2
    shoulder = KEY_STEP + NECK_MIN
    body = xcyl(NECK_D / 2, -w - 2, shoulder) + xcyl(TUBE_OD / 2, shoulder, ENDCAP_LEN)
    body -= bore(-w - 2, ENDCAP_LEN)
    return finish(body, ENDCAP_LEN, w, keyed_right=False)


def make(name, w=CUTTER_D):
    if name.startswith("moon_"):
        _, phase, *side = name.split("_")
        lit = side[0] if side else None
        return moon(MOON_PHASES[phase][0], lit, w)
    if name.startswith("facet_"):
        return facet(int(name.split("_")[1]), w)
    if name == "endcap":
        return endcap(w)
    raise ValueError(name)


def length_of(name):
    if name.startswith("moon_"):
        return MOON_LEN
    if name.startswith("facet_"):
        return SPACER_LEN
    return ENDCAP_LEN


def all_names():
    names = ["moon_full"]
    for ph in ("gibbous", "quarter", "crescent"):
        names += [f"moon_{ph}_right", f"moon_{ph}_left"]
    names += [f"facet_{n}" for n in FACET_SIDES]
    names += ["endcap"]
    return names


# --- check ---------------------------------------------------------------
VOL_EPS = 1e-4          # overlap that counts as a clash at nominal
PLAY_EPS = 1e-9         # first touch when rotating (contact starts tangent)


def vol(shape):
    try:
        return sum(s.volume for s in shape.solids())
    except Exception:
        return 0.0


def pair(w=CUTTER_D):
    a_name, b_name = TEST_PAIR
    a = make(a_name, w)
    la = length_of(a_name)
    b_local = make(b_name, w)
    b_cut = Pos(la + w, 0, 0) * b_local          # where it sits in the tube
    b_mated = Pos(la, 0, 0) * b_local            # kerf closed up
    return a, b_local, b_cut, b_mated, la


def play(a, b_mated, la, lift=0.0):
    """Rotation each way before A and B touch. lift backs B off along +X first."""
    zone = Pos(la + KEY_STEP / 2, 0, 0) * Box(KEY_STEP + 6, 2 * TUBE_OD, 2 * TUBE_OD)
    ak, bk = a & zone, Pos(lift, 0, 0) * (b_mated & zone)
    out = []
    for sign in (1, -1):
        lo, hi = 0.0, 40.0
        if vol(ak & (Rot(sign * hi, 0, 0) * bk)) < PLAY_EPS:
            out.append(float("inf"))
            continue
        for _ in range(14):
            mid = (lo + hi) / 2
            if vol(ak & (Rot(sign * mid, 0, 0) * bk)) > PLAY_EPS:
                hi = mid
            else:
                lo = mid
        out.append(lo)
    return out


def thinnest_wall(solid):
    verts, tris = solid.tessellate(0.005, 0.1)
    v = np.array([(p.X, p.Y, p.Z) for p in verts])
    t = np.array(tris)
    p0, p1, p2 = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(p1 - p0, p2 - p0)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    cen = (p0 + p1 + p2) / 3
    rad = np.hypot(cen[:, 1], cen[:, 2])
    radial = np.stack([np.zeros_like(rad), cen[:, 1] / rad, cen[:, 2] / rad], axis=1)
    outer = (rad > TUBE_ID / 2 + 0.05) & (np.abs((n * radial).sum(1)) > 0.3)
    rv = np.hypot(v[:, 1], v[:, 2])
    idx = np.unique(t[outer].ravel())
    i = idx[np.argmin(rv[idx])]
    return rv[i] - TUBE_ID / 2, v[i]


def check(write=True):
    lines = []
    say = lines.append
    a_name, b_name = TEST_PAIR
    a, b_local, b_cut, b_mated, la = pair()
    lb = length_of(b_name)
    ov = vol(a & b_mated)
    ov_cut = vol(a & b_cut)
    say(f"test pair: {a_name} + {b_name}, cutter {CUTTER_D} mm")
    say(f"  overlap mated at nominal: {ov:.6f} mm^3  ({'OK' if ov < VOL_EPS else 'FAIL'})")
    say(f"  overlap as cut:           {ov_cut:.6f} mm^3")
    for nm, s in ((a_name, a), (b_name, b_local)):
        bb = s.bounding_box()
        wall, at = thinnest_wall(s)
        say(f"  {nm}: overall {bb.max.X - bb.min.X:.2f} mm, mated pitch {length_of(nm):.2f} mm, "
            f"volume {s.volume:.1f} mm^3, thinnest wall {wall:.2f} mm at x={at[0]:.2f}")
    say(f"  mated pair length: {la + lb + KEY_STEP:.2f} mm")
    cuts = la + lb + KEY_STEP + 3 * CUTTER_D
    say(f"  tube used by the pair, three kerfs included: {cuts:.2f} mm; "
        f"with {CHUCK_GRIP:.0f} mm chuck grip and {TAIL_CLEAR:.0f} mm at the tailstock: "
        f"{cuts + CHUCK_GRIP + TAIL_CLEAR:.2f} mm")
    say("  rotational play by cutter (seated = kerf closed, tab tip meets the root fillet;")
    say("  wall = beads lifted apart by the cutter radius, tab sides meet):")
    for w in CHECK_CUTTERS:
        a2, _, _, bm2, la2 = pair(w)
        pp, pn = play(a2, bm2, la2)
        wp, wn = play(a2, bm2, la2, lift=w / 2 + 0.01)
        ov2 = vol(a2 & bm2)
        say(f"    {w:.1f} mm: seated +{pp:.2f} / -{pn:.2f} deg, wall +{wp:.2f} / -{wn:.2f} deg; "
            f"mated overlap {ov2:.6f} mm^3; pair tube {la2 + lb + KEY_STEP + 3 * w:.2f} mm")
    text = "\n".join(lines)
    print(text)
    if write:
        with open(os.path.join(HERE, "check-output.txt"), "w") as f:
            f.write(text + "\n")
    return a, b_local, b_cut, b_mated


# --- picture -------------------------------------------------------------
def raster(items, view, scale, pad=1.5):
    """items: list of (solid, shade_fn). view: 'front' (from +Z) or 'side' (from -Y).
    Returns an RGB numpy image."""
    tri_all = []
    for solid, shade in items:
        verts, tris = solid.tessellate(0.01, 0.2)
        v = np.array([(p.X, p.Y, p.Z) for p in verts])
        t = np.array(tris)
        tri_all.append((v[t], shade))
    allv = np.concatenate([tv.reshape(-1, 3) for tv, _ in tri_all])
    if view == "front":
        proj = lambda p: (p[..., 0], p[..., 1], p[..., 2])
    else:
        proj = lambda p: (p[..., 0], p[..., 2], -p[..., 1])
    sx, sy, _ = proj(allv)
    x0, x1, y0, y1 = sx.min() - pad, sx.max() + pad, sy.min() - pad, sy.max() + pad
    W, H = int((x1 - x0) * scale), int((y1 - y0) * scale)
    img = np.full((H, W, 3), 255.0)
    zb = np.full((H, W), -1e9)
    light = np.array([-0.4, 0.5, 0.75])
    light /= np.linalg.norm(light)
    for tv, shade in tri_all:
        X, Y, Z = proj(tv)
        n3 = np.cross(tv[:, 1] - tv[:, 0], tv[:, 2] - tv[:, 0])
        n3 /= np.linalg.norm(n3, axis=1, keepdims=True) + 1e-12
        nx, ny, nz = proj(n3)
        nv = np.stack([nx, ny, nz], 1)
        lam = np.clip(nv @ light, 0, 1)
        base = shade(tv.mean(1))
        for k in range(len(tv)):
            if nz[k] <= 0:
                continue
            px = (X[k] - x0) * scale
            py = (y1 - Y[k]) * scale
            mnx, mxx = int(max(px.min(), 0)), int(min(px.max() + 1, W))
            mny, mxy = int(max(py.min(), 0)), int(min(py.max() + 1, H))
            if mnx >= mxx or mny >= mxy:
                continue
            gx, gy = np.meshgrid(np.arange(mnx, mxx) + 0.5, np.arange(mny, mxy) + 0.5)
            (ax, bx, cx), (ay, by, cy) = px, py
            d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(d) < 1e-12:
                continue
            l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / d
            l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / d
            l3 = 1 - l1 - l2
            m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
            if not m.any():
                continue
            zz = l1 * Z[k][0] + l2 * Z[k][1] + l3 * Z[k][2]
            sub = zb[mny:mxy, mnx:mxx]
            upd = m & (zz > sub)
            sub[upd] = zz[upd]
            col = np.array(base[k]) * (0.35 + 0.65 * lam[k])
            img[mny:mxy, mnx:mxx][upd] = col
    return img.clip(0, 255).astype(np.uint8)


def picture(a, b_local, b_cut, b_mated, path):
    from PIL import Image, ImageDraw
    la = length_of(TEST_PAIR[0])
    c = (MOON_LEN + KEY_STEP) / 2
    dark_r = BALL_D / 2 - SHADOW_DEPTH

    def moon_shade(cen):
        d = np.linalg.norm(cen - np.array([c, 0, 0]), axis=1)
        out = np.tile([200.0, 205, 215], (len(cen), 1))
        out[np.abs(d - dark_r) < 0.05] = [95, 95, 105]
        return out

    def plain(cen):
        return np.tile([185.0, 195, 210], (len(cen), 1))

    explode = Pos(4, 0, 0) * b_cut
    scale = 28
    panels = [
        ("front, mated. Pendant end at left; worn, X runs up so the lit side (bottom here) is the viewer's right", raster([(a, moon_shade), (b_mated, plain)], "front", scale)),
        ("side from -Y, mated (front up)", raster([(a, moon_shade), (b_mated, plain)], "side", scale)),
        ("side from -Y, apart: step and axial slot", raster([(a, moon_shade), (explode, plain)], "side", scale)),
        ("front, apart", raster([(a, moon_shade), (explode, plain)], "front", scale)),
    ]
    Wd = max(p.shape[1] for _, p in panels) + 20
    Ht = sum(p.shape[0] + 30 for _, p in panels) + 10
    canvas = Image.new("RGB", (Wd, Ht), "white")
    dr = ImageDraw.Draw(canvas)
    y = 10
    for label, p in panels:
        dr.text((10, y), label, fill=(0, 0, 0))
        canvas.paste(Image.fromarray(p), (10, y + 16))
        y += p.shape[0] + 30
    canvas.save(path)


# --- main ----------------------------------------------------------------
def main():
    os.makedirs(os.path.join(HERE, "step"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "stl"), exist_ok=True)
    a, b_local, b_cut, b_mated = check()
    only_pair = "--pair" in sys.argv
    names = list(TEST_PAIR) if only_pair else all_names()
    for nm in names:
        s = a if nm == TEST_PAIR[0] else b_local if nm == TEST_PAIR[1] else make(nm)
        export_step(s, os.path.join(HERE, "step", f"{nm}.step"))
        export_stl(s, os.path.join(HERE, "stl", f"{nm}.stl"), tolerance=0.01, angular_tolerance=0.1)
    for tag, b in (("as_cut", b_cut), ("mated", b_mated)):
        comp = Compound(children=[a, b])
        export_step(comp, os.path.join(HERE, "step", f"test_pair_{tag}.step"))
        export_stl(comp, os.path.join(HERE, "stl", f"test_pair_{tag}.stl"), tolerance=0.01, angular_tolerance=0.1)
    picture(a, b_local, b_cut, b_mated, os.path.join(HERE, "preview-test-pair.png"))
    print("wrote", len(names), "beads + 2 pair files + preview-test-pair.png")


if __name__ == "__main__":
    main()
