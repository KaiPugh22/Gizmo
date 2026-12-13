"""PETG plate 2026-12-13: printed stand-ins for the wings' 4 x 0.45 brass tube (Kai has none).
Writes the tube meshes into build/c2/print/parts (one file per copy) and layout_sleeves.json for
build_plate_blockers.py. What and why: README.md.      ~/.local/share/crown-cad/bin/python -I make_layout.py
"""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'build/c2/print/parts')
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
json.dump({'title': 'PETG 2026-12-13: 4.0 x 3.1 tube stand-ins: 8 bearing tubes 2.1 (6 + 2 spare), '
                    '4 turntable sleeves 4.1 (2 + 2 spare)', 'POS': POS, 'OVR': OVR},
          open(os.path.join(HERE, 'layout_sleeves.json'), 'w'), indent=1)
print(len(POS), 'objects,', ntri, 'triangles each')
