"""Per-channel contact / signal quality."""

from __future__ import annotations

import numpy as np

from crown.config import QualityConfig
from crown.processing.bands import integrate_band
from crown.types import ChannelQuality


def quality_label(score: float, cfg: QualityConfig, railed: bool = False) -> str:
    """Config-driven version of :attr:`ChannelQuality.label`."""
    if railed:
        return "OFF"
    if score >= cfg.good_score:
        return "GOOD"
    if score >= cfg.fair_score:
        return "FAIR"
    return "POOR"


def _span_score(value: float, lo: float, hi: float) -> float:
    """1.0 inside [lo, hi], tailing off outside it."""
    if lo <= value <= hi:
        return 1.0
    if value < lo:
        return float(max(0.0, value / lo)) if lo > 0 else 0.0
    return float(max(0.0, 1.0 - (value - hi) / hi))


def channel_quality(
    raw: np.ndarray,
    filtered: np.ndarray,
    freqs: np.ndarray,
    psd: np.ndarray,
    channels: tuple[str, ...],
    cfg: QualityConfig,
    line_hz: float = 50.0,
) -> tuple[ChannelQuality, ...]:
    """Score each channel on amplitude, mains pickup and railing."""
    rms = np.sqrt(np.mean(np.square(filtered), axis=1))

    # Raw Muse channels carry a DC offset of their own - measured up to +287 uV on AF8 -
    # so an absolute threshold on |raw| marks a perfectly good channel as railed. Judge
    # the excursion from each channel's own level instead.
    centred = raw - np.median(raw, axis=1, keepdims=True)
    excursion = np.max(np.abs(centred), axis=1) > cfg.rail_uv

    # Real saturation is unambiguous: the amplifier clips flat at the ADC rail.
    clipped = np.mean(np.abs(raw) >= cfg.saturation_uv * 0.99, axis=1)
    rail = excursion | (clipped > cfg.saturation_fraction)
    line = integrate_band(freqs, psd, line_hz - 2.0, line_hz + 2.0)
    total = integrate_band(freqs, psd, 1.0, 45.0)
    ratio = np.divide(line, total, out=np.zeros_like(line), where=total > 0)

    out: list[ChannelQuality] = []
    for i, name in enumerate(channels):
        amp = _span_score(float(rms[i]), *cfg.rms_range_uv)
        noise = float(max(0.0, 1.0 - ratio[i] / cfg.line_noise_ratio_max)) if cfg.line_noise_ratio_max else 1.0
        score = 0.0 if rail[i] else float(np.clip(0.6 * amp + 0.4 * noise, 0.0, 1.0))
        out.append(
            ChannelQuality(
                channel=name,
                rms_uv=float(rms[i]),
                line_noise_ratio=float(ratio[i]),
                railed=bool(rail[i]),
                score=score,
                saturated_fraction=float(clipped[i]),
            )
        )
    return tuple(out)
