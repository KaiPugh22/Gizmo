"""
Fusion toolpaths for block 1: the eye's front, four band covers, two hub covers
and four LED covers, from one oak block 152.5 x 180 x 21.5 on the Makera Z1,
cut from both sides. README.md beside this file is the plan and the reasons;
block1_parts.py writes the STEP this imports.

Run through the Fusion MCP, one stage per call (a raise rolls a call back):

    g = {}
    exec(open('<this file>').read(), g)
    g['stage']('new')

Stages: new, probe, setups, ops('1') / ops('2'), generate(setup), report,
post(setup, folder). Nothing is saved; the document is new and unsaved.
"""

import json
import os
import time

import adsk.cam
import adsk.core
import adsk.fusion

HERE = "/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/mill_block1"
STEP = os.path.join(HERE, "block1_parts.step")
LAYOUT = os.path.join(HERE, "block1_layout.json")
LOG_PATH = "/tmp/crown_block1_mill.log"
MARK = ("TarotCrown", "block1_mill")
MM = 0.1

W, L, T = 152.5, 180.0, 21.5
WALL_DOWN = 5.0      # wall finishing step-down: the compression bit wants 5 mm or more
FACE_PAST = 2.5      # the facing covers this much past every edge of the block
FACE_RUN = 0.5       # and its passes, which run along Y, go this far past the front and back edges (Kai, 2026-12-02: "especially in the y direction")
RING = 4.0           # the ring cut round each part reaches this far past its outline, plus the bit's radius
MEET = 12.0          # setup 1 cuts this deep round the parts; setup 2 meets it from below
SKIN = 0.5           # setup 2 stops this short of the meet, then a last contour breaks through
THROUGH = 0.3        # how far the break-through goes past the meet
INSIDE_MAX = 17.0    # deepest cut inside a part's outline from either side: the bit sticks out 20,
                     # 2 must stay clear under the collet; through holes meet from both sides
LIBRARY, MACHINE = "Carvera Z1", "Carvera Z1"
T_MAIN = 20          # the compression bit (Kai, 2026-12-02): no pass shallower than 5 mm on walls
P_ADAPTIVE, P_PROFILE = "Hardwood - adaptive, deep", "Hardwood - slot & profile"
S1 = "1 Top - inside and backs up"
S2 = "2 Turned over like a page - faces up"
NC_NAMES = {S1: "block1_1_top", S2: "block1_2_turned"}


def log(msg):
    print(msg)
    try:
        with open(LOG_PATH, "a") as fh:
            fh.write("%s\n" % msg)
    except Exception:
        pass


def app():
    return adsk.core.Application.get()


def design():
    a = app()
    for doc in [a.activeDocument] + [a.documents.item(i) for i in range(a.documents.count)]:
        try:
            des = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
        except RuntimeError:
            continue
        if des is not None and des.attributes.itemByName(*MARK) is not None:
            if a.activeDocument != doc:
                doc.activate()
            return des
    raise RuntimeError("the block 1 milling document is not open - run stage('new')")


def cam():
    design()
    doc = app().activeDocument

    def get():
        try:
            return adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
        except RuntimeError:
            return None
    c = get()
    if c is None:
        app().userInterface.workspaces.itemById("CAMEnvironment").activate()
        c = get()
    if c is None:
        raise RuntimeError("no Manufacture workspace")
    return c


def bodies():
    des = design()
    out = [b for comp in des.allComponents for b in comp.bRepBodies if b.isSolid]
    return out


def stock_body():
    for b in bodies():
        bb = b.boundingBox
        if abs((bb.maxPoint.x - bb.minPoint.x) / MM - W) < 0.01 and abs((bb.maxPoint.z - bb.minPoint.z) / MM - T) < 0.01:
            return b
    raise RuntimeError("no stock block body")


def parts():
    s = stock_body()
    return [b for b in bodies() if b != s]


def stage_new():
    try:
        design()
        log("new: the document is already open")
        return
    except RuntimeError:
        pass
    im = app().importManager
    try:
        im.importToNewDocument(im.createSTEPImportOptions(STEP))
    except RuntimeError as err:
        if "failed to find product" not in str(err):
            raise
        log("new: import raised '%s' - checking" % err)
    des = adsk.fusion.Design.cast(app().activeDocument.products.itemByProductType("DesignProductType"))
    des.attributes.add(MARK[0], MARK[1], "1")
    sb = stock_body()
    sb.isVisible = False
    lay = json.load(open(LAYOUT))["parts"]
    ps = parts()
    log("new: %s, %d part bodies (layout has %d), stock hidden" % (app().activeDocument.name, len(ps), len(lay)))
    if len(ps) != len(lay):
        raise RuntimeError("expected %d parts" % len(lay))
    for b in ps:
        bb = b.boundingBox
        log("   %-28s x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (b.name, bb.minPoint.x / MM, bb.maxPoint.x / MM,
            bb.minPoint.y / MM, bb.maxPoint.y / MM, bb.minPoint.z / MM, bb.maxPoint.z / MM))


def library_tools():
    libs = adsk.cam.CAMManager.get().libraryManager.toolLibraries
    root = libs.urlByLocation(adsk.cam.LibraryLocations.LocalLibraryLocation)
    urls = [u for u in libs.childAssetURLs(root) if LIBRARY in u.toString()]
    lib = libs.toolLibraryAtURL(urls[0])
    return {int(lib.item(i).parameters.itemByName("tool_number").value.value): lib.item(i) for i in range(lib.count)}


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
    raise RuntimeError("no Carvera Z1 machine")


def put(params, **values):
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


def stage_probe():
    """Print the choices of the parameters this script sets, from a throwaway
    setup and operation, then remove them."""
    c = cam()
    inp = c.setups.createInput(adsk.cam.OperationTypes.MillingOperation)
    inp.models = parts()
    inp.name = "probe"
    s = c.setups.add(inp)
    t = library_tools()[T_MAIN]
    for strategy in ("adaptive", "contour_new", "parallel_new"):
        oi = s.operations.createInput(strategy)
        oi.tool = t
        op = s.operations.add(oi)
        for name in ("boundaryMode", "boundaryContainment", "bottomHeight_mode", "topHeight_mode",
                     "restMachining", "useRestMachining", "restMachiningSource", "stepover", "flatAreaMachining",
                     "useStockToLeave", "stockToLeave", "verticalStockToLeave", "boundaryOffset", "contactOnly"):
            p = op.parameters.itemByName(name)
            if p is None:
                continue
            ch = ""
            try:
                ok, names, values = p.value.getChoices()
                ch = list(values)
            except Exception:
                pass
            log("probe %s %s = %s %s" % (strategy, name, p.expression, ch))
    names = [s.parameters.item(i).name for i in range(s.parameters.count)]
    log("probe setup params: %s" % [n for n in names if "stock" in n.lower() or "wcs" in n.lower()][:80])
    s.deleteMe()


def block_setup(name, turned):
    c = cam()
    old = setup_named(name)
    if old:
        old.deleteMe()
    inp = c.setups.createInput(adsk.cam.OperationTypes.MillingOperation)
    inp.models = parts()
    inp.name = name
    inp.machine = machine()
    inp.stockMode = adsk.cam.SetupStockModes.SolidStock
    inp.stockSolids = [stock_body()]
    setup = c.setups.add(inp)
    params = setup.parameters
    sb = stock_body()
    if turned:
        # Turned over left to right like a page: X runs the other way, Y stays,
        # Z points down the model. The front edge stays at the front.
        bottom = [f for f in sb.faces if f.geometry.objectType == adsk.core.Plane.classType()
                  and abs(f.geometry.origin.z) < 1e-6 or (f.boundingBox.maxPoint.z < 1e-6)]
        bottom = [f for f in sb.faces if f.boundingBox.maxPoint.z < 1e-6][0]
        front_bottom = [e for e in sb.edges if e.boundingBox.maxPoint.z < 1e-6 and e.boundingBox.maxPoint.y < 1e-6][0]
        put(params, wcs_orientation_mode="'axesZX'")
        params.itemByName("wcs_orientation_axisZ").value.value = [bottom]
        params.itemByName("wcs_orientation_axisX").value.value = [front_bottom]
        want = (W, 0.0, 0.0)
    else:
        top = [f for f in sb.faces if f.boundingBox.minPoint.z / MM > T - 1e-3][0]
        front_top = [e for e in sb.edges if e.boundingBox.minPoint.z / MM > T - 1e-3 and e.boundingBox.maxPoint.y < 1e-6][0]
        put(params, wcs_orientation_mode="'axesZX'")
        params.itemByName("wcs_orientation_axisZ").value.value = [top]
        params.itemByName("wcs_orientation_axisX").value.value = [front_top]
        want = (0.0, 0.0, T)
    put(params, wcs_origin_mode="'stockPoint'")

    def axes():
        o, x, y, z = setup.workCoordinateSystem.getAsCoordinateSystem()
        return o, x, y, z
    # The flips and corner names are tried until the axes and the zero are the block's.
    ok, names, corners = params.itemByName("wcs_origin_boxPoint").value.getChoices()
    found = None
    for fz in (False, True):
        for fx in (False, True):
            put(params, wcs_orientation_flipZ=fz, wcs_orientation_flipX=fx)
            o, x, y, z = axes()
            zsign = -1 if turned else 1
            xsign = -1 if turned else 1
            if round(z.z) != zsign or round(x.x) != xsign or round(y.y) != 1:
                continue
            for cpt in corners:
                put(params, wcs_origin_boxPoint=cpt)
                o = setup.workCoordinateSystem.getAsCoordinateSystem()[0]
                if all(abs(a - b) < 0.02 for a, b in zip((o.x, o.y, o.z), want)):
                    found = (fz, fx, cpt)
                    break
            if found:
                break
        if found:
            break
    o, x, y, z = axes()
    log("%s: origin (%.2f, %.2f, %.2f), X (%.0f %.0f %.0f) Y (%.0f %.0f %.0f) Z (%.0f %.0f %.0f), found %s" % (
        name, o.x, o.y, o.z, x.x, x.y, x.z, y.x, y.y, y.z, z.x, z.y, z.z, found))
    if found is None:
        raise RuntimeError("%s: could not put the zero on the block's front-left top corner" % name)
    put(params, job_programComment="'%s'" % name)
    return setup


def stage_setups():
    block_setup(S1, False)
    block_setup(S2, True)


CLEAR = dict(retractHeight_mode="'from stock top'", retractHeight_offset=5.0,
             clearanceHeight_mode="'from retract height'", clearanceHeight_offset=10.0)


def add_op(setup, strategy, name, tool, preset_name, **params):
    inp = setup.operations.createInput(strategy)
    inp.tool = tool
    inp.toolPreset = preset(tool, preset_name)
    inp.displayName = name
    put(inp.parameters, **params)
    return setup.operations.add(inp)


def stage_ops(which):
    """The same plan on each side. Round the parts only down to the meet (setup
    1) or the skin above it (setup 2); inside each part's silhouette, all the
    way, since a pocket can only be reached from its own side."""
    turned = which == "2"
    setup = setup_named(S2 if turned else S1)
    if setup is None:
        raise RuntimeError("run stage('setups') first")
    for op in [o for o in setup.allOperations]:
        op.deleteMe()
    t1 = library_tools()[T_MAIN]
    down = preset_mm(t1, P_ADAPTIVE, "tool_stepdown")
    load = preset_mm(t1, P_ADAPTIVE, "tool_stepover")
    depth = (T - MEET - SKIN) if turned else MEET
    round_parts = dict(topHeight_mode="'from stock top'", topHeight_offset=0.0,
                       bottomHeight_mode="'from stock top'", bottomHeight_offset=-depth)
    all_the_way = dict(topHeight_mode="'from stock top'", topHeight_offset=0.0,
                       bottomHeight_mode="'from stock top'", bottomHeight_offset=-INSIDE_MAX)
    inside = dict(boundaryMode="'silhouette'", boundaryContainment="'inside'")
    outside = dict(boundaryMode="'silhouette'", boundaryContainment="'outside'", boundaryOffset=0.0)
    leave = dict(useStockToLeave=True, stockToLeave=0.3, verticalStockToLeave=0.2)
    n = 1

    def nm(s):
        return "%d %s" % (n, s)
    if not turned:
        add_op(setup, "face", nm("Face the top"), t1, P_PROFILE,
               stepover=0.75 * 3.175, stockOffset=FACE_PAST, passAngle="90 deg", passExtension=FACE_RUN, **CLEAR); n += 1
    # Only a ring round each part, so the block keeps a full-height frame and
    # a flat top to lie on when turned over: README, "Why the parts sit flush".
    ring = dict(boundaryMode="'silhouette'", boundaryContainment="'outside'", boundaryOffset=RING)
    add_op(setup, "adaptive", nm("Rough round the parts"), t1, P_ADAPTIVE,
           maximumStepdown=down, optimalLoad=load, **round_parts, **ring, **leave, **CLEAR); n += 1
    add_op(setup, "adaptive", nm("Rough inside the parts"), t1, P_ADAPTIVE,
           maximumStepdown=down, optimalLoad=load, **all_the_way, **inside, **leave, **CLEAR); n += 1
    if not turned:
        add_op(setup, "contour_new", nm("Finish walls round the parts"), t1, P_PROFILE,
               maximumStepdown=WALL_DOWN, useStockToLeave=False, **round_parts, **outside, **CLEAR); n += 1
    add_op(setup, "contour_new", nm("Finish walls inside the parts"), t1, P_PROFILE,
           maximumStepdown=WALL_DOWN, useStockToLeave=False, **all_the_way, **inside, **CLEAR); n += 1
    add_op(setup, "parallel_new", nm("Finish tops and floors"), t1, P_PROFILE,
           stepover=0.5, useStockToLeave=False, **all_the_way,
           boundaryMode="'silhouette'", boundaryContainment="'center'", **CLEAR); n += 1
    if turned:
        # After the engraving (program 3): the edges, down to 17, which reaches
        # under the covers' overhangs and frees every part onto the tape.
        edge = dict(topHeight_mode="'from stock top'", topHeight_offset=-(depth - 0.5),
                    bottomHeight_mode="'from stock top'", bottomHeight_offset=-INSIDE_MAX)
        add_op(setup, "adaptive", nm("Rough the edges, frees the parts"), t1, P_ADAPTIVE,
               maximumStepdown=down, optimalLoad=load, **edge, **outside, **leave, **CLEAR); n += 1
        add_op(setup, "contour_new", nm("Finish walls round the parts, no tabs"), t1, P_PROFILE,
               maximumStepdown=WALL_DOWN, useStockToLeave=False,
               topHeight_mode="'from stock top'", topHeight_offset=0.0,
               bottomHeight_mode="'from stock top'", bottomHeight_offset=-INSIDE_MAX, **outside, **CLEAR); n += 1
    for op in setup.allOperations:
        log("%s: %s [%s]" % (setup.name, op.name, op.strategy))


def stage_generate(which=None, wait=100.0):
    c = cam()
    target = setup_named(which) if which else None
    future = c.generateToolpath(target) if target else c.generateAllToolpaths(True)
    t0 = time.time()
    while not future.isGenerationCompleted and time.time() - t0 < wait:
        adsk.doEvents()
        time.sleep(0.2)
    log("generate: %d of %d done after %.0f s" % (future.numberOfCompleted, future.numberOfOperations, time.time() - t0))
    return stage_report(which)


RAPID = 1200.0 / 600.0
TOOL_CHANGE = 45.0


def stage_report(which=None):
    c = cam()
    bad = 0
    for setup in c.setups:
        if which and setup.name != which:
            continue
        try:
            total = c.getMachiningTime(setup, 100, RAPID, TOOL_CHANGE)
            log("%s: %.1f min in all" % (setup.name, total.machiningTime / 60))
        except Exception as err:
            log("%s: no time yet (%s)" % (setup.name, err))
        for op in setup.allOperations:
            state = "generating" if op.isGenerating else ("ok" if op.hasToolpath and op.isToolpathValid else "NO TOOLPATH")
            if state == "ok":
                state += ", %.1f min" % (c.getMachiningTime(op, 100, RAPID, TOOL_CHANGE).machiningTime / 60)
            else:
                bad += 1
            notes = ""
            if op.hasError:
                notes += "  ERROR: " + op.error.strip().replace("\n", " | ")[:300]
                bad += 1
            if op.hasWarning:
                notes += "  warning: " + op.warning.strip().replace("\n", " | ")[:300]
            log("   %-36s %s%s" % (op.name, state, notes))
    return bad


def stage_post(which, folder, name=None, ops=None):
    """Post a setup, or only the operations whose numbers are in ops (the
    engraving runs between setup 2's finishing and its break-through)."""
    c = cam()
    setup = setup_named(which)
    chosen = [op for op in setup.allOperations if ops is None or int(op.name.split(" ")[0]) in ops]
    pending = [op.name for op in chosen if op.isGenerating or not (op.hasToolpath and op.isToolpathValid)]
    if pending:
        raise RuntimeError("not posting '%s': unfinished %s" % (which, pending))
    name = name or NC_NAMES[which]
    for i in range(c.ncPrograms.count):
        if c.ncPrograms.item(i).name == name:
            c.ncPrograms.item(i).deleteMe()
            break
    inp = c.ncPrograms.createInput()
    inp.displayName = name
    p = inp.parameters
    p.itemByName("nc_program_filename").value.value = name
    p.itemByName("nc_program_output_folder").value.value = folder
    p.itemByName("nc_program_openInEditor").value.value = False
    inp.operations = [setup] if ops is None else chosen
    prog = c.ncPrograms.add(inp)
    m = machine()
    prog.machine = m
    prog.postConfiguration = adsk.cam.CAMManager.get().libraryManager.postLibrary.postConfigurationAtURL(m.postURL)
    ok = prog.postProcess(adsk.cam.NCProgramPostProcessOptions.create())
    log("post: %s -> %s, %s" % (which, folder, "written" if ok else "FAILED"))
    return ok


STAGES = {"new": stage_new, "probe": stage_probe, "setups": stage_setups, "ops": stage_ops,
          "generate": stage_generate, "report": stage_report, "post": stage_post}


def stage(name, *args):
    log("--- %s" % name)
    return STAGES[name](*args)
