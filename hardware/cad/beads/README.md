# Tarot necklace beads: keyed test pair

Keyed aluminium beads for the BC-EYE pendant necklace, turned and milled on the
Makera Z1 4th axis from 10 mm OD x 4 mm ID tube. This folder starts with **two
test beads that key into each other**, plus the other moon phases, the three
facet spacers and the end cap, which came out of the same parameters for free.
Suns and the Wheel of Fortune are not modelled (see the last section).

The decisions this builds on are in [docs/handoff-2026-11-26.md](docs/handoff-2026-11-26.md),
kept verbatim. Where this model disagrees with it, the disagreement is written
down below, not quietly fixed.

![test pair, front and side, mated and apart](preview-test-pair.png)

## Files

| File | What it is |
|---|---|
| `beads.py` | Parametric build123d generator. Parameters at the top. Builds, runs the check, writes everything below. |
| `check-output.txt` | What the check printed on the last build. |
| `step/moon_quarter_right.step`, `step/facet_6.step` | **The test pair**, each bead on its own, bead axis along X. |
| `step/test_pair_as_cut.step` | Both test beads where they sit in the tube, kerf open between them. |
| `step/test_pair_mated.step` | Both test beads pushed together, kerf closed. |
| `step/moon_full.step`, `moon_{gibbous,quarter,crescent}_{right,left}.step` | The other moon phases. `right`/`left` is which side is lit as a viewer sees it. |
| `step/facet_{6,5,4}.step` | Hex, pentagon, square spacers. |
| `step/endcap.step` | Keyed at the bottom, plain at the top. |
| `stl/` | The same shapes as STL, for looking at. |
| `preview-test-pair.png` | The picture above, rendered by `beads.py` with PIL. |
| `docs/handoff-2026-11-26.md` | The handoff, verbatim. |

## Run

```bash
cd hardware/cad/beads
~/.local/share/crown-cad/bin/python -I beads.py          # everything, ~7 s
~/.local/share/crown-cad/bin/python -I beads.py --pair   # test pair only
```

The check runs on every build. To see the test pair cut with a different
cutter, change `CUTTER_D` and run again; the check also reports 0.8, 1.0 and
2.0 mm every time regardless.

## What the check printed

Cutter 1.0 mm, test pair `moon_quarter_right` + `facet_6`:

| Check | Result |
|---|---|
| Overlap, mated at nominal (kerf closed, no rotation) | 0.000000 mm³: no clash |
| Overlap, as cut | 0.000000 mm³ |
| Moon: overall length / mated pitch | 14.50 / 13.00 mm |
| Hex spacer: overall length / mated pitch | 10.50 / 9.00 mm |
| Mated pair length | 23.50 mm |
| Thinnest wall, both beads | 1.25 mm, at the neck (6.5 OD over the 4 mm bore) |
| Tube used by the pair, three kerfs | 26.50 mm |
| Same, plus 15 mm chuck grip and 10 mm at the tailstock (assumed) | 51.50 mm |

Rotational play of the key:

| Cutter | Seated (kerf closed) | Lifted (tab sides meet) | Pair tube, three kerfs |
|---:|---:|---:|---:|
| 0.8 mm | ±7.16° | ±14.14° | 25.90 mm |
| 1.0 mm | ±8.95° | ±17.70° | 26.50 mm |
| 2.0 mm | ±18.06° | ±35.84° | 29.50 mm |

Every other bead was also built and checked as a single valid solid. Thinnest
wall on all of them is the 1.25 mm neck; the next thinnest is the square
spacer's flats at 1.46 mm. The shadow side of every moon is 2.0 mm thick.

### Why the play is bigger than the handoff's ±5–6°

The handoff's figure is what a 1 mm kerf gives at the **10 mm OD**:
atan(0.5 / 5) = 5.7°. But the key lives in the **neck**, at 3.25 mm radius,
and the same 0.5 mm of clearance subtends more angle there: atan(0.5 / 3.25)
= 8.7°, which is what the solid check found (8.95°, measured as first touch).

"Seated" is the play with the stack held together by the end cap. The tab tip
is sharp (a round cutter cannot round a convex corner), and the notch root it
sits in carries the cutter radius, so as the bead turns the tip meets that
fillet after half the kerf width. Push past it and the tip rides up the fillet
and cams the beads apart; the hard stop is the two tab sides meeting, at twice
the angle ("lifted"). So the handoff's "round the tab corners so they don't
bind" is a trade: breaking the tip corners by about the cutter radius removes
the cam but lets the bead swing all the way to the lifted figure.

To pull the play back toward the handoff's number: a bigger neck (7.0 mm gives
about ±8.1°), a smaller cutter (0.8 mm, ±7.2°), or both.

## What the geometry is, and what was decided here

| Thing | Decision | Why |
|---|---|---|
| Test pair | Quarter moon (lit on the viewer's right) + hex spacer | The quarter has the most shadow *and* the most lit surface on its face, so it is the bead for trying several shadow stepovers side by side and the bright finish at once. The hex tests a flat-sided bead keyed to a round one, and it keeps a flat square to the front, so a wrong key angle shows instantly. All keys are identical, so the pair need not be real neighbours, and both beads stay usable in the necklace. |
| Bead axis | Along X | The Z1 4th axis is an A axis, rotation about X, and the module runs along the machine's X (see "Before cutting"). |
| Which way is up | +X runs up the strand, away from the pendant; the moon's face is +Z | The stepped key is not reversible: a bead flipped end for end does not mate. So the key fixes the stringing direction, and with it which side of a moon a viewer sees as lit (viewer's right is -Y). |
| Key position | The two axial slots are at the sides (90° from the face); the front half is parted at one position, the back half 1.5 mm further along | From the front each joint reads as one straight parting line round the neck; the step is on the silhouette. `KEY_ANGLE` moves it. |
| Kerf | The exact swept volume of a round cutter with its axis radial: two half rings with a rectangular section, two axial slots, a cutter cylinder at each corner | That is what the cutter leaves, so the inside corners carry the cutter radius and the check is honest about play. |
| Lengths | The handoff's lengths (13, 9, 6 mm) are the **mated pitch**; each bead is 1.5 mm longer overall because of its tab | That is the number that adds up along the strand. |
| Necks | Every bead end, moon or not, is a 6.5 mm neck, so all keys are the same | A key needs the same section on both sides of the cut. On the moon the shortest neck run is 1.95 mm (handoff: 1.5–2); on the spacers it is `NECK_MIN` = 1.5 mm. |
| Moon phase | One parameter: a sun direction. Shadow = the half of the ball facing away from it, cut 1 mm deeper. Full 0°, gibbous 45°, quarter 90°, crescent 135° | Seen from the front this draws a true moon terminator (straight for the quarter, curved for the others), and the terminator shoulder is always a plane through the axis, which is what a 4th axis cuts most easily. Every moon therefore has the same volume, 406 mm³. |
| Back of the moons | Shadowed where the physics says, so the full moon's whole back is the deep side | The back is against the chest and never seen. If cutting it is a waste of machine time, the shadow can be limited to the front; that is a small change in `moon()`. |
| Facets | Corners at 9.8 mm, 0.1 mm inside the tube, one flat square to the front | No corner is left as raw tube surface; the flat to the front is the "indexed" part. |
| End cap | 6 mm, keyed at the bottom, plain at the top, full 10 mm OD above a neck | Simplest stop that keys into the square below it. |

## Before cutting

### Tools: what the handoff assumes, and what is in the library

The Z1 here has only the integrated 1/8" (3.175 mm) collet (`~/.claude/skills/opencamlib-cam/carvera-z1/docs/handoff.md`).

| Handoff tool | Owned? | Nearest owned (library T#) | What it does to the design |
|---|---|---|---|
| 3 mm single flute, roughing ball, necks, facets | **Yes, near enough** | T1 Makera Spiral O 3.175 1F metal | Same job. The neck groove between two balls is 5.95–6.4 mm long (two neck runs plus the kerf), so the 3.175 cutter fits. Makera's own aluminium preset: 12000 RPM, 500 mm/min, 0.2 mm stepdown. |
| 1 mm 2-flute ball end, moon shadows | **Yes, effectively** | T14 tapered ball nose R0.5, 2F | Same R0.5 tip, so the same scallop for the same stepover: 0.05 mm stepover leaves 0.0006 mm (bright), 0.3 mm leaves 0.023 mm, 0.5 mm leaves 0.067 mm, 0.7 mm leaves 0.14 mm. The taper makes it stiffer than a straight 1 mm ball. Library preset 12000 RPM, 290 mm/min. |
| 0.8–1 mm end mill, the parting/key cut | **No** | Only the corn cob PCB bits T4 (0.8) and T5 (1.0), which both handoffs say not to use in aluminium. The smallest real metal cutters are T16 (2.0 x 10, 1F) and T15 (2.0 x 12, 2F up-cut) | With a 2 mm cutter: kerf 2 mm, seated play ±18°, lifted ±36°, a 2 mm gap at the sides of every joint instead of 1 mm, the root fillet R1 swallows most of the 1.5 mm tab flank, and the pair costs 3 mm more tube. The geometry still mates cleanly (checked). |

**Worth buying:** one or two 1.0 mm carbide end mills for aluminium, 1/8"
shank, single flute if available, with at least 4 mm of flute or reach (the cut
is 3.1 mm deep through the wall plus a little past the bore). This is the only
tool the design actually lacks. Price not looked up.

**For the test pair right now** there are two honest options, and it is your
call:

1. Wait for the 1 mm cutter, so the test pair tests the real key.
2. Set `CUTTER_D = 2.0`, re-run, and cut the test pair with T16. It tests the
   whole flow (turning, moon finish, shadow stepovers, parting on a mandrel)
   but the key will be twice as sloppy as the final one.

A corn cob 1.0 might survive two kerfs at the library's slow aluminium preset
(290 mm/min, 0.07 mm stepdown, about 45 passes per kerf), but both handoffs say
they clog and snap in aluminium, so it is not recommended.

The 30° engraver (T2) or the 90° chamfer bit (T3) could break the bore edges on
the machine instead of the hand countersink, if that turns out tedious.

### Holding the tube, and parting through to the bore

- **Use a mandrel through the bore.** A kerf that goes right through the wall
  frees the bead the moment both its kerfs are cut. On a mandrel it stays
  captive, and the parted beads stay keyed together on it. It also stops the
  3 mm wall crushing in the chuck.
- **The mandrel will get nicked.** The circumferential cuts only need the
  cutter tip at the 2.0 mm bore radius, but at the axial slots and corners the
  flat tip has to reach about 1.94 mm (1 mm cutter) or 1.73 mm (2 mm cutter)
  to clear the curved bore completely. So the mandrel is sacrificial: a 4 mm
  brass rod, acetal rod or hardwood dowel, replaced when it gets chewed. Not a
  hardened pin.
- **No probe, so what replaces "probe once":** every feature of a bead, its
  shape and both keys, is cut in the same setup, so the A-axis zero is
  arbitrary and never has to match between setups; any two beads key because
  the key is the same shape relative to the moon face on every bead. Each
  setup needs one manual touch-off: X on the tube end (jog with the camera, or
  a paper feeler), and Z on top of the tube with a paper feeler, taking the
  axis height as that minus half the measured tube OD. Y comes from where the
  module's centreline sits; I did not find how Makera locate it without a
  probe (open item).

### The 4th axis (what it accepts)

| Fact | Value | Source |
|---|---|---|
| Product | Makera Z1 4th Axis Module, USD 299, 1.78 kg shipping weight | global.makera.com products JSON for `makera-z1-4th-axis-module` |
| Work envelope | 80 mm diameter x 150 mm length | makera.com product page (via search), CNX Software review (2026-09-01), Overclock3D review |
| Axis | "A axis"; while it rotates the spindle moves in X and Z, so the axis runs along machine X | CNX Software review |
| Chuck | **Conflicting.** CNX: "self-centering 3-jaw chuck". Makera's blog on a TechyDIY video: "a reversible four-jaw chuck". Makera also sell a separate 4-jaw chuck, so the 3-jaw may be the kit and the 4-jaw an extra | CNX review; makera.com blog `makera-z1-4th-axis-demo-rotary-3d-carving-indexed-milling` |
| Chuck clamping range (smallest stock) | **Not found** | - |
| Tailstock | Adjustable centre (CNX); "live center" (Makera blog) | as above |
| Distance chuck to tailstock | **Not found**; the 150 mm work length is the only figure | - |

Do not use the Carvera (92 x 240 mm) or Carvera Air (92 x 200 mm) module
figures; they are different products.

Things the repo does not record: whether Kai owns the module, and the Fusion
machine definition `~/.claude/skills/opencamlib-cam/carvera-z1/Carvera Z1.mch` is 3-axis only. It needs an A axis
before Fusion will post a 4th-axis toolpath, and whether the installed Makera
post handles A was not checked.

### Stock

Kai has 60 cm of tube. With 150 mm of work length and an assumed 15 mm grip
and 10 mm at the tailstock, one setup can hold up to about 125 mm of beads; the
handoff's 80–100 mm per setup is comfortably inside that. The test pair uses
26.5 mm of tube, about 51.5 mm with its grip and tailstock ends. The full set
of 19 at these pitches is about 203 mm mated, about 222 mm with a 1 mm kerf
each, roughly 300 mm with three setups' worth of grip and tailstock waste.
Test pair plus a full run is about 350 mm, leaving about 250 mm for re-tests
and spare moons.

### Bore and wires

The bore is 4.0 mm and the pendant README assumes each wire bundle is about
3.6 mm, so 0.2 mm a side. Deburr the bore ends and the kerf edges inside the
bore, or the bundle will snag on 9 beads in a row. The beads go on before the
wires are terminated at the crown end.

### Wooden spacers

Kai's words: "We can put spaces in as wooden." Allowed. A wooden spacer would
be cut the same way from a 10 mm dowel with a 4 mm hole, using the same key.
The 1.25 mm neck wall is thin for wood; with the grain along the axis the tab
is along the grain, which helps, but expect to try it. Not modelled separately:
the facet spacer STEP files are the shape.

## Not modelled: suns and the Wheel of Fortune

Kai is less sure of these ("I don't quite get the vision with those"). What
they look like is his taste, so they stay open. Two facts for whoever designs
them:

- They key like everything else: a 6.5 mm neck at each keyed end.
- The handoff puts the Wheel "where both wires meet the pendant". The pendant's
  cord exits are two 3.6 mm slots 22 mm apart, each with its own bundle, and a
  4 mm bore takes one bundle, not two. A single Wheel bead on both strands
  needs a different bore arrangement, or the Wheel goes on one strand only, or
  becomes two beads.

## Open

- [ ] Buy a 1 mm aluminium end mill, or decide to test with the 2 mm (`CUTTER_D = 2.0`).
- [ ] Is the play acceptable? ±9° seated with 1 mm at a 6.5 neck. Bigger neck or 0.8 mm cutter to tighten.
- [ ] Which strand is "the left" for waxing: wearer's left or viewer's left. Files are named by lit side as seen, so either works.
- [ ] Shadow on the back of the moons, or front only.
- [ ] 4th axis: chuck type and smallest clamping diameter, how the centreline is found without a probe, A axis in the Fusion machine definition.
- [ ] Sun and Wheel design, and how the Wheel takes two bundles.
