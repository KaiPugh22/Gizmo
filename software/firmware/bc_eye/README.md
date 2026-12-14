# The Sixth-Sense firmware

Firmware repo for the sixth-sense device as part of DE2 physical computing module.

The firmware measures the wearer's EEG at rest, then again with their eyes closed, and
these measurements are converted into a tarot card. The card is then shown on the e-ink
panel, the wings and the eye move, and the stone for the card's suit lights up.

Start with `src/main.cpp`. Its top comment maps out the rest of the code.

## What it controls

The board is BC-EYE, built around an HJ-840 module (nRF52840).

| Part | What it does | Connection | Code |
| --- | --- | --- | --- |
| **ADS1299** EEG front end (U10) | Reads the electrodes: AF7 and AF8 on the forehead (TP10 optional), referenced to the left mastoid | SPI, plus DRDY, START, RESET and PWDN pins | `lib/ads1299`, `src/sensors/eeg` |
| **LSM6DS3TR-C** IMU | Head movement: how still the wearer held goes into the card choice | I2C at 0x6A, INT1 | `src/sensors/imu` |
| **PCA9685** servo/LED driver (U22) | Makes the servo pulses, and switches the stones | I2C at 0x40; `PWM_OE` is the hard kill | `src/mechanism/pca9685` |
| 4 x **DM-S0020** servos, the third eye | Look left/right, tilt, right lid, left lid | PCA9685 channels 0, 1, 2, 9 (J22) | `src/mechanism/actuators` |
| 2 x **MG90S** servos, wing swing | Swing each wing in and out | PCA9685 channels 3, 4 (J22) | `src/mechanism/actuators` |
| 2 x **MG90S** servos, wing fans | Spread and fold each wing's fan | nRF pins P0.02, P0.03 (J18) | `lib/pin_servo` |
| 4 x **stone LEDs** | One per suit: wands, cups, swords, pentacles | PCA9685 channels 5-8, through MOSFETs Q1 and Q2 | `src/mechanism/actuators` |
| **2.9" four-colour e-ink panel** (FPC-7519, 128 x 296) | Shows the card | SPI, plus DC, RST and BUSY pins | `src/display`, `lib/crown_epd`, `lib/crown_cards` |
| **TPS22918** load switch (U21) | Turns the servo and stone power rail (VACT) on and off | `ACT_EN` pin | `src/power` |
| **5 V supply** (USB power bank) | Watched for sag and brownout, so the servos can't reset the board | `VBUS_SENSE` on AIN4, plus the nRF's POFCON brownout warning | `src/power` |

The pin map is in `src/board_pins.h`, which is generated from the PCB's pin allocation.

## How a reading runs

```
IDLE -> CONTACT -> BASELINE -> READING -> REVEAL -> IDLE
```

| State | What happens |
| --- | --- |
| CONTACT | Waits until the electrodes have good contact |
| BASELINE | Measures the wearer at rest, eyes open |
| READING | Measures again with eyes closed, until the timer ends |
| REVEAL | Shows the card, moves the wings and eye, lights the stone |
| FAULT | The 5 V supply failed. The servos and stones stay off until the power is cycled |

The servo and stone power rail is **off for the whole measurement**, so the motors can't
add noise to the EEG. It is only switched on at boot (to home the mechanism) and during
the reveal.

## Build Guide

Needs [PlatformIO](https://platformio.org) and Python 3.

```bash
pio run                  # bc_eye_debug: USB console, type `read` to start a reading
pio run -e bc_eye        # bc_eye: the worn build, no USB, starts readings by itself
python3 tools/flash.py   # build, upload and check
```

**Flashing `bc_eye` turns USB off, and the board has no reset button.** To upload again,
plug in USB and tap J18 pin 5 to pin 6 twice within half a second. The board then starts
in its bootloader, and `flash.py` can upload.

In `bc_eye_debug`, type `?` in the serial console (115200 baud) to list the bench
commands. These test each part on its own.

## Before first use on a new board

The numbers marked `BENCH` in `src/config.h` are first guesses and need measuring. The eye's
plug order and servo directions are guesses too. Check them before running `sweep eye` or
`eye assemble`: nudge each plug 2 degrees and watch what moves.

## Folders

* `src/`: the firmware (main, state machine, power, sensors, mechanism, display, console)
* `lib/`: our libraries (EEG driver, signal processing, card drawing, panel, servos)
* `tools/`: laptop scripts for flashing, generating headers and bench work
* `test/host/`: checks that run on a laptop (`make wings_check eye_check`)

Some comments name paths starting `software/`, `hardware/`, `graphics/` or `data/`. Those
are in the team's full repository and are not needed to build.

Libraries, borrowed code and AI use are listed in [CREDITS.md](CREDITS.md).
