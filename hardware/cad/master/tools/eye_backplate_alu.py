"""The eye's back plate, flat, for 2 mm aluminium plate (or printed). Usage:
    ~/.local/share/crown-cad/bin/python -I eye_backplate_alu.py          (build123d)
writes ../eye_back_split/eye_backplate_alu.step, .stl (native frame) and eye_backplate_alu.json.

The master's eye_backplate (fusion_master.py, backplate_bodies) with three changes, so it cuts from sheet on
the Z1 with the 3.175 bit: the front is flat instead of the 400 mm arc, the four M2.5 clearance holes are 3.4 like
the ear holes, every inside corner is R 1.65, and the ring's top edge stops at -7.8 with the ears'. Why, and what the oak gives up for the flat seat:
../docs/eye-back-split.md, "The back plate in aluminium".
"""
import json
import math
import os

from build123d import (Circle, Cone, Face, Location, Polyline, Rectangle, Vector, Wire, export_step, export_stl,
                       extrude)
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepTools import BRepTools_WireExplorer
from OCP.TopAbs import TopAbs_REVERSED
from OCP.gp import gp_Pnt, gp_Vec

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.normpath(os.path.join(HERE, '..', 'eye_back_split'))

# --- from fusion_master.py, native frame (x up the module, y across, z out of the face) --------------------------
EYE_RING_Z = -12.89            # the cover arc's crest
# 2.0 since 2026-12-09 (Kai: "I don't want to use 3 mil. Can we just stick with 2 mil?"). The front stays on the eye's
# crest, so the eye, the oak front and the hub covers don't move; the saddle takes up the 1.0 behind (a 1.0 land under
# the plate), and under each ear the wing's 2.0 side plate sits on the straight arm's tab, the arm 1.0 further back
# (docs/eye-back-split.md, "2 mm").
PLATE_T = 2.0
PLATE_T_AS_DRAWN = 3.0         # what the saddle, arms and pod_bias's rib were placed for
Z0 = EYE_RING_Z - PLATE_T      # -14.89, the rear face, on the saddle's 1.0 land
EYE_DISC_R = 33.7
EYE_RAMP_XN = -7.4
EYE_WINDOW_R = 26.5
SCREW_BOSS_R = 0.0             # was 4.5 at 3.0: a membrane round each countersink inside the window; at 0.5 thick it
                               # would do nothing, so the window is a plain through circle
# ONE SETUP, FRONT UP (Kai, 2026-12-09: "why do we need to flip the plate? ... Can you redesign it ... so it doesn't?").
# Nothing is cut from the rear: no countersinks (button-head M2.5 on washers instead; the saddle's land is pocketed for
# the two upper heads, the lower two have nothing behind them) and no ring relief (with the saddle's 1.0 land the rear
# face clears pod_bias's rib by 0.65). Only the ears' planes need the front, so everything is cut from the front.
ONE_SETUP_FRONT = True
RELIEF_PLANE = EYE_RING_Z - PLATE_T_AS_DRAWN + 1.5   # -14.39: where the rear relief's floor was at 3.0
PLATE_RELIEF = 0.0 if ONE_SETUP_FRONT else RELIEF_PLANE - Z0
PLATE_SCREWS = ((-24.82, 17.38), (-24.82, -17.38), (-12.81, 27.46), (-12.81, -27.46))
TAB_ZC, EYE_Z0, TAB_H = -5.5, 8.0, 9.6
XN = TAB_ZC - EYE_Z0           # -13.5, the ears' hole line
SADDLE_XL = 47.5
EAR_Y = (36.5, 43.5)
RING_RELIEF = (PLATE_RELIEF, 9.5)   # depth, half width; below the saddle, where pod_bias's rib passes (same floor)
RELIEF_X1 = -(17.0 / 2 + 0.2 + 3.0) - EYE_Z0   # -19.7
CSK_R = 2.75                   # the countersink at the rear face, 90 degrees

# --- the changes ----------------------------------------------------------------------------------------------
FRONT_Z = Z0 + PLATE_T         # -12.89: flat, the full sheet. The oak's seat is flat at FRONT_Z + SEAT_GAP
SEAT_GAP = 0.05                # as the master's PLATE_SEAT_GAP
HOLE_D = 3.4                   # every hole: one circular bore with the 3.175 bit (Ø2.8 cannot be bored with it)
CORNER_R = 1.65                # every inside corner: the 3.175 bit plus a little
# the hub covers (wood, fusion_master.py) clamp onto the ears' front, their undersides on the 400 mm arc: over the
# ear's width that arc is 0.04 off its chord, so each ear's front is that chord, one plane 1.6 degrees off flat
EYE_BACK_R, EYE_BACK_CX, EYE_BACK_CZ = 400.0, -25.2, -412.89
HUB_Y0 = 30.0                  # where the hub covers start over the ears (measured from ref/built_eye_back)
FACET_Y0 = HUB_Y0 - 1.0        # the ears' plane starts here; inboard of it the front is flat
FACET_DROP = 0.01              # the plane through the arc less this at both ends of the ear (the master: 0.05 overall)
TOOL_D = 3.175


def concave_vertices(face):
    """Vertices where the material turns in (material on the left of each oriented wire, so a right turn)."""
    out = []
    for w in face.wires():
        ex = BRepTools_WireExplorer(w.wrapped, face.wrapped)
        edges = []
        while ex.More():
            edges.append(ex.Current())
            ex.Next()
        tans = []
        for e in edges:
            c = BRepAdaptor_Curve(e)
            a, b = c.FirstParameter(), c.LastParameter()
            p, v = gp_Pnt(), gp_Vec()
            c.D1(a, p, v); t0 = Vector(v.X(), v.Y(), v.Z()).normalized(); p0 = Vector(p.X(), p.Y(), p.Z())
            c.D1(b, p, v); t1 = Vector(v.X(), v.Y(), v.Z()).normalized(); p1 = Vector(p.X(), p.Y(), p.Z())
            if e.Orientation() == TopAbs_REVERSED:
                t0, t1, p0, p1 = -t1, -t0, p1, p0
            tans.append((t0, t1, p0, p1))
        n = len(tans)
        for i in range(n):
            t_in, t_out = tans[i][1], tans[(i + 1) % n][0]
            if t_in.cross(t_out).Z < -math.sin(math.radians(3)):
                out.append(tans[i][3])
    return out


def rounded(face, label, log):
    pts = concave_vertices(face)
    if not pts:
        return face
    vs = [v for v in face.vertices() if min((Vector(v.X, v.Y, v.Z) - p).length for p in pts) < 1e-4]
    log.append('%s: %d inside corners to R %.2f' % (label, len(vs), CORNER_R))
    return face.fillet_2d(CORNER_R, vs)


def main():
    log = []
    # the master's ears stop at -7.8 (clear of the diagonal arms and the hub covers) and its ring at -7.4, which
    # leaves a 0.4 mm nub where they meet that the bit cannot cut: the whole top edge is at -7.8 here
    ex0, ex1 = XN - TAB_H / 2 - 0.9, min(XN + TAB_H / 2 + 0.9, EYE_RAMP_XN)      # -19.2 .. -7.8, as the master
    disc = Circle(EYE_DISC_R) & Rectangle(60, 80).moved(Location((ex1 - 30, 0)))
    ears = [Rectangle(ex1 - ex0, SADDLE_XL - 26.0).moved(Location(((ex0 + ex1) / 2, s * (26.0 + SADDLE_XL) / 2)))
            for s in (1, -1)]
    foot = disc + ears[0] + ears[1]
    window = Circle(EYE_WINDOW_R)
    bosses = [Circle(SCREW_BOSS_R).moved(Location((x, y))) for x, y in PLATE_SCREWS] if SCREW_BOSS_R > 0 else []
    strip = Rectangle(40, 2 * RING_RELIEF[1]).moved(Location((RELIEF_X1 - 20, 0)))
    holes = [Circle(HOLE_D / 2).moved(Location((x, y))) for x, y in PLATE_SCREWS]
    holes += [Circle(HOLE_D / 2).moved(Location((XN, s * y))) for y in EAR_Y for s in (1, -1)]

    open_rear = window
    for b in bosses:
        open_rear = open_rear - b
    rear = foot - open_rear - strip          # z0 .. z0 + PLATE_RELIEF: the ring, the ears (and any bosses into the window)
    front = foot - window                    # z0 + PLATE_RELIEF .. FRONT_Z: the ring and the ears
    layers = []
    stack = (('front', front, Z0, FRONT_Z),) if PLATE_RELIEF <= 0 else \
        (('rear', rear, Z0, Z0 + PLATE_RELIEF), ('front', front, Z0 + PLATE_RELIEF, FRONT_Z))
    for name, sk, z_a, z_b in stack:
        fs = [rounded(f, name, log) for f in sk.faces()]
        for h in holes:
            fs = [f - h for f in fs]
            fs = [g for f in fs for g in (f.faces() if hasattr(f, 'faces') else [f])]
        for f in fs:
            layers.append(extrude(f.moved(Location((0, 0, z_a))), z_b - z_a, dir=(0, 0, 1)))
    plate = layers[0]
    for s in layers[1:]:
        plate = plate.fuse(s)
    plate = plate.clean()
    arc = lambda x: EYE_BACK_CZ + math.sqrt(EYE_BACK_R ** 2 - (x - EYE_BACK_CX) ** 2) - FACET_DROP
    za, zb = arc(ex0), arc(ex1)
    zf = lambda x: za + (zb - za) * (x - ex0) / (ex1 - ex0)
    wedge = Face(Wire(Polyline((-45, 0, zf(-45)), (0, 0, zf(0)), (0, 0, -11.0), (-45, 0, -11.0), close=True)))
    for sgn in (1, -1):
        y0 = FACET_Y0 if sgn > 0 else -60.0
        plate -= extrude(wedge.moved(Location((0, y0, 0))), 60.0 - FACET_Y0, dir=(0, 1, 0))
    log.append('ears: front on the plane z %.3f at x %.1f to %.3f at x %.1f (%.2f deg), from |y| %.1f out' % (
        za, ex0, zb, ex1, math.degrees(math.atan((za - zb) / (ex1 - ex0))), FACET_Y0))
    for x, y in ([] if ONE_SETUP_FRONT else PLATE_SCREWS):   # from the rear: 90 degrees, r CSK_R at the face
        r = HOLE_D / 2
        plate -= Cone(CSK_R + 0.3, r, CSK_R + 0.3 - r, align=None).moved(Location((x, y, Z0 - 0.3)))
    plate = plate.clean()

    export_step(plate, os.path.join(D, 'eye_backplate_alu.step'))
    export_stl(plate, os.path.join(D, 'eye_backplate_alu.stl'), tolerance=0.01, angular_tolerance=0.1)
    bb = plate.bounding_box()
    spec = {'frame': 'eye native, mm', 'rear_z': Z0, 'front_z': FRONT_Z, 'thickness': PLATE_T,
            'oak_seat_z': FRONT_Z + SEAT_GAP, 'seat_x_max': EYE_RAMP_XN + 0.15,
            'hole_d': HOLE_D, 'corner_r': CORNER_R, 'tool_d': TOOL_D,
            'cuts': {'from rear': [] if ONE_SETUP_FRONT else [
                                   'outline, through', 'window less the four bosses, through', '8 holes Ø%.1f, through'
                                   % HOLE_D, 'ring relief %.1f deep, |y| < %.1f, x < %.1f' % (RING_RELIEF[0],
                                                                                             RING_RELIEF[1], RELIEF_X1),
                                   '4 countersinks, 90 deg, Ø%.1f at the face' % (2 * CSK_R)],
                     'from front': (['outline, through', '8 holes Ø%.1f, through' % HOLE_D] if ONE_SETUP_FRONT else [])
                                   + ['window Ø%.1f, %s' % (2 * EYE_WINDOW_R, 'through' if ONE_SETUP_FRONT else
                                                            '%.1f deep' % (FRONT_Z - Z0 - PLATE_RELIEF)),
                                    'each ear beyond |y| %.1f: a plane, z %.3f at x %.1f to %.3f at x %.1f (one 3D '
                                    'parallel pass)' % (FACET_Y0, za, ex0, zb, ex1)]}}
    json.dump(spec, open(os.path.join(D, 'eye_backplate_alu.json'), 'w'), indent=1)
    for s in log:
        print(s)
    print('eye_backplate_alu.step: %d solid(s), %.3f cm3 (%.1f g in 6061, %.1f g in PLA), valid %s; '
          'x %.2f..%.2f, y %.2f..%.2f, z %.2f..%.2f' % (
              len(plate.solids()), plate.volume / 1000, plate.volume / 1000 * 2.70, plate.volume / 1000 * 1.24,
              plate.is_valid, bb.min.X, bb.max.X, bb.min.Y, bb.max.Y, bb.min.Z, bb.max.Z))


if __name__ == '__main__':
    main()
