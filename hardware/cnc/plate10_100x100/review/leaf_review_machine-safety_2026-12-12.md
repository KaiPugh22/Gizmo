# File 4 (the left leaf): machine-safety review, 2026-12-12

This review covers the four file-4 programs in `nc/`, as posted at 11:49. The all-in-one gets the most attention, because it is the one Kai is handed.

**Nothing in `hardware/` was edited.** The scripts and their outputs are in
`/private/tmp/claude-501/s/983004606397/scratchpad/leaf10/review_machine-safety/`.

## How it was checked

I wrote a separate G-code reader and simulator, `rsim.py`. It shares no code with `leaf_nc.py`, `cap_nc.py`, `ncgeom.py` or `alu5_lib.py`.

- **The bit:** a flat T1 is swept exactly along each straight piece, with Z linear. Arcs are split so the sagitta is under 0.001. T3 and T2 are cones, stamped every 0.005 to 0.01.
- **The plate after files 1-3 (`state.py`, `frame.py`):**
  - Files 1 and 2 were swept front up and mirrored with X -> 101.8 - X. File 3 was swept rear up.
  - Each 0.05 cell holds the metal between the front cuts and the rear cuts.
  - Every piece not joined to the plate border was lifted out.
  - The pieces lifted out are the cap (1579.1 mm2) and the two mounts (701.4 mm2 each). This matches the builder.
  - The cap comes out free even with no foil torn.
- **The replay (`replay.py`):** file 4 runs in order on that state.
  - **Rapids:** each is judged against the metal as it is at that moment. The distance is 3D, from the bit's cylinder to each column, and 0.3 is required.
  - **Straight lifts** are checked for metal over the bit.
  - **Feed moves** are cut in 0.1 pieces. For each piece I recorded the metal removed, the depth and the position. `eng.py` turns these into cross-section per mm of travel over 1 mm windows.
  - **T3's shank** is checked against the metal above the cone.
  - **Loose pieces** are labelled at the end.
- **Finer checks:**
  - `ledge_fine.py`: the corner where the pocket meets the cap ring, on a 0.01 grid.
  - `leafgeom.py`: the leaf against `leaf_alu_L.step`, read directly with build123d, on a 0.02 grid.
- **Line rules (`rules.py`):** comments, feeds, M6, rapids and extents.
- **Fixture check:** the skill's `fixture_check.py`, run read-only.

## Findings, worst first

### 1. CRASH: with the plate against the L bracket, the facing and the outline mill into it

**What the programs do at the left edge:**
- The facing pocket is open at the left edge. Its centre runs to X-2.4375, so the bit edge reaches X-4.025.
- On every level, every row turns at X-2.44 and every odd slot pass steps down there.
- Level 4 (all-in-one lines 482-632) goes down to Z-6.70. That is 3.6 over the bed.
- The whole outline (lines 1311-1754) runs its loops at X-0.5875 to X-1.9375, down to Z-10.45. The bit edge reaches X-3.525.

**Why the bracket is likely there:**
- Kai usually locates plates in the bracket:
  - `block1/README.md` lines 31-32: "L bracket on the front and left edges", and after the page turn "pushed back into the bracket".
  - `eye_back/README.md` line 60: "XY on the front-left corner, with the L bracket front and left".
- The controller's default work zero, Anchor 1, is the bracket's inside corner (`bed-and-fixtures.md`).
- The bracket is about 5 tall (Kai, 2026-12-06, `block1/README.md` line 256).

**What the fixture check finds.** The command:

```
python3 -I carvera-z1/tools/fixture_check.py <all-in-one> --stock-corner 15,15 --stock-thickness 10.3 --bracket-height 5 --board 0.1 --stock-size 101.8,100 --json
```

It exits 1 with 5 `bracket` issues:
- line 491: level 4's first pass at the left end, tip Z-5.53;
- lines 498-522: the same, on the next passes;
- lines 607-632: level 4's rows, up to 1.59 into the bracket at Z-6.70;
- line 1315 and 33 more: every lap of the outline channel;
- line 1340 and on: the outer loop of the 4.4 channel, down to Z-9.30 and the freeing to Z-10.45.

With the plate 5 off the bracket (corner 20,15) there are no issues. At 4 off (19,15) the bit is 0.02 into the bracket.

**What the header and README say:**
- They say "Nothing may stand within 4.1 of the plate left or back edge higher than the plate underside".
- They never name the L bracket. `machine-setup.md` asks for exactly that: "say 'measure the bracket, or take it off'".
- The plate is to stay where file 3 left it, so if it sits in the bracket, moving it is not an option.
- 4.1 also leaves no room for the 0.5 zero error the rest of the job is checked against. With X0 set 0.5 left of the corner, the bit edge reaches 4.525 past the edge.

**Fix:**
- Name the bracket in the HOLDING line and the README: "if the plate's left edge is against the L bracket (or within 4.6 of it), unbolt the bracket's left arm before running, without moving the plate".
- Make the stated keep-out 4.6.
- Or rebuild so nothing goes past X0. For that, the leaf has to sit about 5.2 in from the left edge with a closed left wall. The pocket then reaches about 4 further into the cap-ring corner.

### 2. Plate length in Y never measured: on a long plate the first row of every level is up to 5 times the preset

The facing rows are built for Y = 100.0 + 0.4. The plate measured 101.8 wide in X on a nominal 100 ("101.7, 101.8, 102"), so its length may be long too.

I replayed the all-in-one on longer plates (`replay.py --py`, `py.log`). The first row of each level is lines 74, 224, 374 and 524. Against the preset's 0.608 mm2:

| PY | First row of each level |
|---|---|
| 100.3 | 0.671 mm2 (as built) |
| 100.5 | 0.84 mm2, 1.4 x |
| 101.0 | 1.68 mm2, 2.8 x |
| 101.8 | 3.02 mm2, 5.0 x: 1.675 deep, 1.8 wide, F690, tape only |

At PY 101.8 the slot's back-end steps down also land in metal: lines 37, 45, 53 and on, "G1 Z.. F200" at X45.4875 Y102.4375. Each takes a crescent 0.95 wide, 0.34 mm3.

- The header does ask for Y ("off by more than 0.3, rebuild with --plate-y").
- Covering a long plate is cheap: about 7 more air rows a level, about 2 minutes.
- The nest job on the same kind of plate did this ("the plate may be up to 102.5 front to back").

**Fix:** start the rows and the back-end steps down for a plate up to 102.5 (`BACK_EXTRA` 2.9), or have Kai measure Y and rebuild before running.

### 3. Minor: Z touched off low overloads level 1's first wall-slot pass

The first pass (lines 33-35) runs flat at Z-0.1675, full width, in from the open left edge. It has no air pass above it.

With Z0 touched 0.5 low:
- that pass is a 0.67 deep full-width slot at F500, 2.14-2.23 mm2. That is 3.4 x the slot preset, for about 70 mm, on a tape-only plate (`off_0,0,-0.5.json`);
- level 1's rows run 2.175 deep (0.87 mm2, 1.4 x).

Even 0.1 low gives a 0.27 slot. File 3 on this same plate ramped level 1 from Z0.5 with air laps for exactly this reason.

**Fix:** four flat passes at Z0.5, 0.335, 0.1675 and 0 before the first real one. That adds about 35 s.

### 4. Minor (inherited): the last freeing lap takes up to 0.286 of metal, not 0.2

Line 1742, X43.5875 between Y99 and Y83, Z-10.29: 0.92 mm2 full width, 1.43 x the 0.2 slot rule.

- The last lap ramps 0.35 (Z-10.1 to -10.45) over a floor the previous ramp left sloping.
- So it cuts 0.2 + 0.15 s until the metal runs out at s = 0.57.
- This is `alu5_lib.outline_channels`, the same in the reviewed leaves.
- The 4B header and the wing_alu5 README both say "the last 0.2".

**Fix:** ramp the last lap to Z-10.30 like the others, then a flat lap at -10.30 and one at -10.45. Or correct the text.

### 5. Minor (inherited): straight radial entries into full-depth walls at F1200

- **Line 904**, the window finishing lap: the bit moves from the centre straight out to r 4.6125 at Z-10.45. The last 0.15 goes into a 3.6-deep wall, peaking at 3.6-4.2 mm2 per mm.
- **Line 1660**, the outline finishing lap: the bit goes 0.15 straight into the 2.6-deep leaf wall, 1.39 mm2.

At 10000 rpm the single flute takes 0.12 a rev. So for about one turn it takes a chip 0.12 thick head-on, over the full depth. That is about twice the finishing lap's own peak chip.

This comes from `alu5_lib.pocket_bore` and `outline_channels`. The right leaf was cut with the same moves on 2026-12-11.

**Fix:** an arc lead-in, or the last 0.3 of each approach at F300.

### 6. Minor (inherited): after the leaf is free, the bit keeps running along its wall

- The leaf comes free during line 1750 (`free_point.py`, replaying 4B move by move).
- Lines 1751-1752 then run the front-right arc and the whole front wall, about 44 mm, at the finished size and Z-10.45. They cut only tape.
- Only then does line 1753 step 0.15 off.
- The leaf is held by 492 mm2 of tape and the bit is in contact with its wall.

**Fix:** step off outward and lift after line 1750. That also saves time.

### 7. Ask first: Kai says the parts so far are "pretty not great"

Kai's latest message, the one that started this run: "The U-shaped parts came out okay. Like the thing that has like a groove in, they seem fine. But everything else seems pretty not great."

Two things this review can't rule out:
- **The leaf operations.** The right leaf was cut on 2026-12-11 with these same `alu5_lib` operations. `wing_alu5_nest/nc/2R3_FINISH_cap_leaf_clamp_RACKS_LEFT_IN_ORIGIN_FRONT_LEFT.cnc` has the countersinks at lines 517-597, the channel at line 7221 and the finishing lap at line 7603. File 4 repeats them unchanged.
- **The plate's state.** The cap came off this plate (files 2-3). This review, like the build, assumes files 1-3 ran as posted.

**Before running:**
- Ask which parts were not great and how.
- Look at the back-left corner, X0-48 Y77-100, for anything standing above the rear face.
- Look at the cap ring, X36-48 Y74-82, the same way.

### 8. Minor: the touch-off spot sits where file 3's back clamps pressed

- X55 Y91 is in the back band, Y86-100, where file 3's back clamp toes sat.
- A toe dent or a raised burr there moves Z0. The builder's spot search looked at cuts only.
- The leaf's underside lies where side 1's back clamp toes pressed.

**Fix:** check the spot is clean and flat before touching off. Otherwise use any uncut back-band spot at least 7 from X47.

Two small text mismatches, with no effect on safety:
- the header says "about 495 mm2" of tape under the leaf, the README says 497, and the 0.05 grid gives 492;
- the task text gives file 3's touch-off as X15 Y77, the file 3 header as X16. Both spots are still uncut rear face.

## Checked and found right

- **The plate after files 1-3:**
  - the leaf footprint, X1-42 Y83-99, is all full 10.30 metal, 3.81 from the nearest metal that is not;
  - the ledge at the pocket's front-right corner is 1.0 thick (Z-5.30 to -6.30) over void, 6.43 mm2 of it inside the pocket.
- **Rapids:**
  - 23 judged in 3D against the metal at that moment, none within 0.3. Every one ends over air or 7.7 over the faced floor.
  - 25 straight lifts, none with metal over the bit.
  - The same holds for X and Y off by 0.5, Z 0.5 low, and the four corner combinations.
- **Feeds:** none over F1200. The Z component is at most 600, on the pure-Z peck moves at F600. All four files.
- **Tool changes:** after each M6 (lines 20, 1164, 1303) comes G0 Z20, then the XY move. Every rapid down ends at Z1, and the first move into the work is always a feed.
- **Comments:** every comment is one plain bracket at the end of its line. There are no semicolons and no code line carries a comment. Every line over 128 characters is a pure comment, so if the controller drops long lines, no code is lost.
- **Arcs:** no radius mismatch, and no arc that would read as a full circle by mistake.
- **The all-in-one** is 4A then 4B, code line for code line (`diff`).
- **Off the plate:** the bit centre goes at most 2.4375 past the left and back edges (4B: 1.9375). That is by design, and it is the risk in finding 1.
- **Load:**
  - wall-slot passes 0.1675 full width, 0.53 mm2;
  - facing rows 1.675 x at most 0.4, 0.671 mm2 on the 0.05 grid (1.10 x the preset);
  - window levels 0.197;
  - channel 0.2.
  - Facing loads on a plate longer than 100.3 are in finding 2.
- **T3's shank:** at least 0.101 clear, 0.163 below the faced floor. The same under every offset.
- **Plunges:** no feed plunge into more than 0.05 mm3 of metal under any offset, or on a plate up to 100.5 long. At 101.0 and 101.8 the back-end steps down bite metal (finding 2).
- **The leaf against the STEP:**
  - no overcut; the top is faced flat at -6.700;
  - bore 4.099, window 12.398, holes 3.398;
  - the countersinks match the cone, apart from the accepted 0.10 lip at r 1.70-1.87.
  - The STEP does have **three** countersunk holes.
- **Freeing:** the leaf stays joined through 4A, and 4A2 removes 1.2 mm3 at the bore only. It comes free at line 1750. The leaf has 492 mm2 on the tape; the frame goes from 4784 to 3873 mm2.
- **Loose pieces:** none but the leaf on the 0.01 grid (one 0.005 mm2 speck on the 0.05 grid). The wedges where the pocket meets the cap ring are 44-45 degree knife edges, not thin fins.
- **The touch-off spot** X55 Y91 is uncut on both faces, 8.43 from the nearest cut, and file 4 never comes near it (the pocket ends at X47.075). File 3's old spot is also still uncut.
- **Plate width:** with it at 101.6 or 102.0 (where the front cuts land after the page turn), nothing changes.
- **Z touched 0.5 high:** the leaf is not freed and 0.35 of skin is left. The 4B header does not say to score it free, as file 3's does.
