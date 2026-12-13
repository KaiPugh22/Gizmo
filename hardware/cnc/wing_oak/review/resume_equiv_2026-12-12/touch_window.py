"""For each restart: the first original line after the restart at which the line-2 touch-off spot is cut below the
named surface (disc r 1.6 = the bit's footprint; and the centre cell), against the row's own range and the next row's."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esim, replay
out = []
for job in ['blocks', 'servo_caps']:
    W, L, T = replay.JOBS[job]; g = esim.Grid(W, L, T)
    for prog in replay.PROGS:
        rs = replay.restarts_of(job, prog); sd = os.path.join(replay.OUT, 'snap_%s_%s' % (job, prog))
        oL = open(os.path.join(replay.ROOT, 'nc', job, '%s_%s.cnc' % (job, prog))).read().splitlines()
        segs, _, _ = esim.parse(oL)
        Ns = [N for N, _ in rs]
        tag = 'main'
        for k, (N, p) in enumerate(rs):
            h = replay.header_info(p)
            S = np.load(os.path.join(sd, 'S_%s_%d.npy' % (tag, N))).copy()
            disc = ((g.xs[:, None] - h['zx']) ** 2 + (g.ys[None, :] - h['zy']) ** 2) <= 1.6 ** 2
            ci = int(np.argmin(np.abs(g.xs - h['zx']))); cj = int(np.argmin(np.abs(g.ys - h['zy'])))
            first_any = first_centre = None
            for s in segs:
                if s[8] < N - 1 or s[0] is None or min(s[2], s[5]) >= 0:
                    continue
                sl, zz = g.sweep(s)
                if sl is None:
                    continue
                np.minimum(S[sl], zz, out=S[sl])
                if first_any is None and S[disc].min() < -h['dz'] - 0.02:
                    first_any = s[8] + 1
                if first_centre is None and S[ci, cj] < -h['dz'] - 0.02:
                    first_centre = s[8] + 1
                if first_any and first_centre:
                    break
            own_end = (Ns[k + 1] - 1) if k + 1 < len(Ns) else len(oL)
            next_end = (Ns[k + 2] - 1) if k + 2 < len(Ns) else len(oL)
            r = dict(job=job, prog=prog, file=os.path.basename(p), N=N, own_end=own_end, next_end=next_end, touch=[h['zx'], h['zy']],
                     dz=h['dz'], first_line_disc_cut=first_any, first_line_centre_cut=first_centre,
                     depth_centre_end_own=None)
            r['risk'] = ('IN OWN ROW' if first_any and first_any <= own_end else
                         'IN NEXT ROW' if first_any and first_any <= next_end else 'later or never')
            out.append(r)
            if r['risk'] != 'later or never':
                print(r['risk'], job, prog, r['file'], 'rows', N, '-', own_end, '/', next_end, 'touch', r['touch'], 'disc first cut at line', first_any, 'centre at', first_centre, flush=True)
json.dump(out, open(os.path.join(replay.OUT, 'touch_window.json'), 'w'), indent=1)
