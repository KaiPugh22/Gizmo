"""PETG plate 2026-12-12: the wing follower sleeves and the eye's click pins together (Kai: "Yes, make it").
Copies the two print-pose parts into build/c2/print/parts (one file per copy) and writes layout_petg.json for
build_plate_blockers.py. What and why: README.md.      ~/.local/share/crown-cad/bin/python -I make_layout.py
"""
import json, os, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'build/c2/print/parts')
# sleeve: 3.0 OD x 2.1 bore x 2.95, upright, Orca 5 mm outer brim, 2 walls (as ../wings_1209/layout_sleeves.json)
# pin: on its head, its 5 mm brim modelled in the STL (13.6 across), Orca brim off (as ../click_pins_1211)
SLEEVE = {'brim_type': 'outer_only', 'brim_width': '5', 'enable_support': '0', 'wall_loops': '2'}
PIN = {'brim_type': 'no_brim', 'enable_support': '0', 'wall_loops': '3'}
POS, OVR = {}, {}
for i in range(6):                     # 2 needed + 4 spare; 18 pitch = 13.6 ring + 4.4 clear
    n = 'click_pin_%d' % (i + 1); POS[n] = [100.0 + 18 * (i % 3), 100.0 + 18 * (i // 3)]; OVR[n] = PIN
for i in range(8):                     # 6 needed (3 per wing) + 2 spare; 16 pitch = 13 with brim + 3 clear
    n = 'follower_sleeve_%d' % (i + 1); POS[n] = [100.0 + 16 * (i % 4), 145.0 + 16 * (i // 4)]; OVR[n] = SLEEVE
for n in POS:
    src = os.path.join(PARTS, ('click_pin' if n.startswith('click') else 'follower_sleeve') + '.stl')
    shutil.copyfile(src, os.path.join(PARTS, n + '.stl'))
json.dump({'title': 'PETG 2026-12-12: 8 wing follower sleeves (6 + 2 spare) and 6 eye click pins (2 + 4 spare)',
           'POS': POS, 'OVR': OVR}, open(os.path.join(HERE, 'layout_petg.json'), 'w'), indent=1)
print(len(POS), 'objects')
