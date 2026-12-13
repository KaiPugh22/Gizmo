"""
What-if A3 (2026-12-13): design A reworked for the 3 mm 6061 sheet Kai has plenty of. The arm is TWO 3 mm layers
(L1 next to the gear, L2 against the block's pocket wall), cut flat side by side from one blank in one setup; the half
gear is printed in PLA, made by slicing the old sector solid (B's idea: hub, bore and teeth exactly as now) plus A's
saddle that the arm sits 2 deep in. README.md beside this file has the why and the numbers.

    ~/.local/share/crown-cad/bin/python -I arm_A3.py build      parts -> step/ stl/ (making pose and W), parts.json, pic.npz
    ~/.local/share/crown-cad/bin/python -I arm_A3.py check      clash sweep + gear mesh -> check_A3.json
    ~/.local/share/crown-cad/bin/python -I arm_A3.py strength   section/beam numbers -> strength_A3.json
    ~/.local/share/crown-cad/bin/python -I arm_A3.py bolts      the grid search that placed the two gear screws
    ~/.local/share/crown-cad/bin/python -I arm_A3.py all        build, strength, check

Imports wings (and wings_check's helpers) read-only: nothing in them is changed, on disk or in memory. The old sector
is left out of the sets the new parts are checked against. W is her frame (wings.py): the turntable axis is parallel
to +y through TURNTABLE (x, z); the gear and the arm lie in the x-z plane, their thickness along y.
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
from build123d import (Box, Compound, Cylinder, Face, Kind, Location, Plane, Solid, export_step,  # noqa: E402
                       export_stl, extrude, offset)

# ---------------------------------------------------------------------------------------------------------------
# The numbers (README "The design")
# ---------------------------------------------------------------------------------------------------------------
AX = Wg.TURNTABLE                     # W (x, z) of the turntable axis (along W +y): (-33, -35)
SHEET = 3.0                           # 6061 sheet
L1_Y = (-4.4, -1.4)                   # layer 1, on the gear: the block's two M3 (y -3, shank -4.5..-1.5) run down its necks
L2_Y = (-1.4, 1.6)                    # layer 2, against the pocket's +y wall (y 2.0): no necks, so the screws' shanks stop
                                      # the arm going -y (0.1 off them); the countersinks and the turntable nut are in it
ROOT_R = 7.5                          # the arm's round end about the axis (A's; the old printed arm had 7.0)
TOP_X = (Wg.ARM_TOP_X[0], -11.1)      # -31..-11.1: the printed arm's top less 0.1 at +x, so the pocket's T20 corner
                                      # (R 1.59 at x -10.5, y 2.0) clears L2's top edge at y 1.6
TOP_Z = Wg.block_back_z(*Wg.ARM_TOP_X)   # -8: the pocket's ceiling, where the arm's top bears
TOP_H = Wg.ARM_TOP_H                  # 6: the top is full width this far down
NUT = dict(a=5.5, t=1.8)              # DIN 562 M3 square nut
WIN = dict(w=5.8, h=3.2, r=1.0, bridge=1.2, neck=3.6)   # A's window for it, T9 (R 1.0); the neck only in L1
TT_NUT = dict(af=5.5, t=2.4)          # the turntable screw's M3 hex nut (DIN 934) ...
TT_HEX = dict(af=Wg.NUT_AF, r=Wg.NUT_R)   # ... in a 5.9 hex window through L2, as T9 cuts it (R 1.0 corners)
CSK_D = Wg.CSK_D                      # 6.3, 90 deg countersinks for M3
HOLE_D = 3.4                          # M3 clearance
# the printed gear
GEAR_Y0 = Wg.SWING_GEAR['face'][0] - 10.0    # -11: her hub's underside, the print bed
POCKET_DEPTH = 2.0                    # L1 sits this deep in the gear (the shape lock)
RIM_TOP = L1_Y[0] + POCKET_DEPTH      # -2.4
POCKET_GAP = 0.1
SADDLE_WALL = 1.8                     # printed wall round L1's sides (offset of the arm outline)
SADDLE_ZMAX = Wg.BLOCK_BOSS - 1.0     # -23: the printed gear stays 1.0 under the oak block's back
INSERT = (4.0, 4.5)                   # M3 heat-set insert seat: diameter, depth (from L1's underside, y -4.4)
GEAR_SCREW_L = 10.0                   # M3 x 10 countersunk, L2's face (1.6) to the tip (-8.4): 4.0 into the insert
# the lightening window through both layers (B's idea), T1 (R 1.65 corners)
LIGHT = dict(z=(-20.6, -14.6), web=3.0, r=Wg.CORNER_R)
ALU, PLA, STEEL, OAK, BRASS = 2.70, 1.24, 7.85, 0.75, 8.5   # g/cm3
STALL_NMM = 184.0                     # MG90S stall 0.2 N.m on the 25T, x 23/25 on the turntable
OUT_DIR = HERE

# ---------------------------------------------------------------------------------------------------------------
# 2D (u, v) = W (x, z) faces on Plane.XY, and prisms along W +y
# ---------------------------------------------------------------------------------------------------------------
ROT = Location((0, 0, 0), (90, 0, 0))      # (u, v, w) -> W (u, -w, v)


def prism(face, y0, y1):
    """A face drawn in W (x, z) as (u, v), extruded to a prism from W y0 to y1."""
    return extrude(face, y1 - y0).moved(Location((0, 0, -y1))).moved(ROT)


def F(pts):
    return Wg.poly_face(pts)


def ff(s):
    if isinstance(s, Face):
        return s
    fs = s.faces()
    if len(fs) != 1:
        fs = sorted(fs, key=lambda f: -f.area)
    return fs[0]


def disc_pts(c, r, n=96):
    return Wg.circle_pts(c, r, n)


def rrect_pts(x0, z0, x1, z1, r, step=5.0):
    pts = []
    for cx, cz, a0 in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)):
        for a in np.arange(a0, a0 + 90.0 + 1e-6, step):
            pts.append((cx + r * math.cos(math.radians(a)), cz + r * math.sin(math.radians(a))))
    return pts


def hex_pts(c, af, r=0.0, step=10.0):
    """Hex, flats af apart, its corners rounded r (as T9 leaves them; r 0: sharp, for the nut)."""
    R = af / math.sqrt(3)
    pts = []
    for k in range(6):
        a0 = math.radians(30 + 60 * k)
        if r <= 0:
            pts.append((c[0] + R * math.cos(a0), c[1] + R * math.sin(a0)))
            continue
        d = R - 2 * r / math.sqrt(3)
        cc = (c[0] + d * math.cos(a0), c[1] + d * math.sin(a0))
        for a in np.arange(-30.0, 30.0 + 1e-6, step):
            aa = a0 + math.radians(a)
            pts.append((cc[0] + r * math.cos(aa), cc[1] + r * math.sin(aa)))
    return pts


def ycyl(x, z, r, y0, y1):
    return Solid.make_cylinder(r, y1 - y0, Plane(origin=(x, y0, z), z_dir=(0, 1, 0)))


def csk_cut(x, z, y_face):
    """Clearance hole and 90 deg countersink opening at the +y face y_face (head from +y)."""
    depth = (CSK_D - HOLE_D) / 2
    cone = Solid.make_cone(CSK_D / 2, HOLE_D / 2, depth, Plane(origin=(x, y_face, z), z_dir=(0, -1, 0)))
    return ycyl(x, z, HOLE_D / 2, y_face - 30, y_face + 0.01) + cone + ycyl(x, z, CSK_D / 2, y_face, y_face + 5)


def csk_screw(x, z, y_head, length, d=3.0, head=6.0):
    h = (head - d) / 2
    cone = Solid.make_cone(head / 2, d / 2, h, Plane(origin=(x, y_head, z), z_dir=(0, -1, 0)))
    return cone + ycyl(x, z, d / 2, y_head - length, y_head - h + 0.01)


# ---------------------------------------------------------------------------------------------------------------
# The outline and its features, W (x, z)
# ---------------------------------------------------------------------------------------------------------------
def arm_pts():
    x0, x1 = TOP_X
    return Wg.hull(disc_pts(AX, ROOT_R) + [(x0, TOP_Z - TOP_H), (x1, TOP_Z - TOP_H), (x1, TOP_Z), (x0, TOP_Z)])


def arm_face():
    """The arm's outline: A's (hull of r 7.5 round the axis and the 20 wide top, clipped off the fan servo's boss as the
    printed arm is), its one inside corner closed to R 1.65 as T1 leaves it."""
    f = ff(F(arm_pts()) & F(Wg.arm_clip()))
    return ff(Wg.rounded(f, Wg.CORNER_R))


def ceil_z():
    return TOP_Z - WIN['bridge']                      # -9.2: the window's ceiling


def window_pts(x):
    c = ceil_z()
    return rrect_pts(x - WIN['w'] / 2, c - WIN['h'], x + WIN['w'] / 2, c, WIN['r'])


def neck_pts(x):
    c = ceil_z()
    n = WIN['neck'] / 2
    return [(x - n, c - 0.5), (x + n, c - 0.5), (x + n, TOP_Z + 1.0), (x - n, TOP_Z + 1.0)]


def light_face():
    """The lightening window: the outline shrunk by LIGHT['web'], between LIGHT['z'], corners R 1.65 (T1)."""
    inner = ff(offset(arm_face(), -LIGHT['web'], kind=Kind.ARC))
    z0, z1 = LIGHT['z']
    band = F([(-120, z0), (120, z0), (120, z1), (-120, z1)])
    w = ff(inner & band)
    r = LIGHT['r']
    return ff(offset(ff(offset(w, -r, kind=Kind.ARC)), r, kind=Kind.ARC))


GEAR_BOLTS = [(-32.7, -26.8), (-24.9, -26.8)]   # W (x, z): M3 x 10 countersunk, L2 -> gear inserts (`bolts` found them)


# ---------------------------------------------------------------------------------------------------------------
# Parts, in W
# ---------------------------------------------------------------------------------------------------------------
def layer(which):
    """L1 (gear side) or L2 (pocket-wall side), as cut: one 3 mm piece of 6061."""
    y0, y1 = L1_Y if which == 1 else L2_Y
    body = prism(arm_face(), y0, y1)
    cut = []
    for x, _ in Wg.ARM_SCREWS:
        cut.append(window_pts(x))
        if which == 1:
            cut.append(neck_pts(x))
    for p in cut:
        body = body - prism(F(p), y0 - 1, y1 + 1)
    body = body - prism(light_face(), y0 - 1, y1 + 1)
    ax, az = AX
    if which == 1:
        body = body - ycyl(ax, az, HOLE_D / 2, y0 - 1, y1 + 1)                    # turntable screw
        for x, z in GEAR_BOLTS:
            body = body - ycyl(x, z, HOLE_D / 2, y0 - 1, y1 + 1)
    else:
        body = body - prism(F(hex_pts(AX, TT_HEX['af'], TT_HEX['r'])), y0 - 1, y1 + 1)   # the turntable nut, through
        for x, z in GEAR_BOLTS:
            body = body - csk_cut(x, z, y1)
    return body


def toothless_wedge(r=40.0):
    """W (x, z) wedge of the half gear's toothless arc (sector-local 214..344 deg), from the axis (A's)."""
    M = Wg.sector_mat()
    pts = [tuple(AX)]
    for a in np.linspace(214.0, 344.0, 40):
        p = M @ np.array([r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 0, 1])
        pts.append((p[0], p[2]))
    return F(pts)


def pinion_sweep(beta_lo=None, beta_hi=None, margin=0.4):
    """W (x, z) region the 25T's teeth sweep relative to the gear over the turntable's travel (6 past each end): an
    annulus sector from the 25T's tip circle's inner reach (24 - 13.45 - margin = 10.15) outward, over the half gear's
    local angles 180 - beta, widened by the tip circle's half angle. A superset of the true sweep."""
    lo = Wg.BETA_OUT - 6.0 if beta_lo is None else beta_lo
    hi = Wg.BETA_IN + 6.0 if beta_hi is None else beta_hi
    g = Wg.SWING_GEAR
    r_tip = g['module'] * g['pinion'] / 2 + g['module'] - g['tip_trim'] + margin
    cd = abs(Wg.HB_PINION_X)
    half = math.degrees(math.asin(r_tip / cd))
    a0, a1 = 180.0 - hi - half, 180.0 - lo + half
    M = Wg.sector_mat()
    pts = []
    for r, angs in ((cd - r_tip, np.linspace(a0, a1, 90)), (60.0, np.linspace(a1, a0, 90))):
        for a in angs:
            q = M @ np.array([r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 0, 1])
            pts.append((q[0], q[2]))
    return F(pts)


def saddle_face():
    """A's saddle round L1 (the outline + 1.8, below z -23, on the toothless side), kept out of the 25T's sweep: the
    25T's teeth reach r 10.05 from the axis near the ends of the travel, beside the toothless arc."""
    big = ff(offset(arm_face(), SADDLE_WALL, kind=Kind.ARC))
    below = F([(-120, -120), (120, -120), (120, SADDLE_ZMAX), (-120, SADDLE_ZMAX)])
    f = big & below & toothless_wedge()
    f = f - pinion_sweep()
    return ff(f)


def gear_print(old=None):
    """The old printed sector sliced (B): everything of it from her hub's underside (y -11) up to L1's underside
    (y -4.4) and below z -23, so the teeth, her hub, its 3.4 bore and the stub are exactly today's; plus A's saddle
    round L1 up to y -2.4; less the pocket L1 sits in (outline + 0.1) and the two insert seats."""
    old = Wg.sector_part() if old is None else old
    slab = Box(200, L1_Y[0] - GEAR_Y0, SADDLE_ZMAX + 150, align=None).moved(Location((-100, GEAR_Y0, -150)))
    body = old & slab
    body = body + prism(saddle_face(), GEAR_Y0, RIM_TOP)
    pocket = ff(offset(arm_face(), POCKET_GAP, kind=Kind.ARC))
    body = body - prism(pocket, L1_Y[0], 10.0)
    ax, az = AX
    body = body - ycyl(ax, az, HOLE_D / 2, -40, 40)                                    # the old bore, kept clear
    for x, z in GEAR_BOLTS:
        body = body - ycyl(x, z, INSERT[0] / 2, L1_Y[0] - INSERT[1], L1_Y[0] + 0.01)   # insert seat
        body = body - ycyl(x, z, 1.6, L1_Y[0] - INSERT[1] - 1.0, L1_Y[0])            # room past the screw's tip
    if hasattr(body, 'solids') and len(body.solids()) > 1:
        body = max(body.solids(), key=lambda s: s.volume)
    return body


def hardware():
    """The new loose parts: the square nuts in the windows, the turntable's hex nut, the two gear screws."""
    out = {}
    nuts = []
    c = ceil_z()
    dx = NUT['a'] / 2 - (WIN['w'] / 2 - WIN['r'])                # the nut's top corners rest on the window's R 1.0
    dz = WIN['r'] - math.sqrt(max(WIN['r'] ** 2 - dx ** 2, 0.0))
    zt = c - dz - 0.02
    for x, y in Wg.ARM_SCREWS:
        n = Box(NUT['a'], NUT['a'], NUT['t'], align=None).moved(Location((x - NUT['a'] / 2, y - NUT['a'] / 2, zt - NUT['t'])))
        nuts.append(n - Cylinder(1.5, 10, align=None).moved(Location((x, y, zt - 5))))
    out['arm_nuts'] = Compound(nuts)
    ax, az = AX
    y0 = L1_Y[1] + 0.02                                             # on L1, in L2's hex
    out['turntable_nut'] = prism(F(hex_pts(AX, TT_NUT['af'])), y0, y0 + TT_NUT['t']) - ycyl(ax, az, 1.5, -20, 20)
    out['gear_screws'] = Compound([csk_screw(x, z, L2_Y[1], GEAR_SCREW_L) for x, z in GEAR_BOLTS])
    return out


MADE = ('arm_L1', 'arm_L2', 'gear_print')
NEW = MADE + ('arm_nuts', 'turntable_nut', 'gear_screws')


def new_parts(old=None):
    d = dict(arm_L1=layer(1), arm_L2=layer(2), gear_print=gear_print(old))
    d.update(hardware())
    return d


def making(s, flip=False):
    """W -> the making pose: W +y up (L2 and the gear: their +y face up as cut/printed), dropped onto z = 0.
    L1 is cut either way up (it has only through features)."""
    s = s.moved(Location((0, 0, 0), (90, 0, 0)))          # Rx(90): W (x, y, z) -> (x, -z, y), so W +y is up
    bb = s.bounding_box()
    return s.moved(Location((-bb.min.X, -bb.min.Y, -bb.min.Z)))


# ---------------------------------------------------------------------------------------------------------------
# The gear screws: where the walls are thickest (README "Gear to arm")
# ---------------------------------------------------------------------------------------------------------------
def _dist_to_poly(p, pts):
    P = np.array(pts + [pts[0]], float)
    a, b = P[:-1], P[1:]
    ab = b - a
    t = np.clip(((p - a) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-12), 0, 1)
    q = a + t[:, None] * ab
    return float(np.min(np.linalg.norm(q - p, axis=1)))


def _inside(p, pts):
    x, y = p
    n, c = len(pts), False
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def bolt_walls(b, faces=None):
    """Walls round one gear screw at W (x, z) b: aluminium round L2's 6.3 countersink (to the outline, the hex
    window, the lightening window), and PLA round the 4.0 insert (to the saddle's edge, z -23, the bore)."""
    if faces is None:
        faces = _wall_faces()
    out_pts, hex_p, light_p, sad_p = faces
    p = np.array(b, float)
    if not (_inside(b, out_pts) and _inside(b, sad_p)):
        return dict(ok=False)
    r_csk, r_ins = CSK_D / 2, INSERT[0] / 2
    return dict(ok=True, alu_outline=_dist_to_poly(p, out_pts) - r_csk, alu_hex=_dist_to_poly(p, hex_p) - r_csk,
                alu_light=_dist_to_poly(p, light_p) - r_csk, pla_saddle=_dist_to_poly(p, sad_p) - r_ins,
                pla_bore=float(np.linalg.norm(p - np.array(AX))) - r_ins - HOLE_D / 2)


def _wall_faces():
    out_pts = Wg.wire_points(arm_face().outer_wire(), 0.2)
    hex_p = hex_pts(AX, TT_HEX['af'], TT_HEX['r'])
    light_p = Wg.wire_points(light_face().outer_wire(), 0.2)
    below = F([(-120, -120), (120, -120), (120, SADDLE_ZMAX), (-120, SADDLE_ZMAX)])
    foot = ff(F(Wg.arm_profile()) & F(Wg.arm_clip())) & below
    sad = ff(foot + saddle_face())
    sad_p = Wg.wire_points(sad.outer_wire(), 0.2)
    return out_pts, hex_p, light_p, sad_p


def bolts_search():
    faces = _wall_faces()
    cand = []
    for x in np.arange(-40.0, -18.0, 0.1):
        for z in np.arange(-31.0, -24.0, 0.1):
            w = bolt_walls((x, z), faces)
            if not w['ok']:
                continue
            m = min(w['alu_outline'], w['alu_hex'], w['alu_light'] - 0.5, w['pla_saddle'], w['pla_bore'])
            cand.append((round(m, 3), round(x, 2), round(z, 2), w))
    best = None
    cand.sort(key=lambda c: -c[0])
    top = cand[:4000]
    for i, a in enumerate(top):
        for b in top[i + 1:]:
            d = math.hypot(a[1] - b[1], a[2] - b[2])
            if d < 7.8:
                continue
            m = min(a[0], b[0])
            if best is None or m > best[0] + 1e-9 or (abs(m - best[0]) < 1e-9 and d > best[3]):
                best = (m, (a[1], a[2]), (b[1], b[2]), d)
    print('best pair: least wall %.2f at %s and %s, %.1f apart' % best)
    for p in (best[1], best[2]):
        print(p, {k: round(v, 2) for k, v in bolt_walls(p, faces).items() if k != 'ok'})
    print('in use:', GEAR_BOLTS)
    for p in GEAR_BOLTS:
        print(p, {k: round(v, 2) for k, v in bolt_walls(p, faces).items() if k != 'ok'})
    return best


# ---------------------------------------------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------------------------------------------
def tris_of(shape, tol=0.05, ang=0.3):
    verts, tris = shape.tessellate(tol, ang)
    return np.array([[(verts[i].X, verts[i].Y, verts[i].Z) for i in t] for t in tris], dtype=np.float32)


def face_xy(face):
    """A W (x, z) face as point loops: [outer, holes...]."""
    loops = [Wg.wire_points(face.outer_wire(), 0.15)]
    for w in face.inner_wires():
        loops.append(Wg.wire_points(w, 0.15))
    return loops


def build():
    A = Wg.Parts()
    old = A.sector
    P = new_parts(old)
    for d in ('step', 'stl'):
        os.makedirs(os.path.join(OUT_DIR, d), exist_ok=True)
    rep = {}

    def save(name, shape):
        export_step(shape, os.path.join(OUT_DIR, 'step', name + '.step'))
        export_stl(shape, os.path.join(OUT_DIR, 'stl', name + '.stl'), tolerance=0.01, angular_tolerance=0.1)

    poses = {}
    for k, v in P.items():
        save(k + '_W', v)
        bw = v.bounding_box()
        rep[k] = dict(W_bbox=[[round(c, 2) for c in (bw.min.X, bw.min.Y, bw.min.Z)],
                              [round(c, 2) for c in (bw.max.X, bw.max.Y, bw.max.Z)]])
        if k in MADE:
            m = making(v)
            poses[k] = m
            name = dict(arm_L1='arm_L1_3mm_cut_pose', arm_L2='arm_L2_3mm_cut_pose', gear_print='gear_print_pose')[k]
            save(name, m)
            bb = m.bounding_box()
            rep[k].update(volume_mm3=round(v.volume, 1), making_file=name,
                          making_size=[round(bb.max.X - bb.min.X, 2), round(bb.max.Y - bb.min.Y, 2),
                                       round(bb.max.Z - bb.min.Z, 2)])
    # the left wing's L2 (L1 is the same part turned over; the gear is printed mirrored)
    save('arm_L2_left_3mm_cut_pose', making(P['arm_L2'].mirror(Plane.YZ)))
    save('gear_print_left_print_pose', making(P['gear_print'].mirror(Plane.YZ)))
    save('all_new_parts_W', Compound([P[k] for k in NEW]))
    # mass
    hw_g = dict(arm_nuts=2 * 0.38, turntable_nut=0.33, gear_screws=2 * 0.50, inserts=2 * 0.33)
    mass = dict(arm_L1=P['arm_L1'].volume / 1000 * ALU, arm_L2=P['arm_L2'].volume / 1000 * ALU,
                gear_print=P['gear_print'].volume / 1000 * PLA)
    mass.update(hw_g)
    old_g = dict(sector=old.volume / 1000 * PLA, inserts=3 * 0.33)
    rep['mass_g'] = dict(new={k: round(v, 2) for k, v in mass.items()}, new_total=round(sum(mass.values()), 2),
                         new_without_hardware=round(mass['arm_L1'] + mass['arm_L2'] + mass['gear_print'], 2),
                         today={k: round(v, 2) for k, v in old_g.items()}, today_total=round(sum(old_g.values()), 2),
                         note='PLA solid (100 % infill), 6061 2.70; nuts/screws/inserts typical catalogue masses; '
                              'the block\'s two M3 x 10 and the turntable screw are there in both and left out')
    no_light = prism(arm_face(), 0, SHEET).volume / 1000 * ALU
    rep['mass_g']['lightening_window_saves_per_layer'] = round(no_light - mass['arm_L1'] - 0.0, 2) if False else \
        round(prism(light_face(), 0, SHEET).volume / 1000 * ALU, 2)
    rep['gear_bolts_W_xz'] = GEAR_BOLTS
    rep['gear_bolt_walls'] = [{k: round(v, 2) for k, v in bolt_walls(b).items() if k != 'ok'} for b in GEAR_BOLTS]
    rep['layers_y'] = dict(L1=L1_Y, L2=L2_Y)
    # how far the gear strays outside today's sector (it should only be the saddle)
    extra = P['gear_print'] - old
    rep['gear_print']['volume_outside_old_sector_mm3'] = round(sum(s.volume for s in extra.solids()), 1) if extra else 0.0
    # teeth identical? today's sector and the gear compared inside the toothed wedge (sector-local -14..212 deg, the
    # teeth's own -12..210 plus 2), outside r 9.8, up to y -7 (the 25T's top face): all the 25T can meet
    M = Wg.sector_mat()
    wpts = [tuple(AX)]
    for a_ in np.linspace(-14.0, 212.0, 120):
        q = M @ np.array([40 * math.cos(math.radians(a_)), 40 * math.sin(math.radians(a_)), 0, 1])
        wpts.append((q[0], q[2]))
    zone = prism(F(wpts), -12.0, -7.0) - ycyl(AX[0], AX[1], 9.8, -13, 3)      # the 25T spans W y -14.8..-7.0
    a, b = old & zone, P['gear_print'] & zone

    def vol(x):
        return sum(s.volume for s in x.solids()) if x is not None and x.solids() else 0.0
    rep['teeth_vs_today'] = dict(zone='toothed wedge, r > 9.8, y -12..-7 (the 25T reaches y -7.0)', today_mm3=round(vol(a), 3), gear_mm3=round(vol(b), 3),
                                 today_not_in_gear_mm3=round(vol(a - b), 4), gear_not_in_today_mm3=round(vol(b - a), 4))
    # 2D outlines (W x, z) for the picture and the CAM
    feats = {}
    feats['outline'] = Wg.wire_points(arm_face().outer_wire(), 0.15)
    feats['windows'] = [window_pts(x) for x, _ in Wg.ARM_SCREWS]
    feats['necks_L1'] = [neck_pts(x) for x, _ in Wg.ARM_SCREWS]
    feats['light'] = Wg.wire_points(light_face().outer_wire(), 0.15)
    feats['hex_L2'] = hex_pts(AX, TT_HEX['af'], TT_HEX['r'])
    feats['holes_L1'] = [[AX[0], AX[1], HOLE_D]] + [[x, z, HOLE_D] for x, z in GEAR_BOLTS]
    feats['csk_L2'] = [[x, z, HOLE_D, CSK_D] for x, z in GEAR_BOLTS]
    feats['saddle'] = Wg.wire_points(saddle_face().outer_wire(), 0.2)
    rep['features_W_xz'] = {k: (np.round(np.array(v, dtype=object if k in ('windows', 'necks_L1') else float), 3).tolist()
                                if k not in ('windows', 'necks_L1') else [np.round(np.array(w), 3).tolist() for w in v])
                            for k, v in feats.items()}
    rep['stock_layout'] = stock_layout(feats)
    with open(os.path.join(OUT_DIR, 'parts.json'), 'w') as f:
        json.dump(rep, f, indent=1)
    # triangles for the picture (W), plus context
    pic = {k: tris_of(v) for k, v in P.items()}
    sw = A.swinging(Wg.TRAVEL)
    for k in ('block', 'turntable_screw', 'turntable_sleeve', 'turntable_washer', 'head_screws'):
        pic['ctx_' + k] = tris_of(sw[k], 0.1)
    b = A.base(Wg.BETA_IN - Wg.SWING)
    Ms = Wg.loc(np.linalg.inv(Wg.RY(Wg.BETA_IN - Wg.SWING)))          # base parts into W at the folded pose
    for k in ('pinion24', 'leaf'):
        pic['ctx_' + k] = tris_of(b[k].moved(Ms), 0.1)
    pic['old_sector'] = tris_of(old, 0.1)
    for k, v in poses.items():
        pic['pose_' + k] = tris_of(v)
    np.savez_compressed(os.path.join(OUT_DIR, 'pic.npz'), **pic)
    sections(A=A, P=P)
    print(json.dumps({k: v for k, v in rep.items() if k not in ('features_W_xz',)}, indent=1))
    return rep


def sections(x_cut=-27.0, A=None, P=None):
    """Every part near the arm cut at W x = x_cut (through the left block screw), as (y, z) loops, for the picture."""
    A = Wg.Parts() if A is None else A
    P = new_parts(A.sector) if P is None else P
    sw = A.swinging(Wg.TRAVEL)
    shapes = dict(P)
    for k in ('block', 'head_screws'):
        shapes['ctx_' + k] = sw[k]
    shapes['old_sector'] = A.sector
    out = {}
    for k, v in shapes.items():
        sl = v & Box(0.02, 200, 200, align=None).moved(Location((x_cut - 0.01, -100, -100)))
        loops = []
        for f in (sl.faces() if sl is not None else []):
            if abs(f.normal_at().X) < 0.999 or f.center().X < x_cut:
                continue
            for i, w in enumerate([f.outer_wire()] + list(f.inner_wires())):
                pts = []
                for e in w.order_edges():
                    n = max(2, int(e.length / 0.2))
                    for j in range(n):
                        q = e.position_at(j / n)
                        pts.append((round(q.Y, 3), round(q.Z, 3)))
                loops.append(dict(outer=i == 0, pts=pts))
        if loops:
            out[k] = loops
    with open(os.path.join(OUT_DIR, 'pic_sections.json'), 'w') as fh:
        json.dump(dict(x=x_cut, parts=out), fh)
    return out


def stock_layout(feats):
    """Both wings' four layers on one 3 mm blank (L1 x 2, L2 right, L2 left = L2 mirrored), cut-pose coordinates:
    X = W x, Y = -W z (as `making` turns them), each part's box from 0. Gaps for T1's outline (3.175) and the
    clamps."""
    P = np.array(feats['outline'])
    w, h = P[:, 0].max() - P[:, 0].min(), P[:, 1].max() - P[:, 1].min()
    gap, margin = 7.0, 10.0          # T1's channel (3.2) plus 3.8 of skin between parts; 10 round the edge for clamps
    slots = [('L1 (right; turned over = left)', 0, 0, False), ('L2 right', 1, 0, False),
             ('L1 (left)', 0, 1, False), ('L2 left (mirrored)', 1, 1, True)]
    out = []
    for name, i, j, mirror in slots:
        out.append(dict(part=name, x0=round(margin + i * (w + gap), 2), y0=round(margin + j * (h + gap), 2),
                        mirrored=mirror))
    return dict(blank=[round(2 * margin + 2 * w + gap, 1), round(2 * margin + 2 * h + gap, 1), SHEET],
                one_wing_blank=[round(2 * margin + 2 * w + gap, 1), round(2 * margin + h, 1), SHEET],
                part_box=[round(w, 2), round(h, 2)], gap=gap, margin=margin, parts=out)


# ---------------------------------------------------------------------------------------------------------------
# Strength and stiffness (README "Stiff and strong enough")
# ---------------------------------------------------------------------------------------------------------------
E = dict(alu=69000.0, pla=3200.0)        # MPa; printed PLA, 100 % infill, along the layers (filament ~3.5 GPa)
G = dict(alu=26000.0, pla=1200.0)
YIELD = dict(alu=240.0, pla=45.0)        # 6061-T6 (275 nominal; 240 taken), printed PLA in-layer tension


def chord_lengths(loops, p0, d, n):
    """Total material length along the line p0 + t n (n unit, perpendicular to the arm's axis d) through the face
    given as loops (outer, holes...), and the centroid offset of that material along n."""
    segs = []
    for k, L in enumerate(loops):
        L = np.asarray(L, float)
        ts = []
        for a, b in zip(L, np.roll(L, -1, axis=0)):
            # intersection of segment ab with the line: (a + s (b - a) - p0) . d = 0
            da, db = (a - p0) @ d, (b - p0) @ d
            if (da > 0) != (db > 0):
                s = da / (da - db)
                q = a + s * (b - a)
                ts.append((q - p0) @ n)
        ts.sort()
        segs.append([(ts[i], ts[i + 1]) for i in range(0, len(ts) - 1, 2)])
    # outer minus holes
    pieces = list(segs[0])
    for hole in segs[1:]:
        new = []
        for a, b in pieces:
            cur = [(a, b)]
            for h0, h1 in hole:
                nxt = []
                for c0, c1 in cur:
                    if h1 <= c0 or h0 >= c1:
                        nxt.append((c0, c1))
                        continue
                    if h0 > c0:
                        nxt.append((c0, h0))
                    if h1 < c1:
                        nxt.append((h1, c1))
                cur = nxt
            new += cur
        pieces = new
    return pieces


def section_props(pieces, t, mat, bonded=True, layers=1):
    """Plate sections: pieces along the in-plane width, thickness t (total), E/G of mat. Returns EI in plane, EI out of
    plane, GJ (torsion about the arm's axis), area."""
    w = sum(b - a for a, b in pieces)
    if w <= 0:
        return dict(w=0, EI_in=0, EI_out=0, GJ=0, A=0, I_in=0, c_max=0, w_max=0, I_out_layer=0, J_layer=0, t_layer=t)
    c = sum((b * b - a * a) / 2 for a, b in pieces) / w
    I_in = sum(t * ((b - c) ** 3 - (a - c) ** 3) / 3 for a, b in pieces)
    tl = t / layers
    if bonded:
        I_out = w * t ** 3 / 12
    else:
        I_out = layers * w * tl ** 3 / 12

    def J_rect(b, h):            # St Venant, b >= h
        b, h = max(b, h), min(b, h)
        return b * h ** 3 * (1 / 3 - 0.21 * h / b * (1 - h ** 4 / (12 * b ** 4)))
    th = t if bonded else tl
    J = sum(J_rect(b - a, th) for a, b in pieces) * (1 if bonded else layers)
    c_max = max(max(abs(a - c), abs(b - c)) for a, b in pieces)
    w_max = max(b - a for a, b in pieces)
    return dict(w=w, EI_in=E[mat] * I_in, EI_out=E[mat] * I_out, GJ=G[mat] * J, A=w * t, I_in=I_in, c_max=c_max,
                w_max=w_max, I_out_layer=I_out if bonded else w * tl ** 3 / 12, J_layer=J / (1 if bonded else layers),
                t_layer=tl if not bonded else t)


def swinging_mass(A):
    """Mass and centre of mass of everything that rides on the turntable, less the sector (W, fan folded s 12 and
    spread s 0). Densities by part; the MG90S as its catalogue 13.4 g at its model's centroid."""
    dens = dict(block=OAK, cap=ALU, rack_plate=ALU, cassette_spacer=PLA, cassette_clamp=PLA, carriage_bolts=STEEL,
                pinion16=PLA, turntable_screw=STEEL, turntable_sleeve=BRASS, turntable_washer=STEEL,
                head_screws=STEEL)
    out = {}
    for s in (0.0, Wg.TRAVEL):
        sw = A.swinging(s)
        m_tot, mc = 0.0, np.zeros(3)
        parts = {}
        for k, v in sw.items():
            if k == 'sector':
                continue
            if k == 'spread_servo':
                m = 13.4
            else:
                d = dens.get(k)
                if d is None:
                    d = ALU if k.startswith(('blade_', 'cam_')) else STEEL if k.startswith(('follower_', 'column_')) \
                        else BRASS if k == 'pivot_bearings' else PLA if 'spacer' in k else STEEL
                m = v.volume / 1000 * d
            c = v.center()
            m_tot += m
            mc += m * np.array([c.X, c.Y, c.Z])
            parts[k] = round(m, 2)
        out['s%g' % s] = dict(mass_g=round(m_tot, 1), com_W=np.round(mc / m_tot, 2).tolist(), parts=parts)
    return out


def strength():
    A = Wg.Parts()
    old = A.sector
    wm = swinging_mass(A)
    # the arm's axis: from the turntable axis to the middle of the two block screws at the arm's top
    p_ax = np.array(AX, float)
    p_top = np.array([np.mean([x for x, _ in Wg.ARM_SCREWS]), TOP_Z])
    d = (p_top - p_ax) / np.linalg.norm(p_top - p_ax)
    n = np.array([d[1], -d[0]])
    L_top = float(np.linalg.norm(p_top - p_ax))
    load_s = float((np.array([np.mean([x for x, _ in Wg.ARM_SCREWS]), ceil_z() - WIN['h'] / 2]) - p_ax) @ d)  # the nuts
    s_free = ((SADDLE_ZMAX - AX[1]) / d[1], (ceil_z() - WIN['h'] - AX[1]) / d[1])  # saddle top .. the windows' floor
    # faces: new layers (outline less windows, light, hex/holes), old arm (outline with its insert holes, full 12.5)
    new_loops = {}
    f = arm_face()
    base = [Wg.wire_points(f.outer_wire(), 0.15)]
    holes_common = [window_pts(x) for x, _ in Wg.ARM_SCREWS] + [Wg.wire_points(light_face().outer_wire(), 0.15)]
    new_loops['L1'] = base + holes_common + [disc_pts(AX, HOLE_D / 2, 48)] + [disc_pts(b, HOLE_D / 2, 48) for b in GEAR_BOLTS]
    new_loops['L2'] = base + holes_common + [hex_pts(AX, TT_HEX['af'], TT_HEX['r'])] + [disc_pts(b, CSK_D / 2, 48) for b in GEAR_BOLTS]
    of = ff(F(Wg.arm_profile()) & F(Wg.arm_clip()))
    old_loops = [Wg.wire_points(of.outer_wire(), 0.15), disc_pts(AX, 1.7, 48)]
    # stations: from the hub's edge (r 5.8, where her hub and the arm meet) to the arm's top
    ss = np.arange(5.8, L_top - 0.05, 0.1)
    rows = []
    for s in ss:
        p0 = p_ax + s * d
        lo_old = chord_lengths(old_loops, p0, d, n)
        # the 2 x 3 stack: worse of L1 and L2 at each station (they differ only round the holes)
        pr1 = chord_lengths(new_loops['L1'], p0, d, n)
        pr2 = chord_lengths(new_loops['L2'], p0, d, n)
        w1, w2 = sum(b - a for a, b in pr1), sum(b - a for a, b in pr2)
        pr = pr1 if w1 <= w2 else pr2
        rows.append(dict(s=round(float(s), 2), old=section_props(lo_old, 12.5, 'pla'),
                         bonded=section_props(pr, 2 * SHEET, 'alu', True, 2),
                         unbonded=section_props(pr, 2 * SHEET, 'alu', False, 2),
                         one3=section_props(pr, SHEET, 'alu', True, 1),
                         five=section_props(pr, 5.0, 'alu', True, 1), w_new=min(w1, w2)))
    ds = 0.1

    def compliance(key, prop, s_load, moment=False):
        """Beam from the hub edge (clamped) to s_load: rotation per N.mm (moment) or deflection per N (force)."""
        c = 0.0
        for r in rows:
            if r['s'] > s_load:
                break
            EI = r[key][prop]
            if EI <= 0:
                continue
            arm = 1.0 if moment else (s_load - r['s'])
            c += arm * arm * ds / EI if not moment else ds / EI
        return c
    cases = ('old', 'bonded', 'unbonded', 'one3', 'five')
    stiff = {}
    for key in cases:
        stiff[key] = dict(k_in_N_per_mm=1 / compliance(key, 'EI_in', load_s), k_out_N_per_mm=1 / compliance(key, 'EI_out', load_s),
                          k_torsion_Nmm_per_rad=1 / compliance(key, 'GJ', load_s, moment=True),
                          k_out_moment_Nmm_per_rad=1 / compliance(key, 'EI_out', load_s, moment=True))
    ratio = {key: {k: round(stiff[key][k] / stiff['old'][k], 2) for k in stiff['old']} for key in cases if key != 'old'}
    # loads at the arm's top from the wing (3 g in any direction) and the stall torque
    g = 9.81e-3                     # N per g
    jolt = 3.0
    st = {}
    for sk, w in wm.items():
        m, com = w['mass_g'], np.array(w['com_W'])
        # the wing's load acts at its CoM; take it to the arm's section at station s: moment of F about the section's
        # centre point (x, y_mid, z), components along the arm's axis (torsion), across it in plane (out-of-plane
        # bending: the moment's in-plane component normal to the axis) and about y (in-plane bending)
        res = []
        for r in rows[::5]:
            s = r['s']
            if not (s_free[0] <= s <= s_free[1]):
                continue
            p0 = p_ax + s * d
            c3 = np.array([p0[0], -1.4, p0[1]])
            arm_v = com - c3
            worst = dict(sigma_bonded=0, sigma_unbonded=0, sigma_old=0, tau_bonded=0, tau_unbonded=0, tau_old=0)
            for F_dir in ([1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]):
                Fv = np.array(F_dir, float) * m * g * jolt
                M = np.cross(arm_v, Fv)
                d3, n3 = np.array([d[0], 0, d[1]]), np.array([n[0], 0, n[1]])
                T = abs(M @ d3)                                 # torsion about the arm's axis
                M_out = abs(M @ n3)                             # out-of-plane bending
                M_in = abs(M[1]) + STALL_NMM                    # in-plane bending, plus the servo's stall on the gear
                for key, nl in (('bonded', 1), ('unbonded', 2), ('old', 1)):
                    pr = r[key]
                    if pr['w'] <= 0:
                        continue
                    tl = pr['t_layer']
                    sig = (M_out / nl) * (tl / 2) / pr['I_out_layer'] + (M_in / nl) * pr['c_max'] / (pr['I_in'] / (1 if key != 'unbonded' else 2)) \
                        + np.linalg.norm(Fv) / pr['A']
                    worst['sigma_' + key] = max(worst['sigma_' + key], sig)
                    h_ = min(tl, pr['w_max'])                       # St Venant: tau = T h / J, h the shorter side
                    tau = (T / nl) * h_ / pr['J_layer'] if pr['J_layer'] > 0 else 0.0
                    worst['tau_' + key] = max(worst['tau_' + key], tau)
            res.append(dict(s=s, **{k: round(v, 2) for k, v in worst.items()}))
        st[sk] = dict(peak=max(res, key=lambda r: r['sigma_unbonded']), peak_old=max(res, key=lambda r: r['sigma_old']))
    # what the stiffness means: the fan's tip moves this much (rigid wing, the arm's flex only) under 3 g out of plane
    wing_tip = np.array([Wg.BLADE_LENGTH, 0, 9.0])       # roughly the middle blade's tip, W
    tip_lever = float(np.linalg.norm(np.array([wing_tip[0] - p_top[0], wing_tip[2] - p_top[1]])))
    m = wm['s0']['mass_g']
    com = np.array(wm['s0']['com_W'])
    lever_com = float(np.linalg.norm(np.array([com[0] - p_ax[0], com[2] - p_ax[1]])))
    Mw = m * g * jolt * lever_com
    # torsion about the arm's axis: the worst 3 g direction's moment component along it, at the hub
    d3 = np.array([d[0], 0, d[1]])
    arm_v = com - np.array([p_ax[0], -1.4, p_ax[1]])
    Tw = max(abs(np.cross(arm_v, np.array(F_, float) * m * g * jolt) @ d3)
             for F_ in ([1, 0, 0], [0, 1, 0], [0, 0, 1]))
    tip = {}
    for key in cases:
        th = Mw / stiff[key]['k_out_moment_Nmm_per_rad']
        tt = Tw / stiff[key]['k_torsion_Nmm_per_rad']
        tip[key] = dict(bending_deg=round(math.degrees(th), 4), torsion_deg=round(math.degrees(tt), 4),
                        tip_mm=round(math.hypot(th, tt) * tip_lever, 3))
    tip_note = dict(moment_out_Nmm=round(Mw, 1), torsion_Nmm=round(Tw, 1),
                    note='rigid wing, only the arm flexing, between the hub edge and the nuts; both moments applied at '
                         'once (an upper bound: no one 3 g direction gives both)')
    # the fixed numbers (README)
    clamp = 300.0                                                     # N per M3 snugged in oak or into an insert
    nut_bearing = (TT_NUT['af'] ** 2 * math.sqrt(3) / 2 - math.pi * 1.7 ** 2)
    out = dict(assumptions=dict(E_MPa=E, G_MPa=G, yield_MPa=YIELD, jolt_g=jolt, stall_on_turntable_Nmm=184.0,
                                beam='clamped at the hub edge (r 5.8 from the axis), load at the square nuts '
                                     '(%.1f along the arm); sections cut square to the axis from the turntable axis to '
                                     'the block screws\' mid point; the worse of L1/L2 at each station; PLA of the '
                                     'gear round the new arm\'s foot ignored (it only adds)' % load_s),
               wing=wm, arm_axis=dict(dir=np.round(d, 4).tolist(), length_to_top=round(L_top, 2), load_at=round(load_s, 2)),
               stiffness=stiff, ratio_to_today=ratio,
               free_span_s=[round(v, 2) for v in s_free],
               least_section_free_span_mm2=dict(
                   old=min((round(r['old']['w'] * 12.5, 1), r['s']) for r in rows if s_free[0] <= r['s'] <= s_free[1]),
                   new_stack=min((round(r['w_new'] * 2 * SHEET, 1), r['s']) for r in rows if s_free[0] <= r['s'] <= s_free[1])),
               stress_3g_plus_stall=st, fan_tip_under_3g=dict(lever_mm=round(tip_lever, 1), **tip_note, **tip),
               turntable_nut_on_L1_MPa_at_1000N=round(1000 / nut_bearing, 1),
               square_nut_on_bridges_MPa_at_clamp=round(clamp / (2 * 0.8 * (NUT['a'] - 1.4)), 1),
               profile=[dict(s=r['s'], w_old=round(r['old']['w'], 2), w_new=round(r['w_new'], 2)) for r in rows[::10]])
    with open(os.path.join(OUT_DIR, 'strength_A3.json'), 'w') as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ('profile', 'wing')}, indent=1))
    print(json.dumps({k: dict(mass_g=v['mass_g'], com_W=v['com_W']) for k, v in wm.items()}))
    return out


# ---------------------------------------------------------------------------------------------------------------
# Checks (wings_check's helpers, read-only)
# ---------------------------------------------------------------------------------------------------------------
def _wc():
    import importlib.util
    spec = importlib.util.spec_from_file_location('wings_check_ro', os.path.join(WINGS, 'wings_check.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)          # defines functions only; its OUT is never written from here
    return m


# Intended contacts, as wings_check treats the sector's: the sector's pairs carried over to the parts that take its
# place, and the new joints between them (README "Checks").
SECTOR_LIKE = ('arm_L1', 'arm_L2', 'gear_print')
INTENDED = {
    # fixed together, as ('block', 'sector') and ('sector', 'head_screws') in wings_check.FIXED_TOGETHER
    ('arm_L1', 'block'): 'the arm\'s top on the pocket ceiling', ('arm_L2', 'block'): 'the arm\'s top on the pocket ceiling',
    ('arm_L1', 'head_screws'): 'the block\'s M3 down L1\'s neck', ('arm_L2', 'head_screws'): 'the block\'s M3 shank on L2\'s face (the -y stop)',
    ('arm_L1', 'arm_L2'): 'the two layers, face to face', ('arm_L1', 'gear_print'): 'L1 in the gear\'s pocket',
    ('arm_L2', 'gear_print'): 'L2 on the gear (should not touch)',
    ('arm_L1', 'arm_nuts'): 'square nuts on the bridges', ('arm_L2', 'arm_nuts'): 'square nuts on the bridges',
    ('arm_nuts', 'head_screws'): 'thread (modelled plain)',
    ('arm_L1', 'turntable_nut'): 'the nut bears on L1', ('arm_L2', 'turntable_nut'): 'the nut in L2\'s hex',
    ('turntable_nut', 'turntable_screw'): 'thread (modelled plain)',
    ('arm_L2', 'gear_screws'): 'countersunk heads', ('arm_L1', 'gear_screws'): 'shanks through',
    ('gear_print', 'gear_screws'): 'into the inserts (seats modelled 4.0)',
    # sliding, as ('sector', 'turntable_screw'), ('sector', 'turntable_sleeve') in wings_check.SLIDING
    ('gear_print', 'turntable_screw'): 'the screw in the old 3.4 bore', ('gear_print', 'turntable_sleeve'): 'the hub on the sleeve',
    ('arm_L1', 'turntable_screw'): 'the screw through L1\'s 3.4', ('arm_L2', 'turntable_screw'): 'in the hex',
    ('arm_L1', 'turntable_sleeve'): '', ('gear_print', 'turntable_washer'): '',
    # turns on, as ('sector', 'pinion24'), ('sector', 'leaf') in wings_check.TURNS_ON (the mesh is checked apart)
    ('gear_print', 'pinion24'): 'the mesh', ('gear_print', 'leaf'): 'the hub on the leaf (0.4 of play)',
}


def intended(a, b):
    return (a, b) in INTENDED or (b, a) in INTENDED


def swinging_new(A, P, s):
    sw = A.swinging(s)
    sw.pop('sector')
    sw.update({k: P[k] for k in NEW})
    return sw


def chunk_internal(svals):
    wc = _wc()
    A = Wg.Parts()
    P = new_parts(A.sector)
    rows = []
    for s in svals:
        sw = swinging_new(A, P, s)
        for a in NEW:
            for b in sorted(sw):
                if b == a or (b in NEW and NEW.index(b) < NEW.index(a)):
                    continue
                if wc.bbox_gap(sw[a], sw[b]) > 3.0:
                    continue
                d, v = wc.clearance(sw[a], sw[b])
                rows.append(dict(s=round(s, 2), a=a, b=b, dist=round(d, 4), clash=round(v, 4), intended=intended(a, b)))
    return rows


def chunk_base(betas):
    wc = _wc()
    A = Wg.Parts()
    P = new_parts(A.sector)
    Mb = Wg.loc(Wg.T_base())
    rows, mesh = [], []
    for beta in betas:
        Ms = Wg.loc(Wg.swing_mat(beta))
        bs = {k: v.moved(Mb) for k, v in A.base(beta).items()}
        for a in NEW:
            sa = P[a].moved(Ms)
            for b, sb in bs.items():
                if wc.bbox_gap(sa, sb) > 3.0:
                    continue
                d, v = wc.clearance(sa, sb)
                rows.append(dict(beta=round(beta, 2), a=a, b=b, dist=round(d, 4), clash=round(v, 4), intended=intended(a, b)))
        # the gear mesh as wings_check.gear_mesh: in W, the gear at RY(beta), the 25T at pinion24_mat(beta); clear,
        # and held (turned 3 deg either way the 25T hits a tooth). Today's sector alongside, pose for pose.
        row = dict(beta=round(beta, 2))
        for name, part in (('gear', P['gear_print']), ('today', A.sector)):
            g = part.moved(Wg.loc(Wg.RY(beta)))
            d1, v1 = wc.clearance(g, A.pinion24.moved(Wg.loc(Wg.pinion24_mat(beta))))
            held = all(wc.clearance(g, A.pinion24.moved(Wg.loc(Wg.pinion24_mat(beta, phase=Wg.MESH['pinion24'] + dd))),
                                    False)[0] < 1e-6 for dd in (-3, 3))
            row[name] = dict(dist=round(d1, 4), overlap_mm3=round(v1, 4), in_mesh=held)
        mesh.append(row)
    return rows, mesh


def check():
    from multiprocessing import Pool
    t0 = time.time()
    lo, hi = Wg.BETA_OUT - 6.0, Wg.BETA_IN + 6.0
    n = int(math.ceil((hi - lo) / 6.0)) + 1
    betas = sorted(set([round(float(b), 3) for b in np.linspace(lo, hi, n)] +
                       [Wg.BETA_OUT, Wg.BETA_IN - Wg.SWING, Wg.BETA_IN]))
    chunks = [betas[k::8] for k in range(8)]
    with Pool(9) as pool:
        ri = pool.apply_async(chunk_internal, ([0.0, 6.0, 12.0],))
        rb = pool.map(chunk_base, chunks)
        internal = ri.get()
    base = sorted((r for c, _ in rb for r in c), key=lambda r: (r['a'], r['b'], r['beta']))
    mesh = sorted((m for _, c in rb for m in c), key=lambda r: r['beta'])

    def least(rows):
        m = {}
        for r in rows:
            k = (r['a'], r['b'])
            if k not in m or r['dist'] < m[k]['dist'] or r['clash'] > m[k]['clash']:
                m[k] = r
        return sorted(m.values(), key=lambda r: r['dist'])
    clashes = [r for r in internal + base if r['clash'] > 1e-3]
    unintended_touch = [r for r in least(internal) + least(base) if r['dist'] < 1e-6 and not r['intended']]
    mesh_sum = dict(
        gear_least_dist=min(r['gear']['dist'] for r in mesh), gear_max_overlap_mm3=max(r['gear']['overlap_mm3'] for r in mesh),
        today_max_overlap_mm3=max(r['today']['overlap_mm3'] for r in mesh),
        max_overlap_beyond_today_mm3=round(max(r['gear']['overlap_mm3'] - r['today']['overlap_mm3'] for r in mesh), 4),
        gear_not_in_mesh=[r['beta'] for r in mesh if not r['gear']['in_mesh']],
        today_not_in_mesh=[r['beta'] for r in mesh if not r['today']['in_mesh']])
    out = dict(beta_range=[lo, hi], beta_step=round((hi - lo) / (n - 1), 3), poses=len(betas), betas=betas,
               s_values=[0, 6, 12], clashes=clashes, unintended_touch=unintended_touch, mesh_summary=mesh_sum,
               internal_least=least(internal), base_least=least(base), mesh=mesh, seconds=round(time.time() - t0, 1))
    with open(os.path.join(OUT_DIR, 'check_A3.json'), 'w') as f:
        json.dump(out, f, indent=1)
    print(json.dumps(dict(clashes=clashes, unintended_touch=unintended_touch, mesh_summary=mesh_sum,
                          internal_least=out['internal_least'][:30], base_least=out['base_least'][:16],
                          seconds=out['seconds']), indent=1))
    return out


def on_mains_or_charged(minimum=15):
    """pmset: True on AC, or on battery above `minimum` %."""
    import subprocess
    t = subprocess.run(['pmset', '-g', 'batt'], capture_output=True, text=True).stdout
    if "'AC Power'" in t:
        return True
    import re
    m = re.search(r'(\d+)%', t)
    return bool(m) and int(m.group(1)) >= minimum


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what == 'bolts':
        bolts_search()
    if what == 'sections':
        sections()
    if what in ('build', 'all'):
        build()
    if what in ('strength', 'all'):
        strength()
    if what in ('check', 'all'):
        if not on_mains_or_charged():
            sys.exit('on battery under 15 %: not starting the check')
        check()
