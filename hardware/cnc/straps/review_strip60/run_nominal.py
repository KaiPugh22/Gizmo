import json, sys, math
import numpy as np
sys.path.insert(0, '.')
import gsim, check
from scipy.ndimage import label
mv = gsim.parse(check.PROG)
# --- static checks
tools = {}
bad = []
for m in mv:
    if 'pts' not in m: continue
    if m.get('arc_r_err', 0) > 0.002: bad.append(('arc radius mismatch', m['i'], m['line'], m['arc_r_err']))
print('moves', len(mv), 'arc errors', bad[:5])
# feed / plunge
stats = {}
for m in mv:
    if 'pts' not in m or m['kind'] == 0: continue
    p0, p1 = np.array(m['p0']), np.array(m['p1'])
    dxy = math.hypot(*(p1[:2] - p0[:2])) if m['kind'] == 1 else m['len']
    dzv = p1[2] - p0[2]
    key = (m['tool'], m['F'], m['S'])
    s = stats.setdefault(key, dict(n=0, maxplunge=0.0, maxramp_deg=0.0, lines=[]))
    s['n'] += 1
    if dzv < -1e-6:
        L = math.hypot(dxy, dzv)
        zrate = m['F'] * (-dzv) / L
        s['maxplunge'] = max(s['maxplunge'], round(zrate, 1))
        s['maxramp_deg'] = max(s['maxramp_deg'], round(math.degrees(math.atan2(-dzv, dxy)), 2))
for k, v in sorted(stats.items(), key=lambda kv: str(kv[0])): print('tool,F,S', k, {a: b for a, b in v.items() if a != 'lines'})
# min Z per tool
for t in (1, 3):
    zs = [m['p1'][2] for m in mv if m['tool'] == t and m['p1'][2] is not None]
    print('tool', t, 'min Z', min(zs))
# --- nominal sim with per-move piece tracking in the outline
W, L = check.W0, check.L0
Xg = None
track = []
CL = check.CLAMPS(W, L)
def per_move(sim, k, m, when, before=None):
    if 'Outline' not in m['sec']: return None
    lab, n = label(sim.surf > -2.0 + 0.02)
    if when == 'before':
        return (sim.surf.copy(), lab, n)
    s0, lab0, n0 = before
    taken = (s0 - sim.surf) > 0.005
    # which pieces of before was metal taken from
    ids = np.unique(lab0[taken & (lab0 > 0)])
    track.append(dict(k=k, i=m['i'], sec=m['sec'][:30], n_before=int(n0), n_after=int(n), from_ids=ids.tolist(),
                      areas={int(i): round(float((lab0 == i).sum() * sim.px ** 2), 1) for i in ids}))
    return None
sim, log = gsim.run(mv, W, L, per_move=per_move)
np.save('surf_nominal.npy', sim.surf)
rapids = [l for l in log if l['kind'] == 0]
print('rapids in metal', len(rapids), rapids[:3])
# deepest engagement per tool
for t in (1, 3):
    print('tool', t, 'max depth below existing surface in one move', max(l['deep'] for l in log if l['tool'] == t))
res = check.summarize(sim, W, L, 0, 0)
print(json.dumps({k: v for k, v in res.items() if k != 'pieces'}, indent=0))
for p in res['pieces']: print(p)
# piece-count history
last = None
for t in track:
    if t['n_after'] != last:
        print('outline move line', t['i'], t['sec'], 'pieces', t['n_before'], '->', t['n_after'], 'took from', t['areas'])
        last = t['n_after']
json.dump(track, open('track_nominal.json', 'w'))
ep = check.edge_profile(sim, W)
for side in ep:
    r = [x for x in ep[side] if x[1] < 2.0]
    print(side, 'rows with <2mm metal before channel:', len(r), r[:3], r[-3:] if r else '')
