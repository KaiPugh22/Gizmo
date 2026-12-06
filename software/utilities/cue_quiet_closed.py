"""Cue a gesture-free eyes-closed stretch (what a reading looks like), to count accidental seals.

Logs when the eyes-closed period starts (after the instruction) and ends (before "open your eyes").
"""
import glob, json, os, subprocess, sys, time
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
label = sys.argv[1] if len(sys.argv) > 1 else 'quietclosed'
seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 120.0
before = set(glob.glob(f'data/recordings/*-{label}'))
while True:
    new = [d for d in glob.glob(f'data/recordings/*-{label}') if d not in before and os.path.exists(os.path.join(d, 'eeg.csv'))]
    if new:
        break
    time.sleep(0.05)
d, t0 = new[0], time.time()
subprocess.run(['say', '-r', '185', "Close your eyes. Stay relaxed and still, and don't blink on purpose. "
                "I'll tell you when to open them."])
closed_start = time.time()
time.sleep(seconds)
closed_end = time.time()
subprocess.run(['say', '-r', '185', 'Done. You can open your eyes.'])
json.dump({'record_start_wallclock': t0, 'closed_start': closed_start, 'closed_end': closed_end},
          open(os.path.join(d, 'cues.json'), 'w'), indent=1)
print('cues written to', d)
