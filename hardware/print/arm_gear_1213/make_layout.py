"""Plate arm_gear_1213 (from ../pinion_hub_1213/make_layout.py): the A3 swing arm's printed half gear (2026-12-13), both
wings plus one spare each. Reads the posed parts in build/c2/print/parts (place_parts.py), writes layout_gear.json for
build_plate_blockers.py and checks the spacing. What and why: README.md.
    ~/.local/share/crown-gaze-venv/bin/python -I make_layout.py [--no-spares]
"""
import json, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'build/c2/print/parts')
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
GAP = 5.0                  # between the modelled rings

# The ring is its own object on each part (place_parts.py, README.md "Brim"), so Orca's brim is off on both. Strength (the design README, as the swing pinions): solid, 5 walls, PLA
# (Kai's default; PETG only where the material is the mechanism).
SOLID = {'brim_type': 'no_brim', 'enable_support': '1', 'support_type': 'tree(auto)',
         'support_on_build_plate_only': '0', 'wall_loops': '5', 'sparse_infill_density': '100%',
         'sparse_infill_pattern': 'rectilinear'}
RING = {'brim_type': 'no_brim', 'enable_support': '0'}
# The stub's flat underside (9.7 mm2, 5.5 over the bed) is a cantilever, not a bridge: with no support Orca printed it
# as four loops of overhang wall in mid air, 1.6 over the teeth's top face (z 4.0). So the gears get Orca's tree
# support (auto, 30 deg), allowed on the model: that stub is the part's only overhang, so the trees stand on the tooth
# tops under it and nowhere else, and check_gcode.py confirms it. Normal support, auto or manual with an enforcer box,
# stops Orca 2.4.1's CLI on this plate with "run found error", and build-plate-only gives none (the teeth are under it).
# README.md, "The stub's overhang".
NAMES = ['gear_R_1', 'gear_L_1', 'gear_R_2', 'gear_L_2']
SPARES = '--no-spares' not in sys.argv     # the no-spares plate is only sliced to time the spares (README.md)
if not SPARES:
    NAMES = NAMES[:2]
OUT = 'layout_gear.json' if SPARES else 'layout_gear_nospare.json'


def verts(n):
    b = open(os.path.join(PARTS, n + '.stl'), 'rb').read(); k = int.from_bytes(b[80:84], 'little')
    v = np.frombuffer(b, dt, count=k, offset=84)['v'].reshape(-1, 3)
    assert np.isfinite(v).all() and k < 30000, (n, k)
    return v


# the ring and its part share one frame, the ring's corner at the origin: the slot is the ring, the part sits inside
E = {n: [float(x) for x in np.ptp(verts(n + '_ring'), 0)] for n in NAMES}
off = {n: [float(x) for x in verts(n).min(0)[:2] - verts(n + '_ring').min(0)[:2]] for n in NAMES}
pitch = float(np.ceil((max(max(e[0], e[1]) for e in E.values()) + GAP) * 100) / 100)   # rounded up, so the gap stays >= GAP
slot = {n: [round((i % 2) * pitch, 3), round((i // 2) * pitch, 3)] for i, n in enumerate(NAMES)}
box = {n: (p[0], p[1], p[0] + E[n][0], p[1] + E[n][1]) for n, p in slot.items()}
pos = {}
for n in NAMES:
    pos[n] = [round(slot[n][0] + off[n][0], 4), round(slot[n][1] + off[n][1], 4)]
    pos[n + '_ring'] = slot[n]
ks = list(box)
for i, a in enumerate(ks):
    for b in ks[i + 1:]:
        A, B = box[a], box[b]
        g = max(B[0] - A[2], A[0] - B[2], B[1] - A[3], A[1] - B[3])
        assert g >= GAP - 1e-6, (a, b, g)
W = max(b[2] for b in box.values()); H = max(b[3] for b in box.values())
assert W < 240 and H < 240
print('%d gears + %d rings, %.1f x %.1f mm, rings %.1f apart' % (len(NAMES), len(NAMES), W, H, GAP))
json.dump({'title': 'A3 swing arm half gear 2026-12-13: both wings%s, PLA, 100%%, 5 walls' % (' plus one spare each' if SPARES else ''),
           'POS': pos, 'OVR': {**{n: SOLID for n in NAMES}, **{n + '_ring': RING for n in NAMES}}},
          open(os.path.join(HERE, OUT), 'w'), indent=1)
