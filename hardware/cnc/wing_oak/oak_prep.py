"""
The wings' oak parts set up for block1's pipeline, read straight from the wing STEPs with build123d. README.md beside
this file says why each choice is what it is.

    ~/.local/share/crown-cad/bin/python -I oak_prep.py blocks      [--stock W L T]    the block, both wings
    ~/.local/share/crown-cad/bin/python -I oak_prep.py servo_caps  [--stock W L T]    the servo cap, both wings
    ~/.local/share/crown-cad/bin/python -I oak_prep.py caps        [--stock W L T]    FALLBACK, NOT NEEDED: the old 7 mm
                                                                                      oak front cap (the 5 mm 6061 cap
                                                                                      replaces it, 2026-12-11)

The fin panel job is retired (Kai's list, 2026-12-10: the hanger is aluminium). A job is one blank: both wings' copies
of one part, one behind the other along Y, each turned so its long side runs along Y and its first side is up.
--stock is the blank as measured (X across, Y long, thickness); without it the blank is the smallest that fits and the
thickness is the one assumed until Kai measures. The spare thickness is split between the two facings (top at most
0.5, the rest under the part), and a blank too thin to face both sides is refused.

Writes <job>/: parts/<name>.stl (the model T20 carves: pilots, countersinks and nut pockets filled in), real/<name>.stl
(the parts as designed), layout.json (block1's format plus the two facings) and ops.json (the holes, the bore that
breaks out of an end, the chamfer and the engravings, each its own operation).
"""
import argparse
import json
import math
import os
import struct

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
WINGS = os.path.join(GIZMO, 'hardware', 'cad', 'wings')
STEP = os.path.join(WINGS, 'step')

from build123d import Axis, Box, GeomType, Location, Vector, extrude, import_step  # noqa: E402
from OCP.BRepAdaptor import BRepAdaptor_Surface                                       # noqa: E402

R = 3.175 / 2
RING = 1.95                 # block1's one-bit slot round each part (tool centre this far out), as the eye back
EDGE = 2.0                  # wood between that slot and every face of the blank
WEB = 2.0                   # between two parts' slots
FACE_MAX = 0.5              # the top is faced at most this much; the rest of the spare thickness is faced off the bottom
FACE_MIN = 0.5              # each face of a two-sided part is faced at least this much (skill 2026-12-09: "0.5 at least");
                            # --face-min lowers it, as a named exception only (README, "Thickness")
FREE_MIN = 20.0             # a blank this much bigger than the parts need, across X or along Y: the parts go in its front-left
                            # corner and the second side is faced only round them, so clamps can sit on its free raw wood
                            # (README, "A blank with room to spare", 2026-12-12). The first side is always faced whole: after
                            # the turn it is the face the blank rests on
BOT_FACE_MARGIN = 8.0       # the second side's facing reaches this far past the parts' boxes towards the free wood
CLAMP_OFF = 12.0            # clamps on the free raw wood stand at least this far from the faced area: the collet nut is 20
                            # across (eye_back_check.NUT_R) and the facing's cutter edge runs to that area's edge
CLAMP_BELOW = 9.0           # and no higher than Z+9 there, as everywhere further out (README, "Holding and zero")
NEAR = 7.0                  # beside a blank faced all over, clamps within this of it stand lower than the faced top less 0.5:
                            # the facing's cutter edge runs 5.6 past the front and back (eye_back_nc.FACE_END), 3.7 past the sides
TOUCH_IN = 5.5              # the second side's touch-off spot: this far behind the faced area, on raw wood it never cuts

# part: the STEP it is read from, thickness, (seam: where the two sides' outlines meet, from the part's bottom, when not
# the middle: the block's, over its boss walls; README "The seam"), the stock thickness to assume until Kai measures, setups, what it is,
# and the engraving on its bottom face (README "The jobs").
PARTS = {
    'block':     dict(step='block', t=20.0, stock_t=21.5, sides=2, what='oak block', seam=15.0,
                      faces=('the FRONT face (servo pocket, arm countersinks, tab pilots) UP',
                             'the BACK (the arm pocket, the bevel, the column counterbores; the star engraving is its own file) UP'),
                      engrave=dict(json='cap_back.json', depth=0.45, face='bottom'),
                      pilots='bore'),          # 2026-12-13: every hole cut by the program (README, "Full-depth blocks")
    'cap_servo': dict(step='cap_servo', t=19.5, stock_t=20.5, sides=2, what='oak servo cap',
                      faces=('the TOP UP (the face against the base plate: servo pocket, tab recesses, pilots)',
                             'the flat UNDERSIDE UP (the ramp, the engraving)'),
                      engrave=dict(json='cap_servo.json', depth=0.35, face='bottom')),
    'cap':       dict(step='cap_oak', t=7.0, stock_t=8.0, sides=2, what='oak front cap (FALLBACK, NOT NEEDED)',
                      faces=('the TOP (the chamfered face) UP', 'the UNDERSIDE (nut pockets) UP'),
                      engrave=None),
}
JOBS = {'blocks': 'block', 'servo_caps': 'cap_servo', 'caps': 'cap'}
EXPECT = {                  # what each part must have, so a changed design stops the build instead of being half-cut
    # block, 2026-12-13 (BLOCK_FULL, 20 deep all over): the two column holes gained a 6.4 counterbore from the new back up to
    # the old back face, the countersink at its top (cbore 2); the four M3, four countersinks and two M2 pilots as before
    'block':     dict(m3=4, csk=4, m2=2, p25=0, nut=0, open_bore=0, cbore=2),
    'cap_servo': dict(m3=0, csk=0, m2=2, p25=3, nut=0, open_bore=1, cbore=0),
    'cap':       dict(m3=2, csk=0, m2=0, p25=0, nut=2, open_bore=0, cbore=0),
}
# pilots: 'spot' (a T2 centre mark, drilled by hand: the servo cap and the fallback cap, as built 2026-12-12) or 'bore'
# (bored by the program with the 0.8 corn, T4, to PILOT_BORE_MAX: the block since 2026-12-13, Kai: "make sure that the holes
# are actually in cam. Using the corn bits for wood's fine"). README, "Full-depth blocks (2026-12-13)"
PILOT_BIT, PILOT_T = 0.8, 4
PILOT_BORE_MAX = 5.0        # T4's flutes are 5.5: 0.5 of them stays over the faced surface; the M2 screw cuts its own way
                            # on past that in the oak (the design's pilot is 6.0)


def step_path(part, side):
    n = PARTS[part]['step']
    return os.path.join(STEP, '%s.step' % n) if side == 'R' else os.path.join(STEP, 'left', '%s_L.step' % n)


def oriented(part, side):
    """The part with its first side (+Z in the STEP) up, its long side along Y, its corner at the origin; and the map
    from the STEP's own (x, y, z) to that frame."""
    s = import_step(step_path(part, side))
    bb = s.bounding_box()
    turn = bb.size.X > bb.size.Y + 1e-6
    if turn:
        s = s.rotate(Axis.Z, 90)                     # (x, y) -> (-y, x)
    bb = s.bounding_box()
    off = (-bb.min.X, -bb.min.Y, -bb.min.Z)
    s = s.moved(Location(off))

    def xf(x, y, z=0.0):
        if turn:
            x, y = -y, x
        return x + off[0], y + off[1], z + off[2]
    t = s.bounding_box().size.Z
    assert abs(t - PARTS[part]['t']) < 0.02, (part, side, t)
    return s, xf


def surf(face):
    return BRepAdaptor_Surface(face.wrapped)


def holes_of(s):
    """Full vertical holes: their axis, radius, z range, and any coaxial cone (a countersink) with its wide end's z
    and radius. Partial cylinders (inside corners, the nut pockets' corners) are not holes; a big partial one that
    reaches past the part's outline is a bore breaking out of an end (open_bores)."""
    groups = {}
    for f in s.faces():
        if f.geom_type == GeomType.CYLINDER:
            c = surf(f).Cylinder()
            d = c.Axis().Direction()
            if abs(d.Z()) < 0.999:
                continue
            p = c.Axis().Location()
            key = (round(p.X(), 2), round(p.Y(), 2), round(c.Radius(), 3))
            bb = f.bounding_box()
            g = groups.setdefault(key, dict(area=0.0, z0=1e9, z1=-1e9))
            g['area'] += f.area
            g['z0'], g['z1'] = min(g['z0'], bb.min.Z), max(g['z1'], bb.max.Z)
    holes, partial = [], []
    for (x, y, r), g in groups.items():
        full = 2 * math.pi * r * (g['z1'] - g['z0'])
        if g['area'] < 0.97 * full:
            partial.append(dict(x=x, y=y, r=r, z0=g['z0'], z1=g['z1'], frac=g['area'] / full))
            continue
        holes.append(dict(x=x, y=y, r=r, z0=g['z0'], z1=g['z1'], csk=None, cbore=None))
    # a wider full cylinder on the same axis is a counterbore of the narrowest one there (the block's column holes,
    # 2026-12-13: a 6.4 from the new back up to the old back face, the countersink at its top). Its own ends are kept;
    # which end of the hole it sits at is found once the countersinks are on (below)
    for h in sorted(holes, key=lambda h: h['r']):
        if h.get('_cb_of'):
            continue
        for w in holes:
            if w is not h and not w.get('_cb_of') and w['r'] > h['r'] + 0.05 and math.hypot(w['x'] - h['x'], w['y'] - h['y']) < 0.02:
                if h['cbore'] is not None:
                    raise SystemExit('two counterbores on the hole at %.2f %.2f' % (h['x'], h['y']))
                w['_cb_of'] = True
                h['cbore'] = dict(r=w['r'], z0=w['z0'], z1=w['z1'])
    holes = [h for h in holes if not h.get('_cb_of')]
    for f in s.faces():
        if f.geom_type != GeomType.CONE:
            continue
        cn = surf(f).Cone()
        a = cn.Axis().Location()
        bb = f.bounding_box()
        h = min(holes, key=lambda h: math.hypot(h['x'] - a.X(), h['y'] - a.Y()))
        assert math.hypot(h['x'] - a.X(), h['y'] - a.Y()) < 0.02, 'a cone off every hole'
        r_wide = max(bb.max.X - bb.min.X, bb.max.Y - bb.min.Y) / 2
        if abs(bb.min.Z - h['z1']) < 0.02:           # the cone sits on the hole's top end: countersunk from the top
            h['csk'] = dict(side='top', z_face=bb.max.Z, r=r_wide, depth=bb.max.Z - bb.min.Z)
            h['z1'] = bb.max.Z
        elif abs(bb.max.Z - h['z0']) < 0.02:
            h['csk'] = dict(side='bottom', z_face=bb.min.Z, r=r_wide, depth=bb.max.Z - bb.min.Z)
            h['z0'] = bb.min.Z
        else:
            raise SystemExit('a cone not at either end of its hole at %.2f %.2f' % (h['x'], h['y']))
    for h in holes:
        cb = h['cbore']
        if cb is None:
            continue
        if abs(cb['z1'] - h['z0']) < 0.02:               # under the hole (and its countersink): opens on the bottom. The
            cb['side'] = 'bottom'                       # hole's own ends stay the hole's: it opens into the counterbore
        elif abs(cb['z0'] - h['z1']) < 0.02:
            cb['side'] = 'top'
        else:
            raise SystemExit('a counterbore not at either end of its hole at %.2f %.2f' % (h['x'], h['y']))
    return holes, partial


def open_bores(s, partial):
    """A partial cylinder 5 or more across whose circle runs past the part's outline: a round hole breaking out of an
    end (the servo cap's 8.5 at the axis, 2026-12-11). T20 can't follow it in through its mouth (narrower than the
    bit), so it is bored as a pocket from the top."""
    bb = s.bounding_box()
    out = []
    for p in partial:
        if p['r'] < 2.5:
            continue
        if (p['x'] + p['r'] > bb.max.X + 0.05 or p['x'] - p['r'] < bb.min.X - 0.05 or
                p['y'] + p['r'] > bb.max.Y + 0.05 or p['y'] - p['r'] < bb.min.Y - 0.05):
            out.append(p)
    return out


def calipers(pts):
    """(least width, its direction in deg) of a closed polygon."""
    best = None
    for a in np.arange(0, 180, 0.25):
        u = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
        w = np.ptp(pts @ u)
        if best is None or w < best[0]:
            best = (float(w), float(a))
    return best


def nuts_of(s, holes):
    """Hex nut pockets opening downward round a hole (the fallback oak cap): the down-facing flat at the pocket's end,
    its outer wire a hex with rounded corners. Returns AF, the flats' direction, the corner radius, the z range."""
    out = []
    z_bot = s.bounding_box().min.Z
    for f in s.faces():
        if f.geom_type != GeomType.PLANE or f.normal_at(f.center()).Z > -0.999:
            continue
        z = f.center().Z
        if z < z_bot + 0.05:
            continue
        w = f.outer_wire()
        if len(w.edges()) < 6:                       # a round hole's end, not a hex pocket
            continue
        pts = np.array([(v.X, v.Y) for v in (w.position_at(t) for t in np.linspace(0, 1, 720, endpoint=False))])
        cx, cy = pts.mean(0)
        h = [h for h in holes if math.hypot(h['x'] - cx, h['y'] - cy) < 0.05]
        if not h:
            continue
        af, ang = calipers(pts)
        rad = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy)
        corner = (af / 2 / math.cos(math.radians(30)) - rad.max()) / (1 / math.cos(math.radians(30)) - 1)
        out.append(dict(x=h[0]['x'], y=h[0]['y'], af=round(af, 3), flat_deg=round(ang % 60, 2), corner_r=round(corner, 2),
                        z0=z_bot, z1=z, hole=h[0]))
    return out


def tri_write(path, solids, tol=0.005):
    tris = []
    for s in solids:
        v, t = s.tessellate(tol, 0.1)
        V = np.array([(p.X, p.Y, p.Z) for p in v], float)
        tris.append(V[np.array(t)])
    T = np.concatenate(tris).astype('<f4')
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(T), dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('x', '<u2')]))
    rec['n'], rec['v'] = n, T
    with open(path, 'wb') as fh:
        fh.write(b'wing oak'.ljust(80, b' ') + struct.pack('<I', len(T)) + rec.tobytes())
    return len(T)


def zcyl(x, y, z0, z1, r):
    from build123d import Cylinder
    return Cylinder(r, z1 - z0, align=None).moved(Location((x, y, z0)))


def engraving(part, side, xf, z_face):
    """The engraving's fills in this job's frame. The jsons are drawn on the right part, seen from below/behind, with
    x mirrored ("view": canvas x = -(part x)); the left part is the right's mirror in x, and carries the mirror image
    of the right's engraving (README, "Engravings")."""
    e = PARTS[part]['engrave']
    if not e:
        return None
    d = json.load(open(os.path.join(WINGS, 'engraving', e['json'])))
    assert abs(d['checks']['deepest_mm'] - e['depth']) < 1e-6, (e, d['checks'])
    sx = -1.0 if side == 'R' else 1.0               # undo the view's mirror on the right; the left is mirrored again
    polys = []
    for P in d['fills']:
        polys.append([[round(c, 4) for c in xf(sx * fx, fy)[:2]] for fx, fy in P])
    return dict(depth=e['depth'], z_face=z_face, polys=polys, source='hardware/cad/wings/engraving/' + e['json'],
                picture='hardware/cad/wings/docs/engraving-caps.png and engraving/%s' % e['json'].replace('.json', '.png'),
                design=d['design'])


def facings(T, t):
    """(top facing, bottom facing) for a two-sided part from a blank T thick: the top at most FACE_MAX, the rest of the
    spare under the part; None if either would be under FACE_MIN."""
    spare = T - t
    top = min(FACE_MAX, spare / 2)
    bot = spare - top
    if top < FACE_MIN - 1e-9 or bot < FACE_MIN - 1e-9:
        return None
    return round(top, 3), round(bot, 3)


def prep(job, stock=None):
    part = JOBS[job]
    spec = PARTS[part]
    sides = ('R', 'L')
    got_parts = {sd: oriented(part, sd) for sd in sides}
    solids = {sd: got_parts[sd][0] for sd in sides}
    sizes = {sd: solids[sd].bounding_box().size for sd in sides}
    slot = RING + R                                            # outline to the slot's outer edge
    need_w = max(sizes[sd].X for sd in sides) + 2 * slot + 2 * EDGE
    need_l = sum(sizes[sd].Y for sd in sides) + 2 * slot * len(sides) + WEB * (len(sides) - 1) + 2 * EDGE
    need_t = spec['t'] + 2 * FACE_MIN
    W, L, T = stock if stock else (math.ceil(need_w), math.ceil(need_l), spec['stock_t'])
    row = False                                                # the parts side by side along X, when a column won't fit
    if stock and (W < need_w - 1e-6 or L < need_l - 1e-6):    # but a row will (Kai, 2026-12-13: a 151.3 x 86 blank)
        rw = sum(sizes[sd].X for sd in sides) + 2 * slot * len(sides) + WEB * (len(sides) - 1) + 2 * EDGE
        rl = max(sizes[sd].Y for sd in sides) + 2 * slot + 2 * EDGE
        if W >= rw - 1e-6 and L >= rl - 1e-6:
            row, need_w, need_l = True, rw, rl
    if W < need_w - 1e-6 or L < need_l - 1e-6:
        raise SystemExit('%s: the blank %g x %g is too small; the parts and their slots need %.1f x %.1f' % (job, W, L, need_w, need_l))
    fc = facings(T, spec['t'])
    if fc is None:
        raise SystemExit('%s: the blank is %.2f thick; the part is %.1f and both faces must be faced at least %.1f, so it needs '
                         '%.2f or more (README, "Thickness")' % (job, T, spec['t'], FACE_MIN, need_t))
    face_top, face_bot = fc
    d = os.path.join(HERE, job)
    for sub in ('parts', 'real'):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    free_x, free_y = W - need_w >= FREE_MIN - 1e-6, L - need_l >= FREE_MIN - 1e-6
    corner = free_x or free_y
    if corner:                                                 # in the front-left corner (README, "A blank with room to spare")
        y = EDGE + slot
    else:
        y = (L - (sum(sizes[sd].Y for sd in sides) + (2 * slot + WEB) * (len(sides) - 1))) / 2
    x = EDGE + slot if free_x else (W - (sum(sizes[sd].X for sd in sides) + (2 * slot + WEB) * (len(sides) - 1))) / 2
    parts, ops, report = {}, [], {}
    for sd in sides:
        sz = sizes[sd]
        if row:                                                # right wing's on the left, the left's beside it
            dx, dy = round(x, 3), round(EDGE + slot if free_y else (L - sz.Y) / 2, 3)
            x += sz.X + 2 * slot + WEB
        else:
            dx = round(EDGE + slot, 3) if free_x else round((W - sz.X) / 2, 3)
            dy = round(y, 3)
            y += sz.Y + 2 * slot + WEB
        dz = round(face_bot, 3)
        real = solids[sd].moved(Location((dx, dy, dz)))
        xf0 = got_parts[sd][1]
        xf = (lambda f, a, b, c: (lambda x, yy, z=0.0: tuple(v + o for v, o in zip(f(x, yy, z), (a, b, c)))))(xf0, dx, dy, dz)
        name = 'wing_%s_%s' % (part, sd)
        holes, partial = holes_of(real)
        nuts = nuts_of(real, holes)
        obores = open_bores(real, partial)
        plugs = []
        m3 = [h for h in holes if abs(2 * h['r'] - 3.4) < 0.05]
        m2 = [h for h in holes if abs(2 * h['r'] - 1.6) < 0.05]
        p25 = [h for h in holes if abs(2 * h['r'] - 2.5) < 0.05]
        if len(m3) + len(m2) + len(p25) != len(holes):
            raise SystemExit('%s: a hole that is neither M3 clear (3.4), an M3 pilot (2.5) nor an M2 pilot (1.6): %s'
                             % (name, sorted(round(2 * h['r'], 3) for h in holes)))
        got = dict(m3=len(m3), csk=sum(1 for h in holes if h['csk']), m2=len(m2), p25=len(p25), nut=len(nuts), open_bore=len(obores),
                   cbore=sum(1 for h in holes if h['cbore']))
        if got != EXPECT[part]:
            raise SystemExit('%s: found %s, expected %s: the design changed, check before cutting' % (name, got, EXPECT[part]))
        top_z, bot_z = dz + spec['t'], dz

        def is_open(px, py, z):
            return not real.is_inside(Vector(px, py, z))
        nut_holes = {(n['hole']['x'], n['hole']['y']) for n in nuts}
        for h in holes:
            up, down = is_open(h['x'], h['y'], h['z1'] + 0.05), is_open(h['x'], h['y'], h['z0'] - 0.05)
            dia = round(2 * h['r'], 3)
            rec = dict(x=round(h['x'], 3), y=round(h['y'], 3), d=dia, z_top_mouth=round(h['z1'], 3),
                       z_bot_mouth=round(h['z0'], 3), part=name)
            if h in m2 or h in p25:
                side = 'top' if up else 'bottom'
                rec.update(kind='spot', side=side, depth=round(h['z1'] - h['z0'], 2),
                           what='%s %s pilot' % (name, 'M2' if h in m2 else 'M3'))
                if spec.get('pilots') == 'bore':          # bored by the program with T4 (README, "Full-depth blocks")
                    rec.update(kind='pilot', tool=PILOT_T, bit=PILOT_BIT, bore_depth=round(min(rec['depth'], PILOT_BORE_MAX), 2))
                    if up and down:
                        # its far end opens into a hollow the other side cuts (the block's +y tab pilot into the lead slot):
                        # bored from the side its mouth is on, the screw's side; T4 can't reach the far end up the hollow
                        rec.update(side='top', opens_into_hollow=True,
                                   left_over_hollow=round(rec['depth'] - rec['bore_depth'], 2))
            elif (h['x'], h['y']) in nut_holes:
                continue                              # the cap's blind bolt holes go with their nut pockets
            else:
                kind = 'through' if (up and down) else 'bore'
                rec.update(kind=kind, side='top' if up else 'bottom', what='%s M3 clear' % name)
                if h['csk']:
                    c = h['csk']
                    rec.update(csk=round(2 * c['r'], 3), csk_side=c['side'], z_face=round(c['z_face'], 3), cb_depth=0.0,
                               csk_depth=round(c['depth'], 3))
                if h['cbore']:                        # T20 bores it from its own side; the hole is bored to 0.5 into it
                    cb = h['cbore']
                    if not h['csk'] or h['csk']['side'] != cb['side']:
                        raise SystemExit('%s: a counterbore without a countersink at its floor at %.2f %.2f' % (name, h['x'], h['y']))
                    rec.update(cbore=dict(d=round(2 * cb['r'], 3), side=cb['side'],
                                          z_mouth=round(cb['z0'] if cb['side'] == 'bottom' else cb['z1'], 3),
                                          z_floor=round(cb['z1'] if cb['side'] == 'bottom' else cb['z0'], 3)))
                    rec['what'] += ', counterbored %.1f' % (2 * cb['r'])
            ops.append(rec)
            # just inside the part's own faces: a plug standing past a face reads as part there, and the exact floor
            # pass on that face then steers round it (it left a ring of wood round the block's plate holes, 2026-12-09)
            plugs.append(zcyl(h['x'], h['y'], h['z0'] + 0.005, h['z1'] - 0.005, (h['csk']['r'] if h['csk'] else h['r']) - 0.05))
            if h['cbore']:                            # the counterbore too: it is bored, not carved (README, "Full-depth blocks")
                cb = h['cbore']
                plugs.append(zcyl(h['x'], h['y'], cb['z0'] + 0.005, cb['z1'] - 0.005, cb['r'] - 0.05))
        for b in obores:                              # left open in the carving model: the outline bridges its mouth
            ops.append(dict(kind='open_bore', side='top', part=name, x=round(b['x'], 3), y=round(b['y'], 3), d=round(2 * b['r'], 3),
                            z_top_mouth=round(b['z1'], 3), z_bot_mouth=round(b['z0'], 3), frac=round(b['frac'], 2),
                            what='%s %.1f hole, breaking out of the end' % (name, 2 * b['r'])))
        for n in nuts:
            hz0, hz1 = n['hole']['z0'], n['hole']['z1']
            ops.append(dict(kind='nut', x=round(n['x'], 3), y=round(n['y'], 3), d=round(2 * n['hole']['r'], 3), af=n['af'],
                            flat_deg=n['flat_deg'], corner_r=n['corner_r'], side='bottom', part=name,
                            z_bot_mouth=round(n['z0'], 3), z_pocket_end=round(n['z1'], 3), z_hole_end=round(hz1, 3),
                            what='%s M3 nut pocket and bolt hole' % name))
            plugs.append(zcyl(n['x'], n['y'], n['z0'] + 0.005, max(n['z1'], hz1) - 0.005, n['af'] / 2 / math.cos(math.radians(30)) - 0.05))
        carve = [real] + plugs
        if part == 'cap':                                 # the 1.0 top chamfer is T3's: T20 carves the square edge
            bottom = min((f for f in real.faces() if f.geom_type == GeomType.PLANE and f.normal_at(f.center()).Z < -0.999),
                         key=lambda f: f.center().Z)
            from build123d import Face
            prism = extrude(Face(bottom.outer_wire()), spec['t'])
            if prism.bounding_box().min.Z < bot_z - 0.01:
                prism = prism.moved(Location((0, 0, bot_z - prism.bounding_box().min.Z)))
            carve.append(prism)
            outline = [(v.X, v.Y) for v in (bottom.outer_wire().position_at(t) for t in np.linspace(0, 1, 2000, endpoint=False))]
            ops.append(dict(kind='chamfer', side='top', part=name, z_face=round(top_z, 3), leg=1.0,
                            outline=[[round(a, 4), round(b, 4)] for a, b in outline], what='%s 1.0 top chamfer' % name))
        eng = engraving(part, sd, xf, round(bot_z, 3))
        if eng:
            ops.append(dict(kind='engrave', side='bottom', part=name, what='%s engraving: %s' % (name, eng['design']), **eng))
        n_c = tri_write(os.path.join(d, 'parts', name + '.stl'), carve)
        n_r = tri_write(os.path.join(d, 'real', name + '.stl'), [real])
        bb = real.bounding_box()
        parts[name] = dict(box=[bb.min.X, bb.min.Y, bb.max.X, bb.max.Y], z_bottom=bb.min.Z, z_top=bb.max.Z,
                           seam=(bot_z + spec['seam']) if spec.get('seam') else None,
                           moved_from_native=[dx, dy, dz], provisional=stock is None)
        # the native->job map, checked on a hole: its centre must land where holes_of found it in the moved part
        nat_h, nat_p = holes_of(import_step(step_path(part, sd)))
        for hn in nat_h + [p for p in nat_p if p['r'] >= 2.5]:
            mx, my, _ = xf(hn['x'], hn['y'])
            assert any(math.hypot(q['x'] - mx, q['y'] - my) < 0.02 for q in holes + obores), (name, 'the native->job map is off')
        report[name] = dict(moved=[dx, dy, dz], found=got, triangles=[n_c, n_r], ops=[o['what'] for o in ops if o['part'] == name])
    lay = dict(block=[W, L, T], parts=parts, parts_dir=os.path.join(d, 'parts'), holes_file=os.path.join(d, 'holes_unused.json'),
               flip='x', ring=RING, shift_x=0.0, fusion_block_w=W, sides=spec['sides'], part=part, what=spec['what'],
               face_top=face_top, face_bottom=face_bot, face_min=FACE_MIN, faces=list(spec['faces']),
               frame=('each part turned first side up, its long side along Y, the right wing\'s on the left, the left\'s beside it '
                      'on the right; the bottom side turned like a page (X -> W - X)') if row else
                     ('each part turned first side up, its long side along Y, the right wing\'s in front, the left\'s behind; the bottom '
                      'side turned like a page (X -> W - X)'), row=row)
    if corner:
        lay.update(free_blank(W, L, parts, free_x, free_y))
        lay['frame'] = lay['frame'].replace('each part turned', 'the parts in the front-left corner of the first side, each turned')
    json.dump([], open(lay['holes_file'], 'w'))
    json.dump(lay, open(os.path.join(d, 'layout.json'), 'w'), indent=1)
    json.dump(dict(job=job, part=part, ops=ops), open(os.path.join(d, 'ops.json'), 'w'), indent=1)
    print(json.dumps(dict(job=job, blank=[W, L, T], provisional=stock is None, faced=[face_top, face_bot],
                          needs=[round(need_w, 1), round(need_l, 1), round(need_t, 2)], parts=report,
                          free_blank={k: lay[k] for k in ('bottom_facing', 'touch_bottom', 'clamp_zones') if k in lay}), indent=1))


def free_blank(W, L, parts, free_x, free_y):
    """A blank with room to spare (README, "A blank with room to spare"). The first side is faced whole: after the turn it
    is what the blank rests on, and any raw patch left on it would hold the parts 0.5 over the tape. The second side is
    faced only round the parts: from the corner they sit in (past the blank's edges, so the facing starts in air) to
    BOT_FACE_MARGIN past their boxes. Its free raw wood is never cut, so clamps sit on it, CLAMP_OFF from the faced area,
    and its Z0 stays there all through the side: the touch-off spot. All in the second side's own X Y (turned like a
    page: X -> W - X); clamp zones of the first side are beside the blank (it is faced all over)."""
    bx0 = min(r['box'][0] for r in parts.values())
    bx1 = max(r['box'][2] for r in parts.values())
    by1 = max(r['box'][3] for r in parts.values())
    fx0 = round(W - bx1 - BOT_FACE_MARGIN, 2) if free_x else None       # the faced area's left edge as the blank lies turned
    fy1 = round(by1 + BOT_FACE_MARGIN, 2) if free_y else None           # and its back edge
    face = dict(x0=fx0, y1=fy1, note='the second side is faced from X%s to past the right face and from past the front face to '
                'Y%s (cutter edge), in its own X Y' % ('%.2f' % fx0 if fx0 is not None else ' past the left face',
                                                       '%.2f' % fy1 if fy1 is not None else ' past the back face'))
    zones = []
    if fx0 is not None and fx0 - CLAMP_OFF >= 8.0:
        zones.append(dict(side='bottom', id='A', name='the left strip', rect=[0.0, round(fx0 - CLAMP_OFF, 2), 0.0, L], below_z=CLAMP_BELOW,
                          on='the raw face, on the blank'))
    if fy1 is not None and L - fy1 - CLAMP_OFF >= 8.0:
        zones.append(dict(side='bottom', id='B', name='the back strip', rect=[0.0, W, round(fy1 + CLAMP_OFF, 2), L], below_z=CLAMP_BELOW,
                          on='the raw face, on the blank'))
    # the first side, faced all over: beside the blank, on the sides away from the parts (they sit front-left)
    zones.append(dict(side='top', id='C', name='right of the blank, against it', rect=[W, W + NEAR, 0.0, L], below_z=-1.0,
                      on='the bed, beside the blank: lower than the faced top less 0.5'))
    zones.append(dict(side='top', id='D', name='right of the blank, further out', rect=[W + NEAR, W + 20.0, 0.0, L], below_z=CLAMP_BELOW,
                      on='the bed, beside the blank'))
    zones.append(dict(side='top', id='E', name='behind the blank, against it', rect=[0.0, W, L, L + NEAR], below_z=-1.0,
                      on='the bed, beside the blank: lower than the faced top less 0.5'))
    zones.append(dict(side='top', id='F', name='behind the blank, further out', rect=[0.0, W + 20.0, L + NEAR, L + 20.0], below_z=CLAMP_BELOW,
                      on='the bed, beside the blank'))
    if fy1 is not None:
        tx, ty = ((fx0 if fx0 is not None else 0.0) + W) / 2, fy1 + TOUCH_IN
    else:
        tx, ty = fx0 - TOUCH_IN, L / 2
    touch = [round(tx, 1), round(ty, 1)]
    for z in zones:
        if z['side'] == 'bottom':
            x0, x1, y0, y1 = z['rect']
            assert not (x0 - 4 <= touch[0] <= x1 + 4 and y0 - 4 <= touch[1] <= y1 + 4), 'touch-off spot in a clamp zone'
    return dict(free_blank=True, bottom_facing=face, touch_bottom=touch, clamp_zones=zones)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('job', choices=sorted(JOBS))
    ap.add_argument('--stock', nargs=3, type=float, metavar=('W', 'L', 'T'), help='the blank: X across, Y long, thickness')
    ap.add_argument('--face-min', type=float, default=None,
                    help='EXCEPTION ONLY: face each side at least this much instead of 0.5 (README, "Thickness")')
    a = ap.parse_args()
    if a.face_min is not None:
        global FACE_MIN
        print('EXCEPTION: each face faced only %.2f, under the skill\'s 0.5 (README, "Thickness")' % a.face_min)
        FACE_MIN = a.face_min
    prep(a.job, tuple(a.stock) if a.stock else None)


if __name__ == '__main__':
    main()
