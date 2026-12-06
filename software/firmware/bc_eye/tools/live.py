#!/usr/bin/env python3
"""Print per-channel RMS once a second, so you can press an electrode and watch it move.

Why this exists and `stream` does not do it: `stream <s>` prints one summary and stops.
Pressing a pad is a before/after test, so it needs a repeating readout you can watch while
your hands are on the band. Why termios and not pyserial: ../../swd_flasher/docs/handoff.md.

    python3 software/utilities/live.py [port] [seconds-per-sample]
"""
import fcntl, glob, os, re, struct, sys, termios, time

# The board lands on a different usbmodem number on each USB socket, so find it rather than
# hard-coding one and failing with ENOENT the next time it is plugged in somewhere else.
PORT = (sys.argv[1] if len(sys.argv) > 1
        else next(iter(sorted(glob.glob("/dev/cu.usbmodem*"))), "/dev/cu.usbmodem101"))
SECS = sys.argv[2] if len(sys.argv) > 2 else "1"
ROW = re.compile(rb"CH(\d) +(\S+) +gain +(\d+) +RMS +([\d.]+) +uV")
TIOCMSET, DTR, RTS = 0x8004746D, 0x002, 0x004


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
    # A USB CDC device stays mute until the host asserts DTR.
    fcntl.ioctl(fd, TIOCMSET, struct.pack("I", DTR | RTS))
    time.sleep(0.3)
    return fd


def sample(fd):
    while True:                                  # drain whatever is already waiting
        try:
            if not os.read(fd, 4096):
                break
        except OSError:
            break
    os.write(fd, b"stream " + SECS.encode() + b"\n")
    buf, names, vals = b"", {}, {}
    deadline = time.time() + float(SECS) + 4
    while time.time() < deadline:
        try:
            buf += os.read(fd, 4096)
        except OSError:
            time.sleep(0.02)
        for m in ROW.finditer(buf):
            n = int(m.group(1))
            names[n] = m.group(2).decode()
            vals[n] = float(m.group(4))
        if len(vals) >= 8:
            break
    return names, vals


fd = open_port()
shown = 0
print(f"{PORT} at {SECS} s a sample. Press an electrode and watch its column. Ctrl-C to stop.\n")
while True:
    names, vals = sample(fd)
    if not vals:
        print("no reply - is the plain bc_eye build on, and ACT_EN low?")
        continue
    cols = sorted(vals)
    if shown % 20 == 0:
        print("         " + "".join(f"{names[i]:>9}" for i in cols))
    print(time.strftime("%H:%M:%S ") + "".join(f"{vals[i]:>9.0f}" for i in cols))
    shown += 1
