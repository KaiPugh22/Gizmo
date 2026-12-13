"""
The wings' two base plates as stacks of thin 6061 (3.0 top, 2.0 middle, 2.0 bottom), for the Z1. Each layer lies flat,
its own top face up, one setup, nothing flipped. One file per blank: T2 spots the 2.2 holes, then T1 does everything else,
part by part, with the freeing laps last over all parts on the blank.
Spec: hardware/cad/wings/docs/cam-brief-2026-12-11.md, section 2. Why each choice: README.md beside this file.

    ~/.local/share/crown-cad/bin/python -I stack_nc.py                                  # every program, smallest blanks
    ~/.local/share/crown-cad/bin/python -I stack_nc.py --job tops --which both --stock 80 140 3.04 --mount 10.03
    ~/.local/share/crown-cad/bin/python -I stack_nc.py --job layers2 --which L_mid --stock 80 90 1.96
    ~/.local/share/crown-cad/bin/python -I stack_nc.py --job tops100 --stock 100 100 3.0 --mount 10.0   # both tops, 100 x 100

--stock W L T: the blank as measured (X width, Y depth, sheet thickness). --mount: the cut mount's thickness at its foot;
the top's register pocket is cut that + 0.10 wide.

Read from hardware/cad/wings/step/base_plate_{top3,mid2,bot2}.step and step/left/*_L.step on every build (never written).
The reviewed generator for the same features in the old solid plate, hardware/cnc/wing_base/base_nc.py, is imported, not
copied: its hole helix, bore, pocket and window passes, its per-move feed limit and its simulator.
"""
import argparse
import json
import math
import os
import sys

sys.dont_write_bytecode = True                     # the folders imported from are read-only
import numpy as np                                 # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cnc', 'wing_base'))
import base_nc as B                                # noqa: E402  reviewed: helix_hole, bore_op, rr_pocket, limit_feeds, run_sim
H = B.H                                            # block1/holes_nc: tool_block, end_block, write_program (travel check)

STEP = os.path.join(GIZMO, 'hardware', 'cad', 'wings', 'step')
LAYERS = {'top': ('base_plate_top3', 3.0), 'mid': ('base_plate_mid2', 2.0), 'bot': ('base_plate_bot2', 2.0)}
NAME = {'R': 'right', 'L': 'left'}
OUT = os.path.join(HERE, 'nc')
REPORT = HERE

# ---- the design (asserted against the STEPs on every build)
POCKET_D, CB_D, CB_DIA, WINDOW_R = B.POCKET_D, B.CB_D, B.CB_DIA, B.WINDOW_R      # 0.90, 2.2, 4.2, 1.65
MOUNT_CLEAR = B.MOUNT_CLEAR                                                      # pocket width = measured mount + 0.10

# ---- the cutter, the sheet and the holding
R = B.R                                            # T1 3.175 single flute
CH_EDGE = 2 * R + B.STOCK + B.CHANNEL              # outline to the channel's far cutter edge: 4.525
PAD = B.PAD                                        # 4.575: outline to the channel's far edge, + 0.05
WEB = 1.5                                          # at least this much sheet left between two parts' channels
GAP = math.ceil((2 * CH_EDGE + WEB) * 10) / 10     # outline to outline on a shared blank: 10.6
EDGE = 2.0                                         # every cutter edge this far inside the blank's left and right faces
CLAMP_BAND, CLAMP_CLEAR = 5.0, 2.0                 # clamps within 5 of the front and back edges, every cutter edge 2.0 clear
RIM = CLAMP_BAND + CLAMP_CLEAR
CORNER_SPOT = 10.0                                 # tops100: a clamp spot this square at each corner, every cutter edge 2.0 clear
CLAMP_MAX = 12.0                                   # clamps no taller than this over the sheet: the collet nut is 16.7 over
THRU_UNDER = 0.3                                   # through cuts end this far under the sheet: into the tape and the board
SKIN = 1.0                                         # the outline channel stops this far over the bed
LAST_SKIN = 0.1                                    # the freeing steps stop this far over the bed; the last lap goes through
FREE_DZ = B.FREE_DZ                                # 0.25 a freeing step (Kai: small steps only at the cut-out)
SPOT_TOP_UNDER, SPOT_2MM = 0.5, 0.6                # T2 marks: 0.5 into the counterbore floor; 0.6 deep in a 2.0 layer
SPOT_PECK = 0.3                                    # new depth a T2 peck, out between pecks: README "The reading"
# ---- the 2.2 holes: 'mark' (T2 marks, hand-drilled through the glued stack: every file before 2026-12-13) or 'bore'
# (T9, the 2.0 corn, bores each through, very light; Kai 2026-12-13: "Make sure to drill holes. Just do it conservatively
# with a corn mill"). README "2 mm offcuts, 2026-12-13". A job can ask for 'bore' (JOBS); --holes22 overrides.
HOLES22, HOLES22_ARG = 'mark', None
T9_R, T9_PITCH, F_T9, T9_LIFT, T9_Z0 = 1.0, 0.05, 60, 0.5, 0.5    # orbit r 0.1: the cam plates' 0.3 mm3/s, out every 0.5;
#                                                                     the helix starts 0.5 up: no feed into metal with Z0 0.5 low
F_SPOT, F_AIR = B.F_SPOT, B.F_AIR                  # 100, 600
S_CUT = B.S_CUT                                    # 12000


# T9 in the simulations: base_nc's Sim sweeps every flat tool at T1's radius. Here segments() remembers each move's tool
# as it is walked, and Sim.flat() takes T9's own radius for T9 moves. Nothing changes for T1 or T2, so the 'mark' files
# come out byte-identical.
_CUR_TOOL = [None]


class _Segs(list):
    def __iter__(self):
        _CUR_TOOL[0] = None
        for s_ in list.__iter__(self):
            _CUR_TOOL[0] = s_[0]
            yield s_


_segments0 = B.segments
B.segments = lambda *a, **k: _Segs(_segments0(*a, **k))


def _t9_flat(cls):
    """cls.flat with T9's radius on T9 moves (applied to LightSim, the map base_nc builds here)."""
    f0 = cls.flat
    cls.flat = lambda self, a, b, r: f0(self, a, b, T9_R if _CUR_TOOL[0] == 9 else r)


# =====================================================================================================================
# The layers, read from the STEPs
# =====================================================================================================================
def src(side, layer):
    base, _ = LAYERS[layer]
    return os.path.join(STEP, base + '.step') if side == 'R' else os.path.join(STEP, 'left', base + '_L.step')


def part(side, layer):
    """Everything the programs need from one layer's STEP, in its own frame (z 0 its underside)."""
    from build123d import import_step, Face, offset, Kind
    t_design = LAYERS[layer][1]
    s = import_step(src(side, layer))
    bb = s.bounding_box()
    assert abs(bb.min.Z) < 1e-6 and abs(bb.max.Z - t_design) < 1e-6, bb
    lv = {}
    for f in s.faces():
        n = f.normal_at()
        if abs(n.Z) > 0.99:
            lv.setdefault((round(f.center().Z, 2) + 0.0, n.Z > 0), []).append(f)
    ups = sorted(k[0] for k in lv if k[1])
    top = layer == 'top'
    want = [round(t_design - CB_D, 2), round(t_design - POCKET_D, 2), t_design] if top else [t_design]
    assert ups == want, (side, layer, sorted(lv))
    bot = lv[(0.0, False)][0]
    outline = B.wire_points(bot.outer_wire())
    holes, window = dict(h34=[], h85=[], h22=[]), None
    for w in bot.inner_wires():
        es = w.edges()
        if len(es) == 1 and es[0].geom_type.name == 'CIRCLE':
            c, r = es[0].arc_center, es[0].radius
            holes[{1.7: 'h34', 4.25: 'h85', 1.1: 'h22'}[round(r, 2)]].append((c.X, c.Y, r))
        else:
            assert window is None
            window = B.wire_points(w)
    assert (len(holes['h34']), len(holes['h85']), len(holes['h22'])) == (5, 1, 2), holes
    lo, hi = window.min(0), window.max(0)
    a, b = (hi - lo) / 2
    win = dict(c=(lo + hi) / 2, u=np.array([1.0, 0.0]) if a >= b else np.array([0.0, 1.0]), a=max(a, b), b=min(a, b),
               r=WINDOW_R)
    assert np.abs(B.rr_sdf(win, window)).max() < 0.02, 'window is not a rounded rectangle with R 1.65 corners'
    p = dict(side=side, layer=layer, name='%s %s' % (NAME[side], layer), tag='%s_%s' % (side, layer), t_design=t_design,
             outline=outline, holes=holes, win=win, cbs=[], pocket=None)
    if top:
        zc, zp = round(t_design - CB_D, 2), round(t_design - POCKET_D, 2)
        assert len(lv[(zc, True)]) == 2
        for f in lv[(zc, True)]:
            arc = [e for e in f.outer_wire().edges() if e.geom_type.name == 'CIRCLE'][0]
            assert abs(arc.radius - CB_DIA / 2) < 1e-6
            p['cbs'].append((arc.arc_center.X, arc.arc_center.Y))
        for (x, y) in p['cbs']:
            assert min(math.hypot(x - h[0], y - h[1]) for h in holes['h22']) < 1e-6
        pf = lv[(zp, True)][0]                                   # the register pocket, as base_nc.part reads it
        corners = [(e.arc_center.X, e.arc_center.Y) for e in pf.outer_wire().edges()
                   if e.geom_type.name == 'CIRCLE' and abs(e.radius - B.POCKET_R) < 1e-6]
        assert len(corners) == 2, corners
        c1, c2 = np.array(corners[0]), np.array(corners[1])
        v = (c2 - c1) / np.linalg.norm(c2 - c1)
        un = np.array([v[1], -v[0]])
        mid = (c1 + c2) / 2
        pp = B.wire_points(pf.outer_wire())
        if ((pp - mid) @ un).mean() < 0:
            un = -un
        width = np.linalg.norm(c2 - c1) + 2 * B.POCKET_R
        assert abs(width - (10.0 + MOUNT_CLEAR)) < 0.005, width
        p['pocket'] = dict(mid=mid, u=un, v=np.array([-un[1], un[0]]), u_end=-B.POCKET_R,
                           u_open=float(((pp - mid) @ un).max()), width=width)
    p['ups'] = [(z - t_design, [B.wire_points(w, 0.05) for w in [f.outer_wire()] + list(f.inner_wires())])
                for (z, up), fs in lv.items() if up for f in fs]       # program Z: the sheet's top is 0
    offs = {}
    for k, d in (('fin', R), ('r1', R + B.STOCK), ('r2', R + B.STOCK + B.CHANNEL)):
        fo = offset(Face(bot.outer_wire()), amount=d, kind=Kind.ARC).faces()[0]
        q = B.wire_points(fo.outer_wire(), 0.01)
        offs[k] = B.rdp(np.vstack([q, q[:1]]), 0.001)[:-1]
    p['offs'] = offs
    return p


def place(p, deg, off):
    """Into the blank's frame: turned by deg, then moved by off."""
    off = np.asarray(off, float)
    f = lambda q: B.rot(q, deg) + off
    fv = lambda q: B.rot(q, deg)
    q = dict(p)
    q.update(deg=deg, off=off, outline=f(p['outline']),
             holes={k: [tuple(f([h[0], h[1]])) + (h[2],) for h in hs] for k, hs in p['holes'].items()},
             cbs=[tuple(f(c)) for c in p['cbs']], win=dict(p['win'], c=f(p['win']['c']), u=fv(p['win']['u'])),
             ups=[(z, [f(w) for w in ws]) for z, ws in p['ups']], offs={k: f(v) for k, v in p['offs'].items()})
    if p['pocket']:
        pk = p['pocket']
        q['pocket'] = dict(pk, mid=f(pk['mid']), u=fv(pk['u']), v=fv(pk['v']))
    return q


def to_part(P, deg, off):
    """Blank frame back into the part's own frame."""
    return B.rot(np.asarray(P, float) - off, -deg)


def layout(columns, stock):
    """Simple rows: columns left to right, parts up each column from the front, GAP between outlines. Returns the placed
    parts, the blank and the smallest blank."""
    placed, x0, y_ends = [], EDGE + PAD, []
    for col in columns:
        rots = [B.rot(p['outline'], deg) for p, deg in col]
        colw = max(np.ptp(o[:, 0]) for o in rots)
        y = RIM + PAD
        for (p, deg), o in zip(col, rots):
            placed.append(place(p, deg, np.array([x0, y]) - o.min(0)))
            y += np.ptp(o[:, 1]) + GAP
        y_ends.append(y - GAP)
        x0 += colw + GAP
    W0 = math.ceil((x0 - GAP + PAD + EDGE) * 10 - 1e-6) / 10
    L0 = math.ceil((max(y_ends) + PAD + RIM) * 10 - 1e-6) / 10
    t_design = placed[0]['t_design']
    W, L, T = stock if stock else (W0, L0, t_design)
    assert W >= W0 - 1e-9 and L >= L0 - 1e-9, ('blank too small: needs %.1f x %.1f' % (W0, L0), W, L)
    assert W <= 200 and L <= 200, 'past the Z1 travel'
    assert abs(T - t_design) <= 0.25, ('sheet %.2f is not a %.1f sheet' % (T, t_design))
    for q in placed:
        q['blank'] = (W, L, T)
    return placed, (W, L, T), (W0, L0)


def layout_placed(spec, stock):
    """Parts placed by hand (README "Both tops on the 100 x 100 plate"): each part turned by deg, its turned outline's
    lower-left corner at rel; the group is then centred on the blank. Clamp spots at the corners, so every outline keeps
    EDGE + PAD from all four faces."""
    W, L, T = stock if stock else spec['stock']
    items = []
    for side, layer, deg, rel in spec['place']:
        p = get_part(side, layer)
        o = B.rot(p['outline'], deg)
        items.append((p, deg, np.asarray(rel, float) - o.min(0)))
    allo = np.vstack([B.rot(p['outline'], deg) + off for p, deg, off in items])
    lo, hi = allo.min(0), allo.max(0)
    shift = np.array([W / 2, L / 2]) - (lo + hi) / 2
    m = EDGE + PAD
    W0 = math.ceil((hi[0] - lo[0] + 2 * m) * 10 - 1e-6) / 10
    L0 = math.ceil((hi[1] - lo[1] + 2 * m) * 10 - 1e-6) / 10
    assert W >= W0 - 1e-9 and L >= L0 - 1e-9, ('blank too small: needs %.1f x %.1f' % (W0, L0), W, L)
    assert W <= 200 and L <= 200, 'past the Z1 travel'
    t_design = items[0][0]['t_design']
    assert abs(T - t_design) <= 0.25, ('sheet %.2f is not a %.1f sheet' % (T, t_design))
    placed = [place(p, deg, off + shift) for p, deg, off in items]
    for q in placed:
        q['blank'] = (W, L, T)
    return placed, (W, L, T), (W0, L0)


def corner_spots(W, L):
    """The clamp spots of a corner-clamped blank: CORNER_SPOT square at each corner, as (x0, y0, x1, y1)."""
    s = CORNER_SPOT
    return [(0, 0, s, s), (W - s, 0, W, s), (0, L - s, s, L), (W - s, L - s, W, L)]


# =====================================================================================================================
# Passes (base_nc's, plus the outline split so the freeing laps run last over every part)
# =====================================================================================================================
def heights(T):
    return dict(zt=0.0, z_cb=-CB_D, z_pk=-POCKET_D, z_skin=round(-T + SKIN, 4), z_last=round(-T + LAST_SKIN, 4),
                z_thru=round(-T - THRU_UNDER, 4))


def outline_paths(q):
    """base_nc.outline_op's paths: the finished-size lap starting halfway along its longest straight, the arc lead-in and
    lead-out from the channel, and the two channel loops."""
    o = q['outline']
    fp, r1, r2 = (B.orient_cw(q['offs'][k]) for k in ('fin', 'r1', 'r2'))
    seg = np.linalg.norm(np.roll(fp, -1, axis=0) - fp, axis=1)
    k = int(np.argmax(seg))
    assert seg[k] > 4 * B.LEAD_R, seg[k]
    a_, b_ = fp[k], fp[(k + 1) % len(fp)]
    S0 = (a_ + b_) / 2
    t = (b_ - a_) / np.linalg.norm(b_ - a_)
    n = np.array([-t[1], t[0]])
    assert not B.inside(o, (S0 + 0.5 * n)[None])[0] and B.inside(o, (S0 - (R + 0.5) * n)[None])[0]
    fp = np.vstack([S0, fp[k + 1:], fp[:k + 1]])
    C = S0 + B.LEAD_R * n
    th = np.linspace(0, math.pi / 2, 9)
    lead_in = np.array([C + B.LEAD_R * (-math.cos(x) * t - math.sin(x) * n) for x in th])
    lead_out = np.array([C + B.LEAD_R * (-math.cos(x) * n + math.sin(x) * t) for x in th])
    r1 = B.start_near(r1, S0 + B.STOCK * n)
    r2 = B.start_near(r2, r1[0])
    return dict(fin=fp, lead_in=lead_in, lead_out=lead_out, r1=r1, r2=r2)


def outline_rough_finish(g, q, op, h):
    """The channel (4.4 wide, 0.5 a level, to SKIN over the bed) and one finishing lap at that depth, while the skin
    holds the part (base_nc.outline_op's first two passes)."""
    zt, z_skin = h['zt'], h['z_skin']
    r1, r2, fp = op['r1'], op['r2'], op['fin']
    lv = B.levels(zt, z_skin, B.SLOT_DZ)
    g.comment('%s outline channel, 4.4 wide, %d levels of %.2f to Z%.3f, %.1f over the bed, F%d, %.2f left'
              % (q['name'], len(lv), (zt - z_skin) / len(lv), z_skin, SKIN, B.F_SLOT, B.STOCK))
    g.go_to(*r1[0])
    z = zt + 0.5
    g.line(z=z, f=F_AIR)
    for zl in lv:
        B.loop(g, r1, z, zl, B.F_SLOT)
        B.loop(g, r1, zl, zl, B.F_SLOT)
        g.line(*r2[0], f=B.F_SLOT)
        B.loop(g, r2, zl, zl, B.F_SLOT)
        g.line(*r1[0], f=B.F_SLOT)
        z = zl
    g.up()
    g.comment('%s outline finishing lap at Z%.3f, climb, F%d, %d rpm, while the skin still holds it; in and out on an arc '
              'from the channel' % (q['name'], z_skin, B.F_FIN, S_CUT))
    g.go_to(*op['lead_in'][0])
    g.line(z=zt + 0.5, f=F_AIR)
    g.line(z=z_skin, f=B.F_DOWN)
    g.poly(op['lead_in'], z_skin, z_skin, B.F_FIN)
    g.poly(B.subdiv(np.vstack([fp, fp[:1]])), z_skin, z_skin, B.F_FIN)
    g.poly(op['lead_out'], z_skin, z_skin, B.F_FIN)
    g.up()


def free_lap(g, q, op, h, z_from, z_to, last):
    """One freeing lap at the finished size: in on the arc at the skin, down its own kerf, a ramp round from z_from to z_to;
    the last one then goes round once more flat at z_to. Straight up at the end in its own kerf."""
    fp = op['fin']
    g.comment('%s freeing %s, Z%.3f to Z%.3f, F%d'
              % (q['name'], 'LAST LAP - through into the tape, the part comes free on this lap' if last else 'lap',
                 z_from, z_to, B.F_SLOT))
    g.go_to(*op['lead_in'][0])
    g.line(z=h['zt'] + 0.5, f=F_AIR)
    g.line(z=h['z_skin'], f=B.F_DOWN)
    g.poly(op['lead_in'], h['z_skin'], h['z_skin'], B.F_SLOT)
    if z_from < h['z_skin'] - 1e-9:
        g.line(z=z_from, f=B.F_DOWN)                     # straight down its own kerf, cut to z_from by the lap before
    sub = B.subdiv(np.vstack([fp, fp[:1]]))
    g.poly(sub, z_from, z_to, B.F_SLOT)
    if last:
        g.poly(sub, z_to, z_to, B.F_SLOT)
    g.up()


def spots(g, q, h):
    """T2 marks for the two 2.2, drilled by hand through the glued stack later. The top's mark is cut before the
    counterbores, 0.5 under their floor, so its cone lies inside the counterbore that T1 then cuts: README "The reading"."""
    top = q['layer'] == 'top'
    z_mark = (h['z_cb'] - SPOT_TOP_UNDER) if top else -SPOT_2MM
    pts = sorted([h_[:2] for h_ in q['holes']['h22']], key=lambda c: c[1])
    for x, y in pts:
        g.comment('%s mark for the 2.2 at Z%.3f, hand-drilled through the glued stack later' % (q['name'], z_mark))
        g.go_to(x, y)
        g.line(z=0.5, f=F_AIR)
        z = 0.0
        while z > z_mark + 1e-9:
            zn = max(z_mark, z - SPOT_PECK)
            if z < 0:
                g.line(z=z + 0.1, f=F_AIR)               # back down its own cone
            g.line(z=zn, f=F_SPOT)
            z = zn
            g.rapid(z=B.Z_NEAR)                          # out to clear the chips
        g.rapid(z=B.Z_TRAV)
    return z_mark


def bores22(g, q, h):
    """T9 bores the two 2.2 through (HOLES22 'bore'): a climb helix of orbit r 0.1, T9_PITCH a turn at F_T9, out of the
    hole every T9_LIFT to clear the chips (chip room is 0.1 a side), a full turn at the bottom."""
    hr = 1.1 - T9_R
    pts = sorted([h_[:2] for h_ in q['holes']['h22']], key=lambda c: c[1])
    for x, y in pts:
        g.comment('%s 2.2 hole through, T9 helix r %.2f, %.2f a turn at F%d, out every %.1f, Z%.3f to Z%.3f'
                  % (q['name'], hr, T9_PITCH, F_T9, T9_LIFT, T9_Z0, h['z_thru']))
        g.go_to(x + hr, y)
        g.line(z=T9_Z0, f=F_AIR)
        z, z_lift = T9_Z0, -T9_LIFT
        while z > h['z_thru'] + 1e-9:
            z = round(max(h['z_thru'], z - T9_PITCH), 4)
            g.circle(x, y, z, F_T9)
            if z <= z_lift + 1e-9 and z > h['z_thru'] + 1e-9:
                g.line(x, y, f=F_T9)                     # to the middle
                g.rapid(z=B.Z_NEAR)                      # straight up out of the hole: the chips come with it
                g.line(z=z + 0.2, f=F_AIR)
                g.line(x + hr, y, z, f=F_T9)
                z_lift -= T9_LIFT
        g.circle(x, y, h['z_thru'], F_T9)
        g.line(x, y, f=F_T9)
        g.up()


def nearest_order(items, key, here=(0.0, 0.0)):
    items, out, here = list(items), [], np.array(here, float)
    while items:
        k = int(np.argmin([np.hypot(*(np.asarray(key(it)) - here)) for it in items]))
        out.append(items.pop(k))
        here = np.asarray(key(out[-1]), float)
    return out


def build_body(parts, mount, T):
    h = heights(T)
    info = dict(ops={}, marks={})
    g = B.G()
    if HOLES22 == 'bore':
        g.tool(9, S_CUT, 'T9 - corn cob 2.0, aluminium, very light: the 2.2 holes bored through')
        for q in nearest_order(parts, lambda q: q['outline'].mean(0)):
            g.comment('PART %s' % q['name'])
            bores22(g, q, h)
            info['marks'][q['tag']] = None
    else:
        g.tool(2, S_CUT, 'T2 - 30 deg V-bit, 0.3 tip: marks for the 2.2 holes')
        for q in nearest_order(parts, lambda q: q['outline'].mean(0)):
            g.comment('PART %s' % q['name'])
            info['marks'][q['tag']] = spots(g, q, h)
    g.end_tool()
    g.tool(1, S_CUT, 'T1 - Makera single-flute O-flute 3.175 x 12, aluminium: every cut, part by part, freeing laps LAST')
    order = nearest_order(parts, lambda q: q['outline'].mean(0))
    for q in order:
        g.comment('PART %s' % q['name'])
        if q['layer'] == 'top':
            for i, (x, y) in enumerate(sorted(q['cbs'], key=lambda c: c[1])):
                B.helix_hole(g, x, y, CB_DIA, h['zt'], h['z_cb'],
                             title='%s counterbore %d of 2 for an M2 head, %.1f deep' % (q['name'], i + 1, CB_D))
        hs = nearest_order([(x, y) for x, y, r in q['holes']['h34']], lambda c: c,
                           g.pos[:2] if g.pos and g.pos[0] is not None else (0, 0))
        for i, (x, y) in enumerate(hs):
            B.helix_hole(g, x, y, 3.4, h['zt'], h['z_thru'], peck=B.PECK, title='%s 3.4 hole %d of 5' % (q['name'], i + 1))
        bx, by, br = q['holes']['h85'][0]
        g.comment('%s 8.5 bore' % q['name'])
        B.bore_op(g, bx, by, 2 * br, h['zt'], h['z_thru'])
        if q['layer'] == 'top':
            rr, u_lo, u_hi = B.pocket_rr(q, mount)
            B.rr_pocket(g, rr, u_lo, u_hi, h['zt'], h['z_pk'], '%s register pocket, %.2f wide = mount %.2f + %.2f, %.2f '
                        'deep, open through the plate edge' % (q['name'], mount + MOUNT_CLEAR, mount, MOUNT_CLEAR, POCKET_D),
                        deep_fin=False)
        wn = q['win']
        B.rr_pocket(g, dict(wn), -wn['a'], None, h['zt'], h['z_thru'], '%s servo window %.1f x %.1f, R %.2f corners, '
                    'pocketed through' % (q['name'], 2 * wn['a'], 2 * wn['b'], wn['r']), deep_fin=True)
        op = outline_paths(q)
        info['ops'][q['tag']] = op
        outline_rough_finish(g, q, op, h)
    free = B.levels(h['z_skin'], h['z_last'], FREE_DZ)
    g.comment('FREEING LAST, level by level over every part on the blank: %d laps of about %.2f to Z%.3f, then each '
              'part\'s last lap through to Z%.3f' % (len(free), (h['z_skin'] - h['z_last']) / len(free), h['z_last'],
                                                     h['z_thru']))
    z = h['z_skin']
    for zl in free:
        for q in order:
            free_lap(g, q, info['ops'][q['tag']], h, z, zl, last=False)
        z = zl
    for q in order:
        free_lap(g, q, info['ops'][q['tag']], h, z, h['z_thru'], last=True)
    g.end_tool()
    info['order'] = [q['tag'] for q in order]
    info['free_levels'] = free + [h['z_thru']]
    return ['G90 G94', 'G17', 'G21'] + g.lines + ['G28', 'M30'], info


# =====================================================================================================================
# Light height map: base_nc.Sim without the full X, Y grids (the shared blanks are big), float32 for the fine load map
# =====================================================================================================================
class LightSim(B.Sim):
    def __init__(self, W, L, T, px=0.05, margin=4.0):
        self.px, self.T, self.x0, self.y0 = px, T, -margin, -margin
        self.nx, self.ny = int((W + 2 * margin) / px) + 1, int((L + 2 * margin) / px) + 1
        xs = self.x0 + np.arange(self.nx) * px
        ys = self.y0 + np.arange(self.ny) * px
        inb = ((xs >= 0) & (xs <= W))[:, None] & ((ys >= 0) & (ys <= L))[None, :]
        self.top = np.where(inb, 0.0, -T - 5.0).astype(np.float32 if px < 0.04 else np.float64)
        self.xs, self.ys = xs, ys

    @property
    def X(self):
        return np.broadcast_to(self.xs[:, None], (self.nx, self.ny))

    @property
    def Y(self):
        return np.broadcast_to(self.ys[None, :], (self.nx, self.ny))

    def flat(self, a, b, r):
        si, sj = self.window(a, b, r)
        X, Y = self.xs[si][:, None], self.ys[sj][None, :]
        d = b[:2] - a[:2]
        L2 = float(d @ d)
        if L2 < 1e-12:
            m = (X - a[0]) ** 2 + (Y - a[1]) ** 2 <= r * r
            return si, sj, m, np.where(m, min(a[2], b[2]), np.inf)
        t0 = ((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / L2
        px_ = X - a[0] - t0 * d[0]
        py_ = Y - a[1] - t0 * d[1]
        p2 = px_ * px_ + py_ * py_
        hh = np.sqrt(np.maximum(r * r - p2, 0)) / math.sqrt(L2)
        ta, tb = np.clip(t0 - hh, 0, 1), np.clip(t0 + hh, 0, 1)
        m = (p2 <= r * r) & (t0 - hh <= 1) & (t0 + hh >= 0)
        za, zb = a[2] + (b[2] - a[2]) * ta, a[2] + (b[2] - a[2]) * tb
        return si, sj, m, np.where(m, np.minimum(za, zb), np.inf)

    def cone(self, a, b):
        z = min(a[2], b[2])
        si, sj = self.window(a, a, R)
        rr_ = np.hypot(self.xs[si][:, None] - a[0], self.ys[sj][None, :] - a[1])
        m = rr_ <= R
        return si, sj, m, np.where(m, z + np.maximum(rr_ - B.TIP_R, 0) / B.TAN15, np.inf)


B.Sim = LightSim                                   # base_nc.limit_feeds and run_sim build their maps with this
_t9_flat(LightSim)                                  # T9 moves at T9's own radius (above)


# =====================================================================================================================
# Checks
# =====================================================================================================================
def target(parts, mount, S):
    """The finished sheet's top in program Z on the grid (-inf where there is no metal), from each layer's STEP up faces,
    the top's register pocket taken as cut for this mount; and the masks of each through feature."""
    P = np.c_[S.X.ravel(), S.Y.ravel()]
    shape = (S.nx, S.ny)
    tz = np.full(shape, -np.inf)
    feats, hand, part_m, pk_cmp = {}, np.zeros(shape, bool), {}, {}
    X, Y = S.X, S.Y
    for q in parts:
        lo, hi = q['outline'].min(0) - 1, q['outline'].max(0) + 1
        box = ((P[:, 0] > lo[0]) & (P[:, 0] < hi[0]) & (P[:, 1] > lo[1]) & (P[:, 1] < hi[1]))
        idx = np.nonzero(box)[0]
        sub = P[idx]
        tq = np.full(len(idx), -np.inf)
        for z, ws in q['ups']:
            m = np.zeros(len(idx), bool)
            for w in ws:
                m ^= B.inside(w, sub)
            tq = np.where(m, np.maximum(tq, z), tq)
        pm = np.zeros(len(P), bool)
        pm[idx] = B.inside(q['outline'], sub)
        part_m[q['tag']] = pm.reshape(shape)
        if q['layer'] == 'top':                     # the pocket as cut for the measured mount (identical to the STEP's at 10.00)
            rr, u_lo, u_hi = B.pocket_rr(q, mount)
            rel = sub - rr['c']
            uu, vv = rel @ rr['u'], rel @ np.array([-rr['u'][1], rr['u'][0]])
            inpk = (uu >= u_lo) & (np.abs(vv) <= rr['b'])
            cu, cv = u_lo + B.POCKET_R, rr['b'] - B.POCKET_R
            inpk &= ~((uu < cu) & (np.abs(vv) > cv) & (np.hypot(uu - cu, np.abs(vv) - cv) > B.POCKET_R))
            solid = np.isfinite(tq)
            step_pk = solid & (np.abs(tq + POCKET_D) < 1e-6)
            cam_pk = inpk & solid & pm[idx]
            pk_cmp[q['tag']] = dict(step_pocket_cells=int(step_pk.sum()), cam_pocket_cells=int(cam_pk.sum()),
                                    xor_cells=int((step_pk ^ cam_pk).sum()))
            tq = np.where(cam_pk & (tq > -POCKET_D), -POCKET_D, tq)
            tq = np.where(step_pk & ~cam_pk, 0.0, tq)
        flat = tz.ravel()
        flat[idx] = np.maximum(flat[idx], tq)
        tz = flat.reshape(shape)
        for i, (x, y, r) in enumerate(q['holes']['h34']):
            feats['%s 3.4 hole %d' % (q['name'], i + 1)] = np.hypot(X - x, Y - y) < r
        x, y, r = q['holes']['h85'][0]
        feats['%s 8.5 bore' % q['name']] = np.hypot(X - x, Y - y) < r
        feats['%s servo window' % q['name']] = (B.rr_sdf(q['win'], P) < 0).reshape(shape)
        for i, (x, y, r) in enumerate(q['holes']['h22']):
            if HOLES22 == 'bore':                    # cut here: checked through, and for overcut and metal left
                feats['%s 2.2 hole %d' % (q['name'], i + 1)] = np.hypot(X - x, Y - y) < r
            else:
                hand |= np.hypot(X - x, Y - y) < r
    return tz, feats, hand, part_m, pk_cmp


def metal_components(S, T):
    """Connected pieces of sheet, and the labels of those that touch the blank's own edges (the frame)."""
    from scipy.ndimage import label
    lab, n = label(S.top > -T + 0.01)
    W, L = S.blank_wl
    ix = np.nonzero((S.xs >= 0) & (S.xs <= W))[0]
    iy = np.nonzero((S.ys >= 0) & (S.ys <= L))[0]
    ring = np.r_[lab[ix[[0, -1]]][:, iy].ravel(), lab[ix][:, iy[[0, -1]]].ravel()]
    return lab, n, set(np.unique(ring).tolist()) - {0}


def left_over(S, tz, W, L, T, n=3, step=0.5):
    """The biggest axis-aligned rectangles of sheet left full thickness and outside every part, on a step grid, each
    found after the ones before are taken out: what is left of the plate to reuse."""
    k = int(round(step / S.px))
    ix = np.nonzero((S.xs >= 0) & (S.xs <= W))[0]
    iy = np.nonzero((S.ys >= 0) & (S.ys <= L))[0]
    ok = (S.top > -0.01) & ~np.isfinite(tz)
    ok = ok[ix[0]:ix[-1] + 1, iy[0]:iy[-1] + 1]
    nx, ny = ok.shape[0] // k, ok.shape[1] // k
    g = ok[:nx * k, :ny * k].reshape(nx, k, ny, k).all(axis=(1, 3))
    out = []
    for _ in range(n):
        best, hgt = (0, None), np.zeros(ny, int)
        for i in range(nx):                              # largest rectangle in a histogram, row by row
            hgt = np.where(g[i], hgt + 1, 0)
            st = []
            for j in range(ny + 1):
                hj = hgt[j] if j < ny else 0
                s0 = j
                while st and st[-1][1] >= hj:
                    s0, hh = st.pop()
                    if hh * (j - s0) > best[0]:
                        best = (hh * (j - s0), (i - hh + 1, s0, i + 1, j))
                st.append((s0, hj))
        if not best[1]:
            break
        i0, j0, i1, j1 = best[1]
        g[i0:i1, j0:j1] = False
        x0, y0 = S.xs[ix[0]] + i0 * step, S.ys[iy[0]] + j0 * step
        x1, y1 = S.xs[ix[0]] + i1 * step - S.px, S.ys[iy[0]] + j1 * step - S.px     # the last sample checked, not the next
        x1 = W if x1 >= W - S.px - 1e-6 else math.floor(x1 * 10 + 1e-6) / 10          # rounded inward, the face if it is one
        y1 = L if y1 >= L - S.px - 1e-6 else math.floor(y1 * 10 + 1e-6) / 10
        out.append((math.ceil(x0 * 10 - 1e-6) / 10, math.ceil(y0 * 10 - 1e-6) / 10, x1, y1))
    return out


def held_check(parts, body, part_m, W, L, T):
    """Nothing loose before its last lap: just before each part's last lap, the part is still joined to the sheet round
    it; after the program, every part is free and nothing else is loose."""
    res = {}
    starts = [i for i, ln in enumerate(body) if 'freeing LAST LAP' in ln]
    assert len(starts) == len(parts)
    for q in parts:
        i = next(i for i in starts if body[i].startswith('(%s freeing LAST LAP' % q['name']))
        S, rep, bad = B.run_sim(dict(blank=(W, L, T)), [body[:i] + ['G28', 'M30']], detail=False)
        S.blank_wl = (W, L)
        lab, n, edge_labs = metal_components(S, T)
        c = q['outline'].mean(0)
        labs = np.unique(lab[part_m[q['tag']] & (lab > 0)])
        res[q['name']] = dict(held_before_last_lap=bool(len(labs) and set(labs.tolist()) <= edge_labs),
                              pieces_before_last_lap=n, centre=[round(float(v), 2) for v in c])
    return res


def check(parts, prog, mount, info, body, clamps=None):
    W, L, T = parts[0]['blank']
    h = heights(T)
    S, rep, bad = B.run_sim(dict(blank=(W, L, T)), [prog])
    tz, feats, hand, part_m, pk_cmp = target(parts, mount, S)
    from scipy.ndimage import binary_erosion, binary_dilation, minimum_filter, maximum_filter
    top = S.top
    solid = np.isfinite(tz)
    core = binary_erosion(solid, iterations=1)
    tz_lo = minimum_filter(np.where(solid, tz, -1e3), size=5)
    over = core & ~hand & (top < tz_lo - 0.02)
    rep['overcut_cells'] = int(over.sum())
    if over.sum():
        i, j = np.argwhere(over)[0]
        bad.append('overcut: %d cells, e.g. X%.2f Y%.2f' % (over.sum(), S.xs[i], S.ys[j]))
    core2 = binary_erosion(solid, iterations=2) & ~binary_dilation(hand, iterations=2)
    tz_hi = maximum_filter(np.where(solid, tz, -1e3), size=5)
    left = np.where(core2, top - tz_hi, 0)
    rep['uncut_cells'] = int((left > 0.02).sum())
    rep['uncut_worst'] = round(float(left.max()), 3)
    if left.max() > 0.02:
        i, j = np.unravel_index(np.argmax(left), left.shape)
        bad.append('metal left: %.3f at X%.2f Y%.2f' % (left.max(), S.xs[i], S.ys[j]))
    surf = {'sheet top': 0.0}
    if any(q['layer'] == 'top' for q in parts):
        surf.update({'register pocket floor': -POCKET_D, 'counterbore floors': -CB_D})
    for name, z in surf.items():
        m = binary_erosion(np.abs(tz - z) < 1e-6, iterations=3)
        if m.any():
            d = top[m] - z
            rep['%s_error' % name] = [round(float(d.min()), 3), round(float(d.max()), 3)]
            if abs(d).max() > 0.02:
                bad.append('%s off by %.3f' % (name, abs(d).max()))
    thr, zlim = {}, -T - 0.05
    for k, m in feats.items():
        mm = binary_erosion(m, iterations=2)
        nt = mm & (top > zlim)
        thr[k] = dict(cells=int(mm.sum()), not_through=int(nt.sum()))
        if nt.sum():
            bad.append('%s not through: %d cells' % (k, nt.sum()))
    for q in parts:
        pm = part_m[q['tag']]
        ring = binary_dilation(pm, iterations=4) & ~binary_dilation(pm, iterations=2)
        nt = ring & (top > zlim)
        thr['%s outline, all round' % q['name']] = dict(cells=int(ring.sum()), not_through=int(nt.sum()))
        if nt.sum():
            bad.append('%s outline not through: %d cells' % (q['name'], nt.sum()))
    rep['through'] = thr
    # loose pieces at the end: only the frame (touching the blank's edges) and the parts
    S.blank_wl = (W, L)
    lab, n, edge_labs = metal_components(S, T)
    loose = []
    for k in range(1, n + 1):
        if k in edge_labs:
            continue
        cells = lab == k
        own = [q['name'] for q in parts if (cells & part_m[q['tag']]).sum() > 0.9 * cells.sum()]
        if not own:
            i, j = np.argwhere(cells)[0]
            loose.append('%d cells at X%.2f Y%.2f' % (cells.sum(), S.xs[i], S.ys[j]))
    frame_pieces = len(edge_labs)
    rep['pieces_at_end'] = dict(frame=frame_pieces, parts=n - frame_pieces - len(loose), loose=loose)
    if loose or frame_pieces != 1 or n - frame_pieces != len(parts):
        bad.append('pieces at the end: %s' % rep['pieces_at_end'])
    rep['held_until_last_lap'] = held_check(parts, body, part_m, W, L, T)
    for k, v in rep['held_until_last_lap'].items():
        if not v['held_before_last_lap']:
            bad.append('%s is loose before its last lap' % k)
    # clamp bands and 2.0 round them never cut
    ys = S.ys
    if clamps == 'corners':
        xs = S.xs
        spots_ = {}
        for nm, (x0, y0, x1, y1) in zip(('front-left', 'front-right', 'back-left', 'back-right'), corner_spots(W, L)):
            mx = (xs >= max(0, x0 - CLAMP_CLEAR)) & (xs <= min(W, x1 + CLAMP_CLEAR))
            my = (ys >= max(0, y0 - CLAMP_CLEAR)) & (ys <= min(L, y1 + CLAMP_CLEAR))
            spots_[nm] = dict(spot='X %.1f..%.1f Y %.1f..%.1f' % (x0, x1, y0, y1),
                              cells_cut_within_2_of_it=int((top[np.ix_(mx, my)] < -1e-6).sum()))
        rep['clamp_spots'] = spots_
        if any(v['cells_cut_within_2_of_it'] for v in spots_.values()):
            bad.append('a cut within 2.0 of a clamp spot: %s' % spots_)
        fb = (top[np.ix_((xs >= 0) & (xs <= W), ((ys >= 0) & (ys < EDGE - 0.05)) | ((ys <= L) & (ys > L - EDGE + 0.05)))]
              < -1e-6).sum()
        rep['front_back_margins_cut_cells'] = int(fb)
        if fb:
            bad.append('a cut within %.1f of the front or back face' % EDGE)
    else:
        band = ((ys >= 0) & (ys < CLAMP_BAND + CLAMP_CLEAR)) | ((ys <= L) & (ys > L - CLAMP_BAND - CLAMP_CLEAR))
        inb = (S.xs >= 0) & (S.xs <= W)
        cut_in_band = (top[np.ix_(inb, band)] < -1e-6).sum()
        rep['clamp_bands'] = dict(front='Y 0..%.1f' % CLAMP_BAND, back='Y %.1f..%.1f' % (L - CLAMP_BAND, L),
                                  cells_cut_within_2_of_them=int(cut_in_band))
        if cut_in_band:
            bad.append('a cut within 2.0 of a clamp band: %d cells' % cut_in_band)
    if clamps == 'corners':
        rep['left_over'] = left_over(S, tz, W, L, T)
    xs = S.xs
    sidecut = (top[np.ix_(((xs >= 0) & (xs < EDGE - 0.05)) | ((xs <= W) & (xs > W - EDGE + 0.05)), (ys >= 0) & (ys <= L))] < -1e-6).sum()
    rep['side_margins_cut_cells'] = int(sidecut)
    if sidecut:
        bad.append('a cut within %.1f of the left or right face' % EDGE)
    # channels: the web left between neighbouring parts
    webs = {}
    from scipy.spatial import cKDTree
    for i, qa in enumerate(parts):
        for qb in parts[i + 1:]:
            d = cKDTree(B.dense(info['ops'][qa['tag']]['r2'], 0.02)).query(B.dense(info['ops'][qb['tag']]['r2'], 0.02))[0]
            webs['%s / %s' % (qa['name'], qb['name'])] = round(float(d.min()) - 2 * R, 3)
    rep['web_between_channels'] = webs
    for k, v in webs.items():
        if v < WEB - 1e-3:
            bad.append('web %s only %.3f' % (k, v))
    # T2 marks, or T9 bores
    marks = {}
    for tool, mode, a, b, f, s_, sec in B.segments(prog):
        if tool == 2 and mode != 0 and b[2] < 0:
            k = (round(b[0], 4), round(b[1], 4))
            marks[k] = min(marks.get(k, 0.0), b[2])
    cen = np.array([h_[:2] for q in parts for h_ in q['holes']['h22']])
    if HOLES22 == 'bore':
        t9 = np.array([p_ for tool, mode, a, b, f, s_, sec in B.segments(prog) if tool == 9 and mode != 0
                       and min(a[2], b[2]) < 0.5 for p_ in (a, b)])
        dc = np.min(np.stack([np.hypot(t9[:, 0] - x, t9[:, 1] - y) for x, y in cen]), 0)
        per = [int((np.hypot(t9[:, 0] - x, t9[:, 1] - y) < 0.2).sum()) for x, y in cen]
        rep['T9_bores'] = dict(holes=len(cen), points_per_hole=per, worst_off_centre=round(float(dc.max()), 4),
                               orbit_r=round(1.1 - T9_R, 4), deepest=round(float(t9[:, 2].min()), 4), pitch=T9_PITCH,
                               F=F_T9, lift_every=T9_LIFT, feeds=sorted({int(f) for tool, mode, a, b, f, s_, sec in
                                                                         B.segments(prog) if tool == 9 and mode != 0}))
        if marks or dc.max() > 1.1 - T9_R + 1e-3 or min(per) == 0 or t9[:, 2].min() < heights(T)['z_thru'] - 1e-6:
            bad.append('T9 bores: off a 2.2 centre, a hole missed, or too deep: %s' % rep['T9_bores'])
        if any(f > F_AIR + 1e-6 for f in rep['T9_bores']['feeds']):
            bad.append('T9 feed over F%d' % F_AIR)
    else:
        rep['T2_marks'] = [dict(at=[k[0], k[1], round(v, 4)],
                                off_centre=round(float(np.min(np.hypot(*(cen - np.array(k)).T))), 4))
                           for k, v in sorted(marks.items())]
        want = {q['tag']: info['marks'][q['tag']] for q in parts}
        if len(marks) != len(cen) or any(m['off_centre'] > 1e-3 for m in rep['T2_marks']):
            bad.append('T2 marks are not exactly on the 2.2 centres')
        rep['T2_mark_depths_wanted'] = want
    # T2 pecks: the new depth each cutting move down takes, past the deepest the mark had reached
    reach, peck_max = {}, 0.0
    for tool, mode, a, b, f, s_, sec in B.segments(prog):
        if tool == 2 and mode != 0 and b[2] < a[2] - 1e-9:
            k = (round(b[0], 4), round(b[1], 4))
            new_d = reach.get(k, 0.0) - min(b[2], reach.get(k, 0.0))
            peck_max = max(peck_max, new_d)
            reach[k] = min(reach.get(k, 0.0), b[2])
    rep['T2_peck_max'] = round(peck_max, 4)
    if peck_max > SPOT_PECK + 1e-6:
        bad.append('a T2 peck takes %.3f new depth' % peck_max)
    rep['pocket_vs_step'] = pk_cmp
    rep['T1_reach'] = dict(deepest=rep['deepest'].get('T1'), flute=B.T1_FLUTE, engaged_max=rep['engaged_T1_max'],
                           collet_nut_over_top_at_deepest=round(B.STICK + rep['deepest'].get('T1', 0), 2))
    rep['T2_reach'] = dict(deepest=rep['deepest'].get('T2'), cone=B.T2_FLUTE, engaged_max=rep['engaged_T2_max'])
    if rep['engaged_T2_max'] > B.T2_FLUTE - 0.3 or rep['engaged_T1_max'] > B.T1_FLUTE - 0.5:
        bad.append('a bit buried past its flutes')
    lm = sorted(rep.pop('load_max').items(), key=lambda kv: -kv[1][0])
    rep['loads_mm3_per_turn'] = {k[3:]: dict(worst=v[0], file_line=v[1], F=v[2], move_mm=v[3]) for k, v in lm[:12]}
    nm, n_over, n_08 = rep.pop('load_hist', [0, 0, 0])
    rep['load_moves'] = dict(cutting_moves=nm, over_limit=n_over, over_0_08=n_08, limit=B.LOAD_MAX,
                             worst=lm[0][1][0] if lm else 0)
    if n_08:
        bad.append('%d moves over 0.08 mm3 a turn' % n_08)
    za = {}
    for dx, dy in ((-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5), (0.5, 0.5), (0.5, 0.0), (0.0, 0.5)):
        _, r2, b2 = B.run_sim(dict(blank=(W, L, T)), [prog], off=(dx, dy, -0.5), detail=False)
        za['X%+.1f Y%+.1f Z-0.5' % (dx, dy)] = dict(rapid_into_metal=r2['rapid_near_metal'],
                                                     plunges=r2['plunges_into_metal'], T1_engaged=r2['engaged_T1_max'],
                                                     T2_engaged=r2['engaged_T2_max'])
        if r2['rapid_near_metal'] or r2['plunges_into_metal'] or r2['engaged_T2_max'] > B.T2_FLUTE - 0.3:
            bad.append('zero off %s: %s' % ((dx, dy), b2[:2]))
    rep['zero_off_audit'] = za
    rep['travel'] = 'holes_nc.write_program: every move within the blank (+2.5 X, +4.5 Y), Z %.2f..20' % H.Z_BOTTOM
    for k in ('t2_points', 'deepest', 'engaged_T1_max', 'engaged_T2_max'):
        rep.pop(k, None)
    return rep, bad, S, tz


# =====================================================================================================================
# The stack: every posted file's features, back in each part's own frame
# =====================================================================================================================
def posted_features(prog, parts):
    """Per part in the posted file: the 3.4 helix centres, the 8.5's last lap (centre, radius), the window lap's points
    and the finished-size outline lap's points (the freeing last lap), all in the part's own frame."""
    import re
    lines = open(prog).read().splitlines()
    by = {q['name']: q for q in parts}
    out = {q['tag']: dict(h34=[], h85=None, win=[], fin=[]) for q in parts}
    cur, sec, pos, mode = None, '', [None, None, None], 0
    for raw in lines:
        st = raw.strip()
        if st.startswith('('):
            txt = st[1:-1]
            if txt.startswith('PART '):
                cur = by[txt[5:]]
            for q in parts:
                if txt.startswith(q['name'] + ' '):
                    cur = q
            sec = txt
            continue
        s = st.upper()
        for gg in re.findall(r'\bG(\d+)', s):
            if int(gg) in (0, 1, 2, 3):
                mode = int(gg)
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZIJ])' + B.NUM, s))
        if not any(k in w for k in 'XYZ'):
            continue
        p0 = list(pos)
        for i, k in enumerate('XYZ'):
            if k in w:
                pos[i] = w[k]
        if cur is None:
            continue
        o = out[cur['tag']]
        if mode == 3 and ('I' in w or 'J' in w):
            c = to_part([[p0[0] + w.get('I', 0), p0[1] + w.get('J', 0)]], cur['deg'], cur['off'])[0]
            r = math.hypot(w.get('I', 0), w.get('J', 0))
            if ' 3.4 hole ' in sec:
                o['h34'].append((c[0], c[1], r))
            elif sec.startswith('8.5 bore'):
                o['h85'] = (c[0], c[1], r)
        elif mode == 1 and 'servo window' in sec and 'finishing lap' in sec and abs(pos[2] - p0[2]) < 1e-9 and pos[2] < -1:
            o['win'].append(to_part([pos[:2]], cur['deg'], cur['off'])[0])
        elif mode == 1 and 'freeing LAST LAP' in sec and pos[2] < -cur['blank'][2]:
            o['fin'].append(to_part([pos[:2]], cur['deg'], cur['off'])[0])
    res = {}
    for tag, o in out.items():
        cs = np.array([c[:2] for c in o['h34']])
        uniq = []
        for c in cs:                                    # one centre per hole (every turn has the same one)
            if not any(np.hypot(*(c - u)) < 0.05 for u in uniq):
                uniq.append(c)
        res[tag] = dict(h34=np.array(sorted(uniq, key=lambda c: (round(c[0], 1), round(c[1], 1)))), h85=o['h85'],
                        win=np.array(o['win']), fin=np.array(o['fin']))
    return res


def poly_dist(A, Bp):
    """Largest distance from a point of A to the closed polyline through Bp (densified to 0.005)."""
    from scipy.spatial import cKDTree
    return float(cKDTree(B.dense(np.asarray(Bp), 0.005)).query(np.asarray(A))[0].max())


def stack_proof(all_feats):
    """For each side: every instance of every layer, against each other, in the part's own frame."""
    res, bad = {}, []
    for side in ('R', 'L'):
        inst = [(k, v) for k, v in all_feats.items() if k[1].startswith(side + '_')]
        if not inst:
            continue
        ref_k, ref = inst[0]
        rs = {}
        for k, v in inst:
            d_h = float(max(np.min(np.hypot(*(ref['h34'] - c).T)) for c in v['h34'])) if len(v['h34']) == 5 else 9.0
            d_b = math.hypot(v['h85'][0] - ref['h85'][0], v['h85'][1] - ref['h85'][1])
            d_w = max(poly_dist(v['win'], ref['win']), poly_dist(ref['win'], v['win']))
            d_o = max(poly_dist(v['fin'], ref['fin']), poly_dist(ref['fin'], v['fin']))
            rs['%s in %s' % (k[1], k[0])] = dict(holes_3_4=round(d_h, 4), bore_8_5=round(d_b, 4),
                                                 bore_8_5_lap_r=round(v['h85'][2], 4), window_lap=round(d_w, 4),
                                                 outline_last_lap=round(d_o, 4))
            if max(d_h, d_b, d_w, d_o) > 0.02 or abs(v['h85'][2] - ref['h85'][2]) > 0.02:
                bad.append('stack %s: %s off %s' % (side, k, rs['%s in %s' % (k[1], k[0])]))
        res[NAME[side]] = dict(reference='%s in %s' % (ref_k[1], ref_k[0]), largest_difference_mm=rs)
    return res, bad


def step_stack_proof():
    """The same, from the STEPs themselves: the mid and bottom layers' holes, window and outline against the top's."""
    res, bad = {}, []
    for side in ('R', 'L'):
        ps = {ly: part(side, ly) for ly in LAYERS}
        t = ps['top']
        for ly in ('mid', 'bot'):
            q = ps[ly]
            dh = max(min(math.hypot(a[0] - b[0], a[1] - b[1]) for b in t['holes'][k]) for k in ('h34', 'h85', 'h22')
                     for a in q['holes'][k])
            dw = max(float(np.linalg.norm(q['win']['c'] - t['win']['c'])), abs(q['win']['a'] - t['win']['a']),
                     abs(q['win']['b'] - t['win']['b']))
            do = max(poly_dist(q['outline'], t['outline']), poly_dist(t['outline'], q['outline']))
            res['%s %s vs top' % (NAME[side], ly)] = dict(holes=round(dh, 5), window=round(dw, 5), outline=round(do, 5))
            if max(dh, dw, do) > 0.02:
                bad.append('STEP %s %s differs from its top by %.3f' % (side, ly, max(dh, dw, do)))
    return res, bad


# =====================================================================================================================
# Header, picture, run
# =====================================================================================================================
def header(job, key, parts, blank, mins, mount, info, n_files, clamps=None, minb=None):
    W, L, T = blank
    h = heights(T)
    top = parts[0]['layer'] == 'top'
    sheet = '3.0' if top else '2.0'
    names = ', '.join(q['name'] for q in parts)
    if clamps == 'corners':
        names = ', '.join('%s turned %g deg' % (q['name'], q['deg']) for q in parts)
    lay = 'long side along Y' if clamps is None else 'the parts turned anticlockwise seen from above so they interlock'
    bore = HOLES22 == 'bore'
    lines = [
        'WING BASE STACK - %s - %s on one blank of %s 6061, %.1f x %.1f x %.2f, X x Y, %s - ONE SETUP, '
        'its own top face up, nothing flipped - TOOLS %s then T1, 2 tool loads' % (key.upper(), names, sheet, W, L, T, lay,
                                                                                    'T9' if bore else 'T2'),
        'Z0 = THE SHEET TOP. XY0 = THE BLANK FRONT-LEFT CORNER. Through cuts end at Z%.3f, %.1f under the sheet, in the '
        'tape and the board, so Z0 must be good to 0.15' % (h['z_thru'], THRU_UNDER),
        'MEASURE THE SHEET FIRST: built for %.2f. If it is not within 0.03, rebuild with stack_nc.py --job %s --which %s '
        '--stock W L T' % (T, job, key),
        'HOLD: double-sided tape under the WHOLE sheet, on a flat sacrificial board, pressed down hard; clamps only on the '
        'front and back edges, Y 0 to %.0f and %.1f to %.1f, no taller than %.0f over the sheet. Every cut stays %.1f clear '
        'of those bands and %.1f inside the left and right faces' % (CLAMP_BAND, L - CLAMP_BAND, L, CLAMP_MAX,
                                                                      CLAMP_CLEAR, EDGE),
    ]
    if clamps == 'corners':
        lines[2] = ('MEASURE THE SHEET FIRST: thickness built for %.2f, X and Y built for %.1f x %.1f and at least %.1f x '
                    '%.1f. If the thickness is not within 0.03 or X or Y is not %.1f x %.1f, rebuild with stack_nc.py --job '
                    '%s --which %s --stock W L T, the parts stay centred' % (T, W, L, minb[0], minb[1], W, L, job, key))
        lines[-1] = ('HOLD: double-sided tape under the WHOLE sheet, on a flat sacrificial board, pressed down hard; clamps '
                     'only on the four CORNER SPOTS, each within %.0f of both edges, no taller than %.0f over the sheet - the '
                     'front and back bands are cut into on this plate. Every cut stays %.1f clear of the spots and %.1f '
                     'inside all four faces' % (CORNER_SPOT, CLAMP_MAX, CLAMP_CLEAR, EDGE))
    lines += [
        'ORDER: %s; then T1 part by part: %sthe five 3.4 on a helix, out every 1.0, the 8.5 '
        'pocketed, %sthe servo window pocketed through, the outline channel to %.1f over the bed and its finishing lap; '
        'then the FREEING laps LAST, level by level over every part, each part\'s last lap through to Z%.3f'
        % ('T9 bores every 2.2 hole through first, while the sheet is whole' if bore else
           'T2 marks the 2.2 holes, ' + ('0.5 under the counterbore floors, cut before the counterbores' if top else
                                          '%.1f deep' % SPOT_2MM),
           'the two 4.2 x 2.2 counterbores, ' if top else '', 'the register pocket %.2f wide x %.2f deep, ' %
           (mount + MOUNT_CLEAR, POCKET_D) if top else '', SKIN, h['z_thru']),
    ]
    if top:
        lines.append('REGISTER POCKET %.2f WIDE for a mount measured %.2f at its foot - cut the mount first and measure '
                     'it: if it is not %.2f, rebuild with --mount mm' % (mount + MOUNT_CLEAR, mount, mount))
    lines += [
        ('T9 2.2 HOLES: T9 is the 2.0 corn - helix r %.2f, %.2f a turn at F%d, 12000 rpm, out of the hole every %.1f to '
         'clear chips, about 0.3 mm3 a second - chip room is only 0.1 a side, so watch the first one: if it squeals, '
         'feed-hold and drop the feed override to 50 percent, or skip it and drill 2.2 by hand later'
         % (1.1 - T9_R, T9_PITCH, F_T9, T9_LIFT)) if bore else
        ('T2 MARKS: %.1f deep in pecks of %.1f, out between pecks - watch the first; if it squeals, feed-hold and drop '
         'the feed override to 50 percent' % (-(heights(T)['z_cb'] - SPOT_TOP_UNDER) if top else SPOT_2MM, SPOT_PECK)),
        'NO STOP: the 2.2 holes are cut here. After gluing, if an M2 binds, run a 2.2 drill through the stack by hand' if bore
        else 'NO STOP: the 2.2 holes are drilled by hand later, through the glued stack, from the top layer marks',
        'LUBRICANT: cutting fluid or WD-40 brushed on before each feature; air blast on, M7. Corners are slowed '
        'automatically: a low F on short moves is meant',
        'AFTER: before lifting, check every window, 8.5 and outline is through all round; peel the parts off the tape; '
        'deburr, gently on the window ends',
        'TIME: about %.0f min with the tool changes. Picture: hardware/cnc/wing_base_stack/sheet_%s_%s.png. README: '
        'hardware/cnc/wing_base_stack/README.md' % (mins, job, key),
    ]
    if clamps == 'corners':
        lines[-1] = ('TIME: about %.0f min with the tool changes by nc_time.py, allow %.0f; the Carvera own figure runs longer. '
                     'Picture: hardware/cnc/wing_base_stack/sheet_%s_%s.png. README: hardware/cnc/wing_base_stack/README.md'
                     % (mins, math.ceil(mins * 1.1), job, key))
    out = ['(%s)' % s for s in lines]
    for t_ in out:
        assert t_.count('(') == 1 and t_.count(')') == 1, t_
    return out


def picture(parts, blank, S, tz, fn, title, clamps=None, left=None):
    from PIL import Image, ImageDraw, ImageFont
    W, L, T = blank
    s = 5.0
    pw, ph = int((W + 8) * s), int((L + 8) * s)
    img = Image.new('RGB', (2 * pw + 60, ph + 110), 'white')
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 14)
    fs = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 11)
    ox, oy = 30, 80
    px = lambda x, y, k=0: (ox + k * (pw + 20) + (x + 4) * s, oy + (L + 4 - y) * s)
    d.rectangle([px(0, L), px(W, 0)], fill=(215, 218, 224), outline=(30, 30, 30), width=2)
    if clamps == 'corners':
        for x0, y0, x1, y1 in corner_spots(W, L):
            d.rectangle([px(x0, y1), px(x1, y0)], fill=(250, 214, 160), outline=(200, 130, 40))
            d.text((px(x0 + 0.5, y1)[0], px(x0, y1)[1] + 1), 'clamp', fill=(130, 70, 0), font=fs)
        for i, (x0, y0, x1, y1) in enumerate(left or []):
            d.rectangle([px(x0, y1), px(x1, y0)], outline=(0, 140, 60), width=2)
            d.text((px(x0 + 1, y0 + 4)[0], px(x0 + 1, y0 + 4)[1]), 'left over %.1f x %.1f' % (x1 - x0, y1 - y0),
                   fill=(0, 110, 50), font=fs)
    else:
        for y0, y1 in ((0, CLAMP_BAND), (L - CLAMP_BAND, L)):
            d.rectangle([px(0, y1), px(W, y0)], fill=(250, 214, 160), outline=(200, 130, 40))
            d.text((px(1, y1)[0], px(1, y1)[1] + 1), 'clamps here, <= %.0f tall' % CLAMP_MAX, fill=(130, 70, 0), font=fs)
    for q in parts:
        op = outline_paths(q)
        d.line([px(*c) for c in np.vstack([op['r2'], op['r2'][:1]])], fill=(150, 150, 160), width=1)
        d.polygon([px(*c) for c in q['outline'][::4]], fill=(150, 170, 205), outline=(40, 40, 60))
        wn = q['win']
        wv = np.array([-wn['u'][1], wn['u'][0]])
        d.polygon([px(*(wn['c'] + a * wn['a'] * wn['u'] + b * wn['b'] * wv)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                  fill='white', outline='black')
        for x, y, r in q['holes']['h34'] + q['holes']['h85']:
            d.ellipse([px(x - r, y + r), px(x + r, y - r)], fill='white', outline='black')
        for x, y in q['cbs']:
            d.ellipse([px(x - 2.1, y + 2.1), px(x + 2.1, y - 2.1)], fill=(90, 105, 150), outline='black')
        for x, y, r in q['holes']['h22']:
            rr_ = r if HOLES22 == 'bore' else 0.6
            d.ellipse([px(x - rr_, y + rr_), px(x + rr_, y - rr_)], fill=(220, 30, 30))
        c = q['outline'].mean(0)
        d.text(px(c[0] - 8, c[1] + 2), q['name'], fill='black', font=f)
    x0, y0 = px(0, 0)
    d.ellipse([x0 - 5, y0 - 5, x0 + 5, y0 + 5], fill=(210, 0, 0))
    d.text((x0 - 10, y0 + 8), 'XY0', fill=(210, 0, 0), font=fs)
    d.text((10, 8), title, fill='black', font=f)
    if clamps is None:
        d.text((10, 30), 'blue: parts; red dots: T2 marks for the hand-drilled 2.2; grey line: outline channel edge; '
               'orange: clamp bands. Right: the simulated result (darker = deeper; red = overcut, blue = metal left, none '
               'expected)', fill=(60, 60, 60), font=fs)
    else:                                                            # two lines, so it fits the 100 x 100 picture
        d.text((10, 30), 'blue: parts; red dots: %s; grey line: outline channel edge; '
               'orange: clamp spots, <= %.0f tall; green: the biggest uncut rectangles left'
               % ('the 2.2 holes, bored by T9' if HOLES22 == 'bore' else 'T2 marks for the hand-drilled 2.2', CLAMP_MAX),
               fill=(60, 60, 60), font=fs)
        d.text((10, 46), 'Right: the simulated result (darker = deeper; red = overcut, blue = metal left, none expected)',
               fill=(60, 60, 60), font=fs)
    top = S.top
    zz = np.clip((top + T + 0.3) / (T + 0.3), 0, 1)
    rgb = np.stack([60 + 180 * zz] * 3, -1)
    solid = np.isfinite(tz)
    from scipy.ndimage import binary_erosion, minimum_filter, maximum_filter
    over = binary_erosion(solid, iterations=1) & (top < minimum_filter(np.where(solid, tz, -1e3), size=5) - 0.02)
    lft = binary_erosion(solid, iterations=2) & (top > maximum_filter(np.where(solid, tz, -1e3), size=5) + 0.02)
    rgb[over] = (230, 20, 20)
    rgb[lft] = (20, 60, 230)
    im = Image.fromarray(np.transpose(rgb.astype(np.uint8), (1, 0, 2))[::-1])
    im = im.resize((int(S.nx * S.px * s), int(S.ny * S.px * s)))
    img.paste(im, (int(px(S.x0, S.y0 + S.ny * S.px, 1)[0]), int(px(S.x0, S.y0 + S.ny * S.px, 1)[1])))
    d.rectangle([px(0, L, 1), px(W, 0, 1)], outline=(30, 30, 30), width=1)
    img.save(fn)
    return fn


# The jobs: (job, key, number, file stem, columns of (side, layer, deg))
JOBS = {
    'tops': [
        ('both', 1, 'both_tops', [[('R', 'top', 0.0), ('L', 'top', 0.0)]]),
        ('R', 2, 'right_top_alone', [[('R', 'top', 90.0)]]),
        ('L', 3, 'left_top_alone', [[('L', 'top', 0.0)]]),
    ],
    'layers2': [
        ('all', 1, 'all_four_2mm', [[('L', 'mid', 0.0), ('L', 'bot', 0.0)], [('R', 'mid', 90.0), ('R', 'bot', 90.0)]]),
        ('R_mid', 2, 'right_mid_alone', [[('R', 'mid', 90.0)]]),
        ('R_bot', 3, 'right_bot_alone', [[('R', 'bot', 90.0)]]),
        ('L_mid', 4, 'left_mid_alone', [[('L', 'mid', 0.0)]]),
        ('L_bot', 5, 'left_bot_alone', [[('L', 'bot', 0.0)]]),
    ],
    # Kai's one 3 mm sheet is 100 x 100 (README "Both tops on the 100 x 100 plate"): placed by hand, turned to interlock
    'tops100': [
        ('both', 4, 'both_tops_on_plate100x100', dict(
            stock=(100.0, 100.0, 3.0), clamps='corners', folder='tops',
            place=[('L', 'top', 180.0, (0.0, 0.0)), ('R', 'top', 90.0, (47.0, 26.5))])),
    ],
    # The four 2.0 layers on Kai's two 100 x 100 x 2 blanks (2026-12-13, README "2 mm offcuts, 2026-12-13"): a left and a
    # right layer per blank, placed as tops100 (the outlines are the tops', check_stack.json), the 2.2 holes bored by T9
    'layers2_100': [
        ('mid', 6, 'both_mids_on_plate100x100', dict(
            stock=(100.0, 100.0, 2.0), clamps='corners', folder='layers2', holes22='bore',
            place=[('L', 'mid', 180.0, (0.0, 0.0)), ('R', 'mid', 90.0, (47.0, 26.5))])),
        ('bot', 7, 'both_bots_on_plate100x100', dict(
            stock=(100.0, 100.0, 2.0), clamps='corners', folder='layers2', holes22='bore',
            place=[('L', 'bot', 180.0, (0.0, 0.0)), ('R', 'bot', 90.0, (47.0, 26.5))])),
    ],
}
_PARTS = {}


def get_part(side, layer):
    if (side, layer) not in _PARTS:
        _PARTS[(side, layer)] = part(side, layer)
    return _PARTS[(side, layer)]


def run(job, key, stock, mount):
    global HOLES22
    _, num, stem, cols = next(j for j in JOBS[job] if j[0] == key)
    HOLES22 = HOLES22_ARG or (cols.get('holes22') if isinstance(cols, dict) else None) or 'mark'
    clamps, folder = None, job
    if isinstance(cols, dict):                                       # placed by hand, clamps at the corners
        clamps, folder = cols['clamps'], cols['folder']
        if stock is not None and tuple(stock) == tuple(cols['stock']):
            stock = None
        parts, blank, minb = layout_placed(cols, stock)
    else:
        columns = [[(get_part(sd, ly), deg) for sd, ly, deg in col] for col in cols]
        parts, blank, minb = layout(columns, stock)
    W, L, T = blank
    nominal = stock is None and abs(mount - 10.0) < 1e-9
    tag = '' if nominal else '_stock%gx%gx%.2f%s' % (W, L, T, '_mount%.2f' % mount if job.startswith('tops') else '')
    os.makedirs(os.path.join(OUT, folder), exist_ok=True)
    prog = os.path.join(OUT, folder, '%s_%d_%s_%s_T1%s.cnc' % (folder, num, stem, 'T9' if HOLES22 == 'bore' else 'T2',
                                                               tag))
    body, info = build_body(parts, mount, T)
    (body,), info['slowed'] = B.limit_feeds([body], W, L, T)       # on base_nc's 0.025 map
    px0, B.LOAD_PX = B.LOAD_PX, 0.05                                 # and again on the check's own 0.05 map, so the
    try:                                                             # tiny corner moves read the same on both
        (body,), more = B.limit_feeds([body], W, L, T)
    finally:
        B.LOAD_PX = px0
    info['slowed'] += more
    h = heights(T)
    H.Z_BOTTOM = h['z_thru'] - 0.05
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        tmp = os.path.join(td, 'p.cnc')
        open(tmp, 'w').write('\n'.join(body))
        t_moves, t_all, _ = B.times(tmp, 2)
    hd = header(job, key, parts, blank, t_all, mount, info, 1, clamps=clamps, minb=minb)
    if HOLES22 == 'bore':                        # the Carvera comment rule (2026-12-13): no ';' inside a comment
        hd = [s_.replace('; ', ', ').replace(';', ',') for s_ in hd]
        body = [s_.replace('; ', ', ').replace(';', ',') if s_.startswith('(') else s_ for s_ in body]
    H.write_program(prog, hd + body, W, L)
    rep, bad, S, tz = check(parts, prog, mount, info, body, clamps=clamps)
    pic = picture(parts, blank, S, tz, os.path.join(REPORT, 'sheet_%s_%s.png' % (job, key)),
                  '%s: %s on %g x %g x %.2f 6061 (X x Y). Z0 sheet top, XY0 front-left corner' %
                  (os.path.basename(prog), ', '.join(q['name'] for q in parts), W, L, T), clamps=clamps,
                  left=rep.get('left_over'))
    feats = posted_features(prog, parts)
    summary = dict(
        program=os.path.relpath(prog, GIZMO) if prog.startswith(GIZMO) else prog,
        parts=[dict(part=q['name'], step=os.path.relpath(src(q['side'], q['layer']), GIZMO), turned_deg=q['deg'],
                    moved=[round(float(v), 4) for v in q['off']],
                    extent_in_blank=[[round(float(v), 2) for v in q['outline'].min(0)],
                                     [round(float(v), 2) for v in q['outline'].max(0)]]) for q in parts],
        blank_mm=[W, L, T], smallest_blank_mm=list(minb), mount_measured=mount if job.startswith('tops') else None,
        z=heights(T), cut_order=info['order'], freeing_levels=info['free_levels'],
        time_min=dict(total=round(t_all, 1), moves=round(t_moves, 1),
                      note='nc_time.py at the Z1 caps, plus 1 min a tool change; the Carvera figure runs longer'),
        feeds_slowed=len(info['slowed']), method='0.05 height map of the posted file (flat T1 swept exactly per move, T2 '
        'cone) against the STEP up faces; base_nc.run_sim',
        checks=rep, problems=bad, picture=os.path.relpath(pic, GIZMO) if pic.startswith(GIZMO) else pic)
    return summary, {(os.path.basename(prog), q['tag']): feats[q['tag']] for q in parts}


def posted_reference():
    """The reviewed programs already in nc/ (nominal blanks), read back: the stack reference for tops100."""
    out = {}
    for job in ('tops', 'layers2'):
        for key, num, stem, cols in JOBS[job]:
            prog = os.path.join(HERE, 'nc', job, '%s_%d_%s_T2_T1.cnc' % (job, num, stem))
            if not os.path.exists(prog):
                continue
            parts, _, _ = layout([[(get_part(sd, ly), deg) for sd, ly, deg in col] for col in cols], None)
            ft = posted_features(prog, parts)
            out.update({(os.path.basename(prog), q['tag']): ft[q['tag']] for q in parts})
    return out


def main():
    global OUT, REPORT, HOLES22_ARG
    ap = argparse.ArgumentParser()
    ap.add_argument('--job', choices=['tops', 'layers2', 'tops100', 'layers2_100', 'all'], default='all')
    ap.add_argument('--holes22', choices=['mark', 'bore'], help='the 2.2 holes: T2 marks for a hand drill, or T9 bores '
                    'them through (default: the job\'s own; only layers2_100 bores)')
    ap.add_argument('--which', help='tops: both, R, L; layers2: all, R_mid, R_bot, L_mid, L_bot (default every one)')
    ap.add_argument('--stock', type=float, nargs=3, metavar=('W', 'L', 'T'), help='the blank as measured (one program)')
    ap.add_argument('--mount', type=float, default=10.0, help='the cut mount\'s thickness at its foot (default 10.00)')
    ap.add_argument('--out', help='write programs, checks and pictures here instead (to try a variant)')
    a = ap.parse_args()
    HOLES22_ARG = a.holes22
    if a.out:
        OUT = REPORT = os.path.abspath(a.out)
        os.makedirs(OUT, exist_ok=True)
    assert 9.7 <= a.mount <= 10.4, a.mount
    if a.job == 'tops100' and not a.which:
        a.which = 'both'                                  # its only file
    assert not a.stock or (a.job != 'all' and a.which), '--stock needs --job and --which'
    jobs = ['tops', 'layers2'] if a.job == 'all' else [a.job]
    ok, feats = True, {}
    for job in jobs:
        keys = [j[0] for j in JOBS[job]] if not a.which else [a.which]
        sums = {}
        for key in keys:
            sm, ft = run(job, key, tuple(a.stock) if a.stock else None, a.mount)
            sums[key] = sm
            feats.update(ft)
            print(json.dumps({k: sm[k] for k in ('program', 'blank_mm', 'time_min', 'problems')}))
            ok &= not sm['problems']
        if job in ('tops100', 'layers2_100'):
            sp, bad1 = stack_proof(dict(list(posted_reference().items()) + list(feats.items())))
            for sm in sums.values():
                sm['stack'] = dict(posted_programs=sp, problems=bad1, tolerance_mm=0.02,
                                   how='as check_stack.json: this file read back and compared, in each part own frame, '
                                       'with the reviewed files already in nc/')
                sm['problems'] += bad1
                ok &= not bad1
            print('stack:', 'ok' if not bad1 else bad1)
            var = (a.stock and tuple(a.stock) != JOBS[job][0][3]['stock']) or (job == 'tops100' and a.mount != 10.0)
            nm = 'check_%s%s.json' % (job, '_variant' if var else '')
            json.dump(dict(job=job, programs=sums), open(os.path.join(REPORT, nm), 'w'), indent=1, default=float)
        elif not a.which and not a.stock:
            json.dump(dict(job=job, programs=sums), open(os.path.join(REPORT, 'check_%s.json' % job), 'w'), indent=1,
                      default=float)
        else:
            json.dump(dict(job=job, programs=sums), open(os.path.join(REPORT, 'check_%s_%s%s.json' % (
                job, a.which, '_variant' if a.stock or a.mount != 10.0 else '')), 'w'), indent=1, default=float)
    if a.job == 'all' and not a.which and not a.stock:
        sp, bad1 = stack_proof(feats)
        st, bad2 = step_stack_proof()
        json.dump(dict(posted_programs=sp, steps=st, problems=bad1 + bad2, tolerance_mm=0.02,
                       how='each posted file read back: the 3.4 helix centres, the 8.5 last lap, the window finishing '
                           'lap and the outline last lap, turned and moved back into the part own frame, compared with '
                           'the first file that cuts that side; and the STEPs themselves, mid and bottom against top'),
                  open(os.path.join(REPORT, 'check_stack.json'), 'w'), indent=1)
        print('stack:', 'ok' if not bad1 + bad2 else bad1 + bad2)
        ok &= not (bad1 + bad2)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
