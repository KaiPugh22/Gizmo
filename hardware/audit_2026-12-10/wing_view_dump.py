"""Dump surface points of every wing part (both wings, folded and spread) in the crown frame, for a wearer's-eye picture."""
import os, sys
import numpy as np
W = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings'
sys.path.insert(0, W); sys.path.insert(0, os.path.join(W, 'tools'))
import wings as Wg
import wings_check as C
from mesh import triangles
A = Wg.Parts(); L = Wg.LeftParts(A)
out = {}
for t, tag in ((0.0, 'folded'), (2.0, 'spread')):
    for side, P in (('R', A), ('L', L)):
        for k, v in P.crown(t).items():
            pts = C.surface_points(triangles(v, 0.15)[0], 0.5).astype(np.float32)
            out[f'{tag}|{side}|{k}'] = pts
            print(tag, side, k, len(pts), pts.min(0).round(1), pts.max(0).round(1), flush=True)
np.savez_compressed('view_pts.npz', **out)
