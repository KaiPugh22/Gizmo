"""Shared machinery for the contact-quality budget. No work at import time."""
import numpy as np
import cblib as C

FS = C.FS
ALPHA = 0.05
DONOR_RECS = ["multi-20261202-162203", "multi-20261202-161800"]
DONOR_CHS = [1, 2, 3, 5, 6, 7]          # CH4 floating near 1 V, CH8 powered down

_POOL = None


def donors():
    global _POOL
    if _POOL is None:
        p = []
        for rec in DONOR_RECS:
            M = C.load_multi(rec)
            for ch in DONOR_CHS:
                x = M[:, ch - 1].astype(float)
                x = x - x.mean()
                bb = C.bandpass(x, 0.5, 100.0)
                ib = C.notch(bb, 50.0, 30.0)
                p.append(dict(rec=rec, ch=ch, x=bb,
                              rms_bb=C.floor_rms_dt(bb), rms_ib=C.floor_rms_dt(ib)))
        _POOL = p
    return _POOL


def noise_realisation(n, rng, pool=None, chunk_s=8.0, xf_s=1.0, mains_only=False):
    """n samples of REAL degraded-electrode noise, unit in-band RMS per chunk.
    Random donor channel / start / sign / time direction per 8 s chunk, 1 s cosine
    crossfades so no artificial step discontinuities are introduced."""
    pool = pool or donors()
    ch_n = int(chunk_s * FS); xf = int(xf_s * FS)
    out = np.zeros(n + ch_n); pos = 0
    w = 0.5 * (1 - np.cos(np.pi * np.arange(xf) / xf))
    while pos < n:
        d = pool[rng.integers(len(pool))]
        s = rng.integers(0, len(d["x"]) - ch_n - 1)
        seg = d["x"][s:s + ch_n].copy()
        if mains_only:
            seg = seg - C.notch(seg, 50.0, 30.0)
            r = np.sqrt((seg ** 2).mean())
            if r < 1e-9:
                continue
            seg = seg / r
        else:
            if rng.random() < 0.5:
                seg = seg[::-1].copy()
            seg = seg / d["rms_ib"]
        if rng.random() < 0.5:
            seg = -seg
        if pos == 0:
            out[:ch_n] += seg
        else:
            out[pos:pos + xf] *= (1 - w); seg[:xf] *= w
            out[pos:pos + ch_n] += seg
        pos += ch_n - xf
    return out[:n]


# ------------------------------------------------------------------ detectors
def blink_stat(x, rng, nperm=4000, reject_uv=None):
    y = C.notch(C.bandpass(x, 0.5, 45.0), 50.0, 30.0)
    n = int(round(5.0 * FS)); g = int(round(0.5 * FS))
    bp, par, keep = [], [], []
    for i in range(min(20, len(y) // n)):
        seg = y[i * n + g:(i + 1) * n - g]
        bp.append(C.bandpower(seg, 1.0, 4.0)); par.append(i % 2)
        keep.append(True if reject_uv is None else (seg.max() - seg.min()) < reject_uv)
    bp = np.array(bp); par = np.array(par); keep = np.array(keep)
    a = bp[(par == 1) & keep]; b = bp[(par == 0) & keep]
    if len(a) < 3 or len(b) < 3:
        return 1.0, np.nan
    return C.ranksum_perm(a, b, nperm, rng, "greater")


def gaze_stat(x, rng, nperm=4000, reject_uv=None):
    y = C.notch(C.bandpass(x, 0.05, 40.0), 50.0, 30.0)
    n = int(round(3.0 * FS)); g = int(round(0.5 * FS))
    lv, par, keep = [], [], []
    for i in range(min(20, len(y) // n)):
        seg = y[i * n + g:(i + 1) * n - g]
        lv.append(np.median(seg)); par.append(i % 2)
        keep.append(True if reject_uv is None else (seg.max() - seg.min()) < reject_uv)
    lv = np.array(lv); par = np.array(par); keep = np.array(keep)
    a = lv[(par == 1) & keep]; b = lv[(par == 0) & keep]     # 1 = RIGHT, 0 = LEFT
    if len(a) < 3 or len(b) < 3:
        return 1.0, np.nan
    return C.ranksum_perm(a, b, nperm, rng, "greater")


def measure_floor(x, ref_mask=None):
    bb = C.bandpass(x, 0.5, 100.0)
    ib = C.notch(bb, 50.0, 30.0)
    return C.floor_rms_dt(bb, mask=ref_mask), C.floor_rms_dt(ib, mask=ref_mask)


CASES = {
    "blink": dict(rec="blocks-20261202-153301", stat=blink_stat, blk=5.0,
                  ref=lambda nw: C.rest_window_mask(nw, 5.0, 1.0, 0),
                  label="blink burst vs rest (CH1 forehead, 1-4 Hz power)"),
    "gaze_h": dict(rec="gaze-20261202-154540", stat=gaze_stat, blk=3.0,
                   ref=lambda nw: None,
                   label="horizontal gaze L/R (CH7 bipolar, per-block level)"),
}


def case_setup(key):
    cs = CASES[key]
    clean = C.load_single(cs["rec"])
    nw = len(clean) // int(FS)
    return clean, cs["ref"](nw), cs


# ------------------------------------------------- vectorised logistic fit
def logistic_threshold(floors, pdet, ntr, target=0.8, nboot=2000, seed=3):
    """P(det)=target crossing in log10(floor), monotone-decreasing logistic,
    fitted by vectorised grid maximum likelihood; CI by binomial bootstrap."""
    lf = np.log10(np.asarray(floors, float))
    k0 = np.round(np.asarray(pdet, float) * np.asarray(ntr, float)).astype(int)
    nn = np.asarray(ntr, int)
    mus = np.linspace(lf.min() - 1.5, lf.max() + 1.5, 300)
    ss = np.geomspace(0.02, 4.0, 90)
    z = (lf[None, None, :] - mus[:, None, None]) / ss[None, :, None]
    p = np.clip(1.0 / (1.0 + np.exp(z)), 1e-12, 1 - 1e-12)
    lp, lq = np.log(p), np.log1p(-p)                     # (nmu, ns, npts)

    def fit(K):
        ll = K @ lp.reshape(-1, len(lf)).T * 0            # placeholder shape
        ll = (lp.reshape(-1, len(lf)) @ K.T + lq.reshape(-1, len(lf)) @ (nn - K).T)
        best = np.argmax(ll, axis=0)
        mu = mus[best // len(ss)]; s = ss[best % len(ss)]
        return mu + s * np.log(1.0 / target - 1.0)

    thr = fit(k0[None, :].astype(float))[0]
    rng = np.random.default_rng(seed)
    K = rng.binomial(nn, np.clip(k0 / nn, 0, 1), size=(nboot, len(nn))).astype(float)
    bs = fit(K)
    return (10 ** thr, 10 ** np.percentile(bs, 2.5), 10 ** np.percentile(bs, 97.5))
