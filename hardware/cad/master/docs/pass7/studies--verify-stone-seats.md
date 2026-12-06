# verify:stone-seats

Agent report, copied as it was returned (studies). Not edited.

**Verdict: holds**

## Defects

### minor: The doc calls the floor between the seat and the light tube 'the stone's ledge' and says the carriage 'rests the stone on a 3.0 ledge'. The stone itself sits 0.8 inside the seat, so it overlaps the floor by about 2.2 on the carriage and by 2.21 to 3.26 in the master.

- **Evidence:** carriage(): led = offset(seat, 3.0), measured from the seat, not the stone. My tube-in-stone distances are 3.214 / 2.441 / 3.262 / 2.211. The comparison 'at least the carriage's 3.0' is still valid because both sides are measured from the seat, so the conclusion holds. Only the wording is off.
- **Fix:** In docs/stone-seats.md, call it 'seat edge to tube (the carriage's seat edge to aperture was 3.0)', or add that the stone itself overlaps the floor by 2.21 to 3.26 against about 2.2 on the carriage.

### minor: Yellow's turned_deg (+175.00) is the turn of the squeezed trace. The raw photographed yellow trace would turn by +173.15, because the squeeze moves the longest chord. The doc does not say this.

- **Evidence:** kabsch_deg(traced(rotate=False), traced()) on the unsqueezed tum_yellow gives 173.147 deg, det +1. On the squeezed trace it gives 175.0, residual 0.0005 mm. The seat itself matches the printed v2 carriage, so nothing built from it changes.
- **Fix:** Add one line to the yellow note: 'turned_deg is for the squeezed trace; the photographed trace's long axis is 1.85 deg away'.

### minor: Prong slab loops break the brief's 200 to 360 point contract (116 to 240 points). This is disclosed in the doc and in for_main.

- **Evidence:** My count: green 116 to 240, gray 125 to 240, yellow 119 to 240, pink 123 to 240. A short slab at 0.05 minimum spacing cannot reach 200 points, and the minimum gap of 0.050 holds.
- **Fix:** None needed beyond what the doc already says. The main session should draw slabs as polylines (the doc's suggestion), not a spline through every second point.

### minor: docs/stone-seats.md says only 'run with the gaze venv' and gives no command. The exact command is in the tool's docstring, as a path relative to the Gizmo root.

- **Evidence:** Run from the Gizmo root, the docstring's command '~/.local/share/crown-gaze-venv/bin/python -I hardware/cad/master/tools/stone_seats.py' reproduces the JSON byte for byte (checked through an equivalent copy in scratch).
- **Fix:** Put the full command in the doc's 'Tool:' line.

## What was checked

- Reproducibility: I copied software/utilities/stone_seats.py into my scratch folder, at run/master/tools/, with test_plate symlinked so its relative paths resolve. I ran it from a clean shell (env -i, gaze venv, -I). It ran in 43 s, and its stone_seats.json and stone-seats.png are byte-identical to the published ones (cmp).
- Independent seats, my own script (check.py in my scratch folder): green, gray and pink come from S.carriage(c, S.angular(S.traced('tum_'+c, close_r=2.0)), t). Yellow comes from exec'ing test_plate/yellow_carriage.py itself with only its STL path redirected to scratch. It printed seat (21.61, 26.51), down from v12's (22.21, 26.71), and fits of +0.73 for the squeezed stone and +0.43 for the photographed trace. JSON stone and seat loops against mine: under 0.0001 mm both ways for all four, with equal areas.
- Printed STLs: every JSON seat point lies within 0.00007 mm of a z = 2.0 vertex of carriage_green/gray/pink.stl (c2/stones) and test_plate/stl/carriage_yellow_v2.stl.
- Mirror test: the JSON loops mirrored in x or y miss carriage()'s loops by 1.14 to 2.96 mm, against 0.0001 mm unmirrored. stones.fits() of the raw traces.json trace in the JSON seat, which searches all turns: green +0.705, gray +0.732, pink +0.701, yellow +0.432. The mirrored trace gives -0.385, -0.062, +0.142 and -0.280. trace.py flips image y to y-up (c[:,1] *= -1), so traces.json is the photo as seen, not mirrored.
- turned_deg: traced(rotate=False) turned by +turned_deg matches traced() to 0.0006 mm (green, gray, pink) and 0.0005 mm (yellow, on the squeezed trace). One degree off gives 0.22 mm, and mirror-then-turn misses by 0.68 to 1.30 mm. Sign: anticlockwise positive, as the doc states.
- Purple = pink: 1.webp, the photo trace.py uses for tum_pink, shows a pale lilac translucent stone. The v12 plate held carriages green, gray, yellow and pink. Backlog and test_plate README list 'purple, grey, white moon, green' as fitting. Elimination plus the photo holds.
- Yellow squeeze is applied: WIDTH 19.35, and the seat box 21.61 x 26.51 equals the master's current STONES['yellow'] and the v2 STL.
- Contract, stone/seat/outer: closed with no repeated first point, anticlockwise, 240/240/215 to 236 points, minimum gap 0.054 mm (gray seat), 0 self-crossings by my own segment test.
- Contract, prongs: 32/40/32/40 slabs, 116 to 240 points (below 200, disclosed), minimum gap 0.050, 0 crossings, all anticlockwise. z0 starts at 1.0 (collar top). Max z1 = prong_top = 0.75 x thick: 8.25 / 10.50 / 8.25 / 10.20. This matches carriage() prong_h minus base 2.0.
- Outer: every JSON outer point lies on carriage()'s outer to 0.0001 mm. Carriage outer to JSON is 0.07 to 0.39 mm only at the cut swallowtails (gray worst). Cut points outside the result: 0 to -0.0136, so none lie outside.
- Clearance: stone to seat is 0.800 min, 0.806 to 0.821 max, with the stone fully inside on all four. That is the printed carriage's FIT 0.8, unchanged.
- Light tube Ø12: the origin is inside every stone, and the tube is inside the stone outline by 3.214 / 2.441 / 3.262 / 2.211.
- M2 pilots (0, ±8), r 0.8: inside the seat on all four (and inside the stone outline). Pilot edge to seat: 3.544 / 2.051 / 4.315 / 4.270. Pilots sit under solid master floor: the floor is 2.5, the pilot stops 0.4 under it, and the web to the tube is 8 - 0.8 - 6 = 1.2. 1.0 inside the Ø19.6 spigot. The cup's minimum outer radius (10.61 to 11.69) covers the whole spigot.
- Prongs vs pilots: neither pilot is inside any slab. Edge distance: 5.504 / 3.930 / 5.002 / 5.263.
- Ring overhang: outer radius green 11.614 to 16.353 (2.35 past Ø28, maximum at -123 deg from +x), gray 10.841 to 13.181 (wholly inside), yellow 0.876 past (at +89 deg), pink 1.043 past (at -98 deg). Ring showing: 2.39 / 3.16 / 2.31 / 3.39. All match the report.
- Carriage LED aperture (seat shrunk by 3.0) holds both pilots on green, yellow and pink, and one pilot on gray: [False, True]. This matches the doc's reason for keeping the master's floor.
- Prong slab volumes: re-running the tool's prong_slabs at steps 1.0 and 0.1 gives green 289.2 vs 288.6 and pink 306.4 vs 305.9 mm³, as the doc says.
- Stone box centres are at the origin within 0.011 mm. The doc's other numbers (boxes, fits against MEASURING.md, swallowtail counts 4 to 25, the 0.10 slab edge on green) all match the tool's output and the JSON checks.
- for_main heights: ARM_T + CUP_FLOOR + seat_depth = ARM_T + 3.5 is right. The master constants it relies on (RING_OD 28, RING_BORE 20, spigot 19.6, LIGHT_D 12, CRADLE_SCREW_R 8, pilot r 0.8, CUP_FLOOR 2.5) match fusion_master.py.
