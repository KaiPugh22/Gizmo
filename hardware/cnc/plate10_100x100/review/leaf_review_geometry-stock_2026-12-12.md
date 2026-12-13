# File 4 (the left leaf): geometry and stock review, 2026-12-12

Reviewer: geometry and stock. I did not edit anything in `hardware/` except this report.

The scripts are in `/private/tmp/claude-501/s/983004606397/scratchpad/leaf10/review_geometry-stock/`.
- Run them with `~/.local/share/crown-cad/bin/python -I <script>`, in the order r2, r3, r4, then the rest.
- `rsim.py` is my own G-code reader and height-map simulator, on a 0.05 grid.
  - T1 is flat, r 1.5875. T3 is a 90 deg cone with a 0.05 tip radius. T2 is a 30 deg V.
  - It does not use `ncgeom`, `cap_nc`, `leaf_nc` or the `alu5_lib` simulator.
- The STEP is read again with build123d (`r1_step.py`).

## Verdict

I could not show that the posted programs are unsafe or make the wrong part, for the plate as files 1-3 were simulated.
Every claim about geometry and stock that I re-derived matches, to within one grid cell.

There are two things to settle before Kai runs it:
1. His latest message says the parts other than the U-shaped ones came out "pretty not great". File 4 repeats the
   right leaf's operations move for move.
2. The plate's length in Y has never been measured. The README understates what happens if it is long.

The rest are small documentation errors.

## Findings

### 1. Kai reports the other parts came out "pretty not great" (conditional, wrong-part risk)

- The user message relayed with this run says: "The U-shaped parts came out okay ... But everything else seems pretty
  not great."
- File 4 makes the leaf with the same operations as the right leaf cut on 2026-12-11:
  - That leaf came from the nest job, whose files include `2R3_FINISH_cap_leaf_clamp_...` and `2R4_RESUME_finish_after_halt_...`.
  - Both the nest job and `wing_alu5` use `alu5_lib`'s leaf operations.
  - `r6_compare.py` shows file 4's bore, window and its finishing lap, three holes, three countersinks and 4A2 are the
    `wing_alu5` leaves job's left-leaf moves, moved and lowered by 5.30, move for move.
  - The only difference is the entry: G0 Z1, then a feed down through the pocket's air.
  - The outline channel and the freeing laps have the same loops (offsets 1.74 / 2.94 and 1.59), levels and feeds.
    Only the seam point differs.
- So if the right leaf, or the cap from this plate, is among the "not great" parts, file 4 will very likely repeat the
  fault. The simulation cannot see faults like poor finish, sizes off, chatter or the plate moving on the tape.
- **Fix:** before running file 4, ask Kai what was wrong and with which parts.
  - If it was the leaf, fix the operation first.
  - If it was the cap (files 2-3), look at the back-left corner and check the plate has not moved on the tape.
  - If it was the holding, think again before a 6.7 deep facing on tape alone.

### 2. The plate's Y length is unmeasured, and the README understates a long plate (minor, documented)

- The facing assumes the back edge is at Y 100.0.
  - The wall slot steps down at the back end at X45.4875 Y102.4375: 4A lines 36, 44, 52, 60, 68 in level 1, and the same
    in every level. The bit's edge is then at Y 100.85.
  - The first row runs at Y101.6245 (4A line 73). The bit's edge is at Y 100.037.
- `r9_py.py` works out the effect directly from the posted 4A:

| Real Y length | Back step-downs | Widest row side cut | Times the preset (0.608 mm2) |
|---|---|---|---|
| 100.3 | in air | 0.363 | 1.0 |
| 100.6 | in air | 0.563 | 1.55 |
| 101.0 | 0.15 into metal | 0.963 | 2.65 |
| 101.4 | 0.55 into metal | 1.363 | 3.75 |
| 101.8 | 0.95 into metal | 1.763 | 4.86 (2.95 mm2) |

- The overload is on the first row of every level, with tape only.
- README lines 278-280 say "At 101.0 and over ... 0.17 into metal ... up to 3 times the preset". That only holds up
  to about 101.1. The width measured 101.8, so a 101.8 length is quite possible.
- The rebuild works. I rebuilt in a scratch copy with `--plate-y 101.8`:
  - no problems;
  - the leaf at Y84.8-100.8;
  - touch off at X55 Y93.
- With `--plate-y 100.0` the rebuild reproduces all four posted programs byte for byte.
- **Fix:**
  - Give the numbers per length. Or say that the first row's side cut is the real length less 100.04, so it grows by
    0.28 x the preset for every 0.1 of extra length. The back step-downs reach metal from 100.85.
  - Better, make the facing independent of Y. Start the rows, and put the slot's back step-down, past Y 102.5, as the
    nest job's facing does: "plunges with the bit's edge 3.0 past" the back edge.
  - The leaf is placed from the front edge, and 4B's channel clears up to 4.5 behind it. So nothing else depends on Y.
  - It costs about 6 rows in the air per level, about 2 min.

### 3. README line 322 calls a region whole that is not (minor)

- It says "check that the back-left corner, X 0 to 48 and Y 77 to 100, is whole and flat".
- `r3_corner.py` finds 9407 cells (23.5 mm2) in that box that are not full thickness, at X 37.15-48, Y 77.0-80.6.
  They are the cap hole's ring and the ledge. `r3b_map.py` draws them.
- **Fix:** say "X 0 to 47 and Y 81 to 100 is whole. In front of that, the cap's ring reaches Y 80.6 at X 37-48. That
  is expected."

### 4. Small wording mismatches (minor)

- README line 68, the File 3 section, still says the file 3 touch-off was X15 Y77.
  - File 3's header (line 2) and `check_cap.json` `touch_off.at` say X16 Y77.
  - The new section, line 273, correctly says X16.
  - This was there before file 4. The task text repeated X15.
- README line 235 says the pocket is "the leaf grown by its outline channel and 0.5 more (5.075)".
  - The channel's outer wall is 4.525 out, so the margin is 0.55.
- The ALL and 4B headers (line 5) say "about 495 mm2" of tape under the leaf. README line 290 says 497.
  - 495 is the STEP's underside area (494.8). 497 is the grid's 497.4.
  - Both are fine. Pick one.

### 5. A knife-edge of scrap where the pocket corner meets the cap ring (minor, no change needed)

- `r10_fin.py` finds where the pocket's front wall meets the cap ring at X 38.4-38.65, Y 77.85-77.9.
  The full-height metal there tapers to 0.1-0.2 wide.
- The pocket's round corner also cuts right through the 1.0 ledge into the front channel's void, at about X 46-47,
  Y 80.
- Both are in the scrap frame. The only loose piece is the 0.0025 mm2 grid speck the README lists.
  `r8_stages.py` shows nothing comes loose after any facing level's slot or rows.
- Expect a burr or a small sliver there. README "What could not be proved" already warns that the ledge may chatter.

## What I verified independently

- **The plate after files 1-3** (`r2_state.py`):
  - files 1 and 2 simulated front up, the page turn X -> 101.8 - X (file 3's header says it was built for 101.80),
    then file 3;
  - three pieces lifted out: the cap, 1579.6 mm2, and two mounts of 699 mm2;
  - one frame;
  - foil 26.66 mm2, 0.100 thick at most.
  These match `check_leaf.json`. File 2 with or without the engraving gives the same frame.
- **The leaf's footprint**, X1-42 Y83-99:
  - It is all on full 10.3 metal, and the front face under it is uncut.
  - It is 3.796 from the nearest metal that is not full, at X42.85 Y79.30 (the ledge).
  - Corner by corner my numbers match the README: back-left along X 3.80, back-right along X 0.15, none of the others fit.
- **Inside the facing pocket**, before file 4, there is only:
  - 6.45 mm2 of ledge (lo 4.0, top Z-5.3, 1.0 thick) at X 38.8-46.15, Y 77.95-80.15;
  - 0.1 mm2 of the old freeing slot.
- **Nothing outside the pocket is cut** (two cells of give): 0 cells. File 4 removes 1035.4 mm2 of area.
- **The leaf against `leaf_alu_L.step`** (`r4_file4.py`):
  - It is the STEP moved by (8, 91), not turned and not mirrored.
  - 3.570-3.600 thick on its flat top, the low values only at the countersink mouths (r 3.40-3.42, grid).
  - Underside lo = 0.
  - No metal outside the outline.
  - The openings, all through:
    - bore 4.100;
    - window 12.400;
    - holes 3.394 (grid);
    - centres within 0.000.
  - The countersinks are on the top face (the faced floor, away from the tape), as the STEP has them (cones z 1.9-3.6):
    - mouth radius 3.408 (STEP 3.4);
    - flank within 0.03 of the STEP;
    - 0.08 left at r 1.75 (the reviewed 0.1 lip);
    - they break out 0.4 through the long edges, as the STEP has them.
- **Left or right:**
  - The STEP has three countersunk 3.4 holes, not four. So does the printed `leaf_L.step` (`r1b_step_printed.py`).
  - `leaf_alu_L` is `leaf_alu` mirrored in X. The leaf is symmetric about its long axis, so the two are the same part
    turned 180 deg.
  - The only handedness is which face carries the countersinks, and that is right.
- **Freeing:**
  - The leaf stays joined through 4A, the channel, the finishing lap and freeing laps 1-4. It is free after lap 5.
  - Tape under the leaf: 497.4 mm2. Under the frame: 3872.3 mm2 after, 4783.3 before.
- **4A2** opens the bore to 4.159 on the grid and changes nothing outside r 2.3.
- **Touch-off X55 Y91:**
  - uncut on both faces within 3;
  - 8.42 from any cut by files 1-3;
  - 7.95 from file 4's pocket.
  - File 3's spot is 0.95 from the pocket, as the README says.
- **Machine rules** (`r5_rules.py`, my own reading of each file):
  - Every comment is one plain (...) at the end of its line. No semicolons.
  - XY feeds at most F1200. Z rate at most 600.0.
  - Nothing goes down after an M6 before the first XY move.
  - The lowest rapid descent ends at Z1.00. There are no XY rapids under Z2.
  - Rapids from below Z0 are straight lifts only (Kai's 2026-12-12 rule allows them).
  - Every facing step-down is 0.85 off the plate.
- **The all-in-one** is 4A's body then 4B's, line for line, ending G28 M30.
- **The split:**
  - 4A, 4A2 and 4B behave like the `wing_alu5` leaves job's A, A2 and B: the sleeve test after A, A2 optional, the
    outline last.
  - The all-in-one puts the sleeve test at the tool change back to T1. That is Kai's one-file-per-side rule.
- **Times**, as feed lengths / F, rapids at 1200 and 1 min a tool change:
  - ALL 41.5 min against the header's "about 42 min in all";
  - A 28.5 against 29;
  - B 13.1 against 13;
  - A2 1.6 against 2.
- **Tool-centre extents** (`r6b_extents.py`):
  - The facing goes to X-2.4375 and Y102.4375. The original leaves facing also went to X-2.4375.
  - 4B goes to X-1.9375 and Y101.9375.
  - The header's "2.44 / 1.94 past the edges" and "within 4.1" are right.
- **The posted programs are what `leaf_nc.py` makes.** A rebuild in a scratch copy of the folder with the README's
  command gives byte-identical files.
