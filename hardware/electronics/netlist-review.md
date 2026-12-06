# Tarot Crown netlist review

> **Status 2026-10-26:** a review of the September (v1) netlist, so its line numbers and many designators no longer match. The current status of its findings is in `README.md` ("Before layout") and `netlist.txt` (v2). Most are resolved or went with the parts they named; the earlobe `J16.2` / `J17.2` item is still open, as a build rule.

Independent multi-lens review of `tarot_crown` netlist (ADS1299 + nRF52840, dual battery
domain, flex headpiece), with each finding adversarially re-checked against the netlist text.

Build context: hand assembly, iron + hot air + hotplate available, ~2 month runway.

Severity: **A** = definite error, **B** = likely error, **C** = risk/omission, **D** = style.
Findings marked UNVERIFIED need a datasheet check before layout.

---

The netlist file exists and is complete. Here is my verdict.

---

## VERDICT ON FINDING 1

**1. [blocker/certain] "Review could not be performed: the netlist file does not exist" — REJECTED**

The file exists, is non-empty, and is fully readable:

```
$ stat .../scratchpad/netlist.txt
-rw-r--r-- 1 kai wheel 11962  "Sep 26 00:25:10 2026" ... netlist.txt
```

`/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/netlist.txt` is 11962 bytes / 502 lines, line 1 `TAROT CROWN - ELECTRONICS NETLIST (plain text)`, line 502 `[ ] Firmware blocks readings while PGOOD shows USB present`. It contains every net the brief describes: `CELL_EEG_NEG` (line 71), `AVSS_N2V5` (150), `GND_EEG` (248), `NT1.1` / `NT1.2` (256, 265), `U10.IN1P` (311).

The mtime is `Sep 26 00:25:09` — i.e. the file was written by the harness at the start of this run. The prior reviewer's `stat` almost certainly raced the harness write, so their process was sound and their refusal to fabricate was correct behaviour. But the *conclusion* is void: the artifact is present and LENS 1 is fully answerable. Their fix ("re-run with the netlist present") is already satisfied; no re-run is needed, and their (a)-(h) trace list is answerable now. I performed it below, with web search available.

Also correcting one secondary claim: their statement that the only citable designators come from the brief is now false, and their concern that a fabricated "NT1 is the only tie" verdict would license a galvanic path through the wearer's head was well-judged — see A1/A2, where the real answer is worse than "NT1 is the only tie."

---

## CORRECTED LENS 1 REVIEW (power, batteries, charging, grounding)

### (a) DEFINITE ERRORS

**A1 — WEARER SAFETY. The ear-clip "guard" pins put GND_EEG on both earlobes with zero series impedance, and SW1 does not break the bond to USB ground.**
Line 254: `J5.GND, J18.GND, J16.2 & J17.2 (ear clip guards)` are members of `GND_EEG`. J16 is the left earlobe clip (line 301 `REF_ELECTRODE / J16.1`), J17 the right (line 296 `J17.1 (right earlobe clip)`). So each ear clip has pin 1 = electrode and pin 2 = bare `GND_EEG`.
Every other wearer contact is current-limited or high-Z: `BIAS_ELECTRODE` goes through `R26.1 (>=270k current limit)` (line 288) → 2.5 V / 270 kΩ = 9.3 µA, just inside the 10 µA IEC 60601-1 patient-auxiliary figure; `J16.1 → R24 → U10.SRB1` is a high-Z input. The two guard pins have **no series element at all**.
Now trace SW1: `SW1.A_COM`=`VBAT_EEG_RAW` (64), `SW1.A_ON`=`VBAT_EEG` (107), `SW1.B_COM`=`VSYS_MAIN_PRE` (221), `SW1.B_ON`=`VSYS_MAIN` (224). SW1 breaks **positive rails only**. `GND_EEG`(`Q1.S2`) ↔ `NT1` ↔ `GND_MAIN` ↔ `J1.GND, J1.SHIELD` (51) is intact irrespective of SW1. Therefore: **crown switched OFF, USB plugged in, crown on a head = the wearer's earlobes are galvanically bonded to a mains-derived charger ground through zero ohms.** Y-cap leakage from a cheap USB supply lands on the earlobes with nothing in the way.
Fix, proportionate: state in the netlist and the mechanical drawing that J16.2/J17.2 are cable-shield guards that must be fully insulated inside the clip housing and **must not contact skin**; if the clip has no isolated guard path, delete pin 2 or fit a ≥100 kΩ series resistor. Independently, add a hard "never wear while USB is connected" interlock — the checklist already has firmware blocking *readings* on PGOOD (line 502), which is a data-quality measure and does nothing for this path.

**A2 — 100% of the EEG pack's charge current returns through the net tie NT1.**
`U3.VDD` is on `VBUS` (28), `U3.VBAT` on `VBAT_EEG_RAW` (61), `U3.VSS` on `GND_EEG` (250). The return path is: `J2.-` = `CELL_EEG_NEG` → `Q1.S1` → `Q1.S2` = `GND_EEG` → `NT1.1` → `NT1.2` → `GND_MAIN` → `J1.GND` → USB source. Since line 267 correctly asserts `Nothing else connects GND_EEG to GND_MAIN`, NT1 is the sole return for the whole EEG charge current (up to 500 mA on an MCP73831-class part set by `R5`).
This is a definite architecture error against the netlist's own stated intent — a KiCad net tie is a narrow single-point link intended for signal return only. Fix: either size the NT1 copper for ≥1 A and accept that "clean ground" carries charge current, or move the EEG charge return to its own dedicated conductor back to `J1.GND` (which knowingly makes two ties — a legitimate trade, but then say so and delete the line-267 claim), or give the EEG pack a separate charge connector so it is never charged with the crown on a head.

**A3 — U9 (fuel gauge) VDD and CELL are swapped/miswired; it will report the charger output, not the cell, and lose state-of-charge every power cycle.**
Netlist: `VBAT_MAIN_RAW: ... U9.CELL` (171) and `VSYS_MAIN: ... U9.VDD` (226). Address `U9 0x36` (420) identifies a MAX17048. Per the MAX17048/49 datasheet the MAX17048's **CELL pin is not internally connected** — VDD is both the supply *and* the sensed cell voltage (CELL is only used on the 2-cell MAX17049). So as drawn: the sense input is `VSYS_MAIN`, which is `U8.OUT` (219) after the switch — the charger's system rail, not the battery. It reads ~4.4-5 V while charging, reads nothing when SW1 is off, and the ModelGauge learning resets on every switch-off.
Fix: `U9.VDD` → `VBAT_MAIN_RAW` (permanently, not switched), 0.1 µF bypass to `GND_MAIN`, leave CELL unconnected. `U9.QSTRT -> GND_MAIN` and `U9.CTG -> GND_MAIN` (241-242) are already correct.

**A4 — CHG_STAT_EEG can present ~5 V to an nRF52840 GPIO. The netlist guards against exactly this on the MAIN side and misses it here.**
`CHG_STAT_EEG: U3.STAT, R6.1, U11.<GPIO CHG_EEG>` (101-104) — STAT lands directly on a GPIO with no series element. On a genuine MCP73831 the STAT high level is referenced to **VDD, which here is `VBUS` = 5 V** (28), against an nRF52840 GPIO absolute max of VDD+0.3 ≈ 3.6 V. Compare the MAIN side, line 208: `D2.anode -> R15 -> 3V3_MCU, so the GPIO never sees > 3.3 V` — the designer solved this once and did not apply it to U3. The line-104 parenthetical `STAT is tri-state/open drain` is the source of the mistake: tri-state and open-drain are not the same thing, and the L/H/Hi-Z vs L/Hi-Z split is precisely the MCP73831-vs-MCP73832 difference.
Fix: 100k/200k divider, or a 100 kΩ series resistor plus BAT54 clamp to `3V3_MCU`, or specify an MCP73832 (Hi-Z high) and rely on the nRF internal pull-up. Confirm against Microchip DS20001984H Table 5-1 which variant you are fitting.

**A5 — U6 (LM27762) is missing CPOUT and its reservoir cap, and has two enables, not one.**
Lines 110 (`U6.VIN, U6.EN [verify]`), 143/151 (`U6.VOUT+ / U6.VOUT- [verify]`), 159-161 (`U6.C1+ / U6.C1- -> C9`, `U6.FB+ / U6.FB-`). The LM27762 pin set is VIN, C1−, C1+, PGOOD, **EN+, EN−**, **CPOUT**, OUT+, FB+, GND, FB−, OUT−, and TI specifies **five** external capacitors: CIN, C1 (flying), **CCPOUT**, COUT+, COUT−. The netlist has CIN (`C4`), C1 (`C9`), COUT+ (`C7`), COUT− (`C8`) — **CCPOUT and the CPOUT node are absent entirely**, so the negative LDO has no input reservoir. There is also no single "EN": EN+ and EN− must both be tied. The `[verify]` markers flag the area but do not name the missing node, and the BOM will be short a part.
Fix: add `CPOUT` net with a 1 µF (10 V, ceramic, non-polarized) cap per the datasheet, tie both `U6.EN+` and `U6.EN-` to `VBAT_EEG`, and rename `VOUT+/VOUT-` to `OUT+/OUT-`. Line 250's `U6.GND/PGND [verify]` resolves to a single GND — there is no PGND.

### (b) LIKELY ERRORS

**B1 — Both chargers run concurrently off a 500 mA-advertised USB port with no arbitration.**
`VBUS: ... U3.VDD (EEG charger input), U8.IN (main charger input)` (25-30). `USB_CC1/CC2 → R1/R2 → GND_MAIN` (42-53) advertises a plain sink. EEG at `R5`-set current plus MAIN at `U8.ILIM`/`R12` can sum past 1 A; `U8.CE -> GND_MAIN (charge enabled)` (203) is hard-wired, so you cannot stagger them. Expect VBUS collapse and charge-restart looping on a 500 mA source. Fix: set `R5` + `R12` so the **sum** fits the worst source you will use, or move `U8.CE` to a GPIO.

**B2 — D1 indicates "charge complete", not "charging", and is inconsistent with D2.**
`R6.2 -> D1 anode, D1 cathode -> GND_EEG` (103) lights when STAT is driven **high**, which on the MCP73831 is charge-complete/standby; it is dark during charge and dark at Hi-Z (no battery). The MAIN side (`D2.cathode` on `CHG_STAT_MAIN`, anode via R15 to 3V3, 206-208) lights when `U8.CHG` pulls low = charging. If "charging" is the intent, D1 must be reoriented to sit between a rail and STAT. Also note D1's current returns into `GND_EEG` and crosses NT1 (family of A2).

**B3 — U17's LED supply crosses domains backwards: pulsed LED current would be injected into the clean ground.**
`U17.VLED -> VSYS_MAIN [verify]` (490, also listed at 234) with `U17.GND -> GND_EEG` (491) and `U18.OUT -> U17.VDD` from `3V3_MCU` (488-489). Every other U17 connection is EEG-domain. So the PPG's tens-of-mA pulsed LED current would flow MAIN → EEG and return via NT1, straight into the ADS1299 reference. DNP, so it is not on the first build, but the wiring is wrong as captured. Fix: supply `U17.VLED` from `VBAT_EEG`/`3V3_MCU`, or move U17 wholly into MAIN.

**B4 — U1's ESD ground is in the wrong domain relative to the device it protects.**
`U1.GND` → `GND_MAIN` (52, 260) while `U1.I/O1`/`I/O2` protect `USB_DP`/`USB_DN` which land on `U11.D+`/`U11.D-` (32-40) in the EEG domain. A surge clamped by U1 is diverted to `GND_MAIN` and must return to U11's reference through NT1, which largely defeats the clamp. Fix: accept and place NT1 physically adjacent to U1, or reference the USB clamp to the same ground as U11.

**B5 — ADS1299 comes out of reset before its analog rails are valid.**
`U4.IN, U4.EN` / `U5.IN, U5.EN` / `U6.VIN, U6.EN` are all tied to `VBAT_EEG` (107-110), so all three regulators start together with no ordering, and U6's negative rail is a charge pump that settles later than U5's plain LDO. Meanwhile `R27.1 (RESET pull-up)` and `R28.1 (PWDN pull-up)` sit on `DVDD_ADS` (139-140), so the ADS1299 is released from reset and power-down the instant DVDD rises — with `AVSS_N2V5` still coming up. The TI power-up sequencing text is explicit that all digital and analog inputs must be low and remain low until the supplies have stabilised, then wait tPOR and send RESET.
Fix, and it is nearly free: change `R27`/`R28` to pull-**downs** so the part stays reset/powered-down until firmware raises `ADS_RESET`/`ADS_PWDN` (the GPIOs already exist, lines 327-328; nRF GPIOs are disconnected at MCU reset so the pulls dominate). Better still, the LM27762 has a **PGOOD** pin that the netlist does not use — gate `U5.EN` from `U6.PGOOD` and get hardware-enforced sequencing for one resistor.

**B6 — Cross-domain drives with no way to detect that the MAIN domain is dead.**
`LED_DATA_3V3 U11 -> U13.A` (429) with `U13.VCC` on `VSYS_MAIN`; `R37.1, R38.1 (I2C pull-ups)` on `3V3_MCU` (130) feeding `U9.SDA/SCL`, `U15.SDA/SCL` (417-418); `HAPTIC_EN U11 -> U15.EN` (438); `I2S_BCLK/LRCK/SDOUT -> U14` (423-425). If the MAIN pack is absent or `Q2` has tripped, all of those parts are unpowered and the EEG domain back-powers `VSYS_MAIN` through their ESD diodes and holds the I2C bus down. There is **no `VSYS_MAIN`-present sense** anywhere in the netlist — the only MAIN battery telemetry is U9 over I2C, and U9 is itself dead in that case. Fix: divider from `VSYS_MAIN` to a spare `U11` GPIO/AIN so firmware can gate every MAIN-domain drive.

### (c) RISKS / OMISSIONS

- **C1 — No cell temperature protection on either pack, on a head-worn device.** `U8.TS -> R14 (10k NTC or fixed 10k) -> GND_MAIN [verify]` (201): the "fixed 10k" option defeats U8's thermal fold-back entirely. U3 is MCP73831-class (5 pins: VDD/VSS/VBAT/STAT/PROG) and has **no TS input at all**, and DW01A/FS8205A are voltage-and-current only. Decide explicitly: fit a real NTC bonded to the MAIN cell, and document that the EEG cell has no thermal protection.
- **C2 — Patient-electrode series resistance is unspecified for 9 of the 10 skin contacts.** `R16`-`R23` (311-318) and `R24` (302) carry no values anywhere in the netlist; only `R26` states `>=270k` (288). Put values on them (4.7k-10k is conventional for ADS1299 inputs) and state the single-fault current each implies against ±2.5 V.
- **C3 — LDO output voltages are never stated, and 3.3 V from a 1S cell will drop out.** `U4.OUT -> 3V3_MCU` and `U5.OUT -> DVDD_ADS` have no values. A 3.3 V LDO fed from `VBAT_EEG` browns out below ~3.4-3.5 V, i.e. well before the cell is empty. nRF52840 runs to 1.7 V and ADS1299 DVDD to 1.8 V — specify 3.0 V (or 1.8 V for DVDD) and recover the capacity.
- **C4 — VBAT_EEG_SENSE divider is unspecified.** `R7`/`R8`/`C10` (114-118) have no values. Constrain so 4.2 V maps below both the nRF52840 SAADC full scale (0.6 V internal ref, 1/6 gain = 3.6 V) and VDD. Credit where due: `R7.1` is on the **switched** `VBAT_EEG`, so there is no quiescent drain when off — that is right.
- **C5 — CHG_STAT_MAIN's idle level is set by LED leakage.** `D2` + `R15` from `3V3_MCU` (208) means when `U8.CHG` is Hi-Z the node is pulled up *through the LED*, so its level depends on LED low-current behaviour and GPIO leakage. Read CHG through its own pull-up resistor rather than through D2. The note at 210-212 addresses the *lighting* behaviour when SW1 is off but not the *sense* level.
- **C6 — SW1 pole B must carry the full LED current.** `VSYS_MAIN: ... D14-D29.VDD` (227) — 16 WS2812-class LEDs at full white is ~0.9-1 A through the switch, plus inrush into `C63-C78`. Specify SW1's rating.
- **C7 — No TVS on VBUS and no bulk capacitance.** `VBUS` carries only `C2.1` (30); `F1` is the sole input protection and U1 covers data lines only.
- **C8 — J5 (e-ink) may be under-specified.** Only `J5.VCI` (127), `J5.GND` (254) and SPI appear. Most e-paper FPCs need several external charge-pump caps (PREVGH/PREVGL/VSH/VSL/BORDER) — check the panel's FPC pinout.
- **C9 — VCAP return rails.** `C16.2 -> AVSS_N2V5` with `C17.2, C18.2, C19.2 [verify VCAP returns per datasheet]` (155-156, 278-283). The `[verify]` marker is doing its job here, so this is not a finding against the author — but note `C16 = 100 uF` on VCAP1 looks an order of magnitude above the usual ADS1299 recommendation, and not all four VCAPs return to the same rail. UNVERIFIED (see below).

### (d) STYLE / ERC

- `Q1_DRAIN_EEG (common drain, internal to FS8205A)` with sole member `Q1.D` (85-86), and `SRB2 unconnected` (308), `U10.IN1N..IN8N unconnected` (322) — these will raise single-pin-net and unconnected-pin ERC warnings. Add explicit no-connect flags so `[ ] ERC clean in KiCad` (498) is achievable. If your FS8205A symbol has no D pin, the net will fail to generate.
- Line 250 comment `U10.DGND (joined to AVSS side per datasheet - bipolar mode: DGND is 0 V)` is self-contradictory: DGND is listed on `GND_EEG`, which is correct for bipolar operation, but the phrase "joined to AVSS side" could lead someone in layout to tie DGND to `AVSS_N2V5`, which would destroy the part. Reword.
- Line 200 already self-corrects the BOM (`BOM row lists "ITERM" - should read TMR`); make sure the spreadsheet is actually fixed, not just annotated.

### THINGS THAT ARE CORRECT (do not change)

- Both protection chains are symmetric and topologically right: `CELL_x_NEG → Qn.S1`, `Qn.S2 → GND_x (pack -)`, low-side in the negative leg, `Un.GND` on cell−, `Rn (100R)` + `C (bypass)` on VCC, `R4`/`R10` from pack− to CS. That is the standard DW01A application circuit, and the EEG and MAIN chains match each other pin-for-pin.
- `U10.VREFN` on `AVSS_N2V5` (154) and `C20/C21` returning to VREFN/AVSS (276) — correct for bipolar operation.
- `U10.DGND` on `GND_EEG` = 0 V in bipolar mode — correct despite the confusing comment.
- `R26 >= 270k` giving 9.3 µA worst-case bias current — correct and inside the 10 µA figure. This is the one wearer-current limit that is actually engineered.
- U8 is a true power-path charger (`U8.BAT` on the cell, `U8.OUT` on `VSYS_MAIN_PRE`), so MAIN has proper load-sharing.
- Both chargers' VSS/grounds sit at pack− (post-protection), which is the right side for protection to be able to cut charge.
- Line 267's claim is literally true for ground nets — I traced every net with members in both domains and found **no** accidental second ground-to-ground short. The problem is not a hidden tie; it is the DC current the intended tie is being asked to carry (A2, A4, B3, B4, B6).

### UNVERIFIED (datasheet checks I could not close)

- ADS1299: I could not extract the Absolute Maximum table or the VCAP1-4 value/return-rail table — both TI PDF fetches returned undecodable content and the Digi-Key HTML mirror is 410. I did obtain the Power-Up Sequencing wording (basis for B5). **Check yourself in SBAS499 §6.1 and §9.1:** the abs-max relationship between AVDD/AVSS and DVDD, and which of VCAP1-4 return to AVSS vs DGND, plus the recommended value for VCAP1 against your `C16 = 100 uF`.
- MCP73831 STAT truth table: sources disagree (some describe L/Hi-Z, i.e. the '32 behaviour). A4 and B2 hinge on which variant you fit — confirm against Microchip DS20001984H Table 5-1, and confirm the STAT source/sink current rating.
- LM27762: pin list and the five-capacitor requirement are verified; the exact FB resistor ratio for ±2.5 V and the EN+/EN− absolute maximum against a 4.2 V `VBAT_EEG` are not.
- nRF52840 SAADC: I did not fetch the AIN absolute-maximum figure; C4 is stated from the 0.6 V ref / gain table, treat the number as needing confirmation.
- `U8` is only described as "with ISET/ILIM/TMR/TS/CE/SYSOFF/PGOOD/CHG" — no part number appears in the netlist, so `U8.EN1/EN2` (202) and the ILIM programming cannot be checked at all. Name the part in the netlist.

Sources: [TI ADS1299 datasheet](https://www.ti.com/lit/ds/symlink/ads1299.pdf), [Analog Devices MAX17048/MAX17049 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/max17048-max17049.pdf), [TI LM27762 datasheet](https://www.ti.com/lit/ds/symlink/lm27762.pdf), [Microchip MCP73831/2 datasheet DS20001984H](https://ww1.microchip.com/downloads/en/DeviceDoc/MCP73831-Family-Data-Sheet-DS20001984H.pdf)

---

FINDING 1 — "The netlist to be reviewed does not exist - Lens 2 was not performed"

VERDICT: **REJECTED** (and the underlying consequence UPGRADED to blocker on process)

The file exists, at exactly the path in the brief, and has existed since before the reviewer ran:

```
-rw-r--r--@ 1 kai  wheel  11962 Sep 26 00:25:09 2026 netlist.txt
```

It is 502 lines of plain text, opens with `TAROT CROWN - ELECTRONICS NETLIST (plain text)`, and contains both of the sections Lens 2 declared unreadable — `272: 5. ADS1299 (U10)` and `336: 6. ELECTRODE ISLANDS`. Every specific item the reviewer listed as "unchecked" is present and readable in it: `U10.VCAP1 -> C16 (100 uF)` (line 279), `C20.1, C21.1  (C20.2, C21.2 -> VREFN / AVSS_N2V5)` (line 276), `U10.VREFN` under `AVSS_N2V5` (line 154), `BIAS_OUT / U10.BIASOUT / R25.1, C42.1 (feedback RC) / R26.1 (>=270k current limit)` (lines 285-288), `R26.2 / J17.1 (right earlobe clip)` (lines 294-296), `BIASREF / BIASIN internal config per datasheet (BIASREF_INT); BIASIN unconnected [verify]` (line 298), `U10.IN1N..IN8N unconnected (internal SRB1 routing)` with the ALT temple pair (lines 322-323), `R16.2 -> U10.IN1P` .. `R23.2 -> U10.IN8P` (lines 311-318), `Optional RC (DNP): C34-C41` (line 319), the 7-pin islands `P1, P2, P3, P4, P5, P6, P7` with `U19.IN+ (DNP)` (lines 341-345), and `U10.CLKSEL (high = internal 2.048 MHz oscillator)` under `DVDD_ADS` (line 138).

Corroborating evidence that the environment was fine: the same scratchpad also holds `ads1299.txt` (382 KB) and `lm27762.txt` (99 KB), both written 00:31:43 — i.e. another lens successfully read the brief, found the netlist, and pulled the two datasheets six minutes *after* netlist.txt was already on disk. There was no failed upstream generation step and nothing to re-run.

The reviewer's abstention reasoning was sound in the abstract — inventing net names for a scalp-electrode device would be worse than silence — but the premise was false. The net effect is the worst outcome available: sections 5 and 6, the two sections carrying the electrode paths the brief calls highest-severity, went entirely unreviewed, and the report's confident search narrative ("I searched: (1) the exact path given - no such file") will discourage the builder from re-running it. Lens 2 must be re-run against the file as it stands. No fix to the netlist is warranted from this finding.

FINDING 2 — "VREFN tied to AVSS is correct, not a bug"

VERDICT: **UPHELD on conclusion, DOWNGRADED on confidence and CORRECTED on reasoning**

The conclusion is right, and it is now verified rather than UNVERIFIED. The netlist does tie VREFN to AVSS — line 150-154:

```
AVSS_N2V5
  U6.VOUT- [verify]
  C8.1
  U10.AVSS (all), U10.AVSS1
  U10.VREFN
```

And the ADS1299 datasheet (TI SBAS499, local copy `ads1299.txt`) is unambiguous, at line 1603: "generated with respect to AVSS. When using the internal voltage reference, connect VREFN to AVSS." The recommended-operating-conditions table (line 461-462) gives `VREFN  Negative input  AVSS` and `VREFP  Positive input  AVSS + 4.5`. So the netlist is correct and must not be "fixed". The reviewer's core warning stands, and the pre-emption was worth making.

Two corrections to the reasoning, both of which matter because the reviewer told the builder to go verify against a register bit that does not exist:

- **There is no VREF_4V bit in the ADS1299.** `grep -n VREF_4V ads1299.txt` returns nothing. CONFIG3 (address 03h, reset 60h, datasheet line 3064) is `PD_REFBUF | 1 | 1 | BIAS_MEAS | BIASREF_INT | PD_BIAS | BIAS_LOFF_SENS | BIAS_STAT`. VREF_4V belongs to the ADS1298/ADS1294 family, not this part. The ADS1299 internal reference is fixed at 4.5 V (Figure 25, "For VREF = 4.5 V: R1 = 9.8 kΩ, R2 = 13.4 kΩ, R3 = 36.85 kΩ"). Only `PD_REFBUF` selects internal vs external, and its reset value is 0 = internal reference buffer powered down, so firmware must set it.
- **The arithmetic was internally inconsistent.** "AVSS + 4.5 V = +2.0 V with the 4 V reference setting" mixes the two: with AVSS = -2.5 V the fixed 4.5 V reference puts VREFP at +2.0 V, which is what the number says; a 4 V setting would have given +1.5 V. The +2.0 V figure is correct, the mechanism attached to it is not. +2.0 V is within `VREFP to AVSS ≤ AVDD + 0.3` (abs max table, line 413) with AVDD = +2.5 V, so the bipolar arrangement is legal.

Severity is right as a note, not a defect. Proportionate for a student project: leave lines 150-154 alone.

RESIDUAL — items in sections 5/6 that the dropped lens would have caught

These are not verdicts; they are the cheapest fragments of the review that went missing, offered so the re-run has a head start. None is wearer-safety.

- **VCAP3 capacitor is under-specified.** Netlist line 281 says `U10.VCAP3 -> C18 (1 uF)`. The pin table (line 399-400) requires "a parallel combination of 1-μF and 0.1-μF capacitors to AVSS" for VCAP3 specifically — VCAP2 and VCAP4 are 1 µF alone, VCAP1 is 100 µF alone. So C16=100 µF, C17=1 µF, C19=1 µF are all correct as written, and VCAP3 is the one that needs a second part added. Likely error, low cost to fix.
- **C20/C21 on VREFP have no values in the netlist** (line 276). Datasheet line 403: VREFP needs "a minimum 10-μF capacitor to VREFN". Confirm C20 is ≥10 µF before layout; a 0.1 µF pair here would degrade noise.
- **The `[verify each return rail per datasheet]` marker on line 283 resolves to AVSS for all four VCAPs** (pin table lines 396-401), which is what lines 155-156 already assume. That marker can be closed.
- `U10.CLKSEL` high for the internal oscillator (line 138) is consistent with the datasheet (CLKSEL = 0 selects the external clock, line 464; CLKSEL = 1 selects internal, line 3790). `U10.CLK -> test pad only` (line 330) is fine because CLK only drives out when CLK_EN is set in CONFIG1.
- Worth a look during the re-run, not verified here: `AVSS to DGND` absolute max is −3 V (line 452), and AVSS is nominally −2.5 V from U6, leaving ~0.5 V of margin against LM27762 tolerance and transients.

---

ADVERSARIAL CHECK — Lens 4 findings vs /private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/netlist.txt (503 lines, read in full)

No web search tool was loaded in this session, so every datasheet-dependent claim below is marked either CONFIRMED-FROM-MEMORY (high confidence, still worth a datasheet check) or UNVERIFIED. I did not take the other reviewer's two cited datasheet facts on trust; both match my own recollection and I say so where it matters.

---

**1. Ear-clip guard pins to GND_EEG — UPHELD (blocker), with one wording correction**

Netlist confirms it verbatim, line 254: `J5.GND, J18.GND, J16.2 & J17.2 (ear clip guards)`; line 256 `NT1.1`; lines 258-260 `GND_MAIN ... J1.GND, U1.GND`; line 51 `J1.GND, J1.SHIELD`. The unbroken copper path earlobe-pin → GND_EEG → NT1 → GND_MAIN → J1.GND/J1.SHIELD is real and there is no series impedance anywhere in it.

Correction: "defeating R24 and R26 entirely" is rhetoric, not circuit fact. R24 and R26 still limit their own conductors (REF_ELECTRODE, BIAS_ELECTRODE). What J16.2/J17.2 add is a *second, parallel, unlimited* conductor on the same clip. The conclusion is unchanged but state it precisely, because the imprecise version invites the builder to think the fix is a bigger R26.

Second correction, and it matters: the netlist nowhere states that J16.2/J17.2 contact skin. "Ear clip guards" is consistent with an internal shield that never touches the wearer. The finding is therefore properly "an unspecified conductor on a skin-contacting connector is hard-bonded to USB ground" — an unresolved specification, not a proven contact. That is still blocker-class, because the default assumption on a hand-built clip should be that any conductor in the clip can touch skin, and because the fix (delete from GND_EEG, or 100k + documented insulation, plus the mechanical constraint) costs nothing. Fix is correct and proportionate.

**2. PGOOD firmware interlock is not a safety measure — UPHELD (blocker), one factual correction**

Line 502: `[ ] Firmware blocks readings while PGOOD shows USB present`. Line 216: `U11.<GPIO PGOOD> (internal pull-up to 3V3; used to block readings while plugged in)`. Quoted accurately. The category error — blocking a data path does not open a current path — is the single most valuable observation in the review.

Correction: "U3 has no PGOOD of its own, so the interlock is inferred from the OTHER domain's charger" is misleading. U3.VDD and U8.IN sit on the *same* VBUS net (lines 28-29), so U8.PGOOD is a perfectly valid VBUS-present detector for both domains. Also, D1 off U3.STAT (line 103) gives an independent, SW1-independent charging indication. Neither weakens the finding; both should be corrected so the builder doesn't chase a non-problem.

Proportionality: fix options (1) mechanical impossibility and (3) power-bank-only are the right answers for a student art piece and should be the recommendation. Option (2) — a comparator plus ten relays or analog switches in series with every electrode — is over-engineering here, and the reviewer's own caveat (off-leakage, charge injection) is the reason: ten switches in the electrode path will cost more EEG quality than they buy. Demote option 2 to "only if a dock is genuinely impossible."

**3. No fuse or PTC in either cell positive — UPHELD (blocker)**

F1 is in VBUS_RAW only (lines 21-26). VBAT_EEG_RAW (lines 59-64) and VBAT_MAIN_RAW (lines 167-172) contain no protective element. Confirmed by absence.

The DW01A arithmetic is right: DW01A overcurrent detection is a fixed voltage across the FS8205A (≈0.15 V typ, UNVERIFIED — check your exact DW01A variant, some are 0.10 V) against roughly 2 × 25 mΩ, landing near 3 A. A sustained 1 A fault does sit below that indefinitely. Nothing in the netlist contradicts this. Fuse sizes (500 mA EEG, 2 A MAIN) are sensible; 16 × ~60 mA full white ≈ 0.96 A supports the 2 A figure. F1's rating is indeed unstated (line 23).

**4. R16-R23 and R24 unvalued — UPHELD (error/certain)**

Confirmed: lines 311-318 give connectivity only; R24 at lines 303/305 has no value; R26 at line 288 is the only electrode resistor with a stated constraint, `(>=270k current limit)`. The grep is clean — no value for R16-R24 appears anywhere in 503 lines.

I checked the arithmetic and it holds: 5.25 V / 50 µA = 105 kΩ; √(4kTR) at R=200k = 57.5 nV/√Hz; ×√99.5 = 573 nV rms; ≈3.4 µVpp. 8 × 300 pA × 200k = 480 µV common-mode offset on SRB1. ADS1299 input bias ≈300 pA and the 10 mA external-limit absolute-max are CONFIRMED-FROM-MEMORY and consistent with the other reviewer's citation. The "protects the chip, not the person" distinction is the correct reading of that abs-max line.

Keep the needs-datasheet flag on 200k into a switched-capacitor PGA input — that is the one thing that could force a lower value, and it is the strongest argument for fitting U19-U25.

**5. Single resistor per electrode / solder-bridge single point of failure — UPHELD (error), two claims trimmed**

Path confirmed, lines 338-339: `7 pogo pins in parallel -> 0R jumper (passive) OR buffer (active, DNP) -> series resistor -> ADS1299 input`. R30-R36 are deliberate shorts, so R16-R23 are sole limiters. Correct.

Trim 1: "0402s hand-soldered on polyimide" is not in the netlist — no package size appears anywhere in the document. State it as a recommendation (use 0603 minimum), not as an observed defect.

Trim 2: of the two halves of the fix, the *acceptance test* (DMM sweep island-to-U10-pin, reject anything near zero) is the high-value, zero-cost half and should be listed first. The 2× split is cheap and worth doing, but on its own it does not catch a bridge across the surviving resistor; the test does.

**6. Entire EEG charge current returns through NT1 — UPHELD (error/certain). Technically the strongest finding in the set.**

I re-traced it independently. U3.VDD on VBUS (line 28); U3.VSS in GND_EEG (line 250); VBUS source return is J1.GND in GND_MAIN (lines 51, 260). Path: VBUS → U3.VBAT → VBAT_EEG_RAW → J2.+ → cell → J2.- → CELL_EEG_NEG → Q1.S1 → Q1.D → Q1.S2 → GND_EEG → NT1.1 → NT1.2 → GND_MAIN → J1.GND. NT1 is the only return. Definite. The asymmetry claim also checks out: U8.IN on VBUS (line 29), U8.VSS in GND_MAIN (line 261), Q2.S2 in GND_MAIN (line 259) — MAIN is done correctly.

MCP73831 I_REG = 1000/R_PROG(kΩ) is CONFIRMED-FROM-MEMORY; R5 = 2k → 500 mA, at the part's maximum. R5 is indeed unspecified (line 99).

Add one thing the reviewer did not: the netlist never says whether NT1 is a fitted component or a copper neck. `NT1.1`/`NT1.2` implies a footprint. That ambiguity is load-bearing for both this finding and for bring-up step 1, and should be resolved in the netlist.

**7. U17 PPG straddles the domains — UPHELD (error), correctly self-limited**

Quoted accurately, lines 490-491: `U17.VLED -> VSYS_MAIN [verify]` / `U17.GND  -> GND_EEG`; also line 234 and line 253. The pulsed-LED-return-across-NT1 mechanism is real. The reviewer's own "DNP today, which is the only reason it is an error rather than a blocker" is the right calibration. Note the existing `[verify]` on VLED gives partial coverage — resolving that tag as instructed would likely surface this anyway.

**8. Cross-domain backfeed through receiver ESD diodes — UPHELD, but the internal ranking is inverted and the severity is overstated**

Nets confirmed: R37.1/R38.1 → 3V3_MCU (line 130); U9.SDA/SCL and U15.SDA/SCL on the same bus (lines 417-418) with U9.VDD and U15.VDD on VSYS_MAIN (lines 225, 229); U13.VCC on VSYS_MAIN (line 226) with U11 driving U13.A (line 429). SW1 gangs A and B poles (lines 107, 224), so the normal case is covered and the independent-cell case is not. All correct.

Correction: the I2C pull-ups are the *mildest* case, not "the clearest." Backfeed there is limited by R37/R38 to a few hundred µA — a hung bus, not a hot part. The unlimited cases are the directly driven pins (LED_DATA_3V3, I2S_BCLK/LRCK/SDOUT, HAPTIC_EN), where U11 can source milliamps into a dead rail. "Latch-up and a hot part on the head" is an overstatement for 3.3 V CMOS at these currents — downgrade that consequence. The fix is right; reorder it so series resistors on the directly driven pins come first.

Also note AMP_SD already specifies `(via resistor per datasheet) [verify]` (line 426), so it is partly handled, and R39 (lines 430-431) already sits in the 5 V LED data line — but not in LED_DATA_3V3, so that half of the fix stands.

**9. No temperature protection on the EEG charge path; U8.TS may be a fixed resistor — UPHELD (error/certain)**

Line 201 confirmed verbatim: `U8.TS -> R14 (10k NTC or fixed 10k) -> GND_MAIN [verify]`. The "fixed 10k" escape hatch really is in the document. MCP73831 SOT-23-5 pinout STAT/VSS/VBAT/VDD/PROG with no TS and no CE is CONFIRMED-FROM-MEMORY and matches the other reviewer's citation, so "cut VDD with a P-FET" is indeed the only clean way to gate it. Dissipation (5 − 3.7) × 0.3 ≈ 0.39 W is right.

Credit the netlist where it is due: the MCP73831 does have on-chip thermal regulation, which protects the charger die. It does nothing for cell temperature, which is the reviewer's actual point — make that distinction explicit so the builder doesn't think it's already covered.

**10. FB1/FB2 DNP with "fit 0R" — UPHELD, and the reviewer missed a harder defect in the same nets**

Lines 462-473 confirmed, including `FB1.1 (DNP - fit 0R if unused)`.

Missed defect: look at what is actually on the net. SPK_P contains `U14.OUTP, FB1.1, J6.1, J7.1`. FB1.**2** appears nowhere in the netlist — I grepped all 503 lines. Same for FB2.2. As written, the beads are **stubs hanging off the amp output**, not elements in series with the connector; the connector is wired directly to U14.OUTP. Either the netlist is sloppy (it means FB1.2 → a post-bead net that J6.1 should be on, and collapsed them because 0R makes them identical), or the filter can never work no matter what you fit. Resolve it explicitly: SPK_P = U14.OUTP + FB1.1; SPK_P_OUT = FB1.2 + J6.1 + J7.1.

Trim: "amp-level current" overstates a bone-conduction driver at wearable volume (tens to low hundreds of mA). The EMI-rectification-at-the-input-clamps mechanism and the capacitive-coupling-through-the-skull mechanism are both real and are what carry the finding.

**11. D3-D10 DNP, no ESD on J16/J17 — UPHELD on the recommendation, DOWNGRADED on certainty**

Line 320 confirmed: `Optional ESD (DNP): D3-D10 on each electrode line before series R`. No ESD provision on REF_ELECTRODE or BIAS_ELECTRODE — confirmed by absence.

Count correction: 49 pogo pins exist in the netlist but P29-P49 are DNP (lines 365-376), so build 1 has **28** exposed pins across four islands, not 49. The reviewer gets this right in finding 27 and wrong here and in 21.

Certainty correction: "you will lose the ADS1299 on the first or second wear" is not supportable. ESD damage is probabilistic and plenty of dry-electrode hobby front ends survive undiodedes. Downgrade to risk/likely. The *recommendation* — fit them at stage 1, add two on the ear clips, reference them to AVDD_P2V5/AVSS_N2V5 rather than GND_EEG, and specify ≤1 nA leakage / ≤5 pF — is correct and cheap, and the rail-referencing point is the part a student would get wrong. Note the netlist places D3-D10 *before* the series R, which is the correct topology and worth crediting.

**12. Grounded guard should be driven — UPHELD, but the stated mechanism is wrong and needs replacing**

Line 384 confirmed verbatim: `Guard: every electrode trace has GND_EEG guard traces both sides + plane beneath.`

The "low-pass filter inside the EEG band" claim is quantitatively wrong by two to three orders of magnitude and should be deleted. A 10 cm flex trace over a plane is roughly 10-20 pF; with a 200 kΩ source that pole is at tens of kHz, nowhere near the EEG band.

The finding survives on a different and stronger mechanism, which the reviewer gestures at but does not quantify: common-mode to differential conversion. With ~5 pF of guard capacitance (Z ≈ 640 MΩ at 50 Hz) and a channel-to-channel source-impedance mismatch of ~100 kΩ, the conversion ratio is ~1.6 × 10⁻⁴, i.e. about −76 dB. One volt of body common mode then appears as ~160 µV differential — ten times a real EEG feature. That is the argument to make, and the driven-guard fix addresses exactly it. Fix and the 0R-option provision are correct and proportionate.

**13. J16/J17 interchangeable, no strain relief — DOWNGRADED from error/certain to risk/likely**

The netlist is silent on connector family, keying, strain relief and breakaway — confirmed. But silence in a netlist about connector selection is not an error in the netlist; it is a missing mechanical specification. And the swap hazard is entirely contingent on R24 being small, which is already finding 4. Downgrade the classification, keep the content: distinct keying, detachable ear-clip cable never soldered to flex, and a breakaway at the clip end. The breakaway point is the best item in this finding and is worth more than the keying point.

**14. LM27762 feedback/flying caps unresolved — DOWNGRADED to note**

The netlist already flags every one of these: line 159 `U6 internal nets (flying caps, feedback) - copy from LM27762 datasheet [verify]`, line 161 `U6.FB+ / U6.FB- -> feedback resistors per datasheet`, plus `[verify]` on U6.VOUT+ (143) and U6.VOUT− (151). Reporting an explicitly tagged `[verify]` as an error against the document double-counts checklist item `[ ] Every [verify] resolved from datasheets` (line 497).

What is genuinely additive, and should be kept as the whole of this finding: the ADS1299 AVDD-to-AVSS absolute maximum of 5.5 V (CONFIRMED-FROM-MEMORY) and the bring-up gate — measure ±2.50 V and AVDD−AVSS before fitting U10, from a current-limited bench supply, not a USB charger. That is a real and valuable procedural addition. The scenario arithmetic is fine (an LM27762 positive output is LDO-limited to roughly VIN − dropout, so ~4 V not 4.2 V; immaterial).

**15. EMC ranking — UPHELD as judgement, two factual trims**

Counts verified: D14-D29 is 16 LEDs (lines 227, 432); C63-C78 is 16 local caps (line 228); C79 has no value (line 229); J5.VCI on 3V3_MCU and J5.GND on GND_EEG (lines 127, 254) — so the e-ink really does sit inside the clean domain with no tie between it and U10. All correct.

Trim 1: an LRA at ~175 Hz is *above* the conventional EEG band (0.5-45/100 Hz), not "inside" it. It will still produce artifact — via motion, EMG, and the driver's own higher-frequency H-bridge switching — but say that rather than claiming an in-band fundamental.

Trim 2: label the ranking as prediction, not fact. The reviewer's own bring-up step 10 (subsystems one at a time on a phantom, recording the noise floor) is what settles the order for this build, and the review should say the ranking is a hypothesis that step 10 tests.

The free-at-layout-time recommendations — tight VSYS_MAIN/GND_MAIN pair around the ring, static pattern during acquisition, log-to-U12-and-transmit-later, never refresh e-ink during acquisition — are the right advice and cost nothing.

**16. SW1 B-pole rating — UPHELD (risk/needs-datasheet)**

Confirmed: SW1.B_COM = VSYS_MAIN_PRE (line 221), SW1.B_ON = VSYS_MAIN (line 224), and VSYS_MAIN feeds D14-D29, U14, U15, U9, U13 (lines 225-234). Rating unstated. The inrush-into-C63-C78-plus-C79 point is real and the "make/break, not carry, and DC not AC" distinction is exactly the right thing to tell a student. The load-switch alternative with soft-start is proportionate.

**17. J2/J3 unpolarised, no reverse protection — DOWNGRADED to note/style**

The netlist says only `J2.+` / `J2.-` / `J3.+` / `J3.-` (lines 59-60, 167-168). It does not say the connectors are unpolarised or identical — that is the reviewer's assumption, and it runs against the common case, since single-cell pouch cells normally ship on keyed JST-PH housings that cannot be reversed. The reverse-polarity-through-FS8205A-body-diodes mechanism is plausible but is predicated on an unsupported premise.

What survives: cross-plugging J2 into J3 is mechanically possible and electrically silent, and "silently swaps the capacity budget between domains" is a genuinely annoying failure mode. Distinct connector families plus silkscreen labelling is a cheap note. Drop the series Schottky suggestion — a forward drop in a single-cell path costs real runtime for a risk that keyed housings already cover.

**18. Pouch cells in a headpiece — UPHELD in substance, reclassified**

Not a netlist finding, and the reviewer says so. As mechanical advice it is sound and should not be softened: crease/crush initiation and vent-toward-the-face are the right failure modes to design against, and item (5) — move both cells off the crown to the nape or a belt — is the single highest-value mechanical change in the whole review, because it simultaneously removes crush risk, scalp heating, and most of the charging-heat argument. Classify it as a constraint for the mechanical drawing rather than a finding against the netlist, and keep it prominent.

**19. C34-C41 with no matching SRB1 cap — UPGRADED from risk/likely to error, conditional on fitting**

Confirmed: line 319 `Optional RC (DNP): C34-C41 from each INxP to AVSS/GND per TI ref [verify]`; the SRB1 net (lines 304-306) is `R24.2, U10.SRB1` with no cap provision anywhere.

The reviewer understates this. The mismatch term is first-order in ωRC, not second-order. With R = 200k and C = 1 nF (pole 796 Hz), the transfer mismatch between a channel and the unfiltered reference at 50 Hz is ≈0.063 — so 1 V of body common mode becomes ~63 mV differential. Even at C = 10 pF the term is 6.3 × 10⁻⁴, which turns a residual 10 mV of common mode into ~6 µV differential, comparable to the signal. Fitting C34-C41 without a matched SRB1 cap is not a trade, it is a regression. "Never fit one without the other" should be stated as a hard rule on the build sheet, and the matching cap footprint should go into the netlist now. Also keep the AVSS_N2V5-vs-GND_EEG question open — in bipolar mode those are 2.5 V apart and the netlist's `[verify]` on that return is well placed.

**20. Solid GND_EEG plane on flex — UPHELD (risk/certain)**

Line 248 confirmed verbatim: `GND_EEG (clean ground - bottom-layer plane of flex)`. Line 501 `[ ] No vias/components in flex bend zones` is correctly credited as partial coverage. Hatched copper in bend zones, rolled-annealed rather than electrodeposited copper, traces perpendicular to the bend axis, no coverlay openings or width steps in a bend zone — all standard and correct, and all free at layout time. The RA-copper call really is the most important material decision here.

Minor: a crown that is put on and taken off is "flex-to-install," not continuous dynamic flexing. 100× thickness is conservative rather than required; no harm, but say so, since an over-spec bend radius eats crown geometry.

**21. Pogo force, plating, hygiene — UPHELD (risk), with a trade-off the reviewer omitted**

Islands and pin counts confirmed (lines 341-378); as above, 28 pins fitted at stage 1, not 49. Force figures are correctly marked needs-datasheet. Nickel-sensitivity and the inter-wearer wipe-down protocol are cheap and right, and for a piece the public wears they are not over-engineering.

Omission to flag: "target < 0.5 N per pin" conflicts with getting a dry contact through hair. Dry electrodes generally need meaningful normal force for a stable, low contact impedance, and dropping to 3-4 N per island may simply stop the EEG working — which then pushes the source impedance up and makes finding 4's noise budget worse. Present it as a trade to be measured (contact impedance vs comfort vs wear time), not as a target to hit blind. Tip profile (dome, never crown-cut) and gold-over-barrier plating are unambiguously right.

**22. Snap studs upstream of the series resistors — PARTLY REJECTED, DOWNGRADED**

The netlist text is quoted correctly: `E_AF7_PINS: P1..P7, J9.1 (DNP snap), R30.1` (lines 341-345), so J9.1 is on the pins net ahead of R30 and R16.

But the stated mechanism is wrong. The snap stud and the seven pogo pins are **the same electrical node**. Saying the snap is "upstream of the current limiting" is trivially true and equally true of every pogo pin — R16 already protects the entire node identically. And the proposed fix, "move the current limiting so it protects every entry point equally... put one of the two split resistors immediately at the island, upstream of everything else on the island," is not implementable: there is nothing on the island to be upstream of, because the pogos and the snap *are* the island. Reject that half.

What survives, and is worth keeping as a risk note: the snap's mating half is exposed on the **outside** of the crown, which creates a third-party touch point and the easiest ESD entry route on the device. Residual fix: do not fit J9-J15, or insulate/recess the outward face so no conductive surface is reachable from outside. That is proportionate.

**23. No leakage measurement or test points — UPHELD (risk/certain), one method correction**

Checklist lines 497-502 contain six items and none of them is a measurement of current into a person. Confirmed. Adding the measurement and two test pads is free, and making it the gate before first human wear is the right structural move — this is the finding that converts the rest of the review from calculation into evidence.

Method correction: a bare 1 kΩ makes 10 µA read as 10 mV, which is at the edge of a scope's noise floor. Use ~10 kΩ, or a current-input DMM for the DC term and 10 kΩ plus a scope for the 50/60 Hz term. Also be explicit that the ≤10 µA AC target is *stricter* than IEC 60601-1's own figure for a Type BF part and is a self-imposed margin, not the standard's number — the reviewer's framing as a design target is honest, but a student quoting it should know which number came from where.

**24. DW01A coarseness and trip-while-charging — UPHELD (risk/certain on the second half)**

Nets confirmed (lines 77-96, 185-195, 114-118). I re-traced the trip-while-charging case independently and it is correct: with Q1's discharge FET open, the cell leaves the circuit but GND_EEG remains bonded to GND_MAIN through NT1, and U3 keeps sourcing into VBAT_EEG_RAW → SW1.A_COM → the LDOs. The EEG front end then runs from the mains-referenced USB source with its return through NT1. This is the sharpest single-fault analysis in the review and it is right.

Minor correction: an MCP73831 with no cell present does not behave as a clean supply — it will cycle rather than regulate, so the practical symptom is brownout and oscillation rather than silent operation. That makes it *more* detectable, which supports the reviewer's VBAT_EEG_SENSE plausibility check. Credit also due: DW01A does provide overcharge and over-discharge protection, which are real; it is only the overcurrent threshold that is useless at this scale.

**25. No USB-present indication with SW1 off — DOWNGRADED to note**

The netlist not only identifies this, it prescribes the same fix, lines 210-212: `Note: D2 only lights when SW1 is on. For a charge light with the crown switched off, power D2/R15 from VSYS_MAIN_PRE and read CHG through a level-safe buffer instead.` And D1 (line 103, R6 off U3.STAT to GND_EEG) is powered from VBUS through U3 and therefore *does* indicate charging with SW1 off. So the gap is much narrower than stated: it is specifically "USB present but both cells full, so STAT is off" — real, but narrow. Keep "add an unconditional LED straight off VBUS" as a cheap note; drop the framing that the wearer currently has no indication at all.

**26. E-ink booster passives absent — UPHELD (needs-datasheet), conditional**

Confirmed: J5 appears only as VCI (line 127), GND (line 254) and the SPI/BUSY group (lines 400-406). No VSH/VSL/VGH/VGL/VCOM nets, no boost inductor, no Schottkys, no VCOM cap. If J5 is a bare panel FPC, this is a real and blocking omission. If J5 is a module with the booster on board — the common student choice — the finding evaporates entirely. The reviewer is right to mark it needs-datasheet, but should state the conditional explicitly so a builder with a module doesn't go hunting for parts they don't need. The noise half (never refresh during acquisition, keep the booster loop tiny, ≥10 mm plus plane to electrode traces) is right either way and free.

**27. DNP count and staging — UPHELD (note/certain)**

I recounted: U19-U25 (7) + C43-C49 (7) + J9-J15 (7) + C34-C41 (8) + D3-D10 (8) + U17/U18 (2) + J7 (1) + P29-P49 (21) + R34-R36 (3) = 64, plus FB1/FB2 = 66. Arithmetic verified, no double-counting. "About 20 distinct part types" is more like 10-12; trivial.

Recommendation (3) — fit U19 and U20 with C43/C44 on build 1 so two buffered and six passive channels exist on the same board, same subject, same session — is the best piece of advice in the entire review, and it is a methodology point, not an electronics one. Keep it. The layout-cost observation (buffer footprints sitting in the electrode path lengthen the very traces the buffers exist to shorten) is a genuine and non-obvious catch.

**28. Bring-up order — UPHELD (note/certain)**

Correct in structure and in the specific gates: ±2.50 V and AVDD−AVSS before U10 is fitted; shorted-input noise before any head. The ~1 µVpp target is consistent with ADS1299 input-referred noise at gain 24 and a few hundred SPS (CONFIRMED-FROM-MEMORY; check the noise table for your actual gain and data rate).

One dependency to flag: step 1's "confirm GND_EEG to GND_MAIN is open with NT1 unfitted" presumes NT1 is a fitted component. The netlist does not say. Resolve that first or the step is not executable.

**29. Demo, ethics and supervision — UPHELD (note/certain)**

Nothing to check against the netlist and nothing to argue with. The ethics/risk-assessment sign-off point is the item most likely to actually bite a student in week ten, and it is correctly placed first.

**30. Unspecified values and J1.SHIELD — UPHELD (note), three sub-claims corrected**

Value audit against the file: R5 (99), R7/R8 (112/116), R11/R12/R13 (198-200), R16-R24, R27-R29 (139-140, 326-328), R37/R38 (130), R39 (430), C50/C51 (124), C79 (229), F1 (23) — all genuinely valueless. Confirmed.

Corrections: R14 **does** carry a value (`10k NTC or fixed 10k`, line 201) — the problem there is the option, not the absence, and that is finding 9. R40 is `[verify]`-tagged (line 476), not simply missing. And the netlist is not uniformly careless: R3/R9 are `100 R` (62, 170), R4 is `2k` (90), R10 is present (195), C16-C19 carry values (279-282) — which is the reviewer's real point, that the *safety-relevant* subset is the part left blank.

J1.SHIELD confirmed DC-bonded alongside J1.GND in GND_MAIN (line 51). The 1 MΩ ∥ 4.7 nF suggestion is conventional, correctly self-classified as low-value on a plastic crown, and relevant here mainly because the shield participates in the finding-1 path. BIASIN: line 298 `BIASREF / BIASIN internal config per datasheet (BIASREF_INT); BIASIN unconnected [verify]` — already tagged; TI's own arrangement does tie BIASOUT back to BIASIN through a current-limiting resistor for bias measurement and lead-off (CONFIRMED-FROM-MEMORY), so the reviewer's instinct is right and the netlist's `[verify]` already covers it.

---

## Defects in the netlist that this review missed

Offered because they are the same class of issue and would otherwise reach layout unchallenged.

**A. FB1.2 and FB2.2 appear nowhere in the netlist.** Detailed under finding 10 above. As written, SPK_P = `U14.OUTP, FB1.1, J6.1, J7.1` puts the connector directly on the amp output with the bead as a stub. This must be resolved regardless of what is fitted.

**B. No supply sequencing between DVDD_ADS and AVDD_P2V5/AVSS_N2V5.** Lines 108-110 tie every LDO enable to its own input: `U4.IN, U4.EN` / `U5.IN, U5.EN` / `U6.VIN, U6.EN [verify]`. All three rails therefore come up simultaneously and uncontrolled on SW1 closure, and the LM27762's charge pump will almost certainly be slower than U5's plain LDO — so DVDD arrives before AVDD/AVSS on every power-up. Whether the ADS1299 tolerates that order is needs-datasheet (UNVERIFIED — check the ADS1299 power-up sequencing section and any recommendation about DVDD present before analog supplies). If a sequence is required, the fix is trivial now (gate U5.EN from an RC or from U6's output) and expensive after layout. This is a first-power-on survival question for the most expensive part on the board.

**C. The netlist's own architectural claim at line 267 is not strictly true.** `NOTE: Nothing else connects GND_EEG to GND_MAIN.` But U1 is a USB ESD array with `U1.GND` in GND_MAIN (line 260) and `U1.I/O1`/`U1.I/O2` on USB_DP/USB_DN, which run to `U11.D+`/`U11.D-` in the EEG domain (lines 32-40). U1's clamps plus U11's own pin ESD structures form a bounded second bridge between the domains, independent of NT1, and it lands directly on the EEG-domain MCU. It is a clamped rather than a DC path, so the note is defensible for DC — but the review's whole architecture argument rests on NT1 being the sole crossing, and it is not. Worth a sentence in the netlist and worth knowing before the leakage measurement in finding 23 is interpreted.

**D. nRF52840 USB will not work as drawn.** USB_DP/USB_DN reach U11 (lines 32-40) but VBUS is never connected to U11's VBUS/USB-regulator input — the only VBUS loads listed are U1.VBUS, U3.VDD, U8.IN and C2.1 (lines 25-30). The nRF52840's USB peripheral requires VBUS sensing on its own VBUS pin (CONFIRMED-FROM-MEMORY; if U11 is a module, check whether the module exposes it and under what name). Either add it or delete USB_DP/USB_DN and stop implying USB device functionality. Note the safety interaction: adding it creates *another* deliberate mains-referenced connection into the EEG domain, so this decision belongs with findings 1 and 2, not after them.

**E. The ALT eye-tracking option conflicts with SRB1 mode.** Line 322 `U10.IN1N..IN8N unconnected (internal SRB1 routing)` and line 324 `ALT (optional eye-tracking channel): IN8P = left-temple island, IN8N = right-temple island`. SRB1 routing to the negative inputs is set globally, not per channel (needs-datasheet: confirm the SRB1 bit's scope in MISC1), so you cannot run channels 1-7 referenced to SRB1 and channel 8 differentially at the same time. Pick one, or document that the ALT mode is mutually exclusive with SRB1 referencing.

**F. Line 251's parenthetical contradicts itself.** `U10.DGND (joined to AVSS side per datasheet - bipolar mode: DGND is 0 V)`. DGND is listed in GND_EEG, which is the 0 V node — correct. But "joined to AVSS side" points at −2.5 V, which is not 0 V. The connectivity is right and the annotation is wrong; fix the annotation before someone follows it. Finding 30 touched this net without noticing the contradiction.

---

## Summary of verdicts

UPHELD as stated: 3, 6, 9, 16, 20, 23, 27, 28, 29
UPHELD with corrections: 1, 2, 4, 5, 7, 8, 10, 11, 12, 15, 21, 24, 26, 30
UPGRADED: 19 (risk → error, conditional on fitting C34-C41; magnitude understated)
DOWNGRADED: 13 (error → risk), 14 (error → note; already `[verify]`), 17 (risk/certain → note; premise unsupported), 18 (reclassified as mechanical constraint, importance retained), 22 (mechanism rejected, residual ESD/touch risk retained), 25 (note; netlist already states the problem and the fix)
PARTLY REJECTED: 22 (the "upstream of current limiting" mechanism and the resistor-relocation fix)
Fully rejected claims inside otherwise-valid findings: finding 12's "low-pass filter inside the EEG band"; finding 8's latch-up consequence; finding 11's "first or second wear" certainty; finding 17's unpolarised-connector premise; finding 15's "175 Hz is inside the EEG band"; finding 5's 0402 package claim; finding 21's and 11's 49-pin count (28 at stage 1).

Overall calibration: this is a strong review. Findings 1, 2, 3, 4, 6, 9, 19, 23 and 24 are real, correctly reasoned and correctly prioritised, and findings 6 and 24 in particular required tracing the netlist properly rather than pattern-matching. The systematic weaknesses are (i) reporting three items the netlist already flags as `[verify]` or already annotates with the same fix (14, 25, and part of 7), (ii) asserting mechanical facts the netlist does not contain as though they were observed (13, 17, the 0402s), and (iii) one genuinely wrong mechanism presented with high confidence (12's bandwidth argument, and 22's node analysis). The most urgent items after the wearer-safety set are B (supply sequencing) and A (the FB stubs), neither of which the review caught, and both of which are cheap now and expensive after layout.

---

Read all 502 lines. Verdicts below. I quote the netlist exactly where the claim turns on the text.

---

## Cross-cutting corrections that affect several findings

**(A) The reviewer's ADS1299 fMOD figure is wrong, and findings 10, 11, 22 and 23 all rest on it.** The reviewer uses fMOD = 512 kHz. The netlist says (line 138) `U10.CLKSEL (high = internal 2.048 MHz oscillator)`. The ADS1299 chain is fCLK = 2.048 MHz → fMOD = fCLK/2 = **1.024 MHz** → max data rate = fMOD/64 = 16 kSPS, which matches the part's stated 16 kSPS maximum. At fMOD = 512 kHz the maximum rate would be 8 kSPS, which contradicts the datasheet. So the alias combs sit at n × 1.024 MHz, not n × 512 kHz. Consequence: every specific frequency-placement recommendation in findings 10, 22 and 23 must be recomputed, and the "avoid 32MDIV63/32x because 508 kHz folds to DC" warning in finding 22 is **void** — 508 kHz is 516 kHz clear of 1.024 MHz. UNVERIFIED to the extent I am reasoning from the 16 kSPS/64 relationship rather than reading the datasheet page; check ADS1299 datasheet section on the modulator clock before acting on any of the four.

**(B) A safety path the reviewer missed, worse than the one in finding 1.** Line 254: `J5.GND, J18.GND, J16.2 & J17.2 (ear clip guards)`. J16.2 and J17.2 — the second conductor of each earlobe clip — are **direct members of GND_EEG**, with no series resistor anywhere. R26 (`>=270k current limit`, line 288) protects only J17.1. If the guard conductor of either clip can touch skin (on a small ear clip this is very likely), there is a **zero-ohm** path from GND_EEG to the wearer's earlobe. Every mains-coupling argument in finding 1 becomes roughly 270k/0 times worse, and it applies to the charge path alone — no USB data needed. This is the single highest-severity item in the whole review and neither reviewer flagged it. Fix: specify what J16.2/J17.2 physically are. If they are a shield on the lead only, and mechanically cannot contact skin, say so in the netlist. If they are a second clip jaw, they must not be GND_EEG.

**(C) The netlist specifies no capacitor or resistor values almost anywhere.** C12/C13, C63–C78, C79–C82, C85/C86, R16–R23, R24, R37/R38, R39 all have no value. Several findings assume values to make their numbers work; I flag those individually.

---

## Per-finding verdicts

**1 — USB data / mains-referenced ground onto electrodes.** **UPHELD on the hazard, REJECTED on the causation, and the fix is wrong.**
The text is quoted correctly: `USB_DP / J1.D+ ... U1.I/O1 ... U11.D+` (32-36), `GND_MAIN (USB side) / J1.GND, J1.SHIELD / U1.GND` (50-52), `U11.GND` in GND_EEG (253), `NOTE: Nothing else connects GND_EEG to GND_MAIN` (267).
But the hazard is **not created by USB_DP/USB_DN**. It is created by `U8.IN` and `U3.VDD` on VBUS (28-29) with `J1.GND` in GND_MAIN and `NT1.1/NT1.2` bridging the planes. **Making J1 charge-only does not remove one microamp of the leakage path.** The reviewer's headline fix is therefore ineffective against the stated hazard. What actually closes it is their own parenthetical afterthought: make it mechanically impossible to wear the crown while J1 is mated. Promote that to the fix. Also: R26 and R24 are not "the only current limit" — see (B) above, which bypasses both, and R16–R23 into the ADS1299's input ESD clamps are additional paths with unstated values.
Severity: correct as the top safety class. The isolator (ADuM4160) recommendation is disproportionate for a student project *and* unnecessary once charging and wearing are mutually exclusive. Do specify R24 ≥ 10k — that part of the fix is free and right.

**2 — No legal I2C pull-up rail; U15 SDA/SCL abs-max.** **UPHELD, and under-scoped.**
Text confirmed: `R37.1, R38.1 (I2C pull-ups)` on 3V3_MCU (130); `U15.VDD` and `U9.VDD` both on VSYS_MAIN (225, 232). The reviewer names only U15. **U9 (MAX17048, VDD 2.5–4.5 V) has the identical VDD+0.3 abs-max on SDA/SCL and is on the same rail** — the finding should cite both. The logic that no single pull-up rail is legal at both ends is correct given the rails as drawn.
UNVERIFIED: the quoted DRV2605L sentence. Plausible and consistent with the part's I/O structure, but confirm in the datasheet's abs-max table.
Fix: the MAIN-side 3.3 V LDO from VSYS_MAIN_PRE is correct and proportionate (~$0.30, one part). Note the reviewer did *not* spot the trap in the obvious cheap alternative: you cannot instead run U15.VDD from 3V3_MCU, because `U15.GND` is GND_MAIN (263) and the LRA drive current would then cross NT1.

**3 — U9.CELL is a no-connect; VDD measures the wrong node and sits behind SW1.** **UPHELD.**
Text confirmed: `U9.CELL` under VBAT_MAIN_RAW (171), `U9.VDD` under VSYS_MAIN (225), `VSYS_MAIN (switched, noisy rail) / SW1.B_ON` (223-224). Both consequences are real and the SoC-reset-on-power-cycle point is the better of the two. Fix correct and free.
One caveat the reviewer should have stated: **the netlist never names U9's part.** 0x36 (420) identifies it as a MAX17048/49 family device, and on the MAX17048 CELL is indeed not internally connected. Mark needs-datasheet against the actual BOM line. They did correctly record the consequence that the cell is then never fully disconnected.

**4 — AMP_SD selects left channel.** **DOWNGRADED** from error/certain to underspecified/likely.
Line 426 reads `AMP_SD U11 -> U14.SD_MODE (via resistor per datasheet) [verify]`. The netlist does **not** state the resistor value or topology, and carries a `[verify]`. The claim "lands well above 1.4 V" is only true for a small series resistor: with SD_MODE's internal pull-down (~100k), a 3.3 V GPIO through R gives V = 3.3 × 100k/(R+100k), so R = 330k–2M lands inside the 0.16–0.77 V mix window. The reviewer asserted as certain something that depends on an unstated value. The *substance* — SD_MODE is a four-level analog strap, not a logic input, and this will get mis-stuffed — is correct and worth keeping.
The fix (680k to VDD, AMP_SD open-drain) is good, and their divider arithmetic checks out across 3.0–4.2 V. Thresholds and the internal pull-down value: UNVERIFIED, confirm the MAX98357A SD_MODE table.

**5 — R40 to ground gives 15 dB.** **DOWNGRADED** to style/underspecified.
Line 476: `AMP_GAIN U14.GAIN_SLOT -> R40 -> per datasheet (lowest gain) [verify]`. The netlist **does not say R40 goes to ground** — the reviewer's headline asserts a connection the text does not make, and the text already records the intent and carries `[verify]`. This is a build-ambiguity worth one line of edit, not an error. Gain table as quoted matches my recollection of the part (UNVERIFIED on exact values). Fix — write `R40 = 100k from U14.GAIN_SLOT to VSYS_MAIN` explicitly — is right and costs nothing.

**6 — No 5 V rail; LED supply below WS2812B minimum.** **UPHELD.**
Verified by grep: the string "5V" appears in exactly one place in 502 lines, the net *name* on line 430. VBUS members are F1.2, U1.VBUS, U3.VDD, U8.IN, C2.1 — no LED connection. `U13.VCC` and `D14-D29.VDD` are both VSYS_MAIN (226-227). The misnomer is real and will mislead.
Of the two options, **(b) — specify 3.3 V-capable LEDs (SK6812 / WS2812B-2020) — is the right answer for this project.** Adding a 1 A boost converter to a head-worn flex, on the noisy domain, next to an EEG front end, to feed LEDs you will have to brightness-cap anyway, is disproportionate. Take (b), rename the net, and keep the brightness cap. The ~960 mA figure and the DW01A/Q2 overcurrent-trip warning are both fair.

**7 — U13 pin list incomplete.** **DOWNGRADED** to note, and one part of the fix is wrong.
The four pins (VCC, GND, A, Y) are **internally consistent with a single-supply buffer** such as a 74LVC1G17 — that is a complete pin list, not a missing-net error. The word "level shifter" comes from the brief, not the netlist. So the premise "it cannot be both" resolves in favour of "it is a buffer and the net name is wrong", which is already finding 6.
**Correction to their fix: 74AHCT1G125 is specified for 4.5–5.5 V and is out of range on a 3.0–4.2 V rail** — recommending it here is an error. Use 74LVC1G17 (1.65–5.5 V) if you keep U13, or delete U13 entirely once the LEDs are 3.3 V-capable parts. The VIH margin arithmetic (2.94 V at 4.2 V) is correct and is the reason to prefer a Schmitt buffer over nothing. The 0.1 µF at U13.VCC and 10k pull-down at D14.DIN are good and free. Note C79 is listed on VSYS_MAIN (229) with no owner stated — the reviewer's guess that it is U13's decoupler is reasonable but is a guess.

**8 — U12 IO2/IO3 on two mutually exclusive nets.** **REJECTED — misreading.**
Line 125 reads in full: `U12.VCC, U12./WP(IO2) & /HOLD(IO3) via QSPI (see bus)`. The trailing `via QSPI (see bus)` is an explicit cross-reference to section 7, not a claim of connection to 3V3_MCU. The netlist is not asserting both. The line is badly *placed* (it sits under the 3V3_MCU heading) and should be split so a netlist-import script cannot mis-parse it — that is style, not a definite error, and nothing here would drive QSPI outputs into a rail. The 10–100k pull-up suggestion on IO2/IO3 for the reset window is still a fine minor addition; keep that, drop the rest.

**9 — U17 LED current returns through GND_EEG; PGND absent.** **UPHELD, severity DOWNGRADED to risk/latent.**
Text confirmed exactly: `U17.VLED -> VSYS_MAIN [verify]` / `U17.GND -> GND_EEG` (490-491), under a section headed `9. OPTIONAL PPG (DNP)`. The analysis is right and it is the worst *drawn* current path. But it is DNP, it carries `[verify]`, and the reviewer's own pragmatic conclusion is correct: for this project, **leave it DNP permanently and delete the two lines** rather than engineering a third power domain. VLED range and the PGND pin: needs-datasheet as marked (U18's 1.8 V into U17.VDD is consistent with the part, so that half is right).

**10 — Eleven crossings defeat the single-point tie.** **UPHELD as the crux, with the arithmetic corrected and the fix re-ordered.**
I counted the crossings independently: I2C_SDA, I2C_SCL, LED_DATA_3V3, I2S_BCLK, I2S_LRCK, I2S_SDOUT, AMP_SD, HAPTIC_EN, CHG_STAT_MAIN, PGOOD_MAIN, FG_ALRT = **11**, plus USB_DP/DN = 13. Confirmed. The netlist's note at 267-268 acknowledges three of them (`I2S, LED_DATA, I2C to U9/U15`) and resolves nothing, so it is not a mitigation. The L·di/dt estimate (10 nH × 1 mA/ns ≈ 10 mV) is arithmetically sound.
**The aliasing paragraph is wrong** — see (A). Everything about 512 kHz combs and ±131 Hz folding must be recomputed at 1.024 MHz. The qualitative conclusion survives; the numbers do not.
**Fix re-ordered.** Their option (a), a second MCU on the MAIN domain plus an isolated UART, roughly doubles the firmware for a module deadline and is disproportionate. Take **(d) firmware gating as primary** (it is free and it is the only thing that fully works), then **(c) source-series resistors + fit C34-C41**, then (b) isolators only if measurements demand them.
**An option the reviewer did not offer, which is probably the best one here:** with two independent batteries you are *forced* to join the grounds for any of these signals to work, so the split plane buys you nothing that partitioning would not. Consider deleting NT1 and using **one continuous GND plane with spatial partitioning** — analog corner, digital middle, LED/audio far end, returns kept short by geometry. That is cheaper, easier to lay out on flex, and generally quieter than a thin tie with 11 crossings. The reviewer's "halfway house has the drawbacks of both" is exactly the argument for this, and they stopped one step short of it.

**11 — Animation frame rate, not 800 kHz, lands in band.** **UPHELD.** Correct, non-obvious, and the most useful firmware note in the review. The clearance arithmetic needs redoing at 1.024 MHz (I get 800 kHz harmonics still clear: closest is 2.4 MHz vs 2.048 MHz, 352 kHz away). The constant-total-current cross-fade suggestion is free and genuinely the best available mitigation.

**12 — MAIN off / EEG on back-feeds through slave clamps.** **UPHELD as risk, with one factual correction.**
Ganging is an inference from a single designator with A/B poles (64, 107, 221, 224) — reasonable. The permanent-asymmetry argument (independent batteries, U7/Q2 trip, J3 unmated) is the strong part and is correct.
**Correction: C12 and C13 are on VSYS_MAIN_PRE (line 220), upstream of SW1, not on VSYS_MAIN.** They are not part of the capacitance that creeps up. Also "roughly 2 × 1 mA" assumes ~3.3k pull-ups; R37/R38 have no value in the netlist. The stuck-bus and half-woken-amp symptoms are real and the firmware stuck-bus check is worth doing.

**13 — No pull-downs on AMP_SD, HAPTIC_EN, D14.DIN.** **UPHELD.** Confirmed by contrast with lines 326-328, where `U10.START -> R29 (pull-down)` and RESET/PWDN pull-ups are all present — the netlist is careful on the EEG side and silent on the MAIN side. Two resistors, correct, cheap, do it. DRV2605L EN internal pull-down: needs-datasheet.

**14 — 38 GPIO plus reset plus SWD.** **UPHELD.** I recounted from section 7 and get 38 independently. The P0.00/01 LFXO, P0.09/10 NFC and P0.18 RESET constraints are right; module pad counts are approximately right (UNVERIFIED per part). The netlist's `Assign physical GPIOs during layout` (390) is precisely the deferral being criticised, so this is not handled elsewhere. The recoveries are all sound, and the UICR-rewritten-by-bootloader warning is a good catch. Keep at risk.

**15 — VBAT_EEG_SENSE must be an AIN pin.** **DOWNGRADED** to note. Line 391 already states `VBAT_EEG_SENSE must use an AIN-capable pin` — the netlist handles the constraint; only the assignment is deferred. AIN0-7 mapping as quoted is correct. The residual value is the sizing advice (R7+R8 ≥ 1 M, C10 ≈ 100 nF, pick TACQ) — that is genuinely useful and should be kept as the whole finding.

**16 — No pull-ups on ADS_CS, QSPI_CS, EPD_CS.** **UPHELD.** Verified: none appear anywhere. Pulling ADS_CS to DVDD_ADS rather than 3V3_MCU is the correct detail. Three resistors. Do it.

**17 — DVDD_ADS voltage never stated.** **UPHELD, reclassified** from "error" to spec-gap. Lines 134-140 give `DVDD_ADS / U5.OUT` with no voltage and, unlike 19 other places, **no `[verify]` marker** — so this one genuinely escapes the netlist's own safety net. The 1.8 V failure mode described is real and would be unrecoverable within the pin budget. The intent is almost certainly 3.3 V; the action is one line of text plus U5's part number.

**18 — SPIM3 for instance availability, not throughput.** **UPHELD as note.** The 27 bytes/sample → 216 kbps at 1 kSPS and 3.456 Mbps at 16 kSPS arithmetic is correct, and the conclusion (SPIM3 is not needed for bandwidth) is a useful correction to a common assumption. Note the netlist already handles the instance collision itself: line 416, `I2C (TWIM0 - do not also use SPIM0)`. The errata list is honestly marked UNVERIFIED; **the tSCLK = 50 ns claim should carry the same marker and does not.**

**19 — I2S committed to U14 forecloses the I2S WS2812 driver.** **UPHELD as note.** Allocation confirmed non-colliding. 16 × 24 = 384 half-words ≈ 768 bytes is right. No electrical change; write it into the netlist.

**20 — CHG_STAT_EEG lights on complete, not charging.** **UPHELD as likely.**
Text confirmed: `R6.1 (R6.2 -> D1 anode, D1 cathode -> GND_EEG)` (103), so the LED conducts only when STAT drives high. MCP73831 STAT is tri-state with LOW = charging, HIGH = complete, so the indicator is inverted from any sane intent — though note the netlist never *states* the intent, which is why "likely" rather than "certain" is the right label, and the reviewer hedged correctly. The netlist does already say `STAT is tri-state/open drain` (104), so it is half-aware.
Add: **the '31 vs '32 matters.** MCP73831 STAT is tri-state; MCP73832 STAT is open-drain two-state. Which part is in the BOM determines whether the two-GPIO trick is even needed. Reorienting the LED to sink through STAT is right regardless.

**21 — The netlist's own fix at 210-212 recreates the problem in reverse.** **UPHELD, severity DOWNGRADED to style/low.**
Both halves verified: `D2.anode -> R15 -> 3V3_MCU` (208) does put D2's current across NT1, and the Note's `read CHG through a level-safe buffer` (211-212) is indeed ambiguous about the buffer's supply, where VSYS_MAIN_PRE would exceed U11's 3.6 V abs-max. Good spot on the second half.
But the first half is low-impact: a few mA of **DC** through a net tie produces microvolts of offset, not noise, and only while charging — which, per finding 1, must not overlap with wearing anyway. Both fixes are free, so make them, but this is not a risk-class item.

**22 — I2S rates unreachable; 508 kHz folds to DC.** **DOWNGRADED to note; the second half REJECTED.**
The 44.1/48 kHz-unreachable point is correct and worth knowing, and their MCKFREQ = 32MDIV42 / RATIO 32 → LRCLK 23.81 kHz, BCLK 762 kHz arithmetic checks out. The MAX98357A frame-ratio constraint (32 or 64, not 48) is a real trap.
**The 508 kHz warning is void** — see (A). At fMOD = 1.024 MHz, 508 kHz is 516 kHz clear. Nothing wrong with 762 kHz either; just adopt it for the bone-conduction bandwidth reason, which is the sound argument, and drop the alias justification. Both tables correctly marked UNVERIFIED.

**23 — Drive U10.CLK from U11.** **DOWNGRADED to optional/style.** Text confirmed (138, `U10.CLK -> test pad only` at 330). The determinism argument was the whole justification and it weakens considerably once (A) is corrected — you cannot place interferers in nulls you have mis-located, and the honest trade the reviewer states (costs a pin you do not have, puts an MCU clock on the analog part) tips against it here. Keep the internal oscillator. Revisit only if measurements show a wandering artefact.

**24 — Filterless 300 kHz BTL past the TP9/TP10 electrodes, filters DNP.** **UPHELD, and this is the most practically important finding in the set after (B).**
Text confirmed: `FB1.1 (DNP - fit 0R if unused)` / `FB2.1 (DNP - fit 0R if unused)` (464, 470) — so the default build is two bare traces. And `E_TP9_PINS` (355) / `E_TP10_PINS` (360) are the mastoid sites, i.e. exactly under a bone-conduction puck. The co-location is real and structural, not a layout preference.
The piezo-load analysis is correct and the transducer type is genuinely unresolved in the netlist. But **the hardware/cad/triboelectric point subsumes the electrical one**: a device whose purpose is to vibrate the skull, with dry electrodes clamped to that skull, cannot record clean EEG while it plays. That is the finding. Fit FB1/FB2 as real ferrites by default, name the transducer, and — most importantly — **write "audio/haptics and acquisition are mutually exclusive modes" into the netlist and enforce it in firmware.** Same applies to the LRA on J8.

**25 — U15.IN/TRIG to GND is TI's recommendation.** **UPHELD as note.** Line 439 confirmed. Correct, consistent with I2C GO-bit operation, and the foreclosed-modes consequence is a fair thing to record. The 0R-plus-spare-pad suggestion is a nice cheap option. Nothing to do electrically.

**26 — U16 strapping correct; part ambiguous; reserved pins missing.** **UPHELD as note/needs-datasheet.** Text confirmed: `U16.CS (CS high = I2C mode)` (128) and `U16.SDO/SA0 -> GND_EEG (address 0x18)` (419), both consistent with LIS3DH, and 3.3 V is inside its range. The pin-name-vs-part ambiguity is a legitimate BOM check I cannot resolve from the netlist (the "LIS3DH/MMA-style" phrasing they quote is not in this file). Reserved/ADC pin requirement: needs-datasheet, and worth doing because a missing ground on a reserved LGA pad is a dead-part failure.

**27 — I2C address list is clean.** **UPHELD.** 0x36 / 0x5A / 0x18 / 0x57 (420) are the correct fixed defaults for those four parts and do not collide. Correct, nothing to change, and worth having stated.

**28 — J5 ambiguous between bare FPC and driver module; BS missing.** **DOWNGRADED to note.**
The reviewer's own honest reading is the right one and undercuts their severity: the eight nets — VCI, GND, SCK, MOSI, CS, DC, RST, BUSY — are a **1:1 match for the standard 8-pin EPD driver-module header**, in which case nothing is missing. The netlist also carries `[verify pin name]` on `J5.VCI` (127) and `[verify]` on both `J5.SCL/SCK` and `J5.SDA/SDI` (401-402), i.e. exactly the three pins the ambiguity turns on. The netlist's own markers already flag this. The actionable residue is one line: name the panel/module part number. The BS/BS1 point is correct *if* it is a bare FPC, and the EPD_BUSY pull is a good free addition.

**29 — EPD charge pump sits inside the clean domain.** **UPHELD as risk — best original finding in the set.**
Confirmed structurally: `J5.VCI` on 3V3_MCU (127), `J5.GND` in GND_EEG (254). Unlike the LEDs and audio there is no domain boundary at all, so this interferer is unavoidable by architecture. The fix (ferrite plus 10–22 µF local bulk, separated return, load switch, firmware gating) is cheap and correct. Add EPD refresh to the same mutual-exclusion list as audio and LEDs.

**30 — U11.VBUS not connected.** **UPHELD as a definite error** (conditional on USB device mode being wanted). Grep confirms the string VBUS appears only at lines 21, 22, 25, 27 — `U11.VBUS` is nowhere in 502 lines, and the VBUS net's members are F1.2, U1.VBUS, U3.VDD, U8.IN, C2.1. Without it USBD cannot enumerate and USB_DP/USB_DN are dead copper. The 4.7 µF requirement is right. Note the mild internal tension with their own finding 1: since the netlist *does* list `U11.D+`/`U11.D-`, a module exposing those very likely exposes VBUS too. Simplest resolution, consistent with finding 1's conclusion: **delete U11.D+/D- and make J1 charge-only** — then this finding closes and the 12 Mbps crossing in finding 10 goes with it. Do it for the pin budget and the crossing count, not because it fixes the leakage hazard (it does not).

**31 — WS2812 idle current, no off switch.** **UPHELD as note.** 16 × ~1 mA ≈ 16 mA on a small cell is real, and the framing — the switch is an EEG-quality control, not just a power saving — is the right reason to fit it. Pairs correctly with the D14.DIN pull-down from finding 13 and with the load-switch/sequencing idea in 35.

**32 — U10.GPIO1..4 floating on test pads.** **UPHELD as note.** Line 331 confirmed. **Prefer the firmware half of their fix** (write the GPIO register at init — free) over four resistors, and confirm the reset-state default as they suggest. Genuinely minor.

**33 — SW2 unprotected into a GPIO on the clean plane.** **UPHELD as risk.** Confirmed: `BTN SW2.1 -> U11 (internal pull-up), SW2.2 -> GND_EEG` (449), no protection anywhere. For a head-worn device donned by hand this is routine, not exceptional, and the discharge lands on the one plane you cannot disturb. Two components at the switch. Do it.

**34 — BLE near electrode leads; C34-C41 DNP; R16-R23 unvalued.** **UPHELD, and I would make this the top non-safety action item.**
Confirmed: `Optional RC (DNP): C34-C41 from each INxP to AVSS/GND per TI ref [verify]` (319); grep confirms R16–R23 carry no values anywhere. PGA rectification of 2.4 GHz with a BLE-interval envelope landing in band is a real and well-documented effect. Fitting C34-C41 at first build simultaneously addresses the RF, the class-D 300 kHz from finding 24, the cross-domain coupling from finding 10, and the anti-alias requirement. Cheapest highest-value change in the review.
**One correction to the values:** prefer the low end of their 10–51k range. At 51k the series resistor's own thermal noise is ≈ 29 nV/√Hz, comfortably above the ADS1299's input noise floor at high gain; 10k gives ≈ 13 nV/√Hz. Use **10k with 4.7 nF** (≈ 3.4 kHz corner) rather than 51k.

**35 — SW1 inrush and pole skew.** **DOWNGRADED to note, with a correction.**
The pole-skew half is right and is the honest root cause of finding 12 — keep that. **The inrush half is overstated on two counts.** First, `C12.1, C13.1` are on VSYS_MAIN_PRE (220), *upstream* of SW1 — they are a source for the inrush, not a load charged through the contact. Second, "several hundred µF" is invented: no capacitor in this netlist has a stated value, and C63–C78 read as the sixteen per-LED decouplers, which conventionally total ~1.6 µF, not hundreds. The surviving concerns are the ~1 A *running* current through a small slide switch and the skew.
Proportionate fix for this project: rate SW1 for ~2 A and keep it, or make SW1 a logic input driving load switches **if** you are already adding the MAIN-side LDO from finding 2 and the LED load switch from finding 31 — at which point deliberate sequencing is nearly free and worth having.

**36 — No source-series resistors; R39 unvalued.** **UPHELD as style/note.** Grep confirms R39 has no value (430-431) and no clock line has a series element. 22–100 Ω at each driver is standard, free, and for the cross-domain lines it is the same mitigation as finding 10's option (c) — merge the two. The 33–100 Ω-not-470 Ω advice for R39 is right; the stated reason is slightly overblown (470 Ω into a WS2812's input capacitance is still a nanosecond-scale RC, so it does not threaten a 150 ns window on its own — the real reason is the flex run's distributed capacitance), but the recommendation stands.

---

## Summary

- **UPHELD as-is or with minor notes:** 3, 6, 9(severity down), 11, 12, 13, 14, 16, 17(reclassified), 18, 19, 20, 24, 25, 26, 27, 29, 30, 31, 32, 33, 34, 36
- **DOWNGRADED:** 4, 5, 7, 15, 21, 22, 23, 28, 35
- **REJECTED:** 8 (misreading of line 125), and the causal claim + headline fix of 1 (the hazard is real; USB data does not cause it and removing USB data does not fix it); the 508 kHz half of 22
- **Reviewer errors to propagate back:** fMOD is 1.024 MHz not 512 kHz (affects 10, 11, 22, 23); 74AHCT1G125 is out of voltage range on a 3.0–4.2 V rail (7); C12/C13 are upstream of SW1 (12, 35); U9 shares U15's I2C abs-max problem and was omitted (2)
- **Missed, higher severity than anything reported:** `J16.2 & J17.2 (ear clip guards)` are unresisted members of GND_EEG (line 254) — a potential zero-ohm skin path to both earlobes that bypasses R26 and R24 entirely, present whenever a charger is attached, independent of USB data. Resolve what those conductors physically are before anything else on this list.