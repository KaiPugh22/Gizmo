"""BlinkStream on real Muse recordings: the same blinks however the signal arrives.

Real signals, because synthetic ones are too clean: no decision there is borderline, so
start time and gyro order changed nothing in them even when the code was wrong. Each test
skips if its recording is not present.

Run: PYTHONPATH=. python software/tests/test_stream_on_recordings.py
"""

from __future__ import annotations

import csv
import os

import numpy as np

from crown.processing.blinks import BlinkConfig, BlinkStream
from crown.types import Chunk

REC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "recordings")
CH = ("TP9", "AF7", "AF8", "TP10")
G = ("gyro_x", "gyro_y", "gyro_z")


class Skip(Exception):
    pass


def load(name):
    d = os.path.join(REC, name)
    if not (os.path.exists(f"{d}/eeg.csv") and os.path.exists(f"{d}/imu.csv")):
        raise Skip(f"{name} not present")

    def rows(p):
        r = list(csv.reader(open(p)))
        return r[0], np.array(r[1:], dtype=float)

    h, e = rows(f"{d}/eeg.csv")
    hi, di = rows(f"{d}/imu.csv")
    return (e[:, 0], np.vstack([e[:, h.index(k)] for k in CH]),
            di[:, 0], di[:, [hi.index(k) for k in G]].T)


def blinks(ts, data, it, gyro, size, gyro_last=False):
    """(t, amplitude, correlation) of every blink; each chunk's gyro before its EEG, or after."""
    bs = BlinkStream(CH, 256.0, BlinkConfig())
    out, j = [], 0
    for a in range(0, ts.size, size):
        b = min(ts.size, a + size)
        m = int(np.searchsorted(it, ts[b - 1], side="right"))
        imu = Chunk(kind="imu", timestamps=it[j:m], data=gyro[:, j:m], channels=G, sample_rate=52.0)
        j = max(j, m)
        if not gyro_last:
            bs.push_imu(imu)
        out += [(round(x.t, 4), round(x.amplitude_uv, 2), round(x.correlation, 4))
                for x in bs.push(data[:, a:b], ts[a:b])]
        if gyro_last:
            bs.push_imu(imu)
    return out


def test_start_time_does_not_change_later_blinks():
    # Anchoring the judging grid to the first sample moved 11-13 of 14 seals when the stream
    # started a few ms later; the grid and the noise refresh are now on absolute time.
    ts, data, it, gyro = load("20261023-184414-closedseal")
    late = ts[0] + 35.0  # after the 30 s noise window has filled
    reference = [x for x in blinks(ts, data, it, gyro, 12) if x[0] > late]
    assert len(reference) >= 15, reference
    for k in (5, 13, 22):
        shifted = [x for x in blinks(ts[k:], data[:, k:], it, gyro, 12) if x[0] > late]
        assert shifted == reference, k


def test_gyro_handed_over_after_the_eeg_changes_nothing():
    # Sources return the gyro after the EEG of the same read. Judging before it arrived read
    # the head as still and let head movements through as blinks (1 s replay chunks).
    ts, data, it, gyro = load("20261021-140251-blinks")
    reference = blinks(ts, data, it, gyro, 25)
    assert len(reference) >= 20, reference
    assert blinks(ts, data, it, gyro, 256, gyro_last=True) == reference


if __name__ == "__main__":
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  ok    {name}")
        except Skip as why:
            print(f"  skip  {name}: {why}")
        except AssertionError as err:
            failed += 1
            print(f"  FAIL  {name}: {err}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    raise SystemExit(1 if failed else 0)
