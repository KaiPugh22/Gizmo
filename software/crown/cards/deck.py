"""The 78-card deck."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

_HERE = Path(__file__).resolve().parent

# The deck of record. Order, names, what each suit is keyed to and what each card is
# drawn as all live in one file, read here and by graphics/cards/cards.py, graphics/cards/majors.py and
# software/firmware/bc_eye/tools/gen_deck.py. graphics/cards/STYLE.md, 'One map', says why.
DECK: dict = json.loads((_HERE / "deck.json").read_text(encoding="utf-8"))

SUITS: tuple[str, ...] = tuple(s["name"] for s in DECK["suits"])

RANKS: tuple[str, ...] = tuple(r["name"] for r in DECK["ranks"])

MAJORS: tuple[str, ...] = tuple(m["name"] for m in DECK["majors"])

SUIT_TITLES = {s["name"]: s["title"] for s in DECK["suits"]}

# What each suit is actually keyed to. Used for the honest explanation text.
SUIT_MEANING = {s["name"]: s["meaning"] for s in DECK["suits"]}

# The band a suit reads, or None for Wands, which comes from movement.
SUIT_BAND = {s["name"]: s["band"] for s in DECK["suits"]}

assert len(SUITS) == 4 and len(RANKS) == 14 and len(MAJORS) == 22, "deck.json is not a tarot deck"
assert [r["rank"] for r in DECK["ranks"]] == list(range(1, 15)), "deck.json ranks are out of order"
assert [m["index"] for m in DECK["majors"]] == list(range(22)), "deck.json majors are out of order"


@dataclass(frozen=True)
class Card:
    name: str
    arcana: str  # "major" | "minor"
    suit: str | None
    rank: str | None
    rank_index: int | None  # 1..14
    reversed: bool

    @property
    def display(self) -> str:
        return f"{self.name}{' (reversed)' if self.reversed else ''}"


def minor(suit: str, rank_index: int, reversed_: bool) -> Card:
    rank_index = int(min(max(rank_index, 1), len(RANKS)))
    rank = RANKS[rank_index - 1]
    return Card(
        name=f"{rank} of {SUIT_TITLES[suit]}",
        arcana="minor",
        suit=suit,
        rank=rank,
        rank_index=rank_index,
        reversed=reversed_,
    )


def major(index: int, reversed_: bool) -> Card:
    index = int(index) % len(MAJORS)
    return Card(
        name=MAJORS[index],
        arcana="major",
        suit=None,
        rank=None,
        rank_index=None,
        reversed=reversed_,
    )
