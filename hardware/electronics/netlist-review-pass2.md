# Netlist review - second pass (datasheets available)

> **Status 2026-10-26:** a review of the September (v1) netlist, so its line numbers and many designators no longer match. The current status of its findings is in `README.md` ("Before layout") and `netlist.txt` (v2). Most are resolved or went with the parts they named; the earlobe `J16.2` / `J17.2` item is still open, as a build rule.

## Lens 2 — ADS1299 analog front end and electrodes (netlist sections 5 and 6), checked against TI SBAS499C (ADS1299/-4/-6, Rev. C, Jan 2017) extracted to /private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/ads1299.txt. Netlist read in full: /private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/netlist.txt

### [blocker] J16.2 / J17.2 tie the earlobe clips' second contact to GND_EEG, which is DC-connected to USB ground

**Nets:** GND_EEG, NT1.1/NT1.2, GND_MAIN, J1.GND, J1.SHIELD, J16.1, J16.2, J17.1, J17.2, R24, R26

**Problem:** Section 4 puts "J16.2 & J17.2 (ear clip guards)" on GND_EEG. GND_EEG meets GND_MAIN at NT1 (a 0-ohm net tie), and GND_MAIN contains J1.GND and J1.SHIELD. So J16.2 and J17.2 are at USB ground potential with zero series impedance. Most cheap ear-clip electrode assemblies are two-jaw clips with a metal contact on BOTH jaws. If J16 or J17 is such a part, or if pin 2 is a cable shield that is exposed anywhere the lobe touches it, then the wearer's earlobes are hard-wired to system ground and R24 and R26 are bypassed entirely - they become the lowest-impedance patient connection in the crown. This defeats every other current-limiting measure in the design and it is on both ears, i.e. across the head.

**Fix:** Establish from the clip's mechanical drawing whether pin 2 is a skin contact or a cable shield only. If it can touch skin: it must not be a patient connection - either use a single-contact clip, or bring pin 2 out through its own limiting resistor of the same value as R24 and treat it as a second electrode. If it is genuinely a cable shield: do not return it to GND_EEG (see the guard finding) - drive it from BIAS_OUT, or leave it open at the clip end and grounded only at the PCB end, and make sure the shield's insulation cannot be pierced by the clip's spring. Either way, add a printed note on the harness drawing that no ear-clip contact other than J16.1/J17.1 may touch skin.

**Confidence:** needs-datasheet

### [blocker] R16-R23 and R24 carry no value, and they are the patient current-limit resistors for eight scalp sites and the reference ear

**Nets:** R16-R23 (E_CH1..E_CH8 -> U10.IN1P..IN8P), R24 (REF_ELECTRODE -> U10.SRB1), R26, J16.1, J17.1

**Problem:** Section 5 lists R16-R23 into IN1P..IN8P and R24 into SRB1 with no values anywhere in the netlist, while R26 is the only resistor in the whole electrode subsystem given a constraint (>=270k). That is backwards. The BIAS leg is driven by a current-limited on-chip amplifier; the eight measurement legs and the reference leg go straight to ADS1299 pins whose internal protection is diode clamps to AVDD and AVSS (Abs Max note 2: "Input pins are diode-clamped to the power-supply rails"). Under a single fault - a damaged input, a latched clamp, ESD damage - the full 2.5 V rail appears behind the clamp and R16-R23/R24 are the only thing between that rail and the wearer's scalp and left earlobe. The datasheet itself frames RFilt this way: "The value of RFilt has a minimum set by technical standards for medical electronics." If someone reaching for low noise populates these as 1k or 4.99k (TI's own bench figure, Figure 74, uses 4.99k with a signal generator, not a person), a single fault gives 2.5 V / 4.99k = 500 uA into the scalp.

**Fix:** Specify all nine as the same value, and size them from the fault current, not from noise. For 2.5 V across the resistor: 50 kohm gives 50 uA, 100 kohm gives 25 uA. With DRY electrodes you can afford this almost for free - a 200 kohm dry contact already contributes 57 nV/rtHz, so 100 kohm (40.7 nV/rtHz) sits below the electrode's own thermal noise. Recommendation: R16-R23 = R24 = 100 kohm, 1%, thin film, all from one reel; drop to 47 kohm only if you measure and dislike the noise floor. Cross-check the consequences and they are all benign: 300 pA input bias current x 100k = 30 uV offset per channel (negligible against dry-electrode offsets), and 100k against the ADS1299's 1-Gohm minimum DC input impedance is a 0.01% gain error. R24 MUST equal R16-R23 in value and tolerance - it is the matching partner for CMRR, see the CFilt finding.

**Confidence:** certain

### [blocker] Fitting the optional buffers U19-U25 deletes the only series resistance between the scalp and a semiconductor pin

**Nets:** E_AF7_PINS/E_AF8_PINS/E_TP9_PINS/E_TP10_PINS/E_FZ_PINS/E_O1_PINS/E_O2_PINS, R30-R36, U19-U25.IN+/OUT/V+/V-, C43-C49, AVDD_P2V5, AVSS_N2V5

**Problem:** Section 6 wires each island as: pogo pins -> R30.1 AND U19.IN+ in parallel, with R30.2 / U19.OUT -> R16.1. In the passive build R30 = 0R so R16 is the limiting resistor. In the ACTIVE build R30 is DNP and the electrode node lands directly on U19.IN+ with nothing in series at all. An op-amp input pin is diode-clamped to its supplies exactly like the ADS1299's, and U19-U25 are powered from AVDD_P2V5/AVSS_N2V5. So the active option converts a current-limited electrode into an unlimited one, on all seven scalp sites, and it does so silently - the change looks like a population option, not a safety change.

**Fix:** Add a per-island series resistor between the pogo node and U19-U25.IN+ (call it R41-R47, same 100 kohm class as R16-R23) so the electrode is limited in BOTH builds. Note that this destroys most of the reason to fit a buffer at all, which is the point: Section 10.2.2 says "The ADS1299 is designed to be an EEG front end such that no additional amplification or buffer stage is needed between the electrodes and ADS1299" - it has 1 Gohm minimum DC input impedance and 300 pA input bias current. My recommendation is to delete U19-U25 and C43-C49 from the design rather than carry a DNP option that is unsafe when populated. If you keep them, three more gaps to close: (a) there is no decoupling listed on the buffers' V- (only C43-C49 on AVDD_P2V5), (b) there is no buffer on the SRB1 reference path, so the buffered channels and the raw reference are mismatched in offset, bandwidth and phase and CMRR at 50 Hz collapses, (c) U19-U25.IN+ has no DC bias path when the electrode is off-skin and will latch to a rail. The part would also need fA-class bias current and <20 nV/rtHz noise (LMP7721, ADA4505, OPA376 class) or it is worse than the ADS1299 it is buffering.

**Confidence:** certain

### [blocker] Reference on the left earlobe and BIAS on the right earlobe puts the design's two lowest-impedance patient connections across the head

**Nets:** J16.1, R24, SRB1, J17.1, R26, BIAS_OUT, BIAS_ELECTRODE

**Problem:** J16.1 (left earlobe) -> R24 -> SRB1 and J17.1 (right earlobe) <- R26 <- BIASOUT. These are the two deliberate, always-connected, lowest-impedance electrical attachments to the wearer, and the netlist places them on opposite sides of the head. Any fault current between them takes an ear-to-ear path. The BIAS leg is protected by R26 >= 270k; the reference leg is protected by R24, which has no value. Standard EEG practice puts the reference and the driven-common/bias at adjacent sites precisely so that the intended pair does not span the midline.

**Fix:** Move both to the same side: BIAS on the left earlobe (J17 relocated) and reference on the left mastoid, roughly 2 cm apart, leaving the right ear free. Be honest about what this buys - with eight scalp electrodes you can never eliminate cross-head paths (right-hemisphere island -> R2x -> INxP -> internal SRB1 switch -> SRB1 -> R24 -> left ear is still a path through the silicon), so this reduces rather than removes the hazard. The real control is the previous finding: every single lead limited to tens of microamps worst case. Do both.

**Confidence:** certain

### [blocker] Nothing in hardware stops the crown being worn while a USB charger is plugged in; the electrode legs are the only barrier

**Nets:** VBUS, J1.GND, J1.SHIELD, GND_MAIN, NT1.1/NT1.2, GND_EEG, BIAS_OUT, R26, BIAS_ELECTRODE, J17.1, R24, J16.1, PGOOD_MAIN

**Problem:** When USB is connected, VBUS/GND_MAIN are referenced to the charger, GND_MAIN ties to GND_EEG at NT1, and GND_EEG is the 0 V node that the BIAS amplifier drives the wearer's body to. So while charging, the wearer is galvanically referenced to the charger's ground through BIASOUT and R26, with R24 on the other ear. A mains adapter's Y-capacitor leakage (a compliant 2.2 nF at 230 V is roughly 160 uA available, and non-compliant adapters are far worse) appears on that ground at mains frequency, and the impedance in its way is R26 = 270k plus the earlobe contact - not an isolation barrier. Section 10's checklist item "[ ] Firmware blocks readings while PGOOD shows USB present" stops the DATA, not the CURRENT. A firmware flag is not a safety measure.

**Fix:** Put the interlock in the electrode path and make it mechanical, because a semiconductor switch is itself a fault path. Cheapest version that actually works for a student build: bring the whole electrode harness (J16, J17 and the island flex) in on one connector, and put the USB receptacle J1 behind the same cover, so the two are physically mutually exclusive. Alternative: charge only in a cradle the crown must be lifted out of to wear. Add to the build documentation: never worn while charging, and charge only from a battery bank or a laptop running on battery, never a mains adapter. Also change the checklist line from "firmware blocks readings" to "hardware prevents wearing while charging" so the requirement does not get quietly downgraded to a software flag again.

**Confidence:** certain

### [error] The input filter topology is inverted: there are no differential caps, and the C34-C41 caps to AVSS/GND are the arrangement TI explicitly advises against

**Nets:** C34-C41, U10.IN1P..IN8P, SRB1, R24, R16-R23, AVSS_N2V5

**Problem:** Section 5 says "Optional RC (DNP): C34-C41 from each INxP to AVSS/GND per TI ref [verify]". SBAS499C Section 10.2.2 says the opposite, verbatim: "In general, the filter is advised to be formed by using a differential capacitor CFilt that shunts the inputs rather than individual RC filters whose capacitors shunt to ground. The differential capacitor configuration significantly improves common-mode rejection because this approach removes dependence on component mismatch." Figure 73 (the referential-montage schematic, which is exactly your topology) draws the CFilt caps from each INxP to the SRB1 node, not to a rail. As drawn you have the reverse of the datasheet: eight single-ended caps to a rail, and nothing at all on the SRB1 leg, so every input path has an RC pole and the reference path has none. That mismatch converts mains common mode straight into differential signal on all eight channels and throws away most of the part's -110 dB CMRR. This is the difference between seeing alpha and seeing 50 Hz.

**Fix:** Add eight differential capacitors from each INxP to the SRB1 net (the node between R24 and U10.SRB1) - give them their own designators, they do not exist in the netlist today. C0G/NPO only; the layout section is explicit: "Analog inputs with differential connections must have a capacitor placed differentially across the inputs. The differential capacitors must be of high quality. The best ceramic chip capacitors are C0G (NPO)." With RFilt = 100 kohm on both legs, 2.2 nF gives a differential pole at 1/(2*pi*200k*2.2n) = 360 Hz, well clear of the EEG band and well below any aliasing concern at fMOD = 1.024 MHz. Remember the reference leg sees all eight in parallel (17.6 nF through R24), which is matched and harmless, but size it knowingly. Then KEEP C34-C41 to AVSS but demote them to what the datasheet actually sanctions: "If the system is likely to be exposed to high-frequency EMI, adding very small-value, common-mode capacitors to the inputs is advisable ... the capacitors should be 10 or 20 times smaller than the differential capacitor to ensure their effect on CMRR is minimized" - so 100-220 pF, C0G, and add a ninth one on the SRB1 leg so that path matches too.

**Confidence:** certain

### [error] The ALT eye-tracking channel (IN8P = left temple, IN8N = right temple) cannot coexist with SRB1 routing - MISC1.SRB1 is global

**Nets:** U10.IN8N, U10.IN8P, MISC1 register, SRB1, R24, R23, E_CH8

**Problem:** MISC1 bit 5 is documented as "This bit connects the SRB1 to all 4, 6, or 8 channels inverting inputs / 0: Switches open / 1: Switches closed". It is one bit for all eight channels; there is no per-channel control. (The per-channel bit is CHnSET bit 3, SRB2, and that switches the POSITIVE input to the SRB2 pin, which does not help here.) So with SRB1 = 1 the internal switch shorts IN8N to SRB1 and therefore to the left earlobe through R24. You would not get IN8P minus IN8N; you would get IN8P against the left ear in parallel with the right temple. Worse, it creates an unintended galvanic path from the right temple through R23 -> IN8N -> internal switch -> SRB1 -> R24 -> left earlobe, i.e. through the silicon and across the head. This is a definite functional break, not a subtlety: SRB1 referential montage and ANY differential channel are mutually exclusive on a single ADS1299.

**Fix:** Pick one in firmware, and lay out both so you can change your mind. Cheap hedge, footprints only: add a REF_BUS net fed from J16.1 through its own RFilt, with a DNP series resistor from REF_BUS to each of IN1N..IN7N (R48-R54, 100 kohm class, same as R16-R23). Default build: those DNP, MISC1.SRB1 = 1, no eye tracking. Eye-tracking build: fit R48-R54, MISC1.SRB1 = 0, R24 to SRB1 becomes DNP, IN8N gets the right temple. Note the cost of the second build: the reference now sources seven channels' worth of bias current through seven separate resistors, and the CFilt differential caps have to move from SRB1 to REF_BUS. Delete the ALT note from section 5 as written - it reads as a free option and it is not one.

**Confidence:** certain

### [error] VCAP3 is missing its parallel 0.1 uF

**Nets:** U10.VCAP3, C18, AVSS_N2V5

**Problem:** Pin Functions, VCAP3 (pin 55): "Analog bypass capacitor pin. Connect a parallel combination of 1-uF and 0.1-uF capacitors to AVSS." Section 5 lists only "U10.VCAP3 -> C18 (1 uF)". VCAP3 sits beside AVDD1/AVSS1 (pins 53/54) which carry the charge-pump transients at fCLK, so the missing high-frequency cap is the one that matters there. VCAP1 (100 uF), VCAP2 (1 uF) and VCAP4 (1 uF) are all correct as listed.

**Fix:** Add one 0.1 uF from U10.VCAP3 to AVSS_N2V5, placed closer to pin 55 than C18 is. Figure 78's bipolar-supply diagram shows the 1 uF + 0.1 uF pair for VCAP3 explicitly.

**Confidence:** certain

### [error] The netlist's "decoupling returns to local ground" convention sends the AFE's analog decoupling to 0 V instead of to AVSS

**Nets:** AVDD_P2V5, AVSS_N2V5, C7, C8, C22-C33, U10.AVDD, U10.AVDD1, U10.AVSS, U10.AVSS1, DVDD_ADS, C6, GND_EEG

**Problem:** The Conventions block states "Decoupling caps sit between the listed rail and the local ground", and section 2 lists C7.1 on AVDD_P2V5 and "C22-C33 (AVDD group)" with no return net named. In bipolar operation AVSS is a supply rail at -2.5 V, not a ground, and the datasheet requires every one of these to return to AVSS: AVDD "Connect a 1-uF capacitor to AVSS", AVDD1 "Connect a 1-uF capacitor to AVSS1", AVDD pin 59 "Charge pump analog supply. Connect a 1-uF capacitor to AVSS, pin 58". If C22-C33 return to GND_EEG instead, the AC return of the analog supply is split from its DC return and the charge-pump current loop at fCLK is left with no local path - which is precisely what Section 11 warns about: "AVDD1 provides the supply to the charge pump block and has transients at fCLK ... AVDD and AVDD1 noise that is nonsynchronous with the ADS1299-x operation must be eliminated." Given this is going on flex next to eight high-impedance electrode traces, that loop will be audible in the data. The netlist also does not capture Section 11's star requirement ("star connect AVDD1 to the AVDD pins and AVSS1 to the AVSS pins"), and has no 10 uF bulk anywhere on AVDD ("Bypass each device supply with 10-uF and 0.1-uF solid ceramic capacitors").

**Fix:** Amend the Conventions block to say explicitly: all U10 AVDD/AVDD1/VREFP/VCAP1-4 decoupling returns to AVSS_N2V5 or AVSS1, never to GND_EEG; only DVDD decoupling returns to GND_EEG. Then assign C22-C33 pin by pin instead of calling them a group: one 1 uF at each of pins 19, 21, 22, 56; a dedicated 1 uF directly between pins 58 and 59; a dedicated 1 uF between pins 53 and 54; plus 10 uF + 0.1 uF bulk on AVDD to AVSS. Add a netlist note that AVSS1/AVDD1 are star-connected at the AVDD/AVSS pins rather than dropped into a shared pour. Also give DVDD_ADS 10 uF + 0.1 uF plus a 1 uF at each of pins 48 and 50 - C6 alone is not enough.

**Confidence:** certain

### [error] IN5P, IN6P, IN7P and IN8P float on the first build; the datasheet requires unused analog inputs tied to AVDD

**Nets:** U10.IN5P, U10.IN6P, U10.IN7P, U10.IN8P, E_CH5, E_CH6, E_CH7, E_CH8, R20, R21, R22, R23, R34-R36, AVDD_P2V5

**Problem:** E_FZ_PINS, E_O1_PINS and E_O2_PINS are marked "(optional island, DNP)", so R34, R35 and R36 are unfitted, while R20, R21 and R22 in the section-5 channel list are fitted. That leaves U10.IN5P, IN6P and IN7P connected only to a floating resistor end. E_CH8 is "spare -> test pad", so IN8P floats too. Section 10.1.1 is unambiguous: "Power down unused analog inputs and connect them directly to AVDD." Four floating PGA inputs will saturate, and the section-4 note that GND_EEG is the flex's bottom plane means those floating traces run right beside the four live electrode traces.

**Fix:** Add a DNP pull-to-AVDD resistor (0R or 10k, call them R55-R58) from each of E_CH5, E_CH6, E_CH7, E_CH8 to AVDD_P2V5, fitted in the first build and removed as each island is populated. Set PD5-PD8 in CH5SET-CH8SET to power those channels down, and clear the corresponding BIAS_SENSP bits so the unpopulated channels are not included in the bias derivation - otherwise a railed input drags the bias amplifier and therefore the wearer's common-mode voltage with it.

**Confidence:** certain

### [error] GPIO1-4 go to bare test pads, but the datasheet requires >=10k to DGND and says they power up as inputs that must not float

**Nets:** U10.GPIO1..GPIO4, TP1-TP4, GND_EEG

**Problem:** Section 5 has "U10.GPIO1..4 -> TP1..TP4". Pin Functions for all four GPIOs: "Connect to DGND with a >=10-kohm resistor if unused." Section 9.3.2.3: "If configured as inputs, these pins must be driven (do not float). The GPIO pins are set as inputs after power-on." Section 10.1.1: "Do not float unused digital inputs because excessive power-supply leakage current might result." So from power-on until firmware writes GPIOC, four floating CMOS inputs sit on four test pads on a flex assembly inside a headpiece with WS2812 data and I2S running nearby.

**Fix:** Add 10k pull-downs from each of TP1-TP4 to GND_EEG (R59-R62). Keep the test pads. If you never use the GPIOs, configure them as outputs driven low in the init sequence anyway.

**Confidence:** certain

### [error] CLKSEL is hard-tied to DVDD_ADS; the datasheet requires >=10k, and the resistor is also your escape hatch

**Nets:** U10.CLKSEL, DVDD_ADS, U10.CLK, GND_EEG

**Problem:** Section 2 lists U10.CLKSEL directly on the DVDD_ADS net. Pin Functions footnote (1) on CLKSEL, repeated in Section 10.1.1: "Set the two-state mode setting pins high to DVDD or low to DGND through >=10-kohm resistors." A hard tie is a deviation, and it also permanently forecloses external-clock operation - which you may need, see the LM27762 aliasing finding, and which you would need if you ever add a second ADS1299 for 16 channels (daisy-chain requires one device to export its clock and the others to take CLKSEL low).

**Fix:** Insert a 10k from U10.CLKSEL to DVDD_ADS, and lay out a DNP 10k from CLKSEL to GND_EEG plus a DNP 0R from U10.CLK to an MCU PWM-capable GPIO. That is three footprints and it converts an irreversible decision into a populate option.

**Confidence:** certain

### [error] RESV1 must be connected directly to DGND, and pin 64 / pins 27,29 must be left open

**Nets:** U10.RESV1, GND_EEG, U10 pin 64, U10 pins 27/29

**Problem:** Section 5 defers with "U10.RESV1 -> per datasheet [verify]". The answer is definite: Pin Functions, RESV1 (pin 31), type Digital input: "Reserved for future use, connect directly to DGND" - and Figure 78 draws RESV1 to DGND in the bipolar configuration. Note it is DGND (0 V, i.e. GND_EEG), not AVSS. Separately, the netlist never mentions pin 64 ("Reserved, Analog output, leave as open circuit") or pins 27 and 29 ("NC, leave as open circuit"). Worth an explicit no-connect in the symbol so a KiCad autofill or a pour does not grab them.

**Fix:** Add U10.RESV1 to the GND_EEG net, direct, no resistor. Add an explicit line to section 5: U10 pin 64 (RESERVED) and pins 27, 29 (NC) - no connection; mark them as unconnected flags in the schematic so ERC passes for the right reason.

**Confidence:** certain

### [error] Power sequencing violates the AVDD-DVDD recommended range: DVDD_ADS comes up before the bipolar rails

**Nets:** VBAT_EEG, U4.EN, U5.EN, U5.OUT/DVDD_ADS, U6.EN, U6.PGOOD, U6.VOUT+/VOUT- (should be OUT+/OUT-), AVDD_P2V5, AVSS_N2V5, R27, R28, U10.RESET, U10.PWDN, U10.VCAP1, C16

**Problem:** Section 2 enables all three regulators from the same node: "VBAT_EEG: U4.IN, U4.EN, U5.IN, U5.EN, U6.VIN, U6.EN". U5 is an LDO producing DVDD_ADS; U6 is an LM27762, a charge pump plus two LDOs, and is by far the slowest to reach regulation. So there is a window where DVDD_ADS is at its final value and AVDD is still near 0. Recommended Operating Conditions: "Analog to Digital supply, AVDD - DVDD, MIN -2.1 V". With DVDD at 3.3 V and AVDD at 0 you are at -3.3 V, outside the recommended range on every power-up. Section 11.1 also says "Before device power up, all digital and analog inputs must be low", which the R27/R28 pull-ups on RESET and PWDN contradict. Separately, the U6 pin names in the netlist do not match the part: the LM27762 has OUT+ / OUT- (not VOUT+/VOUT-), TWO enables EN+ and EN-, a PGOOD output, and a CP reservoir-cap pin - the netlist has a single "U6.EN [verify]" and no PGOOD or CP at all.

**Fix:** One change fixes the sequencing with zero extra parts: tie U6.EN+ and U6.EN- to VBAT_EEG as now, and drive U5.EN from U6.PGOOD (with its pull-up to VBAT_EEG) instead of from VBAT_EEG. DVDD_ADS then cannot exist before the bipolar rails do. Also change R27/R28 on RESET and PWDN from pull-ups to 100k pull-DOWNS: the part then wakes held in reset and powered down, which matches "all digital inputs low" and lets the MCU release it deliberately once rails are settled (this is also nearly free in power). Then follow Section 11.1's sequence: wait tPOR, wait for VCAP1 > 1.1 V - with 100 uF on VCAP1 that is the longer of the two, so measure it - then pulse RESET, then write registers.

**Confidence:** certain

### [error] R25, C42, C20, C21 have no values; the canonical BIAS network is 1 Mohm || 1.5 nF, and VREFP needs at least 10 uF

**Nets:** BIAS_OUT, BIAS_INV, R25, C42, R26, VREFP, VREFN, C20, C21

**Problem:** The BIAS feedback topology is right but unvalued, and the VREFP decoupling is unvalued. Figure 38 shows the bias amplifier with 1 Mohm and 1.5 nF across BIASINV/BIASOUT. Pin Functions for VREFP: "Connect a minimum 10-uF capacitor to VREFN", and Figure 25 shows 10 uF plus 0.1 uF - these are not ordinary decoupling, they are the reference's band-limiting elements: "The external band-limiting capacitors determine the amount of reference noise contribution. For high-end EEG systems, the capacitor values should be chosen such that the bandwidth is limited to less than 10 Hz so that the reference noise does not dominate system noise." With the internal R3 = 36.85 kohm and 10 uF that pole lands at 0.43 Hz, which is the intent. A 1 uF here would be a real noise regression, not a substitution. One datasheet inconsistency to be aware of when you compute the bias loop gain: the text gives Vout/Vin = Rf*N/330k while Figures 38 and 73 both draw 220 kohm at each PGA output tap. Use both numbers as a range rather than trusting either.

**Fix:** R25 = 1 Mohm, C42 = 1.5 nF C0G, in parallel between BIAS_OUT and BIAS_INV. C20 = 10 uF minimum (22 uF is better, and is your one free noise improvement), C21 = 0.1 uF, both to VREFN. Sanity-check the loop you get: with Rf = 1 Mohm and four channels enabled in BIAS_SENSP, common-mode loop gain is 1M*4/220k = 18 (or 12 on the 330k figure), and the Rf*C42 pole sits at 106 Hz, so the loop still has authority at 50/60 Hz. Note also that R26 = 270k plus the earlobe contact impedance is in series with the loop's path to the body, so a dry 1-Mohm ear clip will visibly weaken mains rejection - use a gelled or Ag/AgCl ear clip, and consider whether you can drop R26 to 270k exactly rather than higher.

**Confidence:** certain

### [error] C16 on VCAP1 must not be X5R/X7R: the bone-conduction speaker makes this a vibration application, and VCAP1 noise lands on all eight channels

**Nets:** U10.VCAP1, C16, AVSS_N2V5, C20, C21, C34-C41, U14/J6, U15/J8

**Problem:** C16 is 100 uF, which is the correct value, but the netlist does not constrain the dielectric - and a 100 uF 0805/1206 part is almost certainly X5R or X7R by default. Section 11 addresses this directly: "In most cases, the VCAP1 capacitor is also a multilayer ceramic; however, in systems where the board is subjected to high- or low-frequency vibration, install a nonferroelectric capacitor, such as a tantalum or class 1 capacitor (C0G or NPO). EIA class 2 and class 3 dielectrics such as X7R, X5R, X8R and so forth are ferroelectric. The piezoelectric property of these capacitors can appear as electrical noise coming from the capacitor. When using internal reference, noise on the VCAP1 node results in performance degradation." Your design bolts a bone-conduction transducer (U14 -> J6) and an LRA (U15 -> J8) to the same mechanical assembly as the AFE. That is a vibration application by construction. VCAP1 band-limits the bandgap that feeds the reference, so microphonic charge injection there appears on every channel simultaneously and correlated with the audio - which will read exactly like "the EEG responds to the sound". For an graphics/cards/research piece that is the worst possible artifact: a convincing false positive.

**Fix:** C16 = 100 uF tantalum (a 100 uF C0G does not exist in any sane size). Same reasoning extends to the rest of the AFE: specify C0G for C20/C21 if you can get the value, and C0G for every capacitor in the electrode path (the differential CFilt caps and C34-C41) - the layout section already demands C0G for the differential caps. Then verify empirically: record 60 s of all eight channels with the electrodes shorted together, with the bone conduction driving a 100 Hz tone at full level, and look for the tone and its envelope in the data. If it is there, you have a microphonic capacitor, not neuroscience.

**Confidence:** certain

### [risk] Dry-electrode DC offsets will saturate the channels at high gain; nothing in the design provides for this

**Nets:** U10.IN1P..IN8P, SRB1, CHnSET GAIN bits, R16-R23, R24

**Problem:** Full-scale differential range is +/-VREF/gain = +/-4.5/gain regardless of the bipolar rails. At gain 24 that is +/-187 mV. The common-mode constraint (Equation 4) gives the same answer: with CM = 0 V, AVDD = 2.5 and AVSS = -2.5, you need gain * Vmax_diff < 4.6 V. Dry scalp electrodes referenced to a single earlobe routinely sit at 100-300 mV of half-cell offset, drifting over minutes as the contact settles. The design is DC-coupled by choice (which is right - Section 10.2.2 explains that 24-bit resolution is what lets you do this), but there is no offset removal anywhere and the ADS1299 has no input offset DAC.

**Fix:** Plan for gain 6 or 8, not 24: gain 8 gives +/-562 mV of headroom, gain 6 gives +/-750 mV. Look up the noise you are trading away in Tables 1-4 before you decide - at 250 SPS the input-referred noise degrades gracefully as gain drops, and you have far more electrode noise than ADC noise anyway (a 200 kohm dry contact alone is ~400 nVrms in a 50 Hz band). Then make gain runtime-selectable in firmware and log the raw per-channel DC level, so you can detect a channel that is heading for the rail before the data is ruined. Also use the internal lead-off current sources to measure contact impedance per site at don time - it is free, it needs no hardware, and it is the single most useful diagnostic for dry electrodes.

**Confidence:** certain

### [risk] The internal reference is NOT the default; firmware must enable it or every conversion is garbage

**Nets:** VREFP, VREFN, C20, C21, CONFIG3 register

**Problem:** The netlist correctly notes it never says whether the reference is internal or external. The answer: there is nothing to configure in hardware - it is CONFIG3 bit 7, PD_REFBUF (0 = power-down internal reference buffer, 1 = enable internal reference buffer) - and Section 9.3.3 says "By default, the device wakes up in external reference mode" (CONFIG3 reset value is 60h, so bit 7 = 0). Your design has no external reference source, so if firmware does not write PD_REFBUF = 1 then VREFP is undriven and the ADC reads nonsense. Nothing is missing in hardware except the C20 value already covered above. Note the internal reference also needs settling time after enabling.

**Fix:** Document it in section 5 rather than leaving it implicit: "Internal 4.5 V reference. Firmware MUST set CONFIG3 = 0xE0 or greater (PD_REFBUF = 1) and wait for the reference to settle before the first conversion; the device wakes up in external-reference mode." Optionally add a footprints-only hedge for later: a DNP series 0R from a DNP precision reference into VREFP, so if you ever chase reference noise you can drive it externally with PD_REFBUF = 0 (Figure 26 shows TI's external-drive circuit).

**Confidence:** certain

### [risk] The reference electrode is an unmitigated single point of failure, and BIASIN is left open, forfeiting the documented fallback

**Nets:** J16.1, R24, SRB1, MISC1, U10.BIASIN, U10.BIASREF, BIAS_OUT, LOFF_SENSN, CONFIG3.BIAS_STAT

**Problem:** With MISC1.SRB1 = 1 every channel measures against J16.1. If the left ear clip loosens - which it will, repeatedly, on a headpiece worn by different people at a demo - all eight channels fail simultaneously and identically, which is also the hardest failure to distinguish from real global signal. Section 5 leaves BIASIN unconnected, and the datasheet says that is legal ("BIASIN can also float or can be tied directly to AVSS if unused") but also says what you are giving up: "The BIASIN pin is primarily used for routing the bias signal to any electrodes in case the bias electrode falls off." Figure 33 shows BIASOUT wired externally to BIASIN so the MUX can reroute the bias drive to any electrode (CHnSET MUX = 110 for P-side, 111 for N-side). That is a documented recovery mechanism for exactly the failure mode a wearable has.

**Fix:** Connect BIAS_OUT to U10.BIASIN through its own resistor (call it R63, same 100 kohm class as the other patient legs - it becomes a patient connection the moment the MUX routes it out to an electrode), so you can fail over to a scalp island if the right ear clip comes off. Leave BIASREF (pin 60) open, which is correct for BIASREF_INT = 1: "Tie BIASREF directly to AVSS or leave floating if unused." On the reference side, use what the datasheet allows: "when configured in a referential montage, only use one lead-off current source with the reference electrode" - so enable exactly one N-side lead-off source (never more, or you sum currents into the reference) and use it to watch the reference continuously. Also expose a second reference option in copper: a DNP link so SRB1 can come from a mastoid island instead of J16. One more firmware note that is in the datasheet and easy to miss: BIAS lead-off detection at power-up only works while the bias amplifier is off - "During normal operation, the ADS1299-x BIAS lead-off at power-up function cannot be used because the BIAS amplifier is on."

**Confidence:** certain

### [risk] The guard traces are grounded to GND_EEG, which carries the nRF radio, e-ink and QSPI return currents

**Nets:** GND_EEG, AVSS_N2V5, BIAS_OUT, SRB1, E_CH1..E_CH8, U11.GND, U12.GND, J5.GND, NT1

**Problem:** Section 6: "Guard: every electrode trace has GND_EEG guard traces both sides + plane beneath." The instinct is right but the node is wrong. GND_EEG is not a quiet analog node - section 4 puts U11.GND (nRF52840, including its 2.4 GHz PA return), U12.GND (QSPI flash), J5.GND (e-ink, which draws hard current bursts during refresh) and NT1 on it. A grounded plane directly beneath eight high-impedance electrode traces on thin flex is a capacitive injection path from those return currents into the inputs. Two secondary points: the guard also loads the input (at 50 Hz a few tens of pF against a 200 kohm-1 Mohm dry electrode is negligible attenuation, so the loading itself is not the problem), and the netlist never says the SRB1 trace is guarded and routed the same way as the eight input traces - if it is not, you have reintroduced the matching asymmetry that the differential CFilt caps exist to remove.

**Fix:** Drive the guard from BIAS_OUT rather than grounding it: BIASOUT is low-impedance, sits at the body's own potential, and is already in the design, so a driven guard costs nothing but routing. If you keep a grounded guard, then at minimum: route SRB1 identically to the eight input traces (same width, same guard on both sides, similar length), and keep the nRF, e-ink and QSPI return currents physically out from under the electrode region - Section 11 asks for exactly this ("place the digital circuits ... so that the return currents on those devices do not cross the analog return path of the device"). Remember that in bipolar mode the AFE's analog return is AVSS_N2V5, not GND_EEG, so give AVSS a proper local pour at U10 with the 1 uF caps hard against pins 53/54 and 58/59.

**Confidence:** certain

### [risk] Seven pogo pins hard-paralleled per island will polarize each other through the skin

**Nets:** E_AF7_PINS (P1-P7), E_AF8_PINS (P8-P14), E_TP9_PINS (P15-P21), E_TP10_PINS (P22-P28), E_FZ_PINS (P29-P35), E_O1_PINS (P36-P42), E_O2_PINS (P43-P49), R30-R36

**Problem:** Each island shorts seven independent metal-skin junctions together with 0 ohms between them (P1-P7 all on E_AF7_PINS, etc.). Each junction has its own half-cell potential, and plating/lot/oxide variation across seven pins gives tens of millivolts of spread. Shorted together, the most negative pin sinks current from the others through the local skin, which polarizes the pins, drifts, and produces a slowly settling offset for minutes after donning - on top of the inter-site offsets already covered in the gain/headroom finding. Paralleling does lower contact impedance roughly 7x when all seven pins actually reach skin, which is the point of the design, but through hair some will not, and those contribute nothing but stray capacitance. Also: 7 pins x 7 islands = 49 spring contacts, and the summed spring force is a real comfort and contact-stability question for something worn for a long demo.

**Fix:** Specify all pogo pins as the same plating, same part number, same lot - gold is the usual choice for dry EEG and it drifts more than Ag/AgCl, so expect a settling period and design the session protocol around it. Consider a small per-pin resistor (10-47 kohm) into the island node so inter-pin mismatch currents are limited while the parallel combination still lowers the effective source impedance; this costs 49 resistors, so prototype one island both ways and measure the settling time before committing. Add the settling behaviour to the firmware: record contact impedance per island at don time and gate the session on it.

**Confidence:** likely

### [risk] The LM27762's 2 MHz charge pump sits close to 2 x fMOD = 2.048 MHz, where supply tones alias into the EEG band

**Nets:** AVDD_P2V5, AVSS_N2V5, U6, U10.CLKSEL, U10.CLK, DVDD_ADS

**Problem:** The ADS1299 internal oscillator is 2.048 MHz nominal, so fMOD = fCLK/2 = 1.024 MHz, and the decimation filter's response repeats at multiples of fMOD - Section 10.2.2 warns "Take care to prevent aliasing around the first repetition of the digital decimation filter response at fMOD." The LM27762's inverting charge pump runs at 2 MHz typical (TI LM27762 datasheet), which is 48 kHz away from 2 x fMOD. At nominal that folds to 48 kHz and is filtered out harmlessly. The concern is tolerance: the charge pump frequency has a spread and drifts with load and temperature, and the ADS1299's internal oscillator has its own tolerance. If the two happen to converge within a few hundred hertz of an exact 2:1 relationship, the switching tone folds directly into the EEG band as a slow beat - and because it arrives on AVDD/AVDD1 it appears on all eight channels at once, exactly like the microphonic failure. Section 11 is explicit that "AVDD and AVDD1 noise that is nonsynchronous with the ADS1299-x operation must be eliminated." Low probability, but the symptom is indistinguishable from signal and hard to diagnose after the fact.

**Fix:** Two cheap precautions. (a) Post-filter the rails: a ferrite bead or small series R plus 10 uF on AVDD_P2V5 and AVSS_N2V5 between U6 and U10, which attenuates a 2 MHz tone heavily and costs four parts. (b) Take the CLKSEL escape hatch from the earlier finding - with the required >=10k resistor plus a DNP pull-down and a DNP 0R from U10.CLK to an MCU PWM pin, you can move fCLK off the collision if you ever see a beat. Verify the LM27762 switching frequency tolerance from its datasheet electrical table; I have the 2 MHz typical figure but not the min/max, so treat the spread as UNVERIFIED.

**Confidence:** needs-datasheet

### [note] The ESD diodes D3-D10 do not say what they clamp to, and their leakage spec matters more than their clamping voltage

**Nets:** D3-D10, E_CH1..E_CH8, R16-R23, AVDD_P2V5, AVSS_N2V5, GND_EEG, J16.1, J17.1

**Problem:** Section 5: "Optional ESD (DNP): D3-D10 on each electrode line before series R". Placement before the series resistor is correct, but the netlist does not name the clamp rails, and for a crown that is donned and doffed by different people this is not really optional - the ADS1299's own ESD rating is only +/-1000 V HBM and a person taking a headpiece off a carpet is a multi-kilovolt event straight onto the electrodes. The subtlety is leakage: the ADS1299's input bias current is 300 pA, so a clamp with nanoamp leakage swamps it and adds a temperature-dependent DC offset per channel - which is indistinguishable from electrode drift.

**Fix:** Fit them, do not DNP them. Clamp to AVDD_P2V5 and AVSS_N2V5, not to GND_EEG - referencing them to the digital ground creates a DC fault path from the electrode to a node that is tied to USB ground through NT1. Specify leakage explicitly in the BOM: below about 100 pA at the operating voltage over temperature, which rules out generic TVS arrays; low-leakage dual diodes or a dedicated low-capacitance ESD part. Include the same protection on the SRB1 reference leg and on the BIAS leg (J16 and J17 are as exposed as the scalp islands), which the netlist currently omits.

**Confidence:** certain

### [note] Hand-assembly with an iron only: U10 is fine, U6 is the AFE's blocker, and there is a design-change path

**Nets:** U6 (AVDD_P2V5, AVSS_N2V5), U10, C16, C17-C19, C20/C21

**Problem:** You said iron only, no hot air or hotplate, and that U6 and at least three other parts are not buildable as drawn. For this lens specifically: U10 (ADS1299IPAG) is TQFP-64, 10 x 10 mm, 0.5 mm pitch, with no exposed thermal pad - that is drag-solderable with flux and a fine tip, and it is the single most expensive part on the board, so it is worth practising on a scrap TQFP first. The AFE's actual hand-assembly blocker is U6: the LM27762 is only available in WSON-10 (2.5 x 2.5 mm) and DSBGA, both of which need bottom-side heat. And U6 is the sole source of AVDD_P2V5 and AVSS_N2V5, so if U6 cannot be built, the entire analog front end cannot be built - this is on the critical path for everything in sections 5 and 6.

**Fix:** Three options, in the order I would take them for a two-month timeline. (1) Partial assembly: JLCPCB/PCBWay will place just the parts you cannot, for a modest NRE - send them U6 and the other three, hand-build the rest. This is the lowest-risk use of your time and it changes no design. (2) Swap the negative rail for an iron-friendly chain: a SOIC-8 charge-pump inverter (LM2662/ICL7660 class) followed by a SOT-23 negative LDO for -2.5 V, plus a SOT-23 positive LDO for +2.5 V. SOIC-8 is trivially iron-solderable. Cost: more parts, more area on flex, and you must then check the inverter's switching frequency against fMOD as in the aliasing finding. (3) Do NOT solve it by switching to 5 V unipolar operation. It is tempting - the ADS1299 supports it fully and you would only need one boost converter - but it moves the wearer's body from 0 V to +2.5 V relative to chassis and USB ground, because the internal BIASREF becomes (AVDD+AVSS)/2 = 2.5 V. Given the ear-clip-guard and charge-while-worn findings above, that is a safety regression, not a simplification. One more assembly-side item in this lens: C16 is a 100 uF tantalum, which is a large part - place it where the iron can reach it, and keep the 0402s out of the electrode region in favour of 0603 so you can actually place and inspect them.

**Confidence:** certain

### What is right
Several things that people churn on are already correct, and I want to say so explicitly so you do not "fix" them:

1. VREFN -> AVSS_N2V5 IS CORRECT, and it is mandatory, not optional. Recommended Operating Conditions give "VREFN negative input = AVSS" and "VREFP positive input = AVSS + 4.5 V"; Section 9.3.3 says verbatim "The 4.5-V reference voltage is generated with respect to AVSS. When using the internal voltage reference, connect VREFN to AVSS"; and Figure 78 (Bipolar Supply Operation, +/-2.5 V and 3.3 V) draws VREFN to the -2.5 V rail. Tying VREFN to 0 V would be a hard failure, not a style choice: the internal buffer would have to put VREFP at +4.5 V, which violates the absolute maximum "VREFP to AVSS <= AVDD + 0.3 V" (i.e. <= +2.8 V here) and simply cannot be produced from a +2.5 V AVDD. With VREFN = AVSS = -2.5 V, VREFP sits at +2.0 V, exactly 0.5 V below AVDD, which is the same headroom the part has in 5 V unipolar operation. The asymmetry about 0 V does not matter because the PGA output common mode is set internally to (AVDD+AVSS)/2 = 0 V and full scale is the differential quantity +/-VREF/gain = +/-4.5/gain.

2. DGND at 0 V on GND_EEG IS CORRECT. Figure 78 keeps DGND and AVSS as separate nodes. But delete the parenthetical "(joined to AVSS side per datasheet - bipolar mode: DGND is 0 V)" from the GND_EEG entry: in bipolar mode AVSS is a supply rail, not a ground, there is no analog ground to join, and the layout-section advice about "connecting the analog and digital grounds together at the ADC" does not apply. As written that comment will get someone to pour AVSS under the digital pins.

3. VCAP1 = 100 uF is CORRECT, not a typo. Pin Functions: VCAP1 100 uF to AVSS, VCAP2 1 uF to AVSS, VCAP3 1 uF || 0.1 uF to AVSS, VCAP4 1 uF to AVSS. All four return to AVSS, so C16.2/C17.2/C18.2/C19.2 -> AVSS_N2V5 is right. (See the separate finding about VCAP3's missing 0.1 uF and about C16's dielectric.)

4. C20/C21 returning to VREFN is CORRECT. Pin Functions: "VREFP ... Connect a minimum 10-uF capacitor to VREFN", and Figure 25 shows 10 uF on VREFP to VREFN plus 0.1 uF.

5. The bipolar-supply choice itself is the right call and it is a SAFETY feature, not just performance. With bipolar rails the internal BIASREF is (AVDD+AVSS)/2 = 0 V, so the wearer's body is driven to system ground. In 5 V unipolar the same circuit would hold the wearer at +2.5 V DC relative to chassis/USB ground, and any accidental low-impedance skin-to-ground contact would then be a real current path. Keep bipolar.

6. SRB1 as the common reference with IN1N..IN8N left unconnected IS a valid and documented ADS1299 configuration. Section 10.2.2 and Figure 73 (referential montage) show exactly this: reference electrode -> RFilt -> SRB1, each scalp electrode -> RFilt -> INxP, and the INxN pins with no external connection. MISC1 bit 5 (SRB1) = 1 closes the internal switches from SRB1 to all 8 inverting inputs. Nothing needs to be routed to INxN.

7. SRB2 left unconnected or on a test pad is explicitly allowed: "Tie SRB1 and SRB2 directly to AVSS or leave them floating if unused."

8. DAISY_IN -> GND_EEG is correct: "If not daisy-chaining devices, tie DAISYIN directly to DGND."

9. The BIAS feedback topology is correct. Figure 38 and Figure 73 show exactly R || C between BIASOUT and BIASINV, which is what R25/C42 in parallel across BIAS_OUT/BIAS_INV gives you. Taking the feedback before R26 (so the current-limit resistor sits outside the loop) also matches TI.

10. A series resistor from BIASOUT to the bias electrode is the correct safety measure and 270 k is the right order of magnitude. TI frames RFilt the same way: "The value of RFilt has a minimum set by technical standards for medical electronics."

11. Putting the optional ESD diodes D3-D10 on the electrode line BEFORE the series resistor is the correct placement.

12. CLKSEL high = internal 2.048 MHz oscillator is the correct polarity (Table 6).

13. Assembly, since you have an iron only: U10 is TQFP-64, 10 x 10 mm, 0.5 mm pitch, with no exposed thermal pad. That is drag-solderable with a fine tip and flux. The ADS1299 is not your hand-assembly problem; U6 is.

---

## Lens 3 — MCU, buses, level shifting, peripherals (netlist sections 7, 8, 9, plus the parts of 1/3/4 that those sections depend on)

### [blocker] Charging the crown galvanically connects the wearer's earlobes to the USB charger's secondary, and this lens' own nets are the route

**Nets:** USB_DP, USB_DN, U11.D+, U11.D-, J1.GND, J1.SHIELD, GND_MAIN, NT1.1/NT1.2, GND_EEG, J16.1/J16.2, J17.1/J17.2, R24, R26

**Problem:** This arrives through section 7, so I have to raise it. USB_DP/USB_DN run to U11.D+/U11.D-, and U11 sits in the EEG domain referenced to GND_EEG. But J1.GND and J1.SHIELD go to GND_MAIN. GND_MAIN is joined to GND_EEG at NT1, which is a copper net tie — a genuine zero-ohm DC connection, not an isolator. Section 4 then puts J16.2 and J17.2 (the ear-clip 'guards') directly on GND_EEG. Chain it: charger secondary -> J1.GND/SHIELD -> GND_MAIN -> NT1 -> GND_EEG -> J16.2/J17.2 -> the wearer's left and right earlobes, with nothing in the path. A typical offline USB supply couples 0.25-1 mA of 50/60 Hz Y-capacitor leakage onto its secondary; an uncertified or failed one can do far worse. R26 (>=270k) limits the BIAS drive path and R24 feeds a high-impedance SRB1 pin, so the signal paths are current-limited — but the guard connection is not limited at all. Separately, the checklist item 'Firmware blocks readings while PGOOD shows USB present' is a data-quality measure being counted as a protection measure. It removes the artefact and does nothing for the current path.

**Fix:** Make it physically impossible to wear and charge simultaneously, rather than relying on firmware. Concretely: (a) remove J16.2 and J17.2 from GND_EEG unless you can demonstrate the guard conductor cannot contact skin — if it is a shield, terminate it at the PCB end only; (b) add a series current-limit resistor in EVERY skin path including the guards and the island commons, not just BIAS; (c) put the electrode/ear-clip harness on a connector that must be unplugged to reach the USB port, or add a third SW1 pole that opens the J16/J17 harness whenever VBUS is present; (d) the standard answer for anything with electrodes on a person is to charge through galvanic isolation — inductive/Qi charging, or a USB isolator. For a university module this is the item an ethics or safety review will stop on, so decide it before layout, not after.

**Confidence:** certain

### [blocker] Iron-only assembly: U14, U16 and U17 do not exist in any hand-solderable package

**Nets:** U14 (MAX98357A), U16 (LIS3DH), U17 (MAX30101), U12, U13, U15, U11

**Problem:** You said an iron alone makes U6 and at least three other parts unbuildable, and that this is a design change rather than a technique problem. You are right, and in my sections the three are U14, U16 and U17. Verified: MAX98357A (U14) ships only as a 9-bump WLP (1.345 x 1.435 mm) or a 16-pin TQFN 3x3 with an exposed thermal pad — there is no leaded option, and the TQFN's centre pad cannot be reached with an iron. LIS3DH (U16) ships only as LGA-16 3x3x1.0, leadless. MAX30101 (U17) is an OLGA with an optical window, leadless and reflow-profile sensitive. Against that, two parts in my sections are fine: DRV2605L is orderable as DRV2605LDGSR in VSSOP-10 (leaded, no thermal pad) — specify that ordering code explicitly, not the DSBGA-9; and U12 is fine if you choose SOIC-8 (e.g. W25Q128JVSIQ) rather than WSON/USON.

**Fix:** Decide the assembly strategy before the pin map, because it changes the pin count, the addresses and the ground topology. For U14 and U16, land castellated breakout modules on 2.54 mm header footprints. Two knock-on consequences you must absorb: (1) most LIS3DH breakouts strap SA0 high, so the address becomes 0x19, not the 0x18 in section 7 — check the specific board and correct the netlist; (2) a breakout brings out a single GND pin, so you lose the ability to place that part's ground deliberately in one domain — for U14 that means its ground lands wherever you route it, which interacts with the AMP_SD threshold finding below. U13 should be specified in SC-70-6 or SOT-23-5, never DSBGA. U11 must be a castellated module, not an LGA-only one. Use 0805 passives throughout for hand assembly; there are roughly 90 of them across C1-C88 and R1-R40. Two months is enough time to respin around this, but not enough to fight a QFN thermal pad with an iron.

**Confidence:** certain

### [blocker] J5 has 8 nets, which only works if it is an EPD breakout module — a bare panel FPC is missing its entire booster network

**Nets:** J5.VCI, J5.GND, J5.SCL/SCK, J5.SDA/SDI, J5.CS, J5.D/C, J5.RES, J5.BUSY, C52, EPD_SCK, EPD_MOSI, EPD_CS, EPD_DC, EPD_RST, EPD_BUSY

**Problem:** J5 carries VCI, GND, SCL/SCK, SDA/SDI, CS, D/C, RES, BUSY. That is exactly the 8-signal interface a Waveshare-style EPD breakout exposes, and nothing more. Every bare EPD panel driven by an on-glass SSD16xx/UC81xx COG driver additionally requires: a boost inductor, reservoir capacitors on VGH, VGL, VSH, VSL, VCOM and VDDD, a VPP (OTP) connection, a separate VDDIO, and a BS/BS1 bus-select pin that must be strapped to select 4-wire SPI. None of these appear anywhere in the netlist. So the design is either complete or missing an entire subcircuit, and the netlist does not say which. The '[verify pin name]' on J5.VCI and the hedged 'SCL/SCK' and 'SDA/SDI' labels suggest this has not been settled. The slash naming is also a real hazard: on SSD16xx panels those pins are legacy-named SCL and SDA but are SPI, and someone will eventually wire EPD_MOSI to the I2C bus.

**Fix:** State the part. If it is a breakout module, say so in the netlist and note that VCI is then the module's VCC. If it is a bare panel FPC, add the full booster network from the driver IC's datasheet (inductor, all reservoir caps, VPP, VDDIO), strap BS1 to GND for 4-wire SPI, and budget a 24-pin 0.5 mm FPC connector. Either way rename the nets EPD_SCK and EPD_MOSI so nobody mistakes them for I2C, and state the SPI mode (mode 0). Also hold RES low through the VCI ramp and tri-state all EPD_* lines in deep sleep so you do not leak into an unpowered driver.

**Confidence:** certain

### [error] WS2812-class LEDs on VSYS_MAIN are below their minimum supply for most of the battery's discharge

**Nets:** VSYS_MAIN, D14-D29.VDD, LED_DATA_5V, U13.VCC, SW1.B_ON, C63-C78, C79

**Problem:** Confirmed from the WS2812B datasheet: VDD range is +3.5 to +5.3 V, with electrical characteristics only guaranteed over 4.5-5.5 V. VSYS_MAIN is unregulated single-cell Li-ion at 3.0-4.2 V and is taken straight from SW1.B_ON with no boost. So D14-D29 are out of spec below 3.5 V, which is a large fraction of the usable capacity, and are never inside the characterised range at all. The symptom is not a clean failure: the blue and green dice (Vf around 3.0-3.2 V) dim and colour-shift first while red survives, then the internal logic stops latching reliably and the chain shows garbage. It is made worse by load: 16 LEDs at full white is roughly 16 x 60 mA = 960 mA, and that current's IR drop in a headpiece flex plus the cell's own impedance pulls VSYS_MAIN further down exactly when you need it up. The net name LED_DATA_5V is also simply wrong — there is no 5 V anywhere in this design.

**Fix:** Pick one and commit. (a) Add a boost converter to 5 V for the LED rail (and then U13 becomes a conventional 3V3->5V translator and the net name becomes true) — cleanest, costs a switcher in the MAIN domain, which is where a switcher belongs. (b) Select an addressable LED whose datasheet explicitly guarantees operation down to 3.0 V and confirm it from the datasheet, not from a vendor listing — most of the WS2812/SK6812/SK6805 family specify 3.5 V minimum, so verify rather than assume. (c) Accept the limitation and gate the LEDs off below about 3.6 V using U9's state of charge, and tell the wearer the crown dims as it drains. Rename LED_DATA_5V to LED_DATA_VLED whichever you choose.

**Confidence:** certain

### [error] U13's input threshold is referenced to VSYS_MAIN, leaving under 0.3 V of margin at a full battery

**Nets:** U13.VCC, U13.A, U13.Y, LED_DATA_3V3, LED_DATA_5V, VSYS_MAIN, 3V3_MCU, U4.OUT

**Problem:** The netlist gives U13 a single supply pin, U13.VCC, tied to VSYS_MAIN, with A as input and Y as output. A single-supply CMOS buffer's input threshold is ratiometric to its own VCC: VIH = 0.7 x VCC. At a freshly charged cell, VCC = 4.2 V, so VIH = 2.94 V. The driver is a 3V3_MCU GPIO, and U4's output at the low end of a 2% tolerance is 3.23 V, with the GPIO's own VOH drop on top. Worst-case margin is under 0.3 V before you account for temperature or the IR drop along a flex run. That is not a design margin, it is a coincidence. If instead U13 is an HCT/AHCT part with a TTL-level 2.0 V VIH, it will not run at all below 4.5 V, so that family is unusable here too. As drawn, U13 is underspecified in a way that hides a real failure at full charge.

**Fix:** Use a dual-supply translator and add the second supply net: SN74LVC1T45 or TXB0101 with VCCA = 3V3_MCU and VCCB = VSYS_MAIN (TXB0101 is fine here because LED data is point-to-point, not a pulled-up bus). That makes the input threshold referenced to 3.3 V and the output referenced to the LED rail, which is what you actually want. The netlist must then carry U13.VCCA and U13.VCCB as separate nets rather than one U13.VCC. A discrete N-FET plus pull-up to VSYS_MAIN is the cheap alternative and is also iron-friendly. Also state U13's full pinout including any OE — an unlisted floating OE leaves the output indeterminate.

**Confidence:** certain

### [error] U17 draws its LED current from VSYS_MAIN but grounds to GND_EEG, forcing pulsed PPG current through NT1

**Nets:** U17.VLED, U17.GND, U17.VDD, VSYS_MAIN, GND_EEG, NT1, U18.OUT, 1V8_PPG

**Problem:** Section 3 puts U17.VLED on VSYS_MAIN, section 9 repeats it, and both section 4 and section 9 put U17.GND on GND_EEG. U17.VDD comes from U18 off 3V3_MCU, also EEG domain. So the MAX30101's LED driver sources tens of milliamps of pulsed current from the MAIN domain and returns it into the clean EEG ground, whereupon the only way back to the MAIN battery is through NT1 and across the GND_EEG plane. That is a direct, hard violation of the one rule the two-domain architecture exists to enforce, and it puts a pulsed current source underneath the ADS1299's analog ground and the electrode guard traces. It being DNP does not save you, because the copper gets committed at layout.

**Fix:** Never let a current path enter one domain's ground and leave through the other's supply. Either keep the whole part in the EEG domain — move VLED to a dedicated EEG-domain rail — or keep the whole part in MAIN, ground included. If you move VLED to 3V3_MCU, check the headroom: MAX30101's VLED range starts at 3.1 V, and U4 at 3.23 V worst case leaves 0.13 V, which will not drive the green die (Vf around 3.0-3.4 V) to full current. Red and IR (Vf about 2.0-2.2 V) are fine. So: red/IR only off 3V3_MCU with a local 4.7 uF plus 1 uF, or give the PPG its own small boost inside the EEG domain if you want green.

**Confidence:** certain

### [error] QSPI_IO2 and QSPI_IO3 appear on two different nets — U12's /WP and /HOLD are shorted to 3V3_MCU

**Nets:** 3V3_MCU, QSPI_IO2, QSPI_IO3, QSPI_CS, U12./WP(IO2), U12./HOLD(IO3), U12./CS, U12.VCC

**Problem:** Section 2 lists 'U12.VCC, U12./WP(IO2) & /HOLD(IO3)' as members of net 3V3_MCU. Section 7 then lists QSPI_IO2 -> U12./WP(IO2) and QSPI_IO3 -> U12./HOLD(IO3). The same two pins are on two nets, so QSPI_IO2 and QSPI_IO3 are shorted to the 3.3 V rail. The intent is obviously 'strap them high for 1-bit SPI, or route them for quad mode — pick one', but a netlist cannot hold both, and in quad mode the nRF will drive those pins into a hard 3.3 V rail. ERC will catch this; it is worth fixing before ERC rather than discovering it there.

**Fix:** Remove U12./WP(IO2) and U12./HOLD(IO3) from the 3V3_MCU net entirely. If you want a 1-bit fallback, use 10k pull-ups to 3V3_MCU instead of hard ties — harmless in quad mode because the QSPI driver overcomes them. Separately, QSPI_CS has no pull-up: add 10k to 3V3_MCU so the flash cannot be spuriously selected while the nRF's pins are high-Z during reset and boot, which otherwise leaves the flash drawing milliamps in an active state.

**Confidence:** certain

### [error] FB1 and FB2 are wired in parallel with the output connection, not in series, and their far ends have no net

**Nets:** SPK_P, SPK_N, U14.OUTP, U14.OUTN, FB1.1, FB1.2, FB2.1, FB2.2, J6.1, J6.2, J7.1, J7.2

**Problem:** Net SPK_P lists U14.OUTP, FB1.1, J6.1 and J7.1 all as members of the same net; SPK_N does the same with FB2.1. So the amplifier output goes straight to the connector and the ferrite bead hangs off that node as a stub with FB1.2 unconnected. FB1.2 and FB2.2 appear nowhere in the netlist. The comment 'DNP - fit 0R if unused' is therefore meaningless: even fitted, the bead is bypassed by the direct OUTP-to-J6.1 connection and does nothing. Compare R39, which the netlist does split correctly across two nets — the same treatment was simply not applied here.

**Fix:** Split the nets: U14.OUTP -> FB1.1, then a new net SPK_P_OUT carrying FB1.2, J6.1, J7.1. Same for FB2/SPK_N. Then note that a bead alone is not an output filter for a filterless class-D — add footprints for a small shunt capacitor (1 nF maximum, no more, or the amp sees a capacitive load) from each post-bead node to GND_MAIN, and consider a common-mode choke instead of two separate beads, since the 300 kHz carrier's problem here is common-mode.

**Confidence:** certain

### [error] U14.GAIN_SLOT and SD_MODE are analog-threshold multifunction pins; the netlist treats them as a gain strap and a digital enable

**Nets:** AMP_GAIN, U14.GAIN_SLOT, R40.1, R40.2, AMP_SD, U14.SD_MODE, I2S_BCLK

**Problem:** Both pins on the MAX98357A are programmed by DC voltage, not by logic, and each controls two things. Verified for SD_MODE: below 0.16 V shuts the amp down; 0.16-0.77 V selects the (L+R)/2 mix; 0.77-1.4 V selects Right; above 1.4 V selects Left. There is also an internal 100k pulldown on SD_MODE. GAIN_SLOT likewise sets both the gain and the I2S slot from its strap. Three consequences. (1) 'AMP_SD U11 -> U14.SD_MODE (via resistor)' works only as low = shutdown, high = Left channel — you cannot reach the (L+R)/2 mix from a GPIO, because the mix band needs the pin held at 0.16-0.77 V, which a GPIO high cannot do and which would also destroy the shutdown function. For a mono bone-conduction crown, the mix is probably what you wanted. (2) 'U14.GAIN_SLOT -> R40 -> per datasheet (lowest gain)' cannot produce the lowest gain setting, because the minimum-gain option requires GAIN_SLOT tied directly to VDD, not through a resistor. (3) R40.2 has no net at all — the netlist stops at 'per datasheet'.

**Fix:** Resolve both strappings explicitly from the datasheet's channel and gain tables and put real nets on them. The simplest arrangement that works: keep AMP_SD as a plain GPIO (low = shutdown, high = Left channel), and place the mono programme material in the left I2S slot in firmware — this costs nothing and avoids the divider. Give R40 a defined far end (GND_MAIN or VSYS_MAIN as the gain table requires) and pick the gain for the transducer's sensitivity, not reflexively the minimum. Note that MAX98357A also auto-shuts-down when BCLK stops, so if you are short of pins you can consider dropping AMP_SD entirely — confirm the BCLK-absence timeout from the datasheet first.

**Confidence:** certain

### [error] U11.VBUS is not connected to anything — USB will not enumerate

**Nets:** VBUS, U11.VBUS, U11.D+, U11.D-, USB_DP, USB_DN, C2

**Problem:** VBUS reaches F1.2, U1.VBUS, U3.VDD, U8.IN and C2.1. It does not reach U11. The nRF52840's USB peripheral is powered by an internal USB regulator whose input is the dedicated VBUS pin, and the USBDETECTED event that starts enumeration is generated from that pin. With U11.VBUS floating, D+ and D- are wired correctly and the device still never comes up as a USB peripheral. On a module this pin is brought out to a castellation, so it is a one-net omission rather than a topology problem — but it is the kind that costs a board spin.

**Fix:** Add U11.VBUS to the VBUS net, with the decoupling the module or the nRF52840 datasheet specifies (typically 4.7 uF close to the pin). While you are there: note that D+/D- reference GND_EEG at U11 but GND_MAIN at J1, so the USB pair is itself a cross-domain pair whose return runs through NT1 — see the NT1 finding, and see the safety finding, which this is the entry point for.

**Confidence:** certain

### [error] U9's VDD is switched by SW1 while its CELL pin stays permanently live — it loses gauge state every power cycle, and CELL sits above VDD every time the crown charges switched off

**Nets:** U9.VDD, U9.CELL, VBAT_MAIN_RAW, VSYS_MAIN, SW1.B_COM, SW1.B_ON, VSYS_MAIN_PRE, I2C_SDA, I2C_SCL, R37, R38

**Problem:** U9.CELL is on VBAT_MAIN_RAW, which is always present. U9.VDD is on VSYS_MAIN, downstream of SW1.B_ON. Two distinct problems. First, the whole value of a MAX17048-class ModelGauge part is that it stays connected to the cell and accumulates state; at 3 uA there is no reason ever to switch it off. Powering it from the switched rail throws away the learned model on every power cycle, so the state of charge will be wrong after each switch-on — which then also breaks the SOC-based LED gating suggested above. Second, and worse: the normal way a user charges this crown is switched off. In that state VBUS is present, U8 is charging, VBAT_MAIN_RAW is at up to 4.2 V on U9.CELL, and U9.VDD is at 0 V. An unpowered IC with 4.2 V on a pin conducts through its ESD structure into its own dead supply rail, which means current leaks from the MAIN cell into VSYS_MAIN and partially powers U13, U14, U15 and the LED chain — enough to leave U13's output indeterminate or make the LEDs glow faintly while 'off'. The same mechanism applies through U9's and U15's SDA/SCL pins, which are pulled to 3V3_MCU.

**Fix:** Move U9.VDD to VBAT_MAIN_RAW (post-protection, pre-switch) so it is never unpowered and never sees CELL above VDD. Confirm from the MAX17048 datasheet's absolute maximum table what CELL is permitted relative to VDD — that is the specific number to look up. Also check SW1's datasheet for pole-to-pole make/break skew: the netlist's claim that both domains switch together is only true in steady state, and the rails have very different ramp rates anyway (3V3_MCU behind U4's soft-start and C5 versus VSYS_MAIN with C63-C79 of bulk), so there is always a window of tens of milliseconds where one domain is live and the other is not. Firmware should therefore do a 9-clock I2C bus recovery and a soft reset of U9 and U15 on every boot.

**Confidence:** likely

### [error] 38 logical signals against an unnamed module's pin budget, with the pin map deferred to layout

**Nets:** U11 (all GPIO), VBAT_EEG_SENSE, QSPI_*, UART_TX, UART_RX, FG_ALRT, HAPTIC_EN, PPG_INT, ADS_PWDN, SWDIO, SWCLK, nRESET

**Problem:** Section 7 says 'Assign physical GPIOs during layout.' Counting the netlist: ADS SPI 5, ADS control 3, EPD 6, QSPI 6, I2C 2, I2S 3, AMP_SD 1, LED_DATA 1, HAPTIC_EN 1, ACC_INT1 1, FG_ALRT 1, PPG_INT 1, CHG_EEG 1, CHG_MAIN 1, PGOOD 1, BTN 1, VBAT_EEG_SENSE 1, UART 2 = 38, plus SWDIO, SWCLK and nRESET. Against that, the nRF52840's 48 GPIO are already encumbered: P0.00/P0.01 are the LFXO on every module, P0.09/P0.10 you are reserving for NFC, P0.18 is nRESET, and VBAT_EEG_SENSE must land on one of only eight analog-capable pins (AIN0-7 = P0.02-P0.05 and P0.28-P0.31). On a full-pinout castellated module this fits with about five spare. On the compact modules people actually reach for, which expose roughly 30-32 GPIO, you are about seven pins over and will discover it mid-layout. The 'assign during layout' instruction is how that happens.

**Fix:** Do the pin map now, against the named module's datasheet, before any layout. Name the module in the netlist. Then reclaim pins — all of these are free wins: drop UART_TX/UART_RX and use RTT over the existing SWD (-2); drop QSPI for plain 1-bit SPI on the free SPIM1 (-2, see separate finding); poll U9 instead of wiring FG_ALRT (-1); tie U15.EN high and use the DRV2605L's I2C standby bit instead of HAPTIC_EN (-1, and this also removes a cross-domain net); drop PPG_INT while U17 is DNP (-1); tie PWDN high through R28 and control power-down over SPI (-1). That is -8, landing near 30. Also reclaim P0.09/P0.10 by setting UICR NFCPINS to Disabled — the crown has no NFC antenna, so reserving two pins for it in an already-tight budget is pure loss.

**Confidence:** certain

### [risk] AMP_SD is the one cross-domain net that the ground offset genuinely breaks

**Nets:** AMP_SD, U14.SD_MODE, GND_MAIN, GND_EEG, NT1, I2C_SDA, I2C_SCL, U9.SDA/SCL, U15.SDA/SCL, U15.EN, VSYS_MAIN

**Problem:** This is the concrete answer to 'does driving MAIN-domain parts from EEG-domain logic work?' — and it differs per net, which is why a blanket answer is wrong. For I2C it works: MAX17048's VIH is 1.4 V absolute (verified), not ratiometric, so a 3.3 V pull-up is fine even at VDD = 4.2 V, and I2C's low-level margin is 0.3 x 3.3 = 990 mV, far more than any plausible GND_MAIN-to-GND_EEG offset. For AMP_SD it does not work. SD_MODE's trip points are 0.16 V, 0.77 V and 1.4 V (verified), so the whole pin operates inside a 1.4 V window. The LED chain switches up to about 1 A in GND_MAIN; with 10 nH of plane and flex inductance between the LED cluster and NT1 and a 100 ns edge, that is a 100 mV transient offset, and larger if the return path is longer than you hope. A 100 mV shift is nothing to I2C and a sixth of SD_MODE's entire operating range — enough to walk the amp between channel bins or glitch it toward shutdown during bright LED transitions.

**Fix:** Add a local 100 nF from U14.SD_MODE to GND_MAIN right at the pin, and drive the pin from a low-impedance source rather than through a large series resistor. Remember SD_MODE has an internal 100k pulldown, so size any external resistor against that. Verify the MAX98357A's BCLK/LRCLK/DIN VIH from the datasheet too — if those are absolute like the MAX17048's, the I2S lines are fine; if they are ratiometric to a 4.2 V VDD, they are marginal the same way U13 is. Check the DRV2605L's VIH for EN, SDA and SCL as well: I could not extract the number from TI's PDF, so treat it as the specific thing to look up in the Recommended Operating Conditions table. If it turns out to be 0.7 x VDD, the whole EEG-to-MAIN I2C bus is marginal at full charge and you should give the MAIN-domain I2C devices their own 3.3 V LDO so supply and pull-up match.

**Confidence:** needs-datasheet

### [risk] Thirteen nets cross a single-point ground, and the checklist is missing the rule that actually makes the topology work

**Nets:** NT1.1, NT1.2, GND_EEG, GND_MAIN, I2C_SDA, I2C_SCL, LED_DATA_5V, I2S_BCLK, I2S_LRCK, I2S_SDOUT, AMP_SD, HAPTIC_EN, FG_ALRT, CHG_MAIN, PGOOD_MAIN, USB_DP, USB_DN

**Problem:** Count the crossers: I2C_SDA, I2C_SCL, LED_DATA_5V, I2S_BCLK, I2S_LRCK, I2S_SDOUT, AMP_SD, HAPTIC_EN, FG_ALRT, CHG_MAIN, PGOOD, plus USB_DP and USB_DN = 13. The netlist's note says they 'reference their ground through NT1', and it is worth being precise about what that does and does not cost. It is not primarily a conducted-noise problem: at signal-level currents the offset across a copper net tie is microvolts, and I verified above that I2C has ample margin for it. The real cost is loop area. A signal run from U11 to D14 across a headpiece, with its return forced back through a tie that may sit 10 cm away, encloses tens of square centimetres and carries hundreds of nanohenries of loop inductance. That trace has no adjacent return, so it behaves as a monopole over the GND_EEG plane — directly above electrode nets whose source impedance is tens to hundreds of kilohms with dry electrodes. The coupling is near-field from the trace itself, not conduction through NT1, and the ADS1299's input-referred noise floor is around 1 uV. Thirteen such crossings is too many for a single-point scheme to be credible. What the architecture does get right, and must be preserved, is that the LED supply current never crosses — it returns to its own battery inside GND_MAIN.

**Fix:** The checklist says 'GND_EEG and GND_MAIN only joined at NT1' but omits the more important half: every cross-domain signal must physically cross at NT1. Add that as an explicit layout rule, route all crossers through one narrow bridge region directly over the tie, and give each a series 100-330 ohm at its driver plus a local 100 pF at its destination to slow edges and provide a local return. Then reduce the count: split the I2C into two buses using the free TWIM1 instance, keeping TWIM0 entirely inside the EEG domain for U16 and U17 and putting only U9 and U15 on the cross-domain bus — that bus can then run slower with its own pull-up values without compromising the accel. Apply the reductions from the pin-budget finding (HAPTIC_EN, FG_ALRT, PGOOD, CHG_MAIN are all droppable) and you get from 13 crossers to about 6. Honest opinion, clearly labelled as such: a single well-partitioned ground plane with the LED return current deliberately routed so it never enters the analog region is often quieter than a single-point tie with this many crossings, and is much harder to get wrong at layout. Worth reconsidering while you still have two months.

**Confidence:** certain

### [risk] R37/R38 have no values, and a headpiece-length I2C bus will not meet the 400 kHz rise-time limit at a default pull-up value

**Nets:** R37, R38, I2C_SDA, I2C_SCL, 3V3_MCU, U9.SDA/SCL, U15.SDA/SCL, U16.SDA/SCL, U17.SDA/SCL

**Problem:** R37 and R38 are listed on 3V3_MCU and on I2C_SDA/I2C_SCL with no value anywhere in the netlist, and no bus speed is stated. This matters more than usual here because the bus spans the whole crown on flex and reaches four devices (U9, U15, U16, U17). Estimate 100-150 pF of total bus capacitance, which is not pessimistic for that geometry. With a reflexive 4.7k pull-up, tr = 0.85 x 4.7k x 150 pF is about 600 ns, which blows the 300 ns limit for 400 kHz Fast-mode. At 10k it is worse still. The bus will appear to work at short distances on the bench and fail once the flex is at full length.

**Fix:** State the bus speed and compute the pull-ups against a measured or estimated Cb rather than defaulting. Either run at 100 kHz, where the 1000 ns limit gives you room at 4.7k, or drop R37/R38 to about 2.2k to get tr near 280 ns for 400 kHz — and check that U9's and U15's VOL at 4 mA still meets the low threshold at that pull-up current. If you split the bus per the NT1 finding, the EEG-domain bus is short and can stay fast while the cross-domain bus runs at 100 kHz with its own pull-ups.

**Confidence:** certain

### [risk] The e-ink panel's boost converter is a switching supply inside the clean domain, on the MCU's rail, nearest the forehead electrodes

**Nets:** J5.VCI, C52, 3V3_MCU, U4.OUT, GND_EEG, EPD_SCK, EPD_MOSI, E_AF7_PINS, E_AF8_PINS

**Problem:** J5.VCI comes from 3V3_MCU with a single decoupling capacitor, C52. Every EPD driver of this class runs an on-glass charge pump or boost to generate VGH, VGL, VSH, VSL and VCOM, switching at hundreds of kilohertz and drawing tens of milliamps in pulses for the two-or-so seconds of a full refresh. That switcher sits physically on the forehead, which is where the AF7 and AF8 electrode islands are, and it draws from the same LDO (U4) and the same ground (GND_EEG) as the ADS1299. This is a noise source placed inside the domain the whole two-battery architecture exists to keep clean — arguably a bigger EEG problem than any of the cross-domain signalling, because it is unavoidably local to the electrodes rather than merely routed near them. One 100 nF is nowhere near enough for that load profile.

**Fix:** Give J5.VCI its own supply branch: a ferrite plus 10-22 uF bulk plus 100 nF pi filter from 3V3_MCU, or better, a separate small LDO so the panel's transients never appear on the MCU and ADS1299 rail. Add series resistors of 33-100 ohm on EPD_SCK and EPD_MOSI at U11 to damp the SPI edges over a long flex run. Then make it a firmware rule: never refresh the display during an EEG acquisition window — do refreshes between epochs and mark the affected samples. Also note this is one more reason to settle the module-versus-bare-panel question, because a breakout puts the switcher at the connector rather than distributed along the FPC.

**Confidence:** certain

### [risk] A 50 Hz LED refresh rate puts a burst of switching energy straight into the EEG band at mains frequency

**Nets:** LED_DATA_5V, LED_D0, D14-D29, VSYS_MAIN, ADS_DRDY, U10.DRDY

**Problem:** A 16-LED WS2812 frame is 16 x 24 bits x 1.25 us = 480 us of continuous 800 kHz NRZ with fast edges, radiating from a trace that runs around the crown past the electrode islands. If firmware refreshes at the reflexive 50 or 60 Hz, that burst repeats at exactly the frequency you most need to keep out of the EEG — indistinguishable from mains interference, and sitting on top of it so you cannot notch one without the other. On top of that, the WS2812's internal PWM dimming runs at a few hundred hertz to a couple of kilohertz depending on variant, modulating up to about 1 A of supply current squarely inside and just above the EEG band.

**Fix:** Choose the refresh cadence deliberately. Either pick a rate with no harmonic relationship to 50/60 Hz and outside the band of interest, or synchronise the refresh to ADS1299 DRDY so the burst always lands at the same phase relative to sampling and can be rejected. Log the LED frame timestamps alongside the EEG so you can correlate artefacts during analysis, and for any measurement you intend to publish, hold the LEDs at a constant value or off. Note this is a firmware and experiment-design constraint that follows from the hardware, so capture it in the netlist's checklist now rather than discovering it in the data.

**Confidence:** certain

### [risk] A filterless class-D amplifier must not drive a piezo bone-conduction element, and the netlist does not say which type this is

**Nets:** SPK_P, SPK_N, U14.OUTP, U14.OUTN, J6, J7, FB1, FB2, J16.1, J17.1

**Problem:** You asked directly about driving a bone conduction transducer from a class-D BTL amp. The answer depends entirely on what the transducer is, and the netlist does not say. The MAX98357A is filterless: its output is a roughly 300 kHz PWM square wave at full rail amplitude, and the load's own inductance is what performs the filtering. A moving-coil or moving-magnet bone conduction exciter has enough voice-coil inductance for that to work, and filterless operation is fine. A piezo bone-conduction element is essentially a capacitor of a few nanofarads. Driving one filterless turns the 300 kHz carrier into large reactive current: severe EMI, amplifier heating, and probable overcurrent shutdown. The DNP ferrite footprints suggest you already suspect there is an EMI problem here.

**Fix:** Establish the transducer type from its datasheet before layout — that is the single fact this subcircuit depends on. If moving-coil, note its impedance and inductance and keep the amp filterless with the bead-plus-small-shunt arrangement from the FB1/FB2 finding. If piezo, the MAX98357A is the wrong part and you need either a proper LC output filter or a dedicated piezo driver. Separately, and relevant to the electrode question: SPK_P and SPK_N sit at VDD/2 common mode carrying a 300 kHz carrier, and they run to a transducer clamped against the skull a few centimetres from the J16 reference clip and the J17 BIAS clip. Route J6/J7 as a tight pair well away from the ear-clip harness, and check whether the transducer's case is exposed to skin — if it is, that is another skin-contact path into GND_MAIN and back through NT1, which folds into the charging-safety finding above.

**Confidence:** needs-datasheet

### [risk] The LRA is driven from an unregulated cell with no clamp specified and nothing limiting J8

**Nets:** U15.VDD, U15.OUT+, U15.OUT-, LRA_P, LRA_N, J8.1, J8.2, U15.REG, VSYS_MAIN

**Problem:** U15.VDD is VSYS_MAIN at 3.0-4.2 V, and the DRV2605L's output amplitude is referenced to its own VDD through the RATED_VOLTAGE and OD_CLAMP registers. Most coin LRAs are rated around 2.0-2.5 V RMS with an absolute maximum near 3.0 V. With no clamp values stated and a full 4.2 V rail, the BTL output can exceed the LRA's rating, and there is no series element or fuse between U15.OUT+/OUT- and J8 — the LRA itself is the only thing limiting. There is also a calibration drift problem: auto-calibration performed at 4.2 V and then run at 3.2 V will under-drive, so the haptics will feel progressively weaker through the discharge unless firmware handles it.

**Fix:** Set RATED_VOLTAGE and OD_CLAMP from the specific LRA's datasheet computed at VDD = 4.2 V, not at a nominal 3.7 V — that is the number that matters and the one that damages parts. Either recalibrate against measured VDD (you have no ADC on VSYS_MAIN, but U9 reports cell voltage over I2C) or use open-loop mode with a fixed conservative clamp. Give the REG pin cap a designator and a value — 1 uF per the datasheet's typical application; 'U15.REG -> C (per datasheet)' currently has neither a refdes nor a net. Also note that auto-calibration fails outright if J8 is unpopulated, so handle that case in firmware rather than hanging.

**Confidence:** needs-datasheet

### [risk] Exactly eight edge-sensitive inputs for exactly eight GPIOTE channels, with no spare

**Nets:** ADS_DRDY, ACC_INT1, FG_ALRT, PPG_INT, CHG_EEG, CHG_MAIN, PGOOD, BTN, U11 GPIOTE

**Problem:** Counting the interrupt sources in section 7: ADS_DRDY, ACC_INT1, FG_ALRT, PPG_INT, CHG_EEG, CHG_MAIN, PGOOD and BTN — eight. The nRF52840's GPIOTE has exactly eight channels. You are at the limit with zero margin, and if you ever want GPIOTE plus PPI for LED timing, or a wake source you have not thought of yet, there is nothing left. There is also a power cost hiding here: GPIOTE's high-accuracy IN mode, which is what you want for a clean DRDY edge, keeps the HFCLK running and costs on the order of a milliamp.

**Fix:** Put the slow status inputs — CHG_EEG, CHG_MAIN, PGOOD and BTN — on the shared GPIOTE PORT event using pin SENSE rather than dedicated IN channels. That is what PORT exists for, costs one event for all four, and frees channels. Reserve IN channels for ADS_DRDY in high-accuracy mode and ACC_INT1. Combine that with dropping FG_ALRT and PPG_INT per the pin-budget finding and you end up with two channels used and six spare, plus a lower sleep current.

**Confidence:** certain

### [risk] Several nets have no defined state while the MCU is in reset or asleep

**Nets:** LED_DATA_3V3, U13.A, QSPI_CS, U12./CS, nRESET, U11.P0.18/RESET, J18, BTN, SW2.1, SW2.2

**Problem:** Four specific cases. (1) LED_DATA_3V3 has no pull-down, so during MCU reset and boot it floats and U13's output is indeterminate — D14 can latch garbage and the crown flickers on every reset. (2) QSPI_CS has no pull-up, so the flash can be spuriously selected while the nRF's pins are high-Z, leaving it drawing milliamps. (3) nRESET on P0.18 relies solely on the internal pull-up of about 13k, with no external pull-up or capacitor, on a headpiece that switches an amp of LED current nearby. (4) BTN relies on the nRF's internal pull-up alone, so SW2.1 is a roughly 13k high-impedance node running the length of the crown alongside the LED data line and the electrode islands — a good antenna for phantom presses.

**Fix:** Add a 100k pull-down on LED_DATA_3V3 to GND_EEG; a 10k pull-up on QSPI_CS to 3V3_MCU; a 10k pull-up plus 100 nF on nRESET at U11; and a 100 nF from SW2.1 to GND_EEG at the switch, with an external 10k pull-up if the run is long, plus firmware debounce. All four are single passives and all four fix failures that are miserable to diagnose after assembly.

**Confidence:** certain

### [note] The nRF52840 I2S peripheral cannot generate standard audio sample rates exactly

**Nets:** I2S_BCLK, I2S_LRCK, I2S_SDOUT, U14.BCLK, U14.LRCLK, U14.DIN

**Problem:** LRCK is MCK divided by a RATIO from a fixed set, and MCK itself is 32 MHz divided by a fixed set of integers, so the reachable sample rates are a sparse list that does not include 44.1, 48 or 16 kHz. Worked examples: 32 MHz / 21 = 1.5238 MHz, / 32 = 47.62 kHz, about 0.8% below 48 kHz; 32 MHz / 15 = 2.1333 MHz, / 48 = 44.44 kHz, about 0.8% above 44.1 kHz; 32 MHz / 11 = 2.909 MHz, / 64 = 45.45 kHz. Nordic acknowledges this limitation and points at the nRF5340's audio PLL for applications that need exact rates. For speech and sound-art on a bone conduction transducer, 0.8% is inaudible as pitch error — but audio authored at a nominal 48 kHz and clocked out at 47.62 kHz will drift against anything it is meant to stay in sync with, such as the LED animation or an EEG timestamp.

**Fix:** Pick the achievable rate first, then resample the assets to it offline, rather than authoring at 48 kHz and hoping. Confirm the exact MCKFREQ and RATIO tables in the nRF52840 Product Specification's I2S chapter for the revision you have — some MCKFREQ enumerations were removed from nrfx headers in later releases, so check against the PS rather than the header. Verify the MAX98357A accepts your chosen BCLK/LRCK ratio (it supports 32, 48 and 64) and your sample rate.

**Confidence:** certain

### [note] VBAT_EEG_SENSE divider has no values, and the obvious choices fight either the SAADC or the sleep budget

**Nets:** VBAT_EEG_SENSE, R7.1, R7.2, R8.1, R8.2, C10, VBAT_EEG, U11 AIN pin

**Problem:** R7 and R8 form the divider and C10 filters it, but no values appear anywhere. Two constraints pull against each other. The nRF52840's SAADC with the internal 0.6 V reference at 1/6 gain gives a 3.6 V full scale, so a 4.2 V cell needs at least a 1.4:1 division and you want margin below full scale. Meanwhile the divider sits permanently across the switched VBAT_EEG rail: at 100k/100k it draws 21 uA continuously, which is comparable to the entire sleep budget of a wearable and will dominate standby current. Going high-resistance to fix that runs into the SAADC's acquisition time — at the maximum TACQ of 40 us the recommended source resistance ceiling is around 800 kohm.

**Fix:** 1M/1M gives a 500 kohm Thevenin source, inside the 800 kohm ceiling at TACQ = 40 us, a 2.1 V reading at 4.2 V which sits comfortably in the 3.6 V full scale, and 2.1 uA of quiescent draw. Set TACQ to 40 us and keep C10 at 10-100 nF. If you want the quiescent lower still, gate the divider's bottom leg with a small FET from a GPIO and only enable it around the conversion. Also note the asymmetry worth a comment in the netlist: the EEG cell has an ADC divider and no gauge, the MAIN cell has a gauge and no ADC, and per the U9 finding that gauge is unpowered whenever SW1 is off — so as drawn you have no way at all to read the MAIN cell with the crown switched off.

**Confidence:** certain

### [note] U16's grounded SA0 leaks through an internal pull-up until firmware disables it, and the part must be pinned down as LIS3DH not MMA

**Nets:** U16.CS, U16.SDO/SA0, U16.VDD, U16.VDD_IO, U16.INT1, GND_EEG, 3V3_MCU, I2C_SDA, I2C_SCL

**Problem:** Two things about U16. First, the netlist hedges as 'LIS3DH/MMA-style', and that hedge conceals a real fork: the strapping in section 7 is only valid for the ST part. LIS3DH's slave address is 001100xb, so SA0 low gives 0x18 (confirmed), and CS high selects I2C (confirmed). An MMA845x has no CS pin at all and lives at 0x1C/0x1D, so the same netlist lines would be nonsense. Name the part. Second, LIS3DH has an internal pull-up on SDO/SA0, and tying that pin hard to GND_EEG sinks current through it continuously until firmware disables it — confirmed, you disable it by writing 0x90 to CTRL_REG0 at register 0x1E. On a battery wearable that is free current going nowhere.

**Fix:** Specify LIS3DH (or LIS2DH12) explicitly in the netlist, not a family sketch. Add to the firmware bring-up sequence: write 0x90 to CTRL_REG0 (0x1E) to disconnect the SDO/SA0 pull-up, immediately after power-up and before anything else. And carry forward the consequence from the assembly finding — if U16 becomes a castellated breakout for hand soldering, most of those strap SA0 high, so the address changes to 0x19 and section 7's address list needs correcting.

**Confidence:** certain

### [note] QSPI buys nothing here and costs two pins, an erratum and a net conflict

**Nets:** QSPI_SCK, QSPI_CS, QSPI_IO0, QSPI_IO1, QSPI_IO2, QSPI_IO3, U12, SPIM1, SPIM3, ADS_SCLK, ADS_MOSI, ADS_MISO, ADS_CS

**Problem:** The flash stores EEG logs. Eight channels at 24 bits plus a 24-bit status word is 27 bytes per sample, so 500 SPS is 13.5 kB/s. Plain 1-bit SPI at 8 MHz is roughly a thousand times that bandwidth. In exchange for throughput you will never use, QSPI costs six pins instead of four, creates the IO2/IO3 net conflict above, and brings nRF52840 erratum 122 — after TASKS_ACTIVATE the current consumption stays high, and a specific register-write workaround must be executed before disabling the peripheral, which is a real trap for a battery device that sleeps a lot. The same over-provisioning applies to SPIM3 for the ADS1299: even 16 kSPS on eight channels is only 3.46 Mbit/s, well inside SPIM0/1/2's 8 Mbps, so SPIM3's 32 MHz is not needed.

**Fix:** Move U12 to plain SPI on the free SPIM1 instance: two pins back, the IO2/IO3 conflict disappears, and erratum 122 stops applying. Keep SPIM3 for the ADS anyway — it is a fine choice and leaves SPIM1/TWIM1 free — but if you do keep it, note erratum 198 and place the SPIM3 TX buffer in the RAM section the errata document specifies, or transmitted data can be corrupted. Confirm from the nRF52840 PS's QSPI chapter that PSEL accepts any GPIO if you decide to keep QSPI; I found no port restriction documented, so treat that as unverified rather than assuming it is unconstrained, and separately check the module vendor's datasheet for pins already committed internally to the DCDC inductor, the crystals or an on-module flash.

**Confidence:** certain

### [note] Hard-grounding U15.IN/TRIG is legal but throws away the DRV2605L's arbitrary-waveform modes

**Nets:** U15.IN/TRIG, U15.EN, HAPTIC_EN, GND_MAIN

**Problem:** U15.IN/TRIG is tied to GND_MAIN. That is consistent with an I2C-controlled DRV2605-class driver — in internal-trigger mode, where you fire effects with the GO bit, the pin is ignored, and grounding it is safe and common in reference designs. So the netlist is not wrong. But IN/TRIG is multifunction: it is also the PWM input, the analog input, and the external trigger, selected by the MODE register. Grounding it permanently forecloses all three, which means you are committed to the ROM effect library and cannot play arbitrary haptic waveforms. For a tarot crown where the haptics are part of the artistic vocabulary, that is a decision worth making deliberately rather than by default.

**Fix:** Route IN/TRIG to a spare nRF GPIO if the pin budget allows after the reductions above, or at minimum bring it to a test pad with a 0R-to-GND jumper so the option survives to the prototype. Note the interaction with the cross-domain count: if you instead drop HAPTIC_EN by tying U15.EN high and using the I2C standby bit, you free a crossing that IN/TRIG could use — though tying EN high means U15 is powered up whenever SW1 is on, so weigh its standby current against the DRV2605L's sub-microamp EN-low shutdown.

**Confidence:** certain

### [note] Section 9 is missing its decoupling, and a 1.8 V part is sitting on a 3.3 V I2C bus

**Nets:** 1V8_PPG, U18.IN, U18.OUT, U17.VDD, U17.VLED, U17.SDA, U17.SCL, U17.INT, I2C_SDA, I2C_SCL, R37, R38

**Problem:** The PPG subcircuit is three lines long and omits everything passive. U18 has no input or output capacitor listed. U17 has no VDD or VLED decoupling, where the datasheet's typical application wants something like 1 uF on VDD and 4.7 uF on VLED to absorb the LED pulses. More interesting: U17.VDD is 1.8 V from U18, while its SDA and SCL sit on a bus pulled to 3.3 V by R37/R38. Maxim's own reference designs and evaluation boards for the MAX3010x family run the I2C at 1.8 V with a translator, which suggests the digital pins are not simply 3.3 V tolerant regardless of VDD — though plenty of hobby breakouts do drive them at 3.3 V, so the picture is genuinely mixed.

**Fix:** Look up two specific numbers in the MAX30101 datasheet: the absolute maximum voltage on SDA and SCL, and the VIH specification, both relative to a 1.8 V VDD. If SDA/SCL are not rated above VDD, you need either 1.8 V pull-ups on a separate segment or a small I2C translator — and note that pulling this bus to 1.8 V would then break U9, U15 and U16, which is another argument for the two-bus split. Add the missing caps on U18 in and out and on U17 VDD and VLED. All of this is cheap to fix now because U17 is DNP; it is expensive once the copper is committed.

**Confidence:** needs-datasheet

### [note] No bulk capacitance on VSYS_MAIN after SW1 for a roughly 1 A LED transient

**Nets:** VSYS_MAIN, SW1.B_ON, VSYS_MAIN_PRE, C12, C13, C79, D14-D29.VDD, U13.VCC, U15.VDD, U9.VDD

**Problem:** C12 and C13 sit on VSYS_MAIN_PRE, upstream of SW1.B_COM. Downstream on the switched VSYS_MAIN rail there are C63-C78 (one per LED, correctly) plus C79, C80-C82 for U14 and C85/C86 for U15 — all small ceramics. Nothing on that rail is sized for the LED chain's pulsed draw of up to about 1 A, and a mechanical switch's contact resistance and the flex's own impedance sit between the bulk and the load. The rail will sag and ring on LED transitions, which matters in this lens for three reasons: it modulates U13's VSYS_MAIN-referenced input threshold, which already has under 0.3 V of margin; it modulates U15's output amplitude, which is referenced to VDD; and it corrupts U9's cell-voltage reading.

**Fix:** Add bulk on VSYS_MAIN immediately after SW1.B_ON, sized for the LED transient — of order 100-470 uF, and check the ESR is low enough to actually supply the edge rather than just storing charge. Place it near the LED cluster's supply entry, not near the switch. Note this also reduces the LED current's excursion in GND_MAIN, which directly helps the AMP_SD threshold problem above.

**Confidence:** certain

### What is right
Do not churn these — they are correct as drawn and I verified them:

1. I2C address list is genuinely correct and conflict-free. U9 0x36 (MAX17048/49 7-bit, = 0x6C/0x6D 8-bit), U15 0x5A (DRV2605L, = 0xB4), U16 0x18 (LIS3DH SAD = 001100xb, SA0=0 -> 0x18), U17 0x57 (MAX30101, = 0xAE). All four match the named parts' defaults and none collide. Only forward-looking caution: 0x5A is also MLX90614 and several cap-touch parts, so treat it as taken.

2. U16 strapping is self-consistent for a LIS3DH: CS -> 3V3_MCU selects I2C (confirmed), SDO/SA0 -> GND gives 0x18 (confirmed), separate VDD and VDD_IO both at 3.3 V is inside the 1.71-3.6 V range, INT1 used. This is right.

3. TWIM0/SPIM0 instance conflict is correctly identified in the netlist. The full allocation is feasible at the instance level: TWIM0 (ID 0x03) blocks SPIM0; SPIM2 (0x05) for EPD; SPIM3 (0x23) for ADS; QSPI, I2S and PWM are independent instances. That leaves SPIM1/TWIM1 (ID 0x04) completely free — use it (see finding on cross-domain I2C).

4. ADS1299 SPI mode 1 is correct (DOUT changes on SCLK falling, DIN latched on rising = CPOL 0 / CPHA 1), and DRDY as an interrupt rather than polling is right.

5. No MCK line to U14 — correct, MAX98357A derives its clock from BCLK and does not need MCK. That saves a pin and the netlist is right to omit it.

6. R39 is topologically correct: U13.Y -> R39.1, R39.2 -> D14.DIN is genuinely in series. Contrast with FB1/FB2, which are not (see finding).

7. U12 (QSPI flash) and U16 (accel) are kept wholly inside the EEG domain — supply, ground, and all signals. Correct, and worth preserving.

8. Having U13 at all is the right instinct. A level shifter whose output tracks the LED VDD is exactly what a WS2812-class part needs, because its VIH is ratiometric (0.7 x VDD, confirmed). The idea is right; the implementation and the net name are not.

9. D2 + R15 on CHG_STAT_MAIN so the GPIO never sees more than 3.3 V is correct thinking, and the netlist's own note that D2 only lights with SW1 on is honest and accurate.

10. SPK_P/SPK_N explicitly noted as differential with neither side grounded — correct for a filterless class-D BTL output. Never ground one leg.

11. The checklist item "LED_DATA and I2S routed away from electrode nets" is the right instinct (it is incomplete — see the NT1 finding — but it is not wrong).

12. Using PWM + EasyDMA for WS2812 rather than I2S is the correct choice here, precisely because I2S is already committed to U14. 16 LEDs x 24 bits x 2 bytes = 768 bytes of sequence RAM, and 16 MHz PWM gives 62.5 ns resolution against a 1.25 us bit period. That works.

---

## Lens 1 — power, batteries, charging, grounding (sections 1-4 + NT1), with the wearer-current path treated as the top severity class. Datasheet facts verified where cited: ADS1299 SBAS499C (text extracted locally), LM27762 (TI), MCP73831/2 (Microchip), BQ2407x (TI), nRF52840 (Nordic). Items I could not verify are marked needs-datasheet, not guessed.

### [blocker] No galvanic isolation between the USB/mains side and the wearer's electrodes — the only interlock is firmware

**Nets:** J1.GND, J1.SHIELD, U1.GND, GND_MAIN, NT1.1, NT1.2, GND_EEG, AVSS_N2V5, U10.AVSS, U10.VREFN, J16.1, J17.1, U10.IN1P-IN8P, U8.PGOOD

**Problem:** Trace the path with USB plugged in: J1.GND and J1.SHIELD -> GND_MAIN -> NT1.2/NT1.1 -> GND_EEG -> U6.GND -> AVSS_N2V5 -> U10.AVSS/VREFN. The wearer's left earlobe (J16.1 -> R24 -> U10.SRB1), right earlobe (J17.1 -> R26 -> BIASOUT) and all eight scalp sites (U10.IN1P..IN8P) are referenced to that same node. SBAS499C section 7.1 footnote 2 confirms the input pins are internally diode-clamped to AVDD/AVSS, so every electrode has a real DC path to the rails. There is therefore an unbroken conductive path from a mains-derived USB adapter's secondary, through its Y-capacitor, into both earlobes and the scalp. A non-medical USB supply is permitted ~250 uA touch current under IEC 62368/60950 and a cheap or faulty one can be well above that. U1 is an ESD diode array; it provides no isolation. The only thing stopping this today is checklist item 'Firmware blocks readings while PGOOD shows USB present' — which blocks *readings*, not *current*, and depends on U8.PGOOD, a pin on a chip in the MAIN domain that is unpowered if the MAIN cell is absent or U7/Q2 has tripped. So the interlock can fail silent while the hazard is live.

**Fix:** Make 'worn' and 'charging' mutually exclusive in hardware, not firmware. Cheapest credible option for a term project: put the charge contacts on a dock/cradle so the crown is physically off the head to charge (pogo pads or a magnetic connector on the inside surface, no USB socket reachable while worn). Second option: a mechanical interlock on SW1 or a lid that covers J1 only when the headband is unclipped. Third, if USB must stay reachable: charge only from a battery bank or a 2xMOPP medical-grade adapter, and write that into the build and the ethics submission as a use restriction with a physical label, not a firmware note. Independently: derive the 'USB present' interlock from something in the EEG domain that cannot be unpowered by a MAIN-side fault (e.g. a divider off VBUS into an nRF AIN, or U3.STAT), and make firmware fail-closed — refuse to acquire unless it can positively prove USB is absent. Add this to section 10 as a hard requirement.

**Confidence:** certain

### [blocker] Buffered electrode variant puts the +/-2.5 V rails on the islands with no series resistance to the skin, and R16-R23 have no values anywhere

**Nets:** E_AF7_PINS/E_AF8_PINS/E_TP9_PINS/E_TP10_PINS/E_FZ_PINS/E_O1_PINS/E_O2_PINS, U19-U25.IN+/V+/V-, AVDD_P2V5, AVSS_N2V5, R16-R23, R30-R36, R26, D3-D10

**Problem:** Two separate problems in the same net group. (a) In the active/buffered build, AVDD_P2V5 and AVSS_N2V5 are routed out to U19-U25.V+/V- which sit at the electrode islands, and the signal path from the skin is: 7 pogo pins (P1-P7) -> E_AF7_PINS -> U19.IN+ directly. There is NO series element between the pogo pins and the buffer input; R16-R23 are on the *output* side (E_CH1 -> R16 -> IN1P). A shorted buffer, a solder bridge between V+/V- and IN+, or a cracked part puts +/-2.5 V on the scalp with essentially zero current limit. The passive build is safer by accident, only because R30-R36 are 0R and R16-R23 then do the limiting. (b) R16-R23 have no value stated anywhere in the netlist. They are the sole current-limiting element between the ADS1299's internal clamp diodes and eight scalp sites, and the designer clearly knows this rule because R26 is specified >=270k for exactly this reason on the BIAS path. Numbers: at 47k a rail fault gives 2.5/47k = 53 uA into the scalp; to get under the 10 uA normal-condition figure you need >=250k, and 250k contributes sqrt(4kTR) = 64 nV/rtHz, about 470 nVrms over 0.5-50 Hz, which would dominate the ADS1299's own ~1 uVpp input-referred noise by ~3x. That tradeoff has to be made explicitly, not left blank.

**Fix:** (a) Move the series protection resistor to the electrode side of the buffer: put R16-R23 (or a second set) between E_xx_PINS and U19-U25.IN+, so the resistor is between skin and silicon in BOTH build variants. Or drop the buffered variant — it is DNP, it doubles the part count, and as drawn it is the less safe of the two. (b) Pick R16-R23 explicitly and write the number in the netlist. Recommended: 47k, plus POPULATE D3-D10 (see separate finding) so the clamp, not the resistor, absorbs faults, and document worst-case fault current (53 uA) with its fault tree in the ethics submission. (c) Firmware constraint that belongs here: the ADS1299 lead-off current sources include 6 uA and 24 uA settings — 24 uA exceeds the 10 uA figure on its own. Restrict firmware to the 6 nA or 24 nA DC settings, or AC lead-off, and say so in the design notes.

**Confidence:** certain

### [error] MCP73831 STAT drives to ~5 V on charge complete, straight into an nRF52840 GPIO

**Nets:** CHG_STAT_EEG, U3.STAT, U3.VDD, VBUS, R6, D1, U11.<GPIO CHG_EEG>

**Problem:** CHG_STAT_EEG = U3.STAT + R6.1 (R6 -> D1 anode, D1 cathode -> GND_EEG) + U11.<GPIO CHG_EEG>. Microchip DS20001984H and Microchip support confirm the MCP73831 STAT pin is TRI-STATE, not open-drain: charging = low (sinks), charge complete = HIGH (sources, referenced to VDD), standby = Hi-Z. U3.VDD is VBUS. So when the EEG cell finishes charging, STAT drives the net — and the nRF52840 GPIO tied to it — to roughly 5 V. nRF52840 absolute maximum on a GPIO is VDD+0.3 = 3.6 V. This will damage or degrade the MCU, and it is the one GPIO in the design with no protection, while the MAIN-side equivalent got a diode. Second, unrelated bug in the same net: because D1 is wired STAT -> R6 -> D1 -> GND_EEG, D1 lights when STAT is HIGH, i.e. on charge COMPLETE, whereas D2 on the MAIN side lights while CHARGING. The two chargers signal oppositely.

**Fix:** Substitute MCP73832 for U3 (same package and pinout; STAT is open-drain, low = charging, Hi-Z otherwise), rewire the LED as 3V3_MCU -> R6 -> D1 -> STAT, and enable the nRF internal pull-up on that GPIO. That also makes D1 and D2 mean the same thing. If you must keep the MCP73831, add a divider (e.g. 100k from STAT to the GPIO, 220k GPIO to GND_EEG) or a series 100k plus a clamp, and confirm the part marking on the actual reel — 73831 and 73832 differ only here and are easy to mis-order.

**Confidence:** certain

### [error] U6 LM27762 is not a complete circuit: CPOUT missing, one enable pin instead of two, and zero feedback resistors — so +/-2.5 V is not actually set anywhere

**Nets:** U6.VIN, U6.EN(+/-), U6.C1+, U6.C1-, U6.CPOUT, U6.OUT+, U6.OUT-, U6.FB+, U6.FB-, U6.PGOOD, U6.GND, C7, C8, C9, AVDD_P2V5, AVSS_N2V5, U10.AVSS, U10.DGND

**Problem:** The netlist punts on U6 with [verify], but the gaps are structural, not cosmetic. LM27762 (TI, DSS package, 12-pin WSON) pinout is VIN, C1-, C1+, PGOOD, EN+, EN-, CPOUT, OUT+, FB+, GND, FB-, OUT-. Against that: (1) CPOUT is absent from the netlist entirely; it needs its own 4.7 uF reservoir cap to GND and the part will not work without it. (2) There are TWO enables, EN+ and EN-, not the single 'U6.EN [verify]' shown on VBAT_EEG. (3) PGOOD is absent. (4) FB+ needs a divider between OUT+ and GND and FB- needs a divider between OUT- and GND, and both 'must not be left unconnected' per TI — the netlist says 'feedback resistors per datasheet' with no designators, no values, and no nets, meaning four resistors do not exist in the BOM and +/-2.5 V is currently undefined. That is not a value-check, it is ~6 missing BOM lines and a footprint change. (5) This is also a destruction risk, not just an accuracy one: SBAS499C 7.1 gives AVSS-to-DGND absolute max as -3 V (min) and AVDD-to-AVSS as 5.5 V. At +/-2.5 V you have only 500 mV of margin on both, so a wrong or open FB resistor takes the ADS1299 past absolute max. (6) 'U6.GND/PGND [verify]' resolves to: there is no separate PGND, just GND plus the thermal pad.

**Fix:** Resolve all of it before layout, because it changes the footprint and the BOM: add CPOUT + 4.7 uF to GND_EEG; C9 flying cap = 1 uF; C7/C8 = 2.2 uF each (C8 returns to GND, not to OUT+); tie EN+ and EN- both to VBAT_EEG (confirm the EN absolute max allows VIN); PGOOD either to a GPIO with a pull-up or leave NC per datasheet; and add four FB resistors with designators and 1% values computed for exactly +2.50 V and -2.50 V, then re-check both against the 5.5 V and -3 V absolute maxima with resistor tolerance stacked. Also note LM27762 is +/-250 mA max and switches at 2 MHz typical with ~390 uA operating current — see the sequencing and always-on findings.

**Confidence:** certain

### [error] U6 and at least four other parts cannot be hand-built with an iron — this is a package/architecture change, and it has to happen before layout

**Nets:** U6 (all), U8, U9, U15, U16, U12, AVDD_P2V5, AVSS_N2V5

**Problem:** You confirmed iron only, no hot air and no hotplate, on a couple-of-months timeline. The Lens 1 parts that block that: U6 LM27762 is WSON-12 with a thermal pad (TI offers only the DSS package — verified) and has no iron-solderable alternative; U8, if it is a BQ2407x as the pin set (IN/OUT/BAT/ISET/ILIM/TMR/TS/CE/SYSOFF/PGOOD/CHG/EN1/EN2/VSS) strongly implies, is VQFN-16 with a thermal pad; U9 as a MAX1704x-class gauge is TDFN-8; U15 as a DRV2605L is DSBGA-9; U16 as a LIS2DH12-class accel is LGA-12. U10 (TQFP-64, 0.5 mm) is hard but genuinely iron-doable with flux and drag soldering. Also relevant: this is a flex assembly — a hotplate would not have saved you anyway once the other side is populated, and hot air lifts neighbours, so respecifying packages really is the fix rather than a technique workaround.

**Fix:** Decide this now, not after routing, because every option changes footprints. (1) The highest-leverage single change: drop bipolar operation and delete U6 entirely. SBAS499C section 11.2 supports unipolar (AVDD +5 V / AVSS 0 V, DVDD +3.3 V) as a first-class configuration; you lose input common-mode range below 0 V, which the BIAS drive already keeps you away from, and you gain: no LM27762, no CPOUT/EN/PGOOD/4 FB resistors, no -3 V absolute-max cliff, no 2 MHz charge pump in the clean analog domain, and no WSON. The 5 V comes from a boost in SOT-23-6 (MCP16251 / TPS61070 class) which you can hand-solder. (2) If bipolar must stay: build it discretely from iron-friendly parts — a charge-pump inverter in SOT-23-5/SOIC-8 (TPS60403, LM2776, ICL7660S) into a negative LDO, plus a positive LDO. More parts, more flex area. (3) For U8/U9/U15/U16 specifically, respec to leaded equivalents where one exists (pick a SOIC-8 flash for U12 while you are in there), or accept partial PCBA — send the flex out populated for the QFN/WSON/LGA parts only and hand-finish the rest, which is realistic on a two-month clock but means the BOM/CPL must be right first time and many houses will not run bare flex without a stiffened carrier. Whichever you pick, freeze it before the electrode-island and bend-zone layout, because a package change on a flex is not a rework.

**Confidence:** likely

### [error] EEG supply sequencing: DVDD comes up long before AVDD/AVSS, and RESET/PWDN are pulled HIGH at power-up in direct violation of SBAS499C 11.1

**Nets:** VBAT_EEG, SW1.A_ON, U4.EN, U5.EN, U6.EN, DVDD_ADS, AVDD_P2V5, AVSS_N2V5, R27, R28, U10.RESET, U10.PWDN, U10.CLKSEL, C16

**Problem:** SW1.A_ON feeds U4.IN/EN, U5.IN/EN and U6.VIN/EN simultaneously, so nothing is sequenced. U4 and U5 are LDOs and settle in microseconds-to-milliseconds. U6 is a 2 MHz charge pump that must charge C7, C8, its own CPOUT cap, and — through AVSS_N2V5 — the ADS1299's 100 uF C16 on VCAP1, into a part rated for only +/-250 mA. So DVDD_ADS and 3V3_MCU are fully up while AVDD_P2V5/AVSS_N2V5 are still near zero, for a long time. During that window U11 is alive on 3V3_MCU and can drive SCLK/DIN/CS into U10, forward-biasing its internal ESD structures into unpowered analog rails. On top of that, SBAS499C 11.1 is explicit: 'Before device power up, all digital and analog inputs must be low. At the time of power up, keep all of these signals low until the power supplies have stabilized.' The netlist does the opposite — R27 pulls RESET high to DVDD_ADS, R28 pulls PWDN high to DVDD_ADS (PWDN is active low, so high = device running), and CLKSEL is high. Three digital inputs are high the instant DVDD appears, before the analog rails exist.

**Fix:** Change R27 and R28 to pull-DOWNS to GND_EEG (>=10k) so U10 comes up held in reset and powered down, and have firmware drive PWDN then RESET high after the rails are good — nRF GPIOs are hi-Z at reset, so the pull resistor decides the power-up state and right now it decides wrong. Then sequence properly: take U5.EN and U6.EN off VBAT_EEG and bring them to nRF GPIOs with pull-downs, so firmware can bring up U6 first, wait for LM27762 PGOOD (which is why you should connect it), then U5/DVDD, then release PWDN/RESET, then wait tPOR (18 tCLK) or until VCAP1 > 1.1 V, whichever is longer, before the reset pulse. That one change fixes the sequencing, gives you a real analog-domain power-down for battery life, and removes the reason to keep U5/U6 always-on.

**Confidence:** certain

### [error] CHG_STAT_MAIN sits at ~1.4 V when idle — the D2/R15 reasoning is wrong and the GPIO reads an indeterminate level

**Nets:** CHG_STAT_MAIN, U8.CHG, D2, R15, 3V3_MCU, U11.<GPIO CHG_MAIN>, PGOOD_MAIN, U8.PGOOD

**Problem:** The note says 'D2.anode -> R15 -> 3V3_MCU, so the GPIO never sees > 3.3 V'. The 3.3 V ceiling claim is right, but the circuit does not work as a logic input. U8.CHG is open-drain. When it is NOT charging the pin is open, and the only thing pulling CHG_STAT_MAIN up is the path through D2 and R15 — so the node settles at 3.3 V minus D2's forward drop, i.e. roughly 1.3-1.5 V for a red LED. nRF52840 VIH(min) is 0.7 x VDD = 2.31 V, so the GPIO sits in the indeterminate band indefinitely: the reading is garbage and the input buffer draws crossbar current the whole time. Separately, there is no series resistor between U8.CHG and the GPIO, so this depends entirely on CHG being open-drain and never push-pull; if U8 is damaged, the GPIO sees VBUS. Same exposure on U8.PGOOD.

**Fix:** Enable the nRF internal pull-up on the CHG_MAIN GPIO — it pulls the node to a clean 3.3 V when CHG is open (and the LED then has no voltage across it, so it stays off), giving correct logic in both states. The netlist already specifies an internal pull-up for PGOOD and BTN and just omitted it here; add it to the netlist text so it does not get lost. Add a series 10k between U8.CHG and the GPIO and between U8.PGOOD and its GPIO, and confirm from the BQ2407x datasheet that both are open-drain rather than push-pull. If you want a charge light with the crown switched off, the netlist's own suggestion is right: run D2/R15 from VSYS_MAIN_PRE and read CHG separately.

**Confidence:** certain

### [error] U11.VBUS is not connected anywhere, but USB_DP/USB_DN run from J1 into the EEG-domain MCU

**Nets:** USB_DP, USB_DN, J1.D+, J1.D-, U1.I/O1, U1.I/O2, U1.GND, U11.D+, U11.D-, U11.VBUS (missing), VBUS, GND_MAIN, GND_EEG, NT1

**Problem:** USB_DP/USB_DN carry J1.D+/D- and U1.I/O1-2 to U11.D+/D-, but there is no U11.VBUS entry in any section. Nordic is explicit that the USB peripheral needs a dedicated internal regulator fed from the VBUS pin and that 'both VBUS and either VDDH or VDD supplies are required for USB peripheral operation' — with VBUS unconnected, USB will never enumerate, so the data pins as drawn do nothing. Nordic equally says 'grounding the VBUS pin is recommended when not using the USB interface'. Meanwhile the pins are still there as an unbiased, unprotected route from the connector into EEG-domain silicon: U1 clamps D+/D- to GND_MAIN while U11's internal diodes clamp the same nets to GND_EEG, so a cable ESD strike gets clamped into both grounds at once and drives the full discharge through NT1.

**Fix:** Decide whether you actually want USB device mode. If no (you have SWD on J18 and BLE): tie U11.VBUS to GND_EEG and delete U11.D+/D- from USB_DP/USB_DN entirely — J1's data pins then go only to U1 and R1/R2, which removes a whole ESD and leakage aperture from the clean domain. If yes: connect U11.VBUS to VBUS with the 4.7 uF decoupling Nordic specifies, and accept that you have then deliberately created a power connection from the MAIN-referenced USB input into the EEG domain — which makes the finding-1 interlock non-negotiable. Either way, move U1's ground reference to match the domain of the silicon it is protecting rather than straddling both.

**Confidence:** certain

### [error] The entire EEG charge current returns through NT1, and a cracked NT1 on flex reroutes it through the I2C lines and U11's USB pins

**Nets:** U3.VDD, U3.VSS, VBUS, F1, CELL_EEG_NEG, Q1.S1/S2, GND_EEG, NT1.1, NT1.2, GND_MAIN, J1.GND, R37, R38, I2C_SDA, I2C_SCL

**Problem:** U3.VDD is on VBUS (from J1 via F1) and U3.VSS is on GND_EEG. So the EEG charge return path is: cell- (CELL_EEG_NEG) -> Q1.S1/D/S2 -> GND_EEG -> NT1 -> GND_MAIN -> J1.GND -> USB source. Up to the full MCP73831 charge current (500 mA max) crosses NT1, which is a net-tie symbol — it carries no current rating in the schematic and will become whatever copper the layout happens to give it, on a flex. Two consequences. (a) NT1 must be sized for that current and kept out of every bend zone; a net tie drawn as a thin strip will be the weak link. (b) The non-obvious one: a flex crack is the expected failure mode of this product, and if NT1 opens, the EEG charge current does not stop — it looks for the next path between the domains, which is the I2C pull-ups (R37/R38 to 3V3_MCU into U9/U15), U11's D+/D- clamps, and U17.VLED. Those parts become the charge return and die, possibly with the crown on someone's head.

**Fix:** Give NT1 real geometry in the layout rules: >=2 mm wide, short, on a stiffened area, never in a bend zone, and place it at the ADS1299 AVSS/analog star rather than near the LEDs. Better: run the EEG charge return as its own dedicated trace from the GND_EEG star point to J1.GND rather than through NT1 and the plane — you can do this without compromising anything, because charging and acquiring are already mutually exclusive (finding 1), so this path's noise does not matter, only its current rating does. Add 'NT1 copper >= X mm wide, outside bend zones' to the section 10 checklist, and add a note that no single-point failure of NT1 may create an alternate return through a signal net.

**Confidence:** certain

### [error] U9 fuel gauge VDD is on the switched rail, so it loses its learned state at every power cycle — and the CELL/VDD pin pair may not exist

**Nets:** U9.CELL, U9.VDD, VBAT_MAIN_RAW, VSYS_MAIN, SW1.B_ON, I2C_SDA, I2C_SCL, U9.GND

**Problem:** U9.CELL is on VBAT_MAIN_RAW (unswitched, correct) but U9.VDD is on VSYS_MAIN (switched via SW1.B_ON). A ModelGauge-class gauge is meant to be permanently powered from the cell; it builds its state-of-charge estimate over hours. Cycling its supply every time SW1 opens means it cold-starts from the open-circuit voltage each power-up and the reported SoC will be wrong for a long time after every switch-on — which for a wearable that gets switched on and off constantly means the gauge is close to useless. Separately, the netlist lists both U9.CELL and U9.VDD as pins. A MAX17048/17043 has no VDD pin at all — it is powered from CELL. So either the part is not what the 0x36 address implies, or one of these pins is invented.

**Fix:** Move U9.VDD to VBAT_MAIN_RAW so the gauge is permanently powered (its quiescent current is tens of uA, which is the intended design point), and confirm the actual part number against the BOM — if it is a MAX1704x, delete U9.VDD from the netlist because the pin does not exist. Then check that the part tolerates SDA/SCL sitting at 0 V while it is powered and the EEG domain is off, which MAX1704x does. Note the knock-on: with the gauge always powered, its I2C lines are always alive on the MAIN side while the pull-ups are on 3V3_MCU — see the cross-domain I2C finding.

**Confidence:** likely

### [error] U17.VLED takes MAIN-battery LED current but U17.GND is on GND_EEG — pulsed current returns through the clean ground

**Nets:** U17.VLED, U17.GND, U17.VDD, VSYS_MAIN, GND_EEG, 1V8_PPG, U18.OUT, NT1

**Problem:** Section 9: 'U17.VLED -> VSYS_MAIN [verify]' and 'U17.GND -> GND_EEG'. Section 4 confirms U17.GND under GND_EEG. So the PPG's LED drive current — tens of mA, pulsed hard, high di/dt, which is the single noisiest thing in the optical front end — is sourced from the MAIN battery and returned through GND_EEG, then through NT1 to GND_MAIN. That injects exactly the kind of current the domain split exists to prevent, right into the plane under the ADS1299, and it does it in bursts synchronous with nothing. It is DNP today but it is drawn wrong and will be built eventually.

**Fix:** Keep U17 entirely inside one domain. Source U17.VLED from the EEG side (VBAT_EEG, or 3V3_MCU if the LED forward voltage allows) so its drive current returns to GND_EEG locally and never crosses NT1, and keep U17.VDD on 1V8_PPG from U18 as drawn. If the LED needs more headroom than VBAT_EEG gives at end of charge, move the whole PPG to the MAIN domain including its ground and level-shift the I2C — do not split it. Also resolve the [verify] on the VLED pin name while you are there.

**Confidence:** certain

### [error] Two uncoordinated chargers on one VBUS, and the MCP73831 has no input current limit to back off with

**Nets:** VBUS, U3.VDD, U3.PROG, R5, U8.IN, U8.EN1, U8.EN2, U8.ILIM, R12, U8.ISET, R11, U8.TMR, R13, F1, R1, R2

**Problem:** VBUS feeds U3.VDD and U8.IN in parallel. U8, as a BQ2407x, has real input current limiting (EN1/EN2/ILIM). U3 has none at all — an MCP73831 simply draws whatever its PROG-set charge current demands and does not know U8 exists. So the total input current is U3's charge current plus U8's limit, with nothing enforcing a ceiling. Against a 500 mA host or a Type-C source at default, VBUS droops, U3 has no mechanism to reduce demand, and you get collapse-retry oscillation across both chargers. Two more things are undefined here: R5 (U3.PROG) has no value, so the EEG charge current is unset, and U8.EN1/EN2 are left as '[verify]' — per the BQ2407x datasheet EN1 = EN2 = VSS is USB100 mode, i.e. a 100 mA input limit AND a termination threshold cut to one third, which would give absurd charge times if it ends up as the default by accident. R11 (ISET) also has no value and the datasheet window is 590 ohm to 8.9k.

**Fix:** Budget the input current explicitly and write the numbers into the netlist. Set R5 so U3 delivers no more than ~150 mA (also see the thermal finding — the MCP73831 is a linear charger in a SOT-23 on a flex), set U8's EN1/EN2 with explicit resistors to ILIM mode and size R12 so U3 + U8 together stay inside the worst-case source you will actually use, and put R11 inside the 590 ohm-8.9k window for the MAIN cell's C-rate. Give R13 (TMR) a value in the datasheet's 18k-72k window or leave TMR unconnected for defaults — a random value is undefined. Also size F1 for the summed input current; nothing else limits total draw, since R1/R2 advertise a sink and a Type-C source will happily offer 3 A.

**Confidence:** likely

### [error] MCP73831 has no power path: with SW1 on and USB in, the load sits in parallel with the cell and defeats charge termination

**Nets:** VBAT_EEG_RAW, U3.VBAT, J2.+, SW1.A_COM, VBAT_EEG, U4.IN, U5.IN, U6.VIN, U8.OUT, VSYS_MAIN_PRE

**Problem:** U3.VBAT, J2.+ and SW1.A_COM are all the same net, VBAT_EEG_RAW. The MCP73831 terminates charge by watching the current out of VBAT fall below a PROG-derived threshold — it cannot distinguish cell current from load current. With the crown switched on while charging, the EEG domain's load current (U4 + U5 + U6 + nRF + e-ink refresh bursts) flows through that same node, so termination is misdetected: it either never latches and float-charges the cell indefinitely, or false-terminates early on a transient. Contrast U8, which is a genuine power-path part with a separate OUT — the two domains have structurally different charging behaviour and only one of them is correct. This is also why the EEG side has no equivalent of VSYS_MAIN_PRE.

**Fix:** Simplest and consistent with finding 1: make charging and use exclusive, and state in the design notes that the crown must be switched off to charge (then termination is clean and this problem disappears). If you want charge-while-on for the EEG side, you need a power-path part with a separate SYS output on that domain too — which also gives you an EEG-side equivalent of VSYS_MAIN_PRE for a charge indicator that works with SW1 off. Do not just add a series diode; the drop costs you cell capacity at the low end where U6 already has dropout trouble.

**Confidence:** certain

### [error] No thermal sensing on the EEG cell at all, and U8.TS with a fixed 10k disables it on the MAIN cell

**Nets:** U8.TS, R14, GND_MAIN, U3 (no TS pin), R5, VBAT_EEG_RAW, J2, J3

**Problem:** Both cells are Li-ion pouches inside a headpiece and both charge from the same USB session. U8.TS is drawn as 'R14 (10k NTC or fixed 10k) -> GND_MAIN [verify]'. Per the BQ2407x documentation, TS shorted to ground puts the part in the TS-hot region and stops charging, so a bare low resistance is a fault state; a fixed 10k will read as a permanent ~25 C, which permits charging but silently disables thermal protection. And U3 (MCP73831) has no TS pin whatsoever, so the EEG cell has no thermal cutoff under any circumstances. Add the linear-charger dissipation: at 500 mA and a 3.6 V cell, U3 burns (5 - 3.6) x 0.5 = 0.7 W in a SOT-23 on polyimide with no copper to spread into, next to a battery, inside an enclosure.

**Fix:** Fit a real 10k NTC bonded to each cell, not a fixed resistor. For U8, use the two-resistor TS network from the BQ2407x datasheet (the second resistor is missing from the BOM) and confirm the hot/cold window brackets a sane range. For the EEG cell, since MCP73831 has no TS input, add an NTC into a divider on a spare nRF AIN and have firmware refuse to charge (and warn) above a threshold — or move U3 to a charger that has a TS pin, which also lets you fix the STAT problem in the same substitution. Independently, cut U3's charge current via R5 so the SOT-23 is not dissipating 0.7 W against a battery, and add a copper area / thermal relief note for U3 and U8 in the layout rules.

**Confidence:** likely

### [error] The GROUNDS-section comment 'U10.DGND (joined to AVSS side)' will destroy U10 if anyone follows it literally

**Nets:** U10.DGND, GND_EEG, AVSS_N2V5, DVDD_ADS

**Problem:** Section 4 lists U10.DGND under GND_EEG — which is correct, DGND must be 0 V in bipolar operation, and SBAS499C Figure 78 confirms it. But the parenthetical reads 'joined to AVSS side per datasheet - bipolar mode: DGND is 0 V'. The placement and the comment contradict each other, and 'joined to AVSS side' is the reading a builder or a future you is most likely to act on. If DGND is tied to AVSS_N2V5, then DVDD - DGND becomes 3.3 - (-2.5) = 5.8 V against an absolute maximum of 3.9 V (SBAS499C 7.1), and every SPI line from U11 sits 2.5 V above the part's digital ground. U10 is destroyed on first power-up, and it is a TQFP-64 you hand-soldered.

**Fix:** Delete the parenthetical and replace it with something unambiguous: 'U10.DGND -> GND_EEG (0 V). DGND is NOT AVSS. DVDD-DGND abs max 3.9 V; AVSS-DGND abs max -3 V.' Keep the net membership exactly as it is. This is a five-second edit that removes the worst single documentation hazard in the file.

**Confidence:** certain

### [error] Four ADS1299 supply/decoupling and mode-pin items resolved against SBAS499C — several are outright missing

**Nets:** U10.VCAP3, C18, U10.VREFP, C20, C21, U10.CLKSEL, DVDD_ADS, U10.GPIO1-4, TP1-TP4, U10.RESV1, U10.IN5P-IN8P, AVDD_P2V5, D3-D10

**Problem:** Resolving the [verify] tags from the actual pin table: (1) VCAP3 needs 'a parallel combination of 1-uF and 0.1-uF capacitors to AVSS' — the netlist has only C18 (1 uF). The 0.1 uF is missing from the BOM. VCAP1 = 100 uF, VCAP2 = 1 uF, VCAP4 = 1 uF, all to AVSS, are all correct as drawn. (2) VREFP needs 'a minimum 10-uF capacitor to VREFN' — C20/C21 have no values stated; if they are both 0.1 uF the internal reference will be noisy and slow. (3) CLKSEL is a two-state mode pin and the datasheet says to set mode pins 'high to DVDD or low to DGND through >=10-kOhm resistors' — the netlist hard-ties U10.CLKSEL to DVDD_ADS with no resistor. (4) U10.GPIO1..4 go to TP1..TP4 only, i.e. they float; the pin table says 'Connect to DGND with a >=10-kOhm resistor if unused' and section 10 warns 'Do not float unused digital inputs because excessive power-supply leakage current might result'. (5) U10.RESV1's [verify] resolves to 'Reserved for future use, connect directly to DGND'. (6) The datasheet also says 'Connect unused analog inputs directly to AVDD' — with the optional islands DNP, IN5P/IN6P/IN7P are fed only through unpopulated R34-R36 and IN8P only a test pad, so four analog inputs float on the first build.

**Fix:** Add a 0.1 uF in parallel with C18 on VCAP3; set C20 >= 10 uF with C21 = 0.1 uF; put a 10k between U10.CLKSEL and DVDD_ADS; add 10k pull-downs from GPIO1-4 to GND_EEG (keep the test pads); tie U10.RESV1 directly to GND_EEG and delete its [verify]; and add DNP 0R links from IN5P-IN8P to AVDD_P2V5 so the unpopulated channels are not floating on the first build (or power those channels down in the register map and document that as the mitigation). Also populate D3-D10 rather than leaving them DNP — the ADS1299's own ESD rating is only +/-1000 V HBM, and seven pogo pins dragged through hair on every don/doff is the highest-energy ESD aperture on the whole product.

**Confidence:** certain

### [risk] SW1 DPDT: uncontrolled inrush on both poles, and one switch body carrying both cells' positives

**Nets:** SW1.A_COM, SW1.A_ON, SW1.B_COM, SW1.B_ON, VBAT_EEG, VSYS_MAIN, VSYS_MAIN_PRE, C4, C12, C13, C63-C78, C79-C82, C85, C86, GND_MAIN

**Problem:** SW1.B_ON closes into C12/C13 plus C63-C78 (sixteen LED decoupling caps), C79-C82, C85/C86 and U14's bulk — likely tens of uF with nothing but ESR limiting the current, so the contacts see tens of amps for microseconds every time the crown is switched on. That arcs and eventually welds a small slide switch, and dumps a large di/dt into GND_MAIN. SW1.A has the same problem into C4 plus U4/U5/U6 input caps. Separately, the two poles are two cells' positive terminals a fraction of a millimetre apart inside one plastic body: sweat, salt or a cracked housing on a head-worn device shorts VBAT_EEG to VSYS_MAIN, one cell charges the other with no current limit, and the only protection is the DW01A overcurrent at roughly 3 A. Finally, DPDT poles do not make simultaneously — during the few ms of skew, whichever domain comes up first drives signals into an unpowered domain (3V3_MCU pull-ups R37/R38 into unpowered U9/U15, LED_DATA_3V3 into an unpowered U13.A).

**Fix:** Stop passing cell current through the mechanical switch. Use SW1 only as a logic-level signal that gates two P-FET (or load-switch IC) high-side switches, one per domain, each with a gate RC for soft start. That kills the inrush, kills the weld risk, puts real creepage between the two cells, lets you sequence EEG-before-MAIN or vice versa deliberately, and lets firmware do a controlled shutdown. Cheap, iron-solderable (SOT-23 FETs), and it solves three findings at once. If you keep the DPDT, at minimum specify its contact rating against measured inrush, and have firmware hold LED_DATA_3V3 and the I2C lines low/hi-Z until it has confirmed the MAIN rail is up.

**Confidence:** certain

### [risk] No fuse or PTC on either cell — the DW01A trip current will fuse a flex trace first

**Nets:** J2, J3, CELL_EEG_NEG, CELL_MAIN_NEG, Q1, Q2, R4, R10, U2.CS, U7.CS, GND_EEG, GND_MAIN, F1

**Problem:** F1 protects VBUS only. Neither cell has any series protection element other than the DW01A/FS8205A overcurrent, which trips on the voltage across the FET pair's RDS(on) against the DW01A's fixed CS threshold. With an FS8205A at roughly 25 mOhm per FET, that puts the trip point in the region of 3 A — needs confirming against your specific DW01A variant and FS8205A RDS(on), but it is unambiguously many times the real load. Note that R4/R10 are not sense resistors; they are CS protection/filter resistors and do not set the threshold, so you cannot tune it. On a flex with traces sized for a few hundred mA, 3 A will vaporise copper inside a head-worn assembly before the protection IC does anything.

**Fix:** Add a small resettable PTC or a fast fuse in series with each cell, sized just above the real peak load per domain (MAIN needs headroom for 16 WS2812s plus amp peaks — measure it; EEG is small). Then separately verify that every trace carrying cell current on the flex is wide enough to survive the DW01A trip current for the trip delay, so the protection IC is always the first thing to act rather than the copper. Add both to the section 10 checklist. Also specify R10's value in the netlist — R4 is annotated 2k and R10 is not, and they should match.

**Confidence:** likely

### [risk] J18.VCC back-feeds 3V3_MCU into the EEG cell when SW1 is off

**Nets:** J18.VCC, 3V3_MCU, U4.OUT, U4.IN, VBAT_EEG, SW1.A_ON, VBAT_EEG_RAW

**Problem:** J18.VCC (Tag-Connect VTref) is on 3V3_MCU. If a debug probe is configured to supply target power rather than just sense it — which is the default on several common programmers — plugging it in with SW1 off drives 3V3_MCU backwards into U4.OUT, through U4's internal body diode to U4.IN = VBAT_EEG, through SW1's open contact leakage or around it, and into the cell. Even where the path is weak it back-powers the nRF, the flash, the e-ink and the I2C pull-ups from the debugger, which makes 'is the crown on?' ambiguous during bring-up and can put charge into a cell that the protection circuit is not expecting.

**Fix:** Treat VTref as sense-only: put a 1k in series with J18.VCC, or a Schottky oriented so current can only flow out to the probe. Then configure the probe explicitly for external target power. Worth doing before bring-up rather than after you spend an evening debugging a rail that is on when it should not be.

**Confidence:** likely

### [risk] Cross-domain I2C: 3V3_MCU pull-ups back-power the MAIN domain when it is down, and every low bit's return current crosses NT1

**Nets:** I2C_SDA, I2C_SCL, R37, R38, 3V3_MCU, U9.SDA/SCL, U15.SDA/SCL, VSYS_MAIN, GND_MAIN, NT1, U13.A, LED_DATA_3V3, I2S_BCLK, I2S_LRCK, I2S_SDOUT

**Problem:** R37/R38 pull I2C_SDA/SCL to 3V3_MCU (EEG domain) but the bus reaches U9 and U15, which are powered from the MAIN domain. Two consequences. (a) When MAIN is down and EEG is up — MAIN cell removed, U7/Q2 tripped on over-discharge, or just the SW1 pole skew — the pull-ups drive current into U9's and U15's I/O ESD diodes and up into VSYS_MAIN, partially powering U13, U14, U15 and the LED string off the EEG battery. GND_MAIN is still a valid node through NT1, so this is a real bias, not a floating one: expect LEDs glowing, and audio or haptic pops on somebody's head, from a rail that is supposed to be dead. (b) In normal operation, whenever a MAIN-side device holds SDA or SCL low, the pull-up current flows 3V3_MCU -> R37 -> device -> GND_MAIN -> NT1 -> GND_EEG. At 4.7k that is ~700 uA per line switching at bus rate, injected into the clean ground the ADS1299 measures microvolts against. The netlist's 'signals that cross domains reference their ground through NT1' is a description of the problem, not a solution.

**Fix:** (a) Put a bus switch or an I2C isolator on the segment that goes to the MAIN devices, enabled only when firmware has confirmed VSYS_MAIN is up — or, if you accept the cost, move U9 and U15 onto a second TWIM with its own pull-ups referenced to VSYS_MAIN, which fixes both halves at once. At minimum, add series resistors on SDA/SCL at the domain crossing to limit the backfeed current, and give firmware a positive 'MAIN alive' check before it addresses 0x36 or 0x5A. (b) For the noise half: keep all MAIN-side I2C traffic, LED refreshes and I2S activity inside blanking windows between ADS1299 conversions, place NT1 immediately adjacent to where these signals cross so the return loop area is small, and add series termination at each driver. Put the blanking rule in the firmware notes now, because it constrains the acquisition loop design.

**Confidence:** certain

### [risk] VBAT_EEG_SENSE: no divider values, no fault clamp, and SAADC source impedance vs acquisition time unaddressed

**Nets:** VBAT_EEG_SENSE, R7, R8, C10, VBAT_EEG, U11.<AIN VBAT_EEG_SENSE>, GND_EEG, U6.VIN

**Problem:** R7/R8/C10 have no values anywhere, so the divider ratio is undefined. Three things have to be true at once and none is currently pinned down. (a) Range: a 1S cell reaches 4.2 V (a little more at charger float tolerance) while the nRF52840's absolute maximum on an analog pin is VDD+0.3 = 3.6 V, so you need at least ~1.4:1 and want more headroom — 2:1 puts full charge at 2.1 V, which sits comfortably inside the 1/4 or 1/6 gain settings against the internal 0.6 V reference. (b) Drain: this divider is across the switched rail continuously. At 10k/10k it burns 210 uA, which is a meaningful fraction of your idle budget on a small cell; at 1M/1M it is ~2 uA. (c) Source impedance: 1M/1M gives 500k source, which needs the SAADC acquisition time set to 40 us or the readings come back low — a classic and very confusing bring-up bug. Separately there is no clamp, so if R8 is misstuffed or opens, the AIN pin sees the full cell voltage above absolute maximum.

**Fix:** Specify R7 = R8 = 1M (2:1, ~2 uA), C10 = 100 nF, set SAADC gain 1/4 or 1/6 and TACQ = 40 us, and write all of that into the netlist so firmware and hardware agree. Add a series 10k between the divider tap and the AIN pin so a divider fault is current-limited into the pin's internal clamp rather than driving it hard. Also decide and document the low-battery behaviour now: LM27762 needs VIN >= 2.7 V, so the EEG analog front end browns out before the MCU does, which produces bad data rather than a clean shutdown — have firmware stop acquiring and flag it below about 3.3 V rather than silently recording garbage.

**Confidence:** certain

### [risk] With the MAIN cell absent or tripped and USB connected, VSYS_MAIN sits near 5 V into every MAIN-domain part

**Nets:** U8.OUT, U8.BAT, VSYS_MAIN_PRE, VSYS_MAIN, SW1.B_ON, U9.VDD, U13.VCC, D14-D29.VDD, U14.VDD, U15.VDD, U17.VLED, C79, C12, C13

**Problem:** U8.OUT is a power-path output: with USB present and no battery on U8.BAT, OUT regulates from IN, so VSYS_MAIN_PRE comes up at roughly 4.4-5 V instead of a cell's 3.0-4.2 V. Close SW1.B and VSYS_MAIN puts that on U9.VDD, U13.VCC, D14-D29.VDD, U14.VDD, U15.VDD and U17.VLED simultaneously. WS2812-class LEDs are fine at 5 V, but several plausible choices for U14 and U15 have absolute maxima at 5.5 V or operating maxima near 5.2 V, so the whole MAIN domain runs at or near its limit in a configuration that will absolutely happen during bring-up (you will power the board from USB with no battery fitted — everyone does). This is also the worst safety case, because with no MAIN cell the crown's ground is hard-wired to the USB supply.

**Fix:** Check U9, U13, U14 and U15 absolute maxima against ~5.25 V worst case from the actual BOM part numbers, and where any part is marginal either change it or clamp VSYS_MAIN. Confirm from the BQ2407x datasheet what OUT regulates to with no battery present. Then add an explicit line to the build notes: bring-up with USB and no MAIN cell is a supported case, or it is not — and if not, say so before someone does it. Related: no bulk capacitance is called out on VSYS_MAIN for the real load steps. Sixteen WS2812s going to full white is a ~600 mA step; through cell ESR plus 50 mOhm of FETs plus switch and flex resistance that is well over 100 mV of rail sag and the same current through Q2 and the ground traces. Add >=100 uF low-ESR local to the LED cluster and specify C79's value.

**Confidence:** needs-datasheet

### [risk] U13's pin set is incomplete and the rail it runs on is not 5 V — the 'LED_DATA_5V' naming hides a real problem

**Nets:** U13.VCC, U13.GND, U13.A, U13.Y, U13./OE (missing), LED_DATA_3V3, LED_DATA_5V, VSYS_MAIN, R39, D14.DIN

**Problem:** U13 appears in the netlist with only VCC, GND, A and Y. If it is a single-supply buffer (74xx1G125, the usual WS2812 trick) it also has an /OE pin that must be tied low, and /OE is absent from the netlist entirely — the part will sit hi-Z and the LEDs will do nothing, or worse, float. If instead it is a dual-supply translator (74LVC1T45) then VCCA, VCCB and DIR are all missing and 'VCC' is meaningless. Separately, the net name LED_DATA_5V and the description '3V3 -> 5 V' are wrong: U13.VCC is VSYS_MAIN, which is 3.0 V on a depleted cell and ~5 V only when USB is present. So the shifter's output swing tracks a rail that moves by 2 V. If the BOM part is a 74AHCT1G125, the T variant is specified for 4.5-5.5 V and is out of spec for most of the battery's discharge curve.

**Fix:** Resolve the part from the BOM, add the missing pins to the netlist explicitly (/OE -> GND_MAIN for a 1G125), and pick a variant rated 2-5.5 V — 74LVC1G125 or 74AHC1G125, not AHCT. Rename the net to LED_DATA_VSYS so nobody designs against a 5 V assumption that does not exist. Then check the WS2812 data threshold at the top of the range: at VDD = 5 V the LEDs want VIH >= 0.7 x 5 = 3.5 V, which the shifter gives you and a bare 3.3 V GPIO would not — so the shifter is genuinely needed, just not for the reason the net name says.

**Confidence:** needs-datasheet

### [note] Documentation and BOM inconsistencies that will cause build errors even though the intent is clear

**Nets:** Q1_DRAIN_EEG, Q1.D, Q2, R4, R10, DW01A_CS_EEG, U2.CS, U7.CS, U8.TMR, R13, U6.GND

**Problem:** Small things, but each one is a chance for the build to go wrong. (1) Q1_DRAIN_EEG is a net with exactly one member, Q1.D, and there is no equivalent net on the MAIN side. On an FS8205A the two drains are connected internally on the die and most packages bring out no D pin at all — so either the symbol has a pin the part does not have, or this is a single-node net that ERC will flag. Either way it is inconsistent between the two otherwise-identical chains. (2) R4 is annotated '2k to DW01A CS' but R10 has no value, and the EEG side has a named net DW01A_CS_EEG while MAIN has none — the two protection circuits should read identically so a reviewer can diff them. (3) The netlist itself flags that the BOM row says 'ITERM' where the pin is TMR; on a BQ2407x termination current is a fixed fraction of ISET and is not separately settable, so the ITERM row is spurious and should be deleted rather than renamed. (4) 'U6 internal nets (flying caps, feedback)' with no designators means those parts are not in the BOM at all (see the U6 finding). (5) Section 4's U6.GND/PGND [verify] resolves to GND only, plus the thermal pad.

**Fix:** Fix the EEG/MAIN asymmetries so the two protection chains are literally diffable: add DW01A_CS_MAIN as a named net, give R10 the same 2k annotation, and either delete Q1_DRAIN_EEG or add the matching Q2 net, depending on what the symbol actually has. Delete the ITERM BOM row. Then do one pass reconciling the netlist against the BOM before ordering — several of the findings above add parts (CPOUT cap, four FB resistors, 0.1 uF on VCAP3, GPIO pull-downs, CLKSEL resistor, series resistors on status GPIOs, NTCs, PTCs), and on a two-month timeline a second parts order is the thing most likely to cost you the deadline.

**Confidence:** certain

### What is right
Genuinely correct — do not churn these:

1. DW01A + FS8205A topology is right on BOTH domains and consistent between them. Cell- (CELL_EEG_NEG / CELL_MAIN_NEG) -> Q1.S1 / Q2.S1; pack- (GND_EEG / GND_MAIN) -> Q1.S2 / Q2.S2; U2.GND / U7.GND at cell-, not pack-; OD -> G1 (the FET whose source sits at cell-) and OC -> G2 (source at pack-). That is the canonical arrangement. R3/R9 = 100 R to VCC with C1/C11 across VCC-cell- is correct, and R4 = 2k into CS is correct. The FET pair is low-side and sits in BOTH the charge and discharge paths, so overcharge protection can actually interrupt charging — a lot of designs get this wrong.

2. Both chargers take VBAT/BAT from the cell+ side, so both cells charge with SW1 off. Correct and intended.

3. VBAT_EEG_SENSE divider is fed from VBAT_EEG (switched), not VBAT_EEG_RAW, so it does not drain the cell when the crown is off. Right instinct.

4. U9.CELL on the unswitched VBAT_MAIN_RAW is the right instinct for a fuel gauge (see finding on U9.VDD though).

5. Separate LDOs for 3V3_MCU (U4) and DVDD_ADS (U5) off the same cell, rather than one shared 3V3, is the right call — it keeps nRF TX bursts and e-ink refresh current out of the ADS1299 digital supply.

6. ADS1299 VCAP1=100 uF, VCAP2/3/4=1 uF all returning to AVSS_N2V5 is exactly per the SBAS499C pin table. VREFN on AVSS_N2V5 and C20/C21 returning to VREFN/AVSS is correct for bipolar. DGND on GND_EEG (0 V) is correct — the placement is right, only the comment next to it is dangerous.

7. AVDD1/AVSS1 star-connected to AVDD/AVSS matches the datasheet's explicit instruction ("star connect AVDD1 to the AVDD pins and AVSS1 to the AVSS pins").

8. R26 >= 270k in series with BIASOUT to J17 is a deliberate, correct patient-current limit (~9 uA at 2.5 V compliance, under the 10 uA IEC 60601-1 DC patient-auxiliary figure). The reasoning is sound — it just was not applied to R16-R23.

9. R1/R2 = 5.1k from CC1/CC2 to GND_MAIN is the correct Type-C sink advertisement.

10. U8.CE and U8.SYSOFF to GND_MAIN are consistent with a BQ2407x (active-low CE = charge enabled; SYSOFF low = battery connected to OUT).

11. Differential speaker with neither SPK_P nor SPK_N grounded is correct for a class-D BTL output.

12. The netlist's own note that D2 cannot light with SW1 off is correct, and the suggested fix direction (power the indicator from VSYS_MAIN_PRE) is right.

13. Using U8.PGOOD to block acquisition while USB is present is the right idea. It is just not sufficient as the only mechanism — see finding 1.

---

## Lens 4 — wearer safety, EMC, mechanical, and build practicality. Netlist read in full (502 lines). LM27762 and ADS1299 claims below are verified against the local datasheet dumps (lm27762.txt = SNVSAF7C Oct 2025; ads1299.txt = SBAS499C Jan 2017) and are marked "certain". Part numbers for U1, U4, U5, U8, U9, U12, U13, U14, U15, U16, J5 and the LED type are NOT in the netlist, so anything depending on them is marked needs-datasheet/UNVERIFIED rather than guessed. Build-practicality advice assumes what you told me: you have an iron AND hot air/a hotplate, and the deadline is this term (~2 months).

### [blocker] A firmware interlock cannot make charging-while-worn safe — the hazard is current, not sampling, and series resistors do not limit it

**Nets:** J1.VBUS, J1.GND, J1.SHIELD, GND_MAIN, NT1.1/NT1.2, GND_EEG, PGOOD_MAIN (U8.PGOOD), BIAS_OUT/BIAS_ELECTRODE (R26, J17.1), REF_ELECTRODE/SRB1 (R24, J16.1), AVDD_P2V5, AVSS_N2V5

**Problem:** Trace the path: J1.GND and J1.SHIELD -> GND_MAIN -> NT1 -> GND_EEG. The wearer is then tied to GND_EEG three ways: U10.BIASOUT actively servos the right earlobe (J17) to GND_EEG-referenced mid-supply through R26; SRB1 ties the left earlobe (J16) through R24; and AVDD_P2V5/AVSS_N2V5 reach every scalp island through the ADS1299's input clamp diodes (datasheet Abs Max note 2: "Input pins are diode-clamped to the power-supply rails") and R16-R23. All of that is live whenever the rails are up, entirely independent of whether the ADC is converting. So checklist item "Firmware blocks readings while PGOOD shows USB present" stops the *measurement* and does nothing about the *current*. Worse, a typical 2-pin (unearthed) mains USB adapter behaves as a mains-frequency current source through its Y-capacitance: 2.2 nF at 50 Hz is ~1.4 MΩ of source impedance, so ~150 µA is available and adding 270 kΩ in series changes it by ~16%. Series resistance limits fault *voltages*, not leakage *current sources*. The electrodes are the wearer's lowest-impedance contact to that node, and one of them is on each earlobe, so the return path is across the head. Secondary: the interlock also fails in the unsafe direction. U8.PGOOD is open-drain-low-means-USB-present with an internal pull-up at U11, so a broken PGOOD trace, a dead U8, or an open NT1 (PGOOD is a MAIN-domain signal read by an EEG-domain MCU) all read as "no USB — safe to record". And with only 9 µA of bias drive available through R26, the bias amp cannot cancel 150 µA of injected common mode anyway: the recording would be railed, which your own history already shows happening (README: railing seen at 923 and 1159 µV).

**Fix:** Make it geometric, not electronic, and it costs nothing: place J1 so the electrode harness connector physically blocks access to it — you cannot plug in the charger without first unplugging the electrodes. A hinged cover interlocked with the harness works too. Then add, in order of value: (1) a hard build rule that the crown is charged only from a battery power bank, never a mains adapter — a power bank has no mains reference at all, which removes the entire leakage path for about £15, and store the charge cable with the power bank so the rule enforces itself; (2) if mains charging is unavoidable for the show, put a commercial USB isolator (ADuM3160-class) in the cable, not on the PCB; (3) keep the firmware check, but treat it as a data-quality gate, not a safety measure, and say so in the write-up; (4) route U6.PGOOD (currently unconnected, see separate finding) to hold U10.PWDN low so the analogue front end cannot come up on bad rails. Write the interlock reasoning into the report — a university safety review will ask exactly this question and "the firmware checks PGOOD" is not an answer that survives it.

**Confidence:** certain

### [blocker] The ear-clip guard conductors put bare GND_EEG at both earlobes with no current limit at all

**Nets:** J16.1, J16.2, J17.1, J17.2, GND_EEG, BIAS_ELECTRODE, REF_ELECTRODE

**Problem:** Line 254 puts J16.2 and J17.2 (described as "ear clip guards") on GND_EEG. That means each ear-clip cable carries a second conductor at board ground potential all the way to the clip, at the earlobe, millimetres from skin and inside a spring-loaded metal clip that is repeatedly opened and closed. Every bit of protection in the design — R26's 270 kΩ, R24, the series resistors — sits on the *signal* conductor. The guard bypasses all of it. A single chafed insulation or a solder whisker inside either clip connects that earlobe directly to GND_EEG through zero ohms; two such faults, or one fault plus the normal BIAS/SRB1 connection on the other side, is an unlimited-impedance path across the head. This is the one place in the design where a single mechanical failure in the most-flexed, most-handled part produces an unlimited current path into the wearer, and it is also the hardest fault to notice because the device keeps working.

**Fix:** Do not take a ground conductor into the clip. Either (a) use single-conductor leads and drop the guard entirely — at ~30 cm with a twisted return this costs you very little; or (b) use a coaxial/shielded lead, bond the shield only at the board end, cut it back 20-30 mm short of the clip and seal the cut under heat-shrink so no shield copper can reach the clip body. If you keep a guard conductor terminated at the board only, still put >=100 kΩ in series with it at the board end so even a shield-to-signal fault inside the cable stays current-limited. Then verify by measurement, not inspection: with the crown powered and the clips in saline, measure the current from each clip contact to GND_EEG with a µA meter, and separately short the guard to the clip contact deliberately and confirm the current stays under 50 µA. Update line 254 so J16.2/J17.2 are explicitly not GND_EEG.

**Confidence:** certain

### [blocker] Unprotected digital test pads and the Tag-Connect footprint are potential skin contacts on a scalp-facing board

**Nets:** TP1-TP6 (U10.GPIO1..4, UART_TX, UART_RX), U10.CLK, SRB2, R23.1, D29.DOUT, J18.VCC/J18.GND/SWDIO/SWCLK/nRESET

**Problem:** The netlist scatters exposed copper with no series impedance and no stated board side: U10.GPIO1..4 -> TP1..TP4 (line 331), UART_TX/RX -> TP5/TP6 (455-456), U10.CLK -> test pad (330), SRB2 -> test pad (308), R23.1 -> test pad (381), D29.DOUT -> test pad (433), plus the J18 Tag-Connect pads including J18.VCC = 3V3_MCU (132). U10.GPIO1-4 are DVDD-referenced push-pull digital outputs; their driver impedance is a few hundred ohms, so a GPIO test pad against damp skin or sweaty hair delivers milliamps — three orders of magnitude more than anything else in the design, and it bypasses the entire electrode protection scheme. J18.VCC is worse: it is a 3.3 V rail on an exposed pad, current-limited only by U4. Nowhere does the netlist or the checklist say which side of the board any of this is on, and on a headpiece the default assumption has to be that both sides can touch a wearer or their hair.

**Fix:** Add an explicit rule to the checklist alongside "no vias/components in bend zones": every test pad, the J18 Tag-Connect footprint and every via tented on the wearer-facing side; all debug copper on the outward face only, and covered by the shell or a coverlay in the final assembly. Put 1 kΩ in series with TP1-TP6 (they are debug-only, so the resistor costs you nothing and turns a milliamp path into a microamp one). Delete the SRB2 and U10.CLK test pads unless you actually plan to probe them — SRB2 in particular should be tied to AVSS or left floating per the datasheet (line 3754: "Tie SRB1 and SRB2 directly to AVSS or leave them floating if unused"), not brought out as bare copper on a head-mounted board. Conformal-coat or coverlay the whole wearer-facing side except the pogo tips.

**Confidence:** certain

### [blocker] R16-R23 and R24 have no value anywhere in the netlist — the electrode current limit is undefined

**Nets:** R16-R23 (E_CH1_IN..E_CH8_IN into U10.IN1P..IN8P), R24 (REF_ELECTRODE -> SRB1), R26, R30-R36

**Problem:** You asked specifically about R24, so: no, the netlist does not specify it, and it does not specify R16-R23 either. Every other resistor that matters for safety or protection is annotated inline — R3/R9 "100 R to DW01A VCC", R4/R10 "2k to DW01A CS", R26 ">=270k current limit" — so this is an oversight, not a deferral to the BOM. The consequence is that the single most important number in the whole design (what limits current from a board rail into eight scalp electrodes and the reference earlobe) is whatever whoever stuffs the board happens to grab, and 0R is a plausible wrong answer because R30-R36 in the adjacent island section *are* specified as 0R jumpers. R24 is the more dangerous of the two, because SRB1 is routed internally to all eight inverting inputs (MISC1 SRB1 bit, datasheet line 3658) so it is the common node for the whole array, and it goes to an earlobe.

**Fix:** Specify R16-R23 = R24 = 100 kΩ 1% (0402 or 0603), in the netlist *and* the BOM, with a "do not substitute 0R" note. The reasoning, so you can defend it: worst credible single fault puts ~5 V on a rail, and 5 V / 100 k = 50 µA, which is the single-fault-condition figure the medical standards use for a patient-auxiliary current; 47 k gives 106 µA and 10 k gives 500 mA-scale... 500 µA, both too high. The noise cost is small: 100 kΩ contributes 0.25 µVrms over 1-40 Hz, against ~0.8 µVrms from a 1 MΩ dry electrode's own source impedance and the ADS1299's own <1 µVrms — so the electrode, not the resistor, still dominates. TI also notes the value has a floor set by medical-electronics standards (datasheet line 4276), which is consistent. Then check one interaction before you commit: with C34-C41 fitted differentially (see the separate finding), the SRB1 node sees 8 caps in parallel through a single R24, so its pole is 8x lower than each channel's. With 1 nF caps and R24 = 100 k that is ~200 Hz against ~1.6 kHz per channel — acceptable at 40 Hz but worth the ten minutes with a calculator. Consider splitting R26 into two 150 k in series as well, so no single solder bridge can defeat the bias limit.

**Confidence:** certain

### [error] D3-D10 are drawn on the wrong side of the series resistor, and being DNP is the wrong default for exposed scalp electrodes

**Nets:** D3-D10, R16-R23, E_AF7_PINS/E_AF8_PINS/E_TP9_PINS/E_TP10_PINS, U10.IN1P..IN8P, AVDD_P2V5, AVSS_N2V5

**Problem:** Two problems in line 320-321. First, placement: "Optional ESD (DNP): D3-D10 on each electrode line before series R" puts the clamp on the *electrode* side of R16-R23. A TVS or diode array there clamps the electrode node to whatever rails it references, which creates a diode path from those rails to the wearer's scalp that bypasses the series resistor entirely. A leaky or failed-short diode, or an AVDD excursion from a U6 fault, then reaches skin with no limit. In defibrillation-protection and biopotential front ends the resistor always comes first and the clamp sits on the IC side of it. Second, DNP: the ADS1299 is rated only ±1000 V HBM (datasheet section 7.2), and this design presents 28-49 spring pins and two metal clips as bare user-touchable copper, in a gallery, on people who have just walked across carpet and pulled off a hat. A single discharge into a pogo island goes through nothing but a resistor of unspecified value into a £20 part.

**Fix:** Redraw as: electrode/island -> R16-R23 (placed physically at the island or connector end) -> D3-D10 -> U10.INxP, with the diodes clamping to AVDD_P2V5 and AVSS_N2V5 (the rails the ADS1299's own internal clamps reference), not to GND_EEG. Fit them at first build — move them out of the DNP list. Choose low-leakage, low-capacitance parts (<1 pA leakage, <1 pF) and check the leakage spec explicitly: a nanoamp of diode leakage into a 1 MΩ dry electrode is a millivolt of drift. Keep the segment between the electrode and the resistor short and route no rail copper anywhere near it, since that short stretch is the only part not behind the limit. UNVERIFIED: no part number is given for D3-D10, so I cannot check leakage or clamp voltage — pick the part, then confirm both.

**Confidence:** certain

### [error] NT1 carries the entire EEG charge current — the one tie meant to be quiet is a power return

**Nets:** NT1.1, NT1.2, GND_EEG, GND_MAIN, U3.VSS, U3.VBAT, VBAT_EEG_RAW, CELL_EEG_NEG, Q1.S2, J1.GND

**Problem:** U3 charges the EEG cell from VBUS, but its return is GND_EEG (line 250: "U3.VSS" in GND_EEG) while the source's negative is J1.GND = GND_MAIN. Follow the loop: VBUS -> U3.VDD -> U3.VBAT -> VBAT_EEG_RAW -> J2.+ -> cell -> J2.- -> CELL_EEG_NEG -> Q1 -> GND_EEG -> NT1 -> GND_MAIN -> J1.GND. The whole EEG charge current, hundreds of milliamps, flows through NT1 and through whatever GND_EEG copper lies between U3.VSS and the tie. NT1 is described as the single clean-domain reference point, and the electrodes reference GND_EEG through SRB1 and BIASOUT; putting a charge current in it defeats its purpose. There is a second-order failure too: if NT1 opens (a 0402 net tie on or near a rigid-flex boundary is a plausible crack site), the EEG charge current has to find another return, and the only other paths across the split are the signal lines — I2C, I2S, LED_DATA_3V3, USB_DP/DN, PGOOD — so it would flow through the ESD clamps of U9, U13, U14 and U15. That kills parts and puts uncontrolled potentials on the board that feeds the electrodes.

**Fix:** Define NT1 as a real star point at the geometry level, not just as a net name: place it at the junction of the two pack negatives and J1.GND, and route U3.VSS to it on its own dedicated trace that shares no copper with the ADS1299 or electrode ground region. Make it a wide short copper bridge or a pair of parallel 0R jumpers, not a single 0402, and put it on rigid board, never on flex or across a bend. Add it to the checklist: "NT1 on rigid copper; U3.VSS returns to NT1 directly; no AFE ground copper in the charge return path." Then verify on the first board by measuring the millivolt drop between the ADS1299's DGND pin and NT1 while charging at full current — if you can see it on a scope, the layout is wrong.

**Confidence:** certain

### [error] U6 (LM27762) is incompletely and partly wrongly specified: one enable pin missing, CP reservoir cap missing, PGOOD missing, wrong pin names

**Nets:** U6.VIN, U6.EN+, U6.EN-, U6.OUT+, U6.OUT-, U6.CP, U6.FB+, U6.FB-, U6.GND, U6 thermal pad, U6.PGOOD, AVDD_P2V5, AVSS_N2V5, C9

**Problem:** Checked line by line against SNVSAF7C (local copy, Table 4-1 at lm27762.txt line 133). (a) Line 110 gives "U6.VIN, U6.EN [verify]" — there is no EN pin. There are two: EN+ (pin 12, positive LDO) and EN- (pin 8, charge pump and negative LDO). As drawn, one half of the device is never enabled. (b) Lines 143/151 use VOUT+ / VOUT-; the pins are OUT+ (11) and OUT- (6). (c) The CP pin (5, "Negative unregulated output voltage") and its reservoir capacitor CCP are absent from the netlist entirely. The datasheet's own design example specifies CCP = 4.7 µF (lm27762.txt line 676) and the output-resistance equation depends on its ESR. Without it the negative rail simply does not work. Line 159-161 lists only C9 across C1+/C1-. (d) PGOOD (pin 1) is not in the netlist; the datasheet says "Connect to ground if not used" — and here you should absolutely use it. (e) Line 250 says "U6.GND/PGND [verify]" — there is no PGND; there is GND (4) plus a Thermal Pad that is a ground connection and is marked "DO NOT leave unconnected". (f) The FB+ / FB- dividers (four resistors) have no reference designators, so they are at real risk of being missing from the BOM; FB pins are marked "DO NOT leave unconnected". For ±2.5 V: OUT+ = 1.2 x (R1+R2)/R2 with R2 >= 50 kΩ, so e.g. R2 = 100 k, R1 = 108 k; OUT- = -1.22 x (R3+R4)/R4 with R4 >= 50 kΩ, so R4 = 100 k, R3 = 105 k. Use 1% parts — these resistors set the voltage on the wearer's electrode clamps.

**Fix:** Add to VBAT_EEG: U6.EN+ and U6.EN- (both, abs max is VIN so tying both to VBAT_EEG is legal). Rename to OUT+/OUT-. Add a CP net with a 4.7 µF X7R to GND_EEG. Add U6 thermal pad to GND_EEG explicitly as a required connection, not a [verify]. Give the four divider resistors designators, put them on the BOM at 1%, and state the target voltages next to them. And use PGOOD productively: pull it up to DVDD_ADS and feed it to U10.PWDN (through a small FET or diode-OR with the MCU's ADS_PWDN) so the front end is held off in hardware whenever either rail is bad — that is a real hardware interlock, unlike the firmware one, and it costs two parts.

**Confidence:** certain

### [error] Single fault in U6 can exceed the ADS1299's absolute maximum and push a battery rail at the electrodes — nothing clamps the analogue rails

**Nets:** AVDD_P2V5, AVSS_N2V5, GND_EEG, U6.OUT+, U6.OUT-, U6.VIN, U10.AVDD, U10.AVSS, U10.DGND, U10.PWDN, R16-R23

**Problem:** You asked directly what happens if the LM27762 fails and puts a rail on an electrode. Two-stage answer. First the part: if U6's positive pass element shorts VIN to OUT+, AVDD_P2V5 becomes VBAT_EEG (up to 4.2 V, or ~5 V with a shorted U3 pass device, see the input-current finding) while the negative side may still be regulating at -2.5 V. AVDD to AVSS then reaches 6.7-7.5 V against an absolute maximum of 5.5 V (ads1299.txt line 408) — U10 is destroyed, and its input clamp diodes are exactly what fails in an unpredictable state. Second the wearer: while that is happening, the input clamps pull each electrode node toward the failed rail through R16-R23. With R specified at 100 k and 5 V on the rail that is 50 µA per channel, which is tolerable; with R unspecified, or with one R shorted by solder, the limit is only the skin impedance, and a sweaty or gel-wetted scalp site can be 5-10 kΩ, giving hundreds of microamps to a milliamp. There is also a narrower related exposure: AVSS to DGND has an absolute maximum of -3 V (same table) and you are running -2.5 V, so only 500 mV of margin against any negative overshoot from the charge pump at startup or during a load step.

**Fix:** Clamp the rails, which fixes the AVSS margin problem at the same time: a 2.7-3.0 V zener or low-capacitance TVS from AVDD_P2V5 to GND_EEG and from GND_EEG to AVSS_N2V5 (cathode to GND_EEG on the negative one). Two parts, and they make it impossible for a U6 failure to put more than ~3 V on the front end or on the electrode clamps. Add a small PPTC or 100-200 mA fuse in series with U6.VIN so a shorted pass element opens the path rather than sustaining the fault indefinitely. Use U6.PGOOD to hold U10.PWDN low as described above. On bring-up, verify both rails and the ripple *before* U10 is ever fitted (see the bring-up finding) — it is the expensive part and the one with the 5.5 V ceiling. Also check the startup sequence on a scope for negative overshoot on AVSS_N2V5 before DVDD is up.

**Confidence:** certain

### [error] Two independent cells make cross-domain back-powering a normal operating condition, not a fault

**Nets:** I2C_SDA, I2C_SCL (R37, R38, U9.SDA/SCL, U15.SDA/SCL, U16.SDA/SCL), LED_DATA_3V3 (U13.A), I2S_BCLK/LRCK/SDOUT, AMP_SD, HAPTIC_EN, 3V3_MCU, VSYS_MAIN

**Problem:** Two separate cells with separate protection means one domain routinely dies while the other is alive — the MAIN cell will always go flat first, because it carries 16 LEDs and an audio amp. When Q2 trips on over-discharge, VSYS_MAIN falls to zero while 3V3_MCU is still up. Then: R37 and R38 pull I2C_SDA/I2C_SCL to 3V3_MCU and feed continuous current into the unpowered ESD clamps of U9 and U15 (line 417-418 puts both MAIN-domain devices on the same bus as the EEG-domain U16); U11 drives LED_DATA_3V3 into an unpowered U13.A; and U11 drives I2S_BCLK/LRCK/SDOUT and AMP_SD into an unpowered U14. That is a latch-up and part-damage mechanism, and it drains the surviving cell through the dead one's clamps. The reverse case is smaller but real: if the EEG cell dies first, U13.A floats with VSYS_MAIN present and the LED chain will do something random. Nothing in the netlist addresses either case.

**Fix:** Put 1 kΩ in series with every line that crosses the split at the driving end — I2C_SDA, I2C_SCL, LED_DATA_3V3, I2S_BCLK, I2S_LRCK, I2S_SDOUT, AMP_SD, HAPTIC_EN. That bounds clamp current to a few milliamps and, as a bonus, slows the edges, which helps the EEG (see the EMC ranking). Move the I2C pull-ups for the MAIN-domain devices onto VSYS_MAIN, or better, put U9 and U15 on a second TWIM instance with their own pull-ups so the EEG-domain bus is not held up into dead silicon. Add a 100 kΩ pull-down on U13.A. Have firmware tri-state all MAIN-crossing outputs when the fuel gauge or a VSYS sense says MAIN is down — and give yourself a VSYS_MAIN divider to an AIN pin so you can actually tell, since right now the only indication is U9 over the very bus that is the problem.

**Confidence:** certain

### [error] USB D+/D- crosses the ground split into U11 — the fastest signal on the board returns through NT1, and ESD into the connector lands in the EEG domain

**Nets:** USB_DP, USB_DN, J1.D+, J1.D-, U1.I/O1, U1.I/O2, U11.D+, U11.D-, NT1, GND_MAIN, GND_EEG

**Problem:** Lines 32-40 route USB_DP/USB_DN from J1 (whose GND and SHIELD are GND_MAIN) to U11.D+/D- (referenced to GND_EEG), with U1's clamps referenced to GND_MAIN. Two consequences. Normal operation: a 12 Mbit/s differential pair whose return current has to travel through NT1, giving it the largest loop area of anything on the board, and it is active precisely when the LEDs are at full brightness on the power-path rail. ESD: a strike on the USB connector is clamped by U1 into GND_MAIN, but the residual continues down D+/D- into U11's pins, which are referenced to GND_EEG — so the whole difference appears across NT1 and is applied to the MCU that shares a ground with the electrode reference. It also gives the wearer a reason to plug the cable in while wearing the crown, which is the hazard in the first finding.

**Fix:** Drop USB data. You program through J18 (SWD) and you move data over BLE, which the software side already does and has verified on hardware. Leave the J1 D+/D- pads and U1's I/O pins as no-connects (or keep U1 purely as a VBUS clamp), and mark J1 "charge only" in the netlist and on the silkscreen. That deletes a 12 Mbit/s cross-domain pair, deletes an ESD path into the EEG domain, and removes the incentive to connect USB while the crown is on someone's head — three problems for zero parts. If you genuinely need USB device mode later, it needs the connector, U1 and U11 all on the same ground reference, which is a different board.

**Confidence:** certain

### [error] C34-C41 are drawn to ground (against TI's explicit guidance) and are DNP, leaving no anti-alias or EMI-rectification defence in a very hostile enclosure

**Nets:** C34-C41, U10.IN1P..IN8P, SRB1, R16-R23, AVSS_N2V5

**Problem:** Line 319: "Optional RC (DNP): C34-C41 from each INxP to AVSS/GND per TI ref". The datasheet says the opposite, in as many words: "the filter is advised to be formed by using a differential capacitor CFilt that shunts the inputs rather than individual RC filters whose capacitors shunt to ground. The differential capacitor configuration significantly improves common-mode rejection because this approach removes dependence on component mismatch" (ads1299.txt line 4270-4273). Grounded caps make your 50 Hz CMRR depend on capacitor tolerance times electrode-impedance mismatch — on dry electrodes that mismatch is already 10:1, so this is the wrong knob to make worse. Separately, making them DNP removes the only low-pass in the analogue path, and the datasheet warns specifically about "aliasing around the first repetition of the digital decimation filter response at fMOD", which with your 2.048 MHz internal clock is 1.024 MHz (line 4274-4277). Sitting inside this enclosure are a WS2812 data line at 800 kHz, a class-D amplifier switching at a few hundred kHz, a 2 MHz charge pump on the clean rail, and a 2.4 GHz radio. Out-of-band energy that is not filtered gets rectified at the PGA input and comes back as low-frequency drift that tracks the aggressor's envelope — which is exactly the failure mode your recordings already show (railing at 923 and 1159 µV) and exactly why the software currently insists that LEDs and audio be quiet during a reading.

**Fix:** Fit them at first build, differentially: C34-C41 = 1 nF C0G/NP0 5% from each U10.INxP to the SRB1 net (which is the inverting input for every channel via the MISC1 SRB1 bit), not to AVSS or GND. Then, per the datasheet's follow-on advice, optionally add small common-mode caps 10-20x smaller — 100 pF from each INxP to GND_EEG and ~820 pF from SRB1 to GND_EEG — for high-frequency common-mode rejection. Use C0G, not X7R: X7R's voltage and temperature coefficients will inject their own low-frequency artefacts. Check the resulting poles against the reference-path loading noted in the R24 finding. TI's own reference circuit (Figure 74) uses 4.99 k with 4.7 nF differential, which is the same idea scaled for a lower series R.

**Confidence:** certain

### [error] Cell temperature protection is optional-by-typo and the EEG cell has none at all, in a device that charges against someone's hair

**Nets:** U8.TS, R14, GND_MAIN, U3.PROG, R5, VBAT_EEG_RAW, VBAT_MAIN_RAW, J2, J3

**Problem:** Line 201: "U8.TS -> R14 (10k NTC or fixed 10k) -> GND_MAIN [verify]". Those two options are not equivalent. A fixed 10 k tells the charger the pack is permanently at 25 °C, so it will charge at full current regardless of actual cell temperature — it converts the single most valuable safety feature on the part into a decoration. Meanwhile U3 (MCP73831-style) has no thermal sensing input at all, so the EEG cell has no temperature protection under any configuration. And the thermal situation is genuinely bad: a linear charger dissipates (VBUS - VBAT) x I, so 500 mA into a 3.7 V cell from 5 V is 0.65 W in a SOT-23-5 — the part will thermally fold back, and it will be hot, inside a fabric headpiece with no airflow. Li-ion charged above roughly 45 °C degrades quickly and loses margin against thermal runaway. Two cells, both charging, both inside the headpiece, near hair.

**Fix:** Fit a real 10 k NTC for U8.TS and bond it physically to the MAIN cell with thermal tape — not to the PCB, which tells you nothing. Verify the beta and the divider network against U8's datasheet (UNVERIFIED: U8's part number is not in the netlist, and the TS network differs between BQ2407x/BQ2517x families). For the EEG cell, reduce the problem rather than sense it: set R5 (PROG) for <=200 mA, which roughly halves U3's dissipation and is fine for a cell you charge overnight. Add a written charging procedure to the build notes — crown off the head, shell open or removed, on a hard non-flammable surface, not under fabric, not unattended — and design the exhibition schedule so charging happens between sessions rather than during them. If you want a cheap sanity check, U16 has a temperature sensor; it is not cell-bonded and is not protection, but a firmware warning is better than nothing.

**Confidence:** certain

### [error] No independent protection on either cell: DW01A + FS8205A is the only line of defence, so "DW01A fails to disconnect" has no answer

**Nets:** J2.+, J2.-, VBAT_EEG_RAW, CELL_EEG_NEG, Q1, U2, R4; J3.+, J3.-, VBAT_MAIN_RAW, CELL_MAIN_NEG, Q2, U7, R10; F1

**Problem:** You asked what happens if the DW01A fails to disconnect. As drawn: nothing stops it. F1 protects VBUS only; there is no fuse, PPTC or secondary protection anywhere on either cell. The existing protection is decent — R4/R10 = 2 k into CS is the standard arrangement, and with two FS8205A channels in series at roughly 25 mΩ each the DW01A's ~150 mV CS threshold gives an over-current trip near 3 A (UNVERIFIED: confirm RDS(on) at the actual gate drive and the DW01A's threshold from its datasheet, both of which vary by vendor on these commodity parts) — but it is a single electronic element with a welded-FET failure mode, and a pouch cell will happily deliver several amps into a short, in a headpiece, next to hair.

**Fix:** Two independent additions, neither electronic. (1) Use cells that carry their own integrated protection module on the tab, so the board-level DW01A becomes the second line rather than the only one — this is the single cheapest risk reduction available and costs you nothing but a different part number. (2) Put a PPTC (resettable polyfuse) in series with each cell's positive lead, sized to hold the real working current and trip well below the cell's short-circuit capability: roughly 1 A hold for the EEG cell, and for MAIN size it against the LED peak (see the SW1 finding) — measure that before choosing. A PPTC is a non-electronic element with an independent failure mode, which is the point. Also use polarised, latching connectors for J2/J3 and colour-code the leads: nothing in the design survives a reversed cell (DW01A VCC abs max is -0.3 V), and a 2-pin header is easy to fit backwards at 2 a.m.

**Confidence:** certain

### [error] A solid bottom-layer GND_EEG plane on flex contradicts the bend-zone rule — solid copper cracks

**Nets:** GND_EEG (flex bottom plane), E_CH1..E_CH8, E_*_PINS, LED_DATA_3V3, I2S_*

**Problem:** Line 248 specifies GND_EEG as the "bottom-layer plane of flex" and line 501 bans vias and components in bend zones. Those two rules collide: unbroken solid copper across a bend is one of the standard ways flex circuits fail. The copper is stiffer than the polyimide, so strain concentrates at the copper edge and the plane work-hardens and cracks — and when the ground plane under your electrode traces develops a hairline crack, you do not get a clean failure, you get an intermittent high-impedance reference that looks exactly like bad electrode contact. On a headpiece that is put on and taken off repeatedly by different wearers, this is a when, not an if.

**Fix:** Cross-hatch the GND_EEG copper in every bend zone (typically 50-70% coverage on a diagonal grid) and keep solid plane only in the flat regions. Specify rolled-annealed copper, not electrodeposited, for anything that flexes more than a handful of times. Route signals perpendicular to the bend axis, use curved traces rather than any corner, keep copper symmetric about the neutral axis, and set a minimum bend radius — 10x total thickness for a static bend, 20-100x for anything that moves in use. Use polyimide coverlay rather than LPI soldermask over bend areas, add teardrops at every pad, and bond a stiffener under every connector, solder joint and component region. Note the trade-off honestly in your report: hatching the plane in the bend reduces its shielding effectiveness there, so keep the electrode traces' bend crossings as short as possible and do not run LED_DATA or I2S across the same bend.

**Confidence:** certain

### [error] Pogo-pin islands on flex need local stiffeners — a spring pin applies continuous force to its solder joint

**Nets:** P1-P49, E_AF7_PINS, E_AF8_PINS, E_TP9_PINS, E_TP10_PINS, E_FZ_PINS, E_O1_PINS, E_O2_PINS, R30-R36

**Problem:** Each island is 7 pogo pins in parallel (P1-P7, P8-P14, P15-P21, P22-P28, plus P29-P49 on the optional islands), and the islands are on the flex. A spring-loaded pin is preloaded by design: it applies continuous axial force to its own solder joint for as long as the crown is worn, and a peak force every time it is put on. On a flexible substrate that force goes straight into the pad, and flex pads have no through-hole barrel and very little peel strength. The failure is a lifted pad or a cracked joint that reads as an intermittent electrode — the hardest fault class to diagnose in an EEG system, because it is indistinguishable from bad skin contact.

**Fix:** Bond an FR4 or thick-polyimide stiffener behind every island (rigid-flex if the budget allows, glued stiffener if not) so the pin force is taken by rigid material. Use pins with a flange or shoulder that bears on the stiffener rather than on the pad. Add anchor features to the pads and teardrops on the traces. While you are specifying the pins, check three things that matter to the wearer: tip geometry (rounded or crown, never needle — these go on a scalp), force per pin, and plating. On force: 7 pins x ~100 gf is ~0.7 kgf per island, so four islands is ~3 kgf of headband preload, which becomes painful and leaves marks in 20-45 minutes; your reading session is only about 70 s but the contact phase plus fitting means real wear time of several minutes per visitor. On plating: gold over nickel is fine electrically, but exposed nickel is a common contact allergen — specify gold thickness so nickel is not reachable. And write a cleaning protocol: these are shared between wearers in a gallery, and that is the first question an ethics reviewer asks.

**Confidence:** likely

### [error] FB1/FB2 are DNP with 0R fitted, leaving an unfiltered class-D output on long leads next to an EEG front end

**Nets:** SPK_P, SPK_N, FB1, FB2, U14.OUTP, U14.OUTN, J6.1, J6.2, J7

**Problem:** Lines 464 and 470: "FB1.1 (DNP - fit 0R if unused)" and the same for FB2. A class-D amplifier's output is a full-amplitude PWM square wave at a few hundred kilohertz, and here it drives a bone-conduction transducer through J6 on leads long enough to reach the side of the wearer's head — i.e. two efficient antennas radiating at the switching frequency, routed through the same headpiece as eight unshielded high-impedance electrode traces and two ear-clip cables. With the input RC caps also DNP (see that finding), there is nothing in the analogue path to stop that energy rectifying at the PGA. Fitting 0R in place of a ferrite is the worst of the options on offer.

**Fix:** Fit real parts, not 0R: a ferrite bead chosen for impedance at the switching frequency on each output, ideally with a small C0G cap to GND_MAIN after the bead to make an LC (check that your amplifier tolerates capacitive loading — many filterless class-Ds do, some do not). Twist the speaker pair and keep the twist all the way to the transducer. Route it on the opposite side of the crown from the electrode traces and cross them at right angles if you must cross. UNVERIFIED: U14's part number is not in the netlist, so I cannot confirm the switching frequency or whether it uses spread-spectrum modulation — find out, because the bead choice and the whole severity of this depend on it. Then measure: record the EEG noise floor with audio muted and with audio playing, and put both numbers in the report.

**Confidence:** likely

### [error] SW1 may be under-rated for LED inrush, and the LED rail is not 5 V despite the net name

**Nets:** SW1.B_COM, SW1.B_ON, VSYS_MAIN_PRE, VSYS_MAIN, U8.OUT, D14-D29.VDD, U13.VCC, LED_DATA_5V, R39

**Problem:** Two coupled problems around VSYS_MAIN. (a) SW1.B switches VSYS_MAIN_PRE to the LED chain, the audio amp and the haptic driver. Sixteen WS2812-class LEDs at full white is up to ~1 A steady with a larger switch-on surge into C63-C78; most small slide switches of the kind that fit a headpiece are rated 300 mA, and a switch that arcs on make will pit and become an intermittent power connection. (b) The net named LED_DATA_5V (line 430) is not 5 V. U13.VCC is VSYS_MAIN, which comes from U8.OUT — a power-path charger output, so it is ~4.4-5 V only while USB is connected and 3.0-4.2 V on battery. There is no boost converter anywhere in the netlist. WS2812B wants roughly 3.5 V minimum and its data threshold scales with VDD, so on a nearly flat cell the LEDs will misbehave, and the design's brightest, most reliable state is 'plugged into USB' — which is the state the wearer must never be in.

**Fix:** Rate SW1 at >=2 A with the measured inrush, or better: switch a logic-level enable with SW1 and pass the LED rail through a P-FET load switch with a slew-limited gate, which both fixes the rating and removes the surge. For the LED rail, pick one: use LEDs specified down to 3.0 V (some 2020-size and SK-series parts are, most WS2812B are not — check the actual part), or add a small boost to 5 V and accept a new switching aggressor (in which case put it as far from U10 as the board allows, and note it in the EMC ranking), or accept that brightness drops and dither the animation to hide it. Rename LED_DATA_5V to LED_DATA_VSYS so nobody assumes a 5 V rail exists. Also confirm U13 works across 3.0-5.0 V with a 3.3 V input: an AHCT-family part is out of spec below 4.5 V, and the netlist lists only VCC/GND/A/Y, implying a single-supply buffer rather than a dual-supply translator. UNVERIFIED — no part number given for U13 or for the LEDs.

**Confidence:** needs-datasheet

### [risk] EMC ranking: the two worst aggressors are mechanical, not electrical, and no filter will fix them

**Nets:** U15.EN/OUT+/OUT-/J8, U14.SD_MODE/OUTP/OUTN/J6, D14-D29 (VSYS_MAIN, LED_DATA_3V3, LED_DATA_5V, R39), J5 (EPD_*, 3V3_MCU), U11 radio, U6 (C9, CP), QSPI_*, I2C_*, NT1

**Problem:** You asked for a ranking by likely damage to the EEG signal. From worst down. (1) The haptic LRA (U15, J8). An LRA runs at 175-235 Hz and its entire purpose is to shake the thing it is bolted to — which here is the same structure carrying the dry electrodes. The electrical component is out of band and trivially filtered; the mechanical component modulates the electrode-skin interface and produces in-band artefacts of hundreds of microvolts to millivolts. Nothing in the analogue or digital chain can remove it. (2) The bone-conduction speaker (U14, J6). Same mechanism — it is a vibrator pressed against the skull by design — plus unfiltered class-D PWM on long leads (see FB1/FB2). (3) The LED chain D14-D29. The interesting part is not the 800 kHz data, it is the supply-current envelope: up to ~1 A modulated at the WS2812's internal PWM rate (hundreds of Hz to a couple of kHz, depending on variant) and at your animation frame rate. An animation that breathes at 1 Hz is a 1 A current ramp at 1 Hz sharing copper with the front end — a perfect delta-band artefact, directly in the band that votes on the Pentacles card. It also crosses NT1 via LED_DATA_3V3. (4) The e-ink refresh (J5). Tens of milliamps of pulsed current inside the clean domain on the same 3V3_MCU and GND_EEG as the ADC, for the 1-4 s a refresh takes — plus a booster inductor if the panel is bare (see the separate finding). (5) The nRF52840 radio. 2.4 GHz is far out of band and the module is shielded; the real exposure is the supply-current envelope at the BLE connection interval, which at 7.5-50 ms is 20-130 Hz, i.e. in and just above band, plus rectification at the PGA if the antenna keep-out overlaps electrode routing. (6) U6's 2 MHz charge pump — the only switcher inside the clean domain, and its flying-cap loop is a magnetic aggressor sitting near fMOD x 2. (7) I2C traffic and QSPI flash writes: small, but a flash write is a 20 mA burst whose envelope lands in band. Worth noting that TI's own layout guidance names exactly this cast — "switching regulators, RF transceivers, universal serial bus (USB) transceivers" — as what to keep away from the ADC (ads1299.txt, section 12.1), and this design has all three inside the clean domain. This is the same sensitivity the project has already hit: your README's reading phase says "the crown's radio, LEDs and audio are expected to be quiet during this phase", and your blink detector has to reject amplifier railing seen at 923 and 1159 µV.

**Fix:** Accept the duty-cycling that the software already assumes, and make it a hardware-backed contract rather than an expectation: (1) and (2) — hard rule that the LRA and the speaker are silent for the whole reading window, enforced by driving U15.EN and U14.SD_MODE low from a single 'AFE_QUIET' GPIO that firmware asserts alongside START, and mount the LRA on a compliant/damped mount mechanically isolated from the electrode islands rather than rigidly to the same frame. (3) LEDs — freeze them during a reading (static colour is far better than animated; off is best), give the LED rail its own bulk capacitance and its own return path to NT1 that shares no copper with the EEG ground region, and put the 1 kΩ series resistor on LED_DATA_3V3 at U11 as well as R39 at the 5 V side. (4) Do not refresh the e-ink during a reading; refresh between phases. (5) Lower the BLE connection interval jitter, keep the antenna keep-out clear of all electrode routing, and if you can, buffer samples and transmit between phases rather than continuously. (6) Keep the C9 and CCP loops as small as physically possible and place U6 on the opposite end of the board from U10. Then measure it: a six-row table of EEG noise floor (LEDs off / static / animating, audio off / on, haptic off / on, radio idle / transmitting) using the RMS and line-noise-ratio metrics your software already computes. That table is both your acceptance test and the best figure in your write-up.

**Confidence:** certain

### [risk] A grounded guard with a plane beneath is defensible but is the weaker choice — drive the guard from the reference instead

**Nets:** E_CH1..E_CH8 guard copper, SRB1, GND_EEG, J16.2, J17.2

**Problem:** Line 384: "Guard: every electrode trace has GND_EEG guard traces both sides + plane beneath." This is common practice and not wrong, but it is the lower-performance option and it becomes actively unhelpful in this particular design. Tying the guard and the plane to GND_EEG maximises each electrode trace's capacitance to ground (on thin flex, roughly 100 pF per metre per narrow trace, so ~15-20 pF over a 150 mm run), and GND_EEG is the node that carries the e-ink refresh current, the radio's supply envelope, the QSPI bursts and — as drawn today — the entire EEG charge current through NT1. That capacitance is the mechanism that turns ground noise into a differential input error, and because the capacitance and the electrode impedance both differ site to site, the conversion is unmatched across channels. To be fair: with dry electrodes at 100 kΩ-1 MΩ the electrode impedance mismatch still dominates the CMRR budget, so this is a second-order effect, not a blocker.

**Fix:** Drive the guard from the reference node instead of ground: connect the guard traces and the plane region directly beneath the electrode traces to SRB1 rather than GND_EEG. The guard then sits at the common-mode potential, so the electrode-to-guard capacitance carries no signal current, and it costs zero parts — it is a copper change. Keep GND_EEG as the plane everywhere else. If you would rather not make the change, the fallback is to pull the GND_EEG plane back from directly under the electrode traces (leave a void or hatch it) and keep those traces short. On the ear-clip cable shields I would *not* switch to a driven shield: driving them from BIASOUT before R26 is textbook biopotential cable practice, but it removes the 270 kΩ limit from the shield conductor, and given the exposure described in the ear-clip guard finding, the safety cost outweighs the noise benefit here. Keep those at ground (or unterminated at the clip end), and get the same benefit from short, twisted, single-conductor leads.

**Confidence:** likely

### [risk] The e-ink panel's booster is unaccounted for and would be an inductor switching inside the clean domain

**Nets:** J5.VCI, J5.GND, EPD_SCK/MOSI/CS/DC/RST/BUSY, 3V3_MCU, GND_EEG

**Problem:** Section 7 lists only J5.VCI, J5.GND, SCK, MOSI, CS, D/C, RES and BUSY. A bare e-paper panel FPC needs an external booster to generate its ±15-22 V gate and source rails — an inductor, a Schottky or two, and capacitors on VGL/VGH/VSH/VSL/VCOM — none of which appear anywhere in the netlist. If J5 mates a bare panel, the design is incomplete and you have just added a switching inductor with 20 V nodes to the clean EEG domain, sharing GND_EEG and 3V3_MCU with the ADC. If J5 mates a module with the booster onboard, the netlist is fine and the concern reduces to refresh-current pulses.

**Fix:** Resolve which it is before layout — this is the single largest unresolved [verify] in the netlist by consequence. If you have the choice, pick a module with the booster integrated: it removes the inductor from the clean domain and removes six-plus parts from a build that already has too many. If it must be a bare panel, place the entire booster network as far from U10 and the electrode routing as the board allows, give it its own local return to the star point, keep the inductor loop tiny, and never refresh during a reading. Also confirm J5's supply pin naming and whether it needs a separate VDDIO as well as VCI, and confirm the logic level it expects at 3.3 V.

**Confidence:** needs-datasheet

### [risk] Total USB input current is not budgeted — two chargers on one VBUS, and the CC resistors advertise more than a host will give

**Nets:** VBUS_RAW, VBUS, F1, U3.VDD, U8.IN, U8.ILIM/R12, U3.PROG/R5, USB_CC1/R1, USB_CC2/R2

**Problem:** U3.VDD and U8.IN both hang off VBUS (lines 28-29) with no coordination between them. U8 has an input current limit (ILIM/R12) but it has no way to know what U3 is drawing, so the actual load on the port is the sum of the two charge currents plus the system. If both are programmed near 500 mA, that is ~1 A from a port that may only supply 500 mA: a USB-A host will either current-limit or drop out, and VBUS will sag in a way that makes both chargers misbehave. Meanwhile R1/R2 on CC1/CC2 are the standard 5.1 kΩ pulldowns, which present the crown as a sink that may draw up to 3 A from a Type-C source — true for a proper Type-C charger, not true for the laptop port the crown will actually be plugged into in the studio. F1's rating also has to cover the sum.

**Fix:** Budget it explicitly and write the numbers into the netlist next to R5 and R12: set U3's PROG current and U8's ILIM so the worst-case sum stays under 450 mA unless you have implemented source detection. That also happens to reduce the charger dissipation problem in the thermal finding. Size F1 above the sum with margin but below anything that could overheat the connector. Consider a simple over-voltage protection on VBUS — a 5.6 V TVS across it, or a dedicated OVP load switch: U1 is an ESD array, not an OVP, and a non-compliant charger or a miswired cable delivering 9-12 V would exceed the absolute maximum of both chargers and then of everything downstream. UNVERIFIED: U8's part number is not given, so I cannot check whether it has input current limit sharing or how ILIM maps to R12 — resolve from its datasheet, along with the EN1/EN2 settings noted at line 202.

**Confidence:** needs-datasheet

### [risk] J16/J17 need strain relief and a deliberate breakaway — two wires from a headpiece to the earlobes

**Nets:** J16, J17, REF_ELECTRODE, BIAS_ELECTRODE, GND_EEG

**Problem:** The netlist mentions no mechanical provision at J16/J17 beyond the connector, and these are the two most-abused conductors in the build: they are tugged every time the crown is fitted, removed, or the wearer turns their head, and the load goes straight into the solder joints and then into the flex. There is also a straightforward wearable-safety issue that has nothing to do with electronics: two wires running from a headpiece past the neck to clips on the ears are a snag and entanglement path, and in a fault the mechanical consequence is that a snagged cable pulls on an earlobe or drags the crown.

**Fix:** Three things. (1) Anchor each cable mechanically, independently of its solder joints — a slot or two holes in the rigid board for a cable tie, or a moulded/epoxy bead bearing on a stiffener, so no tension reaches the joint. (2) Make the ear-clip lead the deliberate weakest link: a low-retention connector (or a magnetic breakaway) at the board end so that a snagged cable unplugs itself long before it pulls the earlobe or the crown. Note that this is the opposite of the usual instinct to specify a locking connector — here you want it to let go, and you should say so in your write-up because a reviewer will otherwise flag the connector choice. (3) Keep the leads as short as the ear geometry allows and route them so they cannot form a loop around the neck. Add a line to the checklist for each of these; mechanical requirements that live only in someone's head do not survive a build.

**Confidence:** likely

### [note] DNP count is 66 designators and the staged build is the right call — but three of the DNPs should be fitted and the buffers probably never should

**Nets:** U19-U25, C43-C49, C34-C41, D3-D10, J9-J15, P29-P49, R34-R36, U17, U18, FB1, FB2, J7, 1V8_PPG, U17.VLED, U17.GND

**Problem:** Counting the explicit DNPs: U19-U25 (7 buffers), C43-C49 (7 buffer bypass), C34-C41 (8 input RC), D3-D10 (8 ESD), J9-J15 (7 snap studs), P29-P49 (21 pogo pins on the three optional islands), R34-R36 (3), U17 and U18 (2), FB1/FB2 (2), J7 (1) = 66 designators. U17/U18 also have no decoupling or output caps listed at all, so the real count is higher. First build is still roughly 18 actives, 18 LEDs, ~37 resistors, ~60 caps, 28 pogo pins and 9 connectors — call it 170 placements. The staging concept is sound, but three of the DNP choices are wrong and one whole DNP group is probably dead weight. Also, one genuine architecture error is hiding in the DNP section: U17.GND is on GND_EEG while U17.VLED is on VSYS_MAIN (lines 490-491), so the PPG LED's pulsed current — tens of milliamps — would return through the clean EEG ground and across NT1. That breaks the entire two-domain premise, and it is worth fixing on the schematic even though the part is never fitted, because DNP footprints still dictate copper.

**Fix:** Reverse three DNPs: fit C34-C41 (redrawn differentially), fit D3-D10 (after the series R), and fit real ferrites at FB1/FB2. Delete U19-U25 and C43-C49 from the plan entirely while keeping the footprints — the datasheet is explicit that no buffer stage is needed between the electrodes and the ADS1299 (ads1299.txt line 4254), and that saves 14 placements and 7 ICs from a build that needs the relief; keep the footprints only as insurance in case dry pogo contact impedance turns out worse than you hope. Drop U17/U18 (PPG) from this term's scope: the Wands card already uses the accelerometer, the part adds a third supply domain and a domain-crossing ground error, and heart rate can come from the Muse path if you need it. Also fix U17.GND -> GND_MAIN (not GND_EEG) on the schematic so the copper is right if anyone ever fits it. On packages: you said you have hot air and a hotplate, so the earlier finding that U6 and several other parts are not buildable with an iron alone is resolved by technique rather than redesign — U6's WSON-12 thermal pad, and whatever bottom-terminated packages U8, U9, U14 and U16 turn out to be, are all hotplate or hot-air parts. The constraint that replaces it is placement: put every bottom-pad part on one side of the rigid board so a single paste-and-reflow pass does them all, hand-solder the rest, and never hotplate the flex (polyimide, pogo pins and stiffener adhesive will not survive it).

**Confidence:** certain

### [note] Bring-up order so faults are found cheaply, and a two-spin plan that fits the term

**Nets:** NT1, VBAT_EEG_RAW, AVDD_P2V5, AVSS_N2V5, U10.IN1P..IN8P, SRB1, J18, VSYS_MAIN

**Problem:** With ~2 months and ~170 placements on a board that entangles the hard part (an eight-channel bipolar EEG front end) with the noisy part (16 LEDs, a class-D amp and a vibrator), the realistic failure mode is not a technical one: it is spending the whole term debugging power and noise on a single board and arriving at the exhibition with no EEG. The netlist's staged-build instinct is right; it needs a schedule to go with it.

**Fix:** Split the board, not just the build. Spin 1 = EEG only: power chain, U6, U10, U11, flash, accel, four electrode islands, both ear clips, J18. Spin 2 = the MAIN domain as a separate board that mates through a short cable with NT1 on it. Two spins at ~2 weeks lead is 4 weeks, leaving 4 weeks of work, and spin 1 alone is a complete, demonstrable result. Keep the Muse path as the guaranteed exhibition fallback — the software is already verified against it, so the show is never gated on the custom board. Bring-up order, cheapest first: (0) resolve every [verify] on paper; run ERC and DRC. (1) Bare board: confirm GND_EEG to GND_MAIN is open with NT1 unfitted; ohm out AVDD/AVSS/GND for shorts. (2) EEG power only (U2/Q1/R3/R4/C1/C3, U3/R5/R6/D1, SW1, U4, U5) fed from a current-limited bench supply at 100 mA into VBAT_EEG_RAW — a lab supply, not a cell, until the protection circuit is proven. Check 3V3_MCU, DVDD_ADS, quiescent current. (3) Fit U6 alone, before U10: confirm +2.50 V and -2.50 V, check startup for negative overshoot, scope the 2 MHz ripple, confirm PGOOD. Do not fit U10 until both rails are within ±100 mV and ripple is low — AVDD-AVSS above 5.5 V destroys it. (4) U11 + J18 + SW2: SWD connects, GPIO blinks, VBAT_EEG_SENSE reads sensibly. (5) U12 and U16: QSPI and I2C respond. (6) U10: read the ID register, then the internal test signal on all 8 channels, then short every INxP to SRB1 and measure input-referred noise against datasheet Table 1 — that is your real acceptance test for the front end. Then inject a known signal using the datasheet's own divider (952 k / 10.3 k, Figure 74) to put a 3.5 µV 10 Hz sine on an input and confirm you can see it; if you can, the analogue chain is genuinely working. (7) Electrodes, on a saline phantom first (saltwater and resistors in a jar), then a wet electrode on a person, then dry. Never test the electrode chain on a person with a bench supply or USB connected. Before any human test, measure the actual current available at each electrode node with a µA meter and confirm <50 µA. (8) MAIN domain standalone with NT1 unfitted: U7/Q2, U8, U9, then U13 with only four LEDs before all sixteen, then U14, then U15. (9) Fit NT1 last, once both halves work alone, then run the six-row aggressor table from the EMC finding. (10) Charging last of all, off-head, supervised, on a hard surface.

**Confidence:** certain

### What is right
A lot here is genuinely well judged, and I don't want any of it churned.

The two-cell split-domain architecture with one deliberate tie (NT1) is the right instinct for this device, and the netlist is disciplined about it (line 267-268 states the rule explicitly and the checklist re-checks it). Running the ADS1299 bipolar on AVDD_P2V5/AVSS_N2V5 is the correct and safest choice: it puts the electrode nodes near 0 V instead of near mid-rail, so the DC across the skin is small and the sign of any fault is symmetric. Keep it.

R26 >= 270 kΩ on BIAS_OUT is right and the value is clearly derived, not guessed: 2.5 V / 270 k = 9.3 µA, i.e. just under the 10 µA figure that the medical standards use for a DC patient-auxiliary current in normal condition. Even with 5 V somehow on the rail it is 18.5 µA. It also does not break the bias loop (270 k + ~100 k ear-clip impedance against ~150 pF of body capacitance puts the loop pole near 3 kHz, far above the 50 Hz you need it to cancel). See the separate finding for the two things it does *not* protect against.

R25/C42 from BIASINV to BIASOUT matches TI's own three-electrode figure (ADS1299 datasheet Figure 68, which shows 1 MΩ / 1.5 nF) — the topology is correct; just pin the values.

DW01A + FS8205A with R3/R9 = 100 Ω into VCC, C1/C11 local, and R4/R10 = 2 k into CS is textbook, and the low-side FET arrangement (cell− → Q1.S1, pack− → Q1.S2) correctly interrupts both charge and discharge. The D2/R15 arrangement on CHG_STAT_MAIN so the GPIO never sees more than 3.3 V is a thoughtful detail, and the note about powering it from VSYS_MAIN_PRE instead is the correct fix, already written down.

Differential speaker output with neither side grounded (line 473) is correct for a class-D and is worth stating explicitly as it was. CLKSEL high to use the internal 2.048 MHz oscillator avoids putting a crystal next to the front end — good call. START pull-down with RESET/PWDN pull-ups is the right default sense. Keeping the NFC pins free and noting that VBAT_EEG_SENSE must land on an AIN-capable pin is exactly the kind of thing that bites people at layout.

The staged build (0R jumpers now, buffers later) is the right call, and the datasheet backs you: "The ADS1299 is designed to be an EEG front end such that no additional amplification or buffer stage is needed between the electrodes and ADS1299" (ads1299.txt line 4254). Keep the U19-U25 footprints, expect never to fit them.

Guarding the electrode traces, routing LED_DATA and I2S away from them, and banning vias and parts in bend zones are all the right instincts — two of them need refinement (below) but none of them need abandoning.

Finally: the [verify] tags. A netlist that is honest about its own unresolved pins is far more useful than one that looks finished. Every finding below about U6 is a finding the netlist itself already flagged.

---

## ADVERSARIAL CHECK — Tarot Crown netlist, Lens 3 review

Netlist read in full (502 lines) at `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/netlist.txt`. Verdicts below. No finding is wholly false; four are downgraded, one substantially reframed. Several fixes are wrong or self-defeating and I correct them.

One global fact the lens never states and which weakens several of its quantitative claims: **the netlist specifies almost no component values.** Only C16 (100 µF), C17–C19 (1 µF), R3/R9 (100 R), R4/R10 (2k), R5, R26 (≥270k) carry values. C1–C88 and R1–R40 are otherwise valueless. Any finding that reasons from an assumed value is reasoning about a hole, not an error.

---

### 1. Charging connects earlobes to the USB charger — **UPHELD, and the path is worse than stated**

Text confirmed verbatim. Line 51 `J1.GND, J1.SHIELD` under `GND_MAIN (USB side)`; line 254 `J5.GND, J18.GND, J16.2 & J17.2 (ear clip guards)` under `GND_EEG`; lines 256/265 `NT1.1` / `NT1.2`. The chain is exactly as described and NT1 is copper, not an isolator.

Three corrections, all raising severity:

- **The lens missed a shorter path.** Line 132 `J18.VCC (Tag-Connect VTref)` and line 254 `J18.GND` put the SWD debug connector directly on GND_EEG — **no NT1 hop at all**. A debug probe on a mains-powered laptop is one conductor away from both earlobes. Debugging while worn is the same hazard as charging while worn and the lens' fix list does not cover it. Add J18 to every mitigation.
- **R24 has no value.** The lens asserts "R24 feeds a high-impedance SRB1 pin, so the signal paths are current-limited." Lines 300–306 give R24 no value anywhere. R16–R23 (the eight scalp series resistors) likewise have no values. Only R26 is specified (≥270k). So the claim that the signal paths are already limited is **unverified** — as drawn, R24 and R16–R23 could be 0R. **These are the most safety-relevant missing values in the document.** Specify them before anything else.
- Cheap mitigation the lens omitted: **charge only from a power bank.** A battery pack has no mains reference and no Y-capacitor, so the leakage mechanism disappears for roughly £10 and zero design change. For a student module that plus a hard "never worn while charging or debugging" rule is the proportionate answer; Qi/USB-isolator is a respin-scale fix and probably not warranted at this budget.

Fix (a) is correct — if J16.2/J17.2 are cable shields, terminate at the PCB end only. Fix (b) is correct and is really just "give R16–R24 values." Fix (c) is correct and cheap. The lens is right that the PGOOD firmware item on line 502 is data-quality masquerading as protection.

### 2. Iron-only assembly: U14, U16, U17 — **UPHELD, with a sourcing caveat and an arithmetic fix**

Package facts check out against my knowledge: MAX98357A exists only as WLP-9 and TQFN-16 3×3 with exposed pad (no leaded option); LIS3DH is LGA-16 only; MAX30101 is a leadless OLGA with an optical window; DRV2605LDGSR is a real VSSOP-10 order code; W25Q128JVSIQ is real SOIC-8.

Caveat the lens should have stated: **the netlist never names a single part number.** It points at `tarot_crown_electronics_BOM.xlsx` (line 3), which is not available here. U14 = MAX98357A is strongly inferable from the distinctive pin names `GAIN_SLOT` and `SD_MODE` (lines 426, 476); U16 = LIS3DH-family from `VDD_IO` + `CS` + `SDO/SA0` + 0x18 (lines 128, 419–420); U17 = MAX3010x from address 0x57 + `VLED` + 1.8 V VDD; U15 = DRV2605L from `IN/TRIG` + `REG` + 0x5A. Those inferences are sound but they are inferences. The package conclusions are conditional on them.

Correction: "roughly 90 [passives] across C1-C88 and R1-R40" is wrong. C1–C88 less the DNP groups (C34–C41, C43–C49) is 73 fitted caps, plus 40 resistors = **~113 fitted passives**, before the 49 pogo pins P1–P49 and 16 LEDs. That materially changes the build-time estimate the lens is using to justify "two months is enough."

Severity blocker/certain stands — this genuinely changes pin counts, addresses and ground topology, and U6 (LM27762, WSON-only) confirms the user's own read.

### 3. J5's 8 nets: breakout vs bare panel — **UPHELD, reframed as a specification gap, and the evidence points the *bad* way**

The 8 nets are exactly as claimed: `J5.VCI` (127), `J5.GND` (254), `SCL/SCK`, `SDA/SDI`, `CS`, `D/C`, `RES`, `BUSY` (401–406). Nothing else. Confirmed.

The lens says the 8-pin set suggests a breakout. Note the counter-evidence it walked past: a Waveshare-style breakout labels those pins **DIN and CLK**. The netlist uses **`SCL/SCK` and `SDA/SDI`**, which is the *on-glass COG* naming (SSD16xx legacy pin names). So the naming actually hints at someone reading a bare-panel datasheet, which is the case where the entire booster network is missing. That makes this more likely to be a real hole, not less.

This is a spec gap rather than a wrong connection, so "blocker" is the right *urgency* but the right *label* is "unresolved — layout cannot start." The two `[verify]` markers on lines 401–402 flag the pin naming, not the booster question, so they do not cover the finding. Fix is correct; renaming away from I2C-looking names is worth doing regardless.

### 4. WS2812 below minimum supply on VSYS_MAIN — **UPHELD, with a power-path nuance that explains the bench trap**

Text confirmed: line 223–227 puts `D14-D29.VDD` on switched `VSYS_MAIN`, sourced `SW1.B_ON` ← `SW1.B_COM` ← `VSYS_MAIN_PRE` ← `U8.OUT`. No boost anywhere.

Important addition: **U8 is a power-path charger.** Its pin set in lines 197–215 (`IN, OUT, BAT, ISET, ILIM, TMR, TS, CE, EN1, EN2, SYSOFF, PGOOD, CHG`) is BQ2407x. On those parts OUT is a regulated system rail (~4.4 V) whenever VBUS is present. So the LEDs will look **perfect on the bench with USB plugged in** and misbehave only on battery. That is the specific way this bug hides, and the lens missed it.

WS2812B VDD 3.5–5.3 V is correct. The "characteristics only guaranteed over 4.5–5.5 V" clause I could not confirm — treat as UNVERIFIED; it does not change the conclusion. `LED_DATA_5V` being a false net name is correct.

### 5. U13 threshold ratiometric to VSYS_MAIN — **UPHELD, but the proposed fixes are wrong in two ways**

Text confirmed: the netlist gives U13 exactly four pins — `U13.VCC` on VSYS_MAIN (226), `U13.A` (429), `U13.Y` (430), `U13.GND` on GND_MAIN (261). That is a single-supply buffer pinout. Margin arithmetic checks: 0.7 × 4.2 = 2.94 V against 3.3 × 0.98 = 3.23 V. HCT/AHCT being unusable below 4.5 V is correct.

Two corrections:

- **The lens' own fix (a) in finding 4 makes this finding worse, not better.** It writes "add a boost to 5 V ... and then U13 becomes a conventional 3V3→5V translator." At VCC = 5 V a single-supply CMOS buffer's VIH is 3.5 V, which a 3.3 V GPIO **cannot** meet. That is precisely why people reach for AHCT in 5 V WS2812 designs. Findings 4 and 5 interact and the lens resolved them in opposite directions.
- **TXB0101 is the wrong part here.** Its outputs are one-shot-accelerated behind ~4 kΩ; driving 800 kHz NRZ down a headpiece-length flex into the LED input capacitance is exactly the load it is not for. SN74LVC1T45 is right (VIH referenced to VCCA, DIR must be strapped — the lens correctly flags the unlisted direction/OE pin). The discrete N-FET alternative is also right and iron-friendly.

**Simplification the lens missed, which resolves 4, 5 and 21(1) together:** WS2812B specifies VIH = 0.7 × VDD. With VDD = VSYS_MAIN = 3.0–4.2 V, VIH is 2.1–2.94 V, and a 3.3 V nRF GPIO clears that at *every* point of the discharge curve. **Delete U13 entirely, drive LED_DATA straight from the GPIO, keep the LEDs on VSYS_MAIN, and gate them off below ~3.5 V from U9's SOC.** That removes a part, removes a cross-domain translator, removes the floating-input problem of finding 21(1), and costs nothing. Confirm VIH = 0.7·VDD on the specific LED chosen. If instead you boost to 5 V, you must use LVC1T45 — not a single-supply buffer.

### 6. U17 VLED from MAIN, GND to EEG — **UPHELD, error/certain, but there is a zero-part fix**

Confirmed in both places as claimed: line 234 `U17.VLED (DNP) [verify]` under VSYS_MAIN, and line 490 `U17.VLED -> VSYS_MAIN [verify]`; line 253 and line 491 both put `U17.GND` on GND_EEG. This is a genuine, unambiguous topology violation and DNP does not save it.

Better fix than either of the lens' options: **`VBAT_EEG` already exists** (line 106, switched EEG cell rail, 3.0–4.2 V, EEG domain). Moving `U17.VLED` there keeps the whole part in one domain with **no new components** and gives far more headroom than 3V3_MCU. It is still under the MAX30101's 3.1 V VLED minimum at end-of-discharge, so the green die remains marginal late in the cycle — but "red/IR only off 3V3_MCU" (0.13 V headroom) is worse, and "a boost inside the clean domain" is exactly the thing finding 16 argues against. The lens proposed adding a switcher to the clean domain in finding 6 and condemned a switcher in the clean domain in finding 16.

For a student build the honest answer is: **drop U17/U18 from rev 1.** It is DNP, it is optional, and it carries findings 6 and 27 with it.

### 7. QSPI_IO2/IO3 "shorted to 3V3_MCU" — **DOWNGRADED (error/certain → style/documentation conflict)**

This is a misreading. Line 125 reads in full:

```
  U12.VCC, U12./WP(IO2) & /HOLD(IO3) via QSPI (see bus)
```

The annotation **"via QSPI (see bus)"** is a cross-reference that explicitly defers those two pins to section 7. The author is not tying them to 3.3 V; they are saying "these are handled on the bus, look there." The lens quotes the line but drops the parenthetical that reverses its meaning, then builds "in quad mode the nRF will drive those pins into a hard 3.3 V rail" on top of it. That consequence is not in the design.

What survives: the line is genuinely self-contradictory as a netlist entry and will produce a double-connection if transcribed literally into KiCad. So it is a **wording fix, not a design change** — delete the two pin references from line 125. The 10k-pull-up suggestion is good practice and harmless. **The QSPI_CS pull-up point in the same finding is separately valid and I uphold it** (see finding 21).

### 8. FB1/FB2 in parallel, far ends unconnected — **UPHELD, error/certain**

Cleanly confirmed. Lines 462–472 put `U14.OUTP`, `FB1.1`, `J6.1`, `J7.1` all on SPK_P. `FB1.2` and `FB2.2` appear nowhere in the file (verified by search). The comparison with R39 is accurate — lines 430–431 do split `R39.1` and `R39.2` across two nets, so the author knows the idiom and simply did not apply it here. The "DNP — fit 0R if unused" comment is indeed inert.

One caveat on the fix: line 473 already notes "(differential output - neither side to ground)". Small post-bead shunt caps to GND_MAIN do not violate that (they are per-side AC terminations, not a DC ground), but say so explicitly in the netlist or the next reader will delete them. Cap value ≤1 nF: confirm against the MAX98357A datasheet's EMI section rather than taking the number on faith.

### 9. GAIN_SLOT / SD_MODE are analog-programmed — **UPHELD, error/certain**

Text confirmed: line 426 `AMP_SD  U11 -> U14.SD_MODE (via resistor per datasheet) [verify]`; line 476 `U14.GAIN_SLOT -> R40 -> per datasheet (lowest gain) [verify]`. **`R40.2` appears nowhere in the file** — verified. R40 is a genuinely dangling pin, which is a hard netlist error independent of any datasheet question.

The datasheet claims match my knowledge of the MAX98357A: SD_MODE bands at 0.16 V / 0.77 V / 1.4 V (shutdown / mix / right / left) with a 100 k internal pulldown; and minimum gain (3 dB) requires GAIN_SLOT **tied directly to VDD**, with the resistor-to-GND / unconnected / resistor-to-VDD options giving higher gains. So "R40 → per datasheet (lowest gain)" is internally contradictory, exactly as the lens says. The pin genuinely does double duty as the TDM slot select.

The `[verify]` markers mean the author flagged uncertainty, but they do not resolve it and they do not give R40 a net, so the finding is not pre-handled. Fix is correct and proportionate. Note the interaction the lens does spot in finding 13: "via resistor" plus the internal 100 k pulldown forms a divider that can land SD_MODE in the wrong band — that is a second, independent reason the line must be resolved numerically.

### 10. U11.VBUS unconnected — **UPHELD, error/certain**

Confirmed: the VBUS net (lines 25–30) contains `F1.2, U1.VBUS, U3.VDD, U8.IN, C2.1` and nothing else. `U11.VBUS` does not appear anywhere in the file. The nRF52840's USBD peripheral is fed by an internal regulator off the dedicated VBUS pin and USBDETECTED derives from it, so D+/D- alone will not enumerate. Correct, and a one-net fix.

Minor correction: "On a module this pin is brought out to a castellation" is module-dependent, not universal. Mark UNVERIFIED until the module is named — which is finding 12's point.

### 11. U9.VDD switched while CELL stays live — **UPHELD for the core, sub-claim DOWNGRADED**

Text confirmed: line 171 `U9.CELL` under `VBAT_MAIN_RAW` (always present); line 225 `U9.VDD` under switched `VSYS_MAIN`. Lines 241–242 `U9.QSTRT`/`U9.CTG` confirm a MAX17048-class part with genuinely separate CELL and VDD pins.

**Core finding upheld and it is the cheapest high-value fix in the whole review:** move `U9.VDD` to `VBAT_MAIN_RAW`. Losing the ModelGauge learned state on every power cycle defeats the entire reason for fitting the part, and it breaks the SOC-based LED gating that findings 4 and 5 depend on. At 3 µA hibernate there is no power argument for switching it.

The CELL-above-VDD concern during switched-off charging is real and correctly handled — the lens says to look up the absolute-maximum relationship rather than asserting a number. Good.

**Sub-claim downgraded:** "current leaks from the MAIN cell into VSYS_MAIN and partially powers U13, U14, U15 and the LED chain — enough to leave U13's output indeterminate or make the LEDs glow faintly." The mechanism (ESD structure conduction into an unpowered rail) is real, but the magnitude is asserted, not derived, and VSYS_MAIN carries C79/C80–C82/C85–C86/C63–C78 as load. Call this **plausible/unverified**, not certain. It does not change the fix.

The SW1 pole-skew and bus-recovery advice is sound and cheap.

### 12. 38 signals against an unnamed module — **DOWNGRADED (blocker/certain → risk/certain), content upheld**

I recounted independently from the netlist and get **38**, matching exactly: ADS 5 + ADS control 3 + EPD 6 + QSPI 6 + I2C 2 + I2S 3 + AMP_SD 1 + LED 1 + HAPTIC_EN 1 + ACC_INT1 1 + FG_ALRT 1 + PPG_INT 1 + CHG_EEG 1 + CHG_MAIN 1 + PGOOD 1 + BTN 1 + VBAT_EEG_SENSE 1 + UART 2. Line 390 quote is accurate. The nRF52840 encumbrances are correct (P0.00/P0.01 XL1/XL2, P0.09/P0.10 NFC, P0.18 RESET, AIN0–7 = P0.02–P0.05 / P0.28–P0.31).

Downgraded because **nothing in the netlist is wrong** — deferring the pin map is a process risk, not a defect. It is still the right thing to do now, and every reclaim suggested is valid: RTT over SWD is free, 1-bit SPI saves 2, the ADS1299 has a SPI `STANDBY` command so the PWDN GPIO really is droppable, and UICR NFCPINS=Disabled is free. "P0.00/P0.01 are the LFXO on every module" is slightly overstated — some modules omit the LFXO crystal.

### 13. AMP_SD is the cross-domain net the ground offset breaks — **UPHELD**

This is the best-reasoned finding in the set, because it answers the cross-domain question per-net instead of blanket. The asymmetry is right: I2C tolerates a 100 mV offset (MAX17048's 1.4 V absolute VIH plus I2C's 0.3·VDD low margin), SD_MODE's entire programming range is 1.4 V wide so 100 mV is a sixth of it.

Temper one input: L·di/dt = 10 nH × 1 A/100 ns = 0.1 V is arithmetically right, but WS2812 dies are driven by each chip's independent internal oscillator, so aggregate di/dt is smeared rather than coherent, and C63–C78 provide per-LED local decoupling. Treat 100 mV as a pessimistic bound rather than a measurement. It does not matter — the fix is one 100 nF capacitor at the pin, which is correct regardless.

The DRV2605L VIH item is correctly marked UNVERIFIED. That is the right call; do not guess it.

### 14. Thirteen cross-domain nets — **UPHELD, with one name fixed and one crosser missed**

Independent count comes to 13, agreeing. But the member list is wrong on one net: **`LED_DATA_5V` is not a crosser** — U13.Y → R39 → D14.DIN lives entirely in MAIN. The crosser is **`LED_DATA_3V3`** (U11 on GND_EEG into U13.A whose GND is GND_MAIN). Fix the list; the total is unaffected.

**Crosser the lens missed, and it is the worst one.** Line 208: `D2.anode -> R15 -> 3V3_MCU`, with D2.cathode on `CHG_STAT_MAIN` → `U8.CHG` → GND_MAIN. That is **milliamps of indicator LED current**, sourced from the EEG 3.3 V rail, returning through GND_MAIN → NT1 → GND_EEG — and it blinks. Every other crosser is signal-level; this one is a real DC current loop across the single-point tie, switching at whatever rate the charger's status output blinks. It belongs at the top of this finding, not in the uncounted remainder.

The loop-area / monopole-over-the-electrode-plane framing is technically correct and is the right way to state the cost. The closing opinion — that one well-partitioned plane with LED return deliberately routed clear of the analog region often beats a 13-crosser single-point tie — is sound engineering judgement, clearly labelled as opinion, and worth the builder's time while two months remain.

### 15. R37/R38 valueless, I2C rise time — **UPHELD, risk/certain**

Confirmed: line 130 `R37.1, R38.1  (I2C pull-ups)`, lines 417–418 `R37.2` / `R38.2`, no value anywhere, no bus speed stated. Arithmetic checks: 0.847 × 4.7k × 150 pF = 597 ns against the 300 ns Fast-mode limit; 2.2k gives 280 ns. 100–150 pF for four devices on crown-length flex is a fair estimate, well under the 400 pF spec ceiling. Cheap, correct, and the "works on the bench, fails at full flex length" failure mode is exactly right.

### 16. EPD booster inside the clean domain — **UPHELD, risk/certain, slightly tempered**

Confirmed: line 127 puts `J5.VCI` on `3V3_MCU` with C52 adjacent in the listing; AF7/AF8 forehead islands confirmed at lines 341 and 350. The checklist line 500 covers LED_DATA and I2S routing but says nothing about the EPD, so this is genuinely uncovered.

Temper "arguably a bigger EEG problem than any of the cross-domain signalling." An EPD refresh is a bounded ~2-second event drawing tens of milliamps, trivially excluded from analysis by the firmware rule the lens itself proposes. The LED activity is continuous. It is more *local* to the electrodes, not more *severe*. The fix (ferrite + 10–22 µF + 100 nF pi, or a small dedicated LDO, plus 33–100 Ω series on EPD_SCK/EPD_MOSI, plus "never refresh during an acquisition window") is cheap and proportionate — the firmware rule alone probably suffices for a student module.

Strictly, the inference that C52 is J5's decoupling rests on its position in the line ordering; the netlist does not say so. Minor.

### 17. 50 Hz LED refresh lands in the EEG band — **DOWNGRADED (risk/certain → note/firmware)**

Timing arithmetic is right (16 × 24 × 1.25 µs = 480 µs), and the WS2812's few-hundred-hertz internal PWM aliasing against a 250–500 SPS ADS1299 is a genuinely good observation.

Downgraded because **the netlist states no refresh rate anywhere.** The finding is conditioned on "if firmware refreshes at the reflexive 50 or 60 Hz" — a hypothetical about code not yet written. Nothing in the document is wrong. It is a valid experiment-design constraint and should go in the checklist, but calling it risk/certain inflates a note. The cheapest and most useful half of the fix — hold LEDs constant or off for any measurement you intend to publish, and log LED frame timestamps — is correct and costs nothing.

### 18. Class-D into a possibly-piezo bone conduction element — **UPHELD, risk/needs-datasheet**

The netlist genuinely does not identify the transducer; J6/J7 are bare 2-pin connectors (lines 465–466, 471–472). The engineering is right: a filterless class-D needs an inductive load to do its filtering, and a piezo element is a few-nF capacitor, giving large reactive carrier current, heating and likely overcurrent shutdown. That the FB1/FB2 footprints exist at all is fair circumstantial evidence the author already suspects EMI here. The single fact this subcircuit depends on is the transducer type, and naming it is free.

Slight overreach on the closing skin-contact point: line 473 states the output is differential with neither side grounded, so the transducer is floating and its case is only a skin path if the case is bonded to one output. Worth checking, not worth assuming.

### 19. LRA from an unregulated cell with no clamp — **UPHELD, and one sub-item upgraded**

Confirmed: `U15.VDD` on VSYS_MAIN (229), `U15.OUT+ -> J8.1` / `U15.OUT- -> J8.2` (478–481), no clamp values stated. The DRV2605L's RATED_VOLTAGE / OD_CLAMP being referenced to its own VDD is correct, and typical coin LRAs at ~2.0 V RMS rated / ~3.0 V absolute against a 4.2 V rail is a real over-drive exposure. The calibration-drift point (calibrate at 4.2 V, run at 3.2 V) is correct and easy to miss.

**Upgrade:** line 440 reads `U15.REG -> C (per datasheet) [verify]` — no reference designator and **no net**. That is not a risk, it is a definite netlist error of the same class as R40.2 and FB1.2. Treat it as error/certain and give it a refdes and a net now.

Temper slightly: "there is no series element or fuse ... the LRA itself is the only thing limiting" understates the DRV2605L's own output current limit. The over-*voltage* exposure to the actuator is the real issue, not an unlimited-current one.

### 20. Eight edge inputs for eight GPIOTE channels — **DOWNGRADED (risk/certain → note/firmware)**

The count is right — lines 442–449 list seven interrupt/status inputs and ADS_DRDY from line 398 makes eight, against the nRF52840's eight GPIOTE channels. The PORT/SENSE recommendation is correct and is genuinely what PORT is for, and the high-accuracy-IN-mode HFCLK power cost is real.

Downgraded because this is **entirely a firmware allocation matter with a firmware fix** — no net, pin or part changes, and nothing in the netlist is wrong. Useful note, not a hardware risk.

### 21. Undefined states during reset and sleep — **UPHELD, risk/certain, all four confirmed**

Each item checks out: (1) line 429 gives `LED_DATA_3V3` only `U11` and `U13.A`, no pull-down — a floating CMOS input; (2) line 410 gives `QSPI_CS` no pull-up; (3) line 454 `nRESET U11.P0.18/RESET -> J18` with no external pull-up or capacitor, relying on the ~13 k internal; (4) lines 131 and 449 both state BTN uses the internal pull-up only, leaving SW2.1 as a ~13 k node running crown-length beside the LED data line.

Four single-passive fixes against four failures that are genuinely miserable to diagnose post-assembly. Best value-per-part in the review. Note that item (1) disappears entirely if you take the U13-deletion route from finding 5 — a GPIO output does not float.

### 22. nRF52840 I2S cannot hit standard sample rates — **UPHELD, note/certain**

All three worked examples check out: 32 MHz/21 = 1.5238 MHz ÷ 32 = 47.619 kHz (−0.79 % vs 48 k); 32 MHz/15 = 2.1333 MHz ÷ 48 = 44.444 kHz (+0.78 % vs 44.1 k); 32 MHz/11 ÷ 64 = 45.45 kHz. The MCKFREQ-divisor / RATIO structure and the resulting sparse rate list is a well-known nRF52 limitation. MAX98357A supporting 32/48/64 BCLK ratios is correct.

The framing is the valuable part and the lens gets it right: 0.8 % is inaudible as pitch but **accumulates as drift** against LED animation and EEG timestamps — which is exactly what matters for a piece that synchronises all three. "Pick the achievable rate, then resample offline" is the correct order of operations, and checking the Product Specification rather than the nrfx headers is the right instruction.

### 23. VBAT_EEG_SENSE divider values — **UPHELD, note/certain**

Confirmed: `R7.1` on VBAT_EEG (111), `R7.2`/`R8.1`/`C10.1` on VBAT_EEG_SENSE (114–118), no values. Both constraints are correctly stated: 0.6 V internal reference at 1/6 gain gives a 3.6 V full scale, and the source-resistance ceiling at TACQ = 40 µs is ~800 kΩ. The 1M/1M recommendation lands at 500 kΩ Thevenin, 2.1 V at full charge, 2.1 µA quiescent — all three numbers correct and the choice is well-argued against the 21 µA that 100k/100k would burn.

Add one thing: at 500 kΩ with C10 at 10–100 nF the node settles in 5–50 ms, so firmware must not sample immediately after enabling anything that disturbs it.

The asymmetry observation is accurate and worth putting in the netlist as a comment: EEG cell has a divider and no gauge, MAIN cell has a gauge and no divider, and per finding 11 that gauge is dead whenever SW1 is off — so as drawn there is **no way to read the MAIN cell with the crown switched off.**

### 24. U16 SA0 pull-up and part identity — **UPHELD, but the netlist quote is fabricated**

**The quoted string is not in the file.** "the netlist hedges as 'LIS3DH/MMA-style'" — I searched; `LIS3DH` and `MMA` appear nowhere in the netlist. That phrasing is in the task brief's prose or the unavailable BOM, not the document under review. Flagging it because the lens presents it as a quotation and builds the finding's framing on it.

The substance survives and is in fact stronger: **the netlist never names U16 at all**, so "name the part" is the right instruction either way. The technical claims are correct — LIS3DH is 001100xb so SA0 low gives 0x18 and high gives 0x19; CS high selects I2C (line 128 `U16.CS   (CS high = I2C mode)` is consistent); MMA845x has no CS pin and sits at 0x1C/0x1D, so lines 419–420 would be nonsense for it. The internal pull-up on SDO/SA0 and the `CTRL_REG0` (0x1E) = 0x90 write to disconnect it is correct and documented. Line 419 `U16.SDO/SA0 -> GND_EEG   (address 0x18)` does sink current through that pull-up until firmware disables it.

Free current on a battery wearable, one register write, and the breakout-changes-the-address consequence carries forward from finding 2. Good note.

### 25. QSPI buys nothing — **UPHELD, note/certain, with one number off by more than an order of magnitude**

Bandwidth arithmetic: 8 × 24 bits = 24 bytes + 3-byte status = 27 bytes/sample, × 500 SPS = 13.5 kB/s — correct. But 1-bit SPI at 8 MHz is 1 MB/s, which is **~75× the requirement, not "roughly a thousand times."** Correct that. 16 kSPS × 27 B = 3.46 Mbit/s, inside SPIM0/1/2's 8 Mbps — correct.

Erratum 122 (QSPI current stays high after TASKS_ACTIVATE, register-write workaround required before disabling) and erratum 198 (SPIM3 transmit data corruption, TX buffer must sit in the specified RAM region) are both real nRF52840 errata. The recommendation is sound: plain SPI on SPIM1 returns 2 pins, dissolves the line-125 contradiction of finding 7, and drops erratum 122 from the picture. Keeping SPIM3 for the ADS with the erratum-198 buffer placement is the right call.

The QSPI PSEL port-restriction question is correctly left UNVERIFIED rather than asserted. Checking the module vendor's datasheet for internally-committed pins (DCDC inductor, crystals, on-module flash) is a good addition to finding 12.

### 26. U15.IN/TRIG hard-grounded — **UPHELD, note/certain**

Confirmed at line 439 `U15.IN/TRIG -> GND_MAIN`. The lens is right that this is **not an error** — in internal-trigger mode the pin is ignored and TI reference designs ground it. It is right that the pin is multifunction (PWM in, analog in, external trigger, selected by MODE) and that grounding it permanently commits the design to the ROM effect library.

For a piece where haptics are part of the artistic vocabulary that is a decision worth making on purpose. The minimum-cost preservation — bring it to a test pad with a 0R-to-GND jumper — is exactly the proportionate answer for a student build, and the observed interaction (dropping HAPTIC_EN frees a crossing IN/TRIG could use) is a genuine insight. Correctly labelled and correctly de-escalated by the lens itself.

### 27. Section 9 missing decoupling; 1.8 V part on a 3.3 V bus — **UPHELD at note level, alarm tempered**

Section 9 is confirmed to be five lines (484–491) with no passives whatsoever. One correction in the lens' favour and one against: `U18.GND` **is** covered — line 253 lists it on GND_EEG — but the missing input/output caps on U18 and the missing VDD/VLED decoupling on U17 are real.

Temper the I2C-level alarm. "Maxim's own reference designs run the I2C at 1.8 V with a translator, which suggests the digital pins are not simply 3.3 V tolerant" is a weak inference — EV kits use translators for host-side reasons. My understanding is that MAX3010x SDA/SCL/INT carry an absolute maximum well above VDD (around 6 V), which is why the many 3.3 V hobby breakouts work. Do look up the two numbers the lens names — SDA/SCL absolute max, and VIH relative to a 1.8 V VDD — but do not budget a translator before checking.

Practically: U17 is DNP and also carries finding 6's domain violation. **Drop the PPG from rev 1** and both findings evaporate. That is the proportionate call for a two-month student timeline.

### 28. No bulk on VSYS_MAIN after SW1 — **UPHELD, risk/certain, but broaden it**

The reading is accurate: C12/C13 sit on `VSYS_MAIN_PRE` upstream of `SW1.B_COM` (218–221), and downstream VSYS_MAIN carries only C63–C78 (per-LED), C79, C80–C82 and C85/C86.

Correction: "all small ceramics" is **not in the netlist.** None of those capacitors has a stated value — C79 could already be a 220 µF. The defensible version of this finding is the broader one: **no capacitor value is specified anywhere on the MAIN rail**, so bulk sizing is undetermined rather than wrong. State it that way and it becomes a checklist item rather than a contested claim.

The advice is right — 100–470 µF with attention to ESR, placed at the LED cluster's supply entry rather than at the switch — and the three downstream consequences it names (U13's threshold margin, U15's VDD-referenced output amplitude, U9's cell-voltage reading) are all real. Add one caution the lens omitted: several hundred µF behind a mechanical switch produces contact inrush on every switch-on, which shortens SW1's life.

---

## Summary

| # | Verdict | Note |
|---|---|---|
| 1 | **UPHELD ↑** | J18 debug path missed (shorter, no NT1); R24/R16–R23 valueless |
| 2 | UPHELD | Part numbers inferred not stated; ~113 passives not ~90 |
| 3 | UPHELD | Reframed as spec gap; naming hints at bare panel |
| 4 | UPHELD | U8 is power-path — hides on the bench with USB in |
| 5 | UPHELD | Fix wrong: boost makes it worse; TXB0101 unsuitable; U13 may be deletable |
| 6 | UPHELD | Zero-part fix available (VLED → VBAT_EEG); or drop U17 |
| 7 | **DOWNGRADED** | Misread — "via QSPI (see bus)" defers the pins; wording fix only |
| 8 | UPHELD | Clean error/certain |
| 9 | UPHELD | R40.2 genuinely dangling; datasheet bands correct |
| 10 | UPHELD | Module pinout caveat |
| 11 | UPHELD / sub-claim down | Move U9.VDD — best cheap fix; back-feed glow unverified |
| 12 | **DOWNGRADED** | Process risk, not netlist error; count verified at 38 |
| 13 | UPHELD | Best-reasoned finding; 100 mV is a pessimistic bound |
| 14 | UPHELD | LED_DATA_3V3 not _5V; **D2/R15 mA-level crossing missed** |
| 15 | UPHELD | Arithmetic verified |
| 16 | UPHELD | "Bigger than cross-domain" overstated |
| 17 | **DOWNGRADED** | Firmware hypothetical; netlist states no rate |
| 18 | UPHELD | Transducer type is the one load-bearing unknown |
| 19 | UPHELD / sub ↑ | U15.REG cap has no refdes and no net — hard error |
| 20 | **DOWNGRADED** | Pure firmware allocation |
| 21 | UPHELD | Four confirmed; best value-per-part |
| 22 | UPHELD | All three rate calculations verified |
| 23 | UPHELD | Values verified; add settling-time caveat |
| 24 | UPHELD | **Netlist quote fabricated** — string absent from file |
| 25 | UPHELD | ~75×, not ~1000× |
| 26 | UPHELD | Correctly identifies netlist as not wrong |
| 27 | UPHELD | Translator alarm overstated; U18.GND is covered |
| 28 | UPHELD | Broaden: no cap values specified anywhere |

**In-lens items the review missed, in priority order:**

1. **J18 Tag-Connect is a shorter skin path than USB.** `J18.GND` sits directly on GND_EEG (line 254) alongside `J16.2`/`J17.2`. A debug probe on a mains-powered laptop reaches both earlobes with no NT1 in the way. Every mitigation in finding 1 must cover J18 as well as J1.
2. **R16–R23 and R24 have no values.** These are the current limits in eight scalp paths and the reference path. Finding 1 assumed they were limiting. Specify them first.
3. **D2/R15 is a milliamp-level, blinking DC current loop across NT1** (line 208), not a signal-level crosser. Belongs at the head of finding 14.
4. **The two chargers' status-LED polarities are inconsistent and CHG_EEG's looks backwards.** Line 103: `R6.1 (R6.2 -> D1 anode, D1 cathode -> GND_EEG)` places the LED from `U3.STAT` to ground, so it illuminates when a tri-state STAT drives *high* — i.e. charge complete — whereas line 208 correctly places D2 from 3V3 down into `U8.CHG`, lighting while charging. One of the two indicates the opposite of the other. Also check that U3's STAT can source enough to light D1 at all, and note that a single GPIO cannot resolve a genuinely tri-state pin, which line 104 half-acknowledges.

---

## ADVERSARIAL REVIEW — 24 verdicts

Netlist read in full (502 lines). Two datasheet facts checked live; results noted inline. Where I could not verify, I say so rather than rubber-stamping the first reviewer.

**Summary: 14 UPHELD, 8 DOWNGRADED, 1 REJECTED-IN-PART, 1 UPHELD+UPGRADED. Plus 4 misses the first review did not catch, one of which outranks its own finding 1.**

---

### 1. No galvanic isolation, firmware-only interlock — **UPHELD, and UPGRADED in scope**

Every net checked and quoted correctly. Line 51 `J1.GND, J1.SHIELD` and line 260 `J1.GND, U1.GND` under `GND_MAIN`; line 256 `NT1.1` under `GND_EEG`; line 154 `U10.VREFN` on `AVSS_N2V5`; line 502 `[ ] Firmware blocks readings while PGOOD shows USB present`. The reviewer's trace is exact and the PGOOD-is-in-the-MAIN-domain argument is correct (`U8.PGOOD` line 215, U8 powered from `VBUS`/`VBAT_MAIN_RAW`, both MAIN).

Correction upward: the reviewer routed every wearer contact through a series resistor (R24, R26, R16-R23) and the ADS1299 clamp diodes. **Line 254 defeats that entirely:**

```
J5.GND, J18.GND, J16.2 & J17.2 (ear clip guards)
```

`J16.2` and `J17.2` are on `GND_EEG` with **no series element of any kind**. If those guard conductors contact the ear — and on a typical ear-clip electrode the guard is a second conductive jaw or a shield sleeve that does — then both earlobes are bonded directly to the node that traces to `J1.SHIELD` with zero ohms. That is one to two orders of magnitude lower impedance than every path the first reviewer analysed. Resolve what `J16.2`/`J17.2` physically are before anything else in this list; if they touch skin, they are the hazard, not the ADS1299 inputs.

Fix is proportionate and correct. The dock/cradle option is the right call for a term project — it also solves findings 13 and 14 at no extra cost.

### 2. Buffered variant unprotected; R16-R23 unvalued — **UPHELD, one number corrected**

Both halves verified. Line 345 `U19.IN+ (DNP)` sits inside `E_AF7_PINS` alongside `P1, P2, ... P7` with no series element; line 347-348 confirms R16 is on the output side (`E_CH1: R30.2 / U19.OUT (DNP), R16.1`). Lines 147/157 confirm `U19-U25.V+`/`V-` on `AVDD_P2V5`/`AVSS_N2V5`. R16-R23 have no value anywhere in the file; R26 is annotated `(>=270k current limit)` on line 288. Johnson-noise arithmetic checks out (64 nV/√Hz at 250 k, ~450 nVrms over 0.5-50 Hz).

**Correction:** the reviewer applies the 10 µA *normal-condition* limit to a *component-fault* scenario. A shorted buffer or open resistor is single-fault condition, where the DC patient-auxiliary-current limit is 50 µA, not 10 µA. So 47 k (53 µA) is marginally over the *fault* limit, not 5x over the normal one. ~100 k is the honest compromise: 25 µA worst-case fault, 40 nV/√Hz, ~285 nVrms — noticeable against the ADS1299's ~1 µVpp but not dominant. Write 100 k, not 47 k.

**The reviewer missed R24.** Line 302 `R24.1` on `REF_ELECTRODE` (left earlobe, `J16.1`) has **no value stated**, exactly like R16-R23, while its sibling R26 on the BIAS path is specified ≥270 k. R24 is the SRB1 reference path and is in the same hazard class. Add it to the same specification pass.

Caution on the "populate D3-D10" half of the fix (see finding 16): TVS diodes on an electrode line add leakage into a µV measurement. Specify <1 nA leakage or you will trade a safety margin for unusable data.

### 3. MCP73831 STAT drives ~5 V into an nRF GPIO — **UPHELD**

Netlist lines 101-104 quoted accurately, including the netlist's own hedge `(also read by MCU; STAT is tri-state/open drain)` — which *names* the problem and then does nothing about it, so it is not "handled elsewhere". MCP73831 STAT is tri-state (L charging / H complete / Hi-Z standby); MCP73832 is open-drain. `U3.VDD` is `VBUS` (line 28). The D1 polarity reading is right: `R6.2 -> D1 anode, D1 cathode -> GND_EEG` means D1 conducts when STAT is **high** = charge complete, while `D2.cathode` on `CHG_STAT_MAIN` (line 208) with anode to 3V3 means D2 conducts when CHG pulls **low** = charging. The two indicators genuinely mean opposite things.

Minor mechanism refinement: the node will not literally sit at 5 V — the nRF's internal pin-to-VDD ESD diode clamps it near 3.9 V and STAT then injects its drive current into `3V3_MCU` through that diode. The damage mode is ESD-structure overstress and rail pull-up, not overvoltage on the gate oxide. Same conclusion, same fix.

The MCP73832 swap is the right fix and is free (same SOT-23-5 pinout). Verify the reel marking — this is a real mis-order trap.

### 4. LM27762 incomplete — **DOWNGRADED (error/certain → open-item/certain), facts CONFIRMED**

I verified the pinout independently. TI's own datasheet pin list is `VIN, C1-, C1+, PGOOD, EN+, EN-, CPOUT, OUT+, FB+, GND, FB-, OUT-` — 12-pin WSON with thermal pad. So every structural claim stands: CPOUT exists and is absent from the netlist; there are two enables, not the one on line 110 (`U6.VIN, U6.EN [verify]`); PGOOD exists and is absent; FB+ and FB- each need a divider to GND and the netlist's line 161 (`U6.FB+ / U6.FB- -> feedback resistors per datasheet`) gives no designators, so ~6 BOM lines do not exist. Nothing in the netlist resolves this.

Why downgraded: lines 110, 143, 151, 159-161 carry four `[verify]` markers and the explicit sentence `copy from LM27762 datasheet [verify]`. The designer has flagged this section as unfinished. Listing it as "error/certain" next to finding 3 (a live overvoltage on a populated part) miscalibrates the list. It is unfinished work, not a mistake — but it is unfinished work that changes a footprint and a BOM, so it is still gating.

Two additions: PGOOD is **open-drain, active-low (logic 0 = power good)** — so finding 6's sequencing plan needs a pull-up and inverted firmware logic. And the abs-max margin point (5) is the genuinely new content here: at ±2.5 V there is only 500 mV of headroom on the 5.5 V AVDD-AVSS maximum, so a wrong FB resistor is destructive, not merely inaccurate. Keep that.

### 5. Iron-only: U6 and others unbuildable — **UPHELD and UPGRADED to blocker; list is INCOMPLETE**

You confirmed iron only, no hot air, no hotplate, on a couple-of-months timeline. This is not "error/likely" — it is the highest-probability project-killer after the safety item, because it gates layout, and a package change on a routed flex is not a rework. Move it above findings 3, 4, 6, 7.

Package claims are sound: LM27762 is DSS/WSON-12 only (confirmed above). LGA-12 and DSBGA-9 are not iron-solderable by any technique. QFN/WSON/TDFN with thermal pads on polyimide are not either — there is no back-side via field to heat through, and the reviewer's point that a hotplate would not have saved a double-sided flex is correct.

**The list is missing U14.** The netlist's pin set for U14 — `BCLK`, `LRCLK`, `DIN`, `SD_MODE` (line 426), `GAIN_SLOT` (line 476), `OUTP`/`OUTN` — is MAX98357A, which is TQFN-16 with an exposed pad (or WLP). That is a sixth part you cannot hand-solder, and it is populated, not DNP. Add it before you freeze the BOM.

The unipolar recommendation (fix 1) is correct and is the highest-leverage single change in this whole review: it deletes U6, the four phantom FB resistors, the CPOUT cap, the −3 V abs-max cliff, and a 2 MHz charge pump from the clean analog domain. One knock-on the reviewer did not state: going to +5 V/0 V makes the worst-case electrode fault voltage 5 V instead of 2.5 V, so re-run finding 2's resistor sizing at 5 V (100 k then gives 50 µA — right at the single-fault limit; use 150-220 k).

### 6. Sequencing + RESET/PWDN pull-ups — **DOWNGRADED in framing, UPHELD in substance**

Netlist quoted correctly: line 108-110 puts `U4.EN`, `U5.EN`, `U6.EN` all on `VBAT_EEG` with no sequencing; lines 139-140 confirm `R27.1 (RESET pull-up)` and `R28.1 (PWDN pull-up)` on `DVDD_ADS`.

**The overvoltage framing is wrong.** R27 and R28 pull to `DVDD_ADS` itself, and `U10.CLKSEL` (line 138) is on `DVDD_ADS`. These three pins rise *with* their own supply and never exceed it. Nothing is "high the instant DVDD appears" in any abusive sense. Also, CLKSEL **must** be high — `U10.CLK -> test pad only` (line 330), so there is no external clock and a pull-down would break the design. Lumping CLKSEL in as a datasheet violation is a misreading of guidance that is about not driving inputs from a *powered* domain into an *unpowered* part.

The real problem, which survives: the ADS1299 is released from PWDN and RESET the moment DVDD exists, while `AVDD_P2V5`/`AVSS_N2V5` are still near zero. I confirmed `VCAP1` genuinely requires **100 µF to AVSS** per the pin table, so line 279 (`U10.VCAP1 -> C16 (100 uF)`) is right as drawn — which means the LM27762, at ±250 mA, really is charging 100 µF plus C7/C8 plus its own CPOUT reservoir while DVDD is already up. The window is milliseconds, not microseconds. The pull-down change is correct, costs two resistors, and is worth doing.

Downgrade the U11-drives-SPI-into-unpowered-silicon half: nRF GPIOs are Hi-Z at reset and firmware cannot reach an SPI transaction inside the LM27762's soft-start. That path is theoretical.

### 7. CHG_STAT_MAIN indeterminate — **UPHELD**

Lines 206-212 quoted accurately, and the analysis is right: with `U8.CHG` open, the only pull-up is through a forward-biased D2 and R15, so the node settles roughly a diode drop below 3.3 V — 1.3-1.8 V against an nRF VIH(min) of 2.31 V. Indeterminate indefinitely.

Worth noting what *is* handled: the netlist's own note on lines 210-212 flags D2's other limitation (only lights with SW1 on) and even suggests reading CHG "through a level-safe buffer instead". The indeterminate-logic-level problem is genuinely not flagged. Line 216 specifies an internal pull-up for PGOOD and line 449 for BTN, so the omission on CHG_MAIN is an inconsistency, not a philosophy.

Internal pull-up is the correct fix and the LED behaves correctly with it (both ends at 3.3 V when idle → LED off). Series 10 k is cheap insurance. Proportionate.

### 8. U11.VBUS unconnected — **UPHELD**

Grepped: `U11.VBUS` appears nowhere in the file. `USB_DP`/`USB_DN` (lines 32-40) do include `U11.D+`/`U11.D-`. nRF52840 USBD requires VBUS for its internal USB regulator, and Nordic recommends grounding VBUS when USB is unused. So USB will not enumerate as drawn, and the data pins are dead copper running from the connector into clean-domain silicon.

The double-clamp ESD observation is the good part of this finding and is correct: `U1.GND` is on `GND_MAIN` (line 260) while U11's internal clamps reference `GND_EEG`, so a cable strike on D+ is clamped into both grounds and drives the discharge across NT1. Neither the netlist nor any `[verify]` addresses that.

One check to add: confirm your specific module actually breaks out VBUS — not all nRF52840 modules do, in which case USB device mode is off the table regardless and the "tie VBUS to GND, delete D+/D-" branch is forced.

### 9. EEG charge return through NT1 — **SPLIT: (a) UPHELD, (b) DOWNGRADED, fix INTERNALLY INCONSISTENT**

(a) is correct and important. `U3.VDD` on `VBUS` (line 28), `U3.VSS` on `GND_EEG` (line 250), `GND_EEG` → `NT1.1`/`NT1.2` → `GND_MAIN` → `J1.GND`. The full EEG charge current does cross a net-tie symbol that carries no current rating, on flex.

(b) is overstated and partly backwards. The alternate paths named cannot carry charge current — `R37`/`R38` are 4.7 k pull-ups, so a few hundred µA, not 500 mA. More importantly the reviewer did not check diode orientation: for current to flow `GND_EEG → GND_MAIN` through a signal net you need a forward junction in that direction, and pin-to-ground ESD diodes are oriented to clamp pins *below* ground, i.e. the wrong way. The realistic consequence of an open NT1 is that **charging simply stops**, not that parts die. And note the irony the reviewer missed: an open NT1 *floats the EEG domain*, which removes finding 1's galvanic path. The failure mode is bad for charging and neutral-to-good for the wearer.

**The proposed fix contradicts the design and finding 1.** "Run the EEG charge return as its own dedicated trace from the GND_EEG star point to J1.GND" creates a *second* permanent hard bond between the domains, violating line 499 (`[ ] GND_EEG and GND_MAIN only joined at NT1`) and *lowering* the impedance of the exact path finding 1 calls a blocker. Do not do this. The consistent fix is finding 12's: cut the EEG charge current to ~150 mA via R5, at which point a 1-2 mm NT1 outside the bend zones is comfortable and no second bond is needed.

### 10. U9 fuel gauge VDD — **UPHELD and STRENGTHENED**

Lines 171 (`U9.CELL` on `VBAT_MAIN_RAW`) and 225 (`U9.VDD` on `VSYS_MAIN`) confirmed. The part-identification argument is stronger than the reviewer made it: lines 241-242 list `U9.QSTRT -> GND_MAIN` and `U9.CTG -> GND_MAIN`, and QSTRT + CTG + address `0x36` (line 420) is MAX17048/49 and nothing else. MAX1704x is powered from CELL and has **no VDD pin**. So `U9.VDD` is invented.

Note that this collapses the finding into one action: delete `U9.VDD`, and the gauge is then permanently powered from CELL, which is exactly the behaviour the reviewer wanted. Also check MAX17048's CELL abs max against finding 22's no-battery case.

### 11. U17.VLED / U17.GND straddle domains — **UPHELD, fix refined**

Lines 490-491 are verbatim as quoted (`U17.VLED -> VSYS_MAIN [verify]` / `U17.GND -> GND_EEG`), and line 253 corroborates `U17.GND (DNP)` under `GND_EEG`. Pulsed LED current sourced from MAIN and returned through the clean plane is drawn wrong. DNP, so it costs nothing to fix now — which is the argument for fixing it now rather than a reason to defer.

Refinement: `0x57` (line 420) is MAX3010x, whose VLED minimum is ~3.1 V. So the reviewer's "VBAT_EEG, or 3V3_MCU" needs narrowing — `VBAT_EEG` at a depleted 3.0 V is below the minimum, so `3V3_MCU` is the only workable EEG-side option, and that puts LED current bursts on the MCU rail. Moving the whole PPG into MAIN with a level-shifted I2C is the cleaner answer if you ever populate it.

### 12. Two uncoordinated chargers on VBUS — **DOWNGRADED (error/likely → risk/likely)**

Topology confirmed: `U3.VDD` and `U8.IN` both on `VBUS` (lines 28-29). Missing values confirmed: R5 (line 99), R11/R12/R13 (lines 198-200) all unvalued. MCP73831 has no input current limit; BQ2407x does. All true.

Why downgraded: line 202 already reads `U8.EN1, U8.EN2 -> set for 500 mA/ILIM mode per datasheet [verify]`, so the USB100-by-accident scenario is a strawman — the intent is stated, only the strapping is unresolved. And the failure mode is gentler than described: as VBUS droops, the MCP73831 loses headroom and reduces current on its own (it is a linear pass element), so you get sag and slow charging rather than collapse-retry oscillation. This is a value-selection item on resistors that are already blank, not a topology error.

Keep the actions: R5 for ~150 mA, explicit EN1/EN2 strapping, R11 inside the 590 Ω-8.9 k window, R13 in the TMR window or TMR open for defaults, F1 sized for the sum.

### 13. MCP73831 has no power path — **UPHELD**

Lines 59-64 confirm `VBAT_EEG_RAW` = `J2.+` + `U3.VBAT` + `SW1.A_COM` — cell, charger output and system load on one node. MCP73831 terminates on VBAT current falling below a PROG-derived threshold and cannot separate load from cell current. Contrast with `U8.OUT` → `VSYS_MAIN_PRE` (lines 218-221), a genuine separate SYS output. The asymmetry between the two domains is real and only one of them is right.

Fix is correct and proportionate, and it is the same action as finding 1 and finding 14: charge off-head, switched off. Three findings, one dock. The warning against a series diode is well taken given U6's 2.7 V VIN minimum.

### 14. Thermal sensing — **UPHELD, one mechanism corrected**

Line 201 quoted correctly (`U8.TS -> R14 (10k NTC or fixed 10k) -> GND_MAIN [verify]`), and a fixed 10 k reading as a permanent 25 °C would silently disable thermal protection — that is the real hazard in that line, and the `[verify]` does not catch it because a fixed 10 k is offered as an acceptable option. MCP73831 genuinely has no TS pin (5-pin SOT-23: VDD, VSS, VBAT, STAT, PROG), so the EEG cell has no thermal cutoff at all. Dissipation arithmetic is right.

**Correction:** MCP73831 has internal thermal regulation, so 0.7 W in a SOT-23 produces derated charge current, not a runaway part. The concern is not the IC dying, it is 0.7 W of sustained heat bonded to a pouch cell inside a headpiece. Same fix (cut R5), less drama.

The "TS shorted to ground = hot region = charging stops" claim I could not verify and it is worth checking, because if a low resistance instead *disables* TS on your specific BQ2407x variant, the failure is silent rather than obvious.

Severity note: keep this high. The cheapest credible mitigation is again the dock — a cell that fails while charging on a desk is an incident; the same cell failing on a scalp is not.

### 15. The DGND parenthetical — **UPHELD**

Line 251 verbatim: `U10.DGND (joined to AVSS side per datasheet - bipolar mode: DGND is 0 V)`. Placement under `GND_EEG` is correct; the parenthetical is self-contradictory and the dangerous half is the half a builder acts on. DVDD−DGND = 5.8 V against a 3.9 V maximum if anyone follows it. Best cost-to-benefit item in the entire review.

One reassurance for the builder: the *net membership is correct* and the author almost certainly meant "DGND joins the analog ground plane, not a separate digital ground". Nothing needs rewiring — just delete the phrase.

### 16. Four ADS1299 items — **MOSTLY UPHELD; item (5) REJECTED as stated; (6) DOWNGRADED**

I verified the pin table independently. Confirmed: **VCAP1 = 100 µF to AVSS** (so line 279 is right as drawn), **VCAP2 = 1 µF**, **VCAP3 = a parallel combination to AVSS** (line 281 has only `C18 (1 uF)`, so a second cap is missing), and **VREFP requires a 10 µF minimum to VREFN** while `C20`/`C21` (line 276) carry no values. Items (1) and (2) stand.

(3) stands — line 138 hard-ties `U10.CLKSEL` to `DVDD_ADS` with no resistor. (4) stands — line 331 `U10.GPIO1..4 -> TP1..TP4` leaves four CMOS inputs floating. Cheaper alternative the reviewer missed: configure GPIO1-4 as *outputs* in the register map at init and you need zero resistors. Keep the test pads either way.

**(5) REJECTED as stated.** Line 332 reads `U10.RESV1 -> per datasheet [verify]`. The reviewer replaces a correct `[verify]` with an unverified assertion ("connect directly to DGND"). RESV pin treatment differs across the ADS129x family, some variants want a tie to DVDD, and a wrong tie on a reserved pin can be destructive. An unverified instruction on a reserved pin is strictly worse than the `[verify]` it deletes. Leave the `[verify]`, read the pin table, then write the answer down.

**(6) DOWNGRADED to note.** The reading is right — `R34-R36` are DNP so `IN5P`-`IN7P` float through populated `R20`-`R22`, and `IN8P` reaches only a test pad. But the zero-cost mitigation is powering channels 5-8 down in the register map, not eight DNP 0 R links to `AVDD_P2V5`. Take the firmware option and document it.

(7) D3-D10: agreed in direction, but see my caution under finding 2 — specify sub-nanoamp leakage TVS or you will trade safety for signal. The ±1000 V HBM figure I could not verify; the argument does not depend on it.

### 17. SW1 DPDT — **DOWNGRADED on inrush, UPHELD on creepage, fix DISPROPORTIONATE**

Misread to correct: the reviewer writes "SW1.B_ON closes into C12/C13 plus C63-C78". `C12.1, C13.1` are on `VSYS_MAIN_PRE` (line 220), the **source** side of the switch — they supply the inrush, they are not part of the load. The actual switched capacitance is `C63-C78` (16 LED caps, typically 0.1 µF each), `C79`, `C80-C82`, `C85/C86` plus U14's bulk: order 10-50 µF, not "tens of amps for microseconds". A few amps for a few µs into tens of µF is what every consumer device does on every power-on; slide-switch contact welding from that, over a few hundred cycles, is not a realistic failure. **Downgrade to style.**

The creepage half is the real finding and I uphold it: two Li-ion positives in one plastic body, millimetres apart, on a sweaty head, with the only backstop a ~3 A DW01A overcurrent. That is a genuine risk and the reviewer is right to raise it.

**The fix is disproportionate given finding 5.** Replacing the DPDT with two P-FET load switches plus gate RCs adds parts and a new failure surface to an iron-only, two-month build, to solve an inrush problem I just downgraded. The proportionate fix for the risk that actually exists: **use two separate single-pole switches, physically separated**, one per domain. Cheaper than the FETs, no new silicon, solves the creepage outright, and lets you sequence the domains by hand. Keep the firmware advice about holding `LED_DATA_3V3` and the I2C lines inactive until MAIN is confirmed up.

### 18. No fuse or PTC on either cell — **DOWNGRADED in wording, UPHELD in action**

Confirmed: F1 is on `VBUS_RAW` only (lines 21-23), neither cell has a series element. The R4/R10 analysis is correct — DW01A CS resistors are protection/filter, not sense elements, so the threshold is not tunable. ~3 A trip estimate is reasonable for an FS8205A at ~50 mΩ total against a ~150 mV internal threshold, though it needs your specific variant.

"3 A will vaporise copper" is wrong. 3 A through a typical few-hundred-mA flex trace is roughly 2x its 10 °C-rise rating — it runs hot and can scorch polyimide, but vaporisation needs far more. The corrective action is unchanged and correct: a PTC per cell sized just above real peak load, plus verifying cell-current traces survive the trip current for the trip delay. Note the cheaper route: buy cells with integral PTC/protection and keep the DW01A as a second layer.

Cross-reference: see finding 22 — the MAIN side's *normal* current, not its fault current, is the sizing problem.

### 19. J18.VCC back-feed — **REJECTED IN PART, remainder DOWNGRADED to note**

Line 132 confirms `J18.VCC (Tag-Connect VTref)` on `3V3_MCU`. But the cell-charging conclusion is wrong and the reviewer half-admits it. `U4.IN` is on `VBAT_EEG` — the **switched** rail (`SW1.A_ON`, line 108). The cell is on `VBAT_EEG_RAW`, on the far side of an open switch. Back-fed current reaches `VBAT_EEG` and stops there. "Into the cell" requires the switch to conduct while open, which is not a thing. **Reject the battery-charging claim.**

The back-powering half is real and worth a line in the bring-up notes, and there is a better version of it than the reviewer gave: 3.3 V minus U4's body diode leaves `VBAT_EEG` at ~2.7 V, which is exactly the LM27762's VIN minimum. So a debugger-powered board brings the ADS1299 analog rails up right at the edge of spec and you get *plausible but wrong* EEG data rather than an obvious dead board. That is the evening you would lose. The 1 k series resistor on VTref is trivial — do it.

### 20. Cross-domain I2C — **SPLIT: (a) DOWNGRADED, (b) UPHELD with mechanism corrected, fix DISPROPORTIONATE**

Nets confirmed: `R37.1, R38.1 (I2C pull-ups)` on `3V3_MCU` (line 130); `I2C_SDA` reaches `U9.SDA, U15.SDA` (MAIN) and `U16.SDA` (EEG) on line 417. Line 267-268's note is indeed a description, not a mitigation.

(a) **Downgraded.** Two 4.7 k pull-ups can inject at most ~550 µA total into `VSYS_MAIN`. WS2812s need >3.5 V to do anything, U14 and U15 have UVLOs well above what 550 µA can hold up against their own quiescent draw. "Expect LEDs glowing, and audio or haptic pops" is not physically available at that current. The real concern is leakage into U15's I/O structures and the absence of a clean "MAIN is off" state — worth series resistors and a firmware liveness check, not alarm. Also note finding 10 removes U9 from this picture entirely, since it ends up permanently powered from CELL.

(b) **Upheld, mechanism sharpened.** ~700 µA per line returning through NT1 into the clean ground is real, but 400 kHz switching is far outside the 0.5-50 Hz measurement band and couples poorly. The mechanism that actually bites you is the **envelope**: if firmware polls the fuel gauge at, say, 10 Hz, you get a 10 Hz artifact sitting in the alpha band. That is the argument for blanking, and it makes the fix free — poll rarely, poll between conversions.

**Fix disproportionate:** an I2C isolator or a second TWIM with MAIN-referenced pull-ups is real cost and board area on an iron-only flex. Take the minimum the reviewer lists (series resistors at the crossing, firmware liveness gate, blanking windows) and skip the isolator.

### 21. VBAT_EEG_SENSE — **DOWNGRADED to note/style, one good catch retained**

Confirmed: R7, R8, C10 have no values (lines 112-118). The three-constraint analysis is correct and the numbers check out: 4.2 V/20 k = 210 µA; 1 M/1 M gives 500 k source, which needs TACQ = 40 µs on the nRF52840 SAADC; 2:1 puts full charge at 2.1 V, inside the 1/4 gain range against the 0.6 V reference.

But this is "fill in three blank values", in a netlist where essentially nothing has values. It is not a *risk*, it is unfinished BOM work, and flagging it at the same tier as finding 7 inflates the list. The genuinely valuable half is the brownout observation: the LM27762 needs VIN ≥ 2.7 V, so the analog front end browns out before the MCU does, and the crown records garbage instead of stopping. Keep that, and put the 3.3 V cutoff in the firmware notes.

### 22. VSYS_MAIN near 5 V with no cell — **DOWNGRADED on the abs-max half, UPGRADED on the load-step half**

Nets confirmed (lines 218-234). The reviewer was honest to mark this needs-datasheet, and that is the right posture. But the likely answer narrows the finding considerably: BQ2407x-class power-path outputs regulate SYS to roughly 4.4 V with no battery, not 5 V, and at 4.4 V a MAX98357A (abs max 6 V) and a DRV2605L (abs max ~5.75 V) are comfortable. So "the whole MAIN domain runs at or near its limit" is probably not true. Check `U8.OUT`'s no-battery regulation value first; if it is ~4.4 V, most of this finding closes. The one part worth a real look is `U9.CELL`'s abs max, since finding 10 leaves the gauge permanently attached to a node the charger drives with no cell present.

**The second half is understated and matters more.** 16 WS2812B at full white is 60 mA each, not the reviewer's implied ~37 mA — that is **~960 mA**, not 600. So the MAIN side draws close to 1 A *in normal operation*, through a slide switch pole, through Q2's ~50 mΩ, and through flex traces, against a DW01A that does not trip until ~3 A. That reframes findings 17 and 18: the current problem is the steady-state load, not the µs inrush or the fault case. Actions: ≥100 µF low-ESR local to the LED cluster, specify C79, size the switch and every MAIN cell-current trace for 1 A, and — cheapest by far — cap total LED brightness in firmware. A global brightness ceiling of 25% turns a 1 A problem into a 250 mA one for free, and on a headpiece nobody will notice.

### 23. U13 pin set — **DOWNGRADED; the /OE claim is an overreach**

The rail observations are correct and good: `U13.VCC` is `VSYS_MAIN` (line 226), which is 3.0 V on a depleted cell and ~4.4 V with USB in, so `LED_DATA_5V` (line 430) and the "3V3 → 5 V" framing are both wrong, and a 74AHCT1G125 (4.5-5.5 V) would be out of spec across most of the discharge curve. The rename and the "pick a 2-5.5 V variant" advice both stand. The WS2812 VIH = 0.7 × VDD analysis is right, and the conclusion that the shifter is genuinely needed but not for the stated reason is a nice catch.

**But the headline claim is an overreach.** The netlist lists `VCC`, `GND`, `A`, `Y` — and that is a *complete and valid* pin set for a 74LVC1G34 or 74LVC1G17, single-gate buffers with no output enable, which are entirely normal choices for exactly this job. The reviewer assumed a 1G125 and then reported its missing pin as a netlist defect: "the part will sit hi-Z and the LEDs will do nothing" is only true for a part nobody has confirmed is in the BOM. Correct framing: resolve U13 from the BOM; **if** it is a 1G125, add `/OE -> GND_MAIN`; if it is a 1G34/1G17, the netlist is already complete. Downgrade from "pin set is incomplete" to "part unresolved".

### 24. Documentation and BOM inconsistencies — **UPHELD, two sub-items DOWNGRADED**

(1) `Q1_DRAIN_EEG` with the single member `Q1.D` (lines 85-86) and no MAIN equivalent: confirmed, real ERC-flagging asymmetry. Upheld.
(2) R4 annotated `2k` (line 90) while R10 has no value (line 195): confirmed. Upheld — and it is the same omission class as R16-R23, R24, R5, R11-R13, C20, C21, C79, R7, R8, C10.
(3) `DW01A_CS_EEG` named while MAIN routes `R10.2 -> U7.CS` inline: confirmed, and making the two chains literally diffable is good advice for a design where one chain has a bug the other does not.
(4) ITERM row: **downgraded** — line 200 already carries the netlist's own note `(BOM row lists "ITERM" - should read TMR)`. Self-flagged. Whether to delete or rename needs the datasheet; do not delete a BOM row on an unverified claim.
(5) `U6.GND/PGND [verify]` resolving to GND plus thermal pad: consistent with the pinout I confirmed. Minor, already `[verify]`-tagged.

The closing advice — one reconciliation pass against the BOM before ordering — is the most valuable sentence in the entire review. This list adds a CPOUT cap, four FB resistors, a 0.1 µF on VCAP3, a ≥10 µF on VREFP, a CLKSEL resistor, series resistors on three status GPIOs, two NTCs, two PTCs, and ≥100 µF of LED bulk. On a two-month clock a second parts order is the thing most likely to cost the deadline.

---

## What the first review missed

**M1. `J16.2` / `J17.2` on `GND_EEG` with no series element (line 254) — highest severity in the file.** Detailed under finding 1. This outranks finding 1 as written, because it bypasses every current-limiting resistor that finding's analysis depends on. Resolve what those guard conductors physically touch before anything else.

**M2. The bone-conduction speaker and the LRA are GND_MAIN-referenced conductors pressed against the wearer's skull.** `SPK_P`/`SPK_N` (lines 462-473) come off `U14.OUTP`/`OUTN` — a class-D bridge swinging to `VSYS_MAIN` rails at up to ~1 A, with `U14.GND` on `GND_MAIN` (line 263), i.e. bonded to `J1.GND` and `J1.SHIELD`. Same for `LRA_P`/`LRA_N` into `J8`. A bone-conduction transducer is *designed* to press against bone, and an LRA is a bare metal can. If either housing is conductive and unpotted, those are far higher-energy wearer contacts than any electrode in the review — low impedance, amps available, and referenced to the USB ground. The review confined itself to Lens 1's section list and did not notice that section 8 puts two more conductors on the wearer. Confirm both transducers are fully insulated from skin, or treat their enclosures as applied parts.

**M3. R24 is unvalued.** Detailed under finding 2. The reviewer specified R16-R23 and cited R26 as the good example, and walked past the reference electrode sitting between them.

**M4. U14 is unbuildable with an iron.** Detailed under finding 5. A populated TQFN-16 with an exposed pad, missed because it lives in section 8.

## What is correct and should be left alone

`U10.DGND` net membership (line 251 — only the comment is wrong). `U10.DAISY_IN -> GND_EEG` (line 329). `U10.START` with `R29` pull-down (line 326) — the one control pin whose default state is right. `VCAP1 = 100 µF`, `VCAP2 = 1 µF`, `VCAP4 = 1 µF` to AVSS, all as drawn and all confirmed against the pin table. `U9.CELL` on `VBAT_MAIN_RAW`. `U16.CS` high for I2C mode and `U16.SDO/SA0` to ground for 0x18 (lines 128, 419). Differential speaker output with neither side grounded (line 473). `U8.OUT` as a genuine power-path output. The electrode guard-trace-plus-plane scheme (line 384). And the domain split itself is a sound instinct — the findings are about where it leaks, not whether it was the right idea.

## Suggested action order for a two-month, iron-only build

1. **M1** — resolve `J16.2`/`J17.2`. One measurement with a multimeter.
2. **Finding 5** — freeze packages. Unipolar, delete U6, respec U8/U9/U14/U15/U16 or commit to partial PCBA. Gates layout.
3. **Finding 1 + 13 + 14** — decide charging is off-head in a dock. One decision closes three findings and removes the ethics-submission problem.
4. **M2** — confirm the transducers are insulated.
5. **Finding 15** — delete the DGND parenthetical. Thirty seconds.
6. **Finding 3** — MCP73831 → MCP73832.
7. **Finding 2 + M3** — pick R16-R24 at 100 k (150-220 k if you go unipolar) and write the fault current into the notes.
8. **Finding 22 second half** — cap LED brightness in firmware, add LED bulk, size the MAIN current path for the real load.
9. **Finding 24** — one BOM reconciliation pass, then order once.

Sources: [LM27762 datasheet (TI, via Octopart)](https://datasheet.octopart.com/LM27762DSSR-Texas-Instruments-datasheet-150873029.pdf), [LM27762 product page](https://www.ti.com/product/LM27762), [ADS1299-x datasheet SBAS499C](https://www.ti.com/lit/gpn/ADS1299), [ADS1299 pin functions (via Octopart)](https://datasheet.octopart.com/ADS1299IPAG-Texas-Instruments-datasheet-17020782.pdf)

---

No finding in this review misquotes the netlist — I checked every cited line, and every datasheet quote against SBAS499C. The failures are in severity calibration and in three fixes.

---

## Verdicts

**1. Ear-clip pin 2 on GND_EEG — UPHELD (blocker, reclassified to needs-mechanical)**
Netlist line 254 is exactly as quoted: `J5.GND, J18.GND, J16.2 & J17.2 (ear clip guards)`, and GND_EEG→`NT1.1` (256) meets `NT1.2` (265) on GND_MAIN, which carries `J1.GND, J1.SHIELD` (51, 260). Chain confirmed, zero series impedance.
Correction: the netlist's own label is **"(ear clip guards)"** — it does not claim pin 2 is a skin contact. So this is an unverified mechanical assumption about a patient-connected part, not a stated wiring error. That still justifies blocker, because it must be resolved before the harness is ordered and it is on both ears. Fix is right as written.

**2. R16-R23 / R24 unvalued — UPHELD (blocker/certain)**
Confirmed: lines 311-318 list `R16.2 -> U10.IN1P` … `R23.2 -> U10.IN8P` with no values; `R24.1`/`R24.2` (302, 305) likewise; `R26.1 (>=270k current limit)` (288) is the only valued resistor in the subsystem. Datasheet verbatim: *"The value of RFilt has a minimum set by technical standards for medical electronics"*; Abs-Max note 2: *"Input pins are diode-clamped to the power-supply rails"*; Figure 74 does use 4.99 kΩ with a signal generator. All arithmetic checks (2.5 V/4.99 k = 501 µA; 100 k → 25 µA; 40.7 nV/√Hz at 100 k; 300 pA × 100 k = 30 µV; 100 k vs 1 GΩ = 0.01 %).
One correction: their fallback **"drop to 47 kΩ"** gives 2.5 V / 47 k = **53 µA**, which breaks the 50 µA single-fault DC patient-auxiliary limit their own argument is built on. Floor is 50 kΩ, not 47 kΩ. Specify 100 kΩ and leave it alone.

**3. Buffers delete the series resistance — UPHELD (blocker/certain), and stronger than stated**
Lines 341-348 confirm the parallel wiring. Note it is worse than they say: even if `R30` (0R) stays fitted alongside `U19`, the pogo node is still on `U19.IN+` with nothing in series — the hazard exists in *any* build where a buffer is populated, not only when R30 is DNP. The datasheet backs deletion verbatim (§10.2.2: no buffer needed, 1 GΩ min DC input impedance, 300 pA bias). Delete U19-U25 and C43-C49: it is a safety fix and it removes 7 fine-pitch parts from an iron-only build.

**4. Reference and BIAS across the head — DOWNGRADED: blocker/certain → risk/style**
Netlist quotes accurate (294-306). But: (a) reference on one earlobe and bias on the other is the *default* arrangement in widely used research/hobby EEG hardware, so "standard EEG practice puts them at adjacent sites" is not supportable as written; (b) the finding itself concedes it "reduces rather than removes" and that the real control is #2; (c) patient-auxiliary-current limits exist precisely because you cannot control which electrode pair a fault uses — with 100 kΩ legs the worst case is bounded at tens of µA whichever side J17 is on; (d) relocating J17 is a mechanical redesign of the crown. Keep as optional. Do not gate the build on it.

**5. Worn while charging — UPHELD (blocker/certain)**
Confirmed: checklist line 502 `[ ] Firmware blocks readings while PGOOD shows USB present`. BIASREF_INT = (AVDD+AVSS)/2 = 0 V = GND_EEG in bipolar mode, so the body is driven to USB ground. Two additions that strengthen it: `U3.VBAT` (61) and `U8.BAT` (168) are **pre-SW1**, so switching the crown off does not break the path; and with U6 unpowered the rails collapse and U10's input clamps hold SRB1 near GND_EEG, so R24 → left earlobe still reaches USB ground through a clamp diode.
One correction: 160 µA is the Y-cap *available* current, not what flows — the body-to-earth impedance divides it. Still tens of µA and still above the normal-condition limit. Blocker stands, fix is proportionate.

**6. CFilt topology — DOWNGRADED: error/certain → documentation error (certain) + footprint omission (risk)**
Line 319 reads `Optional RC (DNP): C34-C41 from each INxP to AVSS/GND per TI ref [verify]` — **DNP and already flagged [verify]**. Because nothing is fitted, the first build has no input filter at all, so the "50 Hz instead of alpha" consequence does not apply to the board as assembled. What *is* certain is that the note recommends the topology TI explicitly advises against (quote verified verbatim, and Figure 73 does draw CFilt from each INxP to the SRB1 node). What is *real* is that differential-cap footprints must exist now, because you cannot add them later on flex.
Fix correction: their claim that the eight caps in parallel on the reference leg are **"matched and harmless" is wrong** — 8 × 2.2 nF = 17.6 nF into R24 = 100 kΩ is a ~90 Hz pole on the *shared* reference node, which couples all eight channels through a common frequency-dependent impedance. Use 470 pF-1 nF instead (1.7-3.8 kHz differential, 420-850 Hz on the reference leg). Their 360 Hz arithmetic for 2.2 nF is correct.

**7. MISC1.SRB1 vs IN8N — UPHELD on the incompatibility (error/certain); FIX REJECTED**
MISC1 bit 5 verified verbatim: *"This bit connects the SRB1 to all 4, 6, or 8 channels inverting inputs"* — one global bit, no per-channel control. Galvanic path through the silicon is real.
Softening: the note is labelled `ALT (optional eye-tracking channel)` (323), so read charitably it offers an alternative montage; it needs one sentence saying the two are mutually exclusive.
Fix rejected: the R48-R54 REF_BUS scheme (7 DNP resistors + relocating every CFilt) is unnecessary. §10.2.2 says a referential montage *"allows calculation of the waveforms that would have been measured in a sequential montage by finding the difference between two electrode waveforms which were measured with respect to the same electrode."* Put both temple islands on two SRB1-referenced **positive** inputs and subtract in firmware. Zero parts, no montage change, no CFilt rework, every lead stays individually current-limited.

**8. VCAP3 missing 0.1 µF — UPHELD (error/certain)**
Pin 55 verbatim: *"Connect a parallel combination of 1-μF and 0.1-μF capacitors to AVSS."* Line 281 lists only `C18 (1 uF)`. Both Figure 77 and Figure 78 cap rows show the pair. VCAP1/2/4 are correct as listed. Fix correct.

**9. Analog decoupling returns — UPHELD (error/certain)**
Conventions line 10 (*"Decoupling caps sit between the listed rail and the local ground"*) plus line 146 (`C22-C33 (AVDD group)`, no return named) is the defect. All §11 quotes verified verbatim, including the star-connect and 10 µF + 0.1 µF sentences. Three corrections: (a) `C7.1` and `C8.1` carry **no values either**, so the ask is "specify C7 = 10 µF and add 0.1 µF", not "there is no bulk"; (b) their pin-by-pin list assigns fewer than the twelve caps C22-C33 names — assign all twelve so the BOM reconciles; (c) do not blanket-redirect everything to AVSS — `C8` on AVSS_N2V5 returning to GND_EEG is *correct*, a negative rail wants decoupling to 0 V. Zero-cost netlist edit otherwise.

**10. IN5P-IN8P float — UPHELD (error/certain)**
Confirmed: `E_FZ_PINS (optional island, DNP)` (365) etc. put R34-R36 unfitted while R20-R22 appear unqualified in the section-5 list (315-317); `E_CH8 spare / R23.1 -> test pad` (380-381). Footnote (2) and §10.1.1 both verbatim. Use **0R**, not 10 k — the datasheet says "directly to AVDD". Drop their "floating traces beside live electrode traces" point: by their own premise those islands are unpopulated. Real consequence is four railed channels plus a corrupted bias derivation if their BIAS_SENSP bits are set — which their fix correctly covers.

**11. GPIO1-4 on bare pads — UPHELD (error/certain)**
Line 331 confirmed; all three datasheet quotes verbatim. Cheap, do it. Addition: `U10.CLK -> test pad only` (330) does **not** need a pull-down — Table 6 shows CLK is 3-state with CLKSEL = 1, CLK_EN = 0. But keep CLK_EN = 0, or a 2.048 MHz square wave appears on a pad in the electrode region.

**12. CLKSEL hard-tied — UPHELD (error/certain on compliance; low practical risk)**
Line 138 confirmed, footnote (1) verbatim. Their daisy-chain parenthetical checks out, contrary to my first read: Table 6 gives *"Output: internal clock oscillator"* for CLKSEL = 1 / CLK_EN = 1, and §10.1.4 says *"one device must be set as the master for the clock source ... brought out of the device by setting the CLK_EN register bit to '1'."* (The pin table's "Digital input" for CLK is a datasheet inconsistency; Table 6 governs.) Three footprints — do it, mainly for the #22 escape hatch.

**13. RESV1 — DOWNGRADED: error/certain → answered [verify] + omission note**
Line 332 reads `U10.RESV1 -> per datasheet [verify]`. That is the marker working, not a defect; counting it as an error inflates the tally. The *answer* is correct and worth keeping (pin 31 *"Reserved for future use, connect directly to DGND"*, drawn to DGND in Figure 78). The pin 64 / 27 / 29 no-connect point is a genuine omission — keep that half at note level.

**14. Power sequencing — DOWNGRADED (error/certain → risk/likely), and the fix rests on an unverified pin**
Netlist quote accurate (108-110). Recommended Operating Conditions verbatim: AVDD − DVDD MIN −2.1 V. But:
- **DVDD_ADS has no voltage anywhere in the netlist** (134-140 name none). The −3.3 V figure is the reviewer's assumption. If DVDD_ADS is 1.8 V (supported; DVDD min 1.8 V) the worst case is −1.8 V and there is **no violation at all**. Resolve the rail voltage before acting. (Caveat if you consider 1.8 V: nRF52840 VIH = 0.7 × 3.3 V = 2.31 V, so DOUT at 1.8 V will not read reliably — you would need level shifting, which is why 3.3 V is probably right and the finding probably applies.)
- −2.1 V is a *Recommended* condition. The Abs-Max table has no AVDD−DVDD entry (only AVSS-to-DGND −3 to 0.2 V, DVDD-to-DGND −0.3 to 3.9 V). A few-ms ramp excursion is a spec deviation, not a damage mechanism. Hence risk/likely.
- **Their fix drives U5.EN from U6.PGOOD, and I cannot verify the LM27762 has a PGOOD output.** No datasheet for it is available to me and they cite none — mark **UNVERIFIED** and do not build a sequencing scheme on it. A fix needing no unverified pin: RC-delay U5.EN (220 kΩ from VBAT_EEG + 1 µF to GND_EEG ≈ 200 ms), or a SOT-23 supervisor on AVDD_P2V5 gating U5.EN.
- R27/R28 pull-up → pull-down is sound and upheld (§11.1: *"Before device power up, all digital and analog inputs must be low"*). State the tradeoff: PWDN held low means the 100 µF on VCAP1 does not start charging until release, so the start-up wait moves rather than disappears.
- The U6 pin-name mismatch is already carried by the netlist's own `[verify]` markers (110, 143, 151, 159-161) — not an unflagged error.

**15. BIAS network and VREFP values — UPHELD (error/certain)**
Lines 274-292 confirmed unvalued. Figure 38 verified: `REXT 1 MW`, `CEXT 1.5 nF`, *"Typical values"*, 220 kΩ at each PGA output. VREFP pin verbatim: *"Connect a minimum 10-μF capacitor to VREFN."* Band-limiting quote and R3 = 36.85 kΩ verbatim. Loop-gain and 106 Hz arithmetic correct. Two citation corrections: **Figure 25 shows 10 µF only** — the 10 µF + 0.1 µF pair is in Figures 77/78; and BIASREF_INT is **CONFIG3 bit 3** (§9.3.2.4.5's "CONFIG2" is a datasheet error — use the register map). Their 330 kΩ-vs-220 kΩ flag is genuine and treating it as a range is the honest call.

**16. C16 dielectric — UPHELD (error/certain)**
Line 279 `U10.VCAP1 -> C16 (100 uF)` with no dielectric; §11 ferroelectric passage verbatim; J6 bone conduction and J8 LRA confirmed in section 8. Additions: tantalum is polarized — the netlist's orientation is already right (`C16.2` on AVSS_N2V5, line 155); derate voltage ≥2×; and check leakage, since VCAP1 is fed through kΩ-class internal resistors (R1 = 9.8 kΩ, Figure 25). Their shorted-electrode + 100 Hz tone acceptance test is free and exactly right.

**17. Dry-electrode offsets vs gain — UPHELD (risk/certain), no corrections**
Equation 5 (±VREF/gain) and Equation 4 both verified; gain 6 and 8 exist; headroom numbers correct. The lead-off contact-impedance-at-don-time suggestion is the highest-value firmware item in the whole review.

**18. PD_REFBUF — UPHELD (risk/certain)**
CONFIG3 reset = 60h, PD_REFBUF reset 0h, and *"By default, the device wakes up in external reference mode"* — all verbatim. 0xE0 is the correct value. Documentation-only, correctly scoped.

**19. BIASIN left open — UPHELD on the omission (risk/certain); FIX CORRECTED**
All quotes verified, including *"The BIASIN pin is primarily used for routing the bias signal to any electrodes in case the bias electrode falls off"*, the BIASREF float permission, *"in a referential montage, only use one lead-off current source with the reference electrode"*, and the power-up BIAS-lead-off caveat.
Do **not** put 100 kΩ in the BIASOUT→BIASIN link. §9.3.2.4.1 says the signal is *"either be fed after filtering or fed directly into the BIASIN pin"*; when the MUX routes BIASIN out, it leaves through that channel's own INxP pin, which already carries its RFilt. The 100 kΩ adds nothing to patient limiting and directly weakens bias authority at 50 Hz — the thing #15 already warns is marginal with R26 = 270 kΩ plus a dry ear clip. Use 0R with a DNP filter footprint.

**20. Guard on GND_EEG — UPHELD (risk/certain)**
Line 384 and the GND_EEG membership (251-254) confirmed; §11's return-current sentence verbatim. Two omissions from their own safety frame: (a) a BIASOUT-driven guard abraded anywhere near a pogo pin shorts BIASOUT to an electrode and **bypasses R26** — so a driven guard must be an internal flex layer, never a surface trace in the island region; (b) one guard net shared by eight traces cross-couples the channels and adds its capacitance to the bias amp's load, inside the #15 loop — check stability. Their SRB1-symmetry point is correct and free; their "loading is negligible" parenthetical is correct.

**21. Seven paralleled pogo pins — DOWNGRADED: risk/likely → risk/minor, fix disproportionate**
Netlist quotes accurate (341-378). Mechanism is real but small: tens of mV of half-cell spread across local skin spreading resistance gives µA-level currents that self-polarize to a common potential; the residual is an island-wide DC offset, i.e. exactly the settling behaviour every dry electrode has and which #17's low-gain plan already absorbs. **49 hand-soldered resistors on flex for a two-month iron-only build is a bad trade.** Keep the free half (one part number, one plating, one lot; contact-impedance gate at don time; expect a settling period); drop the resistors. Their 49-spring-force comfort point is the more likely real problem and is worth keeping.

**22. LM27762 2 MHz vs 2×fMOD — UPHELD as written (risk/needs-datasheet)**
fMOD = 1.024 MHz and the *"Take care to prevent aliasing around the first repetition..."* quote both verified. Folding arithmetic checks out, and it is sharper than they state: 48 kHz / 250 SPS = 192 exactly, so at nominal the tone lands on a decimation-filter null — quiet at nominal, a slow beat once either clock drifts, which is exactly the symptom they predict. I also cannot confirm the LM27762 frequency spread from anything available here, so their UNVERIFIED marking is correct and I endorse it. Fix (a) is cheap and also helps #9; note it partly moots if #24 option (2) replaces U6 — recheck whichever inverter you land on.

**23. D3-D10 ESD — UPGRADED: note/certain → risk/likely, leakage spec relaxed**
Line 320 confirmed: `Optional ESD (DNP): D3-D10 on each electrode line before series R`, no clamp rails named. Upgrade because the clamp rail is a *patient-connection* decision, not a note: clamping to GND_EEG puts each electrode one diode drop from USB ground (see #5). Their AVDD/AVSS instruction and their extension to the SRB1 and BIAS legs are both right and both missing from the netlist.
Correction: **"below about 100 pA" is overstated** and will make the part unsourceable. 1 nA into a 100 kΩ RFilt is 100 µV; even into a 1 MΩ dry contact it is 1 mV — negligible against the 100-300 mV dry-electrode offsets their own #17 describes. nA-class low-leakage dual diodes (BAV199 / BAS116 class) are adequate and cheap.

**24. Hand assembly — UPHELD, and this is the finding that answers the constraint actually stated**
U10 = TQFP-64 PAG confirmed from the datasheet pin configuration; 0.5 mm pitch, no exposed pad, drag-solderable. Option (3) reasoning is correct and worth restating in the build doc: in unipolar 5 V, BIASREF_INT = (AVDD+AVSS)/2 = **+2.5 V**, so the body sits 2.5 V above chassis and USB ground and a wearer touching earth draws a *continuous* DC current through R26 (2.5 V / 270 kΩ ≈ 9 µA) where bipolar gives ~0 V — standing DC through skin, electrode polarization, and no margin against the normal-condition limit. Do not take that shortcut.
Additions and corrections:
- The LM27762 package claim (WSON-10 / DSBGA only) is plausible but **UNVERIFIED here** — confirm it, because options (1) and (2) turn on it.
- For option (2), name real parts and re-run #22 against the inverter you pick. A TSOT-23-5 negative LDO exists (ADP7182 class) but check availability before committing.
- **The biggest assembly risk in sections 5-6 is one they miss entirely:** line 248 says GND_EEG is *"clean ground - bottom-layer plane of flex"*, which puts U10 on flex. Hand-soldering a 10 × 10 mm, 0.5 mm-pitch TQFP-64 to polyimide with an iron is materially harder than to FR4 — the substrate moves, pads lift, drag-solder heat is unforgiving. **Split it: rigid FR4 for U10, U6 and all fine-pitch parts; flex for the electrode islands and their traces only; joined by a connector or a rigid-flex stackup.** That does more for a two-month iron-only build than every other assembly suggestion here, and it is also what gives you the local AVSS pour #9 and #20 need.
- Deleting U19-U25 per #3 removes 7 more fine-pitch parts: safety fix and assembly fix at once.

---

## Missed by this lens

**M1. [error/certain] Line 251 is self-contradictory and hazardous as written:**
`U10.DGND (joined to AVSS side per datasheet - bipolar mode: DGND is 0 V)`
In bipolar operation DGND is 0 V and AVSS is −2.5 V; Figure 78 draws them as separate nodes. Joining DGND to AVSS shorts the negative rail to 0 V. Delete "joined to AVSS side per datasheet" before someone follows it literally. This belongs above several of the findings above.

**M2. [note] Three things the netlist gets right, recorded so they don't get "fixed":** `U10.DAISY_IN -> GND_EEG` (329) matches *"If not daisy-chaining devices, tie DAISYIN directly to DGND"*; `U10.VREFN` on AVSS_N2V5 (154) matches *"When using the internal voltage reference, connect VREFN to AVSS"*; `SRB2 unconnected` (308) is explicitly permitted. But do not run SRB2 to a test pad inside the electrode region — it is a patient-stimulus pin.

---

## What to do in the two months, in order

1. **#2** — put 100 kΩ 1% thin film on R16-R23 and R24. One line, closes the largest hazard.
2. **#3** — delete U19-U25 and C43-C49. Safety and assembly in one edit.
3. **#5** — mechanical charge/wear interlock, and rewrite checklist line 502.
4. **#24(c)** — move U10/U6 and all fine-pitch parts off flex onto rigid FR4. Do this before layout starts or it cannot be done.
5. **#1** — get the ear-clip mechanical drawing; resolve pin 2.
6. Free netlist edits, all zero-cost: **#8, #9, #10, #11, #12, #13, #15, #16, #19, M1**.
7. **#7** — replace the ALT note with "two SRB1-referenced temple channels, subtract in firmware".
8. **#6** — add differential-cap footprints (470 pF-1 nF), demote C34-C41 to 100-220 pF, add a ninth on SRB1.
9. **#17, #18** — firmware: gain 6-8, PD_REFBUF = 1, per-channel DC logging, lead-off impedance gate at don time.
10. Optional if time remains: **#20** (driven guard, internal layer only), **#22(a)** (rail post-filters), **#23** (fit the clamps to AVDD/AVSS), **#4**.

---

Read all 502 lines of the netlist, plus the two local datasheet dumps (`lm27762.txt` = SNVSAF7C Oct 2025, `ads1299.txt` = SBAS499C Jan 2017) and the existing `/Users/kai/Documents/SideProjects/Gizmo/hardware/netlist-review.md`, which already contains adjudicated verdicts on an earlier review round. Several of Lens 4's findings overlap that round; where my verdict overturns a prior one I say so and why.

Your build constraints as you stated them — iron **and** hot air/hotplate, deadline this term (~2 months) — match the assumption Lens 4 declared, so finding 23's resolution of the earlier "not buildable with an iron alone, that's a design change" claim is the right one: it was a technique problem, and it's closed.

---

## Per-finding verdicts

**1. Firmware interlock cannot make charging-while-worn safe — UPHELD (blocker). Best finding in the set.**
Every netlist claim checks out verbatim. Line 51 `J1.GND, J1.SHIELD`; line 256 `NT1.1` under GND_EEG; line 265 `NT1.2` under GND_MAIN; lines 285–296 BIASOUT→R26→`J17.1 (right earlobe clip)`; lines 300–306 `J16.1 (left earlobe clip)`→R24→SRB1; line 216 `U11.<GPIO PGOOD> (internal pull-up to 3V3; used to block readings while plugged in)`; line 502 `[ ] Firmware blocks readings while PGOOD shows USB present`. The ADS1299 clamp claim is verified — `ads1299.txt` abs-max note 2: "Input pins are diode-clamped to the power-supply rails."
The category error (blocking sampling ≠ opening a current path) is correct, and the fail-unsafe direction of an open PGOOD/open NT1 is correct. The 9 µA figure for R26 is right (2.5 V / 270 k = 9.3 µA).
Two calibrations: (a) 2.2 nF of Y-capacitance is a worst case — many 2-pin adapters use 100 pF–1 nF and measure 30–100 µA of touch current, not 150 µA. The conclusion is unchanged, because even 30 µA exceeds the 10 µA DC patient-auxiliary figure, but don't quote 150 µA as if measured. (b) The geometric interlock and the power-bank rule are exactly the right answers for a student art piece; the prior review reached the same conclusion and also demoted the on-board isolator/analog-switch route as over-engineering. Keep the cable-side ADuM3160 as fallback only.

**2. Ear-clip guard conductors on GND_EEG — UPHELD (blocker).**
Line 254 verbatim: `J5.GND, J18.GND, J16.2 & J17.2 (ear clip guards)`. Zero series impedance, confirmed by absence. One wording correction the prior round already made and which Lens 4 repeats loosely: the guard does not "bypass all of it" in the sense of defeating R24/R26 — R24 and R26 still limit *their own* conductors. The guard adds a *second, parallel, unlimited* conductor in the same clip. State it that way, or the builder will think the fix is a larger R26.
Second correction, also from the prior round and still unaddressed: **the netlist nowhere states that J16.2/J17.2 contact skin.** "Ear clip guards" is consistent with a lead shield that never reaches the jaw. So the finding is properly "an unspecified conductor on a skin-contacting connector is hard-bonded to USB-referenced ground" — an unresolved specification, not an observed contact. Still blocker-class, because the default assumption on a hand-built clip must be that any conductor in it can touch skin and the fix is free. The measurement protocol (µA meter, deliberate guard-to-contact short, <50 µA) is the right acceptance test.

**3. Unprotected test pads and Tag-Connect — UPHELD on substance, DOWNGRADED blocker → error, and the magnitude is wrong.**
All citations confirmed: line 330 `U10.CLK -> test pad only`, 331 `U10.GPIO1..4 -> TP1..TP4`, 455–456 `UART_TX U11 -> TP5` / `UART_RX TP6 -> U11`, 308 `SRB2 unconnected (or test pad)`, 381 `R23.1 -> test pad`, 433 `D29.DOUT unconnected (or test pad)`, 132 `J18.VCC (Tag-Connect VTref)` under 3V3_MCU.
The mechanism is real and non-obvious: because the wearer is tied to GND_EEG through SRB1/BIASOUT, a finger or damp hair on a GPIO pad closes a circuit *through the head* to the earlobes. But "delivers milliamps" is wrong by two to three orders of magnitude. The limiting impedance is skin, not the driver: two dry-skin contacts in series is >100 kΩ, giving tens of µA at 3.3 V. Wet, worst case, maybe 100–300 µA. That is still above the 10 µA DC patient-auxiliary figure, which is why the finding survives — but it is not a milliamp path, and it is an order of magnitude *less* than the electrode-side faults in findings 4 and 8. Error, not blocker.
The fixes are all correct and nearly free: 1 kΩ on TP1–TP6, tent everything wearer-facing, coverlay. Add SW2 to the list — `SW2.1 -> U11`, `SW2.2 -> GND_EEG` (lines 131, 449) is a user-accessible button with a bare GPIO and no series R, same class. And take the SRB2 test-pad option: the datasheet is explicit at `ads1299.txt` §10.1.1 — "Tie SRB1 and SRB2 directly to AVSS or leave them floating if unused."

**4. R16–R23 and R24 have no value — UPHELD (error/certain).**
Confirmed: lines 311–318 and 302 give no values, while line 62 `(100 R to DW01A VCC)`, line 90 `(2k to DW01A CS)` and line 288 `(>=270k current limit)` do. So the inline-annotation convention exists and these escape it. The SRB1-is-the-common-node argument is verified — MISC1 bit 5: "This bit connects the SRB1 to all 4, 6, or 8 channels inverting inputs."
All the arithmetic checks: 100 kΩ over 1–40 Hz = 0.254 µVrms; a 1 MΩ electrode = 0.80 µVrms; 8 × 1 nF through one 100 k = 199 Hz vs 1.59 kHz per channel; 5 V/47 k = 106 µA; 5 V/10 k = 500 µA. And the standards anchor is right, not approximate: 50 µA is the IEC 60601-1 single-fault-condition figure for *DC patient auxiliary current*. The datasheet corroborates that the value has a standards floor: "The value of RFilt has a minimum set by technical standards for medical electronics."
Two additions in the same class Lens 4 missed: **R25/C42** (line 287, "feedback RC") have no values and they set the bias amplifier's loop stability; and **C20/C21** on VREFP (line 276) have no values where the pin table requires "a minimum 10-μF capacitor to VREFN". Also R1/R2 on CC1/CC2 (lines 44, 48) are unvalued — Lens 4's finding 21 asserts 5.1 kΩ, which is the right value but is an assumption, not text.

**5. D3–D10 on the wrong side of the series R, and DNP is the wrong default — UPHELD on ordering (and this overturns a prior verdict), DOWNGRADED on the fit-at-first-build half.**
Line 320 verbatim: `Optional ESD (DNP): D3-D10 on each electrode line before series R`.
Note for the record: `hardware/electronics/netlist-review.md` line 252 explicitly *credits* the netlist for this — "the netlist places D3-D10 *before* the series R, which is the correct topology and worth crediting." I am overturning that. Both orderings are defensible but they optimise different things. Clamp-first is the ESD engineer's choice (shunt at the entry point). Resistor-first is the medical-device choice, because the resistor must be the element closest to the patient so that no rail-referenced component can sit on the patient side of the limit — a failed-short diode then reaches skin through zero ohms. Given your brief puts wearer current at the top of the severity ranking, resistor-first wins. Lens 4 is right and the prior credit should be withdrawn.
Downgrade the second half: with R16–R23 specified at 100 kΩ and placed at the island, ESD current into the ADS1299 pin is already limited to roughly V/100 k (a 1 kV strike ≈ 10 mA, exactly the datasheet's 10 mA input-current ceiling). So the 100 kΩ resistor is most of the protection and D3–D10 are a useful margin, not a necessity. Fit them if the BOM allows; don't treat it as a blocker. The rail-referencing detail (clamp to AVDD_P2V5/AVSS_N2V5, not GND_EEG) is the part a student would get wrong and is worth keeping prominent. Leakage spec stays UNVERIFIED — no part number.

**6. NT1 carries the entire EEG charge current — UPHELD (error/certain), and I would UPGRADE it to blocker.**
I traced it independently and it is exactly as stated: line 250 `U3.VSS` under GND_EEG; lines 59–61 `VBAT_EEG_RAW / J2.+ / U3.VBAT`; lines 71–75 `CELL_EEG_NEG / J2.- / Q1.S1`; lines 88–89 `GND_EEG (pack -) / Q1.S2`; line 51 `J1.GND` in GND_MAIN. The full EEG charge current returns VBUS → U3 → cell → Q1 → GND_EEG → NT1 → GND_MAIN → J1.GND. Technically the strongest finding here and it needed real tracing.
Reason for the upgrade: this is not only a noise defect. It means that whenever the EEG cell is charging, GND_EEG — the node the wearer's earlobes are referenced to via SRB1 and BIASOUT — sits at the IR drop above the USB connector's ground, across a net tie that may be a single 0402. So finding 6 is the mechanism that makes finding 1 worse, and the open-NT1 case puts the return through the signal-line ESD clamps of U9/U13/U14/U15. Same severity class as 1 and 2.
The star-point fix is correct and costs nothing at layout time. Add it to the checklist as a positive requirement, because line 499 currently only says `[ ] GND_EEG and GND_MAIN only joined at NT1`, which this design satisfies while still being wrong.

**7. U6 (LM27762) incompletely and partly wrongly specified — DOWNGRADED error/certain → note, content UPHELD and valuable.**
Every pin claim is verified against `lm27762.txt` Table 4-1: EN+ (12) "Enable input for the positive LDO", EN– (8) "Enable input for the charge pump and negative LDO", OUT+ (11), OUT– (6), CP (5) "Negative unregulated output voltage", PGOOD (1) "Connect to ground if not used", GND (4), Thermal Pad "Ground. DO NOT leave unconnected", FB+ (2) and FB– (7) both "DO NOT leave unconnected". There is no `EN`, no `VOUT+`, no `PGND`. CCP = 4.7 µF is in Table 7-1, and §7.2.2.4 states "The LM27762 requires 5 external capacitors for proper operation" — the netlist lists four (C4, C7, C8, C9), so CCP is genuinely absent. Divider maths verified: OUT+ = 1.2 × (R1+R2)/R2 → R2 = 100 k, R1 = 108 k; OUT– = −1.22 × (R3+R4)/R4 → R4 = 100 k, R3 = 105 k; both R2 and R4 ≥ 50 kΩ as required.
Why the downgrade: line 110 carries `[verify]`, lines 143/151 carry `[verify]`, and line 159 says `U6 internal nets (flying caps, feedback) - copy from LM27762 datasheet [verify]` — which is an instruction that, if followed, catches EN+/EN–, CCP, PGOOD and the FB dividers. Line 497 is `[ ] Every [verify] resolved from datasheets`. So the netlist has not committed an error; it has an open TODO that its own checklist covers. The prior round already downgraded the equivalent finding for exactly this reason. The finding's real value is that it *closes* the TODO with numbers, which saves you an hour. Keep it, reclassify it, and keep the one genuinely new sub-claim: the four divider resistors have no designators and are at real risk of vanishing from the BOM.

**8. U6 single fault can exceed ADS1299 abs max and push a rail at the electrodes — UPHELD (error/certain), one fix correction.**
Verified: `AVDD to AVSS  –0.3 … 5.5 V` and `AVSS to DGND  –3 … 0.2 V`. A shorted U6 positive pass element gives AVDD = VBAT_EEG (4.2 V) or 5 V with a shorted U3 pass device, so AVDD−AVSS reaches 6.7–7.5 V against 5.5 V. Correct. The −2.5 V against a −3 V floor leaves 500 mV, correct, and the prior round independently flagged the same margin.
Correction to the fix: a 2.7–3.0 V zener from AVDD_P2V5 to GND_EEG has a soft knee and will conduct measurably at 2.5 V, injecting leakage noise into the rail the electrodes are clamped to. Use a 3.3 V zener or a TVS with ≥3 V standoff, and check its leakage at 2.5 V and 85 °C before committing — that current flows in the analogue rail. The PPTC on U6.VIN and the PGOOD→PWDN interlock are both correct and cheap.

**9. Cross-domain back-powering is a normal operating condition — UPHELD (error/certain).**
All citations confirmed: R37/R38 pull-ups to 3V3_MCU (line 130) with U9 and U15 (MAIN) sharing the bus with U16 (EEG) at lines 417–418; `U13.VCC` on VSYS_MAIN (226) driven from `U11 -> U13.A` (429); U14 on VSYS_MAIN (230) driven by I2S from U11 (423–426); U15.VDD on VSYS_MAIN (232) driven by HAPTIC_EN (438).
One mechanism correction: SW1 is ganged (A pole switches VBAT_EEG, B pole switches VSYS_MAIN_PRE), so normal switch-off takes both domains down together. The asymmetric case is specifically a MAIN protection trip, a flat MAIN cell, or a removed MAIN pack — which is what Lens 4 identified, so the finding stands, but say *that* rather than implying it happens on every power-down.
Two crossings Lens 4's list misses. (a) `U9.CELL` is on VBAT_MAIN_RAW, **pre-switch** (line 171), while `U9.VDD` is on switched VSYS_MAIN (225) — so U9 is split-supplied whenever SW1 is off. (b) Line 208: `D2.anode -> R15 -> 3V3_MCU` with `D2.cathode` on CHG_STAT_MAIN = `U8.CHG`, an open-drain pin on a MAIN-domain part. That is a third EEG→MAIN DC path through a diode. Add both to the 1 kΩ treatment.
Also note the prior round's item C: line 267's claim `NOTHING else connects GND_EEG to GND_MAIN` is true for DC ground nets (I re-traced and found no second ground short), but U1's clamps referenced to GND_MAIN with its I/O on nets reaching U11 in the EEG domain form a bounded second bridge. Lens 4's finding 10 makes this same point — consistent.

**10. USB D+/D− crosses the ground split — UPHELD, and stronger than stated.**
Lines 32–40 confirmed. The addition that closes it: **`U11.VBUS` appears nowhere in 502 lines.** The only VBUS members are `F1.2, U1.VBUS, U3.VDD, U8.IN, C2.1` (lines 25–30). The nRF52840's USB peripheral needs VBUS on its own pin to run the internal USB regulator and detect attach, so USB device mode **cannot work as drawn** — USB_DP/USB_DN are already dead copper. (The prior review found this independently as its item D and finding 30, so treat it as confirmed twice.) That converts "risky cross-domain pair" into "non-functional cross-domain pair", and makes "delete USB data, mark J1 charge-only" unambiguously the right call: zero cost, removes a 12 Mbit/s crossing, removes an ESD path into the EEG domain, and removes the incentive to plug in while worn. Keep R1/R2 — a Type-C receptacle still needs the CC pulldowns to get VBUS at all.

**11. C34–C41 drawn to ground and DNP — UPHELD (error/certain), with one arithmetic error in the fix.**
Line 319 verbatim: `Optional RC (DNP): C34-C41 from each INxP to AVSS/GND per TI ref [verify]`. The datasheet says the opposite, verified word for word: "the filter is advised to be formed by using a differential capacitor CFIlt that shunts the inputs rather than individual RC filters whose capacitors shunt to ground. The differential capacitor configuration significantly improves common-mode rejection because this approach removes dependence on component mismatch." The aliasing warning and fMOD = 1.024 MHz for a 2.048 MHz fCLK are both verified, as is "capacitors should be 10 or 20 times smaller than the differential capacitor". So the netlist's `per TI ref` is citing TI for the thing TI advises against. Good catch, and the fix direction is right.
**Error in the fix: the proposed ~820 pF common-mode cap on SRB1 is wrong.** The datasheet rule is 10–20× smaller than the 1 nF differential cap, i.e. ~50–100 pF. 820 pF on SRB1 against 100 pF per channel puts the reference node's CM pole at ~1.9 kHz and each channel's at ~16 kHz — an 8× mismatch that *degrades* HF common-mode rejection, the opposite of the intent. Use 100 pF on SRB1 as well, or omit the SRB1 CM cap entirely. The C0G-not-X7R point is correct and worth keeping. TI's Figure 74 does use 4.99 k with 4.7 nF differential, as quoted.

**12. Cell temperature protection optional-by-typo; EEG cell has none — UPHELD (error/certain), one precision fix.**
Line 201 verbatim: `U8.TS -> R14 (10k NTC or fixed 10k) -> GND_MAIN [verify]`. The two options are indeed not equivalent and the fixed resistor converts the feature into a decoration. Dissipation maths correct: (5 − 3.7) × 0.5 = 0.65 W in a SOT-23-5 at ~200 °C/W is thermal foldback, guaranteed, inside fabric.
Precision: "U3 has no thermal sensing input at all" is accurate as written, but the MCP73831 *does* have internal die thermal regulation that folds back charge current — so the IC will protect itself while telling you nothing about the cell. Say it that way so the builder doesn't over- or under-estimate it. R5 for ≤200 mA is 5 kΩ (MCP73831: I_reg = 1000 V / R_PROG), which halves dissipation to ~0.26 W. Bonding the NTC to the cell rather than the PCB is the whole point and is correctly emphasised. The written charging procedure is the highest-value item and costs nothing.

**13. No independent protection on either cell — UPHELD (error/certain).**
Confirmed by absence: F1 is in VBUS_RAW only (lines 21–26); VBAT_EEG_RAW (59–64) and VBAT_MAIN_RAW (167–172) contain no protective element. The DW01A/FS8205A arithmetic (~150 mV across ~50 mΩ ≈ 3 A) is right and correctly marked UNVERIFIED — these are commodity parts and the CS threshold varies (some variants are 100 mV). Protected cells plus a PPTC per cell positive is the cheapest real risk reduction in the whole review and the "independent failure mode" reasoning is the correct justification. The polarised-connector point is proportionate. Uphold as stated.

**14. Solid GND_EEG plane on flex vs the bend-zone rule — DOWNGRADED error → risk/omission, content UPHELD.**
Line 248 says `GND_EEG (clean ground - bottom-layer plane of flex)` and line 501 says `[ ] No vias/components in flex bend zones`. Both confirmed. But "plane of flex" does not say "solid, unbroken, across the bend zones" — Lens 4 is reading in the word "solid". A netlist cannot specify hatching, so this is a missing layout specification, not a netlist error. The engineering content (cross-hatch 50–70% in bends, rolled-annealed copper, traces perpendicular to the bend axis, curved not cornered, coverlay not LPI, teardrops, stiffeners under every connector, 10× static / 20–100× dynamic bend radius) is standard and correct, and the honesty about the shielding trade-off in the hatched region is the right note.
The root omission underneath this, which Lens 4 doesn't name: **the netlist never says which nets and parts are on rigid versus flex, or which board side any pad is on.** Findings 3, 6, 14 and 15 all hinge on that single unstated fact. Add it to the netlist as a section before layout; it is the cheapest document change with the largest downstream effect.

**15. Pogo islands on flex need stiffeners — UPHELD, severity risk (not error).**
Lines 338–378 confirmed, 7 pins per island. The mechanism (continuous preload into a flex pad with no barrel and low peel strength, failing as an intermittent electrode indistinguishable from bad skin contact) is correct and is the right diagnosis. Force arithmetic is plausible but assumes 100 gf/pin; many small pogos are 50–75 gf, so 4 islands may be 1.4–2.8 kgf rather than ~3. Note also that at first build only **28** pins are fitted (P29–P49 are DNP per lines 365–376), so the stage-1 preload is the four-island figure, which is what Lens 4 used — correct here, and the prior round caught an earlier reviewer getting this wrong. Tip geometry, plating with specified gold thickness over nickel (allergen), and a written cleaning protocol for shared gallery wear are all correct and are the items an ethics reviewer will ask about first.

**16. FB1/FB2 DNP with 0R — UPHELD, and it misses the harder defect in the same nets.**
Lines 464 and 470 confirmed. The mechanism is right and this pairs with finding 11 (nothing in the analogue path to stop the rectification).
**The defect Lens 4 misses, already logged in the prior round as item A: `FB1.2` and `FB2.2` appear nowhere in all 502 lines.** SPK_P is `U14.OUTP, FB1.1, J6.1, J7.1` — so the connector is wired *directly* to the amp output and the bead is a stub. As written the filter cannot work no matter what part you fit. Resolve explicitly: `SPK_P = U14.OUTP + FB1.1`; `SPK_P_OUT = FB1.2 + J6.1 + J7.1`. Fix this regardless of what gets stuffed.
And the UNVERIFIED marker on U14 can be closed from the netlist itself: `GAIN_SLOT`, `SD_MODE`, `BCLK`, `LRCLK`, `DIN` (lines 423–426, 476) is the MAX98357A pin set almost exactly — a filterless class-D with spread-spectrum modulation around 300 kHz. Strong inference, not certainty; confirm against your BOM, but you do not have to treat this as unknowable. Same trick resolves several others: U15 = DRV2605L (EN, IN/TRIG, REG, OUT±, I2C 0x5A), U16 = LIS3DH-class (VDD/VDD_IO/CS/SDO-SA0/INT1, 0x18), U9 = MAX17048 (CELL, ALRT, QSTRT, CTG, 0x36), U17 = MAX3010x (VLED, 0x57), and **U8 = BQ2407x** (IN/OUT/BAT/ISET/ILIM/TMR/TS/EN1/EN2/CE/SYSOFF/PGOOD/CHG/VSS is a near-exact BQ24074/75 match). That closes most of the "needs-datasheet" markers in findings 17, 21 and 12.

**17. SW1 under-rated and LED_DATA_5V is not 5 V — UPHELD (error/certain on (b)).**
(a) confirmed, lines 218–233. 16 × ~60 mA ≈ 0.96 A plus amp, against typical 300 mA slide switches. Add the asymmetry Lens 4 omits: SW1 is DPDT, the A pole carries ~50–100 mA of EEG domain and the B pole carries ~1–2 A, so a part rated for A will fail on B. The logic-level-enable-plus-P-FET-load-switch fix is right and also gives you inrush control.
(b) is the strongest half and is correct: `U13.VCC` is VSYS_MAIN (226), VSYS_MAIN comes from `U8.OUT` (219), and there is **no boost converter anywhere in 502 lines** — I checked; the only regulators are U4, U5, U6 and U18 (a 1.8 V LDO for the DNP PPG). With U8 as a BQ2407x power-path part, VSYS_MAIN is IN-minus-dropout on USB and battery voltage otherwise, so 3.0–4.2 V on battery. WS2812B wants ~3.5 V minimum with a VDD-scaled data threshold. So the net name is a lie, the LEDs' most reliable state is the state the wearer must never be in, and renaming to `LED_DATA_VSYS` is the minimum action.
One extra failure mode Lens 4 nearly reaches: with U13.VCC at 3.0–4.2 V and U11 driving 3.3 V into U13.A, the input exceeds VCC on a discharged cell and forward-biases U13's input clamp into VSYS_MAIN. That's a second reason for the 1 kΩ series resistor from finding 9, and it means U13 is not "level shifting 3V3→5V" at all — with a single VCC/GND/A/Y pin list it is a single-supply buffer, so confirm the part before assuming anything about thresholds.

**18. EMC ranking — UPHELD as judgement. The best-reasoned section.**
The central insight — that the two worst aggressors are mechanical (LRA modulating the electrode-skin interface, bone conductor pressed against the skull by design) and that no filter touches them — is the right answer for a head-mounted dry-electrode system and is not the obvious one. LRA 175–235 Hz, BLE interval 7.5–50 ms → 20–133 Hz, WS2812 internal PWM in the high hundreds of Hz: all correct. TI's layout section does name that exact cast — "field-programmable gate arrays (FPGAs), radio frequency (RF) transceivers, universal serial bus (USB) transceivers, and switching" — and this design has all of them inside the clean domain. The README citations are accurate: line 220 "LEDs and audio are expected to be quiet during this phase" and line 285 "seen at 923 and 1159 µV", which also appears at `software/crown/processing/blinks.py:63`.
The AFE_QUIET GPIO gating `U15.EN` and `U14.SD_MODE` low is correct for both parts (DRV2605L shutdown, MAX98357A shutdown) and turns a software expectation into a hardware contract, which is the right move. The six-row measurement table is the correct acceptance test and, as Lens 4 says, the best figure for the write-up. Keep this finding whole.

**19. Grounded guard is the weaker choice — problem statement UPHELD as second-order, FIX REJECTED. This is the one recommendation you should not follow.**
Line 384 confirmed verbatim. The common-mode-to-differential conversion mechanism is the right one (the prior round adjudicated exactly this and quantified it at about −76 dB, so a volt of body common mode gives ~160 µV differential — real, and larger than an EEG feature).
But **driving the guard from SRB1 is not a driven guard and will make things worse.** SRB1 is a chip *input* node: with the MISC1 bit set it connects through internal switches to eight op-amp inverting inputs, so its only low-impedance connection is externally through R24 plus the reference electrode — 200 kΩ to 1.1 MΩ of source impedance. Tie the guard copper and the sub-trace plane region to it and you hang all of that copper's capacitance to the surrounding GND_EEG plane onto the reference node. And SRB1 *is* the inverting input for every channel, so a perturbation there is not common mode at the PGA — it appears differentially on all eight channels simultaneously and is not rejected. You would be converting eight small unmatched coupling paths into one large shared path on the single most sensitive node in the design.
Two correct options instead. (a) A genuine driven guard: drive the board-internal guard copper from **BIASOUT, before R26** — that is an op-amp output, low impedance, trivially able to drive tens of pF, and it is textbook biopotential practice. Lens 4 rejects BIASOUT on safety grounds, but its own objection is specifically about the *cable shield reaching the clip*; board-internal copper under a coverlay is not user-accessible, R26 stays untouched between BIASOUT and J17, and the safety argument does not apply. (b) Lens 4's own fallback: leave the guard at GND_EEG, void or hatch the plane directly under the electrode traces, keep those traces short. For 2 months and one builder, take (b) — it is a copper change with no new failure mode. Either way, do not tie guard copper to SRB1.
Lens 4's conclusion on the *cable* shields (keep them at ground or unterminated, don't drive them from BIASOUT, get the benefit from short twisted single-conductor leads) is correct and consistent with finding 2.

**20. E-ink booster unaccounted for — UPHELD, and I would reclassify from needs-datasheet to a schedule blocker.**
Confirmed by absence: J5's only members anywhere are `J5.VCI` (127), `J5.GND` (254) and SCK/MOSI/CS/D-C/RES/BUSY (401–406). No VGH/VGL/VSH/VSL/VCOM, no booster inductor, no Schottkys, nowhere in 502 lines. So the design is either complete (module with integrated booster) or missing roughly eight parts including a 20 V switching node inside the clean domain. That binary is the largest unresolved item in the netlist by consequence, and 8 pins strongly suggests a module — but "strongly suggests" is not a decision. Resolve it on paper before layout, prefer the integrated module, and also confirm whether the panel needs a separate VDDIO alongside VCI and what logic level it expects at 3.3 V. Not a safety issue; purely a "cheap now, expensive after layout" issue, which is why it belongs near the top of the schedule rather than the severity list.

**21. USB input current not budgeted — UPHELD (risk/certain), and the UNVERIFIED marker can be closed.**
Lines 28–29 confirmed: `U3.VDD` and `U8.IN` both on VBUS with no coordination. F1's rating is unstated (line 23). With U8 identified as a BQ2407x, its ILIM does bound *its own* input draw — but that is exactly the finding: nothing bounds the sum, because U3 draws independently on top. The R1/R2 = 5.1 kΩ claim is the right value but is an assumption; the netlist gives no value. The OVP point is correct and worth acting on — U1 is an ESD array, not an over-voltage clamp, and a miswired cable or non-compliant charger at 9–12 V exceeds the abs max of both chargers and then everything downstream. A 5.6 V TVS across VBUS is two minutes and one part. Writing the budget next to R5 and R12 as netlist text is the right deliverable, and it also solves half of finding 12's thermal problem.

**22. J16/J17 strain relief and deliberate breakaway — UPHELD (risk).**
Silence in the netlist confirmed. The breakaway point is the best item here and is the non-obvious one — it inverts the usual instinct to specify a locking connector, and Lens 4 is right that you should say so explicitly in the write-up or a reviewer will flag the connector choice as a mistake. Anchoring the cable independently of its solder joints, and routing so the leads cannot form a neck loop, are both correct and cost nothing. The prior round reached the same conclusion and also downgraded an earlier, more strident version of this to risk — consistent.

**23. DNP count, three DNPs to reverse, buffers to delete, U17.GND error — UPHELD (note/certain).**
The count is exactly right: 7 + 7 + 8 + 8 + 7 + 21 + 3 + 2 + 2 + 1 = 66. The U17 domain error is real and correctly identified even though the part is never fitted — lines 490–491 put `U17.VLED -> VSYS_MAIN` and `U17.GND -> GND_EEG`, so the PPG LED current would return MAIN → U17 → GND_EEG → NT1 → GND_MAIN, breaking the two-domain premise. Fix it on the schematic because DNP footprints still dictate copper. Confirmed that U17/U18 have no decoupling or output caps listed anywhere, so the true DNP count is higher.
The buffer deletion is right and the datasheet quote is verified: "The ADS1299 is designed to be an EEG front end such that no additional amplification or buffer stage is needed between the electrodes and ADS1299." One argument Lens 4 leaves on the table that makes the case stronger: U19–U25 would be unity buffers with ±2.5 V rails sitting on the *electrode* side of R16–R23, so their outputs could source milliamps into a fault with no current limit between them and the scalp. Deleting them is a safety improvement as well as 14 fewer placements. Keeping the footprints as insurance is the right hedge.
Dropping U17/U18 from this term is the correct scope call. And the assembly guidance matches your stated tooling — all bottom-terminated parts on one side of the rigid board for a single paste-and-reflow pass, hand-solder the rest, never hotplate the flex. Note that U6's WSON-12 thermal pad is a *required* ground connection ("DO NOT leave unconnected"), so it must be reflowed, not iron-soldered — which is consistent.

**24. Bring-up order and two-spin plan — bring-up order UPHELD (excellent, keep verbatim); board split DOWNGRADED to a judgement call with an unflagged contradiction; step 2 has a real error.**
The bring-up sequence is the best practical content in the review: rails before U10 because of the 5.5 V ceiling, the ID-register-then-test-signal-then-shorted-input noise check against Table 1, the 952 k / 10.3 k divider to inject a 3.5 µV 10 Hz sine (verified in the datasheet — "the signal appearing at the inputs was a 3.5-μVRMS, 10-Hz sine wave"), saline phantom before skin, NT1 fitted last, charging last of all. Adopt it as written.
**Error in step 2.** "Fed from a current-limited bench supply at 100 mA into VBAT_EEG_RAW" does not test the protection circuit — it bypasses it. Q1's FETs are in the **low side**: `CELL_EEG_NEG` = `J2.-, U2.GND, C1.2, Q1.S1` and `GND_EEG` = `Q1.S2`, so cell current returns through Q1 from GND_EEG to J2.−. Feeding VBAT_EEG_RAW with the return on GND_EEG puts the supply *across* Q1's downstream side. To prove the protection you must feed J2.+ and J2.− as a cell substitute. Worth fixing because step 2's whole purpose is to prove the protection before a real cell goes in.
**Unflagged contradiction in the board split.** Splitting the board makes NT1 a cable, which directly conflicts with finding 6's own requirement ("place it at the junction of the two pack negatives and J1.GND… on rigid board, never on flex"), because the two pack negatives would then sit on different PCBs — and it puts every finding-9 crossing on a connector. Two spins also consumes 4 of your 8 weeks in fab lead time and adds an inter-board cable as a new failure mode. Given one builder and a 2-month term, I would keep one board and stage the *stuffing* — which is what the netlist's DNP strategy already does — or, if you do split, put **both** cell connectors, both protection circuits and NT1 on the EEG board and carry only VSYS_MAIN plus signals across. The Muse fallback for the exhibition is unambiguously right and should be stated in the report as the plan, not the contingency.

---

## Defects neither Lens 4 nor the prior round caught

Same class, would otherwise reach layout unchallenged.

**A. R27/R28 pull-ups on RESET and PWDN violate the ADS1299 power-up requirement.** `ads1299.txt` §11.1: "Before device power up, all digital and analog inputs must be low. At the time of power up, keep all of these signals low until the power supplies have stabilized." But lines 139–140 and 327–328 give `U10.RESET -> R27 (pull-up)` and `U10.PWDN -> R28 (pull-up)`, both to DVDD_ADS — and DVDD comes from U5, a plain LDO, while AVDD/AVSS come from U6, a charge pump plus two LDOs. So on every SW1 closure, RESET and PWDN go high the moment DVDD appears, while the analogue rails are still ramping, and U11's GPIOs are high-Z at reset so the pull-ups decide. `U10.CLKSEL` tied hard to DVDD_ADS (line 138) is a third digital input high at power-up. Note line 326 gets START right — `R29 (pull-down)` — so the netlist's own convention is inconsistent.
Fix: make R27/R28 pull-**downs** and have firmware raise RESET and PWDN after the rails are good, or gate PWDN from U6.PGOOD as Lens 4's finding 7 suggests — which is now better justified than Lens 4 knew, and which *fights* R28 as currently drawn. This is the first-power-on survival question for the most expensive part on the board and it is one BOM change. The prior round flagged the sequencing concern as UNVERIFIED item B; this closes it against the datasheet.

**B. VCAP3 is missing its 0.1 µF.** Line 281 says `U10.VCAP3 -> C18 (1 uF)`. The pin table requires, for VCAP3 specifically, "a parallel combination of 1-μF and 0.1-μF capacitors to AVSS". VCAP1 (100 µF), VCAP2 (1 µF) and VCAP4 (1 µF) are all correct as drawn — VCAP3 is the only one needing a second part. Also: the `[verify each return rail per datasheet]` marker on line 283 resolves to **AVSS for all four**, so that marker can be closed, and lines 155–156 already assume it correctly. (Logged in the prior round's residual section; confirming it independently.)

**C. Four of eight ADS1299 analogue inputs float at first build.** §10.1.1: "Power down unused analog inputs and connect them directly to AVDD." At stage 1, R34–R36 are DNP (lines 365–378), so R20.1/R21.1/R22.1 terminate on unstuffed pads and IN5P/IN6P/IN7P float behind their series resistors; IN8P goes to a test pad (line 381). Add a stage-1 stuffing note, or DNP R20–R23 as well and provide 0R links from AVDD_P2V5. Cheap now, a puzzling noise result later.

**D. `U10.RESV1` is resolvable today.** Line 332 says `per datasheet [verify]`. The pin table: "Reserved for future use, connect directly to DGND." Tie it to GND_EEG. One `[verify]` closed for free.

**E. The ALT eye-tracking option is mutually exclusive with SRB1 referencing.** Line 322 `U10.IN1N..IN8N unconnected (internal SRB1 routing)` versus line 323's `ALT: IN8P = left-temple island, IN8N = right-temple island`. The MISC1 SRB1 bit is global, now verified: "This bit connects the SRB1 to all 4, 6, or 8 channels inverting inputs" — there is no per-channel control. You cannot run channels 1–7 referenced to SRB1 and channel 8 differentially at the same time. Pick one, or write the exclusivity into the netlist. (Also logged in the prior round as item E; now confirmed against the register description rather than inferred.)

**F. Line 251's annotation contradicts its own connectivity.** `U10.DGND (joined to AVSS side per datasheet - bipolar mode: DGND is 0 V)`. DGND is listed under GND_EEG, which is 0 V — correct. But "joined to AVSS side" points at −2.5 V. The wiring is right and the note is wrong; fix the text before someone follows it during layout. (Prior round, item F — still unfixed.)

**G. `U10.CLKSEL` is tied directly to DVDD.** §10.1.1: "Set the two-state mode setting pins high to DVDD or low to DGND through ≥10-kΩ resistors." Style, one resistor, and it interacts with item A above.

---

## Summary

**UPHELD as stated:** 1, 2, 4, 6 (upgrade to blocker), 9, 13, 18, 20 (reclassify as schedule-critical), 21, 22, 23
**UPHELD with corrections:** 8 (zener knee), 10 (stronger — U11.VBUS absent), 11 (820 pF figure is wrong), 12 (MCP73831 has internal thermal regulation), 15, 16 (misses the FB1.2/FB2.2 stubs), 17 (SW1 pole asymmetry; U13 input-above-VCC), 24 (bring-up excellent; step 2 wrong; board split contradicts finding 6)
**DOWNGRADED:** 3 (blocker → error; "milliamps" is wrong by 2–3 orders), 5 (fit-at-first-build → optional, but the ordering point is upheld and overturns a prior credit), 7 (error → note; the netlist's own `[verify]` markers cover it), 14 (error → risk/omission; "solid" is read in, not stated)
**REJECTED:** finding 19's fix. Do not tie guard copper to SRB1 — it is a high-impedance input node and the perturbation appears differentially on all eight channels. Use BIASOUT-driven guard copper on-board, or void/hatch the plane under the electrode traces and leave the guard at GND_EEG.

Calibration: this is a strong review, and findings 1, 2, 6, 9, 11 and 17(b) are real, correctly traced and correctly prioritised. Its systematic weaknesses are (i) reporting one item the netlist already flags as `[verify]` as though it were a committed error (7), (ii) two magnitude errors stated with confidence (3's milliamps, 11's 820 pF), and (iii) one wrong fix presented as free (19). The highest-value items it missed are A (power-up sequencing, resolvable from the datasheet today, one BOM change) and the FB1.2/FB2.2 stubs — both cheap now and expensive after layout.

Relevant files: `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/netlist.txt`, `/Users/kai/Documents/SideProjects/Gizmo/hardware/netlist-review.md`, `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/ads1299.txt`, `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/lm27762.txt`