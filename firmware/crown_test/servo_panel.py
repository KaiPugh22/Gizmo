#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyserial>=3.5", "matplotlib>=3.8", "numpy>=1.26", "scipy>=1.11"]
# ///
"""Slider window for testing the eye mechanics on the crown test rig's four servos.

    uv run servo_panel.py

Each servo gets a slider, nudge buttons, Centre, Limp and its own limits. Widen the limits a
few degrees at a time to find where a mechanism binds, then copy the numbers into config.h:
limits and speed set here last only until the board reboots.
"""

from __future__ import annotations

import argparse
import queue
import re
import threading
import tkinter as tk
from tkinter import ttk

from test_rig import Rig, find_port

ABS_MIN_DEG = 0
ABS_MAX_DEG = 180
NUDGES = (-5, -1, 1, 5)
DEFAULT_STEP_MS = 15
MIN_STEP_MS = 1   # The firmware's bounds: 1 ms per degree is faster than any servo can follow.
MAX_STEP_MS = 50


def step_ms_for(degrees_per_second: int) -> int:
    return max(MIN_STEP_MS, min(MAX_STEP_MS, round(1000 / degrees_per_second)))


def degrees_per_second(step_ms: int) -> int:
    return round(1000 / step_ms)
STATUS_FIELD = re.compile(r"(\w+)=(\S+)")


def parse_status(lines: list[str]) -> tuple[dict[int, dict[str, str]], int]:
    """Servo fields and step time from a STATUS reply."""
    servos: dict[int, dict[str, str]] = {}
    step_ms = DEFAULT_STEP_MS
    for line in lines:
        parts = line.split()
        if len(parts) < 3 or parts[:2] != ["#", "SERVO"]:
            continue
        fields = dict(STATUS_FIELD.findall(line))
        if parts[2].isdigit():
            servos[int(parts[2])] = fields
        elif "step_ms" in fields:
            step_ms = int(fields["step_ms"])
    return servos, step_ms


class Link:
    """Sends commands from one background thread, so a slow reply never freezes the window.

    Angles are coalesced per servo: dragging a slider only ever sends its latest position.
    """

    def __init__(self, rig) -> None:
        self._rig = rig
        self._commands: queue.Queue[str] = queue.Queue()
        self._angles: dict[int, int] = {}
        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._stopped = False
        self.replies: queue.Queue[str] = queue.Queue()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def send(self, command: str) -> None:
        self._commands.put(command)
        self._wake.set()

    def set_angle(self, servo: int, degrees: int) -> None:
        with self._lock:
            self._angles[servo] = degrees
        self._wake.set()

    def stop(self) -> None:
        self._stopped = True
        self._wake.set()
        self._thread.join(timeout=6)

    def _next(self) -> str | None:
        try:
            return self._commands.get_nowait()
        except queue.Empty:
            pass
        with self._lock:
            if not self._angles:
                return None
            servo, degrees = self._angles.popitem()
        return f"SERVO {servo} ANGLE {degrees}"

    def _run(self) -> None:
        while not self._stopped:
            command = self._next()
            if command is None:
                self._wake.wait(0.2)
                self._wake.clear()
                continue
            self.replies.put(self._rig.command(command, echo=False))


class ServoRow:
    def __init__(self, parent: ttk.Frame, row: int, number: int, fields: dict[str, str], link: Link,
                 status) -> None:
        self.number = number
        self._link = link
        self._status = status
        self.center = int(fields.get("center", 90))
        self.low = int(fields.get("min", 60))
        self.high = int(fields.get("max", 120))
        self._quiet = False

        name = f"Servo {number}\nGPIO {fields.get('pin', '?')}"
        if fields.get("role", "unassigned") != "unassigned":
            name += f"\n{fields['role']}"
        ttk.Label(parent, text=name, width=10).grid(row=row, column=0, padx=(0, 8), sticky="w")

        self.value = tk.IntVar(value=int(fields.get("target", self.center)))
        self.scale = tk.Scale(parent, from_=self.low, to=self.high, orient="horizontal", length=380,
                              resolution=1, variable=self.value, command=self._moved, showvalue=True)
        self.scale.grid(row=row, column=1, sticky="we")

        nudges = ttk.Frame(parent)
        nudges.grid(row=row, column=2, padx=6)
        for delta in NUDGES:
            ttk.Button(nudges, text=f"{delta:+d}", width=3,
                       command=lambda d=delta: self.nudge(d)).pack(side="left")
        ttk.Button(nudges, text="Centre", command=lambda: self.go(self.center)).pack(side="left", padx=(6, 0))
        ttk.Button(nudges, text="Limp", command=self.limp).pack(side="left")

        limits = ttk.Frame(parent)
        limits.grid(row=row, column=3, padx=(6, 0))
        self.low_var = tk.StringVar(value=str(self.low))
        self.high_var = tk.StringVar(value=str(self.high))
        ttk.Spinbox(limits, from_=ABS_MIN_DEG, to=ABS_MAX_DEG, width=4, textvariable=self.low_var).pack(side="left")
        ttk.Label(limits, text="to").pack(side="left", padx=2)
        ttk.Spinbox(limits, from_=ABS_MIN_DEG, to=ABS_MAX_DEG, width=4, textvariable=self.high_var).pack(side="left")
        ttk.Button(limits, text="Set limits", command=self.apply_limits).pack(side="left", padx=(4, 0))

    def _moved(self, _value: str) -> None:
        if not self._quiet:
            self._link.set_angle(self.number, self.value.get())

    def go(self, degrees: int) -> None:
        self.value.set(max(self.low, min(self.high, degrees)))
        self._link.set_angle(self.number, self.value.get())

    def nudge(self, delta: int) -> None:
        self.go(self.value.get() + delta)

    def limp(self) -> None:
        self._link.send(f"SERVO {self.number} DETACH")

    def apply_limits(self) -> None:
        try:
            low, high = int(self.low_var.get()), int(self.high_var.get())
        except ValueError:
            self._status(f"Servo {self.number}: limits must be whole numbers")
            return
        if not ABS_MIN_DEG <= low < high <= ABS_MAX_DEG:
            self._status(f"Servo {self.number}: limits need {ABS_MIN_DEG} <= min < max <= {ABS_MAX_DEG}")
            return
        self.low, self.high = low, high
        self._link.send(f"SERVO {self.number} LIMITS {low} {high}")
        self._quiet = True  # Reconfiguring the scale would otherwise send a move of its own.
        self.scale.configure(from_=low, to=high)
        self.value.set(max(low, min(high, self.value.get())))
        self._quiet = False


class Panel:
    def __init__(self, root: tk.Tk, link: Link, servos: dict[int, dict[str, str]], step_ms: int) -> None:
        self._root = root
        self._link = link
        root.title("Crown servo panel")
        frame = ttk.Frame(root, padding=12)
        frame.grid(sticky="nsew")
        root.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="Limits beyond the defaults can drive a mechanism into its end stop. "
                              "Widen them a few degrees at a time.", foreground="#b05a00").grid(
            row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))
        self.rows = [ServoRow(frame, i + 1, n, servos.get(n, {}), link, self.status)
                     for i, n in enumerate(sorted(servos) or [1, 2, 3, 4])]

        controls = ttk.Frame(frame)
        controls.grid(row=len(self.rows) + 1, column=0, columnspan=4, sticky="we", pady=(10, 0))
        ttk.Label(controls, text="Speed, degrees per second (right is faster, 1000 is flat out)").pack(side="left")
        self.speed = tk.IntVar(value=degrees_per_second(step_ms))
        speed = tk.Scale(controls, from_=degrees_per_second(MAX_STEP_MS), to=degrees_per_second(MIN_STEP_MS),
                         orient="horizontal", length=220, resolution=10, variable=self.speed)
        speed.pack(side="left", padx=6)
        speed.bind("<ButtonRelease-1>",
                   lambda _e: link.send(f"SERVO SPEED {step_ms_for(self.speed.get())}"))
        ttk.Button(controls, text="All centre", command=self.all_centre).pack(side="left", padx=(12, 0))
        ttk.Button(controls, text="All limp", command=lambda: link.send("SERVO ALL DETACH")).pack(side="left")

        self._status_var = tk.StringVar(value="Ready")
        ttk.Label(frame, textvariable=self._status_var, foreground="#555555").grid(
            row=len(self.rows) + 2, column=0, columnspan=4, sticky="w", pady=(8, 0))
        root.after(100, self._poll)

    def status(self, text: str) -> None:
        self._status_var.set(text)

    def all_centre(self) -> None:
        for row in self.rows:
            row.go(row.center)

    def _poll(self) -> None:
        try:
            while True:
                self.status(self._link.replies.get_nowait())
        except queue.Empty:
            pass
        self._root.after(100, self._poll)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--port", help="serial port, auto-detected if there is only one")
    args = parser.parse_args()

    rig = Rig(args.port or find_port())
    lines: list[str] = []
    reply = rig.command("STATUS", echo=False, lines=lines)
    if not reply.startswith("OK"):
        rig.close()
        raise SystemExit(f"The board did not answer STATUS ({reply}). Is the firmware flashed?")
    servos, step_ms = parse_status(lines)
    link = Link(rig)
    root = tk.Tk()
    Panel(root, link, servos, step_ms)
    try:
        root.mainloop()
    finally:
        link.stop()
        rig.close()


if __name__ == "__main__":
    main()
