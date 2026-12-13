"""Section the STEP at a few heights, dump outer/inner wires as polylines (part coordinates) to part_poly.json."""
import json, sys
from build123d import import_step, Plane, Axis, section
S = import_step('/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/straps/strap_cross_v2.step')
bb = S.bounding_box()
print('bbox', bb.min, bb.max)
out = {'bbox': [bb.min.X, bb.min.Y, bb.min.Z, bb.max.X, bb.max.Y, bb.max.Z], 'levels': {}}
for z in [bb.min.Z + 0.05, (bb.min.Z + bb.max.Z) / 2, bb.max.Z - 0.02, bb.max.Z - 0.3, bb.max.Z - 0.6, bb.max.Z - 1.0, bb.max.Z-1.5]:
    sec = section(S, Plane.XY.offset(z))
    polys = []
    for f in sec.faces():
        for w, kind in [(f.outer_wire(), 'outer')] + [(iw, 'inner') for iw in f.inner_wires()]:
            n = 1500 if kind == 'outer' else 300
            pts = [(w.position_at(k / n).X, w.position_at(k / n).Y) for k in range(n)]
            polys.append({'kind': kind, 'pts': pts})
    out['levels'][round(z - bb.max.Z, 3)] = polys
    print(z, [(p['kind'], len(p['pts'])) for p in polys])
json.dump(out, open('part_poly.json', 'w'))
