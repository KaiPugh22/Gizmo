"""Yellow cradle on its own, 2026-12-10: it did not stick on the eye-only plate (centre 149.5, 128), so it goes where
the saddle held, with room for a brim. Writes layout_cradle.json for build_plate_blockers.py. Standard library only."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
eye = json.load(open(os.path.join(HERE, 'layout_eye.json')))
# support starts 5.2 mm out on the first layer (was 1.2, which left only a 1.2 mm brim); same support under the rim
ovr = dict(eye['OVR']['cradle_yellow'], support_object_first_layer_gap='5.2')
json.dump({'POS': {'cradle_yellow': [0, 0]}, 'OVR': {'cradle_yellow': ovr}, 'AT': [105, 100],
           'title': 'Yellow stone cradle reprint 2026-12-10'},
          open(os.path.join(HERE, 'layout_cradle.json'), 'w'), indent=1)
