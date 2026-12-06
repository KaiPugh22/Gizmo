# Request to the eye session, from the crown master assembly

For the session *Third Eye: compact one-side servo layout*
(`~/Downloads/ThirdEye_v6_STL`), which owns `Eye Mechanism Small` and
`v7/src/third_eye_compact.py`.

**Where this stands, 2026-11-25 evening.**

- Parts 1 and 2 were sent at about 18:26, once Kai had unarchived that session.
  It picked the message up and stopped without replying. Nothing in its repo
  has changed since (last commit `305004b`, 11:25), and the message is no
  longer at the end of its transcript. Why is not known.
- Part 3 was written afterwards and **has not been sent**. It replaces part 2:
  Kai asked the master's session for the same two things again, in more
  detail, and they are now drawn.

So the whole of this file is still to be acted on. Paste it, or have the
master's session send it.

**Since part 3 was written (2026-11-26), not yet folded into it.** Kai has
decided the front plate is to be wood, and the master's copy has moved on in
three ways: two of the twelve pads are kept, at 120° and 240° from the block;
the brim's edge is square, not leaning in 30°; and the green moon's pocket is
19.35 × 32.25 after its outline was smoothed. `crest_layout.json` is current.
`step/eye_front_plate_proposal.step` is **not**: it is still the 2026-11-25
shape. Part 3 needs rewriting for wood before it is sent, because its thin
places (1.5 mm of floor, 0.95 mm beside two screws) were judged for metal.

Later the same day the master's copy became **two parts**: a printed front
frame with its block cut flat at native z 13.5, and a 6 mm wooden plate on it
(z 13.5 to 19.5) carrying the pockets and the four shell screws. The master's
README, "As it stands: a wooden plate on a printed frame", is the description
to work from; part 3 below is history until it is rewritten.

---

## 1. Four blind pilots in the back cover

Kai approved passing this on ("Pass the four cover pilots on to the eye
session?" — "Yes, send it").

**Why.** There is a Fusion document `Tarot Crown Master` (Imperial / Gizmo)
that links `Eye Mechanism Small` at v63 beside the headband. The eye is held by
a printed back plate that seats on the cover's rear face below the eye and is
screwed into the cover from behind. The cover has no holes there, so today the
eye has nothing to bolt to.

**What.** In the compact line's native frame (x up the module from eye to
motors, y across, z out of the face):

- Four blind pilots, Ø2.1, 7.0 deep, axis parallel to z, starting on the
  cover's rear face (the R400 forehead arc) and running toward the front.
- Centres (x, y): (−24.82, +17.38), (−24.82, −17.38), (−12.81, +27.46),
  (−12.81, −27.46). That is the r 30.3 circle about the eye's axis, at 35° and
  65° either side of −x.
- They take M2.5 × 8 countersunk screws through a 3 mm plate, so about 5 mm of
  thread: the same Ø2.1 self-tapped pilot the shell screws use.

**What was checked, and what was not.** By ray-casting
`c2/shell/back_cover.stl` (the export dated 2026-11-24 20:24) the cover is
solid for 12.9 mm from the rear face to the split plane on each of the four
centre lines. Centre lines only, not the wall round a Ø2.1 hole, and
`third_eye_compact.py` has changed since that export. Each pilot needs
checking in the current model: wall to the open window behind the eye, to any
cable lane or pocket, and to the outer face.

**If a pilot has to move.** Anywhere on r 29.3 to 30.9, within 65° of −x,
mirrored left and right, works for the plate. The plate's holes are one tuple,
`PLATE_SCREWS` in `hardware/cad/master/fusion_master.py`, so moving them costs
nothing on the master's side. Three would do instead of four if that suits the
cover better.

**Numbers the master reads off the eye.** If the thinner cover and hatch strap
loop rework has changed any of these, or will, the master needs the new value:

| | the master has |
|---|---|
| `back_r`, `back_cx`, `back_cz` | 400.0, −25.2, −412.89 (arc crests at z −12.89) |
| native x above which the cover's back falls away | −7.4, falling at 1 in 3 |
| radius of the open window behind the eye | 26.5 |
| outer disc radius | 33.7 |
| housing half-width at native x −20 to +4 | 27.6 rising to 34.1 |
| the front frame's flat face, native z | 17.0, flat from x 23.5 to 40.3 |

**Please leave alone** `Tarot Crown Master` and everything in the Gizmo repo.
The mount is re-seated from the master's side.

A cover that is already printed is not wasted: the pilots can be drilled by
hand, using the back plate as a jig.

---

## 2. What Kai said first, about the bolts and the star and moons

Kept for the record; part 3 is the same wish, later and fuller.

> "Another thing is I want less bolts along the circular bit of the eye.
> Realistically, I think I need like maximum. So you've got the 4 that connect
> the motor kind of slot together, and then I think need like 3 maybe. I don't
> know. I don't think you need many. Or maybe 4 symmetrical, or 2. I don't
> know. But either way, yeah, that needs way less."

> "Also, I want the sun and the moon, the star and the moon, to be set on the
> motor kind of bit of the eye, without anything much. But yeah, so that
> should just cover there, and that should be all good."

> "I don't need an LED behind the stars and the moon stuff, but everything
> else."

---

## 3. The front frame: pads off, a bigger plate, three pockets

Said by Kai to the master's session, about the master's model, on the evening
of 2026-11-25:

> "Can you expand the front plate where the sun and the star and moon are, and
> make pockets ready for them to sit in? You can rotate them if that makes a
> big difference. Expand it a bit, have the pockets, have it so it looks good.
> It can just be the top plate, the back of it can kind of stay the same.
> Remove some of the bolting holes from the eye, because yeah, the bolting, a
> lot of the bolting stuff looks like too much, like an unnecessary amount of
> bolting, I have to say. And apply materials and stuff."

The master cannot change a linked body, so it drew this on a **copy** of
`Front frame (6082)` taken from v63, and hides the linked one. That copy is a
picture and a set of numbers. The change itself is yours to make, in
`third_eye_compact.py`, with your checks. Everything below is a proposal; where
it and your own judgement of the part disagree, yours wins — say what you did
instead.

**To look at**

| | |
|---|---|
| `hardware/cad/master/step/eye_front_plate_proposal.step` | the changed frame, in your native frame |
| `hardware/cad/master/crest_layout.json` | the plate's outline, and each pocket and stone outline, in native x, y |
| `hardware/cad/master/tools/crest_layout.py` | what places them; its header says how to run it |
| `hardware/cad/master/crest-layout.png`, `eye-plate.png` | the layout over v63's frame, and the model |
| `hardware/cad/master/README.md`, "The eye's front plate" | the reasoning |

**What was done to the copy**

1. **All twelve M2 stone pads removed**, pilots and spot-faces, healed flush.
   In the master's layout the four tumbled stones are on aluminium arms off the
   crown mount and the star and moons are in pockets, so none of the twelve
   holds anything. The four shell screws are the only fasteners left on the
   face. Kai's first thought was two to four round the ring; none are needed
   for anything the master knows of. If some should stay — for the look, or to
   bolt through frame and cover into the master's back plate, which would also
   close the nose and make part 1's pilots unnecessary — that is open.
2. **The face made flat over the whole block.** v63 is flat at z 17.0 from
   x 23.5 to 40.3 and then rolls back on about R70 to z 11.5 at the top edge.
   The proposal fills that back up to z 17.0.
3. **A plate slightly bigger than the frame**, above x 23.5 only. Each side a
   45 mm arc through |y| 40.8 at x 43.5; the top a 160 mm arc through x 70.6;
   9 mm corners; a 10 mm flare where it leaves the neck. 81.5 wide against
   76.6, top 2.5 above the frame's. Where it overhangs it is 5 mm thick
   (z 12 to 17) and its edge leans in 30°. The back cover's outline is not
   touched.
4. **Three pockets**, by your `stones.py` rule: traced outline, closed, the
   star ×1.02, grown by `GAP` 0.6, and `DEPTH_F` 0.35 of the thickness deep.

   | | centre (x, y) | turned | pocket | deep | floor z |
   |---|---|---|---|---|---|
   | star | (42.45, 0) | 0° | 38.6 × 36.9 | 3.57 | 13.43 |
   | `moon_green` | (43.5, −24.0) | −2.5° | 19.2 × 32.2 | 2.68 | 14.32 |
   | `moon_white` | (43.5, +25.75) | +85° | 31.1 × 24.1 | 2.03 | 14.97 |

   "Turned" is anticlockwise as seen from the front, from the trace as it is
   in `traces.json`. Centres are of each outline's bounding box. Turned, never
   mirrored. Each moon cups the star; that is what lets both sit inside the
   four shell screws.
5. **The four counterbores re-cut from the new face**: the upper pair are now
   6 mm deep (floor still z 11.01), the lower pair unchanged.

**The thin places, for you to judge**

- **1.5 mm of floor under the star**, at (40.2, 0), over a cavity whose roof is
  at z 11.95. Under the moons the least is 3.2 and 5.7. A star pocket 3.0 deep
  would leave 2.0.
- **0.95 mm of metal between the white moon's pocket and each of its two
  counterbores**, 2 mm tall. It does not fit at 1.2.
- 1.5 mm between the star's pocket and each moon's; 3.0 from the white moon's
  pocket to the plate's edge; 4.1 from the star's to the eye's opening.
- A 1/8 in cutter leaves all three pockets big enough: the traced stones still
  clear by 0.71 (star), 0.50 (white) and 0.39 (green, at its horns).

**What the master has and has not checked.** The copy against every other body
in v63 and everything on the crown: no interference from the change. Not
checked: anything in your HANDOFF §6 — lumps beyond "one", assembly order,
lids, gaze, clearances, undercut columns — or how it prints. In aluminium it is
50.8 cm³, 137 g, against 51.9 cm³ and 140 g for v63's frame.

**Two things seen in passing, in v63 as saved**

- `Front frame (6082)` and `Gimbal ring (pitch) :: Fins (snap off)` overlap by
  0.53 mm³. It may well be meant.
- Every body in `Eye Mechanism Small` is Fusion's default "Steel - Satin". The
  master cannot give a linked body a look without writing into your document,
  so it shows the whole eye black and keeps copies of the frame and eyeball to
  colour. If the document carried appearances of its own — aluminium frame,
  dark cover, white eyeball — the master would simply show them.

---

## To send back

As a reply to the master's session (`local_3429841c-3597-453a-b5cb-1c04689b5acc`,
"EEG eye project planning"):

1. the as-built pilot centres and depth, or that the eye bolts through from
   the front instead, and where;
2. any number in part 1's table that changed;
3. what was done about part 3 — taken as drawn, changed, or not yet — and any
   pocket, pad or outline that differs from `crest_layout.json`;
4. whether the hatch loop rework is in the saved document;
5. the saved version number of `Eye Mechanism Small`.

The master then takes the new version of the link, drops its copies where the
real part now does the job, moves `PLATE_SCREWS` to match, and re-runs `check`
and `meshcheck`.

**Answers:** none yet.
