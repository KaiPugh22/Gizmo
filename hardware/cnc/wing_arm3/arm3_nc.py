"""
The wing turntable arm, design A3 (hardware/cad/wings/whatif/arm_metal_2026-12-13/A3_3mm_sheet), from 3 mm 6061 on the
Z1: per wing an L1 (gear side: square-nut windows with necks) and an L2 (block-wall side: windows, a hex window, two
countersinks). One setup, the +y face up. README.md beside this file says why it is cut this way.

    ~/.local/share/crown-cad/bin/python -I arm3_nc.py both          # both wings, 86 x 100
    ~/.local/share/crown-cad/bin/python -I arm3_nc.py right         # one wing, 86 x 54 (the left: `left`)
    ... --thick 3.05 to rebuild for the sheet as measured; --no-audit skips the zero-off audit

The parts come straight from the design's cut-pose STEPs. The ops and the checks reuse wing_alu5/alu5_lib.py (helix,
countersink, chamfer, the height-map Sim and the zero-off audit) and the eye back plate's G-code writer. Nothing here
talks to the machine.
"""
import argparse
import json
import math
import re
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'wing_alu5'))
import alu5_lib as A                                # noqa: E402
from alu5_lib import BP, H, R1                     # noqa: E402
from build123d import Axis, GeomType, Location, import_step   # noqa: E402

DESIGN = os.path.join(GIZMO, 'hardware', 'cad', 'wings', 'whatif', 'arm_metal_2026-12-13', 'A3_3mm_sheet')
STEP = os.path.join(DESIGN, 'step')
OUT = os.path.join(HERE, 'nc')

T = 3.0                               # sheet, set by --thick
Z_THRU = -(T + A.THRU_UNDER)
R9 = 1.0                              # T9, 2.0 corn
T9_PITCH, F_T9 = 0.05, 150            # holes: the cam plates' T9 helix (Kai 2026-12-13: T9 in 6061, conservatively)
T9_LIFT = 0.5                         # T9 lifts out for the chips every 0.5 deep (the skill's 2026-12-13 entry)
T9_LEVEL, F_T9_SLOT, T9_STOCK = 0.05, 150, 0.05    # openings: ramped like the holes, 0.05 a lap, F150; 0.05 left a side
T9_FIN_LAP, F_T9_FIN, F_T9_CORNER, CORNER_SLOW = 0.5, 150, 75, 0.4   # the wall: 0.05 radial, F75 within 0.4 of a corner
NECK_PAST = 0.2                       # L1's necks: T9's centre runs this far past the outline, its edge 1.2
CH = 0.3                              # the required deburr round L2's top outline (the design's verifier)
CH_OUT = A.T3_TIP                     # T3's centre this far outside the outline: tip CH deep makes CH x 45
CLAMP_MAX, CLEAR = 14.0, 3.0
CLAMP_SQ, WEB_MIN = 7.5, 2.5          # least clamp corner square (3 clear of every cut); least waste web between channels
GAP = 9.2                             # bbox to bbox: two 3.325 channels leave a 2.55 web, the waste stays one piece
OUT_LAP, FREE_STEP = 0.5, 0.25        # outline: ramped 0.5 a lap to the skin, freed 0.25 a level (the blades' cut)
SKIN = 1.0
Z_RAMP0, Z_TRAV = A.Z_RAMP0, A.Z_TRAV
STOCK = A.STOCK
F_SLOT, F_FIN, F_DOWN, S_CUT, S_FIN = A.F_SLOT, A.F_FIN, A.F_DOWN, A.S_CUT, A.S_FIN


def set_thick(t):
    global T, Z_THRU
    T, Z_THRU = t, -(t + A.THRU_UNDER)


_kernel = A.kernel


def kernel(tool):                     # the Sim and the audit learn T9, a flat 2.0
    if tool == 9:
        return (lambda d: np.zeros_like(d)), R9
    return _kernel(tool)


A.kernel = kernel


# ---------------------------------------------------------------- the parts, from the STEPs ----------------------
def prims_of(w):
    c = A.circ(w)
    return A.circle(c[0], c[1]) if c else BP.wire_prims(w)


def kasa(pts):
    p = np.asarray(pts, float)
    M = np.c_[2 * p[:, 0], 2 * p[:, 1], np.ones(len(p))]
    sol = np.linalg.lstsq(M, (p ** 2).sum(1), rcond=None)[0]
    return math.sqrt(sol[2] + sol[0] ** 2 + sol[1] ** 2)


def verts(w):
    return np.unique(np.round([(v.X, v.Y) for v in w.vertices()], 6), axis=0)


def fit_window(w):
    b = w.bounding_box()
    c, hw, hh = ((b.min.X + b.max.X) / 2, (b.min.Y + b.max.Y) / 2), b.size.X / 2, b.size.Y / 2
    v = verts(w)
    rs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = v[(sx * (v[:, 0] - c[0]) > hw - 1.2) & (sy * (v[:, 1] - c[1]) > hh - 1.2)]
            rs.append(kasa(q))
    return dict(c=c, hw=hw, hh=hh, r=min(rs), r_all=[round(r, 4) for r in rs])


def fit_hex(w):
    b = w.bounding_box()
    c = ((b.min.X + b.max.X) / 2, (b.min.Y + b.max.Y) / 2)
    a = b.size.X / 2                                   # flats square to X
    v = verts(w) - c
    assert (np.abs(np.abs(v[:, 0]) - a) < 1e-4).sum() >= 4, 'hex flats not square to X'
    ang = np.degrees(np.arctan2(v[:, 1], v[:, 0]))
    rs = []
    for t in (30, 90, 150, -150, -90, -30):
        d = (ang - t + 180) % 360 - 180
        q = v[(np.abs(d) < 31) & (np.hypot(v[:, 0], v[:, 1]) > a * 0.99)]
        rs.append(kasa(q))
    return dict(c=c, a=a, r=min(rs), r_all=[round(r, 4) for r in rs])


def load_layer(fn, rot=0):
    """rot 180: the part turned half a turn in the sheet's plane (same face up), its bbox corner back at the origin."""
    s = import_step(fn)
    if rot:
        s = s.rotate(Axis.Z, rot)
        b0 = s.bounding_box()
        s = s.moved(Location((-b0.min.X, -b0.min.Y, 0)))
    bb = s.bounding_box()
    assert abs(bb.min.Z) < 1e-6 and abs(bb.size.Z - 3.0) < 1e-3, fn
    ff = A.flat_faces(s)
    bot = max([f for z, n, f in ff if z == 0.0 and n < 0], key=lambda f: f.area)
    top = max([f for z, n, f in ff if n > 0 and abs(z - bb.max.Z) < 1e-3], key=lambda f: f.area)
    return s, bot, top


def make_part(kind, side, x0, y0, rot=0):
    """kind 'L1' or 'L2'; side 'R' or 'L'. L1 is the same part both sides (turned over for the left). rot: L2 only, 0 or
    180 (half a turn in the plane, so its hub, not its square top corner, faces a clamp corner)."""
    assert rot == 0 or kind == "L2", "L1 reads its notches in its own pose"
    fn = {'L1': 'arm_L1_3mm_cut_pose', 'L2': 'arm_L2_3mm_cut_pose' if side == 'R' else 'arm_L2_left_3mm_cut_pose'}[kind]
    s, bot, top = load_layer(os.path.join(STEP, fn + '.step'), rot)
    loc = Location((x0, y0, 0))
    p = dict(kind=kind, side=side, name='%s %s' % ('right' if side == 'R' else 'left', kind),
             src=os.path.relpath(os.path.join(STEP, fn + '.step'), GIZMO), x0=x0, y0=y0, rot=rot, area=bot.area)
    mv = lambda q: (q[0] + x0, q[1] + y0)
    p['holes'], p['windows'], p['hex'], p['light'], p['notches'], p['csk'] = [], [], None, None, [], []
    for w in bot.inner_wires():
        ks = {e.geom_type for e in w.edges()}
        c = A.circ(w)
        if c:
            p['holes'].append((mv(c[0]), 2 * c[1]))
        elif ks == {GeomType.LINE} and len(w.edges()) == 24:
            h = fit_hex(w)
            h['c'] = mv(h['c'])
            p['hex'] = h
        elif ks == {GeomType.LINE}:
            win = fit_window(w)
            win['c'] = mv(win['c'])
            p['windows'].append(win)
        else:
            p['light'] = w.moved(loc)
    outer = bot.outer_wire()
    if kind == 'L1':                                  # the plain outline is L2's (right); the notches are window + neck
        _, b2, _ = load_layer(os.path.join(STEP, 'arm_L2_3mm_cut_pose.step'))
        plain = b2.outer_wire()
        wins = [fit_window(w) for w in b2.inner_wires() if not A.circ(w) and {e.geom_type for e in w.edges()} ==
                {GeomType.LINE} and len(w.edges()) != 24]
        segs = [e for e in outer.edges() if e.geom_type == GeomType.LINE and abs(e.start_point().X - e.end_point().X) < 1e-6
                and max(e.start_point().Y, e.end_point().Y) < 1.75 and min(e.start_point().Y, e.end_point().Y) > -1e-6]
        xs = sorted(round(e.start_point().X, 4) for e in segs)
        for win in wins:
            nx = [x for x in xs if abs(x - win['c'][0]) < win['hw']]
            assert len(nx) == 2, (nx, win)
            p['notches'].append(dict(c=mv(win['c']), hw=win['hw'], hh=win['hh'], r=win['r'], r_all=win['r_all'],
                                     nhw=(nx[1] - nx[0]) / 2, nc=mv(((nx[0] + nx[1]) / 2, 0.0))))
        # the check that this reading is the STEP: plain less the notches, holes and window is L1's face
        from build123d import Face
        f = Face(plain.moved(loc))
        for n in p['notches']:
            f = f - notch_shape(n, 1.0)
        for w in bot.inner_wires():
            f = f - Face(w.moved(loc))
        b_ = bot.moved(loc)
        p['L1_vs_step_mm2'] = round((f - b_).area + (b_ - f).area, 4)
    else:
        plain = outer
        for w in top.inner_wires():
            c = A.circ(w)
            if c and c[1] > 2.0:
                hole = min(p['holes'], key=lambda h: math.dist(h[0], mv(c[0])))
                p['csk'].append(dict(c=mv(c[0]), r_face=c[1], depth=round(c[1] - hole[1] / 2, 4)))
    p['plain'] = plain.moved(loc)
    p['outer'] = outer.moved(loc)
    p['rough'], p['fin'] = A.offset(p['plain'], R1 + STOCK), A.offset(p['plain'], R1)
    p['chamfer'] = A.offset(p['plain'], CH_OUT) if kind == 'L2' else None
    if p['light'] is not None:
        p['light_rough'], p['light_fin'] = A.offset(p['light'], -(R1 + STOCK)), A.offset(p['light'], -R1)
    bb = p['plain'].bounding_box()
    p['bbox'] = (bb.min.X, bb.min.Y, bb.max.X, bb.max.Y)
    p['centre'] = ((bb.min.X + bb.max.X) / 2, (bb.min.Y + bb.max.Y) / 2)
    return p


# ---------------------------------------------------------------- T9 loops, exact (R 1.0 corners = T9's radius) ----
def rrect(c, hw, hh, r):
    """CCW rounded rectangle, from the middle of the +x side; r 0 = sharp."""
    x, y = c
    r = max(0.0, min(r, hw, hh))
    ax, ay = hw - r, hh - r
    corners = [((x + ax, y + ay), (x + hw, y + ay), (x + ax, y + hh)), ((x - ax, y + ay), (x - ax, y + hh), (x - hw, y + ay)),
               ((x - ax, y - ay), (x - hw, y - ay), (x - ax, y - hh)), ((x + ax, y - ay), (x + ax, y - hh), (x + hw, y - ay))]
    out, cur, start = [], (x + hw, y), (x + hw, y)
    for cc, p0, p1 in corners:
        if math.dist(cur, p0) > 1e-9:
            out.append(BP.Prim('L', cur, p0))
        if r > 1e-9:
            out.append(BP.Prim('A', p0, p1, cc, True))
        cur = p1
    out.append(BP.Prim('L', cur, start))
    return [q for q in out if q.length() > 1e-6]


def window_loop(win, rt):
    return rrect(win['c'], win['hw'] - rt, win['hh'] - rt, win['r'] - rt)


def hex_loop(h, rt):
    """CCW hexagon, flats square to X, half across flats a - rt, sharp corners (the drawn R is T9's own)."""
    a = h['a'] - rt
    R = a / math.cos(math.radians(30))
    pts = [(h['c'][0] + R * math.cos(math.radians(t)), h['c'][1] + R * math.sin(math.radians(t))) for t in (-30, 30, 90, 150, 210, 270)]
    return [BP.Prim('L', pts[k], pts[(k + 1) % 6]) for k in range(6)]


def notch_loop(n, rt):
    """L1's window + neck as T9's centre sees it at rt (CCW): the window's rectangle less rt, the neck's strip less rt, and
    arcs of radius rt round the two corners where the neck meets the window; the strip runs NECK_PAST past the outline
    (the outline is at y = 0 of the part, the window beyond it in +y). mouth: where the strip ends (rt 0: the drawn shape)."""
    cx, cy = n['c']
    hw, hh, nh = n['hw'], n['hh'], n['nhw']
    y_m = n['nc'][1] - NECK_PAST
    yw = cy - hh                                         # the window's edge nearest the mouth
    out = []
    p = [(cx + nh - rt, y_m), (cx + nh - rt, yw)]
    out.append(BP.Prim('L', p[0], p[1]))
    if rt > 1e-9:
        out.append(BP.Prim('A', p[1], (cx + nh, yw + rt), (cx + nh, yw), False))
    q = [(cx + nh, yw + rt), (cx + hw - rt, yw + rt), (cx + hw - rt, cy + hh - rt), (cx - hw + rt, cy + hh - rt),
         (cx - hw + rt, yw + rt), (cx - nh, yw + rt)]
    for a, b in zip(q, q[1:]):
        out.append(BP.Prim('L', a, b))
    out.append(BP.Prim('A', q[-1], (cx - nh + rt, yw), (cx - nh, yw), False))
    out.append(BP.Prim('L', (cx - nh + rt, yw), (cx - nh + rt, y_m)))
    out.append(BP.Prim('L', (cx - nh + rt, y_m), p[0]))
    return [o for o in out if o.length() > 1e-6]


def notch_rough(n, rt):
    """L1's window + neck for the clearing ramp (CCW): the neck strip's sides run straight up into the window to rt
    over its near edge, then round the window's rectangle less rt. notch_loop's arcs round the neck's corners would
    leave an island in the middle of the window (centre 1.03 from the path); this loop leaves none (every point within
    0.8 of the path) and stays rt off the neck's corners. Its own sharp corners are T9's radius off the window's."""
    cx, cy = n['c']
    hw, hh, nh = n['hw'], n['hh'], n['nhw']
    y_m, yw = n['nc'][1] - NECK_PAST, cy - hh
    q = [(cx + nh - rt, y_m), (cx + nh - rt, yw + rt), (cx + hw - rt, yw + rt), (cx + hw - rt, cy + hh - rt),
         (cx - hw + rt, cy + hh - rt), (cx - hw + rt, yw + rt), (cx - nh + rt, yw + rt), (cx - nh + rt, y_m)]
    return [BP.Prim('L', a, b) for a, b in zip(q, q[1:] + q[:1]) if math.dist(a, b) > 1e-6]


def notch_shape(n, mouth):
    """The drawn notch (window R corners and the neck strip out to mouth past the outline), for the STEP comparison."""
    from build123d import Face, Wire
    win = Face(Wire.make_polygon([tuple(q) for q in A.sample(rrect(n['c'], n['hw'], n['hh'], n['r']), 0.01)], close=True))
    cx = n['nc'][0]
    y0, y1 = n['nc'][1] - mouth, n['c'][1]
    neck = Face(Wire.make_polygon([(cx - n['nhw'], y0), (cx + n['nhw'], y0), (cx + n['nhw'], y1), (cx - n['nhw'], y1)], close=True))
    return win + neck


# ---------------------------------------------------------------- operations ----------------------------------------
def here(g):
    return (0.0, 0.0) if not g.pos or g.pos[0] is None else g.pos[:2]


def t9_holes(g, p):
    for c, d in [(q[0][:2], q[1]) for q in sorted(((h[0], h[1]) for h in p['holes']), key=lambda h: math.dist(h[0], here(g)))]:
        g.comment('%s - hole %.1f through: T9 helix r %.2f, %.2f a turn at F%d, a lift every %.1f for the chips, a full '
                  'turn at the bottom' % (p['name'], d, (d - 2 * R9) / 2, T9_PITCH, F_T9, T9_LIFT))
        A.helix(g, c, d, Z_RAMP0, Z_THRU, pitch=T9_PITCH, f=F_T9, r_tool=R9, peck=T9_LIFT)


def slow_corners(prims):
    """(prim, feed) along a CCW loop: lines within CORNER_SLOW of a sharp left turn (where T9 wraps the drawn R 1.0, its
    own radius) at F_T9_CORNER, the rest at F_T9_FIN."""
    n = len(prims)

    def tan(q, t0, t1):
        a, b = np.asarray(q.at(t0)), np.asarray(q.at(t1))
        v = b - a
        return v / (np.hypot(*v) + 1e-15)

    def sharp_left(k):                               # the joint at the end of prim k
        a, b = tan(prims[k], 0.999, 1.0), tan(prims[(k + 1) % n], 0.0, 0.001)
        return a[0] * b[1] - a[1] * b[0] > math.sin(math.radians(5.0))
    out = []
    for k, q in enumerate(prims):
        s0, s1 = sharp_left((k - 1) % n), sharp_left(k)
        L = q.length()
        if q.kind != 'L' or not (s0 or s1):
            out.append((q, F_T9_FIN))
            continue
        a = min(CORNER_SLOW, L / 2) if s0 else 0.0
        b = min(CORNER_SLOW, L / 2) if s1 else 0.0
        pts = [q.p0]
        cuts = [t for t in (a / L, 1 - b / L) if 1e-6 < t < 1 - 1e-6]
        for t in cuts:
            pts.append(tuple(q.at(t)))
        pts.append(q.p1)
        segs = [BP.Prim('L', u, v) for u, v in zip(pts, pts[1:]) if math.dist(u, v) > 1e-6]
        for j, sg in enumerate(segs):
            mid = np.asarray(sg.at(0.5))
            d0, d1 = math.dist(mid, q.p0), math.dist(mid, q.p1)
            slow = (s0 and d0 < a + 1e-9) or (s1 and d1 < b + 1e-9)
            out.append((sg, F_T9_CORNER if slow else F_T9_FIN))
    return out


def path_feeds(g, items, z0, z1):
    tot = sum(q.length() for q, f in items)
    s = 0.0
    for q, f in items:
        s += q.length()
        z = z0 + (z1 - z0) * s / tot
        if q.kind == 'L':
            g.line(q.p1[0], q.p1[1], z, f)
        else:
            g.arc(q, z, f)


def chip_lift(g, z):
    """Straight up out of the cut for the air blast, back down to 0.1 over z at Z F600, then onto z at F_DOWN."""
    g.line(z=Z_RAMP0 + 0.8, f=F_DOWN * 3)
    g.line(z=z + 0.1, f=F_DOWN * 3)
    g.line(z=z, f=F_DOWN)


def t9_opening(g, title, rough, fin):
    """Cleared, no slug, T9 as light as its holes (Kai 2026-12-13, "conservatively with a corn mill"): T9 ramps round
    the loop T9_STOCK in from the wall, T9_LEVEL a lap at F_T9_SLOT (the holes' 0.05 a turn at F150), lifting out every
    T9_LIFT for the chips, then a flat lap at the bottom. Then the wall from the top again at the drawn size, T9_FIN_LAP
    a lap: T9_STOCK radial at F_T9_FIN, F_T9_CORNER within CORNER_SLOW of each corner, where the drawn R 1.0 is T9's own
    radius and the cutter wraps the corner. A flat lap at the bottom."""
    g.comment(title)
    lp = A.oriented(rough, True, here(g))
    g.go_to(*lp[0].p0)
    g.line(z=Z_RAMP0, f=F_DOWN)
    z, next_lift = Z_RAMP0, -T9_LIFT
    for zl in A.levels(Z_RAMP0, Z_THRU, T9_LEVEL):
        if z <= next_lift + 1e-9:
            chip_lift(g, z)
            next_lift -= T9_LIFT
        g.path(lp, z, zl, F_T9_SLOT)
        z = zl
    g.path(lp, z, z, F_T9_SLOT)
    g.rapid(z=Z_TRAV)
    fp = slow_corners(A.oriented(fin, True, lp[0].p0))
    g.comment('the wall: T9 at the drawn size, %.2f radial, %.1f a lap from the top, F%d, F%d within %.1f of each corner, '
              'then a flat lap at the bottom' % (T9_STOCK, T9_FIN_LAP, F_T9_FIN, F_T9_CORNER, CORNER_SLOW))
    g.go_to(*fp[0][0].p0)
    g.line(z=Z_RAMP0, f=F_DOWN)
    z = Z_RAMP0
    for zl in A.levels(Z_RAMP0, Z_THRU, T9_FIN_LAP):
        path_feeds(g, fp, z, zl)
        z = zl
    path_feeds(g, fp, z, z)
    g.rapid(z=Z_TRAV)


def t9_part(g, p):
    t9_holes(g, p)
    for n in sorted(p['notches'], key=lambda n: math.dist(n['c'], here(g))):
        t9_opening(g, '%s - square-nut window %.1f x %.1f with its %.1f neck out through the top edge: T9, cleared' %
                   (p['name'], 2 * n['hw'], 2 * n['hh'], 2 * n['nhw']), notch_rough(n, R9 + T9_STOCK), notch_loop(n, R9))
    for w in sorted(p['windows'], key=lambda w: math.dist(w['c'], here(g))):
        t9_opening(g, '%s - square-nut window %.1f x %.1f: T9, cleared' % (p['name'], 2 * w['hw'], 2 * w['hh']),
                   window_loop(w, R9 + T9_STOCK), window_loop(w, R9))
    if p['hex']:
        h = p['hex']
        g.comment('%s - hex window %.1f across flats: T9 bores its middle 3.4 first' % (p['name'], 2 * h['a']))
        A.helix(g, h['c'], 3.4, Z_RAMP0, Z_THRU, pitch=T9_PITCH, f=F_T9, r_tool=R9, peck=T9_LIFT)
        t9_opening(g, '%s - hex window, the rest: T9, cleared' % p['name'], hex_loop(h, R9 + T9_STOCK), hex_loop(h, R9))


def t3_part(g, p):
    passes = []
    for k in sorted(p['csk'], key=lambda k: math.dist(k['c'], here(g))):
        passes.append(A.countersink(g, k['c'], k['r_face'], k['depth'], 0.0, '%s - countersink %.1f at the face, %.2f deep, '
                                    'traced: T3 circles %.1f a step, F%d' % (p['name'], 2 * k['r_face'], k['depth'], A.T3_STEP, A.F_T3)))
    A.chamfer(g, p['chamfer'], CH, 0.0, '%s - the top outline deburr %.1f x 45, REQUIRED: T3 tip %.2f deep, %.2f outside the '
              'outline, one ramped lap and a flat lap, F%d' % (p['name'], CH, CH, CH_OUT, A.F_T3))
    return passes


def t1_light(g, p):
    rp = A.oriented(p['light_rough'], True, here(g))
    g.comment('%s - lightening window: T1 ramps round it %.1f a lap at F%d, a flat lap, then one climb lap at the drawn '
              'size, full depth, F%d, %d rpm' % (p['name'], OUT_LAP, F_SLOT, F_FIN, S_FIN))
    g.go_to(*rp[0].p0)
    g.line(z=Z_RAMP0, f=F_DOWN)
    z = Z_RAMP0
    for zl in A.levels(Z_RAMP0, Z_THRU, OUT_LAP):
        g.path(rp, z, zl, F_SLOT)
        z = zl
    g.path(rp, z, z, F_SLOT)
    fp = A.oriented(p['light_fin'], True, rp[0].p0)
    g.spindle(S_FIN)
    g.line(*fp[0].p0, f=F_FIN)
    g.path(fp, Z_THRU, Z_THRU, F_FIN)
    g.line(*rp[0].p0)
    g.rapid(z=Z_TRAV)
    g.spindle(S_CUT)


def outline_levels():
    z_skin = -(T - SKIN)
    rough = A.levels(0.0, z_skin, OUT_LAP)
    free = [z for z in A.levels(z_skin, -T, FREE_STEP)] + [Z_THRU]
    return z_skin, rough, free


def t1_outlines(g, parts):
    """Each part: a channel ramped OUT_LAP a lap to SKIN over the tape, a flat lap, the finishing lap on the wall while
    the skin holds it; then the freeing laps at the finished size over all parts, FREE_STEP a level, the last into the
    tape, and a flat lap there."""
    z_skin, rough, free = outline_levels()
    seam = {}
    cur = (0.0, 0.0)                                  # not here(g): ALL IN ONE and program C cut the same moves
    for p in near_order(parts, cur):
        r1 = A.oriented(p['rough'], False, cur)
        fp = A.oriented(p['fin'], False, r1[0].p0)
        seam[p['name']] = (r1, fp)
        g.comment('%s - outline channel to Z%.2f, %.1f over the tape: T1 ramps %.1f a lap at F%d, %.2f left'
                  % (p['name'], z_skin, SKIN, OUT_LAP, F_SLOT, STOCK))
        g.go_to(*r1[0].p0)
        g.line(z=Z_RAMP0, f=F_DOWN)
        z = Z_RAMP0
        for zl in rough:
            g.path(r1, z, zl, F_SLOT)
            z = zl
        g.path(r1, z, z, F_SLOT)
        g.comment('%s - outline finishing lap to Z%.2f, climb, F%d, %d rpm, while the skin holds it' % (p['name'], z_skin, F_FIN, S_FIN))
        g.spindle(S_FIN)
        g.line(*fp[0].p0, f=F_FIN)
        g.path(fp, z_skin, z_skin, F_FIN)
        g.line(*r1[0].p0)
        g.rapid(z=Z_TRAV)
        g.spindle(S_CUT)
        cur = r1[0].p0
    z = z_skin
    order = near_order(parts, cur)
    for zl in free:
        g.comment('Freeing, all %d parts - lap down to Z%.2f at the finished size, F%d' % (len(parts), zl, F_SLOT))
        for p in order:
            r1, fp = seam[p['name']]
            g.go_to(*r1[0].p0)
            g.line(z=z, f=F_DOWN)
            g.line(*fp[0].p0, f=F_SLOT)
            g.path(fp, z, zl, F_SLOT)
            if zl == free[-1]:
                g.path(fp, zl, zl, F_SLOT)
            g.line(*r1[0].p0, f=F_SLOT)
            g.rapid(z=Z_TRAV)
        z = zl


def near_order(parts, start):
    out, left, cur = [], list(parts), start
    while left:
        p = min(left, key=lambda q: math.dist(q['centre'], cur))
        left.remove(p)
        out.append(p)
        cur = p['centre']
    return out


# ---------------------------------------------------------------- layout and programs ------------------------------
JOBS = {'both': ([('L1', 'R'), ('L2', 'R'), ('L1', 'L'), ('L2', 'L')], (86.0, 100.0)),   # 96 left 7.0 clamp corners
        'right': ([('L1', 'R'), ('L2', 'R')], (86.0, 54.0)),
        'left': ([('L1', 'L'), ('L2', 'L')], (86.0, 54.0))}
L2_ROT = 180                          # the right L2 half a turn: its hub, not its square top corner, at a right-hand corner
HUB_SHIFT = 2.0                       # the parts in the outer rows moved this far in from the edge their hub faces
PW, PL = 29.4, 34.5


def layout(job, sheet):
    kinds, (SX, SY) = JOBS[job][0], sheet
    rows = (len(kinds) + 1) // 2
    mx = (SX - 2 * PW - GAP) / 2
    my = (SY - rows * PL - (rows - 1) * GAP) / 2
    parts = []
    for k, (kind, side) in enumerate(kinds):
        col, row = k % 2, k // 2
        rot = L2_ROT if (kind, side) == ('L2', 'R') else 0      # the left L2 is the mirror: its hub is already at a corner
        # the hub is at the bbox's high-Y end in the cut pose, at its low-Y end turned: move it in from the sheet's edge
        dy = 0.0                                      # two rows: no shift, the hubs would close the web between rows
        if rows == 1 and rot == 0 and row == rows - 1:
            dy = -HUB_SHIFT
        if rows == 1 and rot and row == 0:
            dy = HUB_SHIFT
        parts.append(make_part(kind, side, mx + col * (PW + GAP), my + row * (PL + GAP) + dy, rot))
    return parts


def header(lines):
    out = []
    for s in lines:
        s = '(%s)' % s.replace('; ', ', ').replace(';', ',')
        assert s.count('(') == 1 and s.count(')') == 1 and not set(s) & set('[]'), s
        out.append(s)
    return out + ['G90 G94', 'G17', 'G21']


TOOLS = {9: 'T9 - corn cob 2.0, aluminium, light: the 3.4 holes, the square-nut windows and necks, the hex window. '
            'The 3.4 holes are T9, not a T1 helix: T9 is loaded for the windows anyway and its 0.7 orbit leaves more '
            'chip room than T1 0.11, see README',
         3: 'T3 - 90 deg chamfer 3.175: L2 countersinks, traced, and the required 0.3 deburr round L2 top outline',
         1: 'T1 - Makera single-flute O-flute 3.175, aluminium: %s'}


def build(job, parts, sheet, clamps):
    SX, SY = sheet
    sub = os.path.join(OUT, job)
    os.makedirs(sub, exist_ok=True)
    progs = dict(A=os.path.join(sub, 'arm3_%s_A_holes_windows_csk_deburr_light_T9_T3_T1.cnc' % job),
                 C=os.path.join(sub, 'arm3_%s_C_outlines_LAST_T1.cnc' % job),
                 ALL=os.path.join(sub, 'arm3_%s_ALL_IN_ONE_T9_T3_T1.cnc' % job))
    l2 = [p for p in parts if p['kind'] == 'L2']
    where = ', '.join('%s centre X%.1f Y%.1f' % (p['name'], p['centre'][0], p['centre'][1]) for p in parts)
    z_skin, _, _ = outline_levels()
    common = [
        'Z0 = THE TOP OF THE SHEET, touched off with paper on it, no probe. XY0 = THE BLANK FRONT-LEFT CORNER, X along the '
        '%.0f side, all cutting in +X +Y. The same zero for every file of this job' % SX,
        'HOLDING: X-Fasten tape under the whole blank on a flat sacrificial board, no tabs. CLAMPS ONLY in the corner squares '
        '%s, no taller than %.0f over the sheet. Every cut stays %.1f off them' % (clamps, CLAMP_MAX, CLEAR),
        'THE +y FACE UP: L2 countersinks and deburr are cut from the top. L1 has only through features, so either face',
        'SHEET: built for %.2f. Through cuts end at Z%.2f, %.2f into the tape. MEASURE IT: %.2f to %.2f runs as built, '
        'else rebuild: arm3_nc.py %s --thick T' % (T, Z_THRU, A.THRU_UNDER, T - 0.15, T + 0.10, job),
        'PARTS - %s' % where]
    after = ['AFTER: deburr every edge and the window corners with a file, keep L2 top chamfer. Check a DIN 562 square nut '
             'drops into each window pair and the M3 hex nut into L2 hex. GLUE L1 to L2 with epoxy or Loctite 638, '
             'aligned on the two M3 x 10 countersunk gear screws pushed through both layers. Then the square nuts in '
             'the windows and the hex nut in L2 hex. README: hardware/cnc/wing_arm3/README.md',
             'LUBRICANT: brush WD-40 or cutting fluid on the cut before each tool and again halfway, air blast on, M7']

    def a_ops(g, t1_what):
        g.tool(9, S_CUT, TOOLS[9])
        for p in near_order(parts, (0, 0)):
            t9_part(g, p)
        g.end_tool()
        csk = {}
        g.tool(3, S_CUT, TOOLS[3])
        for p in near_order(l2, (0, 0)):
            csk[p['name']] = t3_part(g, p)
        g.end_tool()
        g.tool(1, S_CUT, TOOLS[1] % t1_what)
        for p in near_order(parts, (0, 0)):
            t1_light(g, p)
        return csk
    order_a = ('T9 per part: the 3.4 holes, helical, then the square-nut windows, L1 with their necks, then L2 hex window, '
               'each cleared, no slugs. T3 per L2: the two countersinks traced, then the 0.3 deburr round its outline. '
               'T1 per part: the lightening window')
    order_c = ('T1 outlines LAST: each part channelled to Z%.2f and its wall finished while the skin holds, then the freeing '
               'laps over all parts, %.2f a level, the last into the tape' % (z_skin, FREE_STEP))
    title = 'WING ARM A3 LAYERS, %.2f 6061 SHEET - %s - BLANK %.0f x %.0f x %.2f, X x Y - ONE SETUP' % (
        T, ', '.join(p['name'] for p in parts), SX, SY, T)

    gA = BP.G()
    gA.lines = header(['%s - PROGRAM A of A then C, or run ALL IN ONE instead - TOOLS T9, T3, T1: 3 tool loads' % title] + common +
                      ['ORDER: ' + order_a, 'NEXT: program C, T1 stays in', 'TIME_PLACEHOLDER'] + after)
    csk = a_ops(gA, 'the lightening windows')
    gA.end_tool()
    finish(gA, progs['A'], SX, SY)

    gC = BP.G()
    gC.lines = header(['%s - PROGRAM C of A then C - TOOL T1: 1 tool load, none if T1 is still in from A' % title] + common +
                      ['ORDER: ' + order_c, 'TIME_PLACEHOLDER'] + after)
    gC.tool(1, S_CUT, TOOLS[1] % 'the outlines, last')
    t1_outlines(gC, parts)
    gC.end_tool()
    finish(gC, progs['C'], SX, SY)

    gL = BP.G()
    gL.lines = header(['%s - ALL IN ONE, instead of A then C - TOOLS T9, T3, T1: 3 tool loads' % title] + common +
                      ['ORDER: ' + order_a + '. Then ' + order_c, 'TIME_PLACEHOLDER'] + after)
    a_ops(gL, 'the lightening windows, then the outlines last')
    t1_outlines(gL, parts)
    gL.end_tool()
    finish(gL, progs['ALL'], SX, SY)
    times = {k: fix_time(v) for k, v in progs.items()}
    return progs, times, csk


def xy_first_after_m6(lines):
    """After a tool change the spindle waits over the tool setter (back right): nothing may move in Z there before the
    first XY move. The writer's bare G0 Z20 after each M6 is dropped and the first XY move, which must be a plain G0,
    carries the highest Z dropped (wing_oak/oak_nc's rule). Returns (lines, number merged)."""
    import re
    out, armed, pend, n = [], False, [], 0
    for s in lines:
        c = re.sub(r'\(.*?\)', '', s).strip().upper()
        if re.search(r'T\d+\s*M6', c):
            armed, pend = True, []
            out.append(s)
            continue
        if armed:
            w = dict((k, float(v)) for k, v in re.findall(r'([XYZ])([-+]?(?:\d+\.?\d*|\.\d+))', c))
            if 'X' in w or 'Y' in w:
                armed = False
                if pend:
                    if not re.match(r'G0\b', c) or 'Z' in w:
                        raise ValueError('the first XY move after a tool change is not a plain rapid: %s' % s)
                    s = '%s Z%.1f' % (s.rstrip(), max(pend))
                    n += 1
            elif 'Z' in w:
                if not re.match(r'G0\b', c):
                    raise ValueError('a feed move in Z over the tool setter: %s' % s)
                pend.append(w['Z'])
                continue
        out.append(s)
    return out, n


def finish(g, path, SX, SY):
    g.lines += ['G28', 'M30']
    g.lines, n_m6 = xy_first_after_m6(g.lines)
    assert n_m6 == sum(1 for s in g.lines if re.search(r'T\d+\s*M6', s)), 'a tool change kept a Z move before its XY'
    H.Z_BOTTOM = Z_THRU - 0.05
    H.check_travel(g.lines, os.path.basename(path), SX, SY)
    open(path, 'w').write('\n'.join(g.lines))


def fix_time(path):
    mins, n = A.time_of(path)
    txt = open(path).read().replace('TIME_PLACEHOLDER', 'TIME: about %.0f min of cutting plus %d tool load%s, about %.0f min '
                                    'in all by the estimator, the Carvera own figure runs longer'
                                    % (mins, n, '' if n == 1 else 's', mins + n))
    open(path, 'w').write(txt)
    return dict(cutting_min=round(mins, 1), tool_loads=n)


# ---------------------------------------------------------------- checks ---------------------------------------------
def polymask(rings_pts, nx, ny, px, fill_holes=True):
    """Pixel mask (nx, ny) of an outer ring less hole rings, by PIL (pixel i at x = i px)."""
    from PIL import Image, ImageDraw
    im = Image.new('1', (nx, ny), 0)
    d = ImageDraw.Draw(im)
    for k, r in enumerate(rings_pts):
        d.polygon([(float(x / px), float(y / px)) for x, y in r], fill=1 if k == 0 else 0, outline=1 if k == 0 else 0)
    return np.array(im, bool).T


def corner_radii(p):
    """Tool-side corners of the T1 features, read from the STEP's own edges: every arc that turns towards the material,
    and any sharp turn that way (a corner T1 can't make)."""
    out = dict(outline_arcs=[], outline_sharp_concave=0, light_arcs=[], light_sharp_concave=0)
    for key, w, mat_left_ccw in (('outline', p['plain'], True), ('light', p['light'], False)):
        if w is None:
            continue
        pr = BP.wire_prims(w)
        if (BP.signed_area(pr) > 0) != mat_left_ccw:
            pr = [q.reversed() for q in reversed(pr)]
        for k, q in enumerate(pr):
            if q.kind == 'A' and not q.ccw:
                out[key + '_arcs'].append(round(q.radius(), 4))
            nxt = pr[(k + 1) % len(pr)]
            t0 = np.subtract(q.at(1.0), q.at(0.999))
            t1 = np.subtract(nxt.at(0.001), nxt.at(0.0))
            cr = t0[0] * t1[1] - t0[1] * t1[0]
            if cr / (np.hypot(*t0) * np.hypot(*t1) + 1e-15) < -math.sin(math.radians(1.0)):
                out[key + '_sharp_concave'] += 1
    return out


def prog_rules(path):
    """The house rules, read off the posted text."""
    import re
    bad, z_feed_max, f_max, s_max = [], 0.0, 0, 0
    lines = open(path).read().splitlines()
    pos, feed, after_m6 = [None, None, None], None, False
    for i, raw in enumerate(lines, 1):
        if '(' in raw or ')' in raw:
            if not (raw.count('(') == 1 and raw.count(')') == 1 and raw.rstrip().endswith(')')) or set(raw) & set(';[]'):
                bad.append('line %d comment rule: %s' % (i, raw[:80]))
        s = re.sub(r'\(.*?\)', '', raw).strip().upper()
        if re.search(r'T\d+M6', s):
            after_m6 = True
            continue
        m = re.search(r'S(\d+)', s)
        if m and ' M3' in ' ' + s:
            s_max = max(s_max, int(m.group(1)))
        m = re.search(r'F(\d+)', s)
        if m:
            feed = int(m.group(1))
            f_max = max(f_max, feed)
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZ])([-+]?(?:\d+\.?\d*|\.\d+))', s))
        if not w or s.startswith('G28'):
            continue
        new = [w.get('X', pos[0]), w.get('Y', pos[1]), w.get('Z', pos[2])]
        if after_m6:
            if 'Z' in w and 'X' not in w and 'Y' not in w:
                bad.append('line %d: a Z move after M6 before the first XY move: %s' % (i, raw))
            if 'X' in w or 'Y' in w:
                after_m6 = False
        if s.startswith(('G1', 'G2', 'G3')) and None not in pos and None not in new:
            dz = abs(new[2] - pos[2])
            L = math.dist(new, pos) if s.startswith('G1') else None
            if s.startswith('G1') and L > 1e-9:
                z_feed_max = max(z_feed_max, feed * dz / L)
        pos = new
    if z_feed_max > 600 + 1e-6:
        bad.append('Z feed %.0f over 600' % z_feed_max)
    if f_max > 1200 or s_max > 13000:
        bad.append('feed %d or rpm %d over the machine' % (f_max, s_max))
    return dict(z_feed_max=round(z_feed_max), feed_max=f_max, rpm_max=s_max, problems=bad)


def check(job, parts, sheet, progs, csk, do_audit):
    from scipy.ndimage import distance_transform_edt as edt
    from scipy.spatial import cKDTree
    SX, SY = sheet
    rep, bad = {}, []
    # the reading of the STEPs
    rep['features'] = {}
    for p in parts:
        f = dict(holes=[round(d, 3) for c, d in p['holes']],
                 t9_window_corner_r=[w['r_all'] for w in p['windows']] + [n['r_all'] for n in p['notches']],
                 hex_af=round(2 * p['hex']['a'], 3) if p['hex'] else None,
                 hex_corner_r=p['hex']['r_all'] if p['hex'] else None,
                 necks=[round(2 * n['nhw'], 3) for n in p['notches']],
                 countersinks=[[round(2 * k['r_face'], 3), k['depth']] for k in p['csk']],
                 L1_reading_vs_step_mm2=p.get('L1_vs_step_mm2'), t1_corners=corner_radii(p))
        rep['features'][p['name']] = f
        t9r = [r for rr in f['t9_window_corner_r'] for r in rr] + (f['hex_corner_r'] or [])
        if min(t9r) < R9 - 2e-3:
            bad.append('%s: a T9 corner R %.3f under 1.0' % (p['name'], min(t9r)))
        t1r = f['t1_corners']['outline_arcs'] + f['t1_corners']['light_arcs']
        if t1r and min(t1r) < 1.6 or f['t1_corners']['outline_sharp_concave'] or f['t1_corners']['light_sharp_concave']:
            bad.append('%s: a T1 corner under R 1.6 or sharp: %s' % (p['name'], f['t1_corners']))
        if p.get('L1_vs_step_mm2', 0) > 0.08:       # 8 corners x 0.009 mm2: the STEP's six chords per R 1.0
            bad.append('%s: the window+neck reading differs from the STEP by %.3f mm2' % (p['name'], p['L1_vs_step_mm2']))
        if p['kind'] == 'L2' and (len(p['csk']) != 2 or any(abs(k['depth'] - 1.45) > 0.01 for k in p['csk'])):
            bad.append('%s: countersinks %s' % (p['name'], p['csk']))
    # the posted text
    rep['rules'] = {k: prog_rules(v) for k, v in progs.items()}
    for k, r in rep['rules'].items():
        bad += ['%s %s' % (k, b) for b in r['problems']]
    # A then C moves are ALL's moves
    import re
    def mv(f):
        """The moves. The tool-change and end blocks differ by design, and so does the Z the first XY rapid after each
        M6 carries (C has a tool change where ALL has none), so that Z is left off."""
        out, m6 = [], False
        for s in open(f).read().splitlines():
            if re.search(r'T\d+\s*M6', s):
                m6 = True
            elif re.match(r'G[123](?!\d)', s) or (re.match(r'G0(?!\d)', s) and ('X' in s or 'Y' in s)):
                out.append(re.sub(r' Z[-\d.]+$', '', s) if m6 else s)
                m6 = False
        return out
    rep['A_plus_C_moves_equal_ALL'] = mv(progs['A']) + mv(progs['C']) == mv(progs['ALL'])
    if not rep['A_plus_C_moves_equal_ALL']:
        import difflib
        rep['A_plus_C_diff'] = list(difflib.unified_diff(mv(progs['A']) + mv(progs['C']), mv(progs['ALL']), n=1, lineterm=''))[:40]
    if not rep['A_plus_C_moves_equal_ALL']:
        bad.append('A + C moves differ from ALL IN ONE')
    # the height map of ALL IN ONE
    px = 0.05
    sim = A.Sim(SX, SY, px)
    r = sim.run(progs['ALL'])
    rep['rapids'] = dict(xy_below_Z2=r['rapid_xy_below_2'], ending_below_Z1=r['rapid_end_below_1'])
    if r['rapid_xy_below_2'] or r['rapid_end_below_1']:
        bad.append('rapids too low: %s' % rep['rapids'])
    rep['deepest'] = {('T%d' % k): v for k, v in r['deepest'].items()}
    sh = [s[2] for s in sim.shank if s[0] == 3]
    rep['T3_shank_least_mm'] = round(min(sh), 3) if sh else None
    nx, ny = sim.nx, sim.ny
    mat = np.zeros((nx, ny), bool)
    plain = np.zeros((nx, ny), bool)
    allowed = np.zeros((nx, ny))
    X, Y = np.meshgrid(np.arange(nx) * px, np.arange(ny) * px, indexing='ij')
    bnd = []
    for p in parts:
        outer = A.sample(BP.wire_prims(true_outer(p)), 0.02)
        pl = A.sample(BP.wire_prims(p['plain']), 0.02)
        inner = [A.sample(A.circle(c, d / 2), 0.02) for c, d in p['holes']]
        inner += [A.sample(rrect(w['c'], w['hw'], w['hh'], w['r']), 0.02) for w in p['windows']]
        if p['hex']:
            h = p['hex']
            inner.append(A.sample(hex_rounded(h), 0.02))
        if p['light'] is not None:
            inner.append(A.sample(BP.wire_prims(p['light']), 0.02))
        p['_rings'] = dict(outer=outer, plain=pl, inner=inner)
        m = polymask([outer] + inner, nx, ny, px)
        mat |= m
        pm = polymask([pl], nx, ny, px)
        plain |= pm
        bnd += [outer] + inner
        if p['kind'] == 'L2':
            # the deburr band, by the exact distance to the drawn outline (PIL's fill takes in the boundary pixels, so
            # the mask's own edt reads up to a pixel deep and called the deburr 0.06 too deep)
            d_in = edt(pm, sampling=px)
            near = pm & (d_in < CH + 0.25)
            d_ex = np.full(near.shape, np.inf)
            d_ex[near] = cKDTree(pl).query(np.c_[X[near], Y[near]])[0]
            band = near & (d_ex < CH + 0.1)
            allowed[band] = np.minimum(allowed[band], -(CH - d_ex[band]) - 0.06)
            for k in p['csk']:
                rr = np.hypot(X - k['c'][0], Y - k['c'][1])
                z = rr <= k['r_face'] + 0.1
                allowed[z] = np.minimum(allowed[z], -(k['r_face'] - rr[z]) - 0.06)
    d_in = edt(mat, sampling=px)
    d_out = edt(~mat, sampling=px)
    d_plain_out = edt(~plain, sampling=px)
    top = sim.top
    gouge = mat & (d_in > 0.05) & (top < np.minimum(allowed, -0.0) - 0.01)
    if gouge.any():                                   # 0.1 inside by the exact rings: PIL's fill reads a pixel deep
        gi_, gj_ = np.where(gouge)
        far = cKDTree(np.concatenate(bnd)).query(np.c_[gi_ * px, gj_ * px])[0] > 0.1
        gouge[gi_[~far], gj_[~far]] = False
    rep['gouge_pixels'] = int(gouge.sum())
    rep['gouge_worst_mm'] = round(float((np.minimum(allowed, 0) - top)[gouge].max()), 3) if gouge.any() else 0.0
    if gouge.any():
        ex = np.minimum(allowed, 0) - top
        ex[~gouge] = -1
        gi, gj = np.unravel_index(np.argmax(ex), ex.shape)
        bad.append('%d pixels of part cut deeper than drawn, worst %.3f at X%.2f Y%.2f' % (gouge.sum(), rep['gouge_worst_mm'],
                                                                                    gi * px, gj * px))
        gx, gy = np.where(gouge)
        rep['gouge_where'] = dict(x=[round(gx.min() * px, 2), round(gx.max() * px, 2)], y=[round(gy.min() * px, 2), round(gy.max() * px, 2)],
                                  depth_below_drawn=[round(float(ex[gouge].min()), 3), round(float(ex[gouge].max()), 3)],
                                  top=[round(float(top[gouge].min()), 3), round(float(top[gouge].max()), 3)])
    need = (~mat) & (d_out > 0.1) & (plain | (d_plain_out < 0.6))
    left = need & (top > -T + 1e-6)
    rep['not_through_pixels'] = int(left.sum())
    if left.any():
        ii, jj = np.where(left)
        bad.append('%d pixels in openings or round the outlines not cut through, e.g. X%.2f Y%.2f top %.3f' % (
            left.sum(), ii[0] * px, jj[0] * px, top[ii[0], jj[0]]))
    # the chamfer and countersinks as cut
    rep['L2_deburr_depth_at_edge_mm'] = None
    for p in parts:
        if p['kind'] == 'L2':
            pm = polymask([p['_rings']['plain']], nx, ny, px)
            dd = edt(pm, sampling=px)
            ring = pm & (dd > 0.04) & (dd < 0.11)
            vals = -top[ring] + dd[ring]
            rep['L2_deburr_depth_at_edge_mm'] = rep['L2_deburr_depth_at_edge_mm'] or {}
            rep['L2_deburr_depth_at_edge_mm'][p['name']] = [round(float(np.percentile(vals, 5)), 3),
                                                            round(float(np.percentile(vals, 95)), 3)]
    # path checks: flat tools never nearer a part than their radius; every wall cut all round at its radius
    bt = cKDTree(np.concatenate(bnd))
    pts = {1: [], 9: []}
    for tool, mode, P, raw in A.moves(progs['ALL']):
        if mode != 0 and tool in pts:
            c = P[P[:, 2] < 0]
            if len(c):
                pts[tool].append(c)
    rep['walls'] = {}
    z_skin, _, _ = outline_levels()
    for tool, rad in ((1, R1), (9, R9)):
        c = np.concatenate(pts[tool])
        d = bt.query(c[:, :2])[0]
        ii = np.clip(np.round(c[:, 0] / px).astype(int), 0, nx - 1)
        jj = np.clip(np.round(c[:, 1] / px).astype(int), 0, ny - 1)
        into = (d < rad - 0.005) | (mat[ii, jj] & (d > 0.1))
        rep['walls']['T%d_least_clearance_mm' % tool] = round(float((d - rad).min()), 4)
        if into.any():
            bad.append('T%d comes within its radius of a part at %d points' % (tool, into.sum()))
    t1_thru = cKDTree(np.concatenate(pts[1])[np.concatenate(pts[1])[:, 2] <= z_skin + 1e-6][:, :2])
    t1_full = np.concatenate(pts[1])
    t1_bot = cKDTree(t1_full[t1_full[:, 2] <= Z_THRU + 1e-6][:, :2])
    t9_full = np.concatenate(pts[9])
    t9_bot = cKDTree(t9_full[t9_full[:, 2] <= Z_THRU + 1e-6][:, :2])
    worst = {}
    for p in parts:
        R = p['_rings']
        want = [('outline T1', R['plain'], t1_thru, R1)]
        if p['light'] is not None:
            want.append(('lightening window T1', R['inner'][-1], t1_bot, R1))
        nh = len(p['holes'])
        want += [('holes T9', q, t9_bot, R9) for q in R['inner'][:nh]]
        want += [('windows and hex T9', q, t9_bot, R9) for q in R['inner'][nh:len(R['inner']) - (1 if p['light'] is not None else 0)]]
        if p['kind'] == 'L1':
            pt = cKDTree(R['plain'])
            notch = R['outer'][pt.query(R['outer'])[0] > 0.01]
            want.append(('L1 windows and necks T9', notch, t9_bot, R9))
        for what, q, tree, rad in want:
            e = float(np.abs(tree.query(q)[0] - rad).max())
            worst[what] = max(worst.get(what, 0.0), e)
            if e > 0.02:
                bad.append('%s %s not cut at its radius all round: worst %.3f' % (p['name'], what, e))
    rep['walls']['through_all_round_worst_mm'] = {k: round(v, 4) for k, v in worst.items()}
    # where clamps can go: corner squares CLEAR off every cut
    cut = top < -1e-6
    dc = edt(~cut, sampling=px)
    sq = {}
    for name, (cx_, cy_) in (('front-left', (0, 0)), ('front-right', (SX, 0)), ('back-left', (0, SY)), ('back-right', (SX, SY))):
        s = 0.0
        for t in np.arange(1.0, 40.0, 0.5):
            m = (np.abs(X - cx_) <= t) & (np.abs(Y - cy_) <= t)
            if (dc[m] < CLEAR).any():
                break
            s = t
        sq[name] = s
    rep['clamp_corner_squares_mm'] = sq
    rep['cut_least_to_edges_mm'] = dict(x0=round(float(X[cut].min()), 2), x1=round(float(SX - X[cut].max()), 2),
                                        y0=round(float(Y[cut].min()), 2), y1=round(float(SY - Y[cut].max()), 2))
    if min(sq.values()) < CLAMP_SQ:
        bad.append('a corner square for clamps under %.1f: %s' % (CLAMP_SQ, sq))
    # the waste: the least web between two parts' channels
    webs = []
    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
            g_ = cKDTree(a['_rings']['plain']).query(b['_rings']['plain'][::3])[0].min()
            webs.append(round(float(g_ - 2 * (2 * R1 + STOCK)), 2))
    rep['least_web_between_channels_mm'] = min(webs) if webs else None
    if rep['least_web_between_channels_mm'] is not None and rep['least_web_between_channels_mm'] < WEB_MIN:
        bad.append('the waste web between two channels is %.2f, under %.2f' % (rep['least_web_between_channels_mm'], WEB_MIN))
    # the zero-off audit
    if do_audit:
        summ, abad = A.audit([progs['ALL']], SX, SY, T)
        acc = []
        worst_sh = min([s['T3_shank_least_mm'] for s in summ if s['T3_shank_least_mm'] is not None] or [0.0])
        if worst_sh > -0.05:
            acc = [b for b in abad if b.endswith('T3 shank into metal')]
            abad = [b for b in abad if b not in acc]
        rep['zero_off_audit'] = dict(runs=summ, accepted=acc and ('Z0 touched off 0.5 low: the countersinks go 0.5 deeper '
                                                                 'and T3 shank touches the rim by %.3f at worst, as on the '
                                                                 'clamps_3mm job' % -worst_sh))
        bad += abad
    return rep, bad, sim


def true_outer(p):
    """The outline as drawn, with L1's window corners as true R arcs: the STEP draws each R 1.0 as six chords, 0.0086
    inside the arc at their middles (0.009 mm2 a corner), so a tool exactly on the arc reads as 0.009 into the chords."""
    if p['kind'] != 'L1':
        return p['outer']
    from build123d import Face
    f = Face(p['plain'])
    for n in p['notches']:
        f = f - notch_shape(n, 1.0)
    return f.outer_wire()


def hex_rounded(h):
    """The drawn hex window: flats square to X, corners R h['r'] (as T9 leaves them)."""
    a, r = h['a'], h['r']
    pr = hex_loop(dict(c=h['c'], a=a - r), 0.0)
    pts = A.sample(pr, 0.005)
    del pts
    v = [q.p0 for q in pr]                                # corners at -30, 30, 90 ... deg
    out = []
    for k, c in enumerate(v):
        t = -30 + 60 * k
        a0, a1 = math.radians(t - 30), math.radians(t + 30)
        p0 = (c[0] + r * math.cos(a0), c[1] + r * math.sin(a0))
        p1 = (c[0] + r * math.cos(a1), c[1] + r * math.sin(a1))
        if out:
            out.append(BP.Prim('L', out[-1].p1, p0))
        out.append(BP.Prim('A', p0, p1, c, True))
    out.append(BP.Prim('L', out[-1].p1, out[0].p0))
    return out


# ---------------------------------------------------------------- the picture ----------------------------------------
def picture(job, parts, sheet, sim, rep, fn):
    from PIL import Image, ImageDraw, ImageFont
    s = 7.0
    SX, SY = sheet
    img = Image.new('RGB', (int(SX * s) + 40, int(SY * s) + 110), (255, 255, 255))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15)
    fs = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 12)
    P = lambda x, y: (20 + x * s, 70 + (SY - y) * s)
    d.rectangle([P(0, SY), P(SX, 0)], fill=(232, 233, 236), outline=(90, 90, 90))
    cut = sim.top < -T + 1e-6
    ii, jj = np.where(cut[::4, ::4])
    for i, j in zip(ii, jj):
        x, y = P(i * 4 * sim.px, j * 4 * sim.px)
        d.point((x, y), fill=(150, 150, 160))
    for name, (cx_, cy_) in (('front-left', (0, 0)), ('front-right', (SX, 0)), ('back-left', (0, SY)), ('back-right', (SX, SY))):
        t = rep['clamp_corner_squares_mm'][name]
        x0, x1 = (0, t) if cx_ == 0 else (SX - t, SX)
        y0, y1 = (0, t) if cy_ == 0 else (SY - t, SY)
        d.rectangle([P(x0, y1), P(x1, y0)], fill=(250, 215, 190), outline=(200, 120, 80))
    for p in parts:
        R = p['_rings']
        d.polygon([P(*q) for q in R['outer'][::3]], fill=(185, 190, 200), outline=(40, 40, 40))
        for q in R['inner']:
            d.polygon([P(*v) for v in q[::2]], fill=(255, 255, 255), outline=(0, 0, 0))
        for k in p['csk']:
            r = k['r_face']
            d.ellipse([P(k['c'][0] - r, k['c'][1] + r), P(k['c'][0] + r, k['c'][1] - r)], outline=(0, 110, 200), width=2)
        if p['kind'] == 'L2':
            d.line([P(*q) for q in R['plain'][::3]] + [P(*R['plain'][0])], fill=(0, 110, 200), width=2)
        x0, y0, x1, y1 = p['bbox']
        cx, cy = P((x0 + x1) / 2, y1 + 2.5)
        w = d.textlength(p['name'], font=fs)
        d.text((cx - w / 2, cy - 7), p['name'], fill=(0, 0, 120), font=fs)
    d.ellipse([P(0, 0)[0] - 4, P(0, 0)[1] - 4, P(0, 0)[0] + 4, P(0, 0)[1] + 4], fill=(200, 0, 0))
    d.text((20, 10), 'arm A3 layers, %s: %g x %g x %.2f 6061, the +y face up (L2 countersinks up)' % (job, SX, SY, T),
           fill=(0, 0, 0), font=f)
    d.text((20, 32), 'X across, Y up; XY0 = red dot, front-left. Orange: clamp corners (%.0f clear of every cut, '
           'clamps under %.0f tall). Blue: L2 countersinks and the 0.3 deburr' % (CLEAR, CLAMP_MAX), fill=(80, 80, 80), font=fs)
    d.text((20, 50), 'Grey speckle: cut through. Parts as they come off the tape.', fill=(80, 80, 80), font=fs)
    img.save(fn)
    return fn


def run(job, thick, do_audit):
    set_thick(thick)
    sheet = JOBS[job][1]
    parts = layout(job, sheet)
    # the clamp corners need the cut first: build with a placeholder, measure, then rebuild the headers with the numbers
    progs, times, csk = build(job, parts, sheet, 'CORNERS_PLACEHOLDER')
    rep, bad, sim = check(job, parts, sheet, progs, csk, do_audit)
    sq = rep['clamp_corner_squares_mm']
    SX, SY = sheet
    # %g, not %.0f: the squares are measured on a 0.5 grid, and rounding 7.5 to 8 put them 2.6 off a cut (review 2)
    txt = ('front-left X0..%g Y0..%g, front-right X%g..%g Y0..%g, back-left X0..%g Y%g..%g, back-right '
           'X%g..%g Y%g..%g' % (sq['front-left'], sq['front-left'], SX - sq['front-right'], SX, sq['front-right'],
                                       sq['back-left'], SY - sq['back-left'], SY, SX - sq['back-right'], SX,
                                       SY - sq['back-right'], SY))
    for v in progs.values():
        body = open(v).read().replace('CORNERS_PLACEHOLDER', txt)
        open(v, 'w').write(body)
    pic = picture(job, parts, sheet, sim, rep, os.path.join(HERE, 'sheet_%s.png' % job))
    out = dict(job=job, blank_mm=[sheet[0], sheet[1], T], sheet_runs_as_built=[round(T - 0.15, 2), round(T + 0.10, 2)],
               parts=[dict(name=p['name'], source=p['src'], at=[round(p['x0'], 2), round(p['y0'], 2)],
                           centre=[round(v, 1) for v in p['centre']]) for p in parts],
               clamps=txt, clamp_max_height=CLAMP_MAX, programs={k: os.path.relpath(v, GIZMO) for k, v in progs.items()},
               time=times, countersink_passes={k: [[[round(a, 3), round(b, 3)] for a, b in one] for one in v] for k, v in csk.items()},
               checks=rep, problems=bad, picture=os.path.relpath(pic, GIZMO))
    json.dump(out, open(os.path.join(HERE, 'check_%s.json' % job), 'w'), indent=1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('jobs', nargs='*', help='both, right, left (default all three)')
    ap.add_argument('--thick', type=float, default=3.0)
    ap.add_argument('--no-audit', action='store_true')
    a = ap.parse_args()
    jobs = a.jobs or ['both', 'right', 'left']
    assert set(jobs) <= set(JOBS), jobs
    res = [run(j, a.thick, not a.no_audit) for j in jobs]
    for r in res:
        print(r['job'], r['time'], 'problems:', r['problems'])
    if any(r['problems'] for r in res):
        sys.exit(1)


if __name__ == '__main__':
    main()
