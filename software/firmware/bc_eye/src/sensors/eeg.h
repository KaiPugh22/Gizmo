#pragma once

#include <ads1299.h>

// U10, the ADS1299 front end on SPIM2. Its register table is the montage and lives in
// board_drivers.cpp beside this, so there is one copy of it; everything else about the
// part is lib/ads1299's.
//
// Channel map (netlist.txt section 5). BC-EYE reads electrode minus reference, which is
// the opposite of OpenBCI, so do not copy their sign flips.
//
// The reference is the LEFT MASTOID electrode since 2026-12-11: its lead goes to J6 pin 3
// (REF_BUS) and the ear clip is retired. That is TP9's electrode, so CH3 has nothing on
// it. README.md, "The reference is the left mastoid".
//
//   CH1  AF7      frontal, blink      referential   gain 4
//   CH2  AF8      frontal, blink      referential   gain 4
//   CH3  TP9      no electrode: the left mastoid is the reference
//   CH4  TP10     alpha, right mastoid   referential   gain 4
//   CH5  LOR_L    left orbital rim    referential   gain 4
//   CH6  LOR_R    right orbital rim   referential   gain 4
//   CH7  LOR_R - LOR_L   the gaze channel, true bipolar, reference-free   gain 8
//   CH8  unused, powered down, inputs tied to AVDD
Ads1299Config eeg_config();
