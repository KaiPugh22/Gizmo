"""Stack: (1) the STEPs: top vs mid vs bot through features in each part's own frame; (2) every program's hole centres
(arc centres of the 3.4 and 8.5 sections) fitted to its STEP by a quarter turn + shift, never a mirror: the residual."""
import json, re, glob, math, collections
import numpy as np
S = json.load(open('steps.json'))
def inner(k, lvl):
    cs = []
    for f in S[k]['levels'][lvl]:
        for w in f['inner']:
            a = np.array(w); x, y = a[:, 0], a[:, 1]
            cr = x * np.roll(y, -1) - np.roll(x, -1) * y; A = 0.5 * cr.sum()
            cs.append((round(abs(A), 2), (x + np.roll(x, -1)) @ cr / (6 * A), (y + np.roll(y, -1)) @ cr / (6 * A)))
    return sorted(cs)
def outer(k, lvl):
    return np.array(S[k]['levels'][lvl][0]['outer'])
rep = {}
for side in 'LR':
    t = inner(side, '0.05'); m = inner(side + '_mid', '1.0'); b = inner(side + '_bot', '1.0')
    def thr(cs): return [c for c in cs if 8 < c[0] < 10 or 50 < c[0] < 62 or c[0] > 200]
    tt, mm, bb = thr(t), thr(m), thr(b)
    def cmp(p, q):
        if len(p) != len(q): return ('count', len(p), len(q))
        return round(max(min(math.hypot(a[1] - c[1], a[2] - c[2]) + abs(a[0] - c[0]) / 10 for c in q) for a in p), 4)
    ot, om, ob = outer(side, '0.05'), outer(side + '_mid', '1.0'), outer(side + '_bot', '1.0')
    from matplotlib.path import Path
    def hd(p, q):   # symmetric max distance, sampled
        from scipy.spatial import cKDTree
        return round(max(cKDTree(q).query(p)[0].max(), cKDTree(p).query(q)[0].max()), 4)
    rep[side] = dict(top_features=[(c[0], round(c[1], 3), round(c[2], 3)) for c in tt], mid_vs_top=cmp(tt, mm), bot_vs_top=cmp(tt, bb),
                     outline_mid_vs_top=hd(ot, om), outline_bot_vs_top=hd(ot, ob))
# programs
def centres(fn):
    out = collections.defaultdict(list); sec = ''; x = y = 0
    for raw in open(fn):
        s = raw.strip()
        if s.startswith('('): sec = s; continue
        w = dict((m.group(1), float(m.group(2))) for m in re.finditer(r'([A-Z])\s*(-?[0-9.]+)', s))
        if s.startswith('G3') or s.startswith('G2'):
            if ('3.4 hole' in sec) or ('8.5 bore' in sec):
                kind = '34' if '3.4 hole' in sec else '85'
                out[(sec if kind == '34' else sec + str(len(out)))].append((kind, round(x + w.get('I', 0), 4), round(y + w.get('J', 0), 4)))
        x = w.get('X', x); y = w.get('Y', y)
    res = []
    for k, v in out.items():
        c = collections.Counter(v).most_common(1)[0][0]; res.append(c)
    return res
def rot(k):
    c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]; return np.array([[c, -s], [s, c]], float)
progs = sorted(glob.glob('../nc/*/*.cnc'))
pr = {}
for fn in progs:
    cs = centres(fn)
    c34 = np.array([c[1:] for c in cs if c[0] == '34']); c85 = np.array([c[1:] for c in cs if c[0] == '85'])
    # dedupe 8.5 centres
    c85 = np.unique(np.round(c85, 3), axis=0)
    fits = []
    for side in 'LR':
        for lay, lvl in (('', '0.05'), ('_mid', '1.0'), ('_bot', '1.0')):
            st = inner(side + lay, lvl)
            s34 = np.array([c[1:] for c in st if 8 < c[0] < 10]); s85 = np.array([c[1:] for c in st if 50 < c[0] < 62])[0]
            for mir in (False, True):
                for k in range(4):
                    A = rot(k) @ (np.diag([-1., 1.]) if mir else np.eye(2))
                    for p85 in c85:
                        t = p85 - A @ s85
                        q = s34 @ A.T + t
                        d = np.array([np.hypot(*(c34 - qq).T).min() for qq in q])
                        if d.max() < 0.01:
                            fits.append(dict(step=side + (lay or '_top'), mirror=mir, deg=90 * k, t=[round(v, 4) for v in t], resid=round(float(d.max()), 5)))
    pr[fn.split('/')[-1]] = dict(n34=len(c34), n85=len(c85), fits=fits)
rep['programs'] = pr
json.dump(rep, open('stack_check.json', 'w'), indent=1, default=float)
print(json.dumps(rep, indent=1, default=float)[:7000])
