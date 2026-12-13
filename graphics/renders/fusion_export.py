"""Export the Tarot Crown Master from Fusion as one STL per body, in world position, mm.

Run inside Fusion (Scripts and Add-Ins), or through the Fusion MCP with a loader that execs
this file and calls export(). It only reads the design: nothing is created, moved or saved.

Every body goes out already transformed into assembly coordinates, so render.py can import
the lot and have the crown assembled. A manifest.json beside the meshes records, for each
file, where it came from in the browser tree, whether it was visible, its world bounding
box and the Fusion appearance on it. render.py reads only the manifest and the STLs.

Meshes are written outside ~/Documents on purpose: that folder is iCloud-synced, and an
evicted mesh makes a later Blender run hang without a word. They are derived data, so a
cache is the right home; re-run this to rebuild them.
"""

import json
import os
import re
import struct

import adsk.core
import adsk.fusion

OUT_DEFAULT = os.path.expanduser("~/.cache/crown-render/meshes")

# Second poses of the same parts. Exporting them would double every wing.
SKIP_TOP = ("wing (folded, hidden)", "wing L (folded, hidden)")

QUALITY = {
    "low": adsk.fusion.TriangleMeshQualityOptions.LowQualityTriangleMesh,
    "normal": adsk.fusion.TriangleMeshQualityOptions.NormalQualityTriangleMesh,
    "high": adsk.fusion.TriangleMeshQualityOptions.HighQualityTriangleMesh,
    "veryhigh": adsk.fusion.TriangleMeshQualityOptions.VeryHighQualityTriangleMesh,
}

CM_TO_MM = 10.0


def _safe(text):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", text).strip("_")


def _top_of(occ):
    # Walk up to the top-level occurrence. Not parsed from the path string: one part is
    # named "eye_yaw_rod_bolted (PLA + M2)", and "+" is also the path separator.
    cur = occ
    while cur.assemblyContext:
        cur = cur.assemblyContext
    return cur.name.rsplit(":", 1)[0].strip()


def _write_stl(path, coords, indices, matrix=None):
    """Binary STL in mm. coords are flat cm triples; matrix is a row-major 4x4 in cm."""
    if matrix is not None:
        m = matrix
        moved = [0.0] * len(coords)
        for i in range(0, len(coords), 3):
            x, y, z = coords[i], coords[i + 1], coords[i + 2]
            moved[i] = m[0] * x + m[1] * y + m[2] * z + m[3]
            moved[i + 1] = m[4] * x + m[5] * y + m[6] * z + m[7]
            moved[i + 2] = m[8] * x + m[9] * y + m[10] * z + m[11]
        coords = moved

    count = len(indices) // 3
    buf = bytearray(84 + 50 * count)
    struct.pack_into("<I", buf, 80, count)
    lo = [1e30, 1e30, 1e30]
    hi = [-1e30, -1e30, -1e30]
    off = 84
    s = CM_TO_MM
    for t in range(count):
        a = indices[3 * t] * 3
        b = indices[3 * t + 1] * 3
        c = indices[3 * t + 2] * 3
        vals = (
            coords[a] * s, coords[a + 1] * s, coords[a + 2] * s,
            coords[b] * s, coords[b + 1] * s, coords[b + 2] * s,
            coords[c] * s, coords[c + 1] * s, coords[c + 2] * s,
        )
        struct.pack_into("<12f", buf, off, 0.0, 0.0, 0.0, *vals)
        off += 50
        for k in range(9):
            axis = k % 3
            v = vals[k]
            if v < lo[axis]:
                lo[axis] = v
            if v > hi[axis]:
                hi[axis] = v
    with open(path, "wb") as handle:
        handle.write(buf)
    return count, lo, hi


def _name_of(thing):
    try:
        return thing.name if thing else ""
    except Exception:
        return ""


def export(batch=None, exclude=(), out=None, quality="high"):
    """Export leaves whose top-level name is in `batch` (None means every one), minus
    any in `exclude`. Batches merge into the same manifest, so a big design can go out
    in several calls."""
    out = out or OUT_DEFAULT
    os.makedirs(out, exist_ok=True)

    app = adsk.core.Application.get()
    doc = app.activeDocument
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent

    try:
        version = doc.dataFile.versionNumber
    except Exception:
        version = None

    manifest_path = os.path.join(out, "manifest.json")
    manifest = {"document": doc.name, "version": version, "units": "mm", "parts": {}}
    if os.path.exists(manifest_path):
        with open(manifest_path) as handle:
            old = json.load(handle)
        manifest["parts"] = old.get("parts", {})

    done = 0
    tris_total = 0
    for i in range(root.allOccurrences.count):
        occ = root.allOccurrences.item(i)
        if occ.childOccurrences.count:
            continue
        path = occ.fullPathName
        top = _top_of(occ)
        if top in SKIP_TOP or top in exclude:
            continue
        if batch is not None and top not in batch:
            continue

        for j in range(occ.bRepBodies.count):
            body = occ.bRepBodies.item(j)  # a proxy: its mesh is already in world position
            calc = body.meshManager.createMeshCalculator()
            calc.setQuality(QUALITY[quality])
            mesh = calc.calculate()
            fname = _safe(path) + "__" + _safe(body.name) + ".stl"
            n, lo, hi = _write_stl(
                os.path.join(out, fname), mesh.nodeCoordinatesAsFloat, mesh.nodeIndices
            )
            manifest["parts"][fname] = {
                "top": top,
                "path": path,
                "body": body.name,
                "kind": "brep",
                "visible": bool(occ.isVisible and body.isVisible),
                "tris": n,
                "bbox_mm": [lo, hi],
                "appearance": _name_of(body.appearance),
                "material": _name_of(body.material),
            }
            done += 1
            tris_total += n

        meshes = occ.component.meshBodies
        if meshes.count:
            world = occ.transform2.asArray()
            for j in range(meshes.count):
                mb = meshes.item(j)  # native: component coordinates, so place it by hand
                mesh = mb.displayMesh
                fname = _safe(path) + "__" + _safe(mb.name) + ".stl"
                n, lo, hi = _write_stl(
                    os.path.join(out, fname),
                    mesh.nodeCoordinatesAsFloat,
                    mesh.nodeIndices,
                    world,
                )
                manifest["parts"][fname] = {
                    "top": top,
                    "path": path,
                    "body": mb.name,
                    "kind": "mesh",
                    "visible": bool(occ.isVisible and mb.isVisible),
                    "tris": n,
                    "bbox_mm": [lo, hi],
                    "appearance": _name_of(mb.appearance),
                    "material": _name_of(mb.material),
                }
                done += 1
                tris_total += n

    manifest["document"] = doc.name
    manifest["version"] = version
    with open(manifest_path, "w") as handle:
        json.dump(manifest, handle, indent=1)

    print("exported %d bodies, %d triangles, to %s" % (done, tris_total, out))
    print("manifest now holds %d parts (document %s v%s)" % (len(manifest["parts"]), doc.name, version))
    return done


def run(_context: str):
    export()
