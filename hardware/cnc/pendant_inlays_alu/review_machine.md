# Review: machine safety and cutting, pendant inlays design D (2026-12-13)

Independent review of `nc/pendant_inlays_D_ALL_IN_ONE.cnc` and the six `nc/restart/` files, through one lens: machine
safety and cutting. I wrote my own parser for these checks and did not use `inlays_check.py`. The scripts are in this
session's scratchpad: `rev_parse.py`, `rev_restart.py`, `rev_more.py` and `rev_geom.py`. No program or script was
edited.

**Verdict: no blockers.** On the machine the moves are safe: no rapid goes into metal, nothing reaches a clamp, the M6
rule and every text rule hold, and the loads match Kai's 2 mm history. Fix three things before Kai runs it. All three
are in the recovery paths and the header, not in the cutting moves:

1. The restart headers tell Kai to re-set XY0, but both "run it again in place" recoveries need XY left alone.
2. The holes stop at −2.15 while the outlines go to −2.6, so a paper touch-off on a slightly thick sheet can leave a
   skin in the hole.
3. The header doesn't say how to touch off Z, and two features have no margin left for a zero that sits high.

## What I checked, and what passed

| Check | Result |
| --- | --- |
| Comments | Every comment is one plain `( )` at the end of its line, with no `;` and no bracket inside. This holds for all 7 files (1221 lines in the main program). |
| After each M6 | The first motion is `G0 X.. Y.. Z20`, with no Z-only move before it. Checked at lines 30 and 856, and line 30 in each restart. |
| Rapids | Every XY rapid runs at Z2 or Z20. Every rapid going down stops at Z1 or higher. No G0 runs below Z1 except straight lifts. |
| First descents | Every descent into metal is a G1. There are 24 T2 plunges from Z1 to −0.2 at F200, and 48 T2 plunges below 0 in all, each 0.2 or less. T1 always comes down at F200, onto Z0.5 in air or 0.2 over its own cut floor. |
| Limits | The feeds used are 200, 250, 350, 490, 500, 520, 1190 and 1200. Every pure-Z feed is F200. The Z component of every G1, G2 and G3 is 600 or less. S is 12000 or 10000. |
| Arcs | 364 arcs. The radius at each end agrees to 0.002. The shortest that is not a full circle is 0.236 (the r 0.15 lead arcs). The 56 full circles are the hole helices, the same `G3 X=start I..` form that the wing_blades bores already ran on the Z1. |
| Restarts | Each file's moves, feeds, spindle speeds and tools match the main program from its section to the end. The only difference is that the first rapid is at Z20 instead of Z2, as intended. Sections 2–6 restart with `S12000`; section 7 restarts with `S10000`. |
| T1 vs the inlays | No T1 centre at Z<0 comes nearer either outline than 1.5875, apart from inside the hole (sampled every 0.01). The roughing runs at R+0.15 (outline offset 1.7375, corner radius 3.7375). The finishing lap runs at R (1.5875, corner radius 3.5875). Both are exact for 38.541 × 13.445 and 38.541 × 12.941. |
| Clamp zone | T1 centres stay within X 2.94–44.95 and Y 2.94–42.00, so the cutter stops at X 46.54 and Y 43.59, 3.06 short of 49.6 / 46.6. The collet nut (Ø16, 20 over the tip) is 17.4 over the sheet at Z−2.6, or 16.9 with the zero 0.5 low. Clamps of 15 or less clear it. |
| Zero off | XY ±0.5: the cuts stay 0.85 or more inside the front and left edges, and 2.56 or more short of the clamp line. Z 0.5 low: the rapids clear by 0.5. Z 0.5 high with the sheet 2.05: the sheet's underside is at program −2.55 and the flat lap is at −2.6, so both inlays come free with 0.05 to spare. This is an exact geometric check, not a grid. |
| T1 loads | Roughing at 0.5 × 3.175 × (490/12000) is 0.065 mm³ a spindle turn. Helix: 0.1 a turn × π·3.165² is 3.15 mm³ for each 476 spindle turns, 0.0066 mm³ a turn; the chip at the wall is 0.0208 × 2.006 = 0.042. Finishing: 0.15 × 2.0 × 0.12 is 0.036 mm³ a turn, and the chip after thinning is 0.051. These are Kai's own blade and cam-plate numbers (`blades_nc.py`: F_SLOT 500, 0.5 laps, F_FIN 1200, S_FIN 10000). |
| Climb | The outside laps run clockwise (G2 corners). The helices are G3. The entry and exit arcs are tangent to the lap. |
| Freed inlays | Each inlay comes free on its −2.15 lap. The later laps keep the bit's edge 0.15 off the wall. The waste stays one frame, with a 2.55 web between the inlays. The hole discs are milled away completely. |
| Time | 10.6 min of motion at rapids 1200 and Z 600, plus 2 tool changes, comes to about 12.6. That matches the header. |

The 2026-12-13 spindle alarms were in oak at 0.4–0.8 mm³ a turn. The heaviest T1 move here is 0.066. The bits that
broke (T4, T5) are not in this program.

## Findings

### MAJOR 1: the restart headers say "set XY0 again", but the two in-place recoveries need XY untouched

- The main header's line 11 gives two recoveries to run after the last lap, with the inlays already free on the tape:
  - metal in a hole: `restart/from_section3_holes.cnc`;
  - an inlay more than 0.02 big: rebuild with `--fin-offset`, then `restart/from_section7_finishing.cnc` "on the same
    zero".
- Line 2 of every restart file says: "set XY0 again on the front-left corner of the blank and Z0 on the sheet top".
- Kai has no probe, so XY0 is set by eye. The writer's own audit allows ±0.5 for that.
- Reproduction: re-set XY0 0.3 off in X, then run `from_section3_holes.cnc`. The section 4 roughing lap (centre at
  outline + 1.7375) cuts 0.15 into one end of each freed inlay, at 0.5 a lap. The section 7 lap then cuts 0.3 into
  that end at full depth, on parts that only the tape is holding. Both inlays are spoiled, short by 0.3 at one end.
- Line 11 of the main header also says that "all after the holes cuts again in air". That is not quite true:
  - The 0.35 of aluminium left in each hole is bored in a freed inlay.
  - The freeing and finishing laps cut 0.5 deeper into the tape and board.
- Fix:
  - Give the recoveries their own files with a header that says "do NOT touch XY0; re-touch Z only (holes), or touch
    nothing (fin-offset)".
  - Make the hole recovery the holes only (section 3 alone), not everything after it.
  - Keep "set XY0 again" only in the after-a-power-cut wording, as a condition.

### MAJOR 2: the holes stop at −2.15 while the outlines go to −2.6, which leaves 0.02 to 0.15 of margin against Kai's paper touch-off

- The helix ends at Z−2.15 (lines 902 and 952). That is 0.15 under a 2.00 sheet.
- Kai touches Z0 off with paper (wing_alu5, wing_arm3 and wing_blades headers). The pad_caps review notes that this
  sets the zero high by the paper's thickness, about 0.08 to 0.1.
- The header accepts a sheet up to 2.03 without a rebuild. A 2.03 sheet with a 0.1 paper zero leaves 0.02 of margin.
- A zero 0.15 high leaves a skin, and the writer's own case shows the hole blind by 0.35 at 0.5 high (check.json,
  "Z 0.5 high").
- The skin is only found after the inlays are free (header line 11). The only fix offered then is the restart in
  Major 1.
- The outlines were deepened to −2.6 for exactly this rule. The holes were left at the brief's −2.15.
- Fix: bore the holes to the same depth as the flat lap (−2.6, `--sheet`-scaled). That is one more chip lift and 4.5
  more turns a hole, about +0.5 min. Then drop the "look for tape, re-run from section 3" step. Going into the board
  costs nothing, as the outlines already do.

### MAJOR 3: the header doesn't say how to touch off, and the limbs and ray tips have no margin for a high zero

- The header says only "Touch off Z0 on the sheet top at X24 Y22.7".
- The README's depth rule is met exactly: the limbs and ray tips are 0.20 as cut, and 0.15 after 0.05 of sanding.
- A paper touch-off left uncorrected engraves everything about 0.1 shallower:
  - limbs and ray tips 0.10, then 0.05 after sanding, a third of the rule;
  - shadings 0.35.
- Fix, either of:
  - a header line such as "touch off with paper, then set Z0 that paper thickness lower (jog down 0.1 and zero)";
  - build in a paper allowance and say so.

### MINOR 4: the T1-only restarts carry the full program's T2 start lines

- `from_section3` to `from_section7`, lines 9–10, read: "AT THE START: T2, the 30 deg V-bit ... Touch off Z0" and "AT
  THE TOOL CHANGE TO T1".
- These files begin with `T1M6`, and their line 1 says "Tools T1, 1 tool load".
- Kai could load T2, only to have M6 ask for T1, or follow the wrong touch-off note.
- Fix: write a start line for each restart that names its own first tool.

### MINOR 5: the first freeing lap on each inlay takes 0.5, not "0.25 or less"

- The comment at line 1026 and the README say "laps of 0.25 or less from Z-1.5". But the roughing ends on its ramp
  with no flat lap, so the floor just past the seam is still −1.0.
- So the −1.75 lap's bite is 0.5 − 0.25·s/L: 0.5 at the seam, falling to 0.25.
- At F500 (lines 1033–1034 and 1046–1047) that is 0.0661 mm³ a turn. The writer slowed the identical roughing bites to
  F490 for the same 0.066 cap, but not these.
- The load is harmless. The text, and the "at most 0.0659" claim, are wrong.
- Fix: correct the comment and the README, or run these first segments at F490.

### MINOR 6: the clamp line in the CAD README still disagrees with the program

- `hardware/cad/pendant/inlays/README.md` line 204 says "Clamp only at X ≥ 49.4 or Y ≥ 46.4".
- The program, the sheet and this README say 49.6 / 46.6.
- The cutter stops at 46.54, so 49.4 is still 2.9 clear and this is not a hazard. But two numbers for one setup is
  what a reader trips on.
- Fix: one line in the CAD README pointing at the program's numbers.

## Notes, not findings

- **With the zero 0.5 low, the program is safe for rapids but not for load.**
  - The first roughing lap takes up to 1.0 (0.5 at the seam growing to 1.0), about 0.13 mm³ a turn, twice the cap.
  - Each T2 feature's first level goes 0.7 into virgin metal.
  - The rule only asks about rapids and freeing, and a low zero is unlikely with paper. If Kai ever sees the T2 plunge
    go deep, feed-hold and re-touch.
- **Chips.** The channel is one bit wide (3.175) to Z−2.6 until the finishing lap opens it to 3.325. That is how the
  blades and cam plates were cut on tape, with air. Keep the air on and the fluid off, as the header says.
- **Fit.** The fit depends on T1's real diameter and how far it deflects at 20 out: the finishing lap engages the full
  2.0 at fz 0.12. Calipering before peeling is the right check, and the oversize recovery is sound, as long as
  Finding 1 is fixed.
