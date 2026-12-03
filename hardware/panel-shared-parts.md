# Sharing the panel with sunstone — parts to reuse

Source BOM: `/Users/kai/Code/Refugee-AR/hardware/sunstone/Panel 1/panel/panel_bom_jlc.csv`, the
**whole panel**: 1 × Main Board + 1 × Polariser v2 + 4 × GM4108, 83 lines (generated
2026-10-16 by `panel/panel_bom.py`). Re-derived 2026-10-26; updated 2026-10-30 for the 0201
change.

> **Superseded source:** until 2026-10-26 this file read only the Main Board's
> `sunstone/Panel 1/Main Board/output/main_board_bom_jlc.csv`. That missed every code the
> Polariser v2 and GM4108 boards bring onto the same panel
> (see [tentacle-bom-check.md](tentacle-bom-check.md)). Everything below is redone
> against the whole panel.

**Why this matters:** every LCSC part number the crown shares with the panel is a feeder
already loaded for that order. Shared lines cost **no extra part fee** and need no separate
sourcing. The fee is **$1.50 per unique part number, basic or extended** (this account's JLC
Standard assembly; sunstone's `panel_bom.py` uses $1.53). Designing the crown out of the
panel's existing part numbers is close to free.

**Where the crown stands (2026-11-02, `netlist_check.py`):** 30 unique JLC-placed part numbers. 12 are already on the panel; **18 are new = $27.00**. The list is in netlist section 9.

*Superseded, 2026-10-31 evening, `netlist_check.py`:* 28 unique JLC-placed part numbers. 17 are already on the panel; **11 are new = $16.50**: the morning's 10 plus C840093 (the electrode and USB ESD arrays). *(Earlier the same day: 25 codes, 10 new = $15.00.)* The 2026-10-31 cut removed the haptic lines listed below (`D21`, `Q3`), and the mentions of `J12`, `J14`, `J27` and `J28` in this file predate it. 81 of the 103 resistors and capacitors are 0201.

*Superseded, 2026-10-30:* 27 unique JLC-placed part
numbers. 17 are already on the panel; **10 are new = $15.00**. U11 (the MCU) is consigned,
so it is not one of the 27. 86 of the 108 resistors and capacitors are 0201. Per-designator
values, packages, LCSC codes and fit live in [parts.csv](parts.csv).
*(Superseded: before the 0201 change on 2026-10-30 this said 28 codes, 22 on the panel, 6 new
= $9.00. Earlier on 2026-10-26 it said 30 codes, 8 new = $12.00. The two lines that went then
were the JST-PH connectors `C295747` and `C265104`; every wire connector is now a hand-fitted
2.54 mm header by user decision - see "New parts" below.)*

> **Not updated on 2026-10-30.** Review of the 0201 change may still move the red LEDs (D1,
> D18-D20), so their rows below keep their earlier text. `parts.csv` has their current values.

## Panel constraints — settled from `stackup.txt`

(`sunstone/Panel 1/Main Board/stackup.txt`; every board on the panel shares it.)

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
- **Footprint and pad map: reused (2026-10-26).** The Main Board's footprint is copied into
  `Crown.pretty/Insight_ISP1807-LR_LGA-78_8x8mm.kicad_mod`, and the pad map is the sunstone
  `isp1807.py` PINMAP, now in `kicad_pinmap.py`.
- ~~Confirm against the ISP1807 datasheet which pads are actually brought out.~~
  **Resolved 2026-10-26:** every P0 and P1 port pin is bonded out except `P0.00`/`P0.01`,
  which drive the module's own 32 kHz crystal (DS1807 R19 section 3, and Insight SiP's Eagle
  library `sunstone/Panel 1/Main Board/vendor/ISP1807LR_Int.lbr`). `P1.04` is pad 63 and `P1.01` is
  pad 64. The sunstone `isp1807.py` comment saying those two are not bonded out is wrong, so
  the [gpio-allocation.md](gpio-allocation.md) allocation stands unchanged.
- **JLC stock is 0.** The module is on the panel BOM but still has to be consigned: four
  modules, two crowns plus two Main Boards on a two-panel order (fit CONSIGN in parts.csv).

This also closes the gap flagged in the "Still needed before this can import" section of the
GPIO doc: pin *numbers* for U11 now come from an existing footprint instead of needing a
module pad map.

## Reuse directly — these reels are already on the order

Re-derived 2026-10-26 from parts.csv against the whole panel. "Brought by" is the panel
board that puts the reel on the order: MB = Main Board, POL = Polariser v2, GM = GM4108.
Passives are in the next table.

| crown use | part | LCSC | package | brought by |
|---|---|---|---|---|
| MCU U11 (consigned, JLC stock 0) | ISP1807-LR-RS | `C5264268` | LGA-78 | MB |
| 3V3_MCU / DVDD_ADS / 3V3_MAIN LDOs (U4, U5, U23) | ME6211C33M5 | `C82942` | SOT-23-5 | MB |
| **IMU U16** (accel + gyro, I2C 0x6A; replaced the LIS3DH) | LSM6DS3TR-C | `C967633` | LGA-14 2.5×3 | **POL only** |
| LED data level shift (U13) | SN74LVC2T45DCUR | `C15741` | VSSOP-8 | MB |
| **actuator rail gating U21 (see below)** | TPS22918DBV | `C131941` | SOT-23-6 | MB |
| power LED D1; status LEDs D18-D20 | red LED | `C2286` | 0603 | MB |
| **haptic flyback D21** | SS34 | `C8678` | SMA | MB |
| **haptic low side Q3** | AO3400A | `C20917` | SOT-23 | MB, POL |

**The panel dependency (2026-10-30).** Nothing on the crown depends on the GM4108 boards now.
Five codes are on the panel **only because of Polariser v2**: `C967633` LSM6DS3TR-C, `C473482`
1M, `C15525` 10uF 6.3V, `C270361` 1k5 and `C270366` 100R. If that board leaves the panel order,
those become new lines. `netlist_check.py` reads the panel BOM, so re-running it moves the
count on its own.

- **GM4108 leaves: +0 lines.**
- **Polariser v2 leaves: +5 lines (+$7.50)** - `C967633` (U16), `C473482` (R25), `C15525` (C6,
  C7, C8, C52, C114), `C270361` (R6, R48-R51, R63) and `C270366` (R15). R25 1M → **887k
  `C423411`** (0201, MB) is a zero-fee fallback for one of them: with C42 (1nF) the bias pole
  moves from ~159 Hz to ~179 Hz, and the cost drops to +4 lines (+$6.00).

*Superseded 2026-10-30, the state on 2026-10-26:* three codes the crown used were on the panel
**only because of the GM4108 boards**: `C25905` 5.1k, `C25792` 47k, `C307331` 100nF 50V. Two
were there **only because of Polariser v2**: `C967633` LSM6DS3TR-C and `C473482` 1M.

- ~~**GM4108 leaves: +3 lines (+$4.50)** - `C25905` (R53, R56, R65), `C25792` (R62, R63) and
  `C307331` (C20, C28-C33, C63-C66, C113). The only Main Board fallback is for `C25905`:
  the 5.1k Rd → a 2k + 2k + 1k chain per CC line. R65 (the LM27762 FB- 5.1k) is on
  `C25905` too, so the chain saves that line **only if R65 changes as well**. `C25792` and
  `C307331` become new lines either way, so the GM4108 leaving costs at least +2 lines
  (+$3.00) even with both changes.~~
- ~~**Polariser v2 leaves: +2 lines (+$3.00)** - `C967633` (U16) and `C473482` (R25). R25 1M →
  **887k `C423411`** (0201, MB) is the zero-fee fallback: with C42 (4.7nF) the bias pole
  moves from ~34 Hz to ~38 Hz, and U16 is then the only new line (+$1.50, not +$3.00).~~

*Superseded 2026-10-26 (later the same day):* this paragraph used to list four GM4108-only
codes, the fourth being `C25744` 10k 0402 (R37, R38, R52), with "10k → `C473048`" as its
fallback. That fallback is now applied. R37, R38 and R52 are on the 0201 `C473048` (MB, POL),
because the GM4108's own source (`gm4108_foc.py`) says its 10k goes to `C473048` if that board
is ever reworked, so `C25744` could leave the panel even with the GM4108 still on it.
The crown no longer uses `C25744`.

On the panel and free to use, but **not on the crown today**: PCA9306 `C33196` (I2C level
translate, MB), AO3401A `C15127` (P-FET, MB/GM), 1R 1206 `C17928` (current sense, MB/GM),
SY8089A1AAC `C479074` (3V3 buck, MB), ferrite beads BLM18PG121SN1D `C14709` (MB) and
BLM15AX601SN1D `C76886` (POL), 0R `C106228` 0201 and `C17888` 1206 (MB).

Rows that used to be in this table, **removed 2026-10-26** because the parts are no longer
on the crown:

- ~~electrode island jumpers R30-R36, 0R `C106228`~~ — the pogo islands belonged to the v1
  flex design; the v2 rigid board has no R30-R36.
- ~~charge indicators D1/D2~~ — the charger went with the powerbank decision (2026-10-16).
  D1 survives as the power LED (with R6); D2 is gone.
- ~~LED series R6/R15, 1k~~ — R6 is 1k (power LED), but **R15 is 22R** `C25092`, the series
  resistor on the suit-stone data line. 1k `C11702` also serves R48-R50 (status LEDs) and
  R51 (Q3 gate). *Superseded 2026-10-30:* R6, R48-R50 and R51 are 1k5 `C270361`, and R15 is
  100R `C270366`, so the crown no longer uses `C11702` or `C25092`.
- ~~SS34 for reverse protection~~ — the crown has no reverse-protection diode; its only SS34
  is the D21 flyback.
- ~~ferrite bead FB1/FB2 (audio)~~ — audio was cut on 2026-10-16.

### Passive reels already loaded

Every resistor and capacitor reel on the whole panel (inductors and ferrite beads left out).
The last column gives the crown parts that use it (from parts.csv); "-" means none yet.
Crown use updated 2026-10-30: after the 0201 change most 0402 reels here have none.

| value | LCSC | package | brought by | crown use |
|---|---|---|---|---|
| 100nF 10V X5R | `C5142565` | **0201** | MB, POL | C10, C50, C63-C66, C87, C88, C97, C107, C112 |
| 100nF 50V X7R | `C307331` | 0402 | GM only | - (2026-10-30: C20, C28-C33, C113 moved to the 0201 `C76939`, C63-C66 to `C5142565`) |
| 1uF 25V X5R | `C52923` | 0402 | MB, GM | C18, C22-C27, C109 (2026-10-30: C5, C9, C17, C19, C51, C110 moved to the 0201 `C335106`, a new line) |
| 4.7uF 16V X5R | `C19666` | 0603 | MB | - (2026-11-02: C12 and C111 moved to 22uF 10V `C86295`, a new line) |
| 10uF 25V X5R | `C15850` | 0805 | MB | C15 (2026-10-30: C6, C7, C8, C52, C114 moved to `C15525`) |
| 22uF 25V X5R | `C45783` | 0805 | MB, GM | C13, C14, C105, C21 |
| 10uF 6.3V X5R | `C15525` | 0402 | **POL only** | C6, C7, C8, C52, C114, C115, and since 2026-11-02 C117, C118 |
| 10uF 50V X5R | `C13585` | 1206 | GM | - |
| 47nF 50V X7R | `C1622` | 0603 | GM | - |
| 10nF 50V X7R | `C15195` | 0402 | MB, GM | - |
| 4.7nF 50V X7R | `C1538` | 0402 | MB | - (2026-10-30: C108 moved to the 1nF C0G `C161371`) |
| 1nF 50V X7R | `C1523` | 0402 | GM | - |
| 20pF / 12pF / 47pF / 100pF C0G | `C1554` / `C1547` / `C1567` / `C1546` | 0402 | MB | - |
| **1M** | `C473482` | **0201** | **POL only** | R25 (bias feedback) |
| 887k | `C423411` | 0201 | MB | - (fallback for R25 if Polariser v2 leaves; pole ~179 Hz with C42 1nF) |
| 100k 1% | `C25741` | 0402 | MB, GM | - (2026-10-30: its 34 parts moved to the 0201 `C106224`, a new line: electrode P legs R16-R23, **REF_BUS N legs R41-R47**, bias limiter R26/R68/R69, LM27762 dividers, pull-ups and pull-downs) |
| 47k | `C25792` | 0402 | GM only | - (2026-10-30: LM27762 divider re-solved) |
| 10k | `C25744` | 0402 | GM only | - (R37, R38, R52 moved off it, 2026-10-26) |
| 10k | `C473048` | **0201** | MB, POL | R37, R38 (I2C), R52 (Q3 gate), R61 (LM27762 FB+) |
| 5.1k | `C25905` | 0402 | GM only | - (2026-10-30: R53, R56, R65 moved to the 0201 `C270344`, a new line) |
| 2k | `C4109` | 0402 | MB | - (2026-10-30: R61 is 10k) |
| 1k5 | `C270361` | 0201 | **POL only** | R6, R48-R50 (LEDs), R51 (Q3 gate), R63 (LM27762 FB+) |
| 1k | `C11702` | 0402 | MB, GM | - (2026-10-30: R6, R48-R51 moved to 1k5) |
| 330R | `C25104` | 0402 | GM | - |
| 200R | `C25087` | 0402 | MB | - (optional U21.QOD series resistor) |
| 120R | `C25079` | 0402 | GM | - |
| 100R | `C270366` | 0201 | **POL only** | R15 (LED data) |
| 22R | `C25092` | 0402 | MB | - (2026-10-30: R15 is 100R) |
| 10R | `C106226` | 0201 | MB, POL | - |
| 1R | `C17928` | 1206 | MB, GM | - |
| 0R | `C106228` / `C17888` | 0201 / 1206 | MB | - |

The earlier "100k / 10k / ... 0402 (10k is 0201)" row was wrong: **both** 10k reels are on
the panel, `C473048` 0201 (MB, POL) and `C25744` 0402 (GM4108). ~~The crown uses the
0402.~~ *Superseded 2026-10-26:* the crown uses the 0201 `C473048`, the one that does not
depend on the GM4108 (see "The panel dependency" above).

R59 (100R keep-alive load) is in no row: it is DNP, hand-fit only if the powerbank still cuts
out, on a **1206** land (a 500 mW part, for example `C3013376`) because it dissipates 250 mW
continuously. It has no LCSC code. *(A 2512 land until 2026-10-30.)*

**Package rule (2026-10-30, user decision, to shrink the board): 0201 wherever possible.** This
replaces "0201 only for the 100nF decoupling", whose reason was hand rework. Every resistor is
0201 except the DNP R59 (250 mW, 1206). *Corrected 2026-11-02: also except R76, R77 and R82 to
R85 (0402) and R78, R79 (1206).* These capacitors stay bigger:

- **C22-C27, C109: 1uF 25V 0402** (`C52923`). 0201 1uF exists up to 16 V but keeps less of its
  value at 5 V of bias, and C109 also sees the hot-plug ring on VBUS.
- **C18: 1uF 25V 0402** (`C52923`). VCAP3 is reported about 6.9 V above AVSS, so never a 6.3 V part.
- **C12, C111: 22uF 10V 0603** (`C86295`, corrected 2026-11-02 from 4.7uF 16V `C19666`). C12 is on VBUS_DAMP, not V5; C111 is on V5. C117 and C118 are now 10uF 6.3V 0402 on V5, whose modelled worst is 6.01 V (netlist section 1).
- **C15: 10uF 25V 0805** (`C15850`). It must keep 2uF at 5 V of bias.
- **C13, C14, C105, C21: 22uF 25V 0805** (`C45783`). Bulk at 4.5-5 V; no smaller part is proven
  to hold it.
- **C6, C7, C8, C52, C114, C115, C117, C118: 10uF 6.3V 0402** (`C15525`). No 10uF 0201 exists.
- **C16: 100uF tantalum, EIA-3528** (`C7196`). Nonferroelectric, by datasheet.

The LEDs are left out of this list for now (see the note at the top of this file). Values changed so the small parts come off panel reels: R6 and R48-R51 from 1k to 1k5
(LEDs about a third dimmer), R15 from 22R to 100R, and the LM27762 divider re-solved (see "New
parts" below).

*Superseded 2026-10-30, kept as history:*

**Package decision, resolved by this BOM:** sunstone mixes 0201 for high-count decoupling and
0402 for most resistors. Match that. It settles the earlier 0201-vs-0402 tension — use **0201
only for the 100nF decoupling** (where the reel is already loaded and the count is high) and
**0402 for everything else**, which keeps most of the board reworkable on a deadline.
**Amended 2026-10-26:** two exceptions. R25 (1M) is 0201, because the only 1M reel on the
panel is Polariser v2's `C473482`; ~~it is the crown's one 0201 resistor~~ *(superseded later
the same day: R37, R38 and R52 are 0201 too)*. And a 100nF that sees the 5 V analog span is
the 50 V 0402 `C307331`, not the 10 V 0201. Bulk caps stay 0603/0805 and the LEDs 0603, as
in the tables.

**Rule on 2026-10-26 (superseded 2026-10-30).** 0201 for the 100nF decoupling, 0402 for everything
else, with these stated exceptions, all taken from the panel reels:

- **R25 1M is 0201**, because the only 1M reel on the panel is Polariser v2's `C473482`.
- **R37, R38, R52 10k are 0201** (`C473048`, MB + POL), so they do not depend on the GM4108's
  0402 `C25744`.
- **A 100nF that sees the 5 V analog span is 0402** `C307331` (50 V), not the 10 V 0201.
- **4.7uF and up are larger:** 4.7uF 0603 (`C19666`), 10uF and 22uF 0805 (`C15850`,
  `C45783`), and the C16 100uF tantalum, EIA-3528 (`C7196`, a new line).
- The LEDs are 0603 and the DNP R59 land is 2512.

Every other passive (the 1uF caps, the 4.7nF caps, every other resistor) is 0402.

**NOTE: the differential input filter (C89-C96) is NOT on the panel as C0G.** `C1538` is
4.7nF **X7R**, not C0G (corrected 2026-10-18; an earlier note here wrongly called it a loaded
C0G value). X7R is microphonic across 24-bit inputs on a moving head, so since 2026-10-30
`C89`-`C96` use `C161371` (1nF 25V C0G, 0201), a new part (C96 is DNP with the CH8 witness).
1nF is the largest C0G made in 0201. Across the 100k legs it gives a 796 Hz pole. C42, the
bias feedback cap, uses the same part: with R25 1M the bias pole is ~159 Hz. So does C108,
U21's CT: the ramp is ~2.9 ms at 5 V. Checked against the whole panel on 2026-10-26: every
nF-range capacitor on it is X7R (`C1523`, `C1538`, `C15195`, `C1622`), and its only C0G
parts are pF values, so the filter part stays a new line.
*(Superseded 2026-10-30: these were `C1518204`, 4.7nF C0G 0402, with a 169 Hz filter pole and a
~34 Hz bias pole, and `C108` was the X7R `C1538` with a ~13 ms ramp.)*

## New parts the crown needs — not on the panel

Re-derived 2026-10-30. `netlist_check.py` lists **10 new lines = $15.00**: `C476817`,
`C473398`, `C393939`, `C113952`, `C7196`, `C161371`, `C106224`, `C270344`, `C76939`,
`C335106`. Stock figures are from the 2026-08-14 JLC snapshot — re-check them live before
ordering. *(Superseded: on 2026-10-26 this listed 6 new lines = $9.00, with `C1518204` in place
of the last five. The 0201 change added four net, because the panel has no 0201 in those
values. Earlier on 2026-10-26 it listed 8 new lines = $12.00, with the JST-PH sockets
`C295747` and `C265104`. Both were dropped when the user made every wire connector a
hand-fitted 2.54 mm header - see the connector row below.)*

| need | note |
|---|---|
| **ADS1299** | the whole point. **ADS1299IPAGR `C476817`**, the 8-channel part, TQFP-64, 1,399 in stock. The crown needs 8 channels: CH5-CH7 are wired (CH7 is the gaze pair), and the 4-channel ADS1299-4PAGR `C2651574` cannot provide them. ~~the 8-channel was unavailable~~ was wrong: the zero-stock listing is a duplicate, `C22400013` — avoid it. |
| ~~5 V boost~~ | **Moot since 2026-10-16** — the supply is an external USB powerbank, so 5 V arrives. No converter on the board at all. |
| ±2.5 V charge pump | **LM27762DSSR `C473398`** (U6), WSON-12 2×3. Feedback dividers re-solved in 0201 on 2026-10-30: R60 100k + R61 10k over R62 100k + R63 1k5 gives +2.500 V, R64 100k + R65 5.1k over R66 100k gives -2.502 V, span 5.003 V. *Superseded:* ~~Its feedback dividers come from panel reels (100k, 2k, 47k, 5.1k).~~ |
| ~~battery charger + fuel gauge~~ | **Gone since 2026-10-16** — no cell, so no charger, fuel gauge or battery JST. |
| ~~WS2812-class LEDs ×4~~ | **Off-board since 2026-10-26** — the suit stones hang off J24, so D14-D17 are deleted. U13 and R15 (both panel parts) drive their data line. |
| ~~JST connectors~~ → wire connectors | **No line: hand-fitted 2.54 mm THT** (user decision, later on 2026-10-26: "maybe make them 2.54mm headers then I have options"). **9 × 1×02 FEMALE sockets** for the electrodes and earlobe clips (J6-J11, J16, J17 HAND; J12 DNP), male-pin leads. **1 × 1×06 MALE header** J22 for all four eye servos (1 VACT, 2 GND_MAIN, 3-6 signals; shared power and ground since 2026-10-30). **4 × 1×03 MALE headers**: wings J23 (L), J31 (R), servo order 1 signal, 2 VACT, 3 GND_MAIN; stones J24 (1 LED_D0); ERM J14 = 1 NC, 2 VACT, 3 HAPTIC_DRIVE. Plus the male J5, J25, J27, J28. **The gender split is the electrode safety barrier:** electrodes female, everything else male, so an electrode lead cannot meet VACT at any offset and a servo or stone plug cannot enter an electrode socket. That closes the old offset-insertion item. The actuator holes also take keyed 2.54 mm housings (KF2510 / KK 254), and any hole takes soldered wires. Keyed housings do NOT suit the electrodes: they put male pins on the board, which removes the barrier. The panel carries no 2.54 mm header or socket, so machine-placing them would add 2 lines. *Superseded:* JST-PH SMD right-angle, 2 A per contact, 13 sockets, two new lines - ~~S2B-PH-SM4-TB `C295747` ×8 (electrodes; J12 DNP) and S5B-PH-SM4-TB `C265104` ×5 (J14, J22, J23, J24, J26), pin 1 VACT, pin 2 return, eye servos 2 + 2 on J22/J26~~. |
| ~~e-ink FPC connector~~ | **Superseded 2026-10-26 (user decision: header, not FPC).** J5 is a hand-fitted 1×08 2.54 mm male header to a Waveshare-style 1.54 in e-paper module *(corrected 2026-11-02: confirmed by the owner, 2.9 in 128 × 296 four-colour, about 33 s refresh; the 1.54 in text is history)*, which carries its own booster. Hand-fit, so not a JLC line. ("Cannot be JST — e-paper ships with an FPC tail only" was true of a bare panel, not of the module.) |
| USB-C receptacle | **TYPE-C16PIN `C393939`** (J1). The panel's 24P Amphenol `C5119948` (MB) would save the $1.50 line but costs about $1.27 more per unit. |
| USB inlet TVS | **SMAJ5.0A `C113952`** (D22). The panel's SMAJ24A (GM) stands off 24 V, far too high for a 5 V inlet. |
| VCAP1 | **100 uF tantalum `C7196`** (C16). SBAS499C wants a nonferroelectric VCAP1 on a moving head. |
| input filter + bias feedback + U21 CT | **1nF C0G 0201 `C161371`** (C89-C95, C42, C108; C96 DNP). See the note above. *Superseded 2026-10-30:* ~~**4.7nF C0G `C1518204`** (C89-C95, C42)~~. |
| 100k 0201 | **`C106224`** (35 fitted parts, R24 DNP): the electrode legs, bias limiter, pull-ups, pull-downs and dividers. Replaces the panel's 0402 `C25741`. 15,985 in the snapshot, the thinnest stock of the new lines. |
| 5.1k 0201 | **`C270344`** (R53, R56 USB-C Rd, R65 LM27762 FB-). Replaces the panel's 0402 `C25905`. |
| 100nF 25V 0201 | **`C76939`** (C20, C28-C33, C113, which see the 5 V span). Replaces the panel's 0402 `C307331`. |
| 2.2uF 10V 0201 | **`C335106`** (C5, C9, C17, C19, C51, C110). Replaces the panel's 0402 `C52923` on these parts. Confirm on Murata's DC-bias curve: C9 is about 0.44 uF at 5 V on a same-size Samsung sibling curve (corrected 2026-11-02 from about 1 uF), and C110 needs the ME6211's 1uF at 3.3 V. |

Not JLC lines, so no fee: U11 (consigned), and the 5 `HAND` rows in parts.csv - J5 (1×08),
J6 (2×08 female), J18 (2×05), J22 (2×06) and J24 (1×06). *2026-11-08: U22 PCA9685PW is JLC-placed
now (`C2678753`, a new panel line), at Kai's request.* F1 is a JLC
line now, `C883162`, one of the 18 new lines. *Corrected 2026-11-02: this listed 21 `HAND` rows
from 2026-10-26; SW1, SW2, J25, J27 and J28 are gone.* The hand-fit table in
[unshared-parts.md](unshared-parts.md) predates the cut.

## One idea that falls out of their BOM

**Adopted:** this is U21 (TPS22918DBVR, `C131941`) on VACT.

`TPS22918DBV` (`C131941`) is a load switch sunstone already uses. Put one on the actuator rail
and the "actuators silent during a reading" rule becomes **hardware-enforced** — cut the rail
rather than trusting firmware not to move a servo. That is a much stronger guarantee than a
software interlock, for one SOT-23-6 that costs nothing extra on this order.
*[Corrected 2026-11-02: `U21` cuts the rail in hardware once firmware drops `ACT_EN`, which is a
requirement until firmware exists.]*
