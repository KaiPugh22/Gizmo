#!/usr/bin/env python3
"""Sweep a servo group smoothly by streaming small steps at the bench console.

    python3 software/utilities/sweep.py /dev/cu.usbmodem101 eye 60 120
    python3 software/utilities/sweep.py /dev/cu.usbmodem101 eye 60 120 --step 3 --period 200 --cycles 3

`eye <angles>` commands a target and the servo slews there at its own rate; there is no
speed control in the firmware. Continuous motion therefore has to come from the host, as a
ramp of small targets. `actuators_move` refuses a move while one is in progress, and a move
counts as in progress for SERVO_MOVING_TAIL_MS (150 ms) after its last step, so --period
below about 180 ms starts collecting "busy" refusals. Those are printed, not hidden.

Needs no pyserial: see swd_flasher/docs/handoff.md for why, and for the termios reason that
`stty -f` cannot be used instead.
"""
import argparse, os, sys, termios, time


def open_port(dev):
    fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    a = termios.tcgetattr(fd)
    a[0] = a[1] = a[3] = 0
    a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    a[4] = a[5] = termios.B115200
    a[6] = list(a[6])
    a[6][termios.VMIN] = 0
    a[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, a)
    return fd


def drain(fd):
    out = b""
    while True:
        try:
            c = os.read(fd, 4096)
        except BlockingIOError:
            break
        if not c:
            break
        out += c
    return out.decode(errors="replace")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port")
    ap.add_argument("group", choices=["eye", "wing"])
    ap.add_argument("lo", type=int)
    ap.add_argument("hi", type=int)
    ap.add_argument("--which", type=int, default=1, help="which servo in the group, 1-based")
    ap.add_argument("--step", type=int, default=3)
    ap.add_argument("--period", type=int, default=200, help="ms between targets")
    ap.add_argument("--cycles", type=int, default=3)
    a = ap.parse_args()

    count = 2 if a.group == "wing" else 4
    fd = open_port(a.port)
    refusals = steps = 0
    try:
        time.sleep(0.3)
        drain(fd)
        angles = [90] * count
        ramp = list(range(a.lo, a.hi + 1, a.step))
        for _ in range(a.cycles):
            for ang in ramp + ramp[::-1]:
                angles[a.which - 1] = ang
                cmd = f"{a.group} " + " ".join(str(x) for x in angles)
                os.write(fd, (cmd + "\n").encode())
                steps += 1
                time.sleep(a.period / 1000.0)
                out = drain(fd)
                if "busy" in out or "refused" in out:
                    refusals += 1
                if "fault" in out.lower() or "sag" in out.lower():
                    sys.stdout.write(out)
                    sys.exit("\nstopped: the firmware reported a supply problem")
        # settle at centre
        angles[a.which - 1] = 90
        os.write(fd, (f"{a.group} " + " ".join(str(x) for x in angles) + "\n").encode())
        time.sleep(0.4)
        drain(fd)
        print(f"{steps} targets sent, {refusals} refused as busy "
              f"({a.period} ms apart, {a.step} deg steps)")
    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
