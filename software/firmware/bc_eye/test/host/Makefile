# Builds the board's DSP for this Mac. Same sources, no Arduino.
#
#   make
#   ./dsp_check --csv ../../../../recordings/<run>/eeg.csv --rate 256 --session
#
# tools/check_dsp.py drives both this and crown's own pipeline and diffs them.

SRC_DIR := ../../lib/crown_dsp/src
SOURCES := $(SRC_DIR)/dsp_params.cpp $(SRC_DIR)/dsp_math.cpp \
           $(SRC_DIR)/dsp_filters.cpp $(SRC_DIR)/dsp_spectrum.cpp $(SRC_DIR)/dsp_peaks.cpp \
           $(SRC_DIR)/dsp_quality.cpp $(SRC_DIR)/dsp_artefacts.cpp $(SRC_DIR)/dsp_pipeline.cpp \
           $(SRC_DIR)/dsp_baseline.cpp $(SRC_DIR)/dsp_features.cpp $(SRC_DIR)/dsp_deck.cpp \
           $(SRC_DIR)/dsp_rng.cpp $(SRC_DIR)/dsp_cards.cpp \
           $(SRC_DIR)/dsp_blinks.cpp

# CMSIS-DSP, which crown_dsp uses for its FFT and filter sections. The same source the
# board's prebuilt library is compiled from, so the host check runs the board's maths.
# PlatformIO downloads it with the first firmware build; point CMSIS= elsewhere if needed.
CMSIS ?= $(HOME)/.platformio/packages/framework-cmsis/CMSIS
CMSIS_SRC := $(CMSIS)/DSP/Source
CMSIS_SOURCES := \
  $(CMSIS_SRC)/TransformFunctions/arm_rfft_fast_f32.c $(CMSIS_SRC)/TransformFunctions/arm_rfft_fast_init_f32.c \
  $(CMSIS_SRC)/TransformFunctions/arm_cfft_f32.c $(CMSIS_SRC)/TransformFunctions/arm_cfft_init_f32.c \
  $(CMSIS_SRC)/TransformFunctions/arm_cfft_radix8_f32.c $(CMSIS_SRC)/TransformFunctions/arm_bitreversal2.c \
  $(CMSIS_SRC)/CommonTables/arm_common_tables.c $(CMSIS_SRC)/CommonTables/arm_const_structs.c \
  $(CMSIS_SRC)/FilteringFunctions/arm_biquad_cascade_df2T_f32.c \
  $(CMSIS_SRC)/FilteringFunctions/arm_biquad_cascade_df2T_init_f32.c
CMSIS_INC := -I$(CMSIS)/DSP/Include -I$(CMSIS)/Core/Include

CXXFLAGS := -std=c++14 -O2 -Wall -Wextra -Wno-unused-parameter -I$(SRC_DIR) $(CMSIS_INC)

cmsis_build/libcmsisdsp.a: $(CMSIS_SOURCES)
	mkdir -p cmsis_build
	cd cmsis_build && $(CC) -O2 -w $(CMSIS_INC) -c $^
	$(AR) rcs $@ cmsis_build/*.o

dsp_check: dsp_check.cpp $(SOURCES) cmsis_build/libcmsisdsp.a
	$(CXX) $(CXXFLAGS) -o $@ $^ -lm

# The card renderer, built from lib/crown_cards unchanged: what gets checked
# is the code that ships. compare_cards.py puts its output next to the SVG
# deck that art/cards.py writes.
CARD_SRC := ../../lib/crown_cards/src
card_check: card_check.cpp $(CARD_SRC)/crown_cards.cpp
	$(CXX) $(CXXFLAGS) -I$(CARD_SRC) -o $@ $^ -lm

cards: card_check
	python3 compare_cards.py

# The wing limits, clamp and assembly hold in src/mechanism/actuators.cpp (REFERENCE.md, "Wings: angles, limits and
# assembly"), compiled unchanged. wings_check.cpp records the PCA9685 and pin servo calls instead of driving
# them; wings_stubs/ stands in for Arduino.h and crown_log.h, and is searched before src/.
SRC := ../../src
ACT_FLAGS := -Iwings_stubs -I$(SRC) -I../../lib/pin_servo/src
ACT_DEPS := $(SRC)/mechanism/actuators.cpp $(SRC)/mechanism/actuators.h $(SRC)/mechanism/pca9685.h \
            $(SRC)/config.h $(SRC)/crown_state.h $(SRC)/board_pins.h
wings_check: wings_check.cpp $(ACT_DEPS)
	$(CXX) $(CXXFLAGS) $(ACT_FLAGS) -o $@ wings_check.cpp $(SRC)/mechanism/actuators.cpp

# The eye's roles, limits, clamp and poses (REFERENCE.md, "The third eye as worn"), built the same way.
eye_check: eye_check.cpp $(ACT_DEPS)
	$(CXX) $(CXXFLAGS) $(ACT_FLAGS) -o $@ eye_check.cpp $(SRC)/mechanism/actuators.cpp -lm

check: dsp_check card_check wings_check eye_check
	./wings_check
	./eye_check
	python3 compare_cards.py

clean:
	rm -f dsp_check card_check wings_check eye_check
	rm -rf pgm cmsis_build

.PHONY: clean check cards
