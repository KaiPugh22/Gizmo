# Sharing the panel with sunstone — parts to reuse

Source BOM: `/Users/kai/Code/Refugee-AR/hardware/sunstone/Main Board/output/main_board_bom_jlc.csv`
(2026-10-16, the newest). Read 2026-10-16.

**Why this matters:** every LCSC part number the crown shares with sunstone is a feeder already
loaded for that panel order. Shared lines cost **no extra extended-part fee** (~$3 each
otherwise) and need no separate sourcing. Designing the crown out of sunstone's existing part
numbers is close to free.

## Panel constraints — settled from `stackup.txt`

| | sunstone |
|---|---|
| Layers | **4** (F.Cu / In1 / In2 / B.Cu) |
| Thickness | **~1.59 mm** → the 1.6 mm standard |
| Dielectric | 7628 prepreg 0.21 mm, FR4 core 1.065 mm |
| Finish | **ENIG** |

The crown board must match all four to share the panel. 4-layer ENIG at 1.6 mm is what the EEG
front end wants anyway, so there is no compromise here.

## The MCU is already solved

**`ISP1807-LR-RS`, LCSC `C5264268`**, Insight SiP LGA-78 8×8 mm — an **nRF52840-based module**
with the antenna and both crystals integrated, pre-certified. So:

- The "bare chip vs module" risk is moot; this is already a module.
- A **footprint and symbol already exist** in the sunstone project (`isp1807.py`,
  `isp1807_footprint.py`) — reuse them rather than drawing new ones.
- The project's own definition references the full `P0.00`-`P1.15` range, so
  [gpio-allocation.md](gpio-allocation.md) maps straight across. **Confirm against the ISP1807
  datasheet which pads are actually brought out** — the module consumes some nRF pins internally
  for the DC/DC inductors and the antenna feed.

This also closes the gap flagged in §7 of the GPIO doc: pin *numbers* for U11 now come from an
existing footprint instead of needing a module pad map.

## Reuse directly — these reels are already on the order

| crown need | part | LCSC | package |
|---|---|---|---|
| MCU | ISP1807-LR-RS | `C5264268` | LGA-78 |
| 3V3_MCU LDO (U4) | ME6211C33M5 | `C82942` | SOT-23-5 |
| DVDD_ADS LDO (U5) | ME6211C33M5 | `C82942` | SOT-23-5 |
| **REF_BUS fan-out, 7× 100k** | 100k 1% | `C25741` | 0402 |
| electrode island jumpers R30-R36 | 0R | `C106228` | 0201 |
| LED data level shift (U13) | SN74LVC2T45DCUR | `C15741` | VSSOP-8 |
| I2C level translate, if needed | PCA9306 | `C33196` | VSSOP-8 |
| **actuator rail gating (see below)** | TPS22918DBV | `C131941` | SOT-23-6 |
| charge indicators D1/D2 | red LED | `C2286` | 0603 |
| LED series R6/R15 | 1k | `C11702` | 0402 |
| reverse protection; **haptic flyback D21** | SS34 | `C8678` | SMA |
| ferrite bead (was FB1/FB2, audio) | BLM18PG121SN1D | `C14709` | 0603 |
| P-FET switching | AO3401A | `C15127` | SOT-23 |
| N-FET switching; **haptic low side Q3** | AO3400A | `C20917` | SOT-23 |
| current sense | 1R | `C17928` | 1206 |
| 3V3 buck, if efficiency wanted | SY8089A1AAC | `C479074` | SOT-23-5 |

### Passive reels already loaded

| value | LCSC | package |
|---|---|---|
| 100nF 10V X5R | `C5142565` | **0201** |
| 1uF 25V X5R | `C52923` | 0402 |
| 4.7uF 16V X5R | `C19666` | 0603 |
| 10uF 25V X5R | `C15850` | 0805 |
| 22uF 25V X5R | `C45783` | 0805 |
| 10nF 50V X7R | `C15195` | 0402 |
| 20pF / 12pF / 47pF / 100pF C0G | `C1554` / `C1547` / `C1567` / `C1546` | 0402 |
| 4.7nF 50V X7R | `C1538` | 0402 |
| 100k / 10k / 2k / 1k / 200R / 22R | `C25741` / `C473048` / `C4109` / `C11702` / `C25087` / `C25092` | 0402 (10k is 0201) |
| 0R / 10R | `C106228` / `C106226` | 0201 |

**Package decision, resolved by this BOM:** sunstone mixes 0201 for high-count decoupling and
0402 for most resistors. Match that. It settles the earlier 0201-vs-0402 tension — use **0201
only for the 100nF decoupling** (where the reel is already loaded and the count is high) and
**0402 for everything else**, which keeps most of the board reworkable on a deadline.

**NOTE: the differential input filter (C89-C96) is NOT on this BOM as C0G.** `C1538` is
4.7nF **X7R**, not C0G (corrected 2026-10-18; an earlier note here wrongly called it a loaded
C0G value). X7R is microphonic across 24-bit inputs on a moving head, so `C89`-`C96` use
`C1518204` (4.7nF C0G, 0402), a new part. `C1538` is still fine for `C108`, a slew ramp.

## New parts the crown needs — not on this BOM

| need | note |
|---|---|
| **ADS1299** | the whole point; TQFP-64. Check LCSC stock — the 8-channel was unavailable, the 4-channel ADS1299-4PAGR was in stock as `C2651574` |
| ~~5 V boost~~ | **Moot since 2026-10-16** — the supply is an external USB powerbank, so 5 V arrives. No converter on the board at all. |
| ±2.5 V charge pump | if bipolar operation is kept (LM27762 or similar) |
| battery charger + fuel gauge | not in sunstone's BOM |
| WS2812-class LEDs | ×4 |
| JST connectors | electrodes, servos, LEDs, battery |
| e-ink FPC connector | **cannot be JST** — e-paper ships with an FPC tail only |

## One idea that falls out of their BOM

`TPS22918DBV` (`C131941`) is a load switch sunstone already uses. Put one on the actuator rail
and the "actuators silent during a reading" rule becomes **hardware-enforced** — cut the rail
rather than trusting firmware not to move a servo. That is a much stronger guarantee than a
software interlock, for one SOT-23-6 that costs nothing extra on this order.
