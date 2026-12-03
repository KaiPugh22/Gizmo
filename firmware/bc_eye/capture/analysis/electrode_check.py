#!/usr/bin/env python3
"""
BC-EYE electrode health check  --  2 second test, numpy only.

WHY THIS TEST: the late-session (2026-12-02 16:18 / 16:22) collapse was NOT
broadband electrode noise. 95.4% / 100.0% of the ADDED noise power was the
50 Hz mains line plus its 100 Hz harmonic. A failing electrode raises the
contact impedance, common-mode rejection collapses, and mains appears on
every channel referenced to REF_BUS. So: measure the 50 Hz line directly.

DECISION RULE (absolute thresholds -- deliberately NOT adaptive, so the
threshold cannot creep onto the thing it is measuring):

    line = rms amplitude in 48.5-51.5 Hz, from non-overlapping 2 s Hann windows
    score = median(line) over the windows available

      score <  150 uV  -> GOOD
      150-1000 uV      -> SUSPECT   (usable, but notch residual will matter)
      score >= 1000 uV -> FAILING   (re-gel / reseat; data is not recoverable)

    CH7 (true bipolar, not referenced to REF_BUS) rejects ~8.6x of the ingress,
    so its thresholds are 60 / 400 uV. CH4 and CH8 are not electrodes.

Measured on 2026-12-02 data, per 2 s window:
    good electrodes      : 12.5 - 29.4 uV median, worst single window 86.6 uV
    failing electrodes   : 997 - 40057 uV median, best single window 511 uV
  -> 34x gap between the worst good channel and the best failing one.

Usage:  python3 electrode_check.py <capture.csv> [...]
"""
import sys, os
import numpy as np

FS = 250.0            # exact; t_us is 2.4% fast (nRF52 micros bug), never use it
NPER = 500            # 2 s
LO, HI = 48.5, 51.5   # 50 Hz line, UK mains
GOOD, FAIL = 150.0, 1000.0

# CH7 is the only TRUE BIPOLAR pair (right canthus - left canthus), not
# referenced to REF_BUS, so it rejects ~8.6x of the common-mode mains ingress
# (measured: 0.119x and 0.100x of the CH1 line in the two degraded files).
# It therefore needs its own, lower threshold or it reads healthy while every
# other channel is drowning.
BIPOLAR = {"CH7"}
GOOD_BIP, FAIL_BIP = 60.0, 400.0

# CH4 floats near 1 V and CH8 is powered down -- they are not electrodes.
SKIP = {"CH4", "CH8"}


def line_amplitude(x, nper=NPER, fs=FS, lo=LO, hi=HI):
    """rms amplitude in the mains band, per NON-overlapping window."""
    x = np.asarray(x, float)
    n = len(x) // nper
    if n == 0:
        return np.array([])
    w = np.hanning(nper)
    U = (w ** 2).sum()
    f = np.fft.rfftfreq(nper, 1 / fs)
    m = (f >= lo) & (f < hi)
    df = f[1] - f[0]
    out = np.empty(n)
    for i in range(n):
        s = x[i * nper:(i + 1) * nper]
        s = s - s.mean()                       # mean-only: a LINEAR detrend
                                               # injects a ramp that leaks the
                                               # line into 0.5-1.5 Hz
        P = np.abs(np.fft.rfft(s * w)) ** 2 / (fs * U)
        P[1:-1] *= 2
        out[i] = np.sqrt(P[m].sum() * df)
    return out


def classify(x, bipolar=False):
    la = line_amplitude(x)
    if la.size == 0:
        return "NODATA", float("nan"), la
    score = float(np.median(la))               # median: one movement transient
                                               # must not condemn an electrode
    g, f = (GOOD_BIP, FAIL_BIP) if bipolar else (GOOD, FAIL)
    state = "GOOD" if score < g else ("SUSPECT" if score < f else "FAILING")
    return state, score, la


def channels(path):
    a = np.genfromtxt(path, delimiter=",", skip_header=1)
    with open(path) as fh:
        head = fh.readline().strip().split(",")
    if "uv" in head:
        return {"ch": a[:, head.index("uv")]}
    return {head[i].split("_")[0].upper(): a[:, i]
            for i in range(1, a.shape[1]) if head[i].endswith("_uv")}


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    for path in argv:
        print(os.path.basename(path))
        for name, x in channels(path).items():
            if name in SKIP or np.allclose(x, 0):
                print("  %-4s  not an electrode, skipped" % name)
                continue
            state, score, la = classify(x, bipolar=name in BIPOLAR)
            print("  %-4s  %-7s  50 Hz line %9.1f uV rms   (worst 2 s window %9.1f)"
                  % (name, state, score, la.max() if la.size else float("nan")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
