# verify:front-milling

Agent report, copied as it was returned (studies). Not edited.

**Verdict: defects found**

## Defects

### major: Deepest cut on the part from the front is 15.64 at the ring's outer edge (-32.5, -8.9); the ring's face runs z 3.86 to 17.0; the ring would hang up to 15.6 off the tape; T1 is 3.6 over its flute on the ring; and for_main asks for README's 15.2 to become 15.64.

- **Evidence:** 15.64 is an edge-cell artefact of the 0.1 grid (front_depths.py takes nanmin(zmax) over cells on the facetted outer wall). Vertical rays into the STEP give a top at z 6.30 at r 33.69 (180°) and 6.52 at (-32.5, -8.9). Away from the edge, my raster's lowest front surface is z 5.80, the rim counterbore floors, and the ring face's lowest is 6.37. So the deepest front cut is 13.7 (counterbores) and 13.2 on the ring face, not 15.64. T1 is 1.7 over its flute, not 3.6, and the ring hangs at most 13.2 off the tape.
- **Fix:** Ignore cells within about 0.3 mm of the outline when taking the extremes in front_depths.py. In the doc and in for_main, use front 13.7 (counterbore floors at z 5.8; ring face 13.2 at z 6.30) and back 16.16. Do not put 15.64 into README.

### major: Slot table: '(49.8, ±3.1), (42.4, 11.4), (51.7, 20-26) | gap 2.7-3.0 | floor 8.65 | T10 (2.4) or T15'.

- **Evidence:** The STEP profiles give a floor of 8.45 (the 8.65 floor is the deeper region next to it). The pockets are 2.22 wide with R1.05 ends (cylinder pairs 0.2 apart), and they narrow to 1.66 at (49.8, ±2.4). The tool's own maps agree that T10 does not fit: inside 1.5 mm of (49.8, -3.1), T1 leaves 5.57 mm2, T10 5.44, T15 1.46, T8 0.49 and T7 0.09; at (51.7, 23) T10 leaves 6.92. So T10 does not enter, T15 does not clear the neck, and only T7 (1.5 x 8.5, 0.05 of flute to spare) cuts them. Setup 1's operation 6 lists only T15 and T8.
- **Fix:** Correct the row to: gap 1.66-2.3, floor 8.45, T7 (or T8 where the gap is 2.2). Add a T7 rest pass to 8.45 in setup 1 operation 6 and drop T10.

### major: The 20 mm stick-out allows stock up to about 23 mm with no change to the plan.

- **Evidence:** The plan faces the back to 19.8 above the bed and clears the opening to 16.5 below the back face. That puts the tip 3.3 above the bed and the collet 23.3. With the plan's 2 mm rule, the uncut top can be at most 21.3 above the bed, so the limit is 21.3 mm stock as written. A 23 mm block leaves 0.3 under the collet. About 23 is only reached by moving the extra facing to the front (up to 4.3 there, since the front's real deepest cut is 13.7), and that changes the plan.
- **Fix:** Say 21.3 mm with the plan as written. For thicker stock, split the facing: back facing at most 1.5 (18 - 16.5), the rest from the front.

### major: What touches what: in setup 2 only the step-7 slot leaves the block (x 39.8-49.3, down to 13.2), and the bracket and clamp hold the block at its whole ends.

- **Evidence:** The margin is 2.9 a side, less than T1's 3.175. Setup 1's 5 mm band already removes the bottom 13.5 of both long edges over x 31.2-57.9, so the setup-2 outline cuts the waste frame right through on both sides over x 39.8-49.3. From then on the frame is two separate end pieces, joined only through the part until step 7. The plan has one side clamp, so one piece is held by tape alone. Over x 31.2-39.8 and 49.3-57.9 the slot also leaves four tapering slivers, 0 to 1.8 wide and 6.3 tall, with air under them from setup 1. Unless step 2's band clears them first (the doc leaves the band round the plate uncut), they can break loose during the slot. The doc also gives 39.8-49.3 in one place and step 2's 5 mm band (31.2-57.9) in another.
- **Fix:** State that the frame comes apart in two at x 39.8-49.3. Have step 2 clear the band to 13.2 over x 31.2-57.9 before the outline, so no slivers stand. Say what holds the second end piece (tape, or a second clamp outside 31.2-57.9).

### minor: Setup 1 operation 7: T15 helical to z 12 in the Ø2.9 holes from the back (the front half meets it at 11.7).

- **Evidence:** T15's flute is 12.0 (LCF 12, and the 3.175 shank starts at 12 in the library). Cutting 12 deep from the faced back face puts the shank exactly at the hole's mouth on the cover's register face, with zero margin. A 0.05 Z error or a shorter real flute means a 3.175 shank rubbing a 2.9 hole.
- **Fix:** Stop the back half at 11.5 and take the front half down to 11.2. That is still only 4.8 below the 16.0 counterbore floor, within T15's flute.

### minor: Slot table row '(-26.6, ±3.5) | 0.8 | 5.5 | T4 (0.8 x 5.5), at its limit'.

- **Evidence:** The tool's own map shows T4 leaving 2.11 mm2 there, more than T1's 1.46 (best of all cutters: 0.62), and the doc's no-cutter table lists the same spot. Zero margin on both diameter and flute is not a cut.
- **Fix:** Say nothing in the library cuts it, and leave it only in the no-cutter table.

### minor: Plate rim under the star's lower arms is 0.60 at its thinnest at (23.5, ±11.9), under 1.0 over 6.6 mm of its length.

- **Evidence:** Rays across the STEP show the rim is not symmetric: 0.48-0.50 at y -10.5 to -11.0 (wearer's left) and 0.64 at y +11.0 to +11.5. Under 1.0 runs about 4.1 mm on the -y side and 3.3 mm on the +y side, so 6.6 to 7.4 mm is both sides added, not 'its length'.
- **Fix:** Give 0.48 at (23.5, -10.8) and 0.64 at (23.5, +11.2), and give the lengths per side. The suggestion to raise the star 1.5 still gives about 2.0.

### minor: Rough time about 1 h 50 min (back about 60, front about 45).

- **Evidence:** The doc's own pieces (roughing 29.4 + 19.0, facing 4.6 a side, ring face about 7, chamfer and walls 15, rest and holes 10, seven tool changes 5.25) add up to about 95 min. 60 + 45 is 105, and the headline is 110: three different totals.
- **Fix:** Make the total the sum of the listed pieces (about 1 h 35), or name what the extra 15 min is.

### minor: Small figures from the 0.1 mm raster are quoted as the part's own: volume 60.56 cm3, counterbores Ø5.16 ('0.33 to spare a side'), back flat 21.72 cm2, face 17.83 cm2, and the shoulder counterbore top at 16.5.

- **Evidence:** The STEP gives 60.39 cm3, Ø5.2 (so 0.35 a side), 21.62 cm2, 17.69 cm2, and the shoulder counterbore wall reaching z 16.94. Also, 'Ø3.2 holes by T1 pecking' gives a 3.175 hole, and T1 has 4.3 mm of plain shank in the 16.3 deep hole.
- **Fix:** Quote the STEP values. Note that T1 makes 3.175 holes and that the deep ones want pecking with full retracts.

## What was checked

- software/utilities/front_depths.py runs from a clean shell with the doc's command (gaze venv, -I). I ran it in a scratch mirror so the project's PNGs were not touched: exit 0, 65 s against the 50 s the doc says. Its JSON and both PNGs are byte-identical to the agent's (cmp).
- The tool library: regenerating cnc/tools/build_library.py in scratch gives a Carvera Z1.json byte-identical to cnc/Carvera Z1.json. Every number the doc uses matches it: T1 3.175 x 12, T4 0.8 x 5.5, T7 1.5 x 8.5, T8 1.8 x 9.5, T9 2.0 x 10.5, T10 2.4 x 10.5, T15 2.0 x 12, all with 3.175 shanks; T1 hardwood adaptive is 12000 rpm, 1180 mm/min, 3.17 x 1.21, so 4.53 cm3/min.
- Machine figures (machine-setup.md, feeds-and-speeds.md): 13000 rpm, a 1200 mm/min ceiling, 200 x 200 travel, 45 s tool change, no probe. All match the doc.
- Stock (pendant README): one oak block 89.9 wide, 20.2 thick (20.0 to 20.3), just under 200 long, to be sawn to 135-142. The pendant is not cut yet. So 'only one block' and 'a second length of at least 120 is needed' both hold, and so does 2.9 a side across. The flip, the L bracket, the one side clamp and the 2 mm collet rule are all as the pendant's.
- Part size from the STEP via OCP: 104.264 x 84.116 x 19.5, 60.39 cm3, one solid. The divergence volume of the mesh is 60.46. The doc says 60.56 (raster).
- Hole floors and diameters from the STEP's cylinders: holes 2.9 ending at 16.0, 13.8 and 5.8; counterbores 5.2 (the doc says 5.16, from its raster). The Ø5.2 faces at (26, ±31) are internal seams: rays find solid from 0 to 19.5 there.
- Flat areas from the STEP's planes: z 0 is 21.62 cm2 (doc 21.72), the rebate at 1.15 is 8.12 (doc 8.16), z 19.5 is 17.69 (doc 17.83).
- My own raster of the mesh (half-cell offset grid, 0.1 and 0.05 mm) and rays into the STEP: the deepest cut from the back is 16.158, at the knife edge at the top of the opening. That confirms the doc's 16.16.
- Cavity roofs: in my raster nothing lies between 12.0 and 13.4 away from the opening. The plate's underside is 13.5 all round its outer edge, and the wall rises above the split only at x 13-24. The doc's 11.95, 13.5 and 'x 13.4-23.4' hold.
- Opening: 1844.7 mm2, x -25.75 to 21.45, y ±25.15, which matches. Chamfer slope near the rim is 2.99-3.40 in my raster against the doc's 2.9-3.5. Rim thickness at 0.5 mm in: least 0.84, median 1.53 (doc 0.72 and 1.35). Mine is measured to the boundary, the tool's to cell centres, so the doc's figures are conservative.
- Pocket floors 3.98, 8.17 and 3.97 follow from the STEP planes (15.93-11.95, 16.82-8.65, 17.47-13.5). The ring is 8.0 wide at the bottom (33.7 - 25.75) and 8.65 at the sides (y ±33.75 against ±25.1). Rim counterbore wall to the outside: 3.68 - 2.6 = 1.08. All match.
- Plate rim under the star, by rays into the STEP across x at z 19.5: the plate edge is straight at x 23.50. The pocket edge gives 0.48-0.50 at y -10.5 to -11.0 and 0.64-0.66 at y +11.0 to +11.5. The doc gives 0.60 at ±11.9. Raising the star by 1.5 still gives about 2.0.
- Rebate land at z 0 next to the cavity, from rays: 0.15 at x 36, 0.4 at x 40, 1.1 at x 44. The doc's '0.2-1.0, read 0.2 as under 0.5' holds.
- Flip error arithmetic: (19.8-10)·tan 0.5° = 0.086 and 2·0.05°·100 mm = 0.17. Both match.
- Block margins: 42.06 + 3.175 - 44.95 = 0.29 past the edge where the half-width is over 41.78; the band leaves the block where it is over 39.95. The spans x 39.8-49.3 and 31.2-57.9 match the tool's output.
- Setup order and references: the back first is sound. After setup 1 the long edges are notched only from the top down to 6.3 above the bed, so the block is still one piece at the flip. The bracket contacts at x < 31 and x > 58 and the front end are intact, so the flip registers without probe, nest or tabs, as the pendant's did.
- Freeing: the plate's edge (zmin 13.5 all round) and the frame's sides at x 13-24 are the only walls above the split. The front's cut to 13.2 overlaps the back's 13.5, and no disc comes loose from the opening.
- Cutter reach at the named back slots, from the tool's own maps (area left over 0.1 mm), checked against STEP profiles. At (48.2, -7.8/-16.2) and (31.8, -16.2) the 11.03 pocket corners are R1.05, so T15 reaches them; that row holds. Two other rows do not; see defects.
- Time arithmetic: 66.5/2.265 = 29.4 min, 43.1/2.265 = 19.0 min, facing 12136/2.2/1200 = 4.6 min a side, ring face 1445/0.25/1200 = 4.8 min. The doc's own components add up to about 95 min.
