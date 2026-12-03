# build:centre-mount

Agent report, copied as it was returned (dictated-list). Not edited.

## Summary

I checked the design's numbers against the code, found one error in its master edits, and built the headband half of the fixed centre mount. stl/ is regenerated.

Checked against the code, and correct:
- The boss is only 1.0 tall: it is a Ø14 cylinder 4.0 from the skin face, standing on the 3.0 pad.
- What makes pod_bias adjustable today: that boss, the countersink in it, the rail slot and nut lane in the band, and the master saddle's 20 mm notch (±1.5 of slide).
- yf0 goes from 111.3 to 108.0 (99 + 4 + 3 + 2).
- Band bolt heads: a 5.5 x 3.0 cap head with 4.0 under it reaches y 108.51; a countersunk head with its top 4.0 off the band reaches y 105.66.
- The master's band bolts should be M3 x 8, not M3 x 10 (2.0 proud). The nut lane is inside the band's 4.0.
- Contact force does not change: 1.252 N at 3 mm for the _petg and _pla sets, 2.190 N for _petg_dry and for the _petg geometry printed in PLA. head_position stays (0, 103.0, 8.0) before and after.

Wrong in the design: edit B7, the countersink for the band bolts. It cuts the cone 3.41 wide at 4.01 off the band, so a nominal 6.0 head sinks 0.40 below 4.0. An M3 x 8 would then stand 0.40 proud on the forehead. The corrected edit is in for_main.

Built in headband.py:
- New constants CENTRE_FIXED = True, CENTRE_PAD_T = PAD_T (3.0) and CENTRE_NOTCH_W = 17.4.
- pod_bias has `fixed=CENTRE_FIXED`. build_arm skips the boss and the countersink for a fixed arm and keeps the Ø3.2 hole.
- build_wood_cover takes its notch floor from a new helper, _floor_w(ta): 7.0 off the skin line at a fixed station, 8.0 at the others. The other stations come out identical, since mw reduces to the old formula.
- PAD_T and the three CENTRE_ keys are exported. No existing key changed: the v4_params diff shows only the four new keys.

STL diff against the record taken before the run:
- pod_bias_petg / _pla / _petg_dry: −116.5 mm³ each, top now z 3.0 (was 4.0).
- wood_keystone: +443 mm³ (6208.5 to 6651.8), 3.80 of wood under its cone (was 2.80).
- assembly_preview: +327 mm³, which is the two changes together.
- The other 32 STLs have the same volume and bounding box.

cover_check.py rerun: the covers are still valid single solids. pod_bias does not touch the keystone at 0° or ±20° in either filament (0.000 mm³) and still turns ±23.6°. The groove and bolt still clear, and nothing is undercut. The two null-triangulation warnings were already there before this change.

Reasoning is in next-pass.md under "Fixed centre mount (pod_bias)". The checks can be re-run with docs/next-pass/centre_force.py and centre_bolts.py.

## Numbers

| what | value |
|---|---|
| Eye mount plane yf0 | 111.3 -> 108.0 (1.0 from the boss, 2.3 from the roof) |
| pod_bias contact force at 3 mm | 1.252 N (_petg, _pla), 2.190 N (_petg_dry), unchanged |
| pod_bias electrode position | (0, 103.0, 8.0), unchanged |
| pod_bias STL volume | -116.5 mm3 each; top z 4.0 -> 3.0 |
| wood_keystone volume / wood under cone | 6208.5 -> 6651.8 mm3 / 2.80 -> 3.80 mm |
| Band bolt head top, cap vs countersunk | y 108.51 vs 105.66 |
| eye-back B7 as written | head 0.40 deeper, M3 x 8 tip 0.40 proud; corrected cone flush |
| Unchanged STLs | 32 of 37 |

## For the main session

1. In Fusion, "EEG Headband v1" document. Re-import pod_bias from stl/pod_bias_petg.stl, and also the _pla and _petg_dry versions if that document carries them. Re-import wood_keystone from stl/wood_keystone.stl. Do this BEFORE the master rebuild: the old boss reaches y 107 and would clash with the saddle's new floor at 106. Nothing else in the headband changed.

2. fusion_master.py edits. These are eye-back.md's B1 to B8, with B4 and B7 corrected.
- B1: after `PIVOT_BOSS_T = 4.0 ...` add:
  `CENTRE_PAD_T = 3.0     # pod_bias's pad, clamped flat under the saddle: docs/eye-back.md`
  `CENTRE_NOTCH_W = 17.4  # the saddle's notch over it: the pad + 0.2 a side, keyed`
- B2: in _load_band_params, add "CENTRE_PAD_T", "CENTRE_NOTCH_W" to the key tuple. v4_params.json now carries CENTRE_PAD_T 3.0 and CENTRE_NOTCH_W 17.4.
- B3: replace `SADDLE_ROOF = 4.3` and its two comment lines with:
  `SADDLE_ROOF = 2.0      # saddle over pod_bias's pad; no bolt through it. docs/eye-back.md`
- B4 (corrected; the unused BOLT_CSK constant is dropped): replace the BOLT_UNDER line with:
  `BOLT_UNDER = 4.0       # a band bolt's countersunk head, top face this far off the band -> M3 x 8 flush at the skin (nut is inside the band)`
- B5: in Eye.__init__, change `self.yf0 = HEAD_B + BAND_T + PIVOT_BOSS_T + SADDLE_ROOF` to `self.yf0 = HEAD_B + BAND_T + CENTRE_PAD_T + SADDLE_ROOF`. The result is 108.0.
- B6: in saddle_body, replace the three pod_bias lines ("pod_bias notch", "pod_bias bolt", "pod_bias countersink") with:
  `floor = HEAD_B + BAND_T + CENTRE_PAD_T`
  `sub(body, box_axis(-CENTRE_NOTCH_W / 2, CENTRE_NOTCH_W / 2, 0, floor, -60, grip), "pod_bias notch")`
  `sub(body, box_axis(-1.5, 1.5, 0, floor + 1.0, -60, -grip), "pod_bias lead")`
  Then update the comment: the notch is flat, keyed and closed at the top at grip = 8.7.
- B7 (CORRECTED): in the band-bolt loop, replace the "band bolt counterbore" line with:
  `sub(body, cone(on_axis(r_out + BOLT_UNDER - 1.56), 1.7, on_axis(r_out + BOLT_UNDER), 3.0), "band bolt countersink")`
  `sub(body, cyl(on_axis(r_out + BOLT_UNDER), on_axis(r_out + 60), 3.2), "band bolt head room")`
  The cone has the head's own slope (1.5 over 1.8), so a nominal 6.0 head's top lands at exactly 4.0 and the M3 x 8 ends flush. The report's version (3.41 at 4.01) leaves it 0.40 proud on the forehead. Change the comment `two M3 x 10` to `two M3 x 8 countersunk`.
- B8: no change to PLATE_T, HUB_T, EYE_Z0 (8) or EYE_TILT (0).

3. Rebuild the master, one stage per call: place, saddle, backplate, arms, stones, hubcovers, frontplate, crest, eyeshown, looks, check, meshcheck, views, finish. Do Get Latest on the headband link first.

4. Docs I was not allowed to touch:
- headband README and docs/handoff.md:
  - pod_bias is fixed (CENTRE_FIXED): no boss or countersink, 3.0 at the bolt.
  - The keystone's centre notch floor is 7.0 off the skin line, with 3.80 of wood under its cone.
  - Arms already printed: file the boss off.
  - With pad caps and no covers, the centre station needs a 1.0 spacer or a 5.3 cap, or its M3 x 12 stands about 0.9 proud.
- fusion_headband.py descriptions: drop any mention of pod_bias's boss.
- master README "Where the eye sits" and "The saddle", master docs/handoff.md, backlog.md: as eye-back.md section D says, but the bolts are M3 x 8 countersunk in the B7 cone above.
- eye-back.md: correct its B7 (and its open note on the countersink) to the cone above.

## Open

- Kai: is about 8 mm behind the board hatch enough for the loom (and the strap if CROWN_LUG returns)? If not, the master can fall back to M3 x 8 cap heads with a 3.0 roof (yf0 109.0). That fallback needs no headband change: the headband side is the same either way.
- Real M3 countersunk heads run 5.54 to 6.0 across. A 5.54 head would sit about 0.28 deeper in the B7 cone and stand about 0.28 proud of the skin. If that matters, set BOLT_UNDER 4.3: the head top moves to about y 105.95, still behind the 108 face. This is an estimate and has not been built.
- Headband-only use with pad caps (no covers): the centre station now needs a 1.0 spacer or a 5.3 cap. Neither was built.
- Not modelled: how the saddle grips the pad, and the twist the 17.4 notch allows (about 1 degree, my hand estimate). Both wait for the Fusion rebuild and meshcheck.
- With CROWN_LUG on (False today), the lug would rise through the saddle's notch, which is now closed at the top. Not looked at.
- Nothing was run in Fusion. The pod_bias and keystone meshes in the headband document must be re-imported before the master's meshcheck.

## Files

- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/headband.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/pod_bias_petg.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/pod_bias_pla.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/pod_bias_petg_dry.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/wood_keystone.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/assembly_preview.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/v4_params.json`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/docs/next-pass.md`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/docs/next-pass/centre_force.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/docs/next-pass/centre_bolts.py`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-centre/before.json`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-centre/after.json`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-centre/stl_stats.py`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-centre/run.log`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-centre/cover_check.log`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-centre/headband_before.py`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-centre/params_before.json`
