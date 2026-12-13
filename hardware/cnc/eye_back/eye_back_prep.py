"""
The split eye back's two oak parts set up for the Z1: each part moved into its block, its small holes and nut
pockets plugged in the model the T20 carves, and those holes and pockets listed as their own operations.
README.md says why.

    <mesh python> -I hardware/cnc/eye_back/eye_back_prep.py        (trimesh + manifold3d; the scratch meshvenv)
    EYE_BACK_BLOCK_PLATE=W,L,T  EYE_BACK_BLOCK_CUP=W,L,T             (the stock; placeholders until Kai measures)

Writes, per part, eye_back/<part>/: parts/<name>.stl (the carving model, block frame), real/<name>.stl (the part as
designed, block frame), layout.json (block1's format, for nc_sim and friends), ops.json (holes and pockets).
"""
import json, math, os, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SPLIT = os.path.join(GIZMO, "hardware", "cad", "master", "eye_back_split")
sys.path.insert(0, os.path.join(GIZMO, "hardware", "cad", "master", "tools"))
import eye_back_mesh as em      # noqa: E402  (boolean, zcyl)

RING_HERE = 1.95                # block1's one-bit slot round the part
MIN_EDGE = 2.0                  # wood between the slot and every face of the block


def block(part):
    d = {"plate": "118,100,21.5", "cup": "82,100,21.5"}[part]
    return tuple(float(v) for v in os.environ.get("EYE_BACK_BLOCK_" + part.upper(), d).split(","))


def solid_runs(mesh, x, y):
    """The z intervals of solid along the vertical line through (x, y)."""
    loc, _, _ = mesh.ray.intersects_location([[x, y, -200.0]], [[0, 0, 1.0]], multiple_hits=True)
    z = np.sort(loc[:, 2]) if len(loc) else np.array([])
    z = z[np.concatenate([[True], np.diff(z) > 1e-4])] if len(z) else z
    return [(z[i], z[i + 1]) for i in range(0, len(z) - 1, 2)]


def inside(runs, z):
    return any(a <= z <= b for a, b in runs)


def plug_ranges(mesh, x, y, ring_r, z_lo, z_hi, step=0.05):
    """z ranges where the axis is empty but a ring of ring_r round it is solid: the hole to plug."""
    c = solid_runs(mesh, x, y)
    rings = [solid_runs(mesh, x + ring_r * math.cos(t), y + ring_r * math.sin(t))
             for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    zs = np.arange(z_lo, z_hi + 1e-9, step)
    flag = [(not inside(c, z)) and all(inside(r, z) for r in rings) for z in zs]
    out = []; s = None
    for z, f in zip(zs, flag):
        if f and s is None:
            s = z
        if not f and s is not None:
            out.append((s, z - step)); s = None
    if s is not None:
        out.append((s, zs[-1]))
    return [(a, b) for a, b in out if b - a > 0.2]


def native_ops(part):
    """Holes and pockets in the eye's native frame, from eye_back_split.json and the builder's numbers
    (hardware/cad/master/tools/eye_back_split.py)."""
    spec = json.load(open(os.path.join(SPLIT, "eye_back_split.json")))
    rep = spec["report"]
    ops = []
    if part == "plate":
        for h in spec["holes"]:
            if h["what"].startswith("front M2.5"):
                ops.append(dict(kind="spot", x=h["x"], y=h["y"], d=h["d"], side="top", depth=round(-h["z_bottom"], 2),
                                what=h["what"] + " pilot", ring=1.6, plug=1.15))
            elif h["what"].startswith("back plate"):
                ops.append(dict(kind="spot", x=h["x"], y=h["y"], d=h["d"], side="bottom", depth=h["depth"],
                                what=h["what"] + " pilot", ring=1.6, plug=1.15))
            elif h["what"].startswith("M3 countersunk"):
                ops.append(dict(kind="through", x=h["x"], y=h["y"], d=h["d"], csk=h["csk_d"], csk_side="top",
                                cb_r=h["cb_r"], cb_depth=h["csk_sink"], lip_clear_r=h["lip_clear_r"], face_native=0.0,
                                what="M3 x 20 countersunk, plate to cup", ring=4.1, plug=3.9))
    else:
        for x, y in rep["m3"]:
            ops.append(dict(kind="bore", x=x, y=y, d=2.5, side="top", depth=6.8, what="M3 pilot in a pillar",
                            ring=1.9, plug=1.3))
        for k, (x, y) in rep["board"]["posts"].items():
            ops.append(dict(kind="spot", x=x, y=y, d=1.6, side="top", depth=5.0, what="M2 pilot, board post %s" % k,
                            ring=1.4, plug=0.85))
        for s in (1, -1):
            ops.append(dict(kind="nut", x=46.0, y=s * 42.5 / 2, d=3.4, af=5.9, what="fishing eye: M3 nut pocket and bolt hole",
                            ring=4.05, plug=3.95))
    return ops


def prep(part):
    W, L, T = block(part)
    src = trimesh.load(os.path.join(SPLIT, "eye_back_wood.stl" if part == "plate" else "eye_back_cup.stl"))
    lo, hi = src.bounds
    need_w = (hi[0] - lo[0]) + 2 * (RING_HERE + 3.175 / 2 + MIN_EDGE)
    need_l = (hi[1] - lo[1]) + 2 * (RING_HERE + 3.175 / 2 + MIN_EDGE)
    if W < need_w - 1e-6 or L < need_l - 1e-6:
        raise SystemExit("%s: block %.1f x %.1f is too small, the slot needs %.1f x %.1f" % (part, W, L, need_w, need_l))
    if T < (hi[2] - lo[2]) + 0.5 + 2.0:
        raise SystemExit("%s: block %.1f thick is too thin for %.2f + 0.5 facing + 2 under" % (part, T, hi[2] - lo[2]))
    dx = round(W / 2 - (lo[0] + hi[0]) / 2, 3)
    dy = round(L / 2 - (lo[1] + hi[1]) / 2, 3)
    dz = round((T - 0.5) - hi[2], 3)
    mv = lambda m: m.copy().apply_translation((dx, dy, dz))
    real = mv(src)
    plugs = []
    ops = []
    for o in native_ops(part):
        x, y = o["x"] + dx, o["y"] + dy
        rng = plug_ranges(real, x, y, o["ring"], real.bounds[0][2] - 0.1, real.bounds[1][2] + 0.1)
        if not rng:
            raise SystemExit("%s: no hole found at %.2f %.2f (%s)" % (part, o["x"], o["y"], o["what"]))
        if "face_native" in o:                      # plugged only up to the face: above it is cut as designed
            rng = [(a, min(b, o["face_native"] + dz)) for a, b in rng if a < o["face_native"] + dz]
        for a, b in rng:
            plugs.append(em.zcyl(x, y, a - 0.02, b + 0.02, o["plug"]))
        runs = solid_runs(real, x, y)
        rec = dict(o, x=round(x, 3), y=round(y, 3), native=[o["x"], o["y"]], void=[[round(a, 3), round(b, 3)] for a, b in rng])
        # mouths: where the hole opens to the top and to the bottom of the part
        rec["z_top_mouth"] = round(max(b for a, b in rng), 3)
        if "face_native" in o:
            rec["z_face"] = round(o["face_native"] + dz, 3)
        rec["z_bot_mouth"] = round(min(a for a, b in rng), 3)
        rec["solid_runs"] = [[round(a, 3), round(b, 3)] for a, b in runs]
        ops.append(rec)
    # the plugs stacked on the part, not unioned: the height maps and OpenCAMLib only need triangles, and a manifold
    # union re-triangulated a float32 crack in the plate's back into a false 1 mm slope (2026-12-07)
    carve = trimesh.util.concatenate([real] + plugs)
    d = os.path.join(HERE, part)
    for sub in ("parts", "real"):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    name = "eye_back_" + part
    carve.export(os.path.join(d, "parts", name + ".stl"))
    real.export(os.path.join(d, "real", name + ".stl"))
    box = [float(carve.bounds[0][0]), float(carve.bounds[0][1]), float(carve.bounds[1][0]), float(carve.bounds[1][1])]
    lay = dict(block=[W, L, T], parts={name: dict(box=box, z_bottom=float(carve.bounds[0][2]), z_top=float(carve.bounds[1][2]),
                                                  moved_from_native=[dx, dy, dz], provisional=False)},
               parts_dir=os.path.join(d, "parts"), holes_file=os.path.join(d, "holes_unused.json"), flip="x",
               ring=RING_HERE, eye_near=[dx, dy], shift_x=0.0, fusion_block_w=W, moved=[dx, dy, dz],
               frame="the eye's native frame moved into the block: native x along X, native z up (the %s up first); "
                     "bottom side turned like a page" % ("split face" if part == "plate" else "rim"))
    json.dump([], open(lay["holes_file"], "w"))
    json.dump(lay, open(os.path.join(d, "layout.json"), "w"), indent=1)
    json.dump(dict(part=name, moved=[dx, dy, dz], ops=ops), open(os.path.join(d, "ops.json"), "w"), indent=1)
    print("%s: block %g x %g x %g, moved %s, part z %.2f..%.2f, %d ops, carve %.2f cm3 (real %.2f), watertight %s" % (
        part, W, L, T, (dx, dy, dz), carve.bounds[0][2], carve.bounds[1][2], len(ops), carve.volume / 1000,
        real.volume / 1000, carve.is_watertight))
    for o in ops:
        print("   %-44s at %7.2f %7.2f  void %s" % (o["what"], o["x"], o["y"], o["void"]))


if __name__ == "__main__":
    for p in (sys.argv[1:] or ["plate", "cup"]):
        prep(p)
