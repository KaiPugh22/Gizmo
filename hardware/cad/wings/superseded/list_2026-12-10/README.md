# The wings

Her "4646 Geared Swing", finished and fitted to the crown, one on each side. Each wing folds out at the side of the
head. Her turntable spins it in, forward and across the front of the eye. Then the blades go up and fan out over it
(Kai, 2026-12-09: "the turntable's meant to be spinning in from the side, and then the arms go up and fan out").

**v3 (2026-12-09, Kai's second round)** keeps her mechanism and rebuilds what holds it, for the Z1:
- **6061 plates** for the blades and cam plates.
- **Oak** for the housing and caps.
- **M3 bolts and spacers** in place of pins.
- **A solid printed frame** in place of v2's thin strut.
- **A mirrored left wing**, 21 mm further forward.

v2 (her printed frame and cassette) is kept in `superseded/v2_printed_frame/`, and v1 in `superseded/v1_hinge_across/`.

**Polish (2026-12-10).** Kai asked to shorten and restructure "sector 3" (the riser) "in a more logical way", to sit
"a little bit closer", to remove the block's "step that doesn't need to be there", for a rack "machined downwards"
with tapered bits from his 10 mm aluminium, a "stronger" metal mount from the plate to the wing, to smooth the angle
between the fin and the block "where the gears sit, the plate on that", and "overall some polish". Four design lenses
each prototyped one change, a skeptic reviewed each, and all four went in as one change:
- **The turntable arm** replaces the riser: her half gear and one flat arm in its own plane. The head sits 10 nearer
  the turntable axis (32 behind the blades, not her 42), so across the eye the wing is 10 closer; the base doesn't move
  ("The head").
- **The block's step is gone:** the plate and cap run out flush with the servo boss's end ("The head").
- **The rack is a 5.0 6061 plate** in the cam stack, cut from the top with a tapered ball, and her 16T is drafted to
  match ("Rack").
- **The mount is one piece of 10 mm 6061:** the side plate and the rail block in one, cut from the front in one setup
  ("Base frame").
- **The fin is blended** into its block on R 4, its foot runs down to the block's underside, and its top runs into the
  mount's faces ("Base frame").

Before and after: `docs/polish-2026-12-10.png`. The files as they were: `superseded/polish_2026-12-10/`.

Start with these pictures:
- `docs/wing-sequence.png`: folded, spinning in, across the eye, spread.
- `docs/both-spread-front.png` and `docs/both-in-top.png`: both wings together.
- `docs/head-folded-cap-off.png`: the head with its cap off.
- `docs/base-frame-in.png`: the base frame.
- `docs/plate-nest-R.png` and `docs/engraving-feather.png`: the aluminium sheet and the engraving.

The four views of each pose are in `docs/`. The numbers are in `check.json`. What her file held and lacked is in
[docs/her-design.md](docs/her-design.md).

**Cut so far:** the right and left lower blades, in 2.0 (Kai, 2026-12-09), so the blade geometry is frozen. The rest
of the blades and the cam plates have programs in `hardware/cnc/wing_blades/`. Nothing is printed or committed.

## How it moves

1. **Folded (rest).** The wing lies out at the side of the head, its blades folded together.
2. **Spin in.** Her turntable turns 157.5°. Her 24T pinion turns her half gear 1:1, so that is 157.5° of servo. The
   wing swings forward and round until it lies across the front of the eye. The turntable leans out 16°, so the wing
   also rises as it comes in.
3. **Up and fan out.** Her 16T pinion runs her rack 12 mm, which is 85.94° of servo. The cam plates slide, her three
   slots turn the blades on their followers, and the fan opens: the leading blade rises 47.6°, the middle 26.9°, and
   the lower one drops 8.8°.

Folding reverses it: fan closed first, then spin out.

| Stage | Servo | Gearing | Travel |
|---|---|---|---|
| Spin in (turntable) | MG90S under her leaf | her 24T module 1 pinion on her 180° half gear, **1:1** | 157.5° of servo. 7.5° of teeth spare at the in end, 15° at the folded end. |
| Fan out | MG90S in the oak block | her 16T module 1 pinion (7 thick, drafted) on her rack, now a 5.0 6061 plate | **85.94° of servo = 12 mm** = folded to spread |

**Firmware (2026-12-09)** (`software/firmware/bc_eye`; it compiles, and isn't flashed):
- **Channels:** each wing has two servos now. The swings stay on the old wing channels, LED3 for the left
  (`J22.1`) and LED4 for the right (`J22.2`). The fans go on **LED10, the right, and LED11, the left**. Rev1 doesn't
  bring those out: each needs a hand-soldered wire from U22's pin 17 or 18 (TSSOP-28) to the fan servo's signal,
  with power from `J22` (VACT, GND_MAIN). `hardware/electronics/gpio-allocation.md` has the table.
- **The moves:** `actuators_wings()` runs the four stages in the only safe orders.
  - **Opening:** swing in, right first and the left 30 ms behind; then both fans spread.
  - **Closing:** both fans fold; then swing out, the left (front) wing first.
  - **Where it's used:** the reveal, boot homing (fans fold, then swing out), and the console commands
    `wings in|spread|fold|out` and `wing <rs> <ls> [<rf> <lf>]`.
- **The angles** (`config.h`): the swing 11 to 169 (158 apart: whole degrees round 90, 0.25° past each modelled end, inside the spare teeth), the fan 47 to 133 (86, within 1° of 85.94), the
  left mirrored about 90. The directions assume each pinion was meshed with its servo at the folded angle; if one
  turns the wrong way on the bench, swap its two numbers.
- **Builds:** the 2026-12-06 restructure had broken the build's pre-scripts. Their paths are fixed in
  `platformio.ini`, `tools/gen_pins.py` and `tools/gen_dsp.py`. The build now stops at a real guard instead:
  `config.yaml` (the EEG tuning) has changed since `lib/crown_dsp/src/dsp_params.h` was generated. Regenerating
  it (`tools/gen_dsp.py`) changes the reading's thresholds, so that's Kai's call, not wing work. With the
  pre-scripts skipped, all three builds compile with the wing changes.

**Drive: the followers roll.** Near full spread her slots drive the leading follower at only 6.8° to its own path,
and the middle one at 13.4°. A sliding follower there locks once friction passes tan 6.8° = 0.12 for the leading,
0.24 for the middle; on the lower slot friction helps instead. A steel thread crest on 6061 runs at about 0.15 greased
and 0.5 dry. With grub followers, the leading blade would stall near 28–30° greased instead of 33.6°, and dry the fan
barely opens (the cam-plate check, 2026-12-09, each number re-measured by two skeptics).
- **What each follower is now:** a 681ZZ bearing (1 × 3 × 1.5) on a 1 × 5 hardened dowel, at about 0.01.
- **What doesn't change:** it is still 3.0 in her 3.5 slot, so the slots, the angles and every clearance stay as
  they were. The cam plates were cut before this and are correct as they are.
- **The numbers:** `check.json` → `mech.drive` holds the angle and the locking μ at every 0.25 mm of travel.
- **Why the bearing sits mid-plate:** it is 1.5 wide, centred in its 2.0 plate, so it stays at least 1.25 into the
  plate at both ends of the cassette's ±0.5 float.

**The cam profile is hers, unchanged.** Each slot is the path of its follower under her linear law. Her slot
outlines are copied into the new plates exactly. The followers ride on the slot centrelines with 0.25 mm each side
over the whole travel (`check.json`, `mech.follower_paths`).

## The head (what changed, and why)

Her solids kept as she drew them: the cam slots, the follower positions, the blade outlines' root, both pinions'
tooth profiles, the rack's teeth, the half gear, the leaf, the turntable's 24 along the wing, and both ratios. Her
turntable sat 42 behind the blades; at Kai's request (2026-12-10, "a little bit closer") it is now 32 ("The turntable
arm", below).

| Kai's item | What it is now |
|---|---|
| **1. Caps and a better housing; fix the fan servo** | **Oak block** (20 thick, from 21.5 stock so both faces are milled; two setups). The fan servo drops into a pocket from the front, and its tabs screw onto the block's face with two M2 × 8 into 1.6 pilots. The servo lead leaves through a slot cut from the back, in the boss under the pocket's far end. **The step is gone (2026-12-10):** the 20-deep boss under the servo stood 2.5 proud of the 6-thick plate and the cap at its servo end, and the plate's wall beside the pocket there was only 0.5 (Kai: "the step that doesn't need to be there"). The plate and cap now run out to the boss's end, 2.0 from the pocket (`BOSS_WALL`), so the three are flush there and no wall is under 2.0. The boss's other walls stay 3.0; taking its y ends out to the servo tabs would have cost 1.85 of the green stone's clearance. Its outer back edge has a 4 × 45° chamfer (`BOSS_CHAMFER`): folded, that edge passes the base closest. **Oak front cap** (7 thick) over the whole head, with a 1.0 chamfer round its face. The column nuts are **epoxied** into pockets underneath, exactly a nut deep. Tightening the bolts then pulls the cap down onto the top spacers through them, and the nuts can't drop out while it goes on (the pockets alone would leave the cap held only by friction). |
| **2. M3 bolts instead of pins** | The blade pivot and the rear guide are each **one M3 × 30 countersunk bolt**, up from the block's back into a nut in the cap. The **followers roll**: a 681ZZ bearing (1 × 3 × 1.5) on a 1 × 5 hardened dowel, pressed into a 1.0 hole right through each blade, flush with the visible face and 3.0 below it. The bearing sits centred in its 2.0 cam plate (see "Drive" under "How it moves": a sliding grub would lock). Through holes let every plate be cut in one setup. The hole is on the blade's tail, and the cap's outline is grown to cover every follower end through the whole travel. The cam plates and the rack stack are held by **two M3 × 20 countersunk down from the clamp's top, threaded into cam plate 0** (thread-milled). Grind 1.0 off each tip, to 19, so it ends flush with plate 0's underside and can never reach the oak. There's no insert or nut, because the clamp over plate 2 is only 3.0. Tighten them only to about 0.1–0.2 N·m, with Loctite 243: the PLA under the heads, not the thread, is the limit (it creeps at 0.3 N·m). |
| **3. The cam cassette: machinable or much stronger** | Three **2.0 6061 cam plates**, each carrying her slot exactly. They slide on the two columns' spacers in 6.4 slots: the pivot column at the front and the rear guide at (−19.5, 8), clear of the blade tails. Behind the blades **the rack stack** joins the three plates (2026-12-10, "Rack"): a printed 5.0 spacer on cam plate 0's tab, cam plate 1's tab, **a 5.0 6061 rack plate** with her rack's teeth **along its whole length**, cam plate 2's tab and a printed 3.0 clamp, all on the two bolts. Her rack's seven teeth sat on the wrong end for the direction her slots force the cassette to travel. Trimmed to the stack, only four were left, and the pinion ran off them past 8 mm (found by the 2 mm review). The rack repeats her tooth at her pitch and phase from end to end. Her 16T pinion is 7 thick, drafted over the rack plate. Her spine, T-slot and printed plates are gone, and so is v3's printed carriage with its comb. |
| **4. The slots on the right need far more wall** | Her plates left 0.4 mm behind the slot, on the pivot side. Each plate's outline is now **4.5 mm round its slot** and 4 round each guide slot, in 6061 instead of PLA. |
| **5. Three holes: spacers and a bolt all the way through** | Read as the blade pivot (the three blades' holes). The column from the block to the cap is a spacer, a steel M3 washer, a brass bearing tube carrying a blade, a washer, a spacer, and so on, then a top spacer up to the cap, all on one M3 bolt. The column is clamped hard, and each blade turns freely on its tube with 0.1 end float. **Each tube ends on steel washers** (DIN 433, 6.0 × 3.2 × 0.5, which fit the 6.4 guide slots): on the printed spacers alone the tube's thin end would carry about 125 MPa at a light 0.3 N·m and sink into the PLA until the spacers clamped the blade. The spacers are printed at the lengths the column needs: 3.45, 3.9, 3.9, a 1.0 top spacer up to the cap, and 21.55 for the rear column. They are modelled **Ø6.15**, about 6.3 as printed, a close slide in the 6.4 guide slots. At 6.0 the cassette could yaw about ±2.8° on its two guides, which sit only 8 mm apart along the slide, and that turned every blade with it. Measure a cut guide slot and a printed spacer: the spacer should be 0.05–0.1 under the slot and slide freely. Sand it if it binds. The tubes are 2.1 long: cut each to its blade's measured thickness + 0.1. The first pivot spacer and the rear spacer each have a **Ø9 × 1.0 foot**, wider than the guide slots and 0.5 under cam plate 0. That foot is the cassette's lower stop, so the cassette floats ±0.5 between it and the blades, and each follower stays 2.0 into its plate at both ends. |
| **6. Keep her design's essence** | Same mechanism, same law, same slots, same layout, same gears. Only the material and what holds it changed. |
| **7. Blades about 100 long** | All three are now **100.0 mm** (hers were 127, 90 and 77). Beyond 10 mm from the pivot each one's feather is stretched along its length (×0.74, ×1.15, ×1.43) and widened (×1.20, ×1.35, ×1.45). Her root, pivot and follower positions stay. Every inside corner is R ≥ 1.65 for the 3.175 bit. |
| **8. Build all the caps** | The oak front cap; the oak block; the oak **servo cap** under the swing servo, reshaped to the base frame's outline ("the big cap"); and the oak **fin panel** on the fin's outer face. |
| **9. The open issues** | See "Open". |

**The layer stack** (her frame: blades pivot on +Z, so from the face outward):

| | z (her frame) |
|---|---|
| oak block (back face 22 deep at the servo, 6 elsewhere) | −22 / −8 … −2 |
| cam plate 0 | −0.5 … 1.5 |
| leading blade | 2 … 4 |
| cam plate 1 | 6.5 … 8.5 |
| middle blade | 9 … 11 |
| cam plate 2 | 13.5 … 15.5 |
| lower blade | 16 … 18 |
| washer, then the top spacer | 18.05 … 18.55, 18.55 … 19.55 |
| oak cap | 19.55 … 26.55 |

Behind the blades, the rack stack: the printed spacer 1.5 … 6.5 (on cam plate 0's tab), the rack plate 8.5 … 13.5
(between cam plates 1 and 2's tabs), the printed clamp 15.5 … 18.5 (over plate 2's tab).

**The turntable arm (2026-12-10; Kai's "sector 3": shorten it and restructure it "in a more logical way").** It was a
30 mm printed post on her half gear. Her turntable axis sat 42 behind the blades, right under her fan servo; when v3
moved that servo up into the oak block, the post filled the space it left. It stood 4.5 off the gear's plane, joined
to her hub by a 3 mm overlap, 57.5 mm² at its thinnest, and printed on tree supports.
- **Now:** her half gear and one flat arm in the gear's own plane (W y −11 to 1.5, so 12.5 thick), straight from her
  hub to the oak block: the hull of a R 7 root round the axis and a 20 × 6 top under the block (`ARM_*`). It is at
  least 193 mm² everywhere, and 12.5 deep along the weight. It prints flat on its underside, teeth and arm on the bed,
  with no supports. Her teeth, the 1:1 mesh with her 24T and the 157.5° swing are untouched.
- **Three inserts:** two M3 at the block screws (M3 × 10 countersunk down from the block's face, as before), and the
  turntable screw's, in the arm's top face over the axis. The turntable screw is now an M3 × 16 socket head, 3.9 into
  its 5.0 insert. The arm's top sits on whatever face the block puts under it (`block_back_z`): the thin plate's, z −8.
- **The axis is 10 nearer the head:** 32 behind the blades. The base stays exactly where it was: `PIVOT_IN` y drops by
  the same 10 (176 → 166), so the axis point on the crown is still (75.07, 134.0, −42.62) and every base part's box is
  unchanged. The rule: moving the axis d toward the head is `TURNTABLE` z + d, `HB_T` z + d, `PIVOT_IN` y − d.
- **What it gives:** across the eye the wing sits 10 closer (the cap's front, crown y 202.6 → 192.6; spread, the blades'
  front 194 → 184). Folded, the blade tips come in 3.7 (x 184.2 → 180.5); folded is still mostly sideways, which only a
  different fold (`TILT`, or the swing's folded end) could change.
- **What it costs:** folded, the block passes the base closer (the 24T pinion 3.29, was 15.1; the fin panel 4.67 and
  the base frame 4.78 thanks to the boss's chamfer, 2.35 without it). The swing servo must stay within about 6° of the folded end: the block meets the 24T 8° past it
  ("Checks"). A little more of the wearer's view is blocked across the eye. The "closer" lens also offered 9 mm back
  with a cranked fin; that wasn't taken, because the drop gives all the folded gain and half the in-pose gain with the
  base untouched.

**Plates are 2.0** (Kai's 6061 plate, 2026-12-09; the design started at 3.0). Her pitch was 6.8, now 7.0, and it was
kept when the plates went to 2.0, so the block, cap, rack and servos didn't move. Each cam plate moved up
1.0 to stay 0.5 under its blade. The spread servo and rack moved 3 mm further out
than hers to fit the rack stack between the blade tails and the pinion.

## Rack (Kai, 2026-12-10: "machined downwards" with tapered bits from his 10 mm aluminium)

**Pending Kai's measured angle per side and tip radius of the real bit** (below: the numbers assume one).

The rack is a **5.0 6061 plate** in the 5.0 gap between cam plates 1 and 2 (W z 8.5 to 13.5), faced from his 10 mm
stock. It carries her module 1 teeth at her pitch and phase along the stack's whole length, and two Ø3.2 holes for the
same two M3 bolts. The cam plates, blades and pinion position don't change. A printed 5.0 spacer under plate 1 and a
printed 3.0 countersunk clamp over plate 2 replace the carriage and its comb. Every part is a plain cut from the top.
The fan servo carries 1.3 g more (5.2 g against the carriage's 4.0 g), nothing to an MG90S.

**What a tapered ball leaves.** Cut from the top, a tapered bit can't leave a vertical wall: its cone is wider than its
tip by h·tan(angle), so the flank leans back toward the face the bit enters. Her profile is exact at the far face (on
the spoilboard, the bit's tip 0.3 below it, `RACK_OVERCUT`); at the near face the toothed edge is set back 0.175 (2° a
side, 5.3 deep). The ball leaves a R 0.25 fillet in the root corners at the far face, growing to R 0.43 at the near
face. `rack_plate` models it that way: 10 slabs in the checks and 20 in the part, each with the least set-back over its
height, so the model has more metal than the real cut and the clash test errs safe.

**The 16T is drafted to match.** Over the rack plate her pinion's profile grows by the same set-back at each height:
its tips grow just as far as the rack's roots recede, so the root clearance stays and the whole 5.0 face bears. With
her plain 16T only the far 1–2 mm would carry the load; at a stalled MG90S (about 27 N) that is roughly 100 MPa in a
PLA tooth, against about 13 MPa over 7 mm before, so a jammed blade would chip it. While the bit cuts with its cone over
the whole plate (true for the assumed bit) the set-back is linear and the 16T is an exact 2° draft; a bit whose ball
reaches above the far face falls back to slabs. As printed (flipped, top on the bed) the draft narrows going up: no
overhang.

**The bit, `TAPER` in `wings.py`:** assumed a tapered ball, 0.5 tip (R 0.25), 2° a side, 1/8 in shank. Measure the real
one before any CAM, set `TAPER`, rebuild and re-run the checks; the rack plate and the 16T both follow it.
- The tip radius must be 0.38 or less (`rack_plate` asserts it), or the fillet reaches her active flank; 0.59 or less
  just to reach the 0.83 root land.
- The set-back at 5.3 deep is 5.3·tan(angle): 1° 0.09, 2° 0.18, 3° 0.27 (the most `rack_plate` allows), 5° 0.46 (a
  0.42 tooth). A 10–15° carving taper wipes the teeth out.
- The flutes must cut 5.3 deep (the cone is 0.85 across there at 2°), on a 1/8 in shank at the Z1's fixed 20 stick-out.
  Uncoated or ZrN for aluminium, the maker's feeds, and the runout at the tip.

**Making it:** the far (nominal) face down on the spoilboard, tape and clamps. The toothed edge first, with the tapered
ball: the gap is 2.47 wide at the tip line, so T1 can't get in and the ball pockets each of the 8 gaps (allow 30–60 min
a rack). Then T1: the two holes (plunge; Ø3.2 locates the rack within ±0.12) and the outline, freeing cut last, no tabs.
Face the stock to 5.0 ±0.03 and print the spacer to 5.0 ±0.05, and measure both: plate 2's height now carries the
spacer, plate 1 and the rack together. The exit burr lands on the far face's teeth, the working edge: deburr it about
0.1.
- **The left rack is the mirrored profile,** cut the same way, far face down: on both wings the far face is the plate-1
  side (checked on the crown: the larger section, her profile, is next to plate 1 on each). The left 16T is the
  right's, mirrored.
- **Tighten with the rack plate pushed +x,** away from the pinion: the most backlash.

## Base frame (Kai, in Fusion: "that thin tube is not gonna hold the whole thing")

The base is the leaf, the swing servo and the 24T pinion. It sits in **a printed frame**, which slides onto the
dovetail of **a one-piece aluminium mount** in the crown's front joint:
- **Block:** a 7 mm block between the swing servo's tabs and her leaf. The leaf screws onto it with three M3 × 8
  countersunk into inserts, all inboard of the servo. The servo's tabs are clamped between the block and the oak cap
  below by two M2 × 16.
- **Fin:** a solid fin from the block straight up toward the right hub cover. It is 13–16 mm across and 10–20 mm
  deep, where v2 had a Ø6 tube. Its top has a **dovetail groove** along y, open at its back and closed 0.2 in front
  of the mount (the fin's stop).
- **The fin is blended into its block (2026-12-10; Kai: smooth the angle between the fin and the block "where the
  gears sit, the plate on that").** The block's top is tilted 16°, and the fin's straight faces met it at sharp angles;
  its flat foot also hung 5.65 below the block's top past the block's end. Now the fin runs into the block's top on a
  R 4 fillet along its outer and front faces (`FIN_BLEND_R`), and its foot goes down to the block's underside
  (`FIN_FOOT_Z`), flush. The fillet is made on the plain fused body, before the holes (OCC won't fillet it after).
  Its front face no longer has a beak at z −30 (126 → `FIN_FRONT` 120.5).
- **The mount (2026-12-10; Kai: a "stronger" metal mount from the plate to the wing):** one piece of **10 mm 6061**,
  6.2 g, cut from its front face in one setup with the stock's own rear face on the bed (`mount`, `MOUNT_*`). It
  replaces the 2.0 side plate and the printed rail block, and with them the weak spots: two countersinks in the 2.0
  plate with 0.7 between them, two heat-set inserts in PLA, and a dovetail whose thinnest plastic wall was 1.77.
  - **The web** is the old side plate: 2.0 thick, crown x 31.2–47.3, up to z −0.8, right behind the eye back plate's
    ear, clamped by the ear's own two bolts between the ear and the straight arm's tab. The stack at each ear bolt,
    front to back: the hub cover (the outer bolt only), the ear, the web, the arm's tab, then the PLA saddle. The
    saddle's recess for it is open out of its bottom, and the straight arms sit 1.0 further back
    (`hardware/cad/master`: `SIDE_*`, `saddle_body`, `arm_frame`). Its bottom edge is now at z −24.5 (`SIDE_Z`).
  - **The rail block** below the web is solid metal, in front of it to the stock's front face (y 106.65–114.65). Its
    top steps up from the web to 0.3 under the hub cover, following the cover's underside, and stops at z −14
    inboard, where the cover rises toward the eye's flat back plate and saddle. The profile comes from the master's
    own hub cover mesh: the lowest point of the underside across the mount's y range, found by vertical rays, each
    side's cover read separately. The exact B-rep check against a solid sewn from that mesh is `check.json` →
    `pad_seat`.
  - **The dovetail rail** runs its full 10 along the underside, its outer flank flush with the mount's edge (x 47.3),
    its inner flank 14.7°, neck 7.3, base 9.0 (`RAIL`). The fin's inner wall round the groove is 2.8–3.2; its outer
    wall tapers from nothing at the top, where the fin's face runs into the mount's, to 2.5 from z −30 down, where a
    hanging load presses it (the old printed rail's thinnest wall was 1.77). T1 can't leave a sharp inner neck, so it
    has a Ø3.4 dog-bone (`RAIL_DOGBONE`); deburr the knife edge it leaves on the rail's inner flank.
  - **The lock:** one **M3 × 10 countersunk** along −y, in through the fin's front wall into an M3 thread tapped
    6.5 deep in the rail's front face (5.8 of thread engaged). It stops the frame sliding off forward. A straight Ø3
    driver reaches it with the wing folded and all the way to t 0.75 of the swing in, on both wings (the old lock
    took a 2 mm L-key, folded only). Its head sits in a Ø6.4 counterbore, 10 long (10.5 on the left, whose fin's
    front slopes further forward).
  - **The fin's top runs into the mount:** its outer face comes in to the mount's edge (x 47.3) at the top, sloping
    out to the oak panel's x 50 by z −30 (the panel stops at −31.5), and its front comes back to 1.2 in front of the
    groove's end (y 116.05). The ledges where the fin met the aluminium (2.7 outboard and 5.85 in front, in the first
    one-piece version) are now 0 outboard and 1.45 in front (1.53 on the left), and the slope. The groove's 0.2
    clearance opens the fin's outer face over its top 0.4.
  - **Making it:** T1 for the outline through (10.3 deep, inside its 12 flute at 20 stick-out) and the step down to
    the web; the web is the floor of an 8.0 pocket, so set the floor from the measured stock (2.0 ±0.05), or face the
    front first. The ear's two Ø3.4 holes. The lock: a T2 spot, then hand drill 2.5 and tap M3, 6.5 deep (T17 needs a
    4 mm collet the Z1 doesn't have). About 30–50 min a mount, against 5 min for both old side plates.
  - **Nothing screws into the oak hub cover.** Taking off the eye or a hub cover drops the wing: slide the wing off
    its dovetail first (lock screw out). The ear bolts are all that hold the mount.
  - **The mount can't turn.** The two ear bolts sit side by side, so clamp friction is what stops it turning
    outboard-down. Friction is several times the 5 g moment. If it ever slips, the saddle's recess stops it at 1.7°.

The fin can't carry the mounting screws: under it are the servo and its cap, so no driver can reach a screw from
below once the frame is on. Hence the separate mount.

The fin runs through the one free channel there, found by a voxel map of everything the swing sweeps plus the master
and the head (inboard of the base, beside the 24T pinion). It is clad with a flat 4 mm **oak panel** on its outer
face: z −46.5 to −31.5, every inside corner R 1.65, two M3 × 8 countersunk into inserts, one setup from the outer
face. The **oak servo cap** below has the block's outline, so the base reads as oak with a printed band between. Its
lead slot is cut from the bottom and breaks out through the end wall.

**Closer (2026-12-10).** Only the head moved: 10 nearer the turntable axis ("The turntable arm"). The base, its fin
and the mount stay exactly where they were. The scans behind it, against the current headband (the cached scene still
holds an old θ 74 hook arm, so the older "7 mm back gives 0.2" was measured against an arm that is gone):
- with the head 10 nearer, the folded cap is 6.3 from the band (its rim arm) and 13.1 from the worn under-eye arm;
- moving the whole wing back is limited by the base's oak servo cap reaching the worn under-eye arm and the head model
  (12 back gives 2.5);
- moving it inward is limited by its own rail block (3 in gives 0.27).
The "closer" lens's extra 9 mm back needed a cranked fin, the joint Kai asked to smooth; it wasn't taken.

**Turntable axle.** Her sector turns on a 4 × 0.45 brass sleeve in her leaf's bore. The sleeve is 4.1 long,
clamped between the sector's hub and an M3 washer under the leaf by an M3 × 16 socket head into an insert in the arm's
top face, over the axis. The hub is bored for M3 only, so the sleeve bears on it. That leaves 0.5 of axial play (her
0.4 under the hub, plus 0.1), where v2 had 3 mm.

## Both wings (Kai: "symmetric on both sides ... their placement might have to just be a little bit different")

The left wing is the right's **mirror image, 21 mm further forward** (three layer pitches), so the two fans pass one
behind the other over the eye. Its base moves forward with it, so it has **its own fin**, running diagonally back to
the mount under the left hub cover (`FIN_L`), blended into its block the same way. The crown's outer parts are
mirror-symmetric to within 0.4 mm, so the left mount seats as the right does; its rail block reads the left cover's
own underside. Its rack plate is the mirrored profile, far face down ("Rack"), and its lock's counterbore is 10.5
long, to clear its fin's deeper front.

**The firmware rule: the right (back) wing leads in, or moves with the left; the left never arrives ahead of it.
Folding is the reverse.** From `check.json`, `left.orders_point_cloud`:

| Order | Least gap |
|---|---|
| Together | 4.88 at t 0.9 by point cloud (5.0 before the head moved 10 closer); 5.0 in B-rep across the eye (the right's lower blade behind the left's leading blade, one layer apart, `left.pair_brep`) |
| The left lagging 0.1 | 5.0 |
| Right first, then left | 5.01 |
| Left 0.1 ahead of the right, or left first | **0.06 and 0.09: they touch**, within the point cloud's 1 mm sampling (the right's head passing behind the left fan) |

At 24.5 mm forward the gap would be 8.5 mm, but the left wing would stick out further. Files for the left wing:
`step/left/*_L.step` and `stl/left/*_L.stl` (mirror images of the right's parts), plus `step/wing_L_on_crown_{folded,in,spread}.step`.

## Engraving on the blades (Kai chose the feather: "bit thicker, bit deeper, bit more obvious")

`docs/engraving-feather.png` is the depth map. On each blade's visible face it has:
- **a shaft** down the blade, tapering from the root to the tip;
- **tapered barbs** either side, deepest where they leave the shaft and running out to nothing, about 2.5–3.0 apart;
- the odd split in the vane, as real feathers have.

**Depths.** The picture and the stroke data hold the design depths, drawn for 3.0 plate: the shaft 1.0 at the root to
0.35 at the tip, the barbs 0.65. On Kai's 2.0 plate the CAM cuts 0.65 of each (`blades_nc.py`, `ENG_SCALE`), so as
cut the shaft is **0.65 deep at the root to about 0.23**, and the barbs **about 0.42**. The 30° V-bit (T2) leaves
0.65 deep about 0.65 wide (0.35 + the 0.3 tip). Every stroke is clipped where its groove's edge would come within 0.6
of the outline, in the stroke data itself (measured: 0.600 least). Shallower cuts are narrower, so the margin only
grows. It starts 9 mm out from the pivot, beyond the cap.

The strokes are data for the CAM: `engraving/feather_<blade>.json`, polylines of (x, y, depth) in each blade's own
frame, and `*_L.json` for the left wing's mirrored blades. They come from `engraving.py`.

**One setup.** The engraving, the follower spots, the 4.1 bore and the outline are all cut from the visible face (see
"Plates"). The 1.0 follower holes are then hand drilled at the spots.

The other two ideas, `docs/engraving-stars.png` (star-chart sparkles) and `docs/engraving-flow.png` (lines following
the edge), are kept as pictures only. No borders on any of them. The engraving isn't in the STEP files yet; the CAM
reads the strokes.

## Plates (Kai: "What size stock ... are the plates built at? What's the length of each one? And are the cams set up for them?")

**Stock.** All six plates of one wing go on one sheet of **2.0 mm 6061**: 150 × 145 for the right, 150 × 150 for the
left (its mirrored parts nest a little differently). A 150 × 150 offcut per wing does it, or a 300 × 150 cut in two for both wings. The layout is
`docs/plate-nest-R.png` and `-L.png`, with the parts as laid out in `step/plates_{R,L}.step` and the numbers in
`wings.json` → `plates`, all written by `plates.py`.
- **Gaps:** 9.2 between parts. That is each part's own 3.175 channel, twice, plus a 2.85 web left standing, so the
  waste stays joined to the frame for the last freeing cut. Measured exactly on the finished layout, the least gap is
  9.2.
- **Edges:** 10 to the sheet's edge, for tape and clamps.
- **Range:** the program spans up to 132 × 129, inside the Z1's travel (about 175).

**One setup, face up, no flip.** No plate has a feature on its underside:
- **Blades:** visible face up. The feather engraving, a T2 spot at the follower and the 4.1 pivot bore all come from
  the top, then the outline. The 1.0 follower hole is hand drilled at the spot afterwards: there's no 1.0 bit for the
  Z1 since T5 snapped.
- **Cam plates:** her slot, the two 6.4 guide slots and the bolt holes, all through. Cam plate 0's two bolt holes are
  2.5 pilots, thread milled M3.

| Plate | Length × width, mm |
|---|---|
| Leading, middle, lower blade | **100 × 17**, **100 × 19**, **100 × 17** (hers: 127, 90, 77 long) |
| Cam plate 0 (leading), 1, 2 | 39.5 × 35.5, 36.2 × 34.4, 36.2 × 34.4 |

**The cams drive the shortened blades unchanged.** A cam only ever sees its blade's follower and pivot. Both stay
exactly where she put them: her follower centres at (−8.09, 8.31), (−9.24, 3.82), (−9.08, −2.00) in each blade's
frame, and the pivot at the origin. The blade changes only beyond 10 mm from the pivot, on the far side from the
follower. So her slots, copied exactly, still give her angles:
- folded at 12 mm: −14.0°, −23.0°, −33.0°;
- spread at 0 mm: +33.6°, +3.9°, −41.8°.

`check.json` → `mech.follower_paths` shows each follower's centre on its slot's centreline (0.25 each side) over the
whole travel. The shorter blades are lighter, so the fan servo has less to do.

## Parts (each wing)

| Part | Material | File (`step/`, `stl/`) | Size, mm |
|---|---|---|---|
| Leading, middle, lower blade | 6061, 2.0 plate | `blade_*` | 100 × 17–19 |
| Three cam plates | 6061, 2.0 plate | `cam_*` | 36–40 × 34–36 |
| Rack plate (her teeth, cut with a tapered ball) | 6061, faced from 10 to 5.0, far face down | `rack_plate` | 12 × 24 × 5 |
| Rack stack: spacer under cam plate 1, clamp over plate 2 | PLA, printed flat | `cassette_spacer`, `cassette_clamp` | 9.25 × 24 × 5, × 3 |
| Housing block | oak, 20 (from 21.5 stock) | `block` | 58.6 × 34 × 20 |
| Front cap | oak, 7 (resawn, or faced down from thicker stock) | `cap` | 58.6 × 34 × 7 |
| Spacers (3.45, 3.9, 3.9, 1.0 top, and 21.55; Ø6/Ø3.3; the 3.45 and the 21.55 have a Ø9 × 1.0 foot) | PLA | `spacers` | |
| Assembly shim (a fork, two per wing; used only while assembling) | PLA | `assembly_shim` | 20 × 14 × 2.4 |
| Turntable: her half gear and the flat arm to the block, one part; hub bored M3; three inserts (two for the block, one for the turntable screw in the arm's top face) | PLA, printed flat on its underside, no supports | `sector` | 26 × 37 × 12.5 |
| Her 24T and 16T pinions (the 16T now 7 thick, drafted over the rack plate) | PLA | `pinion24`, `pinion16` | |
| Her leaf | PLA | `leaf` | 41 × 16 × 3.6 |
| Base frame: block and fin, blended (crown frame) | PLA | `base_frame` | 48 × 39 × 42 |
| Mount: the 2.0 web (the old side plate) and the rail block with the dovetail, one piece (as cut: front face up) | 6061, 10 plate, one setup from the front | `mount` | 16.1 × 30.2 × 10 |
| Fin panel | oak, 4 (resawn) | `fin_panel` | 15 × 14 |
| Servo cap ("the big cap") | oak, a 20 offcut, two setups (the 18.4 outline is cut half from each face) | `cap_servo` | 23.5 × 35 × 18.4 |
| Whole wing on the crown, each body named and coloured by material | | `wing_on_crown_*.step`, `wing_L_on_crown_*.step` | |

One 2.0 6061 sheet takes six plates per wing. Volumes and sizes: `wings.json`.

**Machining** (the blade programs are in `hardware/cnc/wing_blades/`, README there; a separate machining session, "Wing metal parts: Z1 machining helper", writes the cam plates' CAM and helps at the machine):
- **The 10 mm aluminium** (the mount, and the rack plate faced to 5.0): **T1** for the outlines, the step and the
  holes; the rack's teeth with the **tapered ball** ("Rack"); the lock's thread by hand after a T2 spot.
- **The 2.0 aluminium** (blades and cam plates): **T1**, the single-flute O 3.175, for every outline, bore and slot;
  **T2**, the 30° V-bit, for the engraving and the spots; the **M3 thread mill (T17)** for cam plate 0's two bolt holes
  (or drill 2.5 squarely and hand tap). The blades' 1.0 follower holes are hand drilled. Never T20 on the metal: every pass in 2.0 is shallower than its ~3 mm up-cut zone, which packs
  chips and snaps it. The programs and their limits are in `hardware/cnc/wing_blades/README.md`.
- **The oak** (block, caps, fin panel): **T20, the 3.175 compression bit**, for the outlines, holes and pockets, in
  passes of 6 or more; **T3, the 90° chamfer**, for the countersinks; **T9, the 2.0 corn bit**, for the R 1.0 corners
  of the nut pockets in the cap. Programs in `hardware/cnc/wing_oak/`, now out of date for the block, cap and fin
  panel (2026-12-10). The block's 4 mm boss chamfer needs its own operation: T3 in about three stepped passes after
  that side's outline slot is cut, or a 3D pass.
- **T2 spot, then a hand drill:** the four Ø1.6 M2 pilots in the oak (block and servo cap). There is no bit for them.

The gears stay printed. Cutting the pinions' module 1 teeth would need a **0.8 mm** end mill (the rack's gap is
0.84 at working depth); the rack itself is cut from the top with the tapered ball ("Rack").

### Fasteners and bought parts (each wing)

| | Qty | Where |
|---|---|---|
| MG90S | 2 | swing (under the leaf) and fan (in the oak block) |
| M3 × 30 countersunk + M3 nut | 2 | pivot column and rear column, up from the block's back into nuts in the cap |
| 4 × 0.45 brass tube | 3 × 2.1, 1 × 4.1 | blade bearings; turntable sleeve |
| M3 washer | 1 | under the leaf on the turntable axle |
| M3 washer, DIN 433 (6.0 × 3.2 × 0.5) | 6 | both ends of each blade's bearing tube |
| Epoxy | | the two column nuts into the cap |
| 681ZZ bearing, 1 × 3 × 1.5 | 3 | the followers (not on hand; check the size when ordering) |
| 1 × 5 hardened dowel pin | 3 | follower axles, pressed into the blades |
| Loctite 638 (retaining) | | the pins into the blades, the bearings onto the pins |
| M3 × 20 countersunk, 1.0 ground off the tip (19) | 2 | the rack stack (clamp, rack plate, spacer) down into cam plate 0 (threaded) |
| M3 × 10 countersunk + heat-set insert | 2 | block onto the turntable arm |
| M3 × 16 socket head + heat-set insert | 1 | turntable axle into the insert in the arm's top face (not in the parts on hand; a countersunk on the washer works) |
| M3 × 8 countersunk + heat-set insert | 3 | her leaf onto the base frame |
| M3 × 10 countersunk | 1 | lock: through the fin's front wall into the mount's rail, tapped M3 6.5 deep. A straight driver reaches it folded and swinging in. |
| M3 × 8 countersunk + heat-set insert | 2 | oak fin panel |
| M2 × 8 | 2 | fan servo's tabs into the oak block (1.6 pilots, 6 deep) |
| M2 × 16 | 2 | swing servo: down through the base frame and its tabs into the oak cap's rim (1.6 pilots, 9.5 deep) |
| M2 horn screws (with the servos) | 2 | pinions onto the splines |

M3 lengths assume the countersunk M3s on hand come in these lengths. Check before cutting the block and cap.

## Assembly (each wing)

The head is stacked on its two column bolts, standing up from the block. The cam plates' guide slots are closed, so
each plate has to come down over the columns, with its blade in between.

1. **Blades:** press a 1 × 5 dowel into each follower hole from the visible face, flush, with Loctite 638 (3.0
   stands below). Then glue a 681ZZ's inner ring onto it, also with 638, 0.75 below the blade's underside: use a 0.75
   shim. Glue only the inner ring, and check the outer ring spins free.
2. **Block:** press the arm's three inserts first (two in its top for the block, one in its top face over the axis for
   the turntable screw). Screw the arm on (two M3 × 10 down from the block's face). Do this first: cam plate 0 covers
   those screws from now on. Drop the fan servo into its pocket and screw its tabs down (M2 × 8)
   before the pinion goes on, because one tab screw is under the pinion.
3. **Columns:** push both M3 × 30 up through the block from its back, so they stand as posts. Slide the 21.55 spacer
   onto the rear post.
4. **Stack, from the block up:**
   - the 3.45 spacer on the pivot post, foot down (the 21.55 on the rear post went on foot down in step 3);
   - cam plate 0, down over both posts;
   - a washer, a bearing tube, then the leading blade, its follower into cam plate 0's slot, then a washer;
   - an **assembly shim** on the leading blade, its slot round the pivot post, pointing away from the follower;
   - the 3.9 spacer, and the **cassette spacer** on cam plate 0's tab, its holes over the two threads;
   - cam plate 1, which rests on the shim at its working height and on the cassette spacer at its tab;
   - a washer, a tube, the middle blade (follower into cam plate 1's slot), a washer;
   - the **rack plate** on cam plate 1's tab, teeth toward the fan servo, far face (her profile) down;
   - the second shim on the middle blade, the 3.9 spacer, cam plate 2, a washer, a tube, the lower blade, a washer;
   - the 1.0 top spacer, and the **clamp** on cam plate 2's tab.

   The shims are there because at 2.0 each cam plate sits 2.5 over the blade below it. The spacer and the rack plate
   hold each plate's tab end, but its centroid is about 11 mm inboard (x −12), so without the shims the pivot end
   drops the 2.5 onto the blade below and the followers can't reach their slots.
5. **Bolts:** two M3 × 20 (ground to 19) down through the clamp, rack plate and spacer into cam plate 0's threads.
   Push the rack plate +x, away from the pinion, while tightening (0.1–0.2 N·m). Pull both shims out sideways.
6. **Pinion:** her 16T pinion (drafted, its wide end up) onto the fan servo's spline, meshed with the rack: fan
   folded, servo at its folded end. Horn screw in.
7. **Cap:** epoxy the two nuts into its pockets the day before. Cap on, M3 × 30s tightened from the block's back. Run the fan servo through its
   travel.
8. **Turntable:** sleeve through the leaf, washer under it, M3 × 16 up through the hub into the insert in the arm's
   top face (pressed in step 2).
9. **Base:** swing servo into the oak cap. Base frame on top, two M2 × 16 down through it and the tabs into the cap's
   rim. Leaf onto the frame (three M3 × 8), with the 24T pinion on the spline, meshed with the wing folded and the
   servo at its folded end.
10. **On the crown:**
    - When the crown's front goes together, each mount's web goes over its straight arm's tab, in the saddle's
      recess, under the eye back plate's ear. The ear bolts clamp it: the inner M3 × 12, then the outer M3 × 16
      through the hub cover.
    - Slide the base frame's groove onto the rail from the front until its stop meets the rail, fit the lock screw
      (M3 × 10, in from the fin's front), and screw the oak fin panel on. Nothing is drilled into the hub covers.
11. **Leads:** the fan servo rides on the turntable. Leave a loop round the axle for the 157.5°.

## Checks (`check.json`; `wings_check.py all`)

Numbers as of the polish (2026-12-10, `wings_check.py all`, 15 min); the 2026-12-09 figures are in brackets.

- **The mechanism against itself**, over the full cam travel: no clash. The followers run 0.25 in their slots, and
  the cam plates 0.2 on the column spacers. 191 pairs (167).
- **Everything that swings against the base**, over the whole motion: no clash. The base frame is 0.75 from the
  turntable washer, 1.43 from the 24T pinion and 4.05 from the sector. The turntable has 0.1 at the washer and 0.4
  under the hub (its axial play). The only overlaps are the intended spline press fits and threads (`press_fits`).
  The fin sits 0.1 under the mount's rail block (the dovetail fit) and 0.15 from its web.
- **Folded, the head passes the base closer** (the turntable arm): the block is 3.29 from the 24T pinion (15.1), 4.19
  from the leaf at t 0.42 (11.8), 4.78 from the base frame (6.12), 4.67 from the fin panel (6.2) and 10.7 from the
  mount (6.66 from the old printed rail block, which reached out to x 55). The chamfer on the boss's outer back edge
  and the boss's end moving 1.0 in are what keep the fin panel and base frame above 4.
- **Fold overshoot: keep the swing servo within about 6° of the folded end.** Past it the block meets the 24T pinion:
  2.61 at 2° past, 1.69 at 4°, 0.80 at 6°, 0.03 at 8°, and a 1.24 mm³ clash at 10° (before the
  polish it was still 1.5 clear at 10°). Her teeth run 15° past folded, so nothing else stops it there. The
  firmware's 0.25° past each modelled end is well inside.
- **Gears:** both mesh without overlap at every pose, and both are truly in mesh: turned off phase at every step,
  each pinion hits a tooth both ways (±3° for the 24T over the whole swing). The turntable runs at 0.161.
  - **The rack**, B-rep in 3D on the 10-slab model: 0.126–0.130 at the 9 mech poses. The slabs keep the least
    set-back over each 0.5, so the model has up to 0.017 more metal than the real cut.
  - **In 2D sections** at 51 poses, s −0.25 to 12.25 (`mech.rack_2d`), between the rack plate and the drafted 16T:
    0.142 at the far face, 0.149 in the middle, 0.135 at the near face (0.144 before, at the far face only: the plain
    16T would bear only there). **±2° off phase hits a tooth at all three heights at every pose**, so the whole face
    bears. With the rack 0.14 toward the pinion (a Ø3.2 hole's slop) the least is 0.078.
  - An overlap check alone had passed a pinion with no tooth in reach, which is how the 4-tooth rack got through. The
    sliced rack and the drafted pinion are too slow for B-rep at 51 poses, so the in-mesh test is in 2D sections
    (`wings_check.rack_in_mesh`).
- **End stops:** the fan's stops are her slot ends. A follower reaches its slot end 0.14–0.3 mm past each end of the
  12 mm (the leading one first: 0.14 mm, 1.0° of servo), so set the fan servo's end points within 1° of 0 and 85.94°.
  Past that, the slot ends become hard stops and the servo stalls against them. The turntable stops at the servo's end
  points, inside her teeth (7.5° spare at the in end, 15° at the folded end). The folded end is short of her 180°
  because the longer v3 head would reach the band there.
- **Drive:** the least μ that would lock a sliding follower is still 0.119 (leading) and 0.238 (middle); they roll.
- **Against the crown**, 108 poses, right wing: the eye, the oak front, the CNC eye back, the sun-rays and stones,
  both hub covers, the saddle, the band, every electrode arm and the head model. **The cached scene is stale**
  (`docs/.scene.npz`, 2026-12-09 11:51): it has the old saddle, the 4 mm straight arms, the 3.0 eye back plate and an
  old θ 74 hook arm. So the web's pairs with the saddle, straight arm and back plate are skipped (Fusion's check
  covers them), and the rail block's numbers against those three are indicative only. Least clearances:
  - the mount's rail block: 0.386 under the hub cover (0.311); the web 1.20 from the diagonal arm and 2.05 from the
    oak eye back; the rail block 2.59 / 2.80 / 3.84 from the (stale) saddle, back plate and straight arm;
  - the block: 4.11 to the green stone's cradle at t 0.2 (5.96), the closest any swinging part comes;
  - the folded cap: 6.28 to the band and 6.81 to the cached under-eye arm (3.76 to both);
  - the head model: 11.85 for the swinging parts (11.17), 11.15 for the base.

  **Against the current headband** (the worn under-eye arm `arm_infraorbital_*_formed`, the band without the flat
  as-printed arms, 0.6 point clouds, 68 poses; a scratch check, not in `check.json`): right wing, folded cap 6.28 to
  the band (7.11 before) and 13.1 to the worn under-eye arm (10.7); head model 11.85 (11.17). The left wing's
  swinging parts stay over 15 from both.

  The mount's rail block seats 0.333 under the hub cover, with no overlap (`pad_seat`: B-rep, both sides; designed
  0.3).
- **The left wing:** the same against the master on its side (`left.least_by_master`: the rail block 0.383 under its
  cover, the web 1.20 from the diagonal arm; the cap 5.68 from the yellow stone's cradle at t 0.08, was 6.11), its
  own fin against its sweep (`left.frame`: the block 4.78 from it folded, was 6.12), and the pair (`left.pair_brep`:
  5.0 together at the eye, 5.008 with the right spread first, 12.8 at t 0.8 (17.9);
  `left.orders_point_cloud`, below).
- **Coverage and view** (`coverage`): spread, the blades cover 28.1% of the eye opening (unchanged; 42% with v2's
  blades). Across the eye, both wings block 65.3% of the right eye's forward window and 65.1% of the left's (64.0 and
  63.5); spread, 79.6% and 76.1% (77.8 and 76.1). Folded: 45.3% right, 47.1% left (46.2). Sitting closer costs about
  1.5 points.
- **The mount, the lock and the fin's top** (scratch checks): the mount is one valid solid, 2284 mm³, and every one of
  1676 rays along y meets one run of metal from the rear face (one setup from the front, no undercut). A Ø3 × 60
  driver straight out from the lock is clear of everything at t 0, 0.25, 0.5 and 0.75 on both wings (nearest: its own
  counterbore wall, 1.27); at t 1 the right wing's middle blade is in the way, the left's is clear. The fin's top:
  0 ledge outboard, 1.45 in front (1.53 left).
- **The left rack's face:** on the crown, both racks have the larger section (her profile) next to cam plate 1, and
  the exported left part is the right's mirror with that face down at z 0.
- **Independent review** (2026-12-09): four read-only reviewers, each checked by a skeptic: machining, assembly,
  mechanism and docs. What they confirmed is fixed here: the carriage inserts, the sealed pad screws, the leaf screws,
  the two lead slots, the turntable's float, the engraving's edge margin, the nest's web, both-wing view numbers,
  screw lengths, the panel's bevel, the spacer lengths and the assembly order.
- **Second review, after the change to 2.0** (2026-12-09 evening; mechanism, assembly, docs, each checked by a
  skeptic). Fixed:
  - the bearing tubes sinking into the PLA spacers (now steel washers);
  - cam plates 1 and 2 dropping during assembly (now the shims);
  - the loose cap nuts (now epoxied);
  - **the rack had only 4 teeth, so the fan couldn't fold fully or spread from rest** (now toothed end to end);
  - the cassette had no lower stop but the carriage-bolt tips (now the spacer feet, with the bolts ground to 19);
  - the blank plate-nest pictures;
  - the STEP colours of the column parts;
  - every 3.0 number left in the text.
- **The cam-plate check** (2026-12-09, before Kai cut the left set): four lenses (tolerances, the fixes still needed,
  the programs against the STEPs, and function), each claim checked by two skeptics.
  - **Verdict: the cam plates are final as cut.** The left set is the right set turned over (symmetric difference
    0.0000 mm³), and the programs cut the STEP shapes.
  - **Found and fixed elsewhere:**
    - the sliding followers lock near spread → rolling followers ("Drive");
    - the cassette yawed on loose spacers → Ø6.15 spacers;
    - the shimmed plates met the comb mouths 0.1 low → a 0.5 lead-in on each comb slot;
    - over-tightening the carriage bolts creeps the PLA → 0.1–0.2 N·m.

## Open, and what it costs

- **Each base sits in front of its own eye.** Each base takes about 45% of its eye's forward window (az ±35°,
  el −15…35°), folded or not: 45.3% right, 46.2% left. With both wings spread, 78% of the right eye's window and 76%
  of the left's is covered (`coverage.view_blocked`). That is her base layout: the only side of the turntable the swinging head
  leaves free is inboard, under the eye. Turning the swing servo to point forward doesn't help (46%), because the
  block still has to reach back to the fin. Fixing it means a different base layout, for example the leaf and swing
  servo under the folded position, with a new pinion position on the half gear.
- **Spread, the lower blade crosses in front of the right eye.** At 100 mm the lower blade is longer than hers.
- **Coverage fell to 28%** with the shorter blades (Kai asked for about 100).
- **The fans need two hand-soldered wires** on rev1 (LED10 and LED11, above). The firmware's movement rule is done.
- The turntable teeth leave 7.5° and 15°. If you want more swing, the half gear needs more teeth.
- **The rack's bit is an assumption** (0.5 tip, 2° a side): measure the real one and set `TAPER` before any CAM
  ("Rack").
- **CAM to redo** (2026-12-10): the oak block, cap and fin panel (`hardware/cnc/wing_oak/`; the block's boss chamfer
  needs a new operation); the mount and the rack plate are new (`hardware/cnc/wing_blades/nc/side_plates/` is
  obsolete). The blades and cam plates are unchanged.
- **The 2.0 side plates** may already have been cut from the 2026-12-09 22:45 program; they are obsolete now.
- **Re-slice** `hardware/print/wings_1209/`: new sectors, drafted 16T pinions, cassette spacers and clamps, blended
  base frames; the carriages and rail blocks are gone.
- **Fusion** still holds the pre-polish wings: `SIDE_Z` there becomes (−24.5, −0.8), then re-import the four wing
  STEPs.
- The head model has no nose or brow. The parts in front of the face are checked against it only.

## Making it

Print files for both wings' printed parts: `hardware/print/wings_1209/`. Metal and oak CAM: `hardware/cnc/wing_blades/` and the machining session.


```bash
~/.local/share/crown-cad/bin/python -I wings.py
~/.local/share/crown-cad/bin/python -I plates.py
~/.local/share/crown-cad/bin/python -I engraving.py
~/.local/share/crown-cad/bin/python -I wings_check.py all      # about 15 min
~/.local/share/crown-cad/bin/python -I wings_render.py
```

`wings_render.py` and the checks cache the master's meshes in `docs/.scene.npz`. When the master or the headband
changes, move the old cache aside and rebuild it with `~/.local/share/crown-cad/bin/python -I tools/scene.py
docs/.scene.npz`. The cache is stale now ("Checks"); before rebuilding it, point `wings_check.master_trees` at the
worn `arm_infraorbital_*_formed` arms and strip the flat as-printed arms out of `assembly_v4`, or the scene holds both
and the check reports false contacts (1.4 to the base frame). `tools/` holds the renderer, the mesh reader and the
scene loader. Rationale lives here; the code keeps pointers to these sections.
