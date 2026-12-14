# Crown build plan (audit of 2026-12-10, evening)

Kai, 2026-12-10: "audit stuff, and then come up with a plan for what needs doing, what needs cutting the cam. Make
sure that stuff's going to work, stuff's printed. List things that need printed. Really look at the mount for the
wing redesign."

Thirteen independent reviewers went through every part family, and a second reviewer reproduced each finding on the
wing mount. Raw results, with every number: `audit_2026-12-10/audit_result.json` and `mount_review.txt`. Nothing in
this plan has been cut, printed or flashed by the audit.

## 1. Already made (as Kai said, or as the docs record)

| family | made |
| --- | --- |
| arms | all four 2 mm sun-ray arms (2026-12-09) |
| wings | six 2 mm blades, and the **right** wing's three cam plates (`cnc/wing_blades/nc/plate70x160_right_cams_corner/`, per the MakeraStudio logs) with T2 marks on plate 0; they still match today's design exactly. **The left cam plates are not cut** (corrected 2026-12-13: the left file was opened but never uploaded or played; new programs in §2) |
| stones | four engraved LED backs, spacer rings (the spoiled one recut 2026-12-11), three cradles (green, gray, pink) |
| eye | oak front, oak eye-back plate, oak cup (both sides), new saddle (master v20), pitch seats, pins, lids, yaw rod; **the 2 mm aluminium eye back plate and the eye drive links (Kai, 2026-12-11: "Those have all been done")** |
| other | both oak hub covers, the oak keystone cover with its star (Kai, 2026-12-12: "that's already been done"), oak pendant front and its printed back, old short band covers (the right ones again since 2026-12-12, when the band went back to the shorter front plate); **the 2 mm strap cross (2026-12-11)** |
| wings, 2026-12-11 | from the 5 mm L plate: the right front cap, right leaf and right clamp (racks left uncut in the plate) |
| metal, 2026-12-13 (MakeraStudio logs) | both **cassette clamps** (`clamp_3mm_one`, then `clamp_ZERO_ON_PART`); the **left cam plates** (the 60 x 100 file at 17:51, then `left_lower_cam_CORNER_any_stock`). The **aluminium left leaf** (10.3 plate file 4) ran on 2026-12-12 from 14:31: T1, T3 at 15:03, T1 again at 15:14 for the outline, no alarm after. Read as cut: check with Kai |
| wings, 2026-12-12 | **the left front cap, both sides** (Kai, 2026-12-12: "this is done", of the underside file), so the 10.3 plate's three files ran; the two mounts with hangers were its first file, which Kai was running on 2026-12-11 |

## 2. Ready to cut now (as of 2026-12-11, 14:35)

Every program below was simulated from the posted file, checked by an independent reviewer and fixed. None has run
unless it says so. Kai's rules that all of them follow: one file per side, XY zero at the front-left, tape plus
clamps, no tabs, engraving as a separate optional pass. Times are estimates; the Carvera's own run longer.

| stock | parts | folder and file | time |
| --- | --- | --- | --- |
| ~~the same 10.3 plate, back-left~~ | **Done 2026-12-12** (§1): the left front cap, both sides | `cnc/plate10_100x100/nc/plate10_2_*`, `plate10_3_*` | |
| ~~10 mm 6061, the one 100 x 100 plate~~ | **Done** (§1): both mounts with hangers, the plate's first file | `cnc/plate10_100x100/nc/plate10_1_*` | |
| ~~3 mm 6061, the one 100 x 100 plate (99.1 at least)~~ **Done (Kai, 2026-12-13: "the base plate tops do exist ... for sure")** | ~~both base plate tops, interlocked~~ | `cnc/wing_base_stack/nc/tops/tops_4_both_tops_on_plate100x100_T2_T1.cnc` (clamps on the four corners only; `tops_1` needs 73.2 x 132.5 and is not for this plate) | about 35 min |
| 3 mm 6061, **a second piece, not the tops' plate**: 86 x 100 for both wings (a second 100 x 100 does it), or 86 x 54 per wing (3.00 built; 2.85 to 3.10 runs as built, else `--thick`) | **the A3 swing arm's two layers per wing (2026-12-13), L1 and L2.** **Cleared to run (2026-12-13, the arm review):** the review's two findings were header text only (clamp squares now given to 0.5, so every cut really is 3.0 off them; the 3.4 holes stay T9, noted), the moves are byte-identical, every check clean. T9 clears the nut windows too, a first for T9 in 6061 here: cut the one-wing `right` job first and watch the first window. One setup, the +y face up, tape plus clamps in the corner squares the header gives. Tools T9 (holes and nut windows, conservatively), T3, T1. The printed half gear that goes with it: `print/arm_gear_1213/` (card `ARM_GEAR`, 53 min, 12.85 g, both wings plus a spare each). **Stock:** the tops and the arm can't share one 100 x 100 x 3. Tried against the tops100 interlock: no single arm layer (36.2 x 41.2 with its channel) fits in what the tops leave, at any 5° turn, flipped or not, even with no clamp spots and 0.5 margins. So the tops take the 100 x 100 (99.1 at least) and the arm needs its own 3 mm piece. `cnc/wing_arm3/README.md` | `cnc/wing_arm3/nc/both/arm3_both_ALL_IN_ONE_T9_T3_T1.cnc` (or `nc/right/`, `nc/left/`; A then C instead of ALL if wanted) | both: about 115 min plus 3 tool loads; one wing: about 57 min plus 3 |
| ~~2 mm 6061~~ **not needed (Kai, 2026-12-13: printed instead)** | ~~the four other base plate layers.~~ **Printed for now** (Kai, 2026-12-11: "Can we print them, and then if I've got time later, maybe I'll cut them ... We're a bit low on material"): one printed 4 mm lower layer per wing under each aluminium top, washers under the bolt heads, re-tighten after a day | `cnc/wing_base_stack/nc/layers2/` stays ready for the metal ones (all on 122.6 x 153.5, or one each) | 41 min all |
| ~~oak block "1", 124.5 x 93.3 x 21.5~~ | ~~both long band covers (plate1)~~ **Don't cut (2026-12-12):** these are the longer covers for the band with the under-eye station, which is retired. Block "1" is free. | ~~`cnc/band_plate1/nc_long_side_across/`~~ | |
| oak, 45 x 138 x 21.5 (45 across X exact to 0.1, at least 138 along Y, 21.5 thick to 0.2 as built; any other size, 21.0 thick at least, rebuild with `--stock 45 L T` and re-run `oak_check.py`) | **both wing blocks, full depth (2026-12-13; supersedes "done in metal" of 2026-12-12).** Kai: "remodel it so it's thicker ... the thickness of the servo is the whole part. Also, make sure that the holes are actually in cam. Using the corn bits for wood's fine ... And add engravings." 20 deep all over, the arm pocket and bevel on the back, seven-star back engraving (optional file). **Every hole is cut by the programs, none by hand:** M3 3.4 by T20, 6.4 counterbores by T20, countersinks by T3 (front, and at the counterbores' floors), the M2 tab pilots by T4 (0.8 corn) 5.0 deep, so the fan servo's tabs take **M2 x 6, not x 8** (review 2026-12-13). Clamps within 6 mm of the blank lower than 20.5 above the bed for side 1 and **19.5 for side 2** (simplest: 19.5 for both). **A fresh blank:** one the 2026-12-12 half-plate programs already cut cannot be finished with these. Tools: front T20, T3, T4, T20; back T20, T3; engraving T2; outline T20. Restart files: `nc/blocks/resume/INDEX.md`. `cnc/wing_oak/README.md`, "Full-depth blocks (2026-12-13)"; sheet `cnc/wing_oak/blocks_sheet.png`. The 2026-12-12 half-plate build is in `nc/blocks/superseded/half_plate_2026-12-12/` | `cnc/wing_oak/nc/blocks/` | about 1 h 50 (24.9 + 55.6 + 4.9 optional + 16.0 = 101.4 min, plus 8 tool loads) |
| oak, 71.5 x 137.3 x 20.5 (71.5 across X exact to 0.1, 137.3 along Y to 1; 20.5 thick assumed: measure it. 20.3 to 20.7 runs as built; thicker, rebuild with `--stock 71.5 137.3 T`; thinner can't be made with 0.5 faced off each side) | both servo caps, rebuilt 2026-12-12 for this blank (Kai: "71.5 by 137.3 ... the small axis is on the X"), in its front-left corner, crescent engraving optional. Side 1 faced all over, clamps beside it; side 2 faced only round the parts, clamps on its free raw wood (zones A and B in the headers and `cnc/wing_oak/servo_caps_sheet.png`). Restart files: `nc/servo_caps/resume/INDEX.md`. Reviewed and rebuilt again the same day (the depth notes, the moves after each tool change, the MEASURE line, touch-off spots, a WATCH line for the thin pocket floor, plain comments: `cnc/wing_oak/README.md`, "The review of the 71.5 × 137.3 build"). The 47 x 95 build is in `nc/servo_caps/superseded/47x95_2026-12-12/` | `cnc/wing_oak/nc/servo_caps/` | about 1 h 50 (30.2 + 39.8 + 3.8 optional + 30.5 = 104.3 min, plus 6 tool loads) |
| 2 mm 6061, 64 x 130 (any piece from 49.2 x 129.3 up, long side along Y), or a 88.6 / 88.8 x 180 spare plate (2 mm thickness assumed: measure it, 1.95 to 2.05 runs as built) | **the left wing's three cam plates (2026-12-13; Kai: "I only had one set instead of two").** Same design as the right set as cut, mirrored (checked byte for byte). Plate 0's two 3.0 holes are now cut in the program by T9 (2.0 corn, very light helix), no tap. Tape only, corner-packed at the front-left; a clamp only on the spare (X 51 or more, or Y 131 or more). Tools: T9, then T1. `cnc/wing_blades/README.md`, "Left cam plates, 2026-12-13" | `cnc/wing_blades/nc/plate64x130_left_cams_corner/` (or `plate88x180_left_cams_corner_1213/`, the same moves; `plate130x64_left_cams_corner/` for 130 x 64 lying long along X), `…_ALL_IN_ONE_holes3_slots_outlines_T9_T1.cnc` | 15 min + 2 tool changes |
| 5 mm scrap, 18.4 x 45.7 | 3-tooth rack test for the printed 16T | `cnc/wing_rack/nc/test/` | 26 min |

**2 mm offcuts, 2026-12-13 (job alu2).** Kai: "with the 2 mil aluminium ... one plate size which is a 60 by 100 ... It's
kind of L-shaped ... I've also got 2 x 100 by 100 blanks ... Use the offcuts first ... Make sure to drill holes. Just do
it conservatively with a corn mill." Outstanding in 2 mm: only the left wing's three cam plates (the four base plate layers
are not needed: printed, Kai 2026-12-13). Nothing else: arms, blades, right cams, eye back plate, eye links, LED backs,
strap cross are cut (§1); `cnc/wing_arm3` is 3 mm. Every hole is cut in the programs: 3.4 by T1 helix, the cams' 3.0
by T9 (2.0 corn) helix, conservatively; nothing by hand. Tape under every piece; Z0 the top, XY0 the front-left.
The L read as (0,0) (70,0) (70,46) (28,46) (28,128) (0,128) (leg 28 wide, 128 tall; foot 70 x 46): check it.
**Cleared to run (2026-12-13, the cams review):** these two files (the 60 x 100 file's T9 bores got their chip lifts,
every 0.5, at ~13:20), and the 64 x 130 / 130 x 64 / 88.6 x 180 left builds. Rebuilt byte-identical, every check clean,
and the heightmap check (`cnc/wing_blades/hmap_check.py`) passes on all 15 files; see "2 mm offcuts" in
`cnc/wing_blades/README.md`. Measure the L first: the foot must be 44.1 deep at least.

| piece, in this order | parts | folder and file | time | clamps |
| --- | --- | --- | --- | --- |
| 60 x 100 offcut, long along Y | left cam plates 0 (leading) and 1 (middle) | `cnc/wing_blades/nc/plate60x100_left_leading_middle_cams/…_ALL_IN_ONE_holes3_slots_outlines_T9_T1.cnc` | 11 min + 2 tool changes | at X 51 up or Y 90 up only |
| the L, foot at the front along X, leg up the left; XY0 the foot's front-left corner | left cam plate 2 (lower), in the foot | `cnc/wing_blades/nc/L70x46x128_left_lower_cam/…_ALL_IN_ONE_slots_outlines_T1.cnc` | 4 min + 1 tool change | on the leg (Y 46 up) or the foot's far end (X 47 up) |
| ~~100 x 100 x 2, the first~~ **not needed (Kai, 2026-12-13: printed instead; the printed 4 mm lower layer from plate_1212b is the mid and bot layers in one)** | ~~left mid and right mid layers, interlocked~~ | `cnc/wing_base_stack/nc/layers2/layers2_6_both_mids_on_plate100x100_T9_T1.cnc` | about 23 min with the tool changes, allow 26 | the four 10 mm corner spots only |
| ~~100 x 100 x 2, the second~~ **not needed, as above** | ~~left bot and right bot layers~~ | `cnc/wing_base_stack/nc/layers2/layers2_7_both_bots_on_plate100x100_T9_T1.cnc` | about 23 min, allow 26 | the four corner spots only |

Details, pictures and checks: `cnc/wing_blades/README.md` and `cnc/wing_base_stack/README.md`, both "2 mm offcuts,
2026-12-13". The L's leg (28 x 82) and both 100 x 100 blanks, whole, are left over. Not run yet.

Kai, 2026-12-12: "note i am also missing 1 leaf". Read as the left leaf (the right one is aluminium, §1). Then: "use the
rest of the 10mm plate and see if you can mill it ... there's no clamps ... Can you put that in a corner". So the
**aluminium left leaf** is file 4 of the 10.3 plate, in its back-left corner, rear face up where file 3 left it, tape only:
`cnc/plate10_100x100/nc/plate10_4_REAR_UP_file4_ALL_IN_ONE_left_leaf_T1_T3_then_T1_outline_LAST.cnc` (about 45 min;
`file4A2` only if the brass sleeve is tight). Built, reviewed twice, fixed; not run. Before it: every clamp and stud off,
the L bracket off if within 4.6 of the left edge, measure the thickness (README "File 4"). A printed `leaf_L` is also on
`print/plate_1212b` as a stand-in.

Kai, 2026-12-12 evening: "The rack is just going to be printed now ... I'm only milling oak now, not aluminium right now. If there's other stuff, then we can do it tomorrow." So the racks stay printed (no metal rack), and the aluminium jobs (base plate tops if not cut, the left cassette clamp) wait for tomorrow. Oak still to cut: the band covers on the 72.6 board (`cnc/block1/nc/caps_72/caps_1_*`, `caps_2_*`) and the seven pad caps (`cnc/pad_caps`, program being built). **2026-12-13: all seven pad caps now go on the free left part of the wing oak blocks blank, run right after the blocks with the blank not moved: `cnc/pad_caps/nc/set_on_oak_blocks/` (side 1 21.0 min, side 2 49.1 min; README "On the oak blocks' blank"). Not run.**

Still needing stock or a decision: the left leaf and left clamp (no single-part program; the printed ones fit), and
the stand-alone rack, leaf and clamp jobs in `cnc/wing_rack` and `cnc/wing_alu5` if a part has to be remade.

## 3. Hand work on parts already cut

- Cam plate 0 (leading), right wing: drill the two T2 marks **3.0**, square. No tap. (The left set's 2026-12-13 programs bore them with T9; just try an M3 shank in them.)
- LED backs: drill the eight marks **2.4**, deburr.
- Oak plate and cup: cut off the tabs (6 and 5), drill the pilots at the T2 marks. Look at the cup's back for a
  furrow from the stopped V-bit pass; that pass was cosmetic, so sand instead of re-running it.
- Eye links, after cutting: drill the eight marks 2.2; epoxy the cut-back horns into the sockets and crank.
- **Hold** the blade follower holes (2.0) until the follower fix below is done.

## 4. Wing design: joint fixes (first round in the design; a re-check found more, sent 2026-12-10 night)

The audit found the joint between the hanger and the base plate could not be assembled as drawn.
The wing session has redrawn it; `cad/wings/check.json` passes the new `joint`, `head_through_slot` and
`overshoot` checks, and the picture is `cad/wings/docs/joint-2026-12-10.png`. Nothing is cut and no CAM is written.

| # | problem found | what the design is now | state |
| --- | --- | --- | --- |
| 1 | the two M3 socket heads overlapped by 1.0; a nut touched the other bolt | bolts 6.0 apart (y 106.65 and 112.65): heads clear by 0.5, nut to bolt 1.3 | fixed |
| 2 | the nut windows had no flat floor, so a nut sat low and could spin | windows 5.8 x 4.4, reliefs outside the corners, 7.9 mm² of flat floor under each nut, a straight 5.8 wall stops it turning; the T-slot moved 1.6 outboard, leaving walls of 1.63 and 1.73 | fixed |
| 3 | the M2 follower's head was Ø3.8 against a 3.5 cam slot | head filed to Ø3.3 x 1.6 (assembly step 1) | fixed, hand work |
| 4 | nothing located the base plate on the hanger | a 0.9 tongue under the foot in a 1.0 pocket in the plate's top, 0.05 clear in y | fixed |
| 5 | the base plate's two Ø2.2 holes can't be cut by T1 and sit 0.65 from the servo window | CAM note: T2 spot, hand drill, then cut the window | for the CAM |
| 6 | the oak servo cap was 21.1 tall; the oak is about 20 | cap 19.5 tall, floor 1.2; engraving T2 0.35 deep | fixed |
| 7 | right wing: the cap meets the rim arm about 7° past folded | 3° past folded is the limit (3.57 clear there, 0.14 at 7°); written in the README, handoff and config.h | bench trim |
| 8 | printed PETG sleeves stall the leading blade at 28–32° | greased brass 3.0 x 0.45 tube reaches the full 33.6° | buy brass tube |

Side effects of the redraw: the nut corners stand 1.2 proud of the hanger's faces; the oak cap's end wall is 2.7.
The master holds the new parts, saved as master v23 on 2026-12-11 (Kai: "Save the master").

### Re-check of the redrawn joint (three independent reviewers; `audit_2026-12-10/joint_recheck.json`)

Sent to the wing session the same night; **all in the design by 22:00** and checked here against `check.json` and
`cad/wings/docs/joint-seat-2026-12-10.png`. Still no CAM: the outboard test and Kai's look at the CAD come first.

As built now: the tongue is the seat (0.90 in a 0.90 pocket, the rest of the foot 0.05 clear, pads either side of the
bolts); nut windows 7.0 x 4.0 with the cutter's own R 1.65 corners and no reliefs; square M3 nuts (DIN 562) sitting
0.16 up the two floor fillets; bolt slot 3.6; walls 4.1-4.3 beside the windows. R7 was **not** done: the weak section
sits between the eye back plate's ear and the saddle, so the web can't thicken there without moving those.

| # | problem | fix asked for |
| --- | --- | --- |
| R1 | the register pocket runs under both bolts and the tongue floats 0.1 above its floor, so tightening rocks the hanger about 0.6° (1.0–1.5 mm at the wing tip) | make the tongue the seat: tongue 0.05–0.1 deeper than the pocket |
| R2 | the nut windows' corner reliefs sit outside the walls, where the 3.175 tool can't reach; the cutter leaves a ridge up to 0.6–0.86 under each nut. The check passed on sharp corners no tool makes | no reliefs; seat square M3 nuts (DIN 562) on the cutter's own corner fillets in a wider window; walls go back from 1.63 to about 4 |
| R3 | the bolt slot is 3.4 wide for a 3.175 tool, 10.3 deep: chips can pack and break the tool | slot 3.6–3.8; enter from the open foot, 0.2 per level, lubricant, clear chips every 2 mm |
| R4 | the pocket's fit assumes the 10 mm plate is exactly 10.00 | cut the mount first, measure it, pocket = measured + 0.10 |
| R5 | no tightening torque given; the README's 1–2 kN would dent the nut seats | 0.2 N·m at most, with Loctite 243; stock must be 6061-T6 |
| R6 | a stalled fan servo on a blocked blade can bend an M2 follower | 12.9 alloy-steel M2 x 5; set end play with a 0.1 shim |
| R7 | the 2.0 web under the ear yields at about 16 N on the folded wing's tip | thicken to 3.0 below the ear if it fits |

Sound, as checked: hex-key reach to both bolts with the wing built; screw lengths (M3 x 14 and M3 x 20); every part cuts
in one setup; the clamp holds a 10 N knock at the tip at 0.2 N·m; 3 g is more than 10 times under yield.

**Open design question for Kai: the wing bases hang in front of his own eyes.** Picture: `audit_2026-12-10/wing_view.png`
(scripts beside it). Each hanger is 17–27 mm in front of its eye and each base 15–55 mm, at eye height, so this gates
the mount, base plate and rack CAM. Numbers are for the middle of the view (±35° sideways, 15° down to 35° up), with the
head model's eyes (62 mm apart, 48 mm below the band), looking at something far away:

| | one eye alone | both eyes see it | only one eye (no depth) | neither eye |
| --- | --- | --- | --- | --- |
| folded, as drawn | 51% blocked | 5% | 88% | 7%, and it sits dead ahead and just below |
| spread, as drawn | 70–72% blocked | 2% | 54% | 44% |
| folded, each wing 4 mm further out | 36–38% | 26% | 74% | 0% |
| folded, each wing 8 mm further out | 26–29% | 46% | 54% | 0% |
| spread, each wing 8 mm further out | 51–54% | 19% | 58% | 23% |

**Test result (wing session, 2026-12-10 night; pictures `cad/wings/docs/wing-view-out8.png`, `wing-front-out8.png`):** scored over
27 faces (eyes 54–72 mm apart, 38–58 mm below the band). Moving every wing part 8 mm out, with the hanger jogging out below
the rail block, is the smallest move that keeps straight ahead visible to at least one eye for every face (100%; 56% as
drawn). Typical face: each eye 28% blocked (51% now), nothing hidden from both eyes. Costs: the oak block passes 1.9 mm from
the green cradle (4.1 now; 0.8 at 12 mm, so 8 is the limit), the left cap 3.75 from the yellow stone (5.6), spread cover of
the crown's eye 22% (28%), mount blank 26.8 x 50.2 (18.8 wide now). **Adopted: Kai, 2026-12-10 night, "Yes, 8 mm out".** Done by the wing session the same night (`DESIGN_OUT = 8` in
`cad/wings/wings.py`) and checked here: 0 clashes, folded view 27.5 / 30.9% per eye, spread cover 22.1%, green cradle 2.62
after the block's end was trimmed (1.90 before; left cap to the yellow stone 4.45), printed parts byte-identical, master
re-imported, saved as master v23 on 2026-12-11 (Kai: "Save the master"). The 0.3 mm of oak past the servo tab is flat margin, not a wall; thinnest oak there is 1.7 mm
round the tab screw's pilot (lay the grain across it, drive the M2 gently).

**Kai, 2026-12-10 night: "Yes, test it"** (moving each wing about 8 mm further out). The wing session has the test: 4, 8
and 12 mm on one parameter that defaults to 0, nothing adopted until he picks. Still wanted from Kai: his eye spacing and
how far his eyes sit below the band.

It is on a knife-edge: with eyes 66 mm apart instead of 62, the dead-ahead patch hidden from both eyes grows from 7% to
20% of the box. The what-if rows only move the parts in the picture; whether the wings can sit further out (stone
cradles, blade reach over the third eye) is for the wing session to check. It was 45% per eye with the printed fin, so
this comes from the mechanism's layout, not from the metal redesign.

## 5. CAM: written 2026-12-11 (nothing left to write)

Kai, 2026-12-11 02:40: "Can you prepare the cam for all of the different parts on the back? Make sure that they're
engraved as well, the oak bits." His whole list and how each line was read: `cad/master/docs/kai-dictated-2026-12-11.md`.
What changed in the design that day: `cad/wings/docs/handoff.md` (smoother hanger, 5 mm 6061 front caps, cut leaf and
clamp, the "parallel to the eye" base, base plates as 3 + 2 + 2 stacks).

| job | folder | note |
| --- | --- | --- |
| both mounts with hangers | `cnc/wing_mount` | unchanged by the parallel redesign; 15 numbered LIFT pauses per mount to blow out the T-slot |
| base plates, six layers | `cnc/wing_base_stack` | glue on five M3 screws, drill the two 2.2 through the stack by hand; measure the three sheets first (7.0 in all) |
| base plates as solid 6.95 plates | `cnc/wing_base` | **retired**: old size, and no 10 mm stock for them |
| front caps, leaves, clamps (5 mm) | `cnc/wing_alu5`, and nested on the L plate in `cnc/wing_alu5_nest` | the fan engraving leaves 1.56 over the pivot's blind hole |
| rack plates | `cnc/wing_rack`, and on the L plate | **T4 retired 2026-12-11** (snapped twice). Redesigned: cut on its side with T2 from the 10 mm offcut 12.5 × 100, no program yet (`cad/wings/README.md`, "Rack"); printed stand-ins `print/rack_1211/Racks_stand_in_100pct_A1_PLA_bbs.gcode.3mf` (26 min, 100 % infill) |
| wing oak: servo caps, and the full-depth blocks (2026-12-13, every hole in the programs) | `cnc/wing_oak` | held by 2 mm of wood until the last file; the oak front cap job is only a fallback |
| ~~long band covers~~ | ~~`cnc/band_plate1`~~ | **not to be run since 2026-12-12**: the longer covers, for the retired under-eye station (§7) |
| strap cross v2 | `cnc/straps` | cut 2026-12-11 (Kai: done) |

Lessons written into the CAM skill that day: one file per side, zero always front-left with X never negative, no
bracket inside a comment, nothing clamped on a top that gets faced.

## 6. To print

**Print these two (2026-12-12). They hold every printed part still to make; the plates below them are replaced.**

| file | material | time | what |
| --- | --- | --- | --- |
| `print/plate_1212b/Plate_1212b_for_Bambu_Studio.3mf` (Studio: slice, print) or `Plate_1212b_reprint_no_lids_A1_PLA_bbs.gcode.3mf` (card: `PLATE_1212B`) | PLA | 6 h 21 m, 55 g | **the reprint of `PLATE_1212` without the lids** (Kai, 2026-12-12: "the PLA print from last night had layer shifting ... The U-shaped parts came out okay ... But everything else seems pretty not great"; read as: the two eyelids are good, the rest is reprinted). Slower travel and accelerations, travels routed round parts. `print/plate_1212b/README.md` |
| ~~`print/plate_1212/...` (`PLATE_1212`)~~ | PLA | 5 h 26 m | **printed 2026-12-11 night:** the two eyelids came out fine and are kept; everything else layer-shifted and is on `PLATE_1212B` |
| `print/petg_1212/Petg_1212_for_Bambu_Studio.3mf` or `Petg_sleeves_click_pins_A1_PETG_bbs.gcode.3mf` (card: `PETG_1212`) | PETG | 23 min, 0.9 g | 8 follower sleeves, 6 click pins. `print/petg_1212/README.md` |

After these two, the oak servo caps (`cnc/wing_oak/nc/servo_caps`) and the full-depth oak blocks (`cnc/wing_oak/nc/blocks`, 2026-12-13), nothing is left to make.

Card files are in `print/card_1210` (copied to the SD card by the session, verified, ejected).

| file (name on the card) | material | time | note |
| --- | --- | --- | --- |
| `print/short_1210/Wing_R_parts_A1_PLA_bbs.gcode.3mf` (`SHORT_A`) | PLA | 1 h 38 m | the right wing's printed parts, to run before the overnight plate |
| `print/overnight_1211/Overnight_band_wings_A1_PLA_bbs.gcode.3mf` (`NIGHT_A`) | PLA | 5 h 52 m | the long band, every printed wing part (both wings), a spare yellow cradle; slow, hot, fan-off first layer. **2026-12-12: the band on this plate is the one with the longer front plate (under-eye station): not wanted, the band already printed is the right one.** The other parts are unaffected |
| `cad/headband/print/v4_arms_dry_petg_a1_bbs.gcode.3mf` (`ARMS_PETG`) | PETG | 1 h 22 m | the six arms, pod_bias and 2 clips with the bigger sewing holes (Ø2.0 drawn, about 1.8 printed) |
| ~~`UNDEREYE_PETG`~~ | | | **Don't print (2026-12-12):** the under-eye pair is retired. Still on the card as `UNDEREYE_PETG`; the files moved to `cad/headband/print/superseded/*.UNDER-EYE-RETIRED.*` |
| ~~`print/wings_1209/Wings_sleeves_A1_PETG_bbs.gcode.3mf`~~ | PETG | 12 min | replaced by `PETG_1212` |
| ~~`print/lids_1210/Lids_clean_A1_PLA_bbs.gcode.3mf` (`LIDS_A`)~~ | PLA | 1 h 35 m | replaced by `PLATE_1212` (the lids kept failing dome-up; on their side now) |
| ~~`print/click_pins_1211/Click_pins_A1_PETG_bbs.gcode.3mf`~~ | PETG | 21 min | replaced by `PETG_1212` |

**2026-12-11 evening (the wing turns out, parallel to the eye):** the `sector` and `pinion24` on `SHORT_A` and `NIGHT_A`
are the old 1:1 gears. The new ones are 23T and 25T (`cad/wings/stl/sector.stl`, `pinion24.stl`, and `left/`); every other
printed wing part on those plates is unchanged. **The new ones: `print/wings_parallel_1211/Wings_swing_gears_parallel_A1_PLA_bbs.gcode.3mf`** (2 h 32 m, 31.7 g PLA: two sectors, two
25T pinions, and the printed lower base layer per wing, in place of the two 2.0 layers under the 3.0 top: the plan since Kai
"Can we print them, and then if I've got time later, maybe I'll cut them, and stock as well. We're a bit low on material.");
don't fit the old sectors or pinions from `SHORT_A`/`B`, `NIGHT_A`/`B` or the 12-10 precision plate.

Printed 2026-12-10: the yellow cradle (Kai: "the cradle's already done").
The `B` files on the card (`SHORT_B`, `NIGHT_B`, `CRADLE_B`) are the same G-code in Orca's own packaging, for a load that sticks.

## 7. Don't run or print these

- `cnc/wing_mount/superseded/*` (old mount), `cnc/wing_blades/nc/side_plates/*`, every `*_B_OPTIONAL_*`, `nc/thin_cam_*`.
- the stale shapes in `cnc/wing_oak`: its `superseded/` folders, `nc/blocks/superseded/` (the 2026-12-12 half-plate blocks and today's first two full-depth builds). `nc/blocks` is current (the full-depth blocks, 2026-12-13, rebuilt after the review), and so is `nc/servo_caps` (rebuilt 2026-12-12 for the 71.5 x 137.3 blank).
- the 55 x 105 LED-back file and its RESUME files (done).
- old print plates: `print/eye_back`, `eye_wood`, `eye_cnc_test`, `stones/StoneCups`, `mixed_1209`, `eye/ThirdEye_*`.
- **since 2026-12-12 (no under-eye arms, the shorter band again):** everything in `cnc/band_plate1` (the longer band
  covers), `UNDEREYE_PETG` on the card, and the band on `NIGHT_A` / `NIGHT_B` (it has the longer front plate; the
  rest of that plate is fine).

## 8. Will-it-work items outside the wings

- **Saddle head pockets** fit M2.5 button heads, not the taller cap screws: buy 4 button heads, or deepen the two
  upper pockets about 1 mm.
- **M2 inserts in the cradles' Ø4.0 holes** may spin: test one; bed them in epoxy if loose. Use M2 x 6, not x 8.
- **Stone assembly order:** inserts, stone, cradle through arm and ring, back on, then push the LED in until it
  touches the stone and fix it with a drop of glue. No resistors: the board's stone channels already limit current.
- **No under-eye arms, and the shorter band again (2026-12-12, Kai: "can we drop them and go back to using the old
  band that's smaller").** The band is the one from before 2026-12-09 (front plate to 106 mm each side, two bolts under
  each front cover), and the shorter plate1 covers fit it. The generator makes that band again, byte for byte.
  `cad/headband/docs/under-eye-arms.md`, "Retired, 2026-12-12". Fusion: `EEG Headband v1` is saved as v14 with this band
  and the master, saved as v26, links it (`cad/master/docs/handoff.md`).
- **One input is spare** since 2026-12-11: `E_TP9` (CH3, J6 pins 11 / 12), freed when the left mastoid became the reference.
- **No ear clip (2026-12-11, Kai).** The left mastoid lead goes in J6 pins 3 / 4 as the reference; the firmware's full
  montage is AF7, AF8 and the right mastoid. Not yet run on the board. The ear dock and ear caps are not needed.
  `software/firmware/bc_eye/README.md`, "The reference is the left mastoid".
- **E-ink cable** to `J5` must be crossed, not straight: a straight cable reverses the panel's supply.
- **Firmware:** it won't build until two generated headers are refreshed (only their checksum lines change). The
  wings go limp 0.5 s after each move, so an open wing can drop; no servo has run from the board yet; the worn
  build has no way to start a reading. The two fan servos' signals go on `J18` pins 9 and 10 (`P0.02` right, `P0.03` left; 2026-12-14), no soldering.

## 9. To buy or find

- **M3 socket heads:** 4 x 8, 2 x 12, 2 x 14, 4 x 16, 2 x 20. **M3 nuts:** 10. **Thin square M3 nuts (DIN 562):** 16 (4 more if the hanger joint goes to square nuts).
- **M3 countersunk** (check the 35 on hand): 4 x 30, 10 x 20, 4 x 10, about 12 x 8, 8 x 12.
- **Added 2026-12-13, the A3 swing arm (`cnc/wing_arm3`), per wing (double it for both):** 2 thin square M3 nuts
  (DIN 562) in L1's windows, 1 M3 hex nut in L2's hex, 2 M3 x 10 countersunk (L2 through L1 into the gear), 2 M3
  heat-set inserts in the printed gear. The turntable screw: M3 x 16 socket head as now, or M3 x 18 (the design's
  verify: its tip is in free air and the hex nut gets its full thread). Glue L1 to L2 with epoxy or Loctite 638.
- **M2:** 8 x 5 in 12.9 alloy steel, not stainless (followers), 12 x 6 (LED backs, pendant), 4 x 8, 4 x 16. The oak wing
  blocks' fan servo tabs take 4 x 6, not x 8 (their pilots are 5.0 deep; 2026-12-13, `cnc/wing_oak/README.md`). **M2.5 x 8 button heads** with washers: 4.
- 12 DIN 433 M3 washers; 4 slim M3 inserts (4.0 hole, 4 long or less).
- Brass tube 4 x 0.45 (25 mm) and 3.0 x 0.45 (sleeves).
- Loctite 243 and 638, two-part epoxy, grease.
- Drills: 1.6, 2.0, 2.2, 2.4, 2.5, 3.0.
- Four MG90S for the wings, if not on hand. 5 mm LEDs. 30 AWG wire, Dupont housings, heat-shrink, two servo Y leads.
- 20 mm webbing for the strap. (The two extra snap electrodes and leads for the under-eye pair are off the list: retired 2026-12-12.)
- **Added 2026-12-11:** one more M2 x 5 (board post H2 in the eye, not x 6), two M2 x 4 cap screws (the eye's lid links), one
  M3 x 12 cap screw (pitch axle); four thin square M3 nuts for the 5 mm front caps (two each, set in with Loctite 638);
  for the second fishing eye on the strap cross: the eye itself, 2 M3 countersunk (x 8 for a foot up to 2.6 thick,
  x 10 up to 4.6), 2 nuts, 2 washers. A 2.0 shim at each eye-back-plate ear until the wing mounts are on (nylon
  spacer or four 0.5 washers per bolt). 3 mm 6061 sheet for the two base plate tops (the four 2 mm layers are not needed: printed, Kai 2026-12-13).

## 10. Questions for Kai

Answered on 2026-12-11: the view (the wings moved 8 mm out, then the base was redrawn to turn out "parallel to the
eye"); followers are M2 screws with printed sleeves; 10 mm stock is one 100 x 100 plate, plus more 5 mm, 3 mm and 2 mm;
the wing CAM was asked for and is written; the generated firmware headers were refreshed (checksum lines only).

Still open:
1. Were the mastoids reprinted after 2026-12-06? (The band and under-eye prints no longer matter: 2026-12-12.) Are
   the shorter plate1 covers cut on the 72.6 offcut good to use? If not, they need programs for block "1".
2. Was any old wing mount or side plate cut? (The 2 mm eye back plate is cut: Kai, 2026-12-11.)
3. The oak's real thickness for the servo caps' 71.5 x 137.3 blank (built for 20.5; 20.3 to 20.7 runs as built, thicker needs a rebuild, thinner can't be made). The full-depth oak wing blocks (2026-12-13): the blank's width across X to 0.1 (built for 45) and its thickness (built for 21.5, 21.0 at least); any other size, rebuild with `--stock`. The arm pocket's inside corners keep T20's R 1.6 (and a 0.1 x 0.4 lip at its deep floor): does the printed arm clear them, or round its corners 1.6? (`cnc/wing_oak/README.md`, "Open").
4. The cap and star-chart engravings were cut into the programs on his word "make sure that they're engraved"; he
   has not said he has looked at the depth maps (`cad/wings/docs/engraving-caps.png`,
   `../graphics/engravings/band_stars_plate1_long_sheet.png`, which is for the longer covers and no longer applies). Each is a separate optional pass.
5. The fishing eye's real size (foot, hole spacing 42.5, loop opening) before the strap cross is cut.
6. Firmware: keep the wings powered while open? How should a reading start when worn? The swing servo's direction
   was set by reasoning, not measured: check it with a bare horn before any gear goes on
   (`../software/firmware/bc_eye/docs/wings-assembly.md`).
7. Fusion: the master (v25) does not have the new base plates yet; the re-import waits for his word because the
   master was open in the Manufacture workspace. The headband document still has the bigger sewing holes unsaved.
