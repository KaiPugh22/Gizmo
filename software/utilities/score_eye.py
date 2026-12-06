"""Score a cued eye-control run (software/utilities/cue_eye.py + `crown eye --record`): what the eye actually did.

All times are wall-clock: the tone, and the moment the lid started to close (eye.csv). A single
blink round is a hit if the lid closed 0-2.5 s after the tone; a double-blink round if the eye
registered a double blink then. With the eyes closed and still, any lid closure is a false one.
"""
import csv, json, sys
import numpy as np

d = sys.argv[1]
WIN = (0.0, 2.5)
cues = json.load(open(f'{d}/cues.json'))
rows = list(csv.DictReader(open(f'{d}/eye.csv')))
lid = [(float(r['wall']), float(r['t']), float(r['amplitude_uv'])) for r in rows if r['kind'] == 'blink']
dbl = [float(r['wall']) for r in rows if r['kind'] == 'double_blink']
rounds = cues['rounds']
used, tally, lat, lag = set(), {}, [], []
print(f"{d}: {len(lid)} lid closures, {len(dbl)} double blinks registered\n")
for i, r in enumerate(rounds, 1):
    c, kind = r['cue'], r['kind']
    hits = [x for x in lid if c + WIN[0] <= x[0] <= c + WIN[1]]
    used.update(x[0] for x in hits)
    ok = any(c + WIN[0] <= w <= c + WIN[1] for w in dbl) if kind == 'double blink' else bool(hits)
    n, m = tally.get(kind, (0, 0)); tally[kind] = (n + ok, m + 1)
    if hits and kind != 'practice':
        lat.append(hits[0][0] - c); lag += [x[0] - x[1] for x in hits]
    desc = ", ".join(f"lid +{x[0] - c:.2f}s ({x[2]:.0f} uV)" for x in hits) or "lid did not move"
    print(f"  {i:2d} {kind:13s} {'HIT ' if ok else 'MISS'}  {desc}")
closed = [x for x in lid if cues['closed_start'] + 1.0 <= x[0] <= cues['closed_end']]
other = [x for x in lid if x[0] not in used and x not in closed]
print("\n  " + ";  ".join(f"{k}: {n}/{m}" for k, (n, m) in tally.items()))
if lat:
    print(f"  tone -> lid starts closing: median {np.median(lat):.2f} s (range {min(lat):.2f}-{max(lat):.2f}); "
          f"blink -> lid: median {np.median(lag):.2f} s (max {max(lag):.2f})")
print(f"  eyes closed and still for {cues['closed_end'] - cues['closed_start'] - 1:.0f} s: "
      f"{len(closed)} lid closures (want 0)"
      + (" at " + ", ".join(f"{x[0] - cues['closed_start']:.1f}s ({x[2]:.0f} uV)" for x in closed) if closed else ""))
print(f"  other lid closures (between tones, outside the closed stretch - natural blinks or false): {len(other)}")
