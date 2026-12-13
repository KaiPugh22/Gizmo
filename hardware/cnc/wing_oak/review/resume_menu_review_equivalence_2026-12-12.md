# Resume menu review: simulation equivalence and coverage (2026-12-12)

An independent review of what `resume_menu.py` built: `nc/blocks/resume/` (61 files) and `nc/servo_caps/resume/` (71
files). I looked at two things. Does each restart leave the same wood as the original? Does the menu cover every place
the job could have stopped? I changed nothing in `nc/`. My scripts are in `review/resume_equiv_2026-12-12/`. They use
their own G-code parser and their own height map, and no code from `resume_menu.py`, `resume_at.py` or
`eye_back_check`. I used block1's `nc_sim` only once, to sanity-check my simulator. Their results (JSON) are in
`results/` beside them. The 2.5 GB of height maps stay in scratch.

## Verdict

1. **One finding to fix before Kai runs anything (crash risk).** In 5 restart files, the touch-off spot on line 2 is
   inside the pocket that the file's own first stage cuts, and it is cut away early in the row's own range in INDEX.md.
   If the machine stopped after that point, the spot is a pocket floor 12.2 to 15.3 mm down. Zeroing there sets Z0 that
   much too low. Six more files have the spot partly cut within the range. See finding 1.
2. **Same wood, every file.** For all 132 restarts I replayed the original up to the restart line, then the restart with
   its Z shift undone. The result matches the whole original to 0.0000 mm in every cell, starting from the side's real
   state (the bottom files after the page, the outline with and without the engraving). The 4 differences seen from an
   uncut map come only from the original's own sideways link rapid at the restart line, through wood that is already
   cut (see "Results").
3. **No pass dropped.** The volume cut per stage section is the same in each restart as in the original from the restart
   line on. The worst difference is 4e-12 mm3, with the same section order in all 132. `resume_at` ran with
   `--keep-air`, so nothing was dropped as air.
4. **Coverage is complete.** Every ORDER stage that cuts wood has a restart at its start, and so does every tool load
   and every outline level. Between restarts, the most of a file re-run is 11.9% of its lines. The exception is the
   servo cap engraving, with two longer gaps (15.5% and 13.9%), while the README says there is one. Measured by run
   time, gaps reach 12 to 17% of a file, at most 8.4 min of cutting in air.
5. **INDEX.md is right.** The ranges are contiguous. Each row starts at its file's first line, or later with nothing
   cut in between (the FROM THE START rows). Every restart follows a lift in the original. `% lines` and `% bytes` match
   my own figures exactly, the md5s match the 8 programs in `nc/` today, and the bit column and the line-1 tool count
   match the M6s in every file.
6. **The 21.0-thick variant does not affect these restarts.** `nc/blocks/` holds the 21.5 build. The variant's programs
   are only in `superseded/nc_review_attempts/blocks_stock_21.0_variant/`, with other md5s and other line counts.

## Method

- **Simulator** (`esim.py`). For a flat end mill, it computes the exact swept volume of each move: the lowest
  tool-bottom height over each 0.1 mm cell the disc passes, solved in closed form with no sampling. For the V-bits (T2
  30 deg, T3 90 deg) it finds the exact minimum. Arcs are split into 0.05 mm chords. A 12 mm margin round the blank
  means moves outside the blank count too. Checked against block1's `nc_sim` on `blocks_TOP.cnc`, the median cell
  difference is 0 and the 99th percentile is 0.046 mm (the two grids put cell centres half a cell apart at walls).
- **Replay** (`replay.py`). Each original runs once, from the side's start, with a snapshot before line N-1 for every
  restart N (N from the file name, checked against line 1):
  - top: uncut;
  - page: uncut bottom (the top's through-cuts left out, which means more wood);
  - engraving: after the page;
  - outline: after page and engraving, and after the page only.

  Each restart is parsed with every Z word lowered by the depth on its line 2: 0.50 for the tops, 1.00 for the blocks
  bottom and 0.50 for the servo caps bottom. These equal the facing depths in the originals (`G1 Z-0.500` /
  `G1 Z-1.000`). It then runs from the snapshot. Compared:
  - *realistic*: the final map against the whole original from the same start (tolerance 0.05);
  - *strict*: from an uncut map, the envelope of prefix plus restart against the envelope of the whole original;
  - the cut volume per section;
  - every rapid's clearance over the wood left at that moment;
  - the touch-off disc (r 1.6 and 3.0 round line 2's X Y), at the restart and at later points.
- **Coverage** (`coverage.py`). Stages and M6s come from each original, and the cut volume per line from the replay.
  Gaps are measured in lines, bytes, run time (feeds as written; rapids at the Z1's 1200 XY / 600 Z) and volume. Every
  INDEX row is parsed and its figures recomputed.
- **Touch-off window** (`touch_window.py`). For each restart, finds the first line after the restart at which the
  original cuts the line-2 spot, and compares it with the row's range and the next row's.
- **Zero off** (`zero_off.py`). Each restart is run with X or Y off by 0.5, or Z 0.5 low, against the wood cut before
  the restart with the old zero.
- **Exact-line path**. `resume_menu.py <program> --line/--percent` was run 6 times, with `OAK_RESUME_OUT` and
  `OAK_RESUME_SCRATCH` set to scratch so nothing was written to `resume/`. Each output got the same equivalence check
  (`verify_one.py`).

## Results per program

| Job | Program | Lines | Restarts | Worst cell, realistic | Strict-only diffs | Worst section volume diff | Rapids touching wood, exact (same move in the original) | Largest gap, % of lines | Longest re-run |
|---|---|---|---|---|---|---|---|---|---|
| blocks | TOP | 6245 | 17 | 0.0000 | 0 | 5e-13 | 4 (4) | 9.7 | 2.2 min (12.6% of time) |
| blocks | BOTTOM_page | 64318 | 15 | 0.0000 | 0 | 4e-12 | 23 (23) | 11.9 | 8.4 min (12.0%) |
| blocks | BOTTOM_engrave | 798 | 10 | 0.0000 | 1 | 0 | 0 | 10.5 | 0.3 min (15.0%) |
| blocks | BOTTOM_outline | 19515 | 19 | 0.0000 | 3 | 5e-13 | 7 (7) | 9.8 | 4.3 min (17.4%) |
| servo_caps | TOP | 19691 | 25 | 0.0000 | 0 | 5e-13 | 6 (6) | 8.7 | 2.3 min (8.5%) |
| servo_caps | BOTTOM_page | 45053 | 19 | 0.0000 | 0 | 5e-13 | 8 (8) | 11.9 | 4.7 min (12.0%) |
| servo_caps | BOTTOM_engrave | 1812 | 10 | 0.0000 | 0 | 0 | 0 | 15.5 | 0.7 min (16.9%) |
| servo_caps | BOTTOM_outline | 26429 | 17 | 0.0000 | 0 | 5e-13 | 3 (3) | 11.9 | 3.7 min (13.4%) |

**Strict-only differences, explained.** The original's own link rapid at the restart line, a sideways move at the low
link height inside a channel that is already cleared, makes all four. The restart replaces it with a high approach and
a feed down. In every case the realistic state at the restart is already at least that deep there. In order:

- `blocks_BOTTOM_engrave_from_564`: original line 564 `G0 X28.750 Y123.437` at Z-0.200, 86 cells, 0.20;
- `blocks_BOTTOM_outline_from_8276`: line 8276 at Z-10.2, 889 cells;
- `blocks_BOTTOM_outline_from_14993`: line 14993 `G0 X9.239 Y111.061` at Z-10.2, 7564 cells;
- `blocks_BOTTOM_outline_from_16322`: line 16322 at Z-3.73, 359 cells.

None of these is a defect (`explain_strict.py`).

**Exact-line path.** Six runs, each checked:

| Run | Restart | Check |
|---|---|---|
| `blocks_BOTTOM_page --line 41000` | 40940 | equal |
| `servo_caps_BOTTOM_engrave --percent 50` | 821 | equal |
| `blocks_BOTTOM_outline --line 60` | 24, FROM THE START | equal |
| `blocks_TOP --line 4330` | 4281 | equal (see finding 5) |
| `blocks_TOP --line 700` | 634 | equal; its touch-off spot survives to line 700 |
| `blocks_TOP --line 1000` | 935 | equal; touch-off in the frame |

**Zero off by 0.5** (my exact geometry). No rapid enters wood with more than a sliver. The only hit wider than 0.14 mm
is in `blocks_BOTTOM_page_from_28621_slopes_R.cnc` line 253 (`G0 Z-0.400` at X35.2 Y7.7): with Y +0.5 it goes 0.105
into wood, up to 0.385 inside the bit's radius. That is at deslam's own 0.1 limit. This confirms the builder's zero-off
audit, within resolution.

## Findings

### 1. The touch-off spot is milled away inside its own row (5 files: crash risk; 6 more: partly cut)

`resume_at.zero_surface` places line 2's X Y where the flat face is widest at the restart line. That is often the middle
of a part whose pocket the restart cuts first. `prove()` check 9 tests the spot only at the restart line. But Kai picks
the row whose range holds the stop line, so the machine may already have run past the cut over the spot. The INDEX's
"take the row before" rule can also move the real stop into the next row.

The spot's whole T20 footprint is cut below the named surface. If he touches off there, Z0 is set this much too low:

| File | Row | Touch-off | Whole footprint cut from line | Z0 low by |
|---|---|---|---|---|
| `blocks_TOP_from_314_inside_R.cnc` | 314-898 | X16.9 Y16.9 | 360 | 12.80 |
| `blocks_TOP_from_899_inside_L.cnc` | 899-1479 | X16.9 Y121.0 | 941 | 12.80 |
| `blocks_BOTTOM_page_from_7737_inside_L.cnc` | 7737-14340 | X22.6 Y88.1 | 7940 | 12.24 |
| `servo_caps_TOP_from_209_inside_R.cnc` | 209-1393 | X28.3 Y18.6 | 358 | 15.33 |
| `servo_caps_TOP_from_1394_inside_L.cnc` | 1394-2565 | X28.3 Y76.3 | 1544 | 15.33 |

Example: original `blocks_TOP.cnc` lines 356-362 ramp the R pocket over X14.1..30.2 Y11.7..17.3, which contains
X16.9 Y16.9. With Z0 12.8 too low, every move runs 12.8 deeper. Rapids that clear the faced face by 0.5 to 1.5 mm
would then be about 11 mm inside it, and every pocket would go 12.8 deeper (16.5 + 12.8 is more than the 21.5
blank).

Partly cut (the footprint keeps some faced face, so a flat bit centred there still reads right, but the spot is at a
pocket's edge). The first line at which any part of the footprint is cut:

| File | Touch-off | First cut at line | Where |
|---|---|---|---|
| `blocks_TOP_from_2702_floor2_L.cnc` | X13.5 Y87.1 | 2798 | own row |
| `blocks_BOTTOM_page_from_71_inside_R.cnc` | X22.6 Y22.4 | 1621 | own row |
| `servo_caps_TOP_from_11557_floor3_L.cnc` | X34.2 Y60.7 | 11606 | own row |
| `servo_caps_BOTTOM_page_from_4846_inside_L.cnc` | X23.6 Y67.9 | 5582 | own row |
| `blocks_TOP_from_72_bores.cnc` | X22.4 Y22.4 | 379 | next row |
| `servo_caps_TOP_from_9939_edges_R.cnc` | X34.2 Y60.7 | 11606 | next row |

Fix: for each restart, choose a spot that the original leaves flat until the end of the next row. The frame between
the parts, which most other restarts already use (blocks top X10.2 Y68.9; page X34.4 Y68.9; servo caps X33.5 Y47.3 /
X38.1 Y47.4), passed that test in every file that uses it. Then add that test to `prove()`. The exact-line path uses
the same rule and should check the spot against the stop line. My two tries, at 700 and 1000, happened to be safe.

### 2. "No rapid within 0.3 of the wood" holds only at block1's 0.1 mm grid

With exact geometry, 51 distinct rapid plunges in 75 of the restart files put the outer edge of the bit (at most
0.137 mm inside its radius, at most 0.22 mm2 of footprint) below the top of the wood beside them. All are "safe entry"
G0 plunges, and the same 51 moves are in the originals, so the restarts are no worse. Examples:

- `blocks_TOP_from_72_bores.cnc` line 3065, `G0 Z-0.195` at X19.913 Y47.340: 0.195 below the faced rim, 0.057 into
  the radius. The same move is a feed in `blocks_TOP_from_3094_walls_R.cnc`, because deslam works on the state at the
  restart, which is correct.
- `servo_caps_BOTTOM_page_from_73_inside_R.cnc` line 42005, `G0 Z-5.638` at X28.6 Y52.2: wall 5.3 above the tip,
  0.137 inside the radius.

On the Z1 a vertical G0 is capped at 600 mm/min, so this is a light graze, not a slam. Still, the INDEX/README line
"least clearance over all files: 0.30 mm" overstates it, and the task's point (a) is met only at the grid's
resolution. Fix: say "at block1's 0.1 mm grid", or turn every safe-entry G0 that ends below Z0 into an F360 feed in
the restarts. They are short, so this costs seconds.

### 3. A feed down over the tool setter in the engraving FROM THE START files (also in the originals)

`blocks_BOTTOM_engrave_from_22_engrave_R.cnc` line 27 and `servo_caps_BOTTOM_engrave_from_22_engrave_R.cnc` line 27
read `G1 Z0.500 F1200`. It comes right after the tool block and `G0 Z16.000`, with no XY move before it. It copies
`blocks_BOTTOM_engrave.cnc` line 24 `G1 Z-0.500 F1200` and `servo_caps_BOTTOM_engrave.cnc` line 24 `G1 Z0.000 F1200`.

After every M6 the spindle is parked over the tool setter at the back right (carvera-z1 memory and
`build_bed_map.py`). So the spinning T2 feeds straight down over the setter to blank-top height. That is a Z-only feed
at 1200, over the 600 rule; the controller caps it. `fixture_check.py` flags anything lower than 30 mm over the bed near the
setter. On a 21 mm blank this move is lower than that unless the board under the blank is more than 9 mm thick, and
the setter's height is unknown. Neither the builder's feed check nor its re-entry check
sees it: both skip moves whose XY is not yet known.

It cuts nothing: `G0 Z16`, the XY rapid and the real entry follow. Fix: drop that line from the two restarts, and from
the engraving generator at the next rebuild.

### 4. Restart spacing and read-ahead: the docs understate them

- The README ("No restart re-runs more than 12% of its file but one: 15.5% of the 3.8 min servo engraving") and the
  builder's open issue name one gap. `servo_caps_BOTTOM_engrave` has two over 12%:
  - 492 to 772: 15.5% of lines, 16.3% of bytes;
  - 1383 to 1633: 13.9% of lines, 14.9% of bytes.
- The spacing is by lines. By run time the longest re-runs are:
  - `blocks_BOTTOM_page` 24754 to 28620, the wall contours: 6.0% of lines but 8.4 min, 12% of the time;
  - `blocks_BOTTOM_page` 44361 to 48144: 8.3 min;
  - `blocks_BOTTOM_outline` 10191 to 12095: 9.8% of lines but 17.4% of the time.

  Only time is lost (air cutting). The "Saves" column gives Kai the real figure anyway.
- INDEX step 2 gives the 50-line read-ahead rule in lines only. For a percent reading the equivalent is 6.3% of
  `blocks_BOTTOM_engrave` (798 lines), 2.8% of the servo engraving, and 0.1 to 0.8% of the others. Say it in percent
  too.
- For the first row after the facing (TOP from 72, page from 71 or 73), "take the row before" sends Kai to the
  original. The original's Z0, the raw face, is gone once the facing has finished. The INDEX should add: if no raw face
  is left, take the restart instead.
- Adjacent rows share their boundary value (for example "0.1 - 12.0" then "12.0 - 22.3"). At an exact boundary,
  picking the later row is unsafe only at the facing rows, where the facing is visible. Elsewhere it skips at most
  87 mm3, in `servo_caps_BOTTOM_page` near 32232. "If unsure, take the row before" already covers this. Making the
  ranges non-overlapping would remove the doubt.

### 5. The exact-line path can load the old bit for nothing

`resume_menu.py nc/blocks/blocks_TOP.cnc --line 4330` gives `blocks_TOP_from_4281_T3_countersinks.cnc`. The file loads
T20 (`T20M6`, spindle on), rapids over, lifts to Z20, then loads T3. No T20 move cuts, so the result is identical in my
replay. It costs one extra tool load, about 1 min. Fix: when no cut comes between the backed-up link and the next M6,
start after that M6.

## Checked and fine

- **md5s.** The 8 programs in `nc/` match INDEX.md:

  | Program | md5 |
  |---|---|
  | blocks TOP | aaa3f556... |
  | blocks page | 6af05c09... |
  | blocks engrave | 37f62840... |
  | blocks outline | e861a9b9... |
  | servo caps TOP | 69a2a841... |
  | servo caps page | 17157b4c... |
  | servo caps engrave | acf4441f... |
  | servo caps outline | 72a045bb... |

  Each of the 132 restart headers names the md5 of its own program.
- **The 21.0 variant.** The `nc/blocks/` programs are the 21.5 build: line 1 says "45 x 138 x 21.5 blank"; the bottom
  files say "Built for the blank 21.00 thick after the top's facing"; the faces are 0.5 / 1.0. The variant in
  `superseded/` faces 0.5 / 0.5 and has different files:

  | Program | Variant | `nc/` |
  |---|---|---|
  | TOP | 6236 lines | 6245 lines |
  | page | 64075 lines | 64318 lines |
  | outline | 19514 lines | 19515 lines |
  | engrave | 798 lines, 14358 bytes | 798 lines, 14717 bytes |

  `nc/blocks/blocks_check_stock_21.0_thick.json` is only a check report. If Kai ran a variant file, none of these
  restarts applies. The line count on the Carvera's screen tells the two apart.
- **Touch-off at the restart line.** The disc (r 1.6 and 3.0) is flat at exactly -dz in all 132 files, in both outline
  states. The bottom files' X Y are in the bottom machine frame (my map has no mirror, and the spots land on faced face).
- **Tool block.** The first M6 is the bit in force at N. The INDEX bit column, the line-1 count and the M6 count agree
  in all 132.
- **Feeds.** No feed move from a known position has a Z rate over 600 or a feed over 1200 (the exception is finding
  3).
- **After every M6.** The first XY move is at Z15.5 or Z16 over the new Z0, the same height as the original's Z15 over
  the raw face.
- **Restart points.** All 132 restart after a Z lift in the original, or after the post-M6 `G0 Z15.0`.
- **Outline levels.** Each rough outline level and each "free the parts" level has its own restart.
- **Stages.** The only stages without their own restart are single holes inside "the bores" and single countersinks
  inside T3; the restart at the first hole covers them. The zero-volume stages (blocks floor at 16.39, inner edges)
  have none, which is correct.

## Not checked (other lenses)

- The T3 shank rub with a low zero (the builder already flags it).
- The header wording beyond line 1 and line 2.
- `feed_by_load`.
- Clamp and collet clearance.
- Anything on the real machine.
