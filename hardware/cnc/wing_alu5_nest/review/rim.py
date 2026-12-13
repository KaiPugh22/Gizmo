import numpy as np, sys
from scipy import ndimage as ndi
for fn in sys.argv[1:]:
    s = np.load(fn); top, bot, metal = s['top'], s['bot'], s['metal']
    th = np.clip(top - bot, 0, None) * metal
    lab, n = ndi.label(th > 0.05)
    sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1)) * 0.0025
    cap = lab == (np.argmin(np.abs(sizes - 1556)) + 1)
    pocket = cap & (bot > -5 + 0.01)
    outside = ~cap
    d = ndi.distance_transform_edt(~outside) * 0.05
    print(fn, 'min wall from any underside pocket to the cap outline %.3f' % d[pocket].min())
