# Kai, 2026-12-01 (second list): dictated, verbatim

> Okay, so I want you to chamfer the front plate of the eye. I want to have engravings on the other caps,
> not just the hub caps, like proper detailed ones. You can make them a bit taller even still. I want to I
> don't know. Yeah, it's looking quite good. Chamfer the hubs instead of filleting, and yeah, I think you
> have made the tops of the things a bit bigger. And yeah. Oh, so the offline, it's still offline. Hang on,
> I'm gonna reopen Fusion so it comes back online. Pirate. Yeah, applied the stuff. Fusion's open now. It
> should be, the MCP should just be automatically running. I've switched to working online, so you should
> be able to do it.

Context: said after the master and the headband document were saved offline (queued as versions 9),
looking at the master with the band covers A, the `_petg_dry` arms and the hub covers A.

## Each line, and the reading built

| # | his words | reading | where |
|---|---|---|---|
| 1 | "chamfer the front plate of the eye" | The one-piece wooden front's outer face edge becomes a chamfer, not a round. The outline seen from the front stays, so the back cover's skirt still matches. | master, `frontplate` |
| 2 | "engravings on the other caps, not just the hub caps, like proper detailed ones" | Detailed engravings on the band's wooden covers (plate1, plate2, plate1_short, keystone), proposed as depth-map pictures first, as every engraving has been. Nothing is cut into a model until he picks. | headband covers; pictures first |
| 3 | "You can make them a bit taller even still" ... "I think you have made the tops of the things a bit bigger" | The band covers stand taller: more rise in shape A's top arc. Clearances to the hub covers, the saddle and the ear dock's zone are re-checked. Done before line 2's pictures, so the engravings are drawn on the final faces. | headband `headband.py` |
| 4 | "Chamfer the hubs instead of filleting" | The hub covers' rounded edges become chamfers. The outline (shape A, the corona arc) stays. | master, `hubcovers` |
| 5 | "I'm gonna reopen Fusion so it comes back online ... I've switched to working online" | Check the queued saves uploaded (master v9, headband v9) and the documents reopened as saved, before building anything. | Fusion |

## Status

| # | status |
|---|---|
| 1 | Built in the master, unsaved: 1.5 on the plate's outline, 0.78 on the shoulders and the ring (capped by the ring's lower counterbores, 1.08 from its edge). The plate's traced wall was swapped for a smooth one first. Seven tiny corner pieces stay square. README, "Chamfered front". |
| 2 | Three families drawn as depth maps on the taller covers, each checked for millability: rays (minor defects), star chart (blocking: its beaded frame comes 0.70 from the rolls against the 0.8 rule, and the pixel opening takes 0.07 to 0.13 off each star's depth), lattice (minor defects, nothing blocking). Sheet: [`../../engravings/band_covers_sheet_2026-12-01.png`](../../engravings/band_covers_sheet_2026-12-01.png); engravings README, "Band covers, 2026-12-01: three proposals". All three cut into the 1.64 mm skin over the lead groove and leave 0.95 to 1.04; whichever is picked gets cut shallower there to leave at least 1.2 (my default; no earlier rule found). On 2026-12-02 Kai picked the star chart "without any kind of border": redrawn with no frame, beads or bolt ticks, at least 1.26 of wood left everywhere, every check passing. Sheet: [`../../engravings/band_stars_borderless_sheet.png`](../../engravings/band_stars_borderless_sheet.png). At "Yes, into CAD" it was cut into all seven covers' CAD files (every check passing) and re-imported into `EEG Headband v1` and saved at "Yes, save both" (headband v11, master v12 linking it); programs for the four long-band covers, with the front and hub covers, are in `../mill_block1/`. Nothing cut. |
| 3 | Built in `headband.py`: `WOOD_ARC_LIFT = 2.0`, each cover's arc 2.0 higher (plate1's peak z 17.5, plate2's rise 3.11, now R 33). Anchor ends and every clearance unchanged; verified by a second agent byte for byte. Picture: `headband/docs/next-pass/covers_A_taller_2026-12-01.png`; headband next-pass.md, "Built 2026-12-01: taller band covers". Not yet in `EEG Headband v1` (re-import needs Kai's word). |
| 4 | Built in the master, unsaved: 1.5 all round (Fusion refused 2.0 and mixed sizes on the tangent edges); the crescent and star re-cut. README, "Chamfered hubs". |
| 5 | Checked: Fusion online, master v9 linking headband v9, both clean. |

## Follow-up, the same evening: dictated, verbatim

> Yeah, really important and safe. Also with the electrode cover, the ear electrode covers, the taper goes
> the other way. Like it tapers, but it's tapering the wrong way right now. So do it the other way.

Said in answer to "Shall I re-import the taller covers into the headband file and save both documents?",
after the report with the engraving sheet. No engraving family was named.

| # | his words | reading | status |
|---|---|---|---|
| 6 | "Yeah, really important and safe" | Dictation of "Yeah, re-import and save": re-import the taller covers into `EEG Headband v1`, save it, move the master's link, save the master. | Re-imported (seven covers and `assembly_v4`, boxes exact, timeline unchanged), **not saved**: the save was refused as not clearly asked for. Kai then said "Yes, save both" (2026-12-02). The first saves stalled in Fusion and the re-import was lost when Fusion quit. Done again after the restart and **saved**: headband v10, master v11 linking it (`looks` re-run, `meshcheck` 0). |
| 7 | "the ear electrode covers, the taper goes the other way" | The ear-clip electrode's thick end is the tail, not the head: the swap `ear_cap/README.md` had listed as an open assumption. Taper still on the back face only, fit 0.15, wire notch where it was. | Built in `ear_cap/` (T_HEAD 3.5, T_TAIL 5.0; the code now works either way round), checked by two agents; STLs, STEPs, previews, the ear dock rerun, and a two-cap plate sliced (`ear_cap/print/ear_caps_LR_pla_a1.3mf`, 14 min 43 s, 2.37 g; not sent). Re-imported into the master (master README, "Ear caps (2026-12-01)"); saved in master v10 and v11. |
