"""Dense outlines and holes of both rack STEPs, in the STEP frame, to step_outlines.npz. Independent of the builder's code."""
import numpy as np
from build123d import import_step
out = {}
for key, fn in [('R', '/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step/rack_plate.step'),
                ('L', '/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step/left/rack_plate_L.step')]:
    s = import_step(fn)
    top = [f for f in s.faces() if f.normal_at().Z > 0.99][0]
    pts = []
    for e in top.outer_wire().edges():
        n = max(2, int(e.length / 0.005))
        pts += [(e.position_at(k / n).X, e.position_at(k / n).Y) for k in range(n)]
    # order: Wire edges are in order already in build123d; verify continuity
    P = np.array(pts)
    out[key + '_outline'] = P
    out[key + '_holes'] = np.array([(w.edges()[0].arc_center.X, w.edges()[0].arc_center.Y, w.edges()[0].radius) for w in top.inner_wires()])
np.savez('step_outlines.npz', **out)
for k, v in out.items():
    print(k, v.shape, v.min(0), v.max(0))
