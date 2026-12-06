"""Count accidental seals in a gesture-free eyes-closed recording (software/utilities/cue_quiet_closed.py).

Runs the recording through the real Pipeline, so every seal event the reading would act on
(crown.session.SEAL_EVENTS: the double blink only since 2026-10-24) is counted, then lists the
blink-detector candidates behind them.
"""
import csv, dataclasses, json, sys, numpy as np
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))  # software/, for `crown`
from crown.config import load_config
from crown.processing.blinks import BlinkConfig, BlinkStream
from crown.processing.pipeline import Pipeline
from crown.session import SEAL_EVENTS
from crown.types import Chunk
d = sys.argv[1]
cj = json.load(open(f'{d}/cues.json'))
def load(p):
    r = list(csv.reader(open(p))); return r[0], np.array(r[1:], dtype=float)
h, e = load(f'{d}/eeg.csv'); ts = e[:, 0]; fs = (len(ts) - 1) / (ts[-1] - ts[0])
CH = ('TP9', 'AF7', 'AF8', 'TP10'); data = np.vstack([e[:, list(h).index(k)] for k in CH])
hi, di = load(f'{d}/imu.csv'); ci = {k: j for j, k in enumerate(hi)}
IMU = [k for k in hi if k != hi[0]]
imu = np.vstack([di[:, ci[k]] for k in IMU]); G = ('gyro_x', 'gyro_y', 'gyro_z')
gyro = np.vstack([di[:, ci[k]] for k in G])
c0, c1, t0 = cj['closed_start'], cj['closed_end'], ts[0]
print(f"eyes-closed period: {c0 - t0:.1f}s to {c1 - t0:.1f}s ({(c1 - c0):.0f} s)")


def stream(make, push):
    j, step = 0, int(0.1 * fs)
    for a in range(0, len(ts), step):
        b = min(len(ts), a + step); k = np.searchsorted(di[:, 0], ts[b - 1], side='right')
        chunks = []
        if k > j:
            chunks.append((j, k)); j = k
        push(make, a, b, chunks)


cfg = load_config(None)
pipe = Pipeline(CH, fs, cfg); events = []
def push_pipe(_, a, b, imu_slices):
    chunks = [Chunk(kind='imu', timestamps=di[j:k, 0], data=imu[:, j:k], channels=tuple(IMU), sample_rate=52.0)
              for j, k in imu_slices]
    chunks.append(Chunk(kind='eeg', timestamps=ts[a:b], data=data[:, a:b], channels=CH, sample_rate=fs))
    events.extend(pipe.push(chunks).events)
stream(None, push_pipe)
inside = [ev for ev in events if c0 <= ev.t <= c1]
seals = [ev for ev in inside if ev.kind in SEAL_EVENTS]
print(f"\nseal events with eyes closed: {len(seals)}  "
      + ", ".join(f"{ev.kind} at {ev.t - t0:.1f}s" for ev in seals))
kinds = {}
for ev in inside: kinds[ev.kind] = kinds.get(ev.kind, 0) + 1
print(f"all events with eyes closed: {kinds}")
outside = [ev for ev in events if ev.kind in SEAL_EVENTS and not (c0 <= ev.t <= c1)]
print(f"seal events outside it (instructions / eyes open): "
      + (", ".join(f"{ev.kind} at {ev.t - t0:.1f}s" for ev in outside) or "none"))

# the candidates behind them, with the shape gate off so rejected ones show too
for label, bc in (("as shipped", BlinkConfig()), ("shape gate off", dataclasses.replace(BlinkConfig(), min_side_correlation=-1.0))):
    bs = BlinkStream(CH, fs, bc); found = []
    def push_bs(_, a, b, imu_slices):
        for j, k in imu_slices:
            bs.push_imu(Chunk(kind='imu', timestamps=di[j:k, 0], data=gyro[:, j:k], channels=G, sample_rate=52.0))
        found.extend(bs.push(data[:, a:b], ts[a:b]))
    stream(None, push_bs)
    fin = [x for x in found if c0 <= x.t <= c1]
    print(f"\nblink candidates with eyes closed, {label}: {len(fin)}   rejections: {dict(bs.rejections)}")
    for x in fin:
        print(f"  {x.t - t0:6.2f}s  {x.amplitude_uv:4.0f}uV  dur {x.duration_s:.2f}s  corr {x.correlation:+.2f}  "
              f"sym {x.symmetry:.2f}  motion {x.motion_dps:4.1f}dps")
