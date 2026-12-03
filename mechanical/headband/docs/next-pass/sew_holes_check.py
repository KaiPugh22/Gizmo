"""Checks on the arms' sewing holes, built 2026-12-01 (next-pass.md, "Built 2026-12-01: sewing holes in the arms").

Read-only on the generator: imports headband.py and the backup docs/headband_before_sew_holes.py, never
calls main(). Reads the arm STLs from ../../stl and ../../stl/before_sew_holes. Writes one file,
arm_sew_holes_2026-12-01.json beside this script, which arm_sew_holes_picture.py draws from.
    ~/.local/share/crown-cad/bin/python -I sew_holes_check.py

1. every arm STL, before and after: unpaired and non-manifold edges, exact vertex keys;
2. spring_force (slot back / nominal / slot forward, as printed) and slot_travel, before against after;
3. per arm and material: the holes, the full-thickness plastic round each (largest solid disc through
   z 0.05 to PAD_T - 0.05 on the arm without them), the clearance along the centreline to the bend zone
   and the spring root, the clearance to the dome at its nearest slot position, and the volume the holes
   took against what n holes of that size should take.
"""
import importlib.util
import json
import math
import os
import sys

sys.dont_write_bytecode = True
import numpy as np
from build123d import Align, Cylinder, Pos

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
STL = os.path.join(ROOT, "stl")
OLD_STL = os.path.join(STL, "before_sew_holes")
JSON_OUT = os.path.join(HERE, "arm_sew_holes_2026-12-01.json")


def load(path, name):
    sp = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return mod


hb = load(os.path.join(ROOT, "headband.py"), "headband")
old = load(os.path.join(ROOT, "docs", "headband_before_sew_holes.py"), "headband_old")


def open_edges(path):
    """(triangles, unpaired edges, edges shared by more than two triangles), exact vertex keys."""
    with open(path, "rb") as fh:
        data = fh.read()
    n = int.from_bytes(data[80:84], "little")
    rec = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]),
                        count=n, offset=84)
    v = np.ascontiguousarray(rec["v"].reshape(-1, 3))
    keys = v.view(np.dtype((np.void, 12))).ravel()
    _, idx = np.unique(keys, return_inverse=True)
    tri = idx.reshape(-1, 3)
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    e.sort(axis=1)
    _, counts = np.unique(e, axis=0, return_counts=True)
    return n, int((counts == 1).sum()), int((counts > 2).sum())


def arm_files():
    for name, spec in hb.ARMS.items():
        for mat in hb.MATERIALS:
            if spec.get("single"):
                yield f"{name}_{mat}"
            else:
                yield f"{name}_R_{mat}"
                yield f"{name}_L_{mat}"


# --- 1. watertight -----------------------------------------------------------
print("1. arm STLs, unpaired / non-manifold edges (exact vertex keys), before -> after:")
for f in arm_files():
    b = open_edges(os.path.join(OLD_STL, f + ".stl"))
    a = open_edges(os.path.join(STL, f + ".stl"))
    print("   %-26s %6d tris %d / %d  ->  %6d tris %d / %d" % (f, b[0], b[1], b[2], a[0], a[1], a[2]))

# --- 2. springs -----------------------------------------------------------------
print()
print("2. spring_force at 3 mm, slot back / nominal / forward, as printed (N), and slot_travel (mm):")
worst = 0.0
for name in hb.ARMS:
    for mat in hb.MATERIALS:
        rows = []
        for mod in (old, hb):
            spec = mod.ARMS[name]
            half = mod.slot_travel(spec, mat) / 2.0
            spool = mod.PRINTED_IN[mat]
            rows.append([mod.spring_force(spec, mat, slot_offset=o, printed_in=spool)
                         for o in (-half, 0.0, half)] + [mod.slot_travel(spec, mat)])
        d = max(abs(x - y) for x, y in zip(*rows))
        worst = max(worst, d)
        print("   %-13s %-9s %.4f / %.4f / %.4f N  travel %.3f   after: %.4f / %.4f / %.4f  %.3f   diff %.1e"
              % (name, mat, *rows[0], *rows[1], d))
print("   largest difference %.1e" % worst)

# --- 3. the holes ------------------------------------------------------------------
print()
r = hb.ARM_SEW_D / 2.0
z0, h = 0.05, hb.PAD_T - 0.1
hole_v = math.pi * r * r * hb.PAD_T
dome_r = min(hb.ELECTRODE_SIZES) / 2.0
print("3. holes: Ø%.1f drawn, %.1f of full-thickness plastic asked; dome Ø%.1f, land r%.1f"
      % (hb.ARM_SEW_D, hb.ARM_SEW_EDGE, 2 * dome_r, hb.land_radius()))


def solid_disc(arm, x, y):
    """Largest radius round (x, y) solid through the arm's full PAD_T (bisection, 0.01 mm)."""
    lo, hi = 0.0, 6.0
    for _ in range(10):
        m = (lo + hi) / 2.0
        c = Pos(x, y, z0) * Cylinder(m, h, align=(Align.CENTER, Align.CENTER, Align.MIN))
        if abs((arm & c).volume - c.volume) <= 1e-4 * c.volume:
            lo = m
        else:
            hi = m
    return lo


def seg_dist(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]
    L2 = ax * ax + ay * ay
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / L2))
    return math.hypot(p[0] - a[0] - t * ax, p[1] - a[1] - t * ay)


def project_s(pts, p):
    """Arc length of the centreline point nearest p."""
    cs = hb.cumulative_s(pts)
    best = (1e9, 0.0)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        ax, ay = b[0] - a[0], b[1] - a[1]
        L2 = ax * ax + ay * ay
        t = max(0.0, min(1.0, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / L2))
        d = math.hypot(p[0] - a[0] - t * ax, p[1] - a[1] - t * ay)
        if d < best[0]:
            best = (d, cs[i] + t * math.sqrt(L2))
    return best[1]


out = {"ARM_SEW_D": hb.ARM_SEW_D, "ARM_SEW_EDGE": hb.ARM_SEW_EDGE, "dome_r": dome_r,
       "land_r": hb.land_radius(), "WIRE_LOOP_D": hb.WIRE_LOOP_D, "arms": {}}
least = {"plastic": 1e9, "bend": 1e9, "spring": 1e9, "dome": 1e9}
for name, spec in hb.ARMS.items():
    spec["_name"] = name
    for mat in hb.MATERIALS:
        hb.ARM_SEW_HOLES = False
        a0 = hb.build_arm(spec, mat)
        if not a0.is_valid:
            a0 = a0.fix()
        hb.ARM_SEW_HOLES = True
        a1 = hb.build_arm(spec, mat)
        _nm, _mat, kept, skipped = hb.SEW_REPORT[-1]
        sched, spring_s, _ = hb.spring_plan(spec, mat)
        bend_lo, bend_hi = sched[1][0], sched[1][1]
        sa, sb = hb.slot_ends(spec, mat)
        removed = a0.volume - a1.volume
        rows = []
        for i, (x, y, where) in enumerate(kept):
            others = [math.hypot(x - q[0], y - q[1]) - 2 * r for j, q in enumerate(kept) if j != i]
            plastic = min([solid_disc(a0, x, y) - r] + others)
            s = project_s(spec["pts"], (x, y))
            to_bend = (bend_lo - s - r) if where == "plate" else (s - bend_hi - r)
            to_spring = spring_s - s - r
            to_dome = seg_dist((x, y), sa, sb) - dome_r - r
            least["plastic"] = min(least["plastic"], plastic)
            least["bend"] = min(least["bend"], to_bend)
            least["spring"] = min(least["spring"], to_spring)
            least["dome"] = min(least["dome"], to_dome)
            rows.append(dict(x=x, y=y, where=where, s=s, plastic=plastic, to_bend=to_bend,
                             to_spring=to_spring, to_dome=to_dome))
        n_p = sum(1 for k in kept if k[2] == "plate")
        print("   %-13s %-9s plate %d, rib %d, left out %d; took %.3f mm3 = %d x %.3f %s"
              % (name, mat, n_p, len(kept) - n_p, len(skipped), removed, len(kept), hole_v,
                 "ok" if abs(removed - len(kept) * hole_v) < 1e-3 else "MISMATCH"))
        for q in rows:
            print("       %-5s (%6.2f, %6.2f) s %5.2f  plastic round it %.2f  to the bend zone %.2f"
                  "  to the spring root %.2f  to the dome %.2f"
                  % (q["where"], q["x"], q["y"], q["s"], q["plastic"], q["to_bend"], q["to_spring"],
                     q["to_dome"]))
        loop_s = max(sched[0][1] - hb.WIRE_LOOP_D / 2.0 - hb.STRAIN_MARGIN,
                     hb.PIVOT_R + hb.WIRE_LOOP_D / 2.0 + hb.STRAIN_MARGIN)  # as build_arm puts it
        (lx, ly), _w = hb.sample_at(spec["pts"], spec["halfw"], hb.cumulative_s(spec["pts"]), loop_s)
        out["arms"][f"{name}_{mat}"] = dict(
            name=name, material=mat, holes=rows, sched=[list(e) for e in sched], spring_s=spring_s,
            slot=[list(sa), list(sb)], lash=[lx, ly])
print("   least, over every arm and material: plastic round a hole %.2f, to a bend zone %.2f,"
      " to a spring root %.2f, to the dome %.2f" % (least["plastic"], least["bend"], least["spring"],
                                                  least["dome"]))
with open(JSON_OUT, "w") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
print("wrote", JSON_OUT)
