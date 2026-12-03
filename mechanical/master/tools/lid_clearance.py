"""Can the eyelids reach the wood that frontplate 'smooth' added?

    ~/.local/share/crown-gaze-venv/bin/python -I lid_clearance.py

reads   ../ref/eye_front_built.mesh.json (the front as built), ../ref/eye_front_before_smooth.mesh.json
        (the front after 'through', before 'smooth'), ../ref/eye_v63_bodies.mesh.json (the lids, links, eyeball)
writes  nothing; prints the bounds

Why and how: ../README.md, "Smooth", the lids. The first block's radius test is about the eye centre; the
any-angle bound at the end is the one that counts.
"""
import json, numpy as np
from scipy.spatial import cKDTree
import os
M = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..') + os.sep
B = json.load(open(M + 'ref/eye_v63_bodies.mesh.json'))
def mesh(d): return np.array(d['xyz'], float).reshape(-1, 3), np.array(d['idx'], int).reshape(-1, 3)
def sample(v, t, step):
    P = v[t]
    L = np.max(np.linalg.norm(P[:, [1, 2, 0]] - P, axis=2), axis=1)
    n = np.clip(np.ceil(L / step).astype(int), 1, 80)
    out = [v[np.unique(t)]]
    for k in np.unique(n):
        sel = P[n == k]
        u, w = np.meshgrid(np.arange(k + 1) / k, np.arange(k + 1) / k)
        m = (u + w) <= 1 + 1e-9
        u, w = u[m], w[m]
        out.append((sel[:, None, 0] + u[None, :, None] * (sel[:, None, 1] - sel[:, None, 0]) + w[None, :, None] * (sel[:, None, 2] - sel[:, None, 0])).reshape(-1, 3))
    return np.vstack(out)
C0 = np.array([-0.076, 0.0, 0.473])
R_NEAR = 31.0
def near(v, t):
    r = np.linalg.norm(v[t] - C0, axis=2).min(1)
    return t[r < R_NEAR]
nv, nt = mesh(json.load(open(M + 'ref/eye_front_built.mesh.json'))['front (proposal, wood)'])
ov, ot = mesh(json.load(open(M + 'ref/eye_front_before_smooth.mesh.json'))['front (proposal, wood)'])
new = sample(nv, near(nv, nt), 0.15)
old = sample(ov, near(ov, ot), 0.15)
d_no = cKDTree(old).query(new)[0]
fresh = new[d_no > 0.12]
print('new wood within r %.0f of the eye centre: %d points, of which fresh (not in the old wood): %d' % (R_NEAR, len(new), len(fresh)), flush=True)
rf = np.linalg.norm(fresh - C0, axis=1) if len(fresh) else np.array([np.inf])
ro = np.linalg.norm(old - C0, axis=1)
for name in ('Upper lid', 'Lower lid', 'Eyeball (glue in) :: Eye shell'):
    v, t = mesh(B[name])
    lv = sample(v, t, 0.3)
    r = np.linalg.norm(lv - C0, axis=1)
    shell = lv[r > 18]
    rmax, ymax = np.linalg.norm(shell - C0, axis=1).max(), np.abs(shell[:, 1]).max()
    inband = fresh[(rf < rmax + 0.25) & (np.abs(fresh[:, 1]) < ymax + 0.25)] if len(fresh) else fresh
    print('%-32s outer radius %.3f, |y| to %.2f; fresh wood nearest the centre r %.3f (%+.3f past the outer radius); fresh points inside the band: %d; old wood nearest r %.3f' % (
        name, rmax, ymax, rf.min(), rf.min() - rmax, len(inband), ro.min()), flush=True)

# A bound that holds for ANY angle of turn about the lids' pivot axis (the native x axis through C0: the
# lids' ears sit at x +-26.5 on it): a point turning
# about the axis keeps its distance rho from the axis and its y, so two points can never come nearer than their
# distance in (rho, y). The least of that over every lid point and every fresh wood point bounds the clearance
# from below for the whole lid (shell, ears, crank) at every angle, not just the documented -5..50 / -50..5.
def rho_y(P):
    return np.c_[np.hypot(P[:, 1] - C0[1], P[:, 2] - C0[2]), P[:, 0]]
tf2 = cKDTree(rho_y(fresh))
to2 = cKDTree(rho_y(old))
for name in ('Upper lid', 'Lower lid', 'Upper lid link :: Link (printed)', 'Lower lid link :: Link (printed)',
             'Upper lid link :: M2x4 cap screw (stock)', 'Lower lid link :: M2x4 cap screw (stock)'):
    v, t = mesh(B[name])
    lv = sample(v, t, 0.3)
    d, i = tf2.query(rho_y(lv))
    k = int(np.argmin(d))
    do, io = to2.query(rho_y(lv))
    ko = int(np.argmin(do))
    print('%-42s any-angle bound: new wood %.3f mm (lid point %s, wood point %s); old wood %.3f' % (
        name, d[k], lv[k].round(2), fresh[i[k]].round(2), do[ko]), flush=True)
