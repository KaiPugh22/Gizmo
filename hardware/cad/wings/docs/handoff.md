# Wings: where we left off (2026-12-14, the servo lead slots)

Start here, then `../README.md` (the full write-up). This page as it was on 2026-12-09 evening is
`../superseded/polish_2026-12-10/docs/handoff.md`; the 14:45 one is `../superseded/handoff_before_2mm_review.md`.

## Latest (2026-12-14): the servo lead slots were at the wrong end

Kai, at the bench with the right wing: "all the places where the cables come out of the plates are on the different
side to where the servos seem to be saying that they go on the CAD." An MG90S's lead leaves at the **shaft end**. Both
slots were at the far end, on both wings, in every made part. README "Servo lead exits (2026-12-14)" has the whole
story; before is `superseded/servo_leads_2026-12-14/`.
- **CAD:** `SERVO_LEAD_END = 'shaft'`. Block: 5.0 wide, from the back up to z −10.5, out through the −y end (the face
  toward the base plate). Servo cap: 5.0 wide, from the bottom up to z −23.3, out through the +y end (the crown's
  front). Both old slots are filled.
- **Review fix (2026-12-14, later):** the check stubs were a 2 collar and 2 of straight lead, short of the real 7 boot,
  so they missed that at the out pose the base plate's edge sits 2 under the fan lead's exit, 3.45 past the block's
  −y face. The stubs now follow the lead as fitted (`SERVO_LEAD['relief']` 7 × 4 × 4, `LEAD_HOOK`,
  `spread_lead_stub`, `swing_lead_stub`): the fan lead is folded UP at the boot's tip and taped up the −y face, then
  outboard; never down to the back. The swing lead folds down and runs under the cap. `'far'` now rebuilds the old
  slots exactly (the bench pages draw the parts as made). The slots themselves did not change, so no part was
  re-exported. Before: `superseded/servo_leads_2026-12-14/before_review_fix/`.
- **Checks (`wings_check.py all`, 2026-12-14, on mains):** mech 216 pairs, **0 clashes**, gears in mesh at every pose;
  out 16 poses, **0 clashes**, both wings: the fan lead keeps **0.65** to the base frame at the out pose (the least of
  anything there), and still 0.65 up to 7° past out (`over`); 8° past out the block meets the 25T as before. The fan
  lead keeps 5.5 to the base frame over the swing (folded to in), 2.2 to the M2s, 6.9 to the sector. The swing lead
  keeps 23.8 or more to anything that moves; the leads keep 26.7 (swing) and 36.3 (fan) to the head model. crown,
  left, view: unchanged by the leads.
- **Files:** `block`, `cap_servo` (STEP and STL, both wings), the six `wing*_on_crown_*.step`, `wings.json`
  (`servo_leads`), `engraving/cap_servo*` and `cap_back*` (re-run with the new keep-outs), `docs/engraving-caps.png`.
- **Bench fix:** `docs/assembly/lego_leads/` (made by `lego_leads.py`), one page per part (oak block, oak cap, PLA block; each wing) plus "which way round". Sizes are from edges a ruler sits on: block 6.1 from the −x end face to the near kerf, 5 wide, 8.7 in from the −y side, stop 8.5 short of the front face; cap 6.8 from the −x end, 5 wide, 8.2 deep from the bottom, 10.6 in from the +y end. Step 2 shows the lead's way out (block: up, with a crossed-out 'down').
- **Out of date, not regenerated:** `../../cnc/wing_oak` `nc/blocks` (back: the slot moves to the −y end, and star 1 has to be re-placed)
  and `nc/servo_caps` (bottom: the slot moves to the +y end, and the crescent moves off it); the printed block plates
  (`wing_block_print_1213`, `wing_pla_1213`); the Fusion master's wings stage. The README section lists exactly what
  each must change. `cnc/wing_oak`'s README still says nothing there was run, but both oak jobs ran (12-12, 12-13).
- **Firmware:** unchanged.

## Latest (2026-12-13): the swing pinion's hub, grown after one snapped

Kai: "the big gears that clip onto the servo, I just had one that snapped ... you can make the bit that surrounds the
servo bit a lot bigger". README "Swing pinion hub" has the whole story; before is `superseded/pinion_hub_2026-12-13/`.
- **The gear:** the swing pinion (`pinion24`, 25T) on the swing servo's spline. Its hub sits in the leaf's 12.4
  window. The fan's 16T is a solid 7 thick gear with 4.4 of wall round its socket, so it's unchanged.
- **The hub:** it was Ø6.4 over spline grooves to Ø5.0, so 0.7 of wall. It is now **Ø10.6** (`PINION_HUB`), down to
  0.5 over the servo's bump, with an **R 0.5 fillet** into the gear. Wall 2.8, section 5.0 ×, torsion 6.4 ×.
  Unchanged: the teeth, the socket and the horn screw hole.
- **Clearances,** both wings, from 7.8° past out to 7.8° past in: window wall 0.9, the leaf's top edge 0.57, servo bump
  0.50, base plate 1.52, the hub's nearest leaf screw 3.30 (the teeth stay 0.8, unchanged), sector 5.75.
- **Checks:** `wings_check.py all` (2026-12-13, about 23 min): mech **0 clashes over 207 pairs**, the gears truly in mesh at every pose (sector to 25T 0.023 to 0.075, as before; the rack 0.144), the spline press fit as before. The only row that moved is the base plate to the pinion, 3.56 to **1.52** (the hub's nearest approach). The crown, left, out, overshoot, joint, pad_seat, head_through_slot and view results are the same as before, timings aside. The gear's underside stays 0.40 over the leaf's top: that was there before, and the new material keeps its 0.5.
- **Files:** the STEPs and STLs for `pinion24` and `pinion24_L`, the six `wing*_on_crown_*.step` (a full rebuild's STLs
  differ only in the pinion), `wings.json`, and `docs/pinion-hub-2026-12-13.png`.
- **Print:** `../../print/pinion_hub_1213/Swing_pinions_hub_A1_PLA_bbs.gcode.3mf`: four pinions (each wing plus a
  spare), PLA, 100 %, 5 walls, gear face down, modelled rings (their own objects since the review, 0.147 off the
  teeth on layer 1, was 0.24). **1 h 7 m, 11.2 g.** On the card folder as
  `PINION_HUB`. The old thin-hub pinions are still on `PLATE_1212B`.
- **Fusion:** not touched. The master needs the new pinion (re-import the wing STEPs in its wings stage; saves need
  Kai's word).

## Latest (2026-12-11, late afternoon): the rack after T4

The planning session: T4 (the 0.8 corn cob) snapped twice in the aluminium rack's gaps. Kai: "Okay, it's broken off
again. I don't think this is going to work." README "Rack" has the whole story; the T4 design is in
`superseded/rack_t4_2026-12-11/`.
- **Printed stand-in for today:** `rack_print`, PLA. It is the old plate's 12 × 24 × 5 outline with flanks thinned 0.05
  and Ø3.4 slots, set against the 16T with paper. Mesh 0.196, in mesh over the whole travel. The plate is
  `hardware/print/rack_1211/Racks_stand_in_100pct_A1_PLA_bbs.gcode.3mf` (26 min, two racks, 100 % infill as Kai
  asked). A 1/16 inch bit can't cut her gaps; a 2 mm sheet rack would need a bought 1/32 inch end mill (README "Rack",
  "Other routes weighed").
- **Metal rack:** `rack_plate`, cut on its side, teeth up, with T2 (the 30° V-bit). T2's cone fits her 20° gap at every
  depth (`rack_v_margin`: 0.83 land, 2.25 deep, 0.53 clear), so the gaps are exactly hers and the 16T stays.
  - **Shape:** 10 deep (back x −25), from the 10 mm offcut 12.5 × 100. Two notches open at the back (3.3 × 2.9)
    instead of holes.
  - **How it's cut:** two setups, flip the whole bar.
  - **Mesh:** 0.144, the same as before.
  - **CAM:** none written.
- **Both racks are prisms:** the left is the same part turned over.

## Latest (2026-12-11, evening): the wing turns out, parallel to the eye

Kai: "make sure that the wings can spin the other way so they can face out from the head", then "parallel to eye",
then "Redesign for parallel". README "Spinning the other way" has the whole story; the files before it are
`superseded/parallel_2026-12-11/`.
- **New pose `BETA_OUT` (−7.5):** the wing out at the side, its fan in the eye's plane, and it spreads there. Folded
  (15) stays the rest pose; across the eye is exactly where it was.
- **What moved:** the turntable axis 9 out and 3 back (`TURNTABLE` (−33, −35)); the base turned 6° about it
  (`BASE_TURN`); the swing gears 25T on 23T (`SWING_GEAR`, same centres); the arm keeps 0.5 off the fan servo's boss.
  The mount is unchanged.
- **Parts that change shape:** both base plates (R 59.4 × 38.9, L 60.0 × 59.9), the printed `sector` and `pinion24`.
  **The sector and pinion24 on the card's SHORT_A and NIGHT_A are now the old ones.** The new ones, both wings, are
  `../../print/wings_parallel_1211/Wings_swing_gears_parallel_A1_PLA_bbs.gcode.3mf` (2 h 32 m, 31.7 g). That plate also
  has the **printed lower base layer** per wing, `base_lower_print` (`_L`): **the plan** (Kai: printed now, metal later if time and stock), in place of mid2 + bot2 under the
  3.0 top (README "Base plate stack"). New STEP/STL only, exported without a full rebuild; wings.json has its entry.
- **Checks:** `wings_check.py all` with the new `out` check: 0 clashes; out, the closest is 3.20 (right block to the
  green cradle) and 4.45 (left cap to the yellow LED cover). Past out, the block keeps 0.57 to the pinion at 8°, and
  the servo reaches 7.8°. Across the eye unchanged; the view a little better.
- **Firmware:** every swing number changed: out {7, 173}, folded {28, 152}, in {173, 7}; fan unchanged
  (`servo-angles.md`). Not edited here.
- **Fusion:** not touched here. The master needs the new STEPs (base plates, sector, pinion24, and every base part's
  placement, which moved with the axis).
- **Front cap engraving:** Kai picked fan B (README "Front cap engraving: options").
- **Base plates as thin-stock stacks** (Kai: no more 10 mm, the one plate goes to the mounts): per side a 3.0 top and
  two 2.0 layers, glued and screwed, `base_plate_{top3,mid2,bot2}` (README "Base plate stack", `docs/base-plate-stack.png`).

## Latest (2026-12-11, overnight): Kai's overnight list

His words and the reading of each line: `../../master/docs/kai-dictated-2026-12-11.md`; this folder's six lines are in README
"Kai's overnight list". The files as they were before: `superseded/overnight_2026-12-11/`.
- **More on the Z1:** the leaf (`leaf_alu`, 6061 3.6) and the cassette clamp (6061 3.0) are cut parts now; their
  printed versions are the same shape and stay as drop-ins. The sector, pinions, cassette spacer, column spacers,
  sleeves and shim stay printed (README gives the reasons). **No printed part changed** (md5 against the backup).
- **Smoother hanger-to-plate:** the outer face rounds its jog (R 8, R 3) and flares into the plate (R 12, ends 0.8
  thick); the inner knee is R 5; the plate's inboard end is flush with the hanger's inner face. The mount blank is now
  **31.5 × 51.5 × 10**. The joint is unchanged.
- **Front caps in 5 mm 6061** (`cap`; the oak one is `cap_oak`): square nuts set in underside pockets, a 2.0
  lightening pocket, two setups. 15 g.
- **Followers:** printed PETG sleeve on the M2 × 5 is the design; how to help it reach full spread, and the servo
  angle it stops at, in README line 4 and `servo-angles.md`.
- **Nylon spacers:** only the pivot column's 1.0 top spacer can be one; the others run in the 6.4 slots.
- **Engraving:** depth maps refreshed (`engraving-caps.png`); the front cap's engraving is now the fan from the pivot (Kai picked B from five options, README "Front cap engraving: options"), an optional aluminium pass.
- **For the firmware and the CAM:** `servo-angles.md` and `cam-brief-2026-12-11.md`. No CAM written here; Fusion is
  driven by the planning session tonight (not touched here).

## Latest (2026-12-11): 8 mm out ADOPTED (Kai: "Adopt 8 mm")

- `DESIGN_OUT` = 8 in `wings.py`: every wing part sits 8 outboard of where it was first fitted. The mount's web and rail
  block stay on the ear holes, and the hanger jogs out below them. The STEPs, STLs, `wings.json` and `check.json` are
  the 8 mm design; before it is `superseded/before_out8_2026-12-11/`.
- **Tab-end trim** (after the move): the block's and cap's +y end has 0.3 of oak beyond the servo tab (it was 1.0),
  a 1.2 chamfer on the block's back edge, and no boss flare there. The green cradle goes 1.90 → 2.62, and the left
  cap to the yellow stone 3.75 → 4.45.
- **Checks:** mech 0 clashes; the joint seated; the green cradle at 2.62 (the closest pair); the left cap to the yellow
  LED cover 4.45; the pair 5.02 together, order rule unchanged; `pad_seat` 0.333; folded view 27.5 / 30.9% per eye;
  spread cover 22.1%; the overshoot limit is now the block-to-24T gap (1.76 at 6°), and the rim arm is out of reach.
- **Mount blank:** 26.8 × 50.2 × 10 (it was 18.8 wide). The base plates are unchanged; the print plates are unchanged
  (no printed part moved relative to its own frame).
- **Fusion:** re-imported, saved as master v23 on 2026-12-11 (Kai: "Save the master").

## 2026-12-10, after midnight: the outboard what-if (adopted at 8 mm on 2026-12-11)

Kai: "Yes, test it"; then "Don't do it based on my eyes. Try and do it more generally." `WINGS_OUT` (environment,
default 0) moves every wing part outboard, with the hanger jogging out below the fixed rail block. It is scored over
eye spacings 54–72, eyes 38–58 below the band and ±3 front to back. The full table is in README "Open"; the pictures
are `docs/wing-view-out8.png` and `docs/wing-front-out8.png`; the data is in `whatif/`.
- **8 mm** is the smallest amount that keeps straight ahead visible to at least one eye for every face. It costs the
  green stone's cradle 4.11 → 1.90, the left cap to the yellow stone 5.60 → 3.75, spread cover 28 → 22%, and a
  mount blank 26.8 × 50.2 (18.8). Unchanged: the mechanism, the joint, the pair rule, the web's forward moment.
- **12 mm:** the block comes within 0.81 of the green cradle. **4 / 6 mm:** straight ahead still hidden from both eyes
  for wide faces (91% / 20% of the patch). **A 2.5 mm trim of the hanger alone:** no help for wide faces.
- **Nothing is adopted,** the master is untouched, and `check.json` is the design at 0.

## Latest (2026-12-10, late night): the joint recheck (no CAM)

Three reviewers re-checked the redrawn joint (`hardware/audit_2026-12-10/joint_recheck.json`). Fixed in `wings.py`:
- **The seat.** The tongue is the seat: 0.90 into a 0.90 pocket, bearing on its floor, with the rest of the foot 0.05
  clear (`FOOT_STANDOFF`). Its two pads straddle the bolts, so the joint can't cock; the 0.9-in-1.0 version cocked
  0.6°.
- **The pocket.** Its inner end runs out through the plate's edge. Its outer end runs 2.9 past the tongue, to clear
  the arc T1 leaves at the tongue's corner, and on the right plate breaks into a corner of the servo window. Its
  width is a CAM parameter (the measured mount + 0.10).
- **The nut windows.** They are 7.0 × 4.0, with every inside corner the R 1.65 fillet T1 leaves (no reliefs) and the
  neck 3.6. They take **square M3 nuts (DIN 562, 5.5 × 1.8)**, seated on the two floor fillets (0.16 up, contact at
  25°, `square_nut_seat`); a nut can't turn (diagonal 7.78). The walls are now 4.1–4.3.
- **`joint` check:** it models the cutter's fillets and the real nut (chamfer included). It reports the nut on both
  fillets, unable to turn, and the tongue touching its pocket with no overlap.
- **Assembly step 10:** 0.2 N·m at most (about 330 N a bolt), on 6061-T6 only; where each nut stands along y; M3 × 14
  first.
- **Follower:** 12.9 alloy-steel M2 × 5; the end play set with a 0.1 shim; the 638 wicked in from the face; the head
  Ø3.0–3.4 ("drops through a cut slot"); no more than a 0.1 chamfer on the 2.0 hole. A reviewer also suggests the
  firmware cut the fan servo's PWM shortly after each move, so a blocked blade doesn't hold stall torque on one
  follower; that's not done (Kai's call).
- **The web stays 2.0** (README "Base frame", strength): the eye back plate's ear and the saddle reach 0.5 below the
  clamp's edge, so a 3.0 step couldn't reach the section that yields.
- **Words:** the MATERIALS strings (T2 spot and hand drill for the 2.2 holes, before the window; peck plunges); the
  rack's T4 flute as a hard gate; face 0.1 heavy, then skim; the "1–2 kN" and "6.9 or more" lines.
- **Checks:** `mech` 0 clashes over 217 pairs; `joint`: both nuts on both fillets, unable to turn, the tongue
  touching with no overlap; heads through their slots; `pad_seat` 0.333; crown, the left wing and overshoot as before;
  view folded 52.7%. Fusion: `check` 0 of 284, `meshcheck` 0, unsaved. The section picture is
  `docs/joint-seat-2026-12-10.png`.
- **Pending with Kai:** moving each wing about 8 mm further out (`hardware/BUILD-PLAN.md` §4). The joint is
  parametric (`HANGER_*`, `TSLOT`, `FOOT_*`), so it moves with the mount.

## Latest (2026-12-10, night): the audit's fixes (no CAM; Kai's view question pending)

An independent audit (13 reviewers; `/private/tmp/claude-501/s/983004606397/scratchpad/mount_review.txt`) found
defects. Fixed in `wings.py`:
- **The joint.** The bolts are 6.0 apart (106.65 / 112.65): the heads overlapped by 1.0 at 4.5 apart. The windows are
  5.8 × 4.4 with diagonal reliefs (superseded by the recheck, above: T1 couldn't reach those reliefs). The
  T-slot is 1.6 further out (x 38.1), keeping 1.6 of wall to the inner face, and the knee is modelled R 1.65.
- **Register.** A 0.9 tongue under the foot sits in a 1.0 pocket in the base plate (y and yaw located).
- **Follower head** filed to Ø3.3, so it passes the 3.5 slot at assembly.
- **Oak servo cap** 19.5 tall (floor 1.2, 0.2 under the servo), its end wall 2.7, so the moved bolt heads clear it by
  0.5.
- **Servo-cap engraving** with T2, 0.35 deep.
- **Checks added** (`wings_check.py`): `joint` (the bolts and nuts as separate solids, the nut seat, anti-rotation),
  `head_through_slot`, `overshoot`. The crown scene is now current (`tools/scene.py --current` →
  `docs/.scene_current.npz`: v20 saddle, 2.0 back plate, cut arms, formed under-eye arms, the headband without its
  flat arms).
- **Fold limit:** 3° past folded (the cap meets the rim arm at about 7°), written into the README and the `config.h`
  comment; the firmware's behaviour is unchanged.
- **Docs:** stale README lines fixed; assembly steps 8–9 rewritten (base, then the leaf, the 24T, the turntable last);
  Loctite 243 added to the buy list.
- **Checks after the fixes:** `mech` 0 clashes over 219 pairs; `joint`: each nut seated and unable to turn (as then modelled),
  the bolts and nuts at least 0.2 apart; `head_through_slot` passes for all three; `pad_seat` 0.333 both sides; crown
  (current scene): the green cradle 4.1, the headband 3.95; the left wing's pair and orders unchanged; view folded
  52.6 / 52.9%. Fusion: `check` 0 of 284, `meshcheck` 0, unsaved. The joint picture is `docs/joint-2026-12-10.png`.
- **Print plates:** unchanged (no printed part changed).
- **Open for Kai** (asked by the planning session): folded, the hanger and base block about 53% of each eye's forward
  view, including straight ahead.

## Latest (2026-12-10, late): the M2 follower (Kai's pick)

- **Why:** Kai has no 681ZZ bearings and no 1 × 5 dowels, and picked the M2 follower ("Can you prepare the M2 one,
  please?").
- **The follower:**
  - an M2 × 5 cap screw up from under the cam plate, its head ground to 1.6;
  - a 3.0 × 2.1 × 2.95 sleeve, brass tube 3.0 × 0.45, or printed PETG (`hardware/print/wings_1209/Wings_sleeves_A1_PETG_bbs.gcode.3mf`,
    8 sleeves, 12 min);
  - the shank glued into a 2.0 hole hand-drilled at the blade's T2 pilot.
- **The oak block** gets a groove along the leading blade's head path (`head_relief`).
- **Checks:** `mech` 0 clashes over 205 pairs; sleeves 0.25 in their slots; heads 0.1 under the plates at the lowest
  float, 0.3 over the blades below, 0.3 in the block's groove; slot ends unchanged (0.14–0.30).
- **Drive:** greased brass reaches 33.6° (μ 0.08–0.10 against the leading's 0.119); greased PETG 32.5–28.4°; dry
  about 22° (README "How it moves", Drive).
- **Wing CAM: on hold** (Kai: "Please don't build the cam for the wings"). None was written; the blades and cam plates
  are already cut. The brief in the shared notes is out of date.
- **Fusion:** re-imported, saved as master v23 on 2026-12-11 (Kai: "Save the master").

## Latest (2026-12-10, evening): Kai's go-ahead to build

Kai: "Can you finish off any of the building of the wings now, including like the racks? I've also got I've got my
more 0.8 corn mills now, so the gears can be cut."
- **Rack:** cut with T4 (the 0.8 corn cob, adaptive). It is modelled straight with R 0.4 roots, and the 16T is straight
  again. Mesh 0.144 everywhere, truly in mesh; `mech` 0 clashes (README "Rack").
- **Metal gears:** no; the pinions and the sector stay printed (README "Rack").
- **Print:** re-sliced as one plate, `hardware/print/wings_1209/Wings_precision_A1_PLA_bbs.gcode.3mf` (2 h 58 m, 29.8 g).
- **CAM:** not written. The brief is in the shared notes (`wing-cam-brief-2026-12-10.md`); this session's message to
  the machining session was blocked by its permission check, so it waits for Kai to forward it. The old mount
  program is moved to `hardware/cnc/wing_mount/superseded/`.
- **Follower hole** (Kai: "That doesn't really make sense for that to be a 1 mm hole"): `docs/follower-hole.png`.
- **Fusion:** re-imported, `check` 0 of 284, `meshcheck` 0, saved as master v23 on 2026-12-11 (Kai: "Save the master").

## State

- **Kai's wing list (2026-12-10, after the polish): built, not reviewed by him yet.** His six lines and how each was
  read are at the top of `../README.md` ("Kai's wing list"), with his words verbatim. In short:
  1. **No taps.** Nothing in the wing is threaded now. The sector's three blind holes are heat-set insert seats (as
     before). The mount's tapped lock and the dovetail are gone. Cam plate 0's two threads are gone: drill its T2
     marks 3.0; the stack bolts go into two M3 inserts in the cassette spacer and drive plate 0 with their shanks.
  2. **No change** to the printed spacers, or the aluminium rack and printed pinion.
  3. **Cam plate gap:** 5.0 (README "Kai's wing list", item 3).
  4. **Engraved caps:** depth maps only, `docs/engraving-caps.png` (`engraving_caps.py`, `engraving/cap_*`): a fan of
     rays on the front cap (a line feather until 2026-12-11), the hub covers' crescent and star on the servo cap, three stars on the back cap (the boss's
     floor). Not in the STEPs or CAM.
  5. **Servo housings follow the plates:** the head's boss is a hull from a bevelled floor out to the plate's edge
     (`boss_solid`); the base's oak servo cap has the base plate's outline, meets its underside, and ramps up to it
     inboard of the servo (`cap_servo_local`); the leaf screws go into that oak.
  6. **Metal base:** the fin is now the mount's own hanger (one 10 mm 6061 profile from the ear bolts to the base,
     `mount`, `HANGER_*`); the printed block is a 7.0 6061 base plate (`base_frame`), bolted to the hanger by two M3
     socket heads from below into nuts in a T-slot through the hanger. The left plate has a tongue 21 back to its
     hanger. The oak fin panel is retired.
- **Kai, 2026-12-10, mid-task: "Don't get started on Cam until I've looked at the CAD properly."** Lifted that
  evening by his go-ahead (above).
- **Built:** `wings.py` (STEPs, STLs, `wings.json`), `plates.py` (cam plate 0's 3.0 holes in the nest).
  Before: `../superseded/list_2026-12-10/` (scripts, docs, every STEP and STL; `retired/` has the fin panel's files).
- **The polish (Kai, 2026-12-10, earlier):** the turntable arm (head 10 nearer), the flush block, the 5.0 aluminium
  rack plate, the one-piece mount, the blended fin (now superseded by the hanger). README "Polish".
- **Unchanged from 2026-12-09:** plates 2.0 at a 7.0 pitch; the pivot column; the followers (since 2026-12-10, an M2 × 5 cap
  screw carrying a 3.0 sleeve, glued into a 2.0 hole); Ø6.15 spacers; the blades, cam plates, leaf, 24T pinion and the left wing's placement (mirror, 21
  forward). The cam plates and blades are final as cut.
- **Cut:** the right and left lower blades (2.0). The 2.0 side plates may have been cut from the 2026-12-09 program:
  obsolete. The mount program in `hardware/cnc/wing_mount/` (2026-12-10) cuts the pre-hanger mount with the tapped lock:
  **obsolete, don't run it.**
- **Fusion:** the master holds these wings (`stage('wings', 0..3)`, `check` 0 of 284, `meshcheck` 0), **saved as
  version 22** (Kai: "Save the master").
- **Nothing is committed or printed.**

## Checks (2026-12-10, after Kai's list; `check.json`, `wings_check.py all`)

- **mech:** 201 pairs, **0 clashes** (the only overlaps are press fits: splines, pins, M2 and M3 screws into pilots,
  the servo tabs pinched 0.05 in the oak cap). Both gears truly in mesh at every pose; sector–24T 0.161, rack–16T
  0.127–0.130; rack in 2D 0.142 / 0.145 / 0.135 (far, middle, near). Drive μ 0.119 / 0.238 (unchanged).
- **The new base:** plate on the hanger's foot 0 (flat), cap on the plate 0, bolts 0.186 from the T-slot walls, bolt
  heads 0.637 from the oak cap, hanger 2.55 from the swing servo. Folded, the block passes the 24T 3.66 (3.29), the
  base plate 4.66 (4.78 to the printed frame), the leaf 6.80 (4.19).
- **crown** (stale scene, as before): hub cover 0.369 over the rail block (`pad_seat` B-rep 0.333, no overlap, both
  sides); web 1.20 from the diagonal arm, 2.05 from the oak eye back; hanger 2.57 / 2.80 / 3.84 from the (stale) saddle,
  back plate and straight arm, 3.96 from the headband assembly; block 4.10 to the green stone's cradle at t 0.18
  (4.11); folded cap 6.81 to the under-eye arm; head model 7.9 for the base plate (11.15 for the old base).
- **left:** its plate 4.73 from its block folded; rail block 0.385 under its cover; cap 5.68 to the yellow cradle.
  Pair 5.0 / 5.008 / 12.8; orders unchanged (together 4.88; left ahead or first still forbidden, 0.06 / 0.09).
- **view:** folded each base blocks 52.7% of its eye's forward window (45.3% with the printed fin); across the eye
  67.2% / 64.0%, spread 70.4% / 66.8%; both wings spread 82.1% / 78.6%. Eye opening covered 28.1% (same).
- **Fusion:** master `check` 0 pairs among 284 solids, `meshcheck` 0; saved as version 22.

## Firmware (2026-12-09)

`software/firmware/bc_eye`. It compiles and isn't flashed; the README's "How it moves" → "Firmware" has the details.
- **Channels:** four wing servos. The swings are LED3 (left, `J22.1`) and LED4 (right, `J22.2`). The fans are
  **LED10** (right) and **LED11** (left), hand-wired from U22 pins 17 and 18, because rev1 doesn't bring them out.
- **Moves:** `actuators_wings(stage)` with four stages:
  - opening: swing in, right first; then the fans spread;
  - closing: the fans fold; then swing out, left first.

  The reveal, boot homing and the console (`wings in|spread|fold|out`) use it.
- **Angles** (`config.h`, BENCH): swing 11/169, fan 47/133, the left mirrored about 90. If a servo turns the wrong
  way on the bench, swap its two numbers. **Limit (2026-12-10, after the audit):** the swing's
  folded end must stay within 3° of nominal: the cap meets the headband's rim arm about 7° past, and the block nears
  the 24T beyond that (README "Checks"). `config.h`'s comment says so; the firmware's behaviour is unchanged.
- **Build:** the restructure's pre-script paths are fixed. The build now stops at a real guard: `config.yaml` changed
  after `dsp_params.h` was generated. Regenerating it is EEG tuning, so it's Kai's call.

## Waiting for Kai's look at the CAD (then hand on)

- **Metal CAM** (the machining session, "Wing metal parts: Z1 machining helper", `local_678768b7-…`, `hardware/cnc/`):
  - **The mount and hanger** (`step/mount.step`, `step/left/mount_L.step`, front face up): the step down to the 2.0
    web, the ear's two Ø3.4, then the outline, which now includes the hanger and its T-slot (T1 throughout, freeing
    cut last). `hardware/cnc/wing_mount/` cuts the old mount (with the tapped lock): marked on hold.
  - **The base plate** (`step/base_frame.step`, `step/left/base_frame_L.step`, top up, underside at z 0): face the 10
    stock to 6.95, then everything through from the top (T1), and the two M2 counterbores.
  - **The rack plate**: unchanged, still needs Kai's measured bit (`TAPER`).
  - The blades and cam plates don't change. Cam plate 0: drill the two T2 marks 3.0 by hand, no tap.
- **Oak CAM** (`hardware/cnc/wing_oak/`): `blocks` (the blended boss is a 3D surface now), `caps` (unchanged shape),
  `servo_caps` (new outline, tab recesses, the ramp as a 3D pass, the Ø8.5 hole, leaf pilots); `fins` is retired. The
  three engravings (`engraving/cap_*.json`) once Kai approves the depth maps.
- **Print** (`hardware/print/wings_1209/`, nothing printed yet): re-slice. No printed base frame any more, so the
  frames plate shrinks to nothing printable from the base; the precision plate keeps the drafted 16T pinions, the
  sectors, the cassette spacers (now with insert holes) and clamps, the four shims, the leaves and the spacers.
- **Headband:** `hardware/cad/headband/docs/next-pass/formed_arm.py` imports the wings to sweep the under-eye arm; re-run
  it.

## Open items (in the README's "Open" section)

- **The bit:** the rack and the 16T's draft assume a 0.5-tip, 2°-a-side tapered ball. Kai measures his (angle per
  side, tip radius, flute length, shank) and sets `TAPER`; `rack_plate` refuses a tip over R 0.38 or a set-back over
  0.27.
- **Each base sits in front of its own eye**, blocking about 45% of that eye's forward view (unchanged: the base
  didn't move). Fixing it needs a different base layout. Not started.
- **To buy (both wings):**
  - for the base joints: two M3 × 14 and two M3 × 20 socket heads, four M3 nuts; six M3 × 20 countersunk (the
    leaves, into the oak); four slim M3 heat-set inserts (the cassette spacers) if the kit's need more than a 4.0
    hole. No tap;
  - two M3 × 16 socket heads for the turntables (or countersunk ones on a washer), in place of the M3 × 12;
  - for the 2.0 eye back plate: four M2.5 × 8 button heads and four ISO 7089 M2.5 washers (5.0 OD);
  - for the followers: six M2 × 5 cap screws (on hand), 300 mm of 3.0 × 0.45 brass tube (or print the PETG
    sleeves), Loctite 638; no bearings or dowels;
  - 12 DIN 433 M3 washers, 4 × 0.45 brass
    tube, epoxy for the cap nuts;
  - the tapered ball itself, if the one on hand turns out too wide a taper or tip.

## Kai's decisions (keep them)

- **2026-12-10, the polish:** the list above, in his words. The head moved, not the base; the 9 mm "move back" with a
  cranked fin was not taken. The boss's y ends stay put (out to the tabs would cost the green stone 1.85).
- **2026-12-09, his list:**
  - machinable, with caps and a better housing;
  - M3 bolts instead of pins;
  - the cassette either CNC'd or much stronger;
  - much more wall behind the slots;
  - "3 holes" = spacers with a bolt all the way through, read as the blade pivot;
  - keep her essence;
  - blades about 100 mm.
- **In Fusion:** "that thin tube is not gonna hold the whole thing": a printed frame, clad in wood.
- **Both wings:** symmetric but slightly different placement, so the left is the mirror, 21 mm forward.
- **Engraving:** the feather veining, "bit thicker, bit deeper, bit more obvious". On 2.0 the CAM cuts 0.65 of the
  design depths (shaft 0.65 at the root, barbs about 0.42), 30° V-bit.
- **Plate:** "the plate's 2 mil thick". The stock is the strips and offcuts in `hardware/cnc/wing_blades/README.md`.
- **Thread mill:** he has an M3 thread mill, but its 4 mm shank doesn't fit the Z1's collet. His corn-cob bits only
  bore aluminium at very light passes.
- **2026-12-10, his wing list:** no taps (nothing threaded); the base "machined out of metal" and mounted strongly;
  the servo housings follow the plates; the caps and the back cap engraved; spacers and rack unchanged. CAM only after
  he has looked at the CAD.

## Rebuild

```bash
cd /Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings
~/.local/share/crown-cad/bin/python -I wings.py
~/.local/share/crown-cad/bin/python -I plates.py
~/.local/share/crown-cad/bin/python -I engraving.py
~/.local/share/crown-cad/bin/python -I engraving_caps.py      # the caps' depth maps, about 1 min
~/.local/share/crown-cad/bin/python -I wings_check.py all     # about 15 min
~/.local/share/crown-cad/bin/python -I wings_render.py
```

The scene cache `docs/.scene.npz` is stale (Dec 9 11:51): it has the old saddle, 4 mm arms, a 3.0 eye back plate and
an old θ 74 hook arm. Before rebuilding it, make `wings_check.master_trees` use `headband/arm_infraorbital_{R,L}_formed`
and strip the flat as-printed arms out of `assembly_v4`, or `scene.build()` loads both arms and reports false contacts.
**2026-12-12: the under-eye arms are retired** (`../../headband/docs/under-eye-arms.md`, "Retired, 2026-12-12"), so that
step is moot: `tools/scene.py` no longer loads them when their files are gone, `assembly_v4` has no such arms, and the
band's front plate and its covers are shorter again (θ 40.1–70.5). Every clearance quoted against the under-eye arm no
longer applies; the band and covers only lost material, so no clearance to them got smaller. The checks were not re-run.

Then the master, one stage per Fusion call (`../../master/docs/handoff.md`, "Rebuild"): `stage('wings', 0)`, `1`,
`2`, `3`, then `check`, then `meshcheck`.

## Backups

- `superseded/list_2026-12-10/`: every script, the README, this page, `check.json`, `wings.json`, every `step/` and
  `stl/` output as they were after the polish and before Kai's wing list; `retired/` holds the fin panel's files.
- `superseded/polish_2026-12-10/`: `wings.py`, `wings_check.py`, `wings_render.py`, the README, this page, `check.json`,
  `wings.json`, the renders and every `step/` and `stl/` output as they were before the polish (the carriage, side
  plate and rail block files are only there now).
- `superseded/wings_v3_3mm_plates.py` is the 3.0 design, and `superseded/*_before_2mm_review.md` are the docs before
  the second review.
- `superseded/v2_printed_frame/` holds v2's scripts, outputs and pictures, plus the old scene cache.
- `superseded/v1_hinge_across/` holds v1.
