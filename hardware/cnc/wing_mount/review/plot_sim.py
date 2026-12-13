import sys, json, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
S = '/private/tmp/claude-501/s/983004606397/scratchpad/'
simf, out = sys.argv[1], sys.argv[2]; specs = sys.argv[3].split(',')
d = np.load(S + simf); h, xs, ys = d['h'], d['xs'], d['ys']
SEC = json.load(open(S + 'sections.json'))
ORI = {'id': lambda P: P, 'rot180': lambda P: -P, 'mirX': lambda P: P * [-1, 1], 'mirY': lambda P: P * [1, -1]}
fig, ax = plt.subplots(figsize=(12, 14))
ax.imshow(np.clip(h, -10.5, 0), origin='lower', extent=[xs[0], xs[-1], ys[0], ys[-1]], cmap='viridis', interpolation='nearest')
for sp in specs:
    name, tj = sp.split(':'); T = json.load(open(S + tj)); f = lambda P: ORI[T['ori']](np.array(P)) + T['off']
    for z, c in (('6.0', 'r'), ('1.0', 'w')):
        lp = SEC[name][z][0]
        for P in [lp['outer']] + lp['inner']:
            P = f(P); ax.plot(*np.r_[P, P[:1]].T, c, lw=0.5)
if len(sys.argv) > 4: ax.set_xlim(*map(float, sys.argv[4].split(':'))); ax.set_ylim(*map(float, sys.argv[5].split(':')))
ax.set_aspect('equal'); ax.grid(lw=0.2)
fig.savefig(out, dpi=100, bbox_inches='tight')
