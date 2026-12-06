# SWD flasher — handoff

Start here. The code is four files and the console is one letter per job.

## What this is for

BC-EYE's `U11` (HJSIP HJ-840, nRF52840) arrives with no bootloader. Nothing in the chip
answers USB, so `software/firmware/bc_eye` cannot be uploaded over `J1` until something has written
a first image through the chip's debug port. That is this.

It runs on a classic ESP32 DevKit (`pio run -e esp32`, the default) or an ESP32-S3
(`-e esp32s3`), bit-bangs SWD on three wires to `J18`, and programs
flash through the nRF's NVMC. **You need it twice** — once per board — and then never
again: once the Adafruit nRF52840 UF2 bootloader is on, `pio run -t upload` works over USB
on `J1` forever.

## Wiring

| ESP32 | BC-EYE J18 | Needed |
|---|---|---|
| GPIO 4 | pin 3, SWDIO | yes |
| GPIO 16 | pin 4, SWCLK | yes |
| any `G` | pin 2, GND_EEG | yes |
| GPIO 17 | pin 5, NRESET | only to rescue a failed connect |

*(Corrected 2026-12-04: this table had SWCLK and NRESET the wrong way round against
`src/pins.h`, which is and was the truth. Wiring to the old table puts SWCLK on the
reset line and the identify step fails with no reply.)*

Use female-to-female jumpers straight between the two male headers and keep them short. A
breadboard adds two contact pairs per signal and buys nothing for four wires.

`J18` is the 2x05 on the top edge and **pin 1 is not silkscreened** (see
`hardware/electronics/bring-up-rev1.md`, errata 2b). The odd row is nearer the board edge, pin 1 is its
right-hand end next to the USB-C, and counting leftward gives 1, 3, 5, 7, 9 with the even
pins directly below. To confirm from the board alone: pins 2 and 6 are both `GND_EEG` and
sit two positions apart, so the row with two mutually shorted holes is the even row.

Those are the numbers as wired on 2026-12-01 and they are the only thing to edit in
`src/pins.h` if the wiring moves. The exclusions that *are* requirements are listed there.

### Power

**The flasher does not power BC-EYE.** Keep the bench supply on `J1` at 5.00 V with the
current limit at 100 mA, exactly as during the rail checks. Feeding 3.3 V into `J18` pin 1
instead would backfeed `U4`'s output, and because `DVDD_ADS` and `3V3_MAIN` come from
separate LDOs off `V5`, they would stay dead while the MCU ran — a board that half works.

Wire and unwire `J18` with the power off (netlist section 6). Nothing is plugged into `J6`
and the crown is not on a head, so `J18` and `J1` together is fine for bench work.

## Order

1. Power off. Wire the three or four lines. Bench supply on — `D1` should light.
2. ESP32 into the Mac, `pio run -t upload`, then `pio device monitor`. On an S3 use the
   port marked **UART**, not the one marked USB. Check the banner: it prints the chip
   model, and warns if the part has PSRAM on GPIO 16/17.
3. **`i`** — identify. This is the step that proves the wiring before anything is written.
   A good connect prints `IDCODE 2BA01477`, then `part nRF52840` with flash and RAM sizes.
   If it says no reply, SWDIO and SWCLK are the usual culprits, then ground.
4. If it reports `APPROTECT is ON`, run **`u`**. That is CTRL-AP `ERASEALL`: it wipes the
   chip and is the only way back from a locked debug port.
5. Stream the bootloader. `send_hex.py` sends the `p` for you:
   ```
   ls /dev/cu.*                     # find the ESP's UART port
   python3 software/utilities/send_hex.py /dev/cu.usbserial-XXXX \
     bootloader/feather_nrf52840_express_bootloader-0.9.2_s140_6.1.1.hex
   ```
   48 dots, one per page, then `done: 186376 bytes, 48 pages, 0 errors`. Every page is
   read back and compared before the next one, so a silent partial write cannot happen.
   `bootloader/README.md` says which hex and why, with its verified layout.
6. Do the second BC-EYE in the same session while the jumpers are still on.
7. USB on `J1` → it mounts as a drive → `cd ../bc_eye && pio run -t upload`.

## APPROTECT, and why `u` may be needed first

On nRF52840 silicon revision 3 and later APPROTECT is **enabled out of the factory**, so a
blank chip answers the debug port with nothing readable. `i` says so in as many words. `u`
is the way through: CTRL-AP `ERASEALL` clears it, and on a blank chip there is nothing to
lose.

The bootloader hex does not write `UICR.APPROTECT`, so on those revisions the debug port
locks again at the next reset. That costs nothing here — everything after this is USB DFU
on `J1` — but it does mean a *later* SWD session needs `u` again, which erases the chip.
Plan on reflashing the bootloader if you ever go back in over SWD.

## If it will not connect

`w` checks the wires. Note what it cannot do: the nRF holds SWDIO up whenever it has any
VDD at all, including the trickle it gets through the SWD pins themselves, so a high
reading does **not** prove J1 is powered. Confirm `D1` is lit for that. A board running on
pin trickle answers the debug port quite happily and then fails every NVMC write, which is
a slow thing to work out from the symptoms.

`i` tries a plain connect, and on failure retries while holding nRESET low — that catches a
chip running code that sleeps or disables the debug port, and is the only thing GPIO 16 is
for. If both fail, in order of likelihood: SWDIO and SWCLK swapped, `J18` pin 2 not
grounded to the ESP, BC-EYE not powered from `J1`, or the wrong holes on `J18` (its pin 1
is not silkscreened — check pins 2 and 6 read a dead short to each other).

An `IDCODE` that reads as all ones or all zeros means nothing is driving the bus, which is
a wiring fault rather than a chip fault. A plausible but wrong `IDCODE` usually means the
clock is marginal; the bit rate is already slow, so suspect the wires.

## What the first run actually found, 2026-12-01

Worth knowing before the second board:

* **The HJ-840 is not blank.** It ships with the MBR and **S140 7.0.1** pre-loaded
  (`FWID 0x00CA` at `0x300C`), and no bootloader. `boards/bc_eye.json` wants 6.1.1
  (`0x00B6`), and the two put the application at different base addresses, so run `e`
  before `p` — otherwise the tail of the old SoftDevice is left sitting in what 6.1.1
  calls the application region.
* **APPROTECT was already open**, so `u` was not needed. Do not assume that.
* **Two serial faults, both fixed, both worth recognising.** `stty -f` sets the baud, then
  closes the device, and the close puts it back to 9600 — so the port must be configured
  with `termios` on the already-open fd. And the stock 256-byte RX buffer overflows during
  a page flush, which showed up as scattered `checksum error` lines and a short write
  (36 kB of 186 kB). The fix is an 8 kB RX buffer plus a 32-record sliding window on the
  `>` acks the firmware now sends per record.

A good run ends `done: 186376 bytes, 48 pages, 0 errors`, and verifies as:

| dump | expected |
|---|---|
| `d 0` | `20000400 00000A81 ...` — MBR vector table |
| `d 3000` | magic `51B1E5DB`, size `00026000`, `FWID 0x00B6`, `SD_ID 0x8C` |
| `d f4000` | `20040000 000FB555 ...` — bootloader vector table |
| `d 10001014` | `000F4000 000FE000` — `BOOTLOADERADDR`, MBR params |

## It can flash the application too, not just the bootloader

`pio run -e bc_eye` leaves a `firmware.hex` in the build directory covering
`0x26000`-`0x6E54F` — the application region only, clear of the MBR, the SoftDevice, the
bootloader and UICR. Streaming that with `send_hex.py` reprograms the app over SWD with no
USB and no bootloader involved, which is how to work on a board that is hung before its
console starts. **Do not run `e` first:** that erases the bootloader and SoftDevice too.
The streamer erases only the pages it writes.

Those builds emit Intel HEX record type **02** (extended *segment* address, segment << 4)
where the bootloader hex uses type **04** (extended *linear* address, upper 16 bits).
Both are handled; a parser that knows only 04 silently reads a type-02 file as if every
address were in the first 64 kB, which looks like a corrupt file rather than a missing
feature.

## Halt before programming

The flasher halts the core (`DHCSR = 0xA05F0003`) before the first erase and leaves it
halted until the hex ends. Without that, whatever is executing - a bootloader, or an
application in a reset loop - drives NVMC and reads flash underneath the write, and pages
silently fail to take.

It is worth knowing how this looked, because it imitates a hardware fault convincingly:
the same word (`0x026010`, the fifth of the first page) failed on three consecutive
attempts, while an earlier run of the *same* code over the *same* region had written
296 kB with zero errors. The difference was only that the earlier run had a healthy,
idle application on the target. A failure at an identical address every time is
deterministic and rules out a marginal rail - marginal power fails in scattered places.

## The SPI init trap

`SPIClass::begin()` in the Adafruit nRF52 core sets its `initialized` flag before calling
`nrfx_spim_init` and ignores the result, and `nrfx_spim_uninit` leaves the PSEL registers
disconnected. A peripheral can therefore end up ENABLED with no pins, and a blocking
transfer then waits for ever for a clock that cannot exist. Reading `ENABLE` and the three
`PSEL` words is the quickest way to recognise it:

| register | address for SPIM2 | healthy |
|---|---|---|
| `ENABLE` | `0x40023500` | 7 while a transfer runs |
| `PSEL.SCK` | `0x40023508` | a pin number, not `FFFFFFFF` |
| `PSEL.MOSI` | `0x4002350C` | a pin number |
| `PSEL.MISO` | `0x40023510` | a pin number |
| `TXD.AMOUNT` | `0x4002354C` | equals `TXD.MAXCNT` after a transfer |

`TXD.MAXCNT` set with `TXD.AMOUNT` stuck at 0 is the signature. `software/firmware/bc_eye`'s README
records the instance of it found on 2026-12-01 and the two-line fix.

## Why not OpenOCD

OpenOCD with a CMSIS-DAP probe is the better long-term answer and `software/firmware/bc_eye`'s
README already says RTT over SWD is what a worn board wants. It was not the answer here
because nothing on this Mac had OpenOCD, pyOCD or J-Link software installed, the ESP32-S3
was already on the bench, and the job is to write one image twice and never again. This
tool is a flasher, not a debugger: it cannot set a breakpoint or carry RTT. The day
debugging matters, buy a CMSIS-DAP probe and use OpenOCD rather than growing this.

## What is deliberately lean

`software/utilities/send_hex.py` uses pyserial when it is there and `stty` plus plain file I/O when it
is not, so it adds nothing to the project's lockfile. It opens `/dev/cu.*` rather than
`/dev/tty.*` because the cu device does not assert DTR, which would reset the ESP mid-
transfer.

`delayMicroseconds(1)` per half clock puts SWD near 300 kHz, which is slow for the
protocol and fast enough that a 50 kB bootloader lands in seconds. It also survives loose
jumper wires, which a register-banged 10 MHz version would not. Same reasoning as
`breadboard-tests-stay-lean`: this controls and reads the part, and nothing more.

The hex streamer holds one 4 kB page and flushes when the address crosses a page, so it
needs records in address order within a page — true of any normal hex. It refuses loudly
if a page is revisited rather than silently writing half of it. The host sends line by line
because the ESP has no copy of the file and there is no flow control on the serial link;
`software/utilities/send_hex.py` reads the board's replies as its backpressure.

`swdMemReadBlock` relies on the AHB-AP's posted reads: a `DRW` read returns the previous
access's data and advances `TAR`, so a plain loop walks a 1 kB window in order. The 1 kB
limit is the AP's, not ours, which is why the block helpers split on it.

## Register sources

Everything addressed here comes from two documents, and the code can be checked against
them rather than trusted:

* **ARM IHI 0031**, the ADI specification — the SWD line protocol, the packet request
  layout, `ACK` encodings, posted AP reads, and the DP registers (`IDCODE`/`ABORT` 0x0,
  `CTRL/STAT` 0x4, `SELECT` 0x8, `RDBUFF` 0xC). The AHB-AP's `CSW` 0x00, `TAR` 0x04 and
  `DRW` 0x0C are the MEM-AP registers from the same document.
* **nRF52840 Product Specification v1.11** — FICR at `0x10000000` (`CODEPAGESIZE` +0x010,
  `CODESIZE` +0x014, `PART` +0x100, `VARIANT` +0x104, `PACKAGE` +0x108, `RAM` +0x10C,
  `FLASH` +0x110), NVMC at `0x4001E000` (`READY` +0x400, `CONFIG` +0x504, `ERASEPAGE`
  +0x508, `ERASEALL` +0x50C, `ERASEUICR` +0x514), and CTRL-AP as AP 1 (`RESET` 0x00,
  `ERASEALL` 0x04, `ERASEALLSTATUS` 0x08, `APPROTECTSTATUS` 0x0C).

`APPROTECTSTATUS` bit 0 **set** means the port is *not* protected, which reads backwards
and is worth remembering before concluding a chip is locked.
