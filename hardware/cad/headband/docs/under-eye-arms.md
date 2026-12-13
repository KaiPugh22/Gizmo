# Under-eye arms, for testing vertical gaze (2026-12-06)

## Retired, 2026-12-12

Kai, 2026-12-12: "Okay, can we drop them and go back to using the old band that's smaller?" Before that:
"How likely do you think it is that we're actually going to be able to establish under eye tracking? Because we
were struggling from the test to even find like a good bony area."

**The under-eye pair is not worn, and the band has no station for it. Everything below this section is the record
of the design, not the state.**

Why (my answer to his question, which he acted on):

- **No seat.** The dry electrodes work on bone under thin skin: forehead, mastoid, the outer corner of the eye
  socket. Under the pupil is soft cheek that moves with speech and expression, and his fit test found no bony spot.
  Gaze is a held level, so slow contact drift is what ruins it.
- **Up-and-down is the hard axis.** `hardware/electronics/eog-placement-research.md` ends with "Do not try to measure
  vertical gaze" (recommendation 6).
- **Side-to-side gaze is not validated yet** (18 of 20 while tuning, 12 of 19 on frozen settings), and the firmware
  uses no gaze at all.
- **The forehead channels already separated up from down** on 2026-12-02 (sticky pads, ear-clip reference), so a
  coarse up/down can be tried there first, with no extra electrode.

What changed:

- **Generator.** `arm_infraorbital` moved from `ARMS` to `RETIRED_ARMS` in `../headband.py`. The band works its
  plates out from `ARMS`, so plate1 is **57.0–106.1 mm of arc** again (it was 57–128), its nut lane runs 61 to 102,
  and the plate1 covers are θ 40.1–70.5 with bolts at θ 48 and θ 62 only. Nothing else in the generator changed,
  so the Ø2.0 sewing holes and every other arm are as they were.
- **Proved against the old files.** After the rebuild, `band_v3_long.stl`, `band_v3_short.stl`, the four
  `wood_plate1*` covers and `v4_params.json` are byte for byte the files in `stl/before_third_set/`, and every
  other STL is byte for byte what it was on 2026-12-11. So the band printed before 2026-12-09 is the current band.
- **Engraved covers.** `stl/engraved/wood_plate1_{R,L}.stl` are the 2026-12-02 files again (the star chart as
  cut on the covers already made); the longer ones are in `stl/engraved/superseded/plate1_long_retired_2026-12-12/`.
- **Files moved, not deleted.** The six arm STLs, the longer band and covers: `stl/superseded/third_set_2026-12-12/`.
  The placed and formed arm meshes and the display assembly with them:
  `stl/placed_for_fusion/superseded/third_set_2026-12-12/`. The three under-eye print plates:
  `print/superseded/*.UNDER-EYE-RETIRED.*`. The generator and this script as they were:
  `docs/headband_before_under_eye_retired.py`, `docs/under_eye_arms_before_retired.py`; the docs:
  `docs/next-pass/superseded/*_before-under-eye-retired-2026-12-12.*`.
- **`stl/placed_for_fusion/`** rebuilt (`placed_for_fusion.py petg_dry`): the arms are unchanged, `assembly_v4` and
  the display band are the shorter band with its engraved covers.
- **Cover programs.** `hardware/cnc/band_plate1` cuts the longer covers and is not to be run
  (its README). The shorter covers are the ones cut on the 72.6 offcut (`hardware/cnc/block1/README.md`).
- **Electrical.** Nothing to wire. J6 pins 11 / 12 (channel 3) stay a spare input.
- **Fusion.** `EEG Headband v1` v14 (saved 2026-12-12 at his word) has the shorter band as printed, the shorter
  engraved covers and today's arms, with `arm_infraorbital_R/L` hidden, not deleted. The master links v14.
  [handoff.md](handoff.md), top.

To bring the pair back: move the entry from `RETIRED_ARMS` back into `ARMS` and run `../headband.py`. The longer
band, the longer covers and their third bolt come back with it.


Kai, 2026-12-06: "create another set of arms for testing that do the bottom gaze, so they loop around to the
bottom of my orbitals, so I can read vertical gaze as well ... add that to a PETG plate where I can reprint
the arms."

![The new arm against arm_rim, and where the electrodes land](under-eye-arms.png)

## What they are

`arm_infraorbital_L/R`, the under-eye pair. **Since 2026-12-09 they are a third set**, worn with the forehead pods
and the rim arms, at their own band station (θ 74°, its own M3 pair), 20 mm of arc behind `arm_rim`. Before that
they bolted into the rim arms' hole and replaced them. **Since later on 2026-12-09 the arm is a wrap** (next
section): it hangs straight down the temple, runs forward along the cheekbone, and one bend zone in that run is
folded round the 45 mm can so the last 50 mm wrap round the cheek. The electrode lands **22 mm below the line of
the eye corners, under the pupil and a little outside it** (x 33, on the face model).
The forehead electrode (`pod_forehead`) is almost straight above it, which is the standard above-and-below pair
for vertical EOG.

The research file is cautious about vertical: a vertical channel mostly measures the lid, and the
literature calls quantitative vertical EOG unreliable. The supra/infraorbital pair is still the clinical
one, at about 11.5 µV per degree.

## The wrap, 2026-12-09

Kai, 2026-12-09: "They don't seem like they're actually going to go under the eye. They're not structured in a way
where they will ... I can tell already that I don't think they're going to reach under the eye."

**He was right.** Every check before this one used the generator's head model: the band's ellipse carried straight
down, with the fold applied as a single tilt at the band. That model has no cheekbone and no face, so the hook
looked like it landed. On a face, it doesn't:

- **The face model.** `next-pass/face_model.py` is a skin surface built from horizontal sections, z +48 (the band
  ellipse) down to z −45, from standard adult measurements (Farkas means): pupils ±31.5, outer eye corners ±45,
  cheekbones ±70 (bizygomatic 140), the cornea about 10 mm behind the brow, the outer eye corner 16 mm behind the
  cornea, the lower orbital rim about 15 mm under the pupil. The eyes come out at (±31, 88), where the wing's own
  checks put them. It is an average face, not Kai's, so it is good to a few millimetres.
- **The forming model.** `next-pass/formed_arm.py` folds each bend zone as an arc (16 small hinges), toward the
  skin, and reports where the electrode lands, how far every part of the arm is from the skin, the stiffness along
  the skin normal, and the gap to the rim arm and to the wing's whole sweep.
- **The θ 74 hook on it:** folding it at the band, the turn of the hook meets the cheekbone at about **10°** of
  fold. Stopped there, the electrode hangs **11 mm off the skin at x 51, beside and in front of the cheek**. At its
  design fold (24.9°) the arm would have had to be 15 mm inside the cheekbone. A flat arm folded only at the band
  can tilt toward the head, but it cannot turn the corner from the side of the face to the front.

**What it is now.** The face turns about 60° between the cheekbone and the cheek under the eye, so the fold has to
be about a vertical axis, in the part of the arm that runs forward. One bend zone, nothing at the band:

- **The drop** hangs straight down the temple from the θ 74 pad (no fold at the band), 6–11 mm off the skin, down to
  the cheekbone at z −22.
- **The run** turns forward and runs along the cheekbone, about 9 mm off it, below the eye (the arm's top edge stays
  under z −17 anywhere in front of the eye).
- **The wrap**: a 26.7 mm bend zone in the run, starting 100.8 mm from the bolt along the arm. Folded over the
  45 mm can to **65.6°**, it curls the last 50 mm round the cheek. It touches at 56.3°; the other 9.3° press it in.
- **The tip** is a short 13 mm spring (10.8 in the `_petg_dry` set) and the land. A long spring would have to run
  straight past the curve of the cheek, and on this arm the force comes from the wrap, not the spring.

| | the wrap | the θ 74 hook it replaces |
|---|---|---|
| electrode, formed, on the face model | **x 33, y 87.7, z −22: under the pupil** | 11 mm off the skin at x 51 (it stops on the cheekbone) |
| land against the skin | 11.7° off the skin's normal | edge-on |
| arm length | 148.9 mm | 112.8 mm |
| bend zone | 26.7 mm, in the forward run | 15.7 mm, at the band |
| fold on the 45 mm can | 65.6° (touches at 56.3°) | 38.6° |
| force, formed, along the skin normal | **0.80 N** (0.149 N/mm × 5.4 mm) | not reachable |
| peak stress | 8.4 MPa, in the bend zone | 12.7 MPa |
| least skin gap, rest of the arm | 3.0 mm, near the tip | (cuts 15 mm into the cheek) |

Two details of the build, both because the drop goes straight from the pad into a rib of the same thickness, with no
bend zone between: the pad's stretch ends at 12 mm, and the run has a vertex at (70, 30) where it is straight anyway.
Without them the mesh had five or six edges shared by four faces where the pad and rib meet. The first rib, 89 mm
from the pad to the bend zone, also gets sewing holes now, to tie the lead along it: `sew_hole_plan` used to put them
only in the last rib, and every other arm has only one, so theirs are unchanged.

The force model here is new: it takes the moment about each element's bending axis in the formed shape, along the
skin's normal, so the drop and the run (which bend sideways to that) add almost nothing, and the wrap and the spring
do the work. The generator's own `spring_force` and spring_numbers' whole-arm model take the arm as flat and
don't apply to it. 0.8 N matches what the rim presses.

**Checks** (`next-pass/formed_arm.py --wing`):

- **The eye:** nothing crosses in front of the eye opening (x 16–47, z −9 to +12). The electrode's 17–18 mm dome,
  centred at z −22, reaches up to about z −13, which is below the lower lid, on the rim and the top of the cheek.
- **The rim arm:** 3.9 mm at the closest, at the two pads. Below the band the rim goes forward to the eye corner and
  the wrap stays 20 mm under it.
- **The wing** (`../../wings/`, right side): **9.5 mm** at the closest over its whole swing and fan (41 poses), at
  the touching fold and at the full fold. The closest part is its cap, above the arm's run at the cheekbone.
- **The band and covers** are unchanged: the station is still θ 74.
- What the model can't promise: the face is an average one. If the electrode lands high or low on Kai, warm the
  bend zone again and refold (a degree moves it about 0.6 mm into the skin), or turn the arm a few degrees on its
  bolt to move the whole run up or down.

## A third set, 2026-12-09

Kai, 2026-12-09, through the planning session: "also the 3rd set of under eye arm", alongside the rims, not
in place of them. `arm_infraorbital` is now an entry in `ARMS` in `../headband.py`, so the band, the covers,
the parameters and `placed_for_fusion.py` all pick it up like any other arm. `../under_eye_arms.py` now only
reports its numbers (and can rebuild just this pair).

### Where the station goes

**θ 74°, 112.0 mm of arc from the midline** (the rim is at θ 62°, 91.8 mm). Why there:

- **Not in front of the rim.** The forehead pod and the rim are 22.6 mm apart; a third pad disc needs 17 mm
  plus room either side, and moving the forehead pod would move the top half of the vertical pair.
- **Not further back than 74°.** The band works out its plates from the arms. At θ 74 plate1 grows from
  57–106 to **57–128 mm of arc**, and the arch left before the mastoid plate is 12.3 mm, just over
  `V3_MIN_ARCH` (12). At θ 76 the arch is 8.7 mm, plate1 and the mastoid plate merge into one, and the
  mastoid covers change too. At θ 74 they don't: plate2, its covers and the long band's total length
  (366.2 mm of arc) are unchanged.
- **The pads clear.** The two pad discs (17 mm across) are 20.2 mm apart on the model head, so 3.2 mm of
  gap, and 2.1 mm at the smallest head the slot fits (52.8 cm). Turned 20° toward each other on their
  bolts, the necks still clear the other arm's pad by more than 7 mm.

### What changed with it

- **Band:** plate1 is 21.4 mm longer each side (57–128 mm of arc). Its slot and nut lane run 61–124, so the
  rim and the under-eye arm share one lane, as the forehead pod and the rim already did. The short band
  (no mastoids) grows by the same, 228.2 → 271.0 mm of arc. The long band's volume is 18.61 → 19.09 cm³.
- **Covers:** `wood_plate1_R/L` and `wood_plate1_short_R/L` are new parts, θ 40.1–83.1 (was 40.1–70.5),
  with a third countersunk bolt at θ 74. Their milling axis turns with the longer span, so the θ 48 bolt
  now leans 12.2° off it (was 6.7°) and gets the 3.6 mm hole; every bolt keeps 2.8–3.0 mm of wood under
  its cone. The rim's and the under-eye arm's 26 mm notches overlap and run as one. The keystone,
  plate2 and the saddle end of plate1 are unchanged.
- **The arm** is reshaped for the new station (below).

### The arm, reshaped for θ 74 (superseded the same day by the wrap, above)

From 12 mm further back, the old hook would have landed behind the eye. So the drop leans forward from the
start and the forward run is longer: the tip is at 68 mm along the band's direction instead of 52, and the
arm is **112.8 mm** along its centreline (was 104.7). It passes the eye corner's height about 25 mm behind
the corner (the old one about 13). Two things in its shape aren't just style:

- **The last 31 mm are straight.** The `_pla` set's spring is 28.8 mm, and a forked spring on a curve folds
  its inner edge back through itself (fork_profile's docstring). The old hook's 24.5 mm straight covered
  only the `_petg` spring; its `_pla` set was never built.
- **No corner of the centreline falls inside the bend zone.** With one there, every plan-corner fillet on
  the arm refused (the arm prints with sharp corners). The corner sits 2.8 mm past the zone's end now, and
  all three sets take their 0.8 and 0.3 mm rounds.

`bend_hint` (24.9°) is again solved so the folded tip just meets the model head, and the preload (14.9 mm)
is sized on the whole-arm model to press like the rim, 0.83 N.

### Checked

- **Against the rim arms,** with both folded to touching (a rigid fold about each bend zone's middle):
  the least gap between the two arms is 3.6 mm, at the pads. Below the band they spread apart: the rim
  goes forward to the eye corner, and the under-eye arm passes about 15 mm under the rim's electrode.
- **Against the head:** the folded centreline cuts into the model head by up to 8.6 mm, at the hook's
  turn, the same as the θ 62 hook (8.4 mm). The model is the band-height ellipse carried straight down,
  wider than a real temple, so this says the new arm is no worse than the old one, not that either is
  clear. The model has no ear: the arm runs from y = 27 mm forward at the band, roughly 10–15 mm in front of
  where an ear's front edge usually sits.
- **Against the covers** (`next-pass/cover_check.py`): all four new covers are single valid solids, closed
  meshes, and sit on their bands with no overlap. Every arm turns ±20° on its bolt without touching a cover;
  the under-eye arm is free past 45° one way and to 26° the other. The lead groove clears every arm and bolt.
  Two things got worse with the longer cover:
  - **The countersunk heads at θ 48 and θ 74 stand 0.63–0.79 mm proud** (θ 62 sits 0.16 under). The cone is
    cut along the cover's milling axis, and those two bolts now lean 10–12° off it (6–7° before, when the
    heads stood 0.29–0.40 proud). This is handoff item 12, already open; a wider countersink on plate1 is the
    fix it names. Not built.
  - **The wood behind the hood kerf** is 1.40 mm at its thinnest (1.45 before).
- **Against the saddle** (`next-pass/saddle_gap.py`): plate1's front end is unchanged, and the least gap to
  the crown master's saddle is 4.37 mm (4.42 on `plate1_short`). The script's import path for
  `contours.py` predates the repo restructure; it was run with `graphics/engravings` put on the path, not
  edited.
- **The arm meshes:** `arm_infraorbital_*_petg_dry`, `_petg` and `_pla` are all valid solids and closed
  meshes.

### Electrical (a stated reading, not decided)

BC-EYE has no spare input: CH1–CH7 carry the six electrodes, CH8 and its parts were removed on 2026-10-31,
and J6's eight pin pairs are all used. With the rims staying on, the reading here is:

- **The under-eye pair takes CH5/CH6.** Today CH5 and CH6 read each rim electrode on its own against the
  ear (`E_LOR_L/R`, kept only as a single-ended diagnostic for a dead rim contact), and CH7 reads the
  rims against each other. Move IN5P/IN6P (through R20/R21) off the rim leads and onto the under-eye leads.
- **The rims stay on CH7 only,** the true bipolar gaze channel, unchanged.
- **Vertical** is then CH5 − CH1 (left under-eye minus left forehead, both against the ear) and CH6 − CH2,
  in software.
- **Cost:** the rims lose their single-ended diagnostic, so a dead rim contact shows only as a flat CH7.
- **It needs board rework:** a trace cut and a wire each side, and a connector for the two new leads, since
  J6 is full. Where to cut isn't worked out (the board has no schematic; start from
  `hardware/electronics/bring-up-rev1.md`). Until then the pair can still be worn with the rims and not
  wired, or swapped onto the rim leads as before.

**2026-12-11: one input is spare now, so one under-eye electrode needs no rework.** The ear clip is gone and the
left mastoid lead is the reference on J6 pins 3 / 4, which leaves pins 11 / 12 (`E_TP9`, channel 3) empty
(`software/firmware/bc_eye/README.md`, "The reference is the left mastoid"). "No spare input" and "against the
ear" above are how it stood before that.

- **One under-eye lead plugs into J6 pins 11 / 12.** Channel 3 then reads that electrode against the left mastoid.
- **Vertical** is channel 1 minus channel 3 for the left arm (left forehead minus left under-eye), or channel 2
  minus channel 3 for the right arm. Both share the reference, so the mastoid cancels in the difference.
- **No firmware change is needed to record it:** channel 3 is read and streamed, it is outside the band-power
  montage and outside the bias loop, and `loff` reports its contact. The console still labels it `TP9`.
- **The second under-eye arm still has no input.** Both eyes move together, so one side is enough for a first
  test; the pair on two inputs is still the rework above.
- **Not tried.** Nothing has run on the board with the mastoid reference yet.

### Not done

- **The engraved covers.** `stl/engraved/wood_plate1*` (the star chart cut in) are the old, shorter covers.
  The new blanks need the star chart drawn and cut again (`graphics/engravings/band_stars.py`, then
  `band_stars_strokes.py` and `band_stars_cad.py`), which is a design pass for Kai to see.
  `placed_for_fusion.py` falls back to the plain blanks while the engraved copies don't match.
- **CNC block1.** The plate1 covers on the block, with most of their countersinks already cut, are the old
  shorter ones. The new ones are 21 mm longer, with a third bolt and a different milling axis; they need a
  new place on a block. Nothing in `hardware/cnc/` was touched.
- **The board rework** above.
- **Fusion.** `EEG Headband v1` still has the pair as hidden components at the rim station. The planning
  session does the import, from `placed_for_fusion.py petg_dry`.
- Nothing printed, nothing committed. The band itself also needs a reprint for the longer plate1.

## The hook, 2026-12-06

(At the rim arms' station, θ 62°. The third set above reshapes it for θ 74°.)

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

The arms before the wrap, from the generator's flat model (the wrap's own numbers are in "The wrap", above). These
landed on the generator's head model only; on the face model none of the hooks reaches under the eye:

| | `arm_rim` | the θ 74 hook (superseded by the wrap) | the θ 62 hook | the 88 mm arm |
|---|---|---|---|---|
| band station | θ 62°, 91.8 mm | **θ 74°, 112.0 mm** | θ 62° (the rim's) | θ 62° |
| arm length (centreline) | 56.6 mm | **112.8 mm** | 104.7 mm | 88.0 mm |
| bend zone | 8.4 mm | **15.7 mm** | 12.5 mm | 7.1 mm |
| lever, bend zone to electrode | 37.9 mm | 62.6 mm | 54.6 mm | 65.7 mm |
| `bend_hint` (just touching) | 17° | 24.9° | 19.3° | 15° |
| fold on the **45 mm can** | 20.7° | **38.6°** | 30.7° | 17.5° |
| preload | 2.45 mm | 14.9 mm | 10.9 mm | 2.82 mm |
| force, whole-arm model, mid-slot | 0.83 N | **0.83 N** | 0.82 N | 0.40 N |
| peak stress, whole-arm model | 8.6 MPa | 12.7 MPa (bend zone) | 11.5 MPa | 4.7 MPa |

**The preload is big on purpose.** On an arm this long the bend zone, 55–75 mm from the electrode, is the
softest part of it: it bends back far more than the spring does. The generator's own `spring_force` takes
everything before the spring as rigid, so for this arm it reads 8.6 N, which doesn't apply. The whole-arm
model counts the zone and the rib, so the preload was sized on it to press like the rim
([arm-preload.md](arm-preload.md), "Eased"). The old 88 mm arm, sized on the generator's figure, pressed
half what the rim did. 12.7 MPa is about a quarter of PETG's yield.

The spring is the same length as `arm_rim`'s (23.9 mm in the reference set). The rib runs from the bend zone
(28.7 mm) to 88.9 mm along the arm.

## Forming

One fold, and not at the band. Leave the top of the arm flat: it hangs straight from the pad.

1. Find the bend zone: the thin (1.6 mm) stretch in the forward run, **26.7 mm long, starting 100.8 mm from the
   bolt** along the arm, 24 mm past the end of the turn.
2. Warm it as for the other arms (build guide, section 6), shielding the spring and the rest of the arm.
3. Fold it over the **45 mm can**, the can square across the strip and the skin face against the can, as on every
   other arm, until it lies round the can: **65.6°**. The last 50 mm then point inward, toward where the cheek will be.
4. On the head: the electrode should sit under the pupil, just below the lower orbital rim, with the run along the
   cheekbone clear of the skin. A degree of fold is about 0.6 mm into the skin, or 0.09 N.

## Files

- `../headband.py` builds them, as `ARMS["arm_infraorbital"]`, in all three sets
  (`stl/arm_infraorbital_{L,R}_{petg_dry,petg,pla}.stl`), along with the band and covers that carry them.
  The STLs from before the third set are in `stl/before_third_set/`, and from before the wrap in `stl/before_wrap/`.
- `next-pass/face_model.py` (the face) and `next-pass/formed_arm.py` (fold it, check it; `--wing` adds the wing's
  sweep, `--mesh` writes the formed display meshes) are the checks behind "The wrap".
- `../under_eye_arms.py` prints `formed_arm.py`'s report for this arm. `--build` rebuilds just the `_petg_dry` and
  `_petg` pairs, quicker than a full run when only the arm changed.
- `stl/placed_for_fusion/arm_infraorbital_{R,L}.stl` are the flat arms as printed, placed on the band (from
  `next-pass/placed_for_fusion.py petg_dry`); `arm_infraorbital_{R,L}_formed.stl` are the same arms bent to touching,
  for display. The flat ones stick out in front of the face (to y 119): that is the unfolded run, not a clash.
- `print/v4_undereye_bias_petg_a1.{3mf,gcode}`: **the plate Kai asked for on 2026-12-08** ("just the under eye
  and the center one"): the two under-eye arms and `pod_bias_petg`. **55 m 22 s, 11.81 g PETG** (2026-12-10, Ø2.0 sewing holes; print the `_bbs` file).
- `print/v4_arms_dry_undereye_petg_a1.{3mf,gcode}`: the full PETG arm set plus the pair (both mastoids, both
  rims, both forehead pods, `pod_bias_petg`, 2 cable clips, the 2 under-eye arms). **2 h 5 m 43 s, 29.01 g** (2026-12-10; print the `_bbs` file).
- `print/v4_undereye_pair_petg_a1_bbs.gcode.3mf`: **just the two under-eye arms** (`_petg_dry`), for Kai's reprint on
  2026-12-10. **50 m 44 s, 8.48 cm³ PETG** (re-sliced later on 2026-12-10 for the Ø2.0 sewing holes, 25 holes per arm where it had 26: next-pass.md, "Built 2026-12-10: bigger sewing holes"; was 50 m 10 s, 8.54 cm³), `a1_process_arms_nobrim`. The `_bbs` file is the one to print (repacked by
  `hardware/print/bambu_repack.py`); `v4_undereye_pair_petg_a1.{3mf,gcode}` are the raw slice. Before slicing, the STLs
  were checked against a fresh build of `ARMS["arm_infraorbital"]` (same box, 87.0 × 101.1 × 4.0, same volume) and
  `under_eye_arms.py` still reports 148.9 mm, the electrode at x 33, z −22 under the pupil, 0.80 N.
- Both re-sliced 2026-12-09 for the wrap, with `a1_process_arms_nobrim`: Textured PEI, flow 13, no brim,
  no ironing, no support. `bed_grip`: every part is held. The versions before are in
  `print/superseded/*.PRE-WRAP.*` (and `*.PRE-THIRD-SET.*` before that).
- Slice commands, from `..`:

  `./print/slice.sh v4_undereye_bias_petg_a1 a1_process_arms_nobrim petg "" arm_infraorbital_L_petg_dry.stl arm_infraorbital_R_petg_dry.stl pod_bias_petg.stl`

  `./print/slice.sh v4_arms_dry_undereye_petg_a1 a1_process_arms_nobrim petg "1,1,1,1,1,1,1,2,1,1" arm_mastoid_L_petg_dry.stl arm_mastoid_R_petg_dry.stl arm_rim_L_petg_dry.stl arm_rim_R_petg_dry.stl pod_forehead_L_petg_dry.stl pod_forehead_R_petg_dry.stl pod_bias_petg.stl cable_clip.stl arm_infraorbital_L_petg_dry.stl arm_infraorbital_R_petg_dry.stl`

- The band (`band_v3_long.stl`, `band_v3_short.stl`) and covers (`wood_plate1_{R,L}`, `wood_plate1_short_{R,L}`)
  changed with the station. No band plate was re-sliced.
- `docs/next-pass/placed_for_fusion.py` places the pair at θ 74 now, with the other arms, and puts them in
  `assembly_v4`. The versions of the scripts and docs from before are in `docs/` (`*_before_third_set.py`) and
  `docs/next-pass/superseded/`.
