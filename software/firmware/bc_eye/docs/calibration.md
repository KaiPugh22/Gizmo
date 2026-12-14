# Calibration

## What this is for

The crown runs off a power bank. Whatever BC-EYE needs in order to tell a blink from an
eye closure has to be in its own flash before the laptop goes away.

That matters more than it sounds, because **almost none of these numbers are properties of
the hardware.** They are properties of where the electrodes sit. The record from
2026-12-03/04 is unambiguous: the same board, moved from a strip of elastic onto the
proper headband, needed a different blink band (2–8 Hz became 3–10), a different threshold
multiple (6.0 became 3.5), and a different primary forehead channel (CH1 became CH2).
Nothing about the board changed. Only the placement did.

So they cannot be compiled in and forgotten. They live in a small struct in flash, and
`src/calibration.h` holds the defaults only as a starting point for a board that has
never been calibrated.

**Corrected 2026-12-14.** That record compared one capture's fit with another's, and a
one-capture fit turns out to be the unstable thing, not the placement: fitted on every
capture together, one closure set holds on a seat it never saw. So the crown coming off
and going back on needs a twenty-second check, not this. [`seat-check.md`](seat-check.md)
has the numbers, the check, and what changed in the tools.

## Running it

Double-click **BC-EYE** in Launchpad. Its calibration section records and fits, then shows
you the scores and a field-by-field diff in a sheet — **nothing reaches the board until you
click "Write to board"**. That split is also available from the command line as
`--fit-to <file>` and `--apply-from <file>`.

For the Terminal version, double-click **BC-EYE Calibrate**, or:

```bash
cd software/firmware/bc_eye
.venv/bin/python3 tools/calibrate.py
```

It takes about four minutes and does the whole thing: finds the board, checks the
electrodes are making contact, records two captures, fits the thresholds, shows you what
would change, and writes them to flash after you confirm.

**When to run it.** Not every time the crown comes off. After putting it back on, run
`tools/seat.py` (twenty seconds, no cues) or just start `sim.py`, which does the same
check in its first twenty seconds. Run this when that says the seat is new, after a
hardware change, or when a webcam capture is wanted for the blink fit. Every closure
capture it records is kept and fitted together with the ones before it. The saved set
survives a power cycle, a firmware update and a reflash: the blob lives above the
application, and `tools/flash.py` checks it is still there and says so. See
[`docs/flashing.md`](flashing.md).

The one thing that *will* drop it is a change to the `Calibration` struct layout or a
bumped `CAL_VERSION`, which is deliberate — a blob from a different layout is ignored
rather than misread. The flash tool warns when a board that had a saved set comes back on
compiled defaults.

| flag | what it does |
| --- | --- |
| `--quick` | 3 reps and 40 s of camera instead of 5 and 60. Less evidence, faster. |
| `--no-camera` | Closure only. Blinks are **not** fitted — there is no ground truth without the webcam. |
| `--fit-only` | Re-fit the captures in `data/capture/`, record nothing. |
| `--newest-only` | Fit the newest closure capture alone, as it did before 2026-12-14. |
| `--since 20261211` | Leave closure captures older than that date out of the fit. |
| `--read` | Print what the board currently holds and stop. |
| `--reset` | Put the board back on the compiled defaults and delete the saved set. |
| `--yes` | Do not ask before writing. |

The app bundle is generated, not committed, because it has to carry absolute paths to this
checkout and its virtualenv. Rebuild it after moving the project:

```bash
tools/make_app.sh
```

## On the board

```
tune                        print every field as "name value"
tune <key>                  print one
tune <key> <value>          set it live, range-checked, NOT saved
tune save                   write the live set to flash
tune reset                  back to compiled defaults, delete the saved set
reboot                      restart, to check a saved set actually survives
```

`tune` without arguments prints in the same `name value` form the host app parses, so
there is one format and not two to keep in step. Note `cal` is a **different** command —
that one suggests a compile-time constant for the supply divider.

A set is held live until `tune save`, so a bad experiment is one power cycle from being
undone.

### What is stored

A 64-byte blob at `/cal.bin` on the internal LittleFS, carrying a magic, a version, the
struct size and an additive checksum. If any of those fail to match, the compiled defaults
are used and the console says which check failed. Zeros here are not neutral — a zero
threshold fires constantly, a zero leak freezes the gaze position for ever — so a blank or
half-erased page must not be read as a struct full of zeros.

Bump `CAL_VERSION` in `src/calibration.h` whenever a field is added, removed or
reinterpreted. A blob from a different version is ignored rather than misread, because the
fields are floats and a shifted layout would load silently wrong numbers.

## The fields, and how each is measured

### Closure — `eyes_*`

Fitted from `capture/eyecal-*.csv`: alternating 12 s OPEN / 12 s CLOSED blocks, labelled
by the voice cue the wearer was following. That cue is the only honest ground truth for a
closure — nothing a camera sees separates "closed for 2 s" from "closed for 6 s" as
cleanly as the instruction the person was obeying.

The detector looks for Bell's phenomenon: on closing, the eyeball rolls up, which puts a
**sustained DC step** on the frontal electrodes. Three gates in order — an edge, then a
plateau, then a quiet test:

- `eyes_rise_uv` / `eyes_rise_max_uv` — the step that arms a candidate. The upper bound
  matters: above it, the thing that moved was a knocked electrode, not an eye.
- `eyes_plateau_uv` — the elevation that must **hold** for the whole hold, judged on the
  median across it.
- `eyes_quiet_uv` — a ceiling on peak-to-peak during the hold, as a mean over it, and
  floor-relative so a noisy session raises it rather than failing outright.
- `eyes_hold_s` — how long the plateau must last. **This is a choice, not a measurement:**
  3 s, picked after trying 5 and 2. The fitter does not optimise it; it tries 3 s first
  and only reaches for another value if 3 s cannot catch a closure at all, and says so
  when it does.

Every gate that judges a noisy statistic is an **aggregate over the hold, never
per-chunk**. Per-chunk versions of both the plateau and the quiet test each cost real
closures before being fixed, because closing your eyes is itself a movement transient and
electrode drift dips constantly. `README.md` has the measured comparison.

The fitter grid-searches these, then takes the **middle of the whole region that scores
best** rather than the first winner it finds. A single winner off a coarse grid usually
sits on an edge of the region that works, and an edge is the one place a placement that
drifts overnight will fall off. On the 2026-12-04 headband capture, 60 settings tied at
5/5 caught with 0 false; the middle of those is rise 300 / plateau 200 / quiet 185.

Since 2026-12-14 the search runs over **every capture on record together**, at five
alignments of the half-second grid, with mains taken out of the signal first. That
gives rise 350 / plateau 80 / quiet 125. [`seat-check.md`](seat-check.md), "One fit for
every seat", has the procedure, its two guards, and why the plateau came down.

It scores a miss and a false fire differently, and the weighting is a judgement worth
stating: a miss costs the wearer another 10 s attempt, a false fire draws a card nobody
asked for. Falses are weighted twice as heavily.

### `frontal_primary`

Which forehead channel leads — 0 for CH1 (AF7), 1 for CH2 (AF8). Chosen by whichever
scores better on the same labelled capture.

Averaging the two is **worse**, not better: measured correlation 0.6622, and on two of the
blocks the step went in opposite signs on the two channels. The firmware still switches
between them at runtime with hysteresis if the primary goes bad, but it uses one at a
time.

Since 2026-12-14 this field is a starting point. The seat check picks the leading channel
for each seat from what it measures: [`seat-check.md`](seat-check.md).

### Blinks — `blink_*`

Fitted from `capture/gazecal-*.csv`, which is webcam-aligned and carries eye aspect ratio
frame by frame. Blinks are fitted **here and not from the eyecal blocks**, and the reason
is a mistake worth not repeating: "blink normally for 15 s" is not a per-blink label, and
scoring against an assumed rate is exactly how K=6.0 got chosen — it was judged against a
textbook 10–25/min when the real rate was 32. With K=6.0 the detector caught about 40% of
them.

- `blink_band_lo_hz` / `blink_band_hi_hz` — the band a blink transient lives in. Causal
  Butterworth, filter state carried across chunks. A zero-phase `filtfilt` here would
  flatter the result by using the future.
- `blink_k` — threshold as a multiple of a rolling median of band amplitude. Relative, not
  absolute, so it tracks contact quality.
- `blink_refractory_s` — one blink is about 300 ms. Without this the detector counts the
  closing and the opening as two. The camera-truth detector needs its own refractory
  period for the same reason: without it, it reported 46/min with 25 gaps under half a
  second.

Fitted by maximising F1 against camera-seen blinks, matched one for one.

The numbers on the board came from a fit on CH2 smoothed to the camera's 30 frames a
second, which is not what the detector runs on. From the next webcam capture on, the fit
uses the raw samples `gazecal.py` saves beside it. [`seat-check.md`](seat-check.md),
finding 5, also has why the band is less of a placement property than this page says.

### Gaze — `gaze_*`

Fitted from the same capture, against iris position normalised between the eye corners
(which makes it head-pose invariant).

**Absolute level cannot be used.** CH7 carries a half-cell offset of tens of millivolts
against a signal of a few hundred microvolts, and it wanders. Reading gaze off the level
pegged it at ±1.00 permanently. So the detector integrates level **changes** and lets the
accumulator leak:

- `gaze_step_uv` — a level change this big is a saccade, not drift. Fitted as the
  geometric midpoint between what the signal does while the camera says the eyes are still
  and what it does when the camera says they moved.
- `gaze_leak_s` — the time constant the accumulated position decays with.
- `gaze_full_uv` — accumulated position that counts as fully deflected, from the median
  sweep between the two extremes.

**These are currently unfitted.** On `gazecal-20261204-020051` the fitter refused: CH7
moved 135 µV while the eyes were still and only 17 µV when they moved. There is no
threshold that separates those, so there was nothing to fit, and the "step 60 / full 169"
an earlier version produced was an artifact of its own clamp floor rather than a
measurement. Either the canthi pair was not connected or the iris truth did not line up
with the signal. The board is still holding the hand-set 120 / 4 / 340 for these three.
Re-record with the pair confirmed connected.

## Where the code is

| file | what it does |
| --- | --- |
| `src/calibration.h` / `.cpp` | the struct, the flash blob, the field table, the defaults |
| `src/console.cpp` | `tune` and `reboot` |
| `tools/calibrate.py` | the one command: record, fit, confirm, write, read back |
| `tools/fit.py` | the replay, the grid search, the pooled fit, mains removal |
| `tools/seat.py` | the twenty-second seat check and its anchor |
| `tools/sim.py` | the live tool; reads `tune` at start, runs the seat check on its first 20 s |
| `tools/blink_capture.py` | `eyecal` — the labelled OPEN/CLOSED capture |
| `tools/gazecal.py` | the webcam-aligned capture |
| `tools/fake_board.py` | replays a capture as the board, to run all of the above unplugged |
| `tools/make_app.sh`, `tools/mac_app/` | builds the clickable app |
| `data/capture/` | every capture, and `seat-anchor.json` |

## One thing to keep in step

`tools/fit.py` contains a **second copy** of the closure state machine that lives in
`tools/sim.py`. That is deliberate — sim.py's detector sits inside its main loop around a
serial read, and lifting it out would mean refactoring the one tool that currently works
on the bench — but it is a real hazard. **If you change the detector in one, change it in
the other.**

What both read is now one function, `fit.demains`, and the two can be compared directly:
run `sim.py` against `tools/fake_board.py` and its log's `med` and `p2p` columns should
match `fit.chunk_stats` on the same capture. On 2026-12-14 they did, to the log's
rounding. Their release rules still differ, so the replay can fire twice inside one long
closure where the live tool fires once.

The firmware's own pipeline in `src/reading.cpp` has additionally diverged from both and
does not yet read `g_cal`. Wiring it up is the next piece of work.
