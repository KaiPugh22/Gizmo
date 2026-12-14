# The wings

Her "4646 Geared Swing", finished and fitted to the crown, one on each side. Each wing folds out at the side of the
head. Her turntable spins it in, forward and across the front of the eye. Then the blades go up and fan out over it
(Kai, 2026-12-09: "the turntable's meant to be spinning in from the side, and then the arms go up and fan out").

**v3 (2026-12-09, Kai's second round)** keeps her mechanism and rebuilds what holds it, for the Z1:
- **6061 plates** for the blades and cam plates.
- **Oak** for the housing and caps.
- **M3 bolts and spacers** in place of pins.
- **A solid frame** in place of v2's thin strut: printed at first, aluminium since Kai's list (2026-12-10).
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
- **The rack is a 5.0 6061 bar** in the cam stack, cut on its side with T2, the 30° V-bit, after T4 snapped twice on 2026-12-11. A printed stand-in (`rack_print`) runs until then ("Rack").
- **The mount is one piece of 10 mm 6061:** the side plate and the rail block in one, cut from the front in one setup
  ("Base frame").
- **The fin is blended** into its block on R 4, its foot runs down to the block's underside, and its top runs into the
  mount's faces ("Base frame").

Before and after: `docs/polish-2026-12-10.png`. The files as they were: `superseded/polish_2026-12-10/`.

**Kai's wing list (2026-12-10, later the same day).** His words, dictated:

> "Also, I don't own a set of tabs for the this blind holes that are in the pinion, not pinion, the gear that moves
> it. On the turntable. Um, the spaces look like, yeah, that's best printed, and but part of the thing, the rack's
> aluminium, and the other thing isn't. Is it? Um, is it worth making I guess that works. That's probably fine. What's
> the gap between the cam things? Also, do you think it's possible to swap the actually, no, just leave it. The boat
> caps needs to be engraved as well, and also the kind of back cap. I want it to. So right now you've got the block
> that sticks out where the motor goes, but could you make that so that it's a bit kind of it like follows from the
> bottom. The block that follows the motor follows the the rest of the like mounting plate stuff. I think that would be
> good. And same with the motor blocks that are on the turntable. Can you make that follow the other mountain plate
> thing? Can you break up the wing? The wing spread it's the base frame. Can you design that in a way that it could be
> machined out of metal? And make sure that it mounts strongly enough to the rest of it."

Each line, as read and built:
1. **No taps.** Kai has no M3 tap, and the M3 thread mill (T17) has a 4 mm shank the Z1's 1/8" collet can't hold. So
   nothing in the wing is threaded now:
   - **The turntable's gear (the sector):** its three blind holes are M3 **heat-set insert** seats (4.0), not tapped
     holes. They stay inserts (he has M2–M6).
   - **The mount's lock** (a blind M3 tapped 6.5 into the rail) is gone, with the dovetail: the base now bolts to the
     mount with through bolts and nuts ("Base frame").
   - **Cam plate 0's two stack-bolt threads** are gone. Drill its two T2 marks **3.0** by hand (not 2.5, and no tap):
     the stack bolts thread into two M3 heat-set inserts in the printed cassette spacer, and their shanks run on
     through plate 0 and drive it ("The head", item 3).
2. **No change** to the printed spacers, or to the aluminium rack and its printed pinion.
3. **The gap between the cam plates** is 5.0 (2.0 plates at a 7.0 pitch). In each gap a 2.0 blade sits 0.5 above the
   plate below and 2.5 under the plate above; behind the blades the printed spacer fills the gap between plates 0
   and 1, and the rack plate the one between 1 and 2. Each follower runs with 0.25 each side in its 3.5 slot, and the
   plates slide on the column spacers with 0.125 a side (6.15 in 6.4).
4. **The caps are engraved:** the front cap, the servo cap and the back cap (the oak block's back, its boss's floor).
   Depth maps first: `docs/engraving-caps.png` ("Engraving on the caps").
5. **The servo housings follow the plates.** The base's oak servo cap now has the base plate's own outline, meets its
   underside all round, and its underside ramps up to the plate inboard of the servo ("Base frame"). The head's boss
   under the fan servo (the "motor block on the turntable") rises out of the plate's edge and tapers to a bevelled
   floor ("The head").
6. **The base frame is metal, and mounts strongly:** the printed fin is now the mount's own hanger, one piece of 10 mm
   6061 from the ear bolts down to the base; the printed block under the leaf is a 7.0 6061 base plate, bolted to the
   hanger by two M3 ("Base frame"). The oak fin panel is retired: the hanger is aluminium like the arms.

Before: `superseded/list_2026-12-10/` (every script, doc, STEP and STL as they were after the polish).

**Kai's overnight list (2026-12-11, about 02:40, dictated going to bed).** His whole message, and how each line was read,
is in `hardware/cad/master/docs/kai-dictated-2026-12-11.md`. He said "stop asking me things", so each wing line below is
built on a stated reading. The lines that are this folder's:

1. *"can you convert as many things as possible to be done on the CNC in terms of the wings?"* Every printed wing part
   was looked at for the Z1 (2.0 / 5 / 10 mm 6061 or oak; T1, T4, T9, T12, T2, T3; 3-axis, no taps, no probe). Every
   printed version stays valid as a drop-in, the same shape (tonight's print plates hold them), so nothing printed
   changed (md5-checked).

   | part | now | why |
   |---|---|---|
   | leaf | **cut**, 6061 5 faced to 3.6 (`leaf_alu`) | a flat 41 × 16 plate: one setup; the brass sleeve turns better in metal |
   | cassette clamp | **cut**, 6061 5 faced to 3.0 | flat, two holes, T3 countersinks; the screws' heads bear on metal, not creeping PLA |
   | front cap | **cut**, 6061 5 (item 3) | Kai's line 3 |
   | sector | printed | her gear and the arm: its insert seats run along the part's own plane (side drilling), and its 8 deep teeth need more than T4's 5.5 flute |
   | 24T, 16T pinions | printed | they press onto the MG90S spline, which can't be broached |
   | cassette spacer | printed | the stack bolts thread into its heat-set inserts. An M3 nut needs 5.6 across and the spacer has only 3.0 from each bolt to its edge (the rear column and the leading blade's tail leave no room); aluminium holds no insert |
   | column spacers | printed | they slide in the cut plates' 6.4 slots: aluminium on aluminium galls |
   | follower sleeves | printed PETG | Kai's line 4 |
   | assembly shim | printed | a tool, used once |

   The mount, base plate, rack plate, blades and cam plates were already metal, and the block and servo cap oak.
2. *"shape the plates in a way so the transition looks a little bit smoother between the one coming off the eye to the
   one that goes to the gear, the turning plate."* Read as the hanger (down from the eye's ear) and the base plate
   (under the turntable and its gear). Outline work only; the joint, the 8 mm, the kinematics and every cut part are as
   they were (`BLEND`, `outer_blend`, `hanger_footprint_local`):
   - **The outer face** rounds off its jog to the rail block (R 8 convex, and R 3 where it meets the rail block's side),
     then **flares into the plate's top** on an R 12 fillet, which ends where it stands 0.8 thick (no knife edge). The
     flare stands 0.05 clear of the plate, like the rest of the foot.
   - **The inner knee** is R 5 (it was R 1.65).
   - **The base plate's inboard end** is now flush with the hanger's inner face at the plate's top, where it stuck out
     1.2 past it. The plate is tilted 16°, so its end face still leans out 2.0 at the bottom.
   - The mount's blank grows to **31.5 × 51.5 × 10** (26.8 × 50.2 before). The oak servo cap follows the plate's end.
3. *"Maybe make the front parts, the front wood parts of the plate out of metal ... Maybe 5mm aluminium instead ... the
   front from the wing spread ones."* Read as the front caps. They are **5 mm 6061** now (`cap`), with the oak cap's
   outline, underside height and top chamfer:
   - **Fixing:** each column's nut is a square DIN 562 M3, set with Loctite 638 into a 6.5 × 1.9 pocket in the
     underside, as the oak cap's hex nuts were pressed into the oak. The M3 × 30 from the block's back is unchanged,
     its tip at z 22 inside a blind 3.4 hole, so nothing shows on the top.
   - **Lightening:** a 2.0 underside pocket 3.0 in from the edge, round R 5 bosses at the columns, so the cap weighs
     15 g (8 g in oak, 28 g solid).
   - **Making:** two setups, the underside then the top (chamfer, optional feather, outline). The top sits 2.0 lower
     than the oak cap's. `cap_oak` is kept as the fallback.
4. *"I'm not going to use bearings for the guide ... an M2 bolt with a printed thing on, right?"* The followers are
   the M2 × 5 screw with a **printed PETG sleeve**, the design default now (brass is the alternative). A greased PETG
   sleeve stalls the leading blade at 32.5° (bore μ 0.2, slot μ 0.13) to 28.4° (bore μ 0.25, slot μ 0.17) of its 33.6°,
   at 131.0 to 123.7 on the right fan servo (49.0 to 56.3 on the left; `docs/servo-angles.md`). The middle and lower
   blades reach full spread. Cheap help that leaves every cut part alone:
   - **Polish the screw's crests:** spin it in the drill against fine emery, as for the head. The sleeve then turns on
     a smooth journal, not on thread crests that chew PETG.
   - **PTFE grease**, or a PTFE dry spray, in the bore: PETG on smooth steel runs near bore μ 0.1–0.15. That is slot
     μ 0.07–0.1, under the 0.119 that locks the leading blade, so it should reach full spread (an estimate; see what it
     does on the bench).
   - **Ream the sleeve's bore** to 2.1 and print it with its axis vertical, so the bore is round.
   - **Firmware:** trim the fan's spread end on the bench to where the fan stops, so the servo never sits stalled
     (`docs/servo-angles.md`).
   If it still stops short, the brass tube is the fix, and 681ZZ bearings the last resort.
5. *"I told you that I had nylon spacers ... If we can use them for the spacing the wings."* M3 nylon spacers, 7 OD.
   - **Where they go:** only the **pivot column's top spacer**, from the top washer over the lower blade up to the cap,
     1.0 long: one nylon spacer cut to 1.0 per wing. It stands clear of every slot.
   - **The rest can't take them:** every other spacer in the wing slides in the cut plates' 6.4 guide slots, and a 7.0
     spacer doesn't pass:
     - the three pivot spacers (3.45, 3.9, 3.9), through cam plates 0, 1 and 2;
     - the rear spacer (21.55), in the rear guide slots.
     The cassette spacer carries the inserts, and the base has no stand-offs: the hanger bolts straight to the plate.
6. *"Make sure that they're engraved as well, the oak bits."* The oak wing parts carry their engraving in the CAM as a
   separate last pass that can be skipped:
   - the servo cap (crescent and star);
   - the block's back, the boss floor (three stars);
   - the fan on the now-aluminium front cap (Kai picked it 2026-12-11, "Front cap engraving: options"), optional.
   The depth maps are refreshed, borderless: `docs/engraving-caps.png`, `engraving/cap_*.png` and `.json`. Kai sees
   them before cutting.

**Checks after the list** (`wings_check.py all`): mech 0 clashes over 223 pairs, gears in mesh, the joint seated and
the heads through their slots; the green cradle 2.62 (still the closest swinging pair), the hub cover 0.366
(`pad_seat` 0.333 both sides), the headband 3.97 from the web; the left cap 4.45 from the yellow stone; the pair 5.02,
order rule unchanged; folded view 27.7 / 31.2% per eye, spread cover 22.1%; overshoot unchanged (block to 24T 2.79
at 3°). Pictures: `docs/overnight-2026-12-11.png`.

The servo angles and limits, from the model, are in `docs/servo-angles.md`, and the CAM brief for every cut wing part
in `docs/cam-brief-2026-12-11.md`. Before: `superseded/overnight_2026-12-11/`.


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
2. **Spin in.** Her turntable turns 157.5°. The swing pinion turns the half gear 25:23 (since 2026-12-11; her gears
   were 1:1), so that is 144.9° of servo. The wing swings forward and round until it lies across the front of the eye.
   The turntable leans out 16°, so the wing also rises as it comes in.
2b. **Or spin out (since 2026-12-11, Kai: "parallel to eye").** From folded the turntable turns 22.5° the other way, to
   the wing out at the side with its blades in the eye's plane (`BETA_OUT`, −7.5: the across-the-eye pose turned half a
   turn), and the fan can spread there. See "Spinning the other way".
3. **Up and fan out.** Her 16T pinion runs her rack 12 mm, which is 85.94° of servo. The cam plates slide, her three
   slots turn the blades on their followers, and the fan opens: the leading blade rises 47.6°, the middle 26.9°, and
   the lower one drops 8.8°.

Folding reverses it: fan closed first, then spin back to folded.

| Stage | Servo | Gearing | Travel |
|---|---|---|---|
| Swing (turntable) | MG90S under her leaf | a 25T module 1 pinion on a 23T-equivalent half gear (since 2026-12-11; hers were 24T on 24T, 1:1), **25:23**, same 24 centre distance | out (−7.5) to in (172.5) is 180° of turntable = **165.6° of servo**, 7.2° of servo (7.8° of turntable) spare at each end. Teeth spare: 12° past in, 22.5° past out. |
| Fan out | MG90S in the oak block | her 16T module 1 pinion (7 thick) on her rack, a 5.0 6061 bar cut on its side with T2 (printed stand-in until then) | **85.94° of servo = 12 mm** = folded to spread |

**Firmware (2026-12-09)** (`software/firmware/bc_eye`; it compiles, and isn't flashed):
- **Channels:** each wing has two servos now. The swings stay on the old wing channels, LED3 for the left
  (`J22.1`) and LED4 for the right (`J22.2`). The fans go on the nRF's own pins at `J18` (Kai, 2026-12-14): **`P0.02` (pin 9, grey) the right, `P0.03`
  (pin 10, green) the left**, signal only, with power spliced from the same wing's swing lead on `J22` (VACT,
  GND_MAIN). *Until then they were U22's LED10/LED11, which needed hand-soldered wires to pins 17/18.* `hardware/electronics/gpio-allocation.md` has the table.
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
- **Why bearings came in (2026-12-09):** that check found a sliding pin locks near full spread, so the followers
  were made to roll on a 681ZZ (1 × 3 × 1.5) on a 1 × 5 dowel. Kai has neither, and didn't know bearings were in the
  design.
- **The follower now (Kai, 2026-12-10: "Can you prepare the M2 one, please?"):**
  - **Screw:** an **M2 × 5 cap screw** comes up from under the cam plate, its head filed from Ø3.8 × 2.0 to Ø3.3 × 1.6, so it passes through her 3.5 slot at assembly.
  - **Sleeve:** it carries a free **sleeve, 3.0 OD × 2.1 bore × 2.95 long**, that rolls in her 3.5 slot. Brass tube
    3.0 × 0.45 is best; the fallback is printed PETG, reamed 2.1, from `hardware/print/wings_1209/`.
  - **Mounting:** its shank is glued (Loctite 638) into a **2.0 hole drilled by hand at the blade's T2 pilot**, the
    tip 0.1 under the visible face. Nothing is threaded, and nothing stands on the blade's face.
  - **Clearances:** the sleeve spans the whole cam plate at both ends of the ±0.5 float. The head runs under the plate,
    0.1 from it at its lowest float, 0.3 over the blade below, and 0.4 from the next head. The leading blade's head
    dips below the oak block's top, so the block has a groove along its path (`head_relief`), clearing it by 0.3.
- **Does it reach full spread?** The sleeve turns on the screw, so its drag at the slot is the bore's friction scaled
  by 1.0 / 1.5 (the screw's radius over the sleeve's). The leading blade locks above μ 0.119, the middle above 0.238
  (`mech.drive`).

  | follower | μ at the slot | leading blade | middle |
  |---|---|---|---|
  | brass sleeve, greased (bore μ 0.12–0.15) | 0.08–0.10 | **33.6°, full spread** (a thin margin) | full |
  | PETG sleeve, greased (bore μ 0.2–0.25) | 0.13–0.17 | stalls at **32.5° (μ 0.13) to 28.4° (μ 0.17)** | full |
  | either sleeve, dry (bore μ ~0.35) | ~0.23 | stalls at 22.5° | full |
  | a plain sliding pin, greased (μ 0.15) | 0.15 | stalls at 30.6° | full |
  | the 681ZZ (for reference) | ~0.01 | full | full |

  So grease it, and use brass for the full 33.6°. M2 cap screws are threaded to the head, so the sleeve turns on
  thread crests: a smooth 2.0 pin would do a little better. If the leading blade still stops short, 681ZZ bearings
  and 1 × 5 dowels (six of each, roughly £10–15 together) are the fix. The 2.0 hole would then need a 1.0 sleeve, so
  that's a last resort.
- **The numbers:** `check.json` → `mech.drive` holds the angle and the locking μ at every 0.25 mm of travel. The slot
  ends still stop each sleeve 0.14–0.30 past each end of the travel.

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
| **1. Caps and a better housing; fix the fan servo** | **Oak block** (20 thick, from 21.5 stock so both faces are milled; two setups). The fan servo drops into a pocket from the front, and its tabs screw onto the block's face with two M2 × 8 into 1.6 pilots. The servo lead leaves through a slot cut from the back, under the pocket's shaft end, out through the −y side (moved there 2026-12-14: "Servo lead exits (2026-12-14)"). **The step is gone (2026-12-10):** the 20-deep boss under the servo stood 2.5 proud of the 6-thick plate and the cap at its servo end, and the plate's wall beside the pocket there was only 0.5 (Kai: "the step that doesn't need to be there"). The plate and cap now run out to the boss's end, 2.0 from the pocket (`BOSS_WALL`), so the three are flush there and no wall is under 2.0. The boss's other walls stay 3.0 at the pocket's floor; taking its y ends out to the servo tabs all the way down would have cost 1.85 of the green stone's clearance. **It follows the plate (Kai's list, 2026-12-10: the "motor blocks that are on the turntable" should "follow the other mounting plate thing"):** it is the convex hull of its floor, its own plan at the servo pocket's floor, and the head's outline at the plate's back face (`boss_solid`). So its walls lean out to the plate's edge (2.2 each side in y, 1.2 toward the turntable arm, `BOSS_FLARE_X`) and a 45° bevel runs round its floor (`BOSS_BEVEL`, 4.0), which also does the old 4 × 45° chamfer's job on the outer back edge, where the folded block passes the base closest. Its floor, the "back cap", is engraved ("Engraving on the caps"). **Oak front cap** (7 thick) over the whole head, with a 1.0 chamfer round its face. The column nuts are **epoxied** into pockets underneath, exactly a nut deep. Tightening the bolts then pulls the cap down onto the top spacers through them, and the nuts can't drop out while it goes on (the pockets alone would leave the cap held only by friction). |
| **2. M3 bolts instead of pins** | The blade pivot and the rear guide are each **one M3 × 30 countersunk bolt**, up from the block's back into a nut in the cap. The **followers roll**: an M2 × 5 cap screw glued into a 2.0 hole hand-drilled at the blade's T2 pilot, its ground head under the cam plate, carrying a 3.0 × 2.1 sleeve (brass, or printed PETG) that rolls in the slot (see "Drive" under "How it moves": a sliding pin would lock near spread). Through holes let every plate be cut in one setup. The hole is on the blade's tail, and the cap's outline is grown to cover every follower end through the whole travel. The cam plates and the rack stack are held by **two M3 × 20 countersunk down from the clamp's top into two M3 heat-set inserts in the cassette spacer**; their shanks run on through cam plate 0's 3.0 holes and drive it (nothing is threaded: Kai has no taps). Grind 1.0 off each tip, to 19, so it ends flush with plate 0's underside and can never reach the oak. Tighten them only to about 0.1–0.2 N·m, with Loctite 243: the PLA, not the thread, is the limit (it creeps at 0.3 N·m). |
| **3. The cam cassette: machinable or much stronger** | Three **2.0 6061 cam plates**, each carrying her slot exactly. They slide on the two columns' spacers in 6.4 slots: the pivot column at the front and the rear guide at (−19.5, 8), clear of the blade tails. Behind the blades **the rack stack** joins the three plates (2026-12-10, "Rack"): a printed 5.0 spacer on cam plate 0's tab, cam plate 1's tab, **a 5.0 6061 rack plate** with her rack's teeth **along its whole length**, cam plate 2's tab and a printed 3.0 clamp, all on the two bolts. **Nothing is threaded (Kai's list, 2026-12-10: no taps):** the bolts thread into two M3 heat-set inserts pressed into the cassette spacer from its top, and their shanks run on through cam plate 0, drilled 3.0 at its T2 marks, which is how plate 0 is driven. Plate 0 needn't be clamped: it is held between the spacer feet's stop and the leading blade, ±0.5 like the whole cassette. The spacer's wall beside the insert at the rear bolt is 1.0 (the rear column's spacer stops the spacer growing there): use the slimmest M3 insert in the kit, 4.0 hole. Her rack's seven teeth sat on the wrong end for the direction her slots force the cassette to travel. Trimmed to the stack, only four were left, and the pinion ran off them past 8 mm (found by the 2 mm review). The rack repeats her tooth at her pitch and phase from end to end. Her 16T pinion is 7 thick, drafted over the rack plate. Her spine, T-slot and printed plates are gone, and so is v3's printed carriage with its comb. |
| **4. The slots on the right need far more wall** | Her plates left 0.4 mm behind the slot, on the pivot side. Each plate's outline is now **4.5 mm round its slot** and 4 round each guide slot, in 6061 instead of PLA. |
| **5. Three holes: spacers and a bolt all the way through** | Read as the blade pivot (the three blades' holes). The column from the block to the cap is a spacer, a steel M3 washer, a brass bearing tube carrying a blade, a washer, a spacer, and so on, then a top spacer up to the cap, all on one M3 bolt. The column is clamped hard, and each blade turns freely on its tube with 0.1 end float. **With the printed PETG tubes** (`../../print/sleeves_1213`, Kai has no brass) **the column is only snug**: at 0.3 N·m a PETG tube's end carries 100–125 MPa, past PETG's yield of about 50, so tighten until the stack stops rattling, swing each blade, and back off if any stiffens (its tube is crushing). **Each tube ends on steel washers** (DIN 433, 6.0 × 3.2 × 0.5, which fit the 6.4 guide slots): on the printed spacers alone the tube's thin end would carry about 125 MPa at a light 0.3 N·m and sink into the PLA until the spacers clamped the blade. The spacers are printed at the lengths the column needs: 3.45, 3.9, 3.9, a 1.0 top spacer up to the cap, and 21.55 for the rear column. They are modelled **Ø6.15**, about 6.3 as printed, a close slide in the 6.4 guide slots. At 6.0 the cassette could yaw about ±2.8° on its two guides, which sit only 8 mm apart along the slide, and that turned every blade with it. Measure a cut guide slot and a printed spacer: the spacer should be 0.05–0.1 under the slot and slide freely. Sand it if it binds. The tubes are 2.1 long: cut each to its blade's measured thickness + 0.1. The first pivot spacer and the rear spacer each have a **Ø9 × 1.0 foot**, wider than the guide slots and 0.5 under cam plate 0. That foot is the cassette's lower stop, so the cassette floats ±0.5 between it and the blades, and each follower stays 2.0 into its plate at both ends. |
| **6. Keep her design's essence** | Same mechanism, same law, same slots, same layout, same gears. Only the material and what holds it changed. |
| **7. Blades about 100 long** | All three are now **100.0 mm** (hers were 127, 90 and 77). Beyond 10 mm from the pivot each one's feather is stretched along its length (×0.74, ×1.15, ×1.43) and widened (×1.20, ×1.35, ×1.45). Her root, pivot and follower positions stay. Every inside corner is R ≥ 1.65 for the 3.175 bit. |
| **8. Build all the caps** | The oak front cap; the oak block; the oak **servo cap** under the swing servo, reshaped to the base plate's outline ("the big cap"); and (until Kai's list, 2026-12-10, which retired it) the oak **fin panel** on the fin's outer face. |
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
  the base frame 4.78 thanks to the boss's chamfer, 2.35 without it). The swing servo must stay within 3° of the folded end (since 2026-12-10: the cap reaches the headband's rim arm about 7° past; "Checks"); the block meets the 24T further on
  ("Checks"). A little more of the wearer's view is blocked across the eye. The "closer" lens also offered 9 mm back
  with a cranked fin; that wasn't taken, because the drop gives all the folded gain and half the in-pose gain with the
  base untouched.

**Plates are 2.0** (Kai's 6061 plate, 2026-12-09; the design started at 3.0). Her pitch was 6.8, now 7.0, and it was
kept when the plates went to 2.0, so the block, cap, rack and servos didn't move. Each cam plate moved up
1.0 to stay 0.5 under its blade. The spread servo and rack moved 3 mm further out
than hers to fit the rack stack between the blade tails and the pinion.

## Rack (2026-12-11: the metal rack is cut on its side with T2; a printed stand-in until then)

**What happened:** on 2026-12-11 Kai ran the T4 rack (the 0.8 corn cob, straight down into the edge of the 5.0 plate,
12000 rpm, F260, 0.44 a level, 0.08 wide). The first bit finished gap 1 and snapped in gap 2 at about 3 deep. The
second, with a lift out of the slot at every level and lubricant in the gap, snapped too. Her gap is 0.83 wide at the
root and 2.47 at the tips, 2.25 deep, so a vertical cut into the plate's edge needs a tool under 0.83, buried 5.3 deep
in a closed slot. Nothing Kai has, or could buy, at that size survives that. The old plan is in
`superseded/rack_t4_2026-12-11/` (README, `wings.py`, STEP/STL).

Both racks below keep the stack's interfaces: the two stack bolts at (−26, −3) and (−26, 15), z 8.5 to 13.5 between cam
plates 1 and 2, her teeth at her pitch and phase along y −6 to 18, tips at x −35. Neither needs her 16T changed.
**Both are straight prisms, so the left rack is the same part turned over**: make two of each, not a left and a right.

### The printed stand-in: `rack_print` (PLA, today)

- **Shape:** the old rack plate's outline, 12 deep (x −35 to −23), 5.0 thick. Each flank is thinned 0.05
  (`RACK_PRINT_ALLOW`), because printed teeth come out fat and the 16T they mesh with is printed too.
- **Slots, not holes:** Ø3.4 slots let the rack slide 0.4 toward the 16T and 0.25 away (`RACK_PRINT_SLOT`). 0.25 is
  what the rear guide's spacer allows: it is 0.43 behind the rack's back.
- **Mesh** (2D sections at three heights, s −0.25 to 12.25): 0.196 at the nominal position, truly in mesh at every
  pose (±2° off phase hits a tooth). 0.155 with the rack 0.1 toward the pinion, 0.294 at 0.25 away.
- **Print:** flat, either face down (the profile is the same both ways), 0.12 layers, 4 walls, **100 % infill**
  (Kai, 2026-12-11), a modelled 5 mm ring that spans the tooth spaces without entering them. The plate is
  `hardware/print/rack_1211/Racks_stand_in_100pct_A1_PLA_bbs.gcode.3mf` (README there).
- **Fit:**
  1. Snap the ring off and trim nubs from the tooth tips only, never a flank.
  2. Scrape the first-layer squish off the bed edge of the teeth.
  3. Assemble it where the rack plate goes (step 4 of "Assembly").
  4. Set the mesh with a strip of printer paper (about 0.1) between the rack and the 16T: push the rack toward the
     pinion, tighten the two stack bolts (0.1–0.2 N·m), pull the paper out.
  5. Run the fan servo through its travel. If it binds anywhere, slacken the bolts and set it again with two layers
     of paper.

### The metal rack: `rack_plate` (6061, cut on its side, teeth up, with T2)

**Why T2:** T2 is the 30° V-bit: a 0.3 tip, a 15° cone a side and 5.36 of cone. Turned so its teeth face up, the
rack's gaps become grooves across the bar's top. Her flanks lean 20° from vertical, further than T2's 15° cone,
so the cone fits inside her gap at every depth:
- **The tip** (0.3) fits her root land (0.83).
- **The far side clears:** with the tip in one root corner, the cone's far side is 0.53 clear of the opposite flank
  at the root and 0.75 at the tip line (`rack_v_margin`, in `wings.json`).
- **The near side clears:** it leans away from the flank its tip is tracing, so it never rubs.

So T2's tip can trace both flanks and the root exactly: **the gaps come out exactly hers, and the printed 16T
stays.** The bit is solid carbide, 3.175 nearly to the tip, and each groove is open at both sides and at the top,
so chips leave freely. Nothing about it is like burying a 0.8 in a closed slot.

**Shape:** her profile exactly (no R 0.4 in the roots: T2's tip reaches the corners), **10 deep** (tips x −35, back
x −25, the 10 mm plate's thickness), 5.0 thick, y −6 to 18.
- **Two notches** for the stack bolts, open at the back, 3.3 wide and 2.9 deep (bottom at x −27.9; `RACK_NOTCH`). The
  bolt can sit 0.4 off the notch's bottom, so the rack is set against the 16T with paper, like the printed one, and
  the second setup's depth doesn't decide the mesh.
- **What holds it:** the stack's clamp holds it against the separating force (about 8 N at the servo's stall). If
  it ever slipped, the notch's bottom stops it 0.4 out, still in mesh (0.297).
- **Mesh:** 0.144 at the nominal position, the same as the T4 design (the flanks are hers). Truly in mesh at every
  pose. 0.102 with the rack 0.1 toward the pinion.
- **Clearances:** the back is now 2.4 clear of the rear guide's spacer (it was 0.43). The full mechanism check:
  "Checks".

**Stock:** the 10 mm plate's offcut, **12.5 × 100**.
- Both racks lie end to end along it, each in a 5.0 strip. 5.0 plus T1's 3.175 path each side is 11.4 of the 12.5.
- The **87.5 × 23.5** offcut works too, with more room.
- No 5 mm, 3 mm or 2 mm sheet is used.

**Making it (two setups, flip the whole bar, tape plus clamps, no tabs):**
1. **Stock face down, the 10 thickness up.**
   - T1 skims the top about 0.1. This face is the tip line.
   - T2 cuts each gap across the bar. Rough down the gap's centre in light levels, then trace each flank and the
     root with T2's tip, passes along the groove (across the bar), stepping over along the profile at 0.03 or
     finer (cusps about 0.01).
   - Overrun each groove at least 1.5 past both sides of the 5.0 strip, and carry her teeth 2 past both ends of
     the rack (at her pitch, 3.1416). Then the second setup's x/y register only shifts where the ends and notches
     fall, not the teeth.
   - Gaps are 2.25 deep, well inside T2's 5.36 cone.
   - The Makera preset for T2 in aluminium is 12000 rpm, F500, 0.2 a level. Run the flank passes lighter (the
     tip carries them).
2. **Flipped, the back up.** T1 cuts:
   - the two notches (3.3 wide, 2.9 deep, across the bar);
   - the 5.0 faces (they clamp between cam plates 1 and 2: 5.0 ±0.03, finish them with a light side pass);
   - the ends.
   Freeing cut last, no tabs. T1's 12 flute reaches the 10.
3. **Deburr** the groove exits on both faces. A burr there would hold cam plates 1 and 2 apart.

The tooth phase against the notches moves by the flip's y error. That only offsets the fan servo's angle (0.2 mm is
1.4°), which the servo trims.

**Left rack:** the same part, turned over.

### Other routes weighed (2026-12-11, Kai's questions)

Her gap is 2.47 wide at the tips, 1.57 at the pitch line (1.23 down), 1.01 at 2.0 down (as deep as the 16T's tips
reach) and 0.83 at the root (2.25 down). A flat end mill cutting straight down reaches only as deep as the gap is
wider than it.
- **A 1/16 inch (1.59) spiral bit: no.** It reaches 1.21 down, short of even the pitch line. The 16T's tips go to
  2.0 down, so they would hit what it leaves.
- **A 1.0 end mill: no.** It just reaches 2.0 down, flat-bottomed, so the 16T's tips would touch the floor (no tip
  clearance).
- **A 1/32 inch (0.79) end mill reaches the root** (2.3 down; 0.79 fits the 0.83 land). It is the only flat end mill
  size that cuts her gaps straight down.
- **The same teeth in 2 mm sheet instead of 5:** the tool goes 2.3 deep instead of 5.3.
  - **How:** a 2.0 toothed layer and a plain 3.0 layer behind it, set back clear of the 16T, fill the 5.0 gap on the
    same two M3 bolts.
  - **Face width:** at the servo's stall (1.8 kg·cm, 22 N at the 16T's pitch circle) the Lewis bending stress in a
    PLA 16T tooth is 37 MPa over 2 mm, 19 MPa over 4 and 15 over 5. That is pessimistic, since the 16T is 7 wide and
    the tooth beyond the contact band helps. Printed PLA breaks around 40–50 MPa.
  - **So 2 mm runs the fan** (running loads are a few N), **but a jam at stall could strip a 16T tooth**, and the
    16T wears a 2 mm band. 4 mm is comfortable.
  - **4 mm is awkward:** two 2.0 toothed layers must line up within about 0.05 (the backlash is 0.144), and the
    Ø3.2 holes allow ±0.1. Cutting the two layers stacked brings back a 4.3 deep slot.
  - **The bit:** the corn cob (T4) in a 0.83 gap is still a full-width slot, which is how both broke; it might
    survive 2.3 deep, but try it on scrap first. The right tool is a **1/32 inch (0.79) two-flute carbide end mill
    for aluminium, 1/8 inch shank, flute 3 mm (1/8 inch) or longer** (a 3/32 inch flute, 2.4, is too close to the
    2.3 cut).
- **Still first choice: T2 on its side** (above). Nothing to buy, the full 5.0 face width, and her exact gaps.

**Metal gears too?** No: the pinions and the sector stay printed.
- **The 16T and 24T:** their roots need a tool under 0.8, and they sit on the MG90S's spline, which the Z1 can't cut.
- **PLA on aluminium:** a printed pinion on an aluminium rack wears the pinion, not the rack, and a pinion is a
  20-minute reprint. Kai's own line stands: "probably fine".
- **The sector:** it carries the turntable arm and three inserts; its 24T mesh is PLA on PLA at a light load.

## Base frame (Kai's list, 2026-12-10: "machined out of metal", "make sure that it mounts strongly enough")

The base is the leaf, the swing servo and the 24T pinion. Since Kai's list it is **all aluminium and oak**, in three
made parts and no thread anywhere:
- **The mount and hanger:** one piece of 10 mm 6061, from the eye back plate's ear down to the base (`mount`).
- **The base plate:** 7.0 6061 under the leaf (`base_frame`; it keeps the old part's name).
- **The oak servo cap** under the servo (`cap_servo`), which now follows the plate.

Before (2026-12-09 to the polish): a printed block and fin slid onto a dovetail on the aluminium mount and were locked
by a screw into a tapped hole (Kai, in Fusion: "that thin tube is not gonna hold the whole thing"). The fin was
printed because no screw could reach it from below. Now the fin is metal and part of the mount, so the joint moves
down to the plate, where the bolts are reachable from below.

**The mount and hanger** (`mount`, `MOUNT_*`, `HANGER_*`). One profile in crown (x, z), cut through the stock's 10 along
y, in one setup from the front face (the stock's own rear face on the bed):
- **The web** is the old side plate: 2.0 thick, crown x 31.2–47.3, up to z −0.8, right behind the eye back plate's ear,
  clamped by the ear's own two bolts between the ear and the straight arm's tab. The stack at each ear bolt, front to
  back: the hub cover (the outer bolt only), the ear, the web, the arm's tab, then the PLA saddle. The saddle's recess
  for it is open out of its bottom, and the straight arms sit 1.0 further back (`hardware/cad/master`: `SIDE_*`,
  `saddle_body`, `arm_frame`).
- **The rail block** below the web is solid, out to the stock's front face (y 106.65–114.65). Its top steps up from the
  web to 0.3 under the hub cover, following the cover's underside (read from the master's mesh by vertical rays, each
  side's cover separately; `check.json` → `pad_seat`), and stops at z −14 inboard.
- **The hanger** carries the same 10 on down from z −24.5 to the base plate's top, **jogging 8 outboard**: since Kai
  adopted it (2026-12-11, "Adopt 8 mm"; "Open", the view), every wing part sits 8 further out than first fitted
  (`DESIGN_OUT`), while the web and rail block stay on the ear holes.
  - **Outer face:** from the mount's edge (47.3) out to x 58 by z −30, then straight down.
  - **Inner face:** from the mount's inner corner (31.2, −24.5) out to x 44 at z −29, then in to 41.9 at −34.5 and 39.7
    at −41.5, then down to the foot (`HANGER_INNER`). It keeps 1.6 or more of wall to the nut windows.
  - **View:** with the wing where it was first fitted, the base blocked 51–53% of each eye's forward window folded,
    and straight ahead was hidden from both eyes for wide-set faces. 8 mm out it is 26–29%, and straight ahead is seen
    by at least one eye for every face in the range ("Open"). The plate is tilted 16° only about crown y, so the hanger's foot is a straight line in (x, z)
  and bears flat on the plate (140.7 mm² on the right, where the foot's outboard end overhangs the servo window; 156.4
  on the left). The inside knee at (44, −29) is modelled R 1.65, as T1 leaves it.
- **The joint to the plate** (rebuilt after the 2026-12-10 audit, and again after its recheck): a **T-slot** through
  the hanger's 10, along the plate's normal, its axis meeting the plate's top at crown x 46.1 (`HANGER_BOLT_X`,
  `TSLOT`). Every inside corner is drawn as the R 1.65 fillet T1 leaves; the first version's corner reliefs couldn't
  be reached by a contour.
  - **The neck:** 3.6 wide (room for T1's chips), up from the foot.
  - **Two nut windows, 7.0 wide and 4.0 tall,** their floors 3.0 and 9.4 above the plate.
  - **Square nuts:** each takes a **square M3 nut (DIN 562, 5.5 × 1.8)** that seats on the window's two floor fillets.
    - Its 0.2 edge chamfers rest 0.16 up the fillets, with the contact at 25° from the floor (`square_nut_seat`).
    - Two lines, 5.5 long, carry the preload, instead of a flat that T1 can't leave beside anti-turn walls (an M3
      hex nut's ledge is 1.05 wide; T1's corner radius is 1.59).
    - The nut's 7.78 diagonal can't turn in the 7.0 window, and it slides in from the hanger's face under the roof
      fillets.
  - **The bolts:** two **M3 socket heads** come up through the plate into the nuts: M3 × 14 into window A at crown y
    106.65, M3 × 20 into window B at y 112.65. That is 6.0 apart, so the heads clear by 0.5. Each runs 1.7–2.1
    past its nut.
  - **The nuts stand proud:** each stands about 1 mm out of its own face, nut A at the back and nut B at the front.
  - **Reaching the bolts:** the heads sit under the plate 0.5 outboard of the oak servo cap's end; a 2.5 key reaches
    both from below.
  - **Walls:** 4.1–4.3 beside the windows, 2.55 beside the neck.
- **The seat and the register:** the **tongue** under the foot (crown x 39.7–49.6, `FOOT_TONGUE`) is the seat.
  - **Pocket:** it sits 0.90 into a 0.90 pocket in the base plate's top and bears on its floor, while the rest of the
    foot stands 0.05 clear (`FOOT_STANDOFF`).
  - **Pads:** the neck splits the tongue into two pads (x 39.7–44.3 and 47.9–49.6) that straddle the bolts, so
    tightening can't rock the hanger. The first version's 0.9 tongue in a 1.0 pocket bore only outboard of the bolts
    and cocked 0.6°.
  - **Register:** the tongue's y faces locate the plate in y and in yaw.
  - **Pocket shape:**
    - Its inner end runs out through the plate's edge.
    - Its outer end runs 2.9 past the tongue, so its R 1.65 corners clear the arc T1 leaves at the tongue's outer
      corner (the step is shallower than T1's radius). On the right plate it breaks into a corner of the servo window
      rather than leave a sliver.
    - **Its width is a CAM parameter:** cut the mount first, measure its thickness at the foot, and cut the pocket to
      that + 0.10. The 10 mm stock varies by 0.1 or more, and the tongue's faces are the stock's own.
- **Taking the wing off:** the two bolts out from below, and the whole wing (plate, leaf, turntable, head) drops off
  the hanger; the mount stays on the crown. The leaf's screws are only reachable with the turntable off: its M3 × 16
  comes out from below first. Taking the eye or a hub cover off still needs the wing off first: the ear
  bolts are all that hold the mount.
- **Strength** (2026-12-10; the wing without its mount is 145 g, its centre of mass about 40 in front of and 26
  outboard of the joint with the wing across the eye; three times its weight for a jolt):
  - the plate's two M3: about 21 N of tension if the plate tipped forward, and 7 N outboard, against about 330 N of
    preload each at 0.2 N·m (the torque the nut seats allow, below);
  - the web, 2.0 × 16.1 just under the clamp: about 18 MPa bending (6061-T6 yields at 275);
  - the ear bolts: they clamp the web on the line between them, so the forward moment (0.19 N·m) prys against the
    clamp's own faces, which hold several N·m at that preload; in its own plane the web turns only if 12 N per bolt
    beats about 200 N of clamp friction;
  - the hanger beside the windows (both legs 4.1 or more, 10 deep) and the left plate's tongue (7.0 × 23, 24 long)
    are each under a few MPa. The audit's worst case (the left wing, a 3 g jolt and the swing servo's full stall
    torque) puts about 34 MPa in the bare web, 8 times under yield;
  - **the web is the weakest section** outside the joint. The bare 2.0 just under the ear's lower edge yields at about
    16 N on the folded wing's tip (24 N with it across the eye), about half what the joint takes. It stays 2.0: the
    eye back plate's ear in front and the saddle behind both come down to z −11.7, 0.5 below the clamp's edge.
    A 3.0 step could only start there, which leaves the section that yields, at the clamp's edge, at 2.0, and adds a
    stress raiser. Thickening it would mean moving the saddle's recess and the straight arms (the master).
- **Making it** (CAM not written yet; Kai's word first): T1 throughout.
  - The step down to the web (set the floor from the measured stock, 2.0 ±0.05), then the ear's two Ø3.4 on a helix.
  - The outline channel. It includes the hanger and its T-slot: both are part of the one through-profile.
  - The neck: open the foot with the outline channel first, then enter the neck sideways from it, at most 0.2 a level,
    with lubricant, retracting and blowing every 2 mm.
  - The windows and the reliefs, light finishing passes while the skin still holds, then the freeing laps last.
  - Deburr the windows' bed-side edges so the nuts slide. Keep clamps under about 9 tall within 12 of a path: the
    collet nut passes 9.7 over the stock.

**The base plate** (`base_frame`, `base_plate_local`). The old printed block's plan and thickness (6.95, between the
servo's tabs and the leaf), grown at its servo end to take the hanger's foot, in 6061 faced from the 10 mm stock.
Every hole is through and every feature is cut from its top, so it is one setup:
- the turntable screw's head (Ø8.5);
- the servo's window: the servo's body rises 4.4 into the plate, so the window is its outline + 0.75 with R 1.65
  corners, through;
- the leaf's three Ø3.4: the M3 × 20 countersunk go down through the leaf and the plate into pilots in the oak cap's
  ramp (the plate's metal takes no thread);
- the servo tabs' two Ø2.2, with Ø4.2 × 2.2 counterbores for the M2 × 16 heads. T1 can't cut a Ø2.2, and each sits
  0.65 from the servo window, its counterbore breaking 0.35 into it. In the CAM: the counterbores, then a T2 spot and
  a hand drill for the Ø2.2, **before** the window is cut, while metal still backs the 0.65 wall;
- the hanger's two Ø3.4, 6.0 apart;
- the register pocket for the hanger's tongue, 1.0 deep (5.95 of plate stays under it).
The left plate is its own part: the right's mirror with a **tongue** 21 back to its hanger ("Both wings").

**The oak servo cap** (`cap_servo`; Kai: the block "where the motor goes" should follow "the rest of the like mounting
plate stuff"). It was a box under the plate's servo end, 2.7 below the plate, the servo's tabs showing in the gap. Now:
- its outline is the plate's own, from the servo end out to x 4 (`cap_servo_outline`, `RAMP_X`), except that its outer
  end wall is 2.7 (it was 6.9), so the hanger's two bolt heads sit beside it, 0.5 clear, without the joint moving
  inboard into the wearer's view;
- **19.5 tall, for Kai's 20 oak:** the floor under the servo is 1.2 and the servo stands 0.2 above it (it was 2.5 and
  0.5, 21.1 tall);
- its top meets the plate's underside all round, the servo's tabs pinched in recesses 2.45 deep (open through the end
  walls) between the plate and the recess floor;
- inboard of the servo its underside rises in a straight ramp to 3.0 under the plate at its thin end (`RAMP_END_T`), so
  the base reads as one oak body flowing up into the plate;
- the leaf's three M3 go into 2.5 pilots, 9 deep, in that ramp; a Ø8.5 hole through it at the axis lets the turntable
  screw in from below.
It is two setups: from the top, the servo pocket, the tab recesses and the pilots; from the bottom, the flat floor, the
ramp (a 3D pass), the lead slot out through the end wall and the turntable screw's hole. Its flat underside is engraved
("Engraving on the caps").

The head's **turntable axle** is unchanged: her sector turns on a 4 × 0.45 brass sleeve in her leaf's bore, 4.1 long,
clamped between the sector's hub and an M3 washer under the leaf by an M3 × 16 socket head into an insert in the arm's
top face. That leaves 0.5 of axial play. **With the printed PETG sleeve** (`../../print/sleeves_1213`) the M3 × 16 is
only snug, as the column: the sleeve's top end bears straight on the printed sector hub, and a hard clamp crushes it.

**Closer (2026-12-10, the polish).** Only the head moved: 10 nearer the turntable axis ("The turntable arm"). The base
and the mount stayed where they were. Moving the whole wing back is limited by the base's oak servo cap reaching the
worn under-eye arm and the head model (12 back gives 2.5); moving it inward by the mount (3 in gives 0.27).

## Both wings (Kai: "symmetric on both sides ... their placement might have to just be a little bit different")

The left wing is the right's **mirror image, 21 mm further forward** (three layer pitches), so the two fans pass one
behind the other over the eye. Its base moves forward with it, but its **mount and hanger are the right's mirror, where
they are** (the crown's outer parts are mirror-symmetric to within 0.4 mm; its rail block reads the left cover's own
underside). So the left **base plate is its own part:** the right's mirror with a **tongue** from its back corner 21
back to the hanger's foot, at the plate's own height (`base_plate_outline(left=True)`), its two bolts under the tongue,
clear of its servo cap. A metal hanger cut along y can't run diagonally forward the way the left's printed fin did,
and the space behind the left base is the mirror of where the right base sits, so the tongue costs nothing. Its rack
plate is the mirrored profile, far face down ("Rack").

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

## Engraving on the caps (Kai's list, 2026-12-10: "The boat caps needs to be engraved as well, and also the kind of back cap")

Read as both caps, the front cap and the servo cap, and the back cap, the oak block's back (its servo boss's floor).
Depth maps first, as for every engraving on the crown: `docs/engraving-caps.png`, with the 16-bit maps, masks and the
strokes or fills in `engraving/cap_{front,servo,back}.{png,json}` (`engraving_caps.py`; the convention is
`graphics/engravings/README.md`, "Depth maps"). **Nothing is in the STEPs or the CAM yet: Kai looks first.** All
borderless.
- **Front cap:** a fan from the pivot (option B; see "Front cap engraving: options", below): a four-point star on the
  pivot column filled 0.45, and nine tapered rays from it toward the servo end, long and short in turn, 0.55 deep at
  the star running out to 0.08, T2. Until 2026-12-11 it was one line feather; Kai turned it down.
- **Servo cap:** its flat underside (not the ramp) carries the hub covers' crescent and star, design A, filled with
  **T2, 0.35 deep**, at 1.39 × their size: the base belongs to the hub cover above it. T2 is used because T14 (the
  tapered ball) isn't confirmed on hand, and 0.35 because the floor under the servo is now 1.2. The lead slot is
  kept 1.0 clear.
- **Back cap:** since 2026-12-13 the block's whole back (653 mm² inside the bevel, the full-depth block below) carries
  seven four-point stars from the band covers' star chart, T2 filled 0.45, each placed where it fits farthest from the
  others, largest first (R 4.4 down to 1.2). Until then it was three stars on the boss's floor (10 × 22); those files
  are in `superseded/full_block_2026-12-13/`. Kai asked for the engravings on 2026-12-13 ("And add engravings"), so
  this one goes into the CAM.
- Every cut stays at least 0.8 inside its face (oak edges chip) and 0.8 off a hole; on the aluminium front cap, 2.2
  (off the 1.0 chamfer, with 1.2 of flat). The deepest is 0.55 (the rays at the star).

## Front cap engraving: options (2026-12-11)

Kai: "I dont like the wings front cap engraving" (the line feather). Five options were drawn as depth maps,
borderless, on the front cap's face (`engraving_cap_front_options.py`, `engraving/cap_front_options/`, the sheet
`docs/engraving-cap-front-options.png`). **Kai: "i like b".** B is now `engraving/cap_front.*`.
- **A, star chart:** the band covers' four-point stars and an asterism of five, scattered with no rows.
- **B, fan from the pivot (chosen):** a star on the pivot and nine rays fanning back over the cap, the way the three
  blades fan from that same column. 146° to 214° from the pivot, long rays to 2.4 off the edge and short ones at
  60 %, starting 3.2 off the star so 0.38 of metal is left between rays where they meet.
- **C, solid feather:** the feather cut as flat vanes 0.35 deep with the shaft and splits left standing.
- **D, moon and a trail of stars:** the hub covers' crescent on the pivot and six stars thinning out behind it.
- **E, plain:** the chamfer only.
- Every option keeps 2.2 off the outline (the 1.0 chamfer plus 1.2 of flat) and 0.35 of metal between cuts. The line
  feather it replaces ran into the chamfer at its tip; it is kept in `superseded/front_cap_feather_2026-12-11/`.

## Spinning the other way (2026-12-11)

Kai: "make sure that the wings can spin the other way so they can face out from the head". Measured on the right wing
(the left is its mirror) by `whatif/reverse_swing.py` (`whatif/reverse_swing.json`, every 5° to 180° past folded, fan
folded and spread); pictures `docs/reverse-swing.png` (`whatif/reverse_pictures.py`).
- **Past folded, it is blocked almost at once.** Folded, the wing points out and a little forward, its cap facing
  back. Turning it the other way swings the head back along the side of the head, through what holds it up:
  - at 10° the oak block is 0.69 from the 24T;
  - from 15° the block runs into the pad plate, then the spread servo, the cam plates and blades into the pad and
    side plates and the hanger bolts; the cap reaches the headband from 15° too.
  - The drive has no more room either. The MG90S has 11° left below folded, and the half gear 15° of teeth.
  - Making it possible would mean a new mount, a servo with more travel or a different ratio, and a fuller gear.
- **A pose that already faces out:** 67.5° into today's swing (turntable 82.5) the cap faces straight out from the
  head (crown +x on the right) and the wing points forward. With the fan spread there it keeps 6.76 to the crown and
  touches none of its own base parts. For the firmware that is the swing servo at 78.5 on the right and 101.5 on the
  left, then the fan spread. It needs no part changes. The order rule over the eye doesn't come into it: the wings
  stay at their own sides.
- **Kai: "parallel to eye".** Read as the wing out at the side with its fan in the eye's plane: the across-the-eye pose
  turned half a turn, turntable −7.5, 22.5° past folded. Pictures `docs/out-parallel.png`
  (`whatif/out_parallel_pictures.py`). What stands in the way there, with the fan spread:
  - the oak block's servo end runs 5.5 into the mount's hanger (210 mm³) and into the 24T (34 mm³). That corner is the
    fan servo's 2.0 wall, so it can't be trimmed away: the swing servo, 24T and hanger would have to move round the
    sector;
  - the front cap reaches the headband (0.12 by the point cloud, so touching);
  - spreading the fan slides the cam plates into the green stone's LED cover and the straight arm. That happens at
    turntable 0 as well (7.5° short of parallel), so this is the stone, not the angle: the green stone or its cover
    would have to move;
  - the drive: the servo would need its whole 180° (re-phased so 0 is −7.5 and 180 is the in end, no margin left) or a
    26T pinion for a little step-up, and the half gear about 10° more teeth past folded (a printed shape change).
- **What works today, firmware only:** spread the fan at the folded end (turntable 15). The wing is out at the side,
  22.5° short of parallel and angled forward, and the cam plates keep 1.51 to the green stone. It is the left
  picture in `docs/out-parallel.png`.

### Built: the redesign for parallel (Kai: "Redesign for parallel")

The wing now turns out to `BETA_OUT` (−7.5), its fan in the eye's plane, and spreads there. Folded (15) stays the rest
pose; out is 22.5 beyond it the other way. The pose across the eye is exactly where it was. Pictures:
`docs/wings-out-parallel.png` (`wings_out_render.py`). The files before it: `superseded/parallel_2026-12-11/`.
What changed, each for one reason:
- **The turntable axis is 9 further out and 3 further back** (`TURNTABLE` (−24, −32) → (−33, −35), her frame). The
  out pose is the in pose turned half a turn about the axis, so moving the axis moves it twice as far. Moving the
  wing alone outboard does not help: from 8 to 20 out, the spread fan's cam plates still ran into the green (right)
  and yellow (left) stones, because spreading lifts the cassette 12 up the axis right under them
  (`whatif/parallel_out.py`). Shifted 12 out and 8 down they cleared, and the axis move gives 17 out and 5 down.
  Tried: 6 out left 0.16 to the yellow cradle; 9 out and 3 back is the best of the five tried on both sides.
- **The base is turned 6° about the axis** (`BASE_TURN` −6): the leaf, the swing servo and pinion, the base plate and
  the oak servo cap. Untouched, the oak block met the larger pinion 3.5° past out, inside the servo's reach. Turned,
  it keeps 0.57 at 8° past out, and the servo can only reach 7.8° past. At the in end the base then sits 6° further
  round from the wing; nothing on the base comes nearer than 2.43 out to 27.5° past in. The base plate is still
  square to the axis, so it is tilted only about crown y, as the joint needs.
- **The swing gears are 25T on 23T** (`SWING_GEAR`), module 1, 24 between centres as hers, so the servo doesn't move.
  Out to in is 180° of turntable, which a 180° MG90S can't give 1:1 with any margin; 25:23 makes it 165.6° of servo,
  7.2° spare at each end. Torque at the turntable drops 8%: the swinging head needs about 0.09 kg·cm against gravity
  (80 g, 40 off the axis, the axis leaning 16°) and the MG90S gives about 1.8. The half gear's teeth now run 222° of
  its own circle (`SECTOR_TEETH`, cut through tooth spaces): 12° past in, 22.5° past out. In mesh, 0.07 clear, at every
  pose from 7.8° past out to 7.8° past in.
- **The turntable arm keeps 0.5 off the fan servo's boss** (`arm_clip`): from the moved axis, the hull to the arm's top
  ran 4 into the boss's flared wall. Its narrowest part is still about 18 wide.
- **The mount does not change.** The base plate's outline is the hull of its core and the hanger's foot, so it simply
  reaches the hanger from its new place: R 59.4 × 38.9 (was 53.2 × 40.1), L 60.0 × 59.9 (was 56.0 × 60.9). The joint,
  T-slot, tongue and pocket are unchanged. Both are now made as thin-stock stacks ("Base plate stack", below).
- **Parts that change shape:** the base plates (6061, cut), the half gear with its arm (`sector`, printed) and the
  swing pinion (`pinion24`, printed, now 25T). Everything else is the same shape: the leaf's STL moved with the axis,
  not its outline. **The sector and pinion24 on the card's `SHORT_A` and `NIGHT_A` plates are the old 1:1 ones:
  don't fit them to this design.** The new ones, both wings, are one plate: `../../print/wings_parallel_1211/Wings_swing_gears_parallel_A1_PLA_bbs.gcode.3mf` (2 h 32 m,
  31.7 g, with the printed lower base layers).

Checks after it (`wings_check.py all`; `out` and the past-out `over` are new):
- mech: 0 clashes over 207 pairs, gears in mesh at every pose, drive μ 0.119 / 0.238 as before.
- Across the eye and spread, nothing changed: the left pair still 5.02 together, 7.16 right first, the order rule as
  it was. `pad_seat` 0.333. The green cradle's closest pass is now 4.10 (was 2.62), folded; the left wing's closest to
  the yellow stone 6.83 (was 4.45).
- Out (16 poses, both wings, folded out then spread there): 0 clashes. The closest to the crown is the right block to
  the green cradle, 3.20, and the left cap to the yellow LED cover, 4.45; the cap keeps 9.0 to the headband. The block
  keeps 3.29 to the pinion at out.
- Past out: 3.20 to the crown up to 3°, then the cam plates near the green LED cover: 1.71 at 8°. The block to the
  pinion: 2.32 at 3°, 0.57 at 8°, touching at 10°. The servo reaches 7.8°.
- The view gets a little better, because the base sits further out: both eyes blocked folded 24.8 / 26.0% (was 27.7 /
  31.2), in 49.5 / 49.2% (51.0 / 51.9), spread 64.2 / 59.6% (66.4 / 62.8). The eye opening covered spread: 22.1%, as
  before.

For the firmware: `docs/servo-angles.md` (the planning session owns the edit). The servo angles are also in
`wings.json` → `placement.swing_servo_deg`.

## Base plate stack (2026-12-11: no more 10 mm stock)

Kai, to the planning session: "that's the only 10mm thick plate. So if there's any more 10mm stuff, then maybe adapt
it. So prioritize the things that really need that thickness." and "I have more 5 mil. Ideally, we wouldn't use much
more. Then I've got 2 mil and 3 mil. But no more 10 mil." The one 10 mm plate (100 × 100) holds the two mounts, which
need the thickness (the hanger's T-slot and windows), and not both base plates. Since the base plates were reshaped
for the out pose anyway, **both are now made as stacks of thin 6061**, and the 10 mm goes to the mounts alone.
Picture: `docs/base-plate-stack.png` (`base_stack_picture.py`).
- **Layers, top down:** `base_plate_top3` (3.0 sheet), `base_plate_mid2` (2.0), `base_plate_bot2` (2.0); the left's
  in `step/left/`, `_L`. R 59.4 × 38.9, L 60.0 × 59.9, like the solid plate.
- **Why 3 on top:** every blind feature is near the top: the register pocket is 0.90 deep and the M2 counterbores 2.2.
  In a 3.0 layer both stay blind, as drawn. The two 2.0 layers are the plate's section with every feature through,
  so each layer is one flat setup, with no flip. A 2.0 top would leave the counterbores 2.0 for the 2.0 M2 heads, flush
  against the leaf. No 5 mm is used.
- **Why it holds:** the stack is clamped between the leaf and the oak servo cap by the leaf's three M3s, and onto the
  hanger by its two M3s from underneath; epoxy between the layers stops them creeping. Every hole runs through all
  three, so the five 3.4 holes align them while the glue sets (stand them on five M3 screws).
- **7.0, not 6.95:** the stack is 0.05 thicker than the solid plate. Its top stays at the leaf, so the swing servo
  hangs 0.05 lower on its tab screws; the pinion's mesh and its spline (3.6 deep) don't notice. Sheet thickness varies
  by more than that: measure the three and note the total.
- **The two 2.2 holes** (the servo tabs' M2 pilots, 0.65 from the window): T2 spots them in every layer; drill them
  2.2 through the glued stack from the top, using the top layer's spots.
- `base_frame` (the solid 6.95 plate) stays the assembly model the checks use, and a fallback if 10 mm turns up.
- **Stock:** 3.0 sheet for the two tops (about 60 × 39 and 60 × 60, plus clamping margin); 2.0 sheet for the four
  others (two of each).

**The printed lower layer (the plan since 2026-12-11).** Kai, while cutting the 3 mm tops: "Can we print part of the base
layers? Like I'm cutting the 3mm now. Can we like 3D print the other bits maybe?" Then: "Can we print them, and then if I've got time later, maybe I'll cut them, and stock as well. We're a bit low on material."
So the base is the 3.0 aluminium top on this printed layer; `mid2` and `bot2` wait for time and stock.
- **What it is:** `base_lower_print` (and `_L`), one PLA part per wing in place of `mid2` + `bot2`, under the same
  aluminium top. It is printed solid (100 %), flat, on `../../print/wings_parallel_1211` with the new swing gears.
  `mid2` and `bot2` are unchanged and stay the metal route; their programs are written.
- **Shape:** the metal layers' section, with every edge moved 0.1 (`BASE_PRINT`). The five 3.4 holes print as 3.6,
  the 8.5 as 8.7, the servo tabs' 2.2 as 2.4, and the window 0.2 wider. The outline sits 0.1 inside the top's.
  - **Why the allowance:** printed holes come out about 0.1–0.2 small. At 3.6 the part still stands on the five M3
    screws, and the aluminium top's 3.4 holes do the aligning.
  - **Why 3.95, not 4:** it keeps the stack at the solid plate's 6.95. It slices to 3.92, so the stack is 6.92 and
    the servo hangs 0.03 higher than drawn; the mesh doesn't notice.
- **What the plastic changes:**
  - **The leaf's three M3s:** they clamp the layer between the aluminium top and the oak servo cap. No head bears on
    the PLA, and it is only in compression.
  - **The hanger's two M3s:** their socket heads bear on the PLA from underneath, so put a washer under each. They are
    6.0 apart, so use two 6 OD washers (DIN 433) or one strip with two holes. With 0.5 added, the bolts still pass
    their nuts by 1.2 or more (from 2.09 and 1.69).
  - **Torque:** snug, not hard: **0.2 N·m at most** (assembly step 10: the nuts' window fillets set the limit; the PLA
    alone would take about 0.4), a light twist on the short arm of the 2.5 key. Past 0.4 the heads start
    to sink into the PLA.
  - **Creep:** PLA creeps under bolt load, so re-tighten all five after a day, and again if it loosens.
  - **Heat:** PLA softens above about 55 °C, so keep the wings out of a hot car.
  - **Gluing:** epoxy between the layers, as for the metal; scuff the PLA first.
  - **The servo-tab holes:** they print clear at 2.4, so drill only the aluminium top, at its 2.2 spots.
- **Why it is good enough to fly:** the aluminium top keeps every job that sets a position: the register pocket for
  the hanger, the counterbores, the servo window and the tab holes, so the pinion mesh is set by metal. It also
  carries most of the bending: 3.0 of 6061 is far stiffer than 3.95 of PLA. The loads on the lower layer are small:
  at stall the swing servo's tabs push about 6 N each, and the wing's weight is a few newtons. If it loosens, or once
  the 2.0 layers are cut, swap them in; nothing else changes.

## Full-depth block (2026-12-13)

Kai, 2026-12-13: "with the machine versions of the wing spread cat, can you remodel it so it's thicker, so it fits the
the whole kind of set, like the thickness of the servo is the whole part. Also, make sure that the holes are actually in
cam. Using the corn bits for wood's fine. ... And add engravings."

**Reading:** "the wing spread cap" is the oak block the fan (spread) servo sits in (`block`, `block_L`), the part he
asked to have printed earlier the same day as "the back caps of the wing spread servo". Until now it was 20 deep only
at the servo (the boss) and a 6 mm plate everywhere else. Now the whole outline is the servo's 20 (`BLOCK_FULL`).

- **Shape:** the head's outline from the front face (z -2) down to the boss's floor (z -22), with the boss's 4.0 × 45°
  bevel all round the back edge. A chamfer of 4 fails on the R 3 corners, so it is a tapered extrude of the outline
  inset by 4, trimmed to the outline. The boss (`boss_solid`), its flare and the 1.2 tab-end chamfer are not used.
- **The arm's pocket** (`arm_nest`, `ARM_NEST`): the printed arm (`sector`) bolts to the old plate's back at z -8.
  It still does: the pocket's ceiling is that face, the same two M3 × 10 countersunk screws from the front go into its
  inserts, and nothing is reprinted. The arm is flush with the block's -y edge (y -11.0 against -11.6), so the
  pocket is open out that side. The arm leans, so the pocket has two flat steps, each the arm's widest section plus
  0.5 (so the cutter's R 1.59 inside corners clear the arm's square edges, and it drops in without filing): x -33.0 to -10.5 up to
  the ceiling, and x -36.6 to -10.5 below z -18.6, to y 2.0. The wide step stops 0.7 under the
  servo pocket's floor (-17.9), and the narrow one leaves 2.4 of wall to the servo pocket.
- **The 24T's relief** (`PINION_RELIEF`): the swing's 25T pinion comes up under the back as the wing swings in. With
  the full block it was 0.4 away at in (beta 172.5) and touching from 175. The wide step carries on out the +x end on
  the -y side (to y -5.5). It now clears by 1.5 at 172.5, 1.5 at 175.5 and 1.1 at 178.5 (6° past), and touches at
  182 (9.5° past). The old block cleared by 1.76 at 6° past.
- **Column screws:** a Ø6.4 counterbore from the new back up to the old back face, with the countersink at its top as
  before. They are still M3 × 30 countersunk.
- **Lead slot:** unchanged, from the back out through the +y end wall. (Moved to the −y end on 2026-12-14: "Servo lead exits".)
- **Volume:** 19 377 mm³, up from 11 047 (about 6 g more oak each side at 0.75).
- **Checks (2026-12-13):** `mech` 207 pairs, 0 clashes; crown: 0 clashes, the block's closest is the green stone's cradle at
  2.61 (4.10 before), then the straight arm 4.47 (5.25).
- **Printed copies:** the `WING_PLA` plate (2026-12-13) has the old block. If it is printed already, it still fits
  as before.
- **Fusion:** the master's wings stage is not re-imported yet (it waits on Kai's word, with the 25T hub).

## Swing pinion hub (2026-12-13: one snapped)

Kai, 2026-12-13: "the big gears that clip onto the servo, I just had one that snapped. So we've got quite a big radius
around the aluminium bit that sits just below it. So you can make the bit that surrounds the servo bit a lot bigger, if
that makes sense."

**The gear: the swing pinion** (`pinion24`, 25T since 2026-12-11). It presses onto the swing servo's MG90S spline. Its
hub hangs down into the leaf's **12.4 window**, the "big radius around the aluminium bit just below it". The leaf is
3.6 of 6061, with the window cut 12.40 (`../../cnc/plate10_100x100`).
- The hub was hers: Ø6.4 round a 4.7 socket whose spline grooves reach Ø5.0. That left **0.7 of wall** (0.85 to the
  socket), printed with the profile's 3 walls and 15 %.
- The fan's 16T (`pinion16`) also presses onto an MG90S spline, but it has no thin hub. Its socket is 3.6 deep inside a
  solid 7 thick gear, with 4.4 of wall to its tooth roots. It is unchanged.

**The new hub** (`PINION_HUB` in `wings.py`, `swing_pinion_hub()`):
- **Ø10.6** (r 5.3; it was Ø6.4). It's a ring from r 3.0, outside her spline grooves, fused onto her hub, so the socket is
  cut exactly as before.
- It runs from the gear's underside down to **0.5 over the servo's bump**. That's z −4.6 in the pinion's frame, against
  the bump's top at −5.1. Her old hub's own Ø6.4 still reaches −4.8.
- **R 0.5 fillet** where it meets the gear's underside.
- **Unchanged:** the teeth, the 4.7 socket (3.6 deep, with her grooves) and the Ø2.2 horn screw hole. Every face of the
  old part is still there: the old part minus the new one is empty, and the new one adds 203.7 mm³, all inside r 5.8
  and between z −4.6 and −1.0.
- Section: `docs/pinion-hub-2026-12-13.png` (`tools/pinion_hub_section.py`, then `pinion_hub_picture.py`).

**Why it stops where it does.** It was measured on the assembly, both wings, at every swing angle from 7.8° past out to
7.8° past in. The hub is round, so turning doesn't change its distance to the base.
- **Radially:** 0.9 to the leaf's window wall. The fillet's outer edge keeps **0.57 to the leaf's top edge**: the gear's
  underside is 0.4 over the leaf, so the fillet can only flare out to r 5.8 before it nears that edge.
- **Downward:** 0.50 to the servo's bump, as modelled (a plain Ø11.8 × 2.5 cylinder; a real MG90S top may have a
  collar, so Kai turns the wing through its swing by hand after fitting: `../../print/pinion_hub_1213/README.md`). Below that is the servo itself, so it can't reach the base plate. The base
  plate is 1.52 away, the hub's nearest leaf screw 3.30 (the teeth stay 0.8 from one, unchanged), the sector 5.75.
- **A thicker web:** the gear is already a solid 4.0 disc from the bore to the teeth.
  - Below it there's only 0.4 to the leaf, as before.
  - Above it is the face the part prints on. A boss there would lift the teeth off the bed, onto supports, and the
    horn screw would need to be longer.
  - It isn't the weak section. So the web is unchanged.

**Strength** (MG90S stall, about 2.2 kg·cm, 0.22 N·m):

| | old | new |
| --- | --- | --- |
| hub diameter | 6.4 | 10.6 |
| least wall past the spline grooves | 0.70 | 2.80 |
| hub section | 13.9 mm² | 69.9 mm² (5.0 ×) |
| torsional section modulus (J / r_o) | 34.7 mm³ | 223.7 mm³ (6.4 ×) |
| shear in the hub at stall | 6.3 MPa | 1.0 MPa |
| hub to gear | sharp corner | R 0.5 fillet |

- **The weakest section now** is the teeth themselves: about 17 N at the pitch circle, about 13 MPa at a tooth root
  (Lewis, 4.0 face). That stress runs within the layers.
- The spline socket's own grooves (unchanged) are next.
- The hub drops from about 6 MPa to about 1 MPa, carried across the layer bonds.
- The section figures are the z −3 cut through the STEPs (OCCT surface properties, J 110.9 → 1185.6 mm⁴), from the
  2026-12-13 review (`review_2026-12-13.md`, finding 1). The modulus row first read 20.6 → 141.5 (6.9 ×), which was
  wrong; the shear row was 6.7. Nothing in the design changed.

**Printing:** PLA (Kai's default; PETG only where the material is the mechanism), **100 % infill, 5 walls**, gear face
down and hub up as before. The plate is `../../print/pinion_hub_1213/`.
- **Layers** lie across the spline axis.
- The spline's bursting load and the tooth load act within each layer.
- The torque passes up the hub into the gear as shear across the layer bonds, PLA's weak direction. That's why the hub's
  section was the thing to grow, and why the hub prints as solid perimeters.

**Checks:** `wings_check.py all` (2026-12-13, about 23 min): mech **0 clashes over 207 pairs**, the gears truly in mesh at every pose (sector to 25T 0.023 to 0.075, as before; the rack 0.144), the spline press fit as before. The only row that moved is the base plate to the pinion, 3.56 to **1.52** (the hub's nearest approach). The crown, left, out, overshoot, joint, pad_seat, head_through_slot and view results are the same as before, timings aside. The gear's underside stays 0.40 over the leaf's top: that was there before, and the new material keeps its 0.5.

**Fusion:** not touched. The master needs the new pinion: re-import the six `step/wing*_on_crown_*.step`. The STEPs are
re-exported; the other parts in them are unchanged, and a full rebuild's STLs differ from today's only in `pinion24` and
`pinion24_L`. Before: `superseded/pinion_hub_2026-12-13/`.

## Servo lead exits (2026-12-14)

Kai, at the bench with the right wing, 2026-12-14: "the cable comes out the opposite side of ... all the places where
the cables come out of the plates are on the different side to where the servos seem to be saying that they go on the
CAD." He is right. An MG90S's lead leaves the case at the **shaft end**, low on that end face (the TowerPro SG90
drawing, whose case the MG90S shares, and the AZ-Delivery MG90S sheet). Both lead slots were cut at the far end, on
both wings, in every made copy. Before this change: `superseded/servo_leads_2026-12-14/`.

- **`SERVO_LEAD_END = 'shaft'`** in `wings.py` puts both slots at the shaft end (`'far'` rebuilds the old slots
  exactly as cut, for the bench pages; block 19 173.7 mm³ either way, checked against the pre-change module).
  `SERVO_LEAD` is the lead as modelled: centre 3.3 over the case bottom, a rubber strain-relief boot 7 out × 4 wide × 4
  tall (the SG90 drawing's boot is about 7 long), a flat 3.4 × 1.3 lead, folded back on itself at the boot's tip within
  1.5 (`LEAD_HOOK`). These are read off the SG90 drawing (±0.5) and a usual 26 AWG lead, not measured: clones differ, so
  measure yours (a longer boot eats the fan lead's 0.65 at the out pose, below).
- **Fan servo, oak block** (`block_lead_slot`): 5.0 wide (was 4.0), centred on the servo pocket (W x −42), from the
  back face (z −22) up to z −10.5 (3.8 over the lead), out through the **−y end wall** (outer face y −11.6) and 3.5
  under the servo's end. The old slot at the +y end is **gone**: filling it only adds oak, at the end where the green
  stone's cradle passes closest, and nothing reached into it. The roof is 2.5 lower than the old slot's, so 2.5 of
  oak stays under the −y tab pilot (3.5 as drilled, 5 deep), and the M2 × 8's tip (z −7.5) is 3.0 above it.
  Volume 19 116 mm³ (was 19 174).
- **Swing servo, oak servo cap** (`cap_lead_slot`): 5.0 wide, centred on the pocket (leaf-local x −24), from the
  bottom face up to z −23.3 (as before), out through the **+y end wall** (outer face y 12.0). Its −y end wall is solid
  again. The +y tab pilot breaks 0.65 into the slot's roof, as the −y one did into the old slot; the screw's tip
  stops 2.2 short. Volume 11 742 mm³.
- **The left wing** is the mirror, so its slots move the same way (`block_L`, `cap_servo_L`).
- **The checks see the leads, as fitted:** `wings_check.py` sets `Parts.CHECK_LEADS`, so each lead rides with its servo
  through every check (mech, crown, out, over, left, view) as the boot plus the first taped run of lead
  (`spread_lead_stub`, `swing_lead_stub`, the routes below). The exports leave them out. Until the 2026-12-14 review the
  stub was a 2 collar and the lead straight out 2.0 past the face: it stopped short of the real boot's tip and its bend,
  so it could not see the base frame's edge at the out pose.
- **Where the leads go from there:**
  - *Fan servo:* its lead comes out of the block's −y face, the face toward the base plate, with a 3.45 gap to the
    plate. The 7 boot can't turn in the 5.7 from the servo's end to that face, so it sticks 1.3 out, leaving 2.15 to
    the plate's plane. At the out pose the plate's edge lies 2 under the exit (toward the back) and it covers the exit
    from there to 7.5° past out. So: **fold the lead UP (toward the front) right at the boot's tip**, tape it flat up the
    −y face to 5 under the front, then outboard along that face and off the block's servo end (−x), and leave a loose
    loop from there to the crown, about 35 mm of slack for the full 180°. As modelled (`spread_lead_stub`) the fold keeps
    0.65 to the base frame from the out pose to 7.5° past it (1.1 at 2.5° short of out, 5.5 folded), 2.2 to the M2s,
    2.8 to the web and rail block, 5.4 to the swing servo, 6.9 or more to everything that swings with it. A lead bent
    down toward the back (the earlier advice in this section, and the review's sweep) meets the plate's edge at the out
    pose: not that way. Measure the boot first: each 1 it is longer than 7 takes 1 off that 0.65.
  - *Swing servo:* it is on the crown side and does not move. Its lead now comes out of the cap's **front** face (crown y
    142.4) where it used to come out at the back by the hanger. Bend it down and run it about 35 mm back under the cap
    (tape) and up the hanger's outer face. As modelled (`swing_lead_stub`: boot, fold down, down the end face, under
    the cap to its −y end) nothing that moves comes within 23.8 of it, and no part of the base within 7 of any of the
    cap's walls (an earlier note here said the hanger's bolt heads were 0.5 from the inboard end wall: they are 15).
- **Engraving:** both slots now reach engraved faces. The cap's crescent (its underside) sits right under the new
  slot, which takes about a fifth of its outline. On the block's back, the top point of star 1 (R 3.4, at W
  (−42.1, −3.1)) comes within 0.65 of the slot. `engraving_caps.py` now keeps the cap's design off the new slot
  (`CAP_SERVO_CCY`: the crescent and star centred at local y −7.0, was 3.5; scale 1.41, was 1.39; 0.9 to the edge,
  1.75 to a hole). The back's stars are placed from the block's real back face, so they now avoid the new slot. Star 1 moved.
  Both depth maps (`engraving/cap_servo*`, `cap_back*`) and `docs/engraving-caps.png` were re-run on 2026-12-14. On the
  parts already cut, the slot clips the old engraving.
- **Made parts (all have the slot at the wrong end):** the oak servo caps (cut 2026-12-12), the full-depth oak blocks (cut 2026-12-13), and
  the PLA blocks of `WING_PLA` (the pre-full-depth block, if printed). Bench fixes, one page per part, are in
  `docs/assembly/lego_leads/` (`lego_leads.py`): saw and chisel a 5-wide slot at the shaft end. Every size on them is
  taken from an edge you can put a ruler on, since the servo pocket can't be seen from the cutting side and the
  block's back has a 4 × 45° bevel (the back edge isn't a corner to measure from):
  - *Block (oak or PLA):* from the back, the near kerf 6.1 in from the block's end face (the servo end, −x; the cut is
    in line with the servo's tab screw hole at that end), 5 wide, 8.7 in from the −y side face (through its 5.2 wall,
    on 3.5 under the servo's end, so it opens into the pocket), and stop 8.5 short of the front (tab) face.
  - *Servo cap:* from the bottom, the near kerf 6.8 in from the −x end face (in line with the servo's tab screw hole at
    that end), 5 wide, 8.2 deep from the flat bottom, 10.6 in from the +y end face (through its 5.6 wall, into the
    pocket).
  Leave the old slot; it's just an empty hole. Page 01 shows which way round each servo goes; each part's page 2 shows
  the lead's way out (block: up, never down to the back).
- **Out of date, not regenerated (2026-12-14):**
  - `../../cnc/wing_oak` `nc/blocks`, back setup: the lead slot moves from the +y end to the −y end, W x −42
    (centred on the pocket), y from −2.9 (the round end) out past −11.6 to −17.1. It goes from 4.0 to 5.0 wide (r 2.5)
    and its roof drops from z −8 to −10.5 (so 11.5 up from the back, not 14). The back engraving's stars need
    re-placing round it (star 1).
  - `nc/servo_caps`, bottom setup: the slot moves from the −y end to the +y end, x −24, y from 1.4 out past 12.0 to
    16.0, same width (5.0) and roof (z −23.3). The BOTTOM_engrave crescent moves or shrinks clear of it.
  - The printed blocks (`../../print/wing_block_print_1213`, `wing_pla_1213`): they come from the pre-full-depth STL,
    with the old slot. Reslice from `stl/block.stl` (and `_L`), or file the slot by hand (the bench page).
  - Fusion: the master's wings stage still has the old block and cap (re-import the STEPs; saves need Kai's word).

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
  T2 marks, drilled 3.0 by hand: no thread (Kai's list, 2026-12-10; "The head", item 3).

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
| Rack (her teeth, cut on its side with T2; two notches open at the back; the left is the same part turned over) | 6061, the 10 mm offcut, two setups | `rack_plate` | 10 × 24 × 5 |
| Rack, printed stand-in (flanks thinned 0.05, slotted holes) | PLA, printed flat | `rack_print` | 11.9 × 23.9 × 5 |
| Rack stack: spacer under cam plate 1 (two M3 heat-set inserts from its top) | PLA, printed flat | `cassette_spacer` | 9.25 × 24 × 5 |
| Rack stack: countersunk clamp over plate 2 (both run on the Z1 2026-12-13; the printed one is a drop-in) | 6061, 3.0 | `cassette_clamp` | 9.25 × 24 × 3 |
| Housing block (the boss under the fan servo blended into its plate; its floor is the engraved "back cap") | oak, 20 (from 21.5 stock) | `block` | 58.6 × 34 × 20 |
| Front cap (6061 since Kai's overnight list, 2026-12-11; the right one cut from the 5 mm L plate) | 6061, 5 | `cap` | 58.6 × 34 × 5 |
| Spacers (3.45, 3.9, 3.9, 1.0 top, and 21.55; Ø6/Ø3.3; the 3.45 and the 21.55 have a Ø9 × 1.0 foot) | PLA | `spacers` | |
| Assembly shim (a fork, two per wing; used only while assembling) | PLA | `assembly_shim` | 20 × 14 × 2.4 |
| Printed lower base layer: the plan, in place of `base_plate_mid2` + `bot2` under the 3.0 top ("Base plate stack") | PLA, 100 %, printed flat | `base_lower_print` | 59.2 × 38.7 × 3.95 (L 59.8 × 59.7) |
| Turntable: her half gear and the flat arm to the block, one part; hub bored M3; three inserts (two for the block, one for the turntable screw in the arm's top face) | PLA, printed flat on its underside, no supports | `sector` | 34.4 × 39.4 × 12.5 |
| The swing pinion (25T since 2026-12-11, still named `pinion24`; its hub Ø10.6 since 2026-12-13, "Swing pinion hub") and her 16T (7 thick, straight) | PLA; the 25T at 100 %, 5 walls | `pinion24`, `pinion16` | 26.8 × 26.9 × 7.8; 18 × 18 × 7 |
| Her leaf | PLA | `leaf` | 41 × 16 × 3.6 |
| Base plate (the old printed block; keeps the name), under the leaf, everything through, from its top, with the hanger's register pocket; the left's has a tongue back to its hanger | 6061, the 10 plate faced to 6.95, one setup | `base_frame` | 54.5 × 39.5 × 7 (left 57.2 × 60.3 × 7) |
| Mount and hanger: the 2.0 web (the old side plate), the rail block and the hanger down to the base plate, with the T-slot, one piece (as cut: front face up) | 6061, 10 plate, one setup from the front | `mount` | 26.8 × 50.2 × 10 (8 wider since the outboard move) |
| Servo cap ("the big cap"): the base plate's outline out to x 4, its underside ramping up to the plate | oak, a 20 offcut, two setups (the ramp a 3D pass) | `cap_servo` | 37.3 × 35 × 19.5 |
| Whole wing on the crown, each body named and coloured by material | | `wing_on_crown_*.step`, `wing_L_on_crown_*.step` | |

One 2.0 6061 sheet takes six plates per wing. Volumes and sizes: `wings.json`.

**Machining** (the blade programs are in `hardware/cnc/wing_blades/`, README there; a separate machining session, "Wing metal parts: Z1 machining helper", writes the cam plates' CAM and helps at the machine):
- **The 10 mm aluminium** (the mounts and hangers; the racks from its 12.5 × 100 offcut): **T1** for the outlines,
  the step, the T-slot, the holes and the racks' notches and faces; the racks' teeth with **T2**, cut on their side
  ("Rack"). The base plates are 3 + 2 + 2 stacks now ("Base plate stack"). Nothing is threaded (Kai has no taps,
  and T17 needs a 4 mm collet).
- **The 2.0 aluminium** (blades and cam plates): **T1**, the single-flute O 3.175, for every outline, bore and slot;
  **T2**, the 30° V-bit, for the engraving and the spots; cam plate 0's two bolt holes are T2 marks, drilled 3.0 by
  hand (no thread). The blades' 1.0 follower holes are hand drilled. Never T20 on the metal: every pass in 2.0 is shallower than its ~3 mm up-cut zone, which packs
  chips and snaps it. The programs and their limits are in `hardware/cnc/wing_blades/README.md`.
- **The oak** (block, caps): **T20, the 3.175 compression bit**, for the outlines, holes and pockets, in passes of 6 or
  more; **T3, the 90° chamfer**, for the countersinks; **T9, the 2.0 corn bit**, for the R 1.0 corners of the nut
  pockets in the cap. The block's blended boss and the servo cap's ramp are 3D surfaces (a 3D pass, the
  `opencamlib-cam` skill). Engraving: T2 ("Engraving on the caps"). Programs in `hardware/cnc/wing_oak/`, out
  of date for the block, both caps and the retired fin panel; **CAM waits until Kai has looked at the CAD**
  (2026-12-10).
- **T2 spot, then a hand drill:** the four Ø1.6 M2 pilots in the oak (block and servo cap). There is no bit for them.
- **The block's and cap's tab end (the 2026-12-11 trim, `TAB_END_MARGIN`):** the 0.3 beyond the servo tab is flat margin on
  the block's top face, not a wall. The tabs sit on that face (no recess), and the oak under it is solid full depth
  from the servo pocket's end (y 17.4) to the end face (21.9). The cap is solid there too, with only its 1.0 top
  chamfer at the edge. The thinnest oak there is the 1.7 between the tab screw's Ø1.6 pilot (y 19.4) and the end face.
  Lay the block's grain across y, so the M2 can't split that end along it, and drive the M2 gently.

The gears stay printed. Cutting the pinions' module 1 teeth would need an end mill under 0.8 and still couldn't
clear the 16T's roots. The rack is cut on its side with T2, the one shape where a cone fits her gap ("Rack").

### Fasteners and bought parts (each wing)

| | Qty | Where |
|---|---|---|
| MG90S | 2 | swing (under the leaf) and fan (in the oak block) |
| M3 × 30 countersunk + M3 nut | 2 | pivot column and rear column, up from the block's back into nuts in the cap |
| 4 × 0.45 brass tube | 3 × 2.1, 1 × 4.1 | blade bearings; turntable sleeve (or the printed PETG tubes, `../../print/sleeves_1213`: snug torque only) |
| M3 washer | 1 | under the leaf on the turntable axle |
| M3 washer, DIN 433 (6.0 × 3.2 × 0.5) | 6 | both ends of each blade's bearing tube |
| Epoxy | | the two column nuts into the cap |
| M2 × 5 cap screw, **12.9 alloy steel**, head filed to Ø3.0–3.4 × 1.6 | 3 (+1 spare) | the followers: up from under the cam plate, glued into the blade's 2.0 hole |
| Follower sleeve, 3.0 OD × 2.1 bore × 2.95 | 3 (+1 spare) | brass tube 3.0 × 0.45 cut to length (to buy, about £3 for 300 mm), or the printed PETG sleeves |
| Epoxy (Kai, 2026-12-14: no Loctite 638; slow or 5-minute) | | the follower screws into the blades: a thin smear on the screw's top 1.5 only, sleeve greased and kept clean; overnight before assembly, 24 h before the fan servo works hard (`docs/assembly/lego/follower_epoxy.png`) |
| Loctite 243 (medium threadlocker) | | the hanger's two M3, the rack stack's two M3 (to buy: none on hand) |
| M3 × 20 countersunk, 1.0 ground off the tip (19) | 2 | the rack stack: down through the clamp, plate 2, the rack plate and plate 1 into the inserts in the cassette spacer; the shank runs on through plate 0's 3.0 holes |
| M3 heat-set insert (slim: 4.0 hole, 4 long or less) | 2 | in the cassette spacer, from its top |
| M3 × 10 countersunk + heat-set insert | 2 | block onto the turntable arm |
| M3 × 16 socket head + heat-set insert | 1 | turntable axle into the insert in the arm's top face (not in the parts on hand; a countersunk on the washer works) |
| M3 × 20 countersunk | 3 | her leaf: down through the leaf and the base plate into 2.5 pilots, 9 deep, in the oak servo cap's ramp |
| M3 × 14 and M3 × 20 socket head + square M3 nut (DIN 562) | 1 + 1 | the base plate to the hanger: up from under the plate into square nuts in the hanger's two windows, 0.2 N·m at most (not on hand: socket heads and square nuts) |
| M2 × 8 | 2 | fan servo's tabs into the oak block (1.6 pilots, 6 deep) |
| M2 × 16 | 2 | swing servo: down through the base plate and its tabs into the oak cap's recess floors (1.6 pilots, 9.5 deep) |
| M2 horn screws (with the servos) | 2 | pinions onto the splines |

M3 lengths assume the countersunk M3s on hand come in these lengths. Check before cutting the block and cap.

## Assembly (each wing)

Diagrams, one per step, from the CAD: `docs/assembly/` (`assembly_diagrams.py`; all of them in
`docs/assembly/assembly_diagrams.pdf`). The rack stack alone, with each layer's thickness: `docs/rack-stack-layers.png`.

The head is stacked on its two column bolts, standing up from the block. The cam plates' guide slots are closed, so
each plate has to come down over the columns, with its blade in between.

1. **Blades:** drill each follower's T2 pilot 2.0 by hand, square to the blade, and deburr with no more than a 0.1
   chamfer. Use **12.9 alloy-steel M2 × 5 cap screws, not
   A2 stainless**: a stalled fan servo on a blocked blade can put 60–570 N on one follower, and an M2 bends at about
   150 N in 8.8 and 236 N in 12.9.
   - **The head:** file it to **Ø3.0–3.4 and 1.6 tall**: hold the screw by a nut jammed on its thread and spin it in a
     drill against a file. Check that it drops through a cut slot: it leads through her 3.5 slot when the blade drops
     onto its cam plate in step 4.
   - **Fit it dry:** grease the sleeve's bore and outside, slide it onto the screw, and push the screw up through the
     hole from the blade's underside with a 0.1 shim (paper) between the sleeve and the blade, until the stack is
     snug. Set the end play this way, not by the tip's position: the M2 × 5's length tolerance could clamp the sleeve.
   - **Glue (2026-12-14, Kai: epoxy, no Loctite):** dry fit, take it out, smear epoxy thinly on the screw's top 1.5 (the part inside
     the blade) and a touch in the hole, refit with the paper shim, wipe the top face. Nuts on top don't fit: on the leading
     and middle blades a nut hits the follower of the blade above (`docs/assembly/lego/follower_nut_clash.png`).
   - **Then glue it:** wick a drop of Loctite 638 in from the visible face, keep it off the sleeve, let it cure, and
     pull the shim. File the tip flush if it stands proud. Check that the sleeve spins and slides freely.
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
   - an **assembly shim** on the leading blade, its slot round the pivot post, pointing away from the follower and
     turned about 30° off the blade so it clears the middle blade's follower, which hangs into the same gap (straight
     along the blade it overlaps it; checked 2026-12-14, `docs/assembly/04a_head_stack.png`);
   - the 3.9 spacer, and the **cassette spacer** (its two inserts pressed in beforehand) on cam plate 0's tab, its
     holes over plate 0's two 3.0 holes;
   - cam plate 1, which rests on the shim at its working height and on the cassette spacer at its tab;
   - a washer, a tube, the middle blade (follower into cam plate 1's slot), a washer;
   - the **rack** (metal, or the printed stand-in) on cam plate 1's tab, teeth toward the fan servo, either face down
     (the metal one's notches open toward the back);
   - the second shim on the middle blade, the 3.9 spacer, cam plate 2, a washer, a tube, the lower blade, a washer;
   - the 1.0 top spacer, and the **clamp** on cam plate 2's tab: countersinks up, and its wide side (the holes are 3.0
     from one long edge, 6.25 from the other) outboard, square over the cassette spacer. The other way round it hits the
     rear post's spacer and stops the cam plates sliding.

   The shims are there because at 2.0 each cam plate sits 2.5 over the blade below it. The spacer and the rack plate
   hold each plate's tab end, but its centroid is about 11 mm inboard (x −12), so without the shims the pivot end
   drops the 2.5 onto the blade below and the followers can't reach their slots.
5. **Bolts** (put the 16T of step 6 on first: the rack is set against it): two M3 × 20 (ground to 19) down through the clamp, rack plate and plate 1 into the spacer's inserts; their
   shanks run on into cam plate 0's 3.0 holes.
   Set the rack against the 16T with a strip of printer paper between them: push the rack toward the pinion,
   tighten (0.1–0.2 N·m), pull the paper out ("Rack"). Pull both shims out sideways.
6. **Pinion:** her 16T pinion onto the fan servo's spline, meshed with the rack: fan
   folded, servo at its folded end. Horn screw in.
7. **Cap:** epoxy the two nuts into its pockets the day before. Cap on, M3 × 30s tightened from the block's back (printed PETG tubes: snug only; tighten until the stack stops rattling, swing each blade, and back off if any stiffens). Run the fan servo through its
   travel.
8. **Base:** swing servo into the oak cap, its tabs in the cap's recesses. The base plate on top, two M2 × 16 down
   through it and the tabs into the recess floors.
9. **Leaf, then the 24T, then the turntable** (the sector covers two of the leaf's three screws at every angle, and
   the third is under the 24T):
   - the leaf onto the plate: three M3 × 20 countersunk down through both into the cap's ramp;
   - then the 24T pinion on the swing servo's spline, the servo at its folded end;
   - then the turntable: the sleeve through the leaf, the washer under it, and the M3 × 16 up from below through the
     cap's and the plate's Ø8.5 holes, through the hub, into the insert in the arm's top face (pressed in step 2).
     Mesh the sector with the wing folded. With the printed PETG sleeve, tighten it only snug: turn the wing through its
     swing, and back off if it stiffens.
10. **On the crown:**
    - When the crown's front goes together, each mount's web goes over its straight arm's tab, in the saddle's
      recess, under the eye back plate's ear. The ear bolts clamp it: the inner M3 × 12, then the outer M3 × 16
      through the hub cover.
    - Slide the two **square** M3 nuts into the hanger's windows, flats to the walls: nut A from the back face until
      it stands about 1 mm proud of it (y 106.65), nut B from the front until it stands about 1 mm proud of that face
      (y 112.65).
    - Offer the wing's base plate up under the hanger's foot, its tongue in the plate's pocket. Put the two socket
      heads in from below, **M3 × 14 (A, the back) first**, then M3 × 20 (B). Loctite 243.
    - **Tighten to 0.2 N·m at most** (about 330 N a bolt): the nuts bear on two lines of the window fillets, and more
      would coin them. That assumes 6061-T6 plate; on soft plate, finger tight only.
    - Nothing is drilled into the hub covers.
11. **Leads:** both leave their servo at the shaft end (README "Servo lead exits (2026-12-14)"). The fan servo rides on
    the turntable: fold its lead UP (to the front) at the tip of its rubber boot, tape it flat up the block's −y face
    and outboard off the servo end, and leave a loop to the crown for the full 180°; never down toward the back (the
    base plate's edge passes 2 under it with the wing out). The swing servo's lead: fold it down at the boot, tape it
    under the cap back to the hanger, then up the hanger's outer face.

## Checks (`check.json`; `wings_check.py all`)

**The T2 rack (2026-12-11, late afternoon), `wings_check.py mech`:** 0 clashes over 207 pairs (the rack's back is now
2.4 clear of the rear spacer, so that pair dropped out); both gears truly in mesh at every pose; the rack–16T 0.144–0.148
in 3D and 0.144 at every height in 2D over 51 poses; the stack bolts 0.15 off the notch walls. The printed stand-in,
checked the same way in 2D only (26 poses, three heights): 0.196, in mesh everywhere. The other sections of
`check.json` predate the rack change, which only made the rack smaller. Neither rack's mesh is proven on the machine.

**With every wing part 8 out (adopted 2026-12-11), `wings_check.py all`.** After the move, the green stone's cradle
passed the block's +y (servo-tab) end closest, so that end was trimmed (`TAB_END_MARGIN`): 0.3 of oak beyond the tab
there instead of 1.0, for the block and the cap (the tab screw's pilot keeps 1.7 of wall). There is also a 1.2 × 45°
chamfer on the block's back edge (`TAB_END_CHAMFER`), and no boss flare on that side. Nothing that shows from the front
changes.
- mech 0 clashes over 217 pairs; both gears truly in mesh; the rack 0.144.
- joint: both square nuts on both fillets and unable to turn; the tongue seated; the heads through their slots.
- crown (the current scene): the block passes the green stone's cradle at **2.62** at t 0.10, the closest any swinging
  part comes (4.11 before the move, 1.90 after it, before the tab-end trim below). The cradle's LED cover is 4.46 and
  the stone 5.25. The web touches the ear, the arm's
  tab and the saddle by design. The hub cover is 0.363 over the rail block (`pad_seat` 0.333, both sides). The
  headband is 3.96 from the web.
- left: the cap comes within 4.45 of the yellow stone's LED cover (5.60 before the move, 3.75 after it before the trim). The pair is 5.02 together, 7.16 with
  the right spread first; the order rule stands (left ahead 0.03, left first 0.20: still forbidden).
- view: folded, each eye 27.5 / 30.9% blocked; across the eye 51 / 52%. Spread, the blades cover 22.1% of the eye
  opening (28.1%).

Numbers below are from before the move, as of Kai's wing list (2026-12-10) where they changed, marked **(list)**; the
rest are from the polish (2026-12-10), with the 2026-12-09 figures in brackets.

- **(list) The new base, against itself and everything that swings:** no clash; 201 pairs (191). The base plate
  bears on the hanger's foot (0, flat over 10 × 18.3) and the oak servo cap meets the plate's underside (0); the servo's
  tabs are pinched 0.05 in the cap's recesses (by design, `press_fits`). The hanger bolts' heads are 0.64 from the oak
  cap's end; the bolts are 0.19 from the T-slot's walls; the hanger is 2.55 from the swing servo. Folded, the head passes the base: the block 3.66 from the 24T
  pinion (3.29), 4.66 from the base plate (4.78 from the printed frame), 6.80 from the leaf (4.19); the oak cap is
  6.95 from the hanger. Both gears truly in mesh at every pose; the sector–24T at 0.161, the rack–16T 0.127–0.130.
- **(list) Against the crown** (the stale scene, as below): the rail block 0.369 under the hub cover (`pad_seat`
  0.333 B-rep, no overlap, both sides); the hanger 2.57 / 2.80 / 3.84 from the (stale) saddle, back plate and straight
  arm and 3.96 from the headband assembly; the base plate 7.9 from the head model (the printed base 11.15); the left
  wing's plate 4.73 from its own block folded. The left wing's pair and orders are unchanged.
- **(list) View:** folded, each base blocks 52.7% of its eye's forward window (45.3% with the printed fin); across the
  eye 67.2% right, 64.0% left; spread 70.4% and 66.8%, both wings spread 82.1% and 78.6% ("Open").
- **(list) Fusion:** the master with these wings: `check` 0 interfering pairs among 284 solids, `meshcheck` 0; saved
  as version 22.
- **(list) Nothing threaded:** the stack bolts' shanks fill cam plate 0's 3.0 holes (0 clearance, the drive); the
  inserts' holes clear the bolts.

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
- **Fold overshoot: keep within 3° of the folded end** (`check.json` → `overshoot`, against the crown as it is now). With
  the wing 8 out (2026-12-11), the cap no longer reaches the headband's rim arm. The block nearing the 24T pinion sets
  the limit, with the green stone's cradle beside it.

  | past folded | 0° | 2° | 3° | 4° | 5° | 6° | 7° | 8° | 10° |
  |---|---|---|---|---|---|---|---|---|---|
  | swinging parts to the crown | 3.63 | 3.94 | 4.06 | 4.22 | 4.36 | 4.50 | 4.67 | 4.81 | 4.64 |
  | block to the 24T | 3.66 | 3.06 | 2.79 | 2.53 | 2.13 | 1.76 | 1.46 | 1.16 | 0.67 |

  Before the move, the right wing's cap met the rim arm about 7° past (3.57 at 3°, 0.14 at 7°). The 3° bench rule
  stays as a margin. Trim each wing's folded number on the bench until it stops at nominal or short of it; `config.h`
  says so.
- **Gears:** both mesh without overlap at every pose, and both are truly in mesh: turned off phase at every step,
  each pinion hits a tooth both ways (±3° for the 24T over the whole swing). The turntable runs at 0.161.
  - **The rack**, B-rep in 3D on the 10-slab model: 0.126–0.130 at the 9 mech poses. The slabs keep the least
    set-back over each 0.5, so the model has up to 0.017 more metal than the real cut.
  - **In 2D sections** at 51 poses, s −0.25 to 12.25 (`mech.rack_2d`), between the rack plate and the 16T (before T4: the tapered-ball rack and a drafted 16T):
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
- **The left rack:** both racks are straight prisms, so the exported left part (the right's mirror) is the right part
  turned over. Make two of the same.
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

- **Every wing part further out: ADOPTED at 8 mm** (Kai, 2026-12-10: "Yes, test it"; "Don't do it based on my eyes.
  Try and do it more generally"; 2026-12-11: "Adopt 8 mm"). `DESIGN_OUT` = 8 in `wings.py`, and the checks and STEPs
  are the 8 mm design. The tables below were made before adopting, with 0 as the design of the day.
  - **How it moves:** `WINGS_OUT` (environment; it defaults to `DESIGN_OUT`) moves every wing part that far outboard. The mount's web and
    rail block stay put (the ear holes), and the hanger jogs out below the rail block.
  - **Tools:** `whatif/view_range.py` scores the view over a range of faces: eye spacing 54/62/72, eyes 38/48/58
    below the band, ±3 front to back. Each part's mask is closed so its own gaps don't count as seen. The checks write
    `whatif/check_out<d>_trim0.json` and never touch `check.json`. Pictures: `docs/wing-view-out8.png` (the view) and
    `docs/wing-front-out8.png` (from the front).
  - **Folded (the rest pose).** Across the eye and spread hide the view by design.

    | wing out | each eye, typical | hidden from both, typical / worst face | straight ahead hidden from both, worst face | faces that see straight ahead with an eye / with both |
    |---|---|---|---|---|
    | 0 (now) | 51% | 6.9% / 59.9% | 100% | 56% / 0% |
    | 2.5 trim of the hanger's inner face only | 41–44% | 1.2% / 31.8% | 99.9% | 56% / 0% |
    | 4 | 36–38% | 0% / 16.9% | 90.6% | 85% / 11% |
    | 6 | 31–33% | 0% / 8.3% | 20.1% | 89% / 19% |
    | **8** | 26–29% | 0% / 8.0% | **0%** | **100%** / 37% |
    | 12 | 17–21% | 0% / 7.8% | 0% | 100% / 70% |

  - **What it costs:**

    | wing out | block to the green stone's cradle (swinging) | left cap to the yellow stone (cradle or LED cover) | blades over the eye opening, spread | pair together; order rule | 3° past folded | mount blank | sideways moment, folded |
    |---|---|---|---|---|---|---|---|
    | 0 | 4.11 | 5.60 | 28.1% | 4.88; unchanged | 3.57 (the headband's rim arm) | 18.8 × 50.2 × 10 | 49.9 N·mm |
    | 4 | 3.00 | 4.69 | 25.4% | 5.00; unchanged | 6.19 | 22.8 × 50.2 | 55.6 |
    | 8 | 1.90 | 3.75 | 22.1% | 5.02; unchanged | 4.06 (the green cradle; the rim arm is out of reach) | 26.8 × 50.2 | 61.2 |
    | 12 | **0.81** | 2.64 | 18.5% | 5.45; unchanged | 1.98 | 30.8 × 50.2 | 66.9 |

    Unchanged at every amount:
    - the mechanism (0 clashes, the gears in mesh, the joint seated);
    - the hub covers (0.37);
    - the base plates' blanks;
    - the web's forward-lean moment (63 N·mm across the eye), which sets its 2.0 section's stress. The sideways moment
      grows with the shift, but the web is about 8 times stiffer that way.
  - **Recommended and adopted (on the worst face): 8 mm.** It is the smallest amount that keeps straight ahead visible to at least
    one eye for every face in the range, and it frees the fold overshoot from the rim arm. It costs about 2 mm of the
    green stone cradle's clearance (1.90 left, the closest any part comes) and 6 points of spread cover. 12 brings the
    block within 0.8 of the green cradle. Edge trims don't fix wide-set eyes: the hanger and the base sit straight ahead
    of an eye 36 out.
- **The metal base and the view:** with the wing where it was first fitted, the metal base blocked about 53% of each
  eye's forward window folded (45% with the printed fin). The 8 mm move (above) brings it to 26–29%.
- **Each base sits in front of its own eye.** Each base takes about 45% of its eye's forward window (az ±35°,
  el −15…35°), folded or not: 45.3% right, 46.2% left. With both wings spread, 78% of the right eye's window and 76%
  of the left's is covered (`coverage.view_blocked`). That is her base layout: the only side of the turntable the swinging head
  leaves free is inboard, under the eye. Turning the swing servo to point forward doesn't help (46%), because the
  block still has to reach back to the fin. Fixing it means a different base layout, for example the leaf and swing
  servo under the folded position, with a new pinion position on the half gear.
- **Spread, the lower blade crosses in front of the right eye.** At 100 mm the lower blade is longer than hers.
- **Coverage fell to 28%** with the shorter blades (Kai asked for about 100).
- **The fans' signals go on `J18` pins 9 and 10** (2026-12-14, above), not the hand-soldered wires. The firmware's movement rule is done.
- The turntable teeth leave 7.5° and 15°. If you want more swing, the half gear needs more teeth.
- **The rack's bit:** T2, the 30° V-bit, with the rack cut on its side (2026-12-11, after T4 snapped twice; "Rack"). The T2 rack is not yet cut, so the method is unproven on the machine.
- **Kai's go-ahead (2026-12-10, evening):** "Can you finish off any of the building of the wings now, including
  like the racks? ... the gears can be cut."
  - **Print: done.** One plate, `hardware/print/wings_1209/Wings_precision_A1_PLA_bbs.gcode.3mf`, 2 h 58 m, 29.8 g.
  - **CAM: on hold** (Kai, 2026-12-10, later: "Please don't build the cam for the wings. They've already been
    done"). The blades and cam plates are cut. None was written here, and nothing went to the machining session.
    The old mount program is in `hardware/cnc/wing_mount/superseded/`; the brief in the shared notes is out of date.
- **The 2.0 side plates** may already have been cut from the 2026-12-09 22:45 program; they are obsolete now.
- **The engravings are depth maps only** (`docs/engraving-caps.png`): into the CAM once Kai approves them.
- **To buy (both wings), now:**
  - the hanger joints: two M3 × 14 and two M3 × 20 socket heads, and four **square M3 nuts (DIN 562, 5.5 × 1.8)**;
  - the followers: six M2 × 5 cap screws in 12.9 alloy steel (not A2), if the ones on hand are stainless;
  - the cassette spacers: four slim M3 heat-set inserts, if the kit's need more than a 4.0 hole;
  - the leaves: six M3 × 20 countersunk;
  - the followers: 300 mm of 3.0 × 0.45 brass tube (or print the PETG sleeves); the M2 × 5 cap screws are on hand.
  - Loctite 243 (the hanger and stack bolts) and Loctite 638 (the follower screws).
  - No M3 tap, no bearings, no dowels.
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
