# build:design-A-vectors

Agent report, copied as it was returned (engravings). Not edited.

## Summary

I turned design A into cuttable outlines for the four arms and both hub covers, in `design_A.json`. Every check passes. Nothing under `hardware/cad/master` was touched, nothing was deleted, and the plates are not exported.

**Arms.** The outlines are in the ray's (s, v), the same form `engraving_polygons()` returns, for length 42.5 on the straight arms and 64.5 on the diagonals. The figures come from depthmaps.py itself: same placement, same glyphs. Each outline is traced where the T2 cut meets the surface at 0.45 deep, 0.271 a side.

| arm | outlines (islands) | segments | nearest two outlines | nearest to ray edge | s range |
|---|---|---|---|---|---|
| straight L, cups | 10 (5) | 571 | 0.54 | 0.81 | 9.60–33.41 |
| straight R, swords | 7 (2) | 378 | 0.58 | 0.79 | 9.58–33.36 |
| diagonal L, pentacles | 47 (27) | 1624 | 0.15 | 0.75 | 9.53–54.98 |
| diagonal R, wands | 18 (9) | 1120 | 0.54 | 0.81 | 10.10–55.61 |

- No outline crosses itself, and none had to be trimmed for the edge or the s limits.
- **Islands are unavoidable.** Closed strokes such as rings and pentagrams leave uncut metal inside, so some outlines are holes. The JSON gives a `nesting` count per outline: odd means island. This is the one change build_arm needs beyond swapping the source.
- **Pentacles' solid points shrank from radius 0.32 to 0.26.** They sat 0.09 from the outer ring, under the 0.12 limit; now 0.15.
- **There is no centre line on any arm.** The bead spacing never leaves the 0.8 a line needs; the old description saying "joined by a centre line" was wrong and is corrected.
- **20 tiny slivers were dropped** (0, 6, 6 and 8 per arm, each 0.0024 mm² or less), where two strokes nearly meet. They would otherwise sit closer than 0.12 to the cut around them.

**No figure comes out flipped on one side.** build_arm draws (s, v) at (x, sgn·v), and depthmaps.py draws the maps through the same formula, so each map shows what the CAD will cut. A figure could only differ between sides if it were lopsided about its own axis. Every glyph, rasterised against its own mirror image, differs by 0.0000 mm², and every star's point faces +s, toward the stone.

**Hub covers.** depthmaps.py now replays `hub_cover_body()`'s own solid calls and traces the real face from them, so no numbers are copied:
- box x −19.7 to 3.7, outer edge |y| 55;
- eye side: the nose (r 34.3), then the flank at |y| 34.7;
- one visible counterbore, Ø6.5 at (−13.5, ±43.5);
- front face at native z −5.89, chamfer 1.5 on the top, bottom and outer edges.

The design was scaled down until it fits: crescent radius 4.18 (was 4.6) centred at (−4.03, ±47.27), star radius 2.18 (was 2.4) centred at (−4.03, ±39.82), horns toward the eye. Measured clearances:
- 1.55 from the chamfer's inner edge (rule 1.5);
- 2.26 from the counterbore;
- 2.75 between crescent and star.

The sources disagree on whether the eye-side edge is chamfered: `_hub_chamfer()` and the master README say all round, backlog.md says square. So I kept 3.06 from the eye edge as well, which is clear either way. The outline is offset 0.50 rather than the ball's 0.49, so no slot is under 1.0. An R0.49 disc reaches every point of both outlines to within 0.006 (on a 0.0025 grid).

**Depth maps and sheets** are redone with the cover as it is now. Hub maps now go to 1.5 deep for the chamfer. Design B on the hubs is the same fan at 0.82 scale. A is marked chosen on both sheets, and the plates are labelled as still on the old covers. The README records Kai's "Bold (A)" of 2026-11-27, says the cover plates are still to be redrawn on the new covers, and has all of the above.

**Comparison with the depth maps.** I filled each part's outlines with the cutter's profile on the map's own pixels:

| part | largest difference | where | away from overlaps and slivers |
|---|---|---|---|
| straight L | 0.373 | (s 30.68, v 3.42) | 0.148 |
| straight R | 0.445 | (13.03, 1.53) | 0.213 |
| diagonal L | 0.445 | (52.28, 2.61) | 0.177 |
| diagonal R | 0.450 | (52.86, 0.99) | 0.175 |
| hub R | 0.094 | native (−1.18, 50.98) | 0.094 |
| hub L | 0.102 | native (−2.78, −51.76) | 0.102 |

- **The near-full-depth differences on the arms are all inside figures.** They are where two strokes overlap, so the V-bit leaves a crest below the surface, or on a dropped sliver. An outline cannot carry either, and the square-walled CAD cut removes that metal anyway.
- **Everywhere else the gap is the map's own pixel**, on a V or ball wall: 0.05 sideways on a 15° wall is 0.19 of depth.
- Flat surface and floors agree to 0.000, and the cut edges match within one pixel (0.05 mm) everywhere.

## Numbers

| what | value |
|---|---|
| arm outlines / islands / segments: straight L cups | 10 / 5 / 571 |
| arm outlines / islands / segments: straight R swords | 7 / 2 / 378 |
| arm outlines / islands / segments: diagonal L pentacles | 47 / 27 / 1624 |
| arm outlines / islands / segments: diagonal R wands | 18 / 9 / 1120 |
| nearest two outlines on any arm | 0.149 mm (pentacles dot to outer ring) |
| nearest to ray edge on any arm | 0.746 mm (pentacles) |
| ray length passed to the polys (straight / diagonal) | 42.5 / 64.5 mm |
| T2 half-width at 0.45 deep | 0.271 mm |
| hub crescent R1 / star R | 4.18 / 2.18 mm |
| hub clearances: chamfer inner edge / eye edge / counterbore / between figures | 1.55 / 3.06 / 2.26 / 2.75 mm |
| hub counterbore (visible) | D6.5 at native (-13.5, +-43.5) |
| hub front face native z | -5.89 |
| raster vs depth map, largest difference (arms) | 0.450 mm at diagonal R (s 52.86, v 0.99), crest between overlapping strokes |
| raster vs depth map, largest away from crests and slivers (arms) | 0.213 mm at straight R (s 29.38, v 2.12), a V wall |
| raster vs depth map, largest (hub covers) | 0.102 mm at L (-2.78, -51.76), the ball wall |
| cut footprints, outline vs depth map | match within 0.05 mm (one pixel) on every part |
| fitted-spline ray edge vs analytic edge over the engraved length | 0.010 mm at most |

## For the main session

The data file is `/Users/kai/Documents/SideProjects/Gizmo/mechanical/engravings/design_A.json`. Read it with `json.load(open(os.path.join(HERE, '..', 'engravings', 'design_A.json')))`. Rebuild it with `~/.local/share/crown-cad/bin/python -I graphics/engravings/depthmaps.py`, then `~/.local/share/crown-cad/bin/python -I graphics/engravings/vectors.py`.

**1. build_arm(root, name, kind, side), "engraving - front face only" sketch:**
- `A = data['arms'][name]`, and assert `abs(A['length'] - (s_ring - RING_END)) < 1e-6`.
- Draw each `poly` in `A['polys']` exactly as now: straight lines through `on_ray(s, v)`, closed back to the first point. Record `tok[line.entityToken] = k` for every line of poly k.
- **Do not cut `_all_profiles(sk)`.** Some outlines are islands of uncut metal (`A['nesting'][k]` odd). For each profile in `sk.profiles`, take the loop with `isOuter`, then `k = tok[loop.profileCurves.item(0).sketchEntity.entityToken]`, and add the profile to the cut only if `A['nesting'][k] % 2 == 0`.
- Expect `sk.profiles.count == len(A['polys'])`: 10, 7, 47 and 18 for straight L, straight R, diagonal L, diagonal R.
- Cut `_extrude(comp, coll, A['depth'], cut, start=ARM_T - A['depth'], bodies=[body])`, i.e. 0.45, not ENGRAVE_D 0.3. Update the log line, which still quotes ENGRAVE_W.
- Keep `sgn = -side` as it is: the polys are in (s, v) for both sides.
- `engraving_polygons()` can stay as the fallback.

**2. stage_hubcovers, after `_hub_chamfer` for each side:**
- `H = data['hub_covers']['hub_cover_' + suffix]`.
- Find the front face as `_hub_chamfer` does (planar, normal along `e.f`, largest `dot(pointOnFace, e.f)`) and add a sketch on it.
- For each poly, map every (x, y) through `sk.modelToSketchSpace(P(e.pt(x, y, H['face_z'])))`, with `face_z` −5.89, and draw straight lines.
- All `H['nesting']` are 0, so cut every profile; expect 2. Cut 0.40 (`H['depth']`) into the wood, toward −native z. That is a negative distance or a flipped direction in `_extrude`; check that the body's volume drops.
- The polys keep 1.5 from the chamfer's inner edge, so cutting after the chamfer is safe.

**3. software/utilities/engrave_check.py has to change** before it is used on this pattern:
- loop over the four arm names, not the two kinds;
- read each arm's polys from the JSON;
- not report a containment as an OVERLAP when `parent[j] == i` (or the reverse), or every island will be reported.

vectors.py already runs the same edge, self-crossing and gap checks per arm.

**4. Docs to update:** handoff.md's "Waiting on Kai" item 10 and "Where things are" (engravings: design A chosen, `design_A.json` for arms and hub covers), and README "The engraving", which now has suits, 0.45 deep and islands.

## Open

- Untested in Fusion: whether each outline comes out as exactly one profile (47 on the pentacles arm, islands nested 3 deep), and whether the profile lookup by entityToken works as described.
- Kai to decide: is the eye-side edge of the hub covers chamfered? `_hub_chamfer()` chamfers the whole outer loop and the master README says all round; backlog.md says the eye edge is square. The design keeps 3.06 from it, which is fine either way, but the model and the docs disagree.
- CAM is not addressed. The CAD cut is square-walled. The V and ball walls, the crests where strokes overlap, and the 20 dropped slivers exist only in the depth maps. V-carving the outlines would cut the crests deeper than the maps show, so toolpaths should follow the strokes or the depth maps.
- Two small changes to design A that Kai has not seen: the pentacles' solid points shrank from radius 0.32 to 0.26 to keep 0.15 of metal to the outer ring, and the hub crescent and star are about 9% smaller (radius 4.6 to 4.18, star 2.4 to 2.18) to fit the new face. Both are visible on the regenerated sheet_shaded.png.
- Cover plates are still drawn on the old plates and are not exported, to be redrawn once the other agent's cover changes land.
- Not tried in oak: T14 at 0.40 deep, and the 1.5 chamfer against T3's 1.54 reach. The exported hub `face` outline is cut short by about 0.02 at the corner where the nose meets the bottom edge; it is reference only and is not used for cutting.
- fusion_master.py's engraving parameters (ENGRAVE_D 0.3, ENGRAVE_W 0.35) and engrave_check.py still describe the old pattern until the main session swaps the source.

## Files

- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/engravings/design_A.json`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/engravings/vectors.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/engravings/contours.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/engravings/depthmaps.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/engravings/README.md`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/engravings/design_A_check.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/engravings/sheet.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/engravings/sheet_shaded.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/engravings/hub_cover_R.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/engravings/hub_cover_L.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/engravings/hub_cover_R_fine.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/engravings/hub_cover_L_fine.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/engravings/arm_diagonal_L_pentacles.png`
