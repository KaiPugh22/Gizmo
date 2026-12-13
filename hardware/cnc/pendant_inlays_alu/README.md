# Pendant inlays, design D, in 2 mm 6061: the Z1 program (2026-12-13)

Kai picked design D, "pierced moons and sun", for both inlays on 2026-12-13
(`../../cad/pendant/inlays/README.md`, "Engraving proposals").

- **Top inlay, 38.541 × 12.941.** The triple moon: crescent, quarter, the FULL moon cut through 6.35 so the oak shows,
  quarter, crescent.
- **Bottom inlay, 38.541 × 13.445.** The sun cut through 6.35, with sixteen tapered rays.

Both inlays are 2.0 thick with R2.0 corners and a fit of 0.08 a side. They are cut from one 100 × 100 × 2 blank in **one
setup and one program**.

**Status.** The program is built, both reviews' findings are fixed ("Review fixes, 2026-12-13" at the end), and every
check passes. Nothing has been sent to the machine and nothing is cut. The oak panels and the sheet have not been
measured yet, so it is built for the program's panel sizes, panels 2.00 deep and a 2.00 sheet.

```bash
~/.local/share/crown-cad/bin/python -I hardware/cnc/pendant_inlays_alu/inlays_nc.py      # ~2 min: build, check, sheet
... inlays_nc.py --measured "bottom=38.72x13.61,top=38.71x13.11"   # the oak panels by calipers
... inlays_nc.py --sheet 2.03                                      # the sheet as measured
... inlays_nc.py --depth "bottom=1.98,top=2.00"                    # the panels' depth at the middle, by calipers
... inlays_nc.py --fin-offset 0.01                                 # the finishing lap 0.01 further in ("The 0.08 fit")
```

- `--measured` runs `../../cad/pendant/inlays/inlays.py --measured` and then `engravings.py`. **This rewrites the CAD
  folder's** `inlays.json`, STEP, STL and pictures for the measured panels, which is what that folder expects. The
  program is then built from them.
- `--allow` is passed to `inlays.py` in the same way.
- `--depth` sets how much of the face is sanded off after glue, and so how much deeper the engraving is cut ("Review
  fixes", 1). `--proud P` sets that extra depth by hand instead; the checks still hold it to the sanding rule.
- All of them go in one command, for example `--measured "..." --depth "..." --sheet 2.03`.
- Any check that fails makes the writer exit non-zero with `FAILED ... DO NOT RUN THE PROGRAM`.

| File | What it is |
| --- | --- |
| `nc/pendant_inlays_D_ALL_IN_ONE.cnc` | **the program Kai runs**: T2 then T1, 1492 lines |
| `nc/restart/from_section<N>_<what>.cnc` | a restart at the start of every section after the first (sections 2 to 7), after a stop: its line 2 says when to touch the zero |
| `nc/recover/finishing_again_SAME_ZERO.cnc` | the finishing laps alone, run only after a `--fin-offset` rebuild, on the zero the inlays were cut on ("7. Finishing laps") |
| `nc/build.json` | every number the build used, each section's lines and minutes, the moves slowed for load |
| `nc/check.json` | every check's result (below) |
| `nc/sim.npz`, `nc/bed.svg` | the simulated sheet (for the setup sheet), and the skill's fixture check drawn on the bed |
| `sheet.png` | the setup sheet: the blank as it lies, both inlays, holes, clamp zone, XY0, Z0, the tools in order and their times |
| `inlays_nc.py` | the writer |
| `design_d.py` | design D read from the CAD folder: outlines, placement, features, and the exact analytic shapes |
| `inlays_sim.py` | the height map: own G-code parser, the real T1 and T2 shapes, material per move |
| `inlays_check.py` | every check; writes `check.json`, exits 1 on any problem |
| `inlays_sheet.py` | draws `sheet.png` |
| `review_geometry.md`, `review_machine.md` | the two reviews of 2026-12-13, fixed as "Review fixes" says |
| `superseded/` | what each fix replaced, dated |

## The setup

![setup sheet](sheet.png)

- **Blank: 100 × 100 × 2.00 6061.** Measure the thickness: 1.95 to 2.05 is expected. If it is more than 0.03 off,
  rebuild with `--sheet`. The thickness sets the freeing levels and the hole depth, and how much is sanded off the face.
- **The oak panels: width, height, and depth at the middle**, as the CAD README's "Measure before cutting" asks.
  - Width or height more than 0.02 off the program's: rebuild with `--measured`.
  - Depth more than 0.02 off 2.00: rebuild with `--depth`. What is sanded off the face after glue is the sheet less the
    depth plus about 0.04 of glue line, and the engraving is cut that much deeper ("Review fixes", 1). The build refuses
    a panel that would leave more than 0.20 to sand (under 1.84 deep in a 2.00 sheet): then the plate's back wants
    facing, or thinner stock.
- **XY0 is the blank's front-left corner. Z0 is the sheet top**, touched off at **X24 Y22.7**. That spot is on the web
  between the two inlays: it is next to the work (a bowed sheet is touched where it is cut) and is never cut. Z0 stays
  for both tools, because the Carvera measures each tool on its setter.
- **Touch Z0 off with paper, then jog down the paper's thickness (about 0.1; caliper the paper) and set Z0 there.** A
  paper zero left as it is engraves every line that much shallower ("Review fixes", 7).
- **The inlays sit where inlays.json puts them, long along X and not turned.** Each inlay's own frame (x right as seen
  from the front, y toward the neck) is the blank's X and Y. So **the neck end of both inlays is +Y**, the back of the
  machine.
  - The bottom inlay is at X 4.675–43.216, Y 4.675–18.120.
  - The top inlay is at X 4.675–43.216, Y 27.320–40.261.
  - The holes' centres are at X23.9455 Y11.3975 and X23.9455 Y33.7905.
- **Holding: X-Fasten tape under the whole blank, on a flat sacrificial board 3 mm or more thick.** The outlines and
  the holes go 0.60 under the sheet (see "3. The holes" and "6. Freeing"). The cut ends 1.35 inside the front and left edges: the roughing channel's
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
figures (rapids at 1200, Z at most 600). **The total is about 13.1 min including the two tool loads.** The Carvera's own
figure runs longer; trust that one.

| # | Section | Tool | Min |
| --- | --- | --- | --- |
| 1 | Top inlay engraving: four moon shadings, each with its dark limb | T2 | 2.4 |
| 2 | Bottom inlay engraving: 16 sun rays | T2 | 0.7 |
| 3 | The two holes | T1 | 2.9 |
| 4 | Bottom inlay outline roughing | T1 | 0.8 |
| 5 | Top inlay outline roughing | T1 | 0.8 |
| 6 | Freeing both inlays, level by level | T1 | 3.2 |
| 7 | Finishing laps | T1 | 0.3 |

### 1–2. T2, the 30° V-bit (0.3 tip): engraving first, one inlay at a time

- **Engraving comes first, while the sheet is held all round.** Kai, 2026-12-04: with the outline cut first, the parts
  pushed down under the bit and the star chart didn't cut.
- **The top inlay goes first.** T2 arrives from the setter at the back right, so the top inlay is nearer. Its moons are
  cut right to left, nearest first. Each moon's shading is cut, then its limb.
- **Every T2 depth is design D's plus what is sanded off the face after glue: 0.04 as built** ("Review fixes", 1). So
  the shadings are 0.49, the limbs 0.24 and the rays 0.54 to 0.24 as cut, and design D's 0.45, 0.20 and 0.50 to 0.20
  once the face is sanded flush.
- **The levels are equal, 0.2 or less each** (the preset's step): 0.163, 0.327 and 0.49 on a shading, 0.12 and 0.24 on
  a limb, 0.18, 0.36 and 0.54 on the rays. Equal levels leave no thin last level when the depth grows.
- **Shadings are V-pockets** cut level by level.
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
- **Each limb is two passes, 0.12 then 0.24,** along the design's 60-point polyline.
- **The rays are cut root first, depth first, staying in their own groove.** Each level is exactly the design depth
  capped at that level, and a point is added where the taper crosses each level:
  1. root to tip at 0.18;
  2. back from the tip to the root at the smaller of the depth and 0.36, which deepens as it comes in;
  3. a 0.18 plunge at the root, then out along the taper to where it is 0.36.

  So there is no travel between levels, and the last pass of every stretch follows the taper exactly. The rays are taken
  nearest first round the sun, starting from the end of the last moon.
- **Feeds: the library's aluminium engrave preset, S12000 F500, plunge F200.** The inlays README gave the same.
  - That is 0.042 a tooth on the single flute, which is the preset's own figure.
  - The heaviest move is 0.0036 mm³ a spindle turn (see "Feeds and loads").
  - Every plunge into metal is Z-only, 0.18 at most, at F200. Kai, 2026-12-11: T2 pecking deep marks in 6061 is too
    aggressive. No level here is deeper than 0.18, and the deepest groove is 0.54, against the 0.6–0.8 Kai asked for
    when engraving (2026-12-04).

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
- **The helix goes to Z−2.6, as deep as the outlines**, with a full flat turn at the bottom, then to the middle and
  straight out. So whenever the parts come free the holes are through too, and no skin can be found only after the
  inlays are loose ("Review fixes", 6). The brief's "just into the tape" (−2.15) left 0.02 of margin against a paper
  zero on a 2.03 sheet.
- The top hole is cut first (T1 also comes from the back), then the bottom one.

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
- **Every straight that takes the full 0.5 runs F490** (22 moves). A 0.5 slot at F500 is 0.06615 mm³ a turn, a hair
  over the 0.066 cap (`wing_base` had the same). The first build slowed only the 16 that its averaged grid figure caught;
  the load is now read at the deepest bite ahead of the cutter, exactly ("Review fixes", 9).

### 6. Freeing both inlays: level by level, LAST

- **Laps at −1.75, −2.0 (the sheet), −2.15, −2.4 and −2.6, each across both inlays, then a flat lap at −2.6.** Small
  steps only at cut-out (Kai, 2026-12-04). The levels follow `--sheet`.
- **The laps take 0.25 or less, except the first one on each inlay**, which takes 0.49 just past its seam, falling to
  0.25 round the lap. The roughing ends on its ramp, so the floor just past the seam is still at −1.0. That is the
  roughing's own bite (0.0652 mm³ a turn at F500, under 0.066), and the check now holds the program's comment to it.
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
  - What it cannot know is the cutter's real diameter and runout. A cutter 0.02 small (in diameter) leaves each inlay
    0.02 big, and the glue line 0.07 a side.
  - **Before peeling, the header says:**
    1. Press each inlay down and look that it sits where it was cut, the channel even all round.
    2. **Read the cutter off a hole**, inside jaws: the same T1 cut it, with the same runout. The cutter's real size is
       the hole less 3.155 (the orbit's diameter), so a 6.31 hole means a cutter 0.02 small.
    3. Caliper each inlay both ways **at mid-thickness**, below the burr the climb lap leaves on the top edge.
    4. **Only if an inlay is more than 0.02 big and its hole reads small by the same amount (within 0.01)**, rebuild with
       `--fin-offset` set to half the excess and run `recover/finishing_again_SAME_ZERO.cnc`, **touching neither XY0
       nor Z0** (0.3 min). Its line 2 says so. The check then holds the wall to the offset line.
  - The restart files are for a stop, not for this: XY0 set again by eye would put the laps into freed inlays.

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
  - The face is pressed flat in glue and sanded flush afterwards. What comes off is the sheet less the panel's depth
    plus the glue line, 0.03 to 0.05 (the inlays README, "Flush"): 0.04 for a 2.00 sheet in a 2.00 panel, 0.09 for a
    2.05 sheet, 0.19 if 0.15 had already been sanded off the oak.
  - The engraving is cut that much deeper, so the sanded face is design D: limbs and ray tips 0.20, shadings 0.45. The
    check reads every feature off the simulated sheet: as cut at least 0.24, after the sanding at least 0.20, and 0.15
    with the zero also 0.05 high.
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
| T2 engraving | 12000 | 500, plunge 200 | equal levels, 0.18 at most | 0.042 (fz) | 0.0036 | library aluminium engrave preset (Makera), the inlays README |
| T1 helix holes | 12000 | 250 | 0.1 a turn | 0.042 at the wall | 0.0066 | the blades' pitch; F250 for the wall's chip |
| T1 channel, straights | 12000 | 490 where it takes the full 0.5, else 500 | 0.5 a lap | 0.042 | 0.0652 | Kai's 2 mm plates (wing_base README), LOAD_MAX 0.066 |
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
- **How the load is read.** Two ways, the larger counts: the volume a move removes on the 0.02 map over its spindle
  turns (an average along the move), and for T1 the deepest bite ahead of the cutter times the full width
  (`inlays_sim.lead_bites`, exact, off the posted moves).
- **Before writing,** the writer simulates the program and slows any move over its limit. Only F words change. It ended
  with 28 moves slowed: 22 at F490, 4 at F1190 and the 2 arcs in at F520.

## Checks (`inlays_check.py`, `nc/check.json`)

All of these pass on the default build. The ones marked **(review)** were added on 2026-12-13, one for each finding
("Review fixes").

1. **Text rules**, on the program, all six restarts and the recovery file. These are `cams_nc.prog_rules`, plus arc and
   rapid-height checks:
   - every comment is one plain `( )` at the line's end, with no `;` and no bracket inside;
   - after each M6, no Z move comes before the first XY move, which carries Z20;
   - the first move into the sheet is a feed;
   - no rapid goes down under Z1, and no XY rapid runs under Z2;
   - Z feed is at most 200 (the limit is 600), F at most 1200, S at most 12000 (the limit is 13000);
   - G90 comes first and M30 last;
   - 372 arcs, each with the same radius at both ends to 0.002. The shortest that is not a full circle is 0.236; the 64
     full circles are the helix turns.
   - Two tool changes, T2 then T1.
   - Each restart is the original's moves from its section on (F words aside, and its first rapid carries Z20), and
     the recovery file is the finishing section's moves.
2. **The headers (review).** In every file: MEASURE FIRST asks for the panels' depth; AT THE START names the file's own
   first tool, and a T2 start says to touch off with paper and jog down its thickness; a one-tool file has no tool-change
   line; BEFORE PEELING gauges the cutter by the hole, reads the inlays at mid-thickness and sends the recovery to
   `recover/` touching neither XY0 nor Z0, never to a restart file; a restart's line 2 keeps the zero after a stop and
   sets it again only if it was lost; the recovery's line 2 says not to touch it; and no "set XY0 again" is
   unconditional.
3. **The docs (review).** This README no longer carries the statements the review found wrong, and has this section;
   the CAD README points at the program's clamp line.
4. **Rapids**, on the 0.02 height map with the real tools. No rapid takes metal off. With the zero right, none but a
   straight lift comes within 0.3 of metal; the least is 1.0.
5. **Engraving against design D, cell by cell on the 0.02 map, on the face once sanded** by the amount the engraving
   was deepened (0.04). About 1.2 million cells per inlay are compared.
   - **Against what a 0.3-tip 30° V cuts following design D's features at their depths:** within **0.0020 (top)** and
     **0.0033 (bottom)**, against the 0.02 limit.
   - **Against the depth maps as `engravings.py` draws them:** within **0.0020 (top)** and **0.0072 (bottom)**, except on
     the tapered rays. There the cut is 0.000 to 0.047 deeper, never shallower ("The short rays" above): 8.8 mm², all on
     the bottom inlay's rays.
   - **Depth after sanding (review).** Every feature is at least 0.24 deep as cut, 0.20 after the sanding, and 0.15 if
     the zero was also 0.05 high: the rule is 0.15.
   - **The CAD folder's rules (review), on the finished face and as cut.** Every cut's edge 1.0 inside the outline and
     0.35 of metal between separate cuts; as cut, each V is 0.268 × 0.04 wider a side, so 0.989 and 0.329. Found: the
     bottom 0.996 from the outline and 0.56 between cuts (0.985 and 0.55 as cut), the top 1.47 and 0.38 (1.46 and 0.37
     as cut). The grid reads these to 0.02.
6. **Holes.**
   - Every cell inside r 3.125 is through, on both inlays.
   - The orbit is 1.5775. The core left is 0 for a nominal cutter and 0 for one 0.02 small.
   - **Each hole goes to Z−2.6, the outlines' depth (review)**, with a flat turn at the bottom.
7. **Outlines, exactly, from the posted moves.**
   - Each inlay's through wall, the tool centres below the sheet less R, lies on the inlay outline to **0.0000**, over
     about 10,000 outline points each. So they are cut to size: 38.541 × 13.445 and 38.541 × 12.941.
   - No T1 centre below the top comes nearer an outline than R, and none is inside an inlay outside its hole.
   - On the map both inlays are freed. The solid pieces are the frame, one, and each inlay, one. Nothing else is loose.
   - The cuts stay 1.35 inside the front and left edges and 3.0 short of the clamp line.
8. **Zero off, and sheet thickness.** These cases were run: X ±0.5; Y ±0.5; Z 0.5 low; Z 0.5 high; the sheet 0.05
   thicker; the sheet 0.05 thinner; Z 0.5 high with the sheet 0.05 thicker.

   **In every case no rapid takes metal off, both inlays come free with nothing loose, and both holes are through
   (review: the holes' check now fails the build).** The least rapid clearance is 0.5, with the zero low.
9. **Loads.**
   - Every T1 move is at most 0.0652 mm³ a spindle turn, under 0.066, read both as the average over the move and at the
     deepest bite ahead of the cutter **(review)**.
   - Every T2 move is at most 0.0036, under 0.005.
   - Every move's chip is under its limit (above).
   - No T1 move plunges into metal. The 68 T2 plunges are 0.18 at most, at F200.
   - **The freeing laps (review):** the first level bites 0.49 at most, the later ones 0.25, and the section's comment
     must say the same numbers.
10. **Reach, shank and collet.**
    - T1 goes to Z−2.6 with 12 of flute: 2.0 of metal, and its shank is 9.4 over the top.
    - T2 goes to −0.54 with a 5.36 cone, and its shank is 4.82 over the top.
    - The collet nut is at least 17.4 over the sheet, against clamps of 15 or less.
11. **The skill's `fixture_check.py`: no issues.** It was run with:
    - the blank's corner in the L-bracket corner (bed 15, 15), on a 3 mm board;
    - two example clamps, X 88–125 Y 40–52 and X 20–32 Y 88–125, 12 tall;
    - the bracket taken as 12 over the bed. Its height is not measured: this is the skill's assumption.
12. **The sheet (review).** `inlays_sheet.py` refuses to write `sheet.png` unless the clamp zone is solid orange and the
    parts' box is not.

## Not done, or assumed

- **No caliper readings yet.**
  - The oak panels are built at the program's sizes: bottom 38.701 × 13.605, top 38.701 × 13.101, both 2.00 deep.
  - The sheet is built at 2.00.
  - Measure, then rebuild with `--measured`, `--depth` and `--sheet` if anything is more than 0.02 (panels) or 0.03
    (sheet) off.
- **The glue line is taken as 0.04**, the middle of the CAD README's 0.03 to 0.05. A pressed line thinner than that
  leaves the engraving up to 0.01 deeper after sanding; a thicker one, up to 0.01 shallower.
- **Not sent to the machine or delivered.** This is the one program Kai runs, `nc/pendant_inlays_D_ALL_IN_ONE.cnc`.
- **The bracket height and the clamp kit are not known.** The bed check uses the skill's assumptions (above).
- **The engravings are in no STEP**, and nothing is in the Fusion master (the inlays README).
- **`--measured`, `--allow` and `--depth` with real numbers are not run here:** `--measured` and `--allow` rewrite the
  CAD folder's files. `--depth` was tried in a scratch run only (below).

## Review fixes, 2026-12-13

Two independent reviews (`review_geometry.md`, `review_machine.md`) found four major and six minor points. Each was
reproduced on the old program first, fixed in the writer, and given a check so that it cannot come back. The old
programs, scripts, checks, sheet and this README are in `superseded/before_review_fixes_2026-12-13/`.

1. **The panels' depth was never asked for, and the sanding was taken as 0.05 (geometry, major).** Reproduced: the
   old limbs and ray tips were 0.20 as cut. With a 2.05 sheet in a 2.00 panel 0.09 comes off the face, leaving 0.11;
   with 0.15 already off the oak, 0.19 comes off and they are gone.
   - Fix: the header and this README ask for the depth at each panel's middle. `--depth` sets it (default 2.00).
     Sanded = sheet − depth + 0.04 of glue, per inlay, and **every T2 depth is that much deeper**, rounded up to 0.01. A
     V groove deepened by P and sanded by P is design D's groove exactly. The build refuses more than 0.20 to sand.
   - As built, 0.04: shadings 0.49, limbs 0.24, rays 0.54 to 0.24.
   - Checks: the engraving is compared with design D on the sanded face; every feature must be 0.15 deep after the
     sanding even with the zero 0.05 high; the edge and land rules hold on the sanded face and, widened by 0.268 P a
     side, as cut.
2. **The README's cutter arithmetic was out by two (geometry, minor).** Reproduced: a cutter 0.01 small in diameter
   moves each wall 0.005, so the inlay is 0.01 big. Fixed in "7. Finishing laps". Check: the old sentence fails the docs
   check.
3. **Calipering an inlay on the tape was the only gauge of the cutter (geometry, minor).** Fix: the header reads the
   cutter off a hole on inside jaws (the hole less 3.155), reads the inlays at mid-thickness below the top burr, and
   calls the recovery lap only when the two agree within 0.01, after pressing the parts down. Check: the BEFORE PEELING
   line must say all of it.
4. **The old sheet's clamp label, "only in the orange", could be read as the box round the parts (geometry, minor).** Reproduced on the old
   sheet: the strong orange lines bounded the parts and the clamp zone was a faint tint. Fix: the clamp zone is solid
   orange with "CLAMPS ONLY ON THE SOLID ORANGE", and the parts' box is outlined in grey with "NO CLAMP inside the grey
   box". Check: the sheet script samples both and refuses to write otherwise.
5. **The restarts said "set XY0 again", while both in-place recoveries needed XY left alone (machine, major).**
   Reproduced: running the old `from_section3_holes.cnc` with XY0 set 0.3 off cut about 5 mm² of each freed inlay, to
   full depth.
   - Fix: every restart's line 2 now says to touch nothing after a stop and to set the zero again only if it was lost,
     and the freeing and finishing restarts add "not once the freeing has passed Z−2.0". The oversize recovery has its
     own file, `recover/finishing_again_SAME_ZERO.cnc`, whose line 2 says not to touch XY0 or Z0. The hole recovery is
     gone (next point).
   - Check: the restart and recovery headers, as in "Checks" 2, and the recovery's moves are the finishing section's.
6. **The holes stopped at −2.15 while the outlines went to −2.6 (machine, major).** Reproduced: a 2.03 sheet and a
   0.1 paper zero left 0.02; 0.15 high left a skin, found only once the inlays were free. Fix: the holes go to the
   outlines' depth, Z−2.6 (it follows `--sheet`). That is 4.5 more turns and one more chip lift a hole, +0.4 min. Check:
   the holes' depth must equal the outlines', and every zero-off case must leave both holes through.
7. **The header did not say how to touch off Z (machine, major).** Reproduced: a paper zero (about 0.1 high) left the
   old limbs and ray tips 0.10 deep, 0.06 after sanding. Fix: the start line says to touch off with paper, jog down the
   paper's thickness and set Z0 there, and the deepened engraving (1) leaves 0.05 over the 0.15 rule for what is left of
   a zero error. Check: a T2 start line must say it.
8. **The T1-only restarts carried the full program's T2 start and tool-change lines (machine, minor).** Fix: each file's
   AT THE START names its own first tool, and a one-tool file has no tool-change line. Check: as "Checks" 2.
9. **The first freeing lap took 0.5 at the seam, not "0.25 or less" (machine, minor).** Reproduced, though measured
   exactly the bite is 0.493 and the load 0.0652, under the cap: the reviewer's 0.0661 is the bite taken right at the
   seam point, which the previous lap had already cut. Fix: the section's comment and this README say "0.25 or less,
   the first on each inlay up to 0.50 just past its seam". The loads are now also read at the deepest bite ahead of the
   cutter, exactly (`inlays_sim.lead_bites`), which put every full-0.5 roughing straight at F490. Check: the freeing
   bites measured exactly must match the comment's numbers.
10. **The CAD README still gave the clamp line as 49.4 / 46.4 (machine, minor).** Fix: a line under it there says the
    program's 49.6 / 46.6 governs, and why; the old README is in that folder's `superseded/`. Check: the docs check
    looks for the pointer.

**Tried in a scratch copy of the folder** (the CAD folder read, nothing in the repo written):

- `--sheet 2.05 --depth "bottom=1.98,top=2.00"`: 0.11 and 0.09 to sand, the engraving cut that much deeper (bottom
  rays 0.61 at the root). Levels to −2.65, holes too. All checks pass: on the sanded face within 0.0033 of design D, the
  edge rule 0.996 and the land 0.38; as cut 0.965 and 0.34, inside the widened rules; every zero-off case frees both
  inlays with both holes through.
- `--fin-offset 0.02`: the walls land exactly 0.02 in (38.501 × 13.405 and 38.501 × 12.901), and the recovery file is
  the finishing section, its line 2 saying it was built with 0.020. All checks pass.
- `--depth bottom=1.80`: refused, 0.24 to sand.
- **The new checks catch the old faults**, each put back in turn: the restart's old line 2, the old README sentence, a
  freeing comment that understates the first lap, holes to −2.15, a start line without the paper touch-off, and
  `--proud 0` (features 0.11 deep after sanding with the zero 0.05 high). Each failed the check.
