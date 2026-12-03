"""Brain-state features for a stretch of reading, relative to the baseline."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from crown.config import CardsConfig
from crown.state.baseline import BaselineStats
from crown.types import Event, MotionSummary, WindowFeatures

# Gamma on a Muse is mostly jaw and scalp muscle, so it never votes on a card.
# Delta is displayed but votes for nothing either: the brief maps no suit to it, and on
# dry electrodes it is dominated by drift and eye movement.
CARD_BANDS = ("delta", "theta", "alpha", "beta")

# The bands that actually carry a suit: Cups = alpha, Swords = beta, Pentacles = theta.
SUIT_BANDS = ("theta", "alpha", "beta")


@dataclass
class StateFeatures:
    """What the reading actually measured. Honest units, no mysticism."""

    change_db: dict[str, float]  # band -> mean dB change in absolute power
    relative_change_db: dict[str, float]  # band -> dB change in share of the total band
    z: dict[str, float]  # band -> robust z vs baseline
    relative: dict[str, float]  # band -> mean relative power during the reading
    per_channel_db: dict[str, list[float]]
    channels: tuple[str, ...]
    stability: float  # 0..1, how steady the dominant band was
    instability: float  # 1 - stability
    movement_g: float
    movement_change_g: float
    heart_rate_bpm: float | None
    heart_rate_change_bpm: float | None
    dominant_band: str  # leading suit-carrying band; the one stability is measured on
    n_windows: int
    n_rejected: int
    spread_db: dict[str, float] = field(default_factory=dict)  # band -> window-to-window SD
    events: list[Event] = field(default_factory=list)
    t_start: float = 0.0
    t_end: float = 0.0

    @property
    def quality_note(self) -> str:
        if self.n_windows == 0:
            return "no clean data"
        share = self.n_rejected / max(self.n_windows + self.n_rejected, 1)
        return f"{self.n_windows} clean windows, {share:.0%} discarded as artefact"

    def to_dict(self) -> dict[str, object]:
        return {
            "change_db": self.change_db,
            "relative_change_db": self.relative_change_db,
            "z": self.z,
            "relative": self.relative,
            "per_channel_db": self.per_channel_db,
            "channels": list(self.channels),
            "stability": self.stability,
            "movement_g": self.movement_g,
            "movement_change_g": self.movement_change_g,
            "heart_rate_bpm": self.heart_rate_bpm,
            "heart_rate_change_bpm": self.heart_rate_change_bpm,
            "dominant_band": self.dominant_band,
            "spread_db": self.spread_db,
            "n_windows": self.n_windows,
            "n_rejected": self.n_rejected,
            "t_start": self.t_start,
            "t_end": self.t_end,
        }

    def summary_line(self) -> str:
        parts = " ".join(
            f"{b}{self.relative_change_db[b]:+.1f}dB" for b in CARD_BANDS if b in self.relative_change_db
        )
        hr = f" hr {self.heart_rate_bpm:.0f}bpm" if self.heart_rate_bpm else ""
        return (
            f"{parts} | stability band {self.dominant_band} | stability {self.stability:.2f} "
            f"| movement {self.movement_change_g:+.3f}g{hr}"
        )


def summarise(
    windows: list[WindowFeatures],
    baseline: BaselineStats,
    cfg: CardsConfig,
    motion: MotionSummary,
    events: list[Event] | None = None,
    baseline_hr: float | None = None,
    baseline_movement_g: float = 0.0,
) -> StateFeatures:
    """Condense the reading's clean windows into one set of features."""
    accepted = [w for w in windows if w.accepted]
    n_rejected = len(windows) - len(accepted)
    if not accepted:
        raise RuntimeError("no clean windows in the reading - too much movement or poor contact")

    channels = accepted[0].channels
    # (windows, channels) of dB change, per band.
    per_band = {band: np.array([baseline.change_db(w)[band] for w in accepted]) for band in baseline.median_log10}
    per_band_z = {band: np.array([baseline.z(w)[band] for w in accepted]) for band in baseline.median_log10}
    per_band_rel = {
        band: np.array([baseline.relative_change_db(w)[band] for w in accepted])
        for band in baseline.median_relative
    }

    change_db = {b: float(np.mean(v)) for b, v in per_band.items()}
    relative_change_db = {b: float(np.mean(v)) for b, v in per_band_rel.items()}
    z = {b: float(np.mean(v)) for b, v in per_band_z.items()}
    relative = {
        b: float(np.mean([w.mean_relative(b) for w in accepted])) for b in accepted[0].relative
    }
    per_channel_db = {b: [float(x) for x in np.mean(v, axis=0)] for b, v in per_band.items()}

    # Only a band that carries a suit may be called dominant. Delta moves most on a
    # Muse but votes for nothing, so naming it credits the card to evidence it was not
    # built from.
    dominant = max(SUIT_BANDS, key=lambda b: relative_change_db.get(b, -np.inf))

    # Per-band window-to-window spread: this reading's own noise floor.
    spread_db = {b: float(np.std(np.mean(v, axis=1))) for b, v in per_band_rel.items()}

    # Stability: how tightly the dominant band's change held over the reading.
    spread = spread_db[dominant]
    stability = float(np.exp(-spread / max(cfg.stability_scale_db, 1e-6)))
    # Discarded windows are themselves evidence of an unsteady reading.
    reject_share = n_rejected / max(len(windows), 1)
    stability = float(np.clip(stability * (1.0 - 0.5 * reject_share), 0.0, 1.0))

    hr = motion.heart_rate_bpm
    hr_change = (hr - baseline_hr) if (hr is not None and baseline_hr is not None) else None

    return StateFeatures(
        change_db=change_db,
        relative_change_db=relative_change_db,
        z=z,
        relative=relative,
        per_channel_db=per_channel_db,
        channels=channels,
        stability=stability,
        instability=1.0 - stability,
        movement_g=motion.movement_g,
        movement_change_g=motion.movement_g - baseline_movement_g,
        heart_rate_bpm=hr,
        heart_rate_change_bpm=hr_change,
        dominant_band=dominant,
        spread_db=spread_db,
        n_windows=len(accepted),
        n_rejected=n_rejected,
        events=list(events or []),
        t_start=accepted[0].t_end,
        t_end=accepted[-1].t_end,
    )
