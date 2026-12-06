# verify:eye-pivot

Agent report, copied as it was returned (dictated-list). Not edited.

**Verdict: defects found**

## Defects

### major: The pockets are claimed cuttable, but the block pocket's two inside corners cannot be cut on the 3.175 mm cutter without hitting the block. Nothing in the json or the doc names a cutter, a dogbone or a corner radius.

- **Evidence:** front_pockets[0] is a plain box. Its inside corners at (-28.5, +/-4.35), z 0..4.5, sit 0.3 mm in x and in y from the block's square corners at (-28.8, +/-4.05), which is 0.424 mm along the diagonal. A tool of radius R leaves R(sqrt2-1) of wood in a corner. With the master's T1 (3.175 mm, README: 'Inside corners come out at R1.6') that is 0.658, so the wood fouls the block by 0.233 mm and the cover will not seat. With a 2 mm end mill (R1.0) it is 0.414, which clears by only 0.010. With the 1.8 mm corn bit it clears by 0.051. The eye project cuts every split-face pocket as a _dogbox (DOG_R 1.05) for this reason.
- **Fix:** Pick one and write it into the json and the doc: dogbone the two corners (DOG_R 1.05 cylinders at the corners, as _dogbox does); round the block's two outer vertical corners to R >= 1.9; or name the 1.8 mm corn bit or a 2 mm end mill for this pocket and widen the gap there. Then re-run the gap check against the cut shape, not the box.

### minor: Side walls are '2.0 mm at x -33.0, then thicker' (checks.walls_along_face_normal_mm, doc checks table).

- **Evidence:** The wall is measured along +y, which near the tip runs almost parallel to the outline. The real thickness from the pocket face y = 4.35 to the outline r 33.7 at x -33.0 is 33.7 - hypot(33.0, 4.35) = 0.42 mm. It reaches 1.5 mm only at about x -31.9. The wood there is the 82.6 degree wedge the doc does mention, so this is an edge, not a thin wall. But the 1.5 mm rule is not met over x -33.42..-31.9 at z 1.15..4.5, and the numbers in the table say otherwise.
- **Fix:** Report the perpendicular distance to the outline, or say plainly that within about 1.5 mm of the open end the wood is an 83 degree corner and the 1.5 mm rule does not apply there.

### minor: '100% of its footprint is solid cover at z 0.'

- **Evidence:** The code's footprint mask `np.hypot(Y, 0) > PIV_HEAD_R + 0.1` drops the whole band |y| <= 3.15 along the block's full length, so it tested only the two side strips. My full-footprint ray check shows the claim is true anyway (0 failing columns outside the bore circles).
- **Fix:** Mask only the bore circles at each x (r 3.05 for x < -32.3, r 1.6 for x < -32.5, else r 1.3) so the check covers what the doc says it does.

### minor: 'Why not the bearing cap': only 3.8 mm of radial band is available, against the 6.2 mm a screwed cap needs.

- **Evidence:** The 3.8 mm assumes 1.5 mm of wood kept against the inner lid cavity (r 26.9). The brief asks for 1.5 mm only to the outside. If the cap's inner face sits flush with the cavity (lids still 1.0 clear), the band is r 26.9..31.9, which is 5.0 mm: still short of 6.2, and only 5.0 with 0.6 mm walls, so the conclusion probably holds on margin. The stronger reason is not given: an M2 screw threading down into the cover has its head under the wood, so the cap would have to be fitted before the front, which reverses the eye's assembly order (the cover goes on last).
- **Fix:** Restate the band without the inner-cavity margin, and add the assembly-order argument.

### minor: The right pitch boss bearing spans x 36.3..37.95 in the json, but 36.3..37.6 in the doc table.

- **Evidence:** The json's bores[3].at is [36.3, 37.95] (BOSS_BRG). The stations and the doc use 36.3..37.6, where the horn bore starts.
- **Fix:** Use one span in both, and say which.

## What was checked

- Reproduction: ran software/utilities/eye_pivot.py from a clean shell (env -i, gaze venv, -I). It finished in 3.7 s and rewrote eye_pivot.json byte-identical to the saved copy (orig.json in my scratch folder). The PNG matches the doc.
- Bore list against third_eye_compact.py: STUB_BRG (-28.6..-26.8) is a split bore, front teardrop plus cover back half (_c2_frame_cuts, _c2_cover_cuts). _pivot_bolt_cut is on the axis in both halves (core r 1.30 to -28.3, clearance r 1.6 to -32.5, head seat r 3.05 to -32.3). BOSS_BRG is cut in the cover only; the front has RC2 r 11.95 and PH r 6.6 there, which are clearances, not bearings. CPL_BRG, CPL_BRG_R and CPL_BRG_OUT appear only where they are defined, so they are dead. The yaw cones, lid ears and sleeve are inside the core. No bore is missing.
- Arcs, by my own method: I classified points on circles just outside each radius with ray parity, 720 per station, which is different from its nearest-hit rays. Journal: wood 162.5, cover 179.5, open 18 (the front's teardrop cap). Thread x -32.25..-31.25: wood 71.5, cover 269.5. Thread x -30.75..-28.75: 180.5 / 179.5. Head seat: wood 137.5, cover 216.5. Right boss: wood 0, cover 75.5. The 6082 frame gives the same arcs as the wood. All agree with the json within its 0.35 tolerance.
- Clash of pivot_cap_nose: I volume-sampled the cap from the json solids (0.1 mm grid, 136 mm3) and tested each sample against every v63 body by ray parity. Inside the gimbal ring: 0. Inside the fins: 0. Inside the cover: 10160 samples, all at z 0.03..0.93, which is the register lip the block absorbs. Inside the 6082 frame and the Blank: yes, as expected, since the frame is replaced. Nearest surfaces by dense surface sampling: ring 0.137 (agent 0.115; my value is limited by the grid), fins 0.52, upper lid 2.22, lower lid 2.12.
- Moving parts: bounding boxes give a ring x min of -28.48, upper lid -26.40 and lower lid -26.50. All three turn only about x, so the block at x <= -28.6 is clear at every pose. The yaw member and eyeball stay within r 20.15 of the centre. Every other moving body is at x > -3.3.
- Cover under the block: I ran vertical rays over the whole footprint (3826 columns, not only the |y| > 3.15 strips the agent's code checked). Outside the bore circles, 0 columns lack cover just below z 0. The cover is at least 12.9 mm deep there. No screws are proposed, so there is no thread to check.
- Wood columns, voxelised at 0.05 mm with the two pocket boxes removed: 0 columns with more than one run inside the pocket footprints, and no odd columns.
- Wood over the pocket roof (z 4.5): ray runs give a top of z 6.30..6.36 at the tip, so 1.8 mm there, rising to 2.7 at x -28.6. Over the relief it is 2.8..3.0. There is no edge round at the tip.
- The relief opens into the v63 trough: at x -26.85..-26.55 the wood starts at z 5.5 (z 4.94 at |y| 2.7).
- The stone-holder thread at (-30.25, 0): the wood is solid there from z 1.3 to 6.92 (filled). The 6082 frame's hole bottoms at z 3.48 (agent 3.45).
- FRONT_SCREWS in fusion_master.py match the list in its tool. The nearest counterbore (r 2.6) to either pocket box is 18.2 mm, confirmed.
- Assembly: the cover moves +z and the block enters a pocket open at z 0. The neck stays outboard of the stub end (0.1 mm). Under the footprint the cover is solid, so nothing is in the block's path. The M3 goes in along x through the open tip notch after the cover is on and the part is turned face-up, so the stub settles into the cover's half-bore. Alignment is the same as v63 (0.2 radial play). The sag of the left stub into the relief while face-down is bounded by LID_SHELL_CLR 1.0, so the assembly works as the agent says.
