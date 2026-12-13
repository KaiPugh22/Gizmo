"""Review run: simulate posted A then B for one side, compare with the STEP, write review_check_<side>.json."""
import sys, json, math, numpy as np
from scipy import ndimage
sys.path.insert(0, '.')
import rsim

NC = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_base/nc/'
side = sys.argv[1]
W, L, T = [float(v) for v in sys.argv[2:5]]
files = sys.argv[5:] if len(sys.argv) > 5 else [NC + 'base_%s_A_face_counterbores_spots_T1_T2.cnc' % side,
                                                  NC + 'base_%s_B_holes_pocket_window_outline_T1.cnc' % side]
OFF = [float(v) for v in __import__('os').environ.get('ZOFF', '0 0 0').split()]   # zero error: added to every program coordinate
M = rsim.Map(W, L, T)
rep = dict(side=side, blank=[W, L, T], files=files, zero_offset=OFF)
rapid_hits, plunges, zspeed, loads, first_after_tc, ext = [], [], [], [], [], {}
deep = {}
for fi, f in enumerate(files):
    mv_all = rsim.parse(f)
    tool, last_tc = None, False
    for mv in mv_all:
        if mv['kind'] == 'TC':
            tool = mv['tool']; last_tc = True; continue
        if mv['kind'] == 'G28':
            continue
        if None in mv['p0']:
            # first move after a tool change: from the setter (unknown position). XY must not move before a high Z.
            first_after_tc.append(dict(file=fi, line=mv['line'], p1=mv['p1'], kind=mv['kind']))
            continue
        if last_tc:
            first_after_tc.append(dict(file=fi, line=mv['line'], p0=mv['p0'], p1=mv['p1'], kind=mv['kind']))
            last_tc = False
        T_ = rsim.TOOLS[tool]
        mvo = dict(mv); mvo['p0'] = [a + b for a, b in zip(mv['p0'], OFF)]; mvo['p1'] = [a + b for a, b in zip(mv['p1'], OFF)]
        P, Lxy, r, da = rsim.pieces(mvo)
        vol, dep, cells = 0.0, -1e9, 0
        for a, b in zip(P[:-1], P[1:]):
            z = min(a[2], b[2])
            v, d, c = M.sweep(a[:2], b[:2], z, T_)
            vol += v; dep = max(dep, d); cells += c
        e = ext.setdefault(tool, [[1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]])
        for k in range(3):
            e[0][k] = min(e[0][k], P[:, k].min()); e[1][k] = max(e[1][k], P[:, k].max())
        dz = mv['p1'][2] - mv['p0'][2]
        L3 = math.hypot(Lxy, dz)
        deep[tool] = min(deep.get(tool, 0), P[:, 2].min())
        if mv['kind'] == 'G0':
            if dep > -0.05:
                rapid_hits.append(dict(file=fi, line=mv['line'], sect=mv['sect'], metal_over_tool=round(dep, 3), vol=round(vol, 4)))
            continue
        if Lxy < 1e-9 and dz < 0 and vol > 0.002:
            plunges.append(dict(file=fi, line=mv['line'], tool=tool, sect=mv['sect'], vol=round(vol, 3), depth=round(dep, 3), F=mv['F']))
        if L3 > 0 and abs(dz) > 1e-9 and mv['F'] * abs(dz) / L3 > 600.5:
            zspeed.append(dict(file=fi, line=mv['line'], vz=round(mv['F'] * abs(dz) / L3)))
        if L3 > 1e-9 and vol > 0:
            revs = L3 / mv['F'] * mv['S']
            loads.append(dict(file=fi, line=mv['line'], tool=tool, sect=mv['sect'][:70], F=mv['F'], S=mv['S'], len=round(L3, 3),
                              vol=round(vol, 4), per_rev=round(vol / revs, 4), depth=round(dep, 3), xy=[round(v, 3) for v in mv['p1']]))
    np.save('h_%s_after_%d.npy' % (side, fi), M.h)
rep['first_move_after_tool_change'] = first_after_tc
rep['rapids_in_metal'] = rapid_hits
rep['straight_plunges_into_metal'] = plunges
rep['z_speed_over_600'] = zspeed
rep['extents_tool_centre'] = {k: v for k, v in ext.items()}
rep['deepest_tip'] = deep
loads.sort(key=lambda d: -d['per_rev'])
rep['worst_loads'] = loads[:40]
json.dump(loads, open('loads_%s.json' % side, 'w'))
json.dump(rep, open('review_sim_%s%s.json' % (side, '' if OFF == [0, 0, 0] else '_off_' + '_'.join('%g' % v for v in OFF)), 'w'), indent=1, default=float)
print(json.dumps({k: (v if not isinstance(v, list) else v[:12]) for k, v in rep.items()}, indent=1, default=float)[:6000])
