"""Reviewer's zero-off audit (exact sweep): each restart replayed with its zero 0.5 off in X, Y or Z (low), against the
wood cut before the restart with the old zero (the prefix state; outline: without the engraving, more wood)."""
import json, os, sys, time
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esim, replay
SHIFTS = ((0.5, 0, 0), (-0.5, 0, 0), (0, 0.5, 0), (0, -0.5, 0), (0, 0, -0.5))
G = {}


def init(job, prog):
    W, L, T = replay.JOBS[job]; G['grid'] = esim.Grid(W, L, T); G['job'] = job; G['prog'] = prog


def one(args):
    N, path = args
    g = G['grid']; job, prog = G['job'], G['prog']
    sd = os.path.join(replay.OUT, 'snap_%s_%s' % (job, prog))
    tag = 'no_engrave' if prog == 'BOTTOM_outline' else 'main'
    h = replay.header_info(path)
    segs, _, _ = esim.parse(h['lines'], h['dz'])
    out = dict(file=os.path.basename(path), shifts={})
    for sh in SHIFTS:
        S = np.load(os.path.join(sd, 'S_%s_%d.npy' % (tag, N))).copy(); E = g.blank(np.inf)
        ss = [((s[0] + sh[0]) if s[0] is not None else None, (s[1] + sh[1]) if s[1] is not None else None, s[2] + sh[2],
               s[3] + sh[0], s[4] + sh[1], s[5] + sh[2]) + tuple(s[6:]) if s[0] is not None else s for s in segs]
        vols, clear, where = replay.apply(g, S, E, ss)
        bad = [(ss[i][8] + 1, round(float(c), 3), where[i][4] if where[i] and len(where[i]) > 4 else None) for i, c in enumerate(clear)
               if not np.isnan(c) and c < -0.1]
        out['shifts']['%+.1f,%+.1f,%+.1f' % sh] = dict(n=len(bad), worst=min([b[1] for b in bad] or [0]), eg=bad[:5],
                                                       max_intr=max([b[2] for b in bad if b[2] is not None] or [0]))
    return out


if __name__ == '__main__':
    job = sys.argv[1]
    res = {}
    for prog in replay.PROGS:
        rs = replay.restarts_of(job, prog)
        with Pool(5, initializer=init, initargs=(job, prog)) as p:
            res[prog] = p.map(one, rs, chunksize=1)
        print(job, prog, 'done', flush=True)
    json.dump(res, open(os.path.join(replay.OUT, 'zoff_%s.json' % job), 'w'), indent=1)
