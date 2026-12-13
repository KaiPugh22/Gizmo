"""PLA test prints of the eye parts Kai will machine: the oak front as cut and the master's oak motor plate.
Why and how: README.md.     <python with trimesh> -I place_parts.py
"""
import os, numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); HW = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, 'build/c2/print/parts'); os.makedirs(OUT, exist_ok=True)
SRC = {
    # the front as the Z1 cuts it (cnc/block1/front2), put in the eye's native frame by its six screw holes
    'oak_front': os.path.join(HW, 'print/eye_wood/build/oak_front_native.stl'),
    # the master's oak motor plate (cad/master/docs/eye-back-split.md)
    'oak_motor_plate': os.path.join(HW, 'cad/master/eye_back_split/eye_back_wood.stl'),
}
for n, p in SRC.items():
    m = trimesh.load(p)
    # both lie with native z-min down: the front on its split face (the cavities open at the bed, the visible face on
    # top), the plate on its back (its pockets, cut from the face, open upward)
    m.apply_translation(-m.bounds[0])
    m.export(os.path.join(OUT, n + '.stl'))
    print('%-16s %s  %.1f cm3  from %s' % (n, m.extents.round(2).tolist(), m.volume / 1000, os.path.relpath(p, HW)))
