# File 4 (the left leaf): recheck of the right part and of the fixes, 2026-12-12

Reviewer lens: the right part, and the fix stage's own changes. This covers the four file-4 programs in `nc/` as posted
at 13:04. The all-in-one gets the most attention, because it is the one Kai runs.

**Nothing in `hardware/` was edited except this report.** The scripts and their outputs are in
`/private/tmp/claude-501/s/983004606397/scratchpad/leaf10/recheck_geometry-fixes/`. Run them with
`~/.local/share/crown-cad/bin/python -I <script>`.

## How it was checked

I wrote a new G-code reader and height-map simulator for this recheck. It shares no code with `leaf_nc.py`, `cap_nc.py`,
`ncgeom.py`, `alu5_lib` or either earlier review.

- **`gcode.py`** reads the programs the way the controller does: everything from the first `(` or `;` is dropped.
  Arcs are split with a sagitta of 0.0005.
- **`sim.py`** holds the metal per 0.05 column as one Z interval.
  - T1 straight moves are swept exactly: each cell's stretch under the bit is solved for, and Z is linear along it.
  - T3 is a 45 deg cone with a 0.05 tip radius and a 1.5375 flute, then the 3.175 shank.
  - T2 is a 15 deg cone with a 0.15 tip radius.
  - Pieces are found in 3D: two columns touch when their Z intervals overlap.
- **`s1_state.py`** builds the plate as files 1-3 left it:
  1. Files 1 and 2 front face up.
  2. The page turn, X -> 101.8 - X with Y unchanged, done exactly on the grid.
  3. File 3 rear face up.
  4. Loose pieces are lifted out after file 2 (the mounts, 701.7 and 700.6 mm2) and after file 3 (the cap, 1580.1 mm2).
  5. The frame keeps 5471 mm2, 4775 of it on the tape.
  6. File 2 with or without the engraving gives the same frame.
- **`s2_replay.py`** replays a file-4 program on that state, move by move.
  - Rapids are judged in 3D against the metal as it is at that moment.
  - It records each line's bite and its worst 1 mm window.
  - It checks T3's shank and the moment the leaf comes free.
  - It can add XY and Z zero errors.
- **`s3_leaf.py`** compares the finished leaf with `leaf_alu_L.step`, placed as the header says.
- **`s4_free.py`**: the freeing, by plate thickness and Z0 error.
- **`s5_leadin.py`**: the two new lead-ins on a 0.01 grid.
- **`s6_equiv.py`**: the all-in-one against 4A then 4B.
- **`s7_rules.py`**: line rules and times.
- **`s10_diff.py`**: the fix stage's diff against `superseded/file4_before_review_fixes_2026-12-12/`.
- I also ran the skill's `fixture_check.py`, read-only.

## Verdict

I could not show that the posted programs are unsafe or make the wrong part.

- The leaf comes out as `leaf_alu_L.step`, to the grid. The one exception is the documented 0.10 lip at the bottom of
  each countersink.
- No rapid touches metal, and no feed plunges into metal.
- Every bite is within the presets, on plates 99.5 to 102.5 long and with zero errors of 0.5.
- The fix stage changed exactly the five things it lists, and nothing else.

The findings below are all minor. One concerns the fix itself: how late the leaf comes free depends on the plate
thickness. The rest are figures in the README and header that are wrong or narrower than stated.

## Findings, worst first

### 1. Minor (the freeing fix): "comes free 4.7 before the step-off" holds only for a plate 10.30 or thicker

The new freeing works like this:
- Five ramps of 0.2 run down to Z-10.30.
- Each ramp is deepest at the end of its lap, the front edge, running X42 -> X1.
- So after lap 5 the skin under the front edge is only 0 to 0.066 thick (`s4_base.log`: 0.000 at X2.0, 0.012 at X10,
  0.062 at X41).
- The flat lap 6 then frees the leaf on its last move, line 1827. At exactly 10.30 the bit is at X4.0 when that happens,
  3.0 from the step-off. My grid gives 3.0; the README gives 4.7.

A slightly thin plate, or a Z0 touched slightly low, cuts through part of that front skin already in lap 5. Lap 6 then
frees the leaf earlier, and the bit runs on along the free leaf's front wall at Z-10.45 (`s4_free.py`,
`s4_thin.log`, `s4_variants.log`):

| Plate (or 10.30 with Z0 that much low) | Leaf free at | Bit travel on the free leaf before the step-off |
|---|---|---|
| 10.30, 10.33, 10.44 | line 1827, bit at X4.0 | 3.0 |
| 10.29 | line 1827, X10.25 | 9.3 |
| 10.28 | line 1827, X16.5 | 15.5 |
| 10.27 (still inside the header's "off by more than 0.03, rebuild") | line 1827, X22.75 | 21.8 |
| 10.25 | line 1827, X35.0 | 34.0 |
| 10.20 or less | line 1811, the end of lap 5 | all of lap 6, about 124 |

- This is the machine-safety review's finding 6 ("bit keeps running along its wall"), cut from 44 to between 3 and 22
  inside the tolerance.
- It is not a crash: the leaf sits on 494.7 mm2 of tape and the bit is at the finished size.
- But the README's check "4.7 before the bit steps off (6 fails)" was proved only at the nominal thickness.

**Fix, pick one:**
- Run lap 6 the other way round, so it ends where the ramps start, at the thickest skin. Then the leaf is free at the end
  of lap 6 for any underside from Z-10.10 to -10.45. The slot is full width, so climb and conventional matter little
  there.
- Or say in the README that at 10.27 the bit runs about 22 on along the free leaf.

### 2. Minor (README and header figures): the least rapid clearance is 1.31, not 2.0; with a zero 0.5 off it is 1.0, not 1.5

- **Line 32** (`G0 Z1` at X-2.4375 Y79.5125) ends 1.0 over the rear face, with the bit's edge 0.85 off the plate's left
  edge. That is 1.31 in 3D, 1.329 on my grid (`r_all_base.log`).
- **Zero errors:**
  - With Z0 touched 0.5 low it is 1.008 (`r_zlow.log`).
  - With X0 set 0.5 right of the corner it is 1.068 (`r_xp.log`).
- The README says otherwise in two places:
  - "What the checks found" says "The least clearance is 2.0" and "(least clearance 1.5)".
  - "What the reviews changed" says "the rapids 2.0 clear".
- All of these are well over the 0.3 rule, so nothing unsafe follows. But the figures are wrong.
- My count is also 31 judged rapids, not 29. Six of them are zero-length `G0 X1 Y81.2625` moves, at lines 1723, 1740,
  1755, 1770, 1785, 1800 and 1815.

### 3. Minor (header and README): the 7.1 back-edge keep-out is right only for a 100.0 plate, and the length "need not be measured"

- The slot's back step-down is at Y104.9375, so the bit's edge reaches Y106.525.
- That is 6.525 past a 100.0 back edge, and 7.03 with the 0.5 zero error. So "7.1" is right for 100.0.
- But the files claim to be right "for any length from 99.5 to 102.5". On a 99.5 plate the edge is 7.03 behind the back
  edge, and 7.53 with the zero error.
- README "Measure first" 2 says the length "need not be measured". Then it says "Outside it, rebuild with `--plate-y`".
  Kai can only know he is outside the range by measuring.

**Fix:**
- Give the keep-out as "7.6 of the back edge" (or "to Y107.1 from the front edge").
- Say "check with a rule that the length is 99.5 to 102.5". The left strip X0-4 is whole from front to back, so it can
  be measured there.

### 4. Minor (header wording): name file 3's back clamp studs, as the L bracket is named

- With the plate in the bracket corner (bed 15,15) its back edge is at bed Y115.
- The bed's d10 holes at bed (10.5, 120) and (34, 120) are then 5 behind it, at work X-4.5 and X19, Y105. Those are
  the natural holes for file 3's back clamps.
- `fixture_check.py` with an M8 stud box in either hole (`--bed-clamp 30,116,38,124,20`, corner 15,15) finds 3 clamp
  hits:
  - the first row, line 83 at Y104.12, Z-1.68, which runs in the air behind the plate;
  - the outline channel, lines 1385 and 1402.
- This is not new: the pre-fix files hit the same studs, at lines 73-74, 1318, 1335 and 1664. The fix only moved the facing's reach from
  4.0 to 6.5 behind the back edge.
- The header's "Nothing else may stand within ... 7.1 of the back edge higher than the plate underside" does cover it.
  But only the L bracket is named.

**Fix:** add "take file 3's back clamps off, studs and step blocks too" to the HOLDING line.

### 5. Nits

- The README "Holding" says the bit runs 3.53 past the left edge in the outline; the header says 3.52. It is 3.525.
- The README gives the lead-in removal ratios as 1.22 (window) and 1.09 (outline). My 0.01-grid measure, peak removal
  per minute over 0.2 of travel against the lap's median, gives 0.91 and 1.00. Both are under 1.5, so the conclusion
  stands.
- The README's 0.0025 mm2 loose speck does not appear on my grid. The only pieces at the end are the frame (4555 mm2,
  3865 on the tape) and the leaf (494.7 mm2, all on the tape).

## What I verified independently

**The plate before file 4 (`s1_state.py`, `s3_leaf.py` part 3):**
- The leaf footprint X1-42 Y83-99 is 262400 cells, all full 10.30 metal.
- The nearest metal that is not full is 3.815 from the leaf, at X42.83 Y79.28. That is the ledge, Z-6.30 to -5.30.
- The README box, X0-47 Y81 to the back edge, holds 0 cells that are not full.
- Why the page turn and the width do not matter here:
  - All front-face cuts lie at Y < 83 or far to the right.
  - So the footprint does not depend on the plate width (101.7 to 102).
  - Nor does it depend on the page turn's exact width.

**The leaf against `leaf_alu_L.step` (`g1_step.py`, `s3_leaf.py`):**
- **The STEP:**
  - 41 x 16 x 3.6 with sharp corners.
  - The 4.10 bore is at (0, 0) and the 12.40 window at (24, 0).
  - The three 3.40 holes are at (5.5, -5), (12, 0) and (5.5, 5).
  - The three 45 deg countersinks run from r 3.4 at z 3.6 to r 1.7 at z 1.9.
  - My analytic model of it gives 1719.79 against the STEP's 1719.80 mm3. 0 of 4000 random points disagree with
    build123d's `is_inside`.
- **Placed by (8, 91), STEP z -> z - 10.30, not turned or mirrored:**
  - The bore is at X8 Y91 and the window at X32 Y91.
  - The holes are at X13.5 Y86, X20 Y91 and X13.5 Y96.
- **The replayed leaf:**
  - Metal X1.000-42.000, Y83.000-99.000, 494.71 mm2 from above (design 494.80).
  - Its underside is at -10.300 everywhere, and its flat top at -6.700, so it is 3.6000 thick.
  - No overcut anywhere.
  - Only 8 cells of metal fall outside the design, all on a design edge (grid).
- **The openings, as equivalent diameters, all centred to 0.001:**
  - bore 4.098;
  - window 12.399;
  - holes 3.403.
- **The countersinks:**
  - They are on the top face, the faced floor away from the tape. At hole 1, r 2.5, the top is -7.575 and the bottom
    -10.300.
  - They match the cone within 0.000 from r 1.9 to r 3.4.
  - The only material left proud is 0.100 at r 1.70-1.90. That is T3's 1.5375 cone against the 1.7 depth: the
    documented lip.
- **Left or right:**
  - `leaf_alu.step` is `leaf_alu_L.step` mirrored in X. Both have their cones at z 1.9-3.6.
  - The leaf is symmetric about its long axis, so L and R are the same part turned 180 deg.
  - The only handedness is the countersink face, and it is right.
  - The STEP has three countersunk holes, not four.

**Nothing cut outside the facing pocket.** 0 cells, judged against the analytic pocket X <= 47.075, Y >= 77.925 with
its R 5.075 corner at (42, 83).

**The all-in-one is 4A then 4B (`s6_equiv.py`):**
- The 1794 code lines are identical once 4A's G28/M30 and 4B's G90 G94/G17/G21 are dropped.
- The 1743 parsed motions are identical: kind, end point, feed, tool, arc centre and spindle.

**4A -> 4A2 -> 4B:**
- 4A2 opens the bore from 4.101 to 4.138 and changes nothing outside r 2.069.
- The leaf is otherwise the same.

**The fix stage changed exactly the five listed things (`s10_diff.py`):**
- Level 1's slot now runs from Z0.5: 36 -> 44 lines.
- Seven more air rows per level: 54 -> 61 rows.
- The slot's back step-downs moved from Y102.4375 to Y104.9375 in every level.
- The two lead-ins.
- The freeing laps.
- No other code line differs.

**The fixes, one by one:**
- **Level 1 in the air:**
  - Lines 34-41 and 42 cut nothing. Line 43 takes 0.0437.
  - Every slot pass takes at most 0.1813, also with Z0 0.5 low (`r_zlow`).
  - Z steps happen only at X-2.4375 Y79.5125 and X45.4875 Y104.9375, 21 at each.
  - With Z0 0.5 low, level 1's rows take 0.872 mm2 per mm on the 0.05 grid. Exactly, it is 2.175 x 0.363 = 0.79.
- **Rows past Y102.5:**
  - 61 rows per level, all 0.363 apart, from Y104.1245 to 82.3445.
  - The plate states were also built at 99.5 and 102.5 long and replayed.
  - There are no plunges into metal, and the slot passes are at most 0.1813.
  - The rows' worst 1 mm window is 0.671 mm2 per mm on the grid (0.608 exactly) on 99.5, 100 and 102.5 plates.
  - With Y0 also 0.5 off on a 102.5 plate, the first row takes 0.755.
  - Travel: the tool centre spans X-2.4375 to 47.075 and Y79.5125 to 104.9375. That leaves the soft limits only if
    the plate's front-left corner is under bed X 0.47 or over bed Y 103.5.
  - `fixture_check.py` at corner 20,15 and 19.7,15 is clear. At 15,15 it gives the 5 bracket issues the README records.
- **The arc lead-ins (`s5_leadin.py`, 0.01 grid):**
  - The approach moves, lines 969 and 1726, cut nothing.
  - The window arc, line 970, peaks at 784 mm3/min at F600. The lap's median is 861.
  - The outline arc, line 1727, peaks at 470 against 468.
  - Neither arc reaches inside the leaf. The window wall ends at r 6.1996-6.1999.
  - No outline wall is left within 0.02.
  - Both arcs are tangent to their laps and climb, and both laps climb.
  - Arc chords fall away from the wall.
- **The freeing ramps:**
  - Each of laps 1-5 takes at most 0.200 in any column. Lap 6 takes 0.196.
  - There is no plunge into metal: each lap's step-off at depth clears the next lap's plunge spot.
  - The leaf stays joined through 4A, the channel, the finishing lap and laps 1-5. It is free during line 1827.
  - With the plate up to 10.44 thick the leaf still comes free. Over 10.45 a skin is left, as the AFTER line says.
    Z0 0.15 high also frees it.
  - Z0 0.5 high leaves 0.35 of skin, as documented. Z0 0.5 low frees it in lap 3, and the leaf is then 0.5 thin anyway.

**Rapids and line rules (`s2_replay.py`, `s7_rules.py`; all four files, and the 11 variants):**
- No G0 cuts metal. 31 are judged, the least 1.329.
- The 20 straight lifts are clear of metal above them. The least side gaps are 0.1125, in the 3.4 holes. Kai's
  2026-12-12 rule allows straight lifts.
- T3's shank never touches metal (worst -0.040, line 1271). Its least side gap is 0.101, at line 1316.
- No feed is over F1200, and no Z rate is over 600.
- After each M6 there is only `G0 Z20`, then the XY move.
- Every comment is one plain bracket at the end of its line. There are no semicolons, and no code is longer than 41
  characters.
- The header lines run to 750 characters, against 369 in file 3, which ran. They are pure comments.

**Header and README figures:**
- Times at feeds plus rapids at 1200 (Z at 600), with 1 min per tool change:
  - ALL: 41.0 cutting + 0.35-0.61 rapids + 3 = 44.3-44.6 min. The header says "about 42 ... about 45".
  - 4A: 29.2 + 2. The header says 29 / 31.
  - 4B: 12.1 + 1. The header says 12 / 13.
  - 4A2: 0.6 + 1. The header says 1 / 2.
- The order matches the ORDER line.
- The sleeve test is at the M6 of line 1369.
- **Touch-off spots after file 4:**
  - X55 Y91 is 7.98 from any cut and 9.0 from the edge.
  - X70 Y91 is 8.18 clear.
  - File 3's X16 Y77 is now 0.93 from the pocket.
  - X7 Y12 is 7.28 clear.
- Every other figure on the PARTS, ZERO, THE CUTS, ORDER and AFTER lines matches the program.
- **Tape:**
  - The frame keeps 4775 mm2 before and 3865 after; the README says 4784 / 3873, the grid difference.
  - The leaf keeps 494.7 mm2.
