# Under-eye arms, for testing vertical gaze (2026-12-06)

Kai, 2026-12-06: "create another set of arms for testing that do the bottom gaze, so they loop around to the
bottom of my orbitals, so I can read vertical gaze as well ... add that to a PETG plate where I can reprint
the arms."

![The new arm against arm_rim, and where the electrodes land](under-eye-arms.png)

## What they are

`arm_infraorbital_L/R`, a test pair. Each one clamps onto the band **at the rim arms' station** (θ 62°, the
same M3 pair) and **replaces `arm_rim` on that side**. It runs down the temple, past the outer edge of the eye
socket at the height of the eye's corner (where `arm_rim`'s electrode sits), then forward and down, so the
electrode lands on the cheekbone **about 22 mm below the line of the eye corners**, between the pupil and
the outer corner. The forehead electrode (`pod_forehead`) is almost straight above it, which is the
standard above-and-below pair for vertical EOG.

Why it replaces `arm_rim` rather than being added: **BC-EYE has no spare input.** CH8 and its parts were
removed on 2026-10-31, and CH1–CH7 carry the six electrodes (`hardware/netlist.txt`, the channel table).
Fitted in place of the rim arms, on the same leads:

- **Vertical:** CH5/CH6 (each under-eye electrode against the ear reference) minus CH1/CH2 (the forehead
  on the same side). This is software only.
- **Horizontal:** CH7, the true bipolar channel, now reads under-eye L against R. A left/right symmetric
  pair cancels vertical by symmetry (`hardware/electronics/eog-placement-research.md`, "symmetry"), so it
  still reads sideways glances. It sits a little nearer the midline than the rim, so expect a somewhat
  smaller horizontal signal.
- Put the rim arms back to return to today's montage.

The research file is cautious about vertical: a vertical channel mostly measures the lid, and the
literature calls quantitative vertical EOG unreliable. The supra/infraorbital pair is still the clinical
one, at about 11.5 µV per degree. That's why these are a test pair, not a change to the band.

## Numbers

From `under_eye_arms.py` (run it to reprint them), the `_petg_dry` arms printed in PETG, as on Kai's plate:

| | `arm_rim` | `arm_infraorbital` |
|---|---|---|
| arm length (centreline) | 56.6 mm | 88.0 mm |
| bend zone | 9.1 mm | 7.4 mm |
| lever, bend zone to electrode | 37.6 mm | 65.6 mm |
| `bend_hint` (just touching) | 17° | 15° |
| fold on the **45 mm can** | 22.4° | 18.2° |
| preload | 3.53 mm | 3.66 mm |
| force, electrode at band end / mid / far end of slot | 1.66 / 1.11 / 0.78 N | 1.58 / 1.06 / 0.74 N |

The spring is the same length as `arm_rim`'s (23.9 mm in the reference set), so the force matches. The
longer reach goes into the rigid rib, which runs from the bend zone (20.4 mm) to 64.1 mm along the arm.
The landing point is from the model head (`head_position`, plus the fold), not from Kai's face. The
eye-corner height and the cheek's depth are the two numbers to check on the first wear. Re-form the bend
zone or slide the electrode along its slot to suit.

## Forming

The same as the rim arms: warm the bend zone and fold it over the **45 mm can** (build guide, section 6).
The fold is smaller (18°) because the electrode is much further from the bend.

## Files

- `../under_eye_arms.py` builds them. It imports `headband.py` and adds nothing to `ARMS`, so the band,
  covers and every other STL are untouched. `--build` writes `stl/arm_infraorbital_{L,R}_{petg_dry,petg}.stl`.
- `print/v4_arms_dry_undereye_petg_a1.{3mf,gcode}`: **Kai's PETG arm plate plus the new pair.**
  - The full arm set: both mastoids, both rims, both forehead pods, `pod_bias_petg`, 2 cable clips and
    the 2 under-eye arms.
  - **1 h 58 m, 26.7 g PETG** (the plate without them is 1 h 35 m, 21.1 g).
  - Textured PEI, 245/70 °C, flow 13 (the PETG profile's own cap), 5 walls, no ironing, no support.
- `print/profiles/a1_process_arms.json` is `a1_process_band` with a **5 mm brim instead of 12** (Kai prefers
  normal brims; only the band keeps 12). The 5 walls stay, because the force model assumes solid ribs.
- The plate was arranged by OrcaSlicer: every brim is whole and well inside the bed. A few neighbouring
  brims touch; they tear apart by hand. First layer: `under-eye-arms-plate-layer1.png`.
- Slice command, from this folder (it mirrors `print/slice.sh`, which only reads models from `stl/`; they now live there):

  `./print/slice.sh v4_arms_dry_undereye_petg_a1 a1_process_arms petg "1,1,1,1,1,1,1,2,1,1" arm_mastoid_L_petg_dry.stl arm_mastoid_R_petg_dry.stl arm_rim_L_petg_dry.stl arm_rim_R_petg_dry.stl pod_forehead_L_petg_dry.stl pod_forehead_R_petg_dry.stl pod_bias_petg.stl cable_clip.stl arm_infraorbital_L_petg_dry.stl arm_infraorbital_R_petg_dry.stl`

Not done: the Fusion document and `assembly_preview.stl` don't show these arms, and nothing is printed.
