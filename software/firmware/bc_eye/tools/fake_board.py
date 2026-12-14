#!/usr/bin/env python3
"""A stand-in for the board, so the host tools can be run with nothing plugged in.

Opens a pseudo-terminal and answers `tune`, `bias` and `raw` the way the console does,
streaming a recorded eyecal capture at its real rate where the ADS1299 would be. The
tools cannot tell: they open the device this prints and carry on.

    .venv/bin/python3 tools/fake_board.py <eyecal.csv>
    BCEYE_PORT=<the path it printed> .venv/bin/python3 tools/sim.py 120 --json

Every `raw` starts the capture again from its beginning (or from --at <seconds>), so the
tool's clock and the capture's labels line up. `tune <key> <value>` and `tune save` are
kept in memory, so calibrate.py's write and read-back can be exercised too.

It exists because sim.py's detector lives inside its serial loop and had no way to be
run against a recording. It is a test rig, not a simulator of the electronics.
"""
import os
import pty
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import fit as fitmod  # noqa: E402

SCALE = 0.134110
# src/calibration.cpp, CAL_DEFAULTS.
CAL = {"blink_band_lo_hz": 3.0, "blink_band_hi_hz": 10.0, "blink_k": 3.5,
       "blink_refractory_s": 1.0, "eyes_rise_uv": 300.0, "eyes_rise_max_uv": 2500.0,
       "eyes_plateau_uv": 200.0, "eyes_hold_s": 3.0, "eyes_quiet_uv": 185.0,
       "gaze_step_uv": 120.0, "gaze_leak_s": 4.0, "gaze_full_uv": 340.0,
       "frontal_primary": 1.0}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    at = 0.0
    if "--at" in sys.argv:
        at = float(sys.argv[sys.argv.index("--at") + 1])
        args = [a for a in args if a != sys.argv[sys.argv.index("--at") + 1]]
    t, chans, _, fs = fitmod.load_eyecal(args[0], need_all=False)
    counts = np.rint(np.nan_to_num(chans[int(at * fs):]) / SCALE).astype(np.int64)

    master, slave = pty.openpty()
    print(os.ttyname(slave), flush=True)
    os.set_blocking(master, False)
    cal, saved = dict(CAL), False

    def send(text):
        data = text.encode()
        while data:
            try:
                data = data[os.write(master, data):]
            except BlockingIOError:
                time.sleep(0.001)   # the reader is behind; the real board waits too

    def stream(seconds):
        send(f"raw begin ch=0 gain=24 rate={fs:.0f} uv_per_count={SCALE:.6f}\n")
        send("raw scale" + "".join(f" {SCALE:.6f}" for _ in range(8)) + "\n")
        total = min(int(seconds * fs), counts.shape[0])
        t0, sent = time.time(), 0
        while sent < total:
            due = min(total, int((time.time() - t0) * fs))
            if due > sent:
                send("".join(f"{int(i * 1e6 / fs)}," + ",".join(str(v) for v in counts[i])
                             + "\n" for i in range(sent, due)))
                sent = due
            else:
                time.sleep(0.002)
        send(f"raw end n={sent}\n")

    buf = b""
    while True:
        try:
            chunk = os.read(master, 4096)
        except BlockingIOError:
            chunk = b""
        except OSError:
            chunk = b""             # nobody has the other end open yet
        if not chunk:
            time.sleep(0.005)
            continue
        buf += chunk
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            words = line.decode("utf-8", "replace").strip().split()
            if not words:
                continue
            if words[0] == "tune" and len(words) == 1:
                send(f"cal: {'from flash' if saved else 'compiled defaults'}\n")
                send("".join(f"  {k} {v:.4f}\n" for k, v in cal.items()))
            elif words[0] == "tune" and words[1] == "save":
                saved = True
                send("tune: saved - survives a power cycle\n")
            elif words[0] == "tune" and words[1] == "reset":
                cal, saved = dict(CAL), False
                send("cal: back to compiled defaults, saved copy removed\n")
            elif words[0] == "tune" and len(words) == 3 and words[1] in cal:
                cal[words[1]] = float(words[2])
                send(f"tune: {words[1]} = {cal[words[1]]:.4f} (live only - `tune save` "
                     f"to keep it)\n")
            elif words[0] == "tune":
                send(f"tune: '{words[1]}' is not a field, or the value is outside its range\n")
            elif words[0] == "bias":
                send("bias: BIASOUT +12.0 mV, 4 % of its +/-300 mV swing - IN CONTROL\n")
            elif words[0] == "raw":
                stream(float(words[1]) if len(words) > 1 else 10.0)


if __name__ == "__main__":
    main()
