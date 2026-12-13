"""Fine engagement check of T4 on one gap of a posted program (review only).
usage: fine.py PROGRAM --gap-line N --region x0 x1 y0 y1 [--px 0.0025] [--ds 0.01] [--top 0]
Replays every move before T4 inside the region (T1 channel etc.), then the T4 moves from the gap's comment line to the next
comment/G0 Z2, stepping each move every ds and measuring, per step: removed area / ds (effective radial engagement),
spread of the removed cells square to travel (width), which side of the travel they are on (+ left = conventional
with M3), the axial depth, and the feed."""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gparse import parse, arc_points
ap = argparse.ArgumentParser()
ap.add_argument('prog'); ap.add_argument('--gap-line', type=int, required=True)
ap.add_argument('--region', nargs=4, type=float, required=True)
ap.add_argument('--px', type=float, default=0.0025); ap.add_argument('--ds', type=float, default=0.01)
ap.add_argument('--top', type=float, default=0.0); ap.add_argument('--out')
ap.add_argument('--levels', type=int, default=99)
A = ap.parse_args()
x0, x1, y0, y1 = A.region; px = A.px
xs = np.arange(x0, x1, px) + px / 2; ys = np.arange(y0, y1, px) + px / 2
h = np.full((len(xs), len(ys)), A.top, np.float32)
R = {1: 3.175 / 2, 4: 0.4}

def stamp(p, r, do=True):
    i0 = max(0, int((p[0] - r - x0) / px)); i1 = min(len(xs), int((p[0] + r - x0) / px) + 2)
    j0 = max(0, int((p[1] - r - y0) / px)); j1 = min(len(ys), int((p[1] + r - y0) / px) + 2)
    if i1 <= i0 or j1 <= j0:
        return None
    cx = xs[i0:i1][:, None]; cy = ys[j0:j1][None, :]
    inside = (cx - p[0]) ** 2 + (cy - p[1]) ** 2 <= r * r
    hb = h[i0:i1, j0:j1]
    cut = inside & (hb > p[2] + 1e-5)
    if do and cut.any():
        dep = float((hb - p[2])[cut].max())
        res = (np.broadcast_to(cx, cut.shape)[cut], np.broadcast_to(cy, cut.shape)[cut], dep)
        hb[cut] = p[2]
        return res
    return None

def pts_of(mv, ds):
    if mv['kind'] in ('G2', 'G3'):
        P, _ = arc_points(mv, math.radians(1))
    else:
        P = [mv['p0'], mv['p1']]
    out = []
    for a, b in zip(P[:-1], P[1:]):
        L = math.dist(a, b); n = max(1, int(math.ceil(L / ds)))
        for k in range(1, n + 1):
            t = k / n
            out.append(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))
    return out

moves = parse(A.prog)
tool = None
rows = []
started = False
done = False
lines = open(A.prog).read().split('\n')
# the gap's moves: from the gap comment line to the first 'G0 Z2' after it
end_line = next(i + 1 for i in range(A.gap_line, len(lines)) if lines[i].strip().startswith('G0 Z2'))
prev = None
for mv in moves:
    if mv['kind'] == 'TC':
        tool = mv['tool']; prev = None; continue
    if mv['kind'] == 'G28' or None in mv['p0'] or None in mv['p1']:
        continue
    if mv['line'] > end_line:
        break
    in_gap = A.gap_line < mv['line'] <= end_line
    if tool == 4 and not in_gap:
        continue   # other gaps' T4 moves outside this region are irrelevant; inside it they would be (not the case: gaps are 3.1 apart)
    r = R[tool]
    ds = A.ds if in_gap else 0.05
    pp = mv['p0']
    for p in pts_of(mv, ds):
        res = stamp(p, r)
        if in_gap and mv['kind'] != 'G0':
            dx, dy = p[0] - pp[0], p[1] - pp[1]; L = math.hypot(dx, dy)
            if res is not None and L > 1e-9:
                cxs, cys, dep = res
                ux, uy = dx / L, dy / L
                lat = (cxs - p[0]) * (-uy) + (cys - p[1]) * ux     # + = left of travel
                area = len(cxs) * px * px
                rows.append((mv['line'], mv['f'], L, area / L, float(lat.max() - lat.min()) + px, float(lat.mean()), dep, p[2]))
            elif res is not None:
                cxs, cys, dep = res
                rows.append((mv['line'], mv['f'], 0.0, float('inf'), float('nan'), 0.0, dep, p[2]))
        elif in_gap and mv['kind'] == 'G0' and res is not None:
            rows.append((mv['line'], -1, 0, 0, 0, 0, res[2], p[2]))
        pp = p
R_ = np.array([r for r in rows if r[2] > 0], float)
lines_, F, L, ae, wid, side, dep, z = R_.T
sig = ae > 0.004   # ignore single grid cells
res = dict(prog=A.prog, gap_line=A.gap_line, px=px, ds=A.ds, steps_cutting=int(sig.sum()),
           ae_max=float(ae[sig].max()), width_max=float(wid[sig].max()),
           width_p999=float(np.percentile(wid[sig], 99.9)),
           steps_width_over_008=int((wid[sig] > 0.08 + px).sum()),
           axial_max=float(dep[sig & (wid > 0.01)].max()),
           frac_left_conventional=float((side[sig] > 0).mean()),
           air_feed_cutting=int(((F >= 600) & sig).sum()), air_feed_ae_max=float(ae[(F >= 600) & sig].max()) if ((F >= 600) & sig).any() else 0,
           air_feed_lines=sorted(set(int(l) for l in lines_[(F >= 600) & sig]))[:40],
           load_max=float((wid[sig] * F[sig] / 260).max()), ae_load_max=float((ae[sig] * F[sig] / 260).max()),
           rapids_cutting=sum(1 for r in rows if r[1] == -1 and r[6] > 0.005))
# per feed class
byF = {}
for f in sorted(set(F[sig])):
    m = sig & (F == f)
    byF[str(int(f))] = dict(n=int(m.sum()), ae_max=round(float(ae[m].max()), 4), width_max=round(float(wid[m].max()), 4),
                            left=round(float((side[m] > 0).mean()), 3))
res['by_feed'] = byF
# the over-width steps: where are they
over = sig & (wid > 0.08 + px)
res['over_width_lines'] = sorted(set(int(l) for l in lines_[over]))[:60]
print(json.dumps(res, indent=1))
if A.out:
    json.dump(res, open(A.out, 'w'), indent=1)
    np.save(A.out.replace('.json', '_rows.npy'), R_)
