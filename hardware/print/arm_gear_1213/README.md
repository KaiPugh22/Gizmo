# A3 swing arm: the printed half gear (2026-12-13)

Kai, 2026-12-13, to the cutting files and the gear print for design A3: "Yes, make them." This folder is the gear
print. The design, its checks and the reasons are in
`../../cad/wings/whatif/arm_metal_2026-12-13/A3_3mm_sheet/README.md` (the gear: "The gear (B's slice, A's saddle)" and
"Printing the gear"). The aluminium layers' cutting program is not in this folder.

## Print this

- **SD card:** `Arm_gear_A3_A1_PLA_bbs.gcode.3mf`. The card-folder copy is `../card_1210/ARM_GEAR.gcode.3mf` (md5
  bc3abc2c…, the same as the original).
  - **52 min 57 s with the start** (46 min 42 s of printing).
  - **12.85 g of PLA**, 43 layers at 0.20, 8.6 tall.
- **Bambu Studio:** `Arm_gear_A3_1213_for_Bambu_Studio.3mf`, unsliced. Open it, Slice, Print.

## What is on it

| object | what | qty |
| --- | --- | --- |
| `gear_R_1`, `gear_R_2` | the right wing's gear (`gear_print_pose.stl`), and a spare | 2 |
| `gear_L_1`, `gear_L_2` | the left wing's gear (`gear_print_left_print_pose.stl`, the mirror), and a spare | 2 |
| `gear_*_ring` | each gear's 5 mm brim ring: one 0.2 layer, its own object | 4 |

**Spares.** The spares cost about **22 min and 6.4 g**. The two-gear plate slices to 30 min 49 s and 6.45 g, against
52 min 37 s and 12.83 g for four (both before the stub support, which adds 20 s). That cost is small, so the spares
stay on the plate.

## Settings

- **Pose:** the design's own print pose, which `place_parts.py` doesn't turn.
  - The teeth face (W y -11, the face that rides on the leaf) is on the bed, 449 mm² of it.
  - The pocket, the insert seats and the bore open upward.
- **Process:** `../profiles_a1`, with byte copies in `profiles/`:
  - `process_a1_0.20_grip`, the functional-plate process (0.20 layers, grip start, precise Z);
  - `filament_a1_pla_grip`;
  - `machine_a1`;
  - Textured PEI;
  - no ironing.
- **Per gear** (`make_layout.py`): **100 % infill** (rectilinear) and **5 walls**, as on the swing pinions. The
  G-code has no sparse infill.

### Brim

A **modelled 5 mm ring**, as on `../pinion_hub_1213`:

- It is one 0.2 layer, drawn round the **convex hull** of the first layer.
- It is its own object, with `no_brim` on ring and gear. That is the verified fix in `../profiles_a1/README.md`,
  "Known issues".

Why not Orca's own brim with `brim_object_gap`: Orca's brim follows the outline into every tooth space, so it would lie
0.1 off every flank. The hull ring spans the spaces and meets only the tooth tips.

Read back from layer 1: **0.145 to 0.146 between tips and ring** (edge to edge), inside the 0.10–0.15 the design asks
for. The ring never enters the hull, and it is 0.47 or more from any flank.

### The stub's overhang

**It doesn't bridge.** The design's one flat overhang (9.68 mm² under her stub, at z 5.50 over the bed in the STL; with 0.20 layers its underside prints at 5.6) is a cantilever. It
sits 1.6 over the teeth's top face (z 4.0), so its first printed layer is the Z 5.8 one (support interface tops out at 5.4, 0.2 below). With no support, Orca printed it at Z 5.8 as four loops of "overhang wall"
in mid air, 8.5 mm² of it with nothing under it. There was no bridge infill.

**So that patch alone is supported:**

- The gears get Orca's tree support (auto, 30°), allowed on the model.
- The stub is the part's only overhang, so the trees stand only on the tooth tops under it.
- Measured per gear:
  - Z 4.4–5.4;
  - about 70 mm of line;
  - every line within 0.65 of the stub;
  - none at or below the teeth's top (4.0), so none can reach a flank;
  - 92–94 % of the stub's first layer lands on support interface.

**What didn't work:**

- Build-plate-only support gives none, because the teeth are under the stub.
- Normal support (auto, or manual with an enforcer box) stops Orca 2.4.1's CLI on this plate with "run found error".

## Checks run (all pass)

- `check_mesh.py`: both design STLs and every posed copy.
  - 3940 triangles each.
  - Closed, with each edge used twice, once each way.
  - No zero-area triangle; the smallest is 1.6e-4 mm².
  - 2484 mm³ (3.08 g at 1.24, as the design's `parts.json`).
- **The weld.** The design STLs have seam vertices about 1e-15 apart: 630 open edges on the right, 76 on the left,
  matched exactly. `place_parts.py` welds them at 1e-6. After the weld, distinct vertices are 0.021 or more apart, so
  nothing real is joined.
- `check_gcode.py` reads the G-code with its arcs followed. It checked:
  - the brim gap and the hull, above;
  - no other object within 11 mm of a flank;
  - the support's place and coverage, above;
  - no ironing, no Orca brim or skirt.
- `../profiles_a1/check_plate.py`: OK. It checks:
  - no ironing blocks;
  - G29 and the A1's own start;
  - Textured PEI, 256 × 256;
  - flow cap 21 and the grip start.
- `../bambu_repack.py`: the zip tests clean, the G-code is byte-identical and the md5 matches.

## Open checks (a)-(e), 2026-12-13: all pass, nothing changed

Run independently of `check_gcode.py` (scripts in the session scratchpad, not kept): on the design STLs, on
`gear_sliced.3mf` (the same G-code as the `_bbs` file and the card copy, md5 06e551ff… inside each) and on the Studio
project.

- **(a) The left gear is a true mirror of the right.** Mirrored in X (the print pose's in-plane axis, so the teeth face
  stays on the bed) and moved to the same corner: the vertex sets match to 2e-6, the surfaces to 0.015 (the sampling
  step), the volumes to 0.0001 mm³ (2483.995). 583 of 3940 triangles are split along the other diagonal; the surface
  is the same. The sliced footprints agree too: right against the mirrored left within 0.2 at Z 0.2, 4.0, 6.0 and 8.6
  (toolpath differences), areas within 0.4 mm².
- **(b) Rings to tips, rings outside the hull.** Layer 1, from the lines with their widths, 0.02 pixels: no ring area
  inside its gear's convex hull (0.000 mm² on all four). 16 to 18 places per gear come within 0.4 of the ring; the
  closest are 0.126 to 0.134 edge to edge (check_gcode's line-based 0.145), none touch, and every one is at a tip or the
  hull's other contact points, never a flank (check_gcode: 0.47 or more to a flank).
- **(c) Tree-support bases.** The lowest support layer is Z 4.4 on all four gears, on the Z 4.0 layer (the tooth tops):
  7.0 to 7.3 mm² of base, 99 to 100 % over printed tooth top. The rest, 0.06 mm² at most, overhangs a tooth-top edge by
  0.2 at most (half a line), not a tooth space. Nothing is outside the hull. Above the base, each support layer stands
  within 0.2 on the layer under it, except the first interface layer at Z 5.2, which spans 0.7 to 0.9 between tree tips
  (1.3 to 1.9 mm²): normal for tree-support interface, and only under the stub.
- **(d) The stub's overhang.** In the STLs: one flat downward face, 9.68 mm² at z 5.50, the same on both gears. Sliced:
  its first layer is Z 5.8 (8.5 mm² of overhang wall), 92 to 94 % over support interface, which tops out at Z 5.4.
- **(e) Object positions.** The Studio project's eight objects (mesh x component x item transforms) land on
  `plate_boxes_gear.json` to 0.0001, z 0 to 8.60 (gears) and 0 to 0.20 (rings), with the per-object settings (5 walls,
  100 %, tree support on the gears, none on the rings, no brim). That is `layout_gear.json`'s POS shifted by the
  centring offset (86.93, 89.01). The slice's lines sit 0.21 to 0.39 inside each box (half a line, plus the elephant
  foot and the tips), symmetrically mirrored between R and L.
- Settings, both files: 0.20 layers, Textured PEI, `ironing_type` no ironing (the G-code's only "ironing" lines are the
  config dump). `check_plate.py`: OK.

## What to watch

- The sliced file carries Bambu's level-3 warning "bed_temperature_too_high_than_filament". It is expected: the shared profiles_a1 PLA grip plate runs the Textured PEI at 65, and ../pinion_hub_1213's plate carries the same warning. The A1 starts with it.

- **Layer 1:** each ring should go down with the gear. If a ring lifts at a tooth tip, stop and re-level.
- **Z 4.4–5.8 (about two thirds of the way up):** the little trees under each stub. They should stand. If one is
  knocked over, the stub's underside will droop, but the part is still usable.

## After printing

1. Snap the rings off.
   - Trim any nub from the **tooth tips only**, never from a flank.
   - Take any first-layer squish off the teeth's bed edge before meshing (as on the sectors).
2. Pull the tree support out from under the stub. Clean any marks off the tooth tops under it with a knife: that face
   is where the 25T's reach ends (W y -7).
3. **Press the two M3 heat-set inserts in from the pocket floor, flush, with the iron at PLA temperature.** Push
   straight. Stop when they are flush: the arm's L1 sits on that floor.
4. Then assemble as the design README's "Assembly" says: glue L1 to L2, and use the two M3 × 10 countersunk screws into
   the inserts.

## Rebuild

```bash
PY=~/.local/share/crown-gaze-venv/bin/python
$PY -I check_mesh.py                  # the design STLs, then the posed copies
$PY -I place_parts.py                 # pose, weld, two copies each, the modelled rings
$PY -I make_layout.py                 # layout_gear.json: 2 x 2, rings 5 apart, the strength and support settings
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 ~/.local/share/crown-cad/bin/python -I build_plate_blockers.py $PWD/gear.3mf $PWD/layout_gear.json
mv layout.json plate_boxes_gear.json; ./slice.sh gear
$PY -I check_gcode.py gear_sliced.3mf
python3 -I ../bambu_repack.py gear_sliced.3mf Arm_gear_A3_A1_PLA_bbs.gcode.3mf
python3 -I ../profiles_a1/check_plate.py Arm_gear_A3_A1_PLA_bbs.gcode.3mf
$PY -I make_studio_project.py
```

`make_layout.py --no-spares` writes the two-gear layout that was used only to time the spares.

Where the tools come from (all from `../pinion_hub_1213`):

- `place_parts.py` and `make_layout.py`, adapted as their headers say;
- `build_plate_blockers.py`, `slice.sh`, `project_settings.config` and `studio_settings_base.json`. `slice.sh` is
  switched to the 0.20 process.
- `make_studio_project.py`, with the names and the 0.20 process changed.

`check_mesh.py` and `check_gcode.py` are new.
