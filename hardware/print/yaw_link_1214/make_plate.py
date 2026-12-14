"""The bolted eye yaw link (../../cad/master/docs/eye-yaw-link-bolted.md): 3 links (one to fit, two spare) and 5 crank
buttons (3 standard, 2 tight), each as posed in ../../cad/master/eye_links/. Writes the parts, layout_yaw_link.json and
yaw_link.3mf.      ~/.local/share/crown-gaze-venv/bin/python -I make_plate.py

Settings from the design doc's "Printing": no supports (every downward face is 45 deg or steeper), 0.12 layers for the
0.015-0.04 fits (profiles_a1/README.md lists the yaw links and buttons as 0.12 parts), 3 walls, 100 % infill, outer brim
5 mm, no ironing. Filament: profiles_a1's PLA grip, small-cool variant (tiny parts, full fan).
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LINKS = os.path.normpath(os.path.join(HERE, '..', '..', 'cad', 'master', 'eye_links'))
PARTS = os.path.join(HERE, 'build', 'c2', 'print', 'parts')
OVR = {'brim_type': 'outer_only', 'brim_width': '5', 'brim_object_gap': '0.1', 'enable_support': '0',
       'wall_loops': '3', 'sparse_infill_density': '100%', 'ironing_type': 'no ironing', 'layer_height': '0.12'}

os.makedirs(PARTS, exist_ok=True)
pos, ovr = {}, {}
for i in range(3):                       # links 41.7 x 5.6, 17 mm apart so the 5 mm brims do not touch
    n = 'yaw_link_%d' % (i + 1)
    shutil.copyfile(os.path.join(LINKS, 'yaw_link_bolted.stl'), os.path.join(PARTS, n + '.stl'))
    pos[n] = [107, 104 + 17 * i]
for i, (src, tag) in enumerate([('yaw_link_bolted_button', 'std')] * 3 + [('yaw_link_bolted_button_tight', 'tight')] * 2):
    n = 'button_%s_%d' % (tag, i + 1)
    shutil.copyfile(os.path.join(LINKS, src + '.stl'), os.path.join(PARTS, n + '.stl'))
    pos[n] = [103 + 15 * i, 156]          # one row, 15 mm apart
for n in pos:
    ovr[n] = dict(OVR)
json.dump({'POS': pos, 'OVR': ovr,
           'title': 'Eye yaw link, bolted, 2026-12-14: 3 links + 5 buttons (3 standard, 2 tight), PLA, no supports'},
          open(os.path.join(HERE, 'layout_yaw_link.json'), 'w'), indent=1)
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'build_plate_blockers.py'), os.path.join(HERE, 'yaw_link.3mf'),
                os.path.join(HERE, 'layout_yaw_link.json')], check=True,
               env=dict(os.environ, THIRDEYE_ROOT=os.path.join(HERE, 'build'), THIRDEYE_VER='c2'))
