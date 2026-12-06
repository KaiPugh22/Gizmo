#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=1.26"]
# ///
"""Score recorded runs for electrode contact. Lower hum is a better-matched pair.

    uv run contact_score.py data/recordings/crown_test/crown_ecg_*.csv

Mains hum arrives as common mode and is rejected only as well as the two
contacts match, so its amplitude is a match score. The absolute counts mean
nothing - the ranking between runs of the same length in the same room is the
measurement. Change one thing at a time and keep the CSVs.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

SAMPLE_RATE_HZ = 250
ADC_MAX = 4095
RAIL_MARGIN = 5  # same as heart_monitor.py


def bin_amplitude(x: np.ndarray, hz: float, fs: float = SAMPLE_RATE_HZ) -> float:
    """Peak amplitude at one frequency, in the input's units. Single-bin DFT."""
    t = np.arange(len(x)) / fs
    return 2.0 * abs(np.sum((x - x.mean()) * np.exp(-2j * np.pi * hz * t))) / len(x)


def score(path: Path, mains_hz: float) -> str:
    rows = np.genfromtxt(path, delimiter=",", names=True)
    if rows.shape == ():  # a single data row
        rows = rows.reshape(1)
    adc = rows["adc"].astype(float)
    if len(adc) < SAMPLE_RATE_HZ:
        return f"{path.name:34s} under a second of data"

    seconds = len(adc) / SAMPLE_RATE_HZ
    hum = bin_amplitude(adc, mains_hz)
    harm = bin_amplitude(adc, 2 * mains_hz)
    # LO+ reports LA and LO- reports RA, as in heart_monitor.py.
    off_la = rows["lo_plus"].astype(float).mean()
    off_ra = rows["lo_minus"].astype(float).mean()
    railed = ((adc <= RAIL_MARGIN) | (adc >= ADC_MAX - RAIL_MARGIN)).mean()

    return (
        f"{path.name:34s} {seconds:5.0f} s  "
        f"{mains_hz:.0f} Hz {hum:7.1f}  {2 * mains_hz:.0f} Hz {harm:6.1f} counts  "
        f"off LA {off_la:4.0%} RA {off_ra:4.0%}  railed {railed:4.0%}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="+", type=Path, help="session CSVs to score")
    parser.add_argument("--mains", type=float, default=50.0, help="mains frequency in Hz (default 50, UK)")
    args = parser.parse_args()

    for path in args.csv:
        print(score(path, args.mains) if path.exists() else f"{path}: missing")
    return 0


if __name__ == "__main__":
    sys.exit(main())
