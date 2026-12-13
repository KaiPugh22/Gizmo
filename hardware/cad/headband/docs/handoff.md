# Headband — state of play

Written 2026-11-25, to pick this up cold or in a fresh chat. Updated
2026-11-29 for the generator changes of 2026-11-27 and 28, and 2026-12-01 for
the print fixes, sewing holes, covers A and the Fusion re-import.

**Design rationale lives in [../README.md](../README.md)**, which is the long
document and the one to read for *why* anything is the shape it is. This file
is only the three things a README is bad at: what is true right now, what is
still open, and which traps have already cost a debugging round. Where this
file and the code disagree, the code wins — check it.

## State on 2026-12-01: read this first

Kai, 2026-12-01: "finalize the actual headband, so I can start putting in the electrodes and stuff into
it ... the electronics is now here." **[build-guide.md](build-guide.md) is the bench guide for the bare v4
band with dry electrodes**, from the snap test to a first wear. What changed that day:

- **2026-12-12, latest: no under-eye arms, and the band has its shorter front plate again** (Kai: "can we drop them
  and go back to using the old band that's smaller?", after asking how likely under-eye tracking was: "we were
  struggling from the test to even find like a good bony area"). `arm_infraorbital` moved from `ARMS` to
  `RETIRED_ARMS` in `../headband.py`; nothing else in the generator changed. plate1 is 57.0–106.1 mm of arc again
  (nut lane 61 to 102), its covers θ 40.1–70.5 with bolts at θ 48 and θ 62. **The rebuilt `band_v3_long`,
  `band_v3_short`, the four `wood_plate1*` covers and `v4_params.json` are byte for byte the files in
  `stl/before_third_set/`, and every other STL is byte for byte what it was on 2026-12-11**, so the band printed
  before 2026-12-09 is the current band and the Ø2.0 sewing holes stay. `stl/engraved/wood_plate1_{R,L}.stl` are the
  2026-12-02 engraved covers again; `stl/placed_for_fusion/` is rebuilt (arms unchanged, `assembly_v4` and the display
  band are the shorter band). Retired, moved and kept: the arm STLs, the longer band and covers
  (`stl/superseded/third_set_2026-12-12/`), the placed and formed arm meshes
  (`stl/placed_for_fusion/superseded/third_set_2026-12-12/`), the three under-eye print plates
  (`print/superseded/*.UNDER-EYE-RETIRED.*`). `hardware/cnc/band_plate1` (the longer covers) is not to be run.
  **Fusion: `EEG Headband v1` is saved as v14 with all of this** (Kai, 2026-12-12: "Yes, update it", to "update and
  save the headband document"). Re-imported in place with `next-pass/fusion_reimport.py`, every box 0.0000 off its
  file: the four engraved plate1 covers (`stl/engraved/`), the seven arms (`stl/placed_for_fusion/`, so the document
  has the Ø2.0 sewing holes at last), `band_v4_short`, `assembly_v4`, and the long band **as printed**
  (`band_v4_long_display.stl`, new in the script's list) as the mesh `band_v4_long (as printed, display mesh)` in
  `band_v4_long`, shown, with the native solid `band_v4_long_solid` still hidden beside it, so the anchors show where
  they print. `arm_infraorbital_R/L` are hidden, not deleted. 24 components, timeline 153, healthy. The master was
  first moved to v12 (01:00) and then to **v14** (01:10): `check` 0 among 291 solids, `meshcheck` 0 with the band mesh
  in it. **The master is saved as v26** (02:03, Kai: "Save it now"). A second, modified copy of v13 is still in Fusion's memory from the
  stopped re-import of 2026-12-11; it is not a tab, v14 holds everything it had, and it should be discarded if Fusion
  asks.
  [under-eye-arms.md, "Retired, 2026-12-12"](under-eye-arms.md).
- **2026-12-11: no ear clip, the left mastoid is the reference** (Kai: "stop using the ear clip and just use
  the mastoid"). Nothing printed changes. The `arm_mastoid_L` lead goes in J6 pins 3 / 4 (`REF_BUS`) and `E_TP9`'s
  pins 11 / 12 stay empty, so the left mastoid is the contact every channel but the gaze pair hangs on: seat it first.
  Wiring table: [build-guide.md](build-guide.md). Why, and what it costs: [../README.md](../README.md), "REF and BIAS",
  and `software/firmware/bc_eye/README.md`, "The reference is the left mastoid". The ear dock and the ear caps are not
  needed any more.
- **2026-12-10: bigger sewing holes** (Kai: "on the pet G arms, can you make the holes bigger? Because I don't
  think I could fit a sewing needle through there"). `ARM_SEW_D` 1.4 → **2.0 drawn (about 1.8 printed)**, `ARM_SEW_EDGE`
  1.2 → 1.0. 2.2 was the aim, but it lost holes even with the 1.0 edge, so by the rule set for the job it is 2.0 / 1.0.
  Two arms still lose one hole each, a rib pair that becomes one centre hole: `pod_forehead_{R,L}_petg_dry` (4 → 3)
  and `arm_infraorbital_{R,L}` in every set (26 → 25). Every other arm keeps its count; no hole is in a spring, bend
  zone or land. The 27 arm STLs, `assembly_preview` and `placed_for_fusion/` (arms, `_formed` pair, `assembly_v4`) are
  rebuilt, and the ten that exist in Fusion are re-imported into `EEG Headband v1` (2026-12-11, **unsaved on v13**; Kai stopped
  the save, so leave it unless he asks; next-pass.md, "Built 2026-12-10"); the four PETG arm plates are re-sliced and repacked, print the `_bbs` files:
  `v4_arms_dry_petg_a1` 1 h 22 m 15 s, 18.52 g; `v4_undereye_pair_petg_a1` 50 m 44 s, 10.60 g;
  `v4_undereye_bias_petg_a1` 55 m 22 s, 11.81 g; `v4_arms_dry_undereye_petg_a1` 2 h 5 m 43 s, 29.01 g (no brim, no
  ironing, as before). **Fusion not updated**: re-import the arms with `next-pass/fusion_reimport.py`. Old files in
  `stl/superseded/before_sew_2mm_2026-12-10/`, `stl/placed_for_fusion/superseded/before_sew_2mm_2026-12-10/`,
  `print/superseded/*.PRE-SEW-2MM.*`. [next-pass.md, "Built 2026-12-10: bigger sewing holes"](next-pass.md).
- **2026-12-09, latest: the under-eye arm is a wrap, so it really gets under the eye** (Kai: "I don't think they're
  going to reach under the eye"). On a proper face model (new `next-pass/face_model.py`, `next-pass/formed_arm.py`) the
  θ 74 hook met the cheekbone at about 10° of fold and stopped 11 mm off the face, beside the eye. The generator's
  head model had no face, so nothing caught it. Now the arm (same station, θ 74) hangs straight down the temple,
  runs forward along the cheekbone, and its one bend zone, 26.7 mm in that run from 100.8 mm, folds 65.6° round the
  45 mm can to wrap the tip round the cheek. Formed, the electrode lands at **(33, 87.7, −22)**: under the pupil, below
  the lower lid, 0.80 N, the land 11.7° off the skin. 148.9 mm long, spring 13 mm. Clear of the eye opening, 3.9 mm
  from the rim arm, **9.5 mm from the wing's whole sweep**. Band and covers unchanged. Six arm STLs, `assembly_preview`,
  `placed_for_fusion/` (plus `arm_infraorbital_{R,L}_formed.stl`, bent to touching, for display) and both under-eye
  PETG plates regenerated (`v4_undereye_bias_petg_a1` 54 m 48 s, 11.9 g; the full plate 2 h 5 m 7 s, 29.3 g; every
  part held); old ones in `stl/before_wrap/`,
  `placed_for_fusion/superseded/before_wrap_2026-12-09/`, `print/superseded/*.PRE-WRAP.*`.
  [under-eye-arms.md, "The wrap"](under-eye-arms.md).
- **2026-12-09, later: the under-eye arms are a third set, at their own station** (Kai: "also the 3rd set of under eye
  arm", worn with the rims, not instead of them). `arm_infraorbital` is in `ARMS` now, at **θ 74° (112.0 mm of arc)**,
  20 mm behind `arm_rim`, with its own M3 pair. **plate1 grew 57–106 → 57–128 mm of arc**, so the band (long and short)
  and the four plate1 covers are new parts, with a third bolt at θ 74. The mastoid plate, its covers, the keystone and
  the long band's length are unchanged. The arm is reshaped for the station (112.8 mm, 38.6° on the 45 mm can, 0.83 N
  in the whole-arm model, like the rim). Both under-eye PETG plates re-sliced: `v4_undereye_bias_petg_a1` 46 m 29 s,
  9.8 g; `v4_arms_dry_undereye_petg_a1` 1 h 56 m 38 s, 27.2 g; every part held. **Open:** the engraved plate1 covers and
  CNC block1's plate1 covers are the old length; BC-EYE has no input for the pair (stated reading: they take CH5/CH6,
  the rims keep CH7, needs board rework); the plate1 countersunk heads now stand 0.63–0.79 mm proud (item 12 below,
  worse with the longer cover); Fusion not updated. Old files in `stl/before_third_set/`, `*_before_third_set.py` and
  `print/superseded/*.PRE-THIRD-SET.*`. [under-eye-arms.md, "A third set"](under-eye-arms.md).
- **2026-12-09, later: `EEG Headband v1` v13 has the third set** (the under-eye arms at θ 74, shown), plate1's covers as
  plain blanks (re-engrave, then re-import from `stl/engraved/`), the short band and `assembly_v4` rebuilt, and the long band
  as a display mesh, with the native solid hidden. The old placed files are in
  `stl/placed_for_fusion/superseded/before_third_set_2026-12-09/`. The master (v16) links it.
- **2026-12-09: `EEG Headband v1` carries today's arms, saved as v12; the master (v14) links it** (Kai: "why havent you updated fusion with all the new
  parts", then "Yes, update it"). `next-pass/placed_for_fusion.py petg_dry` rebuilt `stl/placed_for_fusion/` (the 2026-12-02
  files are in its `superseded/before_2026-12-09/`), and `next-pass/fusion_reimport.py` swapped in the seven arms
  (`pod_bias` at 24 mm, from `pod_bias_petg.stl`), `assembly_v4`, and the under-eye pair as new hidden components
  `arm_infraorbital_R/L` (both scripts now carry them). Every box 0.0000 off its file, timeline 152, healthy. Not
  re-imported: the native long band (anchors still centred, below) and the hidden `band_v4_short` (13 triangles off).
  Saved at Kai's word ("save everything"); `meshcheck` in the master is 0.
- **2026-12-08: `pod_bias` 28 → 24 mm** (Kai: "Middle bias, shorter still"). The land is at its r 5 floor, the rib
  1 mm, and there is no slot travel, all as per-arm overrides (`land_r`, `rib_min`, `slot`). Below 24 the land would
  cut into the rib. Fold just to touching on the 30 mm tube: about 2.2 N per extra degree now. Both PETG plates are
  re-sliced (1 h 22 m, 18.7 g; under-eye 1 h 54 m, 26.7 g), and every part is held. Kai only wants the new shapes
  reprinted ("just the under eye and the center one"), so `print/v4_undereye_bias_petg_a1` has just those three:
  43 m 53 s, 9.3 g, held, made with `./print/slice.sh v4_undereye_bias_petg_a1 a1_process_arms_nobrim petg ""
  arm_infraorbital_L_petg_dry.stl arm_infraorbital_R_petg_dry.stl pod_bias_petg.stl`. [arm-preload.md, "Shorter
  bias"](arm-preload.md).
- **2026-12-06, late: eased, a 28 mm `pod_bias`, and hooked under-eye arms** (Kai: "slightly too much pressure";
  the middle spring "shortened, and be really quite small"; the under-eye ones "a lot bigger and a lot more
  curved"). `pod_forehead` and `arm_rim` preload ×0.85 (−15 % force), mastoids unchanged. `pod_bias` is a 28 mm
  stub on the **30 mm tube**, folded just to touching. `arm_infraorbital` is a 104.7 mm hook, sized on the
  whole-arm model to press like the rim. Plates re-sliced; nothing printed; the Fusion master still has the old
  `pod_bias`. Kai also started on "the support" and on moving the band further back, and parked both.
  [arm-preload.md](arm-preload.md), "Eased"; [under-eye-arms.md](under-eye-arms.md), "The hook".
- **2026-12-06: one former, the 45 mm can, for every PETG arm** (Kai: "I don't have a 40mm tube"). `arm_mastoid`
  and `pod_bias_petg` moved off the 40 mm tube at the same preload, with bend zones 10.53 → 11.82 and 7.38 → 8.30.
  The force is unchanged by the generator, and 4–5 % lower in the whole-arm model. `pod_bias_pla` goes to the
  30 mm tube. The 9 changed STLs are regenerated (the old ones are in `stl/before_45_can/`). Both PETG plates
  were re-sliced: `v4_arms_dry_petg_a1` 1 h 23 m 50 s, 19.03 g, and `v4_arms_dry_undereye_petg_a1` 1 h 51 m 45 s,
  25.62 g. Arms printed before this change come out short on the can; reprint them.
  [arm-preload.md, "One former"](arm-preload.md).
- **2026-12-06: wider necks on the short arms** (Kai: "a lot of the smaller arms have really thin necks"). The spring
  rails on `pod_forehead` and `pod_bias` tapered to 2.75 mm; now 4.5, as on the rims. Preload eased to 1.76 to hold
  2.48 / 2.35 N, stress ×0.61. Both PETG plates re-sliced (1 h 25 m, 1 h 53 m). [arm-preload.md, "Wider necks"](arm-preload.md).
- **2026-12-06: thicker springs, 1.0 mm** (Kai: "a little bit thicker to apply a bit more pressure"). `SPRING_T` = 1.0 on
  every arm, preloads eased to 0.8 and bend zones re-solved on the same formers: force ×1.56 (pods 2.48 N, rims 1.74,
  bias 2.35, mastoids 2.54, under-eye 1.65), bending stress unchanged, snap land still 0.8. Both PETG arm plates re-sliced
  with no brim: `v4_arms_dry_petg_a1` 1 h 24 m 46 s and 18.99 g, `v4_arms_dry_undereye_petg_a1` 1 h 52 m 31 s and 25.58 g.
  The build guide's section 5 scale figures are now stale. [arm-preload.md, "Thicker springs"](arm-preload.md).
- **2026-12-06: no brim on the PETG arm plates** (Kai: "get rid of the brim entirely ... not really needed for
  the PETG arms"). New `print/profiles/a1_process_arms_nobrim.json` is `a1_process_arms` with `brim_type` no_brim.
  `v4_arms_dry_petg_a1` is 1 h 22 m 33 s, and `v4_arms_dry_undereye_petg_a1` is 1 h 49 m 56 s. The arms lie flat, so
  their whole footprint is the first layer (800-1550 mm² each), and `bed_grip` passes every part. Kai also reports
  that some printed arms **snapped while he peeled the brim off**: the 0.8 mm springs. No brim removes the cause.
- **2026-12-06: the band plates print with tree supports** (Kai: "the overhang is too great where the slot
  is ... just add clean tree supports"). Printed standing, the rail slot's flat roof is an unsupported overhang
  27–41 mm long. The nut lane's 1.8 mm ledge sits above it, and the arches' undersides are 3.5 mm above the bed.
  A geometry fix (45° teeth on the slot roof) was tried and dropped the same day at Kai's word. The band is
  unchanged. New `print/profiles/a1_process_band_tree.json` is `a1_process_band` with `enable_support` on (tree(auto),
  allowed on the model, 0.2 mm gap, 2 interface layers, all already in the profile). The supports land under
  the arches, in each slot from both faces, and as a thin column in each elastic anchor's slot.
  `v4_band_long_pla_a1` is 1 h 33 m 47 s and 29.8 g (was 58 m and 24.7 g). `band_v3_short_pla_a1` is 1 h 6 m 38 s.
  12 mm brim, no ironing. Slice with `a1_process_band_tree` in place of `a1_process_band` for any plate with a band.
- **2026-12-06: under-eye test arms for vertical gaze** (Kai: arms that "loop around to the bottom of my
  orbitals"). `arm_infraorbital_L/R` clamp at the rim arms' station and replace `arm_rim` for a test. The
  electrode lands about 22 mm below the line of the eye corners, under the forehead pod; 1.06 N, folded on
  the 45 mm can. BC-EYE has no spare channel, so they use the rim arms' leads. They are built by
  `../under_eye_arms.py`, which imports the generator and does not change `ARMS` or any other STL. New plate:
  `print/v4_arms_dry_undereye_petg_a1` (the PETG arm set plus the pair, 1 h 58 m, 26.7 g, 5 mm brim via
  `a1_process_arms`). Everything is in [under-eye-arms.md](under-eye-arms.md).
- **2026-12-04: more preload on every arm, the mastoids twice as much** (Kai: the mastoids "are not given
  enough pressure ... all of them could do with a little bit more"). Each arm in `ARMS` now has a `preload`
  and a `former`. Preload went from 3.0 to 3.6 mm on the forehead pods and rims, to 3.45 mm on `pod_bias`
  and to 6.0 mm on the mastoids. The bend zones were re-solved to the same formers: 10.0 / 9.1 / 11.0 mm,
  with `pod_bias` unchanged at 9.0 but now folded on the 40 mm tube. The springs are untouched. On the
  PETG plate that gives 1.59 / 1.11 / 1.63 / 1.44 N by the generator, or 1.47 / 0.82 / 0.83 / 1.83 N by the
  whole-arm model. The mastoid was 0.81 / 0.43 N, the weakest by far. The PETG plate takes it, with the pods
  near yield only with the electrode at the band end of its slot. The PLA plate does not take it.
  **The build guide had `pod_bias` on the 27 mm tube**, which is right only for `pod_bias_pla`: on
  `pod_bias_petg` it folds to 36°. Fixed. The 21 arm STLs were regenerated (the other 18 STLs are byte for
  byte the same; the old arms are in `stl/before_preload/`). Both arm plates were re-sliced:
  `v4_arms_dry_petg_a1` 1 h 34 m 32 s, 21.13 g, and `v4_arms_dry_pla_a1` 1 h 22 m 9 s. The old plates are
  in `print/superseded/*.PRELOAD-3MM.*`. The Fusion document and `stl/placed_for_fusion/` still have the
  old arms, a 0.4 to 1.0 mm shift of the bend-zone edge. Everything, including how to re-form arms printed
  before this change, is in [arm-preload.md](arm-preload.md).
- **2026-12-02: the star chart is cut into all seven covers' CAD** (Kai: "Yes, into CAD"). Engraved covers
  are in `stl/engraved/wood_*.stl` (and `step/engraved/wood_*.step`), one valid solid each, every check
  passing. `next-pass/fusion_reimport.py` now points its seven `wood_*` entries there, and
  `stl/placed_for_fusion/assembly_v4.stl` was rebuilt with the engraved long covers (768k triangles, against
  324k with the blank covers: the hidden display body is more than twice as heavy in the Fusion document, and in every
  master that links it). A review pass the same day made the engraved walls match the depth maps to 0.014 and the
  STL facets lie within 0.005 of the surface. **`stl/wood_*.stl` stay blank**, because
  `../../engravings/band_stars.py` reads them to find the face.
  Run order, paths from this folder, each with the crown-cad venv's `python -I -B`: `../headband.py`, then `../../engravings/band_stars.py`,
  `../../engravings/band_stars_strokes.py` and `../../engravings/band_stars_cad.py`, then
  `next-pass/placed_for_fusion.py`, then the Fusion re-import (`next-pass/fusion_reimport.py`). Not imported into
  Fusion yet; nothing saved there.
  See [../../engravings/README.md, "Band covers: stars in CAD"](../../engravings/README.md#band-covers-stars-in-cad-2026-12-02).
- **The band would have printed in mid-air.** The elastic anchors (28.5 tall on a 17 band) were centred,
  5.75 mm past both edges, so stood on its edge the band touched the bed only at the anchors, and the
  sliced gcode laid nothing else until z 6.0. Now `END_BOSS_Z` = 5.75 puts each anchor flush with the
  bottom (bed) edge; the elastic runs 5.75 mm above the band's centreline. Only `band_v3_long.stl` and
  `band_v3_short.stl` changed (every other STL regenerated byte-identical). The plates sliced with the old
  band are in `print/superseded/*.FLOATING-BAND.*`: `v4_long_full_dry_pla_a1`, `v4_long_full_pla_a1`,
  `band_v3_short_pla_a1`. `ear_dock.py` still copies the centred anchor.
- **The fan was on from layer 2 on every band plate.** `a1_process_band` asks for 4 fan-off layers, but
  the filament profile's 1 wins. New `print/profiles/a1_filament_pla_band.json` (PLA with 4) is used for
  plates that carry a band: slice with `pla_band` instead of `pla`.
- **Two plates now, not one.** On the one-plate layout the arranger pushed the band against the bed
  edge and its 12 mm brim was cut to 4–8 mm along its outer flank (that plate is in
  `superseded/*.BRIM-CUT-BY-BED.*`). Now `print/v4_arms_dry_pla_a1` (six `_petg` arms in PLA,
  `pod_bias_pla`, 2 clips; `pla`; 1 h 22 m since the sewing holes, was 1 h 12 m) and `print/v4_band_long_pla_a1` (the band alone;
  `pla_band`; 58 m). Both on `a1_process_band`; every brim checked full in the gcode, 35–55 mm from the
  bed edges. `band_v3_short_pla_a1` re-sliced too (42 m 46 s). Commands:
  `./print/slice.sh v4_band_long_pla_a1 a1_process_band pla_band "" band_v3_long.stl` and
  `./print/slice.sh v4_arms_dry_pla_a1 a1_process_band pla "1,1,1,1,1,1,1,2" arm_mastoid_L_petg.stl arm_mastoid_R_petg.stl arm_rim_L_petg.stl arm_rim_R_petg.stl pod_forehead_L_petg.stl pod_forehead_R_petg.stl pod_bias_pla.stl cable_clip.stl`
- **The rim arms' meshes were missing their top face.** `build_arm('arm_rim', 'petg')` gives an
  invalid solid, and `export_stl` dropped the bad face: 406 open edges, 1854 against the solid's
  1970 mm³. `main()` now runs `.fix()` on an arm only when it is invalid: `arm_rim_L/R_petg.stl` are
  1 open edge and 1969.7 mm³; nothing else changed. The cause inside the solid is not found.
- **Settled for the bare band:** `pod_bias` takes an M3 × 8 pan head over two 0.5 mm washers, or an
  M3 × 7 (Open #17); white 16.7 mm domes at every site (the land is r7.0; 12 mm domes were dropped on
  2026-11-22 and the README still says 12 at the rim); leads are lashed with thread at the arm's Ø2.0 hole
  (the 3.2 mm tie hole is gone) and tied round the four arches; formers 45 / 45 / 40 / 27 mm for forehead,
  rim, mastoid, `pod_bias`.
- **The snap fit through the 0.8 mm land is settled**, not untested as the 2026-12-01 audit said: Kai
  tested the coupon on 2026-11-19 (holes 4.03 / 4.26 / 4.63 measured; the snaps fine on the first two,
  the 4.5 the best, the 4.8 too loose), the electrodes all continuity-tested clear on 2026-11-22, and
  the arms printed since held their snaps. The audit missed it because no doc recorded the latch.
- **The electronics that arrived are the BC-EYE PCBs** (2026-12-01), brought up in another session.
- **Sewing holes in the arms** (Kai's line 5, 2026-12-01): `ARM_SEW_HOLES` puts Ø1.4 holes (about 1.2
  printed; **Ø2.0 since 2026-12-10**, top of this file) in pairs on the clamp plate beside the lash hole and along the 3 mm rib, never in a spring, bend
  zone or land, for sewing a fabric sleeve on later. Only the 21 arm STLs and `assembly_preview` changed;
  `False` rebuilds the old arms byte for byte; springs and `cover_check.py` unchanged. Both arm plates
  were re-sliced from the holed arms the same day: `v4_arms_dry_petg_a1` 1 h 35 m 9 s, 16.94 cm³,
  21.18 g (PETG 245 / 70 °C) and `v4_arms_dry_pla_a1` 1 h 22 m 11 s, 17.28 cm³. The holes cost about
  15 minutes of small perimeters. The hole-less plates are in `print/superseded/*.NO-SEW-HOLES.*`.
  Kai prints the arms in PETG, so the PETG plate is the plan. Its slice command is
  `./print/slice.sh v4_arms_dry_petg_a1 a1_process_band petg "1,1,1,1,1,1,1,2" arm_mastoid_L_petg_dry.stl arm_mastoid_R_petg_dry.stl arm_rim_L_petg_dry.stl arm_rim_R_petg_dry.stl pod_forehead_L_petg_dry.stl pod_forehead_R_petg_dry.stl pod_bias_petg.stl cable_clip.stl`. See
  [next-pass.md, "Built 2026-12-01: sewing holes in the arms"](next-pass.md#built-2026-12-01-sewing-holes-in-the-arms).
- **Band covers A, the hub covers' style** (Kai's line 4, 2026-12-01): `WOOD_SHAPE = "A"` replaces E's
  crests with one R 90 arc along each cover's top (plate1 peaks at z 15.5, level with hub cover A's top);
  ends, corners, channel, notches, groove, kerf, rebate and bolts are E's, and an anchor end runs level
  into E's own end. Only the seven `stl/wood_*.stl` changed (E's are in `stl/before_cover_A/`; `"E"` and
  `""` rebuild byte for byte). A full `main()` run the same day brought `assembly_preview.stl` and
  `v4_params.json` up to date (`WOOD_SHAPE` "A", plus `WOOD_ARC_*`). Nothing else changed; the old two are
  in `stl/before_full_run_2026-12-01/`. Re-imported into the headband's Fusion document the same day (below).
  See [next-pass.md, "Built 2026-12-01: band covers A, the hub covers' style"](next-pass.md#built-2026-12-01-band-covers-a-the-hub-covers-style).
- **Band covers A, 2 mm taller** (Kai's second list, line 3, 2026-12-01: "a bit taller even still"):
  `WOOD_ARC_LIFT = 2.0` raises each cover's arc 2.0 over its R 90 rise. Rises are now 5.19 / 5.80 / 3.11 /
  4.55 (keystone / plate1 / plate2 / plate1_short); plate1 peaks at z 17.5, 2.0 over the hub covers' top
  corners. Arch ends keep the R4 corners; at the anchor ends the hollow lands where it did, so the last
  4.4 mm before the anchor are A's. Every check came out as A's (saddle gap 4.58, ear-dock zone z 11.69,
  arms, bolts, groove, kerf). `0` rebuilds A byte for byte. Changed: the seven `stl/wood_*.stl`,
  `assembly_preview.stl`, `v4_params.json` (new key) and `stl/placed_for_fusion/assembly_v4.stl`; nothing
  else (hashes). The old ones are in `stl/before_cover_A_taller/`. **Saved as version 10 on 2026-12-02**,
  and the master (v11) links it. The first re-import was lost to a save that stalled and a quit, so it was
  done again after a restart, with the same result as below. History: the seven covers and `assembly_v4` swapped in place by
  `next-pass/fusion_reimport.py` (every box 0.0000 off its file, timeline still 148 items, nothing
  unhealthy, visibility as before; `assembly_v4` 323,628 triangles of the file's 323,654, zero-area ones
  dropped). The save was held: Kai's reply read as "re-import and save" but was not clear enough to save
  on. He then said "Yes, save both" (2026-12-02, 00:50); that save stalled in Fusion and the re-import
  was lost when Fusion quit (`../../master/docs/handoff.md`, "Pick up here"). See [next-pass.md, "Built 2026-12-01: taller band covers"](next-pass.md#built-2026-12-01-taller-band-covers).
- **`EEG Headband v1` re-imported and saved, on Kai's word** ("Yes, re-import", 2026-12-01). Fusion was
  offline, so the save is held locally. The document still reads version 8 and becomes 9 when it uploads.
  In place, inside the same components:
  - the five band covers (shape A);
  - the 4.3 mm `pad_cap_v4`;
  - `band_v4_short` (the anchor fix);
  - the seven arms, now the **`_petg_dry` set with sewing holes**, and `pod_bias` from `pod_bias_petg`
    without its boss (the document carried the `_pla` set before);
  - `assembly_v4`.

  Added hidden: `wood_plate1_short_R/L`. Every mesh matched its file's box to 0.0000 mm, and the timeline
  is 148 items, all healthy. The master's link was moved to it, its looks re-applied, and its `meshcheck`
  went from 4032 vertices to **0**. See "What is in the Fusion document" below.
- **Found and left:** `SIL_T` (the silicone strip) is not in the head model, so a strip moves every arm 3 mm
  off the head.
- **Found and left: `assembly_preview.stl` shows the v1 band.** `main()` builds the preview on
  `build_band()`'s v1 C band (`band.stl`), not on the v4 band that prints (`band_v3_long.stl`). The
  arms and covers in it are right. The Fusion document's `assembly_v4` no longer comes from it.
- **Open: the document's native long band still has centred anchors.** `fusion_headband.py` never reads
  `END_BOSS_Z`. Porting it means an offset on the anchor sweep and on the slot cut, but each anchor's bottom
  face then lies flush with the band's bottom face, the coplanar join that Fusion's kernel has refused
  before (traps, below). So it was not done blind. The hidden `assembly_v4` and `band_v4_short` show the
  anchors as they print.

## State on 2026-11-29

- **The generator moved on and nothing else did.** On 2026-11-27 and 28
  `headband.py` got new wooden covers, new pad caps, a fixed centre pod
  (`pod_bias`) and a cover for the short band. It now writes **40 STLs**
  (it was 37). The details are in the README, under
  [What changed on 2026-11-27 and 28](../README.md#what-changed-on-2026-11-27-and-28).
- **The band covers are E, "crown points", since 2026-11-29** (A since 2026-12-01, above; `WOOD_SHAPE = "E"`;
  `""` rebuilds the plain covers exactly; see [next-pass.md, "Built 2026-11-29: band covers E"](next-pass.md#built-2026-11-29-band-covers-e)).
  Only the seven `stl/wood_*.stl` were rebuilt, and the old ones are in `stl/before_cover_E/`.
  (Re-imported into `EEG Headband v1` as shape A on 2026-12-01, above.)
- **The headband's Fusion document `EEG Headband v1` was still version 8 and
  had none of it** until the 2026-12-01 re-import (above).
- **Nothing new has been printed or milled.** One new plate was sliced:
  `print/v4_long_full_dry_pla_a1`, the one to use for dry electrodes (retired
  2026-12-01; use an arm plate with sewing holes plus `v4_band_long_pla_a1`,
  top section). The old
  `v4_long_full_pla_a1` carries the wet springs and is too soft for them.
- **The crown master document is not saved.** It holds the fifth, sixth and
  seventh passes, unsaved, on top of version 7. (They were saved later on 2026-11-29, queued as version 8;
  what came after was saved on 2026-12-01, queued as version 9.) It links to this headband
  document, so it still sees the old `pod_bias` with its 1.0 mm boss. Its
  `meshcheck` reports 4032 vertices of `pod_bias` inside the new saddle until
  this document is updated and saved, which needs Kai's word. (Done 2026-12-01: 0.)
- **Done 2026-12-01 (see the top section):** what to do in Fusion, when Kai says so, in `EEG Headband v1`: re-import
  `pad_cap_v4` (from `stl/pad_cap.stl`), `wood_keystone`, `wood_plate1_R`,
  `wood_plate2_R` and `pod_bias` (from `stl/pod_bias_petg.stl`, and the `_pla`
  and `_petg_dry` versions if the document carries them). Do it before the
  master is rebuilt: the old boss reaches y 107 and would clash with the
  saddle's new floor at 106. `wood_plate1_short_R` and `pad_cap_centre` are
  optional, only if the document shows the short band or the pad caps. That
  list comes from the builders' reports. No Fusion call was made to check it.
  Mind the `meshBodies.add` trap below.
- **Arms already printed:** file the Ø14 boss off `pod_bias`, down to the pad.

**The wooden parts, as the generator writes them now.** All are milled, not
printed.

| STL | what |
|---|---|
| `wood_keystone` | cover across the midline. Shared by both bands. 8.3 thick, L section, 26 notch |
| `wood_plate1_R/L`, `wood_plate2_R/L` | covers for the long band |
| `wood_plate1_short_R/L` | **new.** `plate1` for the short band. It stops at the short band's elastic anchor (θ 68.15). The long `plate1` runs to θ 70.55 and hits that anchor |
| `pad_cap` | six of these, 4.3 thick, countersunk, clamped by an M3 × 12, not glued |
| `pad_cap_centre` | **new.** One, 5.3 thick, for the fixed `pod_bias` station |

Each cover has a lead groove, a 1.0 mm fabric kerf and a 0.6 × 4 mm tuck
rebate at each end. Bolts at a dressed station are **M3 × 12 countersunk**,
not M3 × 8 and not M3 × 14. The nut sits inside the band's 4.0, so the stack
is wood 4.3 + boss 4.0 + band 4.0 = 12.3, and an M3 × 14 would stand 1.9 mm
proud on the forehead. The centre pod has no boss, so there the wood is 5.3
thick instead.

## One line

v4 is generated and sliced and has **never been printed**. The band that was
worn on 2026-11-22 was v4's predecessor; the wooden covers, the integral
elastic anchor, the wire lead-through and the cut crown lug are all newer than
that, so none of them has been on a head.

## Regenerate, and re-slice

```bash
~/.local/share/crown-cad/bin/python -I /Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/headband.py
```

65–105 s (the timing is from before 2026-11-27 and was not remeasured),
writes **40 STLs plus `stl/v4_params.json`** into `stl/`. The generator prints
the count at the end of its run, and the folder holds 40. The venv
lives outside `~/Documents` deliberately — iCloud evicts files under
Documents and Python then hangs with no error at all. Create it with the
command in the README's top block.

Slicing goes through **OrcaSlicer driven from Bash**, never BambuStudio's
CLI, which segfaults on every slice including a bare cube. One plate:

```bash
cd /Users/kai/Documents/SideProjects/Gizmo/mechanical/headband && ./print/slice.sh v4_long_full_pla_a1 a1_process_band pla "1,1,1,1,1,1,1,1,8" band_v3_long.stl arm_mastoid_L_pla.stl arm_mastoid_R_pla.stl arm_rim_L_pla.stl arm_rim_R_pla.stl pod_forehead_L_pla.stl pod_forehead_R_pla.stl pod_bias_pla.stl cable_clip.stl
```

**That command makes the retired wet plate (now in `print/superseded/`). For
dry electrodes use `v4_arms_dry_petg_a1` (the plan) or `v4_arms_dry_pla_a1`,
plus `v4_band_long_pla_a1`; their commands are in the top section.** The wet
`_pla` springs press 0.76 / 0.53 / 0.46 N (forehead pod, rim, mastoid), 1.75
times under the 1 to 1.5 N that dry silver cloth wants. The retired one-plate
dry build, `v4_long_full_dry_pla_a1`, took the six `_petg` arms, printed in
PLA, which is the deliberate dry pairing, and `pod_bias_pla`. Its command was not recorded in the report. By the same
signature it would be this, which is a reconstruction and has not been run:

```bash
./print/slice.sh v4_long_full_dry_pla_a1 a1_process_band pla "1,1,1,1,1,1,1,1,8" band_v3_long.stl arm_mastoid_L_petg.stl arm_mastoid_R_petg.stl arm_rim_L_petg.stl arm_rim_R_petg.stl pod_forehead_L_petg.stl pod_forehead_R_petg.stl pod_bias_pla.stl cable_clip.stl
```

The signature is `slice.sh <plate-name> <process> <pla|petg> <clones|""> <stl>
[stl...]`. `<process>` is the profile basename — `a1_process_band` for the
12 mm brim the tall thin band needs, `a1_process_flat` for 5 mm. STLs are bare
filenames, resolved against `stl/`. `<clones>` is one count per STL.

`slice.sh` reports time, cm³, flow, brim count and support count, and retries
up to five times — see the arranger trap below.

## Two models, one contract

| | |
|---|---|
| [`headband.py`](../headband.py) | build123d. **The source of truth.** Writes every STL. |
| [`fusion_headband.py`](../fusion_headband.py) | native Fusion 360 solids, same parts, for editing by hand. |
| `stl/v4_params.json` | 64 entries (41 before 2026-11-27): the constants + the per-band plate/cover/arm tables, written by `headband.py` on every run and read by the Fusion builder. |

The JSON is what stops the two derivations drifting: change a constant in
`headband.py`, re-run, and the Fusion side picks it up. Nothing else is
shared. The v4 band was ported and verified before 2026-12-01 — **18.594 cm³
in Fusion against the generator's 18.589, 0.03 %** — one body, no unhealthy
features, every fillet taken. Its elastic anchors are still centred, since
`END_BOSS_Z` is not ported. Nothing else is ported yet; the arms, pods, covers
and short band exist in Fusion only as meshes, and `end_fitting` and
`test_fit` are v3-era parametric solids.

An exported STL measures **18.558 cm³**, about 0.17 % under the solid. That is
faceting, not a discrepancy — do not chase it.

### What is in the Fusion document

`EEG Headband v1`, cleaned up 2026-11-25 and saved as version 8 (7 was the
clean-up, 8 the forked arms). **Re-imported and saved on 2026-12-01**, offline:
the document reads version 8 until the save uploads as 9. Fusion's version
history is the undo: version 8 is the state before the re-import, and versions
1–6 predate all of this.

The re-import is [`next-pass/fusion_reimport.py`](next-pass/fusion_reimport.py). It swaps a mesh
body inside its existing component, so the occurrence, its visibility and the master's link to it stay.
It checks each mesh against its file's box and deletes the old import feature, so the timeline doesn't
grow. Fusion's mesh import is a "Base Mesh Feature" that the API gives only as a plain `Feature`
(`MeshBody.baseOrFormFeature` is None), so the script finds it by name. The arms come from
[`next-pass/placed_for_fusion.py`](next-pass/placed_for_fusion.py), which moves the printed STLs
themselves with `place_on_band`'s transform and then −`BAND_Z`. Run it with `petg_dry`, the default.
Its `--check-doc` mode placed the `_pla` set within 0.005 mm of the document's old arms. Two agents
checked the output independently: within 5e-6 mm of a fresh B-rep rebuild, mirrors right, sewing holes
present.

Note for scripting it: `doc.save()` raises `3 : failed to find product` from a
Fusion script even though the save goes through. Check `isModified` rather
than trusting the exception, or save through the MCP's document operation.

Everything now sits in **band frame**: z = 0 on the band's centreline, not the
head frame's z = 48. That was the bug behind "the electrodes are in the wrong
place" — the v4 band solid was in band frame while the v3 arms carried an
occurrence translation of z = +48, so they floated 48 mm above it.

| | |
|---|---|
| `band_v4_long` | the native solid, 18.594 cm³, the one real v4 model. **Its elastic anchors are still centred** (`END_BOSS_Z` not ported; see the top section) |
| `band_v4_short` | mesh from `band_v3_short.stl`, hidden; anchors as printed (2026-12-01) |
| the seven arms | **the `_petg_dry` set, with sewing holes**, placed on the band at their stations; `pod_bias` is `pod_bias_petg`, no boss. What the PETG plate prints. Names carry no suffix (2026-12-01; the `_pla` set before) |
| five wood covers | keystone (hidden), plate1 L/R, plate2 L/R: **shape A** (2026-12-01), 2 mm taller (`WOOD_ARC_LIFT`), in **v10** (saved 2026-12-02); v9 holds A as first built. **Engraved files exist** (`stl/engraved/`, 2026-12-02), **re-imported and saved in v11** (2026-12-02, with `assembly_v4`; master v12 links it) |
| `wood_plate1_short_R/L` | shape A, hidden with the short band (added 2026-12-01); taller, in v10, as above. **Engraved files exist** (`stl/engraved/`, 2026-12-02), **re-imported and saved in v11** (2026-12-02, with `assembly_v4`; master v12 links it) |
| `assembly_v4` | hidden display mesh, band frame: the v4 long band (re-tessellated to 52.6k triangles), its covers and the `_petg_dry` arms, 323.6k triangles with the taller covers (in v10, saved 2026-12-02; v9 has the 323.5k one). It used to be `assembly_preview.stl`, which has the v1 band. **The file was rebuilt with the engraved covers** (768k triangles, 2026-12-02), not yet imported |
| `cable_clip` | current |
| `pad_cap_v4` | the 4.3 mm cap, hidden (2026-12-01); no `pad_cap_centre` |
| `end_fitting_L/R`, `test_fit` | **still v3-era parametric solids** — not refreshed |

Deleted as superseded: the v1 band, both v3 bands, the v4 long *mesh* (the
solid replaces it) and both yoke brackets, which have no job on a v4 band.
The seven v3 parametric arm solids went with them.

The placed arms were first exported by a throwaway script. Since 2026-12-01,
`docs/next-pass/placed_for_fusion.py` writes them into `stl/placed_for_fusion/`, with
`assembly_v4.stl`. `headband.py` still writes no placed STLs. Since 2026-12-02 that script and
`fusion_reimport.py` take the wood covers from `stl/engraved/`, and neither checks them against the
current blanks. So after `headband.py` changes a cover, run `../../engravings/band_stars.py`,
`../../engravings/band_stars_strokes.py` and `../../engravings/band_stars_cad.py` first, then
`placed_for_fusion.py`, then `fusion_reimport.py` (the run order at the top). Skip them and both scripts
use stale engraved covers without saying so.

**The arms are shown as printed, before the bend-to-fit step.** They splay off
the face, exactly as `assembly_preview` always has — `place_on_band`'s
docstring says so. The stations are right; the pose is not the worn pose, and
nothing in the model applies `bend_hint`.

## `print/` — what is current

Sliced 2026-11-25 from the then-current STLs, and updated 2026-12-01:

| plate | |
|---|---|
| `v4_arms_dry_petg_a1` | **the arms Kai prints (in PETG)**: the six `_petg_dry` arms, `pod_bias_petg` and 2 clips, with sewing holes (Ø2.0 drawn since 2026-12-10). 1 h 22 m 15 s, 18.52 g, PETG 245 / 70 °C, Textured PEI, no brim (since 2026-12-06). Re-sliced 2026-12-10; print `v4_arms_dry_petg_a1_bbs.gcode.3mf`. **Never printed.** Goes with `v4_band_long_pla_a1` for the band. |
| `v4_arms_dry_pla_a1` + `v4_band_long_pla_a1` | **the PLA build for dry electrodes**, as two plates since 2026-12-01: the six `_petg` arms in PLA, `pod_bias_pla` and 2 clips (1 h 22 m with the sewing holes, re-sliced 2026-12-01), then the long band alone with 4 fan-off layers (58 m). Textured PEI at 65 °C, 12 mm brim, no supports. **Never printed.** The one-plate `v4_long_full_dry_pla_a1` is retired (brim cut by the bed edge). |
| `v4_long_full_pla_a1` | retired 2026-12-01 to `superseded/` (floating band, and the wet springs). |
| `pad_cap_pla_a1` | stale: sliced from the 3.0 mm pad cap, which is now 4.3 mm and countersunk. |
| `band_v3_short_pla_a1` + `arms_clips_pla_a1` | the short-band route, two plates. `band_v3_short_pla_a1` re-sliced 2026-12-01 (anchor fix, `pla_band`), 42 m 46 s. `arms_clips_pla_a1` is the older arm set: check it before printing it. |
| `clips_x8_pla_a1`, `rim_x2_pla_a1`, `snap_fit_pla_a1` | singles and small sets. |

**Stale, sliced 20–21 Nov from pre-v4 STLs — do not print:**
`band_pla_a1` (a v1 band), `yoke_x2_pla_a1`, and every PETG plate
(`v3_petg_a1`, `band_v3_long_petg_a1`, `band_v3_short_petg_a1`,
`v3_long_kit_petg_a1`, `v3_short_kit_petg_a1`, `v3_long_full_petg_a1`).
Re-slicing the PETG set was offered and declined on 2026-11-25 — it was not
forgotten, it was left. Retired plates sit in `print/superseded/` under
`<name>.<REASON>.3mf`.

The printer has been **offline every time it has been checked**, including
2026-11-25 (`get_printer_status` → `connected: false`, no AMS trays). Nothing
has ever been sent to it from here.

## Open

Roughly in the order things block each other.

1. **TP9/TP10 dry contact has never been tested**, and it decides short band
   or long — which is why the short-band plates are kept current even though
   the long band is the default.
2. **The springs were forked on 2026-11-25** — 17 mm wide, split into two
   rails, same force, same length, same contact points, and the rails
   converge into the land rather than stepping into it. **Never printed.**
   See the README, "The springs are forked". The honest stiffness summary
   is there too: bending identical, in-plane 6–20× better, twist only
   1.09–1.31× better, and the material stress unchanged because stress does
   not depend on width.
3. **The silicone ledge was asked for and never built.** What exists is the
   intermittent locating lips, 0.6 mm proud, 6 mm on and 4 mm off, which cost
   4 % hoop stiffness; making them a continuous ledge to glue against costs
   7 %. The question of which was put and never answered.
4. **The kitchen-scale force reading has never been taken**, and now gates
   `pod_bias`'s 1.25 N as well as the arm material suffix.
5. **Is 1.47× v3 too much band?** It is also 1.11× v1, and all of it comes
   from the silicone strip. One print answers it and `BAND_T` 4.0 → 3.6 is
   the single dial.
6. **The wooden covers exist only as STLs.** No stock chosen, no process
   decided, nothing machined. They are curved, so they are not a plug-cutter
   job the way the pad caps are. Make a test pad cap first (how the
   countersink behaves in the chosen hardwood, the first Z1 job), then one
   test cover.
7. **The crown lug is cut** — `CROWN_LUG = False`, decided "for now". The lug
   geometry and `y_connector` are all still in the code behind that flag, so
   it is one line to put back.
8. **Should `end_fitting` go back to PETG?** It is permanently in tension and
   it is the part that broke. Raised, never decided — and it matters less now
   that the band carries its own elastic anchor and the fitting is optional.
9. **The README's stiffness table is internally inconsistent**: the plate row
   discounts the arris round-overs, the arch row does not. The ratios are
   right to about a percent; the absolute numbers are not comparable.
10. **Vestigial constants** in `headband.py`: `STRAIN_D` and `STRAIN_BACK`
   still feed `spring_plan`'s third return value, which both callers now
   unpack and discard; `CLAMP_SLOT` survives only in a comment. Since
   2026-11-27, `WOOD_FLANGE_MIN` too: it is defined and exported and nothing
   reads it.

From the covers work of 2026-11-27 and 28:

11. **The electrode lead's diameter is not measured.** `WIRE_LEAD_D` 1.5 and
    `WIRE_LEADS` 3 are guesses, and the groove (1.8 deep, 4.8 tall) comes from
    them. Measure a lead and set the constants.
12. **`plate1`'s countersunk heads stand 0.29 to 0.40 mm proud** (0.27 to 0.41
    on `plate1_short`), because its bolts lean 6° to 7°. A wider countersink on
    `plate1` only, about 7.2 by estimate, or wedged stock per hole would fix
    it. Neither is built or checked. Kai's call. **Since 2026-12-09 it is worse:** plate1 is longer for the
    under-eye station, its bolts lean 10° to 12° at θ 48 and θ 74, and those heads stand 0.63 to 0.79 mm
    proud (θ 62 sits 0.16 under). [under-eye-arms.md, "A third set"](under-eye-arms.md).
13. **The last cover's end face sits on the elastic anchor's face with zero
    clearance**, on both bands. The booleans show 0.005 to 0.019 mm³. It was
    so before 2026-11-27. A slip gap of about 0.3 mm off `anchor_lo` in
    `wood_covers` would do. Not built.
14. **The groove is cut with T15** (2.0 × 12), not T16, which is too short.
    The kerf's cord and the fabric were not chosen or tested, and the wood
    behind the kerf is as thin as 1.45 mm on `plate1`.
15. **Not checked:** the arm against the band itself or against the next cover
    when it turns, and a real lead's path through the notch and the fork.
    `wood_plate1_short_R/L` and `pad_cap_centre` were checked only by the
    scripts in `docs/next-pass/`, not in Fusion. `wood_plate1_short_R/L` are
    in the Fusion document since 2026-12-01 (hidden), but their fit was not
    checked there; `pad_cap_centre` is not in it.
16. **The ear dock is not ready to print.** Its own README lists four defects.
17. **The centre pod without a cover or a cap** has no bolt length worked out.
    With a cover or `pad_cap_centre` it takes the M3 × 12.

## Traps

Each of these has cost a debugging round already.

- **`~/Documents` is iCloud-synced.** Evicted files make Python hang with no
  error. Keep venvs and build output outside it.
- **BambuStudio's headless CLI segfaults on every slice.** Use OrcaSlicer.
- **OrcaSlicer's CLI does not resolve `inherits`.** A stock profile silently
  falls back to compiled-in defaults, including
  `filament_max_volumetric_speed` 2 instead of 21 — a flow cap that made
  plates run 3× too long and looked like a model problem. The flattened
  profiles in `print/profiles/` are the fix; never pass a stock one.
- **OrcaSlicer's CLI arranges unreliably above about nine models.** It fails
  with nothing but `Project export ... failed` and exit 253/254, and *the
  same arguments succeed on a later attempt* — the long plate failed five
  times running having worked minutes earlier, then worked again. This nearly
  produced the wrong conclusion that the plate did not fit. `slice.sh` now
  retries five times and says when it needed more than one.
- **An Orca 3MF will not open in BambuStudio** unless `bridge_line_width` is
  the exact string `"0"` and the two infill line widths are mm rather than
  `"100%"`. The flattened profiles handle it; check it after any profile
  change.
- **Fusion's join-on-create does not merge.** A sweep or extrude set to
  `JoinFeatureOperation` with `participantBodies` leaves every tool standing
  as its own body — the first run of the v4 builder produced 39 bodies and no
  band. Use `combineFeatures`; `join_into()` wraps it.
- **`meshBodies.add` leaves its own base feature reporting
  `RolledBackFeatureHealthState`** with the marker already at the end. The
  body is fine. Set `markerPosition = count - 1`, then `moveToEnd()`.
- **A coincident planar face is what the solid kernel refuses**, an overlap is
  not. The lug, the elastic anchors and the wooden covers are all 0.4 mm
  thinner than the band for exactly this reason, and the arches are *cut*
  from a blank rather than joined.
- **Never open a KiCad GUI window to test**, agents included — a separate
  rule from the same project, but it bites here too when a session wanders
  into `hardware/electronics/`.

## Where the rationale lives

`../README.md`, by section:

| | |
|---|---|
| the stack, the bolt, why the nut is skin-side | *v4 — one row of holes, and the pivot* |
| why the inside looks like two slots | *Why the inside reads as two slots* |
| what adjusts, and what changes the force | *Three ways to aim an arm* |
| the silicone strip, lips, and the nut lane | *The silicone strip, and why the nut lane is a channel* |
| the elastic anchor, and the cut lug | *The elastic anchor moves into the band* |
| the wire hole, and where it actually is | *The arms* — the 2.0 mm hole paragraph |
| the wooden covers, pad caps, fixed centre pod, short-band cover, bolt lengths | *Dressing the band* → *The covers, as built* → *What changed on 2026-11-27 and 28* |
| the numbers and checks behind those | [`next-pass.md`](next-pass.md): *Built 2026-11-27*, *Fixed centre mount (pod_bias)*, *Fixes, 2026-11-28* |
| stiffness, and the one dial | *What the band costs in stiffness* |
| the Fusion port and its verification | *v4 in Fusion, as native solids* |
| slicing, profiles, brim, plates | *Printing (Bambu A1, 0.4 mm nozzle)* |
