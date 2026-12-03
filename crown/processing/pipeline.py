"""Ring buffers plus the sliding-window feature computation."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from crown.config import Config
from crown.processing.artefacts import ArtefactDetector, window_is_clean
from crown.processing.bands import band_powers, welch_psd
from crown.processing.blinks import BlinkConfig, BlinkStream, DoubleBlinkTracker
from crown.processing.filters import FilterBank
from crown.processing.quality import channel_quality
from crown.types import Chunk, Event, MotionSummary, WindowFeatures


class RingBuffer:
    """Fixed-size circular buffer of (channels, samples) plus timestamps."""

    def __init__(self, n_channels: int, capacity: int) -> None:
        self.capacity = max(capacity, 1)
        self._data = np.zeros((n_channels, self.capacity), dtype=float)
        self._ts = np.zeros(self.capacity, dtype=float)
        self.written = 0

    def append(self, data: np.ndarray, ts: np.ndarray) -> None:
        n = data.shape[1]
        if n == 0:
            return
        if n > self.capacity:
            data, ts, n = data[:, -self.capacity :], ts[-self.capacity :], self.capacity
        idx = (np.arange(n) + self.written) % self.capacity
        self._data[:, idx] = data
        self._ts[idx] = ts
        self.written += n

    @property
    def filled(self) -> int:
        return min(self.written, self.capacity)

    def latest(self, n: int) -> tuple[np.ndarray, np.ndarray]:
        n = min(n, self.filled)
        idx = np.arange(self.written - n, self.written) % self.capacity
        return self._data[:, idx], self._ts[idx]


@dataclass
class PipelineOutput:
    windows: list[WindowFeatures] = field(default_factory=list)
    events: list[Event] = field(default_factory=list)
    eeg: list[Chunk] = field(default_factory=list)
    imu: list[Chunk] = field(default_factory=list)
    ppg: list[Chunk] = field(default_factory=list)


class Pipeline:
    """Feeds chunks in, gets band powers, quality and events out."""

    def __init__(self, channels: tuple[str, ...], sample_rate: float, cfg: Config) -> None:
        self.channels = channels
        self.sample_rate = sample_rate
        self.cfg = cfg
        p = cfg.processing
        self.window_n = max(int(p.window_seconds * sample_rate), 32)
        self.pad_n = int(p.pad_seconds * sample_rate)
        self.hop_n = max(int(p.hop_seconds * sample_rate), 1)
        capacity = self.window_n + 2 * self.pad_n + int(sample_rate)
        self._buf = RingBuffer(len(channels), capacity)
        self._next_at = self.window_n + self.pad_n
        self.filters = FilterBank(
            sample_rate=sample_rate,
            notch_hz=p.notch_hz,
            notch_q=p.notch_q,
            low_hz=p.bandpass[0],
            high_hz=p.bandpass[1],
            order=p.filter_order,
        )
        self.detector = ArtefactDetector(channels, sample_rate, cfg.artefacts)
        # Blink and long-blink EVENTS (the triggers: the reading's seal gesture, the OSC
        # stream) come from the reference-free detector. ArtefactDetector still flags
        # contaminated windows - it is deliberately sensitive, which is right for rejecting
        # band-power windows - but its per-channel amplitude events were not safe to act on:
        # a single loose electrode could end a reading. Without AF7/AF8 it stays in charge.
        try:
            self.blinks: BlinkStream | None = BlinkStream(
                channels, sample_rate, BlinkConfig(long_blink_s=cfg.artefacts.blink.long_blink_s))
        except ValueError:
            self.blinks = None
        self.doubles = DoubleBlinkTracker()
        self._imu = _MotionTracker()
        self._ppg = _HeartRateTracker()

    def push(self, chunks: list[Chunk]) -> PipelineOutput:
        out = PipelineOutput()
        # IMU first: the blink stream judges a stretch of EEG together with the gyro up to
        # the same time, and sources hand over the gyro that arrived with the EEG after it.
        for chunk in sorted(chunks, key=lambda c: c.kind != "imu"):
            if chunk.kind == "eeg":
                out.eeg.append(chunk)
                self._buf.append(chunk.data, chunk.timestamps)
                if self.blinks is not None:
                    for b in self.blinks.push(chunk.data, chunk.timestamps):
                        out.events.append(Event(kind=b.kind, t=b.t, magnitude=b.amplitude_uv,
                                                duration=b.duration_s, channel=""))
                        pair = self.doubles.push(b)
                        if pair is not None:  # the deliberate gesture: duration is the gap
                            out.events.append(Event(
                                kind="double_blink", t=pair[1].t,
                                magnitude=(pair[0].amplitude_uv + pair[1].amplitude_uv) / 2,
                                duration=pair[1].t - pair[0].t, channel=""))
            elif chunk.kind == "imu":
                out.imu.append(chunk)
                self._imu.push(chunk)
                if self.blinks is not None:
                    self.blinks.push_imu(chunk)
            elif chunk.kind == "ppg":
                out.ppg.append(chunk)
                self._ppg.push(chunk)

        # If we fell a long way behind (a stall, or a fast replay), skip ahead
        # rather than grinding through a backlog of stale windows.
        max_backlog = self.hop_n * 8
        if self._buf.written - self._next_at > max_backlog:
            self._next_at = self._buf.written - max_backlog

        while self._buf.written >= self._next_at and self._buf.filled >= self.window_n:
            window, events = self._compute()
            if window is not None:
                out.windows.append(window)
                out.events.extend(events)
            self._next_at += self.hop_n
        return out

    def _compute(self) -> tuple[WindowFeatures | None, list[Event]]:
        p = self.cfg.processing
        raw, ts = self._buf.latest(self.window_n + self.pad_n)
        if raw.shape[1] < self.window_n:
            return None, []
        filtered_full = self.filters.apply(raw)
        filtered = filtered_full[:, -self.window_n :]
        window_ts = ts[-self.window_n :]
        raw_window = raw[:, -self.window_n :]

        freqs, psd = welch_psd(filtered, self.sample_rate)
        absolute, relative = band_powers(freqs, psd, p.bands, p.total_band)
        quality = channel_quality(
            raw_window, filtered, freqs, psd, self.channels, self.cfg.quality, p.notch_hz
        )
        events, contaminated = self.detector.process(filtered, window_ts, freqs, psd)
        if self.blinks is not None:  # contamination stays; the blink triggers come from BlinkStream
            events = [e for e in events if e.kind not in ("blink", "long_blink")]
        accepted, p2p, reason = window_is_clean(filtered, p.reject_peak_to_peak_uv)
        if accepted and contaminated:
            cause = events[0].kind if events else ("clench" if self.detector.clench_hot else "blink")
            accepted, reason = False, f"{cause} in window"

        return (
            WindowFeatures(
                t_end=float(window_ts[-1]),
                channels=self.channels,
                absolute=absolute,
                relative=relative,
                peak_to_peak=p2p,
                quality=quality,
                accepted=accepted,
                reject_reason=reason,
            ),
            events,
        )

    # -- extra streams -----------------------------------------------------
    def motion(self, since: float = 0.0) -> MotionSummary:
        return MotionSummary(
            movement_g=self._imu.movement(since),
            heart_rate_bpm=self._ppg.bpm(since),
            samples=self._imu.count(since),
        )


class _MotionTracker:
    """Keeps accelerometer magnitude so 'how still were they' can be answered."""

    def __init__(self, capacity: int = 20_000) -> None:
        self._ts = np.zeros(capacity)
        self._mag = np.zeros(capacity)
        self._n = 0
        self._cap = capacity

    def push(self, chunk: Chunk) -> None:
        rows = [i for i, c in enumerate(chunk.channels) if c.startswith("accel")]
        if not rows:
            return
        mag = np.linalg.norm(chunk.data[rows], axis=0)
        n = mag.size
        idx = (np.arange(n) + self._n) % self._cap
        self._ts[idx] = chunk.timestamps
        self._mag[idx] = mag
        self._n += n

    def _slice(self, since: float) -> np.ndarray:
        filled = min(self._n, self._cap)
        if filled == 0:
            return np.empty(0)
        idx = np.arange(self._n - filled, self._n) % self._cap
        ts, mag = self._ts[idx], self._mag[idx]
        return mag[ts >= since]

    def movement(self, since: float = 0.0) -> float:
        """RMS deviation of |accel| from its own mean, in g. 0 = perfectly still."""
        mag = self._slice(since)
        if mag.size < 4:
            return 0.0
        return float(np.sqrt(np.mean(np.square(mag - np.mean(mag)))))

    def count(self, since: float = 0.0) -> int:
        return int(self._slice(since).size)


class _HeartRateTracker:
    """Very simple peak-counting heart rate from the PPG channel."""

    def __init__(self, capacity: int = 20_000) -> None:
        self._ts = np.zeros(capacity)
        self._x = np.zeros(capacity)
        self._n = 0
        self._cap = capacity
        self.sample_rate = 64.0

    def push(self, chunk: Chunk) -> None:
        if chunk.data.shape[0] == 0:
            return
        self.sample_rate = chunk.sample_rate or self.sample_rate
        # Mid channel is the usual infrared one; any is fine for rate.
        x = chunk.data[min(1, chunk.data.shape[0] - 1)]
        n = x.size
        idx = (np.arange(n) + self._n) % self._cap
        self._ts[idx] = chunk.timestamps
        self._x[idx] = x
        self._n += n

    def bpm(self, since: float = 0.0) -> float | None:
        from scipy import signal as sp

        filled = min(self._n, self._cap)
        if filled < int(self.sample_rate * 8):
            return None
        idx = np.arange(self._n - filled, self._n) % self._cap
        ts, x = self._ts[idx], self._x[idx]
        keep = ts >= since
        ts, x = ts[keep], x[keep]
        if ts.size < int(self.sample_rate * 8):
            return None
        nyq = self.sample_rate / 2
        sos = sp.butter(3, [0.7 / nyq, 3.5 / nyq], btype="bandpass", output="sos")
        y = sp.sosfiltfilt(sos, x - np.mean(x))
        peaks, _ = sp.find_peaks(y, distance=int(0.4 * self.sample_rate), prominence=np.std(y) * 0.5)
        if peaks.size < 4:
            return None
        intervals = np.diff(ts[peaks])
        intervals = intervals[(intervals > 0.33) & (intervals < 1.7)]
        if intervals.size < 3:
            return None
        return float(60.0 / np.median(intervals))
