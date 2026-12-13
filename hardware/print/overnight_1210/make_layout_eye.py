"""Eye-only plate, 2026-12-10: the overnight plate without the headband (master v20 saddle + yellow cradle).
Writes layout_eye.json for build_plate_blockers.py; checks brim spacing. Needs numpy only."""
import json, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'build/c2/print/parts')
POS = {'saddle': (0, 0), 'cradle_yellow': (43, 33)}
BRIM = {'saddle': '5', 'cradle_yellow': '5'}
# saddle band-bolt-hole blockers, as on crown_bits_1209 (the v20 saddle keeps the old pose and holes: README.md)
BLOCKERS = {'saddle': [[15.5, 23.5, 28.5, 33.6, 8.4, 15.0], [15.5, 23.5, 61.4, 66.6, 8.4, 15.0]]}
NO_PAD = {'tree_support_auto_brim': '0', 'tree_support_brim_width': '0', 'support_object_first_layer_gap': '1.2'}
TREE = {'enable_support': '1', 'support_type': 'tree(auto)'}
OVR = {
    'saddle': dict(brim_type='outer_only', brim_width='5', **TREE, **NO_PAD, wall_loops='4',
                   sparse_infill_density='40%', sparse_infill_pattern='gyroid'),
    'cradle_yellow': dict(brim_type='outer_only', brim_width='5', **TREE, **NO_PAD, wall_loops='3',
                          support_object_xy_distance='0.5'),
}
def extents(n):
    b = open(os.path.join(PARTS, n + '.stl'), 'rb').read()
    dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    v = np.frombuffer(b, dt, count=int.from_bytes(b[80:84], 'little'), offset=84)['v'].reshape(-1, 3)
    return np.ptp(v, axis=0)
box = {}
for n, (x, y) in POS.items():
    e = extents(n)
    g = float(BRIM[n]); box[n] = (x - g, y - g, x + float(e[0]) + g, y + float(e[1]) + g)
bad = []
ks = list(box)
for i, a in enumerate(ks):
    for b in ks[i + 1:]:
        A, B = box[a], box[b]
        g = max(B[0] - A[2], A[0] - B[2], B[1] - A[3], A[1] - B[3])
        if g < 3.0: bad.append((a, b, round(g, 1)))
xs = [v for b in box.values() for v in (b[0], b[2])]; ys = [v for b in box.values() for v in (b[1], b[3])]
w, h = max(xs) - min(xs), max(ys) - min(ys)
print('overall %.1f x %.1f mm with brims; brims closer than 3 mm: %s' % (w, h, bad or 'none'))
assert not bad and w < 250 and h < 250
json.dump({'POS': {k: list(v) for k, v in POS.items()}, 'OVR': OVR, 'BLOCKERS': BLOCKERS,
           'title': 'Eye only 2026-12-10: master v20 saddle, yellow stone cradle'},
          open(os.path.join(HERE, 'layout_eye.json'), 'w'), indent=1)
