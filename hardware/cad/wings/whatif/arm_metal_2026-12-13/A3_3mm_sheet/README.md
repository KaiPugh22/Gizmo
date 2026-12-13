# What-if A3: the turntable arm from 3 mm sheet (2026-12-13)

Kai, on design A's 5 mm sheet: "I don't have any 5. No. Actually, I have a little bit if it's really important, but
ideally I wouldn't." He has more 3 mm and 2 mm 6061.

This is design A reworked for **3 mm sheet**. Two of B's ideas are grafted in, as the judge's README asked:

- the gear is made by slicing the old sector solid;
- there is a lightening window.

**Nothing here is adopted.** `wings.py`, `wings_check.py`, the block, its CAM and everything under `hardware/cnc/`
are untouched. `arm_A3.py` imports `wings` (and `wings_check`'s helpers) read-only. No G-code.

Picture: `arm_A3.png`. It shows the parts exploded and assembled, the two layers face on, a true section through a
block screw, the cut layout on the stock, and the numbers.

## Verdict

**3 mm works as two layers, not one.**

- One 3 mm plate can't take the block's M3 across its thickness. The screw is 3.0 at y -3, and it needs a 3.6 neck with
  walls. So the block screws would have to end in PLA, and the torque path would be printed again.
- Two 3 mm layers (6.0) do take it. They are cut side by side from one blank in one setup.
- The two layers are:
  - **L1** (on the gear): the necks for the block screws and plain holes.
  - **L2** (against the pocket wall): the countersinks and a hex window for the turntable nut.

## The design

Along the turntable axis (W y; + is up on the head):

| W y | Part | What |
|---|---|---|
| -11.0 .. -2.4 | `gear_print`, PLA | today's sector sliced below y -4.4 and below z -23 (teeth, her hub, its 3.4 bore and her stub are exactly today's), plus A's saddle round L1 up to -2.4; L1 sits 2.0 deep in its pocket |
| -4.4 .. -1.4 | `arm_L1`, 6061, 3 mm | the arm outline; two square-nut windows **with** necks; three 3.4 holes |
| -1.4 .. 1.6 | `arm_L2`, 6061, 3 mm | the same outline; the windows **without** necks; the 5.9 hex window for the turntable nut; two 90° countersinks |
| 2.0 | the block pocket's +y wall | unchanged; 0.4 off L2 |

- **The outline** is A's: the hull of r 7.5 round the axis and the 20 wide top, clipped off the fan servo's boss as the
  printed arm is.
  - The top runs from x -31.0 to **-11.1**, which is 0.1 in from A. This lets the pocket's T20 corner (R 1.59 at x -10.5,
    y 2.0) clear L2's top edge at y 1.6.
  - Its one inside corner is closed to R 1.65, as T1 leaves it.
  - It is 29.4 x 34.5.
- **The lightening window** (B's idea) goes through both layers. It runs z -20.6 .. -14.6, keeps 3.0 webs to the
  outline, and has R 1.65 corners for T1. It saves 0.56 g per layer.
- The ARM_NEST pocket and the block's two M3 x 10 at x -27 and -15, y -3 are used as they are.

## The arm to the block (the block is unchanged)

- **The square nuts.** Each of the block's two M3 x 10 countersunk screws comes down from the block's front into a DIN
  562 square nut. The nut sits in a 5.8 x 3.2 window (A's geometry) cut through both layers.
  - The screw's shank (y -4.5 .. -1.5) lies inside L1's band, so only L1 has the 3.6 neck it comes down.
  - The nut's top corners rest on the windows' R 1.0 corners, under a 1.2 bridge in each layer. The bridges are pulled
    up onto the pocket's ceiling at z -8, so they are in compression.
  - The nut is 5.5 across and centred on y -3, so it stands **1.35 out of L1's -y face**. The pocket is open to -y
    there, and it is all inside the old printed arm's envelope; the checks confirm this.
- **Along the turntable axis, no packer is needed.**
  - L2 has no neck, so the screws' shanks stop the arm from going -y. They are 0.1 off L2's face.
  - The pocket's +y wall is 0.4 away the other way: the old arm had 0.5 there.
  - Clamp friction holds both ways first: 2 x 300 N x 0.3 = 180 N, against a wing of under 1 N.
- **Where it bears.** The arm's top bears on the pocket's ceiling over both layers, 20 x 6 less the windows. In plane, the
  top sits in the pocket with 0.5 at +x, as the printed arm did.

## The gear (B's slice, A's saddle)

- **Today's sector, sliced.** `gear_print` is `wings.sector_part()` cut at y -4.4 (L1's underside) and z -23 (1.0 under
  the block's back).
  - The teeth, her hub, her bore and her stub are therefore the same solid as today. In the toothed wedge, outside r 9.8
    and up to y -7 (all the 25T can reach), the gear and today's sector differ by **0.000 mm³** (`parts.json`,
    `teeth_vs_today`).
- **The saddle.** A's saddle is added: the outline + 1.8, below z -23, on the toothless arc, up to y -2.4. L1 sits 2.0
  deep in it. That is the shape lock that carries the torque, as in A.
  - **The saddle is kept out of the 25T's sweep.** This is new: A's saddle wasn't (see Checks). Near the ends of the
    travel, the 25T's teeth come to r 10.15 from the axis beside the toothless arc.
- **The screws.** Two M3 x 10 countersunk screws go from L2's face into M3 heat-set inserts in the gear. The seats are
  4.0 x 4.5 deep, with tip room beyond.
  - They sit at W (x, z) (-32.7, -26.8) and (-24.9, -26.8), 7.8 apart. They were placed by a grid search
    (`arm_A3.py bolts`) for the thickest walls.
  - Aluminium round each 6.3 countersink: 1.78 / 1.80 to the outline and 1.81 to the hex window.
  - PLA round each 4.0 insert: 1.8.
  - They are 4.0 into the inserts.
- **The turntable screw is unchanged:** the same M3 x 16 socket head, up from under the leaf.
  - It now ends in an M3 hex nut that sits in L2's 5.9 hex window and bears on L1. The clamp on the sleeve is therefore
    steel on aluminium. That is about 58 MPa on L1 at 1000 N.
  - Its tip is at y 0.4, so 1.8 of the nut's 2.4 is engaged (about 3.5 threads). That is plenty for a snug clamp.
  - An M3 x 18 would stand 0.8 above L2 and hit the pocket wall. **Stay with x 16.**

## Stiff and strong enough (`arm_A3.py strength`, `strength_A3.json`)

**Loads:**

- The swing servo: MG90S stall 0.2 N·m on the 25T, which is **0.184 N·m on the turntable** (x 23/25).
- The wing: everything that rides on the turntable less the sector is **87.7 g**. Its centre of mass is at W (-17.6, 4.5,
  4.5), about 41 off the axis. That is computed from the model: the parts' volumes and densities, with the MG90S at
  13.4 g.
- A **3 g jolt** in any direction, as the wing README's strength section uses.

**Model:**

- The arm is a beam, clamped at the hub's edge (r 5.8), with the load at the square nuts 27.0 up the arm.
- Sections are cut square to the arm's axis. Holes, windows and the lightening window are taken out, and the worse of
  L1/L2 is used at each station.
- The gear's PLA round the new arm's foot is ignored; it only adds stiffness.
- Today's sector is 12.5 of solid PLA. Moduli used: E 3.2 GPa for PLA and 69 GPa for 6061.

**Stiffness against today's printed sector:**

| | In plane (the servo's torque) | Out of plane (the wing's weight along the axis) | Twist about the arm |
|---|---|---|---|
| 2 x 3, the layers glued (Loctite 638 or epoxy) | **7.9 x** | **1.35 x** | 0.59 x |
| 2 x 3, the layers loose (screwed only) | 7.9 x | 0.34 x | 0.31 x |
| one 3 mm layer (for comparison) | 4.0 x | 0.17 x | 0.16 x |
| one 5 mm layer (design A, for comparison) | 6.6 x | 0.78 x | 0.43 x |

**What the numbers mean:**

- The wing as a rigid body, with only the arm flexing.
- 3 g out of plane plus the worst twist, both at once, moves the fan's tip by:
  - **0.025 mm** glued, **0.097 mm** loose;
  - **0.032 mm** today.
- The turntable already has 0.5 of axial play and the mesh 0.15 of backlash. Either way, the arm is not what you would
  feel.
- 6061 doesn't creep. The printed arm does, under the screws' clamp.

**Strength.** At 3 g plus the stall, the arm between the gear and the windows sees:

- at most **4.1 MPa** loose and 2.5 MPa glued, against 240+ for 6061-T6: 60x;
- the least section, at the lightening window, is 37.6 mm² (two webs, 6 deep);
- shear from twist: under 1 MPa;
- the square nuts on the bridges: about 46 MPa at 300 N of clamp;
- the turntable nut on L1: 58 MPa at 1000 N.

**Gear to arm:**

- This is the same as A: the shape lock first.
- 26 N on 2 x (2 x 8) mm² of PLA is about 1.6 MPa.
- Clamp friction of the three M3s is about 9x the stall.
- With neither, the three M3s see about 10 N each in shear.

**Glue the layers.** Kai already has Loctite 638 for the cap's nuts. On bare aluminium it cures slowly without
activator, so give it a day, or use epoxy or CA. A thin film between L1 and L2 before the gear screws go in gives the
"glued" column above. Loose works too.

## Stock

- **6061, 3 mm sheet.** One blank of **86 x 96** holds both wings' four layers. One wing alone needs **86 x 54**.
  - The layout (`parts.json`, `stock_layout`) has 7 between parts (T1's channel plus skin) and 10 at the edge for the
    corner clamps.
- **No 5 mm, and nothing from the 10 mm plate** (`hardware/cnc/plate10_100x100` stays as it is).
- The left wing:
  - **L1 is the same part turned over**: it has only through features.
  - **L2 is its mirror**, since its countersinks face the block's wall on both sides. Its STEP is
    `arm_L2_left_3mm_cut_pose`.
  - The gear is printed mirrored (`gear_print_left_print_pose`).

## Cutting it (Carvera Z1, one setup)

- **Workholding.** The blank goes face down on tape, with clamps on the four corners and no tabs. The **+y face is up**:
  L2's countersinks. Zero XY at the blank's corner. Zero Z on the top with paper (no probe).
- **Depth.** Every feature is cut straight down from the one face and through, to Z -3.2.
- **Order: one feature at a time, each roughed and finished before the next, the outlines last.**

| # | Tool | Feature | Notes |
|---|---|---|---|
| 1 | **T9** 2.0 corn | the 3.4 holes, helical: 3 per L1 (axis, 2 gear screws) and 2 per L2 (under the countersinks) | the skill's 2.0 corn row in aluminium: 12 000 RPM, about 580 mm/min, 0.14 a step |
| 2 | T9 | the four square-nut windows per pair (5.8 x 3.2, R 1.0 is T9's own radius) and L1's two 3.6 necks out through the top edge | cleared, not contoured, so no slug comes loose |
| 3 | T9 | L2's 5.9 hex window for the turntable nut (R 1.0 corners) | through |
| 4 | **T3** 90° chamfer | L2's two countersinks, 6.3 at the face, traced round each hole (1.45 deep) | the tool is smaller than the head, so it is traced, as on the cap |
| 5 | T3 | optional: a 0.3 deburr round L2's top-face outline | it also gives the pocket's corner more room if the sheet runs thick |
| 6 | **T1** 3.175 O-flute | the lightening window, R 1.65 corners | 12 000 RPM, 500 mm/min, 0.2 a step |
| 7 | T1 | the four outlines, with a finishing lap | **the freeing cut is last** |

- **Every hole is milled by the program.** Nothing is drilled by hand, nothing is tapped, and nothing needs T2, T4,
  T12 or a second setup.
- **Thin spots.** The walls beside the windows are 1.0 (+x) and about 0.9 (-x, where the boss clip cuts the corner),
  3 deep. Finish them gently with T9 in shallow steps, as A says.
- **By hand.** Deburr, and check that a square nut drops into each window pair.

## Printing the gear (Bambu A1, PLA)

- **The file:** the **unsliced** `stl/gear_print_pose.stl` (or `.step`), 28.6 x 24.4 x 8.6. The left one is
  `gear_print_left_print_pose`.
- **Orientation:** the teeth face down on the bed (W y -11, the face that rides on the leaf).
- **No supports:** the pocket, the insert seats and the bore all open upward.
- **Settings:**
  - 0.20 layers, 100 % infill, 5 walls, as the swing pinions;
  - Textured PEI;
  - ironing off;
  - a 5 mm outer brim, kept off the tooth tips with a 0.1–0.15 brim gap.
- Start the plate from `hardware/print/profiles_a1` and check it with its `check_plate.py`.
- **After printing:** press the two M3 inserts in from the pocket floor, flush.

## Fasteners (all from Kai's list)

| What | Where |
|---|---|
| 2 x M3 heat-set insert | in the gear (today's sector had 3) |
| 2 x M3 x 10 countersunk | L2 through L1 into the gear |
| 2 x M3 x 10 countersunk | block to arm, **the block's own, unchanged** |
| 2 x M3 square nut DIN 562 | in the windows (the same nuts as the hanger and cap) |
| 1 x M3 hex nut | in L2's hex: the turntable screw's |
| M3 x 16 socket head, sleeve, washer | the turntable screw, **unchanged** |
| optional | Loctite 638, epoxy or CA between L1 and L2 |

**Assembly:**

1. Press the inserts into the gear.
2. (Glue L1 to L2.) Put L1 in the gear's pocket and L2 on it. Drive the two gear screws.
3. Put the hex nut into L2's hex. Put the gear onto the sleeve on the leaf, and drive the turntable screw up from below
   into the nut.
4. Drop the square nuts into the windows; a bit of tape holds them.
5. Slide the block's pocket over the arm's top and push the arm toward +y.
6. Drive the block's two M3 x 10 down the necks into the nuts.

## Mass (100 % infill PLA 1.24, 6061 2.70; `parts.json`, `mass_g`)

| | Mass |
|---|---|
| Today | sector 9.46 g + 3 inserts 0.99 g = **10.45 g** |
| A3 | L1 3.75 + L2 3.58 + gear 3.08 = 10.41 g of made parts; + 2 square nuts, the hex nut, 2 screws, 2 inserts 2.75 g = **13.2 g**, so **2.7 g more** per wing |

The made parts weigh what today's sector does (10.4 g). The extra is the steel hardware. Design A was about 13.1 g.

## Checks (`arm_A3.py check`, `check_A3.json`)

**Setup.** The new parts were checked against:

- `Parts().swinging(s)` (less the sector) at s 0, 6 and 12;
- `Parts().base(beta)` over **34 poses**, from beta -13.5 (6 past out) to 178.5 (6 past in) in **6.0° steps**, plus
  out, folded and in.

This mirrors `wings_check.mech_vs_base`: swinging parts at `swing_mat(beta)`, the base at `T_base()`, B-rep distance
and common volume. The sector's intended contacts are carried over to the parts that replace it: fixed to the block
and its screws, sliding on the turntable screw and sleeve, turning on the 25T and the leaf.

**The gear mesh** follows `wings_check.gear_mesh`:

- In W, the gear at `RY(beta)` and the 25T at `pinion24_mat(beta)`.
- It must be clear, and **held**: turned 3° either way, the 25T must hit a tooth.
- Today's `sector_part()` was run alongside, pose for pose.

**Results:**

- **In mesh and held at all 34 poses.** The clearance pose by pose is identical to today's sector (0.071 typical, 0.023
  at 172.5).
- **No tooth overlap beyond today's anywhere** (max(gear - today) = 0.000 mm³).
- **The only clash is past the in end.** At 178.5 the gear and the 25T overlap 15.2 mm³. Today's sector overlaps
  **17.1 mm³** at the same pose, so this is pre-existing and slightly better here. A spot check at 175.0 gives 3.0 mm³
  for both. See the flag below.
- **Nothing else clashes, and nothing touches where it isn't meant to.** Every zero distance is an intended contact:
  - the layers face to face;
  - L1 in the gear's pocket;
  - both layers' tops on the pocket's ceiling;
  - the nuts on their screws and bridges;
  - the hub on the sleeve.
- **Closest new to old:**
  - the gear over the leaf: 0.4 at 6 past out (her play, as now);
  - the gear to the leaf screws: 0.8;
  - the block's shank to L2: 0.1 (the -y stop);
  - the gear to the block's back: 1.0;
  - the square nuts to the block: 1.7;
  - the gear screws to the 25T: 2.1 (past in);
  - L1 over the 25T: 2.6;
  - the arm to the fan servo: 3.1.

**Flags for the judge and the wings.py owner:**

1. **Design A's gear hits the 25T at the in end.** Re-run in the right frame:
   - 1.3 mm³ at 166.5, **18.5 mm³ at BETA_IN 172.5**, 34.8 at 175 and 63.4 at 178.5.
   - Its saddle reaches into the 25T's sweep beside the toothless arc.
   - It is in A's own `check_A.json` `clashes` list, but A's README says there are no clashes.
   - A3 keeps the saddle out of the sweep (`pinion_sweep`).
2. **A's "today's sector overlaps the 25T at most poses" is an artefact.** A's mesh test (`chunk_base`'s mesh rows and
   `mesh_vs_current_sector.py`) intersects the **unturned** gear with the turned 25T. With the gear at `RY(beta)`, as
   `wings_check.gear_mesh` does it:
   - today's sector is clear (0.07) from 6 past out to in, and held everywhere;
   - it first touches past in: 3.0 mm³ at 175.0 (2.5 past) and 17.1 at 178.5.
   - The servo has 7.8° of turntable spare there, so a hard overshoot past in would bind. Worth a look upstream; this
     design doesn't change it.

## What changes elsewhere (if adopted)

- **`wings.py`:**
  - `sector` becomes `arm_L1` + `arm_L2` + `gear_print` in `Parts.swinging`, with the square nuts, the hex nut and the
    gear screws in its hardware.
  - `MATERIALS`, `made_parts` and `to_left`'s list gain them.
  - `turntable_hardware` keeps the M3 x 16.
- **`wings_check`:**
  - `FIXED_TOGETHER`, `SLIDING` and `TURNS_ON` need the new names in place of `sector`'s. The list is `INTENDED` in
    `arm_A3.py`.
  - `gear_mesh` runs on `gear_print`.
- **The block:** unchanged (pocket, the two M3 x 10 countersinks, its CAM).
- **The leaf, the 25T, the servo, the firmware, the servo angles:** unchanged. The teeth are today's solid.
- **Prints:** `gear_print` replaces `sector` on the swing-gear plates.
- **CAM:** a new 3 mm sheet program, not written. It would go in a new folder under `hardware/cnc/`, not this one.
- **The Fusion master:** needs the parts if adopted (not touched).
- **BUILD-PLAN.md:** a 3 mm blank, 86 x 96, for both arms.

## Risks

- **Sheet thickness.**
  - "3 mm" sheet is often 2.9–3.1. The stack sits on the gear's pocket floor at y -4.4.
  - At 6.2 total, L2's face is at 1.8: 0.2 off the wall. Its +x top corner would then touch the pocket's R 1.59
    corner fillet. **Measure the stack.** Over 6.1, run step 5 (the T3 deburr) or break that one edge with a file.
  - At 5.8, the shanks are 0.1 nearer L2's face: harmless.
- **The square nut stands 1.35 proud of L1** on the open -y side. It is held by its screw, and the window's x walls stop
  it turning (5.5 in 5.8). It is out of sight in the pocket, and the clash check is clean there.
- **Loose layers are 0.34x today's out-of-plane stiffness** on paper. That still moves the fan tip under 0.1 mm at 3 g.
  Glue them if you want the 1.35x.
- **Thread engagement in the turntable nut** is 1.8 of 2.4. Snug it; don't crank it.
- **The thin walls beside the windows** (0.9–1.0, 3 deep) are fine for the load (the bridges are in compression), but
  they are the part most likely to chatter. Use shallow T9 steps.
- **Corner bits in 3 mm aluminium:** T9 is the smallest tool used. T4 isn't needed (it snaps in aluminium).
- **The model's nuts and threads are plain cylinders.** The intended contacts are listed in `arm_A3.py` (`INTENDED`).

## Files

- `arm_A3.py`:
  - `build`: the parts, STEP/STL, `parts.json`, `pic.npz`, `pic_sections.json`
  - `strength`: `strength_A3.json`
  - `check`: `check_A3.json`
  - `bolts`: the gear-screw search
- `picture_A3.py`: draws `arm_A3.png` (crown-gaze venv).
- `step/`, `stl/` (all unsliced):
  - **Making pose** (flat, Z up, the +y face up as cut or printed): `arm_L1_3mm_cut_pose`, `arm_L2_3mm_cut_pose`,
    `arm_L2_left_3mm_cut_pose`, `gear_print_pose`, `gear_print_left_print_pose`. In the cut-pose STEPs X = W x and
    Y = -W z, so each arm's top edge faces -Y.
  - **Placed in the swinging frame W:** `*_W` for every new part, the nuts and screws included, and
    `all_new_parts_W`.

## After the independent check (2026-12-13)

The verifier re-ran the swing, the mesh and the cutting checks with its own scripts
(`/private/tmp/claude-501/s/983004606397/scratchpad/verify_A3/`). Results:
- **Mesh:** in mesh and held at all 66 poses, with no overlap beyond today's sector.
- **Clashes:** none.

It also asked for these changes:
- **Glue the layers by default** (epoxy, or the Loctite 638 already on the list), not as an option. Glued, the arm is 1.8× today's
  arm out of plane and 1.05× in twist; loose it is 0.46× and 0.46×. The 60× margin above covers a 3 g jolt only. A
  20 N poke at a blade tip puts 124 MPa in a loose layer (6061 yields at 240+), and gluing halves it.
- **The T3 0.3 deburr round L2's +y outline is required.** At nominal 3.00 sheet, L2's top edge meets the pocket's
  R 1.59 corner at the -x deep step with 0.00 to spare (+x 0.043). Up to about 3.1 fits.
- **The turntable screw can be an M3 × 18.** Its tip is in free air, 13 below the block, and the warning above is wrong.
  With an × 18 the hex nut gets its full 2.4 of thread.
- **The gear has one small flat overhang,** 9.7 mm² at 5.5 above the bed, under her stub. It bridges at 0.20 layers;
  check it with check_plate.py.
- **Fasteners per wing:** 2 DIN 562 square nuts, 1 M3 hex nut, 2 M3 × 10 countersunk, 2 M3 inserts. The nuts are on
  BUILD-PLAN's to-buy list, not confirmed on hand.

The 10 mm plate is ruled out: the largest circle left in its full-thickness metal is 18.8 across, and the arm needs
19.5 × 34.5.
