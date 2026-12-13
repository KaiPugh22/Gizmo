"""Re-import changed meshes into the Fusion document `EEG Headband v1`, in place.

Run from the Fusion MCP, with EEG Headband v1 the active document, one batch per call:

    exec(open(PATH).read()); reimport(["wood_plate1_R", ...])

Each name is a component in the document. Its mesh body is swapped for the file below, inside the same
component and occurrence, so the occurrence's visibility and the master's link to it stay as they were.
The new body takes the old one's name and appearance, and is checked against the file's bounding box
(position as well as size: everything here is in band frame). A name with no component yet gets a new,
hidden one. A raise rolls the whole call back.

Why in place, and which files: ../handoff.md, "What is in the Fusion document".
"""
import os

import adsk.core
import adsk.fusion

HB = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(PATH)) if 'PATH' in globals()
                                   else '/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/headband/docs/next-pass',
                                   '..', '..'))
STL = os.path.join(HB, 'stl')
PLACED = os.path.join(STL, 'placed_for_fusion')
ENGRAVED = os.path.join(STL, 'engraved')   # the covers with the star chart cut in: ../../../engravings/README.md, 'Band covers: stars in CAD'

# component -> (file, appearance donor for a new component)
FILES = {
    'wood_keystone': (os.path.join(ENGRAVED, 'wood_keystone.stl'), None),
    'wood_plate1_R': (os.path.join(ENGRAVED, 'wood_plate1_R.stl'), None),
    'wood_plate1_L': (os.path.join(ENGRAVED, 'wood_plate1_L.stl'), None),
    'wood_plate2_R': (os.path.join(ENGRAVED, 'wood_plate2_R.stl'), None),
    'wood_plate2_L': (os.path.join(ENGRAVED, 'wood_plate2_L.stl'), None),
    'wood_plate1_short_R': (os.path.join(ENGRAVED, 'wood_plate1_short_R.stl'), 'wood_plate1_R'),
    'wood_plate1_short_L': (os.path.join(ENGRAVED, 'wood_plate1_short_L.stl'), 'wood_plate1_L'),
    'pad_cap_v4': (os.path.join(STL, 'pad_cap.stl'), None),
    'band_v4_short': (os.path.join(STL, 'band_v3_short.stl'), None),
    'pod_forehead_R': (os.path.join(PLACED, 'pod_forehead_R.stl'), None),
    'pod_forehead_L': (os.path.join(PLACED, 'pod_forehead_L.stl'), None),
    'arm_rim_R': (os.path.join(PLACED, 'arm_rim_R.stl'), None),
    'arm_rim_L': (os.path.join(PLACED, 'arm_rim_L.stl'), None),
    'arm_mastoid_R': (os.path.join(PLACED, 'arm_mastoid_R.stl'), None),
    'arm_mastoid_L': (os.path.join(PLACED, 'arm_mastoid_L.stl'), None),
    'pod_bias': (os.path.join(PLACED, 'pod_bias.stl'), None),
    # the under-eye arms: a third set at their own station (theta 74) since 2026-12-09, worn with arm_rim, so no
    # longer hidden alternatives to it (../under-eye-arms.md, "A third set"). arm_rim only lends its appearance.
    # wood_plate1_* above: plate1 grew for that station and stl/engraved/ is not re-cut yet, so the engraved
    # files are the old length until graphics/engravings/band_stars_cad.py runs again.
    'arm_infraorbital_R': (os.path.join(PLACED, 'arm_infraorbital_R.stl'), 'arm_rim_R'),
    'arm_infraorbital_L': (os.path.join(PLACED, 'arm_infraorbital_L.stl'), 'arm_rim_L'),
    # the same arms bent to touching (formed_arm.py --mesh), display only: the flat ones above are what prints, but
    # this arm only reaches under the eye once its wrap is folded (../under-eye-arms.md, "The wrap")
    'arm_infraorbital_R_formed': (os.path.join(PLACED, 'arm_infraorbital_R_formed.stl'), 'arm_rim_R'),
    'arm_infraorbital_L_formed': (os.path.join(PLACED, 'arm_infraorbital_L_formed.stl'), 'arm_rim_L'),
    'assembly_v4': (os.path.join(PLACED, 'assembly_v4.stl'), None),
}
TOL = 0.02   # mm, bounding box against the file


def _stl_box(path):
    import struct
    with open(path, 'rb') as f:
        f.seek(80)
        n = struct.unpack('<I', f.read(4))[0]
        data = f.read(50 * n)
    lo = [1e9] * 3
    hi = [-1e9] * 3
    for i in range(n):
        v = struct.unpack_from('<9f', data, 50 * i + 12)
        for k in range(9):
            a = k % 3
            if v[k] < lo[a]:
                lo[a] = v[k]
            if v[k] > hi[a]:
                hi[a] = v[k]
    return n, lo, hi


def _occ(root, name):
    for o in root.occurrences:
        if o.component.name == name:
            return o
    return None


def reimport(names):
    app = adsk.core.Application.get()
    doc = app.activeDocument
    if doc.name != 'EEG Headband v1':
        raise RuntimeError('make EEG Headband v1 the active document, not %r' % doc.name)
    design = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
    root = design.rootComponent
    for name in names:
        path, donor = FILES[name]
        if not os.path.exists(path):
            raise RuntimeError('%s is missing' % path)
        n_file, lo, hi = _stl_box(path)
        occ = _occ(root, name)
        created = occ is None
        if created:
            occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
            occ.component.name = name
        comp = occ.component
        if not occ.transform2.isEqualTo(adsk.core.Matrix3D.create()):
            raise RuntimeError('%s is not at identity; the files are in band frame' % name)
        old = [comp.meshBodies.item(i) for i in range(comp.meshBodies.count)]
        # the timeline features that made them. A mesh import is a "Base Mesh Feature", which the API
        # gives only as a plain Feature (MeshBody.baseOrFormFeature returns None), so find it by name
        tl = design.timeline
        old_feats = []
        for i in range(tl.count):
            it = tl.item(i)
            e = it.entity
            if 'Mesh Feature' in it.name and e is not None and e.parentComponent and \
                    e.parentComponent.name == name:
                old_feats.append(e)
        look = old[0].appearance if old else None
        if created and donor:
            d = _occ(root, donor)
            if d and d.component.meshBodies.count:
                look = d.component.meshBodies.item(0).appearance
        got = comp.meshBodies.add(path, adsk.fusion.MeshUnits.MillimeterMeshUnit)
        if got is None or got.count != 1:
            raise RuntimeError('%s: the import gave %s bodies' % (name, None if got is None else got.count))
        body = got.item(0)
        bb = body.boundingBox
        blo = [bb.minPoint.x * 10, bb.minPoint.y * 10, bb.minPoint.z * 10]
        bhi = [bb.maxPoint.x * 10, bb.maxPoint.y * 10, bb.maxPoint.z * 10]
        err = max(max(abs(a - b) for a, b in zip(blo, lo)), max(abs(a - b) for a, b in zip(bhi, hi)))
        if err > TOL:
            raise RuntimeError('%s came in off the file by %.3f mm: %s..%s against %s..%s'
                               % (name, err, blo, bhi, lo, hi))
        tris = body.displayMesh.triangleCount
        for b in old:
            b.deleteMe()
        # then the now-empty features, so the timeline does not grow; the body count must not move
        for e in old_feats:
            e.deleteMe()
        if comp.meshBodies.count != 1:
            raise RuntimeError('%s ended with %d mesh bodies' % (name, comp.meshBodies.count))
        body.name = name
        if look is not None:
            body.appearance = look
        if created:
            occ.isLightBulbOn = False
        print('%-20s %s  %d triangles (file %d), box off by %.4f mm, replaced %d old body(ies)%s'
              % (name, os.path.relpath(path, HB), tris, n_file, err, len(old), ', new and hidden' if created else ''))
    tl = design.timeline
    tl.markerPosition = tl.count - 1
    tl.moveToEnd()
    bad = [tl.item(i).name for i in range(tl.count) if tl.item(i).healthState not in (0, 5)]
    print('timeline %d items, unhealthy: %s; document modified %s' % (tl.count, bad or 'none', doc.isModified))
