"""
The wings' oak parts set up for block1's pipeline, the way eye_back_prep.py sets up the eye back, but read straight
from the wing STEPs with build123d (no mesh venv needed). README.md beside this file.

    ~/.local/share/crown-cad/bin/python -I oak_prep.py blocks  [--stock W L T]
    ~/.local/share/crown-cad/bin/python -I oak_prep.py caps | servo_caps | fins

A job is one blank: both wings' copies of one part, one behind the other along Y, each turned so its long side runs along Y
(Kai, 2026-12-09: "The y-axis is the long axis now") and its first side up. --stock is the blank as measured (X across,
Y long, thickness); without it the blank is the smallest that fits. Writes <job>/: parts/<name>.stl (the model T20
carves: holes, countersinks, nut pockets and the cap's chamfer filled in), real/<name>.stl (the parts as designed),
layout.json (block1's format) and ops.json (the holes and pockets, each its own operation).
"""
import argparse
import json
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
STEP = os.path.join(GIZMO, 'hardware', 'cad', 'wings', 'step')

from build123d import Axis, GeomType, Location, Vector, extrude, import_step  # noqa: E402
from OCP.BRepAdaptor import BRepAdaptor_Surface                                  # noqa: E402

R = 3.175 / 2
RING = 1.95                 # block1's one-bit slot round each part (tool centre this far out), as the eye back
EDGE = 2.0                  # wood between that slot and every face of the blank
WEB = 2.0                   # between two parts' slots
FACE_TOP = 0.5              # the top is faced this much first; the part's top sits there

# part: thickness, the stock thickness to assume until Kai measures, setups, which way its first side faces in the
# STEP, and what it is. The first side is the one cut first (README, "The parts").
PARTS = {
    'block':     dict(t=20.0, stock_t=21.5, sides=2, up='+z', what='oak block'),
    'cap':       dict(t=7.0,  stock_t=8.0,  sides=2, up='+z', what='oak cap'),
    'cap_servo': dict(t=18.4, stock_t=20.0, sides=2, up='+z', what='oak servo cap'),
    'fin_panel': dict(t=4.0,  stock_t=4.5,  sides=1, up='+x', what='oak fin panel'),
}
JOBS = {'blocks': 'block', 'caps': 'cap', 'servo_caps': 'cap_servo', 'fins': 'fin_panel'}
EXPECT = {                  # what each part must have, so a changed design stops the build instead of being half-cut
    'block':     dict(m3=4, csk=4, m2=2, nut=0),
    'cap':       dict(m3=2, csk=0, m2=0, nut=2),
    'cap_servo': dict(m3=0, csk=0, m2=2, nut=0),
    'fin_panel': dict(m3=2, csk=2, m2=0, nut=0),
}


def step_path(part, side):
    return os.path.join(STEP, '%s.step' % part) if side == 'R' else os.path.join(STEP, 'left', '%s_L.step' % part)


def oriented(part, side):
    """The part with its first side up (+Z), its long side along Y, its corner at the origin."""
    s = import_step(step_path(part, side))
    if PARTS[part]['up'] == '+x':
        s = s.rotate(Axis.Y, -90)                    # +X -> +Z
    bb = s.bounding_box()
    if bb.size.X > bb.size.Y + 1e-6:
        s = s.rotate(Axis.Z, 90)
    bb = s.bounding_box()
    s = s.moved(Location((-bb.min.X, -bb.min.Y, -bb.min.Z)))
    if PARTS[part]['sides'] == 1:                    # one setup: its countersinks must face up. The left copies are
        cs = [h['csk']['side'] for h in holes_of(s) if h['csk']]      # mirrored, so their outer face points the other way
        if cs and all(c == 'bottom' for c in cs):
            s = s.rotate(Axis.Y, 180)                # a turn, not a mirror: the part keeps its hand
            bb = s.bounding_box()
            s = s.moved(Location((-bb.min.X, -bb.min.Y, -bb.min.Z)))
        cs = [h['csk']['side'] for h in holes_of(s) if h['csk']]
        assert all(c == 'top' for c in cs), (part, side, cs)
    t = s.bounding_box().size.Z
    assert abs(t - PARTS[part]['t']) < 0.02, (part, side, t)
    return s


def surf(face):
    return BRepAdaptor_Surface(face.wrapped)


def holes_of(s):
    """Full vertical holes: their axis, radius, z range, and any coaxial cone (a countersink) with its wide end's z
    and radius. Partial cylinders (inside corners, the nut pockets' R 1.0 corners) are not holes."""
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
    holes = []
    for (x, y, r), g in groups.items():
        full = 2 * math.pi * r * (g['z1'] - g['z0'])
        if g['area'] < 0.97 * full:
            continue
        holes.append(dict(x=x, y=y, r=r, z0=g['z0'], z1=g['z1'], csk=None))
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
    return holes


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
    """Hex nut pockets opening downward round a hole: the down-facing flat at the pocket's end, its outer wire a hex
    with rounded corners. Returns AF, the flats' direction, the corner radius and the pocket's z range."""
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


def prep(job, stock=None):
    part = JOBS[job]
    spec = PARTS[part]
    sides = ('R', 'L')
    solids = {sd: oriented(part, sd) for sd in sides}
    sizes = {sd: solids[sd].bounding_box().size for sd in sides}
    slot = RING + R                                            # outline to the slot's outer edge
    # stacked along Y, each part's long side along Y too, so the blank's long side is Y (Kai, 2026-12-09)
    need_w = max(sizes[sd].X for sd in sides) + 2 * slot + 2 * EDGE
    need_l = sum(sizes[sd].Y for sd in sides) + 2 * slot * len(sides) + WEB * (len(sides) - 1) + 2 * EDGE
    need_t = spec['t'] + FACE_TOP + (0.5 if spec['sides'] == 2 else 0.0)
    W, L, T = stock if stock else (math.ceil(need_w), math.ceil(need_l), spec['stock_t'])
    if W < need_w - 1e-6 or L < need_l - 1e-6:
        raise SystemExit('%s: the blank %g x %g is too small; the parts and their slots need %.1f x %.1f' % (job, W, L, need_w, need_l))
    if T < need_t - 1e-6:
        raise SystemExit('%s: the blank is %.2f thick; the part needs %.2f (%.1f + the top facing%s)'
                         % (job, T, need_t, spec['t'], ' + 0.5 under it' if spec['sides'] == 2 else ''))
    d = os.path.join(HERE, job)
    for sub in ('parts', 'real'):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    # the parts one behind the other along Y, centred on the blank both ways; the top of each FACE_TOP under the blank's top
    y = (L - (sum(sizes[sd].Y for sd in sides) + (2 * slot + WEB) * (len(sides) - 1))) / 2
    parts, ops, report = {}, [], {}
    for sd in sides:
        sz = sizes[sd]
        dx, dy, dz = round((W - sz.X) / 2, 3), round(y, 3), round(T - FACE_TOP - spec['t'], 3)
        y += sz.Y + 2 * slot + WEB
        real = solids[sd].moved(Location((dx, dy, dz)))
        name = 'wing_%s_%s' % (part, sd)
        holes = holes_of(real)
        nuts = nuts_of(real, holes)
        plugs = []
        m3 = [h for h in holes if abs(2 * h['r'] - 3.4) < 0.05]
        m2 = [h for h in holes if abs(2 * h['r'] - 1.6) < 0.05]
        if len(m3) + len(m2) != len(holes):
            raise SystemExit('%s: a hole that is neither M3 clear (3.4) nor an M2 pilot (1.6): %s'
                             % (name, sorted(round(2 * h['r'], 3) for h in holes)))
        got = dict(m3=len(m3), csk=sum(1 for h in holes if h['csk']), m2=len(m2), nut=len(nuts))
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
            if h in m2:
                side = 'top' if up else 'bottom'
                rec.update(kind='spot', side=side, depth=round(h['z1'] - h['z0'], 2), what='%s M2 pilot' % name)
            elif (h['x'], h['y']) in nut_holes:
                continue                              # the cap's blind bolt holes go with their nut pockets
            else:
                kind = 'through' if (up and down) else 'bore'
                rec.update(kind=kind, side='top' if up else 'bottom', what='%s M3 clear' % name)
                if h['csk']:
                    c = h['csk']
                    rec.update(csk=round(2 * c['r'], 3), csk_side=c['side'], z_face=round(c['z_face'], 3), cb_depth=0.0,
                               csk_depth=round(c['depth'], 3))
            ops.append(rec)
            # just inside the part's own faces: a plug standing past a face reads as part there, and the exact floor
            # pass on that face then steers round it (it left a ring of wood round the block's plate holes, 2026-12-09)
            plugs.append(zcyl(h['x'], h['y'], h['z0'] + 0.005, h['z1'] - 0.005, (h['csk']['r'] if h['csk'] else h['r']) - 0.05))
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
        n_c = tri_write(os.path.join(d, 'parts', name + '.stl'), carve)
        n_r = tri_write(os.path.join(d, 'real', name + '.stl'), [real])
        bb = real.bounding_box()
        parts[name] = dict(box=[bb.min.X, bb.min.Y, bb.max.X, bb.max.Y], z_bottom=bb.min.Z, z_top=bb.max.Z,
                           moved_from_native=[dx, dy, dz], provisional=stock is None)
        report[name] = dict(moved=[dx, dy, dz], found=got, triangles=[n_c, n_r], ops=[o['what'] for o in ops if o['part'] == name])
    lay = dict(block=[W, L, T], parts=parts, parts_dir=os.path.join(d, 'parts'), holes_file=os.path.join(d, 'holes_unused.json'),
               flip='x', ring=RING, shift_x=0.0, fusion_block_w=W, sides=spec['sides'], part=part, what=spec['what'],
               frame='each part turned first side up, its long side along Y, the right wing\'s in front, the left\'s behind; the bottom '
                     'side turned like a page (X -> W - X)')
    json.dump([], open(lay['holes_file'], 'w'))
    json.dump(lay, open(os.path.join(d, 'layout.json'), 'w'), indent=1)
    json.dump(dict(job=job, part=part, ops=ops), open(os.path.join(d, 'ops.json'), 'w'), indent=1)
    print(json.dumps(dict(job=job, blank=[W, L, T], provisional=stock is None, needs=[round(need_w, 1), round(need_l, 1), need_t],
                          parts=report), indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('job', choices=sorted(JOBS))
    ap.add_argument('--stock', nargs=3, type=float, metavar=('W', 'L', 'T'), help='the blank: X across, Y long, thickness')
    a = ap.parse_args()
    prep(a.job, tuple(a.stock) if a.stock else None)


if __name__ == '__main__':
    main()
