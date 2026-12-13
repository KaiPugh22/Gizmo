# A new gimbal, yaw crank and eyeball for the v3 printed eye (2026-12-08)

## The gimbal for the master's eye (print this one)

**With a brim: `Gimbal_master_brim_A1_PLA.gcode.3mf`** (2026-12-09): **39 min, 5.3 g**. Print this one.
- **Why:** Kai: "The A1's having bed adhesion issues. Would you be able to print a brim on the outside of the gimbal,
  but not ... where it is print in place?"
- **Why it's modelled:** Orca's brim, even "outer only", also rings the yaw member inside the ring. On the test slice
  it came within r 10 mm of the centre and touched the yaw member. So `outer_brim.py` adds a one-layer flange to the
  mesh (0.2 thick, 5 mm wide), round the outside of the core's first-layer outline only, with its holes filled. It
  sits 0.1 mm off the outline, like a slicer brim. It writes `build_master_brim/`.
- **Checked:** on the first layer the yaw member is 0.46 mm from everything else, the same as without the brim. The
  flange is only on layer 1. The cooling filament is as below.
- **The superseded slices** are in `superseded/`.

Kai, 2026-12-08, after printing the gimbal below: "the gimbal that you printed off is the wrong gimbal ... it needs the
latest one with the bolt that goes through it and the shorter side".

**`Gimbal_master_A1_PLA.gcode.3mf`**: the core alone. **38 min, 5.0 g PLA**, no brim, no supports, held on 581 mm².
Built by `gimbal_master.py`.

**Re-sliced 2026-12-09 for cooling.** An independent check found the yaw member's thin stem and fork, the top 7 mm,
printing at about 2–3 s a layer with nothing else on the plate. On the plate Kai printed, the eyeball shared those
layers, at 6–8 s.
- **The fix:** sliced with `profiles/filament_pla_basic_smallcool.json`: PLA Basic with `slow_down_min_speed` 5
  (was 20) and `fan_max_speed` 100 (was 80). Run `FIL=filament_pla_basic_smallcool ./slice_fil.sh eye_gimbal_master ...`.
- **Result:** the stem's layers now take a median 5.7 s (was 2.7) and the fork's 3.0 s (was 2.1), at full fan.
  Slower than 5 mm/s would hold the hot nozzle on the 1 mm prongs longer than it helps.
- **The old slice** is `superseded/Gimbal_master_A1_PLA.PRE-COOL.gcode.3mf`.

The gimbal itself:

- **The bolt through:** the left stub keeps its M3 bore, so the pitch axle goes through it into the master's pitch
  seat. The stub's wall is still 0.6 mm, but the steel shank carries it. Take care snapping the fins off.
- **The shorter side:** v63's pitch end beyond x 36.4. The boss ends at x 41.9, not v3's 43.9, which is where the
  master's oak and its v63 pitch servo expect it. The rest of the ring is v3's print-flat ring, as on the oak-front
  plate.
- **Today's print-in-place fix kept:** the yaw member's band is trimmed to r 19.99, so the gap to the ring is 0.40
  on the bed layers, was 0.24.

**Checked against the master's eye.** That is the oak front as cut, the oak motor plate, the cup, the pitch seat,
the back plate, the saddle and v63's servos and horns.
- At rest: 0.00 mm³ everywhere.
- Gimbal ring, yaw member and the new eyeball over pitch ±25° and yaw ±30° (49 poses): no overlap.

The eyeball, pins and crank on the plate below fit this gimbal too: the yaw slots and the yaw drive are the same.

**Fusion:** the v65 tab's `SOLID_STUB` and v3 pitch end are the v3 printed eye's. The master still links eye v63,
whose gimbal has the bore and the short end.

---


Kai, 2026-12-08, after printing `../eye/ThirdEye_all_v3_A1_PLA.gcode.3mf`:
- "can we just remove the brims on everything? Because I think that's causing a lot of issues";
- "the yaw crank has never printed right, something to do with the supports, I think";
- "the gimbal ... didn't print in place. I had to use pliers";
- "maybe thicken the ... mounting hole. That seems to be like a pretty easy place to break stuff off";
- "You do need to print a new gimbal. Leave the eyeball for now ... The links apart from the yaw crank, I think
  should be fine";
- "I'm still gonna work on the old printed version".
- then: "Also maybe the I. I've still got the links from before, but the I itself would be good" (the eyeball).

So these fit the **v3 all-printed eye**, not the oak front.

![the plate](GimbalCrank_preview.png)

## Print this (for the v3 all-printed eye only)

**`GimbalCrank_v3fix_A1_PLA.gcode.3mf`**: the gimbal (print-in-place core), the yaw crank, the eyeball and six glue
pins (four plus two spares). **59 min, 10.3 g PLA**, 0.12 mm, textured PEI, **no brims, no supports** (the core's own
snap-off fins carry its stubs), no ironing.
- `bed_grip`: every part is held. The core stands on 585 mm², the crank on 121, the eyeball on 170 and each pin on 39.
- `through_features`: nothing to report, because nothing has supports.

## What changed, and why

| part | change | why |
| --- | --- | --- |
| gimbal ring | **the left stub is solid** (`SOLID_STUB`) | That is the stub the M3 pitch axle went through. A Ø3.2 bore in a Ø4.4 stub left 0.6 mm walls for 6 mm, and 0.2 at the tip. Read as the "mounting hole". |
| yaw member | **its outer band trimmed from r 20.15 to r 19.99** (`YAW_BAND_R`) | The band ran **0.24 mm** from the ring's bore all the way up, including the first layer, where lines are 0.5 wide and squashed. It is now **0.40** near the bed and 0.31 or more elsewhere. The band carries nothing: the yaw pivots are the cones further in (r 18.6 and in), left at 0.25. |
| yaw crank | **the plate is carried down to the crank's lowest point and printed plate down** | Its 1.6 mm plate sat in the middle of the part: a 1.5 mm scabbard bump below, 1 mm above. In either pose the whole plate printed 1.5–2 mm up in the air, and the v3 plate had no supports on it. It now stands on flat plate (was 60 mm² of scabbard). The only overhangs left are on the scabbard, up to about 2 mm. Under the ball boss the fill is r 3.0, not the plate's 3.4 (`CRANK_BOSS_FILL_R`). The eye session's Fusion check found 3.4 passing 0.04 from the back cover at the 36° servo pose, and 3.0 leaves 0.44. 470.1 mm³, against 470.6 in Fusion. |
| eyeball and glue pins | **a shallower, closed socket in a thicker wall, and a stepped pin** (`eyeball_pins.py`) | Below, "The eyeball". |
| all | **no brims** | Kai's call. A brim also lands in any gap it fits between the ring and the yaw member on the first layer. |

**With the solid stub, leave the left M3 pitch axle out.** The stub runs in the shell's split journal (`STUB_BRG`,
r 2.4 against the stub's 2.2) as the right-hand end runs in its own. That end has 0.2 mm of play where the M3 shank
gave 0.1. If that turns out too loose, `SOLID_STUB = False` puts the bore back.

## The eyeball

Kai couldn't get the v3 glue pins in ("too overrun"). A seven-agent check measured the meshes and the G-code he
printed, proposed three fixes, and had two skeptical reviewers judge them. The run is `eyeball-pin-fit`; its scripts
are in the session scratchpad.

**Why the pins wouldn't go in.**
- **No slack.** The eyeball socket was 1.3 × 4.1 for a 1.2 × 4.0 pin, so 0.05 per side. The pin printed 1.16 thick.
  The G-code lays down exactly that: no over-extrusion, no gap fill.
- **It pinched further up.** Above about 1.5 mm into the socket, the outer wall thins below one bead as the sphere
  curves in. The slicer centres a 0.37 bead on it, and the bead sticks into the hole: 0.01–0.02 per side, or
  interference, over the upper half of the pin's 2.8 mm insertion.
- **Real holes print a little smaller still.** So the pin stops.
- **The gimbal's slots were fine** (1.40 × 4.30, about 0.1–0.15 per side).
- **A further defect:** every socket broke through the eyeball's outer surface near its ceiling, a 4.1 mm window
  with the pin's corner showing.

**The fix** (the second reviewer's combination). Tab-local frame: x radial, y tangential, at 70/110/250/290°.

| | v3 | now |
| --- | --- | --- |
| eyeball socket | 1.30 × 4.10, 3.0 deep, open through the surface | **0.97 × 4.10, 2.0 deep**, closed, 0.3 × 45° lead-in at the mouth (the mouth is at the bed when it prints) |
| old socket | | filled solid up to the r 20 surface: no windows |
| socket boss | inner face x 16.8 | x 16.5, so the wall round the new socket is thicker |
| pin | 1.2 × 4.0 × 9.9 box | **stepped**: 1.16 × 4.12 in the gimbal's slot, 0.80 × 3.90 in the eyeball; 9.3 long, back end flush with the arc; 0.3 chamfers on the ends. 1.16 and 0.80 are whole layers. |
| gimbal slot | 1.40 × 4.30 | **unchanged**, so the pins fit the old printed core and the new gimbal alike |

**Checked.**
- No overlap between pin, eyeball and either yaw member.
- In the meshes, the nearest material to the pin is 0.07 in the socket and 0.09 in the slot.
- Thinnest socket wall: 0.55.
- Nothing outside the r 20 sphere.
- **As sliced:** every socket is at least 0.952 × 4.046 on layers 3–16 (against the pin's 0.80 × 3.90), never open to
  the outside, and closed at layer 17. Layer 1 is the 1.37 × 4.55 lead-in.
- The pins print the full 9.3 on layers 1–6 and only the slot part on 7–9.

**Gluing.**
- Push each pin into the gimbal's slot first (wide end), then fit the eyeball over the four narrow ends.
- The fit leaves room for a thin glue, such as CA.
- If a pin is still tight, sand its two long edges: it is the cheap part.

## Checks (`fix_parts.py`, against the v3 world and shell exports)

| check | result |
| --- | --- |
| ring, yaw member and crank at rest, against the front frame, back cover, hatch, four servos, pitch horn and yaw rod | no new overlap. The crank's 0.88 mm³ with the yaw rod is v3's own, at the ball pin. |
| crank against its horn | 6.05 mm³, the same as v3 (the scabbard's designed grip). The fill keeps 0.2 off the horn. |
| crank turned ±30° about its shaft | never more overlap than v3 at any angle. The filled underside is 0.53 mm from the back cover at its nearest. |
| yaw member at ±15° and ±30° in the ring | nearest 0.24, at the pivots, as before |

**In Fusion:** the eye session built the gimbal and crank changes into `third_eye_compact.py` (`SOLID_STUB`,
`YAW_BAND_R`, `CRANK_PLATE_FILL`) and the "Eye Mechanism Small" v65 tab. `clash_c2`, `verify_c2` and `asm_c2`
pass, and it is unsaved. The eyeball change was sent to the same session afterwards.

## Rebuild

```bash
<python with trimesh, manifold3d, shapely, networkx> -I fix_parts.py
<python with trimesh, manifold3d, shapely, networkx> -I eyeball_pins.py   # after fix_parts.py: reads its yaw member and ring
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 python3 ~/Downloads/ThirdEye_v6_STL/claude_code/tools/build_plate.py $PWD/eye_fix.3mf $PWD/layout_fix.json
mv layout.json plate_boxes_fix.json
./slice.sh eye_fix process_thirdeye_smooth_0.12_noiron
```

Then pack the plate with `pack_ready.py` and check it with `bed_grip.py` (eye repo `claude_code/tools`, gaze venv).
`../eye_wood/README.md` has the scratch venv.

## Bambu-style copy (2026-12-09, evening)
`Gimbal_master_brim_A1_PLA_bbs.gcode.3mf` has the same G-code as `Gimbal_master_brim_A1_PLA.gcode.3mf`, repacked by
`../bambu_repack.py` the way Bambu Studio writes an A1 plate. See ../crown_bits_1209/README.md.
