# The two long oak band covers (plate1 R and L) on the Z1

> **NOT TO BE RUN since 2026-12-12.** Kai: "can we drop them and go back to using the old band that's smaller?"
> The under-eye arms are retired and the band has its shorter front plate again, so the covers these programs cut
> (θ 40.1–83.1, three bolts) fit no band in use. The covers for the band in use are the shorter ones
> (θ 40.1–70.5, two bolts), cut on the 72.6 offcut: `../block1/README.md`, "The two big caps on the 72.6 offcut".
> Everything in `nc/` and `nc_long_side_across/` is kept as the record. **Don't re-run `prep.py` to "refresh" this
> folder without meaning to:** it builds the covers fresh from `headband.py`, which now makes the shorter ones, so
> it would overwrite the job with a different part. Why: `hardware/cad/headband/docs/under-eye-arms.md`,
> "Retired, 2026-12-12".

Built 2026-12-11, overnight. Nothing has been cut, and nothing was sent to the machine.

## Kai's words

> "so the plates are going to be new. The like oak hub ones are going to be new, apart from the only ones that are
> done are the 2 back ones, and the hub ones are also fine. But the long covers you need to do cam for."

> "Make sure that they're engraved as well, the oak bits."

## How I read it

- The two back covers (plate2 R/L) and both hub covers are already cut. They are not in this job.
- "The long covers" are `wood_plate1_R` and `wood_plate1_L` in their **new, longer shape**. On 2026-12-09 plate1 grew
  from θ 40.1–70.5 to θ 40.1–83.1 for the under-eye arm station, and got a third bolt at θ 74
  (`hardware/cad/headband/docs/under-eye-arms.md`). The old plate1 covers (cut on the 72.6 offcut, `block1/caps_72.py`)
  do not fit the new band.
- "Engraved" means the same star chart as the covers already cut: borderless, drawn by the same rules, with the sky
  carried on along the band. The engraving is its own file, so it can be skipped.
- The covers are built **fresh from `headband.py`** each time `prep.py` runs. They are not taken from an older mesh.

## Built for Kai's block "1" (2026-12-11, 11:14)

Kai: "I've got a piece of stock ... I might write a one on it actually, and it's 124.5 across, and it's 93.3 like
depth, and then 21.5 thickness."

- The programs in `nc/` are now built for that block: `prep.py --stock 93.3 124.5 21.5`.
- **Lay the block with the 93.3 side across (X) and the 124.5 side front to back (Y).** The programs want the long
  side along Y, so it is turned a quarter from how he measured it.
- The covers sit at X 11..42 and X 52..82, Y 22..102 (`sheet.png`). There are 22 mm of spare oak at the front and at
  the back.
- **Clamps never sit on top of the block.** The first cut on each side faces the whole top, from 4 before the front
  edge to 4 past the back, so a clamp on the spare oak would be hit. Use low edge clamps, under 20.5 over the bed.
  (An earlier version of this page said the spare oak gave clamps somewhere to sit. That was wrong; the independent
  review of 2026-12-11 caught it.)
- Times: top 58 min; turn over; faces 35 min; star chart 14 min (can be skipped); outline and free cut 17 min.
- Everything below that quotes 82 x 91 describes the first build, which is kept whole in
  `superseded/blank_82x91_2026-12-11/`. The method is the same.

### Turned for the block lying long side across (2026-12-11, 11:25)

Kai: "Can you change the oak block to be flipped, the coordinates? Maybe verify it first, then you can literally
just like 90 degree it." Read as: he wants the block lying as he measured it, 124.5 across (X) and 93.3 front to
back (Y), so the verified programs are turned a quarter turn; nothing is re-planned.

**Run these for block "1": `nc_long_side_across/`** (`1_TOP_ACROSS.cnc`, turn over, `2a_..._ACROSS.cnc`,
`2b_..._ACROSS.cnc`, `2c_..._ACROSS.cnc`, or `BOTTOM_all_in_one_ACROSS.cnc` for the whole bottom). The files in
`nc/` are the same cuts for the block lying 93.3 across; don't mix the two sets.

- **Setup is as before:** XY zero at the front-left corner, Z0 on the top as it sits, and the block is still turned
  over **like a page** (the front edge stays at the front, the right edge goes to the left).
- **The block must be 124.5 across to within 0.1.** Turning it over mirrors X about that width. (For the other set it
  is the 93.3.)
- The covers now lie along X: plate1_R at X 22..102, Y 11..42 (nearer the front) and plate1_L at Y 52..82. The spare
  22 mm of oak is at the left and right ends. The facing rows run along X, 5.6 past the left and right faces and 3.7
  past the front and back.
- **How it was turned** (`rotate90.py`): only the X, Y, I and J words change; every Z, feed, speed, tool change and
  line is the source's. The top is turned anticlockwise (X' = 124.5 - y, Y' = x) and the bottom clockwise
  (X' = y, Y' = 93.3 - x). The two sides turn opposite ways because of the page turn: with both turned the same way
  the block would have to be tipped end over end instead.
- **How it was proved** (`rotate90_check.py`, `nc_long_side_across/turned_check.json`, no problems):
  1. Move by move, read with block1's own G-code reader: every point of all five files is the source point turned
     (worst difference 0.000), with the same Z, tool, rapid flag, feed and spindle speed.
  2. As cut: the turned top and bottom simulated on the block as it will be handled (lying across, page turn, zero
     front-left both times) against the source simulation, all 1161585 cells: top worst difference 0.000, bottom 0.002.
- **Two independent reviews, 2026-12-11** (`review_block1/` for the programs in `nc/`, `review_turned/` for the turn):
  both found the cuts right. The second worked the turn-over out from first principles and got the same two turns;
  with the same turn on both sides the faces come out mirrored end for end (48,000 cells wrong, up to 11.5 mm).
- **What they found, all fixed at 11:39:** comments with a bracket inside a bracket (some readers end the comment at
  the first closing bracket and read the rest as code; the Carvera is believed to drop everything after the first
  opening bracket, not confirmed), bottom headers that did not name the block or which way it lies, an all-in-one
  header that told you to run 2b and 2c again, and README mistakes (clamps on top of the block: never). Every
  comment is now one plain bracket at the end of its line, and `check.py` and `rotate90_check.py` both fail
  anything else.
- **Only comment text changed.** After regenerating, the code of all ten files was compared with the reviewed
  versions with comments stripped: identical, line for line (`superseded/before_header_fix_2026-12-11/`,
  `code_same_check.py` and `code_same_result.txt`).

### Zero off by 0.5

The first build on this block failed one line of `check.py`: with the XY zero 0.5 off in Y, the grid simulator said a
0.7 mm rapid link between two finishing rows on the bottom side (near X 72, Y 25, 7.5 deep) met about 1 mm of wood.

- `deslam.py` now runs at the end of `plate1_nc.py`. It replays both programs with the zero 0.5 off in each direction
  and turns every rapid the simulator flags into a feed move, line for line, so the split files still match the
  all-in-one. Two moves were changed (marked "was a rapid" in `2a_BOTTOM_faces.cnc`): one straight up 1.0 at F600 and
  the 0.6 link at F1200. No coordinate changed.
- It is the oak wing generator's function with one change: it also finds a rapid flagged part-way along, not only at
  its end.
- **It was a precaution, not a real hazard.** The independent reviewer (2026-12-11, `review_block1/`) put the two
  moves back to rapids in their own simulator and they never met wood, in any zero-off case. A zero error moves the
  whole run together with everything it has already cut, so a rapid cannot run into wood its own program cleared; the
  flag came from where the 0.1 mm grid's cell edges fell. The slower moves cost nothing, so they stay.
- What a wrong zero can really spoil is between steps that are zeroed separately. The reviewer found: re-zeroing XY
  0.5 off between 2a and 2c makes four rapid descents into the bored bolt holes meet the hole wall by about 0.55.
  **So never re-zero XY between 2a, 2b and 2c.**
- Known and harmless: before the middle bolt holes are bored, the pocket passes leave a needle of oak about 0.1 mm
  across at each hole's centre, and a few rapids cross it.

## The blank

- **Smallest blank: 82 × 91 × 21.5** (X across × Y long × thickness). This is the default. The long side runs along Y
  (Kai, 2026-12-09).
- The real minimum is 81.69 × 90.97. That leaves 2.0 of wood between every slot and every face of the blank.
- **Thickness:** each cover is 18.02 thick in its milling direction, so the blank needs at least 19.02: 0.5 is faced
  off each side. Kai's oak is 21.5 (blocks of 152 × 180 × 21.5), so cut one piece at least 82 × 91 from a block.
  The 18.1 in the task is that figure, rounded up.
- **A bigger piece is fine.** Measure it, then rebuild with `prep.py --stock X Y T` and run the rest of the steps
  (below). Any spare width is shared between left and right. Any spare length is shared between front and back.
- Grain along Y, the covers' long way.

![sheet](sheet.png)

`sheet.png` shows the blank, both covers, the XY zero, the L bracket and the clamps. The left panel is the top side.
The right panel is the bottom side after the turn.

## Zero, holding, turning over

This is how the plate2 and hub covers were held (the 106 offcut, `block1/README.md`, "The small offcut"), and how the
newest oak jobs hold (`wing_oak`):

- **Top side:** XY zero at the blank's **front-left corner**. Z0 on the **raw top**. L bracket on the front and left
  edges.
- **Holding:** X-Fasten tape under the whole blank on a flat board, plus clamps. **No tabs.**
  - The facing takes the cutter 3.7 past the left and right faces, and 5.6 past the front and back, at Z−0.5.
  - So the bracket and any clamp within 6 mm of the blank must stand **lower than 20.5 over the bed**.
  - Use low edge clamps. The facing runs over the whole top, so nothing may sit on it, spare oak or not.
- **Turning over:** like a page. The front edge stays at the front, and the right edge goes to the bracket's left leg.
  Put fresh tape under the whole faced back.
- **Bottom side:** XY zero at the front-left corner as the blank now sits. Z0 on the top as it now sits.
- **2a, 2b and 2c all use the same zero.** Don't move the blank or re-zero between them.

**No tabs (a stated reading).** For the old plate1 covers on the 72.6 offcut, Kai asked for thin tabs. Since
2026-12-09 every oak job has used tape and clamps with no tabs, and this task said the same. So the last level of 2c
frees both covers onto the tape. Their curved backs touch the tape only along a ridge, as he knew from block 1
("Cut free, I'll tape"). The freeing cut steps 1 mm or less at a time. See "Held until the free cut" below.

## The files, in order

| # | File | What it does | Tools (loads) | Time (estimate) |
|---|---|---|---|---|
| 1 | `nc/1_TOP.cnc` | Faces the top 0.5, then works one cover at a time: the back inside the outline (levels down to 16.65), then its 3D finish. Bores the bolt holes from this side. Then cuts the outline last, one bit wide, 10.51 deep (1 mm past the covers' middle), cover by cover. | T20 (1) | 57.7 min |
| — | **turn the blank over like a page** | | | |
| 2a | `nc/2a_BOTTOM_faces.cnc` | Faces 0.5, then works one cover at a time: the face inside the outline (1.5 mm levels down to 10.99), then its 3D finish. Bores the other half of each bolt hole. Then the T3 countersinks, and T2 centre marks for the two 1.0 holes. | T20, T3, T2 (3) | 33.3 min |
| 2b | `nc/2b_BOTTOM_star_chart_T2.cnc` | **The star chart.** Can be skipped for plain covers. It starts with a T2 load of its own, so it runs on its own. After 2a the T2 is already in: just confirm the bit change. | T2 (1) | 14.3 min |
| 2c | `nc/2c_BOTTOM_outline_free.cnc` | The outline, cover by cover, 4.79 deep. That leaves about 2 mm of wood under the top's cuts all round (1.7 at the ends, 3.5 in the middle). Then the free cut, the very last thing: level by level over both covers, 5.69 to 11.99 in steps of 0.9, the last 1 mm past the top's slot. | T20 (1) | 16.6 min |
| — | `nc/BOTTOM_all_in_one.cnc` | 2a + 2b + 2c in one file, line for line, except that it leaves out 2b's T2 load (T2 is already in from 2a's marks). Use it if you want one run. It is also the file the check runs. | | |

- **Total:** about 2 h 2 min at programmed feed, plus 5 bit changes at about 1 min each (6 if 2b is run as its own
  file). That leaves out
  slow-down on short moves, and the Carvera's own figure always runs longer, so expect closer to 2.5 h.
- **2b's time is mostly the T2 going down for the dots.** Only 1.1 min of it is cutting.
- **Why the bottom is in three files:** the star chart must run while the covers are still held all round. Kai saw on
  the 106 offcut that once the outline was cut, the parts pushed down and much of the chart didn't cut (skill,
  2026-12-04). So the skippable chart (2b) sits between the carving (2a) and the outline (2c). If you skip it, run 2a
  then 2c.
- The main bottom header (2a) says to run 2b and 2c next. The top header says to turn the blank and run 2a, 2b, 2c.

## Held until the free cut

Changed 2026-12-11 after a review. Before, the bottom outline went exactly as deep as the top's slot. That left no
wood between them, so each cover came free while its own outline was still being cut.

- The skin rule (skill, 2026-12-06) is about 2 mm of wood round the outline for every bottom-side step, then a free
  cut in 1 mm steps, last.
- The top's slot reaches 10.99 (counted up from the blank's underside). But along each cover's outer long side the
  back sits low, so the top cuts down to about 7.2 there, beside the cover.
- So 2c's outline stops 2 mm under the lowest back within a bit's width of the outline: 6.79 − 2 = **4.79 deep**.
  `plate1_nc.py` works this out from the covers, so a new blank or a new shape gets it right too.
- The free cut then goes up level by level over both covers: 5.69, 6.59, 7.49, 8.39, 9.29, 10.19, 11.09, 11.99. The
  last is 1 mm past the top's slot, so a Z zero 0.5 off still frees them.
- **Checked:** `check.py` runs everything up to the free cut and asks whether each cover is still joined to the frame
  by wood. Both are. Cutting only takes wood away, so they were held at every line before that too. After the free
  cut, both are free.
- **The skin is 3.5 thick in the middle, and 1.7 at the thinnest.** The thin spots are at the two ends of each cover.
  The face there sits up to 9.3 from below, and 2a's face cut beside it reaches past the outline by part of the bit.
  That was so before this change too. It is "about 2 mm", and the cover is held all round, so I left it.
- The reviewer's own connectivity script (`review/r3_free.py`) agrees: held at every point it looked at in 2c before
  the end, and both free at the end.

## Tools

| Tool | What it is | What it does here |
|---|---|---|
| T20 | 3.175 compression bit | facing, all the shaping, the 3D finish, the bolt holes (3.4 and 3.6, helix 0.3 a turn at F300), the outlines and the free cut |
| T3 | 90° chamfer | the six countersinks |
| T2 | 30° V-bit, 0.3 tip | the 1.0 hole marks (1.5 deep) and the star chart |

There are no corn bits and no T5.

## What to measure before cutting

1. **The blank's size, X × Y × thickness.** The programs are built for 93.3 × 124.5 × 21.5 (block "1"). Rebuild with
   `--stock` if it isn't.
   - The X width must be exact for the page turn. An error there moves every bottom cut against the top's by the same
     amount.
2. **The thickness after the top's facing.** The bottom is built for **21.00** (T − 0.5). Say if it is off by more
   than 0.2.
3. **The bracket and clamp heights.** They must be under 20.5 over the bed within 6 mm of the blank.
4. **Look at the depth maps before cutting 2b:** `depth_maps/band_stars_plate1_long_sheet.png` and `band_stars_long_band.png`.
   - The task said the engraving needs no OK, but Kai has not seen this layout.
   - Skipping 2b leaves plain covers.

## The star chart for the longer cover

- **Source:** `graphics/engravings/band_stars_plate1_long.py` (a new file). It runs the three existing scripts
  unchanged, for plate1 only: `band_stars.py`, `band_stars_strokes.py` and `band_stars_cad.py`. Those scripts still
  point at paths from before the 2026-12-06 restructure (`graphics/headband`, `crown/cards`). The runner fixes those
  paths in memory, and doesn't edit the scripts.
- **The old three figures keep their places**, counted from the forehead end: swords 4, wands 7 and cups 6. The old
  bolts moved 23.29 mm along the map, so the old windows moved by the same amount.
- **The new 23 mm at the back end gets a fourth figure, cups 4**, and the chain runs on through a four-point star
  over the new θ 74 bolt.
  - Pentacles 4 was tried first, to give the long cover all four suits, but it failed the land rule.
  - Cups 4, wands 5, swords 3 and swords 5 all passed. Cups 4 is a figure used nowhere else on the band.
- **The heads at θ 48 and θ 74 now stand 0.63–0.79 proud.** So 1.5 of clearance is kept round all three
  countersinks. Before, that was only at θ 48 and θ 62.
- **The small stars use seed 205**, not the old 202.
  - With 202, the _L map (the _R map mirrored, on the _L face) had three stars in a row along one edge. That is the
    border look Kai turned down.
  - 203 failed the same way. 205 passes on both covers.
- **Every check in `band_stars.py` passes** for R and L: canvas, rolls, countersinks, kerf, lands, skin of at least
  1.2, star arrangement and tilt. 62 small stars on each cover. Grooves 0.2–0.6 deep as drawn.
- **Outputs:**
  - the maps and JSONs, the strokes and the CAD checks: `graphics/engravings/plate1_long/`;
  - the sheet: `graphics/engravings/band_stars_plate1_long_sheet.png`;
  - copies of the maps: `depth_maps/` here;
  - the engraved covers: `hardware/cad/headband/stl/engraved/wood_plate1_{R,L}.stl`. The old, short ones are kept in
    `stl/engraved/superseded/before_plate1_long_2026-12-11/`;
  - STEP copies: `graphics/engravings/plate1_long/step/`. They are not in the headband's `step/` folder.
- **CAD check:** every check passes on both, except plate1_R's STEP file. Read back, the STEP's volume differs from
  the solid by 0.025 mm³, against a 0.01 limit. The STL the CAM is checked against passes.
- **In the CAM** (`engrave.py`), the strokes become T2 moves the way `block1/engrave_block1.py` made them (its
  functions are imported). Then they go **0.3 deeper**, and their lifts stop 0.3 over the faces, as the last plate1
  covers did (`caps_72.py`; skill, 2026-12-04: "engrave deeper"). In the simulation the grooves go 0.51 deep in the
  middle, 0.94 at most. The 0.3 is `ENGRAVE_DEEPER` in `plate1_nc.py` and `DEEPER` in `engrave.py`.

## The holes

- **Bolt holes:** 3.6, 3.4 and 3.6 on each cover, M3 countersunk. Bored one cover at a time (all of R, then all of
  L), at the fitted hole centres. They used to alternate R, L, R, L and used centres rounded to 0.1. The
  countersinks and the 1.0 marks use the fitted centres too now.
  - T20 bores them on a helix, half from each side, meeting 1 mm past the middle (skill, 2026-12-09: holes of 3.4 or
    more go to T20).
  - These are clearance holes. The bolt goes through into the nut in the band; the screw does not tap into this oak.
- **Countersinks:** T3, in circles down the cone, its 45° flank on the cone.
  - The face is curved, so each rim spans about 2 mm of height. That is more than T3's 1.54 of flute.
  - So a pass near the narrow end, where the shank would come within 0.3 of the wood round it, is left out (skill,
    2026-12-06).
  - In the simulation, up to 0.39 is left on one side of the cones (median 0–0.08; it was 0.43 before the hole centres were made exact). Block 1 left 0.35. If a head sits
    proud, ease that side with a hand countersink. The heads already stand 0.63–0.79 proud by design at θ 48 and 74
    (headband handoff, item 12).
- **The 1.0 hole on each cover:** T2 marks it, 1.5 deep, from the face side (in 2a). **Drill it by hand**, 2.25 deep
  from the mark. There is no 1.0 bit on hand.

## Left for hand work

- **The hood kerf**, the 1.0 wide groove along the lower face, 44 mm² on each cover, up to 2.3 deep. It is narrower
  than any bit, and was left on every cover before.
  - T4 (the 0.8 corn) could cut it in a separate pass if you want it. That is not built.
- Small slivers up to 0.48 in the notch corners on the backs (about 10 mm² each), and the countersink sides above.

## What was checked, and how

`check.py` runs the programs in block1's height map (0.1 mm grid). It runs 1_TOP, then BOTTOM_all_in_one turned
like a page, and compares the result with the covers as designed. It also compares against the engraved covers,
placed the same way. Last run: **no problems**.

- **The split files are the all-in-one, line for line.**
- **Held until 2c:** after 2a and 2b, 0.0% of the outline is cut through. After 2c, 100%, with no bridges.
- **Held through 2c's outline:** at the start of the free cut both covers are still joined to the frame, skin 1.7 at
  the thinnest, 3.5 in the middle. After the free cut both are free. See "Held until the free cut".
- **Overcut:** none from the top. From the bottom, none outside the star chart. Inside it, everything is within the
  planned 0.3 deeper.
- **Residuals against the covers' meshes**, on flat-enough cells (walls are the grid):

  | Side | Median | 95% | Area over 0.3 |
  |---|---|---|---|
  | backs | 0.04 | 0.17 | 50 mm² (the notch corners and wall edges) |
  | faces, off the chart | 0.03 | 0.14 | 90 mm², of which 88 is the kerf |

- **The star chart:** all 164.6 mm² of designed groove is cut, to within 0.1 of the design or deeper.
- **Bolt holes:** all six are open right through. No cell is cut through inside a cover.
- **Rapids into wood:** 0 on either side.
- **T3:** no shank rubs. **Collet nut:** never near the wood.
- **Zero off by ±0.5 in X and Y, and −0.5 in Z:** no rapid into wood and no T3 rub, in any of the five cases.
- **Load:** every program went through `block1/feed_by_load.py` (wood per spindle turn under 0.8 mm³). For the bottom,
  that was run on the all-in-one before splitting, so 2b and 2c know what 2a cut.
  - Top: 1113 moves slowed, worst bite before 1.73.
  - Bottom: 40 moves slowed, worst bite before 1.01.
- **Feeds on Z:** the Z1's Z axis goes no faster than 600 mm/min. After `feed_by_load`, `cap_z_feed` in
  `plate1_nc.py` lowers F on every move whose Z part would go faster (827 moves on the top, 469 on the bottom) and
  puts the old F back on the next move. Every file now asks at most 600 on Z. The time estimates hardly moved, so
  `nc_time.py` seems to allow for Z already.
- **No bit change for the bit already in:** 1_TOP loads T20 once. The all-in-one loads T20, T3, T2, T20.
- **Travel check** (`holes_nc.check_travel`): passes on every file.
- `nc/check.json` has every number. `nc/sim.png` is the simulated result: top side left, bottom right.

**Not checked:**
- Fusion's own stock simulation (no Fusion tonight).
- A real cut.
- A full-grid check of how the V-bit grooves sit on the curved face. The 0.1 grid only says the chart is cut and
  roughly how deep. The CAD checks in `band_stars_cad.py` cover the drawn depth.
- **The meshes disagree slightly.** The engraved meshes stand up to 0.09 proud of the plain cover (built fresh, meshed
  to 0.005) in a few strips off the chart. The CAM follows the plain cover. I didn't track down why the two meshes
  differ.

## Rebuild

```bash
cd /Users/kai/Documents/SideProjects/Gizmo
~/.local/share/crown-cad/bin/python -I -B graphics/engravings/band_stars_plate1_long.py all   # maps, strokes, engraved CAD (about 6 min)
~/.local/share/crown-cad/bin/python -I hardware/cnc/band_plate1/prep.py --stock 93.3 124.5 21.5   # block "1": X across, Y long, T as measured (82 91 21.5 was the first build)
~/.local/share/crown-cad/bin/python -I hardware/cnc/band_plate1/engrave.py
~/.local/share/crown-cad/bin/python -I hardware/cnc/band_plate1/plate1_nc.py                  # about 4 min (OpenCAMLib, cached in job/ocl_cache)
~/.local/share/crown-cad/bin/python -I hardware/cnc/band_plate1/check.py                      # exits 1 on any problem
~/.local/share/crown-gaze-venv/bin/python -I hardware/cnc/band_plate1/sheet.py
```

`prep.py` refuses a blank that is too small or too thin. It also refuses one with the long side along X. It stops if
a cover doesn't have three bolt holes, so a changed design can't be half cut.

## Every file here

- `prep.py`: builds the covers from `headband.py`, turns them into the milling frame (the old plate1 frame: inside
  up, cut along `cover_axes()`'s d) and places them on the blank. Writes `job/layout.json`, `job/holes.json` and
  `job/parts/`.
- `engrave.py`: turns the star chart strokes into T2 moves for the bottom side. Writes `job/engrave.json`.
- `plate1_nc.py`: writes the programs in `nc/` and `nc/plate1.json` (levels, holes, countersink passes, tool loads).
- `check.py`: the simulation and checks. Writes `nc/check.json`, `nc/sim.png`, `job/sim.npz` and
  `job/engraved/` (the engraved covers in the blank's frame).
- `sheet.py`: writes `sheet.png`.
- `depth_maps/`: copies of the new star chart maps and sheets.
- `job/ocl_cache/`: OpenCAMLib's cached paths.

The code is block1's pipeline (`ring_nc`, `ocl_finish`, `holes_nc`, `nc_sim`, `feed_by_load`) plus eye_back's and
front2's helpers, imported and not edited. The order of operations follows `caps_72.py`, which made the same parts.
The holding, facing, bores, links and the high move after each tool change follow `wing_oak/oak_nc.py`. A T3 rest
pass is left out (cosmetic, and it stalled the spindle on the old caps).
