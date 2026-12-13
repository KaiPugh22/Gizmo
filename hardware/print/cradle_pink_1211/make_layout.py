"""Pink stone cradle on its own (Kai, 2026-12-11: "send a sliced file of the pink cradle that I can run").
The same per-part settings and bed position as the yellow cradle reprint (../overnight_1210/layout_cradle.json).
Writes layout_cradle_pink.json for build_plate_blockers.py. Standard library only. Why: README.md."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
yel = json.load(open(os.path.join(HERE, '..', 'overnight_1210', 'layout_cradle.json')))
json.dump({'POS': {'cradle_pink': [0, 0]}, 'OVR': {'cradle_pink': yel['OVR']['cradle_yellow']}, 'AT': yel['AT'],
           'title': 'Pink stone cradle 2026-12-11'},
          open(os.path.join(HERE, 'layout_cradle_pink.json'), 'w'), indent=1)
