# Eye back plate in 3.0 mm 6061: two programs for the Z1 (2026-12-07)

The part is `hardware/cad/master/eye_back_split/eye_backplate_alu.step` / `.stl`, built by
`hardware/cad/master/tools/eye_backplate_alu.py`. For the design, see `hardware/cad/master/docs/eye-back-split.md`,
"The back plate in aluminium".

```bash
cd hardware/cnc/eye_backplate_alu
~/.local/share/crown-cad/bin/python -I backplate_alu_nc.py                 # build both programs, then run every check
~/.local/share/crown-cad/bin/python -I backplate_alu_nc.py --sheet 110.3 50  # rebuild for the sheet as measured
~/.local/share/crown-cad/bin/python -I backplate_alu_check.py --no-audit     # checks only, without the offset audit
```

Nothing here talks to the machine. The scripts write `nc/backplate_alu_REAR_setup1.cnc`,
`nc/backplate_alu_FRONT_setup2_page.cnc` and `sim.png`.

**Hold lifted (2026-12-09, late):** the eye stays put and the saddle grows a 1.0 land, so there's no notch. Rebuilt
from the current design, the one-setup program came out byte-identical. Run it.

## ONE SETUP, front up (2026-12-09, late): THE FILE TO RUN

Kai: "why do we need to flip the plate? ... Can you redesign it or something so it doesn't?" The wing session made the
2.0 plate one setup, front up (`ONE_SETUP_FRONT = True`):
- every cut is from the front: the ear planes, the Ø53 window, the eight Ø3.4 holes and the outline, all through;
- nothing from the rear: no countersinks (the eye screws are M2.5 button heads on washers, with head pockets in the
  saddle), and no relief strip.

**Run `nc/backplate_alu_ONE_SETUP_front_up.cnc`:** one setup, T1 only, 7.3 min. **Packed into the front-left corner**
(Kai: "anchor it more to one side so there's less waste"; `backplate_alu_nc.py --corner`):
- it fits any 2.0 sheet at least 106.1 × 34.6, long side along X, zeroed at its front-left corner;
- every move stays inside X 2.2–103.8 and Y 1.0–33.6;
- tape only: clamps only on the spare, at X 109 or more or Y 38 or more.

`--corner` builds once on a big sheet to measure where the cutter reaches, every move counted (the checker's measure).
Then it rebuilds on that tight sheet, with the margins the checker wants: 2+ inside X, 0.5+ inside Y. ALL CHECKS PASS.
The centred build is `--sheet 180 88.8` without `--corner`.

**Turned 90°, long side along Y** (Kai: "Can you rotate by 90 degrees, please?"):
`nc/backplate_alu_ONE_SETUP_front_up_Ylong.cnc`, from `ylong.py --one --sheet 106.05 34.6`, turned counter-clockwise.
- It fits any 2.0 sheet at least 34.6 × 106.1, zeroed at its front-left corner.
- Every move stays inside X 1.0–33.6 and Y 2.2–103.8. Clamps only at X 38 or more, or Y 109 or more.
- Every move and arc centre equals the checked program's, turned, to 0.00000. So its checks hold.
- This replaces the old 3.0 `_Ylong` test files' meaning for this name; the two-setup `_Ylong` files remain stale.
- **Order:** the holes; the window, contoured through, its slug onto the tape; the two ear planes; the outline last.
- **Zero:** XY0 at the front-left corner, Z0 on the front face (up). The part's 95 runs along X, centred on X 53.0, at
  Y 4.4 to 30.3.
- **Holding:** tape under the whole sheet; clamps only on the spare.

`backplate_alu_nc.py` builds this whenever the design says `ONE_SETUP_FRONT` (`build_one`). The checker runs it as
setup 2 after an empty setup 1 (`nc/backplate_alu_check_only_empty_setup1.cnc`, not for the machine). It lifts the
slug at the end and skips the empty setup in the audit. **ALL CHECKS PASS:**
- overcut 0;
- 0.025 left at the ear planes' step at |y| 29;
- every wall check 0;
- no rapid or plunge into metal, also with the zero ±0.5 off.

**Don't run** `nc/backplate_alu_REAR_setup1.cnc` or `nc/backplate_alu_FRONT_setup2_page.cnc` (the two-setup 2.0
design, now superseded), or `nc/*_Ylong.cnc` (the old 3.0 test).

## Built for 2.0 (2026-12-09 evening): READY

The wing session rebuilt the part for 2.0 6061, after Kai: "I don't want to use 3 mil. Can we just stick with 2 mil?"
The front stays on the eye at z −12.89 and the rear moves to −14.89. The bosses are gone (`SCREW_BOSS_R = 0`), so the
window is a plain Ø53 circle, through. The ring-relief strip is 0.5 deep, on its old floor plane. The ear planes, the
countersinks (from the rear face), the holes and the outline are unchanged. The 3.0 files are in
`hardware/cad/master/eye_back_split/superseded_3mm/`.

**The programs: `nc/backplate_alu_REAR_setup1.cnc`, then `nc/backplate_alu_FRONT_setup2_page.cnc`**, built for the
**180 × 88.8 × 2.0** spare plate. The part's 95 runs along X: **X is the long axis for this part** (Kai, 2026-12-09).
That is `backplate_alu_nc.py`'s own layout, so no `ylong.py` turn. **Measure the 180 exactly**: setup 2 is a page
turn about X = 90. If it isn't 180.00, rebuild with `--sheet`. About 6 + 5 min.

What changed in the code:
- the thickness, through depth, and window and outline levels follow `PLATE_T`;
- the strip ramp follows `STRIP_D`. It was fixed at 0.5, 1.0, 1.5, which would have dived 0.5 into the 2.0 plate;
- no bosses means no setup 2 window pass;
- the checker's layer split follows `PLATE_RELIEF` (it was 1.5), and the band over the ear planes follows `PLATE_T`.

`backplate_alu_check.py`: **ALL CHECKS PASS**:
- overcut 0.003 at most;
- stock left 0.025 at the ear planes' step at |y| 29, inboard of the hub covers;
- every wall check 0;
- no rapid into metal and no feed plunge into metal, also with the zero ±0.5 off.

The old 3.0 programs are copied to the session scratch only. **`nc/*_Ylong.cnc` are the old 3.0 placeholder build, turned by the `ylong.py` test: don't run them.**

## Long side along Y (2026-12-09)

Kai: "The y-axis is the long axis now, and assume that from now on." `backplate_alu_nc.py` still builds and checks with
the part's 95 along X, as before. Then `ylong.py --sheet W L` turns the two finished programs a quarter turn, by
arithmetic on the words, into `nc/*_Ylong.cnc` for the sheet lying L across × W long:
- setup 1 turns counter-clockwise: X' = L − Y, Y' = X;
- setup 2 turns clockwise: X' = Y, Y' = W − X.

So setup 2 is still a page turn of setup 1, about X' = L/2, and the sheet's short side (now X) must be exact. Both are
rotations, so arcs keep their direction. The clamp bands move to the left and right edges, the long ones.

Checked 2026-12-09 on the placeholder build: every move's end point and arc centre equals the original's turned, to
0.00000, with no mode or Z changes. So the original programs' checks carry straight over. The headers are rewritten
for the turned sheet, and the travel check runs again on it.

**Still matches the design (2026-12-09):** the programs build from `tools/eye_backplate_alu.py` itself, unchanged since
2026-12-07 22:37. The master's 2 mm arms don't touch the plate, because the hub covers stay cut round the 4 mm arm
(`ARM_T_AS_CUT`).

## The sheet

`SHEET = (110, 50, 3.0)` is a placeholder: X across, with the part's 95 mm running along X, then Y, then the
thickness. The cuts reach 4.2 mm from the left and right edges. The front and back 5 mm of the sheet are kept for
clamps, and no cut comes within 3.5 mm of those bands. The sheet's X width must be exact, because setup 2 is mirrored
about X = W/2 (the page turn). Measure the sheet and rebuild with `--sheet`. Y doesn't need to be exact, because the
front edge stays at the front.

Hold it on X-Fasten tape over a flat sacrificial board, with clamps only in the front and back bands. There are no
tabs, per Kai's workholding rule. Through cuts go 0.15 mm into the tape and board.

**Measure the thickness too: 2.95 to 3.05.** The through cuts end at Z −3.15. A 1/8 in sheet (3.175) would leave a
0.03 skin, so the window slug wouldn't lift off, and setup 2's window pass would then cut straight into it. If the
sheet you have isn't 3.0, say so before cutting: the part is designed for 3.0 (its seat in the oak, the ear planes).

### Clamps (crash review, 2026-12-08)

- **No taller than 15 mm over the sheet, bolts and thumb screws included.** The collet nut sits 20 mm above the tip,
  so when the bit is at −3.15 near a band it passes 16.8 over that band.
- **After each tool change the first move across the bed is at Z20.** The spindle comes back from the tool setter at
  the back right and crosses the back band; it was Z10 before the review.

## Setups (as decided)

**Setup 1, rear face up.** This program has 2 tool loads: T1, then T3.
1. **Relief strip**, 1.5 deep. A centre slot ramps down along its row at 0.5 mm a pass, F500. Then zigzag rows at
   0.32 mm spacing, full depth, F690 (the adaptive preset's width). The strip runs from inside the window to past the
   outline, so its only walls are the two at |y| = 9.5. It is cut before the window, while the sheet round it is
   still solid.
2. **Eight Ø3.4 holes.** Each is a climb helix (G3), tool-centre orbit r 0.1125, 0.1 mm a turn at F300. That gives
   about 42 mm/min of axial feed, gentle because the bore is barely wider than the bit. Each finishes with one full
   turn at Z −3.15.
3. **Window less the four bosses**, contoured through to −3.15. The window is open at the part's top edge (the
   horseshoe's gap), so the loop runs on past the horns into the waste and is closed by a chord at native x −4.5.
   That way the horns' inner faces are cut in one pass, and the slug is fully enclosed. The cut is a ramped climb
   spiral at 0.5 mm a lap, F500, with 0.15 mm left on the wall, then one full-depth finishing lap at F1200 and
   10,000 rpm. **The tape holds the slug: lift it off before the turn.**
4. **T3 countersinks.** At each hole the bit goes down the bored hole to the tip depth (no metal is in reach there),
   moves out to r 1.65, runs a full circle, and comes back. Tip depths are 0.45, 0.65, 0.85 and 1.05 mm, at F600 and
   12,000 rpm. At 1.05 the 0.05 tip radius lands exactly on the hole wall, and the cone reaches Ø5.5 at the face. The
   bit is never more than 1.05 mm into metal, against 1.54 of edge. The nearest taller wall, a boss edge, is 1.26 mm
   from the shank.

**Setup 2, front face up, turned like a page.** This program has 1 tool load: T1.
1. **Window from the front**, Ø53, 1.5 deep. Only the bosses' crescents and fillets are left inside r 26.5, so it
   cuts one arc per side over them and air-cuts nothing else. The rough arc runs the conventional way with 0.45 mm
   radial at F500. The finishing arc runs climb with 0.25 mm radial at F1200 and 10,000 rpm. The entry is 2.5 mm in
   from the arc start, where the slug was.
2. **Ear planes.** The rows run down the 1.7° slope (along native x), so each row is one straight G1, with the tip
   at the plane's height at x − R. Rows are 1.16 mm apart, zigzag, F690, with a ramped entry. Running the rows down
   the slope, rather than across it, keeps the scallop between rows at 0.004 mm. Within about 1 mm of the step at
   |y| = 29 the flat bit can't follow the plane, so it leaves up to 0.025 mm there. That is inboard of the hub
   covers, which start at |y| = 30, and under the covers it is 0.003 mm or less.
3. **Outline, LAST.** The part's outer wire is offset outward. The run along the window is left out, because setup 1
   already cut it through, so the outline is an open path from horn to horn. It starts and ends 1 mm in from the
   window's edge, square to it: a lead running along the window would meet the bosses' rear halves. The roughing
   zigzags with no lifts, at 0.5 mm a pass down to −2.0, then 0.25 mm a pass for the last 1.15 mm, which is the
   "small steps only at cut-out" rule. It leaves 0.15 mm, then one climb finishing pass at full depth, F1200,
   10,000 rpm.

## Feeds

These are the library's aluminium presets for T1 (12,000 rpm, slot F500, adaptive F690 × 0.32 wide) and T3
(F600). Finishing passes run at F1200 and 10,000 rpm, following "finish fast". One deliberate departure: full-width
slotting takes 0.5 mm a lap, not the slot preset's 0.2. That is half of Makera's "under 1 mm per full-width pass",
and at F500 it is about 0.07 mm³ a spindle turn. Every slot is a ramped spiral or zigzag, with no plunges. If the
first lap sounds wrong, put `WINDOW_STEPS` and `OUTLINE_STEPS` back to 0.2 mm steps; that adds about 4 minutes. The
air blast is `M7`, as Makera's Carvera post writes it (`COOLANT_AIR: M400, M7`), and block1's `tool_block` turns it
on after each tool change.

## Checks (`backplate_alu_check.py`)

- **Static checks.** Every rapid that moves in XY is at Z ≥ 2, every rapid down stops at Z ≥ 1, and every ramp
  starts at Z +0.5. A zero set 0.5 mm low therefore still plunges into nothing. No T3 move goes below −1.54.
  block1's `holes_nc.write_program` also runs its own travel check.
- **Height map.** Each cell stores the metal's lowest and highest level. That is exact for this plate, because no
  vertical line meets it twice. Both setups are cut in order, with the slug lifted off between them, then compared
  with the STL rasterised on the same grid. Cells within two of a wall are left to the wall check.
- **Wall check.** Every T1 tool centre is measured against the exact wall curves (the builder's lines and arcs) of
  each layer it reaches. A grid can't resolve 0.02 mm; this can.
- **Offset audit.** Each setup is run again with its zero off by ±0.5 mm in X and Y and −0.5 mm in Z. Setup 2 runs
  on the nominal result of setup 1. The audit reports rapids into metal, straight feed plunges into metal, and how
  close the cut comes to the clamp bands and the sheet's X edges.
- **Time.** Taken from block1's `nc_time.py`, which runs rapids at 1200, Z at no more than 600 (the controller's
  `gamma_max_rate`), plus 1 minute for each tool change. Setup 1 is about 6.5 min, setup 2 about 6.1.
- **Independent crash review (2026-12-08).** A second reader went through both programs from the G-code alone, with
  its own simulation. It found no rapid, shank or collet nut meeting metal, no plunge into metal, and every arc, speed
  and modal word valid. It found two setup risks, both now handled above: the clamp height, and the sheet thickness.
  The loose window slug and the freed part ride on the tape while the finishing lap passes 0.15 mm from them.

The Python here is built on build123d/OCP because the crown-cad environment has no shapely or trimesh. Offsets come
out as exact lines and arcs, so the programs use G2/G3 throughout.
