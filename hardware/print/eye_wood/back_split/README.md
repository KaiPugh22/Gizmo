# The eye's back in two pieces: a wooden plate and a printed back (2026-12-06)

**Superseded the same day** by the master version, with the motors on oak, a printed cup holding the board flat on its lid, wire
channels and the fishing eye: `../../../cad/master/docs/eye-back-split.md`. Kept for the record.

Kai, 2026-12-06: "can you make a version of the I back that can be machined? Like, we talked about splitting it into
the back into two pieces and have one of them being machined and the other one not."

This is the split from `../../eye/NEXT.md`, points 9 and 14. There, a back piece about 20 mm thick was to be machined
from one offcut. A printed cover would carry the electronics, and M3 bolts would go into heat-set inserts. It is built
from **the crown master's eye**: the v63 bodies the master links (`../../../cad/master/ref/eye_v63_bodies.mesh.json`),
with the master's skirt, pivot block, screw layout, back plate and saddle. Nothing was changed in Fusion, the master
or the eye project.

![the split](back_split.png)

## The two pieces

The v63 cover is really two things stacked:

- **a flat slab, 12.9 mm thick**, from the split face (z 0) to the crest of its back (z −12.89). It has the outline of
  the wooden front, the eye hole and the servo pockets;
- **the wedge behind it**, which holds the board bay, the hatch opening and the ports.

So the cut is a plane at the crest, `EYE_RING_Z` in `fusion_master.py`:

| piece | what | size | material |
| --- | --- | --- | --- |
| `wood_back` | the slab: a plate 12.9 thick plus v63's 1 mm register lip | 104.3 × 85.1 × 14.9 mm, 45.1 cm³ | oak (or any hardwood) |
| `printed_back` | everything behind the plate: board bay, hatch opening, ports, side walls | 76.1 × 85.1 × 19.5 mm, 35.6 cm³ | PLA |
| `pitch_seat` | the master's pivot block grown 5 mm down into a slot across the plate's ring | 7.1 × 8.1 × 9.2 mm | PLA |

### Why the plate is machinable

- **Every opening goes straight through.** Anything open at the split face, from the eye hole and servo pockets to
  the horn and link clearances, is cut through the plate's full depth. The servos now rest on the print's flat top
  face. Their old pocket floor was at −12.5, and the new one is at −12.89. They hang 0.7 mm clear of it instead of
  0.3, because the front holds them.
- **Flat on both sides**, except in two places:
  - the 1 mm lip on the split face, a 2 mm wide ring that fits the oak's 1.15 mm rebate;
  - under the ring, where the plate keeps the master's **R400 arc** (0.4 mm of sag at most) and the first 2.4 mm of
    the 1-in-3 ramp. The master's back plate seats on that arc, at 0.048 mm median, against the 0.05 the master
    asks for.
- **No undercut from either side.** Every vertical line through the plate meets it in one solid run (checked at a
  0.4 mm grid, 21,708 lines).
- **Walls 1.5 mm or more.** Wood thinner than 1.5 is cut away, since it only ever borders clearance. 45.6 mm² of the
  profile is under 3 mm.
- **No inside corner tighter than R 0.55**, so the 1.0 corn bit reaches every corner. The servo pockets already had
  corner reliefs in v63.
- **Holes are bored, not drilled:**
  - M3 clearance Ø3.4: the 3.175 bit, on a small helix;
  - Ø2.1 pilots: the corn bit, on a helix;
  - countersinks: the 90° bit.
- **Reach:** 14.9 mm of stock, cut from two sides, against 17 per side.

### Why the print is printable

It prints on its top face, the cut plane, which is flat and 3,709 mm² in area. It keeps the cover's own orientation:
every eye plate printed the cover split face down. Its inside is therefore the cover's inside, with the same tree
supports in the bay as on the v2 plate. Where the wedge thins out along the ramp, the wood takes it, so the print
starts **1.01 mm** thick and never feathers to nothing.

The pitch seat stands on its bottom, with the axle's teardrop pointing up as the master draws it. It needs a
**normal 4 mm brim**: without one, its first layer is 54 mm², under the eye project's 60 mm² (`bed_grip` rule).

## How they join

| joint | fastener | hole in the wood | hole in the print |
| --- | --- | --- | --- |
| plate to printed back | **4 × M3 countersunk, ×18** (×16 also works, 3.3 into the insert). From the split face, the heads 0.2 under it, where the oak covers them | Ø3.4 through, 90° countersink to Ø6.4 | M3 heat-set insert Ø4.0 × 6.0, then Ø3.2 to 6.5 |
| oak front to plate | the master's **6 × M2.5 cap screws**, lengths as now: ×20 at the top corners and shoulders, ×10 on the rim | Ø2.1 pilots; M2.5 threads itself into oak. 4 mm or more of thread, as the master asks | — |
| crown back plate to plate | the master's **4 × M2.5 × 8 countersunk**, from behind | Ø2.1 × 7 pilots in the arc | — |
| pitch seat | held, no fastener: slot below, the oak's pocket above, the M3 axle through it | slot 8.3 wide, 5 deep, open at both ends | — |

M3 positions: (26.5, ±29) and (56, ±34), native mm. These are the only places that leave 1.5 of wood round the
countersink and solid print 7.5 deep round the insert (`m3_fits`). The yaw parts take the −y side, so a symmetric
pattern does not fit anywhere else.

**Assembly order:**

1. Press the four M3 inserts into the print's top face.
2. Lay the plate on the print and run in the four countersunk screws. Their heads centre the plate.
3. Put the board and the hatch in from the back, as before.
4. Put the servos into the plate's openings, and the pitch seat into its slot with the axle.
5. Fit the gimbal, the oak front and its six screws.
6. Fit the crown's back plate.

No glue. CA on the seat is optional.

Fasteners are from `fasteners-on-hand`: M3 countersunk and M3 inserts. **M2.5 cap screws stay where the master has
them**: the oak's counterbores are Ø5.2, which an M3 cap head would not fit.

## Checks (all from `back_split.py` and `back_split_sweep.py`)

| check | result |
| --- | --- |
| each piece against the master front, the oak as cut (placed by its 6 holes to 0.000 mm), the back plate, the saddle, each other and every v63 body, at rest | **0.00 mm³** everywhere |
| gimbal ring, yaw member and eyeball over pitch ±25 × yaw ±30 (81 poses), against all three pieces | **0.00 mm³** |
| the lids, a full turn, at every angle where the master cover is clear | 0.00 against all three |
| nearest approach (49 poses): gimbal ring to the pitch seat / plate / print | 0.13 / 0.91 / 7.71 mm. The master cover reads 0.13: the tightest spot is the seat's, unchanged |
| new material outside the master cover and block | 24 mm³, no lump over 0.67 mm³: facet chords and the corn bit's corner fillets |
| the wood's B-rep STEP against its mesh | 45.12 against 45.11 cm³ |
| printed back's walls (`walls.py`) | same histogram as the master cover's, with no new thin skin |
| bed (`bed_grip`'s rule, from the print poses) | print held with or without a brim; seat held with a 4 mm brim |

**Not checked:**
- the eye project's Fusion checks (`verify_c2`, `asm_c2`, `clash_c2`);
- a slice: nothing is sliced or sent to the printer;
- the real oak front's hand-finished corners;
- the corn bit's flute length against the deepest pilot, 8.7 from the lip's top. If it is short, spot the pilots
  with the 90° bit and drill them by hand.

## Files

| file | what |
| --- | --- |
| `wood_back.step` | the plate, a real B-rep: true circles, the arc and the ramp. For CAM |
| `wood_back.stl` | the same as a mesh (native frame) |
| `printed_back.step`, `pitch_seat.step` | faceted: one face per triangle, from the master's v63 mesh |
| `printed_back.stl`, `pitch_seat.stl` | native frame |
| `print/printed_back.stl`, `print/pitch_seat.stl` | in their print poses |
| `wood_back.json` | the plate as 2D profiles and a hole list (feeds the STEP, and any CAM job) |
| `back_split.png`, `wood_back_sides.png` | the pictures |
| `ref_*.stl` | the master's front, cover, pivot block, back plate and saddle in the eye's frame, for checking |

All of them are in the eye's native frame: x up the module, y across, z out of the face, z 0 at the split face.

## Rebuild

```bash
python3 -m venv /tmp/meshvenv && /tmp/meshvenv/bin/pip install trimesh manifold3d shapely networkx rtree scipy pillow
/tmp/meshvenv/bin/python -I ../back_split.py              # the pieces and the checks, about 10 s
/tmp/meshvenv/bin/python -I ../back_split_sweep.py gap    # the sweep and nearest approach, a few minutes
~/.local/share/crown-cad/bin/python -I ../back_split_step.py   # the STEPs (build123d)
/tmp/meshvenv/bin/python -I ../back_split_render.py       # the pictures
```

## For the master

This split would replace two proposals in the master document, `eye_back (PROPOSAL)` and
`eye_pivot_block (PROPOSAL)`. The back plate and saddle need no change, because the outside is the master cover's.
That is the main session's to do in Fusion.

This split also stands in for `../build_parts.py`'s `back_cover` and `pivot_block` on the wood-front plate. The other
parts on that plate (hatch, core, eyeball, lids, links) are unchanged.
