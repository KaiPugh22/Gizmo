"""Cue the seal as it happens in a reading: eyes closed, then on each tone open and double-blink.

2 practice rounds, 5 scored, then 2 controls (open the eyes only, no double blink) to see whether
merely opening the eyes seals. 6 s between tones so the eyes are closed again before the next one.
"""
import glob, json, os, subprocess, sys, time
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
label = sys.argv[1] if len(sys.argv) > 1 else 'closedseal'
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


def tones(n, kind, gap=6.0):
    start = time.time() + 1.5
    for k in range(n):
        tc = start + gap * k
        while time.time() < tc:
            time.sleep(0.002)
        rounds.append({'cue': time.time(), 'kind': kind, 'practice': kind == 'practice'})
        subprocess.Popen(['afplay', '/System/Library/Sounds/Tink.aiff'])
    time.sleep(4.5)


say('Close your eyes and keep them closed. On each tone, open your eyes, double blink, '
    'then close them again. Two practice rounds first.')
tones(2, 'practice')
say('now for real', 200)
tones(5, 'scored')
say('Last two. On the tone, just open your eyes. No double blink. Then close them.')
tones(2, 'control')
say('Done. You can open your eyes.')
json.dump({'record_start_wallclock': t0, 'rounds': rounds}, open(os.path.join(d, 'cues.json'), 'w'), indent=1)
print('cues written to', d)
