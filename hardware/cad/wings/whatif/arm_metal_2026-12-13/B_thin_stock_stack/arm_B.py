"""
What-if B (2026-12-13): the turntable arm from ONE 5 mm 6061 sheet, the 23T half gear printed in PLA and bolted under it.
Two made parts instead of the one printed sector. Read README.md beside this file first.

    ~/.local/share/crown-cad/bin/python -I arm_B.py build     parts -> step/ stl/ (cut/print pose and W), parts.json
    ~/.local/share/crown-cad/bin/python -I arm_B.py check     clash sweep + gear mesh -> check_B.json

Imports hardware/cad/wings/wings.py and wings_check.py read-only; nothing in them is changed, on disk or in memory
(the old sector is simply left out of the sets the new parts are checked against). W is her frame (wings.py, FRAMES):
the turntable axis is parallel to +y through TURNTABLE (x, z); the gear and arm lie in the x-z plane.
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WINGS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, WINGS)
import wings as Wg  # noqa: E402
from build123d import (Box, Compound, Location, Plane, Solid, export_step, export_stl)  # noqa: E402

# ---------------------------------------------------------------------------------------------------------------
# The numbers (README "The design")
# ---------------------------------------------------------------------------------------------------------------
PLATE_Y = (-5.0, 0.0)        # the 5 mm 6061 arm plate, W y: its top face (countersunk side) at 0, 1.5 under the old
                             # arm's top, 1.8 clear of the block pocket's +y wall
GEAR_Y = (-11.0, -5.0)       # the printed gear: teeth y -11..-7 exactly as now, the hub and web on up to the plate
GEAR_WEB_TOP_Z = -14.0       # the printed web stops here: only aluminium bears on the block (pocket ceiling z -8)
GEAR_BOLT_R = (10.0, 18.0)   # the two M3 x 10 countersunk gear bolts, this far from the axis up the arm's centre line
INSERT = (4.0, 5.0)          # their M3 heat-set inserts in the gear's top face (4.0 hole, 5.0 deep), as the old arm's
WIN = dict(top=-10.0, h=3.4, half=1.45)   # the T-slot nut window for each block screw: a T1 slot 3.4 high, its two end
                             # centres +-1.45 from the screw (6.3 long), its top 2.0 under the plate's top edge (z -8)
SLOT_W = 3.4                 # the bolt slot from the top edge down to the window
CSK = dict(d=3.4, head=6.3)  # 90 deg countersinks for M3 (as wings.CSK_D)
SQ = Wg.SQ_NUT               # DIN 562 M3 square nut 5.5 x 1.8
AXIS_SCREW_L = 18.0          # M3 x 18 countersunk, down the axis: its tip flush under the hex nut
HEX = dict(af=5.5, t=2.4)    # DIN 934 M3 nut under the turntable washer (Loctite)
ALU, PLA = 2.70, 1.24        # g/cm3

AX, AZ = Wg.TURNTABLE
_dir = np.array([np.mean(Wg.ARM_TOP_X) - AX, Wg.BLOCK_THIN - AZ])
ARM_DIR = _dir / np.linalg.norm(_dir)
GEAR_BOLTS = [tuple(np.round(np.array([AX, AZ]) + r * ARM_DIR, 2)) for r in GEAR_BOLT_R]


def along_y(r, y0, y1, x, z):
    """Cylinder radius r from W y0 to y1 at (x, z)."""
    return Solid.make_cylinder(r, y1 - y0, Plane(origin=(x, y0, z), z_dir=(0, 1, 0)))


def csk_down(x, z, y_face, d=CSK['d'], head=CSK['head'], through=30.0):
    """Clearance hole and 90 deg countersink opening at the +y face y_face (the head goes in from +y)."""
    depth = (head - d) / 2
    cone = Solid.make_cone(head / 2, d / 2, depth, Plane(origin=(x, y_face, z), z_dir=(0, -1, 0)))
    return along_y(d / 2, y_face - through, y_face + 0.01, x, z) + cone + along_y(head / 2, y_face, y_face + 5, x, z)


def csk_screw_down(x, z, y_head, length, d=3.0, head=6.0):
    depth = (head - d) / 2
    cone = Solid.make_cone(head / 2, d / 2, depth, Plane(origin=(x, y_head, z), z_dir=(0, -1, 0)))
    return cone + along_y(d / 2, y_head - length, y_head - depth + 0.01, x, z)


def hex_nut_y(x, z, y0, y1):
    R = HEX['af'] / math.sqrt(3)
    pts = [(x + R * math.cos(math.radians(30 + 60 * k)), z + R * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
    return Wg.xz_prism(pts, y0, y1) - along_y(1.5, y0 - 1, y1 + 1, x, z)


# ---------------------------------------------------------------------------------------------------------------
# The parts, in W
# ---------------------------------------------------------------------------------------------------------------
def arm_outline():
    """The old arm's section (wings.arm_profile clipped by wings.arm_clip: hull from the axis to the 20 wide top),
    its inside corners closed to R 1.65 as T1 leaves them. Points W (x, z)."""
    f = Wg.poly_face(Wg.arm_profile()) & Wg.poly_face(Wg.arm_clip())
    f = f.faces()[0] if hasattr(f, 'faces') else f
    f = Wg.rounded(f, Wg.CORNER_R)
    f = f.faces()[0] if hasattr(f, 'faces') else f
    return Wg.wire_points(f.outer_wire(), 0.3)


def t_slot(x):
    """Bolt slot from the top edge plus the nut window across it, through the plate (W x-z, along y)."""
    zc = WIN['top'] - WIN['h'] / 2
    r = WIN['h'] / 2
    win = Wg.stadium_pts((x - WIN['half'], zc), (x + WIN['half'], zc), r)
    slot = Wg.stadium_pts((x, Wg.BLOCK_THIN + 3.0), (x, zc), SLOT_W / 2)
    return Wg.xz_prism(win, -40, 40) + Wg.xz_prism(slot, -40, 40)


def arm_plate():
    y0, y1 = PLATE_Y
    body = Wg.xz_prism(arm_outline(), y0, y1)
    for x, _ in Wg.ARM_SCREWS:
        body = body - t_slot(x)
    for x, z in [(AX, AZ)] + GEAR_BOLTS:
        body = body - csk_down(x, z, y1)
    return body


def gear_part(A):
    """The old printed sector from y -11 to -5 (her 23T teeth layer, her hub, the arm's foot), cut off at z -14, with
    two insert seats in its top face for the gear bolts. The axis hole (3.4) is the old one."""
    y0, y1 = GEAR_Y
    body = A.sector & Box(200, y1 - y0, 200, align=None).moved(Location((-100, y0, GEAR_WEB_TOP_Z - 200)))
    for x, z in GEAR_BOLTS:
        body = body - along_y(INSERT[0] / 2, y1 - INSERT[1], y1 + 1, x, z)
    return body


def fasteners():
    y1 = PLATE_Y[1]
    out = {}
    out['gear_bolts'] = Compound([csk_screw_down(x, z, y1, 10.0) for x, z in GEAR_BOLTS])
    out['axis_screw'] = csk_screw_down(AX, AZ, y1, AXIS_SCREW_L)
    yw = -15.6                                   # the turntable washer's underside (wings.turntable_hardware)
    out['axis_nut'] = hex_nut_y(AX, AZ, yw - HEX['t'], yw)
    ny = Wg.ARM_SCREWS[0][1]
    nuts = [Box(SQ['a'], SQ['a'], SQ['t'], align=None).moved(Location((x - SQ['a'] / 2, ny - SQ['a'] / 2, WIN['top'] - SQ['t'])))
            - Wg.Cylinder(1.5, 5, align=None).moved(Location((x, ny, WIN['top'] - 4))) for x, _ in Wg.ARM_SCREWS]
    out['block_nuts'] = Compound(nuts)
    return out


def new_parts(A):
    out = {'arm_alu': arm_plate(), 'gear_pla': gear_part(A)}
    out.update(fasteners())
    return out


# poses: W -> cut/print pose (rotations, then dropped onto z = 0)
CUT_POSE = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, -PLATE_Y[0]], [0, 0, 0, 1.0]])   # plate: its +y (countersunk) face up
PRINT_POSE = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, -GEAR_Y[0]], [0, 0, 0, 1.0]])  # gear: teeth underside on the bed,
                                                                                               # insert seats up


def posed(shape, M):
    s = shape.moved(Wg.loc(M))
    b = s.bounding_box()
    return s.moved(Location((-b.min.X, -b.min.Y, -b.min.Z)))


def build():
    A = Wg.Parts()
    P = new_parts(A)
    for d in ('step', 'stl'):
        os.makedirs(os.path.join(HERE, d), exist_ok=True)
    rep = {}

    def save(name, shape):
        export_step(shape, os.path.join(HERE, 'step', name + '.step'))
        export_stl(shape, os.path.join(HERE, 'stl', name + '.stl'), tolerance=0.01, angular_tolerance=0.1)

    cut = posed(P['arm_alu'], CUT_POSE)
    prn = posed(P['gear_pla'], PRINT_POSE)
    save('arm_alu_5mm_cut_pose', cut)
    save('arm_alu_5mm_W', P['arm_alu'])
    save('gear_pla_print_pose', prn)
    save('gear_pla_W', P['gear_pla'])
    hw = Compound([P[k] for k in ('gear_bolts', 'axis_screw', 'axis_nut', 'block_nuts')])
    save('fasteners_W', hw)
    for k in ('arm_alu', 'gear_pla'):
        b = P[k].bounding_box()
        rep[k] = dict(volume_mm3=round(P[k].volume, 1), W_bbox=[[round(c, 2) for c in (b.min.X, b.min.Y, b.min.Z)],
                                                               [round(c, 2) for c in (b.max.X, b.max.Y, b.max.Z)]])
    cb, pb = cut.bounding_box(), prn.bounding_box()
    rep['arm_alu']['cut_size'] = [round(cb.size.X, 2), round(cb.size.Y, 2), round(cb.size.Z, 2)]
    rep['gear_pla']['print_size'] = [round(pb.size.X, 2), round(pb.size.Y, 2), round(pb.size.Z, 2)]
    m_alu = P['arm_alu'].volume / 1000 * ALU
    m_pla = P['gear_pla'].volume / 1000 * PLA
    m_old = A.sector.volume / 1000 * PLA
    rep['mass_g'] = dict(arm_alu=round(m_alu, 2), gear_pla_solid=round(m_pla, 2), new_total=round(m_alu + m_pla, 2),
                         old_sector_solid=round(m_old, 2), old_sector_volume_mm3=round(A.sector.volume, 1),
                         note='PLA at 100 % infill (the gear and the old sector both print solid at 4-6 thick)')
    rep['gear_bolts_W_xz'] = GEAR_BOLTS
    rep['arm_dir'] = [round(c, 4) for c in ARM_DIR]
    # how far the new parts stray outside the old sector's envelope (they should not)
    old = A.sector
    for k in ('arm_alu', 'gear_pla'):
        extra = P[k] - old
        v = sum(s.volume for s in extra.solids()) if extra is not None else 0.0
        rep[k]['volume_outside_old_sector_mm3'] = round(v, 3)
    # the outline as cut (2D, for the picture and the CAM)
    rep['outline_W_xz'] = [[round(x, 3), round(z, 3)] for x, z in arm_outline()]
    rep['t_slots_W_x'] = [x for x, _ in Wg.ARM_SCREWS]
    json.dump(rep, open(os.path.join(HERE, 'parts.json'), 'w'), indent=1)
    # context meshes for the picture (scratch, not deliverables)
    ctx = os.environ.get('ARM_B_CTX')
    if ctx:
        os.makedirs(ctx, exist_ok=True)
        sw = A.swinging(Wg.TRAVEL)
        for k in ('block', 'turntable_sleeve', 'turntable_washer', 'head_screws', 'sector'):
            export_stl(sw[k], os.path.join(ctx, k + '.stl'), tolerance=0.05, angular_tolerance=0.3)
        for k in ('leaf', 'pinion24'):
            export_stl(A.base(Wg.BETA_IN)[k].moved(Wg.loc(np.linalg.inv(Wg.RY(Wg.BETA_IN)))), os.path.join(ctx, k + '.stl'),
                       tolerance=0.05, angular_tolerance=0.3)
        for k in ('arm_alu', 'gear_pla', 'gear_bolts', 'axis_screw', 'axis_nut', 'block_nuts'):
            export_stl(P[k], os.path.join(ctx, k + '.stl'), tolerance=0.02, angular_tolerance=0.2)
    print(json.dumps({k: v for k, v in rep.items() if k != 'outline_W_xz'}, indent=1))


# ---------------------------------------------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------------------------------------------
REPLACED = ('sector', 'turntable_screw')
# meant to touch: new-new, and new against the old parts it is bolted or clamped to
TOUCH = {('arm_alu', 'block'), ('arm_alu', 'gear_pla'), ('arm_alu', 'gear_bolts'), ('arm_alu', 'axis_screw'),
         ('arm_alu', 'block_nuts'), ('arm_alu', 'head_screws'), ('gear_pla', 'gear_bolts'), ('gear_pla', 'axis_screw'),
         ('gear_pla', 'turntable_sleeve'), ('axis_screw', 'turntable_sleeve'), ('axis_screw', 'turntable_washer'),
         ('axis_screw', 'axis_nut'), ('axis_nut', 'turntable_washer'), ('block_nuts', 'head_screws'),
         ('gear_bolts', 'axis_screw')}
TURN = {('gear_pla', 'pinion24'), ('gear_pla', 'leaf'), ('axis_screw', 'leaf'), ('axis_nut', 'leaf'),
        ('axis_nut', 'base_frame'), ('axis_screw', 'base_frame')}


def _row(a, b, sa, sb, C, **kw):
    if C.bbox_gap(sa, sb) > 3.0:
        return None
    d, v = C.clearance(sa, sb)
    tag = 'fixed' if ((a, b) in TOUCH or (b, a) in TOUCH) else 'turns' if ((a, b) in TURN or (b, a) in TURN) else ''
    return dict(kw, a=a, b=b, dist=round(d, 4), clash=round(v, 4), meant=tag)


_G = {}


def _init():
    import wings_check as C
    A = Wg.Parts()
    _G.update(C=C, A=A, P=new_parts(A))


def _task(job):
    """One pose: ('sw', s), ('base', beta) or ('mesh', beta)."""
    C, A, P = _G['C'], _G['A'], _G['P']
    kind, val = job
    names = sorted(P)
    rows = []
    if kind == 'new':
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                r = _row(a, b, P[a], P[b], C, group='new')
                if r:
                    rows.append(r)
    elif kind == 'sw':
        sw = {k: v for k, v in A.swinging(val).items() if k not in REPLACED}
        for a in names:
            for b, sb in sw.items():
                r = _row(a, b, P[a], sb, C, s=val)
                if r:
                    rows.append(r)
    elif kind in ('base', 'old'):
        M = Wg.loc(Wg.RY(val))
        base = A.base(val)
        src = P if kind == 'base' else {'sector': A.sector, 'turntable_screw': A.swinging(0)['turntable_screw']}
        for a, s0 in src.items():
            sa = s0.moved(M)
            for b, sb in base.items():
                r = _row(a, b, sa, sb, C, beta=val)
                if r:
                    rows.append(r)
    elif kind == 'mesh':
        p24 = A.pinion24.moved(Wg.loc(Wg.pinion24_mat(val)))
        res = {}
        for tag, g in (('new_gear', P['gear_pla']), ('old_sector', A.sector)):
            gg = g.moved(Wg.loc(Wg.RY(val)))
            d, v = C.clearance(gg, p24)
            held = all(C.clearance(gg, A.pinion24.moved(Wg.loc(Wg.pinion24_mat(val, phase=Wg.MESH['pinion24'] + dd))), False)[0] < 1e-6
                       for dd in (-3, 3))
            res[tag] = dict(dist=round(d, 3), clash=round(v, 3), in_mesh=held)
        rows = [dict(beta=round(val, 3), **res)]
    print(kind, round(val, 2), 'done', flush=True)
    return kind, rows


def check():
    from multiprocessing import Pool
    t0 = time.time()
    lo, hi = Wg.BETA_OUT - 6.0, Wg.BETA_IN + 6.0                     # the whole turn, out end to in end, 6 past each
    betas = sorted(set([round(float(b), 3) for b in np.linspace(lo, hi, 25)] +
                       [Wg.BETA_OUT, Wg.BETA_IN - Wg.SWING, Wg.BETA_IN]))
    mesh_b = sorted(set(betas + [round(Wg.beta_of(t), 3) for t in np.linspace(0, 2, 9)]))
    jobs = [('new', 0.0)] + [('sw', s) for s in (0.0, 6.0, Wg.TRAVEL)] + [('base', b) for b in betas] + \
        [('old', b) for b in betas] + [('mesh', b) for b in mesh_b]
    with Pool(8, initializer=_init) as pool:
        res = pool.map(_task, jobs, chunksize=1)
    rows_sw = [r for k, rr in res if k in ('new', 'sw') for r in rr]
    rows_base = [r for k, rr in res if k == 'base' for r in rr]
    rows_old = [r for k, rr in res if k == 'old' for r in rr]
    mesh = sorted([r for k, rr in res if k == 'mesh' for r in rr], key=lambda r: r['beta'])

    def least(rows):
        out = {}
        for r in rows:
            k = (r['a'], r['b'])
            if k not in out or r['dist'] < out[k]['dist'] or r['clash'] > out[k]['clash']:
                out[k] = r
        return {'%s | %s' % k: v for k, v in sorted(out.items())}
    unmeant = [r for r in rows_sw + rows_base if r['clash'] > 1e-3 and not r['meant']]
    new_base_least = least(rows_base)
    old_base_least = least(rows_old)
    compare = {}
    for k, v in new_base_least.items():
        a, b = k.split(' | ')
        oa = 'sector' if a in ('gear_pla', 'arm_alu', 'gear_bolts', 'block_nuts') else 'turntable_screw'
        o = old_base_least.get('%s | %s' % (oa, b))
        compare[k] = dict(new_least=v['dist'], new_clash=v['clash'], at_beta=v.get('beta'), meant=v['meant'],
                          old_part=oa, old_least=None if o is None else o['dist'])
    out = dict(when='2026-12-13', took_s=round(time.time() - t0, 1), betas=betas, s_values=[0.0, 6.0, Wg.TRAVEL],
               beta_out=Wg.BETA_OUT, beta_folded=Wg.BETA_IN - Wg.SWING, beta_in=Wg.BETA_IN,
               unmeant_clashes=unmeant, swinging_least=least(rows_sw), base_least_vs_old=compare,
               old_base_least=old_base_least, gear_mesh=mesh,
               not_in_mesh_new=[m['beta'] for m in mesh if not m['new_gear']['in_mesh']],
               not_in_mesh_old=[m['beta'] for m in mesh if not m['old_sector']['in_mesh']])
    json.dump(out, open(os.path.join(HERE, 'check_B.json'), 'w'), indent=1)
    print('took', out['took_s'])
    print('unmeant clashes:', len(unmeant))
    for r in unmeant[:20]:
        print('  ', r)
    print('not in mesh, new:', out['not_in_mesh_new'], ' old:', out['not_in_mesh_old'])
    for m in mesh:
        print('MESH', m)
    for k, v in out['swinging_least'].items():
        print('SW  ', k, v['dist'], v['clash'], v['meant'])
    for k, v in compare.items():
        print('BASE', k, v)


if __name__ == '__main__':
    {'build': build, 'check': check}[sys.argv[1] if len(sys.argv) > 1 else 'build']()
