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
| wings | six 2 mm blades and six cam plates, with T2 pilots; they still match today's design exactly |
| stones | four engraved LED backs, spacer rings, three cradles (green, gray, pink) |
| eye | oak front, oak eye-back plate, oak cup (both sides), new saddle (master v20), pitch seats, pins, lids, yaw rod |
| other | both oak hub covers, oak pendant front and its printed back, old short band covers |

## 2. Ready to cut now (programs are current)

1. **2 mm aluminium eye back plate**: `cnc/eye_backplate_alu/nc/backplate_alu_ONE_SETUP_front_up_Ylong.cnc`
   (or `..._front_up.cnc` with the long side along X), about 7 min, T1. **Cut this first**: every arm and wing ear
   bolt clamps through its ears.
2. **Eye drive parts**: `cnc/eye_links/nc/eye_links.cnc`, 26.1 x 124.2 strip, about 24 min, T2 then T1.
3. **Strap cross**, if not cut: `cnc/led_backs/nc/offcuts/offcut_50x88_cross.cnc`.
4. Any **spacer rings** still missing (four needed): the `offcut_*_rings*` files in the same folder.

## 3. Hand work on parts already cut

- Cam plate 0 (leading), both wings: drill the two T2 marks **3.0**, square. No tap.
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

## 5. CAM still to write (after section 4 and Kai's look at the CAD)

| job | stock | notes |
| --- | --- | --- |
| both mounts with hangers | 10 mm 6061, 2 x 31.5 x 51.5 (the smoother outer face, 2026-12-11 overnight; 26.8 x 50.2 before) | one setup, T1; neck cut in light levels, entered from the foot |
| both base plates, as stacks (2026-12-11: the one 10 mm plate goes to the mounts) | per side a 3.0 top + two 2.0 layers, glued and screwed; R 59.4 x 38.9, L 60.0 x 59.9 (moved with the turntable axis for the out pose); `base_plate_{top3,mid2,bot2}` | one setup per layer; cad/wings README "Base plate stack" |
| both front caps (new, 2026-12-11: 6061 instead of oak) | 5 mm 6061, 2 x 58.6 x 33.5 | two setups: underside (nut pockets, lightening) then top (chamfer, optional fan engraving, outline) |
| both leaves and both cassette clamps (new, 2026-12-11: were printed) | 5 mm 6061 faced to 3.6 (leaf, 41 x 16) and 3.0 (clamp, 9.3 x 24) | one setup each; T3 countersinks; the printed ones stay as drop-ins |
| both rack plates | faced to 5.0, 2 x 12 x 24 | T1 channel along the tips first, then T4 (0.8 corn) adaptive; test gap in scrap |
| wing oak: blocks (with the follower groove), servo caps (front caps now 6061; the oak cap is a fallback) | oak; measure it first | every program in `cnc/wing_oak/nc` is stale; engravings wait for Kai's OK |
| band plate1 covers, L and R (new longer shape) | oak, at least 18.1 thick | depth map first, then CAM |

Wing CAM brief for all of the above: `cad/wings/docs/cam-brief-2026-12-11.md`.

About 3.1 h of spindle time for the wing metal.

## 6. To print

Card files are in `print/card_1210` (copied to the SD card by the session, verified, ejected).

| file (name on the card) | material | time | note |
| --- | --- | --- | --- |
| `print/short_1210/Wing_R_parts_A1_PLA_bbs.gcode.3mf` (`SHORT_A`) | PLA | 1 h 38 m | the right wing's printed parts, to run before the overnight plate |
| `print/overnight_1211/Overnight_band_wings_A1_PLA_bbs.gcode.3mf` (`NIGHT_A`) | PLA | 5 h 52 m | the long band, every printed wing part (both wings), a spare yellow cradle; slow, hot, fan-off first layer |
| `cad/headband/print/v4_arms_dry_petg_a1_bbs.gcode.3mf` (`ARMS_PETG`) | PETG | 1 h 22 m | the six arms, pod_bias and 2 clips with the bigger sewing holes (Ø2.0 drawn, about 1.8 printed) |
| `cad/headband/print/v4_undereye_pair_petg_a1_bbs.gcode.3mf` (`UNDEREYE_PETG`) | PETG | 51 min | the under-eye pair, bigger sewing holes; they need the new band |
| `print/wings_1209/Wings_sleeves_A1_PETG_bbs.gcode.3mf` | PETG | 12 min | follower sleeves, if not brass |
| `print/lids_1210/Lids_clean_A1_PLA_bbs.gcode.3mf` (`LIDS_A`) | PLA | 1 h 35 m | both eyelids, dome up at 0.08 mm: no support on the faces that show (checked in the G-code). Each lid stands on two cut-off pads and its support block; that hold is untested |
| `print/click_pins_1211/Click_pins_A1_PETG_bbs.gcode.3mf` | PETG | 21 min | six horn-socket click pins (2 + 4 spares) for the aluminium eye links, 0.56 g |

**2026-12-11 evening (the wing turns out, parallel to the eye):** the `sector` and `pinion24` on `SHORT_A` and `NIGHT_A`
are the old 1:1 gears. The new ones are 23T and 25T (`cad/wings/stl/sector.stl`, `pinion24.stl`, and `left/`); every other
printed wing part on those plates is unchanged. Not re-sliced (cad/wings/README "Spinning the other way").

Printed 2026-12-10: the yellow cradle (Kai: "the cradle's already done").
The `B` files on the card (`SHORT_B`, `NIGHT_B`, `CRADLE_B`) are the same G-code in Orca's own packaging, for a load that sticks.

## 7. Don't run or print these

- `cnc/wing_mount/superseded/*` (old mount), `cnc/wing_blades/nc/side_plates/*`, every `*_B_OPTIONAL_*`, `nc/thin_cam_*`.
- everything in `cnc/wing_oak/nc` (stale shapes).
- the 55 x 105 LED-back file and its RESUME files (done).
- old print plates: `print/eye_back`, `eye_wood`, `eye_cnc_test`, `stones/StoneCups`, `mixed_1209`, `eye/ThirdEye_*`.

## 8. Will-it-work items outside the wings

- **Saddle head pockets** fit M2.5 button heads, not the taller cap screws: buy 4 button heads, or deepen the two
  upper pockets about 1 mm.
- **M2 inserts in the cradles' Ø4.0 holes** may spin: test one; bed them in epoxy if loose. Use M2 x 6, not x 8.
- **Stone assembly order:** inserts, stone, cradle through arm and ring, back on, then push the LED in until it
  touches the stone and fix it with a drop of glue. No resistors: the board's stone channels already limit current.
- **Band:** the under-eye arms bolt only to the new band. The old plate1 covers don't fit with them.
- **Under-eye electrodes** have no channel on the board yet (CH5/CH6 rework, or swap the rim leads for a first test).
  Since 2026-12-11 one input is spare: `E_TP9` (CH3, J6 pins 11 / 12), freed when the left mastoid became the reference.
- **No ear clip (2026-12-11, Kai).** The left mastoid lead goes in J6 pins 3 / 4 as the reference; the firmware's full
  montage is AF7, AF8 and the right mastoid. Not yet run on the board. The ear dock and ear caps are not needed.
  `software/firmware/bc_eye/README.md`, "The reference is the left mastoid".
- **E-ink cable** to `J5` must be crossed, not straight: a straight cable reverses the panel's supply.
- **Firmware:** it won't build until two generated headers are refreshed (only their checksum lines change). The
  wings go limp 0.5 s after each move, so an open wing can drop; no servo has run from the board yet; the worn
  build has no way to start a reading. The two fan servos need hand-soldered wires at the PWM chip's pins 17 and 18.

## 9. To buy or find

- **M3 socket heads:** 4 x 8, 2 x 12, 2 x 14, 4 x 16, 2 x 20. **M3 nuts:** 10. **Thin square M3 nuts (DIN 562):** 16 (4 more if the hanger joint goes to square nuts).
- **M3 countersunk** (check the 35 on hand): 4 x 30, 10 x 20, 4 x 10, about 12 x 8, 8 x 12.
- **M2:** 8 x 5 in 12.9 alloy steel, not stainless (followers), 12 x 6 (LED backs, pendant), 4 x 8, 4 x 16. **M2.5 x 8 button heads** with washers: 4.
- 12 DIN 433 M3 washers; 4 slim M3 inserts (4.0 hole, 4 long or less).
- Brass tube 4 x 0.45 (25 mm) and 3.0 x 0.45 (sleeves).
- Loctite 243 and 638, two-part epoxy, grease.
- Drills: 1.6, 2.0, 2.2, 2.4, 2.5, 3.0.
- Four MG90S for the wings, if not on hand. 5 mm LEDs. 30 AWG wire, Dupont housings, heat-shrink, two servo Y leads.
- Two more snap electrodes and leads for the under-eye pair. 20 mm webbing for the strap.

## 10. Questions for Kai

1. Accept about 53% of each eye's forward view blocked with the wings folded, or re-lay the base?
2. Did the long band print overnight? The under-eye pair? Were the mastoids reprinted after 2026-12-06?
3. Is the 2 mm aluminium eye back plate cut? Was any old wing mount or side plate cut?
4. Brass sleeves or printed PETG ones for the followers?
5. How thick is the oak, and are the three cap engravings (`cad/wings/docs/engraving-caps.png`) approved?
6. What 10 mm 6061 is left, and what lengths are the M3 and M2 screws on hand?
7. Firmware: OK to refresh the generated headers and to keep the wings powered while open? How should a reading start when worn?
