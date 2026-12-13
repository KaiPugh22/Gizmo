"""The eye's yaw rod with an M2 screw at each end instead of the snap heads. Usage:
    ~/.local/share/crown-cad/bin/python -I yaw_rod_bolted.py          (build123d)
writes ../eye_links/:
    yaw_rod_bolted.step       the rod, its M2 x 8 and M2 x 6 screws, both washers and both nuts, eye frame, at rest (master)
    yaw_rod_bolted.stl        the rod alone, eye frame
    yaw_rod_bolted_print.stl  the rod as it prints: its top face (z -6.7) on the bed
    yaw_rod_bolted.json       the numbers, for the check

Design, reasons and assembly: ../docs/yaw-rod-bolted.md. The rod's body is the v3 rod's (third_eye_compact.py,
stage4_servos, "the rod"); the names in the comments are the constants there. The crank and the gimbal are unchanged.
"""
import json
import math
import os

from build123d import (Box, Compound, Location, Plane, Polygon, Solid, Vector, export_step, export_stl, extrude)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'eye_links'))

# --- the eye (third_eye_compact.py and eye_links_alu.py) -----------------------------------------------------
YAW_C, YAW_CRANK_R, YAW_PSI = (36.0, -12.0), 9.2, 88.0
CB = (YAW_C[0] + YAW_CRANK_R * math.cos(math.radians(YAW_PSI)),
      YAW_C[1] + YAW_CRANK_R * math.sin(math.radians(YAW_PSI)))
CRANK_Z = (-12.4, -10.4)            # the 2 mm aluminium crank (eye_links_alu.py)
CRANK_HOLE_D = 3.30                 # CRANK_BALL_D, as cut
LEVER_Z = -9.2                      # -YAW_LEVER
LEVER_Y = (-0.8, 0.8)               # the gimbal's lever plate
LEVER_HOLE_D = 3.19                 # measured on print/eye_fix/build_master/core_native.stl
LINK_T, BAR_H = 1.6, 3.6            # LINK_T, the bar's 3.6
ROD_LINK_Y = -3.7                   # YAW_LINK_Y
DISC_R = 3.3
CRANK_CLEAR_R = 5.5               # the bar is cut back to the disc's underside within this of the crank ball

# --- the bolted rod ------------------------------------------------------------------------------------------
TOP_Z = -6.7                        # the rod's flat top: crank disc, lever disc and bar all end here (print bed)
CRANK_DISC_Z = (-9.4, TOP_Z)        # was -9.4 .. -7.8
LEVER_DISC_Y = (-4.8, ROD_LINK_Y + LINK_T)   # was -3.7 .. -2.1
NECK_R = 1.4                        # hollow neck either side of each ball
BORE_D = 2.1                        # M2 clearance through each pin
TIP_GAP = 0.7                       # pin tip past the far face of the crank / lever
CRANK_BALL = dict(r=1.62, z=sum(CRANK_Z) / 2)   # 0.03 a side in the 3.30 hole, centred in the plate
LEVER_BALL = dict(r=1.57, y=0.0)                # the v3 ball, 0.01 a side in the 3.19 hole
CRANK_ROOT = dict(r=2.25, z0=CRANK_DISC_Z[0], z1=CRANK_Z[1] + 0.15)   # cone from the disc to the neck
LEVER_ROOT = dict(r=2.45, y0=LEVER_DISC_Y[1], y1=LEVER_Y[0] - 0.15)
NUT_AF, NUT_H, POCKET_AF, POCKET_D = 4.0, 1.6, 4.05, 1.7      # M2 nut (ISO 4032), pressed into a hex pocket
CRANK_POCKET_D = 2.1               # the crank end's nut sits 0.5 under the rod's top, so the M2 x 6 ends inside it
CRANK_FLAT_Y = 2.6                 # the crank disc is cut flat this far from the ball's centre on the +y side
WASHER = dict(od=4.5, id=2.2, t=0.3)                          # M2 washer, DIN 433
SCREW = dict(L=8.0, L_crank=6.0, head_r=1.9, head_h=2.0, r=1.0)   # M2 x 8 (lever) and M2 x 6 (crank), ISO 4762

CRANK_TIP_Z = CRANK_Z[0] - TIP_GAP
LEVER_TIP_Y = LEVER_Y[1] + TIP_GAP


def one(s):
    """build123d returns a ShapeList from some booleans: there must be exactly one solid in it."""
    if isinstance(s, Solid):
        return s
    sol = [x for x in (s.solids() if hasattr(s, 'solids') else s)]
    if len(sol) != 1:
        raise RuntimeError('expected one solid, got %d' % len(sol))
    return sol[0]


def cyl(r, p0, p1):
    p0, p1 = Vector(*p0), Vector(*p1)
    return Solid.make_cylinder(r, (p1 - p0).length, Plane(p0, z_dir=p1 - p0))


def cone(r0, r1, p0, p1):
    p0, p1 = Vector(*p0), Vector(*p1)
    return Solid.make_cone(r0, r1, (p1 - p0).length, Plane(p0, z_dir=p1 - p0))


def hex_prism(af, p0, p1, vertex_dir):
    """A hexagonal prism, across flats af, from p0 to p1, one corner pointing along vertex_dir."""
    p0, p1 = Vector(*p0), Vector(*p1)
    pl = Plane(p0, x_dir=Vector(*vertex_dir), z_dir=p1 - p0)
    rc = af / math.sqrt(3)
    pts = [(rc * math.cos(math.radians(60 * k)), rc * math.sin(math.radians(60 * k))) for k in range(6)]
    return extrude(pl * Polygon(*pts, align=None), amount=(p1 - p0).length, dir=tuple(p1 - p0))


def bar():
    """The v3 bar (an oriented 1.6 x 3.6 box from the lever end to the crank end), filled up to TOP_Z."""
    a = Vector(0.0, ROD_LINK_Y + LINK_T / 2, LEVER_Z)
    b = Vector(CB[0], CB[1], CRANK_DISC_Z[0] + 0.8)
    u = (b - a).normalized()
    w = Vector(0, 1, 0)
    w = (w - u * w.dot(u)).normalized()
    h = u.cross(w)
    box = Box((b - a).length, LINK_T, BAR_H)
    box = Solid(box.wrapped).moved(Location(Plane((a + b) * 0.5, x_dir=u, z_dir=h)))
    bot0, bot1 = LEVER_Z - BAR_H / 2, CRANK_DISC_Z[0] + 0.8 - BAR_H / 2
    side = Plane((0, ROD_LINK_Y, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))     # its local y is world -z
    prof = Polygon((0.0, -bot0), (CB[0], -bot1), (CB[0], -TOP_Z), (0.0, -TOP_Z), align=None)
    fill = extrude(side * prof, amount=LINK_T, dir=(0, 1, 0))
    return one(box.fuse(one(fill)))


def rod():
    cx, cy = CB
    # lever end: disc normal to y, flat-topped at TOP_Z
    ld = cyl(DISC_R, (0, LEVER_DISC_Y[0], LEVER_Z), (0, LEVER_DISC_Y[1], LEVER_Z))
    ld = one(ld.intersect(Solid(Box(10, 10, TOP_Z - (LEVER_Z - 5), align=None).wrapped).moved(Location((-5, -10, LEVER_Z - 5)))))
    # crank end: disc normal to z
    cd = cyl(DISC_R, (cx, cy, CRANK_DISC_Z[0]), (cx, cy, CRANK_DISC_Z[1]))
    cd = one(cd.cut(Solid(Box(10, 10, 10, align=None).wrapped).moved(Location((cx - 5, cy + CRANK_FLAT_Y, CRANK_DISC_Z[0] - 1)))))
    r = one(ld.fuse(cd, bar()))
    # nothing of the bar below the crank disc over the crank (the v3 bar's underside reached the crank's top face)
    r = one(r.cut(cyl(CRANK_CLEAR_R, (cx, cy, CRANK_Z[1] - 2.0), (cx, cy, CRANK_DISC_Z[0]))))
    # lever pin, +y
    lp = cone(LEVER_ROOT['r'], NECK_R, (0, LEVER_ROOT['y0'] - 0.01, LEVER_Z), (0, LEVER_ROOT['y1'], LEVER_Z))
    lp = one(lp.fuse(cyl(NECK_R, (0, LEVER_ROOT['y1'] - 0.01, LEVER_Z), (0, LEVER_TIP_Y, LEVER_Z))))
    lp = one(lp.fuse(Solid.make_sphere(LEVER_BALL['r']).moved(Location((0, LEVER_BALL['y'], LEVER_Z)))))
    # crank pin, -z
    cp = cone(CRANK_ROOT['r'], NECK_R, (cx, cy, CRANK_ROOT['z0'] + 0.01), (cx, cy, CRANK_ROOT['z1']))
    cp = one(cp.fuse(cyl(NECK_R, (cx, cy, CRANK_ROOT['z1'] + 0.01), (cx, cy, CRANK_TIP_Z))))
    cp = one(cp.fuse(Solid.make_sphere(CRANK_BALL['r']).moved(Location((cx, cy, CRANK_BALL['z'])))))
    r = one(one(r.fuse(lp)).fuse(cp))
    # bores and nut pockets
    r = one(r.cut(cyl(BORE_D / 2, (0, LEVER_TIP_Y + 0.5, LEVER_Z), (0, LEVER_DISC_Y[0] - 0.5, LEVER_Z))))
    r = one(r.cut(hex_prism(POCKET_AF, (0, LEVER_DISC_Y[0] - 0.5, LEVER_Z), (0, LEVER_DISC_Y[0] + POCKET_D, LEVER_Z),
                        (0, 0, -1))))
    r = one(r.cut(cyl(BORE_D / 2, (cx, cy, CRANK_TIP_Z - 0.5), (cx, cy, TOP_Z + 0.5))))
    r = one(r.cut(hex_prism(POCKET_AF, (cx, cy, TOP_Z + 0.5), (cx, cy, TOP_Z - CRANK_POCKET_D), (1, 0, 0))))
    return r


def screw(p_head, d, L):
    """M2 cap screw, L long, the underside of its head at p_head, the shank along d."""
    p = Vector(*p_head); d = Vector(*d).normalized()
    head = cyl(SCREW['head_r'], p - d * SCREW['head_h'], p)
    return head.fuse(cyl(SCREW['r'], p - d * 0.01, p + d * L))


def washer(p_face, d):
    p = Vector(*p_face); d = Vector(*d).normalized()
    return cyl(WASHER['od'] / 2, p, p - d * WASHER['t']).cut(cyl(WASHER['id'] / 2, p + d, p - d * 2))


def nut(p_seat, d, vertex_dir):
    p = Vector(*p_seat); d = Vector(*d).normalized()
    return hex_prism(NUT_AF, p, p - d * NUT_H, vertex_dir).cut(cyl(0.8, p + d, p - d * 3))


def hardware():
    cx, cy = CB
    lp = (0, LEVER_TIP_Y, LEVER_Z)
    cp = (cx, cy, CRANK_TIP_Z)
    out = {
        'lever M2 washer': washer(lp, (0, -1, 0)),
        'lever M2x8 screw': screw((0, LEVER_TIP_Y + WASHER['t'], LEVER_Z), (0, -1, 0), SCREW['L']),
        'lever M2 nut': nut((0, LEVER_DISC_Y[0] + POCKET_D, LEVER_Z), (0, 1, 0), (0, 0, -1)),
        'crank M2 washer': washer(cp, (0, 0, 1)),
        'crank M2x6 screw': screw((cx, cy, CRANK_TIP_Z - WASHER['t']), (0, 0, 1), SCREW['L_crank']),
        'crank M2 nut': nut((cx, cy, TOP_Z - CRANK_POCKET_D), (0, 0, -1), (1, 0, 0)),
    }
    return out


def record():
    cx, cy = CB
    lever_head_y = LEVER_TIP_Y + WASHER['t']
    crank_head_z = CRANK_TIP_Z - WASHER['t']
    return dict(
        CB=[round(cx, 4), round(cy, 4)], YAW_C=YAW_C, YAW_CRANK_R=YAW_CRANK_R, YAW_PSI=YAW_PSI, CRANK_Z=CRANK_Z,
        CRANK_HOLE_D=CRANK_HOLE_D, LEVER_Z=LEVER_Z, LEVER_Y=LEVER_Y, LEVER_HOLE_D=LEVER_HOLE_D, TOP_Z=TOP_Z,
        CRANK_DISC_Z=CRANK_DISC_Z, CRANK_CLEAR_R=CRANK_CLEAR_R, CRANK_FLAT_Y=CRANK_FLAT_Y, CRANK_POCKET_D=CRANK_POCKET_D, LEVER_DISC_Y=LEVER_DISC_Y, DISC_R=DISC_R, NECK_R=NECK_R, BORE_D=BORE_D,
        TIP_GAP=TIP_GAP, CRANK_BALL=CRANK_BALL, LEVER_BALL=LEVER_BALL, CRANK_ROOT=CRANK_ROOT, LEVER_ROOT=LEVER_ROOT,
        NUT=dict(af=NUT_AF, h=NUT_H, pocket_af=POCKET_AF, pocket_d=POCKET_D), WASHER=WASHER, SCREW=SCREW,
        CRANK_TIP_Z=CRANK_TIP_Z, LEVER_TIP_Y=LEVER_TIP_Y,
        crank_screw=dict(head_bottom_z=round(crank_head_z - SCREW['head_h'], 3), tip_z=round(crank_head_z + SCREW['L_crank'], 3),
                         nut_z=[TOP_Z - CRANK_POCKET_D, TOP_Z - CRANK_POCKET_D + NUT_H]),
        lever_screw=dict(head_top_y=round(lever_head_y + SCREW['head_h'], 3), tip_y=round(lever_head_y - SCREW['L'], 3),
                         nut_y=[LEVER_DISC_Y[0] + POCKET_D - NUT_H, LEVER_DISC_Y[0] + POCKET_D]),
        joint_centres=dict(crank=[round(cx, 4), round(cy, 4), CRANK_BALL['z']], lever=[0.0, 0.0, LEVER_Z]),
    )


def main():
    r = rod()
    hw = hardware()
    if not r.is_valid:
        raise SystemExit('the rod is not a valid solid')
    rec = record()
    rec['rod_volume_mm3'] = round(r.volume, 2)
    rec['rod_mass_g_pla'] = round(r.volume * 1.24e-3, 3)
    bb = r.bounding_box()
    rec['rod_bbox'] = [[round(v, 3) for v in (bb.min.X, bb.min.Y, bb.min.Z)], [round(v, 3) for v in (bb.max.X, bb.max.Y, bb.max.Z)]]
    names = ['yaw rod (PLA, bolted)'] + list(hw)
    for s, n in zip([r] + list(hw.values()), names):
        s.label = n
    asm = Compound([r] + list(hw.values()))
    export_step(asm, os.path.join(OUT, 'yaw_rod_bolted.step'))
    export_stl(r, os.path.join(OUT, 'yaw_rod_bolted.stl'), tolerance=0.005, angular_tolerance=0.1)
    # print pose: the flat top (z TOP_Z) on the bed, the crank pin pointing up
    p = r.moved(Location((0, 0, 0), (1, 0, 0), 180)).moved(Location((0, 0, TOP_Z)))
    pb = p.bounding_box()
    p = p.moved(Location((-pb.min.X, -pb.min.Y, -pb.min.Z)))
    export_stl(p, os.path.join(OUT, 'yaw_rod_bolted_print.stl'), tolerance=0.005, angular_tolerance=0.1)
    rec['print_bbox'] = [round(v, 3) for v in (pb.size.X, pb.size.Y, pb.size.Z)]
    rec['bodies'] = names
    json.dump(rec, open(os.path.join(OUT, 'yaw_rod_bolted.json'), 'w'), indent=1)
    print(json.dumps({k: rec[k] for k in ('rod_volume_mm3', 'rod_mass_g_pla', 'rod_bbox', 'print_bbox',
                                          'crank_screw', 'lever_screw')}, indent=1))


if __name__ == '__main__':
    main()
