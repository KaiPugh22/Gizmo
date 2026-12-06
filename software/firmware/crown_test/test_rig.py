#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyserial>=3.5", "matplotlib>=3.8", "numpy>=1.26", "scipy>=1.11"]
# ///
"""Bring-up menu and live signal view for the crown test firmware.

    uv run test_rig.py                     auto-detect the port, show the menu
    uv run test_rig.py --port /dev/tty.usbserial-0001
    uv run test_rig.py --record 10         no window: 10 s to CSV and PNG, then a summary
"""

from __future__ import annotations

import argparse
import csv
import queue
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import serial
from scipy import signal
from serial.tools import list_ports

SAMPLE_RATE_HZ = 250
WINDOW_S = 10
FIGURE_SIZE = (11, 4.5)
SWEEP_WAIT_S = 1.5  # One sweep is 60 degrees at 15 ms each, plus a pause.
USB_UART_IDS = {(0x10C4, 0xEA60), (0x1A86, 0x7523), (0x1A86, 0x55D4)}  # CP210x, CH340, CH9102
DEFAULT_OUT_DIR = Path(__file__).resolve().parents[3] / "data" / "recordings" / "crown_test"
COLUMNS = ["millis", "adc", "lo_plus", "lo_minus", "moving"]


def find_port() -> str:
    ports = [p.device for p in list_ports.comports() if (p.vid, p.pid) in USB_UART_IDS]
    if len(ports) == 1:
        return ports[0]
    found = ", ".join(ports) or "none"
    sys.exit(f"Could not pick a port (CP210x/CH340 found: {found}). Pass --port.")


def on_mains_power() -> bool:
    try:
        out = subprocess.run(["pmset", "-g", "ps"], capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return False
    return "AC Power" in out.stdout


class Recorder:
    """Writes every sample to CSV and keeps the last WINDOW_S seconds for plotting."""

    def __init__(self, out_dir: Path) -> None:
        out_dir.mkdir(parents=True, exist_ok=True)
        self.path = out_dir / f"crown_ecg_{datetime.now():%Y%m%d_%H%M%S}.csv"
        self._file = self.path.open("w", newline="")
        self._csv = csv.writer(self._file)
        self._csv.writerow(COLUMNS)
        self._ring = np.zeros((WINDOW_S * SAMPLE_RATE_HZ, len(COLUMNS)))
        self._count = 0
        self._lock = threading.Lock()

    def add(self, sample: list[int]) -> None:
        self._csv.writerow(sample)
        with self._lock:
            self._ring[self._count % len(self._ring)] = sample
            self._count += 1

    def snapshot(self) -> np.ndarray:
        """Buffered samples, oldest first, one row per sample."""
        with self._lock:
            size = len(self._ring)
            if self._count < size:
                return self._ring[: self._count].copy()
            return np.roll(self._ring, -(self._count % size), axis=0)

    def close(self) -> None:
        self._file.close()


class Rig:
    def __init__(self, port: str) -> None:
        self._ser = serial.Serial()
        self._ser.port = port
        self._ser.baudrate = 115200
        self._ser.timeout = 0.1
        # Leave DTR and RTS at pyserial's defaults. Dropping them trips the DevKit's auto-reset,
        # which reboots the board and re-centres every servo.
        self._ser.exclusive = True  # A second reader would silently steal half the stream.
        try:
            self._ser.open()
        except serial.SerialException as error:
            if "lock" in str(error).lower() or "exclusively" in str(error).lower():
                sys.exit(f"{port} is in use by another reader. Stop it with Ctrl-C, then retry.")
            raise
        self._replies: queue.Queue[str] = queue.Queue()
        self.recorder: Recorder | None = None
        threading.Thread(target=self._read_loop, daemon=True).start()

    def _read_loop(self) -> None:
        pending = b""
        while True:
            try:
                pending += self._ser.read(self._ser.in_waiting or 1)
            except (serial.SerialException, OSError, TypeError):
                self._replies.put("ERR serial port closed")
                return
            *lines, pending = pending.split(b"\n")
            for raw in lines:
                self._handle(raw.decode("ascii", "replace").strip())

    def _handle(self, line: str) -> None:
        if not line.startswith("E,"):
            self._replies.put(line)
            return
        parts = line.split(",")
        recorder = self.recorder
        if recorder and len(parts) == 6:  # A short line is a stray collision: skip it.
            try:
                recorder.add([int(p) for p in parts[1:]])
            except ValueError:
                pass

    def command(self, text: str, timeout: float = 5.0, echo: bool = True,
                lines: list[str] | None = None) -> str:
        """Sends one command and returns its OK or ERR line. `lines` collects every reply line."""
        while not self._replies.empty():
            self._replies.get_nowait()
        self._ser.write((text + "\n").encode())
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                line = self._replies.get(timeout=0.1)
            except queue.Empty:
                continue
            if lines is not None:
                lines.append(line)
            if line.startswith(("OK", "ERR", "#")) and echo:
                print(f"  {line}")
            if line.startswith(("OK", "ERR")):
                return line
        print("  ERR no reply: is the firmware flashed?")
        return "ERR no reply"

    def close(self) -> None:
        self._ser.close()


class SignalFilter:
    """Same recipe as software/crown/processing/filters.py, with the band edges this test asks for."""

    def __init__(self, mains_hz: float) -> None:
        nyq = SAMPLE_RATE_HZ / 2
        self._band = signal.butter(4, [0.5 / nyq, 40 / nyq], btype="bandpass", output="sos")
        self._notch = signal.tf2sos(*signal.iirnotch(mains_hz, 30, SAMPLE_RATE_HZ))

    def apply(self, x: np.ndarray) -> np.ndarray:
        if len(x) < SAMPLE_RATE_HZ:
            return x - x.mean()
        return signal.sosfiltfilt(self._band, signal.sosfiltfilt(self._notch, x - x.mean()))


class SignalView:
    """One rolling plot, drawn the same way in the live window and in --record's PNG."""

    def __init__(self, recorder: Recorder, mains_hz: float, figure) -> None:
        from matplotlib.patches import Patch

        self._recorder = recorder
        self._filter = SignalFilter(mains_hz)
        self._mains_hz = mains_hz
        self.filtered = False
        self.figure = figure
        self._ax = figure.subplots()
        self._line, = self._ax.plot([], [], color="#2a6fb0", linewidth=1)
        self._shades: list = []
        self._ax.set_xlim(-WINDOW_S, 0)
        self._ax.set_xlabel("seconds")
        self._ax.grid(alpha=0.25, linewidth=0.5)
        self._ax.spines[["top", "right"]].set_visible(False)
        self._ax.legend(
            handles=[
                Patch(color="#d62728", alpha=0.2, label="lead off"),
                Patch(color="#7f7f7f", alpha=0.25, label="servo moving"),
            ],
            loc="upper left",
            frameon=False,
            ncols=2,
        )

    def draw(self) -> None:
        data = self._recorder.snapshot()
        if len(data) < 2:
            return
        t = (data[:, 0] - data[-1, 0]) / 1000
        y = self._filter.apply(data[:, 1]) if self.filtered else data[:, 1]
        self._line.set_data(t, y)
        margin = max(10.0, (y.max() - y.min()) * 0.08)
        self._ax.set_ylim(y.min() - margin, y.max() + margin)

        for shade in self._shades:
            shade.remove()
        lead_off = (data[:, 2] > 0) | (data[:, 3] > 0)
        moving = data[:, 4] > 0
        self._shades = [
            self._ax.fill_between(
                t, 0, 1, where=mask, transform=self._ax.get_xaxis_transform(),
                color=color, alpha=alpha, linewidth=0, step="post",
            )
            for mask, color, alpha in ((lead_off, "#d62728", 0.2), (moving, "#7f7f7f", 0.25))
        ]
        mode = f"{self._mains_hz:g} Hz notch + 0.5-40 Hz" if self.filtered else "raw"
        self._ax.set_title(f"AD8232 ({mode}), press f to toggle filter", loc="left")
        self._ax.set_ylabel("filtered ADC counts" if self.filtered else "ADC counts")


def summarise(data: np.ndarray) -> str:
    seconds = (data[-1, 0] - data[0, 0]) / 1000
    gaps = np.diff(data[:, 0])
    return (
        f"{len(data)} samples, {(len(data) - 1) / seconds:.1f} Hz, largest gap {gaps.max():.0f} ms\n"
        f"adc min {data[:, 1].min():.0f} mean {data[:, 1].mean():.0f} max {data[:, 1].max():.0f}\n"
        f"LO+ high {data[:, 2].mean():.0%}, LO- high {data[:, 3].mean():.0%}, "
        f"moving {data[:, 4].mean():.0%}"
    )


def start_stream(rig: Rig, out_dir: Path) -> Recorder:
    if on_mains_power():
        print("  WARNING: laptop is on mains power. Unplug it before electrodes touch skin.")
    rig.recorder = Recorder(out_dir)
    rig.command("ECG START")
    return rig.recorder


def stop_stream(rig: Rig) -> None:
    rig.command("ECG STOP")
    recorder, rig.recorder = rig.recorder, None
    recorder.close()
    print(f"  Saved {recorder.path}")


def record(rig: Rig, seconds: float, out_dir: Path, mains_hz: float) -> None:
    """Records with no window and writes the same plot to a PNG beside the CSV."""
    from matplotlib.figure import Figure

    recorder = start_stream(rig, out_dir)
    time.sleep(seconds)
    view = SignalView(recorder, mains_hz, Figure(figsize=FIGURE_SIZE, layout="constrained"))
    view.draw()
    view.figure.savefig(recorder.path.with_suffix(".png"), dpi=120)
    data = recorder.snapshot()
    stop_stream(rig)
    print(summarise(data))


def live_view(rig: Rig, out_dir: Path, mains_hz: float) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

    print("  Blink: large spikes. Look left and right: slow swings. Lift a pad: red shading.")
    print("  Close the plot window to go back to the menu.")
    recorder = start_stream(rig, out_dir)
    view = SignalView(recorder, mains_hz, plt.figure(figsize=FIGURE_SIZE, layout="constrained"))

    def on_key(event) -> None:
        if event.key == "f":
            view.filtered = not view.filtered

    view.figure.canvas.mpl_connect("key_press_event", on_key)
    animation = FuncAnimation(view.figure, lambda _: view.draw(), interval=50, cache_frame_data=False)
    plt.show()
    del animation
    stop_stream(rig)


def sweep_all(rig: Rig) -> None:
    """One slow sweep per servo, one after another."""
    for servo in range(1, 5):
        rig.command(f"SERVO {servo} SWEEP")
        time.sleep(SWEEP_WAIT_S)


def servo_menu(rig: Rig, servo: str) -> None:
    while True:
        choice = input(f"Servo {servo}: [c]entre [j]og [a]ngle [s]weep [d]etach [b]ack > ").strip().lower()
        if choice == "b" or choice == "":
            return
        if choice == "c":
            rig.command(f"SERVO {servo} CENTER")
        elif choice == "j":
            rig.command(f"SERVO {servo} JOG {input('  degrees (+/-): ').strip()}")
        elif choice == "a":
            rig.command(f"SERVO {servo} ANGLE {input('  angle: ').strip()}")
        elif choice == "s":
            rig.command(f"SERVO {servo} SWEEP")
        elif choice == "d":
            rig.command(f"SERVO {servo} DETACH")


def menu(rig: Rig, out_dir: Path, mains_hz: float) -> None:
    while True:
        print("\n  e  e-ink test (about 65 s, heavy flashing is normal)")
        print("  1-4  servo           a  all servos centre   x  all servos limp")
        print("  w  sweep all servos, one at a time")
        print("  p  live signal plot  s  status              r  raw command   q  quit")
        choice = input("> ").strip().lower()
        if choice == "q":
            return
        if choice == "e":
            rig.command("EINK TEST", timeout=90)
        elif choice in ("1", "2", "3", "4"):
            servo_menu(rig, choice)
        elif choice == "a":
            rig.command("SERVO ALL CENTER")
        elif choice == "x":
            rig.command("SERVO ALL DETACH")
        elif choice == "w":
            sweep_all(rig)
        elif choice == "p":
            live_view(rig, out_dir, mains_hz)
        elif choice == "s":
            rig.command("STATUS")
        elif choice == "r":
            rig.command(input("  command: ").strip())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--port", help="serial port, auto-detected if there is only one")
    parser.add_argument("--record", type=float, metavar="SECONDS", help="record with no window, then exit")
    parser.add_argument("--servos", action="store_true", help="sweep each servo once, then exit")
    parser.add_argument("--mains", type=float, default=50.0, help="notch frequency in Hz (default 50, UK)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_DIR, help="where session CSVs go")
    args = parser.parse_args()

    port = args.port or find_port()
    rig = Rig(port)
    print(f"Crown test rig on {port}")
    try:
        if args.servos:
            sweep_all(rig)
        elif args.record:
            record(rig, args.record, args.out, args.mains)
        else:
            rig.command("STATUS")
            menu(rig, args.out, args.mains)
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        rig.close()


if __name__ == "__main__":
    main()
