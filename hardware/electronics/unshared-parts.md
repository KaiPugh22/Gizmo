# Unshared parts, and how to bring the count down

Current 2026-11-02: 30 JLC numbers, 18 new lines, $27.00; see netlist section 9. Everything below is dated history.

Board-level BOM for netlist v2, split against the WHOLE sunstone panel BOM
(`T/sunstone/Panel 1/panel/panel_bom_jlc.csv` = 1 Main Board + 1 Polariser v2 + 4 GM4108,
where `T` = `/Users/kai/Code/Refugee-AR/hardware`). Revised 2026-10-30.
**Cut to size on 2026-10-31:** 145 components, 109 nets in `crown.net`, 448 nodes, 475 pad nodes, 25 unique JLC part numbers, 10 not on the panel = $15.00. Fit: 116 JLC, 1 CONSIGN, 19 HAND, 2 DNP, 7 PCB. 81 of the 103 resistors and capacitors are 0201. J18 is a real 1x05 programming header. J27, J28, J14 and the ERM drive (Q3, D21, R51, R52) are gone, as are J12 and the whole of CH8 (R24, R47, C96; the unused IN8 pins tie to AVDD). J25 is now 1x06: 3V3, GND, I2C and two analog-capable GPIOs (`BRK_P0_02`, `BRK_P0_03`). Tables below predate that cut.
Standard assembly = **$1.50 per unique part**, basic or extended, so the lever is
the NUMBER OF DISTINCT PART NUMBERS JLC has to place. The crown rides the sunstone
panel order, so a part number already on that panel costs it nothing. The cost is
therefore counted as **new lines added to the panel**, not unique parts on the crown.

The per-part source of truth is `parts.csv` (value, package, LCSC code and fit for
every designator). `netlist_check.py` prices it against the panel BOM on every run.

## New lines the crown adds to the panel: 10, $15.00

From `netlist_check.py` on 2026-10-30: 27 unique JLC-placed part numbers on the
crown, 17 of them already on the panel. These 10 are not:

| LCSC | part | designators | note |
|---|---|---|---|
| `C476817` | ADS1299IPAGR, TQFP-64 | U10 | must be machine-placed (below) |
| `C473398` | LM27762DSSR, WSON-12 3x2 | U6 | must be machine-placed (below) |
| `C161371` | 1 nF 25 V C0G 0201 | C89-C95, C42, C108 (C96 DNP) | input filter, bias feedback, U21 CT; C0G, not the panel's X7R |
| `C106224` | 100k 1% 0201 | 35 parts (R24 DNP) | electrode legs, bias limiter, pull-ups, pull-downs, dividers |
| `C270344` | 5.1k 1% 0201 | R53, R56, R65 | USB-C Rd, LM27762 FB- |
| `C76939` | 100 nF 25 V X5R 0201 | C20, C28-C33, C113 | the 5 V analog span |
| `C335106` | 2.2 µF 10 V X5R 0201 | C5, C9, C17, C19, C51, C110 | 3.3 V rails, flying cap, VCAP2 and VCAP4; confirm on Murata's DC-bias curve |
| `C7196` | 100 µF 10 V tantalum, case B | C16 | VCAP1 - see §3 |
| `C113952` | SMAJ5.0A TVS, SMA | D22 | USB inlet |
| `C393939` | USB-C 16-pin receptacle | J1 | see "Deliberately left to the machine" |

**10 new lines = $15.00.** The 0201 change added four net, because the panel has no 0201
in those values.

*Superseded 2026-10-30:* before the 0201 change this table had **6 lines, $9.00**, with
~~`C1518204`, 4.7 nF C0G 0402, C89-C95, C42 (C96 DNP)~~ in place of the five 0201 rows.

*Superseded later on 2026-10-26:* this table also had `C295747` (JST-PH 2-pin SMD,
S2B-PH-SM4-TB, the electrodes J6-J11, J16, J17) and `C265104` (JST-PH 5-pin SMD,
S5B-PH-SM4-TB, every actuator harness: J14, J22, J23, J24, J26), for **8 lines,
$12.00**. Both rows are gone because the user made every wire connector a
hand-fitted 2.54 mm through-hole header ("maybe make them 2.54mm headers then I have
options") - see "Wire connectors" below. Hand-fitted parts are not JLC lines.

**The panel dependency (2026-10-30).** Nothing on the crown depends on the GM4108
boards now. `C967633` (LSM6DS3TR-C), `C473482` (1M 0201), `C15525` (10 µF 6.3 V 0402),
`C270361` (1k5 0201) and `C270366` (100R 0201) are on the panel only because of
Polariser v2.
- **GM4108s leave: +0 lines.**
- **Polariser v2 leaves: +5 lines (+$7.50)**, or 4 lines (+$6.00) if `R25` moves to
  the Main Board's **887k 0201 `C423411`** (bias pole ~179 Hz instead of ~159 Hz).

Re-run `netlist_check.py` - it reads the panel BOM, so the count moves on its own.

*Superseded 2026-10-30, the state on 2026-10-26:* `C25905` (5.1k), `C25792` (47k) and
`C307331` (100 nF 50 V) came only from the GM4108 motor boards; `C967633` and
`C473482` only from Polariser v2.
- ~~**GM4108s leave: +3 lines (+$4.50)** - `C25905`, `C25792` and `C307331`. Going
  back to the 2k+2k+1k Rd chain (Main Board reels) saves the `C25905` line **only if
  `R65` changes too**: `R65`, the LM27762 FB- 5.1k, is on `C25905` as well. `C25792`
  (`R62`, `R63`) and `C307331` become new lines regardless.~~
- ~~**Polariser v2 leaves: +2 lines (+$3.00)**, or 1 line (+$1.50, U16 only) if `R25`
  moves to the Main Board's **887k 0201 `C423411`** (bias pole ~38 Hz instead of
  ~34 Hz).~~

*Superseded 2026-10-26 (later the same day):* this used to list a fourth
GM4108-only code, `C25744` (10k 0402), and say the GM4108s leaving would cost 4
lines (+$6.00). `R37`, `R38` and `R52` now use the 0201 `C473048` (Main Board +
Polariser), so the crown no longer uses `C25744`. The GM4108's own source says its
10k goes to `C473048` if that board is ever reworked, so `C25744` could have left
the panel even with the GM4108 still on it.

`U11` (ISP1807-LR-RS, `C5264268`) is the Main Board's MCU, so it is not a new line.
JLC stock is 0, so it is `CONSIGN` in `parts.csv`: consign four (two crowns and two
Main Boards on a two-panel order).

Two things that cost nothing and are already true:
- **Off-board parts are not in the assembly BOM at all.** The 4 WS2812 suit stones,
  all 6 servos (4 eye, 2 wing) and the ERM coin motor plug onto hand-fitted 2.54 mm
  headers (the four eye servos share `J22`; ~~JST-PH sockets~~ until later on 2026-10-26), the
  electrode leads into hand-fitted 2.54 mm female sockets, and the e-ink display is a
  module on its own cable to a hand-fitted 2.54 mm header (`J5`) - no feeder. Anything tried later on a breadboard plugs into the
  hand-fitted `J25`, `J27` and `J28` headers, so it costs nothing either.
  (Audio is cut, so there is no speaker; the haptic is an ERM, not an LRA - see §1
  and §2 below.)
- **Hand-fitted parts cost no feeder fee.** Leave the footprint, mark it `HAND` in
  `parts.csv` (that keeps it out of the JLC BOM/CPL), solder it yourself. Free.

## Unshared, and MUST be machine-placed

Fine pitch or leadless - not realistic by hand even with hot air, or too risky on a
deadline.

| part | package | why it must stay |
|---|---|---|
| **ADS1299** (`U10`) | TQFP-64 0.5 mm | the whole point of the board |
| **LM27762** (`U6`) | WSON-12 3x2 mm + thermal pad | leadless; makes the +/-2.5 V rails |
| ~~LIS3DH (accel)~~ | ~~LGA-16~~ | superseded 2026-10-26 - replaced by the LSM6DS3TR-C, a panel part (below) |

**2 new lines = $3.00** (ADS1299, LM27762). Irreducible without cutting more
features. The other eight new lines are machine-placed by choice, not necessity.
*(Four until the 0201 change on 2026-10-30. Six while the two JST-PH lines were here;
superseded later on 2026-10-26.)*

- The LM27762 is made only in WSON-12 (2x3 mm). This file used to say WSON-10, and
  the generator used to assign a WSON-10 3x3 land; that land does not fit.
- `U16` is now the **LSM6DS3TR-C** (`C967633`, LGA-14 2.5x3), Polariser v2's IMU.
  Still leadless and still machine-placed, but already on the panel, so it costs no
  line. It replaced the LIS3DH, which was a new line, and it adds the gyro that the
  head-motion gate needed.
- `U11`, the ISP1807 (LGA-78), is machine-placed too, from consigned stock (above).

The 5 V boost that used to sit here is **gone** — the supply is an external USB
powerbank, so 5 V arrives rather than being made.

## Unshared, but hand-solderable - and why that saves less than it looks

**Correction to an earlier estimate.** The fee is per unique PART NUMBER, not per
placement, so hand-fitting saves $1.50 per part number, however many placements it
has.

### Wire connectors - all hand-fitted 2.54 mm THT (user decision, later 2026-10-26)

User: "maybe make them 2.54mm headers then I have options". Every wire connector is a
2.54 mm through-hole header or socket, `HAND` in `parts.csv`, so none is a JLC line.
The reason is options, not the fee: the holes take plain pin headers, sockets, keyed
2.54 mm housings (KF2510 / KK 254 style) or wires soldered straight in, chosen per
connector at assembly.

| group | instances | unique parts | fee if machine-placed |
|---|---|---|---|
| 1x02 2.54 mm **FEMALE** socket - electrodes and earlobe clips `J6`-`J11`, `J16`, `J17` (`J12` DNP) | 8 fitted + 1 DNP | **1** | $1.50 |
| 1x03 2.54 mm **MALE** header - `J14`, `J23`, `J24`, `J31` | 4 | **1** | $1.50 |
| 1x06 2.54 mm **MALE** header - `J22`, all four eye servos | 1 | **1** | $1.50 |

Neither is on the sunstone panel (it carries no 2.54 mm header or socket), so
machine-placing them would add 3 lines, $4.50, against the two JST lines they
replaced. `J5`, `J25`, `J27` and `J28` are male headers too (hand-fit table below).

- **The four eye servos share one 1x06 male header, `J22`** (user decision 2026-10-30):
  1 `VACT`, 2 `GND_MAIN`, 3-6 signals (PCA9685 LED0, LED1, LED2, LED9). It needs a hand-made
  harness and is not in servo order, so label it `EYE` and mark pin 1.
- **A 3-pin male header for each other actuator, hobby-servo order: 1 signal, 2 `VACT`,
  3 `GND_MAIN`.** Wings `J23` (L, LED3), `J31` (R, LED4); suit
  stones `J24` = 1 `LED_D0`, 2 `VACT`, 3 `GND_MAIN`; ERM `J14` = 1 NC, 2 `VACT`,
  3 `HAPTIC_DRIVE` (the motor's two wires on pins 2-3). A stock wing plug pushes
  straight on. With +5 V in the middle, a plug turned round still has 5 V on the
  servo's + wire, and a plug in the wrong 3-pin header is harmless.
- **The gender split is the electrode safety barrier.** Electrodes are FEMALE sockets
  on the board with male-pin leads; every other header (actuators, `J5`, `J25`, `J27`,
  `J28`) is MALE. An electrode lead cannot mate with any of them at any offset, and a
  servo or stone plug cannot enter an electrode socket. This **closes** the
  offset-insertion item the JST-PH version left open (below). It must survive
  assembly: never fit a male header in an electrode position or a socket anywhere
  else. netlist.txt §10: test-insert the real parts both ways.
- **Current:** each wing is on its own header, so no pin carries more than one
  stalled MG90S (0.9 A), against ~3 A per 2.54 mm pin. `J22`'s shared pins carry the
  four eye servos, ~0.6 A if all stalled (estimated).

*Superseded later on 2026-10-26 - the JST-PH version.* The connectors were two
machine-placed part numbers, both JST-PH SMD right-angle: ~~2-pin `S2B-PH-SM4-TB`
`C295747` ×8 (J6-J11, J16, J17; J12 DNP) and 5-pin `S5B-PH-SM4-TB` `C265104` ×5
(J14, J22, J23, J24, J26)~~. This section said hand-soldering all thirteen would save
only $3.00, "a bad trade", so machine-place every connector. Every actuator socket
was wired pin 1 `VACT`, pin 2 return, signals from pin 3; the 4-pin part had been
dropped so `J23` (both wings) and `J24` used `J22`'s 5-pin part; `J26` carried eye
servos 3-4 so every harness was the same two-servo harness. `J14` sat on the 5-pin
part so an electrode lead could not be plugged into it, but a PH shroud is an open
box, so a 2-pin electrode plug forced in offset onto pins 1-2 of any 5-pin socket
still reached `VACT` - an **open safety item, user decision pending**, now closed by
the gender split above. "PH, not SH: 2 A per contact against SH's 1 A" no longer
applies.

*Superseded: until 2026-10-26 this table had three part numbers - a 2-pin JST for
J6-J12, J14, J16, J17 (10), a 4-pin for J23, J24 (2) and a 5-pin for J22 (1) - and
said hand-fitting "sixteen" connectors would save $4.50. Before `J26` was added later
the same day it gave the 5-pin part 4 instances and said "twelve" connectors.*

### Worth hand-fitting (easy packages, mostly through-hole)

All 21 `HAND` rows in `parts.csv`. None is on the sunstone panel, so each part
number machine-placed would be a new line. *Corrected 2026-11-02: F1 is `C883162`, fit JLC, not
hand-fitted; the 6 `HAND` rows are in panel-shared-parts.md.*

| part | package | note |
|---|---|---|
| F1 polyfuse | **1812** (stock `Fuse_1812_4532Metric` land; a 1206 does NOT fit it) | low-R PPTC, 3 A hold class; visually inspectable; only if the bin has an 1812 part of the right hold current. *Corrected 2026-11-02: F1 is `C883162`, fit JLC, not hand-fitted* |
| SW1 slide | THT | likely already owned |
| SW2 tactile | THT | likely already owned |
| J5 header | 1x08 2.54 mm male THT | e-ink module; its stock cable (PH2.0 to Dupont) pushes on; likely already owned |
| J6-J11, J16, J17 sockets (8) | 1x02 2.54 mm **female** THT | electrodes and earlobe clips, male-pin leads (`J12` is a 9th, DNP); added later 2026-10-26 |
| J14, J23, J24, J31 headers (4) | 1x03 2.54 mm **male** THT | wings, stones, ERM; servo order 1 signal, 2 `VACT`, 3 GND (`J14`: 1 NC, 3 `HAPTIC_DRIVE`) |
| J22 header | 1x06 2.54 mm **male** THT | all four eye servos: 1 `VACT`, 2 `GND_MAIN`, 3-6 signals (2026-10-30) |
| J25 header | 1x14 2.54 mm male THT | GPIO breakout; certainly already owned |
| J27 header | 1x11 2.54 mm male THT | breadboard expansion, logic side: 3V3, GND, the last six spare GPIOs, I2C (added 2026-10-26) |
| J28 header | 1x08 2.54 mm male THT | breadboard expansion, actuator side: `VACT`, `GND_MAIN`, PCA9685 PWM10-15 (added 2026-10-26) |
| U22 PCA9685 | TSSOP-28 0.65 mm | *JLC-placed since 2026-11-08 (`C2678753`)*; was drag-solderable with flux |

**21 parts, 10 unique part numbers = $15.00** if machine-placed (`J5` and `J28` would
share one 1x08 header). SW1, SW2 and every header and socket are the best of them
because we likely *own* them - every male header snaps off a 2.54 mm breakaway strip,
and the 1x02 sockets cut from a female strip - so that saves sourcing and lead time,
not just the fee. `J27` and `J28` can stay unfitted until a breadboard change needs
them.

*Superseded: before the wire connectors became 2.54 mm headers (later on 2026-10-26)
this said "All eight are `HAND`" and "8 parts, 7 unique part numbers = $10.50", and
gave F1 as "1812 (the land also takes 1206)" - wrong: a 1206's ends overlap the 1812
land's pads by ~0.03 mm and will not solder. Before `J27` and `J28` were added on
2026-10-26 it said "6 unique parts = $9.00, for six components of hand soldering".*

### Deliberately left to the machine

- **`J1`, the USB-C receptacle.** It takes all the cable strain in the piece and
  its CC pins are what stop the powerbank switching itself off. Machine-place it,
  and give it mechanical strain relief. Its land was checked on 2026-11-03 against the
  SHOU HAN drawing for `C393939`: the mouth-side shell slots are now 1.4 mm long, as it asks.
- ~~U2 DW01A, Q1 FS8205A, U3 MCP73831~~ — **all three deleted** with the move to
  an external powerbank. There is no cell to charge or protect, so the lithium
  safety argument that used to live here is moot.
- ~~**J5, the 24-pin 0.5 mm FPC** - the e-ink tail is the centrepiece output and the
  most awkward thing on the board to rework. Not worth $1.50 to risk it.~~
  **Superseded 2026-10-26** (user decision: no FPC for the display, just headers).
  `J5` is now a hand-fitted 1x08 2.54 mm header to an e-ink module that carries its
  own booster - see the table above. It is no longer a JLC line.
- **All other passives** - panel reels, dozens of placements, no saving at all.
  `C161371` (the 1 nF C0G), `C7196` (the tantalum) and the 0201 lines `C106224`,
  `C270344`, `C76939` and `C335106` are passives but new lines, kept on purpose: see §3,
  the 2026-10-18 section and the 2026-10-30 section. *(Corrected 2026-10-26: this
  line used to say "All passives - panel reels", which was wrong as written. Updated
  2026-10-30: until then the new-line passives were `C1518204`, the 4.7 nF C0G, and
  `C7196`.)*

## Deletions — all applied 2026-10-16

*History: how the count came down before the 2026-10-26 re-check against the whole
panel. The fees below are for parts that were new lines at the time. The current
cost is the 10 lines at the top of this file (6 until the 0201 change on 2026-10-30;
8 until the connectors became hand-fitted 2.54 mm headers later on 2026-10-26).*

### 0. External powerbank — five parts out, one in ✅
The biggest single simplification in the project. 5 V arrives from an external USB
powerbank, so:

| | part | effect |
|---|---|---|
| out | `U20` boost IC | −$1.50 |
| out | `L1` boost inductor | −$1.50, and the tallest magnetic part on the board |
| out | `U3` MCP73831 charger | −$1.50 |
| out | `U2` DW01A | −$1.50 |
| out | `Q1` FS8205A | −$1.50 |
| in | `J1` USB-C 16-pin (`C393939`) | +$1.50 |

**Net −$6.00 and 11 fewer placements.** It also removes every switching *converter* from the *MAIN domain* of a board with a 24-bit microvolt front end — the LM27762 charge pump in the clean domain remains, so "nothing on it switches" would be wrong — and makes the crown mains-isolated.
~~Nothing in the MAIN domain switches during a measurement now.~~ *Corrected 2026-10-26:*
that was wrong too. The PCA9685's 25 MHz oscillator still runs on the ungated
`3V3_MAIN`, and the status LEDs hang off it, so during a reading firmware drives
them full-on or full-off only, never PWM-dimmed (D19, "reading in progress", is lit
during one) - netlist.txt section 3. *Superseded 2026-11-01: the status LEDs are gone, and no firmware exists yet.*

**The catch, and it's load-bearing:** powerbanks auto-shutoff below ~30–200 mA and
this crown draws ~30–40 mA during a reading (`3V3_MAIN` 6.5–12 mA, *corrected 2026-11-02 from ~15 mA*;
*corrected 2026-10-26 from ~15–25 mA, which left out `3V3_MAIN`*) - at or
below every such threshold. The fix is `J1`'s **CC pull-downs**
(Rd = 5.1 kΩ ±20%) so the bank detects an attached *sink* rather than guessing from
current. ~~Built as 2k+2k+1k per line from shared reels.~~ *Superseded 2026-10-26:*
one 5.1k (`C25905`, a GM4108 reel on the panel) per CC line, `R53` and `R56`, still
zero new lines; `R54`, `R55`, `R57` and `R58` are deleted. *Changed 2026-10-30:* still
one per CC line, but the 0201 `C270344`, a new line. A keep-alive
load pulse is not available — switching a load mid-measurement is what `VACT`
gating exists to prevent. ~~**16-pin receptacle required**; the 6-pin power-only
variants don't expose CC1/CC2.~~ *Corrected 2026-10-18 (netlist.txt section 1):*
the 6-pin power-only parts do expose CC1/CC2 (KiCad's `USB_C_Receptacle_PowerOnly_6P`
has CC1 on A5 and CC2 on B5). The 16-pin part stays for a different reason: it is
rated for 10,000 mating cycles against 3,000 for the common 6-pin part, on the
connector that takes all the cable strain.

The other catch: **no buffer.** Servo steps pull through the cable now. Use the
shortest, thickest USB-C lead you can — see design-decisions.md §9.

### 1. Audio cut entirely ✅
`U14` MAX98357A, `FB1`, `FB2`, `R39` and `J13` deleted. Only the MAX98357A was a
new part number, so the fee saving is just **$1.50** — the real wins are
elsewhere:

- **Four GPIOs back** (`P0.11`–`P0.14`).
- **A class-D switcher gone from `GND_MAIN`**, centimetres from a 24-bit front end
  with microvolt inputs. This was the most questionable thing on the board;
  deleting it is an EEG improvement that happens to be free.
- One less QFN to reflow, and the board area back.

Audio stays **possible at zero board cost**: the nRF52840 assigns I2S pins through
`PSEL` registers, so `P0.11`–`P0.14` are kept adjacent and in I2S order on the
`J25` breakout. A future off-board I2S module plugs in with no board change.
*[verify the nRF52840 PS for MCK/SCK pin restrictions before relying on it.]*

### 2. `U15` DRV2605L → shared FET ✅
The actuator now runs from PCA9685 channel `LED8` through `Q3` (AO3400A, `C20917`)
with a `D21` (SS34, `C8678`) flyback — both already on the panel, so free. Frees
`P0.07` and I²C address `0x5A`. **−$1.50.**

> **This requires an ERM coin motor, not an LRA.** A FET to ground is a *unipolar*
> drive. An LRA is a spring-mass resonator wanting AC at ~175–235 Hz from a bridge
> driver — exactly what the DRV2605L provided. Driven unipolar it fights its own
> spring on the return stroke: weak and inefficient. An ERM is a plain DC motor and
> doesn't care. If an LRA is genuinely wanted later, the DRV2605L has to come back.

The `D21` flyback is **not optional** — `Q3` drives an inductive load and will
avalanche without it.

### 3. `C16` 100 µF — back to a tantalum ↩ (reversed 2026-10-18)
This was first "five 22 µF 0805 off a shared reel, better not a compromise". **Wrong for
this board:** SBAS499C §11 says to use a tantalum or C0G on `VCAP1` where the board sees
vibration, because X5R is piezoelectric and its noise degrades the internal reference.
`C16` is now an AVX `TAJB107M010RNJ` (`C7196`, 100 µF 10 V, case B), **+$1.50**, and
`C101`–`C104` are gone. The 22 µF reel is still used by `C13`, `C14` and `C105`, and
since 2026-10-26 by `C21` (VREF) too.

### 4. `U12` QSPI flash → DNP ✅
*Corrected 2026-11-02: `U12`, `R81` and the QSPI nets were removed outright, so nothing below about a footprint, a routed bus or populating `U12` still stands. External flash is gone. 78 cards fit in internal flash: 369 KB at 128 × 296, 319 KB at 128 × 256, 390 KB at 200 × 200.*

With audio gone, the only bulk storage need is card artwork: 78 cards at 200×200
1-bit ≈ 5 KB each ≈ 390 KB, less if run-length coded. The nRF52840 has 1 MB
internal, so it *probably* fits beside an NCS build with BLE — but "probably" is
not "measured", and I haven't measured the firmware image.

So the bus is **routed** and the footprint **kept**, with the part left out of the
BOM. That takes the **$1.50** now, and if the image doesn't fit, a SOIC-8 flash
hand-solders onto the existing pads in minutes — no respin, no lost pins. Its QSPI
pins stay *reserved*, not free.

**Action:** once the first NCS build links, report free flash. Under ~450 KB → populate `U12`.

### 5. `R26` → three 100k in series ✅
300 kΩ from the shared reel instead of a new one. **−$1.50.** Since 2026-10-26 the
netlist draws them as three real parts, `R26`, `R68` and `R69`. *Since 2026-10-30 they
are the 0201 `C106224`, a new line, but one shared by every 100k on the board.*


## Added 2026-10-18 after the netlist review

- **`C1518204` — 4.7 nF C0G, 0402 (Murata GRM1555C1H472JE01D), +$1.50.** For the eight
  differential input caps `C89`–`C96` (`C96` is DNP with the CH8 witness channel;
  since 2026-10-26 the bias feedback cap `C42` uses this part too). The earlier plan reused the panel's `C1538`,
  which is **X7R**, not C0G as the netlist claimed. X7R is piezoelectric and
  microphonic; across the inputs of a 24-bit front end on a moving head it turns head
  knocks into signal. `C1538` remains the free fallback if $1.50 matters more than that
  risk, and is still used for `C108` (a slew ramp, where X7R is fine).
  *Superseded 2026-10-30:* the input filter, `C42` and `C108` are all **1 nF C0G 0201
  `C161371`** (Murata GRM0335C1E102JA01D), filter pole 796 Hz, bias pole ~159 Hz, U21
  ramp ~2.9 ms at 5 V. `C1518204` and `C1538` are off the crown, and the crown has no
  X7R fallback any more.
- `C109` (1 µF, `C52923`, shared) added as `U21`'s input cap; `C106` and the orphan
  `C4` deleted. `R59` is a DNP footprint (no BOM entry). Since 2026-10-26 it is on a
  2512 land (*a 1206 land since 2026-10-30*): if it is ever hand-fitted it dissipates 250 mW continuously, four times
  an 0402's rating.
- ~~**Running total: ~28 unique parts, ≈ $42.**~~ Superseded - see the last item.
- **`D22` TVS (`C113952`, SMAJ 5.0 A, SMA) — +$1.50.** Machine-placed at the USB inlet.
- **`C16` tantalum (`C7196`) — +$1.50**, reversing the earlier ceramic swap (see §3).
- **`U23`** — a third `ME6211C33M5` (`C82942`, shared) for `3V3_MAIN`. No new part number.
- ~~**Running total: ~30 unique parts, ≈ $45.** (Approximate: the counts here were never
  reconciled against a generated BOM. Do that before ordering.)~~
  **Superseded 2026-10-26.** Now reconciled: `netlist_check.py` counts 30 unique
  JLC-placed part numbers from `parts.csv`, but 22 of them are already on the sunstone
  panel. The ~28 and ~30 totals charged $1.50 for every unique part, including the
  ones the panel already pays for. The real cost was **8 new lines, $12.00**;
  *superseded later on 2026-10-26:* with the connectors hand-fitted it is **28 codes,
  22 on the panel, 6 new lines = $9.00**; *superseded 2026-10-30:* after the 0201 change
  it is **27 codes, 17 on the panel, 10 new lines = $15.00** (top of this file).

## Changed 2026-10-26 after the Tentacle panel check

Checked against the whole panel (see tentacle-bom-check.md), the crown as it stood
added 11 lines ($16.50). Three changes took it to 8:

- **`U16` LSM6DS3TR-C** (`C967633`, Polariser v2's IMU) replaces the LIS3DH: **−$1.50.**
- **`J5` is a hand-fitted 1x08 2.54 mm header** to an e-ink module, not a 24-pin
  0.5 mm FPC (user decision): **−$1.50** against the FPC as designed. (The panel's own
  24-pin FPC, `C262567`, would also have been free if the e-ink tail had matched it.)
- **`J23` and `J24` use `J22`'s 5-pin part** instead of a separate 4-pin one: **−$1.50.**
  *(Superseded by the headers below; the count still stands.)*

Changed with no effect on the line count:
- `J1`'s Rd is one 5.1k per CC line (`C25905`) instead of a 2k+2k+1k chain. *(The 0201
  `C270344` since 2026-10-30.)*
- ~~The 2-pin JSTs are PH (2 A); the generator had given them a JST-SH (1 A) land.~~
  *Superseded: no JSTs now (below).*
- ~~`J14` (the ERM) moved from the 2-pin part to the 5-pin part, for the safety reason
  above.~~ *Superseded: `J14` is a 3-pin male header, 1 NC, 2 `VACT`, 3
  `HAPTIC_DRIVE` (below).*
- The LM27762 feedback dividers, the ADS1299 supply caps and the 1M bias feedback
  resistor all come from panel reels. *(Superseded 2026-10-30, except the 1M: see the
  last section.)*

Later the same day, also with no effect on the line count (still 8 lines, $12.00 at
the time):
- ~~**`J26`**, a fifth 5-pin PH socket for the fourth eye servo: 13 JSTs in all
  (8 x 2-pin + 5 x 5-pin), still two part numbers.~~ *Superseded (below): `J26` is
  now eye servo 2's own 3-pin header, itself replaced on 2026-10-30 by the shared `J22`.*
- **`J27` and `J28`**, hand-fitted breadboard expansion headers (user request).
  Not JLC lines.
- **`R37`, `R38`, `R52`** (10k) moved from the GM4108's 0402 `C25744` to the 0201
  `C473048` (Main Board + Polariser). The GM4108-only codes the crown uses are now
  `C25905`, `C25792` and `C307331`. *(Superseded 2026-10-30: the crown uses none.)*
- **`R59`** (DNP keep-alive load) moved to a 2512 land. *(Superseded 2026-10-30: 1206, a
  500 mW part such as `C3013376`.)*

Later still the same day (user: "maybe make them 2.54mm headers then I have
options") - **8 lines → 6, $12.00 → $9.00**:
- **Every wire connector is a hand-fitted 2.54 mm THT header: −$3.00** (the two
  remaining JST-PH lines, `C295747` and `C265104`). Counted from the 11-line baseline,
  the three JST lines (2-, 4- and 5-pin) together came to −$4.50: −$1.50 for the
  4-pin merge above, −$3.00 here. 28 codes, 22 on the panel.
- Electrodes `J6`-`J11`, `J16`, `J17` (`J12` DNP) are 1x02 **female** sockets with
  male-pin leads; every actuator has its own 1x03 **male** header in servo order:
  eye `J22`, `J26`, `J29`, `J30`; wings `J23` (L), `J31` (R); stones `J24`; ERM `J14`.
  `J29`, `J30` and `J31` are new designators. The gender split closes the
  offset-insertion safety item.
- `HAND` in `parts.csv` goes from 8 rows to 24 (9 unique part numbers).
- F1 corrected: an **1812** PPTC only; the stock land does not take a 1206.

## Changed 2026-10-30: 0201 wherever possible

User decision, to shrink the board. **6 lines → 10, $9.00 → $15.00**; 28 codes → 27, 17
of them on the panel. 86 of the 108 resistors and capacitors are now 0201. The rule and
its exceptions are in netlist.txt ("DECISIONS MADE 2026-10-30") and
[panel-shared-parts.md](panel-shared-parts.md); `parts.csv` is the per-part record.

- **Five new 0201 lines:** `C161371` (1 nF C0G), `C106224` (100k), `C270344` (5.1k),
  `C76939` (100 nF 25 V) and `C335106` (2.2 µF 10 V). `C1518204` is off the crown, so that
  is four net.
- **Moved onto panel reels, no line:** `R6`, `R48`-`R51` from 1k to 1k5 `C270361` (the
  LEDs are about a third dimmer), `R15` from 22R to 100R `C270366`, `C6`, `C7`, `C8`,
  `C52`, `C114` to 10 µF 6.3 V 0402 `C15525`, `C63`-`C66` to 100 nF 10 V 0201 `C5142565`.
- **LM27762 divider re-solved:** `R60` 100k + `R61` 10k over `R62` 100k + `R63` 1k5 gives
  +2.500 V; `R64` 100k + `R65` 5.1k over `R66` 100k gives -2.502 V; span 5.003 V.
- **1 nF C0G in place of 4.7 nF:** input filter pole 796 Hz (was 169 Hz), bias pole ~159 Hz
  (was ~34 Hz), U21 CT ramp ~2.9 ms at 5 V (was ~13 ms).
- **Off the crown now:** `C25741`, `C25905`, `C25792`, `C307331`, `C11702`, `C25092`,
  `C4109`, `C1538` and `C1518204`.
- **The panel dependency moved:** nothing depends on the GM4108 boards, and five codes
  depend on Polariser v2 (top of this file).
