# build:covers

Agent report, copied as it was returned (dictated-list). Not edited.

## Summary

I've built the cover and pad-cap changes (a to f) in headband.py and regenerated stl/. Only pad_cap, wood_keystone, wood_plate1_L/R and wood_plate2_L/R changed. Every band, arm, pod, fitting, clip and test part has the same volume and bounding box as the baseline run. assembly_preview also changed, because it contains the covers: 37 573 to 60 232 mm3, roughly the covers' own volume. I did not look into why the old preview's volume left them out.

The bolt is an M3 x 12, not the M3 x 14 the brief and next-pass.md 3a give. The analysis counted the nut as an extra 1.8 mm, but the nut sits in a lane cut into the band's own 4.0. So the stack is wood 4.3 + boss 4 + band 4 = 12.3. With the head 0.2 down in the countersink, an M3 x 12 ends 0.1 mm short of the skin face; an M3 x 14 would stand 1.9 mm proud on the forehead. The pad cap is the same. The master's SADDLE_ROOF comment makes the same mistake.

What was built:
- **a. Thicker covers, countersunk.** WOOD_T is 8.3, so 4.3 of wood over each boss. Every bolt has a 90 degree countersink to WOOD_CSK_D 6.4 (CSK_D + 0.4). Wood under the cone is 2.80 on the keystone and plate2, 2.93 and 2.92 on plate1. plate1's holes are 3.6 because its bolts lean 6.7 and 6.0 degrees. Because of that lean, plate1's heads sit 0.29 to 0.40 proud; the keystone and plate2 heads sit 0.12 to 0.20 under the face.
- **b. Pad cap.** PAD_CAP_T is 4.3, with a 3.4 hole and the same countersink, leaving 2.80 under it. The glue relief constants are gone; the cap is clamped by the bolt.
- **c. A cover the arm can pivot under.** The section is now an L: roof plus a top flange that runs unbroken over every arm, and nothing below the band. The notch is a new constant, WOOD_PIVOT_NOTCH = 26; WOOD_NOTCH stays 20 for the master.
- **d. Fabric tuck rebate.** 0.6 deep and 4 mm long, inside the channel at both ends of every cover.
- **e. Lead groove, top route.** 1.8 deep by 4.8 tall at band z 3.9 to 8.7. It sits on the band face, and over each notch it steps out into the roof.
- **f. Hood kerf.** 1.0 wide for tool T5, 2.0 deep, along the lower outer face with a 2.0 lip below.

Three places where I built something different from the proposal:
- **Notch floor and walls.** The floor is the boss's own flat plane rather than the curved offset; the curved floor would have hit the arm's clamp plate once it turns. The walls are cut parallel to each cover's milling axis rather than radially, because radial walls are undercut for a two-sided job.
- **Groove shape.** The groove is tall rather than deep. Three 1.5 mm leads stacked in depth over a notch would cut through the roof's face (12.5 against 12.3), so they lie side by side up the groove's height. The lead diameter has not been measured; 1.5 is a guess, set in the constants WIRE_LEAD_D, WIRE_LEADS and WIRE_CLEAR.
- **End slivers.** Runs of roof under the band shorter than WOOD_RUN_MIN = 3 mm are cut off, because they would be cross-grain slivers. That removes plate1's 1.25 mm hi end and plate2's 1.73 mm hi end; plate2's 4.4 mm lo end stays.

Checks, from the new docs/next-pass/cover_check.py:
- Each cover is one valid solid.
- A 3.0 shank on the true bolt axis (the nut's) puts 0 mm3 in the wood.
- With 3D booleans, both the _petg and _pla arms touch nothing at 0 and at plus or minus 20 degrees. Measured limits: pod_forehead 25.8 / over 45, arm_rim 38.8 / over 45, pod_bias 23.6 / 23.6, arm_mastoid 23.4 / over 45.
- The extended 2D model in covers_and_fabric.py gives 18.6 for pod_forehead one way. That model treats the cover as endless; the brow leg actually rises past the end of plate1, so the 3D result stands.
- The groove clears the arm at -20, 0 and +20 degrees, and the bolt head and shank, with 0 mm3 overlap. Wood left behind it over a notch is at least 1.33; behind the kerf, at least 1.10 (both on the keystone).
- The undercut check found 0 hidden points on all three covers. The same check finds about 40 000 flagged points on the old covers' radial notch walls, so it does detect undercuts.
- Stock thickness along the milling axis is 15.3, 14.3 and 12.3 mm.

One small fix inside the generator: wood_covers returns arm angles 0.05 degrees off (48.05 for 48.0), which made the flat floor graze the boss by 0.07 mm3. The notch and bolt now use the ARMS angles. The exported covers lists are untouched.

The reasoning and every number are in the new last section of next-pass.md, "Built 2026-11-27". The pictures are covers_2026-11-27.png and cover_sections_2026-11-27.png.

## Numbers

| what | value |
|---|---|
| WOOD_T / wood over boss | 8.3 / 4.3 mm |
| Countersink WOOD_CSK_D, wood under cone | 6.4 mm; 2.80 (keystone, plate2), 2.93/2.92 (plate1) |
| Correct bolt for covers and pad caps | M3 x 12 csk, tip 0.1 mm short of skin (M3 x 14 would be 1.9 proud) |
| plate1 bolt lean / hole | 6.7 and 6.0 deg / 3.6 mm; heads 0.29-0.40 proud |
| PAD_CAP_T, volume | 4.3 mm, 560.6 -> 805.8 mm3 |
| WOOD_PIVOT_NOTCH | 26 mm (WOOD_NOTCH stays 20) |
| Arm turn, 3D | pod_forehead 25.8/>45, arm_rim 38.8/>45, pod_bias 23.6/23.6, arm_mastoid 23.4/>45 deg |
| Lead groove | 1.8 deep x 4.8 tall, z 3.9-8.7; wood behind over notch >= 1.33 |
| Hood kerf | 1.0 x 2.0 (T5), z -6.7..-5.7, lip 2.0; wood to notch >= 1.10 |
| Tuck rebate | 0.6 x 4.0 mm at both ends |
| Cover volumes | keystone 6478.6->6208.5, plate1 4557.3->4829.3, plate2 3528.4->3387.0 mm3 |
| Stock depth along milling axis | 15.3 / 14.3 / 12.3 mm |
| Undercut points hidden from both sides | 0 on all three covers |

## For the main session

In Fusion:
1. In the EEG Headband v1 document, re-import the four meshes that changed: pad_cap_v4 from pad_cap.stl, and wood_keystone, wood_plate1_R and wood_plate2_R from their STLs. fusion_headband.py lists them (lines 71-74). Watch for the meshBodies.add trap noted in the headband handoff. No other headband mesh changed, so leave the band, arms and pods alone.
2. In the master document, do Get Latest on the headband link, then rerun meshcheck. The keys the master reads from v4_params.json (HEAD_A, HEAD_B, BAND_T, BAND_H, PIVOT_BOSS_T, WOOD_GAP, WOOD_FLANGE_T, WOOD_FLANGE_D, WOOD_NOTCH) are unchanged. Two things to look at:
   - The covers no longer have a bottom flange. Check that nothing in the master assumes a flange below the band. Its constant comment says "flange above and below the band"; its grip uses hz = BAND_H/2 + WOOD_GAP + WOOD_FLANGE_T.
   - The roof is 1.3 mm thicker: the face is now 12.3 out from the skin line, about level with the saddle's front.

Edits for files I was not allowed to touch:
- **hardware/cad/master/fusion_master.py, lines 116-118 (SADDLE_ROOF comment).** The nut sits inside the band's 4.0, so the stack is 12.3, not 14.1. An M3 x 14 countersunk for pod_bias would stand about 1.9 mm proud on the skin side (less any extra countersink depth in the saddle). Change the bolt to M3 x 12 or recheck the saddle's countersink. The master's owner decides.
- **README "Dressing the band" / "The covers, as built", and fusion_headband.py's descriptions.**
  - Covers are now an L section: roof plus a continuous top flange, nothing below the band. Notch 26 (WOOD_PIVOT_NOTCH); arms turn at least 23 degrees under them. WOOD_T 8.3, with 4.3 over the boss.
  - The bolt at a dressed station is an M3 x 12 countersunk in a 6.4 countersink, not an M3 x 14. plate1's holes are 3.6 and its heads sit 0.3 to 0.4 proud.
  - Pad cap: 4.3 thick, countersunk, clamped by an M3 x 12 rather than glued, so an arm can be re-aimed from outside.
  - Each cover now has a lead groove (top route), a 1.0 mm hood kerf for tool T5 along the lower outer face, and 0.6 x 4 mm fabric tuck rebates at both ends.
- **headband docs/handoff.md.** Add to Open:
  - measure the electrode lead diameter and set WIRE_LEAD_D (1.5 is a guess);
  - make a test pad cap first (countersink behaviour in the chosen hardwood), then one test cover;
  - decide on plate1's proud heads (wider countersink, about 7.2 by estimate, or wedge the stock per hole).
- **next-pass.md 3a.** The M3 x 14 claims above my section are wrong. My section corrects them; I left the analysis text as it was.

## Open

- The electrode lead diameter is unmeasured. WIRE_LEAD_D = 1.5 and WIRE_LEADS = 3 are defaults, and the groove is 1.8 deep x 4.8 tall from them.
- Bolt length: the brief said M3 x 14. The real stack makes it M3 x 12 (an M3 x 14 stands 1.9 mm proud on the skin). Kai should confirm, and the master's saddle bolt needs the same recheck.
- plate1's countersunk heads stand 0.29-0.40 mm proud because its bolts lean 6-7 degrees off the milling axis. A wider countersink on plate1 only (about 7.2, an estimate I have not built or checked) or wedged stock per hole would fix it. Kai's call.
- I deviated from the proposal in three places: the notch floor is the boss's flat plane instead of the curved offset; the leads lie side by side up a tall groove instead of stacked in depth; and roof runs under 3 mm (WOOD_RUN_MIN) are cut off. The reasons are in the next-pass.md section.
- Cord and fabric sizes for the 1.0 mm hood kerf were not chosen or tested. Wood behind the kerf over the keystone's notch is only 1.10 mm.
- Nothing was checked in Fusion. I did not check the arm against the band itself, or against the neighbouring cover, when it turns. I did not check a real lead's path through the notch.
- The assembly_preview volume jump (37 573 to 60 232 mm3) was not investigated. The old preview seems not to have counted the covers.
- Test pieces are still needed: one pad cap (the first Z1 job) and one curved cover, before milling the set.

## Files

- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/headband.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/pad_cap.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/wood_keystone.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/wood_plate1_R.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/wood_plate1_L.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/wood_plate2_R.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/wood_plate2_L.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/assembly_preview.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/v4_params.json`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/docs/next-pass.md`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/docs/next-pass/cover_check.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/docs/next-pass/covers_and_fabric.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/docs/next-pass/cover_pictures.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/docs/next-pass/covers_2026-11-27.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/docs/next-pass/cover_sections_2026-11-27.png`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-impl/stl_stats.py`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-impl/before.json`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-impl/after.json`
