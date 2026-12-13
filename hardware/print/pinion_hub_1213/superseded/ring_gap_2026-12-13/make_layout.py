"""Plate pinion_hub_1213: the swing pinion with its bigger hub (2026-12-13), both wings plus one spare each. Reads the
posed parts in build/c2/print/parts (place_parts.py), writes layout_pinion.json for build_plate_blockers.py and checks
the spacing. What and why: README.md.        ~/.local/share/crown-gaze-venv/bin/python -I make_layout.py
"""
import json, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'build/c2/print/parts')
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
GAP = 5.0                  # between the modelled rings

# The ring is in the STL (place_parts.py), so Orca's brim is off. Strength (Kai's one snapped): solid, 5 walls, PLA
# (Kai's default; PETG only where the material is the mechanism).
SOLID = {'brim_type': 'no_brim', 'enable_support': '0', 'wall_loops': '5', 'sparse_infill_density': '100%',
         'sparse_infill_pattern': 'rectilinear'}
NAMES = ['pinion24_R_1', 'pinion24_L_1', 'pinion24_R_2', 'pinion24_L_2']


def extents(n):
    b = open(os.path.join(PARTS, n + '.stl'), 'rb').read(); k = int.from_bytes(b[80:84], 'little')
    v = np.frombuffer(b, dt, count=k, offset=84)['v'].reshape(-1, 3)
    assert np.isfinite(v).all() and k < 30000, (n, k)
    return np.ptp(v, 0)


E = {n: [float(x) for x in extents(n)] for n in NAMES}
pitch = max(max(e[0], e[1]) for e in E.values()) + GAP
pos = {n: [round((i % 2) * pitch, 3), round((i // 2) * pitch, 3)] for i, n in enumerate(NAMES)}
box = {n: (p[0], p[1], p[0] + E[n][0], p[1] + E[n][1]) for n, p in pos.items()}
ks = list(box)
for i, a in enumerate(ks):
    for b in ks[i + 1:]:
        A, B = box[a], box[b]
        g = max(B[0] - A[2], A[0] - B[2], B[1] - A[3], A[1] - B[3])
        assert g >= GAP - 1e-6, (a, b, g)
W = max(b[2] for b in box.values()); H = max(b[3] for b in box.values())
assert W < 240 and H < 240
print('%d pinions, %.1f x %.1f mm with their rings, %.1f apart' % (len(NAMES), W, H, GAP))
json.dump({'title': 'Swing pinions 2026-12-13, the bigger hub: both wings plus one spare each, PLA, 100%, 5 walls',
           'POS': pos, 'OVR': {n: SOLID for n in NAMES}},
          open(os.path.join(HERE, 'layout_pinion.json'), 'w'), indent=1)
