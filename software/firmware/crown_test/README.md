# Crown test rig

Breadboard bring-up for the crown electronics: a classic ESP32 DevKit driving a 2.9" e-ink panel,
four MG90S servos and an AD8232 on the forehead. This rig is separate from BC-EYE, which is an nRF
board with its own map in [hardware/electronics/gpio-allocation.md](../../hardware/gpio-allocation.md).

## Flash

PlatformIO is installed with `uv tool install platformio`. Its build folder sits in
`~/.cache/crown-firmware-pio`, because `~/Documents` is iCloud-synced.

```bash
cd software/firmware/crown_test && pio run -t upload
```

Every boot centres each servo at its own full speed, because hobby servos report no position. Nothing
sweeps on its own.

## Run

```bash
cd software/firmware/crown_test && uv run test_rig.py
```

That auto-detects the port and shows a menu. Pass `--port /dev/tty.usbserial-XXXX` if it can't pick
one. Without uv, `pip install -r requirements.txt` then `python test_rig.py`.

`uv run test_rig.py --servos` sweeps each servo once. `uv run test_rig.py --record 10` records with no window and writes a CSV, a PNG and a summary.
Session CSVs go to `data/recordings/crown_test/`.

Run the laptop on battery while electrodes are on skin. The script warns if it is on mains.

If a port error says `Invalid argument`, replug the ESP's USB. It has followed charger changes on this rig.

## Servo panel

`servo_panel.py` opens a window with a slider for each servo, nudge buttons (-5, -1, +1, +5), Centre, Limp,
and per-servo limits, plus a speed slider in degrees per second (right is faster) and All centre / All limp. Use it to work out each mechanism's
range: widen the limits a few degrees at a time, note where it binds, then copy the numbers into
`SERVO_CONFIG` in `config.h`. Limits and speed set from the panel reset to `config.h` when the board reboots.

```bash
cd software/firmware/crown_test && uv run servo_panel.py
```

## Heart rate monitor

`heart_monitor.py` reads the AD8232 live: lead status, BPM, the ADC value and a rolling plot. Every run
saves a CSV to `data/recordings/crown_test/`.

```bash
cd software/firmware/crown_test && uv run heart_monitor.py
```

Add `--text` for the readout with no window, and `--seconds 30` with it to stop on its own. In the plot, `f` steps through the blink, heartbeat and raw views, and up/down zoom the fixed scale. The board has one amplifier, so it shows one trace, plus a contact strip for RA and LA. It refuses to start on mains power: unplug the charger before pads touch
skin. `--allow-mains` overrides that, for testing with no pads on anyone.

For a heartbeat, put RA below the right collarbone, LA below the left and RL on the lower right ribs.
Cable colours vary, and the printed letters can mislead. On this rig's cable, tested by pulling each lead: green is LA, yellow is RA, red is RL. Sit still, because movement and tensed
muscles swamp the signal. BPM stays at `---` until it has 4 seconds of data, 4 steady beats and good leads.
This is a bench tool, not a medical device.

## Gaze test

`gaze_test.py` speaks cues (centre, left, centre, right), records, and scores whether left and right can be
told apart. It saves a CSV and a `.cues.json`, and `--rescore FILE.csv` scores a saved run again.

```bash
cd software/firmware/crown_test && uv run gaze_test.py
```

Put LA (green) beside the outer corner of the right eye, RA (yellow) beside the outer corner of the left eye,
and RL (red) on the earlobe or mid-forehead. Move your eyes only. It refuses to start on mains power.

One amplifier means one direction at a time: this placement reads left-right, and the blink placement below
reads up-down. If the board filters out slow signals, as the Muse does, this tells you which way your eyes
just moved, not where they are now. The report's held-gaze line shows which is true on this rig.

Runs on 2026-11-02, on used pads: 18/20 with a rule chosen after seeing that run, then only 12/19 with the rule
frozen, with noise doubled. Left-right gaze is not confirmed. Held gaze stayed near the noise in both runs.

## Electrode contact tests

You do not need the ADS1299 to test electrodes. This rig and a multimeter cover
four of the five things that matter. Only impedance in ohms needs the real front end.

| what | with | what it tells you |
|---|---|---|
| the cable is the cable | DMM on ohms | which colour is which lead, and whether a crimp is dead |
| DC offset and drift | DMM on DC mV | whether a dry pair holds a baseline — what rails a gain-24 channel |
| contact quality, comparative | this rig, 50 Hz in the CSV | which pad, force or site beats which |
| contact durability | this rig, the contact strip | whether it is still on after ten minutes |
| impedance in ohms | **ADS1299 only** | the absolute number, from its AC lead-off at 31.2 Hz |

Battery power throughout, and do them on a forearm unless the test needs the real
site — skin is skin, and the forearm keeps the head out of it. `heart_monitor.py`
already refuses to start on mains.

### 0. Continuity first

DMM on ohms, one probe on the shell pin and the other on the electrode face. A few
ohms is a lead. Over about 100 Ω is a bad crimp and open is a dead one. Do every
lead on every cable and label them as you go, because the printed letters mislead:
on this rig's cable green is LA, yellow is RA, red is RL.

### 1. DC offset and drift — the one this rig cannot see

The AD8232 is AC-coupled, so it throws the half-cell potential away. That potential
is exactly what an ADS1299 at gain 24 has to live with, and dry electrodes are bad
at it — gold pins settle near −20 ± 10 mV and keep drifting, with 0.9 µV/s reported
for a good one ([eog-placement-research.md](../../hardware/eog-placement-research.md)).
A multimeter in DC millivolts is the whole test.

Two electrodes of the same kind, 5 cm apart on a forearm, meter across them:

| read | a pair worth using | a pair that will rail |
|---|---|---|
| on contact | tens of mV, either sign | hundreds |
| at 60 s | settling one way | still wandering |
| at 10 min | within a few mV of the 60 s value | still moving |
| as you move the arm | comes back to where it was | steps and stays there |

**Offset does not have to be small, it has to be stable and matched.** Two electrodes
sitting 40 mV apart that hold still are a usable pair. Two that each wander 20 mV are
not, and that wander is what a bipolar gaze channel reads as eye movement.

### 2. The 50 Hz score — contact quality, comparatively

Mains hum arrives as common mode and is rejected only as well as the two contacts
match, so its amplitude in a recording is a **match score**. Record 30 s sitting
still, then score the CSV:

```bash
cd software/firmware/crown_test && uv run heart_monitor.py --text --seconds 30
```

```bash
cd software/firmware/crown_test && uv run contact_score.py data/recordings/crown_test/crown_ecg_*.csv
```

One line per run: hum at 50 and 100 Hz in ADC counts, how much of the run each lead
read off, and how much of it was railed. The absolute counts mean nothing — the
**ranking between runs of the same length in the same room** is the measurement.
Change one thing at a time: pad geometry, spring force, site, wet against dry.

This is also the headband's `50 Hz, three ways` gate — no band, floating band, bonded
band, three 30 s runs, same room, same sitting.

### 3. Durability — the contact strip

The strip in `heart_monitor.py` is drawn per sample, blue for on and orange for off,
so a long run is a **time history** of each contact rather than a verdict. Wear it
and leave it alone:

```bash
cd software/firmware/crown_test && uv run heart_monitor.py --seconds 600
```

What the strip cannot do is grade a contact. The AD8232's lead-off threshold is set
to catch a pad that has fallen off, not one that is merely poor, so a dry contact of
a few hundred kΩ — bad for EEG — still reads blue. **Orange means gone; blue does not
mean good.** Use the 50 Hz score for good.

### 4. The tap test, while the others run

Tap the electrode, then the lead, and watch the trace. A low-impedance contact spikes
and settles at once. A high-impedance one swings a long way and takes seconds to come
back, because it is charging the amplifier's input through its own contact resistance.
Free, instant, and the quickest way to tell two pads apart.

## Pin map

All pins are in [src/pins.h](src/pins.h). Servo roles and limits are in [src/config.h](src/config.h).

| Function | GPIO | Notes |
|---|---|---|
| E-ink SCL (SPI clock) | 14 | |
| E-ink SDA (SPI MOSI) | 32 | |
| E-ink RES | 33 | |
| E-ink DC | 25 | |
| E-ink CS | GND | `-1` in code |
| E-ink BUSY | 34 | Input only |
| Servo 1 | 26 | |
| Servo 2 | 12 | Strapping pin. On "flash read err", unplug its signal, then move it to 13 |
| Servo 3 | 17 | |
| Servo 4 | 5 | |
| AD8232 OUTPUT | 39 (VN) | Input only |
| AD8232 LO+ | 18 | HIGH = electrode off |
| AD8232 LO- | 19 | HIGH = electrode off |
| AD8232 SDN | 22 | HIGH runs, LOW sleeps |

## Serial commands

115200 baud, one command per line, in any serial monitor. Each reply ends in `OK ...` or `ERR ...`.

```
HELP
STATUS
EINK TEST
SERVO <1-4> CENTER | ANGLE <deg> | JOG <+/-deg> | SWEEP | DETACH
SERVO ALL CENTER | DETACH | FULL [cycles]
SERVO <1-4> LIMITS <min> <max>
SERVO SPEED <ms per degree>
ECG START | ECG STOP
SDN ON | SDN OFF
```

Stream lines are `E,<millis>,<adc>,<lo+>,<lo->,<moving>` at 250 Hz.
Servos move 1 degree per 15 ms, one at a time, clamped to the limits in `config.h`.
`SERVO ALL FULL` is the exception: 0-180 degrees at top speed, ignoring those limits, default 5 cycles, then a
slow return to centre. Any other servo command stops it. In `test_rig.py`, send it with `r`.

## Reading the results

**E-ink.** The module is sold as SSD1680Z, but this unit's chip is JD7966x family: SSD1680 ID registers
read `FF`, and it only refreshes on this family's start-up, where `0x12` takes a data byte. The library has
the family but not this size, so [src/GxEPD2_290c_FPC7519.cpp](src/GxEPD2_290c_FPC7519.cpp) is its 2.13"
driver resized to 128x296. Every refresh takes about 33 s with heavy flashing, which is normal, and the
counter uses a full refresh too. `EINK TEST` takes about 65 s. This unit is the four-colour version: Kai
confirmed the screen and its red and yellow swatches on 2026-11-02.

**AD8232.** Loose electrodes read ADC stuck at a rail or swinging rail to rail at 50 Hz, with LO+ and LO- high or
flickering, because open leads pick up mains hum. `SDN OFF` should drop the ADC near 0.

The AD8232 reads the difference between RA and LA, so placement decides what you see. For blinks and up-down
eye movement, put LA (green) above the right eyebrow and RA (yellow) on the cheekbone below the same eye, with RL (red) on the earlobe or mid-forehead.
For left-right eye movement, use a pair either side of the head, but blinks mostly cancel there, because they
look nearly the same on both sides: see [eog-placement-research.md](../../hardware/eog-placement-research.md).
Press `f` in the plot to toggle the 50 Hz notch and 0.5-40 Hz band-pass. The band-pass flattens
slow swings, so look at those in raw.
