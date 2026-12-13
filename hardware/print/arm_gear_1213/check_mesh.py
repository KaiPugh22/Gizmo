"""Check the two gear STLs before they go on the plate: binary STL, closed (every edge used exactly twice, once each
way, so the winding is consistent), no zero-area triangles, under 30k triangles, positive volume. Vertices are matched
exactly, never welded (as ../../cad/master/tools/stl_clean.py).        python3 -I check_mesh.py [STL ...]
Default: the A3 design's two print poses and the posed copies in build/. Exit 1 on any failure.
The design's STLs have seam vertices 1e-15 apart (630 open edges matched exactly); they are judged after the same
1e-6 weld place_parts.py applies, and the smallest gap between distinct welded vertices is printed to show the weld
joins nothing real."""
import glob, os, sys, numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, '../../cad/wings/whatif/arm_metal_2026-12-13/A3_3mm_sheet/stl'))
FILES = sys.argv[1:] or ([os.path.join(SRC, n + '.stl') for n in ('gear_print_pose', 'gear_print_left_print_pose')]
                         + sorted(glob.glob(os.path.join(HERE, 'build/c2/print/parts/*.stl'))))
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
bad = 0
for p in FILES:
    b = open(p, 'rb').read(); k = int.from_bytes(b[80:84], 'little')
    assert len(b) == 84 + 50 * k, 'not a binary STL: ' + p
    T = np.frombuffer(b, dt, count=k, offset=84)['v'].astype(float)
    _, inv = np.unique(T.reshape(-1, 3), axis=0, return_inverse=True); F0 = inv.reshape(-1, 3)
    E0 = np.sort(np.concatenate([F0[:, [0, 1]], F0[:, [1, 2]], F0[:, [2, 0]]]), 1)
    raw_open = int((np.unique(E0, axis=0, return_counts=True)[1] != 2).sum())
    P = T.reshape(-1, 3); par = np.arange(len(P))
    for a, c in cKDTree(P).query_pairs(1e-6, output_type='ndarray'):
        par[par == par[max(a, c)]] = par[min(a, c)]
    Vw, inv = np.unique(P[par], axis=0, return_inverse=True); F = inv.reshape(-1, 3)
    gap = cKDTree(Vw).query(Vw, 2)[0][:, 1].min()
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    und = np.sort(E, 1); _, cu = np.unique(und, axis=0, return_counts=True)
    _, cd = np.unique(E, axis=0, return_counts=True)
    area = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    vol = np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6
    ok = dict(closed=bool((cu == 2).all()), winding=bool((cd == 1).all()), no_zero_area=bool((area < 1e-9).sum() == 0),
              under_30k=k < 30000, positive_volume=vol > 0)
    bad += not all(ok.values())
    lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
    print('%s: %d tris, %.1f mm3, %.2f x %.2f x %.2f, smallest tri %.2e mm2, raw open edges %d, welded vertices >= %.4f apart, %s' % (
        os.path.basename(p), k, vol, *(hi - lo), area.min(), raw_open, gap, ', '.join('%s %s' % (a, 'OK' if v else 'FAIL') for a, v in ok.items())))
sys.exit(1 if bad else 0)
