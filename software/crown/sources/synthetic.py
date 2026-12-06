"""A fake headset: pink-ish EEG with alternating alpha, blinks and movement.

Lets the whole pipeline - including the card mapping - be developed and tested
with no hardware present.
"""

from __future__ import annotations

import time

import numpy as np
from scipy import signal

from crown.config import SyntheticConfig
from crown.sources.base import Source
from crown.types import Chunk

CHANNELS = ("TP9", "AF7", "AF8", "TP10")
# Paul Kellet's pink-noise filter. Used with persistent state so the noise is
# stationary: an FFT-per-chunk version makes the spectrum depend on how many
# samples happen to arrive at once, which shows up downstream as a fake shift
# between the baseline and the reading.
_PINK_B = np.array([0.049922035, -0.095993537, 0.050612699, -0.004408786])
_PINK_A = np.array([1.0, -2.494956002, 2.017265875, -0.522189400])
_PINK_GAIN = 140.0  # scales the filter output to roughly 12 uV RMS
_FS = 256.0
_IMU_FS = 52.0
_PPG_FS = 64.0


def _blink_shape_at(local: np.ndarray, rise: float, fall: float) -> np.ndarray:
    """Asymmetric lid pulse evaluated at arbitrary times within the event.

    Taking absolute time as the argument is what lets one event span any number
    of chunks without being clipped at a chunk boundary.
    """
    return np.where(local < rise,
                    np.sin(np.pi / 2 * np.clip(local / rise, 0, 1)),
                    np.exp(-(local - rise) / fall))


# amp is the raw peak in microvolts; rise/fall are the lid dynamics in seconds
_EVENT_SPEC = {
    "blink":      {"amp": 200.0, "rise": 0.04, "fall": 0.16, "dur": 0.40},
    "long_blink": {"amp": 240.0, "rise": 0.12, "fall": 0.45, "dur": 1.10},
    "clench":     {"amp": 0.0,   "rise": 0.0,  "fall": 0.0,  "dur": 0.60},
}


class SyntheticSource(Source):
    name = "synthetic"

    def __init__(self, cfg: SyntheticConfig) -> None:
        self.cfg = cfg
        self._rng = np.random.default_rng(cfg.seed)
        self._t0 = 0.0
        self._eeg_n = 0
        self._imu_n = 0
        self._ppg_n = 0
        self._next_blink = 0.0
        self._condition: str | None = None
        # Scheduled events as (start_time, kind). Rendered from ABSOLUTE time so an
        # event spanning several chunks is drawn whole - adding it only within the
        # chunk that starts it truncates a 200 ms blink to one chunk's width, which
        # at 60 fps polling is ~6 samples.
        self._events: list[tuple[float, str]] = []
        self._pink_zi = np.zeros((len(CHANNELS), max(len(_PINK_A), len(_PINK_B)) - 1))
        self._next_clench = 0.0
        self._next_long_blink = 0.0
        self._next_double = 0.0

    def open(self) -> None:
        self._t0 = time.time()
        self._next_blink = self._t0 + float(self._rng.uniform(2.0, 6.0))
        self._next_clench = self._t0 + float(self._rng.uniform(20.0, 35.0))
        self._next_long_blink = self._t0 + float(self._rng.uniform(12.0, 20.0))
        # Not before ~45 s: a session's contact check and 25 s baseline come first, and extra
        # blinks there cost the baseline clean windows (every 10-16 s from the start failed
        # it for 12 of 24 seeds).
        self._next_double = self._t0 + float(self._rng.uniform(45.0, 55.0))

    def close(self) -> None:
        return None

    def set_condition(self, name: str) -> None:
        """"closed" raises the simulated alpha, "open" lowers it."""
        self._condition = name

    def _pink(self, n: int, channels: int) -> np.ndarray:
        """1/f-ish noise from a streaming IIR filter, independent of chunk size."""
        white = self._rng.standard_normal((channels, n))
        out, self._pink_zi = signal.lfilter(
            _PINK_B, _PINK_A, white, axis=1, zi=self._pink_zi
        )
        return out * _PINK_GAIN

    def read(self) -> list[Chunk]:
        now = time.time()
        chunks: list[Chunk] = []

        want = int((now - self._t0) * _FS) - self._eeg_n
        if want > 0:
            t = self._t0 + (self._eeg_n + np.arange(want)) / _FS
            self._eeg_n += want
            if self._condition is None:
                eyes_closed = (np.sin(2 * np.pi * t / self.cfg.alpha_cycle_s) > 0).astype(float)
            else:
                eyes_closed = np.full(want, 1.0 if self._condition == "closed" else 0.0)

            data = self._pink(want, 4)
            # Alpha, strongest at the posterior channels when "eyes are closed".
            alpha = np.sin(2 * np.pi * 10.2 * t + self._rng.uniform(0, 6.28))
            gain = np.array([18.0, 6.0, 6.0, 18.0])[:, None]
            data += gain * alpha[None, :] * (0.25 + 1.4 * eyes_closed)[None, :]
            # A little beta so the ratios are not degenerate.
            data += 3.0 * np.sin(2 * np.pi * 19.0 * t)[None, :]
            # Mains hum, so the notch filter has something to remove.
            data += 8.0 * np.sin(2 * np.pi * 50.0 * t)[None, :]

            # Schedule events; rendering happens from absolute time below.
            while self._next_blink < t[-1] + 1.0:
                self._events.append((self._next_blink, "blink"))
                self._next_blink += float(self._rng.uniform(3.0, 8.0))
            while self._next_long_blink < t[-1] + 1.0:
                self._events.append((self._next_long_blink, "long_blink"))
                self._next_long_blink += float(self._rng.uniform(12.0, 20.0))
            while self._next_clench < t[-1] + 1.0:
                self._events.append((self._next_clench, "clench"))
                self._next_clench += float(self._rng.uniform(20.0, 35.0))
            # A double blink (two blinks 0.35 s apart), the seal gesture, often enough that
            # a synthetic reading's seal window contains one.
            while self._next_double < t[-1] + 1.0:
                self._events.append((self._next_double, "blink"))
                self._events.append((self._next_double + 0.35, "blink"))
                self._next_double += float(self._rng.uniform(12.0, 18.0))

            for start, kind in list(self._events):
                spec = _EVENT_SPEC[kind]
                if start + spec["dur"] < t[0]:
                    self._events.remove((start, kind))
                    continue
                mask = (t >= start) & (t < start + spec["dur"])
                if not mask.any():
                    continue
                local = t[mask] - start
                if kind == "clench":
                    env = np.hanning(2 * local.size)[: local.size] if local.size > 1 else np.ones(1)
                    burst = env * 45.0 * self._rng.standard_normal(local.size)
                    burst += env * 30.0 * np.sin(2 * np.pi * 28.0 * local)
                    data[0, mask] += burst          # TP9
                    data[3, mask] += burst * 0.9    # TP10
                else:
                    shape = _blink_shape_at(local, spec["rise"], spec["fall"])
                    data[1, mask] += shape * spec["amp"]        # AF7
                    data[2, mask] += shape * spec["amp"] * 0.9  # AF8

            chunks.append(Chunk("eeg", t, data, CHANNELS, _FS))

        want = int((now - self._t0) * _IMU_FS) - self._imu_n
        if want > 0:
            t = self._t0 + (self._imu_n + np.arange(want)) / _IMU_FS
            self._imu_n += want
            accel = np.array([0.0, 0.0, 1.0])[:, None] + 0.01 * self._rng.standard_normal((3, want))
            gyro = 0.5 * self._rng.standard_normal((3, want))
            chunks.append(
                Chunk(
                    "imu",
                    t,
                    np.vstack([accel, gyro]),
                    ("accel_x", "accel_y", "accel_z", "gyro_x", "gyro_y", "gyro_z"),
                    _IMU_FS,
                )
            )

        want = int((now - self._t0) * _PPG_FS) - self._ppg_n
        if want > 0:
            t = self._t0 + (self._ppg_n + np.arange(want)) / _PPG_FS
            self._ppg_n += want
            pulse = 1000.0 + 40.0 * np.sin(2 * np.pi * (68.0 / 60.0) * t)
            chunks.append(Chunk("ppg", t, pulse[None, :], ("ppg0",), _PPG_FS))

        return chunks

    @property
    def eeg_channels(self) -> tuple[str, ...]:
        return CHANNELS

    @property
    def eeg_sample_rate(self) -> float:
        return _FS
