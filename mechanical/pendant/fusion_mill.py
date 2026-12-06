"""
Fusion 360 toolpaths for the milled pendant shell: Makera Z1, hardwood, out
of one square offcut, cut from both sides.

It imports step/pendant_front_machinable.step into a NEW document, reads the
shell's levels from the .json beside it, and builds two setups on the same
block with the tools and hardwood presets of the "Carvera Z1" library:

    1 Front   front up, on tape: face the whole top, the two inset panels,
              the edge chamfer
    2 Back    turned over left to right, front down on the tape, clamped:
              thin it, rough the inside, cord exits, the window's edge, the
              outline with no tabs, pilot holes

The shell can lie at any angle in the block (BLOCK_ANGLE); in the oak it is
upright. README.md, "Machining the front shell", says how to run the two
programs at the machine.

Run through the Fusion MCP, one stage per call (a raise rolls a call back):

    g = {}
    exec(open('<this file>').read(), g)
    g['stage']('new')

Stages, in order: new, clear, sketches, front_setup, front, back_setup, back,
generate(setup name) for each, report, then post(setup name, folder) for each.
Every stage appends to LOG_PATH. Nothing is saved unless stage('save') is
run, and that is for when Kai has asked: the document is "BC-EYE Pendant
Milled" in Imperial / Gizmo.

After posting, run nc_check.py --expect on each file. The API does not check
which side of a line a cut lands on, nor that the two sides meet; that script
does.
"""

import json
import math
import os

import adsk.cam
import adsk.core
import adsk.fusion

HERE = "/Users/kai/Documents/SideProjects/Gizmo/mechanical/pendant"
STEP = os.path.join(HERE, "step", "pendant_front_machinable.step")
NUMBERS = os.path.join(HERE, "step", "pendant_front_machinable.json")
LOG_PATH = "/tmp/crown_pendant_mill.log"
MARK = ("TarotCrown", "pendant_mill")
MM = 0.1                      # Fusion's internal unit is cm

# --- the block and the plan ------------------------------------------------
BLOCK_X, BLOCK_Y = 89.9, 142.0    # oak. X is measured and is the direction it is
                                  # turned over in, so it must be right. Y is the
                                  # longest the block may be: it is sawn to 135-142,
                                  # since the Z1 moves only 200 in Y and the facing
                                  # must reach the whole top. Y does not affect how
                                  # the two sides meet
BLOCK_T = 20.2                # measured, the average
BLOCK_ANGLE = 0.0             # the block's X edge, in degrees from the shell's x:
                              # 0 is upright, the shell along the block
SKIM = 3.1                    # faced off the whole front first. This much, not a
                              # skim, so the back is left 6.3 over the shell, the
                              # deepest cut there is 17.4 and the 20 mm the bits
                              # stick out clears the block by 2.6
WELL = 5.0                    # how far round the shell the back is thinned
THROUGH = 0.3                 # how far a through cut goes past the front, into the tape
FINISH_STEPS, FINISH_DOWN = 3, 0.35   # the outline's last step-downs
CHAMFER_TIP = 0.3             # the chamfer bit's point runs this far past the edge,
                              # so a flip this far out leaves no ridge

LIBRARY = "Carvera Z1"
MACHINE = "Carvera Z1"
T_MAIN, T_CHAMFER, T_PILOT = 1, 3, 7
P_ADAPTIVE = "Hardwood - adaptive"
P_PROFILE = "Hardwood - slot & profile"
P_CHAMFER = "Hardwood - chamfer"


def log(msg):
    print(msg)
    try:
        with open(LOG_PATH, "a") as fh:
            fh.write("%s\n" % msg)
    except Exception:
        pass


def numbers():
    return json.load(open(NUMBERS))


# ===========================================================================
# FINDING THINGS
# ===========================================================================


def app():
    return adsk.core.Application.get()


def design():
    """The milling document's design, brought to the front if it is not there.
    It is found by its mark, so no other document is ever touched."""
    a = app()
    docs = [a.activeDocument] + [a.documents.item(i) for i in range(a.documents.count)]
    for doc in docs:
        try:
            des = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
        except RuntimeError:
            continue
        if des is not None and des.attributes.itemByName(*MARK) is not None:
            if a.activeDocument != doc:
                doc.activate()
                log("brought '%s' to the front" % doc.name)
            return des
    raise RuntimeError("the pendant milling document is not open - run stage('new')")


def cam():
    doc = app().activeDocument

    def get():
        # A document that has never been in Manufacture has no CAM product,
        # and asking for it raises instead of returning nothing.
        try:
            return adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
        except RuntimeError:
            return None

    design()
    c = get()
    if c is None:
        app().userInterface.workspaces.itemById("CAMEnvironment").activate()
        c = get()
    if c is None:
        raise RuntimeError("no Manufacture workspace in this document")
    return c


def shell():
    des = design()
    for comp in des.allComponents:
        for body in comp.bRepBodies:
            if body.isSolid:
                return body
    raise RuntimeError("no solid in the document")


def flat_faces(z, up=None, tol=0.01):
    """Planar faces lying at height z (mm). up=True keeps those facing +z."""
    out = []
    for face in shell().faces:
        geom = face.geometry
        if geom.objectType != adsk.core.Plane.classType():
            continue
        if abs(abs(geom.normal.z) - 1.0) > 1e-6 or abs(geom.origin.z / MM - z) > tol:
            continue
        if up is not None:
            ok, normal = face.evaluator.getNormalAtPoint(face.pointOnFace)
            if (normal.z > 0) != up:
                continue
        out.append(face)
    return sorted(out, key=lambda f: -f.area)


def loop_edges(face, about, tol=0.3):
    """The edges of the loop of `face` whose box is (x0, y0, x1, y1) mm."""
    for loop in face.loops:
        bb = loop.boundingBox
        box = (bb.minPoint.x / MM, bb.minPoint.y / MM, bb.maxPoint.x / MM, bb.maxPoint.y / MM)
        if all(abs(a - b) < tol for a, b in zip(box, about)):
            return [e for e in loop.edges]
    raise RuntimeError("no loop about %s on that face" % (about,))


def edges_at(z, tol=0.01):
    """Edges lying wholly in the plane z (mm)."""
    out = []
    for edge in shell().edges:
        bb = edge.boundingBox
        if abs(bb.minPoint.z / MM - z) < tol and abs(bb.maxPoint.z / MM - z) < tol:
            out.append(edge)
    return out


def hole_faces(radius, tol=0.02):
    out = []
    for face in shell().faces:
        geom = face.geometry
        if geom.objectType == adsk.core.Cylinder.classType() and abs(geom.radius / MM - radius) < tol:
            out.append(face)
    return out


# ===========================================================================
# STAGES
# ===========================================================================


def solids(des):
    return [b for c in des.allComponents for b in c.bRepBodies if b.isSolid]


def stage_new():
    """Get the current STEP into the milling document: a new document the
    first time, the same one again after the shell has changed."""
    if not os.path.exists(STEP):
        raise RuntimeError("run pendant.py --machinable first: %s is missing" % STEP)
    n = numbers()
    im = app().importManager

    def current(des):
        found = solids(des)
        return len(found) == 1 and abs(found[0].volume - n["volume_cm3"]) < 0.005

    def imported(call):
        # Both imports can raise "failed to find product" and import all the
        # same, so the test is what is in the document afterwards.
        try:
            call()
        except RuntimeError as err:
            if "failed to find product" not in str(err):
                raise
            log("new: the import raised '%s' - checking what it left" % err)

    try:
        des = design()
    except RuntimeError:
        des = None
    if des is None:
        # An import that raised leaves its document unmarked: adopt it.
        doc = app().activeDocument
        cand = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
        if cand is not None and not doc.isSaved and current(cand):
            des = cand
        else:
            imported(lambda: im.importToNewDocument(im.createSTEPImportOptions(STEP)))
            des = adsk.fusion.Design.cast(
                app().activeDocument.products.itemByProductType("DesignProductType"))
        des.attributes.add(MARK[0], MARK[1], "1")
    elif not current(des):
        # The shell has changed. Setups point at the old body, so they go too.
        c = cam()
        for setup in [s for s in c.setups]:
            setup.deleteMe()
        for body in solids(des):
            body.deleteMe()
        imported(lambda: im.importToTarget(im.createSTEPImportOptions(STEP), des.rootComponent))
        log("new: replaced the shell; setups removed, run the stages again")
    if not current(des):
        raise RuntimeError("the document does not hold the shell in %s" % STEP)
    body = shell()
    bb = body.boundingBox
    size = [(bb.maxPoint.x - bb.minPoint.x) / MM, (bb.maxPoint.y - bb.minPoint.y) / MM,
            (bb.maxPoint.z - bb.minPoint.z) / MM]
    log("new: %s, body %s %.2f x %.2f x %.2f mm, z %.2f..%.2f, %.3f cm3, %d faces" % (
        app().activeDocument.name, body.name, size[0], size[1], size[2],
        bb.minPoint.z / MM, bb.maxPoint.z / MM, body.volume, body.faces.count))
    want = (n["case_w"], n["case_l"], n["z_front"] - n["z_part"])
    if any(abs(a - b) > 0.01 for a, b in zip(size, want)):
        raise RuntimeError("the STEP and the numbers beside it disagree: %s against %s" % (size, want))


SK_WELL, SK_SLOTS, SK_SCALLOPS = "mill - well", "mill - cord slots", "mill - cord scallops"
SK_AXIS = "mill - block X edge"


def sketch_named(name):
    for sk in design().rootComponent.sketches:
        if sk.name == name:
            return sk
    return None


def stage_sketches():
    """The three outlines the model has no clean edge for: the well the block
    is thinned over, and the cord slots and scallops, which run out past the
    shell's edge into the waste."""
    n = numbers()
    root = design().rootComponent
    p3 = lambda x, y: adsk.core.Point3D.create(x * MM, y * MM, 0)

    def fresh(name):
        old = sketch_named(name)
        if old:
            old.deleteMe()
        sk = root.sketches.add(root.xYConstructionPlane)
        sk.name = name
        return sk

    half = n["case_w"] / 2 + WELL
    sk = fresh(SK_WELL)
    lines = sk.sketchCurves.sketchLines.addTwoPointRectangle(p3(-half, -WELL), p3(half, n["case_l"] + WELL))
    r = (n["corner_r"] + WELL) * MM
    for i in range(4):
        a, b = lines.item(i), lines.item((i + 1) % 4)
        sk.sketchCurves.sketchArcs.addFillet(a, a.endSketchPoint.geometry, b, b.startSketchPoint.geometry, r)

    flare_r = n["cord_d"] / 2 + n["cord_flare"]
    y_out = n["case_l"] + flare_r - n["cord_flare"]          # the scallop's centre, outside the shell
    sk = fresh(SK_SLOTS)
    for sx in (-1, 1):
        x = sx * n["cord_x"]
        sk.sketchCurves.sketchLines.addTwoPointRectangle(
            p3(x - n["cord_d"] / 2, n["pocket_y1"] - 1.5), p3(x + n["cord_d"] / 2, y_out))
    sk = fresh(SK_SCALLOPS)
    for sx in (-1, 1):
        sk.sketchCurves.sketchCircles.addByCenterRadius(p3(sx * n["cord_x"], y_out), flare_r * MM)

    # The block's X edge as it lies under the shell: both setups take their X
    # axis from this line, so the shell sits corner to corner in the block.
    (ax, ay), _y = block_axes(False)
    cy = n["case_l"] / 2
    sk = fresh(SK_AXIS)
    sk.sketchCurves.sketchLines.addByTwoPoints(p3(0, cy), p3(30 * ax, cy + 30 * ay))
    for name in (SK_WELL, SK_SLOTS, SK_SCALLOPS, SK_AXIS):
        sk = sketch_named(name)
        log("sketches: %s, %d curves, %d profiles" % (name, sk.sketchCurves.count, sk.profiles.count))


# ===========================================================================
# CAM: TOOLS, PARAMETERS, SETUPS
# ===========================================================================


def library_tools():
    """{T number: tool} from the local Carvera Z1 library."""
    libs = adsk.cam.CAMManager.get().libraryManager.toolLibraries
    root = libs.urlByLocation(adsk.cam.LibraryLocations.LocalLibraryLocation)
    urls = [u for u in libs.childAssetURLs(root) if LIBRARY in u.toString()]
    if not urls:
        raise RuntimeError("no '%s' tool library in Fusion's Local folder - see ~/.claude/skills/opencamlib-cam/carvera-z1/docs/handoff.md" % LIBRARY)
    lib = libs.toolLibraryAtURL(urls[0])
    return {int(lib.item(i).parameters.itemByName("tool_number").value.value): lib.item(i)
            for i in range(lib.count)}


def preset(tool, name):
    found = tool.presets.itemsByName(name)
    if not found:
        raise RuntimeError("tool has no preset '%s'" % name)
    return found[0]


def preset_mm(tool, preset_name, param):
    return preset(tool, preset_name).parameters.itemByName(param).value.value / MM


def machine():
    lib = adsk.cam.CAMManager.get().libraryManager.machineLibrary
    for m in lib.childMachines(lib.urlByLocation(adsk.cam.LibraryLocations.LocalLibraryLocation)):
        if m.model == MACHINE:
            return m
    raise RuntimeError("no '%s' machine in Fusion's Local folder - see ~/.claude/skills/opencamlib-cam/carvera-z1/docs/machine-setup.md" % MACHINE)


def put(params, **values):
    """Set parameters by expression. A wrong name raises here, by name, rather
    than leaving a default in place that nobody notices."""
    for name, expr in values.items():
        p = params.itemByName(name)
        if p is None:
            raise RuntimeError("no parameter '%s'" % name)
        p.expression = expr if isinstance(expr, str) else ("true" if expr is True else "false" if expr is False else "%g mm" % expr)


def setup_named(name):
    for s in cam().setups:
        if s.name == name:
            return s
    return None


S_FRONT = "1 Front - block, front up"
S_BACK = "2 Back - turned over, front on the tape"
OLD_SETUPS = ("1 Inside - block, inside up", "2 Nest - scrap", "3 Face - in the nest")


def block_axes(turned):
    """The block's X and Y edges in the shell's own x, y. Turned over left to
    right, its X runs the other way and its Y stays: the front edge is the
    same edge both times."""
    a = math.radians(BLOCK_ANGLE)
    x = (math.cos(a), math.sin(a))
    y = (-x[1], x[0])
    if turned:
        x = (-x[0], -x[1])
    return x, y


def block_top(turned):
    """Height in the model of the top of the block in each setup."""
    n = numbers()
    return n["z_front"] - (BLOCK_T - SKIM) if turned else n["z_front"] + SKIM


def axis_line():
    sk = sketch_named(SK_AXIS)
    if sk is None:
        raise RuntimeError("no sketch '%s' - run stage('sketches')" % SK_AXIS)
    return sk.sketchCurves.sketchLines.item(0)


def describe(setup):
    # Unlike the rest of the API, this matrix is in millimetres.
    m = setup.workCoordinateSystem
    o, x, y, z = m.getAsCoordinateSystem()
    p = setup.parameters
    dims = [p.itemByName("job_stockInfoDimension" + a).value.value / MM for a in "XYZ"]
    v = lambda w: "(%.3f, %.3f, %.3f)" % (w.x, w.y, w.z)
    log("%s: origin (%.2f, %.2f, %.2f) mm in the model; X %s, Y %s, Z %s; stock %.2f x %.2f x %.2f; machine %s" % (
        setup.name, o.x, o.y, o.z, v(x), v(y), v(z), dims[0], dims[1], dims[2],
        setup.machine.model if setup.machine else None))
    return o, x, y, z


def block_setup(name, turned, comment):
    """A setup on the block, its X along the block's X edge and its zero on
    the front-left corner of the block's top. Front up, or turned over."""
    n = numbers()
    c = cam()
    old = setup_named(name)
    if old:
        old.deleteMe()
    inp = c.setups.createInput(adsk.cam.OperationTypes.MillingOperation)
    inp.models = [shell()]
    inp.name = name
    inp.stockMode = adsk.cam.SetupStockModes.RelativeBoxStock
    inp.machine = machine()
    setup = c.setups.add(inp)
    params = setup.parameters
    face = flat_faces(n["z_part"], up=False)[0] if turned else flat_faces(n["z_front"], up=True)[0]
    put(params, wcs_orientation_mode="'axesZX'")
    params.itemByName("wcs_orientation_axisZ").value.value = [face]
    params.itemByName("wcs_orientation_axisX").value.value = [axis_line()]
    put(params, wcs_orientation_flipZ=False, wcs_orientation_flipX=turned,
        job_programComment="'%s'" % comment)
    # Turned over, the block is the skimmed one and its bottom is the front.
    part_h = n["z_front"] - n["z_part"]
    thick = BLOCK_T - SKIM if turned else BLOCK_T
    below = 0.0 if turned else BLOCK_T - SKIM - part_h
    put(params, job_stockMode="'fixedbox'",
        job_stockFixedX=BLOCK_X, job_stockFixedXMode="'center'",
        job_stockFixedY=BLOCK_Y, job_stockFixedYMode="'center'",
        job_stockFixedZ=thick, job_stockFixedZMode="'bottom'", job_stockFixedZOffset=below,
        wcs_origin_mode="'stockPoint'")

    (ax, ay), (bx, by) = block_axes(turned)
    cy = n["case_l"] / 2
    want = (-BLOCK_X / 2 * ax - BLOCK_Y / 2 * bx, cy - BLOCK_X / 2 * ay - BLOCK_Y / 2 * by, block_top(turned))
    # The corner names are not documented, so try each and keep the one at
    # the front left of the top.
    ok, names, values = params.itemByName("wcs_origin_boxPoint").value.getChoices()
    log("%s: stock points %s" % (name, list(values)))
    found = None
    for value in values:
        put(params, wcs_origin_boxPoint=value)      # the choices come quoted already
        o = setup.workCoordinateSystem.getAsCoordinateSystem()[0]
        if all(abs(a - b) < 0.02 for a, b in zip((o.x, o.y, o.z), want)):
            found = value
            break
    o, x, y, z = describe(setup)
    if found is None:
        raise RuntimeError("no stock corner at (%.2f, %.2f, %.2f) among %s" % (want + (list(values),)))
    log("%s: zero is stock point '%s'" % (name, found))
    wx, wy = (ax, ay), (bx, by)
    if (abs(x.x - wx[0]) > 1e-3 or abs(x.y - wx[1]) > 1e-3 or abs(y.x - wy[0]) > 1e-3
            or abs(y.y - wy[1]) > 1e-3 or round(z.z) != (-1 if turned else 1)):
        raise RuntimeError("%s: axes are not the block's" % name)
    return setup


def stage_front_setup():
    block_setup(S_FRONT, False, "pendant shell front")


def stage_back_setup():
    block_setup(S_BACK, True, "pendant shell back")


def stage_clear():
    """Remove the three-setup plan: its setups and its NC programs."""
    c = cam()
    for setup in [s for s in c.setups if s.name not in (S_FRONT, S_BACK)]:
        log("clear: setup %s" % setup.name)
        setup.deleteMe()
    for prog in [c.ncPrograms.item(i) for i in range(c.ncPrograms.count)]:
        if prog.name not in NC_NAMES.values():
            log("clear: NC program %s" % prog.name)
            prog.deleteMe()


def add_op(setup, strategy, name, tool, preset_name, **params):
    inp = setup.operations.createInput(strategy)
    inp.tool = tool
    inp.toolPreset = preset(tool, preset_name)
    inp.displayName = name
    put(inp.parameters, **params)
    return setup.operations.add(inp)


def runs_anticlockwise(loop):
    """Whether a closed loop, followed in the direction of its first curve,
    goes anticlockwise as seen from +z of the model."""
    def points(entity, fractions):
        ev = entity.evaluator if hasattr(entity, "evaluator") else entity.worldGeometry.evaluator
        ok, t0, t1 = ev.getParameterExtents()
        out = []
        for f in fractions:
            ok, pt = ev.getPointAtParameter(t0 + (t1 - t0) * f)
            out.append(pt)
        return out

    mids = [points(e, (0.5,))[0] for e in loop]
    if len(loop) == 1:                       # a full circle: its middle is not its centre
        mids = points(loop[0], (0.0, 0.25, 0.5, 0.75))
    cx = sum(p.x for p in mids) / len(mids)
    cy = sum(p.y for p in mids) / len(mids)
    a, b = points(loop[0], (0.0, 0.2))
    return (a.x - cx) * (b.y - a.y) - (a.y - cy) * (b.x - a.x) > 0


def select(op, param, loops, inside, tool_up):
    """Give an operation its geometry: one closed chain per loop, each loop a
    list of edges or sketch curves, and say which side of it is cut.

    The API does not work the side out (the dialog does). It cuts to the left
    of the chain as the tool sees it, and the chain runs the way its first
    curve does. So the direction is measured here and the chain turned round
    when it would put the cut on the wrong side. inside=True is a pocket, or
    a contour followed from within; tool_up is whether the setup's Z is the
    model's +z. nc_check.py --expect is what proves it came out right.
    """
    value = op.parameters.itemByName(param).value
    sels = value.getCurveSelections()
    for loop in loops:
        chain = sels.createNewChainSelection()
        chain.inputGeometry = loop
        chain.isOpen = False
        anticlockwise_for_tool = runs_anticlockwise(loop) == tool_up
        chain.isReverted = anticlockwise_for_tool != inside
    value.applyCurveSelections(sels)


def sketch_loops(name):
    """Each closed outline in a sketch, as a list of its curves."""
    sk = sketch_named(name)
    if sk is None:
        raise RuntimeError("no sketch '%s' - run stage('sketches')" % name)
    return [[pc.sketchEntity for pc in prof.profileLoops.item(0).profileCurves] for prof in sk.profiles]


def outline_edges():
    """The shell's outline where it is a clean closed loop: the foot of the
    front chamfer. Higher up the cord exits cut into it."""
    n = numbers()
    edges = edges_at(n["z_front"] - n["edge"])
    half = n["case_w"] / 2
    keep = []
    for e in edges:
        bb = e.boundingBox
        on_rim = (abs(abs(bb.minPoint.x / MM) - half) < 0.01 or abs(abs(bb.maxPoint.x / MM) - half) < 0.01
                  or abs(bb.minPoint.y / MM) < 0.01 or abs(bb.maxPoint.y / MM - n["case_l"]) < 0.01)
        if on_rim:
            keep.append(e)
    if len(keep) != 8:
        raise RuntimeError("expected the outline as 8 edges, found %d" % len(keep))
    return keep


def window_edges():
    n = numbers()
    w, l, yc = n["aperture"]
    face = flat_faces(n["z_front"], up=True)[0]
    return loop_edges(face, (-w / 2, yc - l / 2, w / 2, yc + l / 2))


CLEAR = dict(retractHeight_mode="'from stock top'", retractHeight_offset=5.0,
             clearanceHeight_mode="'from retract height'", clearanceHeight_offset=15.0)


def stage_front():
    """Setup 1's operations: front up, the block held on tape. Nothing here
    may need a clamp on the top, since the skim runs over all of it."""
    n = numbers()
    setup = setup_named(S_FRONT)
    if setup is None:
        raise RuntimeError("run stage('front_setup') first")
    for op in [o for o in setup.allOperations]:
        op.deleteMe()
    tools = library_tools()
    t1, t3 = tools[T_MAIN], tools[T_CHAMFER]

    op = add_op(setup, "face", "1 Face the top", t1, P_PROFILE,
                stepover=0.75 * 3.175, doMultipleDepths=True,
                maximumStepdown=SKIM / math.ceil(SKIM / 1.1 - 1e-6) + 0.01, **CLEAR)

    floors = flat_faces(n["z_front"] - n["panel_d"], up=True)
    if len(floors) != 2:
        raise RuntimeError("expected two panel floors, found %d" % len(floors))
    op = add_op(setup, "pocket2d", "2 Inset panels", t1, P_PROFILE,
                doMultipleDepths=True, maximumStepdown=preset_mm(t1, P_PROFILE, "tool_stepdown"),
                useStockToLeave=False, topHeight_mode="'from surface top'", topHeight_offset=0.0,
                bottomHeight_mode="'from surface top'", bottomHeight_offset=-n["panel_d"], **CLEAR)
    select(op, "pockets", [[e for e in f.loops.item(0).edges] for f in floors], inside=True, tool_up=True)

    # The edge does not exist yet: this cuts a V along where it will be, and
    # the outline in setup 2 meets it from below.
    op = add_op(setup, "chamfer2d", "3 Edge chamfer", t3, P_CHAMFER,
                chamferWidth=0.0, chamferClearance=0.0, chamferTipOffset=CHAMFER_TIP, **CLEAR)
    select(op, "contours", [outline_edges()], inside=False, tool_up=True)
    for op in setup.allOperations:
        log("front: %s [%s] T%s" % (op.name, op.strategy, op.tool.parameters.itemByName("tool_number").value.value))


def stage_back():
    """Setup 2's operations: turned over, the front on the tape. Heights are
    given from the top of the shell as it lies here, which is its rim."""
    n = numbers()
    setup = setup_named(S_BACK)
    if setup is None:
        raise RuntimeError("run stage('back_setup') first")
    for op in [o for o in setup.allOperations]:
        op.deleteMe()
    tools = library_tools()
    t1, t7 = tools[T_MAIN], tools[T_PILOT]
    rough_down = preset_mm(t1, P_ADAPTIVE, "tool_stepdown")
    rough_load = preset_mm(t1, P_ADAPTIVE, "tool_stepover")
    slot_down = preset_mm(t1, P_PROFILE, "tool_stepdown")
    top = dict(topHeight_mode="'from surface top'", topHeight_offset=0.0)
    through = dict(bottomHeight_mode="'from surface bottom'", bottomHeight_offset=-THROUGH)

    def down(depth):
        return dict(bottomHeight_mode="'from surface top'", bottomHeight_offset=-depth)

    op = add_op(setup, "adaptive2d", "1 Thin the block", t1, P_ADAPTIVE,
                topHeight_mode="'from stock top'", topHeight_offset=0.0,
                doMultipleDepths=True, maximumStepdown=rough_down, optimalLoad=rough_load,
                useStockToLeave=False, **down(0.0), **CLEAR)
    select(op, "pockets", sketch_loops(SK_WELL), inside=True, tool_up=False)

    op = add_op(setup, "adaptive", "2 Rough the inside and the window", t1, P_ADAPTIVE,
                boundaryMode="'selection'", boundaryContainment="'inside'",
                maximumStepdown=rough_down, fineStepdown=0.5, flatAreaMachining=True,
                optimalLoad=rough_load, useStockToLeave=False, **top, **through, **CLEAR)
    select(op, "machiningBoundarySel", [outline_edges()], inside=True, tool_up=False)

    op = add_op(setup, "pocket2d", "3 Cord scallops", t1, P_PROFILE,
                doMultipleDepths=True, maximumStepdown=slot_down, useStockToLeave=False,
                **top, **down(n["z_scallop"] - n["z_part"]), **CLEAR)
    select(op, "pockets", sketch_loops(SK_SCALLOPS), inside=True, tool_up=False)

    op = add_op(setup, "pocket2d", "4 Cord slots", t1, P_PROFILE,
                doMultipleDepths=True, maximumStepdown=slot_down, useStockToLeave=False,
                rampType="'plunge'", **top, **down(n["z_slot"] - n["z_part"]), **CLEAR)
    select(op, "pockets", sketch_loops(SK_SLOTS), inside=True, tool_up=False)

    # The window is cut to size by operation 2; this is one full-height pass
    # that takes a whisker more, so the edge people look at has no step lines.
    op = add_op(setup, "contour2d", "5 Window edge", t1, P_PROFILE,
                useStockToLeave=True, stockToLeave=-0.05, verticalStockToLeave=0.0,
                topHeight_mode="'from surface top'", topHeight_offset=-(n["z_lip"] - n["z_part"]),
                **through, **CLEAR)
    select(op, "contours", [window_edges()], inside=True, tool_up=False)

    # No tabs: the tape holds it. The last few step-downs are small so the
    # final skin does not tear out.
    op = add_op(setup, "contour2d", "6 Outline, no tabs", t1, P_PROFILE,
                doMultipleDepths=True, maximumStepdown=slot_down,
                numberOfFinishingStepdowns="%d" % FINISH_STEPS, finishingStepdown=FINISH_DOWN,
                **top, **through, **CLEAR)
    select(op, "contours", [outline_edges()], inside=False, tool_up=False)

    # Last, so that the bit is changed once and not twice. The shell is held
    # by the tape under its whole front, plenty for four 1.6 mm plunges.
    holes = hole_faces(n["pilot_d"] / 2)
    if len(holes) != 4:
        raise RuntimeError("expected 4 pilot holes, found %d" % len(holes))
    op = add_op(setup, "drill", "7 Pilot holes", t7, P_PROFILE,
                holeMode="'selection-faces'", cycleType="'chip-breaking'",
                topHeight_mode="'from hole top'", topHeight_offset=0.0,
                bottomHeight_mode="'from hole bottom'", bottomHeight_offset=0.0, **CLEAR)
    op.parameters.itemByName("holeFaces").value.value = holes

    for op in setup.allOperations:
        log("back: %s [%s] T%s" % (op.name, op.strategy, op.tool.parameters.itemByName("tool_number").value.value))
    log("back: rough %.2f down x %.2f across; profile %.2f down, last %d at %.2f" % (
        rough_down, rough_load, slot_down, FINISH_STEPS, FINISH_DOWN))


def stage_generate(which=None, wait=75.0):
    """Start toolpath generation for one setup (or all) and wait a while. If it
    is not done in time, run stage('report') later: generation carries on."""
    import time
    c = cam()
    target = setup_named(which) if which else None
    future = c.generateToolpath(target) if target else c.generateAllToolpaths(True)
    t0 = time.time()
    while not future.isGenerationCompleted and time.time() - t0 < wait:
        adsk.doEvents()
        time.sleep(0.2)
    log("generate: %d of %d done after %.0f s" % (
        future.numberOfCompleted, future.numberOfOperations, time.time() - t0))
    return stage_report(which)


RAPID = 1200.0 / 600.0        # the Z1's 1200 mm/min, in the cm per second the API wants
TOOL_CHANGE = 45.0            # seconds, as in ~/.claude/skills/opencamlib-cam/carvera-z1/docs/machine-setup.md


def stage_report(which=None):
    """Every operation: has it a toolpath, any warning, how long it runs."""
    c = cam()
    bad = 0
    for setup in c.setups:
        if which and setup.name != which:
            continue
        total = c.getMachiningTime(setup, 100, RAPID, TOOL_CHANGE)
        log("%s: %.1f min in all, %d tool changes" % (
            setup.name, total.machiningTime / 60, total.toolChangeCount))
        for op in setup.allOperations:
            state = "generating" if op.isGenerating else ("ok" if op.hasToolpath and op.isToolpathValid else "NO TOOLPATH")
            if state == "ok":
                t = c.getMachiningTime(op, 100, RAPID, TOOL_CHANGE)
                state += ", %.1f min" % (t.machiningTime / 60)
            else:
                bad += 1
            notes = ""
            if op.hasError:
                notes += "  ERROR: " + op.error.strip().replace("\n", " | ")[:300]
                bad += 1
            if op.hasWarning:
                notes += "  warning: " + op.warning.strip().replace("\n", " | ")[:300]
            log("   %-34s %s%s" % (op.name, state, notes))
    return bad


NC_NAMES = {S_FRONT: "pendant_1_front", S_BACK: "pendant_2_back"}


def stage_post(which, folder):
    """Post one setup with the Z1's own post into `folder`. Used to check the
    toolpaths against the model, and to write the files that go to the machine."""
    c = cam()
    setup = setup_named(which)
    name = NC_NAMES[which]
    # The post quietly leaves out any operation without a finished toolpath,
    # which would write a program with a step missing.
    import time

    def pending():
        return [op.name for op in setup.allOperations
                if op.isGenerating or not (op.hasToolpath and op.isToolpathValid)]

    t0 = time.time()
    while pending() and time.time() - t0 < 45:      # the flags trail the work by a few seconds
        adsk.doEvents()
        time.sleep(0.2)
    unfinished = pending()
    if unfinished:
        raise RuntimeError("not posting '%s': no finished toolpath yet for %s" % (which, ", ".join(unfinished)))
    for i in range(c.ncPrograms.count):          # itemByName raises when there is none
        if c.ncPrograms.item(i).name == name:
            c.ncPrograms.item(i).deleteMe()
            break
    inp = c.ncPrograms.createInput()
    inp.displayName = name
    params = inp.parameters
    params.itemByName("nc_program_filename").value.value = name
    params.itemByName("nc_program_output_folder").value.value = folder
    params.itemByName("nc_program_openInEditor").value.value = False
    inp.operations = [setup]
    prog = c.ncPrograms.add(inp)
    m = machine()
    prog.machine = m
    posts = adsk.cam.CAMManager.get().libraryManager.postLibrary
    prog.postConfiguration = posts.postConfigurationAtURL(m.postURL)
    ok = prog.postProcess(adsk.cam.NCProgramPostProcessOptions.create())
    log("post: %s -> %s, %s" % (which, folder, "written" if ok else "FAILED"))
    return ok


DOC_NAME = "BC-EYE Pendant Milled"


def stage_save():
    """Save the milling document beside the other crown documents. Only when
    Kai has asked for it: the first time as DOC_NAME, after that as a new
    version."""
    design()                                     # brings it to the front: saving needs that
    doc = app().activeDocument
    if doc.isSaved:
        doc.save("rebuilt by fusion_mill.py")
        log("save: %s saved again, version %s" % (doc.name, doc.dataFile.versionNumber))
        return
    folder = None
    for i in range(app().documents.count):
        other = app().documents.item(i)
        if other.isSaved and other.dataFile and other.dataFile.parentFolder.name == "Gizmo":
            folder = other.dataFile.parentFolder
            break
    if folder is None:
        raise RuntimeError("open any saved document from the Gizmo folder first, so the folder can be found")
    for i in range(folder.dataFiles.count):
        if folder.dataFiles.item(i).name == DOC_NAME:
            raise RuntimeError("'%s' already exists in %s - not overwriting it" % (DOC_NAME, folder.name))
    try:
        doc.saveAs(DOC_NAME, folder, "Milled pendant front shell: toolpaths for the Makera Z1, hardwood", "")
    except RuntimeError as err:
        # saveAs is another call that raises "failed to find product" and works
        if "failed to find product" not in str(err):
            raise
        log("save: saveAs raised '%s' - checking" % err)
    log("save: %s, saved %s, in %s" % (app().activeDocument.name, app().activeDocument.isSaved, folder.name))
    if not app().activeDocument.isSaved:
        raise RuntimeError("the document did not save")


STAGES = {"save": stage_save,
          "new": stage_new, "clear": stage_clear, "sketches": stage_sketches,
          "front_setup": stage_front_setup, "front": stage_front,
          "back_setup": stage_back_setup, "back": stage_back,
          "generate": stage_generate, "report": stage_report, "post": stage_post}


def stage(name, *args):
    log("--- %s" % name)
    return STAGES[name](*args)
