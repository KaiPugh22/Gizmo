"""Merge the sweep results into clearances.md (and clearances.json).
build/sweep_<lid>_v66*.json   the v66 lid against everything (one file, or one per group of kinds)
build/sweep_<lid>_new*.json   the strong lid against everything, the other lid being the strong one too
build/added_<lid>_*.json      the strong lid's added material alone (its surface more than 0.03 off v66's)"""
import json, sys, os, glob
D = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
def load(pat):
    out = {}
    for f in sorted(glob.glob(os.path.join(D, 'build', pat))):
        for k, v in json.load(open(f)).items():
            if k not in out or v['least'] < out[k]['least']: out[k] = v
    return out
R = {}
for lid in ('upper', 'lower'):
    R[lid] = dict(v66=load('sweep_%s_v66*.json' % lid), new=load('sweep_%s_new*.json' % lid), added=load('added_%s_*.json' % lid))
f3 = lambda e: '%.3f' % e['least'] if e else '> 1.2'
out = ['# Least clearances over the whole motion (mm)', '',
       'Lid angles every 2.5 deg (upper -5..50, lower -50..5), pitch -25..25 every 5 deg, yaw servo 62..118 every 8 deg (yaw',
       'about +-30), the other lid over its own range.  "v66": the lid as printed now.  "new": the strong lid, the other lid',
       'being the strong one too.  "added only": the strong lid\'s added material alone, so the nearest approach of what is',
       'new.  "> 1.2" means nothing came within 1.2 mm.  Negative = overlap.  "where" is the spot on the lid and the pose of',
       'the added-material figure (or of the new one where nothing added comes within 1.2).', '']
js = {}
for lid in ('upper', 'lower'):
    r = R[lid]
    out += ['## %s lid' % lid.capitalize(), '', '| next to | v66 | new | added only | note | where |', '| --- | --- | --- | --- | --- | --- |']
    names = sorted(set(r['v66']) | set(r['new']) | set(r['added']),
                   key=lambda n: min(r[t].get(n, {'least': 9})['least'] for t in ('v66', 'new', 'added')))
    for n in names:
        a, b, c = r['v66'].get(n), r['new'].get(n), r['added'].get(n)
        note = ''
        if 'M2 screw' in n and b and b['least'] < 0:
            note = 'designed: the screw threads into the crank\'s pilot'
        elif b and b['least'] < 0:
            note = 'OVERLAP'
        elif a and b and b['least'] < a['least'] - 0.02:
            note = 'closer by %.2f' % (a['least'] - b['least'])
        w = c or b
        where = ''
        if w:
            x, rho, th = w['at_lid_x_rho_theta']
            where = 'x %.1f, r %.1f, %.0f deg; %s' % (x, rho, th, ', '.join('%s %g' % kv for kv in w['pose'].items()))
        out.append('| %s | %s | %s | %s | %s | %s |' % (n, f3(a), f3(b), f3(c), note, where))
        js['%s lid / %s' % (lid, n)] = dict(v66=a, new=b, added_only=c)
    out.append('')
open(os.path.join(D, 'clearances.md'), 'w').write('\n'.join(out) + '\n')
json.dump(js, open(os.path.join(D, 'clearances.json'), 'w'), indent=1)
print('\n'.join(out))
