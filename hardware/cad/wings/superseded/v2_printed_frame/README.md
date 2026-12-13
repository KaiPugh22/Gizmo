# The wing

Her "4646 Geared Swing", finished and fitted to the crown. The wing folds out at the right side of the head. Her
turntable spins it in, forward and across the front of the eye, and then the blades go up and fan out over it (Kai,
2026-12-09: "the turntable's meant to be spinning in from the side, and then the arms go up and fan out").

Start with `docs/wing-sequence.png` (folded, spinning in, across the eye, spread), then the four views of each pose in `docs/` and `check.json`. What her file held and what it lacked is in
[docs/her-design.md](docs/her-design.md).

**Nothing here is printed, cut or committed, and nothing was saved in Fusion.** Her design is open in an unsaved
Fusion document named "Untitled". The master and the headband were not touched.

## How it moves

1. **Folded (rest).** The wing lies out at the side of the head, its blades folded together and pointing outward and
   down. It sits below the right sun-ray and its green stone, outside the under-eye electrode arm.
2. **Spin in.** Her turntable turns 165°. Her 24T pinion turns her half gear 1:1, so that is 165° of servo. The wing
   swings forward (pointing straight ahead halfway) and round until it lies across the front of the eye. The
   turntable leans out 16°, so the wing also rises as it comes in.
3. **Up and fan out.** Her 16T pinion runs her rack 12 mm (85.94° of servo). Her cam cassette slides, its three
   slots turn the blades on their followers, and the fan opens: the leading blade rises 47.6° and the middle 26.9°,
   and the lower one drops 8.8°. Spread, the three blades lie across the eye from the lower right to the top.

Folding reverses it: fan closed first, then spin out.

### What drives it

| Stage | Servo | Gearing | Travel |
|---|---|---|---|
| Spin in (turntable) | MG90S under her leaf | her 24T module 1 pinion on her 24T-equivalent 180° half gear, **1:1** (opposite) | 165° of servo = 165° of swing; 7.5° of tooth margin left at each end of her 180° |
| Fan out | MG90S on her frame, where her "MF90" envelope was | her 16T module 1 pinion on her module 1 rack | **85.94° of servo = 12 mm** = folded to spread |

These are the two wing channels the BC-EYE board already has (J22 pins 1 to 6). The order is the firmware's job:
spin in, then fan out; fold, then spin out. `software/firmware/bc_eye/src/config.h` still holds placeholder angles
(`WING_REST_DEG`, `WING_OPEN_DEG`) for a different wing and needs editing for this one (not done here).

**The cam profile is hers, unchanged.** Each slot is the path of its follower under a linear law (rib angle linear in
cassette travel: −47.55°, −26.87° and +8.83° over 12 mm). Over the whole travel the follower's centre stays on the
slot's centreline to within 0.018 mm (`check.json`, `follower_paths`). A 3 mm dowel in her 3.5 mm slot runs with
0.25 mm each side.

At rest the turntable's 16° lean puts the folded wing near its lowest point, so it needs little holding.

## Where it goes (the reading of "under the eye and its stone")

**The reading:** the wing's working position is under the eye and across the eye's lower half: the blade pivot sits
just below and to the right of the eye front (crown x 52, z −36, 35 mm in front of the eye's face). The eye's stones
(star and moons) are above the eyeball, so "below the eye stone" is below the whole eye front. From there it spins in
from the side and fans up over the eye. Its base sits beside the right cheek, under the right hub cover and the green
stone. It was placed by a search over position and lean, swept against the master, coverage and the wearer's view
(`wings.json`, `placement`):

| | |
|---|---|
| turntable axis | crown (75.1, 134.0, −42.6), leaning out 16° (direction 0.276, 0, 0.961) |
| blade pivot, wing across the eye | crown (52, 176, −36) |
| her turntable offsets | as drawn: 24 mm along the wing, 42 mm behind the blades |
| her base (leaf, 24T pinion, swing servo) | where she drew it. Every other angle round the turntable is crossed by the swinging frame. |

Spread, the three blades cover about 42% of the eye opening (the search's raster). Every other blade gap shows the
eye.

## What changed from her file

Kept as she drew them: the frame (foot, guide wall and T-slot, servo saddle, riser), the cam cassette (spine, key,
three cam plates, rack), both pinions, the half gear, the leaf, the blade pivot, the follower positions, the turntable
offsets, the 1:1 and 16T:rack ratios, the cam slots.

| Change | Why |
|---|---|
| **Blades a little bigger** (Kai: "make the blades a little bit bigger … keep the kind of essence"): beyond 10 mm from the pivot each is 1.2× as long and 1.35× as wide. Her tail, pivot hole and follower stay. | Coverage. Leading 127 → 148 mm, middle 90 → 104, lower 77 → 88; area +41%, +33%, +30% |
| Blades are **3.0 mm 6061 plate**; her integral pegs and root bosses removed; a **Ø3.2 bored hole** at each peg centre for a **3 × 6 steel dowel** (Loctite 648), standing 3.0 below the blade (her pegs stood 3.1) | A peg cannot come out of plate. Her 3.0 thickness kept. |
| Every inside corner of the blade outlines opened to **R 1.65** | The 3.175 compression bit. Her outlines have only very obtuse inside corners, so this moves them by under 0.01 mm² |
| **Pivot hardware**: M3 × 25 countersunk up through her foot (countersink added), printed spacers Ø5 (6.5, 3.8, 3.8 long), M3 nyloc on top | Nothing held the blades |
| 0.2 off her guide wall's face along the slide | Her spine sat on it with no clearance |
| Her servo saddle cut round the MG90S | Her envelope was a plain box the saddle ran through |
| Spline sockets in both pinions (Ø4.7 × 3.6, pressed on, plus the M2 horn screw hole) | So they fit the servos |
| **Turntable axle**: her sector's hub and her leaf's pivot bore opened to Ø4.1 for a 4 × 0.45 brass sleeve; M3 × 12 up through the sleeve into an M3 heat-set insert in the hub | Nothing held the sector to the leaf |
| Her leaf: 2 countersunk M3 holes for the mount; motor bore opened to Ø12.4 for the MG90S's boss | Mounting |

Her file's Scotch yoke and crank adapter were already hidden, and stay out.

## Parts

| Part | Material | File (step/ and stl/) | Size, mm |
|---|---|---|---|
| Leading, middle, lower blade | 6061, 3.0 plate | `blade_*` (flat, plate face z 0..3) | 148, 104, 88 long |
| Cam cassette (her spine, cam plates, rack) | PLA | `cassette` | |
| Frame (her foot, wall, saddle, riser) | PLA | `frame` | |
| Turntable (her half gear) | PLA | `sector` | |
| Her 24T and 16T pinions | PLA | `pinion24`, `pinion16` | |
| Her leaf | PLA | `leaf` | |
| Mount: foot under the leaf, strut, pad under the hub cover, swing-servo plate | PLA | `mount` (crown frame) | |
| Swing-servo cover | oak, milled | `cap_servo` | |
| Whole wing on the crown | | `wing_on_crown_{folded,in,spread}.step` | |

Sizes and volumes: `wings.json`.

### Fasteners and bought parts

| | Qty | Where |
|---|---|---|
| MG90S | 2 | swing (under the leaf) and fan (on the frame) |
| M3 × 25 countersunk + M3 nyloc | 1 | blade pivot |
| 3 × 6 steel dowel pin | 3 | blade followers (not in the parts on hand: buy, or cut from 3 mm rod) |
| M3 × 12 socket head + M3 heat-set insert | 1 | turntable axle, into her sector's hub |
| 4 × 0.45 brass tube, 6.8 long | 1 | turntable sleeve |
| M3 × 12 countersunk + M3 heat-set inserts | 2 | her leaf onto the mount's foot |
| M3 × 12 socket head | 2 | mount pad up into the right hub cover's underside |
| M2 × 12 (the servo's own tab screws, longer) | 2 | swing servo: down through the mount's plate and the tabs into the oak cover's rim |
| M2 horn screws (with the servos) | 2 | pinions onto the splines |

## Assembly

1. Press the dowels into the blades with Loctite 648, flush on top, 3.0 standing below.
2. Fit the cassette into the frame's T-slot (the key slides in from the end), and fit the fan servo into her saddle
   with her 16T pinion on its spline, meshed with the rack.
3. Stack the blades on the pivot screw: frame foot, 6.5 spacer, leading blade (dowel in the bottom cam plate),
   3.8 spacer, middle, 3.8 spacer, lower, nyloc snug, not tight. Run the fan servo to check all three open and close.
4. Melt an M3 insert into her sector's hub. Sleeve through her leaf, M3 × 12 up through the sleeve into the hub.
5. Put the swing servo under the leaf with her 24T pinion on its spline, meshed with the half gear with the wing
   folded and the servo at its folded end. Screw the plate, tabs and oak cover together.
6. Drill two Ø2.5 × 8 pilots in the right hub cover's underside at crown (44, 112) and (50, 111.5) (the pad is the
   drill guide). Screw the pad up with a 0.3 shim, then the leaf onto the foot.
7. Leads: the fan servo rides on the turntable. Leave a loop round the axle for the 165°.

## Mounting

The base hangs from the right hub cover's underside on a printed strut. Above that face the oak is 28–34 mm thick at
the two screws. The strut runs through the one free channel between the base and the hub cover. It was found by a
voxel search against everything the swing sweeps, the base's own parts, the master and the head. Its centreline stays
at least 4.8 mm from all of them, so its surface is about 1.8 mm clear.

## Checks (`check.json`; `wings_check.py`)

- **The mechanism against itself**, over the full cam travel: no clash. The blades run 0.7 mm clear of the cam plates
  and the followers 0.25 mm in their slots. The cassette has 0.2 on the guide, and the pivot hardware sits 0.10–0.15
  in its holes.
- **Everything that swings against the base**, over the whole motion: no clash. The only overlaps are the two
  intended spline press fits (`press_fits`).
- **Gears**: both mesh with no overlap at every pose: the turntable 0.16 mm backlash, the rack 0.15–0.26.
- **End stops**: the turntable's working range is 7.5° inside each end of her 180° of teeth. Stop it at the servo's
  end points. The fan's stops are the ends of her slots, reached at exactly 0 and 12 mm.
- **Against the crown**, 108 poses: the eye and its lids, the oak front, the CNC eye back (oak plate, cup, flat back
  plate, pitch seat), the four sun-rays and stones, both hub covers, the saddle, the band and its covers, every
  electrode arm (the under-eye pair included) and the head model. Least clearances: green stone 5.1 mm (fan servo,
  passing), sun-ray 5.4, saddle 4.2, flat back plate 4.3, under-eye arm 6.7 (the oak cover), head model 16.6. The pad
  seats on the hub cover with the designed 0.3.

## Open, and what it costs

- **The swing servo sits about at the wearer's eye level**, 20–50 mm in front of and just outboard of the right
  pupil (crown x 35–55, z −77 to −47). That comes with her base layout and stowing at the side. It blocks part of
  the right eye's lower outer view.
- **Spread, the lower blade crosses in front of the right eye** (down to z −67), so the wearer sees less while the
  wing is over the eye.
- The fan servo sits in her saddle, but its tabs are not yet screwed to anything. Add a plate as for the swing servo.
- Her teeth leave 7.5° at each end. If you want the full 180°, the half gear needs a few more teeth.
- No engraving on the oak cover. If you want one, depth-map images come first.
- `config.h` needs the two servos' angles and the order (above).
- The head model has no nose or brow. The parts in front of the face are checked against it only.
- `superseded/v1_hinge_across/` is the first version, a horizontal flip with the wing hanging at rest, made before
  Kai's "spinning in from the side". Kept for reference.

## Making it

```bash
~/.local/share/crown-cad/bin/python -I wings.py
~/.local/share/crown-cad/bin/python -I wings_check.py all
~/.local/share/crown-cad/bin/python -I wings_render.py
```

`wings_render.py` caches the master's meshes in `docs/.scene.npz`. `tools/` holds the renderer, the mesh reader and
the scene loader.
