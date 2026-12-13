"""Layouts and per-part settings for the two wing plates (2026-12-09). Reads the posed parts in build/c2/print/parts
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
    'precision': dict(
        title='Wings 2026-12-09, precision parts, both wings: 2 carriages, 2 sectors, 2+2 pinions, 2 spacer sets (0.12 mm)',
        boxes={'sector': (0, 0), 'sector_L': (40, 0), 'carriage': (80, 0), 'carriage_L': (111, 0),
               'pinion16': (80, 38), 'pinion16_L': (112, 38),
               'pinion24': (0, 61), 'pinion24_L': (40, 61), 'spacers': (80, 70), 'spacers_2': (80, 93)},
        ovr={'sector': dict(ORCA, **TREE, **NO_PAD, **STRONG), 'sector_L': dict(ORCA, **TREE, **NO_PAD, **STRONG),
             'carriage': dict(HULL, **NONE), 'carriage_L': dict(HULL, **NONE),
             'pinion16': dict(HULL, **NONE), 'pinion16_L': dict(HULL, **NONE),
             'pinion24': dict(HULL, **NONE), 'pinion24_L': dict(HULL, **NONE),
             'spacers': dict(ORCA, **NONE), 'spacers_2': dict(ORCA, **NONE)},
        # support blockers over the flange's two M3 insert holes, which lie horizontal in this pose: tree branches grew
        # into them from the flange's end (README.md, "Precision plate")
        blockers={'sector': [[7.0, 12.5, 33.0, 48.0, 0.0, 12.6], [19.0, 24.5, 33.0, 48.0, 0.0, 12.6]],
                  'sector_L': [[1.5, 7.0, 33.0, 48.0, 0.0, 12.6], [13.5, 19.0, 33.0, 48.0, 0.0, 12.6]]}),
    'frames': dict(
        title='Wings 2026-12-09, frames, both wings: 2 base frames, 2 pad plates, 2 leaves, 4 assembly shims (0.20 mm)',
        boxes={'base_frame': (0, 0), 'base_frame_L': (66, 0), 'leaf': (132, 0), 'leaf_L': (132, 30),
               'pad_plate': (132, 60), 'pad_plate_L': (169.5, 60),
               'assembly_shim_1': (0, 53), 'assembly_shim_2': (30, 53),
               'assembly_shim_3': (0, 77), 'assembly_shim_4': (30, 77)},
        ovr={'base_frame': dict(ORCA, **TREE, **NO_PAD, **STRONG), 'base_frame_L': dict(ORCA, **TREE, **NO_PAD, **STRONG),
             'leaf': dict(HULL, **NONE, **STRONG), 'leaf_L': dict(HULL, **NONE, **STRONG),
             'pad_plate': dict(HULL, **NONE, **STRONG), 'pad_plate_L': dict(HULL, **NONE, **STRONG),
             **{'assembly_shim_%d' % i: dict(HULL, **NONE) for i in range(1, 5)}},
        # support blockers, [x0, x1, y0, y1, z0, z1] in each part's posed coordinates (README.md, "Frames plate"):
        #  1. the servo pocket under the block and the bump bore through it, up to the block's top (z 6.95): the
        #     pocket's ceiling bridges instead of filling with support;
        #  2. the tab-screw hole by the block's front edge: a 6 mm2 sliver at z 5.5 drew a column up the 2.2 hole;
        #  3. (right frame only) the column above the bore, so the fin head's tip right over it asks for no support.
        blockers={'base_frame': [[10.6, 27.2, 7.1, 32.8, 0.0, 7.2], [18.3, 23.1, 3.7, 8.5, 0.0, 7.2],
                                 [10.6, 27.2, 18.8, 32.8, 7.2, 33.0]],
                  'base_frame_L': [[24.6, 41.2, 26.1, 51.8, 0.0, 7.2], [28.7, 33.5, 22.7, 27.5, 0.0, 7.2]]}),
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
