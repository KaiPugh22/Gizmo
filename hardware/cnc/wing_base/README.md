> **Superseded, don't run (2026-12-11, about 13:00).** These programs cut the base plates as solid 6.95 plates from
> 10 mm stock, at their size before the "parallel to the eye" redesign (R 53.2 x 40.1, L 56.0 x 60.9). Kai has only one
> 10 mm plate, which goes to the two mounts, and the wing session has redrawn both base plates (R 59.4 x 38.9,
> L 60.0 x 59.9) as stacks of 3 + 2 + 2 mm sheet. The programs are moved to
> `superseded/solid_plate_before_stack_2026-12-11/`; the new ones are in `../wing_base_stack/`.

# Wing base plates ×2, 10 mm 6061 faced to 6.95 (2026-12-11)

These are the programs for both base plates, from the wing CAM brief (`hardware/cad/wings/docs/cam-brief-2026-12-11.md`,
section 2). Kai unlocked wing CAM in his overnight list, line 2 ("prepare the cam for all of the different parts on the
back"; `hardware/cad/master/docs/kai-dictated-2026-12-11.md`). Nothing has been run on the machine.

`base_nc.py` reads `hardware/cad/wings/step/base_frame.step` (right) and `step/left/base_frame_L.step` (left) on every
build, asserts the features against the design, then writes, simulates and checks the programs:

    ~/.local/share/crown-cad/bin/python -I base_nc.py                       # both plates, smallest blanks, mount 10.00
    ~/.local/share/crown-cad/bin/python -I base_nc.py --side R --stock 60 85 10.04 --mount 10.03

The right and left plates are different shapes, so each has its own blank and its own two programs.

![right](sheet_base_R.png)
![left](sheet_base_L.png)

## Programs (`nc/`)

| plate | file | tools | time |
|---|---|---|---|
| right | `base_R_A_face_counterbores_spots_T1_T2.cnc` | T1, T2 | 34 min |
| right | `base_R_B_holes_pocket_window_outline_T1.cnc` | T1 | 29 min |
| left | `base_L_A_face_counterbores_spots_T1_T2.cnc` | T1, T2 | 48 min |
| left | `base_L_B_holes_pocket_window_outline_T1.cnc` | T1 | 34 min |

The times come from `block1/nc_time.py` at the Z1's caps, plus 1 min for each tool change. The Carvera's own estimate
always runs longer. About two thirds of each A file is the facing: 3 mm of aluminium comes off the top.

## Measure first

1. **The blank's thickness.** The plate is cut 6.95 thick from the stock's own underside, so the facing depth is the
   thickness − 6.95. If the blank isn't 10.00 within 0.02, rebuild with `--side R|L --stock W L T`.
2. **The cut mount's thickness at its foot** (cut the mount first). The register pocket is cut that + 0.10 wide. If it
   isn't 10.00, rebuild with `--mount <mm>`.
3. **The blank's X and Y.** The defaults are the smallest blanks: right **53.3 × 79.4**, left **69.2 × 87.1**. A larger
   blank is fine; give its size with `--stock`. The part stays at the front-left. On a blank up to 1.0 wider than the
   smallest, the facing still runs off the right face; on a wider one it stops at the channel and leaves a wall there.
4. **Z0 to 0.3.** Through cuts end 0.5 under the plate, so a zero set 0.5 high would leave a skin.

## Run sheet (each plate)

- **Setup:** one setup, top up. The underside is the stock's own face. The long side runs along Y.
- **Zero:** Z0 is the top of the blank as it comes. That surface survives on the front and back rims, so Z can be found
  again. XY0 is the blank's front-left corner.
- **Holding:** tape under the whole blank, on a flat sacrificial board, pressed down. Put the clamps only on the front
  and back rims, within 5 of the edge. They must be **no taller than 8 over the top**: the collet nut passes 9.5 over
  it at the deepest cut. Keep nothing against the left or right face, because the facing runs off them.
- **Lubricant:** brush cutting fluid or WD-40 on before each feature, and plenty on the facing. Keep the air on (M7).
- **Program A:**
  1. T1 faces the top: two adaptive levels to 0.1 heavy, then a skim to Z −3.05.
  2. T1 cuts the two Ø4.2 × 2.2 counterbores.
  3. T2 marks the two Ø2.2, 1.5 deep, at the counterbore floors.
- **Then STOP and hand-drill both Ø2.2 straight through at the marks**, about 4.8 deep, with the plate still taped and
  clamped. Blow the chips out and don't move the plate. Each hole sits 0.65 from the servo window, so it is drilled
  while solid metal still backs that wall. That is why there are two files.
- **Program B,** on the same zero (after a power cut, re-zero Z on a rim and XY on the corner). All T1:
  1. the five Ø3.4;
  2. the Ø8.5;
  3. the register pocket;
  4. the servo window;
  5. the outline channel and its finishing lap;
  6. the freeing laps, last.
- **After:** before lifting, check the window, the Ø8.5 and the outline are through all round. Then lift the plate off
  the tape and deburr. Go gently on the window's edges and the 0.65 walls beside the
  Ø2.2.

## How it cuts, and why

- **Facing** (brief: "faced from the top to 6.95, face 0.1 heavy, then skim"):
  - The rows run along Y and step +X from the open left face, and on to 0.2 past the right face, so no fin is left
    there. Every row takes 0.32 beside the last, so no row is ever a full-width slot.
  - The feed is the skill's T1 aluminium adaptive preset: 12000 rpm, F690, 0.32 wide, up to 1.9 deep. The 2.95 comes
    off in two levels of 1.475.
  - At each row end the 0.32 step runs sideways into the corner against the rim, half the bit buried 1.475 deep.
    That step runs at F200 (0.057 mm³ a turn, under a 0.5 slot's 0.066).
  - The skim takes the last 0.1 in rows 2.0 apart at F1200 and 12000 rpm.
  - Only the band between the front and back rims is faced. The rims stay at full height, so the clamps sit on them
    and Z0 survives.
- **Counterbores and Ø3.4:** a T1 helix at the hole's own size, 0.1 a turn at F300 (the house hole). The helix's
  orbit is smaller than the bit, so no slug is left.
  - Reading of "peck-plunges the five Ø3.4": a plain plunge of the 3.175 bit would make a 3.2 hole. So the
    holes are helix-bored at 3.4, and the bit comes up out of the hole every 1.0 of depth to clear chips (the peck).
- **Ø8.5:** pocketed, with no slug (Kai, 2026-12-11). Each 0.5 level is a helix in the middle, then climb circles out,
  leaving 0.15. Then one lap at full depth.
- **Register pocket, 0.90 deep:**
  - Rows along it, 1.2 apart, two levels, then one finishing lap.
  - Reading of "the measured mount + 0.10": the width grows or shrinks equally on both sides of the STEP's
    centreline. The T-slot runs through the hanger's whole 10, so the bolts don't fix which face is the datum.
    Splitting the difference keeps 0.05 on each side.
  - At 10.00 the cut pocket matches the STEP's cell for cell (`pocket_vs_step`, 0 cells differ).
  - Its inner end runs 0.6 past where the STEP's pocket meets the plate's edge, into the waste. Its closed end has
    the STEP's R 1.65 corners.
  - On the right plate it breaks into a corner of the servo window, as designed.
- **Servo window:** pocketed through in 0.5 levels, rows 1.2 apart, with no slug. Then one full-depth lap with R 1.65
  corners (T1 leaves 1.59).
  - In an R 1.65 corner the 1.59 bit pivots on a 0.06 arc. The corner's metal (0.15–0.19 thick round a 2.6 arc)
    comes off in about 0.1 of travel. So the lap runs at F40 round each corner and 0.3 either side, F500 on the walls.
    The register pocket's lap does the same at F300 (it is only 0.9 deep).
- **Outline:** as `wing_mount/mount_nc.py`.
  - The offsets are exact: build123d's `offset` of the STEP's outline, with round joins, so each inside corner is one
    r 0.06 arc. The first build's own offset folded back and forth at the left plate's two inside corners.
  - A 4.4 wide channel (two loops), 0.5 a level, F500, down to 1.0 over the bed.
  - One finishing lap while the skin still holds the part. It starts halfway along the longest straight, on a
    quarter-arc of r 1.0 from the channel, and leaves on one.
  - Then the freeing laps last, 0.25 a step at the finished size, to 0.5 under the plate. They come in on the same arc
    and go straight up at the end, because the skin outside is still there.
- **Feeds:**
  - Slots and pocket rows run 0.5 a level at F500, 12000 rpm, as on the blade and cam plates Kai has already cut.
    The library's slot preset says 0.2, and `wing_mount` used 0.2. Those plates were 2 mm, so 0.5 levels are proven
    there but not down to 7.45. The load per turn is the same as there (a 0.5 slot, 0.066). Kept at 0.5; the B header
    says to listen to the first window levels.
  - Full-depth laps on walls deeper than 3 run at F500 and 12000 rpm.
  - Shallow laps (the pocket) and the skim run at F1200 and 12000 rpm. Kai's "finish fast" means the rpm goes up with
    the feed: 0.10 a turn, not 0.12 at 10000.
  - **Every T1 move is limited to 0.066 mm³ a spindle turn** (`limit_feeds`). After a program is built, the posted
    lines are swept over a 0.025 height map in order, A then B. Any move that takes more is slowed to fit, never under
    F20. Then the path 0.3 either side of it is slowed too, so a corner is entered and left slowly. The metal a move
    takes doesn't depend on its feed, so one pass is enough. That is why some short moves carry odd feeds like F140 or
    F490. On the left plate it slows the outline lap to F60 at the two inside corners.
  - Finishing laps are posted in pieces of 0.5 or less (0.1 on the pocket laps), so a slow-down stays local.

## Checks (`check_base_R.json`, `check_base_L.json`)

A 0.05 height map of the **posted** A, then B, on one blank:
- T1 is swept exactly per move; T2 is swept as its 30° cone.
- The result is compared with the STEP's up faces (top 6.95, pocket floor 6.05, counterbore floors 4.75).

Both plates pass with no problems:
- **Overcut:** 0. **Metal left:** 0. The top, pocket floor and counterbore floors are each exactly at height
  (within the map's ±0.1 at walls).
- **Through:** every Ø3.4, the Ø8.5, the whole window (no slug) and a ring 0.1–0.2 outside the outline all round,
  to 0.5 under the plate (Z −10.5).
- **T2 marks:** on both Ø2.2 centres. The Ø2.2 themselves aren't simulated: they are drilled by hand.
- **Rapids:**
  - No rapid comes within 0.5 of metal.
  - Every XY rapid is at Z2 or higher. Every rapid down stops at Z1.
  - The only lower rapids go straight up out of a cut hole.
  - No T1 plunges straight into metal.
- **Zero off by ±0.5 in X and Y and 0.5 low** (all four corners): no rapid into metal. T1 is buried at most 7.25 and
  T2 1.5.
- **Loads, per posted move, no averaging:** on the 0.05 map no move takes over 0.0702 mm³ a turn (right 0.0693,
  left 0.0702, both a channel ramp move at F490). The first build reported its loads over the worst 1 mm of path, and
  that hid the corners: the window corners were 0.4–0.67, and the facing's step-overs 0.2.
- **Reach:**
  - T1's deepest point is −10.5. At most 7.45 of its 12 flute is in metal (the faced top to 0.5 under the plate).
  - With 20 sticking out, the collet nut is 9.5 over the top at the deepest cut.
  - T2 goes 1.5 into metal, against 5.4 of cone.
- **Travel:**
  - `holes_nc.write_program` checked every move against the blank (+2.5 in X, where the facing runs off).
  - Z runs from −10.35 to 20.
  - Both blanks fit the 200 × 200 bed.
- **Facing:** after A the faced band is at −3.05 all the way to the right face on both plates. No fin.
- **Independent cross-check:** the reviewer's own simulator (`review/rsim.py`, `review/run.py`, a different jittered
  map; it doesn't import `base_nc.py`) was run on the final files. It finds no rapid that cuts, no straight plunge
  into metal, no Z move over 600 mm/min, and no move over 0.08 mm³ a turn (worst 0.0709). Its fold check
  (`review/zigzag.py`) finds no back-and-forth in the outline laps. The only reversals left are the window rough's
  intended return along its cleared first row, once a level, and one in the bore.
- **Variants:** `--side R --mount 10.2 --stock 56 82 10.04` was built into a scratch folder and checked clean. The
  pocket grew by the 0.1 and there was no overcut or metal left. Read the check json of any rebuild before running it.

## Not done

- No engraving: the brief gives the base plates none.
- The Ø2.2 holes are drilled by hand by design. Nothing is threaded.
- The numbers haven't been calibrated on the machine. The facing is the longest part; if it sounds wrong, the
  levels and step are `ADAPT_AP` and `ADAPT_AE` in `base_nc.py`.

## Review fixes (2026-12-11, morning)

An independent review of the first build found ten things. Each one was checked against the posted files before it
was fixed. All ten were real. The first build is kept in `superseded/`.

1. **Window lap corners, about 26× the feed** (0.4–0.67 mm³ a turn): fixed with F40 round the corners, 0.3 either
   side, plus the per-move limit. Now 0.065–0.067.
2. **Left outline lap:** it went straight in at an inside corner, and its offset folded back and forth there (181
   reversals in the lap, 1053 in the freeing). Fixed: exact build123d offsets, an arc lead-in halfway along the longest
   straight, and the per-move limit at the corners (F60).
3. **The facing's step-over into the rim corner** (0.2 a turn): fixed, now F200.
4. **A fin at the right face:** the facing stopped 0.06–0.08 short of the right face. Fixed: it runs 0.2 past it.
5. **Register pocket lap corners** (0.21–0.25): fixed, now F300 round them.
6. **Through only 0.3 under:** now 0.5 under, into the sacrificial board. The B header says to check before lifting.
7. **B header said "Then program A"** and mentioned the facing: fixed.
8. **The README used the word for threading a hole:** reworded.
9. **0.5 levels down to 7.45 are unproven:** kept at 0.5, said so in the B header and above.
10. **Finishing at F1200 and 10000 rpm:** now 12000.
