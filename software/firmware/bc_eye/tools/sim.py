#!/usr/bin/env python3
"""Live view of what the crown sees: blinks, eye state, and a card when you hold.

Mirrors the firmware's own rules so what you see here is what `read` would decide:
suit from the biggest band rise against your own baseline, rank from stability, Majors
when the change is strong and steady. It is a VIEW, not a second implementation of
record - config.yaml and dsp_cards.cpp remain the authority.

    .venv/bin/python3 tools/sim.py [seconds]

The thresholds it runs on are the BOARD's: it asks `tune` at the start and the numbers
further down are only what it falls back to when the board does not answer. Its first
twenty seconds double as the seat check, which picks the forehead channel and says
whether this seat is the one the calibration was fitted on. docs/seat-check.md.

Eye closure uses the DC step of Bell's phenomenon, measured at AUC 0.981 on labelled
data; blinks use a transient threshold. Neither uses alpha: the offline simulation puts
frontal alpha below this montage's detection floor.
"""
import glob, json, os, subprocess, sys, termios, fcntl, struct, time
import numpy as np
from scipy.signal import butter, lfilter, lfilter_zi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fit as fitmod    # noqa: E402  - demains() and the capture folder, shared with the fitter
import seat             # noqa: E402  - the seat check
DECK = json.load(open(os.path.join(HERE, "..", "..", "..", "crown", "cards", "deck.json")))
SUITS = DECK["suits"]
MAJORS = [m["name"] for m in DECK["majors"]]
RANKS = {r["rank"]: r["name"] for r in DECK["ranks"]}
ALLOWED_RANKS = [1, 11, 12, 13, 14]            # matches dsp_cards.cpp
BANDS = {"delta": (1, 4), "theta": (4, 8), "alpha": (8, 13), "beta": (13, 30)}

FS = 250.0
BLINK_UV = 300.0
# Blinks are detected in a 2-8 Hz band, not on raw peak-to-peak. p2p counts everything
# to 125 Hz, which is mostly noise: on the dry-electrode recording of 2026-12-03 the
# eyes-OPEN p90 was 1312 uV against eyes-CLOSED 1519 uV - closed was NOISIER than open,
# so p2p was measuring noise and not blinking at all (separability ratio 1.10). Band
# amplitude in 2-8 Hz separates them 2.79:1. The threshold is a multiple of the rolling
# median of that amplitude, so it follows the contact instead of assuming one.
# Validated causally (streaming filter state, as it runs here) on
# capture/eyecal-20261203-214236.csv: K=4.5 gives 19 blinks/min eyes-open against
# 3.0/min eyes-closed, a 16% false rate, where a real rate is 10-25/min.
# 4-12 Hz, not 2-8. The band is a property of the ELECTRODE PLACEMENT, not of
# blinking: on the proper headband 2-8 Hz separates eyes-open from eyes-closed only
# 1.53:1, while 4-12 Hz gives 2.63:1 - back to what the temporary elastic placement
# managed at 2-8. Searched over 15 candidate ranges on
# capture/eyecal-20261204-010429. Re-search after moving the forehead electrodes.
BLINK_BAND = (4.0, 12.0)
# 5.5, calibrated on CH2 (AF8), the channel the detector actually uses. 4.5 was fitted
# to CH1 in an earlier session and is too permissive here - on CH2 it gives 26 blinks a
# minute against a real rate of 10-25, which is what "the blink quality has gone down"
# was. At 5.5: 22/min eyes-open, 4.0/min eyes-closed, 18% false. CH2 also separates
# better than CH1 on this montage (2.74 against 2.11), the same ordering that made it
# the better closure channel. Re-fit per placement with blink_capture.py eyecal.
# 6.0, refitted on capture/eyecal-20261204-014923 - the cleanest capture of the lot, at
# a 36 uV floor against the ~300 uV of the one 4.5 came from. A two-dimensional search
# over bands and thresholds, ranked by false rate with the open rate held to a believable
# 12-22/min, put 4-12 Hz at K=6.0 on top: 13 blinks/min eyes-open, 1.0/min eyes-closed,
# an 8% false rate, against 25% for 4.5 on the same recording.
#
# The band did NOT move - 4-12 Hz won again. What changed is that a quieter floor lets
# the threshold be stricter. Note separability (a p95 ratio) disagreed and preferred
# 3-12 Hz; it is the wrong thing to optimise, because it says nothing about how often
# the detector fires when the eyes are shut.
# 4.0, lowered from 6.0 on the owner's report that 6.0 missed blinks. On the labelled
# capture that reads 19/min against 13/min, with the false rate going 8% -> 27%.
#
# The honest position: there is NO GROUND TRUTH for blinks in these captures. The
# eyecal blocks label eyes-open vs eyes-closed, not individual blinks, so "false rate"
# here means detections during the closed blocks, and the open-block count is only
# checked against a 10-25/min rule of thumb. A detector that misses half of a 26/min
# blinker scores perfectly by that measure. tools/gazecal.py already records the webcam
# alongside the EOG - adding eye-aspect-ratio blink detection to it would give real
# per-blink truth and end the guessing.
# 3.0. The webcam measured the owner's TRUE blink rate at 32/min - well above the
# 10-25/min textbook range every earlier fit was scored against. At K=6.0 the detector
# caught about 40% of them and scored an "8% false rate"; at 4.0, about 60%. The metric
# was the problem, not the threshold. 3.0 is the most sensitive setting that still had
# a believable false rate on the labelled capture; a proper fit against the webcam
# truth needs gazecal's raw dump and is the right next step.
BLINK_BAND_K = 3.0
BLINK_RATE_MAX = 40.0          # above this the detection is not believable; say so
# A blink lasts about 300 ms but is evaluated in 0.5 s chunks, so one that straddles a
# chunk boundary fires twice and the eye blinks twice on screen - reported, and measured
# at 32% of all detections on capture/eyecal-20261203-214236.csv. Consecutive real blinks
# are essentially never under a second apart. With this: 12 blinks/min eyes-open against
# 2.0/min closed, where the raw rate of 19/min was inflated by the duplicates.
BLINK_REFRACTORY_S = 1.0
# Gaze and page update rate, independent of the 2 Hz detector. 2 Hz read as jagged,
# 10 Hz read as jittery - at 0.1 s the median is over 25 samples and noticeably noisier
# than over 50. 5 Hz was the owner's "somewhere in between" and halves that noise.
GAZE_HZ = 5

# Eye closure: an EDGE followed by a PLATEAU that stays QUIET.
#
# A level threshold against a trailing baseline does not survive live use - the electrode
# drifts 4-17 uV/s, which over a 20 s baseline is comparable to the 228 uV eye step, and a
# live run showed the margin reading +6981 uV of pure drift. An edge is immune: a closure
# rises 500-700 uV inside a second, drift manages 17.
#
# Blinks also make fast DC excursions, so the edge alone gives false positives. What
# separates them is what happens NEXT: a blink returns, a closure stays, and a closure is
# quiet where a blink burst is not (mean p2p 156 uV closed against 1322 uV open).
#
# Validated on eyecal-20261203-180344, 5 labelled closures with normal blinking:
#   edge alone, >300 uV ................ 5/5 caught, 3 false
#   + plateau >200 uV held 2 s ......... 5/5 caught, 3 false
#   + mean p2p <150 uV over the hold ... 5/5 caught, 1 false
#   (>400 uV edge reaches 0 false but catches only 4/5 - missing a closure is worse)
EYES_RISE_UV = 300.0
EYES_PLATEAU_UV = 200.0
# 10 half-seconds (5 s) of sustained elevation, not 4. At 2 s, ordinary DC drift
# satisfies the plateau: on a good-contact run 10% of ALL chunks exceeded the 300 uV
# arming threshold and the p90 rise (639 uV) was LARGER than a real closure's 419 uV, so
# the edge cannot discriminate - only duration can. Swept against both labelled
# recordings: 2.0 s gives 9/10 caught with 1 false, 3.0 s gives 8/10 with 1, and 5.0 s
# gives 8/10 with 0. The owner was explicit that false positives matter more than misses.
# A step-vs-ramp "flatness" test was tried first and does NOT work - real closures hold
# at 379-561 uV of residual rise against drift's median of 259, so they are not flatter.
# 6 half-seconds (3 s), chosen by the owner as a middle ground after 5 s felt too slow
# to hold. Be aware the swept data says 3 s is the WORST of the three: 2.0 s gives 9/10
# caught with 1 false, 3.0 s gives 8/10 with 1, 5.0 s gives 8/10 with 0. But those
# recordings contain a single false alarm across four minutes of sitting still following
# cues, while false alarms were frequent in real use - so the sweep almost certainly
# understates the false rate and lived experience is the better evidence here.
EYES_HOLD_HALVES = 6
# Seconds of closed signal to collect before drawing the card, counted from the moment
# the detector fires. Detection itself costs about 2 s (it has to watch the level stay
# up), so 3 s here lands the card about 5 s after the eyes actually close, which is the
# hold the card is promised for. It must also stay above the 3 s pick_card needs.
# Every figure below is derived in README.md, "Eye-closure detection and the live
# simulator" - including why 3 s of closed signal makes every reading the same Major,
# and the two latch bugs EYES_NEED_OPEN_S and EYES_MAX_S exist to prevent. Do not
# shorten EYES_CARD_S or drop either guard without reading it.
EYES_CARD_S = 9.0                               # closed signal collected before drawing
EYES_MEASURE_S = 6.0                            # of which only the LAST 6 s is measured
# DELIBERATELY NOT derived from EYES_HOLD_HALVES. It used to be, and changing the hold
# would then silently move the measurement window - which the ECDF tables in pick_card
# are calibrated to and would invalidate every card. Fixed at 3.0 s.
EYES_SEED_S = 3.0                               # of which this much is in hand at fire
PROMPT_EVERY_S = 25.0                           # asking more often than this grates
EYES_NEED_OPEN_S = EYES_SEED_S + 3.0            # baseline banked before a fire counts
EYES_MAX_S = 10.0                               # hard dwell cap; card is out by ~3 s
# Upper bounds that reject a knocked electrode. A bump steps the DC level, settles, and
# goes quiet - the exact signature of a closure - so the lower bounds alone cannot tell
# them apart. The magnitudes can: real closures arm on a 508-711 uV rise with 80-1380 uV
# of p2p at the edge, while an observed false fire armed on 1839 uV with 2737 uV. See
# README.md, "Rejecting a knocked electrode", including how thin the evidence is.
# Rise is NOT the artefact discriminator any more. It was set at 1000 uV from wet-pad
# closures (508-711 uV) to reject a 1839 uV knocked-electrode artefact - but dry cloth
# electrodes give bigger steps, up to 1749 uV for a genuine closure, which is within 5%
# of that artefact. The two populations now overlap on amplitude, so this is only a
# sanity bound; the edge-noise gate below does the real work.
EYES_RISE_MAX_UV = 2500.0
# Edge noise is the discriminator that survives both electrode types: real closures peak
# at 1846 uV of p2p at the arming chunk (wet 80-1380, dry 888-1846), the artefact had
# 2737. Deliberately NOT scaled by the measured floor - doing that opened the gate to
# 7576 uV on dry contact and would have let the artefact through.
# Margins are thin (1.19x below, 1.24x above) and rest on a single observed artefact.
# Treat this as one known failure mode rejected, not as artefact rejection in general.
EYES_EDGE_P2P_MAX_UV = 2200.0
# Release on the DOWNWARD step when the eyes open (measured -260 to -397 uV), not on the
# level returning to where it started. Waiting for the return took 9 s, 33 s, 1 s, 1.5 s
# and never across the five labelled closures, because electrode drift (4-17 uV/s) holds
# the level up - so it latched and threw away the next attempt. README.md.
EYES_DROP_UV = 150.0
# Gaze full-scale: the deviation from centre that should peg the pupil at one edge.
#
# NOT half the step that `blink_capture.py gaze` prints. That figure is a difference of
# DETRENDED BLOCK MEANS (367 uV on capture/gaze7-20261203-224219, P=0.990, p=0.00010),
# whereas the pupil is driven by the INSTANTANEOUS deviation from a rolling 30 s centre,
# which is a different and larger quantity: on that same recording it runs p50 217,
# p90 546, max 604 uV. Setting this to half the step (185) pegged the pupil 55% of the
# time. Use the p90 of the rolling deviation while the eyes are at the extremes.
#
# Re-measure when the canthi electrodes move: run
# `./.venv/bin/python tools/blink_capture.py gaze`, then take p90 of |median per 0.5 s
# chunk minus the rolling 30 s median| over that capture.
# Full scale for the ACCUMULATED position, which is a different quantity from the raw
# level. p90 of |accumulated| at full gaze on capture/gaze7-20261204-004643 (proper
# headband, wires corrected, first 12 s dropped because those cycles were done wrong)
# was 343 uV. The headband gives a 548 uV left-right step with complete separation,
# against 367 uV on the temporary elastic placement.
GAZE_X_FULL_UV = 340.0
# A level change bigger than this, between consecutive gaze windows, counts as a
# saccade rather than drift. 50 uV scored best (0.90) over 30 and 80 on the labelled
# capture; the choice is not sharp between 30 and 80.
GAZE_STEP_UV = 120.0
# Accumulated position leaks back toward centre with this time constant, which bounds
# drift without needing a centre estimate.
#
# Integration turns noise into a RANDOM WALK, so the leak is the only thing stopping
# the pupil wandering off while the eyes are still. Judged on tracking (the deliberate
# left/right capture) AND on false deflection (CH7 during the eyecal capture, where the
# eyes were not gazing and the pupil should sit near centre):
#
#   leak    tracking corr / correct     wander when still: median / pegged
#    3 s          0.83 / 91%                   0.14 /  4%
#    6 s          0.89 / 94%                   0.21 /  7%
#   12 s          0.90 / 95%                   0.31 / 14%
#
# 12 s scores best on tracking and was shipped first for that reason - but it leaves the
# pupil pegged 14% of the time while looking straight ahead, which is what the owner saw.
# Tracking alone is the wrong thing to optimise: a capture of deliberate alternating
# saccades cannot show drift accumulation, because the saccades cancel it.
GAZE_LEAK_S = 4.0
# Saccade accumulation is suppressed for this long after a blink. CH7 is bipolar so a
# blink largely cancels, but not entirely, and the residual is big enough to be taken
# for a saccade and integrated - which is where the occasional large wander came from.
# Measured on CH7 during the eyecal capture (eyes not gazing): wander median 0.14 ->
# 0.11 and p90 0.60 -> 0.50, with pegging halved.
#
# CAVEAT: the BENEFIT is measured, the COST is not. The tracking capture has only CH7
# recorded, so there is no independent blink channel to detect from, and the effect of
# suppressing genuine saccades near a blink is therefore unmeasured. 2.0 s scored better
# still on wander (median 0.05) but suppresses roughly 40% of the time at a normal blink
# rate, which is too much to accept untested. 1.0 s is the cautious choice.
GAZE_BLINK_GUARD_S = 1.0
# Head tilt drives the VERTICAL eye position, standing in for an electrode under the
# eye. This is the vestibulo-ocular reflex: tilt your head down and a real eye rotates
# up to hold its line of sight, so the drawn eye counter-rotates and appears to stay
# level. Tilt is read from gravity on the IMU's Y axis, which the firmware interleaves
# into the raw stream at 2 Hz. TILT_FULL_G is how much of g on that axis counts as a
# full deflection: 0.5 g is about 30 degrees of head tilt.
TILT_FULL_G = 0.5
GAZE_Y_FULL_UV = 120.0
# ONE forehead channel drives the detector, with the other as a standby. Averaging was
# tried and is WORSE: measured on capture/eyecal-20261203-225127 (the first labelled
# capture at this montage), CH2 alone catches 5/5 closures with 0 false alarms, the
# average catches 4/5, and CH1 alone 3/5.
#
# The averaging was justified by a 0.9886 CH1/CH2 correlation, but that figure came
# from a SUPRAORBITAL placement. At this AF7/AF8 pair they correlate 0.6622, the
# closure step often disagrees between them, and twice in five closures it had the
# OPPOSITE SIGN (+1731 against -971, and -98 against +216) - so averaging partly
# cancels the signal. The noise floor bore this out too: 40 uV averaged against 42 on
# CH2 alone, a 0.96x gain where independent noise would have given 0.71x.
#
# Which channel is better is a property of the PLACEMENT, not of the board. Re-run
# `blink_capture.py eyecal` and compare after moving the forehead electrodes.
# The detector picks whichever forehead channel is currently quieter, continuously,
# rather than using a fixed primary. Which one is better is a property of the placement
# and of how the band is sitting right now - CH2 won on the elastic setup, but an
# electrode that lifts mid-session should hand over rather than take the reading down
# with it. Hysteresis stops it flapping between two equally good channels.
FRONTAL_SWITCH_RATIO = 1.4     # the other channel must be this much quieter to take over
FRONTAL_SWITCH_HOLD_S = 5.0    # and must stay better for this long
FRONTAL_NAMES = ("AF7", "AF8")
# A channel sitting past this fraction of full scale has no electrode on it, or a shorted
# one. Same 35% the firmware uses for ADS_OFFRANGE_RAW, and chosen there the hard way:
# 90% caught no floating channels (they sit at 284-533 mV) and 10% flagged every healthy
# skin electrode (a half-cell is 223 mV). Without this check a railed channel shows up as
# a huge level and a stream of phantom blinks instead of saying the lead is off.
RAILED_FRACTION = 0.35
# Median p2p above this means the electrode is on but not making a usable contact -
# typically a dried-out pad. Measured medians from runs that WORKED: 68, 85, 125 and
# 605 uV (the last one noisy but still catching 3 of 3 closures). A dried pad measured
# 14700 uV. 1000 sits well clear of every working run and far below a dry one. A blink
# is only ~300 uV, so above this there is nothing to detect and saying "poor contact"
# beats silently failing.
CONTACT_POOR_UV = 1000.0
# "Quiet" and "a blink" have to be measured against THIS session's noise floor, not a
# fixed number. The absolute values below were chosen when the floor was 85 uV p2p; on
# 2026-12-03 a worn reference clip put it at 1297 uV, which made EYES_QUIET_P2P = 150
# unsatisfiable and every chunk a blink, so the detector fired 0 times in 60 s even
# though the transients stood clear of the floor at 4-14x it (separation ratio 1.25,
# no overlap). The floor is the 25th percentile of recent p2p; the absolute values stay
# as a lower bound so a good session behaves exactly as it did before.
FLOOR_PCTL = 25
BLINK_OVER_FLOOR = 3.0
# 1.5 was half a microvolt too tight on dry electrodes: a real closure's hold measured
# mean p2p 1421 uV against a gate of exactly 1421. Performance is flat from 1.75 up to
# 4.0 on both recordings, so 2.0 sits clear of the knee without being meaningless.
QUIET_OVER_FLOOR = 2.0
FULL_SCALE_COUNTS = 8388608.0
EYES_QUIET_P2P = 150.0
# NOT USED BY THIS FILE ANY MORE - kept only to record what the FIRMWARE still does.
# config.yaml and lib/crown_dsp/src/dsp_cards.cpp select cards by the old rule (a Major
# needs a positive 1.2 dB rise and 0.45 stability), which measured 3 distinct cards from
# 5 holds and returned Page of Pentacles 3 times. This simulator now uses the percentile
# rule below. THE TWO HAVE DIVERGED: a standalone reading on the board will not agree
# with the simulator until the firmware is ported. README.md, "Why the card moved".

ESC = "\x1b["


EMG = [(30.0, 45.0), (55.0, 70.0)]     # 45-55 Hz skipped: 50 Hz mains is present here

# Card selection by percentile (ECDF) transform. Every band FALLS when the eyes close, by
# a similar amount (median -4.1 delta, -2.0 theta, -3.6 alpha, -3.0 beta dB, and the four
# correlate at 0.98-1.00), so comparing raw dB across bands measures the common fall and
# not the state - which is why the old max() rule returned Pentacles 43% of the time. Each
# statistic is instead pushed through its OWN measured distribution, which makes it
# uniform on [0,1], and the card is cut out of those uniform variables:
#   which channel led        -> the suit (and which family of Majors)
#   how steady the hold was  -> the rank (and how far along that family)
#   decisiveness x rhythm    -> whether it is a Major at all
# Wands gets MOVEMENT (EMG amplitude + baseline wobble), which is what deck.json says it
# reads; delta is used only inside the common mode. deck.json is unchanged.
#
# The tables are the 10th/30th/50th/70th/90th percentile of each statistic over 35 six-
# second windows harvested from the 5 labelled closures in capture/eyecal-20261203-180344,
# at the geometry this file actually produces: the window STARTS when the detector fires
# (see EYES_MEASURE_S) and is paired with the 10 s of open signal before the seed. Fixed
# numbers, measured offline. Nothing is fitted at run time, nothing is random, nothing
# reads the clock: the same samples always give the same card. Re-derive them if
# EYES_CARD_S, EYES_MEASURE_S or EYES_SEED_S change - they are specific to this geometry.
ECDF = {
    "pentacles": [-5.8382, -4.2616, -2.5650, -0.7456,  0.5633],   # theta tilt, dB
    "cups":      [-3.1601, -0.3702,  0.3890,  1.8490,  2.7756],   # alpha tilt, dB
    "swords":    [-2.5428, -0.7271,  1.1704,  3.3472,  5.0863],   # beta  tilt, dB
    "wands":     [-3.1293, -1.0969,  0.8889,  4.3265, 14.3023],   # movement tilt, dB
    "axis":      [-1.2452, -0.6658, -0.0980,  0.5653,  1.4322],   # slow end vs mid end
    "bslow":     [-0.2992, -0.1349, -0.0580,  0.0151,  0.4408],   # pentacles vs wands
    "bmid":      [-0.2262, -0.1288, -0.0078,  0.0863,  0.2676],   # cups vs swords
    "dec":       [ 0.2665,  0.4091,  0.5226,  0.6192,  0.6777],   # decisiveness
    "peak":      [ 0.2638,  0.3485,  0.4668,  0.6079,  0.9094],   # spectral peakedness
    "stability": [ 0.2837,  0.4408,  0.6020,  0.6989,  0.8557],   # steadiness of the hold
}
# A Major needs a corner of the (decisiveness, rhythm) square: the suit was not a
# coin-flip AND the hold had a rhythm to it. Measured leave-one-closure-out, this corner
# takes 18-23% of readings. It replaces MAJOR_MIN_DB = 1.2 dB, a positive rise real
# closures almost never reach (7% of windows).
MAJOR_MIN_DEC, MAJOR_MIN_PEAK = 0.35, 0.60
# Thematic Major families, one per suit; all 22 used exactly once, ordered least to most
# settled, so steadiness picks within the family. Indices are deck.json majors[].index
# (the reading numbering) - do NOT renumber the deck.
MAJOR_FAMILY = {
    "pentacles": [9, 12, 3, 5, 13],          # Hermit, Hanged Man, Empress, Hierophant, Death
    "cups":      [2, 18, 17, 14, 6],         # High Priestess, Moon, Star, Temperance, Lovers
    "swords":    [16, 1, 11, 7, 4, 20],      # Tower, Magician, Justice, Chariot, Emperor, Judgement
    "wands":     [0, 10, 8, 15, 19, 21],     # Fool, Wheel, Strength, Devil, Sun, World
}
SUIT_TITLE = {s["name"]: s["title"] for s in SUITS}
SUIT_SHORT = {s["name"]: s["short"] for s in SUITS}


def band_amp(seg, pairs):
    """RMS amplitude inside the given frequency pairs, linearly detrended."""
    n = seg.size
    i = np.arange(n)
    x = seg - np.polyval(np.polyfit(i, seg, 1), i)
    f = np.fft.rfftfreq(n, 1 / FS)
    X = np.fft.rfft(x * np.hanning(n))
    keep = np.zeros(f.shape, bool)
    for lo, hi in pairs:
        keep |= (f >= lo) & (f <= hi)
    return float(np.fft.irfft(np.where(keep, X, 0), n=n).std() * np.sqrt(8 / 3))


def wander(seg):
    """Baseline wobble: spread of the half-second medians once the drift is removed."""
    n = seg.size
    i = np.arange(n)
    x = seg - np.polyval(np.polyfit(i, seg, 1), i)
    h = int(FS / 2)
    w = float(np.std([np.median(x[j:j + h]) for j in range(0, n - h + 1, h)]))
    return w or 1e-9


def peakedness(seg):
    """How concentrated the 1-30 Hz spectrum is: busiest 2 Hz slab over the whole band."""
    n = seg.size
    i = np.arange(n)
    x = seg - np.polyval(np.polyfit(i, seg, 1), i)
    f = np.fft.rfftfreq(n, 1 / FS)
    P = np.abs(np.fft.rfft(x * np.hanning(n))) ** 2
    tot = P[(f >= 1.0) & (f <= 30.0)].sum() or 1e-9
    best, lo = 0.0, 1.0
    while lo + 2.0 <= 30.0:
        best = max(best, P[(f >= lo) & (f < lo + 2.0)].sum())
        lo += 0.5
    return float(best / tot)


def pct(x, key):
    """Percentile transform: value -> roughly uniform [0,1] through its measured ECDF."""
    tb = ECDF[key]
    ys = (0.1, 0.3, 0.5, 0.7, 0.9)
    span = abs(tb[-1] - tb[0]) + 1e-9
    if x <= tb[0]:
        return max(0.0, 0.1 - 0.1 * (tb[0] - x) / span)
    if x >= tb[-1]:
        return min(1.0, 0.9 + 0.1 * (x - tb[-1]) / span)
    for i in range(4):
        if tb[i] <= x <= tb[i + 1]:
            return ys[i] + 0.2 * (x - tb[i]) / ((tb[i + 1] - tb[i]) or 1e-9)
    return 0.5


def pick_card(open_buf, closed_buf):
    """Deterministic card from one measurement. Wants >= 6 s of closed signal.

    Suit from which channel held up against this wearer's own measured middle, rank from
    steadiness, Major on a decisive-and-rhythmic reading. README.md, "Why the card moved".
    """
    # 1. four band changes plus EMG against the open baseline, in dB
    db = {}
    for name, (lo, hi) in BANDS.items():
        o = band_amp(open_buf, [(lo, hi)]) or 1e-9
        c = band_amp(closed_buf, [(lo, hi)]) or 1e-9
        db[name] = 20.0 * np.log10(c / o)
    o = band_amp(open_buf, EMG) or 1e-9
    c = band_amp(closed_buf, EMG) or 1e-9
    db["emg"] = 20.0 * np.log10(c / o)
    mv = 20.0 * np.log10(wander(closed_buf) / wander(open_buf))

    # 2. take out the common fall; what is left is the TILT - which part held up
    common = float(np.mean([db[k] for k in ("delta", "theta", "alpha", "beta", "emg")]))
    tilt = {
        "pentacles": db["theta"] - common,                           # grounded, inward
        "cups":      db["alpha"] - common,                           # calm, settled
        "swords":    db["beta"] - common,                            # busy, active
        "wands":     0.5 * ((db["emg"] - common) + (mv - common)),   # restless movement
    }
    u = {k: pct(v, k) for k, v in tilt.items()}

    # 3. the suit: two percentile cuts at the measured median. First, did the shift go to
    #    the slow/bodily end (theta, movement) or the mid/cortical end (alpha, beta); then
    #    which of that pair led. Two median cuts give the four suits an even share.
    pa = pct(u["pentacles"] + u["wands"] - u["cups"] - u["swords"], "axis")
    if pa >= 0.5:
        pb = pct(u["pentacles"] - u["wands"], "bslow")
        chan = "pentacles" if pb >= 0.5 else "wands"
    else:
        pb = pct(u["cups"] - u["swords"], "bmid")
        chan = "cups" if pb >= 0.5 else "swords"

    dec = pct(abs(pa - 0.5) + abs(pb - 0.5), "dec")      # how far from both fences
    pk = pct(peakedness(closed_buf), "peak")             # was there a rhythm in the hold
    n = int(FS)
    per = np.array([band_amp(closed_buf[i:i + n], [(1.0, 30.0)])
                    for i in range(0, closed_buf.size - n + 1, n)])
    v = pct(float(np.exp(-abs(per.std() / (per.mean() or 1e-9)))), "stability")

    lead = {"pentacles": "theta", "cups": "alpha",
            "swords": "beta", "wands": "movement"}[chan]
    if dec >= MAJOR_MIN_DEC and pk >= MAJOR_MIN_PEAK:
        fam = MAJOR_FAMILY[chan]
        idx = fam[min(len(fam) - 1, int(v * len(fam)))]
        return MAJORS[idx], (f"{lead} led clearly and the hold had a rhythm to it "
                             f"(decisiveness {dec:.2f}, rhythm {pk:.2f}, steadiness {v:.2f})")
    rank = ALLOWED_RANKS[min(4, int(v * 5))]
    return (f"{RANKS[rank]} of {SUIT_TITLE[chan]}",
            f"{lead} led, {SUIT_SHORT[chan]}; steadiness {v:.2f} "
            f"(decisiveness {dec:.2f}, rhythm {pk:.2f})")


CAL_FIELDS = ("blink_band_lo_hz", "blink_band_hi_hz", "blink_k", "blink_refractory_s",
              "eyes_rise_uv", "eyes_rise_max_uv", "eyes_plateau_uv", "eyes_hold_s",
              "eyes_quiet_uv", "gaze_step_uv", "gaze_leak_s", "gaze_full_uv",
              "frontal_primary")


def read_board_cal(fd):
    """Ask the board for its calibration. Returns (values, where it came from) or (None, why).

    Until 2026-12-14 nothing read this: the calibration went into the board's flash and
    this file carried on with the numbers typed above. docs/seat-check.md.
    """
    os.write(fd, b"tune\n")
    text, t0 = "", time.time()
    while time.time() - t0 < 1.5:
        try:
            c = os.read(fd, 8192)
        except OSError:
            c = b""
        if c:
            text += c.decode("utf-8", "replace")
        else:
            time.sleep(0.01)
    vals = {}
    for row in text.splitlines():
        parts = row.strip().split()
        if len(parts) == 2 and parts[0] in CAL_FIELDS:
            try:
                vals[parts[0]] = float(parts[1])
            except ValueError:
                pass
    missing = [k for k in CAL_FIELDS if k not in vals]
    if missing:
        return None, f"the board did not give {', '.join(missing)}"
    return vals, ("the set saved on the board" if "from flash" in text
                  else "the board's compiled defaults - nothing is saved on it")


def apply_cal(v):
    """Put the board's calibration in place of the starting values above."""
    g = globals()
    g["BLINK_BAND"] = (v["blink_band_lo_hz"], v["blink_band_hi_hz"])
    g["BLINK_BAND_K"] = v["blink_k"]
    g["BLINK_REFRACTORY_S"] = v["blink_refractory_s"]
    g["EYES_RISE_UV"] = v["eyes_rise_uv"]
    g["EYES_RISE_MAX_UV"] = v["eyes_rise_max_uv"]
    g["EYES_PLATEAU_UV"] = v["eyes_plateau_uv"]
    g["EYES_HOLD_HALVES"] = max(1, int(round(v["eyes_hold_s"] / 0.5)))
    g["EYES_QUIET_P2P"] = v["eyes_quiet_uv"]
    g["GAZE_STEP_UV"] = v["gaze_step_uv"]
    g["GAZE_LEAK_S"] = v["gaze_leak_s"]
    g["GAZE_X_FULL_UV"] = v["gaze_full_uv"]


def say(words):
    try:
        subprocess.Popen(["say", "-r", "200", words],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


railed_now = [False]
floor_now = [0.0]
seat_now = ["watching the first 20 s"]


def draw(state, rel, blinks, since, level, card, why, held, elapsed, best=0.0,
         ready=True):
    bar = "#" * min(40, int(level / 25)) + "." * max(0, 40 - int(level / 25))
    eye = "CLOSED" if state else "open  "
    hold = f"{held:.1f}s" if state else (f"{held:.1f}s" if held else "-")
    out = [
        f"{ESC}H{ESC}J",
        "  BC-EYE live                                     " + f"{elapsed:6.1f} s",
        "  " + "-" * 56,
        f"   eyes    {eye}        {rel:+7.0f} uV step          arming {hold}",
        f"   blinks  {blinks:<4d}           last {since:5.1f} s ago",
        f"   level   {bar}  {level:5.0f} uV",
        f"   floor   {floor_now[0]:5.0f} uV   thresholds scale with this - watch it climb",
        f"   seat    {seat_now[0]}",
        f"   step     arm on {EYES_RISE_UV:.0f}-{EYES_RISE_MAX_UV:.0f} uV, "
        f"biggest so far {best:+.0f} uV{'  (too big - knocked?)' if best >= EYES_RISE_MAX_UV else ''}",
        "",
    ]
    if not ready:
        out += ["   banking the baseline it compares against - wait a moment", "", "", ""]
    elif railed_now[0]:
        out += ["   CH1 IS RAILED - no electrode, or a shorted one. Check the lead.",
                "", "", ""]
    elif card:
        out += ["  " + "=" * 56,
                f"   CARD    {card}",
                f"   why     {why}",
                "  " + "=" * 56]
    else:
        out += ["   close your eyes and hold - a card comes about 8 s later", "", "", ""]
    sys.stdout.write("\n".join(out) + "\n")
    sys.stdout.flush()


CH_NAMES = ["AF7 (forehead)", "AF8", "TP9", "TP10", "LOR_L", "LOR_R",
            "GAZE (CH7 bipolar)", "CH8"]


def preflight(fd, seconds=4):
    """Read every channel for a few seconds and say what is actually plugged in.

    Worth the four seconds: the detector depends entirely on CH1, and a railed or dried
    electrode produces a confident-looking stream of phantom blinks rather than an
    error. Checking first beats asking someone to sit and close their eyes at a channel
    that cannot measure anything.
    """
    # Bias first. It is the single most informative test and the one this project has
    # already been caught by: a bias failure takes every channel down together and reads
    # as a whole-system fault, so a per-channel table alone sends you re-seating the
    # wrong electrode. The firmware already bands the verdict, so reuse its words rather
    # than inventing a second threshold that can disagree with it.
    os.write(fd, b"bias\n")
    bias_line, t0 = "", time.time()
    while time.time() - t0 < 3.0:
        try:
            c = os.read(fd, 8192)
        except OSError:
            c = b""
        if c:
            for ln in c.decode("utf-8", "replace").splitlines():
                if "BIASOUT" in ln:
                    bias_line = ln.strip()
        else:
            time.sleep(0.01)

    os.write(fd, f"raw {int(seconds)} 0\n".encode())
    buf, scales, rows = b"", None, []
    deadline = time.time() + seconds + 6
    while time.time() < deadline:
        try:
            c = os.read(fd, 8192)
        except OSError:
            c = b""
        if not c:
            time.sleep(0.002)
            continue
        buf += c
        done = False
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            t = line.decode("utf-8", "replace").strip()
            if t.startswith("raw scale"):
                scales = [float(x) for x in t.split()[2:]]
            elif t.startswith("raw end"):
                done = True
            elif "," in t and not t.startswith("raw"):
                f = t.split(",")
                if len(f) >= 9:
                    try:
                        rows.append([int(x) for x in f[1:9]])
                    except ValueError:
                        pass
        if done:
            break
    if not rows or scales is None:
        return None, ["no data from the board"]
    head = []
    if bias_line:
        head.append("    " + bias_line.split("bias:", 1)[-1].strip())

    a = np.array(rows, dtype=float) * np.array(scales)
    out, verdicts = [], {}
    for c in range(a.shape[1]):
        x = a[:, c]
        off = float(np.median(x))
        # Mains out first, as the detector does, so hum alone does not fail a contact the
        # detector would work through. The seat check reports the hum itself.
        xc, _ = fitmod.demains(x, FS)
        det = xc - np.polyval(np.polyfit(np.arange(x.size), xc, 1), np.arange(x.size))
        pp = float(np.ptp(det))
        full = FULL_SCALE_COUNTS * scales[c]
        if abs(off) > RAILED_FRACTION * full:
            v = "RAILED - no electrode, or shorted"
        elif pp > CONTACT_POOR_UV * 10:
            v = "no contact"
        elif pp > CONTACT_POOR_UV:
            v = "poor - dry pad?"
        else:
            v = "ok"
        verdicts[c] = v
        verdicts[("off", c)] = off
        verdicts[("p2p", c)] = pp
        out.append(f"    CH{c+1} {CH_NAMES[c]:<20} offset {off/1000:+9.1f} mV   "
                   f"p2p {pp:9.0f} uV   {v}")
    # Every verdict the firmware can give that is not IN CONTROL. Matching only POOR
    # and RAIL missed "working hard - a lifted electrode or a lot of pickup", which is
    # the 40-80% band - and a run at 63% was reported as "all good" while the bias loop
    # was barely controlling the common mode. Match the good case, not the bad ones.
    bias_bad = bool(bias_line) and "IN CONTROL" not in bias_line.upper()
    try:
        verdicts["bias_pct"] = int(bias_line.split("%")[0].strip().split()[-1])
    except (ValueError, IndexError):
        verdicts["bias_pct"] = -1
    verdicts["bias"] = "poor" if bias_bad else "ok"
    return verdicts, head + out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    # The firmware clamps `raw` at 120 s (cmd_raw in src/console.cpp). Asking for more
    # silently gets 120 and the page then sits on a frozen last frame looking broken,
    # which is exactly how it was reported. Clamp here and say so.
    RAW_MAX_S = 120
    secs = int(args[0]) if args else RAW_MAX_S
    if secs > RAW_MAX_S:
        print(f"  {secs} s requested; the firmware caps raw at {RAW_MAX_S} s - using that",
              file=sys.stderr)
        secs = RAW_MAX_S
    # --json prints one JSON object per half-second for tools/eye.py instead of drawing
    # the terminal display. --gaze says the gaze electrodes are actually attached; it is
    # a flag and not an auto-detect because a floating bipolar pair drifts in the
    # biosignal range and cannot be told from a working one by amplitude (README,
    # "What CH7 looks like connected vs floating").
    as_json = "--json" in flags
    # --gaze is HORIZONTAL only (CH7, the bipolar canthi pair). Vertical needs its own
    # flag because it needs its own electrode: the validated vertical reading came from
    # a SUPRAORBITAL channel above the eyebrow, not from the frontal AF7/AF8 pair, and
    # reporting a y axis off electrodes that cannot see it is inventing a measurement.
    gaze_on = "--gaze" in flags
    vgaze_on = "--vgaze" in flags
    # The periodic "close your eyes and hold" is OFF by default - once you know how the
    # thing works it is just nagging. --prompt brings it back. "eyes closed" and the
    # card itself are still spoken: those are feedback, not instructions.
    prompt_on = "--prompt" in flags
    # Head tilt is opt-in. It only means anything when the board is actually worn, and
    # driving the eye from a board sitting on the desk is worse than not driving it.
    tilt_on = "--tilt" in flags
    # BCEYE_PORT is for tools/fake_board.py, which replays a capture as the board.
    port = ([os.environ["BCEYE_PORT"]] if os.environ.get("BCEYE_PORT")
            else sorted(glob.glob("/dev/cu.usbmodem*")))
    if not port:
        sys.exit("no board on USB")
    fd = os.open(port[0], os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    a = termios.tcgetattr(fd); a[0] = a[1] = a[3] = 0
    a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    a[4] = a[5] = termios.B115200
    a[6] = list(a[6]); a[6][termios.VMIN] = 0; a[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, a)
    try:
        fcntl.ioctl(fd, 0x8004746D, struct.pack("I", 0x002 | 0x004))
    except OSError:
        pass                     # a pseudo-terminal has no modem lines to raise
    time.sleep(0.4)
    while True:
        try:
            if not os.read(fd, 4096):
                break
        except OSError:
            break

    err = sys.stderr if as_json else sys.stdout

    def bail(msg):
        # In --json mode the terminal is not where anyone is looking - the eye page is.
        # Emit the reason on the stream so the page can show it, instead of leaving it
        # on "waiting for the board" for ever with the explanation buried in stderr.
        if as_json:
            sys.stdout.write(json.dumps({
                "t": 0, "blink": False, "blinks": 0, "closed": False, "closing": 0.0,
                "gaze": {"x": 0.0, "y": 0.0, "x_live": False, "y_live": False},
                "level_uv": 0.0, "ready": False, "railed": True, "card": None,
                "fatal": True, "status": msg}) + "\n")
            sys.stdout.flush()
        print("  " + msg, file=err, flush=True)
        sys.exit(1)


    # --check just loops the preflight, so electrodes can be re-seated with live
    # feedback instead of a round trip per adjustment.
    if "--check" in flags:
        # Logged, because the screen is cleared every refresh: without this the whole
        # point of a live meter is lost the moment you look away, and a wiggle test
        # leaves no evidence behind. Learned the hard way on 2026-12-03.
        os.makedirs(fitmod.CAPTURE, exist_ok=True)
        clog = os.path.join(fitmod.CAPTURE, time.strftime("check-%Y%m%d-%H%M%S.csv"))
        cf = open(clog, "w", buffering=1)
        cf.write("t,bias_pct,bias_ok," +
                 ",".join(f"ch{c+1}_offset_mv,ch{c+1}_p2p_uv" for c in range(8)) + "\n")
        t0 = time.time()
        print(f"  live contact check - logging to {clog}")
        print("  press pads, wiggle leads, watch. ctrl-c to stop.\n")
        while True:
            v, rep = preflight(fd, 2)
            os.system("clear")
            print(f"  live contact check - logging to {clog}")
            print("  press pads, wiggle leads, watch. ctrl-c to stop.\n")
            for line in (rep or ["  no data from the board"]):
                print(line)
            if v:
                good = [f"CH{c+1}" for c in range(8) if v.get(c) == "ok"]
                print(f"\n  usable: {', '.join(good) if good else 'none'}"
                      f"    bias: {v.get('bias')}")
                row = [f"{time.time()-t0:.1f}", f"{v.get('bias_pct', -1)}",
                       "1" if v.get("bias") == "ok" else "0"]
                for c in range(8):
                    o, pp = v.get(("off", c), 0.0), v.get(("p2p", c), 0.0)
                    row += [f"{o/1000:.1f}", f"{pp:.0f}"]
                cf.write(",".join(row) + "\n")
            sys.stdout.flush()

    cal, cal_src = read_board_cal(fd)
    if cal:
        apply_cal(cal)
    else:
        cal_src = f"its own built-in numbers ({cal_src})"
    print(f"  thresholds: {cal_src}", file=err, flush=True)
    print("  checking what is plugged in...", file=err, flush=True)
    # Up to three attempts: contact fluctuates second to second, and a single bad 4 s
    # sample at launch used to abort the whole run. Observed 2026-12-03 - a run refused
    # to start and the identical check passed moments later with CH1 "ok" at 359 uV.
    report = []
    for attempt in range(3):
        verdicts, report = preflight(fd)
        if verdicts is None:
            continue
        # Either forehead channel will do: the seat check picks which one leads.
        fore_ok = [c for c in (0, 1) if verdicts.get(c) == "ok"]
        need_now = ([] if fore_ok else [0]) + ([6] if gaze_on else []) + ([1] if vgaze_on else [])
        if all(verdicts.get(c) == "ok" for c in need_now):
            break
        if attempt < 2:
            print(f"  contact not settled, retrying ({attempt + 2} of 3)...",
                  file=err, flush=True)
    for line in report:
        print(line, file=err)
    if verdicts is None:
        bail("no data from the board - is it plugged in?")
    fore_ok = [c for c in (0, 1) if verdicts.get(c) == "ok"]
    need = {} if fore_ok else {
        0: "neither forehead channel is usable, and the detector reads one of them"}
    if gaze_on:
        need[6] = "--gaze was asked for, and horizontal gaze is CH7"
    bad = {c: verdicts[c] for c in need if verdicts.get(c) != "ok"}
    # Past 40% of swing the loop is not holding the common mode, and a bipolar channel
    # like CH7 depends entirely on common-mode rejection - so gaze silently stops
    # working while every per-channel contact check still reads "ok". Observed at 63%.
    if gaze_on and verdicts.get("bias_pct", -1) > 40 and "--force" not in flags:
        print(f"\n  BIAS IS AT {verdicts['bias_pct']}% OF SWING. The loop is not holding the"
              "\n  common mode, and CH7 is a bipolar pair that needs it - gaze will read"
              "\n  nothing even though every channel says 'ok'. Fix the bias electrode.",
              file=err)
        bail(f"bias at {verdicts['bias_pct']}% - gaze cannot work")
    if verdicts.get("bias") == "poor":
        print("\n  The BIAS electrode has poor contact. That pulls every channel down at"
              "\n  once and looks like a whole-system fault - fix this one first, before"
              "\n  re-seating anything else.", file=err)
    if bad and "--force" not in flags:
        print(file=err)
        for c, v in bad.items():
            print(f"  CH{c+1} {CH_NAMES[c]} is {v} - {need[c]}", file=err)
        print("\n  Fix the electrode and run again, or pass --force to go ahead anyway.",
              file=err)
        bail("; ".join(f"CH{c+1} {v}" for c, v in bad.items()) + " - see the terminal")
    out = [CH_NAMES[c].split()[0] for c in (0, 1) if c not in fore_ok]
    if not bad and out and fore_ok:
        print(f"  {out[0]} is not usable right now - carrying on with "
              f"{CH_NAMES[fore_ok[0]].split()[0]}\n", file=err)
    else:
        print("  all good\n" if not bad else "  --force given, carrying on anyway\n", file=err)

    log = os.path.join(fitmod.CAPTURE, time.strftime("sim-%Y%m%d-%H%M%S.csv"))
    os.makedirs(fitmod.CAPTURE, exist_ok=True)
    logf = open(log, "w", buffering=1)
    # Blink and gaze go in the log too. Diagnosing "the blinks need work" from a log
    # that records only closures is guesswork, and that has cost a rerun twice tonight.
    logf.write("t,uv,med,p2p,rise,state,armed,band_amp,blink_th,blink,gx\n")
    print(f"  logging to {log}", file=(sys.stderr if as_json else sys.stdout))

    os.write(fd, f"raw {secs} 0\n".encode())
    buf, scale, vals = b"", 0.134110, []
    scales = None
    gvals, vvals = [], []        # CH7 (horizontal), mean(CH1,CH2) (vertical)
    vals2 = []                   # the second forehead channel, CH2
    imu = []                     # latest ax, ay, az in g, from the stream
    secmed, openbuf, closedbuf = [], [], []
    closed, run, blinks, last_blink, card, why = False, 0, 0, -99.0, None, ""
    drawn = False
    last_prompt, closed_at, best_rise = -99.0, 0.0, 0.0
    vbase, gcent, tcent, gy_hold, blinked = [], [], [], 0.0, False
    # Start on the calibrated primary if it is usable, else on the one that is. The
    # seat check below confirms or changes it once it has twenty seconds to go on.
    start_ch = int(round(cal["frontal_primary"])) if cal else 1
    if fore_ok and start_ch not in fore_ok:
        start_ch = fore_ok[0]
    fh1, fh2, active, better_since = [], [], [start_ch], [0.0]
    tail1 = tail2 = None
    seat_cal = {"blink_band_lo_hz": BLINK_BAND[0], "blink_band_hi_hz": BLINK_BAND[1],
                "blink_k": BLINK_BAND_K, "blink_refractory_s": BLINK_REFRACTORY_S,
                "frontal_primary": float(start_ch)}
    seat_anchor, seat_rows, seat_due = seat.load_anchor(), [], seat.SEAT_S
    seat_verdict = None
    gseen = []
    gpos, glast = 0.0, None
    GAZE_LEAK = float(np.exp(-1.0 / (GAZE_LEAK_S * GAZE_HZ)))
    pending_blink = [False]
    gx = gy = 0.0
    p2p = floor = contact = rate = held = 0.0
    nf = 1
    railed = poor = ready = False
    blinks_live = True
    bb, ba = butter(2, [BLINK_BAND[0] / (FS / 2), BLINK_BAND[1] / (FS / 2)], btype="band")
    bzi = None
    bamp, blink_times = [], []
    p2phist, armed, pre = [], [], 0.0
    t0 = time.time()
    end = time.time() + secs + 8
    while time.time() < end:
        try:
            chunk = os.read(fd, 8192)
        except OSError:
            chunk = b""
        if chunk:
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                text = line.decode("utf-8", "replace").strip()
                if text.startswith("raw begin"):
                    t0 = time.time()
                    for part in text.split()[2:]:
                        if part.startswith("uv_per_count="):
                            scale = float(part.split("=", 1)[1])
                elif text.startswith("raw end"):
                    end = 0
                elif text.startswith("imu "):
                    try:
                        imu[:] = [float(x) for x in text.split()[1:4]]
                    except ValueError:
                        pass
                elif text.startswith("raw scale"):
                    # Tolerant of a glued-on neighbour: a line that lost its newline
                    # must not take the whole run down. Parse what parses, keep the
                    # rest, and fall back to the single scale if too few survive.
                    got = []
                    for tok in text.split()[2:]:
                        try:
                            got.append(float(tok))
                        except ValueError:
                            break
                    scales = got if len(got) >= 8 else None
                elif "," in text and not text.startswith("raw"):
                    try:
                        f = text.split(",")
                        sc = scales or [scale] * 8
                        ch1 = int(f[1]) * sc[0]
                        ch2 = int(f[2]) * sc[1] if len(f) > 2 else ch1
                        if seat_due is not None and len(f) >= 9:
                            seat_rows.append([int(f[1 + c]) * sc[c] for c in range(8)])
                        # Both forehead channels are kept; the chunk loop decides which
                        # one the detector reads. See FRONTAL_SWITCH_RATIO.
                        vals.append(ch1)
                        vals2.append(ch2)
                        # CH7 is the true bipolar pair: +540 uV looking right, -507 left.
                        # Vertical is CH1 and CH2 referentially, which correlate at
                        # 0.9886, so their mean is the better estimator. README, "GAZE
                        # DETECTED" and "Vertical gaze: DEMONSTRATED after all".
                        gvals.append(int(f[7]) * sc[6] if len(f) > 7 else 0.0)
                        vvals.append((ch1 + int(f[2]) * sc[1]) / 2.0 if len(f) > 2 else ch1)
                    except (ValueError, IndexError):
                        pass
            if end == 0:
                break
        else:
            time.sleep(0.002)

        # Gaze runs at GAZE_HZ, not at the detector's 0.5 s. The detector needs long
        # chunks for its medians; gaze does not. Emitting both from the same loop meant
        # the pupil only moved twice a second, which reads as jagged however smoothly
        # the page interpolates between updates. Reported as exactly that.
        m = int(FS / GAZE_HZ)
        while len(gvals) >= m and len(vvals) >= m:
            gseg = np.array(gvals[:m]); del gvals[:m]
            vseg = np.array(vvals[:m]); del vvals[:m]
            now = time.time() - t0
            # Gaze position by SACCADE INTEGRATION, not by level against a centre.
            #
            # The eye moves in steps, so the informative quantity is the step, not the
            # absolute level - and steps are immune to the baseline drift that made
            # every level-based attempt fight itself. Each change larger than
            # GAZE_STEP_UV is taken as a saccade and added to a running position, which
            # leaks back toward centre with a GAZE_LEAK_S time constant so drift stays
            # bounded without needing a centre estimate at all.
            #
            # Scored against the known left/right blocks of
            # capture/gaze7-20261203-224219 (4 s blocks, first 1.4 s discarded):
            #     absolute, 60 s centre   corr 0.51,  64% correct side
            #     absolute, 15 s centre   corr 0.81,  90%
            #     saccade integration     corr 0.90,  95%
            # The 60 s centre was what shipped just before this and is the worst of the
            # three - lengthening the window to stop a held gaze decaying also destroyed
            # the tracking. Levels were the wrong representation, not the wrong window.
            gnow = float(np.median(gseg))
            if glast is None:
                glast = gnow
            step = gnow - glast
            glast = gnow
            if abs(step) > GAZE_STEP_UV and (now - last_blink) > GAZE_BLINK_GUARD_S:
                gpos += step
            gpos *= GAZE_LEAK
            # Full scale learns from what this session actually produces, so the
            # fitted constant is only a starting point and a floor. The p90 of
            # |accumulated position| is the same statistic the constant was fitted to,
            # so a session that looks around normally converges on its own calibration
            # - and one where the electrodes have moved does not keep using a number
            # measured at the old placement.
            gseen.append(abs(gpos))
            del gseen[:-int(120 * GAZE_HZ)]
            full = GAZE_X_FULL_UV
            if len(gseen) >= 30 * GAZE_HZ:
                full = max(GAZE_X_FULL_UV * 0.5, float(np.percentile(gseen, 90)))
            gx = gpos / full if gaze_on else 0.0

            vbase.append(float(np.median(vseg)))
            del vbase[:-int(30 * GAZE_HZ)]
            if tilt_on and imu and not vgaze_on:
                tnow = imu[1]
                tcent.append(tnow)
                del tcent[:-int(GAZE_CENTRE_S * GAZE_HZ)]
                tcentre = float(np.median(tcent))
                gy = max(-1.0, min(1.0, -(tnow - tcentre) / TILT_FULL_G))
                gy_hold = gy
            elif vgaze_on and (not closed) and len(vbase) >= 10:
                gy = (vbase[-1] - float(np.median(vbase))) / GAZE_Y_FULL_UV
                gy_hold = gy
            else:
                gy = gy_hold
            clamp = lambda v: max(-1.0, min(1.0, v))

            if as_json:
                sys.stdout.write(json.dumps({
                    "t": round(now, 2),
                    "blink": pending_blink[0],
                    "blinks_live": blinks_live,
                    "blink_rate": round(rate, 1),
                    "floor_uv": round(floor, 0),
                    "imu": [round(v, 3) for v in imu] if imu else None,
                    "frontal": nf,
                    "seat": seat_now[0],
                    "seat_action": seat_verdict["action"] if seat_verdict else None,
                    "gaze_full_uv": round(full, 0),
                    "blinks": blinks,
                    "closed": closed,
                    "closing": round(min(1.0, held / (EYES_HOLD_HALVES * 0.5)), 2),
                    "gaze": {"x": round(clamp(gx), 3), "y": round(clamp(gy), 3),
                             "x_live": gaze_on,
                             "y_live": vgaze_on or (tilt_on and bool(imu)),
                             "y_src": ("tilt" if (tilt_on and imu and not vgaze_on)
                                       else "eog")},
                    "level_uv": round(p2p, 1),
                    "ready": ready,
                    "railed": railed,
                    "poor": poor,
                    "contact_uv": round(contact, 0),
                    "status": ("CH1 railed - check the forehead electrode" if railed
                               else f"blink rate {rate:.0f}/min - not believable" if not blinks_live
                               else f"poor contact {contact:.0f} uV - dry pad?" if poor
                               else "banking the baseline" if not ready else
                               "eyes closed - hold" if closed
                               # The eye page is where anyone is looking in this mode,
                               # so a seat verdict that asks for something goes here.
                               else "seat: " + seat_now[0] if (
                                   seat_verdict
                                   and seat_verdict["action"] in ("fix", "new-seat"))
                               else "watching"),
                    "card": ({"name": card, "why": why} if card else None),
                }) + "\n")
                sys.stdout.flush()
                pending_blink[0] = False

        n = int(FS * 0.5)
        while len(vals) >= n:
            seg1 = np.array(vals[:n]); del vals[:n]
            seg2 = np.array(vals2[:n]) if len(vals2) >= n else seg1
            del vals2[:n]
            # Mains out before anything is judged: the medians, the peak-to-peak, the
            # floor and the blink band all read c1/c2. The card still reads the samples
            # as they came, because its tables were measured on them and the filter
            # would eat the 30-70 Hz it takes Wands from. docs/seat-check.md.
            c1, tail1 = fitmod.demains(seg1, FS, tail1)
            c2, tail2 = fitmod.demains(seg2, FS, tail2)

            # Choose the quieter forehead channel, with hysteresis. A railed channel is
            # excluded outright; otherwise the incumbent keeps the job unless the other
            # is FRONTAL_SWITCH_RATIO times quieter for FRONTAL_SWITCH_HOLD_S.
            def _p2p(x):
                return float(np.ptp(x - np.polyval(np.polyfit(np.arange(x.size), x, 1),
                                                   np.arange(x.size))))
            rail_uv = RAILED_FRACTION * FULL_SCALE_COUNTS * (scales[0] if scales else scale)
            f1, f2 = _p2p(c1), _p2p(c2)
            ok1 = abs(float(np.median(c1))) < rail_uv
            ok2 = abs(float(np.median(c2))) < rail_uv
            fh1.append(f1 if ok1 else 1e9); fh2.append(f2 if ok2 else 1e9)
            del fh1[:-40]; del fh2[:-40]
            m1, m2 = float(np.median(fh1)), float(np.median(fh2))
            other = 1 - active[0]
            mine, theirs = (m1, m2) if active[0] == 0 else (m2, m1)
            if theirs * FRONTAL_SWITCH_RATIO < mine:
                better_since[0] += 0.5
                if better_since[0] >= FRONTAL_SWITCH_HOLD_S:
                    active[0] = other
                    better_since[0] = 0.0
            else:
                better_since[0] = 0.0
            seg = seg1 if active[0] == 0 else seg2
            cseg = c1 if active[0] == 0 else c2
            nf = active[0] + 1
            det = cseg - np.polyval(np.polyfit(np.arange(n), cseg, 1), np.arange(n))
            p2p = float(det.max() - det.min())
            med = float(np.median(cseg))
            now = time.time() - t0

            # The seat check, on the stream that is already running: no extra wait.
            # Too few blinks to size yet means look again in ten seconds, up to a minute.
            if seat_due is not None and now >= seat_due and len(seat_rows) >= FS * 8:
                seat_verdict = seat.judge(seat.measure(np.array(seat_rows), FS, seat_cal),
                                          seat_anchor, seat_cal, verdicts.get("bias_pct")
                                          if verdicts.get("bias_pct", -1) >= 0 else None)
                seat_now[0] = seat.one_line(seat_verdict)
                if seat_verdict["action"] == "unsure" and seat_due < 60.0:
                    seat_due += 10.0
                else:
                    seat_due, seat_rows = None, []
                    lead = seat_verdict["lead"]
                    if lead is not None and lead != active[0]:
                        active[0], better_since[0] = lead, 0.0
                    with open(log[:-len(".csv")] + "-seat.json", "w") as sf:
                        json.dump(seat_verdict, sf, indent=2, default=str)
                    if as_json:
                        for line in seat.report_lines(seat_verdict):
                            print(line, file=sys.stderr, flush=True)

            # Contact quality over the last 10 s, as a median so a single knock does
            # not trip it.
            contact = float(np.median(p2phist[-20:])) if len(p2phist) >= 6 else 0.0
            poor = contact > CONTACT_POOR_UV

            # A railed channel is not a measurement. Say so, and measure nothing.
            railed = abs(med) > RAILED_FRACTION * FULL_SCALE_COUNTS * (
                scales[0] if scales else scale)
            if railed:
                closed, armed, drawn = False, [], False
                openbuf, closedbuf = [], []

            # Thresholds relative to the measured floor, never below the absolute
            # values that a good session already satisfies.
            floor = float(np.percentile(p2phist, FLOOR_PCTL)) if len(p2phist) >= 12 else 0.0
            blink_th = max(BLINK_UV, floor * BLINK_OVER_FLOOR)
            quiet_th = max(EYES_QUIET_P2P, floor * QUIET_OVER_FLOOR)

            # Blink detection in the 2-8 Hz band, streaming (filter state carried
            # across chunks, so this is the causal performance that was validated).
            if bzi is None:
                bzi = lfilter_zi(bb, ba) * float(cseg[0])
            bseg, bzi = lfilter(bb, ba, cseg, zi=bzi)
            amp = float(np.ptp(bseg))
            bamp.append(amp); del bamp[:-60]
            bbase = float(np.median(bamp)) if len(bamp) >= 10 else None
            blinked = (bbase is not None and not railed and not closed
                       and amp > BLINK_BAND_K * bbase
                       and (now - last_blink) >= BLINK_REFRACTORY_S)
            if blinked:
                blink_times.append(now)
            del blink_times[:max(0, len(blink_times) - 60)]
            recent = [x for x in blink_times if now - x <= 60.0]
            rate = len(recent) * (60.0 / min(max(now, 1.0), 60.0))
            # Honest about its own output: an implausible rate means it is counting
            # something that is not blinking.
            blinks_live = bbase is not None and rate <= BLINK_RATE_MAX
            if blinked:
                blinks += 1
                last_blink = now
                pending_blink[0] = True
            secmed.append(med); p2phist.append(p2p)
            secmed = secmed[-60:]; p2phist = p2phist[-60:]
            rise = (med - secmed[-3]) if len(secmed) >= 3 else 0.0
            rel = rise

            # Edge, then plateau-on-median, then quiet-on-mean. 9/10 closures caught
            # with 1 false alarm across both labelled recordings (the 10th has a -14 uV
            # step, i.e. no signal). Several candidates at once, not one slot: see
            # README.md, "Four mistakes worth not repeating". Note every gate that
            # judges a noisy statistic here is an AGGREGATE over the hold, never
            # per-chunk - per-chunk versions of both the quiet and plateau tests each
            # cost real closures before being fixed.
            if not closed:
                if (not railed
                        and EYES_RISE_UV < rise < EYES_RISE_MAX_UV
                        and p2p < EYES_EDGE_P2P_MAX_UV
                        and len(openbuf) >= int(FS * EYES_NEED_OPEN_S)):
                    armed.append([0, secmed[-3], []])
                keep = []
                for cand in armed:
                    cand[0] += 1
                    # The plateau is judged on the MEDIAN across the hold, not chunk
                    # by chunk. Per-chunk was the same mistake already fixed for the
                    # quiet gate: one dip kills a real closure, and electrode drift
                    # dips constantly. Measured - per-chunk 8/10 caught, median 9/10,
                    # with no extra false alarms. The remaining miss has a -14 uV step,
                    # i.e. no signal in it at all. README.md.
                    cand[2].append(med - cand[1])
                    if cand[0] < EYES_HOLD_HALVES:
                        keep.append(cand)
                        continue
                    if float(np.median(cand[2])) < EYES_PLATEAU_UV:
                        continue
                    if float(np.mean(p2phist[-EYES_HOLD_HALVES:])) < quiet_th:
                        seed = min(int(FS * EYES_SEED_S), len(openbuf))
                        closedbuf, openbuf = openbuf[-seed:], openbuf[:len(openbuf) - seed]
                        closed, pre, drawn, closed_at = True, cand[1], False, now
                        keep = []
                        say("eyes closed")
                        break
                armed = keep
            held = (max((c[0] for c in armed), default=0) * 0.5) if not closed else 0.0

            # Only ask when the eyes look genuinely OPEN. Gating this on the detector
            # alone was not enough: it spends ~2 s confirming, and on an attempt it
            # misses it never registers at all, so the voice talked straight over a
            # closure that was already being held. The level test here is the lenient
            # version of the same evidence the detector uses - DC above the 25th
            # percentile of the last 30 s, which a closure clears easily - so it goes
            # quiet on any plausible closure, registered or not.
            base = float(np.percentile(secmed, 25)) if len(secmed) >= 10 else med
            looks_closed = closed or armed or (med - base) > EYES_PLATEAU_UV * 0.5
            # Do not invite an attempt that cannot possibly be accepted. Asking from
            # t=0 while EYES_NEED_OPEN_S of baseline is still being banked wasted the
            # first closure of every run - observed live: steps of 458 and 335 uV at
            # 4.0 and 4.5 s, both refused, and the owner had to go again.
            ready = (not railed) and len(openbuf) >= int(FS * EYES_NEED_OPEN_S)
            if (prompt_on and ready and not looks_closed and not drawn
                    and now - last_prompt >= PROMPT_EVERY_S):
                last_prompt = now
                say("close your eyes and hold")

            # Card on a timer while the eyes are STILL closed, not on release: waiting
            # for the release lost a card outright. README.md.
            if closed and not drawn and len(closedbuf) >= FS * EYES_CARD_S:
                drawn = True
                if len(openbuf) > FS * 3:
                    # The LAST EYES_MEASURE_S only. The first EYES_SEED_S of closedbuf is
                    # the pre-fire seed the detector needed, and measuring it was a real
                    # defect: it starts 1.0-1.5 s BEFORE the eyes actually close, so
                    # 17-25% of it was eyes-open signal plus the closure step, and after
                    # detrending that step dumps its energy into the low bands and pins
                    # the suit. Measured: 3 distinct cards from 5 holds before, 5 after.
                    card, why = pick_card(
                        np.array(openbuf[-int(FS * 10):]),
                        np.array(closedbuf[-int(FS * EYES_MEASURE_S):]))
                    say("your card is")
                    time.sleep(1.4)
                    say(card)
                else:
                    why = "not enough eyes-open signal to compare against"

            # Release once the card is out, or at the dwell cap - never neither.
            if closed and ((drawn and (rise < -EYES_DROP_UV
                                       or med - pre < EYES_PLATEAU_UV * 0.5
                                       or p2p > quiet_th * 4))
                           or now - closed_at > EYES_MAX_S):
                closed, run, armed, drawn = False, 0, [], False
                last_prompt = now
                # openbuf is deliberately NOT cleared - clearing it cost a card. The
                # rolling 30 s cap keeps the baseline fresh. README.md.
            if closed:
                closedbuf.extend(seg.tolist())
            else:
                openbuf.extend(seg.tolist())
                openbuf = openbuf[-int(FS * 30):]
            logf.write(f"{now:.3f},{seg.mean():.1f},{med:.1f},{p2p:.1f},"
                       f"{rise:.1f},{'closed' if closed else 'open'},{len(armed)},"
                       f"{amp:.1f},{(BLINK_BAND_K * bbase) if bbase else 0:.1f},"
                       f"{1 if blinked else 0},{gx:.3f}\n")
            best_rise = max(best_rise, rise)

            if not as_json:
                railed_now[0] = railed
                floor_now[0] = floor
                draw(closed, rel, blinks, now - last_blink, p2p, card, why, held, now,
                     best_rise, ready)
    logf.close()
    os.close(fd)
    print(f"  log: {log}", file=(sys.stderr if as_json else sys.stdout))
    print("\n  done", file=(sys.stderr if as_json else sys.stdout))


if __name__ == "__main__":
    main()
