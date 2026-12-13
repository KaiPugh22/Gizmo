"""Plate 2026-12-12 (Kai: lids on their side, the pink cradle with a bigger hole, the unprinted wing parts, bolted
yaw links). Collects the print-pose STLs into build/c2/print/parts, shelf-packs them on the A1 bed and writes
layout_plate.json for build_plate_blockers.py. What is on it and why: README.md.
    ~/.local/share/crown-cad/bin/python -I make_layout.py
"""
import json, os, shutil, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'build/c2/print/parts')
EL = os.path.join(HERE, '..', '..', 'cad', 'master', 'eye_links')
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
GAP, LO, HI = 3.0, 6.0, 250.0

lids = json.load(open(os.path.join(HERE, 'lids_side', 'settings.json')))
cr = json.load(open(os.path.join(HERE, '..', 'cradle_pink_1211', 'layout_cradle_pink.json')))['OVR']['cradle_pink']
wings = json.load(open(os.path.join(HERE, 'wings', 'wings_parts.json')))
wings = wings if isinstance(wings, list) else wings['parts']
SMALL = {'brim_type': 'outer_only', 'brim_width': '5', 'enable_support': '0'}

# (object name, source STL, overrides, keep-out margin round the mesh box)
items = []
for n in ('upper_lid_side', 'lower_lid_side'):
    items.append((n, os.path.join(HERE, 'lids_side', n + '.stl'), lids['OVR'][n], 6.0))
for n in ('cradle_pink_led52', 'cradle_pink_led52_seat'):
    items.append((n, os.path.join(HERE, 'cradle', n + '.stl'), cr, 8.0))      # tree supports: keep neighbours off
for p in wings:
    m = 5.0 if p['ovr'].get('brim_type') == 'outer_only' else 0.0             # the others carry a modelled ring
    base = p['name']
    for i in range(int(p['qty'])):
        items.append((base if p['qty'] == 1 else '%s_%d' % (base, i + 1), os.path.join(HERE, 'wings', 'parts', p['file']), p['ovr'], m))
for i in range(3):
    items.append(('yaw_link_bolted_%d' % (i + 1), os.path.join(HERE, 'yaw', 'yaw_link_bolted.stl'), dict(SMALL, wall_loops='4', sparse_infill_density='100%', sparse_infill_pattern='rectilinear'), 5.0))
for i in range(4):
    items.append(('yaw_button_%d' % (i + 1), os.path.join(HERE, 'yaw', 'yaw_link_bolted_button.stl'), dict(SMALL, wall_loops='4', sparse_infill_density='100%', sparse_infill_pattern='rectilinear'), 5.0))


def ext(path):
    b = open(path, 'rb').read(); k = int.from_bytes(b[80:84], 'little')
    v = np.frombuffer(b, dt, count=k, offset=84)['v'].reshape(-1, 3)
    assert np.isfinite(v).all(), path
    return np.ptp(v, 0).astype(float), k


os.makedirs(PARTS, exist_ok=True)
boxes = []
for n, src, ovr, m in items:
    dst = os.path.join(PARTS, n + '.stl')
    shutil.copyfile(src, dst)
    e, k = ext(dst)
    assert k < 30000, (n, k)
    boxes.append(dict(n=n, w=e[0] + 2 * m, d=e[1] + 2 * m, m=m, h=e[2], ovr=ovr))

# shelf packing, deepest boxes first, rows from the front; the tallest and least sure parts (the lids) end up in row 1
order = sorted(boxes, key=lambda b: (-b['d'], -b['w']))
x, y, rowd, pos = LO, LO, 0.0, {}
for b in order:
    if x + b['w'] > HI:
        x, y, rowd = LO, y + rowd + GAP, 0.0
    b['x0'], b['y0'] = x, y
    x += b['w'] + GAP; rowd = max(rowd, b['d'])
assert y + rowd <= HI, 'does not fit: needs y to %.1f' % (y + rowd)
for b in boxes:
    pos[b['n']] = [round(b['x0'] + b['m'], 3), round(b['y0'] + b['m'], 3)]
mn = np.array([[b['x0'] + b['m'], b['y0'] + b['m']] for b in boxes]).min(0)
mx = np.array([[b['x0'] + b['w'] - b['m'], b['y0'] + b['d'] - b['m']] for b in boxes]).max(0)
AT = [round(float((mn[0] + mx[0]) / 2), 3), round(float((mn[1] + mx[1]) / 2), 3)]
bad = []
for i, a in enumerate(boxes):
    for b in boxes[i + 1:]:
        gap = max(b['x0'] - a['x0'] - a['w'], a['x0'] - b['x0'] - b['w'], b['y0'] - a['y0'] - a['d'], a['y0'] - b['y0'] - b['d'])
        if gap < GAP - 1e-3:
            bad.append((a["n"], b["n"], round(float(gap), 2)))
assert not bad, bad
print('%d objects, rows to y %.1f of %.0f; meshes span x %.1f..%.1f y %.1f..%.1f; AT %s' % (len(boxes), y + rowd, HI, mn[0], mx[0], mn[1], mx[1], AT))
for b in sorted(boxes, key=lambda b: (b['y0'], b['x0'])):
    print('  %-24s box x %6.1f..%6.1f  y %6.1f..%6.1f  h %5.2f' % (b['n'], b['x0'], b['x0'] + b['w'], b['y0'], b['y0'] + b['d'], b['h']))
json.dump({'title': 'Plate 2026-12-12: lids on their side, pink cradles, wing parts, bolted yaw links', 'AT': AT, 'POS': pos,
           'OVR': {b['n']: b['ovr'] for b in boxes}, 'BLOCKERS': lids['BLOCKERS']},
          open(os.path.join(HERE, 'layout_plate.json'), 'w'), indent=1)
