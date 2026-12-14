# The seat check, and why a re-seat no longer needs a calibration

Written 2026-12-14. **None of this has run on the board.** It was built and checked
against the six labelled captures in `data/capture/` and against a stand-in for the board
that replays them ([`tools/fake_board.py`](../tools/fake_board.py)). What to try first on a
head is at the end.

A **seat** here is one putting-on of the crown: where the electrodes happen to land that
time.

## After the crown goes back on

Wear it, eyes open, blink as you normally would. Then any one of:

```bash
cd software/firmware/bc_eye
.venv/bin/python3 tools/seat.py
```

- the **Seat check (20 s)** button in the BC-EYE app, or
- just start `tools/sim.py`: its first twenty seconds are the same check, and the verdict
  sits on its `seat` line.

No cues and no webcam. It answers one of three things:

| it says | what it means | what to do |
|---|---|---|
| **ok**, with which channel leads and the blink size | this seat reads like the ones the calibration was fitted on | nothing |
| a named fault: railed, making and breaking, poor, or bias | a contact problem, and which pad to look at first | fix that pad, look again |
| **new seat**: blinks are less than half or more than twice their calibrated size | the electrodes sit somewhere no capture on record covers | `tools/calibrate.py --quick --no-camera`, about a minute; the capture joins the fit |

"Too few blinks to size" is a fourth, harmless one: the contact is fine and it could not
judge the size yet. `sim.py` looks again every ten seconds for up to a minute.

It never writes to the board.

## What was found, in the order it matters

![held-out results](seat-check-held-out.png)

### 1. A calibration fitted on one capture does not survive the next seat

`calibrate.py` fitted the closure thresholds to the newest capture alone. Replayed over
the five usable captures on record (two evenings, the elastic strip and the proper
headband), each scored with thresholds that **never saw it**:

| thresholds came from | closures caught | false fires per 100 closures |
|---|---|---|
| one other capture, each in turn | 86.5% (692 of 800) | 8.2 |
| **all the other captures together** | **90.0% (180 of 200)** | **0.5** |
| the compiled defaults, 300 / 200 / 185 | 88.0% (176 of 200) | 4.5 |
| the capture itself (the ceiling, not a fair test) | 97.5% (195 of 200) | 0.0 |

So re-fitting on each new seat was the worse habit: a one-capture set overfits that seat
and lets through about sixteen times the false fires on the next one. A false fire draws
a card nobody asked for, which is the failure the scoring already weights double.

The honest cost is the last row. A set fitted on the very seat it is used on would catch
about seven in a hundred more. That is what the "new seat" route above is for.

Reproduce it: `data/capture/analysis/reseat_transfer.py` (prints both tables, writes the
figure).

### 2. Nothing was reading the saved calibration

The calibration goes into the board's flash, and `docs/calibration.md` already said the
firmware's own `read` does not use it. `tools/sim.py`, the live tool, did not either: it
ran on constants typed at the top of the file (blink band 4-12 Hz, K 3.0, quiet 150)
while the board's set said 3-10 Hz, 3.5 and 185. A four-minute calibration changed
nothing you could see.

`sim.py` now asks the board (`tune`) at start-up, says which set it got, and falls back
to its own numbers only when the board does not answer.

### 3. The fitter replayed on a different grid from the live detector

`fit.py` read each capture's sample rate back off its timestamps, got 249.99999999997,
and truncated the half-second chunk to 124 samples where `sim.py` uses 125. Over a
two-minute capture that drifts a second against the labels. Fixed (`chunk_len`).

Finding it showed something larger: **where the half-second grid happens to fall moves
the score more than most threshold changes do.** The compiled defaults, replayed with the
grid started 0, 0.1, 0.2, 0.3 and 0.4 s into the same captures, catch 36, 33, 34, 38 and
35 of 40 closures. The live grid starts wherever the stream starts, so one replay is one
draw. The fit now scores every setting at all five alignments.

### 4. Mains was most of what the "quiet" test measured

The closure detector's quiet gate and the floor it scales with are a peak-to-peak over
half a second, and that counted 50 Hz hum in full. The 25th-percentile floor, before and
after taking mains out:

| capture | channel | floor with mains | floor without |
|---|---|---|---|
| 12-03 18:03 | CH1 | 39 uV | 25 uV |
| 12-03 21:42 | CH1 | **947 uV** | **77 uV** |
| 12-03 22:51 | CH1 / CH2 | 46 / 42 | 30 / 26 |
| 12-04 01:04 | CH1 / CH2 | 48 / 43 | 25 / 22 |
| 12-04 01:49 | CH1 / CH2 | 41 / 36 | 28 / 24 |

With mains left in, the pooled fit above still helps but leaves 4.0 false fires per 100
closures; with it out, 0.5.

### 5. The blink fit ran on a signal the detector never sees

`fit_blinks` read the webcam-aligned file, which holds CH2 **median-filtered down to the
camera's 30 frames a second**. `gazecal.py` already said so in a comment and saved the
raw samples beside it for exactly this reason, but numbered rather than timed, and
nothing read them. The raw file now carries the video's clock and the fit uses it when it
is there. No capture on record has one, so the blink numbers on the board (3-10 Hz, 3.5)
are still the smoothed fit until a new webcam capture is recorded.

It also matters less than it looked. On the one capture with camera truth (22 blinks),
F1 runs 0.69 to 0.78 across every band from 1-6 to 5-15 Hz at K between 2.6 and 3.5, and
one blink is worth about 0.04. "The blink band moved from 2-8 to 3-10 Hz with the
headband" is inside that noise. The band is not shown to be a property of the placement.

### 6. The capture tools and the apps were pointing at folders that had moved

Since the tree was restructured on 2026-12-06: new captures were written beside the
tools while the fitter's `--fit-only` looked in a folder that no longer existed, the
installed apps pointed at the old `firmware/bc_eye`, and the app sources ran
`software/utilities/calibrate.py`, which is somewhere else. Everything now reads and
writes `data/capture/`, and the sources say `tools/`. Rebuild the apps with
`tools/make_app.sh`.

## One fit for every seat

`fit.fit_closure_pooled`. The same grid and the same scoring as before (a hit is worth
one, a false fire costs two), but:

- **summed over every usable forehead channel of every capture**, the newest eight
  captures at most (`POOL_MAX`);
- **at five alignments** of the half-second grid (`ALIGN_S`);
- the answer is the **middle of every setting within one closure in forty of the best**
  (`POOL_TIE_SHARE`), because differences smaller than that are not real on this much
  data, and a lone winner sits on an edge of the region that works.

Two guards:

- A channel that **no** setting can catch 80% of closures on is left out and named
  (`POOL_MIN_CATCH`). That is a contact making and breaking, not a seat. On record it is
  `eyecal-20261204-010001`, both channels, best possible 52%.
- If the pooled set would cost the **newest** capture more than one closure against its
  own best, the older captures no longer describe the crown. It says so and fits the
  newest alone. After a deliberate hardware change, `--since YYYYMMDD` keeps older
  captures out for good.

On the five usable captures together it gives **rise 350, plateau 80, quiet 125**: 186 of
200 caught, no false fires, fourteen settings tying. The plateau has come down from 200.
On record that catches more and costs nothing, but the captures are someone sitting still
following cues, which understates false fires in real use. If it fires on drift, `tune
eyes_plateau_uv 200` is the old number.

Which forehead channel leads is no longer something the fit decides for good: it sets a
starting point, the seat check confirms or changes it for each seat, and `sim.py` can
still hand over mid-run as it always could.

## Mains is taken out before anything is judged

`fit.demains`: a causal boxcar exactly one mains cycle long, five samples at 250 SPS. It
nulls 50 and 100 Hz exactly, costs 8 ms of delay and has no state beyond four samples.
The medians, the peak-to-peak, the floor and the blink band all read the filtered
signal, in `fit.py` and in `sim.py` alike.

**The card does not.** `pick_card` still reads the samples as they came: its percentile
tables were measured on them, and the boxcar takes about three quarters of the amplitude
out at 40 Hz, which is where Wands is read from.

Checked: the live tool, run against the stand-in board on three captures, logged medians
and peak-to-peaks that match `fit.chunk_stats` to the log's rounding (0.05 uV) on every
one of 239 chunks, and caught 15 of 15 labelled closures with no false fire.

## What the seat check measures

Per forehead channel, over the window ([`tools/seat.py`](../tools/seat.py)):

| it reports | how | the line it draws | where the line comes from |
|---|---|---|---|
| railed | median offset past 35% of full scale | no electrode, or shorted | the firmware's `ADS_OFFRANGE_RAW` |
| making and breaking | half-second jumps over 2500 uV, two or more | loose pad or lead | the closure detector's own "no eye does this" ceiling; the one broken capture on record has several, the good ones none |
| poor | median peak-to-peak over 1000 uV | dry pad | `sim.py`'s `CONTACT_POOR_UV` |
| mains | the 50 Hz component alone, each half-second laid against one mains-frequency sinusoid | over 200 uV on every channel is the reference or the bias | **a guess from two points**: good captures read 7-30 uV, the one hum-ridden capture 737 |
| blinks | `sim.py`'s own detector | fewer than four is not sized | so the median is not one blink |
| blink size | top of the blink's half-second above the median of the one before | under 0.5x or over 2x the anchor is a new seat | see below |

Both forehead channels bad at once points at what they share, the reference and then the
bias, per the README's "Reading the whole channel set tells you which electrode failed".

The lead is the calibrated primary unless it is out, or the other channel's median
peak-to-peak is 1.4 times lower. That is the statistic and the ratio `sim.py` already
switches on mid-run, applied up front, so the two cannot disagree about the same twenty
seconds. `sim.py`'s running rule stays on afterwards and can still hand over if the
leading channel gets worse later.

### The anchor

`data/capture/seat-anchor.json`, rewritten by every `calibrate.py` fit: the median blink
size over the OPEN blocks of the captures the fit used. Today it is **321 uV**, from six
channel-captures that range **239 to 389**.

That spread is the whole basis for the 0.5x to 2x band: every seat on record, both
channels, elastic and headband, sits well inside it, so outside it is somewhere new. It
is **not** a measured decision boundary, and two things about it are unknown:

- Whether the closure step scales with blink size. It should, both being the same eye
  seen from the same electrode, but there is no seat on record where either moved, so
  there is nothing to test it on. This is why a new seat is told to record a capture
  and is **not** rescaled automatically.
- How much a twenty-second median wanders on one seat. The first twenty seconds of two
  captures that are themselves in the anchor read 0.61x and 1.40x of it.

`sim.py` leaves a `sim-<stamp>-seat.json` beside every log, so the record that would
answer both builds up without anyone doing anything.

## What this does not cover

- **The board.** Nothing here has run on it. The stand-in replays recordings; it does not
  model USB back-pressure, dropped lines or a real `tune` reply's exact formatting.
- **The mastoid reference.** Every capture on record was taken against the ear clip. The
  reference moved to the left mastoid on 2026-12-11 and has not been worn since. Expect
  the first seat check to be the interesting one; if the sizes have moved, record a
  capture and fit with `--since 20261211`.
- **More than one wearer**, and more than two evenings.
- **False fires in ordinary use.** The captures are cued and still.
- **The firmware's own `read`.** It is a different pipeline and uses none of this.
  `src/` was not touched.
- **Gaze.** Still unfitted; nothing here changes it.

## Running the tools with nothing plugged in

```bash
cd software/firmware/bc_eye
.venv/bin/python3 tools/fake_board.py ../../../data/capture/eyecal-20261204-014923.csv
# it prints a device path; in another shell:
BCEYE_PORT=/dev/ttys00X .venv/bin/python3 tools/sim.py 120 --json
```

`sim.py`, `seat.py` and `calibrate.py` all honour `BCEYE_PORT`. `sim.py` speaks through
`say`; put a do-nothing `say` first on `PATH` if that is not wanted. Logs from such a run
land in `data/capture/` like any other, so delete them afterwards.

## First time on a head

In this order, because each one tells you whether the next is worth doing:

1. `tools/calibrate.py --read`. Does the board hold a saved set or compiled defaults?
2. `tools/seat.py`. Does it find both forehead channels, a believable blink count, and a
   size near 321 uV? This is also the first look at the mastoid reference.
3. `tools/calibrate.py --fit-only`. Fits the captures on record together and offers to
   write 350 / 80 / 125. No recording. Say no if step 2 called it a new seat.
4. `tools/sim.py`. The first line says which thresholds it is on; the `seat` line fills
   in at twenty seconds. Then close your eyes as usual.
5. Take it off, put it back on, and do 2 and 4 again **without** calibrating. That is the
   thing this was built for.

To go back: `git diff -- software/firmware/bc_eye/tools` is the whole change,
`calibrate.py --newest-only` is the old fit, and the three old closure numbers are
300 / 200 / 185.
