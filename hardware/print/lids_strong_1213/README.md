# Stronger eyelids: thicker clips where they join the gimbal (2026-12-13)

Kai, 2026-12-13: "Can you strengthen the print of the eyelids and make a new thing? Because it's just too fragile. I
need like, if possible, just walls to be thickened by quite a lot. Because I just keep snapping it. Like where the
hoops are that like join onto the gimbal are really weak. Might be to do with print orientation as well."

**How that was read.** "The hoops that join onto the gimbal" are the four C clips on the pivot axis:
- the **upper lid's two ears**, C rings that snap over the lower lid's sleeve;
- the **lower lid's two clips**, each an ear ring plus a slotted sleeve that snaps over a gimbal stub.

The new lids keep the parts that touch something else exactly as they were:
- every bore, its teardrop roof and its slot;
- the 0.25 mm snap;
- the crank, its M2 pilot and the link it drives;
- the band surfaces that the other lid and the eyeball run against.

New material goes only where the eye's own parts leave room over the lids' whole travel. So they fit the eye as it is.

**Not printed, not sliced, not in Fusion.** The master and the eye's design source were only read. There is no print
plate yet; see "Print them hoops-flat" for the pose to make one in.

![the upper lid's clips, before and after](hoops_upper.png)
![the lower lid's clips, before and after](hoops_lower.png)

## Files

| file | what |
| --- | --- |
| `upper_lid_strong.step`, `lower_lid_strong.step` | the new lids as true solids, **in the eye's frame**: pivot axis along x, sphere centre at the origin, lid at rest (open). These are the same placement as `~/Downloads/ThirdEye_v6_STL/c2/v2/world`. |
| `upper_lid_strong.stl`, `lower_lid_strong.stl` | the same, meshed at 0.005 mm |
| `hoops_upper.png`, `hoops_lower.png` | close-ups of the clips: v66 on top, new below, added material orange |
| `sections.png` | cuts through each clip in planes through the pivot axis: v66 blue, added orange, with the areas |
| `clearances.md` / `.json` | least clearance to every neighbouring part over the whole motion, v66 and new |
| `snap_and_sections.json` | hoop section areas round each clip, and the snap strain estimate, v66 and new |
| `layers.json` | how far each clip's hoop runs across the print layers, per print pose |
| `build_log.json` | volumes, masses, every clip's parameters and room blocks, and the boolean checks |
| `strong_lids.py` | the design: what is added to each clip, and how (below) |
| `make_lids.py` | builds both lids and writes the STEP, STL and `build_log.json` |
| `lidgeo.py` | the v66 solids in the eye frame, and the pivot cutters rebuilt from the eye source |
| `scene.py`, `space.py`, `freer.py` | the eye round the lids and how each part moves; the free-space map; the free radius |
| `sweep.py`, `cleartable.py` | the clearance sweep and its table |
| `sections.py`, `evalclip.py`, `secpics.py` | hoop sections and the snap strain model |
| `layers.py`, `render.py`, `pictures.py`, `meshlib.py`, `v66_world.py` | the print-layer angles, the pictures, mesh helpers, and the v66 lids in the eye frame |
| `build/` | intermediate files: the v66 lids in the eye frame, the free-space maps, the raw sweep results |

The source is `../eye_dome_for_friends/{upper,lower}_lid.step`: Eye Mechanism Small v66, the lids on the eye now.
- They are taken back from the lids_1210 dome-up pose into the eye's frame.
- The world meshes in `~/Downloads/ThirdEye_v6_STL/c2/v2/world` lie within 0.034 mm of them, so the pose is right.

| | upper | lower |
| --- | --- | --- |
| volume v66 → new | 2393 → 2506 mm³ (+112) | 1926 → 2166 mm³ (+240) |
| PLA mass | 2.97 → 3.11 g | 2.39 → 2.69 g |
| inertia about the pivot | 1185 → 1193 g·mm² (+0.7 %) | 681 → 690 g·mm² (+1.4 %) |

The new material sits close to the axis, so the servos barely feel it.

## Why they snap

1. **The clips are thin.**
   - Upper ear: a C ring 1.35 mm thick (r 3.85 → 5.2), only 2.0 mm wide along the axis. Its slot is 6.5 wide in a 7.7 bore, so each arm is about 90° of ring.
   - Just past the band's trailing edge, the bore's teardrop roof (a print feature, flat top at r 4.62) thins the ring further. That leaves **2.1 mm²** of section there. It is the weakest spot of all four clips, and it sits where the arm's bending moment is largest.
   - Lower clip: a 2.05 mm ring, 1.6 wide, then the 0.95 mm sleeve under the upper ear.
2. **The print pose put the hoops across the layers.**
   - Printed on its side (plate_1212, lid_lower_1213), the hoop runs 68–79° across the layers at the backs and arm roots of the clips (`layers.json`). The clip bends exactly there when it snaps on.
   - Across the layers, PLA takes roughly a third of the strain it takes along them.

## What is added (`strong_lids.py`)

Each clip is grown with simple solids: cylinders, spheres and planes. The booleans stay exact, and the STEP is clean.

- **An off-centre cylinder round each clip.**
  - Its axis is moved toward the back of the clip, the side opposite the slot where the band is: 2.8 mm on a 6.4 radius for the ears, 1.2 on 5.0 for the lower sleeve.
  - So the clip is deepest at its back and each arm thickens toward its root.
  - The jaws by the slot keep their old size. The slot passes the journal exactly as before, and the snap does not get much stiffer (see "Snap").
- **Cut to the room there is.**
  - **Upper ears:** a sphere of r 26.2 about the eye centre, 0.7 inside the r 26.9 that the frame and the oak front are cut to. Near the outboard face (x ±25.9..26.4) the ears cannot grow: the frame/pitch-seat bearing is there, and the ear's corner is already 0.05–0.23 from it in v66. The growth is a flange on the inboard 1.5 mm of each ear, up to r 9.5.
  - **Lower ears:** two sectors.
    - At the back (θ 140..300 in the lid's frame), up to the same r 26.2 sphere: the upper lid never comes there.
    - Under the upper band (θ −60..−8), up to r 24.0: 0.4 inside the upper band's r 24.4.
    - Elsewhere the ear stays r 4.6, because the upper lid's gusset (below) sweeps there.
  - **Lower +x sleeve:** x 27.2–34.05. It grows from r 4.0 to about 5.0–6.2 where the cover, the links and the yaw rod allow. It is unchanged under the upper link (x 27–29.5, toward +z): the link passes 0.19 from it with the lid shut, in v66 already.
- **Blocks from the free-space map.**
  - `space.py` poses every neighbouring part over every pose that matters and maps, in the lid's frame, the nearest approach to the pivot axis. The poses and parts are listed under "How the clearances were checked".
  - Wherever the grown clip would come within the clearance of something, a ring sector is cut back. The clearance is 0.5 to fixed parts, 0.4 to moving ones and 0.3 to the other lid.
  - The ring sectors fall in 0.25 mm × 6° steps. That is why the lower lid's +x clip and sleeve have small steps on their outside.
  - The upper ears needed no blocks.
- **A gusset at the upper lid's trailing root.**
  - It fills under the band, near the pole, from θ 96° to 128° and from x ±22.8 to the ear, between r 5.0 (v66's own clearance round the lower ear) and the band's outer sphere.
  - It covers exactly the teardrop-thinned spot.
  - It is placed where the lower lid's band never comes (that band sweeps θ −105..57 in the upper lid's frame). It is also inside the half of the ear that clears the lower ear while the lid is pushed on along its slot.
- **The v66 cutters again.** After the growth is fused onto v66, its pivot cutters are cut once more:
  - the bore, roof and slot of each clip, rebuilt from the eye source's `_c_hole`;
  - the upper lid's r 5.0 clearance round the lower ears.

  So the bores and slots are v66's. `make_lids.py` checks every build: 800 random points inside the cutters are empty, and 1200+ points just inside v66's surface are all inside the new lid.

The cutters are made 0.0001 mm oversize, because faces that coincide exactly made the OCC booleans fail silently here.
That is 0.1 micron.

## Sections: how much thicker

These are cuts in a plane through the pivot axis, at angles round the hoop measured from the slot. The back of the clip (the band side) is at ±180. Areas are in mm² (`sections.png`).

| clip | mid arm (±100°) | arm roots | back (180°) |
| --- | --- | --- | --- |
| upper −x ear | 2.7 → 3.9 (×1.5) | leading +146°: 2.7 → 5.6 (×2.1); trailing −126°: 2.7 → 5.1 (×1.9); **the teardrop-thinned spot, 2.1 → 5.1 at its edge and 13+ inside the gusset** | 11.0 → 12.2 (band included) |
| upper +x ear | 2.7 → 3.9 (×1.5) on the trailing arm; the leading arm is the crank plate | leading 4.1 → 6.4 (×1.6); trailing 2.7 → 5.1 (×1.9) | 11.1 → 12.3 |
| lower −x clip | arm B 5.6 → 5.6 (×1.0); arm A 5.6 → 7.8 (×1.4) | −154°: 5.6 → 7.7 (×1.4); +154°: 7.2 → 10.2 (×1.4) | 8.3 → 11.9 (×1.4) |
| lower +x clip and sleeve | 18.6 → 27.6 (×1.5) | 19.9 → 30.9 (×1.5); 15.4 → 28.8 (×1.9) | 19.2 → 31.8 (×1.7) |

So the **upper ears**, the weakest clips, get about 2× at their roots and 1.5× along the arms. Where they actually broke (the trailing root), the section goes from 2.1 to over 5 mm².

The **lower clips** get 1.4–1.9×. They are boxed in:
- the 0.95 mm sleeve under the upper ear is the journal the upper lid turns on, so it cannot change;
- the ear is only 1.6 mm wide between the gimbal ring and the upper ear;
- the upper lid's band and gusset sweep over the arm that stays as it was.

2× everywhere is not possible without changing an interface. The two ways that would get it:
- grow the lower sleeve and the upper bore together, keeping the 0.35 running clearance;
- give the upper ear's arms more depth at the cost of a stiffer snap (below).

Neither was done; say if either is wanted.

## Snap: does it still open 0.25 elastically?

`sections.py` models each half of a C as a curved beam (Winkler) from its jaw to its back. The jaws must part 0.25 each, as the clip goes over its journal. The jaw itself is taken as rigid. Two cases:
- **free:** clamped only at the back of the clip;
- **rigid band:** the band's sector is taken as rigid. This is the harsher case for the arms.

The figure is the peak bending strain.

| clip | v66 free / rigid | new free / rigid | where the peak is (new) |
| --- | --- | --- | --- |
| upper −x ear | 1.63 / 1.86 % | 1.71 / 2.36 % | mid arm (87° from the slot); it was at the root (144°) |
| upper +x ear | 4.10 / 6.44 % | 2.64 / 4.72 % | (the crank plate distorts the absolute numbers here) |
| lower −x clip | 2.57 / 3.19 % | 2.80 / 3.93 % | back / arm A |
| lower +x clip | 3.67 / 7.53 % | 3.23 / 5.86 % | arm roots |

- **Read the model by ratio, not absolute value.** It is deliberately harsh: rigid jaw, rigid band, straight load. The v66 clips do go on (when they do not crack), at a modelled 1.6–3.2 %.
- **The +x clips get easier.** Their new depth stiffens the back more than the arms.
- **The −x clips get 5–27 % harder.** That is within what moving the hoop into the layers buys (next section), so the snap (`EAR_SNAP` 0.25) and the slot width are left as they are.
- **The upper −x ear's peak moves.** It goes from the arm root to mid-arm. Even on its side, that spot is 12–32° across the layers, not 34–78°.
- **No slot lead-in was added.** A chamfered mouth would ease the push but not change the strain. It is easy to add in `lidgeo.c_hole` if the push feels harsh.

## Print them hoops-flat (the bigger half of the fix)

How far the hoop runs across the layers, in degrees (`layers.json`; 0 = the hoop lies in the layer):

| spot | dome up (lids_1210) | on its side (plate_1212, today's lower lid) | pivot axis vertical | axis 30° off vertical |
| --- | --- | --- | --- | --- |
| upper, leading arm root | 40 | 34 | 0 | 21 |
| upper, mid arms | 74–86 | 12–32 | 0 | 27–30 |
| upper, trailing root (the weak spot) | 28 | **78** | 0 | 10 |
| upper, back | 6 | 68 | 0 | 6 |
| lower, arm roots | 14 / 38 | **79** / 49 | 0 | 2 / 21 |
| lower, mid arms | 68 / 88 | 25 / 5 | 0 | 25 / 29 |
| lower, back | 12 | **75** | 0 | 10 |
| worst anywhere on the hoop | 89 | 89–90 | **0** | 30 |

**The pose to print these in is the pivot axis standing up** (or within about 30° of it).
- **Why:**
  - every clip's hoop then lies in the layers;
  - each layer is a whole C;
  - the snap bends the C along its layers, not across them.
- **The cost:** plate_1212's README measured it as pose (c).
  - Each lid stands 53 mm (upper) or 63 mm (lower) tall.
  - About 80 mm² (upper) or 56 mm² (lower) of the outer face takes support.
- **Plate not made:** none is made here. If one is wanted, it can be done with the usual A1 profiles and `check_plate.py`, with a brim and a tree of support under the band.
- **Tilted 30° off vertical:** this keeps every hoop within 30° of the layers and is a lower tower. It is a reasonable middle way.

## Clearances

The full table is in `clearances.md`. CLEARANCE_SUMMARY

## How the clearances were checked (`scene.py`, `space.py`, `sweep.py`)

The source's own checks (`verify_c2`, `clash_c2`) run inside Fusion only, so they were not used. This sweep does the same job headless, on meshes.

**Neighbours**, all in the eye's native frame:
- **The shells:**
  - the oak front as built (the master's ref, and `../eye_wood`'s);
  - the master's milled back: oak plate, cup, pitch seat, aluminium back plate;
  - the c2 printed frame and cover, and v63's frame and cover.
- **The servos.**
- **The moving parts:**
  - the gimbal ring (both the c2 one and v63's pitch end) and the pitch horn;
  - the yaw member and eyeball;
  - the yaw rod, printed and bolted (with its screws and nuts), on the RSSR kinematics copied from `../../cad/master/tools/yaw_rod_bolted_check.py`;
  - the yaw crank, printed and aluminium;
  - both lid links, printed and aluminium, with their M2 screws, translating with their cranks;
  - both horn sockets, printed and aluminium, and the cut-back horns, turning with their horns;
  - the other lid.

**Motion:**
- lid angles every 2.5° over upper −5..50 and lower −50..5;
- pitch −25..25 every 5°;
- yaw servo 62..118 every 8°, which is yaw about ±30°;
- the other lid over its own range.

**Method:**
- The lid is sampled every 0.05 mm, the neighbours every 0.07.
- Distances are signed by the lid's surface normal. Any overlap is confirmed by ray parity against the lid mesh.

**What was not done:** `lid_clearance.py` (it lives in `../../cad/master/tools/`, not `software/utilities`) checks the v63 lids against the wood front's smoothing pass and was not rerun. The oak front as built is in this sweep instead.

## Assembly

As before:
1. The lower lid snaps onto the gimbal stubs.
2. The upper lid snaps over the lower lid's sleeve, along its slot.
3. Bolt each link to its crank (M2 × 4).

**Push the upper lid on with both lids near their rest position.** Its band and gusset must not pass over the lower ear's new back flange on the way in. Any relative angle between −10° and +100° (upper minus lower) works, and the lids' own ranges never leave it.

Clean the support out of the bores and slots as before. The jaws, the lower lid's r 3.5 sleeve and the r 3.85 bores are v66's, so the same drill sizes apply (7.7 and 5.1).

## Rebuild

```bash
cd hardware/print/lids_strong_1213
PY=~/.local/share/crown-cad/bin/python; GZ=~/.local/share/crown-gaze-venv/bin/python
export PYTHONDONTWRITEBYTECODE=1
$PY -I v66_world.py                       # build/<lid>_lid_world_v66.{step,stl}
$PY -I space.py upper lower               # build/space_<lid>.npz, ~8 min
$PY -I make_lids.py                       # the lids, build_log.json
$PY -I evalclip.py upper lower            # snap_and_sections.json
$PY -I secpics.py upper_lid_strong.step lower_lid_strong.step
$GZ -I pictures.py                        # hoops_*.png, sections.png
$PY -I layers.py                          # layers.json
for L in upper lower; do O=$([ $L = upper ] && echo lower || echo upper)
  $PY -I sweep.py $L build/${L}_lid_world_v66.stl build/${O}_lid_world_v66.stl build/sweep_${L}_v66.json
  $PY -I sweep.py $L ${L}_lid_strong.stl ${O}_lid_strong.stl build/sweep_${L}_new.json; done
$PY -I cleartable.py                      # clearances.md / .json
```

`strong_lids.py` caches the free radius in `build/rfree_<lid>.npz`. Move it aside to recompute after `space.py`.

## Open

- **Not printed.** No plate yet: see "Print them hoops-flat" above.
- **Not in Fusion.** These are the lids in the eye's own frame. The master still links Eye Mechanism Small at v63.
- **The snap strain is a model.** Snap the first print on slowly.
