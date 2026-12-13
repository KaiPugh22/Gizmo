# The eye's CNC parts as PLA test prints (2026-12-08)

Kai, 2026-12-08: "make another plate with the parts that I'm going to end up CNC machining as well".

![the plate](EyeCNC_test_preview.png)

## Print this

**`EyeCNC_test_A1_PLA.gcode.3mf`**: **6 h 38 m, 77.0 g PLA**, 0.12 mm, textured PEI, no brims, no ironing, tree
supports, 15 % gyroid, 3 walls.

| part | from | pose |
| --- | --- | --- |
| `oak_front` | the front as the Z1 cuts it: `../../cnc/block1/front2/parts/eye_front.stl`, put in the eye's frame by its six screw holes (`../eye_wood/build_parts.py`) | split face down. The cavities open at the bed and the visible face is on top. The crest plate stands up to 5.3 mm past the back's outline, so a ring of tree supports runs round the edge. |
| `oak_motor_plate` | the master's oak plate from the back split: `../../cad/master/eye_back_split/eye_back_wood.stl` | back down, so its pockets, cut from the face, open upward. The R400 seat under the ring is the lowest part. The flat back over the motors is 1.5 mm above it, so that back prints on tree supports. |

Checks:
- `bed_grip`: both held. The front stands on 2,298 mm² of its own face. The plate stands mostly on its supports
  (5,887 mm²), because only the seat arc touches the bed.
- `through_features`: no support in any through-feature.

Together with `../eye_back/EyeBack_A1_PLA.gcode.3mf` (cup, pitch seat, saddle, back plate, mechanism), this is the
whole eye as it will be built. It lets the oak parts be tried in plastic before any wood is cut.

**The cup.** On 2026-12-08 Kai also asked for the cup to be machinable. That went to the back-split session, which owns
the cup's design (`../../cad/master/docs/eye-back-split.md`). When a machinable cup exists, add it here.

**The motor plate's mesh moves.** `eye_back_wood.stl` was 52.9 cm³ on 2026-12-06 and 52.7 when this was sliced. The
back-split session is still working on it, so re-run `place_parts.py` and re-slice before printing if it has changed
again.

## Rebuild

```bash
<python with trimesh> -I place_parts.py
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 python3 ~/Downloads/ThirdEye_v6_STL/claude_code/tools/build_plate.py $PWD/eye_cnc_test.3mf $PWD/layout_cnc_test.json
mv layout.json plate_boxes_cnc_test.json
./slice.sh eye_cnc_test process_thirdeye_smooth_0.12_noiron
```

Then pack the plate with `pack_ready.py`, and run `bed_grip.py` and `render_plate.py` from the eye repo's
`claude_code/tools` (gaze venv). `../eye_wood/README.md` has the scratch venv.
