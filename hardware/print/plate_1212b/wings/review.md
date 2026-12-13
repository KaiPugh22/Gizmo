# Review of the wings parts list (plate 1212), 2026-12-12

Independent check of `wings_parts.json`, `parts/` and `README.md`. Scripts: scratch
`/private/tmp/claude-501/s/983004606397/scratchpad/plate1212/wings_review/` (`chk.py` health, `ring.py` ring-stripped
compare with the design STLs, `hand.py` proper-rigid fit against each hand's design STL, `rack.py`). Nothing was
sliced; nothing in `parts/` was changed.

**Verdict: pass.** No blocker or major finding. Three minor notes at the end.

## Completeness, quantity, hand

Read from `cad/wings/README.md` ("Parts (each wing)", overnight list line 1), `wings.json` → `parts.*.material`,
`docs/handoff.md` and `BUILD-PLAN.md` §1, §2 and §6. Printed PLA parts a wing needs:

| part | per wing | listed | right | left |
|---|---|---|---|---|
| sector (23T) | 1 | sector_R, sector_L | ok | ok |
| swing pinion (25T, `pinion24`) | 1 | pinion24_R, _L | ok | ok |
| 16T pinion | 1 | pinion16_R, _L | ok | ok |
| printed lower base layer | 1 | base_lower_print_R, _L | ok | ok |
| rack stand-in | 1 | rack_print x2 | ok | ok: `left/rack_print_L.stl` is congruent to `rack_print.stl` by a proper rotation (max vertex distance 1e-14), so one file x2 is right |
| cassette spacer | 1 | cassette_spacer_R, _L | ok | ok |
| cassette clamp | 1 | _L only | 6061, cut 2026-12-11 (BUILD-PLAN §1) | ok |
| leaf | 1 | _L only | 6061, cut 2026-12-11 (BUILD-PLAN §1) | ok (§2: "the printed ones fit") |
| column spacer set | 1 | spacers x2 | ok | ok (`spacers_L.stl` is the same set) |
| assembly shim | 2 | assembly_shim x4 | ok | ok |

Nothing missing, no wrong quantity. Every left part was fitted to its own hand's design STL with proper rotations
only: max vertex distance 0.0000 to its own hand. Against the other hand: sector 5.61, base layer 7.45 / 13.49,
clamp_L 0.070, leaf_L 0.096, pinion24 0.038. pinion16 and the cassette spacer are symmetric (0.0000 both ways).
No mirrored-wrong part.

PETG follower sleeves: not in `parts/`, correctly left out.

## Stale against the current design

- md5 of every `design_src` matches its `design_src_md5`, and every collected file matches its recorded md5 and its
  earlier-plate `src`.
- Ring-stripped comparison with `cad/wings/stl` (`ring.py`): every no-brim part carries exactly one modelled ring
  0.2 tall.
  - **Volume:** collected minus design, minus the ring's top area x 0.2, is 0.00 mm³ for all 12 ringed files.
  - **Sorted body box:** matches the design on every part. leaf_L is 41 x 16 x 3.6 against the design's 42.45 x 20.2,
    which is only the design pose's 6° turn; the proper fit is 0.0000.
  - **Unringed parts:** base_lower_print_R/_L and spacers have the design's volume and box exactly.
- **Old 1:1 gears:** not in the collection.
  - None of the 15 collected md5s equals any sector, pinion24 or leaf STL in `wings_1209`, `short_1210` or
    `overnight_1211`.
  - The old sector is 36.0 x 47.0, 6801 mm³; the collected one is 44.41 x 49.42, 7761.5 mm³.
  - The old pinion24 is 35.84 x 35.84, 1819 mm³; the collected one is 36.83 x 36.88, 2043 mm³.

## Overrides

Each row's `ovr` equals the `OVR` entry it names: `wings_parallel_1211/layout_parallel.json`,
`rack_1211/layout_racks.json` and `wings_1209/layout_precision.json`. 15/15 match. They also agree with
`overnight_1211/layout_overnight.json` wherever the same part appears. The process used:
- 0.12 layers, first layer 0.2, which matches the 0.2 ring;
- "no ironing" in every profile read.

## Mesh health (own code, `chk.py`)

All 15 files pass every check:
- finite;
- closed: 0 edges not shared by exactly two triangles, 0 duplicated directed edges;
- 0 degenerate triangles;
- z min 0.0000.

Max 12076 triangles (pinion24), so all are under 30000. Volumes and boxes equal the builder's numbers. The footprint
sums were recomputed: 22409 mm² boxes, 26302 mm² with the Orca brims, and tier 1 / tier 2 at 16820 / 9482.

## Minor notes (no fix needed for the plate)

1. **The 1.0 top spacer:** `spacers.stl` still holds it, as five parts: 3.45 footed, 3.9, 3.9, 1.0 and 21.55 footed.
   Since the overnight list (line 5) that spacer is one of Kai's nylon spacers cut to 1.0. Printing it is a harmless
   fallback; say so in the README if you touch it.
2. **"Certainly not printed" (tier 1) rests on the task's card facts.**
   - `print/card_1210/` locally holds `GEARS_BASE_PLA.gcode.3mf` (12-11 17:19) and `RACKS_PLA.gcode.3mf`
     (12-11 15:32). Those are staged copies of exactly the tier-1 plates.
   - Nothing here shows whether they reached the SD card, so the tier-1 status is as good as that fact.
3. **No spares.** Kai asked for extras only of the cross link. Spare shims or 16T pinions are cheap if the plate
   has room, but none was asked for.
