# Mixed PLA plate, 2026-12-09

**Kai split this the same day** ("just the latest gimbal, and nothing else, and then another file ... none of my friend's
stuff"). His parts are on `../eye_fix/Gimbal_master_brim_A1_PLA.gcode.3mf` and `../crown_bits_1209/CrownBits_A1_PLA.gcode.3mf`.
**The friend's parts are now one of each on `../friend_1209`** (Kai, later on 2026-12-09). Don't print this plate:
it also carries the heavy cradle meshes that made the A1 hang (`../crown_bits_1209/README.md`). It is kept for its
`place_parts.py`, which poses the friend's parts.

Kai, 2026-12-09:
- "My friend has got some parts ... he wants two gyros mounted, tall/upright, and then two MPUs, and then ideally a
  joystick base as well, although not as important."
- "only the gyro needs to be upright"
- "definitely do the gimbal"
- "I don't know if there's anything else that's worth printing, like the stones. And the stone like cradles. Or
  anything else in PLA, but try and maximize the build area, slice it well."
- "don't add another eye like dome ... This version's fine"
- "if there's room for the pendant base, that would also be good"
- "a brim for everything apart from my parts"

![the plate](CrownMix_preview.png)

## Print this

**`CrownMix_A1_PLA.gcode.3mf`**: **7 h 24 m, 89.6 g PLA**, 0.12 mm (first layer 0.2), textured PEI, no ironing,
tree supports where needed. The parts cover 249 × 219 mm of the 256 bed.

| part | from | pose | brim | supports |
| --- | --- | --- | --- | --- |
| `gimbal` | the master's print gimbal (`GIMBAL_PRINT`): `../eye_fix/build_master/c2/print/parts/core_pip.stl`. M3 bore through the left stub, v63's shorter pitch side, 0.40 print-in-place gap | flipped, fins down | none | none |
| `gimbal_spare` | the same, turned 90° to fit the right-hand column | the same | none | none |
| `pitch_seat` ×2 | `../../cad/master/eye_back_split/print/eye_pitch_seat.stl` (one is a spare) | as the split posed it, its best face (57 mm²) | none | tree, critical only |
| `saddle` | the master's saddle, as on `../eye_back` | top face down | none | tree; 40 % gyroid, 4 walls |
| `cradle_*` ×4, `led_cap_*` ×4 | `../stones/stl` (2026-12-06, current, never printed) | spigot down / flange down | none | tree under the cup rims |
| `pendant_back` | `../../cad/pendant/stl/pendant_back_machinable.stl`, the back that fits the milled shell | outer face down, as exported | none | none |
| `gyro_mount_1/2` | the friend's `gyro mount.obj` | **upright**, as drawn, 38 mm tall | 5 mm | tree, under the top plate |
| `mpu_mount_1/2` | the friend's `MPU6050 2020 mount.obj` | on its side: the least support of the four poses tried | 5 mm | tree |
| `joystick_base` | the friend's `Joystick base.obj` | flat face down, as drawn | 5 mm | none (with them, a branch grew up a hole) |

The friend's OBJ files are copied into `friend/` and read by `objload.py`. It reads plain `v`/`f` lines; trimesh
needed PIL for their material files. The gyro mount is three overlapping closed shells, which the slicer unions.

**Checks:**
- `bed_grip`: every part is held except the two pitch seats.
- `through_features`: no support in any through-feature.

**The pitch seats** are flagged "at risk": a solid 7 × 8 mm block, 9.2 mm tall, on 57 mm², with no brim because
it's Kai's part. No other face does better (50 mm² or less). Hence the spare. If either comes loose early, a brim on
just that part in Bambu Studio would fix it.

## Left off, and why

- **The eyeball:** Kai says the eye dome slices badly ("the supports go a bit funny each time"), and the one he has
  is fine.
- **The ear caps (reversed taper) and the pendant beads:** both stand on too little to print without a brim (75 and
  14 mm²), and they're Kai's parts. The ear caps have their own plate, with a brim:
  `../../cad/ear_cap/print/ear_caps_LR_pla_a1.3mf`.
- **The new long band** (`band_v3_long.stl`, 2026-12-09, for the third under-eye set): it needs its own plate, at
  0.2 mm with the band profile, tree supports and its 12 mm brim. Its old plate predates the change.
- **The printed eye back cup:** the master's cup is now the oak one. The cup on `../eye_back` has insert holes that
  no longer match the oak plate.
- **The flat back plate** (`eye_backplate_alu.stl`): aluminium or PLA is undecided.

**In Fusion:** the gimbal is already the master's. The stone cradles are newer than the master's cups; bringing them
in was handed to the back-split session on 2026-12-09.

## Rebuild

```bash
<python with trimesh> -I place_parts.py       # gathers and poses the parts
<python with trimesh> -I make_layout.py       # positions and per-part settings, with a spacing check
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 python3 ~/Downloads/ThirdEye_v6_STL/claude_code/tools/build_plate.py $PWD/crown_mix.3mf $PWD/layout_mixed.json
mv layout.json plate_boxes_mixed.json
./slice.sh crown_mix process_thirdeye_smooth_0.12_noiron
```

Then pack the plate with `pack_ready.py`, and run `bed_grip.py` and `render_plate.py` (gaze venv). `place_parts.py` also
writes the spares: the gimbal turned 90° about z, and a second pitch seat. `../eye_wood/README.md` has the scratch
venv.
