"""Score a cued blink recording: match every detection to the tone that prompted it."""
import csv, json, sys, numpy as np
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))  # software/, for `crown`
from crown.processing.blinks import (BlinkConfig, BlinkStream, detect_blinks, detect_blinks_reference_free,
                                     head_rotation_dps)
from crown.types import Chunk
d = sys.argv[1]
cues = np.array(json.load(open(f'{d}/cues.json'))['cues'])
def load(p):
    r = list(csv.reader(open(p))); return r[0], np.array(r[1:], dtype=float)
h, e = load(f'{d}/eeg.csv'); ts = e[:, 0]; fs = (len(ts) - 1) / (ts[-1] - ts[0])
c = {k: e[:, i] for i, k in enumerate(h) if k in ('TP9', 'AF7', 'AF8', 'TP10')}
hi, di = load(f'{d}/imu.csv'); ci = {k: j for j, k in enumerate(hi)}
gyro = np.vstack([di[:, ci[k]] for k in ('gyro_x', 'gyro_y', 'gyro_z')]); mot = (di[:, 0], head_rotation_dps(gyro))
WIN = (0.0, 1.5)   # a cued blink should land 0-1.5 s after its tone (reaction + BLE delay)
def score(label, times):
    times = np.sort(np.array(times)); used = set(); lat = []
    for cue in cues:
        cand = [i for i, t in enumerate(times) if WIN[0] <= t - cue <= WIN[1] and i not in used]
        if cand:
            used.add(cand[0]); lat.append(times[cand[0]] - cue)
    extra = [t for i, t in enumerate(times) if i not in used]
    during = sum(1 for t in extra if cues[0] - 1 <= t <= cues[-1] + 2); after = len(extra) - during
    print(f"  {label:<34} hit {len(lat):2d}/15   extra {len(extra):2d} (between tones {during}, after {after})"
          + (f"   latency median {np.median(lat):.2f}s" if lat else ""))
    return len(lat)
print(f"{d}: {ts[-1]-ts[0]:.0f}s, {len(cues)} tones; a hit = a detection 0-1.5 s after a tone\n")
diag = {}
new = detect_blinks_reference_free(c['AF7'], c['AF8'], c['TP9'], c['TP10'], ts, fs, motion=mot, diagnostics=diag)
score("new detector (offline)", [b.t for b in new])
bs = BlinkStream(('TP9', 'AF7', 'AF8', 'TP10'), fs, BlinkConfig()); data = np.vstack([c[k] for k in ('TP9', 'AF7', 'AF8', 'TP10')])
step = int(0.1 * fs); out = []; j = 0
for a in range(0, len(ts), step):
    b = min(len(ts), a + step); k = np.searchsorted(di[:, 0], ts[b - 1], side='right')
    if k > j:
        bs.push_imu(Chunk(kind='imu', timestamps=di[j:k, 0], data=gyro[:, j:k], channels=('gyro_x', 'gyro_y', 'gyro_z'), sample_rate=52.0)); j = k
    out += bs.push(data[:, a:b], ts[a:b])
score("new detector (live/streaming)", [b.t for b in out])
old = detect_blinks(c['AF7'], c['AF8'], ts, fs, temporal=(c['TP9'] + c['TP10']) / 2, cfg=BlinkConfig())
score("OLD detector (for comparison)", [b.t for b in old])
print("\n  where the blinks showed up:", {p: sum(1 for b in new if b.pattern == p) for p in ('forehead', 'ears', 'both')})
print("  candidates rejected (new, offline):", dict(sorted(diag.items(), key=lambda kv: -kv[1])))
print("\n  per tone (new, offline):")
for n, cue in enumerate(cues, 1):
    m = [b for b in new if 0 <= b.t - cue <= 1.5]
    print(f"   tone {n:2d}  " + (f"blink +{m[0].t-cue:.2f}s  {m[0].amplitude_uv:4.0f} uV  {m[0].pattern:<8} gyro {m[0].motion_dps:4.1f}" if m else "MISSED"))
