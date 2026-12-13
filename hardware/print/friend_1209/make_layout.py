"""The friend's plate of 2026-12-09: one of each of his three parts, nothing else.
Parts are the posed STLs from ../mixed_1209/build (its place_parts.py). Writes layout_friend.json; checks spacing."""
import json, os, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'build/c2/print/parts')
# Kai, 2026-12-09: "instead of printing 2 of them, do 1 of each of them ... make sure that the first one's upright"
POS = {'joystick_base': (5, 5), 'mpu_mount': (62, 5), 'gyro_mount': (62, 32)}
BRIM = {'joystick_base': '5', 'mpu_mount': '5', 'gyro_mount': '5'}   # brims back on: the A1's bed adhesion
TREE = {'enable_support': '1', 'support_type': 'tree(auto)'}
OVR = {}
for n in POS:
    o = {'brim_type': 'outer_only', 'brim_width': BRIM[n]}
    if n == 'joystick_base':
        o['enable_support'] = '0'                       # with supports, a branch grew up one of its holes
    else:                                               # gyro upright (tree under the top plate), MPU on its side
        o.update(**TREE, wall_loops='3', sparse_infill_density='20%', sparse_infill_pattern='gyroid')
    OVR[n] = o
box = {}
for n, (x, y) in POS.items():
    e = trimesh.load(os.path.join(PARTS, n + '.stl'), process=False).extents
    g = float(BRIM[n])
    box[n] = (x - g, y - g, x + e[0] + g, y + e[1] + g)
bad = []
ks = list(box)
for i, a in enumerate(ks):
    for b in ks[i + 1:]:
        A, B = box[a], box[b]
        g = max(B[0] - A[2], A[0] - B[2], B[1] - A[3], A[1] - B[3])
        if g < 3.0:
            bad.append((a, b, round(g, 1)))
xs = [v for b in box.values() for v in (b[0], b[2])]; ys = [v for b in box.values() for v in (b[1], b[3])]
print('overall %.1f x %.1f mm with brims; brims closer than 3 mm: %s' % (max(xs) - min(xs), max(ys) - min(ys), bad or 'none'))
json.dump({'POS': {k: list(v) for k, v in POS.items()}, 'OVR': OVR,
           'title': "Friend's parts 2026-12-09: gyro mount (upright), MPU6050 mount, joystick base, one each, 5 mm brims"},
          open(os.path.join(HERE, 'layout_friend.json'), 'w'), indent=1)
