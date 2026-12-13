# The wings

Her "4646 Geared Swing", finished and fitted to the crown, one on each side. Each wing folds out at the side of the
head. Her turntable spins it in, forward and across the front of the eye. Then the blades go up and fan out over it
(Kai, 2026-12-09: "the turntable's meant to be spinning in from the side, and then the arms go up and fan out").

**v3 (2026-12-09, Kai's second round)** keeps her mechanism and rebuilds what holds it, for the Z1:
- **6061 plates** for the blades and cam plates.
- **Oak** for the housing and caps.
- **M3 bolts and spacers** in place of pins.
- **A solid printed frame** in place of v2's thin strut.
- **A mirrored left wing**, 21 mm further forward.

v2 (her printed frame and cassette) is kept in `superseded/v2_printed_frame/`, and v1 in `superseded/v1_hinge_across/`.

Start with these pictures:
- `docs/wing-sequence.png`: folded, spinning in, across the eye, spread.
- `docs/both-spread-front.png` and `docs/both-in-top.png`: both wings together.
- `docs/head-folded-cap-off.png`: the head with its cap off.
- `docs/base-frame-in.png`: the base frame.
- `docs/plate-nest-R.png` and `docs/engraving-feather.png`: the aluminium sheet and the engraving.

The four views of each pose are in `docs/`. The numbers are in `check.json`. What her file held and lacked is in
[docs/her-design.md](docs/her-design.md).

**Cut so far:** the right and left lower blades, in 2.0 (Kai, 2026-12-09), so the blade geometry is frozen. The rest
of the blades and the cam plates have programs in `hardware/cnc/wing_blades/`. Nothing is printed or committed.

## How it moves

1. **Folded (rest).** The wing lies out at the side of the head, its blades folded together.
2. **Spin in.** Her turntable turns 157.5°. Her 24T pinion turns her half gear 1:1, so that is 157.5° of servo. The
   wing swings forward and round until it lies across the front of the eye. The turntable leans out 16°, so the wing
   also rises as it comes in.
3. **Up and fan out.** Her 16T pinion runs her rack 12 mm, which is 85.94° of servo. The cam plates slide, her three
   slots turn the blades on their followers, and the fan opens: the leading blade rises 47.6°, the middle 26.9°, and
   the lower one drops 8.8°.

Folding reverses it: fan closed first, then spin out.

| Stage | Servo | Gearing | Travel |
|---|---|---|---|
| Spin in (turntable) | MG90S under her leaf | her 24T module 1 pinion on her 180° half gear, **1:1** | 157.5° of servo. 7.5° of teeth spare at the in end, 15° at the folded end. |
| Fan out | MG90S in the oak block | her 16T module 1 pinion on her rack, both now 7 thick | **85.94° of servo = 12 mm** = folded to spread |

**Firmware (2026-12-09)** (`software/firmware/bc_eye`; it compiles, and isn't flashed):
- **Channels:** each wing has two servos now. The swings stay on the old wing channels, LED3 for the left
  (`J22.1`) and LED4 for the right (`J22.2`). The fans go on **LED10, the right, and LED11, the left**. Rev1 doesn't
  bring those out: each needs a hand-soldered wire from U22's pin 17 or 18 (TSSOP-28) to the fan servo's signal,
  with power from `J22` (VACT, GND_MAIN). `hardware/electronics/gpio-allocation.md` has the table.
- **The moves:** `actuators_wings()` runs the four stages in the only safe orders.
  - **Opening:** swing in, right first and the left 30 ms behind; then both fans spread.
  - **Closing:** both fans fold; then swing out, the left (front) wing first.
  - **Where it's used:** the reveal, boot homing (fans fold, then swing out), and the console commands
    `wings in|spread|fold|out` and `wing <rs> <ls> [<rf> <lf>]`.
- **The angles** (`config.h`): the swing 11 to 169 (158 apart: whole degrees round 90, 0.25° past each modelled end, inside the spare teeth), the fan 47 to 133 (86, within 1° of 85.94), the
  left mirrored about 90. The directions assume each pinion was meshed with its servo at the folded angle; if one
  turns the wrong way on the bench, swap its two numbers.
- **Builds:** the 2026-12-06 restructure had broken the build's pre-scripts. Their paths are fixed in
  `platformio.ini`, `tools/gen_pins.py` and `tools/gen_dsp.py`. The build now stops at a real guard instead:
  `config.yaml` (the EEG tuning) has changed since `lib/crown_dsp/src/dsp_params.h` was generated. Regenerating
  it (`tools/gen_dsp.py`) changes the reading's thresholds, so that's Kai's call, not wing work. With the
  pre-scripts skipped, all three builds compile with the wing changes.

**Drive: the followers roll.** Near full spread her slots drive the leading follower at only 6.8° to its own path,
and the middle one at 13.4°. A sliding follower there locks once friction passes tan 6.8° = 0.12 for the leading,
0.24 for the middle; on the lower slot friction helps instead. A steel thread crest on 6061 runs at about 0.15 greased
and 0.5 dry. With grub followers, the leading blade would stall near 28–30° greased instead of 33.6°, and dry the fan
barely opens (the cam-plate check, 2026-12-09, each number re-measured by two skeptics).
- **What each follower is now:** a 681ZZ bearing (1 × 3 × 1.5) on a 1 × 5 hardened dowel, at about 0.01.
- **What doesn't change:** it is still 3.0 in her 3.5 slot, so the slots, the angles and every clearance stay as
  they were. The cam plates were cut before this and are correct as they are.
- **The numbers:** `check.json` → `mech.drive` holds the angle and the locking μ at every 0.25 mm of travel.
- **Why the bearing sits mid-plate:** it is 1.5 wide, centred in its 2.0 plate, so it stays at least 1.25 into the
  plate at both ends of the cassette's ±0.5 float.

**The cam profile is hers, unchanged.** Each slot is the path of its follower under her linear law. Her slot
outlines are copied into the new plates exactly. The followers ride on the slot centrelines with 0.25 mm each side
over the whole travel (`check.json`, `mech.follower_paths`).

## The head (what changed, and why)

Her solids kept as she drew them: the cam slots, the follower positions, the blade outlines' root, both pinions'
tooth profiles, the rack's teeth, the half gear, the leaf, the turntable offsets (24 along the wing, 42 behind the
blades), and both ratios.

| Kai's item | What it is now |
|---|---|
| **1. Caps and a better housing; fix the fan servo** | **Oak block** (20 thick, from 21.5 stock so both faces are milled; two setups). The fan servo drops into a pocket from the front, and its tabs screw onto the block's face with two M2 × 8 into 1.6 pilots. The servo lead leaves through a slot cut from the back, in the boss under the pocket's far end. **Oak front cap** (7 thick) over the whole head, with a 1.0 chamfer round its face. The column nuts are **epoxied** into pockets underneath, exactly a nut deep. Tightening the bolts then pulls the cap down onto the top spacers through them, and the nuts can't drop out while it goes on (the pockets alone would leave the cap held only by friction). |
| **2. M3 bolts instead of pins** | The blade pivot and the rear guide are each **one M3 × 30 countersunk bolt**, up from the block's back into a nut in the cap. The **followers roll**: a 681ZZ bearing (1 × 3 × 1.5) on a 1 × 5 hardened dowel, pressed into a 1.0 hole right through each blade, flush with the visible face and 3.0 below it. The bearing sits centred in its 2.0 cam plate (see "Drive" under "How it moves": a sliding grub would lock). Through holes let every plate be cut in one setup. The hole is on the blade's tail, and the cap's outline is grown to cover every follower end through the whole travel. The cam plates are held to the carriage by **two M3 × 20 countersunk down from the carriage's top, threaded into cam plate 0** (thread-milled). Grind 1.0 off each tip, to 19, so it ends flush with plate 0's underside and can never reach the oak. There's no insert or nut, because the carriage's roof over plate 2 is only 2.95. Tighten them only to about 0.1–0.2 N·m, with Loctite 243: the PLA under the heads, not the thread, is the limit (it creeps at 0.3 N·m). |
| **3. The cam cassette: machinable or much stronger** | Three **2.0 6061 cam plates**, each carrying her slot exactly. They slide on the two columns' spacers in 6.4 slots: the pivot column at the front and the rear guide at (−19.5, 8), clear of the blade tails. Behind the blades a **printed carriage** clamps the three plates in a comb and carries **her rack's teeth, 7 thick** (hers were 2.5), **toothed along its whole length**. Her rack's seven teeth sat on the wrong end for the direction her slots force the cassette to travel. Trimmed to the carriage, only four were left, and the pinion ran off them past 8 mm (found by the 2 mm review). The carriage now repeats her tooth at her pitch and phase from end to end. Her 16T pinion is 7 thick to match. Her spine, T-slot and printed plates are gone. |
| **4. The slots on the right need far more wall** | Her plates left 0.4 mm behind the slot, on the pivot side. Each plate's outline is now **4.5 mm round its slot** and 4 round each guide slot, in 6061 instead of PLA. |
| **5. Three holes: spacers and a bolt all the way through** | Read as the blade pivot (the three blades' holes). The column from the block to the cap is a spacer, a steel M3 washer, a brass bearing tube carrying a blade, a washer, a spacer, and so on, then a top spacer up to the cap, all on one M3 bolt. The column is clamped hard, and each blade turns freely on its tube with 0.1 end float. **Each tube ends on steel washers** (DIN 433, 6.0 × 3.2 × 0.5, which fit the 6.4 guide slots): on the printed spacers alone the tube's thin end would carry about 125 MPa at a light 0.3 N·m and sink into the PLA until the spacers clamped the blade. The spacers are printed at the lengths the column needs: 3.45, 3.9, 3.9, a 1.0 top spacer up to the cap, and 21.55 for the rear column. They are modelled **Ø6.15**, about 6.3 as printed, a close slide in the 6.4 guide slots. At 6.0 the cassette could yaw about ±2.8° on its two guides, which sit only 8 mm apart along the slide, and that turned every blade with it. Measure a cut guide slot and a printed spacer: the spacer should be 0.05–0.1 under the slot and slide freely. Sand it if it binds. The tubes are 2.1 long: cut each to its blade's measured thickness + 0.1. The first pivot spacer and the rear spacer each have a **Ø9 × 1.0 foot**, wider than the guide slots and 0.5 under cam plate 0. That foot is the cassette's lower stop, so the cassette floats ±0.5 between it and the blades, and each follower stays 2.0 into its plate at both ends. |
| **6. Keep her design's essence** | Same mechanism, same law, same slots, same layout, same gears. Only the material and what holds it changed. |
| **7. Blades about 100 long** | All three are now **100.0 mm** (hers were 127, 90 and 77). Beyond 10 mm from the pivot each one's feather is stretched along its length (×0.74, ×1.15, ×1.43) and widened (×1.20, ×1.35, ×1.45). Her root, pivot and follower positions stay. Every inside corner is R ≥ 1.65 for the 3.175 bit. |
| **8. Build all the caps** | The oak front cap; the oak block; the oak **servo cap** under the swing servo, reshaped to the base frame's outline ("the big cap"); and the oak **fin panel** on the fin's outer face. |
| **9. The open issues** | See "Open". |

**The layer stack** (her frame: blades pivot on +Z, so from the face outward):

| | z (her frame) |
|---|---|
| oak block (back face 22 deep at the servo, 6 elsewhere) | −22 / −8 … −2 |
| cam plate 0 | −0.5 … 1.5 |
| leading blade | 2 … 4 |
| cam plate 1 | 6.5 … 8.5 |
| middle blade | 9 … 11 |
| cam plate 2 | 13.5 … 15.5 |
| lower blade | 16 … 18 |
| washer, then the top spacer | 18.05 … 18.55, 18.55 … 19.55 |
| oak cap | 19.55 … 26.55 |

**Plates are 2.0** (Kai's 6061 plate, 2026-12-09; the design started at 3.0). Her pitch was 6.8, now 7.0, and it was
kept when the plates went to 2.0, so the block, cap, carriage, rack and servos didn't move. Each cam plate moved up
1.0 to stay 0.5 under its blade. The spread servo and rack moved 3 mm further out
than hers to fit the carriage between the blade tails and the pinion.

## Base frame (Kai, in Fusion: "that thin tube is not gonna hold the whole thing")

The base is the leaf, the swing servo and the 24T pinion. It sits in **a printed frame**, which slides onto **a rail
block** bolted to **an aluminium side plate** in the crown's front joint:
- **Block:** a 7 mm block between the swing servo's tabs and her leaf. The leaf screws onto it with three M3 × 8
  countersunk into inserts, all inboard of the servo. The servo's tabs are clamped between the block and the oak cap
  below by two M2 × 16.
- **Fin:** a solid fin from the block straight up toward the right hub cover. It is 13–16 mm across and 10–20 mm
  deep, where v2 had a Ø6 tube. Its top has a **dovetail groove** along y.
- **Side plate (2.0 6061, `side_plate`, 2026-12-09)** (Kai: where the wings mount "doesn't make sense ... another
  plate which goes under the hubcaps"):
  - **Where it sits:** right behind the eye back plate's ear, in the crown's front joint, crown x 31.2–47.3 by
    z −25 to −0.8. It is clamped by the ear's own two bolts, between the ear and the straight arm's tab, where two
    DIN 433 washers were going to go.
  - **The stack at each ear bolt, front to back:** the hub cover (the outer bolt only), the ear, the side plate, the
    arm's tab, then the PLA saddle.
  - **What changed round it:** the saddle has a recess for it, open out of its bottom, and the straight arms sit
    1.0 further back (`hardware/cad/master`: `SIDE_*`, `saddle_body`, `arm_frame`).
  - **Making it:** one setup, rear face up: the outline, four Ø3.4 holes, and two countersinks for the rail block.
- **Rail block (printed, `pad_plate`; it was the pad plate):** its back sits flat on the side plate's lower half, held
  by two **M3 × 8 countersunk from behind** through the side plate into M3 heat-set inserts in the block (crown x 35.5
  and 42.5, z −20.3, 7.0 apart so the two countersinks keep a web; inserts Ø4.0 × 7.0, so the screw can't bottom out).
  **Nothing screws into the oak hub cover any more.**
  - The block runs inboard to x 31.5, so the inner insert has 2.0 of wall.
  - Printing: on its end, **front face down**. The insert holes then open upward and the inserts go in square.
    Press them 0.1–0.2 below the back face so the block sits flat on the plate.
  - Fit the block to its side plate **before** the plate goes on the crown. Once the plate is in, the forehead pod
    is 4 mm behind the screws.
  - **Taking off the eye or a hub cover drops the wing.** Slide the wing off its dovetail first (lock screw out).
    The ear bolts are all that hold the side plate.
  - **The side plate can't turn.** The two ear bolts sit side by side, so clamp friction is what stops it turning
    outboard-down. Friction is several times the 5 g moment. If it ever slips, the saddle's recess stops it at 1.7°.
  - The **dovetail rail** along its underside takes the fin: the whole base slides onto it from the front. One
    **M3 × 8** countersunk in from the fin's outer face, into an insert in the rail, stops it sliding off.
  - Its top stays 0.3 under the cover, following the cover's underside. It stops at z −14 inboard, where the cover
    rises toward the eye's flat back plate and saddle. No shim is needed, since nothing pulls it up into the
    cover now.
  - The profile comes from the master's own hub cover mesh: the lowest point of the underside across the pad's width,
    found by vertical rays, each side's cover read separately. v2's pad, cut from a coarser sample, came out 3.5 mm³
    into the cover in the master's check. The exact B-rep check against a solid sewn from that mesh is `check.json` →
    `pad_seat`.
  - It prints standing on its end: the curved top and the dovetail are then in the layer plane, with no supports,
    and the dovetail takes the hanging load along the layers.

The fin can't carry the mounting screws: under it are the servo and its cap, so no driver can reach a screw from
below once the frame is on. Hence the separate block on its own plate.

The fin runs through the one free channel there, found by a voxel map of everything the swing sweeps plus the master
and the head (inboard of the base, beside the 24T pinion). It is clad with a flat 4 mm **oak panel** on its outer
face: z −46.5 to −31.5, every inside corner R 1.65, two M3 × 8 countersunk into inserts, one setup from the outer
face. The **oak servo cap** below has the block's outline, so the base reads as oak with a printed band between. Its
lead slot is cut from the bottom and breaks out through the end wall.

Moving the wing closer to the head, or lower, was scanned too. 7 mm back already brings the folded wing to 0.2 mm
from the under-eye arm and the band. 14 mm back puts the base into the head model. The room nearer the head is used
by the folded pose, as long as her base layout stays as she drew it.

**Turntable axle.** Her sector turns on a 4 × 0.45 brass sleeve in her leaf's bore. The sleeve is 4.1 long,
clamped between the sector's hub and an M3 washer under the leaf by an M3 × 12 socket head into an insert in the top
of the hub. The hub is bored for M3 only, so the sleeve bears on it. That leaves 0.5 of axial play (her 0.4 under the
hub, plus 0.1), where v2 had 3 mm.

## Both wings (Kai: "symmetric on both sides ... their placement might have to just be a little bit different")

The left wing is the right's **mirror image, 21 mm further forward** (three layer pitches), so the two fans pass one
behind the other over the eye. Its base moves forward with it, so it has **its own fin**, running diagonally back to
the pad under the left hub cover (`FIN_L`). The crown's outer parts are mirror-symmetric to within 0.4 mm, so the
left pad seats as the right does.

**The firmware rule: the right (back) wing leads in, or moves with the left; the left never arrives ahead of it.
Folding is the reverse.** From `check.json`, `left.orders_point_cloud`:

| Order | Least gap |
|---|---|
| Together, or the left lagging | 5.0 (the right's lower blade behind the left's leading blade, one layer apart; confirmed in B-rep at the tightest poses, `left.pair_brep`) |
| Right first, then left | 5.0 |
| Left 0.1 ahead of the right, or left first | **0.04 and 0.11: they touch**, within the point cloud's 1 mm sampling (the right's head passing behind the left fan) |

At 24.5 mm forward the gap would be 8.5 mm, but the left wing would stick out further. Files for the left wing:
`step/left/*_L.step` and `stl/left/*_L.stl` (mirror images of the right's parts), plus `step/wing_L_on_crown_{folded,in,spread}.step`.

## Engraving on the blades (Kai chose the feather: "bit thicker, bit deeper, bit more obvious")

`docs/engraving-feather.png` is the depth map. On each blade's visible face it has:
- **a shaft** down the blade, tapering from the root to the tip;
- **tapered barbs** either side, deepest where they leave the shaft and running out to nothing, about 2.5–3.0 apart;
- the odd split in the vane, as real feathers have.

**Depths.** The picture and the stroke data hold the design depths, drawn for 3.0 plate: the shaft 1.0 at the root to
0.35 at the tip, the barbs 0.65. On Kai's 2.0 plate the CAM cuts 0.65 of each (`blades_nc.py`, `ENG_SCALE`), so as
cut the shaft is **0.65 deep at the root to about 0.23**, and the barbs **about 0.42**. The 30° V-bit (T2) leaves
0.65 deep about 0.65 wide (0.35 + the 0.3 tip). Every stroke is clipped where its groove's edge would come within 0.6
of the outline, in the stroke data itself (measured: 0.600 least). Shallower cuts are narrower, so the margin only
grows. It starts 9 mm out from the pivot, beyond the cap.

The strokes are data for the CAM: `engraving/feather_<blade>.json`, polylines of (x, y, depth) in each blade's own
frame, and `*_L.json` for the left wing's mirrored blades. They come from `engraving.py`.

**One setup.** The engraving, the follower spots, the 4.1 bore and the outline are all cut from the visible face (see
"Plates"). The 1.0 follower holes are then hand drilled at the spots.

The other two ideas, `docs/engraving-stars.png` (star-chart sparkles) and `docs/engraving-flow.png` (lines following
the edge), are kept as pictures only. No borders on any of them. The engraving isn't in the STEP files yet; the CAM
reads the strokes.

## Plates (Kai: "What size stock ... are the plates built at? What's the length of each one? And are the cams set up for them?")

**Stock.** All six plates of one wing go on one sheet of **2.0 mm 6061**: 150 × 145 for the right, 150 × 150 for the
left (its mirrored parts nest a little differently). A 150 × 150 offcut per wing does it, or a 300 × 150 cut in two for both wings. The layout is
`docs/plate-nest-R.png` and `-L.png`, with the parts as laid out in `step/plates_{R,L}.step` and the numbers in
`wings.json` → `plates`, all written by `plates.py`.
- **Gaps:** 9.2 between parts. That is each part's own 3.175 channel, twice, plus a 2.85 web left standing, so the
  waste stays joined to the frame for the last freeing cut. Measured exactly on the finished layout, the least gap is
  9.2.
- **Edges:** 10 to the sheet's edge, for tape and clamps.
- **Range:** the program spans up to 132 × 129, inside the Z1's travel (about 175).

**One setup, face up, no flip.** No plate has a feature on its underside:
- **Blades:** visible face up. The feather engraving, a T2 spot at the follower and the 4.1 pivot bore all come from
  the top, then the outline. The 1.0 follower hole is hand drilled at the spot afterwards: there's no 1.0 bit for the
  Z1 since T5 snapped.
- **Cam plates:** her slot, the two 6.4 guide slots and the bolt holes, all through. Cam plate 0's two bolt holes are
  2.5 pilots, thread milled M3.

| Plate | Length × width, mm |
|---|---|
| Leading, middle, lower blade | **100 × 17**, **100 × 19**, **100 × 17** (hers: 127, 90, 77 long) |
| Cam plate 0 (leading), 1, 2 | 39.5 × 35.5, 36.2 × 34.4, 36.2 × 34.4 |

**The cams drive the shortened blades unchanged.** A cam only ever sees its blade's follower and pivot. Both stay
exactly where she put them: her follower centres at (−8.09, 8.31), (−9.24, 3.82), (−9.08, −2.00) in each blade's
frame, and the pivot at the origin. The blade changes only beyond 10 mm from the pivot, on the far side from the
follower. So her slots, copied exactly, still give her angles:
- folded at 12 mm: −14.0°, −23.0°, −33.0°;
- spread at 0 mm: +33.6°, +3.9°, −41.8°.

`check.json` → `mech.follower_paths` shows each follower's centre on its slot's centreline (0.25 each side) over the
whole travel. The shorter blades are lighter, so the fan servo has less to do.

## Parts (each wing)

| Part | Material | File (`step/`, `stl/`) | Size, mm |
|---|---|---|---|
| Leading, middle, lower blade | 6061, 2.0 plate | `blade_*` | 100 × 17–19 |
| Three cam plates | 6061, 2.0 plate | `cam_*` | 36–40 × 34–36 |
| Carriage (rack and comb) | PLA | `carriage` | 12 × 24 × 17 |
| Housing block | oak, 20 (from 21.5 stock) | `block` | 60 × 34 × 20 |
| Front cap | oak, 7 (resawn, or faced down from thicker stock) | `cap` | 57 × 34 × 7 |
| Spacers (3.45, 3.9, 3.9, 1.0 top, and 21.55; Ø6/Ø3.3; the 3.45 and the 21.55 have a Ø9 × 1.0 foot) | PLA | `spacers` | |
| Assembly shim (a fork, two per wing; used only while assembling) | PLA | `assembly_shim` | 20 × 14 × 2.4 |
| Turntable: her half gear with a printed riser and flange to the block; hub bored M3 with an insert from the top | PLA | `sector` | |
| Her 24T and 16T pinions (the 16T now 7 thick) | PLA | `pinion24`, `pinion16` | |
| Her leaf | PLA | `leaf` | 41 × 16 × 3.6 |
| Base frame: block and fin (crown frame) | PLA | `base_frame` | 48 × 39 × 42 |
| Rail block with dovetail (crown frame; was the pad plate) | PLA, printed on its end, front face down; two M3 inserts in its back | `pad_plate` | 23.5 × 8.85 × 17 |
| Side plate (the crown's front joint) | 6061, 2.0 plate, one setup rear face up | `side_plate` | 16.1 × 24.2 × 2.0 |
| Fin panel | oak, 4 (resawn) | `fin_panel` | 15 × 18.5 |
| Servo cap ("the big cap") | oak, a 20 offcut, two setups (the 18.4 outline is cut half from each face) | `cap_servo` | 23.5 × 35 × 18.4 |
| Whole wing on the crown, each body named and coloured by material | | `wing_on_crown_*.step`, `wing_L_on_crown_*.step` | |

One 2.0 6061 sheet takes six plates per wing. Volumes and sizes: `wings.json`.

**Machining** (the blade programs are in `hardware/cnc/wing_blades/`, README there; a separate machining session, "Wing metal parts: Z1 machining helper", writes the cam plates' CAM and helps at the machine):
- **The 2.0 aluminium** (blades and cam plates): **T1**, the single-flute O 3.175, for every outline, bore and slot;
  **T2**, the 30° V-bit, for the engraving and the spots; the **M3 thread mill (T17)** for cam plate 0's two bolt holes
  (or drill 2.5 squarely and hand tap). The blades' 1.0 follower holes are hand drilled. Never T20 on the metal: every pass in 2.0 is shallower than its ~3 mm up-cut zone, which packs
  chips and snaps it. The programs and their limits are in `hardware/cnc/wing_blades/README.md`.
- **The oak** (block, caps, fin panel): **T20, the 3.175 compression bit**, for the outlines, holes and pockets, in
  passes of 6 or more; **T3, the 90° chamfer**, for the countersinks; **T9, the 2.0 corn bit**, for the R 1.0 corners
  of the nut pockets in the cap. No program yet.
- **T2 spot, then a hand drill:** the four Ø1.6 M2 pilots in the oak (block and servo cap). There is no bit for them.

The gears stay printed. Cutting module 1 teeth needs a **0.8 mm** end mill (the rack's gap is 0.84 at working depth).

### Fasteners and bought parts (each wing)

| | Qty | Where |
|---|---|---|
| MG90S | 2 | swing (under the leaf) and fan (in the oak block) |
| M3 × 30 countersunk + M3 nut | 2 | pivot column and rear column, up from the block's back into nuts in the cap |
| 4 × 0.45 brass tube | 3 × 2.1, 1 × 4.1 | blade bearings; turntable sleeve |
| M3 washer | 1 | under the leaf on the turntable axle |
| M3 washer, DIN 433 (6.0 × 3.2 × 0.5) | 6 | both ends of each blade's bearing tube |
| Epoxy | | the two column nuts into the cap |
| 681ZZ bearing, 1 × 3 × 1.5 | 3 | the followers (not on hand; check the size when ordering) |
| 1 × 5 hardened dowel pin | 3 | follower axles, pressed into the blades |
| Loctite 638 (retaining) | | the pins into the blades, the bearings onto the pins |
| M3 × 20 countersunk, 1.0 ground off the tip (19) | 2 | carriage down into cam plate 0 (threaded) |
| M3 × 10 countersunk + heat-set insert | 2 | block onto the turntable riser's flange |
| M3 × 12 socket head + heat-set insert | 1 | turntable axle into her sector's hub (not in the parts on hand; a countersunk on the washer works) |
| M3 × 8 countersunk + heat-set insert | 3 | her leaf onto the base frame |
| M3 × 8 countersunk + heat-set insert | 2 | rail block onto the side plate, from behind |
| M3 × 6 countersunk + a short (≤ 5 mm) heat-set insert | 1 | lock: fin onto the rail block's dovetail. The pocket is 5.2–5.8 deep on the sloping flank; a longer insert stands proud and jams the groove. With the wing folded, only a 2 mm L-key reaches it. |
| M3 × 8 countersunk + heat-set insert | 2 | oak fin panel |
| M2 × 8 | 2 | fan servo's tabs into the oak block (1.6 pilots, 6 deep) |
| M2 × 16 | 2 | swing servo: down through the base frame and its tabs into the oak cap's rim (1.6 pilots, 9.5 deep) |
| M2 horn screws (with the servos) | 2 | pinions onto the splines |

M3 lengths assume the countersunk M3s on hand come in these lengths. Check before cutting the block and cap.

## Assembly (each wing)

The head is stacked on its two column bolts, standing up from the block. The cam plates' guide slots are closed, so
each plate has to come down over the columns, with its blade in between.

1. **Blades:** press a 1 × 5 dowel into each follower hole from the visible face, flush, with Loctite 638 (3.0
   stands below). Then glue a 681ZZ's inner ring onto it, also with 638, 0.75 below the blade's underside: use a 0.75
   shim. Glue only the inner ring, and check the outer ring spins free.
2. **Block:** screw the turntable riser's flange on (two M3 × 10 down from the block's face). Do this first: cam
   plate 0 covers those screws from now on. Drop the fan servo into its pocket and screw its tabs down (M2 × 8)
   before the pinion goes on, because one tab screw is under the pinion.
3. **Columns:** push both M3 × 30 up through the block from its back, so they stand as posts. Slide the 21.55 spacer
   onto the rear post.
4. **Stack, from the block up:**
   - the 3.45 spacer on the pivot post, foot down (the 21.55 on the rear post went on foot down in step 3);
   - cam plate 0, down over both posts;
   - a washer, a bearing tube, then the leading blade, its follower into cam plate 0's slot, then a washer;
   - an **assembly shim** on the leading blade, its slot round the pivot post, pointing away from the follower;
   - the 3.9 spacer, then cam plate 1, which rests on the shim at its working height;
   - a washer, a tube, the middle blade (follower into cam plate 1's slot), a washer;
   - the second shim on the middle blade, the 3.9 spacer, cam plate 2, a washer, a tube, the lower blade, a washer;
   - the 1.0 top spacer.

   The shims are there because at 2.0 each cam plate sits 2.5 over the blade below it, and nothing holds it up until
   the carriage is on. Without them, plates 1 and 2 drop onto the blades, the followers can't reach their slots, and
   the comb meets the tabs 2.5 too low.
5. **Carriage:** slide it on along y. Its comb is open at both ends, so plates 1 and 2's tabs run into the comb and
   plate 0's tab passes underneath. Then two M3 × 20 go down from its top into cam plate 0's threads. Pull both shims
   out sideways.
6. **Pinion:** her 16T pinion onto the fan servo's spline, meshed with the rack: fan folded, servo at its folded
   end. Horn screw in.
7. **Cap:** epoxy the two nuts into its pockets the day before. Cap on, M3 × 30s tightened from the block's back. Run the fan servo through its
   travel.
8. **Turntable:** insert into the top of the sector's hub. Then sleeve through the leaf, washer under it, M3 × 12 up
   into the insert.
9. **Base:** swing servo into the oak cap. Base frame on top, two M2 × 16 down through it and the tabs into the cap's
   rim. Leaf onto the frame (three M3 × 8), with the 24T pinion on the spline, meshed with the wing folded and the
   servo at its folded end.
10. **On the crown:**
    - First, on the bench: screw each rail block onto its side plate, two M3 × 8 countersunk from behind into the
      block's inserts.
    - When the crown's front goes together, each side plate goes over its straight arm's tab, in the saddle's
      recess, under the eye back plate's ear. The ear bolts clamp it: the inner M3 × 12, then the outer M3 × 16
      through the hub cover.
    - Slide the base frame's groove onto the rail from the front, fit the lock screw, and screw the oak fin panel
      on. Nothing is drilled into the hub covers.
11. **Leads:** the fan servo rides on the turntable. Leave a loop round the axle for the 157.5°.

## Checks (`check.json`; `wings_check.py all`)

- **The mechanism against itself**, over the full cam travel: no clash. The followers run 0.25 in their slots, and
  the cam plates 0.2 on the column spacers.
- **Everything that swings against the base**, over the whole motion: no clash. The base frame is 0.75 from the
  turntable washer, 1.4 from the 24T pinion and 4.05 from the sector. The turntable has 0.1 at the washer and 0.4
  under the hub (its axial play). The only overlaps are the intended spline press fits and threads (`press_fits`).
- **Gears:** both mesh without overlap at every pose. The turntable runs at 0.16 and the rack at 0.144 least.
  They are also truly in mesh: turned off its phase at every step, each pinion hits a tooth both ways. That is ±3° for
  the 24T over the whole swing, and ±2° for the 16T from s −0.25 to 12.25. An overlap check alone had passed a
  pinion with no tooth in reach, which is how the 4-tooth rack got through.
- **End stops:** the fan's stops are her slot ends. A follower reaches its slot end 0.14–0.3 mm past each end of the
  12 mm (the leading one first: 0.14 mm, 1.0° of servo), so set the fan servo's end points within 1° of 0 and 85.94°.
  Past that, the slot ends become hard stops and the servo stalls against them. The turntable stops at the servo's end
  points, inside her teeth (7.5° spare at the in end, 15° at the folded end). The folded end is short of her 180°
  because the longer v3 head would reach the band there.
- **Against the crown**, 108 poses, right wing: the eye, the oak front, the CNC eye back, the sun-rays and stones,
  both hub covers, the saddle, the band, every electrode arm (the third set at θ 74, from the headband's 2026-12-09
  11:33 export, and the under-eye pair included) and the head model. Least clearances:
  - the folded cap: 3.8 to the band and the under-eye arm;
  - the pad plate: 2.8 to the eye's flat back plate, 3.0 to the saddle and 4.2 to the sun-ray arm;
  - the block: 6.0 to the green stone;
  - the head model: 11.2.

  The pad plate seats exactly 0.3 under the hub cover, with no overlap (`pad_seat`: B-rep, both sides).
- **The left wing:** the same against the master on its side (`left.least_by_master`: 2.8 to the flat back plate,
  3.15 to the saddle), its own fin against its sweep (`left.frame`), and the pair (`left.pair_brep`,
  `left.orders_point_cloud`).
- **Coverage and view** (`coverage`): spread, the blades cover 28% of the eye opening. With v2's 148/104/88 mm blades
  it was 42%. The view numbers are the share of each eye's forward window covered, per wing and for both.
- **Independent review** (2026-12-09): four read-only reviewers, each checked by a skeptic: machining, assembly,
  mechanism and docs. What they confirmed is fixed here: the carriage inserts, the sealed pad screws, the leaf screws,
  the two lead slots, the turntable's float, the engraving's edge margin, the nest's web, both-wing view numbers,
  screw lengths, the panel's bevel, the spacer lengths and the assembly order.
- **Second review, after the change to 2.0** (2026-12-09 evening; mechanism, assembly, docs, each checked by a
  skeptic). Fixed:
  - the bearing tubes sinking into the PLA spacers (now steel washers);
  - cam plates 1 and 2 dropping during assembly (now the shims);
  - the loose cap nuts (now epoxied);
  - **the rack had only 4 teeth, so the fan couldn't fold fully or spread from rest** (now toothed end to end);
  - the cassette had no lower stop but the carriage-bolt tips (now the spacer feet, with the bolts ground to 19);
  - the blank plate-nest pictures;
  - the STEP colours of the column parts;
  - every 3.0 number left in the text.
- **The cam-plate check** (2026-12-09, before Kai cut the left set): four lenses (tolerances, the fixes still needed,
  the programs against the STEPs, and function), each claim checked by two skeptics.
  - **Verdict: the cam plates are final as cut.** The left set is the right set turned over (symmetric difference
    0.0000 mm³), and the programs cut the STEP shapes.
  - **Found and fixed elsewhere:**
    - the sliding followers lock near spread → rolling followers ("Drive");
    - the cassette yawed on loose spacers → Ø6.15 spacers;
    - the shimmed plates met the comb mouths 0.1 low → a 0.5 lead-in on each comb slot;
    - over-tightening the carriage bolts creeps the PLA → 0.1–0.2 N·m.

## Open, and what it costs

- **Each base sits in front of its own eye.** Each base takes about 45% of its eye's forward window (az ±35°,
  el −15…35°), folded or not: 45.3% right, 46.2% left. With both wings spread, 78% of the right eye's window and 76%
  of the left's is covered (`coverage.view_blocked`). That is her base layout: the only side of the turntable the swinging head
  leaves free is inboard, under the eye. Turning the swing servo to point forward doesn't help (46%), because the
  block still has to reach back to the fin. Fixing it means a different base layout, for example the leaf and swing
  servo under the folded position, with a new pinion position on the half gear.
- **Spread, the lower blade crosses in front of the right eye.** At 100 mm the lower blade is longer than hers.
- **Coverage fell to 28%** with the shorter blades (Kai asked for about 100).
- **The fans need two hand-soldered wires** on rev1 (LED10 and LED11, above). The firmware's movement rule is done.
- The turntable teeth leave 7.5° and 15°. If you want more swing, the half gear needs more teeth.
- No CAM yet for the oak parts (block, caps, fin panel). The blades, cam plates and engraving have programs in
  `hardware/cnc/wing_blades/`.
- The head model has no nose or brow. The parts in front of the face are checked against it only.

## Making it

Print files for both wings' printed parts: `hardware/print/wings_1209/`. Metal and oak CAM: `hardware/cnc/wing_blades/` and the machining session.


```bash
~/.local/share/crown-cad/bin/python -I wings.py
~/.local/share/crown-cad/bin/python -I plates.py
~/.local/share/crown-cad/bin/python -I engraving.py
~/.local/share/crown-cad/bin/python -I wings_check.py all
~/.local/share/crown-cad/bin/python -I wings_render.py
```

`wings_render.py` and the checks cache the master's meshes in `docs/.scene.npz`. When the master or the headband
changes, move the old cache aside and rebuild it with `~/.local/share/crown-cad/bin/python -I tools/scene.py
docs/.scene.npz`. `tools/` holds the renderer, the mesh reader and the scene loader.
Rationale lives here; the code keeps pointers to these sections.
