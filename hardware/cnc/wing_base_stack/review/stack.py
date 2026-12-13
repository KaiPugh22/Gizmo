import json, sys, math, glob
import numpy as np
from matplotlib.path import Path
rows = {}
for f in sorted(glob.glob('out_*.json')):
    d = json.load(open(f))
    for k, p in d['parts'].items():
        rows.setdefault(k[0], []).append((f[4:-5] + ':' + k, p['feats_own_frame']))
res = {}
for side, lst in rows.items():
    ref_name, ref = lst[0]
    worst = {}
    for name, ft in lst:
        for key in ref:
            if key == 'outline_centroid_step': continue
            k2 = key
            if key.startswith('window'):
                # match by area: the through window
                pass
            if key not in ft: worst[key] = 'missing in ' + name; continue
            dd = math.hypot(ft[key][0] - ref[key][0], ft[key][1] - ref[key][1])
            worst[key] = max(worst.get(key, 0), round(dd, 4)) if not isinstance(worst.get(key, 0), str) else worst[key]
        # also against the STEP
        dd = math.hypot(ft['outline_centroid'][0] - ft['outline_centroid_step'][0], ft['outline_centroid'][1] - ft['outline_centroid_step'][1])
        worst['outline_vs_step_' + name] = round(dd, 4)
    res[side] = dict(files=[n for n, _ in lst], worst=worst)
print(json.dumps(res, indent=1))
# STEP to STEP: compare the through sections of top (deep), mid, bot rasterised
S = json.load(open('step_sections.json'))
def rast(loops, xs, ys):
    X, Y = np.meshgrid(xs, ys, indexing='ij'); P = np.c_[X.ravel(), Y.ravel()]
    m = np.zeros(len(P), bool)
    for l in loops: m ^= Path(np.array(l['pts'])[::2]).contains_points(P)
    return m
for side in 'RL':
    bb = S[side + '_top']['bbox']
    xs = np.arange(bb[0] - 0.5, bb[3] + 0.5, 0.025); ys = np.arange(bb[1] - 0.5, bb[4] + 0.5, 0.025)
    top = rast(S[side + '_top']['sections']['2.95'], xs, ys)
    mid = rast(S[side + '_mid']['sections']['1.95'], xs, ys)
    bot = rast(S[side + '_bot']['sections']['1.95'], xs, ys)
    print(side, 'STEP xor cells top/mid', int((top ^ mid).sum()), 'mid/bot', int((mid ^ bot).sum()), 'of', int(top.sum()))
    print(side, 'circles', [c for c in S[side+'_top']['cyl']] == [c for c in S[side+'_top']['cyl']])
