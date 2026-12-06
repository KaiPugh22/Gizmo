# nRF52840 (U11) pin allocation

Provisional and meant to be reshuffled during placement. Anything marked **fixed** is not
free to move. `gpio_alloc.json` is the source of record (`kicad_pinmap.py` reads it); this
file mirrors it. Since 2026-10-26 every port maps to an ISP1807 pad, so a swap moves
copper: change `gpio_alloc.json`, rerun the pipeline and re-import `crown.net` with
`import_to_kicad.py` (never "Update PCB from Schematic" - the schematic is empty).

> **USB, 2026-10-31 evening:** pad 12 VBUS is no longer grounded; it takes V5 through R76 and R77 (5R) with C115, and pads 8 and 10 carry USB_DP and USB_DN to J1 for bench-only programming. The SPI note below claiming the read needs 32 MHz was wrong: 4 MHz, any SPIM.
>
> **Cut to size, 2026-10-31. This overrides the notes below.** Only `BRK_P0_02` and `BRK_P0_03` are still
> brought out, on `J25` (1x06: 1 `3V3_MCU`, 2 `GND_EEG`, 3 `I2C_SDA`, 4 `I2C_SCL`, 5 `BRK_P0_02`, 6 `BRK_P0_03`).
> `J27`, `J28` and `J14` are gone, and so is the `HAPTIC_PWM` channel. The other 15 spare ports are not on any header;
> `gpio_alloc.json` lists them in `_free`. SWD and reset moved to the 1x05 header `J18`:
> 1 `3V3_MCU`, 2 `SWDIO`, 3 `SWCLK`, 4 `NRESET`, 5 `GND_EEG`.
>
> **Audio was cut on 2026-10-16.** No I2S, no amplifier, no `DRV2605L`. That returned
> five pins (`P0.11`–`P0.14` and `P0.07`), taking the `J25` breakout from six spare
> GPIOs to eleven.
>
> **The supply became an external USB powerbank on 2026-10-16.** That deleted the
> boost (freeing `P1.06`) and the charger (freeing `P0.05` and `P0.28`), and
> repurposed `VBAT_SENSE` on `P0.04` as `VBUS_SENSE`. ~~**Fifteen** GPIOs are spare (corrected 2026-10-18 — see below).~~
> **Superseded 2026-10-26:** seventeen are spare — see the next note.
>
> **Tentacle sync and breadboard expansion, 2026-10-26.** U11 is the ISP1807-LR-RS and
> every allocated port now has a module pad (see "Module pads" and the resolved section
> at the end). The module bonds out 46 ports; 29 are committed and **17 are spare, all on
> headers**: 11 on `J25` and 6 on the new `J27` breadboard header. `J28` brings out the
> six spare PCA9685 channels with `VACT`/`GND_MAIN`.
>
> **Later on 2026-10-26 every wire connector became a hand-fitted 2.54 mm header** (no
> JST). **On 2026-10-30 the four eye servos moved onto one shared 6-pin male header, `J22`;**
> each wing keeps its own 3-pin header (`J23`, `J31`). The PCA9685 table below gives the pin of
> each. No MCU port moved.

## Analog

| Signal | Pin | Note |
|---|---|---|
| `VBUS_SENSE` | `P0.04` | **fixed** — AIN2. Was `VBAT_EEG_SENSE`; renamed with the powerbank change. Same R7/R10/C10 divider (100k/100k halves 5 V to 2.5 V). Senses cable/bank sag, not state of charge. ~~Below ~4.6 V during a move the supply is sagging, and that is what the low-voltage cut-out acts on.~~ **Superseded 2026-10-26:** two checks read it, both in netlist section 3 (and design-decisions §9): the **sag guard** during a move (~4.6 V: stop the servos, dim the stones; threshold and debounce set on the bench, because a wing start alone can dip V5 to ~4.5 V on a 1 m lead) and the **idle cutout** with `ACT_EN` low (trip 4.5 V: finish the current card, then keep the actuators off; release 4.8 V). |

## ADS1299 SPI (SPIM3)

*Any SPIM will do: the ADS1299 read needs about 4 MHz, and register traffic must stay at 4 MHz or below so each byte keeps its tSDECODE gap (SBAS499C 9.5.3.1; the old reason here, that the read needed 32 MHz, was wrong). Grouped on P1 so the whole bus can be routed as one bundle away from the analog front end.*

| Signal | Pin | Note |
|---|---|---|
| `ADS_SCLK` | `P1.13` |  |
| `ADS_MOSI` | `P1.14` |  |
| `ADS_MISO` | `P1.15` |  |
| `ADS_CS` | `P1.12` |  |
| `ADS_DRDY` | `P1.11` | needs a dedicated GPIOTE IN channel - fires at the sample rate |

## ADS1299 control

| Signal | Pin | Note |
|---|---|---|
| `ADS_START` | `P1.10` | 100k pull-down `R12` to GND_EEG |
| `ADS_RESET` | `P1.09` | 100k pull-down `R13` to GND_EEG, so this stays low until firmware drives it (review B5, done; an earlier note called it R27) |
| `ADS_PWDN` | `P1.08` | 100k pull-down `R14` to GND_EEG, for the same reason (review B5, done; an earlier note called it R28) |

## QSPI flash

*Same mapping as the nRF52840-DK, so the QSPI driver examples work unmodified.*

| Signal | Pin | Note |
|---|---|---|
| `QSPI_SCK` | `P0.19` |  |
| `QSPI_CS` | `P0.17` |  |
| `QSPI_IO0` | `P0.20` |  |
| `QSPI_IO1` | `P0.21` |  |
| `QSPI_IO2` | `P0.22` |  |
| `QSPI_IO3` | `P0.23` |  |

## I2C (TWIM0)

*TWIM0. Do not also use SPIM0 - they share an instance.*

| Signal | Pin | Note |
|---|---|---|
| `I2C_SDA` | `P0.26` | `R37` 10k pull-up; also on `J27.9` |
| `I2C_SCL` | `P0.27` | `R38` 10k pull-up; also on `J27.10` |

On the bus: `U16` LSM6DS3TR-C at 0x6A and `U22` PCA9685 at 0x40 (All-Call 0x70; 0x00 is
its general-call reset). Breadboard parts on `J27` share it — do not add pull-ups.

## E-ink SPI (SPIM2)

*SPIM2, write-only. Slow, so placement convenience wins over pin choice.*

| Signal | Pin | Note |
|---|---|---|
| `EPD_SCK` | `P0.08` |  |
| `EPD_MOSI` | `P0.15` |  |
| `EPD_CS` | `P0.16` |  |
| `EPD_DC` | `P0.24` |  |
| `EPD_RST` | `P0.25` | held LOW through every baseline and reading — on the e-paper module this also powers it off |
| `EPD_BUSY` | `P1.00` | slow input; shares the GPIOTE PORT event |

## Outputs

| Signal | Pin | Note |
|---|---|---|

The haptic no longer consumes a GPIO — it runs from PCA9685 channel `LED8` through
`Q3` (AO3400A) with a `D21` (SS34) flyback. See netlist section 8.

## PCA9685 channels (U22)

*Not MCU pins, but this is where the servos, status LEDs and haptic went. `U22` is on
the I2C bus at 0x40, powered from 3V3_MAIN / GND_MAIN. `PWM_OE` (`P1.07`) disables every
output; `ACT_EN` (`P1.06`) cuts VACT.*

| Signal | Channel | Note |
|---|---|---|
| `SERVO_EYE_1` | `LED0` | `J22.3` — eye servo 1 |
| `SERVO_EYE_2` | `LED1` | `J22.4` — eye servo 2 |
| `SERVO_EYE_3` | `LED2` | `J22.5` — eye servo 3 |
| `SERVO_WING_L` | `LED3` | `J23.1` — left wing |
| `SERVO_WING_R` | `LED4` | `J31.1` — right wing |
| `STAT1_DRV` | `LED5` | `R48` 1k → `D18`, power/rail OK |
| `STAT2_DRV` | `LED6` | `R49` 1k → `D19`, reading in progress — lit during a reading, so full-on/full-off only then (see below) |
| `STAT3_DRV` | `LED7` | `R50` 1k → `D20`, fault |
| `HAPTIC_PWM` | `LED8` | `R51` → `Q3` gate; `Q3` drain is `HAPTIC_DRIVE`, the ERM low side, on `J14.3` (`J14` = 1 NC, 2 `VACT`, 3 `HAPTIC_DRIVE`) |
| `SERVO_EYE_4` | `LED9` | `J22.6` — eye servo 4. Added 2026-10-26 on the next spare channel, so the wing and status channels kept their numbers |
| `PWM10`–`PWM15` | `LED10`–`LED15` | spare, on the `J28` breadboard header, pins 3–8 |

The four eye servos share `J22`, a hand-fitted 1x06 2.54 mm **male** header: 1 `VACT`,
2 `GND_MAIN`, 3–6 signals. It is not in servo order, so label it `EYE` and mark pin 1: a 3-pin
wing plug on its pins 1–3 would put 5 V on the servo's signal pin. Each wing has its own 3-pin
**male** header in hobby-servo order, 1 signal, 2 `VACT`, 3 `GND_MAIN`: `J23` (left) and
`J31` (right). The stones' `J24` (1 `LED_D0`, 2 `VACT`, 3 `GND_MAIN`) and the ERM's `J14`
(1 NC, 2 `VACT`, 3 `HAPTIC_DRIVE`; the motor's two wires go on pins 2 and 3) use the same
order, so a plug in the wrong 3-pin header only ever lands signal on signal. The
electrode connectors are female sockets, so no electrode lead can mate with any of these.
~~Servo pins `J22.3`/`J22.4`, `J26.3`/`J26.4`, `J23.3`/`J23.4`: two servos per 5-pin JST-PH
socket, pin 1 `VACT`, pin 2 return.~~ **Superseded later on 2026-10-26** (user: 2.54 mm
headers "so I have options"): no JST parts remain.

During a reading the status LEDs are driven full-on or full-off only, never PWM-dimmed
(netlist section 3), so the PCA9685's own oscillator is the only switching current on
`GND_MAIN` beside the front end. Outside readings they can be dimmed freely.

`J28` (HAND, 1x08, actuator side): 1 `VACT`, 2 `GND_MAIN`, 3–8 `PWM10`–`PWM15`. The
outputs are 3.3 V logic and each sinks 25 mA / sources 10 mA, so drive a transistor for
anything heavier than an LED. `VACT` is the gated 5 V rail: it is off during every
reading, and anything on it counts in the 5 V 2 A budget (netlist section 3). `J28` is
the connector for add-ons that need actuator power: their current returns on `GND_MAIN`
and never crosses NT1 — as long as the breadboard keeps `J28`'s GND off the `J25`/`J27`
GND rails (see the `J27` notes below). (`J25` pin 14 no longer offers `VACT`.)

## Inputs / status

*All slow. These can share the GPIOTE PORT event rather than consuming one of the 8 IN channels - only ADS_DRDY needs a dedicated channel.*

| Signal | Pin | Note |
|---|---|---|
| `ACC_INT1` | `P1.01` | `U16` (LSM6DS3TR-C) INT1, push-pull, no pull resistor. Module pad 64 — bonded, whatever the sunstone `isp1807.py` comment says (see the resolved section at the end) |
| `BTN` | `P0.30` | internal pull-up; SW2 to GND_EEG |

## Debug

| Signal | Pin | Note |
|---|---|---|
| `SWDIO` | `SWDIO` | **fixed** — pad 28 → `J18.2` (Tag-Connect TC2030-CTX lands) |
| `SWCLK` | `SWCLK` | **fixed** — pad 30 (DS1807 calls it SWDCLK) → `J18.4` |
| `nRESET` | `P0.18` | **fixed** — pad 13, net `NRESET` → `J18.3` |
| `UART_TX` | `P1.04` | optional, and not a net of its own: P1.04 (pad 63) is wired to `J25.6` as `BRK_P1_04`, so a hardware UART uses it through the header |
| `UART_RX` | `P1.05` | optional, same: P1.05 (pad 54) is wired to `J25.7` as `BRK_P1_05` |

Debug output is SEGGER RTT over SWD, so the UART is not needed by default. `J18` is
1 VCC, 2 SWDIO, 3 nRESET, 4 SWCLK, 5 GND, 6 SWO (NC) — *[verify against the cable]*.

## Module pads

*Module pads, not GPIOs: fixed by the module, wherever it lands.*

| Signal | Pin | Note |
|---|---|---|
| `VCC` | `VCC` | **fixed** — pad 26, the module supply (DS1807 calls it VCC_nRF), on 3V3_MCU with `C50` 100 nF / `C51` 1 uF / `C52` 10 uF. Not `VDD`, as this table used to say. |
| `VBUS` | `VBUS` | **fixed** — pad 12, tied to GND_EEG. The nRF USB is unused and a floating USB regulator input is undefined; the sunstone Main Board does the same. |
| `GND` | `GND` | **fixed** — the ten VSS pads (1, 7, 14, 16, 18, 21, 23, 24, 25, 31), all GND_EEG |
| `D+` | `D+` | **fixed** — pad 8. USB, dedicated pins on the die; unused, left unconnected |
| `D-` | `D-` | **fixed** — pad 10; unused, left unconnected |
| `P0` | `P0.18` | **fixed** — pad 13, net `NRESET` → `J18.3`; same pin as nRESET |
| `OUT_ANT` | `OUT_ANT` | **fixed** — pad 20, the internal antenna |
| `OUT_MOD` | `OUT_MOD` | **fixed** — pad 22, the 50 ohm RF output. Bridged to `OUT_ANT` in copper (net `MCU_RF`), no 0R, as on the Main Board |

Pads 65–78 are NC: solder them to isolated copper. 45 of the 64 electrical pads are
interior (via-in-pad). Only `P0.00`/`P0.01` are not bonded out — they drive the module's
own 32.768 kHz crystal.

## Left free — all on headers since 2026-10-26

*46 ports are bonded out (all of P0 and P1 except `P0.00`/`P0.01`). 29 are committed —
the QSPI pins count, reserved for U12, and `P0.18` is kept for reset — so 17 are spare.
Every one is on a hand-fitted 2.54 mm header: 11 on `J25`, 6 on `J27`. The signals are
named `BRK_<port>` so the headers have real nets; they are spare pins, not committed
functions.*

### J25 breakout (`breakout_j25`)

`J25` (HAND, 1x14): 1 `3V3_MCU`, 2 `GND_EEG`, 3–13 below, 14 `GND_EEG` (pin 14 was `VACT`
until 2026-10-26).

| Signal | Pin | Note |
|---|---|---|
| `BRK_P0_02` | `P0.02` | `J25.3` — AIN0, spare analog |
| `BRK_P0_03` | `P0.03` | `J25.4` — AIN1, spare analog |
| `BRK_P0_31` | `P0.31` | `J25.5` — AIN7, spare analog |
| `BRK_P1_04` | `P1.04` | `J25.6` — spare digital; pad 63, bonded; UART TX if one is wanted |
| `BRK_P1_05` | `P1.05` | `J25.7` — spare digital; UART RX if one is wanted |
| `BRK_P0_29` | `P0.29` | `J25.8` — AIN5; freed 2026-10-18: was `PGOOD` (LM27762 PGOOD now goes to test pad TP10) |
| `BRK_P0_11` | `P0.11` | `J25.9` — freed by the audio cut (was `I2S_BCLK`) |
| `BRK_P0_12` | `P0.12` | `J25.10` — freed by the audio cut (was `I2S_LRCK`) |
| `BRK_P0_13` | `P0.13` | `J25.11` — freed by the audio cut (was `I2S_SDOUT`) |
| `BRK_P0_14` | `P0.14` | `J25.12` — freed by the audio cut (was `AMP_SD`) |
| `BRK_P0_07` | `P0.07` | `J25.13` — freed by the haptic-driver cut (was `HAPTIC_EN`) |

### J27 breadboard header (`breakout_j27`, added 2026-10-26)

Added on user request: expansion pins so a change can be tried on a breadboard.
`J27` (HAND, 1x11, logic side, GND_EEG like `J25`): 1 `3V3_MCU`, 2 `GND_EEG`, 3–8 below,
9 `I2C_SDA`, 10 `I2C_SCL`, 11 `GND_EEG`.

| Signal | Pin | Note |
|---|---|---|
| `BRK_P0_05` | `P0.05` | `J27.3` — AIN3; freed by the powerbank change (was `CHG_EEG`) |
| `BRK_P0_28` | `P0.28` | `J27.4` — AIN4; freed by the powerbank change (was `CHG_MAIN`) |
| `BRK_P1_02` | `P1.02` | `J27.5` — freed: was `FG_ALRT` (no fuel gauge) |
| `BRK_P1_03` | `P1.03` | `J27.6` — freed: was `PPG_INT` (no PPG sensor) |
| `BRK_P0_09` | `P0.09` | `J27.7` — NFC1: GPIO only after writing UICR `NFCPINS` = 0 (once, at flash time); keep it for slow signals |
| `BRK_P0_10` | `P0.10` | `J27.8` — NFC2: same |

Until 2026-10-26 these six were on no header: `P0.05`, `P0.28`, `P1.02` and `P1.03` were
meant for test pads that were never drawn, and `P0.09`/`P0.10` were left untouched as NFC.

- 3V3 comes off `U4` (ME6211): keep add-ons under ~50 mA. Corrected 2026-11-02 from ~200 mA:
  the limit is `U4`'s 250 mW, not its 500 mA. At 5.5 V in, the ~60 mA logic load plus 50 mA
  is about 240 mW. That current returns on `GND_EEG` through NT1 and stays powered
  during a reading (nothing gates it): keep `J27` loads quiet or unpowered during one.
  Anything heavier, or switching, belongs on `J28`.
- I2C is the crown's own bus, already pulled up: no pull-ups on the breadboard, and keep
  clear of 0x6A, 0x40 and 0x70 (0x00 is the PCA9685 general-call reset).
- Any of these ports can be UART, SPI, PWM or I2S: the nRF52840 maps peripherals to pins
  in software.
- `J25` and `J27` are on `GND_EEG`; `J28` is on `GND_MAIN`. The board joins the two only
  at NT1, so keep them on separate breadboard rails: a wire between them is a second
  join in parallel with NT1.

## Power sequencing

| Signal | Pin | Note |
|---|---|---|
| `ACT_EN` | `P1.06` | `U21` TPS22918 — gates VACT; HIGH = actuators powered, firmware drops it for every reading, and `R11` (100k pull-down) holds it low while the MCU is unpowered. Now the whole story: with the boost deleted there is no second switcher to disable, and ~~nothing in the MAIN domain switches during a measurement~~ no switching converter remains in the MAIN domain (corrected 2026-10-26: the PCA9685's 25 MHz oscillator still runs on 3V3_MAIN, and the status LEDs are full-on/full-off, not PWM-dimmed, during a reading — netlist section 3). The LM27762 charge pump in the clean domain still switches (corrected 2026-10-26; this note once said nothing on the board switches at all). |
| `PWM_OE` | `P1.07` | `U22.OE`, active LOW enables the PCA9685 outputs — the hard actuator kill. |

`VBUS_SENSE` (`P0.04`) used to be repeated in this table; it is in "Analog" above.

**`P1.07` is not spare** — it drives `U22.OE`. `P1.06` now drives `ACT_EN` (moved off `P0.30`, which `BTN` owns). An earlier version of this table
wrongly listed it as free and omitted `P1.04`/`P1.05`.

**`P0.11`–`P0.14` should stay adjacent and in I2S order** (`J25.9`–`J25.12`). The nRF52840 assigns
I2S pins through `PSEL` registers, so keeping them together means a future
off-board I2S module plugs into `J25` with no board change. *[verify the nRF52840
PS for MCK/SCK pin restrictions before relying on this.]*

`U12`'s QSPI pins are **reserved, not free** — the flash is DNP but its bus is
routed, so the pins stay committed in case it has to be hand-fitted later.

~~Fifteen pins are genuinely spare. `J25` carries eleven of them; `P0.05`, `P0.28`,
`P1.02` and `P1.03` go to test pads.~~ **Superseded 2026-10-26:** 46 ports are bonded
out, 29 are committed and 17 are spare (the 2026-10-18 count of fifteen left out the two
NFC pins). The test pads were never drawn; all 17 spares are on headers — 11 on `J25`,
6 on `J27`.

## Constraints respected

- `P0.00`/`P0.01` untouched — LFXO (32.768 kHz crystal). On the ISP1807 they drive the
  module's own crystal and are not bonded out.
- ~~`P0.09`/`P0.10` untouched — NFC, per the netlist; needs a UICR change to reuse~~
  **Superseded 2026-10-26:** they are on `J27.7`/`J27.8`; write UICR `NFCPINS` = 0
  before using them as GPIO
- `P0.18` is `nRESET` only (pad 13 → `J18.3`)
- `VBUS_SENSE` (was `VBAT_EEG_SENSE`) is on `P0.04` = **AIN2**, the only signal that must
  be analog-capable
- `ADS_DRDY` gets a dedicated GPIOTE IN channel; the three slow inputs (`ACC_INT1`,
  `BTN`, `EPD_BUSY`; an earlier note said seven) share the GPIOTE PORT event, so
  the 8-channel limit is not hit
- Debug is SEGGER RTT over SWD, so no UART pins are consumed by default

## Still needed before this can import — resolved 2026-10-26

~~These are **port names**, not module pad numbers. Once you pick a module, one lookup of
its pad map turns `P1.13` into a pad number and U11 is done.~~

**Resolved 2026-10-26.** The module is the ISP1807-LR-RS (U11, LCSC C5264268, consigned).
The pad map is the sunstone Main Board's: its footprint, copied into `Crown.pretty`, and
its `isp1807.py` PINMAP, checked against DS1807 R19 section 3 and Insight SiP's Eagle
library. It lives in `kicad_pinmap.py`. Every allocated pin has a pad, `netlist_check.py`
reports 0 errors, and `crown.net` imports into `hardware/electronics/pcb/EEG 1/EEG 1.kicad_pcb`.

The sunstone `isp1807.py` stops at pad 62 and says `P1.01` and `P1.04` are not bonded
out. That is wrong: `P1.04` is pad 63 and `P1.01` is pad 64. The allocation stands —
`ACC_INT1` on `P1.01`, `BRK_P1_04` on `P1.04` (`J25.6`).
