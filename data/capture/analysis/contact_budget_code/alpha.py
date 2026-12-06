"""Can an alpha budget be inferred? Independent re-test on the quietest data,
then derive the floor an alpha measurement would require."""
import numpy as np, cblib as C

FS = C.FS
rng = np.random.default_rng(11)

def welch(x, nps=1000):
    """Welch PSD with NON-OVERLAPPING Hann windows (no overlap inflation)."""
    n = (len(x)//nps)*nps
    w = np.hanning(nps)
    sc = 2.0/(FS*(w**2).sum())
    segs = x[:n].reshape(-1, nps)
    segs = segs - segs.mean(axis=1, keepdims=True)
    P = sc*np.abs(np.fft.rfft(segs*w, axis=1))**2
    f = np.fft.rfftfreq(nps, 1/FS)
    return f, P.mean(axis=0), P.shape[0]

def alpha_bump(x, lo=8.0, hi=13.0):
    """dB of 8-13 Hz power above a 1/f fit made on 3-30 Hz EXCLUDING 7-14 Hz."""
    y = C.notch(C.bandpass(x, 1.0, 45.0), 50.0, 30.0)
    f, P, nseg = welch(y)
    fit = (f>=3)&(f<=30)&~((f>6.5)&(f<14.5))
    c = np.polyfit(np.log10(f[fit]), np.log10(P[fit]), 1)
    band = (f>=lo)&(f<hi)
    obs = P[band].mean(); bg = (10**np.polyval(c, np.log10(f[band]))).mean()
    df = f[1]-f[0]
    return 10*np.log10(obs/bg), np.sqrt(bg*(hi-lo)), np.sqrt(max(obs-bg,0)*(hi-lo)), nseg, c[0]

def surrogate_null(x, nsur=400):
    """Phase-randomised surrogates: preserve spectrum shape, destroy any
    genuine narrowband peak coherence -> null distribution of the bump."""
    y = C.notch(C.bandpass(x, 1.0, 45.0), 50.0, 30.0)
    out=[]
    for _ in range(nsur):
        X = np.fft.rfft(y)
        ph = rng.uniform(0, 2*np.pi, len(X)); ph[0]=0
        s = np.fft.irfft(np.abs(X)*np.exp(1j*ph), len(y))
        out.append(alpha_bump(s)[0])
    return np.array(out)

print("recording                 win  floor_ib  a8-13bg  bump_dB  null_p95  p_sur  implied_alpha")
rows=[]
for rec, t0, t1 in [("blink-20261202-150417", 0, 90),
                    ("blink-20261202-150906", 0, 120),
                    ("blocks-20261202-152020", 0, 100)]:
    x = C.load_single(rec)
    bb = C.bandpass(x,0.5,100.0); ib = C.notch(bb,50.0,30.0)
    fl = C.floor_rms_dt(ib)
    # pick the quietest contiguous 24 s (non-overlapping 4 s blocks, absolute choice)
    nb = len(ib)//(4*int(FS))
    r = np.array([np.sqrt((ib[i*1000:(i+1)*1000]**2).mean()) for i in range(nb)])
    best = np.argsort(np.convolve(r, np.ones(6)/6, "valid"))[0]
    seg = x[best*1000:(best+6)*1000]
    b, bg, al, ns, slope = alpha_bump(seg)
    nul = surrogate_null(seg, 300)
    p = (np.sum(nul>=b)+1)/(len(nul)+1)
    print("%-24s %3d  %8.1f  %7.2f  %7.2f  %8.2f  %.3f  %7.2f"
          % (rec, ns, fl, bg, b, np.percentile(nul,95), p, al))
    rows.append((rec, fl, bg, b, np.percentile(nul,95), p))

# ---- derived requirement -------------------------------------------------
bgs = np.array([r[2] for r in rows]); fls = np.array([r[1] for r in rows])
nullp95 = float(np.median([r[4] for r in rows]))
k = float(np.median(bgs/fls))
mdd = np.sqrt(10**(nullp95/10.0)-1.0)          # min detectable alpha / background
print("\n8-13 Hz background is %.2f x the in-band floor (median over records)" % k)
print("surrogate null 95th pct bump = %.2f dB -> min detectable alpha RMS = %.2f x background" % (nullp95, mdd))
for A in (5.0, 10.0, 20.0):
    print("  to detect a %4.0f uV-RMS alpha rhythm: 8-13 Hz background <= %5.1f uV  =>  in-band floor <= %5.1f uV"
          % (A, A/mdd, A/mdd/k))
