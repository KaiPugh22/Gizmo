"""Score a cued long-blink recording: per held closure, what did the detector report?"""
import csv, json, sys, numpy as np
from scipy import signal
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))  # software/, for `crown`
from crown.processing.blinks import BlinkConfig, detect_blinks_reference_free, head_rotation_dps
d = sys.argv[1]
rounds = json.load(open(f'{d}/cues.json'))['rounds']
def load(p):
    r = list(csv.reader(open(p))); return r[0], np.array(r[1:], dtype=float)
h, e = load(f'{d}/eeg.csv'); ts = e[:, 0]; fs = (len(ts) - 1) / (ts[-1] - ts[0])
c = {k: e[:, i] for i, k in enumerate(h) if k in ('TP9', 'AF7', 'AF8', 'TP10')}
hi, di = load(f'{d}/imu.csv'); ci = {k: j for j, k in enumerate(hi)}
mot = (di[:, 0], head_rotation_dps(np.vstack([di[:, ci[k]] for k in ('gyro_x', 'gyro_y', 'gyro_z')])))
cfg = BlinkConfig()
found = detect_blinks_reference_free(c['AF7'], c['AF8'], c['TP9'], c['TP10'], ts, fs, cfg, motion=mot)
print(f"{d}: long-blink threshold is {cfg.long_blink_s*1000:.0f} ms\n")
print(" round        events in [close-0.6s, open+1.2s]  (t rel. to 'close', kind, duration, amplitude)")
longs = 0; scored = 0
for k, r in enumerate(rounds, 1):
    ev = [b for b in found if r['close'] - 0.6 <= b.t <= r['open'] + 1.2]
    tag = "practice" if r['practice'] else "SCORED  "
    if not r['practice']:
        scored += 1; longs += any(b.kind == 'long_blink' for b in ev)
    desc = "  ".join(f"{b.t - r['close']:+.2f}s {b.kind} {b.duration_s*1000:.0f}ms {b.amplitude_uv:.0f}uV" for b in ev) or "NOTHING"
    print(f"  {k} {tag}  {desc}")
print(f"\nscored rounds read as a long blink: {longs}/{scored}")
# what the signal does during the hold: detector band vs a gentle high-pass
for lo, name in ((0.3, 'detector band 0.3-12 Hz'), (0.05, 'gentle 0.05-12 Hz')):
    sos = signal.butter(2, [lo / (fs / 2), 12 / (fs / 2)], 'bandpass', output='sos')
    D = signal.sosfiltfilt(sos, (c['AF7'] - c['TP9'] + c['AF8'] - c['TP10']) / 2)
    print(f"\nforehead-minus-ear, {name}, every 0.25 s from 'close'-0.25 to 'open'+1.0 (scored rounds):")
    for k, r in enumerate(rounds, 1):
        if r['practice']: continue
        pts = [D[np.searchsorted(ts, r['close'] + dt)] for dt in np.arange(-0.25, (r['open'] - r['close']) + 1.01, 0.25)]
        print(f"  round {k}: " + " ".join(f"{v:+4.0f}" for v in pts))
