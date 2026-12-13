# The split eye back on the Z1: the oak plate and the oak cup (2026-12-07/08)

Kai, 2026-12-07: "write cam ready for all parts". The parts are the design in
`hardware/cad/master/docs/eye-back-split.md`:
- the **oak motor plate** (`eye_back_wood`) and the **oak cup** (`eye_back_cup`) are here;
- the **aluminium back plate** is in `../eye_backplate_alu/` (its own README);
- the pitch seat is printed.

Nothing has been sent to the machine.

## Fewer small bits, both sides faced (2026-12-09)

Kai, 2026-12-09:
- "it being flat is like very important for that piece of it. So make sure that you're like facing both sides";
- "minimizing the amount of the smaller end mills that are used, since they snap quite easily. And if you are using
  smaller end mills, be very conservative, like the corn mills";
- of the 1/8 bit: "there's probably enough clearance in that, since we're bolting from both sides, to just kind of
  keep that for a lot of holes".

What changed in `eye_back_nc.py`, and the plate's programs rebuilt with it:
- **Both sides are faced.** The top faces 0.5 off as before. The bottom now faces 0.5 off too, before anything else
  (`FACE_BOTTOM_MIN`); it used to start on the raw face. Each side's flat floors (the split face round the lip, the
  plate's back where it seats on the cup, the back plate's flat seat) are then cut at their exact heights from that
  faced reference, so the two faces come out parallel. The roughing levels are as before. Starting them at the 0.5
  facing shifted them and left a 1.5 mm sliver on the back, on the step where the cup seats.
- **No corn bit on the plate.**
  - The four M3 clearance holes (Ø3.4) are bored by T20 on a helix, 0.3 a turn at F300, half from each side,
    meeting 1 mm past the middle (`t20_bores`).
  - The hand-drill spots are T2 (the 30° V-bit), 1.5 deep: a 1.1 wide centre mark (`SPOT_T`). T3 was tried first:
    its 90° cone and its plain shank caught the 1 mm register lip beside four of the front's pilots (a 0.7 mm notch,
    4 shank rubs). T2's narrow cone clears it.
  - Tool loads: top 4 (T20, T3, T2, T20), bottom 3 (T20, T2, T20), the same counts as before.
- **T9, where it is still used (the cup's nut pockets and Ø2.5 pilots), runs at half its old feed:** F400, 0.3 a
  turn, 0.4 a lap (was F800, 0.5, 0.8).
- Checks on the rebuilt plate, against the old build: overcut 0, every opening through, the M3 holes through on
  all 709 cells each, wood left the same (0.005 top, 0.015 bottom at 95%), no rapids into wood, no T3 rubs, the zero
  ±0.5 audit clean. Time: top 61.8 min, bottom 60.2 min. Not run: `eye_back_fit.py` (its mesh venv in /tmp is gone).
- The cup's programs are **not** rebuilt yet: the cup is being redesigned (thicker walls, a clean outside), and its
  CAM follows.

## Run sheet

Each part is one block, cut from two sides, turned over **like a page** between them, as front2 and the caps were
(`../block1/README.md`).

| | oak plate | oak cup |
| --- | --- | --- |
| block, as built | **118 × 100 × 21.5** (placeholder) | **82 × 100 × 21.5** (placeholder) |
| smallest block | 115.4 × 96.2 × 20.0 | 79.4 × 96.2 × 20.1 |
| top side up | the split face (motor pockets) | the rim (the cup's inside) |
| top program | `nc/plate/eye_back_plate_TOP_load.cnc` | `nc/cup/eye_back_cup_TOP_load.cnc` |
| bottom program | `nc/plate/eye_back_plate_BOTTOM_page_load.cnc` | `nc/cup/eye_back_cup_BOTTOM_page_load.cnc` |
| tools, top | T20, T3, T2, T20 (no corn bit) | T20, T9, T20 (to rebuild with the new rules) |
| tools, bottom | T20, T2, T20 (no corn bit) | T20 |
| tabs | 6, 1.0 thick, 11.74–12.74 over the bottom face | 5, 1.0 thick, each at its own height (11.7 to 15.8) |

Run the `_load` files. They are the same programs with feeds cut wherever a bite is big (block1's
`feed_by_load.py`, 0.8 mm³ of wood per spindle turn); only F words differ.

- **Zero:** Z0 on the top of the stock both sides; XY on the front-left corner, with the L bracket front and left.
  The top side faces 0.5 off first. The bottom is built for the block 21.0 thick after that facing: measure it.
- **The turn:** the block must be exactly as wide across X as it was built for, or the bottom lands off by the
  difference. So measure the stock, then rebuild for it (below).
- **The cup's bottom side faces 2.77 off before anything else.** Its rim overhangs at the near end, and the
  overhang's underside is 19.5 above the raw bottom, past the T20's 17 mm reach. The facing takes only waste: the
  cup's lowest point is 3.41 up.
- **The L bracket and the clamps: how low they must be** (crash review, 2026-12-08). Each facing takes the cutter's
  edge 3.7 past the left and right faces and 5.6 past the front and back, so it runs over the bracket's legs and
  over anything else within 6 mm of the block:

  | program | facing depth | bracket and anything within 6 mm of the block, above the bed | further out |
  | --- | --- | --- | --- |
  | plate top, cup top (21.5 block) | Z −0.5 | under 20.5 | under Z +9 (the collet nut) |
  | plate bottom (21.0 block) | none | nothing cuts within 3.5 of a face: below the top | below the top |
  | **cup bottom (21.0 block)** | **Z −2.77** | **under 17.7: measure the bracket, or take it off once the block is clamped and zeroed** | below the top |

  The front's top ran at Z −0.5 on 20.5 stock, so the bracket is known to be under 20.0, which covers the top sides.
  Nothing yet shows it is under 17.7. The cup bottom's facing can't simply stop short of the bracket: the free cut goes
  to Z −19.5 within 5 mm of every face, and there the collet nut, 20 mm above the tip, needs the faced surface round it
  (an unfaced strip at the edge would leave it 0.5 mm of clearance).
- **After every tool change the first move across the bed is at Z15.** The spindle comes back from the tool setter
  at the back right. The plate's bottom used to make that move at Z1 (fixed 2026-12-08).

### By hand, after

Holes under 2.3 get a centre mark from T2 (the 30° V-bit, 1.5 deep) on the plate, from T9 on the cup until its CAM
is rebuilt. Drill these by hand from the mark, to these depths:

| part | holes | drill | depth |
| --- | --- | --- | --- |
| plate, split face | the oak front's six M2.5 pilots | Ø2.1 | 5.5 (two at x 62), 6.8 (two at x 19.5), 5.7 (two at x −19.3) |
| plate, back | the back plate's four M2.5 pilots, in the flat seat | Ø2.1 | 6.8 |
| cup, inside | the board's three M2 pilots, in the posts | Ø1.6 | 5.0 |

Then cut the tabs and sand them flush.

## What each program does, in order

**Top side:**
- face 0.5;
- the plate's M3 head seats (the lip cleared r 4.7, then a counterbore r 3.8 × 0.35, as the design has them);
- the inside of the outline, roughed in levels of 3.2 at most;
- every opening enclosed by the part cleared by offsets in from its edge, 1.4 apart, down to 1 mm past the
  part's mid-height (the eye's bore, the yaw window);
- each big flat level once at its exact height;
- the openings' edges;
- the 3D finish (OpenCAMLib);
- T3: the plate's four 90° countersinks;
- T9:
  - the cup's two nut pockets, AF 5.9 for the 5.5 nut (R 1.0 corners from the bit);
  - the holes bored on a helix: the plate's four M3 clearances, the cup's four M3 pilots and the fishing eye's two
    bolt holes;
  - the spots;
- T20 last: the outline, one bit wide, down to 1 mm past the lowest tab.

**Bottom side:** the same, except:
- the cup is faced 2.77 first;
- the openings' clearing comes up to 1 mm past the top's;
- the plate's back-plate pilots get their spots;
- the outline goes down to a 2 mm skin;
- **the very last cut frees the part**, in 1 mm steps through the skin and then 0.5 steps on up under any shelf at
  its edge. The tabs hold it.

## Choices, and why

- **Levels of 3.2 at most**, where block1's aggressive profile uses 6. On these parts' sloped floors (the cup's lid)
  a 6 mm level leaves 5 mm terraces that the 3D finish would then cut in one go. Kai: rough wide, leave a little,
  one light finish. 3.2 is the library's deep hardwood preset.
- **Openings cleared by offsets.** block1's ring roughing only works a band about 2 mm round each edge, and the
  first build left the eye's bore and the middle of the yaw window standing. They would have come loose as slugs
  (Kai's rule: mill waste right through in openings before the free cut). The offsets are 1.4 apart, under the
  bit's radius, so no ridge survives between them where an opening has a side lobe (at 2.0, one did).
- **A floor pass at each big flat level, at its exact height** (vertical leave 0, 0.03 off the walls). The 3D finish
  alone left up to 2 mm on the plate's back where it sits on the cup's rim, and 0.4 on the pitch seat's slot
  floor. These passes also finish the walls round each floor, which the seat's 0.1 clearance needs.
- **Rapids stop 0.8 over the wood**, where block1 uses 0.5. With the zero 0.5 low, block1's loops started 0.2 into
  the faced top.
- **The plate's M3 head seats.** Three of the four M3s sit in the lip, which stands 1 mm above the face. A plain T3
  countersink there put T3's shank (it has 1.54 of flute) into the lip all round. That is how the caps stalled the
  spindle. The design now clears the lip and counterbores first (eye-back-split.md, "M3 heads in the lip").
- **The plate's corners.** It was modelled for the 1.0 corn bit (R 0.55 corners), which snapped. It is now
  modelled with the 3.175 bit's R 1.65, plus a dog-bone at each servo case corner (eye-back-split.md, "Corners for
  the 3.175 bit"). So the programs cut the model as it is: no rest pass, and no 1.0 bit.
- **The carving model.** Holes and nut pockets are plugged in it (`eye_back_prep.py`) and cut by their own
  operations. The plugs are stacked on the part rather than unioned: a manifold union re-triangulated a float32
  crack in the plate's back into a false 1 mm slope.

## Checks (`eye_back_check.py`, `eye_back_fit.py`), on the final build

Both programs of each part were cut, in order, into a 0.1 mm height map and compared with the part as designed.

| | oak plate | oak cup |
| --- | --- | --- |
| overcut into the part | none | 6 cells (0.06 mm²), 1.0 deep: T9's 2.0 spot is wider than the Ø1.6 post pilots it marks |
| every enclosed opening cut right through | yes, 0.0 mm² left | 0.11 mm² (one cell group in a corner) |
| wood left on the part, 95% of the surface | 0.005 top, 0.015 bottom | 0.27 top, 0.07 bottom |
| rapids into wood | 0, 0 | 0, 0 |
| T3's shank within 0.3 of wood | 0 | (no T3) |
| zero off by ±0.5 in X or Y, or 0.5 low | no rapid into wood over 0.1, no T3 rub | the same |
| the collet nut (20 mm above the tip, taken as 20 across) over the wood | never low enough to matter | 3.28 mm at the least, on the bottom's free cut |
| the cut part against everything at rest (servos and the eye's v63 bodies, oak front as cut, flat back plate, saddle, pitch seat, board and envelope, the other oak part) | only 0.1 mm grid cells on walls: the oak front 0.2 on the lip's stair-stepped diagonal edges, and the cup's end face 1.5 into one cell line along the plate's step where they meet | nothing |

**What stays, by design or by the bit:**
- the hand-drilled pilots (above);
- under the cup's far rim, a groove about 1.2 wide and up to 0.9 deep, between the wall's foot and the rim's
  rounded edge. The 3.175 bit can't get into it from below, so it stays filled with oak. Nothing sits there; the
  fit test confirms it;
- a strip at the inside foot of the cup's far wall, up to 1.9 on a slope the 3D finish can't follow. It is below
  the board and touches nothing;
- along the cup's eye pad edge, 1.0.

**Independent crash review (2026-12-08).** A second reader, given only the six programs (these four and the
aluminium plate's two), the tool table and the machine's facts, built its own height-map simulation from the G-code.
It checked:
- every rapid against the wood;
- every shank and the collet nut against the wood;
- every plunge's depth and feed, and each bit's largest bite;
- arcs, speeds, feeds and modal words;
- what leaves the block's footprint.

It found nothing that crashes, breaks a bit or stops the machine with the job set up as intended. Its numbers agree
with the checks above:
- lowest T20 −19.49 (cup bottom, 1.5 above the bed), its flute top 0.28 over the faced surface;
- straight plunges 2.55 mm at most, at F360;
- bites 0.85 mm³ a turn at most;
- arcs true to 0.002;
- no T5.

What it did find, and what changed:
- **The facings run over the L bracket.** The cup bottom's would hit a bracket taller than 18.2. That limit is now in
  each program's header and in the table above.
- **The plate bottom's first move after the tool change crossed the bed at Z1.** Every program now makes that move
  at Z15 (`high_after_tool_change`).
- **T3's countersink margins are tight but hold:** 0.09 between the shank and the counterbore floor, 0.19 over the
  counterbore's edge. Both seats are cut from the same zero, so only T3's length against T20's matters, which the tool
  setter repeats to a few hundredths. Left as is.
- **T20 takes shallow passes** (the facings, the floors, the 3D finish), which its library note warns against.
  Those use only its up-cut tip and are low risk. The real chip-packing exposure is the one-bit outlines, 10–11 deep,
  and four 3.4–3.6 wide pockets on the plate's top, cut full width to Z −16.9. Watch those for burning.
- **The Z axis runs at 600, not 1200** (the controller's `gamma_max_rate`). The times below count it.

**Not checked:** any of it on the machine; the load-limited feeds' real cutting; the stock size. The blocks are
placeholders.

## Time (`../block1/nc_time.py`: rapids at 1200, Z at 600; about 1 min more per tool change)

| program (the `_load` file) | time | moves slowed by feed by load |
| --- | --- | --- |
| plate top | 66.1 min | 1192 (the worst bite was 3.8 mm³ a turn before) |
| plate bottom | 62.0 min | 2063 |
| cup top | 50.7 min | 1435 |
| cup bottom | 36.4 min | 1155 |

So about 2 h 10 for the plate and 1 h 30 for the cup, plus the tool changes (4 + 3 and 3 + 1 tool loads). These
count Z at the controller's 600 mm/min (2026-12-08); before that they were 4 to 6 minutes a program shorter. The
Carvera's own estimate runs longer; trust it.

## Rebuild (for the measured stock)

```bash
cd hardware/cnc/eye_back
EYE_BACK_BLOCK_PLATE=W,L,T EYE_BACK_BLOCK_CUP=W,L,T <mesh python> -I eye_back_prep.py
BLOCK1_LAYOUT=$PWD/plate/layout.json ~/.local/share/crown-cad/bin/python -I eye_back_nc.py plate
BLOCK1_LAYOUT=$PWD/plate/layout.json ~/.local/share/crown-cad/bin/python -I eye_back_check.py plate
<mesh python> -I eye_back_fit.py plate
BLOCK1_LAYOUT=$PWD/plate/layout.json ~/.local/share/crown-cad/bin/python -I ../block1/feed_by_load.py nc/plate/eye_back_plate_TOP.cnc
BLOCK1_LAYOUT=$PWD/plate/layout.json ~/.local/share/crown-cad/bin/python -I ../block1/feed_by_load.py nc/plate/eye_back_plate_BOTTOM_page.cnc
```

Then the same for the cup. `<mesh python>` is a venv with trimesh, manifold3d, shapely, scipy and pillow
(eye-back-split.md, "Files and rebuild"). The prep refuses a block too small for the one-bit slot plus 2 mm all
round. After a design change, rebuild `hardware/cad/master/tools/eye_back_split.py` first.
