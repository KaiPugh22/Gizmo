"""Per-donor-subset limits: how much does the limit depend on the CHARACTER of
the bad contact, not just its RMS?"""
import json, numpy as np, cblib as C, core
from core import (donors, noise_realisation, measure_floor, logistic_threshold,
                  case_setup, FS, ALPHA)

ALLD = donors()
SUB = {"all 12 donors (headline)": ALLD,
       "162203 only (worst)": [d for d in ALLD if "162203" in d["rec"]],
       "161800 only": [d for d in ALLD if "161800" in d["rec"]],
       "CH7 bipolar donors": [d for d in ALLD if d["ch"] == 7]}
GRID = {"blink": (3.0, 400.0), "gaze_h": (60.0, 5000.0)}
NT = 160
OUT = {}
for key in ["blink", "gaze_h"]:
    clean, rmask, cs = case_setup(key)
    lo, hi = GRID[key]
    OUT[key] = {}
    print("\n=== %s ===" % key, flush=True)
    for nm, sub in SUB.items():
        # kurtosis of this subset's in-band residual
        ks = []
        for d in sub:
            r = C.notch(d["x"], 50.0, 30.0)
            ks.append(((r - r.mean()) ** 4).mean() / (((r - r.mean()) ** 2).mean() ** 2))
        rows = []
        for lev in np.geomspace(lo, hi, 9):
            rng = np.random.default_rng(int(620 + lev * 13) ^ (len(nm) * 7))
            det = 0; fib = []
            for _ in range(NT):
                y = clean + lev * noise_realisation(len(clean), rng, pool=sub)
                _, i = measure_floor(y, rmask)
                p, _ = cs["stat"](y, rng, 4000)
                det += int(p < ALPHA); fib.append(i)
            rows.append(dict(added=float(lev), n=NT, pdet=det / NT,
                             floor_ib=float(np.median(fib))))
        t = logistic_threshold([r["floor_ib"] for r in rows], [r["pdet"] for r in rows],
                               [r["n"] for r in rows], nboot=1500)
        OUT[key][nm] = dict(rows=rows, thr=t[0], lo=t[1], hi=t[2],
                            kurt=float(np.median(ks)))
        print("  %-26s limit %7.0f uV [95%% CI %6.0f-%6.0f]  donor kurtosis %.0f"
              % (nm, t[0], t[1], t[2], np.median(ks)), flush=True)

json.dump(OUT, open("subsets.json", "w"), indent=1)
print("\nwrote subsets.json", flush=True)
