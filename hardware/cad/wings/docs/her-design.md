# Her design, as received

Source: `source/4646 Geared Swing.f3d` (her file, untouched; a copy of `~/Downloads/4646 Geared Swing.f3d`,
saved 2026-12-05). It was opened read-only in a new, unsaved Fusion document on 2026-12-09. The read-outs are
`source/her_inventory.json` (bodies, occurrences, joints, timeline, parameters) and `source/her_sketches.json`
(every sketch curve, motion links and joint geometry). `source/her_step/` holds each component exported unchanged in
its own frame, plus `her_assembly_world.step` as placed. Nothing in her file was changed.

Her file is drawn with **its Y axis up**: the sector and pinion lie flat on the leaf, like a turntable.

## Components and bodies

| Component | Bodies (volume) | What it is |
|---|---|---|
| 01 Fixed frame and common pivot | Mounting foot with M3 through-hole (4445 mm³: foot plate, guide wall with a captive T-slot, shoulders, lips, bolt seat r 3.8, pivot hole Ø3.5); MF90 body envelope (8137, a 12.2 × 23 × 29 box = an MG90S); servo saddle and mounting bridge (446); mounting riser (588); servo output axis (marker) | The wing's frame: blade pivot, cassette guide, spread-servo mount |
| 02 Compact cam cassette, 12 mm travel | Carriage spine with captive key (1904); 01/02/03 cam plates (633, 494, 344), each 2.2 thick with a 3.5 wide curved slot; module 1 rack with lug (516); Scotch yoke (339, hidden) | Slides 12 mm along the guide; its slots drive the blades |
| MF90 rack-drive pinion | 16T module 1 pinion (517); crank adapter with drive peg (165, hidden) | On the spread servo; drives the rack |
| 01 Leading / 02 Middle / 03 Lower rib | One body each (2689, 1838, 1366): a 3 mm "Wing 25" rib with an integral follower peg Ø2.8 × 3.1 and a root boss | The three blades, 127, 90 and 77 mm long |
| Book hinge: wing sector gear | 180° half gear, 24T-equivalent module 1, M3 hub, mounting tab and seat extension (1377) | The turntable, fixed to the frame by its tab |
| Book hinge: motor pinion | 24T module 1 pinion with a hub through the leaf (1724) | On the swing servo |
| Book hinge: fixed mounting leaf | 41 × 16 × 3.6 plate with the pivot bore Ø3.2 and the motor bore Ø6.8 (2200) | The grounded base |

## Joints and motion links (all as-built)

| Joint | Type | Limits |
|---|---|---|
| Drive this slider | slider, frame → cassette | 0 to 12 mm |
| 01, 02, 03 pivot | revolute, frame → each rib, common axis | none |
| Drive MF90 output | revolute, frame → 16T pinion | 0 to 85.9° |
| Crank pin in yoke | pin-slot | suppressed (the Scotch yoke she replaced with the rack) |
| Sector fixed to original wing frame | rigid | |
| Book hinge: wing swing | revolute, leaf → sector | −180° to 0 |
| Book hinge: drive motor pinion | revolute, leaf → 24T pinion | 0 to 180° |

| Motion link | |
|---|---|
| Motion Link 3, 5, 7 | slider 12 mm ↔ ribs 47.55°, 26.87°, −8.83° (linear) |
| Cam drive: pinion and rack | 85.94° ↔ 12 mm (16T module 1: pitch radius 8) |
| Book hinge: opposite 1 to 1 rotation | 180° ↔ 180° |

## What the read-out showed

- **The cam slots are exact.** Each slot is the path of its peg under the linear law of her motion links. Over the
  full 12 mm the follower's centre stays on the slot's centreline to within 0.018 mm (`check.json`,
  `follower_paths`). Her pose (slider 0) is the fanned-out pose: leading rib +33.55°, middle +3.87°, lower −41.83°.
  At 12 mm they fold to −14.0°, −23.0° and −33.0°.
- **The fan opens upward** in her Y-up frame: the leading rib rises 47.6°, the middle 26.9°, and the lower drops 8.8°.
- **Her book hinge is a turntable** about her Y, 24 mm behind the blade pivot along the wing and 42 mm behind the
  blade stack. As drawn, the wing points out to one side. 180° on the turntable brings it forward and round to the
  other side, with the blade stack 84 mm further forward. Kai's description ("the turntable's meant to be spinning
  in from the side, and then the arms go up and fan out") is this motion exactly.
- **Two servos**, both "MF90" (an MG90S by its envelope): one under the leaf for the turntable, one on the frame for the
  rack. That is the two wing channels the BC-EYE board already has (J22 pins 1 to 6).
- She swapped a Scotch-yoke crank for the rack and pinion and left the yoke hidden.

## What was missing

- Nothing holds the blades on their pivot (no screw, spacers or nut), and nothing holds the sector on the leaf.
- The integral pegs and root bosses cannot be cut from plate.
- The MF90 envelope is a plain box; her servo saddle runs straight through it.
- The spine sits on the guide wall's face with no clearance; the pivot hole in the foot has no countersink.
- No servo for the turntable is modelled, only the motor bore in the leaf.
- No way to fix it to anything, and no place on the crown.
- No end stops other than the joint limits, and her 180° of teeth leave no margin at either end.
