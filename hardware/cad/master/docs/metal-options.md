# Metal options, 2026-12-09 evening

Kai asked:
- "what else needs to be cut out of aluminium before we start moving to wood?";
- whether the stone backs could be aluminium;
- whether "the other bit" (the wing carriage) could be metal from his 15 mm stock;
- for good structural candidates for metal;
- for a plate under the hub covers, because "where the arms actually mount to the base plate doesn't make sense".
  He later said he meant the wings.

Four read-only research lenses answered, and a critic checked the mount concept. The pictures are in `metal-options/`.
Nothing here is built yet, except where it says so.

## Aluminium still to cut before the wood

| Part | Stock | Program | State |
|---|---|---|---|
| Sun-ray arms: diagonal L, straight R, straight L | 2.0, the 137.5 × 180 arm plate | `hardware/cnc/arms/nc/three_after_diagonal_R.cnc`, 30.5 min | programmed; diagonal R is cut |
| Wing blades: R middle, L middle, R leading | 2.0, 73 × 140 | `hardware/cnc/wing_blades/nc/plate73x140_three_blades/`, 21.0 min | programmed, not reported cut |
| Left cam plates | 2.0, 88.6 × 180 spare | `nc/plate88x180_left_cams_corner/`, 12.7 min | cleared, not reported cut |
| Right cam plates | 2.0, 70 × 160 | `nc/plate70x160_right_cams_corner/` | on the machine about 18:00, finish not recorded |
| Eye back plate | 2.0 (was 3.0) | `hardware/cnc/eye_backplate_alu/`, being rebuilt by the machining session | Kai: "cut the back plate now" |

Hand work after: a 1.0 follower-pin hole at each blade's T2 mark, and cam plate 0's two Ø2.5 pilots, tapped M3.

## The eye back plate went to 2 mm, one setup

See `eye-back-split.md`, "The back plate goes to 2 mm".
- **The eye stays put.** Kai first asked to move it 1 mm closer instead. Measured on the master, that put the hub
  covers into the straight arms and the saddle, the oak eye back and cup into the saddle, and the yaw link 0.13 off
  it. He then chose the saddle land.
- **The saddle** (printed, due a reprint anyway) gets a 1.0 land under the plate, staying inside the plate's
  footprint, and two Ø6 × 2.2 head pockets.
- **The plate is cut front up, with no flip.** The four eye screws are M2.5 × 8 button heads on washers.

## The wing mount (Kai: "the wings")

Today each wing hangs from a printed pad screwed up into the oak hub cover's underside, and the cover is held by one
M3 × 16 into the PLA saddle (`metal-options/now_joint.png`).
- **A. The hub plate** (`concept_A_views.png`, `concept_A_sections.png`): the 2 mm eye back plate grown down behind
  both hub covers, 112 × 27. It carries the eye, both straight arms and both wings, and leaves the hub covers
  unchanged. Kai chose to cut the plain back plate instead, so A is off.
- **B. Two side plates (built 2026-12-09, Kai: "yeah, build them"):** a 2.0 plate each side, about x 31–56 by z −0.8 to −26.5. It takes the
  place of the two DIN 433 washers under each ear bolt, clamped by the same bolts. The wing's pad becomes a block
  bolted to it with two M3 into tapped holes, so nothing goes into the oak any more.
  - **The straight arms move 1.0 further back:** the saddle recess becomes 4.0 deep from the land, and the saddle's
    lip under each recess is opened for the plate.
  - **Measured clearances:** hub covers 0.56, the diagonal arm 1.20.
  - **As built:** the rail block is remodelled from source: no old screw bores, its back flat on the plate. It is
    held by two M3 × 8 **countersunk from behind** into heat-set inserts (crown x 35.5 and 42.5, z −20.3). Counterbored
    screws from the front would have left walls under 1 mm, because the block's top follows the cover down outboard.
    The side plate is x 31.2–47.3 by z −25 to −0.8 and is cut rear face up in one setup. A review then found the
    two countersinks overlapping at 5.5 apart, and the inner insert with 0.5 of wall. Both were fixed: 7.0 apart,
    and the block runs inboard to 31.5. Its details are in the wings
    README, "Base frame".
- The diagonal arms stay self-tapped into the PLA 45° facets. A 2.0 clamp bar in the hood's spare 2.6 mm, or
  inserts, would fix that if wanted.

## Stone backs (`stone_back_options_sections.png`)

**Decided (Kai, 2026-12-09/10): flat 2.0 aluminium LED plates**, by the machining session
(`hardware/cnc/led_backs/README.md`; Kai there: "Can you prepare aluminium plates for the back of the LEDs ... make the
slit a little bit bigger"):
- **The plate:** a Ø24 × 2.0 disc in place of the printed LED cap. Its slot is 6.0 × 8.5, so the LED goes in and its
  wires come out, and the cradle's press-fit bore holds the LED. There's no cover behind it.
- **Screws:** M2 now ("the heat inserts that seem to be actually fitting"): Ø2.4 holes at y ±6.8, into the cradles'
  inserts.
- **Set aside:** the disc on a printed body I drew for the same job (`../stone_backs/`, not used).
- **Spacer rings (Kai: "Add spacer rings"):** the printed cradles were made for the 4 mm arm, so their spigot stands
  1.8 behind a 2 mm arm. A 2.0 aluminium ring (Ø24, bore 20) behind each arm's ring takes that up, and the flat back
  bears on the ring 0.2 behind the spigot. The four rings and four backs are one program:
  `hardware/cnc/led_backs/nc/led_backs_x4_rings_x4_ONE_FILE_T2_T1.cnc`, 66.0 × 132.4 of 2.0, 19 min.
- **In the master (2026-12-10, saved as v20):** `stone_bodies` builds the cradle (its spigot back at
  `STONE_Z` + 0.2), the ring, the flat back and the LED. There's no printed cap and no oak cover any more. All four
  stones are rebuilt; `check` finds 0 among 268, and `meshcheck` 0.

The options as researched first, for reference:

The oak LED covers behind the stones were never cut; they're still stand-ins.
- **Recommended:** a Ø28 × 2.0 aluminium back disc with two countersunk M3, on a thin printed or oak body. Add a
  2.0 aluminium spacer ring (OD 28, bore 20) behind each 2 mm arm ring, so the arm and ring make the 4 mm the printed
  cradles and caps were made for. Both cut from the 2.0 sheet in one setup, about 20–25 min for four.
- **Not worth it:** solid aluminium covers from the 15 mm stock. They're 9.1 g each against 2.6 g in oak, and need
  2–3 h of milling, mostly facing.
- **Insulation:** heat-shrink every LED leg joint inside metal, and chamfer the wire slot. A bare leg on the arm
  can short.

## The wing carriage in metal (`carriage_metal_stack.png`)

**Not as one block from 15 mm.** Its comb slots run sideways and its rack teeth up and down, and the tooth gaps would
be 7.6 deep and 0.83 wide.
- **What works:** a stack from the 2.0 sheet. The cam plates' tabs act as the comb, with two spacer plates and two
  rack plates carrying her teeth, and two M3 × 16 socket heads.
- **What it needs:** a 0.8 flat end mill for the teeth. They were checked as a 0.8 bit would cut them: still 0.144
  least, in mesh over the whole travel.
- **What it buys:** the cassette clamped in metal, no shims, bolts good for 0.4–0.5 N·m. The gain is modest; the
  printed carriage works.

## Other structural candidates (`base_aluminium_fin.png`)

1. **The wing fin and pad plate** from 15 mm:
   - **The view:** a 6 mm aluminium fin on the fin's outer face cuts the base's view blocking from 45.3% to 35.6%
     (right eye, folded), and from 46.2% to 37.1% on the left.
   - **The cost:** it's slimmer and shows bare metal, against Kai's "solid frame clad in oak" rule, and the joint
     from fin to frame block isn't designed yet.
2. **Her leaf** (the turntable's bearing plate) from 15 mm, faced to 3.6. No geometry change; the brass sleeve then
   runs in aluminium.
3. **Not worth it:** the oak block (+22 g on the swinging head, and it doesn't fit 15 mm stock) and the sector riser
   (PLA is far from its limit there).

## Open questions for Kai

- **What's been cut:** did the three-arm program run, did the right cam plates finish, and has the 73 × 140 blade
  plate run?
- **Stock and bits:** what size is the 15 mm stock, and do tomorrow's bits include a 0.8 flat end mill?
- **Screws:** are his M3 countersunk heads 6.0 (DIN 7991) or about 6.7 across?
