"""Review: radial engagement and depth per section of the program."""
import sys, re, numpy as np
S = '/private/tmp/claude-501/s/983004606397/scratchpad/'
cnc, f = sys.argv[1], sys.argv[2]
secs = [(i, l.strip()[1:60]) for i, l in enumerate(open(cnc), 1) if l.startswith('(') and ('/6' in l)]
r = np.load(S + f)['rec']
line, g, F, L, Lz, ax, ay, az, bx, by, bz, vol, dep, dmin = r.T
R = 3.175 / 2
e = np.where(vol > 1e-5, R - dmin, 0)
sec_of = np.searchsorted([s[0] for s in secs], line) - 1
for k, (ln, name) in enumerate(secs):
    m = (sec_of == k) & (vol > 1e-4)
    if not m.any(): print('%6d %-60s no metal' % (ln, name)); continue
    full = m & (e > 2 * R - 0.05)
    # worst combination: depth x engagement
    load = dep * np.minimum(e, 2 * R)
    i = np.argmax(np.where(m, load, -1))
    print('%6d %-58s mv%5d vol%8.1f  maxdep %.2f  full-width moves %5d (max dep there %.2f, F %s)  worst dep*e %.2f at line %d (dep %.2f e %.2f F%g)' % (
        ln, name, m.sum(), vol[m].sum(), dep[m].max(), full.sum(), dep[full].max() if full.any() else 0,
        np.unique(F[full]).tolist(), load[i], line[i], dep[i], e[i], F[i]))
