#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyserial>=3.5", "matplotlib>=3.8", "numpy>=1.26", "scipy>=1.11"]
# ///
"""Live reader for the AD8232 heart rate monitor, on the crown test firmware.

    uv run heart_monitor.py                plot window and live readout
    uv run heart_monitor.py --text         live readout only, no window
    uv run heart_monitor.py --text --seconds 30

Every run saves its raw samples to a CSV. Close the window or press Ctrl-C to stop.
This is a bench tool, not a medical device.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
from scipy import signal

from test_rig import (
    DEFAULT_OUT_DIR,
    FIGURE_SIZE,
    SAMPLE_RATE_HZ,
    WINDOW_S,
    Recorder,
    Rig,
    find_port,
    on_mains_power,
    start_stream,
    stop_stream,
    summarise,
)

ADC_MAX = 4095
RAIL_MARGIN = 5
READOUT_INTERVAL_S = 0.5
MIN_BPM = 30
MAX_BPM = 200
MIN_BEATS = 4
MIN_QRS_COUNTS = 150  # Shorted electrodes peak near 15 counts after filtering, which faked a pulse.
MAX_RR_SPREAD = 0.3  # RR deviation over mean. Above this the peaks are noise, not a pulse.
QRS_BAND = signal.butter(2, [5, 25], btype="bandpass", fs=SAMPLE_RATE_HZ, output="sos")
FILTER_MODES = (("blinks, 1-15 Hz", (1.0, 15.0)), ("heartbeat, 0.5-40 Hz", (0.5, 40.0)), ("raw", None))
SCALES = (250, 500, 1000, 2000)  # Half-height of the filtered plot, in ADC counts.
DEFAULT_SCALE = 1000
SIGNAL_COLOR = "#2a6fb0"
OK_COLOR = "#2a6fb0"  # Not red or green: those are also electrode lead colours.
OFF_COLOR = "#e8710a"


def leads_connected(data: np.ndarray) -> bool:
    """True if the last second looks like pads on skin.

    Open leads pick up mains hum, so LO+ and LO- flicker instead of staying high and the
    output sits on a rail. Either sign means the leads are off.
    """
    recent = data[-SAMPLE_RATE_HZ:]
    lead_off = (recent[:, 2] > 0) | (recent[:, 3] > 0)
    railed = (recent[:, 1] <= RAIL_MARGIN) | (recent[:, 1] >= ADC_MAX - RAIL_MARGIN)
    return bool(lead_off.mean() < 0.05 and railed.mean() < 0.5)


def estimate_bpm(data: np.ndarray) -> float | None:
    """BPM from QRS peaks in the buffered window, or None if there is no steady pulse."""
    if len(data) < 4 * SAMPLE_RATE_HZ:
        return None
    adc = data[:, 1]
    energy = signal.sosfiltfilt(QRS_BAND, adc - adc.mean()) ** 2
    threshold = 0.4 * np.percentile(energy, 99.5)
    if energy.max() < MIN_QRS_COUNTS**2:
        return None
    peaks, _ = signal.find_peaks(energy, height=threshold, distance=int(0.3 * SAMPLE_RATE_HZ))
    if len(peaks) < MIN_BEATS:
        return None
    intervals = np.diff(data[peaks, 0]) / 1000
    if intervals.std() / intervals.mean() > MAX_RR_SPREAD:
        return None
    bpm = 60 / float(np.median(intervals))
    return bpm if MIN_BPM <= bpm <= MAX_BPM else None


def electrode_status(data: np.ndarray) -> str:
    """Contact per electrode for the last second. LO+ reports LA and LO- reports RA."""
    recent = data[-SAMPLE_RATE_HZ:]
    la = "off" if recent[:, 2].mean() > 0.05 else "ok "
    ra = "off" if recent[:, 3].mean() > 0.05 else "ok "
    return f"RA {ra} LA {la}"


def contact_summary(data: np.ndarray) -> str:
    """One plain verdict, so `RA ok` beside a clipped signal cannot read as a contradiction."""
    recent = data[-SAMPLE_RATE_HZ:]
    off = [name for name, column in (("RA", 3), ("LA", 2)) if recent[:, column].mean() > 0.05]
    if off:
        return "CHECK " + " AND ".join(off)
    railed = (recent[:, 1] <= RAIL_MARGIN) | (recent[:, 1] >= ADC_MAX - RAIL_MARGIN)
    return "CLIPPING, HOLD STILL" if railed.mean() >= 0.5 else "LEADS OK"


def status_line(data: np.ndarray) -> str:
    if len(data) < SAMPLE_RATE_HZ:
        return "waiting for samples..."
    leads_on = leads_connected(data)
    bpm = estimate_bpm(data) if leads_on else None
    recent = data[-SAMPLE_RATE_HZ:, 1]
    rate = "--- BPM" if bpm is None else f"{bpm:3.0f} BPM"
    return f"{electrode_status(data)}  {contact_summary(data):20s}  {rate}  adc now {recent[-1]:4.0f}  last 1 s {recent.min():4.0f}-{recent.max():4.0f}"


def run_text(recorder: Recorder, seconds: float | None) -> None:
    deadline = None if seconds is None else time.monotonic() + seconds
    while deadline is None or time.monotonic() < deadline:
        time.sleep(READOUT_INTERVAL_S)
        print(f"\r  {status_line(recorder.snapshot())}   ", end="", flush=True)
    print()


class LiveView:
    """Status strip over one signal trace, on a fixed scale that holds still."""

    def __init__(self, recorder: Recorder, mains_hz: float, figure) -> None:
        self._recorder = recorder
        self.figure = figure
        self._mode = 0
        self._scale = DEFAULT_SCALE
        self._lanes: list = []
        self._notches = [
            signal.tf2sos(*signal.iirnotch(hz, 30, SAMPLE_RATE_HZ)) for hz in (mains_hz, 2 * mains_hz)
        ]
        self._bands = [
            None if band is None
            else signal.butter(2, band, btype="bandpass", fs=SAMPLE_RATE_HZ, output="sos")
            for _, band in FILTER_MODES
        ]
        self._status_ax, self._signal_ax = figure.subplots(2, 1, sharex=True, height_ratios=[1, 7])
        self._line, = self._signal_ax.plot([], [], color=SIGNAL_COLOR, linewidth=1)
        self._signal_ax.set_xlim(-WINDOW_S, 0)
        self._signal_ax.set_xlabel("seconds")
        self._signal_ax.grid(alpha=0.25, linewidth=0.5)
        self._signal_ax.spines[["top", "right"]].set_visible(False)
        self._status_ax.set_ylim(-0.5, 1.5)
        self._status_ax.set_yticks([0, 1], labels=["LA", "RA"])
        self._status_ax.tick_params(axis="x", length=0)
        self._status_ax.spines[:].set_visible(False)
        figure.canvas.mpl_connect("key_press_event", self._on_key)

    def _on_key(self, event) -> None:
        if event.key == "f":
            self._mode = (self._mode + 1) % len(FILTER_MODES)
        elif event.key == "up":
            self._scale = SCALES[max(SCALES.index(self._scale) - 1, 0)]
        elif event.key == "down":
            self._scale = SCALES[min(SCALES.index(self._scale) + 1, len(SCALES) - 1)]

    def _trace(self, data: np.ndarray) -> np.ndarray:
        adc = data[:, 1]
        band = self._bands[self._mode]
        if band is None:
            return adc
        if len(adc) < SAMPLE_RATE_HZ:
            return np.full(len(adc), np.nan)
        y = adc - adc.mean()
        for notch in self._notches:
            y = signal.sosfiltfilt(notch, y)
        y = signal.sosfiltfilt(band, y)
        y[(adc <= RAIL_MARGIN) | (adc >= ADC_MAX - RAIL_MARGIN)] = np.nan
        return y

    def draw(self) -> None:
        data = self._recorder.snapshot()
        if len(data) < 2:
            return
        t = (data[:, 0] - data[-1, 0]) / 1000
        self._line.set_data(t, self._trace(data))
        is_raw = self._bands[self._mode] is None
        self._signal_ax.set_ylim((-100, ADC_MAX + 100) if is_raw else (-self._scale, self._scale))
        self._signal_ax.set_ylabel("ADC counts")
        self._signal_ax.set_title(
            f"{FILTER_MODES[self._mode][0]}   |   f: next filter   up/down: zoom", loc="left", fontsize=10
        )

        for lane in self._lanes:
            lane.remove()
        self._lanes = []
        for row, column in ((1, 3), (0, 2)):
            off = data[:, column] > 0
            for mask, color in ((~off, OK_COLOR), (off, OFF_COLOR)):
                self._lanes.append(
                    self._status_ax.fill_between(
                        t, row - 0.35, row + 0.35, where=mask, color=color, linewidth=0, step="post"
                    )
                )
        self._status_ax.set_title("contact: blue ok, orange off", loc="right", fontsize=9)
        if len(data) >= SAMPLE_RATE_HZ:
            verdict = contact_summary(data)
            color = OK_COLOR if verdict == "LEADS OK" else OFF_COLOR
            self.figure.suptitle(verdict, x=0.01, ha="left", fontsize=15, fontweight="bold", color=color)


def run_window(recorder: Recorder, mains_hz: float) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

    view = LiveView(recorder, mains_hz, plt.figure(figsize=FIGURE_SIZE, layout="constrained"))
    last_readout = 0.0

    def update(_frame: int) -> None:
        nonlocal last_readout
        view.draw()
        if time.monotonic() - last_readout >= READOUT_INTERVAL_S:
            last_readout = time.monotonic()
            print(f"\r  {status_line(recorder.snapshot())}   ", end="", flush=True)

    animation = FuncAnimation(view.figure, update, interval=50, cache_frame_data=False)
    plt.show()
    del animation
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--port", help="serial port, auto-detected if there is only one")
    parser.add_argument("--text", action="store_true", help="live readout only, no window")
    parser.add_argument("--seconds", type=float, help="stop after this long (with --text)")
    parser.add_argument("--mains", type=float, default=50.0, help="notch frequency in Hz (default 50, UK)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_DIR, help="where session CSVs go")
    parser.add_argument(
        "--allow-mains",
        action="store_true",
        help="run on mains power, only with no pads on skin",
    )
    args = parser.parse_args()

    if on_mains_power() and not args.allow_mains:
        sys.exit(
            "Laptop is on mains power. Unplug the charger before pads touch skin.\n"
            "To test with no pads on anyone, pass --allow-mains."
        )

    rig = Rig(args.port or find_port())
    rig.command("STATUS", echo=False)  # Confirms the firmware is answering before streaming.
    recorder = start_stream(rig, args.out)
    try:
        if args.text:
            run_text(recorder, args.seconds)
        else:
            print("  Close the plot window to stop. In it, f changes filter and up/down zoom.")
            run_window(recorder, args.mains)
    except KeyboardInterrupt:
        print()
    finally:
        data = recorder.snapshot()
        stop_stream(rig)
        rig.close()
    if len(data) >= 2:
        print(summarise(data))


if __name__ == "__main__":
    main()
