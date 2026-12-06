# Test plate 2: the stones that did not fit, and the ear caps

Kai's verdict on the eye project's v12 stone plate, 2026-11-26:

- **Fits:** purple, grey, white moon, green.
  - **"Purple" is the pink carriage** (`tum_pink`). It was settled by elimination and by its photo, not by a file that says so. The v12 plate held carriages for green, gray, yellow and pink. Kai named purple, grey, green, yellow and the white moon, so purple can only be pink. The photo (`1.webp`) shows a pale lilac stone. Kai can confirm it in one word. Source: `../master/docs/pass7/studies--study-stone-seats.md`.
- **Yellow:** "pretty close. It just needs to be a little bit smaller."
- **Green moon:** "needs smoothing out ... needs to be completely pointy as well"; "the green is smooth, not bumpy".
- **Star:** "too big for the star pocket ... it will sit on it well, but that's not holding it in the same way".

He also asked for the two ear caps and any other small tests to go on the plate. This plate reprints only what failed, and adds the caps.

![the plate as the slicer laid it out](print/test_plate_v2_preview.png)

## Print this

**`print/test_plate_v2_pla_a1.3mf`**

| setting | value |
| --- | --- |
| printer | A1, 0.4 nozzle |
| bed | textured PEI, 65 °C |
| profile | PLA, the crown's flat profile (0.2 mm layers, 3 walls, 15% infill) |
| support | none |
| brim | 5 mm |
| time | 56 min |
| filament | 17.9 g |

Kai printed it himself, and read it on 2026-11-27 (below, "What it showed").

| piece | what it tests | what to tell me |
| --- | --- | --- |
| `stone_plaque` | the star and both moons in pockets on one flat face, laid out as on the master's front plate. Star at **1.10×** its old size, green moon smoothed with its horns drawn out, white moon unchanged | which stones drop in, which rattle, which pinch; whether the green moon's horns now go all the way in |
| `star_ring_107` (one notch) | the star at **1.07×** | does the star go in? |
| `star_ring_113` (three notches) | the star at **1.13×** | does the star go in, and how loose is it? |
| `carriage_yellow_v2` | the yellow holder with its seat **0.6 mm narrower** (21.6 against 22.2) | still too much room, or right? |
| `ear_cap_left`, `ear_cap_right` | the tapered caps at the 0.15 mm fit the ladder settled, never printed before | how they fit the electrode, which side the wire leaves, and whether the taper is on the right face |

The stones that already fit are not reprinted.

## Why the star pocket grows 10%

The old pocket came from a photo trace, scaled so the star stood 35.0 mm tall. That 35 was Kai's caliper reading "tip to opposite flat": 34, 34, 35, 35 and 35 mm. Two things say the real star is bigger than that:

- **The photo of it sitting on the v12 bezel.** The stone's tips reach the outer edge of the bezel wall, about 1.6 mm past the edge of the pocket. Measured against the bezel's two screw holes (30.24 mm apart), the tips come out at 21.0–21.8 mm from the centre against the trace's 19.2. Measured against the wall it sits on, it is 1.10×.
- **The calipers.** Read as tip to the opposite *valley*, Kai's 34.6 mm mean gives 1.09×. Read as the full height, which is how the trace used them, it gives 0.99×, and that size did not go in.

So the plaque's star is 1.10×, and the two rings bracket it at 1.07× and 1.13×. Each is still cut 2% over plus 0.6 mm all round, like the old pocket. Whichever ring the star drops into snugly is the size to use.

**What this does to the master:** at 1.10× the two moons no longer fit between the eye's four front screws. With the screws ignored, which is how the plaque is laid out, the plate is 84.5 mm across instead of 81.5. Keeping the screws and sliding the moons past them makes it about 101 mm. The next master pass has to choose, and it is redesigning that front as one wooden piece anyway.

## Why the yellow seat narrows

The yellow stone calipers 19.0 mm across, but its trace is 20.0 mm. The other three stones trace 0.06–0.7 mm over their calipers, and they fit. The yellow's extra 1.0 mm is why it rattled.

The trace's short side is squeezed to 19.35 mm, about the middle of the three that fit. The holder is then rebuilt with the eye project's own `stones.py`, so it matches the v12 carriage in every other way. The stone at 19.35 mm has 0.73 mm of room at its tightest point, the same as the v12 seats gave their traces.

Two differences from v12:

- **Ears:** both ears sit flat on the bed, where v12 dropped one 0.8 mm, so it needs no support.
- **Room:** the trace as photographed would have only 0.43 mm of room. That is the point, since the trace is wider than the stone.

## Why the green moon's pocket changed

**Smoothing.** The traced outline has dents where the photo's red velvet showed through the clear stone's edge, and the pocket copied them as bumps on its wall. The master already smooths them out ([crest-smoothing.md](../master/docs/crest-smoothing.md)), so the plaque uses the master's pocket.

**The horns.** "Completely pointy" means the stone's horn tips must never meet the end of the pocket. So both horn ends are drawn out 1.0 mm along the horn, tapering to a point over 4 mm of edge. The tips are taken as the two ends of the straight line across the moon's mouth.

![the green moon's pocket](green_moon_pocket.png)

On the plaque the pocket is 20.4 × 32.3 mm, against 19.35 × 32.25 before.

## What it showed

Kai printed it and read it on 2026-11-27: "the smallest star pocket, and the moons that were part of the overall moon mount shape was best the other ones fitted well".

| piece | his answer | what changed in the master, the same day |
| --- | --- | --- |
| `star_ring_107` | the smallest star pocket: the one that fits | `STAR_SCALE` 1.07 in `master/tools/crest_layout.py` |
| the plaque's moons | best | `HORN` 1.0 on the green moon, smoothing kept; the white moon unchanged |
| `carriage_yellow_v2` | fitted well | `STONES["yellow"]` (21.6, 26.5) in `master/fusion_master.py`, from (22.2, 26.7) |
| the ear caps | read as fitted well: "the other ones" | nothing yet; confirm, then `../ear_cap/README.md` |

So the plaque's star, at 1.10×, was the looser fit, and the 1.13× ring looser still.

**The ear caps on this plate had the old taper, thick at the head.** On 2026-12-01 Kai said the taper goes the other way, and the caps were rebuilt with the tail thick (`../ear_cap/README.md`, "Taper reversed"); `preview.py` reads `../ear_cap/stl/`, so a rerun would now draw the new caps on this plate. The slice command below read the same folder, so re-slicing would have quietly put the new caps on this plate too. It now reads `../ear_cap/stl/before_taper_reversed/`, which holds the caps as printed: the same meshes as in this plate's 3MF (856.43 and 856.44 mm³).

**All three answers are now in the Fusion master**, and not only in the builder script (`build_plate.py`, `yellow_carriage.py`, `crest_layout.py`). The seventh pass built them on 2026-11-29: the star and moons were reseated on the front plate (the star at 1.07×, a further 1.5 mm up, `STAR_X0` 25.5), and the four stone carriages were rebuilt from the verified seats, which include the yellow one at 21.61 × 26.51. The record is `../master/docs/pass7/BUILT.md`. **The master document has not been saved.** It holds passes five, six and seven, unsaved, on top of version 7. Nothing has been printed from it.

At 1.07× the moons still did not fit between the eye's four v63 screws. So the screws moved, six of them now. The plate was 84.1 mm across on the sixth pass and is 85.1 since the seventh, when the star went up 1.5 mm. That is in the master's README, "The screws", and the plate is now part of one wooden front.

## Rebuilding

```bash
~/.local/share/crown-gaze-venv/bin/python -I hardware/print/test_plate/yellow_carriage.py
~/.local/share/crown-cad/bin/python -I hardware/print/test_plate/build_plate.py
```

The yellow holder needs matplotlib, through the eye project's `stones.py`, and only the gaze venv has it. The rest needs build123d, in crown-cad.

Then slice from `hardware/print/test_plate/`. `--outputdir` must be absolute:

```bash
/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer --load-settings "../headband/print/profiles/a1_machine.json;../headband/print/profiles/a1_process_flat.json" --load-filaments "../headband/print/profiles/a1_filament_pla.json" --curr-bed-type "Textured PEI Plate" --arrange 1 --slice 0 --export-3mf test_plate_v2_pla_a1.3mf --outputdir "$PWD/print" stl/stone_plaque.stl stl/star_ring_107.stl stl/star_ring_113.stl stl/carriage_yellow_v2.stl ../ear_cap/stl/before_taper_reversed/ear_cap_left.stl ../ear_cap/stl/before_taper_reversed/ear_cap_right.stl
```

Then draw the preview:

```bash
~/.local/share/crown-cad/bin/python -I hardware/print/test_plate/preview.py
```

**The plate type.** Without `--curr-bed-type` the slicer picks "Cool Plate", which sets the bed to 35 °C. Kai's plate is textured PEI, which wants 65 °C.

**Arc moves.** The profile turns arc fitting on, so the G-code is full of arc moves (G2/G3). A reader that only follows straight moves (G1) draws the walls as nonsense. `../pendant/plate_svg.py` follows arcs since this plate.

## Files

| file | what |
| --- | --- |
| `build_plate.py` | the plaque, run through `../master/tools/crest_layout.py` with its dials set, and the two rings |
| `yellow_carriage.py` | the yellow holder, through the eye project's `stones.py`, which is read and not edited |
| `preview.py` | the top view above, from the sliced file's placements |
| `crest_test.json`, `crest_test.png` | the plaque's layout, in the master's format and picture |
| `green_moon_pocket.png` | the green moon's new pocket over its outlines |
| `stl/` | the four pieces built here; the ear caps as printed are in `../ear_cap/stl/before_taper_reversed/` (`preview.py` still reads `../ear_cap/stl/`) |
| `print/` | the sliced plate, its G-code, and the pictures |

## Not verified

- **The star's size** rests on a photo and on one reading of the calipers. The rings are there because of that.
- **The slicer profile** is the crown's (0.2 mm layers). v12 used the eye project's 0.12 mm one, and holes can come out a few hundredths different between the two. The ear caps' 0.15 fit was found on this profile.
- **The brim** also fills each ear cap's open side, as it did on the ladder that printed well. Clean it off the inside edge before trying a cap.
- **What "put it on the other side ... so it's completely put on the same plane" meant.** It is taken here as all three carved stones in one flat face, which is what the plaque is. Kai's verdict on the plaque did not say otherwise.
