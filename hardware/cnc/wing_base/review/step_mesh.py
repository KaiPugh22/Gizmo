# review: tessellate the two base-plate STEPs to npz (vertices, triangles) - independent of base_nc.py
import sys, numpy as np
from build123d import import_step
G='/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step/'
for side, fn in [('R', G+'base_frame.step'), ('L', G+'left/base_frame_L.step')]:
    s = import_step(fn)
    v, t = s.tessellate(0.005, 0.1)
    V = np.array([(p.X, p.Y, p.Z) for p in v]); T = np.array(t)
    bb = s.bounding_box()
    print(side, len(V), len(T), bb.min, bb.max, 'vol', s.volume)
    np.savez('mesh_%s.npz' % side, V=V, T=T)
