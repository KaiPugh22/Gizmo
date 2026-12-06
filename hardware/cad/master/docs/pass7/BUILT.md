# Seventh pass: what was built in Fusion, 2026-11-29

Kai, 2026-11-29: "continue + apply to fusion". This is the record of that build, with the numbers the stages logged (`/tmp/crown_master_build.log`). [`README.md`](README.md) in this folder is where the pass stood before it.

**Saved at Kai's word on 2026-11-29** ("Save it"). Fusion was in offline mode: `doc.save` raised "failed to find product", the document stopped being marked modified, and the save waits in Fusion's upload queue. It shows as version 8 once Fusion is online. The `through` step at the foot came after the save and is not saved. The linked documents were unchanged by this pass: eye v63, pendant v2, headband v8 (the headband link alone was moved to the re-import on 2026-12-01).

## What went in, in build order

| stage | what changed | logged |
|---|---|---|
| `place` | the eye and pendant re-seated | |
| `saddle` | the eye back 3.3 mm: `Eye.yf0` 108.0 (band 4 + pod_bias's pad 3 + roof 2), was 111.3. The eye's centre is at y 123.89, was 127.19. pod_bias's notch is 17.4 wide, flat on the pad, closed at the top, with a 3 × 1 groove for its lead. No centre bolt. The two band bolts are M3 × 8 countersunk, head top 4.0 off the band | 19.948 cm³, one lump |
| `backplate` | follows the eye | 3.574 cm³ |
| `arms`, one per call | design A, 0.45 deep on the front face, read from `engravings/design_A.json`. Outlines with an odd nesting count are islands and are not cut | straight R swords: 7 outlines, 2 islands, 13.7 mm³. Straight L cups: 10, 5, 17.1. Diagonal R wands: 18, 9, 25.7. Diagonal L pentacles: 47, 27, 41.4 |
| `stones`, one per call | the cup is the printed carriage, from `stone_seats.json`: wall and 1.0 collar, seat, four prongs as slabs, on the master's own floor, spigot, light tube and pilots. The LED cap and wooden cover are unchanged | cradles 2.354 (green), 2.109 (yellow), 2.178 (pink), 1.961 cm³ (gray), each one lump |
| `hubcovers` | design A, the crescent and star, 0.40 deep, cut after the chamfer | chamfer 1.50 on 6 edges; 19.2 mm³ cut on each; 3.851 cm³ |
| `frontplate` `copy` `pads` `crest` `pockets` `screws` | the star 1.5 mm higher (`STAR_X0` 25.5), so the plate's rim under it is 2.0 and not 0.5. The moons follow: the plate is 85.1 across, was 84.1. The six screw holes are Ø3.2, were 2.9 | 60.506 cm³ after the screws |
| `frontplate` `relief` | 16 reliefs in the back cavities; the opening offset 0.70 outward; two pockets for the pivot block | reliefs 136.4 mm³, opening 107.6, pockets 179.6. Front 60.082 cm³, 43.3 g, one body, one lump, 104.3 × 85.1 × 19.5 |
| `pivot` | `eye_pivot_block (PROPOSAL)`: the printed block for the pitch axle, less the cover as it is, so it shows what the cover gains. Its two inboard corners are rounded R1.5 | 131.7 mm³ as designed, 121.6 new to the cover |
| `crest` `eyeshown` `looks` | the star and moons reseated; looks and materials | 34 bodies given a material, 48 a look |
| `frontmesh` `frontstep` | `ref/eye_front_built.mesh.json`, `step/eye_front_proposal.step` | |

## Checks

- **`check`, every part this pass rebuilt, against all 61 or 62 solids: no interference.** That is the saddle, back plate, four arms, four stones, two hub covers, the front, the pivot block and the star and moons. The front's old 0.53 mm³ overlap with the gimbal ring's snap-off fins is gone: the pivot pocket took that wood.
- **One clash was found and fixed on the way.** The gray stone's reference body would not take a taper, came out straight, and cut 5.47 mm³ into its own prongs. It is now stepped: 0.88 of the outline above half the prongs' height.
- **`meshcheck`: 4032 vertices of the linked `pod_bias` are inside the new saddle.** That is expected. The linked headband is still version 8, whose centre pod has the 1.0 mm boss that the saddle's roof now sits where. Every other mesh: 0. It clears when the headband's Fusion document carries the new pod and is saved, which needs Kai's word. (Superseded 2026-12-01: the headband document was re-imported with the boss-less `pod_bias_petg` and saved, the link moved, and `meshcheck` is 0.)
- **The offline tools on the as-built front** (`software/utilities/screw_map.py`, `software/utilities/eye_pivot.py`, `software/utilities/front_relief.py`, run in a scratch copy against `ref/eye_front_built.mesh.json`): see "As-built check" at the foot.

## Settings that are picks, each one line to undo

| setting | value | what it does |
|---|---|---|
| `OPENING_RELIEF` | True | cuts the eye's opening 0.70 bigger all round, so its wooden edge is 1.23 mm at the least and not a knife. The gap seen round the lids goes from a median 1.1 to 1.7 mm |
| `FRONT_SCREW_CLR_R` | 1.6 | Ø3.2 holes, which the 1/8 in cutter drills from one side. Ø2.9 needed a cutter that does not exist at that depth |
| `STAR_X0` (in `software/utilities/crest_layout.py`) | 25.5 | the star 1.5 mm up, off the thin rim |
| `ENGRAVING` | "A" | "" goes back to the generated pattern |
| `STONE_TAPER`, `STONE_STEP` | 7.0, 0.88 | the reference stones only: green took 3.5°, yellow and pink 7°, gray is stepped |

## What the builder gained

- **Stages:** `pivot`, `frontstep`, the `relief` step of `frontplate`. `stones` takes `only=('stone_green',)`.
- **Two meshes of the front.** `ref/eye_front_one_piece.mesh.json` is the front before the relief step, which is what `software/utilities/front_relief.py` and `software/utilities/eye_pivot.py` design from; the `screws` step rewrites it. `ref/eye_front_built.mesh.json` is the front as built; `frontmesh` writes it. **Today the first one is still the sixth pass's front** (old star, 2.9 holes): it is the mesh the reliefs were designed on, with the new holes and pockets taken from the code. The next rebuild will replace it.
- **Do not run `software/utilities/front_relief.py` or `software/utilities/eye_pivot.py` in place against a built front.** Each rewrites its own JSON, and on a front that already has its reliefs it would write an empty design. Check a built front in a copy of the folder.
- **Timing.** Each arm and each stone is its own call. The pentacles arm takes longer than the MCP call's time-out; the call reports a time-out and the stage still finishes, so read the log.

## Rebuild, from version 7

One stage per call: `place`, `saddle`, `backplate`; `arms` four times with `only=`; `stones` four times with `only=`; `hubcovers`; `frontplate` with `copy`, `pads`, `crest`, `pockets`, `screws`, `relief`; `pivot`; `crest`, `eyeshown`, `looks`; `check`, `meshcheck`; `frontmesh`, `frontstep`.

## Still open after this build

- ~~**The headband's Fusion document** is version 8. The new covers, pad caps, `wood_plate1_short` and the fixed centre pod exist only in `headband.py` and `headband/stl/`.~~ Done 2026-12-01: re-imported (A covers, the 4.3 cap, `wood_plate1_short_R/L` hidden, boss-less `pod_bias`, `_petg_dry` arms) and saved; no `pad_cap_centre`.
- **The lid troughs at the brow end** cannot be cut with a flat cutter. Finished with the T14 ball they leave about 0.23 mm to the upper lid and 0.30 to the lower, where 0.4 was asked of moving parts. Moving their end walls is the eye project's call.
- **The six screws, read strictly.** Read as "solid 2.25 from the axis", all six pass once the cover loses v63's old pilots. Read as "2.25 past the hole's edge" with Ø3.2 holes, only the shoulders pass (the top corners too since `through`, at the foot): the top corners have 3.73 of 3.85, the rim 3.18.
- **The relief repair** (four reliefs moved, a finer check and a fin rule added) was not checked by a second agent. The as-built check below is the check it has.
- **The ear dock** still has its four defects and needs the clip's hinge measured.
- **Bold engraving on the headband's cover plates:** not started; `engravings/depthmaps.py` still draws the old plates.
- **plate1's countersunk heads** stand 0.3 to 0.4 proud.
- **CAM for the front:** none yet. `docs/front-milling.md` is the plan.
- **`docs/request-to-eye-session.md`** predates all of this. What the eye project would have to change is now: the front as one wooden piece, six screws and their pilots, the back plate's four pilots, the pivot block and the cover changes listed in `eye_pivot.json`.

## As-built check

Run on 2026-11-29 in a scratch copy of the folder, with the front exactly as Fusion built it (`ref/eye_front_built.mesh.json`, which has the Ø3.2 holes, the raised star, the reliefs, the wider opening and the pivot pockets).

**The screws** (`software/utilities/screw_map.py`). The tool found the real holes at r 1.58 and all six counterbores.

| screw | front solid out to r | verdict, read from the axis (2.25) | read past the hole's edge (3.85) |
|---|---|---|---|
| top corners (62, ±32) | 3.73, 3.72 | pass, the cover only once v63's old pilot is filled | fail: front |
| shoulders (19.5, ±28.5) | 5.74 | pass | pass |
| rim (−19.3, ±23.0) | 3.18 | pass | fail: front and cover |

Counterbore to the nearest pocket: 2.11 (white moon), 3.05 (green moon). Counterbore wall to the outside: 2.5 at the top corners, 3.1 at the shoulders, 1.07 at the rim.

**What a cutter from the back leaves** (`software/utilities/front_relief.py`, its 0.05 mm pass):

- **1/8 in cutter alone: no leftover wood within 0.3 mm of any servo.** The reliefs do what they were cut for.
- **The only leftover inside a clearance** is at the upper lid's trough at the brow end: 0.35 and 0.36 mm, where 0.4 was asked of moving parts. It is 0.04 mm³ in all. That is the lid-trough item already listed as open.
- **With the 1.8 or 1.5 mm corn bit:** nothing at all.
- **The wood as built, nearest each part:** every servo and both horn sockets 0.40, lower lid 0.45, upper lid 0.50, gimbal ring 0.65 (it was 0.20 before the pivot pocket), the links 0.65.
- **The lid troughs finished with the T14 ball:** 0.29 to the upper lid and 0.35 to the lower at the brow end; 0.57 or more at the other end.
- **The opening's edge:** 1.37 mm of wood from 0.1 mm in, 1.53 from 0.2. The tool's first 0.1 mm bin reads 0.01 at one angle; that is the raster cell that straddles the new vertical wall, not a thin spot.

**The tool stopped after that pass.** Its fine pass (0.02 mm) checks each relief it has just designed, and on a front that already has its reliefs it designs none, so it had nothing to check and raised an error. The 0.02 mm figures therefore still come from the repair run on the model of the front, not from the built mesh: yaw 0.330, upper lid 0.340, pitch 0.345, lower lid 0.353.

**The pivot block** (`software/utilities/eye_pivot.py`): the nearest relief is 54 mm from its pockets, the nearest counterbore 18.2, the star's pocket 52.6.

## After the save: the overhang through

Kai, 2026-11-29: "you still havent remade the front properly", then "I just want the overhang to go all the way through the material". Built the same day as `frontplate` `through`, **unsaved**, on top of the save. Then Kai: "I want it to not be stepped", and "Yeah, smooth it out again. But yeah, that's what I meant": built as `frontplate` `smooth`, also unsaved (second table).

| | logged |
|---|---|
| `frontplate` `through` | the plate's outline less the frame's silhouette at z 5, from z 1.15 (the frame's rebate over the cover's lip) to 13.5 (the plate's underside), joined on: one piece, x 23.5..70.6, y ±42.6, 5218.4 mm³. Front 60.082 → 65.301 cm³, 47.1 g, one body, one lump, 104.3 × 85.1 × 19.5 |
| `check` (the front) | against 62 solids: no interference |
| `meshcheck` | 4032 `pod_bias` vertices inside the saddle, as before; nothing else |
| `frontmesh` `frontstep` | `ref/eye_front_built.mesh.json`, `step/eye_front_proposal.step` (2.66 MB) |

**The screws, rerun** (`software/utilities/screw_map.py` in a scratch copy, the column map rebuilt from the new built mesh):

| screw | front solid out to r | from the axis (2.25) | past the hole's edge (3.85) |
|---|---|---|---|
| top corners (62, ±32) | 4.14, 5.11 (were 3.73, 3.72) | pass, the cover once v63's old pilot is filled | pass, the cover once v63's old pilot is filled |
| shoulders (19.5, ±28.5) | 5.74 | pass | pass |
| rim (−19.3, ±23.0) | 3.18 | pass | fail: front and cover |

Pictures: `eye-front-through.png`, `eye-front-through-3q.png`, `eye-front-through-side.png`.

**`smooth`**, from `front_smooth.json` (`software/utilities/front_smooth.py`):

| | logged |
|---|---|
| shoulders | a curve each side, tangent to the ring's side at x 17 and the plate's flared side at x 28.5, at most 1.26 mm out; from z 1.15 up to the ramp: 141.3 and 152.7 mm³ as pieces, 256.7 mm³ new |
| ramp | the ring's upper face (4 faces, 446.8 mm², projected) as the footprint; the ramp from the ring's face at x 15 (14.55, slope 0.60) to the plate's 19.5 at x 23.5, flat there; less the opening and the six counterbores; less the front. One piece above the face, x 15.7..23.5, 556.1 mm³, kept; one under it, the lids' chamfer, z 13.00..15.21, 47.2 mm³, dropped. 560.0 mm³ joined |
| front | 65.301 → 66.118 cm³, 47.7 g, one body, one lump |
| probes | shoulder counterbores, their holes, the opening, the lids' chamfer: open |
| `check` (the front) | against 62 solids: no interference |
| `frontmesh` `frontstep` | rewritten (STEP 2.80 MB) |

**The lids against the new wood** (`software/utilities/lid_clearance.py`). It is a floor on the clearance at any angle of turn about the lids' pivot axis, the native x axis through the eye centre (−0.076, 0, 0.473), in (distance from the axis, place along it). The new wood is the built mesh less the front before `smooth` (`ref/eye_front_before_smooth.mesh.json`), sampled at 0.15:

| part | floor to the new wood | the same to the old wood |
|---|---|---|
| upper lid | 1.388 | 0.000 |
| lower lid | 3.259 | 0.400 |
| upper / lower lid link (as if rigid with the lid) | 4.781 / 14.031 | 0.000 / 0.000 |
| link screws | 7.734 / 13.952 | 1.091 / 1.094 |
| eyeball shell | 7.5 by radius about the centre | |

Two earlier sweeps turned the lids about native y. That is the wrong axis: the lids' ears sit at x ±26.5. Those sweeps are void.

Pictures: `eye-front-smooth.png`, `eye-front-smooth-3q.png`, `eye-front-smooth-side.png`, `eye-front-smooth-low.png`, `front-smooth.png`.

Not rerun on the new mesh: `software/utilities/front_relief.py` (nothing it checks is near the new wood, which is all outside the frame's walls) and `software/utilities/eye_pivot.py` (the pivot pockets are at the brow tip, the other end).

## After the save: hub covers, shape A (2026-11-29, unsaved)

`HUB_SHAPE = "A"`, `stage('hubcovers')`, then `looks` and `check` on the two covers. From `hub_outline.json` (`software/utilities/hub_outline.py`, from `caps_design.json`):

| | logged |
|---|---|
| block | 10.504 cm³ (the box `caps_design.json` gives, x −28.03..8.53, y 29.33..58.98, z −20.64..−5.89; the seat stopped at y 48; the relief through the back) |
| outline A | intersect, 705.4 mm² of outline: 6.702 (R), 6.700 (L) cm³ |
| straight arm slot | from the back up to z −15.29: 6.280, 6.279 cm³ |
| rounds | eye side R1.5 on 4 edges; top edge R1.9; top corner variable R1.9 → R3.0; arc, bottom corner, bottom edge R3.0 |
| engraving | design A, 2 figures, 0.40 deep, 19.2 mm³ each |
| covers | 6.125 (R) and 6.120 (L) cm³, one lump each |
| `check` | the two covers against 62 solids: no interference |

Gaps measured in Fusion, `measureMinimumDistance` on the solids, today's box (built in a rolled-back test) → A:

| to | box | A |
|---|---|---|
| eye back cover (PC) | 0.525 | 0.598 |
| straight arm | 0.600 | 0.599 |
| diagonal arm | 0.183 | 0.183 |
| saddle | 0.200 | 0.200 |
| back plate | 0.100 | 0.100 |
| head (reference) | 16.172 | 16.602 |

On the way: constant rounds of 1.9 and 3.0 on edges that meet tangentially fail in Fusion (`ASM_BL_UNFIN_SHEET`). The first build fell back to 1.9 all round, then the top corner was made variable. `FilletFeatureInput.addVariableRadiusEdgeSet` takes (edges, start, end, positions, radii), with no tangent-chain flag.

Pictures: `hub-covers-A-front.png`, `hub-covers-A-3q.png`, `hub-covers-A-side.png`, `hub-covers-A-back.png`.
