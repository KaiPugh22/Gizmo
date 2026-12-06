# Seventh pass: paused 2026-11-28, built 2026-11-29

## Built 2026-11-29

**The pass was built in Fusion on 2026-11-29.** The record of what went in, with the numbers each stage logged, is [`BUILT.md`](BUILT.md). Start there.

- **The master is not saved.** It holds the fifth, sixth and seventh passes, unsaved, on top of version 7. The linked documents are unchanged: eye v63, pendant v2, headband v8.
- **The rest of this file is the pause note** of 2026-11-28, kept as the history of how the pass stood and why. Where the build changed a statement, it is marked "Built". The status table and the two lists at the foot are brought up to date.
- **The headband's own Fusion document is the one big piece not done.** Its covers and pods exist only in `headband.py` and `headband/stl/`.
- **The reports from the last run are not in this folder as files.** `../../tools/pass7_reports.py` copied the reports of the first three runs only. The last run was the Fusion build and its checks. Its gist, from `BUILT.md`:
  - The build went stage by stage, one arm and one stone per call. The pentacles arm takes longer than the MCP call's time-out. The call reports a time-out and the stage still finishes, so the log is the truth.
  - `check` of every rebuilt part against all 61 or 62 solids found no interference. One clash had been found and fixed on the way: the gray stone's reference body came out straight and cut 5.47 mm³ into its own prongs. It is now stepped.
  - `meshcheck` found 4032 vertices of the linked `pod_bias` inside the new saddle. That is expected, because the headband's document is still version 8.
  - The relief repair (four reliefs moved, a finer check and a fin rule added) was **not checked by a second agent**.
  - The offline tools were run on the as-built front on 2026-11-29, after `BUILT.md` was first written. The result is in its "As-built check" section. Screws, read from the axis: all six pass. Read past the hole's edge: only the shoulders pass (front solid 3.73 and 3.72 at the top corners, 5.74 at the shoulders, 3.18 at the rim). With the 1/8 in cutter alone, the only leftover wood inside a clearance is 0.35 and 0.36 mm at the upper lid's trough at the brow end, 0.04 mm³ in all. The corn bit leaves nothing. The 0.02 mm fine pass could not run on a built front, so those figures still come from the model.

## What Kai asked

Kai, 2026-11-27: "continue with master", then "remember to impliment the things i said in my big paragraph", then "Bold (A)" for the engravings, then "finish what your working on then pause so i can continue later". On 2026-11-29: "continue + apply to fusion".

Until 2026-11-29 this pass was all offline: nothing from it had been built in Fusion. That is no longer true. See above.

The big paragraph is [`../kai-dictated-2026-11-26.md`](../kai-dictated-2026-11-26.md), word for word. Two of its lines had been misread:

- **"The pivot where the eye sits ... completely printed rather than half printed, half machined."** He meant the pivot bores, which straddle the joint between the machined front and the printed cover. **Built 2026-11-29** as `eye_pivot_block (PROPOSAL)` and two pockets in the front. See the table.
- **"That electrode's probably fixed ... so you can probably lower some height."** An instruction to drop the centre electrode's pivot hardware and bring the eye back. It had been filed as a question. **Built 2026-11-29:** the eye is 3.3 mm further back (`Eye.yf0` 108.0, was 111.3).

[`headband_before_pass7.py`](headband_before_pass7.py) is `headband.py` as it was before this pass touched it, for comparing. [`fusion_master_before_pass7.py`](fusion_master_before_pass7.py) is the builder as it was before the build.

The work was done by agents on opus and sonnet in four runs: three offline runs, then the build. The reports of the first three are in this folder, copied as returned. A "verify" report is an independent agent's attempt to prove the work wrong. A "repair" is one agent fixing what a verify found. **No repair was checked by a second agent**, the front reliefs' included (`BUILT.md` says so). The eye-pivot corner fix passed its own check (see the table).

## Where each piece stands

**As of 2026-11-29, after the build.** Nothing is running. "In the model" means in the master document in Fusion, unsaved. The 2026-11-28 version of this table said that nothing was built, and that the front reliefs' check had been stopped unfinished. Both are out of date.

| piece | stands | in the model? | what it made | reports (prefix) |
|---|---|---|---|---|
| Traced stone seats | **done, checked, holds; built** | **yes.** The cup is the printed carriage, from `stone_seats.json`: wall and 1.0 collar, seat, four prongs, spigot, light tube and pilots. Cradles 2.354 (green), 2.109 (yellow), 2.178 (pink), 1.961 cm³ (gray), each one lump. "Purple" is taken as the pink stone, by elimination, and Kai has not confirmed it | `stone_seats.json`, `software/utilities/stone_seats.py`, [`../stone-seats.md`](../stone-seats.md) | `studies--*stone-seats` |
| Bold engravings as outlines: four arms, two hub covers | **done, checked, holds; built** | **yes.** Arms cut 0.45 deep on the front face: swords 7 outlines (2 islands), cups 10 (5), wands 18 (9), pentacles 47 (27). Islands are not cut. Hub covers: the crescent and star, 0.40 deep, 19.2 mm³ each, cut after the chamfer | `engravings/design_A.json`, `engravings/vectors.py`, the sheets redrawn | `engravings--*` |
| Headband covers and pad caps (thicker, countersunk, open under the arm, tuck rebate, lead groove, fabric kerf) | **built in `headband.py`**; the check found 2 majors and 4 minors; all repaired | **no.** The headband's Fusion document is version 8 and has the old covers | `headband/docs/next-pass.md`, "Built 2026-11-27" and "Fixes, 2026-11-28"; new parts `wood_plate1_short_R/L`, `pad_cap_centre` | `dictated-list--build-covers`, `--verify-headband`, `--repair-headband` |
| Fixed centre mount, headband half | **built in `headband.py`**, covered by the same check and repair | **no**, same reason. The linked `pod_bias` still has its 1.0 mm boss | `CENTRE_FIXED`, `CENTRE_PAD_T`, `CENTRE_NOTCH_W`; [`../eye-back.md`](../eye-back.md) | `dictated-list--design-eye-back`, `--build-centre-mount` |
| Fixed centre mount, master half (the eye back 3.3 mm) | **built 2026-11-29** | **yes.** `Eye.yf0` 108.0. Saddle 19.948 cm³, one lump. pod_bias's notch 17.4 wide, flat on the pad, closed at the top, with a 3 × 1 groove for its lead. No centre bolt. Two M3 × 8 countersunk band bolts, head top 4.0 off the band. Back plate 3.574 cm³ | the edits, in `--build-centre-mount`, "For the main session"; its B7 is corrected in [`../eye-back.md`](../eye-back.md) | same |
| Printed plate with the dry springs | **sliced**: 2 h 24 min, 57.1 g, textured PEI at 65 °C, not sent to the printer | not a Fusion piece | `headband/print/v4_long_full_dry_pla_a1.3mf` | `dictated-list--slice-dry-springs` |
| Eye pivot bores wholly printed | the check found **1 major**: the pocket's inside corners would foul the block. **Fixed by rounding the block's two inboard corners R1.5, and the fix passed its check** | **yes, as a proposal.** `eye_pivot_block (PROPOSAL)`, 131.7 mm³ as designed, 121.6 new to the cover. Two pockets cut in the front, 179.6 mm³ | `eye_pivot.json`, `software/utilities/eye_pivot.py`, [`../eye-pivot.md`](../eye-pivot.md) | `dictated-list--*eye-pivot` |
| Ear electrode dock | built; the check found **4 majors**, not fixed | **no** | `hardware/cad/ear_dock/` | `dictated-list--*ear-dock` |
| Corner reliefs, the opening's edge, the screw check | **checked after the study.** The check found two defects, both repaired: a 0.28 mm approach to the upper-lid servo that the 0.05 grid missed, and a graze that left a thin fin. The repair (four reliefs moved, a finer check, a fin rule) was not checked by a second agent | **yes.** 16 reliefs in the back cavities, 136.4 mm³. The opening offset 0.70 outward, 107.6 mm³. Front 60.082 cm³, 43.3 g, one body, one lump, 104.3 × 85.1 × 19.5 | `front_relief.json`, `software/utilities/front_relief.py`, `software/utilities/screw_map.py`, `software/utilities/shell_columns.py`, [`../front-relief.md`](../front-relief.md) | `studies--study-front-relief` |
| The star's rim | **built** | **yes.** The star is 1.5 mm higher (`STAR_X0` 25.5 in `software/utilities/crest_layout.py`), so the plate's rim under it is 2.0, not 0.5. The moons follow. The plate is 85.1 across, was 84.1 | `crest_layout.json` | |
| The six screw holes | **built as a pick** | **yes.** Ø3.2, was Ø2.9 (`FRONT_SCREW_CLR_R` 1.6), so the 1/8 in cutter drills them from one side | | |
| Milling plan for the wooden front | done; the check found 4 majors and 5 minors; all repaired. **No CAM yet** | the front it plans is now built | [`../front-milling.md`](../front-milling.md), `software/utilities/front_depths.py`, two depth pictures | `studies--*front-milling` |
| Eye and pendant link versions | done, a report only, not checked by a second agent. Not taken: the master is still on eye v63 and pendant v2 | | | `studies--study-links` |
| The as-built front, checked by the offline tools | **run 2026-11-29; results in `BUILT.md`, "As-built check".** Open: the 0.02 mm fine pass could not run on the built mesh, so it needs a `front_relief.py` change or a run on the model | | `ref/eye_front_built.mesh.json` is the mesh checked | |
| Bold engravings on the cover plates | **not started**: the covers had to be rebuilt first, and are rebuilt in `headband.py` now. `engravings/depthmaps.py` still draws the old plates | | | |

## What the agents found that changes earlier docs

- **The master's bolts are 1.8 mm too long.** Three agents found this independently, and it checks out in `headband.py`: the nut lane is cut into the band's own 4.0 mm (`dout=-(BAND_T - NUT_T)`). The master's README and the `SADDLE_ROOF` comment add the nut on top. So the M3 × 14 centre bolt would stand 1.7 mm proud on the forehead and the M3 × 10 band bolts 2.0. The band bolts should be M3 × 8. The same slip was in `next-pass.md` 3a, so the covers take an M3 × 12, not × 14. **Built 2026-11-29:** two M3 × 8 countersunk band bolts and no centre bolt. The master's README now has the corrected arithmetic (4 + 4 = 8 for a band bolt, 4.3 + 4 + 4 = 12.3 for the covers, no centre bolt), and so do the headband docs and `eye-back.md`.
- **Removing the centre boss saves 1.0 mm, not 4.** The boss stands 1.0 above the 3.0 pad. The eye still comes back 3.3 mm in the recommended build, because the saddle's roof can then come down from 4.3 to 2.0. The gap behind the board hatch drops from about 11 to about 8 mm. **Built 2026-11-29.** The 8 mm is a calculation (7.94 in [`../eye-back.md`](../eye-back.md)). It was not measured in Fusion.
- **Lowering the eye does not bring it back,** and leaning it back 3° gains 0.4 mm for 2 mm of gap. So `EYE_Z0` 8 and `EYE_TILT` 0 stay.
- **The "servo corners" of the wooden front are mostly thin slots.** Each lid and pitch servo has a 0.95 mm plate in a slot about 1.6 mm wide at its waists. A 1/8 in cutter cannot enter. Sixteen reliefs let the 1/8 in cutter alone clear every servo. **Built 2026-11-29:** 136.4 mm³ cut.
- **The pivot troughs cannot be cut with a flat cutter at all.** They are horizontal half-rounds. The eye-pivot design takes the wood's half of the stub journal away, which removes the worst of them. The two lid troughs are left for the T14 ball. Finished with T14 they leave about 0.23 mm to the upper lid and 0.30 to the lower, where 0.4 was asked of moving parts. This is still open (see "For Kai").
- **The eye's opening:** offsetting it 0.70 mm outward leaves an edge of at least 1.23 mm. The band of gap seen round the lids widens from a median 1.1 to 1.7 mm. **Built 2026-11-29** as a pick (`OPENING_RELIEF` True).
- **The six screws:** all pass on the wooden front's own mesh, but the two top corners only once the cover loses v63's old pilots. The rim counterbores sit 1.07 mm from the ring's outside. Read strictly, as "2.25 past the hole's edge" with Ø3.2 holes, only the shoulders pass (see "For Kai").
- **The six screw holes could not be cut from one side as drawn:** the two long pairs are 16.0 and 13.8 mm of Ø2.9, and no cutter under 2.9 has more than 12 mm of flute. **Built 2026-11-29** as Ø3.2, which the 1/8 in cutter drills from one side.
- **The plate's rim under the star was 0.49 and 0.65 mm of short-grain oak**, 2.5 mm tall. **Built 2026-11-29:** the star is 1.5 mm higher and the rim is 2.0.
- **The oak:** the one 89.9 × 20.2 block is the pendant's. The front needs a second length of at least 120 mm, and there is only 0.5 to 0.8 mm to face off. Still open.
- **Eye v64 and pendant v3 are re-saves** of v63 and v2. Their solids are byte for byte the same in Fusion's local cache. Taking them should change nothing; `framemesh` after *Get Latest* is the cheap proof. Not taken.
- **The headband's short band needs its own plate1 cover.** With the top flange now continuous, the long band's cover runs into the short band's elastic anchor. `wood_plate1_short_R/L` are exported for it. They are checked only in `cover_check.py`, not in Fusion.

## To pick this up

In this order. Each Fusion step is one stage per call, as always. What the earlier version of this list asked for and is now done is named after the list.

1. **Save the master, if Kai says so.** It has three passes unsaved. If it is closed without saving, rebuild from version 7 in the order in [`BUILT.md`](BUILT.md), "Rebuild, from version 7".
2. **The headband's own Fusion document.** `EEG Headband v1` is still version 8, with the old covers and the pivoting centre pod. Its covers and pods are staged meshes, so they are re-imported from `headband/stl/`. The reports name these: `pad_cap_v4` from `pad_cap.stl`, `wood_keystone`, `wood_plate1_R`, `wood_plate2_R`, and the three `pod_bias` files. Optional: `pad_cap_centre` and `wood_plate1_short_R`. Which of them the document carries is listed in `fusion_headband.py`. The master only sees the new headband once that document is **saved as a new version, which needs Kai's word**, and the master has taken *Get Latest*. Then re-run `meshcheck`. The 4032 vertices should go to 0.
3. **The as-built front was checked on 2026-11-29** (see `BUILT.md`). What is left is the 0.02 mm fine pass, which could not run on a built front. Never run `software/utilities/front_relief.py` or `software/utilities/eye_pivot.py` in place on a built front. Each rewrites its own JSON, and on a front that already has its reliefs it would write an empty design. Today `ref/eye_front_one_piece.mesh.json` is still the sixth pass's front. The next rebuild replaces it.
4. **Ear dock.** The lower front finger hits the mastoid arm when it turns. The lower lip reaches the scalp. The hold depends on where the clip's hinge is, which nobody has measured. The lip bends across the layer lines at a square corner. It needs a redesign and one measurement from Kai.
5. **Then:**
   - the cover plates' bold engraving on the rebuilt covers (`engravings/depthmaps.py` still draws the old ones);
   - CAM for the front, from [`../front-milling.md`](../front-milling.md);
   - `fusion_headband.py` for the new parts (`pad_cap_centre`, `wood_plate1_short_R/L`);
   - the docs still unchecked: `fusion_headband.py`, `request-to-eye-session.md`, and the master README's "the ring the eye pivots in is wood" notes if they are still stale. The master README's bolt arithmetic and the headband's `handoff.md` and README have been updated.

Done since the pause, and so no longer to do: the check of the front reliefs, the eye-pivot corners, the star's rim, and the master build (stones, front, arms, hub covers, eye back). [`fusion_drafts.py`](fusion_drafts.py) in this folder is the draft of the Fusion side that was never run. The built code is in `fusion_master.py`. Keep the draft as history only.

## For Kai

Still waiting on your word:

- **Save the master?** It has three passes unsaved: the fifth, sixth and seventh.
- **Save the headband's Fusion document as a new version?** It needs the new covers, pad caps and fixed centre pod put in first. Until then the master's `meshcheck` finds the saddle inside the old pod.
- **Is about 8 mm behind the board hatch enough** for the electrode loom, and the crown strap if it comes back? The 8 mm is a calculation, not a Fusion measurement. If not, the fallback is M3 × 8 cap heads with a 3.0 roof (`Eye.yf0` 109.0, about 8.9 mm behind the hatch).
- **Where is the ear clip's hinge, and how far do its jaws open?** The dock cannot be finished without it.
- **Is "purple" the pink stone?** The seats were built on that reading. It can only be, by elimination.
- **The eye's brow tip** end face shows printed cover up to 4.2 mm tall under 1.85 mm of oak now that the pivot block is in, and the stub is held toward the face only by its M3. Is that all right? The block is a proposal.
- **The eye's opening 0.7 mm bigger all round.** It is built as a pick, so the wooden edge is 1.2 mm and not a knife. `OPENING_RELIEF` False undoes it. Is it what you want?
- **The six screws, read strictly.** Read as "solid 2.25 from the axis", all six pass once the cover loses v63's old pilots. Read as "2.25 past the hole's edge" with Ø3.2 holes, only the shoulders pass: the top corners have 3.73 of 3.85, the rim 3.18. Which reading do you mean?
- **The lid troughs at the brow end** cannot be cut with a flat cutter. Finished with the T14 ball they leave about 0.23 mm to the upper lid and 0.30 to the lower, where 0.4 was asked of moving parts. Moving their end walls is the eye project's call.
- **A second length of the 89.9 × 20.2 oak,** at least 120 mm, for the front. And is there a second side clamp?
- **The lead's diameter,** for the wire groove. It is built for three 1.5 mm leads, and 1.5 is a guess.
- **Bolt length.** The covers and pad caps take an M3 × 12, not the M3 × 14 first asked for. An M3 × 14 would stand 1.9 mm proud on the forehead. Please confirm.
- **plate1's countersunk heads** stand 0.3 to 0.4 mm proud because its bolts lean. A wider countersink there, or leave it?
- **The dry-spring plate** mixes six `_petg` arms with `pod_bias_pla`, as the analysis recommended. That mix was marked as your call.

Settled by the build, and only listed so you can overrule them: the star 1.5 mm higher, the Ø3.2 screw holes, and the opening offset. Each is one line to undo (`BUILT.md`, "Settings that are picks").
