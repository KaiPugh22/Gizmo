"""The v66 lids (../eye_dome_for_friends/*.step, in the lids_1210 dome-up print pose) taken back into the eye's frame.
-> build/<lid>_lid_world_v66.step / .stl.  The world meshes in ~/Downloads/ThirdEye_v6_STL/c2/v2/world are the same
lids (every vertex within 0.034 mm of these solids)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lidgeo as g
from build123d import export_step, export_stl
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build')
os.makedirs(B, exist_ok=True)
for lid in ('upper', 'lower'):
    s = g.v66(lid)
    export_step(s, os.path.join(B, '%s_lid_world_v66.step' % lid))
    export_stl(s, os.path.join(B, '%s_lid_world_v66.stl' % lid), tolerance=0.005, angular_tolerance=0.1)
    print(lid, round(s.volume, 2))
