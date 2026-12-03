# Drawing the tarot card for BC-EYE

BC-EYE is a small circuit board inside a tarot crown. The back of the board has no parts on it, so it gets a card printed on it in white ink. That card is what this brief is for.

You don't need to know anything about circuit boards. Draw on the template, and the printing step takes care of the rest.

## What you have

| File | What it is |
|---|---|
| `back-template.svg` | The template for vector drawing, true size |
| `back-template.png` | The same template for painting apps, 1400 x 1800 pixels |
| `back-example.png` | A test card on the board, so you can see how a finished card looks. It was made on an earlier layout, so go by the template for where things sit |
| `test-card.png` | The drawing that became that example |

## The canvas

- Portrait, 35 mm wide by 45 mm tall. It is small: about 1.4 x 1.8 inches.
- The top of the template is the top of the card.
- Work at 1400 x 1800 pixels or larger. Any size is fine if it keeps the same shape (7 wide to 9 tall). At 1400 x 1800, 1 mm is 40 pixels.

Zoom out to actual size now and then. A drawing that looks delicate at full screen may turn to mush at 35 mm wide.

## One colour only

The board is printed in a single white ink on the solder mask, which is the dark coating on the board. Each spot either gets ink or it doesn't.

- **Draw in black on white.** Whatever you draw in black prints as white ink on the dark board, so the result looks like a negative of your file.
- **No grey, gradients or soft edges.** Grey snaps to either full ink or none. For shading, use hatching, cross-hatching or dots.
- **If you would rather draw white on black**, that works too. Just tell Kai.

The board colour isn't decided yet. The example shows it green.

## Thin lines and small gaps

The printer has a limit.

| | Absolute minimum | Aim for |
|---|---|---|
| Line width | 0.15 mm (6 px at 1400 x 1800) | 0.2 mm or more (8 px) |
| Gap between two shapes | 0.15 mm (6 px) | 0.2 mm or more (8 px) |

- A line thinner than the minimum gets thickened to about 0.175 mm. Your line stays, a little fatter.
- A gap narrower than the minimum gets filled in, so two shapes merge.
- For hatching, keep lines at least 0.35 mm apart, centre to centre (14 px). Any closer and thin lines fatten until the hatching fills in solid.
- A dot smaller than about 0.2 mm across may disappear.
- Letters are safest at 2 mm tall or more. Thin serifs get thickened along with every other thin line: on the test card, "THE EYE" at 2.2 mm stays crisp, while "BC-EYE" at 1.3 mm still reads but looks heavy. That test card predates the third screw hole, which now sits on the word, so go by the sizes rather than the picture.
- Small holes in solid ink follow the gap rule too. A star punched out of solid ink needs to be at least about 1 mm across, or its points fill in.

## The marked shapes

**Solid magenta means nothing prints there.** The template is the board seen from behind, so these are real things on the board:

| On the template | What it is |
|---|---|
| Rows of big circles and squares around the edges | Metal pins for the connectors |
| Six circles in a row across the foot of the card | Bare metal test pads |
| Three large circles, one at the top, one on the left and one at bottom right | Screw holes |
| Solid bars beside the pins | Small printed labels, which we add ourselves |
| A long oval, upper right | A copper link joining two parts of the circuit |
| Long pill shapes and small circles, right side | Slots and holes for the USB socket |
| Three small dots in a row, lower left | Tiny heat holes under a chip |

**You can draw straight over any of them.** You don't need to trim anything by hand. The printing step cuts your drawing back around every shape, leaving a small margin, so a line that crosses a shape stops at it and picks up on the other side. Tiny scraps left over by a cut are removed.

Nothing can go wrong with the board, but those cuts can land badly. Keep faces, eyes and words clear of the shapes.

**The blue line is the safe line,** 1 mm in from the edge. Keep anything that matters inside it. Ink stops 0.3 mm short of the edge anyway.

The clearest open space is the middle of the card, above the six test pads: a block about 15 mm wide by 23 mm tall, with nothing in it.

The six round pads will always be bare gold metal, so you may want to make them part of the picture, as coins or moons or a row of eyes.

## How settled this template is

The board design is finished (3 November 2026), and this template is made from the final board.

- The board has about 200 tiny holes for its wiring. They are filled and capped flat at the factory, so the ink prints straight over them and the template doesn't show them.
- The magenta shapes are final, the six test pads included.
- Copper lines run just under the dark coating across most of the back, and they show through the ink as faint raised lines. Bold shapes hide them; very fine detail can look textured.

So favour clear shapes and strong lines over tiny detail.

## Words on the card

Words are welcome, but they have to keep to the project's one firm rule:

> The crown measures electrical activity at the scalp and maps it to a card. It reports states like calm, busy or drowsy. It does not read thoughts.

Card titles and names are fine, like THE EYE or THE MOON. Please don't write anything that says or suggests the crown reads minds, thoughts or the subconscious. That also goes for lines like "it sees what you are thinking".

If you're unsure about a phrase, ask Kai before drawing it in.

## What to send

1. **A PNG of the finished card:** black on white, 1400 x 1800 pixels or larger, flattened, with the template hidden. A template left on by accident is ignored, but hidden is cleaner.
2. **Your working file,** so small fixes are easy later.
3. **A note of any wording on the card,** so Kai can check it against the rule above.

Kai will run your PNG through the printing step and send back a preview of how it will look on the board.
