# Check of cap-shapes.md (second agent, 2026-11-29)

Re-derived from caps_design.json and the code constants; the full 7-minute regeneration was not re-run.

Confirmed:
- Hub A outline area 704.3 mm2 (shoelace, 130 points), volume 6.108 vs 3.859 cm3, extents x -27.0..7.5, y 30.3..58.0.
- Outline stays outside the nose (min radius 34.28 vs 33.7 + 0.6) and outside the flank (min y 34.70 above x -0.5).
- zf = EYE_RING_Z + HUB_T = -5.89 and the hood-back rule z = 34.36 - y_end reproduces zn_back -20.64 at y 55.
- Band E: plate1 reach past plate end 3.98 / 3.99, crest top z 16.625 = 8.1 over the band top (8.5), crest 4.95 over today's 11.675.
- Files exist, the sheet has lettered, named options, with the two picks marked.

Defects found (see the report that carries this file):
1. Hub A grows 7.3 mm below and 3.8 mm above the saddle's height (box x -28.0..8.5 vs today's -19.7..3.7). The line "at least 25 mm off the forehead" in the doc has no computation behind it in cap_shapes.py.
2. plate2 and plate1_short keep a 0.565 mm2 sliver under 2.5 mm across at the anchor end (today 1.11). The doc says "no tip under 2.5" and "no worse than plate1"; plate1 shows 0.02.
3. Only A and D meet "not stepped" for the hub; D is a rounded rectangle. B and C fail it (5.4 mm) and B also leaves a 0.1 mm feather. So there are not three real options that satisfy the constraints.
4. "Not stepped" is measured only on the outer end's back edge (y > 48). Over the ear the back is still two depths.
5. Engraving margin on A is 1.56 against 1.5 asked (0.06), while the doc says Fusion's R1.9-to-R3 blend may differ by a few tenths.
6. E's clearance to the saddle lobe is 4.5 by one method and 3.3 by the plane estimate; the pick's margin is smaller than the disagreement.
7. E stops the fabric-hood spline kerf 3.5 short of each arch end. The kerf was open at both ends before; whether a spline can still be fitted is judged only.
8. The straight arm's slot has square inside corners; the doc's R1.6 check covers outlines, not the slot.
