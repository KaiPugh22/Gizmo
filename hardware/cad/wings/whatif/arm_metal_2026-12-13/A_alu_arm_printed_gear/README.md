# What-if A: aluminium turntable arm, printed half gear screwed on (2026-12-13)

Kai, 2026-12-13: "you've got the arms with gears on. Would you be able to make that out of aluminium but still 3D print
the gear to go on it? ... Maybe not the 10mm stock".

**Nothing here is adopted.** `wings.py`, `wings_check.py`, the block and its CAM are untouched. `arm_A.py` imports `wings`
read-only and builds the new parts beside it. No G-code.

Picture: `arm_A.png` (exploded, assembled in the oak block with the 25T, both parts face on, the weights).

## The idea

Today the `sector` is one printed PLA part: the half gear plus a 12.5-thick arm up to the oak block.
Here it becomes three made parts:

| Part | What | Making size |
|---|---|---|
| `arm_alu` | 6061, **5 mm sheet**, cut lying flat, one setup | 29.5 x 34.5 x 5.0 |
| `gear_print` | PLA, the 23T half gear (the same teeth, so the same mesh), with a saddle the arm sits in | 30.9 x 24.4 x 7.5 |
| `packer_print` | PLA strip, 2.2 thick, on the arm's face under the block | 20.9 x 10.0 x 2.2 |

The arm is the printed arm's outline (so it fits the block's pocket, which was cut round that outline plus 0.3), with
the root round the axis grown from r 7.0 to r 7.5. It lies in the gear's plane, W y -5.5 .. -0.5: 5 thick, centred on
the block's two screws (y -3). The printed arm was y -11 .. 1.5.

## The arm to the block (the block is unchanged)

- The block's two M3 x 10 countersunk screws come down from its front as now, at x -27 and -15.
- Aluminium can't take an insert and Kai has no taps. So each screw goes down a **3.6 slot** from the arm's top edge into
  a **window 5.8 x 3.2** cut through the plate, with a **DIN 562 square nut** (5.5 x 1.8) in it.
  Slot and window are part of the flat profile: nothing is drilled into the plate's edge.
- **The bridge** over each window is 1.2 thick. The nut's top corners rest on the window's R 1.0 top corners, 0.3 under
  the ceiling (contact along two lines, right by the window's side walls, so the bridge hardly bends).
  The M3 x 10's tip passes the nut by 0.5 (full thread) and stops 0.4 above the window's floor.
- **The walls beside the windows** are 0.9 to 1.2 thick (the arm's top is only 20 wide, and the left top corner is cut
  back for the fan servo's boss). They only see the nut's clamp load: about 40 MPa at 300 N per screw (6061-T6 yields at
  275).
- **The nut stands 0.25 proud** of each face (5.5 nut in a 5.0 plate). On the -y side the block's pocket is open. On the
  +y side the packer has a relief round it.
- **The packer:** the slot runs through the plate's thickness, so the screws don't fix the arm along the turntable axis.
  W +y is up on the head, so the block rests down on the arm. The 2.2 packer fills the gap between the arm's +y face
  (y -0.5) and the pocket's +y wall (y 1.8), leaving 0.1. Glue it to the arm (CA) or just trap it.
  The clamp friction holds it the other way: about 2 x 300 N x 0.3 = 180 N, against a wing that weighs well under 1 N.

The arm's top bears on the pocket's ceiling at z -8 as before, 20 x 5 less the two slots (64 mm²).

## The gear to the arm

The load: MG90S stall, about 0.2 N.m on the 25T (pitch r 12.5), so 16 N at the teeth and **0.184 N.m** on the
turntable through the 23T.

1. **Shape lock (carries the torque).** The gear has a 2.0-deep pocket in its top, the arm's outline plus 0.1. The arm
   sits in it, and the arm's straight sides above the axis bear on the pocket's walls.
   At about 7 mm lever that is 26 N on 2 x (2 x 8) mm² of PLA: about 1.6 MPa. PLA is good for about 10 MPa long term,
   so 6x.
2. **Two M3 x 10 countersunk screws (hold it together)** from the arm's +y face into **M3 heat-set inserts** (4.0 x 4.0
   seats) in the gear's saddle. They sit at W (x, z) (-33.3, -27.6) and (-25.0, -27.0), on the toothless side, 8.4 apart.
   They leave 1.5 / 1.8 of aluminium round the countersinks and 2.6 / 2.0 of PLA round the inserts. Clamped, friction
   alone takes about (2 x 200 + 300 N) x 0.3 at r ~8, about 1.7 N.m: 9x the stall.
3. **The turntable screw** (the same M3 x 16 socket head, up from under the leaf) now goes through the gear's hub
   **and** the arm into an M3 hex nut, in a 2.5-deep hex pocket in the arm's +y face (5.9 across the flats, T9 corners).
   The tip is 0.9 past the nut. So the clamp on the brass sleeve is steel on aluminium now, not into a PLA insert.

**Slip:** the shape lock can't slip. **Shear:** with no lock and no friction at all, the three M3s would see about 10 N
each.

The teeth are `wings.swing_sector_teeth()`, untouched, so the mesh, the 25T and the servo numbers don't change. Her old
stub above the teeth (`swing_sector_local`'s upper part) is left off: the saddle replaces it.
On the toothed side, the printed body above the teeth stays inside r 9.8; the 25T's tips come to r 10.55 from the axis.

## Stock and cutting (Carvera Z1)

- **Stock:** 6061 **5 mm sheet, a 40 x 45 blank** (the part is 29.5 x 34.5, plus 5 all round for the T1 outline and the
  clamps). **Not from the 10 mm plate.** The 10 mm would only give a thicker plate the same shape: it needs facing to
  about 8 and gains nothing the loads need.
- **Workholding:** one setup, the stock face down on tape plus clamps, no tabs. The arm's +y face is up; the gear's
  side is on the tape. Freeing cut last.
- **Order, feature by feature:**
  - **T9 (2.0 corn):** the three Ø3.4 holes, helical, through; the hex nut pocket, 2.5 deep; the two windows with their
    slots, through. Shallow steps, as the T4 lesson says for corn bits in aluminium.
  - **T3 (90° chamfer):** the two Ø6.3 countersinks, traced round each hole (the 3.175 tool is smaller than the head, so
    trace it; the countersink is only 1.45 wide).
  - **T1 (3.175 O-flute):** the outline through, finishing lap, freeing last.
- **Reach:** every feature is cut from the one face, straight down, through or flat-floored.
  - **Inside corners:** the windows' R 1.0 is T9's radius. The outline has one shallow inside corner on the left (about
    160°, where the boss's gap line meets the hull), and T1 leaves its R 1.6 there. The pocket has 0.3 to spare.
  - **Nothing needs T2, T4 or a side setup.**
- **By hand:** deburr. Drop the square nuts into the windows (a dab of tape holds them until the screws go in).

## Printing (Bambu A1, PLA)

- **gear_print:** teeth face down on the bed (the face that rides on the leaf). It is a 2.5D part, open upward (pocket,
  insert seats, the bore), so **no supports**.
  - **Settings:** 100 % infill, 5 walls, 0.20 layers, as the swing pinions.
  - **Brim:** a 5 mm outer brim (brims back on since 2026-12-09); keep it off the teeth (a modelled ring as on the
    pinion plate, or the slicer's brim with a 0.15 gap).
  - **Inserts:** press the two M3 inserts in from the pocket floor, flush.
  - Start new plates from `hardware/print/profiles_a1` and check them with its `check_plate.py`, ironing off.
- **packer_print:** flat, 100 %, no supports.

## Fasteners (all from Kai's list)

| What | Where |
|---|---|
| 2 x M3 heat-set insert | in the gear |
| 2 x M3 x 10 countersunk | gear to arm |
| 2 x M3 x 10 countersunk | block to arm, as now |
| 2 x M3 square nut DIN 562 | in the arm's windows (the same nuts as the hanger and cap) |
| 1 x M3 hex nut | turntable |
| M3 x 16 socket head, sleeve, washer | the turntable screw, as now |

Two fewer inserts than today (the printed arm had three).

## Mass

100 % infill: PLA 1.24, 6061 2.70 g/cm³.

| | Mass |
|---|---|
| Printed sector now | 7629 mm³ = **9.5 g**, + 3 inserts, about **10.3 g** |
| This | arm 7.1 g + gear 3.1 g + packer 0.4 g + 3 nuts, 2 screws, 2 inserts 2.5 g = **13.1 g**, about 3 g more |

## Strength against the printed arm

- **In the gear's plane** (the turntable torque): about 8x stiffer, 2x stronger.
- **Out of plane** (along the turntable axis, the wing's weight): 1.3x stiffer and about as strong in section
  (5 thick against 12.5), but 6061 doesn't creep or split along layer lines.
- **The loads are small:** the stall torque gives 0.2 MPa of bending in the arm.

## What changes elsewhere

- **wings.py, if adopted:**
  - `sector` becomes `arm_alu` + `gear_print` + `packer_print` in `Parts.swinging`, with the new hardware.
  - `MATERIALS` and `made_parts` gain the three parts.
  - `wings_check.TURNS_ON` needs `('gear_print', 'pinion24')` and `('gear_print', 'leaf')` in place of the sector's.
- **The block:** unchanged. Its pocket and its two M3 x 10 holes are used as they are.
- **The turntable screw:** unchanged (M3 x 16); it ends in a nut in the arm instead of an insert in the arm's top.
- **Firmware, servo angles, the 25T:** unchanged (same teeth, same mesh).
- **Prints:** `gear_print` and `packer_print` replace the `sector` on the swing-gear plates.
- **Fusion master:** needs the parts if adopted (not touched).
- **Left wing:** the mirror image, as every part (`to_left`).

## Checks (`check_A.json`)

The new parts against everything else, `Parts().swinging(s)` (s 0, 6, 12) and `Parts().base(beta)`.
The sweep runs from 6 past out (beta -13.5) to 6 past in (178.5), 36 poses, plus the 25T mesh test from
`wings_check.gear_mesh` (clear, and turned 3° either way it hits a tooth).

- **No clashes** between any new part and anything that swings with it (s 0, 6, 12) or the base (36 poses). Contacts
  are only the intended ones: arm in the block's pocket, arm in the gear's pocket, packer on arm and block, nuts on
  screws, gear on the turntable sleeve.
- **Closest new to old:**
  - the gear's underside over the leaf: 0.4 at 6 past out (her 0.4 of play, as now)
  - gear to the leaf screws: 0.8
  - the gear screws' tips to the leaf: 0.9
  - the arm over the 25T: 1.5 (the arm is above the 25T's top face)
  - the gear's saddle to the block's back: 1.0
  - the block's M3 x 10 to the window floor: 0.3
  - the arm to the fan servo: 3.1
- **Gear mesh: identical to today's sector, pose by pose.** `mesh_vs_current_sector.py` intersects the 25T with both
  `gear_print` and `wings.sector_part()` at 33 poses; the largest difference is 0.000 mm³. The teeth are the same
  function in the same frame.
- **Flag for the owner of wings.py:** with `wings.py` as it stood at 08:04 today, the **current sector itself** overlaps
  the 25T at most poses. It is up to about 16.5 mm³, and the ±3° in-mesh test fails at beta 34.5, 106.5 and 112.5.
  `check.json` (07:07) had it 0.02 to 0.075 clear, and `wings_check.gear_mesh`'s own pose t 0.25 reproduces the overlap
  (16.4 mm³). Something upstream of this what-if moved between those times; this design changes nothing about it.

## Files

- `arm_A.py`: builds the parts (`build`) and checks them (`check`).
- `mesh_vs_current_sector.py`: the gear and today's sector against the 25T, pose by pose.
- `picture_A.py`: draws `arm_A.png` from `picture_tris.npz`.
- `step/`, `stl/`:
  - `arm_alu`, `gear_print`, `packer_print` in the making pose: flat, Z up, the arm's +y face up as cut, the gear
    teeth-face down as printed.
  - `*_W` is every new part, the nuts and screws included, placed in the swinging frame W.
- `parts.json`: volumes, sizes, the bolt positions. `check_A.json`: the checks.
