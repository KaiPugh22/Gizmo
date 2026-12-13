"""Review: section the mount STEPs at several heights and save the section loops (2.5D check)."""
import json, math, numpy as np
from build123d import import_step, Plane, Axis, Box, Location
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepTools import BRepTools_WireExplorer
from OCP.TopAbs import TopAbs_REVERSED
W = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step/'

def wire_pts(w, step=0.01):
    pts = []
    ex = BRepTools_WireExplorer(w.wrapped)
    while ex.More():
        e = ex.Current(); c = BRepAdaptor_Curve(e)
        a, b = c.FirstParameter(), c.LastParameter()
        L = max(1e-9, abs(b - a))
        # sample by parameter; length estimate via points
        n = 400
        ts = np.linspace(a, b, n)
        P = np.array([[c.Value(t).X(), c.Value(t).Y()] for t in ts])
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
        n = max(2, int(math.ceil(seg / step)) + 1)
        ts = np.linspace(a, b, n)
        P = np.array([[c.Value(t).X(), c.Value(t).Y()] for t in ts])
        if e.Orientation() == TopAbs_REVERSED: P = P[::-1]
        pts.append(P[:-1])
        ex.Next()
    return np.vstack(pts)

out = {}
for name, p in [('R', W + 'mount.step'), ('L', W + 'left/mount_L.step')]:
    s = import_step(p)
    bb = s.bounding_box()
    print(name, 'bbox', [round(v, 4) for v in (bb.min.X, bb.min.Y, bb.min.Z, bb.max.X, bb.max.Y, bb.max.Z)], 'vol', round(s.volume, 3), 'nsolids', len(s.solids()))
    out[name] = {}
    for z in [0.05, 1.0, 1.95, 2.05, 4.0, 6.0, 8.0, 9.95]:
        sec = s & Box(200, 200, 0.01).locate(Location((bb.center().X, bb.center().Y, z)))
        top = [f for f in sec.faces() if f.normal_at().Z > 0.9 and abs(f.center().Z - (z + 0.005)) < 1e-3]
        loops = []
        for f in top:
            loops.append(dict(outer=wire_pts(f.outer_wire()).tolist(), inner=[wire_pts(w).tolist() for w in f.inner_wires()], area=f.area))
        out[name][str(z)] = loops
        print('  z', z, 'faces', len(top), 'area', round(sum(l['area'] for l in loops), 4), 'holes', [len(l['inner']) for l in loops])
json.dump(out, open('/private/tmp/claude-501/s/983004606397/scratchpad/sections.json', 'w'))
