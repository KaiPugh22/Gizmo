"""Section by section: is every move of tops_4 the same move of the reviewed tops_1, turned and shifted per part?
Raw program words (G, X, Y, Z, I, J, F) compared, arcs by their I J turned too."""
import re, sys, math, json
import numpy as np
def secs(fn):
    out, cur, name, part = [], None, None, None
    x = y = z = 0.0; mode = None
    for ln, raw in enumerate(open(fn), 1):
        s = raw.strip()
        if s.startswith('(PART '):
            part = s[6:-1]
        if s.startswith('('):
            name = s
            cur = dict(name=s, part=part, moves=[], ln=ln); out.append(cur); continue
        if '(' in s: s = s[:s.index('(')].strip()
        w = dict((m.group(1), m.group(2)) for m in re.finditer(r'([A-Z])\s*(-?[0-9.]+)', s))
        if 'G' in w and w['G'] in '0123': mode = w['G']
        if not any(k in w for k in 'XYZ'):
            if cur is not None and s: cur['moves'].append(('raw', s))
            continue
        x = float(w.get('X', x)); y = float(w.get('Y', y)); z = float(w.get('Z', z))
        cur['moves'].append((mode, x, y, z, float(w.get('I', 0)) if 'I' in w else None, float(w.get('J', 0)) if 'J' in w else None, w.get('F'), 'X' in w, 'Y' in w, 'Z' in w))
    return out
a = secs(sys.argv[1]); b = secs(sys.argv[2])
# match by the section comment text with the part name
def key(s):
    return (s['name'], s['name'].split(' top')[0].strip('(') + ' top' if ' top ' in s['name'] else s['part'])
A = {}
for s in a: A.setdefault(key(s), []).append(s)
B = {}
for s in b: B.setdefault(key(s), []).append(s)
rot = {0: lambda x, y: (x, y), 90: lambda x, y: (-y, x), 180: lambda x, y: (-x, -y), 270: lambda x, y: (y, -x)}
rep = []
for k in B:
    if k not in A:
        rep.append(('only in new', k[0][:80])); continue
    for sa, sb in zip(A[k], B[k]):
        ma = [m for m in sa['moves'] if m[0] != 'raw']; mb = [m for m in sb['moves'] if m[0] != 'raw']
        ra = [m for m in sa['moves'] if m[0] == 'raw']; rb = [m for m in sb['moves'] if m[0] == 'raw']
        if len(ma) != len(mb):
            rep.append(('count', k[0][:70], len(ma), len(mb))); continue
        if not ma: 
            if ra != rb: rep.append(('raw differ', k[0][:60], ra, rb))
            continue
        best = None
        for deg, f in rot.items():
            pa = np.array([f(m[1], m[2]) for m in ma]); pb = np.array([(m[1], m[2]) for m in mb])
            # first move may be modal leftover; use all but compare XY only for moves that state X or Y
            t = np.median(pb - pa, axis=0)
            e = np.abs(pb - pa - t).max()
            if best is None or e < best[0]: best = (e, deg, t)
        e, deg, t = best
        f = rot[deg]
        bad = []
        for m1, m2 in zip(ma, mb):
            if m1[0] != m2[0] or m1[6] != m2[6] or abs(m1[3] - m2[3]) > 1e-6 or m1[7:] != m2[7:]:
                bad.append(('word', m1, m2)); continue
            if m1[4] is not None or m1[5] is not None:
                ij = f(m1[4] or 0, m1[5] or 0)
                if abs(ij[0] - (m2[4] or 0)) > 2e-4 or abs(ij[1] - (m2[5] or 0)) > 2e-4:
                    bad.append(('ij', m1, m2))
        rep.append(dict(sec=k[0][:60], part=k[1], n=len(ma), deg=deg, t=[round(v, 4) for v in t], xy_err=round(float(e), 5), bad=len(bad), bad_eg=bad[:2], raw_same=ra == rb))
for k in A:
    if k not in B: rep.append(('only in old', k[0][:80]))
json.dump(rep, open(sys.argv[3], 'w'), indent=1, default=str)
import collections
c = collections.Counter((r['part'], r['deg'], tuple(r['t'])) for r in rep if isinstance(r, dict))
print(c)
print([r for r in rep if not isinstance(r, dict) or r['bad'] or r['xy_err'] > 2e-4 or not r['raw_same']][:20])
