"""Score a cued gaze recording (software/utilities/cue_gaze.py or software/utilities/cue_saccades.py): what gaze the Muse shows.

The Muse 2 removes DC inside the headset (its samples are raw +-1000 uV, 12-bit words; a held
signal decays with a time constant of ~0.06-0.15 s), so a held gaze position is invisible and only
the eye MOVEMENT shows: a ~100-150 uV pulse on AF8-AF7 whose sign is the direction of the move
(rightward positive). Measured on 2026-10-24; see MUSE_TEST.md.

For every horizontal move between consecutive holds (centre->left is leftward, left->centre is
rightward, ...), the largest band-passed (0.5-15 Hz) AF8-AF7 peak between its cue and the next cue
gives the direction - no latency assumption, which matters because spoken cues reach the wearer
1.5-2.3 s late. A peak whose forehead-minus-ears size exceeds twice its AF8-AF7 size is a blink and
is not called. Also printed: TP10-TP9 at the same peak (blinks barely reach it) and the held
AF8-AF7 level 1-2 s after the peak relative to just before the move (it should read ~0).
"""
import csv, json, sys
import numpy as np
from scipy import signal

d = sys.argv[1]
cues = json.load(open(f'{d}/cues.json'))
try:
    fs = float(json.load(open(f'{d}/session.json'))['sample_rate'])
except (OSError, KeyError, ValueError):
    fs = 256.0
r = list(csv.reader(open(f'{d}/eeg.csv'))); h = r[0]; e = np.array(r[1:], dtype=float)
ts = e[:, 0]
raw = {k: e[:, h.index(k)] for k in ('TP9', 'AF7', 'AF8', 'TP10')}
bp = signal.butter(2, [0.5, 15.0], btype='bandpass', fs=fs, output='sos')
low = signal.butter(4, 8.0, btype='lowpass', fs=fs, output='sos')
B = {k: signal.sosfiltfilt(bp, v) for k, v in raw.items()}
H = B['AF8'] - B['AF7']
E = (B['AF7'] + B['AF8']) / 2 - (B['TP9'] + B['TP10']) / 2
T = B['TP10'] - B['TP9']
level = signal.sosfiltfilt(low, raw['AF8'] - raw['AF7'])
POS = {'left': -1, 'centre': 0, 'right': 1}
holds = cues['holds']

moves = []
for i in range(1, len(holds)):
    a, b = holds[i - 1]['position'], holds[i]['position']
    if a in POS and b in POS and POS[a] != POS[b]:
        end = holds[i + 1]['start'] if i + 1 < len(holds) else ts[-1]
        moves.append((holds[i]['start'], end, int(np.sign(POS[b] - POS[a])), f"{a}->{b}"))

right = called = blinks = ear_agree = 0
held = []
for c, end, direction, label in moves:
    s = np.flatnonzero((ts >= c) & (ts < end))
    k = s[int(np.argmax(np.abs(H[s])))]
    if abs(E[k]) > 2 * abs(H[k]):
        blinks += 1
        continue
    called += 1
    right += int(np.sign(H[k]) == direction)
    ear_agree += int(np.sign(T[k]) == direction)
    after = (ts >= ts[k] + 1.0) & (ts < ts[k] + 2.0)
    before = (ts >= ts[k] - 1.0) & (ts < ts[k] - 0.5)
    if after.any() and before.any():
        held.append((np.median(level[after]) - np.median(level[before])) * direction)
n = len(moves)
print(f"{d}: {n} horizontal eye movements")
print(f"  direction from the AF8-AF7 pulse sign: {right}/{called} right"
      + (f" ({blinks} not called: a blink was the biggest event)" if blinks else ""))
print(f"  TP10-TP9 at the same moment agrees with the direction: {ear_agree}/{called}")
if held:
    print(f"  held level 1-2 s after the move, in the direction of the move: {np.mean(held):+.1f} +- "
          f"{np.std(held, ddof=1):.1f} uV (the pulse itself is ~100-150 uV; held gaze does not survive the headset)")
