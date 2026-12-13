"""Short plate, 2026-12-10 evening: the right wing's printed parts, to run before the overnight plate (README.md).
Same posed meshes, rings and per-part settings as ../wings_1209; positions are bed coordinates. Standard library only."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
POS = {'sector': (60, 60), 'pinion24': (100, 60), 'pinion16': (140, 60),
       'leaf': (60, 112), 'cassette_spacer': (115, 112), 'cassette_clamp': (138, 112),
       'assembly_shim_1': (60, 150), 'assembly_shim_2': (90, 150), 'spacers': (125, 155)}
wings = json.load(open(os.path.join(HERE, '../wings_1209/layout_precision.json')))['OVR']
json.dump({'POS': {k: list(v) for k, v in POS.items()}, 'OVR': {k: wings[k] for k in POS}, 'AT': [121.0, 112.0],
           'title': 'Short plate 2026-12-10: right wing printed parts'},
          open(os.path.join(HERE, 'layout_short.json'), 'w'), indent=1)
