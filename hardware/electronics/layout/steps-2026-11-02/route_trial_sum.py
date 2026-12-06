#!/usr/bin/env python3
"""BC-EYE: one line per run of a route_trial.sh trial, and best / median / worst of nets left open.

    python3 route_trial_sum.py TRIAL_DIR [TRIAL_DIR ...]
"""
import glob
import json
import os
import re
import statistics
import sys

for r in sys.argv[1:]:
    rows = []
    for p in sorted(glob.glob(os.path.join(r, "*", "route.log"))):
        tag = p.split(os.sep)[-2]
        m = re.findall(r"JSON_SUMMARY_MIN: (\{.*\})", open(p, errors="replace").read())
        if not m:
            rows.append((tag, None, ["running"], None))
            continue
        j = json.loads(m[-1])
        rows.append((tag, j.get("failed"), j.get("pad_pairs_open", {}).get("nets", []), j.get("vias")))
    ok = [x[1] for x in rows if x[1] is not None]
    print(os.path.basename(r.rstrip("/")), f"runs {len(ok)} of {len(rows)}; open best {min(ok) if ok else None} "
          f"median {statistics.median(ok) if ok else None} worst {max(ok) if ok else None}")
    for tag, n, nets, vias in rows:
        print(f"   {tag:22} open {n} vias {vias} {' '.join(nets)}")
