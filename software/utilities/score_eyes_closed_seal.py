"""Score an eyes-closed seal recording (software/utilities/cue_eyes_closed_seal.py), through the streaming path.

Per round: every detected blink relative to the tone, and whether a double (the seal) fired.
Scored rounds should seal; control rounds (open the eyes only) and the closed-eye gaps should not.
"""
import csv, json, sys, numpy as np
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))  # software/, for `crown`
from crown.processing.blinks import BlinkConfig, BlinkStream, DoubleBlinkTracker
from crown.types import Chunk
d = sys.argv[1]
WIN = (-0.3, 3.5)
rounds = json.load(open(f'{d}/cues.json'))['rounds']
def load(p):
    r = list(csv.reader(open(p))); return r[0], np.array(r[1:], dtype=float)
h, e = load(f'{d}/eeg.csv'); ts = e[:, 0]; fs = (len(ts) - 1) / (ts[-1] - ts[0])
CH = ('TP9', 'AF7', 'AF8', 'TP10'); data = np.vstack([e[:, list(h).index(k)] for k in CH])
hi, di = load(f'{d}/imu.csv'); ci = {k: j for j, k in enumerate(hi)}
gyro = np.vstack([di[:, ci[k]] for k in ('gyro_x', 'gyro_y', 'gyro_z')])
cfg = BlinkConfig(); bs = BlinkStream(CH, fs, cfg); tr = DoubleBlinkTracker(cfg)
blinks, doubles, j, step = [], [], 0, int(0.1 * fs)
for a in range(0, len(ts), step):
    b = min(len(ts), a + step); k = np.searchsorted(di[:, 0], ts[b - 1], side='right')
    if k > j:
        bs.push_imu(Chunk(kind='imu', timestamps=di[j:k, 0], data=gyro[:, j:k], channels=('gyro_x', 'gyro_y', 'gyro_z'), sample_rate=52.0)); j = k
    for bl in bs.push(data[:, a:b], ts[a:b]):
        blinks.append(bl); p = tr.push(bl)
        if p: doubles.append(p)
t0 = ts[0]; used = set(); hits = {'practice': 0, 'scored': 0, 'control': 0}; n = dict(hits)
for i, r in enumerate(rounds, 1):
    c = r['cue']; kind = r['kind']; n[kind] += 1
    bl = [x for x in blinks if c + WIN[0] <= x.t <= c + WIN[1]]
    dd = [p for p in doubles if c + WIN[0] <= p[1].t <= c + WIN[1]]
    used.update(id(p) for p in dd); hits[kind] += bool(dd)
    ev = ", ".join(f"+{x.t - c:.2f}s {x.amplitude_uv:.0f}uV" for x in bl) or "none"
    seal = f"SEAL (+{dd[0][0].t - c:.2f}/+{dd[0][1].t - c:.2f})" if dd else "no seal"
    print(f"  round {i} {kind:8s} tone at {c - t0:5.1f}s  blinks: {ev}  -> {seal}")
false = [p for p in doubles if id(p) not in used]
print(f"\n  scored: {hits['scored']}/{n['scored']} sealed;  practice: {hits['practice']}/{n['practice']};  "
      f"control (open eyes only): {hits['control']}/{n['control']} sealed (want 0)")
stray = [x for x in blinks if not any(r['cue'] + WIN[0] <= x.t <= r['cue'] + WIN[1] for r in rounds)]
print(f"  seals outside any round: {len(false)}" + (" at " + ", ".join(f"{p[1].t - t0:.1f}s" for p in false) if false else ""))
print(f"  blinks outside any round: {len(stray)}" + (" at " + ", ".join(f"{x.t - t0:.1f}s ({x.amplitude_uv:.0f}uV)" for x in stray) if stray else ""))
print(f"  rejections: {dict(sorted(bs.rejections.items(), key=lambda kv: -kv[1]))}")
