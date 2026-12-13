# Wing base plates as stacks of thin 6061 (2026-12-11)

## Kai's words

"that's the only 10mm thick plate. So if there's any more 10mm stuff, then maybe adapt it" and "I have more 5 mil.
Ideally, we wouldn't use much more. Then I've got 2 mil and 3 mil."

The wing session redrew each base plate as a 3 mm top layer on two 2 mm layers, 7.0 in all (`hardware/cad/wings/README.md`,
"Base plate stack", picture `docs/base-plate-stack.png`; brief `docs/cam-brief-2026-12-11.md`, section 2). The one 10 mm
plate goes to the two mounts. The old solid-plate programs in `../wing_base/` are superseded.

## The reading

- **What is cut comes from the STEPs**, read on every build: `step/base_plate_{top3,mid2,bot2}.step` (right, 59.4 × 38.9)
  and `step/left/*_L.step` (left, 60.0 × 59.9). The STEPs and the brief agree: the top's counterbore floors are at 0.8 over
  its underside (2.2 deep), its pocket floor at 2.1 (0.90 deep), the window corners R 1.65.
- **The 2.2 holes:** each STEP shows them through every layer. No bit here can cut 2.2, so every layer gets a T2 mark and
  Kai drills 2.2 by hand through the glued stack from the top's marks, as the brief says. There is no stop in any file.
- **T2 goes first on the top, before the counterbores.** The brief lists T1 counterbores, T2, then T1 again: three tool
  loads. Kai prefers fewer swaps (skill note 2026-12-06). So T2 marks 2.7 deep from the sheet top, in nine pecks of 0.3
  with the bit out between pecks; its cone is 1.75 wide at the top, inside the 4.2 counterbore. T1 then cuts the counterbores and leaves a 0.5 deep mark,
  0.57 wide, in each floor. Every file is T2 then T1, two tool loads.
- **Marks are pecked 0.3 at a time** (review 2026-12-11). 2.7 is deeper than any T2 mark Kai has cut (the blades' 0.8),
  and a 30 deg V-bit with a 0.3 tip packs chips in a deep plunge. Makera's table gives this bit 0.2 a pass in aluminium.
  At 0.3 a peck, F100 and 12000 rpm the last peck removes about 0.02 mm³ a turn. The 2.0 layers' 0.6 marks are two
  pecks. Every file's header says to watch the first mark and, if it squeals, feed-hold and drop the feed override.
- **"T1 pecks the five 3.4":** as `../wing_base/`, a plain plunge of the 3.175 bit makes a 3.2 hole. So they are helix-bored
  at 3.4, 0.1 a turn at F300, and the bit comes out every 1.0 to clear chips.
- **Register pocket width:** the measured mount + 0.10, split equally on both sides of the STEP's centre line, as
  `../wing_base/`. At 10.00 the cut pocket matches the STEP's (0 or 1 cell of 0.05 differ). Its inner end runs 0.6 past
  the plate edge into the channel.
- **Window bridges:** the 0.65 bridges only exist once the 2.2 holes are drilled, after gluing. When the window is cut,
  that metal is still 1.75 wide. The window is cut with `base_nc`'s pocket: rows 1.2 apart, 0.15 left, then one lap,
  slowed round the R 1.65 corners.

## The stack, gluing and drilling

1. Cut the two tops (3.0) and the four 2.0 layers. Deburr every face that gets glued, flat; any burr opens the stack.
2. Stand each plate's three layers, top layer uppermost (its counterbores and pocket face up), on five M3 screws through
   the five 3.4 holes. The 3.4 holes are 0.4 bigger than an M3, so push all three layers the same way against the screws
   and check the outline's long straight edge with a steel rule before the glue sets.
3. Epoxy between the layers, clamp flat, let it cure.
4. Drill the two 2.2 straight through all three, from the top layer's marks in the counterbore floors.
5. Measure the glued stack. The design is 7.0. The wing README says 0.05 doesn't matter to the servo. The sheets were
   chosen to make it up before cutting ("Measure first" item 1); this is the check.

**A sheet that is 1.9 or 3.1:** build its programs with `--stock W L T` at the measured thickness. Through cuts follow T.
The counterbores (2.2) and the pocket (0.90) stay measured from the sheet's top, so a 3.1 top keeps a 0.9 floor under each
counterbore and a 2.9 top keeps 0.7. The stack is then the sum of the three: add them up before cutting ("Measure first" item 1). The build refuses a sheet more
than 0.25 off its nominal.

## Both tops on the 100 x 100 plate (job tops100, file 4, 2026-12-11)

Kai: "My 3 mm stock is only 100 mil by 100 mil. I've got a few other little bits of offcut, but can get as much as
possible onto that one plate and reslice it." File 1 needs 73.2 × 132.5, so both tops go on the one plate, turned so
they interlock: **`nc/tops/tops_4_both_tops_on_plate100x100_T2_T1.cnc`**, one setup, T2 then T1, about 32 min by
`nc_time.py`; allow 36, the Carvera's own figure runs longer.
Picture `sheet_tops100_both.png`, check `check_tops100.json`.

- **The layout.** Left top turned 180°, right top turned 90°, both anticlockwise seen from above. The right top's turned
  outline has its lower-left corner 47.0, 26.5 from the left top's, and the pair is centred on the plate. On 100 × 100 the
  left top spans X 7.07 to 67.05, Y 7.04 to 66.89 and the right top X 54.07 to 92.93, Y 33.54 to 92.96. The web between
  the two channels is 2.23 (at least 1.5). The left top is cut first, then the right, then the freeing laps over both.
- **Why not the hub's estimate.** It kept the outlines 7.85 apart, with one 3.175 channel each. The generator's channel is
  4.4 wide, so the outlines need 10.55 between them and 6.575 from every face. With that, the hub's turns (left 180°,
  right 270°) need 87.5 for the outlines, and a 100 plate has 86.85. With the right top turned the other way, 90°, the
  outlines need 85.9 × 85.9. All 16 quarter-turn pairs were tried. None gets one side down to 76.85, which is what front
  and back clamp bands need. The best pairs need 85.1 to 85.5 square.
- **Clamps: on the four corners only**, each spot within 10 of both edges, no taller than 12. The front and back edges are
  cut to within 2.0, so nothing can sit there. Every cutter edge stays 2.0 clear of the spots and 2.0 inside all four
  faces. The front-left and back-right corners are the tight ones: a spot up to 14 square still fits there.
- **Measure:** the sheet's thickness (rebuild with `--stock 100 100 T` if it is more than 0.03 off 3.00). The plate's
  X and Y: anything from 99.1 × 99.1 works, and the parts stay centred on the size you give with `--stock`; under 99.1
  the back and right faces lose their 2.0. The file's MEASURE line says both, thickness and X and Y. The cut
  mount's thickness at its foot, from the 10 mm plate, for `--mount`. Z0 to 0.15, as for every file.
- **Left over:** the frame stays one piece. Its biggest uncut rectangles are 49.9 × 28.5 at the back-left (X 0 to
  49.9, Y 71.5 to 100), 28.0 × 28.9 at the front-right (X 72 to 100, Y 0 to 28.9) and 15.9 × 29.4 at the front-left
  (X 0 to 15.9, Y 0 to 29.4), each rounded inward and checked free of any cut. The corner clamp spots sit on them. Saw them free after the job.
- **Checked** the same way as the other eight files (below), and all clean. Overcut 0, metal left 0, floors exact. Every
  through feature is through. The T2 marks sit on the 2.2 centres, pecks are 0.3. No rapid touches metal, even with the
  zero 0.5 off. The worst load is 0.066. Each part is still held until its last lap, and at the end there is one frame
  and the two parts. No cut lands within 2.0 of a clamp spot or a face. The stack check reads the file back: in each
  part's own frame the 3.4s, 8.5, window and outline land within 0.0001 of file 1 and of the 2.0 layers.
- **Rebuild:** `~/.local/share/crown-cad/bin/python -I stack_nc.py --job tops100 --stock 100 100 3.0 --mount 10.0`.
  The placement is in `JOBS['tops100']` in `stack_nc.py`. A plain `stack_nc.py` run still builds only the eight files
  below. They were rebuilt after this job was added, and their md5s and check jsons came out byte-identical.
- **Review 2026-12-11.** The MEASURE line now asks for X and Y too, the TIME line says allow 36, the left-over
  rectangles were 0.1 to 0.5 too big at their back and right edges (they counted one unchecked sample) and are now
  rounded inward, and the picture's caption is on two lines. The cutting moves did not change: only header lines 3 and
  11 of file 4 differ. The eight other files were rebuilt again and are byte-identical.

## 2 mm offcuts, 2026-12-13: the four 2.0 layers on the two 100 x 100 blanks (job layers2_100)

**Status, 2026-12-13: not cleared to run yet.** The review was cut short at 9 % battery: the heightmap check against the
placed STEPs, and the rebuild proving layers2_1-5 and tops_1-4 are byte-identical after the stack_nc.py change, are still
to do on mains power. The T9 2.2 bores (orbit r 0.1, so 0.1 a side for chips) are close to drilling with a corn bit,
which is untried in 6061 on this machine: before the first sheet, try one T9 2.2 hole in a scrap corner at 50 % feed
override, and keep the feed-hold advice in the header.

Kai, 2026-12-13: "I've also got 2 100 by 100 blanks ... Use the offcuts first, but then can we go into that? Make sure to
drill holes. Just do it conservatively with a corn mill." The offcuts (60 x 100 and the L) take the left cam plates
(`../wing_blades/README.md`, same heading); no 2.0 layer fits them (a right layer alone needs 52.1 x 82.6, a left one
73.2 x 83.1 and would leave the cams nowhere). So each 100 x 100 takes one left and one right layer, placed exactly as
`tops100` (left 180 deg, right 90 deg, interlocked, centred, clamps on the four corner spots): the layers' outlines are the
tops' (`check_stack.json`).

| blank | file (`nc/layers2/`) | parts | time |
|---|---|---|---|
| 100 x 100 x 2, the first | `layers2_6_both_mids_on_plate100x100_T9_T1.cnc` | left mid, right mid | about 23 min with the tool changes (nc_time.py), allow 26 |
| 100 x 100 x 2, the second | `layers2_7_both_bots_on_plate100x100_T9_T1.cnc` | left bot, right bot | the same |

The mid and bottom layers are the same shape, so the two files cut the same moves; they are two files so the parts are
labelled. Either can go on either blank.

- **The 2.2 holes are cut in the program** (`--holes22 bore`, the default for this job only). T9, the 2.0 corn, goes
  first while the sheet is whole: a climb helix of orbit r 0.1, 0.05 a turn at F60, 12000 rpm, from Z0.5 (so a zero 0.5
  low feeds nothing into metal) through to Z-2.3, out of the hole every 0.5 to clear chips, a full turn at the bottom.
  That is about 0.3 mm3 a second, the left cam plates' 3.0 bores' rate, at a lower feed because the orbit is 0.1, not
  0.5. Chip room is 0.1 a side: the header says to watch the first one, and to feed-hold and drill 2.2 by hand if it
  squeals. Then T1 does everything else exactly as before. Two tool loads, T9 then T1.
- **The 0.65 bridge**: each 2.2 sits 0.65 from the servo window. Bored first, so the window's finishing lap runs past a
  0.65 web of 2.0 metal; watch it, and deburr it gently.
- **Gluing**: push the three layers the same way against the five M3 screws (as "The stack" says). The 3 mm top still has
  T2 marks; drill 2.2 down through the stack from them as before. The bored holes in the 2.0 layers guide the drill.
- **Checks** (`check_layers2_100.json`, both files): the same as tops100's, plus the T9 bores on their own orbit and
  through, the 2.2 holes now in the overcut and metal-left checks. The simulation sweeps T9 at its own radius
  (`_t9_flat`: base_nc's map sweeps every flat tool at T1's; nothing else changes, so the `mark` files are
  byte-identical).
- **Left over**: as tops100, the frame stays one piece with uncut corners of about 49.9 x 28.5, 28.0 x 28.9 and
  15.9 x 29.4 (in the json).
- **Rebuild**: `~/.local/share/crown-cad/bin/python -I stack_nc.py --job layers2_100` (both), `--which mid|bot`,
  `--stock 100 100 T` for a measured sheet.

## Blanks

Parts sit in simple rows from the front-left corner, the long side along Y. Each part's outline is 6.575 inside the left
and right faces and 11.575 inside the front and back. Parts on one blank are 10.6 apart: two 4.5 channels and a web of at
least 1.5 left standing, so the waste stays one piece with the frame (measured: least web 1.55). A bigger blank is fine:
give its size with `--stock`; the parts stay at the front-left.

| job | file | parts | smallest blank (X × Y) | sheet |
|---|---|---|---|---|
| tops | 1 | right top, left top | 73.2 × 132.5 | 3.0 |
| tops | 2 | right top alone (turned 90°) | 52.1 × 82.6 | 3.0 |
| tops | 3 | left top alone | 73.2 × 83.1 | 3.0 |
| tops100 | 4 | both tops, interlocked (left 180°, right 90°), corner clamps | 99.1 × 99.1 | 3.0 |
| layers2 | 1 | all four 2.0 layers | 122.6 × 153.5 | 2.0 |
| layers2 | 2 to 5 | right mid, right bot (52.1 × 82.6); left mid, left bot (73.2 × 83.1), each alone | see left | 2.0 |

## Files in order (`nc/`)

Run either the combined file or the "alone" files for a job, not both. Each file is one setup, the layer's own top face
up, nothing flipped, T2 then T1.

| file | tools | time |
|---|---|---|
| `tops/tops_1_both_tops_T2_T1.cnc` | T2, T1 | 32 min |
| `tops/tops_2_right_top_alone_T2_T1.cnc` | T2, T1 | 16 min |
| `tops/tops_3_left_top_alone_T2_T1.cnc` | T2, T1 | 18 min |
| `tops/tops_4_both_tops_on_plate100x100_T2_T1.cnc` | T2, T1 | 32 min (allow 36) |
| `layers2/layers2_1_all_four_2mm_T2_T1.cnc` | T2, T1 | 41 min |
| `layers2/layers2_2_right_mid_alone_T2_T1.cnc` | T2, T1 | 11 min |
| `layers2/layers2_3_right_bot_alone_T2_T1.cnc` | T2, T1 | 11 min |
| `layers2/layers2_4_left_mid_alone_T2_T1.cnc` | T2, T1 | 12 min |
| `layers2/layers2_5_left_bot_alone_T2_T1.cnc` | T2, T1 | 12 min |

Times are `block1/nc_time.py` at the Z1's caps plus 1 min a tool change; the Carvera's own figure runs longer. The middle
and bottom layers are the same shape; they have their own files so each can go on its own offcut.

Pictures: `sheet_tops_{both,R,L}.png`, `sheet_tops100_both.png`, `sheet_layers2_{all,R_mid,R_bot,L_mid,L_bot}.png`. Checks: `check_tops.json`, `check_tops100.json`,
`check_layers2.json`, `check_stack.json`.

## Measure first

1. **Each sheet's thickness, and the stack they make.** The files are built for 3.00 and 2.00. If a sheet is off by more
   than 0.03, rebuild that file with `--stock W L T`. Before cutting, add up the 3.0 sheet and the two 2.0 sheets for
   each plate. If a plate's total is more than 0.1 off 7.0, pair a thick 2.0 with a thin one now, or tell the wing
   session. Step 5 of "The stack" is the check after gluing.
2. **The cut mount's thickness at its foot**, for the tops (cut the mounts first). The pocket is that + 0.10. If it isn't
   10.00, rebuild with `--mount`.
3. **The blank's X and Y** against the table above.
4. **Z0 to 0.15.** Through cuts end 0.3 under the sheet.

## Run sheet

- **Zero:** Z0 on the sheet top, XY0 on the blank's front-left corner.
- **Holding:** double-sided tape under the whole sheet, on a flat sacrificial board, pressed down hard. Clamps only on the
  front and back edges (file 4 on the 100 plate: the four corners only, see above), within 5 of the edge, no taller than 12 over the sheet (the collet nut is 16.7 over the sheet at
  the deepest cut). Every cut stays 2.0 clear of the clamp bands and 2.0 inside the left and right faces.
- **Lubricant:** cutting fluid or WD-40 before each feature; air on (M7).
- **Order in each file:** T2 marks every 2.2. Then T1, part by part, nearest first: the counterbores (top only), the five
  3.4, the 8.5 pocketed, the register pocket (top only), the window pocketed through, the outline channel down to 1.0 over
  the bed and one finishing lap there. Then the freeing laps last, level by level over every part on the blank, 0.225 a
  step down to 0.1 over the bed, then each part's last lap: a ramp through to 0.3 under the sheet and one flat lap.
- **After:** before lifting, check every window, 8.5 and outline is through all round. Peel the parts off the tape.
  Deburr, gently at the window ends.

## How it cuts, and why

- **Reused, not copied:** `stack_nc.py` imports `../wing_base/base_nc.py` for the hole helix (`helix_hole`), the 8.5 bore
  (`bore_op`), the pocket and window (`rr_pocket`, with its slow corners), the outline paths and offsets, the per-move
  feed limit (`limit_feeds`) and the simulator (`run_sim`). Only the outline is split, so the freeing laps can run last
  over all parts.
- **0.5 a level, not 0.2:** slots and pocket rows run 0.5 a level at F500, 12000 rpm. Kai has cut 2.0 6061 at that with
  the blade and cam plates (`../wing_blades/`, as `../wing_base/README.md` records) and the LED backs and spacer rings
  (`../led_backs/`; he then asked for the next rings' bores to be pocketed, skill note 2026-12-11). That is a 0.066 mm³ a
  turn slot, and every move is held to it.
- **Feed limit:** every T1 move is limited to 0.066 mm³ a spindle turn, once on `base_nc`'s 0.025 map and again on the
  check's own 0.05 map, so tiny corner moves read the same on both. Low F words on short corner moves are meant.
- **Finishing laps** on walls up to 3 deep run at F1200 and 12000 rpm (Kai: "finish fast"), slowed where a corner takes
  more. The top's window lap (3.3 deep) runs at F500 with F40 round its corners, as `base_nc` does.
- **Through cuts end 0.3 under the sheet:** through the tape into the board. The blades used 0.15, the solid plate 0.5.
  0.3 leaves room for a sheet 0.1 thick over its nominal and a zero 0.15 high.
- **Held until the last lap:** the outline channel stops 1.0 over the bed, so a skin holds each part while everything
  else is cut. The freeing steps stop 0.1 over the bed. Only each part's last lap goes through, so a part comes free on
  that lap and no earlier, on the tape, as the blade and LED-back programs do.

## Hand work

- Drill the two 2.2 through each glued stack from the top's marks.
- Deburr every layer before gluing.
- Nothing is threaded.

## What was checked

Every posted file was simulated on a 0.05 height map against its STEP (`check_tops.json`, `check_layers2.json`). All
eight pass with no problems:
- **Overcut** 0. **Metal left** 0. Sheet top, pocket floor and counterbore floors exactly at height (pocket −0.90,
  counterbores −2.20).
- **Through:** every 3.4, every 8.5, every window (no slug), and a ring 0.1 to 0.2 outside every outline all round.
- **T2 marks** exactly on the 2.2 centres: 2.7 deep from the sheet top on the tops (0.5 under the floors), 0.6 on the 2.0
  layers. No T2 move down takes more than 0.3 of new depth (`T2_peck_max` in each check json).
- **Rapids:** none within 0.5 of metal, every XY rapid at Z2 or higher, every rapid down stops at Z1. No straight plunge
  into metal.
- **Zero off by 0.5** in X, in Y, and both, each with Z 0.5 low: no rapid into metal and no plunge.
- **Loads:** worst move 0.066 mm³ a turn (limit 0.066; the reviewed solid-plate programs reached 0.0709).
- **Nothing loose before its last lap:** the program was simulated up to each part's last lap, and the part was still
  joined to the sheet round it. At the end there is one frame, the parts, and no other piece.
- **Clamp bands** and 2.0 round them never cut. Nothing within 2.0 of the left and right faces. Least web between two
  parts' channels 1.55.
- **Travel:** `holes_nc.write_program` checked every move against the blank. Z from −3.3 to 20. T1 has at most 3.3 of its
  12 flute in metal, T2 2.7 of its 5.4 cone.
- **The stack** (`check_stack.json`): each file was read back. The five 3.4 helix centres, the 8.5's last lap, the window
  lap and the outline's last lap were turned and moved back into each part's own frame. For the right plate and the left,
  every file that cuts a top, middle or bottom layer matches the others to 0.0000 (limit 0.02). The STEPs themselves were
  compared too: the middle and bottom layers' holes, window and outline match the top's exactly.

## Rebuild

    ~/.local/share/crown-cad/bin/python -I stack_nc.py                                   # all files, about 10 min
    ~/.local/share/crown-cad/bin/python -I stack_nc.py --job tops --which both --stock 80 140 3.04 --mount 10.03
    ~/.local/share/crown-cad/bin/python -I stack_nc.py --job layers2 --which L_mid --stock 80 90 1.96

A variant, `--job tops --which R --stock 55 85 3.1 --mount 10.05`, was built into a scratch folder and checked clean.
A rebuild with `--stock` or `--mount` writes a new file with the values in its name, and its own check json. Read the
check json's `problems` before running it.

## Not done

- No engraving: the brief gives the base plates none.
- Nothing has run on the machine.

## 2026-12-13: tops_4 tool-change fix

`nc/tops/tops_4_both_tops_on_plate100x100_T2_T1.cnc` had a bare `G0 Z20` after each M6, before the first XY move, and `;` in
some comments (house rules, found by the 3 mm clamp review in the shared writer). Fixed in the posted file only: the
Z20 now rides on the first XY rapid and the semicolons are commas; every other move is unchanged (checked). The
old file is in `superseded/tops4_before_m6_fix_2026-12-13/`. The generator (`stack_nc.py`, via the shared
`eye_backplate_alu/backplate_alu_nc.py` writer) still writes the old pattern: fix it there before rebuilding.
