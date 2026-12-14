// The e-ink panel, and putting a card on it.
//
// The panel itself (refresh timing, the quiet-state rule, the busy wait) is lib/crown_epd. This
// file is what is specific to this crown: which SPI peripheral and pins the panel is on, how a
// card chosen by the reading becomes a drawing, and how that drawing lands on the panel.
//
// How a card reaches the panel, step by step:
//   1. The reading (crown_dsp) picks a dsp::Card.
//   2. card_spec_of() converts it to a CardSpec, crown_cards' description of the drawing.
//   3. reading.cpp calls epd_show() (lib/crown_epd) with a draw callback that calls
//      cards_draw().
//   4. cards_draw() fills the panel black and lets crown_cards draw the card pixel by
//      pixel through plot(), which turns each pixel onto the landscape panel and picks
//      its ink (white, red or yellow).
//   5. crown_epd sends the frame and waits out the ~33 s refresh, only in a state that
//      allows it (crown_state.h).
//
// Inputs: a dsp::Card. Outputs: pixels on the panel. Called by main.cpp (panel_config at
// boot), reading.cpp (the card and the claim screen) and the debug console (`deal`).
//
// crown_cards draws in card space - 128 across, 296 down, white line on
// black ground. This is the only place that knows the panel is four-colour,
// that "white line on black" means filling with GxEPD_BLACK and drawing in
// GxEPD_WHITE, and which way up the module is mounted.
//
// ORIENTATION, and why this is not settled: the card is portrait, 128 x 296,
// because the pendant hangs portrait. EpdConfig defaults to rotation 1,
// which gives a 296 x 128 surface. So the card is turned a quarter when it
// lands. Whether it should turn clockwise or anticlockwise depends on which
// way the module sits in the case, and that has not been checked against
// the real thing - CARD_TURN_CW is a guess. Hold a card up to the pendant
// and change g_turn in card_display.cpp if it is upside down.
#pragma once

#include <Adafruit_GFX.h>
#include <crown_cards.h>
#include <crown_dsp.h>
#include <crown_epd.h>

// ---------------------------------------------------------------------------- the panel

// The panel's own SPIM and the GxEPD2 object for it. SPIM1 is free on this board (netlist
// section 5), which keeps the panel off SPIM3 - erratum 198 - and off SPIM0, whose
// instance the I2C bus's TWIM0 occupies. The MISO pin is parked on a spare port because
// the panel is write-only but an SPIM still needs a pin number for it.
//
// GxEPD2 wants its pins when the object is built, so these are objects rather than settings.
// The console's panel probe also borrows panel_spi.
extern SPIClass panel_spi;
extern CrownEpdDisplay panel_display;

// Purpose: everything lib/crown_epd needs to drive this panel.
// Inputs:  none.  Outputs: the config: the two objects above, the reset pin, the SPI speed
//          and the refresh-time limits from config.h. main.cpp passes it to epd_begin().
EpdConfig panel_config();

// ------------------------------------------------------------------------- the card

// Which way a portrait card is turned to fit the landscape panel.
enum CardTurn : uint8_t {
  CARD_TURN_NONE = 0,  // the surface is already portrait
  CARD_TURN_CW = 1,    // a landscape surface, card turned clockwise
  CARD_TURN_CCW = 2,
};

// Purpose: the rotation that makes this surface portrait the same way up as the card.
// Inputs:  the drawing surface.  Outputs: a rotation, 0 to 3, for setRotation().
//
// Text cannot go through card_draw's pixel callback, so anything that writes with
// Adafruit_GFX - the claim screen - has to turn the surface instead. This derives that
// turn from the card's own (g_turn in card_display.cpp): whichever way the module really
// sits, changing that one constant moves both together and they can never disagree. Pass
// the result to setRotation() and put the old one back afterwards. Returns the current
// rotation unchanged on a surface that is already portrait.
uint8_t cards_portrait_rotation(Adafruit_GFX &gfx);

// Purpose: fill the surface black and draw the card on it.
// Inputs:  the surface, the card, and whether to use the red and yellow inks.
// Outputs: pixels in the panel's frame buffer. Does not refresh: call it from inside the
//          draw callback handed to epd_show().
//
// `colour` false draws every accent in the line colour, which is the deck
// as it was before the panel's other two inks were used.
void cards_draw(Adafruit_GFX &gfx, const CardSpec &spec, bool colour);

// Purpose: convert the card the reading chose into the drawing crown_cards makes of it.
// Inputs:  a dsp::Card (crown_dsp's numbering).  Outputs: a CardSpec (crown_cards').
//
// The two libraries number the deck differently, so this is the one place that converts.
// A reversed card is drawn the same as an upright one: only its name says it is reversed.
CardSpec card_spec_of(const dsp::Card &card);
