# Wing oak parts on the Z1 (2026-12-09)

Kai's oak parts for both wings: the block, the cap, the servo cap and the fin panel. The geometry is final (the wing
session, 2026-12-09 18:2x: "All four oak parts are final"). The parts are read straight from
`hardware/cad/wings/step/{block,cap,cap_servo,fin_panel}.step` and the left copies in `step/left/*_L.step`, fresh on
every build. Built on block1's pipeline, the way `../eye_back/` builds the eye back.

**Stock is provisional.** Every blank is the smallest that fits until Kai measures his. Rebuild with `--stock` before
cutting (see Rebuild).

## The jobs

Each job is one blank holding both wings' copies of one part. They sit one behind the other along Y, the right wing's in
front, and each part's long side runs along Y (Kai: "The y-axis is the long axis now").

| Job | Blank (X × Y × T) | Setups | Tools (loads) | Time |
|---|---|---|---|---|
| `blocks` | 46 × 140 × 21.5 | top, then turned like a page | top T20, T3, T2, T20 (4); bottom T20, T3, T20 (3) | 20 + 39 min |
| `caps` | 46 × 135 × 8 | top, then turned | top T20, T3 (2); bottom T20, T9, T20 (3) | 4 + 7 min |
| `servo_caps` | 35 × 91 × 20 | top, then turned | top T20, T2, T20 (3); bottom T20 (1) | 13 + 11 min |
| `fins` | 27 × 64 × 4.5 | one | T20, T3, T20 (3) | 3 min |

The times are the estimator's; the Carvera's own figure runs longer. Each job has `nc/<job>/<job>_TOP.cnc`, and for the
two-sided parts `<job>_BOTTOM_page.cnc`. There is a picture of each blank, `<job>_sheet.png`, and the check,
`nc/<job>/<job>_check.json`, with a picture of the simulated result, `<job>_sim.png`.

- **Zero:** XY0 at the blank's front-left corner, Z0 on its raw top. For the bottom side, XY0 is at the front-left as it
  now sits, and Z0 on the top as it now sits (the faced first side is on the tape).
- **Holding:** X-Fasten tape under the whole blank on a flat sacrificial board, plus clamps. There are no tabs: the
  outline, cut last, frees the parts onto the tape (memory, 2026-12-09). The facing runs 3.7 past the sides and 5.6
  past the ends at its depth, so clamps within 6 mm of the blank must stand 1 mm below the faced top. Each program's
  header gives the number.
- **Turning over:** like a page, so X goes to W − X and the front stays at the front. Measure the blank after the first
  side's facing: the bottom program is built for T − 0.5. Say if it is off by more than 0.2.

## How each part is cut

- **Order, each side:**
  1. face 0.5;
  2. T20 helix bores;
  3. inside every part;
  4. openings;
  5. hollows that open through the outline (below);
  6. floors at their exact height;
  7. inner edges;
  8. a rest pass for any island still standing on a floor;
  9. then the small tools: T3, T2, T9;
  10. **the outline last**.

  Tool loads are gathered per side: T20, the small bits, T20.
- **Outlines (compression bit, T20):**
  - **Thick parts** (the block, 20 thick, and the servo cap, 18.4): half from each face. The top cuts to 1 mm past the
    middle, and the bottom meets it 1 mm past the middle from its side: the seam is in the middle, and each side is well
    past the ~3 mm up-cut zone. The bottom's last 2 mm go in 1 mm steps over all the parts: small steps only at cut-out.
  - **The thin cap** (7) is cut right through from its second side, in one compression cut, the first level 6 deep.
  - **The fin panel** (4) is cut right through from its only side.
- **Holes:**
  - **M3 clearance (3.4):** T20 on a helix. The block's four run only through its 6 mm plate, so the top bores them
    whole, 0.5 into the waste under the plate. The fin panel's go right through from the top.
  - **M3 × 30 nut pockets' bolt holes in the cap:** T20 from the bottom, 5.5 deep.
- **Countersinks (T3, 90°):** circles stepped down from the face, eye_back's `countersinks`. The block has two on its
  top face and two on the plate's underside, from the bottom side, after that face is cleared. The fin panel has two.
- **The cap's 1.0 top chamfer (T3):** once round each outline on the top side, the tip 0.95 below the face. The other
  half of the V is in the waste that the outline takes later.
- **Nut pockets (T9, the cap):** hex AF 5.9 with R1.0 corners, round the bored bolt hole, 2.4 deep, 0.4 a lap at F400
  (the corn bit at half its preset, skill 2026-12-09). **Waiting on Kai:** T20 can't make R1.0 corners. The alternative
  is the wing session widening the pockets to about AF 6.1 for T20.
- **M2 pilots (1.6):** T2 centre marks, 1.5 deep. Drill them by hand (no corn bit; Kai, 2026-12-09):
  - the block, 6 deep from the top;
  - the servo cap, 8.9 and 9.5 deep from the top.

## Three things block1's passes miss, fixed here (`oak_nc.py`)

- **Hollows that open through the outline:**
  - **Where it showed:** the servo cap's lead slot through its end wall, and the block's back under its plate.
  - **Why:** block1's inside pass counts a loop that runs out past the outline as outside the part and drops it, and its
    outline pass works only 1 mm in. So the slot was never cut, and the block kept a 0.7 strip along its edge with its
    foot walls unfinished.
  - **Fix:** `open_slots` clears each such hollow by offsets in from its walls, 0.03 off them. Its open edge is carried
    3.2 out into the waste, which stays inside the outline's own slot band. The part stays held where the hollow doesn't
    reach the outline (the block's foot) until the outline last.
- **Hole plugs standing past a face:**
  - **Where it showed:** the carving model's plugs stood 0.02 past the plate's underside.
  - **Why:** the exact floor pass steered round them, leaving a ring of wood round each hole, which T3 then rubbed.
  - **Fix:** the plugs now sit 0.005 inside the part's faces (`oak_prep.py`).
- **Small passes dropped as air:**
  - **Where it showed:** a 0.3 mm³ island on the servo cap's bottom.
  - **Why:** block1's `drop_air` drops any pass under 0.5 mm³, so the floor pass that took that island was dropped.
  - **Fix:** the oak programs use 0.05 mm³ (`AIR_MIN`).

## Checks (`oak_check.py`; run on every build)

The two programs are simulated in order against the parts as designed, holes and all. All four jobs pass with nothing
flagged:
- **Overcut:** none, from either side.
- **Outline:** cut right through all round, 100%, with no bridges.
- **Inside the parts:** no hole through any part that isn't designed, and every opening cut through.
- **Wood left on any face:** at most 0.1 mm² specks, the grid's resolution.
- **Bits:** no rapid into wood, no T3 shank rub, and the collet nut never near the wood.
- **Zero off by ±0.5 in X and Y, and −0.5 in Z:** no rapid into wood and no T3 rub.
- **Load:** every program goes through block1's `feed_by_load.py`, so wood per spindle turn stays under 0.8 mm³.

## Rebuild

```bash
cd hardware/cnc/wing_oak
~/.local/share/crown-cad/bin/python -I oak_prep.py blocks --stock 46 140 21.5    # X across, Y long, thickness as measured
~/.local/share/crown-cad/bin/python -I oak_nc.py blocks
~/.local/share/crown-cad/bin/python -I oak_check.py blocks                        # exits 1 on any problem
~/.local/share/crown-cad/bin/python -I oak_sheet.py blocks
```

The same for `caps`, `servo_caps` and `fins`. The prep refuses a blank that's too small, and stops if a part's holes,
countersinks or pockets don't match what it expects (`EXPECT`), so a changed design can't be half cut.

## Open

- Kai's stock sizes for each job.
- T9 or widened pockets for the cap's nuts.
- The blocks' back side is the long one (39 min). Most of it is the 1000 mm² pocket under each plate, 14 deep.
