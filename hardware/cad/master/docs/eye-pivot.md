# The eye's pivot, all in print

Kai, 2026-11-26: "the pivot where the eye sits, maybe have that [hole] be completely printed rather than half printed, half machined."

The front is machined: aluminium in the eye project's drawing, oak in this master's `eye_front`. The back cover is printed. The pitch axis runs along x on the split face z = 0, so the bores on that axis sit half in the front and half in the cover. Kai wants every pivot bore wholly in printed material.

Everything below is rebuilt by `software/utilities/eye_pivot.py` (gaze venv, about 12 s) from `ref/eye_v63_bodies.mesh.json` and `ref/eye_front_one_piece.mesh.json`, with `front_relief.json` and `crest_layout.json` for the checks. It writes `eye_pivot.json` and `eye-pivot.png`. Frame: the eye's native one. Lengths are mm.

![sections and plan](../eye-pivot.png)

## What is true in v63

Arcs are measured by casting rays from the bore axis every 0.5 degrees at 4 to 8 stations along each bore. The nearest surface within r + 0.35 gets that angle; the 0.35 allows for facets.

| bore | axis, x span | r | what turns in it | front | cover | verdict |
| --- | --- | --- | --- | --- | --- | --- |
| left pitch stub journal (`STUB_BRG`) | x, -28.6..-26.8 | 2.4 | gimbal stub r 2.2, on its M3 core | 180 | 180 | split |
| M3 pitch axle thread, brow nose | x, -32.3..-28.6 | 1.3 | nothing: the bolt is screwed in, and the stub turns on its shank | 142 (80 over x -32.3..-31.0, 180 inboard) | 218 | split |
| M3 head seat and clearance, brow tip | x, -33.7..-32.3 | 3.05 | nothing: the bolt head | 140.5 | 218.5 | split |
| right pitch boss bearing (`BOSS_BRG`) | x, 36.3..37.6 | 4.75 | gimbal boss r 4.5; the pitch servo shaft carries this end | 0 | 76 | printed already |
| yaw pivot cones | y, at ±17.4..18.6 | | yaw member on the gimbal ring | 0 | 0 | printed already |
| lid ears on the stubs | x, ±22.5..26.4 | | both lids on the gimbal stubs | 0 | 0 | printed already |
| lower lid sleeve under the upper lid's ears | x, ±24.4..26.4 | | upper lid on lower lid | 0 | 0 | printed already |
| lid link pivots, M2 x 4 | x, 27.25..38.1 | | printed links on printed cranks | 0 | 0 | printed already |
| socket pins, yaw ball links, servo shafts | | | printed on printed, or inside the servo | 0 | 0 | printed already |

- **The right bearing's span is its land, 36.3..37.6,** in the json too. `BOSS_BRG` is drawn to 37.95, but the horn bore r 6.6 starts at 37.6, so nothing bears past it. The json's `span_note` says so.
- **The thread arc is uneven along x.** Over x -32.3..-31.0 the cover's register lip rises to z 1.0 and the wood starts at z 1.15, so the cover holds 280 degrees there.
- **The thread starts at x -32.3, not -32.5.** That is where the head seat r 3.05 ends.
- **The internal pivots are not formed by the shell.** The nearest front or cover vertex is 2.8 to 8.9 mm from a point on each pivot's axis (`nearest_front_or_cover_mm`). That is measured to mesh vertices, not surfaces.
- **The right bearing is in the cover only, on a 76 degree arc.** The yaw drive's dogboxes cut away the rest. That is the eye project's own open item (`COMPACT_LAYOUT_STUDY.md` sections 22 and 23). It is printed already, so leave it.
- **`CPL_BRG` and `CPL_BRG_OUT` are dead constants in C2.**

So two things touch wood: the left stub's journal, and the M3 that the stub turns on.

## What was chosen

**One printed block for the M3, and a relief over the journal. No screwed cap.**

1. **`pivot_cap_nose`** is part of the back cover, not a separate part. It rises through the joint round the M3. Its main box is x -33.45..-28.8, |y| <= 4.05, z 0..4.2. A neck, |y| <= 2.5, carries it on to x -28.6, the journal's end wall. **Its two inboard vertical corners are rounded R1.5**, centres (-30.3, ±2.55). The M3's holes are cut through it as v63 has them: core r 1.30 to x -28.6, clearance r 1.60 to x -32.5, head seat r 3.05 to x -32.3.
   - The M3 then threads into PC all round for 3.7 mm. In v63 it was 1.3 mm at 280 degrees, then 2.4 mm at 180.
   - The bolt head seats wholly on PC. The block swallows the register lip under it.
2. **The journal keeps the cover's 180 degree lower half.** The wood's upper half becomes a flat relief, |y| <= 2.8, to z 4.5, so no wood touches the stub.
3. **The wood gets one pocket for the block**, cut from the split face, open through the brow tip. The relief runs on from it into the lid-ear trough, which is already open in v63.
4. **Both are cut with T1, the Z1's 1/8 in flat** (`z1-spiral-o-3175x12`, r 1.5875), from the back, 5.5 deep from z -1.0. No dogbones. This is in each pocket's `cutter` in the json.

### Corners

The pocket's two inside corners at (-28.5, ±4.35) come out at R1.5875. The square block's corners at (-28.8, ±4.05) are 0.424 from them, so the wood the cutter leaves would sit 0.233 inside the block. That was the check's major defect.

| fix | wood removed | walls | gap at the corner |
| --- | --- | --- | --- |
| **round the block R1.5 (chosen)** | none | unchanged | 0.313 (straight faces 0.3) |
| T1 dogbone at each corner | 0.91 mm² per corner in plan, through 5.5 | the dogbone runs 0.377 past the inboard wall and past the side wall; the inboard wall drops from 1.58 to about 1.2 | 0.3 |
| the eye project's DOG_R 1.05 | | | needs a 2.1 mm or smaller cutter, which means a second tool for two holes |

- **Rounding removes no wood and keeps every wall**, so it was chosen. It removes PC from the block's corners only, at |y| 2.55..4.05 inboard of x -30.3. Only the core r 1.3 is there, so the PC round the core is still thinnest at the neck, 1.2, as before.
- **The least corner radius is 1.2875** (the cutter's 1.5875 less the 0.3 gap). Above that, the straight faces set the gap at 0.3. R1.5 gives a margin and still meets the neck's side at |y| 2.5 with a 0.05 step.
- **The T1 dogbone** had to have its centre within 1.2875 of the block's corner. The least intrusive place for it is on the diagonal, at (-29.71, ±3.14).

**The gap as the cutter leaves it.** The tool now cuts the pockets as T1 would, on 0.05 voxels. Coming up from the back, a cutter centre is allowed wherever its disc misses all the kept wood at and below that height, and the cut is the union of the allowed discs inside the two boxes. Against the wood that is left:

- The block's nearest wood is **0.276** away, on a side face, where the true value is 0.3. The grid reads about 0.03 low.
- The corners measure more than that: **0.313** in plan, from the block's outline to the fillet the cutter leaves.
- The same run with the square block finds wood **0.174 inside** it. The exact value is 0.233.
- The cutter cannot reach **4.61 mm³** of wood inside the boxes. That is the two corner fillets and a one-voxel skin on the walls.

### Why not the bearing cap

A cap needs two M2 screws beside the bore.

- **Each screw takes 6.2 mm of x**, gaps included: a 4.0 counterbore for the cap head, 0.8 of cap wall either side, and the 0.3 pocket gap either side. That is 5.6 without the gaps.
- **The screws cannot sit on the axis**, where the 1.3, 2.4 and 3.05 holes are. So they go at |y| of 4 or more.
- **There is not room.** The pocket must keep 1.5 of wood inside the outline r 33.7, and the cap's inner face can at best sit flush with the lid cavity r 26.9. The band is r 26.9..32.2, which is 5.3 against 6.2. Inside the gaps it is 4.7 against 5.6.
- **The assembly order is against it as well.** The eye goes together with the core dropped into a face-down front, and the cover goes on last. A cap screwed into the cover has to close over the stub after the core is in, but its screws thread into a cover that is not there yet. Screwed into the cover first, the cap would have its heads trapped under the wood.

### Why not close the journal in print

A full printed ring round the stub would need the gimbal ring to go in along x. Its right boss sits in the horn, so it cannot. The block stops at x -28.6, 0.115 short of the stub's end, the same gap v63 has.

## Checks (all from the run)

| check | result |
| --- | --- |
| block against every v63 body except the front | gimbal ring 0.115 (axial, stub end, as v63), its snap-off fins 0.5, upper lid 2.2, lower lid 2.1. The only overlap is with the cover's register lip (z 0.03..1.0), which the block joins |
| block's underside on the cover | 1410 columns, which is the whole footprint less the bore circles at each x (r 3.05 to x -32.3, 1.6 to -32.5, then 1.3, each + 0.1). 100% of them are solid cover just below z 0 |
| block to the wood as cut | 0.276 on the voxels (0.3 true), 0.313 at the corners |
| moving parts to the wood as cut | gimbal ring 0.604 (0.139 against the v63 wood), upper lid 0.467, lower lid 0.424 |
| wood over the pocket roof (z 4.5) | 1.85 at the tip (x -33), rising to 2.55 at x -29 and 2.7; over the relief 2.7..3.0 |
| pocket side walls to the outside | under 1.5 over x -33.4..-32.0: 0.03 at the tip, 0.38 at -33.0, 1.18 at -32.2, 1.58 at -31.8, then 1.63 or more |
| pocket's inboard end, beside the relief, to the lid-ear trough | 1.58 |
| relief side walls | the face of the post between pocket, relief and trough; under 1.5 only at its 90 degree corner with the trough, x -28.4..-27.0 |
| wood columns with more than one run (0.05 grid, x -35.6..-22.0, \|y\| <= 9) | none in the pocket footprints; 19 elsewhere, before and after alike. Four columns are emptied, all at the outline r 33.7 beyond the block's tip (wood z 1.6..2.7 there), part of the open end |
| screws | none added; the M3's thread is 3.7 mm, all PC |

- **The walls are measured to the nearest air.** In each horizontal slice z 1.25..4.45, the tool takes the distance from each face voxel of the pocket as cut to the nearest air that is not the pocket: outside the outline, the lid-ear trough, or the opening. That fixes the check's second defect: the old table measured along +y, which near the tip runs almost parallel to the outline.
- **The 1.5 rule is not met within about 1.4 of the open end.** There the pocket's side meets the outline at an 82.6 degree wedge, which is an edge, not a thin wall.
- **The relief's sides are the same kind of thing.** The relief opens into the lid-ear trough, so the wood beside it is a post with a 90 degree corner. The post is 1.58 thick in x, hangs from the roof, and joins the side wall.
- **There is a second square corner at the register rebate.** Below z 1.15, near x -30.7 and |y| 4.4, the pocket's side meets the rebate's edge.

**Nothing that moves can reach the block, without a sweep.** Near the block, the gimbal ring and both lids turn only about x, so their x extent does not change with pose. They stop at x -28.48, -26.4 and -26.5. The eyeball and the yaw member stay within r 20.15 of the centre. The block is at x <= -28.6.

### Against the rest of the front

- **The reliefs in `front_relief.json`.** This was the version saved 2026-11-28 00:53:39, with 16 reliefs. The nearest relief, number 0, is 54.13 from either pocket in plan.
  - That file's one conflict at this end is wood on the gimbal stub over the journal (x -28.59..-26.99). The journal relief takes it away: the ring is 0.604 from the wood as cut.
  - Its offset opening (z 0..19.5) is included in the column and wall checks. It meets the relief at x -26.5.
- **The six screws, with 3.2 holes.** The nearest are the rim pair at (-19.3, ±23.0). Their counterbore (r 2.6) is 18.2 from the pockets, and the hole (r 1.6) is 19.2.
- **The stones' pockets** from `crest_layout.json`, with the star raised 1.5 on 2026-11-29. The nearest is the star, 52.56 away.

**Not checked:**

- the eye project's sweep and gaze tools, which need its own data
- its `columns.py` on the cover
- the assembly in the real parts
- the M3's pull-out in PC
- the pocket on the real T1, which may cut a little under or over 3.175

## What it changes elsewhere

**`FRONT_SCREWS`: no change.** With the pivot printed, the wood no longer carries the eye at this end. The six screws only hold the wood on.

**Pockets added to the front** (native x, y, z boxes, cut from the split face with T1):

| pocket | x | y | z |
| --- | --- | --- | --- |
| for `pivot_cap_nose` | -35.0..-28.5 (open through the tip) | -4.35..4.35 | -1.0..4.5 |
| neck and journal relief | -28.5..-26.5 (open into the lid-ear trough) | -2.8..2.8 | -1.0..4.5 |

**For the eye project's own drawing.** These are also in `cover_changes` in the json.

- **Cover:**
  - Add the block to the cover with its two R1.5 corners, and trim it to the outline r 33.7 at the tip. The json's box stops at x -33.45, inside the outline, so that it is a plain box. That leaves a 0.25 step at y 0 on the master's copy.
  - Re-run `_pivot_bolt_cut` through the block. Its docstring's "split between the halves" stops being true.
  - Print the hole as a teardrop pointing +z, since the cover prints back-down. Cap the teardrop at z 3.5, so 0.7 of roof stays over the head seat.
- **Front (aluminium or oak):**
  - Cut the pocket and the relief above with the 1/8 in flat, in place of the upper half-bore over `STUB_BRG`. No dogbones.
  - Drop the stone-holder thread at 180 degrees, (-30.25, 0). In v63's frame it reaches down to z 3.45, so it would break into the pocket roof at 4.5. The master already fills all twelve.
- **Assembly:**
  - The front no longer cradles the left stub while the core is dropped into a face-down front. The core rests on the eyeball and lids until the cover goes on. After that the M3 goes in from the tip, as now.
  - The brow tip's end face shows printed cover up to z 4.2 across 8.1, under 1.85 of oak.

**For this master** (the main session, in Fusion):

- **Build `pivot_cap_nose` from `caps[0].solids` in order** as its own body, coloured as printed. Two of them are vertical cylinders, the corner roundings, added after their corner boxes are cut. It stands in for cover material: the linked cover cannot be edited here.
- **Cut both `front_pockets` boxes from `eye_front (PROPOSAL)`.** The boxes are the design. The R1.5875 the cutter leaves in the two corners is not modelled, and the block's R1.5 clears it.
- **Re-run `check`.** Expect the block to touch the linked cover's lip (z 0..1.0) under its footprint, as a union would.
