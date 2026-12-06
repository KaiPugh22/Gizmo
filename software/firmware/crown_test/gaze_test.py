#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyserial>=3.5", "matplotlib>=3.8", "numpy>=1.26", "scipy>=1.11"]
# ///
"""Cued left-right gaze test for the AD8232 on the crown test rig.

    uv run gaze_test.py                    speak cues, record, then score
    uv run gaze_test.py --rounds 3         a shorter run
    uv run gaze_test.py --rescore FILE.csv score a saved run again

Put LA (green) beside the outer corner of the right eye, RA (yellow) beside the outer corner of
the left eye, and RL (red) on the earlobe or mid-forehead. Move your eyes only, not your head.

The board may filter out slow signals, as the Muse does (MUSE_TEST.md), in which case only the
eye MOVEMENT shows: a pulse whose sign is the direction of the move. So this calls each cued move
from its largest pulse, 0.3-2.8 s after the cue, and also measures whether a held gaze survives. The polarity
comes from the first moves only, and the rest are scored blind, so the score is not flattered by
fitting the sign to the same moves it counts.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.stats import binomtest

from test_rig import (
    DEFAULT_OUT_DIR,
    Rig,
    SAMPLE_RATE_HZ,
    find_port,
    on_mains_power,
    start_stream,
    stop_stream,
)

ADC_MAX = 4095
RAIL_MARGIN = 5
HOLD_S = 3.0
POSITIONS = {"left": -1, "centre": 0, "right": 1}
ROUND = ("centre", "left", "centre", "right")
CALIBRATION_MOVES = 4
# Frozen after the first run on 2026-11-02, which chose them. Real pulses there were 92-488 counts on
# a 65-count floor, so glance.py's 6x bar called only 2 of 24 moves. Later runs test this rule.
MIN_PULSE_NOISE_RATIO = 1.0
CUE_SETTLE_MS = 300
WINDOW_MS = 2800
MAX_BAD_FRACTION = 0.1


@dataclass
class Move:
    start_ms: float
    end_ms: float
    direction: int  # +1 rightward, -1 leftward.
    label: str


@dataclass
class Call:
    move: Move
    sign: int
    size: float


def find_moves(cues: list[dict], end_ms: float) -> list[Move]:
    """Every horizontal move between consecutive holds, up to the next cue."""
    moves = []
    for i in range(1, len(cues)):
        before, after = cues[i - 1]["position"], cues[i]["position"]
        stop = cues[i + 1]["ms"] if i + 1 < len(cues) else end_ms
        moves.append(
            Move(cues[i]["ms"], stop, int(np.sign(POSITIONS[after] - POSITIONS[before])), f"{before}->{after}")
        )
    return moves


def filtered(adc: np.ndarray, mains_hz: float) -> np.ndarray:
    y = adc - adc.mean()
    for hz in (mains_hz, 2 * mains_hz):
        y = signal.sosfiltfilt(signal.tf2sos(*signal.iirnotch(hz, 30, SAMPLE_RATE_HZ)), y)
    band = signal.butter(2, [0.5, 15], btype="bandpass", fs=SAMPLE_RATE_HZ, output="sos")
    return signal.sosfiltfilt(band, y)


def call_moves(data: np.ndarray, moves: list[Move], y: np.ndarray) -> tuple[list[Call], int, float]:
    """Calls each usable move from its largest pulse. Returns (calls, unusable, noise floor)."""
    clipped = (data[:, 1] <= RAIL_MARGIN) | (data[:, 1] >= ADC_MAX - RAIL_MARGIN)
    bad = clipped | (data[:, 2] > 0) | (data[:, 3] > 0)
    noise = 1.4826 * float(np.median(np.abs(y[~bad] - np.median(y[~bad])))) if (~bad).any() else 0.0
    calls, unusable = [], 0
    for move in moves:
        stop = min(move.start_ms + WINDOW_MS, move.end_ms)
        inside = np.flatnonzero((data[:, 0] >= move.start_ms + CUE_SETTLE_MS) & (data[:, 0] < stop))
        if len(inside) == 0 or bad[inside].mean() > MAX_BAD_FRACTION:
            unusable += 1
            continue
        good = inside[~bad[inside]]
        peak = good[int(np.argmax(np.abs(y[good])))]
        size = abs(float(y[peak]))
        if size < MIN_PULSE_NOISE_RATIO * noise:
            calls.append(Call(move, 0, size))  # Nothing cleared the noise, so make no call.
        else:
            calls.append(Call(move, int(np.sign(y[peak])), size))
    return calls, unusable, noise


def held_level(data: np.ndarray, moves: list[Move]) -> float | None:
    """Median level 1.5-2.5 s after each move against just before it, along the move."""
    low = signal.butter(4, 8, btype="lowpass", fs=SAMPLE_RATE_HZ, output="sos")
    level = signal.sosfiltfilt(low, data[:, 1])
    shifts = []
    for move in moves:
        before = (data[:, 0] >= move.start_ms - 500) & (data[:, 0] < move.start_ms)
        after = (data[:, 0] >= move.start_ms + 1500) & (data[:, 0] < move.start_ms + 2500)
        if before.any() and after.any():
            shifts.append((np.median(level[after]) - np.median(level[before])) * move.direction)
    return float(np.mean(shifts)) if shifts else None


def report(data: np.ndarray, cues: list[dict], mains_hz: float) -> None:
    moves = find_moves(cues, float(data[-1, 0]))
    y = filtered(data[:, 1], mains_hz)
    calls, unusable, noise = call_moves(data, moves, y)
    pulses = [c for c in calls if c.sign]
    print(f"\n{len(moves)} cued moves: {unusable} unusable (clipped or lead off), "
          f"{len(calls) - len(pulses)} with no clear pulse, {len(pulses)} called")
    print(f"Noise floor {noise:.0f} counts. A call needs {MIN_PULSE_NOISE_RATIO * noise:.0f} or more.")
    if pulses:
        sizes = [c.size for c in pulses]
        print(f"Pulse size: median {np.median(sizes):.0f}, range {min(sizes):.0f}-{max(sizes):.0f} counts")
    held = held_level(data, moves)
    if held is not None:
        print(f"Held gaze 1.5-2.5 s after a move, along the move: {held:+.0f} counts "
              f"(near 0 means only movement shows, not where you are looking)")
    if len(pulses) <= CALIBRATION_MOVES:
        print(f"Too few pulses to score: need more than {CALIBRATION_MOVES}, because those set the polarity.")
        return
    calibration, scored = pulses[:CALIBRATION_MOVES], pulses[CALIBRATION_MOVES:]
    agreement = sum(c.sign * c.move.direction for c in calibration)
    if agreement == 0:
        print("Calibration moves split evenly, so direction cannot be scored. Pulses may be noise.")
        return
    polarity = int(np.sign(agreement))
    right = sum(c.sign * polarity == c.move.direction for c in scored)
    p_value = binomtest(right, len(scored), 0.5, alternative="greater").pvalue
    print(f"Direction, scored blind after the first {CALIBRATION_MOVES}: {right}/{len(scored)} right "
          f"({'rightward reads positive' if polarity > 0 else 'rightward reads negative'}; "
          f"chance of this by guessing {p_value:.3f})")


def speak(text: str, quiet: bool) -> None:
    print(f"  {text}")
    if not quiet:
        subprocess.Popen(["say", "-r", "200", text])


def run_cues(rig: Rig, recorder, rounds: int, hold_s: float, quiet: bool) -> list[dict]:
    cues: list[dict] = []
    speak("Eyes only. Keep your head still, and look as far as is comfortable.", quiet)
    time.sleep(5.0 if not quiet else 0.5)
    sequence = [position for _ in range(rounds) for position in ROUND] + ["centre"]
    for position in sequence:
        snapshot = recorder.snapshot()
        cues.append({"ms": float(snapshot[-1, 0]) if len(snapshot) else 0.0, "position": position})
        speak(position if position == "centre" else f"look {position}", quiet)
        time.sleep(hold_s)
    return cues


def load_csv(path: Path) -> np.ndarray:
    data = np.genfromtxt(path, delimiter=",", skip_header=1, invalid_raise=False)
    return data[~np.isnan(data).any(axis=1)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--port", help="serial port, auto-detected if there is only one")
    parser.add_argument("--rounds", type=int, default=6, help="centre/left/centre/right rounds (default 6)")
    parser.add_argument("--hold", type=float, default=HOLD_S, help="seconds per position")
    parser.add_argument("--quiet", action="store_true", help="print cues without speaking them")
    parser.add_argument("--mains", type=float, default=50.0, help="notch frequency in Hz (default 50, UK)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_DIR, help="where session files go")
    parser.add_argument("--rescore", type=Path, help="score a saved CSV and its .cues.json")
    parser.add_argument("--allow-mains", action="store_true", help="only with no pads on skin")
    args = parser.parse_args()

    if args.rescore:
        cues = json.loads(args.rescore.with_suffix(".cues.json").read_text())
        report(load_csv(args.rescore), cues, args.mains)
        return

    if on_mains_power() and not args.allow_mains:
        sys.exit("Laptop is on mains power. Unplug the charger before pads touch skin.")

    rig = Rig(args.port or find_port())
    rig.command("STATUS", echo=False)
    recorder = start_stream(rig, args.out)
    try:
        time.sleep(1.0)
        cues = run_cues(rig, recorder, args.rounds, args.hold, args.quiet)
    finally:
        stop_stream(rig)
        rig.close()
    recorder.path.with_suffix(".cues.json").write_text(json.dumps(cues, indent=1))
    report(load_csv(recorder.path), cues, args.mains)


if __name__ == "__main__":
    main()
