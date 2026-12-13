# The friend's parts, one of each (2026-12-09)

Kai, 2026-12-09: "the files I gave you yesterday of my friends ... instead of printing 2 of them, do 1 of each of
them? And yeah, make sure that the first one's upright, and that's it."

**`Friend_parts_A1_PLA.gcode.3mf`**: **2 h 11 m, 27.4 g PLA**, 0.12 mm, textured PEI, no ironing, 1.9 MB.

![the plate](Friend_parts_preview.png)

| part | from | pose | brim | supports |
| --- | --- | --- | --- | --- |
| `gyro_mount` | the friend's `gyro mount.obj` | **upright**, as drawn, 38 mm tall | 5 mm | tree, under the top plate |
| `mpu_mount` | `MPU6050 2020 mount.obj` | on its side (x +90), the least support | 5 mm | tree |
| `joystick_base` | `Joystick base.obj` | flat face down, as drawn | 5 mm | none (with them, a branch grew up a hole) |

- **Where the parts come from:** the posed STLs from `../mixed_1209/build`, which `../mixed_1209/place_parts.py`
  makes from the OBJs in `../mixed_1209/friend/`.
- **Brims:** on all three, because of the A1's bed adhesion trouble.
- **Filament:** `filament_pla_basic_smallcool`, so the gyro's small layers above the other two parts get the slow-down
  and full fan, as on the gimbal.

**Checks:**
- `bed_grip`: every part is held. The gyro holds on 564 mm², 268 of it brim.
- `through_features`: no support in any through-feature.

## Rebuild

```bash
<python with trimesh> -I make_layout.py
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 python3 ~/Downloads/ThirdEye_v6_STL/claude_code/tools/build_plate.py $PWD/friend_parts.3mf $PWD/layout_friend.json
mv layout.json plate_boxes_friend.json
FIL=filament_pla_basic_smallcool ./slice_fil.sh friend_parts process_thirdeye_smooth_0.12_noiron
```

Then pack with `pack_ready.py`, and check with `bed_grip.py` and `render_plate.py` (gaze venv).
