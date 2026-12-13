# Pink stone cradle, bigger hole (2026-12-12)

Kai, 2026-12-12: "Please definitely have the cradle in there, the pink cradle. Could you also enlarge the hole a bit on
that one?" He did not say which hole, so there are two cradles. Put both on the plate and use the one that fits.

![sections, old against new](cradle_holes.png)

| file | what it is | how to tell it apart |
|---|---|---|
| `cradle_pink_led52.stl` (**A**) | the printed pink cradle with the LED bore at **dia 5.2** instead of 5.0. Nothing else changed | flat back |
| `cradle_pink_led52_seat.stl` (**B**) | A, plus the stone's seat eased by **0.15 mm a side** (details below) | **a dot** (dia 1.5, 0.4 deep) in the spigot's back, 5 mm off the bore |

**How "the hole" was read.** The main reading is the LED bore, the only round hole the parts are built around. The 5 mm
LED presses into it, and it prints 0.1-0.15 small (`../../stones/README.md`). A 5.0 bore that is already tight in
PLA is the likeliest reason to ask for "a bit" bigger. The other hole a stone cradle has is the seat the stone drops
into, so B eases that too, in case the stone was what would not go in. The M3 insert holes (dia 4.0 x 5.5 at y +-6.8)
are the same in both. Kai's M2 inserts sit loose in them, but he did not ask about those.

## What changed, measured on the meshes (`check.json`)

- **Bore.** Measured from the mesh at z 1, 3 and 5: dia **5.200** (the printed one 4.998-5.000). The wall between the bore and each insert hole
  is **2.20** (it was 2.30). The insert holes measure 4.0 at y +-6.8, and the spigot keeps 1.0 outside them. A nominal 5.2 bore
  should print about 5.05-5.1, so the LED should still go in snug rather than loose. If it is still tight, a 5 mm drill
  by hand will clear it.
- **Seat (B only).** The seat's 1 mm collar is offset outward 0.150-0.152, so the stone has 0.95 clearance to its traced
  outline instead of 0.80. The jaws' inner faces lean in from the seat at the floor to 1.3 mm inside it at the top (13.2 over the floor).
  The stone is held by the top of that lean: the faces reach into the stone's traced outline from about 8.1 mm up, by
  0.49 at the tips. In B the inner faces move out 0.15 up to the stone's half-thickness (6.8 over the floor), then
  ease off linearly to nothing at the jaws' top. The jaws' outer faces and the cup's outside wall do not move.

  | height over the seat floor (mm) | 1.1 | 4.1 | 6.1 | 8.1 | 9.1 | 10.1 | 11.1 | 12.1 | 13.1 |
  |---|---|---|---|---|---|---|---|---|---|
  | jaw face into the stone's outline, printed (mm, + = into the stone) | -0.69 | -0.40 | -0.20 | 0.00 | +0.10 | +0.19 | +0.29 | +0.39 | +0.49 |
  | the same, B | -0.84 | -0.55 | -0.35 | -0.12 | 0.00 | +0.12 | +0.24 | +0.36 | +0.49 |

  So the jaw tips, the part that holds the stone, are where they were. The easing is all below them, where a stone a
  little bigger than its photo trace would wedge before it reached the floor. **B does not loosen the hold.** If the
  stone would not go past the tips at all, B will not fix that, and bending the jaws (the reason they were made taller
  on 2026-12-01) is still the way.
- **Against the printed mesh** (`../../crown_bits_1209/build/c2/print/parts/cradle_pink.stl`), sampled 20000 points
  each way. A differs only at the bore: 0.100 there, at most 0.026 anywhere else. B differs at the bore (0.100), the seat
  and jaw faces (0.156) and the dot (0.40), and at most 0.029 anywhere else. Those 0.026-0.029 maxima are two
  points on the cup's outside wall at (-11.03, 2.3), on a 0.1 mm notch in the seats file's outer outline. The old mesh's
  lightening smoothed the notch over and these keep it. The full-detail rebuild agrees with the printed mesh there to
  under 0.012 everywhere except the bore. Volume (shells summed): printed 2912.15 mm3, A 2902.01 (-10.13; a 0.1 wider bore
  over 6.3 mm should remove 10.09), B 2858.38 (-53.77).
- **Size and pose.** Both are 23.41 x 30.00 x 19.50, the same as before, with z min 0 and the spigot's back on the bed, ready to place as they are.
- **Mesh.** A 24688 triangles, B 25984. All coordinates are finite. Each has 197 closed shells: the base, plus 196 jaw slabs that overlap on
  purpose (`../../stones/README.md`, "How the jaws are built"). Every edge is used twice, orientation is consistent, no shell is inside-out,
  and there are no zero-area triangles (smallest 2.2e-6 mm2).

## How they were made

`make_cradles.py build` reads the print generator, `../../../cad/master/tools/stone_cups_print.py`, skips its top level
and runs its `cradle()` with `LED_BORE_D` = 5.2 on the pink entry of `../../stones/stone_seats_print.json`. Neither file
is edited. For B it offsets the seat outline and moves the jaw slabs' inner points before the call, and cuts the dot
afterwards.

**Lightening.** `lighten_cradles.py` used manifold3d, which is not installed on this Mac now, and nothing could be
installed. So the outlines are simplified before building instead (Douglas-Peucker, 0.0045 mm), and curved faces are
tessellated to 0.0045 mm. A full-detail build (132k and 142k triangles, kept in the scratch folder) was checked against
each light STL, 20000 points each way: at most **0.0044** for A and **0.0045** for B, under the 0.005 asked.

```bash
CAD=~/.local/share/crown-cad/bin/python; VIZ=~/.local/share/crown-gaze-venv/bin/python
$CAD -I make_cradles.py build; $CAD -I make_cradles.py check; $VIZ -I make_cradles.py png
```

## Slicer settings

Use the per-part overrides of the last pink cradle plate (`../../cradle_pink_1211/layout_cradle_pink.json`). They were
the yellow cradle reprint's, and they still apply to both, because the footprint (the dia 19.6 spigot) and the cup's overhanging
rim are unchanged:

`brim_type outer_only, brim_width 5, enable_support 1, support_type tree(auto), tree_support_auto_brim 0,
tree_support_brim_width 0, support_object_first_layer_gap 5.2, wall_loops 3, support_object_xy_distance 0.5`

Before, these were sliced at 0.12 mm with the bed-grip profile. B's dot is a 1.5 mm hole in the bottom face, so the
first two or three layers print round it and then bridge over it. It is not inside a print-in-place gap, so the brim is not affected.

**Not done here:** neither cradle has been sliced or printed. The plate is built and sliced elsewhere.
