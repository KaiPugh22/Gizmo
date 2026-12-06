"""Cue double blinks: one tone per round, 4 s apart. 2 practice rounds, then 5 scored. Logs cue times."""
import glob, json, os, subprocess, sys, time
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
label = sys.argv[1] if len(sys.argv) > 1 else 'doubleblink'
before = set(glob.glob(f'data/recordings/*-{label}'))
while True:
    new = [d for d in glob.glob(f'data/recordings/*-{label}') if d not in before and os.path.exists(os.path.join(d, 'eeg.csv'))]
    if new:
        break
    time.sleep(0.05)
d, t0 = new[0], time.time()
subprocess.run(['say', '-r', '185', 'Double blink on each tone. Two practice rounds first.'])
rounds, start = [], time.time() + 1.5
for k in range(7):
    if k == 2:
        subprocess.run(['say', '-r', '200', 'now for real']); start = time.time() + 1.0 - 4.0 * k
    tc = start + 4.0 * k
    while time.time() < tc:
        time.sleep(0.002)
    rounds.append({'cue': time.time(), 'practice': k < 2})
    subprocess.Popen(['afplay', '/System/Library/Sounds/Tink.aiff'])
time.sleep(3.5)
subprocess.run(['say', '-r', '185', 'Done. Keep still.'])
json.dump({'record_start_wallclock': t0, 'rounds': rounds}, open(os.path.join(d, 'cues.json'), 'w'), indent=1)
print('cues written to', d)
