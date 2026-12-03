# Block 1: the wooden crown parts on one oak block (Makera Z1)

Kai, 2026-12-02: "dont worry about the pendant its already cut just do everything else", then
"Yes, toolpaths", and "the covers dont have engravings though".

**On the block:** the eye's wooden front, the four band covers (plate1 R/L, plate2 R/L, with the star
chart), and both hub covers. **Not on it:** the pendant (already cut), the four LED covers (see below),
the keystone and the short-band covers (not in the current build), the aluminium arms and the beads.

**Status:** posted and checked in a height-map simulation (`nc_sim.py`), not cut, not run through
Fusion's own stock simulation. The Fusion document is new and **unsaved**.

## The block

Oak **152.5 × 180 × 21.5**: Kai's 152.5 × 220 block, sawn to 180 long (the Z1 moves 200 in Y and the
facing runs past the block's ends). Grain along the 180. The layout needs 176.8 of it.

![layout](layout.png)

## Programs, in order

| # | File | Block | Zero | Bit | Time |
|---|---|---|---|---|---|
| 1 | `nc/block1_1_top.cnc` | as it comes, either face up, on tape, L bracket front and left, clamp right | front-left corner, Z on the top | T1 | 220 min |
| 2 | `nc/block1_2_turned.cnc` | **turned over left to right like a page**, fresh tape under the whole face, pushed back into the bracket: the front edge stays at the front | front-left corner again, Z on the new top | T1 | 103 min |
| 3 | `nc/block1_3_engrave.cnc` | not moved | unchanged | **T2** (30° V) | 16 min |
| 4 | `nc/block1_4_edges_free.cnc` | not moved | unchanged | **T1** | 36 min |

Program 1 faces 0.5 off the top, cuts a ring round every part 12 deep, and roughs and finishes the
parts' backs. Program 2 thins the block over the parts' faces and cuts and finishes the faces, with
the parts still joined to the block. Program 3 cuts the star chart into the four band covers.
Program 4 roughs and finishes every part's edge down to 17, which reaches under the covers'
overhangs and meets program 1's ring, so it frees the parts, with no tabs: the tape holds them.

Times (Fusion's, at the Z1's 1200 mm/min): program 1 **220 min**, program 2 **103 min**, program 3
**16 min**, program 4 **36 min**: about 6 h 15 min of cutting, most of it roughing 21.5 mm oak with a
3.175 bit.

Holding: as for the pendant, everything touching the block sits **at least 4 mm below its top**. The
cutter only crosses the block's edges in program 1's 0.5 mm facing; the ring round the parts comes
within about 2 mm of the front, left and right edges in places, so keep the bracket and the clamp
outside the block, not over it.

## Why the parts sit flush with the top

Every part's back (setup 1 side) is at the same height, 0.5 under the block's top, and only a ring is
cut round each part, so the block keeps a flat, full-height top and frame. Turned over, the whole of
that face lies on the tape, every part's back included, so nothing is loose when program 4 frees it.
A first version centred each part in the thickness; turned over, the thinner parts would have hung
above the tape (`superseded/with_led_covers/`).

The cost: the thinner parts have more wood to clear from their faces in program 2, and the LED covers
could not come: flush at the top, their faces sit 12 mm down in program 2 and their features reach
19.5, past the 17 mm the bit can go (20 mm stick-out, 2 mm clear under the collet). They are
stand-ins anyway (master handoff).

## Limits

- **Deepest cut 17.0 from either side** (`INSIDE_MAX`). Through holes are cut from both sides and meet.
- **What the 3.175 bit cannot reach is left**: small holes (the M3 bolt holes are 3.4 to 3.6 and are
  likely left closed or part-cut: drill them by hand), countersink cones, the hub covers' crescent and
  star where they are narrower than the bit, and inside corners. `nc_sim.json` lists every place more
  than 0.5 mm is left (`wood_left_spots_*`). The largest: on each band cover's face, a groove about
  1 mm wide and 2 mm deep along one edge (53 mm² on plate1, 31 on plate2); on the front's back,
  52 mm² up to 2.8 deep and a few narrow reliefs up to 10 deep; inside each hub cover's hood,
  31 mm² up to 1.6. A 1 or 2 mm bit pass, or a chisel, would finish them.
- **The engraving is written by `engrave_block1.py`, not Fusion**, from
  `../../engravings/band_stars_strokes.json`: each stroke's floor points (depth along the face's
  normal) mapped to the block, the T2's tip on them with the bit upright (mode A in the engravings
  README's Tilt section). Checked: every cutting point lands 0.12 to 0.60 below the cover's surface.
- The star chart's CAD job was in its last verification round when this was made.

## Checking the programs

`nc_sim.py` cuts all four programs into a 0.1 mm height map of the block from both sides and compares
it with the parts. A cell is called a gouge only if the cut goes below every part surface within
0.2 mm of it, because a tool that only touches a wall clips the grid cells on the wall's edge. It
reports: gouges, wood left, whether every part's outline is cut free, the deepest cut from each side,
whether the frame is kept and every part's back is on the tape, the XY range and the feeds.

## Run order

```bash
~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/block1_parts.py
```

```bash
~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/engrave_block1.py
```

then `fusion_block1.py` through the Fusion MCP, one stage per call: `new`, `setups`, `ops('1')`,
`ops('2')`, generate, `post(S1, nc)`, `post(S2, nc, 'block1_2_turned', [1..4])`,
`post(S2, nc, 'block1_4_edges_free', [5, 6])`; then

```bash
~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/nc_sim.py
```

The hub covers, the front and the LED covers come from the saved master (v11), exported as STEP;
the band covers from `headband.py`'s `wood_cover_parts()` (the blanks; the star chart is program 3).
