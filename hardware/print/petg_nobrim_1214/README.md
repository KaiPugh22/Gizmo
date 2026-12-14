# Wing PETG tubes, no brims (2026-12-14)

Kai, 2026-12-14: "can we do PETG spaces with no brim, because the hole's really hard to get in it. Just like the tiny
little ones used for the leaves. There's loads of them." Read as every small PETG tube on the wing, reprinted with no
brim, so there is no brim stub or first-layer flare at the tube's end to bind in a bore or on the M3.

| part | size | qty | goes |
| --- | --- | --- | --- |
| blade bearing tube (green) | 4.0 × 3.1 × 2.1 | 8 (6 + 2) | on the pivot post, one in each blade's 4.1 bore |
| follower sleeve (orange) | 3.0 × 2.1 × 2.95 | 8 (6 + 2) | on each blade's M2 follower screw, in the cam slot |
| turntable sleeve (blue) | 4.0 × 3.1 × 4.1 | 4 (2 + 2) | through the leaf's 4.1 bore |

- **SD card:** `Wing_tubes_nobrim_A1_PETG_bbs.gcode.3mf` (also `../card_1210/TUBES_NOBRIM.gcode.3mf`). **16 m 49 s,
  0.32 g PETG**, 43 layers (0.20 first, then 0.12), up to 4.10.
- **Bambu Studio:** `Wing_tubes_nobrim_1214_for_Bambu_Studio.3mf`, unsliced.
- **Settings:** as `../sleeves_1213` (one Arachne bead of 0.45 per layer, elephant-foot compensation 0, PETG 245/70,
  `../profiles_a1` 0.12 grip) with `brim_type` no_brim on every object. Read back: 0 brim, 0 skirt, 0 ironing; all
  20 objects on layer 1. `check_plate.py`: OK. Picture: `plate.png`.
- **Risk:** each tube stands on a single 0.45 ring. PETG holds hard on textured PEI at 70 °C, but if one is knocked
  over, the spares cover it. Let the bed cool before lifting them off.
- **If a bore still grips the screw:** the first layer is squashed a little; twist a 3.1 (or 3.2) drill through by
  hand from the bed end. Then the hand-finishing notes in `../sleeves_1213/README.md` apply (grease; columns snug only).
- Supersedes for fitting: `../sleeves_1213` (`TUBES_PETG`) and the follower sleeves on `../petg_1212` (`PETG_1212`).
