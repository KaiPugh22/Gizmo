# Restart menu review, machine-safety lens (2026-12-12)

What was reviewed: every restart file in `nc/blocks/resume/` (61) and `nc/servo_caps/resume/` (71), as built by
`resume_menu.py` at 04:37/04:38 (INDEX.md and menu.json of that run), plus 29 exact-line runs of my own.

How: my own G-code reader and height-map kernel (`resume_menu_review_2026-12-12/gp.py`, `hm.c`, `sim.py`,
`review.py`). Nothing from `resume_menu.py`'s checks is used, and neither is block1's `nc_sim` kernel. The kernel sweeps
the real tool shapes: T20 a 3.175 flat, T3 a 90° cone with a 0.1 tip and 1.54 of flute, T2 a 30° cone with a 0.3 tip and
5.37 of flute. For each cell it takes the exact interval of every move, so the footprint is not snapped to the 0.1 grid.
For each restart it:

- replays the original program up to the restart line, starting from what the side's earlier files leave. The bottom
  files run in their own page-turned frame (X already mirrored about 45 or 47 in the programs). The page comes before the
  engraving and the outline, and the outline is run both with and without the engraving;
- runs the restart with its Z put back by the facing depth, and checks every move.

A rapid's clearance ignores a ring 0.1 wide at the bit's edge, so a graze of 0.1 or less is not counted (the house
tolerance). A straight lift out of a cut is not counted either. The nominal pass was rerun on a 0.05 grid for all 132
files. It agreed with the 0.1 grid except for one rapid in 10 blocks page files (finding 2b). Both rapid findings were
confirmed by exact geometry.
Nothing in `nc/` was changed. The exact-line runs used `OAK_RESUME_OUT` and `OAK_RESUME_SCRATCH` pointed at my scratch
folder, so they added nothing to `resume/`.

## Verdict

**Do not hand the menu over as it is.** Most files are sound as machine moves. At the right zero no rapid meets wood
except the one in finding 2a, and the first move down is a G1 at F300 or slower from 0.5 over Z0. The tool block, spindle, air and feeds are
right, and each file leaves the same wood as the original. Three problems can crash the bit or ruin a part:

1. **8 restarts name a touch-off spot that their own row pockets away**, by up to 15.3 mm (finding 1). If the stop came
   late in the row, Z0 is set that far too low, and the file drives the bit through the blank into the bed.
2. **Rapids kept that the menu says it made safe** (finding 2). 10 servo-cap page restarts keep a rapid plunge 5.3 mm
   down past a cusp of oak: at the right zero it shaves 0.21 mm off the cusp, and with the zero 0.5 off in +X, -Y or -Z
   (the house's per-axis audit) it meets 5.3 mm of wood at rapid speed. The other 9 restarts that contain the same move
   turned it into a feed. 10 blocks page restarts keep a rapid that ends 0.10 over the wood (exact geometry), not the
   promised 0.3; with Z0 0.5 low it plunges 0.4 into the wood at rapid.
3. **The exact-line command, for a stop shown at about lines 77-121 of a TOP or page file, writes a restart from the
   facing.** Its line 2 says to touch off on the raw face at a spot the facing had already removed by original line
   46-50 (finding 3). The INDEX's own first-row advice has the same hole (finding 4).

Smaller items follow, ranked below them.

## Findings, most severe first

### 1. CRASH: the touch-off spot is pocketed inside its own row (8 files)

The builder checked that the line-2 spot is flat "at the restart". But the stop can be anywhere in the row, and Kai
touches off after the stop. I replayed each original to the end of the row (plus the 50-line read-ahead) and measured
what is left under the bit at the spot:

| Restart file | Line 2 says | Spot first cut at original line | Row (INDEX) | At the row's end: share of the bit on the faced face, and the spot's centre |
|---|---|---|---|---|
| `blocks_TOP_from_314_inside_R.cnc` | X16.9 Y16.9, on wing_block_R | 324 (whole bit from about 360) | 314 - 898 | 0 %, **12.80 under the faced face** |
| `blocks_TOP_from_899_inside_L.cnc` | X16.9 Y121.0, on wing_block_L | 909 | 899 - 1479 | 0 %, **12.80 under** |
| `blocks_TOP_from_2702_floor2_L.cnc` | X13.5 Y87.1, on wing_block_L | 2798 | 2702 - 3093 | 4 %, **1.00 under** |
| `blocks_BOTTOM_page_from_7737_inside_L.cnc` | X22.6 Y88.1, on wing_block_L | 7822 | 7737 - 14340 | 0 %, **12.24 under** |
| `servo_caps_TOP_from_209_inside_R.cnc` | X28.3 Y18.6, on wing_cap_servo_R | 226 | 209 - 1393 | 0 %, **15.33 under** |
| `servo_caps_TOP_from_1394_inside_L.cnc` | X28.3 Y76.3, on wing_cap_servo_L | 1409 | 1394 - 2565 | 0 %, **15.33 under** |
| `servo_caps_TOP_from_11557_floor3_L.cnc` | X34.2 Y60.7, on wing_cap_servo_L | 11605 | 11557 - 12088 | 10 %, **2.45 under** |
| `servo_caps_TOP_from_9939_edges_R.cnc` | X34.2 Y60.7 (same spot) | 11605 | 9939 - 11556 | Intact to 11556. But INDEX step 2 sends a stop shown at 11557-11606 to this row, and by 11605 the spot is cut 2.45 deep |

The raw G-code shows it without any simulation (`t10.py`, in the scripts folder). In
`blocks_TOP.cnc`, 10 moves in lines 360-798 pass within 0.39 of X16.9 Y16.9, down to Z-13.3; line 798 is
`G1 X14.150 Y17.293` at Z-13.3. In `servo_caps_TOP.cnc`, 24 moves in lines 282-1279 cover X28.3 Y18.6, down to
Z-15.833. In `blocks_BOTTOM_page.cnc`, 16 moves in lines 7883-12800 cover X22.6 Y88.1, down to Z-13.24.

What happens: take `blocks_TOP_from_314` after a stop near line 800, zeroed as line 2 says. Its first entry is
`G0 X28.150 Y13.707` / `G0 Z0.800`, which lands 12.0 under the faced face. Every level then runs 12.8 deeper than built:
past the 21.0 of oak into the tape and board, with the collet nut in the wood. The other files fail the same way, by 1.0
to 15.3 mm.

Fix: put the touch-off where it is still faced at the end of the program. Most rows already do this, in the frame round
the parts (for example X10.2 Y68.9 on the blocks top, X38.1 Y47.4 on the servo top). Prove the spot at the end of its
row plus 50 lines, and at the end of the next row too (step 2's "take the row before"), not at the restart line.

Three more spots lose edge cells but keep the centre and most of the bit, so a flat T20 still reads the faced face. They
are worth moving anyway:
- `blocks_BOTTOM_page_from_71`: 90 % of the bit stays on the faced face (cut at 1621);
- `servo_caps_BOTTOM_page_from_4846`: 93 % (cut at 5582);
- `blocks_TOP_from_72`: 99 % (cut at 379, in the next row).

### 2. Rapids kept that the menu says it made safe (20 files, and the two originals)

#### 2a. Servo caps: a rapid plunge past wood in 10 page restarts

`servo_caps_BOTTOM_page.cnc` lines 42049-42051 read `G0 X28.600 Y52.200`, the safe-entry comment, then `G0 Z-6.138`.

- **Still a rapid**, `G0 Z-5.638`, in the restarts from 73, 4846, 9739, 12621, 15496, 15886, 16272, 18080, 19898 and
  22491.
- **A feed**, `G1 Z-5.638 F360 (was a rapid: a feed in case the zero is off)`, in the restarts from 25113, 25645, 26177,
  28501, 30269, 32232, 37572 and 39597. The restart from 42249 starts after it.

My 0.1-grid kernel gives 5.29 mm of wood met. Because that is large, it was checked again by exact geometry (`t7.py`):
every flat-end sweep before line 42051, on a 0.005 grid inside the bit's circle. 1835 points inside the circle hold wood
up to Z-0.851 (original frame). The nearest is X28.542 Y50.828, **0.214 mm inside the bit's edge**. So at the right
zero the plunge shaves a cusp of oak 0.2 wide and 5.3 tall, at rapid. With the zero 0.5 off in +X or -Y, which is the
house audit, one axis at a time as `oak_nc.SHIFTS` does it, the bite is 0.6 wide over the same height, also at rapid.
That is a side load the 3.175 end mill should not take. Z-0.5 gives 5.29-5.79 of wood met.

menu.json records these files as "least clearance 0.351" and zero-off clean. Block1's kernel centres the bit's disk on a
grid cell, which misses a cusp this thin.

The same rapid is in the original `servo_caps_BOTTOM_page.cnc`. It is a 0.21-mm graze with the original's own zero, which
is pre-existing and worth fixing too.

Fix: make line 42051 a feed in those 10 files and in the original. Better, have the restart deslam use the evolving cut
state and an unquantised footprint, so the same move is treated the same in every file.

#### 2b. Blocks: a rapid that ends 0.10 over the wood, kept in 10 page restarts

`blocks_BOTTOM_page.cnc` lines 42619-42621 read `G0 X13.100 Y56.600`, the safe-entry comment, then `G0 Z-14.200`. It
stays `G0 Z-13.200`, still a rapid, in every page restart from 71 to 39095 (10 files): for example
`blocks_BOTTOM_page_from_14341_slot_R.cnc` line 28307. The restarts from 44361 on start after it.

On my 0.1 grid it showed 0.40 of clearance. On the 0.05 grid it shows 0.10, and exact geometry
(`t7b.py ... 13.1 56.6 -14.2 42621`) confirms **0.100**: the high side of the slope under the bit's edge. That is not
the "at least 0.3 over the wood left" the INDEX promises for every file. With Z0 0.5 low, the house's per-axis audit,
the bit plunges 0.40 into the wood at rapid. Block1's kernel, centred on grid cells, misses it the same way the 0.1
grid did.

Fix: make it a feed in those 10 files.

### 3. CRASH or RUIN: the exact-line command restarts from the facing with a Z0 that is gone

Runs from the repo root, with output to scratch:

| Command | Wrote | Its line 2 |
|---|---|---|
| `blocks_TOP.cnc --line 110` | `blocks_TOP_from_27_face.cnc` | `(Z0 HERE: the raw top, still uncut there - the same Z0 as the original. Touch off at X22.4 Y22.4, on wing_block_R's face, set Z0 there, then run)` |
| `blocks_BOTTOM_page.cnc --line 100` | `blocks_BOTTOM_page_from_26_face.cnc` | `... the faced back, the face now up, still uncut there - the same Z0 as the original. Touch off at X22.6 Y22.4 ...` |
| `servo_caps_TOP.cnc --line 120` | `servo_caps_TOP_from_28_face.cnc` | `... the raw top, still uncut there ... X23.4 Y23.4 ...` |
| `servo_caps_BOTTOM_page.cnc --line 110` | `servo_caps_BOTTOM_page_from_26_face.cnc` | `... still uncut there ... X23.6 Y23.4 ...` |
| `blocks_TOP.cnc --line 75` | nothing | `line 75 is in the first stage: run the original blocks_TOP.cnc from the start` (right) |

In my simulation the facing passes those spots at original line 46 (blocks page), 48 (blocks TOP, servo page) and 50
(servo TOP). A Carvera showing line 100-120 had the bit past line 50, so the spot is already faced 0.50 lower (1.00 on
the blocks page).

These files say "Stopped cleanly with nothing moved: XY0 still holds, and so does Z0", which is fine. After an alarm, a
crash or a power cut, though, they say to re-zero Z "on the surface above" at that spot. Z0 then lands 0.5 or 1.0 too
low for the whole side, and every rapid with a 0.3-0.5 margin goes into wood.

The tool backs up 50 lines, then to the last link. For a stop shown at about lines 77-121, the last link is the
facing's own first lift. `run_line` refuses only when `r <= start`, and `pick()` sets `start` to
`link_after(first M6) + 1`, which is the facing's first line, not its end. The builder's open-issues note ("Stopping
during the facing ... no restart is built") holds only up to about line 76.

Fix: in `run_line`, refuse for any r before the first restart point after the facing (the from_72 / 71 / 75 / 73 row).
Or ask whether any raw face is left: if none, give that row's restart, zeroed on the faced face. Never name a raw-face
spot the facing has passed by the line shown.

### 4. The INDEX has no rule for a stop just after the facing

INDEX step 2: "Take the row before too if the line is within 50 lines of a row's start". For a stop shown at lines
72-121 (blocks TOP), 71-120 (blocks page), 75-124 (servo TOP) or 73-122 (servo page), the row before is "the original
... the raw face, which is still there if it stopped before the facing finished: touch off where the facing has not
reached".

The facing ends at line 70-74. If it did finish, which is likely for a stop shown past 100, no raw face is left anywhere,
and the menu says nothing. Touching off on the faced face and running the original cuts the whole side 0.5 (1.0) too
deep.

Fix: "If no raw face is left, use the next row, Z0 on the faced face. If a raw strip is left, rerun the original zeroed
on that strip."

### 5. The percent columns do not "both point at the same row"

The INDEX says: "use whichever the Carvera shows, both point at the same row". Which one the Carvera shows is not known
(the builder's open issue). `pct.py` walks every 0.1 % of every program. The two columns often name different rows, and
reading the later one when the Carvera meant the other skips work that was never cut:

| Program | Worst case |
|---|---|
| `blocks_BOTTOM_page` | 42.3 %: by lines line 27206 (row 24754 walls_R), by bytes line 28664 (row 28621 slopes_R). **1415 lines skipped**: the right part's wall finish |
| `blocks_TOP` | 43.3 %: 393 lines (floor2_R) |
| `servo_caps_BOTTOM_page` | 42.8 %: 616 lines |
| Others | 63-399 lines |

A skipped stage leaves wood where the next restart's "rapid to just over the wood" and finishing feeds expect none. The
exact-line `--percent` already takes the earlier of the two, which is safe.

Fix the INDEX sentence: "If you don't know which the Carvera counts, find the row in both columns and take the earlier."

### 6. T2 centre-mark plunges at F300 instead of the original's F100

This affects `servo_caps_TOP_from_17448_T2_marks.cnc` and the exact-line `servo_caps_TOP_from_17430_T2_marks.cnc`.

Restart lines 50-51 read `G1 Z-1.450 F300 (was a rapid ...)`, then `G1 Z-3.950` with no F, so that line runs at F300.
The original's lines 17469-17470 are `G0 Z-1.950` then `G1 Z-4.450` at the modal F100. The F300 then carries on into the
following M3 spots (`G1 Z-1.500`, F100 in the original). Six T2 plunges in the file run at 3 times the designed feed,
into a 30° V-bit's 0.3 tip, up to 2.5 deep. The load per turn stays small, so feed_by_load is satisfied, but this is the
only file where a move runs faster than the original at the same move.

The first entry, at lines 29-30, does restore F100. The converter misses the restore after later converted rapids.

Fix: after every converted rapid, put the original's modal F back on the next feed line.

### 7. T3 countersinks with Z0 set low (known, warned): confirmed

With Z-0.5, T3's plain shank rubs in exactly the 19 files the INDEX marks:
- 12 blocks TOP restarts before 4384;
- 7 blocks page restarts, from 33834 on.

My worst rub is 0.30 (the builder found 0.31). It is clean at the right zero.

One wording error: the open-issues text says "every blocks_BOTTOM_page restart", but only the 7 from 33834 on rub. In the
earlier ones the re-run finishing passes lower the rims by the same 0.5. The INDEX marks the right rows.

### 8. Zero off in XY and Z at once (beyond the house audit)

This takes XY 0.5 and Z -0.5 together, the form `review/review_*_off*.json` used on 2026-12-11. 42 restart files then have
rapids 0.14-0.61 into wood, besides finding 2:
- blocks outline, `G0 Z-13.195`: 0.35;
- blocks page slopes, `G0 Z-13.2` and `G0 Z-11.2`: 0.40-0.50;
- blocks `page_from_28621`, `G0 Z-0.400`: 0.61;
- servo outline, `G0 Z-7.171`: 0.22;
- servo page, `G0 Z-5.600`: 0.57.

Taking one axis at a time, as `oak_nc.SHIFTS` and `oak_check` do, they pass on the 0.1 grid, apart from finding 2. The
worst is 0.105 in `blocks_page_from_28621`, which is right at the 0.1 limit.

This matters more for restarts than for originals: after an alarm both XY and Z are re-set by hand. Optional fix: add the
four combined shifts to the restart's deslam.

### 9. Doc: ramp re-entries do not run at F300

The README and INDEX say: "(a ramp entry runs at F300 until it stops going down)". `blocks_BOTTOM_page_from_71_inside_R`
lines 32-35 read `G0 Z0.500`, `G1 Z0.300 F300`, then `G1 X20.381 Y39.550 Z0.298 F1000`. The ramp into the faced face runs
at the original's F1000, a Z rate of about 52 mm/min.

Over all 132 files, the first move that meets wood is always a feed and never a rapid. In 73 files it is a G1 at
F1000-1200, and in 2 at F604 or F908: the original's own ramp, or a lateral cut after a descent through an open slot.
That is safe, but the sentence is wrong.

### 10. Touch-off on a thin skin (servo caps underside)

The servo page restarts (all but from 73 and 4846) and the engraving restarts from 22 to 1089 touch off on a part's face.
There, the top side's 18.80 floor leaves about 1.2 mm of oak under the faced underside (mirrored top map: lower face of
the wood at Z-1.705). That is usable for a light touch-off. The engraving rows from 1269 on use X9.0 Y47.5 in the frame,
which has full thickness; prefer that.

### 11. Pre-existing in the originals (the restarts fix them)

Rapids with less than the 0.3 margin:
- `blocks_BOTTOM_page.cnc` line 42535, 0.10 over the wood;
- `blocks_BOTTOM_outline.cnc` line 7235, 0.15.

The restarts have them as feeds. The servo-page rapid at line 42051 (finding 2a) is also in the original, and so is
the blocks-page rapid at line 42621 (finding 2b), which is 0.10 over the wood.

## What passed, in all 132 menu files (own checks)

- **Rapids at the right zero:** apart from finding 2, no rapid comes within 0.3 of the wood left at that moment. The
  least clearance is 0.40 (blocks) and 0.50 (servo caps) on both grids.
- **First descent:** every file goes below Z+0.5 first with a G1 at F300 or slower (F100 for T2), from Z+0.5 or lower.
  No G0 goes below Z+0.5 before it. The first move that meets wood is always G1 or G3, never G0.
- **Tool block:** T, M6, S, M3, G54 and M7 come before any move below Z+1 (original frame). At every matched move, the
  tool and spindle speed equal the original's at that line. The spindle is on and air is on for every move near wood.
  G90 and G21 are set, and there is no G91, G20 or plane change.
- **Feeds:** no Z rate over 600, ramps and helices included. No F over 1200. No feed faster than the original at the
  same move, apart from finding 6.
- **Travel:** within the original's own X, Y and Z range. X never goes below the original's minimum. No Z goes below
  what the original reaches from the restart line on.
- **Z shift:** every matched move has Z equal to the original's plus 0.50 (TOP, servo bottom) or plus 1.00 (blocks
  bottom), to 0.0015. Bottom XY is the bottom programs' own XY, not mirrored a second time.
- **Moves:** every move of the original from the restart line on is in the restart, in order. The only moves missing are
  lead-ins and lifts at Z 15 or higher, replaced by the restart's own. One example: the `G0 Z20.0` before each M6 stays
  `G0 Z20.000` in the new frame, which is 0.5 (1.0) lower and harmless.
- **Same result:** the cut state at the restart plus the restart equals the whole original. The largest difference is
  0.0000 on the 0.1 grid, for the outline with and without the engraving.
- **Comments:** no line breaks the one-plain-(...)-at-the-end rule.
- **Line 1:** names the program, the restart line and the tools, and its tool-load count equals the M6 count in every
  file.
- **Line 2:** names the surface and an X Y in every file, and the spot is flat at the restart line. Finding 1 is about
  what happens after it.
- **Headers:**

  | Line | Where it appears |
  |---|---|
  | HOLDING | all files |
  | HAND WORK AFTER | every TOP and outline restart (36 blocks, 42 servo caps) |
  | PARTS, ORDER | where the original has them |
  | WHAT, HAND WORK | the engravings |
  | NEXT | everything but the outlines |
  | T3 warning | the 19 files of finding 7 |

- **Versions:** the md5 in each header matches today's program, in all 132 files.
  - `nc/blocks/` holds the default 21.5-thick build: TOP `aaa3f556...`, page `6af05c09...`, engrave `37f62840...`,
    outline `e861a9b9...`, the same as the INDEX.
  - The 21.0 variant in `superseded/nc_review_attempts/blocks_stock_21.0_variant/` has different md5s: TOP `ba2100ae...`,
    page `eee9cc20...`, engrave `484253e6...`, outline `9e159775...`, and "45 x 138 x 21 blank" on its line 1. Only its
    check JSON sits in `nc/blocks/`. No restart matches it.
- **Where files were written:** no new files in `nc/<job>/` outside `resume/`.

## Exact-line tests (3 or more per program; output to scratch, then my checks)

| Command (from the repo root) | Restart at | File | Least rapid clearance | First descent | Touch-off survives | Issues | Audit |
|---|---|---|---|---|---|---|---|
| `blocks/blocks_TOP.cnc --line 1500` | 1385 | `blocks_TOP_from_1385_inside_L.cnc` | 0.80 | G1 F300 from Z0.5 | yes | none | T3 rub at Z-0.5 (warned) |
| `blocks/blocks_TOP.cnc --line 4390` | 4333 | `blocks_TOP_from_4333_T3_countersinks.cnc` | 0.50 | G1 F100 from Z0.5 | yes | none | T3 rub at Z-0.5 (warned) |
| `blocks/blocks_TOP.cnc --percent 60` | 3487 | `blocks_TOP_from_3487_walls_L.cnc` | 0.80 | G1 F300 from Z0.5 | yes | none (slopes_R past 3487 is empty `G0 Z1.0` lines, so "walls_L" is right) | T3 rub at Z-0.5 (warned) |
| `blocks/blocks_TOP.cnc --line 6000` | 5921 | `blocks_TOP_from_5921_outline_L.cnc` | 1.50 | G1 F300 from Z0.5 | yes | none | |
| `blocks/blocks_TOP.cnc --line 110` | 27 | `blocks_TOP_from_27_face.cnc` | - | - | **no: faced by line 48** | **finding 3** | |
| `blocks/blocks_TOP.cnc --line 75` | - | refused | - | - | - | right | |
| `blocks/blocks_BOTTOM_page.cnc --line 100` | 26 | `blocks_BOTTOM_page_from_26_face.cnc` | - | - | **no: faced by line 46** | **finding 3** | |
| `blocks/blocks_BOTTOM_page.cnc --line 30000` | 29924 | `blocks_BOTTOM_page_from_29924_slopes_R.cnc` | 0.40 | G1 F300 from Z0.5 | yes | none | |
| `blocks/blocks_BOTTOM_page.cnc --line 64300` | 64246 | `blocks_BOTTOM_page_from_64246_T3_countersinks.cnc` | 0.99 | G1 F300 from Z0.5 | yes | none | T3 rub at Z-0.5 (warned) |
| `blocks/blocks_BOTTOM_engrave.cnc --line 50` | 22 | `blocks_BOTTOM_engrave_from_22_engrave_R.cnc` | 0.50 | G1 F100 from Z0.5 | yes | none | |
| `blocks/blocks_BOTTOM_engrave.cnc --line 420` | 368 | `blocks_BOTTOM_engrave_from_368_engrave_R.cnc` | 0.80 | G1 F100 from Z0.5 | yes | none | |
| `blocks/blocks_BOTTOM_engrave.cnc --line 790` | 740 | `blocks_BOTTOM_engrave_from_740_engrave_L.cnc` | 0.80 | G1 F100 from Z0.5 | yes | none | |
| `blocks/blocks_BOTTOM_outline.cnc --line 200` | 24 | `blocks_BOTTOM_outline_from_24_outline_R.cnc` | 0.48 | G1 F300 from Z0.5 | yes | none | |
| `blocks/blocks_BOTTOM_outline.cnc --line 17900` | 17814 | `blocks_BOTTOM_outline_from_17814_free.cnc` | 0.80 | G1 F300 from Z0.5 | yes | none | |
| `blocks/blocks_BOTTOM_outline.cnc --line 19400` | 19328 | `blocks_BOTTOM_outline_from_19328_free.cnc` | 14.50 | G1 F300 from Z0.5 | yes | none | |
| `servo_caps/servo_caps_TOP.cnc --line 160` | 75 | `servo_caps_TOP_from_75_bore8p5_R.cnc` | 0.50 | G1 F300 from Z0.5 | yes, to 8462 | none | |
| `servo_caps/servo_caps_TOP.cnc --line 9000` | 8725 | `servo_caps_TOP_from_8725_floor3_R.cnc` | 0.50 | G1 F300 from Z0.5 | yes | none | |
| `servo_caps/servo_caps_TOP.cnc --line 17480` | 17430 | `servo_caps_TOP_from_17430_T2_marks.cnc` | 0.80 | G1 F300 from Z0.5 | yes | **finding 6** | |
| `servo_caps/servo_caps_TOP.cnc --line 120` | 28 | `servo_caps_TOP_from_28_face.cnc` | - | - | **no: faced by line 50** | **finding 3** | |
| `servo_caps/servo_caps_BOTTOM_page.cnc --line 25200` | 25113 | `servo_caps_BOTTOM_page_from_25113_bore8p5_R.cnc` | 0.40 | G1 F300 from Z0.5 | yes | none | |
| `servo_caps/servo_caps_BOTTOM_page.cnc --line 33000` | 32822 | `servo_caps_BOTTOM_page_from_32822_slopes_R.cnc` | 0.40 | G1 F300 from Z0.5 | yes | none | |
| `servo_caps/servo_caps_BOTTOM_page.cnc --percent 99` | 44436 | `servo_caps_BOTTOM_page_from_44436_slopes_L.cnc` | 0.50 | G1 F300 from Z0.5 | yes | none | |
| `servo_caps/servo_caps_BOTTOM_page.cnc --line 110` | 26 | `servo_caps_BOTTOM_page_from_26_face.cnc` | - | - | **no: faced by line 48** | **finding 3** | |
| `servo_caps/servo_caps_BOTTOM_engrave.cnc --line 300` | 246 | `servo_caps_BOTTOM_engrave_from_246_engrave_R.cnc` | 0.80 | G1 F100 from Z0.5 | yes | none | |
| `servo_caps/servo_caps_BOTTOM_engrave.cnc --line 1000` | 951 | `servo_caps_BOTTOM_engrave_from_951_engrave_L.cnc` | 0.80 | G1 F100 from Z0.5 | yes | none | |
| `servo_caps/servo_caps_BOTTOM_engrave.cnc --line 1800` | 1748 | `servo_caps_BOTTOM_engrave_from_1748_engrave_L.cnc` | 0.80 | G1 F100 from Z0.5 | yes | none | |
| `servo_caps/servo_caps_BOTTOM_outline.cnc --line 1000` | 838 | `servo_caps_BOTTOM_outline_from_838_outline_R.cnc` | 0.65 | G1 F300 from Z0.5 | yes | none | |
| `servo_caps/servo_caps_BOTTOM_outline.cnc --line 25100` | 25045 | `servo_caps_BOTTOM_outline_from_25045_heldback.cnc` | 0.80 | G1 F300 from Z0.5 | yes | none | |
| `servo_caps/servo_caps_BOTTOM_outline.cnc --line 26400` | 26288 | `servo_caps_BOTTOM_outline_from_26288_free.cnc` | 8.90 | G1 F300 from Z0.5 | yes | none | |

All the tool's own checks passed and it wrote every one of these. In the four rows marked finding 3, its checks passed a
file whose Z0 cannot be found. The outputs are in `/private/tmp/claude-501/s/983004606397/scratchpad/oak_review/exact/out`
and `.../exact/out2`. They are not copied here, so nobody runs them by mistake.

## Reproduce

The scripts are in `review/resume_menu_review_2026-12-12/`, and their per-file JSON is in `logs/`.

```bash
cd hardware/cnc/wing_oak/review/resume_menu_review_2026-12-12
cc -O3 -shared -fPIC -o hm.dylib hm.c
~/.local/share/crown-cad/bin/python -I review.py blocks        # or servo_caps; writes out/review_<job>.json, about 15 min
REVIEW_PX=0.05 REVIEW_OUT=out05 ~/.local/share/crown-cad/bin/python -I review.py blocks "" --nooff   # finer grid, nominal only
```

`touch.py`, `touch2.py` and `t10.py` (finding 1), `pct.py` (finding 5), and `t7.py` and `t7b.py` (finding 2, exact
geometry: `t7b.py <program> X Y Zend line`) read
`out/`, the INDEX files or the programs. `logs/exact_line_runs.log` is the tool's own output for the exact-line runs.

## Limits

- **Map, not solid:** it cannot see an undercut, and the top's through-cuts are left out of the bottom's rapid checks,
  which errs safe. They are used for the touch-off skin check in finding 10.
- **0.1-mm edge tolerance:** a rapid graze narrower than 0.1 at the bit's edge is not counted. Both parts of finding 2
  were confirmed by exact geometry. Finding 2b shows a grid can hide a slope under the bit's edge, so the other rapid
  margins are good to about the grid step: 0.05 in XY, 0.1-0.3 in Z on steep slopes.
- **The Carvera:** line versus byte percent, and how far it reads ahead, are not known (the builder's open issue).
  Findings 3-5 assume only what the INDEX itself assumes.
- **Not checked on the machine:** nothing was sent to it.
