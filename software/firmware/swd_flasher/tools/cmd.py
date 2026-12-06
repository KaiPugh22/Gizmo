#!/usr/bin/env python3
"""Send one console command to the flasher and print what comes back.

    python3 software/utilities/cmd.py /dev/cu.usbserial-0001 i          # identify
    python3 software/utilities/cmd.py /dev/cu.usbserial-0001 "" 4       # just read, e.g. the banner

Exists so the flasher can be driven without an interactive monitor. NORESET=1 skips the
reset-on-open. Why no pyserial, and why termios rather than stty: docs/handoff.md.
"""
import fcntl, os, struct, sys, termios, time

BAUD = termios.B115200
# macOS modem-control ioctl. The DevKit wires RTS to EN through a transistor, so asserting
# then releasing RTS resets the board - which is how we catch a banner that only prints at
# boot, rather than waiting for one that already went past.
TIOCMSET = 0x8004746D
TIOCM_DTR, TIOCM_RTS = 0x002, 0x004


def configure(fd):
    """Raw 8N1 at 115200, on the already-open fd.

    Not `stty -f`: that opens the device, applies the settings and closes it again, and the
    close puts the port back to its 9600 default before we ever read a byte.
    """
    a = termios.tcgetattr(fd)
    a[0] = 0                                              # iflag: no input processing
    a[1] = 0                                              # oflag: no output processing
    a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL   # 8N1, ignore modem lines
    a[3] = 0                                              # lflag: non-canonical, no echo
    a[4] = a[5] = BAUD
    a[6] = list(a[6])
    a[6][termios.VMIN] = 0
    a[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, a)


def raise_dtr(fd):
    """A USB CDC device only transmits once the host asserts DTR.

    TinyUSB's `Serial` is falsy until then, so firmware that guards on it stays silent and
    the port looks dead. Real terminals assert DTR on open; this does the same. Harmless at
    115200 - it is a 1200-baud open that kicks an Adafruit nRF52 into its bootloader.
    """
    fcntl.ioctl(fd, TIOCMSET, struct.pack("I", TIOCM_DTR | TIOCM_RTS))
    time.sleep(0.3)


def reset(fd):
    fcntl.ioctl(fd, TIOCMSET, struct.pack("I", TIOCM_RTS))   # EN low
    time.sleep(0.12)
    fcntl.ioctl(fd, TIOCMSET, struct.pack("I", 0))           # release, let it run
    time.sleep(0.5)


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
    return out


def main():
    dev = sys.argv[1]
    cmd = sys.argv[2] if len(sys.argv) > 2 else ""
    wait = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
    fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    try:
        configure(fd)
        # usbmodem is a USB CDC device (the crown itself): assert DTR so it will talk.
        # usbserial is the ESP32 DevKit, where RTS is wired to EN and resets the board.
        if "usbmodem" in dev:
            raise_dtr(fd)
        elif os.environ.get("NORESET") != "1":
            reset(fd)
        if cmd:
            drain(fd)
            os.write(fd, (cmd + "\n").encode())
        t0 = time.time()
        while time.time() - t0 < wait:
            b = drain(fd)
            if b:
                sys.stdout.write(b.decode(errors="replace"))
                sys.stdout.flush()
            time.sleep(0.05)
        print()
    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
