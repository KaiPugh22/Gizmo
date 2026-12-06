#!/usr/bin/env python3
"""
Ear-clip dock: where the ear electrode parks when the crown is off or the ear
channel is unused. It clips over the band's elastic anchor (the END_BOSS at
each end of the printed band) and carries a tongue for the clip to close on.
Why it is this shape, and what was and was not checked: README.md.

Writes
    stl/ear_dock.stl             the part, in print orientation (outer face down)
    stl/ear_dock_on_band_L.stl   reference: dock, band end and a docked capped
                                 electrode, band frame, left side (REF ear)

LOCAL FRAME (used below)
    u  along the band at the anchor, + rearward     (the clip points this way)
    v  out of the head along the anchor's normal, 0 on the band's skin face
    w  band z, 0 on the band's centreline (the dock is symmetric in w)

Run (HEADBAND_PY overrides which headband.py the geometry is read from):
    ~/.local/share/crown-cad/bin/python -I hardware/cad/ear_dock/ear_dock.py
"""

from __future__ import annotations

import importlib.util
import math
import os
import struct
import sys

import numpy as np
from build123d import (
    Align,
    Box,
    Location,
    Plane,
    Polyline,
    Pos,
    Rot,
    Vector,
    export_stl,
    extrude,
    make_face,
    mirror,
    sweep,
)
from build123d import RectangleRounded

sys.dont_write_bytecode = True                  # leave the sibling folders untouched
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "stl")
MECH = os.path.dirname(HERE)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hb = _load("headband", os.environ.get(
    "HEADBAND_PY", os.path.join(MECH, "headband", "headband.py")))
ec = _load("ear_cap", os.path.join(MECH, "ear_cap", "ear_cap.py"))

# ===========================================================================
# THE ANCHOR IT CLIPS ONTO - read from headband.py, never typed
# ===========================================================================

BOSS_T = hb.BAND_T - 0.4                       # unioned 0.4 thinner, centred
BOSS_D0 = (hb.BAND_T - BOSS_T) / 2.0           # 0.2: its skin face
BOSS_D1 = BOSS_D0 + BOSS_T                     # 3.8: its outer face
BOSS_TOP = hb.END_BOSS_H / 2.0                 # 14.25
BOSS_R = hb.ARRIS_R                            # its four long edges, r 1.0
SLOT_HALF = hb.V3_END_SLOT / 2.0               # 10.25: webbing slot, +-w
# The wooden cover stops at the anchor; nothing of it is above this |w|.
COVER_TOP = hb.BAND_H / 2.0 + hb.WOOD_GAP + hb.WOOD_FLANGE_T   # 11.7

# ===========================================================================
# THE DOCK
# ===========================================================================

GAP = 0.10            # lip over the anchor's top and bottom faces
LIP_T = 1.4           # the two snap lips, one over each face
LIP_TIP_D = 0.40      # lip tips stop here: outboard of the anchor's skin face
BUMP = 0.30           # detent on each lip, sits in the anchor's inner round
BUMP_D = 0.55         # ... its apex, radially
BUMP_BASE_D = 0.95    # ... where its 37 deg back flank meets the lip
CHANNEL = 3.0         # clear over the anchor's face for webbing and the lead
CHANNEL_HALF = 10.5   # ... and its half height: the slot plus 0.25
SEAT_GAP = 0.05       # the seat bars that stop the dock on the anchor's face
SEAT_TOP = BOSS_TOP - BOSS_R - 0.15            # 13.1: stop short of the round
FINGER_T = 1.4        # locators on the anchor's two end faces
FINGER_GAP = 0.10
FINGER_TIP_D = 1.0
FRONT_FINGER_W0 = COVER_TOP + 0.2              # 11.9: above any cover flange
REAR_FINGER_W0 = SLOT_HALF + 0.55              # 10.8: above the webbing
COVER_CLEAR = 0.3     # block stays this far behind the anchor's front face

# The clip. Envelope numbers are estimates - README.md, "Not checked".
WEB_V = BOSS_D1 + 1.5         # webbing wrapped over the anchor's face, 1 layer
CLIP_CLEAR = 1.2              # parked clip's inner jaw clears that by this
POCKET_D = 0.8                # head pocket: the clip has to open this to leave
POCKET_CLEAR = 0.4            # pocket over the capped outline, all round
POCKET_RIM = 1.6              # wall round the pocket
FLOOR_T = 3.0                 # tongue under the pocket: what the jaws close on
TONGUE_REACH = 20.0           # pocket crown to tongue tip (wire leaves at 24.7)
TIP_R = 4.0
BLOCK_R = 1.5

CAP_GROW = ec.CLEAR + ec.WALL                  # capped outline = electrode + this
CAP_T = None                                   # capped jaw thickness, measured by capped_t()


def _theta(s):
    return hb.theta_at_arc(s, 0.0, +1.0)


PLATES, END_S = hb.v3_plan(True)               # long band; short checked below
S_B0 = END_S - hb.END_BOSS_ARC                 # anchor's front face, arc mm


def frame(end_s):
    """Local frame at the anchor's middle: x = u (rearward), y = -w, z = v."""
    tm = _theta(end_s - hb.END_BOSS_ARC / 2.0)
    px, py = hb.ellipse_point(tm)
    nx, ny = hb.ellipse_normal(tm)
    tx, ty = hb.ellipse_tangent(tm)
    return Plane(origin=(px, py, 0), x_dir=(tx, ty, 0), z_dir=(nx, ny, 0))


def sweep_poly(t0, t1, poly):
    """Sweep a (d, w) polygon along the band, d outward from the skin face -
    swept_bar's own frame, so it follows the anchor's curve exactly."""
    path, pts = hb.band_path(t0, t1, 60)
    p0 = Vector(*pts[0])
    tan = (Vector(*pts[1]) - p0).normalized()
    pl = Plane(origin=p0, z_dir=tan, x_dir=Vector(0, 0, 1))
    face = make_face(Polyline(*[(w, hb.BAND_T / 2.0 - d, 0.0) for d, w in poly],
                              close=True))
    return sweep(pl * face, path, is_frenet=True)


def both(t0, t1, poly):
    """The same section above and below the centreline."""
    up = sweep_poly(t0, t1, poly)
    return up + sweep_poly(t0, t1, [(d, -w) for d, w in poly])


def capped_t():
    global CAP_T
    if CAP_T is None:
        CAP_T = (ec.electrode(0.0) + ec.cap(ec.CLEAR, 0, +1)).bounding_box().size.Z
    return CAP_T


def levels():
    v_floor = WEB_V + CLIP_CLEAR + capped_t()   # pocket floor = jaw's contact face
    return v_floor, v_floor - POCKET_D, v_floor + FLOOR_T   # floor, rim face, bed


def rect_u(u0, u1, w, v0, v1, L):
    return L * Pos((u0 + u1) / 2, 0, v0) * Box(
        u1 - u0, 2 * w, v1 - v0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def half_behind(t, L, keep_behind=True, w=None):
    """Everything rearward (or forward) of the band's normal plane at theta t."""
    px, py = hb.ellipse_point(t)
    tx, ty = hb.ellipse_tangent(t)
    nx, ny = hb.ellipse_normal(t)
    pl = Plane(origin=(px, py, 0), x_dir=(nx, ny, 0), z_dir=(tx, ty, 0))
    hz = 2 * (w if w is not None else 60.0)
    return pl * Box(80, hz, 80, align=(Align.CENTER, Align.CENTER,
                                       Align.MIN if keep_behind else Align.MAX))


def build_dock():
    """The dock in band frame, right side (+x). Returns (solid, u of block rear)."""
    L = frame(END_S)
    v_floor, v_rim, v_top = levels()
    d_root = BOSS_D1 + CHANNEL + 0.7            # swept parts overlap the block
    tf0 = _theta(S_B0 - FINGER_GAP - FINGER_T)
    tf1 = _theta(S_B0 - FINGER_GAP)
    tc = _theta(S_B0 + COVER_CLEAR)
    tb1 = _theta(END_S)
    tr0 = _theta(END_S + FINGER_GAP)
    tr1 = _theta(END_S + FINGER_GAP + FINGER_T)

    lip = [(d_root, BOSS_TOP + GAP), (BUMP_BASE_D, BOSS_TOP + GAP),
           (BUMP_D, BOSS_TOP + GAP - BUMP), (LIP_TIP_D, BOSS_TOP),
           (LIP_TIP_D, BOSS_TOP + GAP + LIP_T), (d_root, BOSS_TOP + GAP + LIP_T)]
    dock = both(tc, _theta(END_S - COVER_CLEAR), lip)

    seat_in = [(BOSS_D1 + SEAT_GAP, CHANNEL_HALF), (BOSS_D1 + SEAT_GAP, FRONT_FINGER_W0),
               (d_root, FRONT_FINGER_W0), (d_root, CHANNEL_HALF)]
    seat_out = [(BOSS_D1 + SEAT_GAP, FRONT_FINGER_W0), (BOSS_D1 + SEAT_GAP, SEAT_TOP),
                (d_root, SEAT_TOP), (d_root, FRONT_FINGER_W0)]
    dock += both(tc, tb1, seat_in)
    dock += both(tf1, tr0, seat_out)
    front = [(FINGER_TIP_D, FRONT_FINGER_W0), (FINGER_TIP_D, SEAT_TOP),
             (d_root, SEAT_TOP), (d_root, FRONT_FINGER_W0)]
    rear = [(FINGER_TIP_D, REAR_FINGER_W0), (FINGER_TIP_D, SEAT_TOP),
            (d_root, SEAT_TOP), (d_root, REAR_FINGER_W0)]
    dock += both(tf0, tf1, front)
    dock += both(tr0, tr1, rear)
    seat_rear = [(BOSS_D1 + SEAT_GAP, REAR_FINGER_W0), (BOSS_D1 + SEAT_GAP, SEAT_TOP),
                 (d_root, SEAT_TOP), (d_root, REAR_FINGER_W0)]
    dock += both(tb1, tr0, seat_rear)

    # The block: planar, from the channel's roof out to the bed face.
    w_out = BOSS_TOP + GAP + LIP_T
    v0 = BOSS_D1 + CHANNEL
    u_rear = max(L.to_local_coords(Vector(*_pt(tr1, d_root))).X, 0) + 0.3
    blk = rect_u(-30, u_rear, w_out, v0, v_top, L)
    blk &= half_behind(tf0, L)
    blk -= half_behind(tc, L, keep_behind=False, w=FRONT_FINGER_W0)
    dock += blk

    # The tongue and the head pocket.
    u_c = u_rear + POCKET_RIM                         # pocket crown
    tip = u_c + TONGUE_REACH
    half_w = ec.HEAD_D / 2 + CAP_GROW + POCKET_CLEAR + POCKET_RIM
    plan = Pos((u_rear - 5 + tip) / 2, 0) * RectangleRounded(tip - u_rear + 5, 2 * half_w, TIP_R)
    tongue = L * Pos(0, 0, v_rim) * extrude(plan, v_top - v_rim)
    dock += tongue
    pocket = ec.outline(CAP_GROW + POCKET_CLEAR)      # crown at y = -grow
    shift = u_c + CAP_GROW + POCKET_CLEAR
    dock -= L * _ear_to_local(shift, v_floor) * Pos(0, 0, -0.01) * extrude(pocket, POCKET_D + 1.0)
    dock &= rect_u(-40, tip + 1, 40, 0, v_top, L)     # flat bed face
    return dock, u_rear, u_c, tip, half_w


def _pt(t, d):
    px, py = hb.ellipse_point(t)
    nx, ny = hb.ellipse_normal(t)
    return (px + nx * d, py + ny * d, 0.0)


def _ear_to_local(u_shift, v_face):
    """ear_cap's frame (x across, y along, z into the cap) onto the tongue:
    y -> +u, x -> w, contact face on v_face, cap toward the head."""
    return Location(Plane(origin=(u_shift, 0, v_face), x_dir=(0, 1, 0), z_dir=(0, 0, -1)))


def docked_clip(u_c):
    """The capped electrode (left-ear cap) seated in the pocket, band frame."""
    v_floor = levels()[0]
    jaw = ec.electrode(0.0) + ec.cap(ec.CLEAR, 0, +1)
    return frame(END_S) * _ear_to_local(u_c + POCKET_CLEAR + CAP_GROW, v_floor) * jaw


def band_end(keep=True):
    """The anchor end of the band, rebuilt from headband.py's own helpers.
    No rail, lips or fillets: none of them is within reach of the dock."""
    _, end_s = hb.v3_plan(keep)
    te = _theta(end_s)
    tb = _theta(end_s - hb.END_BOSS_ARC)
    band = hb.swept_bar(_theta(end_s - 30), te, hb.BAND_H, hb.BAND_T, hb.ARRIS_R)
    band += hb.swept_bar(tb, te, hb.END_BOSS_H, BOSS_T, hb.ARRIS_R)
    smid = end_s - hb.END_BOSS_ARC / 2.0
    e0, e1 = _theta(smid - hb.V3_END_SLOT_H / 2), _theta(smid + hb.V3_END_SLOT_H / 2)
    band -= Pos(0, 0, -SLOT_HALF) * extrude(hb.ring_face(e0, e1, din=1, dout=1),
                                            amount=hb.V3_END_SLOT)
    return band


def to_print(dock):
    v_top = levels()[2]
    return Pos(0, 0, v_top) * Rot(180, 0, 0) * frame(END_S).to_local_coords(dock)


# ===========================================================================
# CHECKS
# ===========================================================================


def stl_tris(path):
    with open(path, "rb") as f:
        f.read(80)
        n = struct.unpack("<I", f.read(4))[0]
        raw = np.frombuffer(f.read(n * 50), dtype=np.uint8).reshape(n, 50)
    return raw[:, 12:48].copy().view("<f4").reshape(n, 3, 3).astype(float)


def print_checks(path):
    tri = stl_tris(path)
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(nrm, axis=1) / 2
    nz = nrm[:, 2] / np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)
    zc = tri[:, :, 2].mean(axis=1)
    lo = tri[:, :, 2].min()
    bed = (nz < -0.999) & (np.abs(zc - lo) < 0.01)
    steep = (nz < -math.cos(math.radians(45)) - 1e-3) & ~bed
    down = nz[(nz < -1e-3) & ~bed]
    worst = math.degrees(math.acos(min(1.0, -down.min()))) if down.size else 0.0
    return area[bed].sum(), area[steep].sum(), 90 - worst, lo


def head_clearance(shape):
    """Smallest outward distance of any vertex from the band's skin ellipse."""
    worst = 99.0
    for v in shape.tessellate(0.05)[0]:
        x, y = v.X, v.Y
        t = math.degrees(math.atan2(x / hb.HEAD_A, y / hb.HEAD_B))
        for _ in range(30):                     # nearest point on the ellipse
            px, py = hb.ellipse_point(t)
            tx, ty = hb.ellipse_tangent(t)
            t += math.degrees(((x - px) * tx + (y - py) * ty) / 90.0)
        px, py = hb.ellipse_point(t)
        nx, ny = hb.ellipse_normal(t)
        worst = min(worst, (x - px) * nx + (y - py) * ny)
    return worst


def main():
    os.makedirs(OUT, exist_ok=True)
    v_floor, v_rim, v_top = levels()
    walls = {"lip": LIP_T, "finger": FINGER_T, "finger width (front)":
             SEAT_TOP - FRONT_FINGER_W0, "pocket rim": POCKET_RIM,
             "tongue under pocket": FLOOR_T, "block over channel": v_top - BOSS_D1 - CHANNEL}
    thin = {k: v for k, v in walls.items() if v < 1.2 - 1e-9}
    if thin:
        raise SystemExit(f"walls under 1.2 mm: {thin}")

    dock, u_rear, u_c, tip, half_w = build_dock()
    if not dock.is_valid:
        raise SystemExit("dock solid is not valid")
    band = band_end(True)
    clip = docked_clip(u_c)
    L = frame(END_S)
    # Detent: at rest the bump stands just clear of the round; sliding on, it
    # rides the anchor's flat top face.
    rc = (BOSS_D0 + BOSS_R, BOSS_TOP - BOSS_R)
    rest = (BOSS_TOP + GAP - BUMP) - (rc[1] + math.sqrt(max(0, BOSS_R ** 2 - (BUMP_D - rc[0]) ** 2)))
    ride = BOSS_TOP - (BOSS_TOP + GAP - BUMP)
    lip_l = BOSS_D1 + CHANNEL - BUMP_D
    strain = 3 * LIP_T * ride / (2 * lip_l ** 2)

    print(f"anchor: theta {_theta(S_B0):.2f} to {_theta(END_S):.2f} deg (long band), "
          f"{BOSS_T:.1f} thick, +-{BOSS_TOP:.2f} tall, slot +-{SLOT_HALF:.2f}")
    print(f"levels v: channel roof {BOSS_D1 + CHANNEL:.2f}, pocket rim {v_rim:.2f}, "
          f"pocket floor {v_floor:.2f}, bed {v_top:.2f} (capped jaw {capped_t():.2f} thick)")
    print(f"tongue u {u_rear:.2f} to {tip:.2f}, {2 * half_w:.1f} wide; pocket crown at {u_c:.2f}")
    print(f"detent: {ride:.2f} mm lip deflection sliding on, {strain * 100:.2f} % strain "
          f"at the lip root; seated gap {rest:.3f} mm")
    print(f"dock vs band end (long): {(dock & band).volume:.4f} mm3")
    print(f"docked capped electrode vs dock: {(clip & dock).volume:.4f} mm3, "
          f"vs band: {(clip & band).volume:.4f} mm3, nearest band {clip.distance_to(band):.2f} mm")
    print(f"dock's nearest approach to the skin ellipse: {head_clearance(dock):.2f} mm "
          f"(anchor's own skin face {BOSS_D0:.2f})")

    # Same part on the short band: carry it from the long anchor's frame to the short one's.
    _, end_short = hb.v3_plan(False)
    moved = frame(end_short) * L.to_local_coords(dock)
    print(f"dock vs band end (short): {(moved & band_end(False)).volume:.4f} mm3")

    # The cover as built today, and at the heaviest 3a option.
    covers = hb.wood_covers(True)
    t0, t1 = covers[-1][0], covers[-1][1]
    for wt in (hb.WOOD_T, 10.3):
        keep = hb.WOOD_T
        hb.WOOD_T = wt
        cov = hb.build_wood_cover(max(t0, t1 - 6.0), t1, [])
        hb.WOOD_T = keep
        print(f"dock vs last wooden cover's end, WOOD_T {wt}: {(dock & cov).volume:.4f} mm3")

    part = to_print(dock)
    p = os.path.join(OUT, "ear_dock.stl")
    export_stl(part, p)
    bed, steep, worst, lo = print_checks(p)
    bb = part.bounding_box()
    print(f"ear_dock  {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm, "
          f"{part.volume / 1000:.2f} cm3, {part.volume * 1.24 / 1000:.1f} g PLA")
    print(f"print: bed face {bed:.0f} mm2, overhang past 45 deg {steep:.2f} mm2, "
          f"steepest downward face {worst:.1f} deg from vertical, min z {lo:.3f}")
    print("walls: " + ", ".join(f"{k} {v:.2f}" for k, v in walls.items()))

    ref = mirror(dock + band + clip, Plane.YZ)        # REF is the left ear
    export_stl(ref, os.path.join(OUT, "ear_dock_on_band_L.stl"))
    print("-> stl/ear_dock.stl, stl/ear_dock_on_band_L.stl")


if __name__ == "__main__":
    main()
