"""Review: exact (sub-grid) wall check: the cutter's distance to the STEP walls at every 0.01 of every cutting move.
usage: exact_gouge.py prog.cnc plate NAME:Tjson [NAME:Tjson]"""
import sys, json, math, numpy as np
from matplotlib.path import Path
from scipy.spatial import cKDTree
sys.path.insert(0, '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_mount/review')
from gsim import parse
S = '/private/tmp/claude-501/s/983004606397/scratchpad/'
SEC = json.load(open(S + 'sections.json'))
ORI = {'id': lambda P: P, 'rot180': lambda P: -P, 'mirX': lambda P: P * [-1, 1], 'mirY': lambda P: P * [1, -1]}
R = 3.175 / 2
cnc, plate = sys.argv[1], float(sys.argv[2])
web = -(plate - 2)
def dense(P, step=0.004):
    P = np.r_[P, P[:1]]; out = []
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        out.append(a + (b - a) * np.arange(n)[:, None] / n)
    return np.vstack(out)
regions = []
for spec in sys.argv[3:]:
    name, tj = spec.split(':'); T = json.load(open(S + tj)); f = lambda P, T=T: ORI[T['ori']](np.array(P)) + T['off']
    for z in ('6.0', '1.0'):
        lp = SEC[name][z][0]
        outer = f(lp['outer']); holes = [f(hh) for hh in lp['inner']]
        bpts = np.vstack([dense(outer)] + [dense(hh) for hh in holes])
        regions.append(dict(name=name, z=z, tree=cKDTree(bpts), outer=Path(outer), holes=[Path(hh) for hh in holes]))
mv = [m for m in parse(cnc) if m['kind'] in ('G1', 'G2', 'G3')]
pts = []; zs = []; lines = []
for m in mv:
    a, b = np.array(m['a']), np.array(m['b'])
    if min(a[2], b[2]) >= 0: continue
    n = max(1, int(math.ceil(np.linalg.norm(b[:2] - a[:2]) / 0.01)))
    t = np.arange(n + 1)[:, None] / n
    P = a + (b - a) * t
    pts.append(P); lines.append(np.full(len(P), m['line']))
P = np.vstack(pts); L = np.concatenate(lines)
P = P[P[:, 2] < 0]; L = L[:len(P)] if False else L[np.vstack(pts)[:, 2] < 0]
print('samples', len(P))
worst = {}
for rg in regions:
    # which samples see this section: block (6.0) for any depth below 0; footprint (1.0) only at or below the web top
    sel = np.ones(len(P), bool) if rg['z'] == '6.0' else (P[:, 2] < web - 1e-4)
    Q = P[sel, :2]; LL = L[sel]
    d, _ = rg['tree'].query(Q, distance_upper_bound=R + 0.3)
    close = np.isfinite(d)
    inside = np.zeros(len(Q), bool)
    idx = np.nonzero(close)[0]
    ins = rg['outer'].contains_points(Q[idx])
    for hp in rg['holes']: ins &= ~hp.contains_points(Q[idx])
    inside[idx] = ins
    sd = np.where(inside, -d, d)       # signed distance of the cutter centre from the material (outside +)
    g = np.where(close, R - sd, -1)    # >0 = into the material
    k = np.argmax(g)
    key = '%s %s' % (rg['name'], 'block (z 2-10)' if rg['z'] == '6.0' else 'footprint (z 0-2)')
    worst[key] = dict(max_into_material=round(float(g[k]), 4), at=[round(float(v), 3) for v in P[sel][k]], line=int(LL[k]),
                      samples_over_0p01=int((g > 0.01).sum()), samples_over_0p02=int((g > 0.02).sum()))
print(json.dumps(worst, indent=1))
