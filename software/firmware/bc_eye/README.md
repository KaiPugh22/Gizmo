# BC-EYE firmware

Firmware for the Tarot Crown's board (nRF52840). It measures the wearer's EEG at rest, then
again with their eyes closed, and turns the change into a tarot card. It then shows the card
on the e-ink panel, moves the wings and the eye, and lights the stone for the card's suit.

Start with `src/main.cpp`. Its top comment maps out the rest of the code.

## Build

```bash
pio run                  # bc_eye_debug: USB console, type `read` to start a reading
pio run -e bc_eye        # bc_eye: the worn build, no USB, starts readings by itself
python3 tools/flash.py   # build, upload and check
```

Flashing `bc_eye` turns USB off. To upload again, tap J18 pin 5 to pin 6 twice to get into
the bootloader.

## Folders

* `src/`: the firmware (main, state machine, power, sensors, mechanism, display, console)
* `lib/`: our libraries (EEG driver, signal processing, card drawing, panel, servos)
* `tools/`: laptop scripts for flashing, generating headers and bench work
* `test/host/`: checks that run on a laptop (`make wings_check eye_check`)

Paths in comments that start `software/`, `hardware/`, `graphics/` or `data/` are in the
team's full repository, not in this folder.

Libraries, borrowed code and AI use are listed in [CREDITS.md](CREDITS.md).
