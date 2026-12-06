#!/usr/bin/env python3
"""Run the board's DSP and the laptop's over the same recording, and diff them.

lib/crown_dsp is a port of software/crown/processing and software/crown/state. A port that is only nearly right
would still produce plausible band powers, a plausible card and a wrong reading, and
nothing on the crown can be tested yet - so the port is checked against the thing it was
ported from, over real recordings.

What is compared, per analysis window: each band's absolute and relative power, the
contact score per channel, whether the window was accepted, and why it was not. Then, over
the whole run: the baseline's medians and MADs, the reading's features, and the suit scores
the card is chosen from - the chain from a spectrum to a card, not just the spectrum. Then
every blink the reference-free detector found, and every double blink, which is the gesture
that seals a reading.

Both sides are fed timestamps derived from the sample index, because the Muse's own BLE
timestamps jitter and the window boundaries would not line up. On the crown the index IS
the clock: the ADS1299 runs at exactly 250 SPS off its own crystal.

    PYTHONPATH=../.. ../../.venv/bin/python software/utilities/check_dsp.py            # every recording
    PYTHONPATH=../.. ../../.venv/bin/python software/utilities/check_dsp.py 20261023-184946-quietclosed

The recordings are all from a Muse at 256 Hz, which exercises one of the two generated
coefficient sets. --rate 250 replays the same samples as if they had come off the
ADS1299, which is the set the board actually runs: a different Butterworth, a different
notch, and a 128-point Welch segment instead of 256, so the band edges land on different
bins. Both sides are told the same rate, so it is still a real comparison.

    PYTHONPATH=../.. ../../.venv/bin/python software/utilities/check_dsp.py --rate 250
"""

from __future__ import annotations

import csv
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIRMWARE = HERE.parent

# The suits, in software/crown/cards/deck.json's order. Imported rather than retyped: a
# suit's number is shared with dsp::Suit and with the card art.
from gen_deck import suit_order  # noqa: E402
REPO = FIRMWARE.parent.parent.parent
HOST = FIRMWARE / "test" / "host"
RECORDINGS = REPO / "data" / "recordings"

# Tolerances. The board computes in float32 where the laptop uses float64, and the
# spectrum is the long pole: a 2 s window is a sum of a few hundred thousand products.
TOL_RELATIVE = 2e-3   # on a band power, as a fraction
TOL_ABSOLUTE = 1e-4   # ...with this floor, for bands whose power is almost nothing
TOL_SCORE = 2e-3      # on a quality score
TOL_LOG10 = 5e-4      # on a baseline median or MAD of log10 power
TOL_DB = 5e-3         # on a dB feature, a suit score or a margin
# Blinks are compared differently from band powers, because the quantum here is a whole
# sample, not a rounding error.
#
# A peak sits at the largest sample of a smooth pulse, and the two or three samples around
# its top differ by very little. float32 against float64, plus the board's int16 history,
# is enough to make the other one the largest on a handful of events - so a peak index can
# differ by one, which is 3.9 ms at 256 Hz. One sample out then shifts the +/-0.08 s window
# the side amplitudes are the maximum over, and a few percent of a side amplitude can come
# with it.
#
# So what is asserted is what has to hold: the same blinks, to within a sample and a half;
# the same long/short call on each; and identical double-blink pairs, which is the gesture
# that seals a reading and depends on gaps of 250-600 ms, not on microvolts. The numeric
# spread is measured and reported rather than gated tightly.
TOL_BLINK_SAMPLES = 1.5     # matching one side's blink to the other's
TOL_BLINK_FRACTION = 0.05   # on an amplitude, with the floor below
TOL_BLINK_UV = 2.0          # two counts of the int16 history's 1 uV
TOL_BLINK_DERIVED = 0.05    # on correlation, symmetry and confidence
TOL_BLINK_DPS = 0.3         # the gyro is stored at 0.1 deg/s per count, against a 25 gate


def load_eeg(path: Path):
    import numpy as np

    rows = []
    with path.open() as fh:
        reader = csv.reader(fh)
        header = next(reader)
        for row in reader:
            if len(row) == len(header):
                rows.append([float(v) for v in row[1:]])
    channels = tuple(header[1:])
    return channels, np.asarray(rows, dtype=float).T  # (channels, samples)


def run_python(channels, data, sample_rate: float):
    """crown's own pipeline, fed the way the board's is: one hop at a time."""
    import numpy as np

    from crown.config import load_config
    from crown.processing.pipeline import Pipeline
    from crown.types import Chunk

    cfg = load_config(REPO / "config.yaml")
    pipeline = Pipeline(channels, sample_rate, cfg)
    n = data.shape[1]
    ts = np.arange(n, dtype=float) / sample_rate

    out = []

    def drain(result):
        for w in result.windows:
            out.append(w)

    # Prime with exactly one window plus its pad, then advance a hop at a time, so both
    # sides compute a window at the same sample indices.
    prime = pipeline.window_n + pipeline.pad_n
    at = min(prime, n)
    drain(pipeline.push([Chunk("eeg", ts[:at], data[:, :at], channels, sample_rate)]))
    while at < n:
        end = min(at + pipeline.hop_n, n)
        drain(pipeline.push([Chunk("eeg", ts[at:end], data[:, at:end], channels, sample_rate)]))
        at = end
    return out


def load_gyro(path: Path, t0: float):
    """(times relative to the first EEG sample, (3, n) gyro). Empty when there is no IMU."""
    import numpy as np

    if not path.exists():
        return np.zeros(0), np.zeros((3, 0))
    times, rows = [], []
    with path.open() as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or "gyro_x" not in reader.fieldnames:
            return np.zeros(0), np.zeros((3, 0))
        for row in reader:
            times.append(float(row["t"]) - t0)
            rows.append([float(row["gyro_x"]), float(row["gyro_y"]), float(row["gyro_z"])])
    return np.asarray(times), np.asarray(rows).T


def first_timestamp(path: Path) -> float:
    with path.open() as fh:
        fh.readline()
        line = fh.readline()
    return float(line.split(",")[0]) if line else 0.0


def run_python_blinks(channels, data, sample_rate: float, gyro_t, gyro):
    """crown's own BlinkStream and DoubleBlinkTracker over the same samples.

    Pushed in chunks of 64 with the gyro for each chunk first, which is how the laptop is
    fed. The chunk size is not supposed to matter - the reference-free path judges the
    signal on an absolute time grid for exactly that reason - and the one place it could,
    the gyro-stall branch, needs the gyro to fall 1.5 s behind the EEG. In these recordings
    it stays within 43 ms.
    """
    import numpy as np

    from crown.config import load_config
    from crown.processing.blinks import BlinkConfig, BlinkStream, DoubleBlinkTracker
    from crown.types import Chunk

    cfg = load_config(REPO / "config.yaml")
    try:
        stream = BlinkStream(
            channels, sample_rate, BlinkConfig(long_blink_s=cfg.artefacts.blink.long_blink_s)
        )
    except ValueError:
        return None, None
    tracker = DoubleBlinkTracker()
    if stream.mode != "reference-free":
        return None, None

    n = data.shape[1]
    ts = np.arange(n, dtype=float) / sample_rate
    gyro_channels = ("gyro_x", "gyro_y", "gyro_z")
    found, pairs = [], []
    at, gyro_at = 0, 0
    while at < n:
        end = min(at + 64, n)
        if gyro_t.size:
            take = gyro_at
            while take < gyro_t.size and gyro_t[take] <= ts[end - 1]:
                take += 1
            if take > gyro_at:
                stream.push_imu(
                    Chunk("imu", gyro_t[gyro_at:take], gyro[:, gyro_at:take], gyro_channels, 52.0)
                )
                gyro_at = take
        for blink in stream.push(data[:, at:end], ts[at:end]):
            found.append(blink)
            pair = tracker.push(blink)
            if pair is not None:
                pairs.append(pair)
        at = end
    return found, pairs


def run_host(csv_path: Path, sample_rate: float, saturation: float):
    """(per-window rows, the @ lines holding the baseline, features and scores)."""
    exe = HOST / "dsp_check"
    if not exe.exists():
        subprocess.run(["make"], cwd=HOST, check=True, capture_output=True)
    # Not check=True: dsp_check exits 1 when a recording is too short or too dirty for a
    # baseline and a reading, which is a real answer and not a failure of the port. It has
    # already printed every window by then, so the per-window comparison still stands.
    proc = subprocess.run(
        [str(exe), "--csv", str(csv_path), "--rate", str(sample_rate),
         "--saturation", str(saturation), "--session",
         "--imu", str(csv_path.parent / "imu.csv")],
        check=False, capture_output=True, text=True,
    )
    if proc.returncode not in (0, 1):
        raise RuntimeError(f"dsp_check exited {proc.returncode}: {proc.stderr.strip()}")
    lines = proc.stdout.splitlines()
    rows = [line for line in lines if not line.startswith("@")]
    tagged: dict[str, list[list[str]]] = {}
    for line in lines:
        if line.startswith("@"):
            parts = line[1:].split()
            tagged.setdefault(parts[0], []).append(parts[1:])
    return list(csv.DictReader(rows)), tagged


def run_python_session(windows, channels, sample_rate: float):
    """crown's own baseline and features over the same windows, split the same way.

    dsp_check adds a window to the baseline and THEN checks whether the baseline has run
    long enough, so the window that ends it is part of it. That one off-by-one would shift
    every median, so it is mirrored here rather than approximated.
    """
    from crown.cards.mapping import suit_scores
    from crown.config import load_config
    from crown.state.baseline import BaselineCollector
    from crown.state.features import summarise
    from crown.types import MotionSummary

    cfg = load_config(REPO / "config.yaml")
    collector = BaselineCollector(min_windows=cfg.baseline.min_accepted_windows)
    # A short or dirty recording gives no session at all. That is an answer, not an error:
    # the two sides have to agree about it, which is checked by the caller.
    stats = None
    first = None
    done = False
    reading = []
    for w in windows:
        if first is None:
            first = w.t_end
        if not done:
            collector.add(w)
            if w.t_end - first >= cfg.baseline.seconds:
                done = True
                try:
                    stats = collector.finalize()
                except RuntimeError:
                    return None, None, None
        else:
            reading.append(w)
    if stats is None or not reading:
        return None, None, None
    features = summarise(reading, stats, cfg.cards, MotionSummary(movement_g=0.0),
                         baseline_hr=None, baseline_movement_g=0.0)
    return stats, features, suit_scores(features, cfg.cards)


def close(a: float, b: float, tol: float, floor: float) -> bool:
    return abs(a - b) <= max(floor, tol * max(abs(a), abs(b)))


def reason_category(text: str) -> str:
    """The rejection without its number.

    "peak-to-peak 361 uV" and "peak-to-peak 362 uV" are the same finding: float32 and
    float64 disagree in the last microvolt of a 2 s window's extremes, and the string is
    rounded to whole microvolts. The category is what has to match.
    """
    return "".join(c for c in text if not c.isdigit()).strip()


def check(run: Path, rate_override: float | None = None) -> tuple[bool, str]:
    eeg = run / "eeg.csv"
    if not eeg.exists():
        return True, f"{run.name}: no eeg.csv, skipped"

    import json

    meta = json.loads((run / "session.json").read_text()) if (run / "session.json").exists() else {}
    sample_rate = rate_override or float(meta.get("sample_rate", 256.0))
    saturation = 1000.0  # the Muse's ADC rail, which is what these recordings clip at

    channels, data = load_eeg(eeg)
    if data.size == 0:
        return True, f"{run.name}: empty, skipped"

    host, tagged = run_host(eeg, sample_rate, saturation)
    python = run_python(channels, data, sample_rate)
    pairs = min(len(host), len(python))
    if pairs == 0:
        return False, f"{run.name}: no windows to compare ({len(host)} host, {len(python)} python)"

    worst = {"band": 0.0, "score": 0.0}
    bad: list[str] = []
    accept_mismatch = 0
    reason_mismatch = 0

    for i in range(pairs):
        h, p = host[i], python[i]
        for band in p.absolute:
            for kind, values in (("abs", p.absolute), ("rel", p.relative)):
                want = float(sum(values[band]) / len(values[band]))
                got = float(h[f"{kind}_{band}"])
                if not close(got, want, TOL_RELATIVE, TOL_ABSOLUTE):
                    bad.append(f"  window {i} {kind}_{band}: board {got:.6g} laptop {want:.6g}")
                denom = max(abs(want), abs(got), 1e-9)
                worst["band"] = max(worst["band"], abs(got - want) / denom)
            for c, name in enumerate(channels):
                want = float(p.absolute[band][c])
                got = float(h[f"abs_{band}_{name}"])
                if not close(got, want, TOL_RELATIVE, TOL_ABSOLUTE):
                    bad.append(f"  window {i} abs_{band}_{name}: board {got:.6g} laptop {want:.6g}")
        for c, q in enumerate(p.quality):
            got = float(h[f"q_{channels[c]}"])
            if not close(got, q.score, TOL_SCORE, 1e-3):
                bad.append(f"  window {i} q_{channels[c]}: board {got:.4f} laptop {q.score:.4f}")
            worst["score"] = max(worst["score"], abs(got - q.score))
        if (h["accepted"] == "1") != bool(p.accepted):
            accept_mismatch += 1
            if len(bad) < 40:
                bad.append(
                    f"  window {i} accepted: board {h['accepted']} laptop {int(p.accepted)}"
                    f" (laptop reason {p.reject_reason!r}, board {h['reject_reason']!r})"
                )
        elif reason_category(h["reject_reason"] or "") != reason_category(p.reject_reason or ""):
            reason_mismatch += 1
            if len(bad) < 40:
                bad.append(
                    f"  window {i} reason: board {h['reject_reason']!r} "
                    f"laptop {p.reject_reason!r}"
                )

    # -- the chain from the baseline to the card ---------------------------------------
    session_note = ""
    stats, features, scores = run_python_session(python, channels, sample_rate)
    if stats is None and "blmed" not in tagged:
        session_note = ", no session on either side (too short or too dirty for one)"
    elif stats is None:
        bad.append("  the board built a baseline where the laptop could not")
    elif "blmed" not in tagged:
        bad.append("  the board produced no baseline where the laptop did")
    else:
        worst_log10 = 0.0
        worst_db = 0.0
        for band, name, *values in tagged["blmed"]:
            c = channels.index(name)
            for got, want, label in zip(
                (float(v) for v in values),
                (stats.median_log10[band][c], stats.mad_log10[band][c],
                 stats.median_relative[band][c]),
                ("median_log10", "mad_log10", "median_relative"),
            ):
                if not close(got, want, TOL_LOG10, TOL_LOG10):
                    bad.append(f"  baseline {label} {band}/{name}: board {got:.9g} "
                               f"laptop {want:.9g}")
                worst_log10 = max(worst_log10, abs(got - want))

        stability, n_windows, n_rejected, dominant = tagged["features"][0]
        if not close(float(stability), features.stability, 1e-3, 1e-4):
            bad.append(f"  stability: board {float(stability):.6g} laptop {features.stability:.6g}")
        if int(n_windows) != features.n_windows or int(n_rejected) != features.n_rejected:
            bad.append(f"  window counts: board {n_windows}/{n_rejected} "
                       f"laptop {features.n_windows}/{features.n_rejected}")
        if dominant != features.dominant_band:
            bad.append(f"  dominant band: board {dominant} laptop {features.dominant_band}")

        for band, *values in tagged["feat"]:
            for got, want, label in zip(
                (float(v) for v in values),
                (features.change_db[band], features.relative_change_db[band],
                 features.z[band], features.relative[band], features.spread_db[band]),
                ("change_db", "relative_change_db", "z", "relative", "spread_db"),
            ):
                if not close(got, want, TOL_DB, TOL_DB):
                    bad.append(f"  {label} {band}: board {got:.9g} laptop {want:.9g}")
                worst_db = max(worst_db, abs(got - want))
        for band, name, value in tagged["perch"]:
            want = features.per_channel_db[band][channels.index(name)]
            if not close(float(value), want, TOL_DB, TOL_DB):
                bad.append(f"  per_channel_db {band}/{name}: board {value} laptop {want:.9g}")

        if "scores" in tagged:
            got = [float(v) for v in tagged["scores"][0]]
            for i, suit in enumerate(suit_order()):
                if not close(got[i], scores[suit], TOL_DB, TOL_DB):
                    bad.append(f"  suit score {suit}: board {got[i]:.9g} laptop {scores[suit]:.9g}")
                worst_db = max(worst_db, abs(got[i] - scores[suit]))
            margin = sorted(scores.values(), reverse=True)
            if not close(got[4], margin[0] - margin[1], TOL_DB, TOL_DB):
                bad.append(f"  margin: board {got[4]:.9g} laptop {margin[0] - margin[1]:.9g}")
        session_note = (
            f", baseline {stats.n_windows} windows (worst median error {worst_log10:.2e}), "
            f"features worst {worst_db:.2e} dB"
        )

    # -- the blinks, and the gesture that seals a reading -------------------------------
    gyro_t, gyro = load_gyro(run / "imu.csv", first_timestamp(eeg))
    py_blinks, py_pairs = run_python_blinks(channels, data, sample_rate, gyro_t, gyro)
    blink_note = ""
    if py_blinks is None:
        blink_note = ", no blink path (montage has no ear channels)"
    else:
        board = [[float(v) for v in parts] for parts in tagged.get("blink", [])]
        board.sort(key=lambda b: b[0])
        laptop = sorted(py_blinks, key=lambda b: b.t)
        used = [False] * len(laptop)
        match_window = TOL_BLINK_SAMPLES / sample_rate
        worst_samples = 0.0
        worst_uv = 0.0
        worst_derived = 0.0
        worst_dps = 0.0
        matched = 0
        for b in board:
            best = None
            for i, l in enumerate(laptop):
                if used[i] or abs(l.t - b[0]) > match_window:
                    continue
                if best is None or abs(l.t - b[0]) < abs(laptop[best].t - b[0]):
                    best = i
            if best is None:
                bad.append(f"  blink at {b[0]:.4f} s on the board only ({b[2]:.0f} uV)")
                continue
            used[best] = True
            matched += 1
            l = laptop[best]
            worst_samples = max(worst_samples, abs(l.t - b[0]) * sample_rate)
            for got, want, label in (
                (b[2], l.amplitude_uv, "amplitude"),
                (b[4], l.left_uv, "left"),
                (b[5], l.right_uv, "right"),
            ):
                tol = max(TOL_BLINK_UV, TOL_BLINK_FRACTION * abs(want))
                if abs(got - want) > tol:
                    bad.append(f"  blink at {b[0]:.4f} s {label}: board {got:.5g} laptop {want:.5g}")
                worst_uv = max(worst_uv, abs(got - want))
            for got, want, label, tol in (
                (b[3], l.duration_s, "duration", TOL_BLINK_SAMPLES / sample_rate),
                (b[6], l.correlation, "correlation", TOL_BLINK_DERIVED),
                (b[7], l.symmetry, "symmetry", TOL_BLINK_DERIVED),
                (b[8], l.confidence, "confidence", TOL_BLINK_DERIVED),
                (b[9], l.motion_dps, "motion", TOL_BLINK_DPS),
            ):
                if abs(got - want) > tol:
                    bad.append(f"  blink at {b[0]:.4f} s {label}: board {got:.5g} laptop {want:.5g}")
                if label == "motion":
                    worst_dps = max(worst_dps, abs(got - want))
                elif label != "duration":
                    worst_derived = max(worst_derived, abs(got - want))
            if bool(b[1]) != (l.kind == "long_blink"):
                bad.append(f"  blink at {b[0]:.4f} s kind: board long={bool(b[1])} laptop {l.kind}")
        for i, l in enumerate(laptop):
            if not used[i]:
                bad.append(f"  blink at {l.t:.4f} s on the laptop only ({l.amplitude_uv:.0f} uV)")

        board_pairs = sorted((float(a), float(b)) for a, b in tagged.get("double", []))
        want_pairs = sorted((p[0].t, p[1].t) for p in (py_pairs or []))
        if len(board_pairs) != len(want_pairs):
            bad.append(f"  doubles: board {len(board_pairs)} laptop {len(want_pairs)}")
        else:
            for (a1, b1), (a2, b2) in zip(board_pairs, want_pairs):
                if abs(a1 - a2) > match_window or abs(b1 - b2) > match_window:
                    bad.append(f"  double {a1:.4f}/{b1:.4f} vs laptop {a2:.4f}/{b2:.4f}")
        blink_note = (
            f", {matched}/{len(laptop)} blinks matched (worst {worst_samples:.2f} samples, "
            f"{worst_uv:.2f} uV, {worst_derived:.3f} on corr/sym/conf, "
            f"{worst_dps:.2f} deg/s), "
            f"{len(board_pairs)}/{len(want_pairs)} doubles"
        )

    summary = (
        f"{run.name} at {sample_rate:g} Hz: {pairs} windows "
        f"({len(host)} board, {len(python)} laptop), "
        f"worst band power error {worst['band'] * 100:.4f}%, "
        f"worst quality score error {worst['score']:.5f}, "
        f"{accept_mismatch} acceptance mismatches, {reason_mismatch} reason mismatches"
        + session_note
        + blink_note
    )
    if bad:
        return False, summary + "\n" + "\n".join(bad[:40])
    return accept_mismatch == 0 and reason_mismatch == 0, summary


def main(argv: list[str]) -> int:
    sys.path.insert(0, str(REPO))
    rate: float | None = None
    if "--rate" in argv:
        at = argv.index("--rate")
        rate = float(argv[at + 1])
        argv = argv[:at] + argv[at + 2 :]

    runs = []
    if argv:
        runs = [RECORDINGS / a for a in argv]
    else:
        runs = sorted(p for p in RECORDINGS.iterdir() if p.is_dir() and (p / "eeg.csv").exists())
    if not runs:
        print("check_dsp: no recordings found", file=sys.stderr)
        return 1

    failures = 0
    for run in runs:
        ok, message = check(run, rate)
        print(("PASS " if ok else "FAIL ") + message)
        if not ok:
            failures += 1
    print(f"\n{len(runs) - failures}/{len(runs)} recordings match")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
