"""Render the crown from the meshes fusion_export.py wrote. Everything about the look is in
scene.toml; this file only knows how to build what that file asks for.

    /Applications/Blender.app/Contents/MacOS/Blender -b -P render.py -- --view all
    ... -- --view wing_actuation --quality final
    ... -- --view overall --save-blend      (also writes a .blend to open and adjust by hand)

Arguments after the bare "--":
    --view NAME|all      which [views.*] table to render (default all)
    --quality draft|final|print   draft is half size and few samples, for checking a change;
                         print is twice the size, for a picture that fills an A3 page
    --config PATH        scene file (default scene.toml beside this script)
    --meshes DIR         where fusion_export.py wrote (default ~/.cache/crown-render/meshes)
    --out DIR            where pictures go (default out/ beside this script)
    --save-blend         also save the built scene as a .blend, beside the meshes (they are
                         large, so not in the project folder)

Units: the STLs are millimetres, the scene is metres, so lights and textures are real size.
"""

import argparse
import fnmatch
import json
import math
import os
import re
import struct
import sys
import time
import tomllib

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
MM = 0.001
UP = Vector((0.0, 0.0, 1.0))  # the master is built Z up: the pendant hangs along -Z


# ----------------------------------------------------------------------------- arguments

def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="render.py")
    ap.add_argument("--view", default="all")
    ap.add_argument("--quality", default="draft", choices=("draft", "final", "print"))
    ap.add_argument("--config", default=os.path.join(HERE, "scene.toml"))
    ap.add_argument("--meshes", default=os.path.expanduser("~/.cache/crown-render/meshes"))
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--save-blend", action="store_true")
    return ap.parse_args(argv)


# --------------------------------------------------------------------------------- parts

def part_key(entry):
    """'top/sub/body | appearance', lower case: what the patterns in scene.toml match."""
    top = entry["top"]
    rest = entry["path"][len(top):] if entry["path"].startswith(top) else ""
    m = re.match(r"^:\d+\+?(.*)$", rest)
    sub = m.group(1) if m else ""
    sub = re.sub(r":\d+(?=\+|$)", "", sub).replace("+", "/")
    name = "%s/%s/%s" % (top, sub, entry["body"])
    return name.lower(), (name + " | " + entry["appearance"]).lower()


def matches(pattern, name, full):
    """A pattern with a '|' is tried against name and appearance; without, the name only."""
    pattern = pattern.lower()
    return fnmatch.fnmatchcase(full if "|" in pattern else name, pattern)


def any_match(patterns, name, full):
    return any(matches(p, name, full) for p in patterns)


def load_stl(path):
    with open(path, "rb") as handle:
        handle.seek(80)
        count = struct.unpack("<I", handle.read(4))[0]
        rec = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        data = np.frombuffer(handle.read(count * 50), dtype=rec, count=count)
    corners = data["v"].reshape(-1, 3).astype(np.float64) * MM
    # Weld: an STL repeats every vertex per triangle, and unwelded faces cannot shade smooth.
    grid = np.round(corners / 1e-6).astype(np.int64)  # one micron
    uniq, first, inverse = np.unique(grid, axis=0, return_index=True, return_inverse=True)
    verts = corners[first]
    faces = inverse.reshape(-1, 3)
    keep = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])
    return verts, faces[keep]


def principal_frame(verts):
    """A right-handed frame for a part: X its longest direction, Z its thinnest.

    Each part is stored in this frame, so a material can run wood grain along local X and
    stack print layers along local Z without being told anything per part.
    """
    pts = verts if len(verts) <= 20000 else verts[:: len(verts) // 20000]
    centred = pts - pts.mean(axis=0)
    _, vectors = np.linalg.eigh(np.cov(centred.T))
    frame = np.stack([vectors[:, 2], vectors[:, 1], vectors[:, 0]], axis=1)
    for col in range(3):  # a fixed sign, so a re-export does not flip a texture
        if frame[np.argmax(np.abs(frame[:, col])), col] < 0:
            frame[:, col] *= -1.0
    if np.linalg.det(frame) < 0:
        frame[:, 1] *= -1.0
    return frame


class Part:
    def __init__(self, fname, entry):
        self.fname = fname
        self.entry = entry
        self.name, self.full = part_key(entry)
        self.obj = None
        self.centre = None
        self.corners = []
        self.material = None


def build_part(part, meshes_dir, collection):
    verts, faces = load_stl(os.path.join(meshes_dir, part.fname))
    centre = (verts.min(axis=0) + verts.max(axis=0)) / 2.0
    frame = principal_frame(verts)
    local = (verts - centre) @ frame
    mesh = bpy.data.meshes.new(part.name[-60:])
    mesh.from_pydata(local.tolist(), [], faces.tolist())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
    mesh.update()
    try:
        mesh.set_sharp_from_angle(angle=math.radians(38))  # keep machined edges crisp
    except AttributeError:
        pass
    obj = bpy.data.objects.new(part.name[-60:], mesh)
    collection.objects.link(obj)
    world = Matrix.Identity(4)
    for row in range(3):
        for col in range(3):
            world[row][col] = float(frame[row, col])
    world.translation = Vector(centre.tolist())
    obj.matrix_world = world
    part.obj = obj
    part.centre = Vector(centre.tolist())
    lo, hi = local.min(axis=0), local.max(axis=0)
    part.corners = [Vector((centre + frame @ np.array([x, y, z])).tolist())
                    for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return obj


# ----------------------------------------------------------------------------- materials

def srgb(hex_colour):
    h = hex_colour.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


def set_in(node, names, value):
    for name in ([names] if isinstance(names, str) else names):
        if name in node.inputs:
            node.inputs[name].default_value = value
            return True
    return False


class Graph:
    """Enough of a node-graph builder to keep the material recipes readable."""

    def __init__(self, tree):
        self.tree = tree

    def node(self, kind, **props):
        node = self.tree.nodes.new(kind)
        for key, value in props.items():
            setattr(node, key, value)
        return node

    def feed(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def math(self, op, a, b=None):
        node = self.node("ShaderNodeMath", operation=op)
        self.feed(node.inputs[0], a)
        if b is not None:
            self.feed(node.inputs[1], b)
        return node.outputs[0]

    def vec(self, op, a, b=None, scale=None):
        node = self.node("ShaderNodeVectorMath", operation=op)
        self.feed(node.inputs[0], a)
        if b is not None:
            self.feed(node.inputs[1], b)
        if scale is not None:
            self.feed(node.inputs["Scale"], scale)
        return node.outputs["Value"] if op == "DOT_PRODUCT" else node.outputs["Vector"]

    def object_coords(self):
        return self.node("ShaderNodeTexCoord").outputs["Object"]

    def stretched(self, factor):
        """Local coordinates squeezed along X, so a texture run through them is drawn out
        along the part's longest direction."""
        node = self.node("ShaderNodeMapping")
        self.feed(node.inputs["Vector"], self.object_coords())
        node.inputs["Scale"].default_value = (1.0 / factor, 1.0, 1.0)
        return node.outputs["Vector"]

    def local_z(self):
        node = self.node("ShaderNodeSeparateXYZ")
        self.feed(node.inputs[0], self.object_coords())
        return node.outputs["Z"]

    def noise(self, coords, size_m, detail=2.0, roughness=0.5, distortion=0.0):
        node = self.node("ShaderNodeTexNoise")
        self.feed(node.inputs["Vector"], coords)
        set_in(node, "Scale", 1.0 / size_m)
        set_in(node, "Detail", detail)
        set_in(node, "Roughness", roughness)
        set_in(node, "Distortion", distortion)
        return node.outputs[0]

    def ramp(self, fac, stops):
        node = self.node("ShaderNodeValToRGB")
        self.feed(node.inputs[0], fac)
        elements = node.color_ramp.elements
        while len(elements) > len(stops):
            elements.remove(elements[-1])
        while len(elements) < len(stops):
            elements.new(0.5)
        for element, (pos, colour) in zip(elements, stops):
            element.position = pos
            element.color = colour
        return node.outputs[0]

    def bump(self, height, distance_m, strength):
        node = self.node("ShaderNodeBump")
        self.feed(node.inputs["Height"], height)
        set_in(node, "Distance", distance_m)
        set_in(node, "Strength", strength)
        return node.outputs["Normal"]


def new_material(name):
    mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    tree = mat.node_tree
    for node in list(tree.nodes):
        tree.nodes.remove(node)
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, Graph(tree), bsdf


def make_wood(name, spec):
    """Growth rings round a pith that lies outside the part, as in a real board.

    One function gives both faces their right look: along the grain the rings come out as
    near-straight lines, and on end grain as arcs. A recipe built from stretched noise alone
    draws closed loops on end grain, which reads as a contour map.
    """
    mat, g, bsdf = new_material(name)
    ring = spec.get("ring_mm", 1.7) * MM
    stretch = spec.get("stretch", 45.0)
    coords = g.stretched(stretch)

    split = g.node("ShaderNodeSeparateXYZ")
    g.feed(split.inputs[0], g.object_coords())
    pith_y, pith_z = [v * MM for v in spec.get("pith_mm", [90.0, 55.0])]
    dy = g.math("SUBTRACT", split.outputs["Y"], pith_y)
    dz = g.math("SUBTRACT", split.outputs["Z"], pith_z)
    radius = g.math("SQRT", g.math("ADD", g.math("MULTIPLY", dy, dy), g.math("MULTIPLY", dz, dz)))
    # The rings wander a little, slowly along the grain and faster across it.
    wander = g.math("MULTIPLY", g.math("SUBTRACT", g.noise(coords, ring * 14.0, detail=2.0), 0.5),
                    spec.get("wander_mm", 3.5) * MM)
    phase = g.math("MULTIPLY", g.math("ADD", radius, wander), 2 * math.pi / ring)
    rings = g.math("ADD", g.math("MULTIPLY", g.math("SINE", phase), 0.5), 0.5)

    fine = g.noise(coords, ring * 0.9, detail=3.0)
    drift = g.noise(g.object_coords(), ring * 40.0, detail=1.0)
    figure = g.math("ADD", g.math("ADD", g.math("MULTIPLY", rings, 0.42), g.math("MULTIPLY", fine, 0.36)),
                    g.math("MULTIPLY", drift, 0.22))
    colour = g.ramp(figure, [(0.2, srgb(spec["dark"])), (0.85, srgb(spec["light"]))])

    pore_coords = g.stretched(stretch * 3.0)
    pores = g.ramp(g.noise(pore_coords, spec.get("pore_mm", 0.35) * MM, detail=1.0),
                   [(0.60, (0, 0, 0, 1)), (0.72, (1, 1, 1, 1))])
    shade = g.node("ShaderNodeHueSaturation")
    g.feed(shade.inputs["Color"], colour)
    g.feed(shade.inputs["Value"], g.math("SUBTRACT", 1.0, g.math("MULTIPLY", pores, 0.28)))
    g.feed(bsdf.inputs["Base Color"], shade.outputs["Color"])
    g.feed(bsdf.inputs["Roughness"], g.math("ADD", spec.get("roughness", 0.45), g.math("MULTIPLY", pores, 0.2)))
    height = g.math("SUBTRACT", g.math("MULTIPLY", rings, 0.2), g.math("MULTIPLY", pores, 0.8))
    g.feed(bsdf.inputs["Normal"], g.bump(height, 0.00004, 0.5))
    return mat


def make_metal(name, spec):
    mat, g, bsdf = new_material(name)
    set_in(bsdf, "Base Color", srgb(spec["color"]))
    set_in(bsdf, "Metallic", 1.0)
    base = spec.get("roughness", 0.3)
    if "brush_mm" in spec:
        coords = g.stretched(spec.get("brush_stretch", 40.0))
        streaks = g.noise(coords, spec["brush_mm"] * MM, detail=2.0)
        g.feed(bsdf.inputs["Roughness"], g.math("ADD", base - 0.1, g.math("MULTIPLY", streaks, 0.2)))
        g.feed(bsdf.inputs["Normal"], g.bump(streaks, spec["brush_mm"] * MM * 0.04, 0.25))
    else:
        set_in(bsdf, "Roughness", base)
    return mat


def make_plastic(name, spec):
    mat, g, bsdf = new_material(name)
    set_in(bsdf, "Base Color", srgb(spec["color"]))
    set_in(bsdf, ["Transmission Weight", "Transmission"], spec.get("transmission", 0.0))
    set_in(bsdf, "IOR", 1.46)
    base = spec.get("roughness", 0.5)
    layer = spec.get("layer_mm", 0.0) * MM
    if layer:
        # Layer lines at their true height, stacked along the part's thinnest direction. The
        # strength is a named node so a view can switch them off: at whole-crown scale 0.2 mm
        # lines are finer than a pixel and only make moire.
        strength = g.node("ShaderNodeValue")
        strength.name = "LAYER_STRENGTH"
        strength.outputs[0].default_value = 1.0
        h = g.local_z()
        wave = g.math("SINE", g.math("MULTIPLY", h, 2 * math.pi / layer))
        g.feed(bsdf.inputs["Normal"], g.bump(g.math("MULTIPLY", wave, strength.outputs[0]), layer * 0.15, 0.6))
        g.feed(bsdf.inputs["Roughness"],
               g.math("ADD", base, g.math("MULTIPLY", g.math("MULTIPLY", wave, strength.outputs[0]), 0.05)))
    else:
        set_in(bsdf, "Roughness", base)
    return mat


def make_paint(name, spec):
    mat, g, bsdf = new_material(name)
    set_in(bsdf, "Base Color", srgb(spec["color"]))
    set_in(bsdf, "Roughness", spec.get("roughness", 0.2))
    set_in(bsdf, ["Coat Weight", "Clearcoat"], spec.get("coat", 0.0))
    set_in(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.03)
    return mat


def make_glass(name, spec):
    mat, g, bsdf = new_material(name)
    set_in(bsdf, "Base Color", srgb(spec["color"]))
    set_in(bsdf, "Roughness", spec.get("roughness", 0.05))
    # Less than 1 leaves some of the light to scatter off the body of the stone, which is
    # how a tumbled stone holds its colour in a dark room where clear glass would go dead.
    set_in(bsdf, ["Transmission Weight", "Transmission"], spec.get("transmission", 1.0))
    set_in(bsdf, "IOR", spec.get("ior", 1.52))
    return mat


def make_fabric(name, spec):
    """Woven webbing: a matt cloth with the weave drawn at its real pitch."""
    mat, g, bsdf = new_material(name)
    set_in(bsdf, "Base Color", srgb(spec["color"]))
    set_in(bsdf, "Roughness", spec.get("roughness", 0.85))
    set_in(bsdf, ["Sheen Weight", "Sheen"], spec.get("sheen", 0.4))
    # Cloth has almost no mirror-like reflection. Left at the plastic default, a strap seen
    # edge-on catches a wash of white from the rim lamp and black webbing reads as grey.
    set_in(bsdf, ["Specular IOR Level", "Specular"], spec.get("specular", 0.1))
    pitch = spec.get("weave_mm", 1.2) * MM
    split = g.node("ShaderNodeSeparateXYZ")
    g.feed(split.inputs[0], g.object_coords())
    warp = g.math("SINE", g.math("MULTIPLY", split.outputs["X"], 2 * math.pi / pitch))
    weft = g.math("SINE", g.math("MULTIPLY", split.outputs["Y"], 2 * math.pi / pitch))
    # On the same switch as the print layer lines: from far enough off that the weave is
    # finer than a pixel, the bump only scatters light and turns black cloth grey.
    strength = g.node("ShaderNodeValue")
    strength.name = "LAYER_STRENGTH"
    strength.outputs[0].default_value = 1.0
    weave = g.math("MULTIPLY", g.math("MULTIPLY", warp, weft), strength.outputs[0])
    g.feed(bsdf.inputs["Normal"], g.bump(weave, pitch * 0.12, 0.7))
    return mat


def make_ghost(name, spec):
    mat, g, bsdf = new_material(name)
    set_in(bsdf, "Base Color", srgb(spec["color"]))
    set_in(bsdf, "Roughness", 0.6)
    set_in(bsdf, "Alpha", spec.get("alpha", 0.15))
    return mat


MAKERS = {"wood": make_wood, "metal": make_metal, "plastic": make_plastic,
          "paint": make_paint, "glass": make_glass, "ghost": make_ghost, "fabric": make_fabric}


def build_materials(config):
    return {key: MAKERS[spec["type"]](key, spec) for key, spec in config["materials"].items()}


SIZE_SCALE = {"draft": 0.5, "final": 1.0, "print": 2.0}


def set_size(config, view, quality):
    scene = bpy.context.scene
    scale = SIZE_SCALE[quality]
    scene.render.resolution_x = int(view.get("width", config["render"]["width"]) * scale)
    scene.render.resolution_y = int(view.get("height", config["render"]["height"]) * scale)


def set_layer_lines(materials, on):
    for mat in materials.values():
        node = mat.node_tree.nodes.get("LAYER_STRENGTH")
        if node:
            node.outputs[0].default_value = 1.0 if on else 0.0


# --------------------------------------------------------------------------------- scene

def setup_render(config, quality):
    scene = bpy.context.scene
    r = config["render"]
    scene.render.engine = "CYCLES"
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = bool(r.get("transparent", True))
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.cycles.samples = r["samples_draft"] if quality == "draft" else r["samples_final"]
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 12
    scene.cycles.transmission_bounces = 12
    scene.cycles.glossy_bounces = 6
    EXPOSURE[0] = r.get("exposure", 0.0)
    scene.view_settings.exposure = EXPOSURE[0]
    LIGHT[0] = r.get("light", 1.0)
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Base Contrast"
    except Exception:
        pass
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for device in prefs.devices:
            device.use = True
        scene.cycles.device = "GPU"
    except Exception as err:
        print("render: no GPU, using the CPU (%s)" % err)


def setup_world():
    world = bpy.data.worlds.new("studio")
    try:
        world.use_nodes = True
    except Exception:
        pass
    tree = world.node_tree
    for node in list(tree.nodes):
        tree.nodes.remove(node)
    g = Graph(tree)
    out = g.node("ShaderNodeOutputWorld")
    background = g.node("ShaderNodeBackground")
    # A plain vertical fade, dark underfoot and light overhead: it gives the metal something
    # to reflect without bringing in an image file.
    coords = g.node("ShaderNodeTexCoord").outputs["Generated"]
    split = g.node("ShaderNodeSeparateXYZ")
    g.feed(split.inputs[0], coords)
    fade = g.ramp(split.outputs["Z"], [(0.35, (0.02, 0.02, 0.025, 1)), (0.75, (0.75, 0.77, 0.8, 1))])
    g.feed(background.inputs["Color"], fade)
    background.inputs["Strength"].default_value = LIGHTING_DEFAULT["world"]
    WORLD.append(background)
    tree.links.new(background.outputs["Background"], out.inputs["Surface"])
    bpy.context.scene.world = world


def look_rotation(direction):
    return direction.to_track_quat("-Z", "Y").to_euler()


LIGHT = [1.0]  # scene.toml [render] light: one number to brighten or dim every view
EXPOSURE = [0.0]  # scene.toml [render] exposure; a view's lighting adds its own on top
WORLD = []     # the world's Background node, so a view can set how bright the surround is

# What every view gets unless scene.toml says otherwise, in [lighting] or in a view's own
# `lighting`. The four numbers are each lamp's share of the key; sizes are in subject radii.
LIGHTING_DEFAULT = {
    "key": 1.00, "fill": 0.30, "rim": 0.85, "top": 0.45,
    "key_size": 1.6, "fill_size": 2.2, "rim_size": 1.4, "top_size": 3.0,
    "key_color": "#ffffff", "fill_color": "#ffffff", "rim_color": "#ffffff", "top_color": "#ffffff",
    "world": 0.32,
    "look": "AgX - Base Contrast",
    "exposure": 0.0,
    # Where each lamp stands, as [to the camera's right, up, toward the camera].
    "key_at": [-1.1, 1.2, 1.0], "fill_at": [1.5, 0.2, 1.0], "rim_at": [0.6, 1.0, -1.2], "top_at": [0.0, 1.0, 0.15],
}


class Rig:
    def __init__(self):
        scene = bpy.context.scene
        cam_data = bpy.data.cameras.new("camera")
        self.camera = bpy.data.objects.new("camera", cam_data)
        scene.collection.objects.link(self.camera)
        scene.camera = self.camera
        self.lights = []
        for name in ("key", "fill", "rim", "top"):
            data = bpy.data.lights.new(name, "AREA")
            data.shape = "DISK"
            obj = bpy.data.objects.new(name, data)
            scene.collection.objects.link(obj)
            self.lights.append(obj)

    def aim(self, centre, radius, front, cam_cfg, corners, axis=None, lighting=None, focus=None):
        scene = bpy.context.scene
        lighting = lighting or LIGHTING_DEFAULT
        azimuth = math.radians(cam_cfg.get("azimuth", 30.0))
        elevation = math.radians(cam_cfg.get("elevation", 12.0))
        side = front.cross(UP).normalized()
        flat = front * math.cos(azimuth) + side * math.sin(azimuth)
        toward = (flat * math.cos(elevation) + UP * math.sin(elevation)).normalized()
        if axis is not None and "tilt_to_axis" in cam_cfg:
            # Stand square-on to the stack so it runs across the picture, then lean
            # `tilt_to_axis` degrees along it to show the faces of the parts.
            square = toward - axis * toward.dot(axis)
            if square.length > 1e-4:
                tilt = math.radians(cam_cfg["tilt_to_axis"])
                toward = (square.normalized() * math.cos(tilt) + axis * math.sin(tilt)).normalized()

        self.camera.data.lens = cam_cfg.get("lens", 85.0)
        self.camera.data.clip_start = 0.005
        self.camera.data.clip_end = 100.0
        self.camera.rotation_euler = look_rotation(-toward)
        self.camera.location = centre + toward * radius * 6.0
        bpy.context.view_layer.update()
        flat_coords = [c for corner in corners for c in corner]
        location, _ = self.camera.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), flat_coords)
        back = (Vector(location) - centre).length * (cam_cfg.get("margin", 1.06) - 1.0)
        self.camera.location = Vector(location) + toward * back

        # Depth of field, when a view gives an f-stop. The scene is real size, so the blur
        # is what that lens would give at that distance.
        dof = self.camera.data.dof
        dof.use_dof = "fstop" in cam_cfg
        if dof.use_dof:
            dof.aperture_fstop = cam_cfg["fstop"]
            dof.focus_distance = ((focus if focus is not None else centre) - self.camera.location).length

        # Lights ride with the camera so every view is lit the same way round.
        cam_right = toward.cross(UP).normalized() * -1.0
        for obj in self.lights:
            right, up, near = lighting[obj.name + "_at"]
            place = cam_right * right + UP * up + toward * near
            distance = radius * 3.2
            obj.location = centre + place.normalized() * distance
            obj.rotation_euler = look_rotation(centre - obj.location)
            obj.data.size = radius * lighting[obj.name + "_size"]
            obj.data.color = srgb(lighting[obj.name + "_color"])[:3]
            obj.data.energy = 68.0 * distance * distance * lighting[obj.name] * LIGHT[0]
        if WORLD:
            WORLD[0].inputs["Strength"].default_value = lighting["world"]
        scene.view_settings.exposure = EXPOSURE[0] + lighting["exposure"]
        try:
            scene.view_settings.look = lighting["look"]
        except Exception:
            print("render: no colour look called %r, left as it was" % lighting["look"])


# ------------------------------------------------------------------------------- explode

def fit_line(points):
    pts = np.array([list(p) for p in points])
    centred = pts - pts.mean(axis=0)
    _, _, vt = np.linalg.svd(centred, full_matrices=False)
    return Vector(vt[0].tolist()).normalized()


def explode_axis(cfg, shown, everything):
    if "axis" in cfg:
        return Vector(cfg["axis"]).normalized()
    if "axis_between" in cfg:
        a_pat, b_pat = cfg["axis_between"]
        a = [p.centre for p in everything if matches(a_pat, p.name, p.full)]
        b = [p.centre for p in everything if matches(b_pat, p.name, p.full)]
        if not a or not b:
            raise SystemExit("explode: axis_between matched nothing (%s, %s)" % (a_pat, b_pat))
        return (sum(b, Vector()) / len(b) - sum(a, Vector()) / len(a)).normalized()
    if "axis_from" in cfg:
        pts = [p.centre for p in shown if any_match(cfg["axis_from"], p.name, p.full)]
        if len(pts) < 2:
            raise SystemExit("explode: axis_from needs two or more parts, matched %d" % len(pts))
        axis = fit_line(pts)
        return axis if axis.dot(UP) >= 0 else -axis
    return UP.copy()


FOLLOW_DEFAULT = ["*screw*", "*bolt*", "*nut*", "*washer*"]


class Unit:
    """One thing as far as the explode is concerned: a part, or several that travel together."""

    def __init__(self, members):
        self.members = members
        self.centre = sum((p.centre for p in members), Vector()) / len(members)
        self.name = members[0].name
        self.full = members[0].full
        self.joined = len(members) > 1

    def span(self, origin, axis):
        """How far the unit reaches along `axis`, as (nearest, furthest) from `origin`."""
        reach = [(c - origin).dot(axis) for p in self.members for c in p.corners]
        return min(reach), max(reach)


def explode_units(cfg, shown):
    """Group parts named in `together`: each group moves as one piece.

    The eyeball is the case this is for. Its iris and pupil are separate bodies in the CAD
    but paint on the real thing, and must not drift off the dome as if they were parts.
    """
    taken, units = set(), []
    for patterns in cfg.get("together", []):
        members = [p for p in shown if p not in taken and any_match(patterns, p.name, p.full)]
        if members:
            taken.update(members)
            units.append(Unit(members))
    units.extend(Unit([p]) for p in shown if p not in taken)
    return units


def explode(cfg, shown, everything):
    """Returns (offsets in metres keyed by part, the axis used)."""
    axis = explode_axis(cfg, shown, everything)
    units = explode_units(cfg, shown)
    anchor = sum((p.centre for p in shown), Vector()) / len(shown)
    along = {u: (u.centre - anchor).dot(axis) for u in units}
    shift = {}

    if cfg.get("mode", "levels") in ("levels", "clear"):
        # Only the real parts make levels. Fasteners ride along at whatever the stack is
        # doing where they sit: otherwise every screw head adds a step and the stack runs
        # to three times the length of the thing it came from.
        follow = cfg.get("follow", FOLLOW_DEFAULT)
        makers = [u for u in units if u.joined or not any_match(follow, u.name, u.full)] or list(units)
        # sort_shift moves a part along the queue without moving the part: a housing whose
        # middle lies behind the thing it encloses still has to come off in front of it.
        rank = dict(along)
        for entry in cfg.get("sort_shift", []):
            for u in makers:
                if any(matches(entry["match"], p.name, p.full) for p in u.members):
                    rank[u] = along[u] + entry["mm"] * MM
        order = sorted(makers, key=lambda u: rank[u])
        step = cfg.get("level_mm", 1.5) * MM
        level, levels, last = 0, {}, None
        for u in order:
            if last is not None and rank[u] - last > step:
                level += 1
            levels[u] = level
            last = rank[u]
        gap = cfg.get("gap_mm", 10.0) * MM

        if cfg.get("mode") == "clear":
            # Each layer is set down past the one before it by that layer's real depth plus
            # the gap, so nothing overlaps along the axis however deeply the parts nested.
            # A fixed step per level cannot do this: it leaves an eyeball half inside its lids.
            spans = {}
            for u in order:
                near, far = u.span(anchor, axis)
                a, b = spans.get(levels[u], (near, far))
                spans[levels[u]] = (min(a, near), max(b, far))
            moved, reached = {}, None
            for lvl in range(level + 1):
                near, far = spans[lvl]
                moved[lvl] = 0.0 if reached is None else max(moved[lvl - 1], reached + gap - near)
                reached = far + moved[lvl]
            centre_on = moved[level] / 2.0
            amount_of = {u: moved[levels[u]] - centre_on for u in order}
        else:
            middle = level / 2.0
            amount_of = {u: (levels[u] - middle) * gap for u in order}

        by_place = sorted(order, key=lambda u: along[u])
        where = np.array([along[u] for u in by_place])
        amounts = np.array([amount_of[u] for u in by_place])
        for u in units:
            amount = amount_of[u] if u in amount_of else float(np.interp(along[u], where, amounts))
            shift[u] = axis * amount
    else:
        spread = cfg.get("spread", 2.0)
        for u in units:
            shift[u] = axis * along[u] * (spread - 1.0)

    radial = cfg.get("radial", 1.0)
    if radial != 1.0:
        for u in units:
            across = (u.centre - anchor) - axis * along[u]
            shift[u] = shift[u] + across * (radial - 1.0)

    offsets = {p: shift[u] for u in units for p in u.members}
    for move in cfg.get("moves", []):
        delta = Vector(move["offset_mm"]) * MM
        for p in shown:
            if matches(move["match"], p.name, p.full):
                offsets[p] = offsets[p] + delta
    return offsets, axis


# ---------------------------------------------------------------------------------- views

def select(view, parts):
    shown, ghosts = [], []
    hide = view.get("hide", [])
    include_hidden = view.get("include_hidden", [])
    for p in parts:
        if any_match(hide, p.name, p.full):
            continue
        if not p.entry["visible"] and not any_match(include_hidden, p.name, p.full):
            continue
        if any_match(view.get("ghost", []), p.name, p.full):
            ghosts.append(p)
        elif any_match(view.get("show", ["*"]), p.name, p.full):
            shown.append(p)
    return shown, ghosts


def world_corners(obj):
    return [obj.matrix_world @ Vector(c) for c in obj.bound_box]


def render_view(name, view, parts, materials, rig, front, args, config):
    set_size(config, view, args.quality)
    shown, ghosts = select(view, parts)
    if not shown:
        raise SystemExit("view %s shows nothing: check its patterns" % name)

    for p in parts:
        p.obj.hide_render = True
        p.obj.hide_viewport = True
        p.obj.location = p.centre
        p.obj.visible_shadow = True
        p.obj.data.materials.clear()
        p.obj.data.materials.append(p.material)

    offsets, axis = explode(view["explode"], shown, parts) if "explode" in view else ({}, None)
    for p in shown:
        p.obj.hide_render = False
        p.obj.hide_viewport = False
        p.obj.location = p.centre + offsets.get(p, Vector())
    for p in ghosts:
        p.obj.hide_render = False
        p.obj.hide_viewport = False
        p.obj.visible_shadow = False
        p.obj.data.materials.clear()
        p.obj.data.materials.append(materials["ghost"])

    set_layer_lines(materials, view.get("layer_lines", False))
    bpy.context.view_layer.update()

    corners = [c for p in shown + ghosts for c in world_corners(p.obj)]
    lo = Vector([min(c[i] for c in corners) for i in range(3)])
    hi = Vector([max(c[i] for c in corners) for i in range(3)])
    centre = (lo + hi) / 2.0
    radius = (hi - lo).length / 2.0
    lighting = dict(LIGHTING_DEFAULT)
    lighting.update(config.get("lighting", {}))
    lighting.update(view.get("lighting", {}))
    cam_cfg = view.get("camera", {})
    focus = None
    if "focus" in cam_cfg:  # a pattern: focus on the middle of the parts it matches
        hits = [p.obj.matrix_world.translation for p in shown if matches(cam_cfg["focus"], p.name, p.full)]
        if hits:
            focus = sum(hits, Vector()) / len(hits)
    rig.aim(centre, radius, front, cam_cfg, corners, axis, lighting, focus)

    os.makedirs(args.out, exist_ok=True)
    target = os.path.join(args.out, name + ".png")
    bpy.context.scene.render.filepath = target
    started = time.time()
    bpy.ops.render.render(write_still=True)
    print("render: %s -> %s  (%d parts, %d ghosted, %.0f s)"
          % (name, target, len(shown), len(ghosts), time.time() - started))
    if args.save_blend:
        blend_dir = os.path.join(os.path.dirname(os.path.normpath(args.meshes)), "blend")
        os.makedirs(blend_dir, exist_ok=True)
        blend = os.path.join(blend_dir, name + ".blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)
        print("render: scene saved to %s" % blend)


def main():
    args = parse_args()
    with open(args.config, "rb") as handle:
        config = tomllib.load(handle)
    with open(os.path.join(args.meshes, "manifest.json")) as handle:
        manifest = json.load(handle)

    names = list(config["views"]) if args.view == "all" else [args.view]
    for name in names:
        if name not in config["views"]:
            raise SystemExit("no [views.%s] in %s" % (name, args.config))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_render(config, args.quality)
    setup_world()
    materials = build_materials(config)

    parts = [Part(fname, entry) for fname, entry in sorted(manifest["parts"].items())]
    # Load only what some requested view can show: the hidden second poses are heavy.
    wanted = []
    for p in parts:
        for name in names:
            shown, ghosts = select(config["views"][name], [p])
            if shown or ghosts:
                wanted.append(p)
                break
        else:
            # Axis patterns may name a part that the view itself leaves out.
            for name in names:
                cfg = config["views"][name].get("explode", {})
                if any_match(cfg.get("axis_between", []), p.name, p.full):
                    wanted.append(p)
                    break
    parts = wanted

    collection = bpy.context.scene.collection
    started = time.time()
    for p in parts:
        build_part(p, args.meshes, collection)
        for rule in config["rules"]:
            if matches(rule["match"], p.name, p.full):
                p.material = materials[rule["material"]]
                break
    print("render: built %d parts from %s v%s in %.0f s"
          % (len(parts), manifest.get("document"), manifest.get("version"), time.time() - started))

    # Which way the crown faces: from the middle of the band out to the eye's front piece.
    # Read from the manifest rather than the loaded parts, so a single view and --view all
    # agree on what azimuth 0 means.
    def box_centre(entry):
        lo, hi = entry["bbox_mm"]
        return Vector([(lo[i] + hi[i]) / 2.0 for i in range(3)])
    band = [box_centre(e) for e in manifest["parts"].values() if e["top"] == "EEG Headband v1" and e["visible"]]
    eye = [box_centre(e) for e in manifest["parts"].values() if e["top"].startswith("eye_front")]
    front = Vector((0.0, -1.0, 0.0))
    if band and eye:
        front = eye[0] - sum(band, Vector()) / len(band)
        front.z = 0.0
        front = front.normalized() if front.length > 1e-6 else Vector((0.0, -1.0, 0.0))

    rig = Rig()
    for name in names:
        render_view(name, config["views"][name], parts, materials, rig, front, args, config)


main()
