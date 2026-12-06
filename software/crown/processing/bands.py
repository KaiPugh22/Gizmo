"""Band powers from a Welch power spectral density."""

from __future__ import annotations

import numpy as np
from scipy import signal

# numpy 2.0 renamed trapz -> trapezoid
_trapz = getattr(np, "trapezoid", getattr(np, "trapz", None))


def welch_psd(x: np.ndarray, sample_rate: float, nperseg: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Return (freqs, psd) with psd shaped (channels, freqs), units uV^2/Hz."""
    n = x.shape[1]
    if nperseg is None:
        nperseg = int(min(n, max(64, 2 ** int(np.floor(np.log2(max(sample_rate, 32)))))))
    nperseg = int(min(nperseg, n))
    freqs, psd = signal.welch(
        x,
        fs=sample_rate,
        nperseg=nperseg,
        noverlap=nperseg // 2,
        window="hann",
        detrend="constant",
        axis=1,
    )
    return freqs, np.atleast_2d(psd)


def integrate_band(freqs: np.ndarray, psd: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """Integrate the PSD over [lo, hi) -> (channels,) uV^2."""
    mask = (freqs >= lo) & (freqs < hi)
    if not mask.any():
        return np.zeros(psd.shape[0])
    return _trapz(psd[:, mask], freqs[mask], axis=1)


def band_powers(
    freqs: np.ndarray,
    psd: np.ndarray,
    bands: dict[str, tuple[float, float]],
    total_band: tuple[float, float],
) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    """Return (absolute uV^2 per band, relative fraction of the total band)."""
    absolute = {name: integrate_band(freqs, psd, lo, hi) for name, (lo, hi) in bands.items()}
    total = integrate_band(freqs, psd, *total_band)
    total = np.where(total <= 0, np.nan, total)
    relative = {name: np.nan_to_num(p / total) for name, p in absolute.items()}
    return absolute, relative
