# Eye dome, to hand to a friend to print (2026-12-11)

Kai: "Can you also just export the iDome as an STL so I can give it to my friends to print?"

| file | what | how many |
| --- | --- | --- |
| `eye_dome.stl` | the eyeball dome, already turned for printing: rim on the bed, dome up. 36.2 x 39.0 x 15.5 mm, about 3.5 cm3 | 1 |
| `eye_dome_glue_pin.stl` | the small stepped pin that glues the dome to the gimbal, lying flat. 9.3 x 4.1 x 1.2 mm | 4, plus a spare or two |

It is the dome from `../eye_fix/` (2026-12-08), the one Kai printed and called fine on 2026-12-09: the version with
the shallower, closed pin sockets. `eye_dome.stl` is `../eye_fix/build/c2/print/parts/eyeball.stl` with 22 triangles
removed that had two corners in the same place (they have no area, so the shape and the 3531 mm3 volume are unchanged).

## How it was printed here

- PLA, 0.4 nozzle, **0.12 mm layers** (0.2 first layer). The pin and socket sizes are whole numbers of 0.12 layers, so
  keep that layer height.
- **Rim down, as the file sits. No supports**: a 45 degree funnel inside the dome carries its ceiling.
- It stands on only about 170 mm2 of rim. On a bed that grips poorly add a brim of about 5 mm on the outside only.
- No ironing.
- The pins print flat, as the file sits.

## If the slicer complains

Around the four pin sockets two surfaces meet along a shared edge (29 edges), so some slicers show a "non-manifold
edges" note. Let the slicer repair it, or ignore it: it sliced and printed as it is on the A1. Kai's own note was that
this dome makes automatic supports "go a bit funny"; it needs none, so leave supports off.

## The two eyelids (added 2026-12-11)

Kai: "GIVE THE eyelids as stls"

| file | what | how many |
| --- | --- | --- |
| `upper_lid.stl` | the upper eyelid, already turned for printing: pivot axis level, dome up. 53.2 x 28.8 x 30.3 mm, 3582 triangles | 1 |
| `lower_lid.stl` | the lower eyelid, same pose. 62.6 x 20.7 x 28.6 mm, 3480 triangles | 1 |

They are the lids Kai has on his eye now (the v3 lids of 2026-12-06), in the cleaner pose worked out for the reprint
in `../lids_1210/` (`build/posed_*.stl`, byte for byte). Both meshes are closed, with no zero-area triangles. The
reasons for the pose and the support settings are in `../lids_1210/README.md`.

How to print them:
- PLA, 0.4 nozzle. 0.08 mm layers give the smoothest dome; 0.12 works.
- As the file sits: dome up. The whole outer face then points upward, so no support can mark it.
- Supports ON, the normal kind, not tree: from the build plate only, threshold 30 degrees. They stand under the inner
  face and the small clips.
- Each lid touches the bed only at its two ears, so add a brim of about 5 mm.
- No ironing.
- Afterwards: pull the support block straight down out of the dome, then sand the patch it leaves on the inner face
  smooth. That matters most on the upper lid, which runs 0.3 mm over the lower one.

## The eyelids as STEP, and a check of the STLs (added 2026-12-11)

Kai, 2026-12-11: the lids keep failing to print for whoever has them; "Is there anything wrong with [the] STL?
Anything that's broken, you can check. Also, give me the step file in the chat so I can send it."

| file | what |
| --- | --- |
| `upper_lid.step` | the upper eyelid as a true solid (2 spheres, 13 cylinders, 29 planes), in the same print pose and place as `upper_lid.stl` |
| `lower_lid.step` | the lower eyelid the same way (2 spheres, 14 cylinders, 32 planes) |

- **Where they come from:** the bodies `Upper lid` and `Lower lid` of the Fusion document `Eye Mechanism Small`
  **v66**, exported whole as STEP and split here. The crown master links that document at v63, whose lids are the
  older shape (thinner sleeve and ears), so the master's lids were not used.
- **Same shape as the STLs:** every corner of each STL lies on the STEP solid (1791 and 1740 corners, largest
  distance 0.00001 mm). The STL's flat facets sit at most 0.026 mm inside the true surface.
- **The STLs are sound:** one closed shell each, every edge shared by exactly two triangles, all triangles wound the
  same way and agreeing with their stored normals, no zero-area, duplicate or crossing triangles, no stray
  coordinates. Volumes 2390.8 and 1921.7 mm3 (the solids: 2393.2 and 1926.1).
- **So a failing print is not a broken file.** In this dome-up pose a lid touches the bed only at the two tips of its
  ear clips and rests on its support for the first 6 mm. Kai's own plate (`../lids_1210`) adds a one-layer pad under
  each ear and uses normal snug supports from the bed; `../lids_1210/build/c2/print/parts/*.stl` are these lids with
  the pads on.
