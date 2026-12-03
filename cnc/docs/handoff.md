# Carvera Z1 in Fusion - start here

A Fusion tool library and machine definition for the Makera Z1 (standard, not
Pro), set up for no probe and square/top clamp work holding.

| File | What it is | Installed to |
|---|---|---|
| `../Carvera Z1.json` | tool library, 19 tools, 88 presets | `~/Library/Application Support/Autodesk/CAM360/libraries/Local/` |
| `../Carvera Z1.mch` | machine definition | `~/Library/Application Support/Autodesk/CAM360/machines/` |
| `../tools/build_library.py` | regenerates the library and `feeds-and-speeds.md` | - |
| `../tools/build_machine.py` | regenerates the machine definition | - |
| Makera `Carvera.cps` | official post, attached to the machine | `~/Library/Application Support/Autodesk/Fusion 360 CAM/Posts/` |

Both are already copied into Fusion's local folders. If Fusion was running when
they were installed, restart it (or reopen the Tool Library dialog) and they
appear under **Local > Carvera Z1** and **Machine Library > Local > Carvera Z1**.
Both were loaded back through Fusion's own CAM API to confirm it parses every
tool, preset and axis limit.

Read next: [toolpath-strategy.md](toolpath-strategy.md) for how to lay out any
job (one feature at a time, contours round outlines, the freeing cut last),
[feeds-and-speeds.md](feeds-and-speeds.md) for the numbers and the
model behind them, [machine-setup.md](machine-setup.md) for the machine
definition and the post processor.

## The tools

| T# | Tool | Type | Cutting dia | Flute len | Shank | OAL | Flutes | Notes |
|---:|---|---|---:|---:|---:|---:|---:|---|
| 1 | Makera Spiral "O" 1F (metal) - Z1 stock bit | flat end mill | 3.175 | 12 | 3.175 | 38 | 1 | |
| 2 | Makera engraving bit (metal) - Z1 stock bit | chamfer mill | 3.175 | 5.36 | 3.175 | 38 | 1 | 30 deg incl, 0.3 mm tip |
| 3 | Makera chamfering bit - Z1 stock bit | chamfer mill | 3.175 | 1.54 | 3.175 | 38 | 2 | 90 deg incl, 0.1 mm tip |
| 4 | Genmitsu corn cob (PCB) 0.8 | flat end mill | 0.800 | 5.5 | 3.175 | 38 | 4 | |
| 5 | Genmitsu corn cob (PCB) 1.0 | flat end mill | 1.000 | 7 | 3.175 | 38 | 4 | |
| 6 | Genmitsu corn cob (PCB) 1.2 | flat end mill | 1.200 | 7 | 3.175 | 38 | 4 | |
| 7 | Genmitsu corn cob (PCB) 1.5 | flat end mill | 1.500 | 8.5 | 3.175 | 38 | 4 | |
| 8 | Genmitsu corn cob (PCB) 1.8 | flat end mill | 1.800 | 9.5 | 3.175 | 38 | 4 | |
| 9 | Genmitsu corn cob (PCB) 2.0 | flat end mill | 2.000 | 10.5 | 3.175 | 38 | 4 | |
| 10 | Genmitsu corn cob (PCB) 2.4 | flat end mill | 2.400 | 10.5 | 3.175 | 38 | 4 | |
| 11 | Genmitsu corn cob (PCB) 2.5 | flat end mill | 2.500 | 10.5 | 3.175 | 38 | 4 | |
| 12 | Genmitsu corn cob (PCB) 3.0 | flat end mill | 3.000 | 12 | 3.175 | 38 | 4 | |
| 13 | Genmitsu corn cob (PCB) 3.175 | flat end mill | 3.175 | 12 | 3.175 | 38 | 4 | |
| 14 | Tapered ball nose R0.5 x 15 | tapered mill | 0.930 | 15 | 3.175 | 38 | 2 | R0.5 ball, 4.15 deg/side |
| 15 | 2 x 12 x 3.175 x 38L up-cut | flat end mill | 2.000 | 12 | 3.175 | 38 | 2 | |
| 16 | 2 x 10 x 3.175 x 38L | flat end mill | 2.000 | 10 | 3.175 | 38 | 1 | |
| 17 | Thread mill M3 x 0.5 (DM153) | thread mill | 2.400 | 9 | **4** | 50 | 3 | 18 teeth, 60 deg |
| 18 | Chamfer mill 3 mm 90 deg | chamfer mill | 3.000 | 8 | **3** | 50 | 2 | 0.2 mm tip |
| 19 | Chamfer mill 3 mm 60 deg | chamfer mill | 3.000 | 8 | **3** | 50 | 2 | 0.2 mm tip |
| 20 | Compression up & down cut | flat end mill | 3.175 | 17 | 3.175 | 38.5 | 2 | min 5 mm depth of cut |

Tool numbers, length offsets and diameter offsets are all set to T#, so a posted
program's tool numbering matches this table.

## Things to know before you cut

**Three tools will not fit your collet yet.** T17 has a 4 mm shank and T18/T19
have 3 mm shanks, against the Z1's integrated 1/8" (3.175 mm). They are in the
library with that warning in the tool name so they do not quietly get selected.

**Do not run a 3 mm shank in the 1/8" collet.** 3.175 - 3.0 leaves 0.0875 mm of
radial slop, and these are sized precision collets that close by a few
hundredths - Makera sell a separate collet per shank size precisely because the
bore is not a range. At best it runs out, at worst a 3 mm chamfer mill pulls out
of the collet at 12,000 RPM. Prices as of 2026-11-25, and collets are
interchangeable across Z1 / Carvera / Carvera Air per Makera's own FAQ:

| Want to run | Needs | Cost |
|---|---|---|
| T17, 4 mm thread mill | Spindle Collet 4 mm (£36) + Bits Collar 4 mm (£13) | £49 |
| T18/T19, 3 mm chamfer mills | 3MM Spindle Collet (£36) + Bits Collar 3 mm (£13), and the product page also lists a 3 mm wireless tail shaft | £49+ |

The 4 mm collet does exist - it is a variant of the "Spindle Collet" product,
not a separate listing like the 3 mm one. The tail shaft the 3 mm page mentions
is an automatic-tool-change part, so it may not apply to a Z1; worth asking
Makera before ordering.

Before buying anything for T17: the DM153 datasheet row for M3 x 0.5 gives a
4 mm shank, which is what the library says. If the one you actually received has
a 1/8" shank (Makera sell the same d2.4 x 9 mm M3 thread mill that way), say so
and it is a one-line change in `build_library.py`.

**Corn cob flute lengths are the published figures for that bit class**, not
measured off your own bits - Genmitsu list the diameters (0.8 - 3.175, 1/8"
shank, 38 mm OAL) but not a per-size flute length. Flute length only affects
collision display and shoulder geometry, never the feeds, so a few millimetres
either way is harmless. Correct them in `build_library.py` if you want them
exact.

**The thread mill is set up as a full-form cutter, 18 teeth over the 9 mm
cutting length.** That is what a d2.4 x 9 mm M3 x 0.5 thread mill normally is,
and it matches the geometry Makera sell for the same thread. Count the thread
crests on the tool before the first real thread: if it turns out to be a
single-point cutter, change `NT = 18` to `NT = 1` in `build_library.py` and
regenerate, otherwise Fusion will cut the thread in one pass that the tool
cannot actually make.

**The tapered ball nose shows a 0.93 mm diameter, not 1.0 mm.** That is Fusion's
convention for tapered ball mills - "diameter" is the extended cone's diameter
at the tip plane, and the ball is carried in the corner radius (0.5 mm). It
matches Autodesk's own sample tapered-ball tools exactly. The taper angle,
4.15 deg per side, comes from the vendor's own formula, the one that reproduces
every published angle in their D6/D8 table.

**Chamfer mill flute lengths** are the cutting cone height for the two Makera
bits (they publish no flute length) and the datasheet's 8 mm for the two 3 mm
bits.

**No coolant, air only.** Every preset is set to `air`, which is what the
AeroDust blower is. Aluminium wants that blower and ideally a mist of something;
dry 6061 with a 150 W spindle will weld chips to the flutes if you let the chip
load drop.

**The compression bit (T20) must never take a shallow pass.** Its bottom ~3 mm
is up-cut and the rest is down-cut, which is how it leaves both faces of a sheet
clean. Any pass shallower than that zone is a pure down-cut bit packing chips
into the bottom of its own slot - it burns, then it snaps. Every preset on it is
5 mm or deeper, and the shallowest sensible use is a single full-depth pass
through 6 mm sheet. If you need a light finishing pass on the same job, do it
with T1 or T15, not this one.

Its feeds are capped by removal rate, not chip load: about 60 W at the cutter
out of a 150 W spindle, which is what keeps a 6 mm-deep slot from stalling it.
That is also why it stays at 12,000 RPM in wood where the other wood presets
drop the speed - a deep pass needs the spindle near rated speed to make power.
Its listed 20 mm stickout is the collar-set length you measured on T1; a 38.5 mm
bit may sit 0.5 mm proud of that, so `nc_check.py` is being told the
conservative number.

**Corn cob bits in aluminium is a compromise.** They are FR4 and composite
cutters; the serrations load up with aluminium. The presets exist because you
asked for aluminium and wood across the board, and they are deliberately slow,
but for aluminium reach for T1, T15 or T16 first.

## Wood presets raised, 2026-11-26

Kai, watching the pendant run in oak: "the CNC on the wood could be run a lot
more aggressively". Every wood preset now runs to the machine's 1200 mm/min,
adaptive takes 38% of the cutter in hardwood (40% in softwood) instead of 25%,
and the stock single flute slots hardwood 1.5 mm deep instead of Makera's 1.0.
On that bit the hardwood adaptive went from 10500 RPM / 1000 mm/min /
3.17 x 0.79 to 12000 / 1180 / 3.17 x 1.21, about 1.8 times the wood removed.
Aluminium and PCB are unchanged. The old numbers are written out in
`feeds-and-speeds.md` under "The model", for going back.

The pendant's posted programs were made before this and are unchanged.

## Regenerating

```bash
python3 -I cnc/tools/build_library.py && python3 -I cnc/tools/build_machine.py
```

Then copy the two files into the Fusion folders in the table above. GUIDs are
derived deterministically from the tool key, so re-importing updates the same
tools instead of creating duplicates.
