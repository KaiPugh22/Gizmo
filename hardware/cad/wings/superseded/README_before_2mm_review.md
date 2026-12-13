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

**Nothing is printed, cut or committed.**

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

**The cam profile is hers, unchanged.** Each slot is the path of its follower under her linear law. Her slot
outlines are copied into the new plates exactly. The followers ride on the slot centrelines with 0.25 mm each side
over the whole travel (`check.json`, `mech.follower_paths`).

## The head (what changed, and why)

Her solids kept as she drew them: the cam slots, the follower positions, the blade outlines' root, both pinions'
tooth profiles, the rack's teeth, the half gear, the leaf, the turntable offsets (24 along the wing, 42 behind the
blades), and both ratios.

| Kai's item | What it is now |
|---|---|
| **1. Caps and a better housing; fix the fan servo** | **Oak block** (20 thick, from 21.5 stock so both faces are milled; two setups). The fan servo drops into a pocket from the front, and its tabs screw onto the block's face with two M2 × 8 into 1.6 pilots. The servo lead leaves through a slot cut from the back, in the boss under the pocket's far end. **Oak front cap** (7 thick) over the whole head, with a 1.0 chamfer round its face. The column nuts sit in pockets underneath, exactly a nut deep, so the cap is held with no play. |
| **2. M3 bolts instead of pins** | The blade pivot and the rear guide are each **one M3 × 30 countersunk bolt**, up from the block's back into a nut in the cap. The **followers are M3 × 5 grub screws** in M3 holes thread-milled right through each blade. Each sits flush with the visible face and stands 3.0 below, right through its 2.0 cam plate. Through holes let every plate be cut in one setup. The hole is on the blade's tail, and the cap's outline is grown to cover every follower end through the whole travel. The cam plates are held to the carriage by **two M3 × 20 countersunk down from the carriage's top, threaded into cam plate 0** (thread-milled like the followers). There's no insert or nut, because the carriage's roof over plate 2 is only 2.95. |
| **3. The cam cassette: machinable or much stronger** | Three **3.0 6061 cam plates**, each carrying her slot exactly. They slide on the two columns' spacers in 6.4 slots: the pivot column at the front and the rear guide at (−19.5, 8), clear of the blade tails. Behind the blades a **printed carriage** clamps the three plates in a comb and carries **her rack's teeth, 7 thick** (hers were 2.5). Her 16T pinion is 7 thick to match. Her spine, T-slot and printed plates are gone. |
| **4. The slots on the right need far more wall** | Her plates left 0.4 mm behind the slot, on the pivot side. Each plate's outline is now **4.5 mm round its slot** and 4 round each guide slot, in 6061 instead of PLA. |
| **5. Three holes: spacers and a bolt all the way through** | Read as the blade pivot (the three blades' holes). The column from the block to the cap is a spacer, a 3.1 brass bearing tube carrying a blade, a spacer, and so on, then a washer, all on one M3 bolt. The column is clamped hard, and each blade turns freely on its tube with 0.1 end float. The spacers are printed at the lengths the column needs: 3.95, 4.9, 4.9, a 1.5 top spacer up to the cap, and 21.55 for the rear column. The tubes are 2.1 long. |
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
| top spacer | 18.05 … 19.55 |
| oak cap | 19.55 … 26.55 |

**Plates are 2.0** (Kai's 6061 plate, 2026-12-09; the design started at 3.0). Her pitch was 6.8, now 7.0, and it was
kept when the plates went to 2.0, so the block, cap, carriage, rack and servos didn't move. Each cam plate moved up
1.0 to stay 0.5 under its blade. The spread servo and rack moved 3 mm further out
than hers to fit the carriage between the blade tails and the pinion.

## Base frame (Kai, in Fusion: "that thin tube is not gonna hold the whole thing")

The base is the leaf, the swing servo and the 24T pinion. It now sits in **a printed frame** with **a separate pad
plate**:
- **Block:** a 7 mm block between the swing servo's tabs and her leaf. The leaf screws onto it with three M3 × 8
  countersunk into inserts, all inboard of the servo. The servo's tabs are clamped between the block and the oak cap
  below by two M2 × 16.
- **Fin:** a solid fin from the block straight up toward the right hub cover. It is 13–16 mm across and 10–20 mm
  deep, where v2 had a Ø6 tube. Its top has a **dovetail groove** along y.
- **Pad plate (printed, separate):** screwed up into the hub cover first, with two **M3 × 16** in counterbores. Each
  has 4 mm of PLA under its head and 11.4–11.7 mm in the oak, so the pilots are Ø2.5 × 13.5. A **dovetail rail** along
  its underside takes the fin: the whole base slides onto it from the front, and one **M3 × 8** countersunk in from the
  fin's outer face, into an insert in the rail, stops it sliding off.
  - Its top is 0.3 under the cover everywhere; a shim takes that up. It stops at z −14 inboard, where the cover
    rises toward the eye's flat back plate and saddle.
  - The profile comes from the master's own hub cover mesh: the lowest point of the underside across the pad's width,
    found by vertical rays, each side's cover read separately. v2's pad, cut from a coarser sample, came out 3.5 mm³
    into the cover in the master's check. The exact B-rep check against a solid sewn from that mesh is `check.json` →
    `pad_seat`.
  - It prints standing on its end: the curved top and the dovetail are then in the layer plane, with no supports,
    and the dovetail takes the hanging load along the layers.

The pad screws had to come out of the fin: under the pad the fin is solid, and under the fin are the servo and its
cap, so no driver can reach a screw from below once the frame is on.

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
| Together, or the left lagging | 5.0 mm since the plates went to 2.0 (4.0 at 3.0) (the right's lower blade behind the left's leading blade, one layer apart; confirmed in B-rep at the tightest poses, `left.pair_brep`) |
| Right first, then left | 4.0 |
| Left 0.1 ahead of the right, or left first | **0.01 and 0.11: they touch**, within the point cloud's 1 mm sampling (the right's head passing behind the left fan) |

At 24.5 mm forward the gap would be 7.5 mm, but the left wing would stick out further. Files for the left wing:
`step/left/*_L.step` and `stl/left/*_L.stl` (mirror images of the right's parts), plus `step/wing_L_on_crown_{folded,in,spread}.step`.

## Engraving on the blades (Kai chose the feather: "bit thicker, bit deeper, bit more obvious")

`docs/engraving-feather.png` is the depth map. On each blade's visible face it has:
- **a shaft** down the blade, 1.0 deep at the root tapering to 0.35 at the tip;
- **tapered barbs** either side, 0.65 deep where they leave the shaft and running out to nothing, about 2.5–3.0 apart;
- the odd split in the vane, as real feathers have.

It is cut with the 30° V-bit (T2), so 1.0 deep is 0.54 wide. Every stroke is clipped where its groove's edge would
come within 0.6 of the outline. That is done in the stroke data itself (measured: 0.600 least), so the picture is
exactly what the CAM gets. It starts 9 mm out from the pivot, beyond the cap.

The strokes are data for the CAM: `engraving/feather_<blade>.json`, polylines of (x, y, depth) in each blade's own
frame, and `*_L.json` for the left wing's mirrored blades. They come from `engraving.py`.

**One setup.** The engraving, the through follower holes, the 4.1 bore and the outline are all cut from the visible
face (see "Plates").

The other two ideas, `docs/engraving-stars.png` (star-chart sparkles) and `docs/engraving-flow.png` (lines following
the edge), are kept as pictures only. No borders on any of them. The engraving isn't in the STEP files yet; the CAM
reads the strokes.

## Plates (Kai: "What size stock ... are the plates built at? What's the length of each one? And are the cams set up for them?")

**Stock.** All six plates of one wing go on one sheet of **2.0 mm 6061, 150 × 145 mm**: three blades and three cam
plates. A 150 × 150 offcut per wing does it, or a 300 × 150 cut in two for both wings. The layout is
`docs/plate-nest-R.png` and `-L.png`, with the parts as laid out in `step/plates_{R,L}.step` and the numbers in
`wings.json` → `plates`, all written by `plates.py`.
- **Gaps:** 9.2 between parts. That is each part's own 3.175 channel, twice, plus a 2.85 web left standing, so the
  waste stays joined to the frame for the last freeing cut. Measured exactly on the finished layout, the least gap is
  9.2.
- **Edges:** 10 to the sheet's edge, for tape and clamps.
- **Range:** the program spans 132 × 124, inside the Z1's travel (about 175).

**One setup, face up, no flip.** No plate has a feature on its underside:
- **Blades:** visible face up. The feather engraving, the M3 follower hole (2.5 pilot, then thread milled through)
  and the 4.1 pivot bore all come from the top, then the outline.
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
| Spacers (3.95, 4.9, 4.9, 1.5 top, and 21.55; Ø6/Ø3.3) | PLA | `spacers` | |
| Turntable: her half gear with a printed riser and flange to the block; hub bored M3 with an insert from the top | PLA | `sector` | |
| Her 24T and 16T pinions (the 16T now 7 thick) | PLA | `pinion24`, `pinion16` | |
| Her leaf | PLA | `leaf` | 41 × 16 × 3.6 |
| Base frame: block and fin (crown frame) | PLA | `base_frame` | 48 × 39 × 42 |
| Pad plate with dovetail rail (crown frame) | PLA, printed on its end | `pad_plate` | 21 × 8 × 19.5 |
| Fin panel | oak, 4 (resawn) | `fin_panel` | 15 × 18.5 |
| Servo cap ("the big cap") | oak, a 20 offcut, two setups (the 18.4 outline is cut half from each face) | `cap_servo` | 23.5 × 35 × 18.4 |
| Whole wing on the crown, each body named and coloured by material | | `wing_on_crown_*.step`, `wing_L_on_crown_*.step` | |

One 3.0 6061 sheet takes six plates per wing. Volumes and sizes: `wings.json`.

**Machining** (the blade programs are in `hardware/cnc/wing_blades/`, README there; a separate machining session, "Wing metal parts: Z1 machining helper", writes the cam plates' CAM and helps at the machine):
- **T20, the 3.175 compression bit:** every outline, the 3.4 and 4.1 holes, the 6.4 slots and the pockets.
- **T3, the 90° chamfer:** the countersinks.
- **T9, the 2.0 corn bit:** only the 2.5 pilots for the thread-milled holes (three followers and cam plate 0's two
  bolt holes per wing; light passes in aluminium), and the R 1.0 corners of the nut pockets in the cap.
- **The M3 thread mill:** those five holes.
- **T2 spot, then a hand drill:** the four Ø1.6 M2 pilots in the oak (block and servo cap). There is no bit for them.

The gears stay printed. Cutting module 1 teeth needs a **0.8 mm** end mill (the rack's gap is 0.84 at working depth).

### Fasteners and bought parts (each wing)

| | Qty | Where |
|---|---|---|
| MG90S | 2 | swing (under the leaf) and fan (in the oak block) |
| M3 × 30 countersunk + M3 nut | 2 | pivot column and rear column, up from the block's back into nuts in the cap |
| 4 × 0.45 brass tube | 3 × 2.1, 1 × 4.1 | blade bearings; turntable sleeve |
| M3 washer | 1 | under the leaf on the turntable axle |
| M3 × 5 grub screw | 3 | followers (not in the parts on hand) |
| M3 × 20 countersunk | 2 | carriage down into cam plate 0 (threaded) |
| M3 × 10 countersunk + heat-set insert | 2 | block onto the turntable riser's flange |
| M3 × 12 socket head + heat-set insert | 1 | turntable axle into her sector's hub (not in the parts on hand; a countersunk on the washer works) |
| M3 × 8 countersunk + heat-set insert | 3 | her leaf onto the base frame |
| M3 × 16 | 2 | pad plate up into the hub cover's underside (Ø2.5 × 13.5 pilots) |
| M3 × 8 countersunk + heat-set insert | 1 | lock: fin onto the pad plate's rail |
| M3 × 8 countersunk + heat-set insert | 2 | oak fin panel |
| M2 × 8 | 2 | fan servo's tabs into the oak block (1.6 pilots, 6 deep) |
| M2 × 16 | 2 | swing servo: down through the base frame and its tabs into the oak cap's rim (1.6 pilots, 9.5 deep) |
| M2 horn screws (with the servos) | 2 | pinions onto the splines |

M3 lengths assume the countersunk M3s on hand come in these lengths. Check before cutting the block and cap.

## Assembly (each wing)

The head is stacked on its two column bolts, standing up from the block. The cam plates' guide slots are closed, so
each plate has to come down over the columns, with its blade in between.

1. **Blades:** turn an M3 × 5 grub screw into each follower hole from the visible face, with Loctite 243, flush
   with that face (3.0 stands proud underneath).
2. **Block:** screw the turntable riser's flange on (two M3 × 10 down from the block's face). Do this first: cam
   plate 0 covers those screws from now on. Drop the fan servo into its pocket and screw its tabs down (M2 × 8)
   before the pinion goes on, because one tab screw is under the pinion.
3. **Columns:** push both M3 × 30 up through the block from its back, so they stand as posts. Slide the 21.55 spacer
   onto the rear post.
4. **Stack, from the block up:**
   - the 3.95 spacer on the pivot post;
   - cam plate 0, down over both posts;
   - a bearing tube, then the leading blade, its follower into cam plate 0's slot;
   - the 3.9 spacer, cam plate 1, a tube, the middle blade;
   - the 3.9 spacer, cam plate 2, a tube, the lower blade;
   - the washer.
5. **Carriage:** slide it on along y. Its comb is open at both ends, so plates 1 and 2's tabs run into the comb and
   plate 0's tab passes underneath. Then two M3 × 20 go down from its top into cam plate 0's threads.
6. **Pinion:** her 16T pinion onto the fan servo's spline, meshed with the rack: fan folded, servo at its folded
   end. Horn screw in.
7. **Cap:** nuts into its pockets, cap on, M3 × 30s tightened from the block's back. Run the fan servo through its
   travel.
8. **Turntable:** insert into the top of the sector's hub. Then sleeve through the leaf, washer under it, M3 × 12 up
   into the insert.
9. **Base:** swing servo into the oak cap. Base frame on top, two M2 × 16 down through it and the tabs into the cap's
   rim. Leaf onto the frame (three M3 × 8), with the 24T pinion on the spline, meshed with the wing folded and the
   servo at its folded end.
10. **On the crown:** drill two Ø2.5 × 13.5 pilots in the hub cover's underside at crown (±37.5, 111.5) and
    (±52, 111.5), using the pad plate as a guide. Screw the pad plate up with a 0.3 shim. Slide the base frame's
    groove onto the rail from the front and fit the lock screw. Screw the oak fin panel on.
11. **Leads:** the fan servo rides on the turntable. Leave a loop round the axle for the 157.5°.

## Checks (`check.json`; `wings_check.py all`)

- **The mechanism against itself**, over the full cam travel: no clash. The followers run 0.25 in their slots, and
  the cam plates 0.2 on the column spacers.
- **Everything that swings against the base**, over the whole motion: no clash. The base frame is 0.75 from the
  turntable washer, 1.4 from the 24T pinion and 4.05 from the sector. The turntable has 0.1 at the washer and 0.4
  under the hub (its axial play). The only overlaps are the intended spline press fits and threads (`press_fits`).
- **Gears:** both mesh without overlap at every pose: the turntable with 0.16 backlash, the rack 0.15–0.26.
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

## Open, and what it costs

- **Each base sits in front of its own eye.** Each base takes about 45% of its eye's forward window (az ±35°,
  el −15…35°), folded or not: 45.3% right, 46.2% left. With both wings spread, 78% of the right eye's window and 77%
  of the left's is covered (`coverage.view_blocked`). That is her base layout: the only side of the turntable the swinging head
  leaves free is inboard, under the eye. Turning the swing servo to point forward doesn't help (46%), because the
  block still has to reach back to the fin. Fixing it means a different base layout, for example the leaf and swing
  servo under the folded position, with a new pinion position on the half gear.
- **Spread, the lower blade crosses in front of the right eye.** At 100 mm the lower blade is longer than hers.
- **Coverage fell to 28%** with the shorter blades (Kai asked for about 100).
- **The fans need two hand-soldered wires** on rev1 (LED10 and LED11, above). The firmware's movement rule is done.
- The turntable teeth leave 7.5° and 15°. If you want more swing, the half gear needs more teeth.
- No CAM yet for any of the parts (plates, oak, engraving).
- The head model has no nose or brow. The parts in front of the face are checked against it only.

## Making it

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
