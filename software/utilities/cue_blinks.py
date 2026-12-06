"""Wait for a NEW *-blinkcued recording to start, then: spoken intro, 15 tones 3 s apart, log cue times."""
import glob, json, os, subprocess, time
os.chdir('/Users/kai/Documents/SideProjects/Gizmo')
before = set(glob.glob('data/recordings/*-blinkcued'))
while True:
    new = [d for d in glob.glob('data/recordings/*-blinkcued') if d not in before and os.path.exists(os.path.join(d, 'eeg.csv'))]
    if new:
        break
    time.sleep(0.05)
d, t0 = new[0], time.time()
subprocess.run(['say', '-r', '185', 'Blink on each tone.'])
first, cues = t0 + 6.0, []
for k in range(15):
    while time.time() < first + 3.0 * k:
        time.sleep(0.002)
    cues.append(time.time())
    subprocess.Popen(['afplay', '/System/Library/Sounds/Tink.aiff'])
while time.time() < first + 3.0 * 15:
    time.sleep(0.05)
subprocess.run(['say', '-r', '185', 'Done. Keep still.'])
json.dump({'record_start_wallclock': t0, 'cues': cues}, open(os.path.join(d, 'cues.json'), 'w'), indent=1)
print('cues written to', d)
