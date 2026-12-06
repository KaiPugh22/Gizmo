# Kai, 2026-12-01: dictated list, verbatim

> The arms, I'll do pet-g for. But yeah, so this is ready. This has got all the like right mounting stuff.
> So I'll probably print that in a bit. But while I do that, can you make the back of the eye mechanism
> like match the front bit, if that makes sense? Like first off, get rid of the old front frames and stuff,
> make the back frame match the new front cover that we've built, the new proposed front cover in terms of
> like profile and stuff. And I really like the new hub covers. If you could do that, something more like
> that, but for the other caps along the band, that would be really good, I think. Can you also try and
> make it easy for me to cover the electrode arms up with something in the future like fabric, or just like
> add the holes that are needed and stuff? And also, yes, I can see that there's that slot that I can use
> for routing cables through. That's also good. What else? Yeah, the stones are looking cool. Maybe for,
> yeah, actually, yeah, the stones are looking cool. I think those are the biggest things that need to be
> done for now. Yeah, you've got quite a lot of wires going out of stuff. That's cool. The silicon stuff's in
> place. The elastic band stuff's in place. Are you sure that the eye is as far back as it can go? You can
> like edit the band a bit, and you can make it conform a bit more to like a forehead shape. Although I
> actually don't really worry too much about that. This is probably good as is. And yeah, the engravings are
> applied. I feel like the hub, the stone caps, the wooden stone caps are like too thick. That like they can
> kind of, you could make it so they kind of go around the plastic bit of of it, or something. Something
> needs doing there, I think. Oh, but I guess it is holding the LEDs. So yeah, maybe make it a bit thinner
> for the LEDs. Also, the LEDs can be done like, I mean, I guess that probably is the best way to do it,
> actually, the way that it's been done with the LEDs. And make sure to make the jaw, can you make the jaws
> of the stones a bit bigger? So I can like kind of bend them inwards if I need to. And yeah.

Context: he said it while looking at the master in Fusion, just after the headband's print plates were
fixed. The headband's Fusion document (linked into the master) was then still the old version 8, so the
band covers he saw there were the old plain ones, not shape E. The A covers were re-imported later that
day (status row 4).

## Each line, and the reading built

| # | his words | reading | where |
|---|---|---|---|
| 1 | "The arms, I'll do pet-g for." | Print the arms in PETG. For dry electrodes in PETG the right geometry is the `_petg_dry` set (the `_petg` set in PETG is the soft wet sizing). Re-slice the arms plate in PETG with `_petg_dry`. | headband `print/` |
| 2 | "get rid of the old front frames and stuff" | Delete whatever earlier front-frame components and copies are still in the master, keeping only the one-piece wooden front. | master, Fusion |
| 3 | "make the back frame match the new front cover ... in terms of like profile" | The eye's printed back cover is copied into the master as a proposal (the eye project is not edited) and grown so its outline follows the wooden front's outline, with no step where the front overhangs it today. | master |
| 4 | "I really like the new hub covers ... something more like that, but for the other caps along the band" | The band's wooden covers take the hub covers' language instead of the crown points: a flat face with rolled edges, outlines from arcs and radii, rounded corners. | headband `headband.py` |
| 5 | "make it easy for me to cover the electrode arms up with something in the future like fabric, or just like add the holes that are needed" | Stitch or lacing holes in the arms' rigid parts (never the springs), so a fabric sleeve can be sewn or laced on later. | headband `headband.py` |
| 6 | "that slot that I can use for routing cables through. That's also good." | No change. | |
| 7 | "Are you sure that the eye is as far back as it can go? ... This is probably good as is." | Answered, no change: what binds at 2.35, and what further back would cost. | reply |
| 8 | "the wooden stone caps are like too thick ... go around the plastic bit ... maybe make it a bit thinner for the LEDs" | The wooden LED cover behind each stone becomes thinner, wrapping round the printed LED cap instead of stacking behind it, still housing the LED. The LED arrangement stays. | master |
| 9 | "make the jaws of the stones a bit bigger? So I can like kind of bend them inwards" | The stone cradles' prongs stand taller, so they can be bent in over the stone. | master (`stone_seats.json`, the cup builder) |

## Status, end of 2026-12-01

| # | status |
|---|---|
| 1 | Done. `print/v4_arms_dry_petg_a1`: `_petg_dry` arms, `pod_bias_petg`, 2 clips, PETG 245 / 70 °C. Re-sliced after line 5's holes: 1 h 35 m 9 s, 16.94 cm³. The build guide leads with it, and its bending step now gives PETG's 80 °C. |
| 2 | Nothing to delete in the master. The eye's original front frame and its milling blank are hidden here and exist only inside the eye project. Deleting them there is an eye-session request (`request-to-eye-session.md`, rewrite open). |
| 3 | Done in the master, saved 2026-12-01 (queued as version 9). `stage_backcover` copies the eye's back cover as `eye_back (PROPOSAL)` and adds a skirt following the wooden front's outline down to the cover's own back edge (`back_skirt.json`). Clash-checked clean. README, "The back cover matches the front". |
| 4 | Done in `headband.py`: `WOOD_SHAPE = "A"`. One R 90 arc along each cover's top, R4 corners, R3 / R1.5 rolls, flat face. Everything functional is E's, and every check is unchanged. Picture: headband `docs/next-pass/covers_A_2026-12-01.png`. Re-imported into the headband's Fusion document and saved on Kai's "Yes, re-import", with the `_petg_dry` arms and their sewing holes. The master now shows them, and its `meshcheck` is 0. |
| 5 | Done in `headband.py`: `ARM_SEW_HOLES`. Ø1.4 holes (about 1.2 printed) in pairs on each arm's clamp plate and along its rib, never in a spring or bend zone. Forces and cover clearances are unchanged. Picture: headband `docs/next-pass/arm_sew_holes_2026-12-01.png`. The sleeve itself is not designed (next-pass 3c, option A). |
| 6 | No change, as asked. |
| 7 | Answered. At 5 mm behind the hatch (5.28 now) the eye is as far back as it goes. 2.35 mm is set by the gimbal's swept yaw arm against the saddle's key wall, not by the band. Each further millimetre costs 0.94 mm of hatch gap. |
| 8 | Done in the master, saved 2026-12-01 (queued as version 9). `LED_COVER_BACK` −9 (was −13), and the wood wraps the printed cap (`LED_COVER_WRAP`). The LED arrangement is unchanged; the screws become M2 × 12. |
| 9 | Done. `PRONG_EXTRA` 2.0 in `software/utilities/stone_seats.py`: prongs 10.25 / 12.50 / 10.25 / 12.20, about 90 % of each stone's height. The seats are unchanged. |
