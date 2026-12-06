"""Common data types shared by every source, processing stage and output."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np

StreamKind = Literal["eeg", "ppg", "imu"]


@dataclass(slots=True)
class Chunk:
    """A block of consecutive samples from one stream.

    Every source yields this, so the pipeline never needs to know whether the
    data arrived over BLE, OSC or from a file.
    """

    kind: StreamKind
    timestamps: np.ndarray  # (n,) unix seconds, one per sample
    data: np.ndarray  # (n_channels, n), microvolts for EEG
    channels: tuple[str, ...]
    sample_rate: float

    def __post_init__(self) -> None:
        if self.data.ndim != 2:
            raise ValueError(f"{self.kind} data must be 2-D (channels, samples)")
        if self.data.shape[0] != len(self.channels):
            raise ValueError(
                f"{self.kind}: {self.data.shape[0]} rows but {len(self.channels)} channel names"
            )
        if self.data.shape[1] != self.timestamps.shape[0]:
            raise ValueError(f"{self.kind}: timestamps and samples disagree")

    @property
    def n_samples(self) -> int:
        return self.data.shape[1]


@dataclass(slots=True)
class ChannelQuality:
    channel: str
    rms_uv: float
    line_noise_ratio: float
    railed: bool
    score: float  # 0..1
    saturated_fraction: float = 0.0  # share of samples sitting on the ADC rail

    @property
    def label(self) -> str:
        if self.railed:
            return "OFF"
        if self.score >= 0.70:
            return "GOOD"
        if self.score >= 0.45:
            return "FAIR"
        return "POOR"


@dataclass(slots=True)
class WindowFeatures:
    """Band powers for one analysis window."""

    t_end: float
    channels: tuple[str, ...]
    absolute: dict[str, np.ndarray]  # band -> (n_channels,) uV^2
    relative: dict[str, np.ndarray]  # band -> (n_channels,) fraction of the total band
    peak_to_peak: np.ndarray  # (n_channels,) uV
    quality: tuple[ChannelQuality, ...]
    accepted: bool  # False when the window is contaminated
    reject_reason: str | None = None

    def mean_absolute(self, band: str) -> float:
        return float(np.mean(self.absolute[band]))

    def mean_relative(self, band: str) -> float:
        return float(np.mean(self.relative[band]))

    @property
    def overall_quality(self) -> float:
        return float(np.mean([q.score for q in self.quality])) if self.quality else 0.0


@dataclass(slots=True)
class Event:
    """A detected artefact, exposed as a deliberate trigger."""

    kind: Literal["blink", "long_blink", "double_blink", "clench"]
    t: float
    magnitude: float
    duration: float = 0.0
    channel: str = ""

    def as_row(self) -> dict[str, object]:
        return {
            "t": self.t,
            "kind": self.kind,
            "magnitude": self.magnitude,
            "duration": self.duration,
            "channel": self.channel,
        }


@dataclass(slots=True)
class MotionSummary:
    """Movement and heart rate over a stretch of time, both optional."""

    movement_g: float = 0.0
    heart_rate_bpm: float | None = None
    samples: int = 0
