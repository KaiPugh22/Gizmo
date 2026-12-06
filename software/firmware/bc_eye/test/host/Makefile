# Builds the board's DSP for this Mac. Same sources, no Arduino.
#
#   make
#   ./dsp_check --csv ../../../../recordings/<run>/eeg.csv --rate 256 --session
#
# tools/check_dsp.py drives both this and crown's own pipeline and diffs them.

SRC_DIR := ../../lib/crown_dsp/src
SOURCES := $(SRC_DIR)/dsp_params.cpp $(SRC_DIR)/dsp_math.cpp $(SRC_DIR)/dsp_fft.cpp \
           $(SRC_DIR)/dsp_filters.cpp $(SRC_DIR)/dsp_spectrum.cpp $(SRC_DIR)/dsp_peaks.cpp \
           $(SRC_DIR)/dsp_quality.cpp $(SRC_DIR)/dsp_artefacts.cpp $(SRC_DIR)/dsp_pipeline.cpp \
           $(SRC_DIR)/dsp_baseline.cpp $(SRC_DIR)/dsp_features.cpp $(SRC_DIR)/dsp_deck.cpp \
           $(SRC_DIR)/dsp_rng.cpp $(SRC_DIR)/dsp_cards.cpp \
           $(SRC_DIR)/dsp_blinks.cpp
CXXFLAGS := -std=c++14 -O2 -Wall -Wextra -Wno-unused-parameter -I$(SRC_DIR)

dsp_check: dsp_check.cpp $(SOURCES)
	$(CXX) $(CXXFLAGS) -o $@ $^ -lm

# The board's FFT path: CMSIS does the transform there, but the unpacking is ours and
# this is the only place it can be checked without an ARM.
fft_check: fft_check.cpp $(SRC_DIR)/dsp_fft.cpp
	$(CXX) $(CXXFLAGS) -o $@ $^ -lm

# The card renderer, built from lib/crown_cards unchanged: what gets checked
# is the code that ships. compare_cards.py puts its output next to the SVG
# deck that art/cards.py writes.
CARD_SRC := ../../lib/crown_cards/src
card_check: card_check.cpp $(CARD_SRC)/crown_cards.cpp
	$(CXX) $(CXXFLAGS) -I$(CARD_SRC) -o $@ $^ -lm

cards: card_check
	python3 compare_cards.py

check: dsp_check fft_check card_check
	./fft_check
	python3 compare_cards.py

clean:
	rm -f dsp_check fft_check card_check
	rm -rf pgm

.PHONY: clean check cards
