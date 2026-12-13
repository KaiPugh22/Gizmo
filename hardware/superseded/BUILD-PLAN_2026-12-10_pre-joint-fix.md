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

## 4. Wing design: fixes before any 10 mm metal

Sent to the wing session (2026-12-10). The joint between the hanger and the base plate cannot be assembled as drawn.

| # | problem | fix |
| --- | --- | --- |
| 1 | the two M3 socket heads under the base plate overlap by 1.0 (bolts 4.5 apart, heads Ø5.5); a nut touches the other bolt | spread the bolts to about 6.0 |
| 2 | the nut windows have no flat floor: the corner reliefs cut the whole ledge away, so each nut sits 0.65 low on edges and can spin | redraw the window: flat seat, straight anti-turn wall |
| 3 | the M2 follower's head is Ø3.8 and has to pass a 3.5 cam slot | head turned or filed to 3.3 or less, or another arrangement |
| 4 | nothing locates the base plate on the hanger: about ±4–5° of yaw on friction alone | a shallow pocket for the hanger's foot in the plate's top |
| 5 | the base plate's two Ø2.2 holes can't be cut by T1 and sit 0.65 from the servo window | T2 spot and hand drill, before the window is cut |
| 6 | the oak servo cap is 21.1 tall; the oak is about 20 | cap to 19.5 or less, or thicker stock |
| 7 | right wing: the cap meets the headband's rim arm about 7° past folded | treat 3° as the limit; trim on the bench |
| 8 | printed PETG sleeves may stall the leading blade short of full spread | brass 3.0 x 0.45 tube, or accept |

Strength itself is fine: the thinnest section sees about 34 MPa in the worst case, 8 times under yield.
The mount fits the crown: every ear-bolt hole it needs is already in the cut parts, and it clears everything.

**Open design question for Kai:** folded, the hanger and base block about 53% of each eye's forward view,
straight ahead included (33% is the hanger alone). It was 45% with the printed fin.

## 5. CAM still to write (after section 4 and Kai's look at the CAD)

| job | stock | notes |
| --- | --- | --- |
| both mounts with hangers | 10 mm 6061, 2 x 18.8 x 50.3 | one setup, T1; neck cut in light levels, entered from the foot |
| both base plates | 10 mm faced to 6.95; R 54.5 x 39.5, L 57.2 x 60.3 | one setup, T2 marks + T1 |
| both rack plates | faced to 5.0, 2 x 12 x 24 | T1 channel along the tips first, then T4 (0.8 corn) adaptive; test gap in scrap |
| wing oak: blocks (with the follower groove), front caps, servo caps | oak; measure it first | every program in `cnc/wing_oak/nc` is stale; engravings wait for Kai's OK |
| band plate1 covers, L and R (new longer shape) | oak, at least 18.1 thick | depth map first, then CAM |

About 3.1 h of spindle time for the wing metal.

## 6. To print

| file | material | time | note |
| --- | --- | --- | --- |
| `print/overnight_1210/Cradle_yellow_A1_PLA_bbs.gcode.3mf` | PLA | 34 min | the yellow cradle |
| `print/wings_1209/Wings_precision_A1_PLA_bbs.gcode.3mf` | PLA | 2 h 58 m | every printed wing part, both wings; **wait** for the section 4 fixes, it may be re-sliced |
| `print/wings_1209/Wings_sleeves_A1_PETG_bbs.gcode.3mf` | PETG | 12 min | follower sleeves, if not brass |
| `cad/headband/print/v4_undereye_pair_petg_a1_bbs.gcode.3mf` | PETG | 50 min | under-eye arms; they need the new band |
| long band alone (file to make) | PLA | about 1.5 h | only if the overnight band did not print |
| horn-socket click pins (file to make) | PETG | minutes | for the aluminium eye links |
| both mastoid arms (file to make) | PETG | | only if the 2026-12-06 ones are the 40 mm-tube shape |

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
- **E-ink cable** to `J5` must be crossed, not straight: a straight cable reverses the panel's supply.
- **Firmware:** it won't build until two generated headers are refreshed (only their checksum lines change). The
  wings go limp 0.5 s after each move, so an open wing can drop; no servo has run from the board yet; the worn
  build has no way to start a reading. The two fan servos need hand-soldered wires at the PWM chip's pins 17 and 18.

## 9. To buy or find

- **M3 socket heads:** 4 x 8, 2 x 12, 2 x 14, 4 x 16, 2 x 20. **M3 nuts:** 10. **Thin square M3 nuts (DIN 562):** 12.
- **M3 countersunk** (check the 35 on hand): 4 x 30, 10 x 20, 4 x 10, about 12 x 8, 8 x 12.
- **M2:** 8 x 5 (followers), 12 x 6 (LED backs, pendant), 4 x 8, 4 x 16. **M2.5 x 8 button heads** with washers: 4.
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
