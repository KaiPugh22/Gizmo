"""
The wings' two side plates in 2.0 6061, for the Z1: one file, one setup, the rear face up (as the STEPs lie), both plates
in one small footprint to place anywhere on a plate (wing session, 2026-12-09 ~22:40; Kai's conventions: Y long, one
file, a sheet picture). README.md beside this file, "Side plates".

    ~/.local/share/crown-cad/bin/python -I side_plates_nc.py              # build, check, picture
    ~/.local/share/crown-cad/bin/python -I side_plates_nc.py --edge 1.5    # more room round the footprint

Each plate: 16.1 x 24.2, R 2 corners, four 3.4 through holes, two of them countersunk 90 deg, 6.3 at the top face.
Read from hardware/cad/wings/step/side_plate.step and step/left/side_plate_L.step on every build.
Order: T1 bores the eight holes; T3 cuts the four countersinks; T1 cuts the outlines LAST (each to -1.0, then 0.25
steps over both, the cuts that free them, then one finishing lap each).
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'wing_oak'))
import blades_nc as B                               # noqa: E402  settings, helix, outward, moves, inside
from blades_nc import BP, H, GIZMO, R1              # noqa: E402
import oak_prep as OP                               # noqa: E402  holes_of: holes and their countersinks from a STEP
from build123d import Axis, Location, import_step   # noqa: E402

STEP = os.path.join(GIZMO, 'hardware', 'cad', 'wings', 'step')
OUT = os.path.join(HERE, 'nc', 'side_plates')
PROG = os.path.join(OUT, 'side_plates_ONE_FILE_holes_csk_outline_T1_T3_T1.cnc')
GAP = B.GAP                                         # 9.2 outline to outline: the waste stays one piece
PAD = 2 * R1 + B.STOCK + 0.05                       # outline to the far edge of the roughing channel
EDGE = 1.0                                          # every cutter edge stays this far inside the footprint
CSK_ORBIT, CSK_TIPS, T3_TIP_R = 1.65, (0.5, 0.85, 1.15, 1.45), 0.05   # 1.65 + 0.05 + 1.45 = 3.15 at the face
F_CSK, S_CSK, T3_EDGE = 600, 12000, 1.54


def plates():
    out = []
    for side, fn in (('R', os.path.join(STEP, 'side_plate.step')), ('L', os.path.join(STEP, 'left', 'side_plate_L.step'))):
        s = import_step(fn)
        bb = s.bounding_box()
        assert abs(bb.size.Z - B.THICK) < 0.02, (fn, bb.size.Z)
        if bb.size.X > bb.size.Y:                    # long side along Y
            s = s.rotate(Axis.Z, 90)
            bb = s.bounding_box()
        s = s.moved(Location((-bb.min.X, -bb.min.Y, -bb.min.Z)))
        holes = OP.holes_of(s)
        assert len(holes) == 4 and sum(1 for h in holes if h['csk']) == 2, (fn, holes)
        assert all(abs(2 * h['r'] - 3.4) < 0.01 for h in holes)
        assert all(h['csk']['side'] == 'top' for h in holes if h['csk'])
        out.append(dict(name='%s side plate' % ('right' if side == 'R' else 'left'), solid=s,
                        size=(s.bounding_box().size.X, s.bounding_box().size.Y), holes=holes, src=os.path.relpath(fn, GIZMO)))
    return out


def layout(ps):
    """The right plate in front, the left behind it, GAP apart; the footprint just holds them and their channels."""
    w = max(p['size'][0] for p in ps)
    W = math.ceil((w + 2 * (PAD + EDGE)) * 10) / 10
    L = math.ceil((sum(p['size'][1] for p in ps) + GAP * (len(ps) - 1) + 2 * (PAD + EDGE)) * 10) / 10
    y = PAD + EDGE
    for p in ps:
        dx, dy = (W - p['size'][0]) / 2, y
        y += p['size'][1] + GAP
        s = p['solid'].moved(Location((dx, dy, 0)))
        top = s.faces().sort_by(Axis.Z)[-1]
        w_ = top.outer_wire()
        p.update(F=top, rough=B.outward(w_, R1 + B.STOCK), fin=B.outward(w_, R1),
                 outline_pts=np.array(B.W.wire_points(w_, 0.02)),
                 holes_s=[dict(x=h['x'] + dx, y=h['y'] + dy, r=h['r'], csk=h['csk']) for h in h_list(p)],
                 centre=(dx + p['size'][0] / 2, dy + p['size'][1] / 2))
    return W, L


def h_list(p):
    return p['holes']


def outlines_op(g, ps):
    order = ps
    seam = {}
    for p in order:
        rp = B.oriented(p['rough'], False, B.here(g))
        seam[p['name']] = rp
        g.comment('%s - outline roughing to %.1f, 0.5 a lap, F%d, %.2f left' % (p['name'], B.OUTLINE_ROUGH[-1], B.F_SLOT, B.STOCK))
        g.go_to(*rp[0].p0)
        g.line(z=B.Z_RAMP0, f=B.F_DOWN)
        z = B.Z_RAMP0
        for z1 in B.OUTLINE_ROUGH:
            g.path(rp, z, z1, B.F_SLOT)
            z = z1
        g.rapid(z=B.Z_TRAV)
    z = B.OUTLINE_ROUGH[-1]
    for z1 in B.OUTLINE_FREE:
        g.comment('Freeing, both - lap down to %.2f' % z1)
        for p in order:
            rp = seam[p['name']]
            g.go_to(*rp[0].p0)
            g.line(z=z, f=B.F_DOWN)
            g.path(rp, z, z1, B.F_SLOT)
            if z1 == B.OUTLINE_FREE[-1]:
                g.path(rp, z1, z1, B.F_SLOT)
            g.rapid(z=B.Z_TRAV)
        z = z1
    for p in order:
        rp = seam[p['name']]
        fp = B.oriented(p['fin'], False, rp[0].p0)
        g.comment('%s - outline finishing lap, full depth, F%d, %d rpm' % (p['name'], B.F_FIN, B.S_FIN))
        g.spindle(B.S_FIN)
        g.go_to(*rp[0].p0)
        g.line(z=B.Z_THRU, f=B.F_DOWN)
        g.line(*fp[0].p0, f=B.F_FIN)
        g.path(fp, B.Z_THRU, B.Z_THRU, B.F_FIN)
        g.rapid(z=B.Z_TRAV)
    g.spindle(B.S_CUT)


def csk_op(g, ps):
    """T3 (90 deg, 0.1 tip): down the bored hole to each tip depth (no metal in reach there), out to the orbit, one climb
    circle, back to the centre; the cone reaches 6.3 at the face on the last. As the eye back plate's countersinks."""
    for p in ps:
        for h in p['holes_s']:
            if not h['csk']:
                continue
            x, y = h['x'], h['y']
            g.comment('%s - countersink %.1f at the face, %.2f deep: T3 tips %s, orbit r %.2f, F%d'
                      % (p['name'], 2 * h['csk']['r'], h['csk']['depth'], ' '.join('%.2f' % d for d in CSK_TIPS), CSK_ORBIT, F_CSK))
            g.go_to(x, y)
            for d in CSK_TIPS:
                g.line(z=-d, f=B.F_DOWN)
                g.line(x + CSK_ORBIT, y, f=F_CSK)
                g.arc(BP.Prim('A', (x + CSK_ORBIT, y), (x + CSK_ORBIT, y), (x, y), True), -d)
                g.line(x, y)
            g.rapid(z=B.Z_TRAV)


def build(ps, W, L):
    os.makedirs(OUT, exist_ok=True)
    where = '; '.join('%s centre X%.1f Y%.1f' % (p['name'], *p['centre']) for p in ps)
    lines = ['(WING SIDE PLATES x2, 2.0 6061 - ONE FILE, ONE SETUP, REAR FACE UP - FOOTPRINT %.1f x %.1f, X x Y, LONG SIDE '
             'ALONG Y - TOOLS T1, T3, T1 again: 3 tool loads)' % (W, L),
             '(Z0 = THE TOP OF THE PLATE. XY0 = THE FOOTPRINT FRONT-LEFT CORNER: place it on any clean part of a 2.0 plate. '
             'Every cut stays %.1f inside the footprint. Tape only: clamps outside it)' % EDGE,
             '(PLATES - %s. The right plate in front, the left behind; the left is the mirror image)' % where,
             '(ORDER: T1 bores the eight 3.4 holes; T3 countersinks four, 6.3 at this face; T1 cuts the outlines LAST, which '
             'frees them onto the tape. Measure the plate: %.2f to %.2f thick)' % (B.THICK - 0.05, B.THICK + 0.05),
             '(Air blast on for the whole job, M7. README: hardware/cnc/wing_blades/README.md, Side plates)']
    for t in lines:
        assert t.count('(') == 1 and t.count(')') == 1, t
    g = BP.G()
    g.lines = lines + ['G90 G94', 'G17', 'G21']
    g.tool(1, B.S_CUT, 'T1 - Makera single-flute O-flute 3.175, aluminium: holes')
    centres = [(h['x'], h['y']) for p in ps for h in p['holes_s']]
    B.helix_op(g, [tuple(q[:2]) for q in BP.nearest_order(centres, (0.0, 0.0))], 3.4, R1, B.HELIX_PITCH, B.F_HELIX,
               'Holes - %d x 3.4 through: T1 helix r %.4f, %.2f a turn at F%d, a full turn at the bottom'
               % (len(centres), (3.4 - 2 * R1) / 2, B.HELIX_PITCH, B.F_HELIX))
    g.end_tool()
    g.tool(3, S_CSK, 'T3 - 90 deg chamfer, 1.54 of edge: countersinks')
    csk_op(g, ps)
    g.end_tool()
    g.tool(1, B.S_CUT, 'T1 - Makera single-flute O-flute 3.175, aluminium: outlines LAST')
    outlines_op(g, ps)
    g.end_tool()
    g.lines += ['G28', 'M30']
    H.write_program(PROG, g.lines, W, L)


def check(ps, W, L):
    from scipy.spatial import cKDTree
    bad, rep = [], dict(rapid_xy_below_2=0, rapid_end_below_1=0, outside_edge=0)
    bnd = [p['outline_pts'] for p in ps]
    holes = [h for p in ps for h in p['holes_s']]
    hole_pts = [np.c_[h['x'] + h['r'] * np.cos(a), h['y'] + h['r'] * np.sin(a)] for h in holes
                for a in [np.linspace(0, 2 * np.pi, 700, endpoint=False)]]
    tree = cKDTree(np.concatenate(bnd + hole_pts))
    cut = {}
    for tool, mode, pts, raw in B.moves(PROG):
        if mode == 0:
            if (np.ptp(pts[:, 0]) > 1e-6 or np.ptp(pts[:, 1]) > 1e-6) and pts[:, 2].min() < 2 - 1e-6:
                rep['rapid_xy_below_2'] += 1
                bad.append('rapid in XY below Z2: ' + raw)
            if pts[-1, 2] < 1 - 1e-6:
                rep['rapid_end_below_1'] += 1
                bad.append('rapid ends below Z1: ' + raw)
            continue
        c = pts[pts[:, 2] < 0]
        if len(c):
            cut.setdefault(tool, []).append(c)
    c1 = np.concatenate(cut[1])
    off = (c1[:, 0] - R1 < EDGE - 1e-6) | (c1[:, 0] + R1 > W - EDGE + 1e-6) | (c1[:, 1] - R1 < EDGE - 1e-6) | (c1[:, 1] + R1 > L - EDGE + 1e-6)
    rep['outside_edge'] = int(off.sum())
    if off.sum():
        bad.append('%d T1 points past the footprint edge margin' % off.sum())
    d = tree.query(c1[:, :2])[0]
    inmat = np.zeros(len(c1), bool)
    for p in ps:
        ins = B.inside(p['outline_pts'], c1[:, :2])
        for h in p['holes_s']:
            ins &= np.hypot(c1[:, 0] - h['x'], c1[:, 1] - h['y']) > h['r']
        inmat |= ins
    gouge = inmat | (d < R1 - 0.005)
    rep['T1_into_a_plate'] = int(gouge.sum())
    rep['T1_least_wall_clearance'] = round(float((d - R1).min()), 4)
    rep['T1_deepest'] = round(float(c1[:, 2].min()), 3)
    if gouge.sum() or c1[:, 2].min() < B.Z_THRU - 1e-6:
        bad.append('T1 into a plate at %d points, deepest %.3f' % (gouge.sum(), c1[:, 2].min()))
    thru = cKDTree(c1[c1[:, 2] <= B.Z_THRU + 1e-6][:, :2])
    worst = {}
    for nm, pts in [('outline', p['outline_pts']) for p in ps] + [('hole', hp) for hp in hole_pts]:
        e = float(np.abs(thru.query(pts[::5])[0] - R1).max())
        worst[nm] = max(worst.get(nm, 0.0), e)
        if e > 0.02:
            bad.append('%s not cut through all round: %.3f off R' % (nm, e))
    rep['through_all_round_worst_mm'] = {k: round(v, 4) for k, v in worst.items()}
    c3 = np.concatenate(cut.get(3, [np.zeros((0, 3))]))
    csk = [h for h in holes if h['csk']]
    if len(c3):
        r3 = np.min(np.stack([np.hypot(c3[:, 0] - h['x'], c3[:, 1] - h['y']) for h in csk]), 0)
        rep['T3_off_its_orbit'] = int((r3 > CSK_ORBIT + 1e-3).sum())
        rep['T3_deepest'] = round(float(c3[:, 2].min()), 3)
        rep['csk_at_face_dia'] = round(2 * (CSK_ORBIT + T3_TIP_R + CSK_TIPS[-1]), 3)
        if rep['T3_off_its_orbit'] or c3[:, 2].min() < -T3_EDGE or abs(rep['csk_at_face_dia'] - 2 * csk[0]['csk']['r']) > 0.02:
            bad.append('T3 off its orbit, past its edge, or the wrong countersink: %s' % rep)
    rep['offset_audit'] = ('the plate is flat and every rapid is at Z1 or higher over it, so a zero off by +-0.5 in X and Y '
                           'and -0.5 in Z leaves every rapid 0.5+ clear of metal')
    return rep, bad


def picture(ps, W, L, fn):
    from PIL import Image, ImageDraw, ImageFont
    s = 10.0
    img = Image.new('RGB', (int(W * s) + 260, int(L * s) + 80), 'white')
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 14)
    fs = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 11)
    px = lambda x, y: (40 + x * s, 50 + (L - y) * s)
    d.rectangle([px(0, L), px(W, 0)], fill=(232, 233, 236), outline=(40, 40, 40), width=2)
    for p in ps:
        d.polygon([px(*q) for q in p['outline_pts'][::3]], fill=(185, 190, 200), outline=(60, 60, 60))
        for h in p['holes_s']:
            if h['csk']:
                rr = h['csk']['r']
                d.ellipse([px(h['x'] - rr, h['y'] + rr), px(h['x'] + rr, h['y'] - rr)], fill=(150, 155, 170))
            d.ellipse([px(h['x'] - h['r'], h['y'] + h['r']), px(h['x'] + h['r'], h['y'] - h['r'])], fill='white', outline='black')
        cx, cy = px(*p['centre'])
        d.text((px(W, 0)[0] + 10, cy - 7), '<- ' + p['name'], fill=(0, 0, 120), font=fs)
    x0, y0 = px(0, 0)
    d.ellipse([x0 - 5, y0 - 5, x0 + 5, y0 + 5], fill=(210, 0, 0))
    d.text((x0 - 30, y0 + 6), 'XY0', fill=(210, 0, 0), font=fs)
    d.text((10, 10), 'Side plates: footprint %g x %g x 2.0, long side along Y, rear face up' % (W, L), fill='black', font=f)
    d.text((10, 28), 'countersinks shaded (6.3 at this face); X across, Y up', fill=(80, 80, 80), font=fs)
    img.save(fn)
    return fn


def main():
    global EDGE
    ap = argparse.ArgumentParser()
    ap.add_argument('--edge', type=float, default=EDGE, help='cutter edge to the footprint edge (default 1.0)')
    a = ap.parse_args()
    EDGE = a.edge
    B.set_thickness(2.0)
    ps = plates()
    W, L = layout(ps)
    build(ps, W, L)
    rep, bad = check(ps, W, L)
    import contextlib
    import io
    import nc_time
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        nc_time.report(PROG)
    pic = picture(ps, W, L, os.path.join(HERE, 'sheet_side_plates.png'))
    summary = dict(footprint_mm=[W, L, B.THICK], plates=[dict(name=p['name'], centre=[round(v, 2) for v in p['centre']],
                                                              source=p['src']) for p in ps],
                   program=os.path.relpath(PROG, GIZMO), time=buf.getvalue().split('\n')[0], checks=rep, problems=bad,
                   picture=os.path.relpath(pic, GIZMO))
    json.dump(summary, open(os.path.join(HERE, 'check_side_plates.json'), 'w'), indent=1)
    print(json.dumps(summary, indent=1))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
