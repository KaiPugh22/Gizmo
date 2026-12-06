"""Window rejection for jaw-clench EMG (software/crown/processing/artefacts.py through the Pipeline).

Run: PYTHONPATH=. python software/tests/test_artefacts.py
"""

from __future__ import annotations

import numpy as np

from crown.config import Config
from crown.processing.pipeline import Pipeline
from crown.types import Chunk

FS = 256.0
CH = ("TP9", "AF7", "AF8", "TP10")


def windows(emg_on, emg_uv, seconds=70.0, seed=1):
    """(t_end, accepted, reason) of every analysis window; EMG (white noise) on TP9/TP10 where emg_on(t)."""
    rng = np.random.default_rng(seed)
    n = int(seconds * FS)
    t = np.arange(n) / FS
    eeg = rng.normal(0.0, 3.0, (4, n))
    on = emg_on(t)
    for row in (0, 3):
        eeg[row, on] += rng.normal(0.0, emg_uv, on.sum())
    pipe = Pipeline(CH, FS, Config())
    out, step = [], int(0.1 * FS)
    for a in range(0, n, step):
        chunk = Chunk(kind="eeg", timestamps=t[a:a + step] + 1000.0, data=eeg[:, a:a + step],
                      channels=CH, sample_rate=FS)
        out += [(w.t_end - 1000.0, w.accepted, w.reject_reason) for w in pipe.push([chunk]).windows]
    return out


def test_every_window_of_a_clench_is_excluded_and_says_clench():
    ws = windows(lambda t: (t >= 20.0) & (t < 22.0), 25.0)
    during = [w for w in ws if 20.5 <= w[0] <= 23.0]
    assert during and not any(w[1] for w in during), during
    assert all(w[2] == "clench in window" for w in during), {w[2] for w in during}
    assert all(w[1] for w in ws if 30.0 <= w[0] <= 40.0)  # and windows recover afterwards


def test_a_lasting_rise_is_a_new_level_not_a_clench_for_ever():
    # Before max_episode_s, a step in ear-channel muscle noise rejected every later window.
    ws = windows(lambda t: t >= 20.0, 10.0)
    late = [w for w in ws if w[0] >= 45.0]
    assert sum(w[1] for w in late) >= 0.9 * len(late), sum(w[1] for w in late)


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
