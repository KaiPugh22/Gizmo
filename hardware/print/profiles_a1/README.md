# A1 profiles for new plates (2026-12-12)

Start every **new** A1 plate from these files: copy them into the plate's `profiles/` and point its `slice.sh` at
them. Plates already sliced keep their own copies, so they re-slice exactly as their READMEs say. This replaces
"copy the last plate's folder", which is how the yaw rod and PETG plates of 12-12 lost the 12-10 grip start.

Built from `plate_1212/profiles` (the grip set) by the 2026-12-12 profile review: five reviewers, each proposed change
checked by a skeptic and test-sliced on Kai's own plates with OrcaSlicer 2.4.1. Generated, so to change one, change
the recipe below and regenerate rather than hand-editing.

| file | from | differs by |
|---|---|---|
| `machine_a1.json` | `plate_1212/profiles/machine_a1.json` | nothing (byte copy). Its `name` "Bambu Lab A1 0.4 nozzle", `inherits` and `from` are load-bearing: dropping `inherits` fails every plate (exit 239), dropping `from` fails (251), renaming halves the machine's acceleration limits |
| `process_a1_0.12_grip.json` | `process_overnight_0.12_grip.json` | `brim_type` outer_only (was auto_brim, which ignores the width and gave no brim on small parts in a test slice; every object still sets its own), `precise_z_height` 1 (flat fit parts hit their drawn height: 3.92 -> 3.95, 12.56 -> 12.50, 2.36 -> 2.40), `name` |
| `process_a1_0.20_grip.json` | the 0.12 above | `layer_height` 0.2, `support_top/bottom_z_distance` 0.2, `bottom_shell_layers` 3 + `bottom_shell_thickness` 0.6 (3 layers at 0.20; 0.12 parts still get 5), `name`. `top_shell_thickness` stays 0.6: 5 top layers already give 1.0 at 0.20, and 1.0 would push 0.12 parts to 9 top layers |
| `filament_a1_pla_grip.json` | `filament_pla_grip.json` | nothing: 225 first layer, fan off 3 layers, 21 mm3/s |
| `filament_a1_pla_grip_smallcool.json` | the grip filament | `fan_max_speed` 100, `slow_down_min_speed` 5, `name`: for plates of one or two tiny parts (pins, the yaw rod). Keep it off full plates |
| `filament_a1_petg.json` | `petg_1212/profiles/filament_petg.json` | nothing: 245/245, bed 70, fan off 3, 13 mm3/s (= vendor Bambu PETG Basic) |

Test slices (scratch, same CLI as slice.sh): plate_1212 5h29m40 at 0.12 (shipped 5h26m24; +3 min is precise Z) and
3h42m53 at 0.20; yaw rod 17m34 with smallcool (17m13); PETG plate 23m14 (22m32, the slower grip first layer). All:
no ironing blocks, G29 levelling present, Textured PEI, flow caps 21 / 13.

## Which process

- **Functional PLA plates** (gears, racks, bases, clamps, spacers' neighbours): `process_a1_0.20_grip`. With every part at
  0.20, plate_1212 drops from 5h26 to 3h43 (-32%). Keep at 0.12, by per-object override in the layout OVR
  (`layer_height` "0.12"): the wing spacer sets and the lids; the cradles (`layer_height`, `support_top_z_distance` and
  `support_bottom_z_distance` all "0.12", required); the yaw links and buttons (curved fits on 0.015-0.04 clearances,
  inferred); optionally the sectors (12.56 vs 12.60 against a 12.5 design, 23 min). Measured with those overrides on
  plate_1212: 4h18m51 (-21%).
- **Show faces and small fit parts**: `process_a1_0.12_grip`.
- **PETG** (only where the material is the mechanism): `process_a1_0.12_grip` + `filament_a1_petg`.

## Per-object speed-up for functional parts (optional)

Measured on plate_1212: `outer_wall_acceleration` "5000" (was 2500) and `outer_wall_speed` "150" (was 90) on the
functional parts only, set per object in the layout OVR, save about 10-15 min on a 5.5 h plate. Do not put them in
the shared process: the lids and cradles need the calm 90/2500 walls and `slowdown_for_curled_perimeters` 1 (46% of
the lid is overhang).

## Known issues, not changed here

- **The modelled 5 mm rings may not hold the part.** Elephant-foot compensation (0.075) grows the ring's hole and
  shrinks the part, so on layer 1 there is 0.22-0.27 between ring and part, about twice Orca's own brim gap (0.13).
  Do not just set the ring GAP to 0: below about 0.1 Orca joins ring and part into one island. Fix: write the ring as
  its own STL at GAP 0 and place it on the part with `no_brim` on both (verified on pinion16: 0.147), or, on non-gear
  ring parts only, a per-object `elefant_foot_compensation` "0" (0.270 -> 0.121; bed-face holes shrink 0.075 a side).
- **Small-perimeter slowdown never applies** (`small_perimeter_threshold` 0). "6.5" would print holes and bosses up
  to about 13 mm across at 45 mm/s (+7.5 min on plate_1212) but may move tuned fits by a few hundredths: print a hole
  coupon (2.1, 3.6, 4.0, 5.2) both ways before using it.
- **Headband STL plates** come out with M201 X/Y 6000 (not 12000): Orca's CLI applies cli_config.json's safe limits
  whenever the input is an STL. No profile can change it.
- Slice through each plate's `slice.sh`, never through the bambu-printer MCP's slice tools (they fall back to an
  unflattened machine with a generic start: no A1 start, no G29).

## Check before handing a plate over

```bash
python3 -I check_plate.py ../<plate>/<Name>_bbs.gcode.3mf
```

Counts ironing blocks (must be 0; read the G-code, not the header's ironing_type), and checks G29 levelling, the A1
start G-code, Textured PEI, the bed size, the flow cap, the first-layer grip and the brim type.
