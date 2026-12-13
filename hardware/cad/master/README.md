# Tarot Crown — master assembly

One Fusion document, **`Tarot Crown Master`** (Imperial / Gizmo), with the whole
piece in one place: the headband, the third eye, the four stone arms, the
pendant and the ear caps.

**First pass, 2026-11-25.** Everything new in here is a proposal to be pushed
around, not a decision. [docs/handoff.md](docs/handoff.md) is the short list of
what is true, what is open and what bit; this file is why things are the shape
they are.

**Seventh pass, built 2026-11-29.** The state of the document is in
[docs/pass7/BUILT.md](docs/pass7/BUILT.md), with every number the stages
logged. **The fifth, sixth and seventh passes were saved at Kai's word on 2026-11-29. Fusion was in offline mode, so the save waits in Fusion's upload queue and shows as version 8 once Fusion is back online.
Everything after that save went in on top: the front's overhang running down
through the wood and the plate blended into the eye's ring (`frontplate`
`through` and `smooth`, below), hub covers A, the pocket, and the 2026-12-01
changes. The eye link stays at v63 and the pendant at v2. On 2026-12-01 the
headband link was moved to the re-imported headband document (it reads v8 until
Fusion uploads it as v9). **All of it was saved at Kai's word on 2026-12-01**, queued as version 9.

![front, as built on 2026-11-29](worn-front-pass7.png)
![the eye's front, one wooden piece](eye-front-one-piece.png)
![three-quarter](worn-three-quarter.png)
![side](worn-side.png)
![the hub, as built on 2026-11-29](hub-close-up-pass7.png)

The front view, the hub close-up and the two views of the eye's front were
taken on 2026-11-29. The three-quarter and side views were not retaken. They
show the sixth pass.

## What is in the document

| | | |
|---|---|---|
| `EEG Headband v1` | **linked**, the 2026-12-01 re-import (reads v8 until it uploads as v9) | the band, the `_petg_dry` spring arms with sewing holes, the shape A wooden covers |
| `Eye Mechanism Small` | **linked**, v63 | the third eye |
| `BC-EYE Pendant` | **linked**, v2 | the e-ink pendant, parked roughly on the chest |
| `head (reference)` | built here | the head model the band is drawn on. Not a part. |
| `eye_saddle` | built here | replaces `wood_keystone`: joins band to eye, and is the arm hub |
| `eye_backplate` | built here | screws to the eye's back cover; its ears bolt to the saddle |
| `eye_cover_pilots (PROPOSAL)` | built here | four red markers: the pilots the eye's cover has to gain for the back plate |
| `eye_cover_pilots front (PROPOSAL)` | built here | six more red markers: the pilots the cover needs under the front's six screws |
| `arm_straight_L/R`, `arm_diagonal_L/R` | built here | 4 mm aluminium sun rays, engraved on one face with the tarot suits (design A) |
| `hub_cover_L/R` | built here | a wooden cover each side of the eye, over the arms' roots and their screws, engraved with a crescent and a star |
| `stone_green/yellow/pink/gray` | built here | the stone's printed cup (the traced, tested seat), an LED cap and a wooden LED cover, with a reference LED and stone. The cup is the real seat. The LED cap and the wooden cover are still stand-ins |
| `eye_front (PROPOSAL)` | built here, **from a copy** | the eye's front as **one wooden piece**: the ring the eye pivots in, the block, and the plate over it with the three stone pockets, held on by six screws in new places. It is built in six steps. Sixteen reliefs, a wider opening and two pivot pockets are cut into it. The linked original is hidden. |
| `eye_pivot_block (PROPOSAL)` | built here | the printed block for the eye's pitch axle at the brow end, which the wooden front has a pocket for. It stands in for material the eye's cover would gain, so it is a proposal for the eye project |
| `star_and_moons` | built here | the star and both moons seated in those pockets. Their traced outlines, not lit. |
| `eye_shown (copies)` | built here, **copies** | the eyeball, its iris and pupil, so that they can be shown in their own colours. The linked originals are hidden. |
| `ear_cap_L/R` | STEP import | the ear electrode caps, parked roughly at the earlobes. Not needed since 2026-12-11 (no ear clip); still in the document |

The three linked documents are **external references**, not copies. When one of
them is saved as a new version the master shows it as out of date and takes it
on *Get Latest* — nothing here has to be rebuilt for a change that does not move
the interfaces. Nothing in this folder ever edits them.

Two things in the list are **copies of bodies in the eye**, and go stale when
the eye changes: after a *Get Latest*, re-run `frontplate` (all eight steps),
`crest` and `eyeshown`. Why they are copies is under *The eye's front: one wooden piece*
and *Looks and materials*.

Everything "built here" comes out of [`fusion_master.py`](fusion_master.py), in
stages, and each stage deletes and rebuilds only what it owns. Its parameter
block is the place to change a number.

**Passes five, six and seven are saved** (version 8, once Fusion's upload queue goes out). **Everything after them was saved on 2026-12-01** (version 9, queued behind it): the `through` and `smooth` steps, the hub covers A, the pocket, the 2026-12-01 changes and the headband link move. If they are ever lost, they rebuild from
`fusion_master.py`, one stage per call; the link is moved again with `getLatestVersion` on the headband reference alone. [docs/pass7/BUILT.md](docs/pass7/BUILT.md)
has the order.

## The frame

The band frame, exactly as `EEG Headband v1` is drawn, so the headband is
inserted at identity and nothing has to be moved to meet it:

- **x** across the head, + is the wearer's right (the `_R` parts)
- **y** forward, out of the forehead
- **z** up, 0 on the band's centreline — 48 mm above the canthus line

The document itself is y-up, like every other one in the project, so the view
cube's *Front* looks down on the top of the head. Use the **named views**
instead: `WORN front`, `WORN side`, `WORN three-quarter`, `WORN top`,
`WORN back of eye`, `EYE hub close-up`, `ALL with pendant`.

## Where the eye sits

**Eye centre 8 mm above the band's centreline, upright, standing about 43.6 mm
proud of the forehead at the eyeball's apex.** The seventh pass brought it 3.3 mm
back, and the pocket (2026-11-29, below) a further 2.35. It stood about 48 mm
proud before both. Three things decide that, and none of them is an electrode. The full working is in
[docs/eye-back.md](docs/eye-back.md) and [docs/eye-back-2.md](docs/eye-back-2.md).

**It has to go in front of the band, and at its eye end.** The module's back is
a wedge: 12.9 mm behind the split plane round the eye, falling away at 1 in 3 to
24–37 mm at the board hatch. The band cannot pass behind the hatch — that would
put the eyeball some 60 mm off the forehead — so the band crosses behind the
thin end, where the eye is, and the motors and the board stand above it where
the forehead is already leaning back. That is the arrangement the eye was
designed for ("mounted VERTICALLY on the forehead with the motors at the TOP").

**The stack at the midline is what sets the depth.** It lost 3.3 mm in the
seventh pass. Every layer is doing a job:

| from the skin outward, at band height | thickness | y, mm |
|---|---|---|
| forehead | | 99.0 |
| band | 4.0 | 103.0 |
| `pod_bias`'s pad | 3.0 | 106.0 |
| saddle roof | 2.0 | 108.0 |
| back plate | 3.0 | 111.0 (seventh pass; since 2026-12-09 the aluminium plate is 2.0 on a 1.0 saddle land, so the stack is unchanged: `docs/eye-back-split.md`) |
| eye cover, to the eye's centre | | 123.9 (123.89) (seventh pass) |
| eyeball apex | | 143.9 (143.86) (seventh pass) |

**Since 2026-11-29 the eye no longer sits on the roof: it sinks 2.35 mm round
it** (`EYE_SINK`, next section). The mount plane is at 105.65, the eye's centre
at 121.54 and the apex at about 141.5. The roof and everything under it are
unchanged.

### The pocket (2026-11-29)

Kai: "is there also no way for the eye assembly to be pushed a bit further
back", and, told it would cost the gap behind the board hatch: "yes 5mm is fine
feel free to move stuff back". This is lever 4 of
[docs/eye-back-2.md](docs/eye-back-2.md).

The roof does not face the eye's cover. Inside the cover's window (r 26.5 about
the eye's axis) the cover is open, and what is behind the roof is the gimbal.
So the saddle keeps its centre where it is and the eye comes back round it:

- **The saddle**: its front is at the new mount plane, 105.65, except a block
  over `pod_bias`'s notch, x ±10.2 (the notch and 1.5 key walls) and the
  saddle's full height, whose front stays at 108.0. The 2.0 roof over the pad
  is unchanged. The eye ramp relief stays off the block, because the cover is
  not there. The band bolts' heads end 0.01 proud of the new front.
- **The back plate**: its 1.5 membrane inside the window is gone, so the plate
  is a ring with ears. The block stands into the window. The ring's rear face
  is let back 1.5 deep and ±9.5 wide below the saddle, where `pod_bias`'s rib
  passes behind it.
- **Everything else follows `Eye()`** as before. `stage('place')` slides the
  parts built in the eye's own frame (`FOLLOW_EYE`: the front, its shown copies,
  the star and moons, the pivot block, the front pilots), so the eight
  `frontplate` steps do not have to run again for a slide.

**Why 2.35.** The study's limit is 2.90 with the gimbal inside its servo-safe
range, where the yaw link comes within 0.4 of the roof. Over the full range the
eye project checked, it is 2.39, where the swept yaw member comes within 0.4 of
the key's wall. 2.35 keeps the 0.4 however the gimbal is driven, with 0.04 to
spare there and 0.55 at the servo-safe range. Going to 2.9 would leave 4.76 mm
behind the hatch, under the 5 Kai accepted.

**What it costs.** The nearest eye part to the head is still the board hatch's
foot on the midline. It is **5.28 mm** off the head now, from 7.49 (the v63
meshes; the 7.94 below is the older c2 meshes' figure for the seventh pass). The
plate is a ring with ears, not a disc, and the saddle prints with its block
standing 2.35 proud of the rest of its front.

**Checked:**
- Fusion `check`, every part this script builds against all 62 solids: no
  interference.
- `meshcheck`: only the known 4032 vertices of the old pivoting `pod_bias` in
  the linked headband v8 inside the saddle. The back plate's ring relief
  clears it entirely. **0 since 2026-12-01**, when the headband document was re-imported with the
  boss-less `pod_bias_petg` and the master's link moved to it.
- The swept gimbal is not something Fusion can see. It is checked offline from
  the built meshes (`ref/built_eye_back.mesh.json`): see "Checks on the
  built pocket" below.

In the sixth pass the pad carried a 1.0 mm boss, so it came to 107.0. The roof
was 4.3 and the eye's centre was at 127.19.

- **`pod_bias` is fixed now.** The headband no longer lets that arm turn or
  slide. Its pad is 3.0 thick and the boss that stood 1.0 above it is gone.
  That saves 1.0 mm.
- **The roof comes down 2.3 mm, from 4.3 to 2.0.** It used to be set by the
  bolt through the middle of the pad. That bolt is gone. Two countersunk band
  bolts set the roof now (see *The saddle*). 1.0 and 2.3 make the 3.3 mm.
- **The back plate stays at 3.0.** Behind the eye's window it is already only
  1.5 thick, so it has nothing to give. (2026-12-09: the aluminium plate is 2.0 on a
  1.0 land, so the eye is still where this puts it.)
- **The electrode, its spring and its force do not change.** The pad's skin
  face is still on the band's face.

**Lowering the eye does not bring it back.** The mount plane is vertical, so
`EYE_Z0` moves the eye straight down and the apex stays at y 143.86. What
stops it going lower is the module's bottom rim coming down over the eyebrows.
These figures are from `docs/eye-back.md`, for the new stack:

| `EYE_Z0` | bottom rim above the canthus line | gap behind the board hatch |
|---|---|---|
| 0 | 14.3 mm, over the brows | 5.59 mm |
| 4 | 18.3 mm | 6.70 mm |
| **8** | **22.3 mm, top of the brows** | **7.94 mm** |
| 12 | 26.3 mm | 9.30 mm |

Going from 8 to 0 makes the eye stand 1.0 mm less proud of the forehead behind
it and costs 2.35 mm of gap. So 8 stays: "as low as it goes without sitting
over the brows". It is one number, `EYE_Z0`, and `stage('place')` plus the
saddle, back plate, arm and stone stages move everything with it.

**The gap behind the hatch is about 5.3 mm now** (5.28 on the v63 meshes),
after the pocket. It was about 7.5 after the seventh pass (7.49 on v63; 7.94 on
the older c2 meshes the table above was read from) and about 11 before that.
The electrode loom gets past there, and so would the crown strap if it came
back. Every millimetre the mount comes back takes about 0.94 mm from this gap,
so each gap in the table above is now 2.2 less. **Kai decided on 2026-11-29
that about 5 mm is enough** ("yes 5mm is fine"). The strap loop on the reworked
hatch was not checked.

**Upright, and leaning it gains little.** `EYE_TILT` leans the top back. At 3°
the apex comes back only 0.37 mm and the gap loses 2.05 mm. At 6° it comes back
0.72 mm and the gap loses 4.0 mm, which leaves 3.94. The saddle's roof also
thins at its top edge, by 0.6 mm at 3°. So the tilt stays 0°. The parameter is
carried through the eye's placement, the back plate and the arms' frames, but
**only 0° has been built and checked**; the saddle's facets and tab recesses
assume it.

## Not one piece with the eye's front

The question was whether the eye's front panel and the wooden cap over the
front electrode should become one part. Recommended against, for now:

- The front frame is a finished part with its own checks — every cavity
  reachable from the back, no undercut columns, 17 mm stock. Wings that wrap
  the band would sit about 40 mm behind its face and follow a 65 mm radius,
  which turns it into two-sided 3D work from stock well over twice as thick.
- The eye is still moving (the hatch, the strap loop, the bottom edge). A
  separate saddle means its height and tilt change by reprinting one small
  part, not by re-machining the face.

What *did* merge is the other half of the question: **the saddle is the
keystone**. It sits exactly where `wood_keystone` sat, grips the band the same
way, and clamps `pod_bias` the same way — so the front electrode's cap and the
eye's mount are one part. `wood_keystone` is hidden in the headband document
and is not used in this build.

## The saddle

PLA. It was 95 × 26.6 × 23.4 mm before the roof came down 2.3 mm. The new
size has not been measured. It is printed **front face down**: the band channel
opens upward, every pilot is vertical or at 45°, and nothing needs support.
That was not checked again for the new countersinks.

- **The grip is the keystone's.** A channel over the band's centre plate with a
  3 mm flange above and below, slip fit 0.2 mm on the height and 0.1 mm on the
  face. Inside ±22.5 mm the band's true outer face is within 0.04 mm of a
  circle (the ellipse's own, 65.45 mm radius), so the channel is two coaxial
  cylinders and nothing cleverer.
- **Outboard of that, the lobes only clear the band** by 0.5 mm. The band is
  the narrow arch there and the ellipse has left the circle by 2 mm at the
  lobe's end, so the relief is its own fitted circle and the script refuses to
  build if it comes within 0.25 mm.
- **`pod_bias` is held, not bolted.** There is no centre bolt now. Its pad sits
  in a keyed notch 17.4 wide (the pad is 17.0, so 0.2 clear each side), flat on
  the pad and **closed at the top**. The pad can neither turn, slide nor ride
  up. The roof, 2.0 thick, sits on the pad. A groove 3 wide and 1 deep in the
  floor carries the arm's lead, below the band's edge only. The notch is flat,
  not swept round the band: the arm's pad is a flat plate, and a curved notch
  bit 0.3–0.5 mm into its edges.
- **Two bolts, M3 × 8 countersunk, both from the front.** They sit 16 mm either
  side of the middle on the band's nut rail, which runs to ±18.25, so 16 is as
  far out as they go. The head's top face stands 4.0 mm off the band. The saddle
  clamps onto the pad, the pad onto the band, the band onto the nut.
- **The top front edge is relieved** where the eye cover's back starts to fall
  away, 0.5 mm clear. Not over the pocket's block, which is inside the cover's
  window.
- **The pocket (2026-11-29).** The front is at 105.65, except a block over the
  notch, x ±10.2 by the saddle's full height, whose front stays at 108.0, so the
  roof over the pad is still 2.0. The eye sits round the block ("The pocket",
  above). The saddle is 16.070 cm³ as built.

**The old bolt arithmetic was wrong.** The sixth pass added the nut's 1.8 mm on
top of the band's 4.0 mm: 4 + 4 + 1.8 = 9.8 for the band bolts, and
4.3 + 4 + 4 + 1.8 = 14.1 for the centre bolt. But the nut lane is cut inside the
band (`headband.py`, `dout=-(BAND_T - NUT_T)`). The nut takes no length of its
own. The sums should have been 4 + 4 = 8 for a band bolt, and 4.3 + 4 + 4 =
12.3 for the centre bolt. So the M3 × 10 would have stood 2.0 mm proud of the
skin face, and the M3 × 14 1.7 mm proud. Three agents found this separately,
and `headband.py` confirms it. The new band bolts are M3 × 8: 4.0 under the
head and 4.0 of band make 8.

## The back plate, and the one thing the eye has to change

A 3 mm PLA horseshoe on the back of the eye's cover, below where the cover's
back starts to slope, with an ear each side.

- **It seats on the cover's own curve.** The cover's rear face is not flat: it
  is the eye document's "forehead arc", `back_r` 400 mm about (`back_cx`,
  `back_cz`). A flat plate against it was a 35 mm³ interference. The plate's
  front is cut from the same cylinder.
- **It is open over the window** since the pocket (2026-11-29; "The pocket",
  above). The cover is open behind the eye inside r 26.5, the gimbal works in
  there, and the saddle's block now stands into it. So the plate is a ring with
  ears, r 26.5 to 33.7, and its rear face is let back 1.5 deep and ±9.5 wide
  below the saddle, where `pod_bias`'s rib passes behind it. Until then it was
  a disc relieved 1.5 mm over the window (`PLATE_RELIEF`, still what
  `EYE_SINK` 0 builds). The plate is 2.291 cm³.
- **Four M2.5 × 8 countersunk from behind**, on the r 30.3 ring at 35° and 65°
  either side of straight down — native (−24.82, ±17.38) and (−12.81, ±27.46).
  On the 2.0 aluminium plate (2026-12-09) they are **button heads on 5.0 washers**, so
  the plate cuts in one setup. The saddle has pockets for the upper two.

**The eye's cover has no holes there.** It needs four pilots, Ø2.1 × 7 deep —
the red markers in `eye_cover_pilots (PROPOSAL)`. The cover is solid PC from the
rear face to the split plane at all four (12.9 mm, measured by ray-casting
`c2/shell/back_cover.stl`), and they are clear of the four shell screws, which
are all up in the drive block. It is a change to `third_eye_compact.py` and
belongs to whoever has the eye; the handoff there already expected "a
3D-printed element … on the back".

**Why two parts and ears, rather than one bracket.** The band bolts go in from
the front, and the eye sits in front of them. So the saddle bolts to the band
first, the plate screws to the eye off the head, and the two meet with **four
M3 through the ears**, which stand outside the eye's outline where a driver
can reach them.

## The arms

Four flat pieces of **2 mm** aluminium (since 2026-12-09; 4 before). Each carries a stone on a ring at its
tip and is screwed flat, by two M3, to a pad on the saddle. Since 2026-12-09 each straight arm's tab sits under the
wing's 2.0 aluminium side plate, so it is 1.0 further back in a 4.0-deep recess (`SIDE_T`, `TAB_RECESS`;
`docs/metal-options.md`). They were 2 mm
until 2026-11-26, when Kai asked for "fairly thick arms"; 4 is a pick, and
`ARM_T` is the one number. The tab recess, the hood's pocket and the LED's
place behind each stone all follow it.

**Each arm is flat and stays flat; the pad it screws to sets its angle.**

- **Straight arms** lie in the frontal plane and run straight out sideways at
  band height, standing further off the band as it curves away. Their tabs drop
  into recesses in the front of the saddle's lobes and **the back plate's ears
  close over them** — so the same four M3 that hang the eye also pin the
  straight arms, through two holes each. The outer one each side holds the
  wooden hub cover on top as well.
- **Diagonal arms** lie in a vertical plane turned 45° back, and rise at 45°
  within it. From the front that reads as about 55° up and out; from above it
  is 45° back along the head — the two views in the sketch. Their tabs screw to
  a **45° facet** on the upper half of each lobe with two M3 × 8, from the
  front-outside where there is nothing in the way. The hub cover's hood then
  goes over tab and screws.

Two screws on a flat pad rather than a tab in a slot, deliberately. A slot
printed in PLA is never a close fit, and 0.2 mm of slop at a 15 mm tab is
over a millimetre of wag at the stone. Clamped flat there is none, and two
screws fix the angle outright. The recess the straight arm sits in is the
"slot" in the sketch's sense: it keys the tab and leaves it flush.

**The ray.** 9.6 mm wide where it leaves the tab, pulling in to **6.0 mm** in
the middle and back out to 8.0 at the ring, on a centreline that swings ±3 mm
through a wave and a half — the wavy ray off the Sun card. Under 10 mm
everywhere. Ring Ø28 with a Ø20 bore. `RAY_*` in the script are the dials.
(It was 5.0 and 7.0 on the first pass. The extra millimetre is for the
engraving, and it is a fifth stiffer at the waist.)

**Left and right are mirror images, and that is why there are four parts and
not two.** An arm engraved on one side cannot be turned over to make its
opposite.

### Making them

| | |
|---|---|
| stock | 4 mm plate. All four nest inside 200 × 150 mm — one piece on the Z1 |
| straight | 83 × 28 mm, 2.95 cm³, 8.0 g |
| diagonal | 79 × 75 mm, 3.55 cm³, 9.6 g |
| depth of cut | the library's aluminium slotting preset takes 0.2 mm a pass, so the outline is twenty passes, not ten |
| setups | **one.** Profile, bore, screw holes and engraving are all cut from the engraved face. Nothing on the back. |
| profile, bore | T1, the 3.175 mm single-flute. Inside corners come out at R1.6 |
| screw holes Ø3.4 | T15/T16, the 2 mm end mills, interpolated |
| engraving | T2, the 30° engraver |

The model has **sharp inside corners** where a ray meets its tab and its ring.
The cutter rounds those to its own radius, which is the right result; they are
not filleted in CAD.

### The engraving

**The arms carry design A, the tarot suits, 0.45 deep.** Kai chose it on
2026-11-27 ("Bold (A)"). The build reads the outlines from
[`engravings/design_A.json`](../engravings/design_A.json), and
[`engravings/README.md`](../engravings/README.md) explains the design. They are
abstract figures: no objects, nothing readable. Each is cut on the front face
only, with T2, the 30° engraver, which leaves a line 0.54 wide at that depth.

| arm | suit | outlines | of which islands | metal cut away |
|---|---|---|---|---|
| straight R | swords | 7 | 2 | 13.7 mm³ |
| straight L | cups | 10 | 5 | 17.1 mm³ |
| diagonal R | wands | 18 | 9 | 25.7 mm³ |
| diagonal L | pentacles | 47 | 27 | 41.4 mm³ |

- **Swords:** straight chords with spiked points.
- **Cups:** chords bowed inward, with open points.
- **Wands:** straight chords, with a ray leaving each point.
- **Pentacles:** a pentagram inside two rings, with solid points.
- Down each ray the figures run as beads. The full figure sits where the ray is
  wide, and a single-point mark where it narrows.
- Straight is the front pair. Diagonal is the pair that rises and sweeps back.
  The pairing is `ARM_SUIT` in the engravings folder.

**Rings and pentagrams leave islands of uncut metal.** The file holds closed
outlines. An outline inside one other outline is not a groove. It marks metal
that stays standing, such as the middle of a ring. The builder counts how many
other outlines surround each one. An even count is cut. An odd count is an
island and is not cut. That is why the pentacles arm has 47 outlines and only
20 of them are cut.

Everything is one sketch cut from the engraved face, so the arms still need one
setup. Setting `ENGRAVING` to "" in the script goes back to the generated
pattern below. No arm has been cut in metal.

#### The generated pattern (fallback, and how the arms were engraved in passes one to six)

Generated, not drawn: `engraving_polygons()` in the script lays the same
pattern along every ray, in the ray's own curved coordinates, so it follows the
wave and narrows with the waist. From hub to stone:

- **two border lines**, 0.9 mm in from each edge, the whole length;
- **three chevrons** pointing out along the ray, where it leaves the hub cover;
- **four-point stars and crescents** alternating down the middle, 10 mm apart,
  sized to the width left between the borders;
- **a vine** winding between them, with a **dot in each bend**;
- **a small sunburst** at the stone: a dot and five rays fanning back down the arm.

15 figures on a straight arm, 23 on a diagonal. It was a stand-in for artwork
Kai had not drawn, and it proves the constraints:

- **One face only.** Everything is in one sketch, *engraving - front face
  only*, cut from the engraved face. The first 9.5 mm of each ray is left bare
  because it is under the hub cover.
- **Lines are 0.35 mm wide and 0.3 deep**, which is what the T2 30° engraver
  leaves at that depth, so a line is one pass down its centre. The stars,
  crescents and dots are filled, and take two or three passes each.
- **Nothing overlaps.** Every figure is its own closed outline with at least
  0.14 mm of metal to the next, and at least 0.7 mm to the edge of the ray.
  [`software/utilities/engrave_check.py`](software/utilities/engrave_check.py) tests exactly that, offline.

**The waist is the weak point, and the alloy decides how weak.** Pushed from
the front at the stone, 6 × 4 mm of 6082-T6 starts to bend at roughly 120 N,
four times what the 2 mm arm took, because bending strength goes with the
square of the thickness. In soft 1050 it is about a third of that. Hanging weight is
nothing by comparison: a stone, cradle, LED and wooden cover are about 18 g.

The waist figure above was worked out for the smooth arm. It has not been
worked out again for the 0.45 mm engraving.

## The wooden hub covers

One each side of the eye, `hub_cover_L/R`. They are there because the first
pass left the arms' roots, their screws and a block of black PLA showing right
beside the eye, and because the joint looked thin: a 3 mm printed ear over a
2 mm tab.

- **The lower half is a flat plate**, 7 mm thick — the band covers' own roof
  thickness — sitting on the back plate's ear.
- **One bolt shows, one does not.** The ear has two M3. The outer one goes
  through the wood as well, head let in flush (Ø6.5 × 3.2 counterbore): 3.8
  wood + 2 ear + 2 side plate + 2 arm under the head (2026-12-09), so an
  **M3 × 16** has 6.2 mm in the saddle. The inner one stops under the wood: an
  **M3 × 12** clamps ear, side plate and arm on its own, 6.0 mm into the saddle, and the cover has a blind pocket on
  its back for the head with 3.6 mm of wood left over it. Until 2026-11-26
  both came through the face, and the inner one's counterbore broke the edge
  beside the eye. Kai asked for at least one to sit under the cover; it also
  leaves the face clear for an engraving.
- **The upper half is a hood** over the diagonal arm's tab and its two screws.
  Inside it is a pocket parallel to the 45° facet and 7.6 mm off it: 4 of tab,
  3 of cap head, 0.6 spare. The pocket is open at the top and the outside, and
  that opening is the slot the diagonal ray leaves through.
- **Both arms leave from behind it.** The straight ray passes under the hood's
  outer end, which is relieved for it.
- Until 2026-11-29 they were the band covers' height, ±11.7 mm. Shape A (below)
  runs 7.3 mm lower and 3.8 higher.
- **Engraved on the front face, 0.40 deep.** A filled crescent with its horns
  toward the eye, and a filled four-point star in its mouth, cut with T14, the
  R0.5 ball. The outlines are the `hub_covers` entry of
  `engravings/design_A.json`. They are cut after the rounds, and take 19.2 mm³
  out of each cover. Not tried in oak: T14 at 0.40 deep.
- Shape A: 34.5 × 27.7 × 14.7 mm, 6.125 cm³ (R) and 6.120 (L) as built, about
  4.5 g each in oak. The box was 3.851 cm³.

**Order of assembly:** saddle on the band; diagonal arms onto their facets;
straight arms into their recesses; each wing's side plate (its rail block already
screwed on) over the straight arm's tab; eye and back plate, with the inner M3 × 12
each side; then the hub covers, with the outer M3 × 16; then the wings slide onto
their rail blocks.

**Making them.** They are mirror images, so two parts. All the awkward
geometry — the seat, the hood's pocket, the relief — is on the back, which is
never seen: one setup face-down for that, flipped for the one counterbore, or
that drilled through from the back and opened by hand. The pocket's 45°
face can come off the 3.175 mm cutter in steps; it only has to clear a screw
head. The old box had a **1.5 mm chamfer** (`HUB_CHAMFER`) all round the front
face; shape A has rounds instead (next section).

**What they do not hide.** From the side, the saddle's lobe still shows as
about 20 mm of black PLA between the hub cover and the band. Covering that as
well would mean a wooden box 26 mm deep; printing the saddle in a wood-fill or
dark brown is the cheaper answer. And they are built for `EYE_TILT` 0, like
the facets they cover.

### Shape A, the corona arc (2026-11-29)

Kai: "I also want the band caps to not be just rectangles", "I want it to not
be stepped", "yeah so the caps need to have cooler shaps". Four shapes were
drawn for these covers (`caps-options.png`, `docs/cap-shapes.md`). A, the
corona arc, is built (`HUB_SHAPE` "A"; "" builds the old box).

- **The outline** has an outer arc about the eye's own centre, r 58.0, with
  top and bottom edges that are radii of it, at 8.0° and −29.5°. So the eye
  reads as a sun and the arms as its rays. The corners are R4. The eye side
  follows the eye: the nose arc r 34.3, then the old 0.4 jog at x −0.5 leaned
  out over x −3.0 to −0.5, then the flank at 34.7, then the housing's own
  corner plus 0.6. `software/utilities/cap_shapes.py` traced it on a grid;
  `software/utilities/hub_outline.py` redraws that as lines, arcs and one short spline
  (`hub_outline.json`), within 0.13 of the trace at the 95th percentile. The
  most it differs is 0.35, at the corner where the bottom edge meets the nose,
  which is left square because a round there would have to change size.
- **No step.** Outboard of the ear's end (y 48) the cover is as deep as the
  hood, top to bottom, and the straight arm passes through its own slot, cut
  from the back up to 0.6 in front of it. Before, the hood stood 7.35 mm proud
  of the lower half there, seen from the side. A taper cannot do it: the
  straight arm's top edge is 2.0 mm below the diagonal tab's outer screw head.
- **The front face** stays flat at z −5.89, so design A's engraving fits where
  it was. It is rounded at every edge: R1.5 on the eye side, R1.9 along the
  top edge (that keeps 3.1 of wood in front of the tab's pocket, where the
  diagonal arm leaves), growing to R3.0 round the top corner, then R3.0 on the
  arc, the bottom corner and the bottom edge. The engraving stays 1.55 from the
  flat face's edge, on the eye side.
- **The hood's back** keeps 2.5 of wall outside the tab's pocket wherever the
  pocket reaches the outline. The rule in `docs/cap-shapes.md` that would pull
  the back in at the top corner is not needed with this outline
  (`software/utilities/hub_outline.py` measures it).
- **Gaps, measured on the solids in Fusion** (today's box → A): eye housing
  0.525 → 0.598; straight arm 0.600 → 0.599; diagonal arm 0.183, saddle 0.200,
  back plate 0.100, all as before; the head 16.2 → 16.6. `check`: no
  interference with any of the 62 solids.
- **Making them.** Still two setups. All the awkward geometry is on the back:
  the seat, the hood's pocket, the straight arm's slot (a 5.35 deep pocket for
  the 1/8 in cutter, from the back) and the relief. The front is a flat field
  with ball-end rounds instead of a chamfer.

![the crown from the front, with shape A](hub-covers-A-front.png)
![the right cover, three-quarter](hub-covers-A-3q.png)

## The stones, and which way the LED points

**The cup is the printed, tried seat now. The LED cap and the wooden cover
are still stand-ins.**

- The arm ends in a **ring with a Ø20 bore**.
- A **cradle** goes through it from the front: a cup for the stone on a Ø19.6
  spigot. The cup is the eye project's traced prong carriage, brought across
  from `stone_seats.json` by [`software/utilities/stone_seats.py`](software/utilities/stone_seats.py).
  [docs/stone-seats.md](docs/stone-seats.md) has the method and every number. It
  has:
  - **a seat** that is the stone's traced outline with 0.8 mm clear all round;
  - **a wall** 1.6 mm outside the seat, with a 1.0 mm collar round the seat
    between the prongs;
  - **four prongs**, at 45, 135, 225 and 315° about the stone's centre. Each
    one is built as stacked slabs, because its top rises and falls with the
    angle, and one extrusion cannot do that. The top reaches 0.75 of the
    stone's thickness over the floor, and the inner face leans in 1.3 mm at the
    top;
  - **the master's own floor** (2.5 thick), the Ø19.6 spigot, the Ø12 light tube
    and two M2 pilots at (0, ±8). The carriage's own LED opening would have put
    the pilots inside it, so it did not come across.
- Cup volumes as built: green 2.354, yellow 2.109, pink 2.178, gray 1.961 cm³.

**Which stone is "purple": the pink one.** Kai's verdict on the test plate named
purple, grey, green, yellow and the white moon. The plate carried four
carriages: green, gray, yellow and pink. So purple can only be pink, and its
photograph shows a pale lilac stone. That is by elimination. No file calls it
purple. It has been put to Kai as a question and not answered.

**The seats were printed and tried.** On the eye project's first test plate
(2026-11-26) the purple, grey and green holders were "a complete success" and
the yellow "pretty close". The yellow was rebuilt narrower on the second plate
(2026-11-27) and "fitted well". These are the seats that went across.

**The reference stones.** Each stone is shown as its traced outline pulled up to
its thickness. It narrows upward, 7° for yellow and pink and 3.5° for green, so
that it clears the leaning prongs. The gray one would not take a taper. It came
out straight and cut 5.47 mm³ into its own prongs, so it is stepped instead: 0.88
of its outline above half the prongs' height. These are stand-ins for the real
stones in size and shape. They are not the real stones.

**Not checked:**
- which face of each stone was photographed. The turn assumes it is the good one;
- where the green cup's 2.35 mm overhang past the Ø28 ring points, against the
  ray, the engraving's end and the hub cover;
- how the cup should be printed. The carriages were printed on their ears. This
  cup has a floor and a spigot under it.
- An **LED cap** closes it from behind: a flat Ø24 × 3 flange that traps the LED's
  rim, its legs out through a slot (the printed cap since 2026-12-09).
- A **wooden cover** goes over the cap: a puck the ring's own Ø28 and 10 mm
  deep, with a pocket for the LED's legs and the joint to its wire, and a
  4 × 3 mm slot the pair leaves through, pointing back along the arm to the
  hub. From behind and from the side the stone's mount is wood and aluminium;
  the white plastic only shows as the rim round the stone.
- **Two M3 × 14 countersunk** from the back, through wood, cap and ring into
  heat-set inserts in the cradle's spigot, clamp the lot (two M2 × 16 into pilots
  before 2026-12-09). They sit on the stone's long axis at ±6.8, clear of the
  wire slot. The
  bore is round on purpose: the stone can be turned to whatever angle looks
  right before it is nipped up.

**The LED goes upright — on the stone's axis, pointing at its back.** A
standard 5 mm through-hole LED is a narrow forward emitter: nearly all of its
light leaves in a cone of 15–30° round its own axis. Pointed at the stone,
practically all of it goes into the stone. Laid sideways it fires across the
cavity and only reaches the stone after bouncing off the walls, which costs
something like half the light even off white plastic — an estimate, not a
measurement. Sideways wins on depth (about 4 mm behind the arm instead of 6)
and on evenness, and nothing else.

Since 2026-12-09 the LED **presses into a Ø5.0 bore** through the cradle's
spigot and floor, its tip 0.3 under the stone, its rim held from behind by the
cap; the Ø12 tube it floated in is gone (`docs/stone-seats.md`, "Printable
cups"). If a stone shows a hot spot, the fixes in order of effort: a diffused or
flat-top LED, or sanding the dome matt.

Which stone is on which arm is a guess, in `ARMS` in the script: green on the
straight right arm (swords), yellow on the straight left (cups), pink on the
diagonal right (wands) and gray on the diagonal left (pentacles). The firmware
ties a suit to an LED channel, not to a stone colour.

### The LED covers, thinner (2026-12-01)

Kai: "the wooden stone caps are like too thick ... you could make it so they kind of go around the plastic
bit of of it ... maybe make it a bit thinner for the LEDs". The LED arrangement stays as it was ("I guess
that probably is the best way to do it").

- **Thinner.** The cover's back is at 9.0 mm behind the arm's rear face, not 13 (`LED_COVER_BACK`). The
  pocket for the LED's folded legs and the joint to the wire ends 3.5 mm behind the LED's base, not 6
  (`LED_COVER_POCKET`).
- **Round the plastic.** The cover now runs forward to 0.05 mm off the arm and wraps the printed cap's
  flange in a recess 0.2 mm clear (`LED_COVER_WRAP`), so no white plastic shows between the wood and the
  ring. The cap's flange is 24 across, not 26 (`CAP_FLANGE_D`), which leaves 1.8 mm of wood round it at
  the ring's 28.
- 3.44 cm³ of oak each, from 5.27. The two screws are now M2 × 12 (they were M2 × 16), with the same
  thread in the cradle.
- `check`: no interference with any of the 62 solids.

![the green stone from the side](stone-led-cover-side.png)

### Taller jaws (2026-12-01)

Kai: "can you make the jaws of the stones a bit bigger? So I can like kind of bend them inwards if I need
to." Every prong stands 2.0 mm taller (`PRONG_EXTRA` in `software/utilities/stone_seats.py`): green and yellow 10.25 mm
over the seat floor, gray 12.5, pink 12.2, so on the 11 mm stones they reach 93 % of the stone's height and
can be bent in over it. Only the part above the collar is stretched; the seats, the fit Kai printed and
tried, and the lean at each prong's tip are unchanged. docs/stone-seats.md, "Taller jaws".

![a cradle's prongs](stone-jaws-3q.png)

## The eye's front: one wooden piece

What Kai asked for, in order:

- **2026-11-25:** grow the front plate where the star and moons are, give them pockets, turn them if that helps, and take off some of the bolt holes.
- **2026-11-26:** the faceplate is wood; no overhangs; "at least a couple around the rim of the eye". Then, after the fifth pass had split the front in two: "I still want the front face to be wooden, the eye front frame, and I want it to be combined with the eye faceplate ... I want them to be one piece, not two separate ones."
- **2026-11-27:** the second test plate read (the smallest star ring and the plaque's moons fit best), and "change the mounting holes to make more sense".
- **2026-11-29:** "continue + apply to fusion". That built the seventh pass. "What the seventh pass changed on the front", below, lists what it did to this part.

![the front from straight on](eye-front-one-piece.png)
![three-quarter](eye-front-one-piece-3q.png)
![the layout, over the frame as v63 has it](crest-layout.png)

`crest-layout.png` was not redrawn for the seventh pass. It may still show the sixth pass's positions. The table under "Where the stones go" is current.

### What it is

`eye_front (PROPOSAL)` is one part: oak as drawn, **66.118 cm³, 47.7 g**, 104.3 × 85.1 × 19.5 mm, one body and one lump. Before the `through` and `smooth` steps it was 60.082 cm³ and 43.3 g, and before the seventh pass 60.4 cm³ and 43.5 g. It is built in eight steps from a copy of v63's front frame. That body is `Front frame (6082)`, the half of the shell the eye project drew for machined aluminium.

1. **`copy`**: copy the frame. The linked one is hidden in this document; the eye's own document is not touched.
2. **`pads`**: fill all twelve M2 stone-holder pads flush. The stones are out on the arms or in pockets now, so none of them holds anything.
3. **`crest`**: plug v63's four shell-screw holes, and join the plate on. The plate is the cushion outline, square-edged, from z 13.5 to 19.5. Where the frame's top rolls away under it, the plate is filled down onto the frame (below).
4. **`pockets`**: cut the star's and the two moons' pockets.
5. **`screws`**: cut six holes, Ø3.2, and put red markers where the cover needs its pilots.
6. **`relief`** (new): cut sixteen small reliefs into the cavities on the back, open the eye's opening 0.70 mm, and cut two pockets for the pivot block. The next section says why.
7. **`through`** (2026-11-29, after the save): run the plate's overhang down through the whole piece. "Through", below.
8. **`smooth`** (2026-11-29): blend the plate into the ring, in the face and in the outline. "Smooth", below.

From outside it is what the fifth pass's two parts made together. The face over the block is at z 19.5, 2.5 mm proud of the ring's face at 17. The plate is 85.1 mm across. It was 84.1 in the sixth pass and 81.5 in the fifth.

### What the seventh pass changed on the front

- **The star is 1.5 mm higher** on the plate (`STAR_X0` is 25.5 in `software/utilities/crest_layout.py`, was 24.0). Under the star the plate's rim was only 0.49 and 0.65 mm of short-grain oak, 2.5 mm tall, where the plate's lower edge passes the star's pocket. With the star up, the rim there is 2.0. The moons follow the star, which is why the plate is 1.0 mm wider.
- **The six screw holes are Ø3.2, not Ø2.9** (`FRONT_SCREW_CLR_R` 1.6). The holes are long: the two long pairs are 16.0 and 13.8 mm deep. No cutter under 2.9 mm has more than 12 mm of flute, so Ø2.9 could not be drilled from one side. The 1/8 in cutter makes a Ø3.2 hole from one side.
- **Sixteen reliefs in the back cavities**, 136.4 mm³ of wood. They let the 1/8 in cutter clear every servo. They are described under "What wants care".
- **The eye's opening is cut 0.70 mm bigger all round** (`OPENING_RELIEF`), 107.6 mm³ of wood, so its wooden edge is no longer a knife.
- **Two pockets for the printed pivot block**, 179.6 mm³ (see "The printed pivot block").
- **The old overlap is gone.** The front used to overlap the gimbal ring's snap-off fins by 0.53 mm³. The pivot pocket took that wood.

### Through

Kai, 2026-11-29: "you still havent remade the front properly", then "I just want the overhang to go all the way through the material".

Until then the plate stood out past the frame by up to 5.3 mm at the sides and 2.6 mm at the top end, with air under it from the plate's underside (z 13.5) down to the cover. Those are the overhangs he first asked about on 2026-11-26 ("make it a bit bigger to avoid an overhang"). The `through` step fills them: everywhere the plate's outline lies outside the frame's silhouette (its section at z 5), wood now runs from z 13.5 down to z 1.15, the frame's own rebate over the cover's lip. So the side walls are straight from the face to the cover, all round the plate, and the bottom edge of the wood is at 1.15 everywhere.

- **5.22 cm³ of oak**, one piece round both sides and the top end, x 23.5 to 70.6. The front is 65.301 cm³ and 47.1 g, one body and one lump.
- **The Fusion `check`**: no interference with any of the 62 solids. `meshcheck` found only the known `pod_bias` overlap then; it is 0 since the headband re-import on 2026-12-01.
- **The top screws gain wood.** The two top corners were the screws that failed the strict reading of the screw rule in the front, because past the frame's wall there was air under the plate. Now the front is solid to r 4.14 and 5.11 round them, against 3.85 asked. See "The screws".
- **Milling.** The back setup no longer clears a 12.35 mm deep channel outside the frame under the plate. The outline at the plate is now one wall 18.35 mm tall (z 1.15 to 19.5), cut part from each side, as the rest of the outline is.
- **What it did not change** (the `smooth` step, next, does): the plate's face stood 2.5 mm proud of the ring's face, and its lower edge, at x 23.5, became a full-depth wall beside the ring. The wood hangs past the printed cover by up to 5.3 mm at the sides; the cover is the eye project's and is not changed.

![the front with the overhang through, three-quarter](eye-front-through-3q.png)
![from the side](eye-front-through-side.png)

### Smooth

Kai, 2026-11-29: "I want it to not be stepped", and, asked whether the plate's 2.5 mm step down to the eye's ring should go: "Yeah, smooth it out again. But yeah, that's what I meant."

Read as both steps between the plate and the ring: the 2.5 mm drop in the face at the plate's lower edge, and the kink in the outline at each shoulder, where the ring's side meets the plate's flared side. `software/utilities/front_smooth.py` designs both from v63's frame and the plate's outline and writes `front_smooth.json`; the `smooth` step builds them.

![the face along the module, and the shoulders](front-smooth.png)

- **The face.** The ring's face is the same all the way across: it depends only on how far up the module you are (14.55 at x 15, 16.98 at x 23). So one profile does it. The ramp leaves the ring's face at x 15, tangent to it (slope 0.60), and arrives at the plate's face, 19.5, flat, at the plate's edge, x 23.5. It only ever adds wood, up to 2.5 mm at the plate's edge, 560 mm³ in all. It is laid only over the ring's upper face (that face's footprint, projected), never in the eye's opening or the shoulder counterbores. What would have filled the lids' chamfer under the face (47 mm³) is recognised and left out.
- **The shoulders.** At each side a curve leaves the ring's side at x 17, tangent to it, and meets the plate's flared side at x 28.5, tangent to that. It stands at most 1.26 mm outside the ring and plate, and it runs from the rebate (z 1.15) up to the ramp, like the rest of the wall. 257 mm³ for the two.
- **The front** is 66.118 cm³ and 47.7 g, one body and one lump. The Fusion `check`: no interference with any of the 62 solids. The shoulder counterbores, the screw holes, the opening and the lids' chamfer were each probed and are open.
- **The shoulder screws** keep their counterbore floors at z 13.8, so the M2.5 × 20 does not change; the counterbores are now about 4.1 deep, not 2.7, because the face over them rose to about 17.9.
- **Milling.** The ring's face was already curved, so the face already needed a ball-end finish there. The ramp is more of the same. The shoulder curves are part of the outline.

- **The lids cannot reach it.** The clash check only sees the lids where they rest, so `software/utilities/lid_clearance.py` bounds them over every angle. The lids turn about the eye's x axis: their ears sit at x ±26.5 on it. The eye is turned in the module, so they close across, not up and down. A point turning about an axis keeps its distance from that axis and its place along it, so two points can never come nearer than their distance in those two terms. The least of that, over every point of a lid and every point of the new wood, is a floor on the clearance at any angle, a whole turn and not just the lid's travel. It is **1.39 mm for the upper lid and 3.26 for the lower**. The lid links and their screws, treated as if rigid with the lids (they are not), come to at least 4.78. The eyeball's shell is 7.5 mm inside the nearest new wood. The same floor for the old wood is 0, because the frame sits close to the lids by design and only the eye project's own motion checks clear that. So the new wood adds nothing a lid can touch.

![the front smoothed, three-quarter](eye-front-smooth-3q.png)
![close, from below the eye](eye-front-smooth-low.png)

**It mills from two sides.** Every column through the part is a single run of wood. That was checked on the part's own mesh as it was on 2026-11-27, on a 0.25 mm grid, before the reliefs and the pivot pockets. The only exceptions are nine single grid cells on vertical walls, which is the mesh, not the shape. So everything is cut either from the front or from the back:

- **From the front:** the face, the pockets, the counterbores, the ring's face and the eye's opening.
- **From the back:** the mechanism's cavities, the register rebate and the step under the plate.

That is two setups, with the block flipped, as Kai holds work. [docs/front-milling.md](docs/front-milling.md) measured the deepest cut as 13.7 mm from the front and 16.16 mm from the back. This README used to say 15.2 and 16.2. The deepest relief is 11.03 mm from the back. The Z1's bits stick out 20 mm. Those two depths were measured before the reliefs and the new holes were built.

**Why it mills.** The frame already did: the eye project drew it for 6082. The plate's edge has been square since the fourth pass. The one place where one piece could not be cut is the plate's top edge. There the frame's top rolls back to z 11.6 under the plate's seat at 13.5, which would shut a sliver of air in under the plate. That sliver is filled, 0.33 cm³ of it, and nothing else. The cavity under the block reaches up to 13.05 and is left as it is.

The fill is built like this:

1. A block from z 10.0 (`FILL_Z0`) to the seat, inside the frame's own silhouette (its section at z 5, where the walls are square) and inside the plate's outline.
2. Less the frame.
3. Keep only the pieces that reach the seat.

**What wants care when it is cut:**

- **The servo "corners" are mostly thin slots.** The sixth pass said the cavities' square corners foul the servo bodies by about 34 mm² a slice. [docs/front-relief.md](docs/front-relief.md) found that most of this is not corners. Each lid servo and the pitch servo has a 0.95 mm plate standing above its body. In the wood it sits in a slot about 1.6 mm wide at its waists. A 1/8 in cutter cannot enter it, and the 1.8 mm corn bit cannot pass the waists. The sixteen reliefs (ten circles and six short slots, all cut with the 1/8 in cutter, the deepest 11.03 mm from the back) let that one cutter clear every servo. The least distance from what it leaves to a servo is 0.325 to 0.353 mm on the finest check. The ask was 0.3. The thinnest wall left beside a relief is 1.10 mm, and the longest thin fin is 0.95 mm. The relief repair (four reliefs moved, a finer check and a fin rule added) was **not checked by a second agent**.
- **The eye's opening had a knife edge.** Its back is chamfered for the lids, so the wood was 0.31 mm thick right at the edge. The opening is now offset 0.70 mm outward through the whole thickness. The thinnest wood at the new edge is 1.23 mm, and the median is about 2.1. Only wood is removed, so no clearance gets smaller. The gap seen round the lids goes from a median of 1.1 mm to 1.7 mm. The 1.2 mm is a judgement for oak, not a test. A cut in an offcut would settle it. The wood between the new opening and each rim counterbore is 1.27 mm.
- **The lid troughs at the brow end cannot be cut with a flat cutter.** They are horizontal half-rounds. Finished with the T14 ball, they leave about 0.23 mm to the upper lid and 0.30 mm to the lower, where 0.4 mm was asked of moving parts. The other choice is to move their end walls out by 0.2 mm or more. That is the eye project's bearing, so it is the eye project's call.
- **Deep cavities.** They go 16 mm deep, against 12 mm of flute on T1.
- **Grain.** Run it up the module (native x). The ring is about 7.5 mm wide, so it is long grain at the sides and short grain only across the bottom of the ring, where the two rim screws are.

### The back cover matches the front (2026-12-01)

Kai: "can you make the back of the eye mechanism like match the front bit ... make the back frame match the
new front cover that we've built ... in terms of like profile and stuff."

The wooden front stands up to 5.3 mm past the eye's printed back cover along the crest plate (x 22 to the
top end) and 2.6 mm past its top end; everywhere else the two outlines agree to 0.1 mm. So the back cover is
now copied into the master as a proposal, `eye_back (PROPOSAL)`, the linked one hidden here, as was done
for the front (the eye project is not edited), and given a skirt there:

- **Where**: the front's own footprint (its section at z 2.0), less the cover's footprint.
- **How deep**: from the split face back to the cover's side-wall edge, which slopes from 15.0 mm deep at
  x 18 to 22.9 at x 66 and 28.3 at the top end. `software/utilities/back_skirt.py` reads it off the v63 cover and
  writes `back_skirt.json`. Where a boss on the wall reaches deeper, the edge is taken at the wall's own
  line, so the skirt's back edge is one clean ramp.
- **So**: the sides run straight from the wooden face down the back cover with no step, and the black
  skirt ends where the cover's own side wall ends.
- 8.57 cm³ of skirt, one piece wrapping the top end; the cover is 76.60 → 85.17 cm³, one body, one lump.
  Pieces the section left inside the cover (it has open curves round some cavities) are dropped by rule.
- `check`: no interference with any of the 62 solids. `stage('backcover')` builds it; `place` slides it
  with the eye.
- It is a proposal for the eye project. Its skirt is printed with the cover.

![from three-quarters](eye-back-cover-skirt-3q.png)
![from the side](eye-back-cover-skirt-side.png)

### Chamfered front (2026-12-01)

Kai, 2026-12-01: "chamfer the front plate of the eye". The face's outer edge is chamfered all round:
**1.5 on the plate's outline** (the long edge and its two corners, as the hubs), **0.78 on the shoulder
curves and the ring's outer edge**. The front is 65.815 cm³ (was 66.118), one body and one lump, and
`check` finds no interference. `frontplate` `chamfer` builds it after `smooth`. It refuses to run twice:
to change it, rebuild the front from `copy`.

- **Which edges.** `_front_perimeter` floods from the plate's face across the forward-facing faces through
  their outer loops, then takes each outline edge that meets a side wall. Pockets, counterbores and the
  eye's opening are holes in those faces, so they are not taken. The opening's rim spans several faces,
  so it shows up in their outer loops. Everything nearer the eye's axis than 30 mm is dropped: the
  opening and the lids' chamfer sit at r 22–26.5, the outline at r 33.7 or more.
- **The plate's wall was traced.** Its side was one spline of degree 5 with 657 control points that
  turned 104 times along the edge. It is invisible, but Fusion refused a chamfer on it at every size,
  0.3 included (`ASM_BL_CAP_COMPLEX`). `_front_smooth_walls` swaps it, with Replace Face, for a fitted
  spline through 43 points along the same edge. The new wall is within 0.094 mm of the old one, and
  69 mm³ came off. The hub covers' outline had the same trouble and was redrawn the same way.
- **Two sizes, two features.** The plate's outline and everything lower would not chamfer as one set,
  and no single size covered both. What went on is the plate at 1.5, then the shoulders and ring chained.
  Each is capped so that 0.3 of flat face (`FRONT_CHAMFER_LAND`) stays between the chamfer and a
  counterbore's rim. The ring's lower two counterbores sit 1.08 from its edge, so that run is 0.78. The
  plate's nearest counterbore is 2.50 away.
- **Left square:** seven pieces under 2 mm long at the plate's lower corners, where the shoulders begin,
  and slivers there. They broke every set that held them.

![chamfered front, three-quarter](eye-front-chamfer-3q.png)
![from the front](eye-front-chamfer-front.png)

### Chamfered hubs (2026-12-01)

Kai, 2026-12-01: "Chamfer the hubs instead of filleting". `HUB_EDGE = "chamfer"`: shape A's front face
is chamfered **1.5 all round**, 9 edges per cover. Then design A's crescent and star are cut, unchanged
(0.40 deep, 19.2 mm³ each). Each cover is 6.149 cm³ (6.210 with a 1.0 chamfer).

- The rounds were 1.5, 1.9 and 3.0 by group, with a variable top corner. Chamfers cannot vary along an
  edge, and Fusion refused mixed sizes on the outline's tangent edges, as it did for rounds. A uniform
  2.0 was refused too. So `HUB_CHAMFER_A` is (1.5, 1.5, 1.5): the eye side keeps its old size and the
  rest is slimmer than the rounds were.
- The engraving sits 3.05 or more from the outline, so the 1.5 chamfer leaves at least 1.5 of flat face
  round it.
- `HUB_EDGE = "round"` builds the rounds again.

### Ear caps (2026-12-01)

Kai, 2026-12-01: "with the electrode cover, the ear electrode covers, the taper goes the other way". Read as
the electrode's thick end being the tail, not the head; built in `../ear_cap/` ("Taper reversed"), which
rewrote `step/ear_cap_left.step` and `ear_cap_right.step`. `stage('ears', ...)` re-imported both the same
evening: 0.846 cm³ each (0.857 before), thick at the tail, the wire notch on +x for L and −x for R, matte
black kept, the old caps replaced in place.

Getting them in cost a round, because `importToTarget2` raised "3 : failed to find product" again:

- Every import tried after `adsk.doEvents()` failed (4 of 4), so the stage no longer calls it first.
  Without it most imports went through, but not all: the same left-cap import failed once and passed on
  the next call. A raise rolls the call back, so a retry is safe.
- `ear_cap_right.step` failed five times running while the left one went in, and so did a copy of it
  under another name and the old right cap of 2026-11-25. Cause unknown. So `EAR_MIRROR` builds R as the
  left STEP mirrored in x (a Mirror feature and the source body removed): the caps differ only by which
  side the wire notch is on, and `ear_cap.py`'s two caps mirror to 1e-4 mm. Checked in Fusion: notch on
  −x, thick end at the tail, 0.846 cm³.
- The stage imports before it deletes the old cap, so a failed import leaves the old one in place.

Found while checking, not caused by this: `Extrude26` (timeline 100, the 2026-11-29 `smooth` stage's "the
opening" cut) reports "No target body". It leaves nothing behind: no wood within r 21.5 of the eye's axis
over the front's whole depth (7,395 points tested), and the front is the 65.815 cm³ the chamfer stage
measured.

### The screws

v63 has four M2.5 cap screws, all on the block. Two are at the block's far corners, (59, ±32), and two at its neck, (26, ±31). Two things were wrong with them by now:

- **They fought the stones.** With the star 7% bigger, the moons cannot sit between them. At (59, ±32) the screws land under the moons' horns.
- **Nothing held the eye end down.** Kai asked for "a couple around the rim of the eye", and two of the stone pads were kept for that. But a blind M2 hole in the front holds nothing.

Now there are six, three a side, about 40 mm apart down each side:

| | native (x, y) | screw | head | thread in the cover |
|---|---|---|---|---|
| top corners | (62, ±32) | M2.5 × 20 | counterbored 3.5 into the plate's face, floor at z 16.0 | 4.0 |
| shoulders | (19.5, ±28.5) | M2.5 × 20 | counterbored 2.7 into the ring's shoulder (face 16.5) | 6.2 |
| rim, 130° from the block, r 30 | (−19.3, ±23.0) | M2.5 × 10 | counterbored 2.7 into the ring's face (8.5) | 4.2 |

Each spot was picked off a map of v63's front frame and back cover, by the eye project's own rule from its `c2_screws.py`:

- **The front:** solid from the split face up through the wood for 2.25 mm round the hole. Over the cover's register lip, the 1.15 mm rebate counts as solid.
- **The cover:** solid at least 5.8 mm down, for 2.25 mm round the pilot. That is 4.0 mm of thread and 1.8 mm behind the tip.
- **The pockets:** 1.5 mm of wood between any counterbore and a pocket.

**The rule has two readings, and the screws pass each differently.** "Solid for 2.25 mm round the hole" can mean 2.25 from the hole's axis, or 2.25 past the hole's edge. [docs/front-relief.md](docs/front-relief.md) checked both on the wooden front's own mesh.

- **From the axis (r 2.25).** This is how the eye project's own `c2_screws.py` reads it. **All six pass** once the eye's cover loses v63's old pilots. Against the cover as v63 draws it, the two top corners fail: v63's pilots at (59, ±32) break the ring at r 1.99.
- **Past the hole's edge** (r 3.85 round a Ø3.2 hole in the front, r 3.30 round the cover's Ø2.1 pilot). **Since the `through` step, the shoulders and the top corners pass.** The top corners had 3.73 and 3.72 of the 3.85 in the front while the plate overhung the frame with air under it; with the overhang through they have 4.14 and 5.11. The rim pair has 3.18 in the front and 3.03 of 3.30 in the cover.

Which reading is meant has not been settled. The mesh used for this check still has the Ø2.9 holes, so the tool checks the wood from r 1.6 outward as if it were drilled. The check on the built front was run on 2026-11-29 (see the next paragraph).

**The check on the built front.** `software/utilities/screw_map.py` was run on 2026-11-29 in a scratch copy, on `ref/eye_front_built.mesh.json`. It found the real Ø3.2 holes (r 1.58) and all six counterbores. Front solid out to r: top corners 3.73 and 3.72, shoulders 5.74, rim 3.18. That is the same split as above. Read from the axis, all six pass. Read past the hole's edge, only the shoulders pass. Source: [docs/pass7/BUILT.md](docs/pass7/BUILT.md), "As-built check". Rerun after the `through` step on the new built mesh: top corners 4.14 and 5.11, shoulders 5.74, rim 3.18; so read past the hole's edge, only the rim pair fails now.

Why each pair is where it is:

- **The top corners** are 3 mm higher than v63's, clear of the moons. The moons came down to make room for them. Their centres are at x 44.0 now.
- **The shoulders** are v63's neck pair, 6.5 mm lower and off the plate. v63's counterbores broke the plate's edge by 0.05 mm, and wherever the bigger star put the moons, one pair or the other was under a horn. Each is 1.4 mm below the plate's step.
- **The rim pair** sits 15° from each of the back plate's screws (at 115° and 145°), which come into the same cover from behind. The cover is solid there from 0 to −12.9. At r 30 the counterbore misses both the opening's chamfer, which is inside r 26.6, and the rim's outer edge at r 33.7.

**The cover needs six new pilots**, Ø2.1, shown as the red markers, and loses v63's four. That is the eye project's change. Until the cover is redrawn, a printed v63 cover's old pilots at (59, ±32) sit 3 mm from the new ones at (62, ±32), with 0.9 mm of PC between.

The heads are counterbored, as v63's were. Kai's "countersink the bolts" is still open in the backlog. Near the rim's edge, a countersink in wood would split it sooner than a counterbore would.

### The printed pivot block

**What Kai asked.** On 2026-11-26 he said the pivot where the eye sits should be "completely printed rather than half printed, half machined." He meant the pivot bores. The pitch axle's bore at the brow end sits half in the front, which is machined (oak here), and half in the printed cover. The sixth pass had misread it as a line about the ring and had filed it as a question. [docs/eye-pivot.md](docs/eye-pivot.md) has the work, and [docs/pass7/README.md](docs/pass7/README.md) has the correction.

Only two things touch wood: the left stub's journal, and the M3 bolt that the stub turns on. The others are printed already.

**What was built.** `eye_pivot_block (PROPOSAL)` is a printed block that rises through the joint round the M3, so the bolt threads into plastic all round for 3.7 mm. In v63 it was 1.3 mm at 280° and then 2.4 mm at 180°. The block is a box 4.05 either side of the middle and 4.2 tall, with a neck out to the journal's end wall. **Its two inboard corners are rounded R1.5**, because the 1/8 in cutter leaves R1.59 in the wooden pocket's inside corners, and a square block would have sat 0.23 mm inside the wood the cutter leaves. The block is 131.7 mm³ as designed. It is drawn here less the cover as it stands, so it shows what the cover gains: 121.6 mm³.

The wooden front gets two pockets for it, cut from the back with the 1/8 in cutter: one for the block, open through the brow tip, and one relief over the journal, so no wood touches the stub. Together they take out 179.6 mm³.

**Why not a screwed cap.** A cap needs two M2 screws beside the bore. They need 6.2 mm of room along the axle, and there is 5.3.

**What it costs.**
- The brow tip's end face shows printed cover up to 4.2 mm tall across 8.1 mm, under 1.85 mm of oak.
- The wood no longer cradles the stub while the eye is put together. The stub is held toward the face only by its M3. **Kai has been asked whether that is all right.**
- The eye's cover is linked and cannot be edited here, so the block stands in for cover material. What the eye project would change is listed in `cover_changes` in `eye_pivot.json`.

**Not checked:** how well the M3 pulls out of the printed plastic; the pocket on the real cutter, which may cut a little over or under 3.175 mm; the eye project's own sweep and gaze tools; the assembly with real parts. The check in Fusion found no interference between the block and anything.

### Where the stones go

[`software/utilities/crest_layout.py`](software/utilities/crest_layout.py) places them and draws the plate.

- **The star** stands point up on the centreline. Its pocket starts at x 25.5. The lowest it could go and stay wholly on the flat is x 24.0, so it is 1.5 mm higher than that on purpose (see above). The 4.4 mm of wood that used to lie between its pocket and the eye's opening was measured before the star went up and the opening was cut wider. The new figure has not been measured.
- **Each moon** is turned to cup the star and slid in until 1.5 mm of wood is left between the two pockets.
- **The top screws** decide how high the moons can go.

Cupped, a moon's horns point inward and its back bulges outward, so the plate stays narrow. Any other way round, a moon either lands on a screw or makes the plate much wider.

The sizes are from the two test plates (`../test_plate/`):

- **The star** is its trace at **1.07×**, the smallest of the three sizes on the second plate and the one that fit (2026-11-27). Its pocket is 41.2 across and 39.4 tall.
- **The green moon** is smoothed outward, so the red velvet showing through its edge in the photo no longer makes bumps in the wall ([`docs/crest-smoothing.md`](docs/crest-smoothing.md)). Its pocket reaches 1.0 mm past each horn tip, so the horns go all the way in. Kai said the plaque's moons were best, and this is the plaque's pocket.
- **The white moon** is unchanged.

| | centre (x, y) | turned from as photographed | pocket deep | floor at z | stands proud |
|---|---|---|---|---|---|
| star | (45.2, 0) | 0° | 3.57 | 15.93 | 6.63 |
| green moon, wearer's left | (44.0, −25.25) | −10° | 2.68 | 16.82 | 4.97 |
| white moon, wearer's right | (44.0, +27.5) | +90° | 2.03 | 17.47 | 3.77 |

The centres and turns are from `crest_layout.json`. The depths and floors did not change. Each pocket is the stone's outline with 0.6 mm clearance all round; the star is cut 2% over as well. The depth is 0.35 of the stone's thickness, the eye project's rule for its printed holders.

The distances from each pocket to the next pocket, and to the wood under the star, were measured on the sixth pass's layout and have not been measured again. The nearest counterbore to a pocket is 2.11 mm (at the top corner on the white moon's side) and 3.05 mm (the green moon's side). Those two figures are as built: the 2026-11-29 check on the built front gives the same numbers. The pocket designs themselves were still made on the sixth pass's mesh.

The moons are **turned, never mirrored**. These stones have one polished face and a flat back, and a pocket cut from a mirrored outline fits a stone that does not exist. A trace is (right, up) as photographed. The eye's native y runs to the *left* of a picture taken from the front, and `place()` in the tool is the one place that is accounted for.

**A 1/8 in cutter could cut all three pockets** on the sixth pass's layout. It has not been checked on the new one.

### What has not been done

- **The as-built check is in, except the fine pass.** The three offline tools (`software/utilities/screw_map.py`, `software/utilities/eye_pivot.py`, `software/utilities/front_relief.py`) were run on 2026-11-29 in a scratch copy on `ref/eye_front_built.mesh.json`. They found the real Ø3.2 holes. With the 1/8 in cutter alone, the only leftover wood inside a clearance is 0.35 and 0.36 mm at the upper lid's trough at the brow end, 0.04 mm³ in all. The corn bit leaves nothing. The 0.02 mm fine pass could not run on a built front, because it checks reliefs the tool has just designed and a built front needs none. So the 0.02 mm figures still come from the model of the front. Full numbers are in [docs/pass7/BUILT.md](docs/pass7/BUILT.md). Do not run `front_relief.py` or `eye_pivot.py` in place against a built front. Each rewrites its own JSON, and on a front that already has its reliefs it would write an empty design. The designs were made on `ref/eye_front_one_piece.mesh.json`, which is **still the sixth pass's front** (old star, Ø2.9 holes). The next rebuild will replace it.
- **The Fusion `check` is clean,** for every part the seventh pass rebuilt. **The eye project's own checks** have not been run on this shape: assembly order, lids, gaze, clearances, undercut columns. Inside, the part is v63's frame, apart from the filled pads, the plugs, the reliefs and the pivot pockets.
- **Nothing has been cut in oak.** No stone has been tried in wood. The pockets fit in PLA, printed at 0.2 mm layers. A pocket milled in an offcut would check the cutter rather than the stones. The 0.8 mm wall, the 1.0 mm fin and the 1.2 mm edge are judgements for oak. An offcut would settle those too.
- **The relief repair was not checked by a second agent.**
- **How the stones are held** is not designed. The pockets locate them.
- **The pivot:** Kai's line is understood now (see "The printed pivot block"), but the eye's cover has not been redrawn. His question about the brow tip is open.
- **The lid troughs at the brow end** leave about 0.23 and 0.30 mm where 0.4 was asked. The decision is the eye project's.
- **The six screws, read strictly:** since the `through` step only the rim pair fails (see "The screws").
- **The thinner cover and hatch loop** the eye was being reworked for are not in v63, so they are not in the copy.
- **CAM for the front: none yet.** [docs/front-milling.md](docs/front-milling.md) is the plan. The oak is also short. The one 89.9 × 20.2 block is the pendant's. The front needs a second length of at least 120 mm, and there is only 0.5 to 0.8 mm to face off.
- **For the eye project and for CAM:** [`step/eye_front_proposal.step`](step/eye_front_proposal.step), in the eye's native frame, written again by the `frontstep` stage on 2026-11-29. `step/eye_front_plate_proposal.step` is the fourth pass's one-part plate and is out of date.
- **What the eye project would have to change** is now: the front as one wooden piece, six screws and their pilots, the back plate's four pilots, the pivot block and the cover changes in `eye_pivot.json`. `docs/request-to-eye-session.md` predates all of this.

**The check:** `check` on every part this pass rebuilt, against all the solids in the document, finds no interference (see "What was checked").

## The star and the moons

Kai, 2026-11-25: the star and the moon sit on the motor part of the eye, with
not much of a holder, and they are **not lit** — only the four tumbled stones
get an LED.

`star_and_moons` is the three stones themselves: each one's traced outline,
at its own thickness (star 10.2, green moon 7.65, white moon 5.8), sitting on
its pocket floor. The top edges are rounded off for the picture and for no
other reason — 1.5 mm on the star, and a few tenths on the moons, because a
crescent's horns are too narrow to take more.

The real stones, from the eye project's photographs, are a pale banded agate
star, a clear quartz moon (the "white" one, which is nearly a disc with a
shallow bite) and a pale green crescent. They are shown yellow, white and
green so that they can be told apart.

## Looks and materials

Before this pass every linked part was Fusion's default satin steel, which is
most of why the model did not read as the object.

| | shown as | material, for weight |
|---|---|---|
| arms | satin aluminium | Aluminum 6061 (6082 is not in Fusion's library; same density) |
| the eye's front (one piece), hub covers, LED covers, the band's wooden covers | oak | Oak, White — on the parts built here |
| saddle, back plate, pivot block, ear caps, cradles | matte black or white plastic | PLA, 1.24 g/cm³ |
| star, moons, tumbled stones | translucent, coloured | Quartz, 2.65 g/cm³ |
| the band, its arms and pods, the pendant | matte black plastic | theirs: not set from here |
| the eye, apart from its plate and eyeball | matte black plastic | theirs |
| eyeball, iris, pupil | white, blue, black | PLA |

`PLA` and `Quartz` are made by the script, because Fusion's libraries have
neither. Oak is there so that wood reads apart from black plastic; no wood has
been chosen.

**Why two parts of the eye are copies.** A linked part can be given a look
from the master in exactly one way that stays in the master: on its
*occurrence*. Set it on a linked *body* and Fusion writes it into the other
document's data instead. The band and the pendant are built as one component
per part, so each part takes its own look as an override here. The eye is
thirty bodies in a single component, so it takes one look for the lot — black
— and the two things that cannot be black, its front plate and its eyeball,
are copied into this document and the originals hidden. If the eye's document
is ever given appearances of its own, `LINK_LOOKS` loses its eye line and the
eyeball copy goes.

Everything built here weighed about 228 g as drawn on the sixth pass, with the wooden front at 43.5 g (it was 54 g of PLA and 11.5 g of oak as two parts) and the four arms at 35 g. **The front is 47.7 g now** (43.3 before the `through` and `smooth` steps). The total has not been added up again. The cups, the engraving, the lower saddle roof and the pivot block have all changed since 228 g, and the arms have not been weighed again.

## Settings that are picks

Each is one line to undo in `fusion_master.py`, or in `software/utilities/crest_layout.py` for `STAR_X0`.

| setting | value | what it does |
|---|---|---|
| `OPENING_RELIEF` | True | cuts the eye's opening 0.70 mm bigger all round, so its wooden edge is at least 1.23 mm and not a knife |
| `FRONT_SCREW_CLR_R` | 1.6 | Ø3.2 holes, which the 1/8 in cutter drills from one side. Ø2.9 needed a cutter that does not exist at that depth |
| `STAR_X0` | 25.5 | the star 1.5 mm up, off the thin rim |
| `ENGRAVING` | "A" | "" goes back to the generated pattern |
| `STONE_TAPER`, `STONE_STEP` | 7.0, 0.88 | the reference stones only. Green took 3.5°, yellow and pink 7°, gray is stepped |

## What was checked

| | | |
|---|---|---|
| solids against solids | `stage('check')` | **nothing built here interferes with anything** — on 2026-11-26, 33 of this script's bodies against all 62 solids in the document, including every body of the eye and the band. The first run with 4 mm arms reported 0.09 mm³ between each straight arm and the saddle: the ray starts to swing half a millimetre before its tab ends and stood 0.1 mm above the recess there. It had always done so; at 2 mm thick the overlap was under the check's 0.05 mm³ threshold. The last millimetre of each recess is opened by 0.3 mm now. One pair is reported: the front plate against the eye's own `Gimbal ring :: Fins (snap off)`, 0.53 mm³. It is in v63 and in the copy before anything was changed. **2026-11-27**, the one-piece front, the star and moons and the yellow cradle against everything: the same fins and nothing else. A first build had 1.86 mm³ against the back cover, where v63's old screw holes were plugged too wide and reached the cover's register lip; the plugs are stepped now. |
| solids against solids, **2026-11-29** | `stage('check')` | every part the seventh pass rebuilt, against all 61 or 62 solids: **no interference.** Those parts are the saddle, back plate, four arms, four stones, two hub covers, the front, the pivot block, and the star and moons. The front's old 0.53 mm³ overlap with the gimbal ring's snap-off fins is gone, because the pivot pocket took that wood. One clash was found and fixed on the way: the gray stone's reference body came out straight and cut 5.47 mm³ into its own prongs. It is stepped now. |
| the headband's meshes, **2026-11-29** | `stage('meshcheck')` | **4032 vertices of the linked `pod_bias` are inside the new saddle, and that is the expected result.** The linked headband is still v8, whose centre pod has the 1.0 mm boss that the saddle's roof now sits where. Every other mesh: 0. It clears when the headband's Fusion document carries the new pod and is saved. That needs Kai's word. **2026-12-01: done; 0 mesh vertices inside, with the A covers and the `_petg_dry` arms.** |
| the reliefs, the opening and the pivot block | offline, `software/utilities/front_relief.py`, `software/utilities/eye_pivot.py` | on the designed front, not the built one: every column still one run of wood; servo clearances as under "What wants care"; the block 0.276 mm from the wood on the voxel grid (0.3 true). The same tools were run on the as-built front on 2026-11-29: see "As-built check" in pass7/BUILT.md. The 0.02 mm fine pass could not run there. |
| the front mills from two sides | offline, from the front's own mesh | every column through it is one run of wood (nine single grid cells on vertical walls are the mesh); 13.7 mm deep from the front, 16.16 from the back (from docs/front-milling.md, measured before the reliefs and holes were built) |
| the screws | offline, from v63's front frame and back cover meshes | each of the six has solid front and cover for 2.25 mm round it and 4 mm or more of thread, by the eye project's own rule |
| the pockets and the plate | offline, `software/utilities/crest_layout.py` | each stone inside its pocket with 0.5 mm or more all round; no screw under a pocket; lands and rims as in the tables above; the plate nowhere inside the frame's own outline |
| the engraving (the generated pattern) | offline, `software/utilities/engrave_check.py` | no figure crosses itself, touches another (0.14 mm at the closest) or comes within 0.7 mm of the ray's edge; in Fusion each of the 76 figures came out as exactly one profile. Design A is read from `design_A.json`, which has its own checks (`engravings/design_A_check.png`). |
| the headband's meshes, 2026-11-26 | `stage('meshcheck')` | **0 vertices** inside any of this script's parts. The spring arms and wooden covers are meshes in the headband document and cannot be boolean-tested, so this asks whether any of their vertices is inside a solid here. |
| rays to the headband | offline, from `assembly_preview.stl` | the diagonal rays pass 14.7 mm (centreline) from the nearest band part, the temple cover's top corner. Measured before the rays were widened by a millimetre; the centreline has not moved. |
| eye to the head | offline, from `c2/shell/*.stl` | before the seventh pass: 11.4 mm at the foot of the board hatch. After it: about 8 mm (7.94 by the tool in `docs/eye-back.md`, which read 11.04 for the old position). The meshes may not include the strap loop. |
| timeline | `stage('finish')` | no warnings or errors, on the sixth pass. The seventh pass's list of stages run does not include `finish` or `views`. |

The spring arms are shown **as printed**, splayed off the face, exactly as in
the headband document. Bent to fit they move toward the skin, away from
everything here.

## What is only shown

- **The pendant** hangs roughly where a pendant hangs. `PENDANT_Y`,
  `PENDANT_Z`. Not a fitted position.
- **The ear caps** are parked roughly at the earlobes. `EAR_POS`. They are STEP
  imports written from `ear_cap.py`'s own builders into `step/`, because that
  script only exports STL. The STEPs were rewritten on 2026-12-01 with the
  taper reversed, the tail now the thick end (`../ear_cap/README.md`), and
  re-imported the same evening ("Ear caps (2026-12-01)", above; R is the left
  STEP mirrored).
- **The head** is the band's own ellipse shrunk by `crown_scale` with height.
  It is the model the band is drawn on, not a scan of anyone.
- **The star and the moons** are flat-topped prisms of the stones' outlines.
  The real ones are domed.
- **The eyeball's blue iris** is a colour picked so that it reads as an eye.
- **The wings** are built in `../wings/` (her "4646 Geared Swing", both sides) and imported whole by
  `stage('wings', 0..3)`.
