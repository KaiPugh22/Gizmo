"""Glances (software/crown/processing/glance.py) and how the on-screen eye shows blinks and glances.

Synthetic glances follow what was measured on the Muse 2 on 2026-10-24: the headset high-passes
the signal (time constant ~0.1 s), so a glance is a ~110 uV AF8-AF7 pulse, rightward positive,
with AF7 carrying about twice AF8's share and the ear pair a third of it. Each safeguard has a
case only it can catch, and the real recordings carry budgets, so removing one shows up.

Run: PYTHONPATH=. python software/tests/test_glance.py
"""

from __future__ import annotations

import csv
import json
import os

import numpy as np
from scipy import signal

from crown.outputs.eye import BlinkDepth, GlanceMotion
from crown.processing.glance import GlanceDetector
from crown.types import Chunk

FS = 256.0
CH = ("TP9", "AF7", "AF8", "TP10")
G = ("gyro_x", "gyro_y", "gyro_z")
REC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "recordings")
# Peak per site for a rightward glance (uV), from the 2026-10-24 recordings.
RIGHTWARD = {"AF7": -78.0, "AF8": 40.0, "TP9": -40.0, "TP10": -4.0}


def session(seconds: float = 60.0, seed: int = 0, noise: float = 5.0):
    rng = np.random.default_rng(seed)
    t = np.arange(0, seconds, 1 / FS) + 1.8e9
    ch = {c: rng.normal(0, noise, t.size) + 40 * np.sin(2 * np.pi * 0.05 * (t - t[0]) + i) for i, c in enumerate(CH)}
    return t, ch


def pulse(t, t0):
    """An 80 ms ramp step through a 0.1 s first-order high-pass, scaled to peak 1."""
    ramp = np.clip((t - t0) / 0.08, 0.0, 1.0)
    b, a = signal.bilinear([1.0, 0.0], [1.0, 1 / 0.1], fs=FS)
    y = signal.lfilter(b, a, ramp)
    return y / np.max(np.abs(y))


def add_event(t, ch, t0, sites, sign=1):
    p = pulse(t, t[0] + t0)
    for c, v in sites.items():
        ch[c] += sign * v * p


def add_glance(t, ch, t0, direction):
    add_event(t, ch, t0, RIGHTWARD, direction)


def run(t, ch, size=25, gyro=None):
    det = GlanceDetector(CH, FS)
    data = np.vstack([ch[c] for c in CH])
    out, j = [], 0
    for a in range(0, t.size, size):
        b = min(t.size, a + size)
        if gyro is not None:
            k = int(np.searchsorted(gyro[0], t[b - 1], side="right"))
            if k > j:
                det.push_imu(Chunk(kind="imu", timestamps=gyro[0][j:k], data=gyro[1][:, j:k], channels=G, sample_rate=52.0))
                j = k
        out += det.push(data[:, a:b], t[a:b])
    return out, det


def only_rejected(sites, reason, seed=11):
    """One event at 20 s that must be rejected for `reason` (its filter echo may follow)."""
    t, ch = session(seed=seed)
    add_event(t, ch, 20.0, sites)
    found, det = run(t, ch)
    assert found == [] and det.rejections.get(reason) == 1, ([(g.amplitude_uv, g.ear_uv) for g in found], det.rejections)
    assert set(det.rejections) <= {reason, "echo of the last pulse"}, det.rejections


# -- what a glance is -----------------------------------------------------------------
def test_glances_are_found_in_their_direction():
    t, ch = session(seed=1)
    times = np.arange(6.0, 58.0, 2.6)
    dirs = [1 if k % 2 == 0 else -1 for k in range(len(times))]
    for t0, d in zip(times, dirs):
        add_glance(t, ch, t0, d)
    found, _ = run(t, ch)
    got = {round(g.t - t[0], 1): g.direction for g in found}
    right = sum(any(abs(k - t0) < 0.3 and v == d for k, v in got.items()) for t0, d in zip(times, dirs))
    assert right >= len(times) - 1 and len(found) <= len(times) + 1, (right, len(times), sorted(got.items()))


# -- each safeguard, with a case only it can catch ------------------------------------------
def test_a_blink_leaking_into_the_forehead_pair_is_not_a_glance():
    # ears move the same way enough to pass the ear test; only the blink test can stop it
    only_rejected({"AF7": 240.0, "AF8": 360.0, "TP9": -30.0, "TP10": -10.0}, "blink")


def test_ears_moving_the_other_way_is_not_a_glance():
    only_rejected({"AF7": -78.0, "AF8": 40.0, "TP9": 36.0, "TP10": 0.0}, "ears disagree")


def test_ears_barely_moving_is_not_a_glance():
    only_rejected({"AF7": -78.0, "AF8": 40.0, "TP9": -5.0, "TP10": 0.0}, "ears disagree")


def test_ears_too_small_for_the_pulse_is_not_a_glance():
    # 15 uV clears the 10 uV floor but is 5% of a 300 uV pulse (real glances: 13-60%)
    only_rejected({"AF7": -200.0, "AF8": 100.0, "TP9": -15.0, "TP10": 0.0}, "ears disagree")


def test_a_huge_pulse_is_contact_or_muscle_not_a_glance():
    only_rejected({"AF7": -400.0, "AF8": 200.0, "TP9": -180.0, "TP10": 0.0}, "too big (contact or muscle)")


def test_muscle_noise_at_the_pulse_is_not_a_glance():
    t, ch = session(seed=12)
    add_glance(t, ch, 20.0, 1)
    burst = (t - t[0] > 19.8) & (t - t[0] < 20.3)
    sos = signal.butter(4, (20.0, 40.0), btype="bandpass", fs=FS, output="sos")
    ch["AF7"] += signal.sosfilt(sos, np.random.default_rng(3).normal(0, 120, t.size)) * burst
    found, det = run(t, ch)
    assert found == [] and det.rejections.get("muscle") == 1, det.rejections


def test_a_turning_head_is_not_a_glance():
    t, ch = session(seed=3)
    add_glance(t, ch, 20.0, 1)
    gt = np.arange(t[0], t[-1], 1 / 52.0)
    still = np.random.default_rng(4).normal(0, 0.5, (3, gt.size))
    turning = still.copy()
    turning[2, (gt - t[0] > 20.0) & (gt - t[0] < 21.0)] += 60.0  # starting with the pulse
    assert len(run(t, ch, gyro=(gt, still))[0]) == 1
    found, det = run(t, ch, gyro=(gt, turning))
    assert found == [] and det.rejections.get("head turning") == 1, det.rejections


def test_two_pulses_close_together_are_one_glance():
    t, ch = session(seed=5)
    add_glance(t, ch, 20.0, 1)
    add_glance(t, ch, 20.2, 1)
    found, _ = run(t, ch)
    assert [g.direction for g in found] == [1], [(round(g.t - t[0], 2), g.direction) for g in found]


def test_the_filter_echo_of_a_glance_is_not_a_glance_back():
    t, ch = session(seed=13)
    add_event(t, ch, 20.0, {c: 2.5 * v for c, v in RIGHTWARD.items()})  # a big, fast glance
    found, det = run(t, ch)
    assert [g.direction for g in found] == [1], ([(round(g.t - t[0], 2), g.direction) for g in found], det.rejections)


def test_nothing_is_reported_while_warming_up():
    t, ch = session(seed=6)
    add_glance(t, ch, 2.0, 1)
    assert run(t, ch)[0] == []


def test_a_noisy_stretch_raises_the_threshold():
    t, ch = session(seed=7, noise=80.0)  # 6 x MAD of band-passed AF8-AF7 is then ~250 uV
    add_glance(t, ch, 40.0, 1)
    found, det = run(t, ch)
    assert found == [], ([(g.amplitude_uv, g.threshold_uv) for g in found], det.rejections)


# -- streaming ---------------------------------------------------------------------------
def test_glances_do_not_depend_on_chunk_size():
    t, ch = session(seed=8)
    for k, t0 in enumerate(np.arange(6.0, 58.0, 3.3)):
        add_glance(t, ch, t0, 1 if k % 3 else -1)
    reference = [(round(g.t, 4), g.direction) for g in run(t, ch, 25)[0]]
    assert len(reference) >= 10
    for size in (1, 12, 256, 2560, t.size):  # up to the whole session in one push
        assert [(round(g.t, 4), g.direction) for g in run(t, ch, size)[0]] == reference, size


def test_a_nan_sample_does_not_stop_detection():
    t, ch = session(seed=9)
    for k, t0 in enumerate(np.arange(6.0, 58.0, 3.3)):
        add_glance(t, ch, t0, 1)
    ch["AF7"][int(30 * FS)] = np.nan
    found, _ = run(t, ch)
    assert sum(g.t - t[0] > 31 for g in found) >= 7, len(found)


# -- real recordings: accuracy and budgets --------------------------------------------------
def recording(name):
    path = os.path.join(REC, name, "eeg.csv")
    if not os.path.exists(path):
        return None
    r = list(csv.reader(open(path)))
    e = np.array(r[1:], dtype=float)
    return e[:, 0], {c: e[:, r[0].index(c)] for c in CH}


def test_cued_glances_on_a_real_recording():
    rec = recording("20261024-180525-gaze2")
    if rec is None:
        print("    (skipped: recording not present)")
        return
    t, ch = rec
    found, _ = run(t, ch)
    holds = json.load(open(os.path.join(REC, "20261024-180525-gaze2", "cues.json")))["holds"]
    pos = {"left": -1, "centre": 0, "right": 1}
    right = wrong = 0
    for i in range(1, len(holds)):
        a, b = holds[i - 1]["position"], holds[i]["position"]
        if not (a in pos and b in pos and pos[a] != pos[b]):
            continue
        end = holds[i + 1]["start"] if i + 1 < len(holds) else t[-1]
        inside = [g for g in found if holds[i]["start"] <= g.t < end]
        if inside:
            biggest = max(inside, key=lambda g: g.amplitude_uv)
            right += biggest.direction == np.sign(pos[b] - pos[a])
            wrong += biggest.direction != np.sign(pos[b] - pos[a])
    assert right >= 24 and wrong <= 5, (right, wrong)  # measured 26 right, 4 wrong of 32


def test_false_glance_budgets_on_real_recordings():
    # Where no glance was asked for. Measured with all safeguards: clench 4 (was 18 without the
    # amplitude, muscle and ear-ratio tests), blink tests 28, the loose-contact 'worn' 1 (was 14).
    budgets = {("20261024-174612-clench",): 8,
               ("20261023-182721-blinkcued", "20261024-175419-eyetest", "20261023-183605-doubleblink",
                "20261023-184946-quietclosed", "20261023-184414-closedseal"): 35,
               ("20260924-202051-worn",): 4}
    for names, budget in budgets.items():
        recs = [recording(n) for n in names]
        if any(r is None for r in recs):
            print(f"    (skipped {names[0]}: recording not present)")
            continue
        n = sum(len(run(t, ch)[0]) for t, ch in recs)
        assert n <= budget, (names, n, budget)


# -- the eye ---------------------------------------------------------------------------------
def test_lid_closes_as_far_as_the_blink_is_big():
    depth = BlinkDepth()
    assert depth(0, 300) == 1.0  # learning: against a 200 uV prior
    assert abs(depth(1, 60) - (60 / 200) / 0.75) < 1e-9  # a small first event is not a full blink
    depth(5, 320)
    assert depth(10, 250) == 1.0  # within 25% of the wearer's full blinks: shut
    assert abs(depth(15, 45) - (45 / 300) / 0.75) < 1e-9  # an eye movement under closed lids: a flicker
    for k in range(100):  # 5 eyes-closed minutes of small events
        depth(20 + 3 * k, 50)
    assert depth(320, 300) == 1.0 and depth(321, 60) < 0.3  # did not lower the scale


def test_iris_flicks_out_and_comes_back():
    m = GlanceMotion()
    assert m.glance(0.0, -1) == "left"
    assert m.x(0.04) < 0 and m.x(0.5) == -0.8 and m.active(0.5)
    assert m.x(1.5) > -0.8 and m.x(2.2) == 0.0  # drifts back on its own
    assert m.glance(3.0, 1) == "back" and m.x(3.2) == 0.0  # the look back after a 3 s hold
    assert m.glance(10.0, 1) == "right"
    assert m.glance(13.6, -1) == "left"  # too long after: a new glance, not the look back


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
