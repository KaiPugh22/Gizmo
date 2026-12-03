# Powerbank conversion - review record

Independent review of the netlist after the move to an external USB powerbank
(2026-10-16). Three lenses ran (consistency, electrical, show-night behaviour); the
workflow was **stopped part-way**, so only the consistency lens's findings were
adversarially verified. Lens 2 and 3 findings below are single-source unless marked.

> **Status 2026-10-26:** a record of the 2026-10-16/18 review, kept as written apart from the
> marked updates. The design of record is `netlist.txt` (v2), with values and codes in
> `parts.csv`. Since then the LM27762 PFM behaviour has been verified (row 10, "Not verified"),
> the `V5` sink capacitance is 10.5 uF nominal (row 6), and row 7's spare count is now 17 ports,
> all on the `J25` and `J27` 2.54 mm headers.
> **Corrected 2026-11-02:** the board does not meet the 10 uF sink limit. It is 75.1 uF nominal, 21.5 uF
> effective at 5 V including `C115`, accepted for bank-only use when worn, plus bench programming with
> J6 out (netlist section 1). Row 6 is history.

| # | Finding | Source | Status |
|---|---|---|---|
| 1 | Electrode path and filter caps missing from the compiled netlist | consistency, **verified** | **Fixed.** Real nets now. |
| 2 | Inline second-pin shorthand shorts parts (`R55`, `R58`, `C10`, `D1`, ...) | all three, **verified** | **Fixed in the parser**, plus `netlist_check.py` so it cannot recur. 60 errors -> 0. |
| 3 | `ACT_EN` and `BTN` both on `P0.30` | show-night | **Fixed** -> `P1.06`. *I introduced this.* Would have brought `VACT` up at boot. |
| 4 | `VBUS_SENSE` taps `VBUS` ahead of `SW1` (2.5 V on a pin of an unpowered MCU) | electrical | **Fixed:** `R7` now on `V5`. |
| 5 | `U6.PGOOD` is not a real pin | consistency | **Refuted by the verifier** (12-pin WSON, PGOOD is pin 1). Kept; goes to test pad `TP10`; `P0.29` freed. |
| 6 | `V5` bulk exceeds the 10 uF sink budget; `C4` orphaned | consistency, **verified** (minor) | **Fixed:** `C106` and `C4` deleted. 11.1 uF nominal, below 10 uF at 5 V bias. *Superseded 2026-10-26: now 10.5 uF nominal (`C12` 4.7 + `C111` 4.7 + `C109` 1 + `C107` 0.1), about 6 uF at 5 V bias.* |
| 7 | GPIO table disagrees with netlist; stale `FG_ALRT`/`PPG_INT`/`PGOOD` | consistency | **Fixed.** 15 spare, not 13. |
| 8 | Deleted parts still in assembly text | consistency | **Fixed.** |
| 9 | `C89`-`C96` value conflict; `C1538` is X7R | consistency | **Fixed:** C0G `C1518204` (+$1.50). SBAS499C section 11 independently backs C0G here. |
| 10 | "No switcher anywhere on the board" | electrical | **Docs corrected** - the LM27762 charge pump is a switcher. PFM claim unverified. *Verified 2026-10-26: SNVSAF7C section 6.3.3 confirms pulse-skipping at light load, down into the sub-2 kHz range unloaded.* |
| 11 | Keep-alive fallback on `VACT` is dead during a reading | show-night | **Fixed:** `R59` on `V5`. |
| 12 | Sag budget omits `SW1`/`F1`, uses typical `R_ON` | electrical, show-night | **Fixed in docs**; `VACT` at 1.0 A is 4.5-5.0 V, *not reliably in spec*. *[Corrected 2026-10-26 in design-decisions.md section 9: about 4.3-5.05 V at 1.0 A, 4.1-4.95 V at 1.5 A - the conclusion holds.]* |
| 13 | `SW1` carries the whole actuator current | show-night | **Fixed:** `U21.VIN` moved ahead of `SW1`. A CC-line switch variant was *not* applied - an A-to-C lead would defeat it. |
| 14 | Mid-reading cable tug | show-night | **Recorded** as firmware rules (full e-ink refresh on boot, wing homing). No hardware. |

## Found by me while fixing these

- **The filter caps were on the wrong node.** `C89`-`C94`, `C96` returned to `REF_BUS`,
  ahead of the 100k reference legs, so they bypassed the N-side resistor. Now across the
  ADC pins as the 169 Hz differential-pole design requires.
- `R41`-`R47` were **shorted out** (both pins on `REF_BUS`) - I had said that defect was fixed.
- 30 decoupling caps had a floating pin (returns existed only as prose).
- `J1.GND` was on a stray `GND` net, and on `CC2_B` via a sentence of mine.
- `U22.EXTCLK` was left floating; now tied low `[verify]`.

## Decisions - made 2026-10-18

You said to make the calls. All five are now decided and in the netlist.

| Decision | Call | Cost |
|---|---|---|
| TVS clamp on `VBUS` | **Fitted** as `D22`, 400 W SMA SMAJ 5.0 A (`C113952`), machine-placed at the inlet ahead of `F1`. It narrows the risk; it cannot hold the `LM27762` under 5.8 V (see design-decisions section 9). | +$1.50 |
| `F1` hold current | **Low-R 3 A-hold PPTC, hand-fitted**, 1812/1206 footprint. *[Corrected 2026-10-26: 1812 only. A 1206 does not fit Fuse_1812_4532Metric (its ends overlap the pads by ~0.03 mm); netlist section 1.]* Protects cable and copper, **not `U21`**; `U21` is protected by firmware and a current-limited first bring-up. *[Corrected 2026-11-02: no firmware exists, so the firmware budget is a requirement until it does, and `F1` will not save `U21` either. `F1` is `C883162` now, fit JLC, not hand-fitted; netlist section 1.]* | - |
| Separate 3V3 for `GND_MAIN` parts | **Done:** `U23`, a third `ME6211C33M5`, makes `3V3_MAIN`. | 0 new parts |
| `C22`-`C33` return | **`AVSS`, confirmed** against SBAS499C pin functions ("connect a 1-uF capacitor to AVSS"). | - |
| `C89`-`C96` | **C0G applied** (`C1518204`). | +$1.50 |

Two further errors found while verifying these:

- **`VCAP1` must be a tantalum.** SBAS499C section 11 warns that class 2 ceramics are
  piezoelectric and noisy on `VCAP1` in a vibrating system. I had replaced the tantalum with
  five X5R caps and called it an improvement. Reversed: `C7196`, +$1.50.
- **`U22.EXTCLK` was floating.** The PCA9685 datasheet says it "must be grounded when this
  feature is not used". Now tied low, verified.

## Not verified

Lens 2 and 3 findings that I did not re-check directly: the LM27762 PFM behaviour (since verified 2026-10-26, SNVSAF7C section 6.3.3), `U21` `R_ON` max,
cable resistance, the `F1`/PPTC trip behaviour, and the common-mode argument for strapping the bank
to the wearer. I checked directly: the `P0.30` conflict, `C1538`'s dielectric, `PGOOD` being a real pin,
and everything the checker covers.
