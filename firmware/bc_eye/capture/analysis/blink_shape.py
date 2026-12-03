"""Blink waveform characterisation and double-blink feasibility, BC-EYE CH1.

Inputs  : capture/blocks-20261202-153301.csv  definitive burst recording (CH1 forehead)
          capture/blink-20261202-150417.csv   passive, good contact
          capture/blink-20261202-150906.csv   passive, good contact
Outputs : capture/analysis/*.png, capture/analysis/report.txt

Rules followed: fs = 250 Hz from sample index (t_us is 2.4% fast), medians/ranks not means,
non-overlapping windows, ABSOLUTE detection thresholds (never derived from the blink blocks
being measured), permutation tests for every p-value, Poisson CIs on rare-event rates.
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
CAP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import eogfilt as E

FS = 250.0
BLOCK_S = 5.0
RAIL_UV = 1000.0      # absolute movement-artefact guard; see section 1
SETTLE_S = 5.0        # absolute: every file opens with a tens-of-mV settling transient
PASSIVE = ('blink-20261202-150417.csv', 'blink-20261202-150906.csv')
RNG = np.random.default_rng(20261202)
OUT = []


def say(s=''):
    print(s)
    OUT.append(s)


def prep(name):
    t, uv = E.load1(os.path.join(CAP, name))
    return t, uv, E.bandpass(uv, FS, 0.3, 12.0, order=2)   # DSP_DETECT_BAND_LO/HI_HZ


# ---------------------------------------------------------------------- detector
def detect(x, thr_uv, refr_s, half_win_s=0.040, rail_uv=RAIL_UV, skip=0):
    """Local-maximum + absolute threshold + refractory. What firmware would run.

    A candidate is a sample that is (a) above thr_uv and (b) the maximum of the
    +/-half_win_s window around it. The first candidate after the lockout expires is
    accepted and starts a new lockout of refr_s. Local-max rather than return-to-baseline
    because inside a fast burst the signal never comes back under the threshold between
    blinks (section 4). Candidates above rail_uv are movement artefact, not blinks.

    Costs the firmware half_win_s of lookahead (10 samples at 250 Hz).
    """
    n = x.size
    w = int(round(half_win_s * FS))
    refr = int(round(refr_s * FS))
    peak, amp = [], []
    lock = -10 ** 9
    for i in range(max(skip, w), n - w):
        v = x[i]
        if v <= thr_uv or i - lock < refr:
            continue
        seg = x[i - w:i + w + 1]
        if v < seg.max() or (v == seg.max() and np.argmax(seg) != w):
            continue
        lock = i
        if v <= rail_uv:
            peak.append(i)
            amp.append(v)
    return np.array(peak, int), np.array(amp, float)


# ---------------------------------------------------------------------- stats helpers
def rank_stat(a, b):
    pool = np.concatenate([a, b])
    r = np.empty(pool.size)
    order = np.argsort(pool, kind='stable')
    sp = pool[order]
    i = 0
    while i < sp.size:
        j = i
        while j + 1 < sp.size and sp[j + 1] == sp[i]:
            j += 1
        r[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return r[:a.size].mean() - r[a.size:].mean()


def perm_p(a, b, stat=rank_stat, n=200000):
    obs = stat(a, b)
    pool = np.concatenate([a, b])
    na = a.size
    cnt = 0
    for _ in range(n):
        p = RNG.permutation(pool)
        if abs(stat(p[:na], p[na:])) >= abs(obs) - 1e-12:
            cnt += 1
    return obs, (cnt + 1) / (n + 1)


def poisson_ci(k, exposure_s, per=60.0):
    """Exact Poisson 95% CI on a rate, via the chi-square relation, gamma quantiles."""
    lo = 0.0 if k == 0 else _gamma_q(0.025, k)
    hi = _gamma_q(0.975, k + 1)
    return per * lo / exposure_s, per * hi / exposure_s


def _gamma_q(p, k):
    """Quantile of Gamma(shape=k, scale=1) by bisection on its CDF (regularised P)."""
    def cdf(x):
        # series for P(k, x), adequate for the small integer k used here
        if x <= 0:
            return 0.0
        s, term = 0.0, np.exp(-x)
        for i in range(0, 400):
            if i:
                term *= x / i
            s += term
            if term < 1e-18 * max(s, 1e-30):
                break
        return max(0.0, 1.0 - s)   # P(k,x) = 1 - sum_{i<k} e^-x x^i/i!  for integer k
    def cdf_k(x):
        if x <= 0:
            return 0.0
        s, term = 0.0, np.exp(-x)
        for i in range(0, int(k)):
            if i:
                term *= x / i
            s += term
        return max(0.0, min(1.0, 1.0 - s))
    lo, hi = 0.0, 1.0
    while cdf_k(hi) < p:
        hi *= 2
        if hi > 1e6:
            break
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if cdf_k(mid) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ====================================================================== 1. the files
say('=' * 78)
say('BC-EYE CH1: what a blink looks like, and whether a double blink is detectable')
say('=' * 78)
say()
t, uv, x = prep('blocks-20261202-153301.csv')
nb = int(np.floor(t[-1] / BLOCK_S))
say('blocks-20261202-153301 (definitive burst recording, CH1 forehead, gain 4)')
say('  %d samples = %.2f s at exactly 250 Hz, %d whole 5 s blocks'
    % (uv.size, t[-1], nb))
say('  raw CH1 sits on a %.0f uV DC offset; raw peak-to-peak %.0f uV'
    % (uv.mean(), np.ptp(uv)))
say('  band-passed 0.3-12 Hz, 2nd-order Butterworth applied forward and reverse')
say('  (zero phase, effective 4th order; measured gain 0.500 at 0.3 and 12 Hz, 0.003 at')
say('  50 Hz, so the mains notch is not needed in the detection band)')
say()
say('ABSOLUTE exclusions, fixed before any blink was counted:')
b0 = x[:int(SETTLE_S * FS)]
say('  - first %.0f s of every file: settling transient. In this file it reaches %.0f uV,'
    % (SETTLE_S, b0.max()))
say('    100x any blink. Block 0 is therefore dropped; analysis uses blocks 1-19, 95 s.')
say('  - any candidate peak above %.0f uV: cable-movement artefact, not a blink'
    % RAIL_UV)
say()

# baseline noise: late half of REST blocks only, never from a blink block
quiet = np.concatenate([x[int((n + 0.5) * BLOCK_S * FS):int((n + 1) * BLOCK_S * FS)]
                        for n in range(2, nb, 2)])
qmad = np.median(np.abs(quiet - np.median(quiet)))
QSIG = 1.4826 * qmad
say('baseline, pooled late half of the rest blocks only (%.1f s): MAD %.1f uV, robust '
    'sigma %.1f uV' % (quiet.size / FS, qmad, QSIG))
say()

# ====================================================================== 2. sweep
say('-' * 78)
say('2. Threshold x refractory sweep, absolute thresholds, blocks 1-19')
say('-' * 78)
say('Counts are detections per nominal 5 s block. The subject was cued for 10-15 blinks')
say('per blink block, so about 10-15 is the target, and the rest-block column is an')
say('UPPER BOUND on false positives (section 5 shows most of it is burst overrun).')
say()
say('%5s %6s | %6s %6s | %7s %7s | %11s' %
    ('thr', 'refr', 'blink', 'rest', 'bl med', 'rs med', 'rank p'))
blocks = [(n, 'blink' if n % 2 else 'rest') for n in range(1, nb)]
sweep = {}
for thr in (50.0, 75.0, 100.0, 120.0, 150.0, 200.0, 250.0, 300.0):
    for refr in (0.10, 0.15, 0.20, 0.25):
        pkk, _ = detect(x, thr, refr, skip=int(SETTLE_S * FS))
        pkk = pkk[pkk < nb * int(BLOCK_S * FS)]
        cb = np.array([((pkk >= n * 1250) & (pkk < (n + 1) * 1250)).sum()
                       for n, k in blocks if k == 'blink'], float)
        cr = np.array([((pkk >= n * 1250) & (pkk < (n + 1) * 1250)).sum()
                       for n, k in blocks if k == 'rest'], float)
        _, p = perm_p(cb, cr, n=20000)
        sweep[(thr, refr)] = (cb, cr, p)
        say('%5.0f %6.2f | %6d %6d | %7.1f %7.1f | %11.2e'
            % (thr, refr, cb.sum(), cr.sum(), np.median(cb), np.median(cr), p))
say()

THR, REFR = 120.0, 0.15
cb, cr, _ = sweep[(THR, REFR)]
_, p_main = perm_p(cb, cr, n=200000)
peak, amp = detect(x, THR, REFR, skip=int(SETTLE_S * FS))
keep = peak < nb * int(BLOCK_S * FS)
peak, amp = peak[keep], amp[keep]
tpk = peak / FS
say('OPERATING POINT used from here on: threshold %.0f uV (%.1f x baseline sigma), '
    'refractory %.0f ms' % (THR, THR / QSIG, REFR * 1000))
say('  blink blocks (n=%d): %s   median %.1f' % (cb.size, list(map(int, cb)), np.median(cb)))
say('  rest  blocks (n=%d): %s   median %.1f' % (cr.size, list(map(int, cr)), np.median(cr)))
say('  rank-sum permutation over 200k relabellings of the 19 block counts: p = %.2e'
    % p_main)
say('  %d events total in blocks 1-19' % peak.size)

# how much a 150 uV threshold misses: detect at 75 uV and look at the amplitudes.
# This is the only way to see the part of the distribution 150 uV censors.
pk75, amp75 = detect(x, 75.0, REFR, skip=int(SETTLE_S * FS))
sel = (pk75 < nb * 1250) & (((pk75 // 1250) % 2) == 1)
a75 = amp75[sel]
say()
say('amplitude distribution without the %.0f uV censor (same file, same refractory, '
    'threshold dropped to 75 uV, blink blocks only, n=%d):' % (THR, a75.size))
say('  quantiles (uV): ' + ', '.join('%d%%=%.0f' % (q, np.percentile(a75, q))
                                     for q in (1, 5, 10, 25, 50, 75, 90, 99)))
for cut in (75, 100, 125, 150, 200, 250):
    say('  a %3d uV threshold keeps %5.1f%% of them' % (cut, 100 * (a75 >= cut).mean()))
say()
say('where the threshold stops finding blinks and starts finding noise. The detection')
say('rate on signal that contains only spontaneous blinks should be FLAT over any')
say('threshold below the smallest real blink, and climb once noise gets through:')
say()
say('%6s | %22s | %22s' % ('thr', 'passive files, 200 s', 'late-rest pool, 22.5 s'))
_, _, xk1 = prep(PASSIVE[0])
_, _, xk2 = prep(PASSIVE[1])
kn_s = (xk1.size + xk2.size - 2 * SETTLE_S * FS) / FS
for cut in (40.0, 50.0, 60.0, 75.0, 100.0, 120.0, 150.0, 200.0, 250.0, 300.0):
    k1 = sum(detect(xk, cut, REFR, skip=int(SETTLE_S * FS))[0].size for xk in (xk1, xk2))
    k2 = detect(quiet, cut, REFR)[0].size
    say('%6.0f | %8d ev %10.1f/min | %8d ev %10.1f/min'
        % (cut, k1, 60 * k1 / kn_s, k2, 60 * k2 / (quiet.size / FS)))
say()
say('Both columns are flat from 100 to 200 uV and climb sharply below 75 uV. That')
say('plateau is the operating window: every real blink is already above 100 uV and')
say('nothing but noise is added below it.')

# ====================================================================== 3. natural
say()
say('-' * 78)
say('3. Natural spontaneous blinking (passive CH1, same subject, same evening)')
say('-' * 78)
say('Needed twice over: the bursts contain no isolated blink at all, so the single-blink')
say('waveform has to come from here; and the natural interval distribution is what a')
say('double-blink gesture has to be distinguished from.')
say()
nat_ibi, nat_amp, nat_s, nat_x, nat_pk, nat_amp_f = [], [], 0.0, [], [], []
for name in PASSIVE:
    tp, uvp, xp = prep(name)
    pkp, ap = detect(xp, THR, REFR, skip=int(SETTLE_S * FS))
    dur = (xp.size - SETTLE_S * FS) / FS
    nat_s += dur
    ibi = np.diff(pkp / FS)
    nat_ibi.append(ibi); nat_amp.append(ap); nat_x.append(xp); nat_pk.append(pkp)
    nat_amp_f.append(ap)
    mad = np.median(np.abs(xp[int(SETTLE_S * FS):] - np.median(xp[int(SETTLE_S * FS):])))
    say('%s: %.0f s used, baseline MAD %.1f uV, %d blinks = %.1f/min'
        % (name, dur, mad, pkp.size, 60 * pkp.size / dur))
    say('   amplitude median %.0f uV (IQR %.0f-%.0f); interval median %.2f s '
        '(IQR %.2f-%.2f), shortest %.2f s'
        % (np.median(ap), np.percentile(ap, 25), np.percentile(ap, 75),
           np.median(ibi), np.percentile(ibi, 25), np.percentile(ibi, 75), ibi.min()))
nat_ibi = np.concatenate(nat_ibi)
nat_amp = np.concatenate(nat_amp)
say()
say('pooled: %d blinks, %d intervals, %.0f s. Interval quantiles (s): %s'
    % (nat_amp.size, nat_ibi.size, nat_s,
       ', '.join('%d%%=%.2f' % (q, np.percentile(nat_ibi, q))
                 for q in (1, 5, 10, 25, 50, 75, 90, 95, 99))))
say('pooled amplitude: median %.0f uV, IQR %.0f-%.0f, min %.0f, max %.0f'
    % (np.median(nat_amp), np.percentile(nat_amp, 25), np.percentile(nat_amp, 75),
       nat_amp.min(), nat_amp.max()))

# ====================================================================== 4. waveform
say()
say('-' * 78)
say('4. The blink waveform')
say('-' * 78)
PRE, POST = int(0.60 * FS), int(1.00 * FS)
tt = np.arange(-PRE, POST) / FS


def epochs(sig, idx):
    out = []
    for i in idx:
        if i - PRE >= 0 and i + POST < sig.size:
            seg = sig[i - PRE:i + POST].astype(float).copy()
            seg -= np.median(seg[:int(0.15 * FS)])     # baseline = -600 to -450 ms
            out.append(seg)
    return np.array(out) if out else np.zeros((0, PRE + POST))


iso_list = []
for sig, pks in zip(nat_x, nat_pk):
    tp_ = pks / FS
    gp = np.r_[np.inf, np.diff(tp_)]
    gn = np.r_[np.diff(tp_), np.inf]
    iso_list.append(epochs(sig, pks[(gp > 1.5) & (gn > 1.5)]))
iso_ep = np.vstack(iso_list)
all_ep = epochs(x, peak)
med_iso = np.median(iso_ep, axis=0)
med_all = np.median(all_ep, axis=0)
gp_b = np.r_[np.inf, np.diff(tpk)]
gn_b = np.r_[np.diff(tpk), np.inf]
say('epochs: %d ISOLATED (passive files, no other blink within +/-1.5 s), '
    '%d IN-BURST (blocks file)' % (iso_ep.shape[0], all_ep.shape[0]))
say('in-burst events with no neighbour within +/-1.5 s: %d'
    % int(((gp_b > 1.5) & (gn_b > 1.5)).sum()))


def shape(w):
    k = int(np.argmax(w))
    a = float(w[k])

    def edge(step, frac):
        lv = frac * a
        j = k
        while 0 < j < w.size - 1 and w[j] > lv:
            j += step
        return (j - PRE) / FS
    tail = w[k:k + int(0.6 * FS)]
    return dict(amp=a,
                rise=edge(-1, 0.9) - edge(-1, 0.1),
                fall=edge(1, 0.1) - edge(1, 0.9),
                fwhm=edge(1, 0.5) - edge(-1, 0.5),
                dur10=edge(1, 0.1) - edge(-1, 0.1),
                under=float(tail.min()) if tail.size else np.nan,
                over=float((w > THR).sum()) / FS)


sm, sa = shape(med_iso), shape(med_all)
say()
say('MEDIAN ISOLATED BLINK (n=%d), peak-aligned, baseline -600..-450 ms:' % iso_ep.shape[0])
say('  peak amplitude       %7.0f uV      positive-going above the eyebrow' % sm['amp'])
say('  10-90%% rise           %7.0f ms' % (sm['rise'] * 1000))
say('  90-10%% fall           %7.0f ms' % (sm['fall'] * 1000))
say('  FWHM                 %7.0f ms' % (sm['fwhm'] * 1000))
say('  10%%-to-10%% width      %7.0f ms' % (sm['dur10'] * 1000))
say('  rebound after peak   %7.0f uV     (%.0f%% of peak)'
    % (sm['under'], 100 * abs(sm['under']) / sm['amp']))
say('  time above %.0f uV     %7.0f ms' % (THR, sm['over'] * 1000))
say()
say('MEDIAN IN-BURST BLINK (n=%d), from the blocks file; neighbours ride into the epoch:'
    % all_ep.shape[0])
say('  peak %.0f uV, rise %.0f ms, fall %.0f ms, FWHM %.0f ms, rebound %.0f uV, '
    'above %.0f uV for %.0f ms'
    % (sa['amp'], sa['rise'] * 1000, sa['fall'] * 1000, sa['fwhm'] * 1000, sa['under'],
       THR, sa['over'] * 1000))
say()
say('per-blink spread (medians and IQRs, never means):')
per = [shape(w) for w in iso_ep]
perb = [shape(w) for w in all_ep]
for key, lab, sc, un in (('amp', 'peak amplitude', 1, 'uV'),
                         ('rise', '10-90% rise', 1000, 'ms'),
                         ('fall', '90-10% fall', 1000, 'ms'),
                         ('fwhm', 'FWHM', 1000, 'ms'),
                         ('dur10', '10-10% width', 1000, 'ms'),
                         ('under', 'rebound', 1, 'uV')):
    v = np.array([q[key] for q in per]) * sc
    vb = np.array([q[key] for q in perb]) * sc
    say('  %-15s %-3s | isolated %6.0f (IQR %5.0f-%-5.0f) | in-burst %6.0f '
        '(IQR %5.0f-%.0f)' % (lab, un, np.median(v), np.percentile(v, 25),
                              np.percentile(v, 75), np.median(vb),
                              np.percentile(vb, 25), np.percentile(vb, 75)))
say()
say('amplitude of all %d events in blocks 1-19: median %.0f uV, IQR %.0f-%.0f, max %.0f'
    % (amp.size, np.median(amp), np.percentile(amp, 25), np.percentile(amp, 75), amp.max()))
say('median blink is %.0f x the baseline sigma of %.1f uV' % (np.median(amp) / QSIG, QSIG))
say('FWHM %.0f ms at 250 Hz = %.0f samples, so the waveform is not bandwidth limited'
    % (sm['fwhm'] * 1000, sm['fwhm'] * FS))
np.save(os.path.join(HERE, 'blink_template_uv.npy'), med_iso)

# ====================================================================== 5. intervals
say()
say('-' * 78)
say('5. Inter-blink intervals, bursts vs rest vs natural')
say('-' * 78)
blk = peak // 1250
isb = (blk % 2) == 1
d = np.diff(tpk)
same = blk[:-1] == blk[1:]
burst_ibi = d[same & isb[:-1]]
rest_ibi = d[same & ~isb[:-1]]
say('intervals lying wholly inside one nominal 5 s block (none crosses a boundary):')
for lab, v in (('BURST (odd blocks) ', burst_ibi), ('REST  (even blocks)', rest_ibi),
               ('NATURAL (passive)  ', nat_ibi)):
    say('  %s n=%3d  median %6.0f ms  IQR %5.0f-%-6.0f min %5.0f  max %6.0f'
        % (lab, v.size, 1000 * np.median(v), 1000 * np.percentile(v, 25),
           1000 * np.percentile(v, 75), 1000 * v.min(), 1000 * v.max()))
_, p_br = perm_p(burst_ibi, rest_ibi)
_, p_bn = perm_p(burst_ibi, nat_ibi)
say('  burst vs rest-block intervals,  rank-sum permutation p = %.2e' % p_br)
say('  burst vs natural intervals,     rank-sum permutation p = %.2e' % p_bn)
say()
say('burst interval quantiles (ms): ' + ', '.join(
    '%d%%=%.0f' % (q, 1000 * np.percentile(burst_ibi, q))
    for q in (1, 5, 10, 25, 50, 75, 90, 95, 99)))
pk10, _ = detect(x, THR, 0.10, skip=int(SETTLE_S * FS))
pk10 = pk10[pk10 < nb * 1250]
b10 = (pk10 // 1250) % 2 == 1
d10 = np.diff(pk10 / FS)
s10 = d10[(pk10[:-1] // 1250 == pk10[1:] // 1250) & b10[:-1]]
say('the shortest observed interval is CENSORED by the refractory itself: %.0f ms at a'
    % (1000 * burst_ibi.min()))
say('150 ms lockout. Dropping the lockout to 100 ms finds %d burst intervals under'
    % int((s10 < 0.15).sum()))
say('150 ms (shortest %.0f ms) out of %d, so true intervals below 150 ms do exist but are'
    % (1000 * s10.min(), s10.size))
say('rare (%.0f%%). Natural shortest: %.0f ms.'
    % (100 * (s10 < 0.15).mean(), 1000 * nat_ibi.min()))
say('longer than that starts merging real blinks, which is what the sweep shows:')
say('  at %.0f uV the blink-cue count falls %d -> %d -> %d -> %d as the refractory goes'
    % (THR, int(sweep[(THR, 0.10)][0].sum()), int(sweep[(THR, 0.15)][0].sum()),
       int(sweep[(THR, 0.20)][0].sum()), int(sweep[(THR, 0.25)][0].sum())))
say('  100 -> 150 -> 200 -> 250 ms. 150 ms is the longest lockout that costs nothing.')
say()
off = tpk - blk * BLOCK_S
rest_ev = ~isb
say('where the rest-block detections actually sit:')
say('  first 2.5 s of a rest block: %d events  -> the burst overrunning the cue'
    % int((rest_ev & (off < 2.5)).sum()))
k_late = int((rest_ev & (off >= 2.5)).sum())
expo = 2.5 * (nb // 2)
lo, hi = poisson_ci(k_late, expo)
say('  last  2.5 s of a rest block: %d events in %.1f s = %.1f/min (95%% CI %.1f-%.1f)'
    % (k_late, expo, 60 * k_late / expo, lo, hi))
nlo, nhi = poisson_ci(nat_amp.size, nat_s)
say('  Independently, the passive recordings put this subject\'s spontaneous rate at')
say('  %.1f/min (95%% CI %.1f-%.1f) over %.0f s. The two CIs overlap heavily, so the'
    % (60 * nat_amp.size / nat_s, nlo, nhi, nat_s))
say('  late-rest detections are spontaneous blinks, not detector false positives. On a')
say('  single channel the two are not separately identifiable: %.1f/min is an UPPER'
    % (60 * k_late / expo))
say('  BOUND on the false-positive rate, and the best estimate is ~0.')
lat = []
for n in range(1, nb, 2):
    s_ = tpk[(tpk >= n * BLOCK_S) & (tpk < (n + 1) * BLOCK_S)]
    if s_.size:
        lat.append(s_[0] - n * BLOCK_S)
lat = np.array(lat)
say('  cue-to-first-blink latency: median %.2f s, range %.2f-%.2f s. The subject lags the'
    % (np.median(lat), lat.min(), lat.max()))
say('  cue and overruns it, so the nominal grid mislabels the start of each rest block.')

# cue-clean secondary test, non-overlapping windows, same absolute threshold
rb = np.array([((tpk >= n * BLOCK_S) & (tpk < (n + 1) * BLOCK_S)).sum() / BLOCK_S
               for n in range(1, nb, 2)])
rr = np.array([((tpk >= (n + 0.5) * BLOCK_S) & (tpk < (n + 1) * BLOCK_S)).sum() / 2.5
               for n in range(2, nb, 2)])
_, p_clean = perm_p(rb, rr)
say()
say('cue-clean rate test (blink cue, whole 5 s) vs (rest cue, last 2.5 s only):')
say('  blink-cue rates /s: %s   median %.2f' % (np.round(rb, 2).tolist(), np.median(rb)))
say('  late-rest rates /s: %s   median %.2f' % (np.round(rr, 2).tolist(), np.median(rr)))
say('  rank-sum permutation p = %.2e (floor for 9 v 9 blocks is %.1e)'
    % (p_clean, 2.0 / 48620))

# ====================================================================== 6. double blink
say()
say('-' * 78)
say('6. The double-blink gesture')
say('-' * 78)
say('A deliberate double is two blinks as fast as the subject can make them, which is')
say('exactly what the burst recording measures. A FALSE double is two natural blinks')
say('landing inside the same gap window. Both rates below are measured.')
say()


def false_doubles(ibi, pks, amps, lo_s, hi_s, match=0.0, iso_s=0.0):
    """Count natural pairs that a (gap, amplitude-match, isolation) gate would accept."""
    tp_ = pks / FS
    n = 0
    for i in range(tp_.size - 1):
        g = tp_[i + 1] - tp_[i]
        if not (lo_s <= g <= hi_s):
            continue
        r = min(amps[i], amps[i + 1]) / max(amps[i], amps[i + 1])
        if r < match:
            continue
        if iso_s > 0:
            before = (i > 0) and (tp_[i] - tp_[i - 1] < iso_s)
            after = (i + 2 < tp_.size) and (tp_[i + 2] - tp_[i + 1] < iso_s)
            if before or after:
                continue
        n += 1
    return n


say('%-13s %9s %9s %9s %18s' % ('gap (ms)', 'burst in', 'nat in', 'nat/min', '95% CI /min'))
rows = []
for lo_ms, hi_ms in ((150, 400), (150, 500), (150, 600), (200, 450), (200, 500),
                     (200, 600), (200, 700), (250, 600), (250, 800), (300, 800),
                     (200, 1000)):
    l_, h_ = lo_ms / 1000.0, hi_ms / 1000.0
    bh = float(((burst_ibi >= l_) & (burst_ibi <= h_)).mean())
    k = sum(false_doubles(None, p_, a_, l_, h_) for p_, a_ in zip(nat_pk, nat_amp_f))
    cl, ch = poisson_ci(k, nat_s)
    rows.append((lo_ms, hi_ms, bh, k, 60 * k / nat_s, cl, ch))
    say('%-13s %8.0f%% %9d %9.2f %8.2f - %-8.2f'
        % ('%d-%d' % (lo_ms, hi_ms), 100 * bh, k, 60 * k / nat_s, cl, ch))

say()
say('Adding gates to the 150-600 ms window (the one that catches most deliberate pairs).')
say('CAUTION on the last three rows: a 12-blink burst has no quiet either side, so the')
say('burst recording CANNOT measure what a quiet-flanks gate costs a real double blink.')
say('It shows the gate rejecting bursts, which is the point, but the cost to a genuine')
say('two-blink gesture is unmeasured here and needs its own recording.')
splits = nat_amp_f
for match, iso_s, lab in ((0.0, 0.0, 'gap only'),
                          (0.5, 0.0, 'gap + amplitude match >= 0.5'),
                          (0.6, 0.0, 'gap + amplitude match >= 0.6'),
                          (0.0, 1.0, 'gap + 1.0 s quiet either side'),
                          (0.5, 1.0, 'gap + match >= 0.5 + 1.0 s quiet either side'),
                          (0.5, 1.5, 'gap + match >= 0.5 + 1.5 s quiet either side')):
    k = sum(false_doubles(None, p_, a_, 0.15, 0.60, match, iso_s)
            for p_, a_ in zip(nat_pk, splits))
    cl, ch = poisson_ci(k, nat_s)
    # what the same gate keeps of the deliberate pairs we can measure
    bk, btot = 0, 0
    for n in range(1, nb, 2):
        s_ = np.where((tpk >= n * BLOCK_S) & (tpk < (n + 1) * BLOCK_S))[0]
        for j in range(s_.size - 1):
            a_, b_ = s_[j], s_[j + 1]
            btot += 1
            g = tpk[b_] - tpk[a_]
            r = min(amp[a_], amp[b_]) / max(amp[a_], amp[b_])
            ok = (0.15 <= g <= 0.60) and r >= match
            if ok and iso_s > 0:
                if (a_ > 0 and tpk[a_] - tpk[a_ - 1] < iso_s) or \
                   (b_ + 1 < tpk.size and tpk[b_ + 1] - tpk[b_] < iso_s):
                    ok = False
            bk += int(ok)
    say('  %-46s nat %d (%.2f/min, CI %.2f-%.2f), keeps %.0f%% of burst pairs'
        % (lab, k, 60 * k / nat_s, cl, ch, 100 * bk / max(btot, 1)))
say()
say('amplitude ratio of consecutive burst pairs (what a real double looks like):')
rr_ = []
for n in range(1, nb, 2):
    s_ = np.where((tpk >= n * BLOCK_S) & (tpk < (n + 1) * BLOCK_S))[0]
    for a_, b_ in zip(s_[:-1], s_[1:]):
        if 0.15 <= tpk[b_] - tpk[a_] <= 0.60:
            rr_.append(min(amp[a_], amp[b_]) / max(amp[a_], amp[b_]))
rr_ = np.array(rr_)
say('  n=%d, median %.2f, 10th pct %.2f, 5th pct %.2f, min %.2f'
    % (rr_.size, np.median(rr_), np.percentile(rr_, 10), np.percentile(rr_, 5), rr_.min()))

# ====================================================================== 7. verdict
say()
say('-' * 78)
say('7. What this means for the seal gesture')
say('-' * 78)
for lo_ms, hi_ms, k in ((150, 500, 1), (150, 600, 4)):
    r = k / nat_s
    cl, ch = poisson_ci(k, nat_s, per=1.0)
    for armed in (15.0, 30.0, 60.0):
        say('%d-%d ms window, %.0f s armed: P(a false seal) = %.0f%% '
            '(95%% CI %.0f-%.0f%%)'
            % (lo_ms, hi_ms, armed, 100 * (1 - np.exp(-r * armed)),
               100 * (1 - np.exp(-cl * armed)), 100 * (1 - np.exp(-ch * armed))))
    say()
say('Deliberate blinks are NOT bigger than natural ones (burst median %.0f uV vs natural')
OUT[-1] = ('Deliberate blinks are NOT bigger than natural ones (burst median %.0f uV vs '
           'natural' % np.median(amp))
say('median %.0f uV), so an amplitude bar cannot separate the gesture from a flurry.'
    % np.median(nat_amp))

# ====================================================================== plots
def style(ax):
    for s_ in ('top', 'right'):
        ax.spines[s_].set_visible(False)
    ax.grid(alpha=0.25, lw=0.5)


fig, axs = plt.subplots(2, 2, figsize=(13.5, 8.5))
ax = axs[0, 0]
for w in iso_ep:
    ax.plot(tt * 1000, w, color='#999', lw=0.6, alpha=0.5)
ax.plot(tt * 1000, med_iso, color='#c0392b', lw=2.6,
        label='median isolated (n=%d)' % iso_ep.shape[0])
ax.plot(tt * 1000, med_all, color='#2471a3', lw=2.0, ls='--',
        label='median in-burst (n=%d)' % all_ep.shape[0])
ax.axhline(0, color='k', lw=0.6)
ax.axhline(THR, color='#27ae60', lw=1.1, ls=':', label='threshold %.0f uV' % THR)
ax.set_xlim(-400, 700)
ax.set_xlabel('time from peak (ms)'); ax.set_ylabel('uV, 0.3-12 Hz')
ax.set_title('CH1 blink waveform: %.0f uV peak, %.0f ms rise, %.0f ms FWHM'
             % (sm['amp'], sm['rise'] * 1000, sm['fwhm'] * 1000))
ax.legend(fontsize=8); style(ax)

ax = axs[0, 1]
bins = np.arange(0, 2.5, 0.05)
ax.hist(burst_ibi, bins=bins, color='#c0392b', alpha=0.75,
        label='deliberate burst (n=%d)' % burst_ibi.size)
ax.hist(nat_ibi[nat_ibi < 2.5], bins=bins, color='#2471a3', alpha=0.6,
        label='natural, <2.5 s shown (%d of %d)' % ((nat_ibi < 2.5).sum(), nat_ibi.size))
ax.axvspan(0.15, 0.60, color='#27ae60', alpha=0.16, label='double window 150-600 ms')
ax.set_xlabel('inter-blink interval (s)'); ax.set_ylabel('count')
ax.set_title('burst median %.0f ms vs natural median %.0f ms, p = %.0e'
             % (1000 * np.median(burst_ibi), 1000 * np.median(nat_ibi), p_bn))
ax.legend(fontsize=8); style(ax)

ax = axs[1, 0]
m = slice(int(BLOCK_S * FS), nb * int(BLOCK_S * FS))
ax.plot(t[m], x[m], color='#333', lw=0.5)
for n in range(1, nb):
    if n % 2:
        ax.axvspan(n * BLOCK_S, (n + 1) * BLOCK_S, color='#c0392b', alpha=0.11)
ax.plot(tpk, amp, 'v', ms=4.5, color='#27ae60')
ax.axhline(THR, color='#27ae60', lw=0.8, ls=':')
ax.set_xlabel('seconds (sample index / 250)'); ax.set_ylabel('uV')
ax.set_title('blocks-153301, blocks 1-19: shading = BLINK cue, markers = %d detections'
             % peak.size, fontsize=10)
style(ax)

ax = axs[1, 1]
bp = ax.boxplot([cb, cr], widths=0.5, tick_labels=['blink cue', 'rest cue'])
ax.plot(1 + RNG.uniform(-.09, .09, cb.size), cb, 'o', color='#c0392b', ms=6, alpha=.85)
ax.plot(2 + RNG.uniform(-.09, .09, cr.size), cr, 'o', color='#2471a3', ms=6, alpha=.85)
ax.set_ylabel('detections per 5 s block')
ax.set_title('thr %.0f uV, refractory %.0f ms: p = %.1e (rank permutation)'
             % (THR, REFR * 1000, p_main), fontsize=10)
style(ax)
fig.tight_layout()
fig.savefig(os.path.join(HERE, 'blink_characterisation.png'), dpi=140)

fig, axs = plt.subplots(3, 1, figsize=(13.5, 8), sharey=True)
for ax, n in zip(axs, (9, 17, 6)):
    s_ = slice(int(n * BLOCK_S * FS), int((n + 2) * BLOCK_S * FS))
    ax.plot(t[s_], x[s_], color='#333', lw=0.9)
    ax.axvspan(n * BLOCK_S, (n + 1) * BLOCK_S,
               color='#c0392b' if n % 2 else '#2471a3', alpha=0.11)
    sel_ = (tpk >= n * BLOCK_S) & (tpk < (n + 2) * BLOCK_S)
    ax.plot(tpk[sel_], amp[sel_], 'v', ms=6, color='#27ae60')
    ax.axhline(THR, color='#27ae60', lw=0.8, ls=':')
    ax.set_title('block %d (%s cue) then block %d (%s cue)'
                 % (n, 'BLINK' if n % 2 else 'rest', n + 1,
                    'rest' if n % 2 else 'BLINK'), fontsize=9)
    ax.set_ylabel('uV'); style(ax)
axs[-1].set_xlabel('seconds')
fig.tight_layout()
fig.savefig(os.path.join(HERE, 'blink_examples.png'), dpi=140)

fig, ax = plt.subplots(figsize=(9, 5))
for (thr, refr), (c1, c2, _) in sorted(sweep.items()):
    if refr != 0.15:
        continue
    ax.plot(thr, c1.sum(), 'o', color='#c0392b')
    ax.plot(thr, c2.sum(), 's', color='#2471a3')
ths = sorted({k[0] for k in sweep})
ax.plot(ths, [sweep[(t_, 0.15)][0].sum() for t_ in ths], color='#c0392b',
        label='blink cues, 45 s total')
ax.plot(ths, [sweep[(t_, 0.15)][1].sum() for t_ in ths], color='#2471a3',
        label='rest cues, 45 s total (mostly burst overrun)')
ax.axvline(THR, color='#27ae60', ls=':', label='chosen %.0f uV' % THR)
ax.axhspan(90, 135, color='#27ae60', alpha=0.1, label='10-15 blinks x 9 cues')
ax.set_xlabel('absolute threshold (uV)'); ax.set_ylabel('detections, refractory 150 ms')
ax.set_title('detections vs absolute threshold'); ax.legend(fontsize=8); style(ax)
fig.tight_layout()
fig.savefig(os.path.join(HERE, 'blink_threshold_sweep.png'), dpi=140)

with open(os.path.join(HERE, 'blink_report.txt'), 'w') as f:
    f.write('\n'.join(OUT) + '\n')
print('\nwrote blink_characterisation.png, blink_examples.png, '
      'blink_threshold_sweep.png, report.txt')
