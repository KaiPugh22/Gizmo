# Band caps: shapes that are not rectangles and not stepped

Written 2026-11-29. Offline only: nothing was built in Fusion, nothing in
`headband.py` or `fusion_master.py` was changed, and nothing was cut. The
sheet is [`../caps-options.png`](../caps-options.png). The exact geometry and
every number below are in [`../caps_design.json`](../caps_design.json). Both
are written by [`../tools/cap_shapes.py`](../tools/cap_shapes.py) from the
dials at its top:

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/master/tools/cap_shapes.py           # about 7 min
~/.local/share/crown-cad/bin/python -I hardware/cad/master/tools/cap_shapes.py --sheet   # the sheet only, from the JSON, about 1 min
```

## What Kai said

All on 2026-11-29, word for word:

- "I also want the band caps to not be just rectangles"
- "I want it to not be stepped"
- "yeah so the caps need to have cooler shaps"

## The reading

**"The band caps"** are read as two families of wooden parts.

- **The two hub covers**, either side of the eye, over the aluminium arms'
  roots. They are built by `stage_hubcovers()` and `hub_cover_body()` in
  `fusion_master.py`.
- **The band's wooden covers** on the headband: `keystone`, `plate1`,
  `plate1_short` and `plate2`, built by `wood_covers()` and
  `build_wood_cover()` in `headband.py`. Each L cover is the mirror of its R
  cover. In the crown, the master's saddle replaces the keystone, so the band
  covers that show are plate1 and plate2.

The round pad caps and the LED covers are not band caps and are not touched.

**"Not just rectangles"** means the outline. For a hub cover that is the
outline seen from the front of the crown. For a band cover it is the outline
seen from outside the head.

**"Not stepped"** means one continuous outer face per cap. A crowned or flat
face is fine. A raised block on a lower ledge is not. Today's hub cover is
the step (the "now" tiles on the sheet show it):

- the hood over the diagonal arm's tab is 14.7 mm deep;
- the half below it is 7.0 mm deep, because the ear and the straight arm's
  tab are behind it;
- from the side that is a ledge 7.35 mm deep (measured);
- the front is a flat plane with a 1.5 chamfer, and the eye-side edge has a
  0.4 mm jog at x −0.5.

The band covers are not stepped today, only rectangular.

## What could move and what could not

These were read from the code, then measured on the replayed solids.

**Hub cover.** `cap_shapes.py` rebuilds `hub_cover_body()` line for line as
point tests. With today's numbers it matches `fusion_master.py`'s own solid
to 0 voxels at 0.1 mm, on both sides. Every cut in it is kept:

- the eye's nose and flank;
- the seat on the ear;
- the pocket over the diagonal tab;
- the saddle's front;
- the straight arm relief;
- the hidden M3 head;
- the outer M3 and its counterbore.

What could move:

- **Outward and downward, freely.** In front of the face there is nothing.
  Below the saddle there is only air in front of the brow, at least 25 mm
  off the forehead.
- **Up, freely, as long as the hood's pocket goes up with it.** The pocket
  keeps 3.6 mm between the hood and the diagonal arm wherever the arm runs.
- **Back, only outboard of the ear's end** (y > 48.0, `SADDLE_XL` + 0.5).
  Nearer the eye, the ear (3.0), the tab (4.0) and the saddle are behind the
  lower half.

Two numbers fix the side view:

- the straight arm's top edge comes up to x −7.46;
- the diagonal tab's outer screw head comes down to x −4.85.

That leaves 2.0 mm between them, so the hood cannot taper down to the lower
half's depth without opening the wall round that head. The pick gets round
this another way (below).

**Band cover.** `cap_shapes.py` recomputes each cover in its own milling frame
from `headband.py`'s functions. Its figures for today's covers agree with the
ones `next-pass.md` quotes:

| cover | wood behind the groove over a notch | wood under the kerf |
|---|---|---|
| plate1 | 1.65 (quoted 1.64) | 1.45 (quoted 1.45) |
| plate1_short | 1.67 (quoted 1.66) | 1.47 (quoted 1.46) |

What pins the band cover:

- **The bottom edge.** The hood kerf sits 2.0 above it, and the arms hang
  below it.
- **plate1's front end.** The `pod_forehead` notch runs 0.9 past it, so an
  end round there must sit beyond the notch wall. That forces an overhang of
  at least 3.9 (the 3.0 round plus 0.9).
- **The saddle's lobe in the crown.** It is 6.5 off plate1's front end
  (measured on the replayed saddle), so the overhang cannot be much more.
- **The elastic anchor**, at plate2's back end and plate1_short's back end.

So the top edge is where a band cover's shape can go. The ends only get a
4.0 overhang and round corners.

## The options

All eight keep every bolt, counterbore, countersink, clearance and pocket
listed below. One of them, B, leaves a feather of wood that would need
fixing. Each is drawn on the sheet in the crown, as worn.

**Hub covers** (the face is the same on all four: flat at today's z −5.89,
rounded over at every edge, R3.0 on the outer edges, R1.9 on the top edge
over the hood, R1.5 on the eye side):

- **A, corona arc.** The outer edge is an arc round the eye's own centre
  (r 58), and the top and bottom edges are radii of the eye. The eye reads
  as the sun's disc, the covers as its corona and the four arms as its rays.
- **B, crescent cradle.** A crescent hugs the eye from x −31.7 to 10.3, like
  the two moons on the front. **As drawn it fails one check.** Its top horn
  runs over the diagonal tab's pocket, and the wood between the horn's
  outboard edge and the pocket's inboard face feathers to 0.1 mm (measured).
  Building B would need the horn stopped near x 3.7 or kept inboard of
  y 37. Not done, because B is not the pick.
- **C, twin-ray flare.** A body with two tapered lobes: one runs out along
  the straight arm, one up along the diagonal arm.
- **D, soft cushion.** Today's footprint, grown 1.3 to 2.6 mm so the rounds
  have room, with R6 corners. The least change.

**Band covers** (all four have a 4.0 overhang at every arch end, corners R4
top and R3 bottom, and a R3 round on the top and ends):

- **E, crown points.** A rounded point rises 5 mm over each arm's bolt, so
  each arm station reads as a sun, with a ray up and the arm hanging down.
- **F, rising suns.** A half-disc rises 5 mm over each arm.
- **G, moon horns.** The top edge dips in the middle and rises into a horn
  at each arch end.
- **H, soft cushion.** Round corners and a rolled top only.

## The picks

**Hub: A, corona arc. Band: E, crown points.**

Why A:

- It is the only hub shape that is about the eye itself. Its arcs are
  concentric with the eye, and its edges point at the eye's centre, as the
  arms do.
- With the star and the two moons on the front, it puts the sun, the moon
  and the star all on the crown. Those are Tarot trumps XIX, XVIII and XVII.
- It is not stepped anywhere, measured, because its lower part reaches
  outboard of the ear at every height. B and C are not: where their outlines
  turn in over the ear, their side view keeps a 5.4 mm step.
- Design A's crescent and star stay exactly where they are, 1.56 from the
  flat face's edge against the 1.5 the engraving rules ask.

Why not the others:

- B is 1.9 times today's face area and reads as ear-muffs.
- C is lumpy, has the longest cutter path, and puts two lobes in front of
  the arms.
- D is a fine fallback if A is too big a change. It has the same face and
  the same full-depth outer end.

Why E:

- Points over each arm make the band read as a crown circlet, which this is.
- They tie each arm's hanging spring to a ray above the band.
- It changes nothing at the band's ends, kerf, groove or notches beyond what
  every option shares.
- F is the softer version of the same idea. G is lopsided on plate2, whose
  back end is the anchor. H is the fallback.

Both picks are judgements of the look. Every option passes the same checks
(the JSON has them all under `all_options_checks`), so Kai can overrule
either one with one dial each: `pick_hub` and `pick_band`.

## The pick's geometry

### Hub cover A

The hub cover's frame is the eye's native frame, as `hub_cover_body()` builds
it through `Eye().pt()`:

- x is up the module, y is across (+y the wearer's right), z is out of the
  face, all in mm;
- `hub_cover_R` is given, and `hub_cover_L` is y → −y.

`caps_design.json` → `hub_cover` holds the following:

- **`outline`**: a closed polyline, 130 points, counter-clockwise from the
  front. It includes the eye-side edge.
- **Eye-side edge**: today's nose (r 34.3) and flank (y 34.7). The 0.4 jog
  at x −0.5 is leaned out over x −3.0 to −0.5. Above x 3.7 it is the
  housing's own half width from `eye_v63_bodies.mesh.json` plus 0.6.
- **Face**: flat at z −5.89. Fillet R3.0 on the outer edges and R1.9 on the
  top edge over the hood, with the radius changing smoothly across the
  top-outer corner. R1.5 on the eye side. A section through the round is in
  `outer_roll_section`.
- **Box**: the box `hub_cover_body()` starts from is x −28.03 to 8.53 and
  y 29.33 to 58.98. Its back stays at z −20.64, today's hood depth, which
  no longer follows `HUB_XOUT`.
- **Outboard of the ear** (y > 48.0): the cover goes back to z −20.64 from
  top to bottom. The straight arm gets its own slot, cut from the back up to
  z −15.29 (0.6 in front of the arm) over the arm's outline seen from the
  front, grown by 0.6. The slot's outline is `slot_outline`. Wood that would
  be left under the slot narrower than 3.0 goes with it; on A there is none
  (9 to 13 mm stays under it).
- **Straight arm relief**: today's, from y 44 outward, now cut through the
  back face.
- **Hood back**: above x −7.5 the back is at z −20.64. Where the outline's
  outer end comes in, it is at z = 34.36 − y_end instead, so that the hood
  keeps 2.5 of wall across the pocket (`HUB_MIN_WALL`, as `t_end` does
  today). This applies only where the outer end is at least 2.5 outboard of
  the pocket's ridge (y 42.16). On A it only trims the top half millimetre
  of the hood's back corner, where the R4 corner pulls the outline in (z
  −19.5 at most). D needs it at its R6 top corner.

So the arm passes through one block, and the outer screw head stays covered
on every side it is covered today.

A's outline runs from x −27.0 to 7.5 and y 30.3 to 58.0. The face is
704 mm², against 522 today. The cover is 6.11 cm³, against 3.86 today:
about 1.6 g more oak each, by estimate.

### Band covers, E

The band cover's frame is `headband.py`'s band frame: x across, y forward,
z up, z 0 on the band centreline.

- u = x·e0 + y·e1 runs along the cover's chord. It is exactly what
  `build_wood_cover()` calls `xof()`.
- The outline is a wall cut parallel to d, the cover's milling axis
  (`cover_axes()`).
- Each cover's e and d are in the JSON. Each L cover mirrors its R cover
  about YZ.

`caps_design.json` → `band_covers` → `keystone`, `plate1`, `plate2` and
`plate1_short` each hold the following:

- **`outline`**: a closed polyline in (u, z), 65 to 90 points.
- **Arch end**: the outline reaches 4.0 past the band plate's end, measured
  at the band face. Corners are R4 at the top and R3 at the bottom.
- **Elastic-anchor end**: the cover keeps today's radial end face, moved
  0.3 along the skin arc off the anchor. That closes `handoff.md` item 13,
  where they touch today. The outline runs 2 mm past it and does not cut
  there.
- **Crests**: one per arm, on the bolt's u. Each rises 5.5 nominal from
  z 11.7 and is 10 wide each side of the bolt at its base. The tip is R2.5
  and the valleys are R5. With the tip round the top is at z 16.6, which is
  4.95 over the cover's old top and 8.1 over the band's top edge.
- **Face**: today's swept face, BAND_T + WOOD_T off the skin line. It is
  rounded R3.0 from the top, the crests and the ends, and R1.5 (today's
  `WOOD_R`) from the straight bottom edge.
- **Kerf**: same height and depth as today. It now stops 3.5 short of an
  arch end's outline and ends in the 1.0 cutter's own round (`kerf_u`). At
  an anchor end it stays open, as today.
- **Fabric tuck rebate**: same 0.6 × 4.0. Its inner wall stays where it is
  today (4.0 inside the plate's end). It now runs out to the new end, so the
  fabric on the arch slips under the whole overhang and then 4 mm onto the
  plate.

## Checks, with numbers

**Hub cover, today → A.** "Measured" means computed by `cap_shapes.py` on the
replayed solids and meshes. Distances between parts come from point sets
0.1 to 0.15 mm apart, so read them to ±0.1. They compare like with like
between the two columns; they are not absolute.

| | today | A | how |
|---|---|---|---|
| least wall round the counterbore, slice by slice down it | 1.52 | 4.37 | measured |
| counterbore wall in plan, at the face | 2.95 | 6.39 | measured |
| face over the counterbore at full height (head 0.2 under) | yes | yes, drop 0.00 | measured |
| wall from the M3 hole to the hidden head's pocket | 2.00 | 2.00 | measured |
| wood over the hidden M3 head | 3.48 | 3.60 | measured |
| hidden head's pocket to the eye-side edge | 1.24 | 1.24 | measured |
| hood wall across, outside the tab's pocket | 2.6 | 2.8 | measured |
| wood in front of the tab's pocket (the lip by the diagonal arm's slot) | 3.0 | 3.1 | measured |
| to the eye's housing (mesh) | 0.59 | 0.60 | measured; 0.6 nominal |
| to the eye's wooden front (mesh) | 7.42 | 7.31 | measured |
| to the straight arm | 0.68 | 0.54 | measured; 0.6 by construction |
| to the diagonal arm | 0.24 | 0.23 | measured; pocket unchanged, the point sets' floor |
| to the saddle | 0.37 | 0.37 | measured |
| to the back plate | 0.12 | 0.12 | measured; `PLATE_SEAT_GAP` 0.05 |
| columns with two runs of wood (what two setups cannot reach) | 5.74 mm² | 0 | measured |
| side view: biggest step in the outer end's back edge | 7.35 | 0.45 | measured, A leaving out the arm's slot |
| front face: biggest step between 0.15 mm columns | 0.15 | 0.45 | measured: the fillet's curve, not a step |
| tips under 2.5 across; inside corners under R1.6 | square corners only; 0.06 mm² | none; 0 | measured |
| design A to the flat face's edge (1.5 asked) | 1.56 | 1.56 | measured |
| stock along z | 14.7 | 14.7 | measured |

Today's two-run columns are a 0.15 mm sliver of hood behind the straight arm
relief, at y 52.5 to 55. The relief stops 0.15 short of the hood's back
there. The pick removes it by running the relief through the back.

**Band covers, today → E.** All measured. plate2 and plate1_short are in
the JSON and are no worse than plate1.

| plate1 | today | E |
|---|---|---|
| countersink wall in plan | 5.5, 5.5 | 5.5, 5.5 |
| face over each countersink at full height | yes | yes |
| top flange over the band plate | 50.55 of 50.55 | 50.55 of 50.55 |
| band plate face left bare | 0 | 0 |
| roof over a notch, least (outside the bottom round) | 3.45 | 3.25 |
| wood behind the lead groove over a notch | 1.65 | 1.65 |
| wood under the kerf over a notch | 1.45 | 1.45 |
| wood behind the lead groove anywhere | 6.5 | 4.05 (the end rounds) |
| kerf | 54.45, open both ends | 47.95, stopped both ends |
| least angle where the outline crosses the channel's ceiling, the groove's floor or the kerf (45° asked) | 90° | 74.8° |
| tips under 2.5; inside corners under R1.6 | square corners only | none; 0.01 mm² (raster noise) |
| reach past the plate's end at the band face | 2.0 / 1.8 (the radial end) | 4.0 / 4.0 |
| top over the band's top edge | 3.2 | 8.1 |

The crown clearances are for plate1 against the replayed saddle, the four
arms and the hub covers (today's and A):

| plate1 in the crown | today | E with hub A |
|---|---|---|
| to the saddle | 6.5 | 4.5 |
| to the arms | 8.9 | 9.5 |
| to the hub covers | 19.8 | 19.0 |

The saddle figure is plate1's front end against the saddle's lobe. A plane
estimate, using the lobe's end face and the cover at `LOBE_GAP` off the
band, gives 6.1 and 3.3.

What is not re-measured on the band covers:

- **The arms' turn of ±20°.** Every bit of new wood is beyond the 26 mm
  notch walls (beyond the plate's end) or above z 11.7. `next-pass.md`
  measured the arms needing 24.7 to 25.4 of the 26, so they stay inside the
  walls. This is reasoned, not run.
- **`pod_forehead`'s brow leg** rises toward the band's edge at about 20°,
  some 35 mm from its bolt along the band. That is about 19 mm past the new
  overhang (estimated from its `pts`).

## What is judged, not measured

- **The look.** A and E as the picks, and that the corona and the crown
  points read well as worn.
- **The fillet radius change across A's top-outer corner** (R1.9 to R3).
  The script blends it smoothly. Fusion will do it as a variable fillet or
  a setback corner, a few tenths different.
- **The crests' strength.** They are short grain if the grain runs along
  the band. Each is 4.95 tall on a base 13 or more wide, with an R2.5 tip,
  so they are judged sound. The same goes for hair catching on them.
- **Fabric under the overhang.** The fabric is judged to tuck under it and
  the rebate as it does today. Not tried.
- **The kerf's stopped ends** are judged fine for a spline cord. Not tried.
- **Milling.** It is judged that:
  - A is a two-setup job, like today's cover. That is measured as one run
    of wood per column along z: 0 mm² of columns with two runs.
  - Its outline needs nothing smaller than the 1/8 in cutter (inside corners
    0 mm² under R1.6).
  - The fillets are a T14 ball job.
  - The arm slot is a 5.35 deep T1 pocket from the back.
  - The band covers' outlines are walls parallel to d, cut with T1 from the
    outer setup, with the crests in the same pass. So no new undercut is
    expected. That should be confirmed with `docs/next-pass/cover_check.py`
    once built.
  - The band cover's stock grows from 20.4 to about 25.3 mm tall (the
    crests). Its thickness along d is unchanged.
- **Machining time.** Not estimated.

## What a builder changes

Neither file was edited here. Both changes are the builder's.

### `fusion_master.py`

**Parameters.** In the hub cover block:

- Add `CAPS_FILE = "caps_design.json"`, which `software/utilities/cap_shapes.py` writes.
- Replace `HUB_CHAMFER = 1.5` with `HUB_FILLET = (3.0, 1.9, 1.5)`: the
  outer edges, the top edge over the hood, the eye-side edge.
- Add `HUB_ARM_SLOT = 0.6` and `HUB_JAW_MIN = 3.0`.
- `HUB_XOUT` stays 55.0, but only to keep `zn_back` at −20.64. The outer
  edge now comes from the outline.

**`hub_cover_body(sgn)`.** `software/utilities/cap_shapes.py` → `hub_tree()` is the same
function with these changes made:

- The first box uses `caps["hub_cover"]["body_box"]`.
- The `behind` intersect box ("seat on the ear") stops at
  |y| = `SADDLE_XL` + 0.5 on the cover's side. Outboard of the ear the cover
  is then as deep as the hood.
- The straight arm relief box starts at `zn_back − 1`, not at
  `zm − ARM_T − 0.6`.
- Everything else stays: the pocket over the diagonal tab, the saddle's
  front, the eye's nose and flank, the hidden M3 head, the M3 through hole
  and its counterbore.

**Three new feature steps** in `stage_hubcovers()`, after `new_part()`. The
outline and the slot are polylines, so they are sketch features, not
temporary bodies:

1. **`_hub_outline`.** Sketch `caps["hub_cover"]["outline"]` on a plane
   normal to the eye's z, with y → −y for the L cover. Draw it as a closed
   fitted spline through the points, as `stage_crest` does with `_spline`.
   Extrude it through all with `IntersectFeatureOperation` on the cover.
2. **`_hub_arm_slot`.** Sketch `outboard_of_the_ear.slot_outline` on the
   plane native z = zm + 0.6, then extrude-cut toward the back, through all.
   For A it is one closed loop.
3. **`_hub_fillet`**, in place of `_hub_chamfer`. Fillet the front face's
   outer loop: R1.5 on the edges that lie on the eye-side edge, R1.9 on the
   top edges over the hood (x above −5.5, facing +x), R3.0 on the rest.
   Halve on failure as `_hub_chamfer` does, and log the radii that went on.

**Unchanged.** `_hub_engrave` keeps working: the front face is still the
plane at native z −5.89, and design A fits where it is. The stack log lines
in `stage_hubcovers()` and the bolts are unchanged (outer M3 × 16 through
the wood, inner M3 × 12 under it).

**The hood-depth rule** (above) trims only the top half millimetre of A's
hood corner, but keep it. Build it as a small cut from the back with the
table in `hood_back.z_at_x`. Without it, the wall at that corner would be
about 1.4 across at the very back, against 2.5 asked (estimated from the
table: y_end 53.9 at the top row). D needs it too.

**Then run** `hubcovers`, `looks`, and `check` against every solid.

**Do not re-run `engravings/vectors.py`** until its `hub_face()` knows the
new face. It replays only the temporary-body calls, so it would see the
bigger box and re-fit the crescent and star to it. `design_A.json`'s hub
outlines are right as they are.

### `headband.py`

**New constants.** Add these to the wooden cover block, and to the keys
`main()` writes into `v4_params.json`:

- `WOOD_OVERHANG = 4.0`;
- `WOOD_END_R = (4.0, 3.0)`;
- `WOOD_ROLL = 3.0`, the round from the top, the crests and the ends (the
  bottom keeps `WOOD_R` 1.5);
- `WOOD_CREST = (5.5, 10.0, 2.5, 5.0)`: height, half width at the base,
  tip radius, valley radius;
- `WOOD_ANCHOR_GAP = 0.3`.

**`wood_covers()`.** Also return which ends are arch ends. An end is an
arch end unless it is the elastic anchor (`hi == anchor_lo`).

**`build_wood_cover(t0, t1, arm_ts, name, arch_ends)`.**

- **Sweep.** At an arch end, sweep the bar `WOOD_OVERHANG` + 2 mm of arc
  further. At an anchor end, end the sweep at
  `theta_at_arc(s − WOOD_ANCHOR_GAP)`.
- **Bar height.** Build the bar `WOOD_CREST[0]` + 1 taller at the top, so
  the crests have wood.
- **Outline.** Intersect with the outline prism along d. Make it in a plane
  spanned by e and z: the rectangle from `u_band − WOOD_OVERHANG` to
  `u_band + WOOD_OVERHANG` (or past the anchor end), corners `WOOD_END_R` at
  the arch ends, one crest per bolt at that bolt's u, then the valleys
  rounded. Or read the polyline from `caps_design.json`. The JSON is the
  reference either way.
- **Rounds.** Round the outer face's new edges: `WOOD_ROLL` on the top,
  the crests and the ends, `WOOD_R` along the bottom, through `soften()`.
- **Kerf.** Cut it only between the JSON's `kerf_u`, or wherever it stays
  `WOOD_ROLL` + 0.5 inside an arch end's outline.
- **Rebate.** Its inner wall stays where it is. Its `beyond` limit becomes
  the new end.
- **End runs.** Measure them to the new ends. plate1's ends then come out
  3.1 and 5.25, so both stay.
- **Unchanged:** the channel, the notches, the lead groove and the bolts.

**Then:**

- regenerate the STLs;
- run `docs/next-pass/cover_check.py` (one valid solid, undercut along d,
  the arms at ±20°, groove and bolt clearances);
- re-import into `EEG Headband v1` with the rest of the pending covers
  (`handoff.md`).

## As built

### Hub cover A, in the master (2026-11-29)

`fusion_master.py`, `HUB_SHAPE = "A"`; README, "Shape A, the corona arc". Where it differs from "What a builder changes" above:

- **The outline is redrawn, not the trace.** The traced polyline is a staircase at the grid's scale, and a spline through it ripples. `software/utilities/hub_outline.py` reads it back as what `cap_shapes.py` drew: the outer arc r 58.01, the top and bottom edges at 8.0° and −29.5°, R4 corners, the nose arc r 34.3, the lean, the flank at 34.7, then the housing's corner plus 0.6 as a short spline (measured from the v63 back cover, z −25 to −2). It writes `hub_outline.json`: within 0.13 of the trace at the 95th percentile, 0.35 at most. The corner where the bottom edge meets the nose is square, not rounded. It is a convex corner, so any cutter goes round it, and a round there would have to change size between the R3 and R1.5 rounds.
- **The nose and flank cuts are left out** of the shaped cover's block. The outline makes the eye side, and keeping both would put two coincident faces in one boolean.
- **The slot** is `slot_outline`, pushed out past the outer arc (to r 60) and run on into the seat (to y 47), so it cuts through both instead of sharing faces with them. The checker's worry about square inside corners at y 48 does not arise. The slot is open into the seat there, because the seat is cut deeper (to about z −13) than the slot's roof (−15.29). Its other inside corners are at the arm's own outline; the arm stands 0.599 from the slot as built.
- **The rounds**: Fusion will not join constant rounds of different radii where two edges meet tangentially. So the top corner's round is variable, from R1.9 where it meets the top edge to R3.0 where it meets the arc. Its neighbours are constant. The engraving's margin is set by the eye side's R1.5 (1.55 from the flat face's edge), not by the top corner as the check feared.
- **The hood-back rule is not built.** On this outline the wall outside the tab's pocket never drops under 2.5 where the pocket reaches the outline (`hub_outline.json` checks).
- **Measured in Fusion** (box → A): the eye housing 0.525 → 0.598, the straight arm 0.600 → 0.599, the diagonal arm 0.183, the saddle 0.200 and the back plate 0.100 unchanged, the head 16.2 → 16.6. That answers the check's first defect: A is further from the head than the box. `check`: no interference against 62 solids. 6.125 and 6.120 cm³.
