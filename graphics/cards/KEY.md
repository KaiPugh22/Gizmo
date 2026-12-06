# Reading the cards

The cards carry no words and no numerals, so here is the rule. The chart
version is `out/key.svg`, drawn by `key.py` from the same code the cards use,
so it cannot go out of date.

## Ten pips: count the points

Each pip is **n points evenly round a circle, the first at the top**, joined
by stepping round k at a time. Count the points.

| | n | | k |
| --- | --- | --- | --- |
| Ace | 1 | a point held at the centre | |
| Two | 2 | an axis | |
| Three | 3 | a triangle | 1 |
| Four | 4 | a square on its corner | 1 |
| Five | 5 | a pentagram | 2 |
| Six | 6 | two triangles | 2 |
| Seven | 7 | | 3 |
| Eight | 8 | | 3 |
| Nine | 9 | | 4 |
| Ten | 10 | | 3 |

k is picked so that `gcd(n, k) == 1`, which means the whole figure is one
unbroken stroke. Six is the only rank where that is impossible, and it falls
back to two triangles — the familiar hexagram.

## Four courts: four pictures

A court is not built by any rule. Each is its own drawing, and you learn the
four the way you learn any four symbols.

| | |
| --- | --- |
| Page | a **lantern** — the one who carries the light rather than wearing anything |
| Knight | a **great helm** — visored, crested, no face |
| Queen | a **diadem** — open points, tipped, a stone at the brow |
| King | a **crown** — arched shut over an orb and cross |

Queen and King are both crowns on purpose; they are told apart by **open
against closed**. A diadem's points stand free. A king's crown is domed over
and carries the orb.

## The foot repeats the count

Counting a ten-point star is a lot to ask, so the foot of every card says it
again, small and unjoined: **filled dots for a pip** — as many as the figure
has points — and **open rings for a court**, one for the Page up to four for
the King.

## The suit is how they are drawn

The same skeleton, four ways. There is no cup and no sword anywhere in the
deck; the lit stone is already telling you the suit.

| suit | band | the treatment |
| --- | --- | --- |
| Cups | alpha — calm, settled | chords bow inward, points are open circles |
| Swords | beta — busy, active | straight chords, every point spiked outward |
| Pentacles | theta — grounded, inward | the figure shut inside two rings, points solid |
| Wands | movement — restless | straight chords, a ray leaving every point |

The pairing is not decorative. `software/crown/cards/deck.py` keys each suit to a band,
and the treatment is drawn to match: nothing sharp for the calm one, nothing
closed for the restless one.

## The twenty-two

A major has **no ring**. That is the tell: a minor is a figure held inside a
circle, a major is a picture standing on its own, bigger, with its numeral
at the foot.

There is no rule behind them — each of the twenty-two is its own drawing,
and `out/key-majors.svg` is the chart that teaches them. The numeral stays
on the card for exactly that reason: twenty-two unrelated pictures is a lot
to learn cold, and a major has always carried a number.

## What is the same on every card

The octagonal frame (it matches the window's masked corners), the small eye
and its ray fan at the head, the ring that holds the figure, and the
scattered stars. Those are the deck, not the card.
