# design:eye-pivot

Agent report, copied as it was returned (dictated-list). Not edited.

## Summary

I measured which parts form each pivot in v63 and designed the change, but it is not built in Fusion. Arcs were measured on the v63 meshes with rays every 0.5 degrees at 5 to 8 stations per bore.

Three surfaces on the pitch axis touch the machined front, and all three are split:
- **Left pitch stub journal** (x -28.6..-26.8, r 2.4): front 180 degrees, cover 180.
- **M3 pitch axle thread in the brow nose** (x -32.3..-28.6, r 1.3): front 142 degrees, cover 218 on average. The cover's register lip gives it 280 degrees over x -32.3..-31.0; inboard it is 180/180. The head seat ends at x -32.3, so the thread starts there, not at -32.5.
- **M3 head seat at the brow tip** (r 3.05): front 140.5 degrees, cover 218.5.

The rest are already printed:
- **Right pitch boss bearing** (x 36.3..37.6, r 4.75): front 0, cover only 76 degrees, because the yaw dogboxes cut the rest away. That is the eye project's own open item; I left it.
- **Yaw cones, lid ears on the stubs, lid sleeve, M2 link pivots, socket pins and servo shafts:** printed on printed, or inside the servo. The nearest shell vertex is 2.8 to 8.9 mm from each pivot's axis.

Design: a printed block for the M3, a relief over the journal, and no screwed cap.
- **No screwed cap.** A cap's M2 cap screws need about 6.2 mm of x beside the bore. With 1.5 mm walls, the wood between the brow outline (r 33.7) and the lid cavity (r 26.9) leaves only 3.8 mm.
- **The block (pivot_cap_nose)** is cover material rising through the joint. Main box x -33.45..-28.8, |y| <= 4.05, z 0..4.2, with a neck |y| <= 2.5 on to x -28.6. It carries the M3's core, clearance and head-seat holes. The M3 then threads 3.7 mm into PC all round, and its head seats wholly on PC.
- **The journal** keeps the cover's lower half (180 degrees). The wood's upper half becomes a flat relief, |y| <= 2.8, to z 4.5. That leaves 0.6 mm to the stub at the sides and 2.3 mm over it. The stub is then held toward the face only by its M3 core.
- **The wood pockets** are cut from the split face: one open through the brow tip, one running on into the lid-ear trough that v63 already has.

Checks, from the run:
- **Block against the bodies:** gimbal ring 0.115 mm (the stub end, the same gap as v63), its snap-off fins 0.5, upper lid 2.2, lower lid 2.1. The only overlap is the cover's register lip, which the block joins.
- **Block on the cover:** 100% of its footprint sits on solid cover.
- **Block to pocket:** 0.3 mm at the sides, top and inboard end.
- **Wood over the pocket roof:** 1.8 mm at the tip, rising to 2.7.
- **Side walls:** 2.0 mm at x -33.0, then thicker. They reach zero only at the open end's corner at the tip, which is about 83 degrees, not a knife edge.
- **Inboard end wall** to the lid-ear trough: 1.55 mm.
- **Wood columns:** none with more than one run in the pocket footprints.
- **FRONT_SCREWS:** unaffected; the nearest counterbore is 18.2 mm away.

I did not run a sweep. Near the block, the gimbal ring and lids turn only about x, so their x extent does not change with pose. They stop at x -28.48, -26.4 and -26.5, and the eyeball and yaw member stay within r 20.15 of the centre.

## For the main session

1. Read /Users/kai/Documents/SideProjects/Gizmo/mechanical/master/eye_pivot.json. It is in the eye's native frame, and its solids are applied in order.
2. Build caps[0] ("pivot_cap_nose") as its own body in the eye's native frame, coloured as printed:
   - add box [-33.45, -28.8, -4.05, 4.05, 0, 4.2]
   - add box [-28.8, -28.6, -2.5, 2.5, 0, 4.2]
   - cut x-axis cylinder r 1.3 from x -34.5 to -28.59
   - cut x-axis cylinder r 1.6 from x -34.5 to -32.5
   - cut x-axis cylinder r 3.05 from x -34.5 to -32.3
   It stands in for material that belongs in the linked back cover, so it has no screws.
3. Cut both front_pockets boxes from "eye_front (PROPOSAL)":
   - [-35.0, -28.5, -4.35, 4.35, -1.0, 4.5]
   - [-28.5, -26.5, -2.8, 2.8, -1.0, 4.5]
   These replace the wood's upper half-bore over the stub journal.
4. Check these two boxes against the corner reliefs the other agent is putting in the same cavities.
5. Run stage('check'). Expect pivot_cap_nose to touch the linked cover's register lip (z 0..1.0) under its footprint, and nothing else; the stub end is 0.115 mm away, as in v63.
6. Optionally:
   - add a README row for pivot_cap_nose
   - in docs/handoff.md and README.md, replace the "ring the eye pivots in is wood, against his 'completely printed'" notes with a pointer to docs/eye-pivot.md
   - update backlog.md row 21, which still reads "superseded"
7. FRONT_SCREWS needs no change.

## Open

- The left stub journal becomes a 180 degree printed cradle, and the stub is held toward the face only by its M3 core. Kai should confirm that losing the journal's upper half is acceptable now that the M3 carries the stub.
- Assembly is changed but not checked: a face-down front no longer cradles the left stub, so the core rests on the eyeball and lids until the cover goes on. The eye project's assembly, sweep and gaze tools and its columns.py were not run; only the one pose in the meshes was checked.
- The json's block is a plain box stopping at x -33.45, so on the master's copy there is a 0.25 mm step at the brow tip at y 0. The eye project should trim the block to the outline r 33.7.
- The brow tip's end face will show printed cover up to z 4.2 across 8.1 mm, under 1.8 mm of oak. That is a look for Kai to accept.
- Not checked: the M3's pull-out strength in PC, and printing the block's horizontal hole as a teardrop capped at z 3.5.
- In the eye project's own aluminium frame, the stone-holder thread at (-30.25, 0) reaches down to z 3.45 and would break into the pocket. Drop it there; the master already fills all twelve.
- The right pitch bearing is cover-only on a 76 degree arc. It is printed already and left alone, but it is still the eye project's open collar decision (COMPACT_LAYOUT_STUDY sections 22 and 23).
- I did not edit backlog.md, handoff.md or README.md; they were not my files.

## Files

- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/tools/eye_pivot.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/eye_pivot.json`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/eye-pivot.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/docs/eye-pivot.md`
