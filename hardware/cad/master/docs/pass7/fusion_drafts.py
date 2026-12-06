# Drafts for fusion_master.py, written while the studies run. Spliced in once
# front_relief.json and stone_seats.json exist and their contracts are confirmed.

# ---------------------------------------------------------------- frontplate 'relief'
RELIEF_FILE = "front_relief.json"   # written by software/utilities/front_relief.py; docs/front-relief.md


def _relief():
    with open(os.path.join(HERE, RELIEF_FILE)) as fh:
        return json.load(fh)


def _relief_step(comp, body, cut):
    rel = _relief()
    v0 = body.volume
    groups = {}
    for r in rel.get("reliefs", []):
        groups.setdefault((round(r["z0"], 3), round(r["z1"], 3)), []).append(r)
    for (z0, z1), items in sorted(groups.items()):
        sk = comp.sketches.add(comp.xYConstructionPlane)
        sk.name = "relief z %.2f..%.2f" % (z0, z1)
        sk.isComputeDeferred = True
        for r in items:
            if "loop" in r:
                _spline(sk, [tuple(p) for p in r["loop"]], True)
            else:
                sk.sketchCurves.sketchCircles.addByCenterRadius(
                    adsk.core.Point3D.create(r["x"] * MM, r["y"] * MM, 0.0), r["r"] * MM)
        sk.isComputeDeferred = False
        _extrude(comp, _all_profiles(sk), z1 - z0, cut, start=z0, bodies=[body])
        body = comp.bRepBodies.item(0)
        log("   %d relief(s) z %.2f..%.2f" % (len(items), z0, z1))
    op = rel.get("opening")
    if op and op.get("loop"):
        sk = comp.sketches.add(comp.xYConstructionPlane)
        sk.name = "eye opening, relieved %.2f" % op.get("offset", 0.0)
        sk.isComputeDeferred = True
        _spline(sk, [tuple(p) for p in op["loop"][::2]], True)
        sk.isComputeDeferred = False
        if sk.profiles.count != 1:
            raise RuntimeError("the opening gave %d profiles, wanted 1" % sk.profiles.count)
        _extrude(comp, sk.profiles.item(0), op["z1"] - op["z0"] + 2.0, cut, start=op["z0"] - 1.0, bodies=[body])
        body = comp.bRepBodies.item(0)
        log("   opening relieved by %.2f" % op.get("offset", 0.0))
    log("   front: %.3f -> %.3f cm3 (%.1f mm3 of wood off), lumps %d" % (
        v0, body.volume, (v0 - body.volume) * 1000, body.lumps.count))
    if body.lumps.count != 1:
        raise RuntimeError("the reliefs cut the front in %d" % body.lumps.count)


# ---------------------------------------------------------------- stones from traced seats
SEATS_FILE = "stone_seats.json"     # written by software/utilities/stone_seats.py; docs/stone-seats.md


def _seats():
    with open(os.path.join(HERE, SEATS_FILE)) as fh:
        return json.load(fh)["stones"]


def _loop_profile(comp, name, loop):
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = name
    sk.isComputeDeferred = True
    _spline(sk, [tuple(p) for p in loop[::2]], True)
    sk.isComputeDeferred = False
    if sk.profiles.count != 1:
        raise RuntimeError("%s gave %d profiles, wanted 1" % (name, sk.profiles.count))
    sk.isVisible = False
    return sk.profiles.item(0)


def _cup_features(comp, seat):
    """The traced cup, built as features on top of the base-feature bodies:
    body 0 is the spigot, and it becomes the cradle."""
    ops = adsk.fusion.FeatureOperations
    cradle = comp.bRepBodies.item(0)
    z_floor = ARM_T + CUP_FLOOR
    depth = seat["seat_depth"]
    _extrude(comp, _loop_profile(comp, "cup outer", seat["outer"]), CUP_FLOOR + depth, ops.JoinFeatureOperation,
             start=ARM_T, bodies=[cradle])
    cradle = comp.bRepBodies.item(0)
    _extrude(comp, _loop_profile(comp, "cup seat", seat["seat"]), depth + 1.0, ops.CutFeatureOperation,
             start=z_floor, bodies=[cradle])
    for k, pr in enumerate(seat.get("prongs", [])):
        cradle = comp.bRepBodies.item(0)
        _extrude(comp, _loop_profile(comp, "prong %d" % (k + 1), pr["loop"]), pr["z1"] - pr["z0"],
                 ops.JoinFeatureOperation, start=z_floor + pr["z0"], bodies=[cradle])
    cradle = comp.bRepBodies.item(0)
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = "light tube"
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), LIGHT_D / 2 * MM)
    sk.isVisible = False
    _extrude(comp, sk.profiles.item(0), z_floor + depth + 3.0, ops.CutFeatureOperation, start=-1.0, bodies=[cradle])
    cradle = comp.bRepBodies.item(0)
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = "M2 pilots"
    for sy in (CRADLE_SCREW_R, -CRADLE_SCREW_R):
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, sy * MM, 0), 0.8 * MM)
    sk.isVisible = False
    _extrude(comp, _all_profiles(sk), z_floor - 0.4 + 1.0, ops.CutFeatureOperation, start=-1.0, bodies=[cradle])
    stone = _extrude(comp, _loop_profile(comp, "stone", seat["stone"]), seat["thick"], ops.NewBodyFeatureOperation,
                     start=z_floor + CREST_GAP).bodies.item(0)
    return comp.bRepBodies.item(0), stone
