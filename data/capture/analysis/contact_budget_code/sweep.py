"""Contact-quality budget: progressively degrade the two definitive recordings
with REAL noise from the late/degraded recordings, re-run the correct test, and
find the noise floor at which detection probability drops below 0.8."""
import json
import numpy as np
import cblib as C

FS = C.FS
RNG = np.random.default_rng(20261202)

# ---------------------------------------------------------------- noise donors
DONOR_RECS = ["multi-20261202-162203", "multi-20261202-161800"]
DONOR_CHS = [1, 2, 3, 5, 6, 7]          # CH4 floating, CH8 off


def build_donors():
    pool = []
    for rec in DONOR_RECS:
        M = C.load_multi(rec)
        for ch in DONOR_CHS:
            x = M[:, ch - 1].astype(float)
            x = x - x.mean()
            bb = C.bandpass(x, 0.5, 100.0)
            ib = C.notch(bb, 50.0, 30.0)
            pool.append(dict(rec=rec, ch=ch, x=bb,
                             rms_bb=C.floor_rms_dt(bb),
                             rms_ib=C.floor_rms_dt(ib)))
    return pool


DON = build_donors()
print("donor pool: %d channels, in-band floor %.0f-%.0f uV, broadband %.0f-%.0f uV"
      % (len(DON), min(d["rms_ib"] for d in DON), max(d["rms_ib"] for d in DON),
         min(d["rms_bb"] for d in DON), max(d["rms_bb"] for d in DON)))


def noise_realisation(n, rng, chunk_s=8.0, xf_s=1.0):
    """Assemble n samples of real degraded noise from random donor segments.
    Each chunk: random donor channel, random start, random sign, random time
    direction.  Cosine crossfades prevent artificial step discontinuities.
    Each chunk is normalised to unit in-band RMS so the realisation has a
    well-defined scale regardless of which donors were drawn."""
    ch_n = int(chunk_s * FS)
    xf = int(xf_s * FS)
    out = np.zeros(n + ch_n)
    pos = 0
    w = 0.5 * (1 - np.cos(np.pi * np.arange(xf) / xf))
    while pos < n:
        d = DON[rng.integers(len(DON))]
        L = len(d["x"])
        s = rng.integers(0, L - ch_n - 1)
        seg = d["x"][s:s + ch_n].copy()
        if rng.random() < 0.5:
            seg = seg[::-1].copy()
        if rng.random() < 0.5:
            seg = -seg
        seg = seg / d["rms_ib"]          # unit IN-BAND rms
        if pos == 0:
            out[:ch_n] += seg
        else:
            out[pos:pos + xf] *= (1 - w)
            seg[:xf] *= w
            out[pos:pos + ch_n] += seg
        pos += ch_n - xf
    return out[:n]


# ---------------------------------------------------------------- detectors
def blink_stat(x, rng, nperm=4000, reject_uv=None):
    """1-4 Hz band power per NON-OVERLAPPING block; rank-sum blink>rest."""
    y = C.notch(C.bandpass(x, 0.5, 45.0), 50.0, 30.0)
    n = int(round(5.0 * FS)); g = int(round(0.5 * FS))
    nb = len(y) // n
    bp, par, keep = [], [], []
    for i in range(min(20, nb)):
        seg = y[i * n + g:(i + 1) * n - g]
        bp.append(C.bandpower(seg, 1.0, 4.0))
        par.append(i % 2)
        keep.append(True if reject_uv is None
                    else (seg.max() - seg.min()) < reject_uv)
    bp = np.array(bp); par = np.array(par); keep = np.array(keep)
    a = bp[(par == 1) & keep]; b = bp[(par == 0) & keep]
    if len(a) < 3 or len(b) < 3:
        return 1.0, np.nan, len(a), len(b)
    p, auc = C.ranksum_perm(a, b, nperm, rng, "greater")
    return p, auc, len(a), len(b)


def gaze_stat(x, rng, nperm=4000, reject_uv=None):
    """Per-block level (median of block interior); rank-sum RIGHT>LEFT."""
    y = C.notch(C.bandpass(x, 0.05, 40.0), 50.0, 30.0)
    n = int(round(3.0 * FS)); g = int(round(0.5 * FS))
    nb = len(y) // n
    lv, par, keep = [], [], []
    for i in range(min(20, nb)):
        seg = y[i * n + g:(i + 1) * n - g]
        lv.append(np.median(seg))
        par.append(i % 2)
        keep.append(True if reject_uv is None
                    else (seg.max() - seg.min()) < reject_uv)
    lv = np.array(lv); par = np.array(par); keep = np.array(keep)
    a = lv[(par == 1) & keep]; b = lv[(par == 0) & keep]   # 1=RIGHT 0=LEFT
    if len(a) < 3 or len(b) < 3:
        return 1.0, np.nan, len(a), len(b)
    p, auc = C.ranksum_perm(a, b, nperm, rng, "greater")
    return p, auc, len(a), len(b)


# ---------------------------------------------------------------- floor metric
def measure_floor(x, ref_mask=None):
    bb = C.bandpass(x, 0.5, 100.0)
    ib = C.notch(bb, 50.0, 30.0)
    return C.floor_rms_dt(bb, mask=ref_mask), C.floor_rms_dt(ib, mask=ref_mask)


# ---------------------------------------------------------------- the sweep
LEVELS = np.concatenate([[0.0], np.geomspace(2.0, 60000.0, 26)])   # added in-band uV rms
NTRIAL = 120
ALPHA = 0.05

CASES = {
    "blink": dict(rec="blocks-20261202-153301", stat=blink_stat,
                  ref=lambda nw: C.rest_window_mask(nw, 5.0, 1.0, 0),
                  label="blink burst vs rest (CH1 forehead, 1-4 Hz power)"),
    "gaze_h": dict(rec="gaze-20261202-154540", stat=gaze_stat, ref=lambda nw: None,
                   label="horizontal gaze L/R (CH7 bipolar, block level)"),
}

results = {}
for key, cs in CASES.items():
    clean = C.load_single(cs["rec"])
    nw = len(clean) // int(FS)
    rmask = cs["ref"](nw)
    f0 = measure_floor(clean, rmask)
    p0, auc0, na, nb = cs["stat"](clean, np.random.default_rng(7), 200000)
    print("\n=== %s  (%s) ===" % (key, cs["rec"]))
    print("  clean: floor_bb=%.1f floor_ib=%.1f uV  p=%.3g AUC=%.3f  n=%d/%d"
          % (f0[0], f0[1], p0, auc0, na, nb))
    rows = []
    for lev in LEVELS:
        rng = np.random.default_rng(int(1000 + lev * 13) ^ hash(key) % 99991)
        det = 0; fbb = []; fib = []; ps = []; aucs = []
        ntr = 1 if lev == 0.0 else NTRIAL
        for t in range(ntr):
            if lev == 0.0:
                y = clean
            else:
                y = clean + lev * noise_realisation(len(clean), rng)
            bbf, ibf = measure_floor(y, rmask)
            p, auc, _, _ = cs["stat"](y, rng, 4000)
            det += int(p < ALPHA)
            fbb.append(bbf); fib.append(ibf); ps.append(p); aucs.append(auc)
        rows.append(dict(added_ib=float(lev), n=ntr, pdet=det / ntr,
                         floor_bb=float(np.median(fbb)),
                         floor_ib=float(np.median(fib)),
                         floor_ib_p10=float(np.percentile(fib, 10)),
                         floor_ib_p90=float(np.percentile(fib, 90)),
                         p_med=float(np.median(ps)),
                         auc_med=float(np.nanmedian(aucs))))
        print("  added_ib=%8.1f  floor_ib=%8.1f  floor_bb=%9.1f  P(det)=%.3f  med p=%.4f  med AUC=%.3f"
              % (lev, rows[-1]["floor_ib"], rows[-1]["floor_bb"], rows[-1]["pdet"],
                 rows[-1]["p_med"], rows[-1]["auc_med"]))
    results[key] = dict(rec=cs["rec"], label=cs["label"],
                        clean_floor_bb=f0[0], clean_floor_ib=f0[1],
                        clean_p=p0, clean_auc=auc0, rows=rows)

with open("/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/2870e340-19fb-4cf2-aea4-5fa3d3d63213/scratchpad/cb/sweep.json", "w") as fh:
    json.dump(results, fh, indent=1)
print("\nwrote sweep.json")
