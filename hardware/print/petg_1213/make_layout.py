"""PETG plate 2026-12-13 (petg_1213): ../sleeves_1213's tubes plus a new pair of forehead electrode arms.
Writes the tube meshes and byte copies of the two arm STLs into build/c2/print/parts, and layout_petg_1213.json for
build_plate_blockers.py. What and why: README.md.      ~/.local/share/crown-cad/bin/python -I make_layout.py
(The tube half is ../sleeves_1213/make_layout.py unchanged.)
"""
import hashlib, json, math, os, shutil
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'build/c2/print/parts')
os.makedirs(PARTS, exist_ok=True)
OD, BORE, SEG = 4.0, 3.1, 128            # 4 x 0.45 tube (cad/wings/wings.py BEARING_D, the 3.1 bore of its bearings)
LENGTHS = {'bearing_tube': 2.1,          # blade bearings: PLATE_T + 0.1, one per blade, three per wing
           'turntable_sleeve': 4.1}      # her leaf's 4.1 bore, clamped under the sector's hub (README "turntable axle")
COUNT = {'bearing_tube': 8, 'turntable_sleeve': 4}   # 6 + 2 spare, 2 + 2 spare
# upright; Orca 5 mm outer brim (as the follower sleeves); Arachne walls at 0.45, so the 0.45 wall is one solid bead
TUBE = {'brim_type': 'outer_only', 'brim_width': '5', 'enable_support': '0', 'wall_generator': 'arachne',
        'wall_loops': '2', 'outer_wall_line_width': '0.45', 'inner_wall_line_width': '0.45',
        'initial_layer_line_width': '0.45', 'elefant_foot_compensation': '0'}


def tube_stl(path, h):
    """Binary STL of a tube OD x BORE x h, base at z 0, SEG facets round."""
    a = np.linspace(0, 2 * math.pi, SEG, endpoint=False)
    ro, ri = OD / 2, BORE / 2
    P = lambda r, z: np.c_[r * np.cos(a), r * np.sin(a), np.full(SEG, z)]
    O0, O1, I0, I1 = P(ro, 0), P(ro, h), P(ri, 0), P(ri, h)
    tris = []
    for i in range(SEG):
        j = (i + 1) % SEG
        tris += [(O0[i], O0[j], O1[j]), (O0[i], O1[j], O1[i]),      # outside, normals out
                 (I0[j], I0[i], I1[i]), (I0[j], I1[i], I1[j]),      # bore, normals in toward the axis
                 (O1[i], O1[j], I1[j]), (O1[i], I1[j], I1[i]),      # top annulus, normal +z
                 (O0[j], O0[i], I0[i]), (O0[j], I0[i], I0[j])]      # bottom annulus, normal -z
    T = np.array(tris, np.float32)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
    dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    rec = np.zeros(len(T), dt); rec['n'] = n; rec['v'] = T
    with open(path, 'wb') as f:
        f.write((b'tube %.2f x %.2f x %.2f' % (OD, BORE, h)).ljust(80))
        f.write(np.uint32(len(T)).tobytes()); f.write(rec.tobytes())
    return len(T)


POS, OVR = {}, {}
PITCH = 17                                # 14 across with its brim + 3 clear
row = 0
for kind in ('bearing_tube', 'turntable_sleeve'):
    for i in range(COUNT[kind]):
        n = '%s_%d' % (kind, i + 1)
        POS[n] = [100.0 + PITCH * (i % 4), 100.0 + PITCH * (row + i // 4)]; OVR[n] = TUBE
        ntri = tube_stl(os.path.join(PARTS, n + '.stl'), LENGTHS[kind])
    row += (COUNT[kind] + 3) // 4
print(len(POS), 'tubes,', ntri, 'triangles each')

# --- the forehead arm pair, as the headband's PETG arms were last printed (../../cad/headband/print/
# v4_arms_dry_petg_a1, 2026-12-10): the _petg_dry shapes lying flat as drawn (skin face on the bed, z 0..4), no brim,
# and that plate's a1_process_arms_nobrim values set on each arm, where they differ from this plate's 0.12 grip process.
ARM_SRC = os.path.join(HERE, '../../cad/headband/stl')
ARMS = ('pod_forehead_L_petg_dry', 'pod_forehead_R_petg_dry')
ARM = {'layer_height': '0.2', 'wall_loops': '5', 'wall_generator': 'classic', 'bottom_shell_layers': '3',
       'top_shell_thickness': '1', 'sparse_infill_pattern': 'crosshatch',
       'brim_type': 'no_brim', 'brim_width': '0', 'brim_object_gap': '0', 'enable_support': '0',
       'bridge_no_support': '0', 'max_bridge_length': '0', 'only_one_wall_top': '0',
       'seam_position': 'aligned', 'seam_slope_type': 'none', 'seam_slope_conditional': '0',
       'staggered_inner_seams': '0', 'overhang_reverse': '0', 'overhang_reverse_internal_only': '0',
       'slowdown_for_curled_perimeters': '0',
       'outer_wall_speed': '200', 'inner_wall_speed': '300', 'sparse_infill_speed': '270',
       'internal_solid_infill_speed': '250', 'gap_infill_speed': '250', 'top_surface_speed': '200',
       'initial_layer_speed': '20', 'initial_layer_infill_speed': '40', 'outer_wall_acceleration': '5000',
       'overhang_1_4_speed': '0', 'overhang_2_4_speed': '50', 'overhang_3_4_speed': '30'}
ARM_POS = {'pod_forehead_L_petg_dry': [170.0, 100.0], 'pod_forehead_R_petg_dry': [215.0, 100.0]}
for n in ARMS:
    src, dst = os.path.join(ARM_SRC, n + '.stl'), os.path.join(PARTS, n + '.stl')
    shutil.copyfile(src, dst)                         # geometry untouched: byte copy, checked below
    h = [hashlib.md5(open(f, 'rb').read()).hexdigest() for f in (src, dst)]
    assert h[0] == h[1], n
    POS[n] = ARM_POS[n]; OVR[n] = ARM
    print(n, 'copied, md5', h[0])
json.dump({'title': 'PETG 2026-12-13: 8 bearing tubes 2.1 + 4 turntable sleeves 4.1 (4.0 x 3.1), '
                    'forehead arm pair pod_forehead_L/R_petg_dry', 'POS': POS, 'OVR': OVR},
          open(os.path.join(HERE, 'layout_petg_1213.json'), 'w'), indent=1)
print(len(POS), 'objects')
