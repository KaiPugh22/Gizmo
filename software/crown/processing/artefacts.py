"""Blink and jaw-clench detection on the analysis windows.

Both are artefacts as far as the band powers are concerned: windows that contain
them are excluded. Clench events are also sent over OSC, but no longer seal a
reading (not validated on the Muse; see MUSE_TEST.md). When the reference-free
BlinkStream runs (the normal Muse case), the blink events here are discarded by
the Pipeline and only mark windows; blink events come from crown.processing.blinks.
"""

from __future__ import annotations

from collections import deque

import numpy as np
from scipy import signal

from crown.config import ArtefactConfig
from crown.processing.bands import integrate_band
from crown.types import Event


def _mad(x: np.ndarray) -> float:
    med = float(np.median(x))
    return float(np.median(np.abs(x - med))) * 1.4826


class ArtefactDetector:
    """Stateful across windows: debounces events and tracks a rolling reference."""

    def __init__(self, channels: tuple[str, ...], sample_rate: float, cfg: ArtefactConfig) -> None:
        self.cfg = cfg
        self.channels = channels
        self.sample_rate = sample_rate
        self._blink_rows = [i for i, c in enumerate(channels) if c in cfg.blink.channels]
        self._clench_rows = [i for i, c in enumerate(channels) if c in cfg.clench.channels]
        if not self._blink_rows:  # unknown montage: fall back to everything
            self._blink_rows = list(range(len(channels)))
        if not self._clench_rows:
            self._clench_rows = list(range(len(channels)))
        self._last_blink = 0.0
        self._last_clench = 0.0
        self._clench_ref: deque[float] = deque(maxlen=cfg.clench.reference_windows)
        self._clench_active = False
        self._hot_since: float | None = None  # when the current over-threshold run began
        self.clench_hot = False  # the last window was part of a clench episode

    # -- blinks ------------------------------------------------------------
    def _blinks(self, filtered: np.ndarray, ts: np.ndarray) -> tuple[list[Event], bool]:
        """Return (new events, whether any blink is present in this window).

        The two differ because overlapping windows see the same blink: it is
        reported once, but every window containing it is still contaminated.
        """
        cfg = self.cfg.blink
        events: list[Event] = []
        present = False
        distance = max(1, int(cfg.min_interval_s * self.sample_rate))
        for row in self._blink_rows:
            x = filtered[row]
            threshold = max(cfg.threshold_uv, cfg.mad_multiplier * _mad(x))
            peaks, props = signal.find_peaks(np.abs(x), height=threshold, distance=distance)
            present = present or bool(peaks.size)
            for k, idx in enumerate(peaks):
                t = float(ts[idx])
                if t - self._last_blink < cfg.min_interval_s:
                    continue
                self._last_blink = t
                width_s = self._deflection_seconds(np.abs(x), int(idx), threshold * 0.5)
                kind = "long_blink" if width_s >= cfg.long_blink_s else "blink"
                events.append(
                    Event(
                        kind=kind,  # type: ignore[arg-type]
                        t=t,
                        magnitude=float(props["peak_heights"][k]),
                        duration=width_s,
                        channel=self.channels[row],
                    )
                )
        events.sort(key=lambda e: e.t)
        return events, present

    def _deflection_seconds(self, magnitude: np.ndarray, peak: int, floor: float) -> float:
        """How long the deflection around `peak` stays above `floor`.

        The peak width at half prominence badly under-reads a blink once the
        1 Hz high-pass has sharpened it, and the long-blink label depends on this
        number, so measure the run directly.
        """
        above = magnitude >= floor
        lo = peak
        while lo > 0 and above[lo - 1]:
            lo -= 1
        hi = peak
        last = magnitude.size - 1
        while hi < last and above[hi + 1]:
            hi += 1
        return float(hi - lo + 1) / self.sample_rate

    # -- clench ------------------------------------------------------------
    def _clench(self, freqs: np.ndarray, psd: np.ndarray, t_end: float) -> list[Event]:
        cfg = self.cfg.clench
        power = integrate_band(freqs, psd, *cfg.band)
        value = float(np.mean(power[self._clench_rows]))
        reference = float(np.median(self._clench_ref)) if len(self._clench_ref) >= 8 else 0.0
        events: list[Event] = []
        if reference > 0:
            ratio = value / reference
            if ratio >= cfg.ratio_threshold:
                if self._hot_since is None:
                    self._hot_since = t_end
                if t_end - self._hot_since > cfg.max_episode_s:
                    # Too long for a clench: a new level. Let the reference take it in, and
                    # stop excluding these windows - otherwise one step in ear-channel noise
                    # rejects every window after it, for good.
                    self._clench_ref.append(value)
                    return events
                self.clench_hot = True
                if not self._clench_active and t_end - self._last_clench >= cfg.min_interval_s:
                    self._clench_active = True
                    self._last_clench = t_end
                    events.append(Event(kind="clench", t=t_end, magnitude=ratio))
            else:
                self._clench_active = False
                self._hot_since = None
                self._clench_ref.append(value)
        else:
            self._clench_ref.append(value)
        return events

    # -- entry point -------------------------------------------------------
    def process(
        self, filtered: np.ndarray, ts: np.ndarray, freqs: np.ndarray, psd: np.ndarray
    ) -> tuple[list[Event], bool]:
        """Return (events, window_contaminated)."""
        events, blink_present = self._blinks(filtered, ts)
        # A blink is broadband enough to look like a clench, so only test for a
        # clench in windows with no blink anywhere in them.
        self.clench_hot = False
        if not blink_present:
            events += self._clench(freqs, psd, float(ts[-1]))
        # Every window of a clench episode is muscle, not only the one that emitted the event.
        contaminated = blink_present or bool(events) or self.clench_hot
        return events, contaminated


def window_is_clean(
    filtered: np.ndarray, reject_peak_to_peak_uv: float
) -> tuple[bool, np.ndarray, str | None]:
    """Reject windows whose peak-to-peak amplitude says 'artefact, not brain'."""
    p2p = np.ptp(filtered, axis=1)
    worst = float(np.max(p2p)) if p2p.size else 0.0
    if worst > reject_peak_to_peak_uv:
        return False, p2p, f"peak-to-peak {worst:.0f} uV"
    if not np.all(np.isfinite(filtered)):
        return False, p2p, "non-finite samples"
    return True, p2p, None
