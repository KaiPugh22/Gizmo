"""For every restart whose touch-off spot gets cut inside its own row (+50) or the next row: how much of the bit
still sits on the faced face, and is the centre itself cut, at the cut line and at the row's end."""
import json, re, os, sys
import numpy as np
sys.path.insert(0, '.')
import review, sim
ROOT = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_oak/nc'
job = sys.argv[1]; log = sys.argv[2]
J = review.JOBS[job]
idx = open(os.path.join(ROOT, job, 'resume', 'INDEX.md')).read()
rows = {}
for sec in re.split(r'\n## ', idx)[1:]:
    m = re.match(r'`(\w+)\.cnc`', sec)
    if not m: continue
    rr = re.findall(r'\| (\d+) - (\d+) \| [\d.]+ - [\d.]+ \| [\d.]+ - [\d.]+ \| (?:`resume/([^`]+)`|the original)', sec)
    rows[m.group(1)] = [(int(a), int(b), f) for a, b, f in rr]
res = [json.loads(s) for s in open(log) if s.startswith('{"file"')]
todo = []
for r in res:
    for tag, cut in (('', r.get('touch_cut_by')), ('eng', (r.get('with_engraving') or {}).get('touch_cut_by'))):
        if not cut or cut[1] is None: continue
        prog = r['file'].split('_from_')[0]
        rl = rows[prog]; k = next(i for i, x in enumerate(rl) if x[2] == r['file'])
        end = rl[k][1]; end2 = rl[k + 1][1] if k + 1 < len(rl) else end
        if cut[1] > end2 + 50: continue
        l2 = open(os.path.join(ROOT, job, 'resume', r['file'])).readlines()[1]
        mt = re.search(r'Touch off at X([-\d.]+) Y([-\d.]+)', l2)
        todo.append((r['prog'], r['file'], float(mt.group(1)), float(mt.group(2)), cut[1], end, end2, tag))
by = {}
for t in todo: by.setdefault((t[0], t[7]), []).append(t)
blank = sim.Map(J['W'], J['L'])
cache = {}
for (prog, tag), ts in by.items():
    lines = sorted(set(sum([[t[4] + 1, min(t[5] + 50, 10 ** 9), t[6] + 50] for t in ts], [])))
    if prog == 'TOP' or prog == 'BOTTOM_page':
        start = blank
    else:
        if 'page' not in cache: cache['page'] = review.run_orig(job, 'BOTTOM_page', blank, [])
        start = sim.Map(J['W'], J['L'], cache['page']['final'])
        if tag == 'eng':
            if 'eng' not in cache: cache['eng'] = review.run_orig(job, 'BOTTOM_engrave', start, [])
            start = sim.Map(J['W'], J['L'], cache['eng']['final'])
    O = review.run_orig(job, prog, start, lines)
    level = -(J['ftop'] if prog == 'TOP' else J['fbot'])
    for (_, f, tx, ty, cl, end, end2, _t) in ts:
        h = None
        xs = (np.arange(O['final'].shape[0]) + .5) * .1; ys = (np.arange(O['final'].shape[1]) + .5) * .1
        X, Y = np.meshgrid(xs, ys, indexing='ij'); d = np.hypot(X - tx, Y - ty) <= 1.5875
        out = []
        for L in (cl + 1, end + 50, end2 + 50):
            h = O['snaps'][min(L, max(O['snaps']))] if L in O['snaps'] else O['final']
            v = h[d]; c = h[int(tx / .1), int(ty / .1)]
            out.append('before %d: %.0f%% of the bit on the faced face, centre %.3f, lowest %.3f' % (L, 100 * np.mean(np.abs(v - level) < 0.02), c, v.min()))
        print('%s%s touch X%.1f Y%.1f cut at %d; row ends %d, next row ends %d\n    %s' % (tag and 'ENG ', f, tx, ty, cl, end, end2, '\n    '.join(out)), flush=True)
