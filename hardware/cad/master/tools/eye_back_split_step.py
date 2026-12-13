"""STEP files for the split eye back. Usage: ~/.local/share/crown-cad/bin/python -I eye_back_split_step.py
(after eye_back_split.py; build123d)

- eye_back_wood.step: a real B-rep from ../eye_back_split/eye_back_split.json: the outline prism to the plate's
  flat back, the layer the plate keeps below it (the back plate's flat seat, then the master's 1-in-3 ramp), the
  lip, the three cut levels, the seat slot, and every hole as a true circle. For CAM and for Fusion.
- eye_back_cup.step, eye_pitch_seat.step: faceted (one face per triangle) from their meshes.
CHECK_STL=<path> also writes a mesh of the wood B-rep, to compare with eye_back_wood.stl.
"""
import json
import math
import os

from build123d import (Box, Cylinder, Cone, Face, Location, Plane, Polyline, Wire, export_step,
                       export_stl, extrude)
from OCP.StlAPI import StlAPI_Reader
from OCP.TopoDS import TopoDS_Shape, TopoDS
from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.normpath(os.path.join(HERE, '..', 'eye_back_split'))
spec = json.load(open(os.path.join(D, 'eye_back_split.json')))
ZW = spec['z_wood']


def faces_of(geo):
    polys = geo['coordinates'] if geo['type'] == 'MultiPolygon' else [geo['coordinates']]
    out = []
    for rings in polys:
        clean = []
        for r in rings:
            pts = [tuple(r[0])]
            for x, y in r[1:-1]:
                if math.hypot(x - pts[-1][0], y - pts[-1][1]) > 1e-3:
                    pts.append((x, y))
            if len(pts) >= 3:
                clean.append(pts)
        if clean:
            wires = [Wire(Polyline(*[(x, y, 0) for x, y in r], close=True)) for r in clean]
            out.append(Face(wires[0], wires[1:]))
    return out


def prism(geo, z0, z1):
    s = None
    for f in faces_of(geo):
        e = extrude(f.moved(Location((0, 0, z0))), z1 - z0, dir=(0, 0, 1))
        s = e if s is None else s.fuse(e)
    return s


a = spec['arc']
x0, k = spec['ramp']['x0'], spec['ramp']['slope']
zc = lambda x: a['cz'] + math.sqrt(a['r'] ** 2 - (x - a['cx']) ** 2)
z0, xa, xb, top = zc(x0), -40.0, 30.0, 5.0
P = Plane.XZ
q = lambda u, v: P.from_local_coords((u, v))
# the plate's seat is flat now (eye_backplate_alu.py): z_s out to x_s, a step down to the ramp, then the ramp
z_s, x_s = spec['plate_seat']['z'], spec['plate_seat']['x1']
outline_xz = [(xa, z_s), (x_s, z_s), (x_s, z0 - k * (x_s - x0)), (xb, z0 - k * (xb - x0)), (xb, top), (xa, top)]
back = Face(Wire(Polyline(*[q(u, v) for u, v in outline_xz], close=True)))
above_back = extrude(back.moved(Location((0, 60, 0))), 120, dir=(0, -1, 0))
# beyond xb the master's back is far below the plate: no limit there
above_back = above_back.fuse(Box(100, 120, 40).moved(Location((xb + 50 - 0.1, 0, 0))))

# the plate: solid from -11.5 up; below that, to its flat back at z_wood, except where the master's back (the flat
# seat, the ramp's start) or the cup's thin edge sets it. OCCT intersects the arc solid cleanly only with small prisms, so
# the part that meets it (x < 5) is done alone.
wood = prism(spec['outline'], -11.5, 0.0)
wood = wood.fuse(prism(spec['lip']['profile'], -0.5, spec['lip']['z']))
# (the two halves are cut in eye_back_split.py: a prism that is itself a boolean result does not meet the arc)
wood = wood.fuse(prism(spec['outline_far'], ZW, -11.0))
lower = prism(spec['outline_near'], ZW - spec['cup_min'] - 0.01, -11.0)
under_far = prism(spec['under_profile'], ZW - spec['cup_min'] - 0.01, ZW + 0.5)
# out in the side wings (|y| > 26) the master's back is the skirt's edge (back_skirt.json), shallower than the ramp
prof = json.load(open(os.path.normpath(os.path.join(HERE, '..', 'back_skirt.json'))))['profile_xz']
side = [(-40.0, prof[0][1])] + [tuple(p) for p in prof] + [(prof[-1][0], top), (-40.0, top)]
side_f = Face(Wire(Polyline(*[q(u, v) for u, v in side], close=True)))
wings = None
for y0 in (26.0, -60.0):
    w = extrude(side_f.moved(Location((0, y0 + 34.0, 0))), 34.0, dir=(0, -1, 0))
    wings = w if wings is None else wings.fuse(w)
bound = wings.fuse(Box(200, 52, 80).moved(Location((0, 0, 0))))
lower = lower & above_back & bound
wood = wood.fuse(lower)
if under_far is not None:
    wood = wood.fuse(under_far & above_back & bound)
for c in spec['cuts']:
    zt = -60.0 if c['to_z'] == 'through' else c['to_z']
    cut = prism(c['profile'], zt, 5.0)          # already run 0.6 past the outline
    if cut is not None:
        wood = wood - cut
s = spec['slot']
wood -= Box(s['x'][1] - s['x'][0], 2 * s['half_width'], 10).moved(Location(((s['x'][0] + s['x'][1]) / 2, 0, s['floor_z'] + 5)))
for h in spec['holes']:
    r = h['d'] / 2
    if h['from'] == 'top' and h.get('through'):
        wood -= Cylinder(r, 60).moved(Location((h['x'], h['y'], 0)))
        rh = h['csk_d'] / 2
        wood -= Cone(r, rh, rh - r, align=None).moved(Location((h['x'], h['y'], -h['csk_sink'] - (rh - r))))
        wood -= Cylinder(h.get('cb_r', rh), 6, align=None).moved(Location((h['x'], h['y'], -h['csk_sink'])))
        if h.get('lip_clear_r'):
            wood -= Cylinder(h['lip_clear_r'], 6, align=None).moved(Location((h['x'], h['y'], 0.0)))
    elif h['from'] == 'top':
        wood -= Cylinder(r, 6 - h['z_bottom'], align=None).moved(Location((h['x'], h['y'], h['z_bottom'])))
    else:
        zb = h['z_face']
        wood -= Cylinder(r, h['depth'] + 2, align=None).moved(Location((h['x'], h['y'], zb - 2)))
wood = wood.clean()
export_step(wood, os.path.join(D, 'eye_back_wood.step'))
print('eye_back_wood.step: %d solid(s), %.2f cm3, valid %s' % (len(wood.solids()), wood.volume / 1000, wood.is_valid))
if os.environ.get('CHECK_STL'):
    export_stl(wood, os.environ['CHECK_STL'], tolerance=0.01, angular_tolerance=0.1)


def faceted_step(stl, step):
    sh = TopoDS_Shape()
    StlAPI_Reader().Read(sh, stl)
    sew = BRepBuilderAPI_Sewing(1e-4)
    sew.Add(sh)
    sew.Perform()
    exp = TopExp_Explorer(sew.SewedShape(), TopAbs_SHELL)
    ms = BRepBuilderAPI_MakeSolid()
    n = 0
    while exp.More():
        ms.Add(TopoDS.Shell(exp.Current()))
        exp.Next(); n += 1
    solid = ms.Solid()
    w = STEPControl_Writer()
    w.Transfer(solid, STEPControl_AsIs)
    w.Write(step)
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid, p)
    return n, abs(p.Mass())


for n in ('eye_back_cup', 'eye_pitch_seat'):
    try:
        shells, vol = faceted_step(os.path.join(D, n + '.stl'), os.path.join(D, n + '.step'))
        print('%s.step: faceted, %d shell(s), %.3f cm3' % (n, shells, vol / 1000))
    except Exception as exc:      # OCCT's STL reader refuses a mesh with touching edges: the STL is the part then
        print('%s.step: not written (%s); use %s.stl' % (n, exc, n))
