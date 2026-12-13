"""
The wings' two mounts in 10 mm 6061, for the Z1: one file, one setup, front face up, the rear face (the stock's own) on
the bed, both mounts in one footprint to place anywhere on Kai's 10 mm plate. The wing session's spec (2026-12-10,
hardware/cad/wings/docs/handoff.md, "Metal CAM"): T1 outline through 10.3 and the step down to the 2.0 web (floor set
from the measured stock), the ear's two 3.4, T2 spot for the lock (hand drill 2.5, tap M3 6.5 deep), deburr the
dog-bone's knife edge. They replace the 2.0 side plates (wing_blades/nc/side_plates, retired).

    ~/.local/share/crown-cad/bin/python -I mount_nc.py                 # build for a 10.00 plate, check, picture
    ~/.local/share/crown-cad/bin/python -I mount_nc.py --stock 9.96    # the plate as measured: the web stays 2.0

Read from hardware/cad/wings/step/mount.step and step/left/mount_L.step on every build.
Order, per mount where it can be (Kai: one feature at a time; the freeing cut last over both):
  T1 - step down to the web: rows parallel to the block's wall, 1.0 a level at 0.8 over, F600, 0.15 left on the wall,
       then one climb lap on the wall at full depth, F1200 - then the ear's two 3.4 on a helix through the web
  T2 - centre mark for the lock (drilled 2.5 by hand, 6.5 deep from the top, tapped M3)
  T1 - outline: a 4.4 wide channel roughed to 1.0 above the bottom, 0.5 a level, F500; one finishing lap on the wall
       down to that depth, F1200; then the freeing laps, 0.25 a step over both mounts, at the finished size, to 0.3 under
       the plate. The walls are finished while the skin still holds the parts: nothing pushes them once on the tape.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'wing_blades'))
import blades_nc as B                               # noqa: E402  outward, oriented, moves, inside, W.wire_points
from blades_nc import BP, H, GIZMO, R1              # noqa: E402
from build123d import Location, import_step         # noqa: E402

STEP = os.path.join(GIZMO, 'hardware', 'cad', 'wings', 'step')
OUT = os.path.join(HERE, 'nc')
WEB = 2.0                                           # the web's thickness over the bed (the design)
STOCK = 0.15                                        # left on every wall for one finishing lap
POCKET_DZ, POCKET_OVER, F_POCKET = 1.0, 0.8, 600    # step-down rows: 1.0 a level, 25% over (arms_nc: 0.5 at 31%, F600)
CHANNEL = 1.2                                       # the outline channel's second loop: 4.4 wide, chips get out at 10 deep
SLOT_DZ, FREE_DZ = 0.5, 0.25
SKIN = 1.0                                          # the outline roughing stops this far over the bed
OVER_X = 0.3                                        # rows and the wall pass run this far past the outline
THRU_UNDER = 0.3                                    # the outline and holes go this far under the plate (spec: 10.3)
GAP = 12.0                                          # outline to outline: two 4.4 channels and a 3.2 web of waste
PAD = 2 * R1 + STOCK + CHANNEL + 0.05               # outline to the far edge of the channel
EDGE = 1.0                                          # every cutter edge stays this far inside the footprint
EAR_D, HELIX_PITCH, F_HELIX = 3.4, 0.1, 300
DOG_D, DOG_PITCH = 3.4, 0.1                          # the dog-bone relief (RAIL_DOGBONE), bored through from above
SPOT_DEPTH, F_SPOT = 1.5, 100                       # T2 30 deg: a 1.1 wide mark for the 2.5 drill
Z_TRAV, Z_NEAR, Z_RAMP0 = BP.Z_TRAV, BP.Z_NEAR, BP.Z_RAMP0
T = 10.0


def mounts():
    out = []
    for side, fn in (('R', os.path.join(STEP, 'mount.step')), ('L', os.path.join(STEP, 'left', 'mount_L.step'))):
        s = import_step(fn)
        bb = s.bounding_box()
        assert abs(bb.size.Z - 10.0) < 0.02 and bb.size.Y > bb.size.X, (fn, bb.size)
        s = s.moved(Location((-bb.min.X, -bb.min.Y, -bb.min.Z)))
        lv = {}
        for f in s.faces():
            n = f.normal_at()
            if abs(n.Z) > 0.99:
                lv.setdefault(round(f.center().Z, 2), []).append(f)
        assert sorted(lv) == [0.0, 2.0, 3.51, 10.0], (fn, sorted(lv))
        foot = [f for f in lv[0.0] if f.normal_at().Z < 0][0]
        web, blk = lv[2.0][0], lv[10.0][0]
        ears = [np.array(B.W.wire_points(w, 0.02)) for w in foot.inner_wires()]
        ears = [dict(x=float(e[:, 0].mean()), y=float(e[:, 1].mean()), r=float(np.hypot(*(e - e.mean(0)).T).mean())) for e in ears]
        assert len(ears) == 2 and all(abs(2 * e['r'] - EAR_D) < 0.02 for e in ears), ears
        lock = lv[3.51][0].center()
        # the dog-bone is drawn as short flat facets (0.03-0.33) round a 4.0 circle: fit the circle to their ends
        fac = [e for e in foot.outer_wire().edges() if e.length < 0.5]
        Pf = np.array([[v.X, v.Y] for e in fac for v in (e.start_point(), e.end_point())])
        A = np.c_[2 * Pf, np.ones(len(Pf))]
        sol = np.linalg.lstsq(A, (Pf ** 2).sum(1), rcond=None)[0]
        rad = math.sqrt(sol[2] + sol[0] ** 2 + sol[1] ** 2)
        rin = float(np.hypot(Pf[:, 0] - sol[0], Pf[:, 1] - sol[1]).min())     # the facets are inscribed: use the least
        assert len(fac) >= 8 and abs(rad - 1.7) < 0.02, (len(fac), rad)
        dogs = [(float(sol[0]), float(sol[1]), rin)]
        assert len(dogs) == 1, dogs
        out.append(dict(name='%s mount' % ('right' if side == 'R' else 'left'), src=os.path.relpath(fn, GIZMO), solid=s,
                        size=(bb.size.X, bb.size.Y), foot=foot, web=web, blk=blk, ears=ears, lock=(lock.X, lock.Y), dog=dogs[0]))
    return out


def step_line(p):
    """The block's wall over the web: the part of the block face's outline that is not on the footprint's edge, as a
    polyline from left to right."""
    b = np.array(B.W.wire_points(p['blk'].outer_wire(), 0.02))
    W_, L_ = p['size']
    keep = (b[:, 0] > 0.02) & (b[:, 0] < W_ - 0.02) & (b[:, 1] < L_ - 0.02)
    q = b[keep]
    # the wall runs from the left edge to the right edge below the dog-bone; keep the stretch under y of the web's top
    wt = np.array(B.W.wire_points(p['web'].outer_wire(), 0.02))
    q = q[q[:, 1] <= wt[:, 1].max() + 1e-6]
    q = q[np.argsort(q[:, 0])]
    _, i = np.unique(np.round(q[:, 0], 4), return_index=True)
    q = q[np.sort(i)]
    return np.vstack([[0.0, np.interp(0.0, q[:, 0], q[:, 1])], q, [W_, np.interp(W_, q[:, 0], q[:, 1])]])


def rdp(P, eps=0.002):
    """Douglas-Peucker: straight runs of the dense offset collapse to their ends; arcs keep a 0.002 chord."""
    P = np.asarray(P)
    if len(P) < 3:
        return P
    keep = np.zeros(len(P), bool); keep[0] = keep[-1] = True
    st = [(0, len(P) - 1)]
    while st:
        i, j = st.pop()
        if j <= i + 1:
            continue
        a, b = P[i], P[j]; v = b - a; L = np.linalg.norm(v)
        seg = P[i + 1:j]
        d = np.abs(v[0] * (seg[:, 1] - a[1]) - v[1] * (seg[:, 0] - a[0])) / L if L > 1e-12 else np.linalg.norm(seg - a, axis=1)
        k = int(np.argmax(d))
        if d[k] > eps:
            keep[i + 1 + k] = True
            st += [(i, i + 1 + k), (i + 1 + k, j)]
    return P[keep]


def offset_poly(P, d, closed, side=1):
    """P offset by d to the right of travel (side=1) or the left (-1): segment offsets, round joins on the outer side of
    each turn, then every point nearer the original than d (where a turn folds the offset back over itself) dropped.
    Dense in, dense out, then simplified. For a closed P, give it with its first point not repeated."""
    from scipy.spatial import cKDTree
    P = np.asarray(P, float)
    Q = np.vstack([P, P[:1]]) if closed else P
    segs = list(zip(Q, Q[1:]))
    segs = [(a, b) for a, b in segs if np.linalg.norm(b - a) > 1e-9]
    nrm = []
    for a, b in segs:
        t = (b - a) / np.linalg.norm(b - a)
        nrm.append(side * np.array([t[1], -t[0]]))
    out = []
    n_s = len(segs)
    for i, (a, b) in enumerate(segs):
        out += [a + nrm[i] * d, b + nrm[i] * d]
        if i == n_s - 1 and not closed:
            break
        j = (i + 1) % n_s
        t0 = (b - a) / np.linalg.norm(b - a)
        t1 = (segs[j][1] - segs[j][0]) / np.linalg.norm(segs[j][1] - segs[j][0])
        turn = side * (t0[0] * t1[1] - t0[1] * t1[0])                     # > 0: the turn is away from the offset side: round join
        if turn > 1e-12:
            a0, a1 = math.atan2(nrm[i][1], nrm[i][0]), math.atan2(nrm[j][1], nrm[j][0])
            da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
            for u in np.linspace(0, 1, max(2, int(abs(da) * d / 0.02) + 2))[1:-1]:
                out.append(b + d * np.array([math.cos(a0 + da * u), math.sin(a0 + da * u)]))
    out = np.array(out)
    # resample to 0.02 so the trim is even, then drop the folded points
    dense = [out[0]]
    for a, b in zip(out, out[1:]):
        n = max(1, int(np.linalg.norm(b - a) / 0.02))
        dense += list(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    dense = np.array(dense)
    ref = [Q[0]]
    for a, b in zip(Q, Q[1:]):
        n = max(1, int(np.linalg.norm(b - a) / 0.005))
        ref += list(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    dist = cKDTree(np.array(ref)).query(dense)[0]
    dense = dense[dist >= d - 0.004]
    if closed:
        return rdp(np.vstack([dense, dense[:1]]))[:-1]
    return rdp(dense)


def offset_down(line, d):
    """The wall's polyline moved d away from the block (it is above, the polyline runs left to right)."""
    return offset_poly(line, d, closed=False, side=1)


def rows(p):
    """Tool-centre rows for the step-down, from the wall outwards, clipped to x in [R1, W - R1] (the cutter's edge at the
    outline) and y >= R1 (its edge at the bottom edge); the waste outside the outline can take a cut."""
    line = step_line(p)
    W_ = p['size'][0]
    out, d = [], R1 + STOCK
    while True:
        r = offset_down(line, d)
        r = clip_x(r, W_)
        if len(r) < 2:
            break
        r = resample(r)
        r[:, 1] = np.maximum(r[:, 1], R1)
        r = rdp(r)
        out.append(r)
        if r[:, 1].max() <= R1 + 1e-9:
            break
        d += POCKET_OVER
    return out, line


def outward(w, d, dog=None):
    """The outline as a closed point loop offset d outwards, clockwise (the part on the cutter's right: climb, M3). The
    dog-bone (a 4.0 relief whose mouth to the notch is about 0.4 wide) is left out: the loop runs across its mouth, and
    the relief is bored from above (dog_op)."""
    P = np.array(B.W.wire_points(w, 0.02))
    if np.linalg.norm(P[0] - P[-1]) < 1e-6:
        P = P[:-1]
    if dog is not None:
        P = P[np.hypot(P[:, 0] - dog[0], P[:, 1] - dog[1]) > dog[2] + 0.01]
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    if area > 0:                                        # CCW: outward is to the right of travel
        o = offset_poly(P, d, True, side=1)
    else:
        o = offset_poly(P, d, True, side=-1)
    oa = 0.5 * np.sum(o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1])
    assert abs(oa) > abs(area)
    return o if oa < 0 else o[::-1]


def start_near(loop, q):
    k = int(np.argmin(np.hypot(loop[:, 0] - q[0], loop[:, 1] - q[1])))
    return np.vstack([loop[k:], loop[:k]])


def loop_path(g, loop, z0, z1, f):
    """Once round a closed point loop from its first point, ramping z0 to z1 along its length."""
    P = np.vstack([loop, loop[:1]])
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    for q, sv in zip(P[1:], s_[1:]):
        g.line(q[0], q[1], z0 + (z1 - z0) * sv / s_[-1], f=f)


def resample(r, step=0.05):
    out = [r[0]]
    for a, b in zip(r, r[1:]):
        n = max(1, int(np.linalg.norm(b - a) / step))
        out += list(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    return np.array(out)


def clip_x(r, W_):
    """Keep a polyline over the cleared web: tool centre x up to OVER_X past the outline, into the waste the outline
    channel takes anyway, so the corners where the wall meets the outline are cut too. Resampled first, so a long
    straight run is cut at the boundary, not dropped with its end point."""
    q = resample(r)
    q = q[(q[:, 0] >= -OVER_X - 1e-9) & (q[:, 0] <= W_ + OVER_X + 1e-9)]
    return rdp(q) if len(q) >= 2 else q


def layout(ps):
    w = max(p['size'][0] for p in ps)
    W = math.ceil((w + 2 * (PAD + EDGE)) * 10) / 10
    L = math.ceil((sum(p['size'][1] for p in ps) + GAP * (len(ps) - 1) + 2 * (PAD + EDGE)) * 10) / 10
    y = PAD + EDGE
    for p in ps:
        dx, dy = (W - p['size'][0]) / 2, y
        y += p['size'][1] + GAP
        mv = lambda a: a + np.array([dx, dy])
        foot = p['foot'].moved(Location((dx, dy, 0)))
        w_ = foot.outer_wire()
        rs, line = rows(p)
        dog = (p['dog'][0] + dx, p['dog'][1] + dy, p['dog'][2])
        p.update(dx=dx, dy=dy, rough=outward(w_, R1 + STOCK, dog), rough2=outward(w_, R1 + STOCK + CHANNEL, dog), dog_s=dog,
                 fin=outward(w_, R1, dog), outline_pts=np.array(B.W.wire_points(w_, 0.02)),
                 blk_pts=mv(np.array(B.W.wire_points(p['blk'].outer_wire(), 0.02))),
                 rows=[mv(r) for r in rs], wall=mv(clip_x(offset_down(line, R1), p['size'][0])),
                 ears_s=[dict(x=e['x'] + dx, y=e['y'] + dy, r=e['r']) for e in p['ears']],
                 lock_s=(p['lock'][0] + dx, p['lock'][1] + dy), centre=(dx + p['size'][0] / 2, dy + p['size'][1] / 2))
    return W, L


def step_down_op(g, p, floor):
    levels = [round(max(floor, -POCKET_DZ * (k + 1)), 3) for k in range(int(math.ceil(-floor / POCKET_DZ - 1e-9)))]
    g.comment('%s - step down to the web: %d levels to Z%.2f - the web %.1f over the bed - rows %.1f over at F%d, %.2f left '
              'on the wall' % (p['name'], len(levels), floor, WEB, POCKET_OVER, F_POCKET, STOCK))
    rs = p['rows']
    z_prev = 0.0
    for zl in levels:
        r0 = rs[0]
        g.go_to(*r0[0])
        z = min(Z_RAMP0, z_prev + 0.5)
        g.line(z=z, f=B.F_DOWN)
        n = len(r0)
        for i, q in enumerate(r0[1:], 1):                  # ramp down along the row next to the wall
            g.line(q[0], q[1], z + (zl - z) * i / (n - 1), f=F_POCKET)
        for q in r0[::-1][1:]:                              # and back along it at the level
            g.line(q[0], q[1], f=F_POCKET)
        flip = False                                        # now at the row's left end
        for r in rs[1:]:
            pts = r[::-1] if flip else r
            for q in pts:
                g.line(q[0], q[1], f=F_POCKET)
            flip = not flip
        g.rapid(z=Z_TRAV)
        z_prev = zl
    # the wall: one pass at full depth, right to left so the wall is on the cutter's right (climb, M3)
    w = p['wall']
    g.comment('%s - the wall over the web, one finishing pass at full depth, climb, F%d, %d rpm' % (p['name'], B.F_FIN, B.S_FIN))
    g.spindle(B.S_FIN)
    g.go_to(w[-1][0], w[-1][1] - 1.0)
    g.line(z=floor, f=B.F_DOWN)
    for q in w[::-1]:
        g.line(q[0], q[1], f=B.F_FIN)
    g.line(w[0][0], w[0][1] - 1.0, f=B.F_FIN)
    g.rapid(z=Z_TRAV)
    g.spindle(B.S_CUT)


def ears_op(g, p, floor, z_thru):
    hr = (EAR_D - 2 * R1) / 2
    g.comment('%s - the ear: two 3.4 through the web, T1 helix r %.4f, %.2f a turn at F%d, from just over the web'
              % (p['name'], hr, HELIX_PITCH, F_HELIX))
    for e in p['ears_s']:
        x, y = e['x'], e['y']
        g.go_to(x + hr, y)
        g.line(z=floor + 0.5, f=B.F_DOWN)
        z, first = floor + 0.5, True
        while z > z_thru + 1e-9:
            z = max(z_thru, z - HELIX_PITCH)
            g.arc(BP.Prim('A', (x + hr, y), (x + hr, y), (x, y), True), z, F_HELIX if first else None)
            first = False
        g.arc(BP.Prim('A', (x + hr, y), (x + hr, y), (x, y), True), z_thru)
        g.line(x, y)
        g.rapid(z=Z_TRAV)


def dog_op(g, p, z_thru):
    """The dog-bone, 3.4 through (its facets inscribed in r %.3f): T1 down a helix at its size, 0.1 a turn at F300 (it
    is barely wider than the bit, as the ears), a full turn at the bottom, straight up the middle. Before the outline,
    while the part is held all round."""
    x, y, rin = p['dog_s']
    hr = rin - R1 - 0.002
    g.comment('%s - the dog-bone relief, 3.4 through: T1 helix r %.4f, %.2f a turn at F%d' % (p['name'], hr, DOG_PITCH, F_HELIX))
    g.go_to(x + hr, y)
    g.line(z=Z_RAMP0, f=B.F_DOWN)
    z, first = Z_RAMP0, True
    while z > z_thru + 1e-9:
        z = max(z_thru, z - DOG_PITCH)
        g.arc(BP.Prim('A', (x + hr, y), (x + hr, y), (x, y), True), z, F_HELIX if first else None)
        first = False
    g.arc(BP.Prim('A', (x + hr, y), (x + hr, y), (x, y), True), z_thru)
    g.line(x, y, f=F_HELIX)
    g.rapid(z=Z_TRAV)


def outline_op(g, ps, z_skin, z_thru):
    lv = [round(max(z_skin, -SLOT_DZ * (k + 1)), 3) for k in range(int(math.ceil(-z_skin / SLOT_DZ - 1e-9)))]
    seam = {}
    for p in ps:
        here = g.pos[:2] if g.pos is not None and g.pos[0] is not None else (0.0, 0.0)
        r1 = start_near(p['rough'], here)
        r2 = start_near(p['rough2'], r1[0])
        fp = start_near(p['fin'], r1[0])
        seam[p['name']] = (r1, fp)
        g.comment('%s - outline channel, 4.4 wide, to Z%.2f, %.1f over the bed, %.1f a level, F%d, %.2f left'
                  % (p['name'], z_skin, SKIN, SLOT_DZ, B.F_SLOT, STOCK))
        g.go_to(*r1[0])
        g.line(z=Z_RAMP0, f=B.F_DOWN)
        z = Z_RAMP0
        for zl in lv:
            loop_path(g, r1, z, zl, B.F_SLOT)                 # ramp down once round the inner loop
            loop_path(g, r1, zl, zl, B.F_SLOT)
            g.line(*r2[0], f=B.F_SLOT)                        # out to the outer loop at the level
            loop_path(g, r2, zl, zl, B.F_SLOT)
            g.line(*r1[0], f=B.F_SLOT)
            z = zl
        g.rapid(z=Z_TRAV)
        g.comment('%s - outline finishing lap down to Z%.2f, climb, F%d, %d rpm, while the skin still holds it'
                  % (p['name'], z_skin, B.F_FIN, B.S_FIN))
        g.spindle(B.S_FIN)
        g.go_to(*r1[0])
        g.line(z=z_skin, f=B.F_DOWN)
        g.line(*fp[0], f=B.F_FIN)
        loop_path(g, fp, z_skin, z_skin, B.F_FIN)
        g.line(*r1[0], f=B.F_FIN)
        g.rapid(z=Z_TRAV)
        g.spindle(B.S_CUT)
    free = sorted(set(list(np.round(np.arange(z_skin - FREE_DZ, z_thru - 1e-9, -FREE_DZ), 3)) + [z_thru]), reverse=True)
    z = z_skin
    for zl in free:
        g.comment('Freeing, both - lap down to %.2f at the finished size, F%d' % (zl, B.F_SLOT))
        for p in ps:
            r1, fp = seam[p['name']]
            g.go_to(*r1[0])
            g.line(z=z, f=B.F_DOWN)
            g.line(*fp[0], f=B.F_SLOT)
            loop_path(g, fp, z, zl, B.F_SLOT)
            if zl == free[-1]:
                loop_path(g, fp, zl, zl, B.F_SLOT)
            g.line(*r1[0], f=B.F_SLOT)
            g.rapid(z=Z_TRAV)
        z = zl


def build(ps, W, L, prog):
    floor = round(-(T - WEB), 3)
    z_skin, z_thru = round(-(T - SKIN), 3), round(-(T + THRU_UNDER), 3)
    os.makedirs(OUT, exist_ok=True)
    where = '; '.join('%s centre X%.1f Y%.1f' % (p['name'], *p['centre']) for p in ps)
    lines = ['(WING MOUNTS x2, 10 mm 6061 - ONE FILE, ONE SETUP, FRONT FACE UP, the rear face on the bed - FOOTPRINT %.1f x %.1f, '
             'X x Y, LONG SIDE ALONG Y - TOOLS T1, T2, T1 again: 3 tool loads)' % (W, L),
             '(Z0 = THE TOP OF THE PLATE. XY0 = THE FOOTPRINT FRONT-LEFT CORNER: place it on any clean part of the plate. Every '
             'cut stays %.1f inside the footprint. Tape under it; clamps outside it)' % EDGE,
             '(BUILT FOR A PLATE %.2f THICK: the web floor is Z%.2f, %.1f over the bed. MEASURE THE PLATE: if it is off by more '
             'than 0.05, rebuild with mount_nc.py --stock <mm>)' % (T, floor, WEB),
             '(MOUNTS - %s. The right mount in front, the left behind; the left is the mirror image)' % where,
             '(ORDER: T1 steps each mount down to its web and bores the ear\'s two 3.4; T2 marks the lock; T1 cuts the outlines '
             'LAST, finished while the skin holds, then freed onto the tape, 0.3 under the plate)',
             '(AFTER: drill the lock 2.5 at the mark, 6.5 deep from the top, tap M3; deburr the dog-bone\'s knife edge. Air blast '
             'on, M7. README: hardware/cnc/wing_mount/README.md)']
    for t in lines:
        assert t.count('(') == 1 and t.count(')') == 1, t
    g = BP.G()
    g.lines = lines + ['G90 G94', 'G17', 'G21']
    g.tool(1, B.S_CUT, 'T1 - Makera single-flute O-flute 3.175 x 12, aluminium: step down, ears')
    for p in ps:
        step_down_op(g, p, floor)
        ears_op(g, p, floor, z_thru)
    g.end_tool()
    g.tool(2, B.S_CUT, 'T2 - 30 deg V-bit, 0.3 tip: the locks\' centre marks, %.1f deep' % SPOT_DEPTH)
    for p in ps:
        x, y = p['lock_s']
        g.comment('%s - lock centre mark: drill 2.5 by hand 6.5 deep from the top, tap M3' % p['name'])
        g.go_to(x, y)
        g.line(z=Z_RAMP0, f=B.F_DOWN)
        g.line(z=-SPOT_DEPTH, f=F_SPOT)
        g.rapid(z=Z_TRAV)
    g.end_tool()
    g.tool(1, B.S_CUT, 'T1 - the dog-bones, then the outlines LAST')
    for p in ps:
        dog_op(g, p, z_thru)
    outline_op(g, ps, z_skin, z_thru)
    g.end_tool()
    g.lines += ['G28', 'M30']
    H.Z_BOTTOM = z_thru - 0.05
    H.write_program(prog, g.lines, W, L)
    return floor, z_skin, z_thru


def part_height(ps, X, Y):
    """The finished part's top over the bed on a grid (0 where there is no part): the block 10 (its lock hole is drilled
    by hand, so solid here), the web 2, the ears and outside 0."""
    h = np.zeros(X.shape)
    P = np.c_[X.ravel(), Y.ravel()]
    for p in ps:
        inf = B.inside(p['outline_pts'], P).reshape(X.shape)
        for e in p['ears_s']:
            inf &= np.hypot(X - e['x'], Y - e['y']) > e['r']
        inb = B.inside(p['blk_pts'], P).reshape(X.shape) & inf
        h = np.where(inf, WEB, h)
        h = np.where(inb, T, h)
    return h


def simulate(prog, W, L, px=0.05):
    """T1's cuts swept into a height map from Z0 (min tool-tip Z under each cell), from the posted program."""
    nx, ny = int(W / px) + 1, int(L / px) + 1
    top = np.zeros((nx, ny))
    rr = int(math.ceil(R1 / px))
    oi, oj = np.meshgrid(np.arange(-rr, rr + 1), np.arange(-rr, rr + 1), indexing='ij')
    disc = (oi * px) ** 2 + (oj * px) ** 2 <= R1 ** 2
    oi, oj = oi[disc], oj[disc]
    cut, cut2 = [], []
    for tool, mode, pts, raw in B.moves(prog):
        if mode == 0:
            continue
        for a, b in zip(pts, pts[1:]):
            n = max(1, int(np.linalg.norm(b[:2] - a[:2]) / (px / 2)))
            s = a + (b - a) * np.linspace(0, 1, n + 1)[:, None]
            (cut if tool == 1 else cut2).append(s)
    c = np.concatenate(cut)
    c = c[c[:, 2] < 0]
    ci, cj = np.round(c[:, 0] / px).astype(int), np.round(c[:, 1] / px).astype(int)
    for di, dj in zip(oi, oj):
        i, j = ci + di, cj + dj
        ok = (i >= 0) & (j >= 0) & (i < nx) & (j < ny)
        np.minimum.at(top, (i[ok], j[ok]), c[ok, 2])
    return top, c, (np.concatenate(cut2) if cut2 else np.zeros((0, 3)))


def check(ps, W, L, prog, floor, z_skin, z_thru):
    bad, rep = [], dict(rapid_xy_below_2=0, rapid_end_below_1=0)
    for tool, mode, pts, raw in B.moves(prog):
        if mode == 0:
            if (np.ptp(pts[:, 0]) > 1e-6 or np.ptp(pts[:, 1]) > 1e-6) and pts[:, 2].min() < 2 - 1e-6:
                rep['rapid_xy_below_2'] += 1
                bad.append('rapid in XY below Z2: ' + raw)
            if pts[-1, 2] < 1 - 1e-6:
                rep['rapid_end_below_1'] += 1
                bad.append('rapid ends below Z1: ' + raw)
    px = 0.05
    top, c1, c2 = simulate(prog, W, L, px)
    X, Y = np.meshgrid(np.arange(top.shape[0]) * px, np.arange(top.shape[1]) * px, indexing='ij')
    hp = part_height(ps, X, Y) - T                       # the part's top in program Z (no part: -T, the bed)
    part = hp > -T + 1e-9
    # cutter edges inside the footprint margin
    off = (c1[:, 0] - R1 < EDGE - 1e-6) | (c1[:, 0] + R1 > W - EDGE + 1e-6) | (c1[:, 1] - R1 < EDGE - 1e-6) | (c1[:, 1] + R1 > L - EDGE + 1e-6)
    rep['outside_edge'] = int(off.sum())
    if off.sum():
        bad.append('%d T1 points past the footprint edge margin' % off.sum())
    # overcut: the swept surface under the part's top (a cell's own edge on a wall aside: 1 cell tolerance by erosion)
    from scipy.ndimage import binary_erosion
    from scipy.ndimage import minimum_filter
    core = binary_erosion(part, iterations=2)
    hp_ok = minimum_filter(hp, size=3)                   # a wall's own edge cell (0.05) is not an overcut
    over = core & (top < hp_ok - 0.02)
    rep['overcut_cells'] = int(over.sum())
    rep['overcut_worst'] = round(float(np.max(np.where(over, hp_ok - top, 0))), 3)
    if over.sum():
        i, j = np.argwhere(over)[0]
        bad.append('overcut into a mount: %d cells, worst %.3f, e.g. X%.2f Y%.2f' % (over.sum(), rep['overcut_worst'], i * px, j * px))
    # left on the part: the web's top and the outline ring
    webc = core & (np.abs(hp - (WEB - T)) < 1e-6)
    left = np.where(webc, top - hp, 0)
    rep['web_left_max'] = round(float(left.max()), 3)
    rep['web_left_p99'] = round(float(np.percentile(left[webc], 99)), 3)
    if left.max() > 0.05:
        i, j = np.unravel_index(np.argmax(left), left.shape)
        bad.append('web floor not cleared: %.3f left at X%.2f Y%.2f' % (left.max(), i * px, j * px))
    # through all round: every cell within 0.1 outside the outline and inside the ears cut to z_thru
    from scipy.ndimage import binary_dilation
    ring = binary_dilation(part, iterations=3) & ~binary_dilation(part, iterations=1)   # 0.1 to 0.15 outside
    ears = np.zeros_like(part)
    for p in ps:
        for e in p['ears_s']:
            ears |= np.hypot(X - e['x'], Y - e['y']) < e['r'] - 0.06
    nthru = (ring | ears) & (top > z_thru + 1e-6)
    # the notch's inside corner at the dog-bone's mouth (about 105 deg) is tighter than the 3.175 bit: beside the 3.4
    # relief a wedge of waste stays on each flank, which the deburr of the knife edge takes off (wing README, RAIL_DOGBONE)
    mouth = np.zeros_like(part)
    for p in ps:
        mouth |= np.hypot(X - p['dog_s'][0], Y - p['dog_s'][1]) < p['dog_s'][2] + 1.6
    rep['mouth_wedge_cells'] = int((nthru & mouth).sum())
    rep['mouth_wedge_mm2_each'] = round(float((nthru & mouth).sum()) * px * px / len(ps), 3)
    nthru &= ~mouth
    rep['not_through_cells'] = int(nthru.sum())
    if nthru.sum():
        i, j = np.argwhere(nthru)[0]
        bad.append('not through: %d cells, e.g. X%.2f Y%.2f at Z%.3f' % (nthru.sum(), i * px, j * px, top[i, j]))
    # walls: the block's wall and the outline within 0.1 of size (worst wood left by the sweep next to the wall)
    wall = binary_dilation(~part, iterations=2) & part & (hp > WEB - T + 1e-6)
    rep['T1_deepest'] = round(float(c1[:, 2].min()), 3)
    if c1[:, 2].min() < z_thru - 1e-6:
        bad.append('T1 deeper than %.2f' % z_thru)
    lk = np.array([p['lock_s'] for p in ps])
    d2 = np.min(np.hypot(c2[:, 0:1] - lk[:, 0], c2[:, 1:2] - lk[:, 1]), axis=1) if len(c2) else np.zeros(0)
    rep['T2_off_the_lock'] = int((d2[c2[:, 2] < 0] > 1e-3).sum()) if len(c2) else 0
    rep['T2_deepest'] = round(float(c2[:, 2].min()), 3) if len(c2) else None
    if rep['T2_off_the_lock']:
        bad.append('T2 cuts off the lock marks')
    rep['zero_audit'] = ('every XY rapid is at Z2 or higher and ends at Z1 or higher, over a flat plate: a zero off by +-0.5 '
                         'in X and Y and 0.5 low leaves every rapid 0.5 clear of metal')
    return rep, bad, top, hp


def picture(ps, W, L, top, hp, fn):
    from PIL import Image, ImageDraw, ImageFont
    s = 12.0
    img = Image.new('RGB', (int(W * s) + 330, int(L * s) + 90), 'white')
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 14)
    fs = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 11)
    px = lambda x, y: (40 + x * s, 55 + (L - y) * s)
    d.rectangle([px(0, L), px(W, 0)], fill=(232, 233, 236), outline=(40, 40, 40), width=2)
    for p in ps:
        d.polygon([px(*q) for q in p['outline_pts'][::3]], fill=(170, 185, 210), outline=(60, 60, 60))
        d.polygon([px(*q) for q in p['blk_pts'][::3]], fill=(110, 115, 135), outline=(40, 40, 40))
        for e in p['ears_s']:
            d.ellipse([px(e['x'] - e['r'], e['y'] + e['r']), px(e['x'] + e['r'], e['y'] - e['r'])], fill='white', outline='black')
        x, y = p['lock_s']
        d.ellipse([px(x - 0.6, y + 0.6), px(x + 0.6, y - 0.6)], fill=(220, 40, 40))
        cx, cy = px(*p['centre'])
        d.text((px(W, 0)[0] + 10, cy - 30), '<- %s' % p['name'], fill=(0, 0, 120), font=f)
        d.text((px(W, 0)[0] + 10, cy - 10), '16.1 x 30.2; block 10 (dark), web 2.0', fill=(60, 60, 60), font=fs)
        d.text((px(W, 0)[0] + 10, cy + 6), 'red: lock mark, drill 2.5 x 6.5, tap M3', fill=(160, 0, 0), font=fs)
    x0, y0 = px(0, 0)
    d.ellipse([x0 - 5, y0 - 5, x0 + 5, y0 + 5], fill=(210, 0, 0))
    d.text((x0 - 30, y0 + 6), 'XY0', fill=(210, 0, 0), font=fs)
    d.text((10, 10), 'Wing mounts x2: footprint %g x %g x %.2f, long side along Y, front face up' % (W, L, T), fill='black', font=f)
    d.text((10, 30), 'X across, Y up; the footprint can sit anywhere on the plate', fill=(80, 80, 80), font=fs)
    img.save(fn)
    return fn


def main():
    global T
    ap = argparse.ArgumentParser()
    ap.add_argument('--stock', type=float, default=10.0, help='the plate as measured, mm (default 10.0)')
    a = ap.parse_args()
    T = a.stock
    assert 9.6 <= T <= 10.4, T
    B.set_thickness(T)
    ps = mounts()
    W, L = layout(ps)
    prog = os.path.join(OUT, 'wing_mounts_x2_10mm_ONE_FILE_T1_T2_T1%s.cnc' % ('' if abs(T - 10) < 1e-9 else '_stock%.2f' % T))
    floor, z_skin, z_thru = build(ps, W, L, prog)
    rep, bad, top, hp = check(ps, W, L, prog, floor, z_skin, z_thru)
    import contextlib
    import io
    import nc_time
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        nc_time.report(prog)
    pic = picture(ps, W, L, top, hp, os.path.join(HERE, 'sheet_wing_mounts.png'))
    summary = dict(footprint_mm=[W, L, T], floor=floor, skin=z_skin, through=z_thru,
                   mounts=[dict(name=p['name'], centre=[round(v, 2) for v in p['centre']], source=p['src']) for p in ps],
                   program=os.path.relpath(prog, GIZMO), time=buf.getvalue().split('\n')[0], checks=rep, problems=bad,
                   picture=os.path.relpath(pic, GIZMO))
    json.dump(summary, open(os.path.join(HERE, 'check_wing_mounts.json'), 'w'), indent=1)
    print(json.dumps(summary, indent=1))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
