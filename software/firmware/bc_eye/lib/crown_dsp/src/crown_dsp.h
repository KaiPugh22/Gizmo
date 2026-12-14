// The Tarot Crown reading pipeline, as a library.
//
// A port of software/crown/processing and software/crown/state onto the board. It is checked against the
// laptop pipeline it came from by software/utilities/check_dsp.py - band powers, contact scores, the
// baseline, the features, the suit scores and every blink event, over every recording in
// data/recordings/, at both sample rates. See ../../README.md for the result tables.
//
// It depends on nothing but the C standard library: math.h, stdint.h, stdio.h, string.h.
// No Arduino, no nRF, no board. That is what lets test/host compile these same translation
// units for a Mac and diff them against scipy, which is the only test this code has until
// the board is in hand - and it is why the library carries "platforms": "*".
//
// The algorithms are not all ours even though the code is: SciPy's and NumPy's behaviour
// is matched deliberately, function by function, because check_dsp.py's whole job is to
// diff this against a pipeline that uses them. ../../../CREDITS.md names each one.
//
// This header is the pipeline surface: push samples, take windows, accumulate a baseline
// and features, choose a card, watch for the seal. The primitives underneath - dsp_math.h,
// dsp_filters.h, dsp_spectrum.h, dsp_peaks.h, dsp_artefacts.h, dsp_rng.h - are separate
// headers, included directly by whatever needs them. The FFT and the IIR filter sections
// themselves come from CMSIS-DSP (Arm's tested DSP library for Cortex-M).
#pragma once

#include "dsp_params.h"    // generated from config.yaml; a stale one fails the build
#include "dsp_window.h"    // Window, Event, ChannelQuality, RejectReason

#include "dsp_pipeline.h"  // samples -> sliding windows -> per-channel band powers
#include "dsp_quality.h"   // the per-channel contact score
#include "dsp_baseline.h"  // the robust median/MAD reference, and changes against it
#include "dsp_features.h"  // streaming per-suit accumulation over a reading
#include "dsp_deck.h"      // the 78 cards
#include "dsp_cards.h"     // suit scores -> a drawn card and its explanation
#include "dsp_blinks.h"    // the reference-free double-blink seal
