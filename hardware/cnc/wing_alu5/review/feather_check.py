"""Feather placement: json strokes through the reviewer's fitted cap transform vs the simulated top."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsim as G
from scipy import ndimage as ndi
FLIP = len(sys.argv) > 1
js = json.load(open('/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/engraving/cap_front.json'))
for side in 'RL':
    d = json.load(open('review_cap_%s.json' % side)); p = d['parts'][0]
    W, L, T = d['blank']; s = G.Sim(W, L, T)
    hi = np.load('cap_%s_hi.npy' % side); lo = np.load('cap_%s_lo.npy' % side)
    errs = []; skins = []
    for st in js['strokes']:
        for x, y, dep in st:
            if side == "L": x = -x
            P = np.array([x, y])
            for _ in range(p['rotk']): P = np.array([-P[1], P[0]])
            X, Y = P + [p['tx'], p['ty']]
            i = int(round((X + s.pad) / s.px - 0.5)); j = int(round((Y + s.pad) / s.px - 0.5))
            win = hi[i-1:i+2, j-1:j+2]
            errs.append(float(win.min()) + dep)
            skins.append((float((hi - lo)[i-1:i+2, j-1:j+2].min()), X, Y, dep))
    errs = np.array(errs)
    sk = min(skins)
    print(side, 'stroke points', len(errs), 'sim depth minus json depth: min %.3f max %.3f mean %.3f' % (errs.min(), errs.max(), errs.mean()),
          '| least skin under a stroke point %.3f at X%.2f Y%.2f (json depth %.2f)' % sk)
    print('   json deepest', max(pt[2] for st in js['strokes'] for pt in st))
