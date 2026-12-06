"""Cue single gaze shifts in random order at irregular times (a cleaner gaze recording). Logs cue times.

software/utilities/cue_gaze.py held positions on a regular 3 s beat, and the wearer moved ahead of the cues, so
cue times were not movement times. Here every trial starts at centre: look to one side (random:
8 left, 8 right, 2 up, 2 down), hold 2.5-3.5 s, back to centre, rest 3-5 s - all random, so there
is no beat to anticipate. ~2.5 min. Scored by software/utilities/score_gaze.py (its holds list alternates
centre and side as before).

Start this first (it waits for the recording), then:
    ~/.local/share/crown-venv/bin/python software/utilities/cue_saccades.py gaze2
    ~/.local/share/crown-venv/bin/python -m crown record --wait-quality --seconds 170 --label gaze2
"""
import glob, json, os, random, subprocess, sys, time
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
label = sys.argv[1] if len(sys.argv) > 1 else 'gaze2'
before = set(glob.glob(f'data/recordings/*-{label}'))
while True:
    new = [d for d in glob.glob(f'data/recordings/*-{label}') if d not in before and os.path.exists(os.path.join(d, 'eeg.csv'))]
    if new:
        break
    time.sleep(0.05)
d, t0 = new[0], time.time()
rng = random.Random()
trials = ['left'] * 8 + ['right'] * 8 + ['up'] * 2 + ['down'] * 2
rng.shuffle(trials)
holds = []


def say(text, wait=True):
    p = subprocess.Popen(['say', '-r', '200', text])
    if wait:
        p.wait()


say('Look at the centre. On each word, move your eyes only, hold until I say centre, then come back. '
    'The timing is random, so wait for each word.')
time.sleep(1.0)
holds.append({'start': time.time(), 'position': 'centre'})
time.sleep(2.0)
for side in trials:
    holds.append({'start': time.time(), 'position': side})
    say(side, wait=False)
    time.sleep(rng.uniform(2.5, 3.5))
    holds.append({'start': time.time(), 'position': 'centre'})
    say('centre', wait=False)
    time.sleep(rng.uniform(3.0, 5.0))
say('Done.')
json.dump({'record_start_wallclock': t0, 'hold_s': 2.5, 'holds': holds, 'protocol': 'random single shifts'},
          open(os.path.join(d, 'cues.json'), 'w'), indent=1)
print('cues written to', d)
