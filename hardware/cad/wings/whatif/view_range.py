"""
What the wings hide from the wearer, over a range of faces (Kai, 2026-12-10: "Don't do it based on my eyes. Try and do
it more generally"). For the wing design as set by WINGS_OUT / WINGS_TRIM (wings.py; 0 = the design):

    WINGS_OUT=8 ~/.local/share/crown-cad/bin/python -I whatif/view_range.py

For each pose (folded, across the eye, spread) and each eye position in the grid, the wearer's forward window (az +-35,
el -15..35 deg, far objects) is rasterised at 0.5 deg per eye from both wings' parts (surface points 0.4 apart, each
part's mask closed with an 11 px disc so its own gaps don't count as seen, as the planning session's
wing_view_whatif.py does). Reported: each eye alone, seen by both (neither masked), seen by one only (XOR), seen by
neither (AND), and the straight-ahead patch (az +-10, el +-5) hidden from both and hidden from either.
Eye grid: spacing 54 / 62 / 72 mm, 38 / 48 / 58 below the band's centreline, y 85 / 88 / 91 (the head model's eyes are
at (+-31, 88, -48)). Writes whatif/view_out<OUT>_trim<TRIM>.json.
"""
import json
import os
import sys
import time

import numpy as np
from scipy.ndimage import binary_closing

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import wings as W  # noqa: E402
import wings_check as C  # noqa: E402
from mesh import triangles  # noqa: E402

RES = 0.5
AZ, EL = (-60.0, 60.0), (-40.0, 50.0)
NW, NH = int((AZ[1] - AZ[0]) / RES), int((EL[1] - EL[0]) / RES)
yy, xx = np.mgrid[-5:6, -5:6]
DISK = (xx ** 2 + yy ** 2) <= 25
SPACING = (54.0, 62.0, 72.0)
BELOW = (38.0, 48.0, 58.0)
FWD = (85.0, 88.0, 91.0)


def win_slice(m):
    i0, i1 = int((-15 - EL[0]) / RES), int((35 - EL[0]) / RES)
    j0, j1 = int((-35 - AZ[0]) / RES), int((35 - AZ[0]) / RES)
    return m[i0:i1, j0:j1]


def centre_slice(m):
    i0, i1 = int((-5 - EL[0]) / RES), int((5 - EL[0]) / RES)
    j0, j1 = int((-10 - AZ[0]) / RES), int((10 - AZ[0]) / RES)
    return m[i0:i1, j0:j1]


def clouds(t):
    A = W.Parts()
    L = W.LeftParts(A)
    out = []
    for P in (A.crown(t), L.crown(t)):
        for k, v in P.items():
            pts = C.surface_points(triangles(v, 0.1)[0], 0.4)
            out.append(pts)
    return out


def mask(parts, eye):
    m = np.zeros((NH, NW), bool)
    for P in parts:
        v = P - eye
        f = v[:, 1] > 3
        if not f.any():
            continue
        az = np.degrees(np.arctan2(v[f, 0], v[f, 1]))
        el = np.degrees(np.arctan2(v[f, 2], np.hypot(v[f, 0], v[f, 1])))
        ix = ((az - AZ[0]) / RES).astype(int)
        iy = ((el - EL[0]) / RES).astype(int)
        ok = (ix >= 0) & (ix < NW) & (iy >= 0) & (iy < NH)
        if not ok.any():
            continue
        g = np.zeros((NH, NW), bool)
        g[iy[ok], ix[ok]] = True
        m |= binary_closing(np.pad(g, 6), DISK)[6:-6, 6:-6]
    return m


def stats(mL, mR):
    wl, wr = win_slice(mL), win_slice(mR)
    both_hidden = win_slice(mL & mR).mean()
    one = win_slice(mL ^ mR).mean()
    return dict(left=round(wl.mean() * 100, 1), right=round(wr.mean() * 100, 1),
                neither=round(both_hidden * 100, 1), one_only=round(one * 100, 1),
                both=round((1 - both_hidden - one) * 100, 1),
                ahead_hidden_from_both=round(centre_slice(mL & mR).mean() * 100, 1),
                ahead_hidden_from_one=round(centre_slice(mL | mR).mean() * 100, 1))


def main():
    t0 = time.time()
    res = dict(wing_out=W.WING_OUT, hanger_trim=W.HANGER_TRIM, res_deg=RES, grid=dict(spacing=SPACING, below=BELOW, y=FWD))
    for t, tag in ((0.0, 'folded'), (1.0, 'in'), (2.0, 'spread')):
        parts = clouds(t)
        rows = []
        for sp in SPACING:
            for b in BELOW:
                for y in FWD:
                    eL, eR = np.array([-sp / 2, y, -b]), np.array([sp / 2, y, -b])
                    r = stats(mask(parts, eL), mask(parts, eR))
                    rows.append(dict(spacing=sp, below=b, y=y, **r))
        typ = [r for r in rows if r['spacing'] == 62 and r['below'] == 48 and r['y'] == 88][0]
        worst = dict(neither=max(rows, key=lambda r: r['neither']),
                     ahead_hidden_from_both=max(rows, key=lambda r: r['ahead_hidden_from_both']),
                     each_eye=max(rows, key=lambda r: max(r['left'], r['right'])),
                     both_seen_least=min(rows, key=lambda r: r['both']))
        res[tag] = dict(typical=typ, worst=worst, rows=rows)
        print(tag, 'typical', typ)
        print(tag, 'worst neither', worst['neither']['neither'], 'worst ahead hidden from both',
              worst['ahead_hidden_from_both']['ahead_hidden_from_both'], 'at', {k: worst['ahead_hidden_from_both'][k] for k in ('spacing', 'below', 'y')})
    res['seconds'] = round(time.time() - t0, 1)
    fn = os.path.join(HERE, 'view_out%g_trim%g.json' % (W.WING_OUT, W.HANGER_TRIM))
    json.dump(res, open(fn, 'w'), indent=1)
    print(fn, res['seconds'], 's')


if __name__ == '__main__':
    main()
