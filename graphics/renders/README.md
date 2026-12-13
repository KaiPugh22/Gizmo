# Crown renders

Pictures of the crown made straight from the Fusion master: one of the whole thing assembled,
and three exploded views — the eye mechanism, the eye actuation and the wing actuation.

Three files do it, and each has one job.

| File | What it is |
|---|---|
| `fusion_export.py` | runs inside Fusion; writes every body as an STL in its assembled position, plus a manifest |
| `scene.toml` | the whole look: materials, which part gets which, and what each view shows |
| `render.py` | runs inside Blender; builds what `scene.toml` asks for and renders it |

Pictures land in `out/`. Nothing here is hand-placed, so a change to the CAD is two commands
away from new pictures.

## Re-render after changing the look

Edit `scene.toml`, then:

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b -P render.py -- --view all
```

That is a draft: half size, few samples, about five seconds a view. Use it to check a change.
For the real thing add `--quality final` (a few minutes a view) or `--quality print` (twice
the size again, for a picture that fills an A3 page). `--view wing_actuation` renders one.

`--save-blend` also writes each scene as a `.blend` to `~/.cache/crown-render/blend/`, to open
in Blender and adjust by hand. Those are large, which is why they are not in the project.

## Re-export after changing the CAD

With the master open in Fusion, run `fusion_export.py` from Scripts and Add-Ins. It only reads
the design: nothing is created, moved or saved. It takes about fifteen seconds and rewrites
`~/.cache/crown-render/meshes/`, then render as above.

The meshes live outside `~/Documents` on purpose. That folder is iCloud-synced, and an
evicted mesh makes a later Blender run hang without a word. They are derived data, so a
cache is the right home for them.

## Changing things

Everything is in `scene.toml`, and its comments explain each setting where it is used. The
common changes:

- **A colour or a finish** — the `[materials.*]` tables. Colours are sRGB hex. Sizes are real
  millimetres: `ring_mm` is the spacing of the oak's figure, `layer_mm` the height of a print
  layer, `brush_mm` the width of a brushing streak. Textures are drawn at those sizes on the
  part, so they stay right at any zoom.
- **What a part is made of** — the `[[rules]]` list. Each rule is a pattern and a material,
  tried in order, first match wins. A part is matched on `top/sub/body`, lower case, as named
  in the Fusion browser.
- **A camera angle** — `camera` in the view. `azimuth` swings round the crown from dead ahead,
  `elevation` lifts it. The camera always backs off to fit.
- **The lighting** — the `[lighting]` table sets it for every view, and a view can override
  any of it in its own `lighting`. The overall view does: it is lit low-key, like a product
  photograph in a dark room, with real depth of field (`fstop` in its `camera`). The
  exploded views keep the brighter, even light they were approved in. To give them the
  same treatment, copy the overall view's `lighting` line into theirs.
- **How far a view explodes** — `explode` in the view. `gap_mm` is the step between levels.
- **One part in the wrong place** — add a `moves` entry to the view's `explode`:
  `moves = [{ match = "eye_pitch_seat*", offset_mm = [0, 0, 12] }]`.
- **A new view** — copy a `[views.*]` table, rename it, change `show`.

## How the explode works

A view names an axis, usually by pointing at two parts (`axis_between`) or at the parts along
a shaft (`axis_from`). Parts are sorted along it, and in `levels` mode each distinct level
steps one `gap_mm` further out. That opens a stack evenly however tightly it was packed.

`clear` mode is for parts that nest, such as the eyeball inside its lids inside the oak
front. A fixed step cannot free them: it leaves the eyeball half inside the lid. In `clear`
each layer is set down past the one before by its real depth plus the gap, so nothing
overlaps along the axis. `sort_shift` then puts a housing ahead of what it encloses, since
that is what comes off first even though its middle lies further back.

Fasteners do not make levels. They ride at whatever the stack is doing where they sit.
Without that, every screw head adds a step and the stack runs to three times the length of
the thing it came from.

`tilt_to_axis` stands the camera square-on to the stack and then leans along it, so the stack
runs across the picture and the faces of the parts still show.

`together` names parts that move as one piece. The eyeball uses it: its iris and pupil are
separate bodies in the CAD but paint on the real thing, so they stay on the dome.

## What the pictures do and do not show

They show the master as exported, version 26. A few things follow from that, and are worth
knowing before one of these goes in front of a marker.

- **Materials come from names and from the build docs, not from Fusion.** Fusion's own
  appearances are mostly placeholders. Where the two disagreed the docs won: the sun-ray arms
  are aluminium, the hub covers oak, the stone cradles white PLA.
- **Printed PLA is dark blue**, one colour in `[materials.pla]`. The stone cradles are the
  exception: the build docs call them white, so they stay white.
- **The wing gears are drawn as printed**, because that is what is fitted. `scene.toml` says
  what to change when the cut aluminium ones go on.
- **The master holds the CNC version of some parts**, not what is on the bench: `base_frame`
  rather than the layered base, `rack_plate` rather than the printed rack,
  `eye_yaw_rod_bolted` rather than the bolted link with its button.
- **The pendant is left out of the overall view.** It hangs 330 mm below the band on a cord
  that is not modelled, and fitting it shrinks the crown to a corner.
- **The left hub cover is shown although it is switched off in Fusion**, where it is hidden
  only to see behind it.
- **The stones are translucent, not clear.** Clear glass has nothing to show in a dark room;
  a tumbled stone scatters light inside and holds its colour. `transmission` on each gem
  sets how far toward clear it goes.
- **There is no head.** The overall view shows the overhead strap and the band round the
  back instead, which give the crown its shape. They are reference ribbons in the master,
  drawn here as black webbing: the docs give the width, 20 mm, but no colour.
- **Fine surface detail is switched off in the overall view** — print layer lines and the
  weave of the webbing. From that far off both are finer than a pixel, and drawing them
  only scatters light.
- **Not modelled, so not drawn:** the wiring, the electrodes and the BC-EYE board, which is
  a 12-triangle placeholder in the master.
- **Grain and layer directions are guessed from each part's shape**: grain along its longest
  direction, layers stacked on its thinnest. Right for most parts, not checked for each.

## Requirements

Blender 5.0 at `/Applications/Blender.app`, and Fusion with the master open for an export.
No add-ons, no image textures, no network.
