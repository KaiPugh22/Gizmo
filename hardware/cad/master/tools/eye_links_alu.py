"""The eye's two lid links in 2 mm 6061, and the printed horn sockets they need. Usage:
    ~/.local/share/crown-cad/bin/python -I eye_links_alu.py          (build123d)
writes ../eye_links/:
    link_upper_flat.step, link_lower_flat.step   one link each, flat (outline in XY, z 0..2): what the CAM reads
    eye_links_alu.step / .stl                    both links + both M2x4 screws in the eye's native frame (master)
    eye_sockets_click.step / .stl                both horn sockets with the split click pin, native frame (master)
    socket_upper_click.stl, socket_lower_click.stl   one socket each, native frame, for printing
    eye_links_alu.json                           the numbers, for the check and the CAM

Why the links are shaped like this and why the click moved into the socket: ../docs/eye-links-alu.md.
Every eye number below is read off ~/Downloads/ThirdEye_v6_STL/v7/src/third_eye_compact.py (the design the master's
"Eye Mechanism Small" v63 was built from); the name in each comment is the constant there.
"""
import json
import math
import os

import numpy as np
from build123d import (Box, Circle, Cylinder, Cone, Compound, Face, Location, Plane, Polyline, Pos, Rectangle,
                       Rot, Solid, Vector, Wire, Axis, Kind, export_step, export_stl, extrude, make_face)
from OCP.BRep import BRep_Tool
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing, \
    BRepBuilderAPI_MakeSolid
from OCP.TopoDS import TopoDS
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.gp import gp_Pnt

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.normpath(os.path.join(HERE, '..'))
OUT = os.path.join(MASTER, 'eye_links')

# --- the eye (third_eye_compact.py) --------------------------------------------------------------------------
CRANK_R = 9.0                      # CRANK_R: crank and socket pin both at r 9 -> parallelogram
LINK_W, LINK_WE = 3.2, 4.4         # LINK_W, LINK_WE: bar width, end boss
UP_HORN_Y, LO_HORN_Y = 14.5, 23.0  # link lengths (crank at y 0)
LINK_XU, LINK_XL, LINK_T_PRINT = 27.25, 36.50, 1.6   # the printed links' inner faces and thickness
FORK = (3.4, 3.4, 2.3)             # _lid_fork: half width, depth below the pin, height above it (5.6 .. 11.3)
FORK_R_TOP, FORK_R_BOT = 1.6, 1.2
BOLT_CLR_R, BOLT_HEAD_R, BOLT_HEAD_H, BOLT_L = 1.1, 1.9, 2.0, 4.0   # M2 x 4 cap screw at the crank end
SOCK_X0 = {'upper': 35.03 - 0.3 - 3.58, 'lower': 44.28 - 0.3 - 3.58}  # LID_FACE - HORN_GAP - bf: socket frame origin
SOCK_TOP = 0.45 + 1.4              # HORN_AX + 1.4: the socket's face toward the link, from its origin (local z)
SOCK_POCKET_TOP = 0.45             # HORN_AX: the blade pocket's roof (local z)
SOCK_GRIP = 0.45 + 1.6 + 0.35      # SOCK_GRIP: pin length past the face

# --- the aluminium links -----------------------------------------------------------------------------------------
T = 2.0                            # Kai's plate (2026-12-09: "The plate that I'm using is 2 millimeters")
# centred on the printed link's mid-plane: 0.25 to the crank and 0.25 to the socket face (both were 0.45)
MID = {'upper': LINK_XU + LINK_T_PRINT / 2, 'lower': LINK_XL + LINK_T_PRINT / 2}
HY = {'upper': UP_HORN_Y, 'lower': LO_HORN_Y}
SLOT_W = 3.30                      # the pin's way in: the 3.175 cutter's own width plus a little
SEAT_D = 3.55                      # the round seat the pin turns in
PIN_D = 3.45                       # the socket's split pin: 0.075 a side wider than the slot (the click)
FORK_TOP = 2.45                    # above the pin: 0.15 over the printed fork, so the bridge over the seat is 0.675
MOUTH_R = 0.5                      # the slot's two mouth corners rounded: the pin's lead-in, cut by the outline's finish
INSIDE_R = 1.7                     # every inside corner of the outline: over the cutter's 1.5875
# --- the click pin in the printed socket --------------------------------------------------------------------------
SLIT_W = 0.6                       # through the pin, across the slot's width direction
SLIT_INTO = 1.1                    # how far the slit runs into the socket body (0.3 left over the blade pocket)


def outline_face(which):
    """The link's outline in its flat frame: X along the link from the crank pivot (0, 0) to the seat (HY, 0),
    Y = native z - 9 (toward the eye's front)."""
    hy = HY[which]
    hw, dn, up = FORK[0], FORK[1], FORK_TOP
    boss = Pos(0, 0) * Circle(LINK_WE / 2)
    bar = Pos(hy / 2, 0) * Rectangle(hy, LINK_W)
    # the fork: a box with its top corners R1.6 and bottom corners R1.2 (as the printed fork)
    rt, rb = FORK_R_TOP, FORK_R_BOT
    fk = Pos(hy, (up - rt + (-dn + rb)) / 2) * Rectangle(2 * hw, (up - rt) - (-dn + rb))
    fk += Pos(hy, up - rt / 2) * Rectangle(2 * (hw - rt), rt)
    fk += Pos(hy, -dn + rb / 2) * Rectangle(2 * (hw - rb), rb)
    for sx in (-1, 1):
        fk += Pos(hy + sx * (hw - rt), up - rt) * Circle(rt)
        fk += Pos(hy + sx * (hw - rb), -dn + rb) * Circle(rb)
    shape = boss + bar + fk
    f = shape.faces()[0] if hasattr(shape, 'faces') else shape
    # close the inside corners (bar to boss, bar to fork) with R INSIDE_R: offset out, then back in
    w = f.outer_wire().offset_2d(INSIDE_R, kind=Kind.ARC).offset_2d(-INSIDE_R, kind=Kind.ARC)
    f = Face(w)
    # cuts: the M2 clearance hole, the slot from the bottom edge and its seat
    cut = Pos(0, 0) * Circle(BOLT_CLR_R)
    cut += Pos(hy, -(dn + 1.0) / 2) * Rectangle(SLOT_W, dn + 1.0)
    cut += Pos(hy, 0) * Circle(SEAT_D / 2)
    s = SLOT_W / 2
    f = (f - cut).faces()[0]
    from build123d import fillet
    mouth = [v for v in f.vertices() if abs(v.Y + dn) < 1e-6 and abs(abs(v.X - hy) - s) < 1e-6]
    if len(mouth) != 2:
        raise SystemExit("found %d mouth corners" % len(mouth))
    f = fillet(mouth, MOUTH_R)
    return f.faces()[0]


def link_flat(which):
    return extrude(outline_face(which), T)


def screw_native(which):
    """The stock M2 x 4 at the crank end, head outboard, threaded into the lid crank (as v63)."""
    xo = MID[which] + T / 2
    head = Solid.make_cylinder(BOLT_HEAD_R - 0.05, BOLT_HEAD_H, Plane((xo, 0, CRANK_R), z_dir=(1, 0, 0)))
    shank = Solid.make_cylinder(1.0, BOLT_L, Plane((xo, 0, CRANK_R), z_dir=(-1, 0, 0)))
    return head.fuse(shank)


# --- the sockets: v63's mesh with its pin swapped for the split click pin ----------------------------------------
def mesh_solid(xyz, idx):
    P = np.asarray(xyz, float).reshape(-1, 3)
    I = np.asarray(idx, int).reshape(-1, 3)
    sew = BRepBuilderAPI_Sewing(1e-4)
    for a, b, c in I:
        if np.linalg.norm(np.cross(P[b] - P[a], P[c] - P[a])) < 1e-10:
            continue
        poly = BRepBuilderAPI_MakePolygon(gp_Pnt(*P[a]), gp_Pnt(*P[b]), gp_Pnt(*P[c]), True)
        sew.Add(BRepBuilderAPI_MakeFace(poly.Wire()).Face())
    sew.Perform()
    ex = TopExp_Explorer(sew.SewedShape(), TopAbs_SHELL)
    ms = BRepBuilderAPI_MakeSolid()
    while ex.More():
        ms.Add(TopoDS.Shell(ex.Current()))
        ex.Next()
    s = Solid(ms.Solid())
    if s.volume < 0:
        s = Solid(s.wrapped.Reversed())
    return s


def xcyl(x0, x1, r, y, z):
    a, b = min(x0, x1), max(x0, x1)
    return Solid.make_cylinder(r, b - a, Plane((a, y, z), z_dir=(1, 0, 0)))


def socket_click(which, bodies):
    key = {'upper': 'Upper lid drive :: Horn socket (printed)', 'lower': 'Lower lid drive :: Horn socket (printed)'}[which]
    s = mesh_solid(bodies[key]['xyz'], bodies[key]['idx'])
    v0 = s.volume
    o = SOCK_X0[which]
    top = o - SOCK_TOP                                   # world x of the face toward the link (local z -> -x)
    y, z = HY[which], CRANK_R
    s = s.cut(xcyl(top - 0.01, top - 5.6, 2.35, y, z))   # v63's pin and head off, back to the face
    v_bare = s.volume
    # the new pin, same length and head as v63's (pin into the face 0.3; head 4.2, then the cone to 3.4)
    tip = top - SOCK_GRIP - 0.1
    pin = xcyl(top + 0.3, tip, PIN_D / 2, y, z)
    pin = pin.fuse(xcyl(tip, tip - 0.4, 2.1, y, z))
    pin = pin.fuse(Solid.make_cone(2.1, 1.7, 0.4, Plane((tip - 0.4, y, z), z_dir=(-1, 0, 0))))
    s = s.fuse(pin)
    # the slit: across y, through the pin and head, and SLIT_INTO into the socket's face
    slit = Box(top - (tip - 0.8) + SLIT_INTO, SLIT_W, 6.0)
    slit = Pos(((top + SLIT_INTO) + (tip - 0.8)) / 2, y, z) * slit
    s = s.cut(slit)
    sol = s.solids()
    sol = max(sol, key=lambda q: q.volume)
    return sol, dict(v63_mm3=round(v0, 2), without_pin_mm3=round(v_bare, 2), click_mm3=round(sol.volume, 2),
                     face_x=round(top, 3), pin_tip_x=round(tip, 3), slit_root_x=round(top + SLIT_INTO, 3),
                     pocket_roof_x=round(o - SOCK_POCKET_TOP, 3))



# --- 2026-12-10, second pass: the horn sockets and the yaw crank in 2 mm plate too, each horn epoxied into a window
# (Kai: "I don't mind epoxying the horns into a cap ... I do have end mills now under 1.6"). ../docs/eye-links-alu.md.
HORN_HUB_R, HORN_BLADE_W, HORN_BLADE_R = 2.44, 3.0, 9.44   # the stock single-blade horn, measured off v63's mesh
HORN_BLADE_X = {'upper': (31.15, 32.35), 'lower': (40.40, 41.60)}   # blade thickness along the shaft (native x)
WIN_CLR = 0.11                     # epoxy gap round the hub; the blade window is 3.30, 0.15 a side
WIN_HUB_R = HORN_HUB_R + WIN_CLR   # 2.55
WIN_HW = SLOT_W / 2                # 1.65: the blade window is the same plunge-width slot as the link's
SOCK_BLADE_TRIM = 6.0              # lid horns: the blade cut square at this radius (its corners then sit inside the
                                   # window's round end, which reaches r 6.19 at the blade's 1.5 half width)
SOCK_WIN_END = 7.15                # the window's round end: a 0.75 web to the click pin's 2.2 hole at r 9
SOCK_HUB_RING, SOCK_PIN_BOSS = 3.6, 2.1     # outline: a ring round the hub, a boss round the pin, hull of the two
PIN_HOLE_D = 2.2                   # the click pin's shank hole: spotted, drilled by hand, pin glued in
SOCK_PLATE_X = {w: ((a + b) / 2 - T / 2, (a + b) / 2 + T / 2) for w, (a, b) in HORN_BLADE_X.items()}
# the yaw crank (third_eye_compact.py YAW_C, YAW_CRANK_R, YAW_PSI, YAW_FACE_Z); the plate's top stays under the rod
YAW_C, YAW_CRANK_R, YAW_PSI = (36.0, -12.0), 9.2, 88.0
CRANK_Z = (-12.4, -10.4)           # holds the blade (z -11.85 .. -10.65); the bottom is v63's crank's bottom at the ball
CRANK_BALL_D = 3.30                # the rod's ball pin (ball Ø3.14) runs in it; printed hole was 3.2
CRANK_HUB_RING, CRANK_BALL_BOSS, CRANK_BLADE_BOSS = 3.6, 2.7, 2.65   # ball boss 2.7: 0.3 more to the back cover at -36
CRANK_WIN_END = HORN_BLADE_R + 0.15   # the yaw blade points away from the arm and keeps its full length
# the click pin: printed PETG, glued into the socket, the spring for the link's slot
PIN_SHANK_D, PIN_COLLAR_D = 2.1, 4.2


def hull2(c0, r0, c1, r1):
    """The convex hull of two circles as a face (tangent lines and arcs)."""
    (x0, y0), (x1, y1) = c0, c1
    d = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / d, (y1 - y0) / d
    a = math.acos((r0 - r1) / d)
    pts = []
    base = math.atan2(uy, ux)
    for t in np.linspace(base + a, base + 2 * math.pi - a, 60):
        pts.append((x0 + r0 * math.cos(t), y0 + r0 * math.sin(t)))
    for t in np.linspace(base - a, base + a, 40):
        pts.append((x1 + r1 * math.cos(t), y1 + r1 * math.sin(t)))
    pts.append(pts[0])
    return make_face(Polyline(*pts))


def window(end):
    """Hub circle plus a blade slot from the shaft out to `end` (negative: the other way), round-ended."""
    sgn = 1 if end > 0 else -1
    e = abs(end) - WIN_HW
    w = Circle(WIN_HUB_R) + Pos(sgn * e / 2, 0) * Rectangle(e, 2 * WIN_HW) + Pos(sgn * e, 0) * Circle(WIN_HW)
    return w


def socket_face():
    """Lid socket, flat: shaft at (0, 0), X out along the blade to the click pin at (CRANK_R, 0)."""
    f = hull2((0, 0), SOCK_HUB_RING, (CRANK_R, 0), SOCK_PIN_BOSS)
    f = f - window(SOCK_WIN_END) - Pos(CRANK_R, 0) * Circle(PIN_HOLE_D / 2)
    return f.faces()[0]


def crank_face():
    """Yaw crank, flat: shaft at (0, 0), X along the arm to the ball hole at (YAW_CRANK_R, 0); the blade runs -X."""
    f = hull2((0, 0), CRANK_HUB_RING, (YAW_CRANK_R, 0), CRANK_BALL_BOSS)
    f = f + hull2((0, 0), CRANK_HUB_RING, (-(CRANK_WIN_END - WIN_HW), 0), CRANK_BLADE_BOSS)
    f = f - window(-CRANK_WIN_END) - Pos(YAW_CRANK_R, 0) * Circle(CRANK_BALL_D / 2)
    return f.faces()[0]


def trsf(solid, R, t):
    """solid moved by the proper rotation R (3x3, columns = where flat X, Y, Z go) and translation t."""
    from OCP.gp import gp_Trsf
    m = gp_Trsf()
    m.SetValues(R[0][0], R[0][1], R[0][2], t[0], R[1][0], R[1][1], R[1][2], t[1], R[2][0], R[2][1], R[2][2], t[2])
    return Solid(solid.wrapped.Moved(__import__('OCP.TopLoc', fromlist=['TopLoc_Location']).TopLoc_Location(m)))


def socket_native(which, flat):
    # flat X -> native +z (the blade at rest), flat Y -> native -y, flat Z -> native +x (plate from its link side)
    x0 = SOCK_PLATE_X[which][0]
    return trsf(flat, [[0, 0, 1], [0, -1, 0], [1, 0, 0]], (x0, HY[which], 0.0))


def crank_native(flat):
    a = math.radians(YAW_PSI); ax, ay = math.cos(a), math.sin(a)
    return trsf(flat, [[ax, -ay, 0], [ay, ax, 0], [0, 0, 1]], (YAW_C[0], YAW_C[1], CRANK_Z[0]))


def click_pin(which):
    """The PETG click pin, native, axis along x through (HY, 9): shank glued in the plate, collar to 0.25 off the link,
    the split click section through the link's slot, v63's head inboard."""
    y, z = HY[which], CRANK_R
    xp = SOCK_PLATE_X[which][0]
    lo, li = MID[which] + T / 2, MID[which] - T / 2          # link outer and inner faces
    p = xcyl(xp + T, xp, PIN_SHANK_D / 2, y, z)
    p = p.fuse(xcyl(xp, lo + 0.25, PIN_COLLAR_D / 2, y, z))
    p = p.fuse(xcyl(lo + 0.25, li - 0.25, PIN_D / 2, y, z))
    p = p.fuse(xcyl(li - 0.25, li - 0.65, 2.1, y, z))
    p = p.fuse(Solid.make_cone(2.1, 1.7, 0.4, Plane((li - 0.65, y, z), z_dir=(-1, 0, 0))))
    tip = li - 1.05
    slit = Pos(((xp + 0.5) + (tip - 0.1)) / 2, y, z) * Box((xp + 0.5) - (tip - 0.1), SLIT_W, 6.0)
    return p.cut(slit).solids()[0], dict(length=round(xp + T - tip, 2), slit_root_x=round(xp + 0.5, 2),
                                         click_from_root=round(xp - (lo + li) / 2, 2))


def main():
    os.makedirs(OUT, exist_ok=True)
    rec = dict(T=T, SLOT_W=SLOT_W, SEAT_D=SEAT_D, PIN_D=PIN_D, FORK=FORK[:2] + (FORK_TOP,), INSIDE_R=INSIDE_R,
               MID=MID, HY=HY, CRANK_R=CRANK_R, BOLT=dict(clr_d=2 * BOLT_CLR_R, head_r=BOLT_HEAD_R, head_h=BOLT_HEAD_H,
                                                           L=BOLT_L),
               SOCK_PLATE_X=SOCK_PLATE_X, YAW_C=YAW_C, YAW_CRANK_R=YAW_CRANK_R, YAW_PSI=YAW_PSI, CRANK_Z=CRANK_Z,
               WIN=dict(hub_r=WIN_HUB_R, hw=WIN_HW, sock_end=SOCK_WIN_END, crank_end=-CRANK_WIN_END,
                        blade_trim=SOCK_BLADE_TRIM), PIN_HOLE_D=PIN_HOLE_D, CRANK_BALL_D=CRANK_BALL_D,
               parts={})
    native = []
    for w in ('upper', 'lower'):
        flat = link_flat(w)
        export_step(flat, os.path.join(OUT, 'link_%s_flat.step' % w))
        nat = flat.rotate(Axis((0, 0, 0), (1, 1, 1)), 120).moved(Location((MID[w] - T / 2, 0, CRANK_R)))
        native += [nat, screw_native(w)]
        rec['parts']['link_' + w] = dict(volume_mm3=round(flat.volume, 2), mass_g=round(flat.volume * 2.70e-3, 3),
                                         bridge_over_seat=round(FORK_TOP - SEAT_D / 2, 3),
                                         click_per_side=round((PIN_D - SLOT_W) / 2, 3))
    sflat = extrude(socket_face(), T)
    export_step(sflat, os.path.join(OUT, 'socket_flat.step'))
    for w in ('upper', 'lower'):
        native.append(socket_native(w, sflat))
        rec['parts']['socket_' + w] = dict(volume_mm3=round(sflat.volume, 2), mass_g=round(sflat.volume * 2.70e-3, 3))
    cflat = extrude(crank_face(), T)
    export_step(cflat, os.path.join(OUT, 'yaw_crank_flat.step'))
    native.append(crank_native(cflat))
    rec['parts']['yaw_crank'] = dict(volume_mm3=round(cflat.volume, 2), mass_g=round(cflat.volume * 2.70e-3, 3))
    asm = Compound(native)
    export_step(asm, os.path.join(OUT, 'eye_drive_alu.step'))
    export_stl(asm, os.path.join(OUT, 'eye_drive_alu.stl'), tolerance=0.01)
    pins = []
    for w in ('upper', 'lower'):
        pn, info = click_pin(w)
        pins.append(pn)
        rec['parts']['click_pin_' + w] = dict(info, volume_mm3=round(pn.volume, 2), mass_g=round(pn.volume * 1.27e-3, 3))
    export_stl(Compound(pins), os.path.join(OUT, 'eye_click_pins.stl'), tolerance=0.005)
    # one pin for printing, standing on its shank end (axis +z)
    pp = pins[0].moved(Location((0, 0, 0)))
    bb = pp.bounding_box()
    pp = trsf(pp, [[0, 0, -1], [0, 1, 0], [1, 0, 0]], (0, 0, 0))
    bb = pp.bounding_box()
    pp = pp.moved(Location((-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z)))
    export_stl(pp, os.path.join(OUT, 'click_pin_print.stl'), tolerance=0.005)
    json.dump(rec, open(os.path.join(OUT, 'eye_links_alu.json'), 'w'), indent=1)
    print(json.dumps(rec['parts'], indent=1))


if __name__ == '__main__':
    main()
