# BC-EYE firmware

Firmware for the Tarot Crown's own board (BC-EYE: nRF52840, 45 x 35 mm). The crown measures
the wearer's EEG at rest, measures it again with their eyes closed, and turns the change into
a tarot card. It shows the card on an e-ink panel, moves the wings and the third eye with
servos, and lights the stone for the card's suit.

It reads brain-wave *bands* (calm, busy, drowsy). It does not read thoughts.

## Building and flashing

PlatformIO, from this folder:

```bash
pio run                      # bc_eye_debug, the default
pio run -e bc_eye            # the worn build
python3 tools/flash.py       # build, upload over the UF2 bootloader, then check the result
```

| Build | What it is |
| --- | --- |
| `bc_eye_debug` | The bench build. USB console; a reading starts when `read` is typed. Type `?` for the commands. |
| `bc_eye` | The worn build. No USB; it starts a reading by itself after boot, then again after each card. |

**Flashing `bc_eye` turns USB off**, and the board has no reset button. The next upload needs
the bootloader: with USB in, short `J18` pin 5 to pin 6 twice within half a second.
[REFERENCE.md, "Flashing"](REFERENCE.md#flashing) has the details.

## How the code is laid out

Start with [`src/main.cpp`](src/main.cpp). Its opening comment is the map of the rest.

| Where | What |
| --- | --- |
| `src/main.cpp` | Boot order, the state machine, the main loop |
| `src/crown_state.h` | The states, and what each one allows (no servos while measuring) |
| `src/config.h` | Every tunable number. Those marked `BENCH` are first guesses still to be measured |
| `src/reading/` | What happens inside each state of a reading |
| `src/power/` | The 5 V supply watchdog and the actuator power rail |
| `src/mechanism/` | Servos and stones (`actuators`), and the servo driver chip's safe start-up (`pca9685`) |
| `src/sensors/` | The EEG front end's settings (`eeg`) and head movement (`imu`) |
| `src/display/` | The e-ink panel and drawing the card |
| `src/console/` | The bench console (debug build only) |
| `lib/` | Our own libraries: the EEG driver (`ads1299`), the signal processing (`crown_dsp`), card drawing, the panel class, logging, servos on nRF pins |
| `tools/` | Laptop scripts: flashing, pin-map and parameter generators, calibration and bench tools |
| `test/host/` | Checks that run on a laptop |

The state machine:

```
IDLE -> CONTACT -> BASELINE -> READING -> REVEAL -> IDLE
                                                    FAULT (supply failed: servos off until power-cycled)
```

The servos and stones are switched off for the whole of CONTACT, BASELINE and READING, so
that they cannot add noise to the EEG.

## Testing

* `test/host`: four checks, compiled from the real source.
  * `wings_check` and `eye_check` test the servo limits and the order things move in.
    These two run from this folder alone.
  * `card_check` renders all 78 cards. `make cards` then compares them with the card art.
  * `dsp_check` runs the signal processing on a recording.

  The card art and the recordings are in the full repository (see below).
* `tools/check_dsp.py` compares `lib/crown_dsp` with the team's Python version of the same
  pipeline over the EEG recordings. Both of those live in the full repository (below).

## Outside this folder

This folder is the firmware from the team's full repository. Comments that name a path
starting `software/`, `hardware/`, `graphics/`, `data/` or `config.yaml` mean a file
there. Examples are the Python reference pipeline, the pin allocation, the card art and the
recordings.

The build does not need any of them. Three pre-build checks compare the generated headers
against their sources in the full repository. A copy of this folder on its own skips those
checks and says so.

## More

* [CREDITS.md](CREDITS.md): the libraries, data sheets and published algorithms used, and
  how AI was used.
* [REFERENCE.md](REFERENCE.md): the long reference. It covers calibration, wing and eye
  assembly, and the dated bench log of what was found on the hardware and why things are
  the way they are.
