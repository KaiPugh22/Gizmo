"""
Bench fix pages for the servo lead slots (README "Servo lead exits (2026-12-14)"), LEGO-manual style:
docs/assembly/lego_leads/NN_<part>.png and lego_leads.pdf.

    ~/.local/share/crown-cad/bin/python -I lego_leads.py

One page per part Kai may already hold (oak block, oak servo cap, PLA block; right and left): the part as made with
the new cut in red, its size measured from edges a ruler sits on, the tools, the old slot greyed; then the servo in,
the right way round, with its lead leaving at the real end and the way it runs (wings.spread_lead_stub,
swing_lead_stub). Plus one page: which way round each servo goes. Drawn from wings.py (the as-made parts are built
with SERVO_LEAD_END = 'far', which rebuilds the old slots exactly); nothing in wings.py is changed.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tools'))
import wings as W  # noqa: E402
from assembly_diagrams import Drawing, font  # noqa: E402
from mesh import triangles  # noqa: E402
from build123d import Location  # noqa: E402

OUT = os.path.join(HERE, 'docs', 'assembly', 'lego_leads')
PAGE = (2480, 3508)
INK = (28, 28, 32)
ORANGE = (245, 120, 20)
RED = (215, 40, 40)
GREY = (150, 150, 155)
BOX_FILL, BOX_EDGE = (222, 236, 250), (120, 150, 190)
OAK = (0.72, 0.52, 0.30)
PLA = (0.86, 0.84, 0.78)
SERVO_BLUE = (0.25, 0.45, 0.85)
CUT = (0.86, 0.12, 0.12)
LEAD = (0.30, 0.20, 0.12)


def tris(shape, tol=0.04):
    return triangles(shape, tol, 0.2)[0].astype(np.float64)


def mirror(t):
    t = np.array(t, float)
    t[..., 0] *= -1
    return t


# ---------------------------------------------------------------------------------------------------------------
# Geometry: each part as made (slot at the far end) and the new cut, in the part's own frame
# ---------------------------------------------------------------------------------------------------------------
def as_made(kind):
    """(part as made, new cut, servo matrix, lead path, boot ends, measurements) in the part's frame. The as-made part is
    built with SERVO_LEAD_END = 'far', which rebuilds the old slot exactly as cut."""
    keep = W.SERVO_LEAD_END, W.BLOCK_FULL
    rl = W.SERVO_LEAD['relief'][0]
    try:
        if kind in ('block', 'pla'):
            W.BLOCK_FULL = kind == 'block'
            W.SERVO_LEAD_END = 'far'
            old = W.block_part()
            W.SERVO_LEAD_END = 'shaft'
            slot = W.block_lead_slot()
            M = W.spread_servo_mat()
            p, d = W.servo_lead_point(M)
            yf = W.block_lead_face_y()
            top = W.BLOCK_TOP - 5.0
            tip = p + d * rl
            # the boot straight out, folded UP (to the front) at its tip, flat up the side face, then to the end
            # (wings.spread_lead_stub)
            path = [tip, tip + (0, -0.8, 1.2), (p[0], yf - 0.7, p[2] + 2.6), (p[0], yf - 0.7, top - 1.7),
                    (-50.6, yf - 0.7, top - 1.7), (-58.0, yf - 0.7, top - 1.7)]
            bb = (old & slot).bounding_box()
            meas = dict(x=p[0], r=W.LEAD_SLOT['w'] / 2, xface=-50.6, yf=yf, yend=W.block_lead_slot().bounding_box().max.Y,
                        roof=bb.max.Z, keep_face=W.BLOCK_TOP, keep_txt='front', back=W.BLOCK_BOSS)
        else:
            W.SERVO_LEAD_END = 'far'
            old = W.cap_servo_local()
            W.SERVO_LEAD_END = 'shaft'
            slot = W.cap_lead_slot()
            M, p, _ = W._swing_lead_local()
            d = np.array([0.0, 1.0, 0.0])
            zb = W.servo_box_local()[2] - W.CAP_GAP_Z - W.CAP_FLOOR
            yf = W.FRAME_BLOCK['y'][1]
            tip = p + d * rl
            # the boot straight out, folded DOWN at its tip, down the end face, back under the cap (wings.swing_lead_stub)
            path = [tip, tip + (0, 0.8, -1.2), (p[0], yf + 0.7, p[2] - 2.6), (p[0], yf + 0.7, zb - 0.7),
                    (p[0], yf - 6.0, zb - 0.7), (p[0], yf - 22.0, zb - 0.7)]
            bb = (old & slot).bounding_box()
            from build123d import Vector
            hz = next(z for z in np.arange(zb, -12.0, 0.1) if old.is_inside(Vector(-4.6, 0.0, z)))   # the screw
            meas = dict(x=p[0], r=W.LEAD_SLOT['w'] / 2, xface=-33.3, yf=yf, yend=W.cap_lead_slot().bounding_box().min.Y,
                        roof=bb.max.Z, keep_face=zb, keep_txt='bottom', back=zb, hole_z=hz)   # hole's mouth, below
    finally:
        W.SERVO_LEAD_END, W.BLOCK_FULL = keep
    return old, slot, M, np.array(path, float), (np.array(p, float), np.array(tip, float)), meas


def tube(path, r=0.8, n=8):
    """A closed tube along a polyline, as triangles."""
    path = np.asarray(path, float)
    out = []
    rings = []
    for i, c in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        a = np.cross(t, (0, 0, 1)) if abs(t[2]) < 0.9 else np.cross(t, (1, 0, 0))
        a /= np.linalg.norm(a)
        b = np.cross(t, a)
        rings.append([c + r * (math.cos(2 * math.pi * k / n) * a + math.sin(2 * math.pi * k / n) * b) for k in range(n)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(n):
            k1 = (k + 1) % n
            out += [(r0[k], r0[k1], r1[k1]), (r0[k], r1[k1], r1[k])]
    return np.array(out)


# ---------------------------------------------------------------------------------------------------------------
# Drawing helpers (the LEGO pages' look: lego_manual.py)
# ---------------------------------------------------------------------------------------------------------------
def arrow(d, p0, p1, w=24, hw=70, hl=70, fill=ORANGE, outline=INK):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    u = (p1 - p0) / np.linalg.norm(p1 - p0)
    n = np.array([-u[1], u[0]])
    b = p1 - u * hl
    pts = [p0 + n * w / 2, b + n * w / 2, b + n * hw / 2, p1, b - n * hw / 2, b - n * w / 2, p0 - n * w / 2]
    d.polygon([tuple(q) for q in pts], fill=fill, outline=outline)
    d.line([tuple(q) for q in pts + [pts[0]]], fill=outline, width=4)


def dim(d, a, b, text, off, f, col=RED):
    """A dimension between canvas points a and b, offset by `off` (canvas vector), with its text."""
    a, b, off = np.array(a, float), np.array(b, float), np.array(off, float)
    a2, b2 = a + off, b + off
    for p, q in ((a, a2), (b, b2)):
        d.line([tuple(p), tuple(q + off / max(np.linalg.norm(off), 1) * 15)], fill=col, width=4)
    d.line([tuple(a2), tuple(b2)], fill=col, width=6)
    u = (b2 - a2) / max(np.linalg.norm(b2 - a2), 1)
    n = np.array([-u[1], u[0]])
    for p, s in ((a2, 1), (b2, -1)):
        d.polygon([tuple(p), tuple(p + s * u * 30 + n * 12), tuple(p + s * u * 30 - n * 12)], fill=col)
    m = (a2 + b2) / 2 + off / max(np.linalg.norm(off), 1) * 70
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.rectangle([m[0] - tw / 2 - 12, m[1] - th / 2 - 14, m[0] + tw / 2 + 12, m[1] + th / 2 + 14], fill=(255, 255, 255))
    d.text((m[0] - tw / 2, m[1] - th / 2 - bb[1]), text, font=f, fill=col)


def label(d, xy, txt, f, col=INK, to=None, bg=True):
    bb = d.textbbox((0, 0), txt, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x, y = xy
    if to is not None:
        d.line([(x, y), tuple(to)], fill=col, width=5)
        d.ellipse([to[0] - 10, to[1] - 10, to[0] + 10, to[1] + 10], fill=col)
    if bg:
        d.rectangle([x - tw / 2 - 14, y - th / 2 - 16, x + tw / 2 + 14, y + th / 2 + 16], fill=(255, 255, 255), outline=col,
                    width=4)
    d.text((x - tw / 2, y - th / 2 - bb[1]), txt, font=f, fill=col)


def saw_glyph(d, x, y, s=1.0):
    d.rectangle([x, y, x + 300 * s, y + 46 * s], fill=(200, 200, 205), outline=INK, width=4)
    for k in range(15):
        xx = x + 10 * s + k * 19 * s
        d.polygon([(xx, y + 46 * s), (xx + 9 * s, y + 62 * s), (xx + 18 * s, y + 46 * s)], fill=(200, 200, 205), outline=INK)
    d.rounded_rectangle([x + 300 * s, y - 20 * s, x + 400 * s, y + 66 * s], radius=20, fill=(60, 60, 70), outline=INK, width=4)


def chisel_glyph(d, x, y, s=1.0):
    d.polygon([(x, y + 14 * s), (x + 150 * s, y), (x + 150 * s, y + 40 * s), (x, y + 26 * s)], fill=(200, 200, 205),
              outline=INK)
    d.rounded_rectangle([x + 150 * s, y - 14 * s, x + 330 * s, y + 54 * s], radius=22, fill=(150, 95, 45), outline=INK, width=4)


def file_glyph(d, x, y, s=1.0):
    d.rectangle([x, y, x + 260 * s, y + 30 * s], fill=(170, 170, 178), outline=INK, width=4)
    for k in range(20):
        xx = x + 8 * s + k * 12.5 * s
        d.line([(xx, y + 3), (xx + 8 * s, y + 27 * s)], fill=INK, width=2)
    d.rounded_rectangle([x + 260 * s, y - 14 * s, x + 380 * s, y + 44 * s], radius=20, fill=(60, 60, 70), outline=INK, width=4)


def knife_glyph(d, x, y, s=1.0):
    d.polygon([(x, y + 30 * s), (x + 110 * s, y), (x + 110 * s, y + 40 * s)], fill=(200, 200, 205), outline=INK)
    d.rounded_rectangle([x + 110 * s, y - 4 * s, x + 330 * s, y + 44 * s], radius=18, fill=(240, 200, 40), outline=INK, width=4)


def tool_box(im, d, x, y, oak):
    f = font(60, True)
    w, h = 1000, 330
    d.rounded_rectangle([x, y, x + w, y + h], radius=26, fill=BOX_FILL, outline=BOX_EDGE, width=5)
    if oak:
        saw_glyph(d, x + 40, y + 60)
        d.text((x + 500, y + 50), 'fine saw', font=f, fill=INK)
        chisel_glyph(d, x + 40, y + 210)
        d.text((x + 500, y + 200), '4-5 mm chisel', font=f, fill=INK)
    else:
        saw_glyph(d, x + 40, y + 60)
        d.text((x + 500, y + 50), 'fine saw', font=f, fill=INK)
        knife_glyph(d, x + 40, y + 210)
        d.text((x + 500, y + 200), 'knife / file', font=f, fill=INK)


def step_number(d, x, y, n):
    d.text((x, y), str(n), font=font(190, True), fill=INK)


def panel(d, box):
    d.rounded_rectangle(box, radius=30, outline=(150, 150, 160), width=5)


# ---------------------------------------------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------------------------------------------
PARTS = {
    'block': dict(title='oak block (fan servo)', oak=True, col=OAK),
    'pla': dict(title='PLA block (fan servo)', oak=False, col=PLA),
    'cap': dict(title='oak servo cap (swing servo)', oak=True, col=OAK),
}
# camera: `view` points from the camera to the part (assembly_diagrams.cam)
CUT_VIEW = {'block': ((0.35, 0.75, 0.55), (0, 0, -1)), 'pla': ((0.35, 0.75, 0.55), (0, 0, -1)),
            'cap': ((0.35, -0.75, 0.55), (0, 0, -1))}
SERVO_VIEW = {'block': ((0.45, 0.65, -0.6), (0, 0, 1)), 'pla': ((0.45, 0.65, -0.6), (0, 0, 1)),
              'cap': ((0.35, -0.8, 0.5), (0, 0, 1))}     # the cap from below: the lead runs under it


def flip_view(v, side):
    return v if side == 'R' else (-v[0], v[1], v[2])


def away(pr, a, b, centre, n):
    """A canvas offset of length n, square to a-b, pointing away from `centre`."""
    a, b = np.array(a, float), np.array(b, float)
    u = (b - a) / max(np.linalg.norm(b - a), 1e-9)
    o = np.array([-u[1], u[0]])
    if np.dot(o, (a + b) / 2 - centre) < 0:
        o = -o
    return o * n


def page(kind, side, num):
    P = PARTS[kind]
    old, slot, M, path, (p_exit, p_tip), m = as_made(kind)
    new = old - slot
    red = old & slot
    srv = W.servo_model().moved(W.loc(M))
    T = {'part': tris(new), 'cut': tris(red), 'servo': tris(srv), 'lead': tube(path, 0.9),
         'boot': tube([p_exit, p_tip], 1.9)}
    S = W.SERVO
    x, r, yf, ye = m['x'], m['r'], m['yf'], m['yend']
    k1, k2 = x - r, x + r
    edge = m['keep_face']                 # the edge the cut is measured from: front (block) or bottom (cap)
    pts = dict(shaft=(M @ np.array([S['shaft_from_end'], S['W'] / 2, S['H'] + S['bump_h'] + S['spline_h'], 1.0]))[:3],
               f0=(m['xface'], yf, edge), f1=(k1, yf, edge), f2=(k2, yf, edge), roof=(k2, yf, m['roof']),
               l0=(k2, yf, m['back']), l1=(k2, ye, m['back']), mid=(x, (yf + ye) / 2, m['back']),
               old=((-42.0, W.BOSS_TAB_EDGE_Y, -18.0) if kind != 'cap' else (-24.0, W.FRAME_BLOCK['y'][0], m['back'] + 3)),
               exit=path[0], lead_end=path[-1], lead_mid=path[-2], hole=(-4.25, 0.0, m.get('hole_z', m['back'])),
               nogo0=path[0] + np.array((0, -1.0, 0)),
               nogo1=path[0] + np.array((0, -1.5, -9.0)))
    if side == 'L':
        T = {k: mirror(v) for k, v in T.items()}
        pts = {k: np.array(v, float) * [-1, 1, 1] for k, v in pts.items()}
    pts = {k: np.array(v, float) for k, v in pts.items()}
    w_face, w_slot = abs(k1 - m['xface']), 2 * r
    depth = m['roof'] - m['back']
    keep = abs(m['keep_face'] - m['roof'])
    length = abs(yf - ye)

    im = Image.new('RGB', PAGE, 'white')
    d = ImageDraw.Draw(im)
    f_big, f_mid, f_small = font(78, True), font(64, True), font(52)
    wing = 'right wing' if side == 'R' else 'left wing'
    d.text((70, 50), '%s, %s' % (P['title'], wing), font=font(84, True), fill=INK)

    # step 1: the cut, measured from edges a ruler sits on
    b1 = (60, 190, 2420, 2010)
    panel(d, b1)
    step_number(d, 100, 210, 1)
    tool_box(im, d, 1340, 230, P['oak'])
    view, up = CUT_VIEW[kind]
    view = flip_view(view, side)
    items = [('part', T['part'], P['col']), ('cut', T['cut'], CUT)]
    D = Drawing(items, view, up, PAGE, (300, 600, 2100, 1450), ss=2)
    pim = D.image()
    msk = np.asarray(pim).min(2) < 250
    im.paste(pim, (0, 0), Image.fromarray((msk * 255).astype(np.uint8)))
    pr = D.project
    cen = pr(np.mean(T['part'].reshape(-1, 3), 0))
    a0, a1, a2 = pr(pts['f0']), pr(pts['f1']), pr(pts['f2'])
    o = away(pr, a0, a2, cen, 100)
    dim(d, a0, a1, '%.1f' % w_face, o, f_big)                       # from the end face to the cut
    dim(d, a1, a2, '%g' % w_slot, o, f_big)                         # the cut's width
    ar = pr(pts['roof'])
    o3 = away(pr, a2, ar, cen, 150) if kind != 'cap' else (a2 - a1) / np.linalg.norm(a2 - a1) * 150
    dim(d, a2, ar, '%.1f' % (keep if kind != 'cap' else depth), o3, f_big)
    l0, l1 = pr(pts['l0']), pr(pts['l1'])
    dim(d, l0, l1, '%.1f' % length, away(pr, l0, l1, cen, 150), f_big)
    po = pr(pts['old'])
    lx = min(max(po[0], 450), 820)
    label(d, (lx, 500), 'old slot: leave it', f_small, col=GREY, to=po)
    y = 1745
    if kind == 'cap':
        l1t = 'cut the red away from the bottom: %g wide, %.1f deep, out through the end' % (w_slot, depth)
        l2t = '%.1f from the end face (in line with the servo screw hole at this end);' % w_face
        l3t = '%.1f in from the face: through the wall, into the servo pocket' % length
    else:
        l1t = 'cut the red away from the back: %g wide, out through the side' % w_slot
        l2t = '%.1f from the end face (in line with the servo screw hole at this end);' % w_face
        l3t = '%.1f in from the side, into the servo pocket; leave %.1f to the front face' % (length, keep)
    d.text((120, y), l1t, font=f_mid, fill=RED)
    d.text((120, y + 95), l2t, font=f_small, fill=INK)
    d.text((120, y + 165), l3t, font=f_small, fill=INK)

    # step 2: servo in, lead out, the way it goes
    b2 = (60, 2060, 2420, 3380)
    panel(d, b2)
    step_number(d, 100, 2080, 2)
    view, up = SERVO_VIEW[kind]
    view = flip_view(view, side)
    items = [('part', T['part'], P['col']), ('servo', T['servo'], SERVO_BLUE), ('lead', T['lead'], LEAD),
             ('boot', T['boot'], (0.12, 0.12, 0.14))]
    D = Drawing(items, view, up, PAGE, (420, 2200, 2060, 2960), ss=2)
    pim = D.image()
    msk = np.asarray(pim).min(2) < 250
    im.paste(pim, (0, 0), Image.fromarray((msk * 255).astype(np.uint8)))
    pr = D.project
    if kind == 'cap':                                      # the shaft is hidden from below: its hole is not
        ps = pr(pts['hole'])
        label(d, (min(ps[0] + 450, 1900), 2330), 'servo shaft end: in line with this hole', f_small, to=ps)
    else:
        ps = pr(pts['shaft'])
        label(d, (ps[0] + (-420 if ps[0] > 1240 else 420), ps[1] - 120 if ps[1] > 2380 else ps[1] + 160), 'shaft',
              f_mid, to=ps)
    pe, pm = pr(pts['lead_end']), pr(pts['lead_mid'])
    u = (pe - pm) / np.linalg.norm(pe - pm)
    p0 = pe + u * 30
    L = 260
    for _ in range(20):                                    # keep the arrow inside the panel
        q = p0 + u * L
        if 120 < q[0] < 2360 and 2120 < q[1] < 3000:
            break
        L -= 15
    arrow(d, p0, p0 + u * max(L, 120))
    tx = p0 + u * max(L, 120) + np.array([0.0, 110.0])        # under the arrow's head
    tx[0] = min(max(tx[0], 450), 2030)
    tx[1] = min(max(tx[1], 2250), 3060)
    label(d, tuple(tx), 'cable this way', f_mid, col=INK, bg=False)
    if kind != 'cap':                                      # the way it must not go: a red crossed arrow
        n0, n1 = pr(pts['nogo0']), pr(pts['nogo1'])
        un = (n1 - n0) / np.linalg.norm(n1 - n0)
        q0, q1 = n0 + un * 40, n0 + un * 220
        arrow(d, q0, q1, w=16, hw=50, hl=50, fill=(255, 255, 255), outline=RED)
        c = (q0 + q1) / 2
        for sgn in (1, -1):
            d.line([tuple(c + (-45, -45 * sgn)), tuple(c + (45, 45 * sgn))], fill=RED, width=12)
    if kind == 'cap':
        s1 = 'bend it DOWN at the tip of its rubber boot, tape it flat under the cap, back to the hanger,'
        s2 = 'then up the hanger\'s outer face'
    else:
        s1 = 'bend it UP (to the front) right at the tip of its rubber boot, tape it flat up this side, then to the end.'
        s2 = 'Never down to the back: with the wing out, the base plate\'s edge passes 2 under it.'
    d.text((120, 3170), s1, font=f_small, fill=INK)
    d.text((120, 3245), s2, font=f_small, fill=RED if kind != 'cap' else INK)
    d.text((70, 3420), 'Wing servo leads (README "Servo lead exits (2026-12-14)")', font=font(44), fill=(110, 110, 115))
    d.text((2330, 3390), str(num), font=font(96, True), fill=INK)
    fn = os.path.join(OUT, '%02d_%s_%s.png' % (num, kind, side))
    im.save(fn)
    print(fn, flush=True)
    return fn


def which_way_page(num):
    """Both servos alone: shaft end, lead end, 'cable this way'."""
    im = Image.new('RGB', PAGE, 'white')
    d = ImageDraw.Draw(im)
    d.text((70, 50), 'Which way round each servo goes', font=font(84, True), fill=INK)
    S = W.SERVO
    srv = W.servo_model()
    zc, rl = W.SERVO_LEAD['z'], W.SERVO_LEAD['relief'][0]
    boot = [(0.0, S['W'] / 2, zc), (-rl, S['W'] / 2, zc)]
    path = [(-rl, S['W'] / 2, zc), (-rl - 5, S['W'] / 2, zc - 0.5), (-rl - 10, S['W'] / 2, zc - 1.5)]
    files = []
    for k, (title, hint, box) in enumerate((
            ('fan servo, in the block',
             'shaft on the 16T gear: the end level with the big column hole', (60, 190, 2420, 1760)),
            ('swing servo, in the servo cap',
             'shaft under the 25T gear: the end in line with the big turntable-screw hole', (60, 1810, 2420, 3380)))):
        panel(d, box)
        step_number(d, 100, box[1] + 20, k + 1)
        d.text((380, box[1] + 60), title, font=font(78, True), fill=INK)
        d.text((380, box[1] + 160), hint, font=font(56), fill=INK)
        items = [('servo', triangles(srv, 0.04, 0.2)[0].astype(float), SERVO_BLUE), ('lead', tube(path, 0.9), LEAD),
                 ('boot', tube(boot, 1.9), (0.12, 0.12, 0.14))]
        D = Drawing(items, (0.3, 0.88, -0.38), (0, 0, 1), PAGE, (640, box[1] + 330, 1840, box[3] - 160), ss=2)
        pim = D.image()
        m = np.asarray(pim).min(2) < 250
        im.paste(pim, (0, 0), Image.fromarray((m * 255).astype(np.uint8)))
        pr = D.project
        ps = pr((S['shaft_from_end'], S['W'] / 2, S['H'] + S['bump_h'] + S['spline_h']))
        label(d, (min(ps[0] + 520, 2150), ps[1] - 40), 'shaft', font(64, True), to=ps)
        pl = pr((-rl / 2, 0.5, zc + 1.9))
        label(d, (max(pl[0] - 250, 420), pl[1] - 300), 'cable: same end', font(64, True), col=RED, to=pl)
        pe, pm = pr(path[-1]), pr(path[-2])
        u = (pe - pm) / np.linalg.norm(pe - pm)
        L = 240
        for _ in range(20):                                # keep the arrow inside the panel
            q = pe + u * (40 + L)
            if box[0] + 60 < q[0] < box[2] - 60 and box[1] + 280 < q[1] < box[3] - 60:
                break
            L -= 15
        arrow(d, pe + u * 40, pe + u * (40 + max(L, 100)))
        tx = pe + u * (40 + max(L, 100)) + np.array([60, -110])
        tx[0] = min(max(tx[0], box[0] + 300), box[2] - 300)
        tx[1] = min(max(tx[1], box[1] + 300), box[3] - 60)
        label(d, tuple(tx), 'cable this way', font(60, True), bg=False)
        pf = pr((S['L'], 0.0, zc))                         # the far end's edge, seen side-on
        label(d, (min(pf[0] + 330, 2150), pf[1] + 230), 'no cable at this end', font(56), col=GREY, to=pf)
    d.text((70, 3420), 'Wing servo leads (README "Servo lead exits (2026-12-14)")', font=font(44), fill=(110, 110, 115))
    d.text((2330, 3390), str(num), font=font(96, True), fill=INK)
    fn = os.path.join(OUT, '%02d_which_way.png' % num)
    im.save(fn)
    print(fn, flush=True)
    return fn


def main():
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[1].split(',') if len(sys.argv) > 1 else None
    files = []
    jobs = [('which', None)] + [(k, s) for k in ('block', 'cap', 'pla') for s in ('R', 'L')]
    for n, (k, s) in enumerate(jobs, 1):
        if only and str(n) not in only:
            continue
        files.append(which_way_page(n) if k == 'which' else page(k, s, n))
    if not only:
        ims = [Image.open(f).convert('RGB') for f in files]
        ims[0].save(os.path.join(OUT, 'lego_leads.pdf'), save_all=True, append_images=ims[1:], resolution=300)


if __name__ == '__main__':
    main()
