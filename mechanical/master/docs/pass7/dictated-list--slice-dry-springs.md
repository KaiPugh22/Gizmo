# slice:dry-springs

Agent report, copied as it was returned (dictated-list). Not edited.

## Summary

Sliced print/v4_long_full_dry_pla_a1 (OrcaSlicer via slice.sh, a1_process_band, pla, first attempt). Plate: band_v3_long, the six arms in the _petg set (arm_mastoid L/R, arm_rim L/R, pod_forehead L/R, printed in PLA as the deliberate dry pairing), pod_bias_pla, and 8 cable_clip. That is 16 objects in the 3MF object list. Estimated 2h 24m 15s, 45.34 cm3, 57.12 g. Checked from the gcode and 3MF: curr_bed_type is Textured PEI Plate, textured_plate_temp and its initial layer are both 65 C, 16 brim features (one per object, outer_only, 12 mm), enable_support 0 and 0 support features, flow 21, PLA at 220 C (215 first layer). Centre electrode: the fixed-centre change only removed the 1.0 boss, so pod_bias still exists. I took pod_bias_pla as next-pass.md section 2 recommends. Its spring is unchanged, 1.252 N at 3 mm in the fixed-centre report, so it is inside the 1 to 1.5 N target. The other six arms are _petg in PLA. Plate is sliced only; nothing was sent to a printer; headband.py, slice.sh and stl/ were not touched.

## Numbers

| what | value |
|---|---|
| Estimated print time | 2h 24m 15s |
| Filament volume / weight | 45.34 cm3 / 57.12 g |
| Objects in 3MF | 16 (band, 6 arms, pod_bias_pla, 8 clips) |
| Bed type / temp | Textured PEI Plate / 65 C (first layer 65) |
| Brim | 16 brim features, 12 mm outer_only |
| Supports | 0 |

## For the main session

Optional: handoff.md plate table could list v4_long_full_dry_pla_a1 (dry set: _petg arms in PLA plus pod_bias_pla, 2h24, 45.3 cm3, 57.1 g) as superseding v4_long_full_pla_a1, which carries the wet _pla springs. The pod_bias_pla part now has no boss (3.0 thick at the bolt), so with covers it sits on the keystone notch floor; with pad caps only, the centre station needs pad_cap_centre. The old v4_long_full_pla_a1 plate was sliced before the generator changes and still has the old pod_bias with boss; it is not regenerated.

## Open

- Mixed plate (six _petg arms plus pod_bias_pla) is the choice next-pass.md recommended; Kai had it flagged as his call.
- Band and clips on this plate come from the regenerated stl/ (2026-11-28 01:01), so the band is the current one; the earlier v4_long_full_pla_a1 plate is older and untouched.
- Not looked at in a slicer preview; only the 3MF/gcode metadata was checked. The 8 clips are placed as one-per-object; nothing verified about plate fit beyond the slicer arranging all 16 on one plate.

## Files

- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/print/v4_long_full_dry_pla_a1.3mf`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/print/v4_long_full_dry_pla_a1.gcode`
