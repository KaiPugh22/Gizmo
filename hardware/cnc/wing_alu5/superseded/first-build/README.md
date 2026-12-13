# Wing parts in 5 mm 6061 (2026-12-11)

These are the programs for the wing parts that were moved to 5 mm aluminium last night:
- both **front caps**;
- both **leaves**;
- both **cassette clamps**.

The spec is the wing CAM brief, sections 4, 5 and 6 and its tool note (`hardware/cad/wings/docs/cam-brief-2026-12-11.md`). Kai's dictated list and how each line was read are in `hardware/cad/master/docs/kai-dictated-2026-12-11.md`.

Every part is read fresh from `hardware/cad/wings/step/` on each build: `cap`, `leaf_alu`, `cassette_clamp` and their `left/*_L` mirrors.

**Nothing here has run on the machine.** Every file was simulated from the posted G-code and checked against the STEP. The simulation is a 0.05 mm height map. The results are in `check_<job>.json`, and `sheet_<job>.png` shows each blank.

```
~/.local/share/crown-cad/bin/python -I alu5_nc.py                          # every job, smallest blanks, 5.00 thick
~/.local/share/crown-cad/bin/python -I alu5_nc.py cap_R --stock W L T      # one job, the blank as measured
```

- `alu5_nc.py`: the jobs, headers, checks and pictures.
- `alu5_lib.py`: the part reader, the operations and the simulator. It reuses block1's travel check and the eye back plate's G writer, as `wing_mount/mount_nc.py` does. It doesn't import `wings.py`.

## The jobs

All jobs use 6061 plate, 5 mm. The long side runs along Y. XY0 is the blank's front-left corner. Clamps go only in the front and back 5 mm.

| Job | Blank, smallest (X × Y) | Files, in order | Tools | Time (estimator) |
|---|---|---|---|---|
| `cap_R` | 46.7 × 83.8 | `1_UNDERSIDE_UP` → turn → `2a` chamfer → `2b` feather (optional) → `2c` outline | T1 / T3, T2, T1 | about 10 + 2 + 2 + 11 min, plus 4 tool changes |
| `cap_L` | 46.7 × 83.8 | the same, mirrored | same | same |
| `leaves` | 57.2 × 67.2 | `A` → try the sleeves → (`A2` only if tight) → `B` | T1, T3 / T1 | about 17 + 13 min, plus 3 tool changes |
| `clamps` | 43.7 × 50.2 | `ONE_FILE` | T1, T3, T1 | about 15 min, plus 3 tool changes |
| `leaves_clamps` | 99.7 × 67.2 | `A` → sleeves → (`A2`) → `B`; all four parts, two facing zones | T1, T3 / T1 | about 31 + 20 min, plus 3 tool changes |

- **The default grouping** is one blank per cap, one for both leaves and one for both clamps. Those are the smallest pieces to find among 5 mm offcuts. If one 100 × 67 piece is to hand, `leaves_clamps` does the leaves and clamps in one setup instead.
- **Time:** the estimator caps every move at 1200 mm/min and Z at 600. The Carvera's own figure runs longer. Each header carries its file's number.

## What Kai measures first

1. **Plate thickness, every job.** The leaf and clamp tops are faced to 3.6 and 3.0 above the bed, so their facing depth is T − 3.6 and T − 3.0. Rebuild with `--stock W L T` if T is more than 0.03 off 5.00.
2. **For the caps: the blank's X width, to 0.02 with calipers**, at the front, middle and back. The turn depends on it (see "The turn"). Rebuild with the middle figure. If the front and back differ by more than 0.1, the edges aren't parallel: square the blank first, or expect up to half that difference as error at the ends.
3. **The blank's Y length**, if it is longer than the default. Extra length only moves the parts to the middle.

## Zero and holding

- **Z0** is the plate's raw top. It survives in the clamp bands, so it can be found again after a stop.
- For the cap's setup 2, Z0 is the top as it then lies (the cap's top face).
- **Holding:** X-Fasten tape under the whole blank on a flat board, plus clamps in the front and back 5 mm. The clamps must stand no taller than 14 over the plate. Every cut stays 3.0 off the clamp bands.
- **Leaves and clamps:** the facing runs about 1.9 past the left and right faces. Nothing may stand there higher than the faced floor.
- **Caps:** every cut stays 2.0 inside the side faces.

## The cap: two setups, and the turn

**Setup 1, the underside up** (the top face on the tape). All with T1:
1. Each square nut pocket (6.5 × 6.5 × 1.9, R 1.65), then its blind 3.4 hole, 2.99 deep from that face as drawn.
2. The lightening pocket, 2.0 deep.

Nothing goes through. Mark the face that is up "U".

**The turn: like a page about the long side.**
- The left and right faces swap; **the front edge stays at the front**.
- Zero again at the front-left corner as it now lies, found the same way as in setup 1. For example, the camera on the same corner type, or the front edge against the same straight reference.
- Setup 2's programs place everything at X = W − X. W is the width the job was built for.

**What decides how well the outline lands on the pockets:**
- **In X:** the error is (true width − built width) plus the two zero-findings.
- **In Y:** the same front edge is the reference in both setups, so only the zero-finding counts.
- **Rotation:** if the blank isn't squared the same way twice, the error grows along its length. Keep the front edge square to X both times.

**What it tolerates:**
- The nearest underside feature to the outline is the lightening pocket's rim, 3.0 from the edge (2.98 in the simulation).
- **Strength:** an error up to 1.0 still leaves a 2.0 rim.
- **Looks:** keep it under about 0.3. The cap's edge then sits within 0.3 of where it should over the block.
- The feather and the chamfer are cut in setup 2 with the outline, so they never move against it. The skin under the feather is 3.0 over the pocket wherever the pocket lands.

**Setup 2, the top up:**
- `2a`: T3 cuts the 1.0 × 45° chamfer round the outline before the outline exists. Ramped laps 0.2 a step take the tip to 1.3, 0.35 outside the outline, then a flat lap. The outer half of the V falls in the channel that 2c cuts.
- `2b`, optional: T2 cuts the feather.
- `2c`: T1 cuts the outline channel, finishes the wall, then the freeing laps.

## Leaves and clamps: one setup, faced

- **The order:**
  - T1 faces;
  - T1 cuts the 4.1 sleeve bore (helix, then a spring pass), the 12.4 window (cleared as a pocket, no slug) and the 3.4 holes (helix);
  - T3 cuts the countersinks;
  - T1 cuts the outlines, last.
- **The leaves' outlines are a separate file (B)** so the sleeve can be tried while every part is still solid with the blank. If a 4 × 0.45 brass sleeve doesn't turn freely, run `A2` on the same zero. It opens each bore to 4.14 (simulated: 4.14, nothing else cut). Then try the sleeve again, then run B. `--bore` rebuilds for any other size.
- **Facing:** rows along Y that start off the blank's open side face, so no row is ever a full slot. Each takes one step from the one before.
  - Speed: the library's T1 aluminium adaptive, F690 at 12000 rpm, with depth × step held at its 1.9 × 0.32.
  - One level up to 2.0 deep: the leaves' 1.4 at 0.434 apart, the clamps' 2.0 at 0.304.
  - In `leaves_clamps` the whole width is faced to the leaves' 1.4. The clamp zone is then faced 0.6 more, from the right face to a wall in the middle of the 2.85 web between the two groups.
- **How a 9 × 24 clamp (or a leaf) stays put until its last cut:**
  - The outline is a 4.4 wide channel, cut 0.5 a lap down to **1.0 above the bed**. The wall is finished while that 1.0 skin still joins the part to the frame all round. Up to then the tape holds nothing but the blank.
  - Then the freeing laps go round all the parts at the finished size, 0.25 a step. The last lap cuts the **last 0.25 of metal and 0.15 into the tape**. A flat lap at that depth follows, cutting only the ramp's wedge.
  - The freeing laps run exactly on the finished wall, so they press on nothing sideways. Each takes a 0.25-deep slot with the 4.4 channel above for its chips.
  - Only when the last lap closes is the part on the tape alone, with its whole underside stuck down: 200 mm² for a clamp, 490 for a leaf.

## Countersinks deeper than T3's cone (the leaf)

T3's cutting cone is only 1.54 long, with a plain 3.175 shank above it. The leaf's countersinks are 6.8 at the face on 3.4 holes, so they are 1.7 deep.

- **The upper part:** circles stepped 0.2 cut the countersink to the drawn cone down to a 1.5 tip.
- **The bottom ring:** one last circle at a 1.7 tip runs 0.10 inside the cone. The shank's corner then stays 0.10 clear of the metal. The simulation measures 0.093 at the 0.05 grid.
- **The cost:** a ring 0.10 thick where the countersink meets the hole (0.107 measured). A screw head sits at most 0.1 proud.
- **The alternative:** cutting the drawn cone exactly needs the shank to touch the cone. A longer chamfer bit would cut it cleanly. `CSK_EPS` sets the margin.

The clamps' countersinks (6.3, 1.45 deep) fit inside the cone and are cut exactly.

## Feeds

| Bit | Work | rpm | Feed | Depth / step | Source |
|---|---|---|---|---|---|
| T1 | facing | 12000 | 690 | one level ≤ 2.0, depth × step = 0.61 | library aluminium adaptive |
| T1 | pockets, channels | 12000 | 500 | 0.5 a level, rows and circles 1.2 apart | the cut blades' outlines (0.5 a lap, F500, full slot) and the mount program |
| T1 | holes, bores | 12000 | 300 | 0.1 a turn, helix | blades, mount (the blades' 4.1 pivot bores, cut) |
| T1 | finishing laps | 10000 | 1200 | 0.15 on the wall, full depth | Kai, "finish fast" |
| T1 | freeing | 12000 | 500 | 0.25 a step | small steps only at cut-out |
| T3 | countersinks, chamfer | 12000 | 600 | 0.2 a step | library aluminium chamfer |
| T2 | feather | 12000 | 500, plunge 200 | 0.2 a level | library aluminium engrave |

The library's slot preset is 0.2 deep. The pockets and channels use 0.5 at F500, because that is what the blades were actually cut at on this machine. Lubricant is brushed on, and the air blast is on (M7); every header says so.

## Readings of the brief (Kai said not to ask)

- **The clamps' "two Ø3.4 peck plunges"** are bored on a helix instead. A plunge with the 3.175 bit makes a 3.2 hole; the STEP's 3.4 needs the orbit. It is the same cut the mount and blades use.
- **The cap's blind holes** go 2.99 deep, as the STEP has them (the brief says 3.0).
- **"Engraving: a separate last pass"** is read as the last carving pass, in its own file (`2b`) that can be skipped. It still comes before the outline (`2c`): an engraving after the outline lets the part push down (Kai, 2026-12-04).
- **The left cap's feather** is the right one mirrored, as the cap is.
- **Pockets are rows plus a wall contour each level,** not adaptive. Every move is at most a 0.5-deep slot at F500.
- **The lightening pocket's drawn corners** are tighter than T1's R 1.59, and there is a 0.6 gap between the island boss and the top wall that T1 can't enter. Together they leave 15 mm² of floor uncut, 30 mm³, 0.08 g per cap. The pocket was meant to lighten the cap, so that is left.

## For the wing session

**The feather crosses the second column's blind hole.**
- A barb passes 0.29 from that hole's axis and is 0.27 deep over it. That leaves **1.74 of skin over the hole**, not 2.0.
- Over the lightening pocket the feather leaves 2.10. The strokes reach 0.90 deep; the json's own "deepest" says 0.95.
- `engraving/cap_front.json` claims "nearest_cut_to_hole_mm 13.794". On the aluminium cap's holes, at (0, 0) and (−19.5, 8), that figure is wrong.
- 1.74 of 6061 over a blind hole is still sound, so the programs are left as drawn. If 2.0 everywhere is wanted, move that barb.

## Checks (what each `check_<job>.json` holds)

The check reads the posted files, sweeps each bit into the height map and compares the result with a rasterised copy of the STEP:
- T1 flat; T3 and T2 as cones.
- The cap's setup 1 is turned into setup 2's frame.

It reports:
- **Overcut:** 0 on every job.
- **Material left:** both against what a flat 3.175 could reach (grey closing or opening of the design) and against the design itself. Nothing reachable is left. The countersink ring and the pocket corners are listed separately.
- **Through:** every outline cut through all round; every bore, window and hole through. The cap's blind holes reach 2.99.
- **Rapids:** no XY rapid under Z2, none ending under Z1, so none can enter metal. With a zero 0.5 off they still clear.
- **Travel:** every move inside the blank plus block1's margins, checked by `holes_nc.write_program` before a file is written. Cuts stay off the clamp bands, and the caps' cuts stay inside the side faces.
- **Reach:**
  - T1 goes at most 5.15 down: a 12 mm flute, and the collet nut stays 14.8 over the plate.
  - T3's shank is tracked against the metal there at the time.
  - T2 goes at most 0.9 against its 5.4 cone.
- **The feather:** its depth, the skin it leaves, and its distance to the outline and the chamfer.
- **The turn:** the least distance from an underside feature to the outline.

## Not done

- No program has run. The times are the estimator's.
- The zero-offset audit is argued, not simulated as separate runs: every rapid is at Z1 or higher over a flat plate, and every cut is 3.0 off the clamps. This is as in `wing_mount`.
- `feed_by_load.py` (block1) is for wood and wasn't run.
- The height map is 0.05. Walls are judged to one cell, and the countersink overcut readings of 0.03 to 0.04 are that grid.
- The real brass sleeve fit can only be found on the machine; that is why file A2 exists.
