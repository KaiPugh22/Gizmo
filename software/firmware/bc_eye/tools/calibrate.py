#!/usr/bin/env python3
"""Calibrate BC-EYE end to end, and leave the result on the board.

This is the thing behind "BC-EYE Calibrate.app". One run: it finds the board, checks the
electrodes are actually making contact, records two labelled captures, fits the
per-placement thresholds from them, writes them into the board's flash and reads them
back to prove they took.

Why it has to end on the BOARD and not in a file on the laptop: the crown runs off a
power bank. Whatever it needs in order to know a blink from a closure has to be in its
own flash before the laptop goes away. See src/calibration.h.

When it has to be re-run: not every time the crown comes off. The closure thresholds
are fitted over EVERY labelled capture on record, not the newest alone, and a set fitted
that way holds on a seat it never saw - docs/seat-check.md has the held-out numbers.
After putting it back on, run tools/seat.py (twenty seconds, no cues). Run this when
that says the seat is new, or after a hardware change, and the capture it records joins
the rest.

Run from software/firmware/bc_eye:

    .venv/bin/python3 tools/calibrate.py              record, fit, confirm, write
    .venv/bin/python3 tools/calibrate.py --quick      shorter captures (3 reps, 40 s of camera)
    .venv/bin/python3 tools/calibrate.py --no-camera  skip the webcam: closure only, no blink fit
    .venv/bin/python3 tools/calibrate.py --fit-only   re-fit the captures on record, do not record
    .venv/bin/python3 tools/calibrate.py --newest-only  fit the newest capture alone, as it used to
    .venv/bin/python3 tools/calibrate.py --since 20261211  leave older captures out of the fit
    .venv/bin/python3 tools/calibrate.py --read       just print what the board currently holds
    .venv/bin/python3 tools/calibrate.py --reset      put the board back on compiled defaults
    .venv/bin/python3 tools/calibrate.py --yes        do not ask before writing
"""

import glob
import json
import math
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fit as fitmod  # noqa: E402  - after the path insert, deliberately
import seat  # noqa: E402


# ------------------------------------------------------------------ board link

def open_board(required=True):
    """Open the board's USB serial port in raw mode."""
    import fcntl
    import struct
    import termios
    # BCEYE_PORT is for tools/fake_board.py, which replays a capture as the board.
    ports = ([os.environ["BCEYE_PORT"]] if os.environ.get("BCEYE_PORT")
             else sorted(glob.glob("/dev/cu.usbmodem*")))
    if not ports:
        if required:
            sys.exit("\n  No board on USB.\n"
                     "  Plug BC-EYE in with the data cable and run this again.\n")
        return None
    fd = os.open(ports[0], os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    a = termios.tcgetattr(fd)
    a[0] = a[1] = a[3] = 0
    a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    a[4] = a[5] = termios.B115200
    a[6] = list(a[6])
    a[6][termios.VMIN] = 0
    a[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, a)
    try:
        fcntl.ioctl(fd, 0x8004746D, struct.pack("I", 0x002 | 0x004))
    except OSError:
        pass                     # a pseudo-terminal has no modem lines to raise
    time.sleep(0.4)
    drain(fd, 0.3)
    return fd


def drain(fd, secs=1.0):
    out = b""
    end = time.time() + secs
    while time.time() < end:
        try:
            chunk = os.read(fd, 4096)
        except OSError:
            chunk = b""
        if chunk:
            out += chunk
        else:
            time.sleep(0.01)
    return out.decode("utf-8", "replace")


def ask(fd, line, secs=1.2):
    os.write(fd, (line + "\n").encode())
    return drain(fd, secs)


def read_board_cal(fd):
    """Parse `tune` into a dict, plus whether it came from flash."""
    text = ask(fd, "tune", 1.5)
    vals, from_flash = {}, "from flash" in text
    for row in text.splitlines():
        parts = row.strip().split()
        if len(parts) == 2:
            try:
                vals[parts[0]] = float(parts[1])
            except ValueError:
                pass
    return vals, from_flash


def write_board_cal(fd, values):
    """Set each field, save, then read back and compare. Returns the mismatches."""
    for key, val in values.items():
        reply = ask(fd, f"tune {key} {val:g}", 0.7)
        if "is not a field" in reply or "outside its range" in reply:
            print(f"  REFUSED  {key} = {val:g}")
            print(f"           {reply.strip().splitlines()[-1]}")
            return None
    save = ask(fd, "tune save", 2.0)
    if "saved" not in save or "FAILED" in save:
        print(f"  save failed: {save.strip()}")
        return None
    # Read back rather than trust the acknowledgement. The point of the whole exercise is
    # that these numbers are there after the laptop goes away, and the only evidence for
    # that is the board saying them back.
    back, from_flash = read_board_cal(fd)
    bad = []
    for key, val in values.items():
        got = back.get(key)
        if got is None or abs(got - val) > max(1e-3, abs(val) * 1e-4):
            bad.append((key, val, got))
    return {"mismatches": bad, "from_flash": from_flash, "read_back": back}


# ------------------------------------------------------------------ contact check

def contact_check(fd, tries=3, interactive=True):
    """Refuse to record against electrodes that are not connected.

    A capture costs two minutes of someone's attention. Spending that on a floating
    electrode and fitting thresholds to the result is worse than not running at all,
    because the numbers look plausible and go into flash.
    """
    for attempt in range(tries):
        bias = ask(fd, "bias", 1.5)
        pct = None
        for tok in bias.replace("%", " ").split():
            try:
                v = float(tok)
            except ValueError:
                continue
            if 0.0 <= v <= 100.0 and "%" in bias:
                pct = v
                break
        raw = ask(fd, "raw 4 0", 6.0)
        rows = []
        scales = None
        for line in raw.splitlines():
            if line.startswith("raw scale"):
                try:
                    scales = [float(x) for x in line.split()[2:]]
                except ValueError:
                    scales = None
            elif "," in line:
                f = line.split(",")
                if len(f) >= 9:
                    try:
                        rows.append([int(x) for x in f[1:9]])
                    except ValueError:
                        pass
        if len(rows) < 200:
            print(f"  no data from the board (attempt {attempt + 1}/{tries})")
            continue
        sc = scales or [0.134110] * 8
        import numpy as np
        uv = np.array(rows, dtype=np.float64) * np.array(sc)
        ok, report = [], []
        for ch in (0, 1):
            x = uv[:, ch]
            off = float(np.median(x))
            p2p = float(np.percentile(x, 97.5) - np.percentile(x, 2.5))
            railed = abs(off) > fitmod.RAILED_UV
            good = (not railed) and p2p < 1000.0
            ok.append(good)
            report.append(f"    CH{ch+1} ({'AF7' if ch == 0 else 'AF8'}): "
                          f"offset {off/1000:+7.1f} mV   swing {p2p:6.0f} uV   "
                          f"{'RAILED' if railed else ('ok' if good else 'noisy')}")
        print("\n".join(report))
        if pct is not None:
            print(f"    bias at {pct:.0f}% of swing"
                  + ("  - the loop is not holding the common mode" if pct > 40 else ""))
        if any(ok):
            return True
        if attempt < tries - 1:
            print("\n  Neither forehead electrode is usable. Re-wet the pads, press them")
            print("  down, check the reference clip.")
            if interactive:
                print("  Press Return to look again.")
                try:
                    input("  ")
                except EOFError:
                    return False
            else:
                # Driven by the GUI: there is no terminal to type into, so wait a fixed
                # moment and look again rather than blocking for ever on a prompt
                # nobody can see.
                print("  Looking again in 15 s...")
                time.sleep(15)
    return False


# ------------------------------------------------------------------ captures

def record_eyecal(reps, block_s):
    """Labelled OPEN/CLOSED blocks. The only ground truth for a closure."""
    import blink_capture as bc
    bc.BIAS_MASK[0] = 0x03  # CH1+CH2, matching EEG_MONTAGE_MASK in src/config.h
    fd = open_board()
    print(bc.send(fd, f"bias 0x{bc.BIAS_MASK[0]:02X}").strip().splitlines()[-1])
    path = bc.run_eyecal(fd, reps=reps, block_s=block_s)
    os.close(fd)
    return path


def record_gazecal(secs):
    """Webcam-aligned capture: eye aspect ratio for blinks, iris position for gaze."""
    before = set(glob.glob(os.path.join(fitmod.CAPTURE, "gazecal-*.csv")))
    env = dict(os.environ)
    rc = subprocess.call([sys.executable, os.path.join(HERE, "gazecal.py"), str(secs)],
                         cwd=os.path.dirname(HERE), env=env)
    after = set(glob.glob(os.path.join(fitmod.CAPTURE, "gazecal-*.csv")))
    new = [p for p in sorted(after - before) if "raw" not in os.path.basename(p)]
    if rc != 0 and not new:
        return None
    return new[-1] if new else None


# ------------------------------------------------------------------ reporting

ORDER = ["blink_band_lo_hz", "blink_band_hi_hz", "blink_k", "blink_refractory_s",
         "eyes_rise_uv", "eyes_rise_max_uv", "eyes_plateau_uv", "eyes_hold_s",
         "eyes_quiet_uv", "gaze_step_uv", "gaze_leak_s", "gaze_full_uv",
         "frontal_primary"]


def show_diff(current, fitted):
    print("\n  what would change")
    any_change = False
    for key in ORDER:
        if key not in fitted:
            continue
        now = current.get(key)
        new = fitted[key]
        if now is not None and abs(now - new) <= max(1e-3, abs(new) * 1e-4):
            print(f"    {key:22s} {new:>8g}   unchanged")
            continue
        any_change = True
        label = f"{now:g}" if now is not None else "?"
        extra = ""
        if key == "frontal_primary":
            extra = f"   ({'AF7' if new < 0.5 else 'AF8'} leads)"
        print(f"    {key:22s} {label:>8s} -> {new:<8g}{extra}")
    missing = [k for k in ORDER if k not in fitted]
    if missing:
        print("\n  not fitted by this run, left as the board has it:")
        print("    " + ", ".join(missing))
    return any_change


def show_report(report):
    c = report.get("closure")
    if c and c.get("pooled"):
        print(f"\n  closure: {c['caught_share']*100:.0f}% caught and {c['false_total']} "
              f"false over {len(c['pool'])} channel-captures at {c['alignments']} "
              f"alignments, {c['latency_s']:.1f} s to fire, CH{c['channel']} leads")
        if c["false_total"]:
            print("           A FALSE FIRE DRAWS A CARD NOBODY ASKED FOR.")
    elif c:
        if c.get("note"):
            print(f"\n  {c['note']}")
        print(f"\n  closure: {c['hits']}/{c['of']} caught, {c['false']} false, "
              f"{c['latency_s']:.1f} s to fire, on CH{c['channel']}")
        if c["hits"] < c["of"]:
            print("           a miss means another attempt, not a wrong card")
        if c["false"]:
            print("           A FALSE FIRE DRAWS A CARD NOBODY ASKED FOR. "
                  "Consider re-recording.")
    b = report.get("blinks")
    if b:
        print(f"  blinks:  {b['recall']*100:.0f}% of the camera's {b['truth']} caught, "
              f"precision {b['precision']*100:.0f}%, F1 {b['f1']:.2f} "
              f"(you blink {b['rate_per_min']:.0f}/min)")
    g = report.get("gaze")
    if g and "skipped" in g:
        print(f"  gaze:    not fitted - {g['skipped']}")
    elif g:
        print(f"  gaze:    {g['sweeps']} sweeps, still {g['quiet_p90']:.0f} uV vs "
              f"moving {g['move_p25']:.0f} uV")


# ------------------------------------------------------------------ main

def _json_safe(obj):
    """Turn non-finite floats into null.

    json.dump happily writes a bare NaN, which is not valid JSON and which a strict
    parser rejects outright - so a single unfittable number (a mean latency over zero
    hits) made the whole fit file undecodable and the review step unreachable. Writing
    null instead keeps the rest of the file readable and shows as "?" in the UI.
    """
    if isinstance(obj, float) and not math.isfinite(obj):
        return None
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    return obj


def write_fit_file(path, values, report, current):
    with open(path, "w") as handle:
        json.dump(_json_safe({"values": values, "report": report, "current": current}),
                  handle, indent=2, allow_nan=False)


def main():
    argv = sys.argv[1:]
    KNOWN = {"--quick", "--no-camera", "--fit-only", "--read", "--reset", "--yes",
             "--fit-to", "--apply-from", "--newest-only", "--since"}
    for arg in argv:
        if arg.startswith("--") and arg.split("=", 1)[0] not in KNOWN:
            sys.exit(f"\n  Unknown option '{arg}'.\n  Known: "
                     + ", ".join(sorted(KNOWN)) + "\n")
    flags = {a for a in argv if a.startswith("--") and "=" not in a}
    quick = "--quick" in flags

    def value_of(name):
        for index, arg in enumerate(argv):
            if arg.startswith(name + "="):
                return arg.split("=", 1)[1]
            if arg == name:
                if index + 1 >= len(argv) or argv[index + 1].startswith("--"):
                    sys.exit(f"\n  {name} needs a value after it.\n")
                return argv[index + 1]
        return None

    fit_to = value_of("--fit-to")
    apply_from = value_of("--apply-from")
    since = value_of("--since")
    # No terminal to prompt at when a GUI is driving: these two modes never ask.
    interactive = not (fit_to or apply_from)
    os.chdir(os.path.dirname(HERE))

    if apply_from:
        with open(apply_from) as handle:
            saved = json.load(handle)
        values = saved.get("values") or {}
        if not values:
            sys.exit("\n  That fit file has no values in it.\n")
        fd = open_board()
        current, _ = read_board_cal(fd)
        show_diff(current, values)
        print("\n  writing...")
        result = write_board_cal(fd, values)
        os.close(fd)
        if result is None:
            sys.exit("\n  WRITE FAILED. The board is on whatever it had before.\n")
        if result["mismatches"]:
            print("\n  WROTE, BUT THE BOARD READ BACK SOMETHING ELSE:")
            for key, want, got in result["mismatches"]:
                print(f"    {key}: asked {want:g}, board says "
                      f"{'nothing' if got is None else f'{got:g}'}")
            sys.exit(1)
        print(f"  saved and read back, {len(values)} fields, "
              f"{'from flash' if result['from_flash'] else 'NOT marked as from flash'}")
        print("\n  Done. It survives a power cycle.\n")
        return

    print("\n  BC-EYE calibration")
    print("  " + "-" * 60)

    if "--read" in flags:
        fd = open_board()
        vals, from_flash = read_board_cal(fd)
        os.close(fd)
        print(f"\n  the board holds {'a SAVED set' if from_flash else 'COMPILED DEFAULTS'}")
        for key in ORDER:
            if key in vals:
                print(f"    {key:22s} {vals[key]:g}")
        return

    if "--reset" in flags:
        fd = open_board()
        print(ask(fd, "tune reset", 2.0).strip())
        os.close(fd)
        return

    eyecal = gazecal = None
    if "--fit-only" in flags:
        pool = fitmod.eyecal_pool(since)
        eyecal = pool[-1] if pool else None
        gazecal = fitmod.newest_gazecal()
        if not eyecal and not gazecal:
            sys.exit(f"  no captures in {fitmod.CAPTURE} to fit. Run without --fit-only.")
        print(f"  re-fitting existing captures, recording nothing")
    else:
        fd = open_board()
        print("\n  1/4  contact")
        if not contact_check(fd, interactive=interactive):
            os.close(fd)
            sys.exit("\n  Giving up: no usable forehead electrode. Nothing was recorded\n"
                     "  and nothing on the board was changed.\n")
        os.close(fd)

        reps, block_s = (3, 10) if quick else (5, 12)
        print(f"\n  2/4  eye closure - {reps} x ({block_s} s open, {block_s} s closed)")
        print("       Follow the voice. Blink normally during OPEN.")
        eyecal = record_eyecal(reps, block_s)

        if "--no-camera" in flags:
            print("\n  3/4  webcam - skipped (--no-camera), so blinks are NOT fitted")
        else:
            secs = 40 if quick else 60
            print(f"\n  3/4  webcam - {secs} s. Blink normally, and look deliberately")
            print("       left and right a few times.")
            gazecal = record_gazecal(secs)
            if not gazecal:
                print("       the webcam capture failed - carrying on with closure only")

    print("\n  4/4  fitting")
    # Every capture on record together, the one just recorded included: a set fitted on
    # one capture does not survive the next seat. docs/seat-check.md.
    pool = [] if "--newest-only" in flags else fitmod.eyecal_pool(since)
    if eyecal and pool and eyecal not in pool:
        pool.append(eyecal)
    values, report = fitmod.fit_all(None if pool else eyecal, gazecal, verbose=True,
                                    pool=pool)
    show_report(report)

    def keep_anchor(current):
        # What a blink measures on these captures, for tools/seat.py to compare the next
        # seat with. Found with the blink settings the live detector will have: the
        # board's own, with anything this run fitted over the top. It describes the
        # captures, not the board, so it is written whether or not the fit is.
        cal = dict(current)
        cal.update(values)
        # The captures the fit actually used, so the anchor and the thresholds describe
        # the same seats.
        used = {row["capture"] for row in (report.get("closure") or {}).get("pool", [])}
        paths = ([p for p in pool if os.path.basename(p) in used] if used
                 else ([eyecal] if eyecal else []))
        anchor = seat.anchor_from(paths, cal)
        if anchor:
            seat.save_anchor(anchor)
            print(f"\n  seat anchor: a blink stands {anchor['blink_uv']:.0f} uV, "
                  f"{anchor['blink_rate_per_min']:.0f} a minute")

    if not values:
        sys.exit("\n  nothing could be fitted. The board was not changed.\n")

    if fit_to:
        fd = open_board()
        current, _ = read_board_cal(fd)
        os.close(fd)
        keep_anchor(current)
        show_diff(current, values)
        write_fit_file(fit_to, values, report, current)
        print(f"\n  Fitted, and written to {fit_to}.")
        print("  NOTHING was written to the board - that is a separate step.\n")
        return

    fd = open_board()
    current, from_flash = read_board_cal(fd)
    keep_anchor(current)
    changed = show_diff(current, values)
    if not changed:
        print("\n  The board already holds this. Nothing to write.")
        os.close(fd)
        return

    if "--yes" not in flags:
        print("\n  Write this to the board's flash? [Y/n] ", end="", flush=True)
        try:
            answer = input().strip().lower()
        except EOFError:
            answer = "n"
        if answer and not answer.startswith("y"):
            print(f"  Left alone. The captures are in {fitmod.CAPTURE} if you want to re-fit.")
            os.close(fd)
            return

    print("\n  writing...")
    result = write_board_cal(fd, values)
    os.close(fd)
    if result is None:
        sys.exit("\n  WRITE FAILED. The board is on whatever it had before.\n")
    if result["mismatches"]:
        print("\n  WROTE, BUT THE BOARD READ BACK SOMETHING ELSE:")
        for key, want, got in result["mismatches"]:
            print(f"    {key}: asked {want:g}, board says "
                  f"{'nothing' if got is None else f'{got:g}'}")
        sys.exit(1)
    print(f"  saved and read back, {len(values)} fields, "
          f"{'from flash' if result['from_flash'] else 'NOT marked as from flash'}")
    print("\n  Done. It survives a power cycle, so the crown can run off the power bank.")
    print("  After the crown comes off and goes back on: tools/seat.py, twenty seconds.\n")


if __name__ == "__main__":
    main()
