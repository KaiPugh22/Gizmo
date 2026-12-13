"""Overnight plate, 2026-12-10: the long band (third under-eye set), the master v20 saddle, and the yellow cradle.
Why these three: README.md. Writes layout_overnight.json for build_plate_blockers.py; checks brim spacing."""
import json, os, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'build/c2/print/parts')
POS = {'band_v3_long': (17, 17), 'saddle': (202, 12), 'cradle_yellow': (201, 128)}
BRIM = {'band_v3_long': '12', 'saddle': '5', 'cradle_yellow': '5'}   # band keeps its 12 mm (tall, thin, on edge)
# saddle band-bolt-hole blockers, as on crown_bits_1209 (the v20 saddle keeps the old pose and holes: README.md)
BLOCKERS = {'saddle': [[15.5, 23.5, 28.5, 33.6, 8.4, 15.0], [15.5, 23.5, 61.4, 66.6, 8.4, 15.0]]}
NO_PAD = {'tree_support_auto_brim': '0', 'tree_support_brim_width': '0', 'support_object_first_layer_gap': '1.2'}
TREE = {'enable_support': '1', 'support_type': 'tree(auto)'}
OVR = {
    # the band's own process keys (../../cad/headband/print/profiles/a1_process_band_tree.json) that differ from the
    # 0.12 eye profile and matter here; the plate runs at 0.12 so all three share one slice
    'band_v3_long': dict(brim_type='outer_only', brim_width='12', brim_object_gap='0', **TREE,
                         support_on_build_plate_only='0', support_threshold_angle='30', support_object_xy_distance='0.35',
                         wall_loops='5', top_shell_thickness='1.0', sparse_infill_density='15%',
                         sparse_infill_pattern='crosshatch', seam_position='aligned'),
    'saddle': dict(brim_type='outer_only', brim_width='5', **TREE, **NO_PAD, wall_loops='4',
                   sparse_infill_density='40%', sparse_infill_pattern='gyroid'),
    'cradle_yellow': dict(brim_type='outer_only', brim_width='5', **TREE, **NO_PAD, wall_loops='3',
                          support_object_xy_distance='0.5'),
}
box = {}
for n, (x, y) in POS.items():
    e = trimesh.load(os.path.join(PARTS, n + '.stl'), process=False).extents
    g = float(BRIM[n]); box[n] = (x - g, y - g, x + e[0] + g, y + e[1] + g)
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
           'title': 'Overnight 2026-12-10: long band (third under-eye set), master v20 saddle, yellow stone cradle'},
          open(os.path.join(HERE, 'layout_overnight.json'), 'w'), indent=1)
