# Wings: where we left off (2026-12-09, evening)

Start here, then `../README.md` (the full write-up). The 14:45 version of this page is
`../superseded/handoff_before_2mm_review.md`.

## State

- **Design: v3 on Kai's 2.0 plate, built and checked.** `wings.py`, `plates.py`, `engraving.py`, `wings_check.py`,
  `wings_render.py`. The outputs are `step/`, `stl/`, `step/left/`, `stl/left/`, `engraving/`, `wings.json` and
  `check.json`.
  - **Plates 2.0, layer pitch 7.0.** Cam plates at z −0.5, 6.5, 13.5; blades at 2, 9, 16.
  - **Pivot column:** spacer, washer, tube with its blade, washer, and so on, then a 1.0 top spacer up to the cap.
    The tubes are 2.1 long with steel DIN 433 washers at both ends. The spacers are 3.45, 3.9, 3.9, 1.0 and the 21.55
    rear one; the 3.45 and the 21.55 have a Ø9 × 1.0 foot, the cassette's lower stop.
  - **Carriage:** toothed end to end. Its two M3 × 20 countersunk bolts are ground to 19.
  - **Followers roll:** a 681ZZ (1 × 3 × 1.5) on a 1 × 5 dowel pressed into a 1.0 hole, hand drilled at the T2 spot.
    Sliding grubs lock near spread: the leading follower is driven at 6.8° there, so it locks at μ ≥ 0.12 (README
    "Drive", `check.json` → `mech.drive`).
  - **Printed spacers Ø6.15** (about 6.3 printed) for a close slide in the 6.4 guide slots. The carriage comb has
    0.5 lead-ins.
  - **The two wings:** 5.0 apart under the movement rule.
- **Second review (after the 2 mm change), fixed:**
  - the tube ends would have sunk into the PLA spacers and clamped the blades → steel washers;
  - cam plates 1 and 2 drop during assembly at 2.0 → two printed fork shims (`assembly_shim`, step 4);
  - the cap nuts were loose and the cap held only by friction → nuts epoxied in;
  - **the rack had only 4 teeth** (her 7 sat on the wrong end for the travel her slots force), so the fan pinion ran
    off past s ≈ 8: it couldn't fold fully or spread from rest → the carriage is toothed end to end, at her pitch and
    phase. It is now truly in mesh from s −0.25 to 12.25 (±2° off phase always hits a tooth), and
    `wings_check.gear_mesh` tests that at every pose;
  - the cassette's only lower stop was the carriage-bolt tips → a Ø9 × 1.0 foot on the first pivot spacer and on the
    rear spacer, 0.5 under plate 0, and the bolts ground to 19 so the tips sit flush with plate 0;
  - the blank plate-nest pictures;
  - STEP colours on multi-solid parts;
  - all the 3.0 numbers left in the README.

  None of it touches the cam plates or the oak.
- **Cam-plate check (before the left set was cut):** final as cut. The left set is the right set turned over. Kai was
  told to go ahead with it through the machining session. What it found went into the followers (now rolling), the
  spacers (Ø6.15) and the comb (lead-ins); README "Checks".
- **Cut:** the right and left lower blades (2.0). The blade geometry is frozen.
- **Fusion:** the master is saved as **version 19** (Kai: "Save the master", 2026-12-09 about 23:00). Since v18 it
  adds:
  - the 2.0 eye back plate;
  - the saddle rebuilt with its land, pockets and recesses, and the straight arms 1.0 back;
  - the wings re-imported with their **side plates and rail blocks**.

  `check` finds 0 among 268 solids, and `meshcheck` 0. The 53 bodies per wing include the side plate.
- **Wing mount (Kai: "the wings"):** each wing's base slides onto a printed rail block. That block is bolted to a
  2.0 aluminium **side plate**, clamped by the eye back plate's two ear bolts in the crown's front joint. Nothing
  screws into the oak hub covers any more (README "Base frame"). An independent review found two faults, both
  fixed: overlapping countersinks and a thin insert wall.
- **Etiquette when touching Fusion:** Kai works in "IMU Calibration Rig v1". Each call switches to the master, runs one
  stage, and switches back. Never save without his word.
- **Nothing is committed or printed.**

## Firmware (2026-12-09)

`software/firmware/bc_eye`. It compiles and isn't flashed; the README's "How it moves" → "Firmware" has the details.
- **Channels:** four wing servos. The swings are LED3 (left, `J22.1`) and LED4 (right, `J22.2`). The fans are
  **LED10** (right) and **LED11** (left), hand-wired from U22 pins 17 and 18, because rev1 doesn't bring them out.
- **Moves:** `actuators_wings(stage)` with four stages:
  - opening: swing in, right first; then the fans spread;
  - closing: the fans fold; then swing out, left first.

  The reveal, boot homing and the console (`wings in|spread|fold|out`) use it.
- **Angles** (`config.h`, BENCH): swing 11/169, fan 47/133, the left mirrored about 90. If a servo turns the wrong
  way on the bench, swap its two numbers.
- **Build:** the restructure's pre-script paths are fixed. The build now stops at a real guard: `config.yaml` changed
  after `dsp_params.h` was generated. Regenerating it is EEG tuning, so it's Kai's call.

## Handed on

- **Metal CAM and the oak CAM:** the machining session, "Wing metal parts: Z1 machining helper"
  (`local_678768b7-…`), in `hardware/cnc/`. The blade programs are in `hardware/cnc/wing_blades/` (README there);
  the cam plates are `cams_nc.py` there. The oak parts (block, cap, servo cap, fin panel) were asked for at about
  17:55.
- **Side plates' CAM:** `hardware/cnc/wing_blades/nc/side_plates/side_plates_ONE_FILE_holes_csk_outline_T1_T3_T1.cnc`.
  Both plates in one file on a 24.9 × 66.4 patch of 2.0, about 5 min plus two tool changes; checks pass.
- **Print files, both wings, sliced and not printed:** `hardware/print/wings_1209/` (README there). Send the
  `_bbs` copies.
  - `Wings_precision_A1_PLA_bbs.gcode.3mf`: carriages, sectors, pinions and spacers, at 0.12. 2 h 42 m, 25.1 g.
    Spacers as sliced: 3.44, 3.92, 3.92, 1.04 and 21.56.
  - `Wings_frames_A1_PLA_bbs.gcode.3mf`: base frames, rail blocks (front face down, insert holes up), leaves and four
    shims, at 0.20. 2 h 09 m, 35.1 g; re-sliced for the 22:33 rail blocks.
  - Both are from the 18:42 parts: the toothed carriage with its comb lead-ins, and the Ø6.15 footed spacers.
  - After printing: pull the tree-support trunk out of the right base frame's servo pocket and bore.

## Open items (in the README's "Open" section)

- **Each base sits in front of its own eye**, blocking about 45% of that eye's forward view; both wings spread cover
  about 78% (right) and 76% (left). Fixing it needs a different base layout: the leaf and swing servo under the
  folded position. Not started.
- **To buy (both wings):**
  - for the side plates: four M3 × 8 countersunk, four M3 heat-set inserts, two short (≤ 5 mm) inserts and two
    M3 × 6 countersunk for the locks;
  - for the 2.0 eye back plate: four M2.5 × 8 button heads and four ISO 7089 M2.5 washers (5.0 OD);
  - six 681ZZ bearings (1 × 3 × 1.5), six 1 × 5 hardened dowels, Loctite 638, 12 DIN 433 M3 washers, 4 × 0.45 brass tube, epoxy for the cap nuts, M3 × 12
  socket head (or a countersunk one on a washer). Kai was recommended a **0.8 × 5.5** end mill if he ever wants to
  cut gears.

## Kai's decisions this round (keep them)

- **His list:**
  - machinable, with caps and a better housing;
  - M3 bolts instead of pins;
  - the cassette either CNC'd or much stronger;
  - much more wall behind the slots;
  - "3 holes" = spacers with a bolt all the way through, read as the blade pivot;
  - keep her essence;
  - blades about 100 mm.
- **In Fusion:** "that thin tube is not gonna hold the whole thing": a printed frame, clad in wood. Moving closer to
  the head was scanned, and there's no room with her base layout.
- **Both wings:** symmetric but slightly different placement, so the left is the mirror, 21 mm forward.
- **Engraving:** the feather veining, "bit thicker, bit deeper, bit more obvious". On 2.0 the CAM cuts 0.65 of the
  design depths (shaft 0.65 at the root, barbs about 0.42), 30° V-bit.
- **Plate:** "the plate's 2 mil thick". The stock is the strips and offcuts in `hardware/cnc/wing_blades/README.md`.
- **Thread mill:** he has an M3 thread mill. His corn-cob bits only bore aluminium at very light passes.

## Rebuild

```bash
cd /Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings
~/.local/share/crown-cad/bin/python -I wings.py
~/.local/share/crown-cad/bin/python -I plates.py
~/.local/share/crown-cad/bin/python -I engraving.py
~/.local/share/crown-cad/bin/python -I wings_check.py all     # about 15 min
~/.local/share/crown-cad/bin/python -I wings_render.py
```

Then the master, one stage per Fusion call (`../../master/docs/handoff.md`, "Rebuild"): `stage('wings', 0)`, `1`,
`2`, `3`, then `check`, then `meshcheck`.

## Backups

- `superseded/wings_v3_3mm_plates.py` is the 3.0 design, and `superseded/*_before_2mm_review.md` are the docs before
  the second review.
- `superseded/v2_printed_frame/` holds v2's scripts, outputs and pictures, plus the old scene cache.
- `superseded/v1_hinge_across/` holds v1.
