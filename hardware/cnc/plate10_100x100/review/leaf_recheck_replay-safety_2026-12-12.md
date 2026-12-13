# File 4 (the left leaf): recheck of machine safety by an independent replay, 2026-12-12

This recheck covers the four file-4 programs in `nc/` as posted at 13:04, after the fix stage. The all-in-one gets the
most weight, because it is the one Kai runs. The task was to try to refute that they are safe and make the right part.

**Nothing in `hardware/` was edited** apart from writing this file. The scripts and every output are in
`/private/tmp/claude-501/s/983004606397/scratchpad/leaf10/recheck_replay-safety/`.

## Verdict

I could not refute it on the nominal setup. With the zero exact and the plate as built, my replay finds:
- no rapid near metal;
- no plunge into metal;
- no load over 1.10 times its preset;
- T3's shank never touches;
- the touch-off spots are never cut;
- the leaf comes out right.

Two claims hold only at the exact Z zero and thickness:
- **"The leaf comes free near the end of the flat lap, then the bit steps off".** With Z0 touched 0.1 low, the bit runs
  a whole lap, 125 mm, along the wall of the free leaf. At 0.5 low it runs 3 laps, 373 mm.
- **"Right for any plate length from 99.5 to 102.5"** (with the zero allowed 0.5 off). Stacking a 102.5 plate, Y0 0.5
  forward and Z0 0.5 low puts level 1's first row at 1.61 times the preset.

Both are minor. Nothing here is a crash.

## How it was checked

This is my own code. It shares nothing with `leaf_nc.py`, `alu5_lib`, `ncgeom` or the first round's `rsim.py`.

- **`gread.py`** reads a line the way the Carvera does: everything after the first `(` or `;` is dropped. Modal G0-G3
  and F are tracked. Each M6 parks the bit at the setter with Z unknown. Arcs are rebuilt from I/J, and each arc's end
  radius is checked against its start.
- **`grid.py`** is a two-sided height map. Each column holds metal from `zb` (cut up from the front face, now down) to
  `zt` (cut down from the rear face).
  - T1 is a flat 3.175, swept exactly along every straight piece with Z linear.
  - T3 is the library's chamfer bit: 0.1 tip, 90 degrees, cone 1.5375 long, then the plain 3.175 shank.
  - T2 is the 30 degree bit with a 0.3 tip.
  - Arcs are split so the sagitta is at most 0.0005, and no piece is longer than 0.1.
- **`build_state.py`** builds the plate as files 1-3 left it:
  - files 1 and 2 are swept front up;
  - the result is page-turned (X to W - X, done as an exact index flip);
  - file 3 is swept rear up;
  - after files 1-2 and again after file 3, everything not joined to the frame is lifted out. Columns count as joined
    when their metal overlaps by more than 0.0001.
  - It finds the two mounts (701.9 and 700.9 mm2) and the cap (1580.1 mm2).
  - The leaf footprint is all full 10.30 metal, 3.85 from the nearest metal that is not.
  - The ledge in the pocket's front-right corner runs from Z-5.30 to -6.30, at X 38.8 to 47.0, Y 77.9 to 80.3.
- **`replay.py`** runs file 4 on that state, move by move.
  - **Rapids** are judged in 3D against the metal at that moment, from the bit's real profile.
  - **Straight lifts** are checked for metal over the bit.
  - **Every feed piece** records the metal removed and the deepest column it cut.
  - **Pure-Z feeds down** record their metal: these are the plunges.
  - **T3's shank** is checked against the metal at that moment in two ways:
    - radially, against metal standing above the cone top;
    - in 3D, against all metal.
  - **The leaf's connection to the frame** is checked after every move that cuts a column through. When the leaf comes
    free, the move is replayed piece by piece to find where. From then on, every piece's gap to the leaf body is logged
    (leaf cells over 0.5 thick).
  - **New loose pieces** are listed as they appear.
  - **The two touch-off spots** are watched.
- **`engage.py`** gives metal per mm of XY travel over 1 mm windows, by tool and feed, against the wing_alu5 presets.
  1.5 times the preset is 0.915 mm2 for a row and 0.953 for a 0.2 slot. A F500 piece cutting deeper than 0.3 is also
  flagged.
- **`rules.py`** checks line by line:
  - comments, characters and line lengths;
  - F, and the Z part of each feed;
  - what happens after each M6 (nothing below Z15 before the first XY move, the oak rule);
  - G0 ends;
  - the arcs;
  - the spindle;
  - the all-in-one against 4A then 4B.

**Variants replayed:**
- **Programs:** the all-in-one; 4A, 4A2 and 4B in order; 4A then 4B.
- **Zero:** exact; X ±0.5; Y ±0.5; Z0 0.5 low and 0.5 high; the four X/Y corners with Z0 0.5 low; Z0 low by 0.05, 0.1,
  0.2 and 0.3.
- **Plate:**
  - length 99.5, 100 and 102.5 (with Z0 low, and with Y ±0.5);
  - width 101.7 and 102.0 (with the turn done on the real width);
  - thickness 10.27 and 10.33;
  - file 2 with and without the engraving.
- **Grid:** 0.05 on the whole plate, and 0.025 for the nominal, Z0-low, X-0.5 and split runs.

The 0.025 runs agree with the 0.05 runs to the grid.

## Findings, worst first

### 1. Minor: the bit runs along the free leaf for a full lap or more if Z0 is a little low or the plate a little thin

**What the programs do.** The six freeing laps run at the finished size, so the bit's side is tangent to the leaf's
wall the whole way round:
- all-in-one lines 1739-1829;
- 4B lines 390-480.

The fix stage made the sixth lap flat at Z-10.45 so that the leaf comes free during its last move (line 1827). That
holds only while the plate's underside is exactly at Z-10.30. Lowering Z0 by d moves every lap down by d, and a thinner
plate does the same. So the leaf comes free one lap earlier for about every 0.2 of error. After that the bit runs on,
tangent to the free leaf's wall, at F500, with the tape alone holding the leaf.

**Replayed** (`w_all_*.json`, "free_at" and "after_free_by_line"). "Gap" is from the bit's side to the nearest cell of
the leaf body. Every logged piece has gap 0.000, so it is tangent.

| Case | Leaf comes free | Travel tangent to the free leaf after that |
|---|---|---|
| as built | line 1827, at X4.2 (4B line 478) | 3.3 mm: the last 3.2 of line 1827, then the 0.15 step-off |
| plate 10.27 (inside the 0.03 the header allows) | line 1827, at X22.8 | 21.9 mm |
| Z0 0.05 low | line 1827, at X35.2 | 34.3 mm |
| Z0 0.1 low | line 1811, end of ramp lap 5 (4B 462) | 124.8 mm: the whole flat lap, lines 1818-1828 |
| Z0 0.2 low | line 1811 | 127.4 mm |
| Z0 0.3 low | line 1796, end of lap 4 (4B 447) | 249 mm: laps 5 and 6 |
| Z0 0.5 low | line 1781, end of lap 3 (4B 432) | 373 mm, about 45 s at F500: laps 4, 5 and 6 |
| Z0 0.5 high | never: 0.35 of skin left (the AFTER line covers this) | none |

**Why it matters.** The README and the 4B ORDER text state the free point as a fact ("4.7 before the bit steps off").
The README's Z0-low checks (rapids, plunges, the shank, the level 1 rows) never look at where the leaf comes free. The bit cuts nothing on those laps. But a
41 x 16 x 3.6 part held only by about 495 mm2 of tape, with a single-flute bit at 12000 rpm rubbing its edge for up to
three laps, can be dragged, marked, or pulled off the tape. The first review's finding 6 was this same risk, at 44 mm.

**Fix, Kai's choice:**
- Run the six freeing laps 0.03 to 0.05 outside the finished size, as file 3 did for the cap at 0.15. This leaves a
  0.05 lip on the bottom 1.15 of the leaf's edge to file off. In exchange, the bit never touches the free leaf, whatever
  Z0 or the thickness is.
- Or keep the laps and change the text to say: "comes free in the flat lap only if Z0 and the thickness are exact; each
  0.1 of Z0 low or plate thin adds up to a lap round the free leaf". The header could also tell Kai to watch the last
  laps and stop if the leaf moves.

### 2. Minor: on a 102.5 plate with the zero at its tolerance, level 1's first row is 1.61 times the preset

**Where.** All-in-one line 83 (4A line 82), `G1 X45.4875 Y104.1245`, level 1's first row.

**What happens.** The bit's front edge is at Y102.537, so it clears a 102.5 plate by only 0.037. Stack three
tolerances: the plate at the 102.5 limit the header claims, Y0 set 0.5 forward, and Z0 0.5 low. The first row then
takes about 0.46 by 2.175: 0.98 mm2 on the 0.05 grid. That is 1.61 times the 0.61 preset, for 48 mm at F690 on a tape-only plate.
- Run: `w_all_py1025ym.json`, plate 102.5 with offset 0,-0.5,-0.5. `engage.py` flags it as "row over 1.5x" at line 83.
- Y0 forward alone on a 102.5 plate gives 0.755 mm2 (1.24 times) on the first row of each level: lines 83, 247, 411
  and 575.
- Z0 0.5 low alone on a 102.5 plate gives 0.762 (1.25 times), on the second row, line 85.

The README's checks ran the 102.5 plate and the zero offsets separately, never together.

**Fix.** Start the rows one step further back, at Y104.4875 or past it. Then the first row clears 102.5 + 0.5. It costs
one air row a level, about 4 s each.

### 3. Note: T3's shank is 0.04 above the faced floor, not 0.10 clear

**What the README says.** "T3's shank stays 0.113 clear (0.093 on the 0.05 grid)". My radial check agrees: 0.100 on the
0.025 grid and 0.1009 on the 0.05 grid, at line 1316, the 1.70 pass. That is metal standing above the cone top.

**What the 3D clearance shows.** The tightest place is the 1.50 pass, lines 1270-1272 (and the same pass at the other
two holes):
- the tip is at Z-8.1975, so the cone top and the shank's bottom are at Z-6.66;
- that is 0.040 over the faced floor (Z-6.70), with the shank 0.004 to 0.025 out over the floor beyond the rim;
- at the 1.70 pass the 3D clearance is 0.071 (`x_shank_c025.json`, "T3_shank_3d_by_tip_z").

**Effect.** Nothing touches. If T3's measured length put its tip more than 0.04 deeper than T1's floor, the cone's top
corner would scuff a ring just outside the 6.8 rim. That is a mark, not a crash.

**Fix.** None needed. Say 0.04 in the README.

### 4. Note: with Z0 high or the plate thicker, the flat lap's step down goes straight into metal

**Where.** Line 1819 (4B 470), `G1 Z-10.45 F200` at X1 Y81.4125.

**What happens.** It is safe only because the metal ends at Z-10.30.
- With Z0 0.5 high: a pure-Z feed 0.15 down into the skin over most of the bit's face, 1.04 mm3. The flat lap then runs 0.346
  deep at lines 1820-1823. That is the left and back strips, only 1.0 wide, so 0.34 mm2. Across the full width
  (lines 1824-1827) it is 0.245 deep, 0.76 mm2, which is 1.2 times. The leaf is not freed; the AFTER line covers that.
- With the plate 10.33 thick: 0.03 down, 0.21 mm3, at the same line.

**Fix.** Small, so optional: enter the flat lap along the ramp (from -10.30 to -10.45 over the first few mm) instead of
stepping straight down.

### 5. Note: the header lines are the longest of any program here

**What I found.**
- The all-in-one's line 8 is 750 characters, line 6 is 718 and line 13 is 605. 4A and 4A2 reach 638, 4B 718.
- Every line over 128 characters is a pure comment. The longest code line is 41 characters.
- The longest line in any program in `~/Library/Application Support/MakeraStudio/GCodes/` (programs that went to the
  machine) is 467. Files 1-3 reach 283, 356 and 369.

**Why it is probably fine.** If the firmware is Smoothieware's file player, it discards whole any line over 128
characters, and nothing is lost.

**The risk.** If the firmware instead read a long line in chunks, the rest of line 8 would be read as code. Line 8
contains `Z-10.30`, `Z-10.45` and `X...` words. This could not be tested here.

**Fix, free.** Wrap the header into comment lines of 250 characters or less.

### 6. Note: the sleeve test does not say to take a tight sleeve out

**Where.** Header line 9, and the README's "sleeve test".

**What it says.** It tells Kai to push the brass sleeve into the bore at the tool-change stop and, if it is tight, to
run 4A2.

**The gap.** It never says to pull the sleeve out first. A sleeve left in the bore sits in 4A2's path. 4A2's helix
(r 0.4825, out to r 2.07) would mill straight into its 0.45 wall. In the all-in-one, a free-turning sleeve left in is
harmless: 4B's bit edge stays 4.9 or more from the bore wall.

**Fix.** Add "take the sleeve out before 4A2".

### 7. Nit: one spindle speed change happens at the wall

**Where.** Line 968 (4A 967), `S10000 M3`.

**What happens.** It is issued while the bit sits against the window's roughed wall at Z-10.45, at the end of line
966. The bit dwells there while the spindle slows. It is harmless, since the next move (line 969) goes inward. Lines
975 and 1722 make the same change in the air.

## Checked and found right

- **Comments and format:**
  - every comment is one plain `(...)` at the end of its line, and no line carries code with a comment;
  - no semicolons, no characters outside ASCII, no tabs or CRs, no unknown words;
  - the trailing space after `T1M6 ` is harmless.
  - Files 1-3 have semicolons inside their comments, after the `(`: harmless, and they ran.
- **Feeds:**
  - F at most 1200 (4A2: 600);
  - the Z part of every feed at most 600, on the pure-Z F600 peck moves; 4B's at most 200;
  - no arc's end radius differs from its start by over 0.002;
  - no feed with the spindle off.
- **Tool changes:**
  - after every M6 (all-in-one lines 21, 1230 and 1369; 4A 20 and 1229; 4A2 18; 4B 20), the only move before the
    first XY move is `G0 Z20`;
  - the first XY move is at Z20;
  - nothing goes below Z15 before an XY move.
- **Rapids:**
  - every G0 ends at Z1 or higher, and every G0 down ends at exactly Z1 (17 in the all-in-one), so the first move into
    the work is always a feed;
  - 24 rapids judged (25 in the split files), 27 straight lifts (29);
  - the least clearance is 2.0 nominal (line 700, at Z2 over the uncut face). The least under any offset is 0.625:
    line 32, `G0 Z1` with X +0.5 and Z0 0.5 low, beside the left edge;
  - none is under 0.3 in any variant;
  - no lift has metal over the bit, and no rapid removes metal.
- **Plunges:** 139 pure-Z feeds down in the all-in-one. None takes over 0.05 mm3 of metal in any variant, except
  finding 4.
- **Load, nominal (0.05 / 0.025 grid):**

  | Cut | mm2 per mm | Against preset |
  |---|---|---|
  | facing rows | 0.671 / 0.629 | 1.10 / 1.03 times |
  | F500 slots, window circles, channel, freeing | 0.664 / 0.659 | 1.05 times |
  | T3 | 0.267 | at most 0.10 a piece |
  | holes' r 0.1125 helices | 1.29 | the 0.1-a-turn preset itself |
  | finishing laps (window) | 0.753 | |
  | entry arcs | 0.68 | |

  - At F500 the deepest column any piece cuts is 0.200.
  - The window lap's expected load is 0.15 x 3.6 x 6.125 / 4.6125 = 0.717.
  - With Z0 0.5 low the level 1 rows are 0.872 (1.43 times). No other cut grows.
  - The only case over 1.5 times is finding 2.
- **T3's shank:** never touches (finding 3 gives the numbers). It is the same under every offset.
- **The leaf:**
  - it stays joined through 4A, 4A2, the channel and laps 1-5, and comes free at line 1827;
  - its body is 494.7 mm2, 3.60 thick, faced flat at Z-6.700 with the underside at -10.300;
  - the bore is 4.10, the window 12.40, the holes 3.40;
  - the countersinks follow the 45 degree profile to within 0.001 from r 2.0 to 3.45, with the known 0.1 lip at the
    bottom;
  - no metal is left in the 0.1 band outside the outline.
- **Loose pieces:** none but the leaf on the nominal run, apart from grid dust under 0.001 thick. With X +0.5, and with
  X -0.5, Y -0.5 and Z0 0.5 low together, one or two ledge specks of 0.0025-0.005 mm2 x 0.1 come loose at level 4
  (lines 564 and 552, X44.3-44.7 Y78.3).
- **Touch-off spots:**
  - X55 Y91 and X70 Y91 are never cut by file 4 under any offset;
  - at the end both are uncut on both faces for 3 round;
  - the nearest cut is 7.94 and 8.19 (7.48 for X55 with X +0.5), and the nearest edge is 9.0.
- **The split files:**
  - 4A, 4A2 and 4B in order give the same results as the all-in-one, and so does 4A then 4B;
  - the all-in-one's code lines are 4A's then 4B's, less 4A's `G28 M30` and 4B's preamble.
- **Plate size:** length 99.5, 100 or 102.5 and width 101.7 or 102.0 change nothing nominal. On 102.5 the slot's back
  step-downs stay 0.35 or more off the plate even with Y0 0.5 forward.
- **The L bracket** (the skill's `fixture_check.py`, read-only):
  - with the plate in the bracket's corner, 5 bracket issues;
  - with the bracket 4.1 or 4.6 off, none;
  - 4A2 is clear either way.
  - This matches the header's "4.6".

## What I could not check

- The plate's real state, the tape, and chips: the replay is files 1-3 as posted.
- Whether the Carvera firmware discards or splits long lines (finding 5).
- Whether G0 Z20 after M6 is a move down from the park, G53 Z-20. The skill's rule (nothing below Z15 before XY) is
  what was checked.
- Whether the bit grabs a free leaf it is only tangent to: finding 1 measures the travel, not the force.

## To reproduce

From the scratchpad folder above, with `~/.local/share/crown-cad/bin/python -I`:
- `build_state.py --cell 0.05 --out state_c05_py100.npz` builds the plate state. It takes about 10 s. It has `--py`,
  `--w`, `--t` and `--file2 noeng` for the other plates, and `--cell 0.025`.
- `replay.py --state state_c05_py100.npz --progs ALL --off=0,0,-0.5 --out w_all_zlow.json --save-pieces` replays one
  case. `--progs` is `ALL`, `SPLIT` or `SPLIT_NO_A2`. Write a negative offset as `--off=`.
- `engage.py w_all_zlow_pieces.npz` gives the loads.
- `rules.py` runs the line rules into `rules.json`.
- `summ.py w` prints the table of every case.
- `run_variants2.sh` reruns them all, in about 6 min.
