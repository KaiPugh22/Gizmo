# The crown's eye back, saddle and eye mechanism on one plate (2026-12-07)

Kai, 2026-12-07, to the list of what was still unsliced: "Yes, slice them".

![the plate](EyeBack_preview.png)

## Print this

**`EyeBack_A1_PLA.gcode.3mf`**: **7 h 13 m, 69.4 g PLA**, 0.12 mm, textured PEI, no ironing, normal 3–5 mm brims.

| part | from | pose | supports |
| --- | --- | --- | --- |
| `eye_back_cup` | the master's back split (`../../cad/master/docs/eye-back-split.md`) | rim down, as the split put it | tree, inside the cup, coming out through the open rim |
| `eye_pitch_seat` | the same | as the split put it | tree, critical only (none came out) |
| `saddle` | the master's `eye_saddle` (`../../cad/master/eye_back_split/ref_saddle.stl`) | **top face down** (below) | tree, on its outer faces |
| `back_plate` | the master's `eye_backplate` (`ref_back_plate.stl`) | rear (countersunk) face down; its R400 front, which seats on the oak plate, on top | none |
| core, eyeball and 4 pins, both lids, both links, both sockets, yaw crank, yaw rod | the oak-front plate (`../eye_wood/build`): v3 parts, with the core's pitch end from v63 | as there | tree on the lids and yaw rod |

The oak plate and oak front are machined. There is no printed cover, hatch or pivot block: the cup and the pitch
seat replace them, which also replaces those three parts on `../eye_wood/ThirdEye_woodfront_A1_PLA.gcode.3mf`.

Checks:
- `bed_grip`: **every part is held**.
- `through_features`: clean, except the usual small support stack inside an opening of the lower lid (4.2 mm),
  the same as on the v3 and oak-front plates. Trim it out.

**The saddle's pose.** The master's README prints it front face down. But since the pocket (`EYE_SINK`), the block over
`pod_bias` stands 2.35 mm proud of that face, so the saddle would stand on the block alone (477 mm²), with 1,854 mm²
of front face over the bed. Bottom face down grew support up into an opening (`through_features`). **Top face down**
gives 778 mm² flat, comes out clean, holds, and `pod_bias`'s notch, closed at the top, opens upward. 40 % gyroid,
4 walls: it carries the band bolts and the arms.

## Does the mechanism fit the master's split back?

`build_parts.py` checked these moving parts against `../eye_wood`'s cover. This plate swaps that cover for the
master's oak plate, cup and pitch seat, so they were checked again (a scratch script, same method as
`../eye_wood/sweep_check.py`). The fixed parts were the oak plate, the cup, the pitch seat, the oak front as cut, the
back plate and the saddle:

- gimbal ring, yaw member and eyeball over pitch ±25° and yaw ±30° (49 poses): **no overlap** with any of them, for
  these parts and for v63's alike;
- both lids, −60° to +70° in 5° steps: they overlap exactly where v63's lids do and nowhere else, so only outside
  their travel. At rest: 0.00.

## For assembly

- **Heat-set inserts in the cup:** four M3 (Ø4.0 × 5.8) in the rim bosses and three M2 in the board posts.
- **Plate to cup:** four M3 × 20 countersunk. Board: M2 × 6. The fishing eye: M3 countersunk through the lid into nuts
  in its pockets.
- **Oak front to the oak plate:** its six M2.5 into Ø2.1 pilots.
- **Back plate:** M2.5 × 8 countersunk from behind, into the oak plate's pilots.
- **Saddle to band:** as the master has it, M3 into Ø2.5 pilots in the PLA.

All of this is from the split's own doc, which has the full order.

## Rebuild

```bash
<python with trimesh> -I place_parts.py        # gathers and poses the parts into build/c2/print/parts
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 python3 ~/Downloads/ThirdEye_v6_STL/claude_code/tools/build_plate.py $PWD/eye_back.3mf $PWD/layout_eye_back.json
mv layout.json plate_boxes_eye_back.json
./slice.sh eye_back process_thirdeye_smooth_0.12_noiron
```

Then run `pack_ready.py`, `bed_grip.py` and `render_plate.py` from the eye repo's `claude_code/tools` (gaze venv).
Run `through_features.py` from a copy with `PARTS` pointed at `build/c2/print/parts`. `../eye_wood/README.md` has
the scratch venv for trimesh.

**Not done:** the saddle's and back plate's meshes are the split session's exports of the master's bodies, not fresh
exports from Fusion. If either has changed in the master since 2026-12-06, re-export it.
