# Muse test plan

Run everything from **Terminal.app** (not an editor terminal, not an agent shell): macOS
kills any other launcher with SIGABRT the instant it touches Bluetooth. (The Claude desktop
app's terminal panel also works.) Then:

```bash
cd ~/Documents/SideProjects/Gizmo
```

The commands below say `uv run python`. On this Mac, where the project sits in iCloud, use
`~/.local/share/crown-venv/bin/python` in its place (see "The iCloud note").

## Where the sensors are (Muse 2)

Seven contacts, four of them EEG channels plus a reference:

```
            forehead band (what you can see, 5 pads)
      AF7                                   AF8
   [ outer L ] [ . ] [ . ] [ . ] [ outer R ]
                  middle three = reference (Fpz)

   TP9                                      TP10
 inside the tip of the                inside the tip of the
 LEFT arm, behind the ear             RIGHT arm, behind the ear
```

- **AF7 / AF8** are the outer two forehead pads, one each side. The middle three are reference
  sensors (the reference electrode is Fpz, on the midline). Interaxon's manual notes AF7/AF8 land
  nearer Fp1/Fp2 on some head sizes.
- **TP9 / TP10** are the ones you can't see: they are on the **inner surface at the very tip of each
  curved arm** that hooks around your ear, facing your head. Each rests on bare skin **just behind and
  slightly above the ear, on the bone** (the mastoid), not on the ear itself. Look at the inside of
  each arm tip: a small pad, usually a different texture from the band.
- **To seat them:** sweep hair out from under the pad, make sure no glasses arm or hat is between the
  pad and the skin, and dampen the pad (or skin) slightly. `crown check --watch` names which sensor
  is bad while you adjust, so you can nudge one and watch it change.

The ear sensors matter more than they look: the blink detector measures forehead *minus* ear, so a
dead ear sensor blinds it. (Layout from Interaxon's technical manual and published Muse 2 studies; the
exact role of each of the three middle pads isn't documented in what I found.)

## 0. Before you put it on (2 min)

```bash
uv run python -m crown doctor
uv run python -m crown scan
```

`scan` should list your headset (the config is pinned to `0073D32E-E3FB-...`). If not, press
the power button to wake it; the LED should be on. If `crown` ever seems to hang for minutes
with no output, see the iCloud note at the bottom: it now fixes itself, but tells you it is doing so.

## 1. Contact (do not skip: every bad recording so far was bad contact)

```bash
uv run python -m crown check --watch
```

Wait until **all four** channels read GOOD or FAIR. Two failures to recognise:

- **One forehead channel far noisier than the other** (`worn2`: AF8 72 µV vs AF7 18 µV, correlation
  0.04). That electrode is dead. Wipe both forehead sensors with a damp cloth and reseat.
- **Everything at 400-500 µV** (`worn`, and the 35 s `reading`). That is drift from poor contact,
  not brain signal.

Don't go on until it is clean. Nothing below means anything otherwise.

## 2. Blink recall: the number that has never been measured

The detector was rebuilt on 2026-10-21 (see the results log). It has only been checked against the
data it was designed on, so this step is what actually validates it. Use a count you can keep:

```bash
uv run python -m crown record --wait-quality --seconds 60 --label blinks
```

During the 60 s, head still, eyes forward: **exactly 15 deliberate blinks, about 3 seconds apart**,
counting each aloud under your breath. Slow and countable beats fast: a lost count is worthless, which
is what happened on 2026-10-21. Then:

```bash
uv run python -m crown blinks --source replay data/recordings/<that-folder> --expect 15
```

| result | meaning |
|---|---|
| 14-16 detected | blinks work |
| 11-13 | usable but lossy: check contact (`crown check --watch`) |
| ≤ 10 | not reliable yet; send me the output |
| ≥ 17 | false detections: read the `where` and `corr` columns |

The output now shows `where` (forehead / ears / both: which sensor pair carries the blink on this fit)
and `gyro` (head rotation at that moment). **This is a count comparison, not a match of individual
blinks**: a false detection can hide a miss. The table is how you tell.

**Also record 5 long blinks** (close your eyes firmly for about a second, 5 times, 5 s apart) with the
same two commands and `--expect 5`. (Done 2026-10-23: a held closure does not measure as long on the Muse,
so the seal is now a double blink - see the results log.)

## 3. False-positive check (30 s)

Record 30 s in which you **do not blink on purpose**: 5 jaw clenches, 5 head turns, one cough.

```bash
uv run python -m crown record --wait-quality --seconds 30 --label artefacts
uv run python -m crown blinks --source replay data/recordings/<that-folder> --expect 0
```

Clenches should appear as `clench` events, not blinks. Natural blinking (10-20/min) will add a few;
that is fine. A flurry of blink detections on clenches or head turns is not: head turns should be
rejected by the gyro gate (the table's `gyro` column shows the rotation at each event).

## 4. Gaze go/no-go

```bash
uv run python -m crown eye --calibrate --say --reps 6
```

Eyes only, head still. The verdict is printed in µV of `(AF8-AF7)/2` for a held side look:

| swing | verdict |
|---|---|
| ≥ 60 | PASS: build left/centre/right |
| 30-60 | MARGINAL: discrete glances only, long dwell |
| < 30 | FAIL: ship blinks only; any direction shown would be invented |
| left and right the same sign | FAIL: an electrode is drifting; reseat and repeat |

Expect MARGINAL or FAIL: the lateral-rim placement from the research needs the custom board, and
the Muse's frontal geometry is a weak gaze signal. A FAIL here is a real answer, not a bug.

## 5. Optional

```bash
uv run python -m crown alpha-test       # eyes open/closed; last real result +25 %, p = 8.4e-7
uv run python -m crown session          # the full reading, ending in a card
```

## What to send back

The terminal output of steps 2, 3 and 4, and the folder names of the two recordings.

## If something goes wrong

| symptom | cause / fix |
|---|---|
| `Abort trap: 6`, no traceback | not launched from Terminal.app (Bluetooth permission) |
| headset not found | asleep: press the button; `crown check --watch --wake-timeout 120` keeps scanning |
| `HeadsetBusy` | another process holds it; close the other `crown` / the Muse app |
| silent for minutes on start | iCloud evicted project files; `crown` now says so and fetches them (`CROWN_NO_PREFETCH=1` disables) |

### The iCloud note

On 2026-10-18 `python -m crown` hung for minutes with no output. Cause: `~/Documents` is iCloud-synced,
the disk is ~90% full, and macOS had **evicted 7,474 files in `.venv` and 172 project files** (the whole
`software/crown/` source and `config.yaml` included) to placeholders. Every Python import then waited on a download.
`software/crown/_evicted.py` now detects this in milliseconds and fetches the files in parallel at startup.
It will recur while the disk stays nearly full. The durable fixes are to free disk space, or to move
the project out of `~/Documents` (your other project already lives in `~/Code`, which is not synced).

---

## Results log

### 2026-10-21 (Muse-F206, run from the Claude terminal panel; Bluetooth worked there)

**Link and contact.** Stream healthy (257 samples/s, 100%), motion and PPG present. Forehead sensors
(AF7, AF8) read GOOD; the ear sensors (TP9, TP10) needed reseating and dropped out again mid-session.
AF8 also railed in bursts (raw up to 899 µV). The meter reads G at the start and does not stay that way.

**Blink recall: 0 detected of ~20-30 (shipped detector fails on this fit).**
Recording `data/recordings/20261021-140531-blinkrun` (valid). `...-140251-blinks` is an aborted first attempt: ignore.
- The user lost count; estimate "between 20 and 30, quickly", then went back to normal. The data shows
  **29 sharp events in 2.3-16.9 s**, then none, with the gyro at ~1 deg/s during them (still), so they are eyelids.
- They appear on **both ear sensors, identical, about -300 µV**, while AF7/AF8 move only ~25 µV. The signal is
  carried by the shared reference (Fpz, between the eyebrows), not by AF7/AF8.
- `blinks.py` requires the frontal pair to dominate and rejects "all four moved together" as a reference
  shift, which is exactly this pattern. Disabling the ratio test entirely still finds 0, because the other
  criteria also assume forehead-dominant events.
- `193819` has **zero** ear-borne events: blinks there were forehead-dominant (12 of 13, 48-108 µV). (`demo` is
  from the synthetic source, which draws blinks on AF7/AF8 only, so it says nothing about the headset.)
  So the same headset shows blinks in two different patterns; electrode pattern cannot be what separates a
  blink from an artefact. Head motion (IMU) can.
- Open: `212643-reading` (45 events, frontal ≈ ear, ratio ~1.1). Gyro says still, accelerometer says moving.
  "Correctly rejected" was an unproven claim.
- Wrong hypothesis recorded for honesty: "noisy ear contact makes the detector reject real blinks". It does
  not; relaxing that test changes nothing.

**Gaze go/no-go: FAIL.** 6 rounds, mean swing **2.4 µV** (left -1.6, right +3.2, spread ~1.8) against a pass bar
of 60 µV and a marginal bar of 30 µV. The contact gate rejected 593 windows during the run (AF8 intermittent),
and compliance with "eyes only, hard glances" was not verified; but the tight spread indicates a quiet signal,
not a noisy one, and the gap to the bar is ~25x. Conclusion: gaze from AF7/AF8 is not viable. Ship blinks only,
and treat the custom board's lateral-orbital-rim bipolar channel (CH7) as the only unvalidated route to gaze.

**Not done:** false-positive check (step 3), alpha re-validation, full session.

### 2026-10-21 (later): blink detector rebuilt

**Cause of the 0 / ~25.** Every Muse channel is measured against one reference (Fpz, between the
eyebrows, where blinks are strongest). So a blink shows in two different shapes depending on how that
electrode is seated: forehead +70..90 µV and ears ~0 on 2026-09-24; forehead +25 µV and ears -300 µV
(identical) on 2026-10-21. The old detector assumed the first and rejected the second as a "reference
shift".

**Fix: use forehead minus ear.** `(AF7 - Fpz) - (TP9 - Fpz) = AF7 - TP9`: the reference cancels exactly, so
that difference is the blink in BOTH patterns (~80 µV and ~325 µV), and a pure reference disturbance gives
zero. `detect_blinks_reference_free` works on AF7-TP9 and AF8-TP10 separately and requires both to rise
together and match in shape. Positive-going only (eyes roll up on closure). Head rotation from the gyro
is rejected. Judged once per event in streaming, so the answer no longer depends on chunk size. The old
frontal-only detector remains as the fallback when a source has no ear channels.

**What this does and does not show.**
- In-sample: 31-32 blinks in the first 20 s of the cued recording (estimate was 20-30; the user lost
  count). Stable at 28-32 across chunk sizes 0.05-0.5 s and 30-32 across the thresholds varied. This is
  the data the detector was designed on, so it is *not* validation.
- Regression: all six `demo` (synthetic source) blinks the old detector found are still found; streaming equals
  offline on `demo` (8) and `193819` (13) at every chunk size.
- Controlled: 13 tests with known ground truth (both blink patterns, pure reference shifts, single-electrode
  pops, head rotation, wrong polarity, rapid trains, long blinks, 600 s of noise), and four deliberate
  mutations each caught. `PYTHONPATH=. .venv/bin/python software/tests/test_blinks_reference_free.py`
- Unknown: precision (`demo` is synthetic, so its extra 27-54 µV events can be checked against the source's
  schedule rather than guessed at), the long-blink
  duration on a real held closure, and the 45 events in `212643`, now 16-19 accepted at ~18/min.
- The session's seal gesture used a different, per-channel amplitude detector (`artefacts.py`); the
  pipeline now takes blink / long_blink events from this one. `artefacts.py` still flags contaminated
  windows and clench events.

### 2026-10-23: first cued test of the rebuilt detector (real ground truth)

Protocol: `software/utilities/cue_blinks.py` plays 15 tones 3 s apart and logs each tone's time; you blink on each tone.
Score with `PYTHONPATH=. <python> software/utilities/score_cued.py data/recordings/<dir>`. Recording:
`data/recordings/20261023-182721-blinkcued`. Run with the environment outside iCloud,
`~/.local/share/crown-venv/bin/python -m crown ...`.

- **In rhythm (tones 5-15): 10 of 11 detected.** Hits 0.11-0.42 s after the tone; tone 6 was blinked 0.35 s
  *before* its tone (anticipation), so the scoring window is 0.6 s before to 1.5 s after.
- **Old detector: 0 of 15.** Live (streaming) and offline gave identical results.
- Miss: tone 12, rejected as "sides disagree in shape" (left/right waveforms did not match).
- Warm-up (tones 1-4): the wearer was not yet in rhythm, and the signals there are electrode artefacts
  (forehead up to 1300 µV, very unequal left/right), rejected as railing. Not scored.
- 5 unmatched detections: before the first tone, one 0.7 s after a cued blink (possibly a double blink), one
  small one between tones, and two after the last tone. All carry the blink signature (both sides agree,
  corr ≥ 0.97, head still), so they look like natural blinks, but that is not proven.
- All blinks were in the "ears" pattern again (the ear sensors carry the blink, the forehead barely moves).
- TP10 flickered to no-contact mid-recording; the ear sensors remain the weakest point.
- Caveat: one recording, one wearer, 11 scored blinks. Next: put 3 unscored practice tones first.

### 2026-10-23: long-blink (held closure) test: the seal gesture does not work as designed

Protocol: `software/utilities/cue_long_blinks.py` says "close", then "open" 1.2 s later; 2 practice rounds, then 5 scored.
Score: `PYTHONPATH=. <python> software/utilities/score_long_blinks.py data/recordings/20261023-183154-longblink`.

- **Every round produced exactly one event, but 0 of 5 were classified as a long blink.** The event lands
  1.23-1.45 s after "close", i.e. just after "open": it is the eyes RE-OPENING, ~100 ms wide, 290-356 µV,
  indistinguishable from an ordinary blink.
- **The closure itself is invisible here.** During the hold, forehead-minus-ear, the forehead pair and the ear
  pair all stay flat (about +/-13 µV) even with a 0.05 Hz high-pass that would keep a sustained shift. Alpha on
  the ear channels does not rise reliably within a 1.2 s hold.
- Consequence: `SEAL_EVENTS = {"clench", "long_blink"}` in `software/crown/session.py` can only be sealed by a clench
  (or the timeout) on this fit, because the duration of the lid transient does not reflect how long the eyes
  were shut.
- Candidate replacement: a double (or triple) blink, built on the blink detection that scored 10 of 11 cued
  blinks. Not yet decided or implemented.

### 2026-10-23: double-blink seal: 5 of 5

*Numbers in this entry are from that day's code (double-blink gap up to 0.9 s, the older blink stream, clench
sealing). Re-running its Score command now gives different counts; current results are in the 2026-10-24 entry.*

Long blink replaced: `SEAL_EVENTS = {"clench", "double_blink"}`. A double is two detected blinks
0.25-0.9 s apart (`DoubleBlinkTracker` in `software/crown/processing/blinks.py`).
Protocol: `software/utilities/cue_double_blinks.py` (one tone per double blink, 2 practice, then 5 scored, 4 s apart).
Score: `PYTHONPATH=. <python> software/utilities/score_double_blinks.py data/recordings/20261023-183605-doubleblink`.

- **Scored: 5 of 5 doubles detected**, second blink 0.28-0.36 s after the first, all blinks 277-388 µV,
  head still (under 6 °/s). Practice round 1 also detected. Ripple suppression dropped none of the second blinks.
- Practice round 2 missed: the first blink had left/right correlation 0.78, under the 0.85 shape gate. Gate
  left as is: other rejected candidates sit at 0.72-0.78 with unknown origin, accepted blinks start at 0.86.
- **One false seal, now fixed:** during the spoken instructions (head settling, 13.5 °/s), a small natural blink
  (87 µV) then a big one (321 µV) 0.41 s later. Real pairs matched at 0.78-0.95 (smaller/larger); this one was
  0.27. Added `double_min_match = 0.5`. Rescored: 5 of 5, 0 false seals.
- Held-out check over all other recordings: the rule also removes a 353/51 µV false double in the cued-blink test
  and removes no real pair. One natural matched pair remains (2026-09-24 "worn", 122/146 µV, ~6.6 min of
  eyes-open wear), so expect occasional false seals with eyes open. The reading phase is eyes-closed, which
  should make this rarer when it matters, but that is not measured.
- Rapid blink trains (the 2026-10-21 runs) produce doubles, as they should: blinking fast seals the reading.
- Caveat: tested with eyes open. In a real reading the eyes are closed, so the seal is "open eyes, double blink";
  the re-opening looks like a blink on this fit (290-356 µV) and may pair with the first blink. Either way it
  seals, but untested.

### 2026-10-23: eyes-closed seal (the seal as it happens in a reading): 4 of 5

*Numbers in this entry are from that day's code (double-blink gap up to 0.9 s, the older blink stream, clench
sealing). Re-running its Score command now gives different counts; current results are in the 2026-10-24 entry.*

Protocol: `software/utilities/cue_eyes_closed_seal.py`: eyes closed; on each tone open the eyes, double-blink, close again.
2 practice, 5 scored, then 2 controls (open the eyes only). 6 s between tones.
Score: `PYTHONPATH=. <python> software/utilities/score_eyes_closed_seal.py data/recordings/20261023-184414-closedseal`.
(Muse had powered off since the previous test; the first two connect attempts failed until it was switched on.)

- **Scored: 4 of 5 sealed, practice 2 of 2.** Seal fires 0.8-1.3 s after the tone.
- **Opening the eyes is visible** at +0.4-0.5 s as a blink-like event, 53-203 µV (deliberate blinks here: 239-419 µV).
  Sometimes it pairs with the first deliberate blink (rounds 1, 7), sometimes the strength-match rule skips it and the
  deliberate pair seals (round 4). Either way the reading is sealed.
- Miss (round 6): opening 134 µV, blink 311 µV, second blink 269 µV rejected by the shape gate at correlation 0.835
  (gate 0.85). Second double lost to that gate today (the other: 0.78 in the eyes-open test).
- **False seal with eyes closed:** two small, slow events (107 µV / 0.15 s and 87 µV / 0.22 s, 0.71 s apart) while
  the control instruction was playing, 0.1 s before the tone. Deliberate blinks are 0.05-0.10 s wide. Not a response
  to the tone; in a reading it would have ended it early (if past `min_reading_seconds`).
- Control round 9 (open the eyes only): no seal, as wanted. Round 8's own response came 2.2 s late, no seal.
- Eyes closed produced 13 shape-gate rejections, mostly small (44-89 µV, correlation -0.35 to 0.84), probably eye
  movements under the lids. The gate is earning its keep there, so it should not simply be loosened.
- Open question: how often small closed-eye events seal a quiet reading. Needs a gesture-free eyes-closed recording.

### 2026-10-23: eyes closed, no gestures (how often does a quiet reading seal by itself?)

*Numbers in this entry are from that day's code (double-blink gap up to 0.9 s, the older blink stream, clench
sealing). Re-running its Score command now gives different counts; current results are in the 2026-10-24 entry.*

Protocol: `software/utilities/cue_quiet_closed.py`: 120 s eyes closed, relaxed, no deliberate blinks.
Score: `PYTHONPATH=. <python> software/utilities/score_quiet_closed.py data/recordings/20261023-184946-quietclosed` (runs the real Pipeline).

- **3 accidental seal events in 120 s eyes closed:** 1 double blink (45 then 57 µV, 0.7 s apart, at 46 s) and
  2 clenches (49.5 s, 53.0 s), all during one head-movement episode (7-23 °/s around 46-52 s).
- The blink detector fires ~24 times with eyes closed, on small events (41-127 µV, most 41-79 µV, often 0.10-0.18 s
  wide), probably eye movements under the lids. Deliberate blinks today: 239-419 µV, 0.05-0.11 s.
- In a reading, seals count only from 30 s to 45 s, so a false seal there cuts at most 15 s.
- **The clench detector is as exposed as the double blink** and has never had a cued test on the Muse.

All seal results are now scored together by `software/utilities/eval_seal.py` (every ground-truth recording, streaming path).
That day's code, double-blink seals only (the harness does not score the clench; with it the quiet test had 3 seal
events): 12/14 attempts sealed; false seals 1 in 2.0 min quiet eyes-closed, 1 just before control round 8's tone
(eyes closed; the harness first counted it as a control seal - no eye-opening control ever sealed), 2 in 5.3 min
eyes open (one right after "open your eyes"), 0 in 3.5 min of 2026-09-24 sessions.

### 2026-10-23: clench seal: a fix tried from the recordings, refuted by review, reverted

**State: the clench detector is as shipped before today, and it is not validated. No real clench has been
recorded on the Muse.** All 11 clench events in the recordings (replayed through the real Pipeline) are
unconfirmed, and most are clearly not clenches:
- 6 are head movement (median rotation over the 2 s window 10-181 °/s; a still head is 0.3-0.9).
- 1 is one ear sensor alone (20261021-140251-blinks at 44.9 s: TP9 15.4x, TP10 2.1x).
- 20260924-212643-reading at 69.8 s, which ended that session and which I first took for a real clench, is a
  step at the shared Fpz reference: all four channels fall ~270 µV together and rebound 0.3 s later.
  Derivations that cancel the reference barely rise (TP9-TP10 1.1x, ear channels minus the 4-channel mean
  1.3-1.5x) and there is no rise above 100 Hz, where jaw EMG would show. The two 20260924-204356 events look the same.
- 20261021-140251-blinks at 28.1 s: a head turn that starts just after onset (21.7 °/s in the next second).
- Of the 11, 2 fell in the quiet eyes-closed test and 1 just after it (eyes open).

What was tried: at the onset of each episode, both ear sensors >= 2.5x their own reference, and head rotation
<= 8 °/s; 11 -> 4 events on the recordings. A 3-reviewer adversarial pass showed it is wrong:
- The "both ears" test passes anything at the Fpz reference (it reaches both ears equally) and rejects real
  bilateral EMG that the two ears pick up unequally. Injecting independent EMG into real recordings: weak TP10
  contact 1/62 detected (53/62 without the test); 3x left/right power asymmetry 29/62 (55/62).
- The head test mostly saw the 2 s BEFORE the clench and latched: a slight nod (±2° at 1 Hz) 3/62 (59/62).
- The old AF7/AF8 blink gate skipped 15 of 21 episode onsets, so "onset" was really the first unblinked window.
- The kept "real" clench was the reference step above, so the thresholds had no positive evidence.
Reverted. The injection, prototype and analysis scripts are kept outside the repo (session scratchpad).

What the redesign should start from (the same lesson as the blinks): measure on derivations that cancel Fpz
(ear channels minus the 4-channel mean, or TP9-TP10), check above the 50 Hz line, judge balance on power
increments rather than each ear's ratio to its own noise, and stop gating on the 1-40 Hz forehead amplitude,
which clench EMG itself exceeds. Note that blinks raise 20-40 Hz power in AF7-TP9/AF8-TP10 (up to 26x in the
eyes-closed seal test), so the blink montage is not a clench montage. Prototypes of this recovered 58-60/62
injected clenches but still fired on 2 artefacts in the recordings, so the thresholds need real data.

**Next: record real clenches.** `software/utilities/cue_clench.py` (2 practice, 10 clenches: 5 eyes open, 5 eyes closed; then
3 head turns, 3 swallows, 3 eyebrow raises, 3 frowns/eye squeezes, 2 turn-then-clench; ~2.6 min; record with
`--seconds 180`), ideally twice with a refit in between. `software/utilities/score_clench.py` shows the shipped detector's
hits and, per round, every derivation above, so the detector can be fitted on one run and checked on the other.
Until then, the double blink is the validated seal; the clench seal fires on head movement and reference steps.
**Decision 2026-10-24: the clench is switched off as a seal** (`SEAL_EVENTS = {"double_blink"}` in
`software/crown/session.py`; prompts updated). The clench detector still runs: it keeps every window of a clench episode
out of the band powers, labelled "clench in window" (until 2026-10-24 only the window that emitted the event; later
ones were caught by the peak-to-peak check in all 11 real episodes, not in the synthetic demo), and still sends
`/crown/event/clench` over OSC. Above threshold for more than 5 s (`max_episode_s`) counts as a new level, not a
clench, and stops being excluded - otherwise one step in ear-channel noise would reject every later window. Turn it
back on as a seal once a cued clench test passes.

### 2026-10-24: double-blink seal after design review; blink detection independent of chunking and start time

Three seal rules were designed against `software/utilities/eval_seal.py`, each given two adversarial reviews; the integrated result
was then reviewed twice more as a whole, and what those found is fixed below. What is now in:

- **Gap cap: the second blink within 0.6 s** (`BlinkConfig.double_max_gap_s`, was 0.9). Cued pairs ("double blink",
  no "quickly") were 0.25-0.43 s apart; no-gesture pairs that sealed were 0.71-0.77 s. This produced all of the
  false-seal reduction below. It lowers random pairing of small eyes-closed events, roughly halving it (synthetic
  estimates 0.6 -> 0.4, 1.0 -> 0.55 and 0.7 -> 0.2 per minute), but does not separate them by timing: on the old
  stream, at some chunkings, such events also paired at 0.34-0.42 s. At ~0.5 per minute, a 15 s seal window would
  still end roughly one reading in ten early. A slow double (0.6-0.9 s, about a quarter of this wearer's self-paced
  gaps) no longer counts. The lower bound stays 0.25 s: 0.2 s was tried and gained no seal, added an uncued 0.245 s
  pair as a seal, and let one broad event judged twice count as a double.
- **Blink detection independent of chunking and of when the stream started.** `BlinkStream` judges the signal
  once, in 0.05 s steps on an absolute time grid, each step from exactly the 4 s of signal ending `settle_s` (0.5 s)
  after it, with the noise (refreshed on absolute 2 s boundaries) and the gyro up to the same time. It waits for
  that gyro (for up to 1.5 s of lag; beyond that it judges without it), and the Pipeline now hands the gyro over
  before the EEG of the same read. Before: one eyes-closed recording gave 23-29 events by chunk size; 1-sample
  chunks lost a deliberate blink (the on-screen eye showed 18/5 where the harness had 19/6); a blink's left/right
  correlation moved by up to 0.13, across the 0.85 gate; and starting the stream a few ms later moved the seal
  score between 11 and 13 of 14. Now identical (time, amplitude, correlation) at 1-7680-sample and irregular
  chunks, with the gyro after the EEG for chunks up to ~1.5 s, and - after the first ~35 s - for any start time.
  Pinned by `test_stream_result_is_identical_for_any_chunking` and `software/tests/test_stream_on_recordings.py` (both fail
  on the old behaviour; the absolute noise refresh is not pinned - no flip was found either way). A peak is judged
  once (tolerance 0.15 s; 0.03 s let one be judged twice), an early gap or a NaN stamp no longer breaks it, and
  blinks are reported about 0.55-0.6 s after they happen (p95 ~0.65 s, up to ~0.8 s).
- **Prompts:** "After 30 s you can seal it early: open your eyes and double-blink" in [3/5], "open your eyes and
  double-blink" in [4/5] - the wording the tests used. A double blink before 30 s is now reported as too early.
- **Synthetic source:** double blinks, from ~45 s on (earlier, they cost the baseline its clean windows), so
  `crown session --source synthetic` seals by double blink; `software/tests/test_synthetic_session.py` checks 12 seeds on a
  fake clock.
- **On-screen eye:** blink-only by default; windows holding a blink no longer count towards "contact lost" (blinks
  rail the ear channels). On the cued-blink recording the warning fell from 62% to 27% of frames, and what remains
  matches real artefacts (the warm-up electrode artefacts, the AF8 artefact at tone 12, TP10 dropping out).

`software/utilities/seal_reference/compare.py` reproduces this table (`software/utilities/eval_seal.py --offsets`, start offsets 0-25 samples;
the 2026-10-23 stream is kept as `software/utilities/seal_reference/blinks_2026_10_23.py`). Eyes closed = quiet test plus between
cued seals; eyes open includes the stretches after "you can open your eyes".

| | seals | controls | eyes closed | eyes open | 09-24 | singles | trains |
|---|---|---|---|---|---|---|---|
| 2026-10-23 stream, gap 0.25-0.9 | 11-13/14 | 0/2 | 2 | 2 | 0 | 10/11 | 20-23 |
| 2026-10-23 stream, gap 0.25-0.6 | 11-13/14 | 0/2 | 0-1 | 1 | 0 | 10/11 | 14-18 |
| current stream, gap 0.25-0.9 | 13/14 | 0/2 | 3 | 2 | 0 | 10/11 | 23-24 |
| **current stream, gap 0.25-0.6 (now)** | **13/14** | **0/2** | **0** | **1** | 0 | 10/11 | 18-19 |

The 13 includes all 7 eyes-closed seals; the miss is doubleblink round 2, a blink with a sideways glance on top
(ears agree, AF7/AF8 move apart). The one eyes-open false seal is a natural double right after "you can open your
eyes", which in a session is the seal phase. The current stream on its own (gap 0.9) raised the eyes-closed false
seals (a 0.766 s pair exists only with it); the cap removes them. 0 in 3.2 min of eyes-closed data still allows up
to about 0.9 per minute: one wearer, 14 attempts - this cannot show a difference from the old rule either way.

Rejected, with reasons: amplitude gates (in practice a fixed 160 µV cut; on today's recordings scaled to the estimated
2026-09-24 gain, k = 0.4-0.65, it sealed 0-11 of 14 against 11-12 for the shipped tracker); a wearer-relative floor
(needs baseline blinks and goes stale if the band slips; no gain over the gap cap on this data); relaxing the shape
gate for big events (margins inside the then chunking noise, 0.72 cut through one population of blink-plus-glance
events, and it created a ripple-suppression trap). If the glance misses matter, test that mechanism directly
(TP9/TP10 agreement) rather than lowering a correlation number.

Not yet recorded, and worth doing: cued doubles with the new prompts; double blinks with the lids kept shut;
eyes-closed -> open -> one natural blink (an opening plus a blink within 0.6 s can still seal); a full session with
phase times; deliberate doubles on a second electrode fit.

### 2026-10-24: first cued clench test (real clenches, at last)

Protocol: `software/utilities/cue_clench.py` (record 180 s). Score: `PYTHONPATH=. <python> software/utilities/score_clench.py
data/recordings/20261024-174612-clench`. Connecting first hung twice in BrainFlow (a deadlock inside its Bluetooth scan,
not a headset fault); `MuseSource` now exits with code 75 when that happens, so a retry loop can start a fresh process.

Per round, the peak over the round of 20-40 Hz power against the recording median (55-95 Hz for the high band):

| | ear sensors (Fpz-referenced) | TP9-TP10 | above 50 Hz | head °/s | shipped detector |
|---|---|---|---|---|---|
| clench (12, incl. 2 practice) | 15-63x | 18-98x | 34-110x | 0.6-1.6 | 9 of 12, 3 of them 3.1-3.8 s after the tone |
| head turn (3) | 4-17x | 12-48x | 3-15x | 50-62 | fired 3 of 3 |
| swallow (3) | 0.4-1.1x | 0.8-1.5x | 0.7-0.8x | 4-9 | 0 |
| eyebrow raise (3) | 10-21x | 1.2-3x | 12-20x | 2 | 0 (common to all 4 channels: 0.5-0.6) |
| frown / eye squeeze (3) | 3-3.5x | 0.8-1.5x | 5-8x | 1-2 | 1 of 3 (forehead minus ear up to 71x) |
| turn then clench (2) | 10-12x | 15-24x | 14-21x | 22-23 | 2 of 2 |

- **A clench is big and unmistakable on this fit**: muscle power above 50 Hz on the ear sensors rose 34-110x, against
  at most 20x for every look-alike. A still head separates it from head turns (50-62 °/s vs at most 1.6).
- **The shipped detector is slow and fooled**: 3 of 12 clenches missed, 3 more caught only 3-4 s late (the AF7/AF8
  blink gate skips windows while clench EMG reaches the forehead), and every head turn fired it.
- Turn-then-clench looked weaker (14-21x above 50 Hz), probably because the clench came late in the 3 s window.
- One fit, one wearer. A second run after refitting the headset is the held-out set for a redesigned detector.

### 2026-10-24: eye-control test (on-screen eye, blink-only)

Protocol: `software/utilities/cue_eye.py` with `crown eye --record eyetest` (new: logs every lid closure to eye.csv beside the
signal). Score: `PYTHONPATH=. <python> software/utilities/score_eye.py data/recordings/20261024-175419-eyetest`.
The wearer says the cued part was not done as asked, so the hit counts (single 8/10, double 3/5) are not a measure
of the eye. Two numbers do not depend on that:
- **Blink to lid: median 0.59 s, at most 0.74 s** (live, Muse, wall clock).
- **With the eyes closed and still for 19 s the lid closed 9 times**: one 343 µV event as the eyes shut, then eight
  small ones (45-81 µV) - the under-lid eye movements seen in the quiet test. The eye twitches while the eyes are shut.

### 2026-10-24: gaze, measured again (two cued recordings) - held gaze is invisible on the Muse 2

Recordings: `20261024-175743-gaze` (`software/utilities/cue_gaze.py`, centre/left/centre/right on a regular 3 s beat) and
`20261024-180525-gaze2` (`software/utilities/cue_saccades.py`, single shifts from centre, random order, irregular timing).
Score: `PYTHONPATH=. <python> software/utilities/score_gaze.py data/recordings/<dir>`. Three independent analyses, each challenged by a
skeptic, agree on the following (my first readings - "the wearer moved ahead of the cues" and "held gaze leans the
right way 15/16" - were both wrong and are withdrawn):

- **The Muse 2 removes slow signals inside the headset.** Every sample is a raw 12-bit word (+-1000 µV full scale, no
  filtering in BrainFlow or crown), and a gaze step decays with a time constant of ~0.06-0.15 s: under ~2% is left
  0.4 s after the move. **A held gaze position is therefore invisible** (held level -1 µV against a ~100-150 µV
  pulse), on every montage and any timing. This, not timing, explains the 2026-10-21 "2.4 µV" calibration.
  `software/crown/processing/eog.py` and `calibrate_gaze` assume a held level, so they cannot work on Muse data.
- **The eye movement itself is clear**: a 100-150 µV pulse on AF8-AF7 (rise ~45 ms, gone in ~0.15 s), rightward
  positive, for moves out to a side and back alike. Its sign gave the direction for 24/24 moves (regular run) and
  28/31 (random run), taking the largest pulse between each cue and the next; TP10-TP9 agrees at the same moment and
  blinks barely reach it. AF7 carries about twice AF8's share on this fit.
- **Spoken cues reach the wearer late**: the movement came 1.5 s (one word) to 2.3 s ("look left") after the logged
  cue - `say` start-up plus reaction. The first sign test (13/24) looked at the previous movement. Use tones (afplay)
  for timing.
- **What it supports**: a "glance left / glance right" event, roughly 90% right for deliberate, large glances whose
  timing is roughly known. **Not** a continuous left/centre/right position: adding the pulses up into a state was
  right only 53-75% of the time, because blinks leak into AF8-AF7 (phantom "right" glances unless vetoed), vertical
  moves leak in, and extra, uncued saccades happen at 2-12 per minute.
- **For the custom board**: the implied eye step at AF7/AF8 is ~150-250 µV before the Muse's filter. A DC-coupled
  ADS1299 front end may keep a held level even at these sites - unmeasured.
- The 2026-10-23 long-blink transient that was read as "the re-opening" may instead be the closing edge, given the
  same speech latency; held closures are invisible for the same hardware reason either way.

One wearer, one fit, one session, glances of unknown angle. Next, if gaze is pursued: tone-cued glances at marked
angles, long holds, free viewing for false alarms, a second fit (the analyses' protocols are in the session notes).

### 2026-10-24: the on-screen eye now shows glances, and blinks of different sizes

`crown eye` (default; `--no-glance` keeps the iris still). Built, then reviewed adversarially and hardened.

- **Glances** (`software/crown/processing/glance.py`): a pulse on AF8-AF7 over max(50 µV, 6x its noise) counts unless it is
  over 400 µV (frowns, eyebrow raises, loose contacts made 400-2000 µV spikes; cued glances were 61-193), a blink
  (forehead-minus-ears over twice its size), not matched by the ear pair (TP10-TP9 the same way by at least 10 µV and
  8% of the pulse), muscle noise (20-40 Hz over 4x its level on any channel), a head turn (gyro over 20 °/s from 0.4 s
  before to 0.1 s after the peak), or the live filter's echo of a pulse in the last second. Reported ~0.15 s after the
  pulse peaks (~0.2 s after the eyes start to move), plus Bluetooth delay. Results do not depend on chunking.
- **What the eye shows**: the iris flicks the way the eyes moved (mirroring the wearer on screen), holds 0.8 s and
  drifts back to centre. An opposite glance within 3.5 s of an outbound one is the look back: the iris goes to centre
  and the status says "eyes moved back". Glances are not shown while a sensor reads off. Status lines say the eyes
  MOVED, never where they are.
- **Blink depth**: the lid shuts fully for anything within 25% of this wearer's full blinks (the 2nd-largest of the
  last 10 min) and closes in proportion below that, so under-lid eye movements show as an "eyelid flicker". Lid
  drawing fixed so depths under ~40% are visible at all.

Scores (`PYTHONPATH=. <python> software/utilities/score_glance.py data/recordings/<dir> ...`; every number in-sample - the thresholds
were set on these recordings, one wearer, cued large glances at unknown angles, spoken cues 1.2-3 s late):
- Cued moves, first glance in each window (what the eye shows first): 20/24 right, 2 wrong, 2 missed (regular run);
  24/32, 6 wrong, 2 missed (random run). Biggest glance: 21/24 and 26/32.
- On the eye itself (`GlanceMotion` on those glances): outbound looks shown the right way 9/12 and 10/16; looks back
  shown as "back" 9/12 and 8/16. Roughly two in three to three in four.
- Glances where none were asked for, per recording: 0 (cued blinks, quiet eyes-closed), 1.0/min (clench test, was 6.0),
  1.0-1.7/min (2026-09-24 sessions, was up to 15.6), 4.0-7.2/min (the other blink tests: mostly plausible real eye
  movements, some blinks).
- Tests: `software/tests/test_glance.py` (18: a case for each safeguard that only it can catch, chunking, NaN, real-recording
  accuracy and false-glance budgets) - removing any safeguard fails one.

Not shown by this data: natural 10-20° glances (probably under the threshold), glances with the head moving, free
viewing, another fit or wearer. Never run live. Next time the headset is on: `software/utilities/cue_saccades.py eyeglance` with
`crown eye --record eyeglance --seconds 170` (eye.csv logs every glance and what the eye showed), scored by
`software/utilities/score_glance.py data/recordings/<...>-eyeglance` with the defaults frozen - the held-out test.

### 2026-11-02/03: webcam ground truth for gaze, passive capture (tools built, no real session yet)

`software/utilities/cue_webcam_gaze.py` records, `software/utilities/score_webcam_gaze.py` scores. The idea is the owner's: a webcam labels where
the wearer is looking, and people turn their heads a little when they look around a room, so the Muse's gyro may help
where EOG alone could not. The crown's LSM6DS3TR-C (`U16`) could carry a head model over: the head features use the
gyro's turn about gravity, which does not depend on how the sensor is mounted.

**Passive by design.** Put the Muse on, start one command, do 40 s of dots, then use the laptop or look around as normal
for as long as you like (Enter stops it). Every moment is labelled from what the webcam saw the eyes do, never from a cue:
`gaze.csv` (gaze, eye in head, head, per frame, with a usable flag and the reason when not) and `eye_moves.csv` (each
eye movement of 3 deg or more, signed, as a gaze shift or a reflex move). Moments the webcam cannot vouch for (face
lost, eyes shut or lids low, head turned past 45 deg, too far away, eye outside the calibrated range) are left out of
scoring and the report says how much and why. Clocks align from natural blinks, checked against head turns. The dots
are there only because the gaze map needs them: head still for the iris, then eyes on a dot while the head turns, which
is what lets the map split eye from head. The runner was first built as an 8-minute cued session; it was cut down to this
on the owner's request, before any recording.

**No result yet.** Nothing below measures gaze; no real session has been recorded with these tools. The rule in
`software/utilities/score_webcam_gaze.py` was fixed on 2026-11-03 before any such session existed: rule hash `cdaca326ee5c`, which
every report prints, so a report under any other hash was scored by a changed rule. Each held-out session keeps a ledger
of rule and data hashes, so a later change shows in the report as no longer clean. One passive session already gives the
glance check (the live glance detector against webcam eye movements, nothing fitted); the zone test needs a second.

Setup, once (a separate venv, so `crown-venv` is untouched; the face model lands in `~/.local/share/crown-gaze/`):
    uv venv --python 3.12 ~/.local/share/crown-gaze-venv
    uv pip install --python ~/.local/share/crown-gaze-venv/bin/python mediapipe opencv-python PyQt6 scipy pyyaml python-osc

Record from Terminal.app or iTerm (BLE and camera permission), ideally taking the headset off between sessions; score:
    ~/.local/share/crown-gaze-venv/bin/python software/utilities/cue_webcam_gaze.py
    ~/.local/share/crown-gaze-venv/bin/python software/utilities/score_webcam_gaze.py

To see the webcam's gaze live, with no Muse and nothing saved, `software/utilities/live_webcam_gaze.py` runs the same calibration,
then floats a ring over the screen where it thinks you are looking. The ring's radius is the median check-dot error, so
it is also a quick look at how far to trust the labels before a session. Enter recalibrates, Ctrl-C quits:
    ~/.local/share/crown-gaze-venv/bin/python software/utilities/live_webcam_gaze.py

Before the rule was fixed, an independent adversarial review of the scoring found ten faults, all fixed: the circular-
shift null and a 15 s bootstrap were too lenient for slowly drifting data (now a 120 s minimum shift, a between-session
null aligned by time since start, and 60 s blocks); the gaze map's head term could be fitted on noise (now refused without
15 deg of head turn and checked on held-back head-turn moments) and its head-pitch term was fitted on nothing (now fixed);
a negative reflex lag looked ahead in time; the sync gate meant nothing with many blinks; and smaller ones (a fit set
could include the held-out session, the ledger ignored the data, aborted calibration and NaNs passed silently).

Checked so far: `software/tests/test_webcam_gaze.py` on simulated passive sessions (offset and drift recovered from natural blinks,
keyboard looks not taken for blinks, a failed sync and a missing head turn refused, turned-away time flagged, eye
movements found with their sign, features causal at every allowed lag, a planted relationship found, and unrelated data
at chance even when the gyro bias and the webcam map drift the same way in every session); the real MediaPipe estimator
on still images, mirrored for the signs and blank for a lost face; the runner offscreen against the synthetic Muse source;
the Muse feature code on old real recordings, where integrated AF8-AF7 took the right sign for cued left and right.
Fitting the features on one cued run and testing on the other gave 49-72% balanced accuracy against 33% chance, with
head features at 33-40%: already-scored data and large deliberate eyes-only glances, so a check on the code, not a score.

Known limits: not yet run with the real camera, display or a real Muse session. Labels beyond the screen come from head
pose plus iris inside the ranges the map saw, unchecked by dots. Gaze in the room is head plus eye by definition, so head
motion starts ahead on the primary zone; the webcam's own head yaw is reported as a reference, and the eye-in-head zone
as a secondary test of what EOG can see. Passive laptop use may never look far enough to the side for the zone test, in
which case the report gives no verdict and says so. One wearer.
