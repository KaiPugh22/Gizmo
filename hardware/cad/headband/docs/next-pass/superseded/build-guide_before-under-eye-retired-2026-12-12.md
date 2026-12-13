# Building the v4 headband with dry electrodes

Written 2026-12-01, after Kai's words: "finalize the actual headband, so I can start putting in the
electrodes and stuff into it ... the electronics is now here." This is the bench guide, from the print
to a first wear. It is for the **bare band**: no wooden covers, no pad caps. Those are milled wood (stock
not chosen yet) and come later; the band works without them.

Where this guide and the README disagree, this guide is newer. The README sections it replaces for v4 are
listed at the end. The numbers come from `headband.py`, the STLs and the sliced files, checked on
2026-12-01 by an audit and then by two reviewers of this guide.

## Three things first

1. **The print files were fixed today; use the two new plates.**
   - The band's elastic anchors stood 5.75 mm past both edges, so the band would have started printing in
     mid-air. The anchors are now flush with the bottom edge (`END_BOSS_Z`), and the elastic sits 5.75 mm
     above the band's centreline.
   - The fan now stays off for the band's first 4 layers, as the README's anti-lift fix always meant.
   - The band is on its own plate, so its 12 mm brim is no longer cut short by the bed edge.
   - The two rim arms' meshes were missing their top face. They are repaired.
2. **Use the white 16.7 mm silver-cloth domes at every site**, the rims included. The arms' paddles are
   14 mm across, sized for them. A 12 mm dome is smaller than the paddle, so the plastic would touch first.
   Seven sites need seven domes.
3. **The snap fit is settled** (section 1): the snaps click through the 0.8 mm paddle and hold. Kai
   tested it on 2026-11-19, and the arms printed since held their electrodes.

## 1. The snap fit: settled

Kai, 2026-11-19, on the test coupon (all 0.8 mm lands): the holes drawn 4.2 / 4.5 / 4.8 measured 4.03 /
4.26 / 4.63, and with the electrode buttons "the first one's fine, the second one's fine, third one's not
fine ... the second one's the best". So `SNAP_HOLE_D` stays 4.5 and the snaps latch through 0.8 mm of PLA.
On 2026-11-22 every electrode continuity-tested "super clear", and the arms printed since held their
snaps. Nothing to test before printing.

If you ever change electrode or lead type: the slot takes a 4 mm stud, and a snap housing up to 14 mm
across sits fully on the paddle.

## 2. Print

| order | plate | what is on it | time |
|---|---|---|---|
| 1 | **`print/v4_arms_dry_petg_a1`** (you said you'd print the arms in PETG) | the six `_petg_dry` arms in PETG, `pod_bias_petg`, 2 cable clips | 1 h 22 m 15 s, 14.8 cm³, 18.5 g (print `v4_arms_dry_petg_a1_bbs.gcode.3mf`) |
| 2 | **`print/v4_band_long_pla_a1`** | the long band, alone, PLA | 58 m, 19.6 cm³ |
| or 1 | `print/v4_arms_dry_pla_a1` | the same arms in PLA instead: the six `_petg` arms, `pod_bias_pla`, 2 clips | 1 h 22 m, 17.3 cm³ |

Print the arms first: their scale test and bending (sections 5 and 6) can go on while the band prints.
Both arm plates were re-sliced on 2026-12-01 with the sewing holes (section 7). The plates from before
that are in `print/superseded/*.NO-SEW-HOLES.*`. The holes add about 15 minutes of printing. On 2026-12-10 the
holes went from Ø1.4 to Ø2.0 drawn (you: "I don't think I could fit a sewing needle through there") and the PETG
plate was re-sliced (the old one is `print/superseded/v4_arms_dry_petg_a1.PRE-SEW-2MM.*`).

Every plate uses the Textured PEI plate, a 12 mm outer brim round every part, 5 walls and no supports.
PLA plates print at 65 °C bed, and the band plate keeps the fan off for the first 4 layers. The PETG
plate prints at 245 °C nozzle and 70 °C bed, with the fan off for 3 layers.

- The printer was offline from here, so open the 3MFs in Bambu Studio. **Open each as a project and do
  not sync the filament from the printer or AMS**: Bambu Studio slices again, and a synced "PLA Basic"
  preset turns the fan back on from layer 2. Before slicing, check: Textured PEI Plate at 65 °C, brim
  outer only 12 mm, 5 wall loops, supports off, and on the band plate no cooling for the first 4 layers.
  After slicing, the times should come out about as above. It may warn that the bed is hotter than the
  filament wants; 65 °C is right for PLA on textured PEI.
- **Arms and material go together.** In PETG, use the `_petg_dry` shapes with `pod_bias_petg`, as on
  the PETG plate. In PLA, use the `_petg` shapes with `pod_bias_pla`, as on the PLA plate. Both give the
  press dry cloth wants: with the folds in section 6, about 1.6 / 1.1 / 1.6 N at forehead, rim and
  mastoid, and 1.4 N at the centre (raised 2026-12-04, [arm-preload.md](arm-preload.md)). At that preload
  **print the arms in PETG**: the PLA arms would be strained up to what PLA takes.
  The plain `_petg` shapes printed in PETG are the soft wet-gel sizing, so don't mix the two.
- The short band (`print/band_v3_short_pla_a1`, 43 min) has the same fixes. Print it only if the mastoid
  contact fails (section 12).

## 3. What else you need (bare band)

**Bolts and nuts**
- 6 × **M3 × 8 countersunk** (DIN 7991), one per arm with a boss: both forehead pods, both rims, both
  mastoids. The head sits in the boss and the tip ends flush with the skin face.
- 1 × **M3 × 8 pan or button head and 2 × M3 washers 0.5 mm thick** (DIN 125, caliper them), for
  `pod_bias` only. It has no boss and no countersink, so 7.0 mm sits under the head. Without the washers
  it stands 1.0 mm proud on your forehead. An M3 × 7 pan head does the same without washers.
- 7 × **thin square M3 nuts, 1.8 mm** (DIN 562, 5.4–5.5 mm across the flats). Not 2.4 mm nuts: they
  stand 0.6 mm proud at the skin.
- For a clip, if you fit one (section 9): one more M3 × 8 countersunk and one nut each.
- Not M3 × 12 anywhere on the bare band: it stands 4 mm proud. M3 × 12 countersunk is only for a station
  under wood.

**Elastic**
- 20 mm elastic webbing, about 300 mm. Each band end has one 20.5 × 4 mm slot. Friction will not hold
  it, so sew one end (a box stitch, or two safety pins to start) and put a 20 mm ladder-lock or
  tri-glide on the other.
- Round the back of the model head (55.8 cm) the two slots are 204 mm apart. Aim for about 165–175 mm of
  relaxed elastic between them, plus about 30 mm folded back at each end.

**For the leads**
- Waxed thread, dental floss or 0.5 mm wire, to lash each lead at its arm.
- 4 × 2.5 mm cable ties, one round each narrow arch of the band, plus spares.
- Cloth or polyimide (Kapton) tape; a marker to label leads.

**Electrodes**
- 7 × white 16.7 mm dry silver-cloth electrodes on 4 mm snaps (6 head sites and `pod_bias`), and leads
  with 4 mm female snaps.
- No ear clip. Since 2026-12-11 the 8-channel board takes its reference from the left mastoid electrode.
- Alcohol prep pads.

**Tools**
- 2.0 mm hex key, calipers, a multimeter, a kitchen scale reading to 1 g, two books (one heavy), a 3 mm
  spacer you have measured, a small riser and a thin flat bar (a hex key's short leg).
- A hot-air gun on its lowest setting (a hairdryer works, slower); card or foil to shield the arm.
- One former, measured with calipers on the outside: a **45 mm** can (44 to 46), empty and not pressurised.
  Never an aerosol: you will point a hot-air gun at it. Since 2026-12-06 every PETG arm folds on it,
  under-eye arms included ([arm-preload.md](arm-preload.md), "One former"), **except `pod_bias`**, which
  since its shortening (2026-12-06, "Eased") folds on a **30 mm** tube. No 27 or 40 mm tube is needed any more.
- A needle file; a 3.2 mm drill bit turned by hand.

## 4. Off the plate

1. Before cutting anything, mark each arm L or R with a marker. Bambu Studio's object list names each
   part; mirror pairs look alike once loose.
2. Let the plate cool, take the steel sheet off and flex the sheet, not the parts.
3. Cut each brim with a knife pressed down onto the plate, away from the thin spring rails. File off any
   burr without notching an edge: a nick in a rail starts a crack.
4. Measure each arm's electrode slot. Expect about 4.2–4.3 mm (drawn 4.5; this printer runs about
   0.2 mm small). If a stud will not pass, lay the paddle flat on wood, pinch the paddle itself, and widen
   the slot along its whole length with the needle file. No drill, which grabs the paddle and twists the
   spring.
5. On each arm's skin face (the flat, textured side that was on the bed), scrape off any first-layer lip
   round the slot so the electrode sits flat.
6. Each arm's bolt hole prints about 3.0 mm. If an M3 binds, ream it with the 3.2 mm bit by hand.
   The small holes (about 1.8 mm, Ø2.0 drawn since 2026-12-10) in pairs beside the 2.0 mm lash hole and along the thick rib are for
   sewing a fabric sleeve over the arm later; nothing goes in them now. A needle opens any that print closed.
   The sleeve can cover the springs too. It's anchored at these holes and runs over the springs and round
   the tip, with a window for the electrode. Use stretch fabric or a loose fit there, never glued or
   stitched tight to the 0.8 mm rails: that would stiffen them and hold the electrode off the skin. The
   springs have no holes on purpose, because their section sets the press and a hole would start a crack.
7. Drop a nut into each nut lane of the band (they open on the skin face) and slide a bolt along each
   rail. File out any sag.

## 5. Kitchen scale, while each arm is still flat

This is the one real force reading, and it has never been taken (handoff Open #4).

1. Lay the arm skin face down at the edge of a thick book. Put the heavy book on its round pad and boss
   only, not on the thin bend zone. Let the rest overhang.
2. Stand the scale beside the book on a board, with the riser on the pan under the middle of the
   electrode slot, and the thin flat bar across the arm on top of the riser, so it bridges the slot and
   bears on both sides. Pressing at the paddle tip instead reads about a third as much.
3. Raise the board with sheets of paper until the bar just touches the arm, then take one sheet out.
   Tare.
4. Slide the 3 mm spacer under the board (not onto the pan). Read the grams.

| arm | expected at 3 mm, slot middle | at the slot's band end |
|---|---|---|
| `pod_forehead` | 135 g | 201 g |
| `arm_rim` | 94 g | 141 g |
| `arm_mastoid` | 83 g | 124 g |
| `pod_bias` | 128 g | 190 g |

The figures are the same for both plates: the `_petg_dry` arms in PETG and the `_petg` arms in PLA are
sized to the same force. This is a stiffness test at a fixed 3 mm, so the 2026-12-04 preload change does
not move these figures: the springs were not touched, only the fold. Dry cloth wants about 100–150 g (1–1.5 N) when worn. The figures are beam theory and can be off by a third. Under
half or over double: stop and check which files were printed. Write the readings down.

## 6. Bend each arm once, warm

The fold is what sets the force: an unbent arm stands off the face, and the fold brings the electrode to
the skin and then past it by the preload, which the spring presses back with. The preloads and forces are
in [arm-preload.md](arm-preload.md). This table is for the arms generated late on 2026-12-06 (1.0 mm
springs, wide necks, eased preloads, the 28 mm `pod_bias`; the under-eye row is the 2026-12-09 wrap). **Every arm folds
on the 45 mm can except `pod_bias`, which goes on the 30 mm tube.**

| arm | bend zone (the 1.6 mm thin stretch) | former | fold it gives |
|---|---|---|---|
| `pod_forehead` | 7.95 mm, starting 13 mm from the bolt | 45 mm can | 19.5° |
| `arm_rim` | 8.4 mm, from 13 mm | 45 mm can | 20.7° |
| `arm_mastoid` | 11.8 mm, from 13 mm | 45 mm can | 29.1° |
| `pod_bias_petg` (PETG plate) | 4.55 mm, from 13 mm | **30 mm tube**, folded square across the arm | 16.5°, just touching |
| `arm_infraorbital` (under-eye, the wrap, 2026-12-09) | 26.7 mm, **from 100.8 mm**, in the forward run; nothing at the band | 45 mm can | 65.6°: the tip curls in round the cheek ([under-eye-arms.md, "Forming"](under-eye-arms.md)) |
| `pod_bias_pla` (PLA plate only) | 3.0 mm: too short for any former Kai has | (none) | not usable |

Keep other cylinders away from these arms. A drinks can leaves every arm short of the skin; a 30 mm tube
folds a mastoid to about 43°, nearly four times its preload. `pod_bias` is the other way round: it is a
28 mm stub with almost no spring, so on the 45 mm can it would come out about 7° over, which is several
newtons. Arms printed before 2026-12-06 have other bend
zones, so check [arm-preload.md](arm-preload.md) before folding one.

1. Shield everything from the thick rib outward (spring, paddle) with folded card or foil: the 0.8 mm
   spring is half as thick as the bend zone and softens first, and on `pod_bias` it starts only 3 mm past
   the zone. Hold the arm by its pad.
2. With the gun on its lowest setting, warm the zone away from the former, slower than feels necessary:
   to about 70 °C for PLA, or about 80 °C for PETG, which softens later. Either way, stop when it goes
   slightly floppy. PETG springs back a little more, so check the fold once it's cool and warm it again if
   it's short. The bend zones and formers are the same for both sets.
3. Lay the arm with its flat skin face against the former, so the tip folds toward the head. The former's
   axis goes square to the thin stretch's own direction. Wrap, and hold until cool. Do not touch the
   spring until the part is cold.
4. Do a mastoid first, then the rims, then the pods. Bend each left and right pair together and compare
   them.
5. Sight down the arm from the pad: the tip should come straight at you. If it twists, re-heat, flatten
   and form again. Never straighten it cold.

## 7. Fit the arms to the band

1. Every arm bolts with its flat face on the band's **outer** face, boss outward. R parts go on the
   wearer's right: viewed from outside, boss toward you and pad at the top, an R arm turns to your right.
2. Hold the nut in its lane from the skin side, pass the bolt through the arm and the rail into it.
   Nip it, do not crank it: the nut bears on very little PLA.
3. Starting positions, measured along the skin face from the midline, each side:

| arm | from the midline | its nut lane runs |
|---|---|---|
| `pod_bias` | 0, centred on the keystone (pan head + 2 washers) | −18 to +18 |
| `pod_forehead` | 69 mm | 61 to 124, shared with the rim and the under-eye arm (61 to 102 on a band printed before 2026-12-09) |
| `arm_rim` | 92 mm | the same lane; the two pads need 17 mm between centres |
| `arm_infraorbital` (under-eye, if fitted) | 112 mm | the same lane; needs the longer plate1 (2026-12-09 band), and 17 mm between its pad and the rim's |
| `arm_mastoid` | 157 mm | 144 to 171 |

## 8. Electrodes and leads, at each arm

How it holds: the stud goes through the paddle's slot from the skin side, and the lead's snap clicks onto
it from outside, sandwiching the 0.8 mm paddle. **Without a lead snapped on, nothing holds the
electrode**: it falls out. Fit electrodes only where a lead is connected.

1. Lay the electrode cloth-down on a thin cloth on a hard table, as in the snap test.
2. Lower the arm's paddle over it, skin side down, stud up through the slot, with the electrode in the
   **middle of the slot**. That is where every arm starts.
3. Press the snap straight down onto the stud until it clicks, **pushing against the table**. Never press
   a snap onto a paddle held in the air: the spring is far too soft, and the short pods crack.
4. Turn the snap so its lead points back up the arm toward the band.
5. Check the electrode does not rock and the paddle sits on its back all round. Mark the paddle at the
   stud with a pen, to see if it creeps.
6. With the multimeter, check continuity from the electrode's cloth face to the plug's pin. That is the
   one check that the snap really touches through the paddle. Label the lead with its arm.
7. To take one off: pinch electrode and paddle together and lift the snap by its housing, never the wire.
   Do it off the head, on the table.

The lead, from the snap to the band:
1. Leave a loose loop of about 10–15 mm after the snap, over the spring. The electrode slides in its slot
   and the spring moves 3 mm; the loop covers both.
2. **Never tape or glue anything to the thin 0.8 mm spring rails.** It changes the force.
3. Tape the lead flat on the stiff 3 mm rib between the bend zone and the spring, on the band side of the
   spring (6 mm long on a forehead pod, 11 mm on a rim, 26 mm on a mastoid, 3 mm on `pod_bias`).
4. Lash it at the arm's 2.0 mm hole, in the thick plate beside the pivot (11 mm from the bolt): two or
   three turns of thread, floss or wire through the hole and round the lead, knotted outside. The lead
   itself does not go through the hole, and a 2.5 mm cable tie does not fit it.
5. Run it up over the arm's round pad on the side toward the forehead centre, beside the bolt head, with
   about 5 mm of slack so the arm can still swing on its bolt.

## 9. The leads along the band

- Every lead runs **forward on the band's outer face, just under the top edge**, above the bolt heads.
  They leave over the top edge **at the centre of the keystone, above `pod_bias`**. That is also where the
  wooden covers' groove will run, so nothing moves when the wood goes on.
- Lengths from each snap to that exit, on the model head, with slack: `pod_bias` about 65 mm, forehead
  pods 145, rims 180, mastoids 265. Measure on your own head. Never cut a lead with moulded ends; lay any
  surplus along the band, or in a flat zig-zag taped to a plate, the same for both rim leads. Never a free
  coil or loop.
- Hold them down every 35 mm or less: tape on the plates, and **one 2.5 mm cable tie round each narrow
  arch** (two each side). Lay the strap flat and untwisted across the skin side, head and cut tail on the
  outside, with about 2 mm of slack across each arch, because the band opens there when you put it on.
- **The gaze pair** (the two rims): same lead type, same length, mirror-image routes, side by side from
  the exit on. A lopsided pair turns mains hum into a false gaze signal.
- Fix the bundle at the board end too, so the connector never takes the pull.
- The cable clips: with the arms where they are, a clip has room only if a mastoid arm slides about
  5 mm rearward and the clip bolts just ahead of it, tunnel on the top edge. Tape and ties do the job
  without them.

## 10. Wiring it to the electronics

**The AD8232 bench rig on the ESP32** (three snaps; by test, green is LA, yellow RA, red RL):

| lead | goes to |
|---|---|
| green (LA) | `arm_rim_R`, right orbital rim |
| yellow (RA) | `arm_rim_L`, left orbital rim |
| red (RL) | `pod_bias`, centre |

This is the placement `software/firmware/crown_test`'s gaze test expects. The other four arms carry no electrode
(nothing would hold it). Put the cable's split at the exit; the single cable runs back along the left top
edge, tied at both left arches, and leaves just ahead of the left elastic anchor, down behind the left
ear.

**Nothing mains-powered may be connected while electrodes touch skin**: not the laptop's charger, a dock
or powered hub, a monitor cable, or the servos' supply. Only the ESP32's USB lead to the laptop, on
battery. The scripts check only the laptop's own charger.

Second run, rims against the forehead pair: green to `pod_forehead_R`, yellow to `pod_forehead_L`, red
stays. Take the band off to move snaps (section 8).

**The 8-channel board (BC-EYE)**: the boards arrived on 2026-12-01 and one is being brought up in its own
session.

| site | arm | net | J6 pins, signal / GND |
|---|---|---|---|
| centre | `pod_bias` | `BIAS_ELECTRODE` | 1 / 2 |
| **left mastoid** | `arm_mastoid_L` | **`REF_BUS`**, the reference | 3 / 4 |
| left rim | `arm_rim_L` | `E_LOR_L` (CH5, CH7 −) | 5 / 6 |
| right rim | `arm_rim_R` | `E_LOR_R` (CH6, CH7 +) | 7 / 8 |
| right mastoid | `arm_mastoid_R` | `E_TP10` (CH4) | 9 / 10 |
| nothing | | `E_TP9` (CH3), left empty | 11 / 12 |
| right forehead | `pod_forehead_R` | `E_AF8` (CH2) | 13 / 14 |
| left forehead | `pod_forehead_L` | `E_AF7` (CH1) | 15 / 16 |

- **No ear clip since 2026-12-11** (Kai: "stop using the ear clip and just use the mastoid"). The left mastoid
  lead goes in pins 3 / 4, where the clip went, and pins 11 / 12 stay empty. The left mastoid is then the
  reference for every channel but the gaze pair, so seat it first, and seat it well: if it lifts, CH1 to CH6
  all go. CH4 reads right mastoid minus left mastoid. The board is unchanged. What it costs:
  `software/firmware/bc_eye/README.md`, "The reference is the left mastoid".
- J6 is fitted by hand, and it must be a **female** 2×08 socket, never a male header. That split is what
  keeps an electrode lead from ever meeting 5 V.
- No lead you have plugs into J6. Each lead becomes a twisted pair: the signal wire to the snap, and a
  `GND_EEG` companion cut 10–15 mm short of the snap and sealed in heat-shrink (it must never touch skin),
  both ending in male DuPont pins. Mark the signal wire: the plugs are not keyed.
- **It cannot read from a head yet.** With J6 in, only a power bank that is not charging may power it, so
  there is no USB console, and Bluetooth is not enabled in the firmware. The board's README says nothing
  goes on a head before its bench pass (the BENCH values in `config.h`: `self` with electrodes unplugged,
  `stream`, `loff`); the netlist's bench list adds a bias-loop check on a resistor-and-capacitor body
  phantom plugged into J6, off the head, with the electrode leads out. How readings leave the board on a
  head is your decision. Until then the AD8232 rig is the way to read the band.

## 11. Putting it on, and the first wear

**Skin first.** Wipe each contact site (forehead, the temples beside the eyes, behind the ears, the top of
the nose) with an alcohol pad and let it dry completely. At the rims use a squeezed-out pad, wipe away
from the eye, eyes closed. Dry contacts depend on clean skin.

**On and off**
1. Slacken the elastic. Close your eyes.
2. Hold each rim arm by its thick rib, never the spring or paddle, and only a few millimetres clear (no
   more than about 5 mm past where it rests on its own). Guide the mastoid arms behind the ears.
3. Set the band's height and level first: centre about two fingers above the brow (48 mm above the outer
   eye corner), level all round. Then lower the rims gently. To change the height later, lift the rims
   clear first.
4. Tighten the elastic only until the band stops moving; there is no crown strap. Check after 10 minutes
   that it has not slid down.
5. Take it off the same way: eyes closed, rims lifted clear first.

**Checks on the head, in a mirror**
- Rims: the dome's edge sits within a few millimetres of the outer eye corner; it and the paddle must
  clear the eye corner and the eyelid. If they do not, **move the arm, not the electrode**: off the head,
  turn the rim arm rearward on its bolt or slide its nut rearward (neither changes the force). Keep the
  electrode mid-slot; slide it toward the tip only to cover an exposed plastic edge, and only if the dome
  still clears the eye. Left and right at the same height (a 5 mm mismatch leaks blinks into the gaze
  channel).
- `pod_bias`: since 2026-12-06 it is a 28 mm stub, landing on the midline in the middle of the forehead,
  about 20 mm above the eye-corner line. It is nearly rigid: the band's tension presses it, and 1° of fold
  is about 1.2 N. It should sit flat on the skin with no visible bow; if it digs in, re-fold it a degree or
  two less.
- Mastoids: on the bony lump behind the earlobe, below the ear canal, not in hair.
- Press and release each electrode:
  - **Too little**: it lifts away instead of staying seated. On a rim or mastoid, slide the electrode
    toward the band end of its slot, or re-fold by only what is missing (below). On a forehead pod or
    `pod_bias`, move the arm or the band height instead; never fold those tighter or use the band end of
    their slots, which puts their springs at PLA's strength.
  - **Too much**: each spring should look visibly but only slightly bowed, no paddle edge on skin, and no
    ache or deep mark after 10 minutes. Otherwise take the band off and re-fold that arm less.
- Note how hard the band itself presses (Open #5), and whether any bolt, nut or cable tie can be felt.

**Re-folding**: unsnap the electrode and lead and unbolt the arm first. Re-fold a rim or mastoid only by
what is missing: about 1° more per missing millimetre on a mastoid (a former about 1.5 mm smaller), about
1.5° per millimetre on a rim (about 3 mm smaller). Never put a mastoid on the 30 mm tube: that is nearly
four times the force and cracks the spring.

**Is it reading?** (laptop on battery, nothing mains-powered connected; from `software/firmware/crown_test`)
1. `uv run heart_monitor.py`: the window's contact strip, for about 10 minutes, then close it. Orange
   means a lead is off; blue does not prove it is good. The strip shows only green/LA and yellow/RA, not
   red on `pod_bias`.
2. `uv run heart_monitor.py --text --seconds 30`, then
   `uv run contact_score.py ../../recordings/crown_test/crown_ecg_*.csv`: one line per run with its 50 Hz
   hum. It means something only against another run of the same length in the same sitting, so record a
   comparison (for example rims against the forehead pair).
3. Tap each electrode, then each lead. A lead that spikes when tapped needs another tie point.
4. `uv run gaze_test.py`.

**Adjust in this order**: slide the nut along its lane (moves the arm, same force); turn the arm on its
bolt (aims it); on a rim or mastoid, slide the electrode in its slot (toward the band up to +50 % force,
outward down to −30 %); re-fold last.

**Looking after it**: store it off the head with the springs relaxed, do not wear it for days on end, and
re-nip any bolt that has loosened. PLA creeps under load.

## 12. What is still open

Answered by the first wear itself:
- **Long band or short** (Open #1): run the AD8232 once with green and yellow on the two mastoid arms and
  red on `pod_bias`, with the contact strip, a 50 Hz comparison run and the tap test. If the mastoids do
  not hold contact, the short band is the route.
- Whether the forked springs behave (Open #2), and whether the band presses too hard (Open #5;
  `BAND_T` 4.0 → 3.6 is the one dial).

Not for the first wear:
- **The silicone strip.** Wear it without the strip first: skin rests on the band's 0.6 mm lips and the
  flush nuts, which is fine for a fitting. The model assumes no strip. A 3 mm strip moves every arm 3 mm
  off the head, about all of the press-in, so with it the formers become about 35 mm (pods), 37 mm (rims),
  36 mm (mastoids) and 20 mm (`pod_bias`); better still, put `SIL_T` into the head model first. When it
  goes on: every nut in its lane first (the lanes are closed once the strip is on), strip on the plates
  only, on the two flats beside the lane, never in it.
- The wooden covers and pad caps; the ear dock (built round the old centred anchor, and it needs redoing
  anyway); the crown master.

Decisions only Kai can make:
- Whether you wear glasses for sessions: the rim electrode sits where a spectacle hinge does.
- The elastic now sits 5.75 mm above the band's centreline. For 5.75 mm below instead: `END_BOSS_Z`
  = −5.75 and the band STL turned over (top edge on the bed) before slicing; the band is otherwise the same
  both ways up while the crown lug stays off.

## README sections this replaces for v4

"Parts and quantities" → "Also needed" (M3 × 12 pan heads, 12 mm domes, 3.2 mm tie holes, 177 mm of
elastic); "Which station each arm bolts to"; "Forming the bends without a former" and the fold tables in
"Bending to fit"; "Testing what comes off the plate" (the 89 g figure); "One land, any electrode" and
"Electrode budget" (r5 land, 12 mm at the rim); "Wiring" (the tie hole, "any hole pair"); "Connector
gender, for later" (the old cups). `docs/handoff.md` (2026-12-01) summarises the audit behind this.
