"""Score a cued double-blink recording, through the same streaming path the reading uses."""
import csv, dataclasses, json, sys, numpy as np
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))  # software/, for `crown`
from crown.processing.blinks import BlinkConfig, BlinkStream, DoubleBlinkTracker, head_rotation_dps
from crown.types import Chunk
d = sys.argv[1]
rounds = json.load(open(f'{d}/cues.json'))['rounds']
def load(p):
    r = list(csv.reader(open(p))); return r[0], np.array(r[1:], dtype=float)
h, e = load(f'{d}/eeg.csv'); ts = e[:, 0]; fs = (len(ts) - 1) / (ts[-1] - ts[0])
CH = ('TP9', 'AF7', 'AF8', 'TP10'); data = np.vstack([e[:, list(h).index(k)] for k in CH])
hi, di = load(f'{d}/imu.csv'); ci = {k: j for j, k in enumerate(hi)}
gyro = np.vstack([di[:, ci[k]] for k in ('gyro_x', 'gyro_y', 'gyro_z')])
def run(cfg):
    bs = BlinkStream(CH, fs, cfg); tr = DoubleBlinkTracker(cfg); blinks, doubles, j = [], [], 0
    step = int(0.1 * fs)
    for a in range(0, len(ts), step):
        b = min(len(ts), a + step); k = np.searchsorted(di[:, 0], ts[b - 1], side='right')
        if k > j:
            bs.push_imu(Chunk(kind='imu', timestamps=di[j:k, 0], data=gyro[:, j:k], channels=('gyro_x', 'gyro_y', 'gyro_z'), sample_rate=52.0)); j = k
        for bl in bs.push(data[:, a:b], ts[a:b]):
            blinks.append(bl); p = tr.push(bl)
            if p: doubles.append(p)
    return blinks, doubles, bs.rejections
for label, cfg in (("as shipped", BlinkConfig()), ("ripple suppression off", dataclasses.replace(BlinkConfig(), ripple_ratio=0.0))):
    blinks, doubles, rej = run(cfg)
    print(f"\n== {label} ==")
    hit = 0; scored = 0; used = set()
    for n, r in enumerate(rounds, 1):
        bl = [x for x in blinks if r['cue'] - 0.3 <= x.t <= r['cue'] + 2.5]
        dd = [p for p in doubles if r['cue'] - 0.3 <= p[1].t <= r['cue'] + 2.5]
        for p in dd: used.add(id(p))
        if not r['practice']:
            scored += 1; hit += bool(dd)
        gaps = ", ".join(f"{bl[i+1].t - bl[i].t:.2f}" for i in range(len(bl) - 1))
        print(f"  round {n} {'practice' if r['practice'] else 'SCORED  '}  blinks {len(bl)}  gaps [{gaps}]  "
              f"amps [{', '.join(f'{x.amplitude_uv:.0f}' for x in bl)}]  -> {'DOUBLE' if dd else 'no double'}")
    false = [p for p in doubles if id(p) not in used]
    print(f"  scored doubles detected: {hit}/{scored};  doubles outside any round (false seals): {len(false)}"
          + (" at " + ", ".join(f"{p[1].t - ts[0]:.1f}s" for p in false) if false else ""))
    print(f"  rejections: {dict(sorted(rej.items(), key=lambda kv: -kv[1]))}")
