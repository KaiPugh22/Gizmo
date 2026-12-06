"""Score webcam-gaze sessions: can Muse head motion and EOG tell where the wearer is looking?

    ~/.local/share/crown-gaze-venv/bin/python software/utilities/score_webcam_gaze.py
    ~/.local/share/crown-gaze-venv/bin/python software/utilities/score_webcam_gaze.py --fit data/recordings/<a> [<b> ...] --test data/recordings/<c>

Sessions come from software/utilities/cue_webcam_gaze.py: a 40 s calibration, then uncued use for as long as the
wearer likes. By default the newest usable data/recordings/*-webgaze session is held out and the earlier
ones are fitted. One session is enough for the glance check (it fits nothing); the zone test needs
two. The report is printed and kept in the held-out session as webcam_gaze_report.txt and .json.

THE RULE, fixed on 2026-11-03 before any real session existed:
- Labels come only from what the webcam saw (software/utilities/webcam_gaze.py), never from a cue, and only from
  usable frames: a 0.25 s window is labelled when at least half its frames are usable. Windows
  the webcam could not see are left out and counted, not guessed.
- Primary question: in the uncued part of the held-out session, which zone is gaze in? Left,
  centre or right, split at +-15 deg of gaze_yaw from the screen's centre (about a laptop's edge).
  Scored every 0.25 s on the median over +-0.25 s. No guard band at the edges.
- Three feature sets, all from the Muse and all causal, so a live crown could compute them:
  (a) head: the gyro's turn about gravity, integrated over 3, 20 and 60 s, its last 0.25 s, and
      roll and pitch from the accelerometer;
  (b) EOG: AF8-AF7 and TP10-TP9 integrated over 1 and 4 s with blinks and spikes gated out, and
      detected glances (software/crown/processing/glance.py as it stands, gyro not fed) summed over the
      same times. Integrating recovers position, since the headset keeps only the eye's movement;
  (c) both: (a) + (b), plus AF8-AF7 with the vestibulo-ocular reflex taken out (below).
- Model: multinomial logistic regression, classes weighted equally, L2 0.01 on standardised
  features, fitted on the uncued part of the fit sessions only. From the held-out session only its
  gyro bias and tilt baseline are used, read off its head-still dots, which are not scored.
  Nothing is tuned: L2, the integration times and the zone edges are constants.
- Eye and head: while gaze holds, head velocity w moves the eye by about -w, so AF8-AF7 ~ b x w,
  low-passed by the headset's own ~0.1 s high-pass. b and a lag of 0-150 ms are fitted on the fit
  sessions where the webcam says gaze held still while the head turned (the head-turn block, and
  uncued moments with gaze steady to 2 deg for the last 0.5 s and the next 0.25 s, so no saccade's
  pulse is still decaying, and the head turning over 5 deg/s). Raw AF8-AF7 then
  integrates towards eye-in-head, and AF8-AF7 minus b x w towards gaze in the room.
- Score: balanced accuracy, chance 1/3. A set beats chance when both: p < 0.05/3 (three sets) on a
  circular shift of its predictions against the labels by at least 120 s; and it beats the 95th
  percentile of the same model's predictions on each other session, aligned by time since the
  uncued part began and shifted up to +-60 s, which catches drifts that every session shares.
  CIs are a 60 s moving-block bootstrap, 2000 resamples. "EOG adds to head" means the 95% CI of
  (c) minus (a) sits wholly above zero; likewise "head adds to EOG" for (c) minus (b).
  No verdict at all unless each zone holds at least 10 s of labelled windows in the held-out
  session (passive laptop use may never look far enough to the side), and unless the uncued part
  is long enough for the shift null to reach p = alpha/2 (about 6 min). Either is reported.
- Glance check, per session (fits nothing): every webcam gaze shift of 5 deg or more in usable
  frames, against the glance detector run as `crown eye` runs it (gyro fed, thresholds as they
  stand). Caught when a glance peaks within 0.3 s; direction from that glance. False glances: in
  usable stretches, with no webcam eye movement of 3 deg or more within 0.4 s. The catch rate is
  set against glance times shifted circularly by at least 120 s.
- Secondary, labelled so: the three sets on eye-in-head zones (+-8 deg of eye_yaw), which is what
  EOG can physically see; (c) without the reflex correction; the webcam's own head yaw as a
  reference, which is not a Muse feature set.
- A session is not scored if its calibration was cut short or failed its checks, its blink sync
  failed, or it has under 2 min of labelled windows. None of that reads accuracy.
- Discipline: the rule's hash covers this file, software/utilities/webcam_gaze.py and
  software/crown/processing/glance.py; the data hash covers each session's eeg, imu, webcam and cues files.
  Each held-out session keeps a ledger: scored again under another rule, other data or another
  fit set, the report says it is no longer a clean held-out result. A fit set that includes the
  held-out session is refused.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import os
import sys
from datetime import datetime

import numpy as np
from scipy import optimize, signal, stats

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path.insert(0, ROOT)

import webcam_gaze as wg  # noqa: E402
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))  # software/, for `crown`
from crown.processing.glance import GlanceDetector  # noqa: E402
from crown.types import Chunk  # noqa: E402

RULE = {
    'zone_deg': 15.0, 'eye_zone_deg': 8.0, 'step_s': 0.25, 'label_half_s': 0.25, 'min_frames': 0.5,
    'head_taus_s': (3.0, 20.0, 60.0), 'turn_tau_s': 0.25, 'eog_taus_s': (1.0, 4.0), 'l2': 0.01,
    'blink_uv': 75.0, 'max_uv': 400.0, 'gate_hold_s': 0.25, 'dc_window_s': 30.0, 'eog_lowpass_hz': 15.0,
    'headset_tau_s': 0.1, 'glance_delay_s': 0.2, 'vor_lags_ms': (0, 150), 'held_deg': 2.0, 'held_s': 0.5, 'turning_dps': 5.0,
    'alpha': 0.05 / 3, 'min_shift_s': 120.0, 'between_shift_s': 60.0, 'block_s': 60.0, 'boot': 2000,
    'seed': 20261103, 'min_zone_s': 10.0, 'min_labelled_min': 2.0,
    'move_bins_deg': (5.0, 10.0, 20.0), 'match_s': 0.3, 'quiet_s': 0.4,
}
FS = 128.0
ZONES = ('left', 'centre', 'right')
CHANNELS = ('TP9', 'AF7', 'AF8', 'TP10')
GYRO = ('gyro_x', 'gyro_y', 'gyro_z')
HEAD = ['yaw_3', 'yaw_20', 'yaw_60', 'turn', 'roll', 'pitch']
EOG = ['h_1', 'h_4', 'r_1', 'r_4', 'g_1', 'g_4']
SETS = {'(a) head': HEAD, '(b) EOG': EOG, '(c) both': HEAD + EOG + ['c_1', 'c_4']}
NO_REFLEX = '(c) both, reflex not corrected'


def leaky(x: np.ndarray, tau: float) -> np.ndarray:
    """Causal: integrate x, forgetting over tau."""
    dt = 1 / FS
    return signal.lfilter([dt], [1, dt / tau - 1], x)


def lowpass_first(x: np.ndarray, tau: float) -> np.ndarray:
    dt = 1 / FS
    return signal.lfilter([dt / tau], [1, dt / tau - 1], x)


def running_median(x: np.ndarray) -> np.ndarray:
    """Causal DC: the median of the last 30 s, refreshed each second. An integrator needs it:
    5 uV of offset held for 4 s outweighs a whole glance."""
    out = np.empty_like(x)
    step, window = int(FS), int(RULE['dc_window_s'] * FS)
    level = x[0]
    for a in range(0, x.size, step):
        if a:
            level = float(np.median(x[max(0, a - window):a]))
        out[a:a + step] = level
    return out


def muse_signals(s: wg.Session) -> dict:
    """The Muse on an even 128 Hz grid: causal filters only, so a live crown could do the same."""
    e = s.eeg
    t = np.arange(e['t'][0], e['t'][-1], 1 / FS)
    prev = e['t'][np.clip(np.searchsorted(e['t'], t, side='right') - 1, 0, e['t'].size - 1)]
    gap = t - prev > 0.1
    x = {c: np.interp(t, e['t'], wg.filled(e[c])) for c in CHANNELS}
    sos = signal.butter(2, RULE['eog_lowpass_hz'], fs=FS, output='sos')
    smooth = {}
    for name, raw in (('H', x['AF8'] - x['AF7']), ('R', x['TP10'] - x['TP9']),
                      ('E', (x['AF7'] + x['AF8']) / 2 - (x['TP9'] + x['TP10']) / 2)):
        raw = raw - running_median(raw)
        smooth[name] = signal.sosfilt(sos, raw, zi=signal.sosfilt_zi(sos) * raw[0])[0]
    H, R, E = smooth['H'], smooth['R'], smooth['E']
    bad = (np.abs(E) > RULE['blink_uv']) | (np.abs(H) > RULE['max_uv']) | gap
    hold = int(RULE['gate_hold_s'] * FS)  # a blink and its tail: forward in time only
    bad = signal.lfilter(np.ones(hold), [1], bad.astype(float)) > 0.5
    w = np.interp(t, s.imu['t'], wg.yaw_rate(s))
    return {'t': t, 'H': np.where(bad, 0.0, H), 'R': np.where(bad, 0.0, R), 'bad': bad, 'w': w,
            'w_seen': lowpass_first(w, RULE['headset_tau_s'])}


def tilt(s: wg.Session, t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Roll and pitch from gravity, against this session's head-still dots."""
    a = 1 / (0.5 * 52.0)
    acc = np.column_stack([wg.filled(s.imu[k]) for k in ('accel_x', 'accel_y', 'accel_z')])
    g = signal.lfilter([a], [1, a - 1], acc, axis=0, zi=(1 - a) * acc[:1])[0]
    roll = np.degrees(np.arcsin(np.clip(g[:, 0] / np.linalg.norm(g, axis=1), -1, 1)))
    pitch = np.degrees(np.arctan2(g[:, 1], g[:, 2]))
    span = s.phase('dots_still')
    still = (s.imu['t'] >= span[0]) & (s.imu['t'] < span[1])
    return (np.interp(t, s.imu['t'], roll - np.median(roll[still])),
            np.interp(t, s.imu['t'], pitch - np.median(pitch[still])))


def detect_glances(s: wg.Session, with_gyro: bool) -> list:
    """The streaming glance detector over the whole recording, fed as software/utilities/score_glance.py feeds it."""
    data = np.vstack([s.eeg[c] for c in CHANNELS])
    ts = s.eeg['t']
    det = GlanceDetector(CHANNELS, 256.0)
    ti = s.imu['t']
    gy = np.vstack([wg.filled(s.imu[k]) for k in GYRO])
    found, j = [], 0
    for a in range(0, ts.size, 25):
        b = min(ts.size, a + 25)
        if with_gyro:
            k = int(np.searchsorted(ti, ts[b - 1], side='right'))
            if k > j:
                det.push_imu(Chunk(kind='imu', timestamps=ti[j:k], data=gy[:, j:k], channels=GYRO, sample_rate=52.0))
                j = k
        found += det.push(data[:, a:b], ts[a:b])
    return found


def glance_impulses(found: list, t: np.ndarray) -> np.ndarray:
    """Glances as signed impulses, at the time a live detector would have reported them."""
    out = np.zeros(t.size)
    for g in found:
        i = int(np.searchsorted(t, g.t + RULE['glance_delay_s']))
        if i < t.size:
            out[i] += g.direction * g.amplitude_uv
    return out


def delayed(x: np.ndarray, n: int) -> np.ndarray:
    """x from n samples ago; zero before the start. Never a sample from the future."""
    out = np.zeros_like(x)
    if n > 0:
        out[n:] = x[:-n]
    else:
        out[:] = x
    return out


def reflex_samples(s: wg.Session, sig: dict, held: np.ndarray) -> np.ndarray:
    """Where gaze is known to hold while the head turns: the head-turn block, and steady uncued moments."""
    span = s.phase('head_turn')
    block = (sig['t'] >= span[0]) & (sig['t'] < span[1])
    return (block | (held & (np.abs(sig['w_seen']) > RULE['turning_dps']))) & ~sig['bad']


def fit_vor(items: list[tuple[wg.Session, dict, np.ndarray]]) -> dict:
    """How much of AF8-AF7 is the reflex: b and lag, from the fit sessions only."""
    best = None
    low, high = RULE['vor_lags_ms']
    for ms in range(low, high + 1, 10):
        n = int(round(ms / 1000 * FS))
        xs, ys, seconds = [], [], 0.0
        for s, sig, held in items:
            sel = reflex_samples(s, sig, held)
            xs.append(delayed(sig['w_seen'], n)[sel])
            ys.append(sig['H'][sel])
            seconds += sel.sum() / FS
        x, y = np.concatenate(xs), np.concatenate(ys)
        if x @ x == 0:
            continue
        b = float((x @ y) / (x @ x))
        r2 = 1 - float(np.var(y - b * x)) / max(float(np.var(y)), 1e-12)
        if best is None or r2 > best['r2']:
            best = {'b': b, 'lag_ms': ms, 'r2': r2, 'seconds': seconds}
    return best or {'b': 0.0, 'lag_ms': 0, 'r2': 0.0, 'seconds': 0.0}


def corrected(sig: dict, vor: dict) -> np.ndarray:
    n = int(round(vor['lag_ms'] / 1000 * FS))
    return np.where(sig['bad'], 0.0, sig['H'] - vor['b'] * delayed(sig['w_seen'], n))


def vor_explained(s: wg.Session, sig: dict, vor: dict) -> float:
    span = s.phase('head_turn')
    sel = (sig['t'] >= span[0]) & (sig['t'] < span[1]) & ~sig['bad']
    return 1 - float(np.var(corrected(sig, vor)[sel])) / max(float(np.var(sig['H'][sel])), 1e-12)


def feature_table(s: wg.Session, sig: dict, vor: dict, found: list) -> dict:
    t = sig['t']
    f = {f'yaw_{tau:.0f}': leaky(sig['w'], tau) for tau in RULE['head_taus_s']}
    f['turn'] = lowpass_first(sig['w'], RULE['turn_tau_s'])
    f['roll'], f['pitch'] = tilt(s, t)
    g, clean = glance_impulses(found, t), corrected(sig, vor)
    for tau in RULE['eog_taus_s']:
        for name, x in (('h', sig['H']), ('r', sig['R']), ('g', g), ('c', clean)):
            f[f'{name}_{tau:.0f}'] = leaky(x, tau)
    return f


def windows(s: wg.Session, q: dict, sig: dict) -> dict:
    """The uncued part on a 0.25 s grid: the Muse up to each moment, webcam labels around it."""
    a, b = s.phase('free')
    grid = np.arange(a, b, RULE['step_s'])
    ok = q['usable']
    t = q['t_muse'][ok]
    gaze, eye, head = q['gaze_yaw'][ok], q['eye_yaw'][ok], q['head_yaw'][ok]
    half = RULE['label_half_s']
    back = RULE['held_s']
    early, low, mid, high = (np.searchsorted(t, grid + d) for d in (-back, -half, 0.0, half))
    need = max(RULE['min_frames'] * 2 * half * q['fps'], 2)
    labels = np.full((grid.size, 3), math.nan)
    held = np.zeros(grid.size, bool)
    for i, (ea, lo, mi, hi) in enumerate(zip(early, low, mid, high)):
        if hi - lo >= need:
            labels[i] = np.median(gaze[lo:hi]), np.median(eye[lo:hi]), np.median(head[lo:hi])
        parts = [gaze[x:y] for x, y in ((ea, lo), (lo, mi), (mi, hi))]
        if all(part.size >= 2 for part in parts):  # steady before, now and just after
            levels = [np.median(part) for part in parts]
            held[i] = max(levels) - min(levels) < RULE['held_deg']
    mask = np.zeros(sig['t'].size, bool)
    for c in grid[held]:
        i, j = np.searchsorted(sig['t'], (c - RULE['step_s'] / 2, c + RULE['step_s'] / 2))
        mask[i:j] = True
    k = np.clip(np.searchsorted(sig['t'], grid, side='right') - 1, 0, sig['t'].size - 1)
    return {'grid': grid, 'k': k, 'gaze': labels[:, 0], 'eye': labels[:, 1], 'head': labels[:, 2], 'held': mask}


def zones(v: np.ndarray, edge: float) -> np.ndarray:
    z = np.full(v.size, -1)
    z[v < -edge] = 0
    z[np.abs(v) <= edge] = 1
    z[v > edge] = 2
    return z


# -- model -------------------------------------------------------------------------------------
def fit_softmax(X: np.ndarray, y: np.ndarray, l2: float) -> dict:
    """Multinomial logistic regression, classes weighted equally."""
    mean, std = X.mean(axis=0), X.std(axis=0)
    std[std == 0] = 1.0
    Z = np.column_stack([(X - mean) / std, np.ones(X.shape[0])])
    n, p, k = Z.shape[0], Z.shape[1], len(ZONES)
    counts = np.bincount(y, minlength=k).astype(float)
    weight = (n / (np.count_nonzero(counts) * np.maximum(counts, 1)))[y]
    one = np.eye(k)[y]

    def loss(v: np.ndarray) -> tuple[float, np.ndarray]:
        W = v.reshape(k, p)
        scores = Z @ W.T
        scores -= scores.max(axis=1, keepdims=True)
        log_p = scores - np.log(np.exp(scores).sum(axis=1, keepdims=True))
        value = -float((weight * (one * log_p).sum(axis=1)).sum()) / n + l2 / 2 * float((W[:, :-1] ** 2).sum())
        grad = ((np.exp(log_p) - one) * weight[:, None]).T @ Z / n
        grad[:, :-1] += l2 * W[:, :-1]
        return value, grad.ravel()

    res = optimize.minimize(loss, np.zeros(k * p), jac=True, method='L-BFGS-B', options={'maxiter': 1000})
    return {'W': res.x.reshape(k, p), 'mean': mean, 'std': std}


def predict(model: dict, X: np.ndarray) -> np.ndarray:
    Z = np.column_stack([(X - model['mean']) / model['std'], np.ones(X.shape[0])])
    return np.argmax(Z @ model['W'].T, axis=1)


def balanced(y: np.ndarray, p: np.ndarray) -> float:
    m = y >= 0
    counts = np.bincount(y[m] * 3 + p[m], minlength=9).reshape(3, 3)
    total = counts.sum(axis=1)
    present = total > 0
    return float(np.mean(np.diag(counts)[present] / total[present])) if present.any() else math.nan


def score_block(y: np.ndarray, predictions: dict, others: dict, fit_labels: np.ndarray) -> dict:
    """Every set against the same labels, with the same resamples, so differences are paired."""
    labelled = y >= 0
    n = y.size
    rng = np.random.default_rng(RULE['seed'])
    per_s = 1 / RULE['step_s']
    block = max(1, int(RULE['block_s'] * per_s))
    shift = int(RULE['min_shift_s'] * per_s)
    starts = rng.integers(0, n, (RULE['boot'], math.ceil(n / block)))
    resample = np.vstack([np.concatenate([(a + np.arange(block)) % n for a in row])[:n] for row in starts])
    support = np.bincount(y[labelled], minlength=len(ZONES))
    shifts = range(shift, n - shift + 1, int(per_s)) if n > 2 * shift + per_s else range(0)
    why_not = []
    if not np.all(support * RULE['step_s'] >= RULE['min_zone_s']):
        why_not.append(f"a zone has under {RULE['min_zone_s']:.0f} s of labelled time; look further to the sides next time")
    if len(shifts) + 1 < 2 / RULE['alpha']:
        why_not.append(f"the uncued part is too short for the shift null (smallest possible p {1 / (1 + len(shifts)):.3f}); "
                       'record for longer')
    out: dict = {'n': int(labelled.sum()), 'chance': 1 / max(1, np.count_nonzero(support)), 'sets': {}, 'boot': {},
                 'support_s': [float(c * RULE['step_s']) for c in support],
                 'judged': not why_not, 'why_not': why_not, 'blocks': n / block}
    majority = int(np.argmax(np.bincount(fit_labels, minlength=len(ZONES))))
    out['majority_accuracy'] = float(np.mean(y[labelled] == majority)) if labelled.any() else math.nan
    out['majority_zone'] = ZONES[majority]
    keep = np.array([np.array_equal(np.unique(y[i][y[i] >= 0]), np.unique(y[labelled])) for i in resample])
    for name, p in predictions.items():
        value = balanced(y, p)
        null = np.array([balanced(y, np.roll(p, k)) for k in shifts])
        between = []
        reach = int(RULE['between_shift_s'] * per_s)
        for q in others.get(name, []):
            m = min(n, q.size)
            between += [balanced(y[:m], np.roll(q[:m], k)) for k in range(-reach, reach + 1, int(per_s))]
        boots = np.array([balanced(y[i], p[i]) for i in resample[keep]])
        out['boot'][name] = boots
        r = {'balanced': value, 'accuracy': float(np.mean(p[labelled] == y[labelled])),
             'ci': [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))] if boots.size else [math.nan] * 2,
             'p': float((1 + np.sum(null >= value)) / (1 + null.size)) if null.size else math.nan,
             'null_mean': float(null.mean()) if null.size else math.nan,
             'between_95': float(np.percentile(between, 95)) if between else math.nan,
             'recall': [float(np.mean(p[y == c] == c)) if np.any(y == c) else math.nan for c in range(len(ZONES))],
             'confusion': [[int(np.sum((y == a) & (p == b))) for b in range(len(ZONES))] for a in range(len(ZONES))]}
        r['beats_chance'] = bool(r['p'] < RULE['alpha'] and (not between or value > r['between_95']))
        out['sets'][name] = r
    return out


def difference(block: dict, a: str, b: str) -> dict:
    """(a) minus (b), on the resamples they share."""
    d = block['boot'][a] - block['boot'][b]
    return {'diff': block['sets'][a]['balanced'] - block['sets'][b]['balanced'],
            'ci': [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))] if d.size else [math.nan] * 2}


# -- glance check: the live detector against what the webcam saw ------------------------------
def glance_check(p: 'Prepared') -> dict:
    s, q = p.s, p.q
    a, b = s.phase('free')
    found = [g for g in detect_glances(s, with_gyro=True) if a <= g.t < b]
    moves = q['moves'][(q['moves'][:, 0] >= a) & (q['moves'][:, 0] < b)] if len(q['moves']) else np.zeros((0, 5))
    seen = np.sort(q['t_muse'][q['usable']])

    def covered(t0: float, half: float) -> bool:
        lo, mid, hi = np.searchsorted(seen, (t0 - half, t0, t0 + half))
        return mid - lo >= 2 and hi - mid >= 2

    shifts = moves[(moves[:, 4] == 1) & (np.abs(moves[:, 1]) >= RULE['move_bins_deg'][0])]
    peaks = np.array([g.t for g in found])
    signs = np.array([g.direction for g in found])

    def catch(times: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        hit, right = np.zeros(len(shifts), bool), np.zeros(len(shifts), bool)
        if times.size:
            order = np.argsort(times)
            ts, sg = times[order], signs[order]
            for i, m in enumerate(shifts):
                lo, hi = np.searchsorted(ts, (m[0] - RULE['match_s'], m[0] + RULE['match_s']))
                if hi > lo:
                    j = lo + int(np.argmin(np.abs(ts[lo:hi] - m[0])))
                    hit[i], right[i] = True, sg[j] == np.sign(m[1])
        return hit, right

    hit, right = catch(peaks)
    span = b - a
    shift = RULE['min_shift_s']
    null = [float(np.mean(catch(a + (peaks - a + k) % span)[0])) for k in np.arange(shift, span - shift, 1.0)] \
        if len(shifts) and span > 2 * shift + 1 else []
    bins = list(RULE['move_bins_deg']) + [math.inf]
    by_size = []
    for lo, hi in zip(bins[:-1], bins[1:]):
        sel = (np.abs(shifts[:, 1]) >= lo) & (np.abs(shifts[:, 1]) < hi)
        by_size.append({'from': lo, 'to': hi, 'n': int(sel.sum()), 'caught': int(hit[sel].sum()),
                        'right_way': int(right[sel].sum())})
    quiet = [g for g in found if covered(g.t, 0.5)
             and not (len(moves) and np.any(np.abs(moves[:, 0] - g.t) <= RULE['quiet_s']))]
    usable_min = float(np.sum((seen >= a) & (seen < b)) / max(q['fps'], 1) / 60)
    recall = float(np.mean(hit)) if len(shifts) else math.nan
    return {'shifts': int(len(shifts)), 'glances': len(found), 'caught': int(hit.sum()), 'recall': recall,
            'right_way': int(right.sum()),
            'direction_p': float(stats.binomtest(int(right.sum()), int(hit.sum()), 0.5, 'greater').pvalue) if hit.sum() else math.nan,
            'null_recall': float(np.mean(null)) if null else math.nan,
            'p': float((1 + sum(v >= recall for v in null)) / (1 + len(null))) if null else math.nan,
            'by_size': by_size, 'false': len(quiet), 'usable_min': usable_min,
            'false_per_min': len(quiet) / usable_min if usable_min else math.nan}


# -- discipline --------------------------------------------------------------------------------
def rule_hash() -> str:
    h = hashlib.sha256(json.dumps(RULE, sort_keys=True).encode())
    for path in (__file__, wg.__file__, os.path.join(ROOT, 'crown', 'processing', 'glance.py')):
        with open(path, 'rb') as f:
            h.update(f.read())
    return h.hexdigest()[:12]


def data_hash(dirs: list[str]) -> str:
    h = hashlib.sha256()
    for d in dirs:
        for name in ('eeg.csv', 'imu.csv', 'webcam.csv', 'cues.json'):
            with open(os.path.join(d, name), 'rb') as f:
                for piece in iter(lambda: f.read(1 << 20), b''):
                    h.update(piece)
    return h.hexdigest()[:12]


def check_ledger(test_dir: str, entry: dict) -> list[dict]:
    """Note this scoring in the held-out session; return earlier ones of the same kind that differ."""
    path = os.path.join(test_dir, 'heldout_ledger.json')
    entries = []
    if os.path.exists(path):
        with open(path) as f:
            entries = json.load(f)
    same = ('kind', 'rule', 'data', 'fit')
    others = [e for e in entries if e.get('kind') == entry['kind'] and any(e.get(k) != entry[k] for k in same)]
    if not any(all(e.get(k) == entry[k] for k in same) for e in entries):
        entries.append({**entry, 'scored': datetime.now().isoformat(timespec='seconds')})
        with open(path, 'w') as f:
            json.dump(entries, f, indent=1)
    return others


# -- running it --------------------------------------------------------------------------------
class Prepared:
    def __init__(self, directory: str) -> None:
        self.dir = directory
        self.s = wg.Session(directory)
        self.q = wg.analyse(self.s)
        self.problems = list(self.q['problems'])
        self.sig = self.w = None
        if not self.problems:
            self.sig = muse_signals(self.s)
            self.w = windows(self.s, self.q, self.sig)
            self.labelled_min = float(np.sum(np.isfinite(self.w['gaze'])) * RULE['step_s'] / 60)
            if self.labelled_min < RULE['min_labelled_min']:
                self.problems.append(f'only {self.labelled_min:.1f} min of labelled windows')


def matrix(table: dict, k: np.ndarray, names: list[str]) -> np.ndarray:
    return np.column_stack([table[n][k] for n in names])


def run(fit: list[Prepared], test: Prepared, rule: str) -> dict:
    vor = fit_vor([(p.s, p.sig, p.w['held']) for p in fit])
    everyone = fit + [test]
    found = {id(p): detect_glances(p.s, with_gyro=False) for p in everyone}
    tables = {id(p): feature_table(p.s, p.sig, vor, found[id(p)]) for p in everyone}
    sets = {**SETS, NO_REFLEX: HEAD + EOG}
    X = {id(p): {name: matrix(tables[id(p)], p.w['k'], names) for name, names in sets.items()} for p in everyone}
    for p in everyone:
        for name, m in X[id(p)].items():
            if not np.isfinite(m).all():
                raise SystemExit(f'{p.s.name}: non-finite {name} features; not scored')
    out: dict = {'rule': rule, 'vor': vor}

    def block(values: str, edge: float, names: list[str], reference: bool) -> dict:
        y_fit = np.concatenate([zones(p.w[values], edge) for p in fit])
        use = y_fit >= 0
        predictions, others = {}, {}
        for name in names:
            model = fit_softmax(np.vstack([X[id(p)][name] for p in fit])[use], y_fit[use], RULE['l2'])
            predictions[name] = predict(model, X[id(test)][name])
            others[name] = [predict(model, X[id(p)][name]) for p in fit]
        if reference:
            cam_fit = np.concatenate([p.w['head'] for p in fit])[use, None]
            model = fit_softmax(cam_fit, y_fit[use], RULE['l2'])
            predictions['webcam head yaw (reference)'] = predict(model, np.nan_to_num(test.w['head'])[:, None])
        return score_block(zones(test.w[values], edge), predictions, others, y_fit[use])

    out['primary'] = block('gaze', RULE['zone_deg'], list(SETS), False)
    out['secondary_gaze'] = block('gaze', RULE['zone_deg'], [NO_REFLEX], True)
    out['secondary_eye'] = block('eye', RULE['eye_zone_deg'], list(SETS), False)
    out['eog_adds'] = difference(out['primary'], '(c) both', '(a) head')
    out['head_adds'] = difference(out['primary'], '(c) both', '(b) EOG')
    out['vor_explained_test'] = vor_explained(test.s, test.sig, vor)
    head = test.w['head'][np.isfinite(test.w['head'])]
    gaze = test.w['gaze'][np.isfinite(test.w['gaze'])]
    out['head_rms_deg'] = float(np.sqrt(np.mean(head ** 2)))
    screen = math.degrees(math.atan2(test.s.cues['screen']['width_mm'] / 2, test.q['distance_mm']))
    out['screen_half_deg'] = screen
    out['beyond_screen'] = float(np.mean(np.abs(gaze) > screen))
    out['glances'] = glance_check(test)
    return out


def pct(v: float) -> str:
    return '  n/a' if v is None or (isinstance(v, float) and math.isnan(v)) else f'{v * 100:.1f}%'


def line(name: str, r: dict, judged: bool) -> str:
    recall = '/'.join('-' if math.isnan(v) else f'{v * 100:.0f}' for v in r['recall'])
    between = f", others' 95th {pct(r['between_95'])}" if not math.isnan(r['between_95']) else ''
    if not judged:
        verdict = 'not judged'
    else:
        verdict = 'beats chance' if r['beats_chance'] else 'does NOT beat chance'
    return (f"  {name:<32} {pct(r['balanced']):>6}  [{r['ci'][0] * 100:.1f}, {r['ci'][1] * 100:.1f}]  "
            f"acc {pct(r['accuracy']):>6}  L/C/R {recall:<9} p={r['p']:.3f}{between}: {verdict}")


def glance_lines(gc: dict) -> list[str]:
    L = [f"  {gc['shifts']} webcam gaze shifts of 5 deg or more in {gc['usable_min']:.1f} usable min; "
         f"{gc['glances']} glances detected in the uncued part"]
    if gc['shifts']:
        L.append(f"  caught {gc['caught']} ({pct(gc['recall'])}); shifted glance times catch {pct(gc['null_recall'])} "
                 f"(p={gc['p']:.3f}); right way {gc['right_way']} of {gc['caught']} (p={gc['direction_p']:.3f} against 50%)")
        L.append('  by size: ' + '; '.join(
            f"{b['from']:.0f}-{b['to']:.0f} deg {b['caught']}/{b['n']} caught, {b['right_way']} right way"
            if math.isfinite(b['to']) else f"{b['from']:.0f}+ deg {b['caught']}/{b['n']} caught, {b['right_way']} right way"
            for b in gc['by_size']))
    L.append(f"  false glances (usable, no webcam eye movement of 3 deg within 0.4 s): {gc['false']} "
             f"({gc['false_per_min']:.1f}/min)")
    return L


def write_up(fit: list[Prepared], test: Prepared, r: dict, earlier: list[dict]) -> str:
    p = r['primary']
    L = ['Webcam gaze against the Muse: held-out test', f"  rule {r['rule']}",
         f"  fitted on: {', '.join(x.s.name for x in fit)}", f'  held out:  {test.s.name}']
    if earlier:
        L += ['', '  NOT A CLEAN HELD-OUT RESULT: this session was scored before under a different rule, data or fit set',
              f"  ({', '.join(e['rule'] + ' on ' + e['scored'] for e in earlier)}). Record a fresh session to test this rule."]
    L += ['', 'Sessions'] + [wg.report(x.q) + f'\n  labelled windows: {x.labelled_min:.1f} min' for x in fit + [test]]
    v = r['vor']
    L += ['', 'Eye and head',
          f"  EOG: AF8-AF7 = {v['b']:+.2f} uV per deg/s of head turn at {v['lag_ms']:+d} ms, fitted on {v['seconds']:.0f} s "
          f"where the webcam saw gaze hold while the head turned (R2 {v['r2']:.2f}); it removes "
          f"{pct(r['vor_explained_test'])} of AF8-AF7 in the held-out head-turn block",
          f"  held-out uncued part: head yaw {r['head_rms_deg']:.0f} deg rms; {pct(r['beyond_screen'])} of labels lie beyond "
          f"the screen's +-{r['screen_half_deg']:.0f} deg (head pose plus iris, inside the ranges the map saw)"]
    L += ['', f"PRIMARY: gaze zone (left / centre / right at +-{RULE['zone_deg']:.0f} deg), {p['n']} labelled windows of 0.25 s",
          '  labelled time per zone: ' + ', '.join(f'{z} {s:.0f} s' for z, s in zip(ZONES, p['support_s'])),
          f"  chance: balanced {pct(p['chance'])}; always '{p['majority_zone']}' gives accuracy {pct(p['majority_accuracy'])}"
          + (f"; CIs rest on only {p['blocks']:.0f} one-minute blocks" if p['blocks'] < 10 else ''),
          f"  {'feature set':<32} balanced  95% CI"]
    L += [line(name, x, p['judged']) for name, x in p['sets'].items()]
    adds, head_adds = r['eog_adds'], r['head_adds']
    L += ['', 'Verdict (by the frozen rule)']
    if not p['judged']:
        L += ['  NOT JUDGED, so neither a positive nor a negative result:'] + [f'  - {w}' for w in p['why_not']]
    else:
        for name, x in p['sets'].items():
            L.append(f"  {name}: {'beats chance' if x['beats_chance'] else 'does not beat chance'}")
        L.append(f"  EOG added to head motion: {adds['diff'] * 100:+.1f} points [{adds['ci'][0] * 100:+.1f}, "
                 f"{adds['ci'][1] * 100:+.1f}]: " + ('it helps' if adds['ci'][0] > 0 else 'no measurable gain'))
        L.append(f"  head motion added to EOG: {head_adds['diff'] * 100:+.1f} points [{head_adds['ci'][0] * 100:+.1f}, "
                 f"{head_adds['ci'][1] * 100:+.1f}]: " + ('it helps' if head_adds['ci'][0] > 0 else 'no measurable gain'))
    if earlier:
        L.append('  (not clean: see the warning at the top)')
    L += ['', 'Glance check, held-out session (the live detector as it stands; nothing fitted)'] + glance_lines(r['glances'])
    sg, e = r['secondary_gaze'], r['secondary_eye']
    L += ['', 'SECONDARY, not part of the verdict', '  gaze zone again:']
    L += [line(name, x, sg['judged']) for name, x in sg['sets'].items()]
    L += [f"  eye-in-head zone at +-{RULE['eye_zone_deg']:.0f} deg, labelled time "
          + ', '.join(f'{z} {s:.0f} s' for z, s in zip(ZONES, e['support_s'])) + ':']
    L += [line(name, x, e['judged']) for name, x in e['sets'].items()]
    L += ['', 'One wearer. Webcam gaze is an estimate with the calibration error above, so it caps what any set can score.',
          'Gaze in the room is head plus eye by definition, so head motion has a head start on the primary zone: read',
          'it against the webcam head yaw reference, and read EOG on the eye-in-head zone, which is what it can see.']
    return '\n'.join(L)


def plain(x):
    if isinstance(x, dict):
        return {k: plain(v) for k, v in x.items() if k != 'boot'}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, (np.floating, np.integer, np.bool_)):
        return x.item()
    return x


def save(directory: str, text: str, result: dict, name: str = 'webcam_gaze_report') -> None:
    with open(os.path.join(directory, f'{name}.txt'), 'w') as f:
        f.write(text + '\n')
    with open(os.path.join(directory, f'{name}.json'), 'w') as f:
        json.dump(plain(result), f, indent=1)


def score(fit_in: list, test_in) -> tuple[str, dict]:
    """Directories, or sessions already prepared."""
    fit_dirs = [x.dir if isinstance(x, Prepared) else x for x in fit_in]
    test_dir = test_in.dir if isinstance(test_in, Prepared) else test_in
    if os.path.realpath(test_dir) in {os.path.realpath(d) for d in fit_dirs}:
        raise SystemExit('the held-out session is also in the fit set; not scored')
    fit = [x if isinstance(x, Prepared) else Prepared(x) for x in fit_in]
    test = test_in if isinstance(test_in, Prepared) else Prepared(test_in)
    bad = [x for x in fit + [test] if x.problems]
    if bad:
        raise SystemExit('Not scored: ' + '; '.join(f'{x.s.name}: {", ".join(x.problems)}' for x in bad))
    rule = rule_hash()
    data = data_hash(fit_dirs + [test_dir])
    names = [x.s.name for x in fit]
    earlier = check_ledger(test_dir, {'kind': 'zones', 'rule': rule, 'data': data, 'fit': names})
    earlier += check_ledger(test_dir, {'kind': 'glances', 'rule': rule, 'data': data_hash([test_dir]), 'fit': []})
    result = run(fit, test, rule)
    text = write_up(fit, test, result, earlier)
    save(test_dir, text, result)
    return text, result


def glances_only(p: Prepared) -> str:
    """One session: the glance check, which fits nothing, so any session is held out for it."""
    rule = rule_hash()
    earlier = check_ledger(p.dir, {'kind': 'glances', 'rule': rule, 'data': data_hash([p.dir]), 'fit': []})
    gc = glance_check(p)
    L = [f'Glance check: {p.s.name} (the live detector as it stands, nothing fitted)', f'  rule {rule}']
    if earlier:
        L.append('  NOT CLEAN: this session was scored before under a different rule or data.')
    L += glance_lines(gc)
    L.append('  The zone test needs a second session: one to fit, one held out.')
    text = '\n'.join(L)
    save(p.dir, text, {'rule': rule, 'glances': gc}, 'glance_check_report')
    return text


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--fit', nargs='*', help='sessions to fit on (default: all but the newest usable)')
    p.add_argument('--test', help='the held-out session (default: the newest usable)')
    args = p.parse_args()
    if bool(args.fit) != bool(args.test):
        p.error('give --fit and --test together, or neither')
    if args.test:
        text, _ = score(args.fit, args.test)
        print('\n' + text)
        return
    usable = []
    found = sorted(glob.glob(os.path.join(ROOT, 'data', 'recordings', '*-webgaze')))
    for d in found:
        if not all(os.path.exists(os.path.join(d, f)) for f in ('cues.json', 'webcam.csv', 'eeg.csv', 'imu.csv')):
            continue
        prepared = Prepared(d)
        print(wg.report(prepared.q))
        for problem in prepared.problems:
            if problem not in prepared.q['problems']:
                print(f'  NOT USABLE: {problem}')
        if not prepared.problems:
            usable.append(prepared)
    if not usable:
        raise SystemExit('No usable session yet: no accuracy was computed.')
    if len(usable) == 1:
        print('\n' + glances_only(usable[0]))
        return
    print(f'\nheld out: {usable[-1].s.name}\n')
    text, _ = score(usable[:-1], usable[-1])
    print('\n' + text)


if __name__ == '__main__':
    main()
