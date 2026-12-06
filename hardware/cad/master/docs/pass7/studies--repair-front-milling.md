# repair:front-milling

Agent report, copied as it was returned (studies). Not edited.

## Summary

I fixed all nine defects in front_depths.py and front-milling.md, re-ran the mesh tool, and checked the disputed figures against the STEP with ray probes. No CAM was made, nothing was simulated or cut, and I did not touch any file outside my own.

Tool changes:
- Cells within 0.3 mm of the outline are now left out when the tool takes the deepest points. They sit on the facetted outer wall.
- A new `--step` mode, run with the crown-cad python, measures the figures the 0.1 mm raster gets wrong: volume, flat areas, hole and counterbore sizes, the ring's lowest point, the plate's rim and the 8.45 slots. Matplotlib now loads only when the pictures are drawn, so the same file runs in both pythons. Both PNGs were regenerated, and the deepest-point marker now sits on a rim counterbore.

What changed in the plan:
- **Deepest cuts:** 13.7 from the front, at the rim counterbore floors (z 5.8). The ring's face is lowest at z 6.31, at (-33.65, 0), so 13.2 deep. The back stays at 16.16, or 16.5 where the opening is cleared. The 15.64 was a raster edge cell: the STEP top there is z 6.52. T1 now runs 1.7 past its 12 mm flute (in the Ø5.2 counterbore, where the shank is in air) and 1.2 past on the ring, not 3.6. The ring would hang 13.2 off the tape, not 15.6.
- **Stock thickness:** the plan as written allows 21.3 mm, not about 23. Setup 1 faces the back to 19.8 and clears the opening 16.5 above that face. For thicker stock, take at most 1.5 off the back and the rest off the front; that allows up to 25.3 but changes both setups' offsets.
- **The 8.45 slots:** the STEP shows them 1.67 wide, 2.29 at the R1.05 ends, with middle bays 3.06–3.31 wide and 8.65 deep. T10 does not fit, so it is dropped. T7 (1.5 x 8.5) now cuts the slots to 8.45 with 0.05 of flute to spare. T8 fits only in the ends, and T15 takes the 8.65 bays, which are deeper than T7's flute. A T7 rest pass is added to setup 1 step 6.
- **The 0.8 slot at (-26.6, ±3.5):** T4 does not cut it (it leaves 2.1 mm², more than T1). It now appears only in the no-cutter table.
- **The other "slots" at 11.03:** they are R1.05 corners of a pocket about 17.7 x 9.6, so T15 (R1.0) reaches them. The slot table now gives, for each place, what every cutter still leaves within 1.5 mm, from the tool's own maps. Floors measured on the STEP are marked.
- **The frame:** the 2.9 margin is less than T1's 3.175. So setup 2 step 2 now clears the band out to the block's edges over x 31.2–57.9, which leaves no slivers. That splits the waste frame into two end pieces. Each stays joined to the part through the uncut band round the plate (x 23.4–31.2 and above 57.9) until step 7. The clamp goes on the bracket-end piece; the far piece has tape only, unless Kai adds a second clamp outside x 31.2–57.9.
- **Hole halves:** T15 now stops at z 11.5 from the back (0.5 of shank clearance) and comes down to 11.2 from the front. That is 4.8 and 2.6 below the counterbore floors.
- **The plate's rim under the star (STEP, measured along x):** 0.49 at (23.5, -10.75), under 1.0 for about 4 mm, on the wearer's left. 0.65 at (23.5, +11.25), under 1.0 for about 3.3 mm, on the right. Raising the star 1.5 gives about 2.0 on the thin side.
- **Time:** about 1 h 35 min, given as a table whose pieces add to 94 min: setup 1 about 54, setup 2 about 40.
- **STEP values now quoted:** 60.39 cm³; 21.62 cm² flat on the back, 17.69 cm² on the face; counterbores Ø5.2 (0.35 a side for an M2.5 head). The shoulder counterbore wall reaches z 16.94. T1 makes 3.175 holes, and the deep ones need pecking with full retracts, since they have 2.1 and 4.3 mm of plain shank in the hole.

Two things the brief's report had wrong that the checker did not raise:
- The green moon's horn tip: T8 leaves 0.05 mm² there and T7 0.01. The report said T8 takes it all.
- The STEP has a Ø5.2 cylindrical face inside solid wood at (26, ±31), z 14–17, where the old v63 neck counterbores were plugged. It is noted under "What was not checked".

## Numbers

| what | value |
|---|---|
| part size / volume (STEP) | 104.28 x 84.12 x 19.5, 60.39 cm3 |
| deepest cut on the part, front / back | 13.7 at the rim counterbore floors (z 5.8); ring face 13.2 (z 6.31 at -33.65, 0) / 16.16 at (20.7, -5.8); opening cleared from the back to 16.5 |
| thickest stock the collet rule allows | 21.3 as planned; 25.3 with at most 1.5 off the back and the rest off the front |
| flat contact: back z0 / face z19.5 (STEP) | 21.62 cm2 / 17.69 cm2 |
| plate rim under star, along x (STEP) | -y 0.49 at y -10.75, under 1.0 about 4 mm; +y 0.65 at y 11.25, under 1.0 about 3.3 mm |
| 8.45 slots (STEP) | 1.67 wide, 2.29 at the R1.05 ends, middle bays 3.06-3.31 at 8.65; cut by T7 (0.05 flute spare), T15 in the bays |
| margin across in 89.9 oak | 2.9 a side (less than T1's 3.175) |
| where the band runs off the block / frame splits | x 31.2-57.9, cleared in setup 2 step 2 |
| hole halves with T15 | back to z 11.5, front down to z 11.2 |
| counterbores (STEP) | Ø5.2; shoulder wall to z 16.94 |
| removal back / front (including 5 mm band) | 66.5 / 43.1 cm3 |
| rough cutting time (estimate) | about 94 min: setup 1 about 54, setup 2 about 40 |
| flip error (estimate) | 0.1-0.3 mm |

## For the main session

Nothing needs Fusion yet. In the shared docs:
1. README.md, "The eye's front: one wooden piece", "What wants care when it is cut":
   - Add a bullet for the plate's rim under the star's lower arms: 0.49 at (23.5, -10.75) on the wearer's left, under 1.0 for about 4 mm; 0.65 at (23.5, +11.25) on the right, under 1.0 for about 3.3 mm. Short grain.
   - Change "The ring is about 7.5 mm wide" to 8.0–8.7.
   - Change "The deepest cut is 15.2 mm from the front and 16.2 mm from the back" to "13.7 from the front (the rim counterbores' floors; the ring's face 13.2) and 16.16 from the back". Do not use 15.64.
   - Link docs/front-milling.md as the milling plan.
2. docs/handoff.md, "Pick up here", under "Still to settle with Kai", point to docs/front-milling.md and add:
   - the plate rim (0.49 / 0.65);
   - Ø2.9 holes cannot be cut from one side (suggest Ø3.2, which T1 drills as 3.175 from the back);
   - stock: a second piece of 89.9-wide oak at least 120 long; up to 21.3 thick with the plan as written, only 0.5–0.8 to face off on a 20.2 block;
   - a second side clamp for the far end piece of the frame.
3. docs/backlog.md: add a row "Mill the eye's front", status "plan written, no CAM", with the eight suggestions from section 8 of the doc.
4. If Kai agrees, in order of value:
   - raise the star about 1.5 mm with the crest_layout.py dials (and consider centring it in y), then recheck the moons and top screws;
   - change the M2.5 hole diameter in the 'screws' frontplate step to 3.2;
   - tell the agent enlarging the opening that 0.5 mm all round is needed, not 0.3 (0.3 leaves 0.40 at least);
   - tell the corner-relief agent: R1.0 or more where the floor is deeper than 9.5 (for T15); widen the 1.67 slots at 8.45 (x 49.9, 42.5, 51.8) to 2.1; and look at the 0.4–0.6 slots at (42.2, ±5.8), the 0.8 slot at (-26.6, ±3.5), the 1.8–2.0 slots at y 24–34, and the cavity walls under 1.5.
5. After any of those changes, re-export the mesh and rerun both, from the Gizmo folder:
   - `~/.local/share/crown-gaze-venv/bin/python -I hardware/cad/master/tools/front_depths.py` (about 80 s; rewrites both PNGs)
   - `~/.local/share/crown-cad/bin/python -I hardware/cad/master/tools/front_depths.py --step` (about 2 min)

   The doc's tables must then be updated by hand.

## Open

- Whether Kai has a second piece of the 89.9-wide oak at least 120 long. The pendant's blank uses up the one block.
- Whether the block's faces are flat to 0.2 mm. There is only 0.5–0.8 mm to face off in all.
- Whether Kai has a second side clamp for the far end piece of the frame. The pendant used one. Without it, that piece is held by tape alone once step 7 frees the part.
- Not done: no CAM, no Fusion stock simulation, no test cut. The time (about 1 h 35 min) and the 0.1–0.3 mm flip error are estimates; the time's finishing, rest-machining and tool-change pieces are guesses.
- The plate's rim under the star (0.49 / 0.65, short grain) needs a design decision: move the star or the plate's edge.
- Screw holes: Kai to choose Ø3.2 cut from the back in one go (T1 makes 3.175), or Ø2.9 as drawn, cut half from each side with T15.
- T7 has only 0.05 of flute to spare at 8.45. Its 8.5 is the published figure for that class of corn bit, not measured.
- Only the plate's rim, the slots, the ring's low point, volume, flats and holes were measured on the STEP. The wall, floor, rim-thickness and no-cutter tables are still the 0.1 mm raster's; several no-cutter pieces may be facets (for example (48.4, -16.2), where the STEP corner is R1.05 and T15 fits).
- The STEP has a Ø5.2 cylindrical face inside the wood at (26, ±31), z 14–17, where v63's neck counterbores were plugged. Points on both sides are wood. Check that the CAM body is one solid there.
- The collet nut's diameter is not in the library. The pendant's 2 mm rule was used.
- The corner reliefs and the bigger opening other agents are designing are not in this mesh. The doc says where they would change the plan.
- The ISO 273 (M2.5 coarse clearance 3.1) and ISO 4762 (head Ø4.5) figures are from the standards, not checked here.

## Files

- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/docs/front-milling.md`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/tools/front_depths.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/front-depth-front.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/front-depth-back.png`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/front-milling/front_depths.json`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/front-milling/front_depths_step.json`
