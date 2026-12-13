# Wing blades in 3.0 mm 6061: three programs for the Z1 (2026-12-09)

All six blades for both wings, three per wing with the left set mirrored, on **one sheet, one setup**, visible face
up. The parts come straight from `hardware/cad/wings`:
- the outlines (`wings.blade_outline`);
- the pivot bore (`BEARING_BORE`, 4.1) and the follower holes (`PEG`, M3 through);
- the feather engraving strokes (`engraving/feather_*.json`).

The blade geometry was confirmed final before this was written (`hardware/cad/wings/docs/handoff.md`).

```bash
cd hardware/cnc/wing_blades
~/.local/share/crown-cad/bin/python -I blades_nc.py                  # build all three, then check everything
~/.local/share/crown-cad/bin/python -I blades_nc.py --sheet 120 150  # rebuild for the sheet as measured
```

It writes `nc/blades_A…`, `nc/blades_B…` and `nc/blades_C…`, plus `sheet.png` (the layout) and `check.json`. Nothing
here talks to the machine.

## Follower holes are changing: HOLD program B and any tapping (wing session, 2026-12-09 evening)

The sliding M3 grub self-locks near full spread, where the leading and middle slots drive it at only 7–13°. The
follower becomes a rolling one: a 681ZZ bearing (1 × 3 × 1.5) on a 1.0 steel pin, the same 3.0 OD in the same 3.5 slot,
so the cam plates don't change. **Each blade's follower hole becomes a 1.0 pin hole**, drilled by hand at program A's
T2 mark. The mark (0.6 deep, 0.6 wide) starts a 1.0 drill, so none of the A, ALL_IN_ONE or thin-strip programs change.
**Don't run any `*_B_OPTIONAL_pilots_threads_T9_T17.cnc`, and don't drill 2.5 or tap M3 in a follower hole.**
If anything is ever thread-milled again, it has to run A, then B, then C: ALL_IN_ONE frees the parts before B could run.
`blades_nc.py` no longer writes B (`PIN = hasattr(W, 'PIN_D')`), and its pictures draw the 1.0 hole. The B files already
in `nc/` are stale: don't run them. A blade whose follower hole is already tapped M3 can keep a flat-point M3 × 5 grub,
but only a **lower** blade: on the lower slot, friction helps rather than opposes. The leading and middle followers
must roll. `cams_nc.py` reads cam plate 0's M3 tap drill as `W.TAP_M3` (2.5). Rebuilt after the change, the left cam
plate program is byte-identical to the one sent.

**Left cam plates: GO** (the wing session, 2026-12-09: the independent check agrees unanimously that the cam plates are
final as cut, the left set included). Notes from that check:
- The 3.4 bolt holes in plates 1 and 2 are a near-plunge helix with T1. Look at them on the right middle and lower plates
  first.
- Keep clamps well under Z20 over the stock: the first XY rapid after each tool change runs at Z20.
- Drill cam plate 0's two Ø2.5 pilots square, on a drill press if possible. More than about 0.2 off and the bolts bear
  on plates 1 and 2's 3.4 holes.

## Cut so far (Kai's word, newest first)

| Blade | Stock | Programs | State |
|---|---|---|---|
| right lower, left lower | strips | `nc/strip_*_lower*/` | done (Kai, 2026-12-09: "the first two that have already been done") |
| left leading | thin strip on the big plate | `nc/thin_left_leading*/` | done (Kai, 2026-12-09: "I've run the left leading edge"; the big plate is used up) |
| right middle, left middle, right leading | **140 × 73 small plate**, the first of two | `nc/plate140x73_three_blades/` | given 2026-12-09 |

**Y is the long axis from now on** (Kai, 2026-12-09: "The y-axis is the long axis now, and assume that from now on").
Build new stock with `--along-y`, or with `--sheet X Y` where Y is the longer side. The current files are:
- `nc/plate70x160_right_cams_corner/`: the right cam plates, run first;
- `nc/plate73x140_three_blades/`: the three blades. Clamps only in the front and back 12 mm (Y 0–12, 128–140).
  Pivots: right middle X60 Y32, left middle X38 Y107, right leading X18 Y32.

The X-long builds below (`plate140x73_*`, `plate160x70_*`) are superseded.

**Spare plates:** 88.6 × 180 and 88.8 × 180, both long along Y. The left cam plates are cleared to cut (the hold
from about 18:10 was lifted after the independent check). The left set is the right set turned over (symmetric difference 0
mm³). They are built for the 88.6, packed into the corner: `nc/plate88x180_left_cams_corner/` (the same file fits the 88.8). The cuts stop at X 47.7 and Y 127.7, so
clamp only at X 51 or more, or Y 131 or more.

**The small plates (Kai, 2026-12-09):** 140 × 73 first, then 160 × 70.
- **140 × 73:** the last three blades, each turned to its thinnest angle and stacked. The parts take 100.3 × 58.1. Clamps go
  only in the 12 mm at each end, and the sides keep 3.0 (`--blades "right middle,left middle,right leading" --sheet 140 73
  --tilt auto --clamp x --band 12 --edge 3.0`).
- **160 × 70:** the right wing's three cam plates, in a row along X. A fourth plate doesn't fit. Kai is running this one
  first, packed into the front-left corner (Kai: "clump the parts close together ... so there's less waste"):
  `nc/plate160x70_right_cams_corner/` (`cams_nc.py --plates "right leading,right middle,right lower" --sheet 160 70
  --corner --clamp tape --edge 1.5 --end 1.5`).
  - The cuts stay inside X 1.6–127.6 and Y 1.6–47.7.
  - The spare is one L: X 128–160 across the full width, and Y 48–70 along the full length. Clamps go only there.
  - The plates are still 9.2 apart, the least that keeps the waste in one piece.
  - The first, centred build is `nc/plate160x70_right_cams/`.
- **Then all six blades are cut.** The left wing's three cam plates still need stock. In a row like the right wing's,
  they need about 136 × 64 with clamps front and back (parts 120.2 × 39.4), or another 160 × 70.


Given but not reported run: right lower one-file (`nc/strip_right_lower_Ylong/`); right and left leading on 28 × 140 and right
and left middle on 31 × 140, all long side along Y (`nc/strip_*_Ylong/`); the leading pair on 160 × 70
(`nc/plate160x70_leading_pair/`) and the middle pair on 140 × 75 (`nc/plate140x75_middle_pair/`).

**Thin strips (`--thin`):** Kai, 2026-12-09: "the thinnest strip you can possibly make ... I've got a big plate and I'm like
manually nesting things". `--thin` does three things:
- turns each blade about its pivot to its thinnest angle, about 6° (`thinnest_angle`; `--tilt DEG` sets the angle by hand);
- holds by tape only;
- keeps every cut 0.5 inside the strip's sides and ends (`--edge`, `--end`).

Each strip is then the program's whole footprint on the plate. Rectangles laid edge to edge leave 1.0 between their cuts.

| Blade | Footprint, X × Y | Pivot | Tilt |
|---|---|---|---|
| right leading | 109 × 25 | X16 Y10, left end | 5.8° |
| left leading | 109 × 25 | X93 Y10, right end | −5.8° |
| right middle | 108 × 25 | X16 Y10, left end | −5.8° |
| left middle | 108 × 25 | X92 Y10, right end | 5.9° |

Each takes 7 min + 2 tool changes as one file (`…ALL_IN_ONE…`). **`footprints.png`** shows all four rectangles to scale,
with their sizes, XY0 and where each blade sits. Redraw it with `footprints.py`, which checks every size against its
`check_thin_*.json`.

```bash
~/.local/share/crown-cad/bin/python -I blades_nc.py --blades "right middle" --thin --thick 2.0 --name thin_right_middle
```

**Turned 90° (Kai, 2026-12-09: "Can you rotate them all 90 degrees?"):** `nc/thin_*_Ylong/` put the long side along Y.
The footprint is 25 × 109 for the leading blades and 25 × 108 for the middle ones. The right blades have their pivot at
X15 Y16, the front end; the left blades at X15 Y93 (leading) or Y92 (middle), the back end. The picture is
`footprints_Ylong.png` (`footprints.py --along-y`). With `--along-y`, always pass `--sheet` (short side, then long):

```bash
~/.local/share/crown-cad/bin/python -I blades_nc.py --blades "right middle" --thin --thick 2.0 --along-y --sheet 25 108 --name thin_right_middle_Ylong
```

**Thickness:** Kai's plate is **2.0** (2026-12-09). Build every variant with `--thick 2.0`. It scales the engraving to 0.65 and
the through cuts to −2.15. The 3.0 figures below are from the first build.

## Or two per 160 × 70 plate (Kai: "can you fit 2 of them into 70mm x 160mm plate")

```bash
~/.local/share/crown-cad/bin/python -I blades_nc.py --pairs     # three plates: leading, middle, lower pairs
```

Each plate carries a left and right pair, the blades along the 160 and 9.2 apart. The clamps go on the **left and
right ends** (X 0–15 and 145–160), because there's room there and none front and back. A plate needs only 145 × 55–59.
Each pair has its own folder, `nc/pair_leading/`, `nc/pair_middle/` and `nc/pair_lower/`, with the same three
programs A, B (optional) and C, plus `sheet_pair_*.png` and `check_pair_*.json`.

Per plate: A takes 7 min + 2 tool changes, B 2 min + 2, and C 10–11 min + 1. Zero is the same as below: Z0 on the
plate's top, XY0 at its front-left corner, with the 160 running along X.

## The sheet and the setup

- **Sheet:** 116 × 145 × 3.0, the smallest that fits (X across, the blades' 100 mm running along X). A bigger sheet
  is fine, but rebuild with `--sheet` so the parts sit in its middle. Measure the thickness: 2.95 to 3.05.
- **Zero:** Z0 is the sheet's top, the blades' visible face. XY0 is the sheet's front-left corner. Keep the same zero
  for A, B and C.
- **Holding:** X-Fasten tape under the whole sheet, on a flat sacrificial board; through cuts go 0.15 into it.
  Clamps go only in the front and back 5 mm, no taller than 15 over the sheet. Every cut stays 3.5 clear of the
  clamp bands and 4.2 inside the side edges, as on the eye's 6061 back plate.
- **Spacing:** 9.2 between blades, measured exactly: two 3.175 channels plus a 2.85 web, so the waste stays one
  piece.
- **Positions:** `sheet.png` shows which blade is which. Each program's third line lists them by pivot centre. The
  left blades are mirror images, so they're easy to mix up once they're cut.

## The programs, in order

| File | Tools | What | Time |
|---|---|---|---|
| **A** `blades_A_engrave_spots_bores_T2_T1.cnc` | T2, then T1 | T2: each blade's feather, then a 0.8-deep mark on its follower hole. T1: the six Ø4.1 pivot bores. | 20 min + 2 tool changes |
| **B, optional** `blades_B_OPTIONAL_pilots_threads_T9_T17.cnc` | T9, then T17 | T9 bores the six Ø2.5 follower pilots; T17 thread-mills them M3 × 0.5 | 6 min + 2 tool changes |
| **C** `blades_C_outlines_LAST_T1.cnc` | T1 | the outlines, last: they free the blades onto the tape | 31 min + 1 tool change (none if T1 is still in from A) |

Times are the estimator's (rapids at 1200). The Carvera's own figure always runs longer: trust that one.

**About B: T17 has a 4 mm shank and needs the 4 mm collet**, which the tool notes say you didn't have (the Z1 came
with only the 1/8" one). If you don't have it, skip B. After C, drill Ø2.5 by hand at the T2 marks and tap M3. If
you do run B, count the thread mill's crests first: it is set up as a full-form cutter (18 teeth). A single-point
cutter needs B rebuilt.

## How each part is cut

- **Engraving (T2, the 30° V-bit, 0.3 tip):** the aluminium engrave preset, 12,000 rpm, F500.
  - Each stroke is cut depth first in 0.2 levels. Between levels the bit stays in its own groove and runs at F1000 to
    the nearer end of the next level's deeper stretch, so each stroke has one entry and one lift.
  - The shaft goes to 1.0 and the barbs to 0.65. Lines come out 0.3 wider than the depth map shows (the tip).
  - The least groove-edge clearance to a blade's edge is 0.45, measured on the program.
- **Follower marks (T2):** 0.8 deep at each follower centre, at F100, in the same tool load. They're for the hand
  drill if B isn't run.
- **Pivot bores (T1, single-flute 3.175, metal):** a climb helix, r 0.4625, 0.1 a turn at F300, through to −3.15,
  then a full turn at the bottom. These are the back plate's settings.
- **Follower pilots (T9, program B):** a helix, r 0.25, 0.05 a turn at F150, 12,000 rpm. That's deliberately very
  light for a corn bit in aluminium (Kai: "really, really low passes").
- **Threads (T17, program B):** for each hole, down the pilot to −3.15, then:
  - a half-circle in;
  - one climb helix (G3) rising one pitch (0.5): a right-hand thread, done in one revolution by a full-form cutter;
  - a half-circle out;
  - then the same again as a spring pass, at 8,000 rpm and F240 (the library's preset).
- **Outlines (T1), last, climb (clockwise round the outside):**
  - each blade in turn, ramping one lap per 0.5 down to −2.0, at F500;
  - then the last 1.15 in 0.25 laps, level by level across all six: the cuts that free them, in small steps only at
    cut-out;
  - a flat lap at −3.15;
  - then one finishing lap per blade at full depth, F1200 and 10,000 rpm, with 0.15 of stock.

  The seam is at each blade's root, near the pivot.

## Checks (`check.json`; run on every build)

- **Rapids:** none moves in XY below Z2, and none ends below Z1.
- **Edges and clamps:** every cutting point, including the cutter's radius, is inside the side margins and clear of
  the clamp bands.
- **T1:** no point cuts into a blade. Outside a blade, the cutter stays at least its radius off the outline: the
  finishing lap runs at exactly the radius. Inside a blade, it goes only in the pivot bores. No deeper than −3.15.
  All six outlines are cut through all round.
- **T2:** every engraving point is inside its blade, at least 0.3 from the edge counting the cone's width (it's 0.45).
  No deeper than 1.0, the marks 0.8.
- **T9 and T17:** never off their own hole's orbit, and no deeper than −3.15.
- **Zero off by ±0.5:** the sheet is flat and every rapid is at Z1 or higher over its top, so no rapid can meet metal.

**A trap this caught (2026-12-09):** an offset outline has hundreds of tiny corner arcs. One whose ends round to the
same 4-decimal point is a FULL CIRCLE to the controller: a Ø3 circle cut into the blade at each one. Arcs under 0.05
long are now written as straight lines (`no_slivers`). The checker reads arcs the way the machine does, so it would
catch this again.

## Cam plates: `cams_nc.py` (2026-12-09)

Six plates, three per wing, with the left set mirrored, in 2.0 6061. Each plate is about 36–40 × 34–36. They come straight
from `hardware/cad/wings/step/cam_{leading,middle,lower}.step` and `step/left/cam_*_L.step`, read fresh on every build.

```bash
~/.local/share/crown-cad/bin/python -I cams_nc.py --sheet 104 146                   # all six (the smallest stock, two across)
~/.local/share/crown-cad/bin/python -I cams_nc.py --sheet 100 60 --plates "right leading,left leading" --name lead_pair
```

**Options:**
- `--sheet X Y`: the stock's size along X and along Y, as it lies on the bed. The plates go in rows across the short side
  and fill along the long side.
- `--left`: puts them at the start of the long side, so the spare is one piece at the far end.
- `--clamp y|x|tape`, `--band`, `--edge`: the holding, as for the blades.
- `--thick`: the stock as measured.

**Output:** `nc/<name>/<name>_{A,B,C,ALL_IN_ONE}…cnc`, `sheet_<name>.png` and `check_<name>.json`. The nest takes about
10 s: a bottom-left fill trying each plate's four quarter turns.

**What each plate has, and how it is cut (all T1, the 3.175 O-flute, unless noted):**
- **Tap pilots (plate 0, the leading plates):** two Ø2.5 holes for M3.
  - Program A marks them with T2, 0.6 deep. Drill Ø2.5 by hand and tap M3.
  - Or run program B (optional): T9 bores them and T17 threads them. T17 needs the 4 mm collet.
- **Bolt holes (plates 1 and 2):** two Ø3.4 clear. A climb helix, r 0.1125, at 0.1 a turn and F300.
- **Her cam slot:** 3.5 wide and kept exactly. The build checks it is a constant 3.5 all along, so T1 has 0.1625 a side.
  - T1 zigzags along the slot's exact centre line, 0.25 a pass at F400 (0.5 at most at the turn-round ends).
  - Then one flat pass at −2.15.
  - Then one climb lap (counter-clockwise) at full depth, F1200 and 10,000 rpm, which takes the last 0.16 a side.
  - Both paths are exact offsets of her B-spline sides, kept to 0.0005.
- **Guide slots:** two, 6.4 wide. A ramp round the loop at 0.45 a lap, F500, leaving 0.15; a flat lap; then one climb lap at
  full depth, F1200.
- **Order:** each plate in turn, every inner feature roughed and finished before the next, while the sheet still holds the
  plate all round.
- **Outlines last (program C):** the same as the blades. Each plate is roughed to −1.0, then the rest goes level by level
  across all of them in 0.25 steps, which frees them onto the tape. Then a flat lap, then one finishing lap each, climb.

**Not thin footprints:** `--thin` works for the plates too (one program per plate, 48 × 44 or 45 × 43). Kai turned it
down on 2026-12-09: "don't do the cam parts in the same way". `nc/thin_cam_*/` and `check_thin_cam_*.json` are left over
from that build. Don't run them.

**Programs:**
- **A:** T2 marks (only if a leading plate is on the stock), then T1 does the holes and slots.
- **B, optional:** T9 pilots, then T17 threads. Only if a leading plate is on the stock.
- **C:** T1 outlines, last.
- **ALL_IN_ONE:** A and C in one file.

All six on 104 × 146: A takes 9 min + 2 tool changes, C 16 min + 1, and ALL 25 min + 2 (the estimator's figures; the
Carvera's run longer).

**Checks (`check_<name>.json`):**
- Rapids, clamp bands and edges, as for the blades.
- T1 never enters a plate: outside one it stays its radius clear of the outline; inside one it stays inside a hole or slot,
  its radius clear of the walls.
- Every slot, Ø3.4 hole and outline is cut through all round. The cutter's edge reaches every wall point, within 0.02.
- T2 touches only the pilot centres. T9 and T17 stay on their own hole's orbit.
- Plates at least 9.2 apart.

## Side plates: `side_plates_nc.py` (2026-12-09, ~22:45)

The wings' two side plates, 2.0 6061, final as of about 22:40 (the wing session). Each sits between the back plate's ear
and the straight arm's tab, and carries the printed rail block for the wing's fin. They're 16.1 × 24.2 with R2
corners, and four Ø3.4 holes: the two ear-bolt holes plain, and the two rail-block holes countersunk 90°, Ø6.3 at the
rear face. The parts are read from `hardware/cad/wings/step/side_plate.step` and `step/left/side_plate_L.step`, rear
face up as they lie.

**`nc/side_plates/side_plates_ONE_FILE_holes_csk_outline_T1_T3_T1.cnc`:** one file, one setup, 5 min plus 2 tool
changes.
- **Footprint:** 24.9 × 66.4, long side along Y, the right plate in front and the left behind.
- **Zero:** XY0 at the footprint's front-left corner, placed on any clean part of a 2.0 plate. Z0 on top.
- **Holding:** tape only. Every cut stays 1.0 inside the footprint (`--edge` changes that).
- **T1:** the eight holes, a helix at r 0.1125, 0.1 a turn.
- **T3:** the four countersinks, at tips 0.5, 0.85, 1.15 and 1.45 on an orbit of r 1.65, reaching Ø6.3 at the face.
- **T1 again:** the outlines last. Each is roughed to −1.0, then 0.25 steps over both, then one finishing lap each.

**Checks** (`check_side_plates.json`): no rapids low; nothing past the footprint margin; T1 never into a plate; the
holes and outlines cut through all round; T3 only on its orbit, no deeper than 1.45 (its edge is 1.54); the countersink
Ø6.3 at the face as designed.

## Not covered

- The oak parts.
- Deburring: the outline edges will have a light burr. Run a file or a T3 pass over them by hand.

**2026-12-10: the side plates are on hold.** A one-piece 10 mm 6061 wing mount per side is replacing them (the wing
session). Don't run `nc/side_plates/` until the new mount's program replaces it.
