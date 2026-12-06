# study:front-milling

Agent report, copied as it was returned (studies). Not edited.

## Summary

I wrote a milling plan for the oak eye_front on the Z1. It is checked against the part's own mesh at a 0.1 mm grid: depth maps from each side, how close each library cutter gets, walls and floors under 1.5 mm, and grain. No CAM was made, and nothing was simulated or cut.

Stock: Kai has one oak block, 89.9 wide and 20.2 thick (20.0 to 20.3), just under 200 long, which gets sawn to 135–142 for the pendant. A block that size fits this part: 2.9 mm spare on each side across, 15–19 mm at each end, grain along x. But the offcut left after sawing the pendant blank is about 55–63 long, too short for a 104.3 part, so this needs a second length of the same oak. Thickness is tight: only 0.5–0.8 mm over the part's 19.5. The plan faces the back to 19.8 above the bed, which takes 0.2–0.5 off, and leaves 0.3 for the front. That only works if the faces are flat. The plan zeroes Z on a scrap of tape stuck beside the block in both setups, unlike the pendant, which zeroed on the block's top; that way the part comes out 19.5 thick whatever the block measures. The collet rule (2 mm under it, as nc_check.py has it) allows stock up to about 23 mm with no change to the plan.

Order and flip: back first. Setup 2 then sits on the flat back (21.72 cm² at z 0) instead of the plate face (17.83 cm²) with the ring hanging up to 15.6 mm off the tape. The 66.5 cm³ of back roughing is done while the block is whole, the holes are cut in the same setup as the rebate the cover sits in, and the visible face is cut last. The flip is the pendant's: turned over left to right across the 89.9, back into the L bracket, one side clamp, front end stays the front. I estimate it leaves 0.1–0.3 mm between front and back features (not measured). That error barely matters for the screw holes if they are cut from the back. It does move the opening's rim thickness by about 3 times the error, because the chamfer is that steep. Bracket and clamp may touch the long edges only outside x 31.2–57.9; the slot round the plate leaves the block between x 39.8 and 49.3.

Cutters: T1 does almost all of it. From the front, T1 leaves only 0.35 mm² at the green moon's horn tip, and T8 takes that. From the back, T1 leaves 275 mm³ over 185 mm² in cavity corners and slots; T15, T10, T8 and T4 take most of it. After the best library cutter at each point, 19.3 mm³ over 25.7 mm² still stands, in 20 small pieces on the back; they are named by location in the doc, and some may be mesh facets. The six Ø2.9 holes that are 16.0 and 13.8 long cannot be cut from one side: no cutter under 2.9 has more than 12 mm of flute. The deepest cuts are 15.64 from the front and 16.5 from the back (the back clears the eye's opening to that height). Both are within the collet limit of 18, but over T1's 12 mm flute in three places, which needs checking in simulation.

Freeing: setup 1 clears everything below z 13.5 round the part. In setup 2 the last operation is the slot round the plate and the frame's sides, down to 13.2, with no tabs. The part ends up on tape on its 21.72 cm² back. The opening's plug is pocketed, never cut round, so no disc comes loose.

Fragile places, worst first:
- The plate's rim under the star's two lower arms is 0.60 mm at its thinnest, under 1.0 mm over 6.6 mm of its length, 3.57 tall, and short grain. The README does not mention it.
- The opening's rim is 0.12 thick (median); 0.5 mm in from the rim it is 0.72 at least.
- The rim screws' counterbores leave 1.1 mm of wood outside and 1.28 inside.
- The shoulder counterbores leave a feathered lip of 0.2–1.2 mm.
- The rebate's inner step is only 0.2–1.0 thick at x 34.5–44.1, y +33.3 to +34.5.
- Several walls inside the cavities are under 1.5 mm.
- The ring is 8.0–8.7 wide, not 7.5, and short grain at its bottom.

Time: about 1 h 50 min of cutting (roughly an hour for the back, 45 min for the front), estimated from the T1 hardwood adaptive preset's 4.53 cm³/min taken at half.

## Numbers

| what | value |
|---|---|
| part size / volume | 104.26 x 84.11 x 19.5, 60.56 cm3 |
| margin across in 89.9 oak | 2.9 a side |
| stock to face off in all (20.0-20.3 block) | 0.5-0.8 (back 0.2-0.5 to 19.8 above bed, front 0.3) |
| deepest cut on the part, front / back | 15.64 at (-32.5,-8.9) / 16.16 at (20.7,-5.8); opening cleared from back to 16.5; collet limit 18 |
| flat contact for setup 2: back z0 / front z19.5 | 21.72 cm2 / 17.83 cm2 |
| removal back / front (incl 5 mm band) | 66.5 / 43.1 cm3 |
| T1 leftover back / front | 275 mm3 over 185 mm2 / 3.8 mm3 over 1.4 mm2 |
| left after best library cutter (back only) | 19.3 mm3 over 25.7 mm2 in 20 pieces |
| plate rim under star's lower arms | 0.60 min; <1.0 over 6.6 mm; <1.5 over 10.7 mm |
| opening rim thickness median / at 0.5 mm in | 0.12 / median 1.35, least 0.72 |
| rim counterbore walls outside / inside | 1.1 / 1.28 |
| ring radial width | 8.0-8.7 |
| pocket floors (star, green, white) | 3.98, 8.17, 3.97 least |
| near-edge spans (block coords = part x) | gap<5 at x 31.2-57.9; T1 slot leaves block x 39.8-49.3 |
| screw holes | Ø2.9, lengths 16.0/13.8/5.8; counterbores Ø5.16 |
| rough cutting time (estimate) | about 1 h 50 min (back about 60, front about 45) |
| flip error (estimate) | 0.1-0.3 mm |

## For the main session

Nothing needs Fusion yet. In the shared docs:
1. README.md, "The eye's front: one wooden piece", "What wants care when it is cut":
   - Add a bullet for the plate's rim under the star's lower arms: 0.60 mm at (23.5, ±11.9), under 1.0 over 6.6 mm of its length, short grain.
   - Correct "The ring is about 7.5 mm wide" to 8.0–8.7.
   - Link docs/front-milling.md as the milling plan.
   - Change "The deepest cut is 15.2 mm from the front and 16.2 mm from the back" to 15.64 and 16.16.
2. docs/handoff.md, "Pick up here", under "Still to settle with Kai", add:
   - the 0.60 plate rim;
   - Ø2.9 holes cannot be cut from one side (suggest Ø3.2);
   - stock: needs a second piece of 89.9 × 20.2 oak at least 120 long, and only 0.5–0.8 mm to face off.
   Point to docs/front-milling.md.
3. docs/backlog.md: add a row "Mill the eye's front", status "plan written, no CAM", with the eight suggestions from section 8 of the doc.
4. If Kai agrees, in order of value:
   - raise the star about 1.5 mm with the crest_layout.py dials, then recheck the moons and top screws;
   - change the M2.5 hole diameter in the 'screws' frontplate step to 3.2;
   - tell the agent enlarging the opening that 0.5 mm all round is needed, not 0.3 (0.3 leaves 0.40 minimum);
   - tell the corner-relief agent: R ≥ 1.0 where the floor is deeper than 9.5 from the back (T15), and also look at the 0.4–0.6 slots at (42.2, ±5.8), the 1.8–2.0 mm slots 11.8 deep at y 24–34, and the cavity walls under 1.5.
5. After any of those changes, re-export the mesh and rerun:
   `~/.local/share/crown-gaze-venv/bin/python -I hardware/cad/master/tools/front_depths.py` (about 50 s). It rewrites both PNGs. The doc's tables must then be updated by hand.

## Open

- Whether Kai has a second piece of the 89.9 × 20.2 oak at least 120 long. The pendant's blank uses up the one block.
- Whether the block's faces are flat to 0.2 mm. There is only 0.5–0.8 mm to face off in all.
- Not done: no CAM, no Fusion stock simulation, no test cut. The time (about 1 h 50 min) and the 0.1–0.3 mm flip error are estimates.
- The plate's rim under the star (0.60 mm, short grain) needs a design decision: move the star or the plate's edge.
- Screw holes: Kai to choose Ø3.2, cut from the back in one go, or Ø2.9 as drawn, cut half from each side with T15.
- The pieces no cutter reaches on the back may partly be mesh facets. Check them on the STEP before redrawing anything.
- The collet nut's diameter is not in the library. The pendant's 2 mm rule was used.
- The corner reliefs and the bigger opening another agent is designing are not in this mesh. The doc says where they would change the plan.
- The ISO 273 (M2.5 coarse clearance 3.1) and ISO 4762 (head Ø4.5) figures are from the standards, not checked here.

## Files

- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/docs/front-milling.md`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/tools/front_depths.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/front-depth-front.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/front-depth-back.png`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/front-milling/front_depths.json`
