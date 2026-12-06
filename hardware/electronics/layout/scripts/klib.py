"""Faster drop-in for lib.Layout.snap (same cost function and legality rules), numpy based.
Also adds snap_at(): nearest legal spot to an arbitrary point, and free(): legality check."""
import math, sys
import numpy as np
BC = '/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/bc'
sys.path.insert(0, BC)
import lib
from lib import Layout as _L, rot, W, OUTSIDE_OK


class Layout(_L):
    def _obstacles(self, ref):
        obs = [self.box(o) for o in self.pos if o != ref] + [(z[0], z[1], z[2], z[3]) for z in self.zones]
        return np.array(obs, dtype=float).reshape(-1, 4)

    def _legal(self, ref, r, xs, ys, obs):
        a, c, e, g = self.rect(ref, 0, 0, r)
        A = xs + a; C = xs + c; E = ys + e; G = ys + g
        ok = np.ones(xs.shape, bool)
        if ref not in OUTSIDE_OK:
            ok &= (A >= 0.2) & (C <= W - 0.2) & (E >= 0.2) & (G <= W - 0.2)
        for q in obs:
            ok &= ~((A < q[1]) & (q[0] < C) & (E < q[3]) & (q[2] < G))
        return ok

    def snap(self, ref, pins, radius=6.0, step=0.05, rots=(0, 90, 180, 270), target=None):
        tg = []
        for s in pins:
            u, n = s.split('.'); tg.append(self.pad(u, n))
        cx = sum(t[0] for t in tg) / len(tg); cy = sum(t[1] for t in tg) / len(tg)
        if target: cx, cy = target
        n = int(radius / step)
        g = np.arange(-n, n + 1) * step
        X, Y = np.meshgrid(cx + g, cy + g); X = X.ravel(); Y = Y.ravel()
        obs = self._obstacles(ref)
        best = None
        for r in rots:
            rp = [(net, rot((px, py), r)) for _, net, px, py in self.geo[ref]['pads']]
            cost = np.zeros(X.shape)
            for t in tg:
                m = [q for net, q in rp if net == t[2]]
                if not m: raise ValueError(f'{ref} has no pad on {t[2]}')
                cost += np.min(np.stack([np.hypot(X + q[0] - t[0], Y + q[1] - t[1]) for q in m]), axis=0)
            if target:
                cost = cost * 0 + np.hypot(X - cx, Y - cy)
            ok = self._legal(ref, r, X, Y, obs)
            if not ok.any(): continue
            i = np.argmin(np.where(ok, cost, np.inf))
            if best is None or cost[i] < best[0]: best = (float(cost[i]), X[i], Y[i], r)
        if best is None: raise RuntimeError(f'no room for {ref} near {pins}')
        self.put(ref, round(best[1], 3), round(best[2], 3), best[3])
        return round(best[0], 2)

    def free(self, ref):
        x, y, r = self.pos[ref]
        obs = self._obstacles(ref)
        return bool(self._legal(ref, r, np.array([x]), np.array([y]), obs)[0])
