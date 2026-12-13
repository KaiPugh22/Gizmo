"""The bolted yaw rod: two copies (one spare) of ../../cad/master/eye_links/yaw_rod_bolted_print.stl, as posed there
(the rod's flat top on the bed, the crank pin up). Writes the parts, layout_yaw_rod.json and yaw_rod.3mf.
Why this pose and these settings: README.md.      ~/.local/share/crown-gaze-venv/bin/python -I make_plate.py
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, '..', '..', 'cad', 'master', 'eye_links', 'yaw_rod_bolted_print.stl'))
PARTS = os.path.join(HERE, 'build', 'c2', 'print', 'parts')
OVR = {'brim_type': 'outer_only', 'brim_width': '5', 'brim_object_gap': '0.1', 'enable_support': '1',
       'support_type': 'tree(auto)', 'support_on_build_plate_only': '1', 'support_threshold_angle': '30',
       'wall_loops': '3', 'sparse_infill_density': '100%', 'ironing_type': 'no ironing'}

# Support blockers over the two nut pockets, in the posed STL's coordinates (README.md, "Supports"). The posed rod is
# the eye-frame rod turned 180 about x and shifted: x + 3.3, 1.57 - y, -6.7 - z.
BLOCK = [[37.2, 42.1, 2.0, 6.8, 0.0, 2.3],      # crank-end pocket: opens on the bed, roof bridged at 2.1
         [0.8, 5.8, 4.5, 6.6, 0.0, 5.0]]        # lever-end pocket: opens sideways
os.makedirs(PARTS, exist_ok=True)
pos, ovr = {}, {}
for i in range(2):
    n = 'yaw_rod_bolted_%d' % (i + 1)
    shutil.copyfile(SRC, os.path.join(PARTS, n + '.stl'))
    pos[n] = [105, 112 + 22 * i]
    ovr[n] = dict(OVR)
json.dump({'POS': pos, 'OVR': ovr, 'BLOCKERS': {n: BLOCK for n in pos}, 'title': 'Eye yaw rod, bolted, 2026-12-12: 2 (1 spare), PLA, top face down'},
          open(os.path.join(HERE, 'layout_yaw_rod.json'), 'w'), indent=1)
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'build_plate_blockers.py'), os.path.join(HERE, 'yaw_rod.3mf'),
                os.path.join(HERE, 'layout_yaw_rod.json')], check=True,
               env=dict(os.environ, THIRDEYE_ROOT=os.path.join(HERE, 'build'), THIRDEYE_VER='c2'))
