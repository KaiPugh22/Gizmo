"""(a) limits on a per-measurement BAND floor, (b) donor-subset sensitivity."""
import json, numpy as np, cblib as C, core
from core import (donors, noise_realisation, measure_floor, logistic_threshold,
                  case_setup, FS, ALPHA)

R = json.load(open("refine.json"))
BAND = {"blink": (1.0, 4.0), "gaze_h": (0.05, 1.0)}   # the band each test actually uses


def band_floor(x, lo, hi, mask=None):
    y = C.notch(C.bandpass(x, lo, hi), 50.0, 30.0) if hi > 45 else C.bandpass(x, lo, hi)
    return C.floor_rms_dt(y, mask=mask)


OUT = {}
for key in ["blink", "gaze_h"]:
    clean, rmask, cs = case_setup(key)
    lo, hi = BAND[key]
    stat = cs["stat"]
    c_band = band_floor(clean, lo, hi, rmask)
    print("\n=== %s  clean %.1f-%.1f Hz floor = %.2f uV  (in-band 0.5-45 floor %.1f uV)"
          % (key, lo, hi, c_band, R[key]["clean_floor_ib"]), flush=True)
    rec = []
    for r0 in R[key]["fine"]:
        lev = r0["added"]
        rng = np.random.default_rng(int(4400 + lev * 17) ^ 7)
        det = 0; bf = []
        for _ in range(250):
            y = clean + lev * noise_realisation(len(clean), rng)
            bf.append(band_floor(y, lo, hi, rmask))
            p, _ = stat(y, rng, 4000)
            det += int(p < ALPHA)
        rec.append(dict(added=lev, n=250, pdet=det / 250,
                        band_floor=float(np.median(bf))))
        print("   added=%8.1f  band_floor=%8.2f  P=%.3f"
              % (lev, rec[-1]["band_floor"], rec[-1]["pdet"]), flush=True)
    t = logistic_threshold([r["band_floor"] for r in rec], [r["pdet"] for r in rec],
                           [r["n"] for r in rec])
    print("  --> LIMIT on %.2f-%.0f Hz floor: %.1f uV  [95%% CI %.1f-%.1f]  (clean %.2f, headroom %.1fx)"
          % (lo, hi, t[0], t[1], t[2], c_band, t[0] / c_band), flush=True)
    OUT[key] = dict(band=[lo, hi], clean_band_floor=c_band, rows=rec,
                    thr_band=t[0], thr_band_lo=t[1], thr_band_hi=t[2])

# ---------------- donor-subset sensitivity ----------------
ALLD = donors()
SUB = {"both files (headline)": ALLD,
       "162203 only": [d for d in ALLD if "162203" in d["rec"]],
       "161800 only": [d for d in ALLD if "161800" in d["rec"]],
       "CH7 bipolar donors only": [d for d in ALLD if d["ch"] == 7]}
print("\n=== donor-subset sensitivity: P(detect) at the headline limit ===", flush=True)
SENS = {}
for key in ["blink", "gaze_h"]:
    clean, rmask, cs = case_setup(key)
    thr = R[key]["thr_ib"]
    SENS[key] = {}
    for nm, sub in SUB.items():
        rng = np.random.default_rng(int(abs(hash(nm)) % 9991))
        det = 0; fib = []
        for _ in range(250):
            # scale so the resulting in-band floor lands on the headline limit
            y = clean + (thr * 0.80) * noise_realisation(len(clean), rng, pool=sub)
            _, i = measure_floor(y, rmask)
            p, _ = cs["stat"](y, rng, 4000)
            det += int(p < ALPHA); fib.append(i)
        SENS[key][nm] = dict(floor=float(np.median(fib)), pdet=det / 250)
        print("  %-8s %-26s floor %7.0f uV -> P(det) %.3f"
              % (key, nm, np.median(fib), det / 250), flush=True)

json.dump(dict(band=OUT, donor_sens=SENS), open("supp.json", "w"), indent=1)
print("\nwrote supp.json", flush=True)
