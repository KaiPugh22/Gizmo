# nRF52840 (U11) pin allocation

Provisional and meant to be reshuffled during placement. Anything marked **fixed** is not
free to move.

> **Audio was cut on 2026-10-16.** No I2S, no amplifier, no `DRV2605L`. That returned
> five pins (`P0.11`–`P0.14` and `P0.07`), taking the `J25` breakout from six spare
> GPIOs to eleven.
>
> **The supply became an external USB powerbank on 2026-10-16.** That deleted the
> boost (freeing `P1.06`) and the charger (freeing `P0.05` and `P0.28`), and
> repurposed `VBAT_SENSE` on `P0.04` as `VBUS_SENSE`. **Fifteen** GPIOs are spare (corrected 2026-10-18 — see below).

## Analog

| Signal | Pin | Note |
|---|---|---|
| `VBUS_SENSE` | `P0.04` | **fixed** — AIN2. Was `VBAT_EEG_SENSE`; renamed with the powerbank change. Senses cable/bank sag, not state of charge. |

## ADS1299 SPI (SPIM3)

*SPIM3 is the only instance that reaches 32 MHz, which the 8-channel read needs. Grouped on P1 so the whole bus can be routed as one bundle away from the analog front end.*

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
| `ADS_START` | `P1.10` |  |
| `ADS_RESET` | `P1.09` | review B5: make R27 a pull-DOWN so this stays low until firmware drives it |
| `ADS_PWDN` | `P1.08` | review B5: make R28 a pull-DOWN for the same reason |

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
| `I2C_SDA` | `P0.26` |  |
| `I2C_SCL` | `P0.27` |  |

## E-ink SPI (SPIM2)

*SPIM2, write-only. Slow, so placement convenience wins over pin choice.*

| Signal | Pin | Note |
|---|---|---|
| `EPD_SCK` | `P0.08` |  |
| `EPD_MOSI` | `P0.15` |  |
| `EPD_CS` | `P0.16` |  |
| `EPD_DC` | `P0.24` |  |
| `EPD_RST` | `P0.25` |  |
| `EPD_BUSY` | `P1.00` |  |

## Outputs

| Signal | Pin | Note |
|---|---|---|
| `LED_DATA_3V3` | `P0.06` | PWM/EasyDMA for the WS2812 chain; keep it away from the electrode traces |

The haptic no longer consumes a GPIO — it runs from PCA9685 channel `LED8` through
`Q3` (AO3400A) with a `D21` (SS34) flyback. See netlist section 8.

## Inputs / status

*All slow. These can share the GPIOTE PORT event rather than consuming one of the 8 IN channels - only ADS_DRDY needs a dedicated channel.*

| Signal | Pin | Note |
|---|---|---|
| `ACC_INT1` | `P1.01` |  |
| `BTN` | `P0.30` | internal pull-up; SW2 to GND_EEG |

## Debug

| Signal | Pin | Note |
|---|---|---|
| `SWDIO` | `SWDIO` | **fixed** |
| `SWCLK` | `SWCLK` | **fixed** |
| `nRESET` | `P0.18` | **fixed** |
| `UART_TX` | `P1.04` | optional - only if a hardware UART is wanted; else leave the pad unconnected |
| `UART_RX` | `P1.05` | optional - see UART_TX |

## Module pads

*Module pads, not GPIOs: fixed by the module, wherever it lands.*

| Signal | Pin | Note |
|---|---|---|
| `VDD` | `VDD` | **fixed** |
| `GND` | `GND` | **fixed** |
| `D+` | `D+` | **fixed** — USB, dedicated pins on the die |
| `D-` | `D-` | **fixed** |
| `P0` | `P0.18` | **fixed** — the netlist writes this as U11.P0.18/RESET - same pin as nRESET |

## Left free

| Pin | For |
|---|---|
| `P0.02` | AIN0 - spare analog |
| `P0.03` | AIN1 - spare analog |
| `P0.31` | AIN7 - spare analog |
| `P1.04` | spare digital |
| `P1.05` | spare digital |

| `P0.11` | freed by the audio cut (was `I2S_BCLK`) |
| `P0.12` | freed by the audio cut (was `I2S_LRCK`) |
| `P0.13` | freed by the audio cut (was `I2S_SDOUT`) |
| `P0.14` | freed by the audio cut (was `AMP_SD`) |
| `P0.07` | freed by the haptic-driver cut (was `HAPTIC_EN`) |
| `P0.05` | freed by the powerbank change (was `CHG_EEG`) |
| `P0.28` | freed by the powerbank change (was `CHG_MAIN`) |
| `P1.02` | freed: was `FG_ALRT` (no fuel gauge) |
| `P1.03` | freed: was `PPG_INT` (no PPG sensor) |
| `P0.29` | freed: was `PGOOD` (now a test pad); on `J25.8` |
| `P0.09` | NFC1 - usable only with a UICR change |
| `P0.10` | NFC2 - same |

## Power sequencing

| Signal | Pin | Note |
|---|---|---|
| `ACT_EN` | `P1.06` | `U21` TPS22918 — gates VACT. Now the whole story: with the boost deleted there is no second switcher to disable, and nothing on this board switches at all during a measurement. |
| `PWM_OE` | `P1.07` | `U22.OE`, active LOW enables the PCA9685 outputs — the hard actuator kill. |
| `VBUS_SENSE` | `P0.04` | AIN2. Same R7/R10/C10 divider. No cell state-of-charge to read any more, but it detects a sagging cable or a near-empty bank, which is what the low-voltage cutout should act on now. |

**`P1.07` is not spare** — it drives `U22.OE`. `P1.06` now drives `ACT_EN` (moved off `P0.30`, which `BTN` owns). An earlier version of this table
wrongly listed it as free and omitted `P1.04`/`P1.05`.

**`P0.11`–`P0.14` should stay adjacent and in I2S order.** The nRF52840 assigns
I2S pins through `PSEL` registers, so keeping them together means a future
off-board I2S module plugs into `J25` with no board change. *[verify the nRF52840
PS for MCK/SCK pin restrictions before relying on this.]*

`U12`'s QSPI pins are **reserved, not free** — the flash is DNP but its bus is
routed, so the pins stay committed in case it has to be hand-fitted later.

Fifteen pins are genuinely spare. `J25` carries eleven of them; `P0.05`, `P0.28`,
`P1.02` and `P1.03` go to test pads.

## Constraints respected

- `P0.00`/`P0.01` untouched — LFXO (32.768 kHz crystal)
- `P0.09`/`P0.10` untouched — NFC, per the netlist; needs a UICR change to reuse
- `P0.18` is `nRESET` only
- `VBAT_EEG_SENSE` is on `P0.04` = **AIN2**, the only signal that must be analog-capable
- `ADS_DRDY` gets a dedicated GPIOTE IN channel; the seven slow status inputs can share
  the GPIOTE PORT event, so the 8-channel limit is not hit
- Debug is SEGGER RTT over SWD, so no UART pins are consumed by default

## Still needed before this can import

These are **port names**, not module pad numbers. Once you pick a module, one lookup of
its pad map turns `P1.13` into a pad number and U11 is done.
