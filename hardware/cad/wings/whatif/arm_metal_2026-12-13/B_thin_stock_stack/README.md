# What-if B: the turntable arm from thin sheet (2026-12-13)

Kai, 2026-12-13: "Would you be able to make that out of aluminium but still 3D print the gear to go on it? Or make
some kind of machinable version of it. Maybe not the 10mm stock". This is the version that uses the stock he has
plenty of, with the fewest parts: **one flat piece of 5 mm 6061 and one printed gear**, in place of the one printed
`sector`. Nothing in `wings.py` is changed; this folder only proposes.

> **Status 2026-12-13: the files here show the two T-slot version, which the clash check found does not hold
> its nuts (Checks). The fix is one block screw at x -21 ("The fix"); it is specified but not yet rebuilt.**

![arm_B.png](arm_B.png)

## The design

Seen along the turntable axis (her W y), from the bed side of the old print up:

| W y | what | |
|---|---|---|
| -11 .. -7 | printed gear, the toothed layer | her 23T-equivalent teeth over SECTOR_TEETH, unchanged (the same solid as now, sliced) |
| -11 .. -5 | printed gear, hub and web | her hub plus the old arm's foot up to z -14, one flat 6 mm print |
| -5 .. 0 | **arm plate, 5 mm 6061** | the old arm's outline (axis to the block, 20 wide top), cut flat |

* **Arm plate**: exactly the old arm's section (`wings.arm_profile` clipped by `wings.arm_clip`), its few inside
  corners closed to R 1.65 as T1 leaves them, so it sits in the block's pocket (`ARM_NEST`) as the old arm did, its
  top bearing on the pocket ceiling at z -8. It is 29 x 34 x 5. Holes: three 3.4 countersunk from its top (+y) face
  (the turntable axis and the two gear bolts); two **T-slots** in its top edge, one under each of the block's two
  screws: a 3.4 slot down from the edge and a 3.4 x 6.3 window across it, 2.0 under the edge, that a DIN 562 M3
  square nut drops into. The block's own two M3 x 10 countersunk screws (unchanged, down from its front) thread into
  those nuts, so there is no thread in the metal and no tap.
* **Printed gear**: the old sector solid between y -11 and -5, cut off at z -14 (so only aluminium meets the block),
  with two 4.0 x 5.0 seats for M3 heat-set inserts in its top face. Teeth, hub and the 3.4 axis hole are the old
  part's own, so the mesh with the 25T pinion is unchanged by construction (checked below).
* **Turntable axis**: an M3 x 18 countersunk goes down from the plate's top, through the plate, the gear's hub and the
  brass sleeve in the leaf, out under the turntable washer, into an M3 nut (thread-locked). Its tip is flush with the
  nut. It replaces the M3 x 16 socket head that came up from below into an insert in the old arm's top face. The
  sleeve is still clamped between the hub's underside and the washer, so the turntable bearing is the same.
* Everything new stays inside the old sector's envelope (`parts.json`: the gear has 0 mm3 outside it; the plate has
  27 mm3, all of it where the old part had its insert holes).

Gear bolt positions (W x, z): (-28.94, -25.86) and (-25.69, -18.55), 10 and 18 up the arm's centre line from the axis.

## Stock

* **6061, 5 mm sheet, a 45 x 50 blank** (the part is 29 x 34; 8 all round for tape and two clamps clear of the
  outline). Nothing from the 10 mm plate.
* PLA for the gear (4.0 g).

## How it is cut (one setup, Carvera Z1)

Blank on double-sided tape, two clamps on the corners outside the outline, its +y face (the countersunk face) up.
Zero X/Y by jogging to the blank's corner, Z on the top with paper (no probe). Feature by feature, each roughed and
finished before the next (Kai's rule):

1. T1 (3.175 single-flute O): the three 3.4 holes, helical, through plus 0.3.
2. T1: the two T-slots, through: the 3.4 window and the 3.4 bolt slot out the top edge. Both are a hair wider than
   the cutter, so cut each as a 0.1 side-step contour, shallow step-downs (0.3 - 0.5): it is near full-width slotting.
3. T3 (90 deg chamfer): the three countersinks, 6.3 at the face, as contours round each hole (the tool is only
   3.175, as on the cassette clamp).
4. T1: the outline, contour, freeing cut last. No tabs.

By hand: deburr, check the square nuts drop into the windows. **Every feature is reachable with T1 and T3**: all
2.5D from one face, 5 deep (well inside the fixed 20 mm stickout), every inside corner at R 1.65 or more, every slot
3.4 wide (over T1's 3.175). T2, T4, T9, T12 are not needed; the M3 thread mill is not needed either.

Thin spots to know about: the window ends leave 0.85 (the x -15 slot, at the plate's +x edge) and 1.0 (the x -27
slot, at the clipped -x edge) of aluminium. They carry nothing (the nut bears up on the 2.0 ligament under the top
edge); if one chatters or breaks out, the window simply becomes open-ended and still works, the screw keeps the nut.

## The print (gear)

PLA, flat, the teeth's underside (W y -11) on the bed and the insert seats up, 34.4 x 33.4 x 6.0; no supports (all
walls straight up). 0.20 layers (hardware/print/profiles_a1, the functional-plate start), 100 % infill like the
swing pinion (5 walls), Textured PEI, 5 mm outer brim per the A1 rule (gap 0.1 so it snaps off the tooth tips; clean
the tip of every tooth), no ironing. Then press two M3 heat-set inserts into the top seats.

## Fasteners (all from Kai's list)

| | | |
|---|---|---|
| 2 x M3 x 10 countersunk | block front into the T-slot nuts | the block's existing two, unchanged |
| 2 x M3 x 10 countersunk | plate top into the gear's inserts | new |
| 1 x M3 x 18 countersunk | the turntable axis, down from the plate | replaces the M3 x 16 socket head |
| 2 x DIN 562 M3 square nut | in the T-slots | as in the aluminium cap |
| 1 x M3 nut | under the turntable washer, thread-locked | |
| 2 x M3 heat-set insert | in the gear | 3 in the old sector |

Lengths: if there is no M3 x 18 countersunk, an x 20 sticks 2 out under the nut (the check models x 18). Assembly: inserts into the gear; square nuts into the windows
(a bit of tape); plate onto the gear with its two M3 x 10; the plate's top into the block's pocket and the block's
two screws down into the nuts (set the plate's top face 1.8 off the pocket's back wall, see Risks); then the axis
screw down through the sleeve, washer and nut.

## Why it won't slip or shear

The load is an MG90S at stall, 0.2 N.m, through 25T on 23T (module 1): 16 N at the pinion's pitch circle, 0.18 N.m
on the gear.

* **Teeth**: unchanged in shape and material from the printed sector, so no worse than today (Lewis, 4 face, m 1:
  about 13 MPa against PLA's ~50).
* **Gear to plate**: clamped by three screws (two M3 x 10 into inserts at r 10 and r 18, plus the axis screw). Even a
  gentle 300 N per screw with PLA on aluminium (mu ~0.3) holds about 2.5 N.m by friction, 13 x the stall torque. If
  it did slip, the inner bolt alone takes 0.18 / 0.010 = 18 N in shear: under 1 MPa bearing on the insert, nothing
  for a steel M3.
* **Plate to block**: the top sits in the pocket (0.3 each side in x) and is pulled up onto the pocket ceiling by the
  two screws into square nuts; 0.18 N.m across the 12 between them is 15 N. The 2.0 ligament over each nut sees
  about 110 MPa at 500 N of screw load (6061-T6 yields at 275); in practice the countersunk heads in oak limit the
  load well below that: snug them, don't crank them.
* **The arm itself**: in its own plane it is about 8 x stiffer than the 12.5 PLA arm; across its thickness (the
  head's weight along the axis) 5 mm of 6061 is about 1.3 x the old 12.5 of PLA, and it does not creep.

## Mass

| | g |
|---|---|
| arm plate, 6061 | 6.7 |
| gear, PLA solid | 4.0 |
| **new total** | **10.7** |
| old printed sector, solid | 9.5 |

About 1.2 g heavier than the printed sector if that printed solid (less if it printed with sparse infill). A
lightening window through the middle of the plate would win most of that back; not drawn.

## What changes elsewhere

* **Oak block: nothing.** The plate has the old arm's section, so it fits the current `ARM_NEST` pocket, top on the
  same ceiling (z -8), the same two countersunk holes; the block's CAM in progress is unaffected. The plate's top
  face is at y 0, 1.5 under the old arm's, so 1.8 off the pocket's back wall instead of 0.3.
* **Turntable hardware**: `turntable_screw` becomes an M3 x 18 countersunk pointing down, plus an M3 nut under the
  washer (`fasteners_W.step`); sleeve and washer unchanged.
* **wings.py, if adopted**: `sector` splits into `arm_alu` and `sector_gear` in `Parts.swinging`, the turntable
  hardware as above, `MATERIALS` (5 mm 6061 one setup; PLA flat, inserts), and wings_check's pair sets
  (`FIXED_TOGETHER` for plate/gear/block/screws/nuts, `TURNS_ON` for the gear with pinion24 and leaf). Then the
  master in Fusion.
* Leaf, pinion24, the swing servo, base frame: unchanged.

## Checks

Run `arm_B.py check` (check_B.json, 2026-12-13, 9 min on 8 workers). Swing: beta from BETA_OUT - 6 (-13.5) to
BETA_IN + 6 (178.5), 25 steps plus out, folded and in; the new parts against every part of `Parts().base(beta)`, and
the old sector over the same sweep for comparison. Swinging group: s 0, 6, 12, the new parts against everything in
`Parts().swinging(s)` except `sector` and `turntable_screw` (replaced).

* **No unmeant clash anywhere.** Least clearances against the base (new / old part): gear to leaf 0.4 / 0.4, gear to
  leaf screws 0.8 / 0.8, gear bolts to leaf 1.4 (old sector 0.4), plate to pinion24 2.0, axis nut to base frame 1.07
  (old screw head 1.5), axis nut to leaf 0.6 (0.55), gear to swing servo 7.0 / 7.0. In the swinging group: gear web to
  block 0.21, plate to spread servo 3.1, block screws to the plate's slot 0.2, plate to column screws 5.0.
* **Gear mesh** (wings_check.gear_mesh logic: clear of the 25T, and turned +-3 deg off phase the pinion hits a tooth):
  in mesh at every pose from -13.5 to 178.5, clearance 0.07 (0.023 at BETA_IN), identical to the old sector at every
  pose. At 178.5 (6 past in) the pinion overlaps the half gear by 17.1 mm3, **exactly as the current sector does**: it
  is the teeth's in end, not this change (the servo has 7.8 turntable degrees spare there, so it is the existing
  margin question, README "Spinning the other way").
* **One real fault the check found: the T-slot nuts.** `arm_alu | block_nuts` overlap 4.6 mm3. A T1-cut window has
  round ends (R 1.7), so with the window's flat top only +-1.45 long the square nut's top corners hit the ends when
  the screw pulls it up, and it has no flat to bear on. To carry a 5.5 nut flat, the window must be 9.1 long (flat
  top +-2.85); at the block's screw x -15 that breaks out of the plate's edge (x -11), and two such windows do not fit
  in the 20 wide top at all. **So, with the block unchanged, no metal-only joint to the block fits a 5 mm plate.** See
  "The fix" below; it is not yet rebuilt or re-checked (the Mac was on its last few percent of battery).

## The fix (not yet built): one block screw in the middle

Replace the block's two arm countersinks (x -27 and -15, y -3) with **one at x -21, y -3** (front setup only; same
M3 x 10 countersunk; the pocket and the whole back setup unchanged). In the plate, one T-slot under it: the 3.4 bolt
slot from the top edge and a 3.4 x 9.1 window (end centres +-2.85), top at z -10. Walls to the plate's edges 5.5
both sides; the nut bears flat on the 2.0 ligament over 1.15 each side of the slot. One screw is enough: the plate's
20 wide top is pulled flat onto the pocket ceiling and sits between the pocket's x walls, so the swing torque (15 N
across the top) is taken by the pocket, and rocking it off the ceiling needs ~8 N.m against one snug M3. In
`arm_B.py`: `ARM_SCREWS -> ((-21.0, -3.0),)` (patch `wings.ARM_SCREWS` in memory before `Parts()`, which also moves
the block's hole and `head_screws`) and `WIN['half'] = 2.85`; then rerun build, check and the picture.

Block-unchanged fallbacks, both worse: (a) use only the block's left hole (x -27) with an M3 x 20 into a nut low in
the plate (z -19 .. -21, where the plate widens), at the cost of a 2 - 3 wide aluminium finger beside a 12.7 long
bolt slot; (b) keep the block screws in heat-set inserts in a printed top bar (the old arm's top, part of the gear
print) with the aluminium as the spine below it: PLA stays in the head's load path at the block, as today.

## Risks

* The T-slot as drawn does not work (above); the one-screw fix changes one hole in the block's front setup.
* The arm is located along the turntable axis (y) at the block by friction only: the pocket is open on -y and the
  nut's window runs through the plate. Set the plate's top face 1.8 off the pocket's back wall at assembly (a 1.8
  drill shank as a feeler); the screw's clamp (~150 N of friction) is 300 x the head's weight along the axis.
* Fastener lengths: one M3 x 18 countersunk (x 20 sticks 2 out under the axis nut; base frame clearance 1.07 there
  with x 18, not checked with x 20). Check what lengths are in the box.
* 1.2 g heavier than the printed sector printed solid.
* The gear's teeth are still PLA: the metal arm does not make the teeth stronger.

## Files

* `arm_B.py` builds everything from `wings` (read-only) and runs the checks; `arm_B_geom.py` the plain numbers the
  picture shares; `arm_B_picture.py` the picture (gaze venv).
* `step/`, `stl/`: `arm_alu_5mm_cut_pose` (on z 0, countersunk face up), `arm_alu_5mm_W`; `gear_pla_print_pose` (teeth
  side on the bed), `gear_pla_W`; `fasteners_W` (the new screws and nuts, placed). W = the swinging frame.
* `parts.json` (sizes, volumes, mass, outline), `check_B.json` (every clearance), `arm_B.png`.
