#!/usr/bin/env python3
"""Stream an Intel HEX file to the SWD flasher.

    python3 software/utilities/send_hex.py /dev/cu.usbserial-0001 \
        bootloader/feather_nrf52840_express_bootloader-0.9.2_s140_6.1.1.hex

Uses pyserial when it is installed and falls back to termios plus plain file I/O when it
is not, so it needs nothing beyond a stock Python on macOS. Why no dependency:
docs/handoff.md, "What is deliberately lean".

Open /dev/cu.* rather than /dev/tty.* - the cu device does not assert DTR, so opening it
will not reset the ESP in the middle of a transfer.
"""
import os, sys, termios, time

BAUD = termios.B115200


class RawPort:
    """Serial port as a plain file, configured through termios on the open fd.

    Not `stty -f`: that opens the device, applies the settings and closes it again, and the
    close puts the port back to its 9600 default before a byte is ever read.
    """

    def __init__(self, dev):
        self.fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        a = termios.tcgetattr(self.fd)
        a[0] = 0                                              # iflag
        a[1] = 0                                              # oflag
        a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL   # 8N1, ignore modem lines
        a[3] = 0                                              # lflag: raw, no echo
        a[4] = a[5] = BAUD
        a[6] = list(a[6])
        a[6][termios.VMIN] = 0
        a[6][termios.VTIME] = 0
        termios.tcsetattr(self.fd, termios.TCSANOW, a)

    def write(self, b):
        n = 0
        while n < len(b):                       # a non-blocking fd can short-write
            try:
                n += os.write(self.fd, b[n:])
            except BlockingIOError:
                time.sleep(0.002)

    def read_all(self):
        out = b""
        while True:
            try:
                chunk = os.read(self.fd, 4096)
            except BlockingIOError:
                break
            if not chunk:
                break
            out += chunk
        return out

    def close(self):
        os.close(self.fd)


def open_port(dev):
    try:
        import serial
    except ImportError:
        return RawPort(dev)

    class PySerialPort:
        def __init__(self, dev):
            self.s = serial.Serial(dev, BAUD, timeout=0)
        def write(self, b): self.s.write(b); self.s.flush()
        def read_all(self): return self.s.read(65536)
        def close(self): self.s.close()
    return PySerialPort(dev)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    dev, path = sys.argv[1], sys.argv[2]
    lines = [l.strip() for l in open(path) if l.strip().startswith(":")]
    print(f"{len(lines)} records from {os.path.basename(path)}")

    p = open_port(dev)
    try:
        time.sleep(0.4)
        p.read_all()
        p.write(b"p\n")
        time.sleep(0.6)
        sys.stdout.write(p.read_all().decode(errors="replace"))
        sys.stdout.flush()
        # Sliding window. The board acks each record with '>', and we never run more
        # than WINDOW records ahead of the acks, so the ESP's RX buffer cannot overflow
        # while a page flush stalls the reader. Pipelining keeps it fast; a strict
        # one-at-a-time handshake would pay the USB latency timer on every line.
        WINDOW = 32
        sent = acked = 0
        pending = ""
        for line in lines:
            p.write(line.encode() + b"\n")
            sent += 1
            while sent - acked > WINDOW:
                out = p.read_all().decode(errors="replace")
                if out:
                    acked += out.count(">")
                    pending += out.replace(">", "")
                    if pending:
                        sys.stdout.write(pending)
                        sys.stdout.flush()
                        pending = ""
                    if "ERROR" in out or "FAIL" in out:
                        sys.exit("\nstopped: the flasher reported a problem")
                else:
                    time.sleep(0.002)
        t0 = time.time()
        while time.time() - t0 < 30:
            out = p.read_all().decode(errors="replace")
            if out:
                sys.stdout.write(out.replace(">", ""))
                sys.stdout.flush()
                if "done:" in out:
                    break
            time.sleep(0.1)
        print()
    finally:
        p.close()


if __name__ == "__main__":
    main()
