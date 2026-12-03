"""Minimal zero-phase Butterworth (numpy only). scipy is not installed."""
import numpy as np

def _butter_poles(n):
    k = np.arange(1, n + 1)
    return np.exp(1j * np.pi * (2 * k + n - 1) / (2 * n))

def butter_ba(order, fc_hz, fs, btype):
    """Digital Butterworth via bilinear transform with pre-warping. Returns (b, a)."""
    fs = float(fs)
    wc = 2.0 * fs * np.tan(np.pi * fc_hz / fs)      # pre-warped analog cutoff
    p = _butter_poles(order)
    if btype == 'low':
        ap, az, ag = wc * p, np.array([]), wc ** order
    elif btype == 'high':
        ap, az, ag = wc / p, np.zeros(order), 1.0
    else:
        raise ValueError(btype)
    K = 2.0 * fs
    dp = (1 + ap / K) / (1 - ap / K)
    dz = (1 + az / K) / (1 - az / K) if az.size else np.array([])
    nz = order - dz.size
    dz = np.concatenate([dz, -np.ones(nz)])         # bilinear sends s=inf to z=-1
    b = np.real(np.poly(dz))
    a = np.real(np.poly(dp))
    # normalise gain: DC for lowpass, Nyquist for highpass
    z0 = 1.0 if btype == 'low' else -1.0
    g = np.polyval(b, z0) / np.polyval(a, z0)
    b = b / g
    return b, a

def lfilter(b, a, x):
    b = np.asarray(b, float) / a[0]
    a = np.asarray(a, float) / a[0]
    n = len(b)
    y = np.zeros_like(x, dtype=float)
    xb = np.zeros(n)
    yb = np.zeros(n)
    for i in range(x.size):
        xb[1:] = xb[:-1]; xb[0] = x[i]
        acc = float(np.dot(b, xb)) - float(np.dot(a[1:], yb[:n - 1]))
        yb[1:] = yb[:-1]; yb[0] = acc
        y[i] = acc
    return y

def filtfilt(b, a, x, pad=None):
    """Zero-phase, odd-reflection padded."""
    if pad is None:
        pad = min(3 * max(len(a), len(b)) * 10, x.size - 1)
    xs = np.concatenate([2 * x[0] - x[pad:0:-1], x, 2 * x[-1] - x[-2:-pad - 2:-1]])
    y = lfilter(b, a, xs)
    y = lfilter(b, a, y[::-1])[::-1]
    return y[pad:pad + x.size]

def bandpass(x, fs, lo, hi, order=2):
    bh, ah = butter_ba(order, lo, fs, 'high')
    bl, al = butter_ba(order, hi, fs, 'low')
    return filtfilt(bl, al, filtfilt(bh, ah, x))

def load1(path):
    d = np.genfromtxt(path, delimiter=',', names=True)
    uv = np.asarray(d['uv'], float)
    t = np.arange(uv.size) / 250.0
    return t, uv
