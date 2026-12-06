#!/usr/bin/env python3
"""Say in words what each ADS1299 channel is doing, once a second, and shout when one moves.

Why not just read `stream`: its columns need interpreting. This reads the `ac` one - RMS
with the mean removed, so a channel's fixed ADC offset is not counted as noise. This prints both the uV and that channel's
share of its own full scale (4.5 V / gain), and names the state, so pressing a pad is a test
you read at a glance rather than arithmetic you do in your head.

The bands are in uV, not percent, because what counts as good is set by the biosignal and
not by the converter: scalp EEG is tens of uV, EOG a few hundred. An earlier version banded
on percent of full scale and labelled 281 uV "almost nothing, suspect a short" - which is
the opposite of the truth. Percent is shown, but only as the secondary number.

It is deliberately the UNFILTERED view - no notch, no band-pass. That is what makes it a
wiring test. For a biosignal you want the filtered path: `read` then `blinks`.

    python3 software/utilities/watch.py [port] [seconds-per-sample]
"""
import fcntl, glob, os, re, struct, sys, termios, time

PORT = (sys.argv[1] if len(sys.argv) > 1
        else next(iter(sorted(glob.glob("/dev/cu.usbmodem*"))), "/dev/cu.usbmodem101"))
SECS = sys.argv[2] if len(sys.argv) > 2 else "1"
ROW = re.compile(rb"CH(\d) +(\S+) +gain +(\d+) +RMS +[\d.]+ +uV +ac +([\d.]+) +uV")
TIOCMSET, DTR, RTS = 0x8004746D, 0x002, 0x004

MOVED = 0.25             # a change of this ratio or more is "that did something"

# These band the MEAN-REMOVED figure, `stream`'s `ac` column, not the plain RMS. Every
# channel on this board carries a fixed -174 uV ADC offset, so a clean, well-contacted
# channel read 173 uV plain and got called "mains above the signal" when its real AC
# content was 0.95 uV. README.md, "And it settles the 171 uV, which was not pickup".
#
# With the mean removed the order INVERTS: an open pin is the noisy one, because a
# floating input wanders over volts, while a shorted one sits at the amplifier's floor.
# Ordered worst-to-best. The first row whose floor the reading clears wins.
STATES = [
    ( 10_000, "OPEN",   "floating input - wandering volts, no electrode on this pin"),
    (  1_000, "loose",  "barely connected, drifting badly"),
    (    200, "noisy",  "connected, but the contact is poor"),
    (     10, "SIGNAL", "biosignal range - a blink or glance shows here"),
    (      2, "quiet",  "good contact, little activity right now"),
    (      0, "floor",  "the amplifier's own noise floor - shorted, or no source"),
]


def open_port():
    fd = os.open(PORT, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    a = termios.tcgetattr(fd)
    a[0] = a[1] = a[3] = 0
    a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    a[4] = a[5] = termios.B115200
    a[6] = list(a[6])
    a[6][termios.VMIN] = 0
    a[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, a)
    fcntl.ioctl(fd, TIOCMSET, struct.pack("I", DTR | RTS))   # CDC is mute until DTR
    time.sleep(0.3)
    return fd


def sample(fd):
    while True:
        try:
            if not os.read(fd, 4096):
                break
        except OSError:
            break
    os.write(fd, b"stream " + SECS.encode() + b"\n")
    buf, out = b"", {}
    deadline = time.time() + float(SECS) + 4
    while time.time() < deadline:
        try:
            buf += os.read(fd, 4096)
        except OSError:
            time.sleep(0.02)
        for m in ROW.finditer(buf):
            gain = int(m.group(3))
            uv = float(m.group(4))
            out[int(m.group(1))] = (m.group(2).decode(), uv, uv / (4_500_000.0 / gain) * 100.0)
        if len(out) >= 8:
            break
    return out


def state(uv):
    for floor, name, why in STATES:
        if uv >= floor:
            return name, why
    return STATES[-1][1], STATES[-1][2]


fd = open_port()
print(f"{PORT}, {SECS} s a sample, unfiltered. Ctrl-C to stop.")
print("Bands are mean-removed uV: EEG tens, EOG hundreds, a floating pin thousands.\n")
prev = {}
while True:
    now = sample(fd)
    if not now:
        print("no reply - is the plain bc_eye build on, and ACT_EN low?")
        continue
    print(time.strftime("  %H:%M:%S"))
    for ch in sorted(now):
        name, uv, pct = now[ch]
        if name == "CH8":
            continue                                  # powered down by design
        label, why = state(uv)
        was = prev.get(ch)
        flag = ""
        if was and was > 0 and abs(uv - was) / was >= MOVED:
            flag = f"   <-- MOVED from {was:,.0f}"
        print(f"    CH{ch} {name:<6} {uv:>9,.0f} uV  {pct:6.3f}% FS  {label:<8} {why}{flag}")
    prev = {ch: v[1] for ch, v in now.items()}
    print()
