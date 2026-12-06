"""Evaluate the seal gesture (double blink) against every recording that has ground truth.

    PYTHONPATH=. <python> software/utilities/eval_seal.py [candidate.py] [--detail] [--offsets]

With no candidate it scores the code as shipped. A candidate file may define any of:
    blink_config() -> BlinkConfig                      detector settings
    keep(blink, stream) -> bool                        drop blinks before the tracker; `stream` is the
                                                       BlinkStream (stream._noise_value: tracked (D, L, R) uV)
    tracker(cfg) -> object with push(blink) -> (first, second) | None
Everything runs through the streaming path in 0.1 s chunks with the gyro, as a reading does
(the stream's result does not depend on the chunk size). It can depend on when the stream
started, for events in the first ~30 s while the noise estimate fills - and most cued rounds
are in that stretch - so --offsets repeats the evaluation with the first 0-25 samples dropped
and reports the spread. Read a difference smaller than that spread as no difference.

Ground truth (all one wearer, one Muse 2):
  attempts   cued double blinks that should seal: doubleblink (eyes open), closedseal (eyes closed,
             open-then-double-blink). 7 rounds each, practice included.
  controls   closedseal rounds 8-9: open the eyes only, no double blink. Should not seal. Their window
             starts at the tone: a double before it was not a response (it counts as eyes closed).
  false      seals nobody asked for, by condition: quiet eyes-closed (quietclosed), eyes mostly closed
             between cued seals (closedseal), eyes open (cued single blinks, held closures, instructions,
             2026-09-24 wear), and 2026-09-24 sessions (eyes-open baseline + eyes-closed reading,
             phase times not recorded).
  singles    cued single-blink recall (blinkcued, tones 5-15), so a detector change that helps the seal
             but costs ordinary blinks shows up.
  info       2026-10-21 deliberate rapid blink trains: doubles are expected there, not scored.
"""
import csv, importlib.util, json, os, sys
import numpy as np
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))  # software/, for `crown`
from crown.processing.blinks import BlinkConfig, BlinkStream, DoubleBlinkTracker
from crown.types import Chunk

REC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'recordings')
CH = ('TP9', 'AF7', 'AF8', 'TP10')
G = ('gyro_x', 'gyro_y', 'gyro_z')
DOUBLE, CLOSED, QUIET = '20261023-183605-doubleblink', '20261023-184414-closedseal', '20261023-184946-quietclosed'
CUED, LONG = '20261023-182721-blinkcued', '20261023-183154-longblink'
WORN = ('20260924-202051-worn', '20260924-203731-worn2')
SESSIONS = ('20260924-193819-reading', '20260924-204356-reading', '20260924-212643-reading')
TRAINS = ('20261021-140251-blinks', '20261021-140531-blinkrun')
WINDOW = {DOUBLE: (-0.3, 2.5), CLOSED: (-0.3, 3.5)}


def _csv(p):
    r = list(csv.reader(open(p)))
    return r[0], np.array(r[1:], dtype=float)


_cache = {}


def _load(name):
    if name not in _cache:
        d = os.path.join(REC, name)
        h, e = _csv(f'{d}/eeg.csv')
        hi, di = _csv(f'{d}/imu.csv')
        ci = {k: j for j, k in enumerate(hi)}
        cues = json.load(open(f'{d}/cues.json')) if os.path.exists(f'{d}/cues.json') else {}
        _cache[name] = dict(ts=e[:, 0], data=np.vstack([e[:, list(h).index(k)] for k in CH]),
                            it=di[:, 0], gyro=np.vstack([di[:, ci[k]] for k in G]), cues=cues)
    return _cache[name]


def run(name, cand, skip=0):
    """All blinks and doubles in one recording, streamed as a reading would (first `skip` samples dropped)."""
    r = _load(name); ts = r['ts'][skip:]; data = r['data'][:, skip:]; fs = (len(ts) - 1) / (ts[-1] - ts[0])
    cfg = cand.get('blink_config', BlinkConfig)()
    keep = cand.get('keep', lambda b, s: True)
    tr = cand.get('tracker', DoubleBlinkTracker)(cfg)
    bs = BlinkStream(CH, fs, cfg)
    blinks, doubles, j, step = [], [], 0, int(0.1 * fs)
    for a in range(0, len(ts), step):
        b = min(len(ts), a + step); k = np.searchsorted(r['it'], ts[b - 1], side='right')
        if k > j:
            bs.push_imu(Chunk(kind='imu', timestamps=r['it'][j:k], data=r['gyro'][:, j:k], channels=G, sample_rate=52.0)); j = k
        for bl in bs.push(data[:, a:b], ts[a:b]):
            if not keep(bl, bs):
                continue
            blinks.append(bl)
            p = tr.push(bl)
            if p:
                doubles.append(p)
    return dict(t0=ts[0], minutes=(ts[-1] - ts[0]) / 60, blinks=blinks, doubles=doubles, cues=r['cues'])


def _window(rd, win):
    return (0.0, win[1]) if rd.get('kind') == 'control' else win


def _assign(doubles, rounds, win):
    """Map each double to the latest round whose window holds it; return (per-round, unassigned)."""
    hit, rest = {i: [] for i in range(len(rounds))}, []
    for p in doubles:
        t = p[1].t
        owners = [i for i, rd in enumerate(rounds)
                  if rd['cue'] + _window(rd, win)[0] <= t <= rd['cue'] + _window(rd, win)[1]]
        (hit[max(owners, key=lambda i: rounds[i]['cue'])] if owners else rest).append(p)
    return hit, rest


def evaluate(cand=None, skip=0):
    cand = cand or {}
    out = dict(attempts=[0, 0], attempts_open=[0, 0], attempts_closed=[0, 0], controls=[0, 0],
               false={}, minutes={}, singles=[0, 0, 0], trains=0, notes=[])

    def false_seal(cat, name, p, t0):
        out['false'].setdefault(cat, []).append((name, p[1].t - t0, p[0].amplitude_uv, p[1].amplitude_uv))

    for name, key in ((DOUBLE, 'attempts_open'), (CLOSED, 'attempts_closed')):
        res = run(name, cand, skip); rounds = res['cues']['rounds']
        hit, rest = _assign(res['doubles'], rounds, WINDOW[name])
        for i, rd in enumerate(rounds):
            if rd.get('kind') == 'control':
                out['controls'][1] += 1; out['controls'][0] += bool(hit[i])
                for p in hit[i]:
                    false_seal('control: eyes opened, no double blink', name, p, res['t0'])
                continue
            out[key][1] += 1; out[key][0] += bool(hit[i])
            if not hit[i]:
                bl = [b for b in res['blinks'] if rd['cue'] + WINDOW[name][0] <= b.t <= rd['cue'] + WINDOW[name][1]]
                out['notes'].append(f"missed seal {name} round {i + 1}: blinks "
                                    + (", ".join(f"+{b.t - rd['cue']:.2f}s {b.amplitude_uv:.0f}uV" for b in bl) or "none"))
        # closedseal: eyes closed from the first instruction to "Done. You can open your eyes"
        # just after the last round; eyes open after that, and throughout doubleblink.
        shut_until = rounds[-1]['cue'] + WINDOW[name][1] if name == CLOSED else res['t0']
        for p in rest:
            false_seal('eyes mostly closed, between cued seals' if p[1].t <= shut_until else 'eyes open',
                       name, p, res['t0'])
        shut = max(0.0, (shut_until - res['t0']) / 60)
        out['minutes']['eyes mostly closed, between cued seals'] = (
            out['minutes'].get('eyes mostly closed, between cued seals', 0) + shut)
        out['minutes']['eyes open'] = out['minutes'].get('eyes open', 0) + res['minutes'] - shut
    out['attempts'] = [out['attempts_open'][0] + out['attempts_closed'][0],
                       out['attempts_open'][1] + out['attempts_closed'][1]]

    res = run(QUIET, cand, skip); c = res['cues']
    for p in res['doubles']:
        inside = c['closed_start'] <= p[1].t <= c['closed_end']
        false_seal('eyes closed, quiet' if inside else 'eyes open', QUIET, p, res['t0'])
    closed_min = (c['closed_end'] - c['closed_start']) / 60
    out['minutes']['eyes closed, quiet'] = closed_min
    out['minutes']['eyes open'] = out['minutes'].get('eyes open', 0) + res['minutes'] - closed_min

    for name in (CUED, LONG) + WORN:
        res = run(name, cand, skip)
        for p in res['doubles']:
            false_seal('eyes open', name, p, res['t0'])
        out['minutes']['eyes open'] += res['minutes']
        if name == CUED:
            cues = np.array(res['cues']['cues'])[4:15]
            times = sorted(b.t for b in res['blinks']); used = set()
            for cue in cues:
                cand_i = [i for i, t in enumerate(times) if -0.6 <= t - cue <= 1.5 and i not in used]
                if cand_i:
                    used.add(cand_i[0])
            between = [t for i, t in enumerate(times) if i not in used and cues[0] - 1 <= t <= cues[-1] + 2]
            out['singles'] = [len(used), len(cues), len(between)]
    for name in SESSIONS:
        res = run(name, cand, skip)
        for p in res['doubles']:
            false_seal('2026-09-24 sessions (mixed)', name, p, res['t0'])
        out['minutes']['2026-09-24 sessions (mixed)'] = out['minutes'].get('2026-09-24 sessions (mixed)', 0) + res['minutes']
    for name in TRAINS:
        out['trains'] += len(run(name, cand, skip)['doubles'])
    return out


def report(out, detail=False):
    a, ao, ac, ctl = out['attempts'], out['attempts_open'], out['attempts_closed'], out['controls']
    print(f"seal attempts sealed:       {a[0]}/{a[1]}   (eyes open {ao[0]}/{ao[1]}, eyes closed {ac[0]}/{ac[1]})")
    print(f"controls sealed (want 0):   {ctl[0]}/{ctl[1]}   (eyes opened, no double blink)")
    print("false seals:")
    for cat in ('eyes closed, quiet', 'eyes mostly closed, between cued seals', 'eyes open', '2026-09-24 sessions (mixed)'):
        n = len(out['false'].get(cat, []))
        print(f"  {cat:40s} {n:2d}  in {out['minutes'].get(cat, 0):4.1f} min")
    print(f"cued single blinks (tones 5-15): {out['singles'][0]}/{out['singles'][1]} detected, "
          f"{out['singles'][2]} other detections between tones")
    print(f"info: doubles in 2026-10-21 rapid blink trains: {out['trains']}")
    if detail:
        for cat, items in out['false'].items():
            for name, t, a1, a2 in items:
                print(f"  false [{cat}] {name} at {t:.1f}s  ({a1:.0f}/{a2:.0f} uV)")
        for n in out['notes']:
            print("  " + n)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    cand = {}
    if args:
        spec = importlib.util.spec_from_file_location('candidate', args[0])
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        cand = {k: getattr(mod, k) for k in ('blink_config', 'keep', 'tracker') if hasattr(mod, k)}
    if '--offsets' in sys.argv:
        print("start offset (samples dropped): sealed | controls | false: quiet, between, open, 09-24 | singles | trains")
        for k in (0, 6, 13, 19, 25):
            o = evaluate(cand, k); f = [len(o['false'].get(c, [])) for c in
                 ('eyes closed, quiet', 'eyes mostly closed, between cued seals', 'eyes open', '2026-09-24 sessions (mixed)')]
            print(f"  {k:2d}: {o['attempts'][0]}/{o['attempts'][1]} | {o['controls'][0]}/{o['controls'][1]} | "
                  f"{f[0]}, {f[1]}, {f[2]}, {f[3]} | {o['singles'][0]}/{o['singles'][1]} +{o['singles'][2]} | {o['trains']}")
        print()
    report(evaluate(cand), detail='--detail' in sys.argv)
