"""The eye's yaw link with an M2 screw at each joint instead of a printed snap pin. Usage:
    ~/.local/share/crown-cad/bin/python -I eye_yaw_link_bolted.py        (build123d)
writes ../eye_links/:
    yaw_link_bolted.step         link, crank button and the two M2 screws, the eye's native frame, at rest
    yaw_link_bolted.stl          the link alone, print pose (its -y face on the bed, z min 0)
    yaw_link_bolted_button.stl   the crank button alone, print pose (flange down, z min 0)
    yaw_link_bolted_button_tight.stl   the same, its crowned band 0.05 larger, for when the first prints loose
    yaw_link_bolted.json         the numbers (the check, eye_yaw_link_bolted_check.py, adds its results)
Why it is shaped like this, how it goes together and what was checked: ../docs/eye-yaw-link-bolted.md.
Eye numbers are read off ~/Downloads/ThirdEye_v6_STL/v7/src/third_eye_compact.py and Fusion "Eye Mechanism Small" v66.
"""
import json
import math
import os
import sys

from build123d import (Align, Axis, Box, Compound, Cone, Cylinder, Plane, Polyline, Pos, Rot, Solid, Sphere, Vector,
                       export_step, export_stl, extrude, make_face, revolve)

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.normpath(os.path.join(HERE, '..'))
OUT = os.path.join(MASTER, 'eye_links')

# --- joint centres (unchanged from the present rod) ------------------------------------------------------------
LEVER_C = (0.0, 0.0, -9.2)        # YAW_LEVER 9.2 below the yaw axis, on the lever plate's mid-plane (LEVER_Y +-0.8)
LEVER_T = 1.6                     # lever plate thickness along y
YAW_C, YAW_CRANK_R, YAW_PSI = (36.0, -12.0), 9.2, 88.0          # crank centre, radius, rest phase
CRANK_XY = (YAW_C[0] + YAW_CRANK_R * math.cos(math.radians(YAW_PSI)),
            YAW_C[1] + YAW_CRANK_R * math.sin(math.radians(YAW_PSI)))
CRANK_Z = (-12.4, -10.4)          # the 2 mm aluminium crank (eye_links_alu.json CRANK_Z), hole dia 3.3
CRANK_HOLE_D = 3.3
CRANK_MID = sum(CRANK_Z) / 2
# --- the fits and the tilt each joint is built to allow -------------------------------------------------------------
BALL_R = 1.57                     # lever ball: the present BALL_R, so it fits his printed lever's 3.2 hole as now
SPIGOT_R = 1.61                   # crank button's crowned band, dia 3.22 in the crank's 3.30
SPIGOT_R_TIGHT = 1.635            # the second grade, dia 3.27, if the 3.22 prints loose
TILT_L, TILT_C = 20.0, 11.0       # degrees the lever and crank joints may tilt before anything else touches
MARGIN = 0.15                     # kept off the tilted plate at that tilt
NECK_L = 1.05                     # lever ball's neck (the screw runs through it)
UNDER_DEG = 40.0                  # the ball's underside becomes its tangent cone below this latitude (print overhang)
NECK_C = 1.25                     # button's neck above and below the crowned band
PILOT_D, CLEAR_D = 1.6, 2.2       # M2 self-tapping pilot in PLA; clearance
TEAR_H = 1.1 * 1.4142             # the clearance hole's 45 deg teardrop roof, to its point (print up): no bridge
# --- the stock size -------------------------------------------------------------------------------------------------
HEAD_D, HEAD_H = 3.8, 2.0         # ISO 4762 M2 cap head
LEVER_SCREW_L = 6.0               # M2 x 6 at the lever
CRANK_SCREW_L = 5.0               # M2 x 5 at the crank
LEVER_HEAD_Y = 1.75               # lever screw: head underside, 0.95 off the lever's far face (+-0.25 length tolerance)
# --- the link body ------------------------------------------------------------------------------------------------
Y_BED = -4.71                     # the link's -y face: the print bed. 0.8 of wall under the crank screw's hole
Y_BAR_TOP = -2.1                  # the bar's +y face, as the present rod's
LEVER_BOSS_R = 2.8
CRANK_BOSS = (2.6, 1.9, 2.2)      # half length along x; reach toward -y and +y from the crank screw's axis
CRANK_TOP = -8.3                  # crank boss top = the crank screw's head seat
BAR = ((1.8, -10.9), (33.8, -9.55), (33.8, -6.6), (1.8, -7.5))   # bar outline in eye (x, z)
BUTTON_BOT = -13.75               # flange bottom: clear of v66's printed cover bay; BC-EYE's parts are at -15.72
FLANGE_R = 2.3
FLANGE_CH = 0.45                  # 45 deg chamfer on the flange's bottom edge: v66's cover bay, with the link sat down


def lever_face(r, a=TILT_L):
    """y of the link's face toward the lever at radius r from the lever axis, so that the lever plate tilted a about
    any axis through the ball centre stays MARGIN off it."""
    t = math.radians(a)
    h = LEVER_T / 2
    return -(h * math.cos(t) + (r + h * math.sin(t)) * math.tan(t)) - MARGIN


def crank_gap(r, a=TILT_C):
    """height above (or depth below) the crank's mid-plane that a face at radius r must keep, crank tilted a."""
    t = math.radians(a)
    h = (CRANK_Z[1] - CRANK_Z[0]) / 2
    return h * math.cos(t) + (r + h * math.sin(t)) * math.tan(t) + MARGIN


def rev(profile_rz, axis):
    """solid of revolution of an (r, h) profile about a vertical line, then turned onto `axis`."""
    f = make_face(Polyline(*[(r, 0, h) for r, h in profile_rz], close=True))
    return revolve(f, Axis.Z, 360)


def about_y(sol, c):            # local z -> eye +y, through c
    return Pos(c[0], 0, c[2]) * Rot(-90, 0, 0) * sol


def about_z(sol, xy):
    return Pos(xy[0], xy[1], 0) * sol


def build(spigot_r=SPIGOT_R):
    cx, cy = CRANK_XY
    # ---- lever end: boss with a cone face, neck, ball (local frame: z = eye y, r about the lever axis)
    tl = math.tan(math.radians(TILT_L))
    A = lever_face(0.0)                                    # lever_face(r) = A - r tan(TILT_L): a cone
    RC = 4.4
    yf0 = lever_face(NECK_L + 0.15)                       # flat round the neck, inside the cone
    mn = Align.MIN
    cut_l = (Pos(0, 0, A - RC * tl) * Cylinder(RC, 6.0 - (A - RC * tl), align=(Align.CENTER, Align.CENTER, mn))
             - Pos(0, 0, A - RC * tl) * Cone(RC, 0.0, RC * tl, align=(Align.CENTER, Align.CENTER, mn))
             + Pos(0, 0, yf0) * Cylinder(NECK_L + 0.15, 6.0 - yf0, align=(Align.CENTER, Align.CENTER, mn)))
    boss_l = Pos(0, 0, Y_BED) * Cylinder(LEVER_BOSS_R, 6.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    # ---- bar (eye x, z outline, along y)
    pts = [Vector(x, Y_BED, z) for x, z in BAR]
    bar = extrude(make_face(Polyline(*pts, close=True)), amount=Y_BAR_TOP - Y_BED, dir=(0, 1, 0))
    if bar.volume < 0:
        raise SystemExit('bar extruded inside out')
    # ---- crank boss: stadium in (x, z) is just a box with rounded x ends; along y
    hx, hym, hyp = CRANK_BOSS
    zb = CRANK_MID - 2.0
    boss_c = Pos(cx, cy + (hyp - hym) / 2, (zb + CRANK_TOP) / 2) * Box(2 * hx, hym + hyp, CRANK_TOP - zb)
    boss_c = boss_c.fillet(1.2, boss_c.edges().filter_by(Axis.Y))
    cl = about_y(cut_l, LEVER_C)
    body = (bar - cl) + boss_c + (about_y(boss_l, LEVER_C) - cl)      # each cut on its own: OCC drops the cut on the union
    # the crank's tilt envelope, about eye z through the crank hole (below the face)
    tc = math.tan(math.radians(TILT_C))
    D = CRANK_MID + crank_gap(0.0)                        # crank_gap(r) = D - CRANK_MID + r tan(TILT_C)
    zf = CRANK_MID + crank_gap(NECK_C)
    z0 = CRANK_MID - 6.0
    cut_c = (Pos(0, 0, z0) * Cylinder(RC, D + RC * tc - z0, align=(Align.CENTER, Align.CENTER, mn))
             - Pos(0, 0, D) * Cone(0.0, RC, RC * tc, align=(Align.CENTER, Align.CENTER, mn))
             + Pos(0, 0, z0) * Cylinder(NECK_C, zf - z0, align=(Align.CENTER, Align.CENTER, mn)))
    body = body - about_z(cut_c, CRANK_XY)
    # ball and neck, then the pilots and clearance
    ball = Pos(*LEVER_C) * Sphere(BALL_R)
    neck = about_y(Pos(0, 0, yf0 - 0.05) * Cylinder(NECK_L, 0.8, align=(Align.CENTER, Align.CENTER, Align.MIN)),
                   LEVER_C)
    # the ball's underside (print-down side) below latitude UNDER_DEG is its tangent cone, so it prints unsupported
    lat = math.radians(UNDER_DEG)
    r_t, y_t = BALL_R * math.cos(lat), -BALL_R * math.sin(lat)
    h_c = (r_t - NECK_L) / math.tan(lat)
    under = about_y(Pos(0, 0, y_t - h_c) * Cone(NECK_L, r_t, h_c, align=(Align.CENTER, Align.CENTER, Align.MIN)),
                    LEVER_C)
    body = body + ball + neck + under
    tip_y = LEVER_HEAD_Y - LEVER_SCREW_L
    pil = about_y(Pos(0, 0, tip_y) * Cylinder(PILOT_D / 2, BALL_R + 1 - tip_y,
                                             align=(Align.CENTER, Align.CENTER, Align.MIN)), LEVER_C)
    body = body - pil
    face_c = CRANK_MID + crank_gap(NECK_C)                  # the button's top face bears here
    clr = Pos(cx, cy, face_c - 1) * Cylinder(CLEAR_D / 2, CRANK_TOP - face_c + 2,
                                             align=(Align.CENTER, Align.CENTER, Align.MIN))
    # the hole lies along the bed in print, so its roof is a 45 deg teardrop toward +y
    rr = CLEAR_D / 2
    tw = [(-rr * 0.7071, rr * 0.7071), (0.0, 0.0), (rr * 0.7071, rr * 0.7071), (0.0, TEAR_H)]
    tear = extrude(make_face(Polyline(*[Vector(cx + x, cy + y, face_c - 1) for x, y in tw], close=True)),
                   amount=CRANK_TOP - face_c + 2, dir=(0, 0, 1))
    body = body - clr - tear
    # ---- the crank button: flange under the crank, crowned spigot through it, top face against the link
    fl_top_n = CRANK_MID - crank_gap(NECK_C)
    fl_top_o = CRANK_MID - crank_gap(FLANGE_R)
    b = Pos(cx, cy, 0) * rev([(0, BUTTON_BOT), (FLANGE_R - FLANGE_CH, BUTTON_BOT), (FLANGE_R, BUTTON_BOT + FLANGE_CH), (FLANGE_R, fl_top_o), (NECK_C, fl_top_n),
                              (NECK_C, face_c), (0, face_c)], None)
    band = Pos(cx, cy, CRANK_MID) * Sphere(spigot_r)
    band = band & (Pos(cx, cy, CRANK_MID) * Cylinder(spigot_r + 1, 2 * (face_c - CRANK_MID) - 0.001))
    button = b + band
    button = button - (Pos(cx, cy, BUTTON_BOT - 1) * Cylinder(PILOT_D / 2, 20, align=(Align.CENTER, Align.CENTER,
                                                                                         Align.MIN)))
    # ---- the two screws (stock M2 x 6 cap heads), for the check and the picture
    def screw(n):
        s = Pos(0, 0, -n) * Cylinder(1.0, n, align=(Align.CENTER, Align.CENTER, Align.MIN))
        return s + Cylinder(HEAD_D / 2, HEAD_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
    s_lever = Pos(LEVER_C[0], 0, LEVER_C[2]) * Rot(-90, 0, 0) * Pos(0, 0, LEVER_HEAD_Y) * screw(LEVER_SCREW_L)
    s_crank = Pos(cx, cy, CRANK_TOP) * screw(CRANK_SCREW_L)
    return body, button, s_lever, s_crank, face_c, fl_top_n, fl_top_o


def write_stl(shape, path):
    """export, then weld exactly (float32) and drop the needle triangles OCC leaves with a repeated vertex: removing
    one takes away an opposite pair of half-edges, so the mesh stays closed. Returns the mesh's own numbers."""
    import struct
    import numpy as np
    export_stl(shape, path, tolerance=0.004, angular_tolerance=0.15)
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[80:84])[0]
    dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    a = np.frombuffer(b[84:84 + 50 * n], dtype=dt)
    V, inv = np.unique(a['v'].reshape(-1, 3), axis=0, return_inverse=True)
    F = inv.reshape(-1, 3)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    T = V[F]
    nr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]).astype(float)
    ar = 0.5 * np.linalg.norm(nr, axis=1)
    rec = np.zeros(len(F), dtype=dt)
    rec['n'] = (nr / np.maximum(2 * ar, 1e-30)[:, None]).astype('<f4')
    rec['v'] = T
    with open(path, 'wb') as fh:
        fh.write(b'eye_yaw_link_bolted.py'.ljust(80, b' '))
        fh.write(struct.pack('<I', len(F)))
        fh.write(rec.tobytes())
    he = {}
    for x, y, z in F.tolist():
        for e in ((x, y), (y, z), (z, x)):
            he[e] = he.get(e, 0) + 1
    unpaired = sum(1 for (u, v), k in he.items() if k != 1 or he.get((v, u), 0) != 1)
    par = list(range(len(V)))

    def root(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for x, y, z in F.tolist():
        for w in (y, z):
            ra, rb = root(x), root(w)
            if ra != rb:
                par[ra] = rb
    shells = len({root(x) for x in F[:, 0].tolist()})
    vol = float(np.einsum('ij,ij->i', T[:, 0].astype(float), np.cross(T[:, 1], T[:, 2]).astype(float)).sum() / 6)
    return dict(triangles=int(len(F)), unpaired_edges=int(unpaired), shells=shells,
                zero_area_triangles=int((ar < 1e-9).sum()), smallest_triangle_mm2=float('%.3g' % ar.min()),
                volume_mm3=round(vol, 2), bbox=[[round(float(v), 3) for v in T.reshape(-1, 3).min(0)],
                                                [round(float(v), 3) for v in T.reshape(-1, 3).max(0)]])


def solid_of(shape):
    s = shape.solids()
    return s[0] if len(s) == 1 else shape


def main():
    body, button, s_lever, s_crank, face_c, fl_n, fl_o = build()
    for nm, s in (('link', body), ('button', button)):
        print(nm, 'solids', len(s.solids()), 'volume %.2f' % s.volume, 'valid', s.is_valid, s.bounding_box())
    print('lever screw', s_lever.bounding_box()); print('crank screw', s_crank.bounding_box())
    os.makedirs(OUT, exist_ok=True)
    body.label, button.label = 'Yaw link, bolted (printed PLA)', 'Crank button (printed PLA)'
    s_lever.label, s_crank.label = 'M2 x 6 cap screw, lever', 'M2 x 5 cap screw, crank'
    export_step(Compound(children=[body, button, s_lever, s_crank]), os.path.join(OUT, 'yaw_link_bolted.step'))
    # print poses: link with its -y face down (eye (x, y, z) -> (x, -z, y - Y_BED)); button flange down
    lp = Pos(0, 0, -Y_BED) * Rot(90, 0, 0) * body
    bb = lp.bounding_box()
    lp = Pos(-bb.min.X, -bb.min.Y, -bb.min.Z) * lp
    bp = Pos(-CRANK_XY[0] + FLANGE_R, -CRANK_XY[1] + FLANGE_R, -BUTTON_BOT) * button
    bt = build(SPIGOT_R_TIGHT)[1]
    btp = Pos(-CRANK_XY[0] + FLANGE_R, -CRANK_XY[1] + FLANGE_R, -BUTTON_BOT) * bt
    mesh = {'yaw_link_bolted.stl': write_stl(lp, os.path.join(OUT, 'yaw_link_bolted.stl')),
            'yaw_link_bolted_button.stl': write_stl(bp, os.path.join(OUT, 'yaw_link_bolted_button.stl')),
            'yaw_link_bolted_button_tight.stl': write_stl(btp, os.path.join(OUT, 'yaw_link_bolted_button_tight.stl'))}
    print(json.dumps(mesh, indent=1))
    rec = dict(
        frame='eye native (third_eye_compact.py), at rest; mm',
        lever_joint=dict(centre=LEVER_C, axis=[0, 1, 0], ball_d=2 * BALL_R, lever_hole_d_nominal=3.2,
                         tilt_allowed_deg=TILT_L, neck_r=NECK_L),
        crank_joint=dict(axis_xy=[round(v, 4) for v in CRANK_XY], axis=[0, 0, 1], plate_z=CRANK_Z,
                         hole_d=CRANK_HOLE_D, spigot_d=2 * SPIGOT_R, tilt_allowed_deg=TILT_C, neck_r=NECK_C),
        link_length_between_centres=round(math.dist(LEVER_C, (*CRANK_XY, CRANK_MID)), 4),
        screws=dict(lever=dict(size='M2 x 6 cap (ISO 4762)', axis='eye y', driven_from='+y (the far side of the lever)',
                               head_underside_y=LEVER_HEAD_Y, tip_y=LEVER_HEAD_Y - LEVER_SCREW_L,
                               holds_by='self-taps through ball, neck and boss; stops when the tip bottoms in the '
                                        'blind pilot; head floats 0.95 off the lever'),
                    crank=dict(size='M2 x 5 cap (ISO 4762)', axis='eye z', driven_from='+z (the front, on the bench)',
                               head_underside_z=CRANK_TOP, tip_z=CRANK_TOP - CRANK_SCREW_L,
                               holds_by='clearance 2.2 in the link; self-taps into the button; clamps link to button, '
                                        'never the crank')),
        link=dict(volume_mm3=round(body.volume, 2), y_bed=Y_BED, bar_outline_xz=BAR, bar_y=[Y_BED, Y_BAR_TOP],
                  crank_boss_top=CRANK_TOP, button_face_z=round(face_c, 3),
                  eye_bbox=[[round(v, 4) for v in body.bounding_box(optimal=True).min],
                            [round(v, 4) for v in body.bounding_box(optimal=True).max]]),
        button=dict(volume_mm3=round(button.volume, 2), bottom_z=BUTTON_BOT, flange_r=FLANGE_R,
                    band_d=2 * SPIGOT_R, band_d_tight_grade=2 * SPIGOT_R_TIGHT,
                    flange_top_z=[round(fl_n, 3), round(fl_o, 3)], top_z=round(face_c, 3)),
        print_pose=dict(link="eye -y face down: (x, y, z) -> (x, -z, y + %.2f), then shifted to the origin; the lever "
                             "ball points up, its pilot vertical; the crank screw's 2.2 hole runs horizontal" % -Y_BED,
                        button='flange down, axis vertical'),
        stl=mesh,
    )
    jp = os.path.join(OUT, 'yaw_link_bolted.json')
    if os.path.exists(jp) and 'check' in json.load(open(jp)):     # eye_yaw_link_bolted_check.py's results stay
        rec['check'] = json.load(open(jp))['check']
    json.dump(rec, open(jp, 'w'), indent=1)


if __name__ == '__main__':
    main()
