"""Stronger lids (lids_strong_1213), built on the v66 solids from analytic pieces only (planes, cylinders, spheres), so the booleans
stay sound.  For each clip:
    add = EccCyl  &  Slab(x0, x1)  &  Room            - Blocks
EccCyl  a cylinder along x whose axis is moved d toward the back of the clip (the band side, opposite the slot): its
        radius about the pivot axis is smallest at the jaws and largest at the back, so each arm deepens toward its root.
Room    sphere(s) about the eye centre that keep the shells (and, for the lower lid, the upper lid's band) clear.
Blocks  annular sectors (x band, theta sector, rho > r_b) taken out where the swept free-space map (space.py,
        freer.py) says something else comes closer: the yaw rod, the covers, the links.
Then  new = v66 | add,  minus the v66 pivot cutters again (lidgeo.holes, lune_clear)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import lidgeo as g, freer
from build123d import *

MARGIN = 0.05            # on top of the clearances in freer.CLR, for faceting and the block grid
XB, TB = 0.25, 6.0       # block grid: x band (mm), theta sector (deg); radii floored to 0.05 and merged

_env = {}
def env(lid):
    if lid not in _env:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build', 'rfree_%s.npz' % lid)
        if os.path.exists(f):
            d = np.load(f, allow_pickle=True); _env[lid] = (d['xs'], float(d['dt']), d['R'])
        else:
            xs, dt, names, R, src = freer.rfree(lid)
            R = np.where(np.isfinite(R), R, 30.0)
            np.savez(f, xs=xs, dt=dt, R=R, src=src, names=np.array(names)); _env[lid] = (xs, dt, R)
    return _env[lid]

def wedge(t0, t1, B=60.0):
    """{theta in [t0, t1]} (deg from +z toward +y, t1 - t0 <= 180) about the x axis"""
    def hs(n):      # half-space n.p >= 0, n in the y-z plane
        n = np.asarray(n, float); n /= np.linalg.norm(n)
        return g.halfspace_below((0, 0, 0), -n, B)
    a0, a1 = math.radians(t0), math.radians(t1)
    # inside means sin(theta - t0) >= 0 and sin(t1 - theta) >= 0
    return g.I(hs((0.0, math.cos(a0), -math.sin(a0))), hs((0.0, -math.cos(a1), math.sin(a1))))

def ecc_cyl(x0, x1, Rc, d, back_deg):
    b = math.radians(back_deg)
    c = np.array([0.0, d * math.sin(b), d * math.cos(b)])
    s = Solid.make_cylinder(Rc, x1 - x0, Plane(origin=(x0, c[1], c[2]), x_dir=(0, 1, 0), z_dir=(1, 0, 0)))
    return s

def ecc_r(theta_deg, Rc, d, back_deg):
    a = np.radians(np.asarray(theta_deg) - back_deg)
    return d * np.cos(a) + np.sqrt(Rc ** 2 - (d * np.sin(a)) ** 2)

def sphere(r):
    return Solid.make_sphere(r)

def blocks_for(lid, x0, x1, rmax_fn, r_old_fn, extra=0.0):
    """Annular sectors to take out of an addition whose outer radius is rmax_fn(x, theta), wherever the free-space
    map allows less.  Where it allows less than the old radius + 0.15 the block reaches 0.25 into the old part
    (the addition is dropped there and the v66 surface stays as it is).  Radii are floored to 0.05 and equal
    neighbours merged, first along x, then along theta."""
    xs, dt, R = env(lid)
    xb = list(np.arange(x0, x1 - 1e-9, XB)); th = np.arange(-180.0, 180.0, TB)
    grid = {}
    for ia, xa in enumerate(xb):
        xe = min(xa + XB, x1)
        mb = (xs >= xa - 0.06) & (xs <= xe + 0.06)
        for it, ta in enumerate(th):
            idx = (np.arange(int(np.floor((ta - 2) / dt)), int(np.ceil((ta + TB + 2) / dt))) % R.shape[1])
            viol, lims = False, []
            for xi in np.where(mb)[0]:
                xx = xs[xi]
                near = np.abs(xs - xx) <= 0.06
                lim = R[near][:, idx].min() - MARGIN - extra          # free radius at this x (and theta +-2 deg)
                lims.append(lim)
                rA = max(rmax_fn(xx, t_) for t_ in np.linspace(ta, ta + TB, 4))
                if rA > lim: viol = True
            if not viol: continue
            lim = min(lims)
            ro = min(r_old_fn(x_) for x_ in np.linspace(xa, xe, 3))
            rb = ro - 0.25 if lim < ro + 0.15 else math.floor(lim / 0.05) * 0.05
            grid[(ia, it)] = round(rb, 3)
    # merge along x (runs of equal r in one theta sector)
    runs = []
    for it in range(len(th)):
        ia = 0
        while ia < len(xb):
            if (ia, it) not in grid: ia += 1; continue
            r = grid[(ia, it)]; ja = ia
            while (ja + 1, it) in grid and grid[(ja + 1, it)] == r: ja += 1
            runs.append((ia, ja, it, r)); ia = ja + 1
    # merge along theta (same x run, same r, adjacent sectors)
    runs.sort(key=lambda q: (q[0], q[1], q[3], q[2]))
    out = []
    k = 0
    while k < len(runs):
        ia, ja, it, r = runs[k]; jt = it
        while k + 1 < len(runs) and runs[k + 1][:2] == (ia, ja) and runs[k + 1][3] == r and runs[k + 1][2] == jt + 1 and (jt + 2 - it) * TB <= 180:
            k += 1; jt += 1
        out.append((xb[ia] - 0.01, min(xb[ja] + XB, x1) + 0.01, th[it] - 0.01, th[jt] + TB + 0.01, r))
        k += 1
    return out

def block_solid(xa, xe, t0, t1, rb, R=40.0):
    ring = g.D(g.cyl_x(xa, xe, R), g.cyl_x(xa - 1, xe + 1, rb))
    return g.I(ring, wedge(t0, t1))

# ---------------------------------------------------------------------------------------------------------- clips
ROOM_UP = 26.2           # shells: the frame / oak front were cut to r 26.9 round the eye centre (0.7 clear)
def gusset(side, t0=96.0, t1=128.0, xg=22.8):
    """Upper lid, trailing root: fill under the band near the pole, theta t0..t1, x from xg to the ear, between the
    r 5.0 clearance round the lower lid's ear (v66's own cut) and the band's outer sphere.  Only where the lower lid's
    band never comes (it sweeps theta -105..57 in this frame) and inside the half that clears the lower ear while the
    lid is snapped on along its slot (theta -13..167).  It starts at 96, not at the band's own edge region (43..111 is
    band already), so that the lower lid's ears can still grow under the upper band at theta_l -60..-8, where this
    gusset never comes (it sweeps theta_l = theta_u - 100 .. theta_u + 10)."""
    a, b = sorted((side * xg, side * 24.45))
    G = g.I(g.I(g.D(sphere(R_LID_UP_OUT), sphere(22.9)), wedge(t0, t1)), g.cyl_x(a, b, 30.0))
    return G
R_LID_UP_OUT = 25.9
CLIPS = {
 # name: lid, x0, x1, back (deg), Rc, d, room spheres, r_old(x)
 'upper -x ear': dict(lid='upper', x0=-26.4, x1=-24.4, back=77.0, Rc=6.4, d=2.8, room=ROOM_UP, r_old=lambda x: 5.2, gusset=True),
 'upper +x ear': dict(lid='upper', x0=24.4, x1=26.4, back=77.0, Rc=6.4, d=2.8, room=ROOM_UP, r_old=lambda x: 5.2, gusset=True),
 'lower -x ear': dict(lid='lower', x0=-24.1, x1=-22.5, back=-69.0, Rc=6.4, d=2.8, room=ROOM_UP, r_old=lambda x: 4.6,
                      sectors=[(140.0, 300.0, ROOM_UP), (-60.0, -8.0, 24.0)]),
 'lower +x ear': dict(lid='lower', x0=22.5, x1=24.1, back=-69.0, Rc=6.4, d=2.8, room=ROOM_UP, r_old=lambda x: 4.6,
                      sectors=[(140.0, 300.0, ROOM_UP), (-60.0, -8.0, 24.0)]),
 'lower +x sleeve': dict(lid='lower', x0=27.2, x1=34.05, back=-69.0, Rc=5.0, d=1.2, room=None, r_old=lambda x: 4.0),
}
def clip_add(name, C, log=None):
    lid = C['lid']
    def room_r(x, t):
        if not C['room']: return 99.0
        if 'sectors' in C:
            for t0, t1, rr in C['sectors']:
                tt = (t - t0) % 360
                if tt <= (t1 - t0) % 360: return math.sqrt(max(rr ** 2 - x * x, 0))
            return C.get('r_else', 0.0)
        return math.sqrt(max(C['room'] ** 2 - x * x, 0))
    rmax = lambda x, t: min(ecc_r(t, C['Rc'], C['d'], C['back']), room_r(x, t))
    a = ecc_cyl(C['x0'], C['x1'], C['Rc'], C['d'], C['back'])
    if 'sectors' in C:
        parts = [g.I(sphere(rr), wedge(t0, t1)) for t0, t1, rr in C['sectors']]
        R = parts[0]
        for p_ in parts[1:]: R = g.U(R, p_)
        a = g.I(a, R)
    elif C['room']:
        a = g.I(a, sphere(C['room']))
    bl = blocks_for(lid, C['x0'], C['x1'], rmax, C['r_old'])
    if log is not None: log[name] = dict(params={k: v for k, v in C.items() if k != 'r_old'}, blocks=bl)
    for b in bl:
        a = g.D(a, block_solid(*b))
    if C.get('gusset'):
        a = g.U(a, gusset(1 if C['x0'] > 0 else -1))
    return a

def _probe_ok(N, lid, L):
    """no material inside the pivot cutters (shrunk 0.03), and the whole v66 part still inside the new one"""
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.gp import gp_Pnt
    from OCP.TopAbs import TopAbs_IN, TopAbs_ON
    rng = np.random.default_rng(1)
    pts_hole = []
    for h in g.holes(lid):
        bb = h.bounding_box()
        P = rng.uniform((bb.min.X, bb.min.Y, bb.min.Z), (bb.max.X, bb.max.Y, bb.max.Z), (6000, 3))
        cls = [BRepClass3d_SolidClassifier(h.wrapped, gp_Pnt(*p), 1e-6).State() == TopAbs_IN for p in P]
        P = P[np.array(cls)]
        # keep points at least 0.03 inside the cutter
        keep = []
        for p in P:
            ok = True
            for d in ((0.03, 0, 0), (-0.03, 0, 0), (0, 0.03, 0), (0, -0.03, 0), (0, 0, 0.03), (0, 0, -0.03)):
                if BRepClass3d_SolidClassifier(h.wrapped, gp_Pnt(*(p + d)), 1e-6).State() != TopAbs_IN: ok = False; break
            if ok: keep.append(p)
        pts_hole += keep[:400]
    bad_hole = sum(BRepClass3d_SolidClassifier(N.wrapped, gp_Pnt(*p), 1e-6).State() == TopAbs_IN for p in pts_hole)
    vs, ts = L.tessellate(0.02, 0.2)
    V = np.array([(v.X, v.Y, v.Z) for v in vs]); T = np.array(ts)
    C = V[T].mean(1); n = np.cross(V[T][:, 1] - V[T][:, 0], V[T][:, 2] - V[T][:, 0]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    sel = rng.choice(len(C), min(1500, len(C)), replace=False)
    Pin = []
    for c_, n_ in zip(C[sel], n[sel]):                  # just inside v66 (tessellation normals are not all outward)
        for q in (c_ - 0.02 * n_, c_ + 0.02 * n_):
            if BRepClass3d_SolidClassifier(L.wrapped, gp_Pnt(*q), 1e-6).State() == TopAbs_IN:
                Pin.append(q); break
    lost = sum(BRepClass3d_SolidClassifier(N.wrapped, gp_Pnt(*p), 1e-6).State() not in (TopAbs_IN, TopAbs_ON) for p in Pin)
    return bad_hole, len(pts_hole), lost, len(Pin)

def assemble(L, adds, lid, log=None):
    """v66 | adds, minus the v66 cutters; booleans retried with other cutter oversizes until the result checks out"""
    for eps in (1e-4, 2e-4, 3e-4, 5e-4, 7e-4, 1e-3):
        g.EPS = eps
        try:
            N = L
            for a in adds:
                N = g.U(N, a)
            N = g.D(N, *g.holes(lid), *g.lune_clear(lid))
        except Exception as e:
            print('   eps %g: boolean error %s' % (eps, e)); continue
        if len(N.solids()) != 1 or not N.is_valid:
            print('   eps %g: %d solids, valid %s' % (eps, len(N.solids()), N.is_valid)); continue
        if not (L.volume - 0.05 < g.vol(N) < L.volume + sum(g.vol(a) for a in adds) + 0.05):
            print('   eps %g: volume %.2f out of range' % (eps, g.vol(N))); continue
        bh, nh, lost, nl = _probe_ok(N, lid, L)
        print('   eps %g: hole probe %d/%d in material, v66 probe %d/%d lost' % (eps, bh, nh, lost, nl))
        if log is not None: log['assemble'] = dict(eps=eps, hole_probe=[bh, nh], v66_probe=[lost, nl])
        if bh == 0 and lost == 0:
            return N
    raise RuntimeError('no clean boolean result for %s' % lid)

def build(lid, clips=CLIPS, log=None):
    L = g.v66(lid)
    adds = [clip_add(n, C, log) for n, C in clips.items() if C['lid'] == lid]
    N = assemble(L, adds, lid, log)
    return L, N, adds
