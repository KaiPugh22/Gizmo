"""Glances: which way the eyes just moved, from the moment they move.

On the Muse 2 a held gaze is invisible: the headset removes slow signals before digitising, so
a gaze step decays with a time constant of ~0.06-0.15 s. Only the MOVEMENT shows - a 100-150 uV
pulse on AF8-AF7, about 0.15 s long, rightward positive, the same for a look out to the side and
for the look back (MUSE_TEST.md, 2026-10-24). This reports each such pulse as a glance left or
right. It says which way the eyes just moved; it does not say where they are now, and summing
glances into a position was right only 53-75% of the time.

A pulse counts when, at its peak:
- |AF8-AF7| clears max(min_uv, mad_multiplier x its own noise over 30 s) and stays under max_uv
  (frowns, eyebrow raises and loose contacts made 400-2000 uV spikes; cued glances were 61-193);
- it is not a blink: blinks show on forehead-minus-ears, glances barely do;
- the ear pair TP10-TP9 moves the same way, by at least min_ear_uv and min_ear_ratio of the pulse
  (blinks and facial muscle barely reach it; this removes the phantom "right" glances blinks leak);
- no channel carries muscle noise (20-40 Hz) above emg_ratio x its own level (clench, frown);
- the head is not turning (gyro, when fed; the eyes move first, so the window runs past the peak).
All thresholds were set on the 2026-10-24 recordings they are scored on: one wearer, cued large
glances. Treat the numbers as in-sample until a new session confirms them.

Within a second of a pulse, a smaller pulse of the opposite sign is the filter's echo of it.

Streaming with causal filters whose state carries across chunks; long chunks are processed in
1 s pieces, and noise levels are refreshed on absolute 1 s boundaries, so the result does not
depend on how the signal is chunked. A glance is reported ~0.1-0.15 s after its peak (the peak
is ~45 ms after the eyes start to move), plus Bluetooth delay.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import signal


_EYE = ("AF7", "AF8", "TP9", "TP10")


@dataclass
class Glance:
    t: float  # peak of the pulse
    direction: int  # +1 right, -1 left
    amplitude_uv: float  # AF8-AF7 at the peak, band-passed
    ear_uv: float  # TP10-TP9 at the peak
    threshold_uv: float  # the detection threshold at the time


@dataclass
class GlanceConfig:
    band: tuple[float, float] = (0.5, 15.0)
    min_uv: float = 50.0
    mad_multiplier: float = 6.0  # 3-5 gave the same cued result, 7 lost moves (in-sample)
    max_uv: float = 400.0
    blink_ratio: float = 2.0  # max |forehead - ears| within blink_window_s over |AF8-AF7|
    blink_window_s: float = 0.1
    # TP10-TP9 must move the same way by at least this much: 0-10 uV gave the same cued result
    # (12 lost moves), and false glances fell from 6.5 to 4.5/min across that range.
    min_ear_uv: float = 10.0
    min_ear_ratio: float = 0.08  # real glances: 0.13-0.60 of the pulse
    emg_band: tuple[float, float] = (20.0, 40.0)
    emg_ratio: float = 4.0  # cued glances: at most 1.8x
    emg_window_s: tuple[float, float] = (0.3, 0.1)  # before, after the peak
    peak_window_s: float = 0.15  # once over threshold, the extreme within this is the pulse
    refractory_s: float = 0.4
    # The causal filter overshoots after a pulse: within ripple_window_s, a smaller pulse of the
    # opposite sign is that echo, not a glance back (a look back came 1.2 s or more later).
    ripple_window_s: float = 1.0
    ripple_ratio: float = 0.8  # 0.8-1.0 kept every cued glance; 0.6 let two quick same-way pulses echo
    max_motion_dps: float = 20.0  # max over [peak - 0.4, peak + 0.1]; cued glances peaked at 9.5
    gyro_wait_s: float = 0.5  # how long past the peak to wait for the gyro
    warmup_s: float = 4.0  # the causal filters settle and the noise estimate fills


class GlanceDetector:
    """Feed EEG chunks (and, optionally, IMU chunks); get each glance once, in order."""

    def __init__(self, channels: tuple[str, ...], sample_rate: float, cfg: GlanceConfig | None = None) -> None:
        self.cfg = cfg or GlanceConfig()
        self.fs = sample_rate
        try:
            self._rows = [channels.index(c) for c in _EYE]
        except ValueError:
            raise ValueError(f"glances need AF7, AF8, TP9 and TP10; this source has {', '.join(channels)}") from None
        self._sos = signal.butter(2, self.cfg.band, btype="bandpass", fs=sample_rate, output="sos")
        self._sos_emg = signal.butter(2, self.cfg.emg_band, btype="bandpass", fs=sample_rate, output="sos")
        self._keep = int(32 * sample_rate)
        self._reset()
        self._imu_t = np.zeros(0)
        self._imu_g = np.zeros((3, 0))
        self.count = 0
        self.rejections: dict[str, int] = {}

    def _reset(self) -> None:
        """Start (again): filters, buffers and the scan position. Also after a backward clock step."""
        self._zi: np.ndarray | None = None  # eye signals (3) then EMG per channel (4)
        self._last = np.zeros(4)  # last finite sample per channel, to stand in for NaN
        self._t = np.zeros(0)
        self._y = np.zeros((7, 0))  # h = AF8-AF7, e = forehead-ears, r = TP10-TP9, emg x4
        self._seen = 0  # samples ever appended; buffer index i is absolute index seen - len + i
        self._next = 0  # absolute index of the next sample to scan
        self._start_idx: int | None = None
        self._candidate: tuple[int, int] | None = None  # absolute (start, peak)
        self._quiet_until = -math.inf
        self._slot: int | None = None
        self._thr = math.inf
        self._emg_level = np.full(4, math.inf)

    def push_imu(self, chunk) -> None:
        rows = [i for i, c in enumerate(chunk.channels) if c.startswith("gyro")]
        if len(rows) != 3 or chunk.data.shape[1] == 0:
            return
        t, g = np.asarray(chunk.timestamps, dtype=float), np.asarray(chunk.data[rows], dtype=float)
        ok = np.isfinite(t) & np.isfinite(g).all(axis=0)
        self._imu_t = np.concatenate([self._imu_t, t[ok]])
        self._imu_g = np.concatenate([self._imu_g, g[:, ok]], axis=1)
        if self._imu_t.size:
            keep = self._imu_t >= self._imu_t[-1] - 40.0
            self._imu_t, self._imu_g = self._imu_t[keep], self._imu_g[:, keep]

    def push(self, data: np.ndarray, timestamps: np.ndarray) -> list[Glance]:
        finite = np.isfinite(timestamps)
        data, timestamps = data[:, finite], np.asarray(timestamps, dtype=float)[finite]
        out: list[Glance] = []
        step = max(1, int(self.fs))  # 1 s pieces: the buffer can never trim unscanned samples
        for a in range(0, timestamps.size, step):
            out += self._push_piece(data[:, a:a + step], timestamps[a:a + step])
        return out

    def _push_piece(self, data: np.ndarray, ts: np.ndarray) -> list[Glance]:
        if self._t.size and ts[0] < self._t[-1] - 0.1:
            self._reset()  # the clock stepped back: start again rather than misread times
        x = np.array([data[i] for i in self._rows], dtype=float)
        if self._zi is None:
            first = [x[k][np.isfinite(x[k])] for k in range(4)]
            self._last = np.array([f[0] if f.size else 0.0 for f in first])
        for k in range(4):  # a NaN sample would poison the carried filter state for good
            bad = ~np.isfinite(x[k])
            if bad.any():
                good = np.where(bad, 0, np.arange(x.shape[1]))
                np.maximum.accumulate(good, out=good)
                filled = x[k][good]
                filled[~np.isfinite(filled)] = self._last[k]
                x[k] = filled
            self._last[k] = x[k][-1]
        af7, af8, tp9, tp10 = x
        raw = np.vstack([af8 - af7, (af7 + af8) / 2 - (tp9 + tp10) / 2, tp10 - tp9, af7, af8, tp9, tp10])
        if self._zi is None:
            self._zi = np.stack([signal.sosfilt_zi(self._sos if k < 3 else self._sos_emg) * raw[k, 0] for k in range(7)])
            self._start_idx = self._seen
        y = np.empty_like(raw)
        for k in range(7):
            y[k], self._zi[k] = signal.sosfilt(self._sos if k < 3 else self._sos_emg, raw[k], zi=self._zi[k])
        self._t = np.concatenate([self._t, ts])[-self._keep:]
        self._y = np.concatenate([self._y, y], axis=1)[:, -self._keep:]
        self._seen += ts.size
        if self._next == 0:
            self._next = self._start_idx + int(self.cfg.warmup_s * self.fs)
        return self._scan()

    # -- helpers on absolute sample indices -------------------------------------------
    def _i(self, absolute: int) -> int:
        return absolute - (self._seen - self._t.size)

    def _levels(self, t: float) -> float:
        """Refresh the threshold and muscle levels at each absolute 1 s slot (30 s before it)."""
        slot = math.floor(t)
        if slot != self._slot:
            self._slot = slot
            sel = (self._t >= slot - 30.0) & (self._t < slot)
            if sel.sum() >= int(2 * self.fs):
                h = self._y[0, sel]
                mad = 1.4826 * float(np.median(np.abs(h - np.median(h))))
                self._thr = max(self.cfg.min_uv, self.cfg.mad_multiplier * mad)
                self._emg_level = np.median(np.abs(self._y[3:, sel]), axis=1) / 0.6745
            else:
                self._thr, self._emg_level = math.inf, np.full(4, math.inf)
        return self._thr

    def _scan(self) -> list[Glance]:
        cfg = self.cfg
        out: list[Glance] = []
        newest = float(self._t[-1])
        while self._next < self._seen:
            i = self._i(self._next)
            t = float(self._t[i])
            h = abs(float(self._y[0, i]))
            if self._candidate is not None:
                start, peak = self._candidate
                peak_t = float(self._t[self._i(peak)])
                if t <= float(self._t[self._i(start)]) + cfg.peak_window_s:
                    if h > abs(float(self._y[0, self._i(peak)])):
                        self._candidate = (start, self._next)
                    self._next += 1
                    continue
                if newest < peak_t + cfg.blink_window_s:
                    return out  # the blink test needs samples after the peak; wait for them
                if (self._imu_t.size and self._imu_t[-1] < peak_t + 0.1
                        and newest < peak_t + cfg.gyro_wait_s):
                    return out  # and the head test needs the gyro just past the peak
                glance = self._judge(peak)
                self._candidate = None
                self._quiet_until = peak_t + cfg.refractory_s
                if glance is not None:
                    out.append(glance)
            if t >= self._quiet_until and h >= self._levels(t):
                self._candidate = (self._next, self._next)
            self._next += 1
        return out

    def _judge(self, peak: int) -> Glance | None:
        cfg = self.cfg
        k = self._i(peak)
        t = float(self._t[k])
        h, ear = float(self._y[0, k]), float(self._y[2, k])
        # Read from the signal, not from earlier verdicts: two quick pulses sum, and the second
        # one's peak falls inside the refractory time.
        before = (self._t >= t - cfg.ripple_window_s) & (self._t < t - 0.05)
        if before.any() and cfg.ripple_ratio * float(np.max(-np.sign(h) * self._y[0, before])) > abs(h):
            return self._reject("echo of the last pulse")
        if abs(h) > cfg.max_uv:
            return self._reject("too big (contact or muscle)")
        near = (self._t >= t - cfg.blink_window_s) & (self._t <= t + cfg.blink_window_s)
        if float(np.max(np.abs(self._y[1, near]))) > cfg.blink_ratio * abs(h):
            return self._reject("blink")
        if np.sign(ear) != np.sign(h) or abs(ear) < max(cfg.min_ear_uv, cfg.min_ear_ratio * abs(h)):
            return self._reject("ears disagree")
        span = (self._t >= t - cfg.emg_window_s[0]) & (self._t <= t + cfg.emg_window_s[1])
        rms = np.sqrt(np.mean(self._y[3:, span] ** 2, axis=1))
        if np.any(rms > cfg.emg_ratio * self._emg_level):
            return self._reject("muscle")
        if self._imu_t.size >= 8:
            hist = (self._imu_t > t - 30.0) & (self._imu_t <= t + 0.1)
            win = (self._imu_t >= t - 0.4) & (self._imu_t <= t + 0.1)
            if win.any() and hist.sum() >= 8:
                g = self._imu_g[:, hist]
                dps = np.linalg.norm(g - np.median(g, axis=1, keepdims=True), axis=0)
                if float(np.max(dps[win[hist]])) > cfg.max_motion_dps:
                    return self._reject("head turning")
        self.count += 1
        return Glance(t=t, direction=1 if h > 0 else -1, amplitude_uv=abs(h), ear_uv=ear, threshold_uv=self._thr)

    def _reject(self, reason: str) -> None:
        self.rejections[reason] = self.rejections.get(reason, 0) + 1
        return None
