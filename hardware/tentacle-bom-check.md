# Crown netlist vs the finished Tentacle boards (2026-10-26)

> **Later change, 2026-10-31:** J18 is a real 1x05 programming header. J27, J28, J14 and the ERM drive (Q3, D21, R51, R52) are gone, as are J12 and the whole of CH8 (R24, R47, C96; the unused IN8 pins tie to AVDD). J25 is now 1x06: 3V3, GND, I2C and two analog-capable GPIOs (`BRK_P0_02`, `BRK_P0_03`). 145 components, 109 nets in `crown.net`, 448 nodes, 475 pad nodes, 25 unique JLC part numbers, 10 not on the panel = $15.00. Fit: 116 JLC, 1 CONSIGN, 19 HAND, 2 DNP, 7 PCB. 81 of the 103 resistors and capacitors are 0201.

Question: is the crown netlist up to date with the BOMs of the finished Tentacle
(Refugee-AR) boards, including microcontrollers and the wires coming off the board?

**Answer: partly.** None of the Tentacle BOMs has changed since the crown netlist was
last edited. The newest Tentacle output is 2026-10-16 01:24; `netlist.txt` was edited on
2026-10-18. Every LCSC code the netlist cites does match the panel, and the MCU is the
same ISP1807-LR-RS (`C5264268`). But the sharing analysis behind it
([panel-shared-parts.md](panel-shared-parts.md)) read only the **Main Board** BOM. It
missed the Polariser v2 and GM4108 codes that share the same panel, and it overlooked
two Main Board parts.

> **Status 2026-10-26, later the same day: applied.** The fixes below are in `netlist.txt`,
> `parts.csv` (new: value, package, LCSC and fit per designator) and the generator. The
> crown then added **8 lines ($12.00)** to the panel order; `netlist_check.py` computes this
> on every run against the panel BOM. *(Now 6 lines, $9.00: see the last bullet below.)* Two
> decisions changed the plan:
> - **J5 is a hand-fitted 2.54 mm header** to an e-ink module (user decision), not a 24P FPC.
> - **The ISP1807 pin finding below was wrong and is retracted** (see Microcontroller).
>
> **Later still, the same day.** Four more changes followed, and the board stayed at 8 lines,
> $12.00. A fifth, the 2.54 mm change in the last bullet, brought it to 6 lines, $9.00:
> - **Servos: 6, not 5.** There are now 4 × 2 g eye servos plus 2 × 9 g wing servos. A new
>   socket, J26, uses the same 5-pin PH part as J22. The eye servos are split 2 + 2 over J22 and
>   J26, so every servo harness is the same two-servo harness. *(Superseded by the last bullet:
>   each servo now has its own 3-pin header.)*
> - **5 V 2 A supply budget** (netlist section 3). With no limits, the actuators could draw
>   ~2.8 A. Under the firmware rules the worst case is ~1.45 A for tens of ms. The rules: wings
>   and eye never move together, wing starts are staggered by at least 30 ms, pulses are cut to the
>   idle group, and the stones are capped at ~250 mA. Two VBUS_SENSE checks back them up. During
>   a move, a sag guard at ~4.6 V stops the servos and dims the stones; its threshold and debounce
>   are set on the bench, because a wing start alone can dip V5 to ~4.5 V on a 1 m lead. When
>   idle, with ACT_EN low, a cutout trips at 4.5 V and releases at 4.8 V.
>   *Corrected 2026-11-02: stones are 80 mA at most and full on or full off; the sag guard turns them off; every firmware rule is a requirement until firmware exists (netlist section 3).*
> - **Breadboard headers J27 and J28** (hand-fitted, 2.54 mm, no line). J27 (1×11) carries 3V3,
>   GND, the last six spare MCU pins and I2C. J28 (1×08) carries VACT, GND_MAIN and PCA9685
>   PWM10–15. Together with J25, every spare MCU pin is now on a header.
> - **KiCad import.** `import_to_kicad.py` put `crown.net` on `../PCB/EEG 1/EEG 1.kicad_pcb`: 156
>   footprints, 136 nets, 4 copper layers, with DNP/HAND/PCB flags set. The project schematic is
>   empty by design, so never run "Update PCB from Schematic" (README.md). *(Re-imported after
>   the 2.54 mm change: 159 footprints, 549 pad assignments verified, 0 mismatches.)*
> - ~~**Open safety item, user decision pending.**~~ **Closed by the gender split (last bullet).**
>   Moving J14 (see Wires) only stopped an electrode lead from *mating* with VACT. A 2-pin PH
>   electrode plug could still be forced in offset onto pins 1–2 of any 5-pin PH actuator socket
>   and put its skin contact on VACT. The options were different connector families for
>   electrodes and actuators, or accepting the risk with labelled, colour-coded harnesses.
> - **Later still: every wire connector is a hand-fitted 2.54 mm through-hole header** (user:
>   "maybe make them 2.54mm headers then I have options"). There is no JST at all now.
>   - **Electrodes** J6–J11, J16 and J17 (J12 DNP) are 1×02 **female** sockets on the board, with
>     male-pin leads.
>   - **One male 1×03 header per actuator**, in hobby-servo order: 1 signal, 2 VACT, 3 GND_MAIN.
>     The eye servos are on J22, J26, J29 and J30 (PCA9685 LED0, LED1, LED2, LED9). The wings are
>     on J23 (left, LED3) and J31 (right, LED4). The stones are on J24, with 1 LED_D0. The ERM is on
>     J14, as 1 NC, 2 VACT, 3 HAPTIC_DRIVE.
>   - **The gender split closes the safety item.** Every header except the electrode sockets is
>     male: the actuator headers and J5, J25, J27 and J28. An electrode lead cannot mate with any of
>     them at any offset, and a servo or stone plug cannot go into an electrode socket. Still
>     test-insert the real parts both ways (netlist section 10).
>   - **The two JST lines, C295747 and C265104, are gone.** That leaves 28 JLC codes, of which
>     **6 are new lines, $9.00**: C1518204, C7196, C113952, C393939, C476817 and C473398. The fit
>     split in `parts.csv` is JLC 121, CONSIGN 1, HAND 24, DNP 5, PCB 8. The 8 electrode sockets and
>     the 8 actuator headers are now HAND.
>   - **Current.** Each servo has its own header, and a 2.54 mm pin is rated ~3 A, so no pin
>     carries more than one stalled MG90S (0.9 A).
>   - **F1 is an 1812 PPTC only.** A 1206 does not fit its `Fuse_1812_4532Metric` land; an
>     earlier note said it did.
>   - **Counts then:** 139 nets, 522 nodes, 159 components; 159 footprints imported.
> - **2026-10-30: the four eye servos share one 6-pin header, `J22`** (1 VACT, 2 GND_MAIN, 3-6
>   signals). J26, J29 and J30 are gone; the wings keep J23 and J31. This supersedes the per-servo
>   headers above. Still 6 lines, $9.00. **Counts now:** 139 nets, 516 nodes, 156 components, fit
>   split HAND 21. Re-imported into KiCad: 156 footprints, 543 pads verified, 0 mismatches.
> - **2026-10-30: 0201 wherever possible** (user decision, to shrink the board). This supersedes
>   the line counts above. Now 27 JLC codes, 17 on the panel, **10 new lines, $15.00**: C106224,
>   C113952, C161371, C270344, C335106, C393939, C473398, C476817, C7196 and C76939. C1518204 is
>   gone: the input filter, C42 and C108 are 1 nF C0G 0201 C161371. Nothing depends on the GM4108
>   boards now; C967633, C473482, C15525, C270361 and C270366 depend on Polariser v2. Not yet
>   imported into KiCad. `netlist.txt`, "DECISIONS MADE 2026-10-30", lists every change. Findings
>   below that name C1518204, C25905, C307331 or 4.7 nF are as of 2026-10-26.

Method: three readers covered the panel boards, the other Tentacle boards and the crown.
A diff stage produced 19 findings. Three verifiers then tried to refute each one, from
three angles: source truth, electrical, and cost/logistics. **None was refuted.** Where a
verifier corrected a detail, the correction is used below.

Paths: `T` = `/Users/kai/Code/Refugee-AR/hardware`. The panel is `T/sunstone/Panel 1/panel/panel_bom_jlc.csv`
(1× Main Board + 1× Polariser v2 + 4× GM4108, built as 2 panels per `panel_bom.py:62`).

## Which Tentacle boards count

| board | status | on the panel order |
|---|---|---|
| Main Board | finished; fab package cut 2026-10-16; BOM matches its source exactly (270/270) | yes |
| Polariser v2 | finished | yes |
| GM4108_FOC | finished (uncommitted edits are dated 2026-10-01, older than the BOM) | yes ×4 |
| radio, stereo_camera | merged into the Main Board (`main_board.py`) | no; their codes buy nothing |
| puck v0–v4 | separate product | no |

## Cost, restated as "new lines added to the panel"

The docs say ~27–30 unique parts ($40–45), but that charges $1.50 for parts the panel already pays for.

| | new lines | fee |
|---|---|---|
| as designed today | 11 | $16.50 |
| take LSM6DS3TR-C (U16) and AFC07 (J5) | 9 | $13.50 |
| ~~also give J23/J24 the 5-pin JST~~ (superseded) | ~~8~~ | ~~$12.00~~ |
| instead, make every wire connector a hand-fitted 2.54 mm header | 6 | $9.00 |
| then 0201 wherever possible (2026-10-30) | 10 | $15.00 |

The 11 lines today are C1518204, C7196, C113952, C393939, the ADS1299, the LM27762, the
accelerometer, the J5 FPC, and the 2-, 4- and 5-pin JSTs.

*Outcome at first: 8 lines, $12.00. The AFC07 row is superseded. J5 became a hand-fitted header
to a module, which also has no line, so the total is the same.*

*Final outcome, later on 2026-10-26: 6 lines, $9.00. Every wire connector became a hand-fitted
2.54 mm header, which removes all three JST lines of the 11-line baseline (−$4.50) and makes
the J23/J24 row moot.*

*Superseded 2026-10-30: 10 lines, $15.00. The 0201 change adds C106224, C161371, C270344, C335106
and C76939 and drops C1518204, because the panel has no 0201 in those values.*

Not priced yet: the LM27762 feedback resistors, 31 capacitors with no value, and the e-ink
booster if J5 is a bare panel. All of those can come from panel reels. *(Done: every value is now in
`parts.csv`, none of them adds a line beyond the 6 (8 while the connectors were JST), and there is
no booster because J5 drives a module.)*

## Microcontroller

- **Same part and footprint as the Main Board.** Import
  `T/sunstone/Panel 1/Main Board/MainBoard.pretty/Insight_ISP1807-LR_LGA-78_8x8mm.kicad_mod` and
  take pad numbers from the `PINMAP` in `isp1807.py`.
- ~~**Bug: two crown signals sit on pads the module does not bond out.**~~ **RETRACTED.**
  This repeated a comment in the sunstone `isp1807.py:17-19`, and that comment is wrong.
  DS1807 R19 section 3 lists **P1.04 = pad 63** and **P1.01 = pad 64**, and Insight SiP's
  own Eagle library (`T/sunstone/Panel 1/Main Board/vendor/ISP1807LR_Int.lbr`) agrees. Only P0.00
  and P0.01 (the module's internal 32 kHz crystal) are unbonded.
  - The crown allocation stood then: `ACC_INT1` on P1.01 (pad 64) and `J25.6` on P1.04 (pad 63).
    *Corrected 2026-11-02: both ports are spare now. `ACC_INT1` moved to P1.13 in the pin review
    and `J25` was cut on 2026-10-31. gpio-allocation.md has the final tables.*
  - The supply pad is `VCC` (26), not `VDD` - that part was right.
  - **Tentacle bug:** the Main Board's `isp1807.py` PINMAP stops at 62 and its docstring
    counts 43 usable GPIO. There are 45. The board itself is unaffected, since it leaves
    pads 63 and 64 unconnected.
- **Support network the crown netlist leaves out.** *(Applied: netlist sections 4 and 7; the
  decoupling is C50, C51 and C52.)* Copy these from `isp1807.py`:
  - VBUS pad 12 to GND, because the nRF's USB is unused.
    *Superseded 2026-10-31: pad 12 is on `VBUS_MCU`, because the crown uses the module's own USB
    (netlist section 7).*
  - OUT_ANT pad 20 bridged in copper to OUT_MOD pad 22. Without that bridge the internal
    antenna is not connected.
  - An 18 × 8 mm keep-out on all four layers.
  - VCC decoupling: C5142565 + C52923 + C15850.
- **Sourcing.** JLC stock is 0. Consign **four** modules: two crowns plus two Main Boards,
  since two panels are built. That is about $48. The interior pads need plugged via-in-pad,
  which the panel order already includes. *(Corrected 2026-10-26: this said "51 interior
  pads", which is the sunstone `isp1807.py` figure over all 78 pads. Counted from the
  footprint, 45 of the 64 electrical pads are interior, as `netlist.txt` says. The 14 NC
  pads, 65–78, are all on the edge. The 51 counts the six 0.8 mm edge pads (1, 7, 25, 31, 68,
  75) as interior.)*

## Wires coming off the board

- **The panel carries no JST of any kind.** Every wire exit on the panel boards is hand-fit:
  - J_POL, a 2.54 mm header
  - J_GNSS_LINK, a PicoBlade 1.25 mm
  - GM4108 terminals
  - test pads

  So the crown's JSTs are new lines whatever family is chosen. *(Moot since the 2.54 mm change:
  the crown has no JST now, and its headers are hand-fitted like the panel's.)*
- **The JST family is contradictory today.** `netlist.txt:650` says PH, while
  `kicad_pinmap.py` and `crown.net` put the **JST-SH** SM02B footprint on all ten 2-pin
  connectors. Use **PH SMD right-angle**:
  - S2B-PH-SM4-TB `C295747`
  - S4B `C265102`
  - S5B `C265104`

  PH is rated 2 A per contact. SH is rated 1 A, which J23 exceeds when both MG90S stall
  (~0.7–0.9 A each). The puck v4 also uses PH SMD.

  *(Applied at the time: PH throughout, with two parts. The 2-pin C295747 was used on 8 sockets
  plus J12 DNP. The 5-pin C265104 was used on 5: J14, J22, J23, J24 and J26. The 4-pin S4B was
  not used.)*

  *Superseded later on 2026-10-26: there is no JST at all. Every wire connector is a
  hand-fitted 2.54 mm header: 1×02 female sockets for the electrodes and a 1×03 male header per
  actuator. A 2.54 mm pin is rated ~3 A, and each servo has its own header, so no pin carries
  more than one stalled MG90S (0.9 A).*
- **Optional, −$1.50: give J23 and J24 the same 5-pin part as J22.** *(Applied at the time. J14
  and J26 used that part too. Superseded by the 2.54 mm headers: the convention is now servo
  order, 1 signal, 2 VACT, 3 GND_MAIN, and J24 is 1 LED_D0, 2 VACT, 3 GND_MAIN. A cross-plug
  between actuator headers is still harmless.)*
  - Use one convention on every harness: pin 1 VACT, pin 2 GND_MAIN, pins 3+ signals,
    with no second ground pin.
  - J24 becomes: 1 VACT, 2 GND_MAIN, 3 LED_D0, 4 NC, 5 NC.
  - A cross-plugged harness then only ever lands signal on signal or on NC.
- **Safety: J14 (the ERM motor) uses the same 2-pin part as the electrodes.**
  - J14 pin 1 is VACT (5 V).
  - On an electrode lead, pin 1 is the skin contact.
  - An electrode lead plugged into J14 puts 5 V DC on the wearer. The current returns
    through the 100k legs, hundreds of µA in total against the 10 µA the design allows.
  - Fix, $0: put the ERM on the 4- or 5-pin PH part, wired as 1 VACT, 2 HAPTIC_DRIVE,
    rest NC.
  - *Applied, but this fix was not enough on its own, and the remaining risk was an open safety
    item (superseded: now closed, see below).* The change stopped an electrode lead from mating
    with J14. It did not stop one from being forced in offset: a PH shroud is an open box, and
    JST does not key one size against another. So a 2-pin electrode plug pushed onto pins 1–2
    of any 5-pin actuator socket still put its skin contact on VACT. The choice was between
    separate connector families and labelled, colour-coded harnesses.
  - **Closed later on 2026-10-26 by the gender split.** J14 is now a 1×03 2.54 mm **male**
    header, 1 NC, 2 VACT, 3 HAPTIC_DRIVE. Every electrode connector is a **female** socket with
    a male-pin lead, and every other header is male, so an electrode lead cannot mate with J14
    or any other header at any offset (netlist sections 6 and 8). Still test-insert the real
    parts both ways (netlist section 10).
- **J5 (e-ink) - SUPERSEDED: user decision, header not FPC.** J5 is now a hand-fitted
  1x08 2.54 mm header to a Waveshare-style module (stock cable is PH2.0 to Dupont), pinout
  1 VCC, 2 GND, 3 DIN, 4 CLK, 5 CS, 6 DC, 7 RST, 8 BUSY. The module has its own booster.
  On it, RST low powers the module off, so firmware holds it low through readings. *[Corrected 2026-11-02: the panel is 2.9 in 128 x 296 four-colour. No firmware exists yet, so this is a requirement, and whether RST low powers this panel off is unchecked.]* The
  FPC analysis that follows is kept for the record.
- *(was)* **J5 (e-ink FPC).** The panel already has Jushuo **AFC07-S24FCA-00 `C262567`**
  (24P, 0.5 mm, bottom contact, slide lock), on the Main Board's camera ports.
  - Reuse it only if the e-ink tail is 24P / 0.5 mm / 0.3 mm thick, its fingers face
    *down* in the mounted orientation, and pin 1 matches.
  - The e-ink panel model is still unnamed. Only 8 of J5's 24 pins are defined, and a bare
    panel also needs its booster network (GDR, RESE, VGH/VGL/VSH/VSL/VCOM).
  - **Name the panel or module before layout.** A module with the booster built in may not
    use a 24P FPC at all.
- **J1 (USB-C).** Keep `C393939`. The panel's 24P Amphenol `C5119948` would save the
  $1.50 fee, but it costs ~$1.27 more per unit, and there are two crowns per order.
- **J18 SWD.** `crown.net` gives J18 only VCC and GND. Wire SWDIO, SWDCLK and nRESET to
  ISP1807 pads 28, 30 and 13. *(Applied: the nets are SWDIO, SWCLK and NRESET.)*
- **J25.** Pin 14 offers VACT, but J25's only ground is on GND_EEG, so add-on current would
  return through NT1. Drop VACT from J25, or give actuator-power add-ons their own
  GND_MAIN connector. *(Both applied. J25 pin 14 is now a second GND_EEG, and J28 is the
  GND_MAIN-side header for add-ons that need actuator power.)*

## Panel parts the crown should switch to

| crown | now | switch to | effect |
|---|---|---|---|
| U16 accelerometer | LIS3DH (no code; C15134 stock 0) | **LSM6DS3TR-C `C967633`** (Polariser U6) | −$1.50. Also adds the **gyro** the motion gate wants (design-decisions.md §10). Address 0x6A. Power the gyro down during a reading, or measure the noise floor with it on. *Applied.* |
| J5 | no part | ~~**AFC07-S24FCA-00 `C262567`**~~ | ~~−$1.50, only if the tail matches (see above)~~ **Superseded:** J5 is a hand-fitted 1x08 header to an e-ink module, which also has no line. |
| R53/R56 USB-C Rd | 2k+2k+1k chains (6 resistors) | one **5.1k `C25905`** per CC line (GM4108) | $0; 4 fewer placements; exact spec value. *Applied. Superseded 2026-10-30: the 0201 `C270344`, a new line.* |
| R37, R38, R52 10k | package unstated | `C25744` 10k 0402 (GM4108) or `C473048` 0201 | $0 either way. C25744 may leave the panel if GM4108 is reworked (`gm4108_foc.py:192-203`), so C473048 is the safe zero-fee choice. *Applied: all three are C473048 0201, and the crown no longer uses C25744.* |

Parts to keep as new lines, because the panel substitute would hurt the design:
- **D22** (SMAJ5.0A): SMAJ24A clamps at 38.9 V.
- **C89–C95** (C0G 4.7 nF): every nF capacitor on the panel is X7R. *(1 nF C0G 0201 `C161371`
  since 2026-10-30, still a new line for the same reason.)*
- **C16** (tantalum).

**ADS1299:** use the 8-channel **ADS1299IPAGR `C476817`** (stock 1,399 in the 2026-08 snapshot).
The 4-channel part cannot provide CH5–CH7, and CH7 is the gaze pair.

## Netlist bugs found along the way

- **LM27762 (U6):**
  - The real part is LM27762DSSR `C473398`, **WSON-12 2×3**, not WSON-10 3×3.
  - FB+ and FB− are shorted onto CPOUT in `crown.net`.
  - There are no feedback-divider resistors at all, so the ±2.5 V rails would be
    unregulated. Add the dividers from panel reels.
  - Caps per SNVSAF7C: C15850 for CIN, COUT and CPOUT; C52923 for the flying cap.
    *(Corrected 2026-11-02: C111 is 22 µF 10 V C86295 now, and the board does not meet the 10 µF sink limit; see netlist section 1. Then:)* *(As built: CIN is C111, 4.7 µF C19666, sized to keep V5 near the USB-C 10 µF sink
    limit. COUT C7/C8 and CPOUT C15 are C15850, and the flying cap C9 is C52923.)*
    *(Superseded 2026-10-30: C7/C8 are 10 µF 6.3 V 0402 `C15525`, C9 is 2.2 µF 10 V 0201
    `C335106`. C15 stays C15850.)*
  - *All four points applied: WSON-12 land, dividers R60–R66, thermal pad to GND_EEG.*
    *(Divider re-solved in 0201 on 2026-10-30: R60 100k + R61 10k over R62 100k + R63 1k5 gives
    +2.500 V, R64 100k + R65 5.1k over R66 100k gives -2.502 V, span 5.003 V.)*
- **ADS1299 caps** (map to panel reels):
  - C18 (VCAP3) needs a 100 nF in parallel with its 1 µF.
  - C21 (VREFP) should be **C45783 22 µF**, because 10 µF 0805 derates below the 10 µF
    minimum.
  - C20 and C63–C66 should be C307331 (50 V 0402). *(Superseded 2026-10-30: C20 is 100 nF
    25 V 0201 `C76939`, C63–C66 are 100 nF 10 V 0201 `C5142565`.)*
  - BIAS feedback: R25 = 1 MΩ `C473482` with C42 = C1518204, or at minimum 3×100k in
    series. **Not a single 100k.** *(C42 is 1 nF C0G 0201 `C161371` since 2026-10-30: bias
    pole ~159 Hz, was ~34 Hz.)*
- **`crown.net` is not safe to import.** *(Superseded: every item below is fixed except
  J1's land, which is still `[verify]`. DNP/HAND marks are now the `Fit` field, and the import
  turns them into KiCad flags. `crown.net` was imported into KiCad on 2026-10-26.)*
  - ADS GPIO1–4, TP1–4 and RESV1 are shorted into one net. RESV1 should go to DGND, and
    each GPIO should have a ≥10k pull-down.
  - Multi-pad pins get only their first pad: J1 VBUS and GND; U10 AVDD, AVSS, DVDD and
    DGND.
  - D14–D17 are placed on the board as WS2812s, though they are off-board.
  - R26 is one resistor, not three in series.
  - Every passive has a 0603 footprint.
  - J1 has the wrong USB-C land.
  - Several parts have no footprint: U11, J5, J18, J22–J25.
  - There are no DNP or HAND marks.
  - The QSPI and SWD nets are missing.
- **Stale documents:**
  - panel-shared-parts.md:
    - "~$3 each"
    - "10k is 0201"
    - R30–R36 and D2 rows, which no longer exist
    - a charger, fuel gauge and battery JST
    - "8-channel ADS1299 unavailable"
  - netlist.txt:1006 still credits the reversed C16 swap as [DONE].
  - The spare-GPIO count is stated five different ways.
  - README.md:25 reports 227 components, against 142 today.
  - `netlist.pre-powerbank.txt` is referenced but missing.

  *Status at the end of 2026-10-26: all addressed.*
  - panel-shared-parts.md strikes or corrects each of those rows.
  - netlist.txt now records the C16 swap as reversed.
  - The spare count is 17 in netlist.txt and gpio-allocation.md: 11 on J25 and 6 on J27.
  - README.md gives the current counts: 159 components since the 2.54 mm change (156 before).
  - `netlist.pre-powerbank.txt` never existed. The references to it now point to
    `netlist-v1-flex.txt`.

## Spotted in Tentacle (not crown work)

- Main Board `J_GNSS_LINK` records `C7430461`, a **5-pin** part, on a 7-pin footprint.
  The 7-pin part is `C19272392`. It is hand-fit, so it matters only when buying it.
- `panel_bom_report.md`'s provenance row still says the Main Board is "STALE 445 vs 417".
  That is out of date: its BOM matches the source.
- `isp1807.py`'s docstring says 51 of the 78 pads are interior and 27 are on the outer ring.
  The six 0.8 mm pads at ±3.5 mm (1, 7, 25, 31, 68, 75) reach the same outer edge as the ring,
  so the count is 33 outer and 45 interior. All 45 interior pads are electrical. *(Added
  2026-10-26.)*
