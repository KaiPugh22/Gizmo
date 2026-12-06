import json, numpy as np, cblib as C
OUT = C.OUT
S = json.load(open("sweep.json")); R = json.load(open("refine.json"))
SP = json.load(open("supp.json")); SB = json.load(open("subsets.json"))

def g(key, which):
    return SB[key][which]["thr"]

ROWS = [
 dict(meas="Blink burst vs rest", site="CH1 forehead",
      band="1-4 Hz", achieved=R["blink"]["clean_floor_ib"],
      safe=g("blink", "161800 only"), typ=R["blink"]["thr_ib"],
      best=g("blink", "CH7 bipolar donors"),
      ci=(R["blink"]["thr_ib_lo"], R["blink"]["thr_ib_hi"]),
      bandfloor_clean=SP["band"]["blink"]["clean_band_floor"],
      bandfloor_lim=SP["band"]["blink"]["thr_band"],
      rej=R["blink"]["thr_ib_absrej"], basis="MEASURED"),
 dict(meas="Horizontal gaze L/R", site="CH7 bipolar canthi (gain 8)",
      band="0.05-1 Hz", achieved=R["gaze_h"]["clean_floor_ib"],
      safe=g("gaze_h", "161800 only"), typ=R["gaze_h"]["thr_ib"],
      best=g("gaze_h", "CH7 bipolar donors"),
      ci=(R["gaze_h"]["thr_ib_lo"], R["gaze_h"]["thr_ib_hi"]),
      bandfloor_clean=SP["band"]["gaze_h"]["clean_band_floor"],
      bandfloor_lim=SP["band"]["gaze_h"]["thr_band"],
      rej=R["gaze_h"]["thr_ib_absrej"], basis="MEASURED"),
]

with open(OUT + "contact_budget_table.csv", "w") as fh:
    fh.write("measurement,site,test_band,achieved_inband_floor_uVrms,"
             "tolerable_conservative_uVrms,tolerable_typical_uVrms,"
             "tolerable_typical_ci95_lo,tolerable_typical_ci95_hi,"
             "tolerable_benign_uVrms,headroom_conservative_x,headroom_typical_x,"
             "achieved_band_floor_uVrms,tolerable_band_floor_uVrms,"
             "tolerable_with_abs_5mV_block_rejection_uVrms,basis\n")
    for r in ROWS:
        fh.write("%s,%s,%s,%.1f,%.0f,%.0f,%.0f,%.0f,%.0f,%.2f,%.2f,%.1f,%.0f,%.0f,%s\n" % (
            r["meas"], r["site"], r["band"], r["achieved"], r["safe"], r["typ"],
            r["ci"][0], r["ci"][1], r["best"], r["safe"] / r["achieved"],
            r["typ"] / r["achieved"], r["bandfloor_clean"], r["bandfloor_lim"],
            r["rej"], r["basis"]))
    fh.write("Occipital-style alpha,CH1 forehead (wrong site),8-13 Hz,14.8,,,,,,,,3.5,,,"
             "INFERRED ONLY - effect absent at the best floor ever achieved (p=0.11-0.75)\n")
    fh.write("Vertical gaze U/D,CH2 / CH3 below eye,0.05-1 Hz,,,,,,,,,,,,"
             "NO BUDGET - effect never established on any recording\n")

L = []; A = L.append
A("BC-EYE CONTACT QUALITY BUDGET")
A("=" * 79)
A("How much worse can contact get before each measurement stops working?")
A("Derived empirically by degrading the two definitive recordings with REAL noise")
A("taken from the degraded late-session recordings.  2026-12-02 data, one subject.")
A("")
A("")
A("1. THE TABLE")
A("-" * 79)
A("")
A("Floor = in-band noise floor: band-pass 0.5-45 Hz, notch 50 Hz Q=30, split into")
A("NON-OVERLAPPING 1 s windows, remove a linear trend from each, take the MEDIAN of")
A("the per-window RMS.  Measured on passive rest.")
A("")
A("                        achieved   MAX TOLERABLE FLOOR, uV RMS         head-")
A("  measurement            floor    conservative  typical   benign      room")
A("  " + "-" * 73)
for r in ROWS:
    A("  %-21s %6.0f uV    %6.0f      %6.0f    %6.0f     %4.1fx"
      % (r["meas"], r["achieved"], r["safe"], r["typ"], r["best"], r["safe"] / r["achieved"]))
A("  %-21s %6.0f uV    %6s      %6s    %6s     %4s" % ("Occipital-style alpha", 14.8, "-", "-", "-", "-"))
A("  %-21s %6s       %6s      %6s    %6s     %4s" % ("Vertical gaze U/D", "-", "-", "-", "-", "-"))
A("")
A("  USE THE CONSERVATIVE COLUMN as the go/no-go number:")
A("     blink work needs an in-band floor below  %3.0f uV RMS" % ROWS[0]["safe"])
A("     horizontal gaze needs below             %3.0f uV RMS" % ROWS[1]["safe"])
A("")
A("  Alpha: NO BUDGET. Not a contact problem - see section 5.")
A("  Vertical gaze: NO BUDGET. The effect was never established - see section 6.")
A("")
A("  The three columns are the limit derived from three different sets of real")
A("  degraded electrodes (section 4). 'typical' uses all 12 donor channels;")
A("  95%% CI on it: blink %.0f-%.0f uV, gaze %.0f-%.0f uV."
  % (ROWS[0]["ci"][0], ROWS[0]["ci"][1], ROWS[1]["ci"][0], ROWS[1]["ci"][1]))
A("")
A("")
A("2. A TIGHTER CHECK: MEASURE THE FLOOR IN THE TEST'S OWN BAND")
A("-" * 79)
A("The 0.5-45 Hz floor above is convenient but loose, because noise outside the")
A("band a test uses inflates it without hurting the test. Measuring the floor in")
A("the band the test actually uses gives a sharper limit:")
A("")
A("  measurement            band        achieved   max tolerable   headroom")
A("  " + "-" * 65)
for r in ROWS:
    A("  %-21s %-11s %6.1f uV   %7.0f uV     %4.1fx"
      % (r["meas"], r["band"], r["bandfloor_clean"], r["bandfloor_lim"],
         r["bandfloor_lim"] / r["bandfloor_clean"]))
A("")
A("  95%% CI: blink %.0f-%.0f uV, gaze %.0f-%.0f uV."
  % (SP["band"]["blink"]["thr_band_lo"], SP["band"]["blink"]["thr_band_hi"],
     SP["band"]["gaze_h"]["thr_band_lo"], SP["band"]["gaze_h"]["thr_band_hi"]))
A("")
A("")
A("3. MAINS IS ALMOST FREE - DO NOT USE BROADBAND RMS AS THE CHECK")
A("-" * 79)
A("The real degraded recordings are 97-99.99% 50 Hz by power (multi-162203 CH1 is")
A("40 mV RMS broadband but only 477 uV in-band). Degrading with the 50 Hz component")
A("alone, detection NEVER failed at any level tested, up to 600,000 uV (0.6 V) RMS")
A("added - P(detect) stayed at 1.000 for both measurements. The Q=30 notch absorbs")
A("all of it. (This is a floor on the mains tolerance, not a measured limit: the")
A("sweep ran out of range before the measurement did. Do not quote an extrapolated")
A("number.)")
A("")
A("Consequence: across the 12 real degraded channels the broadband floor is 3-85x")
A("the in-band floor, with no fixed ratio. A broadband RMS reading therefore cannot")
A("predict whether a measurement will work. NOTCH FIRST, THEN MEASURE.")
A("")
A("")
A("4. THE LIMIT DEPENDS ON THE CHARACTER OF THE BAD CONTACT, NOT JUST ITS RMS")
A("-" * 79)
A("Re-deriving the limit from each subset of donor electrodes separately:")
A("")
A("  donor set                    blink limit        gaze limit      donor")
A("                                                                 kurtosis")
A("  " + "-" * 70)
for nm in SB["blink"].keys():
    A("  %-27s %5.0f uV [%4.0f-%4.0f]  %5.0f uV [%4.0f-%4.0f]   %3.0f"
      % (nm, SB["blink"][nm]["thr"], SB["blink"][nm]["lo"], SB["blink"][nm]["hi"],
         SB["gaze_h"][nm]["thr"], SB["gaze_h"][nm]["lo"], SB["gaze_h"][nm]["hi"],
         SB["blink"][nm]["kurt"]))
A("")
A("The limit moves %.1fx (blink) and %.1fx (gaze) between donor sets at the SAME"
  % (SB["blink"]["CH7 bipolar donors"]["thr"] / SB["blink"]["161800 only"]["thr"],
     SB["gaze_h"]["CH7 bipolar donors"]["thr"] / SB["gaze_h"]["161800 only"]["thr"]))
A("measured floor, and it tracks kurtosis: the more impulsive the noise, the higher")
A("the tolerable RMS, because rank-based tests survive rare spikes while the RMS")
A("metric is dominated by them. The 161800 set is the least impulsive (kurtosis 21)")
A("and gives the tightest limit, which is why it is the conservative column.")
A("")
A("Related: adding a FIXED ABSOLUTE 5 mV peak-to-peak per-block rejection (an")
A("absolute threshold, so it cannot adapt onto the effect) raises the typical limit")
A("from %.0f to %.0f uV for blinks and %.0f to %.0f uV for gaze, then collapses"
  % (ROWS[0]["typ"], ROWS[0]["rej"], ROWS[1]["typ"], ROWS[1]["rej"]))
A("abruptly once it starts rejecting most blocks. It is worth having, but it buys")
A("roughly a factor of 2, not an order of magnitude.")
A("")
A("")
A("5. ALPHA: A CONFIDENT NULL, NOT A BUDGET")
A("-" * 79)
A("Re-tested independently on the three quietest records (in-band floor 14-17 uV),")
A("8-13 Hz power against a 1/f fit, null from phase-randomised surrogates:")
A("  blink-150417   +1.45 dB  p=0.126       blink-150906  +0.05 dB  p=0.751")
A("  blocks-152020  -1.51 dB  p=0.106")
A("There is no alpha at the BEST floor this board has ever achieved, so there is")
A("nothing to degrade and no empirical budget can exist.")
A("")
A("And contact is NOT the binding constraint. At a 14.8 uV in-band floor the 8-13 Hz")
A("background is only 3.5 uV RMS, and the surrogate null puts the minimum detectable")
A("alpha at ~0.57x that, i.e. ~2 uV RMS - which any real alpha rhythm would clear.")
A("The missing ingredients are the SITE (every electrode is frontal; alpha is")
A("occipital) and the CONDITION (eyes were open throughout, and alpha needs eyes")
A("closed). Fix those before blaming contact.")
A("")
A("For reference only, and unvalidated: the floor at which a 5 uV-RMS alpha WOULD")
A("become detectable is ~21 uV in-band, i.e. about what the board already achieves.")
A("")
A("")
A("6. VERTICAL GAZE: NO BUDGET")
A("-" * 79)
A("gaze2-20261202-155613 and all three multi-* files failed to establish the effect,")
A("and CH2/CH3 degraded during the session. You cannot budget an effect you have")
A("never measured. Re-record vertical gaze on a known-good contact first; only then")
A("is this analysis worth repeating for it.")
A("")
A("")
A("7. METHOD")
A("-" * 79)
A("Signal - the two recordings where the effect is established:")
A("  blink  blocks-20261202-153301  clean p=%.1e, AUC=%.3f, floor %.1f uV in-band"
  % (S["blink"]["clean_p"], S["blink"]["clean_auc"], R["blink"]["clean_floor_ib"]))
A("         (blink-block 1-4 Hz power is %.0fx rest by median)" % 26.6)
A("  gaze   gaze-20261202-154540    clean p=%.1e, AUC=%.3f, floor %.1f uV in-band"
  % (S["gaze_h"]["clean_p"], S["gaze_h"]["clean_auc"], R["gaze_h"]["clean_floor_ib"]))
A("         (1305 uV median L->R step, zero overlap between the two block sets)")
A("")
A("Noise - REAL degraded-electrode noise, 12 channels from multi-20261202-162203")
A("  and multi-20261202-161800 (CH4 floating near 1 V and CH8 powered down excluded).")
A("  Assembled in 8 s chunks, each a random donor channel at a random start with")
A("  random sign and random time direction, joined by 1 s cosine crossfades so no")
A("  artificial step discontinuity is introduced. Each chunk normalised to unit")
A("  in-band RMS, then the whole realisation scaled. In-band residual kurtosis is")
A("  15-45, so the impulsiveness is preserved rather than Gaussianised. Checked:")
A("  protocol-locked (1/6 Hz) content in the donors is <0.01% of their 0.05-2 Hz")
A("  amplitude, so the donors carry contact noise and essentially no EOG of their")
A("  own - they cannot smuggle the effect back in.")
A("")
A("Test - permutation rank-sum (Mann-Whitney), one-sided in the direction fixed from")
A("  the clean record, 4000 permutations, alpha=0.05:")
A("  blink: 1-4 Hz band power of 10 NON-OVERLAPPING 5 s blocks per condition")
A("         (middle 4 s of each block used, so cue transitions are excluded)")
A("  gaze:  per-block level (median of the middle 2 s of each 3 s block)")
A("  Detection probability over 250 independent noise realisations per level, 13")
A("  levels per measurement. Limit = the P(detect)=0.8 crossing of a two-parameter")
A("  logistic in log10(floor), fitted by grid maximum likelihood; 95% CI from a")
A("  2000-sample binomial bootstrap. The fitter recovers a known synthetic")
A("  threshold to within 0.3%.")
A("")
A("  No artefact rejection in the headline figures - any adaptive threshold would")
A("  adapt onto the effect being measured. The one rejection variant reported uses")
A("  an ABSOLUTE 5 mV threshold.")
A("")
A("Timing - sample_index/250.0 throughout. t_us was never used (2.4% fast).")
A("")
A("Calibration check - at the highest noise levels tested, detection falls to")
A("  %.3f (blink) and %.3f (gaze), against a nominal alpha of 0.05. The test is"
  % (S["blink"]["rows"][-1]["pdet"], S["gaze_h"]["rows"][-1]["pdet"]))
A("  therefore correctly calibrated and slightly conservative: the curves decay to")
A("  the false-positive rate rather than drifting to spurious significance, so the")
A("  0.8 crossing is not an artefact of the pipeline.")
A("")
A("")
A("8. CAVEATS - WHAT WOULD MAKE THIS WRONG")
A("-" * 79)
A("* THE BIG ONE: added noise is INDEPENDENT of the signal. Real bad contact also")
A("  ATTENUATES the signal, because a higher source impedance into a finite input")
A("  impedance divides it down, and it shifts the electrode half-cell potential.")
A("  This analysis only ever adds noise, so every limit here is OPTIMISTIC.")
A("  Treat them as a ceiling you will not reach, not a target.")
A("* One subject, one evening, ONE recording per effect. The limits are properties")
A("  of these two records plus this noise, not population numbers. The CIs cover")
A("  noise-realisation variability only - not between-session or between-subject.")
A("* The budget is tied to the protocol: 10 vs 10 blocks, ~1-2 min of cued data.")
A("  Fewer blocks means less averaging and a lower limit; the limit should scale")
A("  roughly as the square root of the block count, but that was not tested here.")
A("* The donors are failing-electrode noise specifically. EMG, a loose cable, or a")
A("  swinging lead have different spectra and would give different limits -")
A("  section 4 shows that character matters by a factor of 2-5.")
A("* The in-band floor metric is not predictive for NARROWBAND interference: the")
A("  mains sweep pushed the metric to 5000 uV with no loss of detection at all,")
A("  because notch leakage sits at 50 Hz and not in the 1-4 Hz or DC bands.")
A("  The section 2 band floor is the more honest axis.")
A("* Electrodes degraded monotonically through the session, so the donors are also")
A("  the latest recordings. Any time-of-evening confound in the noise (temperature,")
A("  gel drying, subject fatigue) is baked into them.")
A("")
A("FILES")
A("-" * 79)
A("  contact_budget_table.csv          the table, machine-readable")
A("  contact_quality_budget.txt        this document")
A("  contact_budget_curves.png         detection vs floor + per-donor-set limits")
A("  contact_budget_axes.png           band-floor axis, mains axis, bb-vs-in-band")
A("  contact_budget_examples.png       traces at achieved / at-limit / past-limit")
A("  contact_budget_noise_donors.png   donor spectra")
txt = "\n".join(L)
open(OUT + "contact_quality_budget.txt", "w").write(txt + "\n")
print(txt)
