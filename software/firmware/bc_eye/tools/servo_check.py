#!/usr/bin/env python3
"""Plug BC-EYE in, run this: every servo goes home, then each one is nudged and checked.

    python3 software/firmware/bc_eye/tools/servo_check.py
    python3 software/firmware/bc_eye/tools/servo_check.py --only eye      (or --only wings)
    python3 software/firmware/bc_eye/tools/servo_check.py --no-check      home only

Start it before or after plugging in: it waits for the board. Needs the bench build
(`bc_eye_debug`, the one with the console), not the crown build `bc_eye`.

What it does, all through the console's own commands, so every firmware limit and clamp
still applies:

1. `act on`, `oe on`, then home: `wings rest` (fans fold, swings out, limp), `eye centre`.
2. Each servo in turn wiggles from home and back, round and round until Ctrl-C, printing
   which one is moving (`--ask` instead does one pass and asks y/n after each). Hobby servos report no position, and one small servo's current dip is lost in
   the V5 noise, so your eyes are the check. The supply guard is still read after each one.
   Direction and plug order: the bench checks in REFERENCE.md, "The third eye as worn" and
   REFERENCE.md, "Wings: angles, limits and assembly".
3. Home again, `act off`.

The nudges stay inside what those bench checks already call safe with the directions and
plug order still unconfirmed: 4 deg from the eye's centres (lids toward closing), and 10 deg
from each wing servo's folded end toward its open end (the wing bench check creeps 9).

Stdlib only, and reuses flash.py's port handling.
"""

import argparse
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flash import drain, in_bootloader, open_console, ports  # noqa: E402

RANGE_STEP = 5  # deg a step for --range, the wing bench check's creep
EYE_NUDGE = 4    # deg; eye-orientation.md's bench check allows 5 from centre on any plug
WING_NUDGE = 10  # deg from folded, toward in / spread: big enough to see on a bare spline


class Board:
    def __init__(self, fd):
        self.fd = fd

    def ask(self, cmd, secs=0.6, until=None, timeout=8.0):
        """Send one console line; return what came back. With `until`, keep reading until it matches."""
        os.write(self.fd, (cmd + "\n").encode())
        text = drain(self.fd, secs)
        end = time.time() + timeout
        while until and not re.search(until, text) and time.time() < end:
            text += drain(self.fd, 0.2)
        return text

    def supply(self):
        """`v`: (V5 mV, fault name, lowest V5 since the last `v` or None). Also clears that lowest."""
        text = self.ask("v", until=r"fault \w+")
        m = re.search(r"V5 (\d+) mV .*fault ([\w ]+)", text)
        low = re.search(r"lowest V5 since the last `v` was (\d+) mV", text)
        if not m:
            return None, "no answer", None
        return int(m.group(1)), m.group(2).strip(), int(low.group(1)) if low else None

    def move(self, cmd):
        """A raw `eye`/`wing` move, retried while the last one is still finishing."""
        for _ in range(10):
            text = self.ask(cmd, secs=0.15, until=r"move: |eye: |wings?: ", timeout=2.0)
            if "refused" not in text:
                return text
            time.sleep(0.3)
        return text


def wait_for_board():
    if not ports():
        print("Waiting for BC-EYE on USB - plug it in.")
        while not ports():
            time.sleep(0.3)
    time.sleep(0.5)
    if in_bootloader():
        sys.exit("The UF2 bootloader is on USB, not the firmware. Flash `bc_eye` first (tools/flash.py).")
    fd = open_console()
    if fd is None:
        sys.exit("Found a port but could not open it. Close any `pio device monitor` and try again.")
    board = Board(fd)
    # The board does not answer until boot is done: VCAP1, the actuator hold-off, and the
    # boot's own homing of the wings and the eye. Ask until it does.
    print("Connected. Waiting for it to finish booting (it homes everything once on its own)...")
    deadline = time.time() + 25
    while time.time() < deadline:
        text = board.ask("ver", secs=1.0)
        m = re.search(r"ver: built (.+?) \|", text)
        if m:
            print(f"BC-EYE firmware built {m.group(1)}")
            return board
    sys.exit("No answer to `ver` in 25 s. Is the crown build `bc_eye` flashed (no console)? See REFERENCE.md, 'Flashing'.")


def eye_plugs(board):
    """[(plug 1-4, role name, centre, sign)] from `eye roles`, in plug order."""
    text = board.ask("eye roles", secs=0.8)
    plugs = []
    for m in re.finditer(r"\]\s+(.+?)\s+EYE_(\d) \(LED\d+, J22\.\d+\)\s+centre\s+(-?\d+)\s+sign\s+([+-]\d)\s+limits\s+(-?\d+)\.\.\s*(-?\d+)", text):
        plugs.append((int(m.group(2)), m.group(1).strip(), int(m.group(3)), int(m.group(4)),
                      int(m.group(5)), int(m.group(6))))
    return sorted(plugs)


def wing_servos(board):
    """[(name, folded, far end)] from `wings limits`, in the `wing` command's order: rs, ls, rf, lf."""
    text = board.ask("wings limits", secs=0.8)
    found = {}
    for m in re.finditer(r"\]\s+(right|left) (swing|fan)\s+(?:LED\d+|P0\.\d+ J18\.\d+)\s+folded\s+(\d+)\s+(?:in|spread\s+\d+\s+\(full)\s+(\d+)", text):
        found[(m.group(1), m.group(2))] = (int(m.group(3)), int(m.group(4)))
    order = [("right", "swing"), ("left", "swing"), ("right", "fan"), ("left", "fan")]
    if any(k not in found for k in order):
        return []
    return [(f"{side} {kind}", *found[(side, kind)]) for side, kind in order]


def home(board, eye=True, wings=True):
    if wings:
        for _ in range(8):  # refused while a move is still finishing, e.g. after a Ctrl-C mid-wiggle
            text = board.ask("wings rest", secs=0.3, until=r"wings: (at rest|refused|ACT_EN)", timeout=10)
            if "refused" not in text:
                break
            time.sleep(0.4)
        print("  wings:", "at rest (folded, swung out, limp)" if "at rest" in text else _last(text))
    if eye:
        text = board.move("eye centre")
        time.sleep(1.0)
        print("  eye:  ", "centred, lids open, limp" if "eye: look" in text else _last(text))


def _last(text):
    lines = [l for l in text.strip().splitlines() if l.strip()]
    return lines[-1] if lines else "(no answer)"


def nudge_test(board, label, out_cmd, back_cmd, _unused=None):
    """Wiggle one servo twice, then ask whether it moved. The board cannot tell: a small servo's
    current dip is inside the V5 noise (2026-12-13, 32-67 mV moving vs 41 mV idle)."""
    for _ in range(2):
        t_out = board.move(out_cmd)
        if "ACT_EN is low" in t_out or "refused" in t_out:
            return label, f"move not accepted: {_last(t_out)}"
        time.sleep(0.5)
        board.move(back_cmd)
        time.sleep(0.5)
    _, fault, _ = board.supply()
    if fault != "none":
        return label, f"SUPPLY FAULT '{fault}' - the rail was cut; see `v`"
    if not sys.stdin.isatty():
        return label, "wiggled - watch it"
    answer = input(f"    did {label} wiggle? [y/n] ").strip().lower()
    return label, "ok - moved" if answer.startswith("y") else "DID NOT MOVE - check the plug and its VACT/GND pins"


def hunt(board, tests):
    """Wiggle every servo in turn, over and over, until Ctrl-C. The rail stays on the whole time, so
    it is also when to put a meter on J22: pin 3 to pin 5 should read about 5 V."""
    print("Wiggling every servo in turn, round and round. Ctrl-C to stop.")
    print("Rail is on: J22 pin 3 (or 4, 9) to pin 5 (or 6, 11) should read about 5 V on a meter.")
    try:
        while True:
            for label, out_cmd, back_cmd in tests:
                print(f"  now wiggling: {label}", flush=True)
                for _ in range(3):
                    for cmd in (out_cmd, back_cmd):
                        reply = board.move(cmd)
                        if "started" not in reply:
                            print(f"    `{cmd}` -> {_last(reply)}")
                        time.sleep(0.4)
            _, fault, _ = board.supply()
            if fault != "none":
                print(f"SUPPLY FAULT '{fault}' - the rail was cut. Power-cycle the board and run again.")
                return
    except KeyboardInterrupt:
        pass


def full_range(board, servos, step=None, dwell=0.5):
    """Creep each servo end to end and back, RANGE_STEP deg at a time, round and round until Ctrl-C.
    servos: [(label, command, angles of the servos before it, home, end_a, end_b)]."""
    how = "end to end" if step else f"{RANGE_STEP} deg a step"
    print(f"Taking each servo through its whole range, {how}. Ctrl-C to stop.")
    try:
        while True:
            for label, cmd, before, home_deg, end_a, end_b in servos:
                print(f"  now: {label}, {home_deg} -> {end_a} -> {end_b} -> {home_deg}", flush=True)
                pos = home_deg
                for target in (end_a, end_b, home_deg):
                    size = step or RANGE_STEP
                    while pos != target:
                        pos = target if abs(target - pos) <= size else pos + (size if target > pos else -size)
                        reply = board.move(" ".join([cmd, *map(str, before), str(pos)]))
                        if "started" not in reply:
                            print(f"    {pos}: {_last(reply)}")
                        time.sleep(0.2)
                    time.sleep(dwell)
            _, fault, _ = board.supply()
            if fault != "none":
                print(f"SUPPLY FAULT '{fault}' - the rail was cut. Power-cycle the board and run again.")
                return
    except KeyboardInterrupt:
        pass


def legacy(board, do_eye, do_wings, no_check):
    def home_90():
        if do_wings:
            print("  wings:", _last(board.move("wing 90 90")))
            time.sleep(1.0)
        if do_eye:
            print("  eye:  ", _last(board.move("eye 90 90 90 90")))
            time.sleep(1.0)

    print("Homing")
    home_90()
    results = []
    if not no_check:
        print("Wiggling each servo in turn - watch, and answer y/n")
        idle_dip = None
        tests = []
        if do_wings:
            tests += [("wing L  (LED3, J22.1)", "wing 95 90", "wing 90 90"),
                      ("wing R  (LED4, J22.2)", "wing 90 95", "wing 90 90")]
        if do_eye:
            for i, (led, pin) in enumerate([(0, 7), (1, 8), (2, 10), (9, 12)]):
                out = ["90"] * 4
                out[i] = str(90 + EYE_NUDGE)
                tests.append((f"EYE_{i + 1}   (LED{led}, J22.{pin})", "eye " + " ".join(out), "eye 90 90 90 90"))
        for label, out_cmd, back_cmd in tests:
            print(f"  {label}: {out_cmd} / {back_cmd}")
            results.append(nudge_test(board, label, out_cmd, back_cmd, idle_dip))
        print("Homing again")
        home_90()
    finish(board, results)


def finish(board, results):
    for _ in range(10):
        text = board.ask("act off", secs=0.4)
        if "ACT_EN low" in text:
            break
        time.sleep(0.3)
    print("Actuator rail off" if "ACT_EN low" in text else f"act off: {_last(text)}")
    if results:
        print("\nResult")
        width = max(len(r[0]) for r in results)
        for label, verdict in results:
            print(f"  {label:<{width}}  {verdict}")
        if not sys.stdin.isatty():
            os.close(board.fd)
            return
        bad = [r for r in results if not r[1].startswith("ok")]
        print(f"\n{len(results) - len(bad)}/{len(results)} servos moved."
              + ("" if not bad else " Check the plugs on the ones that did not."))
    os.close(board.fd)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", choices=["eye", "wings"], help="home and check just one group")
    ap.add_argument("--no-check", action="store_true", help="home only, no nudges")
    ap.add_argument("--range", action="store_true",
                    help="creep each servo end to end, round and round (wings; the eye only with --only eye)")
    ap.add_argument("--bare", action="store_true",
                    help="with --range: servos are off the mechanism, so jump end to end at full speed, eye included")
    ap.add_argument("--assemble", choices=["wings", "eye"],
                    help="hold one group stiff at the angles its gears/horns are fitted at, until Ctrl-C")
    ap.add_argument("--hold", action="store_true", help="hold the wing servos stiff at folded until Ctrl-C, to test the signal")
    ap.add_argument("--ask", action="store_true", help="one pass, asking y/n after each servo, instead of looping")
    a = ap.parse_args()
    do_eye = a.only in (None, "eye")
    do_wings = a.only in (None, "wings")

    board = wait_for_board()

    if "pca9685 ok" not in board.ask("id", secs=0.6):
        sys.exit("The servo driver (PCA9685, U22) did not initialise. Nothing can move: check I2C / U22.")
    v5, fault, _ = board.supply()
    print(f"V5 {v5} mV, fault {fault}")
    if fault != "none":
        sys.exit("The supply guard has latched a fault - power-cycle the board (or `reboot`) and run again.")

    print("Actuator rail on")
    for cmd, want in (("act on", "ACT_EN high"), ("oe on", "outputs enabled")):
        text = board.ask(cmd, secs=0.4)
        if want not in text:
            sys.exit(f"`{cmd}` refused: {_last(text)}")

    # Firmware older than 2026-12-10 has only raw `wing <l> <r>` and `eye <a> <b> <c> <d>`, no poses and no
    # limits: it would read `eye centre` as angle 0. On that, home is 90 everywhere and the nudges are raw.
    old = "eye roles" not in board.ask("?", secs=1.0)
    if old:
        print("Old firmware (no wing/eye poses): home is 90 on every servo. Reflash `bc_eye` for the real poses.")
        legacy(board, do_eye, do_wings, a.no_check)
        return

    if a.assemble == "eye":
        print("Holding the eye at its assembly angles - all four at their centres (90), lids at open rest -")
        print("  the angle the horns go on at (REFERENCE.md, 'The third eye as worn'). Re-sent twice a second, so the")
        print("  servos stay stiff while you fit them. Ctrl-C to stop.")
        try:
            while True:
                reply = board.move("eye centre")
                if "eye: look" not in reply:
                    print("  " + _last(reply))
                time.sleep(0.45)
        except KeyboardInterrupt:
            pass
        print()
        finish(board, [])
        return

    if a.hold or a.assemble == "wings":
        text = board.ask("wings assemble", secs=0.3, until=r"wings: (HELD|refused|ACT_EN)", timeout=10)
        print(_last(text))
        print("Holding the wing servos stiff at their assembly angles (folded: swings R 169 L 11,")
        print("  fans R 47 L 133 - REFERENCE.md, 'Wings: angles, limits and assembly'), pulses on, until Ctrl-C.")
        print("  A servo on pins 1/3/5 or 2/4/6 should now be STIFF: try turning its horn by hand.")
        print("  Meter, DC volts: J22 pin 1 to pin 5 about 0.1 V, pin 2 to pin 5 about 0.4 V (pulses, averaged).")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        print("\n" + _last(board.ask("wings release", secs=0.5)))
        finish(board, [])
        return

    print("Homing")
    home(board, eye=do_eye, wings=do_wings)

    tests = []
    if do_wings:
        servos = wing_servos(board)
        if not servos:
            print("  wings: could not read `wings limits` - skipped")
        folded = [s[1] for s in servos]
        where = {"right swing": "J22 pin 2", "left swing": "J22 pin 1",
                 "right fan": "J18 pin 9, grey", "left fan": "J18 pin 10, green"}
        for i, (name, fold, far) in enumerate(servos):
            step = WING_NUDGE if far > fold else -WING_NUDGE
            before = " ".join(str(f) for f in folded[:i])
            tests.append((f"wing {name} ({where[name]})", f"wing {before} {fold + step}".replace("  ", " "),
                          f"wing {before} {fold}".replace("  ", " ")))
    if do_eye:
        plugs = eye_plugs(board)
        if len(plugs) != 4:
            print("  eye: could not read `eye roles` - skipped")
            plugs = []
        centres = [p[2] for p in plugs]
        pins = {1: 7, 2: 8, 3: 10, 4: 12}
        for i, (plug, role, centre, sign, _lo, _hi) in enumerate(plugs):
            # Lids toward closing (worn -), the others toward worn +: the bench check's own direction.
            step = -sign * EYE_NUDGE if "lid" in role else sign * EYE_NUDGE
            before = " ".join(str(c) for c in centres[:i])
            tests.append((f"EYE_{plug} {role} (J22 pin {pins[plug]})", f"eye {before} {centre + step}".replace("  ", " "),
                          f"eye {before} {centre}".replace("  ", " ")))

    if a.range:
        servos = []
        if do_wings:
            ws = wing_servos(board)
            for i, (name, fold, far) in enumerate(ws):
                servos.append((f"wing {name} ({where[name]})", "wing", [w[1] for w in ws[:i]], fold, far, fold))
        if do_eye and (a.only == "eye" or a.bare):
            plugs = eye_plugs(board)
            for i, (plug, role, centre, sign, lo, hi) in enumerate(plugs):
                servos.append((f"EYE_{plug} {role} (J22 pin {pins[plug]})", "eye", [p[2] for p in plugs[:i]],
                               centre, lo, hi))
        full_range(board, servos, step=180 if a.bare else None, dwell=1.0 if a.bare else 0.5)
        print("\nHoming again")
        home(board, eye=do_eye, wings=do_wings)
        finish(board, [])
        return

    results = []
    if a.ask:
        print("Wiggling each servo in turn - watch, and answer y/n")
        for label, out_cmd, back_cmd in tests:
            print(f"  {label}: {out_cmd} / {back_cmd}")
            results.append(nudge_test(board, label, out_cmd, back_cmd))
        print("Homing again")
        home(board, eye=do_eye, wings=do_wings)
    elif not a.no_check and tests:
        hunt(board, tests)
        print("\nHoming again")
        home(board, eye=do_eye, wings=do_wings)

    finish(board, results)


if __name__ == "__main__":
    main()
