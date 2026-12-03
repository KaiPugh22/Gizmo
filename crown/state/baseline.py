"""The wearer's own baseline. Every feature downstream is a change from it."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from crown.types import WindowFeatures

_EPS = 1e-12


@dataclass
class BaselineStats:
    """Median and spread of log-power per band, per channel."""

    channels: tuple[str, ...]
    median_log10: dict[str, np.ndarray]
    mad_log10: dict[str, np.ndarray]
    median_relative: dict[str, np.ndarray]
    n_windows: int
    seconds: float

    def change_db(self, window: WindowFeatures) -> dict[str, np.ndarray]:
        """Per-channel change from baseline, in dB (10*log10 of the power ratio)."""
        out: dict[str, np.ndarray] = {}
        for band, med in self.median_log10.items():
            current = np.log10(np.maximum(window.absolute[band], _EPS))
            out[band] = 10.0 * (current - med)
        return out

    def relative_change_db(self, window: WindowFeatures) -> dict[str, np.ndarray]:
        """Change in each band's *share* of the total band, in dB.

        This is what chooses a suit. Unlike absolute power it is immune to the
        whole signal getting quieter or louder between the baseline and the
        reading, which otherwise pushes every band negative at once.
        """
        out: dict[str, np.ndarray] = {}
        for band, med in self.median_relative.items():
            current = np.maximum(window.relative[band], _EPS)
            out[band] = 10.0 * np.log10(current / np.maximum(med, _EPS))
        return out

    def z(self, window: WindowFeatures) -> dict[str, np.ndarray]:
        """Robust z-score of log power against the baseline spread."""
        out: dict[str, np.ndarray] = {}
        for band, med in self.median_log10.items():
            spread = np.maximum(self.mad_log10[band], 1e-3)
            current = np.log10(np.maximum(window.absolute[band], _EPS))
            out[band] = (current - med) / spread
        return out

    def to_dict(self) -> dict[str, object]:
        return {
            "channels": list(self.channels),
            "n_windows": self.n_windows,
            "seconds": self.seconds,
            "median_log10": {k: v.tolist() for k, v in self.median_log10.items()},
            "mad_log10": {k: v.tolist() for k, v in self.mad_log10.items()},
            "median_relative": {k: v.tolist() for k, v in self.median_relative.items()},
        }


@dataclass
class BaselineCollector:
    """Accumulates clean windows, then condenses them into :class:`BaselineStats`."""

    min_windows: int = 40
    _windows: list[WindowFeatures] = field(default_factory=list)

    def add(self, window: WindowFeatures) -> bool:
        """Add a window; returns True if it was accepted."""
        if not window.accepted:
            return False
        self._windows.append(window)
        return True

    @property
    def n_accepted(self) -> int:
        return len(self._windows)

    def finalize(self) -> BaselineStats:
        if len(self._windows) < self.min_windows:
            raise RuntimeError(
                f"baseline needs at least {self.min_windows} clean windows, "
                f"got {len(self._windows)} - check contact quality and try to hold still"
            )
        bands = self._windows[0].absolute.keys()
        median: dict[str, np.ndarray] = {}
        mad: dict[str, np.ndarray] = {}
        median_relative: dict[str, np.ndarray] = {}
        for band in bands:
            median_relative[band] = np.median(
                np.array([w.relative[band] for w in self._windows]), axis=0
            )
            stack = np.log10(
                np.maximum(np.array([w.absolute[band] for w in self._windows]), _EPS)
            )  # (windows, channels)
            med = np.median(stack, axis=0)
            median[band] = med
            mad[band] = np.median(np.abs(stack - med), axis=0) * 1.4826
        span = self._windows[-1].t_end - self._windows[0].t_end
        return BaselineStats(
            channels=self._windows[0].channels,
            median_log10=median,
            mad_log10=mad,
            median_relative=median_relative,
            n_windows=len(self._windows),
            seconds=float(span),
        )
