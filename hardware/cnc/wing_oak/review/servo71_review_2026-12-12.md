# Review: servo caps on the 71.5 x 137.3 x 20.5 blank (2026-12-12)

The question was whether these programs are safe and cut the right parts:

- `nc/servo_caps/servo_caps_TOP.cnc` (md5 af479cfc...)
- `nc/servo_caps/servo_caps_BOTTOM_page.cnc` (ffc85263...)
- `nc/servo_caps/servo_caps_BOTTOM_engrave.cnc` (f7c091f3...)
- `nc/servo_caps/servo_caps_BOTTOM_outline.cnc` (4325781e...)

I did not use the pipeline's checks. I wrote my own G-code reader and simulator and replayed the posted files in order: the top, then the page turn (X becomes 71.5 - X, Y unchanged), then page, engraving and outline. I compared the result with the STEPs.

**Verdict: I found nothing that crashes or scraps the parts.** I found eight smaller problems (headers, wording and one design risk), listed below.

## How I checked

- **Simulator**
  - Every column of the blank is stored as one interval of wood, [lo, hi], on a 0.05 mm grid. Side 1 lowers hi; side 2 raises lo, with X mirrored about 71.5. That is exact for 3-axis cuts from two sides.
  - T20 is a flat 3.175. The cut each move makes is worked out exactly from the segment, with Z changing linearly along it.
  - T2 is a 30-degree V.
  - G3 helices and full circles are split into chords of 0.05 or less.
- **Tested on a made-up program first.** A slot came out 3.2 wide on the 0.05 grid (3.175 expected), its ends were right to 0.01, and a pocket bore came out at exactly Ø8.5.
- **Two bugs in my own tools, both fixed before these results:**
  - My first version marked cells past a segment's ends as cut. It looked like a 0.2 overcut round the 8.5 bore, which was my error, not the program's.
  - My first plunge measure over-counted; I replaced it with the wood each move actually removes.
- **The STEPs**
  - `cap_servo.step` and `left/cap_servo_L.step` were turned into top and bottom height maps on the same grid.
  - I tried all eight ways a part could sit: turned +90 or -90, mirrored or not, upside down or not.
  - I cut the parts out of the simulated blank by their connected pieces.
- **Scripts and results:** `/private/tmp/claude-501/s/983004606397/scratchpad/servo71/review/`
  - `sim.py`: the G-code reader and simulator
  - `comps.py`: finds loose pieces
  - `stepmap.py` and `compare.py`: the STEP comparison
  - `zones.py`: clamp zones and support
  - runs: `run_eng`, `run_noeng`, `run_T20.3`, `run_T20.7`

## What holds (checked independently)

| Check | Result |
|---|---|
| Rapids near wood, straight lifts excluded | The least clearance is 0.80 in every file. I checked 444 rapids in TOP, 538 in page, 426 in engrave and 192 in outline. None is under 0.5, with or without the engraving, and none on a blank 20.3 or 20.7 thick. |
| Rapids over side 2's raw wood | None. Every rapid below Z1.0 stays at least 4.8 (bit edge) from the raw area, so a 0.5 XY error can't put one there. |
| Z rate | Nothing over 600. The F words of 601 to 1199 (451 in TOP, 2877 in page, 1042 in outline) are all on moves with XY travel, and their Z part stays at 600 or less. |
| XY rate | The highest F is 1200. |
| Plunges into wood | Every straight plunge that takes the bit's whole bottom into wood is at F360 (13 of them, all in the outline file). The steep moves at a Z rate near 600 only take part of the bottom into wood. |
| Comments | One (...) at the end of its line, nothing nested, no ';'. True of the 4 originals and all 74 files in `resume/`. No line with code in it is over 120 characters. |
| Arcs | Every end point agrees with its I J within 0.002. Full circles are given as start = end, which the Carvera's firmware runs as a full turn (it reads them that way; the 47 x 95 build also used them). |
| Tool changes | T20, T2, T20 in TOP; T20 in page; T2 in the engraving; T20 in the outline. These match the headers. |
| Support after the turn | After TOP, no cell of the blank is above the faced plane (highest 20.000 over the bed). 7842 of 9817 mm² rests on the tape. Each part has 685 mm² of its top face on the tape. Nothing on either side cuts below 1.6 over the tape. |
| Side 2's raw wood | 5102 mm² is uncut after page, engraving and outline. Nothing is cut within 3 of the touch-off spot X47.2 Y102.7 (the nearest cut is 5.53 away). |
| Clamp zones on side 2 (A, B) | No bit within 2.1 and no collet nut within 10.5, at any height. The nearest cut is 12.0 from each zone. |
| Clamp zones on side 1 (C to F) | C and E: the bit stays 0.5 above the zones' Z-1.0 tops. D and F: the nut stays 10.5 above their Z+9 tops. These match the HOLDING lines. |
| Loose pieces | One piece after TOP, after page and after the engraving. Exactly three after the outline: the frame and the two parts. No offcut or slug comes loose, and nothing frees early. |
| Skin held until the outline file | 2.0 at the median (least 1.885 on a few edge cells). On a blank 0.2 thinner: 1.8 (least 1.685). |
| Parts against the STEPs | Placed the way the build places them (turned +90, upright, not mirrored): nothing missing. Every other difference is at most 0.1 sideways at a wall (one or two cells of rounding) or a pilot hole you drill by hand. The mirrored versions disagree on about 145 mm² and the upside-down ones on about 400 mm², so the right part is cut, not its mirror image. |
| Pilot holes | They match the STEPs: M3 9.0 from the top, M2 9.5 from the tab-recess floor, and the second M2 8.85, which breaks into the slot below as in the STEP. |
| Top and bottom line up | The walls of both halves match the STEP to within 0.1, with no step at the seam. |
| Right and left parts | The right cap is in front, as the headers say. The left STEP is the right one mirrored in Y in this layout, and so is the left part's engraving. |
| Engraving | 0.35 deep at most, only on the faced underside. Wood left under it: at least 0.853. |
| Blank thickness ±0.2 | At 20.3 and 20.7 the cuts are the same: rapids still 0.80, three pieces, nothing frees early. |
| Times | My estimate (rapids at 1200, Z part capped at 600) is 28.0, 37.7, 3.6 and 28.7 min, against the headers' 30.3, 39.8, 3.8 and 30.5. They agree, given that nc_time.py counts more. |

## Findings, most important first

1. **The REACH and HOLDING lines in TOP's header are 0.1 off.**
   - The header says the deepest cut is 18.80 below Z0 and the collet nut comes 1.20 over Z0.
   - The program goes to Z-18.900 (lines 11265, 12169, 14173, 15136, 15364 and 16677, in its own "Inside the outline, 18.90 deep" section). So the nut comes to Z+1.10, and the bit goes 1.90 past its 17 mm of flutes.
   - There is still 1.6 between the nut and the faced top, and no clamp zone is within reach. The README knows about this ("Left as they are") but the header was not fixed.
   - Fix: write 18.90 and 1.10.

2. **After every tool change, the first move is a Z-only `G0 Z15.0`, before any XY move.**
   - This happens at TOP lines 24, 18032 and 18101, page line 22, engraving lines 21 and 24 to 25, and outline line 23.
   - After M6 the spindle waits over the tool setter at G53 Z-20 (machine-setup.md). Work Z15 is about 35.5 over the bed, so this is almost certainly a move down over the setter. It stops high enough to miss it, but it does not keep the letter of "nothing goes down after M6 before an XY move".
   - The skill's own doc says to do it this way ("Z15 on the oak blocks"), so it is a convention, not a slip.
   - Fix, if the rule is meant literally: move to X Y first (at the height the spindle waits at), then `G0 Z15.0`.

3. **The MEASURE line in TOP's header can send Kai to a rebuild that will refuse to run.**
   - **Too thin.** The line says to rebuild with `--stock 71.5 137.3 T` if the thickness is off by more than 0.2. But oak_prep refuses any blank under 20.5 (FACE_MIN 0.5 a side). So a blank of 20.2 or less can't be rebuilt without the exception flag. The header should say so: run it as it is down to 20.3, and below that the part can't be made with 0.5 faced off each side.
   - **Too long.** "At least 137.3 along Y" has no upper limit. Side 1's facing stops 5.6 past Y137.3 (the cutter's edge at 142.89). A blank longer than about 142.9 keeps a raw strip at the back, 0.5 higher than the faced face. After the turn that strip props the blank up, and the parts sit off the tape. Zones E and F also assume the back face is at 137.3.
   - Fix: say "137.3, at most 142".

4. **Side 1 doesn't say where to touch off Z0** ("Z0 on its raw top", no X Y).
   - The parts' top faces and the side-2 thickness both follow from that spot. If the raw top isn't flat, a spot over the parts is better than one at the far end.
   - Kai's rule (skill, 2026-12-06) is to say exactly where Z0 is.
   - Fix: name a spot over the parts' corner, for example X23 Y47.

5. **Side 2's Z0 is touched off on the face that sat on X-Fasten tape during side 1.**
   - The "HAND WORK BEFORE" line says to brush the chips off the tape. It doesn't say to clear any tape left on the raw face at X47.2 Y102.7.
   - Tape left there shifts Z0 by its own thickness. That changes the part thickness and the skin.
   - Fix: add "peel any tape off the touch-off spot".

6. **A design risk, not new: side 2 cuts a thin floor that nothing holds up from below.**
   - The servo pocket leaves a floor 23.8 x 13.1 mm and 1.7 thick (b 0..1.705), open underneath to the tape.
   - Side 2 faces it from 1.7 down to 1.2 at F1200, and the engraving's star sits on it, leaving 0.853 under the grooves.
   - The 47 x 95 build did the same, and BUILD-PLAN item 6 settles the 1.2 floor as a design choice.
   - Watch that floor during the page facing. Or move the star off the floor.

7. **Square brackets inside comments have never run on this Carvera.**
   - Every header uses [...] inside (...). None of the programs in Makera Studio's GCodes folder (the ones delivered for the Carvera) has a '['.
   - They fall inside the comment, which the Carvera is believed to drop from the '(' on, so the risk is low. It is still a form the machine has never seen.

8. **Small mismatches in the documents.**
   - BUILD-PLAN line 37 says "about 1 h 45". The files add up to 104.4 min, plus 6 tool loads: about 1 h 50 (about 1 h 46 without the optional engraving).
   - README line 60 still gives the old 47 x 95 second side, "now 100.0 and 69.4". The new page plus outline is 70.3.
   - TOP's T2 spot comments say "8.8 deep" for the second M2. The header says 8.85.

None of these changes a cut. Items 1, 3, 4 and 5 are header text. Item 2 is a convention to decide on. Item 6 is a design choice to watch.
