"""The second plate of 2026-12-09: Kai's own parts, no friend's parts, no gimbal (that has its own plate).
Parts come from ../mixed_1209/build (posed there by its place_parts.py). Writes layout_bits.json; checks spacing."""
import json, os, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'build/c2/print/parts')
POS = {'pendant_back': (0, 0), 'saddle': (58, 0),
       'cradle_green': (94, 0), 'cradle_yellow': (128, 0), 'cradle_gray': (94, 42), 'cradle_pink': (128, 42),
       'led_cap_1': (94, 84), 'led_cap_2': (128, 84), 'led_cap_3': (164, 0), 'led_cap_4': (164, 34),
       'pitch_seat': (166, 70), 'pitch_seat_2': (166, 88),
       'eyeball_pin_1': (184, 70), 'eyeball_pin_2': (184, 82), 'eyeball_pin_3': (184, 94), 'eyeball_pin_4': (184, 106)}
# support blockers, in each part's own posed coordinates: the saddle's two band-bolt holes and their countersinks
# lie horizontal in its top-down pose, and tree branches grew through them (independent check, 2026-12-09)
BLOCKERS = {'saddle': [[15.5, 23.5, 28.5, 33.6, 8.4, 15.0], [15.5, 23.5, 61.4, 66.6, 8.4, 15.0]]}
# no tree-support base pad round a part: the global tree_support_auto_brim ringed each cradle's spigot 0.2 mm off
NO_PAD = {'tree_support_auto_brim': '0', 'tree_support_brim_width': '0', 'support_object_first_layer_gap': '1.2'}
TREE = {'enable_support': '1', 'support_type': 'tree(auto)'}
OVR = {}
for n in POS:
    o = {'brim_type': 'no_brim'}
    if n == 'pendant_back' or n.startswith(('led_cap', 'eyeball_pin')):
        o['enable_support'] = '0'
    elif n.startswith('pitch_seat'):
        o.update(**TREE, **NO_PAD, support_critical_regions_only='1', wall_loops='3')
    elif n == 'saddle':
        o.update(**TREE, **NO_PAD, wall_loops='4', sparse_infill_density='40%', sparse_infill_pattern='gyroid')
    else:                                                # the cradles: keep support clear of the spigot
        o.update(**TREE, **NO_PAD, wall_loops='3', support_object_xy_distance='0.5')
    OVR[n] = o
box = {}
for n, (x, y) in POS.items():
    e = trimesh.load(os.path.join(PARTS, n + '.stl'), process=False).extents
    box[n] = (x, y, x + e[0], y + e[1])
bad = []
ks = list(box)
for i, a in enumerate(ks):
    for b in ks[i + 1:]:
        A, B = box[a], box[b]
        g = max(B[0] - A[2], A[0] - B[2], B[1] - A[3], A[1] - B[3])
        if g < 8.0:
            bad.append((a, b, round(g, 1)))
xs = [v for b in box.values() for v in (b[0], b[2])]; ys = [v for b in box.values() for v in (b[1], b[3])]
print('overall %.1f x %.1f mm; pairs closer than 8 mm: %s' % (max(xs) - min(xs), max(ys) - min(ys), bad or 'none'))
json.dump({'POS': {k: list(v) for k, v in POS.items()}, 'OVR': OVR, 'BLOCKERS': BLOCKERS,
           'title': "Crown bits 2026-12-09: pendant back (milled shell), 4 stone cradles + 4 LED caps, 2 pitch seats, saddle, 4 eyeball pins (no brims)"},
          open(os.path.join(HERE, 'layout_bits.json'), 'w'), indent=1)
