"""Plate wing_pla_1213: the four 25T swing pinions of ../pinion_hub_1213 (with their modelled rings) plus the two PLA
wing blocks of ../wing_block_print_1213, on one PLA plate. Reads the posed parts in build/c2/print/parts, writes
layout_wing_pla.json for build_plate_blockers.py and checks the spacing. What and why: README.md.
    ~/.local/share/crown-cad/bin/python -I make_layout.py [--spares]     (--spares: a block_R_2 / block_L_2 row too)
The pinions' positions, rings and settings are pinion_hub_1213/make_layout.py's, unchanged, plus layer_height 0.12
(the plate's process is the 0.20 one). The blocks' settings and blockers are wing_block_parts.json's, unchanged.
"""
import json, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'build/c2/print/parts')
BLOCKS_JSON = os.path.join(HERE, '..', 'wing_block_print_1213', 'wing_block_parts.json')
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
GAP = 5.0                  # between rings / brims
BRIM = 5.0                 # the blocks' Orca outer brim (wing_block_parts.json ovr brim_width)
SPARES = '--spares' in sys.argv

# pinions: as ../pinion_hub_1213/make_layout.py, plus layer_height 0.12 (the socket prints as on the pinion that fitted)
SOLID = {'brim_type': 'no_brim', 'enable_support': '0', 'wall_loops': '5', 'sparse_infill_density': '100%',
         'sparse_infill_pattern': 'rectilinear', 'layer_height': '0.12'}
RING = {'brim_type': 'no_brim', 'enable_support': '0'}
PIN = ['pinion24_R_1', 'pinion24_L_1', 'pinion24_R_2', 'pinion24_L_2']


def verts(n):
    b = open(os.path.join(PARTS, n + '.stl'), 'rb').read(); k = int.from_bytes(b[80:84], 'little')
    v = np.frombuffer(b, dt, count=k, offset=84)['v'].reshape(-1, 3)
    assert np.isfinite(v).all() and k < 30000, (n, k)
    return v


E = {n: [float(x) for x in np.ptp(verts(n + '_ring'), 0)] for n in PIN}
off = {n: [float(x) for x in verts(n).min(0)[:2] - verts(n + '_ring').min(0)[:2]] for n in PIN}
pitch = max(max(e[0], e[1]) for e in E.values()) + GAP
pos, ovr, box, blockers = {}, {}, {}, {}
for i, n in enumerate(PIN):
    s = [round((i % 2) * pitch, 3), round((i // 2) * pitch, 3)]
    pos[n] = [round(s[0] + off[n][0], 4), round(s[1] + off[n][1], 4)]; pos[n + '_ring'] = s
    ovr[n] = dict(SOLID); ovr[n + '_ring'] = dict(RING)
    box[n] = (s[0], s[1], s[0] + E[n][0], s[1] + E[n][1])          # the ring is the outline
pin_w = max(b[2] for b in box.values())

# blocks: a column to the right of the pinions; box = part + its Orca brim
rows = {r['name']: r for r in json.load(open(BLOCKS_JSON))}
names = ['block_R', 'block_L'] + (['block_R_2', 'block_L_2'] if SPARES else [])
for j, n in enumerate(names):
    r = rows[n[:7]]; e = [float(x) for x in np.ptp(verts(n), 0)]
    assert abs(e[0] - r['footprint_xy'][0]) < 0.01 and abs(e[1] - r['footprint_xy'][1]) < 0.01, n
    x = pin_w + GAP + BRIM + (j // 2) * (e[0] + 2 * BRIM + GAP)
    y = BRIM + (j % 2) * (e[1] + 2 * BRIM + GAP)
    pos[n] = [round(x, 3), round(y, 3)]; ovr[n] = dict(r['ovr']); blockers[n] = r['blockers']
    box[n] = (x - BRIM, y - BRIM, x + e[0] + BRIM, y + e[1] + BRIM)

ks = list(box)
for i, a in enumerate(ks):
    for b in ks[i + 1:]:
        A, B = box[a], box[b]
        g = max(B[0] - A[2], A[0] - B[2], B[1] - A[3], A[1] - B[3])
        assert g >= GAP - 1e-6, (a, b, g)
W = max(b[2] for b in box.values()) - min(b[0] for b in box.values())
H = max(b[3] for b in box.values()) - min(b[1] for b in box.values())
assert W < 240 and H < 240
print('%d pinions + rings, %d blocks; %.1f x %.1f mm with rings and brims, %.0f apart' % (len(PIN), len(names), W, H, GAP))
out = 'layout_wing_pla%s.json' % ('_spares' if SPARES else '')
json.dump({'title': 'Wing PLA 2026-12-13: swing pinions (bigger hub, 0.12, 100%%, 5 walls) + wing blocks %s, PLA'
                    % ('R, L and a spare each' if SPARES else 'R and L'),
           'POS': pos, 'OVR': ovr, 'BLOCKERS': blockers},
          open(os.path.join(HERE, out), 'w'), indent=1)
print('wrote', out)
