# Backlog from Kai's dictated list, 2026-11-26

Kai dictated a long list of changes on 2026-11-26 and asked for the low-hanging fruit first. The order he set: **the pendant first** (milled hardwood front, printed back, inset panels to 2 mm), then whatever needs no decision. The pendant's three programs for the Z1 were built and checked the same day (`hardware/cad/pendant/README.md`, "The three programs"). The printer is down, so anything marked "test" can be a hardwood offcut cut on the Z1 instead of a print.

**State on 2026-11-29.** Most of the master's rows are now built. "In the model" below means in the master document in Fusion, which was **saved on 2026-11-29** (version 8 once Fusion's upload queue goes out), with the front's `through` and `smooth` steps unsaved on top (saved with everything since on 2026-12-01, queued as version 9). The headband rows are built in `headband.py` and were **not yet in the headband's Fusion document**, then version 8. (Since 2026-12-01 they are, all but `pad_cap_centre`: re-imported and saved; it reads v8 until the upload makes it v9.) What the seventh pass built, with its numbers, is [`pass7/BUILT.md`](pass7/BUILT.md). Where this file and [`kai-dictated-2026-11-26.md`](kai-dictated-2026-11-26.md) disagree, the dictated file wins.

Related work done by other agents, each with its own README; this file points to them and does not repeat them: `hardware/cad/beads/` (necklace beads, test pair), `hardware/cad/headband/docs/next-pass.md` (springs, caps, cover plates, fabric, wire channels), `graphics/engravings/` (depth maps and outlines for hub covers, cover plates, the four arms), `hardware/cad/master/tools/crest_layout.py` (smoother green moon), `hardware/cad/ear_dock/` (the ear clip's dock).

Kai's words are quoted from the dictation; where he changed his mind or trailed off, both versions are given and the row is marked for a decision.

## Every request

Owners: **master** = `hardware/cad/master/fusion_master.py` and the Tarot Crown Master Fusion document; **eye project** = `~/Downloads/ThirdEye_v6_STL` (its own session; read-only from here); **headband** = `hardware/cad/headband/headband.py` (source of truth) and `fusion_headband.py`.

### Eye and front plate

| Request | Kai's words | Touches | Class | Next step |
|---|---|---|---|---|
| Remove the overhangs on the wooden faceplate so it can be machined | "overhangs for the wooden faceplate" | `eye_front (PROPOSAL)`, master README "The eye's front plate"; real part is the eye project's | done in the model | The brim's edge leaned in 30 degrees toward the back, an undercut from the front. It is square now (`CREST_TAPER` 0); nothing is undercut from either side. The seventh pass also cut 16 reliefs in the back cavities so that the 1/8 in cutter can clear every servo. If he meant something else by "overhangs", say what. |
| Faceplate is wood now | "the eye faceplate is going to be wood now. I think I've decided" | `eye_front (PROPOSAL)` in the master; the real part is the eye project's | done in the model; needs Kai's eye | **Answered 2026-11-26: the whole frame is wood, one piece with the faceplate.** Built 2026-11-27, rebuilt 2026-11-29: 60.082 cm³, 43.3 g of oak, one body, 104.3 × 85.1 × 19.5. Every column through it is one run of wood, so it cuts in two setups. **Settled by the seventh pass:** the servo corners (they were mostly thin slots; 16 reliefs, 136.4 mm³) and the knife edge round the eye's opening (the opening is cut 0.70 bigger, so the edge is 1.23 mm at the least; a pick, `OPENING_RELIEF`). **Still open:** the lid troughs at the brow end leave about 0.23 mm to the upper lid and 0.30 to the lower with the T14 ball, where 0.4 was asked of moving parts, and moving their end walls is the eye project's call; a second length of oak (at least 120 mm); and no CAM yet ([`front-milling.md`](front-milling.md) is the plan). The eye project has still not answered `request-to-eye-session.md`, and its part 3 predates all of this. |
| Pockets for suns and moons "a little bit thicker" | "make the pocket a little bit thicker" | `PLATE_WOOD_T` in the master; depths in `crest_layout.py` | done one way; needs Kai's eye | Read as "more material": the face stands at z 19.5. Pocket depths are unchanged. The earlier "4.0 mm of wood under the star" was before the star went up 1.5 mm on 2026-11-29, and has not been read again. The rim under the star is 2.0 now, was 0.5. [`crest-smoothing.md`](crest-smoothing.md) has what deeper pockets or more clearance would cost. Between a pocket and a counterbore there is 2.11 mm at the least (3.05 on the green moon's side). |
| Smooth the green moon outline | "smooth the green moon" | `hardware/cad/master/tools/crest_layout.py`, [`crest-smoothing.md`](crest-smoothing.md) | done in the model | The dents were in the tracing. The outline now only ever moves outward, so the real stone still fits; pocket 19.35 x 32.25. The moons moved with the star on 2026-11-29. |
| Eye pivot "completely printed rather than half printed, half machined" | "have the whole be completely printed rather than half printed, half machined" | `eye_pivot_block (PROPOSAL)`, two pockets in `eye_front (PROPOSAL)`; [`eye-pivot.md`](eye-pivot.md), `eye_pivot.json` | built as a proposal; needs Kai's eye | **Corrected reading (2026-11-27):** he meant the pivot bores. They sit on the joint between the machined front and the printed cover, half in each. The first reading, a printed ring with a wooden plate over the block, was wrong. **Built 2026-11-29:** a printed block, part of the cover, rises round the M3 at the brow tip (131.7 mm³ as designed, 121.6 new to the cover). The wood has a pocket for it and a relief over the stub's journal, 179.6 mm³ in all, cut with the 1/8 in flat. The block's two inboard corners are rounded R1.5, because the pocket's square corners would have fouled it; the fix passed its check. **Open:** the brow tip's end face then shows printed cover up to 4.2 mm tall under 1.85 mm of oak, and the stub is held toward the face only by its M3. The block is a proposal: the eye project's cover would have to change, as listed in `cover_changes` in `eye_pivot.json`. |
| Bring the eye back, lower it, use the head's curvature | "bring the eye back a little bit" | `Eye.yf0`, `EYE_Z0` (8), the saddle; [`eye-back.md`](eye-back.md); the centre electrode's pad in `headband.py` | master half done in the model; headband half in `headband.py`; needs Kai's word | **Corrected reading (2026-11-27):** an instruction, not a question. The centre electrode (`pod_bias`) is fixed, so its pivot hardware goes. **Built 2026-11-29:** the eye is 3.3 mm further back, `Eye.yf0` 108.0 (was 111.3), centre at y 123.89 (was 127.19). The pad is clamped flat under the saddle: notch 17.4 wide, closed at the top, a 3 × 1 groove for the lead, no centre bolt, roof 2.0. The boss that stood 1.0 above the pad is gone in `headband.py`, and since the 2026-12-01 re-import in the headband's Fusion document too. The electrode and its spring do not change. Lowering `EYE_Z0` does not bring the eye back and leaning it gains little, so `EYE_Z0` 8 and `EYE_TILT` 0 stay. **Open:** the gap behind the board hatch is about 8 mm (7.94 by calculation, not measured in Fusion). Is that enough for the loom? The fallback keeps cap-head bolts and a 3.0 roof. |
| Bolts sit below the hub covers, "or at least one of them" | "have the bolts sit below the caps, the hub covers" | `hub_cover_L/R`, `HUB_HIDDEN` | done in the model | The inner bolt each side now stops under the wood (M3 x 12, 3.6 mm of wood over its head); the outer one still comes through, counterbored flush. Each cover shows one bolt and has a clear face, which now carries the engraving. |
| A couple of bolts round the eye's rim after all | "at least a couple around the rim of the eye" | `PADS_KEPT` in the plate script; eye project | done in the model; needs Kai's eye | 2026-11-27: two real M2.5 x 10 screws on the rim at 130 and 230 degrees, into the back cover, and all twelve pads filled. Six screws in all, three a side (master README, "The screws"). Since 2026-11-29 their holes are Ø3.2, so that the 1/8 in cutter drills them from one side. **Open:** read strictly, as "2.25 past the hole's edge", only the two shoulder screws pass; the top corners have 3.73 of 3.85 and the rim 3.18. Read as "2.25 from the axis", all six pass once the cover loses v63's old pilots. The cover's pilots are the eye project's change. |
| Countersink the bolts | "countersink the bolts as well" | several parts | partly done; needs Kai's decision | **Countersunk now:** the two band bolts in the saddle (M3 x 8, flush with the skin; built in the master), and the headband's covers and pad caps (a 90 degree countersink to 6.4 across, M3 x 12; built in `headband.py`, and in the headband's Fusion document since 2026-12-01: the A covers and `pad_cap_v4`, not `pad_cap_centre`). **Not countersunk:** the hub-cover bolts and the eye front's six screws, which are counterbored. Near the rim's edge a countersink in wood splits sooner. Ask whether he means those, or the stone-ring screws. |
| Wings to be added, place unknown | "there's going to be some wings to add in somewhere" | nothing; not modelled, nothing reserved | needs Kai's decision | Keep any part that touches the hub or band top unmachined until the wing mount is known. |

### Hub covers

| Request | Kai's words | Touches | Class | Next step |
|---|---|---|---|---|
| Chamfer the hub covers | "should be chamfered or something" | `hub_cover_L/R`; `HUB_CHAMFER` | done in the model; test cut first | 1.50 mm, within T3's 1.54 mm. The 2026-11-29 build logged chamfer 1.50 on 6 edges, so it did not halve itself. Six edges is the whole outer loop of the front face (`_hub_chamfer()` takes every edge of it): the top, bottom and outer edges and also the eye-side nose arc, the 0.4 mm step and the flank. So the eye-side edge is chamfered too. An older note here said it was square; the code and the build log say otherwise. Cut one on an offcut before the real wood. |
| A little engraving on them | "maybe have a little engraving there" | `graphics/engravings/` | done in the model; test cut first | Design A ("Bold (A)", Kai, 2026-11-27): a crescent and star, 0.40 deep, cut after the chamfer, 19.2 mm³ on each cover. Cut a test on an offcut before the real wood. |

### Arms

| Request | Kai's words | Touches | Class | Next step |
|---|---|---|---|---|
| Thicker arms | "make the arms thicker again. Like I want fairly thick arms" | `ARM_T` in master | done in the model; the number is a pick | 4 mm, from 2: 8.0 and 9.6 g each, and about four times as hard to bend at the waist. The tab recesses, hub hoods, LED positions and cradle screws (now M2 x 16) follow. Twenty passes on the Z1 where 2 mm was ten. Say if 3 or 5 is what "fairly thick" meant. |
| Each arm engraved with its tarot suit | "each of the engraved arms has the suit that it's corresponding to" | `build_arm()` reading `engravings/design_A.json`; `graphics/engravings/` | done in the model as a pick; needs Kai's decision | **Built 2026-11-29**, 0.45 deep on the front face, islands (odd nesting count) not cut: straight R swords (7 outlines, 2 islands, 13.7 mm³), straight L cups (10, 5, 17.1), diagonal R wands (18, 9, 25.7), diagonal L pentacles (47, 27, 41.4). **Open:** which suit goes on which arm is a pick, and which stone sits on which arm is still a guess in the master (`ARMS`: green on straight R, yellow on straight L, pink on diagonal R, gray on diagonal L). The firmware ties a suit to an LED channel, not to a stone colour. |

### Headband, springs, caps and cover plates

**The covers, pad caps, groove, rebates and fixed centre pod are built in `headband.py`.** Since 2026-12-01 they are in the headband's Fusion document too: re-imported on Kai's word (A covers, the 4.3 cap, `_petg_dry` arms with sewing holes, boss-less `pod_bias`) and saved. Each row says what is built. Two things are not: the engravings on the cover plates (not started) and the cutting of any cover (nothing cut). `headband/docs/next-pass.md` has "Built 2026-11-27" and "Fixes, 2026-11-28".

| Request | Kai's words | Touches | Class | Next step |
|---|---|---|---|---|
| Worried the springs are too flimsy | "really worried about those springs" | headband: forked springs, README "The springs are forked"; arm material suffix | sliced; test print or read first | Forked springs were never printed and the force has never been read off a scale. Analysis is in `headband/docs/next-pass.md`. Keep the `_petg` geometry in PLA as deliberate (dry-electrode choice). The dry-spring plates are sliced, not sent to the printer, both with sewing holes: `headband/print/v4_arms_dry_petg_a1` (the plan: the `_petg_dry` arms in PETG with `pod_bias_petg`, 1 h 35 m) or `v4_arms_dry_pla_a1` (six `_petg` arms in PLA with `pod_bias_pla`, 1 h 22 m), plus `v4_band_long_pla_a1` for the band (58 m). The PLA plate's mix is Kai's call. The one-plate `v4_long_full_dry_pla_a1` is retired to `print/superseded/`. The centre spring's force is unchanged by the fixed mount (1.252 N at 3 mm). |
| Easier to attach, or pattern for, fabric on the printed band not covered by wood | "add fabric to where the printed band that isn't covered by wood is" | headband; the arches | built in `headband.py` (tuck rebates); patterns in progress | Each cover has a fabric tuck rebate, 0.6 deep and 4 mm long, inside the channel at both ends, and a hood kerf, 1.0 wide and 2.0 deep for T5, with a 2.0 lip below. Cord and fabric sizes were not chosen or tested. Patterns and attachment points: `next-pass.md`. Context: the arches have 68.5 mm per side in two clean runs of about 34 mm, and leather there costs 1.04 x stiffness. |
| Covers for the electrode springs, flexible material, places to fasten it; caps may get taller | "easier to cover them in fabric" | headband caps / cover plates | built in `headband.py` | The pad cap is 4.3 thick, was 3. The cap over the fixed centre pod is 5.3 (`pad_cap_centre`). Raising the caps was fine by Kai. |
| Thicken the cover plates for the electrodes | "probably thicken the cover plates" | wood covers: roof `WOOD_T` 8.3, was 7.0 | built in `headband.py` | 4.3 of wood over each boss. Bolts are M3 x 12 countersunk; an M3 x 14 would stand 1.9 mm proud, so the first ask was too long. Kai should confirm the bolt. He wavered ("actually, maybe it's okay"). plate1's heads stand 0.3 to 0.4 proud because its bolts lean; a wider countersink there is Kai's call. |
| Engravings on cover plates, with the Carvera tool library | "engravings as well that can be done with our tool library" | `graphics/engravings/` | not started | The covers had to be rebuilt first, and they are, in `headband.py`. `engravings/depthmaps.py` still draws the old plates. T2 (30 degree engraver) and T14 (tapered ball, R0.5) are the tools. |
| Electrode pivots; no bottom walls, capped top | "pivot the electrode, so have none of the walls at the bottom. And just have a very capped up top" | headband: wood covers, arm pod, pad cap | built in `headband.py` as a reading; needs Kai's eye | Read as: the cover is an L, a roof and a top flange that runs unbroken over every arm, with nothing below the band, and a 26 mm notch (`WOOD_PIVOT_NOTCH`). The arms turn at least 23 degrees under it in 3D: pod_forehead 25.8, arm_rim 38.8, pod_bias 23.6 (measured before the centre pod was fixed; it no longer turns), arm_mastoid 23.4. The pad cap is clamped by the bolt and not glued, so an arm can be re-aimed from outside. Confirm that this is what "capped up top" meant. |
| Caps for the springs will be machinable | "the caps for the springs are going to be machinable. That should be fine" | `pad_cap`, `pad_cap_centre` | built in `headband.py`; test cap first | The part is the round pad cap: six at 4.3 and one at 5.3 for the centre, all on M3 x 12 countersunk. The wooden covers are the other machinable part. Mill one test pad cap first, to see how the countersink behaves in the chosen hardwood. Confirm that these are the caps he meant. |
| Wire channels in the headband, maybe through the caps | "some channels for wires in the headband somewhere" | headband; was a 2.0 mm lead-through on each arm plus `cable_clip` | built in `headband.py` (lead groove); needs the lead measured | A groove 1.8 deep and 4.8 tall in each cover, at band z 3.9 to 8.7, cut with T15. It is built for three 1.5 mm leads, and the lead's diameter is **not measured**. He doubts the old snap-on clips. The master's wiring (five wires to J24) is not drawn. |
| Covers not machined yet | "what can kind of be machined now" | wood covers exist only as STLs | test cut or print first | No stock chosen and no process; curved, so 3D work, not a plug cutter. The stock is 15.3, 14.3 and 12.3 mm deep along the milling axis. One test pad cap, then one test cover, before the set. The short band has its own plate1 cover, `wood_plate1_short_R/L`. |

### Fabric, wiring

Covered above (fabric on the band, covers for springs, wire channels). No separate requests.

### Ear electrodes

| Request | Kai's words | Touches | Class | Next step |
|---|---|---|---|---|
| Print the earpieces as a test first | "the earpieces, I think we need to print them as a test first" | `hardware/cad/ear_cap/ear_cap.py` | test cut or print first | The tapered L and R caps were on the second test plate (`../../test_plate/`). Kai, 2026-11-27, after the star and moons: "the other ones fitted well", read as the yellow holder and both caps. Confirm the caps were meant before calling them done. |
| A better design for the ear caps later | "a cooler design for the ear caps in a bit when they're fully verified" | same | question, open | Parked until the fit is verified. |
| A dock or clip for the ear electrode | "a little dock or something, like a little clip thing" | `hardware/cad/ear_dock/` | built; four defects; needs the clip's hinge measured | One printed PLA part, 38.3 x 31.5 x 15.2 mm, 6.15 cm³, about 7.6 g. It snaps onto the band's elastic anchor at the left end of the long band, so nothing on the band, the covers or the cap changes. **Where it lives is answered: on the band.** The check found four defects, not fixed: the lower front finger hits the mastoid arm when it turns; the lower lip reaches the scalp; the hold depends on where the clip's hinge is, which nobody has measured; the lip bends across the layer lines at a square corner. It needs a redesign and one measurement from Kai: the clip's closed jaw gap, how far it opens, and where its hinge is. Not printed, not in the master. |

### Stones and their caps

| Request | Kai's words | Touches | Class | Next step |
|---|---|---|---|---|
| Doubts about the stone caps; does the end cap need to be wood | "does the end cap need to be wood?" | master `stone_*`: cradle, LED cap (white), wooden Ø28 x 10 cover | needs Kai's decision | The wood cover is chosen to hide the white plastic and carry the wire slot, not because anything needs it. Which "cap" he means is unclear. The cup itself is no longer a stand-in: since 2026-11-29 it is the printed carriage that was tried on the test plates (from `stone_seats.json`). "Purple" is taken as the pink stone, by elimination. |
| "How likely is it for me to change the caps for the stone stuff" | "I don't know how I feel about the caps actually" | same | needs Kai's decision | Hold the LED cap and the wooden cover; they are stand-ins and are unchanged. The cups carry the tried seats. |
| LEDs laid horizontally (or "sort of vertically") | "put the LEDs horizontally as well, sort of vertically" | stone cap, `LED_BASE_Z` | needs Kai's decision | He gave both. Upright is the current design; sideways saves about 2 mm of depth and loses roughly half the light (an estimate, not a measurement). |

### Pendant

| Request | Kai's words | Touches | Class | Next step |
|---|---|---|---|---|
| Milled hardwood top/front, printed bottom/back | "I'll just print the bottom half of it. I just want the top half to be machined" | `hardware/cad/pendant/` | machine now, as a test | Three programs are in `hardware/cad/pendant/nc/`, checked against the model but never run. The first shell in an offcut is the fit test for the module, whose dimensions are still unmeasured. His first thought was to machine the back too ("I could machine it out of actually no"): the second is the decision. |
| Inset panels 2 mm deep, for aluminium plates later | "the inset on the pendant could do with being 2 millimeters deep" | `pendant.py` | done in the model | Panels are 2.0 deep in a face thickened to 3.5 mm, so the floor under them is still 1.5. The case is 12.3 mm thick and the glass sits 4.65 mm back from the face. |

### Beads

| Request | Kai's words | Touches | Class | Next step |
|---|---|---|---|---|
| Machined necklace beads; test pair first, wooden spacers | "2 test ones. We can put spaces in as wooden" | `hardware/cad/beads/` | in progress | He has 60 cm of stock. The test pair is modelled in `hardware/cad/beads/` and uses 26.5 mm of tube. Makera's 4th axis module takes 80 mm diameter by 150 mm long (sources in the beads README); the Z1 machine definition in `~/.claude/skills/opencamlib-cam/carvera-z1/` is still 3-axis. Suns and the Wheel of Fortune: "I don't quite get the vision". |

### Test pieces

| Request | Kai's words | Touches | Class | Next step |
|---|---|---|---|---|
| One test plate: separate pockets for star and moons, tapered earpieces | "a plate with a lot of the tests kind of combined" | `../../test_plate/`, `crest_layout.py`, `ear_cap.py` | done in the model | **v12 printed and read** (Kai, 2026-11-26). Purple, grey, white moon and green fit. Yellow "a little bit" too loose. The green moon needs smoothing and pointy horns. The star sat on its pocket, not in it. **Second plate printed and read** (Kai, 2026-11-27): "the smallest star pocket" (the 1.07x ring) fit; "the moons that were part of the overall moon mount shape was best" (the plaque's); "the other ones fitted well". Set in the master the same day: `STAR_SCALE` 1.07, `HORN` 1.0 on the green moon, `STONES["yellow"]` (21.6, 26.5). The screws moved to make room (master README, "The screws"). The stones' traced seats from these plates were brought into the master on 2026-11-29. |
| Engravings as depth maps first | "the engravings to be done as depth maps first" | `graphics/engravings/` | depth maps done; arms and hub covers cut in the model; cut a test on an offcut | Design A is chosen. The arms and hub covers are in the model as outlines. The cover plates are not started. Cut one on an offcut. |
| Which things can be machined vs test printed | "what can kind of be machined now" | this file | question, answered | See the section below. |
| Mill tests in hardwood offcuts instead of printing | "I might just go straight into milling stuff" | the Z1 | machine now | Used as the default in the section below. |

### Asked on 2026-11-29

| what | his words | where | state |
|---|---|---|---|
| The front's overhang through the material | "you still havent remade the front properly", "I just want the overhang to go all the way through the material" | `frontplate` `through`; master README, "Through" | built, unsaved |
| No step between the plate and the eye's ring | "I want it to not be stepped", "Yeah, smooth it out again. But yeah, that's what I meant" | `frontplate` `smooth`, `software/utilities/front_smooth.py`; master README, "Smooth" | built, unsaved; read as the face step and the outline kink both |
| Band caps with cooler shapes, not rectangles, not stepped | "I also want the band caps to not be just rectangles", "I want it to not be stepped", "yeah so the caps need to have cooler shaps" | read as the hub covers and the band's wooden covers; options in `caps-options.png`, `docs/cap-shapes.md` | hub covers: shape A (corona arc) built in the master, unsaved (README, "Shape A, the corona arc"). Band covers: shape E (crown points) built in `headband/headband.py` (`WOOD_SHAPE`), the seven STLs regenerated, `cover_check.py` clean; plate1 4.62 from the saddle's lobe; the hood kerf open at the back end of each cover. ~~The headband's Fusion document keeps the old ones until a re-import, which needs his word to save~~ (headband `docs/next-pass.md`, "Built 2026-11-29: band covers E"). Since 2026-12-01 the band covers are shape A (E before), re-imported into the headband's Fusion document and saved on his word. Both picks are the design agent's, his to overrule from the sheet |
| The eye further back | "is there also no way for the eye assembly to be pushed a bit further back" | `docs/eye-back-2.md`, `docs/eye-back-2-check.md`; master README, "The pocket" | built 2026-11-29, unsaved, after he said "yes 5mm is fine feel free to move stuff back": the pocket, 2.35 mm further back (eye centre 121.54, apex about 141.5), 5.28 mm behind the hatch. `check` clean; `meshcheck` only the old pod in the linked headband v8 (0 since the 2026-12-01 re-import) |

## What can be machined now, and what needs a test first

The Z1 has a 1/8 in collet only, a 3.175 mm cutter at the largest, 1200 mm/min, no probe (`~/.claude/skills/opencamlib-cam/carvera-z1/docs/handoff.md`). Anything with an inside corner will come off at R1.6. No probe means a nested second setup. Tools that do not fit: T17, T18, T19.

**Nothing in the master is final**: the eye height and tilt, hub cover geometry, arm thickness, the LED cap and wooden cover, and wings are all open. So:

- **Machine now** (if at all): flat or simple parts whose interfaces are fixed. The 7 pad caps are now countersunk, 4.3 thick (5.3 at the centre) and clamped by a bolt, so a test cap comes first (see the headband rows).
- **Test cut in offcut hardwood first**, none of it a final part: hub cover chamfer and engraving; arm engraving (design A, 0.45 deep); the pocket test plate for star and moons; the wooden LED cover (LED orientation undecided); the curved covers (stock and process not chosen); the ear caps (thin walls, 0.15 mm fit); the oak edge round the eye's opening (1.23 mm, a judgement for oak).
- **Hold until a decision**: arms (which suit goes where), anything touching the hub (wings), the LED cap and wooden cover (explicitly provisional).
- **The wooden front:** wood is decided and the plan is written ([`front-milling.md`](front-milling.md)), but there is no CAM and no test cut. It needs a second length of oak, at least 120 mm.
- **Pendant front shell: machine now, as a test.** The programs are ready. Module dimensions are unmeasured, so the first shell in an offcut is the fit test, not the keeper.

## Questions he asked, answered from the docs

**"When I move the electrodes, am I moving the cap as well?"** It depends which move and which cap; `hardware/cad/headband/docs/next-pass.md`, section 1, has the table and the function names. Since the seventh pass the answer for the pad cap has changed.

- Sliding the electrode along its slot moves only the snap. No cap or cover moves.
- The round `pad_cap` was glued to the arm's boss, so it had to come off before the arm could be re-aimed. In `headband.py` it is now clamped by the arm's own bolt and is countersunk, so the arm can be re-aimed from outside. This is built in `headband.py`, and since 2026-12-01 the 4.3 mm cap is in the headband's Fusion document too (hidden, as `pad_cap_v4`).
- The wooden cover never moves with the arm. The cover is now an L with a 26 mm notch, and every arm turns at least 23 degrees either way before it meets the cover.

**"Can the electrode pivot?"** The arm pivots on its one bolt. The electrode itself has no joint; it can only rock by twisting its spring. With the 26 mm notch built in `headband.py`, the arms turn at least 23 degrees (pod_forehead 25.8, arm_rim 38.8, pod_bias 23.6, arm_mastoid 23.4). The centre electrode, `pod_bias`, is now fixed and does not turn.

**"Are the springs too flimsy?"** Not for lack of force, by the numbers: the dry build gives 0.8 to 2.2 N at 3 mm, against a target of 1 to 1.5 N. Three things are real: the old sliced whole-band plate (`v4_long_full_pla_a1`, now retired) carries the `_pla` arms, which are the softer set at about 0.5 to 0.8 N, and its replacements are sliced: `v4_arms_dry_petg_a1` or `v4_arms_dry_pla_a1` (both re-sliced with sewing holes on 2026-12-01) plus `v4_band_long_pla_a1` (the one-plate `v4_long_full_dry_pla_a1` came first and is retired); the two short pods run at 28 to 56 MPa in PLA, so their force will relax over hours on the head; and the electrode rocks easily. None of it has been measured: a kitchen-scale reading and a 24-hour hold are still the only real test. Details and the levers are in `next-pass.md`, section 2.

**"Is there a way to bring the eye back / lower it?"** Yes, back: done on 2026-11-29, 3.3 mm, by fixing the centre electrode (see the table above). Lowering does not bring it back. Eye height stays `EYE_Z0` = 8; 0 puts the rim over the brows (14 mm above the canthus line), 12 is 26.3 mm (master README, "Where the eye sits"). The cost is the gap behind the board hatch, now about 8 mm (7.94 by calculation).

**"Can the bolts sit below the hub covers?"** Partly done: master README, "The wooden hub covers" (flush Ø6.5 x 3.2 counterbores; the inner bolt under the wood).

**"Can the pocket be a little thicker?"** The star's floor is already 1.5 mm. Source: master README, "The eye's front plate".

**"Could I change the cover plates' thickness?"** Done in `headband.py`: `WOOD_T` is 8.3, with 4.3 of wood over each boss. The bolt is an M3 x 12 countersunk, not the M3 x 14 first asked for (the headband README, "The covers, as built", was updated on 2026-11-29 and says the same).

**"Where do wires go now?"** In `headband.py`, a lead groove in each cover, 1.8 deep and 4.8 tall, built for three 1.5 mm leads that nobody has measured. The old 2.0 mm lead-through on each arm and `cable_clip` remain. The master's wiring is not drawn (master handoff, "Open, technical").

**"Fourth axis space for the beads?"** 80 mm diameter by 150 mm long, per Makera (cited in `hardware/cad/beads/README.md`). Whether Kai owns the module is not recorded, and `~/.claude/skills/opencamlib-cam/carvera-z1/Carvera Z1.mch` has no rotary axis yet.

## Things in his list already done or contradicted by the docs

- Hub cover bolt heads are already counterbored flush (above).
- "Four bolts for the top cap": the plate has four shell screws; `PADS_KEPT` exists to put some back.
- "Make the arms thicker again": no earlier thicker version is recorded.
- The headband README's Wiring section still described a 3.2 mm strain-relief hole per arm when this file was written; the arms section said that hole is gone (2.0 mm lead-through instead). This file has not checked whether that was fixed.
- The ear cap README's "Known limits" said the cap has never been printed, while its "After the first print" section said the ladder printed and 0.15 mm fits. Only the new tapered caps are unprinted. Not rechecked here.
- "Add engraving to the hub covers": it was in the master's list as sharp-edged, unengraved. It is engraved now (design A).
- The headband handoff says the "elastic anchor" and silicone ledge are open or never built; no conflict, just open.

## Low-hanging fruit, in order

1. Cut an engraving depth-map test on a hardwood offcut with T2 and T14 (from `graphics/engravings/`).
2. Cut a chamfer test on an offcut with T3 (90 degree) to choose the hub cover edge.
3. ~~Read the stone fit off the two test plates and set it in the master~~ Done 2026-11-27, and the traced seats were brought across on 2026-11-29. A milled pocket in wood can come later, as a check on the cutter rather than the stones.
4. Look at the seventh pass in the master and say what is wrong with it: the eye 3.3 mm further back, the one-piece wooden front with its reliefs and enlarged opening, the printed pivot block, the engraved arms and hub covers, the traced stone seats.
5. Mill one test pad cap, then one test cover (headband rows).
6. ~~Look at the one-piece wooden front, its six screws and the 4 mm arms~~ Folded into item 4.
7. Cut the pendant's first shell in an offcut and bolt the module into it.
8. ~~Read the as-built front with the offline tools~~ Done 2026-11-29 (`pass7/BUILT.md`, "As-built check"). Only the fine 0.02 mm pass is still open: it could not run on a built front.
9. Fix the stale Wiring paragraph in the headband README (3.2 mm hole), and the stale "never been printed" line in `ear_cap/README.md`, if they are still stale.

## Decisions only Kai can make

- ~~Is a wooden plate on a printed frame what you meant?~~ No: one wooden piece (2026-11-26). ~~What "the pivot completely printed" referred to~~ Answered 2026-11-27: the pivot bores. Built as a proposal; still open: is 4.2 mm of printed cover under 1.85 mm of oak at the brow tip all right?
- ~~Save the master~~ (saved 2026-11-29, queued as version 8). ~~Save it again?~~ Saved 2026-12-01 at his word, the headband link move included (queued as version 9). ~~Save the headband's Fusion document as a new version.~~ Saved 2026-12-01 at his word.
- ~~Should the centre electrode become a fixed, flat mount so the eye can come back?~~ Yes, it was an instruction (2026-11-27), and it is built. Still open: is about 8 mm behind the board hatch enough for the loom and the strap?
- Is 4 mm the arm thickness, and which suit goes on which arm (and which stone)?
- Which "cap" does he mean: wooden LED cover, pad cap, or a new spring cap?
- Is the cover the arm pivots under, an L with a 26 mm notch, what "capped up top" meant?
- LEDs upright or sideways?
- Are the six front screws where he wants them, which reading of the 2.25 mm rule (from the axis, or past the hole's edge), and which bolts to countersink?
- The opening 0.7 mm bigger, the star 1.5 mm higher and Ø3.2 screw holes: built as picks, each one line to undo.
- The lid troughs at the brow end: accept about 0.23 and 0.30 mm to the lids, or move the end walls (the eye project's call).
- Bolt length for the covers and pad caps (M3 x 12), plate1's proud heads, the lead's diameter, and the dry-spring mix.
- Where the ear clip's hinge is, and how far the jaws open. The dock cannot be finished without it. (Where the dock lives is answered: on the band.)
- Where the wings mount (blocks hub work).
- Whether to resend `request-to-eye-session.md` (parts 1 to 3) to the eye project.
