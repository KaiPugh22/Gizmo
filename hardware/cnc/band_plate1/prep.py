"""
The two long oak band covers (wood_plate1_R and _L, the longer shape of 2026-12-09) set up for block1's pipeline on
one blank: built fresh from headband.py, turned into the milling frame the old plate1 covers were cut in (inside up,
cut along cover_axes()'s d), laid side by side across X with their long side along Y. README.md beside this file.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/band_plate1/prep.py [--stock X Y T]

Without --stock the blank is the smallest that fits. Writes job/: parts/<name>.stl (the covers as designed, in the
blank's frame), layout.json (block1's format), holes.json (block1's format) and covers.json (each cover's frame, for
the engraving).
"""
import argparse
import json
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
HB_DIR = os.path.join(GIZMO, "hardware", "cad", "headband")
JOB = os.path.join(HERE, "job")
sys.path.insert(0, HB_DIR)

from build123d import Plane                                    # noqa: E402
from OCP.gp import gp_Trsf                                     # noqa: E402
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform        # noqa: E402
from OCP.BRepAdaptor import BRepAdaptor_Surface                # noqa: E402
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Cone         # noqa: E402
from build123d import Solid                                    # noqa: E402

R_BIT = 3.175 / 2
RING = 1.95                 # block1's one-bit slot round each part (tool centre this far off the outline)
EDGE = 2.0                  # wood left between that slot and every face of the blank (front2's rule after the crash)
WEB = 3.0                   # between the two parts' slots
FACE_TOP = 0.5              # the top is faced this much; the covers' backs touch the faced top
FACE_BOT = 0.5              # and the bottom, after the turn
STOCK_T = 21.5              # Kai's oak (blocks of 152 x 180 x 21.5)
NAMES = ["plate1_R", "plate1_L"]          # left to right on the blank
EXPECT_HOLES = 3            # three countersunk bolts per cover (theta 48, 62, 74) since 2026-12-09


def cover(nm):
    """The cover as headband.py builds it now, and its milling frame rows (as block1_parts / the master nest had for
    the old plate1: x = -band z on R, +band z on L turned 180; z = -d, the inside up)."""
    import headband as HB
    for t0, t1, ts, name, mir, ends in HB.wood_covers(True, with_ends=True):
        if name == "plate1":
            break
    else:
        raise SystemExit("headband.wood_covers has no plate1")
    cv = HB.build_wood_cover(t0, t1, ts, name, ends)
    e, d = HB.cover_axes(t0, t1)
    if nm.endswith("_L"):
        cv = HB.mirror(cv, about=Plane.YZ)
        d = (-d[0], d[1])
        x = np.array([0.0, 0.0, 1.0]); rot = 180
    else:
        x = np.array([0.0, 0.0, -1.0]); rot = 0
    z = -np.array([d[0], d[1], 0.0])
    y = np.cross(z, x)
    Rm = np.array([x, y, z])
    assert abs(np.linalg.det(Rm) - 1) < 1e-9
    return cv, Rm, rot, (t0, t1, list(ts))


def trsf(M, t=(0, 0, 0)):
    T = gp_Trsf()
    T.SetValues(*M[0], t[0], *M[1], t[1], *M[2], t[2])
    return T


def moved(shape, T):
    return Solid(BRepBuilderAPI_Transform(shape.wrapped, T, True).Shape())


def stl_write(path, s, tol=0.005):
    v, t = s.tessellate(tol, 0.1)
    V = np.array([(p.X, p.Y, p.Z) for p in v], float)
    T = V[np.array(t)].astype("<f4")
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(T), dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("x", "<u2")]))
    rec["n"], rec["v"] = n, T
    with open(path, "wb") as fh:
        fh.write(b"band plate1 cover".ljust(80, b" ") + struct.pack("<I", len(T)) + rec.tobytes())
    return len(T)


def holes(s, part):
    """Round holes and countersinks whose axis is the milling Z, in block1's holes.json format (holes.py)."""
    out = []
    for f in s.faces():
        ad = BRepAdaptor_Surface(f.wrapped)
        t = ad.GetType()
        if t not in (GeomAbs_Cylinder, GeomAbs_Cone):
            continue
        ax = ad.Cylinder().Axis() if t == GeomAbs_Cylinder else ad.Cone().Axis()
        dd, p = ax.Direction(), ax.Location()
        if abs(abs(dd.Z()) - 1) > 1e-3:
            continue
        c = f.center()
        n = f.normal_at(c)
        radial = np.array([c.X - p.X(), c.Y - p.Y()])
        if np.linalg.norm(radial) < 1e-6 or np.dot(radial, [n.X, n.Y]) > 0:
            continue                                   # outside faces (a boss, a round): not a hole
        fb = f.bounding_box()
        rec = dict(kind="cyl" if t == GeomAbs_Cylinder else "cone", x=round(p.X(), 3), y=round(p.Y(), 3),
                   z0=round(fb.min.Z, 3), z1=round(fb.max.Z, 3))
        if t == GeomAbs_Cylinder:
            rec["d"] = round(2 * ad.Cylinder().Radius(), 3)
        else:
            rec["half_angle_deg"] = round(abs(math.degrees(ad.Cone().SemiAngle())), 2)
            rec["d_top"] = round(2 * max(fb.max.X - p.X(), p.X() - fb.min.X), 3)
        out.append(rec)
    groups = {}
    for r in out:
        groups.setdefault((round(r["x"], 1), round(r["y"], 1)), []).append(r)
    return [dict(part=part, x=x, y=y, faces=fs) for (x, y), fs in sorted(groups.items())]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stock", nargs=3, type=float, metavar=("X", "Y", "T"))
    a = ap.parse_args()
    src = {}
    for nm in NAMES:
        cv, Rm, rot, th = cover(nm)
        s = moved(cv, trsf(Rm))
        bb = s.bounding_box()
        c = np.array([(bb.min.X + bb.max.X) / 2, (bb.min.Y + bb.max.Y) / 2, (bb.min.Z + bb.max.Z) / 2])
        src[nm] = dict(s=s, Rm=Rm, rot=rot, c=c, size=(bb.size.X, bb.size.Y, bb.size.Z), theta=th)
    th = max(v["size"][2] for v in src.values())
    wid = [src[n]["size"][0] for n in NAMES]
    lng = max(src[n]["size"][1] for n in NAMES)
    slot = RING + R_BIT                                    # outline to the slot's outer edge
    need_w = sum(wid) + 4 * slot + WEB + 2 * EDGE
    need_l = lng + 2 * slot + 2 * EDGE
    need_t = th + FACE_TOP + FACE_BOT
    W, L, T = a.stock if a.stock else (math.ceil(need_w), math.ceil(need_l), STOCK_T)
    if W > L + 1e-6:
        raise SystemExit("the blank's long side goes along Y (Kai, 2026-12-09): give --stock X Y T with Y the longer")
    if W < need_w - 1e-6 or L < need_l - 1e-6:
        raise SystemExit("the blank %g x %g is too small: the covers and their slots need %.2f x %.2f" % (W, L, need_w, need_l))
    if T < need_t - 1e-6:
        raise SystemExit("the blank is %.2f thick: the cover is %.2f, plus 0.5 faced off each side, needs %.2f" % (T, th, need_t))
    os.makedirs(os.path.join(JOB, "parts"), exist_ok=True)
    x = (W - need_w) / 2 + EDGE + slot                      # any spare width shared left and right
    y0 = (L - lng) / 2                                      # centred front to back
    parts, allh, covers = {}, [], {}
    for nm in NAMES:
        v = src[nm]
        sx, sy, sz = v["size"]
        a_ = math.radians(v["rot"])
        Rz = np.array([[math.cos(a_), -math.sin(a_), 0], [math.sin(a_), math.cos(a_), 0], [0, 0, 1]])
        off = np.array([x + sx / 2, y0 + (lng - sy) / 2 + sy / 2, T - FACE_TOP - sz / 2])
        tvec = Rz @ (-v["c"]) + off
        s = moved(v["s"], trsf(Rz, tvec))
        bb = s.bounding_box()
        n_tri = stl_write(os.path.join(JOB, "parts", nm + ".stl"), s)
        hs = holes(s, nm)
        bolts = [h for h in hs if any(f["kind"] == "cyl" and f["d"] >= 3.0 for f in h["faces"])]
        if len(bolts) != EXPECT_HOLES:
            raise SystemExit("%s: %d bolt holes found, %d expected: the design changed, look before cutting" % (nm, len(bolts), EXPECT_HOLES))
        allh += hs
        parts[nm] = dict(rot_deg=v["rot"], offset_xy=[round(float(off[0]), 4), round(float(off[1]), 4)],
                         frame_rows=v["Rm"].tolist(), centre_in_frame=v["c"].tolist(), thickness=round(sz, 3),
                         z_bottom=round(bb.min.Z, 3), z_top=round(bb.max.Z, 3),
                         box=[round(bb.min.X, 3), round(bb.min.Y, 3), round(bb.max.X, 3), round(bb.max.Y, 3)],
                         volume_mm3=round(s.volume, 1), setup1_side="inside up", triangles=n_tri,
                         theta=dict(t0=v["theta"][0], t1=v["theta"][1], bolts=v["theta"][2]))
        x += sx + 2 * slot + WEB
    json.dump(allh, open(os.path.join(JOB, "holes.json"), "w"), indent=1)
    lay = dict(block=[W, L, T], parts=parts, parts_dir=os.path.join(JOB, "parts"), holes_file=os.path.join(JOB, "holes.json"),
               flip="x", ring=RING, shift_x=0.0, fusion_block_w=W, sides=2, what="long band covers",
               need=dict(x=round(need_w, 2), y=round(need_l, 2), t=round(need_t, 2), cover_thickness=round(th, 3)),
               frame="x across the blank, y along it (the long side), z up from the bed; the covers' insides (backs) up, "
                     "flush with the faced top; turned over like a page for the faces")
    json.dump(lay, open(os.path.join(JOB, "layout.json"), "w"), indent=1)
    print("blank %g x %g x %g (smallest: %.2f x %.2f x %.2f); cover %.2f x %.2f x %.2f thick" % (
        W, L, T, need_w, need_l, need_t, max(wid), lng, th))
    for nm, p in parts.items():
        print(" %s box %s z %.3f..%.3f" % (nm, p["box"], p["z_bottom"], p["z_top"]))
    for h in allh:
        print(" ", h["part"], h["x"], h["y"], [(f["kind"], f.get("d", f.get("d_top")), f["z0"], f["z1"]) for f in h["faces"]])


if __name__ == "__main__":
    main()
