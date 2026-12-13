"""Printable stone cradles and LED caps for the crown's four tumbled stones. Why: hardware/print/stones/README.md.

    ~/.local/share/crown-cad/bin/python -I -B stone_cups_print.py <seats.json> <out dir>

<seats.json> is stone_seats.py's output (run with the jaws Kai asked for: see the README). Writes
cradle_<colour>.stl and led_cap.stl, each lying in its print pose on z = 0, and prints a line per part.
The master's own cups (fusion_master.py, _cup_features) are not touched by this.
"""
import sys, os, json, math
from build123d import (Box, Cylinder, Polyline, Pos, extrude, make_face, export_stl, Align, Compound)

SEATS, OUT = sys.argv[1], sys.argv[2]
ONLY = sys.argv[3].split(',') if len(sys.argv) > 3 else None
OVERLAP = 0.10

# --- the master's interface (fusion_master.py), unchanged ---------------------------------------
ARM_T = 4.0                    # the arm the cradle's spigot passes through
RING_BORE = 20.0               # the arm ring's bore: spigot = this less 0.4
CUP_FLOOR = 2.5                # floor under the stone
CAP_FLANGE_D, CAP_FLANGE_T = 24.0, 3.0
LED_D, LED_RIM_D, LED_LEN = 5.0, 5.3, 8.6      # standard 5 mm through-hole LED (the master's numbers)

# --- Kai, 2026-12-06 ----------------------------------------------------------------------------
LED_BORE_D = 5.0               # "the LED actually presses into the thing": a nominal 5.0 bore prints about
#                                0.1-0.15 small, so the LED body is gripped. It replaces the dia 12 light tube.
LED_TIP_BELOW = 0.3            # the LED's tip sits this far under the stone's floor, not touching the stone
INS_R, INS_L = 2.0, 5.5        # M3 heat-set insert hole: dia 4.0, 5.5 deep, from the back of the spigot
SCREW_Y = 6.8                  # on the stone's long axis. Was 8.0 for M2 pilots: an M3 insert there would
#                                break out of the dia 19.6 spigot; at 6.8 it leaves 1.0 to the spigot's edge
#                                and 2.3 to the LED bore.
M3_CLR_R = 1.7                 # through the cap
LEG_SLOT = (4.0, 1.6)          # the LED's two legs leave the cap through this slot (width along x, y)

z_floor = ARM_T + CUP_FLOOR
led_tip = z_floor - LED_TIP_BELOW
led_base = led_tip - LED_LEN   # behind the arm's rear face (z 0), inside the cap's flange


def poly(loop, z):
    return Pos(0, 0, z) * make_face(Polyline(*[(float(x), float(y)) for x, y in loop], close=True))


def cradle(seat):
    depth = seat['seat_depth']
    spigot = Pos(0, 0, 0.2) * Cylinder(RING_BORE / 2 - 0.2, ARM_T + 0.5 - 0.2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    cup = extrude(poly(seat['outer'], ARM_T), amount=CUP_FLOOR + depth)
    body = spigot + cup
    body -= extrude(poly(seat['seat'], z_floor), amount=depth + 1.0)
    # The jaws are NOT fused into the body: hundreds of thin slab unions left jaw tops floating free
    # (OCCT gives up quietly). Each slab stays its own closed shell, overlapping the one below by
    # OVERLAP and the collar, and the STL carries them all; the slicer unions overlapping shells in
    # every layer. hardware/print/stones/README.md, "How the jaws are built".
    slabs = []
    for pr in seat['prongs']:
        z0 = z_floor + pr['z0'] - OVERLAP
        slabs.append(extrude(poly(pr['loop'], z0), amount=z_floor + pr['z1'] - z0))
    body -= Pos(0, 0, -1) * Cylinder(LED_BORE_D / 2, z_floor + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    for sy in (SCREW_Y, -SCREW_Y):
        body -= Pos(0, sy, 0.1) * Cylinder(INS_R, INS_L + 0.1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return Pos(0, 0, -0.2) * body, [Pos(0, 0, -0.2) * x for x in slabs]   # print pose: spigot's back on the bed


def led_cap():
    cap = Pos(0, 0, -CAP_FLANGE_T) * Cylinder(CAP_FLANGE_D / 2, CAP_FLANGE_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
    rim_top = led_base + 1.0
    # the LED's body passes up through the cap into the cradle; its rim is trapped in a seat whose
    # floor is at the LED's base, so the cap and the cradle's bore hold it from both ends
    cap -= Pos(0, 0, rim_top - 0.01) * Cylinder((LED_D + 0.2) / 2, 5.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    cap -= Pos(0, 0, led_base) * Cylinder((LED_RIM_D + 0.3) / 2, rim_top - led_base, align=(Align.CENTER, Align.CENTER, Align.MIN))
    cap -= Pos(0, 0, -CAP_FLANGE_T - 1) * Box(LEG_SLOT[0], LEG_SLOT[1], led_base + CAP_FLANGE_T + 1.01,
                                              align=(Align.CENTER, Align.CENTER, Align.MIN))
    for sy in (SCREW_Y, -SCREW_Y):
        cap -= Pos(0, sy, -CAP_FLANGE_T - 1) * Cylinder(M3_CLR_R, CAP_FLANGE_T + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return Pos(0, 0, CAP_FLANGE_T) * cap    # print pose: the flange's back on the bed


os.makedirs(OUT, exist_ok=True)
seats = json.load(open(SEATS))['stones']
for colour, seat in seats.items():
    if ONLY and colour not in ONLY:
        continue
    base, slabs = cradle(seat)
    p = os.path.join(OUT, 'cradle_%s.stl' % colour)
    export_stl(Compound(children=[base] + slabs), p)
    bb = base.bounding_box()
    top = max(x.bounding_box().max.Z for x in slabs)
    print('cradle_%-7s base valid %s solids %d vol %7.1f mm3, plan %.1f x %.1f; %d jaw slabs to z %.2f (jaws %.2f over the floor)'
          % (colour, base.is_valid, len(base.solids()), base.volume, bb.size.X, bb.size.Y, len(slabs), top, seat['prong_top']))
if ONLY and 'cap' not in ONLY:
    sys.exit(0)
cap = led_cap()
export_stl(cap, os.path.join(OUT, 'led_cap.stl'))
bb = cap.bounding_box()
print('led_cap        valid %s solids %d vol %7.1f mm3 box %.1f x %.1f x %.1f; LED base z %.2f, tip z %.2f (floor %.2f)'
      % (cap.is_valid, len(cap.solids()), cap.volume, bb.size.X, bb.size.Y, bb.size.Z, led_base, led_tip, z_floor))
