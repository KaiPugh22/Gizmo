import json, sys, math
import numpy as np
sys.path.insert(0, '.')
import gsim, check
mv = gsim.parse(check.PROG)
cut = np.vstack([m['pts'] for m in mv if 'pts' in m and m['tool'] == 1 and m['kind'] != 0])
cut = cut[cut[:, 2] < 0]
def overhang(W, dx, dy):
    left = R - (cut[:, 0] + dx); right = cut[:, 0] + dx + R - W
    o = (left > 0) | (right > 0)
    gap = np.where(left > 0, cut[:, 0] + dx, W - cut[:, 0] - dx)
    half = np.sqrt(np.clip(R ** 2 - gap ** 2, 0, None))
    yr = [round(float((cut[o, 1] + dy - half[o]).min()), 2), round(float((cut[o, 1] + dy + half[o]).max()), 2)] if o.any() else None
    return round(float(left.max()), 3), round(float(right.max()), 3), yr
R = gsim.R1
cases = [('nominal', 60, 0, 0, 0, 2.0), ('59.5 zero left edge', 59.5, 0, 0, 0, 2.0), ('60.5 zero left edge', 60.5, 0, 0, 0, 2.0),
         ('59.0', 59.0, 0, 0, 0, 2.0), ('61.0', 61.0, 0, 0, 0, 2.0), ('60.7 (foil)', 60.7, 0, 0, 0, 2.0),
         ('X+0.5', 60, 0.5, 0, 0, 2.0), ('X-0.5', 60, -0.5, 0, 0, 2.0), ('X+0.7 (foil)', 60, 0.7, 0, 0, 2.0), ('X+1.0', 60, 1.0, 0, 0, 2.0),
         ('Y+0.5', 60, 0, 0.5, 0, 2.0), ('Y-0.5', 60, 0, -0.5, 0, 2.0), ('Z0 0.5 low', 60, 0, 0, 0.5, 2.0),
         ('plate 2.05', 60, 0, 0, 0, 2.05), ('59.5 + X+0.5', 59.5, 0.5, 0, 0, 2.0), ('X+2.0', 60, 2.0, 0, 0, 2.0)]
out = []
for name, W, dx, dy, dz, T in cases:
    sim, log = gsim.run(mv, W, 87.0, dx, dy, dz, T=T)
    r = check.summarize(sim, W, 87.0, dx, dy, T=T)
    rap = [l for l in log if l['kind'] == 0]
    l, rt, yr = overhang(W, dx, dy)
    # residual wall at each long edge, Y 12-36
    metal = sim.surf > -T + 0.02
    walls = {}
    for side in ('left', 'right'):
        ws = []
        for j, y in enumerate(sim.ys):
            if not (14 < y + 0 < 34): continue
            col = metal[:, j] if side == 'left' else metal[::-1, j]
            thr = np.nonzero(~col)[0]
            if thr.size and thr[0] > 0 and thr[0] * sim.px < 1.0:
                ws.append((round(float(y), 2), round(thr[0] * sim.px, 2)))
        walls[side] = ws
    row = dict(case=name, W=W, dx=dx, dy=dy, dz=dz, T=T, rapids_in_metal=len(rap), overhang_left=l, overhang_right=rt, y_out=yr,
               overcut=r['overcut_outside_csk'], csk_rim=r['csk_rim_dia'], csk_err=r['csk_max_profile_err'], through=r['inner_through'],
               ring_min=r['ring_min_depth'], part_free=r['part_free'], clamp_gap=r['clamp_gap'],
               pieces=[(p['area'], p['centre'], p['part'], p['clamps']) for p in r['pieces']], loose=len(r['loose']),
               weak_pieces=r['pieces_if_links_under_0.3_break'],
               thin_walls={s: (len(v), min((x[1] for x in v), default=None), (v[0][0], v[-1][0]) if v else None) for s, v in walls.items()})
    print(json.dumps(row)); sys.stdout.flush()
    out.append(row)
json.dump(out, open('cases.json', 'w'), indent=1)
