"""Brain-state features -> a card.

The mapping is deterministic given the reading, apart from a seeded shuffle
whose seed comes from the reading's own numbers, so two people in a similar
state do not always draw the same card.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

import numpy as np

from crown.cards.deck import (MAJORS, SUIT_BAND, SUIT_MEANING, SUIT_TITLES, SUITS,
                              Card, major, minor)
from crown.config import CardsConfig
from crown.state.features import StateFeatures


# Which band each suit reads, so the explanation can quote that band's own noise.
# software/crown/cards/deck.json holds it; None marks the suit that reads movement instead.


@dataclass
class Reading:
    card: Card
    scores: dict[str, float]  # suit -> the dB-equivalent score that chose it
    seed: int
    explanation: str
    features: StateFeatures = field(repr=False)
    # How strongly the measurement favoured this suit, and by how much it led.
    draw_probability: float = 1.0  # 0..1 chance the seeded shuffle had of this suit
    margin_db: float = 0.0  # winning suit minus runner-up

    def to_dict(self) -> dict[str, object]:
        return {
            "card": self.card.display,
            "name": self.card.name,
            "arcana": self.card.arcana,
            "suit": self.card.suit,
            "rank": self.card.rank,
            "rank_index": self.card.rank_index,
            "reversed": self.card.reversed,
            "scores": self.scores,
            "seed": self.seed,
            "explanation": self.explanation,
            "draw_probability": self.draw_probability,
            "margin_db": self.margin_db,
        }


def seed_from(features: StateFeatures) -> int:
    """A stable seed derived from the reading's own data."""
    parts = [f"{features.relative_change_db.get(b, 0.0):.3f}" for b in sorted(features.relative_change_db)]
    parts += [
        f"{features.stability:.4f}",
        f"{features.movement_g:.5f}",
        f"{features.t_start:.3f}",
        f"{features.n_windows}",
    ]
    digest = hashlib.blake2b("|".join(parts).encode(), digest_size=8).digest()
    return int.from_bytes(digest, "big")


def suit_scores(features: StateFeatures, cfg: CardsConfig) -> dict[str, float]:
    """Each suit's evidence, all expressed on a dB-like scale."""
    hr_change = features.heart_rate_change_bpm or 0.0
    # Movement is a change from the wearer's own baseline stillness, exactly like
    # the bands - otherwise Wands wins by default whenever every band drops.
    arousal = cfg.wands.movement_gain * features.movement_change_g + cfg.wands.hr_gain * hr_change
    # Which band each suit reads is deck.json's business, not this function's. The
    # one suit with no band - Wands - is the movement one, by that same declaration.
    raw = {
        s: (arousal if SUIT_BAND[s] is None
            else features.relative_change_db.get(SUIT_BAND[s], 0.0))
        for s in SUITS
    }
    return {s: float(raw[s] * cfg.suit_weights.get(s, 1.0)) for s in SUITS}


def draw_probability(scores: dict[str, float], suit: str, temperature: float) -> float:
    """The chance the seeded shuffle had of drawing this suit, 0..1.

    This is how likely the draw was, not how strong the evidence was - `margin_db`
    is the evidence. With the temperature at 0 the suit is simply the argmax, so the
    draw was certain even when the measurement was a coin-flip.
    """
    if temperature <= 0:
        return 1.0
    values = np.array([scores[s] for s in SUITS], dtype=float)
    probabilities = np.exp((values - values.max()) / temperature)
    probabilities /= probabilities.sum()
    return float(probabilities[SUITS.index(suit)])


def _choose_suit(scores: dict[str, float], rng: np.random.Generator, temperature: float) -> str:
    values = np.array([scores[s] for s in SUITS], dtype=float)
    if temperature <= 0:
        return SUITS[int(np.argmax(values))]
    exponent = (values - values.max()) / temperature
    probabilities = np.exp(exponent)
    probabilities /= probabilities.sum()
    return str(rng.choice(SUITS, p=probabilities))


def _why_reversed(features: StateFeatures, cfg: CardsConfig) -> str:
    if features.movement_change_g >= cfg.reversed_movement_g:
        return f"movement ({features.movement_change_g:+.3f} g vs baseline)"
    return "instability"


def choose_card(features: StateFeatures, cfg: CardsConfig) -> Reading:
    """Pick a card from the reading. Configurable, seeded, explainable."""
    scores = suit_scores(features, cfg)
    seed = seed_from(features)
    rng = np.random.default_rng(seed)

    strongest = max(scores.values())
    reversed_ = (
        features.instability >= cfg.reversed_instability
        or features.movement_change_g >= cfg.reversed_movement_g
    )

    # A Major Arcana is reserved for an unusually strong and sustained state.
    if (
        strongest >= cfg.major.min_change_db
        and features.stability >= cfg.major.min_stability
        and rng.random() < cfg.major.probability
    ):
        card = major(rng.integers(0, len(MAJORS)), reversed_)
        explanation = (
            f"An unusually strong, steady state ({strongest:+.1f} dB, "
            f"stability {features.stability:.2f}) drew a Major Arcana."
        )
        return Reading(card, scores, seed, explanation, features, 1.0, 0.0)

    suit = _choose_suit(scores, rng, cfg.softmax_temperature)
    # Rank tracks how steady the state was: steadier -> higher court cards.
    base = 1 + features.stability * (14 - 1)
    jitter = int(rng.integers(-cfg.rank_jitter, cfg.rank_jitter + 1)) if cfg.rank_jitter else 0
    rank_index = int(np.clip(round(base) + jitter, 1, 14))
    card = minor(suit, rank_index, reversed_)

    # What the reading can honestly claim. SUIT_MEANING is all "up" phrasing, so it
    # may only be used when the suit both led and actually rose above the noise.
    leader = max(SUITS, key=lambda s: scores[s])
    ordered = sorted(scores.values(), reverse=True)
    margin = float(ordered[0] - ordered[1])
    probability = draw_probability(scores, suit, cfg.softmax_temperature)
    swing = features.spread_db.get(SUIT_BAND.get(suit) or "", 0.0)
    noise = (
        f", inside {SUIT_BAND[suit]}'s own {swing:.1f} dB window-to-window swing"
        if swing and SUIT_BAND.get(suit)
        else ""
    )

    if suit != leader:
        why = (
            f"The measurement favoured {SUIT_TITLES[leader]} ({scores[leader]:+.2f} dB); "
            f"the seeded shuffle drew {SUIT_TITLES[suit]} ({scores[suit]:+.2f} dB) instead, "
            f"so the suit is chance, not evidence (draw chance {probability:.2f})"
        )
    elif scores[suit] >= cfg.min_effect_db and margin >= cfg.min_margin_db:
        why = f"{SUIT_MEANING[suit]} ({scores[suit]:+.1f} dB vs your baseline) chose the suit"
    else:
        why = (
            f"Nothing moved much this reading: {SUIT_TITLES[suit]} led on "
            f"{scores[suit]:+.2f} dB, only {margin:.2f} dB clear of the next suit{noise}. "
            f"A narrow call, not a measured state"
        )

    explanation = (
        f"{why}; stability {features.stability:.2f} set the rank; "
        f"{_why_reversed(features, cfg) if reversed_ else 'a steady hold'} made it "
        f"{'reversed' if reversed_ else 'upright'}."
    )
    return Reading(card, scores, seed, explanation, features, probability, margin)
