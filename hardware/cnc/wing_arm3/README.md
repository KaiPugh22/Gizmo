# Wing arm A3: the two 3 mm 6061 layers per wing (2026-12-13), programs built and reviewed, CLEARED TO RUN, not run yet

## Status, 2026-12-13, after the independent review: CLEARED TO RUN

The posted programs were reviewed independently. Two findings, both minor, both in the header text only:

1. **Clamp squares were rounded up to whole mm**, so "every cut stays 3.0 off them" was not true (2.6 at worst).
   `run()` now writes them as measured, on the 0.5 grid: both front-left X0..12 Y0..12, front-right X78.5..86
   Y0..7.5, back-left X0..7.5 Y92.5..100, back-right X78.5..86 Y92.5..100; right X0..11.5 Y0..11.5, X78..86 Y0..8,
   X0..8 Y46..54, X74.5..86 Y42.5..54; left X0..11.5 Y0..11.5, X74.5..86 Y0..11.5, X0..8 Y46..54, X78..86 Y46..54.
   An exact distance check from every cutting point's tool edge: each square is 3.28 or more off a cut (3.30 / 3.31
   / 3.31 / 3.31 on both), so still 2.8 clear with the zero 0.5 off.
2. **The 3.4 holes are T9, where the skill's 2026-12-13 rule says T1 helix for 3.4 and up.** Kept on purpose, and the
   T9 line in each header now says so: T9 is already loaded for the windows, and its helix orbits r 0.70 (0.05 a
   turn, F150, a lift every 0.5), far more chip room than T1 would get in a 3.4 hole (orbit 0.11). Kai can still
   ask for T1 helixes instead.

Rebuilt `both right left`: every motion line is byte-identical to before (only header comments changed; backups in
`superseded/nc_2026-12-13_before_review2_fix/`), every check passes, and the separate rule read of all nine files
is clean (comments, Z feed 600 max, F 1200, S 12000, the first XY rapid after each M6 carries Z20, no rapid below
Z0.3). **Cleared to run.** T9 clearing the nut windows is its first job in 6061 here, so cut the one-wing `right`
job first and watch the first window; if it squeals, feed-hold.

## Status, 2026-12-13, third run (on mains): the M6 fix, the gear checks, BUILD-PLAN

- **After every M6 nothing moves in Z before the first XY move.** The writer's bare `G0 Z20` after each tool change is
  gone: `xy_first_after_m6()` in `finish()` drops it and the first XY rapid carries it (`G0 X.. Y.. Z20.0`), as
  `wing_oak/oak_nc.py` does. It refuses a first XY move that isn't a plain G0, and `finish()` asserts every M6 got one.
  `prog_rules` now fails ANY Z word between an M6 and the first X/Y word, not only a downward one. The A + C = ALL
  compare leaves that carried Z off (C has a tool change where ALL has none).
- Rebuilt `both right left`: every check passes again, all three jobs (rules: Z feed max 600, F max 1200, S max 12000;
  A + C = ALL; no gouge, all through; walls 0.0035 worst; web 2.55; clamp corners as below; zero-off audit clean).
  An independent read of all nine files also found: one plain comment per line at its end, no `;` or brackets, no
  rapid below Z0.3, the first XY rapid after each M6 carries Z20.
- **Gear print checks (a)-(e) done, all pass, nothing re-sliced:** `../../print/arm_gear_1213/README.md`, "Open checks
  (a)-(e), 2026-12-13". The card copy `print/card_1210/ARM_GEAR.gcode.3mf` is byte-identical to the sliced file.
- **BUILD-PLAN** has the arm row (§2) and the fasteners (§9). The arm can't share the tops' 100 x 100 x 3: re-tried
  against the tops100 interlock with the posted outlines and channels (36.2 x 41.2 per layer), every 5°, flipped or not,
  even with no clamp spots and 0.5 margins: no single layer fits. So the arm needs its own 3 mm piece.
- Still open: **the independent review of the posted programs.** Don't cut before it.

## Status, 2026-12-13, second run (stopped at the 10 % battery floor)

`arm3_nc.py both right left` now runs and every check in it passes for all three jobs (`check_<job>.json`,
`sheet_<job>.png`). The programs are in `nc/<job>/`. **They have not had an independent review of the posted G-code
yet, and the stream stopped at 10 % battery before the gear-print checks (below) and BUILD-PLAN.** Don't cut until
the review is done.

**Jobs and blanks (3 mm 6061, the +y face up):**
- `both`: **86 x 100** (was 86 x 96: that left only 7.0 clamp corners), about 115 min plus 3 tool loads.
- `right` or `left`: 86 x 54 each, about 57 min plus 3 tool loads. X is the long side here, because the two layers
  sit side by side.
- Clamp corner squares, 3 clear of every cut: both 12.0 / 7.5 / 7.5 / 7.5; right 11.5 / 8.0 / 8.0 / 11.5; left 11.5 /
  11.5 / 8.0 / 8.0 (front-left, front-right, back-left, back-right). The headers give each as X..Y ranges.
- **Stock:** BUILD-PLAN's only listed 3 mm plate is the 100 x 100 earmarked for the two base-plate tops
  (`wing_base_stack` tops100). The tops fill it; the biggest rectangle left is 49.9 x 28.5, and one arm layer
  needs about 36 x 41 with its channel. So **the arm layers can't come out of that plate as well**. They need another
  3 mm piece (Kai has said he has more 3 mm; size not recorded).

**What changed since the unrun draft (Kai, 2026-12-13: "Make sure to drill holes. Just do it conservatively with a
corn mill"):**
- T9 (2.0 corn) in 6061 is now approved, conservatively. Every T9 cut uses the cam plates' numbers: 0.05 a turn or
  lap, F150, 12000 rpm, a chip lift out every 0.5 deep (the skill's 2026-12-13 entry). Holes: helix r 0.7.
- **The R 1.0 corners (review point 2): fixed in the CAM, not the design.**
  - The window and hex corners stay R 1.0 = T9's radius. The square nut's corners rest on them, so a bigger radius
    would move the nut.
  - Clearing: T9 ramps round a loop 0.05 in from the wall, 0.05 a lap at F150, so it never slots more than 0.05 deep.
  - Finishing: one wall pass at the drawn size, so 0.05 radial (about 0.07 in a corner), 0.5 a lap at F150.
    **F75 within 0.4 of every corner**, where the cutter wraps the R 1.0.
  - The L1 window + neck has its own clearing loop (`notch_rough`). The old loop would have left an island in the
    middle of each window.
- **Layout:**
  - The right L2 is turned half a turn, so its round hub faces a clamp corner instead of its square top corner. The
    left L2 is the mirror, so it already does.
  - In the one-wing jobs, each part is moved 2 in from the edge its hub faces.
  - The gap stays 9.2, so the least web between channels is 2.55.
- **First-run bugs fixed:**
  - The header rewrite emptied every program.
  - The countersink report crashed.
  - "A + C equals ALL" compared tool-change blocks. It now compares the moves, and the outline order is fixed, so
    they match.
  - The checks' masks read a pixel deep, which showed false gouges on L2's deburr band and on diagonal edges. They
    now use exact distances.
  - The STEP draws each R 1.0 as six chords, which sit 0.0086 inside the arc and add up to 0.071 mm2 on L1. The
    checks now use the true arcs.

**Checks (all three jobs pass):**
- Rules:
  - comments OK;
  - Z feed max 600;
  - F max 1200, S max 12000;
  - nothing goes down after M6 before an XY move.
- A + C moves equal ALL.
- Travel check.
- Height-map sim:
  - no gouge;
  - everything through in the openings and round the outlines;
  - L2 deburr 0.30 at the edge.
- Every wall is cut at its radius all round: worst 0.0035 (T1 outline), 0.0002 (T9).
- Tool clearance: neither T1 nor T9 comes inside its radius of a part.
- Zero-off audit (XY +-0.5, Z 0.5 low): passes. The only accepted touch is the clamps_3mm one: with Z0 0.5 low,
  T3's shank touches a countersink rim by 0.006.

**Still open:**
1. An independent review of the posted programs.
2. The gear print in `hardware/print/arm_gear_1213/`: its README's checks (a)-(e) were not done. They are the left
   gear as a true mirror, the ring-to-tip gaps, tree-support bases on tooth tops, the stub overhang and the Studio
   object positions. The card copy ARM_GEAR in `print/card_1210/` was not done either.
3. BUILD-PLAN: add a row for the arm stock (3 mm, 86 x 100 or 2 x 86 x 54) and the fasteners (2 DIN 562 square
   nuts, 1 M3 hex nut, 2 M3 x 10 countersunk, 2 inserts per wing).

The draft README follows, kept for its reasoning. Where it differs from the status above, the status above is
current.

## (Draft README, 2026-12-13, before the first run)

Status, 2026-12-13: **`arm3_nc.py` is written but has never been run. There are no programs here yet. Nothing in
`nc/` is fit to cut.** The run was stopped because the Mac was on battery below 10 %, as the brief requires.

The design is `hardware/cad/wings/whatif/arm_metal_2026-12-13/A3_3mm_sheet` (README, parts.json, the cut-pose STEPs).

## What the script will do once it runs (on mains power)

    ~/.local/share/crown-cad/bin/python -I arm3_nc.py both right left

- **Jobs:**
  - `both`: both wings, 86 x 96;
  - `right`: the right wing, 86 x 54;
  - `left`: the left wing, 86 x 54. The left wing uses the same L1 and `arm_L2_left_3mm_cut_pose`.
- **Layout.** Parts sit as in the design (cut pose, not turned), but 9.2 apart, bbox to bbox, instead of 7. That leaves
  a 2.55 web between the two T1 channels, where 7 left only 0.35. The waste then stays one piece. The rest of the
  blank's width goes to the margins (about 9).
- **One setup, the +y face up.** XY0 is the front-left corner. Z0 is the top, touched off with paper. Tape under the
  whole sheet, plus clamps in the corner squares. The check measures the corners (3 clear of every cut, clamps no
  taller than 14) and writes them into the headers.
- **Order, one feature at a time, part by part:**
  1. T9 does each part's 3.4 holes. Each is a helix: r 0.7, 0.05 a turn, F150, a lift every 1.0. These are the cam
     plates' and the blades' T9 numbers.
  2. T9 then cuts the square-nut windows, with L1's 3.6 necks run 1.2 past the top edge. L2's hex follows: a 3.4 bore
     in its middle first.
     - Each opening is cleared, so no slug comes loose. T9 ramps round a loop 0.1 in from the wall, 0.14 a lap at
       F300, about half the 2.0 corn's aluminium feed.
     - The walls are then cut from the top at the drawn size, 0.5 a lap. These are the 0.9-1.0 walls.
     - T9's path is exact. The drawn R 1.0 corners are T9's own radius, so its centre path has sharp corners. The
       windows and hex are fitted from the STEP's polygons, and the fitted corner radii are reported.
  3. T3 cuts L2's countersinks: 6.3 at the face, 1.45 deep, traced with alu5_lib.countersink.
  4. T3 then cuts the REQUIRED 0.3 x 45 deburr round L2's top outline: the tip 0.05 outside, 0.3 deep.
  5. T1 cuts the lightening windows. It ramps 0.5 a lap at F500, then does one climb lap at full depth (F1200,
     10000 rpm).
  6. T1 cuts the outlines last:
     - each part is channelled 0.5 a lap down to 1.0 over the tape;
     - its wall gets a finishing lap while that skin holds;
     - then the freeing laps run over all the parts at 0.25 a level, the last one 0.15 into the tape.
- **Files.** `nc/<job>/`: ALL_IN_ONE, plus A (T9, T3, T1 windows) and C (T1 outlines). `check_<job>.json` and
  `sheet_<job>.png` go beside this file.
- **Checks** (written, never run):
  - the house rules read off the posted text: comments, Z feed under 600, feed and rpm caps, nothing down after M6
    before an XY move;
  - A + C moves equal ALL;
  - the travel check;
  - a height-map run: no gouge (the chamfer and countersinks are allowed), everything through in the openings and
    round the outlines, the deburr depth measured;
  - T1 and T9 never within their radius of a part;
  - every wall cut at its radius all round;
  - T9 corners at R 1.0 or more, T1 corners at R 1.6 or more (from the STEP's own edges);
  - L1's window and neck reading matches the STEP (mm²);
  - the least web between channels;
  - the clamp corners;
  - the zero-off audit: alu5_lib.audit, XY +-0.5, Z 0.5 low. T3's shank touching the rim by under 0.05 with Z0 0.5 low
    is accepted, as on clamps_3mm.
- **Sheet.** It is built for 3.00, with through cuts at Z-3.15. As built it should run for 2.85 to 3.10; otherwise use
  `--thick`.

## Known open points before trusting it

- It has not been run even once, so expect first-run bugs.
- Nothing is verified yet: the T9 window-and-neck loop (`notch_loop`), the hex outline used by the checks
  (`hex_rounded`) and the PIL masks.
- `BUILD-PLAN.md` has not been updated: the 3 mm arm stock row and the fasteners are still to add.
- The gear print (`gear_print_pose.stl`, and the left one) has not been sliced.

## Review round 1 (2026-12-13): not acted on, battery at 5 %

The fix run after the independent review also stopped at once: `pmset -g batt` gave 5 % on battery, under the
brief's 10 % floor. Nothing was run or changed except this note. What the next run (on mains) has to settle:

1. **No programs exist** (confirmed: `nc/` is empty, `arm3_nc.py` md5 54d87070c648f06209dacff08bc0ef37 is unrun).
   Run the script, fix its first-run bugs, then send the posted G-code for review again.
2. **T9 in the R 1.0 corners** (from reading only, still to check). The drawn R 1.0 equals T9's radius, so the
   centre path turns sharp and the 2.0 corn wraps the whole corner at the 0.5-a-lap wall pass. Options: ask the
   design for R 1.2 or more on the window and hex corners so the path keeps an arc, or leave ~0.05 radial stock
   for a light last lap and slow the feed at the corners. Measure the 0.9-1.0 wall at the corners in the sim. The
   skill's preferences still say "no corn bit in aluminium (2026-12-11)"; Kai has to say T9 may go into 6061
   before this cuts.
3. **Unchecked numbers**: the T1 window full-depth lap at F1200 / S10000, the T9 hole lift every 1.0 (the cam
   plates' T9 holes have none), and the 9.2 gap in place of the design's 7. Compare F and S per tool with the
   alu5 and cam-plate programs that ran, and check the 2.55 web, the ~9 margins and the clamp corners in the sim.
