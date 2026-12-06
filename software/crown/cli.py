"""crown - command line for the Tarot Crown EEG reader."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import select
import shutil
from collections import deque
import subprocess
import sys
import time
from pathlib import Path

from crown import DISCLAIMER, __version__
from crown.config import Config, load_config
from crown.outputs import console
from crown.processing.quality import quality_label
from crown.outputs.recorder import Recorder, new_recording_dir
from crown.runner import Runner, build_runner
from crown.sources import make_source

log = logging.getLogger("crown")

# status() clips to the real terminal width; anything added after that can wrap the
# line and strand it on screen, so erase to end of line instead of padding.
_ERASE = "\033[K" if sys.stdout.isatty() else "   "


# ----------------------------------------------------------------- utilities


def _setup(args: argparse.Namespace) -> tuple[Config, Runner]:
    cfg = load_config(args.config)
    source = make_source(cfg, args.source, getattr(args, "path", None))
    osc = None
    if getattr(args, "no_osc", False):
        osc = False
    record_dir = getattr(args, "record_dir", None)
    return cfg, build_runner(cfg, source, record_dir=record_dir, osc=osc)


def _banner(runner: Runner) -> None:
    print(f"crown {__version__}  |  {runner.source.describe()}")
    if runner.osc is not None:
        print(f"OSC -> {runner.cfg.outputs.osc.host}:{runner.cfg.outputs.osc.port}")
    if runner.recorder is not None:
        print(f"recording -> {runner.recorder.dir}")


# ------------------------------------------------------------------ commands


def cmd_doctor(args: argparse.Namespace) -> int:
    print(f"crown {__version__} on Python {sys.version.split()[0]}")
    for module in ("numpy", "scipy", "yaml", "pythonosc", "brainflow", "bleak", "pyqtgraph"):
        try:
            mod = __import__(module)
            version = getattr(mod, "__version__", "?")
            print(f"  [ok]   {module:<10} {version}")
        except ImportError:
            optional = module in {"pyqtgraph", "bleak"}
            print(f"  [{'warn' if optional else 'MISS'}] {module:<10} not installed")
    try:
        cfg = load_config(args.config)
        print(f"  [ok]   config      source={cfg.source.kind} notch={cfg.processing.notch_hz:g} Hz")
    except Exception as err:  # noqa: BLE001
        print(f"  [MISS] config      {err}")
        return 1
    print(
        "\nmacOS Bluetooth: run `scan` and `stream` from Terminal.app or iTerm.\n"
        "  macOS attributes Bluetooth access to the app that launched Python. If that app\n"
        "  has no NSBluetoothAlwaysUsageDescription (editor terminals, task runners and\n"
        "  agent shells often do not), the process is KILLED outright with SIGABRT the\n"
        "  instant it touches Bluetooth - no Python traceback, just 'Abort trap: 6'.\n"
        "  From Terminal or iTerm you get a permission prompt instead; approve it once.\n"
        "  Check it later under System Settings > Privacy & Security > Bluetooth."
    )
    return 0


def cmd_scan(args: argparse.Namespace) -> int:
    """Find nearby Muse headsets and print the address BrainFlow wants."""
    try:
        from bleak import BleakScanner
    except ImportError:
        print("bleak is not installed: uv sync")
        return 1

    async def scan() -> list:
        print(f"scanning for {args.seconds:.0f}s ... (headset on, light pulsing)")
        devices = await BleakScanner.discover(timeout=args.seconds)
        return [d for d in devices if (d.name or "").lower().startswith("muse")]

    found = asyncio.run(scan())
    if not found:
        print("no Muse found. Hold the button until the light pulses, and keep it close.")
        return 1
    print(f"\nfound {len(found)}:")
    for d in found:
        print(f"  {d.name:<16} {d.address}")
    print(
        "\nOn macOS that address is a CoreBluetooth UUID. Put it in config.yaml as\n"
        "  source.muse.mac_address, or use the name as source.muse.serial_number.\n"
        "Leaving both blank connects to the first Muse found."
    )
    return 0


def _print_result(r) -> None:
    from crown.preflight import State
    mark = {State.OK: "[ ok ]", State.WARN: "[warn]", State.FAIL: "[FAIL]"}[r.state]
    print(f"  {mark} {r.name:<10} {r.detail}")
    if r.fix:
        print(f"         {r.fix}")


def cmd_check(args: argparse.Namespace) -> int:
    """Preflight: is the headset connected, worn and ready to take a reading?"""
    from crown.preflight import State, diagnose_contact, find_muse, probe_bluetooth
    from crown.preflight import check_config, check_launcher

    cfg = load_config(args.config)
    print(f"crown {__version__} preflight\n")

    # 1. Environment first: these cost microseconds and explain the worst failures.
    print("Environment")
    env = [check_launcher(), check_config(cfg, args.config)]
    for r in env:
        _print_result(r)
    if any(r.blocking for r in env):
        return 3

    kind = args.source or cfg.source.kind
    radio = kind == "muse"
    if not radio:
        print(f"\n  source is {kind!r} - skipping the radio checks, still checking contact")

    # 2. The radio, probed in a child process so a permission kill is survivable.
    bt = None
    muses: list[dict] = [{"name": kind, "address": "-"}]
    pinned = cfg.source.muse.mac_address if radio else ""
    if radio:
        print("\nBluetooth")
        deadline = time.time() + (args.wake_timeout if args.watch else 0)
        attempt = 0
        while True:
            attempt += 1
            bt = probe_bluetooth(args.scan_seconds)
            if attempt == 1 or bt.state is State.FAIL:
                _print_result(bt)
            if bt.state is State.FAIL:
                return 3
            muses = find_muse(bt.data.get("devices", []), pinned)
            if muses:
                break
            named = [d["name"] for d in bt.data.get("devices", []) if d["name"]]
            if attempt == 1:
                print("  [warn] muse       not seen in the scan")
                print("         This is NOT conclusive: macOS often reports BLE advertisements")
                print("         with no device name, and a scan miss here is regularly followed")
                print("         by a successful connection. Trying to connect anyway.")
                print("         If the connection does fail: hold the headset's button until the")
                print("         light pulses, charge it if there is no light at all, and close the")
                print("         Muse phone app or Mind Monitor if either is holding it.")
                if named:
                    print(f"         (the scan does work - it saw {', '.join(named[:4])})")
            if time.time() >= deadline:
                break  # the scan is advisory; let the connect attempt decide
            left = deadline - time.time()
            print(f"\r  ...still looking, {left:.0f}s left - wake the headset now" + _ERASE,
                  end="", flush=True)
        if attempt > 1:
            print()
    for m in muses if radio else []:
        tag = ""
        if pinned:
            tag = "  <- matches config" if m["address"] == pinned else "  (not the pinned one)"
        print(f"  [ ok ] muse       {m['name']} {m['address']}{tag}")
    if radio and pinned and not any(m["address"] == pinned for m in muses):
        print("  [warn] muse       the pinned address was not seen - it may have changed")
        print(f"         Update source.muse.mac_address to {muses[0]['address']}")
    if args.no_connect:
        return 0

    # 3. Connect, and confirm samples really flow.
    print("\nConnection")
    source = make_source(cfg, kind, getattr(args, "path", None))
    runner = build_runner(cfg, source, osc=False)
    try:
        runner.open()
    except Exception as err:  # noqa: BLE001 - this command's whole job is explaining failures
        print(f"  [FAIL] connect    {type(err).__name__}: {err}")
        if "already in use" in str(err):
            return 4
        print("         The headset was seen but would not start a session. Power-cycle it")
        print("         (hold the button until it switches off, then on) and try again.")
        return 2
    try:
        print(f"  [ ok ] connect    {source.describe()}")
        samples = {"n": 0}
        first: list = []

        def count(out) -> None:
            samples["n"] += sum(c.n_samples for c in out.eeg)
            first.extend(out.imu + out.ppg)

        # Discard the first read: open() sleeps while the board buffers, so that
        # batch arrives in bulk and inflates the rate (real runs measured 100-108%
        # of nominal; a warmup-inclusive window reads far higher).
        runner.step()
        started = time.time()
        runner.run(count, seconds=3.0)
        elapsed = max(time.time() - started, 1e-6)
        rate = samples["n"] / elapsed
        expected = source.eeg_sample_rate
        if samples["n"] == 0:
            print("  [FAIL] stream     connected but no samples arrived")
            print("         Power-cycle the headset and try again.")
            return 2
        ratio = rate / expected
        state = "ok" if 0.9 <= ratio <= 1.15 else "warn"
        note = ""
        if ratio > 1.15:
            note = "  - too fast: another process may also be reading this headset"
        elif ratio < 0.9:
            note = "  - dropping packets: move closer to the laptop"
        print(f"  [ {state:<2} ] stream     {samples['n']} samples in {elapsed:.1f}s "
              f"(~{rate:.0f}/s, nominal {expected:g}, {ratio:.0%}){note}")
        kinds = {c.kind for c in first}
        print(f"  [ {'ok' if 'imu' in kinds else 'warn'} ] motion     "
              f"{'accelerometer/gyro present' if 'imu' in kinds else 'no motion data (Wands cannot use movement)'}")
        print(f"  [ {'ok' if 'ppg' in kinds else 'warn'} ] heart      "
              f"{'PPG present' if 'ppg' in kinds else 'no PPG (heart rate unavailable; Wands loses arousal)'}")

        # 4. Is it actually wearable-ready?
        print(f"\nContact ({args.seconds:.0f}s)")
        deadline = time.time() + args.seconds
        windows: list = []

        def gather(out) -> None:
            windows.extend(out.windows)
            samples["n"] += sum(c.n_samples for c in out.eeg)
            for w in out.windows:
                left = max(deadline - time.time(), 0)
                print("\r" + console.status(w, cfg.quality, f"  {left:4.1f}s  ") + _ERASE, end="", flush=True)

        stalls = 0
        while True:
            windows.clear()
            samples["n"] = 0
            deadline = time.time() + args.seconds
            runner.run(gather, seconds=args.seconds)
            print()
            if samples["n"] == 0:
                # No samples at all is a dead link, not bad contact. Saying "no data"
                # on a loop tells the wearer nothing and hides a disconnection.
                stalls += 1
                print(f"  [FAIL] stream     no samples for {args.seconds:.0f}s - the headset "
                      f"has stopped sending")
                if stalls >= 2:
                    print("         The link dropped. Usually the headset went to sleep, went")
                    print("         out of range, or another crown process took it over.")
                    print("         Check the light is still pulsing, then run this again.")
                    return 2
                continue
            stalls = 0
            report = diagnose_contact(windows, cfg)
            print(f"  clean {report.clean_share:.0%} of windows "
                  f"(a reading needs {cfg.session.min_accepted_share:.0%})")
            print("  " + "  ".join(f"{c}: {s}" for c, s in report.per_channel.items()))
            print(f"  delta {report.delta_share:.0%}  beta {report.beta_share:.0%}  "
                  f"gamma {report.gamma_share:.0%}")
            if report.ready:
                print("\n  READY - contact is good enough for a reading.")
                print("  Next:  python -m crown session")
                return 0
            print(f"\n  NOT READY - {report.problem}")
            print(f"      {report.advice}")
            if not args.watch:
                return 1
            print("\n  watching - adjust and it will re-check (Ctrl-C to stop)\n")
    except KeyboardInterrupt:
        print("\ncancelled")
        return 1
    finally:
        runner.close()


def cmd_stream(args: argparse.Namespace) -> int:
    cfg, runner = _setup(args)
    with runner:
        _banner(runner)
        print(DISCLAIMER + "\n")
        print("The 'clean' figure is the share of recent windows good enough to use.")
        print(f"A reading needs {cfg.session.min_accepted_share:.0%}+. Adjust until it stays above that.\n")
        state = {"t": 0.0, "n": 0}
        recent: deque[tuple[float, bool]] = deque()

        def on_output(out) -> None:
            state["n"] += sum(c.n_samples for c in out.eeg)
            for event in out.events:
                print("\r" + console.event_line(event) + _ERASE, flush=True)
            for window in out.windows:
                usable = window.accepted and all(
                    quality_label(q.score, cfg.quality, q.railed) in {"GOOD", "FAIR"}
                    for q in window.quality
                )
                recent.append((window.t_end, usable))
                while recent and recent[-1][0] - recent[0][0] > cfg.session.quality_settle_s:
                    recent.popleft()
                share = sum(1 for _, ok in recent if ok) / len(recent)
                now = time.time()
                if now - state["t"] < 0.25:
                    continue
                state["t"] = now
                mark = "OK " if share >= cfg.session.min_accepted_share else "LOW"
                print(
                    "\r" + console.status(window, cfg.quality, f"clean {share:4.0%} {mark}  ") + _ERASE,
                    end="",
                    flush=True,
                )

        try:
            runner.run(on_output, seconds=args.seconds)
        except KeyboardInterrupt:
            pass
        print(f"\n{state['n']} EEG samples read.")
    return 0


def _speak(text: str, enabled: bool) -> None:
    """Say a cue out loud, so it works with the wearer's eyes shut."""
    if not enabled or not shutil.which("say"):
        return
    try:
        subprocess.Popen(["say", text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


def _enter_pressed() -> bool:
    """Non-blocking check for Enter, so the wait loop keeps streaming."""
    if not sys.stdin.isatty():
        return False
    try:
        ready, _, _ = select.select([sys.stdin], [], [], 0)
    except (OSError, ValueError):
        return False
    if not ready:
        return False
    sys.stdin.readline()
    return True


def _hold_for_contact(runner: Runner, cfg: Config, timeout: float) -> bool:
    """Stream until every channel is usable, then return.

    Holding the connection open is also what stops the headset falling asleep -
    a Muse powers down when nothing is attached to it.
    """
    print("\nHolding the connection open (this keeps the headset awake).")
    print("Adjust until all four channels read G, then it starts on its own.")
    print("Press Enter to start anyway.\n")
    started = time.time()
    state = {"good_since": None, "ready": False, "skip": False}

    def on_output(out) -> None:
        for window in out.windows:
            ok = all(
                quality_label(q.score, cfg.quality, q.railed) in {"GOOD", "FAIR"}
                for q in window.quality
            )
            if ok:
                state["good_since"] = state["good_since"] or time.time()
                held = time.time() - state["good_since"]
                if held >= cfg.session.quality_settle_s:
                    state["ready"] = True
                prefix = f"  steady {held:4.1f}s  "
            else:
                state["good_since"] = None
                prefix = f"  {time.time() - started:5.1f}s  "
            print("\r" + console.status(window, cfg.quality, prefix) + _ERASE, end="", flush=True)
        if _enter_pressed():
            state["skip"] = True

    runner.run(on_output, seconds=timeout, until=lambda: state["ready"] or state["skip"])
    print()
    if state["skip"]:
        print("  Starting on your say-so (contact not settled).")
    elif state["ready"]:
        print("  Contact is good.")
    else:
        print("  Contact never settled - recording anyway so the data is not lost.")
    return bool(state["ready"])


def cmd_record(args: argparse.Namespace) -> int:
    cfg = load_config(args.config)
    directory = Path(args.out) if args.out else new_recording_dir(
        cfg.outputs.recorder.dir, args.label
    )
    # Build without a recorder: nothing is written while we wait for contact.
    args.record_dir = None
    cfg, runner = _setup(args)
    with runner:
        _banner(runner)
        if args.wait_quality:
            _hold_for_contact(runner, cfg, args.wait_timeout)
        runner.recorder = Recorder(directory)
        print(f"\nrecording {args.seconds:.0f}s - hold still")
        print(f"writing to {directory}\n")
        cues = (
            [(0.0, "eyes open"), (args.seconds / 2, "close your eyes"), (args.seconds, "done, open your eyes")]
            if args.cue
            else []
        )
        started = time.time()
        fired = {"n": 0}

        def on_output(out) -> None:
            elapsed = time.time() - started
            while fired["n"] < len(cues) and elapsed >= cues[fired["n"]][0]:
                text = cues[fired["n"]][1]
                fired["n"] += 1
                print(f"\r>>> {text.upper()} <<<".ljust(40) + _ERASE, flush=True)
                _speak(text, args.say)
            for window in out.windows:
                remaining = args.seconds - elapsed
                print(
                    "\r" + console.status(window, cfg.quality, f"{max(remaining, 0):5.1f}s  ") + _ERASE,
                    end="",
                    flush=True,
                )

        try:
            runner.run(on_output, seconds=args.seconds)
            # Fire any cue the loop did not reach (the last one lands on the deadline).
            while fired["n"] < len(cues):
                text = cues[fired["n"]][1]
                fired["n"] += 1
                print(f"\r>>> {text.upper()} <<<".ljust(40) + _ERASE, flush=True)
                _speak(text, args.say)
        except KeyboardInterrupt:
            print("\ninterrupted - keeping what was captured")
        assert runner.recorder is not None
        runner.recorder.write_meta(
            {
                "source": runner.source.name,
                "channels": list(runner.source.eeg_channels),
                "sample_rate": runner.source.eeg_sample_rate,
                "requested_seconds": args.seconds,
            }
        )
        counts = runner.recorder.counts
    print(f"\n\nsaved to {directory}")
    print("  " + "  ".join(f"{k}: {v}" for k, v in counts.items()))
    print(f"\nreplay it with:  crown replay {directory}")
    return 0


def cmd_replay(args: argparse.Namespace) -> int:
    args.source = "replay"
    cfg, runner = _setup(args)
    with runner:
        _banner(runner)
        windows = 0
        events = 0

        def on_output(out) -> None:
            nonlocal windows, events
            windows += len(out.windows)
            events += len(out.events)
            for event in out.events:
                print("\r" + console.event_line(event) + _ERASE, flush=True)
            for window in out.windows:
                print("\r" + console.status(window, cfg.quality) + _ERASE, end="", flush=True)

        runner.run(on_output)
        print(f"\n\nreplayed {windows} windows, {events} events, source exhausted.")
    return 0


def cmd_blinks(args: argparse.Namespace) -> int:
    """Live blink detector, and a per-wearer calibration for the seal gesture."""
    from crown.processing.blinks import BlinkConfig, BlinkStream, DoubleBlinkTracker, rate_verdict

    cfg = load_config(args.config)
    source = make_source(cfg, args.source, getattr(args, "path", None))
    runner = build_runner(cfg, source, osc=None if not args.no_osc else False)
    with runner:
        _banner(runner)
        try:
            stream = BlinkStream(source.eeg_channels, source.eeg_sample_rate, BlinkConfig())
        except ValueError as err:
            print(f"error: {err}")
            return 1

        if stream.mode == "reference-free":
            print(
                "\nBlinks are measured as forehead MINUS ear (AF7-TP9 and AF8-TP10), which cancels the\n"
                "shared reference electrode - so a blink reads the same whether the headset happens to\n"
                "show it on the forehead or on the ears. A blink must rise on BOTH sides together and\n"
                "match in shape (corr, sym); one-sided pops and head rotation are rejected.\n"
                "The columns L and R are those two differences; 'where' says which pair carries it.\n"
            )
        else:
            print(
                "\nA blink shows on AF7 and AF8 together, same sign, similar size - that is what\n"
                "distinguishes it from one noisy electrode. Each detection shows both channels,\n"
                "their correlation (corr), how evenly matched they are (sym) and a confidence.\n"
                "(No ear channels on this source, so reference shifts cannot be ruled out.)\n"
            )
        if args.calibrate:
            return _calibrate_blinks(runner, stream, args)
        if source.name == "replay" and not args.live:
            # Offline: analyse the whole recording at once. The streaming path trades
            # recall for bounded latency and in-order reporting, which a file does not
            # need - here accuracy and ordering both come free.
            return _blinks_offline(runner, source, args)

        lcol, rcol = ("L", "R") if stream.mode == "reference-free" else ("AF7", "AF8")
        print(f"{'time':>7}  {'kind':<10} {'amp':>5}      {'dur':>4}   {lcol:>5} {rcol:>5}   "
              f"{'corr':>5} {'sym':>4}  {'conf':>4}  where")
        print("-" * 86)
        started = time.time()
        last_status = [0.0]
        doubles = DoubleBlinkTracker()

        def on_output(out) -> None:
            for imu in out.imu:
                stream.push_imu(imu)
            for chunk in out.eeg:
                for b in stream.push(chunk.data, chunk.timestamps):
                    elapsed = b.t - stream.first_t
                    flag = "  <<< LONG" if b.kind == "long_blink" else ""
                    if doubles.push(b) is not None:
                        flag += "  <<< DOUBLE BLINK (seal gesture)"
                    print(
                        f"\r{elapsed:7.1f}  {b.kind:<10} {b.amplitude_uv:5.0f} uV  "
                        f"{b.duration_s * 1000:4.0f}ms  {b.left_uv:+5.0f} {b.right_uv:+5.0f}   "
                        f"{b.correlation:+5.2f} {b.symmetry:4.2f}  {b.confidence:4.2f}  {b.pattern}{flag}"
                        + _ERASE,
                        flush=True,
                    )
            for event in out.events:
                if event.kind == "clench":
                    print(f"\r{event.t - stream.first_t:7.1f}  {'clench':<10} "
                          f"x{event.magnitude:.1f} on the temporal channels" + _ERASE, flush=True)
            now = time.time()
            if out.windows and now - last_status[0] > 0.5:
                last_status[0] = now
                rate = stream.rate_per_minute(out.windows[-1].t_end)
                watch = ("AF7", "AF8", "TP9", "TP10") if stream.mode == "reference-free" else ("AF7", "AF8")
                q = "  ".join(
                    f"{c.channel}{'!' if c.railed else ''}"
                    for c in out.windows[-1].quality
                    if c.channel in watch
                )
                print(f"\r  {stream.count} blinks ({stream.long_count} long), "
                      f"{rate:.1f}/min   contact: {q}" + _ERASE, end="", flush=True)

        try:
            runner.run(on_output, seconds=args.seconds)
        except KeyboardInterrupt:
            pass
        print()
        elapsed = time.time() - started
        rate = stream.count / max(elapsed / 60.0, 1e-6)
        print(f"\n{stream.count} blinks in {elapsed:.0f}s ({stream.long_count} long), {rate:.1f}/min")
        print(f"  {rate_verdict(rate, stream.count)}")
        if stream.count == 0:
            print("  Nothing detected. Either the wearer did not blink, or the forehead/ear sensors")
            print("  are not making contact - run `crown check` to tell which.")
            if stream.rejections:
                top = sorted(stream.rejections.items(), key=lambda kv: -kv[1])[:3]
                print("  Candidates were rejected by: " + ", ".join(f"{k} ({v})" for k, v in top))
            return 1
    return 0


def _report_recall(detected: int, expected: int) -> None:
    """Compare the detector with a hand count - the one number that says whether it works.

    This is a COUNT comparison, not a match of individual blinks, so it cannot prove the
    detector caught the right ones: a false detection can hide a missed blink. It is still
    the first honest measurement of recall on a real eyelid, which until now did not exist.
    """
    if expected <= 0:
        return
    ratio = detected / expected
    print(f"\nRECALL vs your hand count: detected {detected} of {expected} ({ratio:.0%})")
    if detected > expected:
        print(f"  {detected - expected} MORE than you counted. Either you miscounted, or these are")
        print("  false detections - and false detections can hide missed blinks, so do not read")
        print("  this as better than 100%. Look at each detection's corr / front columns.")
    elif ratio >= 0.9:
        print("  Good: within 10% of your count.")
    elif ratio >= 0.7:
        print("  Weak: it is missing roughly one blink in "
              f"{round(1 / max(1 - ratio, 0.01))}. Check contact (`crown check`) and blink more firmly.")
    else:
        print("  Poor: it misses a lot. Do not rely on blinks as a trigger until this improves.")
        print("  Check contact first - a dead or loose sensor (forehead or behind an ear) looks exactly like this.")


def _blinks_offline(runner: Runner, source, args: argparse.Namespace) -> int:
    """One-shot analysis of a whole recording: every blink, in order."""
    import numpy as np

    from crown.processing.blinks import (
        BlinkConfig, detect_blinks, detect_blinks_reference_free, head_rotation_dps, rate_verdict,
    )

    cfg = BlinkConfig()
    names = ("AF7", "AF8", "TP9", "TP10")
    rows = {c: source.eeg_channels.index(c) for c in names if c in source.eeg_channels}
    if "AF7" not in rows or "AF8" not in rows:
        print("error: blink detection needs AF7 and AF8")
        return 1
    reference_free = cfg.reference_free and len(rows) == 4
    series: dict[str, list] = {c: [] for c in rows}
    stamps: list = []
    imu_t: list = []
    imu_g: list = []

    def collect(out) -> None:
        for chunk in out.eeg:
            for c, r in rows.items():
                series[c].append(chunk.data[r])
            stamps.append(chunk.timestamps)
        for chunk in out.imu:
            g = [i for i, c in enumerate(chunk.channels) if c.startswith("gyro")]
            if len(g) == 3:
                imu_t.append(chunk.timestamps)
                imu_g.append(chunk.data[g])

    runner.run(collect)
    if not stamps:
        print("no data in that recording")
        return 1
    x = {c: np.concatenate(v) for c, v in series.items()}
    t = np.concatenate(stamps)
    fs = source.eeg_sample_rate
    span = float(t[-1] - t[0])

    diag: dict[str, int] = {}
    motion = None
    if imu_t:
        motion = (np.concatenate(imu_t), head_rotation_dps(np.concatenate(imu_g, axis=1)))
    if reference_free:
        blinks = detect_blinks_reference_free(
            x["AF7"], x["AF8"], x["TP9"], x["TP10"], t, fs, cfg, motion=motion, diagnostics=diag)
        lcol, rcol = "L", "R"
        print(f"montage: forehead minus ear (reference-free)"
              + ("; head-rotation gate ON" if motion else "; no gyro in this recording, rotation gate OFF"))
    else:
        temp = None
        if "TP9" in x and "TP10" in x:
            temp = (x["TP9"] + x["TP10"]) / 2.0
        blinks = detect_blinks(x["AF7"], x["AF8"], t, fs, temporal=temp)
        lcol, rcol = "AF7", "AF8"
        print("montage: frontal only (no ear channels)")

    print(f"{'time':>7}  {'kind':<10} {'amp':>5}      {'dur':>4}   {lcol:>5} {rcol:>5}   "
          f"{'corr':>5} {'sym':>4} {'front':>6} {'gyro':>5}  {'conf':>4}  where")
    print("-" * 98)
    for b in blinks:
        flag = "  <<< LONG" if b.kind == "long_blink" else ""
        print(f"{b.t - t[0]:7.1f}  {b.kind:<10} {b.amplitude_uv:5.0f} uV  "
              f"{b.duration_s * 1000:4.0f}ms  {b.left_uv:+5.0f} {b.right_uv:+5.0f}   "
              f"{b.correlation:+5.2f} {b.symmetry:4.2f} {b.frontal_ratio:5.1f}x {b.motion_dps:5.1f}  "
              f"{b.confidence:4.2f}  {b.pattern}{flag}")
    rate = len(blinks) / max(span / 60.0, 1e-6)
    longs = sum(1 for b in blinks if b.kind == "long_blink")
    print(f"\n{len(blinks)} blinks over {span:.0f}s ({longs} long), {rate:.1f}/min")
    print(f"  {rate_verdict(rate, len(blinks))}")
    if diag:
        top = sorted(diag.items(), key=lambda kv: -kv[1])
        print("  candidates rejected: " + ", ".join(f"{k} {v}" for k, v in top))
    if getattr(args, "expect", None):
        _report_recall(len(blinks), args.expect)
    return 0 if blinks else 1


def _calibrate_blinks(runner: Runner, stream, args: argparse.Namespace) -> int:
    """Measure this wearer's own blinks and suggest thresholds from them."""
    import numpy as np

    collected: list = []

    def collect(out) -> None:
        for imu in out.imu:
            stream.push_imu(imu)
        for chunk in out.eeg:
            for b in stream.push(chunk.data, chunk.timestamps):
                collected.append(b)
                print(f"\r    blink {len(collected):>2}: {b.amplitude_uv:5.0f} uV  "
                      f"{b.duration_s * 1000:4.0f} ms  corr {b.correlation:+.2f}" + _ERASE, flush=True)

    print(f"Calibration: blink deliberately, about one per second, for {args.seconds:.0f}s.")
    print("Blink properly - a full, definite closure, one blink at a time.\n")
    _speak("blink now, one per second", args.say)
    runner.run(collect, seconds=args.seconds)
    print()
    if getattr(args, "expect", None):
        _report_recall(len(collected), args.expect)

    if len(collected) < 4:
        print(f"\nOnly {len(collected)} blinks detected - not enough to calibrate.")
        print("  Either the blinks were too gentle, or a forehead or ear sensor is not making good contact.")
        print("  Run `crown check` first, then try again with firmer, slower blinks.")
        return 1

    amps = np.array([b.amplitude_uv for b in collected])
    durs = np.array([b.duration_s for b in collected])
    corrs = np.array([b.correlation for b in collected])
    syms = np.array([b.symmetry for b in collected])
    noise = stream.noise

    print(f"\n{len(collected)} blinks measured")
    print(f"  amplitude   median {np.median(amps):5.0f} uV   range {amps.min():.0f}-{amps.max():.0f}")
    print(f"  duration    median {np.median(durs) * 1000:5.0f} ms   range "
          f"{durs.min() * 1000:.0f}-{durs.max() * 1000:.0f}")
    print(f"  correlation median {np.median(corrs):+5.2f}   symmetry median {np.median(syms):.2f}")
    if noise:
        print(f"  your resting noise: AF7 {noise[0]:.1f} uV, AF8 {noise[1]:.1f} uV "
              f"(blink is {np.median(amps) / max(noise[0], 0.1):.0f}x that)")

    # Half the smallest deliberate blink: catches real ones, clear of the noise floor.
    suggested_min = max(25.0, float(np.percentile(amps, 10)) * 0.5)
    print("\nNothing here changes the seal: that is the double-blink rule in software/crown/processing/blinks.py.")
    print("For config.yaml, under artefacts.blink, which only marks analysis windows that hold a blink:")
    print(f"    threshold_uv: {suggested_min:.0f}     # half your 10th-percentile blink")
    if np.median(corrs) < 0.85:
        print("\n  Warning: the left and right sides disagree in shape for most blinks. Check all four")
        print("  sensors are seated - the two on the forehead and the two behind the ears.")
    return 0


def cmd_eye(args: argparse.Namespace) -> int:
    """An animated eye that blinks when you blink (and, with --gaze, tries to follow your gaze)."""
    from crown.outputs.eye import run_eye

    cfg = load_config(args.config)
    source = make_source(cfg, args.source, getattr(args, "path", None))
    runner = build_runner(cfg, source, osc=None if not args.no_osc else False)
    with runner:
        _banner(runner)
        print(DISCLAIMER)
        print("\nBlinks are measured as forehead minus ear, which cancels the shared reference,")
        print("so all four sensors need contact: the two on the forehead and the two behind the ears.")
        if args.gaze or args.calibrate:
            print("Gaze is the DIFFERENCE between AF7 and AF8 - a weak signal on this electrode")
            print("geometry (a Muse measured 2.4 uV of swing against a 60 uV pass bar on")
            print("2026-10-21, so expect the ring below, not a direction). When the eye cannot")
            print("tell, it shows a hollow dashed ring, NOT a centred pupil: a centred eye")
            print("would be a claim, and a false one.\n")
        elif args.no_glance or not {"AF7", "AF8", "TP9", "TP10"} <= set(runner.source.eeg_channels):
            print("The eye closes when you blink and holds still otherwise. It does not follow")
            print("where you look: the Muse cannot show a held gaze.\n")
        else:
            print("The eye closes when you blink - as far as the blink is big - and flicks the way your")
            print("eyes move sideways, then drifts back to centre. It shows that your eyes MOVED, not")
            print("where they are: the Muse removes held gaze inside the headset (measured 2026-10-24).\n")
        if args.calibrate:
            from crown.outputs.eye import calibrate_gaze
            return calibrate_gaze(runner, cfg, say=args.say, reps=args.reps)
        log_path = None
        if args.record:
            # As `crown record`: nothing is written until contact is good. The raw signal
            # goes alongside eye.csv, so what the eye did can be checked against it.
            directory = new_recording_dir(cfg.outputs.recorder.dir, args.record)
            _hold_for_contact(runner, cfg, 180.0)
            runner.recorder = Recorder(directory)
            log_path = str(Path(directory) / "eye.csv")
            print(f"\nrecording to {directory}\n")
        code = run_eye(runner, cfg, seconds=args.seconds, show_debug=args.debug,
                       threshold_uv=args.threshold, horiz_sign=args.sign,
                       gaze=args.gaze, grab_dir=args.grab, log_path=log_path, glance=not args.no_glance)
        if args.record:
            runner.recorder.write_meta({
                "source": runner.source.name, "channels": list(runner.source.eeg_channels),
                "sample_rate": runner.source.eeg_sample_rate, "command": "eye",
            })
        return code


def cmd_plot(args: argparse.Namespace) -> int:
    from crown.outputs.plot import LivePlot

    cfg, runner = _setup(args)
    with runner:
        _banner(runner)
        plot = LivePlot(runner.source, cfg)
        try:
            runner.run(plot.update, seconds=args.seconds, until=lambda: plot.closed)
        except KeyboardInterrupt:
            pass
        finally:
            plot.close()
    return 0


def cmd_alpha_test(args: argparse.Namespace) -> int:
    from crown.alpha_test import run_alpha_test

    cfg, runner = _setup(args)
    with runner:
        _banner(runner)
        print(
            "\nEyes-closed alpha test: alternating "
            f"{args.block:.0f}s eyes open / {args.block:.0f}s eyes closed, "
            f"{args.cycles} times.\nSit still, dim lights help.\n"
        )
        result = run_alpha_test(
            runner,
            cfg,
            cycles=args.cycles,
            block_seconds=args.block,
            threshold_pct=args.threshold,
        )
    print(result.report())
    if args.json:
        Path(args.json).write_text(
            json.dumps(
                {
                    "posterior_change_pct": result.posterior_change_pct,
                    "p_value": result.p_value,
                    "per_channel_pct": result.per_channel_pct,
                    "passed": result.passed,
                },
                indent=2,
            )
        )
        print(f"wrote {args.json}")
    return 0 if result.passed else 2


def cmd_session(args: argparse.Namespace) -> int:
    from crown.session import Session

    cfg = load_config(args.config)
    if cfg.outputs.recorder.enabled and not args.no_record:
        args.record_dir = str(new_recording_dir(cfg.outputs.recorder.dir, "reading"))
    cfg, runner = _setup(args)
    with runner:
        _banner(runner)
        try:
            Session(runner, cfg).run()
        except KeyboardInterrupt:
            print("\ncancelled")
            return 1
        except RuntimeError as err:
            print(f"\nsession stopped: {err}")
            return 1
    return 0


# -------------------------------------------------------------------- parser


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="crown", description=__doc__)
    parser.add_argument("--version", action="version", version=f"crown {__version__}")
    parser.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p: argparse.ArgumentParser, source: bool = True) -> None:
        p.add_argument("--config", default=None, help="path to config.yaml")
        if source:
            p.add_argument(
                "--source",
                choices=["muse", "osc", "replay", "synthetic"],
                default=None,
                help="override the source in config.yaml",
            )
            p.add_argument("--no-osc", action="store_true", help="do not send OSC")

    p = sub.add_parser("doctor", help="check the install and the config")
    common(p, source=False)
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("scan", help="find nearby Muse headsets over BLE")
    common(p, source=False)
    p.add_argument("--seconds", type=float, default=8.0)
    p.set_defaults(func=cmd_scan)

    p = sub.add_parser("check", help="preflight: is the headset connected, worn and ready?")
    common(p)
    p.add_argument("--seconds", type=float, default=10.0, help="how long to judge contact over")
    p.add_argument("--scan-seconds", type=float, default=8.0)
    p.add_argument("--no-connect", action="store_true", help="stop after the scan")
    p.add_argument("--watch", action="store_true", help="keep re-checking while you adjust")
    p.add_argument("path", nargs="?", default=None, help="recording to check (with --source replay)")
    p.add_argument(
        "--wake-timeout",
        type=float,
        default=120.0,
        help="with --watch, keep scanning this long for a sleeping headset",
    )
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("stream", help="connect and print live quality and band powers")
    common(p)
    p.add_argument("--seconds", type=float, default=None, help="stop after this long")
    p.set_defaults(func=cmd_stream)

    p = sub.add_parser("record", help="record raw data to CSV")
    common(p)
    p.add_argument("--seconds", type=float, default=60.0)
    p.add_argument("--out", default=None, help="directory to write (default: data/recordings/<stamp>)")
    p.add_argument("--label", default="record")
    p.add_argument(
        "--wait-quality",
        action="store_true",
        help="hold the connection open until contact is good, then start (keeps the headset awake)",
    )
    p.add_argument("--wait-timeout", type=float, default=300.0, help="give up waiting after this long")
    p.add_argument("--cue", action="store_true", help="prompt eyes open, then eyes closed at the halfway point")
    p.add_argument("--say", action="store_true", help="speak the cues aloud (macOS `say`)")
    p.set_defaults(func=cmd_record)

    p = sub.add_parser("replay", help="replay a recording through the pipeline")
    common(p)
    p.add_argument("path", help="recording directory, or an eeg.csv")
    p.set_defaults(func=cmd_replay)

    p = sub.add_parser("blinks", help="live blink detector, and per-wearer calibration")
    common(p)
    p.add_argument("--seconds", type=float, default=None, help="stop after this long")
    p.add_argument("--calibrate", action="store_true", help="measure your own blinks, suggest thresholds")
    p.add_argument(
        "--live",
        action="store_true",
        help="on a recording, use the streaming detector instead of whole-file analysis",
    )
    p.add_argument("--say", action="store_true", help="speak the calibration cue aloud")
    p.add_argument("--expect", type=int, default=None,
                   help="how many blinks you actually made (hand count): reports recall against it")
    p.add_argument("path", nargs="?", default=None, help="recording to analyse (with --source replay)")
    p.set_defaults(func=cmd_blinks)

    p = sub.add_parser("eye", help="animated eye: blinks when you blink, flicks with your glances")
    common(p)
    p.add_argument("--seconds", type=float, default=None, help="close after this long")
    p.add_argument("--gaze", action="store_true",
                   help="old held-gaze tracker (cannot work on the Muse: it removes held levels)")
    p.add_argument("--no-glance", action="store_true", help="keep the iris still (blinks only)")
    p.add_argument("--grab", metavar="DIR", default=None,
                   help="save a frame at the darkest point of each blink, to check a run afterwards")
    p.add_argument("--record", metavar="LABEL", default=None,
                   help="wait for contact, then record the signal plus eye.csv (when the lid closed)")
    p.add_argument("--debug", action="store_true", help="show the raw EOG numbers")
    p.add_argument("--calibrate", action="store_true",
                   help="measure whether gaze works on you at all, and get the thresholds")
    p.add_argument("--say", action="store_true", help="speak the calibration cues aloud")
    p.add_argument("--reps", type=int, default=6, help="calibration rounds")
    p.add_argument("--threshold", type=float, default=None, help="HORIZ uV for a direction call")
    p.add_argument("--sign", type=float, default=None, help="+1 or -1, from calibration")
    p.add_argument("path", nargs="?", default=None, help="recording to replay (with --source replay)")
    p.set_defaults(func=cmd_eye)

    p = sub.add_parser("plot", help="live plot of raw EEG and band powers")
    common(p)
    p.add_argument("--seconds", type=float, default=None)
    p.add_argument("path", nargs="?", default=None, help="recording to replay (with --source replay)")
    p.set_defaults(func=cmd_plot)

    p = sub.add_parser("alpha-test", help="eyes-open / eyes-closed validation")
    common(p)
    p.add_argument("--cycles", type=int, default=3)
    p.add_argument("--block", type=float, default=10.0, help="seconds per block")
    p.add_argument("--threshold", type=float, default=20.0, help="pass threshold, percent")
    p.add_argument("--json", default=None, help="also write the result to this file")
    p.set_defaults(func=cmd_alpha_test)

    p = sub.add_parser("session", help="full reading: baseline, reading, seal, card")
    common(p)
    p.add_argument("--no-record", action="store_true")
    p.add_argument("path", nargs="?", default=None, help="recording to replay (with --source replay)")
    p.set_defaults(func=cmd_session)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )
    try:
        return int(args.func(args))
    except FileNotFoundError as err:
        print(f"error: {err}")
        return 1
    except ValueError as err:
        print(f"error: {err}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
