# Flashing

## The one thing to know first

**BC-EYE has no reset button.**

An upload works by touching the running application's USB serial port at 1200 baud, which
makes it jump to the bootloader. That only works if the application brings USB up. So:

| what is running | can you upload over USB? |
| --- | --- |
| `bc_eye` (bench console) | yes, one click |
| `bc_eye_servo_sweep` | yes — console is still on |
| `bc_eye_worn` | **no.** USB is off by design, so there is nothing to touch |
| the bootloader itself | yes — it presents its own port |
| a blank module | no. The bootloader goes on once over SWD at `J18` |

Getting back into the bootloader without a running USB application: **with USB plugged in, tap `J18` pin 5
(nRESET) to pin 6 (GND) twice within about half a second.** The Feather nRF52840 Express bootloader treats a double
reset as "stay in DFU": it comes up as "Feather nRF52840 Express" (USB PID 0x0029), mounts `FTHR840BOOT`, and
`pio run -e bc_eye -t upload` then works. Tested 2026-12-14.

*Corrected 2026-12-14:* this used to say "a jumper from `J18` pin 10 to pin 6, with USB unplugged". That was tried on
the board and does nothing: pin 10 is `P0.03`, which this bootloader evidently does not read. (Its DFU button is believed to be `P1.02`, which
on BC-EYE is `EPD_RST`, not on any header; not checked against the bootloader source.) `P0.03` is now the left wing fan's signal, which is fine for the same
reason.

**How an upload works now (2026-12-14).** `flash.py` no longer relies on the 1200-baud touch. It sends the running
console `dfu` (the core's `enterUf2Dfu()`: GPREGRET 0x57, then a soft reset), waits for the `FTHR840BOOT` drive, and
copies a UF2 of the build onto it (`uf2conv.py` from the core, family 0xADA52840; `shutil.copyfile`, because the
drive vanishes as the last block lands). If the drive is already up from a double reset, it copies straight away. The
PlatformIO serial upload is only the last resort. Tested twice on the board: once from a double reset, once from
`dfu` with no jumper.

**When the one-click upload does nothing.** On 2026-12-14 the 3 December build on the board took the 1200-baud touch,
reset, and came straight back as the application in 3 s, so `nrfutil` timed out ("Target is not in DFU mode") while
PlatformIO still printed SUCCESS and `flash.py` could only say "COULD NOT CONFIRM". Also never leave another tool
holding the port during an upload (a console listener broke one attempt the same way). The double reset above got
round it; once the new build was on, `ver` answered.

That makes flashing `bc_eye_worn` a one-way door: the next flash needs the case open and a
jumper fitted. `software/utilities/flash.py` treats it as one and makes you type the environment name
before it will do it — `--yes` does not cover it.

## Running it

Double-click **BC-EYE** in Launchpad - a window with the board's status, a flash section
and a calibration section. The one-way door above is behind a sheet that makes you type
the environment name; the typed name is fed to the Python's own gate on stdin, so there is
one gate and not two implementations of it that could drift apart.

A refused confirmation exits **2**, not 0. That matters because a caller that only looks
at the exit code would otherwise read "I asked for a flash and it did not happen" as
success - which is exactly what the window did, reporting `finished` in green.

The window keeps a running job at **app** lifetime, not window lifetime: closing it does
not orphan a flash, reopening shows the live log, and Cmd-Q stops the tool before quitting
rather than leaving it holding the serial port. Rebuilding the app while it is open is
refused, because that would delete the bundle from under the live process.

For the Terminal version, double-click **BC-EYE Flash**, or:

```bash
python3 software/utilities/flash.py
```

It reads what is on the board now, builds, uploads, then proves the result: it asks the
board for its build timestamp and checks it actually changed, and reports whether the
saved calibration is still there.

| flag | what it does |
| --- | --- |
| `--env <name>` | skip the menu |
| `--build-only` | compile and stop. Uploads nothing, touches no hardware |
| `--verify` | just report what is on the board now |
| `--yes` | skip the ordinary confirmation. Does **not** cover `bc_eye_worn` |

`flash.py` is stdlib-only on purpose, and the Terminal app falls back to the system Python
if the virtualenv is broken — because the way out of a bad flash is another flash, and
that must not depend on numpy being installed.

Two tools must never hold the board's serial port at once. Neither takes `TIOCEXCL` nor a
lock, so a second open simply succeeds and the two interleave on the same stream — and a
status read is not passive, it writes `ver` and `tune`. The window therefore treats its own
status read as busy for every button that opens the port, and skips the read entirely while
a tool is running. Driving the Python directly from two shells has no such protection.

## The environments

From `platformio.ini`:

- **`bc_eye`** — the bench build. USB console on, so `tune`, `ver`, `read` and the rest
  work, and the next upload is one click. This is the default and what you want almost
  always.
- **`bc_eye_worn`** — what goes on a head. No console, no USB (netlist section 7). The
  one-way door above.
- **`bc_eye_servo_sweep`** — drives one servo between two angles for ever, from boot, with
  no console needed. For watching a mechanism on a power bank. It moves the moment it
  powers on, so keep the mechanism clear. Never put it on a head.

## Verifying a flash

The boot banner carries the build timestamp, but it goes out before the host has the port
open, so in practice it is unreadable — which made "did the upload actually take?"
unanswerable. That is why the console has `ver`:

```
ver
[   12345] ver: built Dec  4 2026 15:11:50 | pins <sha256 of gpio_alloc.json>
```

`flash.py` compares the board's answer against **the string embedded in the image it just
compiled**, which it reads straight out of `firmware.elf`. That distinction matters:
`__DATE__`/`__TIME__` only change when `console.cpp` is itself recompiled, so a change
confined to `lib/` relinks a new image carrying the *old* stamp. Comparing the board
against its own previous reading therefore warns that the upload failed when it in fact
succeeded — which is precisely what it did on the first run after this doc was written.
Comparing against the artifact asks the question that actually matters: *is the board
running the image I just built?*

What it proves: the board is running an image with the same build string as the one on
disk. What it does not prove: when that string did not change between two builds, a
completely failed upload also matches. It is positive evidence, not a cryptographic check.
Making it airtight would mean stamping every build — touching `console.cpp` from the
`check_pins.py` pre-script, or injecting a `-DBUILD_STAMP` — which costs one extra
translation unit compile on every build of all three environments, forever. That did not
seem worth it for a bench tool; if you disagree, the pre-script is the place.

A board that answers nothing is now a **failure**, not silence. The earlier version
printed `built unknown` and exited 0 — the one step whose whole job is to give a verdict
gave none. It also tells the UF2 bootloader apart from a running application (the
bootloader mounts a drive with `INFO_UF2.TXT`), because the bootloader presents a serial
port too and answering `ver` into it gets the same silence as a board that is still
booting.

Nothing in the verify path resets the board.

## What an upload does not touch

The calibration blob lives in LittleFS above the application, so an upload leaves it
alone. Measured: `blink_k 3.5` and `eyes_quiet_uv 185` were written, then the whole
application was rewritten twice, and both came back reading `cal: from flash`.

So you can reflash freely without redoing the calibration. See
[`docs/calibration.md`](calibration.md).

The bootloader, the SoftDevice and `UICR` are also untouched by a serial DFU upload. Those
only change over SWD.

## The first flash of a blank module

A module straight from the reel has no bootloader, so there is nothing for USB to talk to.
That goes on once over SWD at `J18`, from an ESP32 running `../swd_flasher` — see its
`docs/handoff.md` for the wiring, and `README.md` for what was flashed and verified.

Both boards have had this done: the first on 2026-11-02, the second on 2026-12-04. If a
bootloader flash reports scattered page errors — the second board reported 35 across 48
pages — that is contact on the bent pins, not the board. Re-seat and retry before
suspecting anything else.

## Handling rules

From netlist section 6: **with `J6` in, only a bank that is not being worn.** Uploads are
bench-only, with the crown off a head.
