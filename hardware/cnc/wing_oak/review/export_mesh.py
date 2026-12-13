"""Review: tessellate each wing oak STEP (own code, not the builder's) into triangles in the STEP's own frame."""
import sys, os, numpy as np
from build123d import import_step
W = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mesh')
os.makedirs(OUT, exist_ok=True)
for name, path in [('block_R', W+'/block.step'), ('block_L', W+'/left/block_L.step'),
                   ('cap_servo_R', W+'/cap_servo.step'), ('cap_servo_L', W+'/left/cap_servo_L.step')]:
    s = import_step(path)
    bb = s.bounding_box()
    vs, tris = [], []
    for f in s.faces():
        v, t = f.tessellate(0.005, 1.0)
        base = len(vs)
        vs += [(p.X, p.Y, p.Z) for p in v]
        tris += [(a+base, b+base, c+base) for a, b, c in t]
    V = np.array(vs); T = np.array(tris)
    np.savez(os.path.join(OUT, name+'.npz'), v=V, t=T)
    print(name, 'bbox', [round(x,3) for x in (bb.min.X, bb.min.Y, bb.min.Z, bb.max.X, bb.max.Y, bb.max.Z)], 'tris', len(T), 'vol', round(s.volume,1))
