"""Score a cued clench recording (software/utilities/cue_clench.py), and measure what a redesign would need.

For each round: whether the shipped detector (real Pipeline) fired, and the peak over the round of
20-40 Hz power against the recording's median, on several derivations:
  ear       mean of TP9, TP10 - what the shipped detector uses. Both are referenced to Fpz, so a
            step or EMG at the forehead reference (frown, eye squeeze) shows here too.
  ear-CAR   TP9, TP10 minus the mean of all four channels: the shared reference cancels.
  TP9-TP10  the two ears against each other: independent jaw EMG on each side adds; Fpz cancels.
  AF-TP     AF7-TP9, AF8-TP10, the montage the blink detector uses.
  55-95Hz   ear channels above the 50 Hz line: muscle is broadband, a reference step is not.
  common    share of the 20-40 Hz power that is common to all four channels (1.0 = all reference).
  head      median rotation (deg/s) over the 2 s peak window itself, and over the 1 s after it.
Rounds whose window runs past the end of the recording are reported as not recorded.
"""
import csv, json, os, sys
import numpy as np
from scipy import signal
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))  # software/, for `crown`
from crown.config import load_config
from crown.processing.blinks import head_rotation_dps
from crown.processing.pipeline import Pipeline
from crown.types import Chunk

d = sys.argv[1]
WIN = (-0.3, 3.0)  # round window around the tone
SPAN, HOP = 2.0, 0.25  # same window and hop as the detector
CH = ('TP9', 'AF7', 'AF8', 'TP10')
rounds = json.load(open(f'{d}/cues.json'))['rounds']
try:  # the rate FileReplaySource uses: packet arrival times overstate it
    fs = float(json.load(open(f'{d}/session.json'))['sample_rate'])
except (OSError, KeyError, ValueError):
    fs = 256.0


def load(p):
    r = list(csv.reader(open(p))); return r[0], np.array(r[1:], dtype=float)


h, e = load(f'{d}/eeg.csv'); ts = e[:, 0]
X = {k: e[:, list(h).index(k)] for k in CH}
hi, di = load(f'{d}/imu.csv'); IMU = tuple(hi[1:]); it = di[:, 0]
dps = head_rotation_dps(di[:, [hi.index(k) for k in ('gyro_x', 'gyro_y', 'gyro_z')]].T)

# --- the shipped detector, through the real Pipeline
pipe = Pipeline(CH, fs, load_config(None)); events, j, step = [], 0, int(0.1 * fs)
data = np.vstack([X[k] for k in CH])
for a in range(0, len(ts), step):
    b = min(len(ts), a + step); k = np.searchsorted(it, ts[b - 1], side='right'); chunks = []
    if k > j:
        chunks.append(Chunk(kind='imu', timestamps=it[j:k], data=di[j:k, 1:].T, channels=IMU, sample_rate=52.0)); j = k
    chunks.append(Chunk(kind='eeg', timestamps=ts[a:b], data=data[:, a:b], channels=CH, sample_rate=fs))
    events += [x for x in pipe.push(chunks).events if x.kind == 'clench']

# --- windowed band power on each derivation
ends = np.arange(int(SPAN * fs), len(ts), int(HOP * fs))
def band(x, lo, hi_):
    return signal.sosfiltfilt(signal.butter(4, [lo, hi_], btype='bandpass', fs=fs, output='sos'), x)
def power(sigs):  # mean square over each window, averaged over the signals
    out = 0.0
    for s in sigs:
        c = np.concatenate([[0.0], np.cumsum(s ** 2)]); n = int(SPAN * fs)
        out = out + (c[ends] - c[ends - n]) / n
    return out / len(sigs)
mean4 = np.mean([X[k] for k in CH], axis=0)
B = {k: band(v, 20, 40) for k, v in X.items()}
bm = band(mean4, 20, 40)
P = {
    'ear': power([B['TP9'], B['TP10']]),
    'ear-CAR': power([B['TP9'] - bm, B['TP10'] - bm]),
    'TP9-TP10': power([B['TP9'] - B['TP10']]),
    'AF-TP': power([B['AF7'] - B['TP9'], B['AF8'] - B['TP10']]),
    '55-95Hz': power([band(X['TP9'], 55, 95), band(X['TP10'], 55, 95)]),
}
R = {k: v / np.median(v) for k, v in P.items()}
common = power([bm]) / np.maximum(np.mean([power([B[k]]) for k in CH], axis=0), 1e-12)
tw = ts[ends - 1]
def head(a, b):
    s = (it >= a) & (it <= b); return float(np.median(dps[s])) if s.any() else float('nan')

last = ts[-1]
print(f"{d}: {last - ts[0]:.0f} s at {fs:g} Hz, {len(rounds)} rounds, {len(events)} clench events (shipped detector)\n")
print(f"  {'round':24s} {'shipped':>9s}  " + "  ".join(f"{k:>8s}" for k in R) + f"  {'common':>6s}  head before/after")
tally = {}
used = set()
for i, r in enumerate(rounds, 1):
    lo, hi_ = r['cue'] + WIN[0], r['cue'] + WIN[1]
    name = f"{i:2d} {r['kind']}"
    if hi_ > last:
        print(f"  {name:24s} not recorded"); continue
    hit = [x for x in events if lo <= x.t <= hi_]; used.update(id(x) for x in hit)
    n, m = tally.get(r['kind'], (0, 0)); tally[r['kind']] = (n + bool(hit), m + 1)
    sel = (tw >= lo) & (tw <= hi_)
    peak = int(np.flatnonzero(sel)[np.argmax(R['ear'][sel])]) if sel.any() else None
    fired = f"{max(x.magnitude for x in hit):5.1f}x" if hit else "-"
    cols = "  ".join(f"{R[k][sel].max():7.1f}x" if sel.any() else f"{'':8s}" for k in R)
    extra = (f"  {common[peak]:6.2f}  {head(tw[peak] - SPAN, tw[peak]):4.1f} / {head(tw[peak], tw[peak] + 1):4.1f}"
             if peak is not None else "")
    print(f"  {name:24s} {fired:>9s}  {cols}{extra}")
print("\n  shipped detector fired: " + ";  ".join(f"{k}: {n}/{m}" for k, (n, m) in tally.items()))
stray = [x for x in events if id(x) not in used]
print(f"  clench events outside any round: {len(stray)}" + (" at " + ", ".join(f"{x.t - ts[0]:.1f}s" for x in stray) if stray else ""))
