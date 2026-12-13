# Wing arm A3: the two 3 mm 6061 layers per wing (2026-12-13), NOT BUILT YET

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
