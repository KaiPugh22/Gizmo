# study:links

Agent report, copied as it was returned (studies). Not edited.

## Summary

SHORT ANSWER: on the evidence I could reach, v64 of "Eye Mechanism Small" and v3 of "BC-EYE Pendant" are re-saves of v63 and v2 with no change to any solid. Taking them would invalidate none of the master's numbers or copied bodies. This rests on Fusion's own local cache, which I found on disk: the cache holds the exact files for eye v63, eye v64 (head), pendant v2 and pendant v3 (head) under ~/Library/Application Support/Autodesk/Autodesk Fusion 360/CLPLJLDEJ8D3/W.login/F (and F/_XRef_ for the linked copies). I read them offline, unpacked in the scratch folder (zstd-compressed zip, opened with 7z). No Fusion tool was called.

EVIDENCE (measured):
1. Versions and dates from the cache's .f3d._xx metadata. Eye v63: saved 2026-11-24 20:29:53 UTC, description "Stone-holder mounting ring: 12 blind M2 cores on r 30.25...", 4,150,753 B. Eye v64: saved 2026-11-26 12:52:07, no description, 4,167,026 B. Pendant v2: 2026-11-25 13:52:23, 471,098 B. Pendant v3: 2026-11-26 12:52:51, no description, 471,149 B. The master was last cached as v7, saved 2026-11-26 13:44:18.
2. Solids are byte-identical. Eye: both B-rep blobs (6,461,277 B and 7,968,981 B) differ between v63 and v64 in exactly 9 bytes, all in the header at offsets 91-108, which is the text "Thu Nov 26 12:52:05 2026". Pendant: all six B-rep blobs differ in exactly 7 bytes, also in the header. The display-mesh stream (stream_mesh_000) has an identical SHA in both pairs. The appearance asset is the same 20 files with the same sizes in both pairs, so no appearance was added.
3. What did change is small and not geometry. Eye design stream: +175 B bulk and +265 B meta, and two new "ParaMesh" records that v63 does not have. Pendant: +897 B and +685 B, with two ParaMesh records and a CommonData pair. The ParaMesh GUIDs are the same in both documents. The change-tracking table has 8 of 724 strings changed in the eye and 13 of 274 in the pendant, all new revision ids, clustered round the root component record. The preview PNGs also differ.
4. Why the cache looks like one save-all. The eye was saved at 12:52:07 and the pendant at 12:52:51, 44 s apart. The headband's and servo's .f3d files were not rewritten, but their _xx files were touched at 12:52:12 and 12:52:43. The eye repo's last commit is 11:25 on Nov 25 and its session transcript was last written 18:26:43 on Nov 25 (the moment the request was sent). So v64 was not made by the eye session. The master handoff says both open documents held unsaved edits when linked at 14:31 on Nov 25; those edits very probably became v64 and v3.
5. The eye project's own record agrees. Its notes list "Saved as vN" only up to v59, and its sources show no geometry edit after v63: third_eye_compact.py was last written Nov 25 00:22 and COMPACT_LAYOUT_STUDY section 96 says the two later edits were comment-only. The export STLs of Nov 24 20:24 match the Fusion v63 meshes the master wrote to ref/eye_v63_bodies.mesh.json within 0.34% volume on seven bodies (cover -0.09%, frame -0.14%, hatch -0.01%, eyeball +0.13%, lids +0.26/+0.28%, gimbal +0.33%), with bounding boxes within 0.03 mm. The strings "v64" to "v69" in the eye repo are PRINT PLATE revisions (layout_full_v64.json, SHELLS_v69 and so on), not Fusion versions. Nothing in the eye repo mentions a Fusion v64.
6. Pendant. v3 (12:52) predates all the milling work: pendant.py got its --machinable flag at 13:17 on Nov 26, and "BC-EYE Pendant Milled" is a separate document (lineage created 13:29, now v4). The linked "BC-EYE Pendant" is the printed shell. Its 46 mirrored parameters in fusion_pendant.py match pendant.py's printed values (a param-by-param ast comparison; 4 names such as WALL appear as `3.5 if MACHINABLE else 1.8` and equal the printed value when the flag is off, which is the default). So the pendant link has no newer shape to show.

MASTER NUMBERS CHECKED AGAINST v63 (so they hold for v64):
- Back arc R400 about (-25.2, -412.89): 3,723 cover vertices lie on it within 0.02 mm. Disc r 33.7, frame face z 17.0 and bbox all match.
- Half width of the cover: 27.81 at x -20, 34.2 at x +4. The frame: 26.95 and 34.05. The master's EYE_SIDE_TOP is 34.1, so it holds.
- The four back-plate pilot sites, each sampled at the centre and at r 1.05 and 2.25: all 100 samples are solid from the arc up to z 0.0 to 1.0. So "solid from -12.9 to 0" holds with the wall round a O2.1 hole, which part 1 of the request had not checked.
- No pilots exist in v63, and none in v64 (the solids are identical).

WHAT STAYS UNKNOWN (not evidence): body visibility, names, parameters and the timeline beyond the records above; whether Fusion's cloud has anything newer than v64; what the two ParaMesh records are or what caused them (a mesh call on the open documents is a guess, and the pendant was never meshed by the master, so it is not clearly that); who pressed save at 12:52 (Kai or a script); and why the v64 preview PNG shows more detail than v63's (cores visible in the ring pads, counterbore depth, a pin at the top left of the aperture). The B-rep is identical, so the preview is probably render or display state, but I cannot show that. If body visibility did change, the master would show different bodies after Get Latest, which a visual check would catch.

STEPS AFTER "GET LATEST" (on this evidence):
1. Save the master first, on Kai's word. The fifth and sixth passes are unsaved on top of v7, and Get Latest touches the timeline.
2. Get Latest on the eye and the pendant. Confirm `eye.documentReference.version` reads 64.
3. Confirm the linked 'Front frame' is still hidden by the master's visibility override and that the appearance overrides from `looks` are still on the linked occurrences. If Get Latest drops them, re-run `looks`, and hide the linked frame again.
4. Run `framemesh`. It writes ref/eye_front_frame_v64.mesh.json and changes nothing. Compare it with eye_front_frame_v63.mesh.json. If they match, stop: the copies (`eye_front`, `eye_shown`), the screw map, software/utilities/crest_layout.py output, the saddle and the plate need no redoing. If they differ, then something not visible from disk changed, and the full path in the handoff applies (framemesh, crest_layout.py, the five frontplate steps, crest, eyeshown, looks, check).
5. Run `check` and `meshcheck`. Expect the same results as before, including the single 0.53 mm3 overlap between the front and the gimbal 'Fins (snap off)'.
6. Afterwards, rename or copy the ref meshes to the v64 names, because stage_framemesh and stage_eyemesh name their files by version and software/utilities/shell_columns.py and crest_layout.py read the v63 names. Their content is identical, so this is housekeeping.

IS THERE ANY SIGN THE REQUEST WAS ANSWERED OR ACTED ON? No.
- Every file in the eye project is older than Nov 25 11:27:23, except the Python caches.
- The only uncommitted change is the stones session's own handover note, section 8 of MEASURING.md, written at 11:27, before the request.
- None of "pilot", "PLATE_SCREWS", "eye_front" or "request-to-eye" appears anywhere in the eye project. The one hit for "tarot" is HANDOFF.md line 3, the introduction.
- The eye session's transcript was last written at 18:26:43 on Nov 25, the moment the request went in, and not since.
- v64's solids are identical to v63's, so the cover pilots were not added. The eye project's source also has no pilot code for them.
The request-to-eye-session.md statement "nothing in its repo has changed since" is true. Its "Answers: none yet" is still true.

CONTRADICTIONS BETWEEN THE PROJECTS AND THE MASTER'S DOCS:
a. README "What has not been done" says the thinner cover and the hatch loop "are not in v63". The eye's own notes say otherwise: sections 56 to 61 and 63 record the strap loop on the hatch (v52), the thinner back and the tapered or tilted hatch (v52 to v57), and the removal of the chamfer on the back of the eye (v44, v48). All were saved by v57, before v63 at 20:29 on Nov 24. In v63's hatch mesh the loop's 20.6 mm width appears as y +-10.3 at its end (consistent with it, not a proof). Handoff item 4 ("the eye is being reworked ... when that lands, Get Latest") describes work that had already landed. No rework is visible after v63 anywhere on disk.
b. The master says the frame is the half "the eye project drew for machined aluminium" (README, "What it is"; the 137 g aluminium figure in the request). The "Small" line is a wood-machinable rebuild: the header of third_eye_compact.py (Nov 20) says "WOOD WALLS", WOOD_WALL 5.0, and FRONT_Z raised from 14 to 17 for wood. The body name "(6082)" is a leftover. The source comment says the frame "wants 18 mm stock", where the master's README says 17 mm. Only the eye's old normal-line sections of HANDOFF.md still say aluminium.
c. EYE_WINDOW_R is 26.5 in the master and in the request's table of numbers. The source has WIN_R = 27.0 and the v63 cover mesh confirms it (vertices cluster at r 26.75 to 27.25). The master's value is the safe side for a plate relief (it leaves a 0.5 mm lip), but the comment "open inside this" understates the opening and the number is not the eye's.
d. The eye's stones session says, in MEASURING.md section 8 and in sections 75 and 76 of the study, that the twelve pads on r 30.25 are the interface, that "the frame needs nothing done to it", and that Kai chose four holders at a time. The master fills all twelve pads and replaces the holders with pockets and arm cradles. The two stone designs now disagree. This is not a link issue, but the eye project does not know the master dropped its interface, and its unprinted ThirdEyeStones_v12 plate mounts on pads the master's front no longer has. The stones' traces.json is unchanged since Nov 25 01:57, so nothing there has moved under the master.
e. The eye's HANDOFF.md section 3 still gives the compact document as "Eye Mechanism C2 - ball link" at version 6 (Nov 20). It is "Eye Mechanism Small" at v64, and the Fusion cache file is still named after the old name. The eye project does not record v60, v63 or v64 saves in its HANDOFF.md.
f. The eye's plate names v63 to v69 and its Fusion versions v63 and v64 overlap. The master's handoff already says its front plate copy is "as v63" for the printed shells; that is correct (SHELLS_v69 was built from the Nov 24 exports). The printed eye front therefore has 12 pads, the old four screws at (59,+-32) and (26,+-31), and no pilots, which differs from everything the master proposes.
g. Pendant: the pendant README says "Built and saved 2026-11-24 as BC-EYE Pendant v1" and does not mention v2 (Nov 25 13:52, the same minute fusion_pendant.py and the STEPs were written) or v3. It also records, since Nov 26, that the printed pendant does not quite fit itself: the top bosses overlap the glass by 0.6 mm (3.8 mm3), and the back plate's standoffs stand 0.3 mm inside the walls (11 mm3). Both are in the linked v2 and v3, since the printed variant is unchanged. The master only places the pendant (PENDANT_Y/Z) and calls it parked, so nothing in the master depends on them.
h. The master's wording "the open document had unsaved edits, not in the link" for both documents now has an answer: they were saved at 12:52 on Nov 26 as v64 and v3, and the solids did not change.

## Numbers

| what | value |
|---|---|
| Eye v63 saved (cache _xx) | 2026-11-24 20:29:53 UTC, 4,150,753 B |
| Eye v64 saved (cache _xx) | 2026-11-26 12:52:07 UTC, 4,167,026 B |
| Pendant v2 saved | 2026-11-25 13:52:23 UTC, 471,098 B |
| Pendant v3 saved | 2026-11-26 12:52:51 UTC, 471,149 B |
| Eye B-rep blobs v63 vs v64, bytes that differ | 9 of 6,461,277 and 9 of 7,968,981, all in the header timestamp |
| Pendant B-rep blobs v2 vs v3, bytes that differ | 7 each, six blobs, all in the header |
| Display mesh stream identical in both pairs | yes, same SHA (eye 4,609,716 B; pendant 363,380 B) |
| Eye design stream growth v63 to v64 | +175 B bulk, +265 B meta, 2 new ParaMesh records |
| Pendant design stream growth v2 to v3 | +897 B bulk, +685 B meta, 2 ParaMesh records and a CommonData pair |
| Change-tracking strings changed | eye 8 of 724, pendant 13 of 274 |
| Eye exports (Nov 24 20:24) vs Fusion v63 meshes, volume difference | -0.09% cover, -0.14% frame, -0.01% hatch, +0.13% eyeball, +0.26% and +0.28% lids, +0.33% gimbal |
| Window radius in the v63 cover mesh vs the master's EYE_WINDOW_R | 27.0 (source WIN_R 27.0) vs 26.5 |
| Cover vertices on the R400 arc within 0.02 mm | 3,723 |
| Pilot sites on the cover solid from arc to z 0 (samples at r 0, 1.05, 2.25) | 100 of 100 |
| Eye session transcript last written | 2026-11-25 18:26:43; eye repo last commit 11:25:44; no edit to a file there after 11:27:23 |
| Pendant printed-shell params vs fusion_pendant.py mirror | 46 compared, no drift |

## For the main session

1) Do not plan a full rebuild for v64 and v3. Tell Kai the cached copies show identical solids to v63 and v2, so Get Latest should change nothing visible. 2) In Fusion, with Kai's word: save the master first (the fifth and sixth passes are unsaved on top of v7), then Get Latest on "Eye Mechanism Small" (to v64) and "BC-EYE Pendant" (to v3). 3) After it: confirm the linked 'Front frame' is still hidden by the master's override, that the linked parts still carry their appearance overrides (re-run `looks` if not), and that the pendant and eye sit where they did. 4) Run `framemesh` and diff ref/eye_front_frame_v64.mesh.json against eye_front_frame_v63.mesh.json. If identical, run `check` and `meshcheck`, expect the same results including the one 0.53 mm3 overlap of the front with the gimbal 'Fins (snap off)', and stop. If not identical, something not visible from disk changed (visibility, parameters or names), so do the full path in handoff 'Rebuild' and 'Waiting on Kai' item 4: framemesh, software/utilities/crest_layout.py, the five frontplate steps, crest, eyeshown, looks, check. 5) Docs for the main session to change afterwards: handoff 'Rebuild' and 'What it was linked against' (v64 and v3 as the head, with 'identical solids to v63 and v2' once step 4 confirms it); handoff 'Waiting on Kai' item 4 and README 'What has not been done' (the strap loop, thinner cover and hatch were already in v63, saved v52 to v57 on Nov 24); README and request-to-eye-session.md (the frame was drawn for wood, not aluminium; 'wants 18 mm stock'); EYE_WINDOW_R (the eye's WIN_R is 27.0, the master uses 26.5; either keep 26.5 as a deliberate margin and say so, or set 27.0); the 'v63' wording in the parameter block comments, once step 4 passes. 6) Note for the request-to-eye-session doc: there is still no sign of an answer (no file in the eye repo touched since Nov 25 11:27, session transcript last written 18:26:43 on Nov 25), and the eye project's stones line still treats the twelve pads as the interface and says the frame needs nothing, which the master's all-pads-filled front contradicts. That should go in the rewrite of part 3 if it is sent.

## Open

- Whether the solids stay identical after Get Latest cannot be proved without Fusion: body visibility, names, parameters and the timeline beyond the listed records were not decoded. The framemesh diff in step 4 is the cheap proof.
- What the two new ParaMesh records and the changed change-tracking ids are is unknown, and who saved at 12:52 on Nov 26 (Kai or a script) is unknown. The master session's mesh calls on the open eye document are a guess and do not explain the pendant.
- Why the v64 preview PNG shows more detail than v63's (pad cores, counterbore depth, a pin at the top left of the aperture) is unexplained; the B-rep is identical, so it is probably render or display state.
- Whether Fusion's cloud has a version newer than v64 or v3 is not knowable from disk (the cache head is v64 and v3).
- Whether Get Latest keeps the master's visibility and appearance overrides on the linked occurrences must be checked in Fusion.
- Whether Kai wants the master to show the milled pendant shell (a separate document, 'BC-EYE Pendant Milled', v4) instead of the printed pendant is his call; v3 has none of it.
- The eye repo is dirty only by the stones session's handover note, and the eye session is idle; whether Kai wants the request re-sent, with part 3 rewritten for the wooden one-piece front, is still his call.

## Files

- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/links/cmpmesh.py`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/links/cover_cols.py`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/links/unz.py`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/links/cmp_eye_preview.png`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/links/eye63`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/links/eye64`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/links/pen2`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/links/pen3`
