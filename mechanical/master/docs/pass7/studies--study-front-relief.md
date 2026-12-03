# study:front-relief

Agent report, copied as it was returned (studies). Not edited.

## Summary

All five steps (A to E) are done, offline. I can only fully fix one of the two problems. The 1/8 in cutter alone now clears every servo after 16 reliefs. Those 16 cover every servo-cavity conflict. The pivot troughs can't be fixed with reliefs and need the T14 ball. The opening fix is proposed, at 0.70 mm.

A. The screws, checked on the wooden front's own mesh (it has the six new holes and counterbores).
- All six pass the README rule, reading "2.25 round the hole" as within r 2.25 of the axis, as last pass and the eye project's c2_screws.py did.
- The two top corners pass only once the cover is redrawn. Against v63's cover as it is, they fail: its old pilots at (59, ±32) break the ring at r 1.99.
- Front margins are thin at the shoulders and rim: solid only to r 2.59 at the shoulders and 2.44 to 2.59 at the rim. If the rule means 2.25 past the hole's edge (r 3.7), those four fail.
- The rim counterbores sit 1.07 mm from the ring's outside. The nearest counterbore to a pocket is 2.01, against the 1.5 rule.

B. What a cutter from the back leaves. Measured on a 0.05 mm grid in 0.05 mm slices, as 3D distance to each part. Clearance 0.3 for servos and 0.4 for moving parts, in the one pose the mesh has.
- Last pass's "corners" are mostly something else. Each lid and pitch servo has a 0.95 mm plate standing up to z 8.1. It sits in a slot that is a chain of 2.2 mm holes with waists about 1.6 wide.
  - A 1/8 in cutter can't enter those slots: up to 4.35 mm² of conflict per 0.05 slice, touching the plate.
  - The 1.8 corn bit still touches them, up to 0.55 mm² per slice.
  - The 1.5 corn bit clears every servo, but its 8.5 mm flute is shorter than the yaw-servo corners, which go to z 11.0.
- Also leftover with the 1/8 in:
  - the four yaw-servo pocket corners;
  - the yaw servo's wire block;
  - four lid-servo corners and one lid-servo fin;
  - the pivot troughs.
- As drawn, the wood stands 0.20 from the gimbal ring, 0.40 from each servo and each socket, and 0.45 and 0.50 from the lower and upper lid.

The pivot troughs (gimbal journal at x -28.5, lid hubs at x about ±26.6) are horizontal half-rounds. No flat cutter can make them, and a relief would remove the bearing. I left them unrelieved. Finished with T14 they still leave:
- 0.15 to the gimbal journal (as drawn 0.20; its end gap to the wall is 0.12);
- 0.25 to the upper lid (as drawn 0.50);
- 0.30 to the lower lid (as drawn 0.45).

C. Reliefs: 16, all on servo cavities, all cut with T1 (12 mm flute).
- 10 circles of r 1.7 and 6 short slots of r 1.7, each from z 0 up to its cavity's roof: 4.53, 8.43, 8.65 or 11.03.
- Each is the shape that removes least wood while covering the leftover, and it passes the brief's rules. I added one rule of my own: at least 0.8 mm of wall to a neighbouring cavity. A first version had thinned a wall to 0.15.
- Total removed: 134.8 mm³.

D. The opening. The back is the lid sphere (r about 26.9), and it meets the face at a true knife edge.
- Thinnest wood all round the rim, by distance from the edge: 1.00 at 0.6 to 0.7 mm in, 1.19 at 0.7 to 0.8 mm in, 1.52 at 0.9 to 1.0 mm in. The worst spots are always at 31° and 328°.
- Proposed: offset the opening outward 0.70 mm through the full thickness. The new edge is at least 1.23, median 2.1.
- Why 1.2: oak is ring-porous, and sanding will take about 0.2, so it should finish near 1.0 at the two worst spots. That is a judgement, not a test.
- Effect seen from the front: the opening grows from 1845 to 1955 mm². The band neither lid nor eyeball covers goes from 200 to 257 mm²; its median width goes from 1.11 to 1.74 and its widest from 4.02 to 4.61.
- It removes 115.4 mm³.
- It cuts the wood between the opening and each rim counterbore from 1.99 to 1.27.

E. Self-check, re-running B on the changed model.
- The only conflicts left with the 1/8 in alone are the three pivot-trough clusters.
- Nearest leftover to each servo is now 0.35 to 0.39; all four were touching before.
- Every column is still one run of wood, and no relief empties a column.
- Thinnest wall next to a relief: 0.89.

## Numbers

| what | value |
|---|---|
| Reliefs | 16 (10 circles r 1.7, 6 slots r 1.7), all servo cavities, T1, deepest 11.03 from the back |
| Wood removed by reliefs | 134.8 mm3 |
| Opening offset / thinnest new edge | 0.70 mm / 1.23 mm (was a knife edge) |
| Wood removed by opening | 115.4 mm3 |
| Nearest 1/8 in leftover to servos after | 0.35-0.39 mm (all 0.00 before; target 0.3) |
| Pivot troughs with T14: gimbal / upper lid / lower lid | 0.15 / 0.25 / 0.30 mm (as drawn 0.20 / 0.50 / 0.45) |
| Thinnest wall beside a relief | 0.89 mm |
| Opening to rim counterbore | 1.99 -> 1.27 mm |
| Screws: front solid to r (top/shoulder/rim) | 3.72-3.73 / 2.59 / 2.44-2.59 |
| Uncovered area seen from front | 200 -> 257 mm2 |

## For the main session

In Fusion, on eye_front (PROPOSAL), after the five frontplate steps:

1. Read front_relief.json. For each entry in "reliefs", make a cut from z0 = 0 (the split face) up to z1, in the eye's native frame.
   - An entry with "r" is a circle at (x, y).
   - An entry with "slot" is a slot of radius r between "from" and "to". The same outline is also given as "loop".
   - All 16 are cuts, which keeps the front one body of one lump.
2. Cut the opening.
   - "opening.loop" has 394 (x, y) points, at most 0.40 apart. Cut it from z 0 to 19.5.
   - Take a spline through every 2nd point, as the pockets step does.
   - This only removes wood, offsetting the existing opening outward by 0.70.
3. Check the result: one body, one lump. The volume should fall by about 0.25 cm³ (134.8 + 115.4 mm³), from 60.4 cm³ (README figure) to about 60.15.
4. If this goes into fusion_master.py, add a frontplate step that reads front_relief.json, the way crest_layout.json is read. The step's code needs a one-line pointer to docs/front-relief.md.

Suggested doc edits (I did not touch these files):
- README, "What wants care when it is cut":
  - Replace the servo-corners bullet. Last pass's 34 mm² is mostly the three servos' top-plate slots, which are chains of 2.2 mm holes that no 1/8 in or 1.8 mm cutter can enter. 16 reliefs (front_relief.json, docs/front-relief.md) let the 1/8 in alone clear every servo, to 0.35 mm or more. The pivot troughs are finished with T14 and are not relieved.
  - Replace the knife-edge bullet with the 0.70 offset and the 1.23 mm edge, plus what it does to the gap seen from the front and to the rim counterbore (1.27 mm).
- README, "The screws": add that screw_map.py now checks the wooden front itself and all six pass, provided the cover loses v63's four pilots. Note the small front margins: r 2.44 to 2.59 at the rim and shoulders.
- docs/handoff.md, "Still to settle with Kai": replace the two bullets about servo corners and the knife edge with the three open items listed under "open".
- docs/backlog.md: add the trough end walls as a question for the eye session.

## Open

- Kai's call: whether to offset the opening 0.70 mm. That gives an edge of at least 1.23 mm, and the band seen from the front widens: median 1.11 to 1.74 mm, widest 4.02 to 4.61 mm. 0.9 mm would give 1.5 mm everywhere. The 1.2 mm target is a judgement for oak; a test cut in an offcut would settle it.
- Kai's or the eye session's call: the pivot troughs are not relieved. Finished with T14 they leave 0.15 mm to the gimbal journal (as drawn 0.20, with a 0.12 mm end gap), 0.25 to the upper lid and 0.30 to the lower lid. Moving the end walls out about 0.3 mm would change the eye project's bearing.
- The screws pass only against a redrawn cover without v63's four pilots. Against v63's cover the top corners fail, at r 1.99. The filled-pilot check approximates a cover that does not exist yet.
- If 'solid 2.25 round the hole' means 2.25 past the hole's edge rather than from the axis, the shoulder and rim screws fail: the front is solid only to r 2.44 to 2.59 there.
- Not checked: moving parts in other poses. Only one pose is in the mesh; links, sockets and lids sweep cavities whose corners could matter in other poses. All reliefs are on fixed servos.
- I treated the horn sockets as moving (clearance 0.4) against the brief's 'sockets do not move', because the eye's HANDOFF has them turning on their horns. Nothing came nearer than 0.55 mm to a socket, so this changes no result.
- I added a rule the brief did not have: 0.8 mm minimum wall from a relief to a neighbouring cavity. It is a judgement.
- Nothing was run in Fusion; the reliefs and opening exist only in front_relief.json and the raster model.

## Files

- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/tools/shell_columns.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/tools/screw_map.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/tools/front_relief.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/ref/eye_v63_columns.npz`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/front_relief.json`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/front-relief.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/screw-map.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/docs/front-relief.md`
