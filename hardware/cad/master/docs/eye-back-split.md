# The eye's back in two: an oak motor plate and an oak cup (2026-12-06/07)

Kai, 2026-12-06, in order:
- "make a version of the I back that can be machined ... splitting the back into two pieces";
- "have the back of the motors be on the [wood] ... have the back of it be like a cup, so the PCB kind of mounts to
  the back plate, but it's like on the lid";
- "make sure that there's enough cable management stuff to get through to the different levels ... make the cap a
  bit bigger, so then I can route cables up through the holes";
- "untilt the board. Just have it be mounted flat";
- the fishing eye for the elastic: about 52.5 long, holes 42.5 apart, "bolted rather than screwed", tapered M3
  countersunk with a nut;
- "they don't need a lot of room ... just a small slot ... machine channels so that it can go up through the thick
  sides";
- "I want to not have to remachine the front bit of it again";
- "make the back cup the same width as the rest of the back which gives more room for cable management";
- "do it into the master code";
- 2026-12-07: "can you make the printed cup machinable".

Built from the master's eye (`ref/eye_v63_bodies.mesh.json`, the skirt, `eye_pivot.json`, the back plate and the
saddle). The oak front as cut (`cnc/block1/front2`) is not changed: the plate fits its six holes and its rebate.

![the split](../eye_back_split/eye-back-split.png)

![the plate's two sides](../eye_back_split/eye-back-wood-sides.png)

![the cup's two sides](../eye_back_split/eye-back-cup-sides.png)

## The pieces

| piece | what | size |
| --- | --- | --- |
| `eye_back_wood` | oak plate: the old cover down to a flat back at z −15, plus v63's 1 mm lip | 104.3 × 85.1 × 17.5 mm (15 + lip, and the ramp's start), 52.9 cm³ |
| `eye_back_cup` | the cup: everything behind the plate, the plate's full outline at full depth (since 2026-12-10, "One face on the back"), hollow, with the board on posts from its lid. Oak by default; `--printed` gives the PLA one | 68.3 × 85.1 × 17.4 mm, 20.0 cm³ in oak |
| `eye_pitch_seat` | the master's pivot block grown 5 mm down into a slot across the plate's ring | 7.1 × 8.1 × 9.2 mm |
| `eye_backplate_alu` | the master's back plate made flat, for 3 mm 6061 or printed (2026-12-07) | 25.9 × 95.0 × 3.0 mm, 2.33 cm³: 6.3 g in 6061, 2.9 g in PLA |
| `eye_board_ref` | BC-EYE (45 × 35 × 1.6) and its 4.5 mm parts envelope, where it sits | reference, not a part |

### The oak plate

- **The motors sit on oak.** The pitch, upper-lid and lower-lid servo cases rest on a 2.5 mm oak floor: the pocket
  floor is at −12.5, as in v63, and the plate's back is at −15. The yaw servo hangs over the yaw window, as in v63;
  its back faces the front.
- **Three cut depths from the face, nested,** so they machine from the top with a flat bit:
  - −6 for the horn and link clearances;
  - −12.5 for the motor pockets;
  - through for the eye hole, the yaw window, v63's two wire holes, the wire slots and the side channels.
- **Flat back at −15.** Under the ring it is faced flat at −12.84, out to x −7.25, where the flat back plate seats
  (0.05 off its front). It used to follow the master's R400 arc there; flat costs at most 0.45 mm of oak. Past that
  the plate keeps the start of the 1-in-3 ramp, and the cup's thin edge in the side wings.
- **Walls 1.5 mm or more; inside corners R 1.65** (the 3.175 bit), with dog-bones at the servo cases' corners. No undercut: of 25,662 vertical
  lines, one meets the plate twice, a facet sliver at an outline corner.
- **Holes bored:** M3 clearance Ø3.4 with the 3.175 bit; Ø2.1 pilots with the corn bit; countersinks with the 90°
  bit.
- **Wires:**
  - a slot 3.4 wide through the floor at each motor's far end, where the case ends;
  - four channels, 3.4 × 9 stadiums, straight down through the thick sides at (26, 31), (47, 33), (32.5, −27.5)
    and (55.5, −34.5). Each drops straight into the room beside the board.
- **The oak front's six screws keep their wood.** Every new hole and channel stays 1.5 mm or more off their Ø2.1
  pilots, and the check measures 1.5 mm of oak round every pilot over its whole depth. Until 2026-12-07 it did
  not: the CAM prep found an M3 head 1.4 mm from the front screw at (62, 32), and a channel touching the one at
  (19.5, 28.5). The M3s and channels moved to fix that.

### The cup

**Machined in oak (Kai, 2026-12-07).** The same shape as the printed cup, made to cut from two sides with a page
turn. `tools/eye_back_split.py --printed` still builds the printed one.

- **No undercut.** Its outside is the master's back, a single surface seen from below. Its room is open to the rim
  in every column. One vertical line in 25,588 meets it twice, a facet sliver.
- **Side 1 (the rim up)** clears the room with the 3.175 bit. The deepest cut is 14.7 from the rim, inside the 17
  reach.
  - Wherever the bit cannot get, the oak is left: inside corners become R1.6 fillets, and gaps of under 3.2 round
    the pillars and posts are closed (0.6 cm³ in all, checked level by level).
  - Pillars and posts nearer a wall than 3.4 are joined to it by a web.
  - The floor follows the lid's slope, so a flat bit leaves its usual steps there.
- **Side 2 (the back up)** surfaces the back, one face with a level land across it for the fishing eye (since
  2026-12-10; until then a raised 10 × 54 pad, "One face on the back").
- **Walls and lid 2.5.** At 3.0 the board no longer fits along its length.
- **Screws thread the oak:**
  - M3 × 20 countersunk into Ø2.5 × 8 pilots in the pillars;
  - M2 into Ø1.6 × 5 pilots in the board's posts.
  - Both pilot sizes are bored with the corn bit.
- **Fishing eye:** straight holes through the land and lid. Each nut sits in a flat-floored hex pocket with corner
  reliefs for the corn bit, 3.0 of oak under it. Screw length = the eye's base + 5.4.
- **USB:** the window is a notch open from the rim, so it cuts from side 1; the plate closes its top.

The printed cup's notes follow, kept for `--printed`. Since 2026-12-10 it has the oak cup's outside (without the land:
its holes are normal to the lid) and is built round the plate as cut, so its board sits where the oak cup's does,
5.2 under the plate ("One face on the back").

- **Outside:** the master cover's, below the plate, minus v63's printed strap bail (the fishing eye replaces it),
  and **the plate's full width from x 6 up**. Kai: "the same width as the rest of the back". Below the skirt,
  v63's body narrowed to the hatch's ±31.6; now the sides drop straight from the outline (±41) to the back's line.
  It starts at x 6 because the master's saddle stands behind the eye out to y ±47.5 up to x 3.7. (In fact it
  started at x 10.5: below that the rays that found the back fell in the eye's window. Fixed 2026-12-10.)
  - Against the saddle, the back plate, the arms, the stones and the hub covers: 0.00 mm³.
  - The gap to the head is 5.74 mm against 5.75 for v63's cover and hatch. That is the stage `head` model's
    horizontal distance, nearest at the hatch's foot, which the widening does not touch.
- **Inside:** hollow, with walls and lid 2.0 mm. Either side of the board there is about 15 mm of room, from
  y ±23.5 to the walls at about ±38. Below x 6, where the skirt's wings are only 3–5 mm deep, they stay solid.
- **The board, flat:**
  - It is at x 29.8..64.8, y ±22.5, with its back at z −22.26 and its parts side up toward the plate.
  - There is 5.2 mm over it for parts in the oak cup (5.7 in the printed one), against the 4.5 envelope.
  - It stands on three posts from the lid at its M2 holes (H1, H2, H3 of `EEG 1.kicad_pcb`). Each post takes an M2
    heat-set insert, Ø3.2 × 4.
  - Its USB-C edge is 1 mm off the far wall, with a 13 × 7.5 window there for the plug.
- **The fishing eye:**
  - Two Ø3.4 holes, 42.5 apart, at x 46, normal to the lid. The elastic runs along x under it, as it did under the
    bail.
  - The nuts sit on the lid's inside face in hex pockets. A nut's top is 1.36 below the board.
  - Screw length: the eye's base thickness + 4.4 (tapered M3 countersunk, ISO 10642).
  - The head is 15.6 mm off the lid there.
- **Plate to cup:** 4 × M3 countersunk ×20, down through the plate into M3 heat-set inserts (Ø4.0 × 5.8). The
  inserts sit in pillars that stand on the lid, at (23, 23), (56, 35), (25, −32) and (57, −28).
- **Printing:** rim down, which is flat and the largest face. The lid becomes a ceiling, so tree supports go inside
  the cup, where they come out through the open rim.

### Assembly

1. Printed cup only: press the inserts in (four M3 in the pillars, three M2 in the posts). The oak cup takes the
   screws straight into its pilots.
2. Fit the fishing eye: bolts through the lid from outside, nuts into the pockets.
3. Screw the board onto the posts (M2 × 6).
4. Bring the wires up through the side channels or the floor slots to the motors.
5. Put the motors in the plate.
6. Screw the plate onto the cup with the four M3 × 20 countersunk screws.
7. Fit the pitch seat in its slot with the axle, the gimbal, the oak front (its six M2.5 into the plate's Ø2.1
   pilots, lengths as now) and the flat back plate (M2.5 × 8 countersunk into Ø2.1 pilots from behind).

## Checks (`tools/eye_back_split.py`, `tools/eye_back_split_sweep.py`)

| check | result |
| --- | --- |
| plate, cup and seat against the master front, the oak as cut (placed by its holes to 0.000 mm), both back plates (the master's and the flat one), the saddle, the arms, stones and hub covers, the board and its envelope, each other and every v63 body, at rest | **0.00 mm³** everywhere, except plate against cup 0.15 mm³, a tangent sliver where the cup's leading edge meets the plate |
| motors on oak | pitch, upper and lower: case bottom −12.19, oak at −12.50 |
| gap to the head | 5.84 mm since 2026-12-10, 5.74 before (v63's cover and hatch 5.75); the sampling moves it about 0.1 between builds |
| sweep over pitch ±25 × yaw ±30 (81 poses), and lids a full turn | 0.00 mm³ against all three and the flat back plate; nearest: gimbal ring to the seat 0.13 (the master cover reads the same), to the plate 0.91, to the cup 8.7 (8.69 for the cup of 2026-12-10), to the flat back plate 7.28 (the master's 7.31) |
| the plate's STEP against its mesh | 52.84 against 52.82 cm³; valid as written, but OCCT's checker flags it after reading the file back (a tolerance issue on its many-sided faces). Fusion heals on import; if it doesn't, use the STL. The flat back plate's STEP reads back valid, 2.326 cm³ |
| the flat back plate against the saddle, the four arms, the hub covers, the master front and pivot block, and the oak plate, cup and seat, at rest | **0.00 mm³**. It bears on the saddle and the straight arms, as the master's does. Nearest: hub covers 0.05, oak plate 0.05, diagonal arms 0.20 |

**Not checked:**
- in Fusion, and the `backsplit` stage itself has not been run;
- a slice;
- the real servos' wire exits: the floor slots assume the far end;
- what the fishing eye looks like underneath;
- how tall BC-EYE's fitted headers are: there is 5.7 mm over the board.

The STL meshes are valid for manifold, but trimesh flags a few touching edges (8 on the plate, about 30 on the cup)
from float32 rounding. The slicer and CAM don't mind.

## M3 heads in the lip (2026-12-07, from the CAM)

Three of the four plate-to-cup M3s sit in v63's register lip, which stands 1 mm above the split face. T3, the 90°
chamfer bit, has 1.54 mm of flute, so cutting a plain countersink there put its shank into the lip all round; the
caps' spindle stall was the same thing. Each head's seat is now:
- the lip cut away within r 4.7, down to the face;
- a counterbore r 3.8 × 0.35;
- the 90° cone from r 3.3 at that floor down to the Ø3.4 hole.

An ISO 10642 head (dk 6.72 at most) sits about 0.3 under the face. The oak front stands on the lip in its 1.15
rebate, so nothing reaches into the cleared patches. The M3s keep 1.5 mm of oak from the front screws' pilots
counting the counterbore, which moved them again: (23, 23), (56, 35), (25, −32), (57, −28). The channels moved with
them, to (26, 31), (47, 33), (32.5, −27.5) and (55.5, −34.5).

## Corners for the 3.175 bit (2026-12-07, from the CAM)

The plate's pockets and openings were rounded for the 1.0 corn bit (R 0.55). That bit snapped on 2026-12-06, and
the 2.0 can't reach the bottom of a 12.5 mm motor pocket without its shank rubbing. So the plate is now modelled with
the 3.175 bit's own corners, R 1.65. With those corners the pitch, upper-lid and lower-lid servo cases met their
pocket corners (0.02–0.04 mm³), so each case corner has a dog-bone: a disc just over the bit's size, centred one
bit-radius in from the corner along its bisector. It cuts about 0.5 mm into each wall. Every check is 0.00 again.

The cup's nut pockets are modelled as the Z1 cuts them: 5.9 across flats with the 2.0 corn bit's R 1.0 corners. A
5.5 nut's corners (r 3.175) clear the rounded ones (3.25), and the nut can't turn (inradius 2.95).

## Pilot depths and the corn bit

The 1.0 corn bit (T5) has 7 mm of flute, so every pilot it bores stops at 6.8:
- the oak front's M2.5 at the shoulders (they used to reach 7.7);
- the back plate's M2.5 × 8 (the master asks 7.0);
- the cup's M3 pillars (they were 8).

Every screw still has its thread: M2.5 × 20 at the shoulders reaches −6.2, and M3 × 20 goes 5.2 into the cup.

## One face on the back (Kai, 2026-12-10)

Kai, dictated: "Can you update the version of the back cup? Because it's still got like a weird step on the like back
of it. It's got like a weird step that I don't want there. On like the back face. With the blocks that cover the
motor, can you make it stretch like the rest of the plate?" Then: "also the oak cup".

![before and after, the cup alone](../eye_back_split/review/cup_before_after_2026-12-10.png)

![before and after, assembled](../eye_back_split/review/cup_assembled_before_after_2026-12-10.png)

**The reading.** "Not stepped" means one continuous outer face, as for the caps (`cap-shapes.md`). The cup's back
had four steps, measured on the 2026-12-08 cup:
- **the fishing eye's pad** (the step he means, most likely): a level block 10 × 54 on the sloping lid, standing
  2.2 proud at its lower edge (x 41) and 0 at its upper (x 51);
- **a seam across the back at x 26**, where v63's hatch met the legs' 1-in-3 ramp: a kink and a small drop (0.33
  from x 25.5 to 26.0, against the ramp's 0.17);
- **the legs beside the eye's window** ("the blocks"): ±32 wide up to x 10.5, inside the plate's ±34.0–34.6, so
  the plate's edge showed beside them, 3.4 to 4.6 above the leg's back. The doc said the full width started at
  x 6; it started at 10.5, because the rays that found the back fell in the eye's window below that;
- **the top end**: past x 68.2 only v63's shallow shelf (its back at −23.6 to −25.2) reached the outline, a ledge
  about 8 deep along the top edge, and the hatch's last 0.2 mm stood proud of v63's flat top end at x 66.

The pad and the seam are the only steps on the back face itself, so the step he means is one of them, most likely
the pad. "Stretch like the rest of the plate" fits the legs and the top end, where the cup stopped short of the
plate's outline. Nothing there is behind a motor, so that part is a reading. All four are fixed.

**What changed (`tools/eye_back_split.py`: `back_line`, `cup_exterior`, `cup_room`, `main`).** The cup's outside is
its own back line z(x), the same right across, from the cup's foot to the outline's top end, and its sides drop
straight from the plate's outline down to it everywhere:
- legs: v63's 1-in-3 ramp, as before (the saddle stands 0.5 behind it up to x 3.7), now out to the plate's outline;
- the ramp rounds into the hatch plane by a parabola over x 24.2–30.2 (it only takes oak away: 0.19 at x 26);
- the hatch plane rounds onto v63's flat bottom (−32.4) over x 63.7–66.7, and that runs out to the outline;
- **the fishing eye's land** (oak only): level at z −28.57 (the hatch plane's height at x 46) over x 41–51, right
  across, joined to the plane above and below by cubics tangent to both over 10 mm (x 31–41, 51–61). It stands at
  most 1.15 proud of the plane (x 39) and 1.15 under it (x 53); the blends are 22° at their steepest. A level seat
  is still needed: the holes are straight down, so the eye's countersunk heads need a level face;
- the room follows the new outside (lid and walls 2.5 everywhere), but only up to x 68, so its far wall and the
  board's USB edge 1.0 off it stay where they were. The far end is simply thicker.

**What didn't:** the board (x 29.8–64.8, back at −21.82, 5.2 over it), the four M3 pillars and their Ø2.5 × 6.8
pilots, the three M2 posts and their pilots, the side channels and rim grooves, the USB notch, the fishing eye's
holes (46, ±21.25, 42.5 apart, the elastic still runs along x between them), the screw length (the eye's base +
5.4) and the 3.0 of oak under each nut. The nut pocket floors are 1.0 higher with the land (−25.57): a nut's top is
1.35 below the board (2.35 before; the printed cup has 1.36), its boss 1.0. Posts H2 and H3 are 1.0 longer and 1.2
shorter, as the floor under them follows the land.

**The plate is untouched.** It is being cut. `exterior_below()` is unchanged and the plate, the board, the M3s and
the channels are still placed from it, in the oak room (`PLATE_ROOM`, for `--printed` too). The builder no longer
writes `eye_back_wood.stl` (`--write-plate` would): it reads the file back and checks its own build against it, to
0.155 mm³. Every plate field of `eye_back_split.json`, the seat, the board reference and the `ref_*` files came out
byte for byte the same.

**One slit stays,** beside the legs: from x 2.3 to 10.5 the plate as cut has its back at −13.9 to −14.5 between
|y| 32 and its outline (v63's side wall), above the cup's flat rim at −15. So there is a slit 1.1 (x 3) to 0.6
(x 9) high and 2.0–2.3 deep, open to the side; the hub cover hides it up to x 7.5. Closing it would mean a raised,
sloping strip on the cup's rim side, a 3D cut on side 1. Not done: Kai's call. On the plate as cut (its CAM's
height-map simulation, `hardware/cnc/eye_back/stock_123.9x125.8/nc/plate/eye_back_plate_sim.npz`) the bit leaves up
to 0.46 of extra wood at the foot of that step, so there the slit is 0.49 at least.

**The "skirt" in `eye_back_wood.stl` is not wood (2026-12-10, from the machining session's check).** The plate's STL
carries a double-walled sheet of zero thickness along the old legs' outer edge, |y| 31.8 to 32.45, x 2.3 to 10.5,
hanging from −15 to −16.51: the 2026-12-08 build's `under` piece meeting the old cup's wall. Its surface points lie
inside the widened legs, which is what a surface-point check reports (70 points, 1.51 deep). It has no volume:
- sections through it at z −15.1 to −16.45 have area 0.0000 mm² (beside the legs, x over 2.4);
- `contains` finds no point of the plate below −15 there, on a 0.25 × 0.05 grid;
- the plate and the new cup intersect in 0.155 mm³, the same as plate and old cup (the tangent sliver);
- the plate as cut, in its CAM's simulation, has its back at −15.00 inboard and −13.9 to −14.5 outboard, and no
  wood below −15 anywhere over the cup.
`eye_back_wood.stl` is still the plate that was cut; only that sheet is a modelling artefact, which no toolpath cut
(a vertical sheet has no plan area). So the legs were not trimmed back to it. The machining side's own fit check,
the cut plate's simulation against the cup (`eye_back_fit.py plate`), finds only the one cell line where the cup's
foot abuts the plate's ramp at x 2.3: 4 points, 1.45 deep, against 6 points, 1.50 deep, with the old cup. Off the
seating face (the rim at −15 under the plate's back at −15) the nearest the cut plate comes to the cup is 0.09, at
x 9 to 10.5 where the plate's back is at −14.91 just before it reaches −15: that is the seat running out, as at
x 10.5 on the old cup. If the legs must clear the sheet anyway, they go back to |y| 31.6 below x 10.5, which undoes
the widening.

**Checks** (the 2026-12-10 cup; before → after where it moved):

| against | nearest | overlap |
| --- | --- | --- |
| the saddle (the old mesh: the new one only adds its land, at x < −7.8, and takes the recesses away) | 0.49 → 0.49, on the legs' ramp | 0.00 mm³ |
| the saddle's new land (as a box) | 10.10 | 0.00 |
| the flat back plate (2.0) | 10.10 | 0.00 |
| the hub covers | 2.80 → **0.60**, the legs' sides (the plate's own outline is 0.58 from them) | 0.00 |
| the diagonal arms (4 mm meshes: a 2 mm arm on the same facet lies inside) | 5.46 → 3.26, at the legs' foot | 0.00 |
| the straight arms (4 mm meshes: the 2 mm arm, 1.0 further back, lies inside) | 11.00 | 0.00 |
| the wings' side plates (`wings.py` `side_plate()`, crown → native) | 11.18 → 11.10 | 0.00 |
| the wings' rail blocks (`pad_plate()`) | over 12 | 0.00 |
| the stones | 38.5 → 39.2 | 0.00 |
| v63's servos, gimbal, lids and links at rest | 3.64 | 0.00 |
| the oak front, the pitch seat | over 12 | 0.00 |
| the board and its envelope | on its posts | 0.00 |
| the oak plate as cut | seated on the rim | 0.15, the tangent sliver as before |
| the head (stage `head` model, horizontal) | 5.74 → 5.84 (dense sampling: 5.69 → 5.80) | |
| the gimbal, yaw member and eyeball over pitch ±25 × yaw ±30, and the lids a full turn (`eye_back_split_sweep.py gap`) | gimbal ring 8.7 → 8.69, eyeball 10.96, yaw member 10.74 | 0.00 |

- Machining: no undercut (0 of 25,816 vertical lines meet it twice; 8 before); the deepest cut from the rim 14.66;
  the worst level the 3.175 bit can't reach 0.08 mm² (0.03 before); oak left for the bit 0.49 cm³ (0.58).
- `--printed` builds (16.5 cm³, watertight), against the same plate, 0.00 mm³ everywhere.
- Not checked: in Fusion (`eye_back_cup_fusion.stl` is rewritten, not imported); the cup's CAM.

**For the cup's CAM (`hardware/cnc/eye_back/cup`, the machining session's; not touched here).** All of it is
rebuilt from the new `eye_back_cup.stl`: `eye_back_prep.py cup`, then `eye_back_nc.py`, `eye_back_check.py` and
`eye_back_fit.py` for the cup. What moved:
- side 2 (the back up): the back is one face with the land and its blends, a parallel pass along x, not a level pad;
  the freeing cut follows the wider legs (x 2.3–10.5) and the full-depth top end (x 68.2–70.6);
- the top-end shelf is gone and the far end is full depth: worth checking whether that retires the bottom side's
  2.77 pre-facing (README: "its rim overhangs at the near end") and the 1.2 × 0.9 groove left under the far rim;
  the 1.0 left along the pad's edge is gone with the pad. The cup is 17.40 tall (17.59), its lowest point −32.40
  (−32.59); the rim is still at −15, so the layout's z stays;
- side 1 (the rim up): the room's floor follows the land (±1.15 over x 31–61) and the foot (0.19 at x 26); the
  oak left where the bit can't reach changed;
- the nut pockets' floors are at native −25.57 (−26.57) and the eye's holes start at −28.57 (−29.57), the land;
  positions are as before, so `native_ops` holds;
- the blank (82 × 100 × 21.5 placeholder) still fits: the part's footprint is the same, 68.26 × 85.13.

## The back plate goes to 2 mm (Kai, 2026-12-09: "I don't want to use 3 mil. Can we just stick with 2 mil? Is there any way that you can make that work, even if you change other parts?")

`tools/eye_backplate_alu.py` now builds it 2.0 thick (`PLATE_T`). The 3.0 part and script are in
`eye_back_split/superseded_3mm/`.

**Where the 1.0 went.** The plate's front stays on the eye cover's crest (native z −12.89), so the eye, the oak front,
the oak eye back and the hub covers (which seat on the ears' front planes) don't move. The rear face is now at −14.89,
1.0 in front of the saddle's face as drawn (`PLATE_T_AS_DRAWN`). The other way round, the eye would move 1.0 toward the
head. Its gimbal window would then sit 1.0 closer to the saddle's block, and the already-cut oak hub covers would
shift 1.0 against the arms: their straight-ray relief only clears 0.6 above the arm, so they'd touch by 0.4.

**What the rest of the front does** (built in the master on 2026-12-09, saved as v19):
- **The saddle:** a **1.0 land** under the plate's ring and ears, so the plate bears as before. The pocket block in
  the eye's window stays where it is.
- **The wings' side plates:** a 2.0 aluminium plate each side, between the ear and the straight arm's tab
  (`SIDE_*`; `hardware/cad/wings`, `side_plate`). It was first going to be two DIN 433 washers per ear bolt; the
  side plate takes their place and hangs the wing's rail block (`docs/metal-options.md`). The saddle has a recess for
  it, open out of its bottom.
- **The straight arms** sit 1.0 further back than the 3.0 plate had them. Their tab recesses are **4.0** deep from
  the land (`TAB_RECESS` 3.0 from the old face). The hub covers' straight-ray relief then clears by 1.6 either side;
  it cleared 0.6 above before. The diagonal arms' facets don't move.
- **Screws:** each ear bolt now clamps ear 2.0 + side plate 2.0 + tab 2.0. The M3 × 16 gets 6.2 into the saddle and
  the M3 × 12 gets 6.0. The eye screws are button heads (below).
- **Checked in the master:** with the rebuilt saddle and straight arms, the 2.0 plate and both wings with their side
  plates, `check` finds 0 interfering pairs among 268 solids, and `meshcheck` 0.
- **The oak eye back doesn't change.** Its flat seat is at the plate's front plus 0.05 (`PLATE_SEAT_Z`, −12.84), and
  the front didn't move.
- **The saddle's land must stay inside the plate's footprint** (x < −7.8). Above that, the oak eye back's own flat
  back is at −15.0, so a land reaching there would hit it by 0.11.

**One setup, front up** (Kai, 2026-12-09: "why do we need to flip the plate? Can we not do it in a way that doesn't
do that? Can you redesign it or something so it doesn't?"). The flip was only for the ears' front planes. So nothing is
cut from the rear any more (`ONE_SETUP_FRONT`), and everything comes from the front: the ear planes, the window, the
eight holes and the outline.
- **The four eye screws:** M2.5 × 8 **button heads** (ISO 7380) on M2.5 washers (5 × 0.5) instead of countersunk.
  They reach 5.45 into the oak's 6.8 pilots; 5 is needed. The holes stay Ø3.4 (the 3.175 bit), hence the washers.
- **What's behind the heads** (measured in the master's meshes):
  - the two lower screws, at crown (±17.4, z −16.8): nothing;
  - the two upper ones, at (±27.5, z −4.8): the saddle. Its new land gets a **Ø6 × 2.2 pocket** for each head.
- **No ring relief.** With the saddle's land, the plate's rear face is at crown y 106.65. `pod_bias`'s rib comes to
  106.0, so it clears by 0.65.
- The two-setup 2.0 version is kept in `eye_back_split/superseded_3mm/eye_backplate_alu_2mm_twosetup.py`.

**The plate itself:**
- **Thickness:** 2.0, z −14.89 to −12.89; 1.672 cm³, 4.5 g in 6061.
- **The screw bosses are gone.** They were 0.7 mm crescents inside the window, round each countersink's rear 1.5.
  At 0.5 they'd do nothing, so the window is a plain Ø53 circle, through.
- **Unchanged:** the ears' front planes (so the ears are 1.61 to 1.95 thick), the eight Ø3.4 holes, every R 1.65
  corner and the outline.

## The back plate in aluminium (Kai, 2026-12-07: "Yes, make it")

![the flat back plate](../eye_back_split/eye-backplate-alu.png)

`tools/eye_backplate_alu.py` builds `eye_backplate_alu.step` and `.stl`. It is the master's `eye_backplate`
(`fusion_master.py`, `backplate_bodies`) made into a two-sided plate job for 3 mm sheet and the 3.175 bit. Kai
hasn't decided between printing it and machining it, and the same file does both: it prints as it is.

What changed from the master's, and why:
- **The front is flat, the full 3.0 sheet** (−15.89 to −12.89), instead of the R400 arc it had to match the old
  cover. Making it flat means the sheet's own face is the front, with no 3D finishing over the ring. The rear face,
  on the saddle, hasn't moved. The oak plate is faced flat at −12.84 under the ring to suit (see "The oak plate").
- **Each ear's front is a plane 1.7° off flat,** from |y| 29 out: z −12.945 at x −19.2 to −13.279 at x −7.8. The
  wooden hub covers clamp onto the ears, and their undersides are on the arc. Over the ear's width the arc is 0.04
  off its chord, so one plane keeps them seated over their whole face, 0.05 to 0.09 off, and neither cover changes.
  Flat ears would cut 0.33 into them. On the Z1 this is the one 3D pass: a parallel pass over each ear with the
  flat bit, about 0.01 scallop at 0.5 stepover.
- **Every hole is Ø3.4,** the four M2.5 clearances as well as the ear holes. Ø2.8 can't be bored with the 3.175
  bit; Ø3.4 is one circular bore. The 90° countersinks are still Ø5.5 at the face, so the heads sit as before.
- **Every inside corner is R 1.65:** where each ear meets the ring, and where the four screw bosses meet the window.
- **The ring's top edge stops at x −7.8 with the ears,** not −7.4. The master runs the ring to −7.4 and the ears
  to −7.8 (clear of the diagonal arms and hub covers), which leaves a 0.4 mm nub the bit can't cut.

The cuts, from `eye_backplate_alu.json`:
- **Front side** (the sheet face up): the window, Ø53, 1.5 deep; the two ear planes.
- **Back side** (page turn):
  - outline, the window less the four screw bosses, and the eight holes, all through;
  - the 1.5 deep relief strip, 19 wide, where `pod_bias`'s rib passes;
  - the four countersinks with T3.

Cut it with T1 (the Makera single-flute O-flute for metal) and T3, with the air blast on. Use 3.0 sheet as it
comes: modelled, the plate is 0.05 off the oak, as the master's was, so the usual sheet tolerance only moves the
eye that much fore and aft. No CAM yet: that needs Kai's stock and his go-ahead.

The master's own arc-seated plate still fits the oak (0.00 mm³; it just stands up to 0.45 off the flat seat). The
`backsplit` stage hides it and imports this one.

## CAM (2026-12-08)

Programs for all three machined parts, checked in a height-map simulation and against everything they meet:
- the oak plate and the oak cup: `hardware/cnc/eye_back/` (README has the run sheet);
- the aluminium back plate: `hardware/cnc/eye_backplate_alu/`.

The blocks and the sheet are placeholders until Kai measures his stock; each README says how to rebuild for it.

An independent crash review of all six programs, from the G-code alone, found nothing that crashes, breaks a bit or
stops the machine as set up. It did find fixture heights the run sheets never stated, a tool-change move made at
Z1, and the controller's Z limit of 600 mm/min. All of those are handled, and each README's "Checks" section has the
details. The one thing still to confirm is the L bracket's height for the cup's bottom side: under 17.7 mm, or take
the bracket off once the block is clamped.

The split also has its own Fusion document, `stage('altdoc', 'new')`, then `'link'`, then
`stage('backsplit', only=(...,), alt=True)` per part. That keeps the master untouched (Kai, 2026-12-08).

**Where it stands (2026-12-08, 13:57).** `Tarot Crown Eye Back Split` is at v5 in the Gizmo folder, holding the master
linked in at identity (v13) and all four parts in the eye's frame, each version checked after its save:
- v2: the aluminium back plate, one solid of 2326.1 mm³ (STL 2325.9), and the oak plate, one solid of 52711.8 mm³
  (STL 52691.4). The oak plate's STEP import raised "failed to find product" and came in anyway.
- v3: the pitch seat, a closed mesh of 558 triangles, 357.9 mm³ (the STL's own figure).
- v4: the cup from `eye_back_cup_fusion.stl`, a closed mesh of 50258 triangles, 19665.088 mm³. The raw
  `eye_back_cup.stl` crashed Fusion at 11:18 (`InternalValidationError: insertProcessor.execute`). Its 130 zero-area
  triangles from float32 rounding are the likeliest cause, since the cleaned file went in without trouble.
  `tools/stl_clean.py` writes it. CAM still reads `eye_back_cup.stl`.
- v5: the bodies of `eye_back`, `eye_pivot_block` and `eye_backplate` hidden through proxies of the linked master.
  The master itself still has them on, and stays at v13. Light bulbs alone leave the document unmodified, so a save
  reports "no changes to save". The stage therefore also writes the attribute `TarotCrown/eye_back_split_hidden`,
  which gives the save something to write. As with the eye in the master (`handoff.md`), the master's linked copy
  reads "modified" afterwards, and saving the split doesn't save it.

**2026-12-09: the split is in the master as well** (Kai: "the cnc eye version needs to be master"), with the print gimbal
shown in place of v63's: `handoff.md`, "Pick up here". The split document below is now redundant.

**2026-12-09, saved as v6:** the print gimbal for this eye (`../../print/eye_fix/README.md`, "The gimbal for the master's
eye") is in the split document as two hidden mesh components, `gimbal_ring` and `gimbal_core (print, 2026-12-08)`, from
`print/eye_fix/build_master/*_native.stl`, on the cup's transform. A new occurrence's `transform2` only holds after
`des.snapshots.add()`; without it the parts sat at the origin.

The four parts fill the hidden parts' outlines: oak plate and cup span y 88.9–122.6 mm against the old cover's
89.1–122.5, and the flat plate spans 105.6–108.7 against the arc-seated plate's 105.7–108.6. They carry Fusion's default
look, not oak or aluminium. The stages ran from a copy of this script and the part files in the scratchpad, with
`g['HERE']` pointed at the copy, although this Fusion can read `~/Documents` again.

## Files and rebuild

`../eye_back_split/`:
- `eye_back_wood.step` and `eye_backplate_alu.step` (B-rep), `eye_pitch_seat.step` (faceted). The cup is STL only: OCCT's STL reader refuses
  its mesh, which has a few touching edges from float32 rounding. OpenCAMLib and the `backsplit` stage both take the
  STL;
- the STLs (native frame) and `print/` (print poses);
- `eye_back_split.json` (profiles, holes, the report), `eye_backplate_alu.json` (its cuts) and the pictures;
- `ref_*.stl` (the master's front, cover, back plate and saddle in the eye's frame).

```bash
python3 -m venv /tmp/meshvenv && /tmp/meshvenv/bin/pip install trimesh manifold3d shapely networkx rtree scipy pillow
cd tools
~/.local/share/crown-cad/bin/python -I eye_backplate_alu.py   # the flat back plate, first: the checks read it
/tmp/meshvenv/bin/python -I eye_back_split.py           # the cup and checks; the plate is read back, not written (--write-plate)
/tmp/meshvenv/bin/python -I eye_back_split_sweep.py gap # sweep and nearest approach, about 15 min
~/.local/share/crown-cad/bin/python -I eye_back_split_step.py
/tmp/meshvenv/bin/python -I eye_back_split_render.py
~/.local/share/crown-cad/bin/python -I stl_clean.py ../eye_back_split/eye_back_cup.stl ../eye_back_split/eye_back_cup_fusion.stl 1e-7
```

The cup of 2026-12-10 needs stl_clean's `1e-7`: at the default 1e-6 one flat triangle is left on a fill slab's
corner and it refuses to call the file clean. At 1e-7, 108 flips leave none flat (7 thin, over 1e-9 mm²).
`eye_back_split_render.py` also rewrites `eye-back-wood-sides.png` and `eye-backplate-alu.png`; on 2026-12-10 only
the two cup pictures were written (the plate didn't change, and the back plate's picture still says 3.0).

In Fusion (main session): `stage('altdoc', ...)` and `stage('backsplit', ..., alt=True)` for the separate document
(above), or `stage('backsplit')` in the master, then `looks`, `check`, `meshcheck`. The stage reads
`HERE/eye_back_split`; `HERE` is `hardware/cad/master` since the 2026-12-06 restructure.

## On the bed (`bed_grip`'s rule, read off the print poses)

| part | pose | layer 1 | widest | verdict |
| --- | --- | --- | --- | --- |
| cup | rim down | 849 mm², 3,161 with a 4 mm brim | 1,276 mm² | held, with or without a brim |
| pitch seat | on its bottom, teardrop up | 54 mm², 224 with a 4 mm brim | 54 mm² | held with a normal 4 mm brim |
