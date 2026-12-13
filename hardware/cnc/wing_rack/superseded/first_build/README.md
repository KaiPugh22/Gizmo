# Wing rack plates ×2, 6061 (2026-12-11)

These are the programs for both rack plates: `hardware/cad/wings/step/rack_plate.step` and `step/left/rack_plate_L.step`.
Each plate is 12 × 24 × 5 with straight-flanked module 1 teeth, R 0.4 roots and a 0.83 root land.
The spec is CAM brief section 3 (`hardware/cad/wings/docs/cam-brief-2026-12-11.md`). The design reasons are in the wing
README's "Rack" section. Nothing here has been run on the machine.

    ~/.local/share/crown-cad/bin/python -I rack_nc.py                  # build everything and check it (about 20 min of CPU)
    ~/.local/share/crown-cad/bin/python -I rack_nc.py --plate 5.02     # the 5 mm plate as measured
    ~/.local/share/crown-cad/bin/python -I rack_nc.py --stock10 10.04 --faced 5.12
    ~/.local/share/crown-cad/bin/python -I rack_nc.py --t4-flute 5.45  # T4's flute as measured

## Measure first

1. **T4's flute length.** The teeth go 5.3 deep. The build refuses to write any program if 5.3 is more than 5.5, or more
   than the measured flute minus 0.1. So a flute under 5.4 stops it. Rebuild with `--t4-flute <mm>`.
2. **The plate's thickness**, with calipers:
   - **5 mm plate:** build with `--plate <mm>`. From 4.97 to 5.03 it is used as it is. Over 5.03, a skim program A is
     added in front of the rack program.
   - **10 mm plate:** build with `--stock10 <mm>`. After program A, measure the faced band and rebuild B with
     `--faced <mm>`.
3. **The blank:** it must be at least the size in the program's first line (`--blank X Y` for a bigger one).
4. **The test scrap's thickness**, if it isn't 5.0: `--scrap <mm>`.

## Which file

Run the test first. Then run one route for the plates.

| File | What it cuts | Blank (X × Y) | Time (moves only) |
|---|---|---|---|
| `nc/test/rack_test_3_teeth_scrap_T1_T4_T1.cnc` | a 5.25 × 8.6 coupon with three teeth: check the mesh against a printed 16T | 16.4 × 43.7 × 5 scrap | 24 min |
| `nc/plate5/rack_x2_T1_T4_T1.cnc` | both plates from the 5 mm plate | 23.1 × 95.1 × 5 | 161 min |
| `nc/plate5/rack_R_only_T1_T4_T1.cnc`, `rack_L_only_...` | one plate | 23.1 × 59.1 × 5 | 80 min each |
| `nc/plate10/rack_x2_A_face_10_to_5.1_T1.cnc` | faces 10 mm stock down to 5.1 | 23.1 × 95.1 × 10 | 27 min |
| `nc/plate10/rack_x2_B_skim_5.1_to_5.00_T1.cnc` | skims the faced band to 5.00 (built for 5.10: rebuild with what you measure) | same | 2 min |
| `nc/plate10/rack_x2_C_T1_T4_T1.cnc` | both plates, after A and B | same | 161 min |

The Carvera's own estimate runs longer than these. Each tool load adds about a minute.

## Setup (every rack program)

- **The stock's own bottom face goes on the bed.** That face is the datum: the 5.0 is measured from it.
- **Z0 is the top of the plate.** On the 10 mm route that is the faced band. Touch off again after A and after B,
  because the earlier surface is gone. Touch off with care: a zero 0.5 low makes T4's first level 0.94 deep.
- **XY0 is the blank's front-left corner.** X runs across and Y along; Y is the long side.
- **Tape:** X-Fasten under the whole blank, on a flat spoilboard. Through cuts go 0.3 into it.
- **Clamps:** only on the front and back 12 mm bands, with their tops below Z12. The collet comes down to Z14.7.
  - On the 10 mm route the bands are not faced, so they stand 5 over the faced top. Nothing travels over them below
    Z20.
- **The sheet pictures** (`sheet_*.png`) show the blank, the parts, the clamp bands and the zero.
- **Program order:**
  - **T1:** the tip channel along each plate's tooth tips, through. It is 4.4 wide, at 0.5 a level, F500, with 0.15
    left on the tip line. Then one climb lap finishes the tips (F1200, 10000 rpm).
  - **T4:** the teeth, one gap at a time, all 12 levels of a gap before the next.
  - **T1:** the two holes, then each outline. The outline channel goes down to 1.0 over the bed, followed by a
    finishing lap while the skin holds. The freeing laps over both plates come last.

### Hand work

- **After:**
  - Deburr the teeth and the outline edges.
  - Offer the printed 16T to the teeth.
  - Tighten the rack pushed +X, away from the pinion. That gives the most backlash (wing README, "Rack").
- Nothing is tapped. The holes are through holes for M3 bolts.

## The teeth (T4)

T4 is the 0.8 corn cob with a 5.5 flute. It runs the aluminium adaptive preset: 12000 rpm, F260, 0.48 a level and 0.08
wide. `rack_t4.py` builds the path, and `rack_check.py` proves the posted file.

- **The T1 channel along the tips comes first.** T4 then enters every level from the channel's air, beside the gap.
  - It never plunges into metal.
  - It never moves in a full-width slot.
  - It makes no rapid below Z2 except straight up out of the channel.
- **Levels:** there are 12 of 0.44, down to Z−5.3, which is 0.3 into the spoilboard.
- **Each level in a gap is a run of climb loops.** Each loop is a stadium: its front cuts across the gap, its ends are
  arcs tangent to the 20° walls, and it comes back through air.
  - Each loop's front advances only as far as a simulation of that level allows. The simulation keeps the engagement
    width at 0.07 or less (step 0.005 to 0.08; 63 loops a level).
  - Near the root the loops shrink to circles: the bit is 0.8 and the root slot is 1.07.
  - The loops leave 0.03 on the walls. Three contours then take it off (0.015, 0.005, 0): in along the lower flank,
    across the root, out along the upper flank.
  - The walls are vertical and every level starts the same, so one level's simulation stands for all.
- **Feed:**
  - F260 wherever the bit touches metal, and F600 in air.
  - Slower only in the root corners. The feed there is cut so that width × feed never passes 0.08 × F260.
- **Engagement width, as measured:** the material the bit takes in each 0.02 of travel, projected square to the
  direction of travel. The width is the spread of that projection.
  - For a side cut it is the radial step. For a plunge it is the chord. For a thin sliver wrapped round a corner it is
    the whole wrapped width.
  - The chip each tooth takes is the feed per tooth times this width, wherever the metal is thicker than one feed per
    tooth. So this is the strict reading of "0.08 wide".
  - The 0.005 grid reads up to 0.004 low: on a test cut exactly 0.08 wide it read 0.076 to 0.080.

### What the simulation of the posted files shows

`check_*.json` → `fine_T4`, at 0.005 over every gap, every level and every T4 move, with the T1 channel cut first:

- **Everywhere except the root corners:** 0.0695 at most. With the grid's 0.005, that is under 0.075.
  - This covers every loop entry, every loop end against a flank, and the descents and links.
- **Depth of cut:** 0.4417 at most a level, against the preset's 0.48.
- **Deepest point:** Z−5.3, against the 5.5 flute. The collet stays at Z14.7 or above.
- **Rapids in metal:** none.
- **The finished gap against the STEP:** over 0.005 at most, left 0.005 at most, which is one grid cell.

### The root corners exceed 0.08

**The R 0.4 root corners do not meet 0.08, and no path can.** The corner radius equals the bit's radius, so the corner
wraps round the bit. On the last approach into each corner, whatever metal is left on the corner arc is taken across
the whole arc at once.

- **The numbers:** over the final 0.1 or so into each corner, the measured width reaches 0.37. That is 216 steps of
  0.02 per gap, out of about 59,000.
- **The metal taken there is thin:** at most 0.28 mm² per mm of travel.
- **The feed drops to F52–98 there.** Width × feed stays at 0.0797 × F260 at worst, so each tooth's chip stays within
  the preset.
- **The fix, if this proves too much for the bit:** a 1.1 wide root relief below 2.0 deep. That needs a CAD change
  plus a re-run of `mech.rack_2d` (wing README, "Rack"), or an R 0.45 root. Neither was changed here, because the CAD
  is not this package's to edit.

## Readings I took (Kai said not to ask)

- **Both stocks are supported, and both routes are built.**
  - **The 5 mm plate** is used as it is. It is skimmed first only if it measures over 5.03.
  - **The 10 mm plate** follows the README's own steps: face to 5.1, measure, skim to 5.00, then cut the racks.
  - The faced band runs out through the blank's left and right edges, for two reasons:
    - the calipers can reach it there;
    - the facing rows start and step over in air.
  - The clamp bands at the front and back stay unfaced.
  - Facing uses T1's aluminium adaptive preset: 1.9 deep, 0.32 over, F690. Each level's first row, against the front
    band, is a full slot, so it goes down 0.2 a pass, the slot preset.
- **Layout:** the plates sit end to end along Y with their teeth on one line facing −X. There is a 12 web between their
  outline channels.
  - The left plate is turned 180° in its own plane. A turn keeps it the left (mirror) part.
- **The holes are plunged with T1,** as the brief asks. A 3.175 bit leaves a 3.175 hole for the 3.2. The brief allows
  the rack to locate within ±0.12, and an M3 passes.
  - They peck 0.5 at F100, out to Z1 after each peck, and back down at a feed.
- **T1 channel levels are 0.5, not the library's 0.2.** The wing blades and mounts were cut that way in 6061. The
  finishing laps are F1200 at 10000 rpm on 0.15, as on those programs.
- **The test is a freed coupon,** not teeth left in the scrap.
  - It has three teeth of the right rack. The two gaps between them are cut by T4. The end teeth's outer flanks run
    down to root depth and are cut by T1 as convex corners, as the plates' own ends are.
  - It runs the same code at the same depth as the real plates, so it tests the bit as well as the mesh.
  - It takes 24 min. Three full teeth need two full gaps, and each gap is about 10 min.

## Time: why T4 is slow

- About 10.4 min a gap. That is 146 of the 161 min for both plates.
- The preset allows 0.48 × 0.08 at F260, about 10 mm³/min.
- Two things hold the loops to an average step of about 0.035:
  - the narrowing V of the gap;
  - the concave loop ends, where a round bit's engagement grows to about twice its step.
- If a full 2-flute 0.8 end mill is bought (the skill's note of 2026-12-10), only the feeds change.

## The checks

`rack_check.py` runs after every build, on each posted file. Its results are in `check_<route>_<program>.json` and
`check_summary.json`.

- **Coarse check, 0.02 grid, the whole blank, every tool:**
  - overcut into a part: none;
  - a ring just outside every outline, and every hole: through to Z−5.3;
  - both parts free, and no loose waste;
  - no rapid into metal: each rapid is swept against the material standing at that moment, with the bands on the
    10 mm route;
  - no rapid down below Z1, and no XY rapid below Z2;
  - every cut edge inside the cut zone (facing: inside the band);
  - the deepest Z, and the most metal over each bit's tip, against its flute. T1 meets 5.3 on its finishing laps
    (0.15 wide), against 12. T4 meets 0.44, against 5.5.
- **Fine check, 0.005 grid, every gap:** as listed above.
- **Zero off by ±0.5:**
  - In X and Y: everything is cut from the plate by the same zero, and the cut zone stays 1.0 inside the blank's
    sides, so cuts stay on the blank.
  - In Z, 0.5 low: every rapid is still at Z1 or higher over a flat top, so still 0.5 clear.
  - The only effect is the first level of each cut going 0.5 deeper. Touch off with care.

## Not done

- Nothing was run, posted to the machine, or sliced.
- There are no resume files. `hardware/cnc/block1/resume_at.py` can make one from a stop line.
- The 10 mm route's B is built for an assumed 5.10. Rebuild it with the measured figure.
- No Carvera time estimate. The times above are `nc_time.py` moves only.
