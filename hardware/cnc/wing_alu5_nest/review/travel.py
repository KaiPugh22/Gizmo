"""Every move (rapid or feed) whose tool passes over a clamp spot (or off the plate edge beyond it, where the clamp body
and bolt stand) below the clamp height of 12."""
import sys, numpy as np
sys.path.insert(0, '.')
import gsim as G
NC = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_alu5_nest/nc/'
CL = [(-6, 26, 0, 36, 'long face', (1, 0)), (-95, 94, -85, 100, 'back', (0, 1)), (-68, 2, -62, 12, 'notch side', (-1, 0))]
FILES = ['1_SETUP1_UNDERSIDE_UP_cap_pockets_T1.cnc', '2a_SETUP2_facing_tip_channels_holes_bores_T1.cnc',
         '2a2_SETUP2_OPTIONAL_open_leaf_bores_to_4.14_T1.cnc', '2b_SETUP2_rack_teeth_T4.cnc',
         '2c_SETUP2_chamfer_countersinks_T3.cnc', '2d_SETUP2_OPTIONAL_cap_engraving_T2.cnc',
         '2e_SETUP2_outlines_then_freeing_LAST_T1.cnc']
for fn in FILES:
    under = fn.startswith('1_')
    zs = []
    hits = []
    for mv in G.parse(NC + fn, mirror=under):
        if mv['g'] == 'G28':
            continue
        P = mv['pts']
        zs.append(P[:, 2].max())
        for x0, y0, x1, y1, name, out in CL:
            # the toe plus everything outward of it (clamp body, bolt): extend the rect 30 off the plate
            ex0, ey0, ex1, ey1 = x0, y0, x1, y1
            if out == (1, 0): ex1 += 30
            if out == (-1, 0): ex0 -= 30
            if out == (0, 1): ey1 += 30
            # densify
            Q = np.vstack([np.linspace(a, b, max(2, int(np.linalg.norm(b[:2] - a[:2]) / 0.2) + 2)) for a, b in zip(P[:-1], P[1:])])
            dx = np.maximum(np.maximum(ex0 - Q[:, 0], 0), Q[:, 0] - ex1); dy = np.maximum(np.maximum(ey0 - Q[:, 1], 0), Q[:, 1] - ey1)
            d = np.hypot(dx, dy)
            m = (d <= 1.5875) & (Q[:, 2] < 12)
            if m.any():
                hits.append((name, mv['n'], mv['line'], round(float(Q[m, 2].min()), 2)))
    print(fn, 'travel Z used:', sorted(set(np.round(zs, 2)))[-4:], 'moves over a clamp below Z12:', len(hits), hits[:6])
