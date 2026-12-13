"""The stones' backs ("end caps"): a 2.0 aluminium back disc on a printed body, and a 2.0 aluminium spacer ring behind
each 2 mm arm's ring (Kai, 2026-12-09: "fix the end cap and prepare the end cap for machining"; "Aluminium disc on a
body"). Usage:
    ~/.local/share/crown-cad/bin/python -I stone_backs.py          (build123d)
writes ../stone_backs/: disc.step/.stl and ring.step/.stl (flat, as cut, the face you see up), body_<arm>.step/.stl
(as printed, back face down), assembly_<stone>.step (the ring's frame) and stone_backs.json.

Why, and what it fixes in the stand-in oak cover: ../docs/metal-options.md, "Stone backs", and ../docs/stone-seats.md.
The numbers come from fusion_master.py (RING_OD, CAP_FLANGE_*, CRADLE_SCREW_R, M3_*, WIRE_SLOT, the four wire
directions from arm_layout); stone_bodies() there builds the same parts in the master.

The ring's frame, as stone_bodies(): origin on the arm's REAR face at the ring's centre, +z out of the engraved face,
the arm from 0 to ARM_T. The stone's long axis (and the cradle's two M3 inserts) is y.
"""
import json
import math
import os

from build123d import (Align, Axis, Box, Circle, Compound, Cone, Cylinder, Location, Plane, Pos, Rot, Solid, export_step,
                       export_stl, extrude)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'stone_backs'))

# --- from fusion_master.py --------------------------------------------------------------------------------------
ARM_T = 2.0
RING_OD, RING_BORE = 28.0, 20.0
CAP_FLANGE_D, CAP_FLANGE_T = 24.0, 3.0          # the printed LED cap Kai already has (made for the 4 mm arm)
CRADLE_SCREW_R = 6.8                            # the cradle's two M3 heat-set inserts, on y
M3_CLR_R = 1.7
WIRE_SLOT_W = 4.0
WRAP = 0.2                                      # the body runs round the cap's flange this much clear
WIRES = {'green': (-1.0, 0.0), 'yellow': (-1.0, 0.0),            # straight arms, right and left
         'pink': (-math.sqrt(0.5), math.sqrt(0.5)), 'gray': (-math.sqrt(0.5), -math.sqrt(0.5))}   # diagonal
BODY_OF = {'green': 'straight', 'yellow': 'straight', 'pink': 'diagonal_R', 'gray': 'diagonal_L'}

# --- the new stack ----------------------------------------------------------------------------------------------
RING_T = 2.0                                    # spacer ring: arm + ring = the 4.0 the printed cradles and caps were made for
Z_STACK = -RING_T                               # the rear face of arm + ring: the cap bears here
DISC_T = 2.0
BODY_T = 7.0                                    # the back stays 13 behind the arm's front, the look Kai approved 2026-12-01
Z_BODY = (Z_STACK - BODY_T, Z_STACK - 0.05)     # -9.0 .. -2.05
Z_DISC = (Z_BODY[0] - DISC_T, Z_BODY[0])        # -11.0 .. -9.0
FLOOR = 0.6                                     # PLA between the LED's joint and the aluminium disc
POCKET_D = 9.0                                  # the legs and the joint; 0.6 of wall to each M3 hole (r 6.8 - 1.7 = 5.1)
CSK_D, CSK_DEPTH = 6.3, 1.45                    # 90 degrees at the disc's back: a DIN 7991 head (6.0) sits flush
SCREW = 'M3 x 14 countersunk'                   # disc 2 + body + cap = 9 to the spigot's back, 5 into the 5.5 insert


def disc():
    d = Cylinder(RING_OD / 2, DISC_T, align=None).moved(Location((0, 0, Z_DISC[0])))
    for y in (CRADLE_SCREW_R, -CRADLE_SCREW_R):
        d -= Cylinder(M3_CLR_R, DISC_T + 2, align=None).moved(Location((0, y, Z_DISC[0] - 1)))
        d -= Solid.make_cone(CSK_D / 2 + 0.3, M3_CLR_R, CSK_D / 2 + 0.3 - M3_CLR_R,
                             Plane(origin=(0, y, Z_DISC[0] - 0.3), z_dir=(0, 0, 1)))
    return d


def ring():
    return (Cylinder(RING_OD / 2, RING_T, align=None) - Cylinder(RING_BORE / 2, RING_T + 2, align=None)
            .moved(Location((0, 0, -1)))).moved(Location((0, 0, Z_STACK)))


def body(wire):
    z0, z1 = Z_BODY
    b = Cylinder(RING_OD / 2, z1 - z0, align=None).moved(Location((0, 0, z0)))
    cap_back = Z_STACK - CAP_FLANGE_T - WRAP                 # -5.2
    b -= Cylinder(CAP_FLANGE_D / 2 + WRAP, z1 - cap_back + 1, align=None).moved(Location((0, 0, cap_back)))   # the cap
    floor = z0 + FLOOR                                       # -8.4
    b -= Cylinder(POCKET_D / 2, cap_back - floor + 0.01, align=None).moved(Location((0, 0, floor)))           # legs, joint
    wx, wy = wire                                            # the pair leaves toward the hub, open to the front
    ang = math.degrees(math.atan2(wy, wx))
    slot = Box(RING_OD / 2 + 2, WIRE_SLOT_W, z1 - floor + 1,
               align=(Align.MIN, Align.CENTER, Align.MIN)).moved(Location((0, 0, floor)))
    b -= slot.rotate(Axis.Z, ang)
    for y in (CRADLE_SCREW_R, -CRADLE_SCREW_R):
        b -= Cylinder(M3_CLR_R, z1 - z0 + 2, align=None).moved(Location((0, y, z0 - 1)))
    return b


def flat(part, up_is_back):
    """Lay a part flat for making: z 0..t, the back (-z) face up if up_is_back, else down."""
    p = part.rotate(Axis.X, 180) if up_is_back else part
    bb = p.bounding_box()
    return p.moved(Location((-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z)))


def main():
    os.makedirs(OUT, exist_ok=True)
    rep = dict(frame="the ring's: origin on the arm's rear face, +z out of the engraved face, the stone's long axis y",
               stack=dict(arm=[0, ARM_T], spacer_ring=[Z_STACK, 0], led_cap=[Z_STACK - CAP_FLANGE_T, Z_STACK],
                          body=list(Z_BODY), disc=list(Z_DISC)),
               screw=SCREW, parts={})
    d, r = disc(), ring()
    for name, part, back_up, mat in (('disc', d, True, '6061, 2.0 plate: one setup, back face up (the countersinks), T1 + T3; four'),
                                     ('ring', r, True, '6061, 2.0 plate: one setup, T1; four')):
        f = flat(part, back_up)
        export_step(f, os.path.join(OUT, name + '.step'))
        export_stl(f, os.path.join(OUT, name + '.stl'), tolerance=0.01, angular_tolerance=0.1)
        rep['parts'][name] = dict(material=mat, volume_mm3=round(part.volume, 1), grams_6061=round(part.volume / 1000 * 2.70, 2),
                                  valid=part.is_valid)
    for colour, wire in WIRES.items():
        bname = 'body_' + BODY_OF[colour]
        b = body(wire)
        if bname not in rep['parts']:
            f = flat(b, False)                                # back face down: everything opens upward, no supports
            export_step(f, os.path.join(OUT, bname + '.step'))
            export_stl(f, os.path.join(OUT, bname + '.stl'), tolerance=0.01, angular_tolerance=0.1)
            rep['parts'][bname] = dict(material='PLA (dark), printed back face down; or oak, one setup front up',
                                       volume_mm3=round(b.volume, 1), valid=b.is_valid,
                                       for_stones=[c for c, k in BODY_OF.items() if 'body_' + k == bname])
        asm = Compound(children=[d, r, b])
        export_step(asm, os.path.join(OUT, 'assembly_%s.step' % colour))
    json.dump(rep, open(os.path.join(OUT, 'stone_backs.json'), 'w'), indent=1)
    for k, v in rep['parts'].items():
        print('%-18s %s' % (k, v))


if __name__ == '__main__':
    main()
