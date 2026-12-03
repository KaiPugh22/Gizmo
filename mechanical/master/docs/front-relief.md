# Cutting the wooden front with the mill's own tools

2026-11-28, revised 2026-11-29 after a check (what changed is at the end). Covers `eye_front (PROPOSAL)`, the one oak piece (z 0 to 19.5). Three things were asked:
- can the Z1's own tools cut it;
- the six screws checked on the part's own mesh;
- the knife edge round the eye's opening.

Tools:
- [`../tools/shell_columns.py`](../tools/shell_columns.py) builds the column maps;
- [`../tools/screw_map.py`](../tools/screw_map.py) checks the screws and draws [`../screw-map.png`](../screw-map.png);
- [`../tools/front_relief.py`](../tools/front_relief.py) does everything else and writes [`../front_relief.json`](../front_relief.json) and [`../front-relief.png`](../front-relief.png). It takes about 20 minutes.

Every number below is from a run of these on 2026-11-29 unless it says *estimate*, *one-off* (the same functions, run once from a scratch script at another grid) or that it is the checker's.

The frame is the eye's native one: x up the module, y across (+y is the wearer's right), z out of the face. The split face is z = 0. All lengths are mm.

**What the mesh is.** `ref/eye_front_one_piece.mesh.json` is the front as it was on 2026-11-27: holes at 2.9 (r 1.43), the stone pockets before the star was raised on 2026-11-29, no reliefs. Both tools take the current numbers from elsewhere:
- the clearance hole and counterbore radii from `fusion_master.py` (`FRONT_SCREW_CLR_R` 1.6, so 3.2 holes, and `FRONT_SCREW_CB_R` 2.6);
- the pockets from `crest_layout.json`, with floors at z 19.5 − depth: star 15.93, green moon 16.82, white moon 17.47.

## 1. Method

- **Columns.** `shell_columns.py` casts a vertical line through every mesh at each point of a 0.05 mm grid (2180 × 1760 points). It keeps every solid run along z. The input is the wooden front and all 30 bodies of v63. The result is `ref/eye_v63_columns.npz`, 4.9 MB.
  - The front has one run per column except on vertical walls. A line that lands on a wall (the holes, the counterbores, the rebate's step) reads as two runs. These are mesh hits, not gaps.
  - So the front is described by its lowest bottom `lo` and highest top `hi` in each column.
- **What a cutter from the back leaves.** At height z, the air a flat cutter can reach from below is the set of columns with `lo > z`. A cutter of radius r takes out the opening of that set by a disc of r; the rest of that air stays as wood.
  - This is exact for any flat end mill with a vertical axis.
  - Slices are 0.05 apart, from 0.025 to 16.575.
- **Distance to the parts.** Each leftover voxel takes its 3D distance to the nearest part: the xy distance in each slice within 1 mm of it, combined with the height between.
- **Fine check.** Round each relief, `front_relief.py` rasters the front and the parts again from the meshes, at 0.02 with slices 0.025 apart, and repeats the cutter and distance steps there. A relief grows until this finds no leftover nearer a servo than 0.32. This was added because the 0.05 grid missed a spot at 0.28 (section 7).
- **Ball-end check.** For the pivot troughs (section 4), what T14 leaves is a grey-scale opening of `lo` by the tool's profile.
  - T14 is an R0.5 ball on a 4.15°-a-side taper to the 1/8 in shank.
  - This is also exact for a vertical tool. It runs on the 0.05 grid only.
- **Clearances.**
  - **Servos: 0.3**, as briefed.
  - **Everything that moves: 0.4.** That is the low end of the eye project's measured running clearances: yaw 0.40–0.45, sockets 0.45, links 0.50.
  - The horn sockets count as moving. The brief listed them as fixed, but the eye project's HANDOFF has each socket clicked onto its horn, so it turns with it. Nothing comes nearer than 0.55 to a socket, so the choice changes nothing.
  - Only one pose of each moving part is in the mesh. Other poses were not checked.
- **What is not counted as a part:**
  - the boards and the hatch, which are all below z −16;
  - the gimbal's snap-off fins;
  - the iris and pupil paint guides;
  - the printed pivot block (`eye_pivot.json`), which is part of the cover.

## 2. The six screws (A)

`screw_map.py` checks the README's rule against the wooden front's own mesh. A column counts as good when its lowest bottom is at or below the 1.15 rebate and its highest top reaches the counterbore's floor. The run count is not tested, because of the wall hits above. Between r 1.43 (the mesh's hole) and r 1.6 (the drill) the wood counts as drilled.

"Solid for 2.25 round the hole" has two readings, so both are given:
- **from the axis**, r 2.25, as last pass and the eye project's `c2_screws.py` read it;
- **past the hole's edge**: r 1.6 + 2.25 = 3.85 in the front, and r 1.05 + 2.25 = 3.30 round the cover's 2.1 pilot.

| at | screw | tip z | front good to r | cover good to r: v63 / old pilots filled | cover needed to z | counterbore to pocket | counterbore wall to outside | r 2.25 | past the edge |
|---|---|---|---|---|---|---|---|---|---|
| (62.0, +32.0) | M2.5 × 20 | −4.0 | 3.73 | 1.99 / 3.70 | −5.8 | 2.11 | 2.46 | passes once the pilot is filled | **fails: front** |
| (62.0, −32.0) | M2.5 × 20 | −4.0 | 3.72 | 1.99 / 3.69 | −5.8 | 3.05 | 2.50 | passes once the pilot is filled | **fails: front** |
| (19.5, +28.5) | M2.5 × 20 | −6.2 | 5.74 | 5.92 / 6.87 | −8.0 | 6.87 | 3.14 | passes | passes |
| (19.5, −28.5) | M2.5 × 20 | −6.2 | 5.74 | 5.93 / 6.87 | −8.0 | 7.97 | 3.14 | passes | passes |
| (−19.3, +23.0) | M2.5 × 10 | −4.2 | 3.18 | 3.03 / 3.03 | −6.0 | 43.7 | 1.08 | passes | **fails: front, cover** |
| (−19.3, −23.0) | M2.5 × 10 | −4.2 | 3.18 | 3.05 / 3.05 | −6.0 | 43.6 | 1.07 | passes | **fails: front, cover** |

What limits each:
- **Top corners, r 3.73.** Out there the front's bottom rises to 13.5, the plate's underside.
- **Shoulders, r 5.74.** The top drops below the 13.8 floor.
- **Rim, r 3.18.** The bottom rises above the rebate (1.21 at r 3.18, 1.71 by r 3.2) where the opening's chamfer starts, at 26.8 from the eye's centre. The cover under it is good to r 3.03.

What the table says:
- **Read from the axis, all six pass once the cover is redrawn.** Against v63's cover as it is, the two top corners fail: v63's pilots at (59, ±32) break the ring at r 1.99. This is the 0.9 mm of PC that the README already mentions.
  - "Old pilots filled" stands in for the redrawn cover by giving each old pilot the median depth of the ring round it. That is an approximation of a cover that does not exist yet.
- **Read past the hole's edge, only the shoulders pass.** The top corners fail by 0.12 in the front; the rim fails by 0.67 in the front and 0.27 in the cover.
- **The rim counterbores are close to the outside.** They sit 1.07 from the ring's outside. That is above the eye project's 0.8 (`CLEAR_R = CB_R + 0.8`).
- **The 1.5 mm pocket rule passes.** The nearest counterbore to a pocket is 2.11, at the top corner on the white moon's side; the green moon's is 3.05.
- **The 3.2 holes are not in the mesh.** The tool finds the 2.9 holes and counterbores in it (`hole and counterbore found: True`) and checks the wood from r 1.6 out. To check the holes as drilled, re-export the front's mesh after the `screws` step and re-run `shell_columns.py`.

The 2026-11-28 version of this section said the front was solid only to r 2.59 at the shoulders and 2.44 to 2.59 at the rim. That was the counterbore's own wall at r 2.6, read as a second run. It was wrong, and so was its conclusion that the shoulders would fail the stricter reading and the top corners pass it.

## 3. What a cutter from the back leaves (B)

The leftover that comes nearer a part than its clearance, as drawn, on the 0.05 grid:

**1/8 in (T1, T13), r 1.5875.** The "worst slice" column is the largest area of conflicting leftover in one 0.05 slice.

| x | y | z | part | nearest | worst slice | volume |
|---|---|---|---|---|---|---|
| −28.6..−27.0 | −2.4..2.4 | 0.00..2.45 | gimbal ring (pivot trough) | 0.00 | 2.60 mm² | 2.85 mm³ |
| −26.7..−26.6 | −4.7..−3.8 | 1.90..3.30 | upper lid (pivot trough) | 0.36 | 0.02 | 0.01 |
| −26.7..−26.5 | 3.8..5.2 | 0.00..3.40 | upper lid (pivot trough) | 0.35 | 0.02 | 0.03 |
| 27.5..28.3 | −13.6..−12.8 | 7.05..8.30 | yaw servo, wire block | 0.00 | 0.29 | 0.26 |
| 27.5..28.2 | −11.2..−10.4 | 7.05..8.30 | yaw servo, wire block | 0.00 | 0.24 | 0.24 |
| 31.6..32.4 | −16.4..−15.6 | 0.35..9.95 | yaw servo corner | 0.00 | 0.28 | 2.53 |
| 31.6..32.4 | −8.4..−7.6 | 9.30..9.95 | yaw servo corner | 0.00 | 0.25 | 0.07 |
| 41.8..43.2 | 10.2..13.7 | 4.55..8.25 | upper-lid servo, top plate | 0.00 | 4.22 | 10.51 |
| 41.8..43.2 | 15.3..18.5 | 4.55..8.20 | upper-lid servo, top plate | 0.00 | 3.51 | 9.81 |
| 47.6..48.4 | −16.4..−15.6 | 0.00..11.00 | yaw servo corner | 0.00 | 0.28 | 3.00 |
| 47.6..48.4 | −8.4..−7.6 | 0.00..11.00 | yaw servo corner | 0.00 | 0.29 | 3.11 |
| 49.2..50.6 | −4.3..−0.8 | 4.55..8.25 | pitch servo, top plate | 0.00 | 4.35 | 10.83 |
| 49.2..50.6 | 0.8..4.4 | 4.55..8.20 | pitch servo, top plate | 0.00 | 4.33 | 10.76 |
| 51.1..52.5 | 18.7..22.2 | 4.55..8.25 | lower-lid servo, top plate | 0.00 | 4.22 | 10.51 |
| 51.1..52.5 | 23.8..27.4 | 4.55..8.20 | lower-lid servo, top plate | 0.00 | 4.20 | 10.45 |
| 53.1..53.9 | 10.1..10.9 | 0.00..3.45 | upper-lid servo corner | 0.00 | 0.29 | 0.87 |
| 60.2..60.6 | 24.3..24.6 | 4.55..8.45 | lower-lid servo, top fin | 0.25 | 0.04 | 0.13 |
| 62.4..63.2 | 26.6..27.4 | 0.00..3.45 | lower-lid servo corner | 0.00 | 0.29 | 0.87 |
| 62.7..63.2 | 18.6..19.3 | 0.00..3.20 | lower-lid servo corner | 0.00 | 0.17 | 0.51 |

**1.8 corn (T8), r 0.9:**
- the gimbal trough, 0.21 at the closest;
- the three servos' top-plate slots, touching (0.00), at up to 0.55 mm² a slice, z 4.55 to 7.85.

**1.5 corn (T7), r 0.75:** only the gimbal trough, at 0.32.

What the numbers mean:
- **Most of last pass's 34 mm² a slice is the top-plate slots, not corners.** Each lid and pitch servo has a 0.95 mm plate standing above its body, to z 8.1. In the wood it sits in a slot to z 8.45 that is a chain of 2.2 mm holes, with waists about 1.6 wide.
  - A 1/8 in cutter cannot enter the slot at all.
  - T8 cannot pass the waists.
- **T7 would clear every servo**, but not on its own: its 8.5 mm flute is shorter than the yaw-servo corners, which go to z 11.0. That is *an estimate* from the flute table, not computed.
- **Most corners are touching as drawn.** "Nearest 0.00" means the leftover touches or overlaps the part.
- **As drawn, the wood's least distance to each part is:**
  - gimbal ring 0.20;
  - each servo 0.40;
  - each socket 0.40;
  - lower lid 0.45, upper lid 0.50;
  - links and the link screw 0.65;
  - pitch drive 1.11.

## 4. The pivot troughs: not relieved

The gimbal's journal at x −28.5..−27.0 and the lid hubs at x ≈ ±26.6 ride in horizontal half-round troughs. The eye project's HANDOFF already says these need ball-end finishing.

A flat cutter cannot make a half-round of any size. Near the top, the trough is narrower than the cutter. A vertical relief there would take away the bearing surface and the faces that locate the journal along x. So no relief is proposed for them.

What the tools leave, as drawn and with `eye_pivot.json`'s two pockets cut from the back. The 0.05 grid lets the ball reach too far, so T14 is also run on finer rasters of the meshes (0.0125 at the −x end, 0.025 at the +x end):

| trough | tool | part | as drawn, 0.05 | as drawn, fine | with the pivot pockets, 0.05 | with the pivot pockets, fine |
|---|---|---|---|---|---|---|
| −x end | T14 ball | gimbal ring | 0.15 | **0.06** at (−28.55, −1.34, 0.89) | 0.67 | 0.64 |
| −x end | T14 ball | upper lid | 0.25 | **0.21** | 0.29 | **0.23** at (−26.62, −2.82, 3.97) |
| −x end | T14 ball | lower lid | 0.30 | 0.26 | 0.35 | 0.30 |
| −x end | 1/8 in flat | gimbal ring | 0.00 | | 1.15 | |
| −x end | 1/8 in flat | upper lid | 0.35 | | 0.35 | |
| +x end | T14 ball | upper lid / upper link | 0.60 / 0.57 | 0.56 / 0.54 | unchanged | 0.56 / 0.54 |
| +x end | 1/8 in flat | upper lid / upper link | 0.46 / 0.65 | | unchanged | |

- **The figures fall as the raster gets finer.** At the −x end, as drawn, T14 to the gimbal ring is 0.15 at 0.05, 0.10 at 0.025 (one-off) and 0.06 at 0.0125; to the upper lid 0.25, 0.23 and 0.21. The true figures may be lower still. (The checker's figure for the gimbal was 0.12.)
- **The pivot pockets take the gimbal's trough away.** The second pocket (x −28.5..−26.5, y ±2.8, to z 4.5) covers the journal's trough, and after it the nearest T14 leaves to the gimbal ring is 0.64.
- **The lids are still under 0.4 at the −x end**: upper lid 0.23, lower lid 0.30 with T14, upper lid 0.35 with the 1/8 in. These are the lid hubs' troughs at x ≈ −26.6, beside the pockets.
- **The pockets' own corners** (cut with the 1/8 in) leave nothing nearer a part than its clearance in the survey of section 7. Whether they clear the printed block is `eye_pivot.py`'s check, not this one.

**What T14 leaves at the −x end.** It leaves an R0.5 fillet where each trough meets its end wall. That fillet is what comes near the gimbal journal (as drawn) and the upper lid.

**Proposed: rough with the 1/8 in and finish the lid troughs with T14 (15 mm flute).** That leaves about 0.23 to the upper lid and 0.30 to the lower lid, under the 0.4 asked of moving parts. The other choice is to move the end walls out by 0.2 or more. That is a change to the bearing the eye project drew, so it is for Kai or the eye session to decide.

## 5. Reliefs for the 1/8 in cutter (C)

**How each relief was chosen.** For each conflicting cluster on the 0.05 grid, the tool searched all circles of r 1.7 that cover the leftover. It went one grid cell past the clearance, and drew each circle 0.02 small so that the rounding in the output cannot leave a cell outside. When no single circle could cover a cluster, it searched slots of r 1.7, every 2° and 0.05. It took the shape that removes the least wood and still passes the rules. Then:
- a relief that leaves a fin on the 0.02 raster is searched again with the fin test in the rules; a candidate that fails only on a fin may be lengthened toward it, 0.2 at a time;
- each relief is grown until the fine check finds nothing under 0.32 round it.

The rules each relief must pass:
- It is cut from the split face (z0 = 0) up to the cavity's roof at that spot.
- It leaves 1.5 of wood to:
  - the outside;
  - the opening;
  - every screw hole (at r 1.6) and counterbore (r 2.6 above its floor). These count as outside.
  - the flat 1.15 register rebate.
- It leaves 1.5 above its roof, and 2.0 under a pocket floor (the floors from `crest_layout.json`).
- It leaves **0.8** to any neighbouring cavity, unless it breaks through into it. `walls()` measures this as the least wood between the relief and air that is at least 1 mm further away going round through air.
  - 0.8 is about the wall the eye project drew there itself (0.7 to 0.9 on the column map). It is a judgement, not a test.
  - **`walls()` ignores grazes.** Where the relief touches the other cavity, even by 0.04, the way round is short, so the thin wood beside the touch does not count.
- **No fin longer than 1.0** (new, 2026-11-29). On the 0.02 raster, a fin is wood that is thinner than 0.8 after the relief, where the relief brought air nearer, and that stays so over 0.75 or more of height. Its length is the diagonal of its outline. The height test leaves out the band beside a sloped wall, which moves with height and is not a fin. This catches the grazes `walls()` misses.
  - In effect a relief that enters another cavity must go about 0.5 into it, or stay clear of it.
  - 1.0 and 0.75 are judgements, like the 0.8.

**What is relieved and what it costs.** Sixteen reliefs, all on the servo cavities:
- 10 circles and 6 short slots;
- every one cut with T1 (12 mm flute), the deepest to 11.03 from the back;
- 138.4 mm³ of wood in all, about 0.1 g.

| at (x, y) | shape | z0..z1 | for | removes | thinnest wall | longest fin |
|---|---|---|---|---|---|---|
| (28.56, −12.39) | circle r 1.7 | 0..8.43 | yaw servo, wire block | 5.8 mm³ | 2.27 | 0.95 |
| (28.96, −10.89) | circle | 0..8.43 | yaw servo, wire block | 2.4 | 2.75 | 0.71 |
| (32.76, −15.19) | circle | 0..11.03 | yaw servo corner | 7.6 | 2.75 | 0.42 |
| (31.26, −6.94) | circle | 0..11.03 | yaw servo corner | 4.8 | 1.10 | 0.38 |
| (42.52, 11.67)–(41.73, 12.20) | slot r 1.7 | 0..8.65 | upper-lid servo plate | 18.3 | 2.59 | 0.79 |
| (41.71, 16.71)–(41.71, 17.87) | slot | 0..8.65 | upper-lid servo plate | 13.7 | 3.00 | 0.55 |
| (47.26, −15.19) | circle | 0..11.03 | yaw servo corner | 7.9 | 3.91 | 0.12 |
| (47.26, −8.79) | circle | 0..11.03 | yaw servo corner | 8.4 | 2.65 | 0.12 |
| (49.86, −2.83)–(50.01, −2.11) | slot | 0..8.65 | pitch servo plate | 15.2 | 3.07 | 0.40 |
| (50.00, 2.13)–(49.90, 2.82) | slot | 0..8.65 | pitch servo plate | 14.9 | 3.00 | 0.40 |
| (51.78, 20.17)–(51.91, 20.89) | slot | 0..8.65 | lower-lid servo plate | 15.3 | 2.05 | 0.40 |
| (51.90, 25.13)–(51.83, 25.82) | slot | 0..8.65 | lower-lid servo plate | 15.1 | 3.00 | 0.41 |
| (52.76, 11.26) | circle | 0..4.53 | upper-lid servo corner | 3.5 | 2.74 | 0.48 |
| (59.41, 23.26) | circle | 0..8.65 | lower-lid servo fin | 0.9 | 3.91 | 0.00 |
| (62.01, 26.21) | circle | 0..4.53 | lower-lid servo corner | 3.4 | 1.60 | 0.12 |
| (61.86, 19.61) | circle | 0..4.53 | lower-lid servo corner | 1.4 | 1.75 | 0.25 |

Notes on the table:
- **The plate slots get two short slots each, one either side of the channel.** Covering a whole plate with one circle was never possible, because the plate's leftover spans 3.5 to 4.3.
- **The servo slots' roofs are 8.45 and the channel's is 8.65.** Each relief goes to the higher one.
- **"Thinnest wall"** is `walls()` in 0.25 slices over the relief's height, with every relief and the opening cut.
- **The upper-lid slot at (42.52, 11.67)–(41.73, 12.20) now breaks through** into the deeper cavity (roof 11.8) whose wall is at x 40.72. It reaches x 40.03, 0.69 into it. The first version reached x 40.67 and left an oak fin about 2.5 long and 4 tall beside that wall, 0 to 0.3 thick.
- **The yaw wire-block circle at (28.96, −10.89)** grazed the cavity wall at y ≈ −9.6 in its first version, at (28.86, −11.24): a fin 3.0 long, z about 7.5. It now crosses that wall. Its neighbour moved 0.07, from (28.51, −12.34), for a 1.04 fin.
- **The yaw corner at (31.26, −6.94) is centred outside the pocket.** Beside it a sloped cavity leaves a thin band in each slice near the top (z 10.4 to 11.0), but the band moves with height, so it is not a fin (0.38).
- **Every relief is at least 1.6 from the outside.** That is checked by the rule, not listed.

## 6. The opening's edge (D)

**What the edge is.** The opening's back is the lid clearance sphere: lo fits a sphere of r 26.9 about the eye's centre (fitted to two samples), the HANDOFF's lid clearance. It meets the face at a true knife edge, zero within the grid.

Wood thickness against distance from the edge, the thinnest anywhere round it and the median of each degree's thinnest:

| from the edge | 0.2–0.3 | 0.4–0.5 | 0.6–0.7 | 0.7–0.8 | 0.9–1.0 | 1.2–1.3 |
|---|---|---|---|---|---|---|
| thinnest | 0.31 | 0.66 | 1.00 | 1.19 | 1.52 | 2.06 |
| median | 0.54 | 1.15 | 1.81 | 2.13 | 2.77 | 4.12 |

The thinnest is always at 31° or 328°. Those are the two shoulders, where the face rises to the block and the sphere meets it at the shallowest angle.

**Proposed: the opening offset outward by 0.70 through the full thickness.** The new edge is at least **1.23**, measured on the new shape, with a median of 2.1.

Why 1.2:
- Oak is ring-porous. Its earlywood pores are a few tenths of a millimetre across, so an edge under about 1 mm is a few pores of wood and breaks out where the cutter leaves it.
- Sanding the edge will take about 0.2 more.
- So 1.2 is aimed to finish at about 1.0 at the two worst spots and 2 mm or more round most of the rim.
- That reasoning is judgement, not a test. A cut in an offcut would settle it.
- Each 0.1 more adds about 0.9% to the opening's area (measured at 0.6 and 0.7). 1.5 everywhere would need 0.9.

**What it does to the look.** The opening grows from 1845 to 1955 mm², edge r 21.46..25.79 to 22.16..26.50.

Seen from the front with the lids in the mesh pose, the area neither lid nor the eyeball covers goes from 200 to 257 mm². The band between the edge and what covers it changes as follows:

| | median | widest |
|---|---|---|
| as drawn | 1.11 | 4.02 |
| offset 0.70 | 1.74 | 4.61 |

**What it costs.** 115.4 mm³ of wood. Only wood is removed, so no clearance gets smaller.

**Effect on the rim screws.** With the 3.2 holes, the wood between the new opening and each rim counterbore is **1.27**, and to the hole **2.27**. The other screws are 7.7 or more from it.

The loop in `front_relief.json` has 394 points, at most 0.40 apart. It is the 0.70 offset of the opening as rastered at 0.05, so it is good to about ±0.03.

## 7. Check (E)

Reliefs, the opening and `eye_pivot.json`'s two pockets applied to the model, then section 3 re-run for the 1/8 in cutter alone:

- **Conflicts left (0.05 grid):** only the two upper-lid clusters at the −x trough, 0.35 and 0.36 against 0.4 (section 4, where T14 on a finer raster gives 0.23). The gimbal's cluster is gone with the pivot pockets.
- **Least distance from 1/8 in leftover to each servo, after:**

  | servo | 0.05 grid | fine check, 0.02 | 0.0125 |
  |---|---|---|---|
  | upper lid | 0.35 | 0.34 | **0.325** at (41.72, 14.98, 4.53) |
  | yaw | 0.38 | 0.33 | 0.34 |
  | pitch | 0.39 | 0.345 | 0.35 |
  | lower lid | 0.37 | 0.353 | 0.348 |

  - Every one was touching (0.00) before; the clearance asked was 0.3.
  - The fine columns cover each relief and 1 mm round it. The 0.0125 column is one-off.
  - Sockets 0.55, links 0.65 and 0.70, lower lid 0.50: all unchanged.
- **Every column is still one run of wood.** No column was emptied by a relief.
- **Wood removed:** reliefs 138.4 mm³, opening 115.4 mm³.
- **Thinnest wall** next to a relief (`walls()`): 1.10, at the yaw corner (31.26, −6.94). Longest fin: 0.95.
- **Thinnest wood at the new opening's edge:** 1.23.

## What was not checked

- **Other poses of the moving parts.** Only one pose of the lids, links, sockets, horns, gimbal and yaw member is in the mesh. The eye project carried the swept cavities down to the back face, so a corner left in a swept cavity could meet a part in another pose. The reliefs here are all on servos, which do not move.
- **The lids against the bigger opening, in other poses.** The opening only removes wood, so nothing can hit it. But what shows from the front was measured in one lid pose.
- **Cutting and grain.** Nothing has been cut. The 0.8 wall, the 1.0 fin and the 1.2 edge are judgements for oak; a test cut in an offcut would settle them.
- **The redrawn cover.** The screws' cover check passes only once v63's four pilots are gone. Filling them is approximated in `screw_map.py`.
- **The 3.2 holes and the raised star pocket on the mesh.** Both are taken from `fusion_master.py` and `crest_layout.json`, not from a mesh that has them. Re-export the front after the `relief` step and re-run all three tools.
- **The front's own face features.** The pockets, counterbores and the face are cut from the front. Only the back was checked here; last pass checked the pockets against the 1/8 in cutter.
- **The leftover away from the reliefs on a finer grid.** Only the reliefs got the 0.02 check, and the troughs the finer T14 check. Elsewhere the grid is 0.05, so distances are good to about ±0.05.

## What changed on 2026-11-29

A check of the first version found:
- **0.28 to the upper-lid servo** at (41.78, 15.15, 4.54), just outside the slot then at (41.71, 16.89)–(41.71, 17.86). The 0.05 grid missed it. The fine check was added; that slot now starts at (41.71, 16.71) and the spot is 0.325 at 0.0125.
- **A graze**: the upper-lid slot then at (42.41, 11.66)–(42.37, 12.24) reached 0.04 into the wall at x 40.72 and left a fin. The fin rule was added. It found a second graze the check had not, at the yaw wire block (section 5).
- **The screws' front radii** were the counterbore wall (section 2).
- **Stale numbers**: the opening to the rim hole is 2.27 with 3.2 holes, and counterbore to pocket is 2.11 / 3.05 with the current pockets.
- **The pivot pockets** had not been checked against the troughs (section 4).
