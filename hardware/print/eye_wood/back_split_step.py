"""STEP files for the split back. Usage: ~/.local/share/crown-cad/bin/python -I back_split_step.py   (after back_split.py)

- wood_back.step: a real B-rep built from back_split/wood_back.json: the profile prism, the lip, the layer below
  the crest (the master's 400 mm arc and the 1 in 3 ramp, as fusion_master.py draws them), the seat slot, and
  every hole as a true circle. CHECK_STL=<path> also writes a mesh of it, to compare with wood_back.stl.
- printed_back.step, pitch_seat.step: faceted (one planar face per triangle) from their meshes, which come from
  the master's v63 cover mesh; they are for printing and for looking at, not for CAM.
All in the eye's native frame, mm.
"""
import json, math, os
from build123d import (Box, Cylinder, Cone, Face, Line, Location, Plane, Polyline, ThreePointArc, Wire, export_step,
                       export_stl, extrude)
from OCP.StlAPI import StlAPI_Reader
from OCP.TopoDS import TopoDS_Shape
from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'back_split')
spec = json.load(open(os.path.join(D, 'wood_back.json')))
ZS = spec['z_split']


def faces_of(geo):
    """GeoJSON (Multi)Polygon -> build123d faces with holes."""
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
        wires = [Wire(Polyline(*[(x, y, 0) for x, y in r], close=True)) for r in clean]
        out.append(Face(wires[0], wires[1:]))
    return out


def prism(geo, z0, z1):
    s = None
    for f in faces_of(geo):
        e = extrude(f.moved(Location((0, 0, z0))), z1 - z0, dir=(0, 0, 1))
        s = e if s is None else s + e
    return s


prof = spec['profile']
wood = prism(prof, ZS, 0.0)
wood = wood.fuse(prism(spec['lip']['profile'], -0.5, spec['lip']['z'])).clean()   # overlapped, so the fuse is one solid

# below the crest, where the print would be thinner than print_min: material above the arc and above the ramp
a = spec['arc']
z_low = ZS - spec['print_min'] - 0.01
region = prism(spec['under_profile'], z_low, ZS + 0.5)   # the plate less the print's footprint (2D)
x0, k = spec['ramp']['x0'], spec['ramp']['slope']
zc = lambda x: a['cz'] + math.sqrt(a['r'] ** 2 - (x - a['cx']) ** 2)
z0, xa, xb, top = zc(x0), -40.0, 10.0, ZS + 0.6
# the master's back as one profile in xz, swept along y: the arc to x0, then the ramp. (The prism against a bare
# R400 cylinder comes out empty in OCCT; this small solid intersects cleanly.)
P = Plane.XZ
q = lambda u, v: P.from_local_coords((u, v))
xm = (xa + x0) / 2
back = Face(Wire([ThreePointArc(q(xa, zc(xa)), q(xm, zc(xm)), q(x0, z0)),
                  Line(q(x0, z0), q(xb, z0 - k * (xb - x0))), Line(q(xb, z0 - k * (xb - x0)), q(xb, top)),
                  Line(q(xb, top), q(xa, top)), Line(q(xa, top), q(xa, zc(xa)))]))
above_back = extrude(back.moved(Location((0, 60, 0))), 120, dir=(0, -1, 0))
under = region & above_back
wood = wood.fuse(under).clean()
assert len(wood.solids()) == 1, len(wood.solids())

s = spec['slot']
wood -= Box(s['x'][1] - s['x'][0], 2 * s['half_width'], 10).moved(
    Location(((s['x'][0] + s['x'][1]) / 2, 0, s['floor_z'] + 5)))
for h in spec['holes']:
    r = h['d'] / 2
    if h['from'] == 'top' and h.get('through'):
        wood -= Cylinder(r, 40).moved(Location((h['x'], h['y'], 0)))
        sink = h['csk_sink']
        d_top = h['csk_d']
        hc = (d_top - h['d']) / 2
        wood -= Cone(r, d_top / 2, hc, align=None).moved(Location((h['x'], h['y'], -sink - hc)))
        wood -= Cylinder(d_top / 2, 5, align=None).moved(Location((h['x'], h['y'], -sink)))
    elif h['from'] == 'top':
        zb = h['z_bottom']
        wood -= Cylinder(r, 5 - zb, align=None).moved(Location((h['x'], h['y'], zb)))
    else:
        zb = a['cz'] + math.sqrt(a['r'] ** 2 - (h['x'] - a['cx']) ** 2)
        wood -= Cylinder(r, h['depth'] + 2, align=None).moved(Location((h['x'], h['y'], zb - 2)))

export_step(wood, os.path.join(D, 'wood_back.step'))
print('wood_back.step: %d solid(s), %.2f cm3, valid %s, bounds %s' % (
    len(wood.solids()), wood.volume / 1000, wood.is_valid, wood.bounding_box()))
if os.environ.get('CHECK_STL'):        # a mesh of the B-rep, to compare with wood_back.stl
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


for n in ('printed_back', 'pitch_seat'):
    shells, vol = faceted_step(os.path.join(D, n + '.stl'), os.path.join(D, n + '.step'))
    print('%s.step: faceted, %d shell(s), %.3f cm3' % (n, shells, vol / 1000))
