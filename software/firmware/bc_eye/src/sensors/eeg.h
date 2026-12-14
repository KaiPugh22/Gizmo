// The EEG front end: how this board's ADS1299 is wired and set up.
//
// The ADS1299 (U10) is an 8-channel, 24-bit converter made for EEG. lib/ads1299 is the
// general driver: power-up sequence, register writes and read-back, the data-ready
// interrupt and its sample queue, self-tests, lead-off and the bias supervisor. It knows
// nothing about this board. This file fills in the one thing that is this board's: an
// Ads1299Config holding the pins, SPI speeds, settle times and the register table.
//
// How it is used: main.cpp calls ads_begin(eeg_config()) once at boot. After that the
// reading (reading.cpp) and the debug console call lib/ads1299 directly - start/stop the
// stream, read frames, check status.
//
// Inputs: board_pins.h and config.h. Outputs: the config struct.
#pragma once

#include <ads1299.h>

// U10, the ADS1299 front end on SPIM2. Its register table is the montage and lives in
// eeg.cpp beside this, so there is one copy of it; everything else about the part is
// lib/ads1299's.
//
// Channel map (netlist.txt section 5). BC-EYE reads electrode minus reference, which is
// the opposite of OpenBCI, so do not copy their sign flips.
//
// The reference is the LEFT MASTOID electrode since 2026-12-11: its lead goes to J6 pin 3
// (REF_BUS) and the ear clip is retired. That is TP9's electrode, so CH3 has nothing on
// it. REFERENCE.md, "The reference is the left mastoid".
//
//   CH1  AF7      frontal, blink      referential   gain 4
//   CH2  AF8      frontal, blink      referential   gain 4
//   CH3  TP9      no electrode: the left mastoid is the reference
//   CH4  TP10     alpha, right mastoid   referential   gain 4
//   CH5  LOR_L    left orbital rim    referential   gain 4
//   CH6  LOR_R    right orbital rim   referential   gain 4
//   CH7  LOR_R - LOR_L   the gaze channel, true bipolar, reference-free   gain 8
//   CH8  unused, powered down, inputs tied to AVDD
//
// Purpose: everything lib/ads1299 needs to start this board's front end.
// Inputs:  none (reads board_pins.h and config.h).
// Outputs: the config: pins, SPI rates, the power-up timings, the register table, the
//          channel gains, which channels the bias may sense, and the lead-off and
//          self-test settings.
Ads1299Config eeg_config();
