"""Review: compare a simulated height map with the STEP; find the placement independently; report."""
import sys, json, math, numpy as np
from matplotlib.path import Path
from scipy import ndimage
S = '/private/tmp/claude-501/s/983004606397/scratchpad/'
SEC = json.load(open(S + 'sections.json'))

def poly_mask(loops, X, Y, T):
    """Material mask of a section (outer minus holes) under transform T (function on Nx2 STEP pts -> blank)."""
    P = np.c_[X.ravel(), Y.ravel()]
    m = np.zeros(len(P), bool)
    for lp in loops:
        o = Path(T(np.array(lp['outer'])))
        mm = o.contains_points(P)
        for h in lp['inner']:
            mm &= ~Path(T(np.array(h))).contains_points(P)
        m |= mm
    return m.reshape(X.shape)

def target(name, X, Y, T, plate):
    hi = poly_mask(SEC[name]['6.0'], X, Y, T); lo = poly_mask(SEC[name]['1.0'], X, Y, T)
    tz = np.full(X.shape, -np.inf)
    tz[lo] = -(plate - 2.0); tz[hi] = 0.0
    return tz, hi, lo

ORI = {'id': lambda P: P, 'rot180': lambda P: -P, 'mirX': lambda P: P * [-1, 1], 'mirY': lambda P: P * [1, -1]}

def register(name, h, xs, ys, plate, comp_mask):
    """Place the STEP onto the sim's freed piece: orientation by IoU, translation by bbox then fine search."""
    X, Y = np.meshgrid(xs, ys)
    jj, ii = np.nonzero(comp_mask)
    cb = np.array([xs[ii].min(), ys[jj].min(), xs[ii].max(), ys[jj].max()])
    best = None
    for k, f in ORI.items():
        allp = f(np.vstack([np.array(l['outer']) for l in SEC[name]['1.0']]))
        mn = allp.min(0); mx = allp.max(0)
        off = (cb[:2] + cb[2:]) / 2 - (mn + mx) / 2
        T = lambda P, f=f, off=off: f(P) + off
        sel = (X > cb[0] - 2) & (X < cb[2] + 2) & (Y > cb[1] - 2) & (Y < cb[3] + 2)
        _, _, lo = target(name, X[sel], Y[sel], T, plate)
        iou = (lo & comp_mask[sel]).sum() / (lo | comp_mask[sel]).sum()
        if best is None or iou > best[0]:
            best = (iou, k, off)
    return best, cb
