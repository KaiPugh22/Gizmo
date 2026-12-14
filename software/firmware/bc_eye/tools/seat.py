#!/usr/bin/env python3
"""The seat check: twenty seconds after the crown goes back on, say what needs doing.

Wear it, eyes open, blink as you normally would. No cues, no webcam, nothing to follow.
It looks at both forehead electrodes, picks the one to lead, and compares the size of
your blinks with their size when the calibration on the board was fitted. The answer is
one of three: carry on, fix this pad, or this seat is new - record one capture.

    .venv/bin/python3 tools/seat.py                    watch the board for 20 s
    .venv/bin/python3 tools/seat.py 30                 ...or longer
    .venv/bin/python3 tools/seat.py --replay <csv> [--at 24] [30]   the same, on a recording
    .venv/bin/python3 tools/seat.py --anchor           rewrite the anchor from the captures
    .venv/bin/python3 tools/seat.py --json             machine-readable

It never writes to the board. sim.py runs the same check on its own first twenty
seconds, so this command is for when you only want the answer.

REFERENCE.md, "Calibration and the seat check" has what each number was measured against, and what is still a guess.
"""
import json
import os
import sys
import time

import numpy as np
from scipy.signal import butter, lfilter, lfilter_zi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fit as fitmod  # noqa: E402  - after the path insert, deliberately

SEAT_S = 20.0
ANCHOR_PATH = os.path.join(fitmod.CAPTURE, "seat-anchor.json")
FOREHEAD = ((0, "AF7"), (1, "AF8"))

# Every threshold below is explained in REFERENCE.md, "Calibration and the seat check", "What it measures".
POOR_FLOOR_UV = 1000.0      # median peak-to-peak past this: on, but not a usable contact
BREAK_UV = 2500.0           # a half-second jump no eye makes; the closure detector's ceiling
BREAKS_BAD = 2              # this many in one check is a contact making and breaking
MAINS_HIGH_UV = 200.0       # mains past this is the reference or the bias, not the pad
LEAD_SWITCH_RATIO = 1.4     # the other channel must be this much quieter to lead instead
MIN_BLINKS = 4              # fewer than this and the blink size is not judged
SCALE_LO, SCALE_HI = 0.5, 2.0   # blink size against the anchor, outside every seat on record
BIAS_BAD_PCT = 40.0         # past this the loop is not holding the common mode

DEFAULT_CAL = {"blink_band_lo_hz": 3.0, "blink_band_hi_hz": 10.0, "blink_k": 3.5,
               "blink_refractory_s": 1.0, "frontal_primary": 1.0}


# ------------------------------------------------------------------ measuring

def blink_heights(x, fs, cal):
    """Blinks as the live detector finds them, and how tall each stood.

    x is one forehead channel with mains already out. Detection is sim.py's rule, so the
    count is the count the live tool would show. The height is the top of the blink's
    half-second above the median of the half-second before it, in raw microvolts: the
    same quantity the closure thresholds are in, which the band amplitude is not.
    """
    band = (cal["blink_band_lo_hz"], cal["blink_band_hi_hz"])
    bb, ba = butter(2, [band[0] / (fs / 2), band[1] / (fs / 2)], btype="band")
    n = fitmod.chunk_len(fs)
    zi, bamp, out, last = None, [], [], -99.0
    for i in range(x.size // n):
        seg = x[i * n:(i + 1) * n]
        if zi is None:
            zi = lfilter_zi(bb, ba) * float(seg[0])
        bseg, zi = lfilter(bb, ba, seg, zi=zi)
        amp = float(np.ptp(bseg))
        bamp.append(amp)
        del bamp[:-60]
        if len(bamp) < 10 or i == 0:
            continue
        now = (i + 1) * fitmod.CHUNK_S
        if (amp > cal["blink_k"] * float(np.median(bamp))
                and now - last >= cal["blink_refractory_s"]):
            last = now
            out.append((now, float(seg.max() - np.median(x[(i - 1) * n:i * n]))))
    return out


def measure_channel(x, fs, cal):
    """One forehead channel over the window."""
    n = fitmod.chunk_len(fs)
    clean, _ = fitmod.demains(x, fs)
    med, p2p = fitmod.chunk_stats(x, fs)
    k = med.size
    # Mains, as the peak-to-peak of the 50 Hz component alone: each half-second laid
    # against one mains-frequency sinusoid, which a half-second holds a whole number of
    # cycles of. Not "whatever the boxcar removed" - that is mostly muscle and noise
    # above 20 Hz, and would blame the reference for a tense brow.
    ref = np.exp(-2j * np.pi * fitmod.MAINS_HZ * np.arange(n) / fs)
    mains = float(np.median([4.0 / n * abs(np.dot(x[i * n:(i + 1) * n]
                                                   - x[i * n:(i + 1) * n].mean(), ref))
                             for i in range(k)])) if k else 0.0
    steps = np.abs(np.diff(med)) if k > 1 else np.zeros(0)
    blinks = blink_heights(clean, fs, cal)
    # The detector spends its first five seconds learning its own baseline and finds
    # nothing in them, so the rate is over what is left.
    judged_s = max(1.0, x.size / fs - 10 * fitmod.CHUNK_S)
    return {
        "offset_mv": float(np.median(x)) / 1000.0,
        "railed": bool(abs(float(np.median(x))) > fitmod.RAILED_UV),
        "floor_uv": float(np.percentile(p2p, fitmod.FLOOR_PCTL)) if k else 0.0,
        "p2p_uv": float(np.median(p2p)) if k else 0.0,
        "mains_uv": mains,
        "breaks": int((steps > BREAK_UV).sum()),
        "blinks": len(blinks),
        "blink_rate_per_min": len(blinks) * 60.0 / judged_s,
        "blink_uv": float(np.median([h for _, h in blinks])) if blinks else None,
    }


def measure(uv, fs, cal=None):
    """Both forehead channels. uv is (samples, 8) in microvolts, as `raw <s> 0` sends it."""
    cal = dict(DEFAULT_CAL, **(cal or {}))
    uv = np.asarray(uv, dtype=np.float64)
    out = {"seconds": uv.shape[0] / fs, "channels": {}}
    for ch, name in FOREHEAD:
        x = uv[:, ch]
        if not np.isfinite(x).all():
            continue
        m = measure_channel(x, fs, cal)
        m["name"] = name
        out["channels"][ch] = m
    return out


# ------------------------------------------------------------------ judging

def judge(m, anchor=None, cal=None, bias_pct=None):
    """Turn a measurement into a verdict a person can act on.

    Returns the measurement with a verdict on each channel, the channel that should
    lead, an `action` - "ok", "fix", "new-seat" or "unsure" - and the lines to say.
    """
    cal = dict(DEFAULT_CAL, **(cal or {}))
    chans = m["channels"]
    for c in chans.values():
        if c["railed"]:
            c["verdict"] = "RAILED - no electrode, or shorted"
        elif c["breaks"] >= BREAKS_BAD:
            c["verdict"] = "making and breaking - loose pad or lead"
        elif c["p2p_uv"] > POOR_FLOOR_UV:
            c["verdict"] = "poor - dry pad?"
        else:
            c["verdict"] = "ok"
    good = [ch for ch, c in chans.items() if c["verdict"] == "ok"]
    say = []

    # Which one leads. The calibrated primary keeps the job unless it is out, or the
    # other is clearly quieter - the same rule and ratio sim.py switches on mid-run.
    want = int(round(cal["frontal_primary"]))
    lead = None
    if good:
        lead = want if want in good else good[0]
        for ch in good:
            # Median peak-to-peak, not the floor: it is what sim.py's running rule
            # compares, so the two cannot disagree about the same twenty seconds.
            if chans[ch]["p2p_uv"] * LEAD_SWITCH_RATIO < chans[lead]["p2p_uv"]:
                lead = ch

    action = "ok"
    if not good:
        action = "fix"
        if len(chans) > 1 and all(c["verdict"] != "ok" for c in chans.values()):
            # REFERENCE.md, "Reading the whole channel set tells you which electrode
            # failed": both forehead channels going together is what they share.
            say.append("Both forehead channels are bad at once, so look at what they "
                       "share first: the reference (left mastoid), then the bias pad.")
        else:
            say.append("No usable forehead electrode. Re-wet it and press it down.")
    else:
        for ch, c in chans.items():
            if c["verdict"] != "ok":
                say.append(f"{c['name']} is out ({c['verdict']}); {chans[lead]['name']} "
                           f"carries it alone. Worth fixing, not a reason to stop.")
        if bias_pct is not None and bias_pct > BIAS_BAD_PCT:
            action = "fix"
            say.append(f"Bias is at {bias_pct:.0f}% of its swing: the loop is not holding "
                       f"the common mode. Fix the bias pad before anything else.")
        elif all(chans[ch]["mains_uv"] > MAINS_HIGH_UV for ch in good):
            say.append(f"Mains pickup is high ({chans[lead]['mains_uv']:.0f} uV) on every "
                       f"channel: that is the reference or the bias pad, not the forehead. "
                       f"It is filtered out, so this is a warning, not a stop.")

    scale = None
    if lead is not None and action == "ok":
        c = chans[lead]
        ref = (anchor or {}).get("blink_uv")
        if c["blinks"] < MIN_BLINKS or c["blink_uv"] is None:
            action = "unsure"
            say.append(f"{c['blinks']} blink{'' if c['blinks'] == 1 else 's'} in "
                       f"{m['seconds']:.0f} s, too few to size. The contact is fine; "
                       f"blink normally and look again if the detector misbehaves.")
        elif not ref:
            say.append(f"Blinks stand {c['blink_uv']:.0f} uV. There is no anchor to "
                       f"compare with yet: run tools/seat.py --anchor once.")
        else:
            scale = c["blink_uv"] / ref
            if SCALE_LO <= scale <= SCALE_HI:
                say.append(f"Blinks stand {c['blink_uv']:.0f} uV, {scale:.2f}x their "
                           f"size at calibration. Same seat as far as the detector "
                           f"cares: nothing to redo.")
            else:
                action = "new-seat"
                say.append(f"Blinks stand {c['blink_uv']:.0f} uV, {scale:.2f}x their "
                           f"size at calibration - outside every seat on record. The "
                           f"thresholds may not fit this one. Record a capture so it "
                           f"joins the fit: tools/calibrate.py --quick --no-camera")
    out = dict(m)
    out.update(lead=lead, action=action, scale=scale, say=say, bias_pct=bias_pct)
    return out


def report_lines(j):
    """The verdict as text, one list of lines."""
    lines = [f"  seat check, {j['seconds']:.0f} s"]
    for ch, c in sorted(j["channels"].items()):
        blink = (f"{c['blinks']} blinks, {c['blink_uv']:.0f} uV" if c["blink_uv"] is not None
                 else f"{c['blinks']} blinks")
        lines.append(
            f"    {c['name']} (CH{ch+1})  floor {c['floor_uv']:5.0f} uV   mains "
            f"{c['mains_uv']:5.0f} uV   {blink:<20s} "
            f"{c['verdict']}{'   <- leads' if ch == j['lead'] else ''}")
    if j.get("bias_pct") is not None:
        lines.append(f"    bias at {j['bias_pct']:.0f}% of its swing")
    lines.append("")
    lines += ["  " + line for line in j["say"]]
    return lines


def one_line(j):
    """The verdict in the space sim.py's display has for it."""
    if j["lead"] is None:
        return "no usable forehead electrode - " + (j["say"][0] if j["say"] else "")
    lead = j["channels"][j["lead"]]["name"]
    if j["action"] == "ok" and j["scale"] is not None:
        return f"ok - {lead} leads, blinks {j['scale']:.2f}x their calibrated size"
    if j["action"] == "new-seat":
        return (f"NEW SEAT - blinks {j['scale']:.2f}x their calibrated size; "
                f"record a capture (calibrate.py --quick --no-camera)")
    if j["action"] == "fix":
        return j["say"][-1]
    if j["action"] == "unsure":
        n = j["channels"][j["lead"]]["blinks"]
        return f"contact ok - {lead} leads; {n} blink{'' if n == 1 else 's'} so far, too few to size"
    return f"contact ok - {lead} leads; no anchor to size blinks against (seat.py --anchor)"


# ------------------------------------------------------------------ the anchor

def anchor_from(paths, cal=None):
    """What a blink measured when the calibration was fitted.

    Taken from the OPEN blocks of the eyecal captures the fit used: the wearer was
    blinking normally there and doing nothing else. One number over every capture and
    both forehead channels, because on record the two are not distinguishable - see
    REFERENCE.md, "Calibration and the seat check", "The anchor".
    """
    cal = dict(DEFAULT_CAL, **(cal or {}))
    heights, rates, floors, used = [], [], [], []
    for path in paths:
        t, chans, state, fs = fitmod.load_eyecal(path, need_all=False)
        opened = np.array([s == "open" for s in state])
        open_s = float(opened.sum()) / fs
        for ch, _ in FOREHEAD:
            x = chans[:, ch]
            if not np.isfinite(x).all() or abs(float(np.median(x))) > fitmod.RAILED_UV:
                continue
            c = measure_channel(x, fs, cal)
            if c["breaks"] >= BREAKS_BAD or c["p2p_uv"] > POOR_FLOOR_UV:
                continue
            clean, _ = fitmod.demains(x, fs)
            mine = [h for when, h in blink_heights(clean, fs, cal)
                    if opened[min(opened.size - 1, int(when * fs) - 1)]]
            if len(mine) < MIN_BLINKS:
                continue
            heights.append(float(np.median(mine)))
            rates.append(len(mine) * 60.0 / max(1.0, open_s))
            floors.append(c["floor_uv"])
            used.append(f"{os.path.basename(path)} CH{ch+1}")
    if not heights:
        return None
    return {
        "blink_uv": float(np.median(heights)),
        "blink_uv_range": [float(min(heights)), float(max(heights))],
        "blink_rate_per_min": float(np.median(rates)),
        "floor_uv": float(np.median(floors)),
        "from": used,
        "written": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


def load_anchor():
    try:
        with open(ANCHOR_PATH) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def save_anchor(anchor):
    os.makedirs(os.path.dirname(ANCHOR_PATH), exist_ok=True)
    with open(ANCHOR_PATH, "w") as fh:
        json.dump(anchor, fh, indent=2)
    return ANCHOR_PATH


# ------------------------------------------------------------------ the board

def record(fd, seconds):
    """Ask the board for every channel and return (uV array, fs), or (None, fs)."""
    import calibrate
    raw = calibrate.ask(fd, f"raw {int(seconds)} 0", seconds + 3.0)
    rows, scales, fs = [], None, fitmod.FS
    for line in raw.splitlines():
        if line.startswith("raw begin"):
            for part in line.split():
                if part.startswith("rate="):
                    fs = float(part.split("=", 1)[1])
        elif line.startswith("raw scale"):
            try:
                scales = [float(v) for v in line.split()[2:]]
            except ValueError:
                scales = None
            if scales is not None and len(scales) < 8:
                scales = None            # a line that lost its end; use the one scale
        elif "," in line and not line.startswith("raw"):
            f = line.split(",")
            if len(f) >= 9:
                try:
                    rows.append([int(v) for v in f[1:9]])
                except ValueError:
                    pass
    if len(rows) < fs * 8:
        return None, fs
    return np.array(rows, dtype=np.float64) * np.array(scales or [0.134110] * 8), fs


def bias_percent(fd):
    import calibrate
    text = calibrate.ask(fd, "bias", 1.5)
    for line in text.splitlines():
        if "BIASOUT" in line and "%" in line:
            try:
                return float(line.split("%")[0].split()[-1])
            except (ValueError, IndexError):
                return None
    return None


def main():
    argv = sys.argv[1:]
    as_json = "--json" in argv
    replay, at = None, 0.0
    for flag in ("--replay", "--at"):
        if flag in argv:
            i = argv.index(flag)
            if i + 1 >= len(argv):
                sys.exit(f"  {flag} needs a value after it")
            if flag == "--replay":
                replay = argv[i + 1]
            else:
                at = float(argv[i + 1])
            del argv[i:i + 2]
    args = [a for a in argv if not a.startswith("--")]

    if "--anchor" in argv:
        # The captures the pooled fit would use, so the anchor and the thresholds
        # describe the same seats.
        paths = args or fitmod.eyecal_pool()
        _, members, _ = fitmod.pool_scores(paths)
        used = {m["capture"] for m in members}
        anchor = anchor_from([p for p in paths if os.path.basename(p) in used])
        if anchor is None:
            sys.exit("  no capture with enough blinks in its OPEN blocks to anchor on")
        where = save_anchor(anchor)
        print(f"  a blink stands {anchor['blink_uv']:.0f} uV "
              f"({anchor['blink_uv_range'][0]:.0f} to {anchor['blink_uv_range'][1]:.0f} "
              f"across {len(anchor['from'])} channel-captures), "
              f"{anchor['blink_rate_per_min']:.0f} a minute")
        print(f"  written to {where}")
        return

    cal, bias = None, None
    if replay:
        secs = float(args[0]) if args else SEAT_S
        t, chans, state, fs = fitmod.load_eyecal(replay, need_all=False)
        lo = int(at * fs)
        uv = chans[lo:lo + int(secs * fs)]
    else:
        import calibrate
        secs = float(args[0]) if args else SEAT_S
        fd = calibrate.open_board()
        cal, _ = calibrate.read_saved_cal()
        bias = bias_percent(fd)
        if not as_json:
            print(f"  watching for {secs:.0f} s. Eyes open, blink normally.")
        uv, fs = record(fd, secs)
        os.close(fd)
        if uv is None:
            sys.exit("  no data from the board - is it plugged in?")

    verdict = judge(measure(uv, fs, cal), load_anchor(), cal, bias)
    if as_json:
        print(json.dumps(verdict, indent=2, default=str))
    else:
        print("\n".join(report_lines(verdict)))
    sys.exit(0 if verdict["action"] in ("ok", "unsure") else 2)


if __name__ == "__main__":
    main()
