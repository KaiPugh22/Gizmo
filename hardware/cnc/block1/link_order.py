"""
Order finishing passes so the bit goes to the nearest pass it is allowed to cut
next, instead of the order the CAM engine listed them in. README.md,
"Ordering and linking the 3D finish".

A pass is a dict:
    P       (n, 2) or (n, 3) array of tool-centre points
    z       its level (contours), or None when P carries its own Z (rows)
    closed  P is a whole loop (P[0] == P[-1]): it may start at any vertex
    rev     it may be cut backwards (rows; contours keep their climb direction)
    level   it takes part in the top-down rule: a level pass waits for every
            higher level pass within `overlap` of it, so a wall is finished from
            the top down, one stack at a time, without leaving steps above the bit.
"""
import numpy as np
from scipy.spatial import cKDTree


def _sub(P, step=0.5):
    """Points along a polyline no more than step apart (for the overlap test)."""
    out = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        d = float(np.hypot(*(b - a)))
        k = int(d / step)
        out += [a + (b - a) * t / (k + 1) for t in range(1, k + 1)] + [b]
    return np.array(out)


def _z(seg, k):
    return seg["z"] if seg["z"] is not None else float(seg["P"][k, 2])


def order(segs, start, overlap, w_z=0.5, k_near=48):
    """[(index, oriented P)] in cutting order. start = (x, y, z) of the bit."""
    n = len(segs)
    if not n:
        return []
    deps = [set() for _ in range(n)]
    lv = [i for i, s in enumerate(segs) if s.get("level")]
    if lv:
        subs = [_sub(segs[i]["P"][:, :2]) for i in lv]
        lab = np.concatenate([[i] * len(s) for i, s in zip(lv, subs)])
        tree = cKDTree(np.vstack(subs))
        for i, sub in zip(lv, subs):
            hits = tree.query_ball_point(sub, overlap)
            near = np.unique(lab[np.unique(np.concatenate([np.asarray(h, int) for h in hits]))])
            zi = segs[i]["z"]
            deps[i] = {int(j) for j in near if segs[j]["z"] > zi + 1e-6}
    users = [[] for _ in range(n)]
    for i, d in enumerate(deps):
        for j in d:
            users[j].append(i)
    left = [len(d) for d in deps]
    # entry points: every vertex of a closed loop, the start (and end if reversible) of an open pass
    ep, el, ek = [], [], []
    for i, s in enumerate(segs):
        P = s["P"]
        ks = range(len(P) - 1) if s.get("closed") else ([0, len(P) - 1] if s.get("rev") else [0])
        for k in ks:
            ep.append(P[k, :2]); el.append(i); ek.append(k)
    ep = np.array(ep); el = np.array(el); ek = np.array(ek)
    tree = cKDTree(ep)
    done = np.zeros(n, bool); avail = {i for i in range(n) if left[i] == 0}
    pos = np.array(start, float); out = []
    while avail:
        best = None
        kk = min(k_near, len(ep))
        while best is None:
            d, idx = tree.query(pos[:2], k=kk)
            idx = np.atleast_1d(idx); d = np.atleast_1d(d)
            for dd, m in zip(d, idx):
                if m >= len(ep):
                    continue
                i = int(el[m])
                if i not in avail:
                    continue
                c = dd + w_z * abs(_z(segs[i], int(ek[m])) - pos[2])
                if best is None or c < best[0]:
                    best = (c, i, int(ek[m]))
            if best is None:
                if kk >= len(ep):                     # nothing reachable among entries: take any available
                    i = min(avail); best = (0.0, i, 0)
                kk = min(kk * 4, len(ep))
        _, i, k = best
        s = segs[i]; P = s["P"]
        if s.get("closed") and k:
            P = np.vstack([P[k:-1], P[:k + 1]])
        elif s.get("rev") and k == len(P) - 1:
            P = P[::-1]
        out.append((i, P))
        avail.discard(i); done[i] = True
        for u in users[i]:
            left[u] -= 1
            if left[u] == 0:
                avail.add(u)
        last = P[-1]
        pos = np.array([last[0], last[1], s["z"] if s["z"] is not None else last[2]])
    assert done.all(), "order(): a pass was never released (dependency cycle)"
    return out


def travel(seq, start):
    """mm of XY travel between passes, for comparing orders."""
    pos = np.array(start[:2], float); t = 0.0
    for _, P in seq:
        t += float(np.hypot(*(P[0, :2] - pos))); pos = P[-1, :2]
    return t
