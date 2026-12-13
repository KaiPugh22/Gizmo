# Wing oak parts on the Z1 (rebuilt 2026-12-11)

The oak parts for both wings, from tonight's STEPs (`hardware/cad/wings/step/`, the left copies in `step/left/*_L.step`),
read fresh on every build. The spec is the wing session's CAM brief, `hardware/cad/wings/docs/cam-brief-2026-12-11.md`,
sections 7 and 8 and "Not oak any more". Built on block1's pipeline, the way `../eye_back/` builds the eye back.

The 2026-12-09 version of this folder is in `superseded/`: the scripts and README as they were, its stale programs in
`superseded/nc_before_2026-12-11/`, and its job folders and sheets (fins included) in `superseded/jobs_before_2026-12-11/`.

**Nothing here has been run on the machine.** Every program is proven only in the simulation below.

## The jobs

Each job is one blank holding both wings' copies of one part, one behind the other along Y with the right wing's in
front. Each part's long side runs along Y.

| Job | Part | Blank (X × Y × T), the default | Faced top / bottom | Files and times |
|---|---|---|---|---|
| `blocks` | the block, `block.step` / `block_L.step`, 58.6 × 33.5 × 20 | 45 × 138 × 21.5 | 0.5 / 1.0 | see below |
| `servo_caps` | the servo cap, `cap_servo.step` / `cap_servo_L.step`, 37.3 × 35 × 19.5 | 47 × 95 × 20 | 0.25 / 0.25 | see below |
| `caps` | **FALLBACK, NOT NEEDED.** The old 7 mm oak front cap, `cap_oak.step`. The 5 mm 6061 cap replaces it | 45 × 138 × 8 | 0.5 / 0.5 | see below |

The fin panel job is retired (the hanger is aluminium since Kai's list of 2026-12-10). Its old files are in `superseded/`.

Each job writes four files in `nc/<job>/` (three for the fallback cap, which has no engraving). Run them in this order:

1. `<job>_TOP.cnc`: the first side, whole.
2. Turn the blank over like a page, then `<job>_BOTTOM_page.cnc`: everything on the second side except the outline.
3. `<job>_BOTTOM_engrave.cnc`: T2, the engraving. **Optional:** skip it and nothing else changes.
4. `<job>_BOTTOM_outline.cnc`: T20, the outline and the cut that frees the parts. Always last.

Times (nc_time.py; each header has its own; the Carvera's own figure runs longer):

| Job | TOP | BOTTOM_page | BOTTOM_engrave (optional) | BOTTOM_outline | Tool loads |
|---|---|---|---|---|---|
| `blocks` | 17.6 min | 44.7 min | 2.1 min | 7.1 min | 4; 2; 1; 1 |
| `servo_caps` | 25.7 min | 24.6 min | 3.8 min | 6.3 min | 3; 1; 1; 1 |
| `caps` | 3.7 min | 5.2 min | - | 2.0 min | 2; 3; -; 1 |

Other files:
- `<job>_sheet.png` beside this README: the blank, both sides, the zero, where clamps may sit, and the engraving.
- `nc/<job>/<job>_check.json`: the check.
- `nc/<job>/<job>_sim.png`: the simulated result, top and bottom.
- `nc/<job>/<job>.json`: what the build did.

## What Kai must measure first

- **The oak's thickness.** He said "about 20", and his blocks so far were 21.5. The block is 20 tall and the servo cap
  19.5, and both faces of each are faced, at least 0.2 each ("Thickness"). Rebuild with the measured size (Rebuild,
  below). The prep refuses a blank that is too small or too thin.
  - The block needs **20.4 or more**. It is built for 21.5 by default, and a 20.4 blank was also built and checked
    (`nc/blocks/blocks_check_stock_20.4_thick.json`: no problems). **A 20.0 board cannot make the block** with both
    faces cleaned up: use the 21.5 stock.
  - The servo cap needs **19.9 or more**. It is built for 20.0, faced 0.25 each side. If the offcut's faces aren't flat
    to 0.25 (sawn, cupped), it needs thicker stock.
- **The blank's length and width.** The defaults are the smallest blanks that fit. A bigger one is fine (`--stock`).
- **After the first side:** the blank's thickness again. The bottom files are built for T − (top facing) and say so
  on their second line. Say if it is off by more than 0.2.

## Holding and zero

- **Zero:** XY0 is the blank's front-left corner and Z0 its raw top. For the bottom side, XY0 is the front-left corner
  as the blank now sits, and Z0 is on the raw face that is now on top. The engraving and outline files use the same
  zero as the page file: don't move or re-zero anything between the three.
- **Holding:** X-Fasten tape under the whole blank on a flat sacrificial board, plus clamps beside it. There are no
  tabs. The facing runs over the whole top, 3.7 past the sides and 5.6 past the ends. So nothing may sit on top of
  the blank, and anything within 6 mm of it must stand lower than the faced top less 0.5. Each header gives the
  number, and the sheet shows where.
- **Turning over:** like a page. X goes to W − X, and the front stays at the front.

## How each part is cut

**Order, each side** (the skill's rules: one feature at a time, inner contours early, the outer one last):
1. Face.
2. T20 bores (and the servo cap's 8.5 pocket bore).
3. Inside every part.
4. Openings, and hollows that open through the outline.
5. Floors at their exact height, then inner edges.
6. A rest pass for any island still standing on a floor.
7. The 3D finish: contours on the walls, then rows on the slopes.
8. The small tools: T3 countersinks, T2 marks.
9. The outline last.

Tool loads are T20, the small bits, then T20 again.

### The block (`blocks`)

- **Front (top) side, T20, T3, T2, T20:**
  - the face;
  - the four M3 holes, bored whole from the front, 0.5 into the waste under the 6 mm plate;
  - the servo pocket, 15.9 deep from the faced front;
  - the follower head's groove (`head_relief`, 1.0 deep);
  - whatever of the lead slot the front sees (the pipeline sorts each surface by the side that sees it);
  - T3: the arm's two countersinks;
  - T2: marks for the two Ø1.6 tab pilots (drill by hand, 6.0, through the plate);
  - the outline, 6.5 deep.
- **Back (bottom) side, T20, T3:**
  - faced down to the boss floor;
  - the thin region under the plate (exact floor at 14);
  - the boss walls (contours);
  - the 45° bevel round the boss floor and the 1.2 tab-end chamfer (rows, "What is new");
  - T3: the columns' two countersinks.
- **Engraving (back cap):** `engraving/cap_back.json`, three stars, T2 filled 0.45 deep on the boss floor.
- **Outline:**
  - first, the rows on the part of the tab-end chamfer that lies past the seam (below);
  - then the outline to 2 short of the meet, part by part;
  - then 1 mm steps over both parts.

### The servo cap (`servo_caps`)

- **Top side, T20, T2, T20:**
  - the face;
  - the Ø8.5 at the axis, bored right through from the top ("What is new");
  - the servo pocket, 18.3 deep from the faced top ("Reach");
  - the tab recesses, open through the end walls (cleared as open slots);
  - T2: marks for the three Ø2.5 leaf pilots (9.0 deep) and the two Ø1.6 tab pilots (8.85 and 9.5 deep), on the
    recess floors;
  - the outline.
- **Underside (bottom), T20:**
  - faced;
  - the flat underside and the lead slot through the end wall;
  - the waste under the 8.5 bored out up to the top's bore;
  - the 42° ramp in rows along its slope.
- **Engraving:** `engraving/cap_servo.json`, the crescent and star, T2 filled 0.35 deep on the flat underside. The
  json's x is mirrored (it is drawn seen from below). The prep undoes that and places it in the part's own frame.
- **Outline:** as the block's.

### The fallback oak cap (`caps`)

The 2026-12-09 job, unchanged in shape (`cap_oak.step`):
- top: T20, then T3 for the 1.0 chamfer;
- bottom: the bolt holes, the T9 hex nut pockets, then the outline right through.

It is kept buildable only in case the 6061 cap fails. **Not needed.** The T9 note from 2026-12-09 still holds: T20
can't make the pockets' R 1.0 corners.

## Readings (Kai said "stop asking me things"; each is the most sensible reading, built)

- **The pilots are T2 marks and a hand drill: the Ø1.6 and the Ø2.5.** The brief names T2 spots for the 1.6s. For
  the servo cap's 2.5 leaf pilots it gives no method. A T2 mark saves a bit change, since T2 is already in for the
  1.6s, and it keeps the fragile corn bits out (skill, 2026-12-09: "minimizing the amount of the smaller end mills").
  The marks are 1.5 deep and 1.1 wide. The M3 screws tap themselves into the oak. Nothing says "tap".
- **The engraving is its own file, run before the outline, not after it.** The task says "a separate last pass in its
  own file that can be skipped". The skill says engraving must come before any outline cut, "with no exceptions"
  (2026-12-04: once the outline was cut first, the parts moved and the star chart didn't cut). So the second side is
  three files: the page, the engraving (skip it if you like), then the outline. It is the last *carving* pass, and
  it is still its own file. Skipped or not, the tool loads are the same, and the outline file is checked both ways.
- **The left part carries the mirror image of the right's engraving.** The jsons are drawn on the right part, and the
  left part is the right's mirror. A mirrored crescent faces the other way, which keeps the pair symmetric across the
  crown.
- **The block's face order follows the brief.** The groove and the arm's countersinks are on the front, and the boss
  and the columns' countersinks are on the back. The pipeline finds which side sees each surface from the geometry,
  and it agreed with the brief.

## Thickness

The block is 20 and the servo cap 19.5. Both faces of each part are mating or show faces, so each is faced (skill,
2026-12-09: face both sides). The spare thickness is split: the top takes at most 0.5, and the bottom takes the rest,
down to the part's lowest face. No face is faced less than 0.2 (`FACE_MIN`).

| Blank | Block: top / bottom facing | Servo cap: top / bottom facing |
|---|---|---|
| 21.5 | 0.5 / 1.0 (default) | 0.5 / 1.5 |
| 21.0 | 0.5 / 0.5 | 0.5 / 1.0 |
| 20.5 | 0.25 / 0.25 | 0.5 / 0.5 |
| 20.4 | 0.2 / 0.2 (built and checked) | 0.45 / 0.45 |
| 20.0 | refused | 0.25 / 0.25 (default) |

## Reach

T20's flutes are 17, and it sticks out 20.
- **Block:** the deepest cut is 16.4 from the front's Z0. From the back it is 15.0 for the floors and 17.0 for the
  outline, which is 16.0 below the faced back.
- **Servo cap: its pocket is 18.3 deep from the faced top** (19.5 tall with a 1.2 floor), so 18.55 below Z0 on a
  20 blank. That is 1.55 past the flutes. The plain shank is the same 3.175, and it runs in the slot the flutes have
  already cut, level by level. The collet nut passes 1.45 over Z0, and the check finds the wood at least 1.6 under it.
  The header says so: keep everything near the blank below Z0. This can't be done from the other side: the pocket's
  floor closes it. The cure would be a design change, a thicker floor or a shorter cap, which is not mine to make.
  The limit is `REACH_SHANK` (18.9) in `oak_nc.py`, and nothing else uses it.

## The seam

The two sides' outlines overlap by 2 (each runs 1 past the other's end, Kai's compression-bit rule).
- **Most parts:** the seam is in the middle.
- **The block:** the seam sits at 15 from its back. Its boss walls lean out to the plate's edge, so finishing them
  puts the bit's centre outside the outline, in the ring of waste. That is allowed only beside the part's lower
  surfaces, and only to 0.2 short of where the top's outline stopped. So nothing is cut through before the outline
  file, and the seam has to sit above the walls.
  - The top's outline is 6.5 deep (past the up-cut zone). The back's is 16.0 below its faced face, in 5 mm levels.
  - The small part of the tab-end chamfer past the seam gets its rows at the start of the outline file. It opens
    the outline along that end only; the rest still holds the part until the 1 mm steps at the end.

## What is new (`oak_extra.py`), and three things block1's passes miss (kept from 2026-12-09)

- **The bore through an end** (`open_bore`): the servo cap's Ø8.5 breaks out of its end through a 2.9 mouth,
  narrower than T20. So the outline can't reach it, and it is bored as a pocket, with no slug (skill, 2026-12-11):
  1. a helix at r 1.0, 0.3 a turn at F300;
  2. climb circles at r 2.66, 3 mm a level;
  3. one finishing lap at full depth.

  From the top it goes through to 0.5 under the hole's lowest end. From the bottom, the waste under the hole is
  bored up to meet it. **The hole leaves two horns of oak at the end, 1.0 thick and tapering to nothing.** That is
  the design. Expect them to be fragile.
- **Slope rows** (`slope_rows`): a contour finish leaves 0.4 terraces on a 45° face. Drop-cutter rows that run along
  the face's own slope leave about 0.05 with a flat bit. Each region gets rows along X or Y, whichever its slope
  runs along, grown 1 mm into the other so the seam is cut both ways. Rows next to each other are joined at depth,
  0.3 over the higher end, instead of lifting. The walls (steeper than 65°) keep ocl_finish's contours at 0.4,
  every level cut. The skill's "contour both ways" rule is for sculpted surfaces; these are planes, and the rows
  along the slope are the pass that matters.
- **The engraving** (`engrave`): a T2 fill of each polygon. Hatch lines 0.25 apart (inside the 0.3 tip, so the floor
  is flat), then once round the polygon. The tool centre covers the polygon, exactly as the depth maps assume
  (`graphics/engravings/depthmaps.py`, `fill`).
- **From 2026-12-09, still true:**
  - **Hollows that open through the outline** (`open_slots`: the lead slots, the tab recesses). block1's inside pass
    drops them, so they are cleared by offsets from their walls, their mouth carried 3.2 into the waste.
  - **Hole plugs** in the carving model sit 0.005 inside the part's faces, so the floor passes don't steer round them.
  - **`AIR_MIN` 0.05 mm³**, so real small passes aren't dropped as air.

## Checks (`oak_check.py`; run on every build)

The posted files are cut in order into block1's 0.1 mm height map:
- top;
- then, turned, the page, the engraving and the outline;
- compared with the parts as designed, holes and all.

What is checked:
- **Overcut:** from either side, beyond 0.1.
- **Wood left:** on flat faces, over 0.3 on more than 0.5 mm². On the slopes, the same, reported separately.
- **The outline:** cut through all round, with no bridges.
- **Through features:** openings and the 8.5 bore through; no hole through a part where none is designed; every T2
  mark at least 1.0 deep.
- **The engraving** against its own depth map, computed from the json the way the maps are. Allowed: one cell either
  way on the V's flank, where 0.1 of grid is 0.37 of depth.
- **Rapids into wood:** in each file, and in the outline file with the engraving skipped.
- **The bits:** T3's shank; the collet nut's clearance; the deepest each bit goes against its flutes.
- **Travel:** each file inside the blank plus the facing's margin, and the blank inside the Z1.
- **The same run with the zero off** by ±0.5 in X and Y and −0.5 in Z.
- **Load:** every file goes through block1's `feed_by_load.py`, the bottom ones with the files before them.

Results (2026-12-11, the default blanks):

- **`blocks`** (45 × 138 × 21.5, faced 0.5 / 1): problems: none.
  - Overcut: none over 0.05 from either side.
  - Wood left: 95% of the top within 0.005 and of the bottom within 0.138; nothing over 0.3 on more than 0.5 mm². Slopes: 95% within 0.138, worst 0.26.
  - Outline through 100.0%, 0 bridges.
  - Rapids into wood: none in any file, nor in the outline file with the engraving skipped; the zero off by 0.5: none, and no T3 rub.
  - Engraving: every full-depth cell reached, nothing deeper or shallower than its map (one cell of flank allowed), nothing cut outside it.
  - Deepest T20 below each faced surface: top 15.90, page 13.99, outline 16.00.
- **`servo_caps`** (47 × 95 × 20, faced 0.25 / 0.25): problems: none.
  - Overcut: none over 0.05 from either side.
  - Wood left: 95% of the top within 0.005 and of the bottom within 0.126; nothing over 0.3 on more than 0.5 mm². Slopes: 95% within 0.126, worst 0.31.
  - Outline through 100.0%, 0 bridges, the 8.5 bores 100.0/100.0% through.
  - Rapids into wood: none in any file, nor in the outline file with the engraving skipped; the zero off by 0.5: none, and no T3 rub.
  - Engraving: every full-depth cell reached, nothing deeper or shallower than its map (one cell of flank allowed), nothing cut outside it.
  - Deepest T20 below each faced surface: top 18.40, page 16.59, outline 16.36.
- **`caps`** (45 × 138 × 8, faced 0.5 / 0.5): problems: none.
  - Overcut: none over 0.05 from either side.
  - Wood left: 95% of the top within 0.000 and of the bottom within 0.000; nothing over 0.3 on more than 0.5 mm². Slopes: 95% within 0.016, worst 0.05.
  - Outline through 100.0%, 0 bridges.
  - Rapids into wood: none in any file, nor in the outline file with the engraving skipped; the zero off by 0.5: none, and no T3 rub.
  - Deepest T20 below each faced surface: top 0.00, page 5.50, outline 7.15.
- `blocks` on a 20.4 blank (faced 0.2 / 0.2): no problems (`nc/blocks/blocks_check_stock_20.4_thick.json`).
- The servo caps' top: the collet nut stays 1.6 clear of the wood (the check's least clearance).

## Rebuild

```bash
cd hardware/cnc/wing_oak
~/.local/share/crown-cad/bin/python -I oak_prep.py blocks --stock 45 138 21.5    # X across, Y long, thickness as measured
~/.local/share/crown-cad/bin/python -I oak_nc.py blocks                           # about 3 min (OpenCAMLib)
~/.local/share/crown-cad/bin/python -I oak_check.py blocks                        # exits 1 on any problem
~/.local/share/crown-cad/bin/python -I oak_sheet.py blocks
```

The same for `servo_caps`, and for `caps` (the fallback). The prep stops if a part's holes, countersinks, pilots or
bores don't match what it expects (`EXPECT`), so a changed design can't be half cut. The OpenCAMLib results are
cached in `ocl_cache/`.

## Open

- Kai's measured stock sizes for each job.
- **The servo cap's pocket depth versus T20's flutes** ("Reach"). It is built and checked. A design change (floor or
  height) would remove it.
- **The block's back side is the long one.** About half of its page file is not cutting: the wall contours and the
  slope rows are many short passes. A faster 3D finish (fewer lifts) is the next thing to work on.
- The fallback cap's nut pockets still need T9, or pockets widened to about AF 6.1 for T20. Not needed while the
  6061 cap is used.
