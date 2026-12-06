"""Fine sweep near P(detect)=0.8, mains-only axis, absolute-rejection variant."""
import json, numpy as np, cblib as C, core
from core import (donors, noise_realisation, measure_floor, logistic_threshold,
                  case_setup, FS, ALPHA)

NTRIAL = 250
print("donor pool: %d ch, in-band %.0f-%.0f uV, broadband %.0f-%.0f uV"
      % (len(donors()), min(d["rms_ib"] for d in donors()), max(d["rms_ib"] for d in donors()),
         min(d["rms_bb"] for d in donors()), max(d["rms_bb"] for d in donors())), flush=True)

GRID = {"blink": (3.0, 400.0), "gaze_h": (60.0, 5000.0)}
OUT = {}
for key in ["blink", "gaze_h"]:
    clean, rmask, cs = case_setup(key)
    stat = cs["stat"]
    f0 = measure_floor(clean, rmask)
    p0, auc0 = stat(clean, np.random.default_rng(7), 200000)
    print("\n=== %s %s: clean floor bb=%.1f ib=%.1f  p=%.3g AUC=%.3f"
          % (key, cs["rec"], f0[0], f0[1], p0, auc0), flush=True)

    lo, hi = GRID[key]
    rec = []
    for lev in np.geomspace(lo, hi, 13):
        rng = np.random.default_rng(int(7000 + lev * 37) ^ (11 if key == "blink" else 29))
        det = detR = 0; fib = []; fbb = []; ps = []
        for _ in range(NTRIAL):
            y = clean + lev * noise_realisation(len(clean), rng)
            b, i = measure_floor(y, rmask)
            p, _ = stat(y, rng, 4000)
            pR, _ = stat(y, rng, 4000, reject_uv=5000.0)
            det += int(p < ALPHA); detR += int(pR < ALPHA)
            fib.append(i); fbb.append(b); ps.append(p)
        rec.append(dict(added=float(lev), n=NTRIAL, pdet=det / NTRIAL,
                        pdet_rej=detR / NTRIAL,
                        floor_ib=float(np.median(fib)),
                        floor_ib_lo=float(np.percentile(fib, 10)),
                        floor_ib_hi=float(np.percentile(fib, 90)),
                        floor_bb=float(np.median(fbb)),
                        p_med=float(np.median(ps))))
        print("  added=%8.1f floor_ib=%8.1f floor_bb=%9.1f P=%.3f P(absrej)=%.3f"
              % (lev, rec[-1]["floor_ib"], rec[-1]["floor_bb"],
                 rec[-1]["pdet"], rec[-1]["pdet_rej"]), flush=True)
    thr = logistic_threshold([r["floor_ib"] for r in rec], [r["pdet"] for r in rec],
                             [r["n"] for r in rec])
    thrR = logistic_threshold([r["floor_ib"] for r in rec], [r["pdet_rej"] for r in rec],
                              [r["n"] for r in rec])
    print("  --> LIMIT (in-band floor, P>=0.8): %.0f uV  [95%% CI %.0f-%.0f]   abs-rej variant %.0f uV"
          % (thr[0], thr[1], thr[2], thrR[0]), flush=True)

    mrec = []
    for lev in np.geomspace(200.0, 600000.0, 11):
        rng = np.random.default_rng(int(31000 + lev) ^ 5)
        det = 0; fbb = []; fib = []
        for _ in range(80):
            y = clean + lev * noise_realisation(len(clean), rng, mains_only=True)
            b, i = measure_floor(y, rmask)
            p, _ = stat(y, rng, 4000)
            det += int(p < ALPHA); fbb.append(b); fib.append(i)
        mrec.append(dict(added=float(lev), n=80, pdet=det / 80,
                         floor_bb=float(np.median(fbb)), floor_ib=float(np.median(fib))))
        print("  MAINS added=%9.0f floor_bb=%10.0f floor_ib=%7.1f P=%.3f"
              % (lev, mrec[-1]["floor_bb"], mrec[-1]["floor_ib"], mrec[-1]["pdet"]), flush=True)
    mthr = logistic_threshold([r["floor_bb"] for r in mrec], [r["pdet"] for r in mrec],
                              [r["n"] for r in mrec])
    print("  --> MAINS LIMIT (broadband floor, P>=0.8): %.0f uV" % mthr[0], flush=True)

    OUT[key] = dict(rec=cs["rec"], label=cs["label"], clean_floor_bb=f0[0],
                    clean_floor_ib=f0[1], clean_p=p0, clean_auc=auc0,
                    fine=rec, mains=mrec, thr_ib=thr[0], thr_ib_lo=thr[1],
                    thr_ib_hi=thr[2], thr_ib_absrej=thrR[0], thr_mains_bb=mthr[0])

json.dump(OUT, open("refine.json", "w"), indent=1)
print("\nwrote refine.json", flush=True)
