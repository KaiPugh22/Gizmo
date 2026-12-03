#!/usr/bin/env python
"""How good must electrode contact be before ALPHA is detectable on BC-EYE?

Empirical power simulation: synthetic 10 Hz alpha injected into REAL recorded
BC-EYE noise, analysed with the planned eyes-open / eyes-closed pipeline.

Protocol simulated   4 x (15 s eyes-open = no alpha, 15 s eyes-closed = alpha), 120 s.
Analysis             first 3 s of every block discarded -> 12 s -> six NON-OVERLAPPING
                     2 s windows/block -> 24 open vs 24 closed windows.
                     Statistic per window = 8-13 Hz band power
                     (linear detrend -> Hann -> rFFT -> sum |X|^2 over 8.0-13.0 Hz).
Test                 permutation (label-shuffle) rank-sum, one-sided closed > open.
                     With 24 vs 24 untied ranks the permutation null of the rank sum
                     does not depend on the data, so it is enumerated EXACTLY by DP
                     instead of Monte-Carlo'd; p-values are exact permutation p-values.
Artefact rejection   ABSOLUTE peak threshold on the 1-45 Hz signal, applied when the
                     noise pool is built. Never adapted to the data under test, and
                     3 to 300x above any alpha amplitude simulated, so it cannot
                     reject the effect being measured.
Rationale / caveats: docs, not here. See the agent report for this run.

numpy + matplotlib only (no scipy on this machine). Reuses eogfilt.py for filters.
Writes alpha_detect_sim_{grid.csv,sources.csv,sensitivity.csv,heatmap.png}.
Reads nothing but capture/*.csv; modifies nothing.
"""
import os, sys, csv, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CAP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import eogfilt as E
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

FS, WIN = 250.0, 500          # 250 Hz exactly; 2 s analysis window
NB, NW = 8, 6                 # 8 blocks x 6 windows -> 24 vs 24
N, n1 = NB * NW, (NB // 2) * NW
BLO, BHI = 8.0, 13.0
OFFSETS = [0, 125, 250, 375]  # pool variants at 0 / 0.5 / 1.0 / 1.5 s phase
T_STRICT, T_RELAX, T_DEGR = 150.0, 400.0, 1500.0   # absolute artefact thresholds, uV peak
NREP = 600

# ------------------------------------------------------------------ preprocessing
def notch(x, f0=50.0, Q=30.0, fs=FS):
    """Single biquad notch (UK mains), applied zero-phase forward+reverse."""
    w0 = 2 * np.pi * f0 / fs
    al = np.sin(w0) / (2 * Q)
    b = np.array([1.0, -2 * np.cos(w0), 1.0])
    a = np.array([1 + al, -2 * np.cos(w0), 1 - al])
    b, a = b / a[0], a / a[0]
    return E.lfilter(b, a, E.lfilter(b, a, x)[::-1])[::-1]

def prep(x):
    return notch(E.bandpass(x, FS, 1.0, 45.0, order=2))

def ld1(p):
    return np.asarray(np.genfromtxt(p, delimiter=',', names=True)['uv'], float)

def ldm(p, c):
    return np.asarray(np.genfromtxt(p, delimiter=',', names=True)['ch%d_uv' % c], float)

SOURCES = [   # (name, group, loader)
    ('blink-150906 CH1', 'clean', lambda: ld1(CAP + '/blink-20261202-150906.csv')),
    ('blink-150417 CH1', 'clean', lambda: ld1(CAP + '/blink-20261202-150417.csv')),
    ('multi-160945 CH1', 'clean', lambda: ldm(CAP + '/multi-20261202-160945.csv', 1)),
    ('multi-160945 CH2', 'clean', lambda: ldm(CAP + '/multi-20261202-160945.csv', 2)),
    ('multi-161800 CH1', 'degraded', lambda: ldm(CAP + '/multi-20261202-161800.csv', 1)),
    ('multi-161800 CH2', 'degraded', lambda: ldm(CAP + '/multi-20261202-161800.csv', 2)),
    ('multi-162203 CH1', 'degraded', lambda: ldm(CAP + '/multi-20261202-162203.csv', 1)),
    ('multi-162203 CH2', 'degraded', lambda: ldm(CAP + '/multi-20261202-162203.csv', 2)),
]

f = np.fft.rfftfreq(WIN, 1 / FS)
BM = (f >= BLO) & (f <= BHI)
tt = np.arange(WIN)
Vd = np.vstack([np.ones(WIN), tt]).T
P_DETR = np.eye(WIN) - Vd @ np.linalg.pinv(Vd)
HAN = np.hanning(WIN)
DF = f[1] - f[0]
HNORM = np.sum(HAN ** 2) * FS / 2.0

def spec_band(M):
    """(k,WIN) -> (k,nbin) complex: detrend, Hann, rFFT, keep 8-13 Hz."""
    return np.fft.rfft((M @ P_DETR.T) * HAN, axis=1)[:, BM]

def band_rms(M, lo, hi):
    """(k,WIN) -> (k,) RMS in [lo,hi] Hz from the Hann periodogram."""
    X = np.fft.rfft((M @ P_DETR.T) * HAN, axis=1)
    P = np.abs(X) ** 2 / HNORM
    P[:, 0] /= 2.0
    m = (f >= lo) & (f <= hi)
    return np.sqrt(np.sum(P[:, m], axis=1) * DF)

# ------------------------------------------------------------------ noise pools
print('--- preprocessing recordings ---', flush=True)
src_rows, prepped = [], []
for name, grp, fn in SOURCES:
    x = prep(fn())
    prepped.append((name, grp, x))
    nw = x.size // WIN
    M = x[:nw * WIN].reshape(nw, WIN)
    r45, r813 = band_rms(M, 1, 45), band_rms(M, BLO, BHI)
    pk = np.abs(M).max(axis=1)
    src_rows.append(dict(source=name, group=grp, dur_s=round(x.size / FS, 1), n_2s_win=nw,
                         med_rms_1_45_uv=round(float(np.median(r45)), 1),
                         med_rms_8_13_uv=round(float(np.median(r813)), 2),
                         med_inband_fraction=round(float(np.median(r813 / r45)), 3),
                         clean_win_T150=int((pk <= T_STRICT).sum()),
                         clean_win_T400=int((pk <= T_RELAX).sum()),
                         clean_win_T1500=int((pk <= T_DEGR).sum())))
    print('%-18s %-8s %5.0fs  %3d win  med rms(1-45) %7.1f  rms(8-13) %6.2f '
          '(%.0f%% in band)  clean@150/400/1500 = %d/%d/%d'
          % (name, grp, x.size / FS, nw, np.median(r45), np.median(r813),
             100 * np.median(r813 / r45), (pk <= T_STRICT).sum(),
             (pk <= T_RELAX).sum(), (pk <= T_DEGR).sum()), flush=True)

class Pool:
    """Artefact-screened 2 s noise windows: band spectra + labelling RMS."""
    def __init__(self, label, groups, thresh):
        self.label, self.thresh = label, thresh
        self.S, self.R, self.I, self.src, self.k = {}, {}, {}, {}, {}
        for o in OFFSETS:
            S, R, I, sr, kk = [], [], [], [], []
            for si, (name, grp, x) in enumerate(prepped):
                if grp not in groups:
                    continue
                nw = (x.size - o) // WIN
                M = x[o:o + nw * WIN].reshape(nw, WIN)
                ok = np.abs(M).max(axis=1) <= thresh
                if not ok.any():
                    continue
                S.append(spec_band(M[ok]))
                R.append(band_rms(M[ok], 1, 45))
                I.append(band_rms(M[ok], BLO, BHI))
                sr.append(np.full(ok.sum(), si))
                kk.append(np.flatnonzero(ok))
            self.S[o] = np.concatenate(S)
            self.R[o] = np.concatenate(R)
            self.I[o] = np.concatenate(I)
            self.src[o] = np.concatenate(sr)
            self.k[o] = np.concatenate(kk)
        self.blocks = {}
        for o in OFFSETS:      # time-contiguous runs of NW clean windows, same source
            sr, kk = self.src[o], self.k[o]
            order = np.lexsort((kk, sr))
            b = []
            for i in range(len(order) - NW + 1):
                s = order[i:i + NW]
                if np.all(sr[s] == sr[s[0]]) and np.all(np.diff(kk[s]) == 1):
                    b.append(s)
            self.blocks[o] = b
        self.usable = [o for o in OFFSETS if self.S[o].shape[0] >= N]
        print('pool %-22s thresh %6.0f uV : %s windows/offset, %s contiguous blocks, '
              'med rms %.1f uV' % (self.label, thresh,
              '/'.join(str(self.S[o].shape[0]) for o in OFFSETS),
              '/'.join(str(len(self.blocks[o])) for o in OFFSETS),
              np.median(np.concatenate([self.R[o] for o in OFFSETS]))), flush=True)

print('\n--- noise pools ---', flush=True)
POOL = {'strict': Pool('clean/T150 (primary)', {'clean'}, T_STRICT),
        'relax':  Pool('clean/T400', {'clean'}, T_RELAX),
        'degr':   Pool('degraded/T1500', {'degraded'}, T_DEGR)}

# ------------------------------------------------------------------ alpha bank
print('\n--- alpha bank (8-12 Hz filtered noise, unit RMS) ---', flush=True)
rng0 = np.random.default_rng(20261202)
NBANK, BLEN = 24, int(150 * FS)
bw = []
for i in range(NBANK):
    a = E.bandpass(rng0.standard_normal(BLEN), FS, 8.0, 12.0, order=2)
    bw.append(a / np.std(a))
bank = np.array(bw)
nbw = bank.shape[1] // WIN
BS = spec_band(bank[:, :nbw * WIN].reshape(-1, WIN)).reshape(NBANK, nbw, -1)
CHUNKS = np.array([(i, j) for i in range(NBANK) for j in range(nbw - NW + 1)])
print('%d realisations x %d s -> %d contiguous 12 s chunks' % (NBANK, BLEN / FS, len(CHUNKS)))

# ------------------------------------------- exact permutation null for the rank sum
SMAX = n1 * N - n1 * (n1 - 1) // 2
cnt = np.zeros((n1 + 1, SMAX + 1))
cnt[0, 0] = 1.0
for v in range(1, N + 1):
    for kk_ in range(min(n1, v), 0, -1):
        cnt[kk_, v:] += cnt[kk_ - 1, :SMAX + 1 - v]
null = cnt[n1]
tot = null.sum()
UPPER = np.cumsum(null[::-1])[::-1] / tot
LOWER = np.cumsum(null) / tot
print('\nexact permutation null of rank sum: mean %.1f sd %.2f ; '
      'one-sided p<0.01 needs S >= %d (AUC >= %.3f)'
      % (np.dot(np.arange(SMAX + 1), null) / tot,
         np.sqrt(np.dot((np.arange(SMAX + 1) - n1 * (N + 1) / 2) ** 2, null) / tot),
         int(np.argmax(UPPER < 0.01)),
         (int(np.argmax(UPPER < 0.01)) - n1 * (n1 + 1) / 2) / (n1 * n1)), flush=True)

def pvals(S):
    Si = np.clip(np.round(S).astype(int), 0, SMAX)
    p1 = UPPER[Si]
    return p1, np.minimum(1.0, 2 * np.minimum(p1, LOWER[Si]))

def exact_null(nblk):
    """Exact permutation null of the rank sum for nblk blocks (half closed)."""
    Nn, k1 = nblk * NW, (nblk // 2) * NW
    sm = k1 * Nn - k1 * (k1 - 1) // 2
    c = np.zeros((k1 + 1, sm + 1)); c[0, 0] = 1.0
    for v in range(1, Nn + 1):
        for kk_ in range(min(k1, v), 0, -1):
            c[kk_, v:] += c[kk_ - 1, :sm + 1 - v]
    nl = c[k1]
    return Nn, k1, sm, np.cumsum(nl[::-1])[::-1] / nl.sum()

# ------------------------------------------------------------------ one batch of runs
def run_batch(nrep, arms, pool='strict', floor=None, contiguous=False, duty=NW, rng=None):
    """floor=None -> leave the pool at its NATIVE amplitude.
    duty<NW -> alpha present in only `duty` of the 6 windows of each closed block."""
    rng = rng or np.random.default_rng(0)
    P = POOL[pool]
    S = np.full(nrep, np.nan); mr = np.full(nrep, np.nan); mi = np.full(nrep, np.nan)
    cand = [o for o in P.usable if (not contiguous or len(P.blocks[o]) >= NB)]
    if not cand:
        return S, mr, mi
    for r in range(nrep):
        o = cand[rng.integers(len(cand))]
        if contiguous:
            pick = rng.choice(len(P.blocks[o]), size=NB, replace=False)
            idx = np.concatenate([P.blocks[o][i] for i in pick])
            if np.unique(idx).size < N:          # blocks overlapped -> redraw this rep
                continue
        else:
            idx = rng.choice(P.S[o].shape[0], size=N, replace=False)   # distinct windows
        base = np.median(P.R[o][idx])
        sc = 1.0 if floor is None else floor / base      # ONE factor: keeps real spread
        mr[r], mi[r] = base * sc, np.median(P.I[o][idx]) * sc
        X = P.S[o][idx] * sc
        if arms > 0:
            A = np.empty_like(X[:n1])
            for b in range(NB // 2):
                ci, cj = CHUNKS[rng.integers(len(CHUNKS))]
                A[b * NW:(b + 1) * NW] = BS[ci, cj:cj + NW]
                if duty < NW:
                    off = rng.choice(NW, size=NW - duty, replace=False)
                    A[b * NW + off] = 0.0
            X[n1:] += arms * A
        pw = np.sum(np.abs(X) ** 2, axis=1)
        rk = np.empty(N); rk[np.argsort(pw, kind='stable')] = np.arange(1, N + 1)
        S[r] = rk[n1:].sum()
    return S, mr, mi

def rates(S):
    S = S[~np.isnan(S)]
    if S.size == 0:
        return float('nan'), float('nan'), 0
    p1, p2 = pvals(S)
    return float(np.mean(p1 < 0.01)), float(np.mean(p2 < 0.01)), int(S.size)

def run_long(nrep, arms, nblk, pool, floor, rng):
    """Same simulation with nblk blocks (nblk*15 s protocol) instead of 8."""
    Nn, k1, sm, UP = exact_null(nblk)
    P = POOL[pool]
    cand = [o for o in OFFSETS if P.S[o].shape[0] >= Nn]
    if not cand:
        return float('nan')
    out = []
    for r in range(nrep):
        o = cand[rng.integers(len(cand))]
        idx = rng.choice(P.S[o].shape[0], size=Nn, replace=False)
        sc = floor / np.median(P.R[o][idx])
        Z = P.S[o][idx] * sc
        if arms > 0:
            A = np.empty_like(Z[:k1])
            for b in range(nblk // 2):
                ci, cj = CHUNKS[rng.integers(len(CHUNKS))]
                A[b * NW:(b + 1) * NW] = BS[ci, cj:cj + NW]
            Z[k1:] += arms * A
        pw = np.sum(np.abs(Z) ** 2, axis=1)
        rk = np.empty(Nn); rk[np.argsort(pw, kind='stable')] = np.arange(1, Nn + 1)
        out.append(rk[k1:].sum())
    return float(np.mean(UP[np.clip(np.round(np.array(out)).astype(int), 0, sm)] < 0.01))

# ------------------------------------------------------------------ main grid
FLOORS = [8, 12, 15, 20, 25, 30, 40, 60, 100, 150]
ARMS = [0, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 25, 30, 40, 50]
print('\n--- main grid: %d floors x %d alpha amplitudes x %d reps ---'
      % (len(FLOORS), len(ARMS), NREP), flush=True)
rng = np.random.default_rng(7)
R1 = np.zeros((len(ARMS), len(FLOORS))); R2 = np.zeros_like(R1)
INB = np.zeros(len(FLOORS))
rows = []
for j, fl in enumerate(FLOORS):
    for i, a in enumerate(ARMS):
        S, mr, mi = run_batch(NREP, a, 'strict', floor=fl, rng=rng)
        r1, r2, nn = rates(S)
        R1[i, j], R2[i, j] = r1, r2
        INB[j] = float(np.nanmedian(mi))
        rows.append(dict(noise_floor_rms_1_45_uv=fl,
                         inband_noise_rms_8_13_uv=round(INB[j], 2),
                         alpha_rms_uv=a, alpha_pp_uv=round(a * 2 * np.sqrt(2), 1),
                         n_runs=nn, det_rate_p01_1sided=round(r1, 4),
                         det_rate_p01_2sided=round(r2, 4)))
    print('floor %4d uV (in-band %5.2f uV): %s' % (fl, INB[j],
          ' '.join('%.2f' % v for v in R1[:, j])), flush=True)

with open(HERE + '/alpha_detect_sim_grid.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
with open(HERE + '/alpha_detect_sim_sources.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(src_rows[0].keys())); w.writeheader(); w.writerows(src_rows)

def thresh_at(col, target):
    """Smallest alpha RMS reaching `target` detection rate (log-linear interp)."""
    a = np.array(ARMS, float); y = R1[:, col]
    hit = np.flatnonzero(y >= target)
    if hit.size == 0:
        return float('nan')
    i = hit[0]
    if i == 0:
        return a[0]
    x0, x1, y0, y1 = a[i - 1], a[i], y[i - 1], y[i]
    if y1 == y0:
        return x1
    return float(np.exp(np.log(x0) + (target - y0) / (y1 - y0) * (np.log(x1) - np.log(x0))))

print('\n--- protocol length: 120 s (8 blocks) vs 240 s (16 blocks), relax pool ---', flush=True)
LONG_A = [a for a in ARMS if a <= 20]
LONG12 = [run_long(600, a, 16, 'relax', 12, np.random.default_rng(41)) for a in LONG_A]
SHORT12 = [run_long(600, a, 8, 'relax', 12, np.random.default_rng(41)) for a in LONG_A]
for a, s8, s16 in zip(LONG_A, SHORT12, LONG12):
    print('  floor 12 uV  alpha %5.1f uV rms (%5.1f p-p): 120 s %.3f   240 s %.3f'
          % (a, a * 2 * np.sqrt(2), s8, s16), flush=True)
with open(HERE + '/alpha_detect_sim_protocol_length.csv', 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['noise_floor_rms_1_45_uv', 'alpha_rms_uv', 'alpha_pp_uv',
                'det_rate_120s_8blocks', 'det_rate_240s_16blocks'])
    for a, s8, s16 in zip(LONG_A, SHORT12, LONG12):
        w.writerow([12, a, round(a * 2 * np.sqrt(2), 1), round(s8, 4), round(s16, 4)])

T80 = [thresh_at(j, 0.80) for j in range(len(FLOORS))]
T95 = [thresh_at(j, 0.95) for j in range(len(FLOORS))]
print('\nsmallest alpha RMS for 80%% / 95%% detection (p<0.01, one-sided):')
for j, fl in enumerate(FLOORS):
    print('  floor %4d uV  in-band %5.2f uV   80%%: %5.1f uV rms (%5.1f uV p-p)'
          '   95%%: %5.1f uV rms (%5.1f uV p-p)'
          % (fl, INB[j], T80[j], T80[j] * 2 * np.sqrt(2), T95[j], T95[j] * 2 * np.sqrt(2)))

# ------------------------------------------------------------------ sensitivity
print('\n--- sensitivity / assumption checks ---', flush=True)
sens = []
def one(case, **kw):
    r1, r2, nn = rates(run_batch(400, rng=np.random.default_rng(11), **kw)[0])
    sens.append(dict(case=case, alpha_rms_uv=kw.get('arms'), pool=kw.get('pool', 'strict'),
                     floor_uv=kw.get('floor'), n_runs=nn,
                     det_rate_1sided=round(r1, 3), det_rate_2sided=round(r2, 3)))
    print('  %-52s n=%3d  rate %.3f (2-sided %.3f)' % (case, nn, r1, r2), flush=True)

for fl in (15, 30):
    for a in (3, 5, 7, 10, 15):
        one('independent windows, T400 pool, floor %d, a=%g' % (fl, a),
            arms=a, pool='relax', floor=fl)
        one('CONTIGUOUS 12 s blocks, T400 pool, floor %d, a=%g' % (fl, a),
            arms=a, pool='relax', floor=fl, contiguous=True)
for a in (5, 10, 15, 20):
    one('burst duty 4/6 windows, strict pool, floor 20, a=%g' % a,
        arms=a, pool='strict', floor=20, duty=4)
    one('burst duty 3/6 windows, strict pool, floor 20, a=%g' % a,
        arms=a, pool='strict', floor=20, duty=3)
for a in (0, 10, 20, 30, 50, 80):
    one('NATIVE degraded pool (no rescaling), a=%g' % a, arms=a, pool='degr', floor=None)
    one('scaled-clean matched to degraded floor, a=%g' % a, arms=a, pool='strict', floor=140)
with open(HERE + '/alpha_detect_sim_sensitivity.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(sens[0].keys())); w.writeheader(); w.writerows(sens)

_, _, mi_nat = run_batch(200, 0, 'degr', floor=None, rng=np.random.default_rng(3))
_, mr_nat, _ = run_batch(200, 0, 'degr', floor=None, rng=np.random.default_rng(3))
print('  native degraded pool: broadband %.0f uV, in-band %.1f uV'
      % (np.nanmedian(mr_nat), np.nanmedian(mi_nat)))

# ------------------------------------------------------------------ plot
SEQ = ['#cde2fb', '#b7d3f6', '#9ec5f4', '#86b6ef', '#6da7ec', '#5598e7',
       '#3987e5', '#2a78d6', '#256abf', '#1c5cab', '#184f95', '#104281', '#0d366b']
CMAP = LinearSegmentedColormap.from_list('seq_blue', SEQ)
SURF, INK, INK2 = '#fcfcfb', '#0b0b0b', '#52514e'
SER = ['#2a78d6', '#eb6834', '#1baf7a']

fig, (axh, axl) = plt.subplots(1, 2, figsize=(15.0, 7.2), facecolor=SURF,
                               gridspec_kw=dict(width_ratios=[1.25, 1.0], wspace=0.26))
fig.subplots_adjust(left=0.062, right=0.975, top=0.845, bottom=0.115)
for ax in (axh, axl):
    ax.set_facecolor(SURF)
    for sp in ax.spines.values():
        sp.set_color('#d8d7d2')
    ax.tick_params(colors=INK2, labelsize=9, length=3)

ai = np.array(ARMS, float)
ai[0] = 0.7                               # place the alpha=0 null row on the log axis
im = axh.pcolormesh(np.arange(len(FLOORS) + 1), np.arange(len(ARMS) + 1), R1,
                    cmap=CMAP, vmin=0, vmax=1, edgecolors=SURF, linewidth=1.0)
for i in range(len(ARMS)):
    for j in range(len(FLOORS)):
        axh.text(j + 0.5, i + 0.5, ('%.2f' % R1[i, j]).lstrip('0') or '0',
                 ha='center', va='center', fontsize=6.6,
                 color='#f0efec' if R1[i, j] > 0.6 else INK2)
axh.contour(np.arange(len(FLOORS)) + 0.5, np.arange(len(ARMS)) + 0.5, R1,
            levels=[0.8], colors=['#e34948'], linewidths=2.2)
for xv in (1, 6):
    axh.plot([xv, xv], [0, len(ARMS)], color=INK, lw=1.2, ls=(0, (4, 3)), zorder=5)
axh.annotate('floor achieved so far, 12-30 uV', xy=(3.5, len(ARMS)), xytext=(3.5, len(ARMS) + 0.75),
             ha='center', va='bottom', fontsize=8.6, color=INK,
             arrowprops=dict(arrowstyle='-[, widthB=7.3, lengthB=0.45', color=INK, lw=1.0))
axh.set_ylim(0, len(ARMS) + 1.9)
axh.set_xticks(np.arange(len(FLOORS)) + 0.5)
axh.set_xticklabels(['%d\n(%.1f)' % (fl, INB[j]) for j, fl in enumerate(FLOORS)], fontsize=8)
axh.set_yticks(np.arange(len(ARMS)) + 0.5)
axh.set_yticklabels(['0 (null)' if a == 0 else ('%g' % a) for a in ARMS], fontsize=8)
axh.set_xlabel('background noise floor, uV RMS 1-45 Hz\n(in-band 8-13 Hz RMS in brackets)',
               color=INK2, fontsize=9.5)
axh.set_ylabel('injected alpha, uV RMS', color=INK2, fontsize=9.5)
axh.set_title('Detection probability (p < 0.01) ; red line = 80%',
              color=INK, fontsize=11, loc='left', pad=8)
cb = fig.colorbar(im, ax=axh, pad=0.015, fraction=0.045)
cb.set_label('fraction of %d runs with p < 0.01' % NREP, color=INK2, fontsize=9)
cb.ax.tick_params(colors=INK2, labelsize=8)
cb.outline.set_edgecolor('#d8d7d2')

axl.axvspan(3.5, 17.7, color=SER[2], alpha=0.10, lw=0, zorder=1)
axl.axvspan(1.8, 5.3, color='#eda100', alpha=0.17, lw=0, zorder=1)
axl.text(7.9, 0.30, 'typical occipital alpha\n10-50 uV p-p', fontsize=8.6,
         color='#0f6b4c', ha='center', zorder=3)
axl.text(2.55, 0.62, 'typical frontal\n5-15 uV p-p', fontsize=8.6, color='#8a5f00',
         ha='center', zorder=3)
curves = [(1, 'floor 12 uV, 120 s', SER[0], '-'), (3, 'floor 20 uV, 120 s', SER[1], '-'),
          (5, 'floor 30 uV, 120 s', SER[2], '-')]
for j, lab, col, ls in curves:
    axl.plot(ai, R1[:, j], color=col, lw=2.0, ls=ls, marker='o', ms=4.5,
             mec=SURF, mew=1.2, label=lab, zorder=4)
def _x80(a_list, y):
    y = np.asarray(y, float); a = np.asarray(a_list, float)
    h = np.flatnonzero(y >= 0.80)
    if h.size == 0 or h[0] == 0:
        return float('nan')
    i = h[0]
    return float(np.exp(np.log(a[i-1]) + (0.80 - y[i-1]) / (y[i] - y[i-1])
                        * (np.log(a[i]) - np.log(a[i-1]))))
SHIFT = _x80(LONG_A, SHORT12) / _x80(LONG_A, LONG12)
axl.annotate('doubling the run to 240 s\nshifts these curves left\nby %.2fx in amplitude' % SHIFT,
             xy=(0.035, 0.955), xycoords='axes fraction', fontsize=8.6, color=INK2,
             va='top', ha='left')
axl.axhline(0.8, color='#e34948', lw=1.4, ls=(0, (5, 3)), zorder=2)
axl.text(44, 0.815, '80% detection', color='#e34948', fontsize=8.4, va='bottom', ha='right')
axl.axhline(0.01, color=INK2, lw=0.9, ls=(0, (2, 2)), zorder=2)
axl.text(44, 0.035, 'nominal false-positive rate 0.01', color=INK2, fontsize=8, ha='right')
axl.set_xscale('log')
axl.set_xticks([1, 2, 3, 5, 10, 20, 50])
axl.set_xticklabels(['1', '2', '3', '5', '10', '20', '50'])
axl.set_xlim(0.65, 56)
axl.set_ylim(-0.03, 1.06)
axl.grid(axis='y', color='#eceae4', lw=0.9)
axl.set_axisbelow(True)
axl.set_xlabel('injected alpha, uV RMS', color=INK2, fontsize=9.5)
axl.set_ylabel('detection probability (p < 0.01)', color=INK2, fontsize=9.5)
axl.set_title('Detection vs alpha amplitude, at the floors already achieved',
              color=INK, fontsize=11, loc='left', pad=8)
axl.legend(frameon=False, fontsize=8.6, loc='lower right', labelcolor=INK2,
           bbox_to_anchor=(1.0, 0.07))

fig.suptitle('BC-EYE: how quiet must contact be before alpha is detectable?\n'
             'Synthetic 8-12 Hz alpha injected into REAL recorded BC-EYE noise; '
             '4 x (15 s eyes-open / 15 s eyes-closed); 24 vs 24 non-overlapping 2 s windows; '
             'permutation rank-sum, one-sided',
             color=INK, fontsize=10.5, x=0.012, ha='left', y=0.975, va='top')
fig.savefig(HERE + '/alpha_detect_sim_heatmap.png', dpi=150, facecolor=SURF)
print('\nwrote alpha_detect_sim_{grid,sources,sensitivity,protocol_length}.csv '
      'and alpha_detect_sim_heatmap.png')
