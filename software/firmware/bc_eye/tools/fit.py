"""Fit the board's per-placement calibration from labelled captures.

Two inputs, because no single capture carries both kinds of truth:

  eyecal-*.csv    from `blink_capture.py eyecal` - alternating OPEN/CLOSED blocks, all
                  eight channels, labelled by the voice cue the wearer followed. The only
                  ground truth for a CLOSURE. EVERY one on record is fitted together, not
                  just the newest: REFERENCE.md, "Calibration and the seat check" has the held-out numbers that say a
                  one-capture fit does not survive the crown coming off and going back on.

  gazecal-*.csv   from `gazecal.py` - webcam-aligned, carrying eye aspect ratio (blink
                  truth) and iris position between the eye corners (gaze truth). Blinks
                  are fitted here and NOT from the eyecal blocks.

REFERENCE.md, "Calibration and the seat check" has why each constant is placement-dependent, why the blink fit needs
camera truth, how the scoring weights a miss against a false fire, and what each failure
mode looked like when it was found. Read it before changing the grid or the scoring.

WARNING: the closure replay below is a deliberate SECOND COPY of the state machine in
sim.py, because sim.py's lives inside its main loop around a serial read. If you change
one, change both.

Usage, from software/firmware/bc_eye:
    .venv/bin/python3 tools/fit.py                    every eyecal on record + newest gazecal
    .venv/bin/python3 tools/fit.py <eyecal.csv> ...   just the ones named
    .venv/bin/python3 tools/fit.py --newest-only      the old behaviour: one capture
    .venv/bin/python3 tools/fit.py --since 20261211   leave out captures older than that
    .venv/bin/python3 tools/fit.py --json ...         machine-readable
"""

import csv
import glob
import json
import math
import os
import sys

import numpy as np
from scipy.signal import butter, lfilter, lfilter_zi

FS = 250.0
CHUNK_S = 0.5

HERE = os.path.dirname(os.path.abspath(__file__))
# Where every capture tool reads and writes. The tree was restructured on 2026-12-06 and
# the captures moved to data/capture; the tools kept writing beside themselves.
CAPTURE = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "data", "capture"))

# UK mains. Everything the detectors judge has it taken out first: REFERENCE.md, "Calibration and the seat check",
# "Mains is taken out before anything is judged".
MAINS_HZ = 50.0

# The pooled closure fit. REFERENCE.md, "Calibration and the seat check", "One fit for every seat".
POOL_MAX = 8            # newest usable captures that go in
POOL_MIN_CATCH = 0.8    # a channel no setting can catch this share of is broken contact
POOL_NEWEST_SLACK = 1.0 # what the pooled set may cost the newest capture: one miss
POOL_TIE_SHARE = 0.025  # settings within one closure in forty of the best are a tie
# Every setting is replayed with the half-second grid started at each of these offsets.
# Where the grid falls is an accident of when the stream began, and it alone moves one
# setting between 33 and 38 caught of 40.
ALIGN_S = (0.0, 0.1, 0.2, 0.3, 0.4)

# Fixed in the replay rather than fitted. These are not placement-dependent: the hold
# count is a design choice about how long the wearer waits, and the edge p2p ceiling and
# railed fraction are properties of the front end's range.
EYES_EDGE_P2P_MAX_UV = 2200.0
EYES_NEED_OPEN_S = 6.0
QUIET_OVER_FLOOR = 2.0
FLOOR_PCTL = 25
RAILED_UV = 0.35 * 8388608.0 * 0.134110

# What the fitter is allowed to try. Wider than it looks: the grid is scored exhaustively
# and the cost is a few seconds, so there is no reason to narrow it by guesswork.
GRID = {
    "eyes_rise_uv": [120.0, 180.0, 240.0, 300.0, 350.0, 400.0, 520.0],
    "eyes_plateau_uv": [40.0, 80.0, 120.0, 160.0, 200.0, 260.0, 340.0],
    # 3.0 first and alone unless it fails. The hold is the wearer's wait, not a
    # measurement: Kai picked 3 s on 2026-12-03 after trying 5 and 2, and a fitter that
    # quietly shortens it to win 1.7 s of latency is overruling that choice with a
    # number. The fallbacks exist only for a placement where 3 s cannot catch a closure
    # at all, and fit_closure says so out loud when it reaches for one.
    "eyes_hold_s": [3.0],
    # Reaches lower than it did: with mains taken out a good seat's floor is about
    # 25 uV, where it was 40-950, so the quiet ceiling that works has come down with it.
    "eyes_quiet_uv": [65.0, 80.0, 100.0, 125.0, 150.0, 185.0, 220.0, 320.0],
}

HOLD_FALLBACKS = [3.5, 2.5, 4.0, 2.0]

BLINK_BANDS = [(2.0, 8.0), (3.0, 10.0), (4.0, 12.0), (5.0, 15.0)]
BLINK_KS = [1.8, 2.2, 2.6, 3.0, 3.5, 4.0, 5.0, 6.0]
BLINK_REFRACTORY_S = 1.0

# A blink closes the lid for about 100-400 ms. Anything scored inside this window of a
# camera-seen blink counts as that blink and not as a second one.
BLINK_MATCH_S = 0.4
EAR_BLINK_FRAC = 0.60
EAR_REFRACTORY_S = 0.5


def chunk_len(fs):
    """Samples in one half-second chunk.

    Rounded, not truncated. A capture's rate is read back off its own timestamps and
    comes out as 249.99999999997, which int() turned into 124 samples where sim.py
    uses 125 - so until 2026-12-14 this replayed on a slightly different grid from the
    live detector, and drifted a second against the labels over a two-minute capture.
    """
    return max(1, int(round(fs * CHUNK_S)))


# ------------------------------------------------------------------ mains

def demains(x, fs=FS, tail=None):
    """Take mains out: a causal boxcar exactly one mains cycle long.

    Five samples at 250 SPS, which nulls 50 Hz and 100 Hz exactly and costs 8 ms of
    delay. Returns (filtered, tail); hand the tail back in with the next chunk and the
    result is the same as filtering the whole stream at once, which is how sim.py runs
    it. A rate with less than two samples a cycle is returned as it came.
    """
    n = int(round(fs / MAINS_HZ))
    x = np.asarray(x, dtype=np.float64)
    if n < 2 or x.size == 0:
        return x, np.zeros(0)
    if tail is None or len(tail) != n - 1:
        tail = np.full(n - 1, x[0])
    full = np.concatenate([tail, x])
    c = np.cumsum(np.insert(full - full[0], 0, 0.0))
    return (c[n:] - c[:-n]) / n + full[0], full[-(n - 1):]


# ------------------------------------------------------------------ loading

def load_eyecal(path, need_all=True):
    """Return (t, per-channel uV array of shape (n, 8), state list, fs).

    need_all=False also takes the first two captures on record, which saved CH1 alone:
    their other seven columns come back as NaN. Good enough to pool a closure fit over,
    not to choose a forehead channel from.
    """
    t, chans, state = [], [], []
    with open(path) as fh:
        r = csv.DictReader(fh)
        cols = [f"ch{c+1}_uv" for c in range(8)]
        single = not all(c in r.fieldnames for c in cols)
        if single and (need_all or "uv" not in r.fieldnames):
            raise SystemExit(
                f"{path}: needs all eight channels. It was recorded by an older "
                f"blink_capture.py that saved CH1 only - record a new one.")
        for row in r:
            t.append(float(row["t_s"]))
            if single:
                chans.append([float(row["uv"])] + [float("nan")] * 7)
            else:
                chans.append([float(row[c]) for c in cols])
            state.append(row["state"])
    if len(t) < 2:
        raise SystemExit(f"{path}: too few samples")
    fs = 1.0 / float(np.median(np.diff(t)))
    return np.array(t), np.array(chans), state, fs


def load_gazecal(path):
    """Return a dict of columns from a gazecal CSV, each as a float array."""
    out = {}
    with open(path) as fh:
        r = csv.DictReader(fh)
        for name in r.fieldnames:
            out[name] = []
        for row in r:
            for name in r.fieldnames:
                try:
                    out[name].append(float(row[name]))
                except ValueError:
                    out[name].append(float("nan"))
    return {k: np.array(v) for k, v in out.items()}


def load_gazecal_raw(path):
    """The un-smoothed CH2 beside a gazecal capture: (t of first sample, uV, fs).

    None when there is no dump, or it is one from before 2026-12-14, which numbered its
    samples and did not time them, so they cannot be laid against the camera.
    """
    raw = path[:-len(".csv")] + "-raw.csv"
    if not os.path.exists(raw):
        return None
    cols = load_gazecal(raw)
    if "t_s" not in cols or "ch2_uv" not in cols or cols["t_s"].size < 500:
        return None
    t = cols["t_s"]
    return float(t[0]), cols["ch2_uv"], 1.0 / float(np.median(np.diff(t)))


def blocks(state, t):
    """Contiguous runs of one label, as (label, t_start, t_end)."""
    out, i = [], 0
    while i < len(state):
        j = i
        while j + 1 < len(state) and state[j + 1] == state[i]:
            j += 1
        out.append((state[i], t[i], t[j]))
        i = j + 1
    return out


# ------------------------------------------------------------------ closure replay

def chunk_stats(x, fs):
    """Per-half-second median and detrended peak-to-peak, as sim.py computes them.

    Both are taken after demains(), as sim.py does: without it the peak-to-peak is
    mostly mains, and the quiet gate and the floor it scales with judge hum.
    """
    x, _ = demains(x, fs)
    n = chunk_len(fs)
    k = x.size // n
    med = np.empty(k)
    p2p = np.empty(k)
    idx = np.arange(n)
    for i in range(k):
        seg = x[i * n:(i + 1) * n]
        det = seg - np.polyval(np.polyfit(idx, seg, 1), idx)
        med[i] = np.median(seg)
        p2p[i] = det.max() - det.min()
    return med, p2p


def chunk_floor(p2p):
    """The rolling floor replay_closure judges quiet against, one value a chunk.

    It does not depend on the setting being tried, so a grid search hands it in rather
    than recomputing it: the percentile was 87% of a replay.
    """
    out = np.zeros(p2p.size)
    for i in range(p2p.size):
        hist = p2p[max(0, i - 59):i + 1]
        if hist.size >= 12:
            out[i] = np.percentile(hist, FLOOR_PCTL)
    return out


def replay_closure(med, p2p, p, fs=FS, floors=None):
    """Replay the closure state machine. Returns the chunk indices where it fired.

    med/p2p are per-half-second. Everything that judges a noisy statistic is an aggregate
    over the hold, never per-chunk - per-chunk versions of both the plateau and the quiet
    test each cost real closures before being fixed (REFERENCE.md).
    """
    hold = max(1, int(round(p["eyes_hold_s"] / CHUNK_S)))
    need_open = int(EYES_NEED_OPEN_S / CHUNK_S)
    fires, armed, closed, closed_at = [], [], False, 0
    secmed, p2phist = [], []
    for i in range(med.size):
        secmed.append(med[i])
        p2phist.append(p2p[i])
        secmed = secmed[-60:]
        p2phist = p2phist[-60:]
        if floors is not None:
            floor = float(floors[i])
        else:
            floor = float(np.percentile(p2phist, FLOOR_PCTL)) if len(p2phist) >= 12 else 0.0
        quiet_th = max(p["eyes_quiet_uv"], floor * QUIET_OVER_FLOOR)
        rise = (secmed[-1] - secmed[-3]) if len(secmed) >= 3 else 0.0
        railed = abs(med[i]) > RAILED_UV

        if closed:
            # Release on the downward edge, with a hard dwell cap. Without the edge the
            # latch held for 19.5 s and ate the next attempt.
            if (rise < -150.0 or (i - closed_at) * CHUNK_S > 10.0):
                closed, armed = False, []
            continue

        if (not railed
                and p["eyes_rise_uv"] < rise < p["eyes_rise_max_uv"]
                and p2p[i] < EYES_EDGE_P2P_MAX_UV
                and i >= need_open):
            armed.append([0, secmed[-3], []])

        keep = []
        for cand in armed:
            cand[0] += 1
            cand[2].append(med[i] - cand[1])
            if cand[0] < hold:
                keep.append(cand)
                continue
            if float(np.median(cand[2])) < p["eyes_plateau_uv"]:
                continue
            if float(np.mean(p2phist[-hold:])) < quiet_th:
                fires.append(i)
                closed, closed_at, keep = True, i, []
                break
        armed = keep
    return fires


def score_closure(med, p2p, bl, p, fs=FS, floors=None):
    """Hits, false fires and mean latency for one parameter set.

    A hit is a fire inside a CLOSED block. Latency is measured from the start of the
    block, which is when the voice said "close your eyes" - so it includes the wearer's
    own reaction time and is an upper bound on the detector's.
    """
    fires = replay_closure(med, p2p, p, fs, floors)
    closed_blocks = [b for b in bl if b[0] == "closed"]
    hits, lat, used = 0, [], set()
    false_fires = 0
    for f in fires:
        ft = f * CHUNK_S
        for k, (_, t0, t1) in enumerate(closed_blocks):
            if t0 <= ft <= t1 + 1.0:
                if k not in used:
                    used.add(k)
                    hits += 1
                    lat.append(ft - t0)
                break
        else:
            false_fires += 1
    return {
        "hits": hits,
        "of": len(closed_blocks),
        "false": false_fires,
        "latency_s": float(np.mean(lat)) if lat else float("nan"),
        "fires": fires,
    }


def fit_closure(path, verbose=True):
    """Grid-search the closure constants, and pick the primary forehead channel."""
    t, chans, state, fs = load_eyecal(path, need_all=False)
    bl = blocks(state, t)
    n_closed = sum(1 for b in bl if b[0] == "closed")
    if n_closed < 2:
        raise SystemExit(f"{path}: only {n_closed} closed block(s) - record more reps")

    best = None
    per_channel = {}
    for ch in (0, 1):  # AF7, AF8
        x = chans[:, ch]
        if not np.isfinite(x).all():      # one of the first captures, which saved CH1 alone
            per_channel[ch] = None
            continue
        if abs(float(np.median(x))) > RAILED_UV:
            per_channel[ch] = None
            if verbose:
                print(f"  CH{ch+1} is railed at {np.median(x)/1000:.0f} mV - skipped")
            continue
        med, p2p = chunk_stats(x, fs)
        chbest = None
        for hold in GRID["eyes_hold_s"] + HOLD_FALLBACKS:
            # Every set that scores as well as the best one, not just the first found.
            # A single winner off a grid this coarse is usually sitting on an edge of
            # the region that works, and an edge is the one place a placement that
            # drifts overnight will fall off. So: find the whole winning region, then
            # take the middle of it.
            scored = []
            for rise in GRID["eyes_rise_uv"]:
                for plat in GRID["eyes_plateau_uv"]:
                    for quiet in GRID["eyes_quiet_uv"]:
                        p = {"eyes_rise_uv": rise, "eyes_rise_max_uv": 2500.0,
                             "eyes_plateau_uv": plat, "eyes_hold_s": hold,
                             "eyes_quiet_uv": quiet}
                        scored.append((score_closure(med, p2p, bl, p, fs), p))
            # A miss costs the wearer another 10 s attempt; a false fire draws a card
            # they did not ask for. Falses are weighted the more heavily of the two.
            top = max(s["hits"] - 2.0 * s["false"] for s, _ in scored)
            region = [(s, p) for s, p in scored
                      if (s["hits"] - 2.0 * s["false"]) >= top - 1e-9]
            mid = {k: float(np.median([p[k] for _, p in region]))
                   for k in ("eyes_rise_uv", "eyes_plateau_uv", "eyes_quiet_uv")}
            mid["eyes_rise_max_uv"] = 2500.0
            mid["eyes_hold_s"] = hold
            s_mid = score_closure(med, p2p, bl, mid, fs)
            # The middle of the region is only worth having if it actually works: with a
            # region shaped like an L the centroid can land outside it. Fall back to the
            # best single set when it does.
            if (s_mid["hits"] - 2.0 * s_mid["false"]) < top - 1e-9:
                s_mid, mid = max(region, key=lambda sp: (
                    sp[0]["hits"] - 2.0 * sp[0]["false"], -sp[0]["false"],
                    -(sp[0]["latency_s"] if sp[0]["latency_s"] == sp[0]["latency_s"]
                      else 99)))
                mid = dict(mid)
            chbest = (s_mid, mid, len(region))
            if s_mid["hits"] == s_mid["of"] and s_mid["false"] == 0:
                break
            if verbose and hold == GRID["eyes_hold_s"][0]:
                print(f"  CH{ch+1}: {hold:g} s hold gives {s_mid['hits']}/{s_mid['of']} "
                      f"and {s_mid['false']} false - trying other holds")
        per_channel[ch] = chbest
        if chbest and verbose:
            s = chbest[0]
            print(f"  CH{ch+1}: {s['hits']}/{s['of']} caught, {s['false']} false, "
                  f"{s['latency_s']:.1f} s to fire, {chbest[2]} settings tie")
        if chbest:
            key = (-(chbest[0]["hits"] - 2.0 * chbest[0]["false"]),
                   chbest[0]["latency_s"] if chbest[0]["latency_s"] == chbest[0]["latency_s"]
                   else 99.0)
            if best is None or key < best[0]:
                best = (key, chbest[1], chbest[0], ch)

    if best is None:
        raise SystemExit(f"{path}: neither forehead channel is usable")
    _, p, s, ch = best
    return {
        "eyes_rise_uv": p["eyes_rise_uv"],
        "eyes_rise_max_uv": p["eyes_rise_max_uv"],
        "eyes_plateau_uv": p["eyes_plateau_uv"],
        "eyes_hold_s": p["eyes_hold_s"],
        "eyes_quiet_uv": p["eyes_quiet_uv"],
        "frontal_primary": float(ch),
    }, s, per_channel


# ------------------------------------------------------------------ pooled closure

def _grid(hold):
    for rise in GRID["eyes_rise_uv"]:
        for plat in GRID["eyes_plateau_uv"]:
            for quiet in GRID["eyes_quiet_uv"]:
                yield {"eyes_rise_uv": rise, "eyes_rise_max_uv": 2500.0,
                       "eyes_plateau_uv": plat, "eyes_hold_s": hold,
                       "eyes_quiet_uv": quiet}


def _value(s):
    # The same two-to-one weighting fit_closure uses: a miss costs another attempt, a
    # false fire draws a card nobody asked for.
    return s["hits"] - 2.0 * s["false"]


def eyecal_pool(since=None):
    """Every eyecal capture on record, oldest first. `since` is a YYYYMMDD stamp."""
    if since:
        since = str(since).replace("-", "")
        if len(since) != 8 or not since.isdigit():
            raise SystemExit("--since wants a date as YYYYMMDD")
    out = []
    for path in sorted(glob.glob(os.path.join(CAPTURE, "eyecal-*.csv"))):
        stamp = os.path.basename(path)[len("eyecal-"):len("eyecal-") + 8]
        if since and stamp < since:
            continue
        out.append(path)
    return out


def eyecal_members(path):
    """Each usable forehead channel of one capture, ready to replay at every alignment."""
    t, chans, state, fs = load_eyecal(path, need_all=False)
    if sum(1 for b in blocks(state, t) if b[0] == "closed") < 2:
        return []
    out = []
    for ch in (0, 1):  # AF7, AF8
        x = chans[:, ch]
        if not np.isfinite(x).all() or abs(float(np.median(x))) > RAILED_UV:
            continue
        views = []
        for a in ALIGN_S:
            k = int(round(a * fs))
            med, p2p = chunk_stats(x[k:], fs)
            views.append((med, p2p, chunk_floor(p2p), blocks(state[k:], t[k:] - t[k])))
        out.append({"capture": os.path.basename(path), "ch": ch, "fs": fs,
                    "views": views})
    return out


def score_member(m, p):
    """One setting on one channel, summed over every chunk alignment."""
    hits = of = false = 0
    lat = []
    for med, p2p, floors, bl in m["views"]:
        s = score_closure(med, p2p, bl, p, m["fs"], floors)
        hits += s["hits"]
        of += s["of"]
        false += s["false"]
        if s["latency_s"] == s["latency_s"]:
            lat.append(s["latency_s"])
    return {"hits": hits, "of": of, "false": false,
            "latency_s": float(np.mean(lat)) if lat else float("nan")}


def pool_scores(paths):
    """Score the whole grid on every capture. Returns (grid, members, left_out)."""
    grid = list(_grid(GRID["eyes_hold_s"][0]))
    members, left_out = [], []
    for path in sorted(paths, key=os.path.basename):  # the stamp in the name is the order
        for m in eyecal_members(path):
            m["scores"] = [score_member(m, p) for p in grid]
            m["own"] = max(m["scores"], key=_value)
            m["best_hits"] = max(s["hits"] for s in m["scores"])
            # A channel that NO setting can catch most closures on was not a seat, it
            # was a contact making and breaking. Fitting to it only loosens everything.
            if m["best_hits"] < POOL_MIN_CATCH * m["own"]["of"]:
                left_out.append(m)
            else:
                members.append(m)
    keep = sorted({m["capture"] for m in members})[-POOL_MAX:]
    return grid, [m for m in members if m["capture"] in keep], left_out


def pool_choose(grid, members):
    """The middle of every setting that ties for best over these members.

    Returns (setting, per-member score under it, how many settings tied).
    """
    totals = [sum(_value(m["scores"][i]) for m in members) for i in range(len(grid))]
    top = max(totals)
    slack = POOL_TIE_SHARE * sum(m["scores"][0]["of"] for m in members)
    best = [i for i in range(len(grid)) if totals[i] >= top - slack - 1e-9]
    mid = {k: float(np.median([grid[i][k] for i in best]))
           for k in ("eyes_rise_uv", "eyes_plateau_uv", "eyes_quiet_uv")}
    mid["eyes_rise_max_uv"] = 2500.0
    mid["eyes_hold_s"] = grid[0]["eyes_hold_s"]
    per = [score_member(m, mid) for m in members]
    if sum(_value(s) for s in per) < top - slack - 1e-9:
        # The middle of an L-shaped region can land outside it. Then take the member
        # of the region that scores best, and of those the fewest false fires.
        i = max(best, key=lambda i: (totals[i],
                                     -sum(m["scores"][i]["false"] for m in members)))
        mid = dict(grid[i])
        per = [m["scores"][i] for m in members]
    return mid, per, len(best)


def fit_closure_pooled(paths, verbose=True):
    """One closure set for every seat on record, not one per capture.

    The same scoring as fit_closure, summed over every usable forehead channel of every
    capture at every chunk alignment, and again the middle of the whole winning region.
    REFERENCE.md, "Calibration and the seat check", "One fit for every seat", has the held-out numbers behind it.

    Returns (values, report). The hold stays at the wearer's 3 s and is not searched.
    """
    paths = sorted(paths, key=os.path.basename)
    grid, members, left_out = pool_scores(paths)
    if not members:
        raise SystemExit("no usable eyecal capture to fit - record one")
    mid, per, tie = pool_choose(grid, members)
    n_align = len(ALIGN_S)

    newest = os.path.basename(paths[-1])
    note = None
    at_newest = [(m, s) for m, s in zip(members, per) if m["capture"] == newest]
    if not at_newest:
        mine = [m for m in left_out if m["capture"] == newest]
        if mine:
            note = (f"{newest} is not in the fit: at best it catches "
                    + ", ".join(f"{m['best_hits'] / n_align:.0f}/{m['own']['of'] // n_align} "
                                f"on CH{m['ch']+1}" for m in mine)
                    + ". That is contact, not placement - re-seat and record again.")
        else:
            note = (f"{newest} is not in the fit: it has fewer than two closed blocks, "
                    f"or no forehead channel that is not railed. Record it again.")
    elif (max(_value(s) for _, s in at_newest)
          < max(_value(m["own"]) for m, _ in at_newest) - POOL_NEWEST_SLACK * n_align):
        # The seats on record no longer describe this one - a different reference, a
        # different electrode. Say so and fit the newest alone, as fit_closure does.
        vals, s, _ = fit_closure(paths[-1], verbose=False)
        report = {k: v for k, v in s.items() if k != "fires"}
        report.update(pooled=False, note=(
            f"the older captures disagree with {newest}: their set would cost it more "
            f"than one closure. Fitted to it alone. If the hardware changed, pass "
            f"--since with today's date so they stay out."))
        if verbose:
            print("  " + report["note"])
        return vals, report

    # Which forehead channel leads, from the newest capture that is in the fit.
    last = sorted({m["capture"] for m in members})[-1]
    lead_m, _ = max(
        ((m, s) for m, s in zip(members, per) if m["capture"] == last),
        key=lambda ms: (_value(ms[1]), -(ms[1]["latency_s"]
                                         if ms[1]["latency_s"] == ms[1]["latency_s"]
                                         else 99.0)))
    hits = sum(s["hits"] for s in per)
    of = sum(s["of"] for s in per)
    false = sum(s["false"] for s in per)
    lat = [s["latency_s"] for s in per if s["latency_s"] == s["latency_s"]]
    report = {
        # Whole numbers a alignment, for the app's one-line summary: the mean caught,
        # and any false fire at any alignment rounded UP so it is never hidden.
        "hits": int(round(hits / n_align)),
        "of": int(of // n_align),
        "false": int(math.ceil(false / n_align)),
        "latency_s": float(np.mean(lat)) if lat else float("nan"),
        "pooled": True,
        "tie": tie,
        "alignments": n_align,
        "caught_share": hits / of,
        "false_total": int(false),
        "pool": [{"capture": m["capture"], "channel": m["ch"] + 1,
                  "caught_share": s["hits"] / s["of"], "false_total": s["false"]}
                 for m, s in zip(members, per)],
        "left_out": [{"capture": m["capture"], "channel": m["ch"] + 1,
                      "caught_share": m["best_hits"] / m["own"]["of"]}
                     for m in left_out],
    }
    if note:
        report["note"] = note
    if verbose:
        for row in report["pool"]:
            print(f"  {row['capture']} CH{row['channel']}: "
                  f"{row['caught_share']*100:3.0f}% caught, {row['false_total']} false")
        for row in report["left_out"]:
            print(f"  {row['capture']} CH{row['channel']}: left out - no setting catches "
                  f"more than {row['caught_share']*100:.0f}% (contact, not placement)")
        print(f"  together, over {n_align} alignments of the half-second grid: "
              f"{hits}/{of} caught ({hits/of*100:.0f}%), {false} false, {tie} settings tie")
        if note:
            print("  " + note)
    return {
        "eyes_rise_uv": mid["eyes_rise_uv"],
        "eyes_rise_max_uv": mid["eyes_rise_max_uv"],
        "eyes_plateau_uv": mid["eyes_plateau_uv"],
        "eyes_hold_s": mid["eyes_hold_s"],
        "eyes_quiet_uv": mid["eyes_quiet_uv"],
        "frontal_primary": float(lead_m["ch"]),
    }, report


# ------------------------------------------------------------------ blinks

def ear_blinks(t, ear):
    """Camera ground truth: lid closures from the eye aspect ratio.

    The refractory period is not cosmetic. Without it this counted 46/min with 25 gaps
    under half a second - it was scoring the opening and the closing of one blink as two.
    """
    good = np.isfinite(ear)
    if good.sum() < 10:
        return []
    base = float(np.median(ear[good]))
    th = base * EAR_BLINK_FRAC
    out, last = [], -99.0
    below = False
    for i in range(ear.size):
        if not np.isfinite(ear[i]):
            continue
        if ear[i] < th and not below:
            below = True
            if t[i] - last >= EAR_REFRACTORY_S:
                out.append(t[i])
                last = t[i]
        elif ear[i] >= th:
            below = False
    return out


def replay_blinks(x, fs, band, k, refractory=BLINK_REFRACTORY_S):
    """Streaming band-amplitude blink detector, as sim.py runs it.

    Causal, with the filter state carried across chunks: that is the performance that
    was validated, and a zero-phase filtfilt here would flatter it by using the future.
    """
    bb, ba = butter(2, [band[0] / (fs / 2), band[1] / (fs / 2)], btype="band")
    x, _ = demains(x, fs)
    n = chunk_len(fs)
    zi = None
    bamp, out, last = [], [], -99.0
    for i in range(x.size // n):
        seg = x[i * n:(i + 1) * n]
        if zi is None:
            zi = lfilter_zi(bb, ba) * float(seg[0])
        bseg, zi = lfilter(bb, ba, seg, zi=zi)
        amp = float(np.ptp(bseg))
        bamp.append(amp)
        del bamp[:-60]
        if len(bamp) >= 10:
            base = float(np.median(bamp))
            now = (i + 1) * CHUNK_S
            if amp > k * base and (now - last) >= refractory:
                out.append(now)
                last = now
    return out


def fit_blinks(path, verbose=True):
    """Fit the blink band and threshold multiple against camera-seen blinks."""
    cols = load_gazecal(path)
    if "ear" not in cols:
        raise SystemExit(f"{path}: no 'ear' column - not a gazecal capture")
    ch = "ch2_uv" if "ch2_uv" in cols else "ch1_uv"
    t = cols["t_s"]
    truth = ear_blinks(t, cols["ear"])
    if len(truth) < 5:
        raise SystemExit(
            f"{path}: the camera only saw {len(truth)} blinks. Record again with the "
            f"face lit and square on - without blink truth there is nothing to fit to.")
    dur = float(t[-1] - t[0])
    true_rate = len(truth) * 60.0 / dur
    if verbose:
        print(f"  camera: {len(truth)} blinks in {dur:.0f} s = {true_rate:.0f}/min")

    x = cols[ch]
    fs = 1.0 / float(np.median(np.diff(t))) if t.size > 1 else FS
    t_first = float(t[0])
    # The aligned file holds CH2 median-filtered down to the camera's 30 frames a
    # second, which is not what the detector runs on. gazecal.py also saves the samples
    # as they came, on the video's clock: fit against those when they are there.
    raw = load_gazecal_raw(path)
    if raw is not None:
        t_first, x, fs = raw
        if verbose:
            print(f"  fitting on the raw samples at {fs:.0f} Hz")
    elif verbose:
        print(f"  NOTE: no raw samples beside this capture, so the fit runs on CH2 "
              f"smoothed to {fs:.0f} Hz - not what the detector sees. Record a new one.")
    best = None
    for band in BLINK_BANDS:
        if band[1] >= fs / 2:
            continue
        for k in BLINK_KS:
            got = [t_first + g for g in replay_blinks(x, fs, band, k)]
            # Match each camera blink to the nearest detection, one for one.
            left = list(got)
            tp = 0
            for bt in truth:
                for i, g in enumerate(left):
                    if abs(g - bt) <= BLINK_MATCH_S + CHUNK_S:
                        tp += 1
                        del left[i]
                        break
            fp = len(left)
            recall = tp / len(truth)
            prec = tp / max(1, tp + fp)
            f1 = 2 * recall * prec / (recall + prec) if (recall + prec) else 0.0
            if best is None or f1 > best[0]:
                best = (f1, band, k, tp, fp, recall, prec)
    f1, band, k, tp, fp, recall, prec = best
    if verbose:
        print(f"  best: {band[0]:.0f}-{band[1]:.0f} Hz, K={k} on {ch.upper()[:3]} -> "
              f"{tp}/{len(truth)} caught ({recall*100:.0f}%), {fp} extra, F1 {f1:.2f}")
    return {
        "blink_band_lo_hz": float(band[0]),
        "blink_band_hi_hz": float(band[1]),
        "blink_k": float(k),
        "blink_refractory_s": BLINK_REFRACTORY_S,
    }, {"f1": f1, "recall": recall, "precision": prec, "truth": len(truth),
        "rate_per_min": true_rate, "on_raw": raw is not None}


# ------------------------------------------------------------------ gaze

def fit_gaze(path, verbose=True):
    """Fit the saccade step and full-deflection scale against iris position.

    Absolute level cannot be used: CH7 carries a half-cell offset of tens of millivolts
    against a signal of a few hundred microvolts, and it wanders. So the detector
    integrates level CHANGES and lets the accumulator leak, and what has to be fitted is
    the size of a change that counts as a saccade and the accumulation that means "fully
    over". Both are read off the signal at moments the camera says the eyes moved.
    """
    cols = load_gazecal(path)
    if "iris_rel" not in cols or "ch7_uv" not in cols:
        raise SystemExit(f"{path}: needs iris_rel and ch7_uv")
    t, iris, x = cols["t_s"], cols["iris_rel"], cols["ch7_uv"]
    good = np.isfinite(iris) & np.isfinite(x)
    if good.sum() < 200:
        raise SystemExit(f"{path}: only {int(good.sum())} usable frames")
    t, iris, x = t[good], iris[good], x[good]

    fs = 1.0 / float(np.median(np.diff(t)))
    n = chunk_len(fs)
    k = x.size // n
    xm = np.array([np.median(x[i * n:(i + 1) * n]) for i in range(k)])
    im = np.array([np.median(iris[i * n:(i + 1) * n]) for i in range(k)])

    dx = np.abs(np.diff(xm))
    di = np.abs(np.diff(im))
    # A saccade, by the camera: iris moves more than a quarter of its own full range in
    # half a second. Everything smaller is fixation jitter and drift.
    span = float(np.percentile(im, 95) - np.percentile(im, 5))
    moved = di > 0.25 * span
    still = di < 0.05 * span
    if moved.sum() < 4:
        raise SystemExit(
            f"{path}: the camera saw {int(moved.sum())} eye movements. Record again "
            f"looking deliberately left and right.")

    # The step threshold has to sit above what the signal does while the eyes are still
    # and below what it does when they move. Put it at the midpoint of those two
    # distributions in log space, so neither tail dominates.
    quiet_p90 = float(np.percentile(dx[still], 90)) if still.sum() >= 4 else 0.0
    move_p25 = float(np.percentile(dx[moved], 25))
    if move_p25 <= quiet_p90:
        # The signal moves MORE while the eyes are still than when they move. There is
        # no threshold that separates those, so there is nothing here to fit: on
        # gazecal-20261204-020051 this read 135 uV still against 17 uV moving, and the
        # "step 60 / full 169" it produced was an artifact of the floor in the clamp
        # below, not a measurement. Refusing is the honest answer - CH7 either was not
        # connected, or the iris truth did not line up with the signal. See REFERENCE.md,
        # "What CH7 looks like connected vs floating".
        raise SystemExit(
            f"no gaze information in this capture: CH7 moves {quiet_p90:.0f} uV while "
            f"the eyes are STILL and only {move_p25:.0f} uV when they move. Check the "
            f"canthi pair is connected, then record again.")
    step = math.sqrt(max(quiet_p90, 1.0) * move_p25)
    note = "separated"
    step = float(min(max(step, 40.0), 2000.0))

    # Full deflection: integrate the steps the detector would actually take across each
    # camera-seen sweep from one extreme to the other, and call the median of those
    # "fully over".
    lo, hi = float(np.percentile(im, 10)), float(np.percentile(im, 90))
    sweeps = []
    acc, run = 0.0, False
    for i in range(1, k):
        if abs(xm[i] - xm[i - 1]) > step:
            acc += xm[i] - xm[i - 1]
            run = True
        elif run:
            sweeps.append(abs(acc))
            acc, run = 0.0, False
    if run:
        sweeps.append(abs(acc))
    sweeps = [s for s in sweeps if s > step]
    full = float(np.percentile(sweeps, 70)) if len(sweeps) >= 4 else step * 3.0
    full = float(min(max(full, step * 1.5), 5000.0))

    if verbose:
        print(f"  gaze: still p90 {quiet_p90:.0f} uV, moving p25 {move_p25:.0f} uV "
              f"({note}) -> step {step:.0f} uV")
        print(f"  {len(sweeps)} sweeps, full deflection {full:.0f} uV")
    return {
        "gaze_step_uv": round(step, 1),
        "gaze_leak_s": 4.0,
        "gaze_full_uv": round(full, 1),
    }, {"quiet_p90": quiet_p90, "move_p25": move_p25, "sweeps": len(sweeps),
        "separated": move_p25 > quiet_p90}


# ------------------------------------------------------------------ CLI

def fit_all(eyecal=None, gazecal=None, verbose=True, pool=None):
    """Fit everything available. Missing inputs leave their fields out, not guessed.

    `pool` is a list of eyecal captures to fit together; `eyecal` alone is one capture
    fitted by itself, which is what this did before 2026-12-14.
    """
    out, report = {}, {}
    if pool:
        if verbose:
            print(f"\nclosure, from {len(pool)} capture(s) together")
        vals, s = fit_closure_pooled(pool, verbose)
        out.update(vals)
        report["closure"] = s
        report["closure"]["channel"] = int(vals["frontal_primary"]) + 1
    elif eyecal:
        if verbose:
            print(f"\nclosure, from {os.path.basename(eyecal)}")
        vals, s, _ = fit_closure(eyecal, verbose)
        out.update(vals)
        report["closure"] = {k: v for k, v in s.items() if k != "fires"}
        report["closure"]["channel"] = int(vals["frontal_primary"]) + 1
    if gazecal:
        if verbose:
            print(f"\nblinks, from {os.path.basename(gazecal)}")
        vals, s = fit_blinks(gazecal, verbose)
        out.update(vals)
        report["blinks"] = s
        if verbose:
            print(f"\ngaze, from {os.path.basename(gazecal)}")
        try:
            vals, s = fit_gaze(gazecal, verbose)
            out.update(vals)
            report["gaze"] = s
        except SystemExit as exc:
            # A capture can carry good blink truth and no usable gaze: the wearer blinked
            # but did not look around. Keep the blink fit rather than losing both.
            if verbose:
                print(f"  skipped: {exc}")
            report["gaze"] = {"skipped": str(exc)}
    return out, report


def newest_gazecal():
    hits = [p for p in sorted(glob.glob(os.path.join(CAPTURE, "gazecal-*.csv")))
            if "raw" not in os.path.basename(p)]
    return hits[-1] if hits else None


def main():
    argv = sys.argv[1:]
    as_json = "--json" in argv
    newest_only = "--newest-only" in argv
    since = None
    for arg in list(argv):
        if arg.startswith("--since="):
            since = arg.split("=", 1)[1]
            argv.remove(arg)
    if "--since" in argv:
        at = argv.index("--since")
        if at + 1 >= len(argv):
            raise SystemExit("--since needs a date, as YYYYMMDD")
        since = argv[at + 1]
        del argv[at:at + 2]
    args = [a for a in argv if not a.startswith("--")]
    pool, gazecal = [], None
    for a in args:
        base = os.path.basename(a)
        if base.startswith("eyecal"):
            pool.append(a)
        elif base.startswith("gazecal"):
            gazecal = a
    if not args:
        pool = eyecal_pool(since)
        gazecal = newest_gazecal()
    if not pool and not gazecal:
        raise SystemExit(f"nothing to fit in {CAPTURE}. Give an eyecal and/or a gazecal CSV.")

    if newest_only and pool:
        out, report = fit_all(sorted(pool, key=os.path.basename)[-1], gazecal,
                              verbose=not as_json)
    else:
        out, report = fit_all(None, gazecal, verbose=not as_json, pool=pool)
    if as_json:
        print(json.dumps({"values": out, "report": report,
                          "eyecal": pool, "gazecal": gazecal}, indent=2))
        return
    print("\nfitted calibration")
    for k, v in out.items():
        print(f"  {k:22s} {v:g}")
    print("\nwrite it to the board with:")
    print("  .venv/bin/python3 tools/calibrate.py --fit-only")


if __name__ == "__main__":
    main()
