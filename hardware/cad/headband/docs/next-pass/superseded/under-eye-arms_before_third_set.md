# Under-eye arms, for testing vertical gaze (2026-12-06)

Kai, 2026-12-06: "create another set of arms for testing that do the bottom gaze, so they loop around to the
bottom of my orbitals, so I can read vertical gaze as well ... add that to a PETG plate where I can reprint
the arms."

![The new arm against arm_rim, and where the electrodes land](under-eye-arms.png)

## What they are

`arm_infraorbital_L/R`, a test pair. Each one clamps onto the band **at the rim arms' station** (θ 62°, the
same M3 pair) and **replaces `arm_rim` on that side**. Since 2026-12-06 it is a hook (below): it drops down
the temple, passes the eye corner's height well behind it, then curves round to run forward under the eye,
so the electrode lands **about 22 mm below the line of the eye corners, a little outside the pupil**. The
forehead electrode (`pod_forehead`) is almost straight above it, which is the standard above-and-below pair
for vertical EOG.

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

## The hook, 2026-12-06

Kai, after the first version: "the ones for the under eye are going to need to be a lot bigger and a lot
more curved. Because it's not really making sense right now."

The first arm ran diagonally from the band to the cheek and crossed the eye corner's height only about
5 mm behind the corner. The new one:

- drops **straight down the temple** for the first 50 mm (no forward lean),
- passes the eye-corner line about **19 mm behind** the corner, clear of the socket,
- then **hooks forward**, turning through about 90°, so the last 24.5 mm run straight and level and the
  electrode comes in under the eye from the side. The turn finishes before the spring starts: a forked
  spring on a curve folds its inner edge back through itself.

![The old and new under-eye arms and pod_bias, as printed](arms-eased-2026-12-06.png)

It is 104.7 mm along its centreline (was 88). Its rib is 1–1.5 mm wider each side, because the reach is
longer and a twist would swing the electrode.

The landing point is the model head's: the tip after the fold is at about x 35, z −22 (the pupil is at about
x 31). `bend_hint` (19.3°) was solved so that the folded tip just meets the model head's surface. The
eye-corner height and the cheek's depth are still the two numbers to check on the first wear.

## Numbers

From `under_eye_arms.py` (run it to reprint them), the `_petg_dry` arms printed in PETG, as on Kai's plate:

| | `arm_rim` | `arm_infraorbital` (hook) | the 88 mm arm it replaces |
|---|---|---|---|
| arm length (centreline) | 56.6 mm | **104.7 mm** | 88.0 mm |
| bend zone | 8.4 mm | **12.5 mm** | 7.1 mm |
| lever, bend zone to electrode | 37.9 mm | 54.6 mm | 65.7 mm |
| `bend_hint` (just touching) | 17° | 19.3° | 15° |
| fold on the **45 mm can** | 20.7° | **30.7°** | 17.5° |
| preload | 2.45 mm | 10.9 mm | 2.82 mm |
| force, whole-arm model, mid-slot | 0.83 N | **0.82 N** | 0.40 N |
| peak stress, whole-arm model | 8.6 MPa | 11.5 MPa (bend zone) | 4.7 MPa |

**The preload is big on purpose.** On an arm this long the bend zone, 55–67 mm from the electrode, is the
softest part of it: it bends back far more than the spring does. The generator's own `spring_force` takes
everything before the spring as rigid, so for this arm it reads 6.3 N, which doesn't apply. The whole-arm
model counts the zone and the rib, so the preload was sized on it to press like the rim
([arm-preload.md](arm-preload.md), "Eased"). The old 88 mm arm, sized on the generator's figure, pressed
half what the rim did.

The spring is the same length as `arm_rim`'s (23.9 mm in the reference set). The rib runs from the bend zone
(25.5 mm) to 80.8 mm along the arm.

## Forming

The same as the rim arms: warm the bend zone and fold it over the **45 mm can** (build guide, section 6).
The fold is bigger now (30.7°, like a mastoid's 29°), because the zone has to give a lot before the
electrode is pressed. If the electrode doesn't reach the cheek once folded, warm the rib where the hook
turns and ease the curve inward by hand; don't fold the zone further.

## Files

- `../under_eye_arms.py` builds them. It imports `headband.py` and adds nothing to `ARMS`, so the band,
  covers and every other STL are untouched. `--build` writes `stl/arm_infraorbital_{L,R}_{petg_dry,petg}.stl`.
- `print/v4_arms_dry_undereye_petg_a1.{3mf,gcode}`: **Kai's PETG arm plate plus the new pair.**
  - The full arm set: both mastoids, both rims, both forehead pods, `pod_bias_petg`, 2 cable clips and
    the 2 under-eye arms.
  - **1 h 54 m 50 s, 26.8 g PETG** (the plate without them is 1 h 22 m 55 s, 18.9 g). Re-sliced 2026-12-06 for
    the hook, the eased preloads and the 28 mm `pod_bias`, with `a1_process_arms_nobrim`, ironing off.
  - Textured PEI, 245/70 °C, flow 13 (the PETG profile's own cap), 5 walls, no ironing, no support.
- `print/profiles/a1_process_arms.json` is `a1_process_band` with a **5 mm brim instead of 12** (Kai prefers
  normal brims; only the band keeps 12). The 5 walls stay, because the force model assumes solid ribs.
- The plate was arranged by OrcaSlicer: every brim is whole and well inside the bed. A few neighbouring
  brims touch; they tear apart by hand. First layer: `under-eye-arms-plate-layer1.png`.
- Slice command, from this folder (it mirrors `print/slice.sh`, which only reads models from `stl/`; they now live there):

  `./print/slice.sh v4_arms_dry_undereye_petg_a1 a1_process_arms_nobrim petg "1,1,1,1,1,1,1,2,1,1" arm_mastoid_L_petg_dry.stl arm_mastoid_R_petg_dry.stl arm_rim_L_petg_dry.stl arm_rim_R_petg_dry.stl pod_forehead_L_petg_dry.stl pod_forehead_R_petg_dry.stl pod_bias_petg.stl cable_clip.stl arm_infraorbital_L_petg_dry.stl arm_infraorbital_R_petg_dry.stl`

Not done: the Fusion document and `assembly_preview.stl` don't show these arms, and nothing is printed.
