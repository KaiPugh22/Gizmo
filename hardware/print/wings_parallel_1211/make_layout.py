"""(wings_parallel_1211: copied from ../rack_1211; one plate of the parts the "parallel to the eye" redesign changed,
with the 2026-12-10 precision plate's settings for them.)
Layout and per-part settings for the wing plate (2026-12-09; one plate since the base went metal, 2026-12-10). Reads the posed parts in build/c2/print/parts
(place_parts.py), writes layout_precision.json and layout_frames.json for build_plate_blockers.py, and checks spacing.
Why this split and these settings: README.md.        ~/.local/share/crown-gaze-venv/bin/python -I make_layout.py
"""
import json, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'build/c2/print/parts')
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
ORCA_BRIM = 5.0            # Orca's own outer brim, on parts whose first layer has no slot or notch for it to fill
# the carriage, pinions, leaves, pad plates and shims carry a modelled hull brim in the STL (place_parts.py)

NO_PAD = {'tree_support_auto_brim': '0', 'tree_support_brim_width': '0', 'support_object_first_layer_gap': '1.2'}
TREE = {'enable_support': '1', 'support_type': 'tree(auto)'}
STRONG = {'wall_loops': '4', 'sparse_infill_density': '40%', 'sparse_infill_pattern': 'gyroid'}   # the load path
NONE = {'enable_support': '0'}
ORCA = {'brim_type': 'outer_only', 'brim_width': '5'}
HULL = {'brim_type': 'no_brim'}

# box corners (x, y) INCLUDING the brim; the part's own position is derived below
PLATES = {
    'parallel': dict(
        title='Wings 2026-12-11 parallel to the eye, the reshaped swing gears, both wings: 2 sectors (23T), 2 pinions (25T), and the printed lower base layers (0.12 mm)',
        boxes={'sector': (0, 0), 'sector_L': (48, 0), 'pinion24': (0, 53), 'pinion24_L': (41, 53),
               'base_lower_print': (96, 0), 'base_lower_print_L': (96, 52)},
        # as on the precision plate (../wings_1209): the sector on its underside, no supports, the strong settings
        ovr={'sector': dict(HULL, **NONE, **STRONG), 'sector_L': dict(HULL, **NONE, **STRONG),
             'pinion24': dict(HULL, **NONE), 'pinion24_L': dict(HULL, **NONE),
             # Kai's printed lower base layer (2026-12-11): solid, as asked
             **{k: dict(ORCA, **NONE, wall_loops='4', sparse_infill_density='100%', sparse_infill_pattern='rectilinear')
                for k in ('base_lower_print', 'base_lower_print_L')}}),
}


def extents(n):
    b = open(os.path.join(PARTS, n + '.stl'), 'rb').read(); k = int.from_bytes(b[80:84], 'little')
    v = np.frombuffer(b, dt, count=k, offset=84)['v'].reshape(-1, 3)
    return np.ptp(v, 0)


for plate, P in PLATES.items():
    pos, box = {}, {}
    for n, (bx, by) in P['boxes'].items():
        e = extents(n); g = ORCA_BRIM if P['ovr'][n].get('brim_type') == 'outer_only' else 0.0
        pos[n] = [bx + g, by + g]
        box[n] = (bx, by, bx + e[0] + 2 * g, by + e[1] + 2 * g)
    bad, ks = [], list(box)
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            A, B = box[a], box[b]
            gap = max(B[0] - A[2], A[0] - B[2], B[1] - A[3], A[1] - B[3])
            if gap < 3.0:
                bad.append((a, b, round(gap, 1)))
    xs = [v for b in box.values() for v in (b[0], b[2])]; ys = [v for b in box.values() for v in (b[1], b[3])]
    W, H = max(xs) - min(xs), max(ys) - min(ys)
    print('%-9s %2d parts, %.1f x %.1f mm with brims (bed 256, edge margin %.1f / %.1f); brims closer than 3 mm: %s'
          % (plate, len(box), W, H, (256 - W) / 2, (256 - H) / 2, bad or 'none'))
    assert not bad and W < 248 and H < 248
    json.dump({'POS': pos, 'OVR': P['ovr'], 'title': P['title'], **({'BLOCKERS': P['blockers']} if 'blockers' in P else {})},
              open(os.path.join(HERE, 'layout_%s.json' % plate), 'w'), indent=1)
