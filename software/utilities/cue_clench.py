"""Cue jaw clenches and the things most likely to be mistaken for one. Logs cue times.

No real clench has been recorded on the Muse yet, so this collects what a clench detector has to
be designed from: 2 practice, 10 scored clenches (5 eyes open, 5 eyes closed), then confounders that
should NOT seal: 3 head turns, 3 swallows, 3 eyebrow raises, 3 frowns/eye squeezes (these act on the
shared Fpz reference), and 2 "turn, then clench" (which SHOULD seal). 5 s between tones; ~2.6 min.
The clench prompt does not mention keeping still, because the reading's prompt does not.

Record alongside it (start this first; it waits for the recording), with the environment outside iCloud
and, for Bluetooth, from Terminal.app or the Claude terminal panel:
    ~/.local/share/crown-venv/bin/python software/utilities/cue_clench.py clench
    ~/.local/share/crown-venv/bin/python -m crown record --wait-quality --seconds 180 --label clench
Score: PYTHONPATH=. ~/.local/share/crown-venv/bin/python software/utilities/score_clench.py data/recordings/<...>-clench
Doing it twice, with the headset taken off and refitted in between, is worth more than one long run.
"""
import glob, json, os, subprocess, sys, time
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
label = sys.argv[1] if len(sys.argv) > 1 else 'clench'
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


def tones(n, kind, gap=5.0):
    start = time.time() + 1.5
    for k in range(n):
        tc = start + gap * k
        while time.time() < tc:
            time.sleep(0.002)
        rounds.append({'cue': time.time(), 'kind': kind})
        subprocess.Popen(['afplay', '/System/Library/Sounds/Tink.aiff'])
    time.sleep(3.0)


say('On each tone, clench your jaw firmly for about a second. Two practice rounds first.')
tones(2, 'practice')
say('now for real', 200)
tones(5, 'clench, eyes open')
say('Close your eyes and keep them closed. Clench on each tone.')
tones(5, 'clench, eyes closed')
say('Open your eyes. Now things that should not count. On each tone, turn your head to one side and back.')
tones(3, 'head turn')
say('On each tone, swallow.')
tones(3, 'swallow')
say('On each tone, raise your eyebrows.')
tones(3, 'eyebrows')
say('On each tone, frown and squeeze your eyes shut, then relax.')
tones(3, 'frown')
say('Last two. On each tone, turn your head to one side and back, then clench straight after.')
tones(2, 'turn then clench')
say('Done.')
json.dump({'record_start_wallclock': t0, 'rounds': rounds}, open(os.path.join(d, 'cues.json'), 'w'), indent=1)
print('cues written to', d)
