# Wings: where we left off (2026-12-10, the polish)

Start here, then `../README.md` (the full write-up). This page as it was on 2026-12-09 evening is
`../superseded/polish_2026-12-10/docs/handoff.md`; the 14:45 one is `../superseded/handoff_before_2mm_review.md`.

## State

- **Design: v3 on Kai's 2.0 plate, polished 2026-12-10, built and checked.** `wings.py`, `plates.py`, `engraving.py`,
  `wings_check.py`, `wings_render.py`. The outputs are `step/`, `stl/`, `step/left/`, `stl/left/`, `engraving/`,
  `wings.json` and `check.json`. Before and after: `polish-2026-12-10.png` in this folder.
- **The polish (Kai, 2026-12-10):** shorten and restructure "sector 3" (the riser) "in a more logical way"; sit "a
  little bit closer"; remove the block's "step that doesn't need to be there"; a rack "machined downwards" with tapered
  bits from his 10 mm aluminium; a "stronger" metal mount from the plate to the wing; smooth the angle between the fin
  and the block "where the gears sit, the plate on that"; "overall some polish". Four lenses, each reviewed by a
  skeptic, merged as one change:
  - **Turntable arm:** her half gear and one flat 12.5 arm in its plane, three inserts, prints flat without supports.
    The head is 32 behind the turntable axis (her 42), so the wing sits 10 closer across the eye; folded tips 3.7 in.
    The base doesn't move (`PIVOT_IN` y 176 → 166). The turntable screw is now M3 × 16.
  - **Block step:** the plate and cap run out flush with the boss's servo end (`BOSS_WALL` 2.0; was a 0.5 wall and a
    2.5 step). The boss's outer back edge has a 4 × 45° chamfer.
  - **Rack:** a 5.0 6061 rack plate between cam plates 1 and 2, cut from the top with a tapered ball, plus a printed
    spacer and clamp (`rack_plate`, `cassette_spacer`, `cassette_clamp`); the carriage is gone, the shims stay. Her 16T
    is drafted 2° to match. **The bit is assumed** (0.5 tip, 2° a side, 1/8 shank, `TAPER`): Kai measures his.
  - **Mount:** one piece of 10 mm 6061 (`mount`), web + rail block, one setup from the front, 6.2 g. The lock is an
    M3 × 10 countersunk in from the fin's front into a tapped hole in the rail; a straight driver reaches it.
  - **Fin:** blended into its block on R 4, foot down to the block's underside, its top run into the mount (0 ledge
    outboard, 1.45 in front; it was 2.7 and 5.85 in the first one-piece version).
- **Checks after the polish:** see "Checks" below and README "Checks".
- **Unchanged from 2026-12-09:** plates 2.0 at a 7.0 pitch; the pivot column (spacers 3.45, 3.9, 3.9, 1.0 and 21.55,
  steel DIN 433 washers, 2.1 tubes); rolling followers (681ZZ on 1 × 5 dowels); Ø6.15 spacers; the blades, cam plates,
  leaf, 24T pinion, servo cap and the left wing's placement (mirror, 21 forward). The cam plates and blades are final
  as cut.
- **Cut:** the right and left lower blades (2.0). **The 2.0 side plates may have been cut** from the 2026-12-09 22:45
  program: ask Kai. They are obsolete now (the mount replaces them); `hardware/cnc/wing_blades/README.md` already marks
  that program on hold.
- **Fusion:** the master is still **version 19** with the pre-polish wings (side plates and rail blocks). Not touched
  this round. To bring it up to date (Kai's word before any save): set `fusion_master.py` line 152 to
  `SIDE_Z = (-24.5, -0.8) # band z, as SIDE_Z there`, rebuild the saddle stage if the recess depends on it (only
  `SIDE_Z[1]` is read, so the saddle shouldn't change), then `stage('wings', 0)`, `1`, `2`, `3`, `check`, `meshcheck`.
  Each wing STEP now carries one `mount` body in place of `side_plate` and `pad_plate`, and `rack_plate`,
  `cassette_spacer`, `cassette_clamp` in place of `carriage`.
- **Etiquette when touching Fusion:** Kai works in "IMU Calibration Rig v1". Each call switches to the master, runs one
  stage, and switches back. Never save without his word.
- **Nothing is committed or printed.**

## Checks (2026-12-10, `check.json`)

`wings_check.py all` (15 min; 2026-12-09 figures in brackets; README "Checks" has the rest):
- **mech:** 191 pairs (167), **0 clashes**; the only overlaps are the intended press fits and threads. Both gears truly
  in mesh at every pose. Sector–24T 0.161 (0.161). Rack–16T 0.126–0.130 in B-rep on the 10-slab model (it keeps up to
  0.017 extra metal); in 2D sections at 51 poses (s −0.25 to 12.25): 0.142 far face, 0.149 middle, 0.135 near face
  (0.144, far face only), ±2° off phase hits a tooth at all three heights everywhere, 0.078 with the rack 0.14 toward
  the pinion. Drive μ 0.119 / 0.238 (same).
- **Folded head against the base:** block–24T 3.29 (15.1), block–leaf 4.19 (11.8), block–base frame 4.78 (6.12),
  block–fin panel 4.67 (6.2), block–mount 10.7 (6.66 to the old rail block). **Overshoot:** the block meets the 24T
  8° past folded (0.03), clash at 10°: keep the swing within about 6° of its folded end.
- **pad_seat:** 0.333 both sides, no overlap (0.300; designed 0.3).
- **crown (stale cache, 108 poses):** rail block 0.386 under the hub cover (0.311); web 1.20 / 2.05; rail block
  2.59 / 2.80 / 3.84 to the stale saddle, back plate and straight arm; block 4.11 to the green cradle at t 0.2 (5.96,
  now the closest swinging pair); folded cap 6.28 to the band and 6.81 to the cached under-eye arm (3.76 both); head
  model 11.85 for the swinging parts (11.17).
- **Current headband** (scratch, the worn formed under-eye arm, the band without the flat arms): folded cap 6.28 to
  the band (7.11), 13.1 to the worn arm (10.7), head model 11.85 (11.17). Left swinging parts over 15 from both.
- **left:** rail block 0.383 under its cover (0.301); cap 5.68 to the yellow cradle (6.11); its fin 4.78 from its
  block folded (6.12). Pair B-rep: 5.0 / 5.008 / 12.8 at t 0.8 (17.9). Orders: together 4.88 (5.0), left lagging 5.0,
  right first 5.01, left ahead 0.06 and left first 0.09 (0.04 / 0.11, still forbidden: the firmware rule stands).
- **view:** eye opening covered 28.1% (same). Both wings across the eye 65.3 / 65.1% (64.0 / 63.5), spread 79.6 /
  76.1% (77.8 / 76.1), folded 45.3 / 47.1% (45.3 / 46.2).
- **Scratch checks:** the mount is one valid solid, one setup from the front (1676 rays, no undercut); the lock is
  reachable by a straight Ø3 × 60 driver at t 0–0.75 on both wings; the fin's top has 0 ledge outboard and 1.45 in
  front (1.53 left); the fin's R 4 blend is 2 faces on each base frame; the left rack's far face is next to cam
  plate 1 on the crown and down in its export.

## Firmware (2026-12-09)

`software/firmware/bc_eye`. It compiles and isn't flashed; the README's "How it moves" → "Firmware" has the details.
- **Channels:** four wing servos. The swings are LED3 (left, `J22.1`) and LED4 (right, `J22.2`). The fans are
  **LED10** (right) and **LED11** (left), hand-wired from U22 pins 17 and 18, because rev1 doesn't bring them out.
- **Moves:** `actuators_wings(stage)` with four stages:
  - opening: swing in, right first; then the fans spread;
  - closing: the fans fold; then swing out, left first.

  The reveal, boot homing and the console (`wings in|spread|fold|out`) use it.
- **Angles** (`config.h`, BENCH): swing 11/169, fan 47/133, the left mirrored about 90. If a servo turns the wrong
  way on the bench, swap its two numbers. **New limit (2026-12-10):** the swing's folded end must stay within about 6°
  of nominal, or the block meets the 24T pinion (README "Checks"); the firmware's comment doesn't say so yet.
- **Build:** the restructure's pre-script paths are fixed. The build now stops at a real guard: `config.yaml` changed
  after `dsp_params.h` was generated. Regenerating it is EEG tuning, so it's Kai's call.

## Handed on (not done here)

- **Metal CAM** (the machining session, "Wing metal parts: Z1 machining helper", `local_678768b7-…`,
  `hardware/cnc/`):
  - `hardware/cnc/wing_blades/nc/side_plates/`: obsolete; the **mount** replaces it (`step/mount.step`,
    `step/left/mount_L.step`, front face up): T1 outline through 10.3 and the step down to the 2.0 web (floor set from
    the measured stock), the ear's two Ø3.4, T2 spot for the lock, then hand drill 2.5 and tap M3 6.5 deep; deburr the
    dog-bone's knife edge.
  - **The rack plate** (`step/rack_plate.step`, `step/left/rack_plate_L.step`, far face down at z 0, the bit enters
    from z 5): face 10 → 5.0 ±0.03; the tapered ball pockets the 8 gaps, 5.3 deep (0.3 into the spoilboard); then T1
    holes (plunge Ø3.2) and the outline, freeing cut last, no tabs; deburr the far-face teeth about 0.1. Needs Kai's
    measured bit first. The left one is the mirrored profile, not the right turned over.
  - The blades and cam plates don't change.
- **Oak CAM** (`hardware/cnc/wing_oak/`): rebuild `blocks` (the block's outline grew at the servo end and gained the
  4 × 45° boss chamfer: a T3 operation in about three stepped passes after that side's outline slot, or a 3D pass),
  `caps` (the cap's outline grew 1.5 at the servo end) and `fins` (the fin panel's top-front corner changed with the
  fin's front: 15 × 18.5 → 15 × 14). `servo_caps` is unchanged.
- **Print** (`hardware/print/wings_1209/`, nothing printed yet): re-slice both plates. Precision: the drafted 16T
  pinions, the new sectors (flat on their underside, no supports, so the support blockers go), and the cassette spacers
  and clamps in place of the carriages. Frames: the blended base frames; the rail blocks are gone (metal now). The four
  shims stay. The pinion's STL is 3.8k triangles.
- **Headband:** `hardware/cad/headband/docs/next-pass/formed_arm.py` imports the wings to sweep the under-eye arm; re-run
  it.

## Open items (in the README's "Open" section)

- **The bit:** the rack and the 16T's draft assume a 0.5-tip, 2°-a-side tapered ball. Kai measures his (angle per
  side, tip radius, flute length, shank) and sets `TAPER`; `rack_plate` refuses a tip over R 0.38 or a set-back over
  0.27.
- **Each base sits in front of its own eye**, blocking about 45% of that eye's forward view (unchanged: the base
  didn't move). Fixing it needs a different base layout. Not started.
- **To buy (both wings):**
  - for the mounts: two M3 × 10 countersunk (the locks) and an M3 tap; no inserts any more;
  - two M3 × 16 socket heads for the turntables (or countersunk ones on a washer), in place of the M3 × 12;
  - for the 2.0 eye back plate: four M2.5 × 8 button heads and four ISO 7089 M2.5 washers (5.0 OD);
  - six 681ZZ bearings (1 × 3 × 1.5), six 1 × 5 hardened dowels, Loctite 638, 12 DIN 433 M3 washers, 4 × 0.45 brass
    tube, epoxy for the cap nuts;
  - the tapered ball itself, if the one on hand turns out too wide a taper or tip.

## Kai's decisions (keep them)

- **2026-12-10, the polish:** the list above, in his words. The head moved, not the base; the 9 mm "move back" with a
  cranked fin was not taken. The boss's y ends stay put (out to the tabs would cost the green stone 1.85).
- **2026-12-09, his list:**
  - machinable, with caps and a better housing;
  - M3 bolts instead of pins;
  - the cassette either CNC'd or much stronger;
  - much more wall behind the slots;
  - "3 holes" = spacers with a bolt all the way through, read as the blade pivot;
  - keep her essence;
  - blades about 100 mm.
- **In Fusion:** "that thin tube is not gonna hold the whole thing": a printed frame, clad in wood.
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

The scene cache `docs/.scene.npz` is stale (Dec 9 11:51): it has the old saddle, 4 mm arms, a 3.0 eye back plate and
an old θ 74 hook arm. Before rebuilding it, make `wings_check.master_trees` use `headband/arm_infraorbital_{R,L}_formed`
and strip the flat as-printed arms out of `assembly_v4`, or `scene.build()` loads both arms and reports false contacts.

Then the master, one stage per Fusion call (`../../master/docs/handoff.md`, "Rebuild"): `stage('wings', 0)`, `1`,
`2`, `3`, then `check`, then `meshcheck`.

## Backups

- `superseded/polish_2026-12-10/`: `wings.py`, `wings_check.py`, `wings_render.py`, the README, this page, `check.json`,
  `wings.json`, the renders and every `step/` and `stl/` output as they were before the polish (the carriage, side
  plate and rail block files are only there now).
- `superseded/wings_v3_3mm_plates.py` is the 3.0 design, and `superseded/*_before_2mm_review.md` are the docs before
  the second review.
- `superseded/v2_printed_frame/` holds v2's scripts, outputs and pictures, plus the old scene cache.
- `superseded/v1_hinge_across/` holds v1.
