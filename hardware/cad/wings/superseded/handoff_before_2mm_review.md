# Wings: where we left off (2026-12-09, ~14:45)

Start here, then `../README.md` (the full write-up). Everything below is the state at the pause.

## State

- **Design: v3, built and checked.** `wings.py`, `plates.py`, `engraving.py`, `wings_check.py`, `wings_render.py`.
  - All outputs are current: `step/`, `stl/`, `step/left/`, `stl/left/`, `engraving/`, `wings.json`, `check.json`,
    `docs/*.png`.
  - `check.json` (14:30 run): mechanism 0 clashes. Pad plate 0.300 under both hub covers with 0 mm³ (B-rep against a
    solid sewn from the master mesh). Least clearance to the master 2.8 mm, except that seat. The left/right pair is
    4.0 mm apart under the movement rule.
- **Fusion: both wings imported into "Tarot Crown Master" (version 16), NOT SAVED.**
  - Done through `stage('wings', 0)` to `(…, 3)`. The master's `check` found 0 interfering pairs among 240 solids, and
    `meshcheck` found 0.
  - Waiting on Kai: **save or not**. If anything changed in `wings/` since, re-run the four stages before saving.
- **"Untitled"** in Fusion is a read-only import of her original file. It is safe to close without saving (her file
  is in `../source/`). Kai hasn't said yes yet.
- **Etiquette when touching Fusion:** Kai works in "IMU Calibration Rig v1". Each call switches to the master, runs one
  stage, and switches back. Never save without his word.
- Nothing is committed, printed or cut.

## Saved, and the firmware (2026-12-09, evening)

- **Master saved as version 17** with the 2 mm wings (Kai: "save master with 2mm wings"). "Untitled" (her imported
  file) is closed without saving.
- **Firmware:** four wing servos, staged and ordered moves, two fan channels hand-wired on rev1. It compiles and
  isn't flashed. The README's "What drives it" has the details.
- **Firmware build:** the restructure's broken pre-script paths are partly fixed. `gen_dsp.py` still wants
  `software/config.yaml`.

## 2 mm plates (2026-12-09, later)

Kai's 6061 plate is 2.0, so the design now uses `PLATE_T = 2.0` for the blades and cam plates. The 7.0 layer pitch
is kept, so the block, cap, carriage, rack and servos didn't move.
- **Changed:** the cam plates are at −0.5, 6.5 and 13.5. The bearing tubes are 2.1, the spacers 3.95, 4.9 and 4.9,
  and a 1.5 top spacer replaces the washer. The followers are M3 × 5 grub screws.
- **Rebuilt and fully checked:** 0 clashes, followers centred in their slots, pads 0.300 with 0 mm³. The two wings
  are now 5.0 apart.
- **The master** has all four wing stages re-imported with the 2 mm parts. Its `check` found 0 interfering pairs, and
  it is still unsaved.
- **Machining** has its own session, "Wing metal parts: Z1 machining helper" (`local_678768b7-…`). It helps Kai at
  the machine and writes the cam plates' CAM, in `hardware/cnc/wing_blades/`.

## Blades confirmed for machining (2026-12-09, after the pause)

Kai asked for a quick check that the blades won't change, so he can machine them ahead of the rest. A blade-only run
confirmed it:
- the STEPs match the code, and the left STEPs are exact mirrors;
- 100.0 long, 3.0 thick, Ø4.1 pivot bore, M3 follower holes (2.5 tap drill) right through at her positions;
- swept in 49 steps over the fan's travel against the whole head, nothing touches (followers 0.25 in their slots,
  cam plates 0.5, column bolts 0.55, spacers and washer 0.05 end play);
- 12+ mm from every crown part, and 4.0 from the other wing under the movement rule.

The cam plates passed the same sweep. Files: `step/blade_*.step`, `step/left/blade_*_L.step`,
`step/plates_{R,L}.step` (the whole sheet per wing), `engraving/feather_*.json`.

**Blade CAM written and checked: `hardware/cnc/wing_blades/` (README there).** All six blades go on one
116 × 145 × 3.0 sheet, in one setup, as three programs:
- **A:** T2 engraving and follower marks, then T1 pivot bores.
- **B, optional:** T9 pilots, then the T17 thread mill. It needs the 4 mm collet; without it, hand drill and tap.
- **C:** T1 outlines, last.

Or `--pairs`: three 160 × 70 plates (leading, middle and lower pairs), clamped at the ends, in
`nc/pair_*/`. Not run on the machine yet.

## What was unfinished

1. **The mechanism reviewer was stopped mid-run** when Kai asked to wrap up. That was the "try to break the clearance
   claims" lens of the review workflow; the other three lenses finished, and every finding they confirmed is fixed.
   - Its one interim finding is in the README: the fan's slot ends are only 0.14–0.3 mm past the 12 mm travel, so set
     the servo's end points within 1°.
   - **To finish it:** in this same session, `Workflow({scriptPath: "<session>/workflows/scripts/wing-v3-review-wf_2a3e934d-ecd.js",
     resumeFromRunId: "wf_2a3e934d-ecd"})` replays the three finished lenses from cache and reruns the mechanism one.
     Otherwise, from a new session, run a fresh review of just that lens. Its scratch outputs are in the old session's
     scratchpad, `review/`, and may be gone.
2. **Kai's two decisions:** save the master; close "Untitled".

## Open items (in the README's "Open" section)

- **Each base sits in front of its own eye**, blocking about 45% of that eye's forward view; both wings spread cover
  about 78%. Fixing it needs a different base layout: the leaf and swing servo under the folded position.
- **Firmware:** the left wing needs 2 more servo channels. Rule: the right wing leads in, or moves with the left; the
  left never arrives ahead. `software/firmware/bc_eye/src/config.h` angles are not edited.
- **No CAM yet** for:
  - the plates: `step/plates_{R,L}.step`, one setup;
  - the oak block (two setups), cap, servo cap and fin panel;
  - the engraving strokes, `engraving/feather_*.json`.

  CAM rules live in `~/.claude/skills/opencamlib-cam/`.
- To buy: M3 × 6 grub screws (followers), 4 × 0.45 brass tube, M3 × 12 socket head (or a countersunk one on a
  washer). Kai was recommended a **0.8 × 5.5** end mill if he ever wants to cut gears.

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
- **Engraving:** the feather veining, "bit thicker, bit deeper, bit more obvious". Shaft 1.0 deep, barbs 0.65, 30° V-bit.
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

- `superseded/v2_printed_frame/` holds v2's scripts, outputs and pictures, plus the old scene cache.
- `superseded/v1_hinge_across/` holds v1.
- The master script as it was before the left wing was added: in the old session's scratchpad only.
