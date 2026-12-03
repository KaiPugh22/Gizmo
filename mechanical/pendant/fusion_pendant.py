"""
Fusion 360 build script for the BC-EYE pendant case.

Builds the same three parts as pendant.py (the build123d generator that writes
the STLs) as NATIVE Fusion solids, one component each, in the same coordinate
frame - so the three occurrences are already assembled where they stand.

Run it either way:
  * Fusion GUI: Utilities > ADD-INS > Scripts and Add-Ins > Scripts > green +,
    point at this file, Run.
  * Through the Fusion MCP, which execs this file and then calls stage() one
    step at a time, because the bridge times out on a single long call.

It always creates a NEW untitled design and leaves it unsaved.

PARAMETERS ARE DUPLICATED from pendant.py on purpose: Fusion's interpreter has
no build123d, and pendant.py imports it at module scope. pendant.py re-reads
the block below on every run and fails if the two have drifted, so the copy
cannot rot silently. Edit pendant.py first, then mirror it here.
"""

import math

import adsk.core
import adsk.fusion

MM = 0.1  # Fusion's internal unit is cm
LOG_PATH = "/tmp/crown_pendant_build.log"
MARKER_GROUP = "TarotCrown"
MARKER_NAME = "pendant_build"
DOC_ROOT_NAME = "BC-EYE Pendant"

STAGES = ("new", "front", "back", "bead", "report")

# === PARAMS (mirror of pendant.py) =========================================
PCB_L, PCB_W, PCB_T = 91.8, 37.5, 1.6
GLASS_L, GLASS_W, GLASS_T = 79.0, 36.7, 1.2
GLASS_FROM_TOP = 5.5
ACTIVE_L, ACTIVE_W = 66.896, 29.056
ACTIVE_FROM_TOP = 8.0
MHOLE_D = 2.2
MHOLE_INSET = 2.6
WALL = 1.8
FRONT_T = 1.2
BACK_T = 1.5
CLEAR = 0.6
BACK_RELIEF = 3.2
FRONT_CLEAR = 2.5
LIP_GAP = 0.15
LIP_W = 2.0
WIRE_SPACE = 9.0
BOTTOM_EXIT = False
CORNER_R = 6.0
POCKET_R = 1.2
EDGE_R = 1.2
WIN_OVER = 0.4
WIN_CHAMFER = 6.0
CORD_D = 3.6
CORD_X = 11.0
CORD_FLARE = 1.2
CORD_RISE = 1.0
BOLT_CLEAR_D = 2.4
BOLT_HEAD_D = 4.2
BOLT_HEAD_H = 2.2
BOLT_RELIEF = 0.5
NUT_AF = 4.0
NUT_T = 1.6
NUT_FIT = 0.25
NUT_POCKET_T = 1.8
BOSS_D = 7.0
INLAY_BORDER = 3.5
INLAY_D = 0.5
INLAY_R = 2.0
BEAD_D, BEAD_L, BEAD_BORE = 7.0, 10.0, 3.6
# === END PARAMS ============================================================


Z_BACK_IN = BACK_T
Z_PCB_BACK = Z_BACK_IN + BACK_RELIEF
Z_PCB_FRONT = Z_PCB_BACK + PCB_T
Z_GLASS_FRONT = Z_PCB_FRONT + GLASS_T
Z_INNER = Z_PCB_FRONT + FRONT_CLEAR
Z_FRONT = Z_INNER + FRONT_T

CASE_W = PCB_W + 2 * CLEAR + 2 * WALL
Y_PCB_BOT = WALL + CLEAR
Y_PCB_TOP = Y_PCB_BOT + PCB_L
CASE_L = Y_PCB_TOP + WIRE_SPACE + WALL

POCKET_W = PCB_W + 2 * CLEAR
POCKET_Y0, POCKET_Y1 = WALL, CASE_L - WALL

Y_ACTIVE_TOP = Y_PCB_TOP - ACTIVE_FROM_TOP
Y_ACTIVE_BOT = Y_ACTIVE_TOP - ACTIVE_L
APER_W = ACTIVE_W + 2 * WIN_OVER
APER_L = ACTIVE_L + 2 * WIN_OVER
Y_APER_C = (Y_ACTIVE_TOP + Y_ACTIVE_BOT) / 2
CORD_Z = Z_BACK_IN + CORD_D / 2 + CORD_RISE
Y_APER_TOP = Y_APER_C + APER_L / 2
Y_APER_BOT = Y_APER_C - APER_L / 2
INLAY_X = CASE_W / 2 - INLAY_BORDER
INLAY_TOP = (Y_APER_TOP + INLAY_BORDER, CASE_L - INLAY_BORDER)
INLAY_BOT = (INLAY_BORDER, Y_APER_BOT - INLAY_BORDER)
NUT_CIRCUM_R = (NUT_AF + NUT_FIT) / 2 / math.cos(math.radians(30))
NUT_CEIL = Z_PCB_FRONT + NUT_POCKET_T
BOLT_TIP = NUT_CEIL + BOLT_RELIEF

MHOLES = [
    (sx * (PCB_W / 2 - MHOLE_INSET), y)
    for y in (Y_PCB_BOT + MHOLE_INSET, Y_PCB_TOP - MHOLE_INSET)
    for sx in (-1, 1)
]

WARNINGS = []


def log(msg):
    print(msg)
    try:
        with open(LOG_PATH, "a") as fh:
            fh.write("%s\n" % msg)
            fh.flush()
    except Exception:
        pass


# ===========================================================================
# THIN WRAPPERS OVER THE FUSION API
# ===========================================================================

JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
NEWBODY = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
POS_ALL = adsk.fusion.ExtentDirections.PositiveExtentDirection


def p3(x, y, z=0.0):
    return adsk.core.Point3D.create(x * MM, y * MM, z * MM)


def vs(expr):
    return adsk.core.ValueInput.createByString(expr)


def plane_at(comp, z):
    """A construction plane parallel to XY, z in mm."""
    pi = comp.constructionPlanes.createInput()
    pi.setByOffset(comp.xYConstructionPlane, vs("%g mm" % z))
    return comp.constructionPlanes.add(pi)


def plane_xz_at(comp, y):
    """A plane parallel to XZ at world y, whichever way the offset runs.

    Fusion's XZ plane normal points along -Y, so a positive offset lands at
    negative y. Check where the plane actually went and flip if it is wrong -
    a plane in the wrong half-space puts the cut outside the body, which
    Fusion reports as "No target body!", not as a wrong position.
    """
    def made(value):
        pi = comp.constructionPlanes.createInput()
        pi.setByOffset(comp.xZConstructionPlane, vs("%g mm" % value))
        return comp.constructionPlanes.add(pi)

    pl = made(y)
    if abs(pl.geometry.origin.y / MM - y) > 1e-3:
        pl.deleteMe()
        pl = made(-y)
    return pl


def new_sketch(comp, name, plane=None):
    sk = comp.sketches.add(plane or comp.xYConstructionPlane)
    sk.name = name
    sk.isComputeDeferred = True
    return sk



def polygon(sk, pts_mm):
    lines = sk.sketchCurves.sketchLines
    pts = [p3(x, y) for (x, y) in pts_mm]
    prev = lines.addByTwoPoints(pts[0], pts[1])
    for pt in pts[2:]:
        prev = lines.addByTwoPoints(prev.endSketchPoint, pt)
    lines.addByTwoPoints(prev.endSketchPoint, pts[0].copy())


def rect(sk, w, l, yc=0.0, xc=0.0):
    polygon(sk, [
        (xc - w / 2, yc - l / 2), (xc + w / 2, yc - l / 2),
        (xc + w / 2, yc + l / 2), (xc - w / 2, yc + l / 2),
    ])


def octagon(sk, w, l, cut, yc=0.0):
    """Rectangle with its four corners cut off at 45 degrees."""
    hw, hl = w / 2.0, l / 2.0
    polygon(sk, [
        (-hw + cut, yc + hl), (hw - cut, yc + hl),
        (hw, yc + hl - cut), (hw, yc - hl + cut),
        (hw - cut, yc - hl), (-hw + cut, yc - hl),
        (-hw, yc - hl + cut), (-hw, yc + hl - cut),
    ])


def circle(sk, cx, cy, r):
    return sk.sketchCurves.sketchCircles.addByCenterRadius(p3(cx, cy), r * MM)


def biggest_profile(sk):
    best, area = None, -1.0
    for prof in sk.profiles:
        a = prof.areaProperties(
            adsk.fusion.CalculationAccuracy.LowCalculationAccuracy).area
        if a > area:
            best, area = prof, a
    if best is None:
        raise RuntimeError("no profile in sketch '%s'" % sk.name)
    return best


def ring_profile(sk):
    for prof in sk.profiles:
        if prof.profileLoops.count == 2:
            return prof
    raise RuntimeError("no ring profile in sketch '%s'" % sk.name)


def all_profiles(sk):
    coll = adsk.core.ObjectCollection.create()
    for prof in sk.profiles:
        coll.add(prof)
    return coll


def extrude(comp, profiles, op, distance=None, through=None, participants=None):
    ei = comp.features.extrudeFeatures.createInput(profiles, op)
    if through is not None:
        ei.setAllExtent(through)
    else:
        ei.setDistanceExtent(False, vs(distance))
    if participants:
        ei.participantBodies = participants
    return comp.features.extrudeFeatures.add(ei)


def cut_both_ways(comp, body, name, y, z, r, reach):
    """Cord passage on a plane at world y, taken `reach` mm each way.

    The profile is a circle with a rectangle hung below it down to the parting
    plane, so the passage opens onto the back plate instead of being a bore
    with a roof over it. Cutting in both directions sidesteps the question of
    which way a given construction plane calls positive - the only robust
    answer short of running it, and a hole in a wall is cheap to over-reach.
    """
    pl = plane_xz_at(comp, y)
    for sign in (1.0, -1.0):
        sk = new_sketch(comp, "%s %s" % (name, "+" if sign > 0 else "-"), pl)
        for sx in (CORD_X, -CORD_X):
            c = sk.modelToSketchSpace(p3(sx, y, z))
            sk.sketchCurves.sketchCircles.addByCenterRadius(c, r * MM)
            # The slot below the bore. Drawn corner to corner so it does not
            # matter which way the sketch's own axes happen to run.
            a = sk.modelToSketchSpace(p3(sx - r, y, Z_BACK_IN))
            b = sk.modelToSketchSpace(p3(sx + r, y, z))
            sk.sketchCurves.sketchLines.addTwoPointRectangle(a, b)
        sk.isComputeDeferred = False
        extrude(comp, all_profiles(sk), CUT,
                distance="%g mm" % (sign * reach), participants=[body])


def vertical_edges_at(body, corners, tol=0.4):
    """Z-parallel edges whose (x, y) matches one of `corners`, in mm."""
    coll = adsk.core.ObjectCollection.create()
    for edge in body.edges:
        g = edge.geometry
        if g.objectType != adsk.core.Line3D.classType():
            continue
        s, e = g.startPoint, g.endPoint
        if abs(s.x - e.x) > 1e-6 * MM or abs(s.y - e.y) > 1e-6 * MM:
            continue
        for (cx, cy) in corners:
            if abs(s.x / MM - cx) < tol and abs(s.y / MM - cy) < tol:
                coll.add(edge)
                break
    return coll


def face_at_z(body, z, tol=0.05):
    """The planar face whose plane is z = `z` mm, largest first."""
    best, area = None, -1.0
    for face in body.faces:
        geom = face.geometry
        if geom.objectType != adsk.core.Plane.classType():
            continue
        if abs(geom.origin.z / MM - z) > tol:
            continue
        if abs(abs(geom.normal.z) - 1.0) > 1e-6:
            continue
        a = face.area
        if a > area:
            best, area = face, a
    return best


def fillet_edges(comp, edges, r):
    if edges.count == 0:
        WARNINGS.append("fillet r=%g found no edges" % r)
        log("WARN fillet r=%g found no edges" % r)
        return None
    fi = comp.features.filletFeatures.createInput()
    fi.addConstantRadiusEdgeSet(edges, vs("%g mm" % r), True)
    return comp.features.filletFeatures.add(fi)


# ===========================================================================
# PARTS
# ===========================================================================


def build_front(comp):
    """Bezel, window, walls, cord exits, and the four M2 through-bolt bosses -
    counterbore from the front, hex nut trapped at the top of the stack."""
    yc = CASE_L / 2.0

    sk = new_sketch(comp, "outline", plane_at(comp, Z_BACK_IN))
    rect(sk, CASE_W, CASE_L, yc)
    sk.isComputeDeferred = False
    body = extrude(comp, biggest_profile(sk), NEWBODY,
                   distance="%g mm" % (Z_FRONT - Z_BACK_IN)).bodies.item(0)
    body.name = "pendant_front"

    fillet_edges(comp, vertical_edges_at(body, [
        (-CASE_W / 2, 0), (CASE_W / 2, 0),
        (-CASE_W / 2, CASE_L), (CASE_W / 2, CASE_L),
    ]), CORNER_R)

    # Soften the face before anything is cut into it, or the fillet has to
    # chase the window outline round as well.
    top = face_at_z(body, Z_FRONT)
    if top is not None:
        coll = adsk.core.ObjectCollection.create()
        for edge in top.edges:
            coll.add(edge)
        fillet_edges(comp, coll, EDGE_R)

    sk = new_sketch(comp, "pocket", plane_at(comp, Z_BACK_IN))
    rect(sk, POCKET_W, POCKET_Y1 - POCKET_Y0, (POCKET_Y0 + POCKET_Y1) / 2)
    sk.isComputeDeferred = False
    extrude(comp, biggest_profile(sk), CUT,
            distance="%g mm" % (Z_INNER - Z_BACK_IN), participants=[body])
    fillet_edges(comp, vertical_edges_at(body, [
        (-POCKET_W / 2, POCKET_Y0), (POCKET_W / 2, POCKET_Y0),
        (-POCKET_W / 2, POCKET_Y1), (POCKET_W / 2, POCKET_Y1),
    ]), POCKET_R)

    # Bezel lip: a frame that stands down toward the glass border, stopping
    # LIP_GAP short of it.
    sk = new_sketch(comp, "bezel lip", plane_at(comp, Z_GLASS_FRONT + LIP_GAP))
    octagon(sk, APER_W + 2 * LIP_W, APER_L + 2 * LIP_W, WIN_CHAMFER + LIP_W, Y_APER_C)
    octagon(sk, APER_W, APER_L, WIN_CHAMFER, Y_APER_C)
    sk.isComputeDeferred = False
    extrude(comp, ring_profile(sk), JOIN,
            distance="%g mm" % (Z_INNER - Z_GLASS_FRONT - LIP_GAP),
            participants=[body])

    sk = new_sketch(comp, "window", plane_at(comp, Z_INNER))
    octagon(sk, APER_W, APER_L, WIN_CHAMFER, Y_APER_C)
    sk.isComputeDeferred = False
    extrude(comp, biggest_profile(sk), CUT,
            distance="%g mm" % (Z_FRONT - Z_INNER + 1.0), participants=[body])

    # Nut traps: a shoulder the board seats against, with a hex pocket
    # opening downward out of it, and a relief above for the bolt tip.
    sk = new_sketch(comp, "boss shoulders", plane_at(comp, Z_PCB_FRONT))
    for (x, y) in MHOLES:
        circle(sk, x, y, BOSS_D / 2)
    sk.isComputeDeferred = False
    extrude(comp, all_profiles(sk), JOIN,
            distance="%g mm" % (Z_INNER - Z_PCB_FRONT), participants=[body])

    sk = new_sketch(comp, "nut traps", plane_at(comp, Z_PCB_FRONT))
    for (x, y) in MHOLES:
        polygon(sk, [(x + NUT_CIRCUM_R * math.cos(math.radians(a)),
                      y + NUT_CIRCUM_R * math.sin(math.radians(a)))
                     for a in range(0, 360, 60)])
    sk.isComputeDeferred = False
    extrude(comp, all_profiles(sk), CUT, distance="%g mm" % NUT_POCKET_T,
            participants=[body])

    sk = new_sketch(comp, "bolt tip relief", plane_at(comp, NUT_CEIL))
    for (x, y) in MHOLES:
        circle(sk, x, y, BOLT_CLEAR_D / 2)
    sk.isComputeDeferred = False
    extrude(comp, all_profiles(sk), CUT, distance="%g mm" % BOLT_RELIEF,
            participants=[body])

    # Cord exits. The header is bent over, so the wires leave in the board's
    # own plane and the hole sits just under the ceiling, in line with them.
    walls = [CASE_L] + ([0.0] if BOTTOM_EXIT else [])
    for wall_y in walls:
        inward = -1.0 if wall_y else 1.0
        cut_both_ways(comp, body, "cord exit %g" % wall_y,
                      wall_y + inward * WALL / 2, CORD_Z, CORD_D / 2, 2 * WALL)
        cut_both_ways(comp, body, "cord funnel %g" % wall_y,
                      wall_y + inward * CORD_FLARE / 2, CORD_Z,
                      CORD_D / 2 + CORD_FLARE, CORD_FLARE / 2 + 0.2)

    # Two inset panels, above and below the window, each with a border all
    # round. Bare pockets - they are there to take paint or an inlay later.
    for tag, (y0, y1) in (("top", INLAY_TOP), ("bottom", INLAY_BOT)):
        sk = new_sketch(comp, "inset panel %s" % tag, plane_at(comp, Z_FRONT))
        _stadium(sk, 2 * INLAY_X, y1 - y0, INLAY_R, (y0 + y1) / 2)
        sk.isComputeDeferred = False
        extrude(comp, biggest_profile(sk), CUT, distance="%g mm" % -INLAY_D,
                participants=[body])

    return body


def _stadium(sk, w, h, r, yc):
    """Rounded rectangle, drawn as four lines and four arcs."""
    hw, hh = w / 2.0 - r, h / 2.0 - r
    lines = sk.sketchCurves.sketchLines
    arcs = sk.sketchCurves.sketchArcs
    corners = [(hw, hh), (-hw, hh), (-hw, -hh), (hw, -hh)]
    tangents = [
        ((hw + r, hh), (hw, hh + r)),
        ((-hw, hh + r), (-hw - r, hh)),
        ((-hw - r, -hh), (-hw, -hh - r)),
        ((hw, -hh - r), (hw + r, -hh)),
    ]
    for i in range(4):
        (sx, sy), (ex, ey) = tangents[i]
        cx, cy = corners[i]
        arcs.addByCenterStartSweep(
            p3(cx, cy + yc), p3(sx, sy + yc), 1.5707963267948966)
        nxt = tangents[(i + 1) % 4][0]
        lines.addByTwoPoints(p3(ex, ey + yc), p3(nxt[0], nxt[1] + yc))


def build_back(comp):
    """Plain plate, four countersunk screws, standoffs that clamp the PCB."""
    yc = CASE_L / 2.0

    sk = new_sketch(comp, "outline")
    rect(sk, CASE_W, CASE_L, yc)
    sk.isComputeDeferred = False
    body = extrude(comp, biggest_profile(sk), NEWBODY,
                   distance="%g mm" % BACK_T).bodies.item(0)
    body.name = "pendant_back"

    fillet_edges(comp, vertical_edges_at(body, [
        (-CASE_W / 2, 0), (CASE_W / 2, 0),
        (-CASE_W / 2, CASE_L), (CASE_W / 2, CASE_L),
    ]), CORNER_R)

    # Locating rib: drops into the shell so the plate cannot slide before the
    # screws are in.
    sk = new_sketch(comp, "locating rib", plane_at(comp, Z_BACK_IN))
    rect(sk, POCKET_W - 0.3, POCKET_Y1 - POCKET_Y0 - 0.3, yc)
    rect(sk, POCKET_W - 1.9, POCKET_Y1 - POCKET_Y0 - 1.9, yc)
    sk.isComputeDeferred = False
    extrude(comp, ring_profile(sk), JOIN, distance="0.6 mm", participants=[body])

    sk = new_sketch(comp, "standoffs", plane_at(comp, Z_BACK_IN))
    for (x, y) in MHOLES:
        circle(sk, x, y, BOSS_D / 2)
    sk.isComputeDeferred = False
    extrude(comp, all_profiles(sk), JOIN, distance="%g mm" % BACK_RELIEF,
            participants=[body])

    sk = new_sketch(comp, "bolt clearance")
    for (x, y) in MHOLES:
        circle(sk, x, y, BOLT_CLEAR_D / 2)
    sk.isComputeDeferred = False
    extrude(comp, all_profiles(sk), CUT, through=POS_ALL, participants=[body])

    # Deeper than the plate on purpose - it runs on into the standoff, which
    # is the only place with enough material to swallow a cap head.
    sk = new_sketch(comp, "bolt head counterbores")
    for (x, y) in MHOLES:
        circle(sk, x, y, BOLT_HEAD_D / 2)
    sk.isComputeDeferred = False
    extrude(comp, all_profiles(sk), CUT, distance="%g mm" % BOLT_HEAD_H,
            participants=[body])

    return body


def build_bead(comp):
    """Cord bead. The bore takes one wire bundle; print two."""
    sk = new_sketch(comp, "bead")
    circle(sk, 0, 0, BEAD_D / 2)
    sk.isComputeDeferred = False
    body = extrude(comp, biggest_profile(sk), NEWBODY,
                   distance="%g mm" % BEAD_L).bodies.item(0)
    body.name = "pendant_bead"

    coll = adsk.core.ObjectCollection.create()
    for edge in body.edges:
        coll.add(edge)
    fillet_edges(comp, coll, 1.4)

    sk = new_sketch(comp, "bore")
    circle(sk, 0, 0, BEAD_BORE / 2)
    sk.isComputeDeferred = False
    extrude(comp, biggest_profile(sk), CUT, through=POS_ALL, participants=[body])
    return body


# ===========================================================================
# STAGES
# ===========================================================================


def require_design(app):
    for i in range(app.documents.count):
        doc = app.documents.item(i)
        try:
            design = doc.design
        except Exception:
            continue
        if design.attributes.itemByName(MARKER_GROUP, MARKER_NAME):
            return doc, design
    raise RuntimeError("no marked pendant design - run stage('new') first")


def existing(design, name):
    for i in range(design.rootComponent.occurrences.count):
        if design.rootComponent.occurrences.item(i).component.name == name:
            return True
    return False


def component(design, name):
    occ = design.rootComponent.occurrences.addNewComponent(
        adsk.core.Matrix3D.create())
    occ.component.name = name
    return occ


def stage_new(app):
    try:
        with open(LOG_PATH, "w") as fh:
            fh.write("")
    except Exception:
        pass
    doc = app.documents.add(
        adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = doc.design
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    design.attributes.add(MARKER_GROUP, MARKER_NAME, "1")
    # The root component is NOT renamed here, and cannot be: Fusion refuses
    # "root component name cannot be changed" whether the document is saved or
    # not - the root takes the document's name, and that is set by saveAs.
    # Hence the marker attribute above: it is the only handle a later stage has
    # on a design that has never been saved. DOC_ROOT_NAME is what to call it
    # at save time.
    log("stage new: fresh design, marked %s/%s" % (MARKER_GROUP, MARKER_NAME))
    return "new design"


def stage_part(app, name, fn):
    _doc, design = require_design(app)
    if existing(design, name):
        log("stage %s: already built, skipped" % name)
        return "%s already present" % name
    occ = component(design, name)
    body = fn(occ.component)
    log("stage %s: %s, volume %.2f cm3" % (name, body.name, body.volume))
    return name


def report(app):
    _doc, design = require_design(app)
    root = design.rootComponent
    lines = ["pendant: %d components, %d timeline features"
             % (root.occurrences.count, design.timeline.count)]
    for i in range(root.occurrences.count):
        comp = root.occurrences.item(i).component
        for j in range(comp.bRepBodies.count):
            b = comp.bRepBodies.item(j)
            bb = b.boundingBox
            lines.append(
                "  %-16s %6.2f x %6.2f x %6.2f mm   %6.2f cm3"
                % (b.name,
                   (bb.maxPoint.x - bb.minPoint.x) / MM,
                   (bb.maxPoint.y - bb.minPoint.y) / MM,
                   (bb.maxPoint.z - bb.minPoint.z) / MM,
                   b.volume))
    unhealthy = 0
    for i in range(design.timeline.count):
        if design.timeline.item(i).healthState != \
                adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
            unhealthy += 1
    lines.append("  unhealthy features: %d" % unhealthy)
    for w in WARNINGS:
        lines.append("  WARN %s" % w)
    text = "\n".join(lines)
    log(text)
    return text


def stage(which):
    app = adsk.core.Application.get()
    if which == "new":
        return stage_new(app)
    if which == "front":
        return stage_part(app, "pendant_front", build_front)
    if which == "back":
        return stage_part(app, "pendant_back", build_back)
    if which == "bead":
        return stage_part(app, "pendant_bead", build_bead)
    if which == "report":
        return report(app)
    raise ValueError("unknown stage %r, expected one of %s" % (which, STAGES))


def build():
    """Everything in one go. Fine from Fusion's Scripts dialog; too slow for
    the MCP bridge, which should call stage() one step at a time."""
    for which in STAGES:
        stage(which)


def run(_context):
    build()
