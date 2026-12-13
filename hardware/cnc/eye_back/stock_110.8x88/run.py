"""
The oak eye-back cup, redesigned 2026-12-10 (one face on the back; hardware/cad/master/docs/eye-back-split.md), set up
for Kai's block by the wing machining session. He said: "on the x-axis, which is going to be the flip axis. It's 110.8
for the thickness of 21.5, and then the y-axis is approximately 88 mil". So the block is 110.8 across X, exact (the
page turn mirrors X, as for the plate), about 88 along Y, 21.5 thick.

The cup is 68.3 x 85.1 in its native x and y, and the slot round it needs 11.1 more each way: 79.3 x 96.2. That fits
110.8 x 88 only turned 90 deg, so here the native y runs along X and the native x along Y: (x, y) -> (-y, x), with the
legs (native x 2.3-10.5) at the front and the top end at the back.

The four M3 pilots in the pillars (2.5, 6.8 deep) are T2 centre marks, drilled by hand (Kai, 2026-12-09, of the plate:
"avoid using the PCB mills ... just do a little pilot with the V-bit"). T9, the 2.0 corn bit, is left only for the
two fishing-eye nut pockets (hex) and the 3.0 of oak under each.

Nothing in ../ is overwritten: ../eye_back_prep.py, eye_back_nc.py, eye_back_check.py and eye_back_fit.py run with their
folder pointed here.

    <mesh python> -I run.py prep                                   # cup/ here: carving and real STLs, layout, ops
    ~/.local/share/crown-cad/bin/python -I run.py build            # nc/cup/: both sides, check, feed_by_load
    <mesh python> -I run.py fit                                    # nc/cup/eye_back_cup_fit.json
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

S = os.path.dirname(os.path.abspath(__file__))
EYE = os.path.dirname(S)
B1 = os.path.join(os.path.dirname(EYE), 'block1')
W, L, T = 110.8, 88.0, 21.5
ROT = np.array([[0.0, -1.0], [1.0, 0.0]])          # native (x, y) -> (-y, x): +90 deg about Z
FRAME = ("the eye's native frame turned 90 deg and moved into the block: native y along -X, native x along Y (the legs "
         "at the front, the top end at the back), native z up (the rim up first); bottom side turned like a page")
HDR_OLD = "the native x of the eye runs along X"
HDR_NEW = "the cup lies TURNED 90 deg: its long side along X, the legs at the front, the top end at the back"


def rot_xy(x, y):
    return float(ROT[0, 0] * x + ROT[0, 1] * y), float(ROT[1, 0] * x + ROT[1, 1] * y)


def rot4():
    m = np.eye(4)
    m[:2, :2] = ROT
    return m


def prep():
    sys.path.insert(0, EYE)
    import trimesh
    import eye_back_prep as EP
    EP.HERE = S
    EP.block = lambda part: (W, L, T)
    load0 = trimesh.load

    def load(path, *a, **k):
        m = load0(path, *a, **k)
        if os.path.basename(path) == 'eye_back_cup.stl':
            m = m.copy()
            m.apply_transform(rot4())
        return m
    EP.trimesh.load = load
    ops0 = EP.native_ops

    def native_ops(part):
        out = []
        for o in ops0(part):
            o = dict(o)
            o['native_xy'] = [o['x'], o['y']]
            o['x'], o['y'] = rot_xy(o['x'], o['y'])
            if o['kind'] == 'bore' and o['what'].startswith('M3 pilot'):
                o['kind'] = 'spot'                  # T2 marks it, drilled 2.5 by hand to its depth (the docstring)
            out.append(o)
        return out
    EP.native_ops = native_ops
    EP.prep('cup')
    lp = os.path.join(S, 'cup', 'layout.json')
    lay = json.load(open(lp))
    lay.update(frame=FRAME, rotated=dict(native_to_block='(x, y) -> (-y, x), then moved', by='stock_110.8x88/run.py'))
    json.dump(lay, open(lp, 'w'), indent=1)
    op = os.path.join(S, 'cup', 'ops.json')
    ops = json.load(open(op))
    ops['rot'] = ROT.tolist()
    json.dump(ops, open(op, 'w'), indent=1)


def build():
    os.environ['BLOCK1_LAYOUT'] = os.path.join(S, 'cup', 'layout.json')
    sys.path[:0] = [EYE, B1]
    import eye_back_nc as EB
    EB.HERE = S
    EB.build('cup')
    for f in ('eye_back_cup_TOP.cnc', 'eye_back_cup_BOTTOM_page.cnc'):
        p = os.path.join(S, 'nc', 'cup', f)
        t = open(p).read()
        if f.endswith('TOP.cnc'):
            assert t.count(HDR_OLD) == 1
            t = t.replace(HDR_OLD, HDR_NEW)
        open(p, 'w').write(t)
    import eye_back_check as EC
    EC.HERE = S
    EC.main('cup')
    for f in ('eye_back_cup_TOP.cnc', 'eye_back_cup_BOTTOM_page.cnc'):
        p = os.path.join(S, 'nc', 'cup', f)
        r = subprocess.run([sys.executable, '-I', os.path.join(B1, 'feed_by_load.py'), p, '--out', p.replace('.cnc', '_load.cnc')],
                           capture_output=True, text=True, env=dict(os.environ))
        print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-400:])


def fit():
    """../eye_back_fit.main with the turn: every body turned as the cup was, then moved."""
    sys.path.insert(0, EYE)
    import trimesh
    import eye_back_fit as EF
    EF.HERE = S
    T4 = rot4()
    mv = np.array(json.load(open(os.path.join(S, 'cup', 'ops.json')))['moved'], float)
    ap0 = trimesh.Trimesh.apply_translation

    def apply_translation(self, v):             # fit moves each body by ops' "moved": turn it first, as the cup was
        if np.allclose(np.asarray(v, float), mv):   # only that move: the bodies' own builders move things too
            self.apply_transform(T4)
        return ap0(self, v)
    trimesh.Trimesh.apply_translation = apply_translation
    try:
        EF.main('cup')
    finally:
        trimesh.Trimesh.apply_translation = ap0


if __name__ == '__main__':
    {'prep': prep, 'build': build, 'fit': fit}[sys.argv[1]]()
