"""Add the print-only foot to each posed lid: a one-layer (0.2 mm) pad on the bed under each pivot ear.

In the lune-up pose each ear's C-clip opens downward, so the lid touches the bed only on one tip of each clip (the other is 0.7-0.8 mm up).
The pad takes those tips into the first layer and reaches 5 mm round them (it is the brim; no Orca brim on top).
It lies under the clip opening, below the bore (after the final turn: upper bore bottom z 0.53, lower 1.38), so nothing fills the bore.
After printing: snap the pad off and file the four clip tips flush. Nothing else on the lid touches it.
Writes build/c2/print/parts/<lid>.stl (lid + pad, one mesh, as printed) and build/foot.json."""
import os, sys, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import stl_io
T, REACH, CLEAR = 0.2, 5.0, 1.0
def box(x0, x1, y0, y1, z0, z1):
    c = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]])
    f = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    return c[np.array(f)]
info = {}
for n in ['upper_lid', 'lower_lid']:
    V = stl_io.read(os.path.join(HERE, 'build', 'posed_%s.stl' % n)); P = V.reshape(-1, 3)
    low = P[P[:, 2] < T - 0.01]          # everything that reaches into the first layer
    # cluster contacts by ear (x gaps > 10 mm)
    xs = np.sort(np.unique(low[:, 0].round(1))); groups = [[xs[0]]]
    for x in xs[1:]:
        (groups[-1].append(x) if x - groups[-1][-1] < 10 else groups.append([x]))
    pads = []
    for g in groups:
        m = (low[:, 0] >= g[0] - 0.05) & (low[:, 0] <= g[-1] + 0.05); q = low[m]
        x0, x1, y0, y1 = q[:, 0].min() - REACH, q[:, 0].max() + REACH, q[:, 1].min() - REACH, q[:, 1].max() + REACH
        # keep the pad off anything else that comes within 0.35 mm of the bed (the lower lid's crank-end clip, z 0.67)
        near = P[(P[:, 2] < 1.0) & ~((P[:, 0] >= g[0] - 1.5) & (P[:, 0] <= g[-1] + 1.5))]   # other features, not this ear
        for p in near:
            if y0 - CLEAR < p[1] < y1 + CLEAR and x0 - CLEAR < p[0] < x1 + CLEAR:
                if p[0] < g[0]: x0 = max(x0, p[0] + CLEAR)
                else: x1 = min(x1, p[0] - CLEAR)
        pads.append([round(v, 3) for v in (x0, x1, y0, y1)])
    lo = np.array([min(p[0] for p in pads), min(p[2] for p in pads)]); lo = np.minimum(lo, P[:, :2].min(0))
    shift = np.array([-lo[0], -lo[1], 0.0])
    out = [V + shift] + [box(p[0], p[1], p[2], p[3], 0, T) + shift for p in pads]
    stl_io.write(os.path.join(HERE, 'build', 'c2', 'print', 'parts', n + '.stl'), np.concatenate(out))
    stl_io.write(os.path.join(HERE, 'build', 'bare_%s.stl' % n), V + shift)   # same placement, no pad
    info[n] = dict(pads_xyxy=[[p[0] + shift[0], p[1] + shift[0], p[2] + shift[1], p[3] + shift[1]] for p in pads],
                   shift_from_posed=shift.tolist(), tip_contacts=len(low))
    print(n, 'contacts', len(low), 'pads', info[n]['pads_xyxy'])
json.dump(info, open(os.path.join(HERE, 'build', 'foot.json'), 'w'), indent=1)
