# Pendant inlays, design D, in 2 mm 6061: the Z1 program (2026-12-13)

Kai picked design D, "pierced moons and sun", for both inlays on 2026-12-13
(`../../cad/pendant/inlays/README.md`, "Engraving proposals").

- **Top inlay, 38.541 × 12.941.** The triple moon: crescent, quarter, the FULL moon cut through 6.35 so the oak shows,
  quarter, crescent.
- **Bottom inlay, 38.541 × 13.445.** The sun cut through 6.35, with sixteen tapered rays.

Both inlays are 2.0 thick with R2.0 corners and a fit of 0.08 a side. They are cut from one 100 × 100 × 2 blank in **one
setup and one program**.

**Status.** The program is built and every check passes. Nothing has been sent to the machine and nothing is cut. The
oak panels and the sheet have not been measured yet, so it is built for the program's panel sizes and a 2.00 sheet.

```bash
~/.local/share/crown-cad/bin/python -I hardware/cnc/pendant_inlays_alu/inlays_nc.py      # ~2 min: build, check, sheet
... inlays_nc.py --measured "bottom=38.72x13.61,top=38.71x13.11"   # the oak panels by calipers
... inlays_nc.py --sheet 2.03                                      # the sheet as measured
... inlays_nc.py --fin-offset 0.01                                 # the finishing lap 0.01 further in ("The 0.08 fit")
```

- `--measured` runs `../../cad/pendant/inlays/inlays.py --measured` and then `engravings.py`. **This rewrites the CAD
  folder's** `inlays.json`, STEP, STL and pictures for the measured panels, which is what that folder expects. The
  program is then built from them.
- `--allow` is passed to `inlays.py` in the same way.
- Any check that fails makes the writer exit non-zero with `FAILED ... DO NOT RUN THE PROGRAM`.

| File | What it is |
| --- | --- |
| `nc/pendant_inlays_D_ALL_IN_ONE.cnc` | **the program Kai runs**: T2 then T1, 1220 lines |
| `nc/restart/from_section<N>_<what>.cnc` | a restart at the start of every section after the first (sections 2 to 7) |
| `nc/build.json` | every number the build used, each section's lines and minutes, the moves slowed for load |
| `nc/check.json` | every check's result (below) |
| `nc/sim.npz`, `nc/bed.svg` | the simulated sheet (for the setup sheet), and the skill's fixture check drawn on the bed |
| `sheet.png` | the setup sheet: the blank as it lies, both inlays, holes, clamp zone, XY0, Z0, the tools in order and their times |
| `inlays_nc.py` | the writer |
| `design_d.py` | design D read from the CAD folder: outlines, placement, features, and the exact analytic shapes |
| `inlays_sim.py` | the height map: own G-code parser, the real T1 and T2 shapes, material per move |
| `inlays_check.py` | every check; writes `check.json`, exits 1 on any problem |
| `inlays_sheet.py` | draws `sheet.png` |

## The setup

![setup sheet](sheet.png)

- **Blank: 100 × 100 × 2.00 6061.** Measure the thickness: 1.95 to 2.05 is expected. If it is more than 0.03 off,
  rebuild with `--sheet`. The thickness sets the hole depth and the freeing levels; Z0 is on top, so the engraving does
  not change.
- **XY0 is the blank's front-left corner. Z0 is the sheet top**, touched off at **X24 Y22.7**. That spot is on the web
  between the two inlays: it is next to the work (a bowed sheet is touched where it is cut) and is never cut. Z0 stays
  for both tools, because the Carvera measures each tool on its setter.
- **The inlays sit where inlays.json puts them, long along X and not turned.** Each inlay's own frame (x right as seen
  from the front, y toward the neck) is the blank's X and Y. So **the neck end of both inlays is +Y**, the back of the
  machine.
  - The bottom inlay is at X 4.675–43.216, Y 4.675–18.120.
  - The top inlay is at X 4.675–43.216, Y 27.320–40.261.
  - The holes' centres are at X23.9455 Y11.3975 and X23.9455 Y33.7905.
- **Holding: X-Fasten tape under the whole blank, on a flat sacrificial board 3 mm or more thick.** The outline goes
  0.60 under the sheet (see "6. Freeing"). The cut ends 1.35 inside the front and left edges: the roughing channel's
  outer wall is 3.325 off the outline, which is 0.15 more than the 3.175 that `inlays.json`'s placement allowed for.
- **Clamps only at X ≥ 49.6 or Y ≥ 46.6**, on the spare L.
  - The cuts stop at X 46.54 and Y 43.59, and the clamp line is 3 mm past them, as the CAD README's rule.
  - The CAD README gives 49.4 / 46.4. Those are 0.2 nearer, because they leave out the 0.15 finishing allowance.
  - Clamps must be no taller than 15 over the sheet. At the deepest cut, Z−2.6, the collet nut (Ø16, 20 over the tip) is
    17.4 over the sheet, and it reaches X 52.95, which is over the clamp zone.
- **Air blast (M7) is on for the whole job, as the other aluminium writers do. No cutting fluid near the outlines.**
  - Fluid that seeps under the tape weakens it.
  - The finishing laps run after the inlays are free and held by tape alone.
  - A drop on the bit before T1 is the most to use.

## Where the geometry comes from (`design_d.py`)

- The outlines come from `inlays.json`: w, h, R2.0, and the blank placement in `stock.blank.parts`.
- The features come from `engravings.design_D()`, run on that same json. So a `--measured` rebuild moves the rays' ends
  with the outline, as the CAD folder draws them.
- **The two kinds of moon shading are lambdas there, so they are fitted as exact shapes** and checked against the
  lambda's own mask on a 0.005 grid before anything uses them. Every differing cell is on the boundary.
  - A **half disc**: centre ±7.6, r 3.0, the lit half facing the full moon.
  - A **crescent**: the disc ±14.6 r 3.0 less the disc shifted 1.25 outward, r 2.94 (0.98 × 3.0, as engravings.py
    writes it).
  - The fitted shapes give exact inward offsets, built from arcs and lines, for the toolpaths, and exact distances for
    the check.
- The dark limbs and the rays are the design's own polylines and depths, used point for point.

## The program, section by section

The sections are in this order, and each section after the first has a restart file. The times are `nc_time.py`
figures (rapids at 1200, Z at most 600). **The total is about 12.6 min including the two tool loads.** The Carvera's own
figure runs longer; trust that one.

| # | Section | Tool | Min |
| --- | --- | --- | --- |
| 1 | Top inlay engraving: four moon shadings, each with its dark limb | T2 | 2.3 |
| 2 | Bottom inlay engraving: 16 sun rays | T2 | 0.7 |
| 3 | The two holes | T1 | 2.5 |
| 4 | Bottom inlay outline roughing | T1 | 0.8 |
| 5 | Top inlay outline roughing | T1 | 0.8 |
| 6 | Freeing both inlays, level by level | T1 | 3.2 |
| 7 | Finishing laps | T1 | 0.3 |

### 1–2. T2, the 30° V-bit (0.3 tip): engraving first, one inlay at a time

- **Engraving comes first, while the sheet is held all round.** Kai, 2026-12-04: with the outline cut first, the parts
  pushed down under the bit and the star chart didn't cut.
- **The top inlay goes first.** T2 arrives from the setter at the back right, so the top inlay is nearer. Its moons are
  cut right to left, nearest first. Each moon's shading is cut, then its limb.
- **Shadings are V-pockets 0.45 deep**, in levels of 0.2, 0.4 and 0.45 (the preset's 0.2 step).
  - At every level the tip runs the shape's exact outline, then inward offsets of it, **at most 0.14 apart**, down to
    0.1 short of the shape's inradius.
  - So every point of the shape is within 0.15 (the tip's radius) of the tip at full depth, and the floor is flat.
  - The flanks are the cone's own, running out from the outline, as the depth map draws them.
  - The levels zigzag, inside out and then outside in, so each level starts where the last one ended. The step down is
    a 0.2 plunge at F200.
  - **Why 0.14 and not 0.28 (under the 0.3 tip).** The first build used 0.28, and the check found bands 0.1 to 0.35
    shallow, in both kinds of moon. The reason is that a point with a loop 0.28 further in is near that loop only on a
    plain convex edge. Along a shape's ridge (its medial axis: the long one in a crescent, and the corner-to-centre
    curves in a half disc) the next loop may not come near at all. Only the loop just outside the point is always
    within the step, so the step must be under the tip's radius.
- **Each limb is one 0.20 pass** along the design's 60-point polyline.
- **The rays are cut root first, depth first, staying in their own groove.** Each level is exactly the design depth
  capped at that level, and a point is added where the taper crosses each level:
  1. root to tip at 0.20;
  2. back from the tip to the root at the smaller of the design depth and 0.40, which deepens as it comes in;
  3. a 0.1 plunge at the root, then out along the taper to where it is 0.40.

  So there is no travel between levels, and the last pass of every stretch follows the taper exactly. The rays are taken
  nearest first round the sun, starting from the end of the last moon.
- **Feeds: the library's aluminium engrave preset, S12000 F500, plunge F200.** The inlays README gave the same.
  - That is 0.042 a tooth on the single flute, which is the preset's own figure.
  - The heaviest move is 0.0044 mm³ a spindle turn (see "Feeds and loads").
  - Every plunge into metal is Z-only, 0.2 at most, at F200. Kai, 2026-12-11: T2 pecking deep in 6061 is too
    aggressive. Nothing here goes past 0.5.

**The short rays.** `engravings.py` draws a taper's depth at the closest point on the stroke. The real bit has a 0.3
flat tip: lengthwise along a taper, the tip at the deeper point just behind covers each spot.

- So **a tapered groove comes out deeper than the map by the taper's slope × 0.15**.
- The 16 rays are 0.99 to 14.4 long, all 0.5 to 0.2:
  - the two 0.99 rays come out 0.045 deeper;
  - the four 1.6 rays come out 0.028 deeper;
  - the other ten come out 0.017 deeper or less.
- The path follows the design stroke and its taper exactly, so this is the cutter's shape, not a path error. It is only
  ever deeper, never shallower, and it helps the "after sanding" rule.
- **The alternative.** The tapers could be shifted half a tip along, which splits the gap: shallow at the root, deep
  elsewhere.
  - That brings the 1.6 rays to ±0.014.
  - The 0.99 rays only come to ±0.023; nothing gets them under 0.02.
  - The program follows the design as drawn, roots at 0.50. **Kai's call** if he prefers the shift.

### 3. T1, the 3.175 single-flute O-flute: the two holes

- **Orbit r 1.5775: a 6.33 hole, 0.01 a side under the drawn 6.35, in one helix.**
  - The hole is the whole disc milled away, so there is never a slug.
  - At the design's own r 1.5875, the centre would sit exactly on the cutter's edge. A cutter only 0.01 under size
    would then leave a 0.01 needle standing.
  - 0.01 in, a cutter up to 0.02 under size still leaves nothing (check: core radius 0). The oak floor shows through
    the hole either way, and 0.01 a side is not visible.
- **The helix runs from Z0.5, so even with the zero touched 0.5 low it enters in air.**
  - It climbs (G3) at 0.1 a turn, the blades' and cam plates' pitch, at **F250**.
  - On a 6.33 hole the cutter's outer edge runs about twice as fast as its centre. At F300, the house figure, the
    chip at the wall would be 0.050; F250 keeps it at 0.042, Makera's slot figure.
- **The chips are cleared every 0.5 of depth**, as the cam plates' and base stack's bores are:
  1. in to the middle;
  2. G0 straight up to Z1 (the air blast clears the hole);
  3. a feed back down the open bore to 0.1 over the cut;
  4. back onto the orbit.
- **The helix goes to Z−2.15**, 0.15 into the tape ("just into the tape", as the brief says), with a full flat turn at the
  bottom. Then it goes to the middle and lifts straight out.
- The top hole is cut first (T1 also comes from the back), then the bottom one.
- **With the zero 0.5 high, the holes stay blind by 0.35.** The inlays still come free (below). The header says to look
  into each hole for tape before peeling. If there is metal there: touch Z0 off again and run `restart/from_section3_holes.cnc`.
  Everything after it cuts again in air, 0.5 deeper, which is still in the tape and board.

### 4–5. T1: the outlines, last. Roughing part by part

- **The channel runs 0.15 off the outline** (R + 0.15), climb, which on the outside is clockwise.
- **The seam is at the middle of each inlay's left end**, away from the clamp zone.
- **The entry** goes over the point 10 mm before the seam, G1 down to Z0.5, then follows the loop down to Z0 at the
  seam. That stretch is in air, unless the zero is 0.5 low, and then it is a shallow ramp.
- **Then ramp laps of 0.5 each, to −0.5, −1.0 and −1.5.**
  - Every lap takes exactly 0.5 from the one before, so the bite is constant and nothing is plunged.
  - A ramp started 0.5 over the top and then pitched 0.5 a lap would make lap 2 take 0.75 in places. That is why the
    air ramp lands on Z0.
- **Why 0.5 a lap and not the library preset's 0.2.**
  - Kai's 2 mm blades and cam plates were cut at 0.5 a lap, F500, S12000 (`../wing_base/README.md`: "as on the blade
    and cam plates Kai has already cut").
  - That is 0.066 mm³ a spindle turn, `wing_base`'s `LOAD_MAX`, under the 0.08 every aluminium check here holds to.
  - Makera's guidance is under 1 mm a pass.
  - The 0.2 preset is Makera's conservative figure. `wing_alu5` fell back to it only because Kai could not be asked
    that night. It would add about 2 min here: 7 laps a channel instead of 3.
- **Corners run at F350**, the straights at F500. Round a convex corner (centre radius 3.74), the slot's outer wall
  runs 1.42 × the centre's speed, so at F500 its chip would be 0.059. F350 keeps it at 0.042, and 0.046 mm³ a turn.
- **The load pass slowed 16 ramp moves from F500 to F490.** They measured 0.0661 mm³ a turn on the 0.02 map: a 0.5
  slot is 0.06615, a hair over the 0.066 cap. `wing_base` had the same.

### 6. Freeing both inlays: level by level, LAST

- **Laps at −1.75, −2.0 (the sheet), −2.15, −2.4 and −2.6, each across both inlays, then a flat lap at −2.6.** Small
  steps only at cut-out (Kai, 2026-12-04). The levels follow `--sheet`.
- **The order alternates** (top, bottom; bottom, top; and so on), so each level starts with the inlay the bit is
  already in, and that inlay's helix just carries on without a lift.
- **The other inlay is re-entered along its own ramp.** The bit goes over the point 6 mm before its seam, down to 0.2
  over the floor there (the cut floor moves with the zero, as `wing_alu5`'s entries do), then along the loop to the
  depth its last lap ended at. There is no plunge into the 0.25 step at the seam.
- **Why −2.6, 0.6 under the sheet.** Kai's zero-off rule says that with the zero touched 0.5 high, the parts must still
  come free.
  - With the zero 0.5 high and the sheet 0.05 thick, the sheet's underside is at program Z−2.55.
  - So the outline goes to −2.6, which nominally goes through the tape and into the board. That is why the board has to
    be 3 mm or more.
  - The two extra laps in tape and board cost about 0.9 min.
- **The holes go only to −2.15**, as the brief says (above).

### 7. Finishing laps: one each, full depth, to size

- **One climb lap each at Z−2.6, R off the outline: the inlay to size.** It runs at **F1200 S10000**, Kai's "finish
  fast" (2026-12-04) and the aluminium finishing the blades, cam plates and wing caps use.
- **It goes onto and off the wall on a quarter arc of r 0.15** about the seam, tangent to the lap.
  - So the cut grows from nothing to the 0.15 skim. This is the "ramped" entry: at full depth, in a channel already
    through, a Z ramp has nothing to do.
  - The bit comes down into the open channel at F200, in air, and leaves the same way.
- **The inlay the bit is already at is finished first.**
- The load pass slowed the two quarter arcs in to F520 and four straights to F1190, on the chip estimate. The arcs are
  short (0.24) and their engagement estimate is rough.
- **The 0.08 fit depends on this lap.**
  - The check proves that the lap's swept wall lies on the inlay outline to 0.0001, so the program is exact.
  - What it cannot know is the cutter's real diameter and runout. A cutter 0.01 small leaves each inlay 0.02 big, and
    the glue line 0.07 a side.
  - So the header says to **caliper each inlay before peeling it**. The inlays are still where they were on the tape. If
    one is more than 0.02 big, rebuild with `--fin-offset` set to half the excess and run
    `restart/from_section7_finishing.cnc` on the same zero (0.3 min). The check then holds the wall to the offset line.

## What happens when an inlay comes free on the tape

- **When it frees.** Each inlay comes free during the −2.15 lap, the first lap that passes 2.0 all round. From then on it
  is held only by the tape under it: about 480 mm² of it, the 38.5 × 13 outline less the hole.
- **The freeing laps don't touch it.** The −2.4 and −2.6 laps and the flat lap run at R + 0.15, so the bit's inner edge
  stays 0.15 off the inlay's wall, cutting tape and board only.
- **The finishing lap is the only cut on a freed inlay.**
  - It is a 0.15 skim over 2.0 at F1200 S10000: 0.036 mm³ a spindle turn, about half a roughing bite.
  - It climbs, so the cut pulls the bit along the wall rather than pushing the part away.
  - This is how the 2 mm blades and cam plates were finished: freed onto the tape, then one lap at F1200.
- **What could move it** is fluid under the tape, or a chip packed between the inlay and the waste.
  - Hence no fluid near the outlines and the air blast on.
  - The channel is 3.325 wide at the roughing offset, so the finishing lap has 0.15 of clearance on its waste side.
- **Nothing else comes loose.** The waste stays one piece: a 2.55 web between the two channels, and 1.35 to the front
  and left edges. The holes' discs are milled away entirely. The check counts the solid pieces after the program:
  - the frame, one;
  - each inlay, one;
  - anything else, none.
- **Before lifting the inlays off, slide a thin blade under them flat.** Don't lever on a hole's edge.

## Burrs, and the face sanded flush

- **The face.** T2 and the top of each hole raise a small burr on the face. **Leave it.**
  - The face is pressed flat in glue and sanded flush afterwards: the inlays README, "Flush", allows up to 0.10 proud.
  - Every engraved feature is at least 0.20 deep as cut: the limbs, the ray tips, and the 0.45 shadings. The check
    reads it off the simulated sheet along every feature.
  - So after 0.05 of sanding every feature is still at least 0.15 deep. The limbs and the ray tips sit exactly at that
    floor.
- **The back.** The outline and hole exits raise a burr on the back edge.
  - **Remove it flat** with a fine file or a scraper held flat, without rounding the top edge.
  - A burr on the back holds the plate off the panel floor, and a burr on the edge eats the 0.08 gap.
  - A rounded top edge makes the glue line show.
- **Marking.** Mark the back "T" or "B" and draw an arrow toward the neck (+Y on the blank). The two inlays are not
  interchangeable: the bottom one is too tall for the top panel. Either design reads the same turned end for end (the
  moons mirror each other, and the sun's rays repeat every half turn), so the arrow is for habit and the B/T is what
  matters.
- **Dry fit each inlay in its own panel before glue.** Keep glue off the hole footprints (the inlays README).

## Feeds and loads

| Tool, pass | S | F | Step | Chip at the edge | mm³ a turn (worst) | Source |
| --- | --- | --- | --- | --- | --- | --- |
| T2 engraving | 12000 | 500, plunge 200 | 0.2 levels | 0.042 (fz) | 0.0044 | library aluminium engrave preset (Makera), the inlays README |
| T1 helix holes | 12000 | 250 | 0.1 a turn | 0.042 at the wall | 0.0066 | the blades' pitch; F250 for the wall's chip |
| T1 channel, straights | 12000 | 500 (490 where measured over) | 0.5 a lap | 0.042 | 0.0659 | Kai's 2 mm plates (wing_base README), LOAD_MAX 0.066 |
| T1 channel, corners | 12000 | 350 | 0.5 a lap | 0.042 | 0.046 | the outer wall's speed |
| T1 finishing lap | 10000 | 1200 | 0.15 skim, full depth | 0.051 after thinning (fz 0.12) | 0.036 | Kai "finish fast"; the house aluminium finishing |

- **The checks' limits.**
  - T1: 0.066 mm³ a spindle turn.
  - T2: 0.005, which is a 0.2 level at 0.45–0.65 in the blades' deepest groove at the same preset.
  - Chip at the edge, 0.042, Makera's aluminium slot and engrave figure, for any T1 cut half its width or wider, and for
    T2.
  - Chip at the edge, 0.052, for a T1 skim under half the width: the finishing lap Kai already runs.
- **How the chip is estimated.** It is fz × the radial thinning (2√(k(1−k)), from the engagement the simulation
  measures) × the edge's speed on an arc.
- **Before writing,** the writer simulates the program and slows any move over its limit. Only F words change. It ended
  with 22 moves slowed: 16 at F490, 4 at F1190 and the 2 arcs in at F520.

## Checks (`inlays_check.py`, `nc/check.json`)

All of these pass on the default build.

1. **Text rules**, on the program and all six restarts. These are `cams_nc.prog_rules`, plus arc and rapid-height
   checks:
   - every comment is one plain `( )` at the line's end, with no `;` and no bracket inside;
   - after each M6, no Z move comes before the first XY move, which carries Z20;
   - the first move into the sheet is a feed;
   - no rapid goes down under Z1, and no XY rapid runs under Z2;
   - Z feed is at most 200 (the limit is 600), F at most 1200, S at most 12000 (the limit is 13000);
   - G90 comes first and M30 last;
   - 364 arcs, each with the same radius at both ends to 0.002. The shortest that is not a full circle is 0.236; the 56
     full circles are the helix turns.
   - Two tool changes, T2 then T1.
   - Each restart is the original's moves from its section on (F words aside, and its first rapid carries Z20).
2. **Rapids**, on the 0.02 height map with the real tools. No rapid takes metal off. With the zero right, none but a
   straight lift comes within 0.3 of metal; the least is 1.0.
3. **Engraving against design D, cell by cell on the 0.02 map.** About 1.2 million cells per inlay are compared.
   - **Against what a 0.3-tip 30° V cuts following design D's features at their depths:** within **0.0020 (top)** and
     **0.0033 (bottom)**, against the 0.02 limit.
   - **Against the depth maps as `engravings.py` draws them:** within **0.0020 (top)** and **0.0072 (bottom)**, except on
     the tapered rays. There the cut is 0.000 to 0.047 deeper, never shallower ("The short rays" above): 8.8 mm², all on
     the bottom inlay's rays.
4. **Holes.**
   - Every cell inside r 3.125 is through, on both inlays.
   - The orbit is 1.5775. The core left is 0 for a nominal cutter and 0 for one 0.02 small.
   - Each hole goes to Z−2.15 with a flat turn at the bottom.
5. **Outlines, exactly, from the posted moves.**
   - Each inlay's through wall, the tool centres below the sheet less R, lies on the inlay outline to **0.0000**, over
     about 10,000 outline points each. So they are cut to size: 38.541 × 13.445 and 38.541 × 12.941.
   - No T1 centre below the top comes nearer an outline than R, and none is inside an inlay outside its hole.
   - On the map both inlays are freed. The solid pieces are the frame, one, and each inlay, one, measured 38.54 × 13.44
     and 38.54 × 12.94 on the grid. Nothing else is loose.
6. **Zero off, and sheet thickness.** These cases were run:
   - X ±0.5;
   - Y ±0.5;
   - Z 0.5 low;
   - Z 0.5 high;
   - the sheet 0.05 thicker;
   - the sheet 0.05 thinner;
   - Z 0.5 high with the sheet 0.05 thicker.

   **In every case no rapid takes metal off, and both inlays come free with nothing loose.** The least rapid clearance is
   0.5, with the zero low. The holes are through in all but the two "Z high" cases, where they stay blind (section 3).
7. **Loads.**
   - Every T1 move is at most 0.0659 mm³ a spindle turn, under 0.066.
   - Every T2 move is at most 0.0044, under 0.005.
   - Every move's chip is under its limit (above).
   - No T1 move plunges into metal. The 48 T2 plunges are 0.2 at most, at F200.
8. **Reach, shank and collet.**
   - T1 goes to Z−2.6 with 12 of flute: 2.0 of metal, and its shank is 9.4 over the top.
   - T2 goes to −0.5 with a 5.36 cone, and its shank is 4.86 over the top.
   - The collet nut is at least 17.4 over the sheet, against clamps of 15 or less.
9. **The skill's `fixture_check.py`: no issues.** It was run with:
   - the blank's corner in the L-bracket corner (bed 15, 15), on a 3 mm board;
   - two example clamps, X 88–125 Y 40–52 and X 20–32 Y 88–125, 12 tall;
   - the bracket taken as 12 over the bed. Its height is not measured: this is the skill's assumption.

## Not done, or assumed

- **No caliper readings yet.**
  - The oak panels are built at the program's sizes: bottom 38.701 × 13.605, top 38.701 × 13.101.
  - The sheet is built at 2.00.
  - Measure, then rebuild with `--measured` and `--sheet` if anything is more than 0.02 (panels) or 0.03 (sheet) off.
- **Not sent to the machine or delivered.** This is the one program Kai runs, `nc/pendant_inlays_D_ALL_IN_ONE.cnc`.
- **The bracket height and the clamp kit are not known.** The bed check uses the skill's assumptions (above).
- **The engravings are in no STEP**, and nothing is in the Fusion master (the inlays README).
