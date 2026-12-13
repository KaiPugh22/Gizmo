# The eye: what goes in every hole (2026-12-11)

Kai, 2026-12-11: "one thing that I noticed when assembling the eye is some of the holes weren't the most thought out.
I mean, I didn't know ... I was just meant to be screwing the holes and it would self-tap into the wood. So actually
that might be the main issue, so maybe you're fine." And: "the eye assembly, I think all the bits for that are done,
and I just need to put it together tomorrow."

**How that was read.** No redesign. One page that says, for every fastener hole in the eye, what goes in it and how
it holds. Above all, which holes are plain pilots that the screw cuts its own thread into. Then an honest check of
whether any hole really is wrong. Nothing in the CAD, the programs or other docs was changed.

![hole maps](eye-assembly-screws.png)

The picture (`eye_assembly_screws_plot.py`) has a hole map of each flat part. Each hole carries its step number and
one of these marks:
- **orange dot: a pilot.** The screw cuts its own thread. No tap, no insert.
- **open blue ring: clearance.** The screw only passes through. A dashed ring means a countersink or counterbore.
- **purple hex: a nut pocket.** The nut can't turn in it.
- **green diamond: glue.** A pin glued in, no screw.
- **insert:** none anywhere in the oak eye. The oak cup takes its screws straight into pilots. (Only the old printed
  cup used heat-set inserts.)

## Short answer

Yes, that was the main issue. In the oak eye, **every screw that ends in wood or plastic goes into a plain pilot hole
and cuts its own thread**. That is what the Ø2.1, Ø2.5 and Ø1.6 holes are. Nothing is tapped, and there are no inserts
in the oak. The hole sizes are right for that.

The holes are not wrong. But six things need care tomorrow (details under "The audit"):
1. **Cup post H2: drill it 4.6 deep (to the drill's tip), not 5.0, and use an M2 x 5 there.** Only 1.0 of oak lies
   under a 5.0 pilot. Go 1 mm too deep and you come out on the back of the cup.
2. **Two cup pillars, at (23, 23) and (25, −32): stop at exactly 6.8.** Only 1.6 and 2.3 of oak lie under them.
3. **The fishing eye goes on before the board.** Its nuts sit under the board.
4. **The two upper back plate screws need button heads.** A cap head stands 0.3 to 0.8 too tall for the saddle's
   pockets.
5. **The ear bolts before the wing mounts exist:** the ear spans the 2 mm gap where the mount's web goes. Put a 2.0
   shim there and keep M3 x 12 and x 16. Never tighten an ear bolt over the empty gap: the ear bends into it.
6. **The pitch axle's length is not written down anywhere.** The geometry says M3 x 12 cap head. It is not on the
   to-buy list.

## How to drive a screw into an oak pilot (do this for every orange hole)

1. Drill the pilot from the T2 mark, square, to the depth in the table. Put a flag of tape on the drill at that depth.
   Blow the dust out.
2. Rub the screw's thread on wax or dry soap.
3. Drive it in once **by hand**, all the way. It is cutting the thread now, so it is stiff. Turn it back a little
   every turn or two if it binds.
4. Back it right out. Clear the dust from the hole and the thread.
5. Drive it home by hand. **Snug, not tight.** Stop when the head seats and the part is held. Oak strips if you keep
   going.
6. **Never use a power driver** on these.
7. **If a pilot strips** (the screw spins and won't pull up): take the screw out. Put a drop of thin CA glue in the
   hole, let it soak in and set, and drive the screw again. Or push in a wooden toothpick with wood glue, snap it off
   flush, let it dry, and drive the screw into it.

The same method works for the Ø2.5 pilots in the printed saddle and pitch seat (PLA). Drive slowly: fast driving melts
PLA.

## Drilling checklist (step 2, all the hand drilling in one go)

The T2 marks are 1.1 wide and 1.5 deep. Depth is measured from the surface the mark is in.

| part | holes | drill | depth | why it's there |
| --- | --- | --- | --- | --- |
| oak plate, split face | 2 at the top corners (62, ±32) | Ø2.1 | 5.5 | front's M2.5 x 20 |
| oak plate, split face | 2 at the shoulders (19.5, ±28.5) | Ø2.1 | 6.8 | front's M2.5 x 20 |
| oak plate, split face | 2 at the rim (−19.3, ±23) | Ø2.1 | 5.7 | front's M2.5 x 10 |
| oak plate, back (the flat seat under the ring) | 4 | Ø2.1 | 6.8 | back plate's M2.5 x 8 |
| oak cup, rim side, pillar tops | 4 | Ø2.5 | **6.8, no deeper** | plate-to-cup M3 x 20 |
| oak cup, board posts H1, H3 | 2 | Ø1.6 | 5.0 (H3: no deeper) | board M2 x 6 |
| oak cup, board post H2 (the middle one) | 1 | Ø1.6 | **4.6 to the tip** | board **M2 x 5** |
| aluminium links and horn sockets | 8 (two sets) | Ø2.2 | through | link: M2 x 4 clearance; socket: click pin, glued |

Also cut off the tabs first (6 on the plate, 5 on the cup) and sand flush. Deburr the aluminium.

Ø2.1 vs Ø2.0: every record says Ø2.1 for these pilots, but the to-buy list (BUILD-PLAN section 9) lists a 2.0 drill and
no 2.1. A **Ø2.0 is fine in oak** for M2.5 (2.0 to 2.1 is the usual range). It is just stiffer, so the wax matters more.

## The steps

Coordinates are the eye's own frame (x up the eye, y across, +y the wearer's right), as in `eye-back-split.md`. The
full mechanism order (cranks at rest, which servo first) is in `eye-back-split.md`, "Assembly", and `eye-links-alu.md`.
This page only covers the fasteners.

### Step 1. Drive parts on the bench (do this first: the glue has to cure)

| hole | size as cut | hand work first | what goes in | how it holds | care |
| --- | --- | --- | --- | --- | --- |
| each lid link, crank end (2 links) | T2 mark | drill Ø2.2 through, deburr | M2 x 4 cap screw | clearance in the link; it threads into the printed lid crank's Ø1.7 pilot (v63, `HANDOFF.md`) | the screw only reaches 1.75 into the 2.0 crank: snug, never tight, or it strips the PLA. The link must still swing freely |
| each horn socket (2) | T2 mark | drill Ø2.2 through | PETG click pin, Ø2.1 shank | glued (epoxy) | glue only the shank, not the slit click section |
| each socket's window, and the yaw crank's | Ø5.10 hub + 3.30 slot | cut the lid horns square at r 6.0, file the back stubs flush (yaw horn: keep its blade, file the stub) | the stock servo horn | epoxy | outer face 0.1 proud on the link side; the horn screw must stay reachable through the window |
| yaw crank, ball hole | Ø3.3, cut | deburr | the yaw rod's printed ball pin | snap fit, no screw | |
| **or, bolted yaw rod (2026-12-12):** yaw crank, ball hole | Ø3.3, cut | deburr; press the two M2 nuts into the new rod | the bolted rod's hollow ball pin, then an M2 washer and **M2 × 6** from behind into the rod's nut | screw and nut; the crank rides on the ball | done at step 5, plate back still open. Snug: washer touches the pin's tip, a quarter turn more. [`yaw-rod-bolted.md`](yaw-rod-bolted.md) |

Leave the horn screws (they come with the servos) until the horns are on the servos.

### Step 3. Fishing eye onto the oak cup

| hole | size as cut | hand work first | what goes in | how it holds | care |
| --- | --- | --- | --- | --- | --- |
| 2, through the land on the back, 42.5 apart, at (46, ±21.25) | Ø3.4 bored through | none | M3 countersunk (tapered) through the fishing eye's own countersinks | clearance in the oak | the elastic runs along x between the two |
| 2 hex pockets inside the cup, under the same holes | AF 5.9, 2.75 deep, 3.0 of oak under each | none | M3 nut (5.5 across flats, 2.4 thick) | nut in a pocket: it can't turn (pocket's inner radius 2.95 against the nut's corners 3.175) | **do this before the board**: the nuts sit under it |

**Screw length:** the eye's base thickness + 5.4 makes it end flush with the nut. It can be up to 1.3 longer before
its tip touches the board's underside (base + 6.75). The nut is 2.4 thick, so it only holds on all of it if the screw
reaches the nut's top. So: **M3 x 8 countersunk for an eye base 1.3 to 2.6** (full nut). From 2.6 to 3.3 the x 8 holds
on part of the nut (1.5 of it at 3.5, too little). Past 3.3 use **M3 x 10** (good to a 4.6 base). Never longer than
base + 6.7.

### Step 4. Board onto the cup's posts

| hole | size as cut | hand work first | what goes in | how it holds | care |
| --- | --- | --- | --- | --- | --- |
| 3 post tops (H1, H2, H3) | T2 mark | drill Ø1.6: H1 and H3 5.0, **H2 4.6** (depths to the drill's tip) | M2 x 6 cap screw in H1 and H3, **M2 x 5 in H2**, through BC-EYE's M2 holes | **pilot: the screw cuts its own thread. No tap, no insert.** | 4.4 of thread in H1 and H3 (6 − 1.6 board), 3.4 in H2. Snug only: the board must not bow |

### Step 5. Motors into the plate

No screws. The pitch, upper-lid and lower-lid servos sit in their oak pockets, the yaw servo over its window. They are
held in their pockets by the oak front once it goes on (they sit on the plate's 2.5 oak floor; the cup is behind
that floor and doesn't touch them). No record has screws for them (v63 had none either).
Bring the wires up through the side channels or the floor slots first.

### Step 6. Oak plate onto the oak cup

| hole | size as cut | hand work first | what goes in | how it holds | care |
| --- | --- | --- | --- | --- | --- |
| 4 through the plate, at (23, 23), (56, 35), (25, −32), (57, −28) | Ø3.4 through (T20), with a counterbore r 3.8 x 0.35 and a 90° countersink | none | M3 x 20 countersunk (ISO 10642) | clearance in the plate | the head sits about 0.3 under the face |
| 4 pillar tops in the cup, under the same spots | T2 mark | drill Ø2.5 to **6.8, no deeper** | the same M3 x 20 | **pilot: the screw cuts its own thread. No tap, no insert.** | 5.3 of thread in the pillar. At (23, 23) only 1.6 of oak is under the pilot, at (25, −32) 2.3: a deeper hole comes out the back |

With the motors in, check the hex key reaches each head. The nearest pocket wall is 4.4 to 5.5 from each M3's centre
and the head is 3.4 in radius, so a motor in its pocket should not cover one. That was measured on the mesh, not tried.

### Step 7. Core, pitch seat and pitch axle, oak front

**The pitch seat (printed PLA)** drops into its slot across the plate's ring. No screw holds the seat: the front closes
over it.

**Use the `Gimbal_master` print** (`print/eye_fix`): its left stub keeps the Ø3.2 bore the pitch axle runs in. The v3
gimbal from `eye_fix` has a solid left stub (`SOLID_STUB = True`) and takes no axle.

| hole | size as cut | hand work first | what goes in | how it holds | care |
| --- | --- | --- | --- | --- | --- |
| pitch axle, through the seat into the gimbal's left stub | seat: Ø2.6 for 3.7 (x −32.3 to −28.6), head seat Ø6.1 x 1.4; stub: Ø3.2 bore to x −19.8 | none (clear any teardrop stringing) | **M3 x 12 cap screw (length not recorded: see the audit)** | **pilot in PLA: the screw cuts its own thread** in the seat; it runs loose in the stub, which turns on its shank | 3.7 of thread in PLA: drive slowly, snug. The stub must still turn freely |
| oak front, 6 holes | Ø3.2 through, Ø5.2 counterbores | none | M2.5 cap screws: **x 20** at the top corners (62, ±32) and shoulders (19.5, ±28.5); **x 10** at the rim (−19.3, ±23) | clearance in the front | the rim pair's counterbores are 1.1 from the ring's outer face, on short grain: **snug only**, or it splits |
| oak plate, 6 pilots under those holes | T2 mark | drill Ø2.1: 5.5 (top corners), 6.8 (shoulders), 5.7 (rim) | the same screws | **pilot: the screw cuts its own thread. No tap, no insert.** | thread in the plate: 4.0 (top corners), 6.2 (shoulders), 4.2 (rim) |

### Step 8. 2.0 aluminium back plate

| hole | size as cut | hand work first | what goes in | how it holds | care |
| --- | --- | --- | --- | --- | --- |
| 4 in the plate's ring, at (−24.82, ±17.38) and (−12.81, ±27.46) | Ø3.4 (T1) | deburr | **M2.5 x 8 button head (ISO 7380) on an M2.5 washer (ISO 7089, 5.0 OD)** | clearance in the aluminium; the washer bridges the Ø3.4 | the two **upper** heads, at (−12.81, ±27.46), sit in the saddle's pockets (Ø5.5 x 2.2): only a button head plus washer (1.9) fits. Put this plate on before the saddle |
| 4 pilots in the oak plate's flat seat | T2 mark | drill Ø2.1 x 6.8 | the same screws | **pilot: the screw cuts its own thread. No tap, no insert.** | 5.45 of thread |

### Step 9. On the crown: the ears to the saddle

Order (master README): saddle on the band; diagonal arms onto the facets; straight arms into their recesses; each wing
mount's web over the straight arm's tab; the eye with its back plate, inner ear bolts; hub covers, outer ear bolts.

| hole | size as cut | hand work first | what goes in | how it holds | care |
| --- | --- | --- | --- | --- | --- |
| 1 per ear, inner (|y| 36.5): 2 in all | Ø3.4 in the ear, the web and the arm's tab | none | **M3 x 12 socket head** | clearance through ear (1.78 at the hole), web 2.0 and tab 2.0; **pilot in the PLA saddle (Ø2.5, 8.0 deep below the tab)** | 6.2 of thread. Its head hides under the hub cover's blind pocket |
| 1 per ear, outer (|y| 43.5): 2 in all | Ø3.4, plus the hub cover's Ø6.5 x 3.2 counterbore | none | **M3 x 16 socket head** | the same, through the hub cover (3.8) too | 6.4 of thread |
| 2 per diagonal arm, into the saddle's 45° facets | Ø3.4 in the arm, Ø2.5 x 9 pilot in the saddle | none | M3 x 8 socket head | **pilot in PLA** | 6.0 of thread with the 2 mm arm |
| saddle to band, 2 | countersunk in the saddle | none | M3 x 8 countersunk | into the nuts in the band's nut rail | flush with the skin |

**Until the wing mounts exist** (the web is part of the new 10 mm mount, not cut yet): put a 2.0 shim in the web's
place at each ear: a 2 mm nylon spacer, the old 2.0 side plate, or four 0.5 M3 washers stacked on each bolt (8 a side,
16 in all). Keep **M3 x 12** inner and **M3 x 16** outer: 6.2 and 6.4 of thread. **Never tighten an ear bolt with
nothing in the web's place:** the ear bends into the 2 mm gap. See the audit, item 5.

## The linkage, first part (2026-12-11)

Kai, 2026-12-11: "tell me just like the first part of the linkages ... with like diagrams". Drawn from the design meshes
in [`eye-linkage-steps.png`](eye-linkage-steps.png) (`eye_linkage_steps_plot.py`). Nothing was tried on the parts.

1. **Gimbal and eyeball.** The right gimbal (the master's print) has a Ø3.2 hole through its plain stub and is 70.4 end
   to end. The v3 plate's is 72.4 (v3's longer pitch end) and the v3-fix one has a solid stub. Glue the eyeball on before
   the lids: at rest the lids' leading edges are about 34 apart at the front, narrower than the eyeball.
2. **Links onto the lids, on the bench.** Short link to the upper lid's crank, long to the lower's, M2 x 4 from the
   outside face. Done after the lids are on, the lower lid's crank (x 34.3–36.1) sits on the line of the upper link's
   screw (x 25–31, at y 0, z 9), so no driver reaches it.
3. **Lids onto the gimbal**, lower first. Measured on the v3 lids: the lower lid's clips open toward +y (gap 310–10°
   round the x axis, from +y toward +z), so it goes on moving +y; the upper lid's clips open toward −y (155–230°) and
   ride over the lower lid's.
4. **Servos.** Centred at 90 (each horn was fitted at 90). The yaw rod goes into the crank first: its crank-end ball
   pin points −z (into the crank from the front), its lever-end pin points +y. Once the core is in, the gimbal's boss
   covers the crank end but the lever end is open from behind through the plate's eye hole (no plate, cup or saddle
   behind x 0..10 until the saddle goes on).
5. **Bolted yaw rod (2026-12-12), instead of the snap pins:** the crank end is screwed at step 5 from behind (M2 × 6,
   before the plate goes on the cup); the lever end from the +y side through the eye hole after the core is in (M2 × 8,
   before the back plate). Details: [`yaw-rod-bolted.md`](yaw-rod-bolted.md), "Assembly".

## The audit

**Rules used:**
- pilot size: M3 in oak about 2.5, M2.5 about 2.0 to 2.1, M2 about 1.6;
- the pilot is deeper than the screw reaches, and the screw reaches at least 1.5 diameters;
- edge distance: I read "two diameters of wood to an edge" as centre to the nearest open face at least 2 x the screw
  size (6 for M3, 5 for M2.5, 4 for M2);
- the head fits its seat; a nut can be reached and can't spin; a driver can reach it once the neighbours are on.

**How it was measured:** the wood round each oak pilot was measured on the design meshes
(`eye_back_split/eye_back_wood.stl` and `eye_back_cup.stl`) by `eye_assembly_screws_plot.py --audit`: sections at six
heights over the screw's thread, and a vertical line down the hole for the oak past its end. Hole sizes and depths are
from `eye_back_split.json`, the CAM's own notes (`cnc/eye_back/stock_*`), `front-milling.md` and the master README.
The oak as cut was not measured.

| hole | pilot / screw | screw reaches / pilot depth | centre to nearest face | oak past the pilot's end | verdict |
| --- | --- | --- | --- | --- | --- |
| plate, front top corners (62, ±32) | 2.1 / M2.5 | 4.0 / 5.5 | 2.91, **2.60** | 9.5 | thread 1.6 diameters: enough to hold a cover. Edge under the 5.0 rule |
| plate, front shoulders (19.5, ±28.5) | 2.1 / M2.5 | 6.2 / 6.8 | 2.67, 2.72 | 8.2 | good; edge under the rule |
| plate, front rim (−19.3, ±23) | 2.1 / M2.5 | 4.2 / 5.7 | 2.94, 2.98 | 7.1 | good; edge under the rule |
| plate back, back plate (4) | 2.1 / M2.5 | 5.45 / 6.8 | 3.21 to 3.26 | 6.0 | good; edge under the rule |
| cup pillars (4) | 2.5 / M3 | 5.3 / 6.8 | 3.75 | **1.6** at (23, 23), **2.3** at (25, −32), 8.0 and 8.4 | holds; **drill no deeper than 6.8** |
| cup post H1 | 1.6 / M2 | 4.4 / 5.0 | 2.99 | 4.9 | good |
| cup post H2 | 1.6 / M2 | 4.4 / 5.0 | 3.00 | **0.98** | **drill 4.6 to the tip, M2 x 5** (3.4 / 4.1 full bore): 1.0 of oak is too little margin for a hand drill |
| cup post H3 | 1.6 / M2 | 4.4 / 5.0 | 2.99 | 1.83 | holds; drill no deeper than 5.0 |

**What fails, and the fix (no new part):**
1. **Cup post H2.** A 5.0 pilot leaves 0.98 of oak to the cup's back face, which shows. **Fix:** drill it 4.6 to the
   drill's tip (1.4 of oak left under it) and use an **M2 x 5** (3.4 of thread). A Ø1.6 drill's 118° point is 0.48
   long, so a 4.6 hole is full width only to about 4.1. The M2 x 6 would reach 4.4 and wedge in the cone, and could
   feel tight before the board is clamped. If you only have x 6: drive it and stop the moment the board is held.
   (Every other pilot is full width past the screw's tip, except the front shoulders, where the M2.5 x 20 reaches 0.03
   into the point: nothing.)
2. **Cup pillars at (23, 23) and (25, −32).** 1.6 and 2.3 of oak past a 6.8 pilot. Not wrong, but no room for a deep
   hand drill. **Fix:** tape flag at 6.8.
3. **Edge distance.** Every oak pilot is under the two-diameter rule: 2.6 to 3.0 from centre to the nearest face for
   the M2.5s (rule 5.0), 3.75 for the M3s (rule 6.0), 3.0 for the M2s (rule 4.0). The nearest face is the wall of a
   pocket, channel or pillar inside the part, not an outer edge. The design held a looser rule on purpose: 1.5 of oak
   round every pilot (`eye-back-split.md`). The measured wood past the hole wall is 1.55 to 2.5. At that size there
   was no room for more. **Fix:** this is why the method above says wax, by hand, snug. The thinnest is the plate's
   top-corner pilot at (62, −32), 1.55 past the hole wall.
4. **Saddle head pockets against cap heads** (also in BUILD-PLAN section 8). The two upper back plate screws sit in
   pockets Ø5.5 x 2.2. A button head on its washer is 1.9 tall: fits. A cap head (2.5) on a washer is 3.0, so the saddle
   stands 0.8 off the plate and the ear bolts lose their seat. Without a washer, 2.5: still 0.3 off. **Fix:** buy four
   M2.5 x 8 button heads and washers (already on the to-buy list). Or use cap screws for the two lower ones (nothing is
   behind them) and deepen the two upper pockets 1.0 by hand with a Ø5.5 or Ø6 drill, carefully, in the PLA.
5. **Ear bolts before the wing mounts exist.** The saddle's pilots end 8.0 below the arm's tab. The ear is 1.71 to
   1.78 thick at the holes (measured on `eye_backplate_alu.stl`). The web's recess leaves a 2.0 gap between the ear and
   the tab (`fusion_master.py`: side plate recess zm − 1 to zm + 2, tab recess to zm − 3, pilot to zm − 11). Held flat
   over that gap, M3 x 12 and x 16 still give 6.2 and 6.4 of thread and don't bottom out. But tightening pulls the ear
   down into the gap and bends it, and if it collapses the full 2.0 the bolts reach 8.2 and 8.4 and bottom out.
   Shorter bolts don't help: held flat, an M3 x 10 has only 4.2 of thread. **Fix:** a 2.0 shim in the web's place at
   each ear (2 mm nylon spacer, the old 2.0 side plate, or four 0.5 M3 washers stacked on each bolt, 8 a side), with
   the normal M3 x 12 and x 16. Never tighten an ear bolt with nothing in the web's place.
6. **Pitch axle length: not recorded.** No record names it. v63's study (§69) gives the threaded seat x −32.5 to
   −28.3 and the stub's Ø3.2 bore to x −19.8. The pitch seat mesh has the thread x −32.3 to −28.6 and the head seat to
   −33.7. From under the head to the end of the stub's bore is 12.5. **So M3 x 12 cap head:** its tip stops 0.5 short of
   the bore's end and its shank carries the whole stub. M3 x 10 also holds (3.7 of thread either way) but carries less
   of the stub. It is not on the to-buy list. A cap head (3.0) stands 1.6 out of its 1.4 seat at the brow tip, where
   the front's pocket is open. Nothing records whether that is in the way.
7. **Fishing eye screw: not a fixed length.** It depends on the eye's base, which isn't recorded. Base + 5.4 ends flush
   with the nut's top, and base + 6.75 touches the board. M3 x 8 countersunk: full nut for a base 1.3 to 2.6, part of
   the nut to 3.3; past that, M3 x 10 (to 4.6). Measured on the cup mesh: land −28.57, nut pocket floor −25.57,
   pocket top −22.77, board −21.82.
8. **Lid link screws.** M2 x 4 reaches 1.75 into a 2.0 printed crank. That is short (0.9 diameters), but it is v63's
   own joint, which held. Snug only.

**What passes:** every head seat (the front's Ø5.2 counterbores take the M2.5 cap head, Ø4.5, 0.35 a side; the plate's
countersinks take an ISO 10642 M3 head about 0.3 under; the hub cover's Ø6.5 x 3.2 takes an M3 socket head), every nut
(pocket can't turn, reached from inside the cup before the board), and every driver path in the order above. The front
bears flat on the plate round all six of its screws (measured: both at z 0 within 2 to 3 mm of each hole), so tightening
them doesn't pull the front into a gap.

**Where the records disagree:**
- `cnc/eye_back/README.md` says the cup's small holes are spotted with T9 "until its CAM is rebuilt". The program that
  was run (`stock_110.8x88`) spots them with T2 and bores the fishing eye's holes through with T9. This page follows the
  program that ran.
- Pilot drill: Ø2.1 in every record, but BUILD-PLAN section 9 lists a 2.0 drill and no 2.1 (see the checklist).
- `print/eye_back/README.md` says the back plate takes M2.5 x 8 **countersunk**. That was the 3 mm printed plate. The
  2.0 aluminium plate has no countersinks and takes **button heads on washers** (`eye-back-split.md`, "The back plate
  goes to 2 mm").
- `eye-back-split.md`'s assembly list says "press the inserts in": that is for the printed cup only.

## Fasteners: what the eye needs, and what's on hand

On hand (Kai): heat-set inserts M2 to M6; 35 M3 countersunk (lengths not recorded); M2 and M2.5 cap screws (lengths
not recorded). To buy: BUILD-PLAN section 9.

| fastener | length | how many | where | on hand? |
| --- | --- | --- | --- | --- |
| M2.5 cap screw (ISO 4762) | 20 | 4 | front: top corners and shoulders | type yes; check you have 20s |
| M2.5 cap screw | 10 | 2 | front: rim | type yes; check you have 10s |
| M2.5 button head (ISO 7380) | 8 | 4 | back plate | **no**: on the to-buy list. Lower two can be cap screws |
| M2.5 washer (ISO 7089, 5.0 OD) | | 4 | back plate | not listed: on the to-buy list |
| M3 countersunk (ISO 10642) | 20 | 4 | plate to cup | probably, among the 35; check the length |
| M3 countersunk | base + 5.4 (M3 x 8 for a 1.3 to 2.6 base, x 10 past 3.3) | 2 | fishing eye | probably, among the 35 |
| M3 nut | | 2 | fishing eye | **no**: to buy (BUILD-PLAN lists 10 M3 nuts) |
| M2 cap screw | 6 | 2 | board, H1 and H3 | type yes; check you have 6s (to buy: BUILD-PLAN 12 x 6) |
| M2 cap screw | 5 | 1 | board, H2 | to buy: one more than BUILD-PLAN's 8 x 5 (those 8 are the followers) |
| M2 cap screw | 4 | 2 | lid links | type yes; check you have 4s. **Not on the to-buy list** |
| M2 cap screw | 6 and 8 | 1 + 1 | bolted yaw rod only: crank end x 6, lever end x 8 | type yes; check lengths. [`yaw-rod-bolted.md`](yaw-rod-bolted.md) |
| M2 nut (4.0 AF) and M2 washer (4.5 or 5.0 OD) | | 2 + 2 | bolted yaw rod only | check; not on the to-buy list |
| M3 cap screw | 12 (or 10) | 1 | pitch axle | **not on any list**: add one |
| M3 socket head | 12 | 2 | inner ear bolts | to buy (BUILD-PLAN: 2 x 12) |
| M3 socket head | 16 | 2 | outer ear bolts | to buy (BUILD-PLAN: 4 x 16, two of them for the turntables) |
| 2.0 shim per ear | | 2 (or 16 M3 washers, 0.5 thick) | ear bolts, until the wing mounts exist | nylon spacers on hand; BUILD-PLAN lists 12 DIN 433 washers, so at least 4 short if you go with washers |
| M3 socket head | 8 | 4 | diagonal arms to saddle | to buy (BUILD-PLAN: 4 x 8) |
| M3 countersunk | 8 | 2 | saddle to band | probably, among the 35 |
| heat-set inserts | | 0 | none in the oak eye | not needed |
| two-part epoxy | | | three horns, two click pins | to buy |
| wax or dry soap; thin CA glue; toothpicks and wood glue | | | every pilot; rescue | |
| drills | Ø1.6, Ø2.1 (or 2.0), Ø2.2, Ø2.5 | | checklist | to buy if missing |

## Not done

- No part was measured or tried. Every number is from the design meshes and the records. The oak as cut may differ by a
  tenth or two.
- The cup's back face after the stopped V-bit pass: not looked at here (BUILD-PLAN section 3 says to inspect it).
- Whether the motors leave every plate-to-cup head reachable: measured on the mesh (pockets 4.4 or more away), not tried.
- The pitch axle head's clearance at the brow tip, and the fishing eye's base thickness: not recorded.
- The saddle's diagonal-arm pilot depth (9) is from `fusion_master.py`; the printed saddle wasn't measured.

## Rebuild the picture

```bash
cd hardware/cad/master/docs
~/.local/share/crown-gaze-venv/bin/python -I eye_assembly_screws_plot.py --audit
```

It reads the split's meshes and json and the drive parts' flat STEPs (through the crown-cad python, for build123d), and
writes only `eye-assembly-screws.png`.

## Review fixes (2026-12-11)

An independent review (`review-eye-screws-2026-12-11.md`) was checked point by point. All seven points were real and
are fixed above. The first version is kept in `superseded/`.
- Step 9's no-shim option (M3 x 10 and x 14) was wrong: held flat it gives only 4.2 of thread. Now: always a 2.0 shim.
- Step 9 counts: one inner and one outer bolt per ear, 2 + 2 in all.
- Washer shim: four 0.5 washers per bolt.
- Fishing eye: M3 x 8 holds the full nut only up to a 2.6 base; board limit is base + 6.75.
- H2: the drill's point is 0.48 long, so H2 takes an M2 x 5.
- Step 7 names the gimbal to use (`Gimbal_master`, bored stub).
- Wording: the motors are held by the front; the upper back plate pair is named; M2 x 4 added; picture caption shortened.
