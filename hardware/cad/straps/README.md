# Strap cross (2026-12-10)

Kai: "a cross bracket for the elastic, which connects the overhead elastic bit to the other bit, the one that goes
around the head", in 2 mm aluminium, cut on the same plate as the stone LED backs.

![the strap cross](strap_cross.png)

It is the "sliding Y connector" that `hardware/cad/headband/headband.py` already plans for, where it says the crown
strap "tees off the elastic instead of needing its own anchor". It sits at the back of the head:
- **The elastic round the head** weaves through the two upright slots in the cross bar: over, under, over. It holds
  by friction and slides to adjust.
- **The overhead strap** weaves the same way through the two cross slots in the upright.

| | |
|---|---|
| Part | `strap_cross.step` / `.stl`, flat, z 0..2.0 |
| Size | 42 × 55 × 2.0, 8.9 g in 6061 |
| Slots | four, 24.6 × 4.0 overall (20.6 straight + round ends), 10 apart in each pair, for the headband's 20 mm webbing (`STRAP_W`) |
| Corners | R 4 outside, R 3 at the two inside corners (over T1's 1.65) |
| Making | one setup, T1: the slots, then the outline. **Deburr every edge**: it sits on the head. |

Not decided: where the overhead strap's front end anchors. The keystone's crown lug is parked (`CROWN_LUG = False`
in `headband.py`).

```bash
~/.local/share/crown-cad/bin/python -I strap_cross.py
```

# Version 2 (2026-12-11): a seat for a second fishing eye, and the cross in the master

Kai, 2026-12-11 (`hardware/cad/master/docs/kai-dictated-2026-12-11.md`, lines 6 and 7):
- "there was something about it earlier, add it to master and make sure that it's all good. It's like on a 2mm plate
  is the strap that kind of goes, you know, the cross thing for the strap. We need one of those that connects the
  cross part at the back to the top bit."
- "maybe there should be at least room for another eye on the cross part, where the strap intercepts and stuff, so
  that I can feed the wires for the pendant through that eye. Like the fishing eye, I mean, like the one used for the
  strap."

**How it was read.** The "cross thing" is version 1 above. It sits at the back of the head and joins the elastic round
the head to the overhead strap. The overhead strap runs forward over the crown to the "top bit": the fishing eye
bolted on the back of the oak eye cup. So: (a) put the cross and both straps into the master and check them; (b) give
the cross room for a second fishing eye, the same eye, where the straps meet, with its loop turned so the pendant's
wires come down the overhead strap, go under the loop and carry on down the back of the neck. Version 1's files are
untouched.

![version 2](strap_cross_v2.png)

| | |
|---|---|
| Part | `strap_cross_v2.step` / `.stl`, flat, z 0..2.0, **z 2.0 is the head side** (as it sits on the mill) |
| Size | 54.5 × 64.5 × 2.0, 11.7 g in 6061 (version 1: 42 × 55, 8.9 g) |
| Slots | as version 1: four, 24.6 × 4.0, 10 apart in each pair, for 20 mm webbing |
| Second eye | two Ø3.4 holes 42.5 apart, 18.5 below the middle of the elastic slots, countersunk 90° to Ø6.5 on the **head side** |
| Corners | R 4 outside, R 3 inside |
| Making | `hardware/cnc/straps/` (one setup, head side up: T3 countersinks, then T1, on a 64 × 74 blank). Deburr every edge. On hold until Kai has looked at this drawing. |

## The second eye

- **Where.** Below the elastic's bar, on a lobe the plate grows for it. Its hole line is at y −18.5. A foot 10 wide
  covers y −23.5 to −13.5. That is 1.2 clear of the slots' ends (y −12.3) and 3.5 clear of the elastic's edge (y −10).
  A foot up to 12 wide still clears the elastic by 2.5. Its feet sit at x ±16.25 to ±26.25, so nothing of it is over
  a slot. (The bottom corners of a 10 × 10 foot reach 0.24 past the plate's rounded corners. That does not matter.)
- **Which way.** Its long side runs across, like the elastic, so its loop opens up and down the head. Wires that come
  down the outside of the overhead strap pass over the plate, under the loop, and off the bottom edge toward the neck.
  They never go through a slot.
- **Why not on top of the crossing.** The holes are 42.5 apart. Anywhere higher the eye's footprint lands on a slot or
  on the webbing.
- **Screws.** M3 countersunk (ISO 10642) from the head side, through the plate and the eye's foot, then a washer and a
  nut on the outside. The heads sit in the countersinks, so nothing stands proud against the head.
- **Could the holes go into a version 1 already cut? No.** Version 1's bar is 42 wide, ±21. The holes would be at
  ±21.25: each centre 0.25 outside the plate, and the eye's 52.5 feet would hang 5.25 past each side. With a Ø6.5
  countersink and 2 of metal round it, the plate needs ±26.5 there. The only place a 42.5 pitch fits across version 1
  is the bar itself, and the elastic and its slots fill that.

## Is it all good (`check_v2.py` writes `strap_cross_v2_check.json`)

| check | result |
| --- | --- |
| 20 mm webbing in each slot | 20.6 straight: 0.3 each side. 4.0 wide: one layer up to about 3.5 thick |
| thinnest bar | 2.75: countersink rim to the plate's edge. Slot to slot 6.0; overhead slots to the upright's sides 3.2 (as version 1); elastic slots to the overhead slots 8.2 |
| inside corners and slot ends | R 3 and R 2, over T1's 1.59 |
| countersink in 2.0 | Ø6.5 at the head side, 1.55 deep, a 0.45 straight land under it. Probed in the solid: Ø3.4 up to z 0.45, then out at 45° to Ø6.48 at z 1.99. There is no probe, so the depth rides on the hand-set Z0: every 0.1 the zero is low makes the rim 0.2 wider and the land 0.1 thinner (0.2 low: rim Ø6.9, land 0.25, still holds an M3 head). The program's header says so |
| M3 countersunk heads | ISO 10642 heads are 5.54 to 6.72 across. A 6.0 head sits 0.25 under the surface. Only a sharp-edged 6.72 head would stand 0.11 proud: then sink it a touch deeper with a hand countersink. 6.5 is as wide as T3 can cut (its flutes are 1.54 long) |
| eye footprint | clear of every slot (1.2) and of the elastic (3.5) |
| 20 mm webbing through the first eye's loop | **not known: the loop was never measured.** The eye is about 52.5 long with holes 42.5 apart, so each hole is 5 from an end. If its feet are about 10 long, the opening between them is about 32.5: 20 mm webbing passes with 12 to spare. The strap needs at least 21 between the feet and 2.5 under the bridge (one layer, 1.5 thick) |

**How far it rocks on the head** (`place_v2.py`, `placed/placed.json`, "plate_on_head"). The plate is flat and the
back of the head is curved both ways. Its horizontal radius at the band is 61.5 (78² / 99). The elastic weaves over,
under, over, so its middle, between the two elastic slots, lies between the plate and the head. So does the overhead
strap's middle, between its two slots. One layer of webbing (taken as 1.5 thick) is there. The model now keeps the
plate 0.5 + 1.5 off the head wherever a strap lies under it, and 0.5 off elsewhere (review, 2026-12-11; before that it
touched the bare head at the same spot, 1.5 nearer). It bears on the elastic, at the middle of the elastic slots, and
stands off everywhere else. The gaps below are from the plate's head side to the bare head:

| point | gap to the head | tilt before that spot comes 0.5 off the head |
| --- | --- | --- |
| under the elastic, where it bears | 2.0 (the webbing fills 1.5 of it) | - |
| the bar's ends (x ±21) | 5.4 | 13° |
| the lobe's bottom corners | 8.2 | 12° |
| the bottom edge, middle | 3.4 | 7° |
| the top of the upright | 7.4 (corners 8.7) | 10° |
| the eye's holes | 6.2 | 11° |

What to do: nothing, at first. The elastic pulls the bar in at its slots on both sides, and the overhead strap pulls
the upright in, so it will not rock in wear. The gaps only matter for comfort:
- If the bar's ends or the screw heads press, stick a 2 to 3 mm felt or foam pad on the head side. It covers the
  screw heads too.
- If the top of the upright stands off and catches hair, bend the upright toward the head about 8°, along a line at
  y 16.5 (between the elastic slots' tops at 12.3 and the lower overhead slot at 20.5: 8.2 of solid metal). 2.0 6061
  bends by hand in a vice. Do not bend across a slot or the eye's lobe: the eye's feet need it flat.

## In the master (`place_v2.py` writes `placed/`)

All in the master's band frame, millimetres, the frame of `fusion_master.py` and `hardware/cad/wings/tools/scene.py`.
Insert them at identity.

| file | what |
| --- | --- |
| `placed/strap_cross_v2_placed.step` | the cross, placed |
| `placed/fishing_eye_2_placed.stl` | a simple model of the second eye on it (sizes assumed, see below) |
| `placed/strap_overhead_ref.stl` | reference ribbon, 20 × 1.5: the overhead strap, from just above the cross over the crown to the first fishing eye |
| `placed/strap_round_ref.stl` | reference ribbon, 20 × 1.5, both sides: the elastic, from just past each band end round the back to just past the cross's bar ends |
| `placed/placed.json` | the transform, the lengths, the clearances |

`placed/paths.npz` is the straps' centre lines for the drawing; it is not for Fusion.

**Where things are, from the project's files:**
- **The band's ends:** `headband.py` `v3_plan()`: the band ends 183.08 mm of arc from the forehead centre each way,
  at θ ±115.55°. The elastic's slots are 6 mm back from each end, at θ ±111.95°: centre (±74.25, −37.61, 5.75), the
  height being `END_BOSS_Z`. Checked against `headband/stl/placed_for_fusion/assembly_v4.stl`: its rearmost point is
  (−74.13, −44.06), and the outer corner worked out is (±74.12, −44.11).
- **The first fishing eye:** `eye_back_split.py`: its holes at native x 46, y ±21.25, on the cup's level land at native
  z −28.573 (`eye_back_split.json`). In the band frame: holes at (±21.25, 92.97, 54.0). The strap runs up and down
  under it, on the land, so its centre line there is (0, 92.22, 54.0).
- **The head:** the master's ellipsoid, HEAD_A, HEAD_B, HEAD_C = 78, 99, 130, BAND_Z 48, `crown_scale` with n 3.

**The cross's pose.** Its head side keeps 0.5 off the head, and 0.5 + 1.5 where a strap's middle lies under it (the
webbing layer, see "How far it rocks"). The middle of its elastic slots is level with the band's elastic slots
(z 5.75), so the elastic runs level round the back. Of the poses that do that, it takes the one with the smallest
largest gap under the plate. Result: origin (0, −102.33, 5.75), leaning 8.1° forward (top toward the face), bearing on
the elastic at plate point (−0.2, 0.5), band height 6.2. Its box is x ±27.25, y −105.8 to −94.7, z −18.8 to 45.4. The 4 × 4 matrix (plate to band) is in `placed.json`. The STEP's box agrees with it to 0.01.

The head model has no bump at the back. A real head's occipital bump will hold the elastic, maybe lower than this; the
cross slides along both straps, so that only changes the lengths a little.

**The straps** are taut strings: the shortest path over the head 0.5 off it (the elastic in the horizontal plane at
z 5.75, the overhead strap in the centre plane). The reference ribbons stop at the cross's edges: the short stretches that weave through the slots and run under the plate are not drawn.

| strap | worn length (centre line) |
| --- | --- |
| overhead, the cross's upper slot to the first eye's loop | 213 (add about 60 for the fold through the eye and the tail out of the weave: about 270 to cut) |
| elastic, each side, band slot to the cross's elastic slot | 99 |
| elastic, band slot to band slot, through the cross | 209 |

The elastic is cut shorter than 209 by however much tension you want, plus a loop through each band slot.

**Clearances** (`placed.json`):

| | to the head | to the nearest crown part |
| --- | --- | --- |
| the cross | 2.0 where it bears on the elastic (2.3 at its mesh's corners); the webbing fills 1.5 of that | none within 40 mm |
| the second eye | 6.0 | none within 40 mm |
| overhead ribbon | 0.34 at the least, on top of the crown, where the flat ribbon bridges the head model's top | 0.36 to the oak eye cup, at the loop end, where it lies on the land under the eye (as meant). Next: 13.9 to the oak eye back |
| elastic ribbon | 0.45 at the least | 0.26 to the band, where it starts just past the band's end (as meant) |

## Changes after the review (2026-12-11)

- The placement now allows for the webbing under the plate. The elastic's middle and the overhead strap's middle run
  between the plate and the head (over, under, over), one layer about 1.5 thick. Before, the model let the plate touch
  the bare head right where the elastic lies. Now it bears on the elastic and sits 1.5 further out: origin y −102.33
  (was −100.81). The lengths grew by about 1 (overhead 213, elastic 99 a side, 209 slot to slot); the gaps and tilts in
  "How far it rocks" are the new ones. `placed/` was written again by `place_v2.py`; the old files are in
  `superseded/review_2026-12-11/`.
- The CNC blank changed (see `hardware/cnc/straps/README.md`).

## What Kai must measure

- **The fishing eye** (one of the pair he has): the length and width of each foot; the foot's thickness (for the
  screw length); the opening between the feet (at least 21 for the 20 mm webbing on the eye cup); the height under the
  bridge (at least 2.5 for the strap, 5 for a 4 mm bundle of wires); whether its holes are countersunk, and on which
  side. The model here assumes 10 × 10 × 2.0 feet and an opening 28.5 wide and 6 high.
- **The webbing's thickness.** The slots take one layer up to about 3.5.
- **The plate:** 1.95 to 2.05 thick.

## Screws (the second eye)

- 2 × M3 countersunk (ISO 10642). Length: the eye's foot + 5.4. So M3 × 8 for a foot up to 2.6 thick, M3 × 10 up
  to 4.6.
- 2 × M3 nuts, with a drop of Loctite 243 (or nylocs).
- 2 × M3 washers (DIN 433), under the nuts. The eye's holes are probably countersunk, for its heads on the eye cup. A
  nut sits badly on a countersink, so a washer goes between them.

```bash
~/.local/share/crown-cad/bin/python -I strap_cross_v2.py          # the part
~/.local/share/crown-cad/bin/python -I check_v2.py                # its checks
~/.local/share/crown-cad/bin/python -I -B place_v2.py             # placed/ (about 2 min the first time: it builds the crown's parts)
~/.local/share/crown-gaze-venv/bin/python -I draw_v2.py           # the drawing
```
