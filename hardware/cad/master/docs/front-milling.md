# Milling the eye's front in oak on the Z1

A plan for cutting `eye_front (PROPOSAL)` on Kai's Makera Z1, checked against
the part's own geometry. No CAM has been made and nothing has been simulated or
cut. The numbers come from [`../tools/front_depths.py`](../tools/front_depths.py),
run 2026-11-28 in two ways:

- on `ref/eye_front_one_piece.mesh.json` (the sixth pass) at a 0.1 mm grid,
  for the depth maps, cutter reach, thin walls and grain;
- with `--step`, on `step/eye_front_proposal.step`, for the figures the
  raster gets wrong: volume, flat areas, hole and counterbore sizes, the ring's
  lowest point, the plate's rim under the star and the 8.45 slots.

The tool table is `~/.claude/skills/opencamlib-cam/carvera-z1/Carvera Z1.json`. Where a number is an estimate, it
says so. Where the STEP and the raster disagree, the STEP is quoted.

```bash
~/.local/share/crown-gaze-venv/bin/python -I hardware/cad/master/tools/front_depths.py   # about 80 s
~/.local/share/crown-cad/bin/python -I hardware/cad/master/tools/front_depths.py --step  # about 2 min
```

![depth from the front](../front-depth-front.png)
![depth from the back](../front-depth-back.png)

Red: what T1 (3.175) cannot reach. Magenta: what no cutter in the library
reaches, to 0.1 mm. Orange: wood under 1.5 mm through z. Cyan: walls under
1.5 mm across, in at least one 0.25 mm slice. Grey: cut through, or the
waste round the part.

Frame: the eye's native one. x is up the module, y across (+y is the wearer's
right), z out of the face, and the split face is z 0.

## The part, as measured

| | |
|---|---|
| Size | 104.28 (x) × 84.12 (y) × 19.5 (z), 60.39 cm³ (STEP) |
| Columns that are one run of wood | all but 3,536 cells with an odd surface count and 99 with four, all on vertical walls and hole edges (mesh, as the README found) |
| Deepest cut on the part from the front | 13.7, the rim screws' counterbore floors at z 5.8. The ring's face is lowest at z 6.31, on the outside at the bottom (−33.65, 0) (STEP), so 13.2 |
| Deepest from the back | 16.16, under the knife edge at the top of the opening (20.7, −5.8). The step under the plate is 13.5 |
| Flat area at z 0 (back) | 21.62 cm² (STEP), plus about 8.2 cm² of rebate at 1.15 (raster) |
| Flat area at z 19.5 (front) | 17.69 cm² (STEP) |
| Screw holes | six, Ø2.9, counterbores Ø5.2 (STEP). Floors at 16.0 (top corners), 13.8 (shoulders) and 5.8 (rim), so the holes are 16.0, 13.8 and 5.8 long |
| The opening | 1,845 mm², x −25.7 to 21.4, y ±25.1 |
| Ring's face | 1,408 mm², z 6.31 (STEP) to 17.0. Slope median 8.7°, 95th percentile 32.9° |

The raster's lowest front cell is 15.64 deep, at (−32.5, −8.9). It sits on
the facetted outer wall: a vertical ray into the STEP there meets the top at
z 6.52. The tool now leaves cells within 0.3 mm of the outline out of the
extremes.

## 1. Stock

**What Kai has** (pendant README, "The two programs"): one oak block 89.9 wide
and 20.2 thick (20.0 to 20.3 under the calipers), just under 200 long as it
came. For the pendant it is sawn to 135–142. Earlier there was also a 106 mm
square of tongue-and-groove, thickness not recorded.

**What this part needs:**

- **Across (y):** the part is 84.12, so 89.9 leaves 2.9 a side. That is less
  than T1's 3.175, which matters for the flip (section 2).
- **Along (x), with the grain along x** as the README argues: 104.3 plus about
  8 a side for the 5 mm band cut round the part and room for the bracket. That
  is **at least 120**. A 135–142 piece, the pendant's blank size, fits with
  15–19 at each end.
- **Thickness:** 19.5 plus the facings. With the plan as written, the most is
  **21.3**. Setup 1 faces the back to 19.8 above the bed and clears the opening
  16.5 above that face, so the tip is 3.3 above the bed and the collet 23.3.
  With 2 mm kept under the collet, the uncut top can be at most 21.3.
- **Thicker stock** needs the facing split: at most 1.5 off the back (18 less
  the opening's 16.5), the rest off the front. The front's deepest cut is 13.7,
  so the back face can then stand up to 23.8 above the bed in setup 1, and the
  block can be up to 25.3. That changes the program offsets of both setups.

**The pendant's stock fits as a size, but there is only one block.** Sawn to
135–142 for the pendant, it leaves about 55–63 mm of the original length
before the kerf. That is too short for a 104.3 part. So this needs a second
length of the same oak, at least 120 long, or the pendant's blank. Whether Kai
has one is not recorded.

**Facing: 0.5–0.8 mm in all, over 19.5.** That is thin.

- Take the back to 19.8 above the bed. That removes T − 19.8: 0.4 at 20.2,
  0.2 at 20.0.
- That leaves 0.3 on the front for its facing.
- It works only if the block's faces are flat. Look at both faces with a
  straightedge before choosing the block. If either is cupped by more than
  0.2, the plate's face will keep a patch of the original surface.
- A 21 mm block would leave about 0.75 a side and still fit the plan as
  written.

**Zero Z on the bed, not on the block.** Touch off on a scrap of the same tape
stuck beside the block, in both setups. The part's z 0 is then the tape's top
in setup 2, and its z 19.8 is the tape's top in setup 1. The part comes out
19.5 thick whatever the block measures, and the pocket floors stay 3.97 or
more above the cavity roofs. This differs from the pendant, which touched Z
on the block's top. Here there is no thickness to spare for that.

## 2. The flip

This follows the pendant, except that Z is zeroed on the bed.

- **Setup 1 (back up):** the block lies front down on tape. Its long way runs
  front to back on the machine, with its front end and left long edge pushed
  into the L bracket and one side clamp on the right. X and Y are zeroed on
  the front-left corner.
- **Turning it over:** turn it over left to right, like a page, across the
  89.9. Push it back into the bracket. The front end stays the front, so X and
  Y need no re-zeroing if the bracket has not moved.
- **Setup 2:** lay fresh tape under the whole back and use the same clamp.
  The part's y is mirrored about the block's centreline, so the program must
  assume the block's true width. Measure it at the zero end, at the height the
  bracket touches.

**What touches what.** Only the block's own sawn edges touch the bracket and
the clamp. Between x 31.2 and 57.9 the part comes within 5 mm of both long
edges, so the 5 mm band round it runs off the block there:

- **Setup 1:** the band clears both long edges over x 31.2–57.9 from the back
  face down to 6.3 above the bed. The bracket's long leg and the clamp touch
  only outside that span, or stay under 6 mm tall.
- **Setup 2:** over the same span, the bottom 13.5 of both long edges is
  already gone. Step 2 clears what is left there, between the part's 0.3 skin
  and the block's edge, down to 13.2. From then on **the waste frame is two
  separate pieces**, one at each end, both sides cut through over x 31.2–57.9.
  Each stays joined to the part through the uncut band round the plate (x
  23.4–31.2 and above 57.9) until step 7.
- Clearing the whole span in step 2 is what stops slivers. The margin, 2.9,
  is less than T1's 3.175, so a slot round the plate in uncut wood would leave
  the block between x 39.8 and 49.3. Over x 31.2–39.8 and 49.3–57.9 it would
  leave four tapering slivers, 0 to 1.8 wide and 6.3 tall, with air under
  them from setup 1, free to break loose during the slot.
- **What holds the two end pieces:** the one at the bracket end has the
  bracket and the side clamp, which must sit on it, outside x 31.2–57.9. The
  far one has its own tape, plus the part until step 7, then tape alone. A
  second side clamp on the far piece, outside x 31.2–57.9, would hold it
  better. The pendant used one clamp, so this is a question for Kai.

None of it is a nest or a tab.

**The error it leaves between front and back.** These are estimates. None is
measured.

| Source | Size |
|---|---|
| Block width differs from the number in the program | the full difference; ±0.05 if measured with calipers where it is zeroed |
| Long edges not square to the faces, by θ | about (T − 2h)·tan θ, h the height of contact: 0.09 at θ = 0.5°, h = 5 |
| Bracket not parallel to the machine's Y, by α | about 2α × distance from the corner: 0.17 at 0.05° over 100 mm |
| Fuzz, chips, tape edges under the block or against the bracket | 0.05–0.1 |

All together, about **0.1–0.3 mm**. What that does to the part:

- **The screw holes against the cover:** none, if the holes are cut from the
  back (below). The cover registers in the rebate and the holes are cut in
  the same setup as the rebate. The counterbores, cut from the front, are off
  by the error. An M2.5 cap head (Ø4.5 per ISO 4762) in a Ø5.2 counterbore
  has 0.35 to spare a side.
- **As drawn (Ø2.9), the deep holes must be cut from both sides** (section 4).
  The two halves then step by the error at z 11.2–11.5. An M2.5 still passes
  while the step is under about 0.3.
- **The opening's rim:** its front is cut from the front and its chamfer from
  the back. The chamfer rises 2.9–3.5 mm for each mm out near the rim, so a
  lateral error δ changes the rim's thickness by about 3δ. At δ = 0.1 the rim
  becomes a sharp line on one side, with the opening 0.1 bigger there. On the
  other side it gets a 0.4 land.
- **The outer wall:** cut wholly from one side except along the frame's sides
  by the shoulders, x 13.4 to 23.4. There it rises above the split (z 13.5) to
  17.0, and the error shows as a step at z 13.2–13.5, to be sanded.
- **Pocket floors against the cavity roofs:** not affected sideways (4 mm of
  wood), and not up and down, because both setups zero Z on the bed.

## 3. Which face first: the back

- **Setup 2 has to lie on something flat.** The back, z 0, is flat over
  21.62 cm² and coplanar with the faced block round it. The front's flat is
  the plate's face, 17.69 cm², and the ring would hang up to 13.2 mm above
  the tape while its back was cut.
- **The back is where most of the wood goes.** That is 66.5 cm³, against
  43.1 from the front, counting the 5 mm band round the part each time. Done
  first, it is cut while the block is whole and lies flat on the bed.
- **The holes then line up with the cover.** Holes, rebate and cavities are
  all cut in one setup.
- **The face comes off the machine as cut.** The visible front is cut last.
  Tape and clamps never touch it, and the final pass round the plate frees a
  part that sits on its whole back.
- **The knife edge forms on the last front pass.** That pass cuts from the
  face side into the chamfer's void, so any tear goes to the hidden side. Cut
  the other way round, the chamfer cutter would push the fibres out through
  the visible face.

Against it: the 4 mm floors under the star and the white moon are cut from
the front over a cavity that is already hollow. In oak that is fine.

## 4. The operations

Feeds are the library's hardwood presets (`~/.claude/skills/opencamlib-cam/carvera-z1/docs/feeds-and-speeds.md`).

The checks applied to every operation:

- **The collet:** depth below the setup's top, taken as uncut everywhere, must
  be ≤ 18. That is 20 of stick-out less 2, the rule `nc_check.py` uses.
- **Flutes:** depth against the cutter's flute length. T1 has a 3.175 shank
  above 12 of flute. Every other bit has a 3.175 shank above flutes narrower
  than that, which `front_depths.py` models.
- **Gaps and corners:** inside corners and gaps against the cutter's radius,
  from a sweep of each cutter over each side's surface, and for the slots in
  the table below, from rays into the STEP.

### Setup 1, the back

| # | Tool | What | Depth from the back (z) | Check |
|---|---|---|---|---|
| 1 | T1 | face the whole top, off the edges | T − 19.8, 0.2–0.5 | collet: trivial |
| 2 | T1, hardwood adaptive, 0.3 stock left | rough the cavities, the rebate (1.15), the step under the plate (13.5) and the 5 mm band round the part (13.5) | 0 → 13.5 | collet 13.5 + facing ≤ 14.0 ✓; flutes: the step and the band are 1.5 over T1's 12. The adaptive clears each level whole, so the shank runs only where the flutes have been, but see the simulation list |
| 3 | T1, adaptive | the eye's opening, cleared to 1.0 over the rim's underside (7.32–16.16), never above 16.5 | 0 → 16.5 | collet 16.5 + 0.5 = 17.0 ✓; flutes 4.5 over, at the top of the opening only. Pocket it whole so no disc comes loose |
| 4 | T1, 3D | the opening's chamfer (steep, waterline at 0.2–0.25 down) and the curved floors in the cavities (about 500 mm² that is not flat; parallel at 0.25 over) | 0 → 16.16 | T1 reaches all of the chamfer except 21 mm² at the notch at the bottom of the ring |
| 5 | T1 | finish the walls: cavities, rebate, the frame's outer wall to 13.5, in several depths | 0 → 13.5 | as 2 |
| 6 | T15 (2 × 12), T8 (1.8 × 9.5), T7 (1.5 × 8.5) | rest: corners and slots T1 leaves. T7 takes the 1.67 slots to 8.45 | 0 → 11.5 (T15), 0 → 9.5 (T8), 0 → 8.45 (T7) | see below. T7 has 0.05 of flute to spare at 8.45 |
| 7 | as drawn: T15 helical | the six Ø2.9 holes from the back: the rim pair through (5.8), the other four to z 11.5 | 0 → 11.5 | T15 is the only library cutter under Ø2.9 with 12 of flute; T9 and T10 have 10.5. Stopping at 11.5 keeps its 3.175 shank 0.5 clear of the hole's mouth |
| 7′ | if the holes become Ø3.2: T1 pecking, full retracts | all six, from the back, to the counterbore floor + 0.3 | 6.1, 14.1, 16.3 | T1 makes a 3.175 hole. Collet 16.3 + 0.5 ✓. The deep ones have 2.1 and 4.3 of plain shank in the hole: same diameter as the cutter, so no step, but it rubs, hence the retracts |

**What T1 leaves on the back:** 275 mm³ over 185 mm², all in the cavities'
corners and slots and at the notch at the bottom of the ring. Of that, 211 mm³
is on floors below z 9.5, where the corn bits reach.

The places T1 cannot enter. The leftover is what each cutter still leaves
within 1.5 mm of the point, from the raster's sweep. Shapes and floors marked
STEP are from rays into the STEP; the rest are the raster's:

| Where (x, y) | Shape | Floor z | Left within 1.5 mm, mm² | Cut with |
|---|---|---|---|---|
| (49.9, −4.8 to +4.8), (42.5, 10–19), (51.8, 19–28) | slots 1.67 wide, 2.29 at the R1.05 ends, 3.06–3.31 at the middle bays (STEP) | 8.45; the bays 8.65 (STEP) | T1 5.3, T15 1.4, T10 5.2, T8 0.4, T7 0.1 | T7 the slots to 8.45; T8 only in the 2.29 ends; the bays T15 (8.65 is over T7's flute) |
| (47.8–48.2, −8.2 and −15.8), (32.2, −15.8) | R1.05 corners of a pocket about 17.7 × 9.6 (STEP) | 11.03 (STEP) | T1 1.1, T15 0.3, others 2.1 or more | T15 only, 12 of flute |
| (26.2, 18.1) | corner | 10.8 (STEP) to 11.8 | T1 1.6, T15 1.1 | T15; about 1 mm² stays (no-cutter table) |
| (31.3, −6.2), (27.0, −6.4), (40.3, 30.6) | narrow corners at the floor | 10.96 (STEP), the raster to 11.5 | T1 1.6–1.8, T15 1.2–1.3, T7 0.5, T4 0.3 | T15, then T7 where the cavity above is wide enough for its shank (simulation item 6) |
| (35.2, 28.0), (36.2, 30.6), (39.9, −5.5) | 1.8–2.0 slots | 10.6–11.0 (STEP), the raster to 11.8 | best of all cutters 1.5–1.6 | partly: T15 and T7; the rest is in the no-cutter table |
| (42.2, ±5.8) | 0.4–0.6 slots | 3.15 (STEP) | best 0.8 | nothing |

The 0.8 mm slot at (−26.6, ±3.5), floor 4.14 (STEP), was listed before as cut
by T4 (0.8 × 5.5). It is not: T4 leaves 2.1 mm² there, more than T1, and no
cutter leaves less than 0.6. It is in the table below.

**Features no library cutter can cut as drawn.** After the best of T1, T15,
T10, T9, T8, T7, T5, T4 and T14 at each point, 19.3 mm³ is left over
25.7 mm², in 20 pieces of 0.3–3.2 mm² each, all on the back:

| Where (x, y) | Area | Left, up to | z |
|---|---|---|---|
| (44.0, 30.2) and (35.0, 29.6), strips along y 24–33.5 | 3.2 and 3.1 mm² | 4.97 | 4.7–11.6 |
| (34.9, 18.9) | 1.0 | 6.22 | 10.7–11.4 |
| (36.1, 33.1) and (40.4, 33.1) | 0.5 each | 8.56 | 8.6–9.7 |
| (25.8, 18.7) | 0.4 | 9.6 | 0.65–10.8 |
| (48.4, −16.2) | 0.3 | 4.03 | 11.03. Probably the raster: the STEP corner is R1.05 and T15 is R1.0 |
| (42.5, ±5.7), (42.6, ±3.2) | 0.5–0.6 each | 1.75 | 1.1–6.5 |
| the notch at the bottom of the ring: (−26.7, ±3.6), (−28.4, ±1.6), (−32.4, ±1.8) | 0.4–0.7 each | 1.53 | 0.65–5.5 |
| (40.0, −6.0), (25.8, 10.5), (34.9, 9.1) | 0.5–1.3 | 0.68 | 9.4–11.6 |

The rest are square inside corners. Every cutter leaves its own radius in
them, which is under 0.3 mm² a corner and not in this list. Some of the
pieces above sit on facetted curved walls and may be the mesh. Check them in
the STEP before redrawing anything. Also not cuttable from one side: the Ø2.9
holes 16.0 and 13.8 long. No cutter under 2.9 has more than 12 of flute.

### Setup 2, the front

| # | Tool | What | Depth from the plate face | Check |
|---|---|---|---|---|
| 1 | T1 | face the whole top, off the edges | 0.3, whatever is above 19.5 | — |
| 2 | T1, adaptive, 0.3 stock left | the ring's region down to its face, the opening's plug down to 0.3 below the back's level, the pockets (2.03–3.57) and counterbores, and the 5 mm band round the part down to 13.2. **Over x 31.2–57.9 the band is cleared right out to the block's edges.** Elsewhere **leave the band round the plate and the frame's sides uncut**, so the part stays joined to both end pieces | 0 → 13.7 at the rim counterbores, 13.2 on the ring, 11.5 in the opening | collet 13.7 + 0.3 = 14.0 ✓; flutes: 1.7 over 12 in the rim counterbores (Ø5.2, so the shank is in air above) and 1.2 over on the ring's lowest point, which is open on the outside (the back cleared it) |
| 3 | T1, 3D parallel, 0.25 over | the ring's sloping face | 2.5 → 13.2 | T1 reaches it to 0.014 everywhere. The steps a flat cutter leaves are 0.25·tan(slope): 0.04 at the median slope, 0.16 at the 95th percentile. Sand them |
| 4 | T1 | finish the pockets, counterbores and the opening's edge | 0 → 3.57, and the rim | T1 fits all three pockets |
| 5 | T8 | rest: the green moon's horn tips | 2.68 | T1 leaves 1.4 mm² on the front in all, 0.35 of it in one piece at full depth at the horn tip (58.6, −16.1). T8 takes that to 0.05 mm², T7 to 0.01 |
| 6 | as drawn: T15 helical | the four deep holes, from each counterbore floor down to z 11.2, 0.3 past the back's 11.5 | 4.8 (top corners), 2.6 (shoulders) below the floor; 8.3 below the face | T15's 12 of flute covers all of it. Not needed with Ø3.2 holes from the back |
| 7 | T1 | the outline: the plate's edge and the frame's sides x 13.4–23.4, down to 13.2, steps of 1.0 with the last three at 0.35, **no tabs**. Over x 31.2–57.9 this is only the 0.3 finish; elsewhere it is a slot in uncut wood, inside the block. This frees the part | 6.3 | collet ✓; flutes ✓ |

T14, the tapered ball, is not needed. On the ring's face it would leave up to
1.1 at the foot of the plate's step and round the counterbores, where T1 has
to go anyway. It could be a last, smoother pass if the flat cutter's steps
show after sanding.

## 5. How it comes free

In setup 2, the last operation cuts round the plate and the frame's sides,
from 19.5 down to 13.2. Setup 1 had already cleared below that, up to 13.5,
round the whole part. Round the lower ring, the back's clearing to 13.5
passes the ring's top, so that part of the outline is finished by the front's
roughing in step 2. Over x 31.2–57.9, step 2 has already cut the band out to
the block's edges. What keeps the part joined until step 7 is the uncut band
round the plate at x 23.4–31.2 and above x 57.9.

When step 7 breaks through, there are three pieces on the tape: the part on
its own back, 21.62 cm² of it (the pendant had about 16 cm²), and the two
ends of the waste frame, which came apart in step 2 (section 2).

The opening's plug is pocketed, never profiled, so no disc comes loose.

## 6. Thin and fragile, in oak

| Where | Measured | Why it matters |
|---|---|---|
| **The plate's rim under the star's two lower arms**, at the plate's lower edge, x 23.5 | Along x, from the STEP. Wearer's left (−y): **0.49** at (23.5, −10.75); under 1.0 over y −12.5 to −8.5, about 4 mm; under 1.5 over about 5.5 mm. Wearer's right (+y): **0.65** at (23.5, +11.25); under 1.0 over y +9.5 to +12.75, about 3.3 mm; under 1.5 over about 5.3 mm. 3.57 tall inside, 2.5 outside | Short grain: it runs across x, and the grain runs along x. It will break off while being cut or soon after. The worst place on the part. The two sides differ, so the star is not centred on the plate's edge |
| The eye's opening, its rim | 0.12 median, 0.34 at most. 0.3 in: median 0.73, least 0.40. 0.5 in: median 1.35, least 0.72. 1.0 in: median 3.10, least 1.58 (raster) | It will chip. The README's "0.3 at the edge, 2.5 half a mm in" is thinner here at 0.5 in, as a median over the whole rim |
| The rim pair's counterbores, (−19.3, ±23.0) | 1.1 to the ring's outside (r 30.0 + 2.6 against r 33.7), over the rebate, 2.4 tall; 1.28 to the chamfer inside, z 5.9–6.6 (raster) | It may split along the grain, with the screw's head pressing on it |
| The shoulder pair's counterbores, (19.5, ±28.5) | a feathered lip of 0.2–1.2, z 15.1–15.9, at x 16–18 (raster), where the sloping face drops below the counterbore's top; the counterbore's wall reaches z 16.94 at its highest (STEP) | It will chip |
| The register rebate | 1.15 deep, up to 2.83 wide, with at least 2.71 of wood over it. Its inner step is a wall 0.2–1.0 thick, z 0–1.15, along x 34.5–44.1 at y +33.3 to +34.5 (wearer's right), where a cavity comes up to it (raster) | The lip the cover registers on is broken through there or nearly |
| The ring | 8.0 wide radially at the bottom and at 210°, 8.3 at 240°, 8.7 at the sides (not 7.5) (raster) | The bottom, x −32.8 to −20.2, \|y\| < 15.8, is short grain: grain runs under 8 mm through the whole height, over 130 mm². That is where the rim screws pull |
| The bridge over the opening's top, x 18.3–21.6, \|y\| < 11.6 | grain runs 4.7–5.9 | short grain |
| The top corners, (66.3, ±31.9) | grain runs 3.9–5.3 | short grain, beside the top screws |
| Walls inside the cavities | (34.8, 11.9) 0.2–1.0 over z 4.6–11.6; (37.0, −7.0), along x 31–43, up to 1.4 over z 0.1–10.9; (41.1, 14.3) 0.8–1.0 over z 4.6–8.6; (29.0, −10.0) 0.2–0.6; (42.5, 25.7) 0.4; (25.9, 7.4) 0.2–0.8 (raster) | Ribs of the mechanism's cavities, drawn for aluminium. Read 0.2 as "under 0.5": it is two grid cells |
| Floors under the pockets | star 3.98 least (median 7.28), green moon 8.17, white moon 3.97 | fine |
| Other floors under 1.5 | none, apart from the opening's rim | — |

The raster put the plate's rim at 0.60 on both sides. The STEP shows 0.49 and
0.65, as above.

## 7. Time, and what to look at in simulation

**Rough time: about 1 h 35 min of cutting**, setup 1 about 55 min and setup 2
about 40 min. It is an estimate. Fusion's simulation gives the real figure.
The total is the sum of these pieces:

| | Setup 1, back | Setup 2, front | Basis |
|---|---|---|---|
| Facing | 4.6 | 4.6 | one pass over 89.9 × 135, at 2.2 over and 1200 mm/min |
| Roughing | 29.4 | 19.0 | 66.5 and 43.1 cm³ at half the T1 hardwood adaptive preset's 3.17 × 1.21 × 1180 = 4.53 cm³/min, for linking and narrow cavities |
| The ring's face | — | 7 | 1,408 mm² at 0.25 over and 1200 mm/min is 4.7, plus linking |
| Chamfer, curved floors, walls, pockets, outline | 10 | 5 | guessed |
| Rest machining and holes | 8 | 2 | guessed: T15, T8 and T7 on the back; T8 and the hole halves on the front |
| Tool changes, 45 s each | 2.25 (T1, T15, T8, T7) | 2.25 (T1, T8, T15, T1) | guessed |
| **Sum** | **54** | **40** | **about 94 min** |

For scale: the pendant's two programs were 20 and 45 min in Fusion.

**Look at these in Fusion's stock simulation before cutting:**

1. Shank and holder collisions where T1 goes deeper than its 12 of flute:
   - the opening's clearing on the back, to 16.5;
   - the step and the band, to 13.5;
   - from the front, the rim counterbores at 13.7 and the ring's lowest point
     at 13.2.

   Set the shaft clearance so the plain shank is checked.
2. That setup 1 leaves the part joined everywhere above 13.5. Nothing in it
   may cut through.
3. That in setup 2, step 2 clears x 31.2–57.9 out to the block's edges with
   no slivers left, and does not cut the band round the plate elsewhere; only
   step 7 does.
4. How the opening's plug breaks through. It should go from the middle
   outward, with no ring of skin left hanging from the knife edge, and end on
   one finishing pass at the rim that runs from the face into the void.
5. The plate's rim under the star's arms, 0.49 and 0.65: whether the adaptive
   pushes on it from inside the pocket.
6. The rest machining in the cavities: T15, T8 and T7 against the depths in
   section 4, T7's shank where it goes past its 8.5 of flute at (31.3, −6.2),
   (27.0, −6.4) and (40.3, 30.6), and what is still standing in the corners
   compared with the servo bodies.
7. The hole halves: T15 stopping at 11.5 from the back and 11.2 from the
   front.
8. The side clamp and the bracket against the moves that leave the block's
   edges: x 31.2–57.9 in both setups.
9. Every 2D cut on the right side of its line. The pendant's first toolpaths
   had all of them on the wrong side and Fusion called them valid
   (pendant README). Read the posted programs back, as `nc_check.py` does.
10. The Y travel. A 135–142 block is within the 200 mm the pendant's facing
    was checked against.

## 8. What would make it easier to cut, most valuable first

These are suggestions for the main session. Nothing here has been changed.

1. **Thicken the plate's rim under the star's lower arms.** It is 0.49 on the
   wearer's left and 0.65 on the right, short grain. Raising the star about
   1.5 mm in `crest_layout.py` gives about 2.0 on the thin side, then recheck
   the moons and the top screws. Or bring the plate's lower edge down from
   x 23.5. Centring the star in y would also even the two sides.
2. **Open the screw holes to Ø3.2.** ISO 273's coarse clearance for M2.5 is
   3.1 (from the standard, not checked here). Then T1 drills all six from the
   back in one setup, lined up with the cover, as 3.175 holes, pecking with
   full retracts in the two deep pairs. None has to be cut half from each
   side. As drawn, the 16.0 and 13.8 long holes cannot be cut from one side
   by any cutter in the library.
3. **Open the eye's opening by 0.5 mm, not 0.3.** At 0.3 in, the new rim
   would be 0.40 at its thinnest. At 0.5 in it is 0.72 at least, median 1.35.
   A 0.1–0.3 flip error changes the rim by 0.3–0.9 through the chamfer's
   slope, so 0.3 leaves no margin. This is the other agent's change. It moves
   where the back's opening clearing stops but needs no other tool.
4. **Give the back cavities corner reliefs of R1.0 or more where the floor is
   deeper than 9.5.** Then T15 (Ø2.0, 12 of flute) reaches them. Shallower
   than 9.5, R0.9 lets T8 do it, and R1.6 lets T1 do everything. That removes
   most of the rest machining in setup 1 and all but the slot pieces of the
   no-cutter list. This is the other agent's change. Also:
   - the 1.67 slots at 8.45 (x 49.9, 42.5 and 51.8): widening them to 2.1
     lets T15 do them instead of T7 at the end of its flute;
   - the two 0.4–0.6 slots at (42.2, ±5.8), floor 3.15;
   - the 0.8 slot at (−26.6, ±3.5), floor 4.14;
   - the 1.8–2.0 slots 10.6–11.8 deep at y 24–34;
   - the cavity walls under 1.5 in section 6.

   None of them is cuttable or strong in oak as drawn.
5. **Spot-face the shoulder counterbores** (a flat land about Ø7 at their
   mouth), or move them 1 mm up the module, so they no longer break out of the
   sloping face.
6. **The rim pair:** 1.1 mm of wood outside the counterbore, on short grain at
   the ring's bottom. Move them in to r 29.5 if the chamfer allows (1.28
   inside now), or use smaller heads.
7. **The rebate's step at x 34.5–44.1, y +33.3–34.5,** where a cavity comes
   within 0.2–1.0 of it. It is the eye project's to move.
8. **Thicker stock**, 21 mm, if Kai can get it. That gives about 0.75 of
   facing a side instead of 0.2–0.5, within the plan as written. Beyond 21.3
   the facing has to be split (section 1).

## Where the other agents' changes would land

- **Corner reliefs in the back cavities:** section 4's slot and no-cutter
  tables shrink; setup 1 step 6 may lose T8 and T7. The rest of the plan
  stands.
- **A bigger opening:** setup 1 step 3's clearing and step 4's chamfer move
  out with it; the rim's thickness in section 6 has to be measured again.
  No tool changes.

Re-export the mesh and rerun both commands after either.

## What was not checked

- **No CAM, no stock simulation, no cut.** The reach check sweeps ideal
  cylinders over the surface. It knows nothing of deflection, chatter or tear.
- **The collet nut's diameter** is not in the library. The collet rule is the
  pendant's (2 mm under it, block top uncut everywhere), not a model of the
  nut.
- **Flute lengths of the corn bits** are the published figures for that class,
  not measured (cnc handoff). T7's 0.05 to spare at 8.45 depends on it.
- **The thin-wall check** works in 0.25 mm slices on a 0.1 mm grid. It is
  blind to walls in between and calls anything under about 0.3 "0.2". Only
  the plate's rim and the slots have been measured on the STEP.
- **The plate's rim** is measured along x, normal to the plate's edge. Where
  the arm's side is oblique, the true wall is a little thinner.
- **The STEP has a Ø5.2 cylindrical face inside the wood at (26.0, ±31.0),
  z 14–17,** where v63's neck counterbores were plugged. Points either side
  are wood. It does not change the cut, but check that the CAM body is one
  solid there.
- **The short-grain check** assumes the grain runs exactly along x.
- **The error budget for the flip** is reasoned, not measured.
- **The mesh's stray cells on vertical walls** were left as they are; the
  extremes now skip cells within 0.3 of the outline.
- **The rebate's flat area** (about 8.2 cm²) is the raster's, not the STEP's.
- **The corner reliefs and the bigger opening the other agents are
  designing** are not in this mesh.
