"""Wing post spacers with more slide clearance (2026-12-14). Kai: the printed spacers are "very snug" in the cam plates'
6.4 guide slots, "hard to actually move"; "print the spacers with like better clearance, so I don't have to like actually
file them down." Same lengths and feet as wings.py's set; only the sliding diameter changes, SPACER_OD 6.15 -> OD_PRINT.
Writes posed STLs (foot down) into build/c2/print/parts and layout_spacers.json (SETS sets).

    ~/.local/share/crown-cad/bin/python -I make_spacers.py
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.join(HERE, '..', '..', 'cad', 'wings')
sys.path.insert(0, W); sys.path.insert(0, os.path.join(W, 'tools'))
import wings as Wg
from build123d import Location, export_stl

OD_PRINT = 6.05        # 5.90 (first try, superseded) let each plate rock about 2.5 deg: the posts are only 8 apart along the slide. 6.05 should print about 6.2-6.3, 0.05-0.1 a side in the 6.4 slot (README)
SETS = 3               # two wings and a spare set
Wg.SPACER_OD = OD_PRINT
hw = Wg.column_hardware()
parts = list(hw['pivot_spacers']) + [hw['pivot_top_spacer'], hw['rear_spacer']]
names = []
out = os.path.join(HERE, 'build', 'c2', 'print', 'parts')
for s in parts:
    s = s.moved(Location((-s.bounding_box().center().X, -s.bounding_box().center().Y, -s.bounding_box().min.Z)))
    bb = s.bounding_box()
    n = 'spacer_%s' % ('%.2f' % bb.size.Z).rstrip('0').rstrip('.').replace('.', '_')
    if n in names:
        n += 'b'
    names.append(n)
    export_stl(s, os.path.join(out, n + '.stl'), tolerance=0.01, angular_tolerance=0.1)
    print('%-14s length %.2f  OD %.2f  foot %s' % (n, bb.size.Z, OD_PRINT, 'yes' if bb.size.X > 8 else 'no'))
OVR = {'layer_height': '0.12', 'brim_type': 'outer_only', 'brim_width': '5', 'enable_support': '0',
       'wall_loops': '4', 'sparse_infill_density': '100%', 'sparse_infill_pattern': 'rectilinear'}
POS, ovr, pitch = {}, {}, 24.0
for k in range(SETS):
    for j, n in enumerate(names):
        key = '%s__%d' % (n, k + 1)
        POS[key] = [5.0 + j * pitch, 5.0 + k * pitch]
        ovr[key] = OVR
json.dump({'title': 'Wing post spacers, %d sets, OD %.2f (2026-12-14)' % (SETS, OD_PRINT), 'POS': POS, 'OVR': ovr,
           'SRC': names}, open(os.path.join(HERE, 'layout_spacers.json'), 'w'), indent=1)
