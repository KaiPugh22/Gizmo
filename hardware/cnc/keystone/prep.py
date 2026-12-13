"""
The keystone cover (wood_keystone, the oak cover across the brow) set up for block1's pipeline on its own blank, read
from the engraved STEP. README.md beside this file says why each choice is what it is.

    ~/.local/share/crown-cad/bin/python -I -B hardware/cnc/keystone/prep.py [--stock W L T] [--deeper D]

The part is turned into the milling frame the master nest gives it (nest.json, "keystone": inside up, as the plate1
covers were cut): X = -band z (its 25.6 height across the blank), Y = band x (its 54.4 length along the blank, Kai's
long axis), Z = -band y (the 16.4 radial depth up; the outer face, engraving and countersink face down for side 2).
Without --stock the blank is the smallest that fits: 2.0 of wood between the outline's one-bit slot and every face,
0.5 faced off the top, the rest of the thickness under the part.

Reads:
  hardware/cad/headband/step/engraved/wood_keystone.step  the part as designed, star chart and bolt hole included
  hardware/cad/headband/headband.py                       the same cover without the star chart, built fresh
                                                          (wood_covers / build_wood_cover) and meshed to 0.005 and
                                                          0.025 rad: the surface T20 carves; checked here against the
                                                          STEP. Not stl/wood_keystone.stl: that mesh's chords lie up
                                                          to 0.22 inside the curved face (README, "The model")
  graphics/engravings/band_stars_strokes.json             the star chart as T2 strokes, the record the STEP's grooves
                                                          were cut from (band_stars_cad.py)
Writes job/: parts/keystone.stl (what T20 carves: the plain cover, its bolt hole and countersink plugged),
real/keystone.stl (the STEP, in the blank's frame), layout.json (block1's format), holes.json, engrave.json (the T2
lines, bottom setup) and prep.json (the STEP check).
"""
import argparse
import json
import math
import os
import struct
import sys

sys.dont_write_bytecode = True
import numpy as np                                                    # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
JOB = os.path.join(HERE, 'job')
STEP = os.path.join(GIZMO, 'hardware', 'cad', 'headband', 'step', 'engraved', 'wood_keystone.step')
HB_DIR = os.path.join(GIZMO, 'hardware', 'cad', 'headband')
STROKES = os.path.join(GIZMO, 'graphics', 'engravings', 'band_stars_strokes.json')
NEST = os.path.join(GIZMO, 'hardware', 'cad', 'master', 'nest', 'nest.json')
B1 = os.path.normpath(os.path.join(HERE, '..', 'block1'))

R_BIT = 3.175 / 2
RING = 1.95                 # block1's one-bit slot round a part (tool centre this far off the outline)
EDGE = 2.0                  # wood between that slot and every face of the blank (front2's rule after the 2026-12-06 crash)
FACE_TOP = 0.5              # faced off the top first; the part's highest point (the flange's top) is that faced face
FACE_BOT = 0.5              # the least faced off the bottom (skill 2026-12-09: both faces 0.5 at least)
STOCK_T = 21.5              # Kai's usual oak; 20.5 to 21.5 all work (README, "The blank")
DEEPER = 0.3                # the star chart this much deeper than the STEP's grooves (skill 2026-12-04 "engrave deeper";
                            # caps_72 and band_plate1 did the same on this chart). --deeper 0 cuts the STEP's depth exactly
OVER = 0.3                  # the chart's lifts stop this far over the face's highest point
NAME = 'keystone'
BOLT_D = 3.4


def nest_rows():
    D = json.load(open(NEST))
    p = [q for q in D['parts'] if q['key'] == 'keystone'][0]
    R = np.array(p['frame_rows_xyz'], float)
    assert abs(np.linalg.det(R) - 1) < 1e-9 and p['setup1_side_up'] == 'inside up'
    return R


def stl_tris(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[80:84])[0]
    return np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('x', '<u2')]))['v'].astype(float)


def stl_save(path, T, head):
    T = np.asarray(T, float).reshape(-1, 3, 3).astype('<f4')
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(T), dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('x', '<u2')]))
    rec['n'], rec['v'] = n, T
    with open(path, 'wb') as fh:
        fh.write(head.encode().ljust(80, b' ')[:80] + struct.pack('<I', len(T)) + rec.tobytes())
    return len(T)


ANG = 0.025                 # rad: the meshes' angular tolerance (0.1, build123d's usual, leaves chords 0.2 inside the face)


def plain_cover():
    """The keystone as headband.py builds it now, in band frame, without the star chart."""
    sys.path.insert(0, HB_DIR)
    import headband as HB
    for t0, t1, ts, name, mir, ends in HB.wood_covers(True, with_ends=True):
        if name == 'keystone':
            return HB.build_wood_cover(t0, t1, ts, name, ends)
    raise SystemExit('headband.wood_covers has no keystone')


def tess(solid, tol, ang=ANG):
    v, t = solid.tessellate(tol, ang)
    V = np.array([(p.X, p.Y, p.Z) for p in v], float)
    return V[np.array(t)]


def holes_of(s):
    """Vertical holes (full cylinders) and the countersink cone on one; partial cylinders (the rounds, the kerf's end)
    are not holes. As wing_oak/oak_prep.holes_of."""
    from build123d import GeomType
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    groups = {}
    for f in s.faces():
        if f.geom_type != GeomType.CYLINDER:
            continue
        c = BRepAdaptor_Surface(f.wrapped).Cylinder()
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
        (holes if g['area'] >= 0.97 * full else partial).append(dict(x=x, y=y, r=r, z0=g['z0'], z1=g['z1'], csk=None))
    for f in s.faces():
        if f.geom_type != GeomType.CONE:
            continue
        cn = BRepAdaptor_Surface(f.wrapped).Cone()
        a = cn.Axis().Location()
        bb = f.bounding_box()
        h = min(holes, key=lambda h: math.hypot(h['x'] - a.X(), h['y'] - a.Y()))
        assert math.hypot(h['x'] - a.X(), h['y'] - a.Y()) < 0.02, 'a cone off every hole'
        half = abs(math.degrees(cn.SemiAngle()))
        r_wide = max(bb.max.X - bb.min.X, bb.max.Y - bb.min.Y) / 2
        if abs(bb.max.Z - h['z0']) < 0.02:
            h['csk'] = dict(side='bottom', z_face=bb.min.Z, z_narrow=bb.max.Z, r=r_wide, half=half)
        elif abs(bb.min.Z - h['z1']) < 0.02:
            h['csk'] = dict(side='top', z_face=bb.max.Z, z_narrow=bb.min.Z, r=r_wide, half=half)
        else:
            raise SystemExit('a cone not at either end of its hole')
    return holes, partial


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stock', nargs=3, type=float, metavar=('W', 'L', 'T'), help='the blank: X across, Y long, thickness')
    ap.add_argument('--deeper', type=float, default=DEEPER, help='the star chart this much deeper than the STEP (default 0.3)')
    a = ap.parse_args()
    from build123d import import_step, Solid, Cylinder, Location
    from OCP.gp import gp_Trsf
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    R = nest_rows()
    s_band = import_step(STEP)
    assert len(s_band.solids()) == 1

    def trsf(M, t):
        T = gp_Trsf()
        T.SetValues(*M[0], t[0], *M[1], t[1], *M[2], t[2])
        return T
    s0 = Solid(BRepBuilderAPI_Transform(s_band.wrapped, trsf(R, (0, 0, 0)), True).Shape())
    bb = s0.bounding_box()
    sx, sy, sz = bb.size.X, bb.size.Y, bb.size.Z
    slot = RING + R_BIT
    need_w, need_l = sx + 2 * slot + 2 * EDGE, sy + 2 * slot + 2 * EDGE
    need_t = sz + FACE_TOP + FACE_BOT
    W, L, T = a.stock if a.stock else (math.ceil(need_w), math.ceil(need_l), STOCK_T)
    if W > L + 1e-6:
        raise SystemExit('the long side goes along Y (Kai, 2026-12-09): give --stock W L T with L the longer')
    if W < need_w - 1e-6 or L < need_l - 1e-6:
        raise SystemExit('the blank %g x %g is too small: the keystone and its slot need %.2f x %.2f' % (W, L, need_w, need_l))
    if T < need_t - 1e-6:
        raise SystemExit('the blank is %.2f thick: the keystone is %.2f, plus 0.5 faced off each side, needs %.2f' % (T, sz, need_t))
    # centred across and along, the part's top (the flange) at the faced top
    off = np.array([(W - sx) / 2 - bb.min.X, (L - sy) / 2 - bb.min.Y, T - FACE_TOP - bb.max.Z])
    real = Solid(BRepBuilderAPI_Transform(s_band.wrapped, trsf(R, off), True).Shape())
    rb = real.bounding_box()
    os.makedirs(os.path.join(JOB, 'parts'), exist_ok=True)
    os.makedirs(os.path.join(JOB, 'real'), exist_ok=True)
    holes, partial = holes_of(real)
    bolts = [h for h in holes if abs(2 * h['r'] - BOLT_D) < 0.05]
    if len(holes) != 1 or len(bolts) != 1 or not bolts[0]['csk'] or bolts[0]['csk']['side'] != 'bottom':
        raise SystemExit('expected one 3.4 bolt hole countersunk on the outer face, found %s: the design changed, look '
                         'before cutting' % holes)
    h = bolts[0]
    c = h['csk']
    if abs(c['half'] - 45.0) > 0.5:
        raise SystemExit('the countersink is not 90 deg: %.2f' % (2 * c['half']))
    # the plain cover (no star chart), the same transform; then the hole and countersink plugged so T20 carves over
    # them (they are bored and countersunk later), as oak_prep does
    Vm = (R @ tess(plain_cover(), 0.005).reshape(-1, 3).T).T + off
    plug = Cylinder(c['r'] - 0.05, (h['z1'] - 0.005) - (c['z_face'] + 0.005), align=None).moved(
        Location((h['x'], h['y'], c['z_face'] + 0.005)))
    carve = np.concatenate([Vm.reshape(-1, 3, 3), tess(plug, 0.005)])
    n_c = stl_save(os.path.join(JOB, 'parts', NAME + '.stl'), carve, 'keystone, plain cover, hole plugged, blank frame')
    n_r = stl_save(os.path.join(JOB, 'real', NAME + '.stl'), tess(real, 0.004), 'keystone, engraved STEP, blank frame')
    # block1's holes.json form (holes.py): the cylinder and the cone
    hj = [dict(part=NAME, x=round(h['x'], 4), y=round(h['y'], 4), faces=[
        dict(kind='cyl', x=round(h['x'], 4), y=round(h['y'], 4), d=round(2 * h['r'], 3), z0=round(h['z0'], 4), z1=round(h['z1'], 4)),
        dict(kind='cone', x=round(h['x'], 4), y=round(h['y'], 4), d_top=round(2 * c['r'], 3), z0=round(c['z_face'], 4),
             z1=round(c['z_narrow'], 4), half_angle_deg=round(c['half'], 2))])]
    json.dump(hj, open(os.path.join(JOB, 'holes.json'), 'w'), indent=1)
    face_bot = round(T - FACE_TOP - sz, 3)                  # raw bottom to the part's lowest point (the outer face's crown)
    lay = dict(block=[W, L, T], parts={NAME: dict(
                   box=[round(rb.min.X, 4), round(rb.min.Y, 4), round(rb.max.X, 4), round(rb.max.Y, 4)],
                   z_bottom=round(rb.min.Z, 4), z_top=round(rb.max.Z, 4), thickness=round(sz, 4), frame_rows=R.tolist(),
                   offset=off.round(5).tolist(), setup1_side='inside up (the channel, notch and flange)',
                   volume_mm3=round(real.volume, 1), triangles=[n_c, n_r])},
               parts_dir=os.path.join(JOB, 'parts'), holes_file=os.path.join(JOB, 'holes.json'), flip='x', ring=RING,
               shift_x=0.0, fusion_block_w=W, sides=2, what='keystone cover', face_top=FACE_TOP, face_bottom_min=FACE_BOT,
               part_lowest_below_raw_bottom=face_bot,
               need=dict(w=round(need_w, 2), l=round(need_l, 2), t=round(need_t, 2), part=[round(sx, 3), round(sy, 3), round(sz, 3)]),
               frame='model = nest rows x band + offset: X = -band z across, Y = band x along (the long side), Z up from the bed; '
                     'the inside up, flush with the faced top; turned over like a page for the outer face (X -> W - X)')
    json.dump(lay, open(os.path.join(JOB, 'layout.json'), 'w'), indent=1)
    # ---- the STEP against the plain mesh: the same part but for the star chart
    os.environ['BLOCK1_LAYOUT'] = os.path.join(JOB, 'layout.json')
    sys.path.insert(0, B1)
    import nc_sim as N
    p_top, p_bot = N.envelopes()
    N.LAY['parts_dir'] = os.path.join(JOB, 'real')
    r_top, r_bot = N.envelopes()
    from scipy.ndimage import binary_erosion
    Xc, Yc = np.meshgrid((np.arange(p_top.shape[0]) + 0.5) * N.PX, (np.arange(p_top.shape[1]) + 0.5) * N.PX, indexing='ij')
    hole_zone = np.hypot(Xc - h['x'], Yc - h['y']) <= c['r'] + 0.3
    both = np.isfinite(p_top) & np.isfinite(r_top)
    core = binary_erosion(both, iterations=3) & ~hole_zone
    dt = np.abs(p_top - r_top)[core]
    db = (r_bot - p_bot)[core]                               # the STEP's grooves stand above the plain face (bottom up)
    sil_diff = int(((np.isfinite(p_top) ^ np.isfinite(r_top)) & ~hole_zone).sum())   # the hole is plugged in the carve model
    # ---- the star chart: the strokes as T2 moves, bottom setup (turned like a page), as band_plate1/engrave.py
    sys.path.insert(0, B1)
    import engrave_block1 as E
    D = json.load(open(STROKES))
    cv = D['covers']['keystone']
    face = E.Face(cv['frame'])
    chk = [q for q in cv['strokes'] if q['kind'] == 'line'][0]
    err = float(np.abs(face.band(chk['map_xy'], 0.0) - np.array(chk['band_xyz'])).max())
    assert err < 2e-3, ('mapping off by', err)
    paths = E.cover_paths(face, cv)
    lift = -rb.min.Z + OVER                                   # the outer face's highest point, bottom setup, plus OVER
    lines, zs, npts, depth_rec = [], [], 0, []
    for xy, d in paths:
        Pm = (R @ face.band(xy, d).T).T + off
        P = np.column_stack([W - Pm[:, 0], Pm[:, 1], -Pm[:, 2] - a.deeper])
        zs.append(float(P[:, 2].min()))
        lines += ['G0 X%.3f Y%.3f' % (P[0, 0], P[0, 1]), 'G0 Z%.3f' % lift, 'G1 Z%.3f F%d' % (P[0, 2], E.F_PLUNGE)]
        first = True
        for x, y, z in P[1:]:
            lines.append(('G1 X%.3f Y%.3f Z%.3f F%d' % (x, y, z, E.F)) if first else ('X%.3f Y%.3f Z%.3f' % (x, y, z)))
            first = False
        lines.append('G0 Z%.3f' % lift)
        npts += len(P)
    json.dump(dict(source=os.path.relpath(STROKES, GIZMO), deeper=a.deeper, over=OVER, feed=E.F, plunge=E.F_PLUNGE, spindle=E.S,
                   paths=len(paths), points=npts, deepest_machine_z=round(min(zs), 3), face_top_machine_z=round(-rb.min.Z, 3),
                   mapping_error=err, strokes_depth_mm=[min(q['depth'] for q in cv['strokes']), max(q['depth'] for q in cv['strokes'])],
                   lines=lines), open(os.path.join(JOB, 'engrave.json'), 'w'))
    rep = dict(step=os.path.relpath(STEP, GIZMO), plain='headband.py build_wood_cover keystone, meshed 0.005 / %g rad' % ANG, blank=[W, L, T],
               smallest=[round(need_w, 2), round(need_l, 2), round(need_t, 2)], part_size=[round(sx, 3), round(sy, 3), round(sz, 3)],
               box=lay['parts'][NAME]['box'], z=[round(rb.min.Z, 3), round(rb.max.Z, 3)], face_top=FACE_TOP, part_lowest_below_raw_bottom=face_bot,
               hole=dict(x=round(h['x'], 3), y=round(h['y'], 3), d=round(2 * h['r'], 3), z=[round(h['z0'], 3), round(h['z1'], 3)],
                         csk_d=round(2 * c['r'], 3), csk_face_z=round(c['z_face'], 3), csk_narrow_z=round(c['z_narrow'], 3)),
               partial_cylinders_not_holes=[dict(r=q['r'], x=q['x'], y=q['y']) for q in partial],
               step_vs_plain=dict(silhouette_cells_differ=sil_diff, top_worst=round(float(dt.max()), 4), top_p99=round(float(np.percentile(dt, 99)), 4),
                                  bottom_grooves_mm2=round(float((db > 0.05).sum() * N.PX ** 2), 1), bottom_deepest_groove=round(float(db.max()), 3),
                                  bottom_plain_above_step_worst=round(float(-db.min()), 4),
                                  note='bottom: the STEP stands up to its groove depth over the plain face where the star chart is, '
                                       'and nowhere under it'),
               engraving=dict(paths=len(paths), points=npts, deeper=a.deeper, deepest_machine_z=round(min(zs), 3)),
               triangles=dict(carve=n_c, real=n_r))
    json.dump(rep, open(os.path.join(JOB, 'prep.json'), 'w'), indent=1)
    print(json.dumps(rep, indent=1))
    if sil_diff > 40 or dt.max() > 0.05 or -db.min() > 0.05 or db.max() > 0.75:
        raise SystemExit('the plain mesh does not match the STEP off the star chart: look before cutting')


if __name__ == '__main__':
    main()
