"""Write layout_mixed.json: positions (min corners) and per-part settings. Checks spacing before writing."""
import json, os, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'build/c2/print/parts')
POS = {
    'joystick_base': (5, 5), 'mpu_mount_1': (5, 147), 'mpu_mount_2': (5, 178),
    'pendant_back': (62, 5), 'saddle': (62, 124), 'pitch_seat': (96, 124), 'pitch_seat_2': (96, 142),
    'gimbal': (118, 5), 'cradle_green': (118, 62), 'cradle_yellow': (152, 62), 'cradle_gray': (118, 104), 'cradle_pink': (152, 104),
    'led_cap_1': (118, 146), 'led_cap_2': (152, 146), 'led_cap_3': (118, 180), 'led_cap_4': (152, 180),
    'gyro_mount_1': (205, 8), 'gyro_mount_2': (205, 44), 'gimbal_spare': (205, 78),
}
FRIEND = {'joystick_base', 'mpu_mount_1', 'mpu_mount_2', 'gyro_mount_1', 'gyro_mount_2'}
BRIM = 5.0
TREE = {'enable_support': '1', 'support_type': 'tree(auto)'}
NB = {'brim_type': 'no_brim'}
FB = {'brim_type': 'outer_only', 'brim_width': '5'}
OVR = {}
for n in POS:
    o = dict(FB if n in FRIEND else NB)
    if n in ('gimbal', 'gimbal_spare', 'pendant_back', 'joystick_base') or n.startswith('led_cap'):
        o['enable_support'] = '0'
    elif n.startswith('pitch_seat'):
        o.update(TREE, support_critical_regions_only='1', wall_loops='3')
    elif n == 'saddle':
        o.update(TREE, wall_loops='4', sparse_infill_density='40%', sparse_infill_pattern='gyroid')
    elif n.startswith('cradle'):
        o.update(TREE, wall_loops='3')
    else:                               # the friend's parts
        o.update(TREE, wall_loops='3', sparse_infill_density='20%', sparse_infill_pattern='gyroid')
    OVR[n] = o
# spacing check: boxes grown by the brim on the friend's parts, at least 8 mm apart
box = {}
for n, (x, y) in POS.items():
    e = trimesh.load(os.path.join(PARTS, n + '.stl'), process=False).extents
    g = BRIM if n in FRIEND else 0.0
    box[n] = (x - g, y - g, x + e[0] + g, y + e[1] + g)
bad = []
names = list(box)
for i, a in enumerate(names):
    for b in names[i + 1:]:
        A, B = box[a], box[b]
        dx = max(B[0] - A[2], A[0] - B[2]); dy = max(B[1] - A[3], A[1] - B[3])
        gap = max(dx, dy)
        if gap < 8.0:
            bad.append((a, b, round(gap, 1)))
xs = [v for b in box.values() for v in (b[0], b[2])]; ys = [v for b in box.values() for v in (b[1], b[3])]
print('overall %.1f x %.1f mm (bed 256)' % (max(xs) - min(xs), max(ys) - min(ys)))
print('pairs closer than 8 mm:', bad or 'none')
json.dump({'POS': {k: list(v) for k, v in POS.items()}, 'OVR': OVR,
           'title': 'Crown mixed PLA plate 2026-12-09: gimbal + spare, 2 pitch seats, saddle, stone cradles, LED caps, pendant back; friend gyro, MPU, joystick (brim on his parts only)'},
          open(os.path.join(HERE, 'layout_mixed.json'), 'w'), indent=1)
