# The one 100 x 100 x 10.3 plate: both mounts and the left front cap (2026-12-11)

Kai, about 17:00: "On the 10mm plate ... face it down to 5mm and do the other [cap] ... I've got the one side,
or make the other side."

Reading: the left front cap (`cap_L`, 5.00 thick) comes out of the back half of this plate.
The extra 5.30 comes off the cap's **underside**.
So the cap's front face keeps the plate's own surface.

**Nothing here has run on the machine.** Every file was simulated from the posted G-code.
The results are in `check_cap.json` (the cap files) and the sheets.
The old README is in `superseded/`.

## What goes on the plate

- Front half: both wing mounts with hangers (file 1).
- Back half: the left front cap, turned a quarter turn (files 2 and 3).
- Where each part sits: `layout.json`, drawn in `layout_bottom_left.png` (before a 0.5 shift in X).
- `sheet_side1.png`: the plate front up, file 1 and file 2 cuts, zero, clamps.
- `sheet_side2.png`: the plate rear up after the turn, file 3 cuts, zero, the Z touch-off spot, clamps, the mounts lifted out.
- Back-left corner, after the cap: the left wing leaf (file 4, 2026-12-12). `sheet_leaf.png` draws it.

## The files, in order

| # | File | Side | Tools | Time (estimator) |
|---|---|---|---|---|
| 1 | `nc/plate10_1_FRONT_UP_file1_both_mounts_T1_plate10.30.cnc` | front up | T1 | about 96 min |
| 2 | `nc/plate10_2_FRONT_UP_file2_cap_front_T3_T2_T1.cnc` | front up, not moved | T3, T2, T1 | about 26 min + 3 tool changes |
| 2 | or `nc/plate10_2_FRONT_UP_file2_cap_front_no_engraving_T3_T1.cnc` | (no engraving) | T3, T1 | about 23 min + 2 tool changes |
| 3 | `nc/plate10_3_REAR_UP_cap_facing_underside_freeing_T1.cnc` | rear up, after the page turn | T1 | about 81 min |
| 4 | `nc/plate10_4_REAR_UP_file4_ALL_IN_ONE_left_leaf_T1_T3_then_T1_outline_LAST.cnc`: the left leaf, see "File 4" below | rear up, where file 3 left it | T1, T3, T1 | about 42 min + 3 tool changes |

The Carvera's own times run longer.
Files 2 and 3 are written by `cap_nc.py`; it runs the checks (`check_cap.py`) and draws the sheets (`sheet_cap.py`).

```
~/.local/share/crown-cad/bin/python -I hardware/cnc/plate10_100x100/cap_nc.py --plate-t 10.30 --plate-x 100.0
```

It rebuilds in about 2 s with `--no-check`; the full check takes about 95 s and rewrites `check_cap.json` and both sheets.

### File 1: the mounts (unchanged here)

Built by `mounts_nc.py`. Run it first. Leave the plate clamped and taped where it is.

### File 2: the cap's front side

- Same setup, same zero as file 1. Do not re-zero XY. Z0 = the plate top = the cap's front face.
- T3: the 1.0 top chamfer round the outline.
- T2: the fan engraving (optional: use the other file to skip it).
- T1: the outline channel, 4.4 wide, to Z-4.00, its finishing lap, then laps at the finished size to Z-4.20 and Z-4.40.
- These are the reviewed `../wing_alu5/nc/cap_L/cap_L_2a`, `2b` and `2c` moves.
  Every X moved by the blank width (46.7), then turned and placed as `layout.json` says.
  `2c` stops before its laps to Z-4.60, -4.80 and -5.15.
- `cap_nc.py` reads the new file back and proves every move is the reviewed one, turned. It refuses to write otherwise.
- After it: lift out the two freed mounts. Unclamp, peel the plate off the tape.
  **Deburr the front-face edges of the channel and the mount holes flat**, then clean both faces.
  On side 2 those edges sit on the tape: a burr tilts the frame and changes the skin and freeing depths.

### The page turn

Turn the plate like a page: left and right swap, **the front edge stays the front**.
A point at X on side 1 is at PLATE_X - X on side 2. Y does not change.

### File 3: the cap's rear side (T1 only)

- XY0 = the front-left corner **as the plate now lies** (it was the front-right corner).
- Z0 = the rear face, now up. **Touch off with the clamps on and tight**, at X16 Y77 (left of the cap; the header
  gives it). Clamping presses the plate into the fresh tape, so a Z0 taken before clamping can be off by the tape's give.
  The spot is uncut on both faces for 3 mm round, 8.5 from the nearest cut and 9 off the back band (`check_cap.json`, "touch_off").
- a. **Facing pocket** to Z-5.30, the cap's underside.
  The pocket is the cap outline grown out to the channel's outer wall.
  3 levels of 1.77. Each level: a ring round the pocket as a slot, ramped at F500,
  then 75 loops 0.25 apart going inward at F690.
  Level 1's ramp starts at Z0.5, the plunge height, and runs 12 laps of 0.19, air included, then one flat lap.
  Levels 2 and 3 ramp 9 laps of 0.196 from the floor above, then one flat lap.
  The check reads each ring lap's cut from the posted file (`facing_ring_cut_per_lap`): no lap cuts more than 0.196.
  (Until the review on 2026-12-11 level 1 ramped Z0.5 to Z-0.20 in its first lap, so its second lap cut up to 0.34.)
  The loops go clockwise and anticlockwise in turn (as the mount's web rows zigzag).
  Each loop is stepped into over 4 mm of the long straight side, so the side cut grows gradually.
- b. **Underside features**: the reviewed `cap_L_1` moves (two nut pockets, their blind holes, the lightening pocket),
  turned onto the rear-up plate and 5.30 lower. Safe and travel heights stay over the plate.
  Proved by reading back, like file 2.
- c. **Freeing laps, last**: 0.15 outside the finished outline, 5 laps of 0.18 at F500, Z-5.30 to Z-6.20, then one
  flat lap. They break into the channel cut from the front. The cap then lies on the tape.
- After: lift the cap. **If it does not lift, do not lever it**: a sliver of 0.10 or less is left in the bottom of the
  freeing slot (see "How much margin the freeing has"). Score it through with a sharp knife along the slot, then lift.
  File the small lip off the underside edge (0.15 wide, 0.60 to 0.80 tall). Deburr. Nuts in with Loctite 638.

## Holding

**Side 1 (files 1 and 2):** tape under the whole plate, pressed down.
Front clamps: toes no more than 6 in from the front edge (Y 0 to 6).
Back clamps: toes no more than 14 in from the back edge (Y 86 to 100).
No clamp taller than 8 over the plate (the collet nut is 20 over the bit's tip).

**Side 2 (file 3):** **fresh tape** under the whole frame, including under the cap's front face, pressed down hard.
At the end the tape is all that holds the cap.
The same front and back bands. The front band now holds the strip in front of the mount holes.
The mounts are gone by now, so the frame round them is only the front strip, 2.5-wide side strips and 1.5 webs.
**No clamps on the left or right edges**, on either side: there is only 2.32 (cap channel) and 2.5 (mounts) of metal there.
Touch off Z0 after the clamps are on (see File 3).

Where the cuts are (from `check_cap.json`, "extents"):
- file 1 stops at Y 8.0 at the front: 2.0 off the front band.
- file 2 cuts Y 40.3 to 82.9; file 3 the same in Y: 3.1 off the back band.
- Every cut stays 2.0 or more off both bands, on both sides.

## What to measure before file 3

1. **Plate thickness**, at several points. The facing depth is thickness - 5.00. Off by more than 0.03: rebuild with `--plate-t`.
   The tight 0.03 is for the freeing margin: see "How much margin the freeing has".
   The skin (0.60 to 0.80) does not change with thickness: the front channel is cut from the front face.
   A plate thinner than built makes the cap thinner by the same amount.
2. **Plate width in X**, the side that gets turned. Off by more than 0.10: rebuild with `--plate-x`.
   This sets where file 3 finds the cap after the turn. See "A page turn that is off".
3. Look at the front-left corner you will zero on (the old front-right corner): square and clean.

## Why it is built this way

- **Front first.** The front face is the one that shows. It keeps the plate's own surface,
  and the chamfer and engraving are cut while the plate is still solid and flat on the bed.
  The facing then comes off the hidden underside.
- **Why the skin.** File 2 stops 0.60 to 0.80 short of the cap's underside, so the cap stays joined all round
  while the plate is turned and while file 3 faces it and cuts the pockets.
  File 3 faces to Z-5.30 and never deeper: the front channel's floor is at rear Z-5.90 at its deepest.
  The skin only goes in the freeing laps, last.
- **Why the skin is 0.60 to 0.80, and why the freeing goes to Z-6.20, not Z-6.00.**
  `2c`'s lap to Z-4.40 is a ramp: it starts at Z-4.20 and only reaches Z-4.40 at the end of the lap.
  Without the reviewed laps after it, the channel floor slopes from Z-4.20 to Z-4.40 round the cap.
  Freeing to Z-6.00 left the cap joined (the check caught it).
  So file 3 frees to Z-6.20: 0.10 past the shallowest floor. File 2 stays exactly the reviewed moves.
  The lip on the underside edge is 0.60 to 0.80 tall for the same reason.
- **How much margin the freeing has.** The freeing laps go 0.10 past the shallowest point of the front channel floor.
  A plate thicker than built moves the rear cut up by the same amount, and a side 1 touch-off that was high makes the
  front floor shallower. Together, 0.05 of each would use up the whole 0.10 and leave a sliver joining the cap.
  So the rule is: rebuild if the thickness is off by more than 0.03. Touch off carefully on both sides. If the cap still
  does not lift, score the sliver with a knife.
- **Why 0.15.** The page turn puts the rear cuts where PLATE_X says the cap is.
  If the plate width is a little off, rear laps at the finished size would cut a step into the cap's edge.
  0.15 out, a small error only changes the lip, which is filed off.
- **The facing strategy** is the mount's reviewed web step (`../wing_mount/mount_nc.py`):
  a ring cut first as a slot, then passes that each take a thin side cut.
  Here the passes are loops inward from the ring, because the pocket is closed and convex.
  Each level is 1.77 deep (the preset caps it at 1.9).
  The check measures the side cut on every loop of level 1 (`feed_load`): the widest, over 1 mm of travel, is 1.2 x
  the step, at the step-ins. So the step is 0.25: 1.77 x 0.29 = 0.51, under the mount's 1.66 x 0.32 = 0.53.
- **The pocket's wall** is the channel's outer wall, so the freeing laps run on a faced floor.
  The wall is scrap and is not finished.

## A page turn that is off

If PLATE_X is wrong by 0.3, everything in file 3 lands 0.3 off in X against the cap.
`check_cap.json`, "page_turn_off_by_0_3", simulates both directions. What happens:
- The facing still covers the whole cap (its wall is 4.5 outside the outline), so the cap is still 5.00 thick.
- The nut pockets, holes and lightening pocket move 0.3 against the outline and the engraving.
  The reviewed cap left 2.5 or more between them and the outline, so nothing breaks out.
- The freeing laps move 0.3: on one side they cut 0.15 into the cap's underside edge, up to 0.9 tall
  (a small step, to the bottom of the freeing laps); on the other side the lip is 0.45 wide.
  The simulation reads the step 0.18 wide (one 0.05 cell).
- The cap is still freed.

## Checks (`check_cap.json`)

- **Proofs:** every turned move matches the reviewed one (files 2 and 3), worst difference about 1e-14.
- **Side 1:** files 1 and 2 on a 0.05 height map of the plate, front up. Least gap from the cap's cut to a mount's cut: 1.84.
- **Side 2:** the plate turned; each column holds metal between the front cuts and the rear cuts, so the skin is seen.
  File 3 runs section by section; after each the cap is tested for being one piece with the frame.
- **The finished cap** against `cap_L.step`: overcut, metal left, the faced floor, the cap thickness,
  hole and pocket positions and depths, the engraving against the lightening pocket.
  Also cell by cell against the reviewed cap job simulated in its own blank.
- **Zero off** by 0.5 in X, in Y, Z 0.5 low and combinations: no rapid reaches metal, no plunge into metal
  (the library's audit, on an uncut plate: the most metal either side can have).
- **Feed load**, **clamp bands**, **extents**, **X and Y never negative**, **comments plain**.
- **The facing ring's cut on every lap**, read from the posted file: at most 0.189 on level 1, 0.196 on levels 2 and 3.
- **The side 2 touch-off spot**: uncut on both faces and on the frame within 3 mm, clear of the bands.
- Result of the last run: no problems. The cap stays joined after side 1, the facing, the features and freeing laps
  1 to 4, and is free after lap 5. It is 5.00 thick, holes 2.99 and nut pockets 1.90 deep where the STEP has them,
  and matches the reviewed cap job cell for cell inside its outline.

## Other files here

- `ncgeom.py`, `mounts_nc.py`, `layout.json`, `layout.py`, `layout_png.py`: the layout and file 1.
- `what_fits.*`: the 10:55 packing estimate. History.
- `superseded/`: the old READMEs.

## Kai's plate as measured (2026-12-11)

- **Width, left to right: 101.8** (Kai: "101.7, 101.8, 102. But at the base, I would put it at 101.8"). Files 2 and 3
  were rebuilt at 18:25 with `cap_nc.py --plate-t 10.30 --plate-x 101.8`; `check_cap.json` lists no problems. File 2's
  moves are the same as the 100.0 build (only file 3 depends on the width). The 100.0 build is kept in
  `superseded/built_for_width_100.0_2026-12-11/`.
- **Thickness: 10.3**, told to another session with one decimal. File 3 needs it to 0.03: measure it with calipers
  when the plate comes off for the turn, and rebuild if it is not 10.27 to 10.33.
- File 1 (the mounts) does not depend on the width: it measures from the front-left corner and stops at X 97.5.
- File 1 passed its own independent check at 17:50 (the two reviewed single-mount programs, turned and moved, move for
  move). Files 2 and 3 were built, independently reviewed and fixed by 18:15.

## File 4: the left leaf in the back-left corner (2026-12-12)

Kai, 2026-12-12: "note i am also missing 1 leaf". Then: "Can you also add the other? I can't remember what it's called.
It's like a flat strip. It's got 4 countersunk holes and a big hole. Can you is there can you use the rest of the 10mm
plate and see if you can mill it? It's tight, but it should just about be doable, bearing in mind that there's no clamps.
The toolpaths can go into where it's already been cut, and that it's being taped from the bottom. Can you put that in a
corner as well? That would be good."

**Nothing here has run on the machine.** The files were simulated on the plate as files 1-3 left it.

Kai's later message the same day ("The U-shaped parts came out okay ... But everything else seems pretty not great")
was about the PLA print from the night before (`../../print/plate_1212b/README.md`), not about this plate. The
reviewers read it as possibly about the machined parts and asked to check first; the hub took it out again. Before
running, the first header line still says to look at the back-left corner and the tape.

### The reading

- The flat strip is the **left wing leaf**, `hardware/cad/wings/step/left/leaf_alu_L.step`.
  The right leaf was cut in aluminium on 2026-12-11. The printed left leaf is a stand-in.
- It is a flat 41 x 16 x 3.6 strip of 6061 with a 4.1 sleeve bore, a 12.4 window (the big hole) and
  **three** 3.4 holes, each with a 90 degree countersink 6.8 across on the top face.
  Kai remembered four. The STEP has three.
- The leaf's underside is the plate's front face, already on the tape. Its top is faced down from the rear face.
  So 6.70 comes off over the leaf (10.30 - 3.60), and the countersinks are cut on that faced floor.
- The operations are the reviewed leaves job's (`../wing_alu5`, job `leaves`):
  - the bore, holes and countersinks, unchanged;
  - the window and the outline channel, move for move. Only their finishing laps' entries differ: see
    "What the reviews changed". `leaf_nc.py` (`prove_ops`) generates the library's version too and compares them
    line by line;
  - the freeing laps run at the finished size, as the library's, but each goes down on the arc round the leaf's
    front-left corner and the ramps stop 0.10 over the underside until the last lap (see "What the reviews changed");
  - the facing is new, because this facing is a 6.7 deep pocket.
- The page turn maps side-1 X to 101.8 - X, not 100 - X: the plate measured 101.8 and file 3 was built for that.

### Where it sits and why

- **Back-left corner, not turned: X 1.00 to 42.00, Y 83.00 to 99.00.** The long side runs along X, against the back edge.
- `leaf_nc.py` rebuilds the plate as files 1-3 left it and tries every corner both ways (`check_leaf.json`, `corners`).
  The leaf's whole footprint must sit on full 10.3 metal.
  - Back-left, long side along X: fits, 3.8 from the nearest metal that is not full thickness (the cap's ring).
  - Back-right, long side along X: fits, but only 0.15 from the cap's ring, and it would hang on the measured width.
  - Long side along Y: fits nowhere. It would cross a mount hole or the cap hole.
  - Front corners: the mount holes are there.
- 1.0 of plate is left outside the leaf's left and back edges. So both edges are machined, not the plate's own edges.
  The outline channel takes that 1.0 strip away.
- Turn 0 and turn 180 fit the same: the leaf is a plain rectangle. Turn 0 keeps the STEP as drawn: the bore at X8 Y91,
  the window at X32 Y91.
- The facing pocket is the leaf grown by its outline channel and a 0.55 margin past the channel's outer wall: 5.075 in
  all. It is open at the left and back edges.
  Its front-right corner breaks into the 1.0 thick ledge that file 3 left round the cap hole. Kai said that was fine.
- Why the leaf is not moved in so that nothing passes X0 (a review offered that): the pocket's left wall would be a fin
  0.1 to 0.7 wide and up to 10.3 tall, and the pocket would cut further into the cap's ring. So the L bracket comes
  off instead (see "Holding").

### The files and times

The side is one setup. **Run the all-in-one.** The split files sit beside it, for a tight sleeve.

| File | What | Tools | Time (estimator) |
|---|---|---|---|
| `nc/plate10_4_REAR_UP_file4_ALL_IN_ONE_left_leaf_T1_T3_then_T1_outline_LAST.cnc` | 4A then 4B, the same moves | T1, T3, T1 | 41.6 min + 3 tool changes |
| `nc/plate10_4_REAR_UP_file4A_left_leaf_face_bores_window_holes_csk_T1_T3.cnc` | facing, bore, window, holes, countersinks | T1, T3 | 29.4 min + 2 |
| `nc/plate10_4_REAR_UP_file4A2_OPTIONAL_open_sleeve_bore_to_4.14_T1.cnc` | only if the sleeve is tight: opens the bore to 4.14 | T1 | 0.7 min + 1 |
| `nc/plate10_4_REAR_UP_file4B_left_leaf_outline_LAST_T1.cnc` | the outline, LAST: frees the leaf | T1 | 12.2 min + 1 |

- **The sleeve test.** The all-in-one stops at the tool change back to T1, before the outline. Push the 4 x 0.45 brass
  sleeve into the bore there, then **take it out again**. If it turned freely, load T1 and carry on. If not, stop and
  run 4A2 with the sleeve out (its helix would cut a sleeve left in). Try the sleeve again, take it out, then run 4B.
- `leaf_nc.py` proves the all-in-one is 4A then 4B, move for move. The Carvera's own times run longer.
- **The facing: 4 levels of 1.675.**
  - Each level first cuts the pocket's wall as a slot. The slot runs from the air off the left edge, along the front
    wall, round the corner and up the right wall into the air past Y 102.5. It steps down only at those two ends,
    with the bit's edge 0.85 off the plate.
  - Level 1's slot starts in the air at Z0.5: 12 passes of 0.181. The first two cut nothing if Z0 is right.
    Levels 2 to 4: 10 passes of 0.1675.
  - Then 62 rows 0.363 apart run along X at F690, from Y 104.59 forward. The first row's edge runs at Y 103.0, 0.5 past
    a 102.5 plate, so it cuts nothing even with the Y zero 0.5 forward. Each row takes one step.
    They turn in the air at the left and inside the slot at the right. So no row ever slots full width.
- **The outline (4B):** the 4.4 wide channel, 0.2 a lap, down to 1.0 over the bed; the finishing lap, entered along an
  arc; then 6 freeing laps at the finished size.
  - Each freeing lap goes down on the 2.5 long arc round the leaf's front-left corner, then runs flat round the rest.
  - Five go down 0.18 each, to Z-10.20. That leaves 0.10 of skin all round under the slot, so the leaf stays joined.
  - The sixth goes down to Z-10.45, 0.15 into the tape, and takes that skin. The leaf comes free near its end, on the
    front edge with the bit at X 3.2, 2.2 before it steps off.
  - That holds for a plate up to 0.09 thinner, or Z0 touched up to 0.09 low, and up to 0.10 thicker or high: the bit
    then runs 1.5 to 3.1 on along the free leaf.
  - With 0.10 or more low, the leaf comes free at the end of lap 5 and the bit runs the whole last lap round it, 125.
    With 0.3 low it runs two laps, with 0.5 low three. The leaf is then that much too thin anyway. The header says to
    watch the freeing laps and feed hold if the leaf moves.
- Rebuild:

```
~/.local/share/crown-cad/bin/python -I hardware/cnc/plate10_100x100/leaf_nc.py --plate-t 10.30 --plate-x 101.8 --plate-y 100.0
```

It takes about 110 s with every check. It writes the programs into `.stage_leaf/`, checks them there, and moves them
into `nc/` only if every check passes. A failed rebuild puts no program in `nc/`, moves any older file 4 into
`superseded/`, and lists the problems in `check_leaf.json`. `.stage_leaf/` also keeps the sheet's arrays.

### Zero and touch-off

- **X0 Y0: the plate's front-left corner as it lies, rear face up.** That is the same corner and zero as file 3.
  If the plate has not moved, keep that XY zero.
- **Z0: the rear face, now up. Touch off at X55 Y91.** That is uncut rear face with nothing cut under it.
  It is 7.95 from the nearest cut and 9 from the back edge. File 4 cuts nothing within 7 of it.
- **File 3's back clamps pressed along that edge** (toes Y 86 to 100). A toe dent or a raised burr at the spot moves Z0,
  and the leaf's thickness with it. So wipe the spot and feel it first. If it is not clean and flat, touch off at
  **X70 Y91** instead: also uncut, 8.2 clear. The header says this.
  The only uncut spots 7 clear outside every clamp band are in the front strip, near X7 Y12, 80 from the leaf.
- Do not use file 3's spot, X16 Y77: it is now 0.9 from the leaf's pocket wall.
- Side 1's back clamps pressed on the front face under the leaf too. A toe mark may show on the leaf's underside.

### Measure first

1. **The thickness**, to 0.03. The leaf comes out as thick as the plate is less 6.70.
   Off by more than 0.03: rebuild with `--plate-t`.
2. **The length front to back, Y: check with a rule that it is 99.5 to 102.5.** It has never been measured, and the
   width measured 101.8 on a nominal 100. Measure along the left edge, X 0 to 4: that strip is whole from front to back.
   The facing's rows start, and its wall slot steps down, past Y 102.5. So the files are right for any length from
   99.5 to 102.5. The checks simulate both ends of that range. Outside it, rebuild with `--plate-y`.
3. Look at the back-left corner: **X 0 to 47, Y 81 to the back edge must be whole and flat**, with nothing standing
   above the rear face. In front of that, the cap's ring reaches Y 80.6 at X 37 to 48. That is expected.

### Holding

- **Tape only, no clamps.** The plate stays on the fresh tape file 3 was run on. Press it down.
- **Take every clamp off, file 3's back clamps too, with their studs and step blocks.** The bit runs to Y 106.53,
  behind the back edge. A stud left in the bed hole 5 behind the back edge is hit by the facing's rows and by the
  channel (`check_leaf.json`, `l_bracket`, the two stud runs).
- Nothing may sit on the plate.
- **The L bracket.** The bit runs 4.03 past the plate's left edge, down to Z-6.70, in the facing. It runs 3.53 past it,
  down to the bed, in the outline. So **if the plate's left edge is against the L bracket, or the bracket is within
  4.6 of it, unbolt the bracket and take it away before running, without moving the plate.**
- Nothing else may stand within 4.6 of the left edge, or within Y 107.1 of the front edge, higher than the plate's
  underside. Y 107.1 is 7.6 behind the back edge of a 99.5 plate, 7.1 behind a 100.0 one. The front and right edges
  are not reached. Those figures allow for the XY zero being 0.5 off.
- When the leaf comes free, about 495 mm2 of its underside is on the tape (the STEP's figure; the 0.05 grid counts
  497). The reviewed 5 mm leaves had about 490. The frame keeps 3873 mm2 on the tape after file 4 (4784 before).
- The leaf stays joined to the frame through 4A, the channel and freeing laps 1 to 5: 0.10 of skin is left all round
  after lap 5. The sixth lap frees it, near its end.
- If it does not lift, do not lever it: a skin is left, from a plate thicker than built or Z0 touched high.
  Score it through along the slot with a knife. The AFTER line says so.

### What the reviews changed (2026-12-12)

Two independent reviews, machine safety and geometry/stock, read the first build: `review/`. Every finding was
reproduced first (scripts in the session scratchpad), then fixed in `leaf_nc.py`, and each class now has a check.
Run on the files as first posted, the new checks list 10 problems. On the files now posted they list none.
- **The L bracket.** With the plate in the bracket, the facing's level 4 and the whole outline would cut into the
  bracket's left arm. The header said "4.1", which also left no room for a zero 0.5 off. Now the HOLDING line names the
  bracket, says to take it away, and gives 4.6. Check: the skill's `fixture_check.py` on the all-in-one and 4A2. It must
  be clear with the bracket 4.6 off, the zero 0.5 towards it, the bracket 5 and 12 tall. With the plate in the
  bracket's corner it lists 5 bracket issues, recorded as the reason.
- **The plate's length in Y.** At 101.8 the first row of every facing level cut 4.9 times the preset, and the wall
  slot stepped down 0.95 into metal. From 101.1 up, the README had understated this. Now the rows start, and the slot
  steps down, past 102.5, at a cost of about 2.4 min. Check: the whole run simulated on 99.5 and 102.5 plates as well.
  The rows stay at 1.03 times the preset, the step-downs 0.85 off the plate, the rapids 1.31 clear (in 3D; the 2.0
  given here first was a height, see the recheck). There are no plunges, the leaf is free only at the end, and nothing
  is cut outside the pocket.
- **Z0 touched off low.** Level 1's first slot pass had no air above it: with Z0 0.5 low it was a 0.67 slot. It now
  starts at Z0.5. Check: every slot pass read from the file with Z0 0.5 low takes at most 0.181. The level 1 rows are
  then 1.34 times the preset; 1.5 fails.
- **The last freeing lap.** The library's last ramp went from Z-10.10 to the tape in one lap and took up to 0.285 of
  metal. Its flat lap then ran 57 mm on round the free leaf. Then: five ramps of 0.2 down to the plate's underside,
  then one flat lap into the tape. Same lap count, same time. Checks: no freeing lap takes more than 0.200 in any
  column. The leaf came free during the flat lap's last move, 4.7 before the bit stepped off (3.0 to 3.4 on the
  rechecks' grids), but only at the exact thickness and Z0: **changed again by the recheck**, below.
- **Straight entries at F1200.** Both finishing laps (the window, the leaf's outline) moved straight into a full-depth
  wall. Now each enters along a quarter arc of 1.0 from the cleared side, at F600. That arc's outer edge runs 2.6 times
  faster than its centre, so at F1200 it was still 2.4 times the lap. Check: each finishing section is swept on a 0.02
  grid and its removal rate measured over every 0.2 of travel. The entry must stay under 1.5 times the lap's median.
  It is 1.22 (window) and 1.09 (outline); the straight entries were 4.60 and 3.35.
- **The touch-off spot** is where file 3's back clamps pressed. The header now says to wipe and feel it, and gives
  X70 Y91. Check: both spots uncut and 7 clear at the end, and the header must give the second spot whenever the first
  is in a clamp band.
- **Wording.** File 3's touch-off was X16 Y77, not X15. The pocket margin is 0.55, not 0.5. The tape figure is one
  number now, 495. The region to look at is X 0 to 47, Y 81 up: the old "X 0 to 48, Y 77 to 100" included the cap's
  ring. Check: that box is computed from the plate's state and must hold no metal that is not full thickness.
- **Thin scrap where the pocket meets the cap ring.** Confirmed, and no change made. A knife edge of full-height scrap
  tapers below 0.3 wide at X 38.1 to 38.65, Y 77.7 to 77.9, 0.08 mm2 of it. There are ledge slivers at Z-5.30 of
  0.155 and 0.11 mm2. Expect a burr there. Check: every piece of scrap narrower than 0.3 left standing over the leaf
  top is listed; one over 0.5 mm2 fails.
- **Kai's "pretty not great"**: about the PLA print, not this plate (see the top of this section). No change to the cuts.

#### The recheck (2026-12-12, afternoon)

Two more independent reviews replayed the files posted at 13:04: `review/leaf_recheck_replay-safety_2026-12-12.md`
and `review/leaf_recheck_geometry-fixes_2026-12-12.md`. They found 12 minor issues; their first findings are the same
one. Each was reproduced first, with a replay that shares no code with `leaf_nc.py` (`fsim.py`, `free.py` and
`repro_misc.py` in the session scratchpad, on the geometry recheck's plate state, and `fixture_check.py`). Then it was
fixed in `leaf_nc.py`, and each class now has a check. The rebuild passed every check. The replay review's own
simulator then gave the same on the new files.

- **The leaf came free early with Z0 a little low or the plate a little thin.** (Both rechecks' finding 1.)
  - The five ramps went down to the plate's underside, each deepest at its lap's end on the front edge. So the skin was
    thinnest just where the flat last lap ended, and any error freed the leaf before that.
  - Reproduced, the bit's run along the free leaf: 3.4 as built; 22 with the plate 10.27; 34 with Z0 0.05 low; a whole
    lap, 125, with 0.1 low; three laps, 374, with 0.5 low.
  - Changed: each freeing lap now goes down on the arc round the leaf's front-left corner and runs flat round the
    rest. The ramps stop 0.10 over the underside (five of 0.18), so the leaf stays joined by 0.10 of skin all round.
    The last lap goes down to Z-10.45 on the arc and takes that skin flat, so the leaf comes free at its end for any
    error up to 0.09 low. Same lap count, same time.
  - Not taken: the replay review's other choice, freeing laps 0.03 to 0.05 outside the finished size. The bit would
    never touch the free leaf at any Z0, but every edge would keep a lip of that width on its bottom 1.0 to file off.
    Say if you want that instead.
  - Not taken either: the geometry review's "run the last lap the other way round". On the left and back, the slot
    takes the whole 1.0 strip to the plate's edge, so the skin there joins the leaf to nothing. Replayed on the files
    as posted with the last lap reversed, it cut the front and right first and freed the leaf on the right side, at
    Y 98.4, then ran 65 on round the back and left.
  - A first try went down along the whole left side, 21 long. Its last lap left a flap of skin, up to 0.1 thick, on the
    leaf's bottom left edge out to the plate's edge. The rebuild listed 10 problems for it, among them metal past the
    leaf's outline (`outline_not_through_cells`, 102 cells) and a leaf that never came free. On the 2.5 corner arc, all
    the plate the way down sweeps is cut again at full depth when the lap ends there or runs up the left side.
  - Check: the freeing laps replayed with the plate's underside moved from 0.10 lower to 0.09 higher: a thicker or
    thinner plate, the same for these laps as Z0 that much high or low (`freeing.band`). The leaf must stay joined until
    the last lap and come free in it, with the bit running at most 6 on. It runs 1.5 to 3.1.
  - Beyond the band, for the record: 0.10 low, free at the end of lap 5, 125 on; 0.2 low, 126; 0.3 low, lap 4, 250;
    0.5 low, lap 3, 374; 0.15 high, still free at the end; 0.5 high, a skin is left (the AFTER line).
- **The flat lap stepped straight down into metal with Z0 high.** (Replay finding 4.) Its `G1 Z-10.45` took 0.15 of
  skin with Z0 0.5 high (1.04 mm3), and 0.03 with the plate 10.33.
  - Now no lap steps down: each starts where the one before ended, at that depth, and goes down on the arc.
  - Check: the zero-offset audit also runs Z0 0.5 and 0.15 high. No feed plunges into metal in any of its 11 offsets.
  - With Z0 0.15 high or more, the last lap takes 0.25 across the slot's full width on the right and front: 1.26
    times the slot preset. That is the price of keeping 0.10 of skin; before it was 1.15 to 1.2.
- **Level 1's first row with every tolerance stacked.** (Replay finding 2.) The first row's edge ran at Y 102.537,
  0.037 past a 102.5 plate.
  - With that plate, the Y zero 0.5 forward and Z0 0.5 low, the row took 0.463 x 2.175 = 1.0 mm2, 1.66 times the
    preset (the review's grid: 1.61).
  - Now the rows start at Y 104.59, the first row's edge 0.5 past the longest plate. It is an air row even with the
    zero 0.5 forward. That adds one row a level but no time: the last row now ends at the left, so a level no longer
    ends with a 48 long diagonal back to the slot.
  - Check: level 1 read from the file on a 103.0 plate (`feed_load.stacked`). The rows are 1.03 times the preset with
    Z0 right and 1.34 with Z0 0.5 low, the same as the Z0-low case alone. The replay review's simulator gives 1.43,
    unflagged.
- **T3's shank passes 0.04 over the faced floor.** (Replay finding 3.) Confirmed: on the 1.50 pass (all-in-one line
  1296) the cone's top is at Z-6.66, and the shank reaches 0.04 past the 6.8 rim.
  - No change. A T3 length error of more than 0.04 deep would scuff a ring just outside the rim.
  - Check: T3's shank judged in 3D against every column its move left uncut (`T3_shank_3d`): 0.040, and 0.041 under
    every zero offset. The 0.10 radial figure is the 1.70 pass, inside the countersink.
- **The header lines ran to 750 characters.** (Replay finding 5.) Every comment over 250 is now wrapped into plain
  comment lines, the later ones starting `...`. Check: no line over 250 in any file (`rules`). The longest code line
  is 41.
- **The sleeve test never said to take the sleeve out.** (Replay finding 6.) 4A2's helix would cut a sleeve left in.
  The all-in-one's tool-change line, 4A's last header line and 4A2's first now say TAKE THE SLEEVE OUT. Check: the
  headers' words (`header_words`).
- **The window's speed change was made with the bit against the roughed wall.** (Replay finding 7.) It is now made at
  the lead-in's start, 0.74 clear (all-in-one line 993).
  - Check: every speed change made with the bit at the work is judged where the bit stands, like a rapid: at least 0.3
    clear in 3D (`speed_changes`).
  - `prove_ops` now compares the spindle lines apart: the same speeds in the same order as alu5_lib.
- **The README overstated the rapid clearance.** (Geometry finding 2.)
  - The 2.0 was the height over metal within 0.3 of the bit, which leaves out the plate's edge beside the step down in
    the air.
  - In 3D the least is 1.31, all-in-one line 48: `G0 Z1` at X-2.4375 Y79.5125, 1.0 over the rear face and 0.85 off
    the left edge. With the zero 0.5 off it is 0.99 (Z0 low), 1.06 (X0 right) and 0.61 (both).
  - Check: every rapid is now judged by its 3D clearance (`rapids`), in the zero-offset audit too. The count: 29
    judged, 22 straight lifts, and 11 that do not move (the 7 `G0 X1 Y81.2625` between the freeing laps, and each
    `G0 Z20` after a tool change).
- **The back keep-out held for a 100.0 plate only.** (Geometry finding 3.)
  - It is now given from the front edge, Y 107.1, which holds for any length, and as 7.6 behind a 99.5 plate.
  - "Measure first" now says to check the length with a rule, along the left edge.
  - Check: the stated keep-out must cover the reach behind the shortest plate plus 0.5 (`back_keep_out`).
- **The HOLDING line named the L bracket but not file 3's back clamps.** (Geometry finding 4.)
  - Confirmed with the skill's `fixture_check.py`: an M8 stud in the bed hole at 34,120 or 10.5,120, 5 behind the
    back edge, is hit by the facing's rows and by the channel.
  - It now says to take every clamp off, file 3's back clamps too, with their studs and step blocks.
  - Check: two stud runs for the record (`l_bracket`), and the headers' words.
- **Nits.** (Geometry finding 5.)
  - The header now rounds the reaches up, 4.03 and 3.53, as here.
  - The lead-in ratios: this check gives 1.22 (window) and 1.09 (outline) on its 0.02 grid; the recheck's 0.01 grid
    gives 0.91 and 1.00. Both are under 1.5.
  - The 0.0025 mm2 speck is one cell of this check's 0.05 grid. The recheck's grid has none.

### What the checks found (`check_leaf.json`)

No problems.
- **The leaf** against `leaf_alu_L.step`, placed: 3.60 thick on its faced top. No overcut. Nothing left that T1 could
  reach. The outline and every opening are through. The bore is 4.10, the window 12.40, the holes 3.39 (the grid).
  Every opening is where the STEP has it.
- **The countersinks**: 0.10 left at the bottom of each, and 0.036 over at most.
  That 0.1 ring is the reviewed leaves' lip: T3's cone is 1.54 and the countersinks are 1.7 deep.
  The AFTER line says to open them by hand if a screw head 0.1 proud matters.
  They also break out 0.4 through the long edges, as the STEP has them. File the knife edge there.
- **Nothing else cut**: no cell outside the facing pocket loses metal.
- **Loose pieces at the end**: the leaf, and one 0.0025 mm2 speck. The speck is one 0.05 cell where the pocket's round
  corner ends the cap ring's ledge.
- **Rapids**: 29 judged in 3D against the metal at that moment. The least clearance is 1.31, all-in-one line 48
  (`G0 Z1` beside the left edge). The 22 straight lifts out of the bit's own cut are not judged (Kai's 2026-12-12 rule
  allows them), nor the 11 rapids that do not move.
- **Speed changes**: the four made with the bit at the work are 0.74 (the window's, line 993) and 2.5 or more clear.
- **Freeing**: laps 1 to 5 take 0.18 in any column; the last takes 0.10 on the frame side and 0.20 at most in a column.
  The leaf comes free on the last lap's front edge (all-in-one line 1851) with the bit at X 3.25, 2.2 before it steps
  off. Over the band, 0.10 high to 0.09 low, it comes free in the last lap with the bit running 1.5 to 3.1 on.
- **Feeds**: XY at most 1200, Z at most 600. Nothing goes down after a tool change before an XY move.
  No rapid ends under Z1, so the first move into the work is a feed. Every comment is plain. There are no semicolons.
  No line is over 250 characters.
- **Travel**: block1's travel check passed every file, widened to 4.99 in Y for the facing's run past Y 102.5. No tool
  centre goes more than 2.44 past the left edge or 4.94 past the back edge as built (4B: 1.94).
- **Facing load**, every level, read from the posted file: the rows' widest side cut over 1 mm is 0.375, so 0.628 mm2
  against the preset's 0.608. Nothing is left in any level. With Z0 0.5 low: 0.816, 1.34 times. On a 102.5 plate with
  the Y zero 0.5 forward as well: the same.
- **Zero off by 0.5 in X or Y, Z 0.5 low, and Z 0.5 and 0.15 high**, against the plate as files 1-3 left it: no rapid
  reaches metal (least 3D clearance 0.61, X0 0.5 right with Z0 0.5 low), no feed plunges into metal. T3's shank stays
  0.113 clear radially (0.093 on the 0.05 grid) and 0.04 in 3D.
- **4A2** opens the bore to 4.16 on the grid (4.14 drawn) and cuts nothing else.
- **The touch-off spots** are still uncut within 3 at the end.
- Also run on the files now posted, from the replay review's own simulator (`recheck_replay-safety/replay.py` and
  `engage.py`), which shares no code with `leaf_nc.py`:
  - no rapid under 0.3 (0.625 the least, X0 0.5 right with Z0 0.5 low), no plunge into metal, no load flag;
  - T3's shank 0.04 in 3D, 0.10 radially;
  - the leaf free at line 1851 with the bit at X 3.2, 2.3 before the step-off; 2.6 with the plate 10.27;
  - the rows 0.671 mm2, and 0.871 with Z0 0.5 low, on a 100.0 plate and on a 102.5 one with the Y zero 0.5 forward;
  - Z0 0.5 high: no plunge, the last lap 0.80 mm2 across the slot, the leaf not freed (the AFTER line);
  - the leaf 494.7 mm2, 3.60 thick, nothing else loose but grid dust.

### What could not be proved

- **What went wrong with the other parts.** See the top of this section.
- **The plate's real state.** It is simulated from files 1-3 as posted. If any of them ran differently, or the plate
  has moved, look at the back-left corner as "Measure first" says before running.
- **Foil from file 3.** Up to 0.10 of foil was left in the bottom of file 3's freeing slot (26.7 mm2 in all).
  It is taken as gone: torn when the cap was lifted, or scored through.
- **The thickness** to 0.03: see "Measure first".
- **Where the L bracket is.** The plate's position on the bed is not known, so the check is run both ways. The bracket's
  height is not known either (Kai said about 5); the check uses 5 and the skill's 12.
- **Tape alone holds the plate through the whole facing.** The reviewed jobs had clamps as well.
  The cuts are light (one step a row, at most 0.181 a slot pass), but tape-only holding is untried on this plate.
- **The ledge.** The pocket's front-right corner cuts the 1.0 thick ledge round the cap hole at its last level.
  The ledge hangs over the front channel's void, so it may chatter there.
- **The sleeve fit** can only be found on the machine. That is why 4A2 exists.
- **Z0 touched 0.10 or more low.** The leaf then comes free a lap early, and the bit runs a lap or more along its wall
  at the finished size, with the tape alone holding it. Whether a single-flute bit tangent to the free leaf drags it
  cannot be simulated. The header says to watch the freeing laps.
- The simulation grid is 0.05 (the zero-off audit 0.1). Walls are judged to one cell. The finishing-entry check reads
  the roughed wall from that grid, so the window's own lap shows peaks of 1.6 times its median every quarter turn.

### Files for this job

- `leaf_nc.py`: the plate's state, the placement, the programs, the checks. `sheet_leaf.py`: the picture.
- `check_leaf.json`, `sheet_leaf.png`: what the last build found and drew.
- `review/`: the two reviews of the first build, and the two rechecks of the fixed files, 2026-12-12.
- `superseded/README_before_leaf_2026-12-12.md`: this README before this section.
- `superseded/leaf_nc_before_review_fixes_2026-12-12.py`, `superseded/sheet_leaf_before_review_fixes_2026-12-12.py`,
  `superseded/file4_before_review_fixes_2026-12-12/` (the first build's programs, check and sheet),
  `superseded/README_before_leaf_review_fixes_2026-12-12.md`: before the reviews' fixes.
- `superseded/leaf_nc_before_recheck_fixes_2026-12-12.py`, `superseded/README_before_recheck_fixes_2026-12-12.md`,
  `superseded/file4_before_recheck_fixes_2026-12-12/` (the programs, check and sheet as posted at 13:04): before the
  recheck's fixes.
