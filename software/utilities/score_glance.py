"""Run the streaming glance detector (software/crown/processing/glance.py) over recordings and score it.

    PYTHONPATH=. <python> software/utilities/score_glance.py data/recordings/<dir> [data/recordings/<dir> ...]

On a cued gaze recording (software/utilities/cue_gaze.py, software/utilities/cue_saccades.py) every horizontal move between
consecutive holds is scored by the first glance between its cue and the next cue: right direction,
wrong direction, or missed. Glances in vertical-move windows and anywhere else are counted as
extra (uncued saccades are real, so this is an upper bound on false glances). On any other
recording it reports glances per minute - on the blink tests those are mostly blinks or natural
eye movements, since no glance was asked for.
"""
import csv, json, os, sys
import numpy as np
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))  # software/, for `crown`
from crown.processing.glance import GlanceDetector
from crown.types import Chunk

CH = ('TP9', 'AF7', 'AF8', 'TP10')
G = ('gyro_x', 'gyro_y', 'gyro_z')
POS = {'left': -1, 'centre': 0, 'right': 1}


def load(p):
    r = list(csv.reader(open(p))); return r[0], np.array(r[1:], dtype=float)


def glances(d):
    h, e = load(f'{d}/eeg.csv'); ts = e[:, 0]
    try:
        fs = float(json.load(open(f'{d}/session.json'))['sample_rate'])
    except (OSError, KeyError, ValueError):
        fs = 256.0
    data = np.vstack([e[:, h.index(k)] for k in CH])
    det = GlanceDetector(CH, fs); out = []; j = 0
    have_imu = os.path.exists(f'{d}/imu.csv')
    if have_imu:
        hi, di = load(f'{d}/imu.csv'); gy = di[:, [hi.index(k) for k in G]].T
    for a in range(0, len(ts), 25):
        b = min(len(ts), a + 25)
        if have_imu:
            k = int(np.searchsorted(di[:, 0], ts[b - 1], side='right'))
            if k > j:
                det.push_imu(Chunk(kind='imu', timestamps=di[j:k, 0], data=gy[:, j:k], channels=G, sample_rate=52.0)); j = k
        out += det.push(data[:, a:b], ts[a:b])
    return ts, out, det.rejections


for d in sys.argv[1:]:
    ts, gl, rej = glances(d)
    minutes = (ts[-1] - ts[0]) / 60
    cues = json.load(open(f'{d}/cues.json')) if os.path.exists(f'{d}/cues.json') else {}
    holds = cues.get('holds')
    print(f"{os.path.basename(d.rstrip('/'))}: {len(gl)} glances in {minutes:.1f} min; rejected {rej}")
    if not holds:
        print(f"  {len(gl) / minutes:.1f} glances per minute (none were asked for)")
        continue
    first = [0, 0, 0]; biggest = [0, 0, 0]; used = set(); n = 0
    for i in range(1, len(holds)):
        a, b = holds[i - 1]['position'], holds[i]['position']
        end = holds[i + 1]['start'] if i + 1 < len(holds) else ts[-1]
        inside = [g for g in gl if holds[i]['start'] <= g.t < end]
        if not (a in POS and b in POS and POS[a] != POS[b]):
            continue
        n += 1
        if not inside:
            first[2] += 1; biggest[2] += 1
            continue
        used.update(id(g) for g in inside)
        want = int(np.sign(POS[b] - POS[a]))
        for score, g in ((first, inside[0]), (biggest, max(inside, key=lambda g: g.amplitude_uv))):
            score[0 if g.direction == want else 1] += 1
    extra = [g for g in gl if id(g) not in used]
    print(f"  {n} cued horizontal moves - first glance in each window (what the eye shows first): "
          f"{first[0]} right, {first[1]} wrong, {first[2]} missed; biggest glance: {biggest[0]} right, {biggest[1]} wrong")
    print(f"  glances outside cued horizontal moves: {len(extra)} ({len(extra) / minutes:.1f}/min)")
