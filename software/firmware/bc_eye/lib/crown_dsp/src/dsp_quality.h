// Per-channel contact quality, ported from software/crown/processing/quality.py.
//
// This is what the contact phase gates on, and the same scores decide whether a channel
// should come out of the bias loop. Nothing here can tell a good electrode from a good
// electrode on the wrong part of the head.
#pragma once

#include <stdint.h>

#include "dsp_spectrum.h"
#include "dsp_window.h"

namespace dsp {

// `scratch` needs n floats: the railing test is an excursion from the channel's own
// median, which needs a copy to reorder.
//
// `saturation_uv` is the amplifier's own rail, so it is a parameter rather than a
// constant: config.yaml carries the Muse's +/-1000 uV, and the ADS1299 at gain 4 clips
// about a thousand times further out.
void channel_quality(const float *raw, const float *filtered, uint32_t n, const Spectrum &psd,
                     float saturation_uv, float line_hz, ChannelQuality &out, float *scratch);

}  // namespace dsp
