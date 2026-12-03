"""Blink detection that requires both sides to agree, measured without the reference.

A blink moves both eyelids at once, so it appears on both sides together, with the
same sign and comparable size. Judging each channel on its own - which is what a
plain per-channel threshold does - turns a single flaky electrode into a stream of
phantom blinks: measured on a real recording, detected events had AF8 peaks of
111-849 uV while AF7 moved only 8-27 uV.

THE REFERENCE PROBLEM, AND WHY THERE ARE NOW TWO PATHS
Every Muse channel is measured against the same reference (Fpz, between the
eyebrows, which is also where blinks are strongest). The reference therefore
appears in all four channels, and a blink can show up in two very different shapes
depending on how that electrode is seated:

    2026-09-24   forehead (AF7/AF8) +70..90 uV, ears (TP9/TP10) ~0
    2026-10-21   forehead +25 uV,              ears -300 uV, identical on both

A detector that assumes the first pattern finds nothing in the second (it found 0
of ~25 blinks). The fix is to stop depending on the reference at all:

    (forehead) - (ear)  =  (AF7 - Fpz) - (TP9 - Fpz)  =  AF7 - TP9

Fpz cancels exactly, so that difference is the blink in BOTH patterns (~80 uV and
~325 uV above), and a pure reference disturbance, which moves all four channels
equally, gives zero. `detect_blinks_reference_free` works on it, one value per side
(AF7-TP9 and AF8-TP10). `detect_blinks` is kept as the fallback for a source with no
ear channels.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import signal

# Blink energy is low frequency. The analysis path band-passes 1-40 Hz, which
# sharpens the deflection and destroys its duration; detection gets its own,
# gentler band so shape and width survive.
# 0.3 Hz, not 0.5: a blink is a smooth low-frequency pulse, and a steeper high-pass
# eats it. Measured on a 180 uV synthetic blink, a 0.5-10 Hz band left only 30-73 uV.
DETECT_BAND = (0.3, 12.0)

# Streaming (BlinkStream, reference-free): signal is judged in fixed steps on a grid of
# ABSOLUTE time (multiples of COMMIT_STEP_S), and the noise is refreshed on absolute
# NOISE_SLOT_S boundaries, so what a step sees depends neither on how the signal was chunked
# nor on when the stream started (anchoring to the first sample moved 11-13 of 14 seals with
# a start a few ms later). Between steps the filter's edge can move a peak, by up to ~0.15 s
# for a broad pulse, so each step re-reads COMMIT_OVERLAP_S of judged signal and treats a
# peak within JUDGE_TOL_S of one already judged as the same peak (0.03 s let a peak be
# judged twice; 0.25 s would merge real pairs 64 samples apart).
COMMIT_STEP_S = 0.05
COMMIT_OVERLAP_S = 0.15
JUDGE_TOL_S = 0.15
NOISE_SLOT_S = 2.0
# A step waits for the gyro up to its own time (the head-motion test would otherwise read
# a window with no gyro in it as a still head), unless the gyro has fallen this far behind
# the EEG - a stall, after which the head test is off until the gyro catches up. Above the
# 1 s chunks of a fast replay. While it waits, blinks are reported that much later; the Muse
# recordings' gyro stamps were within 43 ms of the EEG's.
GYRO_WAIT_S = 1.5


@dataclass(slots=True)
class Blink:
    """One detected eyelid movement, with the evidence that identified it."""

    t: float
    kind: str  # "blink" | "long_blink"
    amplitude_uv: float  # mean of the two channels' peaks
    duration_s: float
    left_uv: float  # AF7, or AF7-TP9 in reference-free mode
    right_uv: float  # AF8, or AF8-TP10 in reference-free mode
    correlation: float  # left vs right over the deflection, -1..1
    symmetry: float  # min/max of the two amplitudes, 0..1
    confidence: float  # 0..1, how blink-like this is
    frontal_ratio: float = float("inf")  # forehead amplitude / ear amplitude (a gate only in the fallback path)
    motion_dps: float = 0.0  # head rotation around the blink, deg/s (0 when there is no gyro)
    pattern: str = ""  # reference-free only: where it shows up - "forehead", "ears" or "both"

    @property
    def summary(self) -> str:
        return (
            f"{self.kind:<10} {self.amplitude_uv:5.0f} uV  {self.duration_s * 1000:4.0f} ms  "
            f"L{self.left_uv:+5.0f} R{self.right_uv:+5.0f}  "
            f"corr {self.correlation:+.2f}  sym {self.symmetry:.2f}  "
            f"front {self.frontal_ratio:.1f}x  conf {self.confidence:.2f}"
            + (f"  [{self.pattern}]" if self.pattern else "")
        )


@dataclass
class BlinkConfig:
    """Thresholds. Amplitudes are a floor; the working threshold also scales
    with each channel's own robust noise level, so it survives a change of
    wearer or of contact quality."""

    # NOTE: this is a floor on the FILTERED amplitude, which is well below the raw
    # peak - the detection band-pass removes much of a blink's slow component. The
    # working threshold is normally the MAD multiple below; this only stops the
    # detector chasing noise on an exceptionally quiet channel.
    min_uv: float = 25.0
    # A blink is roughly 50-400 uV. Anything near the Muse's +/-1000 uV rail is the
    # amplifier saturating, and saturation is correlated across channels too, so it
    # passes every other test - measured at 923 and 1159 uV on a poor-contact recording.
    max_uv: float = 600.0
    mad_multiplier: float = 4.0
    min_correlation: float = 0.3  # AF7 vs AF8 across the deflection
    # FALLBACK PATH ONLY (no ear channels). The reference-free path does not use it.
    # Frontal amplitude divided by temporal. Was THE load-bearing test on a Muse: every
    # channel is referenced to Fpz, so a reference disturbance appears on AF7 and AF8
    # same-sign and near-perfectly correlated - it passes every other test here. What
    # it cannot fake is topography: a blink is generated at the eyes, so the frontal
    # channels must dominate. Measured on a real recording, 20 detections that passed
    # sign+correlation had a median frontal/temporal ratio of 1.06, i.e. all four
    # electrodes moving as one.
    min_frontal_ratio: float = 3.0
    min_symmetry: float = 0.25  # smaller peak / larger peak
    max_lag_s: float = 0.08  # the two peaks must be near-simultaneous
    min_interval_s: float = 0.25
    long_blink_s: float = 0.25
    max_duration_s: float = 1.2  # a 1.5 s "event" in the demo recording (synthetic source) was a slow wave

    # --- reference-free path (needs AF7, AF8, TP9 and TP10) ---
    reference_free: bool = True
    # Floor on forehead-minus-ear, higher than `min_uv`: that signal carries the ear
    # channels' noise too. Real blinks measured 46-95 uV (forehead pattern) and 230-370 uV
    # (ear pattern); events of 25-35 uV are indistinguishable from noise at this SNR.
    min_d_uv: float = 40.0
    # Eyes roll UP when the lids close (Bell's phenomenon), which drives the forehead
    # positive relative to the ears. Counting only positive-going events also stops the
    # opposite-going rebound lobe of a fast blink train being counted as a second blink.
    positive_only: bool = True
    # The left and right sides (AF7-TP9, AF8-TP10) must agree. An electrode pop shows
    # on one side only (measured symmetry 0.12-0.25); real blinks measured 0.78-0.99.
    min_side_symmetry: float = 0.5
    min_side_correlation: float = 0.85  # real blinks measured 0.93-1.00
    # Width cannot separate a pop from a fast blink: after the 12 Hz low-pass a one-sample
    # jump is ~40 ms wide, and real forehead blinks measured 39-47 ms (2026-09-24). So
    # this is effectively off; the left/right agreement tests are what reject pops.
    min_width_s: float = 0.0
    # Head rotation around the event, deg/s (median over +/-0.4 s). Resting is ~1-3;
    # a deliberate head turn is 30+. Measured: blinks with a still head 0.5-2, the
    # cued burst's first seconds 9-17, motion-driven false events 18-31. The margin
    # between "blink" and "motion" in that data is thin, so treat this as tunable.
    max_motion_dps: float = 25.0
    # Streaming only: an event is judged ONCE, when it is this old, not on every overlapping
    # scan. Reporting the first scan that accepts it made the answer depend on the chunk
    # size (synthetic demo recording: 16 events at 50 ms chunks, 8 at 500 ms) because a borderline
    # event only had to pass one of many scans. It also costs this much latency.
    settle_s: float = 0.5
    # A long blink (a held closure) is a slow pulse; the 0.3 Hz high-pass leaves a rebound
    # ripple ~0.3 s later at roughly half the amplitude, which read as a second blink
    # (synthetic: 18.3 s and 18.6 s for ONE long blink). A weaker event that follows a
    # stronger one this soon is dropped. Real rapid blinks are about as strong as the
    # one before (0.2-0.3 s apart, similar amplitude in the 2026-10-21 burst), so they stay.
    ripple_window_s: float = 0.6
    ripple_ratio: float = 0.6

    # --- double blink: the deliberate gesture (seals a reading) ---
    # A held closure cannot be used: on the Muse it is invisible except for the re-opening,
    # which looks like an ordinary blink (2026-10-23: 0 of 5 held closures read as "long").
    # Two blinks this close together are rare in natural blinking and easy to do on purpose.
    # The fastest cued sealing pair was 0.251 s. The detector keeps peaks min_interval_s (64
    # samples) apart, and jittered timestamps can make such a pair read 0.245 s - but the only
    # pair that fast in the data was uncued, and 0.2 s let one broad event judged twice count
    # as a double. Lower it only once a cued pair under 0.25 s is recorded.
    double_min_gap_s: float = 0.25
    # A deliberate double is one motor act: cued pairs on 2026-10-23 ("double blink", no "quickly")
    # were 0.25-0.43 s apart; the no-gesture pairs that sealed were 0.71-0.77 s. This lowers the
    # random pairing of small eyes-closed events (synthetic estimates: roughly halved) without
    # separating it by timing - such events also pair at 0.34-0.42 s. A slow double (0.6-0.9 s,
    # about a quarter of this wearer's self-paced gaps) no longer counts. 0.5-0.7 s behaved the same.
    double_max_gap_s: float = 0.6
    # Smaller blink / larger blink. A deliberate double is the same action twice: the cued
    # pairs on 2026-10-23 matched at 0.78-0.95. The one false seal that day was a small
    # natural blink (87 uV) followed by a big one (321 uV), ratio 0.27, while settling in.
    double_min_match: float = 0.5


def _mad(x: np.ndarray) -> float:
    return float(np.median(np.abs(x - np.median(x)))) * 1.4826


def _run_length(magnitude: np.ndarray, peak: int, floor: float, fs: float) -> tuple[float, int, int]:
    above = magnitude >= floor
    lo = hi = peak
    while lo > 0 and above[lo - 1]:
        lo -= 1
    while hi < magnitude.size - 1 and above[hi + 1]:
        hi += 1
    return (hi - lo + 1) / fs, lo, hi


def detect_blinks(
    left: np.ndarray,
    right: np.ndarray,
    timestamps: np.ndarray,
    sample_rate: float,
    cfg: BlinkConfig | None = None,
    prefiltered: bool = False,
    noise: tuple[float, float] | None = None,
    temporal: np.ndarray | None = None,
) -> list[Blink]:
    """Find blinks in a stretch of AF7 (`left`) and AF8 (`right`) in microvolts.

    `noise` supplies the robust per-channel baseline scale. Pass it when detecting
    on a short buffer: a few seconds containing a blink has its own MAD inflated by
    that blink, which raises the threshold above the very thing being looked for.

    `temporal` is the mean of TP9 and TP10. Pass it whenever it exists - without it
    a reference shift is indistinguishable from a blink.
    """
    cfg = cfg or BlinkConfig()
    n = left.size
    if n < int(0.5 * sample_rate):
        return []

    if prefiltered:
        f_left, f_right = left, right
    else:
        nyq = sample_rate / 2
        sos = signal.butter(
            2, [DETECT_BAND[0] / nyq, min(DETECT_BAND[1], nyq * 0.95) / nyq],
            btype="bandpass", output="sos",
        )
        f_left = signal.sosfiltfilt(sos, left)
        f_right = signal.sosfiltfilt(sos, right)
        if temporal is not None:
            temporal = signal.sosfiltfilt(sos, temporal)

    n_left, n_right = noise if noise else (_mad(f_left), _mad(f_right))
    thr_left = max(cfg.min_uv, cfg.mad_multiplier * n_left)
    thr_right = max(cfg.min_uv, cfg.mad_multiplier * n_right)
    distance = max(1, int(cfg.min_interval_s * sample_rate))
    lag = max(1, int(cfg.max_lag_s * sample_rate))

    # Candidates from the mean of both channels: a joint deflection survives the
    # average, a single-channel artefact is halved by it.
    joint = (f_left + f_right) / 2.0
    peaks, _ = signal.find_peaks(np.abs(joint), height=min(thr_left, thr_right), distance=distance)

    out: list[Blink] = []
    for idx in peaks:
        lo, hi = max(0, idx - lag), min(n, idx + lag + 1)
        i_left = lo + int(np.argmax(np.abs(f_left[lo:hi])))
        i_right = lo + int(np.argmax(np.abs(f_right[lo:hi])))
        p_left, p_right = float(f_left[i_left]), float(f_right[i_right])

        if abs(p_left) < thr_left or abs(p_right) < thr_right:
            continue  # only one channel moved: not a blink
        if np.sign(p_left) != np.sign(p_right):
            continue  # opposite signs: a horizontal eye movement
        if max(abs(p_left), abs(p_right)) > cfg.max_uv:
            continue  # railing, not an eyelid
        symmetry = min(abs(p_left), abs(p_right)) / max(abs(p_left), abs(p_right))
        if symmetry < cfg.min_symmetry:
            continue

        duration, d_lo, d_hi = _run_length(np.abs(joint), int(idx), abs(joint[idx]) * 0.5, sample_rate)
        if duration > cfg.max_duration_s:
            continue
        w_lo, w_hi = max(0, d_lo - 8), min(n, d_hi + 8)
        if w_hi - w_lo < 8:
            continue
        corr = float(np.corrcoef(f_left[w_lo:w_hi], f_right[w_lo:w_hi])[0, 1])
        if not np.isfinite(corr) or corr < cfg.min_correlation:
            continue

        # Topography: the frontal pair must dominate the temporal pair.
        frontal_ratio = float("inf")
        if temporal is not None:
            span = max(1, int(0.15 * sample_rate))
            t_lo, t_hi = max(0, idx - span), min(n, idx + span)
            t_peak = float(np.max(np.abs(temporal[t_lo:t_hi])))
            b_peak = float(np.max(np.abs(joint[t_lo:t_hi])))
            frontal_ratio = b_peak / max(t_peak, 1e-6)
            if frontal_ratio < cfg.min_frontal_ratio:
                continue  # all four channels moved together: the reference shifted

        amplitude = (abs(p_left) + abs(p_right)) / 2.0
        # Confidence blends the three independent pieces of evidence.
        margin = min(abs(p_left) / thr_left, abs(p_right) / thr_right)
        confidence = float(
            np.clip(
                0.4 * min(margin / 2.0, 1.0) + 0.3 * symmetry + 0.3 * max(corr, 0.0),
                0.0, 1.0,
            )
        )
        out.append(
            Blink(
                t=float(timestamps[idx]),
                kind="long_blink" if duration >= cfg.long_blink_s else "blink",
                amplitude_uv=amplitude,
                duration_s=duration,
                left_uv=p_left,
                right_uv=p_right,
                correlation=corr,
                symmetry=symmetry,
                confidence=confidence,
                frontal_ratio=frontal_ratio,
            )
        )
    return out


def _quiet_mad(x: np.ndarray, fs: float) -> float:
    """A noise floor that a blink train cannot inflate.

    The 25th percentile of the MAD of consecutive half-second slices: a few slices
    holding blinks do not move it, whereas the MAD of the whole buffer drifts up
    when blinks fill a quarter of it (a rapid train does).
    """
    span = max(8, int(0.5 * fs))
    if x.size < 2 * span:
        return _mad(x)
    return float(np.percentile([_mad(x[k * span:(k + 1) * span]) for k in range(x.size // span)], 25))


def reference_free_noise(
    af7: np.ndarray, af8: np.ndarray, tp9: np.ndarray, tp10: np.ndarray, sample_rate: float,
) -> tuple[float, float, float]:
    """Quiet-time noise of (D, left, right) for the reference-free montage, band-passed."""
    nyq = sample_rate / 2
    sos = signal.butter(
        2, [DETECT_BAND[0] / nyq, min(DETECT_BAND[1], nyq * 0.95) / nyq], btype="bandpass", output="sos")
    f7, f8, f9, f10 = (signal.sosfiltfilt(sos, x) for x in (af7, af8, tp9, tp10))
    left, right = f7 - f9, f8 - f10
    return (_quiet_mad((left + right) / 2.0, sample_rate),
            _quiet_mad(left, sample_rate), _quiet_mad(right, sample_rate))


def head_rotation_dps(gyro_xyz: np.ndarray) -> np.ndarray:
    """Head rotation speed in deg/s from a (3, n) gyro block, with its resting bias removed."""
    g = np.asarray(gyro_xyz, dtype=float)
    if g.ndim != 2 or g.shape[0] != 3 or g.shape[1] == 0:
        return np.zeros(0)
    return np.linalg.norm(g - np.median(g, axis=1, keepdims=True), axis=0)


def _motion_near(motion: tuple[np.ndarray, np.ndarray] | None, t: float, half_window: float = 0.4) -> float:
    if motion is None:
        return 0.0
    mt, mdps = motion
    if mt.size == 0:
        return 0.0
    lo, hi = np.searchsorted(mt, [t - half_window, t + half_window])
    return float(np.median(mdps[lo:hi])) if hi > lo else 0.0


def detect_blinks_reference_free(
    af7: np.ndarray,
    af8: np.ndarray,
    tp9: np.ndarray,
    tp10: np.ndarray,
    timestamps: np.ndarray,
    sample_rate: float,
    cfg: BlinkConfig | None = None,
    *,
    prefiltered: bool = False,
    noise: tuple[float, float, float] | None = None,
    motion: tuple[np.ndarray, np.ndarray] | None = None,
    diagnostics: dict[str, int] | None = None,
    window: tuple[float, float] | None = None,
    prior: tuple[float, float] | None = None,
    judged: list[float] | None = None,
) -> list[Blink]:
    """Find blinks in (forehead - ear), which does not depend on the reference electrode.

    Works on the two sides separately - L = AF7-TP9 and R = AF8-TP10 - and demands that
    they agree. `motion` is (timestamps, deg/s) from `head_rotation_dps`; events during
    head rotation are rejected. `diagnostics`, if given, is filled with how many
    candidates each test rejected, which is how to find out WHY a recording yields nothing.
    `judged`, if given, holds the times of peaks already judged (accepted or not): peaks
    within JUDGE_TOL_S of one are skipped, and every peak judged here is added to it.
    """
    cfg = cfg or BlinkConfig()
    n = af7.size
    diag = diagnostics if diagnostics is not None else {}

    def reject(reason: str) -> None:
        diag[reason] = diag.get(reason, 0) + 1

    if n < int(0.5 * sample_rate):
        return []
    chans = (af7, af8, tp9, tp10)
    if not prefiltered:
        nyq = sample_rate / 2
        sos = signal.butter(
            2, [DETECT_BAND[0] / nyq, min(DETECT_BAND[1], nyq * 0.95) / nyq],
            btype="bandpass", output="sos",
        )
        chans = tuple(signal.sosfiltfilt(sos, x) for x in chans)
    f7, f8, f9, f10 = chans
    d_left, d_right = f7 - f9, f8 - f10
    d = (d_left + d_right) / 2.0
    fore, ear = (f7 + f8) / 2.0, (f9 + f10) / 2.0

    # `noise` is (D, left, right). Callers on a short buffer pass a tracked value: the
    # quiet-slice estimate of a 4 s buffer swings enough to drag the threshold to its
    # floor, which let borderline events through on some scans and not others.
    noise_d, noise_l, noise_r = noise if noise is not None else (
        _quiet_mad(d, sample_rate), _quiet_mad(d_left, sample_rate), _quiet_mad(d_right, sample_rate))
    thr = max(cfg.min_d_uv, cfg.mad_multiplier * noise_d)
    thr_l = max(0.5 * cfg.min_d_uv, 3.0 * noise_l)
    thr_r = max(0.5 * cfg.min_d_uv, 3.0 * noise_r)
    distance = max(1, int(cfg.min_interval_s * sample_rate))
    lag = max(1, int(cfg.max_lag_s * sample_rate))
    score = d if cfg.positive_only else np.abs(d)
    peaks, _ = signal.find_peaks(score, height=thr, distance=distance)
    if window is not None:
        peaks = peaks[(timestamps[peaks] >= window[0]) & (timestamps[peaks] < window[1])]
    if judged is not None:
        seen = list(judged)
        peaks = np.array([i for i in peaks if not any(abs(timestamps[i] - s) < JUDGE_TOL_S for s in seen)],
                         dtype=int)
        judged.extend(float(timestamps[i]) for i in peaks)

    out: list[Blink] = []
    for idx in peaks:
        lo, hi = max(0, idx - lag), min(n, idx + lag + 1)
        pick = np.argmax if cfg.positive_only else (lambda v: int(np.argmax(np.abs(v))))
        p_left = float(d_left[lo + int(pick(d_left[lo:hi]))])
        p_right = float(d_right[lo + int(pick(d_right[lo:hi]))])

        if cfg.positive_only and (p_left <= 0 or p_right <= 0):
            reject("one side not positive"); continue
        if abs(p_left) < thr_l or abs(p_right) < thr_r:
            reject("one side too small"); continue
        if np.sign(p_left) != np.sign(p_right):
            reject("sides opposite"); continue
        if max(abs(p_left), abs(p_right)) > cfg.max_uv:
            reject("railing"); continue
        symmetry = min(abs(p_left), abs(p_right)) / max(abs(p_left), abs(p_right))
        if symmetry < cfg.min_side_symmetry:
            reject("sides unequal"); continue

        duration, d_lo, d_hi = _run_length(np.abs(d), int(idx), abs(d[idx]) * 0.5, sample_rate)
        if duration < cfg.min_width_s:
            reject("too fast (pop)"); continue
        if duration > cfg.max_duration_s:
            reject("too slow"); continue
        w_lo, w_hi = max(0, d_lo - 8), min(n, d_hi + 8)
        if w_hi - w_lo < 8:
            reject("too short"); continue
        corr = float(np.corrcoef(d_left[w_lo:w_hi], d_right[w_lo:w_hi])[0, 1])
        if not np.isfinite(corr) or corr < cfg.min_side_correlation:
            reject("sides disagree in shape"); continue

        t_event = float(timestamps[idx])
        amp_now = (abs(p_left) + abs(p_right)) / 2.0
        before = (out[-1].t, out[-1].amplitude_uv) if out else prior
        if (before is not None and 0.0 < t_event - before[0] < cfg.ripple_window_s
                and amp_now < cfg.ripple_ratio * before[1]):
            reject("ripple of the previous blink"); continue
        rotation = _motion_near(motion, t_event)
        if rotation > cfg.max_motion_dps:
            reject("head motion"); continue

        fa, ea = float(fore[idx]), float(ear[idx])
        pattern = "forehead" if abs(fa) >= 2 * abs(ea) else "ears" if abs(ea) >= 2 * abs(fa) else "both"
        amplitude = (abs(p_left) + abs(p_right)) / 2.0
        margin = min(abs(p_left) / thr_l, abs(p_right) / thr_r)
        confidence = float(np.clip(
            0.4 * min(margin / 2.0, 1.0) + 0.3 * symmetry + 0.3 * max(corr, 0.0), 0.0, 1.0))
        out.append(Blink(
            t=t_event,
            kind="long_blink" if duration >= cfg.long_blink_s else "blink",
            amplitude_uv=amplitude, duration_s=duration, left_uv=p_left, right_uv=p_right,
            correlation=corr, symmetry=symmetry, confidence=confidence,
            frontal_ratio=abs(fa) / max(abs(ea), 1e-6), motion_dps=rotation, pattern=pattern,
        ))
    return out


def frontal_rows(channels: tuple[str, ...]) -> tuple[int, int] | None:
    """Locate AF7 and AF8 in a channel list."""
    try:
        return channels.index("AF7"), channels.index("AF8")
    except ValueError:
        return None


class BlinkStream:
    """Streaming wrapper: feed it chunks, get each blink once.

    Keeps a rolling buffer so a blink straddling two chunks is still found, and
    suppresses re-reporting the same blink as the buffer slides over it.

    `mode` is "reference-free" when AF7, AF8, TP9 and TP10 are all present (the
    normal Muse case) and "frontal-only" otherwise. Feed the gyro through
    `push_imu` to have events during head rotation rejected; without it that test
    is simply off.

    In reference-free mode the result depends only on the signal and gyro, not on how they
    were chunked or when the stream started - provided the gyro keeps up with the EEG (feed
    an IMU chunk before the EEG chunk of the same read) and the first ~32 s have passed.
    See `_push_reference_free`.
    """

    def __init__(
        self,
        channels: tuple[str, ...],
        sample_rate: float,
        cfg: BlinkConfig | None = None,
        buffer_seconds: float = 4.0,
        report_window: float = 0.7,
    ) -> None:
        self.cfg = cfg or BlinkConfig()
        self.sample_rate = sample_rate
        rows = frontal_rows(channels)
        if rows is None:
            raise ValueError(
                f"blink detection needs AF7 and AF8; this source has {', '.join(channels)}"
            )
        self.left_row, self.right_row = rows
        self._rows = {c: channels.index(c) for c in ("AF7", "AF8", "TP9", "TP10") if c in channels}
        self.temporal_rows = [i for i, c in enumerate(channels) if c in ("TP9", "TP10")]
        self.mode = "reference-free" if (self.cfg.reference_free and len(self._rows) == 4) else "frontal-only"
        self._buffer_seconds = buffer_seconds
        self._capacity = int(buffer_seconds * sample_rate)
        # Only report blinks inside a fixed recent slice. The buffer re-filters as it
        # slides, so without this an old blink can become detectable much later and be
        # emitted out of order - measured up to 3.8s late. Bounded latency and correct
        # order matter more for a trigger than salvaging a borderline late detection.
        self._report_window = report_window
        self._buf = {name: np.zeros(0) for name in self._rows}
        self._ts = np.zeros(0)
        self._reported: list[float] = []
        # Gyro history for the head-rotation test (the 30 s before the step being judged).
        self._imu_t = np.zeros(0)
        self._imu_g = np.zeros((3, 0))
        # Recent per-chunk noise estimates (frontal-only path). A blink inflates the MAD
        # of the chunk it lands in, so the baseline is the low quantile, not the mean.
        self._noise_left: list[float] = []
        self._noise_right: list[float] = []
        # Reference-free mode judges from a longer history, trimmed by time to what the next
        # step can still need: its `buffer_seconds` detection slice and the 30 s noise window.
        # Noise is estimated over ~30 s, not from the 4 s detection slice: a fast blink train
        # fills every half-second slice of a short buffer, so its "quiet" level read 55-85 uV
        # against 6 uV over 60 s, which lifted the threshold past most of the blinks being
        # looked for.
        self._hist = {name: np.zeros(0) for name in self._rows}
        self._hist_ts = np.zeros(0)
        self._noise_value: tuple[float, float, float] | None = None
        self._noise_slot: int | None = None
        self._start = 0.0  # reference-free: first time worth judging (past the filter start-up)
        self._step: int | None = None  # reference-free: signal before _step * COMMIT_STEP_S is judged
        self._judged: list[float] = []  # reference-free: times of peaks already judged, last ~2 s
        self._last: tuple[float, float] | None = None  # (t, amplitude) of the last blink reported
        self.count = 0
        self.long_count = 0
        self.first_t = 0.0
        self.rejections: dict[str, int] = {}

    def push_imu(self, chunk) -> None:
        """Feed an IMU chunk (any chunk with gyro_x/y/z rows; others are ignored)."""
        rows = [i for i, c in enumerate(chunk.channels) if c.startswith("gyro")]
        if len(rows) != 3 or chunk.data.shape[1] == 0:
            return
        self._imu_t = np.concatenate([self._imu_t, chunk.timestamps])
        self._imu_g = np.concatenate([self._imu_g, chunk.data[rows]], axis=1)
        # Keep the 30 s motion window of the next step to be judged (by time, so a large
        # chunk cannot cut it short), and never more than the last 40 s (the EEG may stop).
        since = float(self._imu_t[-1]) - 40.0
        if self._step is not None:
            since = max(since, self._step * COMMIT_STEP_S - 31.0)
        keep = self._imu_t >= since
        self._imu_t, self._imu_g = self._imu_t[keep], self._imu_g[:, keep]

    def _motion(self, until: float | None = None) -> tuple[np.ndarray, np.ndarray] | None:
        """Head rotation from the gyro history; with `until`, from the 30 s up to that time only."""
        t, g = self._imu_t, self._imu_g
        if until is not None:
            sel = (t > until - 30.0) & (t <= until)
            t, g = t[sel], g[:, sel]
        if t.size < 8:
            return None
        return t, head_rotation_dps(g)

    def push(self, data: np.ndarray, timestamps: np.ndarray) -> list[Blink]:
        finite = np.isfinite(timestamps)
        if not finite.all():  # a corrupt stamp would break the time-sliced history
            data, timestamps = data[:, finite], timestamps[finite]
        if data.shape[1] == 0:
            return []
        if not self.first_t:
            self.first_t = float(timestamps[0])
        if self.mode == "reference-free":
            for name, row in self._rows.items():
                self._hist[name] = np.concatenate([self._hist[name], data[row]])
            self._hist_ts = np.concatenate([self._hist_ts, timestamps])
            found = self._push_reference_free()
            # The next step's noise window starts no earlier than this (30 s, plus the 2 s
            # slot and the step's own length).
            keep = self._hist_ts >= self._step * COMMIT_STEP_S - 32.5
            self._hist_ts = self._hist_ts[keep]
            for name in self._hist:
                self._hist[name] = self._hist[name][keep]
            return found
        for name, row in self._rows.items():
            self._buf[name] = np.concatenate([self._buf[name], data[row]])[-self._capacity:]
        self._ts = np.concatenate([self._ts, timestamps])[-self._capacity:]
        if self._ts.size < int(0.75 * self.sample_rate):
            return []

        self._update_noise()
        temporal = None
        if self.temporal_rows:
            temporal = np.mean([self._buf[c] for c in ("TP9", "TP10") if c in self._buf], axis=0)
        found = detect_blinks(
            self._buf["AF7"], self._buf["AF8"], self._ts, self.sample_rate, self.cfg,
            noise=self.noise, temporal=temporal,
        )
        # Ignore the newest 0.1s: a blink at the buffer edge is still half-formed, so
        # its duration would be under-measured.
        edge = float(self._ts[-1]) - 0.1
        floor = edge - self._report_window
        # Dedupe against every blink already reported, not a moving watermark: the
        # buffer re-filters as it slides, so a blink can first become detectable after
        # a later one has already been seen.
        fresh = []
        for b in found:
            if b.t > edge or b.t < floor:
                continue
            if any(abs(b.t - seen) < self.cfg.min_interval_s for seen in self._reported):
                continue
            fresh.append(b)
            self._reported.append(b.t)
        cutoff = float(self._ts[-1]) - 30.0
        self._reported = [s for s in self._reported if s >= cutoff]
        if fresh:
            fresh.sort(key=lambda b: b.t)
            self.count += len(fresh)
            self.long_count += sum(1 for b in fresh if b.kind == "long_blink")
        return fresh

    def _push_reference_free(self) -> list[Blink]:
        """Judge the signal in COMMIT_STEP_S steps on an absolute time grid, each step once.

        A step judges its stretch from exactly the `buffer_seconds` of signal ending `settle_s`
        after it, with the noise and gyro up to that same time, so the answer is fixed by the
        signal and the grid, not by when samples arrived. Before this it depended on the
        chunking: one eyes-closed recording gave 23-29 events across chunk sizes, a blink was
        lost at 1-sample chunks, and a blink's left/right correlation moved by up to 0.13,
        across the 0.85 gate.
        """
        ts = self._hist_ts
        if self._step is None:
            self._step = math.ceil((float(ts[0]) + 0.5) / COMMIT_STEP_S)  # past the filter's start-up edge
            self._start = self._step * COMMIT_STEP_S
        found: list[Blink] = []
        h = self._hist
        min_n = int(0.5 * self.sample_rate)
        while True:
            step_end = (self._step + 1) * COMMIT_STEP_S
            until = step_end + self.cfg.settle_s
            if until > float(ts[-1]):
                break
            if (self._imu_t.size and self._imu_t[-1] < until
                    and float(ts[-1]) - self._imu_t[-1] < GYRO_WAIT_S):
                break  # this step's gyro has not arrived yet
            hi = int(np.searchsorted(ts, until, side="right"))
            lo = int(np.searchsorted(ts, until - self._buffer_seconds, side="left"))
            if hi - lo < min_n:  # a gap in the signal: nothing to judge here
                nxt = self._step + 1
                if hi < ts.size:  # skip to just before the step whose slice reaches the next sample
                    nxt = max(nxt, math.floor((float(ts[hi]) - self.cfg.settle_s) / COMMIT_STEP_S) - 1)
                self._step = nxt
                continue
            step = detect_blinks_reference_free(
                h["AF7"][lo:hi], h["AF8"][lo:hi], h["TP9"][lo:hi], h["TP10"][lo:hi],
                ts[lo:hi], self.sample_rate, self.cfg,
                noise=self._tracked_noise(until, lo, hi), motion=self._motion(until),
                diagnostics=self.rejections, prior=self._last, judged=self._judged,
                window=(max(self._start, self._step * COMMIT_STEP_S - COMMIT_OVERLAP_S), step_end),
            )
            step.sort(key=lambda b: b.t)
            if step:
                self._last = (step[-1].t, step[-1].amplitude_uv)
            found += step
            self._step += 1
        self._judged = [s for s in self._judged if s >= self._step * COMMIT_STEP_S - 2.0]
        self.count += len(found)
        self.long_count += sum(1 for b in found if b.kind == "long_blink")
        return found

    def _tracked_noise(self, until: float, lo: int, hi: int) -> tuple[float, float, float]:
        """Quiet-time noise over 30 s, refreshed at each absolute NOISE_SLOT_S boundary.

        The estimate for slot k covers the 30 s before k * NOISE_SLOT_S. `lo:hi` is the
        detection slice, the fallback in the first seconds.
        """
        h, ts = self._hist, self._hist_ts
        slot = math.floor(until / NOISE_SLOT_S)
        if slot != self._noise_slot:
            end = slot * NOISE_SLOT_S
            a = int(np.searchsorted(ts, end - 30.0, side="left"))
            b = int(np.searchsorted(ts, end, side="right"))
            if b - a >= int(4 * self.sample_rate):
                self._noise_value = reference_free_noise(
                    h["AF7"][a:b], h["AF8"][a:b], h["TP9"][a:b], h["TP10"][a:b], self.sample_rate)
                self._noise_slot = slot
        if self._noise_value is None:
            return reference_free_noise(
                h["AF7"][lo:hi], h["AF8"][lo:hi], h["TP9"][lo:hi], h["TP10"][lo:hi], self.sample_rate)
        return self._noise_value

    @property
    def _window_diag(self) -> dict[str, int]:
        # Reference-free: one count per peak judged. Frontal-only: counts accumulate over the
        # buffer re-scans, so they are indicative ("what is stopping detection?").
        return self.rejections

    def _update_noise(self) -> None:
        """Track the quiet-time noise level, sampled in short slices (frontal-only path)."""
        span = int(0.5 * self.sample_rate)
        for name, store in (("AF7", self._noise_left), ("AF8", self._noise_right)):
            tail = self._buf[name][-span:]
            if tail.size >= 16:
                store.append(_mad(tail))
                del store[:-80]  # keep ~40s of history

    @property
    def noise(self) -> tuple[float, float] | None:
        if len(self._noise_left) < 4:
            return None
        return (
            float(np.percentile(self._noise_left, 25)),
            float(np.percentile(self._noise_right, 25)),
        )

    def rate_per_minute(self, now: float) -> float:
        span = max(now - self.first_t, 1e-6)
        return self.count / (span / 60.0)


class DoubleBlinkTracker:
    """Turns two blinks in quick succession into one deliberate gesture.

    Feed every blink in time order; returns (first, second) when they form a double: close
    together and of similar strength. The pair is consumed, so a triple blink is one double
    plus a fresh single, not two doubles.
    """

    def __init__(self, cfg: BlinkConfig | None = None) -> None:
        self.cfg = cfg or BlinkConfig()
        self._pending: Blink | None = None
        self.count = 0

    def push(self, blink: Blink) -> tuple[Blink, Blink] | None:
        prev, self._pending = self._pending, blink
        if prev is None:
            return None
        gap = blink.t - prev.t
        a, b = abs(prev.amplitude_uv), abs(blink.amplitude_uv)
        match = min(a, b) / max(a, b, 1e-9)
        if (self.cfg.double_min_gap_s <= gap <= self.cfg.double_max_gap_s
                and match >= self.cfg.double_min_match):
            self._pending = None
            self.count += 1
            return prev, blink
        return None


# A resting adult blinks roughly 10-20 times a minute. Rates far outside that are
# evidence about the detector, not about the wearer.
PLAUSIBLE_RATE = (8.0, 30.0)


def rate_verdict(rate: float, count: int) -> str:
    if count < 3:
        return "too few to judge"
    if rate < PLAUSIBLE_RATE[0]:
        return "lower than a typical resting rate (10-20/min) - some blinks may be missed"
    if rate > PLAUSIBLE_RATE[1]:
        return "higher than a typical resting rate (10-20/min) - likely false positives"
    return "consistent with a normal resting blink rate (10-20/min)"
