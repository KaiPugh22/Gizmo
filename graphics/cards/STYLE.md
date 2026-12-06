# Card art — the look, and why it suits the hardware

Kai's references are in `reference/`, with where they came from in
`reference/SOURCES.md`. They are style reference only: nothing is traced and
nothing third-party ships. What follows is what the generator takes from them.

> Not to be confused with `hardware/electronics/art/`, which is the brief for the card
> printed in white ink on the **back of the PCB**. This folder is the art that
> goes **on the screen**.

## What the four references share

1. **Black ground, dominant.** Eighty-odd percent of every card is unlit.
2. **One line, one weight, one colour.** White, gold or tan. No fills, no
   shading, no gradients — everything is outline.
3. **A circle holds the motif.** Thin, centred, high on the card.
4. **Something radiates.** A ray fan rising from the head on the Magnus cards;
   a starburst behind the motif on the gold Death.
5. **A ruled frame, inset from the edge**, sometimes doubled, sometimes
   beaded, with small marks or glyphs at the corners.
6. **A named foot.** Spaced small-caps serif. The Magnus set puts a small
   "THE" above the name and a one-line subtitle below it.
7. **A numeral at the head** on the numbered cards — XIII on the Death.
8. **Bilateral symmetry**, nearly everywhere.
9. **Scattered small stars** as texture in the empty ground.

One thing is deliberately *not* taken: the low-contrast scale pattern across
the foot of the Magnus cards. It reads as a mid-grey, and there is no mid-grey
here.

## Why this style is the right engineering answer, not just the right look

**It is already one bit per pixel.** White line on black ground is exactly what
the panel is; there is nothing to dither. That matters more than it sounds —
the flash budget (netlist §7) said colour art at 2 bpp needs 1.32:1
compression to fit 78 cards. At 1 bpp a card is 4,736 B, the whole 78 is
361 KiB against 548 KiB free, and the compression question disappears. The
four-colour panel's red and yellow are then spare, for an accent rather than a
necessity.

**Flat line art on black run-length codes to almost nothing**, if it is ever
wanted — the ground is one long run per row.

**The masked corners stop being a problem and become the frame.** The window
is an octagon and hides a 23 × 23 px triangle at each corner
(`hardware/cad/pendant/screen_template.py`). An inset *rectangular* frame would
have its corners eaten. So the frame is drawn as an octagon too, 3 px inside
the mask line, and the cut corners read as intentional.

## The canvas

**128 × 296 px, portrait.** The pendant hangs portrait and the screen's long
axis runs along it. Note that is 1:2.31, much narrower than a real tarot card
at about 1:1.6 — so the reference layouts stretch vertically rather than
scaling. There is more empty ground between head, ring and foot than in any
of the references, and the generator uses it rather than fighting it.

| | |
| --- | --- |
| Frame | octagon, 7 px inset, 12 px corner chamfer |
| Line weight | 1 px; 1.4 px for the frame and the ring |
| Ink | white on black. Red and yellow available, unused by default |

## Wordless, and not literal

The first pass had a cup, a sword, a pentacle and a wand drawn as objects, a
Roman numeral at the head, and a foot that named the card. Kai asked for
something that is **not** a playing card: no words, less structure, and a
count you find rather than read. That version is kept in
`cards_figurative.py` — this folder is not under version control — and
nothing imports it.

What replaced it is a rule rather than a picture:

```
the rank sets HOW MANY points the figure has
the suit sets HOW those points are drawn
```

All 56 cards fall out of it, all different, none drawn by hand, and nothing
on the card has to be read. `KEY.md` and `out/key.svg` are the chart that
teaches the rule — a wordless deck needs one, and it is generated from the
same code so it cannot describe a deck that is no longer being built.

### The rank — the pips

n points evenly round a circle, the first at the top, joined by stepping
round k at a time. The step is chosen so that `gcd(n, k) == 1`, which makes
the figure **one unbroken stroke** — that is what makes these look drawn
rather than plotted. Six is the only rank where no such k exists, and falls
back to two triangles.

Ace and Two have no chords at all, so they are the degenerate cases: a point
held at the centre, and a single axis.

### The courts — not a rule at all

This took three goes, and the three are worth keeping in mind.

1. A shared mask with four different hats. The four read as owls in hats.
2. Page to King as simply 11 to 14 points. Coherent, but a court came out
   looking like a slightly busier Ten.
3. A second geometric family — overlapping circles. Clearly not a pip, but
   still a system rather than a picture.

What Kai wanted was pictures: *"something that represents a knight, like a
crown or a queen with a crown, or a knight with a helmet"*. So the courts
are now four bespoke drawings — **a lantern, a great helm, a diadem, an
arched crown** — and nothing generates them.

What holds them to the deck is the style, not the system: the same line
weights, the same ring, the same frame and fan, and the suit's two marks
flanking the picture where a pip would have them on its vertices.

Queen and King are both crowns, told apart by open against closed: her
points stand free, his are domed over and carry an orb.

### The suit

Four treatments of the same skeleton, matched to the band each suit is keyed
to in `software/crown/cards/deck.py`:

| suit | band | treatment |
| --- | --- | --- |
| cups | alpha, calm | chords bow inward, points open — nothing sharp |
| swords | beta, busy | straight chords, every point spiked — all edges |
| pentacles | theta, grounded | shut inside two rings, points solid |
| wands | movement, restless | straight chords, a ray leaving each point |

This matters less than it looks, and deliberately so: **the lit stone shows
the suit**, so the card does not have to. That is what frees the card to
spend all of itself on the rank.

## The layout

```
  y 32–60    the eye and its ray fan      same on every card
    66–98    ground, scattered stars
   112–208   the ring, and the figure inside it
   214–236   ground, scattered stars
   239–261   the tally: the same points again, small and unjoined
```

The tally is the one concession to legibility — counting a thirteen-point
star is a lot to ask, so the foot repeats the count as a constellation.

Two checks run on every build. `check_fit()` keeps every figure inside r = 45
of the r = 48 ring, measuring literal coordinates (Bezier control points
included, so it is conservative). `check_distinct()` asserts no two of the 56
draw the same thing.

## Numerals

Off. `--numerals` puts a small Roman numeral back at the foot, which is
useful for checking one card against the key, but the deck does not ship
that way.

## The majors

Twenty-two drawings in `majors.py`, and **nothing generates them**. The
minors earn their variety from a rule; the majors cannot, because what makes
the Tower the Tower is the picture. Each is one function. If one is wrong,
edit that one — it cannot break any of the others.

A major is told from a minor by the **absence of the ring**. A minor is a
figure held inside a circle; a major is a picture standing on its own, drawn
at `MAJOR_SCALE` so it fills the card instead of the ring, with its Roman
numeral at the foot. The numeral is the one place a number earns its keep
here: a rule you can learn once, twenty-two pictures you cannot.

They are laid out in the same coordinate sense as the court drawings and
scaled at placement, so the two sets look like one hand rather than two.

`check_majors()` measures them as a **box**, not a radius — they are
pictures, not figures on a circle, and they run out of room in different
directions. Justice's balance is the wide one; the Hierophant's tiara is the
tall one. It caught three on the first build.

Four were redrawn after looking at them at true 1 bpp, and the reasons are
worth keeping:

- **Strength** had a radial mane and came out as a second Sun. The mane is
  scalloped now — bumps, not rays — and the two read apart instantly.
- **The Empress** drew wheat as a plain fan of lines, which reads as a
  firework. It has real ears now, grain leaning off a stalk.
- **The World's** wreath had leaves bristling straight out, like a sea
  urchin. Leaning them along the curve and making them long and thin is what
  turns spikes into laurel.
- **Death's** scythe blade was a single open curve, which reads as a banner
  on a pole. Closing it at both ends made it a blade.

The lesson under all four: at this size a thing is recognised by its
**silhouette and its rhythm**, not by its detail. Radial reads as sun,
whatever is in the middle of it.

## Colour

The panel has four inks and the deck had only ever used two of them. There
is now a **second set** in `out/colour/`, generated in the same pass as the
mono one so the two cannot drift. The mono deck is unchanged and is still
the deck.

A drawing does not know what colour it is. It marks part of itself as its
**accent** (`accent()` in `draw.py`, slot a or slot b) and the card decides
what ink that is — so the same lantern comes out yellow in one suit and red
in another, and the mono set simply strips the tags.

Two spare inks, four suits, four signatures:

| suit | accent |
| --- | --- |
| cups | yellow open points |
| swords | red spikes |
| pentacles | red points inside yellow rings |
| wands | red tips on yellow rays |

Pentacles and wands use both inks and are the inverse of each other, which
is what keeps four suits apart on two colours.

Each major picks its own: mostly yellow, with red kept for the ones where it
means something — the Emperor's orb, Justice's sword, Death's setting sun,
the Devil's pentagram, the Tower's lightning, the World's dancer. Red is
only worth having if it is rare.

The hex values in `draw.py` are **preview approximations**. The real
pigments are muted and nothing on a monitor will match them; judge colour on
the panel.

## It does not ship as bitmaps

As pictures the deck is 361 KiB at 1 bpp and 722 KiB at 2 bpp for colour —
and 722 does not fit the 548 free. That framing is wrong, though, because
the deck is mostly not pictures:

- the **forty pip figures** are a rule — n points, step k, four treatments
- the **frame, the eye and its fan, the ring, the foot tally** are the same
  on every card
- the **scattered stars** are a seeded PRNG: same seed, same sky

What genuinely cannot be computed is 4 court drawings and 22 majors.
`export.py` packs those as primitives — line, polyline, cubic, quad, circle,
disc, ellipse, arc, star — one byte of kind and ink, then points at half
pixel resolution.

```
deck.bin           4,527 B
bitmaps, 1 bpp   369,408 B   82x
bitmaps, 2 bpp   738,816 B  163x, and over the 561,340 B free
```

Colour costs nothing extra: the ink is two bits already in each element's
header, plus a 26-byte table saying which ink each card's accent is.

**Whole-pixel coordinates were the first try** and they were wrong. The
reasoning — a one-bit panel has no sub-pixel, so there is nothing to lose —
ignores that the *endpoint* of a line is not where the line is drawn.
Rounding both ends of a thin stroke moves the whole stroke. Half pixel costs
a third more and the deck is still under five kilobytes.

`export.py --verify` unpacks every drawing, draws it again, and compares at
1 bpp. **All 26 come back with zero pixels off by more than one.** Two
things had to be right before that number meant anything:

- an **arc's large and sweep flags** have to be stored. Drop them and the
  Fool's 284° ring comes back as the 76° one, which is a different card.
- the comparison has to clamp the original's **sub-pixel stroke widths** to
  1.0 first. A 0.7-wide stroke is a grey hint in an SVG and a solid pixel on
  the hardware; without the clamp the format gets blamed for the preview's
  fiction. Worth remembering when judging the SVGs: every hairline is
  thicker on the panel than it looks on screen.

### The renderer

`software/firmware/bc_eye/lib/crown_cards` draws the deck on the board. It is the
other half of `cards.py`: where a number appears in both it appears with the
same name, so the two can be diffed by eye.

The library has **no Arduino in it**, on purpose. Pixels leave through a
callback in card space and `src/cards_display.h` is the only thing that
knows about GxEPD, the panel's rotation, or that "white line on black"
means filling with `GxEPD_BLACK`. That is what lets
`test/host/card_check` build the library unchanged for a Mac — so what is
verified is the code that ships, not a copy of it.

```
make cards      (in software/firmware/bc_eye/test/host)
78 cards compared, worst 0.63% on major-20
the board draws the deck.
```

`compare_cards.py` renders all 78 with the firmware renderer, rasterises the
generator's SVGs the way the panel will see them, and compares with the same
one-pixel-tolerant metric the export check uses. Two differences are
excluded and both are the panel being honest rather than the renderer being
wrong: sub-pixel stroke widths, and anti-aliasing.

What it cost, bring-up build, against 561,340 B free:

```
before   274,920 B flash
after    296,240 B      +21,320, of which 4,527 is the deck itself
RAM             +8 B    it keeps no state beyond nine star positions
```

The worn build is unchanged at 253,764 B, because nothing on that path draws
a card yet. It arrives with the reveal phase.

Three things had to change to make the two halves agree:

- **The scattered stars needed a PRNG the board could run.** `random.Random`
  is a Mersenne Twister; the stars would have landed somewhere else on the
  panel than in the preview. Both sides now run the same eight lines of
  xorshift32, seeded from a card id rather than a string.
- **The majors' numerals had to stop being a font.** A serif face is the one
  thing a renderer on the board could not have matched, so `draw.py` draws
  I, V, X and 0 from strokes and the firmware draws the same four glyphs.
  The deck now has no font in it anywhere.
- **A heavy stroke has to be centred.** Drawing it as the line plus one
  pixel to one side is simpler and wrong: on the ring it pushes the
  right-hand edge out past where the generator puts it and pulls the
  left-hand edge in. Drawing the line twice, half a pixel either side, took
  the worst card from 1.13% to 0.63%.

### Still open

**The bezel is an octagon, and the frame is tangent to it.** The case cuts
6 mm off each corner of the window, which `hardware/cad/pendant/screen_template.py`
works out as a 23.0 x 22.9 px triangle hidden at each corner of the
framebuffer. Rendering all 78 cards and testing every lit pixel against that
mask loses **nothing** — but the closest lit pixel in the whole deck clears
the chamfer by **0.02 px**, and every card is that tight, so it is the frame
itself, not one drawing. That is tangency, not clearance. A tenth of a
millimetre of play in how the module sits in the case, or a window cut a hair
small, takes the corners of the frame with it. It has not been looked at on
the real thing, and nothing in the art or the case currently reserves a
margin.

**Which way up.** The card is portrait and `EpdConfig` defaults to rotation
1, which is a 296 x 128 surface, so the card turns a quarter when it lands.
Whether that turn is clockwise or anticlockwise depends on how the module
sits in the pendant, and that has not been checked against the real thing.
`cards_set_turn()` switches it; `CARD_TURN_CW` is a guess.


## One map

A card has a name, a meaning, a suit colour, a stone, and a drawing. Those
used to be declared in four places — `software/crown/cards/deck.py`, `graphics/cards/cards.py`,
`graphics/cards/majors.py`, and the firmware's `dsp_deck.cpp` — plus two more copies of
the suit and rank order inside the console. Nothing checked them against each
other.

They now come from one file, **`software/crown/cards/deck.json`**: the order of the
suits, every name, what each suit is keyed to and which band it reads, the
accent ink per suit and per major, the star step per rank, and what each card
is drawn as. `software/crown/cards/deck.py` reads it, `graphics/cards/cards.py` and
`graphics/cards/majors.py` read it, and `software/firmware/bc_eye/tools/gen_deck.py` writes the
C++ from it:

    lib/crown_dsp/src/dsp_deck_tables.h   the names, meanings and bands
    src/deck_map.h                        a card -> a drawing, and the stone

Both generated files carry the JSON's sha256, and `software/utilities/check_deck.py` is a
build pre-script that refuses to compile against a stale one — the same
arrangement as `dsp_params.h` and `config.yaml`. Moving to JSON changed
nothing it generates: `deck.bin` and `crown_deck.h` came back byte-identical,
and all 78 cards still compare at worst 0.63%.

**The trap this closes.** There are two independent 0..77 numberings of the
same deck, and both are correct:

| | counts | used by |
|---|---|---|
| art | minors first, majors at 56 | `graphics/cards/cards.py card_id()`, the renderer's seed |
| reading | majors first, suits after | `dsp::Card::deck_index()` |

Neither is wrong and neither needs converting at runtime — but they only line
up because the four suits are in the same order on both sides, and nothing
said so. `card_id()` is what seeds the scattered stars, so a drift there does
not throw an error or draw a blank: it draws the right card's shape with
another card's stars, which looks like working firmware. `src/deck_map.h`
turns that agreement into `static_assert`s, and it is the only place that
knows the two halves meet.

**Reversed has no art.** A reading can come up reversed; the deck has 78
drawings, not 156. Upright and reversed render identically and only the name
and the explanation say which it was. Mirroring or inverting a card at 128 px
reads as a mistake rather than a meaning, so `card_spec_of()` drops
`reversed` on purpose — `deck.json` says so, and the generated comment
repeats it where someone would otherwise call it a bug.

What is *not* in the JSON: the drawings. The courts and majors are still
Python functions and the pips are still a rule, because a bezier is not
configuration. The JSON holds what a card *is*, not how it is drawn.


## The reveal's two screens

The card and the claim cannot share a frame: a 128 x 296 card on a 128 x 296
panel leaves no margin, so the honest line cannot sit under it as a caption.
The reveal therefore runs:

    POWER -> WINGS -> EYE -> PANEL (the card) -> DWELL -> CLOSE -> CLAIM

The card gets the panel to itself for `REVEAL_DWELL_MS` with the stones lit
and the wings open, the mechanism returns to rest, and then the panel settles
to **what the reading actually measured** — the bands in dB, the stability
band, the movement, and how many windows survived as artefact-free. The
card's name is at the top of that screen, so nothing about the draw is lost,
and e-paper holds it with no power: the claim is what someone finds when they
pick the pendant up an hour later. `REVEAL_CLAIM_AFTER_CARD` in `config.h`
turns it off, and `reading_show_card()` puts the card back.

It costs a second full refresh, about 33 s. That is the price of the crown
not making a claim it will not explain, and on a worn build it is the only
way the claim is reachable at all — `BRINGUP_CONSOLE=0` means there is no
console to ask.

**The claim is portrait too.** Text cannot go through `card_draw`'s pixel
callback, so the claim writes with Adafruit\_GFX and has to turn the surface
instead of the content. `cards_portrait_rotation()` derives that turn from
the card's own `CARD_TURN_*`, so the two are one decision rather than two:
whichever way the module really sits, `cards_set_turn()` moves both and they
cannot end up at right angles to each other. The panel is a single full
buffer, so the rotation is changed and restored inside one callback pass.

**The layout is budgeted, not hoped for.** At 128 px wide, size 1 text wraps
at 20 characters — and an Adafruit\_GFX wrapped line restarts at x = 0, not
at the left margin, which is 21 thereafter. Every block has room for the
longest string its source can produce, checked against that rule rather than
estimated:

| block | worst case | lines | y | budget |
|---|---|---|---|---|
| card name, size 2 | 29 ch | 3 | 10..58 | 64 |
| explanation | 319 ch (the whole buffer) | 16 | 74..202 | 212 |
| band numbers | 113 ch | 6 | 212..260 | 268 |
| window count | 46 ch | 3 | 268..292 | 296 |

The longest explanation the mapping actually produces is 242 characters, so
there is real headroom; the table is the guarantee that a full 320-byte
buffer still cannot overlap the numbers or fall off the bottom.


## Getting it onto the panel

The art is 1 bpp, but **how** it is rasterised matters more than it sounds.
Thresholding a 1:1 antialiased render throws most of the thin lines away —
a 1 px stroke that straddles two pixels leaves both at about 50% grey, and
they either both go black or both go white depending on where the threshold
sits. Early in this work that produced a card with no frame and a dotted
ring, and it looked like the line weights were too fine.

They are not. **Supersample, average, then threshold at 50% coverage**:
render at 8x, box-filter down to 128 x 296, and cut at 128. Every weight
from 1.0 up survives that cleanly, so the delicate version is the one to
ship. The converter has to do this; it is not optional.
