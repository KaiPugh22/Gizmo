# Independent STEP reader: sections each top at several heights, writes polygons (part's own frame) to steps.json
import json, sys
from build123d import import_step, Plane, Location
G = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step/'
files = {'R': G + 'base_plate_top3.step', 'L': G + 'left/base_plate_top3_L.step',
         'R_mid': G + 'base_plate_mid2.step', 'L_mid': G + 'left/base_plate_mid2_L.step',
         'R_bot': G + 'base_plate_bot2.step', 'L_bot': G + 'left/base_plate_bot2_L.step'}
def pts(w):
    out = []
    for e in w.edges():
        n = max(4, int(e.length / 0.05))
        out += [tuple(e.position_at(i / n))[:2] for i in range(n)]
    return out
res = {}
for k, f in files.items():
    s = import_step(f)
    bb = s.bounding_box()
    T = bb.max.Z
    lv = {}
    for z in ([2.95, 2.5, 2.0, 1.5, 0.5, 0.05] if 'mid' not in k and 'bot' not in k else [1.95, 1.0, 0.05]):
        from build123d import Box, Pos
        sec = s & (Pos(0, 0, z) * Box(1000, 1000, 1e-3))
        sec = sec.faces().filter_by_position("Z", z - 1e-3, z) if False else [f_ for f_ in sec.faces() if abs(f_.normal_at().Z) > 0.99 and f_.center().Z < z]
        lv[str(z)] = [dict(outer=pts(f_.outer_wire()), inner=[pts(w) for w in f_.inner_wires()]) for f_ in sec]
    res[k] = dict(T=T, bbmin=tuple(bb.min), bbmax=tuple(bb.max), levels=lv)
    print(k, bb.min, bb.max, {z: len(v) for z, v in lv.items()})
json.dump(res, open('steps.json', 'w'))
