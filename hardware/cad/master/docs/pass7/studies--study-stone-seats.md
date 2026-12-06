# study:stone-seats

Agent report, copied as it was returned (studies). Not edited.

## Summary

The four verified seats are now data the master can build from. software/utilities/stone_seats.py runs the eye project's own stones.traced(), angular() and carriage() (read only; matplotlib from the gaze venv). For yellow it applies squeeze() and WIDTH = 19.35, lifted out of test_plate/yellow_carriage.py with ast so that file's STL write is not triggered. It then reads the rings back off carriage()'s mesh. Those rings match the printed STLs (c2/stones/carriage_{green,gray,pink}.stl and test_plate/stl/carriage_yellow_v2.stl) to under 0.0001 mm. The fits agree with the existing docs: green +0.71, gray +0.73, pink +0.70, yellow +0.73 on the squeezed trace (+0.43 on the trace as photographed).

Purple is tum_pink. The v12 plate held carriages for green, gray, yellow and pink. Kai named purple, grey, green, yellow and the white moon, so purple can only be pink. Its photo, 1.webp, shows a pale lilac stone. No file calls it purple, so this rests on elimination plus the photo.

What carriage() builds:
- **Stone:** the trace closed with a 2.0 disc, then its star-shaped hull on 240 rays.
- **Seat:** the stone moved out 0.8 along each point's bisector.
- **Wall:** 1.6.
- **Floor:** 2.0, with an LED aperture that is the seat shrunk by 3.0.
- **Collar:** 1.0 over the floor between the prongs.
- **Prongs:** four, at 45/135/225/315 deg, 18 deg half-wide with a cos² rise. The top is 0.75 of the stone's thickness over the floor: 8.25 / 10.50 / 8.25 / 10.20 for green / gray / yellow / pink. The inner face leans in 1.3 at the top.

Seats are green 20.96x27.84, gray 18.78x22.98, yellow 21.61x26.51 (equal to the master's current STONES yellow), pink 20.20x26.79.

Turned from as photographed, anticlockwise from the front, pure rotations (determinant +1): green +80.65, gray +158.50, yellow +175.00, pink -173.96. Each is centred on the stone's box centre, as carriage() does. The area centroid is within 0.6 of the light tube's axis.

Interface checks, all pass:
- The Ø12 light tube is inside the stone's outline by 2.21 to 3.26.
- Pilots at (0, ±8) are inside the seat on all four. Each has 1.2 of floor to the tube and sits 1.0 inside the spigot.
- Prongs clear the pilots in plan by 3.93 to 5.50.
- Overhang past the Ø28 ring: green up to 2.35, pink 1.04, yellow 0.88. Gray's cup sits wholly inside the ring, which shows up to 3.16 past it.

The carriage's LED aperture cannot come across: the pilots fall inside it. So the floor stays the master's (2.5 thick, solid apart from the Ø12 tube), which leaves the stone a ledge of 3.01 to 4.06, at least the carriage's 3.0.

Two things are not a plain copy:
- **Outer wall:** offset() makes the outer loop cross itself in small swallowtails. They are cut out to the printed envelope; no cut point lies outside it.
- **Prongs:** given as stacked slabs at most 1.0 tall (8 per prong for green and yellow, 10 for gray and pink), cut at each slab's mid-height. Volume is within 0.2% of 0.1 mm slabs. Slab loops have 116 to 240 points, below the 200 asked for, to keep the 0.05 spacing.

## Numbers

| what | value |
|---|---|
| turned_deg green / gray / yellow / pink (from as photographed, CCW from the front) | +80.65 / +158.50 / +175.00 / -173.96 |
| seat box green / gray / yellow / pink | 20.96x27.84 / 18.78x22.98 / 21.61x26.51 / 20.20x26.79 |
| outer box green / gray / yellow / pink | 24.18x31.06 / 21.99x26.20 / 24.81x29.72 / 23.41x30.00 |
| prong top over the seat floor green / gray / yellow / pink | 8.25 / 10.50 / 8.25 / 10.20 |
| seat clearance (all) | 0.80; collar 1.0; wall 1.6; prong lean-in 1.3 |
| best fit of the trace in the seat green / gray / yellow (squeezed) / pink | +0.71 / +0.73 / +0.73 (+0.43 on the trace as photographed) / +0.70 |
| light tube inside the stone's outline by | 3.21 / 2.44 / 3.26 / 2.21 |
| cup past the 28 mm ring, max | 2.35 / none (0.82 inside) / 0.88 / 1.04 |
| prong to pilot clearance in plan | 5.50 / 3.93 / 5.00 / 5.26 |
| floor web between pilot and light tube; pilot inside spigot | 1.20; 1.00 |
| deviation of rebuilt rings from the printed STLs | < 0.0001 mm |
| prong slabs per stone | 32 / 40 / 32 / 40 |

## For the main session

1. **fusion_master.py, stone_bodies(colour, wire):** replace the elliptical cradle with data from stone_seats.json["stones"][colour]. Coordinates are the ring frame's x, y; z runs from the arm's rear face.
   - **Cup:** sketch "outer" on z = ARM_T and extrude to ARM_T + CUP_FLOOR + seat_depth (= ARM_T + 3.5).
   - **Seat:** sketch "seat" and cut from ARM_T + CUP_FLOOR up through the top.
   - **Prongs:** extrude each loop from ARM_T + CUP_FLOOR + z0 to ARM_T + CUP_FLOOR + z1 and join. Group the four loops that share a z0 into one sketch: 8 sketches for green and yellow, 10 for gray and pink. Use a polyline, or a fitted spline through every second point; slab loops can have as few as 116 points.
   - **Keep as now:** the spigot, the Ø12 light tube cut, the two M2 pilots, and the LED cap and wooden cover. Do not touch those.
   - **Reference stone:** extrude "stone" by "thick" (optionally with a taper) in place of the ellipse.
   - Load the JSON from the script's folder: `os.path.join(os.path.dirname(<path of fusion_master.py>), "stone_seats.json")`.
   - Build each stone's cradle in a call of its own if the prong count makes the stage slow. A raise rolls the whole stage back.
2. **fusion_master.py parameters:**
   - STONES now only needs the thickness. a and b are only used by the reference ellipse.
   - CUP_SEAT 3.5 becomes the JSON's seat_depth, 1.0. CUP_WALL 1.6 is already in "outer".
   - Rewrite the "PROVISIONAL: the traced carriages are not printed or tested" comment to point at docs/stone-seats.md.
3. **Rebuild** stage "stones" on its own, then "check". Look at where green's 2.35 mm overhang points on arm_straight_R (or wherever green ends up): against the ray, the end of the engraving and the hub cover.
4. **Docs (mine are written; these are for you to edit):**
   - **handoff.md, "Stone cradles are stand-ins":** the seats are now the verified carriages, via stone_seats.json; the LED cap and wooden cover are still on hold.
   - **backlog.md, "Stones and their caps":** add a row saying the seats are done, and note that purple = pink (tum_pink).
   - **README.md:** a pointer to docs/stone-seats.md wherever the stones are described.
   - **test_plate/README.md and backlog's "Fits: purple" lines:** can add "(purple = the pink carriage)".

## Open

- Purple = pink is settled by elimination plus the photo (1.webp shows a pale lilac stone). No file says it outright. Kai can confirm in one word.
- The turn assumes the photographed face of each stone is its good face. Not checked.
- Where green's cup overhangs the ring (up to 2.35 mm) relative to its arm's ray, engraving and hub cover: not checked. Nothing was built in Fusion.
- Print orientation and support for the cup in the master's form (2.5 floor on a spigot): not checked. The carriages were printed on their ears.
- The master's floor is 2.5 thick where the carriage's was 2.0. This is the master's choice, kept for the pilots; it does not change how the stone sits.
- Prong slab loops have 116 to 240 points, below the 200 asked for, so that no two points fall closer than 0.05 mm. Where an outer swallowtail meets a slab's end, the slab's edge moved by up to 0.10 mm (green).
- Which colour goes on which arm is still the master's guess (ARMS).

## Files

- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/tools/stone_seats.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/stone_seats.json`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/stone-seats.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/docs/stone-seats.md`
