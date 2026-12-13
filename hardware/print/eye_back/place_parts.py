"""Gather the parts for the eye-back plate into build/c2/print/parts in their print poses. Why: README.md.

    <python with trimesh> -I place_parts.py
"""
import os, shutil, numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); HW = os.path.dirname(os.path.dirname(HERE))
SPLIT = os.path.join(HW, 'cad/master/eye_back_split')
WOOD = os.path.join(HW, 'print/eye_wood/build/c2/print/parts')
OUT = os.path.join(HERE, 'build/c2/print/parts'); os.makedirs(OUT, exist_ok=True)

def pose(m, rots):
    m = m.copy()
    for ax, deg in rots:
        m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(deg), {'x': [1, 0, 0], 'y': [0, 1, 0]}[ax]))
    m.apply_translation(-m.bounds[0]); return m

# the master's split back, already in its print poses (cup rim down; the pitch seat as the split session posed it)
for n in ('eye_back_cup', 'eye_pitch_seat'):
    shutil.copyfile(os.path.join(SPLIT, 'print', n + '.stl'), os.path.join(OUT, n + '.stl'))
# the master's saddle and back plate (their meshes as the split session exported them, the eye's native frame)
#   saddle: top face (native +x) down: 778 mm2 flat, 515 mm2 overhanging, and pod_bias's notch (closed at the top)
#   opens upward. Front face down, as the master's README had it, now stands on the pocket's block alone (477 mm2)
#   with 1,854 mm2 of front face 2.35 mm over the bed. Bottom face down grew support up into an opening.
pose(trimesh.load(os.path.join(SPLIT, 'ref_saddle.stl')), [('y', 90)]).export(os.path.join(OUT, 'saddle.stl'))
#   back plate: rear face (countersunk side) down, 691 mm2 flat; its front is the R400 arc that seats on the oak plate
pose(trimesh.load(os.path.join(SPLIT, 'ref_back_plate.stl')), []).export(os.path.join(OUT, 'back_plate.stl'))
# the moving parts, from the oak-front plate (v3 parts; the core with v63's pitch end)
for n in ('core_pip', 'eyeball', 'eyeball_pin_1', 'eyeball_pin_2', 'eyeball_pin_3', 'eyeball_pin_4', 'upper_lid',
          'lower_lid', 'link_lower', 'link_upper', 'socket_lower', 'socket_upper', 'yaw_crank', 'yaw_rod'):
    shutil.copyfile(os.path.join(WOOD, n + '.stl'), os.path.join(OUT, n + '.stl'))
for n in sorted(os.listdir(OUT)):
    print('%-16s %s' % (n[:-4], trimesh.load(os.path.join(OUT, n)).extents.round(2).tolist()))
