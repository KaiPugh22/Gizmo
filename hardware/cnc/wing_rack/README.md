# Wing rack plates ×2, 6061 (2026-12-11)

These are the programs for both rack plates: `hardware/cad/wings/step/rack_plate.step` and `step/left/rack_plate_L.step`.
Each plate is 12 × 24 × 5 with straight-flanked module 1 teeth, R 0.4 roots and a 0.83 root land.
The first build was reviewed independently on 2026-12-11 and rebuilt; "Review fixes" at the end lists what changed.
The first build is kept in `superseded/first_build/`.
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
     added in front of the rack program. Under 4.97 the build refuses: the plate would be out of the brief's 5.0 ±0.03.
   - **10 mm plate:** build with `--stock10 <mm>`. After program A, measure the faced band and rebuild B with
     `--faced <mm>`.
3. **The blank:** it must be at least the size in the program's second line (`--blank X Y` for a bigger one).
   Every cut stays 2 inside the blank's sides, so set XY0 on the corner with care: there is no probe.
4. **The clamps and the L bracket:** clamp tops no higher than 17 over the bed (see "Setup").
5. **The test scrap's thickness**, if it isn't 5.0: `--scrap <mm>`.

## Which file

Run the test first. Then run one route for the plates.

| File | What it cuts | Blank (X × Y) | Time (moves only) |
|---|---|---|---|
| `nc/test/rack_test_3_teeth_scrap_T1_T4_T1.cnc` | a 5.25 × 8.6 coupon with three teeth: check the mesh against a printed 16T | 18.4 × 45.7 × 5 scrap | 26 min |
| `nc/plate5/rack_x2_T1_T4_T1.cnc` | both plates from the 5 mm plate | 25.1 × 97.1 × 5 | 169 min |
| `nc/plate5/rack_R_only_T1_T4_T1.cnc`, `rack_L_only_...` | one plate | 25.1 × 61.1 × 5 | 85 min each |
| `nc/plate10/rack_x2_A_face_10_to_5.1_T1.cnc` | faces 10 mm stock down to 5.1 | 25.1 × 97.1 × 10 | 30 min |
| `nc/plate10/rack_x2_B_skim_5.1_to_5.00_T1.cnc` | skims the faced band to 5.00 (built for 5.10: rebuild with what you measure) | same | 2 min |
| `nc/plate10/rack_x2_C_T1_T4_T1.cnc` | both plates, after A and B | same | 169 min |

The Carvera's own estimate runs longer than these. Each tool load adds about a minute.

## Setup (every rack program)

- **The stock's own bottom face goes on the bed.** That face is the datum: the 5.0 is measured from it.
- **Z0 is the top of the plate.** On the 10 mm route that is the faced band. Touch off again after A and after B,
  because the earlier surface is gone, at the X Y on the program's second line: the web between the two plates, which
  every later program leaves standing. Touch off with care: a zero 0.5 low makes T4's first level 0.94 deep.
- **XY0 is the blank's front-left corner.** X runs across and Y along; Y is the long side.
- **Tape:** X-Fasten under the whole blank, on a flat spoilboard. Through cuts go 0.3 into it.
- **Clamps:** only on the front and back 12 mm bands, with their tops **no higher than 17 over the bed**.
  - Every rack program's collet nut comes down to 19.7 over the bed (Z−5.3 + 20 on a 5.0 plate), and it passes over
    the bands' inner edge: T1 runs 2.0 from them. 17 leaves 2.7.
  - Each header gives that limit in its own Z: Z12 on a 5 mm plate; on the 10 mm route Z7 in A (Z0 on the 10 mm top),
    Z11.9 in B, Z12 in C. The clamps stay put from A to C, so A's limit is set by C's collet, not A's (A's own comes
    down only to Z15.1). Each header also gives its own collet height, read from the posted file.
  - On the 10 mm route the bands are not faced, so they stand 5 over the faced top.
- **The L bracket (A and B, and a 5 mm skim):** the facing rows run 3.7 past the blank's left and right edges, down to
  5.1 over the bed (B: 5.0). Take the bracket off once the blank is taped and zeroed, or measure its legs lower than
  that. The headers say so.
- **Lubricant:** a drop of WD-40 or cutting fluid along the tip line before T1; before T4, a drop in the tip channel at
  every gap, and again every 3 or 4 gaps (the gap comments say where it is); a drop round each outline before the
  outline channel. Air on throughout, M7. Dry chips welding to the 0.8 is the likeliest way to snap it.
- **The sheet pictures** (`sheet_*.png`) show the blank, the parts, the clamp bands and the zero.
- **Program order:**
  - **T1:** the tip channel along each plate's tooth tips, through. It is 4.4 wide: one loop, up the inner line and
    back down the outer, ramping 0.2 a lap (the slot preset) at F500, both sides climb, with 0.15 left on the tip line.
    Then one climb lap (+Y, the teeth on the cutter's right) finishes the tips at F1200, 10000 rpm.
  - **T4:** the teeth, one gap at a time, all 12 levels of a gap before the next.
  - **T1:** the two holes, then each outline. The outline channel goes down to 1.0 over the bed, followed by a
    finishing lap while the skin holds. The freeing laps over both plates come last, 0.2 a step.

### Hand work

- **After:**
  - Deburr the teeth and the outline edges.
  - Offer the printed 16T to the teeth.
  - File the end partial root's corner (up to 0.045 left in its R 0.4, see "Readings").
  - Tighten the rack pushed +X, away from the pinion. That gives the most backlash (wing README, "Rack").
- The holes are plain through holes for M3 bolts.

## The teeth (T4)

T4 is the 0.8 corn cob with a 5.5 flute. It runs the aluminium adaptive preset: 12000 rpm, F260, 0.48 a level and 0.08
wide. `rack_t4.py` builds the path, and `rack_check.py` proves the posted file.

- **The T1 channel along the tips comes first.** T4 then enters every level from the channel's air, beside the gap.
  - It never plunges into metal.
  - It never moves in a full-width slot.
  - It makes no rapid below Z2 except straight up out of the channel.
- **Levels:** there are 12 of 0.44, down to Z−5.3, which is 0.3 into the spoilboard.
- **Each level in a gap is a run of climb loops.** Each loop is a stadium run counter-clockwise (G3): down the back
  through air, under the bottom, up the front (+Y, the uncut metal at +X on the cutter's right: climb with M3), over
  the top. Its ends are arcs tangent to the 20° walls. The first build ran them clockwise, which was conventional.
  - Each loop's front advances only as far as a simulation of that level allows. The simulation keeps the engagement
    width at 0.07 or less (step 0.005 to 0.08; 63 loops a level).
  - Near the root the loops shrink to circles: the bit is 0.8 and the root slot is 1.07.
  - The loops leave 0.03 on the walls. Three contours then take it off (0.015, 0.005, 0): in along the lower flank,
    across the root, out along the upper flank.
  - The walls are vertical and every level starts the same, so one level's simulation stands for all.
- **Feed:**
  - F260 wherever the bit touches metal, and F600 in air.
  - Slower in the root corners: the feed there is cut so that width × feed never passes 0.075 × F260.
  - Slower wherever the metal taken per mm of travel passes 0.07. On a concave arc (the loop ends, the circles near
    the root) the cutting edge outruns the centre by (ρ + 0.4)/ρ, so the width alone understates the chip. The build
    measures the area taken per mm of the centre's travel, averaged over 0.1 mm (about 9 teeth), and cuts the feed so
    that area × feed stays under 0.07 × F260. On the posted path this moves few feeds: most arcs land at F247–258.
- **Engagement width, as measured:** the material the bit takes in each 0.02 of travel, projected square to the
  direction of travel. The width is the spread of that projection.
  - For a side cut it is the radial step. For a plunge it is the chord. For a thin sliver wrapped round a corner it is
    the whole wrapped width.
  - The chip each tooth takes is the feed per tooth times this width, wherever the metal is thicker than one feed per
    tooth. So this is the strict reading of "0.08 wide".
  - The 0.005 grid reads up to 0.004 low: on a test cut exactly 0.08 wide it read 0.076 to 0.080.

### What the simulation of the posted files shows

`check_*.json` → `fine_T4`, at 0.005 over every gap, every level and every T4 move, with the T1 channel cut first:

- **Width everywhere except the root corners:** 0.0695 at most. With the grid's 0.005, that is under 0.075.
  - This covers every loop entry, every loop end against a flank, and the descents and links.
- **Metal per mm of travel × feed / F260, averaged over 0.1:** 0.074 at most, against 0.08. Step by step (0.02,
  unaveraged) it reads 0.082 at most, which is grid noise of a cell or two on a 56-cell step.
  - The reviewer's own finer simulation (0.0025 grid, 0.01 steps, `review/fine.py`) of the coupon's first gap agrees:
    0.084 at most step by step (108 of 139,200 steps over 0.08, none over 0.09), and 0.079 averaged over 0.1. On the
    first build it read 0.121.
- **Climb:** no T4 cut takes its metal on the cutter's left, in this check or in the reviewer's `review/sim.py`.
- **Depth of cut:** 0.4417 at most a level, against the preset's 0.48.
- **Deepest point:** Z−5.3, against the 5.5 flute. The collet stays at Z14.7 or above.
- **F600 moves** brush at most a few thousandths of metal (the reviewer's sim lists them as metal at the air feed, up
  to 0.0055 mm² per mm); their feed is also capped by the averaged metal per mm.
- **Rapids in metal:** none.
- **The finished gap against the STEP:** over 0.005 at most, left 0.005 at most, which is one grid cell.

### The root corners exceed 0.08

**The R 0.4 root corners do not meet 0.08, and no path can.** The corner radius equals the bit's radius, so the corner
wraps round the bit. On the last approach into each corner, whatever metal is left on the corner arc is taken across
the whole arc at once.

- **The numbers:** over the final 0.1 or so into each corner, the measured width reaches 0.37. That is 216 steps of
  0.02 per gap, out of about 59,000.
- **The metal taken there is thin:** at most 0.34 mm² per mm of travel on a single 0.02 step.
- **The feed drops to F52–95 there.** Width × feed stays at 0.076 × F260 at worst, and the averaged metal per mm ×
  feed at 0.074, so each tooth's chip stays within the preset.
- **Run the test coupon first.** It cuts these corners 48 times with the same code. If the bit survives it, the plates
  are the same cut repeated.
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
- **T1 slots at 0.2, not 0.5.** The first build took the channels at 0.5 a level, citing the wing blades. The model
  the brief names, `wing_mount`, ramps its slots 0.2 a lap, and the skill's slot preset is 0.2. Now every full-width
  T1 cut is at most 0.2 deep (checked: `T1_full_slot_depth_max`). The outline's outer loop takes a 1.2 strip, 0.4 deep
  every 2 laps, as `wing_mount` does. It runs counter-clockwise (climb) and ramps up as it goes, so at each point it
  stops on the inner loop's own ramp and takes only its strip.
- **Facing rows zigzag.** Alternate rows are conventional (0.32 wide, 1.9 deep, the single flute's adaptive). Running
  them one way would add about 15 min to A for a cut the single flute takes either way. Left as it is.
- **The end partial root keeps up to 0.045.** Each plate's one end has a half gap closed by an R 0.4 into the plate's
  end face. T1 (r 1.59) can't follow that concave R 0.4. T4 can't reach it either until the outline is cut, and by
  then the freeing laps would leave the same below the skin. The CAD's least mesh clearance is 0.144
  (`wings/check.json` → `rack_2d`), the sliver sits 1.97–2.19 deep at the plate's very end, and a file takes it in a
  minute. Left, and listed under hand work.
- **Blank margins are 2.0.** The first build left 1.0 walls of aluminium beside through channels. The skill's rule
  (2026-12-06) is every slot at least 2 inside every face. The blanks grew 2 in each direction.
- **Layout:** the plates sit end to end along Y with their teeth on one line facing −X. Their outlines are 12 apart, which
  leaves a 2.95 web between their outline channels. Z is touched off on that web after A and B.
  - The left plate is turned 180° in its own plane. A turn keeps it the left (mirror) part.
- **The holes are plunged with T1,** as the brief asks. A 3.175 bit leaves a 3.175 hole for the 3.2. The brief allows
  the rack to locate within ±0.12, and an M3 passes.
  - They peck 0.5 at F100, out to Z1 after each peck, and back down at a feed.
- **Finishing laps** are F1200 at 10000 rpm on 0.15, as on the blades and mounts. Each slants onto its line over
  about 2 mm rather than stepping straight into the wall.
- **The test is a freed coupon,** not teeth left in the scrap.
  - It has three teeth of the right rack. The two gaps between them are cut by T4. The end teeth's outer flanks run
    down to root depth and are cut by T1 as convex corners, as the plates' own ends are.
  - It runs the same code at the same depth as the real plates, so it tests the bit as well as the mesh.
  - It takes 26 min. Three full teeth need two full gaps, and each gap is about 10 min.

## Time: why T4 is slow

- About 10.5 min a gap. That is 147 of the 169 min for both plates.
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
    (0.15 wide), against 12. T4 meets 0.44, against 5.5;
  - T1's full-width slot depth: the deepest cut within a quarter radius of the bit's centre line on any move with XY
    travel, against the 0.2 preset; and its deepest plunge, against the 0.5 peck.
- **Fine check, 0.005 grid, every gap:** as listed above, plus:
  - the metal taken per mm of travel, averaged over 0.1, times feed over F260: must stay at or under 0.08;
  - which side of the travel each cut takes its metal: more than 5% on the left (conventional) fails.
- **Zero off by ±0.5:**
  - In X and Y: everything is cut from the plate by the same zero, and every cut stays 2.0 inside the blank's
    sides, so cuts stay on the blank and the outer walls stay 1.5 or more.
  - In Z, 0.5 low: every rapid is still at Z1 or higher over a flat top, so still 0.5 clear.
  - The only effect is the first level of each cut going 0.5 deeper. Touch off with care.

## Not done

- Nothing was run, posted to the machine, or sliced.
- There are no resume files. `hardware/cnc/block1/resume_at.py` can make one from a stop line.
- The 10 mm route's B is built for an assumed 5.10. Rebuild it with the measured figure.
- No Carvera time estimate. The times above are `nc_time.py` moves only.
- The root corners still exceed 0.08 wide; only the CAD change above removes that.
- The 0.045 in each end partial root is left for a file.
- The facing rows still zigzag (half conventional).
- About 1% of T1's F500 moves (49 of 3,883 on both plates) read as taking slightly more metal on the left in the
  reviewer's sim: all in each outline channel's last flat lap, which levels the ramp's last wedge across the width.

## Review fixes (2026-12-11)

An independent review of the first build found these. Each was checked before it was changed.

- **Clamp height contradicted C.** A said clamp tops below Z12 in its own frame, 17 over C's top, where C's collet nut
  comes down to Z14.7. Now one limit, 17 over the bed, given in each program's own Z (A Z7, B Z11.9, C Z12). Each
  header's collet figure is read from the posted file (A's was wrong).
- **T4's loops were conventional.** They ran clockwise, with the metal on the cutter's left. They now run
  counter-clockwise: climb. The independent sim finds no T4 cut with its metal on the left.
- **The loop ends outran the preset.** On a concave arc the edge moves faster than the centre. The feed is now also
  capped by the metal taken per mm of travel (see "Feed").
- **T1 slotted 0.48–0.73 deep.** The first ramp started at Z+0.5, and levels were 0.5. Now every channel ramps from
  Z0, 0.2 a lap, the freeing laps step 0.2, and the check fails any full-width T1 cut over 0.2.
- **No lubricant line.** Every header has one now.
- **No L bracket warning on the facing.** A and B now say how far past the edges and how low the facing runs.
- **The tip finishing lap was conventional.** It now runs +Y.
- **0.045 left in each plate's end partial root.** Confirmed, and left: see "Readings".
- **No touch-off point for B and C.** Their second line now names one, on the web between the plates.
- **1.0 waste walls.** The blank margins are now 2.0, the skill's rule.
- **`--plate` under 4.97 was accepted.** It is refused now.
- **Header slips.** The empty PARTS line is gone from the facing programs, the mirror sentence is only where there is
  a left plate, and "tapped" no longer appears.
- **Not changed:** the root corners still exceed 0.08 (no path can, see above), and the facing rows still zigzag.
