"""
The oak eye-back plate rebuilt for Kai's block, 123.9 x 125.8 x 21.5 (2026-12-09: "it was 1 to 3.9 across, exactly ...
1 to 5.8 long ... 21.5 thickness, approximately"), by the wing machining session. eye_back_prep.py needs a mesh venv
that is gone, but for a block of the same thickness its outputs only move: the part sits centred, so every X moves
by (W - 118)/2 and every Y by (L - 100)/2. This moves plate/ (layout, carving and real STLs, ops) into this folder,
then runs eye_back_nc.build('plate') and eye_back_check.main('plate') unchanged with HERE pointed here, then
block1's feed_by_load. Nothing in ../ is overwritten.

    ~/.local/share/crown-cad/bin/python -I run.py
"""
import json
import os
import struct
import subprocess
import sys

import numpy as np

S = os.path.dirname(os.path.abspath(__file__))
EYE = os.path.dirname(S)
B1 = os.path.join(os.path.dirname(EYE), 'block1')
W, L, T = 123.9, 125.8, 21.5


def move_stl(src, dst, dx, dy):
    b = open(src, 'rb').read()
    n = struct.unpack('<I', b[80:84])[0]
    rec = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('x', '<u2')])).copy()
    rec['v'][:, :, 0] += dx
    rec['v'][:, :, 1] += dy
    open(dst, 'wb').write(b[:84] + rec.tobytes())


def reblock():
    lay = json.load(open(os.path.join(EYE, 'plate', 'layout.json')))
    W0, L0, T0 = lay['block']
    assert abs(T0 - T) < 1e-9, (T0, T)
    # whole grid cells (block1's PX 0.1): a half-cell move (2.95) re-sampled a sliver of the lip as an underside at 19.5,
    # which made the bottom face 2.8 off and free-cut up to 19.5 (2026-12-09). 3.0 puts the part 0.05 right of centre.
    dx, dy = round(round((W - W0) / 2 / 0.1) * 0.1, 4), round(round((L - L0) / 2 / 0.1) * 0.1, 4)
    d = os.path.join(S, 'plate')
    for sub in ('parts', 'real'):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
        for f in os.listdir(os.path.join(EYE, 'plate', sub)):
            if f.endswith('.stl'):
                move_stl(os.path.join(EYE, 'plate', sub, f), os.path.join(d, sub, f), dx, dy)
    for k, r in lay['parts'].items():
        r['box'] = [r['box'][0] + dx, r['box'][1] + dy, r['box'][2] + dx, r['box'][3] + dy]
        r['moved_from_native'] = [r['moved_from_native'][0] + dx, r['moved_from_native'][1] + dy, r['moved_from_native'][2]]
    lay.update(block=[W, L, T], parts_dir=os.path.join(d, 'parts'), holes_file=os.path.join(d, 'holes_unused.json'),
               fusion_block_w=W, eye_near=[lay['eye_near'][0] + dx, lay['eye_near'][1] + dy],
               moved=[lay['moved'][0] + dx, lay['moved'][1] + dy, lay['moved'][2]],
               reblocked=dict(from_block=[W0, L0, T0], dx=dx, dy=dy, by='stock_123.9x125.8/run.py'))
    json.dump([], open(lay['holes_file'], 'w'))
    json.dump(lay, open(os.path.join(d, 'layout.json'), 'w'), indent=1)
    ops = json.load(open(os.path.join(EYE, 'plate', 'ops.json')))
    for o in ops['ops']:
        o['x'], o['y'] = round(o['x'] + dx, 3), round(o['y'] + dy, 3)
    ops['moved'] = [ops['moved'][0] + dx, ops['moved'][1] + dy, ops['moved'][2]]
    json.dump(ops, open(os.path.join(d, 'ops.json'), 'w'), indent=1)
    return dx, dy


def main():
    dx, dy = reblock()
    print('moved by', dx, dy)
    os.environ['BLOCK1_LAYOUT'] = os.path.join(S, 'plate', 'layout.json')
    sys.path[:0] = [EYE, B1]
    import eye_back_nc as EB
    EB.HERE = S
    EB.build('plate')
    import eye_back_check as EC
    EC.HERE = S
    EC.main('plate')
    for f in ('eye_back_plate_TOP.cnc', 'eye_back_plate_BOTTOM_page.cnc'):
        p = os.path.join(S, 'nc', 'plate', f)
        r = subprocess.run([sys.executable, '-I', os.path.join(B1, 'feed_by_load.py'), p, '--out', p.replace('.cnc', '_load.cnc')],
                           capture_output=True, text=True, env=dict(os.environ))
        print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-400:])


if __name__ == '__main__':
    main()
