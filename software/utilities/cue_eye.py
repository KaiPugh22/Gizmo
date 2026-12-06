"""Cue a test of controlling the on-screen eye by blinking. Logs cue times.

2 practice blinks, 10 single blinks (one per tone, 4 s apart), 5 double blinks (5 s apart), then
20 s with the eyes closed and still: the lid should not move then. ~1.8 min.

Start this first (it waits for the recording), then the eye with recording on:
    ~/.local/share/crown-venv/bin/python software/utilities/cue_eye.py eyetest
    ~/.local/share/crown-venv/bin/python -m crown eye --record eyetest --seconds 150
Score: PYTHONPATH=. ~/.local/share/crown-venv/bin/python software/utilities/score_eye.py data/recordings/<...>-eyetest
"""
import glob, json, os, subprocess, sys, time
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
label = sys.argv[1] if len(sys.argv) > 1 else 'eyetest'
before = set(glob.glob(f'data/recordings/*-{label}'))
while True:
    new = [d for d in glob.glob(f'data/recordings/*-{label}') if d not in before and os.path.exists(os.path.join(d, 'eeg.csv'))]
    if new:
        break
    time.sleep(0.05)
d, t0 = new[0], time.time()
rounds = []


def say(text, rate=185):
    subprocess.run(['say', '-r', str(rate), text])


def tones(n, kind, gap):
    start = time.time() + 1.5
    for k in range(n):
        tc = start + gap * k
        while time.time() < tc:
            time.sleep(0.002)
        rounds.append({'cue': time.time(), 'kind': kind})
        subprocess.Popen(['afplay', '/System/Library/Sounds/Tink.aiff'])
    time.sleep(3.0)


say('Watch the eye. Blink once on each tone. Two practice rounds first.')
tones(2, 'practice', 4.0)
say('now for real', 200)
tones(10, 'blink', 4.0)
say('Now double-blink on each tone.')
tones(5, 'double blink', 5.0)
say('Close your eyes, keep them still, and do not blink until I say.')
closed_start = time.time()
time.sleep(20.0)
closed_end = time.time()
say('Done. Open your eyes.')
json.dump({'record_start_wallclock': t0, 'rounds': rounds, 'closed_start': closed_start, 'closed_end': closed_end},
          open(os.path.join(d, 'cues.json'), 'w'), indent=1)
print('cues written to', d)
