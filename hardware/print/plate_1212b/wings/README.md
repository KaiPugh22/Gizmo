# Wings: the printed PLA parts both wings still need (plate 1212 input)

Kai, 2026-12-12: "And any of the other like functional parts that are needed for things like the wings haven't been
printed." This folder is the parts list for that line, not a plate: the plate builder places and slices them.
Nothing was redesigned. Every STL here is print-pose, copied from an earlier plate (or, for `leaf_L`, re-posed from the
current source). `wings_parts.json` has one row per part: file, source, md5, qty, tier, footprint, height, triangles,
mesh health and the per-part Orca overrides the earlier layouts used.

## Reading

- **"Haven't been printed":** nothing on the wing plates is confirmed printed. The SD card held only the overnight
  plate (`NIGHT_A`/`B`) and the yellow cradle at 2026-12-10 23:04. Everything sliced later never reached the card.
- **Tier 1, certainly not printed:** the parallel redesign's sectors (23T) and 25T pinions, both printed lower base
  layers, and the two stand-in racks.
- **Tier 2, on the overnight plate, print state unknown:** the 16T pinions, the cassette spacers, the left clamp,
  the left leaf, the column spacer sets and the assembly shims.
- **Both tiers are included** so the plate builder can drop tier 2 if Kai says the overnight plate ran.
- **Aluminium, so not here:**
  - The right leaf and right cassette clamp were cut from the 5 mm L plate on 2026-12-11 (BUILD-PLAN §1).
  - The left leaf and left clamp have no metal program yet (BUILD-PLAN §2: "the printed ones fit"), so only their
    printed `_L` versions are listed.
- **Not here:**
  - The follower sleeves (PETG, `wings_1209/Wings_sleeves_A1_PETG_bbs.gcode.3mf`).
  - The old 1:1 sector and pinion24 from `short_1210`, `overnight_1211` and `wings_1209`, which don't mesh at the
    new ratio.
  - The base frame, which is 6061 now.

## The list (both wings)

| file | qty | tier | size x × y × h (with any modelled ring) | tris | brim | settings |
|---|---|---|---|---|---|---|
| `sector_R.stl`, `sector_L.stl` | 1 + 1 | 1 | 44.4 × 49.4 × 12.5 | 10816 | modelled 5 mm ring | 4 walls, 40 % gyroid, no supports |
| `pinion24_R.stl`, `pinion24_L.stl` (25T) | 1 + 1 | 1 | 36.8 × 36.9 × 7.8 | 12076 | modelled 5 mm ring | profile default |
| `base_lower_print_R.stl` | 1 | 1 | 59.2 × 38.7 × 3.95 | 4864 | Orca outer_only 5 | 4 walls, 100 % rectilinear |
| `base_lower_print_L.stl` | 1 | 1 | 59.8 × 59.7 × 3.95 | 5172 | Orca outer_only 5 | 4 walls, 100 % rectilinear |
| `rack_print.stl` (same part both wings) | 2 | 1 | 21.9 × 33.9 × 5.0 | 7792 | modelled 5 mm ring | 4 walls, 100 % rectilinear |
| `pinion16_R.stl`, `pinion16_L.stl` | 1 + 1 | 2 | 28.0 × 28.0 × 7.0 | 9704 | modelled 5 mm ring | profile default |
| `cassette_spacer_R.stl`, `_L.stl` | 1 + 1 | 2 | 19.3 × 34.0 × 5.0 | 11188 | modelled 5 mm ring | profile default |
| `cassette_clamp_L.stl` | 1 | 2 | 19.3 × 34.0 × 3.0 | 11460 | modelled 5 mm ring | profile default |
| `leaf_L.stl` | 1 | 2 | 51.0 × 26.0 × 3.6 | 11106 | modelled 5 mm ring | 4 walls, 40 % gyroid |
| `spacers.stl` (one set per wing) | 2 | 2 | 57.0 × 9.0 × 21.55 | 6048 | Orca outer_only 5 | profile default |
| `assembly_shim.stl` | 4 | 2 | 26.0 × 20.0 × 2.4 | 6836 | modelled 3 mm ring | profile default |

19 objects. Every part prints with no supports, on the 0.12 wings process (first layer 0.2).

Every mesh was checked: finite, closed (every edge shared by two faces), no degenerate triangles, z min 0. All are
under 30000 triangles (the most is 12076).

**Footprint:** sum of bounding boxes × qty is 22409 mm². With the Orca brims added it is 26302 mm². Of that, tier 1 is
16820 and tier 2 is 9482. The bed is 65536 mm².

## Brims and gaps (keep as they are)

None of these is a print-in-place part, but several have first-layer gaps a slicer brim would fill: gear tooth spaces,
the rack's Ø3.4 slots and the shim's fork slot. Those parts already carry a **modelled one-layer ring** in the STL. It is
0.2 thick, sits 0.1 off the first layer's convex hull, and spans every gap without entering it. **Keep Orca's brim
OFF on them** (`brim_type: no_brim`, as in `ovr`).

Only `base_lower_print_*` and `spacers` take Orca's `outer_only` 5 mm brim. It stays out of the base layers' holes and
window.

## Sources, and what was stale

- The sources, verified 2026-12-12:
  - The posed STLs in `wings_1209`, `wings_parallel_1211` and `rack_1211` were re-posed from today's
    `cad/wings/stl` sources with each plate's own `place_parts.py` (`tools/repose.py`). The results are
    byte-identical triangles for everything listed except the leaf.
  - `short_1210` and `overnight_1211` hold byte-identical copies of the `wings_1209` files.
- **Stale:** the sector and pinion24 on `wings_1209`, `short_1210` and `overnight_1211` (10108 and 10168 tris, the
  old 1:1 pair). They are not used here.
- **Stale export, same shape:** `leaf` / `leaf_L` on those three plates.
  - What happened: the leaf was re-exported on 2026-12-11 when the base turned 6° about the new axis. It has 11106
    tris now, against 11042.
  - How the shape was checked: the volume is the same (1847.5 mm³), the bed face is the same (1131.6), and every
    vertex is within 0.21 of the old mesh (different arc tessellation).
  - What was done: `leaf_L.stl` here is the current source, re-posed, then turned -6.000° about z back to its
    51 × 26 box (`tools/align_leaf.py`, pose only).
  - What it means: a leaf_L already printed from the overnight plate is the same part.

## Print times from the earlier plates (for judging fit and run time)

| what | plate | time | PLA |
|---|---|---|---|
| tier 1: 2 sectors, 2 25T pinions, 2 base lower layers | `wings_parallel_1211` | 2 h 32 m | 31.7 g |
| tier 1: the 2 sectors and 2 pinions alone | `wings_parallel_1211/superseded` | 1 h 40 m | |
| tier 1: 2 racks | `rack_1211` | 26 min | 3.2 g |
| **tier 1 total** (two separate plates) | | **about 2 h 58 m** | **34.9 g** |
| every printed part, both wings, old gears (includes all tier 2 + a 2nd leaf and clamp) | `wings_1209` precision | 2 h 58 m | 29.8 g |
| **tier 2, estimated:** precision minus the gears-only 1 h 40 m, minus about 10 min for the right leaf and clamp | | **about 1 h 10 m** | **about 12 g** |
| right wing only, old gears | `short_1210` | 1 h 38 m | 14.9 g |
| band + all wing parts + cradle | `overnight_1211` | 5 h 52 m | 64.6 g |

The tier 2 figure is a subtraction, not a slice. The tier 2 gram figure is the 29.8 g precision plate less roughly the
two sectors, two pinions, one leaf and one clamp. One combined plate shares a single heat-up and first layer, so it
should come in a little under the sum.

## Which tier-2 parts a wing cannot be built without

If the overnight plate did not run, a wing cannot be assembled without its:
- `pinion16` (the fan drive on the rack)
- `cassette_spacer` (it carries the stack bolts' M3 inserts)
- `spacers` set (the blade-pivot and rear-guide columns)
- left wing only: `leaf_L` and `cassette_clamp_L`

The `assembly_shim` is a tool used only while assembling. It is not part of the finished wing.

## Checks Kai does after printing

These are from `../../wings_1209` and `../../rack_1211`:
- Snap the rings off the gears. Trim tooth tips only.
- The cassette spacer and the rack should be 5.0 ±0.05.
- Measure the spacer lengths.
- Deburr the spacers' bed ends.
