"""Cue held gaze positions for a gaze go/no-go recording. Logs cue times.

6 rounds of centre / left / centre / right, then 3 of centre / up / centre / down, 3 s per hold,
eyes only and head still. ~2 min. The raw signal is analysed afterwards on several montages
(software/utilities/score_gaze.py), because the live calibration only looks at AF8-AF7.

Start this first (it waits for the recording), then:
    ~/.local/share/crown-venv/bin/python software/utilities/cue_gaze.py gaze
    ~/.local/share/crown-venv/bin/python -m crown record --wait-quality --seconds 140 --label gaze
"""
import glob, json, os, subprocess, sys, time
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
label = sys.argv[1] if len(sys.argv) > 1 else 'gaze'
HOLD = 3.0
before = set(glob.glob(f'data/recordings/*-{label}'))
while True:
    new = [d for d in glob.glob(f'data/recordings/*-{label}') if d not in before and os.path.exists(os.path.join(d, 'eeg.csv'))]
    if new:
        break
    time.sleep(0.05)
d, t0 = new[0], time.time()
holds = []


def say(text, wait=True):
    p = subprocess.Popen(['say', '-r', '200', text])
    if wait:
        p.wait()


def sequence(rounds, positions):
    for _ in range(rounds):
        for pos in positions:
            holds.append({'start': time.time(), 'position': pos})
            say(pos if pos == 'centre' else f'look {pos}', wait=False)
            time.sleep(HOLD)


say('Move your eyes only, and keep your head still. Look as far as is comfortable, and hold it.')
time.sleep(0.5)
sequence(6, ('centre', 'left', 'centre', 'right'))
holds.append({'start': time.time(), 'position': 'centre'})
say('centre. Now up and down.')
time.sleep(1.0)
sequence(3, ('centre', 'up', 'centre', 'down'))
holds.append({'start': time.time(), 'position': 'centre'})
say('centre. Done.')
time.sleep(1.0)
json.dump({'record_start_wallclock': t0, 'hold_s': HOLD, 'holds': holds},
          open(os.path.join(d, 'cues.json'), 'w'), indent=1)
print('cues written to', d)
