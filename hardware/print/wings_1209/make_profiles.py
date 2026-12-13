"""Write the two process profiles for the wing plates from the eye project's flattened 0.12 no-ironing process.
Why two, and what changed: README.md, "Profiles".      python3 -I make_profiles.py
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'eye', 'profiles', 'process_thirdeye_smooth_0.12_noiron.json')
base = json.load(open(SRC))
assert base['ironing_type'] == 'no ironing' and len(base) > 150          # flattened, ironing off
base['bridge_line_width'] = '0'        # so Bambu Studio can open the 3MF (memory: slicing-bambu-cli-broken)

p12 = dict(base, name='ThirdEye smooth 0.12 @BBL A1 (no ironing, wings)')
json.dump(p12, open(os.path.join(HERE, 'profiles', 'process_wings_0.12.json'), 'w'), indent=4)

p20 = dict(base, name='ThirdEye smooth 0.20 @BBL A1 (no ironing, wings frames)', layer_height='0.2',
           support_top_z_distance='0.2', support_bottom_z_distance='0.2', top_shell_thickness='1.0',
           description='The eye smooth 0.12 profile with only the layer height (and the support z gaps and minimum top '
                       'skin that go with it) moved to 0.20, for the wing frames plate.')
json.dump(p20, open(os.path.join(HERE, 'profiles', 'process_wings_0.20.json'), 'w'), indent=4)
for k in ('layer_height', 'initial_layer_print_height', 'ironing_type', 'bridge_line_width', 'skin_infill_line_width',
          'skeleton_infill_line_width', 'support_type', 'support_threshold_angle', 'support_on_build_plate_only'):
    print('%-28s %-12s %s' % (k, p12.get(k), p20.get(k)))
