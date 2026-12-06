"""Preflight checks: is the crown ready to take a reading, and if not, why not?

Every check returns a Result rather than raising, so one failure does not hide
the rest, and each carries the fix rather than just the symptom.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from crown.config import Config


class State(Enum):
    OK = "ok"
    WARN = "warn"
    FAIL = "fail"


@dataclass
class Result:
    name: str
    state: State
    detail: str = ""
    fix: str = ""
    data: dict = field(default_factory=dict)

    @property
    def blocking(self) -> bool:
        return self.state is State.FAIL


# --------------------------------------------------------------- bluetooth probe

# Run in a child process: on macOS, touching CoreBluetooth from a parent whose
# app has no NSBluetoothAlwaysUsageDescription kills the process outright with
# SIGABRT. SIGABRT cannot be caught, so the only way to survive it and report a
# useful diagnosis is to let a child take the hit.
_PROBE = r"""
import asyncio, json, sys
try:
    from bleak import BleakScanner
except Exception as err:
    print(json.dumps({"error": f"bleak import failed: {err}"}))
    sys.exit(3)

async def main():
    found = await BleakScanner.discover(timeout=float(sys.argv[1]))
    return [
        {"name": d.name or "", "address": d.address}
        for d in found
    ]

try:
    print(json.dumps({"devices": asyncio.run(main())}))
except Exception as err:
    print(json.dumps({"error": str(err)}))
    sys.exit(4)
"""

TCC_FIX = (
    "Run this from Terminal.app or iTerm and approve the Bluetooth prompt.\n"
    "      macOS attributes Bluetooth to the app that launched Python; if that app has no\n"
    "      NSBluetoothAlwaysUsageDescription it kills the process instead of returning an\n"
    "      error. Check System Settings > Privacy & Security > Bluetooth."
)


def probe_bluetooth(seconds: float = 8.0) -> Result:
    """Scan for BLE devices in a child process so a TCC kill is survivable."""
    try:
        proc = subprocess.run(
            [sys.executable, "-c", _PROBE, str(seconds)],
            capture_output=True,
            text=True,
            timeout=seconds + 25,
        )
    except subprocess.TimeoutExpired:
        return Result("bluetooth", State.FAIL, "the scan never returned", TCC_FIX)

    # -6 is SIGABRT: the TCC kill, not a Python error.
    if proc.returncode in (-6, 134):
        return Result(
            "bluetooth",
            State.FAIL,
            "macOS killed the scan (SIGABRT) before it could start - this process is not "
            "permitted to use Bluetooth",
            TCC_FIX,
        )
    if proc.returncode != 0 and not proc.stdout.strip():
        detail = (proc.stderr or "").strip().splitlines()[-1:] or ["unknown error"]
        return Result("bluetooth", State.FAIL, detail[0], TCC_FIX)

    try:
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return Result("bluetooth", State.FAIL, "could not read the scan result", TCC_FIX)
    if "error" in payload:
        return Result("bluetooth", State.FAIL, payload["error"], TCC_FIX)

    devices = payload["devices"]
    named = [d for d in devices if d["name"]]
    return Result(
        "bluetooth",
        State.OK,
        f"Bluetooth works - {len(devices)} devices seen, {len(named)} with names",
        data={"devices": devices},
    )


def find_muse(devices: list[dict], pinned: str = "") -> list[dict]:
    """Match by pinned address first: macOS often reports BLE names as empty.

    A scan that finds no Muse is NOT evidence the headset is unavailable - it is
    routine for macOS to return advertisements with no local name, and a scan miss
    here has been followed by a successful connection in practice.
    """
    by_address = [d for d in devices if pinned and d["address"] == pinned]
    if by_address:
        return by_address
    return [d for d in devices if d["name"].lower().startswith("muse")]


# ------------------------------------------------------------------ environment


def check_launcher() -> Result:
    """Name the app Bluetooth access will be attributed to, before we use it."""
    if sys.platform != "darwin":
        return Result("launcher", State.OK, f"{sys.platform}: no per-app Bluetooth gate")
    try:
        out = subprocess.run(
            ["ps", "-o", "comm=", "-p", str(os.getppid())],
            capture_output=True, text=True, timeout=5,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        out = ""
    name = Path(out).name if out else "unknown"
    friendly = {"Terminal": "Terminal.app", "iTerm2": "iTerm", "login": "a login shell"}
    known_good = any(k in out for k in ("Terminal", "iTerm", "login", "zsh", "bash"))
    return Result(
        "launcher",
        State.OK if known_good else State.WARN,
        f"launched from {friendly.get(name, name)}",
        "" if known_good else TCC_FIX,
        data={"parent": out},
    )


def check_config(cfg: Config, config_path: str | None) -> Result:
    """The pinned address is the difference between reliable and intermittent."""
    muse = cfg.source.muse
    where = config_path or "config.yaml"
    if muse.mac_address:
        return Result(
            "config", State.OK,
            f"pinned to {muse.mac_address}",
            data={"mac_address": muse.mac_address},
        )
    if muse.serial_number:
        return Result("config", State.OK, f"matching by name {muse.serial_number!r}")
    return Result(
        "config", State.WARN,
        "no address or name pinned - connecting to the first Muse found",
        f"macOS often returns BLE scan results with no device name, and BrainFlow matches on\n"
        f"      the name when no address is set, so this connects intermittently. Put the\n"
        f"      address from `crown scan` into source.muse.mac_address in {where}.",
    )


# -------------------------------------------------------------- signal readiness

# Thresholds calibrated against real Muse 2 recordings made during development:
#   unworn on a table : p-p 961-2987 uV, delta share very high, clipping at +/-1000 uV
#   worn but drifting : delta share 336-575%, p-p 1500-2070 uV
#   worn but tense    : beta 50-54%, gamma 11-24% (jaw/neck EMG)
#   worn well         : p-p 56-75 uV, delta share ~30%, gamma ~4%
DRIFT_SHARE = 1.5  # delta as a share of 4-40 Hz
MUSCLE_GAMMA = 0.08
MUSCLE_BETA = 0.45
UNWORN_P2P = 800.0


@dataclass
class ContactReport:
    """What the last few seconds of signal say about how the headset is sitting."""

    clean_share: float
    per_channel: dict[str, str]  # channel -> plain-language state
    problem: str  # "" when ready
    advice: str
    windows: int
    median_p2p: dict[str, float]
    delta_share: float
    gamma_share: float
    beta_share: float

    @property
    def ready(self) -> bool:
        return not self.problem


def diagnose_contact(windows: list, cfg: Config) -> ContactReport:
    """Turn a run of windows into one verdict plus a per-electrode breakdown."""
    import numpy as np

    from crown.processing.quality import quality_label

    if not windows:
        return ContactReport(0.0, {}, "no data", "The stream produced no windows.", 0, {}, 0, 0, 0)

    channels = windows[0].channels
    p2p = np.array([w.peak_to_peak for w in windows])
    median_p2p = {c: float(np.median(p2p[:, i])) for i, c in enumerate(channels)}
    share = lambda band: float(np.median([w.mean_relative(band) for w in windows]))
    delta, gamma, beta = share("delta"), share("gamma"), share("beta")

    usable = [
        w.accepted
        and all(quality_label(q.score, cfg.quality, q.railed) in {"GOOD", "FAIR"} for q in w.quality)
        for w in windows
    ]
    clean_share = sum(usable) / len(usable)

    # Per electrode: railed most of the time, noisy, or fine.
    per_channel: dict[str, str] = {}
    for i, c in enumerate(channels):
        railed = float(np.mean([w.quality[i].railed for w in windows]))
        if railed > 0.5:
            per_channel[c] = "no contact"
        elif median_p2p[c] > cfg.processing.reject_peak_to_peak_uv:
            per_channel[c] = "noisy"
        else:
            per_channel[c] = "ok"
    bad = [c for c, s in per_channel.items() if s != "ok"]

    # One problem, the most likely, with the action that fixes it.
    problem = advice = ""
    if clean_share >= cfg.session.min_accepted_share:
        pass
    elif all(v > UNWORN_P2P for v in median_p2p.values()) and delta > DRIFT_SHARE:
        problem = "not being worn, or every electrode is floating"
        advice = (
            "Put the headset on, or reseat it. All four channels are swinging by more than\n"
            f"      {UNWORN_P2P:.0f} uV, which is what free-floating electrodes look like."
        )
    elif delta > DRIFT_SHARE:
        problem = "electrode drift"
        advice = (
            f"Delta is {delta:.0%} of the 4-40 Hz band - that is drift, not brain. Re-wet all\n"
            "      five pads (including the centre-forehead reference: when that one lifts,\n"
            "      every channel fails at once), then let it settle for 30-60s."
        )
    elif gamma > MUSCLE_GAMMA or beta > MUSCLE_BETA:
        problem = "muscle tension"
        advice = (
            f"Gamma is {gamma:.0%} and beta {beta:.0%} - that is EMG, not EEG. Unclench your\n"
            "      jaw and let your teeth part, drop your shoulders, and soften your forehead."
        )
    elif len(bad) == len(channels):
        # Every channel failing at once is one fault, not four: they all reference
        # Fpz, so when that pad lifts the whole montage goes. Same signature as the
        # headset not being worn at all.
        problem = "no usable contact on any channel"
        advice = (
            "Either the headset is not on, or the centre-forehead reference has lifted -\n"
            "      every channel is measured against it, so they all fail together.\n"
            "      Press the middle of the band flat against your forehead, re-wet that pad\n"
            "      and the other four, and give it 30-60s to settle."
        )
    elif len(bad) == 1:
        problem = f"one electrode is not making contact ({bad[0]})"
        advice = _electrode_advice(bad[0])
    elif bad:
        problem = f"{len(bad)} electrodes are not making contact ({', '.join(bad)})"
        advice = "\n      ".join(_electrode_advice(c) for c in bad)
    else:
        problem = "too few clean windows"
        advice = (
            f"Only {clean_share:.0%} of windows were usable and a reading needs "
            f"{cfg.session.min_accepted_share:.0%}.\n      Hold still and let it settle."
        )

    return ContactReport(
        clean_share, per_channel, problem, advice, len(windows),
        median_p2p, delta, gamma, beta,
    )


def _electrode_advice(channel: str) -> str:
    if channel in ("TP9", "TP10"):
        side = "left" if channel == "TP9" else "right"
        return (
            f"{channel} sits behind your {side} ear - sweep hair out from under the pad and make\n"
            "      sure it rests on bare skin on the bone."
        )
    if channel in ("AF7", "AF8"):
        side = "left" if channel == "AF7" else "right"
        return f"{channel} is on your {side} forehead - clear any fringe and wipe off oil or makeup."
    return f"{channel}: reseat the sensor."
