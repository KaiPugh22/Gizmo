"""The webcam-gaze tools (software/utilities/webcam_gaze.py, software/utilities/score_webcam_gaze.py) on simulated passive sessions.

A simulated session is what software/utilities/cue_webcam_gaze.py records: 40 s of calibration, then uncued use
made of laptop reading (small saccades, the odd look down at the keyboard), looking round the room
(the head half follows each shift), and spells turned away from the camera. It follows what is
known: the headset high-passes the eye's position (time constant ~0.1 s, MUSE_TEST.md 2026-10-24),
blinks included, so AF8-AF7 shows pulses with AF7 carrying twice AF8's share; the reflex holds gaze
as the head turns; the gyro sits tilted with a bias; the webcam stamps frames on its own clock and
loses the face past ~55 deg. Offset, reflex, map and eye movements are planted, so each can be
checked. With unrelated=True the Muse's uncued part follows a different afternoon, and with
drift=True the gyro bias and the webcam map also drift the same way in every session, so anything
scored above chance is a bug in the scoring.

These say the tools do what they claim on known data. They say nothing about a real wearer.

Run: ~/.local/share/crown-gaze-venv/bin/python software/tests/test_webcam_gaze.py   (about 3 minutes)
"""

from __future__ import annotations

import csv
import json
import math
import os
import sys
import tempfile

import numpy as np
from scipy import signal

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path[:0] = [ROOT, os.path.join(ROOT, 'utilities')]

import score_webcam_gaze as score  # noqa: E402
import webcam_gaze as wg  # noqa: E402

FS = 256.0
T0 = 1.8e9
SCREEN = {'width_px': 1512, 'height_px': 982, 'width_mm': 302.0, 'height_mm': 196.0}
UV_PER_DEG = 8.0
PLANTED_REFLEX = -UV_PER_DEG * 0.1  # uV of AF8-AF7 per deg/s of head turn: k x headset tau
HEAD_TERM = 0.8  # the webcam's iris seems to shift 0.2 x head yaw in the image
SHARES = {'AF7': -0.66, 'AF8': 0.34, 'TP9': -0.34, 'TP10': -0.03}
FREE_S = 600.0
GRID = [(x, y) for y in (-1, 0, 1) for x in (-1, 0, 1)]
CHECK = [(-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5), (0.5, 0.5), (-0.75, 0), (0.75, 0), (0, -0.75), (0, 0.75)]


def px(point):
    return (SCREEN['width_px'] / 2 * (1 + 0.88 * point[0]), SCREEN['height_px'] / 2 * (1 - 0.88 * point[1]))


def deg(x_px, y_px, distance=550.0):
    x = (x_px - SCREEN['width_px'] / 2) * SCREEN['width_mm'] / SCREEN['width_px']
    y = (SCREEN['height_px'] / 2 - y_px) * SCREEN['height_mm'] / SCREEN['height_px']
    return math.degrees(math.atan2(x, distance)), math.degrees(math.atan2(y, distance))


def uncued(rng, a, b):
    """Fixations (t, yaw, pitch, head share, lids): laptop reading, the room, and turned away."""
    out, t = [], a
    while t < b:
        kind = rng.choice(('laptop', 'room', 'away'), p=(0.5, 0.4, 0.1))
        end = min(b, t + float(rng.uniform(20, 60)))
        while t < end:
            if kind == 'laptop':
                if rng.random() < 0.05:  # a look down at the keyboard: lids low for a while, not a blink
                    out.append((t, float(rng.normal(0, 4)), -30.0, 0.2, 0.55))
                    t += 1.5
                else:
                    out.append((t, float(rng.uniform(-12, 12)), float(rng.normal(-2, 3)), 0.1, 1.0))
                    t += float(rng.uniform(0.25, 1.2))
            elif kind == 'room':
                side = rng.choice((-1.0, 0.0, 1.0))
                yaw = side * float(rng.uniform(20, 50)) if side else float(rng.normal(0, 6))
                out.append((t, yaw, float(rng.normal(0, 6)), float(rng.uniform(0.4, 0.8)), 1.0))
                t += float(rng.uniform(1.0, 4.0))
            else:
                out.append((t, float(rng.choice((-1, 1))) * 78.0, 0.0, 0.92, 1.0))
                t += float(rng.uniform(4.0, 10.0))
    return out


def timeline(rng, free_s):
    """The phases of software/utilities/cue_webcam_gaze.py, with their fixations."""
    cues = {'distance_mm': 550.0, 'screen': SCREEN, 'phases': [], 'dots': []}
    fixations = [(T0, 0.0, 0.0, 0.0, 1.0)]
    t = T0 + 10.0

    def dots(name, points, hold, gap):
        nonlocal t
        t += gap
        start = t
        for point in points:
            x, y = px(point)
            cues['dots'].append({'phase': name, 'start': t, 'end': t + hold, 'x_px': x, 'y_px': y})
            yaw, pitch = deg(x, y)
            fixations.append((t + 0.25, yaw, pitch, 0.0, 1.0))
            t += hold
        cues['phases'].append({'name': name, 'start': start, 'end': t})

    dots('dots_still', list(rng.permutation(GRID)), 1.3, 5.0)
    turn = (t + 4.0, t + 16.0)
    dots('head_turn', [(0.0, 0.0)], 12.0, 4.0)
    dots('check_start', [tuple(c) for c in rng.permutation(CHECK)[:5]], 1.3, 2.5)
    free = (t, t + free_s)
    fixations += uncued(rng, *free)
    cues['phases'].append({'name': 'free', 'start': free[0], 'end': free[1]})
    t = free[1]
    dots('check_end', [tuple(c) for c in rng.permutation(CHECK)[:5]], 1.3, 2.5)
    return cues, fixations, turn, free, t + 3.0


def trajectories(t, fixations, turn):
    """Gaze and head in the room: gaze steps, the head follows smoothly, the eye makes up the rest."""
    f = np.array(sorted(fixations))
    i = np.clip(np.searchsorted(f[:, 0], t, side='right') - 1, 0, len(f) - 1)
    yaw, pitch, head_goal, lids = f[i, 1], f[i, 2], f[i, 1] * f[i, 3], f[i, 4]
    head = signal.sosfilt(signal.butter(2, 1.5, fs=FS, output='sos'), head_goal)
    ramp = max(1, int(0.03 * FS))
    gaze = np.convolve(np.r_[np.full(ramp, yaw[0]), yaw], np.ones(ramp) / ramp, mode='valid')[:t.size]
    turning = (t >= turn[0]) & (t < turn[1])
    head[turning] += 25.0 * np.sin(2 * np.pi * 0.35 * (t[turning] - turn[0]))
    return gaze, pitch, head, lids


def blink_shape(t, blinks, width=0.07):
    out = np.zeros(t.size)
    for b in blinks:
        a, z = np.searchsorted(t, (b - 0.3, b + 0.3))
        out[a:z] += np.exp(-0.5 * ((t[a:z] - b) / width) ** 2)
    return out


def write_csv(path, head, rows):
    with open(path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(head)
        for row in rows:
            w.writerow([f'{row[0]:.6f}', *(f'{v:.4f}' for v in row[1:])])


def simulate(d, seed, offset=0.18, clock_drift=0.0, free_s=FREE_S, unrelated=False, drift=False):
    """A whole session. Muse time is the true time; webcam stamps = true - offset - clock_drift x elapsed."""
    os.makedirs(d, exist_ok=True)
    rng = np.random.default_rng(seed)
    cues, fixations, turn, free, end = timeline(rng, free_s)
    t = np.arange(T0, end, 1 / FS)
    gaze, pitch, head, lids = trajectories(t, fixations, turn)
    if unrelated:
        other = [f for f in fixations if f[0] < free[0]] + uncued(np.random.default_rng(seed + 5000), *free)
        muse_gaze, _, muse_head, _ = trajectories(t, other, turn)
    else:
        muse_gaze, muse_head = gaze, head
    blinks = []
    for b in np.sort(rng.uniform(T0 + 12, end - 1, int((end - T0) / 60 * 12))):
        if not blinks or b - blinks[-1] > 1.0:
            blinks.append(float(b))

    # Muse: the eye in the head and the lids, both high-passed by the headset, on the four sites.
    a = 0.1 / (0.1 + 1 / FS)
    seen = signal.lfilter([a, -a], [1, -a], UV_PER_DEG * (muse_gaze - muse_head))
    spike = blink_shape(t, blinks)
    lid_seen = signal.lfilter([a, -a], [1, -a], spike)
    noise = signal.lfilter([1], [1, -0.97], rng.normal(0, 1.2, (t.size, 4)), axis=0)
    channels = {}
    for i, c in enumerate(('TP9', 'AF7', 'AF8', 'TP10')):
        lid = (260.0 * (1 + 0.05 * (c == 'AF8')) * lid_seen) if c in ('AF7', 'AF8') else 0.0
        channels[c] = SHARES[c] * seen + lid + noise[:, i] + rng.normal(0, 5, t.size) + 3 * np.sin(2 * np.pi * 10.2 * t + i)
    write_csv(os.path.join(d, 'eeg.csv'), ('t', 'TP9', 'AF7', 'AF8', 'TP10'),
              zip(t, channels['TP9'], channels['AF7'], channels['AF8'], channels['TP10']))

    # IMU: the head turn about a tilted gravity, with a bias that warms up when drift=True.
    ti = np.arange(T0, end, 1 / 52.0)
    rate = np.interp(ti, t, np.gradient(muse_head) * FS)
    up = np.array([0.0, 0.3, 0.954])
    bias = np.array([0.08, 2.04, 0.22]) + (np.outer((ti - T0) / (end - T0), [0.0, 0.25, 0.1]) if drift else 0.0)
    gyr = -rate[:, None] * up + bias + rng.normal(0, 0.4, (ti.size, 3))
    acc = up + rng.normal(0, 0.004, (ti.size, 3))
    write_csv(os.path.join(d, 'imu.csv'), ('t', 'accel_x', 'accel_y', 'accel_z', 'gyro_x', 'gyro_y', 'gyro_z'),
              zip(ti, *acc.T, *gyr.T))

    # Webcam: what actually happened, on its own clock, with iris and pose noise.
    grid = np.arange(T0 + 1, end, 1 / 30.0)
    true = np.sort(grid + rng.normal(0, 0.002, grid.size))
    g, h, p = (np.interp(true, t, x) for x in (gaze, head, pitch))
    lid = np.interp(true, t, lids)
    closure = np.clip(np.interp(true, t, spike), 0, 1)
    n = true.size
    posture = np.clip((true - free[0]) / (free[1] - free[0]), 0, 1) * 8.0 if drift else 0.0  # the map drifts 8 deg
    ex = lambda: (g - h + (1 - HEAD_TERM) * h + posture) / 120 + rng.normal(0, 0.008, n)  # noqa: E731
    ey = lambda: p / 150 + rng.normal(0, 0.008, n)  # noqa: E731
    ear = lambda: 0.3 * lid * (1 - closure) + rng.normal(0, 0.008, n)  # noqa: E731
    stamps = true - offset - clock_drift * (true - T0)
    seen_face = np.abs(h) < 55
    rows = np.column_stack([stamps, seen_face.astype(float), ex(), ey(), np.full(n, 90.0), ear(), ex(), ey(),
                            np.full(n, 90.0), ear(), h + 3.0 + rng.normal(0, 0.6, n), 1.0 + rng.normal(0, 0.6, n),
                            np.zeros(n), np.zeros(n), np.zeros(n), np.full(n, -55.0)])
    rows[~seen_face, 2:] = np.nan
    write_csv(os.path.join(d, 'webcam.csv'), wg.COLUMNS, rows)
    with open(os.path.join(d, 'cues.json'), 'w') as f:
        json.dump(cues, f)
    truth = {'blinks': blinks, 'free': free, 'offset': offset, 'usable_share': None}
    in_free = (true >= free[0]) & (true < free[1])
    truth['face_share'] = float(np.mean(seen_face[in_free]))
    return d, truth


def test_sync_from_natural_blinks_recovers_offset_and_drift():
    with tempfile.TemporaryDirectory() as tmp:
        d, truth = simulate(os.path.join(tmp, 'a'), 1, offset=0.23, clock_drift=2e-5)
        s = wg.Session(d)
        _, _, found = wg.webcam_blinks(s.cam)
        planted = len(truth['blinks'])
        assert 0.7 * planted <= found.size <= 1.05 * planted, (found.size, planted)  # keyboard looks are not blinks
        q = wg.analyse(s, write=False)
        assert q['sync']['ok'], q['sync']
        for t_mid, got in q['sync']['points']:
            want = 0.23 + 2e-5 * (t_mid - T0)
            assert abs(got - want) < 0.05, (t_mid - T0, got, want)  # a high-passed blink peaks early
        assert q['sync']['drift_s_per_min'] * 1000 > 0.5, q['sync']['drift_s_per_min']
        assert q['gyro'] and abs(q['gyro']['residual_ms']) < 60 and q['gyro']['gain'] > 0.8, q['gyro']
        print('    offset error', [round((v - 0.23 - 2e-5 * (t - T0)) * 1000) for t, v in q['sync']['points']][:4],
              'ms; spread', round(q['sync']['spread_s'] * 1000), 'ms; gyro', round(q['gyro']['residual_ms']), 'ms')


def test_a_failed_sync_is_refused():
    with tempfile.TemporaryDirectory() as tmp:
        d, _ = simulate(os.path.join(tmp, 'a'), 3, free_s=180)
        eeg = wg.load_csv(os.path.join(d, 'eeg.csv'))
        rng = np.random.default_rng(0)
        spikes = np.zeros(eeg['t'].size)
        spikes[rng.integers(0, spikes.size, 400)] = 300.0  # spikes, but not where the blinks are
        noise = rng.normal(0, 3, (eeg['t'].size, 4))
        noise[:, 1] += spikes
        noise[:, 2] += spikes
        write_csv(os.path.join(d, 'eeg.csv'), ('t', 'TP9', 'AF7', 'AF8', 'TP10'), zip(eeg['t'], *noise.T))
        q = wg.analyse(wg.Session(d), write=False)
        assert any(p.startswith('blink sync failed') for p in q['problems']), q['problems']


def test_calibration_is_checked_and_labels_are_flagged():
    with tempfile.TemporaryDirectory() as tmp:
        d, truth = simulate(os.path.join(tmp, 'a'), 2)
        q = wg.analyse(wg.Session(d))
        assert not q['problems'], q['problems']
        assert q['check_deg'] < 2.5, q['check']
        assert abs(q['map']['head_term'] - HEAD_TERM) < 0.1, q['map']
        assert q['map']['turn_check']['median_deg'] < 2.0, q['map']['turn_check']
        # Turned away is left out, and said so; the rest is mostly usable.
        assert q['usable_share'] <= truth['face_share'] + 0.01, (q['usable_share'], truth['face_share'])
        assert q['usable_share'] > truth['face_share'] - 0.15, (q['usable_share'], truth['face_share'])
        assert q['reasons']['face not seen'] > 0.02, q['reasons']
        gaze_csv = wg.load_csv(os.path.join(d, 'gaze.csv'))
        assert abs(np.nanmedian(gaze_csv['t'] - gaze_csv['t_webcam']) - 0.18) < 0.05
        assert os.path.exists(os.path.join(d, 'eye_moves.csv'))


def test_the_map_is_refused_without_a_head_turn():
    with tempfile.TemporaryDirectory() as tmp:
        d, _ = simulate(os.path.join(tmp, 'a'), 5, free_s=180)
        with open(os.path.join(d, 'cues.json')) as f:
            cues = json.load(f)
        for phase in cues['phases']:
            phase['name'] = phase['name'].replace('head_turn', 'skipped')
        for dot in cues['dots']:
            dot['phase'] = dot['phase'].replace('head_turn', 'skipped')
        with open(os.path.join(d, 'cues.json'), 'w') as f:
            json.dump(cues, f)
        q = wg.analyse(wg.Session(d), write=False)
        assert any('head-turn' in p for p in q['problems']), q['problems']


def test_eye_movements_are_found_with_their_sign():
    with tempfile.TemporaryDirectory() as tmp:
        d, _ = simulate(os.path.join(tmp, 'a'), 6, free_s=300)
        s = wg.Session(d)
        q = wg.analyse(s, write=False)
        rng = np.random.default_rng(6)  # the same draw as the simulation, to know where gaze moved
        _, fixations, turn, free, end = timeline(rng, 300)
        t = np.arange(T0, end, 1 / FS)
        gaze, _, head, _ = trajectories(t, fixations, turn)
        eye = gaze - head
        f = np.array(sorted(x for x in fixations if free[0] + 1 < x[0] < free[1] - 1))
        found = q['moves']
        hits = right = n = 0
        for k in range(1, len(f)):
            i = np.searchsorted(t, f[k, 0])
            before, after = eye[i - 26], eye[min(i + 26, t.size - 1)]
            alone = f[k, 0] - f[k - 1, 0] >= 0.5 and (k + 1 == len(f) or f[k + 1, 0] - f[k, 0] >= 0.5)
            if abs(after - before) < 10 or abs(head[i]) > 40 or not alone:
                continue
            n += 1
            near = found[np.abs(found[:, 0] - f[k, 0]) < 0.25]
            if len(near):
                hits += 1
                nearest = near[np.argmin(np.abs(near[:, 0] - f[k, 0]))]
                right += np.sign(nearest[1]) == np.sign(after - before)
        assert n > 20 and hits / n > 0.85 and right >= 0.97 * hits, (n, hits, right)


def test_features_are_causal():
    """Nothing the Muse did later may change a feature now: cut the recording and compare."""
    with tempfile.TemporaryDirectory() as tmp:
        d, _ = simulate(os.path.join(tmp, 'a'), 4, free_s=180)
        s = wg.Session(d)
        cut = s.phase('free')[0] + 40.0
        for lag in (0, 50, 150):
            vor = {'b': PLANTED_REFLEX, 'lag_ms': lag, 'r2': 1.0}
            whole_sig = score.muse_signals(s)
            whole = score.feature_table(s, whole_sig, vor, score.detect_glances(s, False))
            short_s = wg.Session(d)
            for stream in (short_s.eeg, short_s.imu):
                keep = stream['t'] <= cut
                for k in stream:
                    stream[k] = stream[k][keep]
            sig = score.muse_signals(short_s)
            short = score.feature_table(short_s, sig, vor, score.detect_glances(short_s, False))
            k = sig['t'].size - int(0.05 * score.FS)  # interpolation may see one sample ahead
            for name in whole:
                assert np.allclose(whole[name][:k], short[name][:k], atol=1e-6), (lag, name)


def test_finds_a_planted_relationship():
    with tempfile.TemporaryDirectory() as tmp:
        fit = [simulate(os.path.join(tmp, n), seed)[0] for n, seed in (('a', 10), ('b', 11))]
        test = simulate(os.path.join(tmp, 'c'), 12)[0]
        text, r = score.score(fit, test)
        p = r['primary']
        assert p['judged'], text
        assert p['sets']['(a) head']['beats_chance'], text
        assert p['sets']['(b) EOG']['beats_chance'], text
        assert p['sets']['(c) both']['balanced'] > 0.75, text
        assert abs(r['vor']['b'] - PLANTED_REFLEX) < 0.25 * abs(PLANTED_REFLEX), r['vor']
        assert r['glances']['recall'] > r['glances']['null_recall'] + 0.2, r['glances']
        assert 'NOT A CLEAN' not in text
        print('    planted: ' + ', '.join(f"{k} {v['balanced'] * 100:.0f}%" for k, v in p['sets'].items())
              + f"; glances caught {r['glances']['recall'] * 100:.0f}% of shifts")


def test_stays_at_chance_on_unrelated_data_even_when_everything_drifts():
    """The negative control: unrelated labels, and a gyro bias and a webcam map that drift the same
    way in every session, which a circular shift alone would mistake for skill."""
    with tempfile.TemporaryDirectory() as tmp:
        calls, values = [], []
        for variant in ({'unrelated': True}, {'unrelated': True, 'drift': True}):
            fit = [score.Prepared(simulate(os.path.join(tmp, f'{len(calls)}{n}'), seed, **variant)[0])
                   for n, seed in (('a', 20), ('b', 21))]
            for seed in (22, 23):
                _, r = score.score(fit, simulate(os.path.join(tmp, f'{len(calls)}t{seed}'), seed, **variant)[0])
                for name, v in r['primary']['sets'].items():
                    calls.append((variant.get('drift', False), name, v['beats_chance'], round(v['balanced'], 3)))
                    values.append(v['balanced'])
        assert abs(float(np.mean(values)) - 1 / 3) < 0.07, calls
        assert sum(c[2] for c in calls) <= 1, calls


def test_discipline():
    with tempfile.TemporaryDirectory() as tmp:
        entry = {'kind': 'zones', 'rule': 'rule-a', 'data': 'd1', 'fit': ['x']}
        assert score.check_ledger(tmp, entry) == []
        assert score.check_ledger(tmp, entry) == []  # the same scoring again is the same result
        assert score.check_ledger(tmp, {**entry, 'kind': 'glances', 'fit': []}) == []  # another kind of look
        assert len(score.check_ledger(tmp, {**entry, 'rule': 'rule-b'})) == 1
        assert len(score.check_ledger(tmp, {**entry, 'data': 'd2'})) >= 1  # a trimmed or edited session
        assert len(score.check_ledger(tmp, {**entry, 'fit': ['x', 'y']})) >= 1
        try:
            score.score([os.path.join(tmp, 'a'), os.path.join(tmp, 'b')], os.path.join(tmp, 'a/'))
        except SystemExit as err:
            assert 'also in the fit set' in str(err)
        else:
            raise AssertionError('fitting on the held-out session was allowed')


if __name__ == '__main__':
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f'  ok    {name}', flush=True)
        except (AssertionError, SystemExit) as err:
            failed += 1
            print(f'  FAIL  {name}: {err}', flush=True)
    print(f'\n{len(tests) - failed}/{len(tests)} passed')
    raise SystemExit(1 if failed else 0)
