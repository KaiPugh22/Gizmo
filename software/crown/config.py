"""Typed configuration, loaded from config.yaml."""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TypeVar, get_args, get_origin, get_type_hints

import yaml

DEFAULT_CONFIG_PATH = Path("config.yaml")

T = TypeVar("T")


# --------------------------------------------------------------------------- source


@dataclass
class MuseConfig:
    board: str = "muse_2"
    mac_address: str = ""
    serial_number: str = ""
    timeout: int = 20
    enable_ppg: bool = True
    ppg_command: str = ""  # blank = pick by model (p50 for Muse 2, p61 for Muse S)
    drop_channels: list[str] = field(default_factory=lambda: ["AUX", "Right AUX", "OTHER"])


@dataclass
class OscSourceConfig:
    host: str = "0.0.0.0"
    port: int = 5000
    sample_rate: float = 256.0


@dataclass
class ReplayConfig:
    realtime: bool = True


@dataclass
class SyntheticConfig:
    seed: int = 7
    alpha_cycle_s: float = 20.0


@dataclass
class SourceConfig:
    kind: str = "muse"
    muse: MuseConfig = field(default_factory=MuseConfig)
    osc: OscSourceConfig = field(default_factory=OscSourceConfig)
    replay: ReplayConfig = field(default_factory=ReplayConfig)
    synthetic: SyntheticConfig = field(default_factory=SyntheticConfig)


# ----------------------------------------------------------------------- processing


@dataclass
class ProcessingConfig:
    notch_hz: float = 50.0
    notch_q: float = 30.0
    bandpass: tuple[float, float] = (1.0, 40.0)
    filter_order: int = 4
    window_seconds: float = 2.0
    hop_seconds: float = 0.25
    pad_seconds: float = 1.0
    reject_peak_to_peak_uv: float = 150.0
    bands: dict[str, tuple[float, float]] = field(
        default_factory=lambda: {
            "delta": (1.0, 4.0),
            "theta": (4.0, 8.0),
            "alpha": (8.0, 13.0),
            "beta": (13.0, 30.0),
            "gamma": (30.0, 40.0),
        }
    )
    # Denominator for relative power. Deliberately starts at 4 Hz, not 1 Hz: on a
    # dry-electrode Muse, delta is dominated by ocular drift, which rises when the eyes
    # close and swamps every other band's share. Measured on a real eyes-closed test:
    # alpha rose 3.4 dB but delta rose 4.9 dB, so alpha's share of 1-40 Hz moved +2%
    # (p=0.83) while its share of 4-40 Hz moved +26% (p=0.0002).
    total_band: tuple[float, float] = (4.0, 40.0)


@dataclass
class BlinkConfig:
    channels: list[str] = field(default_factory=lambda: ["AF7", "AF8"])
    threshold_uv: float = 75.0
    mad_multiplier: float = 4.0
    min_interval_s: float = 0.30
    long_blink_s: float = 0.25


@dataclass
class ClenchConfig:
    channels: list[str] = field(default_factory=lambda: ["TP9", "TP10"])
    band: tuple[float, float] = (20.0, 40.0)
    ratio_threshold: float = 4.0
    min_interval_s: float = 1.0
    reference_windows: int = 80
    # Over-threshold for longer than this is a new level (jaw tension, a noisier contact),
    # not a clench: the reference starts taking it in and its windows stop being excluded.
    max_episode_s: float = 5.0


@dataclass
class ArtefactConfig:
    blink: BlinkConfig = field(default_factory=BlinkConfig)
    clench: ClenchConfig = field(default_factory=ClenchConfig)


@dataclass
class QualityConfig:
    rms_range_uv: tuple[float, float] = (1.0, 60.0)
    line_noise_ratio_max: float = 0.40
    rail_uv: float = 400.0  # excursion from the channel's own DC level, not from zero
    saturation_uv: float = 1000.0  # the Muse's ADC rail; real recordings clip here exactly
    saturation_fraction: float = 0.002  # this share of clipped samples means saturated
    good_score: float = 0.70
    fair_score: float = 0.45


@dataclass
class BaselineConfig:
    seconds: float = 25.0
    min_accepted_windows: int = 40


@dataclass
class SessionConfig:
    quality_settle_s: float = 8.0
    # Share of windows in the settle period that must be clean. Not 1.0: a blink
    # rejects ~8 overlapping windows, so an unbroken run is impossible with the eyes
    # open. The baseline needs 40 clean windows out of ~100, so 0.5 predicts it.
    min_accepted_share: float = 0.5
    quality_timeout_s: float = 180.0
    reading_seconds: float = 45.0
    min_reading_seconds: float = 30.0
    seal_timeout_s: float = 30.0
    countdown: bool = True


# ---------------------------------------------------------------------------- cards


@dataclass
class WandsConfig:
    movement_gain: float = 8.0
    hr_gain: float = 0.15


@dataclass
class MajorConfig:
    min_change_db: float = 4.0
    min_stability: float = 0.75
    probability: float = 0.6


@dataclass
class CardsConfig:
    suit_weights: dict[str, float] = field(
        default_factory=lambda: {"cups": 1.0, "swords": 1.0, "pentacles": 1.0, "wands": 1.0}
    )
    wands: WandsConfig = field(default_factory=WandsConfig)
    softmax_temperature: float = 0.8
    # Honesty floors. Below either of these the suit call is not evidence, and the
    # explanation says so instead of asserting a brain state.
    min_effect_db: float = 0.5  # the winning suit's own score must clear this
    min_margin_db: float = 0.5  # ...and must lead the runner-up by this much
    stability_scale_db: float = 3.0
    rank_jitter: int = 1
    reversed_instability: float = 0.55
    reversed_movement_g: float = 0.05
    major: MajorConfig = field(default_factory=MajorConfig)


# -------------------------------------------------------------------------- outputs


@dataclass
class OscOutputConfig:
    enabled: bool = True
    host: str = "127.0.0.1"
    port: int = 9000


@dataclass
class RecorderConfig:
    enabled: bool = True
    dir: str = "data/recordings"


@dataclass
class OutputsConfig:
    osc: OscOutputConfig = field(default_factory=OscOutputConfig)
    console: bool = True
    recorder: RecorderConfig = field(default_factory=RecorderConfig)


@dataclass
class Config:
    source: SourceConfig = field(default_factory=SourceConfig)
    processing: ProcessingConfig = field(default_factory=ProcessingConfig)
    artefacts: ArtefactConfig = field(default_factory=ArtefactConfig)
    quality: QualityConfig = field(default_factory=QualityConfig)
    baseline: BaselineConfig = field(default_factory=BaselineConfig)
    session: SessionConfig = field(default_factory=SessionConfig)
    cards: CardsConfig = field(default_factory=CardsConfig)
    outputs: OutputsConfig = field(default_factory=OutputsConfig)


# ------------------------------------------------------------------------ building


def _coerce(annotation: Any, value: Any) -> Any:
    """Turn plain YAML values into the types the dataclasses declare."""
    if dataclasses.is_dataclass(annotation):
        return _build(annotation, value or {})
    origin = get_origin(annotation)
    if origin is tuple:
        return tuple(value)
    if origin is list:
        (inner,) = get_args(annotation) or (Any,)
        return [_coerce(inner, v) for v in value]
    if origin is dict:
        _, inner = get_args(annotation) or (Any, Any)
        return {k: _coerce(inner, v) for k, v in (value or {}).items()}
    return value


def _build(cls: type[T], data: dict[str, Any]) -> T:
    if not isinstance(data, dict):
        raise TypeError(f"expected a mapping for {cls.__name__}, got {type(data).__name__}")
    hints = get_type_hints(cls)
    known = {f.name for f in dataclasses.fields(cls)}
    unknown = set(data) - known
    if unknown:
        raise ValueError(f"unknown key(s) in {cls.__name__}: {', '.join(sorted(unknown))}")
    kwargs = {k: _coerce(hints[k], v) for k, v in data.items()}
    return cls(**kwargs)


def load_config(path: str | Path | None = None) -> Config:
    """Load config.yaml, falling back to the dataclass defaults if it is absent."""
    p = Path(path) if path else DEFAULT_CONFIG_PATH
    if not p.exists():
        if path is not None:
            raise FileNotFoundError(f"config file not found: {p}")
        return Config()
    data = yaml.safe_load(p.read_text()) or {}
    return _build(Config, data)
