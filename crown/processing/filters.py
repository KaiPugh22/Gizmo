"""Notch and band-pass filtering.

Filtering is done per analysis window over a padded buffer and the padding is
then discarded, which gives zero-phase output without any streaming filter
state to get out of sync.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import signal


@dataclass
class FilterBank:
    sample_rate: float
    notch_hz: float = 50.0
    notch_q: float = 30.0
    low_hz: float = 1.0
    high_hz: float = 40.0
    order: int = 4

    def __post_init__(self) -> None:
        nyq = self.sample_rate / 2.0
        high = min(self.high_hz, nyq * 0.98)
        if not 0 < self.low_hz < high:
            raise ValueError(f"bad band-pass {self.low_hz}-{self.high_hz} Hz at {self.sample_rate} Hz")
        self._band_sos = signal.butter(
            self.order, [self.low_hz / nyq, high / nyq], btype="bandpass", output="sos"
        )
        self._notch_sos: np.ndarray | None = None
        if self.notch_hz and self.notch_hz < nyq:
            b, a = signal.iirnotch(self.notch_hz, self.notch_q, self.sample_rate)
            self._notch_sos = signal.tf2sos(b, a)

    def apply(self, x: np.ndarray) -> np.ndarray:
        """Filter (channels, samples). Falls back to a causal pass if too short."""
        if x.shape[1] < 12:
            return x - np.mean(x, axis=1, keepdims=True)
        out = x - np.mean(x, axis=1, keepdims=True)
        for sos in (self._notch_sos, self._band_sos):
            if sos is None:
                continue
            padlen = min(3 * (2 * len(sos) + 1), x.shape[1] - 1)
            if padlen < 1:
                out = signal.sosfilt(sos, out, axis=1)
            else:
                out = signal.sosfiltfilt(sos, out, axis=1, padlen=padlen)
        return np.asarray(out, dtype=float)
