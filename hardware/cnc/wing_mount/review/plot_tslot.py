import sys, json, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_mount/review')
from gsim import parse
S = '/private/tmp/claude-501/s/983004606397/scratchpad/'
cnc, name, tf, out, l0, l1 = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6])
SEC = json.load(open(S + 'sections.json')); T = json.load(open(S + tf))
ORI = {'id': lambda P: P, 'rot180': lambda P: -P, 'mirX': lambda P: P * [-1, 1], 'mirY': lambda P: P * [1, -1]}
f = lambda P: ORI[T['ori']](np.array(P)) + T['off']
fig, ax = plt.subplots(figsize=(10, 12))
for z, c in (('6.0', 'k'), ('1.0', 'b')):
    for lp in SEC[name][z]:
        P = f(lp['outer']); ax.plot(*np.r_[P, P[:1]].T, c, lw=0.6)
        for h in lp['inner']: P = f(h); ax.plot(*np.r_[P, P[:1]].T, c, lw=0.6)
mv = [m for m in parse(cnc) if m['kind'] in ('G1', 'G2', 'G3', 'G0') and l0 <= m['line'] <= l1]
for m in mv:
    ax.plot([m['a'][0], m['b'][0]], [m['a'][1], m['b'][1]], 'r-' if m['kind'] != 'G0' else 'g--', lw=0.4)
ax.set_aspect('equal'); ax.grid(lw=0.2)
if len(sys.argv) > 7: ax.set_xlim(*map(float, sys.argv[7].split(','))); ax.set_ylim(*map(float, sys.argv[8].split(',')))
fig.savefig(out, dpi=110)
