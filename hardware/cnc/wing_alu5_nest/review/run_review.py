"""Review driver: simulate every posted file in order across both setups, independently. Writes review/sim_state.npz
and prints findings."""
import sys, os, math, json, numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import gsim as G
NC = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_alu5_nest/nc/'
dx = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
dy = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
dz = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
turn_dx = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0     # setup-2 zero off vs setup 1 (X)
tag = sys.argv[5] if len(sys.argv) > 5 else 'nominal'
track = tag in ('nominal', 'no2d', 'turn')
SKIP = os.environ.get('SKIP', '')
FILES = [('1_SETUP1_UNDERSIDE_UP_cap_pockets_T1.cnc', True),
         ('2a_SETUP2_facing_tip_channels_holes_bores_T1.cnc', False),
         ('2a2_SETUP2_OPTIONAL_open_leaf_bores_to_4.14_T1.cnc', False),
         ('2b_SETUP2_rack_teeth_T4.cnc', False),
         ('2c_SETUP2_chamfer_countersinks_T3.cnc', False),
         ('2d_SETUP2_OPTIONAL_cap_engraving_T2.cnc', False),
         ('2e_SETUP2_outlines_then_freeing_LAST_T1.cnc', False)]
XX, YY, metal = G.blank()
S = G.Sim(5.0, metal)
CLAMPS = [(-6, 26, 0, 36), (-95, 94, -85, 100), (-68, 2, -62, 12)]   # setup-2 X Y, from the headers/layout
cl_mask = np.zeros_like(metal)
for x0, y0, x1, y1 in CLAMPS:
    cl_mask |= (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)
print('clamp spots fully on metal:', bool((metal | ~cl_mask).all()))
def rect_dist(px, py, r):
    x0, y0, x1, y1 = r
    ddx = np.maximum(np.maximum(x0 - px, 0), px - x1); ddy = np.maximum(np.maximum(y0 - py, 0), py - y1)
    return np.hypot(ddx, ddy)
rep = dict(rapid=[], plunge=[], zspeed=[], feed={}, clampd=[1e9] * 3, loosecut=[], arcerr=0, t4=[], deepest={})
loose = np.zeros(metal.shape, np.int32)
def relabel():
    th = S.thick() > 0.05
    lab, n = ndi.label(th)
    keep = set(np.unique(lab[cl_mask & th])) - {0}
    out = np.where(np.isin(lab, list(keep)) | (lab == 0), 0, lab)
    return out, lab, n, keep
seq = 0
for fn, under in FILES:
    if SKIP and fn.startswith(SKIP):
        continue
    mir = under
    ox = dx if not under else dx   # same physical shift of the program in its own frame
    for mv in G.parse(NC + fn, mirror=mir, dx=(ox if not under else ox) + (0 if under else turn_dx), dy=dy, dz=dz):
        if mv['g'] == 'G28':
            continue
        tool, pts, g = mv['tool'], mv['pts'], mv['g']
        rep['arcerr'] = max(rep['arcerr'], mv['rerr'])
        zmin = pts[:, 2].min()
        key = (fn[:3], tool)
        rep['deepest'][key] = min(rep['deepest'].get(key, 0), zmin)
        if g != 0:
            rep['feed'].setdefault(key, set()).add(mv['F'])
            L3 = np.linalg.norm(pts[-1] - pts[0]); Lxy = np.linalg.norm(pts[-1, :2] - pts[0, :2])
            dzv = abs(pts[-1, 2] - pts[0, 2])
            if dzv > 1e-6 and L3 > 0:
                vz = mv['F'] * dzv / max(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)), 1e-9)
                if vz > 600.5:
                    rep['zspeed'].append((fn, mv['n'], mv['line'], round(vz)))
        # clamp distance for cuts below the top
        if zmin < -0.001:
            R = G.CUT_R[tool] if tool != 4 else 0.4
            if tool in (2, 3):   # cone radius at the top surface (z=0) or at the depth reached
                R = min(1.5875, (-zmin) * (1 if tool == 3 else G.TAN15) + (0.0475 if tool == 3 else 0.15))
            for ci, r in enumerate(CLAMPS):
                rr = r if not under else (-r[2], r[1], -r[0], r[3])
                dd = rect_dist(pts[:, 0], pts[:, 1], rr).min() - R
                rep['clampd'][ci] = min(rep['clampd'][ci], dd)
        if track and not under and loose.any():
            before = S.top.copy()
        inter, area, vol = S.stamp(pts, tool, under=under)
        if track and not under and loose.any():
            ch = (S.top < before - 0.01) & (loose > 0) & (before > S.bot + 0.01)
            if ch.any():
                rep['loosecut'].append((fn, mv['n'], mv['line'], int(ch.sum()), mv['comment'][:80]))
        if g == 0 and inter > 0.001:
            rep['rapid'].append((fn, mv['n'], mv['line'], round(inter, 3)))
        if g == 1 and len(pts) == 2 and np.allclose(pts[0, :2], pts[1, :2]) and pts[1, 2] < pts[0, 2] and inter > 0.001:
            rep['plunge'].append((fn, mv['n'], tool, mv['line'], round(inter, 3), mv['comment'][:70]))
        if tool == 4 and g != 0:
            Lxy = np.sum(np.linalg.norm(np.diff(pts[:, :2], axis=0), axis=1))
            if Lxy > 0.05:
                rep['t4'].append((area / Lxy, vol / Lxy, mv['F'], mv['n']))
        if track and g == 0 and '2e' in fn:
            loose, lab, n, keep = relabel()
        seq += 1
    print('done', fn, flush=True)
if track:
    np.savez_compressed(os.path.join(os.path.dirname(__file__), 'sim_state_%s.npz' % tag if tag != 'nominal' else 'sim_state.npz'), top=S.top, bot=S.bot, metal=metal)
rep['feed'] = {str(k): sorted(v) for k, v in rep['feed'].items()}
rep['deepest'] = {str(k): round(v, 3) for k, v in rep['deepest'].items()}
t4 = np.array(rep.pop('t4')) if rep['t4'] else np.zeros((0, 4))
print(tag, 'rapids into metal:', len(rep['rapid']), rep['rapid'][:10])
print(tag, 'feed plunges into metal:', len(rep['plunge']))
for p in rep['plunge'][:40]:
    print('   ', p)
print(tag, 'Z speed > 600:', len(rep['zspeed']), rep['zspeed'][:5])
print(tag, 'clamp spot min cutter distance:', [round(c, 3) for c in rep['clampd']])
print(tag, 'arc radius mismatch max', rep['arcerr'])
print(tag, 'deepest', rep['deepest'])
print(tag, 'feeds', rep['feed'])
if len(t4):
    print(tag, 'T4 width per mm (area removed / length): max %.3f, p99 %.3f; vol/len max %.4f' % (t4[:, 0].max(), np.percentile(t4[:, 0], 99), t4[:, 1].max()))
    np.save(os.path.join(os.path.dirname(__file__), 't4_%s.npy' % tag), t4)
if track:
    print('cuts on loose pieces:', len(rep['loosecut']))
    for p in rep['loosecut'][:30]:
        print('   ', p)
    loose, lab, n, keep = relabel()
    sizes = ndi.sum(np.ones_like(lab), lab, index=range(1, n + 1)) * G.H * G.H
    print('final components:', n, 'clamped:', sorted(keep), 'areas', [round(s, 1) for s in sizes])

json.dump({k: (v if k != 'plunge' else [p for p in v if 'rack - hole' not in p[5]]) for k, v in rep.items()}, open(os.path.join(os.path.dirname(__file__), 'rep_%s.json' % tag), 'w'), indent=0, default=str)
