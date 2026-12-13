#!/usr/bin/env python3
"""Generate lib/crown_dsp/src/dsp_params.{h,cpp} from config.yaml and software/crown/processing/blinks.py.

Every threshold the reading uses lives in config.yaml - the laptop pipeline's own tuning,
measured on real recordings. The firmware must not carry a second copy of those numbers
that can drift, so it carries a generated one instead, and the build refuses to run when
config.yaml has moved underneath it.

The same file also decides the filters (notch_hz, notch_q, bandpass, filter_order), so the
Butterworth and notch coefficients are generated here too, by the same scipy call the
laptop makes. Baking them is not an optimisation: there is no scipy on a nRF52840, and
hand-typed biquads would be a third copy of the tuning.

The blink thresholds are not in config.yaml - BlinkConfig in software/crown/processing/blinks.py
holds them, with long_blink_s coming from config.yaml the way Pipeline passes it - so that
file is read and hashed too, along with the gentler 0.3-12 Hz detection band it defines.

Two sample rates are emitted:

  250 Hz   the ADS1299 as configured (CONFIG1 0x96)
  256 Hz   the Muse, so the host cross-check in test/host can run this exact C code over
           the recordings in ../../recordings and compare against the laptop's own output

Generation needs scipy and pyyaml (the repo's .venv has both):

    PYTHONPATH=../.. ../../.venv/bin/python software/utilities/gen_dsp.py

--check needs neither: it only re-hashes config.yaml, which is what the build runs.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIRMWARE = HERE.parent
REPO = FIRMWARE.parent.parent
CONFIG = REPO.parent / "config.yaml"   # at the repo root since the 2026-12-06 restructure
BLINKS = REPO / "crown" / "processing" / "blinks.py"
OUT_H = FIRMWARE / "lib" / "crown_dsp" / "src" / "dsp_params.h"

# The suits, in software/crown/cards/deck.json's order. Imported rather than retyped: a
# suit's number is shared with dsp::Suit and with the card art.
from gen_deck import suit_order  # noqa: E402
OUT_CPP = FIRMWARE / "lib" / "crown_dsp" / "src" / "dsp_params.cpp"

# The sample rates coefficients are generated for. Index 0 is the board.
SAMPLE_RATES = (250.0, 256.0)


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def config_sha256() -> str:
    return sha256_of(CONFIG)


def stored_sha256(macro: str) -> str | None:
    if not OUT_H.exists():
        return None
    m = re.search(macro + r' "([0-9a-f]{64})"', OUT_H.read_text())
    return m.group(1) if m else None


# --------------------------------------------------------------------------- config


def load_config():
    """The laptop's own config object, so defaults and validation are not duplicated."""
    sys.path.insert(0, str(REPO))
    from crown.config import load_config  # noqa: PLC0415 - generation only

    return load_config(CONFIG)


def load_blink_config():
    """BlinkConfig as pipeline.py builds it: the dataclass defaults, with long_blink_s
    taken from config.yaml."""
    sys.path.insert(0, str(REPO))
    from crown.processing.blinks import (  # noqa: PLC0415 - generation only
        COMMIT_OVERLAP_S,
        COMMIT_STEP_S,
        DETECT_BAND,
        GYRO_WAIT_S,
        JUDGE_TOL_S,
        NOISE_SLOT_S,
        BlinkConfig,
    )

    cfg = load_config()  # this module's wrapper, not crown's
    return BlinkConfig(long_blink_s=cfg.artefacts.blink.long_blink_s), {
        "DETECT_BAND_LO_HZ": DETECT_BAND[0],
        "DETECT_BAND_HI_HZ": DETECT_BAND[1],
        "COMMIT_STEP_S": COMMIT_STEP_S,
        "COMMIT_OVERLAP_S": COMMIT_OVERLAP_S,
        "JUDGE_TOL_S": JUDGE_TOL_S,
        "NOISE_SLOT_S": NOISE_SLOT_S,
        "GYRO_WAIT_S": GYRO_WAIT_S,
    }


# ----------------------------------------------------------------------- filters


def cascades(cfg, fs: float):
    """(notch, band, detect) coefficient cascades for one sample rate.

    FilterBank applies the notch and the band-pass as two separate zero-phase passes, each
    with its own padlen, so they stay two cascades here rather than one longer one. The
    third is the blink detector's own gentler band: blink energy is low frequency, and the
    1-40 Hz analysis band sharpens the deflection and destroys its duration.
    """
    import numpy as np  # noqa: PLC0415 - generation only
    from scipy import signal  # noqa: PLC0415

    p = cfg.processing
    nyq = fs / 2.0
    high = min(p.bandpass[1], nyq * 0.98)
    if not 0 < p.bandpass[0] < high:
        raise SystemExit(f"bad band-pass {p.bandpass} at {fs} Hz")

    band = signal.butter(
        p.filter_order, [p.bandpass[0] / nyq, high / nyq], btype="bandpass", output="sos"
    )
    notch = None
    if p.notch_hz and p.notch_hz < nyq:
        b, a = signal.iirnotch(p.notch_hz, p.notch_q, fs)
        notch = signal.tf2sos(b, a)

    # software/crown/processing/blinks.py: butter(2, DETECT_BAND, "bandpass"), with the top edge
    # held below Nyquist the same way.
    from crown.processing.blinks import DETECT_BAND  # noqa: PLC0415 - generation only

    detect = signal.butter(
        2, [DETECT_BAND[0] / nyq, min(DETECT_BAND[1], nyq * 0.95) / nyq],
        btype="bandpass", output="sos",
    )

    out = []
    for sos in (notch, band, detect):
        if sos is None:
            out.append(None)
            continue
        sos = np.atleast_2d(np.asarray(sos, dtype=float))
        if not np.allclose(sos[:, 3], 1.0):
            raise SystemExit("a0 != 1 in an sos section; the runtime filter assumes it is")
        out.append((sos, signal.sosfilt_zi(sos), 3 * (2 * sos.shape[0] + 1)))
    return out


# ------------------------------------------------------------------------- emitting


def f(value: float) -> str:
    """A float literal that round-trips, with the f suffix the C code wants."""
    return f"{float(value)!r}f"


def emit_header(cfg, sets, blink, consts) -> str:
    p, q, a, b, s, c = cfg.processing, cfg.quality, cfg.artefacts, cfg.baseline, cfg.session, cfg.cards
    bands = list(p.bands.items())
    max_sections = max(
        cascade[0].shape[0] for pair in sets for cascade in pair if cascade is not None
    )
    L: list[str] = []
    add = L.append

    add("// GENERATED by software/utilities/gen_dsp.py from ../../config.yaml - DO NOT EDIT.")
    add("//")
    add("// config.yaml is the tuning of record: it is what the laptop pipeline was measured")
    add("// with, and these are the same numbers, plus the filter coefficients scipy builds")
    add("// from them. Change config.yaml and re-run the generator; the build checks the hash.")
    add("#pragma once")
    add("")
    add("#include <stdint.h>")
    add("")
    add(f'#define DSP_PARAMS_CONFIG_SHA256 "{sha256_of(CONFIG)}"')
    add(f'#define DSP_PARAMS_BLINKS_SHA256 "{sha256_of(BLINKS)}"')
    add("")
    add("// -- processing ------------------------------------------------------------------")
    add(f"#define DSP_NOTCH_HZ {f(p.notch_hz)}")
    add(f"#define DSP_NOTCH_Q {f(p.notch_q)}")
    add(f"#define DSP_BANDPASS_LO_HZ {f(p.bandpass[0])}")
    add(f"#define DSP_BANDPASS_HI_HZ {f(p.bandpass[1])}")
    add(f"#define DSP_FILTER_ORDER {int(p.filter_order)}")
    add(f"#define DSP_WINDOW_SECONDS {f(p.window_seconds)}")
    add(f"#define DSP_HOP_SECONDS {f(p.hop_seconds)}")
    add(f"#define DSP_PAD_SECONDS {f(p.pad_seconds)}")
    add(f"#define DSP_REJECT_P2P_UV {f(p.reject_peak_to_peak_uv)}")
    add(f"#define DSP_TOTAL_BAND_LO_HZ {f(p.total_band[0])}")
    add(f"#define DSP_TOTAL_BAND_HI_HZ {f(p.total_band[1])}")
    add("")
    add("// -- bands ----------------------------------------------------------------------")
    add(f"#define DSP_BAND_COUNT {len(bands)}")
    add("enum DspBand : uint8_t {")
    for i, (name, _) in enumerate(bands):
        add(f"  DSP_BAND_{name.upper()} = {i},")
    add("};")
    add("extern const char *const DSP_BAND_NAMES[DSP_BAND_COUNT];")
    add("extern const float DSP_BAND_EDGES[DSP_BAND_COUNT][2];  // [lo, hi) in Hz")
    add("")
    add("// -- artefacts ------------------------------------------------------------------")
    add(f"#define DSP_BLINK_THRESHOLD_UV {f(a.blink.threshold_uv)}")
    add(f"#define DSP_BLINK_MAD_MULTIPLIER {f(a.blink.mad_multiplier)}")
    add(f"#define DSP_BLINK_MIN_INTERVAL_S {f(a.blink.min_interval_s)}")
    add(f"#define DSP_BLINK_LONG_S {f(a.blink.long_blink_s)}")
    add(f"#define DSP_BLINK_CHANNEL_COUNT {len(a.blink.channels)}")
    add("extern const char *const DSP_BLINK_CHANNELS[DSP_BLINK_CHANNEL_COUNT];")
    add(f"#define DSP_CLENCH_BAND_LO_HZ {f(a.clench.band[0])}")
    add(f"#define DSP_CLENCH_BAND_HI_HZ {f(a.clench.band[1])}")
    add(f"#define DSP_CLENCH_RATIO_THRESHOLD {f(a.clench.ratio_threshold)}")
    add(f"#define DSP_CLENCH_MIN_INTERVAL_S {f(a.clench.min_interval_s)}")
    add(f"#define DSP_CLENCH_REFERENCE_WINDOWS {int(a.clench.reference_windows)}")
    add(f"#define DSP_CLENCH_MAX_EPISODE_S {f(a.clench.max_episode_s)}")
    add(f"#define DSP_CLENCH_CHANNEL_COUNT {len(a.clench.channels)}")
    add("extern const char *const DSP_CLENCH_CHANNELS[DSP_CLENCH_CHANNEL_COUNT];")
    add("")
    add("// -- quality --------------------------------------------------------------------")
    add(f"#define DSP_RMS_MIN_UV {f(q.rms_range_uv[0])}")
    add(f"#define DSP_RMS_MAX_UV {f(q.rms_range_uv[1])}")
    add(f"#define DSP_LINE_NOISE_RATIO_MAX {f(q.line_noise_ratio_max)}")
    add(f"#define DSP_RAIL_UV {f(q.rail_uv)}")
    add(f"#define DSP_SATURATION_UV {f(q.saturation_uv)}  // the Muse rail; the board passes its own")
    add(f"#define DSP_SATURATION_FRACTION {f(q.saturation_fraction)}")
    add(f"#define DSP_QUALITY_GOOD {f(q.good_score)}")
    add(f"#define DSP_QUALITY_FAIR {f(q.fair_score)}")
    add("")
    add("// -- baseline and session -------------------------------------------------------")
    add(f"#define DSP_BASELINE_SECONDS {f(b.seconds)}")
    add(f"#define DSP_BASELINE_MIN_WINDOWS {int(b.min_accepted_windows)}")
    add(f"#define DSP_QUALITY_SETTLE_S {f(s.quality_settle_s)}")
    add(f"#define DSP_MIN_ACCEPTED_SHARE {f(s.min_accepted_share)}")
    add(f"#define DSP_QUALITY_TIMEOUT_S {f(s.quality_timeout_s)}")
    add(f"#define DSP_READING_SECONDS {f(s.reading_seconds)}")
    add(f"#define DSP_MIN_READING_SECONDS {f(s.min_reading_seconds)}")
    add(f"#define DSP_SEAL_TIMEOUT_S {f(s.seal_timeout_s)}")
    add("")
    add("// -- cards ----------------------------------------------------------------------")
    for suit in suit_order():
        add(f"#define DSP_SUIT_WEIGHT_{suit.upper()} {f(c.suit_weights.get(suit, 1.0))}")
    add(f"#define DSP_WANDS_MOVEMENT_GAIN {f(c.wands.movement_gain)}")
    add(f"#define DSP_WANDS_HR_GAIN {f(c.wands.hr_gain)}")
    add(f"#define DSP_SOFTMAX_TEMPERATURE {f(c.softmax_temperature)}")
    add(f"#define DSP_MIN_EFFECT_DB {f(c.min_effect_db)}")
    add(f"#define DSP_MIN_MARGIN_DB {f(c.min_margin_db)}")
    add(f"#define DSP_STABILITY_SCALE_DB {f(c.stability_scale_db)}")
    add(f"#define DSP_RANK_JITTER {int(c.rank_jitter)}")
    add(f"#define DSP_REVERSED_INSTABILITY {f(c.reversed_instability)}")
    add(f"#define DSP_REVERSED_MOVEMENT_G {f(c.reversed_movement_g)}")
    add(f"#define DSP_MAJOR_MIN_CHANGE_DB {f(c.major.min_change_db)}")
    add(f"#define DSP_MAJOR_MIN_STABILITY {f(c.major.min_stability)}")
    add(f"#define DSP_MAJOR_PROBABILITY {f(c.major.probability)}")
    add("")
    add("// -- blinks ---------------------------------------------------------------------")
    add("//")
    add("// The reference-free blink detector: BlinkConfig and the module constants in")
    add("// software/crown/processing/blinks.py, which is")
    add("// where these live rather than in config.yaml (long_blink_s is the one exception, and")
    add("// comes from config.yaml the way Pipeline passes it). Every threshold was measured on")
    add("// the recordings, and the comments in blinks.py say what against.")
    # These six are doubles, not floats, and deliberately so: they are the step grid's
    # arithmetic, and the laptop computes it in float64. (double)0.05f is 0.050000000745,
    # which drifts from 0.05 by a microsecond or so over a long session - harmless here,
    # but there is no reason to introduce it.
    for name, value in consts.items():
        add(f"#define DSP_{name} {float(value)!r}")
    for name in (
        "min_uv", "max_uv", "mad_multiplier", "min_correlation", "min_frontal_ratio",
        "min_symmetry", "max_lag_s", "min_interval_s", "long_blink_s", "max_duration_s",
        "min_d_uv", "min_side_symmetry", "min_side_correlation", "min_width_s",
        "max_motion_dps", "settle_s", "ripple_window_s", "ripple_ratio",
        "double_min_gap_s", "double_max_gap_s", "double_min_match",
    ):
        # DSP_RF_*, not DSP_BLINK_*: config.yaml's own artefact blink block already owns
        # that prefix and does not agree with this one - its min_interval_s is 0.30 where
        # BlinkConfig's is 0.25 - and the two detectors are separate things.
        # settle_s joins the step grid's arithmetic, so it is a double like the rest of it.
        suffix = f"{float(getattr(blink, name))!r}" if name == "settle_s" else f(getattr(blink, name))
        add(f"#define DSP_RF_{name.upper()} {suffix}")
    add(f"#define DSP_RF_POSITIVE_ONLY {1 if blink.positive_only else 0}")
    add("")
    add("// -- filters --------------------------------------------------------------------")
    add("//")
    add("// One set per sample rate. Each holds the two cascades the laptop applies in turn:")
    add("// the mains notch, then the band-pass. `zi` is scipy's sosfilt_zi for the cascade,")
    add("// scaled at runtime by the first sample, and `padlen` is the odd-extension length")
    add("// sosfiltfilt is given - capped at n-1 by the caller, exactly as FilterBank does.")
    add(f"#define DSP_MAX_SOS_SECTIONS {max_sections}")
    add(f"#define DSP_SAMPLE_RATE_SETS {len(sets)}")
    add("")
    add("struct DspCascade {")
    add("  uint8_t sections;")
    add("  uint16_t padlen;")
    add("  float sos[DSP_MAX_SOS_SECTIONS][6];  // b0 b1 b2 a0(=1) a1 a2")
    add("  float zi[DSP_MAX_SOS_SECTIONS][2];")
    add("};")
    add("")
    add("struct DspFilterSet {")
    add("  float sample_rate;")
    add("  DspCascade notch;   // sections == 0 when config.yaml disables the notch")
    add("  DspCascade band;    // the 1-40 Hz analysis band, for the band powers")
    add("  DspCascade detect;  // the gentler 0.3-12 Hz band the blink detector needs")
    add("};")
    add("")
    add("extern const DspFilterSet DSP_FILTER_SETS[DSP_SAMPLE_RATE_SETS];")
    add("")
    add("// The set for `sample_rate`, or nullptr: no coefficients means no filtering, and")
    add("// silently running the wrong ones would be a lie about the pass-band.")
    add("const DspFilterSet *dsp_filter_set(float sample_rate);")
    add("")
    return "\n".join(L) + "\n"


def emit_cascade(cascade, max_sections: int) -> list[str]:
    L = ["    {"]
    if cascade is None:
        L.append("      0, 0,")
        L.append("      {" + ", ".join("{0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f}" for _ in range(max_sections)) + "},")
        L.append("      {" + ", ".join("{0.0f, 0.0f}" for _ in range(max_sections)) + "},")
        L.append("    },")
        return L
    sos, zi, padlen = cascade
    n = sos.shape[0]
    L.append(f"      {n}, {padlen},")
    rows = [", ".join(f(v) for v in sos[i]) for i in range(n)]
    rows += ["0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f"] * (max_sections - n)
    L.append("      {")
    for row in rows:
        L.append(f"        {{{row}}},")
    L.append("      },")
    zrows = [", ".join(f(v) for v in zi[i]) for i in range(n)]
    zrows += ["0.0f, 0.0f"] * (max_sections - n)
    L.append("      {" + ", ".join(f"{{{r}}}" for r in zrows) + "},")
    L.append("    },")
    return L


def emit_source(cfg, sets) -> str:  # noqa: D103
    p, a = cfg.processing, cfg.artefacts
    bands = list(p.bands.items())
    max_sections = max(
        cascade[0].shape[0] for pair in sets for cascade in pair if cascade is not None
    )
    L: list[str] = []
    add = L.append
    add("// GENERATED by software/utilities/gen_dsp.py from ../../config.yaml - DO NOT EDIT.")
    add('#include "dsp_params.h"')
    add("")
    names = ", ".join(f'"{n}"' for n, _ in bands)
    add(f"const char *const DSP_BAND_NAMES[DSP_BAND_COUNT] = {{{names}}};")
    add("")
    add("const float DSP_BAND_EDGES[DSP_BAND_COUNT][2] = {")
    for name, (lo, hi) in bands:
        add(f"    {{{f(lo)}, {f(hi)}}},  // {name}")
    add("};")
    add("")
    blink = ", ".join(f'"{c}"' for c in a.blink.channels)
    clench = ", ".join(f'"{c}"' for c in a.clench.channels)
    add(f"const char *const DSP_BLINK_CHANNELS[DSP_BLINK_CHANNEL_COUNT] = {{{blink}}};")
    add(f"const char *const DSP_CLENCH_CHANNELS[DSP_CLENCH_CHANNEL_COUNT] = {{{clench}}};")
    add("")
    add("const DspFilterSet DSP_FILTER_SETS[DSP_SAMPLE_RATE_SETS] = {")
    for fs, (notch, band, detect) in zip(SAMPLE_RATES, sets):
        add(f"  // {fs:g} Hz")
        add("  {")
        add(f"    {f(fs)},")
        L.extend(emit_cascade(notch, max_sections))
        L.extend(emit_cascade(band, max_sections))
        L.extend(emit_cascade(detect, max_sections))
        add("  },")
    add("};")
    add("")
    add("const DspFilterSet *dsp_filter_set(float sample_rate) {")
    add("  for (uint8_t i = 0; i < DSP_SAMPLE_RATE_SETS; i++) {")
    add("    const float d = DSP_FILTER_SETS[i].sample_rate - sample_rate;")
    add("    if (d > -0.01f && d < 0.01f) {")
    add("      return &DSP_FILTER_SETS[i];")
    add("    }")
    add("  }")
    add("  return nullptr;")
    add("}")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="fail if the header is stale")
    args = ap.parse_args()

    for path in (CONFIG, BLINKS):
        if not path.exists():
            print(f"gen_dsp: {path} is missing", file=sys.stderr)
            return 1

    if args.check:
        for path, macro, label in (
            (CONFIG, "DSP_PARAMS_CONFIG_SHA256", "config.yaml"),
            (BLINKS, "DSP_PARAMS_BLINKS_SHA256", "software/crown/processing/blinks.py"),
        ):
            if not path.exists():
                print(f"gen_dsp: {path} is missing", file=sys.stderr)
                return 1
            want, have = sha256_of(path), stored_sha256(macro)
            if have is None:
                print(f"gen_dsp: {OUT_H} is missing or has no {macro} - run software/utilities/gen_dsp.py",
                      file=sys.stderr)
                return 1
            if have != want:
                print(
                    f"gen_dsp: {label} has changed since lib/crown_dsp/src/dsp_params.h was generated.\n"
                    f"  {label} {want[:12]}\n  header      {have[:12]}\n"
                    "  run: PYTHONPATH=../.. ../../.venv/bin/python software/utilities/gen_dsp.py",
                    file=sys.stderr,
                )
                return 1
        print(f"gen_dsp: dsp_params.h matches config.yaml ({sha256_of(CONFIG)[:12]}) "
              f"and blinks.py ({sha256_of(BLINKS)[:12]})")
        return 0

    cfg = load_config()
    blink, consts = load_blink_config()
    sets = [cascades(cfg, fs) for fs in SAMPLE_RATES]
    OUT_H.write_text(emit_header(cfg, sets, blink, consts))
    OUT_CPP.write_text(emit_source(cfg, sets))
    for path in (OUT_H, OUT_CPP):
        print(f"gen_dsp: wrote {path.relative_to(FIRMWARE)}")
    for fs, (notch, band, detect) in zip(SAMPLE_RATES, sets):
        n = 0 if notch is None else notch[0].shape[0]
        print(f"  {fs:g} Hz: notch {n} section(s), band-pass {band[0].shape[0]} sections, "
              f"detect {detect[0].shape[0]} sections")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
