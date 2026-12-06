# EOG electrode placement research

> **Status 2026-10-26:** research against netlist v1 (`netlist-v1-flex.txt`). Its designators, line numbers and section numbers refer to that file: the flex headpiece, 7-pogo-pin islands, `J20`/`J22`, the DNP buffers `U19`-`U25` and the temple `IN8` pair, none of which exist in v2. It also predates two decisions: the third eye is now mechanical (the e-ink module shows the card), and power arrives on USB-C. Outcomes: `design-decisions.md` §2 and §8, and `netlist.txt` (v2) §5-6, where gaze is `CH7`, the lateral orbital rim pair.

## Lens 4 — Is EOG even the right sensor? Honest comparison of gaze-sensing options for a head-worn art piece.

### Findings
## Headline

The comparison is decided not by the sensors but by the **output device**. The third eye is e-ink. Partial refresh on the SSD1680/SSD1681 class of panels is 250–500 ms (SSD1680 0.4 s, Waveshare 2.9" ~250 ms, 1.89" SSD1681 0.3 s), and vendors recommend a full-screen refresh every ~5 partials to stop ghosting accumulating (https://www.makerguides.com/partial-refresh-e-paper-display-esp32/, https://www.good-display.com/product/412.html, https://zbotic.in/e-paper-partial-refresh-faster-updates-for-dynamic-content/). A saccade lasts 30–120 ms at peak velocities of 450°/s (10° saccade) up to 800–1000°/s; fixations average ~250 ms (https://www.sciencedirect.com/topics/engineering/saccades-and-fixation, https://www.britannica.com/science/saccade). **The saccade is over before one partial refresh completes.** The display can show the endpoint, roughly one fixation late, and nothing else.

Panel lifetime closes it. Standard e-paper is specified at a minimum of 5 years or 1,000,000 refreshes; E Ink Corp claims 10 million (https://www.visionect.com/blog/epaper-lifespan/, https://www.good-display.com/faq/1.html). My arithmetic: at 3 refreshes/s continuous that is 10,800/hour, so 1M refreshes ≈ **93 hours** of operation and 10M ≈ 926 h (~39 days). Intensive use also permanently freezes microcapsules and leaves dark stains in regions that hold one image (https://e-ink-reader.ru/eink_degradation_en.php). A continuously darting eye is a display-wear problem, not just a latency problem.

Your own pipeline already agrees: `config.yaml` `hop_seconds: 0.25` → 4 updates/s, and `/Users/kai/Documents/SideProjects/Gizmo/crown/outputs/eye.py` already defines gaze as **discrete −1/0/+1 per axis plus a `known` flag**, with `travel_x = width * 0.19 * gaze_x`. The artwork needs a 3-state, ~4 Hz glance classifier. It does not need gaze.

Every optical option below delivers 1.3–2.7° continuous gaze at 200–400 Hz. That is a **~100× overspecification** of a channel that can carry three pupil positions at 3 fps.

## 1. IR oculography / photosensor oculography (PSOG)

Established numbers:
- **NextGaze** (3 LEDs, 8 photodiodes, 2–3 diodes clustered per LED, 940 nm, arranged as a ring around each eye *integrated in the device frame*): 2.67° mean error over ±20° FoV, 400 Hz, 16 mW for LED + analog front end, but **67 mA instantaneous LED current**. Explicitly "particularly sensitive to slippage of the device. Small millimeter-level shifts can cause significant changes in the observed sensor values." Calibrated by smooth-pursuit of a moving target on an external display (https://ar5iv.labs.arxiv.org/html/2009.06875).
- **LiGaze**: passive photodiodes around a VR lens measuring reflected **screen** light; 6.3° within-user, 10.1° cross-user, 128 Hz, 791 µW (https://dl.acm.org/doi/10.1145/3131672.3131682, https://www.cs.dartmouth.edu/~xia/publication/sensys17-ligaze/). Its light source is the headset display — structurally unavailable to you.
- **Simulation survey**: <2° with up to 16 sensors plus a neural-net calibration, tolerating ±1.75 mm shift; best placement 0.48°; electronics-noise-limited precision <0.01° (https://arxiv.org/pdf/1707.05413, https://arxiv.org/pdf/1909.05655).
- **Does it need to see the eye?** No — and this is the most interesting result I found. *Coarse Eyeball Direction Recognition from Eyelid Skin Deformation Using Infrared Distance Sensors on Eyewear* uses **16× TRP-105 IR distance sensors on the inner side of an eyeglass frame at ~1 cm standoff**, 200 Hz, reading the bulge the eyeball makes in the lid skin: 5-direction macro-F1 ≥0.90, 9-direction 0.86–0.92, 16-direction 0.72–0.77. But performance drops on reattachment (5-direction 0.94→0.90), it needs per-user calibration, it is sensitive to "eyewear being slightly lifted away from the face or shaking during wear", and the prototype is an Arduino plus a laptop (https://pmc.ncbi.nlm.nih.gov/articles/PMC13166040).
- Frame-integrated PSOG with modulated NIR (400/800/1600/3200 Hz modulation for ambient rejection) is, as of March 2026, still **a feasibility study with human-subject validation listed as future work** (https://doi.org/10.3390/s26072065).

Three disqualifiers for a crown:
1. **Geometry.** Every working system puts emitters/detectors on a rigid frame ~1 cm from the face, in a ring around or directly in front of the eye. A crown has no structure there. Adding one is adding spectacles to the piece.
2. **Ambient IR.** Indoor lighting contributes 50–400 lux; sunlight 1,000–100,000 lux. 800–850 nm is "insufficient if the device is used outdoors", and IR-based tracking is "not usable in environments with ambient sunlight, such as sunlit rooms, many public spaces, and the outdoors" (https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10401956, https://arxiv.org/abs/2606.03774). An art piece that is photographed under hot lights and worn outdoors is the worst case.
3. **EMI, self-inflicted.** My inference, but a hard one: pulsing 67 mA IR LEDs on the same wearable as a 24-bit biopotential front end whose entire design premise is a quiet `EEG` battery domain (netlist line 13) is a noise problem you would be manufacturing for yourself.

IR safety is manageable, for the record: IEC 62471 retinal-hazard limit 4 mW/cm² for ≥10 s averaged over a 7 mm pupil / 11 mrad cone; ICNIRP anterior-eye 10 mW/cm² for >1000 s; E = I/r², so a typical eye-tracking LED is ≤1.71 mW/cm² at 1.5 cm. EyeTrackVR's own guidance: non-focused LEDs only, total radiant intensity ≤4–5 mW/sr (https://docs.eyetrackvr.dev/getting_started/led_safety, https://lumileds.com/AB191-4-LUXEON-IR-Family-Eye-Safety-Application-Brief).

## 2. Tiny camera plus software gaze estimation

- **EyeTrackVR BOM** (both eyes): 2× Seeed XIAO ESP32-S3 Sense @ $12.87, 2× 130° no-IR camera @ $5.41 (IR filter must be removed by hand), V5 Pro no-solder IR LED kit $28, 4-port USB 3.0 hub $27.99, USB-C cable $7.99 → **~$116** (https://docs.eyetrackvr.dev/how_to_build/part_list). One eye ≈ $50–60 plus illumination.
- **OpenIris firmware** streams 60 fps at 248×248 greyscale MJPEG. Its stated purpose is "streaming eye data back to the PC for further processing and actual tracking" — **the pupil detection runs on a host** (https://github.com/EyeTrackVR/OpenIris).
- Latency ~20–50 ms wired at ~60 Hz; median ~78 ms wireless (https://huyang.life/Projects/EyeTrackVR/EyeTrackVR.html). ESP32-CAM/OV2640 at 240×240 averages 43.2 fps (https://arxiv.org/html/2505.24081v1).
- **Power**: XIAO ESP32-S3 Sense as a webcam averages ~140 mA at 5 V (~0.7 W) with 347 mA peaks; generic ESP32 cam boards 160–270 mA; Wi-Fi TX peaks 500–700 mA (https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/current-consumption-measurement-modules.html, https://www.seeedstudio.com/blog/2026/05/06/esp32-camera-guide/). That is one to two orders of magnitude above the rest of the crown.
- **Could the nRF52840 do any of it? No.** No CSI, no DCMI, no DMA-capable parallel interface; 256 KB RAM, where a single 640×480 RGB565 frame is ~600 kB (https://devzone.nordicsemi.com/f/nordic-q-a/72345/camera-interface-for-nrf52840, https://devzone.nordicsemi.com/f/nordic-q-a/47154/scalable-image-capturing-solution-on-the-nrf52840). Nor can BLE carry the stream: measured practical maximum on 2M PHY is ~1.37 Mbps (1373 kbps) (https://devzone.nordicsemi.com/nordic/nordic-blog/b/blog/posts/nrf52840-gatt-data-throughput-with-zephyr-rtos). **My arithmetic**: 248×248 8-bit grey at 10:1 JPEG ≈ 6.1 kB/frame; at 60 fps ≈ 2.95 Mbps, i.e. 2.2× what BLE can do, and even 25 fps would consume essentially the whole link.
- On-device inference exists but is slow: person detection 9–12 fps with TFLite Micro, 15–18 fps with ESP-DL, Plumerai 3.3 fps in 166 kB (https://dev.to/numbpill3d/tinyml-on-esp32-s3-person-detection-without-sending-anything-to-the-cloud-ggp, https://www.hackster.io/news/plumerai-brings-its-tinyml-people-detection-model-to-espressif-s-low-cost-esp32-s3-22d1dc58cd72.amp). A 2026 stereo platform reaches ~45 fps at 240×240 for pupil+glint, but transmits wirelessly or over UVC (https://arxiv.org/pdf/2604.24331).
- Commercial escape hatch for reference: Pupil Labs Neon, 1.8° uncalibrated / 1.3° with offset correction, <10 ms photon-to-output — **€6,250 (€5,515 academic) / $7,499** (https://pupil-labs.com/products/neon/specs, https://pupil-labs.com/products/neon/shop).

Cost to the build, honestly stated: a second MCU and a second radio, a new 0.7 W power domain, a camera on a boom ~2–5 cm in front of one eye, and either a tethered laptop or a TinyML project of its own. The crown is currently a standalone dock-charged wearable with no USB connector (netlist §1) — the camera route either breaks that or becomes the single hardest subsystem in the piece.

## 3. EOG — what it costs and what it actually gets you

The amplitude budget is the whole story.

- Canthus-to-canthus "gold standard" sensitivity is the commonly cited ~20 µV/degree (https://www.researchgate.net/figure/Electrodes-placement-The-EOG-signal-changes-approximately-20-microvolts-for-each-degree_fig1_220122874, https://isn.ucsd.edu/courses/beng186b/project/2021/Donnelly_Hofflich_Lee_Lunardhi_Tor_EOG_eye_gaze_communication_device.pdf). Older literature quotes ~35 µV/deg for the ocular standing potential.
- **The best measured head-worn, hair-free, non-face result** is earEOG: 14 periauricular electrodes (7/ear), 125 Hz, 16 subjects. 15° horizontal saccade = +40.16 µV right / −39.21 µV left; 7.5° = +15.37 / −14.16 µV → **≈2.7 µV/degree**, roughly 7× down on canthal placement. Horizontal MAE 4.34° ± 3.99° vs 2.68° ± 2.23° for gold-standard EOG. Vertical saccades gave −1.3 to −2.93 µV and are declared "not feasible with our current configuration" (https://arxiv.org/html/2506.07193v1, https://www.nature.com/articles/s41598-025-16839-z).
- **Blinks are 3–10× bigger than the best achievable glance.** Blink artifacts at frontal electrodes are ~100–200 µV (some sources 500 µV); orbicularis oculi hard blink/squint is 100–400 µV at Fp1/Fp2/F7/F8 (https://www.bitbrain.com/blog/eeg-artifacts, https://www.tmsi.artinis.com/blog/common-physiological-artifacts-in-eeg-signals, https://www.emotiv.com/neuroscience/eeg-artifacts). This is the quantitative reason blinks work on your hardware and gaze does not — it is not a bug in your processing.
- Horizontal beats vertical consistently: 98.70% vs 80.94% classifier accuracy on horizontal vs vertical channels (https://pmc.ncbi.nlm.nih.gov/articles/PMC8471050/).
- **The closest engineering analogue to your board** is GAPses: an **ADS1298** (same family as your ADS1299), fully dry conductive-rubber/Ag-AgCl electrodes, EOG on **two nose pads plus the nasion**, reference/bias at TP9/TP10. 96.78% on **11 classes** (up, down, left, right, four diagonals, blink, double-blink, rest), 1 kSPS, **12.4 mW total system**, >22 h on a 75 mAh cell, 40 µJ per inference, contact impedance ca. 5×10⁷ Ω·mm² (https://arxiv.org/html/2406.07903v3).
- **VergeIO**: dry sensors, no gel, 97% on four depth-based gestures on unseen users with **no calibration**, 3 mW analog front end, 20 users, 1,520 instances (https://arxiv.org/abs/2507.02187). In the same paper, the **JINS MEME** 3-point layout (nose bridge + two nose pads) managed only **67.5 ± 15% on a 4-gesture task and 50.0 ± 1.29% on 6 gestures** — a commercial product's geometry, and it is barely above chance at six classes.
- Dry-contact reality: forehead dry electrode impedance measured at **532 ± 199 kΩ**; dry generally 50–200 kΩ+ vs <10 kΩ wet; dry gold-pin DC offset settles at −20 ± 10 mV after 20 min with ongoing baseline drift, and EOG carries a DC component of hundreds of mV (https://www.sciencedirect.com/science/article/abs/pii/S0925400516316318, https://arxiv.org/pdf/2201.03612, https://arxiv.org/pdf/2509.07416).

Cost to the build: **zero new parts.** Channel 8 is already spare, `IN8P`/`IN8N` already sketched as a temple-to-temple bipolar pair (netlist line 308), and one more ADS1299 channel costs 4.3–5 mW on a chip already running (https://datasheet.octopart.com/ADS1299IPAG-Texas-Instruments-datasheet-17020782.pdf). Two more pogo islands on flex you are already fabricating.

## 4. The coarse option — blinks, double-blinks, jaw clenches

What already works, from `config.yaml`: blink at 75 µV requiring AF7 **and** AF8 agreement, long blink >0.25 s as the "seal gesture", jaw clench as a 20–40 Hz power ratio of 4.0 on TP9/TP10. Literature backs this as a *solved* problem: consecutive-two-blink classification at 98.67% recall / 95.39% precision / 99.5% mAP50 (https://www.nature.com/articles/s41598-025-07205-0); GAPses' 11-class set at 96.78% includes blink and double-blink; information transfer rate 161.43 bit/min at 81.43% accuracy with a 0.8 s window.

**What the piece loses without gaze: less than it looks.** The artwork maps brain state to tarot cards and the eye is a display. Three observations, the first two grounded in the numbers above and the third my own reading:

1. A mirrored gaze would be **visibly late**. 250 ms processing hop + 250–500 ms partial refresh ≈ 0.5–0.75 s behind the wearer's actual eyes. An observer standing in front of the crown can see the wearer's eyes and the third eye at the same time, so the correspondence is checkable — and it would fail the check. **Fidelity actively hurts here.** A lagging mirror reads as broken; an eye with no correspondence claim at all reads as having its own mind. That is the better artwork.
2. Your own code already encodes this honesty: `EyeState.known=False` renders a visually distinct third state because "a centred eye is a positive claim". A gaze channel you cannot trust is worse than no gaze channel.
3. The one biological coupling that *is* reliable — blink — is also the one that reads most strongly as aliveness to an audience. 100–200 µV of signal, already working, already synchronised, and a blink is legible across a room in a way a 19% pupil offset is not.

## 5. The option that isn't on your list: sense the audience, not the wearer

Nothing in the netlist currently reads the outside world — my grep for IMU/ToF/proximity/mic found no sensor beyond the EEG front end. A **VL53L5CX** 8×8 multizone time-of-flight sensor covers 2–400 cm at up to 60 Hz over I²C at address 0x52; breakout ~$19.95, bare part far less (https://www.pololu.com/product/3417, https://www.st.com/resource/en/datasheet/vl53l5cx.pdf, https://thepihut.com/products/vl53l5cx-8x8-time-of-flight-tof-array-sensor-breakout). One I²C address, one address on an existing bus, no new analog domain, no new power rail of consequence, and the 8×8 zone map gives you *which direction* a person is in.

A third eye that turns toward whoever approaches is the only version where the **audience** can see the causality. That is an inference, not literature — but it is the inference that most changes what the piece does in a room.

## Summary table

| | Parts cost | Board complexity added | Power | Performance | Wearability / look |
|---|---|---|---|---|---|
| EOG glance (ch. 8) | **$0** | 2 pogo islands, 0 new ICs | +4.3–5 mW | 3-state horizontal, marginal, per-wearer | Invisible; already in the design |
| PSOG / IR | ~$15–60 (3–16 emitter/detector pairs) | New analog subsystem + LED drivers; 67 mA pulses next to a 24-bit AFE | 16 mW AFE, 67 mA LED peaks | 2.67° @400 Hz *in a VR frame*; mm slippage breaks it; dies in sunlight | Needs a rigid frame ~1 cm from the face — i.e. spectacles |
| Camera | ~$50–120 | 2nd MCU + PSRAM + 2nd radio; nRF52840 cannot host, BLE cannot carry | 0.7–1.7 W | 1.3–2° @43–60 fps, 20–78 ms, **needs a host** | Boom in front of one eye; breaks standalone operation |
| Commercial tracker | €6,250+ | n/a | n/a | 1.3–1.8°, <10 ms | Research glasses, not a crown |
| Gestures only | **$0** | none | none | 96–99% on blink/double-blink/clench | Already shipping |
| Audience ToF | ~$5–20 | 1 I²C device | ~tens of mW | 8×8 zones, 2–400 cm, 60 Hz | Hidden in the crown; the only one the audience can read |

### Recommendation
**Do not add a gaze sensor. Ship the piece without gaze, and spend the spare ADS1299 channel on a glance *gesture* rather than a gaze *estimate*.**

Concretely, in order:

1. **Kill continuous gaze as a feature, explicitly, in the code and the write-up.** The e-ink third eye tops out at ~3 fps with a mandatory full-flash every ~5 partials and a 1M-refresh minimum lifetime (≈93 hours of continuous animation). Nothing you bolt on the front end changes that. Write the constraint down next to the `EyeState` docstring in `/Users/kai/Documents/SideProjects/Gizmo/crown/outputs/eye.py` so the decision survives you.

2. **Keep `IN8P`/`IN8N` as the temple-to-temple bipolar pair** already sketched at netlist line 308 — it is the right idea and it is free. But reframe what it is for: a **3-state horizontal glance gesture with a dwell requirement (hold ≥500 ms)**, not a pupil-position signal. A gesture tolerates latency and a missed detection; a continuously animated eye does not. Gate it behind the go/no-go calibration you already built (`calibrate_gaze`, eye.py:269) and let it return FAIL per-wearer without taking the piece down. Use it for a single discrete choice where the display can confirm — "glance left to refuse the card, glance right to accept" — where a 0.5 s dwell plus visible confirmation makes a 40 µV signal usable.

3. **Before committing the flex, spend one afternoon measuring the temple pair wet.** Tape two Ag/AgCl electrodes at the exact intended temple island positions, record 15° and 30° glances, and read the peak-to-peak. This is the only number that decides the question and I could not find it in the literature. Wet is an upper bound on dry-on-flex. **Decision rule: if the wet temple pair does not clear 2× your 36–45 µV threshold at 15°, dry pogo pins never will — drop the channel and reallocate IN8 to Fz or a second temporal site.** earEOG's periauricular pair gives ~40 µV at 15°, and the temples are closer to the eyes than the ear, so I expect you clear it — but expect is not measured.

4. **Make the eye's idle behaviour the artwork.** Slow drift, saccade-like jumps at plausible intervals (200–600 ms fixation statistics are in the sources), and blinks borrowed from the wearer's real blink timing — the one biological coupling that is reliable at 100–200 µV and already works. Budget the refreshes: at 1 partial/s you get ~280 h of panel life at the 1M spec; at 3/s you get 93. Pick the idle rate from the lifetime you want, not from what looks smoothest on a bench.

5. **Add the one sensor that is actually worth it: a VL53L5CX-class 8×8 ToF looking outward (~$5–20, one I²C address, no new analog domain).** Let the third eye turn toward whoever approaches. This is the only option in the whole comparison where the audience can see cause and effect, and it costs roughly 1/10th of the cheapest gaze option.

**The strongest version of the piece without gaze**: a crown that reads the wearer's brain state to choose the card, blinks when they blink, accepts jaw clench and long-blink as deliberate input, and turns its third eye toward the person standing in front of it. Everything in that sentence is either already working or costs one I²C device. Nothing in it is late, nothing in it is a correspondence claim the hardware cannot honour, and the one thing an observer can verify — the blink — is the one thing that is rock solid.

Two sentences of rationale for why I am not recommending the optical routes despite their far better raw performance: every working PSOG and camera system puts hardware on a rigid frame roughly 1 cm from the face, in front of or ringing the eye, which a crown structurally does not have and cannot acquire without becoming spectacles; and both are specified 50–100× better than the display can render, which means you would be paying $60–120, a second MCU, a 0.7 W power domain, an EMI problem next to a 24-bit biopotential front end, and the hardest subsystem in the build, to drive three pupil positions at 3 fps.

### Uncertainties
**Not established, in rough order of how much it matters:**

1. **µV/degree for a temple-to-temple bipolar pair.** I found no direct measurement. earEOG's periauricular L8–R8 pair at ~2.7 µV/deg (40 µV at 15°) is the closest proxy and the temples sit closer to the eyes, so the temple pair should be better — but *how much* better is my inference, not literature. **How to settle it:** two wet Ag/AgCl electrodes taped at the exact intended temple island positions, 15° and 30° glances, read peak-to-peak. Half a day. Wet is the upper bound on dry-on-flex; if wet doesn't clear 2× your 36–45 µV threshold, stop.

2. **The actual e-ink panel.** `J5` in the netlist gives no part number — I could not identify the panel, so I used the SSD1680/SSD1681 class (250–500 ms partial) and the generic 1M-vs-10M refresh lifetime spread. That is a 10× uncertainty on panel life and a 2× one on refresh time. **Settle it:** pull the chosen panel's datasheet and read partial-refresh time, recommended partial:full ratio, and rated update count. The idle animation rate should be derived from those three numbers. *[Settled 2026-11-24 — see the open-questions list at the end of this file. Four-colour, ~33 s full refresh measured on the bench, which is far worse than anything assumed here and only strengthens the conclusion.]*

3. **Dry pogo-pin impedance at the temple specifically.** I have 532 ± 199 kΩ for dry forehead and GAPses' area-normalised ~5×10⁷ Ω·mm², but nothing for gold pogo pins on a temple under crown clamping pressure. Impedance mismatch between the two sides of a bipolar pair is what converts common-mode into differential — on a bipolar temple pair with no SRB1, that mismatch *is* your noise floor. **Settle it:** measure both islands on a built flex against a wrist reference, and quantify the mismatch, not just the magnitude.

4. **Whether the horizontal channel's 95.5%-explained-by-AF8 pathology is geometry or a bad electrode.** My reading of the amplitude budget says geometry (a 15° glance is ~2.7 µV/deg even at the best hair-free site, versus 100–200 µV blinks), which is consistent with your forward dipole model. But I cannot rule out that one Muse electrode was simply making poor contact on that recording. The wet temple measurement in (1) resolves both at once.

5. **QVar / electric-charge-variation sensing** (contactless EOG) — 74.5% average classification across 29 users, range 57–89%, and it "degrades significantly near electronic noise sources" (https://arxiv.org/abs/2511.08279). I read only the abstract. I would rule it out on a crown full of switching regulators, an e-ink charge pump and a haptic driver, but that judgement rests on one sentence.

6. **Frame-integrated PSOG with modulated NIR** is genuinely promising for ambient rejection (400/800/1600/3200 Hz modulation) but the March 2026 paper is a feasibility study with human-subject validation as future work, and MDPI blocked my fetch so I have only the search-result summary. If a validated open design appears with ≤4 sensor pairs and no close frame requirement, option 1 is worth re-opening.

7. **Jaw-clench and double-blink false-positive rate in the field**, i.e. while walking, talking, and being photographed. The literature numbers (96–99%) are from seated lab sessions. VergeIO's motion-artifact pipeline plus preamble-based activation exists precisely because of this, and is the approach I would copy. **Settle it:** record 20 minutes of the crown being worn while the wearer talks to someone, and count false triggers.

8. **My bitrate and refresh-count arithmetic** is clearly marked above but is mine, not cited: 2.95 Mbps for 248×248 grey MJPEG at 60 fps and 10:1, and 93 hours at 3 refreshes/s against a 1M-refresh spec. Both are simple enough to re-check in thirty seconds and both are load-bearing for the recommendation.

### Sources
- https://arxiv.org/html/2506.07193v1
- https://www.nature.com/articles/s41598-025-16839-z
- https://arxiv.org/html/2406.07903v3
- https://arxiv.org/abs/2507.02187
- https://pmc.ncbi.nlm.nih.gov/articles/PMC8471050/
- https://www.researchgate.net/figure/Electrodes-placement-The-EOG-signal-changes-approximately-20-microvolts-for-each-degree_fig1_220122874
- https://isn.ucsd.edu/courses/beng186b/project/2021/Donnelly_Hofflich_Lee_Lunardhi_Tor_EOG_eye_gaze_communication_device.pdf
- https://ar5iv.labs.arxiv.org/html/2009.06875
- https://arxiv.org/pdf/2009.06875
- https://dl.acm.org/doi/10.1145/3131672.3131682
- https://www.cs.dartmouth.edu/~xia/publication/sensys17-ligaze/
- https://arxiv.org/pdf/1707.05413
- https://arxiv.org/pdf/1909.05655
- https://pmc.ncbi.nlm.nih.gov/articles/PMC13166040
- https://doi.org/10.3390/s26072065
- https://docs.eyetrackvr.dev/how_to_build/part_list
- https://docs.eyetrackvr.dev/getting_started/led_safety
- https://github.com/EyeTrackVR/OpenIris
- https://huyang.life/Projects/EyeTrackVR/EyeTrackVR.html
- https://arxiv.org/html/2505.24081v1
- https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/current-consumption-measurement-modules.html
- https://www.seeedstudio.com/blog/2026/05/06/esp32-camera-guide/
- https://devzone.nordicsemi.com/f/nordic-q-a/72345/camera-interface-for-nrf52840
- https://devzone.nordicsemi.com/f/nordic-q-a/47154/scalable-image-capturing-solution-on-the-nrf52840
- https://devzone.nordicsemi.com/nordic/nordic-blog/b/blog/posts/nrf52840-gatt-data-throughput-with-zephyr-rtos
- https://dev.to/numbpill3d/tinyml-on-esp32-s3-person-detection-without-sending-anything-to-the-cloud-ggp
- https://www.hackster.io/news/plumerai-brings-its-tinyml-people-detection-model-to-espressif-s-low-cost-esp32-s3-22d1dc58cd72.amp
- https://arxiv.org/pdf/2604.24331
- https://pupil-labs.com/products/neon/specs
- https://pupil-labs.com/products/neon/shop
- https://www.makerguides.com/partial-refresh-e-paper-display-esp32/
- https://www.good-display.com/product/412.html
- https://zbotic.in/e-paper-partial-refresh-faster-updates-for-dynamic-content/
- https://www.visionect.com/blog/epaper-lifespan/
- https://www.good-display.com/faq/1.html
- https://e-ink-reader.ru/eink_degradation_en.php
- https://www.sciencedirect.com/topics/engineering/saccades-and-fixation
- https://www.britannica.com/science/saccade
- https://www.nature.com/articles/s41598-022-09029-8
- https://www.bitbrain.com/blog/eeg-artifacts
- https://www.tmsi.artinis.com/blog/common-physiological-artifacts-in-eeg-signals
- https://www.emotiv.com/neuroscience/eeg-artifacts
- https://www.nature.com/articles/s41598-025-07205-0
- https://www.sciencedirect.com/science/article/abs/pii/S0925400516316318
- https://arxiv.org/pdf/2201.03612
- https://arxiv.org/pdf/2509.07416
- https://datasheet.octopart.com/ADS1299IPAG-Texas-Instruments-datasheet-17020782.pdf
- https://www.digikey.com/en/products/detail/texas-instruments/ADS1299IPAG/3675170
- https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10401956
- https://arxiv.org/abs/2606.03774
- https://lumileds.com/AB191-4-LUXEON-IR-Family-Eye-Safety-Application-Brief
- https://www.renesas.com/en/document/apn/an1737-eye-safety-proximity-sensing-using-infrared-light-emitting-diodes
- https://www.pololu.com/product/3417
- https://www.st.com/resource/en/datasheet/vl53l5cx.pdf
- https://thepihut.com/products/vl53l5cx-8x8-time-of-flight-tof-array-sensor-breakout
- https://arxiv.org/abs/2511.08279

---

## Lens 3 — montage design on the ADS1299 (register-level), for the tarot crown Phase-2 board

### Findings
SOURCES READ IN FULL (text extracted locally, not snippets): TI SBAS499C ADS1299/-4/-6 datasheet Rev C Jan-2017 (https://www.ti.com/lit/ds/symlink/ads1299.pdf), TI SLAU443B ADS1299EEG-FE user guide (https://www.ti.com/lit/ug/slau443b/slau443b.pdf), IFCN "Electrooculography: technical standards and applications", Clin. Neurophysiol. EEG Suppl 52 ch.5 (https://media.journals.elsevier.com/content/files/clinph-chapter-5-14084402.pdf), earEOG paper (https://arxiv.org/html/2506.07193v1, published https://www.nature.com/articles/s41598-025-16839-z), EOG de-drifting paper (https://arxiv.org/pdf/2509.07416). TI E2E threads returned HTTP 403 to the fetch tool; one E2E sentence quoted below is from a search-result snippet only and is marked. Note: /Users/kai/Documents/SideProjects/Gizmo/hardware/netlist-review-pass2.md already contains a Lens-2 ADS1299 review that reaches several of the same conclusions (100 kΩ patient-leg resistors, differential CFilt, the SRB1/bipolar conflict, the gain-headroom problem); everything below is built on top of it and uses its reference designators.

=== 1. BIPOLAR vs SRB1 — the decision is GLOBAL, not per channel (datasheet-settled) ===
MISC1 bit 5 (addr 15h) is one bit for all eight channels: "This bit connects the SRB1 to all 4, 6, or 8 channels inverting inputs. 0: Switches open / 1: Switches closed" (SBAS499C §9.6.1.15). I rendered Figure 18 (Input Multiplexer Block for One Channel, p.20) as an image to read the switch gating directly: the switch from the INxN PIN to PGAN is gated by "MAIN AND /SRB1" (SRB1 with an overbar), and the switch from the SRB1 node to PGAN is gated by "MAIN AND SRB1". So setting MISC1[5]=1 physically disconnects the INxN pins of ALL eight channels from their PGAs. A TI E2E reply states the same thing (search snippet, thread itself 403): "When using the SRB1 pin, the negative inputs to the PGA become disconnected from the physical INxN pins as well as the current sources used for lead-off detection" (https://e2e.ti.com/support/data-converters-group/data-converters/f/data-converters-forum/795381/). Corroborating: SLAU443B §4.6.2 tells you to physically remove the J6 negative-input jumpers before enabling SRB1.
=> The netlist's "ALT (optional eye-tracking channel): IN8P = left-temple island, IN8N = right-temple island" is NOT compatible with the rest of the design as written (every INxP against SRB1). It is one or the other. (netlist-review-pass2.md already flags this; I confirm it from the figure.)

Noise consequence — SRB1 costs essentially nothing: TI measured 1.27 µVpp with inputs shorted through two 5 kΩ resistors vs 1.28 µVpp with the negative inputs routed through SRB1 (SLAU443B §8.2/§8.3). Buffering SRB1 with an OPA376 made it WORSE (§8.4). So noise is not a reason to prefer either.
Leakage consequence — SRB1 is a reason to NOT share: "The typical leakage current on ADS1299 channel is 200 pA. So for a 16 channel system total leakage may be as large as 3.2 nA" (SLAU443B §8.4). Datasheet spec is ±300 pA max (SBAS499C §7.5). Seven channels sharing one dry earlobe reference = up to 2.1 nA through one contact.
Common-mode consequence — this is the real argument and it is quantitative. Chip CMRR is −110 dB min / −120 dB typ at 50/60 Hz, and DC input impedance ≥1000 MΩ with lead-off off (500 MΩ with the 6 nA sources on), input capacitance 20 pF (SBAS499C §7.5). But the EFFECTIVE CMRR of a biopotential channel is set by source-impedance imbalance, CMRR_eff ≈ Z_in/|Z1−Z2| (Winter & Webster 1983; restated at https://ez.analog.com/ez-blogs/b/engineerzone-spotlight/posts/precision-low-power-understanding-cmrr-and-rld-in-biopotential-signal-chains — snippet). With the ADS1299's own 20 pF, X_C(50 Hz) = 159 MΩ, so a 1 MΩ imbalance between the two legs of a channel caps CMRR_eff at ~44 dB — 66 dB worse than the silicon. A dry pogo island (tens to hundreds of kΩ) against an earlobe clip of different construction has a big |Z1−Z2|; two identical dry islands on the same flex at the same pressure have a small one. That, not noise, is what true-bipolar-with-matched-electrodes buys.
Range consequence: full scale is ±VREF/gain = ±4.5 V/gain regardless of the ±2.5 V rails (SBAS499C Eq.5, VREF = 4.5 V nominal, §7.3). The input common-mode window is AVDD−0.2−(gain·V_MAX_DIFF/2) > CM > AVSS+0.2+(gain·V_MAX_DIFF/2) (Eq.4). At gain 24 full-scale differential (187.5 mV) the CM window collapses to ±50 mV about mid-supply — i.e. at high gain the BIAS drive MUST be holding the body at 0 V or the channel goes nonlinear before it clips.
Honest counter-argument (worth stating to the user): with 24-bit DC coupling and simultaneous sampling, a hardware bipolar pair is NOT mathematically better than the software difference of two referential channels — (LT−REF)−(RT−REF) cancels REF exactly, and the CM→DM imbalance term works out to the same (Z_LT−Z_RT)/X_C either way. A hardware pair wins in exactly two situations: (a) the shared reference electrode lifts or goes noisy — referential channels all fail together and a saturated channel cannot be subtracted, the bipolar pair keeps working; (b) DC headroom, because a matched pair's offset is far smaller than island-vs-earclip.

=== 2. DC / held-gaze path ===
The ADS1299 has NO AC coupling and no high-pass filter anywhere. There is no register for it; the signal path is DC from pin to code. SLAU443B lists "Configurable for dc-coupled inputs" as a board feature; AC coupling only ever comes from external series capacitors, and the current netlist has resistors (R16–R23), so the design is already DC-coupled. SBAS499C §10.2.2 is explicit that this is the intended mode: "The ADS1299 24-bit resolution allows the signal to be dc-coupled to the ADC because small EEG signal information can be measured in addition to a significant dc offset", and the EEG design-requirements table (Table 29) lists Coupling = dc.
What limits a HELD gaze is therefore never the converter. Chip DC specs: offset error 60 µV, offset drift 80 nV/°C, gain drift 3 ppm/°C, input-referred noise 0.14 µVrms / 0.98 µVpp at gain 24 and 250 SPS (SBAS499C §7.5, Table 4). Over a 20 °C warm-up the chip drifts 1.6 µV. The electrode drifts 100–1000× that.
Input bias current × dry electrode is the dominant near-DC error. SLAU443B §8.2: "The input bias current is as a result of chopping the PGA to remove flicker noise. This bias current doesn't manifest itself as noise and appears like a DC offset in presence of 5K input impedance." Spec ±300 pA (SBAS499C §7.5). Dry skin-electrode impedance at ~1 Hz is 10 kΩ–1 MΩ per cm² and rises further toward DC (https://pmc.ncbi.nlm.nih.gov/articles/PMC9088920/ and https://iopscience.iop.org/article/10.1088/2057-1976/ae3e9c, search snippets; gold dry pins measured 66.7 kΩ at 50 Hz in https://pmc.ncbi.nlm.nih.gov/articles/PMC4310472/). With 100 kΩ series resistors plus a 1 MΩ dry contact: 300 pA × 1.1 MΩ = 330 µV of static offset per input, and — this is the number that matters — if that contact resistance changes by 50% while the wearer warms up, the channel moves by ~165 µV with no eye movement. At a temple pair that is equivalent to roughly 15–30° of apparent gaze. Reported dry-electrode intrinsic drift is additional: 0.946 µV/s (≈57 µV/min) for a good micro-textured dry electrode, 15.6–20.9 mV equilibrium DC offset (https://pmc.ncbi.nlm.nih.gov/articles/PMC13173332/, snippet).
Settling/latency: Table 7 gives 32777 t_CLK at DR=110, i.e. 16.0 ms at f_CLK = 2.048 MHz — the settling after START and after ANY CHnSET gain/MUX change. Also "an internal reset is automatically issued to the digital filter whenever the CONFIG1 register is set to a new value" (§9.4.2) — do not rewrite CONFIG1 at runtime. The decimation filter is a 3rd-order sinc; DR is GLOBAL ("This setting is a global setting that affects all channels", §9.3.2.1), so the eye channels cannot run at a different rate from the EEG.
Lead-off (free dry-contact diagnostic, needs INxN in circuit): LOFF register — ILEAD_OFF = 6 nA / 24 nA / 6 µA / 24 µA, FLEAD_OFF = DC / 7.8 Hz / 31.2 Hz / f_DR/4, COMP_TH 95%…70% (§9.6.1.5), comparators enabled by CONFIG4[1] PD_LOFF_COMP. 24 nA at 31.2 Hz into a 200 kΩ contact gives 4.8 µV — recoverable by narrowband detection against a 0.2 µVrms floor — and is ~400× below the 10 µA patient auxiliary-current limit. Caveat: 31.2 Hz sits inside the EEG beta band, so run it only in a don-time calibration window.
BIAS loop numbers: internal BIASREF = (AVDD+AVSS)/2 = 0 V with BIASREF_INT=1; integrated noise 2 µVrms in 150 Hz; GBW 100 kHz; slew 0.07 V/µs; CM input range AVSS+0.3 … AVDD−0.3; short-circuit current 1.1 mA (§7.5). DC loop gain = Rf·N/330 kΩ (§10.2.2 Eq.11) — note the datasheet contradicts itself, Figures 38 and 73 draw 220 kΩ at each PGA tap. With R25 = 1 MΩ / C42 = 1.5 nF (TI's typical values, Fig.38) the loop pole is 1/(2π·1M·1.5n) = 106 Hz, so it still has authority at 50/60 Hz. R26 = 270 kΩ sits OUTSIDE the feedback loop, in series with the body, so a 1 MΩ dry earlobe forms a 270k:1M divider that throws away ~75% of the loop's common-mode authority — this directly costs you mains rejection on a 40 µV eye signal.

=== 3. Gain — per channel, and the intuition is backwards ===
GAINn[2:0] lives in each CHnSET register (addresses 05h–0Ch, bits 6:4), so gain IS per channel: 1, 2, 4, 6, 8, 12, 24 (§9.6.1.6). Input-referred noise at 250 SPS (Tables 1–4): gain 1 → 1.08 µVrms/7.59 µVpp; gain 4 → 0.31/2.16; gain 6 → 0.23/1.62; gain 8 → 0.20/1.38; gain 12 → 0.16/1.13; gain 24 → 0.14/0.98. Full scale: ±4.5/G → gain 4 = ±1.125 V, 8 = ±562 mV, 12 = ±375 mV, 24 = ±187.5 mV. LSB = 4.5/(G·2^23) → 22.4 nV at gain 24, 44.7 nV at 12, 67 nV at 8.
The whole gain range is noise-irrelevant for this project: the project's own measured system floor is 3.6–6.4 µV, and even a 100 kΩ series resistor alone contributes 0.33 µVrms in a 65 Hz band. Going from gain 24 to gain 8 costs 0.14 → 0.20 µVrms (an increase of 0.06 µVrms, i.e. ~1% of the measured floor when added in quadrature) and buys 3× the DC headroom. So gain on this part is purely a DC-headroom decision.
Which flips the premise of the question. "EOG is 10–100× larger than EEG" is true of the signals and irrelevant to the setting, because the dry-electrode DC offset is 100–1000× larger than either (15.6–20.9 mV for a matched pair of good dry electrodes; 100–300 mV for a dry island against a different-metal earlobe clip, per netlist-review-pass2.md). The TRUE-BIPOLAR EYE CHANNEL, having two identical electrodes, can therefore run a HIGHER gain than the referential EEG channels, not a lower one.

=== 4. How much eye signal is actually there (for sizing, all measured) ===
Canonical canthi EOG: "approximately linear relationship for angles up to 30° and amounting to about 15 to 20 µV per degree of eye rotation" (IFCN Clin. Neurophysiol. EEG Suppl 52, ch.5, p.225). Corneoretinal standing potential 0.4–1.0 mV depending on subject (arXiv 2509.07416 §II.A).
Periauricular (≈ where TP9/TP10 sit), measured on an OpenBCI Cyton — i.e. on an ADS1299 — with gold-plated flex electrodes, 125 SPS, 0.1–15 Hz band-pass: best horizontal montage was the ear-to-ear bipolar L8–R8 (r = 0.81 to gold-standard EOG; best single-ear pairs only r = 0.41–0.52). Deflections: 7.5° left −14.16 µV, 15° left −39.21 µV, 7.5° right +15.37 µV, 15° right +40.16 µV → ≈2.6–2.7 µV/degree, linear. Vertical was impractical from the ears (best r = 0.28). In-ear electrodes (Favre-Félix et al.) gave ~50 µV for a 30° saccade; the periauricular headphone reached ~150 µV (arXiv 2506.07193 / Sci Rep s41598-025-16839-z).
That bounds the crown: 15–20 µV/deg at the canthi, 2.6 µV/deg at the ears. A temple island at pupil height, 1–2 cm lateral to the outer canthus, sits between them — MY INFERENCE, 5–12 µV/deg, not measured. Even at the pessimistic 5 µV/deg, a deliberate 20° glance = 100 µV against the project's measured 3.6–6.4 µV floor (SNR 15–28), versus the 36–45 µV threshold that AF7/AF8 could not reach. Note the earEOG result also says the BEST available derivation is left-to-right across the head, which is exactly the netlist's temple-to-temple sketch.

### Recommendation
ARCHITECTURAL DECISION: do not use SRB1 (the register bit) at all. Build the referential montage EXTERNALLY — fan the reference electrode out on the MAIN board to IN1N…IN6N through its own series resistors — and keep MISC1 = 0x00 so every channel is pin-level bipolar. You then choose per channel what sits on the N input, which is the only way to have referential EEG and a true bipolar eye pair on one ADS1299. Cost: six 0402 resistors next to the chip and six short traces; zero extra flex conductors (REF_ELECTRODE already crosses on J20.10); no connector change. Benefits: per-channel freedom, N-side lead-off (LOFF_SENSN) becomes usable so you can tell the wearer the crown is not seated, and the eye pair survives an earlobe clip falling off.

8-CHANNEL ALLOCATION (channel / INxP / INxN / gain / type):
  CH1  AF7 island        / REF_BUS        / gain 8  / referential  — frontal EEG + blink; keeps the Phase-1 blink detector working unchanged
  CH2  AF8 island        / REF_BUS        / gain 8  / referential  — same
  CH3  TP9 island        / REF_BUS        / gain 8  / referential  — alpha (must stay referential: a hardware TP9–TP10 pair would subtract away the alpha, which is correlated across the two sites)
  CH4  TP10 island       / REF_BUS        / gain 8  / referential  — alpha
  CH5  LEFT TEMPLE (LT)  / REF_BUS        / gain 8  / referential  — left temple seen alone; this is what diagnoses the Phase-1 failure mode where one electrode explained 95.5% of the difference
  CH6  RIGHT TEMPLE (RT) / REF_BUS        / gain 8  / referential  — right temple seen alone
  CH7  RT (2nd tap)      / LT (2nd tap)   / gain 12 / TRUE BIPOLAR — the gaze channel. Reference-free; keeps working if the ear clip lifts; matched electrodes so CMRR_eff is set by |Z_LT−Z_RT| instead of island-vs-earclip
  CH8  AF8 (2nd tap)     / IO_R (right infraorbital) / gain 12 / TRUE BIPOLAR — vertical EOG; supraorbital-to-infraorbital is the only derivation that makes vertical gaze (not just lids) measurable, since the earEOG work shows vertical is impractical from the ears
Electrode positions: LT/RT at pupil height, 1–2 cm lateral to the outer canthus on the temple, held by side arms descending in front of the ear — hairless, crown-reachable, and the closest legal approximation to the clinical canthi pair. IO_R on the right cheekbone below the eye, carried by a descending ornament (a "tear" on a tarot crown is defensible); build CH8 only if that ornament exists. If it does not: power CH8 down (PD8=1, MUX8=001 input-short) rather than inventing a third use for it, or make it Fpz-vs-REF as a midline/artifact monitor.
DROP: Fz, O1 and O2 (the current optional E_CH5/E_CH6/E_CH7 islands). Reason: all three are under hair, where dry pogo pins do not make a stable contact, and the project's EEG need (band power → tarot card) is served by TP9/TP10 + AF7/AF8. They are already DNP, so this is a relabelling of pads and FPC pins that already exist — the three freed island slots become LT, RT and IO_R.
Both electrodes of a bipolar pair may also be tapped by a referential channel (CH5/CH6 and CH7 share the temple islands; CH2 and CH8 share AF8). Electrically fine — the island then sources 2 × 300 pA.

GAIN RULE (make it runtime, not a constant): at don time set all channels to gain 1 (FSR ±4.5 V, nothing can clip), read the raw DC per channel, then set per-channel gain to the largest value satisfying G ≤ 3/|V_offset| (volts), i.e. ≤50 mV → gain 24 allowed, ≤150 mV → gain 12, ≤300 mV → gain 8. Wait 16 ms (32777 t_CLK, Table 7) after every CHnSET write before trusting data. Log the raw DC level of every channel every second so you can see a channel walking toward the rail before the data is ruined.

REGISTER INITIALISATION (concrete):
  CONFIG1 = 0x96  (DR=110 → 250 SPS, lowest noise; CLK_EN=0 since CLKSEL is strapped high; do not rewrite at runtime — it resets the digital filter)
  CONFIG2 = 0xC0  (no test signal). For a DC-path self-test use 0xD3: internal cal, CAL_FREQ=11 "at dc", amplitude 1×(VREFP−VREFN)/2400 = 1.875 mV — a genuine DC step through the whole chain.
  CONFIG3 = 0xEC  (PD_REFBUF=1 — mandatory, the part wakes in EXTERNAL reference mode and this board has no external reference; BIASREF_INT=1; PD_BIAS=1)
  CONFIG4 = 0x02 during the don-time contact check (PD_LOFF_COMP=1), 0x00 in normal running
  LOFF    = 0x06 during the contact check (COMP_TH 95%/5%, ILEAD_OFF=01 → 24 nA, FLEAD_OFF=10 → 31.2 Hz AC), 0x00 otherwise
  MISC1   = 0x00  (SRB1 OFF — this is the whole point)
  CHnSET  = 0x40 (gain 8, MUX=000) for CH1–CH6; 0x50 (gain 12) for CH7–CH8; 0x81 (PD=1, MUX=001) for any unused channel
  BIAS_SENSP = 0x0F, BIAS_SENSN = 0x0F  (CH1–CH4 both sides: enable P and N together per channel, otherwise the differential component leaks into the common-mode loop). Deliberately exclude CH7/CH8 so a large EOG differential never enters the bias loop.
  LOFF_SENSP = per-electrode during the check; LOFF_SENSN on EXACTLY ONE channel — SBAS499C §10.2.3: "when configured in a referential montage, only use one lead-off current source with the reference electrode", and with the external fan-out every N-side source would otherwise sum into the same reference node.

NETLIST CHANGES IMPLIED (/Users/kai/Documents/SideProjects/Gizmo/hardware/netlist.txt — NOT edited, as instructed). All of these ride on top of netlist-review-pass2.md's recommendations (R16–R23 = R24 = 100 kΩ 1% thin film, differential CFilt, ESD fitted not DNP) and reuse its designator reservations:
 §5 "SRB1": delete "R24.2, U10.SRB1". Tie U10.SRB1 → AVSS_N2V5 (§10.1.1: "Tie SRB1 and SRB2 directly to AVSS or leave them floating if unused"). Keep R24 in the BOM as DNP so SRB1 remains a fallback build.
 §5 new net REF_BUS: J16.1 (left earlobe) → REF_BUS directly (no series part here), then REF_BUS → R48 → IN1N, R49 → IN2N, R50 → IN3N, R51 → IN4N, R52 → IN5N, R53 → IN6N. R48–R53 = 100 kΩ, SAME value/tolerance/reel as R16–R23. Do NOT also put a 100 kΩ in the common REF_BUS path — each leg's own resistor is the single-fault limiter (one damaged pin = 2.5 V/100 kΩ = 25 µA, identical to the present SRB1 arrangement), and a series part ahead of the fan-out would unbalance the P and N legs' RC.
 §5 bipolar taps (new parts): R55 = 100 kΩ, E_CH5 (LT net) → U10.IN7N. R22 moves its source from the deleted E_CH7 to E_CH6 (RT net) → U10.IN7P. R23 moves its source from E_CH8 to E_CH2 (AF8 net) → U10.IN8P. R56 = 100 kΩ, E_CH8 (now the IO_R cheek island) → U10.IN8N.
 §5 filter topology (this is the single biggest signal-integrity fix and the review already called it): add C89–C96, 2.2 nF C0G/NPO, DIFFERENTIALLY across IN1P–IN1N … IN8P–IN8N. With 100 kΩ on both legs that is a 360 Hz differential pole, clear of the band and far below f_MOD = 1.024 MHz. §10.2.2: "the filter is advised to be formed by using a differential capacitor CFilt that shunts the inputs rather than individual RC filters whose capacitors shunt to ground. The differential capacitor configuration significantly improves common-mode rejection because this approach removes dependence on component mismatch." Demote C34–C41 (currently INxP → AVSS) to 100–220 pF C0G common-mode caps and ADD the matching N-side set — or, my preference for dry electrodes, DNP them entirely: with a 1 MΩ electrode imbalance, larger CM caps make the CM→DM conversion WORSE, not better.
 §5 BIASIN: add R63 = 100 kΩ, BIAS_OUT → U10.BIASIN, so the MUX can reroute the bias drive to a scalp island if the right ear clip falls off (§9.3.1.1.6 / Figure 33). Leave BIASREF open (correct for BIASREF_INT=1).
 §5 R26: keep ≥270 kΩ for the 9 µA limit but note in the netlist that it sits outside the bias feedback loop and divides against the earlobe contact impedance; specify a gelled or Ag/AgCl ear clip for BIAS, not a dry one.
 §6 island renames (pads and FPC pins unchanged — this is the elegant part): E_FZ_PINS (P29–P35) → E_LT_PINS, now FITTED. E_O1_PINS (P36–P42) → E_RT_PINS, now FITTED. E_O2_PINS (P43–P49) → E_IOR_PINS, DNP unless the cheek ornament is built. R34/R35/R36 and U23/U24/U25 follow the renames.
 §5b J20/J22: rename J20.14/J22.14 E_CH5 → LT (fitted), J20.15/J22.15 E_CH6 → RT (fitted), J20.16/J22.16 E_CH7 → IO_R (DNP). Note deliberately in the netlist that pins 14/15 have no guard BETWEEN them and that this is correct: LT and RT are the two halves of one differential pair and should be routed as a tightly coupled pair so interference arrives common-mode; keep the guards on the outside of the group. The IO_R cheek contact needs a physical route down the right cheek — add it to the mechanical drawing, not just the netlist.
 §5 ESD: the N-side legs are now patient connections too. Extend the D3–D10 low-leakage clamp set (<100 pA, to AVDD_P2V5/AVSS_N2V5, fitted not DNP per the pass-2 review) with D18–D24 on REF_BUS and on IN7N/IN8N.
 §6 buffers U19–U25: with bias-current drift identified as the dominant near-DC error (300 pA × a changing MΩ contact ≈ 150 µV ≈ 15–30° of apparent gaze), the DNP active-buffer option is the one place it could genuinely pay — an OPA376-class follower has ~0.2 pA input bias, a 1500× reduction, and its own offset drift (~1 µV/°C) is 100× smaller than what it replaces. But fitting it (a) deletes the series current limit unless R41–R47 are added as the pass-2 review requires, and (b) kills DC and AC lead-off on that electrode, because the buffer blocks the excitation current from reaching skin. My recommendation: keep buffers DNP on all islands for the first build, and if drift proves fatal on bench measurement, fit them ONLY on LT and RT (the two channels where drift costs you the product) with R41/R42 in place, and accept losing lead-off on those two sites.
 §10 checklist: add "[ ] MISC1 = 0x00 verified in firmware; SRB1 pin tied to AVSS" and "[ ] per-channel DC level logged and gain auto-ranged at don time".

FIRMWARE CONSEQUENCE (because the hardware alone will not get you a held gaze): the chain is DC-coupled with no analog high-pass, and the dominant error is slow. Detect the SACCADE, not the level — a 20–100 ms step, which is far faster than any drift mechanism (the de-drifting literature makes exactly this point: "eye movements, such as saccades, remain unaffected by drift due to their short duration"). Integrate detected steps to maintain an estimated gaze angle, re-zero on blinks and on long fixations, and treat the raw DC level only as a sanity bound. A 0.1–0.5 Hz digital high-pass plus step integration is the standard answer and is what the published dry/ear EOG systems use (0.1–15 Hz in the earEOG work).

### Uncertainties
1) The actual µV/degree at a crown-mounted temple island is NOT established — 5–12 µV/deg is my interpolation between the IFCN canthi figure (15–20 µV/deg) and the measured periauricular figure (2.6–2.7 µV/deg). Settle it on the existing Muse or a breadboarded ADS1299 before committing the flex: stick two gel electrodes at the intended LT/RT sites, one at each outer canthus, record a scripted 0/±10/±20/±30° gaze sequence, and report the ratio of the two bipolar derivations. One 20-minute experiment collapses the entire uncertainty.
2) The dry-electrode DC resistance of a 7-pogo-pin island on temple skin, and how fast it changes over a 30-minute wear, are unmeasured. This sets the bias-current drift term (300 pA × ΔR) that I have argued is the limiting error. Measure it directly with the ADS1299's own AC lead-off (24 nA at 31.2 Hz) logged for 30 minutes on a worn prototype; if ΔR over 10 minutes exceeds ~300 kΩ, fit the buffers on LT/RT.
3) The E2E sentence confirming that SRB1 disconnects the INxN pins came from a search snippet; e2e.ti.com returned 403 to the fetch tool. The underlying claim is independently settled by Figure 18's "MAIN AND /SRB1" switch gating in SBAS499C and by SLAU443B §4.6.2, so I regard it as confirmed, but if you want a quotable TI reply, open the thread in a browser.
4) The BIAS loop tap resistance is ambiguous in TI's own document: Figures 38 and 73 draw 220 kΩ, §10.2.2 Eq.11 says 330 kΩ. Loop gain with R25 = 1 MΩ and 8 taps is therefore 24 or 36. Treat it as a range; it does not change any decision above but it does change the predicted mains rejection.
5) Whether BIAS_SENSP/BIAS_SENSN taps sense the PGA input or output common mode is drawn ambiguously in Figure 38; my "enable P and N together per channel" advice follows from TI's own statement that the taps are in parallel for common-mode signals, but verify it on the bench by injecting a 50 Hz common-mode signal and comparing BIAS_SENS settings.
6) I have assumed the project is willing to add a cheek contact for CH8. If it is not, vertical gaze (as opposed to blinks) is probably not recoverable from crown-reachable sites at all — the earEOG study's best vertical correlation from around the ears was r = 0.28, which they themselves call impractical. That would be an honest reason to scope vertical down to blinks only, which already work.
7) Per-channel gain is confirmed from the register map, but the 16 ms settling after a gain change means any runtime auto-ranging produces a visible glitch; whether the tarot-crown interaction can tolerate that during a performance is a design question, not a datasheet one.

### Sources
- https://www.ti.com/lit/ds/symlink/ads1299.pdf
- https://www.ti.com/lit/ug/slau443b/slau443b.pdf
- https://media.journals.elsevier.com/content/files/clinph-chapter-5-14084402.pdf
- https://arxiv.org/html/2506.07193v1
- https://www.nature.com/articles/s41598-025-16839-z
- https://arxiv.org/pdf/2509.07416
- https://e2e.ti.com/support/data-converters-group/data-converters/f/data-converters-forum/795381/ads1299-srb1-referential-montage-with-ac-lead-off-impedance-checking
- https://e2e.ti.com/support/data-converters-group/data-converters/f/data-converters-forum/551341/ads1299-srb-bias-and-reference
- https://ez.analog.com/ez-blogs/b/engineerzone-spotlight/posts/precision-low-power-understanding-cmrr-and-rld-in-biopotential-signal-chains
- https://pmc.ncbi.nlm.nih.gov/articles/PMC9088920/
- https://pmc.ncbi.nlm.nih.gov/articles/PMC4310472/
- https://pmc.ncbi.nlm.nih.gov/articles/PMC13173332/
- https://iopscience.iop.org/article/10.1088/2057-1976/ae3e9c
- https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0190420
- https://www.mdpi.com/2079-9292/9/6/970

---

## LENS 2 — what is reachable from a crown, and how well

### Findings
## 0. Headline

Your geometry hypothesis is correct, but the cause is one axis you probably didn't suspect, and the fix is **not** the temple-to-temple pair sketched in the netlist. Electrode **height relative to the eye** dominates; lateral position matters much less, and going *more* lateral (to the temples) makes things **worse**, not better. The winning crown-reachable position is the **lateral orbital rim at eye level** — roughly 35 mm straight down from where AF7/AF8 currently sit.

Separately, I found a second, probably larger problem that is not about placement at all: **7 pogo pins have ~0.05 cm² of contact area, which puts your dry island impedance near 1 MΩ** — and your board has active buffers already designed in but marked DNP.

---

## 1. Established literature: the sensitivity scale

| Position | Sensitivity | Source |
|---|---|---|
| Peri-orbital (canthi) | **8–33 µV/°** | [PLOS ONE 0190420](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0190420), citing its refs 11, 18 |
| Peri-orbital (review) | **5–20 µV/°** | [Bulling, JAISE 2009, §2](https://www.collaborative-ai.org/publications/bulling09_jaise.pdf) |
| AASM clinical HEOG | ~20 µV/° | [ScienceDirect EOG overview](https://www.sciencedirect.com/topics/neuroscience/electrooculography) |
| Periauricular, ~5.2 cm from eye | **2.68 µV/°** (15° → 39.2/40.2 µV) | [earEOG, arXiv 2506.07193](https://arxiv.org/html/2506.07193v1) |
| In-ear canal | **2.2 ± 0.5 µV/°** (lit. ~3 µV/°) | [PLOS ONE 0190420](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0190420) |
| Forehead-only, horizontal | **~1/3 of conventional**; vertical ~1/9 | [Heo et al., Sensors 2017, PMC5539556](https://pmc.ncbi.nlm.nih.gov/articles/PMC5539556/) |

Corneo-retinal potential 0.4–1.0 mV; EOG bandwidth 0–30 Hz; up to 50% CRP change with dark adaptation ([Bulling](https://www.collaborative-ai.org/publications/bulling09_jaise.pdf), [ISCEV standard](https://pmc.ncbi.nlm.nih.gov/articles/PMC5309273/)). Achieved accuracy: gold-standard EOG 2.68°±2.23° MAE, earEOG 4.34°±3.99° ([earEOG](https://arxiv.org/html/2506.07193v1)); 15 peri-orbital electrodes → 2.80° MAE over ±50° ([PMC10712680](https://pmc.ncbi.nlm.nih.gov/articles/PMC10712680/)).

## 2. The falloff model (this part is my inference, but it is calibrated and cross-checked)

I pulled real 10-05 coordinates from [FieldTrip's `standard_1005.elc`](https://raw.githubusercontent.com/fieldtrip/fieldtrip/master/template/electrode/standard_1005.elc) (346 positions, mm, RAS) and placed both eye dipoles at x=±34, y=70, z=−47 mm in that frame. Sensitivity of a bipolar pair = |V(A)−V(B)| for a lateral dipole increment, with V ∝ (p̂·r)/rⁿ.

**Infinite-medium physics (n=3) does not fit the data.** Fitting to the two independent distant anchors gives **n ≈ 2.0–2.5** (i.e. magnitude falls as 1/r to 1/r^1.5, not 1/r²) — expected, since the head is a bounded layered conductor, which flattens the falloff. Calibrated to canthi = 16 µV/°, the model returns 2.1–4.0 µV/° at the periauricular site (measured 2.68 ✓) and 1.4–2.8 µV/° in-ear (measured 2.2 ✓) — both within ~1.5×.

**The model independently reproduces your own measurement.** Muse's forehead pads are documented to land near **Fp1/Fp2 on many heads**, not true AF7/AF8 ([MuseMonitor technical manual](https://www.musemonitor.com/Technical_Manual.php)). Model: Fp1/Fp2 = **1.3–2.5 µV/°** → **18–35° of gaze** to clear your 36–45 µV threshold. Your forward model said 19–50°. Two independent routes, same answer.

**Why Fp1/Fp2 is the worst possible choice:** Fp1/Fp2 sit at x=±29.7 mm while the eye centres are at ±34 mm — each pad sits *medial to and directly above its own eye*, where the lateral lead field passes through a **zero crossing** (V ∝ x/rⁿ → 0 as x → 0). You weren't measuring a weak signal; you were measuring near a null. That also explains the 95.5% AF8-dominance you saw: with both terms near zero and uncorrelated electrode noise dominating, the "difference" is just whichever channel drifted.

## 3. Position scoring (bilateral pairs, µV/° horizontal, canthi ≡ 16, range over n=2.0–2.5)

| Pair | µV/° | rel. | ° for 40 µV | Crown hold? | Hair-free? | Wearable on an art piece? |
|---|---|---|---|---|---|---|
| 1 cm lateral to outer canthi | 16.0 | 1.00 | 2.5 | no (needs cheek/face arm) | yes | reads as medical |
| **Lateral orbital rim, eye level** | **13.0–14.0** | **0.81–0.87** | **2.9–3.1** | **yes, short down-arm** | **yes** | **yes — glasses-hinge position** |
| F9/F10 (temple hollow, eye level) | 5.1–7.5 | 0.32–0.47 | 5.3–7.8 | yes | usually | yes |
| Classic temple (behind brow tail) | 5.1–7.5 | 0.32–0.47 | 5.3–7.8 | yes, easily | yes | yes |
| True 10-10 AF7/AF8 | 4.3–6.3 | 0.27–0.39 | 6.4–9.3 | yes (current) | yes | yes |
| Zygomatic arch | 3.2–5.4 | 0.20–0.34 | 7.4–13 | yes | yes | borderline (on cheek) |
| FT9/FT10 | 2.5–4.6 | 0.16–0.29 | 8.7–16 | yes | yes | yes |
| Preauricular (ahead of tragus) | 2.1–4.0 | 0.13–0.25 | 10–19 | yes | yes | yes |
| In-ear | 1.4–2.8 | 0.09–0.18 | 14–29 | no | yes | needs earpiece |
| Earlobe A1/A2 | 1.2–2.7 | 0.08–0.17 | 15–33 | yes (clip) | yes | yes |
| **Fp1/Fp2 (Muse reality)** | **1.3–2.5** | **0.08–0.15** | **16–31** | yes | yes | yes |
| Mastoid TP9/TP10 | 0.9–2.2 | 0.06–0.14 | 18–43 | yes (fitted) | mostly | yes |
| Nasion / glabella (midline) | ~0 | 0 | ∞ | yes | yes | — (zero by symmetry) |

Two structural results:

**(a) Height beats laterality, by a lot.** Holding lateral position at x=±55 mm and descending from AF7/AF8 height to eye level: 4.3 → 16.9 µV/°, a **2.7–4.0× gain for a 36 mm move straight down.** The gradient is steep and monotonic (brow line 1.3×, brow tail 1.6–1.9×, mid orbital rim 2.1–2.8×, eye level 2.7–4.0×), and it flattens right at eye level — so you do not need to go onto the cheek.

**(b) The netlist's temple-to-temple ALT idea is a step backwards from the right answer.** Temple-to-temple is better than Fp1/Fp2 (2–4×) but **3–4× worse than simply lowering the existing pads**. Going lateral moves you away from the dipole without buying any projection — at eye level, ±56 → ±76 mm costs 2.5–4×. Empirically confirmed: earEOG's worst montages were "the farthest away from eye level," and its best, L8-R8, was the pair closest to the eyes ([earEOG](https://arxiv.org/html/2506.07193v1)).

**(c) Vertical comes nearly free and orthogonal.** Fpz (already fitted) vs an infraorbital electrode: **11.5–11.8 µV/° vertical with 0.2–1.0 µV/° horizontal crosstalk**. And a symmetric lateral-orbital-rim pair has *exactly zero* vertical crosstalk by symmetry. The two axes separate geometrically rather than by arithmetic — no more (AF7+AF8)/2 common-mode problem.

## 4. Dry electrode reality — and the thing I think is actually killing you

| Quantity | Value | Source |
|---|---|---|
| Dry areal impedance | **58.50 ± 64.16 kΩ·cm²** | [Towards gel-free electrodes](https://www.sciencedirect.com/science/article/abs/pii/S0925400516316318) * |
| Dry inter-subject spread | 57.5–540 kΩ | same * |
| Dry instability | **31.2 ± 31.3 kΩ / 10 min** | same * |
| Dry vs gel, HD-EEG | **516 ± 429 kΩ** vs **14 ± 8 kΩ** | [PMC10747542](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10747542/) * |
| Semi-dry forehead @10 Hz | 18.18 ± 7.51 kΩ (Oz 23.89 ± 7.44) | [PMC6722968](https://pmc.ncbi.nlm.nih.gov/articles/PMC6722968/) * |
| Site ordering | forearm > scalp > **forehead** (lowest) | [gel-free study](https://www.sciencedirect.com/science/article/abs/pii/S0925400516316318) * |
| Optimal contact force | **2–3 N** (tested to 4 N) | [Contact Pressure of Multipin Dry Electrodes](https://www.researchgate.net/publication/323590138_Contact_Pressure_and_Flexibility_of_Multipin_Dry_EEG_Electrodes) * |
| Settling time | 3–5 min (SNR plateau) | [PMC10181682](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10181682/) * |
| Needles <200 µm | pierce stratum corneum without reaching pain point | same * |

(* = from search snippets with named sources; I could not open the full text behind these paywalls.)

**Your ~0.05 cm² problem.** Your islands are "7 pogo pins in parallel" (netlist §6, `/Users/kai/Documents/SideProjects/Gizmo/hardware/netlist.txt` line 388). At a ~1 mm tip, 7 pins = 0.055 cm². At 58.5 kΩ·cm² that is **~1.06 MΩ**. A plain 12 mm flat disc is 1.13 cm² → **~52 kΩ**, a **20× improvement** for no electronics change. Pogo pins are the right answer *through hair* (TP9/TP10, Fz, O1/O2); on the **forehead and orbital rim they are the wrong geometry** — there is no hair to penetrate, and you are paying a 20× impedance penalty for nothing.

**Your drift direction is diagnostic.** The literature is unanimous that dry contact impedance *decreases* over time as sweat accumulates, and that this change is itself the drift source: *"a higher initial contact resistance, which decreases considerably over time thus resulting in increased signal drift"* ([Bulling §2.4.1](https://www.collaborative-ai.org/publications/bulling09_jaise.pdf)). Your pads **degrading in ~20 min as they dry out** is therefore not dry-electrode behaviour — it is **semi-dry behaviour with no reservoir**. Properly reservoired semi-dry electrodes run **6–8 h** with only ~20–40 kΩ impedance rise ([RSC d4tc02801e](https://pubs.rsc.org/en/content/articlelanding/2024/tc/d4tc02801e), [PMC6722968](https://pmc.ncbi.nlm.nih.gov/articles/PMC6722968/)). If you are pre-wetting pads, you have accidentally built the one electrode class with a hard 20-minute lifetime.

**Published dry-EOG performance, for calibration of ambition:** GAPses (dry Ag/AgCl-on-rubber) 96.78% ± 2.44% subject-specific saccade classification; ElectraSight 92% on 6 classes / 81% on 10, 90% of detections <60 ms ([arXiv 2412.14848](https://arxiv.org/abs/2412.14848)); Bulling dry goggles 87% on 8 eye gestures. Note what these systems do **not** claim: continuous absolute gaze angle. They classify **discrete gestures**. That is the realistic target for your crown.

**Notably, GAPses — the only fully-dry 8-channel EOG system I found — does not use temples for EOG at all.** Its EOG electrodes are on the **nose pads and the nasion/glass bridge** (V_H = V_R − V_L across the nose, V_V = V_C − (V_R+V_L)/2), with the temples reserved for EEG ([arXiv 2406.07903](https://arxiv.org/pdf/2406.07903), §III-A/III-F, V-A). Independent convergent evidence that the useful EOG positions are *close to the eyes*, not out at the ears.

## 5. Electronics findings that change the placement calculus

- **Your noise floor is 100% electrode, 0% ADC.** ADS1299 at 250 SPS: gain 1 = 1.08 µV_RMS / 7.59 µV_PP; gain 4 = 0.31 / 2.16; gain 24 = ~0.14 / 1.0 ([datasheet Tables 1–2](https://www.ti.com/lit/ds/symlink/ads1299.pdf)). Your measured 3.6–6.4 µV is **10–45× the chip**. No amount of gain or filtering recovers this — only contact and placement.
- **Gain is capped by dry DC offset, and that is fine.** FSR = ±VREF/gain, so gain 24 = ±187.5 mV. Bulling specifies a **600 mV dynamic range** for dry EOG. Gain 24 will rail. Run **gain ≤ 4** (±1.125 V) — costs nothing, since the electrode dominates.
- **Turn lead-off detection off while recording.** Input impedance is 1 GΩ with the lead-off sources disabled, **500 MΩ** with them on. At ~1 MΩ electrodes with 2:1 mismatch, the potential-divider effect drops effective CMRR from the chip's −110 dB to **~60 dB** — a plausible direct explanation for several µV of mains-derived differential noise.
- **Populate U19–U25.** The active unity-gain buffers are in the netlist but DNP (lines 388–428). Active buffering is *the* canonical fix for high dry-electrode impedance — "Successful designs use either an active electrode circuit to buffer the signal before driving any cabling or alternatively penetrate the skin" ([Chi & Jung, IEEE RBME 2010](https://isn.ucsd.edu/pub/papers//rbme10.pdf)). It also equalises source impedance to ~0 Ω, which restores the chip's full CMRR. This is your highest-leverage electrical change and the footprints already exist.
- **A true bipolar IN8P/IN8N pair buys √2.** SRB1's own noise *does* cancel in AF8−AF7 (your netlist reasoning is right), but the two channels' independent noise adds in quadrature. One differential channel carries one channel's noise → **1.41× better SNR**, plus no ~2 µV_RMS bias-amp contribution in the signal path.
- Ibias 300 pA × 1 MΩ = **300 µV** DC offset per electrode — harmless at gain ≤4, but another reason not to run high-Z passive.

## 6. Mechanical design

The published answer, from the only dry-electrode EOG device designed around exactly this problem: *electrodes mounted on **bent spring steel** to ensure permanent skin contact and constant contact force, bent so the electrode lies flat on the skin*, with adjustability for head size ([Bulling §3.2](https://www.collaborative-ai.org/publications/bulling09_jaise.pdf)).

Concretely for a crown:
- Two short **cantilever arms** descend from the crown band just forward of each temple, hugging the head curve, terminating on the **bony lateral orbital rim at eye level** (~x ±56–58 mm, eye height). Bone, not soft tissue — it takes preload without discomfort and doesn't move when the wearer talks or smiles.
- Spring element: bent spring steel or a beryllium-copper leaf, tuned for **2–3 N** normal force. Design to force, not displacement, so head-size variation doesn't change pressure.
- Pad: **flat 10–12 mm disc**, conductive-rubber or Ag/AgCl-coated, on a small compliant mount so it self-aligns flat (GAPses uses exactly this — flat EOG electrodes, brush electrodes only for hair).
- Flex routing: the electrode flex leaves the crown band at the temple, runs down the arm's **neutral-bending axis**, with the guard traces you already specify. Terminate the island at the pad and **buffer it there** (U19/U20 populated) so the long run down the arm carries a low-impedance output, not a 1 MΩ node. This is the single most important routing decision — cable microphonics on a high-Z line down a springy arm is a motion-artifact generator.
- Aesthetically this is the **glasses-hinge position**. Two slim temple-arms descending from a crown read as part of a headpiece; they are not on the cheek and do not cross the face. This is the most socially defensible position that is also electrically good — which is why glasses put hardware exactly there.

### Recommendation
## Top three montages, ranked

### #1 — Bipolar lateral orbital rim pair (recommended)
`IN8P` = right lateral orbital rim, `IN8N` = left lateral orbital rim. True differential, reference-free, **13–14 µV/°**, **2.9–3.1° of gaze** clears your 36–45 µV threshold, zero vertical crosstalk by symmetry.
- **vs. today:** 5.5–10× more signal than the Fp1/Fp2-like pair you measured, plus 1.41× from true-bipolar noise.
- **Cost:** two spring arms, two flat pads. **Zero netlist change** — this is the existing ALT channel with the islands moved from the temples down to eye level.
- **Trade-off:** arms must be mechanically good; a floppy arm trades the gain straight back for motion artifact.

### #2 — Bipolar temple pair at eye level (fallback)
Same channel, islands at the temple hollow / F9-F10 level instead of the orbital rim. **5.1–7.5 µV/°**, **5.3–7.8°** of gaze. Shorter, stubbier arms; nothing reaches toward the face. Still **2.5–4×** better than today. Take this if #1's arms prove unwearable.

### #3 — Lowered AF7/AF8 at brow-tail height, kept as SRB1-referenced
Don't move to a bipolar channel at all; just **drop the existing two islands to the brow tail / upper orbital rim**. **1.6–1.9×** today's signal for *no schematic change and no new mechanics* — just reposition two pads on the flex. Worst of the three, but the only one with literally zero risk, and it keeps AF7/AF8 usable as EEG.

## Do these first, before any placement change

1. **Replace the 7-pogo-pin islands with flat 10–12 mm discs** on every hair-free site (AF7/AF8 and any new eye channel). ~1 MΩ → ~52 kΩ, a 20× impedance improvement for a footprint edit. Keep pogo pins only for TP9/TP10/Fz/O1/O2 where hair must be penetrated.
2. **Populate U19/U20 (and U19–U25 generally).** Footprints already exist; this is the canonical dry-electrode fix and it restores CMRR by equalising source impedance.
3. **Run gain ≤ 4 and disable lead-off detection during recording.** Gain 24 will rail on dry DC offset; lead-off halves input impedance and costs ~6 dB of divider-limited CMRR.
4. **Stop pre-wetting the pads.** That is what creates your 20-minute cliff. Either go genuinely dry (and accept a 3–5 min settling wait) or build a real reservoir and get 6–8 h.

## Design the interaction for what EOG actually delivers

Every published dry system classifies **discrete gestures** (87–97%), not continuous absolute gaze. Build the gesture as the input — a deliberate hard glance left/right, which at #1's sensitivity is a ~200 µV step at 15°, far above any plausible noise floor. Then drive the animated eye by **integrating detected saccades** with decay-to-centre, rather than trying to track a DC gaze level that dry-electrode drift will eat. Saccade *steps* are drift-free because they are fast (Bulling §2); the sustained DC level is exactly where dry electrodes are worst. This reframing matters more than any electrode position.

## If you want the vertical axis too

Add one infraorbital electrode and pair it against the Fpz island you already have: **11.5–11.8 µV/° vertical, 0.2–1.0 µV/° horizontal crosstalk**. Combined with #1's zero vertical crosstalk, you get two geometrically orthogonal axes and can delete the (AF7+AF8)/2 common-mode arithmetic entirely. But infraorbital is the one position here that genuinely sits on the face below the brow, and on an art piece that is a real cost — consider whether blinks (already working) plus horizontal glance is enough for the piece.

### Uncertainties
**The one paper that would settle this directly, I could not read.** [Barbara, Camilleri & Camilleri, *Biomed. Signal Process. Control* 112:108585 (2026)](https://www.sciencedirect.com/science/article/pii/S1746809425010961) did exactly LENS 2's job empirically: 16 electrodes at 30° equiangular intervals around both eyes, exhaustive evaluation of **every** single- and two-bipolar-channel configuration, and they **published the dataset**. ScienceDirect returned 403. This would replace my entire model with measured data. Cheapest way to settle it: get the PDF through your university library, or pull the public dataset and compute the µV/° for your candidate pairs directly. **Do this before cutting the flex.** It is a few hours of work against a board respin.

**My falloff model's status.** Sections 2–3 are my inference, not literature. Specifically uncertain:
- *Falloff exponent.* n≈2.0–2.5 fitted to two anchors. The spread of n drives the ranking spread; at n=2.0 true AF7/AF8 is 0.39 of canthi, at n=2.5 it's 0.27. Rankings are stable, absolute numbers are ±40%.
- *Eye dipole position* (x=±34, y=70, z=−47 mm). z especially — I inferred it from the nasion at z=−40 plus anatomy, not from measurement. The vertical gradient is steep, so a 10 mm error in eye height meaningfully shifts the optimal pad height. **Measure it on the actual wearer** rather than trusting my number.
- *Near-field blowup.* Anything inside ~15 mm of the eye centre (the "outer canthus itself" row, 27–38 µV/°) is a dipole singularity artifact and should be ignored. Treat the canonical ±56 mm position as the top of the trustworthy range.
- *Periauricular anchor position.* The earEOG paper's "5.22 cm from each eye" is ambiguous (eye centre or outer canthus?). If it's the canthus, my L8/R8 reconstruction is too far lateral and the fitted n is slightly off.
- *Single-sided homogeneous model.* No skull, no orbital fat, no air sinuses. The orbit is a conductivity anomaly that real head models handle and mine does not.

**Not established, and I would not claim it:**
- That 13–14 µV/° at the orbital rim survives contact with reality. The model gives the *available signal*; whether you capture it depends entirely on the mechanics and the 1 MΩ/52 kΩ question. **A 2.7× placement gain is worthless next to a 20× impedance problem** — which is why I put the pad geometry fix ahead of the placement change.
- The 58.50 kΩ·cm² figure applied to pogo pins. That number was measured with flat electrodes; pin-tip current crowding means the true pin impedance may not scale cleanly with geometric area. The direction is certainly right (tiny area → high Z); the 20× is an estimate, call it 5–20×.
- Several dry-electrode numbers in §4 (marked \*) came from search snippets with named sources, not full-text I opened. Treat them as indicative.
- Social wearability scoring in §3 is my judgement about an art piece, not a finding.

**Cheap experiments that settle the important questions on hardware you already own, before committing the flex:**
1. **Gel electrodes, Muse off, candidate positions on.** Stick wet Ag/AgCl at the lateral orbital rim, the temple, and 1 cm lateral to the canthi; record a gaze-angle sweep on the ADS1299 breakout. This measures your *actual* µV/° at each position on your *actual* wearer and collapses every geometric uncertainty above into one afternoon.
2. **Then repeat with the dry pad candidates** at the single best position. The gap between the two runs is precisely your contact penalty, and tells you whether buffers alone are enough.
3. **Disc vs pogo-pin island, same position, same session.** One number, settles the §4 estimate.

### Sources
- https://arxiv.org/html/2506.07193v1
- https://www.nature.com/articles/s41598-025-16839-z
- https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0190420
- https://pmc.ncbi.nlm.nih.gov/articles/PMC5539556/
- https://www.collaborative-ai.org/publications/bulling09_jaise.pdf
- https://arxiv.org/pdf/2406.07903
- https://arxiv.org/html/2406.07903v3
- https://arxiv.org/abs/2412.14848
- https://www.ti.com/lit/ds/symlink/ads1299.pdf
- https://raw.githubusercontent.com/fieldtrip/fieldtrip/master/template/electrode/standard_1005.elc
- https://www.sciencedirect.com/science/article/pii/S1746809425010961
- https://www.semanticscholar.org/paper/A-systematic-quantitative-analysis-on-bipolar-for-Barbara-Camilleri/2533f7b74ce359481b15d25954e95c2e0409901f
- https://pmc.ncbi.nlm.nih.gov/articles/PMC10712680/
- https://www.sciencedirect.com/science/article/abs/pii/S0925400516316318
- https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10747542/
- https://pmc.ncbi.nlm.nih.gov/articles/PMC6722968/
- https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10181682/
- https://www.researchgate.net/publication/323590138_Contact_Pressure_and_Flexibility_of_Multipin_Dry_EEG_Electrodes
- https://isn.ucsd.edu/pub/papers//rbme10.pdf
- https://pmc.ncbi.nlm.nih.gov/articles/PMC5156995/
- https://www.oaepublish.com/articles/chatmed.2023.05
- https://www.musemonitor.com/Technical_Manual.php
- https://pubs.rsc.org/en/content/articlelanding/2024/tc/d4tc02801e
- https://pmc.ncbi.nlm.nih.gov/articles/PMC5309273/
- https://www.sciencedirect.com/topics/neuroscience/electrooculography
- https://pmc.ncbi.nlm.nih.gov/articles/PMC9688058/
- https://pubs.acs.org/doi/10.1021/acsaelm.2c01436
- https://pmc.ncbi.nlm.nih.gov/articles/PMC8471050/
- https://www.mdpi.com/1424-8220/22/21/8510
- https://robertoostenveld.nl/electrode/

---

## LENS 1 — The literature on EOG placement and sensitivity

### Findings
## Headline

The geometry hypothesis is right, but not for the reason assumed. AF7/AF8 are not bad positions — a volume-conduction FEM study of a segmented human head finds **AF7 is the single most sensitive site in a 64-channel 10-20 montage for horizontal saccades**, and Fp1 the most sensitive for vertical (arXiv 2207.08497, p.9). The problem is that the horizontal lead field has a **null in the midsagittal plane and runs through the eyes**, so sensitivity depends almost entirely on *lateral* offset from the eyeball. The Muse's pads, which sit medially of true AF7/AF8 on most heads, land in that null. Everything below quantifies that.

---

## 1. Canonical montages and sensitivity

**Horizontal, binocular (the clinical standard, IFCN Chapter 5, Heide et al. 1999):** two Ag/AgCl cup electrodes "attached laterally of the outer canthi of both eyes" — a true bipolar pair across the head, giving a "cyclopean eye". Ground at the centre of the forehead or on the auricle. No separate reference needed; it *is* the differential pair.

**Horizontal, monocular:** outer + inner canthus of each eye, the medial electrode on the lateral aspect of the nose at eye level. IFCN warns this tilts the recording axis and makes abducting saccades look slower.

**Vertical:** above and below one eye. IFCN: used "mainly for identifying lid artifacts during blinks", not for quantitative vertical gaze.

**Sensitivity — the 15-20 µV/deg figure verified.** IFCN states the potential is "proportional to the sine of the angle… showing an approximately linear relationship for angles up to 30° and amounting to about 15 to 20 µV per degree of eye rotation", attributed to the Baloh & Honrubia (1990) review. So it is a *review* figure, not a single primary measurement. Independent values converge on it:

| source | µV/deg | conditions |
|---|---|---|
| IFCN 1999 (via Baloh & Honrubia 1990) | 15–20 | canthi bipolar, binocular |
| Iwasaki et al. (PMC4947054) | **16.7** (derived: HEOG ±200 µV at ±12°) | canthi bipolar |
| Manabe et al. PLOS ONE 2018 | 8–33 | "peri-orbital positions", literature range |
| Cafasso & Karlsson 2017 (Chalmers) | 5–20 | periorbital, cites refs |
| Nature Rev. Electr. Eng. 2025 | 5–20 | "subtle gaze shifts ~1° → 5–20 µV" |

Corneo-retinal potential itself: **0.4–1.0 mV** at the skin (IFCN) — note this is *not* the 5–6 mV transepithelial standing potential often quoted. Light-dependent, which is why the gain drifts.

## 2. How sensitivity falls off — the crux

**Literature anchors (all bipolar, both eyes, horizontal gaze):**

| position | µV/deg | source |
|---|---|---|
| outer canthi | 17.5 (15–20) | IFCN |
| forehead, above-left-eye to above-right-eye | **~1/3 of conventional** → ~5.8 | Heo et al. 2017, PMC5539556 |
| F7 single-ended vs EEG ref | 2.5 (±30 µV at ±12°, vs HEOG ±200 µV = **15% propagation**) | Iwasaki, PMC4947054 |
| pre-auricular, cross-head (earEOG L8–R8) | **2.67** (−39.2 µV at 15° left, +40.2 µV at 15° right) | earEOG 2025 |
| in-ear canal, cross-head | **2.2** (range 2.0–2.8); "7–15× lower" than peri-orbital | Manabe et al. PLOS ONE 2018 |
| in-ear (Favre-Félix) | ~50 µV at 30° ≈ 1.7 | cited in earEOG 2025 |

**I fitted these five anchors to a two-dipole forward model** on real 10-05 coordinates (`std1005.elc`), with the eye-dipole directions taken from the FEM paper's Table 2 (which in turn come from Lins/Picton/Scherg dipole fits that explain ~98% of EOG variance). The fit is `cos θ / r^n`; least squares gives **n = 1.10**, i.e. the real falloff is roughly **1/r, not 1/r³**. Head boundedness and the extended source flatten it. Five anchors spanning 17.5 → 2.2 µV/deg fit one law to within 18% worst-case:

```
  pair                    model    published
  outer canthi            17.5     15-20   (anchor)
  AFp7-AFp8 (forehead)     5.8     ~5.8    (Heo, 17.5/3)
  F7-F8                    5.1     ~5.0    (Iwasaki x2)
  pre-auricular            3.1      2.67   (earEOG)
  in-ear                   2.1      2.2    (Manabe)
```

**The resulting falloff map** (`/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/lens1_final.py`). Last column = gaze angle giving a 6σ call against your measured 4 µV rms floor (24 µV):

| bipolar pair | µV/deg | % of canthi | µV @15° | min° |
|---|---|---|---|---|
| outer canthi | 17.5 | 100% | 262 | 1.4 |
| **lateral orbital rim** (x=±52, z=−24) | **12.0** | 69% | 180 | **2.0** |
| **lateral brow tip** (x=±47, z=−18) | **10.4** | 60% | 156 | **2.3** |
| true AF7/AF8 (x=±55) | 7.4 | 42% | 111 | 3.3 |
| AFp7/AFp8 (Muse nominal) | 5.8 | 33% | 87 | 4.1 |
| **temple fossa, eye level** (x=±71, z=−28) | **6.0** | 34% | 89 | **4.0** |
| F7/F8 | 5.1 | 29% | 77 | 4.7 |
| FT9/FT10 | 3.4 | 19% | 50 | 7.1 |
| pre-auricular | 3.1 | 18% | 47 | 7.7 |
| in-ear | 2.1 | 12% | 32 | 11.3 |
| **Fp1/Fp2 (over the eyes)** | **1.65** | **9%** | 25 | **14.5** |
| TP9/TP10 | 1.6 | 9% | 23 | 15.3 |
| mastoids | 1.4 | 8% | 20 | 17.6 |

**This reproduces your measurement exactly.** Sweeping lateral position at forehead height:

```
  true AF7/AF8   x=+-55    6.98 uV/deg ->   5.2 deg for a 36 uV call
  AFp7/AFp8      x=+-44    6.04 uV/deg ->   6.0 deg
  between        x=+-37    4.01 uV/deg ->   9.0 deg
  Fp1/Fp2        x=+-30    1.66 uV/deg ->  21.7 deg
  x=+-24 (band rides medial) 0.20 uV/deg -> 177 deg  (impossible)
```

Your forward model put the requirement at 19–50°. Mine puts x=±30 at 21.7° and x=±24 at physically impossible. **Your Muse pads are sitting at or inside x=±30 — in the lead-field null that runs over the eyes.** That also explains the 95.5%-explained-by-AF8-alone result: at the null the two sides are not symmetric opposites, so one electrode dominates whatever is left.

The falloff is **not** smooth with distance. It is a cliff in lateral offset: ±30 → ±45 mm buys **6.3×**, over 15 mm of travel. Height matters too but less: at x=±55, dropping from z=−10 (above brow) to z=−30 (canthus level) roughly doubles the signal.

**Cross-head beats same-side, strongly.** earEOG tested 14 electrodes and found the best horizontal pair was **L8–R8, one electrode on each ear** (r=0.81 vs gold standard), beating the best within-one-ear pair (L1–L4, r=0.52). The FEM study agrees: for horizontal saccades the left-helix-to-right-helix channel was **15 dB more sensitive** than left-helix-to-left-ear-canal, and ranked 6th most sensitive of 37 channels tested, despite being an ear montage. This directly validates the netlist's temple-to-temple idea.

## 3. The signal itself

- **Full sweep amplitude:** 30° saccade → 250–1000 µV at canthi. At 15° earEOG periauricular measured 40 µV.
- **Linearity:** approximately linear to **±30°** (IFCN); ±25° (Chalmers). Beyond that the sine law bites. With nonlinear regression, −50° to +50° is workable (MAE 2.80°, RMSE 3.74°, PMC10712680). Note earEOG's periauricular data was *supra*-linear (7.5°→14.2 µV but 15°→39.2 µV, ratio 2.77 for a 2× angle) — small saccades under-measured, probably detection threshold.
- **Frequency content:** essential band **0–30 Hz**; **~90% of EOG energy in 0–12 Hz**. earEOG used 0.1–15 Hz, 5th-order Butterworth. IFCN: 30 Hz low-pass "sufficient for clinical routine", 300 Hz "does not interfere with fast eye movements". Saccade duration follows the main sequence: **2.22–3.37 ms/° + 20.3–30.4 ms**, so a 20° saccade lasts 65–97 ms. A held gaze is **DC** — zero Hz. That is the whole difficulty.
- **Clinical resolution limit: 1–2°** (IFCN), set by EEG/EMG/ECG pickup, not by the amplifier.
- **DC drift with dry electrodes:** DC offset is **hundreds of mV** (PLOS ONE pone.0190420). Measured drift rate **0.946 µV/s** over 10 min with micro-textured dry electrodes (PMC13173332). Causes: electrode polarisation, contact-pressure change, perspiration, temperature, and the light-dependence of the corneo-retinal potential itself.
- **How published systems handle held gaze.** Three distinct strategies, and nobody holds true DC:
  1. **AC-couple with a long time constant.** IFCN: "a time constant of 5 s is a good compromise" (≈0.032 Hz). The in-ear paper found the optimum high-pass to be **0.01–0.03 Hz**, and quantified the cost: 0.01 Hz decays a step by **9% in 1 s**; 0.06 Hz decays it by **47% in 1 s**.
  2. **Saccade integration (SACCINT).** Don't measure position; detect saccade edges, integrate signed amplitudes. In-ear achieved **RMS 12° ± 2°**, gain 0.95, with a minimum detectable saccade of 8° and a 22% false-alarm rate. Drift becomes irrelevant because, as Chalmers puts it, "baseline drift affects the signal of all eye movements, except for the saccades, since their duration is so short that the drift cannot be noticed."
  3. **Active de-drifting.** Feature-guided baseline reconstruction got real-world error to **1.033°**, a 26.5% improvement over high-pass filtering (arXiv 2509.07416).

## 4. Crosstalk

- **IFCN is blunt:** eye blinks "in the horizontal EOG… can mimic saccades or even nystagmus". Some subjects show constant lid flutter resembling nystagmus in *both* channels. Constant eyelid closure produces "a large tonic upward deflection of the vertical EOG" caused by the lid, not the eye — search-coil work shows lid closure involves only small real vertical eye deviation.
- **Vertical EOG is contaminated by muscle and lid artifacts "making an exact quantitative analysis almost impossible."** Monocular horizontal is also contaminated "though to a lesser extent".
- **Standard remedy:** record a dedicated vertical channel purely to *identify* blinks and gate the horizontal channel. That is what IFCN says the vertical channel is for.
- **Quantitative separation** (Kirchner et al., J Neurophysiol 2022): during a within-blink saccade the horizontal channel carries the saccade, the blink-related eye movement, *and* lid components; they built a PCA + regression model on blinks with negligible gaze shift and subtracted the predicted blink component.
- **My model's symmetry result:** a *geometrically symmetric* bipolar pair rejects vertical and blink almost completely, because the vertical lead field is even in x while horizontal is odd. Offsetting one electrode vertically:

| asymmetry | vertical leak into horizontal |
|---|---|
| 2 mm | 2.1% (lateral brow), 0.2% (temple) |
| 5 mm | 4.0% / 2.8% |
| 10 mm | 7.7% / 6.8% |
| 15 mm | 11.1% / 10.1% |

This is a strong argument for a mechanically symmetric true-bipolar pair — and an argument that the Muse's software difference (AF8−AF7 of two separately-digitised Fpz-referenced channels) is the wrong topology, since it is limited by PGA gain match rather than by geometry.

## 5. Headband / forehead-only EOG — what has been tried

**The single most important published result for you: Heo et al. 2017 (PMC5539556), "A Novel Wearable Forehead EOG Measurement System".** Four electrodes, all on the forehead: one positive above an eye shared by both channels, one negative above it (vertical), one negative above the *other* eye (horizontal), ground at forehead centre. Ag/AgCl, 0.05–35 Hz, 256 Hz, 16-bit.

- Forehead vs conventional amplitude: **~9× smaller vertical, ~3× smaller horizontal.**
- It **worked** — 6 classes (up/down/left/right/blink/double-blink), 91.25% and 95.12% accuracy on two keyboard paradigms.
- But only **discrete gestures, not continuous gaze angle**, and they could not resolve diagonals that conventional montages get.

So: forehead above-the-eye horizontal EOG is *documented to work* at ~1/3 canthi sensitivity. **That is the key finding, and it means your Muse failure is not explained by "above the eyes" alone.** It is explained by being too medial, plus the software-difference topology.

**Other wearables, for calibration:**
- **earEOG (periauricular, 14 electrodes, 2025):** horizontal works — gaze-angle MAE **4.34° ± 3.99°** over 2.5–15° (gold standard 2.68° ± 2.23°), saccade-deflection correlation r=0.99. **Vertical is dead**: 15° upward saccade produced **0.02 µV**, 15° down −2.93 µV, no monotonic trend, r_up=0.6, r_down=0.19. Their conclusion: "vertical earEOG appears to be impractical."
- **VergeIO (glasses, 2025):** positive electrodes on the **temples**, reference on the **nose bridge**, ground on mastoid, **dry SoftPulse** electrodes, gain 1000×, 10 Hz low-pass. SNR **8.9 dB** vs **1.6 dB** for JINS MEME's nose-pad placement — a 7.3 dB win attributed explicitly to spatial separation. Adding vertical electrodes above/below the eyes bought only 3.1–3.8% accuracy and **two participants withdrew from discomfort**.
- **PANTOJO head-band:** nasal septum to temple differential, other temple as reference. Accuracy **2.5°**, linear within 30°.
- **JINS MEME:** three electrodes on nose bridge + both nose pads. Too closely spaced; "primarily captures binocular common-mode changes."
- **Non-canonical pairs are fine:** an exhaustive 16-electrode periorbital study (Biomed. Signal Process. Control 112, 2025) found many two-bipolar-channel configurations "statistically equivalent or better than conventional channels". You are not obliged to the canthi.

## 6. Dry-electrode and front-end numbers

- **Gold-plated dry pin electrodes: 66.7 kΩ at 50 Hz**, phase −23° (arXiv 2201.03612). Adding a little gel → 41 kΩ. Clinical gold cup without abrasion: 31 kΩ. Good engineered dry designs: **65–120 kΩ**; generic dry electrodes **100–2000 kΩ**; wet prepped Ag/AgCl **<5 kΩ**.
- **ADS1299** (datasheet read locally): input-referred noise **1 µV_PP (0.01–70 Hz, G=24)**, ≈0.17 µV_RMS; CMRR **−110 dB**; DC input impedance **1000 MΩ**. The chip is ~25× quieter than your measured 3.6–6.4 µV floor — **your noise is electrode interface and physiology, not the ADC.** A better ADC buys nothing; band-limiting to 0.1–15 Hz and better contact buys a lot.
- **Gain window matters.** Full-scale differential = ±VREF/G. At **G=24 that is only ±187 mV** — a dry electrode's hundreds-of-mV DC offset will rail it. G=4 gives ±1.125 V, G=8 gives ±562 mV, both with noise still far below the biological floor. 
- **Electrode mismatch dominates CMRR**, not the chip: 50 kΩ of mismatch into 1 GΩ is ≈ −86 dB, far worse than the −110 dB internal figure. Match pin count and contact area left-to-right.
- IFCN notes, usefully for you: "placing the horizontal EOG electrodes more posteriorly toward the temples can help to reduce artifacts from muscle activity (Young and Sheena 1975)" — i.e. the standard itself sanctions the temple move, because the canthi sit over orbicularis oculi.

### Recommendation
**1. Put the gaze pair on the lateral orbital rim or the lateral brow tip, not on the forehead.** Target x = ±47 to ±52 mm from the midsagittal plane, z = −18 to −24 mm (brow line down to the outer corner of the eye socket) — the bony ridge where a glasses hinge sits. Expect **10–12 µV/deg**, giving a confident 6σ call at **2.0–2.3° of gaze** against your existing 4 µV floor. That is 6–7× what the Muse pads could do and turns the whole problem from marginal into easy. A crown reaches it with a short side-piece descending in front of the ear and forward along the orbital rim; aesthetically it reads as a temple ornament, not a face cage. The bone also has less muscle over it than either the canthi (orbicularis oculi) or the temporal fossa (temporalis).

**2. Keep the netlist's temple-to-temple pair as the fallback, and wire it as a true bipolar channel.** IN8P = left temple island, IN8N = right temple island, at eye level (z ≈ −28), not up at the hairline — the eye-level position is ~15% better and still hair-free. Expect **6 µV/deg**, a 4.0° threshold. This is the comfortable, invisible, zero-justification-needed option and it is still 3.6× better than the Muse. If you can fit both, use channel 7 for the orbital-rim pair and channel 8 for the temple pair; they are independent measurements of the same quantity and the ratio between them is a built-in fit check.

**3. Use per-channel differential INxP/INxN for the gaze pair. Do not route it through SRB1 and subtract in software.** This is the specific change that fixes the Muse failure mode. True differential gives you the chip's −110 dB CMRR and one channel per pair; software subtraction of two SRB1-referenced channels is limited by PGA gain match and spends two channels to get a worse answer. Your "95.5% of HORIZ explained by AF8 alone" is the signature of exactly that topology failing. Keep SRB1-referenced mode for the EEG channels (TP9, TP10, Fz, O1, O2) where you actually want a common reference.

**4. Set PGA gain to 4 or 8, not 24.** Dry electrodes carry hundreds of mV of DC offset; G=24 gives only ±187 mV of input range and will rail. G=8 (±562 mV) or G=4 (±1.125 V) keeps you in range with input-referred noise still ~20× below your biological floor.

**5. Make the pair mechanically symmetric to within 5 mm.** Match left/right height, pogo-pin count, contact area, and spring force. Symmetry is what rejects blinks and vertical gaze from the horizontal channel — 5 mm of height mismatch leaks only 2.8–4%, 15 mm leaks 10–11%. Matched contact impedance also matters more than the chip's CMRR spec.

**6. Do not try to measure vertical gaze.** The literature is unanimous and quantitative: IFCN calls vertical EOG "unreliable" and quantitative analysis "almost impossible"; earEOG measured **0.02 µV for a 15° upward saccade**; VergeIO found vertical electrodes bought 3% accuracy and made two participants quit. Keep your working blink/lid channel, drive the animated eye's vertical axis procedurally or from lid state, and spend the hardware on horizontal. This is the right call for an art piece as well as an engineering one.

**7. Run two signal paths off the same channel.**
- *Glance gesture* (your input mechanism): high-pass at 0.5 Hz, low-pass 15 Hz, detect the saccade edge. Drift is irrelevant at this time scale because a saccade lasts 65–97 ms. This is the robust path and it is what you should build the interaction on.
- *Continuous eye animation*: saccade integration (SACCINT). Detect signed saccade edges, integrate, and decay the integrator toward centre with a 2–5 s time constant. In-ear EOG got RMS 12° this way at 2.2 µV/deg; at 10–12 µV/deg you have 5× the signal, so expect substantially better. The decay-to-centre is not a compromise here — it is how a convincing animated eye should behave anyway.
- High-pass at 0.02–0.05 Hz if you ever want near-DC held gaze (IFCN's 5 s time constant; the in-ear optimum was 0.01–0.03 Hz). Accept 9%/s step decay at 0.01 Hz, 47%/s at 0.06 Hz.

**8. Gate the horizontal detector during blinks.** IFCN explicitly warns blinks mimic saccades and nystagmus in the horizontal channel. You already detect blinks reliably — suppress horizontal decisions for ~300 ms around each one. Cheap, and it removes the dominant false-positive source.

**9. First experiment before committing the flex.** Tape four wet Ag/AgCl electrodes on one face at x≈±30 (over the eyes, reproducing the Muse) and x≈±50 (lateral orbital rim), record the same 15° and 25° glances through both pairs simultaneously, and measure the ratio. My model predicts **6–7×**. If you measure 6–7×, the falloff map is validated on your own head and you can place the islands with confidence. If you measure ~1×, the loss is in the Muse's signal chain rather than geometry, and the fix is topology (point 3) rather than position — which you get for free anyway.

### Uncertainties
**No direct µV/deg measurement exists for AF7/AF8 as a bipolar pair.** This is the one number the literature does not supply. The closest published statements are Heo et al.'s "~3× smaller than conventional" for an above-both-eyes forehead pair, and the FEM study's finding that AF7 is the maximum-sensitivity scalp site for horizontal saccades. My 7.4 µV/deg figure is interpolation between fitted anchors, not a measurement. **Settle it:** the two-pair simultaneous recording in recommendation 9 measures it directly in an afternoon.

**My falloff map is inference, not literature.** It is a two-dipole point-source model with an empirically fitted exponent (n = 1.10), calibrated against five published anchors and agreeing with all of them to within 18%. That agreement is good evidence the *shape* is right across 17.5 → 2.2 µV/deg, and the dipole directions come from published fits that explain ~98% of EOG variance. But it is still a homogeneous-medium model: it ignores the skull, the orbit, and the parotid, all of which the proper FEM study includes. It is least trustworthy **near the eye** — an uncalibrated version overpredicted the canthi by 3.8× because at 17 mm from a 12 mm globe the point-dipole approximation fails. Treat the far-field rows (temple, F7/F8, ear) as solid and the near-field rows (orbital rim, brow tip, canthi) as ±30%.

**Where exactly the Muse pads sit on your head is assumed, not known.** The entire "you were in the null" conclusion rests on them being at x ≈ ±24 to ±30 rather than the nominal ±55. Muse documents AF7/AF8 "for average sized heads", and the band is a fixed-length strip, so medial drift on a larger head is plausible — and the model's prediction at x=±30 (21.7° needed for a 36 µV call) matches your measured 19–50° range almost exactly, which is suggestive but circumstantial. **Settle it:** measure the actual pad separation on your own head with a tape, in mm, and compare against the sweep table. This is a five-minute measurement that either confirms or demolishes the main diagnosis.

**The 15-20 µV/deg canonical figure is a review number with a wide underlying spread.** Primary-literature values span 5–33 µV/deg. It varies with ambient illumination (the corneo-retinal potential is light-dependent — IFCN says illumination "has to be kept constant"), electrode position, and subject. Expect ±2× between people and across a session. Any calibration you build must be per-wearer and probably per-session.

**Dry-contact noise and drift on a crown are not established by anything I found.** The 0.946 µV/s drift figure is from micro-textured electrodes in a controlled 10-minute sitting, not gold pogo pins on a moving head. Your measured 3.6-6.4 µV floor is the only number that actually describes your system, and it was measured through the Muse's chain, not yours. Pogo pins on flex with spring preload could be better (more consistent force) or much worse (point contact, motion sensitivity). **Settle it:** measure in-band noise on a prototype pair at rest, while talking, and while walking — the walking case is what will actually decide whether a glance gesture is usable in a gallery.

**Temporalis EMG at the temple position is my concern, not a literature finding.** IFCN says moving horizontal electrodes "posteriorly toward the temples" *reduces* muscle artifact, which is the opposite of what I would expect given temporalis sits there — their comparison is against the canthi, which are over orbicularis oculi. Jaw clench and chewing are in-band (0.1-15 Hz contains EMG envelope). The orbital rim position avoids this; the temple position may not. **Settle it:** have someone clench and chew while recording both candidate pairs.

**Whether a 2° detection threshold translates to a usable gesture is untested.** All my threshold numbers are single-trial 6σ amplitude calls against a stationary noise floor. Real-world performance is set by false positives from head movement, EMG, and electrode motion — the in-ear system had a **22% false-alarm rate** on saccade detection even at 2.2 µV/deg. More signal helps, but the gesture design (a deliberate hard glance, held briefly, gated on blink) matters as much as the electrode position.

**I did not retrieve the primary Lins et al. 1993 propagation-factor table** (Brain Topography 6:51-63) — Springer is paywalled. I used it indirectly: its dipole orientations via the FEM paper's Table 2, and secondary quotes of its normative values (~1% at Pz, ~0% at Oz for lateral saccades; Fz ≈ 0.26 for upward saccades). The full site-by-site table would be the single best check on my falloff map and is worth an interlibrary request.

### Sources
- https://pubmed.ncbi.nlm.nih.gov/10590990/
- https://arxiv.org/abs/2506.07193
- https://arxiv.org/pdf/2506.07193
- https://www.nature.com/articles/s41598-025-16839-z
- https://pmc.ncbi.nlm.nih.gov/articles/PMC5539556/
- https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0190420
- https://pmc.ncbi.nlm.nih.gov/articles/PMC4947054/
- https://arxiv.org/pdf/2207.08497
- https://publications.lib.chalmers.se/records/fulltext/250503/250503.pdf
- https://arxiv.org/html/2507.02187v1
- https://link.springer.com/article/10.1007/BF01234127
- https://pmc.ncbi.nlm.nih.gov/articles/PMC10712680/
- https://www.sciencedirect.com/science/article/pii/S1746809425010961
- https://arxiv.org/pdf/2509.07416
- https://pmc.ncbi.nlm.nih.gov/articles/PMC13173332/
- https://arxiv.org/pdf/2201.03612
- https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10181682/
- https://www.nature.com/articles/s44385-025-00061-7
- https://journals.physiology.org/doi/full/10.1152/jn.00076.2022
- https://www.uni-muenster.de/imperia/md/content/psyifp/ae_lappe/freie_dokumente/kirchner_jnp2022.pdf
- https://www.ti.com/lit/ds/symlink/ads1299.pdf
- https://pmc.ncbi.nlm.nih.gov/articles/PMC5309273/
- https://www.jneurosci.org/content/19/20/9098
- https://www.colibri.udelar.edu.uy/jspui/bitstream/20.500.12008/41120/1/STSP11.pdf
- https://www.oaepublish.com/articles/chatmed.2023.05
- https://dl.acm.org/doi/pdf/10.1145/3411763.3451741
- https://www.ncbi.nlm.nih.gov/books/NBK11553/
- https://en.wikipedia.org/wiki/Electrooculography

---

## VERDICT, FIRST AND LOUDEST

**A deliberate horizontal glance, used as a discrete gesture, will work on a crown — but only from the lateral orbital rim, not from the forehead and not from the temples. Continuous gaze angle will not work. Vertical gaze will not work. And the diagnosis in your brief is wrong: the recording that convinced you geometry was the problem is a bad-contact recording, not a null.**

I found that last one in your own files, at zero cost, and it reframes everything. Details in §3. The montage still changes, but for a better-supported reason and with a smaller claimed gain (~4×, not ~18×).

---

## 1. The contradictions, named and resolved

### C1 — "Use per-channel differential for the gaze pair, keep SRB1 for the EEG channels" is physically impossible on this chip
Lens 1 rec #3 vs Lens 3 §1. **Lens 3 is right; Lens 1's recommendation cannot be built.** I verified this from the primary datasheet, not a snippet. ADS1299 §9.6.1.15: *"This register provides the control to route the SRB1 pin to all inverting inputs of the four, six, or eight channels"*, and Table 26, bit 5: *"This bit connects the SRB1 to all 4, 6, or 8 channels inverting inputs. 0: Switches open. 1: Switches closed."* One bit, all channels. You cannot mix pin-level bipolar and SRB1-referenced channels on one ADS1299. Lens 3's external reference fan-out is the only way to get both, and it is cheap. **This is the single most layout-relevant finding in the pile.** (https://www.ti.com/lit/ds/symlink/ads1299.pdf)

### C2 — Does true-bipolar wiring fix the Muse failure mode?
Lens 1 says yes ("the specific change that fixes the Muse failure"); Lens 3 says no, and is mathematically right: `(LT−REF)−(RT−REF)` cancels REF exactly on a 24-bit DC-coupled simultaneously-sampled converter, and the CM→DM imbalance term is identical either way. Lens 2's √2 noise argument is correct and is the real benefit (one channel's noise instead of two in quadrature).

**Resolved, and the FEM study settles it decisively against Lens 1.** Yarici et al. find the horizontal-saccade lead field has its minimum *along the midline sagittal plane* (Cz and CPz lowest). Fpz sits on that midline. So the Muse's Fpz reference sits at or near the horizontal null — which makes it a *good* reference for horizontal, not a bad one. `(AF8−AF7)/2` was already near-optimal in topology. The failure was never the reference. Build true-bipolar for the √2, for DC headroom, and so the gaze channel survives the ear clip falling off — **not** because software subtraction is broken.

### C3 — The falloff exponent: n = 1.10 (Lens 1) vs n = 2.0–2.5 (Lens 2)
Both claim to fit the same anchors. **Neither is right, and I can now say exactly why they diverged.** I refitted from verified anchors only (script: `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/fit.py`), with the horizontal dipole increment oriented laterally per Yarici's own statement that for horizontal saccades *"the dipoles were approximately aligned in the ... lateral direction"*:

| anchor (verified) | required exponent n |
|---|---|
| earEOG periauricular, 2.68 µV/deg | **1.79** |
| in-ear canal, 2.2 ± 0.5 µV/deg | **1.71** |
| Heo forehead, ~1/3 of canthi | **0.50** |

The two far-field anchors agree with each other to 5%. The forehead anchor is wildly inconsistent with them — it demands an exponent no physics supports. At n = 1.75 the model predicts periauricular 2.82 µV/deg (measured 2.68) and in-ear 2.09 (measured 2.2), but predicts the forehead at 0.97 µV/deg when Heo measured ~5.8. **A homogeneous point-dipole model under-predicts forehead positions by about 6×.**

Lens 1 included the forehead anchor and got n→1.1; Lens 2 used only far-field anchors and got n→2.0–2.5. The contradiction is in the *data*, inside a model class that cannot fit it. The physical cause is almost certainly the orbit: it is an aperture in the skull filled with conductive fat, so current from the eye exits there and spreads in forehead skin far better than a homogeneous model allows. Both pieces of real forehead evidence agree — Heo's measurement and Yarici's FEM (AF7 = maximum-sensitivity scalp site for horizontal saccades) — and both disagree with all three homogeneous models in this pile, including mine.

**Consequence: throw away every "×improvement over AF7/AF8" figure in all four reports. They are all computed with models that are measurably wrong in exactly that region.**

### C4 — Is AF7 a good position or a terrible one?
Lens 1 quotes the FEM study saying AF7 is the single most sensitive scalp site for horizontal saccades, then argues AF7/AF8 are in a null. Those cannot both be true of the same channel. **Resolution: they are different channels.** I read the FEM paper's own text: its scalp channels are *linked-mastoid referenced* ("within the linked mastoid scalp EEG channels, sensitivities were ... HS: 27 dB, 35 dB, 7 dB" for mean/max/min). "AF7 is most sensitive" means *AF7 vs linked mastoids*, which is a long, nearly-optimal lead. It says nothing about a bipolar AF7–AF8 pair. Lens 1 silently equated the two. The useful residue is the 28 dB max-to-min spread across the scalp for horizontal saccades — a 25× dynamic range, which does confirm that placement dominates everything else.

### C5 — Pogo pins: a 20× impedance disaster, or a non-issue?
Lens 2's headline claim ("~1 MΩ; a 2.7× placement gain is worthless next to a 20× impedance problem") is **wrong by about an order of magnitude**, and it inverted Lens 2's own priority ordering. I found a measured side-by-side in the paper Lens 2 itself cited: flat-disk dry electrodes **26.1–68.3 kΩ**, multilegged (pin) dry electrodes **65–120 kΩ**, wet gold-disk **<5 kΩ** (https://pmc.ncbi.nlm.nih.gov/articles/PMC10181682/). The measured pin-vs-disc penalty is **~2×, not 20×.** It also matches first principles: a pin contact is spreading-resistance dominated, R ≈ ρ/(2πaN), which scales as 1/(radius × count), not 1/area — 7 pins of 0.5 mm tip vs a 12 mm disc gives ~2.2×, not 20×. Lens 2 applied a flat-electrode areal figure (kΩ·cm²) to a geometry where it does not hold, and flagged the risk itself without following it through. **Placement wins; the pad geometry is a comfort and stability decision, not a 20× electrical emergency.**

### C6 — "The temples" (a nomenclature trap all four lenses walked into)
Lens 1 and 2 treat the netlist's "temple" as the temporal fossa near the hairline, and Lens 1 then worries about temporalis EMG and cites IFCN as sanctioning the move. I read IFCN's actual words: *"The electrodes are attached laterally of the outer canthi of both eyes ... Placing the horizontal EOG electrodes more posteriorly toward the temples can help to reduce artifacts from muscle activity (Young and Sheena 1975)"* — and, two sentences later, that the nasal alternative sits *"more anteriorly than the temporal electrodes."* **IFCN's "temples" means a position a short distance posterior to the outer canthus — i.e. the lateral orbital rim.** It does not license F9/F10 or the temporal fossa. Lens 1's uncertainty #6 dissolves: the standard's preferred position and Lens 1/Lens 2's independently-derived recommendation are the same place, and it is on bone with no muscle over it.

### C7 — Vertical: 2 for, 2 against
Lens 1 and 4 say don't; Lens 2 and 3 say an infraorbital electrode gives ~11.5 µV/deg nearly free. **The "don't" case is overstated and the "do" case is irrelevant.** earEOG's vertical failure (r_up = 0.6, p = 0.23; r_down = 0.19, p = 0.73; *"earEOG is not suitable for measuring vertical eye movements"*) is about *ear* positions and condemns nothing about infraorbital — supra/infraorbital is the standard clinical VEOG. But IFCN's objection is the decisive one and it is about physiology, not geometry: *"EOG recordings of vertical eye movements are unreliable and require special configurations for quantitative analysis ... They are often contaminated by large lid artifacts"*, and the vertical channel *"is used mainly for identifying lid artifacts during blinks or eye closure."* A vertical channel mostly measures the lid. **You already measure the lid, reliably, at 100–200 µV.** Adding a cheek electrode buys you a worse copy of a signal you have. Skip it.

### C8 — Lens 4 vs everyone: build it at all?
Not actually a contradiction. Lens 4's own rec #2 keeps the channel and reframes it as a gesture; all four lenses independently converge on saccade detection / integration rather than DC gaze. **That convergence is the strongest signal in the pile and I endorse it.** Lens 4's e-ink argument is sound in direction but rests on an unidentified panel — I confirmed the netlist gives no part number for J5, only `J5.VCI`. Its refresh-count arithmetic is its own, clearly flagged, and load-bearing. Treat it as a reason to design the *interaction* as a gesture, not as a reason to delete the channel: the channel costs two island relabels and nine 0402s.

---

## 2. Spot-check of the load-bearing numbers

Verified myself from primary sources (full text, not snippets):

| claim | status |
|---|---|
| 15–20 µV/deg at the canthi, linear to ±30° | **VERIFIED** — IFCN ch.5 verbatim: *"approximately linear relationship for angles up to 30° and amounting to about 15 to 20 µV per degree of eye rotation (for review see Baloh and Honrubia 1990)."* Note: a **review** figure. The PDF's symbol font mangles µ→m and °→8; units confirmed by internal consistency (15–20 µV/deg × 30° ≈ 450–600 µV ≈ the stated 0.4–1.0 mV corneo-retinal potential). |
| peri-orbital spread | **VERIFIED and wider than any lens reported: 8–33 µV/deg** (Hládek 2018's own citation). A 4× spread in the anchor itself. Nobody propagated this. |
| earEOG 2.68 µV/deg | **VERIFIED** — 7.5°: −14.16/+15.37 µV; 15°: −39.21/+40.16 µV, pair L8–R8, r = 0.81, electrodes 5.22 cm (SD 0.71) from the eye, 125 Hz, 0.1–15 Hz 5th-order Butterworth, **on an OpenBCI Cyton+Daisy — i.e. measured on your own silicon.** |
| in-ear 2.2 ± 0.5 µV/deg | **VERIFIED**. HP optimum 0.01 Hz (9% step decay in 1 s; 0.06 Hz → 47%). SACCINT RMS 12° ± 2°, min detectable 8°, 22% false-alarm. **Citation error in two lenses:** this is Hládek et al. 2018, not Manabe. |
| Heo forehead ~1/3 horizontal, ~1/9 vertical | **VERIFIED** (paper's own wording): *"In the vertical channel, the amplitudes of the forehead EOG and conventional EOG were almost nine times different, and in the horizontal channel, they were almost three times different."* |
| AF7 = max scalp sensitivity for horizontal saccades | **VERIFIED** — Yarici et al., *Ear-EEG Sensitivity Modelling*: *"For the horizontal saccade artifact, the maximum scalp EEG sensitivity was recorded by the AF7 channel and the lowest by the central and parietal scalp EEG channels along the midline sagittal plane, Cz and CPz."* **But linked-mastoid referenced — see C4.** Fp1 is max for blink and vertical. Cross-head ear pair 15 dB better than within-ear, 6th of 37 channels: both Lens 1 claims verified. |
| ADS1299 electricals | **ALL VERIFIED.** FSR = ±VREF/gain, VREF = 4.5 V → ±1.125 V @G4, ±562 mV @G8, ±375 mV @G12, ±187.5 mV @G24. Input-referred noise at 250 SPS: G1 1.08/7.59, G4 0.31/2.16, G6 0.23/1.62, G8 0.20/1.38, G12 0.16/1.13, G24 0.14/0.98 µV<sub>RMS</sub>/µV<sub>PP</sub>. CMRR −110 dB min/−120 typ. I<sub>bias</sub> 300 pA. Z<sub>in</sub> 1 GΩ (lead-off off) / 500 MΩ (on). Differential C<sub>Filt</sub> advice verbatim as Lens 3 quoted. *"Tie SRB1 and SRB2 directly to AVSS or leave them floating if unused."* *"when configured in a referential montage, only use one lead-off current source with the reference electrode."* |
| dry pin vs disc impedance | **REFUTES Lens 2** — see C5. |
| Muse pads actually sit near Fp1/Fp2 | **UNVERIFIED.** Every source I could reach documents the nominal AF7/AF8 + FPz reference. mind-monitor.com returned HTTP 403. This assumption carries the entire "you were in the null" diagnosis in Lens 1 and Lens 2 and **neither verified it.** Settle it with a ruler (§5). |

**Asserted rather than found** — flag these: Lens 1's entire falloff table including its "n = 1.10" and every "% of canthi" figure (interpolation presented in a table that reads as measurement); Lens 1's "15° upward saccade produced 0.02 µV"; Lens 2's ~1 MΩ pogo island and 20×; Lens 2's eye-dipole z coordinate ("I inferred it from the nasion ... not from measurement" — and the vertical gradient is the steepest axis in its own model); Lens 3's 5–12 µV/deg temple interpolation; Lens 4's bitrate and refresh-count arithmetic (self-flagged).

---

## 3. What is in your own data, and why it changes the brief

Two findings from your repo, neither of which any lens had.

### 3a. HORIZ is halved. Every literature comparison in all four reports is off by 2× against you.
`/Users/kai/Documents/SideProjects/Gizmo/crown/processing/eog.py:143`

```python
self._h.extend((right - left) / 2.0 * self.cfg.horiz_sign)
```

Your 36–45 µV detection threshold and your 60 µV go/no-go bar are on **half** the bipolar differential. In the units the literature quotes, they are **72–90 µV and 120 µV.** All four lenses compared your threshold directly against published bipolar µV figures. Your bar is twice as hard as they assumed — which makes the position choice matter more, not less.

Also in that file: the readback is a documented compressive estimator (*"40.6 uV returned for a 30 uV injection, 74.8 for 90"*), consequence of the 8 s running median plus 0.75 s mean. Fitting those two points, the crossover where readback ≈ truth is near 60 µV — so your go/no-go bar happens to sit where the estimator is honest. Convenient, but a measured 40 µV probably means ~29 true, and a measured 100 probably means ~150.

### 3b. The "95.5% explained by AF8 alone" recording is a dead electrode, not a null
I ran your six recordings through the same band and the same HORIZ definition (`/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/diag.py`):

| recording | AF8/AF7 RMS | corr(AF7,AF8) | HORIZ var by AF7 / AF8 | blinks AF7 / AF8 |
|---|---|---|---|---|
| 190528-demo | 0.97 | +0.814 | 12.2% / 6.8% | 11 / 0 |
| 193819-reading | 0.95 | +0.366 | 35.4% / 28.2% | 20 / 0 |
| 202051-worn | 0.83 | +0.250 | 49.4% / 26.4% | 29 / 7 |
| **203731-worn2** | **5.11** | **+0.041** | **2.3% / 96.3%** | 3 / 15 |
| 204356-reading | 1.00 | +0.519 | 24.1% / 24.0% | 13 / 12 |
| 212643-reading | 1.03 | +0.717 | 12.1% / 16.3% | 13 / 4 |

`203731-worn2` is the 95.5% recording. In it, AF8 has **5.11× the RMS of AF7** and the two channels are **uncorrelated (+0.04)**, and AF8 explains 96% of VERT as well as 96% of HORIZ. That is the signature of one electrode floating, not of two live electrodes in a null. Two live electrodes near a horizontal null would both show normal variance and be **strongly positively correlated**, because blinks and EEG are common-mode — exactly what the other five recordings show (RMS ratio 0.83–1.03, correlation +0.25 to +0.81, AF7 and AF8 explaining roughly equal shares).

**So the pillar of the geometry diagnosis is a contact failure.** Your contact gate exists to catch precisely this and the docstring notes it passed at a 4.5 s window; lengthening it to 20 s was the right fix. But the *inference* drawn from that recording — that the frontal pair measures nothing — does not follow from it.

What the clean data actually says: running your own HORIZ estimator (`.../scratchpad/swing.py`), the quietest well-matched recording (212643, AF7/AF8 RMS 32 µV, corr +0.72) shows HORIZ p5–p95 of **22 µV during ordinary reading**, up from **1.8 µV** in the passive demo. Reading is nothing but horizontal saccades, so that 12× rise is real horizontal signal. If a line-return saccade is ~10–15°, that implies roughly **3–4 µV/deg of bipolar differential at the current pad position** — not a null, and about 4× above what my (and Lens 1's and Lens 2's) model predicts for that position, consistent with the forehead anomaly in C3.

Extrapolated to a hard 25° glance: ~88 µV differential = ~44 µV HORIZ. That is **MARGINAL on your own scale (30–60), not FAIL.** Which matches your measured 36–45 µV threshold sitting right at the edge. The feature isn't dead; it's one position-change away from comfortable.

---

## 4. THE RECOMMENDATION — one montage, layout-ready

### Position

**Lateral orbital rim, bilateral, centred on the frontozygomatic suture.**

Palpable landmark: the bony ridge at the outer corner of the eye socket, where the zygomatic process of the frontal bone meets the frontal process of the zygomatic bone. There is a small notch you can feel with a fingertip. Target the pad centre **10–15 mm posterior to the lateral canthus, at canthus height ±5 mm** — x ≈ ±48 to ±53 mm from the midsagittal plane on an average adult head, z ≈ 0 relative to the interpupillary line.

This is where a spectacle hinge sits. Why it is the right choice and not a compromise:

- **It is bone.** No orbicularis oculi (which the canthi sit on, and which is exactly what IFCN's "move posteriorly toward the temples" is designed to escape), no temporalis (which the temporal fossa sits on). It takes 2–3 N of preload without discomfort and does not move when the wearer talks or smiles.
- **It is IFCN's own preferred variant** of the clinical standard, not a wearable's workaround — see C6.
- **Hairless on essentially everyone.**
- **Its sensitivity is the one number in this entire research pile that does not depend on the disputed model.** Because it is close enough to the canthus to inherit the anchor directly, it comes out at **0.79–0.96 × the canthi pair across the whole plausible exponent range n = 1.0 to 2.5** — a 1.2× spread. Every other candidate swings by 3× to 8× over that same range.

### Expected sensitivity, with honest uncertainty

**Bipolar differential: 12–17 µV/deg central estimate. Full range 6.3–32 µV/deg.**

That range is 0.79–0.96 × the canthi anchor, and the anchor is 8–33 µV/deg across the primary literature (not 15–20; that is the review figure). In your units — HORIZ, which is half — **6–8.5 µV/deg central**.

Against your own 60 µV HORIZ go/no-go bar (= 120 µV differential):

| position | µV/deg differential, central (range) | gaze angle for a 120 µV call |
|---|---|---|
| **lateral orbital rim** | **15 (6.3 – 32)** | **8° (4° – 19°)** |
| lateral brow tip | 8.0 (2.8 – 20) | 15° (6° – 43°) |
| temporal fossa / F9-F10, eye level | 5.7 (1.4 – 19) | 21° (6° – 86°) |
| current pad position | ~3.5 (measured, §3b) | ~34° |

A comfortable voluntary glance is 20–30°; linearity holds to ±30° (IFCN). **The orbital rim is the only crown-reachable position whose pessimistic case still fits inside a comfortable glance.** The temple's pessimistic case is 86° — physically impossible. That is why I recommend against the netlist's temple-to-temple sketch: not because its central estimate is bad, but because its *downside* is a dead feature and the rim's is not.

Claimed improvement over the current position: **~4× (bounded 2.5–8×).** Not the 18× or 50× the models suggest — see C3. But 4× is exactly the difference between MARGINAL and PASS on your own scale, which is the whole decision.

### Channel assignment

SRB1 register bit **OFF** (MISC1 = 0x00). Reference fanned out externally. Every channel is therefore pin-level differential and you choose per channel what sits on the N input — the only way to have referential EEG and a true bipolar pair on one ADS1299 (C1).

| CH | INxP | INxN | mode | gain | purpose |
|---|---|---|---|---|---|
| 1 | AF7 | REF_BUS | referential | 4 | frontal EEG + blink — Phase-1 detector unchanged |
| 2 | AF8 | REF_BUS | referential | 4 | same |
| 3 | TP9 | REF_BUS | referential | 4 | alpha (must stay referential — a TP9–TP10 pair subtracts away correlated alpha) |
| 4 | TP10 | REF_BUS | referential | 4 | alpha |
| 5 | LOR_L | REF_BUS | referential | 4 | left rim alone — **the diagnostic that catches §3b before it misleads you again** |
| 6 | LOR_R | REF_BUS | referential | 4 | right rim alone |
| **7** | **LOR_R** (2nd tap) | **LOR_L** (2nd tap) | **TRUE BIPOLAR** | **8** | **THE GAZE CHANNEL.** Reference-free; survives the ear clip lifting; matched electrodes so effective CMRR is set by \|Z_L − Z_R\| rather than island-vs-earclip |
| 8 | Fpz | REF_BUS | referential | 4 | midline witness. Sits on the horizontal null, so it is a clean common-mode/drift reference for CH7 — and per the FEM study the midline-frontal region is near-maximal for blink and vertical, so it also gives you a Muse-equivalent VERT reference. **Lay out as DNP — see the FPC note below.** |

Gain rationale, because the three lenses gave three answers (4, 8, 12): **gain is purely a DC-headroom decision here and nothing else.** Your measured system floor is 3.6–6.4 µV; chip noise is 0.14–0.31 µV<sub>RMS</sub> across G24–G4, so the entire gain range is 10–45× below your floor and the noise difference between G4 and G8 (0.11 µV<sub>RMS</sub>) adds 0.15% in quadrature. Invisible. So pick for offset survival: referential channels face an island-vs-earlobe-clip offset of hundreds of mV → **G4 (±1.125 V)**. The bipolar pair has two identical electrodes and a far smaller offset → **G8 (±562 mV)** with room to spare. Then do Lens 3's runtime auto-range at don time: set all channels to G1, read the DC, pick the largest G satisfying G ≤ 3/|V_offset| volts, and wait 16 ms (32777 t_CLK) after each CHnSET write. Log every channel's raw DC level once a second so you see a channel walking toward the rail before the data is ruined.

### Netlist deltas — nothing I edited, and almost nothing to redesign

The elegant part: **your FPC already fits this exactly.** J20 carries E_CH1–E_CH7 plus REF plus BIAS = 9 signals; this montage needs 7 islands plus REF plus BIAS = 9. No connector change, no flex respin — a relabel of pads and pins that already exist.

1. **SRB1:** delete `R24.2, U10.SRB1`. Tie `U10.SRB1 → AVSS_N2V5` (datasheet: *"Tie SRB1 and SRB2 directly to AVSS or leave them floating if unused"*). Keep R24 in the BOM as DNP so SRB1 stays a fallback build.
2. **New net REF_BUS:** `J16.1` (left earlobe) → REF_BUS, then **seven** 100 kΩ 1% thin-film, one per leg: REF_BUS → R48…R54 → `IN1N, IN2N, IN3N, IN4N, IN5N, IN6N, IN8N`. Same value, tolerance and reel as R16–R23. **Do not** put a resistor in the common REF_BUS path — each leg's own resistor is the single-fault limiter (2.5 V / 100 kΩ = 25 µA, identical to the present SRB1 arrangement), and a shared series part ahead of the fan-out unbalances the P and N legs' RC.
3. **Bipolar taps:** R22 re-sources from the deleted E_CH7 to `E_CH6` (LOR_R) → `IN7P`. New `R55` = 100 kΩ, `E_CH5` (LOR_L) → `IN7N`. R23 → `E_CH7` (Fpz) → `IN8P`.
4. **Differential C<sub>Filt</sub>** — the biggest signal-integrity fix and both Lens 3 and the pass-2 review called it. Add C89–C96, 2.2 nF C0G/NPO, **across** IN*xP*–IN*xN* for all eight channels. With 100 kΩ on both legs that is a 360 Hz differential pole, clear of the band and far below f_MOD. Datasheet, verbatim: *"the filter is advised to be formed by using a differential capacitor C<sub>Filt</sub> that shunts the inputs rather than individual RC filters whose capacitors shunt to ground. The differential capacitor configuration significantly improves common-mode rejection because this approach removes dependence on component mismatch."* **DNP the existing single-ended C34–C41** — with a dry-electrode impedance imbalance, single-ended CM caps make CM→DM conversion worse, not better.
5. **Island relabels** (§6) — pads and FPC pins unchanged: `E_FZ_PINS` → `E_LOR_L_PINS`, now **FITTED**. `E_O1_PINS` → `E_LOR_R_PINS`, now **FITTED**. `E_O2_PINS` → `E_FPZ_PINS`, **DNP**. R34/R35/R36 and U23/U24/U25 follow. **Drop Fz, O1, O2:** all three are under hair where dry pins don't hold, and TP9/TP10 + AF7/AF8 already serve the band-power→card path.
6. **FPC, and this one is a real layout trap.** Rename `J20.14/J22.14` → `LOR_L` (fitted), `J20.15/J22.15` → `LOR_R` (fitted), `J20.16/J22.16` → `FPZ`. Pins 14/15 have no guard between them, which is now correct *by accident* and should be documented as deliberate: they are the two halves of one differential pair and must be routed as a tightly coupled pair so interference arrives common-mode. **But pin 16 breaks the pair's symmetry** — LOR_L at 14 has GND at 13, while LOR_R at 15 has a high-impedance Fpz node at 16. Asymmetric neighbours on a differential pair is exactly the mechanism that converts common mode to differential. **Fix: tie J20.16/J22.16 to GND_EEG as an extra guard and leave the Fpz island DNP.** The pair then sits symmetrically between ground at 13 and 16/17. If you later populate Fpz you lose that symmetry — accept it knowingly or re-spin.
7. **Mechanical symmetry within 5 mm** left-to-right: pad height, contact area, pin count, spring force. This is what rejects blinks and vertical from the horizontal channel, and matched contact impedance matters more than the chip's CMRR spec (50 kΩ of mismatch against the 20 pF input is a far worse limit than −110 dB).
8. **Pads:** keep 7 pogo pins on TP9/TP10 where hair must be penetrated. On the orbital rim use a **flat ~10–12 mm pad on a compliant self-aligning mount**, 2–3 N preload via bent spring steel or a beryllium-copper leaf — designed to *force*, not displacement, so head-size variation doesn't change pressure. This buys ~2× impedance (C5) plus much better stability on bone; it is not the 20× emergency Lens 2 claimed.
9. **BIAS_SENSP/N = CH1–CH4 only.** Keep CH7 out of the bias loop so a large EOG differential never enters the common-mode servo. Note in the netlist that R26 (270 kΩ, the 9 µA limit) sits *outside* the bias feedback loop and divides against the ear-clip contact impedance — specify a gelled or Ag/AgCl clip for BIAS, not a dry one.
10. **Mechanical:** two short arms descending from the crown band just forward of each ear, curving anteriorly to terminate on the rim. Route the electrode flex down each arm's neutral-bending axis with the guard traces you already specify. Aesthetically this is the spectacle-temple position — two slim arms from a crown read as a temple ornament, not a face cage, and nothing crosses the face.

### Firmware, because the hardware alone will not give you held gaze

The chain is DC-coupled with no analog high-pass (datasheet: *"The ADS1299 24-bit resolution allows the signal to be dc-coupled to the ADC"*), and the dominant error is slow. Two paths off CH7:

- **Glance gesture (build the interaction on this).** HP 0.5 Hz, LP 15 Hz, detect the saccade edge, require a dwell of ≥500 ms, gate off for ~300 ms around every blink (IFCN explicitly warns blinks *"can mimic saccades or even nystagmus"* in the horizontal channel). A saccade lasts 65–100 ms, so drift is irrelevant at this timescale. This is the robust path.
- **Eye animation:** saccade integration with decay-to-centre over 2–5 s. Hládek got RMS 12° ± 2° this way at 2.2 µV/deg; at 15 you have ~7× the signal. The decay is not a compromise — it is how a convincing animated eye should behave, and it is what your existing `known=False` third state is already built for.
- Only if you ever want near-DC held gaze: HP at 0.02–0.05 Hz (IFCN's 5 s time constant; Hládek's optimum 0.01–0.03 Hz), accepting 9%/s step decay at 0.01 Hz and 47%/s at 0.06 Hz.

---

## 5. THE CHEAPEST EXPERIMENT

Three tiers. **Tier 0 costs nothing and may settle it on its own — do it before buying anything.**

### Tier 0 — free, today, ~30 minutes

1. **Re-run `crown eye --calibrate` with verified good contact, and record the result.** Your brief quotes a noise floor and a model but no calibration swing — and §3b shows at least one of the recordings behind the diagnosis had a floating electrode. It is entirely possible you have never obtained a clean gaze calibration. Before it, check the live AF7/AF8 RMS ratio is within 0.8–1.25 and their correlation is above +0.25; abort and reseat otherwise. That test is three lines and it would have rejected `203731-worn2`.
2. **Cue a known angle.** Two marks on a wall 93 cm apart, wearer 1.0 m away = ±25°. This turns "swing" into µV/deg and makes the result comparable to everything in §2. Your current routine says "hard glances, not polite ones" but does not fix the angle, so its output cannot be compared to anything.
3. **Control the light, and wait.** IFCN: the corneo-retinal potential *"changes up to 50% with dark adaptation"* and subjects *"should be allowed to adapt to the light conditions for 15 min to achieve a steady corneo-retinal potential."* Calibrate in the lighting the piece will be shown in, after 15 minutes. This is free and worth up to 2× — no lens mentioned it.
4. **Measure the Muse pad separation with a tape, in mm.** Five minutes. This is the assumption that carries the entire "you were in the null" diagnosis in two of the four reports and **neither verified it.** ≤60 mm (±30) and the medial-displacement story survives; ~110 mm (±55) and it is demolished.
5. **Remember the ÷2** when you read the number (§3a).

**Decision rule:** a clean calibrated swing ≥60 µV at ±25° means the *current* geometry already passes and the orbital rim is an upgrade, not a rescue. 30–60 µV means MARGINAL as designed, and the rim's predicted ~4× takes you to 120–240 µV, comfortably past the bar. Below 30 µV with matched contact, go to Tier 1.

### Tier 1 — ~£10, one afternoon: measure the orbital rim on your own head with the Muse

The Muse's pads are fixed, so extend them. Run a ~50 mm strip of **conductive fabric tape** (silver-coated nylon, ~£8/roll) from each forehead pad down to the lateral orbital rim. **Insulate the whole strip with micropore or Kapton except the last 8–10 mm**, which becomes the new contact; a dab of electrode gel at the contact end. The Muse now senses at the rim through its own, already-validated chain, and `crown eye --calibrate` works unmodified.

Run it twice in one session: bare Muse, then extended. **The ratio is the measurement.** My model predicts 6–55× for that ratio; the forehead correction in C3 cuts it to ~3–8×; your own reading data (§3b) implies ~4×.

| measured ratio | conclusion |
|---|---|
| **≥ 3×** | Geometry confirmed on your head. Commit the orbital-rim islands. |
| **1.5 – 3×** | Real but smaller than predicted. Still worth the relabel (it is nine 0402s), but build the gesture with a long dwell and keep the go/no-go gate. |
| **≤ 1.5×** | **The loss is not geometry.** It is contact, the Muse's chain, or the estimator. Do not spend money on position — spend it on contact and on CH5/CH6 single-ended diagnostics. |

Keep both strips identical in length, material and exposed area, and swap left/right between runs to cancel any asymmetry in the extension itself. Flag the obvious caveat: the strip adds series impedance and the insulation is what makes the far end the only electrode — inspect it for pinholes.

### Tier 2 — only if Tier 1 says ≥3× and you want the absolute number

Wet Ag/AgCl cups at the rim, into the Muse through the same extensions, same cued ±25°. Wet is the upper bound on dry-on-flex; the gap between Tier 1 and Tier 2 is precisely your dry-contact penalty and tells you whether the buffers matter. Add a jaw-clench and chew run at both candidate positions, and a walking run — the in-ear system had a 22% false-alarm rate on saccade detection even at 2.2 µV/deg, and the gallery case is what actually decides whether the gesture is usable.

---

## 6. What I would still call unknown before you commit

- **No direct µV/deg measurement exists for any bipolar pair on the orbital rim or at AF7/AF8.** My 12–17 µV/deg is the canthi anchor times a geometric ratio that happens to be model-robust. It is the best-supported number in this pile and it is still not a measurement. Tier 1 fixes that in an afternoon.
- **My model is quantitatively wrong on the forehead by ~6×** and I do not know whether the same correction applies at the rim. It should not — the rim is pinned to the canthi anchor by proximity, not by the far-field law — but that is an argument, not a measurement.
- **The Barbara, Camilleri & Camilleri paper (Biomed. Signal Process. Control 112:108585) would replace §4's entire sensitivity estimate with measured data** — 16 electrodes at 30° intervals around both eyes, every single- and two-bipolar-channel configuration evaluated, **dataset published.** Lens 2 got a 403. Get it through your university library or pull the public dataset and compute your candidate pairs directly. **Do this before cutting the flex;** it is a few hours against a board respin.
- **Dry pogo/pad impedance and drift on a moving crown is unmeasured by anybody.** Use the ADS1299's own AC lead-off (24 nA at 31.2 Hz, ~4.8 µV into 200 kΩ, ~400× below the 10 µA auxiliary-current limit) logged for 30 minutes on a worn prototype. Run it only in a don-time window — 31.2 Hz sits in the beta band. If ΔR over 10 minutes exceeds ~300 kΩ, fit the buffers on LOR_L/LOR_R only, with the series resistors the pass-2 review requires, and accept losing lead-off on those two sites.
- ~~**The e-ink panel is unidentified**~~ — **CLOSED 2026-11-24.** It is a WeAct Studio-style 2.9 in 128 × 296 **four-colour** module on a JD7966x controller. The number this item was really asking for came off the bench, not a datasheet: a full refresh takes **about 33 s**, measured on `software/firmware/crown_test` on 2026-11-02. This research assumed the SSD1680/SSD1681 class at 250–500 ms partial — the real panel is roughly **70× slower than the worst case considered here**, because a four-colour panel has no fast partial mode worth the name. Lens 4's conclusion therefore holds with far more room than it claimed: continuous gaze animation is not marginal on this panel, it is impossible. Nothing downstream needs revisiting.
- **Lens 4's ToF suggestion is the best idea in the pile that nobody costed properly.** A VL53L5CX-class 8×8 sensor is one I²C address, no new analog domain, and it is the only option where the audience can see cause and effect. It is orthogonal to this decision and does not compete for the ADS1299 channel. Worth its own half-hour.

**Bottom line for the layout:** MISC1 = 0x00, SRB1 pin to AVSS, seven 100 kΩ reference fan-out resistors, two bipolar tap resistors, eight differential C<sub>Filt</sub> caps, three island relabels, pin 16 grounded as a guard, pads moved from the forehead to the lateral orbital rim on symmetric spring arms. Nine new 0402s and a relabel. Do Tier 0 today — it is free and it may already tell you the answer.