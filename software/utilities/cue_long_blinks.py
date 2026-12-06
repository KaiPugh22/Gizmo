"""Cue held closures: 'close', hold ~1.2 s, 'open'. 2 practice rounds, then 5 scored. Logs cue times."""
import glob, json, os, subprocess, sys, time
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
label = sys.argv[1] if len(sys.argv) > 1 else 'longblink'
before = set(glob.glob(f'data/recordings/*-{label}'))
while True:
    new = [d for d in glob.glob(f'data/recordings/*-{label}') if d not in before and os.path.exists(os.path.join(d, 'eeg.csv'))]
    if new:
        break
    time.sleep(0.05)
d, t0 = new[0], time.time()
subprocess.run(['say', '-r', '185', 'Close your eyes on close. Open them on open. Two practice rounds first.'])
rounds, start = [], time.time() + 1.5
for k in range(7):
    t_close = start + 5.0 * k
    while time.time() < t_close:
        time.sleep(0.002)
    c = time.time(); subprocess.Popen(['say', '-r', '200', 'close'])
    while time.time() < t_close + 1.2:
        time.sleep(0.002)
    o = time.time(); subprocess.Popen(['say', '-r', '200', 'open'])
    rounds.append({'close': c, 'open': o, 'practice': k < 2})
    if k == 1:
        time.sleep(1.5); subprocess.Popen(['say', '-r', '200', 'now for real'])
time.sleep(3.0)
subprocess.run(['say', '-r', '185', 'Done. Keep still.'])
json.dump({'record_start_wallclock': t0, 'rounds': rounds}, open(os.path.join(d, 'cues.json'), 'w'), indent=1)
print('cues written to', d)
