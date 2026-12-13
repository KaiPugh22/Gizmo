# The printed parts for the CNC oak eye front (2026-12-06)

**To print, use `../eye_back/EyeBack_A1_PLA.gcode.3mf` (2026-12-07)**: the master's cup, pitch seat, saddle and
back plate, with this plate's moving parts. This plate's back cover, hatch and pivot block are superseded.

**Also 2026-12-06: the back in two pieces.** A wooden plate to machine plus a printed back, built from the master's
eye, was in [`back_split/`](back_split/README.md). It is superseded by the master's version
(`../../cad/master/docs/eye-back-split.md`), which stands in for this plate's back cover and pivot block.

Kai, 2026-12-06: "prep the test plate that can be used for the back of the CNC machined eye casing, as well as
... anything that would match that casing in PLA. Like any of the links, any of the other stuff."

![the plate](ThirdEye_woodfront_preview.png)

## Print this

**`ThirdEye_woodfront_A1_PLA.gcode.3mf`**: **6 h 56 m, 80.4 g PLA**, 0.12 mm, textured PEI, no ironing,
normal 3–5 mm brims, tree supports only on the lids, the yaw rod and two small spots inside the cover. 17 parts:

- the back cover;
- the pivot block, glued onto the cover;
- the board hatch;
- the core (gimbal and yaw member, printed in place);
- the eyeball and its four glue pins;
- both lids, both links, both horn sockets, the yaw crank and the yaw rod.

There is no front frame: the oak is the front.

Checks:
- `bed_grip`: **every part is held**. The cover now stands on 3,768 mm² of its own first layer, against 723 with
  the lip (below).
- `through_features`: clean, except one small support stack inside an opening of each lid (2.4 and 4.1 mm tall).
  The v3 plate has the same two. Trim them out after printing.

## Which parts, and why

The oak front (`../../cnc/block1/front2`) was cut from the master's `eye_front`, which is the eye's **v63** front
frame made solid, with reliefs, the six Ø3.2 screw holes and a pocket for a printed pivot block. So the
printed parts have to match v63 wherever they meet the wood. `build_parts.py` checks this against the oak as
cut. It puts the oak in the eye's own frame by its six screw holes, which fit to 0.000 mm.

| part | version | why |
| --- | --- | --- |
| back cover | v63's, changed for the oak (next section) | the oak's servo pockets and screws are laid out for v63 |
| pivot block | the master's `pivot_cap_nose` (`../../cad/master/eye_pivot.json`), as its own part | below |
| hatch | v63's, flat as on the v2 plate | it fits the v63 cover |
| core | **v3**, with v63's pitch end (x > 36.4) | below |
| eyeball and pins, lids | v3 | v3's print-flat eyeball and thicker lid sleeve and ears; checked below |
| links, sockets, crank, yaw rod | v3 = v63 | identical meshes |

**Why not all of v3.** Today's stronger pitch bearing (`apply_pitch_bearing.py`) moved the pitch servo 2 mm along x.
In the oak, that servo would run 36.8 mm³ into the wood (x 51.4–63.1, z 0–7.7). Every other v3 part clears the oak.
So the core is v3's, which stands flat on the bed with no support, but its boss end beyond x 36.4 is v63's, so it
meets v63's pitch horn and servo where the oak expects them.

## The back cover

It starts from the v63 cover (`c2/shell/back_cover.stl` in the eye repo) and gets six changes:

1. **The skirt**, as the master builds it (`stage('backcover')`, `back_skirt.json`). Its sides now run flush with the
   oak, which stands up to 5.3 mm past the old cover along the crest. It adds 8.53 cm³ (the master's is 8.57).
2. **Six M2.5 heat-set insert holes** under the oak's six screws:
   - each is Ø3.6 × 4.6 deep from the split face, then Ø2.3 to 10 deep for the screw's tip;
   - top corners (62, ±32) and shoulders (19.5, ±28.5): **M2.5 × 20**;
   - rim (−19.3, ±23): **M2.5 × 10** (up to × 14 fits).

   M2.5, not M3: the oak's counterbores are Ø5.2, which takes an M2.5 cap head (Ø4.5) but not an M3 one (Ø5.5).
   If the insert set has no M2.5, `INSERT_D` = 2.1 makes them plain pilots for self-tapping M2.5.
3. **v63's four old frame pilots filled.** The one at (59, ±32) sat 3 mm from the new hole at (62, ±32).
4. **The back plate's four pilots**, Ø2.1 × 7 from the rear face, as the master asks (`PLATE_SCREWS`). They are for
   the crown's back plate (M2.5 × 8 countersunk).
5. **The pivot block is a separate part.** The master draws it as cover material, rising 4.2 mm out of the split face
   round the M3 pitch axle. But the cover prints split face down, so the whole cover would stand on the block's
   39 mm² top. Printed alone, the block lies on its glue face, with the axle bore as a teardrop as the master
   specifies. **Assembly:** put the block in the oak's pocket with the M3 through it, then glue the cover on over it
   (CA), so the block lines itself up.
6. **No register lip.** v63's cover has a 1 mm lip that fits a rebate in the frame. Split face down, that lip is the
   cover's entire first layer, and the new skirt would start 1 mm up in the air. With the lip gone, the split face
   and skirt print flat on the bed. The six screws and the pivot block locate the cover, and the oak's 1.15 mm
   rebate stays empty, inside the joint. `KEEP_LIP = True` puts the lip back.

The cover is 83.9 cm³, one body.

## Fit checks (`build_parts.py`, `sweep_check.py`, `gap_check.py`)

| check | result |
| --- | --- |
| cover, pivot block, core, eyeball, both lids against the oak, at rest | 0.00 mm³ overlap |
| the same against the new cover, and the cover against v63's servos and horns | 0.00 mm³ overlap |
| gimbal ring, yaw member and eyeball over pitch ±25°, yaw ±30° (81 poses), against the oak and the cover | no overlap |
| nearest approach over 49 of those poses | ring to cover 0.10 mm (v63's own ring: 0.12), ring to oak 0.60 (0.61) |
| the lids' added ear and sleeve material, turned a full circle | touches only where v63's lid already hits the oak or cover, so outside its travel |

**Not checked:**
- the eye project's own `verify_c2`, `asm_c2` and `clash_c2` on this mix (they run in Fusion);
- the real oak, which has hand work left in its corners (`../../cnc/block1/README.md`);
- the hatch's fit in real life. In CAD it clears its opening by 0.10 mm. Kai found v63's hatch didn't fit its
  tapered opening (`../eye/NEXT.md`, point 5), and this is still that hatch. v3's tapered hatch belongs to v3's
  flat-board cover, so it cannot be used here.

## Rebuild

`build_parts.py` needs `trimesh`, `manifold3d`, `shapely` and `networkx`, which none of the project venvs have.
This one was run from a scratch venv:

```bash
python3 -m venv /tmp/meshvenv && /tmp/meshvenv/bin/pip install trimesh manifold3d shapely networkx rtree
/tmp/meshvenv/bin/python -I build_parts.py          # writes build/, about 5 s
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 python3 ~/Downloads/ThirdEye_v6_STL/claude_code/tools/build_plate.py $PWD/eye_wood.3mf $PWD/layout_wood.json
mv layout.json plate_boxes_wood.json
./slice.sh eye_wood process_thirdeye_smooth_0.12_noiron
```

Then pack the plate with `pack_ready.py`, and run `bed_grip.py` and `render_plate.py` from the eye repo's
`claude_code/tools` (gaze venv). Run `through_features.py` too, but it reads the eye repo's own `c2/print/parts`,
so point its `PARTS` at `build/c2/print/parts` in a copy. `profiles` links to `../eye/profiles`.
`build/oak_front_native.stl`, `back_cover_native.stl`, `pivot_block_native.stl` and `core_native.stl` are the
parts in the eye's native frame, for checking.
