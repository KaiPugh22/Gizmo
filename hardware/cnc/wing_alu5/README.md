# Wing parts in 5 mm 6061 (2026-12-11)

These are the programs for the wing parts that were moved to 5 mm aluminium last night:
- both **front caps**;
- both **leaves**;
- both **cassette clamps**.

The spec is the wing CAM brief, sections 4, 5 and 6 and its tool note (`hardware/cad/wings/docs/cam-brief-2026-12-11.md`). Kai's dictated list and how each line was read are in `hardware/cad/master/docs/kai-dictated-2026-12-11.md`.

Every part is read fresh from `hardware/cad/wings/step/` on each build: `cap`, `leaf_alu`, `cassette_clamp` and their `left/*_L` mirrors. The cap engraving is read from `hardware/cad/wings/engraving/cap_front.json`.

**Nothing here has run on the machine.** Every file was simulated from the posted G-code and checked against the STEP. The simulation is a 0.05 mm height map. The results are in `check_<job>.json`, and `sheet_<job>.png` shows each blank, the parts, the zero and the clamp bands.

```
~/.local/share/crown-cad/bin/python -I alu5_nc.py                          # every job, smallest blanks, 5.00 thick
~/.local/share/crown-cad/bin/python -I alu5_nc.py cap_R --stock W L T      # one job, the blank as measured
```

- `alu5_nc.py`: the jobs, headers, checks and pictures.
- `alu5_lib.py`: the part reader, the operations, the simulator and the zero-offset audit. It reuses block1's travel check and the eye back plate's G writer, as `wing_mount/mount_nc.py` does. It doesn't import `wings.py`.
- `superseded/first-build/`: the first build, before the review below. `superseded/stale_2b_strokes_only/`: two 2b files from a mid-way rebuild that had the new fan's rays but not its star. Don't run either.

## The jobs

All jobs use 6061 plate, 5 mm. The long side runs along Y. Clamps go only in the front and back 5 mm.

| Job | Blank, smallest (X × Y) | Files, in order | Tools | Time (estimator, cutting) |
|---|---|---|---|---|
| `cap_R` | 46.7 × 83.8 | `1_UNDERSIDE_UP` → turn → `2a` chamfer → `2b` fan engraving (optional) → `2c` outline | T1 / T3, T2, T1 | 23.4 / 1.7 + 2.3 + 23.2 min, plus 4 tool changes |
| `cap_L` | 46.7 × 83.8 | the same, mirrored | same | 23.8 / 1.7 + 2.3 + 23.2 min |
| `leaves` | 57.2 × 67.2 | `A` → try the sleeves → (`A2` only if tight) → `B` | T1, T3 / T1 | 20.4 (+1.2) + 24.0 min, plus 3 tool changes |
| `clamps` | 43.7 × 50.2 | `ONE_FILE` | T1, T3, T1 | 21.0 min, plus 3 tool changes |
| `leaves_clamps` | 99.7 × 67.2 | `A` → sleeves → (`A2`) → `B`; all four parts, two facing zones | T1, T3 / T1 | 35.4 (+1.2) + 36.4 min, plus 3 tool changes |

- **The default grouping** is one blank per cap, one for both leaves and one for both clamps. Those are the smallest pieces to find among 5 mm offcuts. If one 100 × 67 piece is to hand, `leaves_clamps` does the leaves and clamps in one setup instead.
- **Time:** the estimator caps every move at 1200 mm/min and Z at 600. The Carvera's own figure runs longer. Each header carries its file's number. The times roughly doubled after the review, because the T1 pockets and channels now go 0.2 a level (see "Feeds").

## Clamps from 3 mm sheet (2026-12-13)

Kai, 2026-12-13: "Can you plan the clamps to be cut out from 3mm aluminium ... I've got some like offcuts from 3mm that
we can use." So the clamps have a second route: cut from 3 mm 6061 sheet as it comes, **not faced**. The sheet's own
top is the clamp's top. The 5 mm `clamps` job is unchanged.

| Job | Blank, smallest (X × Y) | File | Tools | Time (estimator, cutting) |
|---|---|---|---|---|
| `clamps_3mm` | 43.7 × 50.2 | `nc/clamps_3mm/clamps_3mm_ONE_FILE_holes_csk_outlines_T1_T3_T1.cnc` | T1, T3, T1 | 14.0 min, plus 3 tool changes |
| `clamp_3mm_one` | 22.4 × 50.2 | `nc/clamp_3mm_one/clamp_3mm_one_ONE_FILE_holes_csk_outlines_T1_T3_T1.cnc` | T1, T3, T1 | 7.0 min, plus 3 tool changes |

```
~/.local/share/crown-cad/bin/python -I alu5_nc.py clamps_3mm --stock W L T       # the offcut as measured
~/.local/share/crown-cad/bin/python -I alu5_nc.py clamp_3mm_one --stock W L T    # one clamp, a smaller offcut
```

- **The right and left clamps are the same part:** the left is the right turned 180°, so `clamp_3mm_one` twice, on
  two offcuts, does the same as `clamps_3mm`. The holes are 3.0 from each end but **not centred across the width**:
  3.0 from one long edge, 6.25 from the other.
- **Which way round it goes:** countersinks up, and the **wide (6.25) side outboard**, away from the blades and the
  rear post, so the clamp sits square over the cassette spacer below it. Turned the other way it still goes on the two
  bolts, but it lands about 2.8 into the rear post's spacer and stops the cam plates sliding. Mark the wide side with
  a pen after deburring.
- **Thickness:** anything from 2.85 to 3.25 is accepted (`SHEET_T`). Measure it and rebuild with `--stock` if it is
  more than 0.03 off 3.00: the through depth is set from it. A thicker or thinner clamp only moves the stack bolts'
  tips by the difference, against the 1.0 ground off them.
- **Order:** T1 bores the 3.4 holes (pecked helices, as the 5 mm job), T3 countersinks them, then T1 cuts the outlines
  (a 4.4 channel to 1.0 over the bed, then the freeing laps 0.2 a step). Holding, clamp bands and lubricant as above.
- **Z0 matters more here.** With nothing faced, the countersinks are cut from the raw top, so a Z0 touched off low cuts
  them that much deeper. The hole entries start 0.7 over the top (0.2 on the faced jobs), so a 0.5 low zero still
  enters in air. The zero-offset audit's one remaining item at Z −0.5 is T3's shank touching the deepened rim by
  0.006; it is listed under `accepted` in the check JSON, and anything over 0.05 would still fail the build. Touch Z0
  off on the sheet with paper.
- **Checks:** `check_clamps_3mm.json`, `check_clamp_3mm_one.json`, picture `sheet_clamps_3mm.png`. Not run on the
  machine. The code before this change is in `superseded/before_3mm_clamps_2026-12-13/`.

### Status (2026-12-13, after the review): `clamp_3mm_one` is cleared to run, for the LEFT clamp

Only the left clamp is needed (the right was cut in 5 mm on 2026-12-11). Run
`nc/clamp_3mm_one/clamp_3mm_one_ONE_FILE_holes_csk_outlines_T1_T3_T1.cnc`. Its header now says `CLAMP L OR R`: it is
one part for either side, and every build checks that the left STEP is the right one turned 180° flat (rastered at
0.05: no cell differs, the tops within 0.002; `left_is_right_turned_180` in the check JSON). `clamps_3mm` (both) is
fixed the same way but isn't needed.

**The setup, in order:**
1. **Stock:** 3 mm 6061 offcut, at least **22.4 (X) × 50.2 (Y)**, the long side along Y. Measure its thickness. If it
   is more than 0.03 off 3.00, or the offcut is bigger, rebuild:
   `alu5_nc.py clamp_3mm_one --stock W L T` (2.85 to 3.25 accepted).
2. **Holding:** X-Fasten tape under the whole offcut on a flat sacrificial board. Clamps only in the front and back
   5 mm (Y 0–5 and Y 45.2–50.2), no taller than 14 over the sheet. Every cut stays 3.0 off them.
3. **XY0:** the offcut's front-left corner. **Z0:** its raw top, touched off with paper. Either face can be up.
4. **Tools:** T1 (Makera single-flute O-flute 3.175, aluminium) bores the two 3.4 holes, T3 (90° chamfer 3.175)
   countersinks them, T1 again cuts the outline and frees the clamp. Three tool changes, all called by the file. Don't
   re-zero XY at a change.
5. **Lubricant** brushed on before each tool and again halfway. Air blast on (the file sends M7).
6. **Time:** about 7 min of cutting plus 3 tool changes, about 10 min by the estimator. The Carvera's own figure runs
   longer.
7. **After:** lift it off the tape, deburr every edge and the hole mouths, file the knife edges where the countersinks
   meet the long edge. Mark the **wide side**: the holes sit 3.0 from one long edge and 6.25 from the other. As it
   lies on the tape, the wide side is the **left** one, towards X0. Mark it with a pen before lifting the clamp off.
8. **Fitting the left clamp:** countersinks up, the **wide (6.25) side outboard**, away from the blades and the rear
   post, so it sits square over the cassette spacer. It goes on as cut. The left is the right turned flat, not
   flipped, so the countersinks never end up underneath.

### The review (2026-12-13) and what changed

| Finding | Real? | What was done |
|---|---|---|
| After each M6 a bare `G0 Z20` came before the first XY rapid (3 times a file). Kai's rule: the first XY rapid carries Z | yes | `alu5_lib.G` holds Z20 back and writes it on the first XY rapid: `G0 X.. Y.. Z20`, then `G0 Z1`. A feed or a Z-only move straight after M6 raises. `finish()` runs `check_m6_rule` on every posted file. The shared writer `eye_backplate_alu/backplate_alu_nc.py` still writes the bare Z20 for the jobs that use it (straps, blades, the back plate). It was left alone. |
| `;` in the header comments | yes | rewritten as `.` or `,`, joins as ` / `. `header()` and `G.comment()` assert no `;`, and `finish()` runs `check_comments` (one plain `(...)` at the line end) |
| The one-clamp file is labelled RIGHT | yes, a label | called `clamp L or R`, with a PARTS note that it serves for either side, and the L-against-R check above |
| The peck comment says 1.0 over the face, the moves go to 1.5 | yes, text | the comment now gives the real lift: 1.5 over the face on the 3 mm sheet (the entry starts 0.7 over), 1.0 on the faced jobs |
| The countersink size assumes T3's 0.1 tip | no change | the 0.1 tip is the Makera chamfer bit's, as in the tool library. A sharp tip would leave the seat 0.05 high, which doesn't matter for an M3 countersunk head |
| With Z0 0.5 low, T3's shank grazes the rim, and the countersinks go 0.5 deeper | accepted, as above | unchanged: touch Z0 off with paper |

The moves are unchanged. Folding the old `G0 Z20` into the next XY rapid gives exactly the new files' moves, line for
line, on both 3 mm files. The checks were re-run on the rebuilt files: overcut, material left, through, rapids,
clamp bands, reach, and the zero-offset audit (the same results as before). An independent rule check found no `;`,
no bad comment, no Z move after an M6 before the XY rapid, F ≤ 1200, Z rate ≤ 600, S ≤ 12000, every rapid ending
1.0 or more over the raw top, and every XY rapid at Z2 or higher. The code and files before this are in
`superseded/before_3mm_review_fix_2026-12-13/`.

**The other jobs here** (`cap_R`, `cap_L`, `leaves`, `clamps`, `leaves_clamps`) use the same fixed writer, but their
posted files were **not rebuilt** and still have the bare `G0 Z20` after each M6 and `;` in their headers. A rebuild
in scratch (2026-12-13) changed only those lines and the header text. Every move was otherwise identical, with no
problems. Rebuild them before they run: `alu5_nc.py cap_R` and so on. Then re-run `cap_one_file_per_side.py` (its own
header lines hold `;` too).

## What Kai measures first

1. **Plate thickness, every job.** The leaf and clamp tops are faced to 3.6 and 3.0 above the bed, so their facing depth is T − 3.6 and T − 3.0. Rebuild with `--stock W L T` if T is more than 0.03 off 5.00.
2. **For the caps: nothing critical in X.** Both setups zero on the same side face, so the width doesn't enter the turn. Any width of 45.2 (the built 46.7 less 1.5) or more works as built. Check the X0 face is straight and square to the front edge.
3. **The blank's Y length**, if it is longer than the default. Extra length only moves the parts to the middle.

## Zero and holding

- **Z0** is the plate's raw top. It survives in the clamp bands, so it can be found again after a stop. For the cap's setup 2, Z0 is the top as it then lies (the cap's top face).
- **XY0** is the blank's front-left corner, except in the cap's setup 2 (front-right; see "The turn").
- **Holding:** X-Fasten tape under the whole blank on a flat board, plus clamps in the front and back 5 mm. The clamps must stand no taller than 14 over the plate. Every cut stays 3.0 off the clamp bands.
- **Leaves and clamps:** the facing bit plunges with its edge 0.85 clear of the face it starts from, and reaches up to 4.1 past the left and right faces at the faced depth. Nothing may stand there higher than the faced floor.
- **Caps:** every cut stays 2.0 inside the side faces.

## The cap: two setups, and the turn

**Setup 1, the underside up** (the top face on the tape). All with T1:
1. Each square nut pocket (6.5 × 6.5 × 1.9, R 1.65), then its blind 3.4 hole, 2.99 deep from that face as drawn.
2. The lightening pocket, 2.0 deep.

Nothing goes through. Before starting, mark the face that is up "U" and **the left side face "X0"**.

**The turn: like a page about the long side.**
- The left and right faces swap; **the front edge stays at the front**. The face marked X0 is now on the right.
- **Zero again on that same face: XY0 is the front-RIGHT corner as the blank now lies.** Find it the same way as in setup 1 (the camera on the same kind of corner, or the face against the same straight reference). Every X in setup 2 is negative.
- Setup 1 placed each feature at a distance from the X0 face; setup 2 places the outline at the same distance from it. The width of the blank never comes into it.

**What decides how well the outline lands on the pockets:**
- **In X and in Y:** only the two zero-findings, one per setup. The X0 face is the reference both times in X, and the front edge both times in Y.
- **Rotation:** if the blank isn't squared the same way twice, the error grows along its length. Keep the front edge square to X both times.
- *Before the review* setup 2 zeroed on the opposite face and placed every cut at W − X. Then a blank wider or narrower than built shifted the outline against the pockets by the whole difference, and only a caliper reading and a rebuild stopped it. That is why the zero moved.

**What it tolerates:**
- The nearest underside feature to the outline is the lightening pocket's rim, 3.0 from the edge (2.98 in the simulation).
- **Strength:** an error up to 1.0 still leaves a 2.0 rim.
- **Looks:** keep it under about 0.3. The cap's edge then sits within 0.3 of where it should over the block.
- The engraving and the chamfer are cut in setup 2 with the outline, so they never move against it.

**Setup 2, the top up:**
- `2a`: T3 cuts the 1.0 × 45° chamfer round the outline before the outline exists: ramped laps 0.2 a step to a 1.0 tip, the tip 0.05 outside the outline, then a flat lap. The outer half of the V falls in the channel that 2c cuts. *Before the review* the tip went 1.3 deep, 0.35 outside. With the zero touched 0.5 low that put the tip at 1.8, past T3's 1.54 cone, and the shank rubbed. At 1.0 a zero 0.5 low takes it to 1.5, still on the cone.
- `2b`, optional: T2 cuts the fan engraving (below).
- `2c`: T1 cuts the outline channel, finishes the wall, then the freeing laps.

## The cap's engraving: the fan (Kai's pick, 2026-12-11)

- The wing session redrew the front cap's engraving after the first build: Kai turned the feather down and picked option B, *"i like b"*. The brief and `engraving/cap_front.json` now hold it: a four-point star on the pivot, filled 0.45, and nine tapered rays from it, 0.55 deep at the star running out to 0.08. The picture is `hardware/cad/wings/docs/engraving-caps.png` (front cap panel) and `engraving/cap_front.png`.
- `2b` reads `fills` and `strokes`. The star is cut first: 0.2 a level, rows 0.25 apart (under the 0.3 tip, so the floor is flat), then once round the polygon. Following the depth maps' convention, the tool's centre covers the polygon. Then each ray is cut depth first, 0.2 a level. The left cap's engraving is the right one mirrored, as the cap is.
- **Checked against the json:** an exact T2 swept over the json's rays and star, compared with the posted file on the same grid. They match to within one cell (a V flank falls 0.19 a cell), and the mean depth error is 0.0007.
- **The skin it leaves:** 2.45 over the lightening pocket, so the brief's "at least 2.4" holds. Over the blind holes, see "For the wing session".

## Leaves and clamps: one setup, faced

- **The order:**
  - T1 faces;
  - T1 cuts the 4.1 sleeve bore (pecked helix, then a spring pass), the 12.4 window (cleared as a pocket, no slug) and the 3.4 holes (pecked helix);
  - T3 cuts the countersinks;
  - T1 cuts the outlines, last.
- **The leaves' outlines are a separate file (B)** so the sleeve can be tried while every part is still solid with the blank. If a 4 × 0.45 brass sleeve doesn't turn freely, run `A2` on the same zero. It opens each bore to 4.14 (simulated: 4.137, nothing else cut). Then try the sleeve again, then run B. `--bore` rebuilds for any other size.
- **Facing:** rows along Y at the library's T1 aluminium adaptive, F690 at 12000 rpm, one level per zone. Depth × step is held at the preset's 1.9 × 0.32:
  - the leaves: 1.4 deep, rows 0.434 apart;
  - the clamps: 2.0 deep, rows 0.304 apart;
  - `leaves_clamps`: the whole width at 1.4 / 0.434, then the clamp zone 0.6 more at 0.5 apart, from the right face to a wall in the middle of the 2.85 web between the groups.
  - Each zone starts from an open side face. The plunge is 0.85 clear of the face, so a zero 0.5 off still plunges in air. The first row takes one step of metal, and each row after takes one step from the one before. The last row's edge runs at least 0.8 past the far face, so a zero 0.5 off leaves no fin. *Before the review* these were 0.3 and 0.08.
- **How a 9 × 24 clamp (or a leaf) stays put until its last cut:**
  - The outline is a 4.4 wide channel, cut 0.2 a lap down to **1.0 above the bed**. The wall is finished while that 1.0 skin still joins the part to the frame all round. Up to then the tape holds nothing but the blank.
  - Then the freeing laps go round all the parts at the finished size, **0.2 a step: Z −4.2, −4.4, −4.6, −4.8**. During the −4.8 lap each part hangs on a 0.2 skin all round.
  - **The last lap, to Z −5.15, takes the last 0.2 of metal and 0.15 of tape.** A flat lap at that depth follows, cutting only the ramp's wedge.
  - The freeing laps run exactly on the finished wall, so they press on nothing sideways. Each is a 0.2-deep slot with the 4.4 channel above for its chips.
  - Only when the last lap closes is the part on the tape alone, with its whole underside stuck down: about 200 mm² for a clamp, 490 for a leaf.
  - *Before the review* the laps stepped 0.23 (the README said 0.25), and the last one took 0.08 of metal.

## Holes: pecked helices

- Every 3.4 hole is bored on a helix of r 0.1125, 0.1 a turn at F300. That orbit is so small (0.11 of clearance a side for the 3.175 bit) that it is nearly a plunge, with nowhere for the chips to go. So it is **pecked**: after every 0.5 of depth the bit goes back to the centre, lifts at F600 to 1.0 over the face it started from (the air blast clears the hole), comes back down at F600 to 0.1 over the last depth, then F200 to it, and carries on. The 4.1 sleeve bores and the cap's short blind holes are pecked the same way.
- *Before the review* each hole was one continuous descent: about 34 turns (clamps) and 38 (leaves) with no lift.
- A straight plunge with the 3.175 bit would make a 3.2 hole, and the STEP has 3.4, so the brief's "peck plunges" are read as pecked helices.

## Countersinks deeper than T3's cone (the leaf)

T3's cutting cone is only 1.54 long, with a plain 3.175 shank above it. The leaf's countersinks are 6.8 at the face on 3.4 holes, so they are 1.7 deep.

- **The upper part:** circles stepped 0.2 cut the countersink to the drawn cone down to a 1.5 tip.
- **The bottom ring:** one last circle at a 1.7 tip runs 0.10 inside the cone. That keeps the shank's corner 0.10 clear of the metal (0.093 measured at the 0.05 grid).
- **The cost:** a ring 0.10 thick where the countersink meets the hole (0.107 measured). A screw head sits at most 0.1 proud. This is accepted. Every leaf header's AFTER line says so: if it matters, open the countersinks by hand with a 90° countersink. A longer chamfer bit would cut them in full. `CSK_EPS` sets the margin.

The clamps' countersinks (6.3, 1.45 deep) fit inside the cone and are cut exactly.

## Feeds

| Bit | Work | rpm | Feed | Depth / step | Source |
|---|---|---|---|---|---|
| T1 | facing | 12000 | 690 | one level ≤ 2.0, depth × step = 0.61 | library aluminium adaptive |
| T1 | pockets, channels | 12000 | 500 | **0.2 a level**, rows and circles 1.2 apart | library aluminium slot (0.2, F500) |
| T1 | holes, bores | 12000 | 300 | 0.1 a turn, helix, pecked every 0.5 | blades, mount (the blades' 4.1 pivot bores, cut) |
| T1 | finishing laps | 10000 | 1200 | 0.15 on the wall, full depth | Kai, "finish fast" (2026-12-04) |
| T1 | freeing | 12000 | 500 | 0.2 a step | library aluminium slot |
| T3 | countersinks, chamfer | 12000 | 600 | 0.2 a step | library aluminium chamfer |
| T2 | engraving | 12000 | 500, plunge 200 | 0.2 a level; fills 0.25 apart | library aluminium engrave |

- The first build cut pockets and channels 0.5 a level at F500, as the 2.0 mm blades were cut. The standing rule is the skill's aluminium numbers, and Kai can't be asked tonight, so they now go 0.2 a level, the library's slot preset. That roughly doubles the T1 time. If he is happy with the blades' 0.5 in 5 mm plate, set `LEVEL = 0.5` in `alu5_lib.py` and rebuild. The times go back to about 10 + 11 min a cap, 15 for the clamps.
- Lubricant is brushed on, and the air blast is on (M7). Every header says so.
- **Entries:** every entry through the raw top starts 0.5 over it (`Z_RAMP0`), so a zero touched 0.5 low still plunges nothing. Entries over a floor the same program has already cut start 0.2 over it, since the zero moves that floor with them. *Before the review* the cap's pocket helices, the 2a chamfer and the 2c channel started 0.2 over.

## Readings of the brief (Kai said not to ask)

- **The clamps' "two Ø3.4 peck plunges"** are pecked helices (see "Holes").
- **The cap's blind holes** go 2.99 deep, as the STEP has them (the brief says 3.0).
- **"Engraving: a separate last pass"** is read as the last carving pass, in its own file (`2b`) that can be skipped. It still comes before the outline (`2c`): an engraving after the outline lets the part push down (Kai, 2026-12-04).
- **"Register the flip off the stock's edges"** is read as: the same side face (X0) and the same front edge, both setups.
- **The left cap's engraving** is the right one mirrored, as the cap is.
- **Pockets are rows plus a wall contour each level,** not adaptive.
- **The lightening pocket's drawn corners** are tighter than T1's R 1.59, and there is a 0.6 gap between the island boss and the top wall that T1 can't enter. Together they leave 15 mm² of floor uncut, 30 mm³, 0.08 g per cap. The pocket was meant to lighten the cap, so that is left.

## For the wing session

- **The fan sits over the cap's blind holes.** The star on the pivot is centred on the pivot column's blind 3.4 hole and is filled 0.45. That leaves **1.56 of metal over that hole**: the cap is 5.0 and the hole 2.99 deep, which leaves 2.01 before the engraving. One ray crosses the second column's hole, 0.285 deep there, which leaves **1.725**. The json's "nearest_cut_to_hole_mm 10.27" only counts holes seen on the top face, so it misses these blind holes.
- The brief only asks for 2.4 over the pocket, and that holds (2.45). 1.56 of 6061 over a screw-tip clearance hole is still sound, so the programs follow the json. If 2.0 over the holes is wanted, the star has to be shallower or move off the column. That is a design change, Kai's to make.
- The lightening pocket's 0.6 gap at the boss (above) could be closed by merging the boss into the wall, or opened to 3.4 or more.

## Checks (what each `check_<job>.json` holds)

The check reads the posted files, sweeps each bit into the height map and compares the result with a rasterised copy of the STEP:
- T1 flat; T3 and T2 as cones.
- The cap's setup 1 is turned into setup 2's frame (X → W − X), and setup 2's negative X are moved back by W.

It reports:
- **Overcut:** 0 on every job.
- **Material left:** both against what a flat 3.175 could reach and against the design itself. Nothing reachable is left. The countersink ring and the pocket corners are listed separately.
- **Through:** every outline cut through all round; every bore, window and hole through. The cap's blind holes reach 2.99.
- **Rapids:** no XY rapid under Z2, none ending under Z1.
- **Zero-offset audit (new, simulated):** each job's files are replayed in order on a flat blank with the zero off by ±0.5 in X, ±0.5 in Y, −0.5 in Z (touched off low), and the four corner combinations with Z −0.5. The audit reports any rapid that reaches metal, measured against the uncut blank. It also reports any straight Z feed that enters more than 0.1 of metal, measured against what is cut by then, and the T3 shank clearance. Result:
  - every job: no rapid reaches metal, no T1 or T3 feed plunge, and the T3 shank stays clear;
  - T2's plunges into the engraving are its normal entry, 0.2 a level, and are listed but not failed. With Z 0.5 low they become 0.7, and the whole engraving is 0.5 deeper.
  - On the first build the audit finds the facing plunge (2.0 of metal with the zero 0.5 right), so it does catch the fault the review named.
- **Travel:** every move inside the blank plus block1's margins, checked by `holes_nc.check_travel` before a file is written. Cuts stay off the clamp bands, and the caps' cuts stay inside the side faces.
- **Reach:**
  - T1 goes at most 5.15 down: a 12 mm flute, and the collet nut stays 14.8 over the plate.
  - T3's shank is tracked against the metal there at the time.
  - T2 goes at most 0.55 against its 5.4 cone.
- **The engraving:** its depth, its match to the json, the skin it leaves over the pocket and over each blind hole, and its distance to the outline (2.49) and the chamfer (1.49).
- **The turn:** the least distance from an underside feature to the outline.

## The review (2026-12-11) and what changed

| Finding | Real? | What was done |
|---|---|---|
| Cap turn registered off the opposite face, so the width error went straight into the outline | yes | setup 2 zeroes on the same face (front-right), X negative; headers, sheet and "The turn" rewritten |
| 3.4 helices one continuous descent, no peck | yes | pecked every 0.5, lift to 1.0 over the face (all helices) |
| Facing plunge 0.3 off the face; offset audit only argued | yes | plunge 0.85 clear; the audit is now simulated (above) and found two more raw-top entries at 0.2 (cap pockets, chamfer, channel), raised to 0.5, and the chamfer tip moved from 1.3 to 1.0 |
| Facing stops 0.08 past the far face; header said 1.9 | yes | runs at least 0.8 past; headers state the real reach |
| Feather leaves 1.75 over a blind hole | moot | the feather was replaced by the fan (Kai's pick); the fan leaves 1.56 and 1.725 over the holes, reported to the wing session |
| Freeing laps 0.23, text said 0.25 | yes | laps now 0.2 exactly, last 0.2 of metal + 0.15 of tape; text matches |
| Slots 0.5 deep vs the library's 0.2; facing header wrong | yes | 0.2 a level; facing header gives each zone's real depth and step |
| Leaf countersink lip 0.11 | yes, accepted | on every leaf header's AFTER line |
| 15 mm² of pocket floor uncut | yes, design | no change; for the wing session |

## Not done

- No program has run. The times are the estimator's.
- `feed_by_load.py` (block1) is for wood and wasn't run.
- The height map is 0.05 (the audit 0.1). Walls are judged to one cell, and the countersink overcut readings of 0.03 to 0.04 are that grid.
- The real brass sleeve fit can only be found on the machine; that is why file A2 exists.
- The engraving over the blind holes is left as the wing session drew it (see above).

## One file per side (2026-12-11, afternoon)

Kai: "Why are there so many setups? Why can't we just do a top and bottom?" and, of a second setup zeroed at the
front-right, "on setup 2 origins in wrong place". For each cap there is now one file per side, both zeroed at the
front-left:

| side | file in `nc/cap_L/` (and the same in `nc/cap_R/`) | tools |
|---|---|---|
| 1, underside up | `cap_L_1_UNDERSIDE_UP_nut_pockets_holes_lightening_T1.cnc` | T1 |
| turn like a page | | |
| 2, top up | `cap_L_2_TOP_UP_ALL_IN_ONE_ORIGIN_FRONT_LEFT.cnc` (or `..._no_engraving_...`) | T3, T2, T1 |

`cap_one_file_per_side.py` joins the reviewed 2a, 2b and 2c in order and adds the blank's width to every X; it checks
line by line that nothing else changes. With the zero at the front-left the blank's width now matters for the turn:
the files assume 46.7 across and run as they are from 46.2 to 47.2; otherwise `--width <measured>`. The single files
2a, 2b, 2c (front-right zero, X negative) stay for the record; don't mix them with the new one.

## Zero on the part (2026-12-13)

Kai asked for the second cassette clamp with XY0 on the clamp itself, not on the blank, so he can put it in any spare
patch of a 3 mm offcut. Cuts that run off the plate or into old cuts don't matter to him, as long as the part is on metal.
`shift_origin.py` copies `nc/clamp_3mm_one` with every X and Y moved by -9.875 -11.0, the clamp's corner in that
build. It changes only X and Y and swaps the header; nothing else is touched, and this was checked word for word.
Output: `nc/clamp_3mm_one_zero_on_part/`. The cuts reach 4.5 past the clamp on every side. The checks in
`check_clamp_3mm_one.json` still hold relative to the part. The checks against the blank edges and clamp bands no
longer apply: the header gives the clear zone instead.
