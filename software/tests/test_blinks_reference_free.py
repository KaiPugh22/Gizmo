"""Controlled tests for the reference-free blink detector, with known ground truth.

Run:  PYTHONPATH=. .venv/bin/python software/tests/test_blinks_reference_free.py
(pytest is not installed in this venv; the functions are pytest-compatible regardless.)

These check that the LOGIC does what it claims - that the reference cancels, that
one-sided pops and head rotation are rejected, that the answer does not depend on how
the stream is chunked. They are NOT a validation of recall on a real eyelid: the
signals are synthetic. That needs a hand-counted recording (see MUSE_TEST.md).

Model: every channel is (potential at its site) minus (potential at the reference, Fpz).
A blink raises the potential at the forehead sites by `a`, at the reference by `f`, and
at the ears by ~0. So AF = a - f and TP = -f. Two real presentations seen on one headset:
    forehead pattern  f = 0      ->  AF = +a,  TP = 0     (2026-09-24)
    ear pattern       f = a      ->  AF ~ 0,   TP = -a    (2026-10-21)
"""

from __future__ import annotations

import numpy as np

from crown.processing.blinks import (
    BlinkConfig, BlinkStream, detect_blinks_reference_free, head_rotation_dps,
)
from crown.types import Chunk

FS = 256.0
CH = ("TP9", "AF7", "AF8", "TP10")


def pulse(t: np.ndarray, t0: float, rise: float = 0.05, fall: float = 0.12) -> np.ndarray:
    """A blink-shaped pulse, unit peak: fast rise, slower fall."""
    x = np.clip(t - t0, 0, None)
    y = (1 - np.exp(-x / rise)) * np.exp(-x / fall)
    return y / y.max()


def long_pulse(t: np.ndarray, t0: float, hold: float = 0.6) -> np.ndarray:
    """A held closure: rise, plateau, fall."""
    up = 1 / (1 + np.exp(-(t - t0) / 0.03))
    down = 1 / (1 + np.exp(-(t - t0 - hold) / 0.05))
    return up - down


def session(duration: float = 40.0, seed: int = 0, noise: float = 6.0):
    rng = np.random.default_rng(seed)
    t = np.arange(0, duration, 1 / FS) + 1.7e9
    n = t.size
    # electrode noise + slow drift + DC offsets, as on real dry electrodes
    ch = {c: rng.normal(0, noise, n) + 80 * np.sin(2 * np.pi * 0.07 * (t - t[0]) + i) + 400 * (i - 1.5)
          for i, c in enumerate(CH)}
    return t, ch


def add_blinks(t, ch, times, a=100.0, f=0.0, shape=pulse):
    """Blink of forehead potential `a` with reference potential `f` (everything minus ref)."""
    for t0 in times:
        p = shape(t, t[0] + t0)
        for c in ("AF7", "AF8"):
            ch[c] += (a - f) * p
        for c in ("TP9", "TP10"):
            ch[c] += -f * p
    return ch


def detect(t, ch, motion=None, cfg=None):
    return detect_blinks_reference_free(
        ch["AF7"], ch["AF8"], ch["TP9"], ch["TP10"], t, FS, cfg, motion=motion)


def spaced(n, start=2.0, gap=2.5):
    return [start + gap * k for k in range(n)]


def test_forehead_pattern_detected():
    t, ch = session()
    add_blinks(t, ch, spaced(12), a=80.0, f=0.0)
    found = detect(t, ch)
    assert 11 <= len(found) <= 12, len(found)
    assert {b.pattern for b in found} == {"forehead"}


def test_ear_pattern_detected():
    # The case the old detector scored 0 on: forehead moves ~25 uV, ears -300 uV.
    t, ch = session()
    add_blinks(t, ch, spaced(12), a=325.0, f=300.0)
    found = detect(t, ch)
    assert 11 <= len(found) <= 12, len(found)
    assert {b.pattern for b in found} == {"ears"}


def test_pure_reference_disturbance_is_ignored():
    # All four channels move by the same amount: D = 0, so there is nothing to detect.
    t, ch = session()
    for t0 in spaced(12):
        p = pulse(t, t[0] + t0)
        for c in CH:
            ch[c] += -300.0 * p
    assert detect(t, ch) == []


def test_single_electrode_pops_are_ignored():
    for victim in ("AF8", "AF7", "TP10", "TP9"):
        t, ch = session(seed=3)
        for t0 in spaced(12):
            ch[victim] += 300.0 * pulse(t, t[0] + t0)
        assert detect(t, ch) == [], victim


def test_head_rotation_rejected_only_when_gyro_is_present():
    t, ch = session()
    times = spaced(10)
    add_blinks(t, ch, times, a=120.0)
    assert len(detect(t, ch)) >= 9  # without the gyro they pass, so the gate is what rejects below
    gt = np.arange(t[0], t[-1], 1 / 52.0)
    gyro = np.zeros((3, gt.size))
    for t0 in times:  # a 60 deg/s head turn around every event
        gyro[0] += 60.0 * np.exp(-0.5 * ((gt - (t[0] + t0)) / 0.3) ** 2)
    assert detect(t, ch, motion=(gt, head_rotation_dps(gyro))) == []


def test_still_head_is_not_rejected():
    t, ch = session()
    add_blinks(t, ch, spaced(10), a=120.0)
    gt = np.arange(t[0], t[-1], 1 / 52.0)
    gyro = np.random.default_rng(1).normal(0, 0.6, (3, gt.size))  # resting jitter
    assert len(detect(t, ch, motion=(gt, head_rotation_dps(gyro)))) >= 9


def test_wrong_polarity_ignored():
    t, ch = session()
    add_blinks(t, ch, spaced(12), a=-100.0)  # forehead goes NEGATIVE: not an eyelid
    assert detect(t, ch) == []


def test_quiet_noise_gives_no_false_positives():
    for seed in range(5):
        t, ch = session(duration=120.0, seed=seed, noise=8.0)
        assert detect(t, ch) == [], seed


def test_rapid_train_is_counted():
    t, ch = session(duration=20.0)
    times = [2.0 + 0.4 * k for k in range(25)]  # 2.5 blinks per second, as in the cued burst
    add_blinks(t, ch, times, a=325.0, f=300.0)
    found = detect(t, ch)
    assert len(found) >= 22, len(found)


def isolated_synthetic_event(kind: str, seed: int):
    """One event from the real synthetic source, nothing else, on a fake clock (deterministic)."""
    import dataclasses

    import crown.sources.synthetic as syn
    from crown.config import load_config

    clock = [1000.0]
    real_time = syn.time.time
    syn.time.time = lambda: clock[0]
    try:
        cfg = dataclasses.replace(load_config(None).source.synthetic, seed=seed)
        src = syn.SyntheticSource(cfg)
        src.open()
        src._next_blink = src._next_clench = src._next_long_blink = 1e12
        src._events.append((src._t0 + 5.0, kind))
        cols, stamps = [[] for _ in range(4)], []
        for _ in range(100):
            clock[0] += 0.1
            for c in src.read():
                if c.kind == "eeg":
                    stamps.append(c.timestamps)
                    for i in range(4):
                        cols[i].append(c.data[i])
        t = np.concatenate(stamps)
        x = [np.concatenate(c) for c in cols]  # source order: TP9, AF7, AF8, TP10
        return t, {"TP9": x[0], "AF7": x[1], "AF8": x[2], "TP10": x[3]}, src._t0
    finally:
        syn.time.time = real_time


def test_long_blink_counted_once():
    # A long blink is a slow pulse. The 0.3 Hz high-pass leaves a rebound ripple ~0.27 s later
    # at ~0.45x amplitude. Measured on this source with suppression OFF: a spurious second event
    # in 4 of 6 seeds. It must read as ONE blink, or one closure would count as a double blink.
    for seed in range(4):
        t, ch, t0 = isolated_synthetic_event("long_blink", seed)
        near = [b for b in detect(t, ch) if 4.0 <= b.t - t0 <= 7.0]
        assert len(near) == 1, (seed, [(round(b.t - t0, 2), round(b.amplitude_uv)) for b in near])


def test_isolated_normal_blink_counted_once():
    for seed in range(4):
        t, ch, t0 = isolated_synthetic_event("blink", seed)
        assert len([b for b in detect(t, ch) if 4.0 <= b.t - t0 <= 7.0]) == 1, seed


def stream_count(t, ch, chunk_s, gyro_t=None):
    bs = BlinkStream(CH, FS, BlinkConfig())
    step = int(chunk_s * FS)
    data = np.vstack([ch[c] for c in CH])
    total = 0
    for a in range(0, t.size, step):
        total += len(bs.push(data[:, a:a + step], t[a:a + step]))
    return total


def test_stream_matches_offline_and_ignores_chunking():
    for label, a, f in (("forehead", 80.0, 0.0), ("ears", 325.0, 300.0)):
        t, ch = session(duration=60.0, seed=7)
        add_blinks(t, ch, spaced(20, gap=2.7), a=a, f=f)
        offline = len(detect(t, ch))
        counts = [stream_count(t, ch, c) for c in (0.05, 0.1, 0.25, 0.5)]
        assert all(abs(c - offline) <= 2 for c in counts), (label, offline, counts)
        assert max(counts) - min(counts) <= 2, (label, counts)


def stream_blinks(t, ch, sizes):
    """(t, amplitude) of every blink, feeding chunks of the given sizes (in samples) in turn."""
    bs = BlinkStream(CH, FS, BlinkConfig())
    data = np.vstack([ch[c] for c in CH])
    out, a, k = [], 0, 0
    while a < t.size:
        s = int(sizes[k % len(sizes)])
        out += [(round(b.t, 4), round(b.amplitude_uv, 2)) for b in bs.push(data[:, a:a + s], t[a:a + s])]
        a, k = a + s, k + 1
    return out


def test_stream_result_is_identical_for_any_chunking():
    # Small events near the 40 uV floor are where it showed: one real eyes-closed recording
    # gave 23-29 events depending on chunk size, and 1-sample chunks lost a deliberate blink.
    t, ch = session(duration=45.0, seed=11)
    add_blinks(t, ch, spaced(12, gap=3.3), a=325.0, f=300.0)
    add_blinks(t, ch, spaced(12, start=3.4, gap=3.3), a=50.0, f=45.0)
    irregular = np.random.default_rng(5).integers(1, 52, 400)
    reference = stream_blinks(t, ch, [26])
    assert len(reference) >= 12, reference
    for sizes in ([1], [12], [256], irregular):
        assert stream_blinks(t, ch, sizes) == reference, list(sizes[:3])


def test_without_ear_channels_falls_back_to_frontal_only():
    bs = BlinkStream(("AF7", "AF8"), FS, BlinkConfig())
    assert bs.mode == "frontal-only"
    assert BlinkStream(CH, FS, BlinkConfig()).mode == "reference-free"


def _b(t, a=300.0):
    from crown.processing.blinks import Blink
    return Blink(t=t, kind="blink", amplitude_uv=a, duration_s=0.1, left_uv=a, right_uv=a,
                 correlation=1.0, symmetry=1.0, confidence=1.0)


def test_double_blink_timing_rules():
    from crown.processing.blinks import DoubleBlinkTracker
    tr = DoubleBlinkTracker()
    assert tr.push(_b(10.0)) is None
    assert tr.push(_b(10.5)) is not None       # 0.5 s apart: a double
    assert tr.push(_b(13.0)) is None           # pair consumed: a fresh single
    assert tr.push(_b(15.0)) is None           # 2.0 s apart: two singles, not a double
    assert tr.push(_b(15.5)) is not None       # 0.5 s after the last: a double
    assert tr.push(_b(18.0)) is None
    assert tr.push(_b(18.7)) is None           # 0.7 s apart: too slow to be one gesture
    tr2 = DoubleBlinkTracker()
    for t0 in (20.0, 20.4, 20.8):              # a triple is ONE double plus a single
        tr2.push(_b(t0))
    assert tr2.count == 1


def test_double_blink_needs_matched_strength():
    # 2026-10-23 false seal: small natural blink then a big one 0.41 s later
    from crown.processing.blinks import DoubleBlinkTracker
    tr = DoubleBlinkTracker()
    assert tr.push(_b(3.82, a=87.0)) is None
    assert tr.push(_b(4.23, a=321.0)) is None  # right timing, mismatched strength
    assert tr.push(_b(4.55, a=280.0)) is not None  # the big blink still pairs with a matched one
    assert tr.count == 1


def test_double_blink_detected_end_to_end():
    # two real-shaped blinks 0.45 s apart, through the detector and the tracker
    from crown.processing.blinks import DoubleBlinkTracker
    t, ch = session(seed=4)
    times = []
    for k in range(5):
        times += [3.0 + 6.0 * k, 3.45 + 6.0 * k]
    add_blinks(t, ch, times, a=325.0, f=300.0)
    tr = DoubleBlinkTracker()
    doubles = [p for p in (tr.push(b) for b in detect(t, ch)) if p is not None]
    assert len(doubles) == 5, len(doubles)


if __name__ == "__main__":
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  ok    {name}")
        except AssertionError as err:
            failed += 1
            print(f"  FAIL  {name}: {err}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    raise SystemExit(1 if failed else 0)
