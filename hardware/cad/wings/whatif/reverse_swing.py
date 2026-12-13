"""
What-if: the turntable driven the other way, past folded, so the wing turns out from the head (Kai, 2026-12-11: "make
sure that the wings can spin the other way so they can face out from the head"). Right wing (the left is its mirror).
For each angle past folded, with the fan folded and spread: the least distance from the swinging parts to the crown and
to the wing's own base parts, the pair, and where the wing points. Writes whatif/reverse_swing.json. README "Spinning
the other way".

    ~/.local/share/crown-cad/bin/python -I whatif/reverse_swing.py
"""
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import wings as Wg  # noqa: E402
import wings_check as C  # noqa: E402
from mesh import triangles  # noqa: E402

PAST = list(range(0, 181, 5))
GEAR = {'sector', 'pinion24'}            # the mesh itself: its teeth touch on purpose


def cloud(shapes):
    return {k: C.surface_points(triangles(v, 0.05)[0], seed=1) for k, v in shapes.items()}


def main():
    A = Wg.Parts()
    trees, _ = C.master_trees()
    fold = Wg.BETA_IN - Wg.SWING
    swing = {s: cloud(A.swinging(s)) for s in (Wg.TRAVEL, 0.0)}
    rows = []
    for d in PAST:
        beta = fold - d
        base = cloud(A.base(beta))                        # W, base frame
        btrees = {k: cKDTree(P) for k, P in base.items()}
        R = Wg.RY(beta)
        M = Wg.swing_mat(beta)
        row = dict(past_deg=d, beta=beta)
        for s, tag in ((Wg.TRAVEL, 'folded'), (0.0, 'spread')):
            bc, bb = (99.0, None, None), (99.0, None, None)
            for k, P in swing[s].items():
                Qc = P @ M[:3, :3].T + M[:3, 3]
                for mk, (tree, _) in trees.items():
                    dd = float(tree.query(Qc, k=1, distance_upper_bound=20.0)[0].min())
                    if dd < bc[0]:
                        bc = (dd, k, mk)
                Qb = P @ R[:3, :3].T + R[:3, 3]
                for bk, tree in btrees.items():
                    if k in GEAR and bk in GEAR:
                        continue
                    if k == 'sector' and bk == 'leaf' or k.startswith('turntable') or k.startswith('pivot'):
                        continue                          # the turntable's own bearing stack rides on the leaf
                    dd = float(tree.query(Qb, k=1, distance_upper_bound=20.0)[0].min())
                    if dd < bb[0]:
                        bb = (dd, k, bk)
            row[tag] = dict(to_crown=round(bc[0], 2), crown_pair=[bc[1], bc[2]],
                            to_base=round(bb[0], 2), base_pair=[bb[1], bb[2]])
        x, z = M[:3, 0], M[:3, 2]
        row['wing_points'] = [round(v, 2) for v in x]
        row['cap_faces'] = [round(v, 2) for v in z]
        rows.append(row)
        print('%4d past (beta %6.1f)  folded: crown %5.2f %-28s base %5.2f %-28s | spread: crown %5.2f base %5.2f %s'
              '  points %s faces %s' % (
                  d, beta, row['folded']['to_crown'], '/'.join(map(str, row['folded']['crown_pair'])),
                  row['folded']['to_base'], '/'.join(map(str, row['folded']['base_pair'])),
                  row['spread']['to_crown'], row['spread']['to_base'], '/'.join(map(str, row['spread']['base_pair'])),
                  row['wing_points'], row['cap_faces']), flush=True)
    json.dump(dict(note=__doc__.strip().splitlines()[0], fold_beta=fold, rows=rows),
              open(os.path.join(HERE, 'whatif', 'reverse_swing.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
