# Both eyelids, laid on their side (2026-12-12)

Kai, 2026-12-12: "I think it just needs to be laid on its side. Can you lay it on its side in a way that makes sense".

These files are both lids posed for the 0.12 mm plate. Nothing here has been printed yet.

![both lids on the bed](lids_side.png)

| file | what |
| --- | --- |
| `upper_lid_side.stl` | upper lid in its print pose. 30.9 x 53.2 x 26.8 mm, 9854 triangles |
| `lower_lid_side.stl` | lower lid in its print pose. 28.6 x 62.6 x 20.4 mm, 9470 triangles |
| `settings.json` | per-part slicer overrides (`OVR`) and 2 support-blocker boxes per lid (`BLOCKERS`), in the layouts' key style |
| `pose_side.json` | the turn from the dome-up pose (`R_domeup_to_print`, translation), every candidate pose measured, and the choice |
| `pose_side.py` | STEP in, both STLs + `pose_side.json` + `settings.json` out |
| `make_picture.py` | draws `lids_side.png` |

The source is the true solids, `../../eye_dome_for_friends/{upper,lower}_lid.step` (Eye Mechanism Small v66 lids, the ones on
the eye now). They are tessellated at 0.01 mm and turned rigidly, so the shape is unchanged:
- 300 sampled vertices of each STL, taken back through the pose, lie within 0.00005 mm of the STEP.
- Volumes are 2392.2 and 1925.5 mm3; the solids are 2393.2 and 1926.1.
- Each mesh is one closed shell. Every edge is used by exactly two triangles, all with the same winding, and the stored
  normals agree.
- No triangle has zero area. z min is exactly 0, and so is the min corner.
- No pads are modelled.

## The pose

Each lid is a 68 deg (upper) or 52 deg (lower) segment of a spherical shell, with a clip at each end of its pivot axis.
**On its side** here means:
- The pivot axis lies level, along bed Y.
- The lid is rolled about that axis until the **trailing (hidden) edge** points down, 11.6 deg (upper) or 11.0 deg
  (lower) below level.
- At that angle the trailing edge's outer corner and the bottoms of both clips touch the bed together.
- The lid stands on three spots, like a tripod, with the dome wall rising from the trailing edge.
- The **lash edge is the top of the print**: 56.4 deg (upper) or 41.0 deg (lower) above level.
- The dome faces outward to -X; the hollow faces +X.

From the dome-up pose of `../../lids_1210`, that is a turn of -73.58 deg (upper) or -87.00 deg (lower) about the pivot
axis, then +90 deg about z. The matrices are in `pose_side.json`.

Why it works:
- Every point of the outer face is at most 11.6 deg below level. Its steepest overhang is therefore 11.6 deg off
  vertical, so the outer face cannot take support.
- The inner face's flattest part, just under the lash edge, is 33.6 deg from flat (upper) or 49 deg (lower). That is
  above the 25 deg support threshold, so it prints without support.
- What needs support is the trailing-edge face, which is 1.5 mm wide, hidden, and tilted 11-12 deg. It gets an arch of
  support up to 3.6 mm tall.
- The undersides of the clips right beside the bed also get a little support.

## Candidates (from `pose_side.json`; areas in mm2, volumes in mm3)

"down >50" is down-facing area more than 50 deg from vertical. "support" is a build-plate-only estimate at a 30 deg
threshold. "CoM in" is how far the centre of mass sits inside the first-layer footprint; negative means outside, so the
part would tip over.

| pose (upper / lower) | first layer | height | down >50: outer / inner / clips | support | CoM in | footprint width |
| --- | --- | --- | --- | --- | --- | --- |
| dome up, today's (lids_1210) | 1.1 / 1.9 | 30.3 / 28.6 | 0 / 787 / 45 ; 0 / 529 / 97 | 12728 / 8286 | -0.7 / -1.6 | 0.3 / 0.5 |
| **(a) trailing edge down, tripod (chosen)** | **20.4 / 18.8** | **26.8 / 20.4** | **0 / 38 / 67 ; 0 / 0 / 191** | **235 / 303** | **+9.2 / +7.4** | **26.7 / 25.0** |
| (a) trailing edge down, lune level (34 / 26 deg each way) | 2.8 / 2.8 | 29.0 / 21.7 | 0 / 0 / 62 ; 0 / 0 / 193 | 239 / 771 | -3.6 / -7.5 | 0.4 / 0.4 |
| (a) trailing edge 40 deg down | 2.3 / 2.0 | 28.8 / 25.8 | 0 / 0 / 60 ; 0 / 0 / 182 | 283 / 841 | -2.1 / -4.7 | 0.3 / 0.3 |
| (b) lash edge down, tripod | 3.8 / 3.8 | 31.9 / 26.1 | 0 / 37 / 71 ; 0 / 0 / 200 | 823 / 1271 (on the **lash edge**) | -23.9 / -29.2 | 1.8 / 1.8 |
| (c) axis vertical, on the plain ear | 39.8 / 35.1 | 53.2 / 62.6 | **168** / 150 / 53 ; **113** / 104 / 87 | 246 / 891 (82 / 56 mm2 on the **outer face**) | -12.7 / -9.6 | 8.3 / 6.7 |
| (c) axis vertical, on the crank end | 26.0 / 12.9 | 53.2 / 62.6 | 170 / 150 / 66 ; 113 / 104 / 109 | 2320 / 2741 | -12.4 / -10.4 | 9.1 / 6.3 |
| (e) axis tilted 30 deg, lune sideways | 1.0 / 0.7 | 37.1 / 44.2 | 0 / 0 / 47 ; 0 / 0 / 143 | 11 / 4 | -24.5 / -26.9 | 0.4 / 0.3 |
| (e) axis tilted 45 deg | 1.0 / 0.9 | 44.7 / 54.8 | 3 / 43 / 0 ; 0 / 29 / 0 | 0 / 0 | -18.8 / -21.2 | 0.3 / 0.3 |

(d) is a full turn about the pivot axis in 15 deg steps, listed in `pose_side.json`. It shows a trade-off:
- Wherever the outer face stays clear of support, the lid stands on a point (2-11 mm2), except near the tripod angle.
- Wherever the lid stands on its dome (+-150..180), 460-880 mm2 of the outer face hangs down.

How (a) beat the others:
- It is the only pose that stands on its own: three spots 25-27 mm apart, height 1.0x (upper) and 0.8x (lower) the
  footprint width, and the centre of mass 9.2 / 7.4 mm inside.
- No support touches the outer face or the lash edge.
- Its support is 2% (upper) and 4% (lower) of today's.
- (c) is best for the clips, but puts support on 82 mm2 (upper) and 56 mm2 (lower) of the outer face. It is a
  53-63 mm tower whose centre of mass lies outside its base.
- (e) needs no support at all, but it is a 37-55 mm tower that stands on one point, so it would need a modelled foot as
  big as the support it saves.

## Trial slice, read back from the G-code

The slice used OrcaSlicer headless with the bed-grip 0.12 profile and the settings in `settings.json`, and placed both
lids on one plate. The work is in the scratchpad and is not a deliverable.

| | upper | lower |
| --- | --- | --- |
| part's own first layer (z 0.2) | 10.9 mm2: two clip spots of 1.5 x 1.5, and an 8 mm line on the trailing edge | 8.6 mm2: two collar spots of 1.4 x 1.1, and a 7.8 mm line |
| brim fused to it (gap 0), first layer | 295 mm2 | 227 mm2 |
| support first layer | 238 mm2 | 298 mm2 |
| support touching the outer face / lash edge / inner face | 0 / 0 / 0 lines | 0 / 0 / 0 lines |
| support touching the trailing edge | 1263 line points, up to z 3.56 | 1903, up to z 3.32 |
| support touching the clips | 98 (the ring bottoms, first layer only) | 879 (the underside of the sleeve, z <= 0.92) |
| support inside a clip bore | 0 (it was 2569 points before the blockers) | 0 (was 1061) |
| part layers, top | 222, z 26.72 | 169, z 20.36 |

- Whole two-lid plate: 222 layers, **46 min 23 s**, 5.67 g. No ironing lines.
- "Overhang wall" lines fall only on the trailing edge and the clips. The upper lid also has 1 point on its inner face.
- The only "Bridge" is the roof of the lower lid's sleeve bore.

0.12 mm is fine for the outer face in this pose. Its flattest part, at the lash edge, is 33.6 deg from flat (49 on the
lower lid), so each step is at most 0.18 mm wide. In the dome-up pose the crest was flat, which is why that plate used
0.08 mm. No finer layer is needed.

## Settings, and why

- **Normal snug support, build plate only, threshold 25.**
  - The upper lid's inner face reaches 33.6 deg from flat. At 30, the facets left only 3.6 deg of margin.
  - Top Z gap 0.24 (two layers) with 3 interface layers at 0.2 spacing gives the trailing edge a flat face that peels off.
  - XY gap 0.5.
- **Two support blockers per lid** (`BLOCKERS`) sit over the clip bores. Each lid's C openings point sideways and
  15-22 deg down. Without blockers, support climbed through them into the bores, which are the snap surfaces.
  - Each box covers the clip from 1 mm below the axis up to the top of the ring, plus 2 mm on the opening side.
  - Each box spans the ear's length along Y.
  - Nothing under the clips is blocked.
- **Brim 5 mm, outer only, `brim_object_gap` 0.** Each lid only touches the bed at three small spots, so the brim is
  fused to them. It is the bed hold (about 230-300 mm2 per lid).
- **Seam: back, with the pivot axis along bed Y.**
  - Each layer's outer wall starts at a tip of the crescent, so seams sit on the end thirds of the lash edge:
    upper z 10-17.6, lower z 7.8-15.
  - The upper lid also has a scattering near its top, on the outer face beside the lash edge.
  - The profile's scarf seam softens them.
  - Turning the lid so "back" faced the dome would have put a seam line down the middle of the outer face (tried:
    115 seams there).
  - If the lash-edge seams show, paint the seam onto the inner face in Bambu Studio.
- **Place the STLs as they sit.** Do not turn them on the plate, because the seam relies on it. Keep everything
  else 6 mm clear of each lid's bounding box.

## Clips: weaker than the dome-up pose (watch this)

Lying on its side, each lid's clip bends across the layer lines more than it did dome-up:
- **Lower lid:** the sleeve's back (opposite the slot, where it bends most) has its hoop direction 75 deg across the
  layers. Dome-up it was 12.
- **Upper lid:** of the C ring's two arm roots, one is at 86 deg and one at 44. Dome-up they were 20 and 30.

This comes with the pose and cannot be avoided by turning the lid: on its side the slot always faces sideways. The
snap is small, though. The source opens each arm 0.25 mm (`EAR_SNAP`). A rough estimate puts the bending strain at
about 1-2%, which is near the limit across PLA layers.

**Snap the clips on slowly. If the lower sleeve cracks at its back, print that lid dome-up as before** (or with the axis
vertical, (c), which is best for clips but needs outer support).

The bores print sideways in this pose:
- They come out as small arches. The source's pointed (teardrop) roof now faces sideways, which is harmless.
- Run a 7.7 mm (upper) or 5.1 mm (lower) drill or a round file through them by hand if the fit is tight at the top.

## What to watch on the first layers

1. **Layer 1:** three small islands per lid, each inside its brim. Two are on the clip bottoms (about 1.5 mm square)
   and one is a line about 8 mm long under the middle of the trailing edge. Check that all three are down and fused to
   the brim, and that the support strip under the trailing edge is down.
2. **Up to z 3.5 mm:** the support arch under the trailing edge grows from the middle out toward both clips. The edge
   should land on its interface without curling.
3. **About z 5 mm:** the clip rings close over their bores. The upper C's top lip is printed in the air, because
   support is blocked there, so a little sag is normal.
4. **The rest is shell.** Kai should not need to watch it. The top of the print is the lash edge.

## After printing

- Snap the brims off.
- Peel the support strip off the trailing edge. It is a flat hidden face, so a light scrape is enough.
- File the brim nubs on the trailing edge's middle and on the clip bottoms.
- Lower lid: scrape the thin support from under the sleeve. Then sand the two r3.5 lands smooth, at x 8.8-11.9 and
  60.1-62.5 along the lid; the upper lid's ears ride on them.

## Rebuild

```bash
PY=~/.local/share/crown-cad/bin/python
$PY -I pose_side.py                                        # STLs, pose_side.json, settings.json (about 15 s)
~/.local/share/crown-gaze-venv/bin/python -I make_picture.py
```
