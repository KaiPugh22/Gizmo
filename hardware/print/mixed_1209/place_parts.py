"""Gather the parts for the mixed PLA plate of 2026-12-09 into build/c2/print/parts, in their print poses.
Why each part and pose: README.md.     <python with trimesh> -I place_parts.py
"""
import os, sys, shutil, numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from objload import load_obj
HERE = os.path.dirname(os.path.abspath(__file__)); HW = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, 'build/c2/print/parts'); os.makedirs(OUT, exist_ok=True)

def rot(ax, d):
    return trimesh.transformations.rotation_matrix(np.radians(d), {'x': [1, 0, 0], 'y': [0, 1, 0], 'z': [0, 0, 1]}[ax])

def put(name, mesh, rots=()):
    m = mesh.copy()
    for ax, d in rots:
        m.apply_transform(rot(ax, d))
    m.apply_translation(-m.bounds[0])
    m.export(os.path.join(OUT, name + '.stl'))
    print('%-16s %s' % (name, m.extents.round(2).tolist()))

def copy(name, src):
    shutil.copyfile(src, os.path.join(OUT, name + '.stl'))
    print('%-16s %s  (as posed in %s)' % (name, trimesh.load(src, process=False).extents.round(2).tolist(), os.path.relpath(src, HW)))

# Kai's parts (no brim)
copy('gimbal', os.path.join(HW, 'print/eye_fix/build_master/c2/print/parts/core_pip.stl'))      # the master's GIMBAL_PRINT
copy('pitch_seat', os.path.join(HW, 'cad/master/eye_back_split/print/eye_pitch_seat.stl'))
copy('saddle', os.path.join(HW, 'print/eye_back/build/c2/print/parts/saddle.stl'))               # top face down
for c in ('green', 'gray', 'yellow', 'pink'):
    copy('cradle_' + c, os.path.join(HW, 'print/stones/stl/cradle_%s.stl' % c))
for i in range(4):
    copy('led_cap_%d' % (i + 1), os.path.join(HW, 'print/stones/stl/led_cap.stl'))
copy('pendant_back', os.path.join(HW, 'cad/pendant/stl/pendant_back_machinable.stl'))           # outer face down
for i in range(2):
    copy('pendant_bead_%d' % (i + 1), os.path.join(HW, 'cad/pendant/stl/pendant_bead.stl'))
copy('ear_cap_L', os.path.join(HW, 'cad/ear_cap/stl/ear_cap_left.stl'))
copy('ear_cap_R', os.path.join(HW, 'cad/ear_cap/stl/ear_cap_right.stl'))
# the friend's parts (brim), from his OBJ files in friend/
gyro = load_obj(os.path.join(HERE, 'friend/gyro mount.obj'))
mpu = load_obj(os.path.join(HERE, 'friend/MPU6050 2020 mount.obj'))
joy = load_obj(os.path.join(HERE, 'friend/Joystick base.obj'))
for i in range(2):
    put('gyro_mount_%d' % (i + 1), gyro)                 # tall and upright, as drawn (his ask)
    put('mpu_mount_%d' % (i + 1), mpu, [('x', 90)])      # on its side: the least support of the four poses tried
put('joystick_base', joy)                                # flat face down, as drawn
# spares: a second gimbal turned 90 deg about z to fit the right-hand column, and a second pitch seat
g = trimesh.load(os.path.join(OUT, 'gimbal.stl'), process=False)
put('gimbal_spare', g, [('z', 90)])
copy('pitch_seat_2', os.path.join(HW, 'cad/master/eye_back_split/print/eye_pitch_seat.stl'))
