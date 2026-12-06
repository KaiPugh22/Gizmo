# Tarot Crown — EEG reader (phase 1)

Reads a **Muse 2** headset on **macOS**, turns the signal into brain-state features
relative to the wearer's own baseline, and picks a tarot card from them.

> The crown measures electrical activity at the scalp and maps it to a card. It reports
> states like calm, busy or drowsy. **It does not read thoughts.** Keep any user-facing
> copy on the crown honest about that.

---

## Layout

```
software/   firmware/    bc_eye (the board), crown_test, swd_flasher
            crown/       the reading app - the package this repo installs
            utilities/   calibration: the cue_* recorders and score_* scorers
            tests/
hardware/   cad/         the script-driven parts: master, headband, pendant,
                         beads, ear_cap, ear_dock
            electronics/ netlists, BOM, KiCad project under pcb/
            cnc/         milling programs (block1)
            print/       3D print plates and profiles
data/       recordings/  EEG sessions
            capture/     eye-calibration captures and their analysis
graphics/   cards/       the 78-card deck and its generators (was art/)
            engravings/  depth maps for the engraved covers
```

The Carvera Z1's own tool library and machine setup are **not** here: they live
in the `opencamlib-cam` skill, since they apply to every job on that machine.

---

## Setup

```bash
uv venv --python 3.12 --managed-python
uv pip install -e .
```

If the project sits in an iCloud-synced folder (as it does on the development Mac), keep the
environment outside it and run `~/.local/share/crown-venv/bin/python -m crown ...` instead of
`uv run`: see "The iCloud note" in MUSE_TEST.md.

Optional live plotting (pulls in Qt):

```bash
uv pip install -e '.[plot]'
```

Check the install:

```bash
uv run python -m crown doctor
```

No headset yet? The whole pipeline runs against a simulated one:

```bash
uv run python -m crown session --source synthetic
```

### `crown check` — the preflight

One command answers "can I take a reading right now?", in the order that finds problems fastest:

| Stage | Catches |
|---|---|
| **Environment** | the launching app can't use Bluetooth; no address pinned in `config.yaml` |
| **Bluetooth** | the radio itself, probed **in a child process** so a macOS permission kill (SIGABRT, uncatchable) is survived and *reported* instead of killing the CLI |
| **Muse** | headset asleep, out of range, held by another app, or a changed address |
| **Connection** | connects, then confirms samples actually arrive at the nominal rate, and whether motion and PPG streams are present |
| **Contact** | whether it is genuinely wearable-ready, with a per-electrode verdict |

The contact stage names the *specific* problem rather than saying "bad signal" — drift, muscle
tension, a single dead electrode, or not being worn at all — with the fix for each. Thresholds
are calibrated against real Muse 2 recordings (unworn: 961–2987 µV p-p; drifting: delta 336–575 %
of the 4–40 Hz band; tense: gamma 11–24 %; worn well: 56–75 µV p-p, 66 % of windows clean).

`--watch` re-checks on a loop so you can adjust and watch it change. Exit codes: **0** ready,
**1** not ready but fixable, **2** cannot connect, **3** environment or permission problem — so
it can gate a script on the day.

### Keeping the headset awake

A Muse powers itself down when nothing is connected to it, which makes "put it on, adjust it,
then start" a race. `record --wait-quality` connects first and **holds the link open** while you
adjust — the live connection is what keeps the headset awake — and only starts the clock once all
four channels hold GOOD/FAIR for `session.quality_settle_s`. Press Enter to start anyway.
Add `--cue` for eyes-open/eyes-closed prompts timed against the recording itself, and `--say` to
have them spoken aloud (useful when the wearer's eyes are shut). `session` already works this way,
since its contact-check phase holds the same connection.

Connecting also retries three times with a release in between: `BOARD_NOT_READY_ERROR` on the
first attempt is normal for a Muse BLE link.

### macOS Bluetooth — run BLE commands from Terminal.app or iTerm

macOS attributes Bluetooth access to **the app that launched Python**, not to Python. That
app's `Info.plist` must carry `NSBluetoothAlwaysUsageDescription`. Terminal.app and iTerm do;
many editor terminals, task runners and agent shells do not — and when they do not, macOS does
not return an error, it **kills the process immediately** with `SIGABRT` / `Abort trap: 6` the
moment Bluetooth is touched. No Python traceback, no message. This applies equally to
`crown scan` (bleak) and `crown stream` (BrainFlow), because both go through CoreBluetooth.

So: **open Terminal.app or iTerm, `cd` here, and run BLE commands there.** The first run shows
a "Terminal would like to use Bluetooth" prompt — approve it. You can check or change it later
under *System Settings → Privacy & Security → Bluetooth*.

Everything that does not touch Bluetooth (`replay`, `--source synthetic`, `--source osc`,
`alpha-test` on a replay) runs anywhere.

Find your headset and its address:

```bash
uv run python -m crown scan
```

On macOS this prints a CoreBluetooth UUID rather than a MAC. Either paste it into
`config.yaml` as `source.muse.mac_address`, put the device name in
`source.muse.serial_number`, or leave both blank to connect to the first Muse found.

---

## Why BrainFlow

| Option | Verdict |
|---|---|
| **BrainFlow** (chosen) | Native CoreBluetooth on macOS 10.15+, one `pip install`, no extra daemon. One `BoardShim` API covers Muse 2, Muse S and — later — a custom board, so the source swap is a new file, not a rewrite. |
| muse-lsl | Works, but needs `liblsl` installed separately plus a second streaming process, and it has been the flakier of the two on recent macOS. Kept as a fallback route only. |
| Mind Monitor → OSC | Implemented as `MindMonitorOSCSource`. Needs the paid phone app and wifi, and the raw EEG arrives without device timestamps. Good insurance if BLE misbehaves in the exhibition space. |
| Replay | Implemented. Develop with no headset at all. |

The Muse 2 gives 4 EEG channels — **TP9, AF7, AF8, TP10**, reference at Fpz — at 256 Hz,
plus PPG (heart rate) and accelerometer/gyroscope. BrainFlow exposes those as three
presets; `MuseSource` merges them into one timestamped stream format.

---

## Commands

Run these **from the project root**:

```bash
uv run python -m crown doctor                     # check install + config
uv run python -m crown check                      # preflight: connected? worn? ready?
uv run python -m crown check --watch              # ...and keep re-checking while you adjust
uv run python -m crown scan                       # find a Muse over BLE
uv run python -m crown stream                     # live quality + band powers
uv run python -m crown record --seconds 60        # raw data -> data/recordings/<stamp>-record/
uv run python -m crown record --seconds 60 --wait-quality --cue --say
uv run python -m crown replay data/recordings/<dir>    # same pipeline, no headset
uv run python -m crown plot                       # live raw EEG + band powers (needs Qt)
uv run python -m crown blinks                     # live blink detector
uv run python -m crown blinks --calibrate --say   # measure your own blinks (does not tune the seal)
uv run python -m crown eye                        # on-screen eye: blinks and glances with you (needs Qt)
uv run python -m crown eye --record eyetest       # ...and log what it did (eye.csv) beside the signal
uv run python -m crown alpha-test --cycles 3      # validation, see below
uv run python -m crown session                    # baseline -> reading -> seal -> card
```

There is also a `crown` console script (`uv run crown stream`, or `.venv/bin/crown stream`).
It depends on the editable install putting the project on `sys.path` via a `.pth` file — and
**this Mac's Python silently ignores those**, so the script only resolves when the current
directory happens to be the project root. If you see
`ModuleNotFoundError: No module named 'crown'`, use the `python -m crown` form above; it needs
no install step and always runs the current source. (`uv pip install .` — without `-e` — also
makes the `crown` command work from anywhere, at the cost of reinstalling after every edit.)

Every command takes `--source muse|osc|replay|synthetic`, `--config path.yaml` and
`--no-osc`. `--source synthetic` is a fake headset (pink noise, alternating alpha,
blinks, double blinks after ~45 s so a reading can seal, a pulse) so the whole pipeline — including the card mapping — runs with no
hardware:

```bash
uv run python -m crown session --source synthetic
```

---

## Architecture

```
software/crown/
  types.py          Chunk, WindowFeatures, Event, ChannelQuality — the common format
  config.py         typed config, loaded from config.yaml
  sources/          base.Source (the swappable interface)
                    muse.py          Muse 2/S over native BLE via BrainFlow
                    mind_monitor.py  Mind Monitor app over OSC (fallback)
                    replay.py        play a recording back
                    synthetic.py     fake headset for development
                    -> ADS1299Source goes here later; nothing downstream changes
  processing/       filters.py   50 Hz notch + 1–40 Hz band-pass (zero-phase)
                    bands.py     Welch PSD -> absolute and relative band power
                    blinks.py    blink and double-blink (seal) detection, forehead minus ear
                    glance.py    which way the eyes just moved (the Muse shows no held gaze)
                    artefacts.py marks windows holding a blink or a jaw clench; clench events
                    eog.py       gaze from AF8-AF7 (failed its go/no-go on the Muse)
                    quality.py   per-channel contact score
                    pipeline.py  ring buffer, 2 s window, 0.25 s hop
  state/            baseline.py  20–30 s per wearer; median + MAD of log power
                    features.py  everything as dB change from that baseline
  cards/            deck.py      78 cards
                    mapping.py   features -> suit, rank, upright/reversed
  outputs/          osc.py console.py recorder.py plot.py
                    eye.py       the on-screen eye: blinks (as deep as the blink) and glances
  runner.py         source -> pipeline -> outputs loop
  session.py        the five-phase reading flow
  alpha_test.py     the validation test
config.yaml         ports, thresholds, band edges, mapping weights
```

### Adding the ADS1299 board later

Subclass `crown.sources.base.Source`, implement `open`, `close`, `read`,
`eeg_channels` and `eeg_sample_rate`, yield `Chunk(kind="eeg", ...)` in microvolts,
and register it in `software/crown/sources/__init__.py:make_source`. Nothing in
`processing/`, `state/`, `cards/` or `outputs/` needs to change.

---

## Processing

- **Filters** — 50 Hz notch (UK mains, `iirnotch`, Q 30) then a 4th-order Butterworth
  1–40 Hz band-pass. Applied zero-phase (`sosfiltfilt`) over a window padded by 1 s on
  each side, which is then discarded — so there is no streaming filter state to drift.
- **Band powers** — Welch PSD over a 2 s sliding window, hop 0.25 s (4 updates/s).
  delta 1–4, theta 4–8, alpha 8–13, beta 13–30, gamma 30–40 Hz. Absolute (µV²) and
  relative, per channel and averaged.
- **Relative power is a share of 4–40 Hz, not 1–40 Hz.** Delta is excluded from the
  denominator because on dry electrodes it is dominated by ocular drift. Measured on a
  real eyes-closed test: alpha rose **+3.4 dB** but delta rose **+4.9 dB** at the same
  time, so alpha's share of 1–40 Hz moved +2 % (p = 0.83) while its share of 4–40 Hz
  moved +26 % (p = 0.0002). Delta's own share is still reported and may exceed 100 % —
  a high value is a useful warning that the contact is drifting.
- **Gamma is recorded and displayed but never votes on a card** — on a dry-electrode
  Muse it is mostly muscle.
- **Artefacts** — a window is excluded from the band-power averages if it holds a blink
  (an AF7/AF8 excursion over the larger of 75 µV and 4×MAD) or a jaw clench (20–40 Hz
  power on TP9/TP10 over 4× a rolling median; every window of the episode, not only the
  first, up to 5 s - longer is taken as a new level and re-baselined). Blink *events* come
  from `software/crown/processing/blinks.py` (see Blink detection).
  Clench events are sent over OSC but do not seal a reading. **The clench is not
  validated on the Muse:** no cued clench has been recorded, and none of the 11 clench
  events in the recordings to 2026-10-23 is confirmed as a clench (head movement, one
  loose ear sensor, or steps at the shared Fpz reference, which TP9/TP10 see because
  they are referenced to it). See MUSE_TEST.md.
- **Quality** — per channel: RMS in a plausible range, 50 Hz power as a fraction of
  1–45 Hz, and a railing check, combined into 0–1 and shown as GOOD / FAIR / POOR / OFF.
- **Baseline** — 20–30 s per wearer. Stores median and MAD of log₁₀ power per band per
  channel; every downstream feature is a dB change and a robust z against it.

## Reading session flow

1. **Contact** — waits until at least half the windows over 8 s are usable (clean enough
   for the baseline, every channel GOOD/FAIR); gives up after 180 s.
2. **Baseline** — 25 s, eyes open, still.
3. **Reading** — up to 45 s, eyes closed, still. Recording only; the crown's radio,
   LEDs and audio are expected to be quiet during this phase. From 30 s the wearer can
   seal early: open the eyes and double-blink. An earlier double blink is reported as
   too early and ignored.
4. **Seal** — if the reading was not sealed early, a further 30 s in which a double blink
   seals it, then it seals by timeout. (A held long blink was tried first; on the Muse
   the closure itself is invisible. The jaw clench is switched off as a seal until it
   has been validated — see MUSE_TEST.md.)
5. **Card** — features are computed and the card is chosen, printed and sent over OSC.

## Card mapping

| Element | Driven by |
|---|---|
| **Cups** | alpha up vs baseline — calm |
| **Swords** | beta up — busy mind |
| **Pentacles** | theta up — grounded, drowsy |
| *(all three measured as a change in the band's **share** of 4–40 Hz, not its absolute power, so the suit does not swing on the whole signal simply getting quieter or louder between baseline and reading)* | |
| **Wands** | movement and arousal up — accelerometer and heart rate, both measured as a change from the baseline phase, so sitting still scores *against* Wands rather than for it |
| **Rank** (Ace…King) | how stable the dominant state was across the reading |
| **Reversed** | instability above `cards.reversed_instability`, **or** movement above `cards.reversed_movement_g` |
| **Major Arcana** | a rare outcome: a strong *and* sustained state (≥4 dB, stability ≥0.75), then a configurable probability |

The four suit scores are put through a softmax at `cards.softmax_temperature` (0.8), so the
strongest suit usually wins but not always; set the temperature to `0` to make the suit follow
the measurement strictly, or raise it for more drift. The RNG is seeded from the reading's own numbers (`blake2b` over the band
changes, stability, movement and window count), so two people in a similar state do not
reliably draw the same card, and any given recording always replays to the same card.
Every weight, threshold and band edge lives in `config.yaml`.

### Saying only what was measured

A card is always drawn, but the explanation only claims a brain state when there was one.
The winning suit must clear `cards.min_effect_db` **and** lead the runner-up by
`cards.min_margin_db` (both 0.5 dB, roughly 2× the per-band noise floor measured on real
readings). Three outcomes:

- **A real effect** — `alpha up - a calm, settled state (+3.4 dB vs your baseline) chose the suit`
- **A narrow call** — `Nothing moved much this reading: Pentacles led on +0.14 dB, only 0.14 dB
  clear of the next suit, inside theta's own 0.8 dB window-to-window swing. A narrow call, not a
  measured state`
- **The shuffle overrode the measurement** — `The measurement favoured Pentacles (+0.14 dB); the
  seeded shuffle drew Swords (-0.67 dB) instead, so the suit is chance, not evidence`

Two numbers go out with every card and into `session.json`: `margin_db` (how far the winning suit
led — the evidence) and `draw_probability` (the chance the seeded shuffle had of drawing it — how
lucky the draw was). Set both floors to `0` for the old, always-assertive phrasing.

The band named as `stability_band` is the leading band that actually **carries a suit** (theta,
alpha or beta). Delta is measured, displayed and recorded, but the brief maps no suit to it and on
dry electrodes it is mostly drift and eye movement, so it is never credited with the card.

---

## Blink detection

Blink events — the on-screen eye, `/crown/event/blink`, and the double-blink seal — come from
`software/crown/processing/blinks.py` (`BlinkStream`). The per-channel AF7/AF8 detector in `artefacts.py`
only marks analysis windows.

**Forehead minus ear, on each side.** Every Muse channel is referenced to Fpz on the forehead,
and where a blink shows depends on how that electrode sits: on 2026-09-24 blinks appeared on the
forehead pair (+70–90 µV) with the ears flat; on 2026-10-21/23 on the ear pair (about −300 µV)
with the forehead nearly flat. The detector works on AF7−TP9 and AF8−TP10, in which Fpz cancels
exactly, so both look the same. All four sensors therefore need contact. Both sides must agree:

| Test | Rejects |
|---|---|
| the mean of the two sides over max(40 µV, 4 × its tracked noise); each side positive and over max(20 µV, 3 × its own noise) | one noisy electrode, wrong polarity |
| symmetry ≥ 0.5 (smaller / larger side) | one side doing the work |
| left/right correlation ≥ 0.85 across the deflection | single-electrode pops, one-sided disturbances |
| amplitude ≤ 600 µV, duration ≤ 1.2 s | railing, slow drifts |
| head rotation ≤ 25 °/s (gyro, when fed) | head movement |
| a weaker event < 0.6 s after a blink, < 0.6 × its size | the rebound after a long blink |

Detection uses its own 0.3–12 Hz band (the 1 Hz high-pass of the analysis path sharpens a blink
and destroys its shape), with noise tracked over 30 s.

**Streaming.** The signal is judged once, in 0.05 s steps on an absolute time grid, each step from
the 4 s of signal ending 0.5 s after it. A blink is therefore reported about 0.55–0.6 s after it
happens (up to ~0.8 s). The result does not depend on how the signal arrives in chunks, nor - after
the first ~35 s, while the 30 s noise estimate fills - on when the stream started, provided the gyro
is no more than 1.5 s behind the EEG (`software/tests/test_blinks_reference_free.py`,
`software/tests/test_stream_on_recordings.py`).

**The seal** is a double blink: two blinks 0.25–0.6 s apart, the smaller at least half the larger.

**Measured** (one wearer, one headset; details in MUSE_TEST.md): 10 of 11 cued single blinks (the
previous detector found 0); 13 of 14 cued double blinks sealed, 7 of 7 after an eyes-closed stretch;
no seal in 3.2 min of eyes-closed data without gestures. A held closure is invisible on the Muse;
only the re-opening shows. Small eye movements under closed lids are detected as small blinks
(41–127 µV against 239–419 µV for deliberate ones). A blink with a sideways glance on top can fail
the shape test: the one missed seal.

`crown blinks` shows detection live.

### Calibrating per wearer

```bash
uv run python -m crown blinks --calibrate --say
```

Prompts for deliberate blinks and measures your own amplitude, duration, left/right correlation
and symmetry. It suggests `artefacts.blink.threshold_uv`, which only decides which analysis windows
are marked as holding a blink; nothing it prints changes the seal. It refuses on fewer than 4
blinks, and warns if the two sides disagree in shape for most blinks — check all four sensors.

## OSC address map

Sent to `outputs.osc.host:port` (default `127.0.0.1:9000`).

| Address | Arguments |
|---|---|
| `/crown/band/<name>` | `mean_relative`, `mean_absolute_uV2`, then one relative value per channel (TP9, AF7, AF8, TP10). `<name>` ∈ delta, theta, alpha, beta, gamma |
| `/crown/bands` | mean relative power for every band, in config order |
| `/crown/quality` | `overall_0_1`, then per channel: `name`, `score_0_1`, `rms_uV`, `line_noise_ratio`, `railed_0_1` |
| `/crown/event/blink` | `t`, `magnitude_uV`, `duration_s`, `channel` (`""` from the forehead-minus-ear detector) — `t` is **seconds since the command started**, not a unix timestamp: OSC floats are 32-bit and cannot hold one. Absolute times are in the CSVs. Blink events are sent about 0.55–0.6 s after the blink, up to ~0.8 s (the detector judges each stretch once, when it has settled). |
| `/crown/event/long_blink` | as above |
| `/crown/event/double_blink` | `t` (of the second blink), mean `magnitude_uV`, gap between the blinks in s, `""` |
| `/crown/event/clench` | `t` (as above), `ratio_vs_reference`, `0.0`, `""` |
| `/crown/phase` | `name` (quality, baseline, reading, seal), `seconds_remaining` |
| `/crown/state` | `stability_band` (the leading *suit-carrying* band — theta, alpha or beta; never delta), then `delta_dB`, `theta_dB`, `alpha_dB`, `beta_dB` as **share** changes vs baseline (the numbers that pick the suit), `stability_0_1`, `movement_g`, `heart_rate_bpm` |
| `/crown/card` | `name`, `arcana`, `suit`, `rank`, `rank_index`, `reversed_0_1`, `explanation`, `draw_probability_0_1`, `margin_dB` |

Band powers and quality go out at the hop rate (4/s); events fire as they happen.

---

## Recording format

`python -m crown record` writes a directory:

```
eeg.csv      t, TP9, AF7, AF8, TP10          (µV, unix seconds)
imu.csv      t, accel_x..z, gyro_x..z
ppg.csv      t, ppg0, ppg1, ppg2
bands.csv    t, accepted, reject_reason, quality, abs_*, rel_*, q_<channel>
events.csv   t, kind, magnitude, duration, channel
session.json channels, sample rate, counts, and for a session: baseline, features, card
```

`python -m crown replay <dir>` feeds `eeg.csv`, `imu.csv` and `ppg.csv` back through the identical
pipeline at the original pace.

---

## Validation: the eyes-closed alpha test

```bash
uv run python -m crown alpha-test --cycles 3 --block 10
```

Alternates 10 s eyes open / 10 s eyes closed, discards the first 2 s of each block,
and compares relative alpha. It reports per-channel change, the TP9/TP10 mean, the
absolute change in dB and a Welch t-test, and **passes** when posterior alpha rises by
more than 20 % with p < 0.05. Exit code 0 on pass, 2 on fail — so it can gate a build.

Verified on hardware (Muse-F206, 30 s eyes open / 30 s eyes closed, replayed through the
pipeline): posterior alpha **20.6 % → 25.8 % (+25.0 %), +2.5 dB absolute, p = 8.4e-7**.

If it fails: reseat the headset, clean the sensors, sit still, dim the lights, and
check `python -m crown stream` shows GOOD on all four channels first.

---

## Milestone status

| # | Acceptance test | Command |
|---|---|---|
| 1 | Connect and print live samples from all channels ✅ *verified on a Muse 2* | `python -m crown stream` |
| 2 | Record 60 s, replay with no headset ✅ *verified on real data* | `python -m crown record --seconds 60` → `python -m crown replay <dir>` |
| 3 | Live plot of raw EEG and band powers | `python -m crown plot` (see the Qt note below) |
| 4 | Eyes-closed alpha test ✅ *+25.0 %, p = 8.4e-7 on a Muse 2* | `python -m crown alpha-test` |
| 5 | Band powers, blink and clench events over OSC | any command (OSC on by default) |
| 6 | Baseline + full session flow + card | `python -m crown session` |

### A note on the live plot

The plot is written against pyqtgraph and works on a replay as well as a headset
(`python -m crown plot --source replay data/recordings/<dir>`). It is the one milestone that
could not be run here: on this Mac PyQt6 installs and its libraries load, but Qt refuses to
enumerate its own platform plugins and exits with *"could not find the Qt platform plugin"*.
`software/crown/outputs/plot.py` already points Qt at the plugin directory inside the wheel, which
fixes the common uv-managed-Python case. If it still fails, run it from Terminal.app; if Qt
stays stubborn, `python -m crown stream` gives the same numbers in the terminal with no Qt
involved.

## Out of scope here

Crown firmware (Nordic, e-ink, LEDs, audio) and the ADS1299 board itself — only the
source interface is prepared for it.
