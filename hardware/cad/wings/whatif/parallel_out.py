"""
What-if for the wing out at the side parallel to the eye (Kai, 2026-12-11: "parallel to eye", then "Redesign for
parallel"): the least distance from every swinging part to the crown, right and left wing, fan folded and spread, at the
turntable angles given, for the wing as WINGS_OUT sets it. Prints and writes whatif/parallel_out<d>.json.
README "Spinning the other way".

    WINGS_OUT=12 ~/.local/share/crown-cad/bin/python -I whatif/parallel_out.py
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import wings as Wg  # noqa: E402
import wings_check as C  # noqa: E402
from mesh import triangles  # noqa: E402

BETAS = [float(b) for b in os.environ.get('BETAS', '-10,-7.5,-5,0,5').split(',')]


def main():
    A = Wg.Parts()
    trees, _ = C.master_trees()
    clouds = {s: {k: C.surface_points(triangles(v, 0.05)[0], seed=1) for k, v in A.swinging(s).items()}
              for s in (Wg.TRAVEL, 0.0)}
    mirror = np.diag([-1.0, 1, 1])
    off = np.array(Wg.LEFT_OFFSET)
    out = []
    for beta in BETAS:
        M = Wg.swing_mat(beta)
        for s, tag in ((Wg.TRAVEL, 'folded'), (0.0, 'spread')):
            for side in ('R', 'L'):
                rows = []
                for k, P in clouds[s].items():
                    Q = P @ M[:3, :3].T + M[:3, 3]
                    if side == 'L':
                        Q = Q @ mirror + off
                    for mk, (tree, _) in trees.items():
                        d = float(tree.query(Q, k=1, distance_upper_bound=25.0)[0].min())
                        rows.append((d, k, mk))
                rows.sort()
                worst = [(round(d, 2), k, mk[:50]) for d, k, mk in rows[:4]]
                out.append(dict(beta=beta, fan=tag, side=side, least=worst))
                print('out %.1f beta %6.1f %-6s %s  %s' % (Wg.WING_OUT, beta, tag, side, worst[:3]), flush=True)
    json.dump(out, open(os.path.join(HERE, 'whatif', 'parallel_out%g.json' % Wg.WING_OUT), 'w'), indent=1)


if __name__ == '__main__':
    main()
