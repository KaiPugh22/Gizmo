# Review: geometry and fit of the design D inlay program (2026-12-13)

Reviewer lens: do the cuts make exactly design D, on the right inlay, the right way round, at the right depths; are the
outlines exact with the 0.08 fit and R2.0 corners; are the holes open with no slug; 1.0 edge clearance, 0.35 land,
survival after 0.05 of sanding.

Reviewed: `nc/pendant_inlays_D_ALL_IN_ONE.cnc` (1220 lines), `nc/restart/from_section7_finishing.cnc`, README.md,
sheet.png, against `hardware/cad/pendant/inlays` (inlays.json, engravings.py `design_D`, `proposals/D_*.png`).
Nothing in the job was edited.

## Verdict

**The geometry is right.** My own simulation of the posted G-code makes design D on the right inlays, with no mirror
and the right depths. The outlines are exact, the corners are R2.0, both holes go through, and there is no slug and
nothing loose. The writer's geometry claims all hold.

There is one **major** gap, in the process rather than the moves. The header never asks for the depth of the oak
panels. The README's claim that every feature survives sanding assumes a 2.00 panel and only 0.05 of sanding. There
are also three minor points. None of them needs a move changed.

## How I checked (independent of `inlays_sim.py` / `inlays_check.py`)

I wrote my own parser and height map. Nothing was reused from the writer's sim or check, or from `design_d.py`.

- **Parser.** G0, G1, G2 and G3, with incremental I and J, helical Z and full circles.
- **Moves to segments.** Arcs are chorded with a sagitta of 0.0003 or less. Every piece changes Z by 0.002 or less, so
  ramps, helices and tapers are followed.
- **Grid.** 0.01 mm over X 0–50, Y 0–46.
- **Tools.** T1 is a flat disc of r 1.5875. T2 is a cone, z + max(r − 0.15, 0)/tan 15°.

The reference is `engravings.design_D()` run on `inlays.json`, rasterised on the same 0.01 grid. Fills use the design's
own lambdas, supersampled 5× before the distance transform, and lines use engravings.render's closest-point formula. As a
second reference I sampled the sim at the pixels of the actual `proposals/D_top.png` and `D_bottom.png` files.

The outlines were checked analytically, from the posted T1 moves:

- the signed distance of every T1 point below Z0 to each rounded-rectangle outline;
- the distance from each of 32,000 outline points to the nearest finishing-lap segment.

I also ran the writer once in a scratch copy of the repo, with
`--measured "bottom=38.74x13.63,top=38.73x13.12" --sheet 2.04`, so the real CAD folder was not touched. I then
re-simulated that output.

## Results

| Check | Result |
| --- | --- |
| Engraving vs design, top inlay | never more than 0.0012 shallower. The worst "deeper" is 0.019, at a crescent horn tip, and is raster sensitivity (the cone slope is 3.7 mm/mm there). No area off by more than 0.02. |
| Engraving vs design, bottom inlay | never more than 0.0012 shallower. Deeper by up to 0.046 on the two 0.99 rays and 0.029 on the four 1.6 rays: 1.81 mm², all at ray tapers. This is the 0.15 flat tip on a taper, as the README says. |
| Footprint at the surface | sim-only 0.033 / 0.016 mm², design-only 0.007 / 0.005 mm²: boundary cells only |
| Against the PNG depth maps as shipped | mean \|diff\| 0.0012 as placed. The bottom inlay mirrored in X or Y gives 0.0113, with p99 0.26. So the sun's pinwheel (long ray at +11.25°) is the right hand, not mirrored. Turned 180° it is identical (0.0012), so the neck arrow cannot be wrong. |
| Right inlay | moons on the inlay at Y 27.32–40.26, sun on Y 4.675–18.12, as in inlays.json "top" and "bottom" |
| Fill floors | every cell inside each moon's lit shape is at 0.450 (flat floor, nothing missed). Limbs are 0.200 along their length. |
| Engraving's surface edge to the outline | least 1.001 (bottom, long-ray tips) and 1.47 (top); the rule is 1.0 |
| Metal between separate surface cuts | bottom: 0.995 between rays, 0.569 from the rays to the sun hole. Top: 0.388 (each crescent to its own limb, which the design counts as one figure; still over 0.35) and 1.16 from the moons to the full-moon hole. |
| Holes | every cell with r < 3.1645 is at Z −2.15 on both. The hole is 6.33 (orbit 1.5775 + 1.5875); the design's 6.35 less 0.01 a side, as disclosed. No core and no slug. |
| Outline wall | no T1 point below Z0 comes closer than R to either outline (least −0.00000). Every one of the 32,000 outline points is exactly R from the finishing lap (error 0.0000 / −0.0003, the chord sagitta). So the parts are 38.541 × 13.445 and 38.541 × 12.941 with R2.0 corners (arc R3.5875 about 6.675, 16.120 and so on), that is, panel −0.16 = 0.08 a side. |
| Finishing lap | full depth Z−2.6, the whole wall from 0 to −2.0 in one climb (G2) lap, lines 1179–1211. It enters down the R+0.15 channel in air, with a quarter arc r 0.15 onto the wall. |
| Pieces after the program | three solids: the frame, the bottom inlay (X 4.68–43.22, Y 4.68–18.12) and the top inlay (X 4.68–43.22, Y 27.32–40.26). Nothing else. Cut extents X 1.35–46.54, Y 1.35–43.59. |
| Z 0.5 high, sheet 2.05 (T1 only) | still three pieces, both inlays free. The holes are blind at −1.65, as the README says. |
| Rapids | no G0 removes material in my sim |
| `--measured` rebuild (scratch copy) | inlays 38.580 × 13.470 and 38.570 × 12.960 (panel −0.16), with the top inlay moved to y0 27.345. Engraving vs design is the same as above (0.046 short rays, top within 0.010). Wall exact, 3 pieces, levels to −2.64 / holes −2.19 for the 2.04 sheet. |
| Restart 7 | the same moves as the main program from line 1177 (only the first rapid carries Z20) |

## Findings

### MAJOR 1: the panel depth is never measured, and the sanding claim assumes 2.00

- **What.** Header line 4, "MEASURE FIRST", asks for the sheet thickness and the panels' W × H only.
- **What the CAD folder says.** The inlays README, "Measure before cutting", steps 1 and 3, says to measure "width,
  height, and depth at the middle". If the depth is under 1.95, the plate stands proud and the program "would need to
  face its back".
- **Why the depth may be short.** The pendant README, "What there is to sand", allows 0.5 off the front face, which
  leaves the panels 1.5 deep. The front was cut on 2026-12-02 and may already have had its fuzz sanded.
- **What the README claims.** README lines 255–260 cite "Flush", which allows up to 0.10 proud, and then work only
  0.05 of sanding: "every feature still ≥ 0.15".
- **How much is lost.** The amount sanded off the plate is (sheet − panel depth) + the glue line, about 0.03–0.05.
  The program cuts every limb and every ray tip only 0.20 deep, and the shadings 0.45.

| Sheet | Panel depth | Sanded off the plate | Limbs and ray tips left | Shadings left |
| --- | --- | --- | --- | --- |
| 2.05 | 2.00 | about 0.10 | 0.10 | 0.35 |
| 2.00 | 1.85 (0.15 sanded off the oak) | about 0.20 | nothing | 0.25 |

So the limbs and ray tips are gone in the second case, and the README's "0.05" misleads.

**Fix (no move changes):**

1. Add "and the depth at the middle of each panel, built for 2.00" to the header's MEASURE FIRST and the README setup.
2. State the rule: sanded = sheet − depth + 0.04.
3. If that is over about 0.08, either use thinner stock or deepen the engraving. A `--proud P` option that adds P to
   every T2 depth gives back exactly design D's groove profile once P has been sanded off. A V-groove deepened by P and
   sanded by P is the same groove. The land and edge rules then need checking at the pre-sanding surface, where each
   groove is 0.268 P wider a side.
4. Correct the README's sanding paragraph to the real range.

### MINOR 2: wrong cutter arithmetic in the README

- **What.** README line 227 says "A cutter 0.01 small leaves each inlay 0.02 big, and the glue line 0.07 a side."
- **The right figures.** A cutter 0.01 small in diameter moves each wall out by 0.005. So each inlay is 0.01 big, and
  the glue line is 0.075 a side.
- **The same README uses diameter elsewhere.** It says "a cutter up to 0.02 under size still leaves nothing"
  (line 157; orbit 1.5775 = R − 0.01). So the two statements disagree.
- **No harm to the fix.** The `--fin-offset` rule, "half the excess", is right.
- **Fix:** "a cutter 0.02 small (diameter) leaves each inlay 0.02 big, the glue line 0.07 a side".

### MINOR 3: measuring the inlay on the tape is the weakest way to find the cutter's real size

- **The current advice.** The header (line 10) and the README say to caliper each inlay "before peeling" and, if it
  is over 0.02 big, to rerun `restart/from_section7_finishing.cnc` on the same zero.
- **Why that is weak:**
  - the outside jaws must go 2 mm down into a 3.3 channel;
  - the reading at the top edge includes the climb lap's top burr, which inflates it and can trigger an unneeded
    second lap;
  - any nudge of a freed, tape-only part means the second lap cuts it in the wrong place.
- **A better gauge.** The 6.33 hole is cut by the same T1, with the same runout, before the outline. Its diameter on
  inside jaws reads the cutter directly: effective Ø = hole − 3.155.
- **Fix:**
  1. Read the hole first.
  2. Caliper the inlay at mid-thickness, not over the top burr.
  3. Call a second lap only when the hole and the inlay agree.
  4. Say in the header to press the part down and look for movement first.

### MINOR 4: "CLAMPS ONLY IN THE ORANGE" on sheet.png can be read the wrong way

- **What.** The strong orange lines (`inlays_sheet.py` lines 73–74) outline the parts box, X < 49.6, Y < 46.6. The
  allowed zone is only a faint orange tint over the blank's grey-blue (line 70, alpha 90), and it reads as tan.
- **Why it matters.** At a glance, "in the orange" can be read as inside the orange-lined box, which is where the
  parts are. The numbers in the text are right.
- **Fix:** fill the clamp zone solid orange and the parts box grey, or reword it to "CLAMPS ONLY OUTSIDE THE ORANGE
  LINES: X ≥ 49.6 or Y ≥ 46.6".

## Not findings (checked and accepted)

- **The 0.046 / 0.029 over-depth on the six short rays.** It is a property of a 0.3 flat tip on a taper, never shallower,
  and it is disclosed as Kai's call. The surface footprint grows by about 0.012 at the tips. The edge clearance is
  still 1.001.
- **The 6.33 hole instead of 6.35.** The reason holds: at an orbit of exactly R, a centre pin stands for any undersize
  cutter.
- **Finishing after freeing.** This is the house practice for 2 mm plates (`wing_blades` README lines 295 and 354).
  The skim leaves 0.15 of clearance on the waste side.
- **The Z-high blind holes.** At Z 0.5 high the T2 engraving cuts nothing either, so the part is spoiled anyway. The
  header's check at the tool change ("every one cut") catches that before T1.

## Reproduction

The scratch scripts are in `/private/tmp/claude-501/s/983004606397/scratchpad/rev/`:

- `sim.py` is the parser and height map;
- `run1.py` makes `H_nominal.npz`;
- `cmp3.py` compares the engraving with the design;
- `png_cmp.py` compares it with the shipped PNG depth maps, as placed, mirrored and turned;
- `outl.py` and `cover.py` check the walls analytically;
- `pieces_chk.py` counts the pieces;
- `zoff.py` runs Z +0.5;
- `mirror/` holds the scratch `--measured` run.

Run them with `~/.local/share/crown-cad/bin/python -I`. The full sim takes about 30 s.
