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
plate program is byte-identical to the one sent. *(Superseded 2026-12-13: cam plate 0's holes are 3.0 and nothing is
tapped; see "Left cam plates, 2026-12-13" below.)*

**Left cam plates: GO** (the wing session, 2026-12-09: the independent check agrees unanimously that the cam plates are
final as cut, the left set included). Notes from that check:
- The 3.4 bolt holes in plates 1 and 2 are a near-plunge helix with T1. Look at them on the right middle and lower plates
  first.
- Keep clamps well under Z20 over the stock: the first XY rapid after each tool change runs at Z20.
- Drill cam plate 0's two holes square, on a drill press if possible. More than about 0.2 off and the bolts bear
  on plates 1 and 2's 3.4 holes. *(2026-12-13: the holes are **3.0, no tap**, since Kai's list of 2026-12-10; the
  right set as cut has T2 marks there: drill them 3.0 by hand. The new left builds bore them with T9.)*

## Left cam plates, 2026-12-13: not cut yet, three new builds

Kai, 2026-12-13: "I only had one set instead of two" (the cam plates). The MakeraStudio logs show the **right** set ran
(`nc/plate70x160_right_cams_corner/`); the left file `nc/plate88x180_left_cams_corner/` was opened but never uploaded or
played. So the left set is still to cut.

**Still today's design.** Rebuilt from today's STEPs (exported 2026-12-13, 06:50) with the 12-09 options, both the
right file as cut and the 12-09 left file come out byte-identical. Each left plate is its right plate mirrored in X:
same area, symmetric difference 0 mm², holes mirrored. Plate 0's two holes are **3.0** in the CAD (`W.PIN_HOLE_M3`,
the stack bolts' shanks drive plate 0); plates 1 and 2 keep 3.4 clear.

**Plate 0's 3.0 holes are now cut in the program** (`cams_nc.py --hole3 bore`, the default from today). T1 (3.175) is
too big for a 3.0 hole, and a 3.0 corn plunging aluminium is a drill's job, not a router's. So **T9, the 2.0 corn,
bores each hole with the B program's very light helix**: orbit r 0.5, 0.05 a turn, F150, 12,000 rpm, through to −2.15,
a full turn at the bottom. That's about 0.3 mm³/s, chip room 0.5 a side, air blast on. **Chip lifts (2026-12-13,
afternoon):** every 0.5 of depth (at −0.5, −1.0, −1.5 and −2.0, not at the bottom) T9 moves in to the hole's middle, goes
straight up out of it (G0 Z1), feeds back down the open bore at F200 to 0.2 over the depth it left, then out onto the
orbit at F150 and on round, the way `../wing_base_stack/stack_nc.py` bores its 2.2 holes. About 75 s a hole. T9 goes
first, while the stock is whole; then T1 as before. **The T1 moves of every file are the 12-09 left program's**; the
only other change is after each M6: the bare `G0 Z20` is gone and the first move is `G0 X.. Y.. Z20`, so nothing moves
in Z over the tool setter before the first XY move. Check the holes with an M3 bolt: they should be a close slide fit on the shank. If one is tight, run a 3.0
drill through by hand. If T9 is missing or you'd rather not risk it, rebuild with `--hole3 mark`: T2 marks them
0.6 deep, and you drill 3.0 by hand. **No program taps or thread-mills anything now.** `cams_nc.py` no longer writes
program B; the old `*_B_OPTIONAL_pilots_threads_T9_T17.cnc` files are stale. Don't run them.

| Build | Stock, X × Y | Files (`nc/<build>/`) | Clamps | Time (estimator) |
|---|---|---|---|---|
| `plate88x180_left_cams_corner_1213` | 88.6 × 180 (the 88.8 too), long along Y | `…_ALL_IN_ONE_holes3_slots_outlines_T9_T1.cnc`, or `…_A_holes3_bores_slots_T9_T1.cnc` then `…_C_outlines_LAST_T1.cnc` | tape; clamps only at X ≥ 51 or Y ≥ 131 | ALL 15 min + 2 tool changes (A 7 + 2, C 8 + 1) |
| `plate64x130_left_cams_corner` | 64 × 130, long along Y | the same three | tape; a clamp only in the side strip X 51–64 | the same |
| `plate130x64_left_cams_corner` | 130 × 64, long along X | the same three | tape; a clamp only in the back strip Y 51–64 | the same |

- **The least stock** (tape, every cut 1.5 inside every edge, as the corner packs): **49.2 × 129.3**, the three plates
  in one row along Y. The narrowest is 45.3 × 140.1; two across needs 89.4 × 88.2. Use 50 × 130 or more.
- **The 88.6 and 64 × 130 files cut exactly the same moves** (only the header differs). Both run on any stock from
  49.2 × 129.3 up, lying long along Y with XY0 at its front-left corner. The cuts stop at X 47.7 and Y 127.7.
- **The 130 × 64 file** is the same pack turned a quarter: plates along X, the cuts stop at X 127.7 and Y 47.7.
- **Zero:** Z0 on the stock's top, XY0 at its front-left corner. X-Fasten tape under the whole stock on a flat
  sacrificial board: through cuts go 0.15 into it.
- **Tools, in order:** T9 (2.0 corn, plate 0's 3.0 holes), then T1 (3.175 O-flute: the 3.4 holes, cam slots, guide
  slots, then the outlines last).
- **Thickness:** built for 2.0. Measure the stock: 1.95–2.05 is fine. Outside that, rebuild with `--thick`.
- **By hand:** deburr the outlines; try an M3 shank in each 3.0 hole.
- **Checks** (`check_<build>.json`, all three clean): no XY rapid below Z2; nothing past the 1.5 edge margin; T1
  never into a plate, every slot, 3.4 hole and outline through all round (worst 0.004); T9 never off its own orbit,
  the 3.0 holes through all round (0.001); no deeper than −2.15; plates 9.25 apart. The text rules (one plain comment
  at a line's end, no `;` or brackets inside, F ≤ 1200, Z feed ≤ 200, S ≤ 13000, after M6 no Z move before the first
  XY move and that move at Z20, first descent into the stock a feed, no rapid down below Z1) are now read off every
  posted file by `cams_nc.py` itself (`text_rules` in each check) and pass on all nine files. The headers' lists now
  use commas: `cams_nc.py` writes no `;` in comments. Rebuilt 2026-12-13 ~13:20 with the chip lifts; the files before
  them are in `superseded/nc_2026-12-13_before_chip_lifts/`.

```bash
P="left leading,left middle,left lower"
~/.local/share/crown-cad/bin/python -I cams_nc.py --plates "$P" --sheet 64 130 --corner --clamp tape --edge 1.5 --end 1.5 --name plate64x130_left_cams_corner
~/.local/share/crown-cad/bin/python -I cams_nc.py --plates "$P" --sheet 130 64 --corner --clamp tape --edge 1.5 --end 1.5 --name plate130x64_left_cams_corner
~/.local/share/crown-cad/bin/python -I cams_nc.py --plates "$P" --sheet 88.6 180 --corner --clamp tape --edge 1.5 --end 1.5 --name plate88x180_left_cams_corner_1213
```

## 2 mm offcuts, 2026-12-13: the left cam plates on the 60 x 100 and the L

**Status, 2026-12-13 (afternoon, the cams review): cleared to run,** these two files and the three 12-13 left builds
above. **Chip lifts: done** (~13:20, on mains): the 60 x 100 file's T9 3.0 bores come out every 0.5, as above ("Left
cam plates, 2026-12-13"). All five builds were rebuilt from the unchanged `cams_nc.py` into scratch and came out
byte-identical, every `check_<build>.json` clean. **The heightmap check is done:** `hmap_check.py <build>` (its own
G-code parser and a 0.025 grid cutter sweep, results in `hmap_<build>.json`) passes on all 15 files (A, C and ALL of
each build): no cutter centre in a plate, worst wall error 0.0035 (guide slot) and 0.0004 or less elsewhere, every
slot, hole and outline through all round, each plate freed as one island after ALL and still attached after A, every
cut 1.5 or more inside the stock (the L's own outline on the L), 4 lifts in each 3.0 hole, and the text rules clean.
The placed plates are the STEP faces moved without mirroring (same area, hole spacing and handedness). Still for Kai
at the machine: measure the L (the cuts need the foot 44.1 deep and 45.9 along X at least) and the thickness.

Kai, 2026-12-13: "with the 2 mil aluminium ... I've got one plate size which is a 60 by 100 ... It's kind of L-shaped.
The thin part of the L is 28mm, and then the bottom of the L is 46 wide, and then 70 across, and then the height of the
thinner bit is 128 ... Use the offcuts first ... Make sure to drill holes. Just do it conservatively with a corn mill."
The three left cam plates go on the two offcuts. The two 100 × 100 blanks stay spare: the 2 mm base plate layers
they were kept for are printed instead (Kai, 2026-12-13; `../wing_base_stack/README.md`, same heading, has their files). The builds above (64 × 130, 130 × 64, 88 × 180) stay valid for those
stocks; these two are for what he has. The moves are the same generator and settings as the 12-13 left builds: T9 bores
plate 0's two 3.0 (r 0.5 helix, 0.05 a turn, F150, out every 0.5 for the chips), T1 everything else, outlines last. Tape under all of it.

**Reading of the L (check it):** one leg 28 wide and 128 tall overall; the foot 70 across and 46 tall. Outline from XY0:
(0,0) (70,0) (70,46) (28,46) (28,128) (0,128). Lay it **foot at the front, 70 along X, the leg rising at the left**; XY0
is the L's outer corner under the leg (front-left of the foot), Z0 its top. Only the foot is cut: the cuts stay in X 0
to 44.4, Y 0 to 42.6, so a foot that is really 44.1 deep or more still works, and the same file runs with the L turned
over so the leg rises on the right (XY0 still the foot's front-left corner; clamp on the leg then, not at X 47 up). No
outstanding 2 mm part fits the 28-wide leg (the cam plates are 34 and more), so the leg is the clamp place and stays a
28 × 82 offcut.

| piece | parts | files (`nc/<build>/`) | clamps | time (estimator) |
|---|---|---|---|---|
| 60 × 100, long along Y | left leading (plate 0, the two 3.0 bored by T9) and left middle | `plate60x100_left_leading_middle_cams/…_ALL_IN_ONE_holes3_slots_outlines_T9_T1.cnc`, or `…_A_…T9_T1` then `…_C_outlines_LAST_T1` | tape; clamps only at X ≥ 51 or Y ≥ 90 | ALL 11 min + 2 tool changes |
| the L | left lower | `L70x46x128_left_lower_cam/…_ALL_IN_ONE_slots_outlines_T1.cnc`, or `…_A_bores_slots_T1` then `…_C_outlines_LAST_T1` | tape; clamps on the leg (Y ≥ 46) or the foot's far end (X ≥ 47) | ALL 4 min + 1 tool change |

Pictures `sheet_plate60x100_left_leading_middle_cams.png`, `sheet_L70x46x128_left_lower_cam.png` (the L drawn true,
clamp zones orange); checks `check_<build>.json`, both clean: everything through all round, T1 never into a plate, T9 on
its own orbit, and on the L every cutter edge at least 1.55 inside the L's own outline (`stock_outline_least_margin`).
Why this split: the leading plate needs 50 × 46 on its own and the L's foot is 46 deep, so it can't go there; the lower
plate needs 47 × 45. Two plates on the 60 × 100 need 39.5 × 78.4 of it.

`cams_nc.py --stock-poly "x,y x,y ..."` (new 2026-12-13): a stock that is not a rectangle, given by its corners from XY0.
`--sheet` defaults to its bounding box, the nest is unchanged, and the check fails any cut within `--edge` of the outline.
The picture draws the outline and the clamp zones (the stock past where the cuts stop, + 3).

```bash
~/.local/share/crown-cad/bin/python -I cams_nc.py --plates "left leading,left middle" --sheet 60 100 --corner --clamp tape --edge 1.5 --end 1.5 --name plate60x100_left_leading_middle_cams
~/.local/share/crown-cad/bin/python -I cams_nc.py --plates "left lower" --stock-poly "0,0 70,0 70,46 28,46 28,128 0,128" --corner --clamp tape --edge 1.5 --end 1.5 --name L70x46x128_left_lower_cam
```

## Cut so far (Kai's word, newest first)

| Blade | Stock | Programs | State |
|---|---|---|---|
| **left cam plates** (leading, middle, lower) | 64 × 130, 88.6 × 180 or 130 × 64 | `nc/plate64x130_left_cams_corner/` or the others in "Left cam plates, 2026-12-13" | **not cut** (2026-12-13: built fresh; the 12-09 left file was never run) |
| right cam plates (leading, middle, lower) | 70 × 160 | `nc/plate70x160_right_cams_corner/` | done (MakeraStudio logs; plate 0's holes are T2 marks: drill 3.0 by hand, no tap) |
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
mm³). They are built for the 88.6, packed into the corner: `nc/plate88x180_left_cams_corner/` (the same file fits the 88.8; never run, and its T2 marks and program B date from the 2.5 tap pilots: use `nc/plate88x180_left_cams_corner_1213/` instead, 2026-12-13). The cuts stop at X 47.7 and Y 127.7, so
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
  they need about 136 × 64 with clamps front and back (parts 120.2 × 39.4), or another 160 × 70. *(2026-12-13: on tape and corner-packed they need only 49.2 × 129.3; see "Left cam plates, 2026-12-13".)*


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

**Output:** `nc/<name>/<name>_{A,C,ALL_IN_ONE}…cnc` (no B since 2026-12-13), `sheet_<name>.png` and `check_<name>.json`. The nest takes about
10 s: a bottom-left fill trying each plate's four quarter turns.

**What each plate has, and how it is cut (all T1, the 3.175 O-flute, unless noted):**
- **Plate 0's bolt holes (the leading plates):** two Ø3.0, a close fit on the stack bolts' shanks, **never tapped**
  (2026-12-13; they were 2.5 tap pilots until Kai's no-taps list of 2026-12-10).
  - `--hole3 bore` (default): T9 bores them first, a helix r 0.5, 0.05 a turn, F150, out of the hole every 0.5 for the
    chips (2026-12-13).
  - `--hole3 mark`: T2 marks them 0.6 deep instead; drill 3.0 by hand.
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
- **A:** T9 bores plate 0's 3.0 holes (or T2 marks them), only if a leading plate is on the stock; then T1 does the
  holes and slots.
- **B:** no longer written (2026-12-13): nothing is threaded.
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

## Left lower cam plate, zero on the part (2026-12-13)

Kai asked for the lower plate "anchored to the bottom left corner", the same way as the second cassette clamp
(`../wing_alu5/README.md`, "Zero on the part"). `nc/left_lower_cam_zero_on_part/` is `L70x46x128_left_lower_cam`'s
ALL_IN_ONE file with every X and Y moved by −4.875 −4.875, made by `../wing_alu5/shift_origin.py`. XY0 is then the front-left corner of the
plate's own box, which is 36.2 × 34.4. The moves were checked word for word against the original. The cuts reach 3.4
past the box on every side. Only the box has to be on metal.
Kai then said he still wants the gap for the contour, just not centred. That is the original corner layout, so
`nc/left_lower_cam_corner_any_stock/` is the L file with only its header rewritten for any piece at least 45 × 43. The moves are identical.
Use that one; the zero-on-part file stays only as an option.
