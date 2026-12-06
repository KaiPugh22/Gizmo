# nRF52840 (U11) pin allocation

`gpio_alloc.json` is the source of record (`kicad_pinmap.py` reads it) and this file mirrors it. Every
port maps to an ISP1807 pad, so a swap moves copper: change `gpio_alloc.json`, rerun the pipeline and
re-import `crown.net` with `import_to_kicad.py` (never "Update PCB from Schematic": the schematic is
empty). Anything marked **fixed** is not free to move.

"Pad at" is local board position (board (170, 20) is the origin) for U11 as the owner placed it on
2026-11-01: centre (39.62, 5.30), rotated 180, so the antenna keep-out lies north of y = 5.30 and `U10`
is to the west. "LF" marks a low-frequency-only pin (see Rules).

## Pin review, 2026-11-02

*Later the same day `U12` was removed: see "QSPI flash" below. This review describes the board with it, so its QSPI pads have since gone spare and lost their vias.*

Reviewed against the board with `U24` beside `J1` and `U12` at x 40.10. Before routing starts a move costs
nothing but the re-import and a redrawn via plan, and firmware does not exist yet.

| Signal | Was | Now | Why |
|---|---|---|---|
| `ADS_SCLK` | `P1.13` | `P0.13` | 4 MHz clock off a low-frequency pin, onto the west side |
| `ADS_MOSI` | `P1.14` | `P0.07` | 4 MHz data off a low-frequency pin, onto the west end of the inner south row |
| `ADS_MISO` | `P1.15` | `P1.00` | 4 MHz data off a low-frequency pin; took the pad `EPD_BUSY` left |
| `ADS_DRDY` | `P1.11` | `P1.03` | moved to the west end with the rest of the bus. Slow, so a low-frequency pin is fine |
| `ADS_RESET` | `P1.09` | `P1.02` | was 4.6 mm further east; took a west pad in row D, in `U10` order after `ADS_START` |
| `ADS_PWDN` | `P1.08` | `P1.06` | was 3.3 mm further east; took the pad `ACT_EN` left |
| `I2C_SDA` | `P0.26` | `P0.15` | was on the module's far east edge, 7.7 mm of copper under the module; now beside `I2C_SCL` |
| `EPD_SCK` | `P0.08` | `P0.06` | next along the south row, in `J5` order |
| `EPD_MOSI` | `P0.15` | `P0.08` | gave `P0.15` to `I2C_SDA`; the six E-ink pads now run in `J5` order along the south side |
| `EPD_CS` | `P0.16` | `P0.05` | was on the north inner row at the east end, boxed in by the keep-out. Its old via sat between `USB_DP` and `USB_DN` |
| `EPD_DC` | `P0.24` | `P0.25` | was on the north inner row; now in the south-side order |
| `EPD_RST` | `P0.25` | `P0.31` | slow, so it gave its pad to `EPD_DC` and took a south outer pad |
| `EPD_BUSY` | `P1.00` | `P0.30` | slow, so it gave up a west pad that fast SPI needs |
| `ACC_INT1` | `P1.01` | `P1.13` | was deep in the east half on a net bound for the far south-west corner |
| `ACT_EN` | `P1.06` | `P0.29` | moved to a south outer pad, no via in pad, and free to run on F.Cu under `U12` |
| `PWM_OE` | `P1.07` | `P0.28` | moved to a south outer pad, no via in pad, and it leaves east of every E-ink net |

Nothing else moved. `QSPI_*` keep the nRF52840-DK mapping, `VBUS_SENSE` stays on AIN2, `I2C_SCL` stays on
`P0.27`, the two `J18` ports keep their names, and `ADS_CS` and `ADS_START` stay on `P1.12` and `P1.10`: they
are slow, so those pins are legal, and leaving them in row C keeps the row D/E gap thin enough for its vias.

The pad layout now follows the board: the eight ADS nets sit at the west end of the module, the E-ink, IMU
and I2C nets use its south side, the two actuator controls take the east end of the south row, and the
interior east of x = 40.5 carries only QSPI and `NRESET`. All 23 signal pads that need a via have a site that keeps JLC's 0.2 mm hole clearance at once,
21 of them off the pad. Pads 10 and 12 have no off-pad site, so they stay on their pad edges, at y = 5.705.
KiCad DRC on a copy with these vias and the ground vias found no hole or copper clearance errors, but several
sit at the limit. The via plan has to be redrawn for these pads. Route `ADS_SCLK` first: pad 29 is the one a
careless order boxes in.

## Rules

These are what the allocation has to respect. Sources, read on 2026-11-02: Nordic nRF52840 Product
Specification, pin assignments, GPIO, SPIM, TWIM and QSPI pages; Insight SiP DS1807 R19; Insight SiP's Eagle
library, which gives the same pad map as DS1807 section 3.

- **Low-frequency pins.** Nordic marks 21 ports "Standard drive, low frequency I/O only", a signal of up
  to 10 kHz: `P0.02`, `P0.03`, `P0.09`, `P0.10`, `P0.28`-`P0.31`, `P1.01`-`P1.07`, `P1.10`-`P1.15`. The
  aQFN73 and WLCSP tables mark the same 21. A Nordic engineer on DevZone gives the reason: faster or
  high-drive signals on these pins can disturb the radio. DS1807 does not repeat the note, calling every
  port general purpose, but section 2.1 defers to Nordic and section 2.9 shows the die is the nRF52840-CKAA,
  the WLCSP package. SCK, MOSI, MISO, I2C and any UART stay off them, and so do the E-ink `CS` and `DC`.
- **Analog.** `AIN0`-`AIN7` are `P0.02`, `P0.03`, `P0.04`, `P0.05`, `P0.28`, `P0.29`, `P0.30`, `P0.31`.
  Only these can do analog. `VBUS_SENSE` is the only signal that must.
- **NFC.** `P0.09` and `P0.10` default to the NFC antenna pins and need UICR `NFCPINS` = 0 before they
  work as GPIO. Neither is used.
- **Reset.** `P0.18` is reset only when UICR `PSELRESET` says so. It is kept for that (pad 13 to `J18.5`).
- **QSPI.** Not used since 2026-11-02. If a later board adds flash, any port can be assigned; Nordic
  asks for high drive on QSPI, so keep it off low-frequency pins.
- **Peripheral instances.** PSEL lets any peripheral use any port, within the low-frequency rule. SPIM0
  to 2 stop at 8 Mbps. TWIM0 shares an instance with SPIM0 (ID 3, base 0x40003000). Port does not matter
  to SPIM or GPIOTE.
- **Bonded ports.** 46 of 48: all of P0 and P1 except `P0.00` and `P0.01`, which drive the module's own
  32.768 kHz crystal. `P1.04` is pad 63 and `P1.01` is pad 64 (DS1807 R19 section 3); the sunstone
  `isp1807.py` omits both and says they are not bonded, which is wrong. Its `LOW_FREQ_ONLY` is also empty,
  which is wrong for the same reason as the first rule.
- **Fixed module pads.** `SWDIO`, `SWDCLK`, `D+`, `D-`, `VBUS`, `VCC`, `OUT_ANT`, `OUT_MOD` and the ten
  `VSS` pads are not GPIOs.

## Analog

| Signal | Pin | Pad | Pad at | LF | Note |
|---|---|---|---|---|---|
| `VBUS_SENSE` | `P0.04` | 35 | (38.00, 8.35) |  | **fixed** AIN2. R7/R10/C10 divider (100k/100k halves 5 V to 2.5 V). Senses cable and bank sag, not state of charge. Two checks read it (netlist section 3, design-decisions section 9): the sag guard during a move (about 4.6 V: stop the servos, dim the stones) and the idle cutout with `ACT_EN` low (trip 4.5 V, release 4.8 V). |

## ADS1299 SPI

*Any SPIM will do: the read needs about 4 MHz, and register traffic must stay at 4 MHz or below so each
byte keeps its tSDECODE gap (SBAS499C 9.5.3.1). The three clocked lines need ports that are not
low-frequency, so the bundle is grouped by position, not by port: all eight ADS nets sit on the pads at the
west end of the module, in close to `U10`'s own pin order, and leave as one bundle on B.Cu. The plan is for
them to cross the In1 `GND_MAIN` band over an In2 `GND_EEG` patch, not yet drawn, so their reference stays on
`GND_EEG`.*

| Signal | Pin | Pad | Pad at | LF | Note |
|---|---|---|---|---|---|
| `ADS_DRDY` | `P1.03` | 58 | (38.00, 6.92) | yes | `U10.47`. Dedicated GPIOTE IN channel. 250 Hz at 250 SPS, so a low-frequency pin is fine |
| `ADS_MISO` | `P1.00` | 57 | (37.35, 6.93) |  | `U10.43`. `P1.00` is also TRACEDATA0 and SWO; neither is used |
| `ADS_SCLK` | `P0.13` | 29 | (36.57, 7.58) |  | `U10.40` |
| `ADS_CS` | `P1.12` | 59 | (38.65, 6.93) | yes | `U10.39`. Toggles once per read, far below 10 kHz, so a low-frequency pin is fine |
| `ADS_MOSI` | `P0.07` | 33 | (37.35, 8.35) |  | `U10.34`. `P0.07` is also TRACECLK; not used |

## ADS1299 control

| Signal | Pin | Pad | Pad at | LF | Note |
|---|---|---|---|---|---|
| `ADS_START` | `P1.10` | 60 | (39.30, 6.93) | yes | `U10.38`. 100k pull-down `R12` to GND_EEG |
| `ADS_RESET` | `P1.02` | 49 | (37.35, 7.58) | yes | `U10.36`. 100k pull-down `R13` to GND_EEG, so this stays low until firmware drives it (review B5, done) |
| `ADS_PWDN` | `P1.06` | 50 | (38.00, 7.58) | yes | `U10.35`. 100k pull-down `R14` to GND_EEG, for the same reason |

## QSPI flash

*Removed on 2026-11-02. `U12`, `R81` and the six QSPI nets are gone, because all 78 cards fit in internal
flash at 1 bit. Those nets touched only `U11`, `U12` and `R81`, so nothing else depended on them. Their six
ports are spare: see "Left free".*

## I2C (TWIM0)

*TWIM0. Do not also use SPIM0: they share an instance.*

| Signal | Pin | Pad | Pad at | LF | Note |
|---|---|---|---|---|---|
| `I2C_SDA` | `P0.15` | 37 | (38.65, 8.35) |  | `R37` 10k pull-up; `J18.7` |
| `I2C_SCL` | `P0.27` | 39 | (39.30, 8.35) |  | `R38` 10k pull-up; `J18.8` |

On the bus: `U16` LSM6DS3TR-C at 0x6A and `U22` PCA9685 at 0x40 (All-Call 0x70; 0x00 is its general-call
reset). Anything on `J18` shares it: do not add pull-ups.

## E-ink SPI (SPIM2)

*SPIM2, write-only. Slow, so placement convenience wins, as long as the clocked lines stay off
low-frequency pins. The south-side pads run west to east in `J5` pin order, so the bundle arrives at the
header without crossing itself.*

| Signal | Pin | Pad | Pad at | LF | Note |
|---|---|---|---|---|---|
| `EPD_MOSI` | `P0.08` | 32 | (37.03, 9.00) |  | `J5.3` |
| `EPD_SCK` | `P0.06` | 34 | (37.68, 9.00) |  | `J5.4` |
| `EPD_CS` | `P0.05` | 36 | (38.32, 9.00) |  | `J5.5`. Stays off low-frequency pins: drivers often toggle it per byte. `P0.05` is AIN3, which nothing needs |
| `EPD_DC` | `P0.25` | 41 | (39.95, 8.35) |  | `J5.6` |
| `EPD_RST` | `P0.31` | 42 | (40.28, 9.00) | yes | `J5.7`. Held LOW through every baseline and reading; on the e-paper module this also powers it off. Slow, so a low-frequency pin is fine |
| `EPD_BUSY` | `P0.30` | 44 | (40.93, 9.00) | yes | `J5.8`. Slow input; shares the GPIOTE PORT event |

## Inputs / status

*All slow. These share the GPIOTE PORT event rather than consuming one of the 8 IN channels: only
`ADS_DRDY` needs a dedicated channel.*

| Signal | Pin | Pad | Pad at | LF | Note |
|---|---|---|---|---|---|
| `ACC_INT1` | `P1.13` | 53 | (39.95, 7.58) | yes | `U16.4` (LSM6DS3TR-C INT1), push-pull, no pull resistor. Slow, so a low-frequency pin is fine |

## Power sequencing

| Signal | Pin | Pad | Pad at | LF | Note |
|---|---|---|---|---|---|
| `ACT_EN` | `P0.29` | 46 | (41.57, 9.00) | yes | `U21.ON`: gates VACT; HIGH = actuators powered, firmware drops it for every reading, and `R11` (100k pull-down) holds it low while the MCU is unpowered |
| `PWM_OE` | `P0.28` | 48 | (42.22, 9.00) | yes | `U22.OE`, active LOW enables the PCA9685 outputs: the hard actuator kill. `R40` pulls it up to 3V3_MCU, so the outputs are off whenever this is undriven |

## Debug and `J18`

`J18` is a 2x05 2.54 mm male header: 1 `3V3_MCU`, 2 `GND_EEG`, 3 `SWDIO`, 4 `SWCLK`, 5 `NRESET`,
6 `GND_EEG`, 7 `I2C_SDA`, 8 `I2C_SCL`, 9 `BRK_P0_02`, 10 `BRK_P0_03`. Debug output is SEGGER RTT over SWD,
so no UART pins are used.

| Signal | Pin | Pad | Pad at | LF | Note |
|---|---|---|---|---|---|
| `SWDIO` | `SWDIO` | 28 | (35.93, 7.25) |  | **fixed** `J18.3` |
| `SWCLK` | `SWCLK` | 30 | (35.93, 7.90) |  | **fixed** `J18.4`; DS1807 calls it SWDCLK |
| `nRESET` | `P0.18` | 13 | (40.60, 6.15) |  | **fixed** net `NRESET`, `J18.5` |
| `BRK_P0_02` | `P0.02` | 40 | (39.62, 9.00) | yes | `J18.9`, AIN0. Spare; a named net so the header has real connectivity |
| `BRK_P0_03` | `P0.03` | 38 | (38.97, 9.00) | yes | `J18.10`, AIN1. Same |

`BRK_P0_02` and `BRK_P0_03` are low-frequency pins, good for analog or anything up to 10 kHz. They are
not suitable for fast SPI, I2C or a 115200 UART.

`J18.1` comes off `U4` (ME6211): keep add-ons under about 50 mA. Corrected 2026-11-02 from about 200 mA: the
limit is `U4`'s 250 mW, not its 500 mA. At 5.5 V in, the logic load of about 60 mA plus 50 mA is about 240 mW.
That current returns on `GND_EEG` through NT1 and stays on during a reading, because nothing gates it, so keep
add-ons quiet or unpowered then.

## Module pads

*Module pads, not GPIOs: fixed by the module, wherever it lands.*

| Signal | Pad | Note |
|---|---|---|
| `VCC` | 26 | **fixed** the module supply (DS1807 calls it VCC_nRF), on 3V3_MCU with `C50` 100 nF, `C51` 2.2 uF and `C52` 10 uF |
| `VBUS` | 12 | **fixed** the module's USB regulator input, net `VBUS_MCU`: fed through `R76` and `R77` (5R) into `C115` |
| `GND` | 1, 7, 14, 16, 18, 21, 23, 24, 25, 31 | **fixed** the ten VSS pads, all GND_EEG |
| `D+` | 8 | **fixed** net `USB_DP`, to `J1` past `U24`. Dedicated USB pin, not a GPIO, not 5 V tolerant |
| `D-` | 10 | **fixed** net `USB_DN`, to `J1` past `U24` |
| `OUT_ANT` | 20 | **fixed** the internal antenna. Bridged to `OUT_MOD` in copper (net `MCU_RF`), no 0R |
| `OUT_MOD` | 22 | **fixed** the 50 ohm RF output |

Pads 65-78 are NC: solder them to isolated copper. Only `P0.00` and `P0.01` are not bonded out.

## PCA9685 channels (U22)

*Not MCU pins, but this is where the servos and stones went. `U22` is on the I2C bus at 0x40, powered from
3V3_MAIN / GND_MAIN. `PWM_OE` disables every output; `ACT_EN` cuts VACT.*

| Signal | Channel | Goes to |
|---|---|---|
| `SERVO_EYE_1` | `LED0` | `J22.7` |
| `SERVO_EYE_2` | `LED1` | `J22.8` |
| `SERVO_EYE_3` | `LED2` | `J22.10` |
| `SERVO_WING_L` | `LED3` | `J22.1` |
| `SERVO_WING_R` | `LED4` | `J22.2` |
| `STONE_WANDS_ON` | `LED5` | `Q1.G1` |
| `STONE_CUPS_ON` | `LED6` | `Q1.G2` |
| `STONE_SWORDS_ON` | `LED7` | `Q2.G1` |
| `STONE_PENTACLES_ON` | `LED8` | `Q2.G2` |
| `SERVO_EYE_4` | `LED9` | `J22.12` |
| spare | `LED10`-`LED15` | not brought out |

`J22` is a 2x06 male header: 1 `WING_L`, 2 `WING_R`, 3 and 4 `VACT`, 5 and 6 `GND_MAIN`, 7 `EYE_1`,
8 `EYE_2`, 9 `VACT`, 10 `EYE_3`, 11 `GND_MAIN`, 12 `EYE_4`. `J24` is a 1x06 male header: 1 `WANDS`, 2 `CUPS`,
3 `SWORDS`, 4 `PENTACLES`, 5 `VACT`, 6 `GND_MAIN`. The stones are full on or full off, through `Q1` and `Q2`.

## Left free

46 ports are bonded out, 23 are committed (`P0.18` is kept for reset and the two `J18` ports count) and 23
are spare. None of the 23 is brought out, so none needs copper or a via in its pad.

| Pin | Pad | LF | Note |
|---|---|---|---|
| `P0.09` | 2 | yes | NFC1 |
| `P0.10` | 4 | yes | NFC2 |
| `P0.11` | 43 |  | TRACEDATA2 |
| `P0.12` | 3 |  | TRACEDATA1 |
| `P0.14` | 5 |  |  |
| `P0.16` | 9 |  |  |
| `P0.17` | 27 |  | `QSPI_CS` until 2026-11-02 |
| `P0.19` | 45 |  | `QSPI_SCK` until 2026-11-02 |
| `P0.20` | 15 |  | `QSPI_IO0` until 2026-11-02 |
| `P0.21` | 11 |  | `QSPI_IO1` until 2026-11-02 |
| `P0.22` | 17 |  | `QSPI_IO2` until 2026-11-02 |
| `P0.23` | 47 |  | `QSPI_IO3` until 2026-11-02 |
| `P0.24` | 19 |  |  |
| `P0.26` | 6 |  |  |
| `P1.01` | 64 | yes |  |
| `P1.04` | 63 | yes |  |
| `P1.05` | 54 | yes |  |
| `P1.07` | 62 | yes |  |
| `P1.08` | 55 |  |  |
| `P1.09` | 56 |  | TRACEDATA3 |
| `P1.11` | 61 | yes |  |
| `P1.14` | 52 | yes |  |
| `P1.15` | 51 | yes |  |

## Constraints respected

- Every signal above 10 kHz is on a pin Nordic does not mark low-frequency.
- `P0.00` and `P0.01` untouched: they drive the module's own crystal and are not bonded out.
- `P0.09` and `P0.10` unused.
- `P0.18` is `nRESET` only.
- `VBUS_SENSE` is on an AIN pin.
- `ADS_DRDY` gets a dedicated GPIOTE IN channel; `ACC_INT1` and `EPD_BUSY` share the GPIOTE PORT event,
  so the 8-channel limit is not hit.
- `TRACEDATA0` and `TRACECLK` share `P1.00` and `P0.07` with `ADS_MISO` and `ADS_MOSI`, so trace and SWO are
  not available. Debug does not use them.
- Debug is SEGGER RTT over SWD, so no UART pins are used.

## History

`netlist.txt`, under "DECISIONS MADE", is the full record.

- **2026-11-02:** the pin review above. Later that day `U12`, `R81` and the six QSPI nets were removed and
  their ports went spare, because all 78 cards fit in internal flash.
- **2026-11-01:** on/off stones replaced the WS2812 chain, so the `P0.06` data line went. The power switch
  `SW1` went.
- **2026-10-31:** `J25`, `J27`, `J28` and `J14` were cut, and `SW2` and `BTN` went, freeing `P0.30`. Spare
  ports stopped being brought out, except `BRK_P0_02` and `BRK_P0_03`, now on `J18`. Module `VBUS` moved off
  GND_EEG onto `VBUS_MCU`, and `D+` and `D-` went to `J1`. The note that the ADS1299 read needs 32 MHz was
  wrong: 4 MHz, any SPIM.
- **2026-10-26:** U11 became the ISP1807-LR-RS and every port got a module pad. All connectors became 2.54 mm
  headers.
- **2026-10-18:** `ACT_EN` moved from `P0.30` to `P1.06`. Stale `FG_ALRT`, `PPG_INT` and `PGOOD` entries went.
- **2026-10-16:** audio cut, no I2S, amplifier or `DRV2605L`. The supply became an external USB powerbank:
  the boost and charger went, and `VBAT_SENSE` on `P0.04` became `VBUS_SENSE`.
