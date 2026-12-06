# Unshared parts, and how to bring the count down

Board-level BOM for netlist v2, split against the sunstone panel BOM.
Standard assembly = **$1.50 per unique part**, basic or extended, so the lever is
the NUMBER OF DISTINCT PART NUMBERS JLC has to place.

Two things that cost nothing and are already true:
- **Off-board parts are not in the assembly BOM at all.** The 4 WS2812 suit stones,
  all 5 servos, the LRA, the speaker and the e-ink panel hang off JSTs - no feeder.
- **Hand-fitted parts cost no feeder fee.** Leave the footprint, mark it DNP in the
  order, solder it yourself. Free.

## Unshared, and MUST be machine-placed

Fine pitch or leadless - not realistic by hand even with hot air, or too risky on a
deadline.

| part | package | why it must stay |
|---|---|---|
| **ADS1299** | TQFP-64 0.5 mm | the whole point of the board |
| **LM27762** | WSON-10 + pad | leadless; makes the +/-2.5 V rails |
| LIS3DH (accel) | LGA-16 | leadless |

**3 unique parts = $4.50** (ADS1299, LM27762, LIS3DH), plus the new `C1518204` C0G cap below. Irreducible without cutting
more features.

The 5 V boost that used to sit here is **gone** — the supply is an external USB
powerbank, so 5 V arrives rather than being made.

## Unshared, but hand-solderable - and why that saves less than it looks

**Correction to an earlier estimate.** The fee is per unique PART NUMBER, not per
placement. Most of the connectors are the *same* part:

| group | instances | unique parts | fee |
|---|---|---|---|
| 2-pin JST (J6-J12, J14, J16, J17) | 10 | **1** | $1.50 |
| 4-pin JST (J23, J24) | 2 | **1** | $1.50 |
| 5-pin JST (J22) | 1 | **1** | $1.50 |

Hand-crimping and soldering all **sixteen** connectors therefore saves **$4.50**.
That is a bad trade. Machine-place every connector.

### Worth hand-fitting (one part, one placement, easy package)

| part | package | note |
|---|---|---|
| F1 fuse | 2-terminal | visually inspectable; only if the bin has the right hold current |
| SW1 slide | THT | likely already owned |
| SW2 tactile | THT | likely already owned |
| J25 header | 2.54 THT | certainly already owned |
| U22 PCA9685 | TSSOP-28 0.65 mm | drag-solderable with flux |

**5 unique parts = $7.50**, for five components of hand soldering. SW1, SW2 and
J25 are the best of them because we likely *own* them - that saves sourcing and
lead time, not just the fee.

### Deliberately left to the machine

- **`J1`, the USB-C receptacle.** It takes all the cable strain in the piece and
  its CC pins are what stop the powerbank switching itself off. Machine-place it,
  and give it mechanical strain relief.
- ~~U2 DW01A, Q1 FS8205A, U3 MCP73831~~ — **all three deleted** with the move to
  an external powerbank. There is no cell to charge or protect, so the lithium
  safety argument that used to live here is moot.
- **J5, the 24-pin 0.5 mm FPC** - the e-ink tail is the centrepiece output and the
  most awkward thing on the board to rework. Not worth $1.50 to risk it.
- **All passives** - shared reels, dozens of placements, no saving at all.

## Deletions — all applied 2026-10-16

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

**Net −$6.00 and 11 fewer placements.** It also removes every switcher from the *MAIN domain* of a board with a 24-bit microvolt front end — the LM27762 charge pump in the clean domain remains, so "nothing on it switches" would be wrong; nothing in the MAIN domain switches
during a measurement now — and makes the crown mains-isolated.

**The catch, and it's load-bearing:** powerbanks auto-shutoff below ~30–200 mA and
this crown draws ~15–25 mA during a reading. The fix is `J1`'s **CC pull-downs**
(Rd = 5.1 kΩ ±20%, built as 2k+2k+1k per line from shared reels, zero new parts) so
the bank detects an attached *sink* rather than guessing from current. A keep-alive
load pulse is not available — switching a load mid-measurement is what `VACT`
gating exists to prevent. **16-pin receptacle required**; the 6-pin power-only
variants don't expose CC1/CC2.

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
`C101`–`C104` are gone. The 22 µF reel is still used by `C13`, `C14` and `C105`.

### 4. `U12` QSPI flash → DNP ✅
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
300 kΩ from the shared reel instead of a new one. **−$1.50.**


## Added 2026-10-18 after the netlist review

- **`C1518204` — 4.7 nF C0G, 0402 (Murata GRM1555C1H472JE01D), +$1.50.** For the eight
  differential input caps `C89`–`C96`. The earlier plan reused the panel's `C1538`,
  which is **X7R**, not C0G as the netlist claimed. X7R is piezoelectric and
  microphonic; across the inputs of a 24-bit front end on a moving head it turns head
  knocks into signal. `C1538` remains the free fallback if $1.50 matters more than that
  risk, and is still used for `C108` (a slew ramp, where X7R is fine).
- `C109` (1 µF, `C52923`, shared) added as `U21`'s input cap; `C106` and the orphan
  `C4` deleted. `R59` is a DNP footprint (no BOM entry).
- **Running total: ~28 unique parts, ≈ $42.**
- **`D22` TVS (`C113952`, SMAJ 5.0 A, SMA) — +$1.50.** Machine-placed at the USB inlet.
- **`C16` tantalum (`C7196`) — +$1.50**, reversing the earlier ceramic swap (see §3).
- **`U23`** — a third `ME6211C33M5` (`C82942`, shared) for `3V3_MAIN`. No new part number.
- **Running total: ~30 unique parts, ≈ $45.** (Approximate: the counts here were never
  reconciled against a generated BOM. Do that before ordering.)
