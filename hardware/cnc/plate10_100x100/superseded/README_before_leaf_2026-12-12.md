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

## The files, in order

| # | File | Side | Tools | Time (estimator) |
|---|---|---|---|---|
| 1 | `nc/plate10_1_FRONT_UP_file1_both_mounts_T1_plate10.30.cnc` | front up | T1 | about 96 min |
| 2 | `nc/plate10_2_FRONT_UP_file2_cap_front_T3_T2_T1.cnc` | front up, not moved | T3, T2, T1 | about 26 min + 3 tool changes |
| 2 | or `nc/plate10_2_FRONT_UP_file2_cap_front_no_engraving_T3_T1.cnc` | (no engraving) | T3, T1 | about 23 min + 2 tool changes |
| 3 | `nc/plate10_3_REAR_UP_cap_facing_underside_freeing_T1.cnc` | rear up, after the page turn | T1 | about 81 min |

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
- Z0 = the rear face, now up. **Touch off with the clamps on and tight**, at X15 Y77 (left of the cap; the header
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
