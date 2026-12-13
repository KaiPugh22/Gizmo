# Master assembly — state of play

Written 2026-11-25, the day it was first built; brought up to date 2026-11-29,
after the seventh pass was built. [../README.md](../README.md) is the
reasoning; this is only what is true now, what is waiting on a decision, and
what already cost a round. Where this and the script disagree, the script wins.

## Pick up here

**Wings re-imported with the full-depth block and the Ø10.6 pinion hub (2026-12-13), saved as master v27.** Kai: "update master
with new caps", read as the wing spread servo's oak block (he called it "the back caps of the wing spread servo"), which
went full depth today, and the swing pinion's bigger hub. Both came in through `stage('wings', 0..3)` from the 08:05 wing
STEPs (`../wings/docs/handoff.md`, top). In all four wings the block is 19 173.6 mm³ (was 11 047), the 25T pinion
2148.5, `cap` 5627.4, `cap_servo` 11 741.9. `check` 0 interfering pairs (31 of this script's solids against 291),
`meshcheck` 0. Timeline still 630. The document was already marked modified at v26 before these calls (the timeline
was unchanged, so probably a look or visibility). **Saved as v27** (Kai: "Save it"); read back: v27 latest, not modified, timeline 630, headband link v14, eye link v63.

**Bolted yaw rod in, saved in v26 (2026-12-12).** Kai: "a version of ... the long link, which makes it look across ... that
uses bolts instead of snap pins". `stage('yawrod')` imported `eye_links/yaw_rod_bolted.step` as `eye_yaw_rod_bolted
(PLA + M2)` (the rod, M2 × 8 and M2 × 6, two washers, two nuts) and hid v63's `Yaw link` through a proxy. Interference
of its seven bodies against all 170 visible solids: only each screw in its own nut. Run with the headband document
active, so the script activated the master for the call and gave the headband its focus back. Design, sweep and
assembly: `yaw-rod-bolted.md`; print: `../../print/yaw_rod_1212`. Saved as master **v26** at 02:03 (Kai: "Save it now", via the headband session), the final geometry (rod 340.78 mm³).

**The master is v26 (saved 2026-12-12, 02:03; Kai: "Save it now"), linking headband v14.** It holds the link move
below and `eye_yaw_rod_bolted (PLA + M2)` from the yaw-rod session's `stage('yawrod')` (35 root occurrences, timeline
630, healthy). Read back after the save: headband latest still 14, the eye still linked at v63 (latest 66), so the
save made no new version of either linked document.

**Headband link moved to v14 (2026-12-12, 01:10).** Kai: "Okay, can we drop them and go back to
using the old band that's smaller?" and then, to "update and save the headband document": "Yes, update it". The
under-eye arms are retired and the band has its shorter front plate again (`../headband/docs/under-eye-arms.md`,
"Retired, 2026-12-12").
- **`EEG Headband v1` v14** (saved 01:08): the band as printed (a display mesh, anchors where they print; the native
  solid hidden), the shorter engraved plate1 covers, the seven arms with Ø2.0 sewing holes, `arm_infraorbital_R/L`
  hidden. `../headband/docs/handoff.md`, top.
- **The link:** v13 -> v12 at 01:00 (`DocumentReference.version = 12`, while the headband document was still to be left
  alone), then v12 -> **v14** at 01:10, on that reference only. The eye stays on v63. Get Latest on the headband is
  safe again: v14 is the latest.
- **After the move:** every headband part's look is as it was; the only visibility change against v13 is the hidden
  under-eye pair. Timeline 630, healthy. `check` 0 interfering pairs among 291 solids (31 of this script's),
  `meshcheck` 0, with the band mesh now among the meshes it tests. The CAM product has one setup with no operations.
- **Saved in v26** (above). Before the save the link change sat on top of other unsaved work (the yaw-rod session ran
  `stage('yawrod')` at 01:04 while this was going on; its calls and these interleaved, and one of mine stopped on its
  own assert when Fusion switched tabs, changing nothing).
- **Don't run `looks`** for this: it turns every root part's light bulb on.
- The ear caps (`ear_cap_L/R`) are still in the document: not needed since 2026-12-11, not removed.
- The headband tab opened for the re-import is closed again. A modified in-memory copy of headband v13 from the
  stopped 2026-12-11 re-import is still listed; v14 has everything it had.
- This file as it was: `../superseded/handoff_before_under_eye_retired_2026-12-12.md`.

**Behind the wing design since 2026-12-11, 12:52 (not re-imported yet).** The wing session's "parallel to the eye"
redesign changed both base plates (R 59.4 x 38.9, L 60.0 x 59.9), and they are now stacks of 3 + 2 + 2 mm sheet
(`../wings/docs/handoff.md`). Every other cut wing part is unchanged (compared face by face). The whole-wing STEPs were
rewritten at 12:52, so `stage('wings', 0..3)`, then `check` and `meshcheck`, are owed. At 13:35 the master was open in
Fusion's **Manufacture** workspace (it now has a CAM product), so the re-import was held rather than change the design
under whoever is working there. Ask Kai before running it. `EEG Headband v1` and `Eye Mechanism Small` still show
unsaved changes in the session's document list; neither was touched.

**The master is v25 (2026-12-11, 09:22), holding all of this** (Kai's overnight list, `kai-dictated-2026-12-11.md`).
v24 (04:06) and v25 were saved from inside Fusion, not by this session; v25 was read back afterwards: 34 root
occurrences, the four strap components and all four wing imports with 57 bodies each, unmodified. Kai then said
"Save the master" (09:46); nothing had changed since v25, so no new version was made.
- **Straps, new stage `stage('straps', 0..3)`** (one file per call): `strap_cross (2.0)` (the v2 cross, STEP),
  `strap_eye_2 (fishing eye)`, `strap_overhead (reference)` and `strap_round (reference)` (meshes), all written in
  master frame by `../straps/place_v2.py` into `../straps/placed/`, so each goes in at identity. The cross sits at the
  back of the head, origin (0, -102.33, 5.75), leaning 8 deg forward; the overhead ribbon runs to the fishing eye on
  the oak cup. Reasons and what Kai must measure: `../straps/README.md`.
- **Wings re-imported** (`stage('wings', 0..3)`) after the wing session's overnight redraw: smoother hanger-to-plate
  outline, 5 mm 6061 front caps, cut leaf and clamp (`../wings/docs/handoff.md`). Each of these STEPs is about 22 MB
  and takes Fusion about 6 minutes, so the MCP call times out: wait and read `/tmp/crown_master_build.log` for the
  stage's last line before sending the next one.
- **Checks after both:** `check` 0 interfering pairs among 285 solids (31 of this script's), `meshcheck` 0.
- **Saved:** see above (v25). The headband document is untouched since his "Stop" (below) and still has unsaved changes.
- Backup of the script before the strap stage: `superseded/fusion_master_before_straps_2026-12-11.py`.

**Saved as v23, 2026-12-11 (Kai: "Save the master"):** the clean-up below and the wings 8 mm outboard with the mount's
block-end trim (`../wings/docs/handoff.md`). Links unchanged: eye v63 (latest 66, left alone on purpose), headband v13.

**Clean-up, 2026-12-10 night, in v23** (Kai: "can you clean up the Fusion file in general? Please."). Read as:
remove what is broken or empty, show what is real, and name adopted parts for what they are. Nothing was designed or moved.
- **Deleted:** the root's empty `Sketch1`, and `Extrude26` in the eye front (a failed cut, "No target body", no bodies; the
  front's volume is unchanged at 65.815 cm3). The timeline has no unhealthy feature now (618 items).
- **Shown again:** the linked eye, `eye_shown (copies)`, the eye front, the oak back plate, the 2.0 back plate, `hub_cover_R`
  and the print-in-place gimbal's mesh were all switched off. Still hidden, on purpose: `head (reference)` and the two folded
  wing copies. The eye's replaced printed bodies stay hidden through proxies (19 of 30).
- **Renamed** (the script's constants changed with them; `RENAMED_2026_12_10` in `fusion_master.py` keeps the old names
  working in `drop()`, `FOLLOW_EYE` and `stage('backsplit', only=...)`):

  | was | is |
  | --- | --- |
  | `eye_front (PROPOSAL)` | `eye_front (oak)` |
  | `eye_back_wood (PROPOSAL)` | `eye_back_wood (oak)` |
  | `eye_back_cup (PROPOSAL)` | `eye_back_cup (oak)` |
  | `eye_pitch_seat (PROPOSAL)` | `eye_pitch_seat (PLA)` |
  | `eye_backplate_alu (PROPOSAL)` | `eye_backplate_alu (2.0)` |
  | `eye_gimbal_print (PROPOSAL)` | `eye_gimbal_print (PLA)` |
  | `eye_drive_alu (PROPOSAL)` | `eye_drive_alu (2.0)` |
  | `eye_click_pins (PROPOSAL)` | `eye_click_pins (PETG)` |

  Frozen data keeps the old names and still works: `ref/built_eye_back.mesh.json`, `nest/src/bodies.json`, and the older
  docs. `tools/eye_back_split.py` accepts either name for the front. The two drive parts joined `FOLLOW_EYE`, so `place`
  carries them with the eye like the other parts in its frame.
- **Checked after:** `stage('check')` 0 interfering pairs among 284 solids. The attribute `TarotCrown/cleanup_2026_12_10`
  lists all of it. Backups: `superseded/fusion_master_before_cleanup_2026-12-10.py`.
- **Not touched:** body names inside components (some still say "proposal"), the headband document's nine hidden extras
  (they sit in the linked `EEG Headband v1`), and any grouping of the root: stages find parts by name at the root.
- **Stopped by Kai (2026-12-11, 02:25):** the headband's arms have bigger sewing holes (`../headband/docs/next-pass.md`,
  "Built 2026-12-10"). They are re-imported into `EEG Headband v1`, **unsaved on its v13**, so this master (v23) still links
  the old arms. Kai said "Yes, save both" (2026-12-11, 02:24); the headband save was sent at 02:25:01, Fusion logged only "Workflow start: save", and seconds later he said "Stop. Just make changes to the master. You don't need to." Read as: leave the headband document alone and work in the master only. So nothing was saved or re-linked: `EEG Headband v1` is still v13 with the re-import unsaved in the open document, and the master (v23) links v13. Do not save the headband or move the link unless he asks again.
  If he does ask: save the headband (v14), move the link here with `getLatestVersion` on that reference alone, re-run
  `looks`, `check` and `meshcheck`, save the master. Never switch Fusion's tab away from the master while he is in it.

**2026-12-10, unsaved: the eye's drive is 2 mm aluminium.** `stage('eyelinks', 0)` brought in `eye_drive_alu (PROPOSAL)`:
both lid links with their M2x4 screws, both horn sockets and the yaw crank, the horns epoxied in, all from one STEP.
`stage('eyelinks', 1)` brought in `eye_click_pins (PROPOSAL)` (PETG, mesh) and hid v63's printed links, screws, sockets and
yaw crank through proxies of the linked eye. Both stages replace the first pass's components. Saving needs Kai's word.
Why, and the horn prep: `eye-links-alu.md`. CAM: `../../cnc/eye_links/`.

**2026-12-09: the arms are 2 mm** (Kai: "The plate that I'm using is 2 millimeters, not 4 millimeters"; "just change the arms
first, and so I can start machining them, and then you can change the rest of them after"). `ARM_T = 2.0`; `stage('arms')`
rebuilt all four in the open master, unsaved, and they were exported flat to `../../cnc/arms/step/` for the CAM
(`../../cnc/arms/README.md`). `DESIGN_FILE` was repointed at `graphics/engravings/design_A.json`, which had moved in the
restructure and broke the stage. The saddle's tab recess has been redone since (2026-12-09 evening, below). **Not yet updated for 2 mm:** the stone
cradles' spigot and LED height
(`stones`, and `tools/stone_cups_print.py`, which has its own `ARM_T = 4.0`), the print plates carrying those, and a
clash check. The oak hub covers are pinned to the arm they were cut round (`ARM_T_AS_CUT = 4.0`): a 2 mm arm has 2 mm
to spare under the hood, and the bolts and the saddle do the clamping.

**2026-12-09, unsaved on top of v16: the out-of-use parts are deleted** (Kai: "the master has a lot of old things in that aren't
really in use anymore. Like it's got the 3D printed shell in still. I think remove the A caps for now ... You can get rid of
the pendant bead"). Gone: `eye_back` (the printed PC shell), `eye_pivot_block`, `eye_backplate` (arc-seated PLA), both
`eye_cover_pilots` marker sets, `ear_cap_L/R`, and the `BC-EYE Pendant` link (its printed shell and bead; the milled front
and its back plate stay). Every one is rebuilt by its stage (`backplate`, `pivot`, `backcover`, `ears`, `links`) if
wanted. The attribute `TarotCrown/removed_2026_12_09` lists them. `check` now shows only the wing's mount pad against
`hub_cover_R` (3.53 mm³, with the wing session). v63's board hatch and board were already hidden through proxies when
this was done; it wasn't this session that hid them. The headband document still carries its own hidden extras
(`cable_clip`, `test_fit`, `end_fitting_R/L`, `pad_cap_v4`, `wood_keystone`, the short band and covers, `assembly_v4`).
They don't show, and are left alone.

**Saved, 2026-12-09 (Kai: "Everything should just be in the master"): the master is v16, linking `EEG Headband v1` v13.**
- **v15** (saved outside this session) holds the CNC eye back, the print gimbal, the milled pendant and the rebuilt stone cups.
- **Headband v13:** the under-eye arms as a third set at θ 74, shown; plate1's four covers as plain blanks (the engraved
  copies are the old length); the short band and `assembly_v4` rebuilt. The long band shows a display mesh of the current
  band; Fusion's own solid, `band_v4_long_solid` (old plate1, centred anchors), is hidden, not deleted.
- **The wings** (`../wings/`, v3; README there): `stage('wings', 0)` puts in the right wing spread (shown) and
  `stage('wings', 1)` folded (hidden); `stage('wings', 2)` and `(..., 3)` the same for the left wing, the right's
  mirror 21 mm further forward. Each is one STEP in crown frame at identity, with every part named and coloured by
  material. The pads now seat 0.3 under the hub covers, with no overlap (`wings/check.json` → `pad_seat`).
- **Checks:** `meshcheck` 0. No headband vertex is inside either wing pose. After the v3 wings were re-imported
  (2026-12-09, all four stages, unsaved), `check` found 0 interfering pairs over 0.05 mm³ among 240 solids; the old
  3.53 mm³ between `hub_cover_R` and v2's mount pad is gone (the pad plate now seats 0.3 under each hub cover).
- **Saved as v17, 2026-12-09 evening** (Kai: "save master with 2mm wings"), with everything unsaved above. Then v18 (the final
  wings) and v19 (the side plates; below). Then all four
  wing stages were re-imported (last at about 18:50) with the second review's fixes: steel washers at the bearing tubes,
  shorter Ø6.15 spacers with a foot on two, the carriage toothed end to end, and rolling followers (pin and 681ZZ). `check` found 0 pairs among 264 solids, and `meshcheck` 0. **Saved as v18** (Kai: "Save the master", 2026-12-09 about 19:00).
- **Saved as v19 (2026-12-09, about 23:00; Kai: "Save the master"):** the 2.0 eye back plate and the wings' side plates.
  - **Rebuilt:** the saddle (`stage('saddle')`), with a 1.0 land under the 2.0 plate, button-head pockets, the
    side-plate recess and 4.0 tab recesses; and both straight arms (`stage('arms', only=...)`), now 1.0 further back.
  - **Imported:** the 2.0 plate (`stage('backsplit', only=('eye_backplate_alu (PROPOSAL)',))`) and all four wing
    stages, 53 bodies each, with the side plates.
  - **Checks:** `check` 0 among 268, `meshcheck` 0.
  - **Stones (2026-12-10, saved as v20, Kai: "Save the master"):** all four are rebuilt with a 2.0 aluminium spacer ring and a flat
    2.0 aluminium LED back in place of the printed cap and the oak cover (`docs/metal-options.md`, "Stone backs").
  - Notes: `docs/eye-back-split.md` ("The back plate goes to 2 mm") and `docs/metal-options.md`.
- **Still to come:** the oak cup rebuild (the lip and seams, `eye_back_split/review/`), asked of the split session; then
  `stage('backsplit', only=('eye_back_cup (PROPOSAL)',))`.
- **Fusion is shared:** Kai had "IMU Calibration Rig v1" open and active. Switch to the master only for the calls, then
  switch back.

**The master is the CNC version, 2026-12-09, unsaved on top of v14** (Kai: "the cnc eye version needs to be master", and
"make pendant is cnced version"). This reverses 2026-12-08's "in an alternative": the split now lives in the master too.
- **Eye back:** `stage('backsplit', only=(...,))`, one part per call, brought in the oak plate (STEP, 52711.8 mm³), the cup
  (`eye_back_cup_fusion.stl`, 50258 triangles), the pitch seat (558 triangles) and the flat back plate (STEP, 2326.1 mm³),
  all in the eye's frame. `eye_back`, `eye_pivot_block` and `eye_backplate` are hidden, not deleted.
- **Gimbal:** `stage('gimbalprint')` (new) shows `print/eye_fix`'s print-in-place core (ring plus yaw member) on the eye's
  frame, and hides v63's gimbal ring, fins and yaw member through proxies of the linked eye. Its box is v63's exactly.
  The linked eye reads "modified" afterwards; saving the master leaves the eye alone.
- **Pendant:** `stage('pendantmilled', 0)` then `(..., 1)` (new) bring in `pendant_front_machinable.step` (milled oak,
  16476.8 mm³, the CAM JSON's figure) and `pendant_back_machinable.step` (printed) on `pendant_matrix()`. The linked
  pendant's printed front and back are hidden through proxies; its bead stays.
- **Stones:** `stones`, one call per cup, rebuilt the four with the printable cups Kai is printing (0.25 jaws, M3 inserts,
  Ø5 LED press bore, printed cap; `docs/stone-seats.md`, "Printable cups"). Volumes as worked out offline, `check` 0.
  With the split document open, `app.documents` held a second `Tarot Crown Master` (its linked v13) that
  `find_master()` could pick. Fixed the same day (Kai: "Yes, fix it here"): see "Which master a stage builds into",
  under "Traps".
- **Checks:** `check` shows only the flat plate against the two hidden parts it replaces (expected). The headband meshes
  against the master's solids plus the oak plate and flat plate show hits only from the hidden `wood_keystone`, which the
  saddle replaces; every visible mesh is 0.
- **Waiting:** the under-eye arms as a third set (Kai: "the 3rd set of under eye arm"), being built in the headband by the
  electrode session. They go into `EEG Headband v1` and the master's link moves once it lands.
- `Tarot Crown Eye Back Split` (v6) still exists and links master v13; it's now redundant.

**Saved, 2026-12-09 (Kai: "Yeah, save everything").** The master is **version 14**, linking `EEG Headband v1`
**version 12**: today's arms (45 mm can, 1.0 mm springs, wider necks, eased, `pod_bias` 24 mm) and the hidden
under-eye pair `arm_infraorbital_R/L` (`../headband/docs/handoff.md`, top). The link was moved with `getLatestVersion` on
that reference alone. `meshcheck` 0, and 0 for the hidden under-eye arms checked the same way. v14 was saved from the
crash-recovered tab, whose timeline matched v13's 346 items. The eye stays on **v63** on purpose: v65 is the v3 printed
eye, not this design (`../../print/eye_fix/README.md`). The pendant stays on v2 (v3 is a re-save). `Tarot Crown Eye Back
Split` is v6 (the print gimbal added, hidden) and still links master v13.

**Saved, 2026-12-02 (Kai: "Yes, save both").** The master is **version 11**, linking `EEG Headband v1`
**version 10**: the taller band covers and `assembly_v4` (re-imported again after a restart, every box 0.0000
off its file, timeline 148), the reversed ear caps, the chamfered hubs and front. `looks` re-run, `meshcheck`
0. Version 10 of the master is Kai's save on quitting Fusion at 01:16: the same content, with the link
still on headband v9. How the first attempt was lost: `fusion-mcp-traps` memory, and below. Everything under
"Pick up here" that says "unsaved" is now saved. The eye (v63, latest 64) and pendant (v2, latest 3) links
were left where they were.

**Ear caps, 2026-12-01:** `../step/ear_cap_left.step`, `ear_cap_right.step` and `ear_electrode_ref.step` were
rewritten with the taper reversed (the tail is the thick end, `../../ear_cap/README.md`, "Taper reversed"), and
re-imported into the master the same evening, then unsaved (saved 2026-12-02): `stage('ears', 'L')` then `('ears', 'R')`, each alone in a
call. The import raises "failed to find product" now and then, and the right cap's STEP would not import at all, so
R is built from the left STEP mirrored (`EAR_MIRROR`; README, "Ear caps (2026-12-01)"). Retry a failed `ears` call
once. Also found: `Extrude26` (timeline 100, `smooth`) reports "No target body" but leaves nothing behind.

**After that save, unsaved (2026-12-01, Kai's second list, `docs/kai-dictated-2026-12-01b.md`):** the hub
covers are chamfered 1.5 instead of rounded (`HUB_EDGE`), and the eye's front is chamfered: 1.5 on the
plate's outline, 0.78 on the shoulders and ring (`frontplate` `chamfer`; README, "Chamfered front" and
"Chamfered hubs"). `looks` re-run, `check` clean (34 solids against 62). The band covers are now 2.0
taller in `headband/stl/` (`WOOD_ARC_LIFT`) and re-imported into the open `EEG Headband v1` the same
evening. Kai said "Yes, save both" on 2026-12-02, 00:50. The headband save was sent twice (the MCP
`document save`, then `doc.save()`); both returned success, but Fusion logged only "Workflow start: save" and
never reached pre-save. Kai quit Fusion at 01:16. Fusion saved the master on the way out (v10), but the
headband's tab no longer showed unsaved changes, and its re-import was lost. After the restart the covers
were re-imported, and both saves went through at once (pre-save after 1 s). Band cover engravings: on 2026-12-02 Kai
picked the star chart "without any kind of border". It is redrawn as depth maps with no frame
(`engravings/band_stars_borderless_sheet.png`; engravings README, "Band covers: stars, without a border"). Kai said
"Yes, into CAD" the same day, so the star chart is now cut into the seven covers' CAD files: `headband/stl/engraved/wood_*.stl`
and `headband/step/engraved/wood_*.step` (engravings README, "Band covers: stars in CAD"). All seven and the rebuilt
`assembly_v4` were re-imported into `EEG Headband v1` on 2026-12-02, boxes exact, timeline healthy, and at Kai's
"Yes, save both" saved as **headband v11**; the master's link was moved with `getLatestVersion` on that reference
alone, `looks` and `meshcheck` (0) re-run, and the master saved as **v12** (eye still 63, pendant 2). **Toolpaths for one block** (the front, four band
covers with the star chart, two hub covers; not the LED covers) are in [`../mill_block1/`](../mill_block1/README.md):
two programs (`block1_TOP.cnc`, `block1_BOTTOM.cnc`: compression bit T20, PCB-bit pilot holes, T3 countersinks, the T2 star chart, no tabs), checked by height-map simulation and three rounds of independent checkers; not cut. The four band covers' backs are curved and touch the tape only on a ridge; Kai, 2026-12-03: "Cut free, I'll tape", so they are cut fully free as programmed. Rewritten for Kai's new stock, 151.7 wide (2026-12-03; the nest moved 0.25 left, Fusion's moves shifted in X by holes_nc.py; length still about 180). Both programs now also pocket the front's eye bore (top side after the facing, bottom side first), which Fusion's ops left as a loose 37 mm plug; README, "The eye's bore". Their Fusion document is new and unsaved. Then made part by part (Kai, 2026-12-03, mid-run on the top side: too much adaptive, too much travel): `ring_nc.py` replaces Fusion's ring roughing and outer wall passes with contours, one part at a time, and regroups Fusion's inside passes by part; the last cut on the bottom is a slot round every part, level by level over all of them. Estimated 2 h 50 top (was 4 h 25), 2 h 10 bottom, same checks clean; mill_block1/README.md, "Part by part". The first block bent badly during its top side (2026-12-03); a resume file finishes it (nc/block1_TOP_resume.cnc). For the second blank (152 wide) Kai asked for one part at a time, both sides, then the next: by_part_nc.py writes nc/by_part/, 14 programs in running order, simulated as a sequence; mill_block1/README.md, "One part at a time".

**Saved again at Kai's word on 2026-12-01, 16:16.** Fusion was offline, so it waits in the upload queue
behind the 2026-11-29 save (version 8) and the headband's save, and becomes version 9. Everything below
that says "unsaved" is in it. The queue holds no eye or pendant save, so neither got a new version.

**What is in the model now.** The master is open in Fusion, or was, with the
**fifth, sixth and seventh passes in it, saved at Kai's word on 2026-11-29. Fusion was in offline mode, so the save waits in Fusion's upload queue and shows as version 8 once Fusion is back online**.
After the save three more changes went in, **unsaved**: the front's overhang runs
down through the wood, and the plate is blended into the ring with no step
(`frontplate` `through` and `smooth`; master README, "Through" and "Smooth"). The
lids cannot reach the new wood at any angle (1.39 mm at least, `software/utilities/lid_clearance.py`).
And the hub covers are shape A, the corona arc (`HUB_SHAPE`, `hubcovers`; README,
"Shape A, the corona arc"): rounded, no step, gaps as before or better, `check`
clean. The band's own covers are redrawn to match: shape E first, then on 2026-12-01 shape A, the hub
covers' arc and rolls (`WOOD_SHAPE`, built in `headband/headband.py`, STLs regenerated). The arms got
sewing holes for a fabric sleeve the same day (`ARM_SEW_HOLES`), and both arm plates were re-sliced.
Then, on Kai's word, the headband's Fusion document was re-imported and saved (offline, so it reads
version 8 until the upload makes it 9). It has the A covers, the `_petg_dry` arms with sewing holes, and
`pod_bias` with no boss. The master's link was moved to it with `getLatestVersion` on that reference only
(the eye stays at 63 and the pendant at 2), `looks` was re-run, and **`meshcheck` is 0** (was 4032).
On 2026-12-01, also unsaved, from Kai's list (`docs/kai-dictated-2026-12-01.md`): the back cover is
copied in as `eye_back (PROPOSAL)` with a skirt so its sides match the front (`stage('backcover')`,
`software/utilities/back_skirt.py`); the wooden LED covers are thinner and wrap the printed cap (`LED_COVER_*`); the
stones' prongs are 2 mm taller (`PRONG_EXTRA` in `software/utilities/stone_seats.py`); and two defects in the pocket
are fixed (the ramp relief's wedge behind the saddle's block; membrane kept round the back plate's
countersinks, `SCREW_BOSS_R`). `check` clean. Saving might have re-saved the linked eye and pendant
documents (hiding linked bodies flags them modified); the 2026-12-01 save did not.
And the eye is **2.35 mm further back** (`EYE_SINK`; README, "The pocket"): the saddle keeps
a block over `pod_bias` and the eye sinks round it, the back plate is a ring; 5.28 mm left
behind the hatch, which Kai accepted. The
seventh pass was built on 2026-11-29. [`pass7/BUILT.md`](pass7/BUILT.md) is the record,
with the numbers each stage logged. In short:

- The eye is 3.3 mm further back (`Eye.yf0` 108.0, was 111.3), and since the
  pocket (unsaved) another 2.35 (`Eye.yf0` 105.65). `pod_bias` is a
  fixed pad under the saddle, with no centre bolt.
- The four stone cups are the printed carriages from the test plates.
- The four arms and both hub covers are engraved, design A.
- The eye's front is the one oak piece with 16 reliefs, the opening cut 0.70
  bigger, two pockets for a printed pivot block, the star 1.5 mm higher and
  Ø3.2 screw holes. The block is in the model as a proposal.
- `check` on everything the pass rebuilt found no interference.

If the master was closed without saving, rebuild from version 7 in the order
under "Rebuild", below. (Since the 2026-11-29 save, version 8 holds passes five to seven. From it, re-run
only the steps after that save, as listed at the top of this file, then move the headband link with
`getLatestVersion` on that reference alone.)

**Waiting on Kai** (the full list is "Waiting on Kai", below). The ones that
block the most:

- ~~Save the master?~~ Saved 2026-12-01 at his word (queued as version 9). ~~Save the headband's Fusion document as a new version?~~ Saved 2026-12-01 at his word.
- ~~Is about 8 mm behind the board hatch enough?~~ Answered 2026-11-29: about 5 is fine, and the eye went back to 5.28.
- ~~Where is the ear clip's hinge, and how far do its jaws open?~~ Moot since 2026-12-11: no ear clip, the left mastoid is the reference.
- Is the printed pivot block, with printed cover up to 4.2 mm tall under 1.85 mm of oak at
  the brow tip, all right?
- The lid troughs at the brow end, the strict reading of the screw rule, the
  bolt length for the headband's covers, the lead's diameter, a second length
  of oak. The picks Kai can overrule: the opening 0.70 bigger, the star 1.5 mm
  higher, Ø3.2 holes.
- Still unanswered from before: `EYE_Z0` 8, the stone on each arm, the wings,
  `request-to-eye-session.md`.

**What is next**, in this order:

1. ~~Save the master, if Kai says so.~~ Saved 2026-12-01.
2. ~~**The headband's own Fusion document.**~~ Done 2026-12-01: re-imported, saved, the master's link
   moved to it, `meshcheck` 0. Open on that side: the native long band's anchors are still centred
   (headband handoff, top section).
3. **Check the as-built front** with `software/utilities/screw_map.py`, `software/utilities/eye_pivot.py`
   and `software/utilities/front_relief.py`, in a copy of the folder, against
   `ref/eye_front_built.mesh.json`. **Done 2026-11-29** (`BUILT.md`, "As-built
   check"). From the axis all six screws pass. From the hole's edge only the
   shoulders pass. The only 1/8 in leftover inside a clearance is 0.35 and 0.36
   mm at the upper lid's brow-end trough; the corn bit leaves nothing. What is
   left: the 0.02 mm fine pass could not run on a built front, so it needs a
   `front_relief.py` change or a run on the model. The relief repair (four
   reliefs moved, a finer check, a fin rule) was not checked by a second
   agent.
4. ~~The ear dock: it needs a redesign and the clip's hinge measured.~~ Not needed since 2026-12-11: no ear clip.
5. The headband's cover plates got the star chart, not design A. It is cut into
   their CAD files (2026-12-02) but not imported into Fusion; CAM for it is not
   started. CAM for the front is still to do
   ([`front-milling.md`](front-milling.md) is the plan).
6. The other docs the pass made stale. The master README's bolt arithmetic and
   the headband's `handoff.md` and README are now corrected. Still unchecked:
   `fusion_headband.py`, `request-to-eye-session.md`, and the master README's
   "the ring the eye pivots in is wood" notes if they are still stale.

**Also still true:**

- **The pendant's front shell is cut.** Kai, 2026-12-02: "dont worry about the pendant its already
  cut". How it came out is not recorded yet. What follows is the plan it was cut from:
  two posted programs in
  [`../../pendant/nc/`](../../pendant/nc/), front then back of one oak block
  89.9 wide, sawn to 135–142 long (the Z1's 200 mm Y travel cannot face a
  200 mm block), 20.2 thick, the shell upright, held on tape with no tabs,
  3.1 mm faced off the front so the 20 mm bits clear the block. Built in
  `BC-EYE Pendant Milled` but not saved (version 4 is the 200 mm block, which
  trips the Y soft limit). Nothing has been cut or
  simulated. Start at "Machining the front shell" in
  [`../../pendant/README.md`](../../pendant/README.md).
- **The second stone test plate printed and was read**, 2026-11-27
  ([`../../test_plate/`](../../test_plate/README.md)): the smallest star ring,
  1.07×, fit; the plaque's moons were best; "the other ones fitted well",
  meaning the yellow holder and, as read, the ear caps. All three answers are
  in the model.
- **Not yet done by anyone**: taking the eye's v64 and the pendant's v3 into
  the master (they are re-saves of v63 and v2, per
  [`pass7/studies--study-links.md`](pass7/studies--study-links.md)),
  rewriting and sending [`request-to-eye-session.md`](request-to-eye-session.md),
  wings.

## One line

`Tarot Crown Master` exists in Fusion (Imperial / Gizmo), saved, with the
headband, eye and pendant **linked** and a first-pass eye mount, four engraved
stone arms, wooden hub covers, provisional stone cradles with wooden LED
covers, and the star and moons shown on the eye's motor block, all **built by
script**. Nothing in it has been printed or machined. It was built unattended
from two sketches and voice notes, so every position in it is a proposal.
That is the first build. The passes below changed it, and "Pick up here" says
what is true now.

Second pass, same day, from Kai's notes on the first: star and moon on the
motor block and not lit; a thicker joint where the arms meet; wood over where
the arms and the LEDs mount; fewer bolts round the eye's ring (an eye-project
change); richer engraving.

Third pass, that evening: the eye's front plate drawn as Kai asked for it — the
twelve stone pads gone, the plate a little bigger, a pocket each for the star
and the two moons — on a **copy** of the eye's front frame, with the linked one
hidden; and looks and materials on everything, linked parts included. The eye's
own document is unchanged, so **the real front frame is still v63's**.

Fourth pass, 2026-11-26, on Kai's dictated list ([`backlog.md`](backlog.md)),
doing only what needed no decision from him: the front plate's edge made
square so that nothing overhangs from the front, two of the twelve rim pads
kept, the green moon's outline smoothed, the plate shown as wood, and a 1.5 mm
chamfer on the hub covers. Thicker arms, the eye's height, the wings and
everything else on that list were left.

Fifth pass, the same day, when Kai said to carry on without waiting for his
answers. Three picks, each one setting or one step to undo:

- **Arms 4 mm** (`ARM_T`), from 2. The saddle's recesses, the hub covers'
  hoods and the LEDs behind the stones follow it.
- **One hub-cover bolt under the wood** (`HUB_HIDDEN`), the inner one each
  side, so each cover shows one bolt and has a clear face; chamfer all round.
- **The front is two parts**: `eye_front_frame (PROPOSAL)`, printed, and
  `eye_faceplate (PROPOSAL)`, a 6 mm wooden plate on its block with the stones
  in it. That is a reading of "the pivot all printed, the faceplate wood".
  **Wrong, per Kai the same day: it is to be one wooden piece.** Undone in the
  sixth pass.

Sixth pass, 2026-11-27, after the second test plate and Kai's "add the
pockets to the master file + continue with the other changes to the master",
then "change the mounting holes to make more sense":

- **One wooden front**, `eye_front (PROPOSAL)`. The two-part names are dropped
  on rebuild. The frame copy has all twelve pads filled and v63's four screw
  holes plugged. The plate is joined on, and a 0.33 cm³ fill closes the air
  that the frame's rolled-back top edge left under it. Every column is one run
  of wood, so it cuts in two setups.
- **The star 1.07×, the green moon's horns +1.0** (`crest_layout.py`
  defaults). The moons are 5 mm lower, and the plate is 84.1 across (85.1
  since the seventh pass).
- **Six M2.5 screws** (`FRONT_SCREWS`, and `SCREWS` in `crest_layout.py`), with
  Ø2.9 holes (Ø3.2 since the seventh pass):
  - (62, ±32), M2.5 × 20;
  - (19.5, ±28.5), M2.5 × 20;
  - (−19.3, ±23.0) on the rim, M2.5 × 10.

  There are red markers for the cover's six pilots. `PADS_KEPT` is empty.
- **`STONES["yellow"]`** (21.6, 26.5), from the test plate's holder.

Not done in the sixth pass, on purpose: **the eye was not moved.** Its depth is
the stack at the midline, and nothing in this document shortens that by more
than about 3 mm; the 4 mm that matter were thought to be the centre
electrode's boss, which is the headband's. (The seventh pass moved the eye. The
boss turned out to be 1.0 mm, not 4.) Rebuilding the stones put back the two
bodies of `stone_pink` that Kai had hidden.

Seventh pass, 2026-11-29, Kai: "continue + apply to fusion". The pass had been
done offline on 2026-11-27 and 28 from his dictated list
([`kai-dictated-2026-11-26.md`](kai-dictated-2026-11-26.md)) and was built in
Fusion on the 29th. [`pass7/BUILT.md`](pass7/BUILT.md) is the record;
[`pass7/README.md`](pass7/README.md) is where it stood before. Saved 2026-11-29 (version 8).

- **The eye 3.3 mm back.** `Eye.yf0` 108.0 (band 4, `pod_bias`'s pad 3, roof 2),
  was 111.3. The eye's centre is at y 123.89, was 127.19. `pod_bias`'s notch in
  the saddle is 17.4 wide, flat on the pad, closed at the top, with a 3 × 1
  groove for its lead. No centre bolt. The two band bolts are M3 × 8
  countersunk, head top 4.0 off the band. Saddle 19.948 cm³, one lump. Back
  plate 3.574 cm³. [`eye-back.md`](eye-back.md).
- **The stone cups are the printed carriages**, from `stone_seats.json`: wall
  and 1.0 collar, seat, four prongs, spigot, light tube and pilots. Cradles
  2.354 (green), 2.109 (yellow), 2.178 (pink), 1.961 cm³ (gray), each one lump.
  The LED cap and wooden cover are unchanged. The gray reference body would not
  take a taper and cut 5.47 mm³ into its own prongs; it is stepped now.
  [`stone-seats.md`](stone-seats.md).
- **Engraving, design A** ("Bold (A)"), from `engravings/design_A.json`. Arms:
  0.45 deep on the front face, one arm per call; outlines with an odd nesting
  count are islands and are not cut. Hub covers: the crescent and star, 0.40
  deep, cut after the chamfer.
- **The front.** The star 1.5 mm higher (`STAR_X0` 25.5), so the rim under it
  is 2.0, not 0.5. The plate is 85.1 across. The six holes are Ø3.2. A new
  `relief` step: 16 reliefs in the back cavities (136.4 mm³), the opening cut
  0.70 bigger (107.6 mm³), two pockets for the pivot block (179.6 mm³). The
  front was 60.082 cm³, 43.3 g after `relief`. With the overhang through and the step smoothed (`through`, `smooth`, unsaved) it is 66.118 cm³, 47.7 g, one body, 104.3 × 85.1 × 19.5.
  [`front-relief.md`](front-relief.md).
- **The pivot block**, `eye_pivot_block (PROPOSAL)`: the printed block for the
  pitch axle, 131.7 mm³ as designed, 121.6 new to the cover. Its two inboard
  corners are rounded R1.5. [`eye-pivot.md`](eye-pivot.md).
- **Checks.** `check` on every rebuilt part against all 61 or 62 solids: no
  interference. `meshcheck`: 4032 vertices of the linked `pod_bias` inside the
  new saddle, expected, because the headband's document was still version 8 (0 since the 2026-12-01
  re-import).
  The offline tools on the built front: run 2026-11-29, see "As-built check" in `BUILT.md`; the 0.02 mm fine pass could not run there.
- **Files this build wrote:** `ref/eye_front_built.mesh.json` is new
  (`frontmesh`); `step/eye_front_proposal.step` was rewritten (`frontstep`).
- **Not in this pass's Fusion build:** the headband (covers, pad caps, fixed
  centre pod, then built in `headband.py` only; re-imported into the headband's
  document on 2026-12-01, all but `pad_cap_centre`), the ear dock, bold engraving on the
  cover plates, CAM for the front.
- **Picks, each one line to undo** (`BUILT.md`, "Settings that are picks"):
  `OPENING_RELIEF`, `FRONT_SCREW_CLR_R` 1.6, `STAR_X0` 25.5, `ENGRAVING` "A",
  `STONE_TAPER` 7.0 and `STONE_STEP` 0.88.

## Rebuild

Through the Fusion MCP, one stage per call:

```python
import adsk.core
def run(_context):
    g = {}
    exec(open('/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/master/fusion_master.py').read(), g)
    g['stage']('saddle')
```

**The order that was built on 2026-11-29, from version 7**
([`pass7/BUILT.md`](pass7/BUILT.md), "Rebuild, from version 7"), one stage per
call:

1. `place`, `saddle`, `backplate`
2. `arms`, four calls, each with `only=`: `('arm_straight_R',)`,
   `('arm_straight_L',)`, `('arm_diagonal_R',)`, `('arm_diagonal_L',)`
3. `stones`, four calls, each with `only=`: `('stone_green',)` and the same for
   yellow, pink and gray (since 2026-12-09 a cup is about a hundred features and
   may outlast the ~80 s call: read Fusion's log before the next)
4. `hubcovers`
5. `frontplate`, nine calls: `g['stage']('frontplate', 'copy')`, `'pads'`,
   `'crest'`, `'pockets'`, `'screws'`, `'relief'`, since 2026-11-29
   `'through'`, `'smooth'`, and since 2026-12-01 `'chamfer'` (it refuses to run twice)
6. `pivot`
7. `crest`, `eyeshown`, `looks`
8. `check`, `meshcheck`
9. `frontmesh`, `frontstep`

**One arm and one stone per call.** A cup is about forty features, and the
pentacles arm takes longer than the MCP call's time-out. The call reports a
time-out and the stage still finishes, so read the log,
`/tmp/crown_master_build.log`, and do not run the stage again.

`BUILT.md`'s order leaves out `views`, `finish` and the ear caps
(`g['stage']('ears', 'L')` and `('ears', 'R')`, each alone in a call). Earlier
passes ran them: `views finish` after `looks`, the ears before `check`. If the
master has to be made from nothing, `new links head` come before `place`.
`check` takes a tuple of component names when everything at once is too slow.
After a slide of the eye (`EYE_SINK`, or anything that only translates `Eye()`):
`place` (it slides the `FOLLOW_EYE` parts with the eye), `saddle`, `backplate`, the four
arms and four stones one per call, `hubcovers`, `looks`, `check` in two groups, `meshcheck`.
Done that way on 2026-11-29. Fusion was offline and some calls took minutes at no CPU
(the back plate 280 s): the MCP call times out but the stage finishes, so wait for
Fusion's own log line before the next call.
After moving `EYE_Z0`: `place saddle backplate`, the arms, the stones,
`hubcovers`, the eight `frontplate` steps, `pivot`, `crest eyeshown looks`, then
both checks.

**After *Get Latest* on the eye**, the two copies are stale: `framemesh`,
re-run `software/utilities/crest_layout.py` (its header has the command), then the eight
`frontplate` steps, `pivot`, `crest`, `eyeshown`, `looks`. The seventh pass
found that v64 and v3 are re-saves, so `framemesh` should give the same mesh as
v63; that is the cheap proof. If the eye by then has the front itself, drop
`eye_front` instead and keep only `crest`. The screw map that chose
`FRONT_SCREWS` was drawn off v63's frame and cover meshes; redo it on the new
ones (README, "The screws"). Do it in a copy of the folder, on
`ref/eye_front_built.mesh.json` (see "Traps").

`EEG Headband v1`, `Eye Mechanism Small` and `BC-EYE Pendant` must be **open**
for `links`. The script never saves. The document was at **version 5** when
this session last saved it. On 2026-11-26 it was found at version 6, saved by
Kai, with an empty `Sketch1` at the root and two bodies of `stone_pink`
hidden, all his and all left as they were. The fourth pass went on top of
that and was saved at his word as **version 7**. The fifth, sixth and seventh
passes were saved on 2026-11-29 (version 8 once Fusion's upload queue goes out). Everything after is on
top: `through`, `smooth`, hub covers A, the pocket, the 2026-12-01 changes and the headband
link move, all saved on 2026-12-01 (queued as version 9).

**Both links are out of date and were not taken**: `Eye Mechanism Small` is
linked at v63 and v64 exists; `BC-EYE Pendant` at v2 and v3 exists. The front
plate copy is from v63. Taking v64 means *Get Latest*, `framemesh`,
`software/utilities/crest_layout.py`, the eight `frontplate` steps, `pivot`, `crest`,
`eyeshown`, `looks`, `check`, and reading the numbers the saddle takes off the
eye again. The seventh pass left the links at eye v63, pendant v2,
headband v8. On 2026-12-01 the headband link alone was moved to the re-imported
version, and the master was saved with it the same day.

## What it was linked against

| | version | |
|---|---|---|
| `EEG Headband v1` | 8, then the 2026-12-01 re-import (reads 8 until it uploads as 9) | clean; moved with `getLatestVersion` on this reference only |
| `Eye Mechanism Small` | 63 | the open document had **unsaved edits** — not in the link |
| `BC-EYE Pendant` | 2 | the open document had **unsaved edits** — not in the link |

## Waiting on Kai

Roughly in the order they block things. Items marked **settled** are kept so
that nobody asks again.

1. **Is `EYE_Z0` = 8 the right height?** It puts the eye's bottom rim at the
   top of the brows. Nothing behind the eye stops it going lower — the table in
   the README has 0, 4 and 12 as well. The seventh pass found that lowering does
   not bring the eye back: it moves it straight down, and 8 mm lower costs 2.35
   mm of gap at the hatch ([`eye-back.md`](eye-back.md)).
2. **Upright, or leaning back?** `EYE_TILT` is 0. About 6° is the most this
   height allows before the strap loop on the hatch meets the forehead. Leaning
   3° gains 0.4 mm and costs 2 mm of gap, so 0° stays. Only 0° has been built:
   the saddle's facets and tab recesses are not tilt-aware yet.
3. **The eye's cover needs four pilots**, Ø2.1 × 7, for the back plate. A
   change to `third_eye_compact.py`, positions in the README and shown as red
   markers in the model. Until it is made the eye has nothing to bolt to.
   **Asked for, not answered.** The request went to the eye's session at about
   18:26 on 2026-11-25. It picked the message up and stopped without replying,
   and nothing in its repo has changed since. Whether to send it again is
   Kai's call: [request-to-eye-session.md](request-to-eye-session.md) is the
   whole thing, but it **predates all of the later passes**. What the eye
   project would now have to change is the front as one wooden piece, six
   screws and their pilots, the back plate's four pilots, the pivot block and
   the cover changes listed in `eye_pivot.json`. It needs rewriting before it
   is sent. Part 3 is **not sent**.
4. **The eye is being reworked** — thinner, a strap loop on the hatch, the
   bottom edge no longer chamfered. When that lands, *Get Latest* on the link
   and re-run `check`. v64 and the pendant's v3 exist but are re-saves of v63
   and v2, so they change nothing. Four numbers here are read off the eye and
   will need re-reading if its back moves: `EYE_BACK_R/CX/CZ` (its `back_r`,
   `back_cx`, `back_cz`), `EYE_RING_Z`, `EYE_RAMP_XN` and `EYE_WINDOW_R`.
5. ~~One piece with the eye's front, or not?~~ **Settled by Kai, 2026-11-26:
   one wooden piece.** Built as `eye_front (PROPOSAL)`.
6. **Which stone on which arm**, and how long the arms are. The stone-to-arm
   mapping is a guess in `ARMS`: green on straight R, yellow on straight L,
   pink on diagonal R, gray on diagonal L. The suits engraved on the arms are
   a pick: swords on straight R, cups on straight L, wands on diagonal R,
   pentacles on diagonal L. Tip to tip it is 228 mm (`STRAIGHT_RING_X` 100).
   The diagonal stones end up about level with the top of the eye.
7. **Is this the star-and-moons arrangement?** Star point up on the
   centreline, a moon each side turned to cup it, green on the wearer's left.
   The star is 1.07× and, since the seventh pass, 1.5 mm higher, so the plate
   is 85.1 mm across, was 84.1. And is the cushion-shaped plate the look.
8. **The six screws** (2026-11-27, for "make more sense"): three a side, two
   of them on the rim for his "a couple around the rim". All twelve pads are
   filled. The holes are Ø3.2 since the seventh pass. The real change, front
   and cover, is the eye project's. **And which reading of the screw rule?**
   Read as "solid 2.25 from the axis", all six pass once the cover loses v63's
   old pilots. Read as "2.25 past the hole's edge" with Ø3.2 holes, only the
   shoulders pass: the top corners have 3.73 of 3.85, the rim 3.18.
9. **The hub covers:** which wood, and whether a block each side of the eye is
   the look. They carry a 1.5 mm chamfer all round the front face (the build logged
   six edges, the whole outer loop, so the eye-side edge is chamfered too) and,
   since the seventh pass, a crescent and star.
10. ~~The engraving is generated: is that the direction?~~ **Settled by Kai,
    2026-11-27: "Bold (A)".** Design A is on the four arms and both hub covers.
    The headband's cover plates got their own design instead: the star chart
    with no border (Kai, 2026-12-02). It is cut into the seven covers' CAD
    files, not yet imported into Fusion and not milled.
11. **"The bit connecting the aluminium plates"** was read as the hub, and
    made thicker with the wooden covers. If it meant the rays themselves:
    they went from 5 to 6 mm at the waist as well, and `RAY_WAIST` is the dial.
12. **The wings** are modelled in `../wings/` and imported by `stage('wings', 0..3)` (both sides, spread and folded).
13. **Colours that were picked, not given:** a blue iris, black for every
    printed part, oak for all wood.

New since the seventh pass:

14. ~~Save the master?~~ Saved 2026-11-29 (queued as version 8). ~~Save it again?~~ Saved 2026-12-01
    at his word, with everything since (queued as version 9). ~~Save the headband's Fusion document as a new version?~~ Done 2026-12-01 on Kai's word;
    `meshcheck` 0.
15. **Is about 8 mm behind the board hatch enough** for the electrode loom, and
    the crown strap if it comes back? It is 7.94 by calculation, not measured
    in Fusion. The fallback is M3 × 8 cap heads with a 3.0 roof (`Eye.yf0`
    109.0, about 8.9 mm).
16. **The printed pivot block.** At the brow tip the end face shows printed
    cover up to 4.2 mm tall under 1.85 mm of oak, and the stub is held toward the face only by its
    M3. All right? It is a proposal in the model.
17. **The lid troughs at the brow end** cannot be cut with a flat cutter.
    Finished with the T14 ball they leave about 0.23 mm to the upper lid and
    0.30 to the lower, where 0.4 was asked of moving parts. Moving their end
    walls is the eye project's call.
18. **Picks Kai can overrule**, each one line to undo: the opening cut 0.70
    bigger so the wooden edge is 1.23 mm and not a knife (`OPENING_RELIEF`),
    the star 1.5 mm higher (`STAR_X0`), Ø3.2 screw holes
    (`FRONT_SCREW_CLR_R`).
19. **A second length of oak**, at least 120 mm, for the front: the 89.9 × 20.2
    block is the pendant's. And is there a second side clamp?
20. ~~**The ear clip:** where is its hinge, how far do the jaws open, and what is
    the closed jaw gap? The dock cannot be finished without them.~~ Moot since 2026-12-11: Kai dropped the ear clip, and
    the left mastoid electrode is the reference. `ear_cap_L/R` are still in the master until he says to take them out.
21. **Is "purple" the pink stone?** The seats were built on that reading.
22. **The headband's covers:** the bolt is an M3 × 12 and not the M3 × 14 first
    asked for; the lead's diameter (the groove is built for three 1.5 mm
    leads, a guess); plate1's heads stand 0.3 to 0.4 mm proud; the PLA arm
    plate (`v4_arms_dry_pla_a1`) mixes six `_petg` arms with `pod_bias_pla`.
    The PETG plate, the plan (`v4_arms_dry_petg_a1`), takes the `_petg_dry`
    arms with `pod_bias_petg`.

## Open, technical

- **The stone cups are the traced seats now.** They came across from the eye
  project's `stones.py` as `stone_seats.json`, the carriages that were printed
  and tried. Since 2026-12-09 the code builds the printable cups Kai is printing
  (`docs/stone-seats.md`, "Printable cups"): 0.25 jaws 3.0 taller, M3 inserts at
  ±6.8, the LED pressed into a Ø5 bore, the printed LED cap. **Rebuilt in the
  open master 2026-12-09, unsaved on top of v14. The wooden cover is still a
  stand-in**, with only its holes moved. Their interface before the seventh pass was Ø20 bore, Ø19.6
  spigot, two M2 at r 8 on the stone's long axis, LED on the axis, a Ø28 × 10
  wooden cover behind. The cup was rebuilt on the master's own floor and
  spigot, and this file has not re-read those numbers. The reference body of
  the gray stone is stepped (`STONE_STEP`) and the others tapered
  (`STONE_TAPER`), which matters only to the reference bodies.
- **The wooden front's thin places.** Settled by the seventh pass: the knife
  edge (the opening is cut 0.70 bigger, leaving 1.23 mm at the least, 2.1 on
  the median) and the servo cavities' corners (they were mostly thin slots; 16
  reliefs let the 1/8 in cutter clear every servo, and the nearest leftover is
  0.325 mm from a servo on the finest check, against 0.3 asked). The rim under
  the star is 2.0. Between any pocket and a counterbore there is 2.11 mm or
  more. The earlier "4.0 mm under the star" was before the star went up and
  has not been read again. **Still open:** the lid troughs (Waiting on Kai,
  17). The 0.8 mm wall, the 1.0 mm fin and the 1.2 mm edge are judgements for
  oak, and a test cut in an offcut would settle them. The relief repair was not
  checked by a second agent.
- **The six screws, read strictly** (Waiting on Kai, 8), and **the screws'
  cover check** passes only once v63's four pilots are gone. The check
  approximates that.
- **The as-built front was checked by the offline tools on 2026-11-29** (see
  `BUILT.md`, "As-built check"). The 0.02 mm fine pass could not run on a built
  front, so its figures still come from the model. The designs were made on a mesh that is still
  the sixth pass's front (see "Traps").
- **How the star and moons are held** is not designed. The pockets locate
  them.
- **The copies go stale.** `eye_front` and `eye_shown` are bodies copied
  out of the eye at v63. Nothing warns when the eye moves on.
- **The headband's Fusion document goes stale the same way.** It was re-imported on 2026-12-01, but
  any later `headband.py` change needs `headband/docs/next-pass/placed_for_fusion.py` and
  `fusion_reimport.py` again, then a save and `getLatestVersion` here. `fusion_headband.py`'s native band
  still lacks `END_BOSS_Z`.
- **`TAB_RECESS`** (2026-12-09): `SIDE_T − LAND_T + ARM_T`, 3.0 from the old mount plane and 4.0 from the
  land, so the wing's side plate and the straight arm's tab fill it exactly. For the ear to really clamp the
  stack, print the recess 0.1 shallow.
- **M3 into PLA** everywhere on the saddle: Ø2.5 pilots, self-tapped. Heat-set
  inserts would be better for anything taken apart often; the pilots would
  need opening up.
- **The window behind the eye is still open above the saddle** (native x 3.7 to
  24), facing the forehead. Hair will find the gimbal. A guard is a
  tongue on the back plate, inside the window — left off because the window's
  outline there is not a simple shape and the eye is changing. The gap is
  about 8 mm now, was 11.
- **Wiring is not drawn.** Four stone LEDs to `J24` is five wires (common anode
  plus four cathodes); the arms' rear faces are free for it, since only the
  front is machined. Each wooden LED cover has a slot pointing back down its
  arm for the pair; nothing yet says where they go once they reach the hub.
  `pod_bias`'s lead has a 3 × 1 groove in the saddle; where it goes after that
  is not decided.
- **The saddle's lobes still show from the side**, as black PLA between each
  hub cover and the band. The electrode loom and the crown strap both have to
  pass through the gap behind the hatch, about 8 mm now.
- **~~`pod_bias` is under the saddle, with ±1.5 mm of slide~~ superseded.**
  It is a fixed pad now: a 17.4 notch keyed round it, closed at the top, no
  centre bolt, no slide. How the saddle grips the pad, and the twist the notch
  allows (about 1 degree, a hand estimate), are not modelled. With `CROWN_LUG`
  on, the lug would rise through a notch that is now closed.
- **Real M3 countersunk heads run 5.54 to 6.0 across.** The band bolts' cone is
  drawn for 6.0. A 5.54 head would stand about 0.28 proud of the skin.
  `BOLT_UNDER` 4.3 would fix it. An estimate, not built.
- **The ear dock** has four defects and needs the clip's hinge measured. It is
  not in the master. Not needed since 2026-12-11 (no ear clip).
- **No CAM for the front** yet. [`front-milling.md`](front-milling.md) is the
  plan.
- **Inside corners on the arms are sharp in CAD** and will come off the machine
  at the cutter's radius.
- **The pendant and ear caps are parked**, not fitted.

## Traps

Each cost a round here.

- **A stage that raises undoes the whole call.** Fusion rolls back the script's
  transaction, so four good stages chained in front of a bad one vanish with
  it. One doubtful stage per call.
- **`ImportManager` fails with "3 : failed to find product"** in two
  situations that look identical: after walking every open document's
  `products` (which is how `find_master()` finds the master when it isn't the
  active document), and on a second import in the same script. So `stage_ears`
  looks only at the active document and imports one file per call.
- **Which master a stage builds into** (2026-12-09). A document that links the
  master, like `Tarot Crown Eye Back Split`, puts a second `Tarot Crown Master`
  in `app.documents`. That copy is at the linked version and carries the same
  `TarotCrown/master` marker. The old `find_master()` returned whichever marked
  document came first, and with the split document open that could be its v13
  copy rather than the v14 tab. Now:
  - the active document is taken at once if it is the master at its latest
    version;
  - otherwise every open document is read, and only copies at the newest
    version open (and at the file's `latestVersionNumber`, where Fusion can say)
    are kept;
  - it returns only when exactly one is left and it isn't a `(~recovered)` tab.
    Anything else raises with the copies it saw. Two copies at the same version,
    such as the tab and a link that is up to date, can't be told apart, so
    activate the master and run the stage again. If only older versions are open
    it raises instead of returning nothing, so `stage('new')` can't make a
    second master beside a linked copy.

  Checked against nine mock document sets (`find_master_mock.py`, in the
  session's scratchpad). In Fusion, read-only, the same day, it returned the
  active v16 tab. The split document was closed by then, so two copies at
  different versions haven't been seen in Fusion yet. Fusion's document names
  carry no version (both copies read `Tarot Crown Master`), so the error lists
  each copy's version beside its name.
- **`saveAs` raises the same error and saves anyway.** `isSaved` is the truth.
- **A STEP import's component is called `COMPOUND`**, not after the file.
- **Coincident faces read as an interference** — 2 mm³ between the back plate
  and the cover it seats on. `PLATE_SEAT_GAP` 0.05 is there for that.
- **The eye cover's rear face is a 400 mm arc, not a plane.** 0.4 mm of sag
  across the ring; a flat plate on it was 35 mm³ of clash.
- **A notch swept round the band does not fit a flat pad.** `pod_bias`'s pad is
  a flat plate tangent at the midline; the notch has to be flat-bottomed.
- **Mesh bodies cannot be interference-tested.** The headband's arms and covers
  are meshes, so `check` is blind to them — `meshcheck` is the stand-in, and it
  is only valid while the headband is inserted at identity.
- **Timeline groups report an "unknown" health state.** Not a fault; `finish`
  skips them.
- **`appearances.itemByName` raises on a missing name** rather than returning
  nothing.
- **The document is y-up and the frame is z-up.** The view cube is no help;
  the named views are.
- **A look set on a linked BODY is written into the linked document.** Through
  the proxy, `body.appearance = ...` changed the eye's and the band's own data
  in memory and flagged them modified; the master's undo did not take it back.
  Closing the master unsaved and reopening it did. What does stay in the
  master: `isLightBulbOn` on a linked body's proxy, and `appearance` on a
  linked *occurrence* or one of its child occurrences. The eye still reads
  "modified" after a body is hidden that way; saving the master does not save
  it — it is at v63 after five saves.
- **`doc.save()` raises "3 : failed to find product" and saves anyway**, like
  `saveAs`, when the script has walked the open documents first. Check the
  version.
- **A fillet bigger than the part is narrow fails outright** ("blend too
  big"), and takes the call with it. A crescent's horns take a few tenths.
- **"Is this pocket clear of that screw" needs an inside test.** Distance from
  the pocket's edge to the screw says a screw in the middle of a pocket is
  10 mm clear.
- **A raster closing eats from the border** unless the grid is padded by more
  than its radius.
- **`python -I` does not put the script's folder on the path**, so the
  throwaway checks that imported a sibling module needed `sys.path` set by
  hand.

New on 2026-11-29, from the build:

- **There are two meshes of the front, and the first is stale.**
  `ref/eye_front_one_piece.mesh.json` is the front before the relief step. It
  is what `software/utilities/front_relief.py` and `software/utilities/eye_pivot.py` design from, and the
  `screws` step rewrites it. **Today it is still the sixth pass's front** (old
  star, Ø2.9 holes): the reliefs were designed on it, with the new holes and
  pockets taken from the code. The next rebuild replaces it.
  `ref/eye_front_built.mesh.json` is the front as built, written by
  `frontmesh`.
- **Do not run `software/utilities/front_relief.py` or `software/utilities/eye_pivot.py` in place against
  a built front.** Each rewrites its own JSON, and on a front that already has
  its reliefs it would write an empty design. Check a built front in a copy of
  the folder.
- **The pentacles arm takes longer than the MCP call's time-out.** The call
  reports a time-out and the stage still finishes. Read the log
  (`/tmp/crown_master_build.log`) and do not run the stage again. Each arm and
  each stone is its own call for this reason.

## Where things are

| | |
|---|---|
| [`../fusion_master.py`](../fusion_master.py) | the builder, and its parameter block |
| [`request-to-eye-session.md`](request-to-eye-session.md) | what the eye project has to change, as sent to its session; its answers go at the foot |
| `../crest_layout.json` | the front plate's outline and each pocket and stone, in the eye's native frame; written by `../tools/crest_layout.py` |
| `../tools/crest_layout.py`, `crest_geom.py` | place the stones and draw the plate, from the eye project's `traces.json` and the frame's mesh |
| `../ref/eye_front_frame_v63.mesh.json` | the eye's front frame as triangles; written by `stage('framemesh')` |
| `../step/eye_front_proposal.step` | the one-piece wooden front, in the eye's native frame, for the eye project and for CAM. Rewritten by `frontstep` on 2026-11-29, with the reliefs, the opening and the pivot pockets. `eye_front_plate_proposal.step` beside it is the fourth pass's and out of date |
| `../crest-layout.png`, `../eye-plate*.png` | the layout over the frame as it is, and the plate in the model |
| `../tools/engrave_check.py` | offline check that the engraving neither overlaps itself nor leaves the ray |
| `../step/` | the ear caps as STEP, written from `ear_cap.py`'s builders on 2026-11-25 and again on 2026-12-01 with the taper reversed; the old ones in `before_taper_reversed/` |
| `../worn-*.png`, `../hub-close-up.png`, `../eye-front-close-up.png`, `../arm-engraving.png` | views off the model as saved |
| `hardware/cad/headband/docs/handoff.md` | the band |
| `~/Downloads/ThirdEye_v6_STL/HANDOFF.md` | the eye, and its stone holders |
| `../stone_seats.json`, `../tools/stone_seats.py`, [`stone-seats.md`](stone-seats.md), `../stone-seats.png` | the four stone cups as the printed carriages; `stone_bodies()` reads the JSON. Which stone is "purple" is in the doc |
| `../front_relief.json`, `../tools/front_relief.py`, `../tools/shell_columns.py`, `../tools/screw_map.py`, [`front-relief.md`](front-relief.md), `../front-relief.png`, `../screw-map.png` | the 16 reliefs, the opening's offset, the screw check and the lid-trough check. The `relief` step reads the JSON (`RELIEF_FILE`). Run on a copy, never in place on a built front |
| `../eye_pivot.json`, `../tools/eye_pivot.py`, [`eye-pivot.md`](eye-pivot.md), `../eye-pivot.png` | the printed pivot block and the two pockets in the wood; `pivot` and the `relief` step's two pockets read the JSON (`PIVOT_FILE`). `cover_changes` in it is what the eye project would have to change |
| `../ref/eye_front_one_piece.mesh.json`, `../ref/eye_front_built.mesh.json` | the front before the relief step (stale, see "Traps") and the front as built. Also `../ref/eye_v63_bodies.mesh.json` and `eye_v63_columns.npz`, which the tools read |
| [`front-milling.md`](front-milling.md), `../tools/front_depths.py`, `../front-depth-*.png` | the plan to mill the wooden front from two sides. No CAM yet |
| [`eye-back.md`](eye-back.md) | bringing the eye back 3.3 mm: what made `pod_bias` adjustable, the fixed mount, the stack, the corrected band-bolt countersink |
| [`pass7/`](pass7/README.md) | the seventh pass. [`BUILT.md`](pass7/BUILT.md) is what was built, with its numbers; `README.md` is where it stood before; the agents' reports of the first three runs, `fusion_master_before_pass7.py`, `headband_before_pass7.py`, and a draft of the Fusion side that was never run, `fusion_drafts.py`. The reports of the build run are not there as files |
| [`kai-dictated-2026-11-26.md`](kai-dictated-2026-11-26.md) | Kai's dictated list, word for word. It wins over `backlog.md` where they differ |
| `../tools/pass7_reports.py` | prints one line per agent report in `pass7/` |
| `../../ear_dock/` | the ear clip's dock, built, with four defects. Not in the master |
| [`backlog.md`](backlog.md) | **what Kai asked for on 2026-11-26**, every request with its class (machine now, test first, needs his decision) and the questions only he can answer. Read it before changing anything here |
| `hardware/cad/pendant/README.md` | the pendant; "The three programs" is the milled front shell for the Z1 |
| `graphics/engravings/` | engravings as depth maps and, for design A, as outlines: four arms each with a suit, hub covers, cover plates. Design A is chosen ("Bold (A)"); its cover-plate maps still draw the old covers and are not used. The band covers have the star chart instead (`band_stars*`), cut into their CAD files on 2026-12-02 |
| `../../engravings/design_A.json`, `vectors.py` | design A as cuttable outlines for the four arms and both hub covers, with a nesting count per outline (odd means island). `build_arm()` and the hub covers read it |
| `hardware/cad/beads/` | the pendant necklace's keyed beads: generator, a test pair, and what the handoff's tooling assumes that the workshop lacks |
| `hardware/cad/headband/docs/next-pass.md` | springs, caps, cover plates, fabric and wire channels: what is true today and what each change takes |
| [`crest-smoothing.md`](crest-smoothing.md) | the green moon's outline, and three readings of "a thicker pocket" |
| `~/.claude/skills/opencamlib-cam/carvera-z1/docs/handoff.md` | the Z1, its tool library and feeds |

## 2026-12-10, after v20: wing polish re-imported (not saved)

- `SIDE_Z` is (-24.5, -0.8), to match wings.py; only `SIDE_Z[1]` shapes the saddle, so the saddle wasn't rebuilt.
- `stage('wings', 0..3)` brought in the polished wings: the turntable arm 10 mm nearer, a flush block, the 5.0 aluminium rack plate, the one-piece 10 mm aluminium mount, and the blended fin. See wings/docs/handoff.md.
- The `eye_saddle` occurrence had been dragged off (24.9, -5.7, 19.3; timeline `Position17`), which gave two false clashes. Its transform was reset to identity and the position captured, so it's at x ±47.5 again.
- The new oak cup (one back face, 2026-12-10) was re-imported with `stage('backsplit', only=('eye_back_cup (PROPOSAL)',))`.
- `check` found 0 of 272, and `meshcheck` found 0 vertices.
- The machining session's fit check flagged a 1.51 overlap between the cup's legs and eye_back_wood.stl over x 2.3-10.5. It's a zero-thickness sheet in that STL, left by the 12-08 trim, not wood. A ray-parity test and the plate's cut simulation both show no wood below z -15 there, so the cup stands as imported and its CAM was released (see docs/eye-back-split.md).
- Save on Kai's word only.

## 2026-12-10, later: Kai's wing list re-imported (not saved)

- `stage('wings', 0..3)` brought in the wings after Kai's list (`../wings/README.md`, "Kai's wing list"): the mount
  now carries an aluminium hanger down to a 6.95 aluminium base plate (the printed base frame, its dovetail, the tapped
  lock and the oak fin panel are gone); the head's servo boss and the base's oak servo cap follow their plates; nothing
  in the wing is threaded. 57 bodies a wing.
- The first attempt at `stage('wings', 0)` timed out while eight check processes were running and was rolled back
  (no stray occurrence). With the machine idle each stage finished in one call.
- `check` found 0 interfering pairs among 284 solids; `meshcheck` found 0 vertices.
- **Saved as version 22** (Kai: "Save the master"), with these wings in all four poses.

## 2026-12-10, evening: wings with the T4 rack (not saved)

- `stage('wings', 0..3)` re-imported the wings after Kai's go-ahead: the rack plate is cut with T4 (straight flanks,
  R 0.4 roots), and the 16T pinion is straight. `check` 0 of 284, `meshcheck` 0. Unsaved on top of v22; save on
  Kai's word.

## 2026-12-10, late: wings with the M2 follower (not saved)

- `stage('wings', 0..3)` re-imported the wings with Kai's M2 follower: an M2 × 5 cap screw carrying a 3.0 sleeve,
  glued into a 2.0 hole in each blade; the oak block has a groove for the leading blade's screw head. `check` 0 of
  284, `meshcheck` 0. Unsaved on top of v22; save on Kai's word.

## 2026-12-10, night: wings after the audit (not saved)

- `stage('wings', 0..3)` re-imported the wings with the audit's fixes: the hanger joint rebuilt (bolts 6.0 apart, flat
  nut seats, a register tongue in a base-plate pocket), the follower heads Ø3.3, the oak servo cap 19.5 tall. `check`
  0 of 284 (that call timed out, but the stage finished; see the log), `meshcheck` 0. Unsaved on top of v22; save on
  Kai's word.

## 2026-12-10, late night: wings after the joint recheck (not saved)

- `stage('wings', 0..3)` re-imported the wings with the joint recheck's fixes: the tongue is the seat (0.90 in a
  0.90 pocket, the foot 0.05 clear), the nut windows take square M3 nuts on T1's own fillets, and the neck is 3.6.
  `check` 0 of 284, `meshcheck` 0. Unsaved on top of v22; save on Kai's word.

## 2026-12-11: wings 8 mm out (Kai: "Adopt 8 mm"; not saved)

- `stage('wings', 0..3)` re-imported the wings with every wing part 8 mm outboard (`wings.py` `DESIGN_OUT`); the
  mount's web and rail block are unchanged and its hanger jogs out. `check` 0 of 284, `meshcheck` 0. Unsaved on top of
  v22; save on Kai's word.
- Later the same night: re-imported again with the block's and cap's tab-end trim (the green stone's cradle 1.90 → 2.62).
  `check` 0 of 284, `meshcheck` 0, unsaved.
