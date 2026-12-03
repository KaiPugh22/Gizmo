"""Contact-quality-budget helpers. numpy only. FS = 250 Hz exactly."""
import numpy as np

FS = 250.0
CAP = "/Users/kai/Documents/SideProjects/Gizmo/firmware/bc_eye/capture/"
OUT = CAP + "analysis/"


def load_single(name):
    """blink-/blocks-/gaze- csv -> uv array (one channel)."""
    d = np.loadtxt(CAP + name + ".csv", delimiter=",", skiprows=1)
    return d[:, 2].astype(np.float64)


def load_multi(name):
    """multi-* csv -> (n,8) uv array, ch1..ch8."""
    d = np.loadtxt(CAP + name + ".csv", delimiter=",", skiprows=1)
    return d[:, 1:9].astype(np.float64)


# ---------------- FFT zero-phase filtering (no scipy) ----------------

def _pad(x, n):
    return np.concatenate([x[n:0:-1], x, x[-2:-n - 2:-1]])


def fftfilt(x, resp_fn, pad=2048):
    """Apply a frequency response (callable f_hz -> gain) with reflection padding."""
    n = min(pad, len(x) - 2)
    xp = _pad(x, n)
    N = len(xp)
    X = np.fft.rfft(xp)
    f = np.fft.rfftfreq(N, 1.0 / FS)
    y = np.fft.irfft(X * resp_fn(f), N)
    return y[n:n + len(x)]


def _smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def bandpass(x, lo, hi, width=None):
    """Zero-phase band-pass with smooth (raised-cosine-ish) edges."""
    w = width if width is not None else max(0.25, 0.25 * lo)

    def resp(f):
        g = np.ones_like(f)
        if lo is not None and lo > 0:
            g *= _smoothstep((f - (lo - w)) / (2 * w))
        if hi is not None:
            wh = 0.1 * hi
            g *= 1.0 - _smoothstep((f - (hi - wh)) / (2 * wh))
        return g
    return fftfilt(x, resp)


def notch(x, f0=50.0, Q=30.0, nharm=4):
    """Narrow notches at f0 and harmonics; Q sets width (bw = f/Q)."""
    def resp(f):
        g = np.ones_like(f)
        for k in range(1, nharm + 1):
            fk = f0 * k
            if fk >= FS / 2:
                break
            bw = fk / Q
            # gaussian-shaped stopband, ~-60 dB at centre
            g *= 1.0 - np.exp(-0.5 * ((f - fk) / (bw / 2.0)) ** 2)
        return g
    return fftfilt(x, resp)


# ---------------- noise-floor metric ----------------

def floor_rms(x, win_s=1.0):
    """Noise floor = MEDIAN of per-window RMS over NON-OVERLAPPING win_s windows.
    Median makes it robust to blinks / movement transients. x must already be
    whatever band you are defining the floor in."""
    n = int(round(win_s * FS))
    m = (len(x) // n) * n
    w = x[:m].reshape(-1, n)
    w = w - w.mean(axis=1, keepdims=True)
    return float(np.median(np.sqrt((w ** 2).mean(axis=1))))


def floors(x):
    """(broadband floor incl. mains, in-band floor after 50 Hz notch), uV RMS."""
    bb = bandpass(x, 0.5, 100.0)
    ib = notch(bb, 50.0, 30.0)
    return floor_rms(bb), floor_rms(ib)


# ---------------- stats ----------------

def ranksum_perm(a, b, nperm=20000, rng=None, alternative="greater"):
    """Permutation test on the Mann-Whitney rank-sum of a vs b.
    Returns (p_one_sided, U_stat_normalised). alternative 'greater' = a > b."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    na, nb = len(a), len(b)
    allv = np.concatenate([a, b])
    r = _rankdata(allv)
    obs = r[:na].sum()
    if rng is None:
        rng = np.random.default_rng(0)
    idx = np.argsort(rng.random((nperm, na + nb)), axis=1)
    perm = r[idx[:, :na]].sum(axis=1)
    if alternative == "greater":
        p = (np.sum(perm >= obs) + 1) / (nperm + 1)
    elif alternative == "less":
        p = (np.sum(perm <= obs) + 1) / (nperm + 1)
    else:
        c = abs(obs - r.sum() * na / (na + nb))
        p = (np.sum(np.abs(perm - r.sum() * na / (na + nb)) >= c) + 1) / (nperm + 1)
    # normalised effect: AUC
    auc = (obs - na * (na + 1) / 2.0) / (na * nb)
    return float(p), float(auc)


def _rankdata(v):
    s = np.argsort(v, kind="mergesort")
    r = np.empty(len(v), float)
    r[s] = np.arange(1, len(v) + 1)
    # average ties
    vs = v[s]
    i = 0
    while i < len(vs):
        j = i
        while j + 1 < len(vs) and vs[j + 1] == vs[i]:
            j += 1
        if j > i:
            r[s[i:j + 1]] = (i + 1 + j + 1) / 2.0
        i = j + 1
    return r


def bandpower(x, lo, hi):
    """Band power via rFFT of a Hann-windowed, linearly detrended segment (uV^2)."""
    n = len(x)
    t = np.arange(n)
    c = np.polyfit(t, x, 1)
    x = x - np.polyval(c, t)
    w = np.hanning(n)
    X = np.fft.rfft(x * w)
    f = np.fft.rfftfreq(n, 1.0 / FS)
    scale = 2.0 / (FS * (w ** 2).sum())
    psd = scale * np.abs(X) ** 2
    m = (f >= lo) & (f < hi)
    df = f[1] - f[0]
    return float(psd[m].sum() * df)


def floor_rms_dt(x, win_s=1.0, mask=None):
    """Floor metric: median over NON-OVERLAPPING win_s windows of the RMS after
    removing a per-window LINEAR trend (so a held gaze step / slow drift does not
    masquerade as noise). mask selects which windows to use (quiet reference)."""
    n = int(round(win_s * FS))
    m = (len(x) // n) * n
    w = x[:m].reshape(-1, n).copy()
    t = np.arange(n)
    A = np.vstack([t, np.ones(n)]).T
    coef, *_ = np.linalg.lstsq(A, w.T, rcond=None)
    w -= (A @ coef).T
    r = np.sqrt((w ** 2).mean(axis=1))
    if mask is not None:
        r = r[mask[:len(r)]]
    return float(np.median(r))


def rest_window_mask(nwin, blk_s=5.0, win_s=1.0, parity=0):
    """Boolean mask over 1-s windows selecting those fully inside blocks of the
    given parity (0 = even block = rest in the blocks-* protocol)."""
    per = int(round(blk_s / win_s))
    idx = np.arange(nwin)
    return ((idx // per) % 2) == parity
